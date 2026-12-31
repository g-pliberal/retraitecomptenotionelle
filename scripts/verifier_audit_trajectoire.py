"""Contrôles des mécanismes de l'audit de TRAJECTOiRE avec Catala et Z3.

    python scripts/verifier_audit_trajectoire.py --processus 3

Les poids de la grille sont des parts inconditionnelles. Les convertir en
probabilités conditionnelles permet de vérifier dans Catala la reconstitution
des dates et pensions moyennes. Ceci ne fournit pas les coefficients du logit.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from fractions import Fraction
from itertools import islice
from math import isclose, isfinite
from pathlib import Path

import audit_trajectoire as audit
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs" / "mesures" / "197" / "2026-12-30-trajectoire-"
SOURCE = RACINE / "catala" / "representativite" / "audit_trajectoire.catala_fr"


def calendrier(choix):
    """Les dates de même mois restent distinctes si leurs pensions diffèrent."""
    branches = sorted(choix, key=lambda d: d.date)
    if not branches or any(not 0 < d.part <= 1 for d in branches):
        raise ValueError("Poids hors domaine")
    total = somme_ordonnee(d.part for d in branches)
    if not isclose(total, 1, abs_tol=1e-12, rel_tol=0):
        raise ValueError("Cohorte non conservée")
    reste = Fraction(0)
    dates = []
    for d in reversed(branches):
        pension = audit.dc._ouverture(d)
        if not isfinite(pension) or pension < 0:
            raise ValueError("Pension invalide")
        reste += Fraction(d.part)
        dates.append(dict(instant=d.date, probabilite=str(Fraction(d.part) / reste),
                          pension=str(Fraction(pension))))
    attendu = (1, somme_ordonnee(d.date * d.part for d in branches) / total,
               somme_ordonnee(audit.dc._ouverture(d) * d.part for d in branches) / total)
    return list(reversed(dates)), attendu


def cas(grilles):
    # Même exemple que le programme de confrontation R. Il reste 1/8
    # de non-partants avant normalisation du calendrier sur la fenêtre.
    yield [dict(instant=834 + 3*i, probabilite="1/2", pension=str(100 + i))
           for i in range(3)], (7/8, 834 + 12/7, 100 + 4/7)
    for grille in grilles:
        for p in grille:
            for choix in p.choix:
                if choix:
                    yield calendrier(choix)


def depenses():
    """Les cinq essais de l'audit, sur une même référence : celle du 30
    décembre 2026, que ses fichiers portent. La projection du jour bouge à
    chaque correction du modèle, et ne se compare pas à eux."""
    tables = {}
    for nom in ("departs", "ancrage"):
        with NOTE.with_name(NOTE.name + nom + ".csv").open(encoding="utf-8") as f:
            tables[nom] = {l["annee"]: l for l in csv.DictReader(f)}
        if list(tables[nom]) != list(map(str, range(2025, 2071))):
            raise ValueError("Projection incomplète")
    reference = {an: (float(l["cor_pct_pib"]), float(l["modele_pct_pib"]))
                 for an, l in tables["ancrage"].items()}
    population = json.loads(NOTE.with_name(NOTE.name + "population.json").read_text(encoding="utf-8"))
    avant = population["national"]["ecarts_pt"]
    apres = population["pseudo_caisses"]["ecarts_pt"]
    if set(avant) != set(map(str, range(2025, 2071))) or avant.keys() != apres.keys():
        raise ValueError("Témoin de population incomplet")
    for an in avant:
        cible, modele = reference[an]
        yield cible, modele, cible + apres[an], avant[an], apres[an], apres[an] - avant[an]
    for nom, lignes in tables.items():
        for an, l in lignes.items():
            cible, modele = reference[an]
            if (float(l["cor_pct_pib"]), float(l["modele_pct_pib"])) != (cible, modele):
                raise ValueError(f"Témoin incorrect pour {an}")
            if nom == "ancrage":
                yield cible, modele, float(l["gel_pct_pib"]), float(l["ecart_modele_pt"]), \
                    float(l["ecart_gel_pt"]), float(l["gel_moins_modele_pt"])
            else:
                for m in audit.MODES[1:]:
                    yield cible, modele, modele + float(l[f"effet_{m}_pt"]), float(l["ecart_reference_pt"]), \
                        float(l[f"ecart_{m}_pt"]), float(l[f"effet_{m}_pt"])


def verifier_catala(calendriers, comparaisons):
    comparaisons = list(comparaisons)
    flux = iter(calendriers)
    nombre = 0
    while lot := list(islice(flux, 256)):
        entree = dict(calendriers=[dict(dates=dates) for dates, _ in lot],
                      depenses=[dict(cible=str(Fraction(c)), modele=str(Fraction(m)), variante=str(Fraction(v)))
                                for c, m, v, *_ in comparaisons])
        sortie = json.loads(subprocess.check_output(
            ["catala", "interpret", "--no-stdlib", "-s", "Audit", "-F", "json", "--input", "-", str(SOURCE)],
            input=json.dumps(entree), text=True))
        for (_, attendu), lu in zip(lot, sortie["moyennes"], strict=True):
            for cle, valeur in zip(("couverts", "date_moyenne", "pension_moyenne"), attendu, strict=True):
                if not isclose(Fraction(lu[cle]), valeur, rel_tol=1e-12, abs_tol=1e-12):
                    raise AssertionError(f"Calendrier {nombre}, {cle}")
            nombre += 1
        for donnees, lu in zip(comparaisons, sortie["ecarts"], strict=True):
            for cle, valeur in zip(("initial", "final", "effet"), donnees[3:], strict=True):
                if not isfinite(valeur) or abs(Fraction(lu[cle]) - valeur) > 2e-9:
                    raise AssertionError(f"Écart de dépense incompatible pour {cle}")
        comparaisons = []
    if not nombre:
        raise ValueError("Calendriers absents")
    return nombre


def prouver():
    """Un pas suffit par induction, le poids initial des non-partants vaut un."""
    import z3
    r, p, cumul, d, cout, a, b, x, y = z3.Reals("r p cumul d cout a b x y")

    def preuve(nom, hypotheses, conclusions):
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(*hypotheses, z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(nom)

    sortie = r * p
    apres = r - sortie
    preuve("Conservation et monotonie de la probabilité cumulée",
           [r >= 0, r <= 1, p >= 0, p <= 1, cumul + r == 1],
           [apres >= 0, apres <= r, cumul + sortie >= cumul, cumul + sortie <= 1,
            cumul + sortie + apres == 1])
    preuve("Conversion des poids, même avec deux dates identiques",
           [r > 0, d >= 0, d <= r, p == d/r, cout >= 0],
           [p >= 0, p <= 1, sortie == d, apres == r - d, sortie * cout == d * cout])
    preuve("Normalisation à l'intérieur de la fenêtre",
           [x >= 0, y >= 0, x+y > 0, x+y <= 1, a <= b],
           [x/(x+y) + y/(x+y) == 1, (a*x + b*y)/(x+y) >= a, (a*x + b*y)/(x+y) <= b])
    preuve("Regroupement au taux plein avec maintien des carrières longues",
           [r >= 0, r <= 1, x >= 0, y >= 0, x+y == 1-r, a >= 0, b >= 0],
           [r + (x+y) == 1, r*a + x*b + y*b == r*a + (1-r)*b])
    preuve("Invariance de la part de chaque groupe sous un changement d’échelle commun",
           [x > 0, a >= 0, b >= 0, a+b > 0], [(a*x)/(a*x+b*x) == a/(a+b)])
    preuve("Séparer les variations du stock et de la dépense par personne",
           [x > 0, y > 0, a >= 0, b >= 0],
           [(y-x)*(a+b)/2 + (b-a)*(x+y)/2 == y*b-x*a])
    preuve("Différence de parts de PIB à cible commune",
           [x > 0, y >= 0, a >= 0, b >= 0], [(b/x-y) - (a/x-y) == (b-a)/x])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processus", type=int, default=1)
    args = parser.parse_args()
    if args.processus < 1:
        parser.error("Au moins un processus")
    prouver()
    print("Z3 a vérifié les sept propriétés de répartition et de comparaison.")
    s, brut = audit.dc._donnees()[:2]
    base = audit.reference()
    dossiers = audit.c.dossiers(s, brut)
    parts = audit.parts_immediates(s.parametres.racine_donnees)
    autres = audit.trimestres(base, dossiers, args.processus)
    grilles = (audit.variante(base, m, dossiers, parts, autres) for m in audit.MODES)
    chiffres = list(depenses())
    n = verifier_catala(cas(grilles), chiffres)
    print(f"Catala a vérifié {n} calendriers et {len(chiffres)} écarts de dépenses.")


if __name__ == "__main__":
    main()
