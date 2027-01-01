"""Les points du RAAP, du RACD et du RACL, au prix de chaque année (action 191).

Chaque valeur attendue vient du texte ou de la caisse, jamais du code :

- **l'exercice**. La cotisation du RAAP est « fixée en pourcentage des revenus de
  la dernière année écoulée […], dans la limite d'un plafond égal à 3 fois le
  plafond […] en vigueur le 1er janvier de l'année au cours de laquelle la
  cotisation est appelée » (décret n° 62-420, article 2), celle du RACL à « 5 p.
  100 des droits perçus pendant l'année précédente » (décret n° 61-1304,
  article 3). Le revenu de 2016 est appelé en 2017, et achète ses points au
  prix de 2017. Le RACD prend les droits de l'année même (décret n° 64-226,
  article 2) ;
- **les points**, la cotisation divisée par le prix de l'exercice : arrondis « à
  l'unité la plus voisine » au RACD et au RACL (règlements, articles 19 et 20),
  à l'entier puis « au centième le plus proche » au RAAP (règlement, article 20,
  arrêtés du 13 juillet 2017 et du 22 septembre 2021) ;
- **les bornes en points** : « une attribution annuelle de 20 points au minimum
  et de 2 750 points au maximum » au RACL (règlement, article 17), 85 points
  avant 2014 (arrêté du 21 novembre 2013) ; 10 000 points au RACD, que donnent
  les plafonds en euros des guides, à dix points près en 2017 et en 2019 ;
- **le maximum de la carrière** : la pension compte 120 000 points au plus au
  RACD, 90 000 avant 2014, et 55 000 au RACL (règlements, articles 19 et 20) ;
- **les exemples** des guides de la retraite de l'IRCEC de 2014, 2017, 2019,
  2020, 2022 et 2026.

Jusqu'au 1er janvier 2027, le modèle portait chaque cotisation aux prix de
l'année du départ et les servait toutes au rendement de cette seule année :
6,00 % au RACL, qui en a servi 8,1 % en 2012, et 8,81 % au RACD, qui en a servi
10 % jusqu'en 2019.
"""

from __future__ import annotations

import csv

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

import facade
from facade import Carriere, Simulateur, liquider, releve

RAAP, AMENAGE = "ircec_raap", "ircec_raap_taux_amenage"
RACD, RACL = "ircec_racd", "ircec_racl"
STATUTS = {RAAP: "artiste_auteur", RACD: "auteur_dramatique", RACL: "auteur_lyrique"}


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


@pytest.fixture
def compte(simulateur):
    return simulateur.constructeur


def _valeurs(regime: str, mesure: str) -> dict[int, float]:
    chemin = RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv"
    with open(chemin, encoding="utf-8") as f:
        lignes = csv.reader(ligne for ligne in f if not ligne.startswith("#"))
        return {int(a): float(v) for (r, a, m, v, _) in lignes if r == regime and m == mesure}


def _carriere(revenus: dict[int, float], statut: str, naissance=1959, liquidation=67.0, **jour):
    """Les revenus de chaque année, et rien d'autre."""
    return Carriere.depuis_lignes(
        naissance, "H",
        [AnneeCarriere(annee=annee, affiliation=statut, revenu=revenu, trimestres_valides=4)
         for annee, revenu in sorted(revenus.items())],
        age_liquidation=liquidation, **jour)


def _points(simulateur, carriere, regime: str) -> dict[int, float]:
    """Les points du relevé, rangés par l'année du revenu qui les achète."""
    points: dict[int, float] = {}
    for code, annee, nombre, *_ in releve.construire(
            simulateur.scenario_actuel, carriere).droits.points:
        if code == regime:
            points[annee] = points.get(annee, 0.0) + nombre
    return points


def _points_d_une_annee(simulateur, regime: str, annee: int, revenu: float,
                        statut: str | None = None) -> float:
    carriere = _carriere({annee: revenu}, statut or STATUTS[regime], naissance=annee - 40)
    return _points(simulateur, carriere, regime).get(annee, 0.0)


