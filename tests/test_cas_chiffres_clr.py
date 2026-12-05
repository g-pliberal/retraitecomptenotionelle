"""Cas chiffrés de la caisse locale de retraites de Nouvelle-Calédonie (CLR),
posés à la main d'après les textes lus le 24 novembre 2026 (le décret de 1954
le 5 décembre 2026), et rejoués sur les
deux fiches et leurs tables par ``droit_clr.py``.

Chaque valeur attendue vient du texte cité à côté, ou d'un calcul posé dans la
docstring du cas ; aucune ne vient du code. Les salaires de référence des
carrières A, D, F et G sont ceux que la sonde du modèle a mesurés
(sonde du 24 novembre 2026), pour que l'écart au modèle se lise au même salaire.

Les fiches et leurs tables sont lues dans les données de référence, par
``tests/droit_clr.py``.
"""

from __future__ import annotations

import csv
import datetime as dt
from fractions import Fraction as F

import pytest
import yaml

import droit_clr as d

J = dt.date


def ans(a: int, m: int = 0) -> int:
    """Un âge en mois."""
    return 12 * a + m


def pct(x) -> F:
    return F(str(x)) / 100


# --- L'exemple officiel ------------------------------------------------------

def test_communique_du_10_juillet_2018_depart_a_50_ans():
    """Gouvernement de la Nouvelle-Calédonie, communiqué du 10 juillet 2018 :
    « une personne qui fait le choix de partir en retraite à 50 ans, supportera
    un abattement sur le montant de sa pension de 27 %, contre 20 %
    actuellement ». Arrêté n° 2018-1591/GNC : « 50 ans au plus 27,0% », pour
    les pensions concédées « à compter du 1er octobre 2018 » ; arrêté
    n° 2016-859/GNC : « 50 ans au plus 20% », « à compter du 1er mai 2016 »."""
    assert d.taux_d_abattement(J(2018, 10, 1), ans(50)) == pct(27)
    assert d.taux_d_abattement(J(2018, 9, 30), ans(50)) == pct(20)


# --- Les barèmes de la minoration par l'âge (Lp. 232-4 ; R. 232-6) -----------

@pytest.mark.parametrize("date_effet, version", [
    (J(2003, 6, 30), "avant_2003"),
    (J(2003, 7, 1), "reforme_de_2003"),
    (J(2013, 7, 1), "code_de_2013"),
    (J(2014, 2, 28), "code_de_2013"),
    (J(2014, 3, 1), "reforme_de_2014"),
    (J(2016, 5, 1), "bareme_de_2016"),
    (J(2018, 10, 1), "bareme_de_2018"),
    (J(2019, 5, 1), "loi_du_pays_de_2019"),
    (J(2023, 1, 1), "reforme_de_2022"),
    (J(2024, 1, 1), "mesures_d_urgence_de_2023"),
    (J(2025, 1, 1), "loi_du_pays_de_2024"),
    (J(2040, 1, 1), "loi_du_pays_de_2024"),
])
def test_la_version_de_la_pension_suit_la_date_d_effet(date_effet, version):
    """LP 2013-1 et délibération n° 101/CP au 1er juillet 2013 ; LP 2014-5 et
    délibération n° 116 au 1er mars 2014 ; arrêtés au 1er mai 2016 et au 1er
    octobre 2018 ; LP 2019-11 au 1er mai 2019 ; LP 2022-5 au 1er janvier 2023 ;
    délibération n° 346 pour les pensions de 2024 ; LP 2024-10 et délibération
    n° 153/CP au 1er janvier 2025."""
    assert d.version_de_la_pension(date_effet)["id"] == version


def test_pas_de_minoration_par_l_age_avant_juillet_2003():
    """Lp. 232-4, I : les pensions « concédées à compter du 1er juillet 2003 »."""
    assert d.taux_d_abattement(J(2003, 6, 30), ans(50)) == 0


