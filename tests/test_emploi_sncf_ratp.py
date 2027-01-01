"""L'emploi de l'agent de la SNCF et de la RATP, que son statut déclare.

À la SNCF, l'âge de cinquante à cinquante-quatre ans est celui de la conduite des trains ; les autres
agents partent de cinquante-cinq à cinquante-neuf ans (décret n° 2008-639, article 1er, I). À la RATP,
trois emplois : cinquante à cinquante-quatre ans au tableau B, cinquante-cinq à cinquante-neuf au
tableau A, après vingt-cinq ans de services, puis vingt-sept ; soixante à soixante-quatre ans aux
sédentaires (décret n° 2008-637, articles 2 et 6). Qui en a changé part entre les deux : l'âge des
sédentaires, moins dix vingt-septièmes de ses années au tableau B et cinq vingt-septièmes de celles au
tableau A, après trente-deux ans de services, moins cinq vingt-septièmes des unes et des autres
(article 8 ; deux cinquièmes, un cinquième et trente ans avant la réforme de 2011). Depuis septembre
2023, de même à qui a quitté un seul de ces tableaux avant ses vingt-sept ans. À qui en a changé, la
caisse n'étale la réforme de 2023 que d'un trimestre par an, de 2025 à 2031 : une dérogation des
ministères, que le décret n'écrit pas (CRP RATP, lettre aux actifs n° 13).

Les attendus sont calculés à la main sur les décrets et sur cette lettre. Un seul vient de la caisse,
l'exemple de Régis, de sa lettre n° 14, qui montre comment elle compte les services de qui l'a quittée.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle import Parametres
from retraite_notionnelle.calendrier import DateMois, date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import rendre

from facade import Carriere, ConstructeurCompte, Simulateur, limite_age, ouvrir

PRIVE = "salarie_prive_non_cadre"
CONDUITE, AUTRE = "agent_sncf_conduite", "agent_sncf"
TABLEAU_B, TABLEAU_A, SEDENTAIRE = "agent_ratp", "agent_ratp_tableau_a", "agent_ratp_sedentaire"


def _ans(ans: int, mois: int = 0):
    # Les tables écrivent cinquante et un ans et quatre mois 51,33.
    return pytest.approx(ans + mois / 12, abs=0.01)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _agent(simulateur, naissance, *emplois, depart=(2040, 1), sexe="H", enfants=(), **options):
    """L'agent né ce mois-là, qui prend ces emplois ces mois-là, parti à la retraite ce mois-là, et la
    période de la pension que lui sert l'entreprise."""
    ne = DateMois(*naissance)

    def age(date):
        return (DateMois(*date).rang - ne.rang) / 12

    carriere = Carriere.depuis_parcours(
        annee_naissance=ne.annee, mois_naissance=ne.mois, jour_naissance=1, sexe=sexe,
        age_liquidation=age(depart), macro=simulateur.macro,
        metiers=[Metier(statut, age(debut)) for statut, debut in emplois],
        nombre_enfants=len(enfants), naissances_enfants=tuple(enfants), **options)
    regime = "sncf" if any("sncf" in statut for statut, _ in emplois) else "ratp"
    return carriere, simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))


def _ouverture(simulateur, *agent, **options) -> tuple[float, DateMois]:
    """L'âge où le droit s'ouvre, et le mois où ses conditions sont réunies."""
    carriere, periode = _agent(simulateur, *agent, **options)
    moteur = simulateur.scenario_actuel
    return (ouvrir.age_ouverture(moteur, periode, carriere),
            DateMois.depuis_rang(ouvrir.mois_ouverture_des_droits(moteur, periode, carriere)))


def _parametres(simulateur, *agent, **options) -> tuple[int, float]:
    """La durée requise, et l'âge de référence de la décote avant les trimestres que l'année en
    retranche."""
    carriere, periode = _agent(simulateur, *agent, **options)
    moteur = simulateur.scenario_actuel
    return (ouvrir.duree_requise(moteur, periode, carriere)[0],
            ouvrir.age_taux_plein(moteur, periode, carriere))


# --- Un seul emploi ---------------------------------------------------------------------------


