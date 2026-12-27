"""L'âge de départ de l'électricien et du gazier, selon ses années de services actifs.

L'annexe 3 du statut national (article 16, I, et article 45, V) ouvre la pension à l'âge des
services sédentaires, soixante ans relevés par génération jusqu'à soixante-quatre, « abaissé »
d'un an à cinq ans selon la durée de « services effectifs actifs, insalubres et militaires » :
trois, six, neuf, douze et quinze ans, relevés de quatre mois par an de 2017 à 2022 jusqu'à cinq,
huit, onze, quatorze et dix-sept. Dix ans de services insalubres valent les quinze. « Pour
bénéficier de ces dispositions, l'agent doit justifier d'une durée minimale de services », quinze
ans, relevés de même. La durée d'assurance requise et l'âge où la décote s'annule en découlent
(articles 9, 9-1, 10 et 45, I à I ter et II).

Les tableaux et les exemples sont ceux de la caisse, recopiés ici : cnieg.fr, « Service actif »,
« Service sédentaire » et « Tableau des durées d'assurance », lus le 26 décembre 2026, et
circulaire n° 2024/15 du 30 octobre 2024, « La décote ». Le modèle présume les années déclarées
faites les premières.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle import pont
from retraite_notionnelle.calendrier import DateMois, date_d_effet
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee, Metier

from facade import Carriere, Simulateur, ouvrir

PRIVE = "salarie_prive_non_cadre"
IEG = "agent_ieg"
APPEL = "service_militaire"


def _ans(ans: int, mois: int = 0) -> float:
    return ans + mois / 12


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _agent(simulateur, naissance, entree, actifs=None, insalubres=None, sortie=None, depart=67.0,
           jour=1, invalide=None, **options):
    """L'agent né ce mois-là, entré aux IEG et parti dans le privé ces mois-là, ses années de
    services actifs et insalubres dites ou tues, sa pension d'invalidité depuis cet âge : sa
    carrière, et la période de sa pension."""
    ne = DateMois(*naissance)

    def age(mois):
        return (DateMois(*mois).rang - ne.rang) / 12

    metiers = [Metier(affiliation=IEG, age_debut=age(entree))]
    if age(entree) > 24:
        metiers.insert(0, Metier(affiliation=PRIVE, age_debut=22))
    if sortie is not None:
        metiers.append(Metier(affiliation=PRIVE, age_debut=age(sortie)))
    dites = {"services_actifs_ieg": actifs, "services_insalubres_ieg": insalubres,
             "pension": invalide}
    carriere = Carriere.depuis_parcours(
        annee_naissance=ne.annee, mois_naissance=ne.mois, jour_naissance=jour, sexe="H",
        age_liquidation=depart, macro=simulateur.macro, metiers=metiers,
        invalidite={titre: annees for titre, annees in dites.items() if annees is not None}
        or None, **options)
    return carriere, simulateur.catalogue["ieg"].a_la_date(date_d_effet(carriere))


def _ouverture(simulateur, *agent, **options) -> tuple[float, DateMois]:
    """L'âge et le mois où le droit s'ouvre."""
    carriere, periode = _agent(simulateur, *agent, **options)
    moteur = simulateur.scenario_actuel
    return (ouvrir.age_ouverture(moteur, periode, carriere),
            DateMois.depuis_rang(ouvrir.mois_ouverture_des_droits(moteur, periode, carriere)))


def _duree(simulateur, *agent, **options) -> int:
    carriere, periode = _agent(simulateur, *agent, **options)
    return ouvrir.duree_requise(simulateur.scenario_actuel, periode, carriere)[0]


def _reference(simulateur, *agent, **options) -> float:
    """L'âge de référence de la décote, avant les trimestres que l'année en retranche."""
    carriere, periode = _agent(simulateur, *agent, **options)
    return ouvrir.age_taux_plein(simulateur.scenario_actuel, periode, carriere)


# -- l'âge, génération par génération ---------------------------------------------

#: Les années de services qui abaissent l'âge de cinq ans à un, puis d'aucun.
SERVICES = (17, 14, 11, 8, 5, 0)
#: L'âge d'ouverture selon l'anticipation, de cinq ans à aucune (« Service actif », « Service
#: sédentaire »).
AGES = {
    1950: (_ans(55), _ans(56), _ans(57), _ans(58), _ans(59), _ans(60)),
    1956: (_ans(55), _ans(56), _ans(57), _ans(58), _ans(59), _ans(60)),
    1957: (_ans(55), _ans(56), _ans(57), _ans(58), _ans(59), _ans(60, 4)),
    1958: (_ans(55), _ans(56), _ans(57), _ans(58), _ans(59, 4), _ans(60, 8)),
    1959: (_ans(55), _ans(56), _ans(57), _ans(58, 4), _ans(59, 8), _ans(61)),
    1960: (_ans(55), _ans(56), _ans(57, 4), _ans(58, 8), _ans(60), _ans(61, 4)),
    1961: (_ans(55), _ans(56, 4), _ans(57, 8), _ans(59), _ans(60, 4), _ans(61, 8)),
    1962: (_ans(55, 4), _ans(56, 8), _ans(58), _ans(59, 4), _ans(60, 8), _ans(62)),
    1963: (_ans(55, 8), _ans(57), _ans(58, 4), _ans(59, 8), _ans(61), _ans(62, 3)),
    1964: (_ans(56), _ans(57, 4), _ans(58, 8), _ans(60), _ans(61, 3), _ans(62, 6)),
    1965: (_ans(56, 4), _ans(57, 8), _ans(59), _ans(60, 3), _ans(61, 6), _ans(62, 9)),
    1966: (_ans(56, 8), _ans(58), _ans(59, 3), _ans(60, 6), _ans(61, 9), _ans(63)),
    1967: (_ans(57), _ans(58, 3), _ans(59, 6), _ans(60, 9), _ans(62), _ans(63, 3)),
    1968: (_ans(57, 3), _ans(58, 6), _ans(59, 9), _ans(61), _ans(62, 3), _ans(63, 6)),
    1969: (_ans(57, 6), _ans(58, 9), _ans(60), _ans(61, 3), _ans(62, 6), _ans(63, 9)),
    1970: (_ans(57, 9), _ans(59), _ans(60, 3), _ans(61, 6), _ans(62, 9), _ans(64)),
    1971: (_ans(58), _ans(59, 3), _ans(60, 6), _ans(61, 9), _ans(63), _ans(64)),
    1972: (_ans(58, 3), _ans(59, 6), _ans(60, 9), _ans(62), _ans(63), _ans(64)),
    1973: (_ans(58, 6), _ans(59, 9), _ans(61), _ans(62), _ans(63), _ans(64)),
    1974: (_ans(58, 9), _ans(60), _ans(61), _ans(62), _ans(63), _ans(64)),
    1975: (_ans(59), _ans(60), _ans(61), _ans(62), _ans(63), _ans(64)),
}


@pytest.mark.parametrize("generation", AGES)
def test_l_age_suit_les_annees_de_services_actifs(simulateur, generation):
    """L'agent entré à vingt ans, dont les services ont toutes les durées avant leur relèvement ou
    après : l'âge du tableau de la caisse, au premier et au dernier mois de sa génération."""
    for mois in (1, 12):
        lus = [_ouverture(simulateur, (generation, mois), (generation + 20, mois), services)[0]
               for services in SERVICES]
        assert lus == pytest.approx(AGES[generation]), mois


