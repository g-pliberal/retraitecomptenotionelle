"""La réversion de l'Arrco et de l'Agirc pour un décès d'avant 2019 : les droits du défunt dont
elle prend 60 %, ce qu'elle reprend de sa majoration pour enfants, et le capital qui la supprime.

La source est le guide réglementaire Agirc-Arrco, « Mise à jour du: 10 mars 2016 » (dossier du
projet, ``sources/agirc-arrco/``), titre X, « Allocations », et titre VIII, « Conditions
d'ouverture des droits ». Chaque montant attendu en est posé à la main ; la note
``docs/feuille_de_route/153/2026-12-31-la-reversion-agirc-arrco-d-avant-2019.md`` les détaille.
La réversion d'un décès depuis 2019, sous l'accord du 17 novembre 2017, est dans
``tests/test_reversion.py``, sauf les 60 %, qui suivent ici la même règle.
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


@pytest.fixture
def simulateur(request) -> facade.Simulateur:
    return facade.simulateur_du_test(request)


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    return Saisies(facade.Simulateur)


# -- la majoration pour enfants ----------------------------------------------------------
#
# À l'ARRCO, X.4.2.2.2, b (trois enfants élevés, points d'après 1998) : « En cas de
# réversion, la majoration est calculée sur les droits de base de l'ancien salarié décédé, et
# non sur les droits de réversion, sans tenir compte du coefficient d'anticipation dont les
# droits directs ont pu être affectés. » ; c : « La majoration ne doit pas être affectée du
# taux de réversion de 60 % » ; en cas de partage, elle se calcule « sur le montant
# proratisé ». X.4.2.3.2, b et c, disent de même des anciens règlements (points d'avant 1999),
# et X.3.3.4.2 d'une retraite prise depuis 2012 : « réversibles au taux de 100% ».
# X.4.2.2.3 : elle « s'applique à tous les dossiers de droits directs ou de droits de
# réversion - d'actifs ou d'allocataires -, prenant effet à partir du 1er janvier 1999. »
#
# À l'AGIRC, X.4.1.2 : « Cette majoration est réversible. » ; « Elle s'applique aux droits de
# réversion calculés selon la situation de l'ayant droit (taux, partage). » Ces droits sont
# « déterminés sans qu'il soit tenu compte des coefficients d'anticipation » (VIII.4.4, 4, et
# VIII.4.5.3). X.3.2.3.2, d'une retraite prise depuis 2012 : « Elles sont calculées sur les
# droits de réversion, sans tenir compte de l'éventuel coefficient d'anticipation dont les
# droits directs ont pu être affectés. Les majorations applicables à l'ouvrant droit sont
# réversibles au taux de la réversion. En cas de pluralité d'ayants droit, la majoration est
# affectée du coefficient de partage. »

def _majorees(simulateur, carriere, annee, regimes=("agirc", "arrco"), sans=(1000.0, 1000.0)):
    """Régime par régime, la ligne de la réversion d'une retraite de 10 000 € dont la majoration
    vaut 880 € avec le coefficient d'anticipation du défunt et, sans lui, ``sans`` : sous le
    plafond de la majoration, puis avant lui."""
    rendue = reversion(simulateur.scenario_actuel, [(r, 10000.0, HAUTE) for r in regimes],
                       carriere, annee, majorations=dict.fromkeys(regimes, 880.0),
                       majorations_sans_anticipation={r: list(sans) for r in regimes})
    return {ligne.regime: ligne for ligne in rendue.regimes}


def test_avant_2019_la_majoration_va_entiere_a_l_arrco_au_taux_de_la_reversion_a_l_agirc(
        simulateur):
    """Mort en 2015, l'assuré laisse, en plus des 60 % de sa retraite, toute sa majoration de
    l'Arrco et 60 % de celle de l'Agirc, l'une et l'autre sans son coefficient."""
    carriere = _carriere(simulateur, 1945, 62.0, "1947-03-10", "2015-06-15")
    lignes = _majorees(simulateur, carriere, 2015)
    assert {r: l.version for r, l in lignes.items()} == {
        "agirc": "arrco_1996", "arrco": "arrco_1996"}
    assert lignes["arrco"].majoration == pytest.approx(1000.0)
    assert lignes["agirc"].majoration == pytest.approx(600.0)
    assert lignes["arrco"].montant == pytest.approx(6000.0 + 1000.0)
    assert lignes["agirc"].montant == pytest.approx(6000.0 + 600.0)


@pytest.mark.parametrize("regime, attendue", [
    ("arrco_tranche_2", 1000.0), ("arrco_tranche_2_entreprises_nouvelles", 1000.0),
    ("carcom", 1000.0), ("agirc_entreprises_nouvelles", 600.0)])
def test_chaque_regime_de_la_complementaire_suit_l_arrco_ou_l_agirc(
        simulateur, regime, attendue):
    """Les points des entreprises nouvelles et de la tranche 2 sont de l'Arrco ou de l'Agirc
    comme les autres."""
    carriere = _carriere(simulateur, 1945, 62.0, "1947-03-10", "2015-06-15")
    ligne = _majorees(simulateur, carriere, 2015, (regime,))[regime]
    assert ligne.majoration == pytest.approx(attendue)


def test_les_conjoints_se_partagent_la_majoration_comme_la_reversion(simulateur):
    """X.4.2.2.2, c, à l'Arrco, et X.3.2.3.2 à l'Agirc : la majoration suit la part de chacun,
    ici 152 mois de mariage sur 272."""
    carriere = _carriere(simulateur, 1945, 62.0, "1947-03-10", "2013-02-10", mariage="2000-06",
                         ex_conjoints=({"naissance": "1948", "mariage": "1975-06",
                                        "divorce": "1985-06", "remariage": None},))
    lignes = _majorees(simulateur, carriere, 2013)
    part = 152 / (152 + 120)
    assert lignes["arrco"].part == pytest.approx(part)
    assert lignes["arrco"].majoration == pytest.approx(1000.0 * part)
    assert lignes["agirc"].majoration == pytest.approx(600.0 * part)


@pytest.mark.parametrize("deces, conjoint, effet, arrco", [
    # L'assuré mort en novembre 1998, la réversion part le 1er décembre : aucun texte lu ne dit
    # ce que l'Arrco reversait alors ; mort en décembre, elle part le 1er janvier 1999.
    ("1998-11-15", "1935-03-10", "1998-12-01", 0.0),
    ("1998-12-15", "1935-03-10", "1999-01-01", 1000.0),
    # Mort en 1995, sa veuve attend cinquante ans : c'est la date d'effet qui décide, non le
    # décès.
    ("1995-06-15", "1948-11-20", "1998-12-01", 0.0),
    ("1995-06-15", "1948-12-20", "1999-01-01", 1000.0),
])
def test_l_arrco_reverse_la_majoration_des_reversions_prenant_effet_depuis_1999(
        simulateur, deces, conjoint, effet, arrco):
    """X.4.2.2.3 : « tous les dossiers de droits directs ou de droits de réversion - d'actifs ou
    d'allocataires -, prenant effet à partir du 1er janvier 1999 »."""
    carriere = _carriere(simulateur, 1930, 62.0, conjoint, deces)
    ligne = _majorees(simulateur, carriere, int(deces[:4]), ("arrco",))["arrco"]
    assert (ligne.date_effet, ligne.majoration) == (effet, pytest.approx(arrco))