@pytest.mark.parametrize("statut, naissance, entree, age, mois", [
    # Hors conduite, un an de services suffit : cinquante-cinq ans, puis cinquante-neuf pour 1975.
    (AUTRE, (1960, 1), (1985, 1), _ans(55), (2015, 1)),
    (AUTRE, (1970, 1), (1995, 1), _ans(57, 9), (2027, 10)),
    (AUTRE, (1980, 1), (2010, 1), _ans(59), (2039, 1)),
    (CONDUITE, (1970, 1), (1995, 1), _ans(51, 4), (2021, 5)),
    (TABLEAU_B, (1970, 1), (1995, 1), _ans(51, 4), (2021, 5)),
    # Le tableau A : vingt-cinq ans de services, faits fin 2014 ; vingt-six, faits fin 2020.
    (TABLEAU_A, (1955, 1), (1980, 1), _ans(55), (2010, 1)),
    (TABLEAU_A, (1965, 1), (1990, 1), _ans(56, 4), (2021, 5)),
    (TABLEAU_A, (1970, 1), (1995, 1), _ans(57, 9), (2027, 10)),
    # Vingt-sept ans, faits fin 2036 : à soixante-deux ans, avant l'âge des sédentaires.
    (TABLEAU_A, (1975, 1), (2010, 1), _ans(62), (2036, 12)),
    (SEDENTAIRE, (1955, 1), (1980, 1), _ans(60), (2015, 1)),
    (SEDENTAIRE, (1961, 1), (1986, 1), _ans(61, 8), (2022, 9)),
    (SEDENTAIRE, (1970, 1), (2005, 1), _ans(64), (2034, 1)),
])
def test_chaque_emploi_a_son_age(simulateur, statut, naissance, entree, age, mois):
    assert _ouverture(simulateur, naissance, (statut, entree)) == (age, DateMois(*mois))


@pytest.mark.parametrize("statut, naissance, entree, fin, age, mois", [
    # Vingt ans au tableau A : trois ans, huit mois et treize jours de moins que soixante-quatre ans.
    (TABLEAU_A, (1970, 1), (1995, 1), (2015, 1), _ans(60, 4), (2030, 4)),
    # Vingt-quatre ans au tableau B : soixante-deux ans, moins huit ans, dix mois et vingt jours, atteints
    # en février 2021 ; la rédaction du 1er septembre 2023 l'ouvre ce jour-là.
    (TABLEAU_B, (1968, 1), (1994, 1), (2018, 1), _ans(55, 8), (2023, 9)),
    # L'âge des sédentaires vient avant elle.
    (TABLEAU_B, (1961, 1), (1986, 1), (2006, 1), _ans(61, 8), (2022, 9)),
])
def test_parti_avant_ses_annees_a_un_seul_tableau(simulateur, statut, naissance, entree, fin, age, mois):
    """L'article 8 va depuis septembre 2023 à qui a « occupé des emplois de deuxième catégorie figurant aux
    tableaux A et B » ; il fallait avant des emplois « de catégorie différente »."""
    assert _ouverture(simulateur, naissance, (statut, entree), (PRIVE, fin)) == (age, DateMois(*mois))


@pytest.mark.parametrize("statut, naissance, entree, duree, reference", [
    # Né en 1970, hors conduite : la table de sa génération (SNCF, article 35, I, 1°).
    (AUTRE, (1970, 1), (1995, 1), 170, _ans(62)),
    # Ouvert avant soixante ans, en 2027 : 170 trimestres (RATP, article 23-1) ; la décote s'annule cinq
    # ans après l'âge d'avant la réforme de 2023 (article 51-1, VII, 2°).
    (TABLEAU_A, (1970, 1), (1995, 1), 170, _ans(62)),
    (TABLEAU_A, (1965, 1), (1990, 1), 168, _ans(61, 4)),
    (SEDENTAIRE, (1970, 1), (1995, 1), 172, _ans(67)),
])
def test_la_duree_et_la_decote_suivent_l_emploi(simulateur, statut, naissance, entree, duree,
                                                reference):
    assert _parametres(simulateur, naissance, (statut, entree)) == (duree, reference)


