"""L'ouverture du droit à la SNCF et à la RATP : les services de l'emploi, et les enfants.

L'âge de cinquante à cinquante-quatre ans n'est pas celui de tous les agents. À la RATP, il demande
vingt-cinq ans de services au tableau B, vingt-sept depuis la réforme de 2011 (décret n° 2008-637,
article 6 ; article 51-1, IV) ; à la SNCF, de conduire encore, ou de l'avoir fait quinze ans, puis
dix-sept (décret n° 2008-639, article 1er, I ; article 37-1, I). « Dans tous les autres cas », c'est
cinquante-cinq à cinquante-neuf ans à la SNCF, soixante à soixante-quatre à la RATP.

Les enfants l'avancent. La RATP retire un an d'âge et un an de services par enfant né avant le 1er
juillet 2008 (article 9), ce que la réforme de 2011 éteint de 2017 à 2021 (article 51-1, V). Les deux
régimes dispensent de toute condition d'âge, après quinze ans de services, le parent de trois enfants,
si tout est réuni avant 2017 (SNCF, 37-1, III ; RATP, 51-1, I), et celui d'un enfant invalide à 80 %.

Les attendus sont calculés à la main sur les décrets, rédactions de 2008, 2011, 2014 et 2023 : aucune
des deux caisses ne publie d'exemple. Le rapport de la Cour des comptes de juillet 2019 sur les
régimes spéciaux de la RATP, de la SNCF et des industries électriques et gazières donne les mêmes
conditions (tableau 8 et pages 35 et 36).
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.calendrier import DateMois, date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import rendre

from facade import Carriere, Simulateur, ouvrir

PRIVE = "salarie_prive_non_cadre"
TAUX_DU_DETAIL = re.compile(r"× taux ([0-9]+[.,][0-9]+) ?%")


def _ans(ans: int, mois: int = 0):
    # Les tables écrivent cinquante et un ans et quatre mois 51,33.
    return pytest.approx(ans + mois / 12, abs=0.01)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _agent(simulateur, regime, naissance, entree, enfants=(), depart=(2040, 1), sortie=None,
           sexe="F", avant=None, **options):
    """L'agente née ce mois-là, entrée au régime ce mois-là, mère d'enfants nés ces jours-là, partie à
    la retraite ce mois-là, et la période de sa pension ; `avant` ce mois-là et après sa `sortie`, le
    privé."""
    ne = DateMois(*naissance)

    def age(date):
        return (DateMois(*date).rang - ne.rang) / 12

    metiers = [Metier(f"agent_{regime}", age(entree))]
    if avant is not None:
        metiers.insert(0, Metier(PRIVE, age(avant)))
    if sortie is not None:
        metiers.append(Metier(PRIVE, age(sortie)))
    carriere = Carriere.depuis_parcours(
        annee_naissance=ne.annee, mois_naissance=ne.mois, jour_naissance=1, sexe=sexe,
        age_liquidation=age(depart), macro=simulateur.macro, metiers=metiers,
        nombre_enfants=len(enfants), naissances_enfants=tuple(enfants), **options)
    assert carriere.date_liquidation == DateMois(*depart)
    return carriere, simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))


def _ouverture(simulateur, *agente, **options) -> tuple[float, DateMois]:
    """L'âge où le droit s'ouvre, et le mois dont se lisent la durée requise et la décote."""
    carriere, periode = _agent(simulateur, *agente, **options)
    moteur = simulateur.scenario_actuel
    return (ouvrir.age_ouverture(moteur, periode, carriere),
            DateMois.depuis_rang(ouvrir.mois_ouverture_des_droits(moteur, periode, carriere)))


def _parametres(simulateur, *agente, **options) -> tuple[int, float]:
    """La durée requise, et l'âge de référence de la décote avant les trimestres que l'année en
    retranche."""
    carriere, periode = _agent(simulateur, *agente, **options)
    moteur = simulateur.scenario_actuel
    return (ouvrir.duree_requise(moteur, periode, carriere)[0],
            ouvrir.age_taux_plein(moteur, periode, carriere))


def _taux(simulateur, regime, *agente, **options) -> float:
    """Le taux de la pension du régime, en pour cent."""
    carriere, _ = _agent(simulateur, regime, *agente, **options)
    detail = next(pension.detail for pension
                  in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                  if pension.regime == regime)
    return float(TAUX_DU_DETAIL.search(detail).group(1).replace(",", "."))


# --- L'âge de l'emploi demande ses services ---------------------------------------------------


@pytest.mark.parametrize("naissance, entree, sortie, age, mois", [
    ((1960, 1), (1985, 1), None, _ans(50), (2010, 1)),  # vingt-cinq ans à cinquante
    ((1960, 1), (1990, 1), None, _ans(55), (2014, 12)),  # vingt-cinq ans de services en 2014
    ((1970, 1), (1995, 1), None, _ans(51, 4), (2021, 5)),  # vingt-six ans, atteints fin 2020
    ((1970, 1), (2000, 1), None, _ans(57), (2026, 12)),  # vingt-sept ans
    ((1980, 1), (2005, 1), None, _ans(54), (2034, 1)),
    ((1961, 1), (1986, 1), (2006, 1), _ans(61, 8), (2022, 9)),  # vingt ans : « les autres cas »
    ((1968, 1), (1990, 1), (2015, 1), _ans(50, 8), (2018, 9)),  # partie avec vingt-cinq ans
    ((1968, 1), (1994, 1), (2018, 1), _ans(63, 6), (2031, 7)),  # vingt-quatre ans
    ((1975, 1), (2000, 1), (2020, 1), _ans(64), (2039, 1)),
])
def test_le_tableau_b_de_la_ratp_demande_ses_annees_de_services(
        simulateur, naissance, entree, sortie, age, mois):
    assert _ouverture(simulateur, "ratp", naissance, entree, sortie=sortie) == (
        age, DateMois(*mois))


@pytest.mark.parametrize("naissance, entree, sortie, age, mois", [
    ((1970, 1), (2010, 1), None, _ans(51, 4), (2021, 5)),  # onze ans, et conduit encore
    ((1970, 1), (2010, 1), (2020, 1), _ans(57, 9), (2027, 10)),  # dix ans, et n'y est plus
    ((1970, 1), (1995, 1), (2011, 1), _ans(51, 4), (2021, 5)),  # quinze ans faits en 2009
    ((1975, 1), (2003, 1), (2019, 7), _ans(52, 9), (2027, 10)),  # quinze ans et quatre mois en 2018
    ((1980, 1), (2008, 1), (2024, 7), _ans(59), (2039, 1)),  # seize ans et demi, sur dix-sept
    ((1964, 1), (2000, 1), (2010, 1), _ans(56), (2020, 1)),
    ((1960, 1), (1999, 1), (2009, 1), _ans(55), (2015, 1)),  # dix ans, partie à quarante-neuf
    # Dix ans aussi, mais elle conduisait à cinquante ans : la réforme de 2008, à qui un an de services
    # suffit, et non plus quinze, lui ouvre son droit le jour où elle entre en vigueur.
    ((1955, 1), (1999, 1), (2009, 1), _ans(53, 6), (2008, 7)),
    ((1960, 1), (2012, 1), None, _ans(53), (2012, 12)),  # embauchée après l'âge : un an de services
])
def test_l_age_du_conducteur_demande_de_conduire_encore_ou_de_l_avoir_fait_quinze_ans(
        simulateur, naissance, entree, sortie, age, mois):
    assert _ouverture(simulateur, "sncf", naissance, entree, sortie=sortie) == (
        age, DateMois(*mois))


@pytest.mark.parametrize("absence", ["sans_activite", "education_enfant"])
def test_le_conducteur_absent_a_l_age_a_son_droit_quand_il_reprend_la_conduite(simulateur, absence):
    """« Cinquante ans s'il remplit des fonctions d'agent de conduite » (article 1er, I, 1°), sans dire à
    quel âge : né en janvier 1968, conducteur depuis 2005, il n'est pas à son poste en 2018, l'année de ses
    cinquante ans et huit mois ; il reprend en janvier 2019, et part en janvier 2022."""
    agent, options = ((1968, 1), (2005, 1)), {"depart": (2022, 1), "interruptions": {2018: absence}}
    assert _ouverture(simulateur, "sncf", *agent, **options) == (_ans(51, 1), DateMois(2019, 1))
    assert _parametres(simulateur, "sncf", *agent, **options) == (166, _ans(55, 8))
    # Parti avant de reprendre, il n'a que quatorze ans de conduite : le droit des autres agents.
    parti = {**options, "depart": (2028, 1), "sortie": (2019, 1)}
    assert _ouverture(simulateur, "sncf", *agent, **parti) == (_ans(57, 3), DateMois(2025, 4))


@pytest.mark.parametrize("regime, sortie, age", [
    ("sncf", None, _ans(50)),
    ("ratp", None, _ans(56)),  # vingt-cinq ans de services en décembre 1954
    ("ratp", (1950, 1), _ans(60)),
])
def test_les_generations_d_avant_1900_ont_les_ages_d_avant_toute_reforme(
        simulateur, regime, sortie, age):
    """Le coût des régimes remonte aux générations de 1880 : l'agent né en janvier 1899, entré en janvier
    1930, l'année où le modèle fait commencer les deux régimes."""
    assert _ouverture(simulateur, regime, (1899, 1), (1930, 1), sortie=sortie,
                      depart=(1965, 1))[0] == age