@pytest.mark.parametrize("deces, version", [
    ("1985-06-15", "avant_1990"), ("1992-06-15", "veufs_1990"),
    ("1995-06-15", "agirc_1994"), ("1998-06-15", "arrco_1996")])
def test_l_agirc_reverse_la_majoration_quelle_que_soit_la_date(simulateur, deces, version):
    """X.4.1.2 ne la date pas : « Dès lors, les ayants droit bénéficient de la majoration pour
    enfants déterminée d'après la situation personnelle du participant. »"""
    carriere = _carriere(simulateur, 1920, 62.0, "1922-03-10", deces)
    ligne = _majorees(simulateur, carriere, int(deces[:4]), ("agirc",))["agirc"]
    assert (ligne.version, ligne.majoration) == (version, pytest.approx(600.0))


# LE PLAFOND, X.3.4.1 : « Le montant total des majorations à servir pour enfants nés ou élevés,
# déterminées comme indiqué aux points X-3.2 et X-3.3, est plafonné à 1 000 € par an au titre de
# l'AGIRC et à 1 000 € par an au titre de l'ARRCO (valeurs au 1er janvier 2012), distinctement
# pour les droits directs et les droits de réversion servis à un même allocataire. » C'est donc
# la majoration du conjoint, calculée à son taux et pour sa part, qui se compare au plafond, et
# non celle du défunt, déjà ramenée au plafond, qui se réduit de quarante pour cent.