def _verse(compte, regime: str, annee: int, revenu: float, statut: str | None = None) -> float:
    """Ce que le compte notionnel reçoit du régime, sur les revenus de l'année."""
    carriere = _carriere({annee: revenu}, statut or STATUTS[regime], naissance=annee - 40)
    return dict(compte.cotisation_annuelle(carriere, annee).par_regime).get(regime, 0.0)


# --- Les points que les guides calculent --------------------------------------

@pytest.mark.parametrize("regime,annee,revenu,points", [
    # Guide 2017, Spike : 20 000 € de revenus de 2016 et « une cotisation de
    # […] 1 000 € » à 5 %, à 74,89 € le point, pour « 13 » points.
    (RAAP, 2016, 20_000.0, 13),
    # Guide 2020, le même sur ses revenus de 2019 : 1 600 € à 8 %, « 21 points ».
    (RAAP, 2019, 20_000.0, 21),
    # « Votre cotisation annuelle est de 1 500 euros », 8 % de 18 750 € de
    # droits de l'année : « 1 500 euros/3,66 euros = 410 points » en 2017.
    (RACD, 2014, 18_750.0, 412), (RACD, 2017, 18_750.0, 410),
    (RACD, 2019, 18_750.0, 399), (RACD, 2020, 18_750.0, 387),
    (RACD, 2022, 18_750.0, 374), (RACD, 2026, 18_750.0, 314),
    # Les mêmes 1 500 €, 6,5 % de 23 076,92 € de droits de l'année d'avant :
    # « 1 500 euros/8,258 euros = 182 points » en 2017.
    (RACL, 2013, 23_076.92, 210), (RACL, 2016, 23_076.92, 182),
    (RACL, 2018, 23_076.92, 170), (RACL, 2019, 23_076.92, 169),
])
def test_les_points_des_guides_de_la_caisse(simulateur, regime, annee, revenu, points):
    assert _points_d_une_annee(simulateur, regime, annee, revenu) == points


def test_le_raap_compte_au_centieme_depuis_l_exercice_2021(simulateur):
    """« Le quotient obtenu est arrondi au centième le plus proche » (arrêté du
    22 septembre 2021, publié le 7 octobre, avant que la cotisation de 2021 ne
    soit soldée) : 20 000 € de 2025 font 1 600 € à 90,30 €, 17,72 points, et
    8,86 à la moitié du taux pour l'auteur lyrique."""
    assert _points_d_une_annee(simulateur, RAAP, 2025, 20_000.0) == pytest.approx(17.72)
    assert _points_d_une_annee(simulateur, AMENAGE, 2025, 20_000.0, "auteur_lyrique") \
        == pytest.approx(8.86)
    # Les revenus de 2020, appelés en 2021 à 78,37 € : 1 600 € font 20,42 points.
    assert _points_d_une_annee(simulateur, RAAP, 2020, 20_000.0) == pytest.approx(20.42)


def test_le_racl_arrondit_a_l_unite_la_plus_voisine_en_2026(simulateur):
    """Le guide de 2026 imprime « 145 points » pour 1 500 € à 10,304 €, soit
    145,57 : il tronque, quand ses éditions de 2017, 2019 et 2020 arrondissent
    181,64, 169,93 et 168,62 au point d'au-dessus. Le règlement tranche :
    « à l'unité la plus voisine » (article 20)."""
    assert _points_d_une_annee(simulateur, RACL, 2025, 23_076.92) == 146


@pytest.mark.parametrize("revenu,pension", [
    (11_000, 950), (15_000, 1_296), (35_000, 3_023), (50_000, 4_319),
    (70_000, 6_047), (90_000, 7_774)])
def test_dix_ans_de_raap_font_la_pension_du_guide_de_2026(simulateur, revenu, pension):
    """« Vos revenus moyens annuels ont été de 11 000 euros […] 10 ans […]
    950 euros » : dix années au prix de 2026, 90,30 €, servies à 9,75 €."""
    points = _points_d_une_annee(simulateur, RAAP, 2025, float(revenu))
    valeur, _ = liquider.valeur_du_point(simulateur.scenario_actuel, RAAP, 2026)
    assert 10 * points * valeur == pytest.approx(pension, abs=1.0)


