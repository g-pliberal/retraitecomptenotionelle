"""Le départ anticipé des parents aux industries électriques et gazières.

L'annexe 3 du statut national (article 16, I, 3° à 5°, rédactions de 2008) ouvre la pension, après
quinze ans de services, à cinquante-neuf ans au parent d'un enfant et à cinquante-sept ans à celui de
deux, nés avant le 1er juillet 2008 ; « sans condition d'âge » à celui de trois enfants, ou d'un
enfant invalide à 80 %. Le décret du 18 mars 2011 éteint les deux premiers (article 45) : l'âge
remonte de six ou dix mois par an depuis 2017, jusqu'à celui des autres agents (VI), et les trois
enfants comme les quinze ans doivent être là avant 2017 (VII). Un enfant ou deux se cumulent avec
l'abaissement des services actifs, et tous décident de la durée requise et de la décote.

Les attendus sont ceux de la caisse, recopiés ici : circulaires de la CNIEG n° 2024/11 (un ou deux
enfants), 2024/10 (trois enfants), toutes deux du 13 mars 2024, 2024/15 (la décote, 30 octobre 2024)
et 2024-04 (la surcote), et note de la CNIEG au Conseil d'orientation des retraites de mai 2016
(annexe 1), lues le 27 décembre 2026. Le modèle présume de la mère seule qu'elle a interrompu son
activité pour chaque enfant : les pères des exemples y sont des mères.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.calendrier import DateMois, date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, ouvrir

IEG = "agent_ieg"
PRIVE = "salarie_prive_non_cadre"
TAUX_DU_DETAIL = re.compile(r"× taux ([0-9]+[.,][0-9]+) ?%")


def _ans(ans: int, mois: int = 0) -> float:
    return ans + mois / 12


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _mere(simulateur, naissance, entree, enfants=(), actifs=0, depart=(2040, 1), sortie=None,
          sexe="F", avant=None, **options):
    """L'agente née ce jour-là, entrée aux IEG ce mois-là, mère d'enfants nés ces jours-là, partie à
    la retraite ce mois-là : sa carrière, et la période de sa pension. Sans rien dire, une carrière
    de bureau, et aucune activité `avant`."""
    annee, mois, jour = (*naissance, 1)[:3]
    ne = DateMois(annee, mois)

    def age(date):
        return (DateMois(*date).rang - ne.rang) / 12

    metiers = [Metier(IEG, age(entree))]
    if avant is not None:
        metiers.insert(0, Metier(avant, 20))
    if sortie is not None:
        metiers.append(Metier(PRIVE, age(sortie)))
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=mois, jour_naissance=jour, sexe=sexe,
        age_liquidation=age(depart) - (jour > 1) / 12, macro=simulateur.macro, metiers=metiers,
        nombre_enfants=len(enfants), naissances_enfants=tuple(enfants),
        invalidite={"services_actifs_ieg": float(actifs)}, **options)
    assert carriere.date_liquidation == DateMois(*depart)
    return carriere, simulateur.catalogue["ieg"].a_la_date(date_d_effet(carriere))


def _ouverture(simulateur, *agente, **options) -> tuple[float, DateMois]:
    """L'âge où le droit s'ouvre, et le mois dont se lisent la durée requise et la décote."""
    carriere, periode = _mere(simulateur, *agente, **options)
    moteur = simulateur.scenario_actuel
    return (ouvrir.age_ouverture(moteur, periode, carriere),
            DateMois.depuis_rang(ouvrir.mois_ouverture_des_droits(moteur, periode, carriere)))


def _parametres(simulateur, *agente, **options) -> tuple[int, float]:
    """La durée requise, et l'âge de référence de la décote avant les trimestres que l'année en
    retranche."""
    carriere, periode = _mere(simulateur, *agente, **options)
    moteur = simulateur.scenario_actuel
    return (ouvrir.duree_requise(moteur, periode, carriere)[0],
            pytest.approx(ouvrir.age_taux_plein(moteur, periode, carriere)))


def _taux(simulateur, *agente, **options) -> float:
    """Le taux de la pension du régime, en pour cent."""
    carriere, _ = _mere(simulateur, *agente, **options)
    detail = next(pension.detail for pension
                  in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                  if pension.regime == "ieg")
    return float(TAUX_DU_DETAIL.search(detail).group(1).replace(",", "."))


# -- un ou deux enfants : l'âge ---------------------------------------------------------------

#: L'âge d'ouverture sans enfant, avec un enfant, avec deux : jusqu'à 1962, le tableau « Agent
#: totalisant 15 ans de services au 31/12/2016 » de la note de mai 2016, une fois l'âge atteint en
#: 2017 ou après ; ensuite, celui de l'article 45, V, 1° et VI, dans la rédaction du 1er janvier 2025.
AGES = {
    1956: (_ans(60), _ans(59), _ans(57)),
    1957: (_ans(60, 4), _ans(59), _ans(57)),
    1958: (_ans(60, 8), _ans(59, 6), _ans(57)),
    1959: (_ans(61), _ans(60), _ans(57)),
    1960: (_ans(61, 4), _ans(60, 6), _ans(57, 10)),
    1961: (_ans(61, 8), _ans(61), _ans(58, 8)),
    1962: (_ans(62), _ans(61, 6), _ans(59, 6)),
    1963: (_ans(62, 3), _ans(62), _ans(60, 4)),
    1964: (_ans(62, 6), _ans(62, 6), _ans(61, 2)),
    1965: (_ans(62, 9), _ans(62, 9), _ans(62)),
    1966: (_ans(63), _ans(63), _ans(62, 10)),
    1967: (_ans(63, 3), _ans(63, 3), _ans(63, 3)),
}


@pytest.mark.parametrize("generation", AGES)
def test_l_age_du_parent_d_un_ou_de_deux_enfants_suit_sa_generation(simulateur, generation):
    """Au premier et au dernier mois de sa génération, entrée aux IEG à vingt-deux ans."""
    enfants = (f"{generation + 28}-05-10", f"{generation + 31}-05-10")
    for mois in (1, 12):
        lus = [_ouverture(simulateur, (generation, mois), (generation + 22, mois), enfants[:nombre])[0]
               for nombre in (0, 1, 2)]
        assert lus == pytest.approx(AGES[generation]), mois


@pytest.mark.exterieure("CNIEG, circulaire n° 2024/11, paragraphes 2 et 3")
@pytest.mark.parametrize("naissance, entree, enfants, actifs, age, ouverture", [
    # Madame A, un enfant, quinze ans de services en février 2018 : « 61 ans […] le 17 juin 2022 ».
    ((1961, 6, 17), (2003, 3), ("1990-05-10",), 0, 61, (2022, 6)),
    # Madame B, deux enfants, quinze ans en mai 2021 : « 62 ans […] le 17 juin 2027 ».
    ((1965, 6, 17), (2006, 6), ("1993-05-10", "1996-05-10"), 0, 62, (2027, 6)),
    # Monsieur X, deux enfants, six ans de services actifs avant 2017 : « 60-3-2 = 55 ans […] le 15
    # juin 2016 ».
    ((1961, 6, 15), (1990, 1), ("1993-05-10", "1996-05-10"), 6, 55, (2016, 6)),
    # Monsieur Y, de même : « 59 ans et 8 mois - 1 an et 8 mois = 58 ans […] le 12 septembre 2021 ».
    ((1963, 9, 12), (1990, 1), ("1993-05-10", "1996-05-10"), 6, 58, (2021, 9)),
])
def test_les_exemples_de_la_caisse_pour_un_ou_deux_enfants(simulateur, naissance, entree, enfants,
                                                           actifs, age, ouverture):
    """Circulaire n° 2024/11, § 2 et 3."""
    lu, mois = _ouverture(simulateur, naissance, entree, enfants, actifs)
    assert (lu, mois) == (pytest.approx(age), DateMois(*ouverture))


@pytest.mark.parametrize("entree, enfants, options, age", [
    # « Nés […] avant le 1er juillet 2008 » : la née en 1962 a deux enfants, ou un seul.
    ((1984, 1), ("1998-05-10", "2008-06-30"), {}, _ans(59, 6)),
    ((1984, 1), ("1998-05-10", "2008-07-01"), {}, _ans(61, 6)),
    # « Et avant la cessation d'activité dans les IEG », partie dans le privé en 2000.
    ((1984, 1), ("1998-05-10", "1999-12-31"), {"sortie": (2000, 1)}, _ans(59, 6)),
    ((1984, 1), ("1998-05-10", "2000-01-02"), {"sortie": (2000, 1)}, _ans(61, 6)),
    # « Les enfants nés ou adoptés avant l'embauche dans les IEG sont pris en compte. »
    ((1995, 1), ("1988-05-10", "1991-05-10"), {}, _ans(59, 6)),
    # « Une durée minimale de services de quinze ans » : quatorze n'ouvrent rien.
    ((1984, 1), ("1988-05-10", "1991-05-10"), {"sortie": (1998, 1)}, 62),
    # L'interruption d'activité est présumée de la mère seule.
    ((1984, 1), ("1988-05-10", "1991-05-10"), {"sexe": "H"}, 62),
])
def test_quels_enfants_et_quels_services(simulateur, entree, enfants, options, age):
    """Circulaire n° 2024/11, § 2, d'une agente née en janvier 1962."""
    assert _ouverture(simulateur, (1962, 1), entree, enfants, **options)[0] == pytest.approx(age)