@pytest.mark.parametrize("avant_plafond, agirc", [(1500.0, 900.0), (3000.0, 1000.0)])
def test_le_plafond_borne_la_majoration_reversee_et_non_celle_du_defunt(
        simulateur, avant_plafond, agirc):
    """60 % de 1 500 € font 900 €, sous le plafond de 1 000 € ; 60 % de 3 000 €, 1 800 €, que le
    plafond ramène à 1 000 €."""
    carriere = _carriere(simulateur, 1952, 62.0, "1950-03-10", "2016-06-15")
    lignes = _majorees(simulateur, carriere, 2016, sans=(1000.0, avant_plafond))
    assert lignes["agirc"].majoration == pytest.approx(agirc)
    assert lignes["arrco"].majoration == pytest.approx(1000.0)


@pytest.mark.parametrize("deces, regime", [("2016-02-10", "arrco"), ("2020-02-10", "agirc_arrco")])
def test_le_plafond_se_compare_a_la_part_de_chaque_conjoint(simulateur, deces, regime):
    """Avant 2019 comme depuis (circulaire 2020-02-DRJ, fiche 4, II.2.2 : « Ce montant
    s'applique distinctement pour les droits directs et les droits de réversion servis à un même
    allocataire. ») : la part de chaque conjoint se compare au plafond entier."""
    carriere = _carriere(simulateur, 1952, 62.0, "1950-03-10", deces, mariage="2000-02",
                         ex_conjoints=({"naissance": "1952", "mariage": "1980-02",
                                        "divorce": "1990-02", "remariage": None},))
    ligne = _majorees(simulateur, carriere, int(deces[:4]), (regime,),
                      sans=(1000.0, 1200.0))[regime]
    assert 0.6 < ligne.part < 0.7
    assert ligne.majoration == pytest.approx(1200.0 * ligne.part)


# LES MÊMES RÈGLES SUR DES CARRIÈRES ENTIÈRES, que l'échéancier mène jusqu'au décès. Les points
# sont ceux que la formule de la pension affiche, et que redonnent hors du moteur, au centième,
# le salaire de chaque année, le plafond, le taux moyen des entreprises et le salaire de
# référence (calcul posé le 1er janvier 2027) ; la valeur du point, celle de l'année du
# décès : en 2015 et 2016, 0,4352 € à l'Agirc et 1,2513 € à l'Arrco ; en 2005, 0,3940 € à
# l'Agirc (data/reference/regimes/valeurs_service_datees.csv).

