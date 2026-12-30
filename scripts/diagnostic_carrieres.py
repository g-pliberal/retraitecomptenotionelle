"""Contrôler la durée des carrières et son effet sur la dépense comparable.

    python scripts/diagnostic_carrieres.py
    python scripts/diagnostic_carrieres.py --csv
    python scripts/diagnostic_carrieres.py --cor
    python scripts/diagnostic_carrieres.py --eic
    python scripts/diagnostic_carrieres.py --pic

Le contrôle porte sur les durées tous régimes, majorations comprises, au
même âge pour les 19 profils. Un trimestre assimilé peut être validé sans
avoir été cotisé. Les effets sur les dépenses reposent sur l'hypothèse
de proportionnalité du modèle, sans réécriture des droits individuels.
"""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import astuple, dataclass, fields, replace
from math import isclose
from statistics import mean

from diagnostic_comportements import sans_comportements
from retraite_notionnelle import cout, memoire
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.population import CarrieresIncompletes, CohortesServies, Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee


@dataclass(frozen=True)
class Ligne:
    """Trimestres bruts, poids normalisé et contribution à l'écart de durée."""

    generation: int
    profil: str
    interruptions: str
    poids: float
    valides: int
    requis: int
    contribution: float
    moyenne: float
    cible: float
    ancien: float
    corrige: float


def _donnees(*, etaler_naissances=False):
    parametres = Parametres()
    s = SimulateurDeDonnees(parametres)
    grille, _ = memoire.grille_du_cout(parametres)
    if etaler_naissances:
        grille = cout._grille_de_service(grille)
    population = CohortesServies(Population(parametres.racine_donnees), s.mortalite)
    tetes = cout._tetes_par_poids(grille, population)
    poids = cout._ponderation(s, "effectifs", GRILLE_DU_COUT, tetes=tetes)
    carrieres = CarrieresIncompletes(parametres.racine_donnees)
    durees = cout._durees_de_la_grille(grille, poids, carrieres)
    return s, grille, population, carrieres, durees


def calculer_lignes():
    _, grille, _, carrieres, durees = _donnees()
    profils = {p.code: p for p in GRILLE_DU_COUT}
    corrigee = cout._ajuster_durees(grille, durees)
    facteurs = {(p.code, p.generation + i): f for p in corrigee
                for i, f in enumerate(p.completudes, -cout._DEMI_TRANCHE)}
    for g, d in sorted(durees.items()):
        total = somme_ordonnee(w for w, _ in d.profils.values())
        ancien = carrieres.completude(g)
        for code, (w, n) in sorted(d.profils.items()):
            motifs = sorted({motif for _, motif in profils[code].interruptions_relatives})
            yield Ligne(g, code, "+".join(motifs), w / total, n, d.requis, w / total * (n - d.requis),
                        d.moyenne, ancien * d.requis, ancien, facteurs[code, g])


def confronter_eic(lignes):
    """Contrôle externe des débuts de carrière, sans caler les pensions sur l'EIC.

    Le chômage de la grille est une borne de quatre trimestres par année
    déclarée. L'EIC ne retient que les trimestres utiles et regroupe le
    chômage, les préretraites, la reconversion et la formation. Les profils
    condensent plusieurs motifs en un seul. Les périmètres diffèrent donc.
    """
    chemin = Parametres().racine_donnees / "reference" / "macro" / "durees_validees_actifs.csv"
    with chemin.open(encoding="utf-8") as flux:
        observations = {(int(l["generation"]), l["groupe"], l["modalite"]): float(l["valeur"])
                        for l in csv.DictReader(l for l in flux if not l.startswith("#"))
                        if l["champ"] == "cumul" and l["sexe"] == "ensemble"}
    cas = {p.code: p for p in GRILLE_DU_COUT}
    for g in sorted({l.generation for l in lignes}):
        if (g, "30", "toutes") not in observations or (g, "45", "chomage") not in observations:
            continue
        plafond = somme_ordonnee(
            4 * l.poids for l in lignes if l.generation == g
            for age, motif in cas[l.profil].interruptions_relatives
            if motif == "chomage_indemnise" and cas[l.profil].age_debut + age <= 45)
        yield g, observations[g, "30", "toutes"], observations[g, "45", "chomage"], plafond