@pytest.mark.parametrize("generation, services, depart, age", [
    # Parti en 2024, en 2009, en 2007 : l'âge de la rédaction sous laquelle son droit s'ouvrira.
    (1965, 0, 59.0, _ans(62, 9)), (1970, 0, 54.0, 64), (1968, 17, 56.0, _ans(57, 3)),
    (1960, 0, 49.0, _ans(61, 4)), (1963, 0, 46.0, _ans(62, 3)), (1960, 8, 47.0, _ans(58, 8)),
])
def test_l_age_ne_depend_pas_de_la_date_demandee(simulateur, generation, services, depart, age):
    """« Soixante-deux ans et neuf mois pour les agents nés en 1965 » (article 45, V, 1°), à quelque
    âge que l'agent veuille partir."""
    lu, _ = _ouverture(simulateur, (generation, 1), (generation + 20, 1), services, depart=depart)
    assert lu == pytest.approx(age)


@pytest.mark.parametrize("insalubres, actifs, age", [
    # Dix ans insalubres valent les dix-sept ans actifs ; neuf comptent parmi les actifs, comme
    # les années dites actives qui s'y ajoutent.
    (10, 0, 57), (9, 0, 59.5), (9, 3, 58.25), (9, 8, 57), (5, 0, 62), (0, 0, 63.25),
])
def test_dix_ans_insalubres_valent_quinze_ans_actifs(simulateur, insalubres, actifs, age):
    """Né en 1967, entré en 1987 : trois, neuf, douze et quinze ans avant 2017."""
    lu, _ = _ouverture(simulateur, (1967, 1), (1987, 1), actifs, insalubres=insalubres)
    assert lu == pytest.approx(age)


