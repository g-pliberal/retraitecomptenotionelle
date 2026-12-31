"""La pension moyenne de l'Ircantec, avant l'ancrage des dépenses."""

import csv
import shutil
from fractions import Fraction
from pathlib import Path
from statistics import mean

import pytest

from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees


def _pensions():
    chemin = RACINE_DONNEES / "reference" / "regimes" / "pensions_moyennes.csv"
    with chemin.open(encoding="utf-8") as flux:
        return {int(l["annee"]): float(l["pension"]) for l in
                csv.DictReader(l for l in flux if not l.startswith("#"))
                if l["caisse"] == "ircantec"}


@pytest.fixture(scope="module")
def stock():
    from retraite_notionnelle import memoire

    parametres = Parametres()
    macro = SimulateurDeDonnees(parametres).macro
    avenir = memoire.cout(parametres).avenir

    def mensuel(annee, euros):
        ligne = avenir.annee(annee)
        return (ligne.masses_regimes["ircantec"] / avenir.ancrage
                / ligne.tetes_regimes["ircantec"] / 12
                * macro.coefficient_prix(parametres.annee_euros_constants, euros))

    return mensuel


def test_la_pension_suit_les_dix_neuf_enquetes_intermediaires(stock):
    publiees = _pensions()
    assert stock(2004, 2004) == pytest.approx(73.90, abs=0.005)
    assert stock(2024, 2024) == pytest.approx(149.50, abs=0.005)
    erreurs = {a: abs(stock(a, a) / publiees[a] - 1) for a in range(2005, 2024)}
    assert max(erreurs.values()) < 0.031
    assert mean(erreurs.values()) < 0.018
    # Le changement des poids du RCI en 2013 ne coupe plus la hausse.
    assert stock(2012, 2012) < stock(2013, 2013) < stock(2014, 2014)


def test_la_pension_projetee_garde_les_points_puis_leur_pouvoir_d_achat(stock):
    for annee, point in [(2025, 0.55553), (2026, 0.56053)]:
        assert stock(annee, annee) == pytest.approx(149.50 * point / 0.54357, abs=0.005)
    for annee in range(2027, 2071):
        assert stock(annee, 2026) == pytest.approx(stock(2026, 2026), abs=0.005)


def test_la_pension_relative_se_rapproche_du_cor():
    from retraite_notionnelle import memoire

    # Classeur COR de juin 2024, feuille IRCANTEC. Deux valeurs arrondies
    # dans docs/archives/releve_des_autres_modeles/cor_caisses.yaml, mistral.
    avenir = memoire.cout().avenir
    indice = avenir.decomposition_groupes(2023, {"I": ("ircantec",)})["I"][2070][1]
    assert abs(indice / (3.3 / 4.5) - 1) < 0.05  # +30,47 % avant correction


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_mensualites_de_la_grille(stock, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_pension_ircantec import cibles_catala

    cibles = cibles_catala()
    assert set(cibles) == set(range(2004, 2027))
    assert cibles[2004] == Fraction(739, 10)
    assert cibles[2024] == Fraction(299, 2)
    for annee, cible in cibles.items():
        assert stock(annee, annee) == pytest.approx(float(cible), abs=0.005)


def test_z3_verifie_les_points_et_la_conservation_des_masses(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_pension_ircantec import prouver_stock

    prouver_stock()


def test_la_masse_conserve_les_douze_mois_de_naissance():
    from retraite_notionnelle.cout import _servie

    for mois in range(1, 13):
        for ecart in range(-1, 5):
            versements = [min(12, max(0, 12 * ecart + 14 - mois - naissance))
                          for naissance in range(1, 13)]
            assert _servie(2024 + ecart, 2024, mois) == sum(versements) / 144
    assert _servie(2023, 2024, None) == 0
    assert _servie(2024, 2024, None) == 1


def test_la_part_de_carrieres_entieres_reproduit_le_melange_de_2024():
    from retraite_notionnelle import cout, facteurs_depense

    parametres = Parametres()
    simulateur = SimulateurDeDonnees(parametres)
    pensionnes, population, poids = facteurs_depense.grille_ponderee(parametres)
    revalo = cout.RevalorisationServie(
        simulateur.pour_la_projection(), min(p.annee_liquidation for p in pensionnes)
        - cout._DEMI_TRANCHE, cout.HORIZON)
    repartition = poids(2024)
    survies = cout._survies_alignees(pensionnes, repartition, 2024)
    bruts = cout._servies_par_regime(
        pensionnes, population.au_31_decembre, 2024, repartition, revalo, survies)
    tetes, masses = [0.0, 0.0], [0.0, 0.0]
    for code, regime, n, masse in bruts:
        if regime == "ircantec":
            groupe = int(code == "contractuel_public")
            tetes[groupe] += n
            masses[groupe] += masse
    courte, longue = (m / n for m, n in zip(masses, tetes))
    cible, part = revalo.stock_ircantec(2024)
    assert courte < cible < longue
    effectif = simulateur.effectifs.beneficiaires_ircantec(2024)
    entieres = effectif * (cible - courte) / (longue - courte)
    assert 0 < entieres < tetes[1]
    assert part == round(entieres / tetes[1], 2)