@pytest.mark.parametrize("regime, naissance, entree, sortie, age, mois", [
    # Seize ans et demi de conduite, dont quatre à mi-temps : quatorze ans et demi, sur les quinze au
    # moins qu'il faut. À temps plein, elle partait à cinquante-deux ans et neuf mois.
    ("sncf", (1975, 1), (2003, 1), (2019, 7), _ans(59), (2034, 1)),
    # Vingt-cinq ans au tableau B, mi-temps compris.
    ("ratp", (1968, 1), (1990, 1), (2015, 1), _ans(50, 8), (2018, 9)),
])
def test_le_temps_partiel_ne_compte_que_pour_sa_fraction_dans_les_annees_de_conduite(
        simulateur, regime, naissance, entree, sortie, age, mois):
    """« Pour la durée d'affiliation prévue au 1° du I de l'article 1er, à raison de la fraction de leur
    durée » (SNCF, article 7, IV, 2°) ; à la RATP, « comme des périodes d'activité à temps plein »
    (article 19, I, 1°)."""
    assert _ouverture(simulateur, regime, naissance, entree, sortie=sortie,
                      temps_partiel={annee: 0.5 for annee in range(2004, 2008)}) == (
        age, DateMois(*mois))


@pytest.mark.parametrize("regime, naissance, entree, sortie, duree, reference", [
    # Les autres agents : article 35, I et I bis (SNCF), article 51, I (RATP), et cinq ans de plus.
    ("sncf", (1970, 1), (2010, 1), (2020, 1), 170, _ans(62)),
    ("sncf", (1967, 6), (2000, 1), (2010, 1), 168, _ans(62)),  # droit de juin 2024, table de 2014
    ("ratp", (1970, 1), (2000, 1), (2020, 1), 172, _ans(67)),
    # La durée se lit à cinquante-cinq ans, à soixante ans : 164 trimestres en avril 2017, et non les
    # 165 du mois où le droit s'ouvre, en août (articles 12-1 et 23-1).
    ("sncf", (1962, 4), (1999, 1), (2009, 1), 164, _ans(60, 4)),
    ("ratp", (1957, 4), (1995, 1), (2010, 1), 164, _ans(65, 4)),
    # Vingt-sept ans au tableau B à soixante et un ans : l'article 23-1 ne vaut qu'avant soixante, et
    # l'âge de référence reste jusqu'en 2033 celui d'avant la réforme de 2023, l'âge minimum de sa
    # génération majoré de cinq ans (article 51-1, VII, 2°).
    ("ratp", (1970, 1), (2004, 1), None, 172, _ans(56, 4)),
    ("ratp", (1980, 1), (2005, 1), None, 172, _ans(57)),
    ("ratp", (1973, 1), (1997, 1), None, 170, _ans(57)),
])
def test_la_duree_et_la_decote_sont_celles_de_l_age_qui_ouvre_le_droit(
        simulateur, regime, naissance, entree, sortie, duree, reference):
    assert _parametres(simulateur, regime, naissance, entree, sortie=sortie) == (duree, reference)


