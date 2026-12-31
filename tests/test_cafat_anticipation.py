"""L'anticipation de la pension de la CAFAT depuis 2009 (fiche
``cafat_pension_de_base``, versions ``reforme_de_2009`` et ``reforme_de_2022``).

Loi du pays n° 2001-016, Lp. 100-3 : « les assurés peuvent solliciter la
liquidation de leur pension de retraite avant l'âge fixé à l'article Lp100-2.
Dans ce cas, la pension est affectée d'un abattement proportionnel au nombre de
trimestres d'anticipation. Toutefois, les assurés qui justifient d'une durée
suffisante d'assurance peuvent solliciter la liquidation sans abattement […]
L'anticipation de la liquidation, avec ou sans abattement, ne peut toutefois
dépasser la limite d'un nombre maximum de trimestres ». Délibération n° 458 du
8 janvier 2009 (JONC du 20 janvier 2009) : « un abattement définitif de 1,50 %
par trimestre d'anticipation » (article 2), le nombre de trimestres étant
« égal au nombre de trimestres séparant l'âge de l'assuré à la date d'entrée en
jouissance de la pension et l'âge déterminé à l'article Lp 100-2 » ; sans
abattement avec 35 ans d'assurance, ou la durée d'une table transitoire pour
qui avait de 26 à 30 ans au 1er janvier 2009 (article 3) ; vingt trimestres en
2009, puis dix depuis le 1er juillet 2013, vingt jusqu'au 30 juin 2013 pour qui
avait 35 ans au 1er janvier 2009 (article 4). Rédaction de la délibération
n° 59/CP du 24 février 2022, depuis 2023 : l'âge de liquidation de 60 ans et
6 mois à 62 ans, 37 ans sans abattement, la table transitoire de 58 ans avec
35 ans et 6 mois (2023) à 59 ans et 6 mois avec 37 ans (2026), le droit gardé
de qui avait 35 ans et 57 ans et demi au 1er janvier 2023 (article 3), dix
trimestres, de douze à dix-huit avec 39 ans (article 4).

Le modèle ne servait la pension qu'à l'âge de liquidation, sans abattement :
l'assuré parti plus tôt la voyait différée. L'abattement se compte sur l'âge
seul, et tombe à zéro si la durée est réunie : aucun texte ne prend le plus
petit d'un compte par l'âge et d'un compte par la durée.

L'exemple officiel est le barème de la CAFAT, « Taux d'abattement applicables
en cas de retraite anticipée » (formulaire d'avril 2025) : trente lignes, pour
une admission en 2024, 2025 et 2026. Les autres valeurs sont posées à la main
sur les textes (dossier de préparation du 24 novembre 2026). L'assuré est né
le premier du mois : l'entrée en jouissance, « toujours fixée au premier jour
d'un mois » (article 22), tombe à l'âge exact.
"""

from __future__ import annotations

import pytest

from facade import Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

CAFAT = "cafat_nouvelle_caledonie"
STATUT = "salarie_nouvelle_caledonie"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _cafat(simulateur, naissance, mois, entree, depart):
    """La pension de la CAFAT d'un salarié calédonien né le 1er du mois
    ``mois`` de ``naissance``, entré à ``entree`` ans, parti à ``depart``."""
    carriere = simulateur.carriere_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=1, sexe="H",
        metiers=[Metier(STATUT, entree, 1.0)], age_liquidation=depart, part_primes=0.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return next(p for p in resultat.pensions_par_regime if p.regime == CAFAT)


def _naissance(annee_effet, age):
    """L'année et le mois de naissance de qui a ``age`` ans au 1er juillet
    de ``annee_effet``."""
    rang = annee_effet * 12 + 6 - round(age * 12)
    return rang // 12, rang % 12 + 1


def _servie_au_depart_avec(pension, coefficient):
    assert pension.date_effet is None, pension.detail
    if coefficient == 1.0:
        assert "coefficient d'anticipation" not in pension.detail, pension.detail
    else:
        assert f"coefficient d'anticipation {coefficient:.4f}" in pension.detail, pension.detail


# Le barème officiel : pour une admission en 2024, de 58 ans et 6 mois (15 %)
# à 60 ans et 9 mois (1,5 %) ; en 2025, de 59 ans à 61 ans et 3 mois ; en
# 2026, de 59 ans et 6 mois à 61 ans et 9 mois. Trente ans d'assurance : ni
# 37 ans, ni la durée de la table transitoire.
BAREME = [(annee, age_de_liquidation - k / 4, round(1.0 - 0.015 * k, 4))
          for annee, age_de_liquidation in ((2024, 61.0), (2025, 61.5), (2026, 62.0))
          for k in range(10, 0, -1)]