@pytest.mark.parametrize("statut, duree", [(SEDENTAIRE, 172), (TABLEAU_A, 170)])
def test_la_duree_d_avant_soixante_ans_ne_va_pas_au_sedentaire(simulateur, statut, duree):
    """Elle va aux agents « qui remplissent les conditions de liquidation d'une pension avant l'âge de
    soixante ans » (RATP, article 23-1) : né en 1975, le tableau A les remplit à cinquante-neuf ans, le
    sédentaire à soixante-quatre, même quand le calcul arrête sa carrière en 2026, pour les droits que la
    réforme proposée convertit."""
    assert _parametres(simulateur, (1975, 1), (statut, (2000, 1)), depart=(2026, 1))[0] == duree


# --- Plusieurs emplois à la SNCF --------------------------------------------------------------


@pytest.mark.parametrize("emplois, age, mois", [
    # « S'il remplit des fonctions d'agent de conduite » à cinquante et un ans et quatre mois.
    ([(AUTRE, (1995, 1)), (CONDUITE, (2010, 1))], _ans(51, 4), (2021, 5)),
    # Ou s'il en a quinze ans, faits avant 2017.
    ([(CONDUITE, (1992, 1)), (AUTRE, (2008, 1))], _ans(51, 4), (2021, 5)),
    ([(AUTRE, (1990, 1)), (CONDUITE, (1992, 1)), (AUTRE, (2008, 1))], _ans(51, 4), (2021, 5)),
    # Dix ans, et n'y est plus : l'âge de tous les autres.
    ([(CONDUITE, (1995, 1)), (AUTRE, (2005, 1))], _ans(57, 9), (2027, 10)),
    # Il prend la conduite après l'âge : son droit s'ouvre ce mois-là.
    ([(AUTRE, (1995, 1)), (CONDUITE, (2023, 1))], _ans(53, 1), (2023, 1)),
])
def test_l_agent_de_la_sncf_qui_a_change_d_emploi(simulateur, emplois, age, mois):
    assert _ouverture(simulateur, (1970, 1), *emplois) == (age, DateMois(*mois))


@pytest.mark.parametrize("congee, age", [
    # Le congé de maladie compte à l'emploi qu'il interrompt : la quinzième année de conduite.
    ({2009: "maladie"}, _ans(51, 4)),
    # Pris à l'autre emploi, il n'en fait pas une.
    ({2010: "maladie"}, _ans(57, 9)),
])
def test_un_conge_compte_a_l_emploi_ou_il_est_pris(simulateur, congee, age):
    """Né en janvier 1970, il conduit de 1995 à 2009, l'année 2009 malade ou non ; ou jusqu'à la fin de
    2008, et tombe malade en 2010, à son nouveau poste."""
    fin = (2010, 1) if 2009 in congee else (2009, 1)
    assert _ouverture(simulateur, (1970, 1), (CONDUITE, (1995, 1)), (AUTRE, fin),
                      interruptions=congee)[0] == age


@pytest.mark.parametrize("naissance, emplois, depart, effet", [
    # Aux trains deux ans, et parti à cinquante-deux ans et demi : à cinquante-trois et demi, il ne conduit
    # plus ; cinquante-neuf ans, comme tous les autres.
    ((1979, 1), [(AUTRE, (2004, 1)), (CONDUITE, (2029, 7))], (2031, 7), "2038-01-01"),
    # Quinze ans au tableau B, puis sédentaire : parti avant décembre 2026, il perd la dérogation, et
    # attend cinquante-huit ans et demi.
    ((1970, 1), [(TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1))], (2026, 6), "2028-07-01"),
])
def test_la_pension_attendue_est_celle_de_qui_a_quitte_son_emploi(simulateur, naissance, emplois, depart,
                                                                  effet):
    """D'abord danseur à l'Opéra, qui le pensionne dès son départ ; l'entreprise, quand il en a l'âge."""
    annee, mois = naissance
    carriere, _ = _agent(simulateur, naissance, ("personnel_opera", (annee + 20, mois)), *emplois,
                         depart=depart)
    assert [str(pension.date_effet) for pension
            in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
            if pension.regime in ("sncf", "ratp")] == [effet]