def test_un_second_droit_ouvert_au_depart_abaisse_l_age_de_reference(simulateur):
    """Née en janvier 1965, au tableau B depuis juillet 2002 : à soixante-deux ans et neuf mois son droit
    s'ouvre « dans tous les autres cas » ; vingt et un mois plus tard, ses vingt-sept ans de services lui
    donnent l'« âge minimum d'ouverture du droit à pension » du tableau B, cinquante ans pour sa
    génération, et la décote s'annule à cinquante-cinq (articles 24, I, 1°, et 51-1, VII, 2°)."""
    agente = ("ratp", (1965, 1), (2002, 7))
    assert _parametres(simulateur, *agente, depart=(2029, 6))[1] == _ans(67)
    assert _parametres(simulateur, *agente, depart=(2029, 7))[1] == _ans(55)
    assert _ouverture(simulateur, *agente, depart=(2029, 7)) == (_ans(62, 9), DateMois(2027, 10))


# --- La RATP retire un an par enfant ----------------------------------------------------------

DEUX = ("1995-03-05", "1998-06-10")


@pytest.mark.parametrize("naissance, entree, enfants, age, mois", [
    # Avant 2017, un an d'âge et un an de services par enfant.
    ((1965, 1), (1988, 1), DEUX, _ans(48), (2013, 1)),
    ((1967, 6), (1991, 1), DEUX[:1], _ans(49), (2016, 6)),
    # Depuis, tant de mois selon l'année où ces conditions sont réunies : dix en 2017, en service
    # comme en âge — vingt-quatre ans et dix mois à qui a ses vingt-cinq ans en 2018.
    ((1968, 1), (1991, 1), DEUX[:1], _ans(49, 10), (2017, 11)),
    ((1965, 1), (1994, 1), DEUX[:1], _ans(53, 10), (2018, 10)),
    ((1971, 1), (1992, 1), DEUX, _ans(50, 8), (2021, 9)),  # deux fois six mois, en 2019
    ((1973, 1), (1993, 1), DEUX, _ans(51, 8), (2024, 9)),  # deux fois deux mois, en 2021
    ((1973, 5), (1993, 1), DEUX, _ans(51, 11), (2025, 4)),  # et l'âge de 2023, à qui l'ouvre après
    ((1974, 1), (1993, 1), DEUX, _ans(52, 6), (2026, 7)),  # plus rien en 2022
    # Nés depuis le 1er juillet 2008, ils ne comptent pas ; avant l'embauche, si.
    ((1968, 1), (1991, 1), ("2008-07-01",), _ans(50, 8), (2018, 9)),
    ((1968, 1), (1991, 1), ("1989-03-05",), _ans(49, 10), (2017, 11)),
])
def test_la_ratp_retire_un_an_par_enfant_ne_avant_juillet_2008(
        simulateur, naissance, entree, enfants, age, mois):
    assert _ouverture(simulateur, "ratp", naissance, entree, enfants) == (age, DateMois(*mois))