# --- L'exercice qui appelle la cotisation --------------------------------------

@pytest.mark.exterieure("IRCEC, guide de 2026, René, photographe")
def test_la_liquidation_compte_l_exercice_du_depart_sur_le_revenu_d_avant(simulateur):
    """René, photographe, guide de 2026 : pension « à effet du 1er juillet
    2026 », 480 points à la fin de 2025 ; sa cotisation « au titre de l'année
    2026 » lui fait « acquérir 50 points », « 530 points » en tout. Elle porte
    sur son revenu de 2025, 56 437,50 € ; celui de 2026 n'est jamais appelé."""
    carriere = _carriere({2024: 56_437.50, 2025: 56_437.50, 2026: 28_218.75}, "artiste_auteur",
                         naissance=1959, mois_naissance=6, jour_naissance=15,
                         liquidation=67 + 0 / 12)
    points = _points(simulateur, carriere, RAAP)
    assert points[2025] == pytest.approx(50.0)
    assert set(points) == {2024, 2025}


@pytest.mark.parametrize("regime,statut,annees", [
    (RAAP, "artiste_auteur", {2024, 2025}), (AMENAGE, "auteur_lyrique", {2024, 2025}),
    (RACL, "auteur_lyrique", {2024, 2025}), (RACD, "auteur_dramatique", {2024, 2025, 2026}),
])
def test_le_revenu_de_l_annee_du_depart_n_achete_de_points_qu_au_racd(
        simulateur, compte, regime, statut, annees):
    """Au RAAP et au RACL, la dernière cotisation est celle de l'exercice « au
    cours de laquelle intervient la date d'effet de la liquidation » (règlement
    du RAAP, article 23) ; après, une solidarité « non attributive de point »
    (RACL, article 17). Le RACD prend les droits de l'année. Le compte notionnel
    reçoit de même."""
    carriere = _carriere(dict.fromkeys((2024, 2025, 2026), 40_000.0), statut,
                         naissance=1959, mois_naissance=6, jour_naissance=15)
    assert carriere.date_liquidation == DateMois(2026, 7)
    assert set(_points(simulateur, carriere, regime)) == annees
    verse = {annee for annee in (2024, 2025, 2026)
             if dict(compte.cotisation_annuelle(carriere, annee).par_regime).get(regime, 0.0) > 0}
    assert verse == annees


@pytest.mark.exterieure("IRCEC, guide de 2017")
def test_la_cotisation_de_2017_plafonne_au_plafond_de_2017(simulateur, compte):
    """Guide 2017 : « à hauteur du plafond, fixé à 117 684 euros, soit 5 884
    euros de cotisation », trois plafonds de la sécurité sociale de 2017, sur
    les revenus de 2016."""
    assert _verse(compte, RAAP, 2016, 200_000.0) == pytest.approx(5_884.20, abs=0.01)
    assert _points_d_une_annee(simulateur, RAAP, 2016, 200_000.0) == 79


@pytest.mark.exterieure("IRCEC, guide de 2017")
def test_la_derniere_classe_speciale_est_celle_de_2016(simulateur, compte):
    """Guide 2017 : « 449 euros de cotisation au titre de ses revenus perçus en
    2015 » ; c'est la classe spéciale de l'exercice 2016 (décret n° 2015-1802),
    six points. Le taux ne naît qu'avec les revenus de 2016."""
    assert _verse(compte, RAAP, 2015, 30_000.0) == pytest.approx(449.0, abs=0.01)
    assert _points_d_une_annee(simulateur, RAAP, 2015, 30_000.0) == pytest.approx(6.0)
    # Le décret de chaque exercice : 438 € en 2014, 448 € en 2015.
    assert _verse(compte, RAAP, 2013, 30_000.0) == pytest.approx(438.0, abs=0.01)
    assert _verse(compte, RAAP, 2014, 30_000.0) == pytest.approx(448.0, abs=0.01)


