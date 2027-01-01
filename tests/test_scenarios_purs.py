"""Les scénarios purs, 2 à 5 : le compte notionnel, sans rien de la proposition.

Les essais du moteur sont écrits sur le portage, dans
``tests/js/scenarios-purs.test.js`` (les attendus viennent du contrat du
diviseur, COR 2010, annexe 8, et de la loi) ; ce fichier les joue seuls dans la
suite rapide. Il tient en plus ce que le coût agrégé, qui s'écrit en Python,
fait des pensions servies : la règle du compte pour les scénarios 2 et 4, où
le compte a toujours existé. La proposition a la sienne, qu'elle seule porte :
la transition de ses pensions en cours
(``tests/test_transition_des_pensions_en_cours.py``).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from facade import Simulateur
from retraite_notionnelle import bilan_compte, pont
from retraite_notionnelle.config import RACINE_DONNEES, Parametres
from retraite_notionnelle.cout import (
    CLES_CAS_TYPES, MASSE_STOCK, REGLE_COMPTE, REGLE_PRIX, REGLE_PROSPECTIVE,
    REGLE_TRANSITION, Pensionne, VoletLiberal, _masses, regle_revalorisation)
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.revalorisation_servie import RevalorisationServie

RACINE = Path(__file__).resolve().parents[1]


def test_les_scenarios_purs_sont_le_compte_et_rien_d_autre():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/scenarios-purs.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]


def test_chaque_scenario_a_la_regle_de_ses_pensions_servies():
    assert {cle: regle_revalorisation(cle) for cle in (
        "actuel", "notionnel_retroactif", "notionnel_prospectif",
        "notionnel_retroactif_employeur", "notionnel_prospectif_employeur",
        "notionnel_liberal")} == {
        "actuel": REGLE_PRIX,
        "notionnel_retroactif": REGLE_COMPTE,
        "notionnel_prospectif": REGLE_PROSPECTIVE,
        "notionnel_retroactif_employeur": REGLE_COMPTE,
        "notionnel_prospectif_employeur": REGLE_PROSPECTIVE,
        "notionnel_liberal": REGLE_TRANSITION,
    }


def test_la_page_cout_sert_le_compte_aux_pensions_retroactives_deja_liquidees():
    """Une pension de 1 € liquidée en 2010, comptée en 2040 : l'indice du
    compte de 2011 à 2040, déflaté des prix, dans les scénarios 2 et 4. En 2026,
    ils la servent déjà sous cet indice, quand la proposition n'a fait que le
    premier cinquième du chemin. L'indice est refait ici, année par année, sur
    les taux du compte."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    simulateur = Simulateur(Parametres())
    population = Population(RACINE_DONNEES)
    revalorisation = RevalorisationServie(simulateur, 2000, 2045)
    taux, refus = pont.droit({str(annee): ("indexation.taux", pont.SIMULATEUR, annee)
                              for annee in range(2011, 2041)}, simulateur.parametres)
    assert refus == {}
    volet = VoletLiberal(annee_liquidation=2010, annee_ouverture_garantie=2015,
                         pension=1.0, ressources_garantie=1.0)
    pensionne = Pensionne(code="x", generation=1950, annee_liquidation=2010,
                          pensions={cle: 1.0 for cle in CLES_CAS_TYPES}, propre=volet,
                          parts_regimes={"regime_general": 1.0}, bascule=2026,
                          departs=(2010,) * 5)

    def reel(depuis: int, jusqua: int) -> float:
        indice = 1.0
        for annee in range(depuis + 1, jusqua + 1):
            indice *= 1.0 + taux[str(annee)][0]
        return indice / simulateur.macro.coefficient_prix(depuis, jusqua)

    masses, _, _ = _masses([pensionne], population, 2040, {"x": 1.0}, revalorisation)
    tetes = sum(population.effectif(2040 - 1950 - d, 2040) for d in range(-2, 3))
    for cle in ("notionnel_retroactif", "notionnel_retroactif_employeur"):
        assert masses[cle] == pytest.approx(tetes * reel(2010, 2040), rel=1e-9), cle
        assert bilan_compte._servie(
            cle, regle_revalorisation(cle), pensionne, 0, revalorisation, 2010, 2040, 1.0
        ) == pytest.approx(reel(2010, 2040), rel=1e-9), cle
    a_la_bascule, _, _ = _masses([pensionne], population, 2026, {"x": 1.0}, revalorisation)
    tetes = sum(population.effectif(2026 - 1950 - d, 2026) for d in range(-2, 3))
    droit = revalorisation.coefficient_historique("regime_general", 2010, 2026)
    assert a_la_bascule["notionnel_retroactif_employeur"] == pytest.approx(
        tetes * reel(2010, 2026), rel=1e-9)
    assert a_la_bascule["notionnel_liberal"] == pytest.approx(
        tetes * (0.8 * droit + 0.2 * reel(2010, 2026)), rel=1e-9)


def test_la_page_cout_partage_a_la_bascule_les_cohortes_d_une_reforme_prospective():
    """Cinq cohortes d'un même cas type partent de 2024 à 2028. Les scénarios 3
    et 5 servent aux deux premières la pension du scénario 1, 2 €, sur les
    prix : elles sont parties avant la réforme. Les trois autres, celle de 2026
    comprise, ont la pension de la réforme, 1 €, qui suit l'indice du compte
    depuis leur départ. Et avant la bascule, rien ne bouge."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    simulateur = Simulateur(Parametres())
    population = Population(RACINE_DONNEES)
    revalorisation = RevalorisationServie(simulateur, 2000, 2045)
    volet = VoletLiberal(annee_liquidation=2026, annee_ouverture_garantie=2027,
                         pension=1.0, ressources_garantie=1.0)
    pensions = {cle: 1.0 for cle in CLES_CAS_TYPES} | {"actuel": 2.0}
    pensionne = Pensionne(code="x", generation=1962, annee_liquidation=2026,
                          pensions=pensions, propre=volet, bascule=2026,
                          parts_regimes={"rafp": 1.0}, departs=(2024, 2025, 2026, 2027, 2028))
    tetes = {d: population.effectif(2040 - 1962 - d, 2040) for d in range(-2, 3)}
    masses, _, _ = _masses([pensionne], population, 2040, {"x": 1.0}, revalorisation)
    stock = 2.0 * (tetes[-2] + tetes[-1])
    reforme = sum(tetes[d] * revalorisation.coefficient(2026 + d, 2040) for d in range(3))
    for cle in ("notionnel_prospectif", "notionnel_prospectif_employeur"):
        assert masses[cle] == pytest.approx(stock + reforme, rel=1e-9), cle
        assert pensionne.pension_sous(cle, -1) == 2.0
        assert pensionne.pension_sous(cle, 0) == 1.0
    assert masses[MASSE_STOCK] == pytest.approx(stock, rel=1e-9)
    avant, _, _ = _masses([pensionne], population, 2025, {"x": 1.0}, revalorisation)
    for cle in ("notionnel_prospectif", "notionnel_prospectif_employeur", MASSE_STOCK):
        assert avant[cle] == avant["actuel"] > 0.0, cle
