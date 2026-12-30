"""Projection autonome des dépenses de retraite à partir des actifs.

    python scripts/projection_activite.py
    python scripts/projection_activite.py --valider --transitions /tmp/transitions.csv
    python scripts/projection_activite.py --valider --chrono 3
    python scripts/projection_activite.py --flux /tmp/flux.csv --valider
    python scripts/projection_activite.py --mortalite-commune --valider
    python scripts/projection_activite.py --sans-regimes --valider
    python scripts/projection_activite.py --immediate --valider
    python scripts/projection_activite.py --part-fixe --valider

Le calcul par défaut se limite aux droits, à la démographie, aux hypothèses
macroéconomiques et au raccord observé. Seule la validation ouvre le bilan
publié et compare aux dépenses du COR après 2024.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, dataclass
from functools import partial
from math import isclose, isfinite
from pathlib import Path
from statistics import median
from time import perf_counter, process_time

from calage_activite import AGES, Transition, ecrire_transitions, transitions
from marges_activite import ANNEES, SECTEURS, lire_marges, secteur
import mortalite_reversion as mortalite
import reversion_differee as differee
import reversion_regimes as regimes
from reversion_autonome import Bilan, simuler as simuler_reversion
from retraite_notionnelle import comportements, cout, memoire
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.population import CarrieresIncompletes, CohortesServies, Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

BASE = ANNEES[0]
AGE_MAX = 54
COLONNE = {c.code: SECTEURS.index(secteur(c)) for c in GRILLE_DU_COUT}
DECALAGES = range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1)


@dataclass(frozen=True)
class Prevision:
    annee: int
    service: float
    service_2024: float
    prix: float
    ancrage_meur: float
    pib_meur: float
    modele_pct_pib: float
    beneficiaires: float
    annees_servies: float


@dataclass(frozen=True)
class PrevisionReversion(Prevision, Bilan):
    reversion_2024_meur: float
    part_2024: float
    part_reversion: float


@dataclass(frozen=True)
class PrevisionDifferee(PrevisionReversion, differee.Detail):
    pass


def _observation(macro, fichier, an, champ, poste=None):
    """Sélection stricte avant conversion, sans interpolation ni prolongement."""
    with (macro / f"{fichier}.csv").open(encoding="utf-8") as flux:
        lignes = csv.DictReader(x for x in flux if not x.startswith("#"))
        valeurs = [float(l[champ]) for l in lignes
                   if l["annee"] == str(an) and l.get("poste") == poste]
    if len(valeurs) != 1 or not isfinite(valeurs[0]) or valeurs[0] <= 0:
        raise ValueError(f"Observation absente ou invalide dans {fichier}, {poste} en {an}")
    return valeurs[0]


def raccorder(s, services, *, reversion=False, tendance=False, hypothese=None, journal=None):
    """Périmètre de Avenir.parts_pib_champ_cor. Ventiler avant le minimum."""

    dossier = s.parametres.racine_donnees / "reference/macro"
    macro = s.pour_la_projection().macro
    base = _observation(dossier, "comptes_retraite", BASE, "part_pib", "depenses")
    pib_base = _observation(dossier, "pib_courant", BASE, "pib_meur")
    pib = _observation(dossier, "pib_courant", BASE + 1, "pib_meur")
    minimum = _observation(dossier, "prestations_non_contributives", BASE,
                           "montant_meur", "minimum_vieillesse")
    fsv = [_observation(dossier, "transferts_retraite", an, "montant_meur", "fsv_prestations")
           for an in (BASE, BASE + 1)]
    reference = services[BASE].masse
    indices = {an: services[an].masse / reference for an in ANNEES[1:]}
    if reversion:
        part = _observation(dossier, "part_droits_derives", BASE, "part")
        if part >= 1:
            raise ValueError("Part de réversion hors domaine")
        moyennes = {an: indice * services[BASE].annees_servies / services[an].annees_servies
                    for an, indice in indices.items()}
        if hypothese is None:
            bilans, r24, _ = simuler_reversion(s, moyennes, tendance=tendance)
            classe = PrevisionReversion
        elif isinstance(hypothese, mortalite.Hypothese):
            bilans, r24, _ = regimes.simuler(s, moyennes, journal=journal, mortalite=hypothese)
            classe = PrevisionDifferee
        elif isinstance(hypothese, regimes.Variante):
            bilans, r24, _ = regimes.simuler(s, moyennes, journal=journal, **vars(hypothese))
            classe = PrevisionDifferee
        else:
            bilans, r24, _ = differee.simuler(s, moyennes, hypothese=hypothese)
            classe = PrevisionDifferee
        derives = {an: part * l.reversion_meur / r24 for an, l in bilans.items()}
        indices = {an: (1 - part) * indice + derives[an] for an, indice in indices.items()}
    evolution = indices[BASE + 1] * macro.coefficient_prix(BASE, BASE + 1)
    ancrage = base * pib_base - minimum + (minimum + fsv[1] - fsv[0]) / evolution
    previsions = {}
    for an in ANNEES[1:]:
        if an > BASE + 1:
            pib *= 1 + macro.pib_nominal(an)
        prix = macro.coefficient_prix(BASE, an)
        l = services[an]
        commun = dict(annee=an, service=l.masse, service_2024=reference, prix=prix,
                      ancrage_meur=ancrage, pib_meur=pib, beneficiaires=l.beneficiaires,
                      annees_servies=l.annees_servies)
        if reversion:
            previsions[an] = classe(
                **commun, **asdict(bilans[an]), reversion_2024_meur=r24, part_2024=part,
                part_reversion=derives[an] / indices[an],
                modele_pct_pib=100 * ancrage * indices[an] * prix / pib)
        else:
            previsions[an] = Prevision(
                **commun, modele_pct_pib=100 * ancrage * l.masse / reference * prix / pib)
    return previsions


def _preparer(parametres):
    s = SimulateurDeDonnees(parametres)
    grille, _ = memoire.grille_du_cout(parametres, simulateur=s)
    pop = CohortesServies(Population(parametres.racine_donnees), s.mortalite)
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE,
                                       cout.HORIZON)
    return s, grille, pop, revalo


def _droits(s, grille, pop):
    """Fixer la composition de référence avant de simuler les transitions."""
    def reference(couples):
        tetes = cout._tetes_par_poids(couples, pop)
        return cout._ponderation(s, "effectifs", GRILLE_DU_COUT, tetes=tetes)(BASE)

    grille = cout._grille_de_service(grille)
    initiaux = reference(grille)
    grille = comportements.grille(s, grille, lambda an: initiaux)
    poids = reference(grille)
    carrieres = CarrieresIncompletes(s.parametres.racine_donnees)
    durees = cout._durees_de_la_grille(grille, lambda an: poids, carrieres)
    return cout._ajuster_durees(grille, durees), poids


def _fin(p, i):
    """Dernier âge exposé, strictement avant la première ouverture du profil."""
    g = p.generation + i
    dates = [d.annee for d in p.options(i) if d.part > 0] or [p.liquidation(i)]
    dates.extend(d.annee for d in p.droits(i) or ())
    return min(AGE_MAX, min(dates) - g - 1)


def poids_cohortes(grille, poids, matrices: dict[int, Transition]):
    """Actualiser chaque fin d'année la composition des cohortes encore actives.

    Une année au-delà de 2024 remplace l'exposition de référence du même âge.
    Les profils sortis gardent leur part. Seuls les autres se partagent le
    reliquat. Les années non encore parcourues restent au profil de 2024.
    """
    base = matrices[BASE].finales
    cohortes = {}
    for generation, couples in cout._par_generation(grille).items():
        for i in DECALAGES:
            g = generation + i
            if g + AGE_MAX <= BASE or g + AGES[0] >= ANNEES[-1]:
                continue
            fins = {p.code: _fin(p, i) for p in couples}
            exposition = {c: somme_ordonnee(base[a - AGES[0]][COLONNE[c]]
                                           for a in range(AGES[0], fin + 1))
                          for c, fin in fins.items()}
            cumul = {c: 0.0 for c in fins}
            cohortes[g] = (fins, exposition, cumul)
    parts = {}
    for an in ANNEES:
        # L'année de service ne peut utiliser que les transitions déjà réalisées.
        yield an, parts.copy()
        if an in (BASE, ANNEES[-1]):
            continue
        for g, (fins, exposition, cumul) in cohortes.items():
            age = an - g
            if not AGES[0] <= age <= AGE_MAX:
                continue
            precedents = parts.get(g, poids)
            bruts = {}
            k = age - AGES[0]
            for c, fin in fins.items():
                if age <= fin and exposition[c] > 0 and poids[c] > 0:
                    j = COLONNE[c]
                    cumul[c] += matrices[an].finales[k][j] - base[k][j]
                    bruts[c] = poids[c] * max(0, 1 + cumul[c] / exposition[c])
            if not bruts:
                continue
            libre = somme_ordonnee(precedents[c] for c in bruts)
            total = somme_ordonnee(bruts.values())
            if total <= 0:
                raise ValueError(f"Aucune exposition chez les actifs de {g} en {an}")
            parts[g] = {**precedents, **{c: v * libre / total for c, v in bruts.items()}}


def _survies(grille, poids, parts, an):
    """Transmettre à _masses les poids par naissance et la survie relative.

    La fonction multiplie déjà par le poids de référence. L'ajustement à
    transmettre est donc le rapport des poids, fois la survie normalisée.
    """
    resultat = {}
    for generation, couples in cout._par_generation(grille).items():
        for i in DECALAGES:
            w = parts.get(generation + i, poids)
            survivants = [(p.code, w[p.code] * p.survie(i, an)) for p in couples]
            total = somme_ordonnee(v for _, v in survivants)
            if total > 0:
                facteur = somme_ordonnee(w[c] for c, _ in survivants) / total
                for c, v in survivants:
                    if poids[c] > 0:
                        resultat[c, generation, i] = v * facteur / poids[c]
    return resultat


def _services(grille, pop, revalo, poids, matrices):
    services = {}
    for an, parts in poids_cohortes(grille, poids, matrices):
        alignees = _survies(grille, poids, parts, an)
        m, _, n = cout._masses(grille, pop, an, poids, revalo, alignees=alignees,
                                actuel_seul_au_prorata=True)
        services[an] = cout.ServiceAnnuel(m["actuel"], n[cout.TETES_TOUTES], n[cout.ANNEES_SERVIES])
    return services


def _directs(s, grille, pop, revalo):
    racine = s.parametres.racine_donnees
    matrices = transitions(racine, lire_marges(racine))
    dossiers, poids = _droits(s, grille, pop)
    return _services(dossiers, pop, revalo, poids, matrices), matrices


def _calcul(s, grille, pop, revalo, *, reversion=False, hypothese=None, journal=None):
    services, matrices = _directs(s, grille, pop, revalo)
    return raccorder(s, services, reversion=reversion, hypothese=hypothese, journal=journal), matrices


def _hypothese(part_fixe, immediate, sans_regimes, mortalite_commune):
    if part_fixe + immediate + sans_regimes + mortalite_commune > 1:
        raise ValueError("Choisir un seul témoin de réversion")
    if part_fixe or immediate:
        return None
    if sans_regimes:
        return differee.CENTRAL
    return regimes.CENTRAL if mortalite_commune else mortalite.CENTRAL


def projeter(parametres: Parametres, *, part_fixe=False, immediate=False,
             sans_regimes=False, mortalite_commune=False) -> dict[int, Prevision]:
    """Droits différés, y compris les ex-conjoints, par âge et par régime."""
    hypothese = _hypothese(part_fixe, immediate, sans_regimes, mortalite_commune)
    return _calcul(*_preparer(parametres), reversion=not part_fixe, hypothese=hypothese)[0]


# À partir d'ici, les témoins et la validation ont accès aux comptes futurs.
def _service_ancien(s, grille, pop, revalo, depenses, *, groupes=True, rci=True):
    """Le dernier calage RCI n'est défini que conditionnellement aux six parts."""
    from retraite_notionnelle.donnees.equilibre import ComptesRetraite

    class SansGroupes:
        def valeur(self, grandeur, groupe, annee):
            return None

    decomposition = (ComptesRetraite(s.parametres.racine_donnees).decomposition
                     if groupes else SansGroupes())
    service = cout._service_comparable(
        s, grille, pop, revalo, decomposition, depenses, cas_types=GRILLE_DU_COUT,
        ponderation="effectifs", effectifs=s.effectifs if rci else None, comportements=True)
    return {an: service(an) for an in ANNEES}


