"""Le fonds des mauvaises années : 1 % de chaque pension de la proposition.

Décisions 73, 107, 138 et 147 du programme
(``docs/feuille_de_route_programme.md``), fiche
``data/reference/regles/proposition/fonds_des_mauvaises_annees.yaml``. Les
essais du moteur sont écrits sur le portage, dans
``tests/js/fonds-des-mauvaises-annees.test.js`` ; ce fichier les joue seuls dans
la suite rapide, et tient ce que le coût agrégé, qui s'écrit en Python, en
fait : le régime paie la même pension, le fonds en retient un centième, et la
garantie regarde ce qui reste. Les montants attendus sont posés à la main.
"""

from __future__ import annotations

import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from facade import Simulateur
from retraite_notionnelle import pont
from retraite_notionnelle.config import RACINE_DONNEES, Parametres
from retraite_notionnelle.cout import (
    CLES_CAS_TYPES, MASSE_FONDS_PAYE, MASSE_FONDS_RECU, RESSOURCES_GARANTIE, Pensionne,
    VoletLiberal, _encours_du_fonds)
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.revalorisation_servie import RevalorisationServie
from test_transition_des_pensions_en_cours import (
    SOUS_LE_COR, _du_depart, _par_tete, _parti_en_2010, _sans_node)


RACINE = Path(__file__).resolve().parents[1]