# -- les durées de services, relevées de 2017 à 2022 ------------------------------

@pytest.mark.parametrize("entree, exigee", [
    # « Pour 15 ans totalisés en… 2016 au plus tard, 15 ans ; 2017, 15 ans et 4 mois ; […] 2022
    # et au-delà, 17 ans ». Entré en janvier, l'agent a ses quinze ans fin décembre.
    (2002, (15, 0)), (2003, (15, 4)), (2004, (15, 8)), (2005, (16, 0)), (2006, (16, 4)),
    (2007, (16, 8)), (2008, (17, 0)), (2009, (17, 0)),
])
def test_quinze_ans_montent_a_dix_sept_selon_l_annee_ou_ils_sont_faits(simulateur, entree, exigee):
    """Né en 1975 : cinquante-neuf ans avec la durée, soixante s'il lui manque un mois."""
    agent = (simulateur, (1975, 1), (entree, 1))
    duree = _ans(*exigee)
    assert _ouverture(*agent, duree)[0] == pytest.approx(59)
    assert _ouverture(*agent, duree - 1 / 12)[0] == pytest.approx(60)


@pytest.mark.parametrize("base, entree, annees, sans", [
    # Douze ans finis en 2019, treize ; neuf ans finis en 2020, dix et quatre mois ; six ans finis
    # en 2021, sept et huit mois ; trois ans finis en 2016, trois.
    (12, 2008, _ans(13), 61), (9, 2012, _ans(10, 4), 62), (6, 2016, _ans(7, 8), 63),
    (3, 2014, _ans(3), 64),
])
def test_les_autres_durees_montent_de_meme(simulateur, base, entree, annees, sans):
    """Né en 1980 : l'âge des sédentaires, soixante-quatre ans, abaissé d'un an par marche."""
    agent = (simulateur, (1980, 1), (entree, 1))
    assert _ouverture(*agent, annees)[0] == pytest.approx(sans - 1)
    assert _ouverture(*agent, annees - 1 / 12)[0] == pytest.approx(sans)


def test_le_service_national_compte_parmi_les_services_actifs(simulateur):
    """« Services effectifs actifs, insalubres et militaires » : un an d'appel et huit ans actifs en
    font neuf. Né en 1960, l'agent part à cinquante-sept ans et quatre mois, au lieu de
    cinquante-huit et huit mois."""
    agent = (simulateur, (1960, 1), (1980, 1), 8)
    assert _ouverture(*agent)[0] == pytest.approx(_ans(58, 8))
    appele = _ouverture(*agent, interruptions={1983: APPEL})
    assert appele[0] == pytest.approx(_ans(57, 4))


# -- la durée minimale de services --------------------------------------------------

@pytest.mark.parametrize("entree, actifs, age", [
    # Né en janvier 1965. Entré en 2004, il a quinze ans fin 2018, donc quinze et huit mois à
    # faire, le 31 août 2019 : cinquante-six ans et quatre mois.
    ((2004, 1), 40, _ans(56, 4)),
    # Entré en 2008 : quinze ans fin 2022, dix-sept fin 2024, à soixante ans.
    ((2008, 1), 40, _ans(60)), ((2008, 1), 14, _ans(60)), ((2008, 1), 0, _ans(62, 9)),
    # Entré en septembre 2010 : dix-sept ans fin août 2027, à soixante-deux ans et huit mois ;
    # entré en 2011, après l'âge des sédentaires.
    ((2010, 9), 40, _ans(62, 8)), ((2011, 1), 40, _ans(62, 9)),
])
def test_l_age_ne_s_abaisse_qu_avec_la_duree_minimale_de_services(simulateur, entree, actifs, age):
    lu, mois = _ouverture(simulateur, (1965, 1), entree, actifs)
    assert lu == pytest.approx(age)
    assert abs(mois.rang - DateMois(1965, 1).plus_mois(round(12 * age)).rang) <= 1


