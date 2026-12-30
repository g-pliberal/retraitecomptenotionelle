"""Reconstituer la dépense et la courbure de 2038 par profil et génération.

    python scripts/verifier_ponderation.py

Catala reçoit la date du départ, les poids et les masses sans pondération
aux trois dates. Il compare les niveaux de dépense obtenus en ne changeant
qu'un facteur à la fois, puis les deux ensemble.
"""
from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from fractions import Fraction
from math import isclose, isfinite
from pathlib import Path

from retraite_notionnelle.somme import somme_ordonnee

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "representativite" / "ponderation.catala_fr"
DATES = {2035: "debut", 2038: "milieu", 2045: "fin"}
EFFETS = ("renouvellement", "ponderation", "interaction")
CHAMPS = (*EFFETS, "total")


def _entree(cle, groupe) -> dict:
    if groupe.keys() != DATES.keys():
        raise AssertionError(f"{cle}, dates attendues 2035, 2038 et 2045")
    origine = groupe[2035]
    entree = dict(depart=origine.depart)
    for an, nom in DATES.items():
        ligne = groupe[an]
        if (ligne.depart != origine.depart or ligne.poids_initial != origine.poids
                or ligne.masse_initiale != origine.masse):
            raise AssertionError(f"{cle}, {an}, date de départ ou référence de 2035 incohérente")
        if not all(isfinite(x) and x >= 0 for x in (ligne.poids, ligne.masse)):
            raise ValueError(f"{cle}, {an}, poids ou masse invalide")
        entree[nom] = dict(poids=str(Fraction(ligne.poids)), masse=str(Fraction(ligne.masse)))
    return entree


def _comparer(cle, date, donnees, mesure, initial):
    """Conserver les fractions exactes jusqu'à la comparaison aux flottants."""
    valeurs = {nom: Fraction(donnees[nom]) for nom in CHAMPS}
    if somme_ordonnee((valeurs[nom] for nom in EFFETS), initial) != valeurs["total"]:
        raise AssertionError(f"{cle}, {date}, Catala ne restitue pas la dépense exacte")
    for nom, attendu in valeurs.items():
        if not isclose(mesure[nom], attendu, rel_tol=1e-12, abs_tol=1e-15):
            raise AssertionError(f"{cle}, {date}, {nom} du diagnostic {mesure[nom]}, "
                                 f"Catala {float(attendu)}")


def verifier_catala(lignes) -> None:
    """Contrôler chaque couple aux trois dates, y compris les masses nulles."""
    groupes = defaultdict(dict)
    for ligne in lignes:
        cle = ligne.profil, ligne.generation
        if ligne.annee in groupes[cle]:
            raise AssertionError(f"{cle}, {ligne.annee} figure deux fois")
        groupes[cle][ligne.annee] = ligne
    if not groupes:
        raise ValueError("Aucune cohorte à vérifier")

    cohortes = [_entree(cle, groupe) for cle, groupe in groupes.items()]
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Ponderation", "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(dict(cohortes=cohortes)), text=True))

    for (cle, groupe), controle in zip(groupes.items(), sortie["controles"], strict=True):
        if not controle["sans_anticipation"]:
            raise AssertionError(f"{cle}, masse positive avant le départ")
        origine = groupe[2035]
        initial = Fraction(origine.poids) * Fraction(origine.masse)
        for an, date in DATES.items():
            mesures = {nom: getattr(groupe[an], nom) for nom in CHAMPS}
            _comparer(cle, an, controle[date], mesures, initial)
        # Au-dessus de la droite, le terme initial constant ne contribue plus.
        courbure = {nom: (getattr(groupe[2038], nom) - 0.7 * getattr(origine, nom)
                         - 0.3 * getattr(groupe[2045], nom)) for nom in CHAMPS}
        _comparer(cle, "courbure", controle["courbure"], courbure, Fraction(0))


def prouver_ponderation() -> None:
    """Prouver les identités pour des poids et des masses positifs ou nuls."""
    import z3

    w0, m0, w, m, wf, mf = z3.Reals("w0 m0 w m wf mf")
    autre = z3.Real("autre")
    initial = w0 * m0

    def effets(poids, masse):
        return (w0 * (masse - m0), m0 * (poids - w0), (poids - w0) * (masse - m0))

    renouvellement, ponderation, interaction = effets(w, m)
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(w0 >= 0, m0 >= 0, w >= 0, m >= 0)
    solveur.add(z3.Or(
        initial + renouvellement + ponderation + interaction != w * m,
        z3.And(initial + renouvellement + ponderation + autre == w * m, autre != interaction),
        renouvellement + interaction != w * (m - m0),
        ponderation + interaction != m * (w - w0),
        # En attribuant la moitié de l'interaction à chaque terme, on
        # retrouve aussi la différence entre les flux de premiers départs.
        (w + w0) * (m - m0) + (m + m0) * (w - w0) != 2 * (w * m - initial),
        (interaction == 0) != z3.Or(w == w0, m == m0),
        (interaction > 0) != z3.Or(z3.And(w > w0, m > m0), z3.And(w < w0, m < m0)),
        # Une génération entrante n'a aucune masse initiale. À l'extinction,
        # pondération et interaction s'annulent même si le poids a changé.
        z3.And(m0 == 0, z3.Or(ponderation != 0, renouvellement + interaction != w * m)),
        z3.And(m == 0, z3.Or(initial + renouvellement != 0, ponderation + interaction != 0))))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conservation et le signe des effets")

    # Multiplier par dix pour rester en coefficients entiers. La linéarité
    # permet d'additionner les cohortes avant ou après le calcul de courbure.
    def dix_fois(a, b, c):
        return 10 * b - 7 * a - 3 * c

    pic = dix_fois(initial, w * m, wf * mf)
    termes = [dix_fois(a, b, c) for a, b, c in
              zip(effets(w0, m0), effets(w, m), effets(wf, mf))]
    a, b, c, pente = z3.Reals("a b c pente")
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(z3.Or(
        pic != z3.Sum(termes),
        dix_fois(a, a + 3 * pente, a + 10 * pente) != 0,
        dix_fois(initial + a, w * m + b, wf * mf + c) != pic + dix_fois(a, b, c)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la décomposition de la courbure de 2038")

    # Dans une génération, opposer un profil au reste de la grille. La
    # normalisation de la survie est commune aux deux groupes. Si le cumul
    # des survivants est nul, la grille garde les poids d'origine.
    population, pa, pb, sa, sb = z3.Reals("population pa pb sa sb")
    total = pa + pb
    survivants = pa * sa + pb * sb

    def ajuster(poids, survie):
        return z3.If(survivants > 0, poids * survie * total / survivants, poids)

    qa, qb = ajuster(pa, sa), ajuster(pb, sb)
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(population >= 0, pa >= 0, pb >= 0, sa >= 0, sb >= 0)
    solveur.add(z3.Or(
        qa < 0, qb < 0, qa + qb != total,
        population * qa + population * qb != population * total,
        qa * pb * sb != qb * pa * sa,
        z3.And(sa == sb, z3.Or(qa != pa, qb != pb)),
        z3.And(survivants > 0, sa == 0, qa != 0)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conservation de la population de la génération")


def main() -> None:
    from diagnostic_ponderation import calculer_lignes

    prouver_ponderation()
    lignes = list(calculer_lignes())
    verifier_catala(lignes)
    print(f"Catala retrouve les trois effets et la dépense sur {len(lignes)} lignes.")
    print("Z3 a vérifié la conservation des montants et des effectifs et la courbure de 2038.")


if __name__ == "__main__":
    main()
