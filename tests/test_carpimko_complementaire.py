"""La complémentaire de la CARPIMKO au texte : des points, servis à leur valeur.

Chaque valeur attendue vient du texte ou de la caisse, jamais du code :

- les points de l'année, article 1er du règlement en vigueur (arrêté du
  10 juillet 2026, annexe, III, JORFARTI000054435915) : « du 1er janvier 1956
  à 1967 inclus : 4 points de retraite ; en 1968 : 6 points ; de 1969 à 1995
  inclus : 8 points », puis, de 1996 à 2025, « 8 points au titre de la
  cotisation forfaitaire ; 22 points maximum au titre de la cotisation
  proportionnelle » ; depuis 2026, la cotisation « divis[ée] par le coût
  d'acquisition d'un point » (décret n° 84-143, article 2,
  LEGIARTI000054168663) ;
- la pension, article 8 du même règlement : « La retraite complémentaire est
  égale au produit de la valeur du point par le nombre total de points acquis
  par l'affilié à la date de prise d'effet de ses droits. »

Jusqu'au 31 décembre 2026, le modèle portait chaque cotisation aux prix de
l'année du départ et les servait toutes au rendement de cette seule année,
5,49 % en 2026, quand la caisse en a servi 23,07 % en 2000.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest
import yaml

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

import facade
from facade import Carriere, Simulateur, liquider, releve

REGIME = "carpimko_complementaire"
FRANC = 6.55957


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _valeurs(mesure: str) -> dict[int, float]:
    chemin = RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv"
    with open(chemin, encoding="utf-8") as f:
        lignes = csv.reader(ligne for ligne in f if not ligne.startswith("#"))
        return {int(a): float(v) for (r, a, m, v, _) in lignes if r == REGIME and m == mesure}


def _cotisation(annee: int) -> dict:
    chemin = RACINE_DONNEES / "reference" / "regimes" / f"{REGIME}.yaml"
    for ligne in yaml.safe_load(chemin.read_text(encoding="utf-8"))["cotisation"]:
        if ligne["du"].year <= annee and (ligne.get("au") is None or annee < ligne["au"].year):
            return ligne
    raise KeyError(annee)


#: Les montants des décrets annuels : (cotisation forfaitaire, seuil, plafond),
#: en francs jusqu'en 2001. 1980, 1981, 1983 et 1989 sont lus au fac-similé du
#: Journal officiel (11 juin 1980, p. 1435 ; 9 septembre 1981, p. 2402 ;
#: 8 juillet 1983, p. 2102 ; 17 mai 1989, p. 6207) ; 1991 à l'article que
#: l'index range sous un autre décret (JORFARTI000001183737) ; les autres à
#: l'article de chaque décret annuel, dans l'index LEGI, puis JORF ; 2005 et
#: 2006 aux décrets n° 2005-1683 et n° 2006-1579, dont l'index a perdu le signe
#: de l'euro (JORFARTI000001297264, JORFARTI000001858386). Le décret de 1982
#: (n° 82-654) n'est pas lu.
MONTANTS_DES_DECRETS = {
    **{annee: (forfait, None, None) for annee, forfait in {
        1980: 1_176, 1981: 1_328, 1983: 1_696, 1984: 1_800, 1985: 1_932, 1986: 2_020,
        1987: 2_068, 1988: 2_138, 1989: 2_208, 1990: 2_288, 1991: 2_376, 1992: 2_448,
        1993: 2_516, 1994: 2_616, 1995: 2_716}.items()},
    1996: (2_820, 141_000, 399_500), 1997: (2_952, 147_600, 418_200),
    1998: (3_120, 156_000, 442_000), 1999: (3_312, 165_600, 469_200),
    2000: (3_528, 165_600, 489_000), 2001: (3_792, 165_600, 513_200),
    **{annee: (forfait, 25_246, plafond) for annee, (forfait, plafond) in {
        2002: (624, 82_446), 2003: (680, 87_586), 2004: (696, 89_046),
        2005: (760, 94_913), 2006: (832, 101_513), 2007: (912, 108_846),
        2008: (992, 116_179), 2009: (1_024, 119_113), 2010: (1_104, 126_446),
        2011: (1_200, 135_246), 2012: (1_296, 144_046), 2013: (1_376, 151_379),
        2014: (1_392, 152_846), 2015: (1_400, 153_579), 2016: (1_400, 153_579),
        2017: (1_456, 158_713), 2018: (1_528, 165_313), 2019: (1_624, 174_113),
        2020: (1_648, 176_313), 2021: (1_744, 185_113), 2022: (1_840, 193_913),
        2023: (1_944, 203_446), 2024: (2_176, 224_713), 2025: (2_312, 237_179)}.items()},
}


@pytest.mark.parametrize("annee", sorted(MONTANTS_DES_DECRETS))
def test_la_fiche_porte_les_montants_du_decret_de_l_annee(annee):
    forfait, seuil, plafond = MONTANTS_DES_DECRETS[annee]
    unite = FRANC if annee < 2002 else 1.0
    ligne = _cotisation(annee)
    assert ligne["cotisation_forfaitaire_annee"] == annee
    assert ligne["cotisation_forfaitaire_euros"] == pytest.approx(forfait / unite, abs=0.005)
    if seuil is None:
        assert ligne["taux_cotisation_retraite"] == 0.0
    else:
        assert ligne["taux_cotisation_retraite"] == 0.03
        assert ligne["borne_basse_euros"] == pytest.approx(seuil / unite, abs=0.5)
        assert ligne["borne_haute_euros"] == pytest.approx(plafond / unite, abs=0.5)


@pytest.mark.parametrize("annee", range(1996, 2026))
def test_le_forfait_ouvre_8_points_et_la_proportionnelle_22_au_plus(annee):
    """Règlement de 2026, article 1er, 1). Le prix du point étant celui du
    forfait, le plafond de l'assiette doit en ouvrir vingt-deux : le décret de
    chaque année le vérifie de lui-même, à la deuxième décimale."""
    ligne = _cotisation(annee)
    prix = _valeurs("salaire_reference")[annee]
    assert ligne["cotisation_forfaitaire_euros"] / prix == pytest.approx(8, abs=1e-3)
    au_plafond = ligne["taux_cotisation_retraite"] * (
        ligne["borne_haute_euros"] - ligne["borne_basse_euros"])
    assert au_plafond / prix == pytest.approx(22, abs=0.02)


#: Une année de cotisation, son revenu en euros, et les points que le texte y
#: attache.
POINTS_AU_TEXTE = {
    (1960, 3_000.0): 4,
    (1968, 5_000.0): 6,
    (1969, 5_000.0): 8,
    (1983, 12_000.0): 8,
    (1984, 15_000.0): 8,
    (1995, 200_000.0): 8,
    # Au plafond du décret : 8 + 22.
    (1996, 399_500 / FRANC): 30,
    (2005, 94_913.0): 30,
    (2006, 101_513.0): 30,
    (2025, 300_000.0): 30,
    # Sous le seuil de l'assiette proportionnelle, le forfait seul.
    (2001, 25_000.0): 8,
    # 2 312 € pour huit points, 289 € le point : 3 % de 14 754 €.
    (2025, 40_000.0): 8 + 0.03 * (40_000 - 25_246) / 289,
    # 8,7 % du revenu, à 391 € le point ; un demi-plafond au moins.
    (2026, 48_060.0): 0.087 * 48_060 / 391,
    (2026, 10_000.0): 0.087 * 24_030 / 391,
}


def _carriere(annees_et_revenus, naissance=1955, liquidation=65.0, **jour):
    return Carriere.depuis_lignes(
        naissance, "F",
        [AnneeCarriere(annee=annee, affiliation="auxiliaire_medical", revenu=revenu,
                       trimestres_valides=4) for annee, revenu in annees_et_revenus],
        age_liquidation=liquidation, **jour)


def _points(simulateur, carriere) -> dict[int, float]:
    points: dict[int, float] = {}
    for regime, annee, nombre, *_ in releve.construire(
            simulateur.scenario_actuel, carriere).droits.points:
        if regime == REGIME:
            points[annee] = points.get(annee, 0.0) + nombre
    return points


@pytest.mark.parametrize("annee, revenu", sorted(POINTS_AU_TEXTE))
def test_chaque_annee_inscrit_les_points_du_texte(simulateur, annee, revenu):
    naissance = 1925 if annee < 1975 else 1962
    carriere = _carriere([(annee, revenu)], naissance, 70.0)
    assert _points(simulateur, carriere).get(annee, 0.0) == pytest.approx(
        POINTS_AU_TEXTE[annee, revenu], abs=0.01)


def _pension(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {p.regime: p for p in resultat.pensions_par_regime}[REGIME]


def test_la_pension_est_le_produit_des_points_par_la_valeur_du_point(simulateur):
    """Règlement, article 8. Née en 1955, partie à 65 ans en 2020, l'âge de son
    taux plein : trois années au seul forfait, 1984, 1995 et 2001, vingt-quatre
    points à 20,16 €, la valeur de 2020 que publie la caisse. Le moteur portait
    ces trois cotisations aux prix de 2020 et les servait à 9,79 %."""
    carriere = _carriere([(1984, 12_000.0), (1995, 15_000.0), (2001, 20_000.0)])
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(24 * 20.16, abs=0.01), pension.detail


@pytest.mark.exterieure("CARPIMKO, page « Cumul emploi-retraite »")
def test_l_annee_de_cumul_de_la_caisse_vaut_8_points_a_21_28_euros(simulateur):
    """« 8 points/an. Valeur du point 21,28 € », écrit la caisse de l'année
    2025 au seul forfait (page « Cumul emploi-retraite »). Née en janvier 1959,
    partie à l'âge de son taux plein, 66 ans et 4 mois, en 2025."""
    carriere = _carriere([(2010, 20_000.0)], 1959, 66 + 4 / 12)
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(8 * 21.28, abs=0.01), pension.detail