#: Chaque cas : ce qu'il change à ``CADRE_AUX_TROIS_ENFANTS`` ; la majoration que l'Agirc
#: reverse, puis celle de l'Arrco, ``None`` quand elle ne se pose pas à la main.
MAJORATION_REVERSEE_AVANT_2019 = {
    # Née en 1950, partie en 2012 avec un coefficient de 0,88, sans plafond : 8 % des 14 606,32
    # points de l'Agirc, 10 % des 2 137,43 de l'Arrco, tous d'avant 1999.
    "retraite prise depuis 2012, sans plafond": (
        {"naissance": "1950-03-15", "conjoint": "1950", "salaire": "2",
         "interruptions": "1985:2012:sans_activite", "deces": "2016-05"},
        0.60 * 0.08 * 14_606.32 * 0.4352, 0.10 * 2_137.43 * 1.2513),
    # Née en 1952, partie en 2014 avec 0,8425 : 8 % de 38 970,26 points font 1 356,79 €, que le
    # plafond de l'Agirc, 1 000 € × 0,4352 / 0,4233 = 1 028,11 €, borne pour elle ; 60 % en
    # font 814,07 €, qu'il ne borne pas pour son conjoint.
    "au plafond pour la défunte, non pour son conjoint": (
        {"naissance": "1952-03-15", "conjoint": "1952", "salaire": "6",
         "interruptions": "1985:2014:sans_activite", "deces": "2016-05"},
        0.60 * 0.08 * 38_970.26 * 0.4352, 0.10 * 1_883.96 * 1.2513),
    # 8 % de 99 630,63 points font 3 468,74 €, dont 60 % passent encore le plafond.
    "au plafond pour les deux": (
        {"naissance": "1952-03-15", "conjoint": "1952", "salaire": "6",
         "interruptions": "2000:2014:sans_activite", "deces": "2016-05"},
        1_000.0 * 0.4352 / 0.4233, None),
    # Née en 1947, partie en 2009 avec 0,88 : à l'Agirc, 10 % pour trois enfants, servis à 80 %
    # (article 6 bis de l'annexe I ; X.4.1), avec le coefficient pour elle, sans lui pour son
    # conjoint.
    "retraite prise avant 2012": (
        {"naissance": "1947-03-15", "conjoint": "1947", "salaire": "2",
         "interruptions": "1985:2009:sans_activite", "deces": "2015-05"},
        0.60 * 0.08 * 16_613.40 * 0.4352, 0.10 * 2_522.64 * 1.2513),
    # Parti en 1990 : « Le pourcentage de service ne s'applique donc pas aux réversions
    # d'allocataires dont les droits directs ont été liquidés avant le 1er mars 1994 »
    # (X.4.1.2) ; 10 % entiers.
    "retraite prise avant mars 1994": (
        {"sexe": "H", "naissance": "1930-03-15", "conjoint": "1932", "salaire": "2",
         "liquidation": "60", "naissances": "1956-04, 1958-06, 1960-06", "deces": "2005-05"},
        0.60 * 0.10 * 30_999.72 * 0.3940, None),
    # Morte avant sa retraite, à soixante ans : ses points, sans coefficient.
    "morte avant sa retraite": (
        {"naissance": "1955-03-15", "conjoint": "1953", "salaire": "1",
         "interruptions": "1999:2017:sans_activite", "deces": "2015-05"},
        0.60 * 0.08 * 1_450.58 * 0.4352, 0.10 * 3_388.37 * 1.2513),
}


@pytest.mark.parametrize("cle", MAJORATION_REVERSEE_AVANT_2019)
def test_l_echeancier_reverse_la_majoration_d_un_deces_d_avant_2019(saisies, cle):
    """La réversion porte la majoration que le guide lui donne, et la même carrière sans enfant
    dit que c'est tout ce qu'ils y changent."""
    champs, agirc, arrco = MAJORATION_REVERSEE_AVANT_2019[cle]

    def lignes(**enfants):
        lues = saisies.simuler({**CADRE_AUX_TROIS_ENFANTS, **champs, **enfants}).dictionnaire()
        return {ligne["regime"]: ligne for ligne in lues["reversion"]["regimes"]}

    avec, sans = lignes(), lignes(enfants="0", naissances="")
    assert avec["agirc"]["majoration"] == pytest.approx(agirc, abs=0.01)
    if arrco is not None:
        assert avec["arrco"]["majoration"] == pytest.approx(arrco, abs=0.01)
    for regime in ("agirc", "arrco"):
        assert sans[regime]["majoration"] == 0.0
        assert avec[regime]["montant"] == pytest.approx(
            sans[regime]["montant"] + avec[regime]["majoration"], abs=0.02)


