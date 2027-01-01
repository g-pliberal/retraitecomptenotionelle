"""La réversion de l'Agirc dès cinquante-cinq ans, pour un décès de mars 1994 à 2018, et celle de
l'assuré mort en activité, que l'Arrco règle depuis décembre 2023.

Les sources, lues le 31 décembre 2026 : la convention collective nationale du 14 mars 1947,
annexe I, article 12, et la délibération D 49 de la Commission paritaire (« Textes mis à jour au
18 février 2015 ») ; le guide réglementaire Agirc-Arrco de mars 2016, VIII.4.4, « Décès du
participant après le 28 février 1994 » (dossier du projet, ``sources/agirc-arrco/``) ; l'avenant
n° 19 du 14 décembre 2023 à l'accord du 17 novembre 2017 (KALIARTI000049366701). Chaque montant
attendu en est posé à la main. Les droits que la réversion prend, sa majoration pour enfants et le
capital qui la supprime sont dans ``tests/test_reversion_agirc_arrco_avant_2019.py``.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.donnees.chargement import Fiabilite

import facade
from facade import reversion
from outils_pont import Saisies
from test_reversion import CADRE_AUX_TROIS_ENFANTS, _carriere

HAUTE = Fiabilite.HAUTE

#: Des ressources qui passent le plafond du régime général — 2 080 fois le SMIC horaire, de
#: 18 428,80 € en 2010 à 24 710,40 € en 2025 — et lui font tout refuser.
AU_DESSUS_DU_PLAFOND = 60_000.0


@pytest.fixture
def simulateur(request) -> facade.Simulateur:
    return facade.simulateur_du_test(request)


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    return Saisies(facade.Simulateur)


def _lignes(simulateur, conjoint, deces, autres=("regime_general",), coefficient=1.0,
            actif=False, **survivant):
    """Régime par régime, la réversion d'un cadre qui avait 10 000 € de droits à l'Agirc, que
    ``coefficient`` réduisait, 1 000 € de majoration pour enfants en plus, et 10 000 € dans
    chacun des ``autres`` régimes ; ``actif``, il est mort avant sa retraite."""
    naissance = int(deces[:4]) - (55 if actif else 65)
    carriere = _carriere(simulateur, naissance, 62.0, conjoint, deces, **survivant)
    rendue = reversion(
        simulateur.scenario_actuel,
        [("agirc", 10000.0 * coefficient, HAUTE), *((r, 10000.0, HAUTE) for r in autres)],
        carriere, int(deces[:4]), majorations={"agirc": 1000.0 * coefficient},
        majorations_sans_anticipation={"agirc": [1000.0, 1000.0]},
        abattements={"agirc": {"coefficient": coefficient, "effet": None}},
        avant_le_depart=actif)
    return {ligne.regime: ligne for ligne in rendue.regimes}


def _agirc(simulateur, conjoint, deces, **options):
    return _lignes(simulateur, conjoint, deces, **options)["agirc"]


# -- le taux plein dès cinquante-cinq ans --------------------------------------------------
#
# Annexe I, article 12, § 1er : « Le conjoint, veuf ou veuve, d'un participant décédé après le 28
# février 1994 bénéficie, à partir de 60 ans, [...] d'une allocation de réversion calculée sur la
# base de 60 % des droits du participant décédé » ; « Toutefois, dans le cas où le conjoint
# survivant d'un participant a droit à 55 ans (ou au-delà de cet âge si le décès intervient alors
# qu'il a plus de 55 ans) au bénéfice de la pension de réversion du régime d'assurance vieillesse
# de la Sécurité sociale, il peut bénéficier d'une allocation de réversion calculée sur la base
# d'un nombre de points correspondant à 60 % de ceux du participant décédé ».

@pytest.mark.parametrize("conjoint, deces, base, effet", [
    # Cinquante-cinq ans le 10 mars 2015, après le décès : l'un et l'autre régime en avril.
    ("1960-03-10", "2010-05-10", "2015-04-01", "2015-04-01"),
    # Cinquante-sept ans au décès : dès le mois qui suit.
    ("1953-01-15", "2010-05-10", "2010-06-01", "2010-06-01"),
    # Le régime général sert dès cinquante et un ans la réversion d'un décès d'avant 2009 ;
    # l'Agirc, non : « La condition d'âge de 55 ans [...] doit toujours être remplie »
    # (VIII.4.4, 3, d).
    ("1960-03-10", "2008-05-10", "2011-04-01", "2015-04-01"),
    # Mort en 1995, quand l'Arrco servait dès cinquante ans : l'Agirc a déjà sa règle.
    ("1945-03-10", "1995-05-10", "2000-04-01", "2000-04-01")])
def test_qui_a_la_reversion_de_base_recoit_soixante_pour_cent_des_cinquante_cinq_ans(
        simulateur, conjoint, deces, base, effet):
    lignes = _lignes(simulateur, conjoint, deces)
    assert (lignes["regime_general"].date_effet, lignes["regime_general"].montant > 0) == (
        base, True)
    agirc = lignes["agirc"]
    assert (agirc.date_effet, agirc.taux, agirc.motif) == (effet, 0.60, "servie")
    assert agirc.montant == pytest.approx(6000.0 + 600.0)
    assert agirc.revisions == ()


# D 49 : « le conjoint d'un participant décédé peut bénéficier d'une allocation de réversion dans
# les mêmes conditions à partir de 55 ans, dès lors qu'il a droit au bénéfice d'une pension de
# réversion du régime des assurances sociales agricoles ou du régime de la Caisse autonome
# nationale de Sécurité sociale dans les mines. » La fonction publique n'y est pas.

@pytest.mark.parametrize("autre, taux", [
    ("regime_general", 0.60), ("msa_salaries", 0.60), ("fonction_publique_etat", 0.52)])
def test_seule_la_reversion_des_regimes_que_l_agirc_nomme_donne_le_taux_plein(
        simulateur, autre, taux):
    lignes = _lignes(simulateur, "1955-03-10", "2010-05-10", autres=(autre,))
    assert (lignes[autre].date_effet, lignes[autre].montant > 0) == ("2010-06-01", True)
    assert (lignes["agirc"].date_effet, lignes["agirc"].taux) == ("2010-06-01", taux)


def test_le_regime_general_que_le_plafond_commun_met_a_zero_donne_quand_meme_le_taux_plein(
        simulateur):
    """Le défunt avait aussi une pension de libéral : un seul plafond de ressources borne les deux
    réversions, et ce qui en reste, 18 428,80 € moins 14 000 € en 2010, va d'abord à celle des
    libéraux. Le conjoint n'en est pas moins admis à celle du régime général."""
    lignes = _lignes(simulateur, "1955-03-10", "2010-05-10", autres=("cnavpl", "regime_general"),
                     ressources=14_000.0)
    assert (lignes["cnavpl"].montant, lignes["regime_general"].montant) == (
        pytest.approx(4_428.80), 0.0)
    assert (lignes["agirc"].date_effet, lignes["agirc"].taux) == ("2010-06-01", 0.60)


