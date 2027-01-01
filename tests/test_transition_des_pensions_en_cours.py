"""La transition de la proposition, caisse par caisse, la règle du scénario 6.

Décisions 37, 40, 87, 109, 113, 129, 153, 154 et 155 du programme
(``proposition/docs/feuille_de_route_programme.md``), fiche
``proposition/data/reference/regles/proposition/transition_des_pensions_en_cours.yaml``.
Les essais du moteur sont écrits sur le portage, dans
``tests/js/transition-des-pensions-en-cours.test.js`` ; ce fichier les joue
seuls dans la suite rapide, et tient ce que le coût agrégé, qui s'écrit en
Python, en fait : ce qu'il paie et ce qu'il encaisse. Les montants attendus sont
posés à la main : de 1 000 € à 600 €, l'écart de 400 € se parcourt par
cinquièmes, 920, 840, 760, 680, 600.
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
    CLES_CAS_TYPES, MASSE_AU_COMPTE, REGLE_TRANSITION, RESSOURCES_GARANTIE, SCENARIOS,
    CaisseDeLaProposition, Pensionne, VoletLiberal, _avant_la_bascule, _masses, _simulations,
    regle_revalorisation)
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


def _parti_en_2010(regimes: dict[str, float], actuel: float,
                   comptes: dict[str | None, float]) -> Pensionne:
    """Un couple dont les cinq cohortes sont parties en 2010 : la pension que le
    droit leur sert, et ce que le compte servirait de chaque caisse, ``None`` pour
    la base."""
    compte = sum(comptes.values())
    volet = VoletLiberal(annee_liquidation=2010, annee_ouverture_garantie=2015,
                         pension=compte, ressources_garantie=compte,
                         caisses=tuple(CaisseDeLaProposition(caisse, 0.0, montant)
                                       for caisse, montant in comptes.items()))
    return Pensionne(code="x", generation=1950, annee_liquidation=2010,
                     pensions={cle: actuel for cle in CLES_CAS_TYPES}, propre=volet,
                     parts_regimes=regimes, bascule=2026, departs=(2010,) * 5)


def _parti_apres(annee: int, *caisses: tuple[str | None, float, float]) -> Pensionne:
    """Un couple dont les cinq cohortes partent en ``annee``, après la bascule, leur
    garantie ouverte : de chaque caisse, ce qu'elle sert elle-même et ce que le
    compte servirait."""
    pension = sum(compte for _, _, compte in caisses)
    volet = VoletLiberal(annee_liquidation=annee, annee_ouverture_garantie=annee - 2,
                         pension=pension, ressources_garantie=pension,
                         caisses=tuple(CaisseDeLaProposition(*un) for un in caisses))
    return Pensionne(code="x", generation=1950, annee_liquidation=annee,
                     pensions={cle: pension for cle in CLES_CAS_TYPES}, propre=volet,
                     bascule=2026, departs=(annee,) * 5)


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
    par la masse salariale ; la garantie regarde la pension servie."""
    _, _, _, reel = cadre
    droit, compte = _du_depart(cadre, "regime_general")
    pensionne = _parti_en_2010({"regime_general": 1.0}, 1000 / droit, {None: 600 / compte})
    for annee, niveau in ((2026, 920), (2027, 840), (2028, 760), (2029, 680), (2030, 600),
                          (2031, 600), (2050, 600)):
        masses = _par_tete(pensionne, cadre, annee)
        assert masses["notionnel_liberal"] == pytest.approx(
            niveau * reel(2026, annee), rel=1e-9), annee
        assert masses[RESSOURCES_GARANTIE] == pytest.approx(
            niveau * reel(2026, annee), rel=1e-9), annee
    # Le système actuel, lui, garde les prix.
    assert _par_tete(pensionne, cadre, 2050)["actuel"] == pytest.approx(1000, rel=1e-9)


#: La valeur de service de l'Agirc-Arrco sous le COR, en euros constants, d'une
#: année à la suivante jusqu'en 2037.
SERVICE = 1.0129 / 1.0175


def _prive_en_2010(cadre) -> Pensionne:
    """Parti en 2010 du privé : à la bascule, 750 € du régime général et 250 € de
    l'Agirc-Arrco, que le compte aurait servis 500 € et 100 €."""
    (general, compte), (points, _) = (_du_depart(cadre, regime)
                                      for regime in ("regime_general", "agirc_arrco"))
    au_depart = 750 / general + 250 / points
    return _parti_en_2010({"regime_general": 750 / general / au_depart,
                           "agirc_arrco": 250 / points / au_depart}, au_depart,
                          {None: 500 / compte, "agirc_arrco": 100 / compte})