def test_la_classe_speciale_est_due_entiere(compte):
    """Un montant par exercice, « exigible pour l'année entière dès le 1er
    janvier » (règlement, article 23) : six mois d'activité en 2014 n'en font
    pas payer la moitié en 2015."""
    carriere = Carriere.depuis_lignes(
        1974, "H", [AnneeCarriere(annee=2014, affiliation="artiste_auteur", revenu=15_000.0,
                                  trimestres_valides=2, fraction_annee=0.5)],
        age_liquidation=67.0)
    assert dict(compte.cotisation_annuelle(carriere, 2014).par_regime)[RAAP] \
        == pytest.approx(448.0, abs=0.01)


# --- Deux métiers la même année ------------------------------------------------

def _deux_metiers(annee: int, premier: tuple[str, float], second: tuple[str, float]):
    """Deux métiers d'auteur la même année, et leurs revenus."""
    return Carriere.depuis_lignes(
        annee - 40, "H",
        [AnneeCarriere(annee=annee, affiliation=premier[0], revenu=premier[1],
                       trimestres_valides=4),
         AnneeCarriere(annee=annee, affiliation=second[0], revenu=second[1],
                       trimestres_valides=0)],
        age_liquidation=67.0)


@pytest.mark.parametrize("annee,raap", [
    # Guide 2017, revenus de 2016 : « (15 000 x 5% = 750) + (25 000 x 4% = 1 000) ».
    (2016, 750.0),
    # Guide 2019 : « (15 000 x 7% = 1050) + (25 000 x 4% = 1 000) ». Il écrit « en
    # 2017 », mais 7 % est le taux des revenus de 2018 (décret n° 2015-1877).
    (2018, 1_050.0),
    # Guides 2020, 2022 et 2026 : « (15 000 x 8 % = 1 200) + (25 000 x 4 % = 1 000) ».
    (2019, 1_200.0), (2021, 1_200.0), (2025, 1_200.0),
])
def test_martha_ecrivaine_et_scenariste(compte, annee, raap):
    """« Martha est écrivain et scénariste » : 15 000 € de son roman au RAAP, et
    25 000 € de ses scénarios au RACD, « 2 000 euros […] (25 000 x 8%) », et au
    RAAP « au taux aménagé de 4 % » : il l'est dès les revenus de 2016, quand le
    taux de tous n'est encore qu'à 5 %."""
    carriere = _deux_metiers(annee, ("ecrivain", 15_000.0), ("auteur_dramatique", 25_000.0))
    verse = dict(compte.cotisation_annuelle(carriere, annee).par_regime)
    assert verse[RAAP] == pytest.approx(raap)
    assert verse[AMENAGE] == pytest.approx(1_000.0)
    assert verse[RACD] == pytest.approx(2_000.0)


@pytest.mark.exterieure("IRCEC, guide de 2017, Gaston")
def test_gaston_sous_le_seuil_du_raap_cotise_au_racd_et_au_racl(compte):
    """Guide 2017 : 5 000 € du RACD et 3 000 € du RACL en 2016, 8 000 € en tout,
    sous le seuil du RAAP, 8 703 €. « Au RACD, il cotisera 400 euros (5 000 x 8%) et
    au RACL, 195 euros (3 000 x 6,5%) »."""
    carriere = _deux_metiers(2016, ("auteur_dramatique", 5_000.0), ("auteur_lyrique", 3_000.0))
    verse = dict(compte.cotisation_annuelle(carriere, 2016).par_regime)
    assert AMENAGE not in verse
    assert verse[RACD] == pytest.approx(400.0)
    assert verse[RACL] == pytest.approx(195.0)


def test_deux_metiers_ne_doivent_qu_une_classe(simulateur, compte):
    """Illustrateur et écrivain en 2010 : une seule classe d'office, 396 € en 2011,
    et six points, comme à un seul métier, même quand l'un ne dure que six mois."""
    carriere = _deux_metiers(2010, ("artiste_auteur", 20_000.0), ("ecrivain", 10_000.0))
    assert dict(compte.cotisation_annuelle(carriere, 2010).par_regime)[RAAP] \
        == pytest.approx(396.0)
    assert _points(simulateur, carriere, RAAP) == {2010: 6.0}