@pytest.mark.parametrize("annee, age, coefficient", BAREME)
def test_le_bareme_officiel_de_la_cafat(simulateur, annee, age, coefficient):
    naissance, mois = _naissance(annee, age)
    pension = _cafat(simulateur, naissance, mois, age - 30, age)
    _servie_au_depart_avec(pension, coefficient)


@pytest.mark.parametrize("cas, naissance, entree, depart, coefficient", [
    # C : né en 1962, trente ans, parti à 58 ans en 2020 ; huit trimestres
    # jusqu'à 60 ans, dans la limite de dix ; dix-neuf ans au 1er janvier
    # 2009, sans table transitoire : 12 %.
    ("C", 1962, 28, 58, 0.88),
    # F : le même, trente-quatre ans ; vingt-trois ans en 2009 : 12 %, et non
    # les quatre trimestres qui lui manquent pour 35 ans (6 %).
    ("F", 1962, 24, 58, 0.88),
    # D : né en 1966, trente-quatre ans, parti à 60 ans en 2026 : ligne
    # « 60 ans, 12 % » du barème.
    ("D", 1966, 26, 60, 0.88),
    # H : né en 1967, trente-six ans, parti à 59 ans et 6 mois en 2026 : ni 37
    # ans, ni la ligne transitoire de 2026 (59 ans et 6 mois avec 37 ans) ;
    # ligne « 59 ans et 6 mois, 15 % ».
    ("H", 1967, 23.5, 59.5, 0.85),
    # E : né en 1966, quarante ans, parti à 62 ans en 2028 : le témoin, à
    # l'âge de liquidation.
    ("E", 1966, 22, 62, 1.0),
])
def test_les_cas_de_la_preparation(simulateur, cas, naissance, entree, depart, coefficient):
    _servie_au_depart_avec(_cafat(simulateur, naissance, 1, entree, depart), coefficient)


def test_la_duree_annule_l_abattement(simulateur):
    """Né en 1963, trente-sept ans d'assurance, parti à 59 ans et 6 mois au
    1er juillet 2022 : 35 ans, sans abattement (article 3, 1°)."""
    _servie_au_depart_avec(_cafat(simulateur, 1963, 1, 22.5, 59.5), 1.0)


def test_avant_la_limite_la_pension_attend_son_age(simulateur):
    """Né le 1er janvier 1967, trente ans, parti à 59 ans et 3 mois en avril
    2026 : onze trimestres avant 62 ans, au-delà des dix de l'article 4. La
    pension ne s'ouvre qu'à 59 ans et 6 mois, le 1er juillet 2026, avec 15 %."""
    pension = _cafat(simulateur, 1967, 1, 29.25, 59.25)
    assert pension.date_effet == "2026-07-01", pension.detail
    assert "coefficient d'anticipation 0.8500" in pension.detail, pension.detail


def test_trente_neuf_ans_ouvrent_dix_huit_trimestres_sans_abattement(simulateur):
    """Né le 1er janvier 1969, trente-neuf ans, parti à 57 ans et 6 mois au
    1er juillet 2026 : dix-huit trimestres avant 62 ans (article 4), sans
    abattement à 37 ans (article 3, 1°) ; « les assurés justifiant de 39 ans
    d'activité peuvent partir à la retraite dès l'âge de 57 ans et 6 mois,
    sans abattement » (guide de la CAFAT, 2026)."""
    _servie_au_depart_avec(_cafat(simulateur, 1969, 1, 18.5, 57.5), 1.0)


def test_le_droit_garde_au_1er_janvier_2023(simulateur):
    """Né le 1er janvier 1965, entré à 23 ans : 35 ans d'assurance et 58 ans
    au 1er janvier 2023. Parti à 58 ans et 3 mois en avril 2023, avec 35 ans
    et 3 mois, sous les 35 ans et 6 mois de la table : son droit gardé
    (article 3, 3°) lui épargne les neuf trimestres d'abattement."""
    _servie_au_depart_avec(_cafat(simulateur, 1965, 1, 23, 58.25), 1.0)