# -- les 60 % ----------------------------------------------------------------------------
#
# VIII.4.2, 3, à l'ARRCO, pour un décès depuis juillet 1996 : « Le taux de réversion applicable
# est de 60 % des droits de l'ancien(ne) salarié(e) déterminés sans qu'il soit tenu compte des
# coefficients d'anticipation ou d'ajournement dont ces droits ont pu être éventuellement
# affectés. Toutefois, dans l'hypothèse où l'ancien salarié était déjà allocataire, le nombre de
# points attribués à l'ayant droit ne doit pas être supérieur à celui qui avait été reconnu à
# l'ancien salarié au moment de la liquidation de ses droits après application éventuelle des
# coefficients d'anticipation. » De même à l'AGIRC, VIII.4.4, 4, et VIII.4.5.3 pour un décès
# d'avant mars 1994 ; et depuis 2019, circulaire 2020-02-DRJ, fiche 6, I.1.2.1 : « l'allocation
# est déterminée sans qu'il soit tenu compte ni des coefficients d'abattement définitifs [...].
# Toutefois, le nombre de points attribués au conjoint survivant ne peut pas dépasser celui
# inscrit au compte du participant décédé compte tenu éventuellement du coefficient
# d'anticipation ». À l'Arrco d'avant juillet 1996, VIII.4.3, 3, donne le même taux sans dire
# la limite ; les éditions GERESO (« Les retraites », fiche B110, septembre 2013) la disent :
# « Toutefois, le nombre de points attribués à la veuve ne peut dépasser le nombre de points
# effectivement retenus pour le calcul de l'allocation servie au mari. »

#: Un décès par version de la fiche, et le régime qui le règle.
DECES_ET_REGIMES = [
    ("1985-06-15", "arrco"), ("1985-06-15", "agirc"), ("1992-06-15", "agirc"),
    ("1995-06-15", "arrco"), ("1998-06-15", "arrco"), ("2015-06-15", "arrco"),
    ("2015-06-15", "agirc"), ("2020-06-15", "agirc_arrco"), ("2020-06-15", "agirc")]


def _minoree(simulateur, deces, regime, coefficient, **mariage):
    """La réversion d'une retraite de 10 000 € sans le coefficient d'anticipation, que
    ``coefficient`` réduit, et dont la majoration vaut 1 000 € sans lui."""
    naissance = int(deces[:4]) - 70
    carriere = _carriere(simulateur, naissance, 62.0, f"{naissance + 1}-03-10", deces, **mariage)
    ligne, = reversion(
        simulateur.scenario_actuel, [(regime, 10000.0 * coefficient, HAUTE)], carriere,
        int(deces[:4]), majorations={regime: 1000.0 * coefficient},
        majorations_sans_anticipation={regime: [1000.0, 1000.0]},
        abattements={regime: {"coefficient": coefficient, "effet": None}}).regimes
    return ligne


@pytest.mark.parametrize("deces, regime", DECES_ET_REGIMES)
def test_les_soixante_pour_cent_se_prennent_sans_le_coefficient_du_defunt(
        simulateur, deces, regime):
    """Parti à soixante-deux ans avec un coefficient de 0,88, l'assuré touchait 8 800 € pour
    10 000 € de points : son conjoint en reçoit 6 000, non 5 280."""
    ligne = _minoree(simulateur, deces, regime, 0.88)
    assert (ligne.base, ligne.taux) == (pytest.approx(8800.0), 0.60)
    assert ligne.montant - ligne.majoration == pytest.approx(6000.0)


@pytest.mark.parametrize("deces, regime", DECES_ET_REGIMES)
def test_la_reversion_ne_depasse_pas_la_retraite_du_defunt(simulateur, deces, regime):
    """Parti à cinquante-six ans avec un coefficient de 0,50, l'assuré ne touchait que 5 000 € :
    son conjoint en reçoit 5 000, non 6 000."""
    ligne = _minoree(simulateur, deces, regime, 0.50)
    assert ligne.montant - ligne.majoration == pytest.approx(5000.0)