def test_deux_metiers_ne_font_qu_un_plafond(simulateur, compte):
    """100 000 € de chaque métier en 2025 : la cotisation s'arrête à trois plafonds
    de la sécurité sociale de 2026, 144 180 € pour la personne, et non pour chaque
    métier ; 8 %, 11 534,40 €, font 127,73 points à 90,30 €."""
    carriere = _deux_metiers(2025, ("artiste_auteur", 100_000.0), ("ecrivain", 100_000.0))
    assert dict(compte.cotisation_annuelle(carriere, 2025).par_regime)[RAAP] \
        == pytest.approx(11_534.40)
    assert _points(simulateur, carriere, RAAP) == {2025: pytest.approx(127.73)}


# --- Les bornes de l'année, en points -------------------------------------------

@pytest.mark.parametrize("annee,seuil,plafond,prix", [
    # (année des droits, seuil et plafond en euros, prix de l'exercice)
    (2018, 2_716.0, 373_456.0, 8.827),      # guide 2019
    (2019, 2_737.0, 376_369.0, 8.896),      # guide 2020
    (2021, 2_767.0, 380_431.0, 8.992),      # guide 2022
    (2025, 3_170.46, 435_938.46, 10.304),   # mémo des valeurs 2026
])
def test_le_racl_va_de_20_a_2_750_points_par_an(simulateur, compte, annee, seuil, plafond, prix):
    assert 20 * prix / 0.065 == pytest.approx(seuil, abs=1.0)
    assert 2_750 * prix / 0.065 == pytest.approx(plafond, rel=2e-5)
    assert _points_d_une_annee(simulateur, RACL, annee, seuil - 2.0) == 0.0
    assert _verse(compte, RACL, annee, seuil - 2.0) == 0.0
    assert _points_d_une_annee(simulateur, RACL, annee, seuil + 2.0) == 20
    assert _verse(compte, RACL, annee, seuil + 2.0) == pytest.approx(
        (seuil + 2.0) * 0.065, rel=1e-9)
    for droits in (plafond + 20.0, 2 * plafond):
        assert _points_d_une_annee(simulateur, RACL, annee, droits) == 2_750
        assert _verse(compte, RACL, annee, droits) == pytest.approx(2_750 * prix, rel=1e-9)


def test_le_racl_demandait_85_points_avant_2014(simulateur):
    """L'arrêté du 21 novembre 2013 remplace « de 85 points » par « de 20
    points » : en 2013, à 6,794 € le point et 6,5 %, il fallait 8 884 € de
    droits de 2012 ; en 2014, à 7,134 €, 2 195 € de ceux de 2013."""
    assert _points_d_une_annee(simulateur, RACL, 2012, 8_800.0) == 0.0
    assert _points_d_une_annee(simulateur, RACL, 2012, 9_000.0) == 86
    assert _points_d_une_annee(simulateur, RACL, 2013, 2_100.0) == 0.0
    assert _points_d_une_annee(simulateur, RACL, 2013, 2_300.0) == 21


@pytest.mark.parametrize("annee,plafond", [
    (2020, 485_000.0), (2022, 501_250.0), (2024, 570_000.0), (2025, 588_750.0),
    (2026, 597_500.0)])
def test_le_racd_s_arrete_a_10_000_points_par_an(simulateur, compte, annee, plafond):
    """Le plafond des guides, « 485 000 euros en 2020 », vaut 10 000 points au
    prix de l'année ; dès le premier euro, sans seuil."""
    assert _points_d_une_annee(simulateur, RACD, annee, plafond) == 10_000
    assert _points_d_une_annee(simulateur, RACD, annee, plafond + 50_000.0) == 10_000
    assert _verse(compte, RACD, annee, plafond + 50_000.0) == pytest.approx(plafond * 0.08)
    assert _points_d_une_annee(simulateur, RACD, annee, 100.0) == pytest.approx(2, abs=0.5)


# --- Le prix et la valeur du point -----------------------------------------------

