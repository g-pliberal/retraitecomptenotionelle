"""Quels services ouvrent l'âge anticipé et l'âge minoré, et à qui.

L'article L. 24, I, 1° du code des pensions ouvre deux âges aux emplois classés
de la fonction publique : l'âge anticipé, à dix-sept ans de « services accomplis
indifféremment dans de tels emplois, dits services actifs », et l'âge minoré, à
vingt-sept ans de services super-actifs pour la police et la surveillance
pénitentiaire, à douze ans pour les réseaux souterrains des égouts et
l'institut médico-légal, avec trente-deux ans de services en tout. Et « Les
services super-actifs peuvent être comptabilisés comme services actifs ».

Le moteur ne lisait que le classement exercé le plus longtemps, sous sa seule
durée : le policier parti après vingt-deux ans attendait l'âge légal.
L'article 25 du décret n° 2003-1306 et l'article 21 du décret n° 2004-1056
disent la même chose à la CNRACL et aux ouvriers de l'État depuis le
1er septembre 2023.
"""

from __future__ import annotations

import pytest

from facade import Carriere, Simulateur, departs, liquider, ouvrir
from retraite_notionnelle.calendrier import DateMois, date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier

ETAT, CNRACL, OUVRIERS = "fonction_publique_etat", "cnracl", "fspoeie"
PRIVE = "salarie_prive_non_cadre"
POLICIER = "policier"
SURVEILLANT = "fonctionnaire_etat_super_actif"
EGOUTIER = "fonctionnaire_territorial_hospitalier_super_actif"
AIDE_SOIGNANT = "aide_soignant"
DOUANIER = "fonctionnaire_etat_actif"
ICNA = "icna"
OUVRIER_INSALUBRE = "ouvrier_etat_actif"
SEDENTAIRE_ETAT = "fonctionnaire_etat"
SEDENTAIRE_TERRITORIAL = "fonctionnaire_territorial_hospitalier"