# --- Plusieurs emplois à la RATP ----------------------------------------------------------------


REGIS = ((TABLEAU_B, (1999, 3)), (SEDENTAIRE, (2011, 8)), (TABLEAU_A, (2018, 5)))


@pytest.mark.exterieure("CRP RATP, lettre aux actifs n° 14")
def test_regis_l_exemple_de_la_caisse(simulateur):
    """Né en avril 1974, entré en mars 1999 : douze ans et cinq mois au tableau B, six ans et neuf mois
    sédentaire, puis le tableau A. S'il quitte l'entreprise le 1er septembre 2025, la caisse lui ouvre son
    droit le 22 avril 2032, sans attendre les vingt-huit ans et quatre mois de services qu'il n'y fera pas
    (CRP RATP, lettre aux actifs n° 14). S'il y reste, elle le lui ouvre le 9 avril 2031, au simulateur de
    son site, qui « n'affichera pas » la dérogation : avec elle, juillet 2029 et quinze mois."""
    assert _ouverture(simulateur, (1974, 4), *REGIS, (PRIVE, (2025, 9))) == (
        _ans(58, 1), DateMois(2032, 4))
    assert _ouverture(simulateur, (1974, 4), *REGIS) == (_ans(56, 7), DateMois(2030, 10))


@pytest.mark.parametrize("naissance, emplois, age, mois", [
    # Quinze ans au tableau B : cinq ans, six mois et vingt jours de moins que soixante-quatre ans ; né en
    # 1976, son droit d'avant la réforme de 2023 s'ouvrait en 2032, passé la dérogation.
    ((1976, 1), [(TABLEAU_B, (2001, 1)), (SEDENTAIRE, (2016, 1))], _ans(58, 6), (2034, 6)),
    # Dix-huit ans au tableau A : trois ans et quatre mois, au jour près.
    ((1974, 1), [(TABLEAU_A, (1999, 1)), (SEDENTAIRE, (2017, 1))], _ans(60, 8), (2034, 9)),
    # Parti après vingt-trois ans : la même date, comme s'il était resté.
    ((1976, 1), [(TABLEAU_B, (2001, 1)), (SEDENTAIRE, (2016, 1)), (PRIVE, (2024, 1))], _ans(58, 6),
     (2034, 6)),
    # Parti fin 2014 avec vingt-sept ans, dont dix-sept au tableau B : resté, il en aurait eu trente en
    # 2017, et il lui en faut trente et quatre mois, moins cinq dix-sept vingt-septièmes : mars 2015.
    ((1960, 1), [(SEDENTAIRE, (1988, 1)), (TABLEAU_B, (1998, 1)), (PRIVE, (2015, 1))], _ans(55, 3),
     (2015, 3)),
    # Parti après six ans, dont trois au tableau B : trente et un ans, cinq mois et dix jours depuis son
    # entrée, qu'il aurait faits en juin 2036, passé soixante-quatre ans.
    ((1970, 1), [(TABLEAU_B, (2005, 1)), (SEDENTAIRE, (2008, 1)), (PRIVE, (2011, 1))], _ans(64),
     (2034, 1)),
    # Le tableau B depuis janvier 2000 : le droit attend ses services, trente et un ans moins cinq
    # vingt-septièmes de dix-sept ans et neuf mois, en septembre 2017.
    ((1960, 1), [(SEDENTAIRE, (1990, 1)), (TABLEAU_B, (2000, 1))], _ans(57, 9), (2017, 9)),
    # Avant 2011 : deux cinquièmes de dix ans, et vingt-huit ans de services.
    ((1953, 1), [(TABLEAU_B, (1980, 1)), (SEDENTAIRE, (1990, 1))], _ans(56), (2009, 1)),
    ((1953, 1), [(TABLEAU_B, (1983, 1)), (SEDENTAIRE, (1993, 1))], _ans(58), (2010, 12)),
    # Vingt-deux ans au tableau B, dix au tableau A : jamais moins que l'âge du tableau B.
    ((1959, 1), [(TABLEAU_B, (1977, 1)), (TABLEAU_A, (1999, 1))], _ans(50), (2009, 1)),
    # Vingt-cinq ans au tableau B : c'est l'âge du tableau B, quel que soit l'emploi d'après.
    ((1970, 1), [(TABLEAU_B, (1991, 1)), (SEDENTAIRE, (2016, 1))], _ans(51, 4), (2021, 5)),
])
def test_l_agent_de_la_ratp_qui_a_change_d_emploi(simulateur, naissance, emplois, age, mois):
    assert _ouverture(simulateur, naissance, *emplois) == (age, DateMois(*mois))


