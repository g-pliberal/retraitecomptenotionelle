"""L'État, la CNRACL et le FSPOEIE : trois régimes, une pension.

Les trois régimes du code des pensions sont INTERPÉNÉTRÉS. Chacun compte, pour
la constitution du droit comme pour la liquidation, les services accomplis dans
les deux autres : L. 5 et L. 11 du code des pensions pour l'État, articles 8
et 13 du décret n° 2003-1306 pour la CNRACL, articles 4 et 10 du décret
n° 2004-1056 pour les ouvriers de l'État. Le régime de la dernière affiliation
sert donc une PENSION UNIQUE, qui « rémunère l'ensemble de sa carrière »
(juris-cnracl, « Règles de coordination avec les autres régimes »), sur le
traitement des six derniers mois de la carrière publique entière.

Le modèle liquidait chaque régime sur ses seules années : le fonctionnaire de
l'État devenu territorial touchait deux pensions, dont une de l'État calculée
sur son traitement de départ. La passe du 24 septembre 2026 a lu ces articles
dans leurs versions, jusqu'à celles de 1964 et de 1965, et l'article 64 du
décret n° 2003-1306, qui annule le rétablissement au régime général de qui
revient dans un régime interpénétré. Ce fichier tient ce qu'elle a corrigé.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, metiers: list[tuple[str, float]],
              naissance: int = 1962, liquidation: float = 64,
              enfants: int = 0, sexe: str = "H") -> Carriere:
    """La carrière d'un assuré né le 15 janvier : le jour se déclare, puisque
    la date du départ, et le traitement qu'elle liquide, se comptent depuis
    lui ; celui que la présomption pose a son test (``test_chronologie.py`` ;
    feuille de route, action 135, levier 2)."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, jour_naissance=15,
        metiers=[Metier(affiliation=statut, age_debut=debut) for statut, debut in metiers],
        age_liquidation=liquidation, macro=simulateur.macro, nombre_enfants=enfants,
    )


def _pensions(simulateur: Simulateur, carriere: Carriere) -> dict:
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {p.regime: p for p in resultat.pensions_par_regime if p.montant}


# -- la pension unique --------------------------------------------------------

def test_l_etat_puis_la_cnracl_une_pension_unique(simulateur):
    """Dix-huit ans à l'État, vingt-quatre dans la territoriale : la CNRACL
    liquide les cent soixante-huit trimestres sur son dernier traitement. Le
    modèle servait deux pensions, dont une de l'État sur le traitement de
    2001 : 28 123 € au lieu de 32 731."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("fonctionnaire_etat", 22), ("fonctionnaire_territorial_hospitalier", 40)]))
    assert "fonction_publique_etat" not in pensions
    unique = pensions["cnracl"]
    assert unique.detail.startswith("SR 46,567.79 € × taux 74.063% × 168/169")
    assert unique.detail.endswith(
        "2 caisses liquidées ensemble (fonction_publique_etat puis cnracl)")
    assert unique.montant == pytest.approx(46_567.79 * 0.740625 * 168 / 169, abs=0.01)


def test_c_est_le_dernier_regime_qui_liquide(simulateur):
    """Dans l'autre sens, c'est l'État : la pension se liquide sous les règles
    et sur le traitement du régime de la dernière affiliation."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("fonctionnaire_territorial_hospitalier", 22), ("fonctionnaire_etat", 40)]))
    assert set(pensions) == {"fonction_publique_etat"}
    assert pensions["fonction_publique_etat"].detail.endswith(
        "2 caisses liquidées ensemble (cnracl puis fonction_publique_etat)")


def test_l_ouvrier_d_etat_devenu_fonctionnaire(simulateur):
    """Les services d'ouvrier de l'État entrent dans la pension civile (L. 5,
    3°) : une pension, liquidée par l'État sur cent soixante-huit trimestres."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("ouvrier_etat", 22), ("fonctionnaire_etat", 45)]))
    assert set(pensions) == {"fonction_publique_etat"}
    assert "× 168/169" in pensions["fonction_publique_etat"].detail


def test_meme_separes_par_le_prive(simulateur):
    """Huit ans à l'État, quinze au privé, dix-neuf à l'hôpital. Partie en
    1992 avec moins de quinze ans, l'agente aurait été rétablie au régime
    général ; revenue dans un régime interpénétré, elle « bénéficie, pour la
    retraite, de la totalité des services accomplis », et le rétablissement
    est annulé (article 64, II, du décret n° 2003-1306). Le régime général
    garde, lui, ses quinze ans de privé."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("fonctionnaire_etat", 22), ("salarie_prive_non_cadre", 30),
        ("fonctionnaire_territorial_hospitalier", 45)]))
    assert "fonction_publique_etat" not in pensions
    assert "× 108/169" in pensions["cnracl"].detail
    assert "× 60/169" in pensions["regime_general"].detail