def _partiel(durees, codes):
    """Laisser les autres profils à la durée requise dans le seul dénominateur."""
    resultat = {}
    for g, d in durees.items():
        total = somme_ordonnee(w for w, _ in d.profils.values())
        delta = somme_ordonnee(w * (n - d.requis) for code, (w, n) in d.profils.items()
                                if code in codes)
        resultat[g] = replace(d, moyenne=d.requis + delta / total)
    return resultat


@dataclass(frozen=True)
class Ecart:
    """Modèle moins COR et effets de la correction en points de PIB."""

    annee: int
    avant: float
    interruptions: float
    autres: float
    apres: float
    sans_facteur: float


def comparer_cor():
    """Réestimer la structure des caisses et le raccord de 2024 à chaque étape.

    Les interruptions et les autres carrières interagissent dans le
    dénominateur et le recalage. Partager l'interaction en prenant la
    moyenne des contributions dans les deux ordres d'introduction.
    """
    s, grille, population, _, durees = _donnees(etaler_naissances=True)
    avenir = sans_comportements()
    racine = s.parametres.racine_donnees
    cor = ComptesRetraite(racine)
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE,
                                       cout.HORIZON)

    def variante(pensionnes):
        servir = cout._service_comparable(
            s, pensionnes, population, revalo, cor.decomposition, DepensesRetraite(racine),
            cas_types=GRILLE_DU_COUT, ponderation="effectifs", effectifs=s.effectifs,
            ajuster_durees=False, comportements=False)
        service = {an: servir(an) for an in avenir.service}
        rapport = {an: r * service[an].masse / avenir.service[an].masse
                   for an, r in avenir.rapport_service.items()}
        return replace(avenir, service=service, rapport_service=rapport).parts_pib_champ_cor(cor)

    interrompus = {p.code for p in GRILLE_DU_COUT if p.interruptions_relatives}
    autres = {p.code for p in GRILLE_DU_COUT} - interrompus
    avant = variante(grille)
    i = variante(cout._ajuster_durees(grille, _partiel(durees, interrompus)))
    a = variante(cout._ajuster_durees(grille, _partiel(durees, autres)))
    apres = avenir.parts_pib_champ_cor(cor)
    sans = variante([replace(p, completudes=()) for p in grille])
    for an, part in apres.items():
        cible = cor.depense(an)
        yield Ecart(an, 100 * (avant[an] - cible),
                    50 * ((i[an] - avant[an]) + (part - a[an])),
                    50 * ((a[an] - avant[an]) + (part - i[an])),
                    100 * (part - cible), 100 * (sans[an] - cible))


def grille_du_pic(*, etaler_naissances=True):
    """Grille et poids du service, avec éventuellement le calendrier antérieur.

    Les deux derniers éléments reprennent la comparaison historique des
    premiers départs, avec naissances étalées et une seule date par profil
    et génération avant étalement. Ils restent identiques quand on demande
    la grille témoin des naissances de janvier.
    """
    s, grille, population, _, durees = _donnees(etaler_naissances=etaler_naissances)
    grille = cout._ajuster_durees(grille, durees)
    avenir = sans_comportements()
    racine = s.parametres.racine_donnees
    cor = ComptesRetraite(racine)
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE,
                                       cout.HORIZON)
    tetes = cout._tetes_par_poids(grille, population)
    bruts = cout._ponderation(s, "effectifs", GRILLE_DU_COUT, tetes=tetes)
    poids = cout._poids_par_groupe(bruts, grille, population, revalo, cor.decomposition,
                                  DepensesRetraite(racine), s.effectifs, tetes, prorata=True)
    parts = avenir.parts_pib_champ_cor(cor)
    return grille, population, revalo, poids, avenir, parts


def profil_du_pic(*, poids_fixes=None):
    """Ventiler la forme de la courbe du modèle, sans ventiler le COR.

    Le raccord au périmètre, la réversion et le minimum sont répartis au
    prorata des droits directs. Ne pas additionner les têtes entre régimes.
    Pour le test à poids constants, garder la conversion en points de PIB
    de chaque année et ne changer que les poids relatifs des profils.
    """
    grille, population, revalo, poids, avenir, parts = grille_du_pic()
    profils = {p.code: {} for p in GRILLE_DU_COUT}
    for an in (2035, 2038, 2045):
        montants = {code: 0.0 for code in profils}
        w = poids(an if poids_fixes is None else poids_fixes)
        survies = cout._survies_alignees(grille, w, an)
        for code, _, _, montant in cout._servies_par_regime(
                grille, population, an, w, revalo, survies, prorata=True):
            montants[code] += montant
        masse = avenir.service[an].masse
        if poids_fixes is None and not isclose(somme_ordonnee(montants.values()), masse, rel_tol=1e-12):
            raise AssertionError(f"Les masses des profils divergent du total de {an}")
        for code, montant in montants.items():
            profils[code][an] = 100 * parts[an] * montant / masse
    return profils