@pytest.mark.parametrize("sortie, actifs, age", [
    # Quinze ans fin 1999, et l'agent parti garde l'âge des services actifs ; un mois de moins, et
    # il a celui des sédentaires, quoi qu'il ait déclaré.
    ((2000, 1), 15, _ans(56, 4)), ((1999, 12), 40, _ans(62, 9)), ((1999, 12), None, _ans(62, 9)),
])
def test_l_agent_parti_garde_ce_que_ses_services_ouvrent(simulateur, sortie, actifs, age):
    """Entré en 1985, parti dans le privé : sa pension est « différée jusqu'à la réalisation d'une
    de ces conditions » (article 16, II)."""
    lu, _ = _ouverture(simulateur, (1965, 1), (1985, 1), actifs, sortie=sortie)
    assert lu == pytest.approx(age)


def test_les_conges_comptent_dans_la_duree_minimale(simulateur):
    """Quinze ans dont deux de maladie, puis le privé : la durée minimale compte « les périodes »
    de congé payé comme l'activité (annexe 3, article 1er ; circulaire n° 2025/02)."""
    malade = dict.fromkeys((1990, 1991), "maladie")
    lu, _ = _ouverture(simulateur, (1965, 1), (1985, 1), 15, sortie=(2000, 1),
                       interruptions=malade)
    assert lu == pytest.approx(_ans(56, 4))


def _au_releve(simulateur, annees) -> float:
    """L'âge où s'ouvre le droit de l'agent né en janvier 1965, sa carrière lue de ce relevé."""
    carriere = Carriere.depuis_releve(
        annee_naissance=1965, mois_naissance=1, jour_naissance=1, sexe="H", releve=annees,
        age_liquidation=63.0, macro=simulateur.macro)
    periode = simulateur.catalogue["ieg"].a_la_date(date_d_effet(carriere))
    return ouvrir.age_ouverture(simulateur.scenario_actuel, periode, carriere)


@pytest.mark.parametrize("trimestres, age", [(4, _ans(56, 4)), (2, _ans(62, 9))])
def test_l_annee_d_un_releve_ne_compte_que_ses_trimestres(simulateur, trimestres, age):
    """Entré en 1987, parti dans le privé fin 2001 : quinze ans de services, ou quatorze et demi si le
    relevé ne porte que deux trimestres à l'année d'entrée."""
    annees = [LigneRelevee(1987, IEG, 20000.0, trimestres),
              *(LigneRelevee(annee, IEG if annee < 2002 else PRIVE, 20000.0, 4)
                for annee in range(1988, 2028))]
    assert _au_releve(simulateur, annees) == pytest.approx(age)


def test_un_trimestre_dans_le_prive_ne_retire_pas_l_invalidite_aux_ieg(simulateur):
    """Trois trimestres aux IEG et un dans le privé en 1999, invalide des IEG depuis 2000 : le relevé
    ne dit pas l'ordre des mois, et le plus long l'emporte."""
    annees = [*(LigneRelevee(annee, IEG, 20000.0, 4) for annee in range(1990, 1999)),
              LigneRelevee(1999, IEG, 20000.0, 3), LigneRelevee(1999, PRIVE, 5000.0, 1),
              *(LigneRelevee(annee, IEG, 20000.0, 4, "invalidite") for annee in range(2000, 2028))]
    assert _au_releve(simulateur, annees) == pytest.approx(_ans(56, 4))


def _invalide_depuis(annee, malade_depuis=None):
    """La carrière qui finit en invalidité à partir de cette année, après une longue maladie ou non."""
    return {"interruptions": dict.fromkeys(range(malade_depuis or annee, annee), "maladie")
            | dict.fromkeys(range(annee, 2035), "invalidite")}


@pytest.mark.parametrize("actifs, age", [
    # Dix ans actifs, tout son emploi, et l'invalidité après eux : quinze ans fin 2004.
    (10, _ans(56, 4)), (None, _ans(56, 4)),
    # Cinq ans actifs, puis de bureau : ces cinq ans n'abaissent l'âge que d'un an.
    (5, _ans(61, 6)), (0, _ans(62)),
])
def test_l_invalide_garde_le_classement_de_son_dernier_emploi(simulateur, actifs, age):
    """« L'agent placé en position d'invalidité conserve le bénéfice du classement […] de l'emploi
    qu'il occupait avant sa mise en invalidité uniquement pour la détermination de l'âge d'ouverture
    des droits » (article 37) ; « par référence au dernier emploi occupé » (CNIEG, circulaire
    n° 2024/05, § 5.1). Entré en 1990, invalide depuis 2000."""
    lu, _ = _ouverture(simulateur, (1965, 1), (1990, 1), actifs, **_invalide_depuis(2000))
    assert lu == pytest.approx(age)


