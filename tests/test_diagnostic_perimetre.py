"""Vérifications du rapprochement des prestations de la DREES et du compte du COR."""

from pathlib import Path

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite


@pytest.fixture
def diagnostic(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import diagnostic_perimetre

    return diagnostic_perimetre


@pytest.fixture
def comptes():
    return DepensesRetraite(RACINE_DONNEES), ComptesRetraite(RACINE_DONNEES)


def test_les_deux_decoupages_des_cps_et_le_solde_non_attribue(diagnostic, comptes):
    r = diagnostic.rapprochement(*comptes)
    assert r["total"] == pytest.approx(426_665.3)
    assert r["repartition"] == pytest.approx(398_759.7)
    assert r["arrondi"] == pytest.approx(0.1)
    assert r["total"] - r["arrondi"] - r["repartition"] == pytest.approx(
        15_731.4 + 10_748.8 + 1_425.3)
    assert r["direct"] == 354_243.97
    assert r["derive"] == 41_094.76
    assert r["prro"] == pytest.approx(r["direct"] + r["derive"])
    assert r["prro"] - r["repartition"] == pytest.approx(-3_420.97)
    assert r["minimum"] == 4_941.15
    assert r["cor"] == pytest.approx(0.138640 * 2_935_236, abs=1e-6)
    assert r["solde"] == pytest.approx(6_661.23904, abs=1e-6)
    assert r["prro"] + r["minimum"] + r["solde"] == pytest.approx(r["cor"])
    assert 100 * r["prro"] / r["pib_insee"] == pytest.approx(13.4687204)
    assert 100 * r["prro"] / r["pib_panorama"] == pytest.approx(13.5394613)


def test_le_pib_du_panorama_reste_une_sensibilite(diagnostic, comptes):
    r = diagnostic.rapprochement(*comptes)
    assert r["solde_panorama"] == pytest.approx(4_535.056, abs=1e-6)
    assert r["solde_panorama"] - r["solde"] == pytest.approx(
        0.138640 * (2_919_900 - 2_935_236), abs=1e-6)
    assert r["cor"] == pytest.approx(r["pib_insee"] * 0.138640)


def test_le_minimum_estime_par_la_variation_du_fsv_et_la_rupture_de_2022(diagnostic, comptes):
    lignes = diagnostic.minimum_vieillesse(*comptes)
    assert list(lignes) == list(range(2021, 2026))
    assert [l.variation for l in lignes.values()] == [-4, -132, 269, 417, 300]
    assert [lignes[a].par_fsv - lignes[a].observe for a in range(2021, 2025)] == pytest.approx(
        [-54.26, -335.31, 9.70, -3.07])
    assert lignes[2024].par_pensions == pytest.approx(4_521.08 * 401_426.39 / 376_582.53)
    assert lignes[2024].par_secteurs == pytest.approx(4_521.08 * 398_759.7 / 373_834)
    assert diagnostic.erreurs_moyennes(lignes, 2021) == pytest.approx(
        (100.585, 50.76567, 50.08430), abs=1e-5)
    assert diagnostic.erreurs_moyennes(lignes, 2023) == pytest.approx(
        (6.385, 84.10411, 78.18296), abs=1e-5)


def test_le_minimum_de_2025_ne_cumule_pas_financement_et_prestation(diagnostic, comptes):
    ligne = diagnostic.minimum_vieillesse(*comptes)[2025]
    assert ligne.transfert == 4_625
    assert ligne.par_fsv == pytest.approx(4_941.15 + 4_625 - 4_325)
    assert ligne.observe is None
    assert ligne.par_pensions is None
    assert ligne.par_secteurs is None


def test_les_22_previsions_utilisent_le_rapport_de_l_annee_precedente(diagnostic, comptes):
    ecarts = diagnostic.historique(*comptes)
    assert list(ecarts) == list(range(2003, 2025))
    assert ecarts[2024] == pytest.approx((-0.278731, 0.07239), abs=1e-5)
    assert [sum(map(abs, serie)) / len(serie) for serie in zip(*ecarts.values())] == pytest.approx(
        [0.31916634, 0.05342365], abs=1e-8)
    assert all(abs(corrige) < abs(brut) for brut, corrige in ecarts.values())


def test_changer_la_cible_ne_change_pas_la_prevision_de_la_meme_annee(
        diagnostic, comptes, monkeypatch):
    cps, cor = comptes
    avant = diagnostic.historique(cps, cor)
    depense = cor.depense
    monkeypatch.setattr(cor, "depense", lambda an: depense(an) + (0.01 if an == 2023 else 0))
    apres = diagnostic.historique(cps, cor)
    assert apres[2022] == avant[2022]
    # La cible monte d'un point, les deux erreurs signées baissent d'un point.
    assert apres[2023] == pytest.approx(tuple(v - 1 for v in avant[2023]))
    assert apres[2024][0] == avant[2024][0]
    assert apres[2024][1] > avant[2024][1]


def test_la_tendance_reproduit_les_clotures_masquees_de_la_projection_insee(diagnostic):
    assert diagnostic.erreurs_de_cloture() == pytest.approx((48871, 7125, 1143), abs=1)