@pytest.mark.exterieure(
    "CARPIMKO, page « Cumul emploi-retraite »", pension="carpimko_complementaire")
def test_la_carriere_que_la_caisse_donne_en_exemple(simulateur):
    """« Pascal a cotisé pendant 42 ans à la CARPIMKO, avec un revenu constant
    de 47 429 € (revenu moyen d'un auxiliaire médical en 2021). Il demande sa
    retraite au 1er janvier 2025 […] 9 576 € pour le régime complémentaire »
    (page « Cumul emploi-retraite ») : 450 points à 21,28 €. De 1983 à 2024,
    ce revenu tenu aux prix de 2021 en ouvre 452 aux décrets de chaque année ; né
    le 1er janvier 1961, il a 64 ans le jour de sa pension.
    La caisse ne dit pas comment elle remonte le temps, d'où la tolérance d'un
    centième. Au rendement de l'année du départ, le modèle servait 5 155,87 €."""
    assert 450 * 21.28 == 9_576
    macro = simulateur.macro
    carriere = _carriere(
        [(annee, 47_429 * macro.coefficient_prix(2021, annee)) for annee in range(1983, 2025)],
        1961, 64.0, mois_naissance=1, jour_naissance=1)
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(9_576, rel=0.01), pension.detail


@pytest.mark.parametrize("annee, valeur", [
    (2010, 18.08), (2011, 18.28), (2012, 18.68), (2013, 19.04), (2014, 19.24),
    (2015, 19.32), (2016, 19.32), (2017, 19.36), (2018, 19.60), (2019, 19.88),
    (2020, 20.16), (2021, 20.20), (2023, 20.64), (2024, 20.88), (2025, 21.28),
    (2026, 21.48)])