def test_la_page_cout_laisse_a_l_agirc_arrco_ses_pensions_jusqu_en_2030(cadre):
    """La base va de 750 € à 500 € par cinquièmes, dès 2026. L'Agirc-Arrco sert
    les siens, 250 €, à sa valeur de service jusqu'en 2030 ; elle entre alors au
    compte, et les mène à ce que ses cotisations y valent, 100 €, par cinquièmes,
    jusqu'en 2034."""
    _, _, _, reel = cadre
    pensionne = _prive_en_2010(cadre)
    for annee, base, points, au_compte in (
            (2026, 700, 250, 0), (2029, 550, 250, 0), (2030, 500, 200, 20),
            (2031, 500, 150, 40), (2034, 500, 0, 100), (2050, 500, 0, 100)):
        entree = min(annee, 2030)
        attendu = ((base + au_compte) * reel(2026, annee)
                   + points * SERVICE ** (entree - 2026) * reel(entree, annee))
        assert _par_tete(pensionne, cadre, annee)["notionnel_liberal"] == pytest.approx(
            attendu, rel=1e-6), annee


def test_un_depart_d_avant_l_entree_de_sa_caisse_a_deux_payeurs(cadre):
    """Partie en 2028, sa base est toute au compte, 500 €, et l'Agirc-Arrco lui sert
    250 € à ses règles jusqu'en 2030, puis les mène aux 100 € du compte par
    cinquièmes. Partie en 2030, avec elle, la pension est au compte dès le premier
    jour, 600 €, quoi que la caisse eût servi."""
    _, _, _, reel = cadre
    pensionne = _parti_apres(2028, (None, 900.0, 500.0), ("agirc_arrco", 250.0, 100.0))
    for annee, points, au_compte in ((2028, 250, 0), (2029, 250, 0), (2030, 200, 20),
                                     (2034, 0, 100), (2050, 0, 100)):
        entree = min(annee, 2030)
        attendu = ((500 + au_compte) * reel(2028, annee)
                   + points * SERVICE ** (entree - 2028) * reel(entree, annee))
        masses = _par_tete(pensionne, cadre, annee)
        assert masses["notionnel_liberal"] == pytest.approx(attendu, rel=1e-6), annee
        assert masses[RESSOURCES_GARANTIE] == pytest.approx(attendu, rel=1e-6), annee
    avec_elle = _parti_apres(2030, (None, 900.0, 500.0), ("agirc_arrco", 250.0, 100.0))
    assert _par_tete(avec_elle, cadre, 2030)["notionnel_liberal"] == pytest.approx(600)


def test_une_caisse_qui_n_entre_pas_sert_sa_pension_pour_toujours(cadre):
    """La complémentaire des indépendants a des réserves au-delà de 2070 : ce que
    ses cotisations vaudraient au compte n'est jamais servi, et ses 250 € suivent
    les prix, à côté des 500 € de la base."""
    _, _, _, reel = cadre
    pensionne = _parti_apres(2031, (None, 0.0, 500.0), ("rci", 250.0, 100.0))
    for annee in (2031, 2050):
        assert _par_tete(pensionne, cadre, annee)["notionnel_liberal"] == pytest.approx(
            500 * reel(2031, annee) + 250, rel=1e-9), annee


def test_ce_que_la_transition_ajoute_se_lit_contre_un_compte_deja_plein(cadre):
    """Toutes les pensions déjà au compte, le salarié du privé parti en 2010 y
    toucherait 500 € de la base et 100 € de l'Agirc-Arrco, sur la masse salariale.
    En 2026, il touche 700 € et 250 € : la transition ajoute 350 €, et plus rien
    en 2034. Celle d'une caisse qui n'entre pas ajoute toujours."""
    _, _, _, reel = cadre
    pensionne = _prive_en_2010(cadre)
    for annee, ajoute in ((2026, 350.0), (2034, 0.0), (2050, 0.0)):
        masses = _par_tete(pensionne, cadre, annee)
        assert masses[MASSE_AU_COMPTE] == pytest.approx(600 * reel(2026, annee), rel=1e-9), annee
        assert masses["notionnel_liberal"] - masses[MASSE_AU_COMPTE] == pytest.approx(
            ajoute, abs=1e-6), annee
    independant = _parti_apres(2031, (None, 0.0, 500.0), ("rci", 250.0, 100.0))
    assert _par_tete(independant, cadre, 2050)[MASSE_AU_COMPTE] == pytest.approx(
        600 * reel(2031, 2050), rel=1e-9)


def test_avant_la_bascule_la_proposition_reste_le_compte_du_scenario_4(cadre):
    """Rien ne change à ce qui la précède : la proposition est le compte
    rétroactif du scénario 4 jusqu'à elle."""
    _, _, _, reel = cadre
    _, compte = _du_depart(cadre, "regime_general")
    assert _par_tete(_prive_en_2010(cadre), cadre, 2020)["notionnel_liberal"] == pytest.approx(
        600 / compte * reel(2010, 2020), rel=1e-9)