# -- le taux minoré ------------------------------------------------------------------------
#
# Même article : « Si le conjoint survivant demande la liquidation de l'allocation de réversion à
# 55 ans, cette allocation est calculée sur la base d'un nombre de points correspondant à 52 % de
# ceux du participant décédé ; pour une liquidation à 56 ans, le taux est de 53,6 % ; à 57 ans :
# 55,2 % ; à 58 ans : 56,8 % et à 59 ans : 58,4 %. » Le guide, VIII.4.4, 2 : un coefficient
# « variable selon l'âge entier révolu de l'ayant droit à la date d'effet de la pension ».

@pytest.mark.parametrize("conjoint, effet, taux", [
    ("1960-03-10", "2015-04-01", 0.52),
    # Cinquante-cinq ans le 20 mai 2010, dix jours après le décès.
    ("1955-05-20", "2010-06-01", 0.52),
    ("1954-03-10", "2010-06-01", 0.536),
    ("1953-03-10", "2010-06-01", 0.552),
    ("1952-03-10", "2010-06-01", 0.568),
    ("1951-03-10", "2010-06-01", 0.584),
    # Soixante ans en juillet 2010, ou le 31 mai, la veille de la date d'effet.
    ("1950-07-10", "2010-06-01", 0.584), ("1950-05-31", "2010-06-01", 0.60),
    # Soixante ans le jour même de la date d'effet : « l'âge entier révolu » est de soixante ans.
    ("1950-06-01", "2010-06-01", 0.60),
    ("1940-03-10", "2010-06-01", 0.60)])