@pytest.mark.parametrize("naissance, metier, age, mois, duree", [
    # Cinquante-sept ans en mars 2010, au travail ailleurs quand ses enfants naissent : soixante ans.
    ((1953, 3, 15), PRIVE, 60, (2013, 3), 160),
    # « Ceux qui n'exerçaient pas d'activité professionnelle au moment de la naissance » (III).
    ((1953, 3, 15), None, 57, (2010, 3), 154),
    # Cinquante-sept ans en 2013 : la rédaction du 28 juin 2014 lui ouvre son droit ce jour-là.
    ((1956, 3, 15), PRIVE, _ans(58, 3), (2014, 6), 161),
    # Cinquante-sept ans en mars 2015 : comme toute mère de deux enfants.
    ((1958, 3, 15), PRIVE, 57, (2015, 3), 162),
])
def test_l_enfant_ne_quand_sa_mere_travaillait_ailleurs_compte_depuis_juin_2014(
        simulateur, naissance, metier, age, mois, duree):
    """De juillet 2008 au 27 juin 2014, la mère interrompt « des services effectués dans les industries
    électriques et gazières » ; ensuite, son « activité » (annexe 3, article 13, II). Entrée aux IEG en
    janvier 1985, ses deux enfants nés avant."""
    carriere, periode = _mere(simulateur, naissance, (1985, 1), ("1976-05-10", "1979-05-10"),
                              depart=(2018, 4), avant=metier)
    moteur = simulateur.scenario_actuel
    assert ouvrir.age_ouverture(moteur, periode, carriere) == pytest.approx(age)
    assert DateMois.depuis_rang(
        ouvrir.mois_ouverture_des_droits(moteur, periode, carriere)) == DateMois(*mois)
    assert ouvrir.duree_requise(moteur, periode, carriere)[0] == duree


