"""Contrôle conditionnel de la variation des stocks de réversion par caisse.

    python scripts/diagnostic_caisses_reversion.py

Les variations DREES vers 2024 sont arrondies au dixième de point.
Leur quotient restitue approximativement la croissance de 2019 à 2023.
Le contrôle de 2024 suppose connus les flux nationaux et applique à chaque
caisse le même taux de sortie. Il ne valide pas les flux bruts par caisse.
Les effectifs de 2025 proviennent séparément de la projection complète.
"""
from __future__ import annotations

import csv
import sys
from math import isfinite, prod

import reversion_regimes as regimes
from extraire_reversion_drees import lire_drees
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee as total


def controle(drees, stocks):
    p, e = drees.stock, drees.entrees

    def sorties(an):
        return p[an - 1] + e[an] - p[an]

    survie = prod(1 - sorties(an) / p[an - 1] for an in range(2020, 2024))
    nouveaux = 1 - survie / (p[2023] / p[2019])
    if not 0 <= survie <= 1 or not 0 < nouveaux <= 1:
        raise ValueError("Survie ou renouvellement national incohérent")
    uniforme = 100 * (e[2024] - sorties(2024)) / p[2023]
    for ligne in stocks:
        observe = float(ligne["evolution_2023_pct"])
        if not isfinite(observe) or observe <= -100:
            raise ValueError("Variation 2023-2024 incohérente")
        facteur_1 = 1 + observe / 100
        facteur = ratio = prevu = ecart = ecart_uniforme = None
        if ligne["evolution_2019_pct"]:
            facteur = (1 + float(ligne["evolution_2019_pct"]) / 100) / facteur_1
            if not isfinite(facteur) or facteur <= 0:
                raise ValueError("Variation 2019-2023 incohérente")
            # Part des entrants encore présents, rapportée à la part nationale.
            ratio = max(0, 1 - survie / facteur) / nouveaux
            prevu = 100 * (ratio * e[2024] - sorties(2024)) / p[2023]
            ecart = prevu - observe
            ecart_uniforme = uniforme - observe
        yield dict(caisse=ligne["caisse"], stock_2023_estime=int(ligne["ensemble"]) / facteur_1,
                   facteur_2019_2023=facteur, ratio_affiliations=ratio,
                   observe_2024_pct=observe, uniforme_2024_pct=uniforme,
                   conditionnel_2024_pct=prevu, ecart_uniforme_points=ecart_uniforme,
                   ecart_conditionnel_points=ecart)


def diagnostic(sim):
    reference = sim.parametres.racine_donnees / "reference"
    drees = lire_drees(reference / "macro/reversion_drees.csv")
    stocks = regimes.r._lignes(reference / "regimes/stocks_reversion.csv")
    journal = []
    regimes.simuler(sim, {2025: 1.0}, journal=journal)
    for ligne in controle(drees, stocks):
        tranches = [j for j in journal if j["caisse"] == ligne["caisse"]]
        for champ in ("stock_debut", "entrees", "sorties", "stock_fin"):
            ligne[f"{champ}_2025"] = total(j[champ] for j in tranches)
        ligne["variation_2025_pct"] = 100 * (ligne["stock_fin_2025"] / ligne["stock_debut_2025"] - 1)
        yield ligne


def erreurs_absolues(lignes, champ):
    """Erreurs moyennes en points, simple puis pondérée par le stock initial."""
    valeurs = [(abs(l[champ]), l["stock_2023_estime"]) for l in lignes if l[champ] is not None]
    brute = total(e for e, _ in valeurs) / len(valeurs)
    ponderee = total(e * n for e, n in valeurs) / total(n for _, n in valeurs)
    return brute, ponderee


if __name__ == "__main__":
    lignes = list(diagnostic(SimulateurDeDonnees(Parametres())))
    table = csv.DictWriter(sys.stdout, fieldnames=list(lignes[0]), lineterminator="\n")
    table.writeheader()
    table.writerows(lignes)
    n = len([l for l in lignes if l["conditionnel_2024_pct"] is not None])
    print(f"Contrôle conditionnel de {n} caisses sur les variations nettes 2024 arrondies. "
          "Les flux bruts restent à valider.", file=sys.stderr)
    for nom in ("uniforme", "conditionnel"):
        brute, ponderee = erreurs_absolues(lignes, f"ecart_{nom}_points")
        print(f"Taux {nom}, erreur absolue moyenne de {brute:.4f} points, "
              f"{ponderee:.4f} points avec pondération par les stocks fin 2023 estimés.", file=sys.stderr)