def test_sans_elle_le_taux_suit_l_age_entier_a_la_date_d_effet(
        simulateur, conjoint, effet, taux):
    """Et sa majoration pour enfants le suit, « réversibles au taux de la réversion » (guide,
    X.3.2.3.2)."""
    lignes = _lignes(simulateur, conjoint, "2010-05-10", ressources=AU_DESSUS_DU_PLAFOND)
    assert lignes["regime_general"].montant == 0.0
    agirc = lignes["agirc"]
    assert (agirc.date_effet, agirc.taux) == (effet, taux)
    assert agirc.motif == ("minoree" if taux < 0.60 else "servie")
    assert agirc.majoration == pytest.approx(taux * 1000.0)
    assert agirc.montant == pytest.approx(taux * (10000.0 + 1000.0))
    assert agirc.revisions == ()


def test_les_points_de_l_arrco_n_ont_pas_de_taux_minore(simulateur):
    """« L'âge de la réversion est fixé à 55 ans » à l'Arrco d'un décès depuis juillet 1996
    (VIII.4.2) : 60 % sans autre condition."""
    lignes = _lignes(simulateur, "1955-03-10", "2010-05-10",
                     autres=("arrco", "agirc_entreprises_nouvelles", "regime_general"),
                     ressources=AU_DESSUS_DU_PLAFOND)
    assert {r: (l.date_effet, l.taux) for r, l in lignes.items() if r != "regime_general"} == {
        "agirc": ("2010-06-01", 0.52), "agirc_entreprises_nouvelles": ("2010-06-01", 0.52),
        "arrco": ("2010-06-01", 0.60)}


# « La condition d'âge ne s'applique pas si le conjoint a au moins deux enfants à charge [...] à la
# date du décès du participant, ou s'il est invalide » (article 12, § 1er) : sans âge, pas de
# taux minoré.

@pytest.mark.parametrize("survivant, effet", [
    ({"invalidite": "2008-03"}, "2010-06-01"), ({"invalidite": "2012-03"}, "2012-04-01"),
    ({"enfants": 2, "naissances": ("2000-04-10", "2003-05-10")}, "2010-06-01")])
def test_l_invalidite_et_deux_enfants_a_charge_donnent_le_taux_plein(
        simulateur, survivant, effet):
    agirc = _agirc(simulateur, "1966-01-15", "2010-05-10", ressources=AU_DESSUS_DU_PLAFOND,
                   **survivant)
    assert (agirc.date_effet, agirc.taux, agirc.motif) == (effet, 0.60, "servie")


def test_l_invalidite_venue_apres_ne_releve_pas_le_taux(simulateur):
    """« Ces coefficients sont d'application définitive » (VIII.4.4, 4) : seule la réversion du
    régime de base les lève. Invalide à cinquante-sept ans, le conjoint garde ses 52 %."""
    agirc = _agirc(simulateur, "1955-03-10", "2008-05-10", ressources=AU_DESSUS_DU_PLAFOND,
                   invalidite="2012-03")
    assert (agirc.date_effet, agirc.taux, agirc.revisions) == ("2010-04-01", 0.52, ())