@pytest.mark.parametrize("depart", [(2012, 6), (2013, 6)])
def test_la_mere_garde_la_duree_du_droit_ouvert_avant_2008(simulateur, depart):
    """Trois enfants, dont deux d'avant son entrée, quand elle était artisane, et quinze ans de services en
    mai 2006 : son droit s'est ouvert sous le règlement d'alors, qui les comptait tous. Elle doit la durée
    de ce mois-là, 150 trimestres, même partie en juin 2013, quand la règle ne retient plus que le dernier
    et que ses services actifs lui ouvrent un autre droit, à cinquante-quatre ans."""
    agente = ((1959, 6), (1991, 6), ("1982-12-28", "1986-05-28", "1995-11-15"))
    options = {"depart": depart, "avant": "artisan", "actifs": 22}
    assert _ouverture(simulateur, *agente, **options) == (_ans(47), DateMois(2006, 5))
    assert _parametres(simulateur, *agente, **options)[0] == 150


def test_l_age_des_deux_enfants_ne_remonte_plus_apres_2023(simulateur):
    """L'agente aux dix-sept ans de services actifs, née en 1968, a cinquante-sept ans en 2025,
    au-delà du calendrier du VI : elle garde l'âge de ses services."""
    enfants = ("1996-05-10", "1999-05-10")
    assert _ouverture(simulateur, (1968, 1), (1990, 1), enfants, 17)[0] == pytest.approx(_ans(57, 3))


# -- un ou deux enfants : la durée requise et la décote ---------------------------------------

@pytest.mark.parametrize("naissance, entree, enfants, actifs, parametres", [
    # Les agents de la circulaire n° 2024/11. X : 163 trimestres « du 01/07/2015 au 30/06/2016 », et
    # cinquante-cinq ans et cinq ans ; Y : 168 en 2021 ; A : après soixante ans, sa génération, 168.
    ((1961, 6, 15), (1990, 1), ("1993-05-10", "1996-05-10"), 6, (163, 60)),
    ((1963, 9, 12), (1990, 1), ("1993-05-10", "1996-05-10"), 6, (168, 63)),
    ((1961, 6, 17), (2003, 3), ("1990-05-10",), 0, (168, 66)),
    # B ouvre son droit depuis 2025 à un autre titre que ses services : 170 trimestres pour 1965, et
    # « l'âge minimum d'ouverture de droit majoré de 3 ans » (circulaire n° 2024/15, § 3.2).
    ((1965, 6, 17), (2006, 6), ("1993-05-10", "1996-05-10"), 0, (170, 65)),
])
def test_la_duree_et_la_decote_du_parent_sont_du_mois_ou_son_droit_s_ouvre(
        simulateur, naissance, entree, enfants, actifs, parametres):
    """« Ses paramètres de liquidation sont définitivement fixés à la DOD et ce quelle que soit sa
    date de départ » (circulaire n° 2024/11, § 3) ; les durées et les âges sont ceux des tableaux de
    la circulaire n° 2024/15, § 3."""
    assert _parametres(simulateur, naissance, entree, enfants, actifs) == parametres


def test_les_trimestres_d_apres_le_droit_du_parent_bornent_sa_decote(simulateur):
    """« Ce maximum étant réduit […] du nombre de trimestres […] cotisés et effectués au-delà de
    l'âge auquel le droit à pension est ouvert » (article 10, I, 2°). Née en janvier 1960, mère de
    deux enfants, entrée en janvier 1999 : cinquante-sept ans et dix mois en novembre 2017, 165
    trimestres et 1 % (circulaire n° 2024/15, § 3.1). Partie en janvier 2022, elle est à deux
    trimestres de soixante-deux ans et dix mois moins sept trimestres, passés : aucune décote. En
    novembre 2019, il lui en manque cinq par l'âge, et par la durée 165 − 150 − 8 = 7."""
    agente = ((1960, 1), (1999, 1), ("1988-05-10", "1991-05-10"))
    assert _taux(simulateur, *agente, depart=(2022, 1)) == pytest.approx(75)
    assert _taux(simulateur, *agente, depart=(2019, 11)) == pytest.approx(75 * (1 - 0.05), abs=1e-3)


