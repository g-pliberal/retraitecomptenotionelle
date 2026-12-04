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