def test_les_essais_du_portage():
    _sans_node()
    execution = subprocess.run(
        ["node", "--test", "tests/js/fonds-des-mauvaises-annees.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]


def _cadre(annee_bascule: int = 2026):
    """Le simulateur du coût sous ``annee_bascule``, sa pyramide, sa
    revalorisation, et l'indice du compte refait ici sur les taux du portage."""
    simulateur = Simulateur(Parametres(**SOUS_LE_COR, annee_bascule=annee_bascule))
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


@pytest.fixture(scope="module")
def cadre():
    _sans_node()
    return _cadre()


def test_le_fonds_retient_un_centieme_et_le_regime_depense_autant(cadre):
    """1 000 € par mois en 2026, que le compte aurait servis 600 € : le régime
    général en paie 920 en 2026, le fonds en retient 9,20, et la garantie
    regarde les 910,80 € qui restent. Rien avant la bascule."""
    _, _, _, reel = cadre
    droit, compte = _du_depart(cadre, "regime_general")
    pensionne = _parti_en_2010({"regime_general": 1.0}, 1000 / droit, 600 / compte)
    for annee, niveau in ((2026, 920), (2028, 760), (2030, 600), (2050, 600)):
        masses, servie = _par_tete(pensionne, cadre, annee), niveau * reel(2026, annee)
        assert masses["notionnel_liberal"] == pytest.approx(servie, rel=1e-9), annee
        assert masses[MASSE_FONDS_RECU] == pytest.approx(0.01 * servie, rel=1e-9), annee
        assert masses[RESSOURCES_GARANTIE] == pytest.approx(0.99 * servie, rel=1e-9), annee
        assert masses[MASSE_FONDS_PAYE] == pytest.approx(0.0, abs=1e-9), annee
    avant = _par_tete(pensionne, cadre, 2025)
    assert (avant[MASSE_FONDS_RECU], avant[MASSE_FONDS_PAYE]) == (0.0, 0.0)


def test_une_caisse_a_part_n_y_verse_rien(cadre):
    """Trois quarts de régime général, un quart d'Agirc-Arrco, à parts de 750 €
    et 250 € en 2026 : le fonds ne prend que sur les premiers jusqu'en 2029,
    et sur tout à compter de 2030, quand l'Agirc-Arrco entre au compte."""
    _, _, _, reel = cadre
    (general, compte), (points, _) = (_du_depart(cadre, regime)
                                      for regime in ("regime_general", "agirc_arrco"))
    au_depart = 750 / general + 250 / points
    pensionne = _parti_en_2010({"regime_general": 750 / general / au_depart,
                                "agirc_arrco": 250 / points / au_depart},
                               au_depart, 600 / compte)
    en_2029 = _par_tete(pensionne, cadre, 2029)
    assert en_2029[MASSE_FONDS_RECU] == pytest.approx(
        0.01 * 0.75 * 680 * reel(2026, 2029), rel=1e-9)
    en_2030 = _par_tete(pensionne, cadre, 2030)
    assert en_2030[MASSE_FONDS_RECU] == pytest.approx(
        0.01 * en_2030["notionnel_liberal"], rel=1e-9)


def test_une_pension_nouvelle_y_verse_des_son_premier_jour(cadre):
    """Une pension prise en 2029 : 500 € du compte et 100 € de rente du pilier,
    sur laquelle le fonds ne prend rien. En 2029, il reçoit 5 €, et la garantie
    regarde 495 + 100 €, ouverte à chacune des cinq cohortes."""
    volet = VoletLiberal(annee_liquidation=2029, annee_ouverture_garantie=2027,
                         pension=500.0, ressources_garantie=600.0, rente_garantie=100.0)
    pensionne = Pensionne(code="x", generation=1964, annee_liquidation=2029,
                          pensions={cle: 500.0 for cle in CLES_CAS_TYPES}, propre=volet,
                          parts_regimes={"regime_general": 1.0}, bascule=2026,
                          departs=(2029,) * 5)
    masses = _par_tete(pensionne, cadre, 2029)
    recu = masses[MASSE_FONDS_RECU]
    assert masses["notionnel_liberal"] == pytest.approx(100 * recu, rel=1e-9)
    assert masses[RESSOURCES_GARANTIE] == pytest.approx(
        masses["notionnel_liberal"] * 595 / 500, rel=1e-9)


def test_l_annee_d_une_baisse_le_fonds_paie_et_le_regime_non():
    """Une réforme ouverte en 2015 aurait cinq ans de contributions en 2020,
    quand la masse salariale recule. Le régime sert ce que l'indice en fait, le
    fonds verse l'écart, et le retraité touche autant d'euros qu'en 2019."""
    _sans_node()
    cadre = _cadre(2015)
    simulateur, _, revalorisation, reel = cadre
    droit = revalorisation.coefficient_historique("regime_general", 2010, 2015)
    pensionne = _parti_en_2010({"regime_general": 1.0}, 1000 / droit, 1000 / reel(2010, 2015))
    pensionne = replace(pensionne, bascule=2015)
    prix = simulateur.macro.coefficient_prix(2019, 2020)
    baisse = reel(2019, 2020) * prix
    assert 0.95 < baisse < 0.97
    en_2019, en_2020 = (_par_tete(pensionne, cadre, annee) for annee in (2019, 2020))
    assert en_2020["notionnel_liberal"] * prix == pytest.approx(
        baisse * en_2019["notionnel_liberal"], rel=1e-9)
    assert en_2020[MASSE_FONDS_PAYE] == pytest.approx(
        (1 / baisse - 1) * en_2020["notionnel_liberal"], rel=1e-9)
    assert en_2020[RESSOURCES_GARANTIE] * prix == pytest.approx(
        en_2019[RESSOURCES_GARANTIE], rel=1e-9)


def test_l_encours_est_place_comme_la_masse_salariale():
    """3 millions par an, placés à 2 % puis 3 % : 3, puis 3 × 1,02 + 3 = 6,06,
    puis 6,06 × 1,03 + 3 = 9,2418. S'il en paie 5 la troisième année, il lui en
    reste 4,2418."""
    placement = {2027: 1.02, 2028: 1.03}
    flux = {annee: (3.0, 0.0) for annee in (2026, 2027, 2028)}
    assert _encours_du_fonds(flux, placement.get) == pytest.approx(
        {2026: 3.0, 2027: 6.06, 2028: 9.2418})
    assert _encours_du_fonds({**flux, 2028: (3.0, 5.0)}, placement.get)[2028] == pytest.approx(
        4.2418)