def _temoin(s, grille, pop, revalo):
    """Refaire le comparatif historique à droits et démographie communs."""
    from dataclasses import replace
    from retraite_notionnelle.donnees.depenses import DepensesRetraite

    depenses = DepensesRetraite(s.parametres.racine_donnees)
    directs = _service_ancien(s, grille, pop, revalo, depenses)
    part_base = depenses.part_droits_derives(BASE)
    avec_reversions = {
        an: replace(l, masse=l.masse * (1 - part_base) / (1 - depenses.part_droits_derives(an)))
        for an, l in directs.items()}
    return raccorder(s, avec_reversions), directs


def _chronometrer(donnees, n, essais):
    temps = {k: [] for k in essais}
    for i in range(n):
        for nom in reversed(essais) if i % 2 else essais:
            fonction, attendu = essais[nom]
            debut, cpu = perf_counter(), process_time()
            resultat = fonction(*donnees)
            t = perf_counter() - debut, process_time() - cpu
            if resultat != attendu:
                raise AssertionError(f"Résultats instables pour {nom}")
            temps[nom].append(t)
            print(f"{nom} {i+1}, écoulé {t[0]:.4f} s, processeur {t[1]:.4f} s",
                  file=sys.stderr, flush=True)
    for nom, mesures in temps.items():
        reel, cpu = zip(*mesures)
        print(f"{nom}, médianes de {n} passages, écoulé {median(reel):.4f} s, "
              f"processeur {median(cpu):.4f} s", file=sys.stderr)


