"""Repartir de 2020 et confronter la projection aux quatre clôtures suivantes.

    python scripts/diagnostic_reversion.py
    python scripts/diagnostic_reversion.py --differee
"""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import fields

import reversion_differee as differee
from extraire_reversion_drees import lire_drees
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from reversion_autonome import _prix_decembre, _serie, simuler


def retrospectif(sim, *, avec_delais=False):
    # Aucune pension postérieure à 2020 n'entre dans la projection. La
    # démographie est celle du millésime actuel, y compris les décès observés.
    periode = range(2021, 2025)
    indices = dict.fromkeys(periode, 1.0)
    anciens, _, _ = simuler(sim, indices, base=2020)
    bilans = anciens
    if avec_delais:
        bilans, _, _ = differee.simuler(sim, indices, base=2020)
        variantes = {nom: differee.simuler(sim, indices, base=2020, hypothese=h)[0]
                     for nom, h in differee.VARIANTES.items()}
    macro = sim.parametres.racine_donnees / "reference/macro"
    observe = lire_drees(macro / "reversion_drees.csv")
    masses = _serie(macro / "droits_derives.csv", "masse_meur", 2021, 2024)
    prix = _prix_decembre(sim.parametres.racine_donnees, 2024)
    for an in periode:
        b = bilans[an]
        # Le modèle sort les clôtures en euros constants de décembre 2020.
        nominal = b.masse_fin_meur * prix[2020] / prix[an]
        ligne = dict(annee=an, entrees_drees=observe.entrees[an], entrees_prevues=b.entrees,
                     stock_drees=observe.stock[an], stock_prevu=b.stock_fin,
                     masse_drees_meur=masses[an], masse_prevue_meur=nominal,
                     ecart_entrees_pct=100 * (b.entrees / observe.entrees[an] - 1),
                     ecart_stock_pct=100 * (b.stock_fin / observe.stock[an] - 1),
                     ecart_masse_pct=100 * (nominal / masses[an] - 1))
        if avec_delais:
            a = anciens[an]
            ligne.update(entrees_avant=a.entrees, stock_avant=a.stock_fin,
                         masse_avant_meur=a.masse_fin_meur * prix[2020] / prix[an],
                         ecart_entrees_avant_pct=100 * (a.entrees / observe.entrees[an] - 1),
                         sorties_drees=observe.stock[an-1] + observe.entrees[an] - observe.stock[an],
                         sorties_avant=a.stock_debut - a.survivants,
                         sorties_prevues=b.stock_debut - b.survivants)
            # Les flux en euros restent en euros de 2020, comme la simulation.
            ligne.update(masse_entrees_meur=b.masse_entrees_meur, pension_entree_eur=b.pension_entree_eur)
            for champ in fields(differee.Detail):
                ligne[champ.name] = getattr(b, champ.name)
            for nom, variante in variantes.items():
                ligne[f"{nom}_entrees"] = variante[an].entrees
        yield ligne


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--differee", action="store_true", help="comparer les dates d'effet et les ex-conjoints")
    args = analyseur.parse_args()
    lignes = list(retrospectif(SimulateurDeDonnees(Parametres()), avec_delais=args.differee))
    table = csv.DictWriter(sys.stdout, fieldnames=list(lignes[0]), lineterminator="\n")
    table.writeheader()
    table.writerows(lignes)