def test_la_valeur_du_point_est_celle_que_la_caisse_publie(annee, valeur):
    # « Evolution de la valeur du point de retraite du Régime Complémentaire
    # depuis 2010 », qui passe de 2015 à 2017 : la valeur n'a pas changé en
    # 2016 ; 2026 : page « Calcul de ma retraite ».
    assert _valeurs("valeur_service")[annee] == pytest.approx(valeur, abs=1e-6)


@pytest.mark.parametrize("annee, mois, valeur", [
    (2021, 12, 20.20), (2022, 1, 20.36), (2022, 6, 20.36), (2022, 7, 20.40), (2023, 1, 20.64),
    (2026, 12, 21.48)])
def test_la_valeur_du_point_de_2022_change_au_1er_juillet(simulateur, annee, mois, valeur):
    # Même document : par trimestre, 5,09 € au 1er janvier 2022 et 5,10 € au
    # 1er juillet, soit 20,36 € puis 20,40 € par an.
    servie = liquider.valeur_du_point(
        simulateur.scenario_actuel, REGIME, DateMois(annee, mois))[0]
    assert servie == pytest.approx(valeur, abs=1e-6)


@pytest.mark.parametrize("annee, rendement", [(2000, 0.2307), (2009, 0.1406)])
def test_le_rendement_est_celui_que_la_cnavpl_ecrit(annee, rendement):
    """« Le régime complémentaire de la CARPIMKO, dont le rendement était
    supérieur à 30 % à la fin des années 80, avait encore un rendement de
    23,07 % en 2000. En 2009, celui-ci n'est plus que de 14,06 % » (CNAVPL,
    « L'assurance vieillesse des professions libérales », document n° 11 du
    Conseil d'orientation des retraites, 8 avril 2009, p. 16) ; « auxiliaires
    médicaux : 18 € » en 2009 (annexe 5)."""
    service, prix = _valeurs("valeur_service")[annee], _valeurs("salaire_reference")[annee]
    assert service / prix == pytest.approx(rendement, abs=5e-5)
    if annee == 2009:
        assert service == 18.0