# -- trois enfants -----------------------------------------------------------------------------

#: Madame X de la circulaire n° 2024/10, née en 1973, puis celle de 1964 et Madame Y, née en 1958 :
#: quinze ans de services « le 21 juin 2011 ».
X_1973 = ((1973, 7, 11), (1996, 7), ("2003-05-10", "2005-05-10", "2010-05-10"))
X_1964 = ((1964, 7, 11), (1996, 7), ("1993-05-10", "1995-05-10", "2008-10-10"))
Y_1958 = ((1958, 6, 11), (1996, 7), ("1980-10-15", "1985-01-12", "2008-08-03"))
#: Madame X de la circulaire n° 2024/15, § 7, née en 1963, embauchée en 1988 ; ses enfants, qui
#: décideraient aussi au titre de deux, sont ici nés après 2008, comme l'exemple l'ignore.
X_1963 = ((1963, 2, 5), (1988, 1), ("1989-05-10", "1993-05-10", "1998-05-10"))
X_1963_APRES_2008 = (*X_1963[:2], ("2009-05-10", "2011-05-10", "2013-05-10"), 9)


@pytest.mark.parametrize("agente, age", [
    (X_1973, _ans(37, 11)), (X_1964, _ans(46, 11)), (Y_1958, _ans(53)), (X_1963, _ans(39, 10)),
    (X_1963_APRES_2008, _ans(50, 4)),
])
def test_le_parent_de_trois_enfants_part_a_tout_age(simulateur, agente, age):
    """Dès le mois qui suit celui où ses trois enfants et ses quinze ans de services sont là
    (article 45, VII ; circulaire n° 2024/10, § 2)."""
    assert _ouverture(simulateur, *agente)[0] == pytest.approx(age)


@pytest.mark.exterieure("CNIEG, circulaire n° 2024/10, paragraphe 3, et n° 2024/15, paragraphe 7")
@pytest.mark.parametrize("agente, depart, mois, parametres, taux", [
    # Partie avant 2017 : « ceux en vigueur à sa DOD, soit au 21 juin 2011. […] 156 trimestres et le
    # taux de décote est de 0,125 %. Son âge d'annulation de la décote est fixé à 58 ans (57 ans au
    # titre de parent de 2 enfants + 4 trimestres) », cinq ans moins seize trimestres. À quarante-deux
    # ans, il lui manque au plus 156 − 150 = 6 trimestres.
    (X_1973, (2016, 6), (2011, 6), (156, 62), 75 * (1 - 6 * 0.00125)),
    # Partie depuis 2017 : « ceux en vigueur à la date de ses 60 ans, soit le 11 juillet 2024. […] 169
    # trimestres et le taux de décote est de 1,250 %. […] 66 ans et 2 mois (61 ans et 2 mois au titre
    # de parent de 2 enfants + 20 trimestres) », 169 − 150 = 19 au plus.
    (X_1964, (2018, 6), (2024, 7), (169, _ans(66, 2)), 75 * (1 - 19 * 0.0125)),
    # « Mais Madame Y a deux enfants nés avant le 1er juillet 2008. […] 57 ans […] le 11 juin 2015. À
    # cette date, […] 162 trimestres et le taux de décote est de 0,625 %. […] 59 ans et 6 mois », cinq
    # ans moins dix trimestres. Elle part après.
    (Y_1958, (2022, 6), (2015, 6), (162, 62), 75),
    # Partie avant 2017, la date de ses conditions : pas de décote à un droit ouvert avant juillet
    # 2010, donc aucun âge où elle s'annule.
    (X_1963, (2016, 12), (2002, 12), (150, None), 75),
    # « Cependant, […] Madame X remplit le jour de la liquidation […] les conditions pour
    # l'anticipation de 3 années au titre des services actifs. […] 58 ans et 4 mois, le 05/06/2021 :
    # 168 trimestres ; 1,25 % ; 58 ans et 4 mois + 16 trimestres = 62 ans et 4 mois ». Partie à
    # cinquante-neuf ans, quatorze trimestres par l'âge.
    (X_1963_APRES_2008, (2022, 3), (2021, 6), (168, _ans(63, 4)), 75 * (1 - 14 * 0.0125)),
])
def test_les_exemples_de_la_caisse_pour_trois_enfants(simulateur, agente, depart, mois, parametres,
                                                      taux):
    """Circulaires n° 2024/10, § 3, et 2024/15, § 7."""
    assert _ouverture(simulateur, *agente, depart=depart)[1] == DateMois(*mois)
    duree, reference = _parametres(simulateur, *agente, depart=depart)
    assert duree == parametres[0]
    assert parametres[1] is None or reference == parametres[1]
    assert _taux(simulateur, *agente, depart=depart) == pytest.approx(taux, abs=1e-3)


