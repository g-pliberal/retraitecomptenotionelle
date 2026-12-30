"""Premiers départs de la grille, comparés aux publications du COR et de la DREES.

Les témoins servent au diagnostic. Chaque ligne représente un profil d'une
génération, daté à sa première liquidation pour une naissance en janvier.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.facteurs_depense import _partis
from retraite_notionnelle.somme import somme_ordonnee

TEMOINS = Path(__file__).resolve().parents[1] / "tests" / "temoins"
COR = TEMOINS / "cor_age_depart_generations_2026.json"
DREES = TEMOINS / "drees_panorama_2026_solde.json"
GENERATIONS = RACINE_DONNEES / "reference" / "macro" / "retraites_generations.csv"


def _par_generation(lignes):
    groupes = defaultdict(list)
    for ligne in lignes:
        groupes[ligne.generation].append(ligne)
    return groupes


def ages_cor(lignes) -> dict[int, tuple[float, float]]:
    """Âge moyen en années, par génération publiée à la figure 4.5 de juin 2026.

    Le COR compte aussi les liquidants décédés avant 66 ans. Comme dans
    facteurs_depense.ages_moyens_de_depart, les poids à 65 ans fixent la
    composition des profils, sans pondération supplémentaire par les survies.
    """
    ages = json.loads(COR.read_text(encoding="utf-8"))["age_moyen_de_depart"]
    # La génération 1954 figure dans les deux séries, au même âge.
    publies = ages["projete"] | ages["observe"]
    resultat = {}
    for g, profils in sorted(_par_generation(lignes).items()):
        if not 1930 <= g <= 2000 or str(g) not in publies:
            continue
        total = somme_ordonnee(p.poids_65 for p in profils)
        if total > 0:
            mois = somme_ordonnee(p.poids_65 * p.age_mois for p in profils)
            resultat[g] = (mois / total / 12, publies[str(g)])
    return resultat


def _classes(generation):
    """Nom de la classe DREES et premier âge révolu qu'elle contient."""
    debut = (("moins_55", 0), ("55", 55), ("56_59", 56), ("60", 60), ("61", 61), ("62", 62))
    if generation == 1953:
        return debut + (("63_65", 63), ("66", 66), ("67_plus", 67))
    return debut + (("63_64", 63), ("65", 65), ("66_plus", 66))


def classes_drees(lignes) -> dict[tuple[int, str], tuple[float, float]]:
    """Répartition des survivants à 67 ans par âge de première liquidation, en %.

    La fiche 16 du panorama 2026 donne les générations paires de 1930 à
    1952 au graphique 5 et celle de 1953 au tableau 1. Conserver les valeurs
    publiées, dont les arrondis portent le total de 1953 à 102 %.
    """
    with GENERATIONS.open(encoding="utf-8") as flux:
        publies = {(int(r["generation"]), r["modalite"]): float(r["valeur"])
                   for r in csv.DictReader(l for l in flux if not l.startswith("#"))
                   if r["champ"] == "age_premiere_liquidation" and r["regime"] == "tous_regimes"
                   and r["sexe"] == "ensemble" and r["indicateur"] == "part_pct"}
    groupes = _par_generation(lignes)
    resultat = {}
    for g in sorted({g for g, _ in publies} & groupes.keys()):
        total = somme_ordonnee(p.poids_67 for p in groupes[g])
        if total <= 0:
            continue
        classes = _classes(g)
        poids = defaultdict(list)
        for p in groupes[g]:
            nom = next(nom for nom, age in reversed(classes) if p.age_mois >= 12 * age)
            poids[nom].append(p.poids_67)
        for nom, _ in classes:
            resultat[g, nom] = (100 * somme_ordonnee(poids[nom]) / total, publies[g, nom])
    return resultat


def taux_2024(lignes) -> dict[int, tuple[float, float, float, float]]:
    """Flux et stocks en % des résidents de chaque âge atteint en 2024.

    Les taux de premiers départs viennent de la DREES (fiche 16, graphique 1)
    et les taux de retraités au 31 décembre du COR (figure 4.6). Répartir les
    naissances uniformément sur l'année comme dans facteurs_depense.parts_parties.
    Le flux de la grille est la hausse de la part partie d'une même génération
    entre les deux fins d'année, toutes ses premières liquidations confondues.
    """
    stocks = json.loads(COR.read_text(encoding="utf-8"))["retraites_par_age_en_2024"]["ensemble"]
    drees = json.loads(DREES.read_text(encoding="utf-8"))["valeurs"]["16_graphique_1"]
    groupes = _par_generation(lignes)
    resultat = {}
    for age in range(50, 71):
        profils = groupes.get(2024 - age, ())
        total = somme_ordonnee(p.poids_65 for p in profils)
        if total <= 0:
            continue
        avant = somme_ordonnee(p.poids_65 * _partis(2023, p.annee, p.mois) for p in profils)
        apres = somme_ordonnee(p.poids_65 * _partis(2024, p.annee, p.mois) for p in profils)
        flux = drees["primo_ensemble_2024"][str(age)]["valeur"]
        resultat[age] = (100 * (apres - avant) / total, flux, 100 * apres / total,
                         100 * stocks[str(age)])
    return resultat


def avant_age_legal(lignes, *, etaler_naissances=True):
    """Part déjà partie au 31 décembre de chaque âge publié par le COR, figure 4.7.

    Le champ est celui des résidents de France. Comme pour la figure 4.6,
    les profils conservent leurs poids à 65 ans dans toute la génération.
    Les âges disponibles varient avec l'âge légal de la génération.
    """
    source = json.loads(COR.read_text(encoding="utf-8"))["retraites_avant_l_age_legal"]
    resultat = {}
    for g, profils in sorted(_par_generation(lignes).items()):
        total = somme_ordonnee(p.poids_65 for p in profils)
        if total <= 0:
            continue
        for age, taux in source.items():
            if str(g) not in taux:
                continue
            an = g + int(age)
            partis = somme_ordonnee(
                p.poids_65 * _partis(an, p.annee, p.mois if etaler_naissances else None)
                for p in profils)
            resultat[g, int(age)] = (100 * partis / total, 100 * taux[str(g)])
    return resultat
