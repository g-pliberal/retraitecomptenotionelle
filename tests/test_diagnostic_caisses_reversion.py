"""Contrôle conditionnel des variations nettes et des affiliations projetées."""
from __future__ import annotations

import csv
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs/mesures/197/2026-12-30-controle-caisses-reversion.csv"


@pytest.fixture(scope="module")
def diag():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import diagnostic_caisses_reversion
        yield diagnostic_caisses_reversion


@pytest.fixture(scope="module")
def calcul(diag):
    return list(diag.diagnostic(SimulateurDeDonnees(Parametres())))


def test_ratio_sur_quatre_ans_et_plancher_des_entrees(diag):
    # Quatre années à stock constant, avec 10 % de sorties, puis 20 entrées et 10 sorties.
    drees = SimpleNamespace(stock={**dict.fromkeys(range(2019, 2024), 100), 2024: 110},
                            entrees={**dict.fromkeys(range(2020, 2024), 10), 2024: 20})
    caisses = [dict(caisse=c, ensemble="220", evolution_2023_pct="10", evolution_2019_pct=g)
               for c, g in (("stable", "10"), ("hausse", "32"), ("baisse", "-45"))]
    stable, hausse, baisse = diag.controle(drees, caisses)
    assert stable["stock_2023_estime"] == pytest.approx(200)
    assert stable["ratio_affiliations"] == pytest.approx(1)
    assert stable["conditionnel_2024_pct"] == stable["uniforme_2024_pct"] == 10
    assert hausse["facteur_2019_2023"] == pytest.approx(1.2)
    ratio = (1 - 0.9**4 / 1.2) / (1 - 0.9**4)
    assert hausse["ratio_affiliations"] == pytest.approx(ratio)
    assert hausse["ecart_conditionnel_points"] == pytest.approx(20 * ratio - 20)
    assert baisse["ratio_affiliations"] == 0
    assert baisse["conditionnel_2024_pct"] == -10


def test_comparaison_sur_les_memes_dix_huit_caisses(diag, calcul):
    assert [l["caisse"] for l in calcul if l["conditionnel_2024_pct"] is None] == ["enim"]
    assert diag.erreurs_absolues(calcul, "ecart_uniforme_points") == pytest.approx(
        (3.5930, 1.5158), abs=0.00005)
    assert diag.erreurs_absolues(calcul, "ecart_conditionnel_points") == pytest.approx(
        (1.4500, 1.1070), abs=0.00005)
    agirc = next(l for l in calcul if l["caisse"] == "agirc_arrco")
    assert agirc["facteur_2019_2023"] == pytest.approx(0.995 / 0.994)
    assert agirc["uniforme_2024_pct"] == pytest.approx(100 * (258_600 - 220_110) / 4_368_150)
    assert agirc["ecart_conditionnel_points"] == pytest.approx(1.61013474)


def test_flux_2025_par_caisse_et_csv_publie(calcul):
    with NOTE.open(encoding="utf-8") as flux:
        publie = list(csv.DictReader(flux))
    assert len(calcul) == len({l["caisse"] for l in calcul}) == 19
    assert somme_ordonnee(l["stock_debut_2025"] for l in calcul) == pytest.approx(8_463_970)
    for ligne, ref in zip(calcul, publie, strict=True):
        assert ligne["entrees_2025"] >= 0
        assert 0 < ligne["sorties_2025"] < ligne["stock_debut_2025"]
        net = ligne["entrees_2025"] - ligne["sorties_2025"]
        assert ligne["stock_fin_2025"] == pytest.approx(ligne["stock_debut_2025"] + net)
        assert ligne["variation_2025_pct"] == pytest.approx(100 * net / ligne["stock_debut_2025"])
        assert ligne.keys() == ref.keys()
        for champ, valeur in ligne.items():
            if valeur is None or champ == "caisse":
                assert ref[champ] == (valeur or "")
            else:
                assert float(ref[champ]) == pytest.approx(valeur, rel=1e-10)
