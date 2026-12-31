"""La transition des pensions déjà servies à la bascule, la règle du scénario 6.

Décisions 37, 43, 87, 109, 113, 129 et 153 du programme
(``docs/feuille_de_route_programme.md``), fiche
``data/reference/regles/proposition/transition_des_pensions_en_cours.yaml``.
Les essais du moteur sont écrits sur le portage, dans
``tests/js/transition-des-pensions-en-cours.test.js`` ; ce fichier les joue
seuls dans la suite rapide, et tient ce que le coût agrégé, qui s'écrit en
Python, en fait. Les montants attendus sont posés à la main : de 1 000 € à
600 €, l'écart de 400 € se parcourt par cinquièmes, 920, 840, 760, 680, 600.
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
    CLES_CAS_TYPES, MASSE_BAISSE_ENTIERE, REGLE_TRANSITION, RESSOURCES_GARANTIE, SCENARIOS,
    Pensionne, VoletLiberal, _masses, regle_revalorisation)
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.donnees.transition import transition_des_pensions_en_cours
from retraite_notionnelle.revalorisation_servie import RevalorisationServie

RACINE = Path(__file__).resolve().parents[1]

#: Le simulateur de la page Coût : l'Agirc-Arrco y suit la valeur de service
#: que le COR projette.
SOUS_LE_COR = dict(conventions_cor=True, minimum_vieillesse_dans_le_scenario_actuel=False)


def _sans_node() -> None:
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")


def test_les_essais_du_portage():
    _sans_node()
    execution = subprocess.run(
        ["node", "--test", "tests/js/transition-des-pensions-en-cours.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]


@pytest.fixture(scope="module")
def cadre():
    """Le simulateur du coût, sa pyramide, sa revalorisation, et l'indice du
    compte refait ici, année par année, sur les taux du portage. La transition
    seule : le fonds des mauvaises années, qui prend un centième de ces
    pensions, a ses essais à lui (``test_fonds_des_mauvaises_annees.py``)."""
    _sans_node()
    simulateur = Simulateur(Parametres(**SOUS_LE_COR, taux_fonds_mauvaises_annees=0.0))
    revalorisation = RevalorisationServie(simulateur, 2000, 2060)
    taux, refus = pont.droit({str(annee): ("indexation.taux", pont.SIMULATEUR, annee)
                              for annee in range(2011, 2061)}, simulateur.parametres)
    assert refus == {}

    def reel(depuis: int, jusqua: int) -> float:
        indice = 1.0
        for annee in range(depuis + 1, jusqua + 1):
            indice *= 1.0 + taux[str(annee)][0]
        return indice / simulateur.macro.coefficient_prix(depuis, jusqua)

    return simulateur, Population(RACINE_DONNEES), revalorisation, reel


def _parti_en_2010(regimes: dict[str, float], actuel: float, compte: float) -> Pensionne:
    """Un couple dont les cinq cohortes sont parties en 2010 ; les pensions du
    départ sont celles qui valent ``actuel`` et ``compte`` à la bascule."""
    volet = VoletLiberal(annee_liquidation=2010, annee_ouverture_garantie=2015,
                         pension=compte, ressources_garantie=compte)
    return Pensionne(code="x", generation=1950, annee_liquidation=2010,
                     pensions={cle: actuel for cle in CLES_CAS_TYPES}, propre=volet,
                     parts_regimes=regimes, bascule=2026, departs=(2010,) * 5)


def _par_tete(pensionne: Pensionne, cadre, annee: int) -> dict[str, float]:
    """Les masses d'une année, rapportées aux têtes."""
    _, population, revalorisation, _ = cadre
    masses, _, _ = _masses([pensionne], population, annee, {"x": 1.0}, revalorisation)
    tetes = sum(population.effectif(annee - 1950 - d, annee) for d in range(-2, 3))
    return {cle: masse / tetes for cle, masse in masses.items()}


def _du_depart(cadre, regime: str) -> tuple[float, float]:
    """Ce que vaut à la bascule un euro liquidé en 2010, sous le droit et sous
    le compte."""
    _, _, revalorisation, reel = cadre
    return revalorisation.coefficient_historique(regime, 2010, 2026), reel(2010, 2026)


def test_la_proposition_a_sa_regle_a_elle():
    assert regle_revalorisation("notionnel_liberal") == REGLE_TRANSITION
    assert [cle for cle, _ in SCENARIOS if regle_revalorisation(cle) == REGLE_TRANSITION] == [
        "notionnel_liberal"]