@pytest.mark.parametrize("entree, actifs, options", [
    # L'invalidité suit la longue maladie (article 31, c), qui n'est pas un emploi.
    ((1990, 1), 10, _invalide_depuis(2003, malade_depuis=2000)),
    # Sa pension dite par sa seule date, en janvier ou en juillet 2000.
    ((1990, 1), 10, {"invalide": 35.0}), ((1990, 1), 10.5, {"invalide": 35.5}),
    # Neuf ans et neuf mois d'emploi, dits en années rondes.
    ((1990, 4), 9, _invalide_depuis(2000)),
])
def test_le_dernier_emploi_de_l_invalide_se_lit_avant_sa_maladie(
        simulateur, entree, actifs, options):
    lu, _ = _ouverture(simulateur, (1965, 1), entree, actifs, **options)
    assert lu == pytest.approx(_ans(56, 4))


@pytest.mark.parametrize("actifs, options", [
    (0, _invalide_depuis(1991)), (0, {"invalide": 26.0}), (8, _invalide_depuis(2000)),
])
def test_un_dernier_emploi_de_bureau_ne_classe_pas_l_invalidite(simulateur, actifs, options):
    """Entré en 1990 : aucun service actif, même en un an d'emploi, ou huit ans sur dix, qui en
    abaissent l'âge de deux."""
    lu, _ = _ouverture(simulateur, (1965, 1), (1990, 1), actifs, **options)
    assert lu == pytest.approx(_ans(60, 3) if actifs else 62)


def test_monsieur_c_invalide_a_sa_pension_a_cinquante_cinq_ans(simulateur):
    """« Monsieur C, né le 15 novembre 1958 et appartenant à la catégorie des services actifs,
    bénéficie d'une pension d'invalidité […] La CNIEG transforme donc sa pension d'invalidité en
    pension vieillesse au 1er décembre 2013 », à 55 ans (cnieg.fr, « Retraite après une pension
    d'invalidité »). Le test le fait entrer en 1980, invalide depuis 1990."""
    assert _ouverture(simulateur, (1958, 11), (1980, 1), None, jour=15,
                      **_invalide_depuis(1990)) == (55, DateMois(2013, 11))


@pytest.mark.parametrize("generation, invalide, age", [
    (1963, 50.0, 62), (1965, 50.0, 62), (1972, 50.0, 62), (1965, 62.5, _ans(62, 6)),
    (1965, None, _ans(62, 9)), (1972, None, 64),
])
def test_depuis_2025_l_invalide_part_a_soixante_deux_ans(simulateur, generation, invalide, age):
    """« L'âge mentionné à l'article L. 161-17-2 […] abaissé de deux années » pour le « bénéficiaire
    de la pension d'invalidité mentionnée à l'article 31 » (article 16, I, 7° bis) ; « fixé à 62 ans,
    quelle qu'en soit la catégorie » (CNIEG, circulaire n° 2024/05, § 5.1). Un agent de bureau."""
    lu, _ = _ouverture(simulateur, (generation, 1), (generation + 25, 1), 0, invalide=invalide)
    assert lu == pytest.approx(age)


@pytest.mark.parametrize("reprise, age", [(2001, _ans(56, 4)), (2002, _ans(62, 9))])
def test_qui_a_cesse_depuis_un_an_n_est_plus_l_invalide_des_ieg(simulateur, reprise, age):
    """Entré en 1990, dix ans actifs, sans activité depuis 2000, puis invalide : le régime lui garde
    ses droits un an (CNIEG, circulaire n° 2024/05, § 1) ; ensuite, cette invalidité n'est ni de ses
    services ni à leur classement, et dix ans n'ouvrent que l'âge des sédentaires."""
    lu, _ = _ouverture(simulateur, (1965, 1), (1990, 1), 10, interruptions=dict.fromkeys(
        range(2000, reprise), "sans_activite") | dict.fromkeys(range(reprise, 2035), "invalidite"))
    assert lu == pytest.approx(age)


def test_qui_devient_invalide_apres_les_ieg_garde_l_age_des_sedentaires(simulateur):
    """Parti dans le privé à quarante-cinq ans, invalide à cinquante : la pension d'invalidité n'est
    pas celle « mentionnée à l'article 31 »."""
    lu, _ = _ouverture(simulateur, (1965, 1), (1990, 1), 0, sortie=(2010, 1), invalide=50.0)
    assert lu == pytest.approx(_ans(62, 9))


