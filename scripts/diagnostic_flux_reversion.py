"""Contrôler les entrées et les sorties nationales puis la pyramide de 2024.

    python scripts/diagnostic_flux_reversion.py --ages /tmp/ages.csv

Les sorties de référence sont déduites des stocks et des attributions.
Les masses par âge sont en euros constants de 2020, les totaux comparés
aux observations en euros courants. Il n'existe dans ces séries ni flux bruts par âge, ni pyramide par caisse.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from statistics import mean

import reversion_autonome as r
import reversion_differee as diff
import reversion_regimes as reg
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee as total


def retrospectif(sim, *, mortalite=None):
    indices = dict.fromkeys(range(2021, 2025), 1.0)
    trace, journal = {}, []
    if mortalite is None:
        avant, _, _ = diff.simuler(sim, indices, base=2020, trace=trace)
    else:
        temoin = []
        avant, _, _ = reg.simuler(sim, indices, base=2020, journal=temoin)
        stocks = {(l["annee"], l["age_min"]): l["stock_fin"] for l in temoin}
    apres, _, _ = reg.simuler(sim, indices, base=2020, journal=journal, mortalite=mortalite)

    # Ouvrir les observations des quatre exercices uniquement après simulation.
    racine = sim.parametres.racine_donnees
    macro = racine / "reference/macro"
    obs = r.lire_drees(macro / "reversion_drees.csv")
    masses = r._serie(macro / "droits_derives.csv", "masse_meur", 2021, 2024)
    prix = r._prix_decembre(racine, 2024)
    lignes = []
    for an in indices:
        ligne = dict(annee=an, entrees_drees=obs.entrees[an],
                     sorties_drees=obs.stock[an-1]+obs.entrees[an]-obs.stock[an],
                     stock_drees=obs.stock[an], masse_drees_meur=masses[an])
        for nom, b in (("avant", avant[an]), ("apres", apres[an])):
            ligne["entrees_" + nom] = b.entrees
            ligne["sorties_" + nom] = b.stock_debut - b.survivants
            ligne["stock_" + nom] = b.stock_fin
            ligne[f"masse_{nom}_meur"] = b.masse_fin_meur * prix[2020] / prix[an]
        lignes.append(ligne)

    profil = r._profil(obs, None, sim.mortalite, 2024)
    effectifs = r._effectifs(obs, 2024)
    ages = []
    for l in journal:
        an, t = l["annee"], l["age_min"]
        if mortalite is None:
            initial = total(n for (s, a), (n, _) in trace[an].items() if reg.tranche(a) == t)
        else:
            initial = stocks[an, t]
        observe = None
        if an == 2024:
            observe = total(p * effectifs[s] for s in r.SEXES for a, p in profil[s].items()
                            if reg.tranche(a) == t)
        ages.append(dict(annee=an, age_min=t, stock_fin_drees=observe, stock_fin_avant=initial,
                         **{k: l[k] for k in reg.CHAMPS_FLUX}))
    return lignes, ages


def ecrire(sortie, lignes):
    table = csv.DictWriter(sortie, fieldnames=list(lignes[0]), lineterminator="\n")
    table.writeheader()
    table.writerows(lignes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ages", type=Path, help="flux simulés par âge et contrôle de la pyramide 2024")
    args = parser.parse_args()
    lignes, ages = retrospectif(SimulateurDeDonnees(Parametres()))
    ecrire(sys.stdout, lignes)
    if args.ages:
        with args.ages.open("w", encoding="utf-8", newline="") as sortie:
            ecrire(sortie, ages)
    for nom in ("avant", "apres"):
        for cle in ("entrees", "sorties", "stock", "masse"):
            suffixe = "_meur" if cle == "masse" else ""
            erreur = mean(abs(l[f"{cle}_{nom}{suffixe}"] / l[f"{cle}_drees{suffixe}"] - 1)
                           for l in lignes)
            print(f"{nom}, {cle}, erreur relative absolue moyenne {100*erreur:.4f} %", file=sys.stderr)
        champ = "stock_fin_avant" if nom == "avant" else "stock_fin"
        absolu = total(abs(l[champ]-l["stock_fin_drees"]) for l in ages if l["annee"] == 2024)
        print(f"{nom}, somme des écarts absolus par âge en 2024 {absolu:.0f}", file=sys.stderr)


if __name__ == "__main__":
    main()