@pytest.mark.parametrize("deces, effet", [
    # Avant mars 1994, la veuve à cinquante ans (délibération D 60).
    ("1994-02-10", "2005-04-01"), ("1994-03-10", "2010-04-01")])
def test_le_taux_minore_ne_vaut_que_depuis_mars_1994(simulateur, deces, effet):
    agirc = _agirc(simulateur, "1955-03-10", deces, ressources=AU_DESSUS_DU_PLAFOND)
    assert (agirc.date_effet, agirc.taux) == (effet, 0.60 if deces < "1994-03" else 0.52)


# -- le retour à soixante pour cent ---------------------------------------------------------
#
# Guide, VIII.4.4, 4 : « Ces coefficients sont d'application définitive. Toutefois, cette
# application cesse lorsque le veuf ou la veuve obtient ultérieurement à sa pension de réversion, la
# pension de réversion du régime de base de Sécurité sociale. »

#: Le conjoint a cinquante-cinq ans au décès et gagne 60 000 € jusqu'au 31 mars 2017 : le régime
#: général, qui ne lui sert rien, le révise en avril sur ses revenus de janvier à mars, puis le
#: 1er juillet, quand les trois mois qui précèdent n'en portent plus (R. 353-1-1).
TRAVAILLE_JUSQU_EN_2017 = {"ressources": AU_DESSUS_DU_PLAFOND,
                           "activite": AU_DESSUS_DU_PLAFOND, "fin_d_activite": "2017-03-31"}


def test_la_reversion_de_base_obtenue_plus_tard_ramene_le_taux_a_soixante_pour_cent(simulateur):
    lignes = _lignes(simulateur, "1955-03-10", "2010-05-10", **TRAVAILLE_JUSQU_EN_2017)
    base = lignes["regime_general"]
    assert (base.montant, base.revisions[-1]) == (0.0, ("2017-07-01", pytest.approx(-5400.0)))
    agirc = lignes["agirc"]
    assert (agirc.date_effet, agirc.taux) == ("2010-06-01", 0.52)
    assert agirc.montant == pytest.approx(5200.0 + 520.0)
    # Elle y gagne ce qui sépare 60 % de 52 %, sur ses droits et sur sa majoration.
    assert agirc.revisions == (("2017-07-01", pytest.approx(-880.0)),)
    assert (agirc.revision_effet, agirc.reduction_de_la_revision) == (
        "2017-07-01", pytest.approx(-880.0))


@pytest.mark.parametrize("reprise, revisions", [
    ((), ()),
    # Il cesse de travailler en mars 2017 : le régime général lui rend la sienne en juillet.
    ((("2017-04-01", 0.0),), (("2017-07-01", pytest.approx(-880.0)),))])
def test_la_reversion_de_base_suspendue_a_cinquante_cinq_ans_laisse_le_taux_minore(
        simulateur, reprise, revisions):
    """Le taux plein est à qui « a droit à 55 ans » à celle du régime de base (article 12). Un
    décès de 2008 la lui ouvre à cinquante et un ans, en avril 2011 ; il travaille depuis janvier
    2013, et elle est suspendue quand l'Agirc ouvre la sienne, en avril 2015."""
    lignes = _lignes(simulateur, "1960-03-10", "2008-05-10",
                     variations=(("2013-01-01", AU_DESSUS_DU_PLAFOND), *reprise))
    base = lignes["regime_general"]
    assert (base.date_effet, base.montant) == ("2011-04-01", pytest.approx(5400.0))
    assert base.revisions[:2][-1][1] == pytest.approx(5400.0)
    agirc = lignes["agirc"]
    assert (agirc.date_effet, agirc.taux) == ("2015-04-01", 0.52)
    assert agirc.revisions == revisions


