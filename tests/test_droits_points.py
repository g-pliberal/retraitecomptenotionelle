"""Vérification indépendante des points des trois profils du privé."""

import shutil
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def audit(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import verifier_droits_points

    return verifier_droits_points


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_convertit_les_anciens_points_et_proratise_les_deux_tranches(audit):
    # Barème miniature. En 1998, le cadre acquiert des points Arrco et
    # bénéficie de la garantie Agirc. En 2019, six mois valent un demi-PASS.
    ligne = dict(annee=1998, revenu="100", plafond="100", fraction="1",
                 taux_bas="1/10", taux_haut="1/5", achat_bas="2", achat_haut="1",
                 garantie="3", cotisee=True)
    recente = dict(ligne, annee=2019, fraction="1/2", garantie="0", achat_haut="2")
    cas = dict(cadre=True, lignes=[ligne, recente, dict(recente, annee=2020, cotisee=False)],
               mois_depart=2, janvier="1", novembre="2")
    controle, novembre, decembre = audit._catala(
        [cas, dict(cas, mois_depart=11), dict(cas, mois_depart=12)])
    points = 5 * Fraction("0.387464") + 3 * Fraction("0.347791548") + Fraction("7.5")
    assert Fraction(controle["annuel"]) == points
    assert Fraction(controle["verse"]) == points * (9 + 2 * 2) / 12
    assert Fraction(controle["credits"][2]["haut"]) == 0
    assert Fraction(novembre["annuel"]) == 2 * points
    assert Fraction(novembre["verse"]) == 2 * points / 6
    assert Fraction(decembre["verse"]) == 2 * points / 12


def test_deux_erreurs_de_points_qui_se_compensent_restent_visibles(audit):
    salaires = tuple(SimpleNamespace(annee=an) for an in (2023, 2024))
    carriere = SimpleNamespace(salaires=salaires)
    controle = {"credits": [{"bas": "1", "haut": "2"}] * 2}
    releve = [("agirc_arrco", 2023, 4, None), ("agirc_arrco", 2024, 2, None)]
    with pytest.raises(AssertionError, match="agirc_arrco 2023"):
        audit._comparer(("cadre", 1972), carriere, {}, controle, releve, [], 1.0)


def test_z3_verifie_les_tranches_et_le_calendrier(audit):
    pytest.importorskip("z3")
    audit.prouver_droits()
