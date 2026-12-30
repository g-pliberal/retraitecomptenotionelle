"""Contrôler la pension moyenne de l'Ircantec sur la grille nationale.

    python scripts/verifier_pension_ircantec.py

Nécessite Catala dans le chemin et le complément Python [z3]. Les cibles
se calculent directement sur les deux publications, indépendamment de la
décomposition des masses du modèle.
"""
from __future__ import annotations

import csv
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from retraite_notionnelle.config import Parametres, RACINE_DONNEES

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "ircantec" / "pension.catala_fr"
DEBUT, FIN = 2004, 2024


def _lignes(nom: str):
    chemin = RACINE_DONNEES / "reference" / "regimes" / nom
    with chemin.open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def _entier(montant: str, echelle: int) -> int:
    valeur = Fraction(montant) * echelle
    if valeur <= 0 or valeur.denominator != 1:
        raise ValueError(f"Montant hors échelle pour l'Ircantec : {montant}")
    return valeur.numerator


def cibles_catala() -> dict[int, Fraction]:
    """Pensions mensuelles en euros courants jusqu'au dernier barème publié."""
    pensions = {int(l["annee"]): _entier(l["pension"], 100)
                for l in _lignes("pensions_moyennes.csv")
                if l["caisse"] == "ircantec" and int(l["annee"]) in (DEBUT, FIN)}
    points = {int(l["annee"]): _entier(l["valeur"], 1_000_000)
              for l in _lignes("valeurs_point.csv")
              if l["regime"] == "ircantec" and l["mesure"] == "valeur_service"
              and int(l["annee"]) >= DEBUT}
    annees = range(DEBUT, max(points) + 1)
    entrees = dict(
        debut=DEBUT, fin=FIN,
        pension_initiale_centimes=pensions[DEBUT], pension_finale_centimes=pensions[FIN],
        point_initial_microeuros=points[DEBUT], point_final_microeuros=points[FIN],
        baremes=[dict(millesime=a, point_microeuros=points[a]) for a in annees],
    )
    sortie = subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Pension", "-F", "json",
        "--input", json.dumps(entrees), str(SOURCE)])
    return dict(zip(annees, map(Fraction, json.loads(sortie)["mensuels_euros"]), strict=True))


def prouver_stock() -> None:
    """Chercher un contre-exemple aux bornes et à la conservation des masses."""
    import z3

    initial, final, part = z3.Reals("initial final part")
    points = z3.If(part >= 1, final, initial + (final - initial) * part)
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(initial > 0, final > 0, part >= 0)
    solveur.add(z3.Or(z3.And(points < initial, points < final),
                      z3.And(points > initial, points > final),
                      z3.And(part == 0, points != initial),
                      z3.And(part >= 1, points != final),
                      z3.And(initial == final, points != initial)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas les bornes ou la stabilité des points")

    # En euros constants avant ancrage, la masse cible de l'Ircantec est
    # celle des douze mensualités de ses bénéficiaires de droit direct.
    effectif, mensuel, total = z3.Reals("effectif mensuel total")
    ircantec = 12 * effectif * mensuel
    agirc_arrco = total - ircantec
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(effectif > 0, mensuel > 0, total > ircantec)
    solveur.add(z3.Or(ircantec <= 0, agirc_arrco <= 0, ircantec + agirc_arrco != total))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conservation de la masse des deux caisses")


def main() -> None:
    from retraite_notionnelle import memoire
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    prouver_stock()
    cibles = cibles_catala()
    dernier = max(cibles)
    parametres = Parametres()
    macro = SimulateurDeDonnees(parametres).macro
    avenir = memoire.cout(parametres).avenir
    ecarts = {}
    for annee in range(DEBUT, avenir.derniere_annee + 1):
        ligne = avenir.annee(annee)
        mensuel = (ligne.masses_regimes["ircantec"] / avenir.ancrage
                   / ligne.tetes_regimes["ircantec"] / 12)
        # Après le dernier barème, la pension reste fixe en euros de cette
        # dernière année. La comparer en euros courants de l'année contrôlée.
        reference = min(annee, dernier)
        cible = cibles[reference] * Fraction(macro.coefficient_prix(reference, annee))
        mesure = mensuel * macro.coefficient_prix(parametres.annee_euros_constants, annee)
        ecarts[annee] = Fraction(mesure) - cible
    pire = max(ecarts, key=lambda a: abs(ecarts[a]))
    print(f"Ircantec, {len(ecarts)} années vérifiées. Plus grand écart en {pire}, "
          f"{float(ecarts[pire]):+.9f} € par mois.")
    if abs(ecarts[pire]) > Fraction(1, 200):
        raise SystemExit("La pension mensuelle s'écarte de plus d'un demi-centime de la cible.")


if __name__ == "__main__":
    main()