@pytest.mark.parametrize("civil, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl"), ("ouvrier_etat", "fspoeie")])
def test_le_militaire_pensionne_garde_sa_pension_a_cote_de_la_civile(simulateur, civil, regime):
    """Vingt ans sous l'uniforme, puis un emploi public civil : le militaire garde sa pension, et
    ne la troque contre une pension unique que par une renonciation expresse (L. 77). « Les
    militaires retraités qui n'exercent pas la faculté de renonciation [...] acquièrent des droits
    à pension civile au titre de leur nouvel emploi », et la civile ne liquide pas les services que
    la militaire rémunère (L. 11, 1°).

    Né en janvier 1962, engagé à dix-huit ans, sorti à trente-huit en janvier 2000 : quatre-vingts
    trimestres et seize de bonification du cinquième, sur les 150 de 2000. Civil depuis, parti à
    soixante-quatre ans : cent quatre trimestres sur 169 ; l'armée compte dans sa durée d'assurance,
    et ses six trimestres depuis soixante-deux ans et demi le majorent de 7,5 %. À l'État, le
    modèle servait une seule pension, sur tous les services, au plafond de 80 %."""
    pensions = _pensions(simulateur, _carriere(simulateur, [("militaire", 18), (civil, 38)]))
    assert set(pensions) - {"rafp"} == {"pension_militaire", regime}
    assert pensions["pension_militaire"].date_effet == "2000-01-01"
    assert "taux 75.000% × 96/150" in pensions["pension_militaire"].detail
    assert "taux 80.625% × 104/169" in pensions[regime].detail


@pytest.mark.parametrize("metiers, sortie", [
    ([("militaire", 18)], 40), ([("militaire", 23)], 40), ([("militaire_officier", 22)], 40),
    ([("militaire", 18), ("militaire_officier", 24)], 40),
    ([("ouvrier_etat", 22), ("militaire", 23)], 40),
    pytest.param([("militaire", 35)], 60, id="à cinquante-huit ans, sa limite d'âge l'a radié")])
def test_l_emploi_public_qui_suit_ne_change_rien_a_la_pension_militaire(
        simulateur, metiers, sortie):
    """La pension militaire est liquidée à la sortie de l'armée, avant l'emploi qui la suit : celle
    du militaire devenu fonctionnaire est, au centime, celle du même devenu salarié."""
    lues = {}
    for ensuite in ("salarie_prive_non_cadre", "fonctionnaire_etat", "ouvrier_etat",
                    "fonctionnaire_territorial_hospitalier"):
        pensions = _pensions(simulateur, _carriere(
            simulateur, [*metiers, (ensuite, sortie)], 1968))
        militaire = pensions.get("pension_militaire") or pensions["fonction_publique_etat"]
        lues[ensuite] = (militaire.date_effet, militaire.montant,
                         re.match(r"SR .* × taux \S+ × \d+/\d+", militaire.detail)[0])
    assert len(set(lues.values())) == 1, lues