def test_la_majoration_de_l_agirc_suit_la_reversion_ramenee_a_la_retraite(simulateur):
    """X.4.1.2 : la majoration « doit être calculée en dernier lieu » et « s'applique aux droits
    de réversion » : ramenés à la moitié des droits, ils n'en portent que la moitié. Celle de
    l'Arrco, prise sur les droits du défunt, reste entière."""
    assert _minoree(simulateur, "2015-06-15", "agirc", 0.88).majoration == pytest.approx(600.0)
    assert _minoree(simulateur, "2015-06-15", "agirc", 0.50).majoration == pytest.approx(500.0)
    assert _minoree(simulateur, "2015-06-15", "arrco", 0.88).majoration == pytest.approx(1000.0)
    assert _minoree(simulateur, "2015-06-15", "arrco", 0.50).majoration == pytest.approx(1000.0)


@pytest.mark.parametrize("coefficient, entiere", [(0.88, 6000.0), (0.50, 5000.0)])
def test_les_conjoints_se_partagent_la_reversion_ramenee_a_la_retraite(
        simulateur, coefficient, entiere):
    """VIII.4.7.1.4 : « les droits de réversion, calculés sur la base de l'ensemble des droits du
    participant décédé, sont partagés au prorata de la durée respective des mariages » : le
    partage vient après."""
    ligne = _minoree(simulateur, "2015-06-15", "arrco", coefficient, mariage="2000-06",
                     ex_conjoints=({"naissance": "1948", "mariage": "1975-06",
                                    "divorce": "1985-06", "remariage": None},))
    assert ligne.part == pytest.approx(180 / (180 + 120))
    assert ligne.montant - ligne.majoration == pytest.approx(entiere * ligne.part)


#: Ce que vaut en 2020 un point de l'Agirc : 0,4378 € au 1er novembre 2018, suivi au point de
#: l'Agirc-Arrco, 1,2588 € au 1er janvier 2019, 1,2714 € du 1er novembre 2019 à la fin de 2020.
POINT_AGIRC_EN_2020 = 0.4378 * 1.2714 / 1.2588


@pytest.mark.parametrize("champs, agirc, arrco", [
    # Née en 1950, partie en 2012 avec 0,88.
    ({"naissance": "1950-03-15", "conjoint": "1950", "salaire": "2",
      "interruptions": "1985:2012:sans_activite", "deces": "2016-05"},
     14_606.32 * 0.4352, 2_137.43 * 1.2513),
    ({"naissance": "1950-03-15", "conjoint": "1950", "salaire": "2",
      "interruptions": "1985:2012:sans_activite", "deces": "2020-05"},
     14_606.32 * POINT_AGIRC_EN_2020, 2_137.43 * 1.2714),
    # Morte avant sa retraite : ses points n'ont jamais eu de coefficient.
    ({"naissance": "1955-03-15", "conjoint": "1953", "salaire": "1",
      "interruptions": "1999:2017:sans_activite", "deces": "2015-05"},
     1_450.58 * 0.4352, 3_388.37 * 1.2513),
], ids=["morte en 2016", "morte en 2020", "morte avant sa retraite"])
def test_l_echeancier_reverse_soixante_pour_cent_des_points(saisies, champs, agirc, arrco):
    """Les points que la formule de la pension affiche, à la valeur du point de l'année du
    décès : 60 % en vont au conjoint, sans le coefficient."""
    lues = saisies.simuler({**CADRE_AUX_TROIS_ENFANTS, **champs}).dictionnaire()
    lignes = {ligne["regime"]: ligne for ligne in lues["reversion"]["regimes"]}
    for regime, droits in (("agirc", agirc), ("arrco", arrco)):
        assert lignes[regime]["montant"] - lignes[regime]["majoration"] == pytest.approx(
            0.60 * droits, abs=0.01)


# -- le capital --------------------------------------------------------------------------

@pytest.mark.parametrize("deces, regime", [
    (deces, regime) for deces, regime in DECES_ET_REGIMES if deces < "2019"])