@pytest.mark.parametrize("age, de_2014", [
    (ans(48), 20),        # « 50 ans au plus 20 % » : la première tranche prend tout ce qui précède
    (ans(50), 20),
    (ans(50, 11), 20),    # âge révolu (décision 1)
    (ans(51), 18),
    (ans(55), 10),
    (ans(59, 11), 2),
    (ans(60), 0),         # « 60 ans au plus 0 % »
])
def test_bareme_de_2014(age, de_2014):
    """Délibération n° 116 du 18 février 2014, art. 24 (R. 232-6, II) : « 50 ans au
    plus 20 % ; 51 ans au plus 18 % [...] 55 ans au plus 10 % [...] 59 ans au plus
    2 % ; 60 ans au plus 0 % »."""
    assert d.taux_d_abattement(J(2015, 1, 1), age) == pct(de_2014)


@pytest.mark.parametrize("age, de_2016, de_2018", [
    (ans(44), 30, 37),          # « 45 ans au plus »
    (ans(45, 11), 30, 37),
    (ans(46), 28, 35),
    (ans(51), 18, "24.5"),
    (ans(55), 10, "14.5"),
    (ans(57), 6, 9),
    (ans(59), 2, 3),
    (ans(59, 11), 2, 3),
    (ans(60), 0, 0),
    (ans(64), 0, 0),
])
def test_baremes_de_2016_et_de_2018(age, de_2016, de_2018):
    """Arrêté n° 2016-859/GNC : « 45 ans au plus 30% [...] 55 ans au plus 10% [...]
    59 ans au plus 2% 60 ans au plus 0% » ; arrêté n° 2018-1591/GNC : « 45 ans au
    plus 37,0% [...] 51 ans au plus 24,5% [...] 55 ans au plus 14,5% [...] 57 ans
    au plus 9,0% [...] 59 ans au plus 3,0% 60 ans au plus 0% »."""
    assert d.taux_d_abattement(J(2017, 1, 1), age) == pct(de_2016)
    assert d.taux_d_abattement(J(2019, 1, 1), age) == pct(de_2018)


def test_reduction_de_moitie_pour_quarante_ans_de_services_effectifs():
    """R. 232-6-1 (délibération n° 116, art. 25) : « Les taux de minoration prévus
    au point II de l'article R. 232-6 sont réduit de moitié lorsque le
    fonctionnaire justifie d'au moins 40 années de services effectifs lors de son
    admission à la retraite. » 27 % / 2 = 13,5 %."""
    assert d.taux_d_abattement(J(2019, 1, 1), ans(50), services_effectifs_ans=39) == pct(27)
    assert d.taux_d_abattement(J(2019, 1, 1), ans(50), services_effectifs_ans=40) == pct("13.5")


@pytest.mark.parametrize("age, de_2024", [
    (ans(56, 11), 35), (ans(57), 24), (ans(58), 16), (ans(59), 10), (ans(60), 0),
])
def test_bareme_des_pensions_de_2024(age, de_2024):
    """Délibération n° 346 du 29 septembre 2023 (R. 232-6, II) : « Inférieur à 57
    ans 35 % ; Supérieur ou égal à 57 ans et inférieur à 58 ans 24 % ; [...] 58
    [...] 59 ans 16 % ; [...] 59 [...] 60 ans 10 % ; Supérieur ou égal à 60 ans
    0 % »."""
    assert d.taux_d_abattement(J(2024, 6, 1), age) == pct(de_2024)