def test_madame_x_garde_aussi_le_cumul_de_deux_enfants_et_de_ses_services(simulateur):
    """« Le cumul de l'abaissement de l'âge pour services actifs et insalubres est possible avec
    l'anticipation […] parent d'un ou de deux enfants » (circulaire n° 2024/10, § 3) : la même, ses
    enfants nés en 1989, 1993 et 1998, a cinquante-sept ans en 2020 ; cinquante-huit ans et quatre
    mois moins un an et huit mois, elle ouvre ce droit-là le 5 octobre 2019, à 167 trimestres."""
    agente = (*X_1963, 9)
    assert _ouverture(simulateur, *agente, depart=(2022, 3))[1] == DateMois(2019, 10)
    assert _parametres(simulateur, *agente, depart=(2022, 3)) == (167, _ans(61, 8))


def test_le_droit_ouvert_par_le_troisieme_enfant_attend_les_deux_mois_d_interruption(simulateur):
    """« Dès lors que la dernière condition à remplir est celle liée aux enfants, la date d'ouverture
    du droit à pension est fixée […] le dernier jour des deux mois d'interruption » (circulaire n°
    2024/08, § 6). Quinze ans faits en décembre 2009, le troisième enfant né le 15 juin 2010 : le 17
    juillet 2010, 155 trimestres, 0,125 % et quatre trimestres (circulaire n° 2024/15, § 3.1), et non
    juin, sans décote."""
    agente = ((1975, 1, 15), (1995, 1), ("2003-05-10", "2006-05-10", "2010-06-15"))
    assert _ouverture(simulateur, *agente, depart=(2012, 1))[1] == DateMois(2010, 7)
    assert _parametres(simulateur, *agente, depart=(2012, 1)) == (155, 62)
    assert _taux(simulateur, *agente, depart=(2012, 1)) == pytest.approx(
        75 * (1 - 5 * 0.00125), abs=1e-3)


@pytest.mark.parametrize("dernier, mois", [
    # L'interruption part au plus tôt du 30 décembre, du 31, ou du 1er janvier : elle s'achève le 28
    # février, qui n'a ni 30 ni 31.
    ("2010-01-27", (2010, 2)), ("2010-01-28", (2010, 2)), ("2010-01-29", (2010, 2)),
    ("2010-01-30", (2010, 3)),
])
def test_deux_mois_de_date_a_date_finissent_au_plus_tard_avec_fevrier(simulateur, dernier, mois):
    """Le troisième enfant né fin janvier 2010, quinze ans faits en décembre 2009 : « une durée minimale
    de deux mois, appréciée de date à date » (circulaire n° 2024/08, § 2), un délai qui, sans quantième
    identique, « expire le dernier jour du mois » (code de procédure civile, article 641)."""
    agente = ((1975, 1, 15), (1995, 1), ("2003-05-10", "2006-05-10", dernier))
    assert _ouverture(simulateur, *agente, depart=(2012, 1))[1] == DateMois(*mois)


def test_la_duree_ne_se_lit_pas_avant_que_le_droit_s_ouvre(simulateur):
    """Née en janvier 1965, entrée en janvier 1993, deux ans de congé parental : quinze ans avec lui en
    décembre 2007, mais « l'agent doit totaliser quinze ans de service » jusqu'à la réforme (annexe 3,
    article 3, § 2, rédaction de 1946). Son droit s'ouvre le 1er juillet 2008, à 151 trimestres
    (article 45, I)."""
    agente = ((1965, 1), (1993, 1), ("1994-05-10", "1996-05-10", "1998-05-10"))
    conge = {"interruptions": {1999: "education_enfant", 2000: "education_enfant"}}
    assert _ouverture(simulateur, *agente, depart=(2016, 1), **conge)[1] == DateMois(2008, 7)
    assert _parametres(simulateur, *agente, depart=(2016, 1), **conge)[0] == 151


def test_la_surcote_du_parent_de_trois_enfants_court_apres_sa_duree_a_lui(simulateur):
    """Madame H, née le 10 mars 1958, 154 trimestres aux IEG et 12 de bonification, part le 1er juin
    2019 : « 162 trimestres (au 10/03/2015, date de son 57ème anniversaire pour une anticipation
    acquise au titre de parents de 2 enfants) », et ses trimestres « du 11/11/2018 (lendemain de ses
    60 ans et 8 mois) au 31/05/2019, soit 2 trimestres » (circulaire n° 2024-04, § 3)."""
    agente = ((1958, 3, 10), (1980, 12), ("1985-05-10", "1988-05-10", "1991-05-10"))
    assert _parametres(simulateur, *agente, depart=(2019, 6))[0] == 162
    assert _taux(simulateur, *agente, depart=(2019, 6)) == pytest.approx(75 * 1.025, abs=1e-3)