def valider(donnees, nouveau, chrono=0):
    """Mesurer par substitutions successives, avec le même PIB dans tous les cas."""
    from retraite_notionnelle.donnees.depenses import DepensesRetraite
    from retraite_notionnelle.donnees.equilibre import ComptesRetraite

    previsions, matrices = nouveau
    s, grille, pop, revalo = donnees
    racine = s.parametres.racine_donnees
    dossiers, poids = _droits(s, grille, pop)
    fixes = {a: matrices[BASE] for a in ANNEES}
    u_constant = transitions(racine, lire_marges(racine), chomage_fixe=True)
    sans_activite = raccorder(s, _services(dossiers, pop, revalo, poids, fixes))
    sans_chomage = raccorder(s, _services(dossiers, pop, revalo, poids, u_constant))
    # Les trois variantes sont complètes avant d'ouvrir la référence.
    cor = ComptesRetraite(racine)
    bilan = json.loads((racine / "derive/agregats.json").read_text(encoding="utf-8"))
    publie = bilan["cout"]["avenir"]["parts_pib_champ_cor"]
    ancien, directs = _temoin(*donnees)
    reversion_fixe = raccorder(s, directs)
    depenses = DepensesRetraite(racine)
    sans_rci = raccorder(s, _service_ancien(*donnees, depenses, rci=False))
    sans_groupes = raccorder(s, _service_ancien(*donnees, depenses, groupes=False, rci=False))
    lignes = []
    for an, p in previsions.items():
        avant = 100 * publie[str(an)]
        if (not isclose(avant, ancien[an].modele_pct_pib, abs_tol=1e-10, rel_tol=0)
                or ancien[an].pib_meur != p.pib_meur):
            raise AssertionError(f"Le témoin ou le PIB n'est pas reproduit en {an}")
        ref, apres = 100 * cor.depense(an), p.modele_pct_pib
        gel = reversion_fixe[an].modele_pct_pib
        groupes = sans_rci[an].modele_pct_pib
        bruts = sans_groupes[an].modele_pct_pib
        base = sans_activite[an].modele_pct_pib
        emploi = sans_chomage[an].modele_pct_pib
        t = matrices[an]
        lignes.append(dict(
            **asdict(p), ancien_pct_pib=avant, cor_pct_pib=ref,
            ecart_avant_pt=avant - ref, ecart_apres_pt=apres - ref, effet_pt=apres - avant,
            reversion_fixe_pct_pib=gel, profils_fixes_pct_pib=base, chomage_fixe_pct_pib=emploi,
            effet_reversion_pt=gel - avant, effet_poids_retraites_pt=base - gel,
            sans_cible_rci_pct_pib=groupes, sans_groupes_pct_pib=bruts,
            effet_retrait_cible_rci_pt=groupes - gel, effet_retrait_groupes_pt=bruts - groupes,
            effet_gel_effectifs_pt=base - bruts,
            effet_cotisants_pt=emploi - base, effet_chomage_pt=apres - emploi,
            effet_activite_pt=apres - base, iterations=t.iterations,
            residu_max_personnes=t.residu, personnes_reaffectees=t.deplacement()))
    if chrono:
        _chronometrer(donnees, chrono, {"temoin": (_temoin, (ancien, directs)),
                                        "activite": (_calcul, nouveau)})
    return lignes


