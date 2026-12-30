"""PIB du rapport de juin 2026, prix du modèle et variantes d'emploi."""

import math
import shutil
from pathlib import Path

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.equilibre import DecompositionDepense
from retraite_notionnelle.donnees.macro import DonneesMacro


def _macro(scenario="cor_reference", emploi="cor_2026"):
    return DonneesMacro(RACINE_DONNEES, scenario, emploi)


def _volume(macro, debut, fin):
    return math.prod((1 + macro.pib_nominal(a)) / (1 + macro.inflation(a))
                     for a in range(debut + 1, fin + 1))


def test_le_pib_reel_retrouve_les_trois_periodes_du_cor():
    cor = DecompositionDepense(RACINE_DONNEES / "reference" / "macro")
    macro = _macro()
    for debut, fin in [(2025, 2030), (2030, 2045), (2045, 2070)]:
        croissance = cor.indice_croissance("pib_volume", debut, fin)
        assert _volume(macro, debut, fin) == pytest.approx(croissance, rel=1e-12)
        # La part du PIB réel hors emploi est uniforme au sein de la période.
        par_emploi = [(1 + macro.pib_nominal(a)) / (1 + macro.emploi(a))
                      for a in range(debut + 1, fin + 1)]
        assert max(par_emploi) - min(par_emploi) < 1e-14
    assert _volume(macro, 2025, 2070) == pytest.approx(1.3008365750831965, rel=1e-12)


def test_seul_le_pib_projete_des_scenarios_cor_est_corrige():
    cor, constant, haute, ocde = _macro(), _macro(emploi="constant"), _macro(
        "cor_productivite_haute"), _macro("ocde_2025", "constant")
    for a in range(2026, 2071):
        assert cor.masse_salariale(a) == pytest.approx(1.0245 * (1 + cor.emploi(a)) - 1)
        assert (1 + cor.pib_nominal(a)) / (1 + constant.pib_nominal(a)) == pytest.approx(
            1 + cor.emploi(a), rel=1e-13)
        assert (1 + haute.pib_nominal(a)) / (1 + cor.pib_nominal(a)) == pytest.approx(
            1.0275 / 1.0245, rel=1e-13)
        assert ocde.pib_nominal(a) == pytest.approx(0.03275)
    for a in (2071, 2100):
        assert cor.pib_nominal(a) == cor.masse_salariale(a)
    for a in (1950, 1990, 2024, 2025):
        assert cor.pib_nominal(a) == ocde.pib_nominal(a)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_indices_de_volume(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_pib import indices_catala

    macro = _macro()
    bornes = indices_catala()
    assert set(bornes) == {2025, 2030, 2045, 2070}
    for fin, indice in bornes.items():
        assert _volume(macro, 2025, fin) == pytest.approx(float(indice), rel=1e-12)


def test_z3_verifie_le_calage_et_le_changement_de_base(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_pib import prouver_pib

    prouver_pib()


def test_le_pib_du_bilan_retrouve_les_indices_de_volume_et_la_part_du_cor():
    from retraite_notionnelle import memoire

    cor = DecompositionDepense(RACINE_DONNEES / "reference" / "macro")
    avenir = memoire.cout().avenir
    depart = avenir.annee(2025)
    pib_2025 = depart.pib * depart.coefficient_constants
    for fin in (2030, 2045, 2070):
        ligne = avenir.annee(fin)
        pib = pib_2025 * cor.indice_croissance("pib_volume", 2025, fin)
        assert ligne.pib * ligne.coefficient_constants == pytest.approx(pib, rel=1e-12)
    # La série affichée du droit en vigueur est ancrée au COR. La masse
    # produite par la grille suit une trajectoire indépendante.
    horizon = avenir.annee(2070)
    assert horizon.part_pib("actuel") == pytest.approx(0.153, abs=1e-8)
    assert horizon.base_modele / pib == pytest.approx(0.149008, abs=1e-6)