@pytest.mark.parametrize("date_effet, age, attendu", [
    # 2025 (R. 232-6, III, 1°) : 40 % sous 56 ans et 6 mois, puis 35, 24, 16, 10, 0
    (J(2025, 6, 1), ans(56, 5), 40), (J(2025, 6, 1), ans(56, 6), 35),
    (J(2025, 6, 1), ans(57, 6), 24), (J(2025, 6, 1), ans(59, 6), 10),
    (J(2025, 6, 1), ans(60, 6), 0),
    # 2026 (III, 2°) : un an plus tard, six mois de plus
    (J(2026, 6, 1), ans(56, 11), 40), (J(2026, 6, 1), ans(57), 35),
    (J(2026, 6, 1), ans(58), 24), (J(2026, 6, 1), ans(59), 16),
    (J(2026, 6, 1), ans(60, 11), 10), (J(2026, 6, 1), ans(61), 0),
    # 2027 (III, 3°) : « Supérieur à 60 ans et 6 mois [...] 10% », lu « supérieur ou égal »
    (J(2027, 6, 1), ans(57, 5), 40), (J(2027, 6, 1), ans(57, 6), 35),
    (J(2027, 6, 1), ans(60, 6), 10), (J(2027, 6, 1), ans(61, 6), 0),
    # 2028 et après (II) : 40 % sous 58 ans, 0 % à 62 ans
    (J(2030, 6, 1), ans(57, 11), 40), (J(2030, 6, 1), ans(58), 35),
    (J(2030, 6, 1), ans(61), 10), (J(2030, 6, 1), ans(62), 0),
])
def test_baremes_de_la_loi_du_pays_de_2024(date_effet, age, attendu):
    """Délibération n° 153/CP du 20 septembre 2024, art. 1er, 4° (R. 232-6, II et
    III), au 1er janvier 2025, lue dans sa consolidation de Juridoc."""
    assert d.taux_d_abattement(date_effet, age) == pct(attendu)


def test_reduction_d_un_quart_ou_de_moitie_depuis_2025():
    """R. 232-6-1 (délibération n° 153/CP) : « Les taux prévus aux points II et III
    de l'article R. 232-6 sont réduits : 1° d'un quart lorsque le fonctionnaire
    justifie d'au moins 35 années de services effectifs [...] ; 2° de moitié
    lorsque le fonctionnaire justifie d'au moins 40 années ». À 58 ans en 2026 :
    24 %, 24 × 3/4 = 18 %, 24 / 2 = 12 %."""
    assert d.taux_d_abattement(J(2026, 1, 1), ans(58), services_effectifs_ans=34) == pct(24)
    assert d.taux_d_abattement(J(2026, 1, 1), ans(58), services_effectifs_ans=35) == pct(18)
    assert d.taux_d_abattement(J(2026, 1, 1), ans(58), services_effectifs_ans=40) == pct(12)


@pytest.mark.parametrize("ouverture, age, attendu", [
    (J(2005, 3, 1), ans(49), 6),        # colonne « 1/07/03 - 31/12/06 », « -50 ans »
    (J(2007, 6, 1), ans(51), 7),        # colonne 2007, « 51 à 52 »
    (J(2009, 6, 1), ans(56), 5),        # colonne 2009, « 56 à 57 »
    (J(2011, 2, 1), ans(49), 20),       # colonne « à compter du 1/1/11 »
    (J(2011, 2, 1), ans(50), 18),
    (J(2011, 2, 1), ans(55), "7.5"),
    (J(2011, 2, 1), ans(58), 3),        # « 59 à 59 », lu « 58 à 59 »
    (J(2011, 2, 1), ans(59), "1.5"),
    (J(2011, 2, 1), ans(60), 0),        # « + 60 »
])
def test_bareme_I_colonne_a_l_ouverture_ligne_a_l_age_de_depart(ouverture, age, attendu):
    """R. 232-6, I (délibération n° 101/CP de 2013, reprenant la réforme de 2003) :
    la colonne est la date d'ouverture des droits, « la date à laquelle le
    fonctionnaire remplit la double condition d'âge et d'ancienneté » ; la ligne,
    « l'âge du pensionné » (Lp. 232-4, I), son âge de départ. Pension concédée le
    1er janvier 2012 (version reforme_de_2003)."""
    assert d.taux_d_abattement(J(2012, 1, 1), age, ouverture=ouverture) == pct(attendu)