@pytest.mark.parametrize("naissance, emplois, age, mois", [
    # Le tableau B de 1995 à 2009, puis un emploi sédentaire : cinquante-six ans, cinq mois et dix jours en
    # juin 2026, et six mois ; il attendait juin 2028, deux ans de plus.
    ((1970, 1), [(TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1))], _ans(57), (2026, 12)),
    # Le même un an plus tôt, trois mois ; cinq ans plus tard, vingt et un, au lieu de vingt-quatre.
    ((1969, 1), [(TABLEAU_B, (1994, 1)), (SEDENTAIRE, (2009, 1))], _ans(56, 9), (2025, 9)),
    ((1975, 1), [(TABLEAU_B, (2000, 1)), (SEDENTAIRE, (2015, 1))], _ans(58, 3), (2033, 3)),
    # Le tableau A : cinquante-huit ans et huit mois le 1er septembre 2028, et un an.
    ((1970, 1), [(TABLEAU_A, (1995, 1)), (SEDENTAIRE, (2013, 1))], _ans(59, 8), (2029, 9)),
    # Sédentaire, puis au tableau B jusqu'au bout : juillet 2025, et trois mois ; sa vingt-septième année
    # au tableau B ne finit que fin 2026.
    ((1973, 1), [(SEDENTAIRE, (1997, 1)), (TABLEAU_B, (2000, 1))], _ans(52, 10), (2025, 10)),
    # Il quitte l'entreprise avant ce mois, ou change d'emploi : la réforme entière.
    ((1970, 1), [(TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1)), (PRIVE, (2026, 12))], _ans(58, 6),
     (2028, 6)),
    ((1970, 1), [(TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1)), (TABLEAU_A, (2025, 1))], _ans(57, 11),
     (2027, 11)),
    # Il la quitte après : il la garde.
    ((1970, 1), [(TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1)), (PRIVE, (2027, 1))], _ans(57),
     (2026, 12)),
    # Il l'avait quittée avant le 1er août 2024.
    ((1970, 1), [(TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1)), (PRIVE, (2024, 8))], _ans(58, 6),
     (2028, 6)),
])
def test_la_derogation_etale_la_reforme_a_qui_a_change_d_emploi(simulateur, naissance, emplois, age,
                                                                mois):
    """« 3 mois supplémentaires pour ceux dont les droits devaient s'ouvrir en 2025, 6 mois pour ceux prévus
    en 2026, et ainsi de suite jusqu'en 2031 », selon le tableau et la situation « au 1er août 2024 » (CRP
    RATP, lettre aux actifs n° 13, novembre 2024)."""
    assert _ouverture(simulateur, naissance, *emplois) == (age, DateMois(*mois))


def test_la_decote_de_qui_a_change_d_emploi_s_annule_cinq_ans_apres_son_age(simulateur):
    """Quinze ans au tableau B : soixante-deux ans avant la réforme de 2023, moins cinq ans et sept mois,
    plus cinq ans (articles 24, I, 1°, et 51-1, VII, 2°) ; ouvert fin 2026 par la dérogation, avant ses
    soixante ans, son droit demande 170 trimestres, et 171 en 2028, sans elle (article 23-1)."""
    emplois = (TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1))
    reference = pytest.approx(67 - 15 * 10 / 27)
    assert _parametres(simulateur, (1970, 1), *emplois) == (170, reference)
    assert _parametres(simulateur, (1970, 1), *emplois, (PRIVE, (2024, 1))) == (171, reference)