@pytest.mark.parametrize("entree, dernier, age", [
    # Quinze ans faits en décembre 2016 ; le troisième enfant né le 29 novembre, deux mois
    # d'interruption au plus tôt le 31 décembre : le droit reste.
    ((2002, 1), "2010-05-10", 37), ((1999, 1), "2016-11-29", 37),
    # En janvier 2017, l'un ou l'autre : l'âge des autres agents.
    ((2002, 2), "2010-05-10", 64), ((1999, 1), "2016-11-30", 64),
])
def test_les_trois_enfants_et_les_quinze_ans_sont_d_avant_2017(simulateur, entree, dernier, age):
    """« L'ensemble des conditions ci-après doivent être réunies avant le 1er janvier 2017 »,
    l'interruption d'activité comprise (circulaire n° 2024/10, § 2), qui dure deux mois « de date à
    date », au plus tôt depuis « le 1er jour de la 4ème semaine précédant la naissance » (n° 2024/08,
    § 2)."""
    lu, _ = _ouverture(simulateur, (1980, 1), entree, ("2005-05-10", "2007-05-10", dernier),
                       depart=(2045, 1))
    assert lu == pytest.approx(age)


def test_le_parent_de_trois_enfants_garde_apres_2025_les_regles_d_avant(simulateur):
    """« Ils bénéficient donc du maintien des paramètres en vigueur jusqu'au 31 décembre 2024, quelle
    que soit la date de leur 60ème anniversaire et la date d'effet de leur pension » (circulaire n°
    2024/15, § 7). Née en mars 1970, au bureau depuis janvier 1992, elle part en avril 2034 : les 171
    trimestres de « 2030-2031-2032 », soixante-deux ans et cinq ans, et la surcote depuis soixante-deux
    ans, huit trimestres. Sans ses trois enfants, 172 trimestres, soixante-quatre ans, et aucun."""
    agente = ((1970, 3, 15), (1992, 1))
    enfants = ("1998-05-10", "2001-05-10", "2004-05-10")
    depart = {"depart": (2034, 4)}
    assert _ouverture(simulateur, *agente, enfants, **depart)[1] == DateMois(2030, 3)
    assert _parametres(simulateur, *agente, enfants, **depart) == (171, 67)
    assert _taux(simulateur, *agente, enfants, **depart) == pytest.approx(75 * 1.10, abs=1e-3)
    assert _parametres(simulateur, *agente, enfants[:2], **depart) == (172, 67)
    assert _taux(simulateur, *agente, enfants[:2], **depart) == pytest.approx(75)


# -- l'enfant invalide ----------------------------------------------------------------------------

@pytest.mark.parametrize("entree, age, mois, parametres", [
    # Quinze ans fin 2006, fin 2019, fin 2026 : jamais éteint. Droit d'avant 2010 : ni 151 trimestres
    # ni décote ; puis les 167 de « 2019-2020 » ; depuis 2025, les 172 de sa génération, l'article 9-1
    # abrogé, et soixante-quatre ans et trois ans.
    ((1992, 1), 37, (2006, 12), (150, None)),
    ((2005, 1), 50, (2019, 12), (167, 67)),
    ((2012, 1), 57, (2026, 12), (172, 67)),
])
def test_le_parent_d_un_enfant_invalide_part_a_tout_age(simulateur, entree, age, mois, parametres):
    """« Sans condition d'âge, si l'agent a un enfant vivant âgé au minimum d'un an […] atteint d'une
    incapacité égale ou supérieure à 80 % » (article 16, I, 5°), et « l'âge minimum au plus tôt
    d'ouverture du droit correspond à l'âge d'ouverture du droit dont bénéficierait la personne si
    elle ne pouvait pas partir » à ce titre (circulaire n° 2024/15, § 4). Née en janvier 1970."""
    agente = ((1970, 1), entree, ("1998-05-10",))
    invalide = {"enfants_invalides": [{"enfant": 1, "depuis": None}]}
    assert _ouverture(simulateur, *agente, **invalide) == (pytest.approx(age), DateMois(*mois))
    duree, reference = _parametres(simulateur, *agente, **invalide)
    assert duree == parametres[0]
    assert parametres[1] is None or reference == parametres[1]


@pytest.mark.parametrize("depart", [(2016, 12), (2017, 1), (2020, 4)])
def test_l_age_de_reference_du_parent_d_un_enfant_invalide_est_celui_du_jour_de_son_droit(
        simulateur, depart):
    """L'âge de référence se lit « à la date d'ouverture du droit au plus tôt » (circulaire n° 2024/15,
    § 4), quel que soit le départ : l'article 45, VII, 2°, ne change cette date que pour trois enfants.
    Née en mars 1960, quinze ans de services en décembre 2011 : 157 trimestres, et cinquante-neuf ans
    au titre d'un enfant, plus cinq ans, comme Madame X, née en 1973, a « 57 ans au titre de parent de
    2 enfants » (circulaire n° 2024/10, § 3)."""
    agente = ((1960, 3, 15), (1997, 1), ("2000-05-10",))
    invalide = {"enfants_invalides": [{"enfant": 1, "depuis": None}]}
    assert _ouverture(simulateur, *agente, depart=depart, **invalide)[1] == DateMois(2011, 12)
    assert _parametres(simulateur, *agente, depart=depart, **invalide) == (157, 64)