def test_bareme_I_reduit_de_moitie_pour_trente_cinq_ans():
    """R. 232-6, I : « Les minorations [...] sont réduites de moitié pour les
    fonctionnaires qui justifient d'au moins 35 années de services effectifs ».
    Colonne 2007, 51 ans : 7 %, 3,5 % avec 35 ans."""
    assert d.taux_d_abattement(J(2008, 1, 1), ans(51), 34, ouverture=J(2007, 6, 1)) == pct(7)
    assert d.taux_d_abattement(J(2008, 1, 1), ans(51), 35, ouverture=J(2007, 6, 1)) == pct("3.5")


def test_bareme_I_garde_a_qui_remplissait_les_conditions_avant_mars_2014():
    """Lp. 232-4, II, 2°, a (LP 2014-5, art. 15) : ne sont pas soumis au barème II
    les fonctionnaires admis à la retraite « à compter du 1er mars 2014 et qui,
    antérieurement à cette date, remplissaient les conditions d'âge et de durée
    de service [...]. La minoration applicable au montant de leur pension est
    calculée conformément au I ». Pension de juin 2016, départ à 56 ans : droits
    ouverts en mai 2012, barème I, colonne 2011, « 56 à 57 » : 6 % ; ouverts en
    mars 2014, barème de 2016, « 56 ans au plus 8% »."""
    assert d.taux_d_abattement(J(2016, 6, 1), ans(56), ouverture=J(2012, 5, 1)) == pct(6)
    assert d.taux_d_abattement(J(2016, 6, 1), ans(56), ouverture=J(2014, 3, 1)) == pct(8)


# --- Les calendriers (Lp. 221-1, Lp. 232-2, Lp. 232-5-1) ----------------------

@pytest.mark.parametrize("parametre, date_effet, attendu", [
    ("duree_services_ans", J(2022, 12, 31), 30),    # LP 2013-1 : « trente ans »
    ("duree_services_ans", J(2023, 1, 1), "30.5"),  # LP 2022-5, art. 1er, I
    ("duree_services_ans", J(2024, 6, 1), 31),
    ("duree_services_ans", J(2025, 1, 1), "31.5"),  # LP 2024-10, art. 1er
    ("duree_services_ans", J(2026, 1, 1), 32),
    ("duree_services_ans", J(2031, 12, 31), "34.5"),
    ("duree_services_ans", J(2032, 1, 1), 35),
    ("age_ans", J(2024, 12, 31), 60),
    ("age_ans", J(2025, 1, 1), "60.5"),             # « 60 ans et 6 mois »
    ("age_ans", J(2026, 1, 1), 61),
    ("age_ans", J(2027, 12, 31), "61.5"),
    ("age_ans", J(2028, 1, 1), 62),
    ("echelon_tenu_mois", J(2022, 12, 31), 6),      # « depuis six mois au moins »
    ("echelon_tenu_mois", J(2023, 1, 1), 8),        # LP 2022-5
    ("echelon_tenu_mois", J(2024, 1, 1), 10),
    ("echelon_tenu_mois", J(2025, 1, 1), 12),       # LP 2024-10
    ("echelon_tenu_mois", J(2026, 1, 1), 14),
    ("echelon_tenu_mois", J(2027, 1, 1), 16),
    ("majoration_par_annee", J(2014, 6, 1), 1),     # R. 232-7-1 : « 1 % [...], 5 % au plus »
    ("majoration_plafond", J(2014, 6, 1), 5),
    ("majoration_par_annee", J(2026, 6, 1), 1),     # LP 2024-10 : « 1 % [...] dans la limite de 5 % »
    ("majoration_par_annee", J(2027, 1, 1), "1.5"), # « 1,5 % [...] dans la limite de 7,5 % »
    ("majoration_plafond", J(2029, 12, 31), "7.5"),
    ("majoration_par_annee", J(2030, 1, 1), 2),     # « 2 % par année révolue, dans la limite de 10 % »
    ("majoration_plafond", J(2030, 1, 1), 10),
])
def test_calendriers(parametre, date_effet, attendu):
    assert d.au_calendrier(parametre, date_effet) == F(str(attendu))


