"""Vérifier les bénéficiaires de droit direct du RCI et de l'Ircantec (action 197).

    python scripts/verifier_effectifs_rci.py

Avec Catala dans le chemin et le complément Python [z3]. Le contrôle lit les
deux publications directement, sans passer par les poids du modèle.
"""
from __future__ import annotations

import csv
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from retraite_notionnelle.config import RACINE_DONNEES

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "rci" / "effectifs.catala_fr"
CAISSES = {"rci": "rci_complementaire", "ircantec": "ircantec"}


def _effectifs(caisse: str, fichier: str, colonne: str) -> dict[int, int]:
    chemin = RACINE_DONNEES / "reference" / "regimes" / fichier
    with chemin.open(encoding="utf-8") as flux:
        lignes = csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))
        return {int(l["annee"]): int(l[colonne]) for l in lignes
                if l["caisse"] == caisse}


def cibles_catala(regime: str = "rci") -> dict[int, Fraction]:
    """Les effectifs annuels de la caisse, en un seul appel à Catala."""
    caisse = CAISSES[regime]
    eacr = _effectifs(caisse, "effectifs_retraites.csv", "effectifs")
    cor = _effectifs(caisse, "retraites_projetes.csv", "retraites")
    bord = max(eacr)
    annees = sorted(eacr) + sorted(a for a in cor if a > bord)
    entrees = dict(
        derniere_enquete=bord, eacr_reference=eacr[bord], cor_reference=cor[bord],
        releves=[dict(millesime=a, eacr=eacr.get(a, 0), cor=cor.get(a, 0)) for a in annees],
    )
    sortie = subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Effectifs", "-F", "json",
        "--input", json.dumps(entrees), str(SOURCE)])
    cibles = dict(zip(annees, map(Fraction, json.loads(sortie)["cibles"]), strict=True))
    if any(n <= 0 for n in cibles.values()):
        raise ValueError(f"{caisse} exige des effectifs strictement positifs")
    return cibles


def prouver_raccord() -> None:
    """Chercher un contre-exemple pour trois effectifs publiés entiers positifs.

    Les effectifs raccordés sont réels. Le produit en croix évite la division
    entière et ne présuppose aucun arrondi des bénéficiaires.
    """
    import z3

    enquete, reference, annee = z3.Ints("eacr cor_reference cor_annee")
    cible, autre = z3.Reals("cible autre")
    produit = enquete * annee
    for propriete, contre_exemple in (
        ("unicité", z3.And(autre * reference == produit, autre != cible)),
        ("stabilité", z3.And(annee == reference, cible != enquete)),
        ("hausse", z3.And(annee > reference, cible <= enquete)),
        ("baisse", z3.And(annee < reference, cible >= enquete)),
    ):
        solveur = z3.Solver()
        solveur.add(enquete > 0, reference > 0, annee > 0,
                    cible * reference == produit, contre_exemple)
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Z3 ne prouve pas la propriété « {propriete} » du raccord")


def prouver_partage() -> None:
    """Vérifier le partage des titulaires de l'Ircantec ou de l'Agirc-Arrco.

    Les effectifs pondérés peuvent être fractionnaires. On réserve à
    l'Ircantec les carrières entières équivalentes. Sans mesure Agirc-Arrco,
    on y réserve tous les contractuels de la grille.
    """
    import z3

    personnes, contractuels, ircantec = z3.Reals("personnes contractuels ircantec")
    mesure, autre = z3.Reals("agirc_arrco autre")
    publiee = z3.Bool("mesure_publiee")
    entieres = z3.Real("entieres")
    reserves = z3.If(publiee, entieres, contractuels)
    bas, haut = personnes - ircantec, personnes - reserves
    retenu = z3.If(publiee, z3.If(mesure < bas, bas, z3.If(mesure > haut, haut, mesure)), haut)
    i_seule, a_seule = personnes - retenu, personnes - ircantec
    cumul = ircantec + retenu - personnes
    # Une autre répartition admissible peut-elle faire mieux ?
    meilleur = z3.And(personnes - autre >= reserves, ircantec + autre >= personnes,
                      z3.If(publiee, z3.Abs(autre - mesure) < z3.Abs(retenu - mesure),
                            autre > retenu))
    solveur = z3.SolverFor("QF_LRA")
    solveur.add(0 <= entieres, entieres <= contractuels, contractuels <= personnes,
                reserves <= ircantec, ircantec <= personnes, mesure >= 0)
    solveur.add(z3.Or(i_seule < reserves, a_seule < 0, cumul < 0,
                      i_seule + a_seule + cumul != personnes,
                      i_seule + cumul != ircantec, a_seule + cumul != retenu, meilleur))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le partage entre l'Ircantec et l'Agirc-Arrco")


def dans_la_tolerance(mesure: float, cible: Fraction) -> bool:
    """Conserver même les derniers bits du flottant à la borne d'un demi."""
    import z3

    difference = z3.Q(*mesure.as_integer_ratio()) - z3.Q(cible.numerator, cible.denominator)
    return z3.is_true(z3.simplify(2 * z3.Abs(difference) <= 1))


def main() -> None:
    from retraite_notionnelle import memoire

    prouver_raccord()
    prouver_partage()
    series = {regime: cibles_catala(regime) for regime in CAISSES}
    avenir = memoire.cout().avenir
    echecs = []
    for regime, cibles in series.items():
        ecarts = {}
        for annee, cible in cibles.items():
            mesure = avenir.annee(annee).tetes_regimes[regime]
            ecarts[annee] = mesure - float(cible)
            if not dans_la_tolerance(mesure, cible):
                echecs.append(f"{regime} {annee} : {mesure:.3f} bénéficiaires, "
                              f"cible {float(cible):.3f}")
        pire = max(ecarts, key=lambda a: abs(ecarts[a]))
        print(f"{regime} : {len(ecarts)} années vérifiées. Plus grand écart en {pire}, "
              f"{ecarts[pire]:+.6f} bénéficiaire.")
    if echecs:
        raise SystemExit("\n".join(echecs))


if __name__ == "__main__":
    main()