def test_la_mere_de_trois_enfants_que_l_armee_pensionne_attend_l_age_des_militaires(simulateur):
    """Le départ immédiat du parent de trois enfants est celui du fonctionnaire civil (L. 24, I,
    3°). Un an dans une commune puis dix-huit ans d'officier font une pension militaire, différée
    à cinquante ans (L. 25, 2°) : née le 15 janvier 1955, elle la touche en février 2005, et non à
    sa sortie de janvier 1994."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("fonctionnaire_territorial_hospitalier", 20), ("militaire_officier", 21),
        ("salarie_prive_non_cadre", 39)], 1955, 62, enfants=3, sexe="F"))
    assert pensions["fonction_publique_etat"].date_effet == "2005-02-01"


@pytest.mark.parametrize("civil, regime", [
    ("fonctionnaire_territorial_hospitalier", "cnracl"), ("ouvrier_etat", "fspoeie")])
def test_le_militaire_sans_pension_a_ses_services_dans_la_pension_civile(simulateur, civil, regime):
    """Dix ans sous l'uniforme n'ouvrent pas de pension à qui s'est engagé avant 2014 (L. 6, 1° :
    quinze ans). « Les services militaires » comptent alors dans celle de l'emploi civil qui les
    suit (L. 5, 2° ; décret n° 2003-1306, article 8 ; n° 2004-1056, article 4), et le
    rétablissement au régime général est annulé. Né en janvier 1960, engagé à vingt-trois ans,
    civil à trente-trois et parti à soixante-deux : trente-neuf ans font 156 trimestres sur 167, et
    les onze qui manquent ôtent 13,75 % à 75 %. Le modèle servait trois pensions : régime
    général, Ircantec, et la civile sur 116 trimestres."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 23), (civil, 33)], 1960, 62))
    assert set(pensions) <= {regime, "rafp"}
    assert "taux 64.688% × 156/167" in pensions[regime].detail


def test_l_engage_depuis_2014_que_l_armee_ne_paie_pas_encore_a_une_seule_pension(simulateur):
    """Engagé en 2015, sorti au bout de huit ans : ses deux ans de services lui ouvrent une pension
    militaire, mais à l'âge légal seulement (L. 25, 5°). Elle n'a rien « rémunéré » (L. 11, 1°)
    quand l'agent communal part à soixante-cinq ans : la CNRACL compte ses services militaires
    avec les siens. Cent quatre-vingts trimestres, bornés aux 172 requis."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 20), ("fonctionnaire_territorial_hospitalier", 28)], 1995, 65))
    assert set(pensions) <= {"cnracl", "rafp"}
    assert "× 172/172" in pensions["cnracl"].detail


def test_un_emploi_civil_court_apres_l_armee_a_sa_pension(simulateur):
    """Six mois à l'État après vingt ans d'armée : les services militaires comptent « dans la
    constitution du droit » (L. 5, 2°), et l'exception de L. 11, 1° ne vaut que pour la
    liquidation. L'emploi a donc sa pension, sur deux trimestres. Le modèle l'envoyait au régime
    général et à l'Ircantec."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 18), ("fonctionnaire_etat", 38), ("salarie_prive_non_cadre", 38.5)]))
    assert "ircantec" not in pensions
    assert "× 2/169" in pensions["fonction_publique_etat"].detail


@pytest.mark.parametrize("civil", ["fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"])
def test_l_armee_pensionne_les_services_civils_d_avant_elle(simulateur, civil):
    """Trois ans fonctionnaire, dix-sept sous l'uniforme, puis salarié : la pension militaire
    liquide « les services énumérés aux articles L. 5 et L. 8 » (L. 11, 2°), donc les civils avec
    les militaires, et se sert dès la sortie de l'armée (L. 24, II). Né en janvier 1962 : vingt ans
    font quatre-vingts trimestres ; le cinquième des dix-sept ans, treize et demi, compte pour
    quatorze ; 94 sur 150. Le modèle la servait au départ déclaré, et envoyait les années
    communales au régime général et à l'Ircantec."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        (civil, 20), ("militaire", 23), ("salarie_prive_non_cadre", 40)]))
    assert not {"cnracl", "ircantec", "pension_militaire"} & set(pensions)
    unique = pensions["fonction_publique_etat"]
    assert unique.date_effet == "2002-01-01"
    assert "taux 75.000% × 94/150" in unique.detail
    assert "× 96/169" in pensions["regime_general"].detail


@pytest.mark.parametrize("civil, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl")])
def test_l_enfant_que_la_pension_militaire_compte_n_est_pas_compte_deux_fois(
        simulateur, civil, regime):
    """L'enfant né sous l'uniforme ajoute un an à la pension militaire (L. 12, b), et rien à la
    pension civile : un même temps n'entre pas dans deux pensions, et un seul régime accorde les
    trimestres d'un enfant (R. 173-15). Le modèle l'ajoutait aux deux."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 18), (civil, 38)], enfants=1, sexe="F"))
    assert "× 100/150" in pensions["pension_militaire"].detail
    assert "× 104/169" in pensions[regime].detail


