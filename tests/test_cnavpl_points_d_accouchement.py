"""Les cent points du trimestre d'un accouchement, au régime de base des libéraux.

« Les femmes ayant accouché au cours d'une année civile d'affiliation au
régime d'assurance vieillesse des professions libérales bénéficient de points
supplémentaires au titre du trimestre civil au cours duquel survient
l'accouchement » (L. 643-1, troisième alinéa, LEGIARTI000006743785, depuis le
1er janvier 2004) ; « Le nombre de points supplémentaires [...] est égal à
100 » (D. 643-1, LEGIARTI000006738137). Depuis le décret n° 2012-138, en
vigueur le 1er mars 2012 (articles 3 et 9 ; sa notice vise les pensions
prenant effet depuis le 1er avril 2010 ; le modèle le lit pour les
accouchements depuis le 1er mars 2012, lecture retenue, déclarée), « sans
que cette attribution puisse avoir pour effet de porter le nombre de points
acquis dans le présent régime pour l'année considérée au-delà de 550 »
(LEGIARTI000025263086), puis de 582 « au titre des périodes courant à compter
du 1er janvier 2025 » (décret n° 2024-688, article 6, LEGIARTI000049904642).

Les points de la cotisation de l'année sont ceux de D. 643-1 : avant 2015,
450 points au plafond de la première tranche (0,85 plafond de la sécurité
sociale) et 100 à celui de la seconde (0,85 à 5 plafonds) ; de 2015 à 2024,
525 et 25 (un plafond, cinq plafonds) ; depuis 2025, 557 et 25. Les cas sont
ceux du dossier de préparation (« Le plafond, en pratique », cas A à E),
posés à la main. D. 643-1 arrondit les points de la cotisation à la
décimale ; le modèle ne les arrondit pas (fiche, approximations).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

from facade import Carriere, Simulateur, acquerir, compter, coordonner

# Plafond annuel de la sécurité sociale.
PASS = {2005: 30_192.0, 2010: 34_620.0, 2012: 36_372.0, 2013: 37_032.0, 2016: 38_616.0, 2025: 47_100.0}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _points(simulateur, annee, part_du_plafond, naissances, sexe="F",
            naissance=1975, liquidation=67, affiliation="profession_liberale",
            type_periode="emploi"):
    """Les points de la CNAVPL de l'année ``annee``, pour une seule année de
    carrière à ``part_du_plafond`` plafonds de la sécurité sociale."""
    carriere = Carriere.depuis_lignes(
        naissance, sexe,
        [AnneeCarriere(annee=annee, affiliation=affiliation,
                       revenu=part_du_plafond * PASS[annee], trimestres_valides=4,
                       type_periode=type_periode)],
        age_liquidation=liquidation, nombre_enfants=len(naissances),
        naissances_enfants=tuple(naissances))
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    return round(sum(nombre for regime, annee_credit, nombre, *_ in droits.points
                     if regime == "cnavpl" and annee_credit == annee), 6)


# (cas, année, part du plafond, naissances, points de l'année avec l'accouchement)
CAS = [
    # A : 262,5 + 2,5 = 265 points ; les cent entiers.
    ("A", 2016, 0.5, ["2016-05"], 365.0),
    # B : 525 + 5 = 530 ; le plafond de 550 n'en laisse que 20.
    ("B", 2016, 1.0, ["2016-05"], 550.0),
    # C : 450 + 100 × 0,15 / 4,15 = 453,6 ; 96,4 points.
    ("C", 2013, 1.0, ["2013-05"], 550.0),
    # D : 557 + 5 = 562 ; le plafond de 582 n'en laisse que 20.
    ("D", 2025, 1.0, ["2025-05"], 582.0),
    # E : 278,5 + 2,5 = 281 ; les cent entiers.
    ("E", 2025, 0.5, ["2025-05"], 381.0),
    # Deux accouchements, deux trimestres civils : deux cents points.
    ("deux trimestres", 2016, 0.5, ["2016-02", "2016-11"], 465.0),
    # Deux naissances du même trimestre : un seul trimestre, cent points.
    ("même trimestre", 2016, 0.5, ["2016-04", "2016-06"], 365.0),
]


@pytest.mark.parametrize("cas,annee,part,naissances,attendu", CAS,
                         ids=[cas[0] for cas in CAS])
def test_la_liberale_recoit_cent_points_par_trimestre_d_accouchement(
        simulateur, cas, annee, part, naissances, attendu):
    assert _points(simulateur, annee, part, naissances) == pytest.approx(attendu, abs=1e-6)


def test_sans_accouchement_les_points_sont_ceux_de_la_cotisation(simulateur):
    assert _points(simulateur, 2016, 0.5, []) == pytest.approx(265.0, abs=1e-6)


@pytest.mark.parametrize("motif", ["maladie", "invalidite"])
def test_l_accouchement_s_ajoute_aux_points_de_l_annee_exoneree(simulateur, motif):
    """Malade ou invalide toute l'année : ses quatre cents points (D. 643-1), et les
    cent de l'accouchement, l'année exonérée étant d'affiliation (L. 643-1)."""
    assert _points(simulateur, 2016, 0.0, ["2016-05"], type_periode=motif) \
        == pytest.approx(500.0, abs=1e-6)


