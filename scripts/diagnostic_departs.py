"""Premières liquidations de droit direct, génération, âge et année de départ.

    python scripts/diagnostic_departs.py
    python scripts/diagnostic_departs.py --csv flux
    python scripts/diagnostic_departs.py --calendrier
    python scripts/diagnostic_departs.py --entree

Ce relevé historique isole l'étalement des naissances. Chaque profil
conserve sa règle de départ initiale. La comparaison des choix de
liquidation est traitée dans diagnostic_comportements.py.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import mean

from diagnostic_carrieres import grille_du_pic
from references_departs import ages_cor, avant_age_legal, classes_drees, taux_2024
from retraite_notionnelle import cout
from retraite_notionnelle.somme import somme_ordonnee


@dataclass(frozen=True)
class Ligne:
    """Une seule personne à la première ouverture, y compris si plusieurs caisses paient."""

    profil: str
    generation: int
    annee: int
    mois: int
    age_mois: int
    age_atteint: int
    population: float
    poids: float
    survie: float
    effectif: float
    dates: tuple[tuple[int, int], ...]
    poids_65: float
    poids_67: float


def calculer_lignes(donnees=None):
    """Janvier de référence pour dater les droits. Les stocks sont au 31 décembre.

    Pour la moyenne COR, fixer les poids à 65 ans comme facteurs_depense,
    sans exclure les décès avant 66 ans. Pour l'EIR 2020, pondérer les
    survivants à 67 ans, âge atteint par la génération 1953. Les autres
    générations sont comparées au même âge, à titre indicatif.
    """
    grille, population, _, poids, _, _ = donnees or grille_du_pic()
    par_annee = defaultdict(list)
    for p in grille:
        for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
            g = p.generation + i
            if 1930 <= g <= 2000:
                par_annee[p.liquidation(i)].append((g, p, i))
    lignes = []
    for an, entrees in sorted(par_annee.items()):
        w = poids(an)
        alignees = cout._survies_alignees(grille, w, an)
        for g, p, i in entrees:
            mois = p.calendrier[i + cout._DEMI_TRANCHE]
            dates = tuple((d.annee, d.mois) for d in p.droits(i) or () if d.montant > 0)
            if not dates or min(dates) != (an, mois):
                raise ValueError(f"Première ouverture incohérente pour {p.code} né en {g}")
            n = population.effectif(an - g, an)
            survie = alignees.get((p.code, p.generation, i), 1.0)
            lignes.append(Ligne(
                p.code, g, an, mois, 12 * (an - g) + mois - 1, an - g, n, w[p.code],
                survie, n * w[p.code] * survie, dates, poids(g + 65)[p.code],
                poids(g + 67)[p.code] * p.survie(i, g + 67)))
    return lignes


def par_generation(lignes):
    """Contrôle des effectifs à la date nominale de janvier, avant étalement.

    Seul premiers_departs répartit les entrées entre exercices et utilise
    les poids de chacune des deux clôtures correspondantes.
    """
    groupes = defaultdict(list)
    for l in lignes:
        groupes[l.generation].append(l)
    resultat = {}
    for g, groupe in sorted(groupes.items()):
        total = somme_ordonnee(l.effectif for l in groupe)
        if total <= 0:
            raise ValueError(f"Génération {g} sans effectif")
        mois = somme_ordonnee(l.age_mois * l.effectif for l in groupe)
        resultat[g] = total, mois / (12 * total)
    return resultat


NOTE = (Path(__file__).resolve().parents[1] / "docs" / "mesures" / "197"
        / "2026-12-29-les-premiers-departs")
OBSERVEES = range(2004, 2025)
PROJETEES = range(2035, 2046)
AGES = range(50, 71)


def taux_drees():
    """Graphique 2 de la fiche 16. Les dénominateurs sont les résidents de chaque âge."""
    releve = NOTE.with_name(NOTE.name + "-drees.csv")
    taux = {}
    with releve.open(encoding="utf-8") as source:
        for ligne in csv.DictReader(source):
            y, age = int(ligne["annee"]), int(ligne["age_au_31_decembre"])
            if y - age != int(ligne["generation"]) or (y, age) in taux:
                raise ValueError(f"Génération incohérente ou en double en {y} à {age} ans")
            taux[y, age] = float(ligne["taux_france_pct"])
    if taux.keys() != {(y, age) for y in OBSERVEES for age in AGES}:
        raise ValueError("Série annuelle DREES incomplète")
    return taux


def premiers_departs(donnees, annees):
    """Nouveaux retraités au 31 décembre par année et âge atteint.

    Appliquer les deux fractions à la même génération avant multiplication
    par les survivants et les poids de l'année. La différence de deux
    stocks annuels contiendrait aussi les décès et les variations de poids.
    Le taux n'est pas normalisé entre âges.
    """
    grille, population, _, poids, _, _ = donnees
    for an in annees:
        w = poids(an)
        alignees = cout._survies_alignees(grille, w, an)
        parts = defaultdict(float)
        for p in grille:
            for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
                depart = p.liquidation(i)
                if an != depart and an != depart + 1:
                    continue
                mois = p.mois_de_depart(i)
                fraction = cout._partie(an, depart, mois) - cout._partie(an - 1, depart, mois)
                survie = alignees.get((p.code, p.generation, i), 1.0)
                parts[an - p.generation - i] += fraction * w[p.code] * survie
        # Publier aussi les cases vides des 50–70 ans et ne perdre aucun
        # départ hors de ces âges, en particulier celui des militaires.
        for age in sorted(set(AGES) | {a for a, part in parts.items() if part}):
            yield an, age, population.effectif(age, an), 100 * parts[age]


@dataclass(frozen=True)
class Flux:
    annee: int
    age: int
    population: float
    avant: float
    apres: float
    drees: float | None

    def personnes(self, taux):
        return self.population * taux / 100


def comparer_flux(avant, apres):
    annees = (*OBSERVEES, *PROJETEES)
    grille = {(y, age): (n, t) for y, age, n, t in premiers_departs(avant, annees)}
    corrigee = {(y, age): (n, t) for y, age, n, t in premiers_departs(apres, annees)}
    drees = taux_drees()
    for cle in sorted(grille.keys() | corrigee.keys()):
        n = (grille.get(cle) or corrigee[cle])[0]
        if cle in corrigee and n != corrigee[cle][0]:
            raise ValueError(f"Pyramides différentes pour {cle}")
        yield Flux(*cle, n, grille.get(cle, (0, 0))[1], corrigee.get(cle, (0, 0))[1], drees.get(cle))


def bilan_flux(lignes):
    par_an = defaultdict(list)
    for ligne in lignes:
        par_an[ligne.annee].append(ligne)
    for an, cases in sorted(par_an.items()):
        observe = an in OBSERVEES
        if observe:
            cases = [l for l in cases if l.drees is not None]
        def total(nom):
            return somme_ordonnee(l.personnes(getattr(l, nom)) for l in cases)
        yield an, total("avant"), total("apres"), total("drees") if observe else None


def afficher(lignes, flux):
    ages = ages_cor(lignes)
    print("Génération    Grille    COR    Écart en mois")
    for g, (modele, cor) in ages.items():
        if 1968 <= g <= 1980 or g == 1953:
            print(f"{g:10}  {modele:8.3f} {cor:7.3f} {12 * (modele - cor):+10.2f}")
    print("Premiers départs de résidents, 50–70 ans en observation, tous âges en projection")
    print("Année    Janvier    Douze mois    DREES × pyramide")
    totaux = list(bilan_flux(flux))
    for an, avant, apres, ref in totaux:
        cible = f"{ref:15.0f}" if ref is not None else "              —"
        print(f"{an}   {avant:9.0f}   {apres:10.0f} {cible}")
    for indice, nom in ((1, "Janvier"), (2, "Douze mois")):
        erreur = mean(abs(t[indice] - t[3]) for t in totaux if t[3] is not None)
        precoce = mean(t[indice] for t in totaux if 2036 <= t[0] <= 2038)
        tardive = mean(t[indice] for t in totaux if 2039 <= t[0] <= 2045)
        print(f"{nom}, erreur annuelle absolue moyenne {erreur:.1f} personnes, "
              f"2036–38 moins 2039–45 {precoce - tardive:+.1f} par an")


def ecrire(sortie, mode, lignes, flux):
    csv_out = csv.writer(sortie, lineterminator="\n")
    def ligne(*valeurs):
        csv_out.writerow("" if v is None else f"{v:.8f}" if isinstance(v, float) else v for v in valeurs)

    if mode == "generations":
        ligne("generation", "grille_janvier_ans", "grille_douze_mois_ans", "cor_ans", "ecart_apres_mois")
        initial = ages_cor(lignes[0])
        for g, (modele, ref) in ages_cor(lignes[1]).items():
            ligne(g, initial[g][0], modele, ref, (modele - ref) * 12)
    elif mode == "anticipes":
        ligne("generation", "age_atteint", "deja_partis_avant_pct", "deja_partis_apres_pct", "cor_pct")
        depart = avant_age_legal(lignes[0], etaler_naissances=False)
        for (g, age), (apres, ref) in avant_age_legal(lignes[1]).items():
            ligne(g, age, depart[g, age][0], apres, ref)
    elif mode == "classes":
        ligne("generation", "age_revolu", "avant_pct", "apres_pct", "drees_pct")
        depart = classes_drees(lignes[0])
        for (g, classe), (apres, ref) in classes_drees(lignes[1]).items():
            ligne(g, classe, depart[g, classe][0], apres, ref)
    elif mode == "2024":
        ligne("age_atteint", "generation", "flux_grille_pct", "flux_drees_pct",
              "stock_grille_pct", "stock_cor_pct")
        for age, mesures in taux_2024(lignes[1]).items():
            ligne(age, 2024 - age, *mesures)
    else:
        ligne("annee", "age_atteint", "generation", "residents", "taux_avant_pct", "taux_apres_pct",
              "taux_drees_pct", "departs_avant", "departs_apres", "drees_sur_pyramide")
        for f in flux:
            ligne(f.annee, f.age, f.annee - f.age, f.population, f.avant, f.apres, f.drees,
                  f.personnes(f.avant), f.personnes(f.apres),
                  None if f.drees is None else f.personnes(f.drees))


def effet_calendrier(avant, apres):
    """Séparer l'étalement puis le recalage, à raccord comparable dans les trois cas.

    La variante intermédiaire conserve les poids et durées du calendrier
    initial, y compris à l'ancrage en 2024. C'est un diagnostic comptable,
    pas un calage satisfaisant les cibles des régimes.
    """
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.equilibre import ComptesRetraite

    cor = ComptesRetraite(RACINE_DONNEES)
    intermediaire = (cout._grille_de_service(avant[0]), *avant[1:])

    def bilan(donnees):
        grille, population, revalo, poids, avenir, _ = donnees
        rapports = {}
        for an, rapport in avenir.rapport_service.items():
            masses, _, _ = cout._masses(grille, population, an, poids(an), revalo,
                                         actuel_seul_au_prorata=True)
            rapports[an] = rapport * masses["actuel"] / avenir.service[an].masse
        parts = replace(avenir, rapport_service=rapports).parts_pib_champ_cor(cor)
        entrees = defaultdict(list)
        for an, _, n, taux in premiers_departs(donnees, PROJETEES):
            entrees[an].append(n * taux / 100)
        return {an: (somme_ordonnee(entrees[an]), 100 * (parts[an] - cor.depense(an)))
                for an in PROJETEES}

    etapes = [bilan(grille) for grille in (avant, intermediaire, apres)]
    for an in PROJETEES:
        flux, ecarts = zip(*(e[an] for e in etapes), strict=True)
        yield an, flux, ecarts


def sensibilite_entree(donnees):
    """Décaler l'entrée dans la vie active selon l'EIC 2017, à poids de cohorte fixes.

    La médiane du premier trimestre cotisé est celle des affiliés avant
    23 ans. Appliquer son déplacement depuis 1960 aux cas du même champ
    qui partent au taux plein. Le moteur individuel recalcule les dates.
    Conserver les poids à 65 ans dans les deux colonnes pour isoler les
    changements de calendrier. Aucun de ces flux ne pilote la dépense.
    """
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.config import Parametres
    from retraite_notionnelle.facteurs_depense import dates_des_departs

    grille, population, _, poids, _, _ = donnees
    cas = tuple(c for c in GRILLE_DU_COUT if c.age_debut < 23 and c.regle_liquidation == "taux_plein")
    codes = {c.code for c in cas}
    centres = tuple(range(1960, 2001, 5))
    variantes = dates_des_departs(Parametres(), entree_depuis=1960, cas_types=cas,
                                   generations=centres)
    flux = {an: [0., 0.] for an in PROJETEES}
    ages = defaultdict(lambda: [0., 0.])
    for p in grille:
        if p.generation not in centres:
            continue
        for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
            g = p.generation + i
            part = poids(g + 65)[p.code]
            initial = p.liquidation(i), p.calendrier[i + cout._DEMI_TRANCHE]
            autre = initial
            if p.code in codes:
                date = variantes[p.code, p.generation, i]
                autre = date.annee, date.mois
            for j, (an, mois) in enumerate((initial, autre)):
                ages[g][j] += part * (an - g + (mois - 1) / 12)
                for y, fraction in ((an, (13 - mois) / 12), (an + 1, (mois - 1) / 12)):
                    if y in flux:
                        flux[y][j] += part * fraction * population.effectif(y - g, y)
    return ages, flux


def main():
    options = argparse.ArgumentParser(description=__doc__)
    mode = options.add_mutually_exclusive_group()
    mode.add_argument("--calendrier", action="store_true", help="Isoler le calendrier du recalage")
    mode.add_argument("--entree", action="store_true", help="Sensibilité à l’entrée dans l’emploi")
    mode.add_argument("--csv", choices=("generations", "anticipes", "classes", "2024", "flux"))
    args = options.parse_args()
    if args.entree:
        donnees = grille_du_pic()
        ages, flux = sensibilite_entree(donnees)
        cor = ages_cor(calculer_lignes(donnees))
        print("Génération   Grille   Entrée EIC   COR")
        for g in range(1968, 1981):
            print(f"{g}       {ages[g][0]:7.3f} {ages[g][1]:10.3f} {cor[g][1]:7.3f}")
        print("À poids fixes par génération, année, départs de la grille, variante EIC")
        for an, (initial, eic) in flux.items():
            print(f"{an}   {initial:10.0f}   {eic:10.0f}")
        return
    avant, apres = grille_du_pic(etaler_naissances=False), grille_du_pic()
    if args.calendrier:
        print("Premiers départs et écarts en points de PIB, avant, calendrier seul, après recalage")
        for an, flux, ecarts in effet_calendrier(avant, apres):
            print(an, *(f"{n:10.1f}" for n in flux), *(f"{v:+12.8f}" for v in ecarts))
        return
    lignes = calculer_lignes(avant), calculer_lignes(apres)
    flux = list(comparer_flux(avant, apres))
    if args.csv:
        ecrire(sys.stdout, args.csv, lignes, flux)
    else:
        afficher(lignes[1], flux)


if __name__ == "__main__":
    main()
