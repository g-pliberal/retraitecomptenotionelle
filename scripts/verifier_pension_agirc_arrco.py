"""Contrôler la pension moyenne de l'Agirc-Arrco sur la grille nationale.

    python scripts/verifier_pension_agirc_arrco.py

Nécessite Catala dans le chemin et le complément Python [z3]. Les cibles
proviennent de l'EACR 2024, des valeurs de service et des comptes et
effectifs par régime du COR de juin 2024. Les pensions relatives du COR
de juin 2026 restent disponibles pour une comparaison distincte.
"""
from __future__ import annotations

import csv
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from retraite_notionnelle.config import Parametres, RACINE_DONNEES

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "agirc_arrco" / "pension.catala_fr"
DEBUT, ANCRAGE, FIN = 2018, 2024, 2070


def _lignes(nom: str):
    chemin = RACINE_DONNEES / "reference" / "regimes" / nom
    with chemin.open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def _entier(montant: str, echelle: int) -> int:
    valeur = Fraction(montant) * echelle
    if valeur <= 0 or valeur.denominator != 1:
        raise ValueError(f"Montant hors échelle pour l'Agirc-Arrco : {montant}")
    return valeur.numerator


def _tarifs() -> dict[int, int]:
    """En millionièmes d'euro. À la fusion, un point Arrco vaut un point unifié."""
    return {int(l["annee"]): _entier(l["valeur"], 1_000_000)
            for l in _lignes("valeurs_point.csv")
            if l["mesure"] == "valeur_service" and int(l["annee"]) >= DEBUT
            and l["regime"] == ("arrco" if int(l["annee"]) == DEBUT else "agirc_arrco")}


def cibles_catala() -> dict[int, Fraction]:
    """Mensualités en euros de l'année, puis en euros du dernier point publié."""
    pension, = (_entier(l["pension"], 100) for l in _lignes("pensions_moyennes.csv")
                if l["caisse"] == "agirc_arrco" and int(l["annee"]) == ANCRAGE)
    tarifs = _tarifs()
    dernier = max(tarifs)
    # Des milliards d'euros constants de 2023 aux milliers d'euros de 2023.
    depenses = {int(l["annee"]): _entier(l["montant_md"], 1_000_000)
                for l in _lignes("comptes_regimes.csv")
                if l["regime"] == "agirc_arrco" and l["poste"] == "depenses"}
    retraites = {int(l["annee"]): _entier(l["retraites"], 1)
                 for l in _lignes("retraites_projetes.csv") if l["caisse"] == "agirc_arrco"}
    baremes = range(DEBUT, dernier + 1)
    projections = range(dernier, FIN + 1)
    entrees = dict(
        pension_centimes=pension, point_reference_microeuros=tarifs[ANCRAGE],
        tarifs_microeuros=[tarifs[a] for a in baremes],
        dernier_point_microeuros=tarifs[dernier],
        depenses_reference_milliers=depenses[dernier], retraites_reference=retraites[dernier],
        projections=[dict(depenses_milliers=depenses[a], retraites=retraites[a])
                     for a in projections],
    )
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Pension", "-F", "json",
        "--input", json.dumps(entrees), str(SOURCE)]))
    observes = dict(zip(baremes, map(Fraction, sortie["mensuels_euros"]), strict=True))
    projetes = dict(zip(projections, map(Fraction, sortie["projetes_euros_constants"]), strict=True))
    if observes[dernier] != projetes[dernier]:
        raise AssertionError("Discontinuité au dernier barème Agirc-Arrco")
    return observes | projetes


def prouver_stock() -> None:
    """Chercher un contre-exemple à la conversion, au raccord et à la conservation."""
    import z3

    centimes, tarif, reference, points, euros = z3.Reals("centimes tarif reference points euros")
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(centimes > 0, tarif > 0, reference > 0,
                points * reference == centimes * 120_000,
                euros * 12_000_000 == points * tarif)
    solveur.add(z3.Or(euros <= 0, euros * 100 * reference != centimes * tarif,
                      z3.And(tarif == reference, euros * 100 != centimes)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conversion des points en euros mensuels")

    # Le produit en croix évite tout arrondi du ratio de dépenses par retraité.
    d0, d, n0, n, p0, p = z3.Reals("d0 d n0 n p0 p")
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(d0 > 0, d > 0, n0 > 0, n > 0, p0 > 0, p * d0 * n == p0 * d * n0)
    solveur.add(z3.Or(p <= 0, z3.And(d * n0 == d0 * n, p != p0),
                      z3.And(d * n0 > d0 * n, p <= p0),
                      z3.And(d * n0 < d0 * n, p >= p0)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le raccord de la projection Agirc-Arrco")

    # Le solde de passage entre les deux périmètres peut avoir l'un ou l'autre signe.
    ircantec, total = z3.Reals("ircantec total")
    agirc_arrco = 12 * n * p
    ecart = total - ircantec - agirc_arrco
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(n > 0, p > 0, ircantec > 0, total > 0)
    solveur.add(z3.Or(agirc_arrco <= 0, agirc_arrco + ircantec + ecart != total))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conservation de la dépense du groupe")


def main() -> None:
    from retraite_notionnelle import memoire
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    prouver_stock()
    cibles = cibles_catala()
    dernier = max(_tarifs())
    parametres = Parametres()
    macro = SimulateurDeDonnees(parametres).macro
    avenir = memoire.cout(parametres).avenir
    ecarts = {}
    for annee, cible in cibles.items():
        ligne = avenir.annee(annee)
        mensuel = (ligne.masses_regimes["agirc_arrco"] / avenir.ancrage
                   / ligne.tetes_regimes["agirc_arrco"] / 12)
        prix = macro.coefficient_prix(parametres.annee_euros_constants, min(annee, dernier))
        ecarts[annee] = Fraction(mensuel * prix) - cible
    pire = max(ecarts, key=lambda a: abs(ecarts[a]))
    print(f"Agirc-Arrco, {len(ecarts)} années vérifiées. Plus grand écart en {pire}, "
          f"{float(ecarts[pire]):+.9f} € par mois.")
    if abs(ecarts[pire]) > Fraction(1, 200):
        raise SystemExit("La pension mensuelle s'écarte de plus d'un demi-centime de la cible.")


if __name__ == "__main__":
    main()