def test_sans_reponse_l_agent_a_l_age_des_services_actifs(simulateur):
    """Dix-sept ans présumés, ou tous les siens : ni l'âge ni le mois ne changent."""
    assert _ouverture(simulateur, (1965, 1), (1987, 1)) == (
        pytest.approx(_ans(56, 4)), DateMois(2021, 5))


def test_sans_le_classement_l_age_est_celui_des_sedentaires(simulateur):
    """Le coût des avantages retire aux fiches le classement de l'emploi : l'agent n'a plus que
    l'âge des sédentaires."""
    carriere, _ = _agent(simulateur, (1965, 1), (1987, 1), 17)
    ages, refus = pont.droit({nom: ("ouvrir.age_ouverture_droit", moteur, carriere) for nom, moteur in (
        ("avec", pont.MOTEUR), ("sans", pont.MOTEUR.neutralisant("categorie_active")))})
    assert refus == {}
    assert (ages["avec"], ages["sans"]) == (pytest.approx(_ans(56, 4)), pytest.approx(_ans(62, 9)))


# -- la durée d'assurance requise -----------------------------------------------------

#: « Tableau des durées d'assurance » : l'anticipation, puis, à qui ouvre son droit depuis 2025,
#: les trimestres des générations 1964 à 1973.
DUREES_DE_2025 = {
    17: dict.fromkeys((1968, 1969, 1970), 170) | dict.fromkeys((1971, 1972), 171) | {1973: 172},
    14: dict.fromkeys((1967, 1968, 1969), 170) | dict.fromkeys((1970, 1971), 171)
        | dict.fromkeys((1972, 1973), 172),
    11: dict.fromkeys((1966, 1967, 1968), 170) | dict.fromkeys((1969, 1970), 171)
        | dict.fromkeys((1971, 1972, 1973), 172),
    8: dict.fromkeys((1965, 1966, 1967), 170) | dict.fromkeys((1968, 1969), 171)
        | dict.fromkeys((1970, 1971, 1972, 1973), 172),
    5: dict.fromkeys((1964, 1965, 1966), 170) | dict.fromkeys((1967, 1968), 171)
        | dict.fromkeys((1969, 1970, 1971, 1972, 1973), 172),
    # Article 45, I : 169 pour 1963, 170 pour 1964 et 1965, 171 pour 1966 et 1967, 172 ensuite.
    0: {1963: 169, 1964: 170, 1965: 170, 1966: 171, 1967: 171}
        | dict.fromkeys((1968, 1969, 1970, 1973), 172),
}


@pytest.mark.parametrize("services", DUREES_DE_2025)
def test_depuis_2025_la_duree_requise_suit_l_anticipation(simulateur, services):
    lues = {generation: _duree(simulateur, (generation, 1), (generation + 20, 1), services)
            for generation in DUREES_DE_2025[services]}
    assert lues == DUREES_DE_2025[services]


@pytest.mark.parametrize("naissance, services, duree", [
    # Droit ouvert à soixante ans ou après, avant 2025 : la génération de l'agent (circulaire
    # n° 2024/15, § 3.1) — 164 trimestres de juillet 1956 à juin 1957, 165 jusqu'en juin 1958, 166
    # jusqu'en juin 1959, 167 jusqu'en 1960, 168 de 1961 à 1963.
    ((1956, 12), 0, 164), ((1957, 5), 0, 164), ((1957, 7), 0, 165), ((1958, 2), 0, 165),
    ((1958, 7), 0, 166), ((1959, 3), 0, 166), ((1959, 7), 0, 167), ((1960, 12), 0, 167),
    ((1961, 2), 0, 168), ((1962, 4), 0, 168), ((1962, 1), 5, 168),
    # Avant soixante ans, le mois où il s'ouvre : 58 ans et 8 mois en septembre 2018, 166 ;
    # 58 ans et 4 mois en juin 2021, 168 ; 59 ans en septembre 2020, 167.
    ((1960, 1), 8, 166), ((1963, 2), 11, 168), ((1961, 9), 8, 167),
])
def test_avant_2025_la_duree_requise_se_lit_a_soixante_ans_ou_plus_tot(simulateur, naissance,
                                                                       services, duree):
    annee, mois = naissance
    assert _duree(simulateur, naissance, (annee + 20, mois), services) == duree


