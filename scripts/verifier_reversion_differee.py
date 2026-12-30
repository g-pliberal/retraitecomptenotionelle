"""Contrôler les délais de réversion, le partage et les deux comptes annuels.

    python scripts/verifier_reversion_differee.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

import verifier_reversion_autonome as autonome
from extraire_reversion_drees import lire_drees
from retraite_notionnelle.config import Parametres
from verifier_calage_activite import _lire_csv
from verifier_reversion_autonome import ANNEES, COMPARAISON, _verifier

SOURCE = autonome.SOURCE.with_name("reversion_differee.catala_fr")
COMPTES = autonome.NOTE / "2026-12-30-reversion-differee.csv"
RETROSPECTIVE = autonome.NOTE / "2026-12-30-reversion-differee-retrospective.csv"
FLUX = ("immediates_conjoints", "immediates_ex", "differees_conjoints", "differees_ex",
        "attente_debut", "mises_en_attente", "deces_attente", "pension_conjoints_eur", "pension_ex_eur")
BILAN = ("attente_fin", "entrees", "masse_conjoints_meur", "masse_ex_meur", "masse_entrees_meur",
         "pension_entree_eur")
PROJECTION = ("service", "service_2024", "prix", "pib_meur", "part_2024", "ancrage_meur",
              "part_reversion", "cor_pct_pib")


def interpreter(*, mariages=(), flux=(), comptes=()):
    entree = json.dumps(dict(mariages=mariages, flux=flux, comptes=comptes), default=str)
    sortie = subprocess.check_output(
        ["catala", "interpret", "--no-stdlib", "-s", "Differe", "-F", "json", "--input", "-", str(SOURCE)],
        input=entree, text=True)
    return json.loads(sortie)


def prouver():
    """Compléter les propriétés du calcul de réversion par celles des délais et du partage."""
    import z3

    def preuve(nom, hypotheses, conclusions):
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(*hypotheses, z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Échec de la preuve de {nom}")

    n, s, q = z3.Reals("n s q")
    deces, ouverts, restants = n*(1-s), n*s*q, n*s*(1-q)
    preuve("la survie et la liquidation conditionnelle dans la file",
           [n >= 0, 0 <= s, s <= 1, 0 <= q, q <= 1],
           [deces >= 0, ouverts >= 0, restants >= 0, deces + ouverts + restants == n])

    fraction, report = z3.Reals("fraction report")
    differe = fraction + (1-fraction)*report
    preuve("le report de décembre sur les seules ouvertures encore immédiates",
           [0 <= fraction, fraction <= 1, 0 <= report, report <= 1],
           [fraction <= differe, differe <= 1, (1-fraction)*(1-report) + differe == 1,
            z3.Implies(fraction == 1, differe == 1)])

    m, d, x, y, i, j = z3.Reals("m d x y i j")
    domaine = [n >= 0, m >= 0, d >= 0, x >= 0, y >= 0, i >= 0, j >= 0, d+x+y <= n]
    fin = n + m - d - x - y
    preuve("le report des mises en attente de l'année entière", domaine,
           [fin >= m, fin <= n+m, z3.Implies(n == 0, fin == m)])
    conjoints, ex = i+x, j+y
    preuve("la conservation des personnes entre attentes, décès et attributions", domaine,
           [fin + d + conjoints + ex == n + m + i + j])

    a, b, droit = z3.Reals("a b droit")
    part, autre = droit*a/(a+b), droit*b/(a+b)
    preuve("la conservation intégrale du droit au prorata des durées",
           [a >= 0, b >= 0, a+b > 0, droit >= 0],
           [part >= 0, autre >= 0, part + autre == droit, part*b == autre*a,
            z3.Implies(a == 0, autre == droit), z3.Implies(b == 0, part == droit),
            z3.Implies(a == b, autre == droit/2)])

    c, e, surplus, prorata = z3.Reals("c e surplus prorata")
    concours = z3.If(c < surplus, c, surplus)
    uc, ue = c-concours*prorata, e-concours*(1-prorata)
    preuve("un seul droit par décès en cas de concours partiel",
           [c >= 0, e >= surplus, surplus >= 0, 0 <= prorata, prorata <= 1],
           [0 <= uc, uc <= c, 0 <= ue, ue <= e, uc+ue == c+e-concours])

    pension, pension_ex = z3.Reals("pension pension_ex")
    masse = conjoints*pension + ex*pension_ex
    preuve("les quatre flux de droits entrants en euros",
           [*domaine, pension >= 0, pension_ex >= 0],
           [masse == i*pension + x*pension + j*pension_ex + y*pension_ex,
            z3.Implies(conjoints + ex == 0, masse == 0)])
    moyenne = masse/(conjoints + ex)
    preuve("la moyenne pondérée des pensions de réversion",
           [*domaine, pension >= 0, pension_ex >= 0, conjoints + ex > 0],
           [moyenne*(conjoints + ex) == masse, (moyenne-pension)*(moyenne-pension_ex) <= 0])

    direct, derive = z3.Reals("direct derive")
    fraction = derive/(direct+derive)
    preuve("la reconstitution du total depuis les droits directs",
           [direct > 0, derive >= 0], [direct/(1-fraction) == direct+derive])
    avant, apres, r, t = z3.Reals("avant apres r t")
    preuve("la variation avec deux ancrages distincts",
           [avant > 0, apres > 0, 0 <= r, r < 1, 0 <= t, t < 1],
           [apres/(1-t) - avant/(1-r) == (apres-avant)/(1-t) + avant*(t-r)/((1-t)*(1-r))])


def verifier_partages():
    """Exemples unitaires, distincts des pensions moyennes de la projection."""
    from reversion_differee import Hypotheses, _partager

    cas = [(12, 0, 12000, 0), (0, 12, 0, 12000), (12, 12, 6000, 6000),
           (18, 6, 9000, 3000), (6, 18, 3000, 9000)]
    mariages = [dict(droit_eur=12000, duree_conjoint=a, duree_ex=b) for a, b, _, _ in cas]
    partages = interpreter(mariages=mariages)["partages"]
    for (a, b, c, e), parts in zip(cas, partages, strict=True):
        cle = Hypotheses(duree_conjoint=a or 1, duree_ex=b or 1).part_ex
        uc, ue = _partager(int(a > 0), int(b > 0), int(b > 0), cle)
        if (12000*uc, 12000*ue) != (c, e):
            raise AssertionError("Mauvaise ventilation du modèle entre les deux mariages")
        if (Fraction(parts["conjoint_eur"]), Fraction(parts["ex_eur"])) != (c, e):
            raise AssertionError("Mauvaise ventilation du droit entre les deux mariages")
    return len(cas)


def _verifier_attente(an, ligne, precedent):
    if any(ligne[k] < 0 for k in FLUX+BILAN):
        raise ValueError(f"Flux, stock ou montant de réversion négatif en {an}")
    if precedent is not None:
        _verifier(an, ligne, dict(attente_debut=precedent))
    # Les mises en attente du millésime ne peuvent pas financer des sorties.
    sorties = ligne["deces_attente"] + ligne["differees_conjoints"] + ligne["differees_ex"]
    if sorties > ligne["attente_debut"] + Fraction(1, 10**8):
        raise ValueError(f"Sorties supérieures à la file initiale en {an}")


def verifier_retrospective(chemin=RETROSPECTIVE):
    """Rejouer les quatre files et confronter les entrées à la source DREES."""
    periode = range(2021, 2025)
    cles = {(str(an),) for an in periode}
    champs = tuple("entrees_prevues" if k == "entrees" else k for k in BILAN)
    comptes = _lire_csv(chemin, ("annee",), FLUX+champs+(
        "entrees_drees", "ecart_entrees_pct", "stock_prevu", "sorties_prevues"), cles)
    drees = lire_drees(Parametres().racine_donnees / "reference/macro/reversion_drees.csv")
    flux = [{k: comptes[str(an),][k] for k in FLUX} for an in periode]
    precedent, stock = None, drees.stock[2020]
    for an, bilan in zip(periode, interpreter(flux=flux)["bilans"], strict=True):
        ligne = comptes[str(an),]
        ligne["entrees"] = ligne["entrees_prevues"]
        _verifier_attente(an, ligne, precedent)
        _verifier(an, ligne, {k: bilan[k] for k in BILAN})
        _verifier(an, ligne, dict(entrees_drees=drees.entrees[an],
                                  ecart_entrees_pct=100*(ligne["entrees"]/drees.entrees[an]-1),
                                  stock_prevu=stock + ligne["entrees"] - ligne["sorties_prevues"]))
        precedent, stock = ligne["attente_fin"], ligne["stock_prevu"]
    return len(flux)


def verifier_comptes(chemin=COMPTES, temoin=autonome.COMPTES):
    # De la part figée à la réversion autonome, puis de celle-ci aux délais.
    # Chaque rejeu rétablit son propre minimum vieillesse en 2025.
    autonome.verifier_comptes(temoin)
    autonome.verifier_comptes(chemin, temoin, temoin_autonome=True)
    cles = {(str(an),) for an in ANNEES}
    comptes = _lire_csv(chemin, ("annee",), FLUX+BILAN+PROJECTION+COMPARAISON, cles)
    anciens = _lire_csv(temoin, ("annee",), ("ancrage_meur", "part_reversion"), cles)
    flux, projections = [], []
    precedent = None  # Des droits nés avant 2025 sont déjà en attente en 2025.
    for an in ANNEES:
        ligne, avant = comptes[str(an),], anciens[str(an),]
        _verifier_attente(an, ligne, precedent)
        precedent = ligne["attente_fin"]
        flux.append({k: ligne[k] for k in FLUX})
        projections.append(dict(ancrage_precedent_meur=avant["ancrage_meur"],
                                part_precedente=avant["part_reversion"],
                                **{k: ligne[k] for k in PROJECTION}))

    resultats = interpreter(flux=flux, comptes=projections)
    for an, bilan, comparaison in zip(ANNEES, resultats["bilans"], resultats["comparaisons"], strict=True):
        ligne = comptes[str(an),]
        _verifier(an, ligne, {k: bilan[k] for k in BILAN})
        _verifier(an, ligne, {k: comparaison[k] for k in COMPARAISON})
    return len(flux)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comptes", type=Path, default=COMPTES)
    parser.add_argument("--temoin", type=Path, default=autonome.COMPTES)
    args = parser.parse_args()
    autonome.prouver()
    prouver()
    print("Z3 a vérifié les onze propriétés initiales et dix propriétés supplémentaires.")
    print(f"Catala a vérifié {verifier_partages()} cas de partage entre mariages.")
    print(f"Catala a rejoué les {verifier_retrospective()} années de la rétrospective DREES.")
    n = verifier_comptes(args.comptes, args.temoin)
    print(f"Catala a contrôlé {n} files d'attente et les deux projections sur {n} exercices.")


if __name__ == "__main__":
    main()