@pytest.mark.parametrize("options, age", [
    ({"sexe": "H"}, _ans(51, 8)),  # du père, le modèle ne présume pas l'interruption d'activité
    ({"sortie": (2010, 1)}, _ans(64)),  # dix-huit ans : l'article 9 ne sert pas « les autres cas »
])
def test_l_abaissement_de_la_ratp_demande_l_interruption_et_les_services(simulateur, options, age):
    assert _ouverture(simulateur, "ratp", (1971, 1), (1992, 1), DEUX, **options)[0] == age


def test_la_conductrice_de_deux_enfants_a_sa_surcote_des_soixante_deux_ans(simulateur):
    """Née en janvier 1973, deux enfants, conductrice depuis janvier 1993 : quarante-huit ans en
    janvier 2021, deux mois par enfant, cinquante et un ans et huit mois en septembre 2024. Son droit
    ouvert avant 2025 garde l'âge d'avant : 169 trimestres, cinquante-six ans et huit mois, et la
    surcote depuis soixante-deux ans (article 51-1, IX), huit trimestres à soixante-quatre ans."""
    agente = ("ratp", (1973, 1), (1993, 1))
    carriere, periode = _agent(simulateur, *agente, DEUX, depart=(2037, 1))
    assert ouvrir.age_surcote(simulateur.scenario_actuel, periode, carriere) == 62
    assert _parametres(simulateur, *agente, DEUX, depart=(2037, 1)) == (169, _ans(56, 8))
    assert _taux(simulateur, *agente, DEUX, depart=(2037, 1)) == pytest.approx(82.5, abs=1e-3)
    sans, periode = _agent(simulateur, *agente, depart=(2037, 1))
    assert ouvrir.age_surcote(simulateur.scenario_actuel, periode, sans) > 62


# --- Trois enfants : à tout âge, si tout est réuni avant 2017 -----------------------------------

TROIS = ("1997-03-05", "1999-03-05", "2002-03-05")
APPELEE = {2001: "service_militaire"}


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
@pytest.mark.parametrize("entree, enfants, options, age", [
    ((1995, 1), TROIS, {}, _ans(40)),
    # Quinze ans faits en décembre 2016 ; en janvier 2017, trop tard.
    ((2002, 1), TROIS, {}, _ans(47)),
    # Le troisième enfant né le 29 novembre 2016 : deux mois d'interruption au plus tôt le 31 décembre.
    ((1995, 1), (*TROIS[:2], "2016-11-29"), {}, _ans(47)),
])
def test_le_parent_de_trois_enfants_part_a_tout_age(simulateur, regime, entree, enfants, options, age):
    assert _ouverture(simulateur, regime, (1970, 1), entree, enfants, **options)[0] == age


