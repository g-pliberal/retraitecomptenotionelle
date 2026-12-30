"""Contrôler le partage d'une génération entre deux dates de liquidation.

    python scripts/verifier_comportements.py

Les deux dates d'ouverture sont des mois absolus pour une naissance en
janvier. Les droits annuels sont ceux que le moteur liquide à chacune
des dates. Le contrôle porte sur leur agrégation, hors revalorisations.
"""
from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from itertools import islice
from math import isclose, isfinite
from pathlib import Path

from retraite_notionnelle import cout

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "representativite" / "comportements.catala_fr"


def _choix(ligne):
    an, base, option, part, pension, autre = ligne
    if not all(isinstance(v, int) and v > 0 for v in (an, base, option)):
        raise ValueError(f"{an}, dates d'ouverture invalides")
    if not 0 <= part <= 1:
        raise ValueError(f"{an}, part de la variante hors de [0, 1]")
    if not all(isfinite(x) and x >= 0 for x in (pension, autre)):
        raise ValueError(f"{an}, montant de pension invalide")
    return dict(annee=an, date_base=base, date_option=option, part=str(Fraction(part)),
                pension_base=str(Fraction(pension)), pension_option=str(Fraction(autre)))


def _interpreter(choix):
    resultat = subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Comportements", "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps({"choix": choix}), text=True)
    return json.loads(resultat)["mesures"]


def _mesures(ligne):
    an, base, option, part, pension, autre = ligne

    def branche(date):
        ouverture, rang = divmod(date, 12)
        stock = cout._partie(an, ouverture, rang + 1)
        flux = stock - cout._partie(an - 1, ouverture, rang + 1)
        return stock, flux, cout._servie(an, ouverture, rang + 1)

    def moyenne(a, b):
        return (1 - part) * a + part * b

    stock, flux, duree = branche(base)
    stock_b, flux_b, duree_b = branche(option)
    return dict(date_moyenne=moyenne(base, option), stock=moyenne(stock, stock_b),
                flux=moyenne(flux, flux_b), mois_servis=12 * moyenne(duree, duree_b),
                droits_annuels=moyenne(pension, autre),
                versements=moyenne(pension * duree, autre * duree_b))


def verifier_catala(lignes) -> int:
    """Confronter chaque mélange aux douze mois de naissance énumérés par Catala."""
    lignes = iter(lignes)
    total = 0
    while lot := list(islice(lignes, 512)):
        mesures = _interpreter([_choix(ligne) for ligne in lot])
        for ligne, mesure in zip(lot, mesures, strict=True):
            total += 1
            for nom, attendu in _mesures(ligne).items():
                observe = Fraction(mesure[nom])
                if not isclose(observe, attendu, rel_tol=1e-12, abs_tol=1e-12):
                    raise AssertionError(
                        f"{ligne[0]}, choix {total}, {nom} vaut {attendu} contre {observe} dans Catala")
    if not total:
        raise ValueError("Aucun comportement à vérifier")
    return total


def prouver_comportements() -> None:
    """Prouver les bornes, le décompte unique et l'effet du sens du décalage."""
    import z3

    def prouver(logique, nom, hypotheses, conclusions):
        solveur = z3.SolverFor(logique)
        solveur.add(*hypotheses)
        solveur.add(z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Z3 ne prouve pas {nom}")

    # Le dernier mois de naissance de chaque branche ouvre au plus tard
    # l'année suivante. Chaque assuré entre une seule fois.
    an, d, e, b = z3.Ints("an d e b")
    janvier = 12 * an

    def entre(ouverture, debut):
        return z3.If(z3.And(debut <= ouverture, ouverture < debut + 12), 1, 0)

    def stock(ouverture, debut):
        return z3.If(ouverture < debut + 12, 1, 0)

    def mois(ouverture):
        return z3.If(ouverture < janvier, 12, z3.If(
            ouverture < janvier + 12, janvier + 12 - ouverture, 0))

    prouver("QF_LIA", "l'unicité de la première liquidation",
            [janvier <= d, d < janvier + 12, 0 <= b, b < 12],
            [entre(d + b, janvier) + entre(d + b, janvier + 12) == 1,
             entre(d + b, janvier) == stock(d + b, janvier)])
    prouver("QF_LIA", "la décroissance du service quand la date recule", [d <= e],
            [entre(d, janvier) == stock(d, janvier) - stock(d, janvier - 12),
             stock(d, janvier) >= stock(e, janvier),
             12 * stock(d, janvier) >= mois(d), mois(d) >= mois(e), mois(e) >= 0])

    # Toute date de la variante est permise. Les deux parts peuvent donc
    # entrer au cours d'exercices disjoints. x et y sont leurs fractions
    # d'entrée respectives dans le premier des deux exercices de chacune.
    p, x, y = z3.Reals("p x y")

    def melange(a, b):
        return (1 - p) * a + p * b

    parts = [p >= 0, p <= 1, x >= 0, x <= 1, y >= 0, y <= 1]
    prouver("QF_NRA", "la conservation des personnes et les bornes des parts", parts,
            [(1 - p) * x + (1 - p) * (1 - x) + p * y + p * (1 - y) == 1,
             melange(x, y) >= 0, melange(x, y) <= 1,
             melange(x, y) + melange(1 - x, 1 - y) == 1,
             z3.Implies(x >= y, melange(x, y) <= x)])

    # a et b sont les âges aux deux départs. x et y sont maintenant les
    # fractions d'année servies au cours du même exercice. Le décalage
    # de l'âge et le changement de durée servie sont de signes opposés.
    a, b, r, s = z3.Reals("a b r s")
    age = melange(a, b)
    duree = melange(x, y)
    droits = melange(r, s)
    servi = melange(r * x, s * y)
    prouver("QF_NRA", "les effets sur l'âge, les mois et les droits",
            [*parts, r >= 0, s >= 0,
             z3.Implies(a <= b, x >= y), z3.Implies(a >= b, x <= y)],
            [age - a == p * (b - a),
             z3.Implies(a <= b, z3.And(age >= a, age <= b, duree <= x, duree >= y)),
             z3.Implies(a >= b, z3.And(age <= a, age >= b, duree >= x, duree <= y)),
             z3.Implies(r <= s, z3.And(droits >= r, droits <= s)),
             z3.Implies(r >= s, z3.And(droits <= r, droits >= s)),
             servi >= 0, servi <= droits,
             servi - r * x == r * (duree - x) + p * y * (s - r),
             servi - droits * duree == p * (1 - p) * (s - r) * (y - x)])


def main():
    from diagnostic_comportements import cas_a_verifier

    total = verifier_catala(cas_a_verifier())
    print(f"Catala a vérifié {total} choix de liquidation, leurs droits et leurs mensualités.")
    prouver_comportements()
    print("Z3 a vérifié la conservation des départs et les effets sur les âges, mois et droits.")


if __name__ == "__main__":
    main()