@pytest.mark.parametrize("naissance, entree, fin, reference", [
    # Ouvert en avril 2028 : soixante-deux ans avant la réforme de 2023, et cinq ans.
    ((1970, 1), (2000, 1), (2020, 1), 67),
    # Ouvert en juin 2036 : cinquante-huit ans et cinq mois, et trois ans.
    ((1978, 1), (2003, 1), (2018, 1), 67 - 15 * 10 / 27),
    # Ouvert le 1er septembre 2023 : cinquante-trois ans et un mois, et cinq ans.
    ((1968, 1), (1994, 1), (2018, 1), 67 - 24 * 10 / 27),
])
def test_la_decote_de_l_agent_d_un_seul_tableau_parti_avant_ses_annees(simulateur, naissance, entree, fin,
                                                                       reference):
    """De 2025 à 2033, « l'âge de référence [...] applicable avant » le décret de 2023 (article 51-1, VII,
    2°), qui ne lui donnait pas l'article 8 ; puis « 67 ans moins les abaissements métier des tableaux A
    et /ou B dans tous les autres cas » (CRP RATP, lettre aux actifs n° 13)."""
    assert _parametres(simulateur, naissance, (TABLEAU_B, entree), (PRIVE, fin))[1] == (
        pytest.approx(reference))


@pytest.mark.parametrize("naissance, emplois, departs, reference", [
    # Sédentaire huit ans, puis au tableau B : soixante-deux ans moins dix vingt-septièmes de ses années
    # au tableau, qu'il a le 22 novembre 2029, à cinquante-trois ans et 0,892.
    ((1976, 1), [(SEDENTAIRE, (2000, 1)), (TABLEAU_B, (2008, 1))], [(2031, 5), (2031, 6), (2033, 1)],
     58.892),
    # Régis, le 26 juillet 2029, à cinquante-cinq ans et 0,320.
    ((1974, 4), REGIS, [(2030, 12), (2031, 5), (2033, 1)], 60.320),
    # Il a changé d'emploi en 2025, et n'a pas la dérogation : cinquante-quatre ans et 0,656.
    ((1976, 1), [(SEDENTAIRE, (2000, 1)), (TABLEAU_B, (2008, 1)), (TABLEAU_A, (2025, 1))],
     [(2032, 6), (2033, 12)], 59.656),
    # Son droit s'ouvre en 2035, à cinquante-cinq ans et 0,351 : soixante-sept ans, moins le même prorata.
    ((1980, 1), [(SEDENTAIRE, (2004, 1)), (TABLEAU_B, (2012, 1))], [(2035, 8), (2037, 1)], 58.351),
])
def test_la_decote_de_qui_est_encore_au_tableau_ne_baisse_pas_avec_ses_annees(simulateur, naissance,
                                                                              emplois, departs, reference):
    """De 2025 à 2033, l'âge où elle s'annule est cinq ans après celui où son droit s'ouvrait avant le
    décret de 2023, à quelque date qu'il parte (article 51-1, VII, 2°). À un mois de services près."""
    assert [_parametres(simulateur, naissance, *emplois, depart=depart)[1] for depart in departs] == (
        [pytest.approx(reference, abs=10 / 27 / 12)] * len(departs))


# --- Les enfants de l'agente de la RATP -----------------------------------------------------------

DEUX = ("1995-03-05", "1998-06-10")


@pytest.mark.parametrize("statut, naissance, entree, age, mois", [
    # Un an d'âge et un an de services par enfant : vingt-trois ans au tableau A, vingt-huit aux
    # sédentaires (article 9 de 2008).
    (TABLEAU_A, (1960, 1), (1987, 1), _ans(53), (2013, 1)),
    (SEDENTAIRE, (1955, 1), (1983, 1), _ans(58), (2013, 1)),
    # Vingt-huit ans faits fin 2017 seulement : son âge ordinaire vient d'abord.
    (SEDENTAIRE, (1950, 1), (1990, 1), _ans(60), (2010, 1)),
    # Les conditions réunies en 2018 : huit mois par enfant (article 51-1, V).
    (SEDENTAIRE, (1960, 1), (1988, 1), _ans(60), (2020, 1)),
])
def test_l_abaissement_par_enfant_part_de_l_age_de_l_emploi(simulateur, statut, naissance, entree, age,
                                                            mois):
    assert _ouverture(simulateur, naissance, (statut, entree), sexe="F", enfants=DEUX) == (
        age, DateMois(*mois))