def test_la_derogation_de_qui_avait_35_ans_en_2009(simulateur):
    """Né le 1er janvier 1954, entré à 20 ans : 35 ans au 1er janvier 2009.
    Parti à 55 ans et 3 mois en avril 2009 : vingt trimestres ouverts
    (article 4), sans abattement (article 3)."""
    _servie_au_depart_avec(_cafat(simulateur, 1954, 1, 20, 55.25), 1.0)


def test_la_limite_descend_de_vingt_a_dix_trimestres(simulateur):
    """Né le 1er janvier 1954, entré à 25 ans et 6 mois : 29 ans et 6 mois au
    1er janvier 2009, il lui faut 31 ans et 4 mois (table transitoire). Parti
    à 55 ans et 6 mois au 1er juillet 2009, avec 30 ans : dix-huit trimestres
    ouverts depuis ce jour, dix-huit abattus, 27 %."""
    _servie_au_depart_avec(_cafat(simulateur, 1954, 1, 25.5, 55.5), 0.73)


@pytest.mark.parametrize("entree, coefficient", [
    # 28 ans au 1er janvier 2009 : il lui faut 32 ans et 3 mois ; à 57 ans et
    # 7 mois, il en a 34 et 7 mois : sans abattement.
    (23, 1.0),
    # 26 ans : 34 ans et 1 mois ; il en a 32 et 7 mois : dix trimestres
    # jusqu'à 60 ans (2,42 ans, la fraction comptant pour un trimestre), 15 %.
    (25, 0.85),
])
def test_la_table_transitoire_de_2009(simulateur, entree, coefficient):
    """Né le 1er janvier 1958, parti à 57 ans et 7 mois au 1er août 2015."""
    _servie_au_depart_avec(_cafat(simulateur, 1958, 1, entree, 57 + 7 / 12), coefficient)


def test_le_cas_h_chiffre(simulateur):
    """Le cas H, chiffré : les cotisations revalorisées de 2026 au rendement de
    2026, 9 % (valeur du point de 256,09 F CFP pour une valeur de référence de
    2 845,44), abattues de 15 %, servies dès 59 ans et 6 mois."""
    pension = _cafat(simulateur, 1967, 1, 23.5, 59.5)
    assert "rendement 9.00%" in pension.detail
    cotisations = float(pension.detail.split("cotisations revalorisées ")[1]
                        .split(" €")[0].replace(",", ""))
    assert pension.montant == pytest.approx(cotisations * 0.09 * 0.85, abs=1.0)


def test_la_pension_attend_la_regle_du_mois_ou_elle_s_ouvre(simulateur):
    """Né le 1er janvier 1966, trente ans, parti le 1er décembre 2023 : la règle
    de 2023 l'ouvrirait le 1er janvier 2024, à 58 ans ; mais ce jour-là vaut
    celle de 2024, qui ne l'ouvre qu'à 58 ans et 6 mois (61 ans moins dix
    trimestres). La pension s'ouvre le 1er juillet 2024, abattue de 15 %."""
    pension = _cafat(simulateur, 1966, 1, 28, 57 + 11 / 12)
    assert pension.date_effet == "2024-07-01", pension.detail
    assert "coefficient d'anticipation 0.8500" in pension.detail, pension.detail


def test_la_limite_de_la_date_d_effet_borne_l_abattement_affiche(simulateur):
    """Né le 1er janvier 1955, entré à 25 ans (29 ans au 1er janvier 2009, il
    lui faut 31 ans et 4 mois), parti à 55 ans le 1er janvier 2010 : la limite
    y est de dix-huit trimestres depuis le 1er juillet 2009, et non plus de
    vingt. Aucun régime ne s'ouvre : le départ est refusé, et l'abattement
    affiché est celui des dix-huit trimestres, 27 %."""
    carriere = simulateur.carriere_parcours(
        annee_naissance=1955, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier(STATUT, 25, 1.0)], age_liquidation=55, part_primes=0.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.motif_ouverture == "non_ouverte"
    pension = next(p for p in resultat.pensions_par_regime if p.regime == CAFAT)
    assert "coefficient d'anticipation 0.7300" in pension.detail, pension.detail


def test_avant_toute_ouverture_le_depart_n_est_pas_ouvert(simulateur):
    """Né le 1er janvier 1970, parti à 56 ans en 2026 : vingt-quatre trimestres
    avant 62 ans, au-delà des dix de l'article 4, et aucun régime ouvert. Le
    départ est refusé, et l'abattement affiché ne passe pas la limite : 15 %."""
    carriere = simulateur.carriere_parcours(
        annee_naissance=1970, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier(STATUT, 26, 1.0)], age_liquidation=56, part_primes=0.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.motif_ouverture == "non_ouverte"
    pension = next(p for p in resultat.pensions_par_regime if p.regime == CAFAT)
    assert "coefficient d'anticipation 0.8500" in pension.detail, pension.detail