def test_la_fiche_de_regime_ouvre_le_droit_a_l_age_du_calendrier():
    """Chaque ligne de liquidation d'après juillet 2013 de la fiche de régime ouvre
    le droit à l'âge que Lp. 221-1 écrit à sa date."""
    regime = yaml.safe_load(d.chemin("fonctionnaires_pacifique.yaml", "regimes")
                            .read_text(encoding="utf-8"))
    vues = 0
    for ligne in regime["liquidation"]:
        debut = d._jour(ligne["du"])
        if debut >= J(2013, 7, 1):
            assert F(str(ligne["age_ouverture"])) == d.au_calendrier("age_ans", debut), ligne["du"]
            vues += 1
    assert vues >= 10


def _ligne_de_1954() -> dict:
    regime = yaml.safe_load(d.chemin("fonctionnaires_pacifique.yaml", "regimes")
                            .read_text(encoding="utf-8"))
    return [l for l in regime["liquidation"] if str(l["du"]) == "1954-01-01"][0]


def test_le_decret_de_1954_compte_les_services_civils_pour_cinq_sixiemes():
    """Décret n° 54-48 du 4 janvier 1954 (JORF du 16 janvier 1954, p. 639-646),
    art. 13, I : « 2 p. 100 des émoluments de base par annuité liquidable » ;
    art. 11, I, 2°, A : les services civils comptés « pour les cinq sixièmes
    seulement de leur durée effective ». Trente ans de services civils font 25
    annuités, soit 2 % × 25 = 50 % des émoluments ; un an, 2 % × 5/6 = 1/60."""
    ligne = _ligne_de_1954()
    taux, duree = F(str(ligne["taux_plein"])), F(ligne["duree_requise_trimestres"])
    assert taux * 4 / duree == F(1, 60)
    assert taux * min(30 * 4, duree) / duree == F(1, 2)


def test_le_decret_de_1954_plafonne_a_trente_sept_annuites_et_demie():
    """Art. 11, III : « Le maximum des annuités liquidables dans la pension
    d'ancienneté est fixé à trente-sept annuités et demie », soit 75 %, atteint
    après 45 ans de services civils (45 × 5/6 = 37,5) ; quarante annuités par les
    seules bonifications de zone ou les campagnes doubles, que le moteur ne lit pas.
    Ni minoration par l'âge ; l'ouverture à 60 ans, hors réductions (art. 4, I à
    III, et 5)."""
    ligne = _ligne_de_1954()
    assert F(str(ligne["taux_plein"])) == F(2, 100) * F(75, 2)
    assert ligne["duree_requise_trimestres"] == 45 * 4
    assert ligne["age_ouverture"] == 60 and ligne["decote_par_trimestre"] is None


# --- La minoration de toutes les pensions servies (Lp. 232-5 ; R. 232-7) -------

@pytest.mark.parametrize("echeance, attendu", [
    (J(2009, 3, 15), 3),      # délibération n° 169, art. 12 : « 3% à compter du 1er avril 2008 »
    (J(2009, 4, 1), 4),       # « 4 % à compter du 1er avril 2009 »
    (J(2010, 4, 1), 5),       # « 5 % à compter du 1er avril 2010 »
    (J(2013, 7, 1), 5),       # R. 232-7 (2013) : « 5 % à compter du 1er avril 2010 »
    (J(2023, 9, 30), 5),
    (J(2023, 10, 1), 6),      # délibération n° 346 : 6 % au 1er octobre 2023
    (J(2024, 7, 31), 6),
    (J(2024, 8, 1), 9),       # délibération n° 422 : mesure exceptionnelle
    (J(2025, 12, 31), 9),
    (J(2026, 1, 1), 8),       # délibération n° 534 : 8 % en 2026 et 2027
    (J(2027, 12, 31), 8),
    (J(2028, 1, 1), 6),       # retour aux 6 % de la délibération n° 346
])
def test_minoration_d_une_pension_de_mars_2009(echeance, attendu):
    """La pension du jugement n° 09205 du tribunal administratif de
    Nouvelle-Calédonie (17 novembre 2009) : concédée le 16 mars 2009, « au 1er
    mars 2009 la date à compter de laquelle il lui est alloué sa pension »."""
    assert d.taux_de_minoration(echeance, J(2009, 3, 1)) == pct(attendu)


