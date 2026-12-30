"""Masquer successivement les tables de mortalité de 2007 à 2023.

    python scripts/diagnostic_raccord_mortalite.py > docs/mesures/197/2026-12-30-mortalite-raccord.csv

Comme pour le raccord de 2025, seule e60 est connue pour l'année masquée.
Les deux années voisines fournissent les quotients par âge et, pour la
loi de Gompertz-Makeham, l'interpolation de e65. Il s'agit d'un contrôle
d'interpolation, avec deux tables observées de part et d'autre du trou.
En 2025 la seconde table est une projection de l'INSEE.
"""
from __future__ import annotations

import csv
import sys
from math import sqrt
from statistics import mean

import mortalite_reversion as mr
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.mortalite import DonneesMortalite, _calibrer

METHODES = ("loi", "pont", "pont_recale")


def prevoir(mort, an, sexe):
    """Calculer les trois tables avant de consulter les quotients masqués."""
    e60 = mort._e60[sexe].brut(an)
    e65 = mean(mort._e65[sexe].brut(y).valeur for y in (an - 1, an + 1))
    # mort.loi(an, sexe) utiliserait les quotients et la vraie e65 de l'année.
    loi = _calibrer(e60.valeur, e65, an, sexe, e60.fiabilite, quotients=None)
    survies = [sqrt(mort.survie_annuelle(a, an - 1, sexe) * mort.survie_annuelle(a, an + 1, sexe))
               for a in range(60, 120)]
    k = mr.exposant(survies, e60.valeur)
    return {a: (1 - loi.survie(a, 1), 1 - p, 1 - p**k)
            for a, p in enumerate(survies, 60)}


def diagnostic(mort):
    """Une ligne par triplet de quotients observés, à âge exact et sexe fixés."""
    observations = mort._quotients_observes
    for an in range(2007, 2024):
        for sexe in ("F", "H"):
            predictions = prevoir(mort, an, sexe)
            # À 98 ans, les années 2006 et 2009 manquent. Ne jamais valider
            # une extrapolation en la traitant comme une observation.
            ages = set.intersection(*(set(observations[y, sexe]) for y in (an - 1, an, an + 1)))
            for a in sorted(ages.intersection(range(60, 99))):
                q = observations[an, sexe][a]
                ligne = dict(annee=an, sexe=sexe, age=a, q_observe=q)
                for nom, estimation in zip(METHODES, predictions[a], strict=True):
                    ligne[f"q_{nom}"] = round(estimation, 12)
                    ligne[f"erreur_{nom}_points"] = round(100 * abs(estimation - q), 10)
                yield ligne


def main():
    mort = DonneesMortalite(Parametres().racine_donnees, cache_disque=False)
    lignes = list(diagnostic(mort))
    table = csv.DictWriter(sys.stdout, fieldnames=list(lignes[0]), lineterminator="\n")
    table.writeheader()
    table.writerows(lignes)
    for seuil in (60, 90):
        groupe = [l for l in lignes if l["age"] >= seuil]
        for nom in METHODES:
            erreur = mean(l[f"erreur_{nom}_points"] for l in groupe)
            print(f"{seuil}–98 ans, {len(groupe)} triplets, {nom}, erreur absolue moyenne "
                  f"de {erreur:.5f} points de probabilité de décès.", file=sys.stderr)


if __name__ == "__main__":
    main()