@pytest.mark.parametrize("emplois, depart, reference", [
    # Soixante-deux ans, moins les quinze ans au tableau B, moins deux mois par enfant : ses conditions
    # d'avant 2011 sont réunies en janvier 2021 (articles 8 et 51-1, V).
    ([(TABLEAU_B, (1995, 1)), (SEDENTAIRE, (2010, 1))], (2018, 1), 67 - 15 * 10 / 27 - 6 / 12),
    # L'article 8 ne va à l'agente d'un seul tableau que si sa pension part depuis septembre 2023.
    ([(TABLEAU_B, (1995, 1)), (PRIVE, (2010, 1))], (2018, 1), 67),
    ([(TABLEAU_B, (1995, 1)), (PRIVE, (2010, 1))], (2024, 1), 67 - 15 * 10 / 27),
    # Et de 2025 à 2033, sa décote ne le connaît pas.
    ([(TABLEAU_B, (1995, 1)), (PRIVE, (2010, 1))], (2026, 1), 67),
    # Vingt-trois ans de services à son départ : ni ceux du tableau B, ni ceux du tableau A.
    ([(TABLEAU_B, (1995, 1))], (2018, 1), 67),
    ([(TABLEAU_A, (1995, 1))], (2018, 1), 67),
])
def test_la_mere_de_trois_enfants_prend_la_duree_de_ses_soixante_ans(simulateur, emplois, depart,
                                                                     reference):
    """Née en janvier 1970, elle part sans condition d'âge ; depuis 2017, le règlement lit sa durée requise
    à l'année de ses soixante ans, « ou le cas échéant, [de] l'âge prévu aux 2° et 3° de l'article 6 » :
    celui de l'article 8 n'en est pas (article 51-1, I, 2°). La décote part de l'âge qu'elle aurait sans
    cette dispense, au droit du jour de sa pension (article 24, I)."""
    mere = dict(depart=depart, sexe="F", enfants=("1997-03-05", "1999-03-05", "2002-03-05"))
    assert _ouverture(simulateur, (1970, 1), *emplois, **mere) == (40, DateMois(2030, 1))
    assert _parametres(simulateur, (1970, 1), *emplois, **mere) == (171, pytest.approx(reference))


# --- La limite d'âge ------------------------------------------------------------------------------


@pytest.mark.parametrize("statut, naissance, limite", [
    # Décrets n° 54-24 et n° 54-23 du 9 janvier 1954, article 3.
    (CONDUITE, 1940, 60), (AUTRE, 1940, 65),
    (TABLEAU_B, 1940, 60), (TABLEAU_A, 1940, 65), (SEDENTAIRE, 1940, 65),
    # Décret n° 2010-105, article 1er, puis n° 2011-288 : la même pour tous.
    (CONDUITE, 1951, 65), (TABLEAU_B, 1962, 67),
    # Depuis septembre 2023, jusqu'à soixante-dix ans à l'agent dont l'emploi n'abaisse pas l'âge.
    (CONDUITE, 1965, 67), (TABLEAU_B, 1965, 67), (TABLEAU_A, 1965, 67),
    (AUTRE, 1965, 70), (SEDENTAIRE, 1965, 70),
])
def test_la_limite_d_age_suit_l_emploi(simulateur, statut, naissance, limite):
    carriere, _ = _agent(simulateur, (naissance, 1), (statut, (naissance + 30, 1)),
                         depart=(naissance + 72, 1))
    assert limite_age.radiation(simulateur.scenario_actuel, carriere).age == limite