@pytest.mark.exterieure("CNAVPL, séance du COR du 8 avril 2009, document n° 11")
def test_le_rendement_est_de_30_pour_cent_a_la_fin_des_annees_1980(simulateur):
    """Même phrase de la CNAVPL. Avant 2000, la valeur du point n'est pas
    publiée : le modèle ramène celle de 2000 par les prix, sur le prix d'achat du
    décret de l'année, et retrouve les 30 % à un demi-point près, de 1986 à
    1989. Le rendement qu'il reconduisait, 13,10 %, était celui de 2010."""
    for annee in range(1986, 1990):
        servie = liquider.valeur_du_point(simulateur.scenario_actuel, REGIME, annee)[0]
        assert servie / _valeurs("salaire_reference")[annee] == pytest.approx(0.30, abs=0.005)


def points_au_texte(carriere) -> float:
    """Les points d'une carrière d'auxiliaire médical au règlement, article 1er,
    depuis les seuls montants des décrets (``MONTANTS_DES_DECRETS``)."""
    return sum(_points_de_l_annee(ligne) for ligne in carriere.lignes if ligne.annee >= 1956)


def _points_de_l_annee(ligne) -> float:
    """Ceux d'une année ; ceux de l'année incomplète au prorata, que le modèle
    présume et qu'aucun texte n'écrit."""
    part = ligne.fraction_annee
    revenu = ligne.revenu / part
    if ligne.annee < 1968:
        return 4 * part
    if ligne.annee == 1968:
        return 6 * part
    if ligne.annee < 1996:
        return 8 * part
    if ligne.annee < 2026:
        unite = FRANC if ligne.annee < 2002 else 1.0
        seuil, plafond = (borne / unite for borne in MONTANTS_DES_DECRETS[ligne.annee][1:])
        assiette = max(0.0, min(revenu, plafond) - seuil)
        return (8 + 22 * assiette / (plafond - seuil)) * part
    return 0.087 * min(max(revenu, 48_060 / 2), 3 * 48_060) / 391 * part


#: (naissance, entrée, départ, niveau de revenu) : la valeur du point à la date
#: d'effet et le coefficient, posés à la main. Né le 10 novembre 1959, parti à
#: 67 ans : le 1er janvier 2027, trois trimestres après son taux plein, 1,0375,
#: à la valeur de 2026 en euros de 2026. Né en mai 1945, entré à 22 ans en mai
#: 1967, parti à 65 ans en 2010.
CARRIERES_ENTIERES = {
    ((1959, 11, 10), 26.0, 67.0, 1.0): (21.48, 1.0375),
    ((1959, 11, 10), 26.0, 67.0, 2.0): (21.48, 1.0375),
    ((1945, 5, 10), 22.0, 65.0, 1.0): (18.08, 1.0),
}


@pytest.mark.parametrize("cas", CARRIERES_ENTIERES)
def test_une_carriere_entiere_se_refait_au_texte(simulateur, cas):
    (annee, mois, jour), entree, depart, niveau = cas
    valeur, coefficient = CARRIERES_ENTIERES[cas]
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=mois, jour_naissance=jour, sexe="F",
        metiers=[Metier(affiliation="auxiliaire_medical", age_debut=entree,
                        niveau_salaire=niveau)],
        age_liquidation=depart, macro=simulateur.macro)
    pension = _pension(simulateur, carriere)
    # Le plafond de l'assiette, arrondi à l'euro, n'ouvre 22 points qu'à un
    # centième près : la tolérance est d'un point sur dix mille.
    assert pension.montant == pytest.approx(
        points_au_texte(carriere) * valeur * coefficient, rel=1e-4), pension.detail


def test_le_recuperateur_lit_les_decrets_dont_l_euro_manque():
    """Les décrets de 2005 et de 2006 sont dans l'index sans le signe de
    l'euro, « 760 . » : le récupérateur, qui l'exigeait, n'en gardait que les
    taux, et la fiche reconduisait les 696 € de 2004."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "fetch"))
    from jorf_cotisations_liberales import depouiller

    corps = (
        "Section professionnelle des auxiliaires médicaux Cotisation forfaitaire : 760 . "
        "Taux de la cotisation proportionnelle : 3 %. Limites de l'assiette de la cotisation "
        "proportionnelle : Seuil : 25 246 . Plafond : 94 913 . Section professionnelle des "
        "vétérinaires Taux d'appel de la cotisation : 87 %. Section professionnelle des "
        "experts-comptables Classe IV : 1 987 . Section professionnelle des architectes "
        "Classe 1 : 756 .")
    lus = depouiller(corps)
    assert lus["carpimko"] == {
        "cotisation forfaitaire": (760.0, "euros"),
        "taux de la cotisation proportionnelle": (3.0, "%"),
        "seuil": (25_246.0, "euros"), "plafond": (94_913.0, "euros")}
    assert lus["carpv"] == {"taux d'appel de la cotisation": (87.0, "%")}
    assert lus["cavec"] == {"classe iv": (1_987.0, "euros")}