def test_un_capital_verse_au_defunt_ne_laisse_rien_a_reverser(simulateur, deces, regime):
    """VIII.4.2, 4, b, à l'Arrco : « Le versement d'un capital unique au titulaire de droits
    directs supprime tout droit potentiel de réversion au bénéfice d'un ayant droit » ; de même
    à l'Agirc, VIII.4.4, 5, b, et, par renvoi, pour les décès plus anciens (VIII.4.3, 4, et
    VIII.4.5.4). La ligne du régime ne s'écrit pas."""
    naissance = int(deces[:4]) - 70
    carriere = _carriere(simulateur, naissance, 62.0, f"{naissance + 1}-03-10", deces)
    rendue = reversion(simulateur.scenario_actuel, [(regime, 30.0, HAUTE)], carriere,
                       int(deces[:4]), en_capital=frozenset({regime}))
    assert list(rendue.regimes) == []


# -- ce que la page en dit ---------------------------------------------------------------

def _lignes_de_la_page(champs):
    """Les lignes du tableau de la réversion, telles que la page du simulateur les écrit, sans
    leurs balises."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", champs)
    tableau = page[page.index('id="resultats-reversion"'):].split("</table>")[0]
    return [" ".join(re.sub(r"<[^>]+>", " ", ligne).split())
            for ligne in tableau.split("<tr>")[1:]]


@pytest.mark.parametrize("deces, agirc", [
    ("2016-05", "calculée sur la réversion"), ("2020-05", "reversée en entier")])
def test_la_page_dit_comment_la_majoration_est_reversee(deces, agirc):
    """« calculées sur les droits de réversion » à l'Agirc d'avant 2019 (X.3.2.3.2), que son
    plafond les borne ou non ; « réversibles au taux de 100% » à l'Arrco (X.3.3.4.2) et, depuis
    2019, dans le régime unifié."""
    lignes = _lignes_de_la_page({
        **CADRE_AUX_TROIS_ENFANTS, "naissance": "1950-03-15", "conjoint": "1950",
        "salaire": "2", "interruptions": "1985:2012:sans_activite", "deces": deces})
    des_cadres, = [ligne for ligne in lignes if "(Agirc)" in ligne]
    des_salaries, = [ligne for ligne in lignes if "(Arrco)" in ligne]
    assert f"de majoration pour enfants, {agirc})" in des_cadres
    assert "de majoration pour enfants, reversée en entier)" in des_salaries
    for ligne in (des_cadres, des_salaries):
        assert "que la décote en retirait, que la réversion reprend)" in ligne


TROIS_ENFANTS = {"enfants": "3", "naissances": "1980-04, 1982-06, 1985-02"}


@pytest.mark.parametrize("liquidation, enfants, dit", [
    # Huit ans avant ses soixante-sept ans, 0,57 : 60 % des points passent sa pension.
    ("59", {}, "de ce que la décote en retirait, la réversion ne pouvant dépasser votre pension)"),
    # « sans tenir compte des différentes majorations » (VIII.4.2, 3) : elles s'y ajoutent.
    ("59", TROIS_ENFANTS, "de ce que la décote en retirait, la réversion ne pouvant dépasser votre "
                          "pension, hors majoration pour enfants)"),
    # Sept ans avant, 0,64 : ils ne la passent pas.
    ("60", {}, "que la décote en retirait, que la réversion reprend)")])
def test_la_page_dit_quand_la_pension_du_defunt_borne_la_reversion(liquidation, enfants, dit):
    """La part de la minoration que la réversion reprend s'arrête à la pension du défunt : la
    page dit alors que c'en est une part, et pourquoi."""
    lignes = _lignes_de_la_page({
        "sexe": "F", "naissance": "1955", "conjoint": "1958-06", "salaire": "1", "debut": "21",
        "statut": "salarie_prive_non_cadre", "liquidation": liquidation, "deces": "2016-03",
        **enfants})
    ligne, = [ligne for ligne in lignes if "(Arrco)" in ligne]
    assert dit in ligne