# -- l'âge où la décote s'annule --------------------------------------------------------

@pytest.mark.parametrize("generation, services, age", [
    # Droit ouvert avant 2025 : l'âge minimum et cinq ans, avant les trimestres de l'année.
    (1962, 17, _ans(60, 4)), (1962, 14, _ans(61, 8)), (1962, 0, 67), (1961, 0, _ans(66, 8)),
    # Depuis 2025, « Jusqu'à 1974, anticipation 5 ans, 62 ans », 63 pour quatre, 64 pour trois, 65
    # pour deux, 66 pour un, 67 pour le sédentaire ; ensuite l'âge minimum et trois ans, les mêmes.
    (1968, 17, 62), (1975, 17, 62), (1968, 14, 63), (1976, 14, 63), (1967, 11, 64),
    (1969, 8, 65), (1968, 5, 66), (1969, 0, 67), (1971, 0, 67),
])
def test_l_age_de_reference_de_la_decote_suit_l_age_d_ouverture(simulateur, generation, services,
                                                                age):
    lu = _reference(simulateur, (generation, 1), (generation + 20, 1), services)
    assert lu == pytest.approx(age)


@pytest.mark.parametrize("naissance, entree, ouverture, reference", [
    # Entré en juillet 2007, il a quinze ans en juin 2022, donc dix-sept à faire, en juin 2024 :
    # cinquante-neuf ans et six mois, et cinq ans de plus.
    ((1965, 1), (2007, 7), _ans(59, 6), _ans(64, 6)),
    # Dix-sept ans fin 2035 et fin 2037, à soixante-deux ans : le né avant 1975 garde les
    # soixante-deux ans de son anticipation, l'autre en a trois de plus.
    ((1974, 1), (2019, 1), 62, 62), ((1976, 1), (2021, 1), 62, 65),
])
def test_l_age_minimum_est_celui_ou_les_conditions_sont_reunies(simulateur, naissance, entree,
                                                                ouverture, reference):
    """« L'âge au plus tôt auquel l'assuré peut obtenir la liquidation de sa retraite » (circulaire
    n° 2024/15, § 1)."""
    agent = (simulateur, naissance, entree, 40)
    assert _ouverture(*agent)[0] == pytest.approx(ouverture)
    assert _reference(*agent) == pytest.approx(reference)


# -- avant juillet 2008 --------------------------------------------------------------------

def test_des_1946_l_agent_de_bureau_part_a_soixante_ans(simulateur):
    """« 55 ans d'âge, s'il appartient aux services insalubres ou actifs, 60 ans d'âge, s'il
    appartient aux services sédentaires » (annexe 3, article 3, rédaction de 1946)."""
    for actifs, age in ((15, 55), (0, 60)):
        assert _ouverture(simulateur, (1940, 1), (1962, 1), actifs, depart=60.0)[0] == age


@pytest.mark.parametrize("naissance, actifs, age, mois", [
    # Cinquante-sept ans en 1967, sans la circulaire : son droit l'attend, sa pension le mois d'après.
    ((1910, 1), 9, _ans(58, 7), (1968, 7)), ((1912, 1), 9, 57, (1969, 1)),
    # Soixante ans avant elle ; et quinze ans de services actifs, l'âge de l'annexe.
    ((1908, 1), 9, 60, (1968, 1)), ((1910, 1), 15, 55, (1965, 1)),
])
def test_l_abaissement_d_un_an_pour_trois_ans_actifs_date_de_1968(simulateur, naissance, actifs, age,
                                                                 mois):
    """« Possibilité d'anticipation d'un an par tranche de 3 années de services actifs (circulaire
    N. 68-61 du 15 juillet 1968) » (statut annoté des CMCAS, 2007, note 56)."""
    assert _ouverture(simulateur, naissance, (1932, 1), actifs, depart=62.0) == (
        pytest.approx(age), DateMois(*mois))