@pytest.mark.parametrize("echeance, attendu", [
    (J(2006, 3, 31), 0),
    (J(2006, 4, 1), 1),       # délibération n° 169 : « à 1 % à compter du 1er avril 2006 »
    (J(2007, 4, 1), 2),
])
def test_minoration_d_une_pension_d_avril_2006(echeance, attendu):
    assert d.taux_de_minoration(echeance, J(2006, 4, 1)) == pct(attendu)


@pytest.mark.parametrize("echeance, attendu", [
    (J(2005, 6, 1), 0),
    (J(2010, 6, 1), 0),       # supposé : exemptée (jugement n° 09124 de 2009), non rétablie avant 2014
    (J(2014, 2, 28), 0),
    (J(2014, 3, 1), "1.6"),   # délibération n° 116, art. 26 : « 1,6 % à compter du 1er mars 2014 »
    (J(2015, 3, 1), "3.3"),   # « 3,3 % à compter du 1er mars 2015 »
    (J(2016, 3, 1), 5),       # « 5 % à compter du 1er mars 2016 »
    (J(2023, 10, 1), 6),
    (J(2024, 8, 1), 9),
    (J(2026, 6, 1), 8),
])
def test_minoration_d_une_pension_concedee_avant_avril_2006(echeance, attendu):
    """Lp. 232-5, alinéa ajouté par la LP 2014-5, art. 16 : les pensions
    concédées avant le 1er avril 2006."""
    assert d.taux_de_minoration(echeance, J(2000, 1, 1)) == pct(attendu)


# --- Les cotisations (R. 212-1 à R. 212-3) -------------------------------------

@pytest.mark.parametrize("jour, retenue, contribution", [
    (J(1954, 1, 1), "6", "20"),         # décret n° 54-48, art. 2 : « une retenue de 6 p. 100 » ; art. 50, 2° : « La contribution de 20 p. 100 »
    (J(2023, 10, 1), "11.8", "26.1"),   # délibération n° 346, art. 1er : « A compter du 1er octobre 2023 »
    (J(2024, 8, 1), "13.1", "26.7"),    # délibération n° 422 : « fixé à 13,1 % »
    (J(2026, 1, 1), "13.1", "27.9"),    # délibération n° 346 : « A partir du 1er janvier 2026 »
])
def test_taux_de_cotisation_au_jour(jour, retenue, contribution):
    fichier = d.chemin("cotisations_au_jour.csv", "legislation")
    if not fichier.exists():
        pytest.skip("les taux au jour se versent avec l'action 182")
    with open(fichier, encoding="utf-8") as f:
        lignes = list(csv.DictReader(l for l in f if not l.startswith("#")))
    ligne = [l for l in lignes if d._jour(l["du"]) <= jour][-1]
    assert (F(ligne["retenue_pct"]), F(ligne["contribution_pct"])) == (F(retenue), F(contribution))


