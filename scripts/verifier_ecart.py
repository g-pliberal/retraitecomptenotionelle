"""Contrôler la décomposition de l'écart de dépenses entre la grille et le COR.

    python scripts/verifier_ecart.py

Catala parcourt les six chemins en fractions exactes. Z3 vérifie les
identités pour toute paire de séries à indices et niveaux positifs et
la ventilation des mouvements de chaque choix de liquidation.
"""
from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from itertools import permutations
from math import isclose, prod
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "perimetre" / "ecart.catala_fr"
ENTREES = ("part_modele", "part_cor", "tetes_modele", "tetes_cor", "pension_modele", "pension_cor")
EFFETS = ("initial", "effectifs", "pension", "reste")


def verifier_catala(lignes) -> None:
    """Comparer chaque effet aux six chemins, à partir des seules parts et indices."""
    annees = sorted(lignes)
    if not annees or annees[0] != 2025:
        raise ValueError("La décomposition doit commencer en 2025")
    entrees = []
    for annee in annees:
        valeurs = {nom: Fraction(getattr(lignes[annee], nom)) for nom in ENTREES}
        if min(valeurs.values()) <= 0:
            raise ValueError(f"{annee} : les parts et les indices doivent être positifs")
        if annee == 2025 and any(valeurs[nom] != 1 for nom in ENTREES[2:]):
            raise ValueError("Les quatre indices de 2025 doivent valoir un")
        entrees.append({nom: str(valeur) for nom, valeur in valeurs.items()})

    donnees = dict(modele_2025=entrees[0]["part_modele"], cor_2025=entrees[0]["part_cor"],
                   lignes=entrees)
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Decomposition", "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(donnees), text=True))
    for annee, effets in zip(annees, sortie["effets"], strict=True):
        ligne = lignes[annee]
        total = Fraction(0)
        for nom in EFFETS:
            attendu = Fraction(effets[nom])
            total += attendu
            mesure = getattr(ligne, nom)
            # Une contribution peut être nulle à l'arrondi du calcul en flottants.
            if not isclose(mesure, attendu, rel_tol=1e-12, abs_tol=1e-15):
                raise AssertionError(f"{annee}, {nom} : diagnostic {mesure}, Catala {float(attendu)}")
        if total != Fraction(ligne.part_modele) - Fraction(ligne.part_cor):
            raise AssertionError(f"{annee} : Catala ne restitue pas l'écart exact au COR")


def prouver_ecart() -> None:
    """Vérifier la somme, les symétries et le signe des contributions."""
    import z3

    def chemins(base, depart, arrivee):
        cumuls = [z3.RealVal(0)] * 3
        for ordre in permutations(range(3)):
            etat = list(depart)
            avant = base * prod(etat)
            for i in ordre:
                etat[i] = arrivee[i]
                apres = base * prod(etat)
                cumuls[i] += apres - avant
                avant = apres
        return [z3.simplify(c / 6, som=True) for c in cumuls]

    m0, c0, unite = z3.Reals("m0 c0 unite")
    modele = z3.Reals("tm pm zm")
    cor = z3.Reals("tc pc zc")
    # Tout triplet positif correspond à une part et deux indices.
    part_modele, part_cor = m0 * prod(modele), c0 * prod(cor)
    initial = (m0 - c0) * prod(cor)
    effets = chemins(m0, cor, modele)
    inverse = chemins(c0, modele, cor)
    changement_unite = chemins(unite * m0, cor, modele)
    erreurs = [
        initial + z3.Sum(effets) != part_modele - part_cor,
        initial * c0 != (m0 - c0) * part_cor,
        z3.And(m0 == c0, initial != 0),
        (unite * m0 - unite * c0) * prod(cor) != unite * initial,
    ]
    for i, effet in enumerate(effets):
        j, k = (i + 1) % 3, (i + 2) % 3
        ecart = modele[i] - cor[i]
        poids = (2 * cor[j] * cor[k] + modele[j] * cor[k] + cor[j] * modele[k]
                 + 2 * modele[j] * modele[k])
        erreurs.extend((
            6 * effet != m0 * ecart * poids,
            z3.And(ecart == 0, effet != 0),
            z3.And(ecart > 0, effet <= 0),
            z3.And(ecart < 0, effet >= 0),
            changement_unite[i] != unite * effet,
            # Le changement de sens inverse le signe à base commune.
            c0 * effet != -m0 * inverse[i],
        ))
    # Renommer les facteurs dans les deux séries permute seulement leurs effets.
    for ordre in permutations(range(3)):
        permutes = chemins(m0, [cor[i] for i in ordre], [modele[i] for i in ordre])
        erreurs.extend(permutes[j] != effets[i] for j, i in enumerate(ordre))
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(*(x > 0 for x in (m0, c0, unite, *cor, *modele)))
    solveur.add(z3.Or(*erreurs))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas les identités de la décomposition de Shapley")


def prouver_mouvements() -> None:
    """Chaque option contribue une seule fois à la variation de la moyenne."""
    import z3

    # n et n0 sont les années servies à chaque date pour une seule option.
    # Les v sont les pensions moyennes de cette branche, d les montants
    # différés déjà compris dans v, avant indexation. Si la branche est
    # absente à une borne, sa pension à cette date n'intervient pas.
    n0, n, v0, v, d0, d, moyenne = z3.Reals("n0 n v0 v d0 d moyenne")
    commun = z3.And(n0 > 0, n > 0)
    entrees = z3.If(n0 == 0, n * (v - moyenne), 0)
    sorties = z3.If(n == 0, -n0 * (v0 - moyenne), 0)
    composition = z3.If(commun, (n - n0) * (v0 - moyenne), 0)
    ouvertures = z3.If(commun, n * (d - d0), 0)
    revalorisation = z3.If(commun, n * (v - v0 - (d - d0)), 0)
    # La somme des termes de départ n0 * (v0 - moyenne) est nulle par
    # définition de la moyenne initiale. Il reste la variation cherchée.
    variation = n * (v - moyenne) - n0 * (v0 - moyenne)
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(n0 >= 0, n >= 0,
                entrees + sorties + composition + ouvertures + revalorisation != variation)
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne restitue pas la variation de chaque groupe de départs")


def main() -> None:
    from diagnostic_ecart import calculer_ecarts

    prouver_ecart()
    prouver_mouvements()
    lignes = calculer_ecarts()
    if set(lignes) != set(range(2025, 2071)):
        raise AssertionError("La série doit couvrir exactement les années 2025 à 2070")
    verifier_catala(lignes)
    print("Z3 a vérifié les contributions et les mouvements de chaque groupe de départs.")
    print(f"Catala retrouve les quatre contributions de chacune des {len(lignes)} années.")


if __name__ == "__main__":
    main()