def test_le_remariage_qui_la_precede_l_arrete_a_son_taux_minore(simulateur):
    """Éteinte en juillet 2015 par le mariage de juin, la réversion de l'Agirc ne revient pas à
    60 % en 2017."""
    agirc = _agirc(simulateur, "1955-03-10", "2010-05-10", nouvelle_union="mariage",
                   union_depuis="2015-06-15", **TRAVAILLE_JUSQU_EN_2017)
    assert (agirc.date_effet, agirc.taux, agirc.fin) == ("2010-06-01", 0.52, "2015-07-01")
    assert (agirc.revisions, agirc.reduction_de_la_revision) == ((), 0.0)


@pytest.mark.parametrize("coefficient, motif, minoree, majoration, entiere, majoration_entiere", [
    # Parti avec 0,55, le défunt touchait 5 500 € pour 10 000 € de droits : 52 % en passent, non
    # 60 %.
    (0.55, "minoree", 5200.0, 520.0, 5500.0, 550.0),
    # Avec 0,50, ni 52 ni 60 % ne passent 5 000 € : l'âge n'y réduit rien.
    (0.50, "servie", 5000.0, 500.0, 5000.0, 500.0),
    (0.88, "minoree", 5200.0, 520.0, 6000.0, 600.0)])
def test_la_reversion_minoree_ne_depasse_pas_non_plus_la_retraite_du_defunt(
        simulateur, coefficient, motif, minoree, majoration, entiere, majoration_entiere):
    """« le nombre de points attribués au conjoint survivant ne peut pas dépasser celui inscrit au
    compte du participant décédé compte tenu éventuellement du coefficient d'anticipation »
    (article 12, § 1er)."""
    agirc = _agirc(simulateur, "1955-03-10", "2010-05-10", coefficient=coefficient,
                   **TRAVAILLE_JUSQU_EN_2017)
    assert (agirc.motif, agirc.majoration) == (motif, pytest.approx(majoration))
    assert agirc.montant == pytest.approx(minoree + majoration)
    ensuite = agirc.montant - agirc.reduction_de_la_revision
    assert ensuite == pytest.approx(entiere + majoration_entiere)


# -- l'assuré mort en activité -------------------------------------------------------------
#
# Avenant n° 19, qui complète les articles 109, 112 et 113 de l'accord de 2017 : « Par exception,
# si le participant était actif au moment de son décès avant le 1er janvier 2019, les règles
# applicables aux droits de réversion des conjoints survivants sont celles prévues par la
# réglementation du régime Arrco, institué par l'accord national interprofessionnel de retraite
# complémentaire du 8 décembre 1961, en vigueur à la date du décès. » ; il vaut « pour toutes les
# pensions de réversion liquidées à compter du 1er décembre 2023 ». Ces règles : l'âge (VIII.4.2 et
# VIII.4.3), 60 % sans minoration, et la majoration pour enfants « au taux de 100% » (X.3.3.4.2).

@pytest.mark.parametrize("conjoint, deces, effet, taux, majoration", [
    # Cinquante-cinq ans en janvier 2024.
    ("1969-01-15", "2016-05-10", "2024-02-01", 0.60, 1000.0),
    # En novembre 2023, la réversion part le 1er décembre ; en octobre, un mois trop tôt.
    ("1968-11-15", "2016-05-10", "2023-12-01", 0.60, 1000.0),
    ("1968-10-15", "2016-05-10", "2023-11-01", 0.52, 520.0),
    # Mort en 1995 : l'Arrco sert à cinquante ans, en juin 2025, ou en 2022, avant que l'avenant
    # n'ouvre rien.
    ("1975-06-15", "1995-06-15", "2025-07-01", 0.60, 1000.0),
    ("1972-06-15", "1995-06-15", "2023-12-01", 0.60, 1000.0)])
def test_l_arrco_regle_la_reversion_agirc_de_l_actif_liquidee_depuis_decembre_2023(
        simulateur, conjoint, deces, effet, taux, majoration):
    agirc = _agirc(simulateur, conjoint, deces, actif=True, ressources=AU_DESSUS_DU_PLAFOND)
    assert (agirc.date_effet, agirc.taux) == (effet, taux)
    assert agirc.majoration == pytest.approx(majoration)
    assert agirc.montant == pytest.approx(taux * 10000.0 + majoration)