@pytest.mark.parametrize("regime, entree, enfants, options, age", [
    ("sncf", (2002, 2), TROIS, {}, _ans(54)),
    ("sncf", (1999, 1), (*TROIS[:2], "2016-11-30"), {}, _ans(54)),
    ("ratp", (2002, 2), TROIS, {}, _ans(54)),
    ("sncf", (1999, 1), TROIS, {"sexe": "H"}, _ans(54)),
    # « Qui cessent leurs fonctions volontairement » : l'enfant né après le départ de la SNCF ne
    # compte pas ; à la RATP, l'article 6 ne demande que l'interruption.
    ("sncf", (1999, 1), (*TROIS[:2], "2015-03-05"), {"sortie": (2014, 7)}, _ans(54)),
    ("ratp", (1999, 1), (*TROIS[:2], "2015-03-05"), {"sortie": (2014, 7)}, _ans(35, 4)),
    # L'année de service national fait la quinzième, fin 2016, à la SNCF (article 7, II, 1°) ; la RATP
    # veut quinze ans de « services civils effectifs » (article 6).
    ("sncf", (2003, 1), TROIS, {"avant": (1998, 1), "interruptions": APPELEE}, _ans(37)),
    ("ratp", (2003, 1), TROIS, {"avant": (1998, 1), "interruptions": APPELEE}, _ans(54)),
])
def test_quels_enfants_et_quels_services_dispensent_d_age(simulateur, regime, entree, enfants,
                                                          options, age):
    """Née en janvier 1980 : cinquante-quatre ans sans la dispense."""
    assert _ouverture(simulateur, regime, (1980, 1), entree, enfants, **options)[0] == age


@pytest.mark.parametrize("regime, naissance, entree, depart, mois, duree, reference", [
    # Partie avant 2017 : ses parents sont ceux du mois où ses conditions sont réunies.
    ("sncf", (1970, 1), (1995, 1), (2015, 1), (2009, 12), 153, None),
    # Depuis, « l'année […] au cours de laquelle ils atteignent l'âge de cinquante-cinq ans ou, le cas
    # échéant, l'âge prévu au 1° du I de l'article 1er » : cinquante et un ans et quatre mois.
    ("sncf", (1970, 1), (1995, 1), (2020, 1), (2021, 5), 168, _ans(56, 4)),
    # L'âge et la durée « applicables avant » 2025, même lus en 2026.
    ("sncf", (1974, 1), (1998, 1), (2022, 1), (2026, 1), 169, _ans(57)),
    # « L'âge de soixante ans » à la RATP, faute des services du tableau B : 2030, table de 2014, et
    # l'âge « qui résulterait » sans la dispense, soixante-deux ans, plus cinq.
    ("ratp", (1970, 1), (2000, 1), (2020, 1), (2030, 1), 171, _ans(67)),
    # Celle qui a, à son départ, le droit de l'article 9 le garde : quarante-sept ans en 2017, trois
    # fois dix mois, quarante-huit ans et dix mois.
    ("ratp", (1970, 1), (1995, 1), (2020, 1), (2018, 11), 166, _ans(53, 10)),
])
def test_ce_que_lit_le_parent_de_trois_enfants(simulateur, regime, naissance, entree, depart, mois,
                                               duree, reference):
    agente = (regime, naissance, entree, TROIS)
    assert _ouverture(simulateur, *agente, depart=depart)[1] == DateMois(*mois)
    lue, annulation = _parametres(simulateur, *agente, depart=depart)
    assert lue == duree
    assert reference is None or annulation == reference


def test_la_ratp_ne_retire_que_cinq_ans_de_services(simulateur):
    """Six enfants, au tableau B depuis janvier 1990 : quarante-quatre ans d'âge, et vingt ans de
    services, non dix-neuf, faits en décembre 2009 (article 9, dernier alinéa). Mère de trois enfants,
    elle part à tout âge ; partie en 2020, elle doit la durée de ce mois-là, 153 trimestres."""
    six = tuple(f"{annee}-03-05" for annee in range(1984, 1996, 2))
    agente = ("ratp", (1965, 1), (1990, 1), six)
    assert _ouverture(simulateur, *agente, depart=(2020, 1)) == (_ans(40), DateMois(2009, 12))
    assert _parametres(simulateur, *agente, depart=(2020, 1)) == (153, _ans(49))


# --- L'enfant invalide --------------------------------------------------------------------------

INVALIDE = {"enfants": ("2010-05-10",), "enfants_invalides": [{"enfant": 1, "depuis": None}]}


@pytest.mark.parametrize("regime, naissance, entree, depart, options, age, mois, duree, reference", [
    # Quinze ans fin 2022 : 168 trimestres, ceux de qui a cinquante-cinq ans en décembre 2022.
    ("sncf", (1980, 1), (2008, 1), (2024, 1), {}, _ans(43), (2022, 12), 168, _ans(57)),
    # Fin 2026 et fin 2028 : 170, puis 171 trimestres (articles 12-1 et 23-1).
    ("sncf", (1985, 1), (2012, 1), (2028, 1), {}, _ans(42), (2026, 12), 170, _ans(57)),
    ("sncf", (1985, 1), (2014, 1), (2030, 1), {}, _ans(44), (2028, 12), 171, _ans(57)),
    # Partie avant dix-sept ans de conduite, sans conduire au jour de sa pension.
    ("sncf", (1985, 1), (2012, 1), (2029, 1), {"sortie": (2028, 1)}, _ans(42), (2026, 12), 170,
     _ans(62)),
    ("ratp", (1985, 1), (2012, 1), (2028, 1), {}, _ans(42), (2026, 12), 170, _ans(67)),
    ("ratp", (1980, 1), (2008, 1), (2024, 1), {}, _ans(43), (2022, 12), 168, _ans(67)),
])
def test_le_parent_d_un_enfant_invalide_part_a_tout_age(
        simulateur, regime, naissance, entree, depart, options, age, mois, duree, reference):
    agente = (regime, naissance, entree)
    options = {**INVALIDE, **options, "depart": depart}
    assert _ouverture(simulateur, *agente, **options) == (age, DateMois(*mois))
    assert _parametres(simulateur, *agente, **options) == (duree, reference)


