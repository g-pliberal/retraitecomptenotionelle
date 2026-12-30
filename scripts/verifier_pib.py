"""Contrôler les indices de PIB en volume des exercices 2024 et 2026 du COR.

    python scripts/verifier_pib.py [--impact]

Nécessite Catala dans le chemin et le complément Python [z3]. Les taux et les
comptes sont lus dans les fichiers de référence indépendamment du moteur.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from fractions import Fraction
from math import isclose
from pathlib import Path

from retraite_notionnelle.config import RACINE_DONNEES

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "pib" / "projection.catala_fr"
BORNES = (2025, 2030, 2045, 2070)


def _lignes(nom: str):
    chemin = RACINE_DONNEES / "reference" / nom
    with chemin.open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def _entier(montant: str, echelle: int) -> int:
    valeur = Fraction(montant) * echelle
    if valeur.denominator != 1:
        raise ValueError(f"Valeur hors échelle pour le PIB : {montant}")
    return valeur.numerator


def _ressources(regime: str) -> dict[int, dict[str, int]]:
    """Les ressources d'une même caisse dans les deux unités publiées."""
    def serie(nom, champ, echelle):
        return {int(l["annee"]): _entier(l[champ], echelle)
                for l in _lignes("regimes/" + nom) if l["regime"] == regime
                and l["poste"] == "ressources" and int(l["annee"]) in BORNES}

    montants = serie("comptes_regimes.csv", "montant_md", 1_000_000)
    parts = serie("comptes_complementaires.csv", "part_pib", 1_000_000_000)
    if any(montants[a] <= 0 or parts[a] <= 0 for a in BORNES):
        raise ValueError(f"Ressources non positives pour {regime}")
    return {a: dict(montant_milliers=montants[a], part_milliardiemes=parts[a]) for a in BORNES}


def _indices() -> tuple[dict[int, Fraction], dict[int, Fraction]]:
    taux = {l["periode"]: _entier(l["taux"], 10_000_000)
            for l in _lignes("macro/croissance_depense_retraite.csv")
            if l["grandeur"] == "pib_volume" and l["fiabilite"] == "projetee"}
    ressources = _ressources("cnavpl_complementaire")
    entrees = {f"taux_{debut}_{fin}": taux[f"{debut}-{fin}"]
               for debut, fin in zip(BORNES, BORNES[1:])}
    entrees.update(base_2025=ressources[2025], releves=[ressources[a] for a in BORNES])
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Projection", "-F", "json",
        "--input", json.dumps(entrees), str(SOURCE)]))
    actuels = {2025: Fraction(1)}
    actuels.update({a: Fraction(sortie[f"indice_{a}"]) for a in BORNES[1:]})
    precedents = dict(zip(BORNES, map(Fraction, sortie["indices_cor_2024"]), strict=True))
    return actuels, precedents


def indices_catala() -> dict[int, Fraction]:
    """PIB en volume du rapport de juin 2026, base 1 en 2025."""
    return _indices()[0]


def indices_cor_2024_catala() -> dict[int, Fraction]:
    """PIB implicite du classeur de juin 2024, base 1 en 2025."""
    return _indices()[1]