# -- Avant 2009 : dès 55 ans (délibération n° 300 du 17 juin 1961, article 3) --
#
# « Toutefois, les bénéficiaires peuvent demander à partir de 55 ans
# l'anticipation de la liquidation de leur pension de retraite. Dans ce cas, le
# taux de la pension de retraite est affecté d'un abattement de 5 p.cent par
# année » (JONC n° 4986 du 3 août 1961) ; « Ce taux d'abattement est décomposé
# en 4 taux trimestriels de 1,25 %. Le nombre de trimestres d'anticipation sera
# déterminé en considérant les fractions de trimestre, comme un trimestre
# entier » (n° 51 du 20 février 1963, article 3 nouveau, JONC n° 5078) ; sans
# abattement dès 55 ans avec « au moins 25 ans (y compris la validation
# gratuite) » d'activité donnant lieu à points (n° 262 du 7 janvier 1976,
# JONC n° 5803) ; « le nombre de points attribués à l'assuré est affecté d'un
# abattement de 6 % par année […] décomposé en 4 taux trimestriels de 1,50 % »,
# sans abattement avec 30 ans (n° 74 du 22 mai 1985, article 3, JONC n° 6350) ;
# « à compter du 1er juillet 1998, lire “31 ans” » (n° 264/CP du 17 mars 1998,
# article 2), suspendu (n° 128 du 28 juillet 1998 et son erratum, JONC n° 7318
# et 7324). Les valeurs sont posées à la main sur ces textes : aucun exemple
# publié n'a été trouvé (préparation du 24 novembre 2026).

@pytest.mark.parametrize("cas, naissance, mois, entree, depart, coefficient", [
    # 1962 : né le 1er janvier 1905, parti à 57 ans : trois années, 15 %, que
    # l'on compte par année (5 %) ou par trimestre (1,25 %).
    ("1962, trois années", 1905, 1, 53, 57, 0.85),
    # 1er octobre 1966 : né le 1er septembre 1910, parti à 56 ans et 1 mois :
    # 3 ans et 11 mois, seize trimestres, 20 % ; aucune durée ne l'annule.
    ("1966, seize trimestres", 1910, 9, 48, 56 + 1 / 12, 0.80),
    # 1er avril 1980 : né le 1er mars 1925, parti à 55 ans et 1 mois avec
    # vingt-six ans d'activité : sans abattement (25 ans, 1976).
    ("1980, vingt-six ans", 1925, 3, 29, 55 + 1 / 12, 1.0),
    # Le même avec vingt ans : 4 ans et 11 mois, vingt trimestres, 25 %.
    ("1980, vingt ans", 1925, 3, 35, 55 + 1 / 12, 0.75),
    # 1er août 1992 : né le 1er juin 1935, parti à 57 ans et 2 mois avec
    # vingt-huit ans : 2 ans et 10 mois, douze trimestres, 18 % des points.
    ("1992, vingt-huit ans", 1935, 6, 29 + 2 / 12, 57 + 2 / 12, 0.82),
    # Le même avec trente ans et six mois : sans abattement (30 ans, 1985).
    ("1992, trente ans", 1935, 6, 26 + 8 / 12, 57 + 2 / 12, 1.0),
    # 1er août 1998 : né le 1er juin 1943, parti à 55 ans et 2 mois avec 30
    # ans et 6 mois : il en faut 31 depuis le 1er juillet 1998 ; vingt
    # trimestres (4 ans et 10 mois), 30 %.
    ("août 1998, trente ans et demi", 1943, 6, 24 + 8 / 12, 55 + 2 / 12, 0.70),
    # Le même parti deux mois plus tard, le 1er octobre 1998 : la montée est
    # suspendue (n° 128, publiée le 25 août, l'erratum le 22 septembre), 30
    # ans suffisent.
    ("octobre 1998, trente ans et demi", 1943, 6, 24 + 10 / 12, 55 + 4 / 12, 1.0),
    # 1er avril 2007 : né le 1er mars 1952, parti à 55 ans et 1 mois avec 31
    # ans : sans abattement.
    ("2007, trente et un ans", 1952, 3, 24 + 1 / 12, 55 + 1 / 12, 1.0),
    # Le même avec 25 ans : vingt trimestres, 30 %.
    ("2007, vingt-cinq ans", 1952, 3, 30 + 1 / 12, 55 + 1 / 12, 0.70),
])
def test_avant_2009_la_pension_s_ouvre_des_55_ans(
        simulateur, cas, naissance, mois, entree, depart, coefficient):
    _servie_au_depart_avec(_cafat(simulateur, naissance, mois, entree, depart), coefficient)