def test_le_retraite_mort_avant_2019_garde_les_regles_de_l_agirc(simulateur):
    """« En cas de décès d'un participant avant le 1er janvier 2019, les règles applicables aux
    droits de réversion des conjoints survivants sont celles prévues par les accords alors en
    vigueur » (article 109) : l'exception n'est que pour l'actif."""
    agirc = _agirc(simulateur, "1969-01-15", "2016-05-10", ressources=AU_DESSUS_DU_PLAFOND)
    assert (agirc.date_effet, agirc.taux) == ("2024-02-01", 0.52)
    assert agirc.majoration == pytest.approx(520.0)


@pytest.mark.parametrize("actif, majoration", [(True, 1000.0), (False, 600.0)])
def test_au_taux_plein_l_actif_laisse_en_plus_sa_majoration_entiere(
        simulateur, actif, majoration):
    """Admis à la réversion du régime général, le conjoint a 60 % dans les deux cas ; de même le
    veuf d'une assurée morte avant mars 1994, à soixante-cinq ans à l'Agirc comme à l'Arrco."""
    for conjoint, deces, effet, veuf in (
            ("1969-01-15", "2016-05-10", "2024-02-01", {}),
            ("1960-01-10", "1993-06-15", "2025-02-01", {"sexe": "F", "sexe_conjoint": "H"})):
        agirc = _agirc(simulateur, conjoint, deces, actif=actif, **veuf)
        assert (agirc.date_effet, agirc.taux) == (effet, 0.60)
        assert agirc.majoration == pytest.approx(majoration)


# -- les mêmes règles sur des carrières entières ---------------------------------------------

#: Une cadre née en 1950, mère de trois enfants, partie en 2012 et morte en mai 2016 : 14 606,32
#: points de l'Agirc, que la formule de sa pension affiche, à 0,4352 € en 2016, et 8 % de
#: majoration, sans son coefficient de 0,88 (``tests/test_reversion_agirc_arrco_avant_2019.py``).
MORTE_EN_2016 = {**CADRE_AUX_TROIS_ENFANTS, "naissance": "1950-03-15", "salaire": "2",
                 "interruptions": "1985:2012:sans_activite", "deces": "2016-05"}
SES_DROITS = 14_606.32 * 0.4352


def _reversion(saisies, champs):
    lues = saisies.simuler(champs).dictionnaire()["reversion"]
    return {ligne["regime"]: ligne for ligne in lues["regimes"]}


@pytest.mark.parametrize("conjoint, ressources, effet, taux", [
    # Cinquante-sept ans au décès : sans ressources, le régime général sert sa réversion, et
    # l'Agirc 60 % ; au-dessus de son plafond, 55,2 %.
    ("1959-03-15", {}, "2016-06-01", 0.60),
    ("1959-03-15", {"ressources_conjoint": "60000"}, "2016-06-01", 0.552),
    # Cinquante-cinq ans en mars 2018.
    ("1963-03-15", {}, "2018-04-01", 0.60),
    ("1963-03-15", {"ressources_conjoint": "60000"}, "2018-04-01", 0.52)])
def test_l_echeancier_sert_l_agirc_des_cinquante_cinq_ans(
        saisies, conjoint, ressources, effet, taux):
    agirc = _reversion(saisies, {**MORTE_EN_2016, "conjoint": conjoint, **ressources})["agirc"]
    assert (agirc["date_effet"], agirc["taux"]) == (effet, taux)
    assert agirc["majoration"] == pytest.approx(taux * 0.08 * SES_DROITS, abs=0.01)
    assert agirc["montant"] == pytest.approx(taux * 1.08 * SES_DROITS, abs=0.01)