def prouver_pib() -> None:
    """Vérifier l'unicité de la base hors emploi et le passage au même PIB."""
    import z3

    # Les variables sont des facteurs de croissance, soit 1 + le taux.
    base, autre, emploi, cible = z3.Reals("base autre emploi cible")
    for debut, fin in zip(BORNES, BORNES[1:]):
        duree = fin - debut
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(emploi > 0, cible > 0, base > 0, autre > 0,
                    base ** duree * emploi == cible, autre ** duree * emploi == cible,
                    base != autre)
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Z3 ne prouve pas l'unicité de la base {debut}–{fin}")

    # Le produit annuel de l'emploi est déjà dans la cible du COR. La
    # composition des facteurs corrigés doit la rendre une seule fois.
    hors_emploi, prix, nominal = z3.Reals("hors_emploi prix nominal")
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(emploi > 0, cible > 0, prix > 0, hors_emploi * emploi == cible,
                nominal == hors_emploi * emploi * prix)
    solveur.add(z3.Or(hors_emploi <= 0, nominal != cible * prix,
                      z3.And(emploi != 1, nominal == cible * emploi * prix)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la composition sans double compte de l'emploi")

    # En changeant le dénominateur, le montant de la dépense ne change pas.
    pib24, pib26, depense, part24, part26 = z3.Reals("pib24 pib26 depense part24 part26")
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(pib24 > 0, pib26 > 0, part24 * pib24 == depense,
                part26 == part24 * (pib24 / pib26), part26 * pib26 != depense)
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la comparaison à PIB commun")


def comparer_parts(macro) -> None:
    """Isoler le dénominateur, à pensions de droit en vigueur identiques."""
    from statistics import mean

    from retraite_notionnelle import memoire
    from retraite_notionnelle.donnees.equilibre import ComptesRetraite
    from verifier_ventilation_complementaires import CAISSES, ecarts_cor

    avenir = memoire.cout().avenir
    comptes = ComptesRetraite(RACINE_DONNEES)
    debut, fin = BORNES[0], BORNES[-1]
    depart = avenir.annee(debut)
    pib_initial = depart.pib * depart.coefficient_constants
    # Avant correction, le PIB nominal suivait exactement la masse salariale.
    avant = {debut: 1.0}
    apres = {debut: 1.0}
    for annee in range(debut + 1, fin + 1):
        avant[annee] = (avant[annee - 1] * (1 + macro.masse_salariale(annee))
                        / (1 + macro.inflation(annee)))
        ligne = avenir.annee(annee)
        apres[annee] = ligne.pib * ligne.coefficient_constants / pib_initial

    for libelle, indices in (("avant", avant), ("après", apres)):
        print(f"PIB réel {libelle} calage, croissance {indices[fin] - 1:+.5%}")
        parts = {a: avenir.annee(a).base_modele / (pib_initial * i)
                 for a, i in indices.items()}
        niveaux = [100 * (part - comptes.depense(a)) for a, part in parts.items()]
        relatifs = [100 * (part / parts[debut] / (comptes.depense(a) / comptes.depense(debut)) - 1)
                    for a, part in parts.items()]
        print(f"  Grille avant raccord de périmètre {parts[fin]:.5%} du PIB en {fin}, COR 2026 {comptes.depense(fin):.5%}.")
        print(f"  Écarts en {fin} et moyenne absolue {debut}–{fin}")
        print(f"  Niveau (points de PIB)  {niveaux[-1]:+.5f}  {mean(map(abs, niveaux)):.5f}")
        print(f"  Évolution relative (%)  {relatifs[-1]:+.5f}  {mean(map(abs, relatifs)):.5f}")
        # Garder la même ventilation dans les deux calculs.
        bilan = ecarts_cor(avenir, apres=True, indice_pib=indices)
        for caisse in CAISSES:
            for unite in ("part de PIB", "part de PIB commun"):
                cle = f"évolution {caisse} en {unite} (%)"
                moyenne, horizon = bilan[cle]
                print(f"  COR 2024, {cle}  {horizon:+.5f}  {moyenne:.5f}")


def main() -> None:
    from retraite_notionnelle.donnees.macro import DonneesMacro

    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--impact", action="store_true",
                           help="Comparer les parts de PIB avant et après calage à pensions fixes")
    options = analyseur.parse_args()
    prouver_pib()
    indices, precedents = _indices()
    macro = DonneesMacro(RACINE_DONNEES)
    # Une seconde paire de séries, de l'Agirc-Arrco, contrôle le PIB 2024
    # malgré l'arrondi au millier d'euros et au milliardième de PIB.
    aa = _ressources("agirc_arrco")
    pib = {a: Fraction(r["montant_milliers"], r["part_milliardiemes"]) for a, r in aa.items()}
    for a in BORNES:
        if not isclose(precedents[a], pib[a] / pib[2025], rel_tol=1e-6):
            raise AssertionError(f"{a} : les PIB implicites des deux caisses divergent")

    indice = 1.0
    ancien = 1.0
    for debut, fin in zip(BORNES, BORNES[1:]):
        bases = []
        for a in range(debut + 1, fin + 1):
            # Comme dans la grille, l'indice des prix tient lieu de déflateur.
            volume = (1 + macro.pib_nominal(a)) / (1 + macro.inflation(a))
            indice *= volume
            ancien *= (1 + macro.masse_salariale(a)) / (1 + macro.inflation(a))
            bases.append(volume / (1 + macro.emploi(a)))
        if min(bases) <= 0 or not isclose(min(bases), max(bases), rel_tol=1e-12):
            raise AssertionError(f"{debut}–{fin} : la base hors emploi varie dans la période")
        if not isclose(indice, indices[fin], rel_tol=1e-12):
            raise AssertionError(f"{fin} : la grille donne {indice}, Catala {float(indices[fin])}")
        print(f"{fin}, PIB en volume base 1 en 2025. Grille et COR 2026 {indice:.9f}, "
              f"avant {ancien:.9f}, COR 2024 implicite {float(precedents[fin]):.9f}.")
    if options.impact:
        comparer_parts(macro)


if __name__ == "__main__":
    main()
