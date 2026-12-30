"""La pension moyenne de droit direct de l'Agirc-Arrco sur la grille nationale."""

import csv
import shutil
from fractions import Fraction
from pathlib import Path
from statistics import mean

import pytest

from retraite_notionnelle import memoire
from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.equilibre import DecompositionDepense
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

CAISSE = "agirc_arrco"


@pytest.fixture(scope="module")
def avenir():
    return memoire.cout().avenir


@pytest.fixture(scope="module")
def mensuel(avenir):
    parametres = Parametres()
    macro = SimulateurDeDonnees(parametres).macro

    def pension(annee, euros):
        ligne = avenir.annee(annee)
        return (ligne.masses_regimes[CAISSE] / avenir.ancrage / ligne.tetes_regimes[CAISSE]
                / 12 * macro.coefficient_prix(parametres.annee_euros_constants, euros))
    return pension


def test_la_pension_de_2024_et_les_six_autres_enquetes(mensuel):
    chemin = RACINE_DONNEES / "reference" / "regimes" / "pensions_moyennes.csv"
    with chemin.open(encoding="utf-8") as flux:
        publiees = {int(l["annee"]): float(l["pension"]) for l in
                    csv.DictReader(l for l in flux if not l.startswith("#"))
                    if l["caisse"] == CAISSE}
    assert mensuel(2024, 2024) == pytest.approx(542.20, abs=0.005)
    # En 2018, dernière valeur du point Arrco. Un point devient un
    # point Agirc-Arrco à la fusion du 1er janvier 2019.
    assert mensuel(2018, 2018) == pytest.approx(542.20 * 1.2588 / 1.4386, abs=0.005)
    erreurs = [abs(mensuel(a, a) / publiees[a] - 1) for a in range(2018, 2024)]
    assert mean(erreurs) < 0.012
    assert max(erreurs) < 0.014


def test_le_dernier_bareme_et_le_raccord_du_cor(mensuel):
    assert mensuel(2025, 2025) == pytest.approx(542.20, abs=0.005)
    assert mensuel(2026, 2026) == pytest.approx(542.20 * 1.4587 / 1.4386, abs=0.005)
    assert mensuel(2070, 2023) == pytest.approx(424.49, abs=0.01)


def test_la_trajectoire_de_la_pension_relative_suit_la_figure_2_7(avenir):
    # Le COR de juin 2026 reste un contrôle, sur sa propre base 2025.
    cor = DecompositionDepense(RACINE_DONNEES / "reference" / "macro")
    indices = avenir.decomposition_groupes(2025, {CAISSE: (CAISSE,)})[CAISSE]
    ecarts = {a: indices[a][1] / cor.indice("pension_relative", CAISSE, 2025, a) - 1
              for a in range(2025, 2071)}
    assert abs(ecarts[2070]) < 0.02
    assert max(map(abs, ecarts.values())) < 0.025
    assert mean(map(abs, ecarts.values())) < 0.017


def test_le_solde_de_la_ventilation_ne_gonfle_aucune_pension(avenir):
    for annee in range(1990, 2018):
        assert avenir.annee(annee).ecart_complementaires == 0
    ligne = avenir.annee(2024)
    assert ligne.tetes_regimes[CAISSE] == 12_795_748
    assert ligne.tetes_regimes["ircantec"] == 2_108_941
    assert ligne.ecart_complementaires > 0
    # La dépense des complémentaires reste celle de la grille, même si
    # l'écart de périmètre change. La moyenne ne prend que le droit direct.
    groupes = {"duo": (CAISSE, "ircantec")}
    indices = avenir.decomposition_groupes(2025, groupes)["duo"]
    def niveaux(ligne):
        droits = sum(ligne.masses_regimes[c] for c in groupes["duo"])
        tetes = sum(ligne.tetes_regimes[c] for c in groupes["duo"])
        depense = (droits + ligne.ecart_complementaires) * ligne.facteur_reversion
        return droits / tetes / ligne.salaire_reel, depense / (ligne.pib * ligne.coefficient_constants)
    pension, part = niveaux(avenir.annee(2025))
    for annee in range(2025, 2071):
        p, d = niveaux(avenir.annee(annee))
        assert indices[annee][1:] == pytest.approx((p / pension, d / part), rel=1e-12)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_53_mensualites(monkeypatch, mensuel):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_pension_agirc_arrco import cibles_catala

    cibles = cibles_catala()
    assert set(cibles) == set(range(2018, 2071))
    assert cibles[2024] == Fraction(54220, 100)
    for annee, cible in cibles.items():
        assert mensuel(annee, min(annee, 2026)) == pytest.approx(float(cible), abs=0.005)


def test_z3_verifie_le_stock_et_la_conservation(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_pension_agirc_arrco import prouver_stock

    prouver_stock()


@pytest.mark.parametrize("pension, solde", [(4, 140), (6, -20)])
def test_le_solde_est_signe_et_sans_beneficiaires(pension, solde):
    from retraite_notionnelle.cout import _ComplementairesSalaries

    groupe = _ComplementairesSalaries(personnes=100, contractuels=10)
    tetes = {"ircantec": 20., "agirc_arrco": 80.}
    masses = {"ircantec": 40., "agirc_arrco": 480.}
    ecart = groupe.repartir(tetes, masses, 30, 80, pension_annuelle=2,
                            part_carrieres_entieres=1, pension_agirc_arrco=pension)
    assert tetes == {"ircantec": 30, "agirc_arrco": 80}
    assert masses == {"ircantec": 60, "agirc_arrco": pension * 80}
    assert ecart == solde
    assert sum(masses.values()) + ecart == 520


def test_la_moyenne_reste_dans_le_champ_des_sources_et_change_d_unite():
    macro = SimulateurDeDonnees(Parametres()).macro
    assert macro.stock_agirc_arrco(2017, 2024) is None
    assert macro.stock_agirc_arrco(2071, 2024) is None
    # Dépenses en milliards d'euros 2023 et bénéficiaires du classeur
    # COR de juin 2024. Le seul ratio de ces deux dépenses par tête sert.
    evolution = (102.395908 / 13_718_595) / (101.394471 / 13_431_019)
    for euros in (2023, 2026):
        assert macro.stock_agirc_arrco(2027, euros) == pytest.approx(
            macro.stock_agirc_arrco(2026, euros) * evolution, rel=1e-12)
    assert macro.stock_agirc_arrco(2027, 2023) == pytest.approx(
        macro.stock_agirc_arrco(2027, 2026) * macro.coefficient_prix(2026, 2023), rel=1e-12)