def test_l_echeancier_donne_a_l_agirc_d_une_active_les_regles_de_l_arrco(saisies):
    """Morte à cinquante-cinq ans en mai 2011, avant sa retraite, la cadre laisse à son conjoint,
    qui a cinquante-cinq ans en janvier 2024, 60 % de ses droits et toute leur majoration — 8 %
    pour trois enfants, à l'Agirc, des points d'avant 2012 —, quelles que soient ses
    ressources."""
    lignes = _reversion(saisies, {
        **CADRE_AUX_TROIS_ENFANTS, "naissance": "1956-03-15", "salaire": "2",
        "deces": "2011-05", "conjoint": "1969-01-15", "ressources_conjoint": "60000"})
    agirc = lignes["agirc"]
    assert (agirc["date_effet"], agirc["taux"]) == ("2024-02-01", 0.60)
    assert lignes["arrco"]["date_effet"] == "2024-02-01"
    assert agirc["majoration"] == pytest.approx(0.08 * agirc["base"], abs=0.01)
    assert agirc["montant"] == pytest.approx(0.68 * agirc["base"], abs=0.01)


# -- ce que la page en dit -----------------------------------------------------------------

def _ligne_de_l_agirc(champs):
    """La ligne de l'Agirc au tableau de la réversion, telle que la page du simulateur l'écrit,
    sans ses balises."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", champs)
    tableau = page[page.index('id="resultats-reversion"'):].split("</table>")[0]
    ligne, = [" ".join(re.sub(r"<[^>]+>", " ", ligne).split())
              for ligne in tableau.split("<tr>")[1:] if "(Agirc)" in ligne]
    return ligne


def test_la_page_dit_le_taux_minore_et_pourquoi():
    ligne = _ligne_de_l_agirc({**MORTE_EN_2016, "conjoint": "1959-03-15",
                               "ressources_conjoint": "60000"})
    assert " 55,2 % " in ligne
    assert ("(réduite tant qu'il n'a pas celle du régime général ou des salariés agricoles : "
            "servie avant ses soixante ans)" in ligne)
    assert "60 % si elle est demandée à soixante ans" in ligne
    assert "calculée sur la réversion" in ligne
    assert "révisable" not in ligne
    assert ligne.endswith("juin 2016")


def test_la_page_dit_quand_le_taux_revient_a_soixante_pour_cent():
    """4,8 points de plus, de 55,2 à 60 %, sur ses droits et sur leur majoration."""
    ligne = _ligne_de_l_agirc({
        **MORTE_EN_2016, "conjoint": "1959-03-15", "ressources_conjoint": "60000",
        "activite_conjoint": "60000", "activite_conjoint_fin": "2021-03-31"})
    assert re.search(r"\d+ € de plus à partir de juillet 2021, avec celle du régime général ou "
                     r"des salariés agricoles", ligne)
    assert "révisable" not in ligne and "demandée à soixante ans" not in ligne


def test_la_page_dit_a_qui_survit_a_un_actif_que_l_avenant_lui_donne_soixante_pour_cent():
    """Cinquante-cinq ans en juin 2023, six mois avant les règles de l'Arrco : 52 %."""
    ligne = _ligne_de_l_agirc({
        **CADRE_AUX_TROIS_ENFANTS, "naissance": "1956-03-15", "salaire": "2",
        "deces": "2016-05", "conjoint": "1968-06-15", "ressources_conjoint": "60000"})
    assert " 52 % " in ligne and ligne.endswith("juillet 2023")
    assert "60 % si elle prend effet depuis décembre 2023" in ligne


def test_la_page_dit_la_majoration_entiere_de_l_actif():
    ligne = _ligne_de_l_agirc({
        **CADRE_AUX_TROIS_ENFANTS, "naissance": "1956-03-15", "salaire": "2",
        "deces": "2016-05", "conjoint": "1969-01-15"})
    assert " 60 % " in ligne
    assert "de majoration pour enfants, reversée en entier)" in ligne