@pytest.mark.parametrize("naissance, age", [("2006-12-31", 38), ("2007-01-02", 64)])
def test_l_enfant_invalide_est_ne_avant_la_fin_des_services(simulateur, naissance, age):
    """« Né de lui, adopté ou recueilli avant la cessation d'activité dans les industries électriques
    et gazières » : la même, entrée en janvier 1992, passée au privé en janvier 2007, ouvre son droit
    au mois qui suit le premier anniversaire de l'enfant, ou à l'âge des autres agents."""
    lu, _ = _ouverture(simulateur, (1970, 1), (1992, 1), ("1998-05-10", naissance), sortie=(2007, 1),
                       enfants_invalides=[{"enfant": 2, "depuis": None}])
    assert lu == pytest.approx(age)


# -- avant juillet 2008 -----------------------------------------------------------------------------

@pytest.mark.parametrize("actifs, enfants, age, mois", [
    (0, ("1975-05-10",), 59, (2007, 1)), (0, ("1975-05-10", "1978-05-10"), 57, (2005, 1)),
    (17, ("1975-05-10", "1978-05-10"), 52, (2000, 1)),
    # « L'agent mère de famille bénéficie des bonifications de service » dans les quinze ans (annexe 3,
    # article 3, § 2, rédaction de 1946) : douze ans de services et trois enfants.
    (0, ("1975-05-10", "1978-05-10", "1981-05-10"), 34, (1981, 12)),
])
def test_avant_2008_un_an_par_enfant_trois_ans_pour_deux_et_sans_age_pour_trois(
        simulateur, actifs, enfants, age, mois):
    """« Réduction de la condition d'âge : d'un an par enfant (3 ans pour 2 enfants aux IEG) » et
    « Sans condition d'âge : si au moins 3 enfants ou au moins 1 enfant invalide » (Conseil
    d'orientation des retraites, 28 mars 2007, document n° 2). Née en janvier 1948, entrée en 1970."""
    assert _ouverture(simulateur, (1948, 1), (1970, 1), enfants, actifs, depart=(2008, 1)) == (
        pytest.approx(age), DateMois(*mois))


@pytest.mark.parametrize("naissance, enfants, sortie, age, mois", [
    # Treize ans aux IEG : deux enfants en ajoutent trois, comme trois ; un seul, un seulement.
    ((1950, 1), ("1976-05-10", "1979-05-10", "1982-05-10"), (1988, 1), 37, (1986, 12)),
    ((1950, 1), ("1976-05-10", "1979-05-10"), (1988, 1), 57, (2007, 1)),
    # Le droit n'est pas là quand elle part, en avril 2008 : c'est la réforme de juillet qui l'ouvre.
    ((1948, 1), ("1976-05-10",), (1988, 1), _ans(60, 6), (2008, 4)),
    # Quatorze ans, et un enfant.
    ((1948, 1), ("1976-05-10",), (1989, 1), 59, (2007, 1)),
])
def test_avant_2008_les_enfants_comptent_dans_les_quinze_ans_de_services(simulateur, naissance,
                                                                         enfants, sortie, age, mois):
    """« Pour avoir droit aux prestations : pension proportionnelle, l'agent doit totaliser quinze ans
    de service […]. L'agent mère de famille bénéficie des bonifications de service » (annexe 3, article
    3, § 2, rédaction de 1946), « d'une année pour chaque enfant […] : trois ans pour deux enfants »
    (statut annoté, note 57). Aux IEG depuis janvier 1975, puis au privé."""
    assert _ouverture(simulateur, naissance, (1975, 1), enfants, sortie=sortie,
                      depart=(2008, 4)) == (pytest.approx(age), DateMois(*mois))


@pytest.mark.parametrize("enfants, actifs, age", [
    # Treize ans aux IEG, tous actifs : quatre ans d'abaissement, une fois les quinze ans faits avec
    # ceux des enfants, trois pour deux ; deux ans d'abaissement pour six années actives.
    (("1976-05-10", "1979-05-10"), 13, 53), (("1976-05-10", "1979-05-10"), 6, 55),
    # Un seul enfant : treize ans et un n'en font pas quinze, et rien n'avance ses soixante ans.
    (("1976-05-10",), 13, 60),
])
def test_avant_2008_les_services_actifs_avancent_aussi_l_age_que_les_enfants_ouvrent(
        simulateur, enfants, actifs, age):
    """Les services actifs abaissent l'âge « d'un an par tranche de 3 années » (statut annoté, note 56)
    de qui a droit à une pension, quinze ans de services, où « l'agent mère de famille bénéficie des
    bonifications de service » (annexe 3, article 3, § 2, rédaction de 1946). Née en janvier 1950, aux
    IEG de janvier 1975 à décembre 1987, puis au privé."""
    lu, _ = _ouverture(simulateur, (1950, 1), (1975, 1), enfants, actifs, sortie=(1988, 1),
                       depart=(2008, 4))
    assert lu == pytest.approx(age)


@pytest.mark.parametrize("enfants, duree", [
    # Treize ans et trois, 64 trimestres sur 150 ; sans enfant, la pension du régime général.
    (("1976-05-10", "1979-05-10", "1982-05-10"), "× taux 75.000% × 64/150"), ((), None),
])
def test_avant_2008_la_mere_de_trois_enfants_a_sa_pension_a_treize_ans_de_services(simulateur, enfants,
                                                                                   duree):
    """La même, née en 1947, partie en janvier 2007."""
    carriere, _ = _mere(simulateur, (1947, 1), (1975, 1), enfants, sortie=(1988, 1), depart=(2007, 1))
    pensions = {pension.regime: pension.detail for pension
                in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}
    assert ("ieg" in pensions) == (duree is not None)
    assert duree is None or duree in pensions["ieg"]