#: Les âges et la durée des nés de 1980 (loi n° 2023-270, article 10, XXIV) :
#: l'âge anticipé, « A cinquante-neuf ans pour ceux nés à compter du 1er janvier
#: 1974 » (F, 1°, i), et le minoré, « A cinquante-quatre ans pour ceux nés à
#: compter du 1er janvier 1979 » (F, 2°, i) ; leur décote s'annule
#: « respectivement à soixante-deux ans et à cinquante-sept ans » (E, 2), et
#: tous deux demandent 172 trimestres (B, 1°, e, et 2°, e).
ANTICIPE = (59.0, 62.0, 172)
MINORE = (54.0, 57.0, 172)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, metiers: list[tuple[str, int, int]],
              naissance: int = 1980, liquidation: float = 64.0, sexe: str = "H",
              **autres) -> Carriere:
    """Un assuré né le 15 janvier ; chaque métier dit son statut, et l'année et
    le mois où il commence, le précédent finissant là."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, mois_naissance=1, jour_naissance=15,
        metiers=[Metier(statut, annee - naissance + (mois - 1) / 12)
                 for statut, annee, mois in metiers],
        age_liquidation=liquidation, macro=simulateur.macro, **autres)


def _droit(simulateur: Simulateur, carriere: Carriere, regime: str = ETAT):
    """L'âge d'ouverture, celui où la décote s'annule et la durée requise de
    l'emploi classé ; None quand l'agent reste au droit commun."""
    periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
    ouvert = ouvrir.derogation_active(simulateur.scenario_actuel, periode, carriere)
    return None if ouvert is None else (
        ouvert.age_ouverture, ouvert.age_annulation, ouvert.duree_requise)


@pytest.mark.parametrize("metiers, attendu", [
    ([(POLICIER, 2002, 1), (PRIVE, 2024, 1)], ANTICIPE),
    ([(POLICIER, 2002, 1), (PRIVE, 2019, 1)], ANTICIPE),
    ([(POLICIER, 2002, 1), (PRIVE, 2018, 12)], None),
    ([(POLICIER, 2002, 1), (PRIVE, 2028, 12)], ANTICIPE),
    ([(POLICIER, 2002, 1), (PRIVE, 2029, 1)], MINORE),
    ([(SURVEILLANT, 2004, 1), (PRIVE, 2022, 1)], ANTICIPE),
    ([(POLICIER, 2002, 1), (SEDENTAIRE_ETAT, 2022, 1)], ANTICIPE),
], ids=["vingt_deux_ans", "dix_sept_ans", "seize_ans_et_onze_mois",
        "vingt_six_ans_et_onze_mois", "vingt_sept_ans", "surveillant", "devenu_sedentaire"])
def test_les_services_super_actifs_comptent_comme_services_actifs(simulateur, metiers, attendu):
    """« Les services super-actifs peuvent être comptabilisés comme services
    actifs » (L. 24, I, 1°) : de dix-sept à vingt-sept ans, le policier et le
    surveillant ont l'âge anticipé ; à vingt-sept, l'âge minoré. « Les services
    d'un agent super-actif qui sont d'une durée inférieure à celle requise pour un
    départ en emploi super-actif, peuvent être pris en compte comme service actif »
    (retraitesdeletat.gouv.fr, « L'âge légal de la retraite »)."""
    assert _droit(simulateur, _carriere(simulateur, metiers)) == attendu


@pytest.mark.parametrize("metiers, regime, attendu", [
    ([(AIDE_SOIGNANT, 2001, 1), (POLICIER, 2011, 1), (PRIVE, 2018, 1)], ETAT, ANTICIPE),
    ([(AIDE_SOIGNANT, 2001, 1), (POLICIER, 2011, 1), (PRIVE, 2017, 12)], ETAT, None),
    ([(POLICIER, 2000, 1), (AIDE_SOIGNANT, 2012, 1), (PRIVE, 2017, 1)], CNRACL, ANTICIPE),
    ([(DOUANIER, 2000, 1), (POLICIER, 2012, 1), (PRIVE, 2026, 1)], ETAT, ANTICIPE),
    ([(POLICIER, 2000, 1), (SURVEILLANT, 2014, 1), (PRIVE, 2027, 1)], ETAT, MINORE),
    ([(POLICIER, 2000, 1), (SURVEILLANT, 2014, 1), (PRIVE, 2026, 12)], ETAT, ANTICIPE),
], ids=["dix_et_sept", "un_mois_de_moins", "de_la_police_a_l_hopital", "douze_et_quatorze",
        "police_et_prison", "police_et_prison_un_mois_de_moins"])
def test_les_services_de_deux_emplois_classes_s_ajoutent(simulateur, metiers, regime, attendu):
    """Dix-sept ans « au total […] accomplis indifféremment dans de tels emplois »,
    et les vingt-sept ans de services super-actifs « accomplis indifféremment »
    dans la police et la surveillance pénitentiaire (L. 24, I, 1°)."""
    assert _droit(simulateur, _carriere(simulateur, metiers), regime) == attendu


@pytest.mark.parametrize("metiers, attendu", [
    ([(POLICIER, 2002, 1), (ICNA, 2012, 1), (PRIVE, 2019, 1)], (54.0, 59.0, 172)),
    ([(ICNA, 2002, 1), (POLICIER, 2005, 1), (PRIVE, 2032, 1)], MINORE),
], ids=["sept_ans_de_controle", "vingt_sept_ans_de_police"])
def test_l_ancien_controleur_aerien_compte_ses_autres_services_actifs(
        simulateur, metiers, attendu):
    """« Bénéficie d'un droit à la liquidation à l'âge minoré l'ingénieur ou
    l'ancien ingénieur du contrôle de la navigation aérienne ayant effectué
    dix-sept années de service dans les services actifs » (L. 24, I, 1°) : sept
    ans de contrôle après dix ans de police, l'emploi le plus long. Sa décote
    s'annule à cinquante-neuf ans (L. 14 bis, 6°), à moins que ses vingt-sept ans
    de police ne lui ouvrent aussi l'âge minoré, et cinquante-sept ans (3°)."""
    assert _droit(simulateur, _carriere(simulateur, metiers)) == attendu


@pytest.mark.parametrize("metiers, regime, attendu", [
    ([(POLICIER, 2002, 1), ("ouvrier_etat", 2019, 1)], OUVRIERS, ANTICIPE),
    ([(OUVRIER_INSALUBRE, 2002, 1), ("ouvrier_etat", 2019, 1)], OUVRIERS, ANTICIPE),
    ([(POLICIER, 2002, 1), ("ouvrier_etat", 2029, 1)], OUVRIERS, MINORE),
    ([(OUVRIER_INSALUBRE, 2002, 1), (SEDENTAIRE_TERRITORIAL, 2019, 1)], CNRACL, None),
], ids=["ancien_policier", "travaux_insalubres", "ancien_policier_de_vingt_sept_ans",
        "insalubres_a_la_cnracl"])
def test_l_ouvrier_de_l_etat_compte_ses_services_de_fonctionnaire(
        simulateur, metiers, regime, attendu):
    """Depuis le 1er septembre 2023, l'ouvrier de l'État compte ses « services
    dans des emplois comportant des risques particuliers d'insalubrité ou dans des
    emplois classés en catégorie active », et l'ancien policier a l'âge minoré
    (décret n° 2004-1056, article 21, I, 1°). Le fonctionnaire, lui, n'a que « de
    tels emplois », ceux que le classement de la catégorie active nomme (L. 24, I,
    1° ; décret n° 2003-1306, article 25, I, 1°), et non les travaux insalubres."""
    assert _droit(simulateur, _carriere(simulateur, metiers), regime) == attendu


@pytest.mark.parametrize("metiers, naissance, liquidation, regime, attendu", [
    # Policier vingt-sept ans, de vingt à quarante-sept, puis salarié.
    ([(POLICIER, 1985, 1), (PRIVE, 2012, 1)], 1965, 57.0, ETAT, 57.0),
    ([(POLICIER, 1985, 1), (PRIVE, 2012, 1)], 1965, 59.0, ETAT, 52.0),
    # Le même, sédentaire de l'État.
    ([(POLICIER, 1985, 1), (SEDENTAIRE_ETAT, 2012, 1)], 1965, 57.0, ETAT, 57.0),
    # Policier jusqu'à cinquante-deux ans : l'âge minoré est atteint à la radiation.
    ([(POLICIER, 1985, 1), (PRIVE, 2017, 1)], 1965, 57.0, ETAT, 52.0),
    ([(POLICIER, 1985, 1), (PRIVE, 2016, 12)], 1965, 57.0, ETAT, 57.0),
    # En fonction jusqu'à son départ, à cinquante-deux ans.
    ([(POLICIER, 1985, 1)], 1965, 52.0, ETAT, 52.0),
    # Contrôleur aérien vingt ans, puis salarié.
    ([(ICNA, 1990, 1), (PRIVE, 2010, 1)], 1965, 57.0, ETAT, 57.0),
    ([(ICNA, 1990, 1), (PRIVE, 2010, 1)], 1965, 59.0, ETAT, 52.0),
    # Policier dix-huit ans, puis ouvrier de l'État.
    ([(POLICIER, 1985, 1), ("ouvrier_etat", 2003, 1)], 1965, 58.0, OUVRIERS, None),
    ([(POLICIER, 1985, 1), ("ouvrier_etat", 2003, 1)], 1965, 59.0, OUVRIERS, 57.0),
], ids=["ancien_policier_avant", "ancien_policier_depuis", "devenu_sedentaire_avant",
        "parti_a_l_age_minore", "parti_un_mois_trop_tot", "en_fonction", "ancien_controleur_avant",
        "ancien_controleur_depuis", "ouvrier_avant", "ouvrier_depuis"])
def test_jusqu_en_aout_2023_l_age_minore_n_allait_qu_a_l_agent_encore_dans_son_corps(
        simulateur, metiers, naissance, liquidation, regime, attendu):
    """La loi n° 57-444, article 2, n'admet à la retraite à cinq ans de la limite
    d'âge que « les personnels des services actifs de police », l'article 24 de la
    loi n° 96-452 que « les fonctionnaires de ces corps », et l'article 4 de la loi
    n° 89-1007 que l'ingénieur qui a atteint l'âge « à la date de radiation des
    cadres ». Qui a quitté le corps plus tôt garde ses services actifs, et l'âge de
    la catégorie active, cinquante-sept ans : la police y est de « catégorie B »
    depuis la loi du 18 août 1936. L'ouvrier de l'État, dont les services de
    fonctionnaire étaient « toujours considérés comme effectués dans un emploi ne
    comportant pas un risque particulier d'insalubrité » (décret n° 2004-1056,
    article 21, III), n'avait rien. La loi du 14 avril 2023 ouvre l'âge minoré à
    « l'ancien fonctionnaire »."""
    ouvert = _droit(
        simulateur, _carriere(simulateur, metiers, naissance, liquidation), regime)
    assert (None if ouvert is None else ouvert[0]) == attendu


@pytest.mark.parametrize("corps", [POLICIER, SURVEILLANT, ICNA])
@pytest.mark.parametrize("motif, attendu", [
    ("maladie", 52.0), ("accident_travail", 52.0), ("sans_activite", 57.0)])
def test_le_conge_de_maladie_ne_fait_pas_quitter_le_corps(simulateur, corps, motif, attendu):
    """« Le fonctionnaire en activité a droit : […] 2° A des congés de maladie » (loi n° 84-16,
    article 34) : malade de cinquante et un ans à son départ, en février 2018, il atteint les
    cinquante-deux ans de l'âge minoré dans son corps. Sans activité depuis cinquante et un
    ans, il l'avait quitté."""
    ouvert = _droit(simulateur, _carriere(
        simulateur, [(corps, 1985, 1)], 1965, 53.0,
        interruptions=dict.fromkeys((2016, 2017, 2018), motif)))
    assert ouvert[0] == attendu


@pytest.mark.parametrize("metiers, attendu", [
    # Douze ans d'égouts, vingt de territorial : trente-deux ans de services.
    ([(EGOUTIER, 2006, 1), (SEDENTAIRE_TERRITORIAL, 2018, 1), (PRIVE, 2038, 1)], MINORE),
    # Un mois de moins en tout, ou aux égouts : ni l'âge minoré, ni dix-sept ans.
    ([(EGOUTIER, 2006, 1), (SEDENTAIRE_TERRITORIAL, 2018, 1), (PRIVE, 2037, 12)], None),
    ([(EGOUTIER, 2006, 1), (SEDENTAIRE_TERRITORIAL, 2017, 12), (PRIVE, 2038, 1)], None),
    # Dix-huit ans d'égouts, dix de territorial : des services actifs.
    ([(EGOUTIER, 2006, 1), (SEDENTAIRE_TERRITORIAL, 2024, 1), (PRIVE, 2034, 1)], ANTICIPE),
    # Douze ans d'égouts en trois fois, cinq ans de suite au plus.
    ([(EGOUTIER, 2005, 1), (SEDENTAIRE_TERRITORIAL, 2010, 1), (EGOUTIER, 2011, 1),
      (SEDENTAIRE_TERRITORIAL, 2016, 1), (EGOUTIER, 2017, 1),
      (SEDENTAIRE_TERRITORIAL, 2019, 1), (PRIVE, 2037, 1)], None),
    # En deux fois, six ans de suite.
    ([(EGOUTIER, 2004, 1), (SEDENTAIRE_TERRITORIAL, 2010, 1), (EGOUTIER, 2012, 1),
      (SEDENTAIRE_TERRITORIAL, 2018, 1), (PRIVE, 2036, 1)], MINORE),
    # Ses dix ans atteints en 2011, avant décembre : dix ans et quatre mois suffisent.
    ([(EGOUTIER, 2002, 1), (SEDENTAIRE_TERRITORIAL, 2012, 5), (PRIVE, 2034, 1)], MINORE),
    ([(EGOUTIER, 2002, 1), (SEDENTAIRE_TERRITORIAL, 2012, 4), (PRIVE, 2034, 1)], None),
], ids=["douze_et_trente_deux", "trente_et_un_et_onze_mois", "onze_ans_et_onze_mois",
        "dix_huit_ans_d_egouts", "cinq_ans_de_suite", "six_ans_de_suite",
        "dix_ans_et_quatre_mois", "dix_ans_et_trois_mois"])
def test_l_egoutier_a_l_age_minore_a_douze_ans_d_egouts_et_trente_deux_de_services(
        simulateur, metiers, attendu):
    """« douze années de services super-actifs, dont la moitié de manière
    consécutive, et d'avoir accompli trente-deux années de services effectifs »
    (décret n° 2003-1306, article 25, I, 1°, et L. 24, I, 1°), et non les
    vingt-sept ans de la police, que le modèle lui opposait. Qui avait ses dix ans
    avant 2015 garde une durée plus courte, « 10 ans et 4 mois » quand il les atteint
    « Du 1er juillet 2011 au 31 décembre 2011 » (décret n° 2011-2103, article 6)."""
    assert _droit(simulateur, _carriere(simulateur, metiers), CNRACL) == attendu


@pytest.mark.parametrize("metiers, attendu", [
    # Égoutier sept ans, surveillant cinq : douze ans, la durée des égouts.
    ([(EGOUTIER, 2010, 1), (SURVEILLANT, 2017, 1), (SEDENTAIRE_ETAT, 2022, 1)], MINORE),
    ([(EGOUTIER, 2010, 1), (SURVEILLANT, 2017, 1), (SEDENTAIRE_ETAT, 2021, 12)], None),
    # Égoutier neuf ans, surveillant onze : vingt-sept ans, qui n'y sont pas.
    ([(EGOUTIER, 1999, 1), (SURVEILLANT, 2008, 1), (SEDENTAIRE_ETAT, 2019, 1)], ANTICIPE),
    # Égoutier douze ans, surveillant treize : ses années d'égouts suffisent seules.
    ([(EGOUTIER, 2006, 1), (SURVEILLANT, 2018, 1), (SEDENTAIRE_ETAT, 2031, 1)], MINORE),
    ([(EGOUTIER, 2006, 1), (SURVEILLANT, 2017, 12), (SEDENTAIRE_ETAT, 2031, 1)], ANTICIPE),
], ids=["surtout_egoutier", "surtout_egoutier_un_mois_de_moins", "surtout_surveillant",
        "assez_d_annees_d_egouts", "assez_d_annees_d_egouts_un_mois_de_moins"])
def test_la_duree_exigee_de_services_cumules_est_celle_de_l_emploi_le_plus_long(
        simulateur, metiers, attendu):
    """« Lorsque le fonctionnaire a occupé plusieurs emplois […] et se prévaut de
    durées de services super-actifs cumulées, la condition de durée de service
    applicable pour bénéficier de l'âge de départ minoré est celle associée à
    l'emploi que le fonctionnaire a occupé le plus longtemps » (L. 24, I, 1°). Qui
    remplit la condition d'un emploi avec les seules années de cet emploi ne se
    prévaut pas de durées cumulées."""
    assert _droit(simulateur, _carriere(simulateur, metiers)) == attendu


@pytest.mark.parametrize("metiers, naissance, liquidation, attendu", [
    # Aux égouts depuis 1986, à cinquante-deux ans en 2018 : trente-deux ans.
    ([(EGOUTIER, 1986, 1)], 1966, 52.0, 52.0),
    # Passé sédentaire en 2006 : les services actifs restent.
    ([(EGOUTIER, 1986, 1), (SEDENTAIRE_TERRITORIAL, 2006, 1)], 1966, 52.0, 57.0),
    # Revenu aux égouts : la moitié de ses dix ans, qu'il a depuis 1995.
    ([(EGOUTIER, 1986, 1), (SEDENTAIRE_TERRITORIAL, 2006, 1), (EGOUTIER, 2013, 3)],
     1966, 52.0, 57.0),
    ([(EGOUTIER, 1986, 1), (SEDENTAIRE_TERRITORIAL, 2006, 1), (EGOUTIER, 2013, 2)],
     1966, 52.0, 52.0),
    # Ses dix ans atteints en 2015 : douze ans, dont six à la radiation, en février 2023.
    ([(SEDENTAIRE_TERRITORIAL, 1988, 1), (EGOUTIER, 2006, 1), (SEDENTAIRE_TERRITORIAL, 2016, 1),
      (EGOUTIER, 2017, 3)], 1968, 55.0, None),
    ([(SEDENTAIRE_TERRITORIAL, 1988, 1), (EGOUTIER, 2006, 1), (SEDENTAIRE_TERRITORIAL, 2016, 1),
      (EGOUTIER, 2017, 2)], 1968, 55.0, 52.0),
], ids=["en_fonction", "devenu_sedentaire", "quatre_ans_et_onze_mois", "cinq_ans",
        "cinq_ans_et_onze_mois", "six_ans"])
def test_avant_2023_l_egoutier_finit_aux_egouts(
        simulateur, metiers, naissance, liquidation, attendu):
    """« lorsqu'ils sont admis à la retraite après avoir atteint, à la date de
    radiation des cadres, l'âge de cinquante-deux ans et ont accompli trente-deux
    ans de services et à condition qu'ils aient effectué au moins douze années de
    services […] dans les réseaux souterrains […] dont la moitié de cette durée
    accomplie de manière consécutive lors de leur admission à la retraite » (décret
    n° 2003-1306, article 25, II, 2°, de 2011 à 2023)."""
    ouvert = _droit(
        simulateur, _carriere(simulateur, metiers, naissance, liquidation), CNRACL)
    assert (None if ouvert is None else ouvert[0]) == attendu


def test_la_decote_de_l_egoutier_s_annulait_a_sa_limite_d_age(simulateur):
    """Soixante-deux ans, celle des emplois de la catégorie active (décret
    n° 2003-1306, article 20, 1°), et non les cinquante-sept ans de la police."""
    carriere = _carriere(simulateur, [(EGOUTIER, 1986, 1)], naissance=1966, liquidation=52.0)
    assert _droit(simulateur, carriere, CNRACL)[1] == 62.0


@pytest.mark.parametrize("metiers, naissance, liquidation, regime, attendu", [
    # Policier vingt-sept ans, ou vingt-deux, puis salarié.
    ([(POLICIER, 1985, 1), (PRIVE, 2012, 1)], 1965, 57.0, ETAT, 57.0),
    ([(POLICIER, 1990, 1), (PRIVE, 2012, 1)], 1965, 57.0, ETAT, 57.0),
    ([(ICNA, 1990, 1), (PRIVE, 2010, 1)], 1965, 57.0, ETAT, 59.0),
    # Aide-soignant douze ans, puis salarié : pas de services actifs assez longs.
    ([(AIDE_SOIGNANT, 2000, 1), (PRIVE, 2012, 1)], 1960, 62.5, CNRACL, 62.0),
    # Égoutier en fonction, à cinquante-trois ans en 2022.
    ([(EGOUTIER, 1988, 1)], 1969, 53.0, CNRACL, 62.0),
    # Né avant 1958, il garde après la réforme l'âge d'avant.
    ([(AIDE_SOIGNANT, 2000, 1), (PRIVE, 2012, 1)], 1957, 66.75, CNRACL, 60.75),
    # Devenu sédentaire à la CNRACL après vingt ans d'aide-soignant, ou douze.
    ([(AIDE_SOIGNANT, 1985, 1), (SEDENTAIRE_TERRITORIAL, 2005, 1)], 1965, 57.0, CNRACL, 62.0),
    ([(AIDE_SOIGNANT, 1993, 1), (SEDENTAIRE_TERRITORIAL, 2005, 1)], 1965, 57.0, CNRACL, 67.0),
    # Devenu sédentaire dans un autre corps.
    ([(POLICIER, 1985, 1), (SEDENTAIRE_ETAT, 2005, 1)], 1965, 57.0, ETAT, 67.0),
    ([(ICNA, 1990, 1), (SEDENTAIRE_ETAT, 2010, 1)], 1965, 57.0, ETAT, 67.0),
    ([(DOUANIER, 1985, 1), (SEDENTAIRE_TERRITORIAL, 2010, 1)], 1965, 57.0, CNRACL, 67.0),
], ids=["policier_vingt_sept_ans", "policier_vingt_deux_ans", "controleur_aerien",
        "aide_soignant_douze_ans", "egoutier_en_fonction", "ne_avant_1958",
        "sedentaire_du_meme_cadre",
        "sedentaire_apres_douze_ans", "policier_devenu_sedentaire",
        "controleur_devenu_sedentaire", "douanier_devenu_territorial"])
def test_la_decote_d_avant_2023_se_comptait_jusqu_a_la_limite_du_grade_detenu(
        simulateur, metiers, naissance, liquidation, regime, attendu):
    """Jusqu'en août 2023, la décote compte « la durée qui sépare l'âge auquel la
    pension est liquidée de la limite d'âge du grade détenu par le pensionné » (L. 14,
    I, 1°), « l'emploi détenu par le fonctionnaire au moment de sa radiation des
    cadres » (CNRACL, « Limite d'âge en cas de carrière mixte ») : cinquante-sept ans
    dans la police, cinquante-neuf au contrôle aérien, soixante-deux dans la catégorie
    active et soixante-sept chez les sédentaires (loi n° 2010-1330, articles 28 et 31).
    Qui finit sur un emploi sédentaire « sans changement de corps », ses dix-sept ans
    de services actifs faits, garde la limite de l'emploi actif, mais non qui a choisi
    « d'intégrer (concours…) un corps ou cadre d'emplois de catégorie sédentaire »
    (lettre de la DGAFP, du budget et de la sécurité sociale du 22 juin 2015)."""
    carriere = _carriere(simulateur, metiers, naissance, liquidation)
    periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
    assert ouvrir.age_taux_plein(
        simulateur.scenario_actuel, periode, carriere) == pytest.approx(attendu)


@pytest.mark.parametrize("metiers, naissance, liquidation, regime, attendu", [
    # Policier dix-huit ans, puis salarié : né en 1962, sa limite d'âge.
    ([(POLICIER, 1984, 1), (PRIVE, 2002, 1)], 1962, 62.0, ETAT, 55.75),
    ([(POLICIER, 1985, 1), (PRIVE, 2003, 1)], 1963, 61.0, ETAT, 62.0),
    # Devenu sédentaire dans un autre corps, dont il a la limite d'âge.
    ([(POLICIER, 1984, 1), (SEDENTAIRE_ETAT, 2002, 1)], 1962, 62.0, ETAT, 67.0),
    ([(POLICIER, 1984, 1), (SEDENTAIRE_ETAT, 2002, 1)], 1962, 64.0, ETAT, 67.0),
    ([(POLICIER, 1985, 1), (SEDENTAIRE_ETAT, 2003, 1)], 1963, 61.0, ETAT, 62.0),
    # Policier vingt-sept ans : l'âge minoré, et cinq générations de plus.
    ([(POLICIER, 1988, 1), (SEDENTAIRE_ETAT, 2015, 1)], 1967, 57.0, ETAT, 67.0),
    ([(POLICIER, 1989, 1), (SEDENTAIRE_ETAT, 2016, 1)], 1968, 57.0, ETAT, 57.0),
    # Le même qui part à soixante ans a aussi l'âge anticipé, et sa décote.
    ([(POLICIER, 1988, 1), (SEDENTAIRE_ETAT, 2015, 1)], 1967, 60.0, ETAT, 62.0),
    ([(ICNA, 1990, 1), (SEDENTAIRE_ETAT, 2008, 1)], 1966, 60.0, ETAT, 62.0),
    ([(POLICIER, 1984, 1), (SEDENTAIRE_ETAT, 2011, 1)], 1962, 62.0, ETAT, 67.0),
    # Égoutier trente-cinq ans, puis salarié : sa limite d'âge.
    ([(EGOUTIER, 1988, 1), (PRIVE, 2023, 1)], 1967, 57.0, CNRACL, 62.0),
    ([(EGOUTIER, 1989, 1), (PRIVE, 2023, 1)], 1968, 57.0, CNRACL, 57.0),
    # Ancien policier devenu ouvrier de l'État, sans travaux insalubres.
    ([(POLICIER, 1984, 1), ("ouvrier_etat", 2002, 1)], 1962, 62.0, OUVRIERS, 67.0),
    ([(POLICIER, 1985, 1), ("ouvrier_etat", 2003, 1)], 1963, 61.0, OUVRIERS, 62.0),
], ids=["policier_de_1962", "policier_de_1963", "sedentaire_de_1962", "sedentaire_en_2026",
        "sedentaire_de_1963", "age_minore_de_1967", "age_minore_de_1968",
        "les_deux_ages_de_1967", "les_deux_ages_du_controleur", "les_deux_ages_de_1962",
        "egoutier_de_1967", "egoutier_de_1968", "ouvrier_de_1962", "ouvrier_de_1963"])
def test_les_plus_ages_gardent_la_decote_d_avant_la_reforme(
        simulateur, metiers, naissance, liquidation, regime, attendu):
    """« Par dérogation, pour les fonctionnaires actifs nés avant le 1er janvier 1963 et
    les fonctionnaires super-actifs nés avant le 1er janvier 1968, l'âge d'annulation de
    la décote est celui applicable avant l'entrée en vigueur » de la réforme (loi
    n° 2023-270, article 10, XXIV, E, 2 ; décret n° 2023-435, article 13, II, E, qui nomme
    ceux de l'âge anticipé et de l'âge minoré) : la limite d'âge du grade détenu, et, chez
    les ouvriers de l'État, « soixante-sept ans ou […] soixante-deux ans pour les intéressés
    ayant effectivement accompli dix-sept ans au moins dans un emploi présentant des risques
    particuliers d'insalubrité » (décret n° 2004-1056, article 16). L'ancien policier devenu
    sédentaire, né de 1963 à 1967, a soixante-deux ans dès l'âge anticipé atteint, puisque
    ses services super-actifs « peuvent être comptabilisés comme services actifs » (L. 24)."""
    carriere = _carriere(simulateur, metiers, naissance, liquidation)
    periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
    assert ouvrir.age_taux_plein(
        simulateur.scenario_actuel, periode, carriere) == pytest.approx(attendu)


@pytest.mark.parametrize("metiers, naissance, liquidation, depuis, trimestres", [
    # Policier vingt-sept ans, sorti à quarante-sept ans : l'âge minoré en septembre 2023.
    ([(POLICIER, 1988, 1), (PRIVE, 2015, 1)], 1968, 58.0, DateMois(2023, 9), 168),
    # Le même, de 1965 : ses cinquante-sept ans, en 2022, avaient ouvert le droit.
    ([(POLICIER, 1985, 1), (PRIVE, 2012, 1)], 1965, 59.0, DateMois(2022, 1), 168),
    # En fonction à cinquante-deux ans, en 2017.
    ([(POLICIER, 1985, 1), (PRIVE, 2018, 1)], 1965, 59.0, DateMois(2017, 1), 166),
], ids=["age_minore_en_2023", "age_anticipe_en_2022", "en_fonction_en_2017"])
def test_l_ancien_policier_a_la_duree_de_l_annee_ou_il_a_pu_partir(
        simulateur, metiers, naissance, liquidation, depuis, trimestres):
    """Né avant septembre 1971, il a la durée « applicable avant l'entrée en vigueur »
    de la réforme (loi n° 2023-270, article 10, XXIV, B, 2°, a) : celle « des
    fonctionnaires atteignant » soixante ans « l'année à compter de laquelle la
    liquidation peut intervenir » (L. 13, III). La sienne ne le peut, à l'âge minoré,
    que depuis le 1er septembre 2023 : 168 trimestres, ceux des nés de 1963, et non les
    167 des nés de 1960, qui avaient soixante ans l'année de ses cinquante-deux."""
    carriere = _carriere(simulateur, metiers, naissance, liquidation)
    periode = simulateur.catalogue[ETAT].a_la_date(date_d_effet(carriere))
    moteur = simulateur.scenario_actuel
    assert ouvrir.mois_ouverture_des_droits(moteur, periode, carriere) == depuis.rang
    assert ouvrir.duree_requise(moteur, periode, carriere)[0] == trimestres


@pytest.mark.parametrize("metiers, naissance, liquidation, regime, depuis, trimestres", [
    # Policier entré à vingt-huit ans et demi : vingt-sept ans de services à cinquante-cinq.
    ([(POLICIER, 1998, 7)], 1970, 56.0, ETAT, DateMois(2025, 6), 169),
    # Entré à trente ans et demi : sa limite d'âge, à cinquante-sept ans, vient d'abord.
    ([(POLICIER, 2000, 7)], 1970, 58.0, ETAT, DateMois(2027, 1), 170),
    # Entré à trente-deux ans et demi : l'âge anticipé, à cinquante-sept ans, vient d'abord.
    ([(POLICIER, 1998, 7), (PRIVE, 2025, 7)], 1966, 60.0, ETAT, DateMois(2023, 1), 168),
    # Aide-soignant entré à quarante-deux ans et demi : ses dix-sept ans à cinquante-neuf.
    ([(AIDE_SOIGNANT, 2004, 7)], 1962, 62.0, CNRACL, DateMois(2021, 6), 168),
    # Services finis un 31 décembre : la liquidation ne peut intervenir que l'année suivante.
    ([(AIDE_SOIGNANT, 2004, 1)], 1962, 61.0, CNRACL, DateMois(2020, 12), 168),
    ([(POLICIER, 1997, 1)], 1970, 56.0, ETAT, DateMois(2023, 12), 169),
    # Salarié depuis ses quatorze ans : sa carrière longue l'ouvrait à cinquante-huit, en 2020.
    ([(PRIVE, 1976, 1), (AIDE_SOIGNANT, 2004, 7)], 1962, 61.0, CNRACL, DateMois(2021, 6), 167),
    # Depuis ses quinze ans et demi : à cinquante-neuf, en 2021, et non à cinquante-huit, que
    # la porte de 2023 ouvre avec huit trimestres de moins que celle de 2012.
    ([(PRIVE, 1977, 9), (AIDE_SOIGNANT, 2004, 7)], 1962, 61 + 6 / 12, CNRACL,
     DateMois(2021, 6), 168),
    ([(PRIVE, 1977, 9), (AIDE_SOIGNANT, 2004, 7)], 1962, 61 + 7 / 12, CNRACL,
     DateMois(2021, 6), 168),
    # Il lui faut la durée de sa génération, 166 trimestres et huit de plus, et non la sienne.
    ([(PRIVE, 1969, 9), (AIDE_SOIGNANT, 1997, 1)], 1955, 58.0, CNRACL, DateMois(2012, 4), 164),
    # La porte de cinquante-six ans n'est à la fonction publique que depuis janvier 2008.
    ([(PRIVE, 1965, 9), (AIDE_SOIGNANT, 1995, 1)], 1951, 60.0, CNRACL, DateMois(2009, 12), 160),
    # Dix-sept ans de services après soixante ans : la durée de sa génération.
    ([(AIDE_SOIGNANT, 2004, 7)], 1960, 62.0, CNRACL, DateMois(2021, 6), 167),
    ([(AIDE_SOIGNANT, 2005, 7)], 1962, 62.0, CNRACL, DateMois(2022, 6), 168),
    # Seize ans à soixante-deux : l'âge légal ouvre le droit le premier.
    ([(AIDE_SOIGNANT, 2006, 1)], 1960, 64.0, CNRACL, DateMois(2022, 1), 167),
    # Égoutier douze ans et demi : aucun âge avant la réforme, que l'âge légal.
    ([(SEDENTAIRE_TERRITORIAL, 1985, 1), (EGOUTIER, 1990, 1),
      (SEDENTAIRE_TERRITORIAL, 2002, 7)], 1960, 64.0, CNRACL, DateMois(2022, 1), 167),
    ([(SEDENTAIRE_TERRITORIAL, 1985, 1), (EGOUTIER, 1990, 1),
      (SEDENTAIRE_TERRITORIAL, 2002, 7)], 1962, 62.0, CNRACL, DateMois(2023, 9), 168),
    # En fonction, douze ans d'égouts en 2017 et trente-deux de services en juin 2021.
    ([(SEDENTAIRE_TERRITORIAL, 1989, 7), (EGOUTIER, 2005, 7)], 1966, 56.0, CNRACL,
     DateMois(2021, 6), 168),
], ids=["policier_entre_a_vingt_huit_ans", "limite_d_age_d_abord", "age_anticipe_d_abord",
        "aide_soignant_de_1962", "aide_soignant_au_31_decembre", "policier_au_31_decembre",
        "carriere_longue_d_abord", "carriere_longue_en_aout_2023",
        "carriere_longue_en_septembre_2023", "carriere_longue_de_sa_generation",
        "carriere_longue_en_janvier_2008",
        "apres_soixante_ans", "apres_soixante_ans_en_2024", "age_legal_d_abord",
        "egoutier_de_1960", "egoutier_de_1962", "egoutier_en_fonction"])
def test_la_duree_est_celle_de_l_annee_ou_l_age_et_les_services_sont_reunis(
        simulateur, metiers, naissance, liquidation, regime, depuis, trimestres):
    """La durée des classés nés avant les marches de 2023 est « celle applicable avant »
    elles (loi n° 2023-270, article 10, XXIV, B) : à qui remplit « les conditions de
    liquidation d'une pension avant l'âge de soixante ans », celle « des fonctionnaires
    atteignant cet âge l'année à compter de laquelle la liquidation peut intervenir »
    (L. 13, III), l'âge atteint et les services faits ; aux autres, celle de leur
    génération : 167 trimestres aux nés de 1960, 168 aux nés de 1962 (L. 161-17-3 du code
    de la sécurité sociale de 2014), et non les 169 que le A leur donne ailleurs."""
    carriere = _carriere(simulateur, metiers, naissance, liquidation)
    periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
    moteur = simulateur.scenario_actuel
    assert ouvrir.mois_ouverture_des_droits(moteur, periode, carriere) == depuis.rang
    assert ouvrir.duree_requise(moteur, periode, carriere)[0] == trimestres


def test_la_decote_est_celle_de_l_annee_ou_les_services_sont_faits(simulateur):
    """Jusqu'en 2019, l'âge où la décote s'annule est la limite d'âge « moins » des
    trimestres, selon l'« Année au cours de laquelle sont réunies les conditions
    mentionnées au I et au II de l'article L. 24 » (loi n° 2003-775, article 66, III).
    L'aide-soignant né en janvier 1959 a cinquante-six ans et sept mois en 2015, à cinq
    trimestres de moins, mais ses dix-sept ans de services en juin 2019, à un trimestre :
    soixante et un ans et sept mois, moins trois."""
    carriere = _carriere(
        simulateur, [(AIDE_SOIGNANT, 2002, 7)], naissance=1959, liquidation=61.0)
    periode = simulateur.catalogue[CNRACL].a_la_date(date_d_effet(carriere))
    taux, age, _ = liquider.decote_opposable(
        simulateur.scenario_actuel, periode, carriere, carriere.annee_liquidation)
    assert (taux, age) == (0.0125, pytest.approx(61 + 4 / 12, abs=0.01))


def test_l_ancien_policier_a_la_surcote_de_la_categorie_active(simulateur):
    """La surcote court de l'âge anticipé « augmenté de cinq années » pour qui part
    au titre de la catégorie active (loi n° 2023-270, article 10, XXIV, D, 2°) :
    soixante-deux ans et neuf mois à l'ancien policier de 1968, qui a vingt-deux
    ans de services, et non l'âge légal de sa génération."""
    carriere = _carriere(
        simulateur, [(POLICIER, 1990, 1), (PRIVE, 2012, 1)], naissance=1968)
    periode = simulateur.catalogue[ETAT].a_la_date(date_d_effet(carriere))
    assert ouvrir.age_surcote(simulateur.scenario_actuel, periode, carriere) == 62.75


@pytest.mark.parametrize("entree, interruptions, attendu", [
    (1985, {1985: "service_militaire"}, 52.0),
    (1986, {}, 57.0),
], ids=["un_an_de_service_militaire", "sans_lui"])
def test_le_service_militaire_obligatoire_compte_a_la_duree_de_la_police(
        simulateur, entree, interruptions, attendu):
    """« vingt-sept années de services super-actifs, déduction faite, le cas échéant,
    de la durée des services militaires obligatoires » (L. 24, I, 1°). Vingt-quatre
    ans et demi de police, de 1986 à juin 2010 : avec un an sous les drapeaux, les
    vingt-cinq ans d'avant la loi de 2010 sont atteints en 2009, et suffisent
    (décret n° 2011-2103, article 6)."""
    carriere = _carriere(simulateur, [(POLICIER, entree, 1), (PRIVE, 2010, 7)],
                         naissance=1965, liquidation=59.0, interruptions=interruptions)
    assert _droit(simulateur, carriere)[0] == attendu


def test_la_pension_unique_n_a_qu_un_age(simulateur):
    """Deux ans salarié, dix-sept de travaux insalubres, puis territorial : la CNRACL
    sert une pension unique pour l'ensemble des services publics, à son âge à elle,
    soixante-quatre ans, et le fonds des ouvriers de l'État n'en ouvre pas sa part à
    cinquante-neuf."""
    carriere = _carriere(
        simulateur, [(PRIVE, 2000, 1), (OUVRIER_INSALUBRE, 2002, 1),
                     (SEDENTAIRE_TERRITORIAL, 2019, 1)], liquidation=59.0)
    assert _droit(simulateur, carriere, OUVRIERS) is None
    [ouverture] = [depart.date for depart in departs.departs(simulateur.scenario_actuel, carriere)
                   if {CNRACL, OUVRIERS} <= depart.regimes]
    assert ouverture == DateMois(2044, 2)


@pytest.mark.parametrize("metiers, liquidation, annee", [
    ([(POLICIER, 1985, 9), (PRIVE, 2007, 9)], 50.0, 1965 + 57),
    ([(POLICIER, 1983, 1), (PRIVE, 2010, 1)], 58.0, 1965 + 57),
    ([(POLICIER, 1983, 1), (PRIVE, 2010, 1)], 59.0, 1965 + 57),
    ([(POLICIER, 1985, 1), (PRIVE, 2012, 1)], 58.0, 1999),
    ([(POLICIER, 1985, 1), (PRIVE, 2012, 1)], 59.0, 1999),
    ([(POLICIER, 1985, 9)], 50.0, 2000),
], ids=["vingt_deux_ans", "partie_en_2010_avant_la_reforme", "partie_en_2010_depuis",
        "partie_en_2012_avant_la_reforme", "partie_en_2012_depuis", "en_fonction"])
def test_la_mere_de_trois_enfants_a_la_duree_de_l_age_que_ses_services_lui_ouvrent(
        simulateur, metiers, liquidation, annee):
    """Policière née en 1965, ses trois enfants avant 2012 (loi n° 2010-1330, article 44).
    Au 1er janvier 2011, qui est encore dans la police est « à moins de cinq années » de ses
    cinquante ans, « l'âge d'ouverture des droits à pension applicable avant l'entrée en
    vigueur » de la loi (IV, 2°) : elle garde l'année de ses quinze ans de services, qu'elle
    finisse ou non sa carrière dans son corps. L'ancienne policière n'avait plus alors que
    l'âge de la catégorie active, cinquante-cinq ans : la durée est celle de l'année où elle
    en atteint le nouveau, cinquante-sept ans (IV, premier alinéa), et non soixante ans.
    L'âge minoré que la loi du 14 avril 2023 ouvre depuis à « l'ancien fonctionnaire » n'y
    change rien."""
    carriere = _carriere(
        simulateur, metiers, naissance=1965, liquidation=liquidation, sexe="F",
        nombre_enfants=3, naissances_enfants=("1990-03-01", "1992-03-01", "1994-03-01"))
    periode = simulateur.catalogue[ETAT].a_la_date(date_d_effet(carriere))
    depart = ouvrir.depart_parent_trois_enfants(simulateur.scenario_actuel, periode, carriere)
    assert depart.annee_des_parametres == annee


@pytest.mark.parametrize("metiers, naissance, liquidation, annee, ancien_calcul", [
    # Aide-soignante depuis 2000, quinze ans de services actifs en 2014, à cinquante-cinq ans.
    ([(SEDENTAIRE_TERRITORIAL, 1985, 1), (AIDE_SOIGNANT, 2000, 1)], 1960, 58.0, 1999, True),
    # Entrée aux égouts en 2012, et l'âge minoré, cinquante-deux ans, en 2016.
    ([(SEDENTAIRE_TERRITORIAL, 1990, 1), (EGOUTIER, 2012, 1)], 1964, 60.0, 1964 + 52, False),
    # Aide-soignante dix ans, sédentaire, puis de nouveau aide-soignante en 2012.
    ([(AIDE_SOIGNANT, 1985, 1), (SEDENTAIRE_TERRITORIAL, 1995, 1), (AIDE_SOIGNANT, 2012, 1)],
     1960, 60.0, 1960 + 57, False),
    # La même, salariée du privé au 1er janvier 2011.
    ([(SEDENTAIRE_TERRITORIAL, 1980, 1), (AIDE_SOIGNANT, 1990, 1), (PRIVE, 2000, 1),
      (AIDE_SOIGNANT, 2012, 1)], 1960, 60.0, 1960 + 57, False),
    # Égoutière encore au 1er janvier 2011, qu'elle quitte en juillet.
    ([(EGOUTIER, 1980, 1), (SEDENTAIRE_TERRITORIAL, 2011, 7)], 1962, 58.0, 1994, True),
    # Ancienne égoutière depuis décembre 2010 : l'âge des services actifs, en 2017.
    ([(EGOUTIER, 1980, 1), (PRIVE, 2010, 12)], 1962, 58.0, 1962 + 57, False),
    # Aide-soignante quinze ans juste, de 1997 à 2011 : les quinze d'avant la loi.
    ([(SEDENTAIRE_TERRITORIAL, 1985, 1), (AIDE_SOIGNANT, 1997, 1),
      (SEDENTAIRE_TERRITORIAL, 2012, 1)], 1960, 58.0, 1999, True),
    # Égoutière onze ans, et trente de services : les dix et les trente d'avant la loi.
    ([(SEDENTAIRE_TERRITORIAL, 1983, 1), (EGOUTIER, 2002, 1)], 1964, 49.0, 1997, True),
    # Égoutière jusqu'à cinquante et un ans : l'âge d'avant la loi était cinquante.
    ([(SEDENTAIRE_TERRITORIAL, 1983, 1), (EGOUTIER, 2002, 1), (PRIVE, 2016, 6)],
     1965, 58.0, 1997, True),
], ids=["aide_soignante_en_2011", "egoutiere_depuis_2012", "aide_soignante_depuis_2012",
        "salariee_en_2011", "egoutiere_jusqu_en_juin_2011", "egoutiere_jusqu_en_novembre_2010",
        "aide_soignante_quinze_ans", "egoutiere_trente_ans", "egoutiere_jusqu_a_51_ans"])
def test_l_age_d_avant_2011_est_celui_de_l_emploi_que_la_mere_tenait_alors(
        simulateur, metiers, naissance, liquidation, annee, ancien_calcul):
    """« Aux pensions des fonctionnaires civils et des militaires qui, au plus tard le
    1er janvier 2011, sont à moins de cinq années ou ont atteint l'âge d'ouverture des
    droits à pension applicable avant l'entrée en vigueur de la présente loi » (loi
    n° 2010-1330, article 44, IV, 2°) : cinquante-cinq ans après quinze ans de services
    actifs, cinquante à l'égoutière après dix d'égouts et trente de services, durées que
    l'article 35 de la même loi relève ensuite. L'emploi classé où elle entre après ce jour ne
    lui rend pas l'ancien calcul. La durée est alors celle de l'année où elle atteint « l'âge
    prévu au I de l'article 22 », cinquante-sept ans, ou cinquante-deux à l'égoutière."""
    carriere = _carriere(
        simulateur, metiers, naissance, liquidation, sexe="F",
        nombre_enfants=3, naissances_enfants=("1990-03-01", "1992-03-01", "1994-03-01"))
    periode = simulateur.catalogue[CNRACL].a_la_date(date_d_effet(carriere))
    depart = ouvrir.depart_parent_trois_enfants(simulateur.scenario_actuel, periode, carriere)
    assert (depart.annee_des_parametres, depart.ancien_calcul) == (annee, ancien_calcul)