def courbure(serie):
    """Excès du point 2038 sur la droite reliant 2035 à 2045."""
    return serie[2038] - 0.7 * serie[2035] - 0.3 * serie[2045]


def afficher_pic():
    profils = profil_du_pic()
    print("Profil                                2035      2038      2045   Au-dessus de la droite")
    for code, serie in sorted(profils.items(), key=lambda item: -courbure(item[1])):
        print(f"{code:36} {serie[2035]:9.5f} {serie[2038]:9.5f} {serie[2045]:9.5f} {courbure(serie):+10.6f}")
    part = somme_ordonnee(courbure(profils[p.code]) for p in GRILLE_DU_COUT if p.interruptions_relatives)
    total = somme_ordonnee(courbure(serie) for serie in profils.values())
    cor = ComptesRetraite(Parametres().racine_donnees)
    officiel = courbure({an: 100 * cor.depense(an) for an in (2035, 2038, 2045)})
    print(f"Modèle {total:+.6f}, dont profils avec interruption {part:+.6f} point.")
    print(f"COR {officiel:+.6f}, différence {total - officiel:+.6f} point.")
    fixes = profil_du_pic(poids_fixes=2035)
    constante = somme_ordonnee(courbure(serie) for serie in fixes.values())
    print(f"Modèle à poids de 2035 constants {constante:+.6f}, différence au COR {constante - officiel:+.6f}.")


def afficher_ecarts():
    serie = {l.annee: l for l in comparer_cor()}
    print("Année    Avant   Interruptions   Autres   Après   Sans facteur de durée")
    for e in serie.values():
        print(f"{e.annee} {e.avant:+9.5f} {e.interruptions:+13.5f} {e.autres:+9.5f}"
              f" {e.apres:+9.5f} {e.sans_facteur:+11.5f}")
    for champ in ("avant", "interruptions", "autres", "apres", "sans_facteur"):
        ecarts = {an: getattr(l, champ) for an, l in serie.items()}
        pic = courbure(ecarts)
        print(f"Écart à la droite 2035–2045 en 2038, {champ} {pic:+.6f} point.")
    for periode in (range(2035, 2046), range(2025, 2071)):
        avant, apres = (mean(abs(getattr(serie[an], champ)) for an in periode)
                        for champ in ("avant", "apres"))
        print(f"Écart absolu moyen {periode[0]}–{periode[-1]} de {avant:.6f} à {apres:.6f} point.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    groupe = parser.add_mutually_exclusive_group()
    groupe.add_argument("--csv", action="store_true", help="Détail par profil")
    groupe.add_argument("--cor", action="store_true", help="Effets sur la dépense comparable au COR")
    groupe.add_argument("--eic", action="store_true", help="Confrontation aux débuts de carrière de l’EIC")
    groupe.add_argument("--pic", action="store_true", help="Décomposition du pic par profil")
    args = parser.parse_args()
    if args.cor:
        afficher_ecarts()
    elif args.pic:
        afficher_pic()
    elif args.eic:
        print("Génération   Trimestres EIC à 30 ans   Chômage EIC à 45 ans   Chômage explicite grille (max.)")
        for an, cumul, chomage, plafond in confronter_eic(list(calculer_lignes())):
            print(f"{an:10} {cumul:25.1f} {chomage:21.1f} {plafond:32.2f}")
    elif args.csv:
        sortie = csv.writer(sys.stdout, lineterminator="\n")
        sortie.writerow(f.name for f in fields(Ligne))
        sortie.writerows(astuple(l) for l in calculer_lignes())
    else:
        lignes = list(calculer_lignes())
        print("Génération   Requis   Grille   Cible   Ancien   Corrigé   Effet des profils interrompus (trim.)")
        for an in sorted({l.generation for l in lignes}):
            groupe_an = [l for l in lignes if l.generation == an]
            l = groupe_an[0]
            impact = somme_ordonnee(r.contribution for r in groupe_an if r.interruptions)
            print(f"{an:10} {l.requis:8} {l.moyenne:8.2f} {l.cible:7.2f} {l.ancien:8.4f}"
                  f" {l.corrige:8.4f} {impact:+8.3f}")


if __name__ == "__main__":
    main()
