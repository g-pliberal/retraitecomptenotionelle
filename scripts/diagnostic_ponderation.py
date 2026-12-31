"""Poids des profils et renouvellement des générations autour de 2038.

    python scripts/diagnostic_ponderation.py
    python scripts/diagnostic_ponderation.py --csv
    python scripts/diagnostic_ponderation.py --survies
    python scripts/diagnostic_ponderation.py --entrees
    python scripts/diagnostic_ponderation.py --demographie
    python scripts/diagnostic_ponderation.py --controles
    python scripts/diagnostic_ponderation.py --controles-comportements
    python scripts/diagnostic_ponderation.py --cor

Le comparatif des premiers départs étale les naissances sur l'année avant
la prise en compte des choix de liquidation. Les deux relevés historiques
--entrees et --demographie gardent les naissances en janvier et les poids
et survies de 2035.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import astuple, dataclass, fields, replace
from math import isclose
from pathlib import Path

from diagnostic_carrieres import courbure, grille_du_pic
from diagnostic_comportements import grille_corrigee, sans_comportements
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle import cout
from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.depenses import DepensesRetraite, GROUPES_DES_COMPTES
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.somme import somme_ordonnee

DATES = (2035, 2038, 2045)
EFFETS = ("renouvellement", "ponderation", "interaction", "total")


@dataclass(frozen=True)
class Ligne:
    """Masse par unité de poids et contributions en points de PIB.

    Le départ est la première année de liquidation de la cohorte. Selon
    leur mois de naissance, ses membres peuvent partir l'année suivante.
    """

    profil: str
    generation: int
    depart: int
    annee: int
    poids_initial: float
    poids: float
    masse_initiale: float
    masse: float
    renouvellement: float
    ponderation: float
    interaction: float
    total: float


def calculer_lignes() -> list[Ligne]:
    """Distinguer ce qui change dans le poids de ce qui change dans la masse.

    Le poids effectif comprend la correction de survie du profil dans
    sa génération. La masse sans poids comprend la population moyenne,
    les pensions réellement dues et la conversion de l'année en points
    de PIB. Une pension non encore liquidée a une masse nulle.
    """
    grille, population, revalo, poids, avenir, parts = grille_du_pic()
    couples = {}
    lignes = []
    for an in DATES:
        w = poids(an)
        survies = cout._survies_alignees(grille, w, an)
        coeff = cout._coefficients_verses(revalo, an)
        facteur = 100 * parts[an] / avenir.service[an].masse
        debut = len(lignes)
        for p in grille:
            for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
                g = p.generation + i
                depart = p.liquidation(i)
                if depart > DATES[-1]:
                    continue
                part = w.get(p.code, 0.0) * survies.get((p.code, p.generation, i), 1.0)
                masse = 0.0
                if depart <= an:
                    droits = p.droits(i)
                    mois = p.mois_de_depart(i)
                    if droits is None:
                        # Même repli que la grille sur les générations anciennes.
                        duree = (cout._servie(an, depart, mois) if mois is not None else
                                 cout._prorata_liquidation(an, depart,
                                                           p.calendrier[i + cout._DEMI_TRANCHE]))
                        pension = (p.pensions["actuel"] * cout.coefficient_servi(
                            p.parts_regimes, revalo, depart, an) * duree)
                    else:
                        pension = somme_ordonnee(d.versement(an, mois is not None, coeff)
                                                for d in droits)
                    masse = facteur * population.moyen(an - g, an) * p.completude(i) * pension
                if an == DATES[0]:
                    couples[p.code, g] = part, masse
                initial, base = couples[p.code, g]
                lignes.append(Ligne(
                    p.code, g, depart, an, initial, part, base, masse,
                    initial * (masse - base), (part - initial) * base,
                    (part - initial) * (masse - base), part * masse))
        total = somme_ordonnee(l.total for l in lignes[debut:])
        if not isclose(total, 100 * parts[an], rel_tol=1e-12):
            raise AssertionError(f"Les générations ne reconstituent pas la dépense de {an}")
    return lignes


def bilan(lignes):
    """Excès du point 2038 sur la droite joignant 2035 à 2045."""
    par_an = defaultdict(list)
    for ligne in lignes:
        par_an[ligne.annee].append(ligne)
    return {nom: courbure({an: somme_ordonnee(getattr(l, nom) for l in par_an[an])
                           for an in DATES}) for nom in EFFETS}


def afficher(lignes):
    groupes = (
        ("Cohortes entamées fin 2035", [l for l in lignes if l.depart <= 2035]),
        ("Premiers départs de 2036 à 2038", [l for l in lignes if 2035 < l.depart <= 2038]),
        ("Premiers départs de 2039 à 2045", [l for l in lignes if 2038 < l.depart]),
        ("Ensemble", lignes),
    )
    print("Courbure du modèle en points de PIB, base 2035")
    print(f"{'':38}", *(f"{nom:>16}" for nom in EFFETS))
    profils = defaultdict(list)
    for l in lignes:
        profils[l.profil].append(l)
    for nom, groupe in (*groupes, *profils.items()):
        print(f"{nom:38}", *(f"{v:+16.8f}" for v in bilan(groupe).values()))


def _conversion_janvier(grille, population, revalo, poids, avenir):
    """Retrouver les points de PIB par euro du relevé de janvier.

    Le raccord dépend des masses de 2024 et 2025, la première année de
    projection servant à isoler le minimum. Recalculer ces deux exercices
    et les onze années du relevé avec leurs poids annuels. Seul le calcul
    des entrants conserve les poids de 2035.
    """
    annees = range(DATES[0], DATES[-1] + 1)
    debut = avenir.premiere_annee_projetee
    rapports = avenir.rapport_service.copy()
    masses = {}
    for an in (debut - 1, debut, *annees):
        totaux, _, _ = cout._masses(grille, population, an, poids(an), revalo,
                                    actuel_seul_au_prorata=True)
        masses[an] = totaux["actuel"]
        rapports[an] *= masses[an] / avenir.service[an].masse
    janvier = replace(avenir, rapport_service=rapports)
    parts = janvier.parts_pib_champ_cor(ComptesRetraite(RACINE_DONNEES))
    return {an: 100 * parts[an] / masses[an] for an in annees}


def _entrees():
    """Naissances en janvier, poids et survie relative de 2035.

    Une personne au premier départ. Le montant mensuel à l'ouverture
    ne comprend que les pensions déjà ouvertes. Le montant du premier
    exercice inclut les mois réellement dus et les revalorisations.
    """
    grille, population, revalo, poids, avenir, _ = grille_du_pic(etaler_naissances=False)
    conversion = _conversion_janvier(grille, population, revalo, poids, avenir)
    w = poids(DATES[0])
    survies = cout._survies_alignees(grille, w, DATES[0])
    coefficients = {an: cout._coefficients_verses(revalo, an) for an in range(DATES[0], DATES[-1]+1)}
    for p in grille:
        for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
            an = p.liquidation(i)
            if an not in coefficients:
                continue
            g = p.generation + i
            part = w[p.code] * survies.get((p.code, p.generation, i), 1.0)
            personnes = population.moyen(an - g, an)
            n = personnes * part
            droits = p.droits(i)
            mois = p.calendrier[i + cout._DEMI_TRANCHE]
            ouverture = somme_ordonnee(d.montant for d in droits if (d.annee, d.mois) == (an, mois))
            verse = somme_ordonnee(d.versement(an, False, coefficients[an]) for d in droits)
            masse = n * p.completude(i) * verse * conversion[an]
            yield (an, p.code, g, n, ouverture * p.completude(i) / 12, masse), personnes, part


def entrees():
    for ligne, _, _ in _entrees():
        yield ligne


def demographie():
    """Ventiler la différence des flux 2036–2038 moins 2039–2045 des nés en janvier.

    Pour chaque profil, n = population de la génération × poids effectif.
    Même à poids et survies de 2035, la survie relative dépend de la
    génération. Partager l'interaction entre les deux facteurs à parts égales.
    """
    profils = defaultdict(dict)
    for (an, code, g, n, _, _), population, part in _entrees():
        if an in profils[code]:
            raise ValueError(f"Plusieurs départs de {code} en {an}")
        profils[code][an] = an - g, population, part, n
    debut, milieu, fin = DATES
    for code, annees in sorted(profils.items()):
        age, p0, w0, n0 = annees[debut]
        volume = survie = total = 0.0
        for an in range(debut + 1, fin + 1):
            atteint, p, w, n = annees[an]
            if atteint != age:
                raise ValueError(f"L’âge atteint par {code} change en {an}")
            facteur = 1 / (milieu - debut) if an <= milieu else -1 / (fin - milieu)
            volume += facteur * (p - p0) * (w + w0) / 2
            survie += facteur * (w - w0) * (p + p0) / 2
            total += facteur * (n - n0)
        yield code, age, volume, survie, total


def croiser_poids_survies():
    """Découpler variation des profils et évolution de leur survie relative.

    Dans les quatre cas, les effectifs par génération, dates de départ,
    droits et coefficients de passage au PIB restent ceux de l'exercice.
    La normalisation des survies utilise les poids de la variante.
    """
    grille, population, revalo, poids, avenir, parts = grille_du_pic()
    courbes = {}
    for variables in (False, True):
        for vivants in (False, True):
            serie = {}
            for an in DATES:
                w = poids(an if variables else DATES[0])
                survies = cout._survies_alignees(grille, w, an if vivants else DATES[0])
                masses, _, _ = cout._masses(grille, population, an, w, revalo,
                                            alignees=survies, actuel_seul_au_prorata=True)
                serie[an] = 100 * parts[an] * masses["actuel"] / avenir.service[an].masse
            courbes[variables, vivants] = courbure(serie)
    return courbes


@dataclass(frozen=True)
class Controle:
    """Bénéficiaires du RCI hors de leur cible, puis plus grands écarts, en
    points de pourcentage : des parts de la dépense par groupe, et des
    proportions entre les profils des groupes sans indépendant. Enfin ce que
    le réglage du RCI déplace sans le tenir, en % : les retraités de l'année
    et les bénéficiaires de la Cnav."""

    annee: int
    rci: float
    ecart_groupes: float
    ecart_profils: float
    retraites: float
    cnav: float


def controler_calage(*, comportements=False):
    """Relire les contraintes à partir de la ventilation réellement servie.

    Les effectifs et les proportions de référence précèdent le calage du RCI,
    à survies réalignées. Les parts des groupes viennent du COR ou, avant
    2025, de la matrice du premier réglage sur les comptes de la DREES.
    Avec les comportements, une partie de la cohorte peut déjà percevoir
    une pension avant l'année de son premier taux plein.
    """
    grille, population, revalo, poids, avenir, _ = grille_corrigee() if comportements else grille_du_pic()
    s = SimulateurDeDonnees(Parametres())
    cor = ComptesRetraite(RACINE_DONNEES).decomposition
    tetes = cout._tetes_par_poids(grille, population)
    bruts = cout._ponderation(s, "effectifs", GRILLE_DU_COUT, tetes=tetes)
    initial = cout._poids_par_groupe(bruts, grille, population, revalo, cor,
                                     DepensesRetraite(RACINE_DONNEES), prorata=True)
    premier, dernier = cout._annees_du_cor(cor)
    comptes = {g: regimes for g, (_, regimes) in GROUPES_DES_COMPTES.items()}

    def mesurer(an, w, aligner):
        survies = cout._survies_alignees(grille, aligner, an)
        stocks, masses, profils = defaultdict(float), defaultdict(float), defaultdict(set)
        for code, regime, n, montant in cout._servies_par_regime(
                grille, population, an, w, revalo, survies, prorata=True):
            stocks[regime] += n
            masses[regime] += montant
            profils[regime].add(code)
        personnes = somme_ordonnee(
            w[p.code] * survies.get((p.code, p.generation, i), 1.0)
            * population.effectif(an - p.generation - i, an) * partie
            for p in grille for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1)
            if (partie := p.part_partie(i, an)) > 0)
        return personnes, stocks, masses, profils

    for an in sorted(avenir.service):
        cible = s.effectifs.beneficiaires_rci(an)
        if cible is None or an > dernier:
            continue
        sans = initial(an)
        w = poids(an)
        if min(w.values()) < 0 or not isclose(somme_ordonnee(w.values()), 1, rel_tol=0, abs_tol=1e-12):
            raise AssertionError(f"Poids invalides en {an}")
        n0, avant, _, _ = mesurer(an, sans, sans)
        n, apres, masses, profils = mesurer(an, w, w)
        if not isclose(n, avenir.service[an].beneficiaires, rel_tol=1e-12):
            raise AssertionError(f"Le nombre de retraités diverge en {an}")
        if an >= premier:
            groupes = cout.GROUPES_DU_MODELE
            cibles = {g: cor.valeur("depense_part_pib", g, an) for g in groupes}
        else:
            groupes = comptes
            _, _, depart, _ = mesurer(an, sans, bruts(an))
            cibles = {g: somme_ordonnee(depart[r] for r in membres)
                      for g, membres in groupes.items()}
        depenses = {g: somme_ordonnee(masses[r] for r in membres)
                    for g, membres in groupes.items()}
        base = somme_ordonnee(cibles.values())
        total = somme_ordonnee(depenses.values())
        ecart = max(abs(depenses[g] / total - cibles[g] / base) for g in groupes)
        ecarts = []
        for groupe, membres in groupes.items():
            codes = sorted(set().union(*(profils[r] for r in membres)))
            # Les complémentaires suivent les salariés, elles ne figent personne.
            if groupe != "complementaires" and not profils["rci"].intersection(codes):
                avant_rci, apres_rci = (somme_ordonnee(p[c] for c in codes) for p in (sans, w))
                ecarts.extend(abs(w[c] / apres_rci - sans[c] / avant_rci) for c in codes)
        yield Controle(an, apres["rci"] - cible, 100 * ecart, 100 * max(ecarts),
                       100 * (n / n0 - 1),
                       100 * (apres["regime_general"] / avant["regime_general"] - 1))


def ecrire_ecarts(flux):
    """Variation depuis le relevé précédent, au milliardième de point près."""
    note = (Path(__file__).resolve().parents[1] / "docs" / "mesures" / "197"
            / "2026-12-29-les-poids-et-les-generations-cor.csv")
    with note.open(encoding="utf-8") as source:
        avant = {int(r["annee"]): r for r in csv.DictReader(source)}
    cor = ComptesRetraite(RACINE_DONNEES)
    estime = sans_comportements().parts_pib_champ_cor(cor)
    if estime.keys() != avant.keys():
        raise ValueError("L'horizon du comparatif a changé")
    sortie = csv.writer(flux, lineterminator="\n")
    sortie.writerow(("annee", "cor_pct_pib", "modele_avant_pct_pib", "modele_apres_pct_pib",
                     "ecart_avant_pt", "ecart_apres_pt", "variation_pt"))
    for an, part in estime.items():
        cible = 100 * cor.depense(an)
        if not isclose(cible, float(avant[an]["cor_pct_pib"]), rel_tol=0, abs_tol=1e-9):
            raise ValueError(f"{an}, la référence COR a changé")
        ancien = float(avant[an]["modele_apres_pct_pib"])
        ecart = 100 * part - cible
        sortie.writerow([an, *(f"{v:.9f}" for v in (
            cible, ancien, 100 * part, ancien - cible, ecart, 100 * part - ancien))])


def main():
    options = argparse.ArgumentParser(description=__doc__)
    mode = options.add_mutually_exclusive_group()
    mode.add_argument("--csv", action="store_true", help="Un profil et une génération par ligne")
    mode.add_argument("--cor", action="store_true", help="Comparer les 46 années au relevé précédent")
    mode.add_argument("--survies", action="store_true", help="Distinguer poids et survies")
    mode.add_argument("--controles", action="store_true", help="Résidus des contraintes par année")
    mode.add_argument("--controles-comportements", action="store_true",
                      help="Résidus après prise en compte des choix de liquidation")
    mode.add_argument("--entrees", action="store_true",
                      help="Premiers départs des nés en janvier aux poids fixes de 2035")
    mode.add_argument("--demographie", action="store_true",
                      help="Taille des générations nées en janvier aux poids fixes de 2035")
    args = options.parse_args()
    if args.cor:
        ecrire_ecarts(sys.stdout)
    elif args.survies:
        for (p, s), valeur in croiser_poids_survies().items():
            print(f"Poids {'annuels' if p else 'fixes'}, survies {'annuelles' if s else 'fixes'}"
                  f"  {valeur:+.8f} point de PIB")
    elif args.controles or args.controles_comportements:
        sortie = csv.writer(sys.stdout, lineterminator="\n")
        sortie.writerow([f.name for f in fields(Controle)])
        sortie.writerows(map(astuple, controler_calage(comportements=args.controles_comportements)))
    elif args.demographie:
        sortie = csv.writer(sys.stdout, lineterminator="\n")
        sortie.writerow(("profil", "age_atteint", "population", "survie_relative", "ecart_annuel"))
        sortie.writerows(demographie())
    elif args.entrees:
        sortie = csv.writer(sys.stdout, lineterminator="\n")
        sortie.writerow(("annee", "profil", "generation", "effectif_moyen", "mensuel_eur_2026",
                         "premier_exercice_pt_pib"))
        sortie.writerows(sorted(entrees()))
    elif args.csv:
        sortie = csv.writer(sys.stdout, lineterminator="\n")
        sortie.writerow([f.name for f in fields(Ligne)])
        sortie.writerows(map(astuple, calculer_lignes()))
    else:
        afficher(calculer_lignes())


if __name__ == "__main__":
    main()