def valider_reversion(donnees, nouveau, chrono=0, *, immediate=False, sans_regimes=False,
                       mortalite_commune=False):
    """L'ancrage change avec le service dès 2025, les droits directs restent égaux."""
    from retraite_notionnelle.donnees.equilibre import ComptesRetraite

    s = donnees[0]
    services, matrices = _directs(*donnees)
    moderne = not immediate and not sans_regimes
    differentielle = moderne and not mortalite_commune
    precedent = regimes.CENTRAL if differentielle else (differee.CENTRAL if moderne else None)
    options_avant = dict(reversion=not immediate, hypothese=precedent)
    ancien = raccorder(s, services, **options_avant)
    if immediate:
        sensibilite = raccorder(s, services, reversion=True, tendance=True)
    else:
        module = mortalite if differentielle else (regimes if moderne else differee)
        variantes = {nom: raccorder(s, services, reversion=True, hypothese=h)
                     for nom, h in module.VARIANTES.items()}
    racine = s.parametres.racine_donnees
    cor = ComptesRetraite(racine)
    parts = racine / "reference/macro/part_droits_derives.csv"
    with parts.open(encoding="utf-8") as flux:
        reference = {int(l["annee"]): float(l["part"])
                     for l in csv.DictReader(x for x in flux if not x.startswith("#"))}
    lignes = []
    for an, p in nouveau[0].items():
        temoin = ancien[an]
        if (p.service, p.service_2024, p.beneficiaires, p.annees_servies, p.pib_meur) != (
                temoin.service, temoin.service_2024, temoin.beneficiaires,
                temoin.annees_servies, temoin.pib_meur):
            raise AssertionError(f"Les droits directs ou le PIB ont changé en {an}")
        ref, avant, apres = 100 * cor.depense(an), temoin.modele_pct_pib, p.modele_pct_pib
        ligne = dict(**asdict(p), ancien_pct_pib=avant, cor_pct_pib=ref,
                     ecart_avant_pt=avant - ref, ecart_apres_pt=apres - ref,
                     effet_pt=apres - avant, part_reversion_cor=reference[an])
        if immediate:
            ligne.update(tendance_pct_pib=sensibilite[an].modele_pct_pib,
                         part_reversion_tendance=sensibilite[an].part_reversion)
        else:
            ligne.update(entrees_avant=temoin.entrees, part_reversion_avant=temoin.part_reversion)
            if moderne:
                ligne.update(sorties_avant=temoin.stock_debut-temoin.survivants,
                             sorties=p.stock_debut-p.survivants, stock_avant=temoin.stock_fin)
            for nom, variante in variantes.items():
                ligne[f"{nom}_pct_pib"] = variante[an].modele_pct_pib
                ligne[f"{nom}_entrees"] = variante[an].entrees
                if differentielle:
                    ligne[f"{nom}_sorties"] = variante[an].stock_debut-variante[an].survivants
        lignes.append(ligne)
    if chrono:
        options_apres = dict(reversion=True, hypothese=_hypothese(False, immediate, sans_regimes, mortalite_commune))
        temoin, essai = ("part fixe", "réversion") if immediate else ("immédiate", "différée et ex")
        if moderne:
            temoin, essai = "différée et ex", "âge et régime"
        if differentielle:
            temoin, essai = "mortalité commune", "mortalité différentielle"
        _chronometrer(donnees, chrono, {
            temoin: (partial(_calcul, **options_avant), (ancien, matrices)),
            essai: (partial(_calcul, **options_apres), nouveau)})
        # Isoler le coût de la réversion du bruit du calcul des droits directs.
        _chronometrer((s, services), chrono, {
            "raccord " + temoin: (partial(raccorder, **options_avant), ancien),
            "raccord " + essai: (partial(raccorder, **options_apres), nouveau[0])})
    return lignes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--mortalite-commune", action="store_true",
                      help="rejouer la version par caisse avec le coefficient de sorties commun")
    mode.add_argument("--sans-regimes", action="store_true",
                      help="rejouer la réversion différée avant le suivi par âge et régime")
    parser.add_argument("--flux", type=Path, help="fichier CSV des flux de réversion par âge et régime")
    mode.add_argument("--immediate", action="store_true",
                      help="réversion au décès sans distinction des ex-conjoints")
    mode.add_argument("--part-fixe", action="store_true",
                        help="rejouer la version initiale à réversion fixe et ses contrôles")
    parser.add_argument("--valider", action="store_true", help="rejouer le témoin et comparer au COR")
    parser.add_argument("--transitions", type=Path, help="fichier CSV des lois par âge et année")
    parser.add_argument("--chrono", type=int, default=0, metavar="N",
                        help="chronométrer N passages alternés par méthode, avec --valider")
    args = parser.parse_args()
    if args.chrono < 0 or (args.chrono and not args.valider):
        parser.error("--chrono demande un entier positif et --valider")
    hypothese = _hypothese(args.part_fixe, args.immediate, args.sans_regimes, args.mortalite_commune)
    if args.flux and hypothese not in (regimes.CENTRAL, mortalite.CENTRAL):
        parser.error("--flux demande le modèle par régime")
    donnees = _preparer(Parametres())
    journal = [] if args.flux else None
    nouveau = _calcul(*donnees, reversion=not args.part_fixe, hypothese=hypothese, journal=journal)
    if args.flux:
        regimes.exporter(args.flux, journal)
    previsions, matrices = nouveau
    if args.transitions:
        with args.transitions.open("w", encoding="utf-8", newline="") as sortie:
            ecrire_transitions(matrices, sortie)
    controle = valider if args.part_fixe else partial(
        valider_reversion, immediate=args.immediate, sans_regimes=args.sans_regimes,
        mortalite_commune=args.mortalite_commune)
    lignes = (controle(donnees, nouveau, args.chrono) if args.valider
              else [asdict(p) for p in previsions.values()])
    champs = ["annee", *(k for k in lignes[0] if k != "annee")]
    table = csv.DictWriter(sys.stdout, fieldnames=champs, lineterminator="\n")
    table.writeheader()
    table.writerows(lignes)


if __name__ == "__main__":
    main()