@pytest.mark.parametrize("naissance, militaire, cnracl", [
    pytest.param("2010-05", 65, 112, id="sous_l_uniforme"),
    pytest.param("2014-05", 65, 112, id="au_prive"),
    pytest.param("2018-05", 64, 113, id="a_la_commune")])
def test_l_enfant_ne_avant_la_pension_militaire_differee(
        simulateur, naissance, militaire, cnracl):
    """Officier seize ans, jusqu'en janvier 2012, salariée quatre ans, puis dans une commune
    vingt-huit ans ; sa pension militaire attend l'automne 2031 (L. 25). La mère a accouché
    « postérieurement à [son] recrutement » : un trimestre s'ajoute aux services (L. 12, b ter), à
    la première de ses pensions du code qui puisse le compter. Aucune n'est « liquidé[e] avant la
    naissance », et le régime général n'a que ses seize trimestres (R. 173-15). L'enfant né dans
    l'emploi public qui suit va à la pension de celui-ci, la dernière affiliation."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1978, sexe="F", jour_naissance=15, metiers=[
            Metier("militaire_officier", 18.0), Metier("salarie_prive_non_cadre", 34.0),
            Metier("fonctionnaire_territorial_hospitalier", 38.0)],
        age_liquidation=66, macro=simulateur.macro, nombre_enfants=1,
        naissances_enfants=(naissance,))
    pensions = _pensions(simulateur, carriere)
    assert f"× {militaire}/172" in pensions["pension_militaire"].detail
    assert f"× {cnracl}/172" in pensions["cnracl"].detail
    assert "× 16/172" in pensions["regime_general"].detail


@pytest.mark.parametrize("civil, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl")])
@pytest.mark.parametrize("imputable", [False, True])
def test_l_invalidite_de_l_emploi_civil_laisse_la_pension_militaire(
        simulateur, civil, regime, imputable):
    """Vingt ans sous l'uniforme, puis dix d'un emploi civil, dont il est radié pour invalidité à
    cinquante ans, avec un taux de 70 %. Le plancher de la moitié du traitement (L. 30) et la rente
    (L. 28) sont ceux du « fonctionnaire civil radié des cadres » : la pension civile les a, sur
    quarante trimestres. La militaire est acquise depuis la sortie de l'armée (L. 77), et rien n'y
    change. Le modèle la refaisait à la radiation, plancher et rente compris."""
    def pensions(**options) -> dict:
        carriere = Carriere.depuis_parcours(
            annee_naissance=1970, sexe="H", jour_naissance=15, metiers=[
                Metier("militaire", 20.0), Metier(civil, 40.0)],
            age_liquidation=50, macro=simulateur.macro, **options)
        return _pensions(simulateur, carriere)

    radie = pensions(invalidite={"radiation": {"age": 50.0, "imputable": imputable, "taux": 70}})
    militaire = radie["pension_militaire"]
    assert militaire.date_effet == "2010-01-01"
    assert militaire.montant == pytest.approx(pensions()["pension_militaire"].montant)
    assert "× 40/" in radie[regime].detail and "invalidité" in radie[regime].detail


def test_l_officier_sorti_du_rang_compte_tous_ses_services(simulateur):
    """Cinq ans sous-officier et vingt-deux ans officier font les « services effectifs » qui
    ouvrent la pension de l'officier (L. 24, II, 1°) : il la touche à la sortie, en juillet 2012,
    et non à cinquante-deux ans. Engagé en juillet 1985, il a eu ses vingt-cinq ans en juin 2010,
    avant que la loi en demande vingt-sept : 162 trimestres sont requis, et il en manque deux aux
    vingt-sept ans et demi de L. 14, II, à 0,625 % l'un. Cent huit trimestres, et vingt de
    bonification."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 20.5), ("militaire_officier", 25.5),
        ("salarie_prive_non_cadre", 47.5)], 1965))
    militaire = pensions["fonction_publique_etat"]
    assert militaire.date_effet == "2012-07-01"
    assert "taux 74.063% × 128/162" in militaire.detail