def test_la_decote_par_la_duree_du_parent_de_la_sncf_suit_sa_generation(simulateur):
    """« Pour le calcul du nombre de trimestres supplémentaires prévu au 2° du I de l'article 13 », la
    durée est celle de sa génération, 172 trimestres, moins dix (article 35, II, 1°) : douze
    trimestres de décote au plus à celle qui doit 170 trimestres, et en est loin."""
    agente = ("sncf", (1985, 1), (2012, 1))
    assert _taux(simulateur, *agente, **INVALIDE, depart=(2028, 1)) == pytest.approx(
        75 * (1 - 12 * 0.0125), abs=1e-3)


# --- Avant juillet 2008 --------------------------------------------------------------------------


@pytest.mark.parametrize("regime, naissance, entree, enfants, depart, age, mois", [
    ("ratp", (1946, 1), (1976, 1), (), (2007, 1), _ans(55), (2000, 12)),
    ("ratp", (1950, 1), (1974, 1), ("1975-03-05", "1978-03-05"), (2005, 1), _ans(48), (1998, 1)),
    ("ratp", (1955, 1), (1978, 1), ("1980-03-05", "1983-03-05", "1986-03-05"), (2000, 1), _ans(38),
     (1992, 12)),
    ("sncf", (1955, 1), (1978, 1), ("1980-03-05", "1983-03-05", "1986-03-05"), (2000, 1), _ans(38),
     (1992, 12)),
    ("sncf", (1950, 1), (1988, 1), (), (2006, 1), _ans(53), (2002, 12)),  # quinze ans de services
])
def test_les_reglements_d_avant_2008_avaient_les_memes_ages(simulateur, regime, naissance, entree,
                                                            enfants, depart, age, mois):
    """« Les réformes de 2008 ont laissé inchangés […] les âges d'ouverture des droits » (Cour des
    comptes, 2019, page 23), et les mères seules avaient alors leurs enfants (Conseil d'orientation
    des retraites, 2007)."""
    assert _ouverture(simulateur, regime, naissance, entree, enfants, depart=depart) == (
        age, DateMois(*mois))


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
@pytest.mark.parametrize("depart, plein", [((2008, 1), 50), ((2008, 8), 55)])
def test_avant_juillet_2008_la_pension_est_entiere_des_l_ouverture_du_droit(simulateur, regime, depart, plein):
    """Les règlements d'avant n'ont pas de décote : l'agent né en janvier 1950 a sa pension entière à
    cinquante ans. Depuis juillet 2008, l'âge de référence est cinq ans plus haut (SNCF, article 13, I ;
    RATP, article 24, I)."""
    assert _parametres(simulateur, regime, (1950, 1), (1975, 1), depart=depart)[1] == plein


# --- Ce que la page en dit ----------------------------------------------------------------------

LE_PERE = "père, votre droit s'ouvre peut-être plus tôt"


def _resultats(regime, **dites) -> str:
    """Les résultats de l'agent né en janvier 1970, entré à vingt-cinq ans, parti à soixante-quatre."""
    return rendre("/simuler", {"naissance": "1970", "naissance_mois": "1", "debut": "25",
                               "liquidation": "64", "statut": f"agent_{regime}", **dites})[1]


def _notes(regime, **dites) -> list[str]:
    """Les notes des résultats sur ce régime, sans leurs balises ni son nom."""
    return [re.sub(r"<[^>]+>", "", note) for note in re.findall(
        rf"<strong>{regime.upper()} : (.*?)</div>", _resultats(regime, **dites))]


def _au_pere(regime, **dites) -> bool:
    return any(note.startswith(LE_PERE) for note in _notes(regime, **dites))


PARTIE_POUR_LE_PRIVE = {"metier2_statut": PRIVE, "metier2_salaire": "1"}
#: Salarié du privé à dix-huit ans, appelé en 1991, entré dans l'entreprise à trente-trois.
APPELE = {"statut": PRIVE, "debut": "18", "interruptions": "1991:1991:service_militaire",
          "metier2_debut": "33", "metier2_salaire": "1"}


