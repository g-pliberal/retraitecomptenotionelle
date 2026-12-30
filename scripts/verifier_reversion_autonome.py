"""Contrôler le passage des stocks de réversion à la dépense projetée.

    python scripts/verifier_reversion_autonome.py

Le témoin des droits directs vient du calcul d'activité à part fixe.
Les dépenses du COR après 2024 ne servent qu'à vérifier les écarts.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from fractions import Fraction
from math import isclose
from pathlib import Path

from extraire_reversion_drees import lire_drees
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.chargement import charger_serie_annuelle
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from verifier_calage_activite import _lire_csv

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs/mesures/197"
SOURCE = RACINE / "catala/representativite/reversion_autonome.catala_fr"
COMPTES = NOTE / "2026-12-30-reversion-autonome.csv"
TEMOIN = NOTE / "2026-12-30-calage-activite.csv"
ANNEES = range(2025, 2071)

ENTREES = ("survivants", "entrees", "masse_debut_meur", "masse_survivante_meur",
           "pension_entree_eur", "service", "prix", "pib_meur", "cor_pct_pib")
REFERENCE = ("service_2024", "part_2024", "stock_debut", "reversion_2024_meur", "ancrage_meur")
SERVICE = ("stock_fin", "masse_entrees_meur", "masse_fin_meur", "reversion_meur", "part_reversion")
COMPARAISON = ("ancien_pct_pib", "modele_pct_pib", "ecart_avant_pt", "ecart_apres_pt", "effet_pt")


def interpreter(base, exercices):
    entree = json.dumps(dict(base=base, exercices=exercices), default=str)
    sortie = subprocess.check_output(
        ["catala", "interpret", "--no-stdlib", "-s", "Reversion", "-F", "json", "--input", "-", str(SOURCE)],
        input=entree, text=True)
    return json.loads(sortie)


def prouver():
    """Chercher un contre-exemple à chaque propriété, sous ses hypothèses."""
    import z3

    def preuve(nom, hypotheses, conclusions):
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(*hypotheses, z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Échec de la preuve de {nom}")

    h, f = z3.Reals("h f")
    couple, veuve, veuf, aucun = h*f, (1-h)*f, h*(1-f), (1-h)*(1-f)
    preuve("la partition des couples selon les deux survies",
           [0 <= h, h <= 1, 0 <= f, f <= 1],
           [couple + veuve + veuf + aucun == 1, veuve + veuf <= 1,
            veuve + couple == f, veuf + couple == h])
    taux, coefficient = z3.Reals("taux coefficient")
    brut = 1-coefficient*(1-taux)
    survie = z3.If(brut > 0, brut, 0)
    preuve("la survie corrigée des sorties",
           [0 <= taux, taux <= 1, coefficient >= 0],
           [0 <= survie, survie <= 1, z3.Implies(coefficient == 1, survie == taux)])

    n, s, e = z3.Reals("n s e")
    m, v, p = z3.Reals("m v p")
    preuve("la conservation des bénéficiaires",
           [n >= s, s >= 0, e >= 0], [0 <= s+e, s+e <= n+e, (s+e)-n == e-(n-s)])
    fin = v + e*p/1_000_000
    preuve("la conservation des droits en millions d'euros",
           [m >= v, v >= 0, p >= 0, e >= 0],
           [fin >= v, (fin-m)*1_000_000 == e*p - (m-v)*1_000_000])
    moyenne = (m+fin)/2
    preuve("le service entre deux clôtures",
           [m >= 0, v >= 0, p >= 0, e >= 0],
           [moyenne >= 0, moyenne-m == fin-moyenne,
            moyenne == m - (m-v)/2 + e*p/2_000_000])

    r, d, u = z3.Reals("r d u")
    domaine = [0 <= r, r < 1, d > 0, u >= 0]
    total = (1-r)*d + r*u
    part = r*u/total
    preuve("la ventilation des droits directs et dérivés", domaine,
           [total > 0, part >= 0, part < 1, (1-part)*total == (1-r)*d])
    preuve("la comparaison à la part fixe", domaine,
           [total-d == r*(u-d), z3.Implies(u == d, part == r),
            z3.Implies(u <= d, part <= r)])
    k, origine, service = z3.Reals("k origine service")
    preuve("le changement d'unité des masses de réversion",
           [k > 0, origine > 0, service >= 0], [k*service/(k*origine) == service/origine])

    base, minimum, variation, indice = z3.Reals("base minimum variation indice")
    raccord = base-minimum + (minimum+variation)/indice
    preuve("le minimum vieillesse dans l'année du raccord", [indice > 0],
           [raccord*indice == (base-minimum)*indice + minimum + variation])
    x, y = z3.Reals("x y")
    avant = (base-minimum + (minimum+variation)/x) * x
    apres = (base-minimum + (minimum+variation)/y) * y
    preuve("l'annulation du minimum commun dans l'effet de 2025",
           [x > 0, y > 0], [apres-avant == (base-minimum)*(y-x)])
    pib, cor, autre = z3.Reals("pib cor autre")
    a, b = 100*x/pib, 100*y/pib
    preuve("l'effet en points de PIB à référence commune",
           [pib > 0], [(b-cor)-(a-cor) == b-a, (b-autre)-(b-cor) == cor-autre,
                       (b-a)*pib == 100*(y-x)])


def _verifier(annee, ligne, reperes):
    for champ, attendu in reperes.items():
        if not isclose(ligne[champ], Fraction(attendu), rel_tol=1e-12, abs_tol=1e-9):
            raise AssertionError(f"Valeur incohérente de {champ} en {annee}")


def _verifier_stock(annee, ligne, stock, masse):
    _verifier(annee, ligne, dict(stock_debut=stock, masse_debut_meur=masse))
    if not 0 <= ligne["survivants"] <= ligne["stock_debut"]:
        raise ValueError(f"Survivants hors du stock en {annee}")
    if not 0 <= ligne["masse_survivante_meur"] <= ligne["masse_debut_meur"]:
        raise ValueError(f"Masse survivante hors du stock en {annee}")
    if min(ligne["entrees"], ligne["pension_entree_eur"]) < 0:
        raise ValueError(f"Attributions négatives en {annee}")


def verifier_comptes(chemin=COMPTES, temoin=TEMOIN, *, temoin_autonome=False):
    """Le témoin par défaut conserve la part de 2024. Un second calcul de
    réversion peut aussi être comparé à la projection autonome déjà vérifiée.
    """
    cles = {(str(an),) for an in ANNEES}
    controles = ("beneficiaires", "annees_servies", "part_reversion_cor")
    comptes = _lire_csv(chemin, ("annee",), ENTREES + REFERENCE + SERVICE + COMPARAISON + controles, cles)
    communs = ("service", "service_2024", "prix", "pib_meur", "beneficiaires", "annees_servies")
    fixes = _lire_csv(temoin, ("annee",), communs + ("modele_pct_pib",), cles)

    parametres = Parametres()
    depenses = DepensesRetraite(parametres.racine_donnees)
    cor = ComptesRetraite(parametres.racine_donnees)
    macro = SimulateurDeDonnees(parametres).macro
    dossier = parametres.racine_donnees / "reference/macro"
    ipc = charger_serie_annuelle(dossier / "ipc_decembre.csv", "indice", interpolation="ponctuelle")
    if not {2023, 2024}.issubset(ipc.annees()):
        raise ValueError("IPC de décembre manquant pour le stock de référence")
    base = dict(
        masse_2023_meur=depenses.reversion(2023),
        masse_2024_meur=depenses.reversion(2024),
        prix_2023_2024=Fraction(str(ipc(2024))) / Fraction(str(ipc(2023))),
        part_2024=depenses.part_droits_derives(2024),
        service_2024=fixes["2025",]["service_2024"],
        depense_2024_meur=cor.depense(2024)*depenses.pib(2024),
        minimum_2024_meur=depenses.prestation("minimum_vieillesse", 2024),
        variation_fsv_meur=cor.transfert("fsv_prestations", 2025) - cor.transfert("fsv_prestations", 2024),
    )

    exercices = []
    drees = lire_drees(dossier / "reversion_drees.csv")
    stock, masse = drees.stock[2024], base["masse_2024_meur"]
    for an in ANNEES:
        ligne, fixe = comptes[str(an),], fixes[str(an),]
        _verifier_stock(an, ligne, stock, masse)
        stock, masse = ligne["stock_fin"], ligne["masse_fin_meur"]
        _verifier(an, ligne, {k: fixe[k] for k in communs})
        _verifier(an, ligne, dict(service_2024=base["service_2024"], part_2024=base["part_2024"],
                                   prix=macro.coefficient_prix(2024, an), ancien_pct_pib=fixe["modele_pct_pib"],
                                   cor_pct_pib=100*cor.depense(an), part_reversion_cor=depenses.part_droits_derives(an)))
        if min(ligne[k] for k in communs) <= 0 or not 0 <= ligne["part_reversion"] < 1:
            raise ValueError(f"Dépense, PIB ou part de réversion hors domaine en {an}")
        exercices.append(dict(annee=an, **{k: ligne[k] for k in ENTREES}))

    resultats = interpreter(base, exercices)
    for an, service, comparaison in zip(ANNEES, resultats["services"], resultats["comparaisons"], strict=True):
        ligne = comptes[str(an),]
        _verifier(an, ligne, {k: resultats[k] for k in ("ancrage_meur", "reversion_2024_meur")})
        _verifier(an, ligne, {k: service[k] for k in SERVICE})
        if temoin_autonome:
            # Seules les comparaisons au témoin changent. Le nouvel ancrage,
            # la dépense et son écart au COR restent recalculés par Catala.
            avant = fixes[str(an),]["modele_pct_pib"]
            comparaison.update(ancien_pct_pib=avant, ecart_avant_pt=avant-ligne["cor_pct_pib"],
                               effet_pt=Fraction(comparaison["modele_pct_pib"])-avant)
        _verifier(an, ligne, {k: comparaison[k] for k in COMPARAISON})
    return len(exercices)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comptes", type=Path, default=COMPTES)
    parser.add_argument("--temoin", type=Path, default=TEMOIN)
    args = parser.parse_args()
    prouver()
    print("Z3 a vérifié onze propriétés de survie, de stock, de masse et de dépense.")
    n = verifier_comptes(args.comptes, args.temoin)
    print(f"Catala a vérifié {n} comptes de réversion et leurs écarts au COR.")


if __name__ == "__main__":
    main()