#: (année : prix d'achat, valeur de service) que la caisse publie, dans ses
#: guides, ses rapports d'activité et ses mémos.
PUBLIES = {
    RAAP: {2014: (73.00, 8.18), 2017: (74.89, 8.24), 2018: (75.58, 8.31), 2019: (76.91, 8.46),
           2020: (77.83, 8.56), 2021: (78.37, 8.62), 2022: (79.15, 8.71), 2023: (83.03, 9.05),
           2024: (87.60, 9.55), 2025: (89.00, 9.70), 2026: (90.30, 9.75)},
    RACD: {2014: (3.64, 0.364), 2017: (3.66, 0.366), 2018: (3.69, 0.369), 2019: (3.76, 0.376),
           2020: (3.88, 0.381), 2021: (3.97, 0.381), 2022: (4.01, 0.385), 2023: (4.23, 0.398),
           2024: (4.56, 0.411), 2025: (4.71, 0.419), 2026: (4.78, 0.421)},
    RACL: {2014: (7.134, 0.526), 2017: (8.258, 0.530), 2018: (8.671, 0.535),
           2019: (8.827, 0.545), 2020: (8.896, 0.552), 2021: (8.903, 0.552),
           2022: (8.992, 0.558), 2023: (9.436, 0.576), 2024: (10.041, 0.602),
           2025: (10.202, 0.612), 2026: (10.304, 0.618)},
}


@pytest.mark.parametrize("regime", sorted(PUBLIES))
def test_le_prix_et_la_valeur_du_point_sont_ceux_que_la_caisse_publie(regime):
    achat, service = (_valeurs(regime, mesure)
                      for mesure in ("salaire_reference", "valeur_service"))
    for annee, (prix, valeur) in PUBLIES[regime].items():
        assert achat[annee] == pytest.approx(prix), (regime, annee)
        assert service[annee] == pytest.approx(valeur), (regime, annee)


def test_les_rendements_sont_ceux_de_la_cour_des_comptes():
    """Cour des comptes, observations définitives sur l'IRCEC (16 juillet 2025),
    graphique n° 1 : le rendement du RACL tombe de 8,129 % en 2012 à 6,170 % en
    2018, celui du RACD reste à 10 % jusqu'en 2019."""
    achat, service = (_valeurs(RACL, m) for m in ("salaire_reference", "valeur_service"))
    for annee, rendement in ((2012, 8.129), (2013, 7.743), (2014, 7.375), (2015, 7.050),
                             (2016, 6.724), (2017, 6.420), (2018, 6.170)):
        assert 100 * service[annee] / achat[annee] == pytest.approx(rendement, abs=0.006), annee
    achat, service = (_valeurs(RACD, m) for m in ("salaire_reference", "valeur_service"))
    for annee in range(2012, 2020):
        assert service[annee] / achat[annee] == pytest.approx(0.10, abs=1e-5), annee


def test_le_prix_du_racl_part_des_2_24_francs_de_1964():
    """Arrêté du 10 juillet 1964 (JORFTEXT000000442797) : « fixation à 2,24 du
    coefficient de référence »."""
    assert _valeurs(RACL, "salaire_reference")[1964] == pytest.approx(2.24 / 6.55957, abs=1e-6)


def test_le_prix_de_la_classe_speciale_est_son_sixieme():
    """De 1962 à 2016, le décret fixe le montant de la classe et ses six points :
    150 NF en 1962, 876 F en 1984, 449 € en 2016, où la caisse publie 74,80 €. La
    classe est écrite en euros, au centime : son sixième est juste à 0,001 €."""
    achat = _valeurs(RAAP, "salaire_reference")
    assert achat[1962] == pytest.approx(150 / 6.55957 / 6, abs=1e-3)
    assert achat[1984] == pytest.approx(876 / 6.55957 / 6, abs=1e-3)
    assert 6 * achat[2016] == pytest.approx(449.0, abs=0.35)