def test_avant_2009_avant_55_ans_le_depart_n_est_pas_ouvert(simulateur):
    """Né le 1er janvier 1935, vingt-sept ans, parti à 54 ans et 9 mois en
    octobre 1989 : avant 55 ans, aucun régime ne s'ouvre, et le départ est
    refusé ; l'abattement affiché est celui des vingt trimestres, 30 %."""
    carriere = simulateur.carriere_parcours(
        annee_naissance=1935, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier(STATUT, 27.75, 1.0)], age_liquidation=54.75, part_primes=0.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.motif_ouverture == "non_ouverte"
    pension = next(p for p in resultat.pensions_par_regime if p.regime == CAFAT)
    assert "coefficient d'anticipation 0.7000" in pension.detail, pension.detail


# -- L'inapte au travail part plus tôt, sans abattement ------------------------
#
# « Sans qu'aucun abattement soit opéré sur la pension, l'âge prévu à l'article 3
# précédent sera diminué d'un an par tranche de deux années d'activité sans
# pouvoir descendre au dessous […] de 50 ans […] pour les assurés qui sont
# reconnus inaptes au travail par l'organisme de gestion » (délibération n° 300
# du 17 juin 1961, article 4) ; « pourra être ramené […] à 50 ans pour les
# assurés qui sont reconnus inaptes au travail par la Caisse » (n° 74 du 22 mai
# 1985, article 3) ; « à 50 ans pour les assurés qui sont reconnus inaptes au
# travail par un praticien du service du contrôle médical » (n° 458 du 8 janvier
# 2009, article 5).

def _inapte(simulateur, naissance, entree, depart, chomage=()):
    """Le départ d'un salarié calédonien reconnu inapte, né le 1er février, au chômage
    ces années-là."""
    return simulateur.scenario_actuel.calculer(simulateur.carriere_parcours(
        annee_naissance=naissance, mois_naissance=2, jour_naissance=1, sexe="H",
        metiers=[Metier(STATUT, entree, 1.0)], age_liquidation=depart, part_primes=0.0,
        interruptions=dict.fromkeys(chomage, "chomage_indemnise"),
        invalidite={"inaptitude": True}))


@pytest.mark.parametrize("cas, naissance, entree, depart, coefficient", [
    # 1er février 1970 : douze années d'activité, au mois près, ôtent six ans à soixante.
    ("1970, douze années", 1916, 42, 54, 1.0),
    # Huit en ôtent quatre : cinquante-six ans ; parti un an plus tôt, quatre trimestres
    # d'anticipation, 5 %.
    ("1970, huit années", 1915, 47, 55, 0.95),
    # 1er février 1992 : cinquante ans, quelle que soit l'activité.
    ("1992, dix années", 1942, 40, 50, 1.0),
    # 1er février 2026, sans le cumul d'une anticipation (Lp. 100-4).
    ("2026, vingt années", 1974, 32, 52, 1.0),
])
def test_l_inapte_part_plus_tot_sans_abattement(
        simulateur, cas, naissance, entree, depart, coefficient):
    resultat = _inapte(simulateur, naissance, entree, depart)
    assert resultat.motif_ouverture != "non_ouverte"
    _servie_au_depart_avec(
        next(p for p in resultat.pensions_par_regime if p.regime == CAFAT), coefficient)


@pytest.mark.parametrize("cas, naissance, entree, depart, chomage", [
    ("2026, un an avant cinquante ans", 1977, 29, 49, ()),
    ("1970, onze années : cinquante-cinq ans", 1916, 43, 54, ()),
    # Quatorze années à la caisse, dont six de chômage : huit d'activité, cinquante-six ans.
    ("1970, le chômage n'est pas de l'activité", 1916, 40, 54, range(1958, 1964)),
])
def test_l_inapte_attend_l_age_abaisse(simulateur, cas, naissance, entree, depart, chomage):
    resultat = _inapte(simulateur, naissance, entree, depart, chomage)
    assert resultat.motif_ouverture == "non_ouverte"