@pytest.mark.parametrize("sortie, ouverture, duree", [
    ((1985, 1), DateMois(2006, 3), 150),
    # Dix ans : rien avant la réforme, « une durée minimale d'affiliation d'un an » depuis (annexe
    # 3, article 1er), et ses « 151 trimestres » (article 45, I).
    ((1980, 1), DateMois(2008, 7), 151),
])
def test_avant_2008_le_droit_demande_quinze_ans_de_services(simulateur, sortie, ouverture, duree):
    """« Pour avoir droit aux prestations : pension proportionnelle, l'agent doit totaliser quinze
    ans de service » (annexe 3, article 3, § 2, rédaction de 1946). Né en mars 1946, entré en 1970,
    parti dans le privé, soixante ans en mars 2006."""
    agent = (simulateur, (1946, 3), (1970, 1), 0)
    options = {"sortie": sortie, "depart": 63.0}
    assert _ouverture(*agent, **options)[1] == ouverture
    assert _duree(*agent, **options) == duree


def test_le_conge_d_apres_le_depart_ne_fait_pas_les_quinze_ans(simulateur):
    """Le même, quatorze ans aux IEG, trois sans activité, puis une année de maladie que la saisie
    laisse à son dernier statut : il avait quitté le régime, et son droit attend juillet 2008."""
    agent = (simulateur, (1946, 3), (1970, 1), 0)
    options = {"sortie": (1988, 1), "depart": 63.0, "interruptions": {
        1984: "sans_activite", 1985: "sans_activite", 1986: "sans_activite", 1987: "maladie"}}
    assert _ouverture(*agent, **options)[1] == DateMois(2008, 7)


def test_avant_2008_le_service_national_ne_compte_pas_parmi_les_services_actifs(simulateur):
    """« Au moins 15 années de services effectifs civils dans un emploi classé dans la catégorie
    actif » (circulaire PERS 70 du 21 mai 1952, citée par la Cour de cassation, 9 mars 2016,
    n° 14-25.840) : l'annexe de 1946 ne tient l'appel pour actif que « pour le décompte des
    prestations » (article 1er, § 4). Né en 1950, quatorze ans et un an d'appel : cinquante-six
    ans, en 2006, au lieu de cinquante-cinq, qu'il parte avant la réforme ou après."""
    agent = (simulateur, (1950, 1), (1972, 1), 14)
    for depart in (57.0, 59.0):
        assert _ouverture(*agent, depart=depart, interruptions={1974: APPEL}) == (
            56, DateMois(2006, 1))


def test_le_droit_que_la_reforme_de_2008_ouvre_ne_la_precede_pas(simulateur):
    """Le décret n° 2008-627 « entre en vigueur le 1er juillet 2008 ». Né en juin 1949, deux ans
    actifs et un an d'appel : cinquante-neuf ans en juin 2008, que seule la réforme ouvre. L'agent
    part le 1er juillet, et doit les « 151 trimestres » de qui remplit les conditions « entre le 1er
    juillet et le 31 décembre 2008 » (article 45, I)."""
    agent = (simulateur, (1949, 6), (1971, 1), 2)
    # À tout premier du mois, le né le 15 a un mois de moins que le né le 1er.
    for jour, age in ((1, _ans(59, 1)), (15, 59)):
        options = {"depart": 59.5, "interruptions": {1974: APPEL}, "jour": jour}
        assert _ouverture(*agent, **options) == (pytest.approx(age), DateMois(2008, 7))
        assert _duree(*agent, **options) == 151


@pytest.mark.parametrize("actifs, insalubres, interruptions, fin", [
    (15, None, None, DateMois(1995, 1)), (0, None, None, DateMois(2000, 1)),
    # Quatorze ans de services actifs, que l'année d'appel ne complète pas.
    (14, None, {1964: APPEL}, DateMois(2000, 1)),
    # « 55 ans d'âge, s'il appartient aux services insalubres ou actifs » : dix ans insalubres.
    (0, 10, None, DateMois(1995, 1)), (0, 9, None, DateMois(2000, 1)),
])
def test_l_agent_de_bureau_n_est_admis_d_office_qu_a_soixante_ans(simulateur, actifs, insalubres,
                                                                  interruptions, fin):
    """Le décret n° 54-50 (article 2) met d'office à la retraite l'agent qui a l'âge de sa pension
    d'ancienneté et vingt-cinq ans de services ; la lettre d'EDF du 17 janvier 2006 y met quinze ans
    de services actifs (Cour de cassation, 9 mars 2016, n° 14-25.840). Parti à soixante-deux ans."""
    carriere, _ = _agent(simulateur, (1940, 1), (1962, 1), actifs, insalubres=insalubres,
                         depart=62.0, interruptions=interruptions)
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere)
                   .pensions_par_regime if p.regime == "ieg")
    assert pension.date_effet == f"{fin.annee}-{fin.mois:02d}-01"