def test_le_pere_ne_recoit_rien(simulateur):
    assert _points(simulateur, 2016, 0.5, ["2016-05"], sexe="H") \
        == pytest.approx(265.0, abs=1e-6)


def test_l_accouchement_d_une_autre_annee_ne_donne_rien_a_celle_ci(simulateur):
    """Les points vont à « une année civile d'affiliation » : l'année de la
    naissance, que la carrière ne cotise pas ici, n'en donne aucun à 2016."""
    assert _points(simulateur, 2016, 0.5, ["2015-05"]) == pytest.approx(265.0, abs=1e-6)


def test_avant_le_1er_mars_2012_les_cent_points_ne_sont_pas_plafonnes(simulateur):
    """Une libérale née en 1945, à deux plafonds en 2005, l'année de son
    accouchement : 450 + 100 × 1,15 / 4,15 = 477,7 points, et les cent
    entiers, l'accouchement précédant le 1er mars 2012."""
    attendu = 450 + 100 * 1.15 / 4.15 + 100
    assert _points(simulateur, 2005, 2.0, ["2005-05"], naissance=1945, liquidation=65) \
        == pytest.approx(attendu, abs=1e-6)


def test_une_naissance_d_avant_mars_2012_garde_ses_cent_points_pour_une_pension_de_2027(
        simulateur):
    """L'année 2010 à deux plafonds, pour une pension qui prend effet en
    2027 : 450 + 100 × 1,15 / 4,15 = 477,7 points, et les cent entiers, le
    plafond de 2012 suivant la date de l'accouchement (lecture retenue,
    déclarée : les points s'acquièrent l'année où ils sont inscrits)."""
    attendu = 450 + 100 * 1.15 / 4.15 + 100
    assert _points(simulateur, 2010, 2.0, ["2010-05"], naissance=1960) \
        == pytest.approx(attendu, abs=1e-6)


def test_en_2012_le_plafond_vaut_pour_l_accouchement_du_1er_mars(simulateur):
    """2012 à deux plafonds : 477,7 points de cotisation. Né en février, cent
    points entiers ; né en mars ou en avril, depuis l'entrée en vigueur du
    décret, portés à 550."""
    cotisation = 450 + 100 * 1.15 / 4.15
    assert _points(simulateur, 2012, 2.0, ["2012-02"], naissance=1960) \
        == pytest.approx(cotisation + 100, abs=1e-6)
    assert _points(simulateur, 2012, 2.0, ["2012-03"], naissance=1960) \
        == pytest.approx(550.0, abs=1e-6)
    assert _points(simulateur, 2012, 2.0, ["2012-04"], naissance=1960) \
        == pytest.approx(550.0, abs=1e-6)


def test_en_2012_le_second_trimestre_compte_les_points_du_premier(simulateur):
    """Février et novembre 2012. À deux plafonds : 477,7 + 100 (février, sans
    plafond) + 0 (novembre, 550 déjà dépassés). À 0,75 plafond :
    450 × 0,75 / 0,85 = 397,06 ; + 100 ; novembre, le moindre de 100 et de
    550 − 497,06 : 550."""
    cotisation = 450 + 100 * 1.15 / 4.15
    assert _points(simulateur, 2012, 2.0, ["2012-02", "2012-11"], naissance=1960) \
        == pytest.approx(cotisation + 100, abs=1e-6)
    assert _points(simulateur, 2012, 0.75, ["2012-02", "2012-11"], naissance=1960) \
        == pytest.approx(550.0, abs=1e-6)