@pytest.mark.parametrize("regime,annee,points,pension", [
    # Guide 2017 : « 900 points […] 329 € », « 2 000 […] 732 € », « 120 000 […]
    # 43 920 € » ; au RACL « 1 275 […] 675,75 € », « 40 000 […] 21 200 € ».
    (RACD, 2017, 900, 329.40), (RACD, 2017, 2_000, 732.0), (RACD, 2017, 120_000, 43_920.0),
    (RACL, 2017, 1_275, 675.75), (RACL, 2017, 40_000, 21_200.0),
    # Guides 2019, 2020 et 2026.
    (RACD, 2019, 900, 338.40), (RACL, 2019, 850, 463.25), (RACD, 2020, 900, 342.90),
    (RACL, 2020, 850, 469.20), (RACD, 2026, 900, 378.90), (RACL, 2026, 850, 525.30),
])
def test_la_pension_des_guides_est_le_produit_des_points_par_leur_valeur(
        simulateur, regime, annee, points, pension):
    valeur, _ = liquider.valeur_du_point(simulateur.scenario_actuel, regime, annee)
    assert points * valeur == pytest.approx(pension, abs=0.5)


@pytest.mark.parametrize("regime,naissance,premiere,maximum,pension", [
    # Guide 2026 : « 120 000 […] 50 520 euros » et « 55 000 […] 33 990 euros ».
    (RACD, 1959, 2000, 120_000, 50_520.0), (RACL, 1959, 2000, 55_000, 33_990.0),
    # L'arrêté du 21 novembre 2013 remplace « 90 000 points » par « 120 000
    # points » : la pension prise en 2012 s'arrête à 90 000.
    (RACD, 1945, 1990, 90_000, None),
])
def test_la_pension_ne_compte_pas_plus_que_le_maximum_de_la_carriere(
        simulateur, regime, naissance, premiere, maximum, pension):
    """« Le nombre total des points pris en considération pour le calcul de la
    pension de retraite ne peut excéder 120 000 » (règlement du RACD, article 19),
    « 55 000 » au RACL (article 20) : deux millions d'euros de droits par an
    achètent chaque année le maximum de l'année, et passent celui de la carrière."""
    depart = naissance + 67
    carriere = _carriere(dict.fromkeys(range(premiere, depart), 2e6), STATUTS[regime],
                         naissance=naissance, mois_naissance=5, jour_naissance=15)
    assert sum(_points(simulateur, carriere, regime).values()) > maximum
    servie, = [p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
               if p.regime == regime]
    valeur, _ = liquider.valeur_du_point(simulateur.scenario_actuel, regime, depart)
    assert servie.montant == pytest.approx(maximum * valeur), servie.detail
    if pension is not None:
        assert servie.montant == pytest.approx(pension)


# --- De bout en bout -------------------------------------------------------------

def _au_plus_proche(points: float, unite: float = 1.0) -> float:
    return int(points / unite + 0.5 + 1e-6) * unite


def points_au_texte(carriere, regime: str) -> float:
    """Les points d'une carrière d'auteur, depuis les seuls taux du décret et la
    table des prix : le revenu d'une année au prix de la suivante au RACL, de la
    même année au RACD."""
    prix = _valeurs(regime, "salaire_reference")
    total = 0.0
    for ligne in carriere.lignes:
        if regime == RACD:
            total += _au_plus_proche(0.08 * ligne.revenu / prix[ligne.annee])
            continue
        exercice = ligne.annee + 1
        if exercice > carriere.date_liquidation.annee:
            continue
        taux = 0.05 if exercice < 2012 else 0.065
        points = taux * ligne.revenu / prix[exercice]
        if points >= (85 if exercice < 2014 else 20):
            total += _au_plus_proche(min(points, 2_750))
    return total