def test_chaque_citation_de_la_fiche_de_regime_porte_id_et_depuis():
    """Le contrôle Z3 des renvois (scripts/regles_z3/questions.py) lit `id` et
    `depuis` de chaque citation d'une ligne : l'index JORF du décret de 1954,
    null pour un texte du JONC, que la DILA n'indexe pas."""
    regime = yaml.safe_load(d.chemin("fonctionnaires_pacifique.yaml", "regimes")
                            .read_text(encoding="utf-8"))
    vues = 0
    for bloc in ("liquidation", "cotisation"):
        for ligne in regime[bloc]:
            for champ, cite in ligne["textes"].items():
                assert {"id", "depuis"} <= set(cite), (bloc, ligne["du"], champ)
                vues += 1
    assert vues > 100


def test_la_fiche_de_regime_cotise_en_1954_aux_taux_du_decret():
    """Décret n° 54-48, art. 2 : « une retenue de 6 p. 100 » ; art. 50, 2° : « La
    contribution de 20 p. 100 » : 26 % en tout, dont 6/26 pour l'agent, tant que
    le bloc de cotisation garde la moyenne de l'année."""
    regime = yaml.safe_load(d.chemin("fonctionnaires_pacifique.yaml", "regimes")
                            .read_text(encoding="utf-8"))
    ligne = [l for l in regime["cotisation"] if str(l["du"]) == "1954-01-01"][0]
    assert F(str(ligne["taux_cotisation_retraite"])) == F(26, 100)
    assert abs(F(str(ligne["part_salariale"])) - F(6, 26)) < F(1, 10**6)


# --- Quatre carrières entières, celles de la sonde du modèle ------------------

def test_carriere_A_partie_a_55_ans_en_janvier_2018():
    """Né le 1er janvier 1963, fonctionnaire en Nouvelle-Calédonie du 1er janvier
    1985 au 31 décembre 2017, pension au 1er janvier 2018, à 55 ans.

    Services effectifs : 396 mois, 33 ans. Bonifications (Lp. 222-4 ; R. 222-7) :
    le tiers des 222 mois d'avant le 1er juillet 2003, 74 mois, et le dixième des
    174 mois d'après, 17,4 : 487,4 mois, 40 annuités au plus (Lp. 232-1) : 40.

    Âge (Lp. 221-1 ; Lp. 222-1 ; R. 222-1) : 60 ans, moins le tiers des services
    d'avant juillet 2003 (6 ans et 2 mois) et 517 jours pour ceux de juillet 2003
    à février 2014 (52,2 + 50,3 + 45,6 jours par an, puis 40,6 au prorata) : la
    condition est remplie le 3 juin 2015 (le 1er novembre 2016 moins 517 jours),
    après le 1er mars 2014 ; barème de
    2016, « 55 ans au plus 10% », sans réduction (33 ans de services effectifs).

    Principal : E × 2 % × 40 × (1 − 10 %) = 0,72 E ; E = 40 070,77, le salaire de
    référence de la sonde : 28 850,9544. Indemnité de résidence, 73 % du
    principal : 21 061,196712. Minoration de 2018 (Lp. 232-5), 5 %."""
    abattement = d.taux_d_abattement(J(2018, 1, 1), ans(55), 33, ouverture=J(2015, 6, 3))
    assert abattement == pct(10)
    p = d.pension_annuelle(F("40070.77"), F(40), abattement)
    assert p["principal"] == F("28850.9544")
    assert p["indemnite_de_residence"] == F("21061.196712")
    assert d.taux_de_minoration(J(2018, 1, 1), J(2018, 1, 1)) == pct(5)