def test_la_cohorte_partie_avant_la_bascule_garde_la_part_de_chaque_caisse():
    """La grille part après, la cohorte voisine avant : le compte de celle-ci est
    celui du scénario 4, 800 €, que la base et l'Agirc-Arrco se partagent comme
    dans celui de la grille, 500 et 100. Ce que chacune lui sert se lit à la
    bascule (:func:`~retraite_notionnelle.cout.caisses_de_la_cohorte`)."""
    grille = _parti_apres(2027, (None, 900.0, 500.0), ("agirc_arrco", 250.0, 100.0)).propre
    avant = _avant_la_bascule(grille, 800.0)
    assert avant.pension == avant.ressources_garantie == 800.0
    assert [caisse for caisse, _, _ in avant.caisses] == [None, "agirc_arrco"]
    assert [droit for _, droit, _ in avant.caisses] == [0.0, 0.0]
    assert [compte for _, _, compte in avant.caisses] == pytest.approx([2000 / 3, 400 / 3])


def test_ceux_qui_partent_et_ceux_qui_attendent_melangent_leurs_caisses():
    """Une moitié travaille jusqu'à l'âge légal, l'autre l'attend : chaque caisse
    sert la moyenne des deux, et celle que l'une n'a pas compte pour rien."""
    def volet(*caisses) -> VoletLiberal:
        return VoletLiberal(annee_liquidation=2028, annee_ouverture_garantie=2028, pension=1.0,
                            ressources_garantie=1.0,
                            caisses=tuple(CaisseDeLaProposition(*un) for un in caisses))
    mele = volet((None, 900.0, 500.0), ("agirc_arrco", 250.0, 100.0)).melange(
        volet((None, 700.0, 300.0)), 0.5)
    assert mele.caisses == ((None, 800.0, 400.0), ("agirc_arrco", 125.0, 50.0))


def test_la_grille_porte_ce_que_chaque_caisse_sert_aux_cohortes_voisines():
    """Une génération de la grille en représente cinq. Née en 1966, celle-ci part du
    privé à 64 ans, que l'âge légal reporte à 65, en 2031 : elle a tout son compte.
    Mais la cohorte née deux ans plus tôt part en 2029, un an avant l'entrée de
    l'Agirc-Arrco, qui la paie encore : la grille dit ce que chaque caisse sert à
    65 ans, ce que le système actuel sert à qui part de lui-même à cet âge. La
    complémentaire d'un artisan, elle, n'entre pas, et ce qu'elle sert tient lieu
    de ce que le compte en aurait servi."""
    _sans_node()
    simulateur = Simulateur(Parametres(**SOUS_LE_COR))
    prive = "salarie_prive_non_cadre"
    cas = {"reportee": (prive, 1966, 64), "partie": (prive, 1966, 65),
           "artisan": ("artisan", 1967, 65)}
    lues, refusees = _simulations(simulateur, [
        {"cle": cle, "propositions": {},
         "carriere": simulateur.carriere_simple(naissance, "F", statut, 22, age)}
        for cle, (statut, naissance, age) in cas.items()])
    assert refusees == {}
    assert [lue["depart_reporte"] for lue in lues.values()] == [True, False, False]
    for cle, meme_depart, caisses in (("reportee", "partie", [None, "agirc_arrco"]),
                                      ("artisan", "artisan", [None, "rci"])):
        servies = lues[cle]["liberal"]["caisses"]
        actuelle = dict(lues[meme_depart]["pensions_par_regime"])
        base = actuelle.pop("regime_general")
        assert [caisse for caisse, _, _ in servies] == caisses
        assert [droit for _, droit, _ in servies] == pytest.approx(
            [base, sum(actuelle.values())]), cle
        assert lues[cle]["liberal"]["garantie"]["pension_contributive"] == pytest.approx(sum(
            droit if caisse == "rci" else compte for caisse, droit, compte in servies)), cle


def test_le_profil_par_age_sert_la_meme_pension_que_les_masses(cadre):
    """Le bilan du compte, qui se lit âge par âge, sert à chacun ce que la page
    Coût lui sert."""
    _, population, revalorisation, _ = cadre
    pensionne = _prive_en_2010(cadre)
    for annee in (2020, 2026, 2028, 2032, 2040):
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

    transition = transition_des_pensions_en_cours()
    assert transition["annees_de_baisse"] == 5
    a_part = set(transition["caisses_a_part"])
    assert a_part <= set(catalogue.codes)
    tetes = {tete(code) for code in catalogue.codes
             if catalogue[code].etage in ("complementaire", "additionnel")}
    assert tetes - a_part == {"msa_rco", "rafp"}
    assert a_part - tetes == {"banque_de_france"}