@pytest.mark.parametrize("statut,regime", [("auteur_lyrique", RACL), ("auteur_dramatique", RACD)])
@pytest.mark.parametrize("niveau", [0.3, 1.0, 4.0])
def test_une_carriere_entiere_se_refait_au_texte(simulateur, statut, regime, niveau):
    """Né le 15 mai 1959, auteur à vingt-cinq ans, parti à soixante-sept le
    1er juin 2026, sans coefficient : les points de chaque année, dans la limite
    de ceux d'une carrière, à la valeur de 2026."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1959, mois_naissance=5, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=statut, age_debut=25.0, niveau_salaire=niveau)],
        age_liquidation=67.0, macro=simulateur.macro)
    assert carriere.date_liquidation == DateMois(2026, 6)
    pension, = [p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                if p.regime == regime]
    valeur = {RACL: 0.618, RACD: 0.421}[regime]
    points = points_au_texte(carriere, regime)
    assert points > 0
    assert sum(_points(simulateur, carriere, regime).values()) == pytest.approx(points)
    retenus = min(points, {RACL: 55_000, RACD: 120_000}[regime])
    assert pension.montant == pytest.approx(retenus * valeur, rel=1e-9), pension.detail


@pytest.mark.parametrize("naissance,debut", [(1960, 30.0), (1976, 50.0)])
def test_sous_850_points_le_petit_auteur_lyrique_n_a_qu_un_capital(simulateur, naissance, debut):
    """Le cas 3 du dossier de l'IRCEC : né en 1960, auteur lyrique à un dixième
    du salaire moyen de trente à soixante-quatre ans. Aucun point avant 2014,
    faute des 85 points, quelques dizaines par an ensuite, moins de 850 en
    tout : « un versement forfaitaire unique et définitif égal à quinze fois le
    montant annuel de la prestation » (règlement du RACL, article 23). Né en 1976
    et auteur à cinquante ans, de même en 2040 : ses points se comptent encore."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="auteur_lyrique", age_debut=debut, niveau_salaire=0.10)],
        age_liquidation=64.0, macro=simulateur.macro)
    points = _points(simulateur, carriere, RACL)
    assert min(points) >= 2013 and 0 < sum(points.values()) < 850, points
    racl, = [p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
             if p.regime == RACL]
    assert racl.capital == pytest.approx(15 * racl.montant)


@pytest.mark.parametrize("regime,points,service", [
    (RAAP, 88.59, 9.75), (RACD, 1_674, 0.421), (RACL, 631, 0.618)])
def test_apres_2026_le_prix_et_la_valeur_suivent_les_prix(simulateur, regime, points, service):
    """Aucun texte ne fixe les exercices à venir : les deux valeurs suivent les prix
    de l'année d'avant, au rendement de 2026. 100 000 € de 2026, portés aux prix,
    achètent en 2045 les points qu'ils achètent en 2026, à 8 %, 8 % et 6,5 %, et
    chacun se sert à la valeur de 2026 portée aux prix. Les points restent ainsi
    comptés, entre leurs bornes, et le total comparé à ce qui ouvre la pension."""
    hausse = simulateur.macro.coefficient_prix(2025, 2044)
    assert hausse > 1.2
    annee = 2045 if regime == RACD else 2044
    assert _points_d_une_annee(simulateur, regime, annee, 100_000.0 * hausse) \
        == pytest.approx(points)
    valeur, _ = liquider.valeur_du_point(simulateur.scenario_actuel, regime, 2045)
    assert valeur == pytest.approx(service * hausse)


@pytest.mark.parametrize("regime,en_2017,en_2026", [
    (RAAP, 8.24, 9.75), (AMENAGE, 8.24, 9.75), (RACD, 0.366, 0.421), (RACL, 0.530, 0.618)])
def test_la_pension_servie_suit_la_valeur_du_point(simulateur, regime, en_2017, en_2026):
    """« Le montant de la pension [est] le produit du nombre de points […] par la
    valeur du point », que le conseil d'administration fixe chaque année : la
    pension prise en juillet 2017 vaut en 2026 les mêmes points, à la valeur de
    2026 (guides de 2017 et de 2026)."""
    import datetime

    from facade import PensionServie
    from retraite_notionnelle.donnees.chargement import Fiabilite
    from retraite_notionnelle.types_du_pont.droit import PensionRegime

    pension = PensionRegime(regime, 1_000.0, "points", "", Fiabilite.HAUTE)
    coefficient, regle, _ = PensionServie(simulateur).coefficient(
        pension, 2017, datetime.date(2017, 7, 1), datetime.date(2026, 7, 1), None)
    assert regle == "point"
    assert coefficient == pytest.approx(en_2026 / en_2017)