def test_carriere_D_partie_a_58_ans_en_janvier_2026():
    """Né le 1er janvier 1968, fonctionnaire du 1er janvier 1992 au 31 décembre
    2025, pension au 1er janvier 2026, à 58 ans.

    Services effectifs : 408 mois, 34 ans. Bonifications : le tiers des 138 mois
    d'avant juillet 2003, 46 ; le dixième des 234 mois de juillet 2003 à décembre
    2022, 23,4 ; rien depuis (Lp. 222-4, 2°, LP 2022-5) : 477,4 mois, 39 ans et
    9,4 mois ; la fraction de semestre de 3,4 mois compte pour six (R. 232-2) : 40
    annuités.

    Âge : 61 ans en 2026, moins 46 mois et 517 jours, 55 ans et 9 mois environ, au
    plancher de 55 ans près (Lp. 222-1) ; durée : 32 ans en 2026, tenue. Barème de
    2026 (R. 232-6, III, 2°) : « Supérieur ou égal à 58 ans et inférieur à 59 ans
    24 % », sans réduction (34 ans de services effectifs, moins de 35).

    Principal : E × 0,8 × 0,76 = 0,608 E ; E = 50 190,53 : 30 515,84224.
    Minoration de 2026, 8 % (délibération n° 534)."""
    abattement = d.taux_d_abattement(J(2026, 1, 1), ans(58), 34)
    assert abattement == pct(24)
    assert d.pension_annuelle(F("50190.53"), F(40), abattement)["principal"] == F("30515.84224")
    assert d.taux_de_minoration(J(2026, 1, 1), J(2026, 1, 1)) == pct(8)


def test_carriere_F_partie_a_57_ans_en_janvier_2019_garde_le_bareme_I():
    """Né le 1er janvier 1962, fonctionnaire du 1er janvier 1984 au 31 décembre
    2018, pension au 1er janvier 2019, à 57 ans.

    Services effectifs : 420 mois, 35 ans. Bonifications : le tiers de 234 mois,
    78 ; le dixième de 186, 18,6 : 516,6 mois, 40 annuités.

    Âge : 60 ans moins 6 ans et 6 mois (le tiers de 19,5 ans) et les jours de
    juillet 2003 à février 2014 ; à la date T, la condition tient quand T atteint
    le 1er juillet 2015 moins ces jours. Au 1er janvier 2014, 511 jours (510,2
    arrondi au-dessus) : il faudrait le 5 février 2014 ; au 5 février 2014, 515
    jours : le 1er février 2014 suffit. Droits ouverts début février 2014, avant
    le 1er mars 2014 : barème I (Lp. 232-4, II, 2°, a), colonne « à compter du
    1/1/11 », « 57 à 58 » : 4,5 %, réduit de moitié pour 35 ans de services
    effectifs : 2,25 % — et non les 9 % du barème de 2018.

    Principal : E × 0,8 × 0,9775 = 0,782 E ; E = 41 895,79 : 32 762,50778."""
    abattement = d.taux_d_abattement(J(2019, 1, 1), ans(57), 35, ouverture=J(2014, 2, 2))
    assert abattement == pct("2.25")
    assert d.pension_annuelle(F("41895.79"), F(40), abattement)["principal"] == F("32762.50778")


@pytest.mark.parametrize("ouverture", [J(2006, 12, 31), J(2007, 1, 2)])
def test_carriere_G_partie_a_57_ans_en_janvier_2013(ouverture):
    """Né le 1er janvier 1956, fonctionnaire du 1er janvier 1978 au 31 décembre
    2012, pension au 1er janvier 2013, à 57 ans (réforme de 2003, barème I).

    Services effectifs : 420 mois, 35 ans. Bonifications : le tiers de 306 mois,
    102 ; le dixième de 114, 11,4 : 533,4 mois, 40 annuités.

    Ouverture des droits : 60 ans moins 8 ans et 6 mois et les jours d'après
    juillet 2003 ; la condition tient à 3,5 ans après le 1er juillet 2003, au
    tournant de 2006 et de 2007. Les deux colonnes donnent à « 57 à 58 » 3 %,
    réduits de moitié pour 35 ans de services effectifs : 1,5 %.

    Principal : E × 0,8 × 0,985 = 0,788 E ; E = 38 566,12 : 30 390,10256."""
    abattement = d.taux_d_abattement(J(2013, 1, 1), ans(57), 35, ouverture=ouverture)
    assert abattement == pct("1.5")
    assert d.pension_annuelle(F("38566.12"), F(40), abattement)["principal"] == F("30390.10256")