@pytest.mark.parametrize("emplois, limite", [
    # Trente-quatre ans de conduite, puis un bureau : son droit s'est ouvert à cinquante ans.
    ([(CONDUITE, (1965, 6)), (AUTRE, (1999, 6))], 60),
    # Dix ans de conduite n'y suffisent pas ; conduire à soixante ans, si.
    ([(CONDUITE, (1965, 6)), (AUTRE, (1975, 6))], 65),
    ([(AUTRE, (1965, 6)), (CONDUITE, (1995, 6))], 60),
    # À la RATP, l'emploi qu'il « occupe » à soixante ans, en juin 2004.
    ([(TABLEAU_B, (1965, 6)), (SEDENTAIRE, (1999, 6))], 65),
    ([(TABLEAU_B, (1965, 6)), (SEDENTAIRE, (2006, 6))], 60),
    ([(SEDENTAIRE, (1965, 6)), (TABLEAU_B, (2006, 6))], 65),
    # Il prend l'autre emploi le jour même de ses soixante ans : c'est encore le premier qui compte.
    ([(SEDENTAIRE, (1965, 6)), (TABLEAU_B, (2004, 6))], 65),
    ([(TABLEAU_B, (1965, 6)), (SEDENTAIRE, (2004, 6))], 60),
    ([(AUTRE, (1965, 6)), (CONDUITE, (2004, 6))], 65),
])
def test_la_limite_d_age_de_qui_a_change_d_emploi_avant_2010(simulateur, emplois, limite):
    """Né en juin 1944. Soixante ans aux agents de la SNCF « dont l'âge d'ouverture du droit à pension
    d'ancienneté est fixé à cinquante ans » (décret n° 54-24, article 3), et à ceux de la RATP « qui
    occupent un emploi classé dans les services actifs du tableau annexe B » (décret n° 54-23, article
    3) ; soixante-cinq aux autres."""
    carriere, _ = _agent(simulateur, (1944, 6), *emplois, depart=(2010, 6))
    assert limite_age.radiation(simulateur.scenario_actuel, carriere).age == limite


# --- Le régime fermé, et le même contrat ----------------------------------------------------------


@pytest.mark.parametrize("emplois, regime", [
    ([(AUTRE, (2012, 1)), (CONDUITE, (2022, 1))], "sncf"),
    ([(SEDENTAIRE, (2015, 1)), (TABLEAU_B, (2024, 1))], "ratp"),
    ([(TABLEAU_B, (2015, 1)), (TABLEAU_A, (2025, 1))], "ratp"),
])
def test_changer_d_emploi_dans_l_entreprise_garde_son_regime(simulateur, emplois, regime):
    """Le régime est fermé aux agents « recrutés » depuis 2020 à la SNCF, depuis septembre 2023 à la
    RATP : qui change d'emploi y était déjà."""
    carriere, _ = _agent(simulateur, (1985, 1), *emplois)
    compte = ConstructeurCompte(simulateur.macro, simulateur.catalogue, simulateur.affiliations,
                                simulateur.indexation, Parametres())
    assert set(dict(compte.cotisation_annuelle(carriere, 2030).par_regime)) == {regime}


# --- Ce que la page en dit --------------------------------------------------------------------------


@pytest.mark.parametrize("statut", [CONDUITE, AUTRE, TABLEAU_B, TABLEAU_A, SEDENTAIRE])
def test_le_menu_offre_chaque_emploi_et_la_page_n_en_suppose_plus(statut):
    saisie = {"naissance": "1970", "naissance_mois": "1", "debut": "25", "liquidation": "64"}
    assert f'value="{statut}"' in rendre("/simuler", saisie)[1]
    # Du tableau A, elle ne suppose que la partie : les ateliers (`test_bonifications_sncf_ratp`).
    page = rendre("/simuler", {**saisie, "statut": statut})[1]
    assert page.count("vous suppose") == (1 if statut == TABLEAU_A else 0)


def test_la_page_ouvre_a_chacun_le_droit_de_son_emploi():
    """Né en janvier 1970, il demande cinquante-trois ans : le conducteur l'a, l'autre agent attend
    cinquante-sept ans et neuf mois."""
    demande = {"naissance": "1970", "naissance_mois": "1", "debut": "25", "liquidation": "53"}
    attente = re.compile(r"il faut attendre (57 ans et 9 mois)")
    assert not attente.search(rendre("/simuler", {**demande, "statut": CONDUITE})[1])
    assert attente.search(rendre("/simuler", {**demande, "statut": AUTRE})[1])