@pytest.mark.parametrize("regime, dites, emploi, effet", [
    # Vingt-six ans de services fin 2020, à cinquante ans et onze mois : avant son âge.
    ("sncf", {}, "à la conduite des trains",
     "Votre droit s'ouvre à 51 ans et 4 mois. Dans un autre emploi, ce serait plus tard, jusqu'à "
     "57 ans et 9 mois, et votre pension pourrait être plus basse"),
    ("ratp", {}, "au « tableau B »",
     "Votre droit s'ouvre à 51 ans et 4 mois. Dans un autre emploi, ce serait plus tard, jusqu'à "
     "64 ans, et votre pension pourrait être plus basse"),
    # Vingt-sept ans au tableau B à cinquante-quatre ans : il lui en manque un à l'âge demandé.
    ("ratp", {"naissance": "1980", "debut": "27", "liquidation": "53"}, "au « tableau B »",
     "Votre droit s'ouvre à 54 ans. Dans un autre emploi, ce serait plus tard, jusqu'à 64 ans, et votre "
     "pension pourrait être plus basse"),
    # La mère de trois enfants : à tout âge dans tout emploi, sa décote comptée de l'âge du sien.
    ("sncf", {"sexe": "F", "enfants": "3", "naissances": "1999, 2001, 2003"},
     "à la conduite des trains", "Dans un autre emploi, votre pension pourrait être plus basse"),
])
def test_les_resultats_disent_l_emploi_que_le_calcul_suppose(regime, dites, emploi, effet):
    """Le formulaire n'offre qu'un statut par entreprise, celui des départs les plus précoces : en 2017,
    moins de dix départs sur cent à la SNCF (Cour des comptes, juillet 2019). La note dit ce que cet
    emploi change : l'âge « dans tous les autres cas » est celui de l'agent né en janvier 1970."""
    note, = [note for note in _notes(regime, **dites) if "vous suppose" in note]
    assert note.startswith(f"le calcul vous suppose {emploi}. ")
    assert note.endswith(f" {effet} : le formulaire ne sait pas encore le dire.")


@pytest.mark.parametrize("regime, dites", [
    # Douze ans au tableau B, dix ans de conduite, et l'entreprise quittée : l'âge de tous les autres.
    ("ratp", {"debut": "30", "metier2_debut": "42", **PARTIE_POUR_LE_PRIVE}),
    ("sncf", {"debut": "30", "metier2_debut": "40", **PARTIE_POUR_LE_PRIVE}),
    # Mis en réforme pour inaptitude : sa pension ne dépend pas de son emploi.
    ("sncf", {"debut": "20", "metier2_debut": "40", "interruptions": "2009:2009:invalidite",
              **PARTIE_POUR_LE_PRIVE}),
    # Parti à cinquante-deux ans, en 2012 : il conduisait, sans quoi il n'aurait pas pu.
    ("sncf", {"naissance": "1960", "debut": "20", "liquidation": "52"}),
])
def test_les_resultats_taisent_l_emploi_qui_ne_change_rien(regime, dites):
    assert _notes(regime, **dites) == []


@pytest.mark.parametrize("regime, dites, attente", [
    # Vingt-six ans au tableau B à cinquante-trois ans, vingt-sept l'année d'après.
    ("ratp", {"naissance": "1980", "debut": "27", "liquidation": "53"},
     "à 53 ans — il faut attendre 64 ans, ou 54 ans si vous continuez de travailler jusque-là."),
    # Quatorze ans de services : l'enfant invalide en veut quinze, le 1er janvier 2030.
    ("sncf", {"naissance": "1985", "debut": "30", "liquidation": "44", "sexe": "F", "enfants": "1",
              "naissances": "2016", "enfant_invalide": "1"},
     "à 44 ans — il faut attendre 59 ans, ou 44 ans et 11 mois si vous continuez de travailler "
     "jusque-là."),
    # Quatorze ans de conduite : cinquante-quatre ans à qui conduit encore, cinquante-neuf à qui part.
    ("sncf", {"naissance": "1985", "debut": "32", "liquidation": "46"},
     "à 46 ans — il faut attendre 59 ans, ou 54 ans si vous continuez de travailler jusque-là."),
    # Vingt-cinq ans de conduite : l'âge est le même, qu'il parte ou qu'il reste.
    ("sncf", {"naissance": "1980", "liquidation": "50"}, "à 50 ans — il faut attendre 54 ans."),
    # Sans activité au départ demandé, ils n'ont pas leurs années de services et ne les auront pas.
    ("sncf", {"naissance": "1976", "naissance_mois": "6", "debut": "29", "liquidation": "56",
              "interruptions": "2013:2032:sans_activite"}, "à 56 ans — il faut attendre 59 ans."),
    ("ratp", {"naissance": "1978", "naissance_mois": "6", "debut": "26", "liquidation": "55",
              "interruptions": "2026:2033:sans_activite"}, "à 55 ans — il faut attendre 64 ans."),
    # Le fonctionnaire entré à dix-huit ans a ses 172 trimestres à soixante et un ans : la carrière
    # longue l'attend à soixante-deux ans, qu'il travaille encore ou non.
    ("sncf", {"statut": "fonctionnaire_etat", "naissance": "1973", "naissance_mois": "12",
              "debut": "18", "liquidation": "61"}, "à 61 ans — il faut attendre 62 ans."),
    # Le salarié du privé entré à vingt ans : à soixante-trois ans, qui s'est arrêté à quarante-deux
    # n'a que sa complémentaire, ouverte dès cinquante-sept ; sa pension de base attend son âge.
    ("sncf", {"statut": PRIVE, "naissance": "1985", "naissance_mois": "9", "debut": "20",
              "liquidation": "42"},
     "à 42 ans — il faut attendre 64 ans, ou 63 ans si vous continuez de travailler jusque-là."),
])
def test_l_age_a_attendre_se_dit_aussi_a_qui_reste_dans_l_entreprise(regime, dites, attente):
    """Le calcul arrête la carrière au départ demandé : qui continue réunit ses années de services."""
    assert attente in _resultats(regime, **dites)