def test_la_mere_de_trois_enfants_part_a_cinquante_ans_en_1998(simulateur):
    """La même, sans décote, à 150 trimestres."""
    agente = ((1948, 1), (1970, 1), ("1975-05-10", "1978-05-10", "1981-05-10"))
    assert _taux(simulateur, *agente, depart=(1998, 1)) == pytest.approx(75)


# -- la majoration de la pension, où l'enfant invalide compte pour deux -------------------------------

def _majoration(simulateur, enfants, invalides, depart=(2030, 1), entree=(1990, 1), premier=1992,
                **options) -> float | None:
    """La majoration pour enfants que les IEG servent au départ, rapportée à leur pension : l'agente née
    en janvier 1966, entrée en janvier 1990, mère de tant d'`enfants`, nés tous les deux ans depuis le
    `premier`, dont les premiers sont `invalides`, chacun depuis le jour dit, ou sa naissance."""
    naissances = [f"{premier + 2 * rang}-05-10" for rang in range(enfants)]
    carriere, _ = _mere(simulateur, (1966, 1), entree, naissances, depart=depart,
                        enfants_invalides=[{"enfant": rang + 1, "depuis": depuis}
                                           for rang, depuis in enumerate(invalides)], **options)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pensions = {pension.regime: pension.montant for pension in resultat.pensions_par_regime}
    return next((dict(avantage.par_regime)["ieg"] / pensions["ieg"]
                 for avantage in resultat.avantages_appliques
                 if avantage.code == "majoration_enfants"), None)


@pytest.mark.exterieure("CNIEG, circulaire n° 2024/02, exemples de Monsieur A à Monsieur L")
@pytest.mark.parametrize("enfants, invalides, taux", [
    # Monsieur A à Monsieur G, « pour les familles de trois enfants au plus ».
    (1, 1, 0.10), (2, 1, 0.10), (2, 2, 0.15), (3, 0, 0.10), (3, 1, 0.15), (3, 2, 0.20), (3, 3, 0.25),
    # Madame H à Monsieur L, « au-delà de trois enfants ».
    (4, 0, 0.15), (4, 1, 0.20), (4, 2, 0.25), (4, 3, 0.30), (4, 4, 0.35),
])
def test_les_douze_exemples_de_la_caisse_pour_la_majoration(simulateur, enfants, invalides, taux):
    """« L'enfant atteint d'une incapacité égale ou supérieure à 80 % est compté pour deux enfants » ;
    « Pour les pensions liquidées à compter du 1er juillet 2008, la majoration de pension est également
    servie, à hauteur de 10 %, aux parents d'un enfant unique » qui l'est (annexe 3, article 21, I ;
    CNIEG, circulaire n° 2024/02 du 13 mars 2024, § 1, exemples de Monsieur A à Monsieur L).
    L'agente n'entre qu'en janvier 2000 : sa pension majorée reste sous son dernier salaire, que le § 5
    ne laisse pas passer (`test_plafond_pension_majoree_regimes_speciaux.py`)."""
    assert _majoration(simulateur, enfants, [None] * invalides,
                       entree=(2000, 1)) == pytest.approx(taux)


@pytest.mark.parametrize("enfants, invalides, options, taux", [
    (1, [], {}, None), (2, [], {}, None),
    # « Attesté avant le vingtième anniversaire de l'enfant » (§ 3), né le 10 mai 1992.
    (1, ["2012-05-09"], {}, 0.10), (1, ["2012-05-10"], {}, None), (3, ["2012-05-10"], {}, 0.10),
    # Reconnu après le départ : il ne compte que pour un.
    (3, ["2010-07-01"], {"depart": (2010, 6)}, 0.10), (3, ["2010-06-01"], {"depart": (2010, 6)}, 0.15),
])
def test_l_enfant_invalide_l_est_avant_ses_vingt_ans_et_avant_le_depart(simulateur, enfants, invalides,
                                                                       options, taux):
    """« Le droit à majoration pour enfants est apprécié […] à la date de liquidation » (circulaire n°
    2024/02, § 4)."""
    assert _majoration(simulateur, enfants, invalides, **options) == (
        None if taux is None else pytest.approx(taux))


@pytest.mark.parametrize("enfants, taux", [(1, None), (2, None), (3, 0.10)])
def test_avant_juillet_2008_l_enfant_invalide_compte_pour_un(simulateur, enfants, taux):
    """« 10 p. 100 pour trois enfants ; 5 p. 100 en sus par enfant au-delà du troisième », sans rien
    de l'enfant invalide (annexe 3, article 5, § 1, rédaction de 1946), qui les demande « élevé[s]
    jusqu'à l'âge de seize ans » : le troisième les a en 2006."""
    assert _majoration(simulateur, enfants, [None], depart=(2008, 6), premier=1986) == (
        None if taux is None else pytest.approx(taux))