def test_un_fonctionnaire_civil_de_l_etat_est_reuni_meme_ancien_militaire(simulateur):
    """Dix ans d'armée ne lui ouvrent pas de pension militaire : tous ses
    services font une pension unique, que sert la CNRACL, la dernière."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 18), ("fonctionnaire_etat", 28),
        ("fonctionnaire_territorial_hospitalier", 40)]))
    assert "fonction_publique_etat" not in pensions
    assert pensions["cnracl"].detail.endswith("puis cnracl)")


def test_l_ancien_militaire_fonctionnaire_de_l_etat_a_la_pension_d_un_civil(simulateur):
    """Dix-huit ans d'armée, que l'armée pensionne en janvier 2020, puis l'État : la pension que
    l'emploi civil lui acquiert (L. 77) est celle d'un civil. Elle s'ouvre donc à l'âge de
    L. 24, I, soixante-quatre ans pour qui est né en janvier 1980, et non au bout de dix-sept ans
    de services militaires (L. 24, II). La surcote des civils la majore à soixante-sept ans :
    quarante-cinq ans de services font 180 trimestres, huit « en sus » des 172 requis, la
    bonification du cinquième « pas prise en compte » (L. 14, III), et
    75 % × (1 + 8 × 1,25 %) = 82,5 %, sur les 108 trimestres de l'emploi civil."""
    metiers = [("militaire", 22), ("fonctionnaire_etat", 40)]
    a_57_ans, a_64_ans, a_67_ans = (
        _pensions(simulateur, _carriere(simulateur, metiers, 1980, age)) for age in (57, 64, 67))
    assert {p["pension_militaire"].date_effet for p in (a_57_ans, a_64_ans, a_67_ans)} == {
        "2020-01-01"}
    civiles = [p["fonction_publique_etat"] for p in (a_57_ans, a_64_ans, a_67_ans)]
    assert [p.date_effet for p in civiles] == ["2044-02-01", "2044-02-01", "2047-02-01"]
    assert "taux 82.500% × 108/172" in civiles[2].detail


def test_un_regime_special_qui_n_est_pas_interpenetre_reste_a_part(simulateur):
    """La SNCF n'est pas interpénétrée avec la CNRACL : deux pensions."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("agent_sncf", 22), ("fonctionnaire_territorial_hospitalier", 40)]))
    assert {"sncf", "cnracl"} <= set(pensions)


# -- ce qui se compte ensemble -------------------------------------------------

def test_les_services_actifs_se_comptent_indifferemment(simulateur):
    """Dix-huit ans de services actifs à l'État, puis la territoriale en
    sédentaire : la faculté de partir cinq ans avant l'âge est ouverte à qui
    compte « dix-sept ans de services accomplis indifféremment dans de tels
    emplois » (L. 24 du code des pensions, article 25 du décret
    n° 2003-1306). La CNRACL, qui liquide, l'ouvre donc ; une territoriale
    sédentaire de toute une carrière attend l'âge légal."""
    active = _carriere(simulateur, [("fonctionnaire_etat_actif", 22),
                                     ("fonctionnaire_territorial_hospitalier", 40)],
                       liquidation=58)
    sedentaire = _carriere(simulateur, [("fonctionnaire_territorial_hospitalier", 22)],
                           liquidation=58)
    actuel = simulateur.scenario_actuel
    assert actuel.calculer(active).liquidation_ouverte
    assert not actuel.calculer(sedentaire).liquidation_ouverte


def test_la_priorite_des_enfants_compte_les_services_ensemble(simulateur):
    """Un an à l'État en 2003, un an à la CNRACL en 2020 : chacun seul n'a pas
    les deux ans de R. 4-1, les deux ensemble les ont. C'est donc le régime
    spécial qui accorde les trimestres de ses enfants nés en 2010 (R. 173-15),
    et le dernier servi : la CNRACL, deux trimestres par enfant."""
    carriere = _carriere(simulateur, [
        ("salarie_prive_non_cadre", 22), ("fonctionnaire_etat", 23),
        ("salarie_prive_non_cadre", 24), ("fonctionnaire_territorial_hospitalier", 40),
        ("salarie_prive_non_cadre", 41)], naissance=1980, enfants=2, sexe="F")
    resultat = simulateur.scenario_actuel.calculer(carriere)
    majoration = next(a for a in resultat.avantages_appliques
                      if a.code == "majoration_duree_assurance")
    assert majoration.detail == "4 trimestres pour 2 enfants, au titre du régime « cnracl »"
    unique = next(p for p in resultat.pensions_par_regime if p.regime == "cnracl")
    # Huit trimestres de services et, pour une pension de 2044, un trimestre
    # de bonification par enfant (b ter de L. 12).
    assert "× 10/172" in unique.detail