def test_la_page_cout_baisse_les_pensions_en_cours_par_cinquiemes(cadre):
    """Une pension du régime général de 1 000 € en 2026, que le compte aurait
    servie 600 € : 920 € par tête en 2026, puis 840, 760, 680 et 600 €, menés
    par la masse salariale. La masse que la baisse faite d'un coup servirait,
    600 € dès 2026, est tenue à part ; la garantie regarde la pension servie."""
    _, _, _, reel = cadre
    droit, compte = _du_depart(cadre, "regime_general")
    pensionne = _parti_en_2010({"regime_general": 1.0}, 1000 / droit, 600 / compte)
    for annee, niveau in ((2026, 920), (2027, 840), (2028, 760), (2029, 680), (2030, 600),
                          (2031, 600), (2050, 600)):
        masses = _par_tete(pensionne, cadre, annee)
        assert masses["notionnel_liberal"] == pytest.approx(
            niveau * reel(2026, annee), rel=1e-9), annee
        assert masses[RESSOURCES_GARANTIE] == pytest.approx(
            niveau * reel(2026, annee), rel=1e-9), annee
        assert masses[MASSE_BAISSE_ENTIERE] == pytest.approx(
            600 * reel(2026, annee), rel=1e-9), annee
    # Le système actuel, lui, garde les prix.
    assert _par_tete(pensionne, cadre, 2050)["actuel"] == pytest.approx(1000, rel=1e-9)


def test_la_page_cout_laisse_a_l_agirc_arrco_ses_pensions_jusqu_en_2030(cadre):
    """Trois quarts de régime général, un quart d'Agirc-Arrco : la baisse d'un
    cinquième, en 2026, ne prend que sur les trois quarts, 940 € au lieu de
    1 000. L'Agirc-Arrco sert sa valeur de service jusqu'en 2030, puis baisse à
    son tour, par cinquièmes, jusqu'en 2034."""
    _, _, revalorisation, reel = cadre
    (general, compte), (points, _) = (_du_depart(cadre, regime)
                                      for regime in ("regime_general", "agirc_arrco"))
    # Ce que chaque régime sert à la bascule : 750 € et 250 €.
    au_depart = 750 / general + 250 / points
    pensionne = _parti_en_2010({"regime_general": 750 / general / au_depart,
                                "agirc_arrco": 250 / points / au_depart},
                               au_depart, 600 / compte)
    service = 1.0129 / 1.0175
    for annee, du_general, du_point in ((2026, 920, 1000), (2029, 680, 1000), (2030, 600, 920),
                                        (2031, 600, 840), (2034, 600, 600), (2050, 600, 600)):
        jusqu_a_l_entree = min(annee, 2030)
        attendu = (0.75 * du_general * reel(2026, annee)
                   + 0.25 * du_point * service ** (jusqu_a_l_entree - 2026)
                   * reel(jusqu_a_l_entree, annee))
        assert _par_tete(pensionne, cadre, annee)["notionnel_liberal"] == pytest.approx(
            attendu, rel=1e-6), annee


def test_avant_la_bascule_la_proposition_reste_le_compte_du_scenario_4(cadre):
    """Rien ne change à ce qui la précède : la proposition est le compte
    rétroactif du scénario 4 jusqu'à elle."""
    _, _, _, reel = cadre
    droit, compte = _du_depart(cadre, "regime_general")
    pensionne = _parti_en_2010({"regime_general": 1.0}, 1000 / droit, 600 / compte)
    assert _par_tete(pensionne, cadre, 2020)["notionnel_liberal"] == pytest.approx(
        600 / compte * reel(2010, 2020), rel=1e-9)


def test_le_profil_par_age_sert_la_meme_pension_que_les_masses(cadre):
    """Le bilan du compte, qui se lit âge par âge, sert à chacun ce que la page
    Coût lui sert."""
    _, population, revalorisation, _ = cadre
    droit, compte = _du_depart(cadre, "regime_general")
    pensionne = _parti_en_2010({"regime_general": 1.0}, 1000 / droit, 600 / compte)
    for annee in (2026, 2028, 2040):
        profil = bilan_compte.profils_par_age(
            [pensionne], population, annee, ["notionnel_liberal"], {"x": 1.0}, {},
            revalorisation)["notionnel_liberal"]
        assert sum(profil.pensions.values()) == pytest.approx(
            _masses([pensionne], population, annee, {"x": 1.0},
                    revalorisation)[0]["notionnel_liberal"], rel=1e-9), annee


def test_chaque_complementaire_a_son_sort():
    """La table dit le sort de chaque régime complémentaire ou additionnel du
    catalogue, au bout de ses fusions ; trois seuls n'y sont pas : la
    complémentaire agricole, sans réserve dès 2026, le RAFP, hors répartition,
    et rien d'autre ne s'y ajoute sans qu'on le dise."""
    catalogue = Simulateur(Parametres()).catalogue

    def tete(code: str) -> str:
        while code in catalogue and catalogue[code].integre_dans:
            code = catalogue[code].integre_dans
        return code

    transition = transition_des_pensions_en_cours(RACINE_DONNEES)
    assert transition["annees_de_baisse"] == 5
    a_part = set(transition["caisses_a_part"])
    assert a_part <= set(catalogue.codes)
    tetes = {tete(code) for code in catalogue.codes
             if catalogue[code].etage in ("complementaire", "additionnel")}
    assert tetes - a_part == {"msa_rco", "rafp"}
    assert a_part - tetes == {"banque_de_france"}