@pytest.mark.parametrize("regime, dites, annoncee", [
    # Trois enfants, et quinze ans de services avant 2017 : entré en janvier 2002, non en 2003.
    ("sncf", {"debut": "32", "naissances": "1999, 2001, 2003"}, True),
    ("sncf", {"debut": "33", "naissances": "1999, 2001, 2003"}, False),
    ("ratp", {"debut": "32", "naissances": "1999, 2001, 2003"}, True),
    # L'année de service national fait la quinzième à la SNCF (article 7, II, 1°), dont la caisse la
    # compte dans les « services effectifs » de ce départ ; la RATP veut des « services civils effectifs ».
    ("sncf", {**APPELE, "metier2_statut": "agent_sncf", "naissances": "1999, 2001, 2003"}, True),
    ("ratp", {**APPELE, "metier2_statut": "agent_ratp", "naissances": "1999, 2001, 2003"}, False),
    # Deux enfants : rien à la SNCF ; à la RATP, l'âge baisse à qui a ses années au tableau B avant 2022.
    ("sncf", {"naissances": "1999, 2001"}, False),
    ("ratp", {"naissances": "1999, 2001"}, True),
    ("ratp", {"debut": "30", "naissances": "1999, 2001"}, False),
    ("ratp", {"naissances": "2009, 2011"}, False),
    # L'enfant invalide, sans limite de date : à cinquante ans, quinze ans après janvier 2005 ; après
    # janvier 2010, à cinquante-cinq, quand le conducteur en poste a son droit depuis cinquante et un.
    ("sncf", {"debut": "35", "naissances": "1999", "enfant_invalide": "1"}, True),
    ("sncf", {"debut": "40", "naissances": "1999", "enfant_invalide": "1"}, False),
    ("ratp", {"debut": "40", "naissances": "1999", "enfant_invalide": "1"}, True),
])
def test_les_resultats_disent_au_pere_un_depart_que_le_calcul_ne_sert_qu_a_la_mere(
        regime, dites, annoncee):
    """Le parent qui a « interrompu ou réduit » son activité pour chaque enfant : le calcul ne le présume
    que de la mère. La Cour de cassation a jugé la condition contraire à l'égalité des hommes et des femmes
    (2e chambre civile, 19 décembre 2019, n° 18-16.974) ; le décret et la caisse la gardent."""
    dites = {**dites, "enfants": str(dites["naissances"].count(",") + 1)}
    assert _au_pere(regime, sexe="H", **dites) == annoncee
    assert not _au_pere(regime, sexe="F", **dites)


@pytest.mark.parametrize("naissance, annoncee", [
    ("1958-05-15", False), ("1958-06-15", False), ("1959-06-15", True)])
def test_avant_juillet_2008_rien_n_avance_le_pere(naissance, annoncee):
    """Un droit des femmes, aux règlements d'avant (Conseil d'orientation des retraites, 28 mars 2007) :
    partis à cinquante ans, l'un en juin 2008, l'autre en juillet, qui les avait en juin ; le troisième,
    un an plus tard, pouvait partir dès juillet 2008."""
    assert _au_pere("ratp", naissance=naissance, naissance_mois="", debut="20", liquidation="50",
                    enfants="2", naissances="1985, 1987", sexe="H") == annoncee
