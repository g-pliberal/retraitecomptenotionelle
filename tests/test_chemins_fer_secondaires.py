"""Les chemins de fer secondaires au texte : les tests qui ouvriront l'intégration.

Proposés le 24 novembre 2026, posés le 5 décembre 2026 avec le premier lot de
l'intégration : le routage, les deux catégories, le salaire moyen des trois dernières
années et ses coefficients, l'année de stage ; le minimum de l'article 17 bis et
l'écrêtement avec le deuxième lot, la majoration pour enfants avec le troisième. La
limite d'âge vient avec son lot, la revalorisation propre de la caisse avec le sien.
Chaque valeur
attendue est calculée à la main depuis le texte cité ; aucune ne vient du moteur.

Les montants sont en euros courants de la date d'effet, par an ; les francs se
convertissent à 6,55957 F pour un euro. Les carrières sont écrites ligne à ligne,
salaires nominaux, pour que le salaire moyen se calcule sans série macro.
"""
from __future__ import annotations

import csv
import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

from facade import Carriere, PensionServie, Simulateur, departs, limite_age

RACINE = Path(__file__).resolve().parents[1]
LEGISLATION = RACINE / "data" / "reference" / "legislation"
F = 6.55957
SEDENTAIRE = "agent_chemins_fer_secondaires"
ACTIF = "agent_chemins_fer_secondaires_actif"


@pytest.fixture(scope="module")
def simulateur():
    return Simulateur(Parametres())


def _carriere(statut, naissance, debut, fin, salaires, age, **options):
    """Agent du 1er janvier de `debut` au 31 décembre de `fin`, né le 15 janvier ;
    `salaires` donne le salaire des dernières années, 1 000 € les autres."""
    return Carriere(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15,
        sexe=options.pop("sexe", "H"),
        age_liquidation=age, identifiant=f"{statut} {naissance}",
        lignes=[AnneeCarriere(annee=an, revenu=salaires.get(an, 1_000.0),
                              trimestres_valides=4, affiliation=statut)
                for an in range(debut, fin + 1)],
        **options)


def _pension(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pensions = {p.regime: p for p in resultat.pensions_par_regime}
    return pensions["chemins_fer_secondaires"]


def test_l_agent_embauche_avant_octobre_1954_reste_a_la_caisse_jusqu_a_son_depart(simulateur):
    """Décret n° 54-953 du 14 septembre 1954, article 4 (JO du 23 septembre 1954) :
    seuls les agents « embauchés postérieurement au 1er octobre 1954 » vont au
    régime général ; les autres restent à la caisse autonome mutuelle, et la loi
    de 1922 les liquide encore (D. 715-1). Rouge aujourd'hui : le routage les passe
    tous au régime général en 1955."""
    affiliations = simulateur.affiliations
    for statut in (SEDENTAIRE, ACTIF):
        for annee in (1950, 1955, 1970, 1990):
            assert affiliations.regimes(statut, annee, DateMois(1950, 1)) == (
                "chemins_fer_secondaires",), (statut, annee)
        # L'embauché de novembre 1954 relève du droit commun, année pour année.
        for annee in (1955, 1960, 1975):
            assert (affiliations.regimes(statut, annee, DateMois(1954, 11))
                    == affiliations.regimes("salarie_prive_non_cadre", annee,
                                            DateMois(1954, 11))), (statut, annee)


def test_le_sedentaire_liquide_au_soixantieme_du_salaire_des_trois_dernieres_annees(simulateur):
    """Loi du 22 juillet 1922, article 12, 1°, et article 13, 1° (rédactions de 1943) :
    à soixante ans après trente ans de services, « un soixantième du salaire moyen
    des trois dernières années et par année d'affiliation » ; l'affiliation part
    après un an de service (article 3). Les salaires sont affectés des
    coefficients de l'arrêté du 21 avril 1975 (article 2) pour les entrées en
    jouissance de 1975 : 1,298 pour 1972, 1,157 pour 1973, 1 pour 1974. Agent du
    1er janvier 1935 au 31 décembre 1974, né le 15 janvier 1915 : 39 années
    d'affiliation, salaire moyen (3 000 × 1,298 + 3 300 × 1,157 + 3 600) / 3 =
    3 770,70 €, pension 39/60 × 3 770,70 = 2 450,955 € par an dès le 1er février
    1975. Rouge avant l'intégration : le modèle prenait 75 % des six derniers mois
    sur 150 trimestres, et sortait l'agent du régime en 1955."""
    carriere = _carriere(SEDENTAIRE, 1915, 1935, 1974,
                         {1972: 3_000.0, 1973: 3_300.0, 1974: 3_600.0}, 60.0)
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(
        39 / 60 * (3_000.0 * 1.298 + 3_300.0 * 1.157 + 3_600.0) / 3, abs=0.01)


def test_le_salaire_moyen_est_celui_des_trente_six_derniers_mois(simulateur):
    """Article 13, 1° : le salaire moyen « des trois dernières années », lu comme
    les trente-six mois qui précèdent la cessation. Le sédentaire du test qui
    précède cesse le 30 juin 1974, payé 1 800 € pour ces six mois ; ses trente-six
    derniers mois sont la seconde moitié de 1971 (2 800 € l'an, coefficient
    1,460), 1972 (3 000 €, 1,298), 1973 (3 300 €, 1,157) et la première moitié de
    1974 (1 800 €, 1) : (1 400 × 1,460 + 3 000 × 1,298 + 3 300 × 1,157 + 1 800) / 3
    = 3 852,03 €. Trente-neuf ans et demi de services, l'année de stage ôtée :
    154 trimestres, 154/180 × 0,75 = 38,5/60 ; pension dès le 1er février 1975,
    38,5/60 × 3 852,03 = 2 471,72 €. Une année incomplète comptée pour une année
    entière donnerait (3 000 × 1,298 + 3 300 × 1,157 + 1 800) / 3 = 3 170,70 €."""
    lignes = [AnneeCarriere(annee=an, revenu={1971: 2_800.0, 1972: 3_000.0,
                                              1973: 3_300.0}.get(an, 1_000.0),
                            trimestres_valides=4, affiliation=SEDENTAIRE)
              for an in range(1935, 1974)]
    lignes.append(AnneeCarriere(annee=1974, revenu=1_800.0, trimestres_valides=2,
                                fraction_annee=0.5, affiliation=SEDENTAIRE))
    carriere = Carriere(annee_naissance=1915, mois_naissance=1, jour_naissance=15,
                        sexe="H", age_liquidation=60.0, identifiant="trente-six mois",
                        lignes=lignes)
    attendu = 38.5 / 60 * (1_400.0 * 1.460 + 3_000.0 * 1.298 + 3_300.0 * 1.157
                           + 1_800.0) / 3
    assert _pension(simulateur, carriere).montant == pytest.approx(attendu, abs=0.01)


def test_l_actif_liquide_a_cinquante_cinq_ans_au_cinquantieme(simulateur):
    """Article 12, 1°, et article 13, 1° (1943) : à cinquante-cinq ans après
    vingt-cinq ans de services dont quinze en catégorie B, un cinquantième par
    année. Coefficients de l'arrêté du 5 mai 1980 (article 2) : 1,302 pour 1977,
    1,130 pour 1978, 1 pour 1979. Agent actif du 1er janvier 1945 au 31 décembre
    1979, né le 15 janvier 1925 : 34 années d'affiliation, salaire moyen
    (6 000 × 1,302 + 6 600 × 1,130 + 7 200) / 3 = 7 490 €, pension 34/50 × 7 490
    = 5 093,20 € dès le 1er février 1980. Rouge avant l'intégration : le statut
    actif n'existait pas."""
    carriere = _carriere(ACTIF, 1925, 1945, 1979,
                         {1977: 6_000.0, 1978: 6_600.0, 1979: 7_200.0}, 55.0)
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(
        34 / 50 * (6_000.0 * 1.302 + 6_600.0 * 1.130 + 7_200.0) / 3, abs=0.01)


def _table(nom):
    with open(LEGISLATION / nom, encoding="utf-8") as f:
        return list(csv.DictReader(ligne for ligne in f if not ligne.startswith("#")))


def test_les_seuils_lus_de_l_ecretement_sont_ceux_des_arretes():
    """Article 13, 5°, et arrêtés de révision : premier semestre 1984, 159 231,
    212 313, 291 320 et 398 731 F (arrêté du 30 décembre 1983, article 3) ;
    premier semestre 1990, 200 652, 267 546, 367 107 et 502 463 F (arrêté du
    26 décembre 1989, article 3) ; depuis le 1er juillet 1992, 214 241, 285 665,
    391 970 et 536 493 F (article 13 de 1992). Et la part au-delà de 225 000 F
    en 1946 ne compte pas (loi n° 46-1073, JO du 18 mai 1946). Rouge aujourd'hui :
    la table n'existe pas."""
    lignes = {l["date_effet_depuis"]: l for l in _table("ecretement_pension_chemins_fer_secondaires.csv")}
    seuils = lambda d: tuple(int(lignes[d][f"seuil_{i}"]) for i in range(1, 5))  # noqa: E731
    assert seuils("1984-01-01") == (159231, 212313, 291320, 398731)
    assert seuils("1990-01-01") == (200652, 267546, 367107, 502463)
    assert seuils("1992-07-01") == (214241, 285665, 391970, 536493)
    assert float(lignes["1945-02-01"]["part_au_dela"]) == 0.0


def test_un_semestre_d_ecretement_suit_le_precedent_par_le_coefficient_des_pensions():
    """Les seuils lus d'un semestre au suivant suivent, au franc près, le
    coefficient de revalorisation des pensions du même arrêté : 1,013 au
    1er juillet 1990 (200 652 × 1,013 = 203 260 F), 1,018 au 1er juillet 1992
    (210 453 × 1,018 = 214 241 F). C'est la règle qui reconstitue les semestres
    non lus (1989)."""
    lignes = {l["date_effet_depuis"]: int(l["seuil_1"])
              for l in _table("ecretement_pension_chemins_fer_secondaires.csv") if l["seuil_1"]}
    assert round(lignes["1990-01-01"] * 1.013) == lignes["1990-07-01"]
    assert round(lignes["1992-01-01"] * 1.018) == lignes["1992-07-01"]


# Le deuxième lot : l'écrêtement de l'article 13 et le minimum de l'article 17 bis.

def _ecretee(pension, seuils):
    """Article 13, 4° (1943) puis 5° : la part de la pension entre le premier et
    le deuxième seuil réduite de moitié, entre le deuxième et le troisième des
    deux tiers, entre le troisième et le quatrième des trois quarts ; au-delà
    du quatrième, rien. Calcul posé dans l'unité des seuils."""
    s1, s2, s3, s4 = seuils
    if pension <= s1:
        return pension
    return (s1 + (min(pension, s2) - s1) / 2 + max(0.0, min(pension, s3) - s2) / 3
            + max(0.0, min(pension, s4) - s3) / 4)


def test_la_pension_de_1980_est_ecretee_aux_seuils_de_l_arrete(simulateur):
    """Article 13 et arrêté du 5 mai 1980, article 4 : seuils de 104 271,
    139 031, 190 768 et 261 105 F pour les pensions qui prennent effet en 1980.
    Sédentaire du 1er janvier 1935 au 31 décembre 1979, né le 15 janvier 1920,
    payé 40 000 € de 1977 à 1979 : salaire moyen 40 000 × (1,302 + 1,130 + 1) / 3
    = 45 760 € ; 44 années d'affiliation, 44/60 × 45 760 = 33 557,33 €
    (220 121,68 F), sous les trois quarts. Écrêtée : 104 271 + 34 760 / 2
    + 51 737 / 3 + (220 121,68 − 190 768) / 4 = 146 235,09 F, soit 22 293,40 €.
    Rouge avant le deuxième lot : la pension n'était pas écrêtée."""
    carriere = _carriere(SEDENTAIRE, 1920, 1935, 1979,
                         {1977: 40_000.0, 1978: 40_000.0, 1979: 40_000.0}, 60.0)
    calculee = 44 / 60 * 40_000.0 * (1.302 + 1.130 + 1.0) / 3 * F
    attendu = _ecretee(calculee, (104_271, 139_031, 190_768, 261_105)) / F
    assert attendu == pytest.approx(22_293.40, abs=0.01)
    assert _pension(simulateur, carriere).montant == pytest.approx(attendu, abs=0.01)


def test_avant_1960_les_seuils_sont_en_anciens_francs(simulateur):
    """Décret n° 57-1174, article 1er : seuils de 900 000, 1 200 000,
    1 650 000 et 2 250 000 F (anciens francs, cent pour un nouveau franc) pour
    les pensions qui prennent effet en 1957 ; coefficients de l'arrêté du
    22 octobre 1957, article 1er : 1,22 pour 1954,
    1,11 pour 1955, 1 pour 1956. Agent actif du 1er janvier 1930 au
    31 décembre 1956, né le 15 janvier 1902, parti à cinquante-cinq ans :
    26 années d'affiliation, salaire moyen 3 000 × 3,33 / 3 = 3 330 €, pension
    26/50 × 3 330 = 1 731,60 € (1 135 855,14 F anciens). Écrêtée : 900 000
    + 235 855,14 / 2 = 1 017 927,57 F anciens, soit 1 551,82 €."""
    carriere = _carriere(ACTIF, 1902, 1930, 1956,
                         {1954: 3_000.0, 1955: 3_000.0, 1956: 3_000.0}, 55.0)
    calculee = 26 / 50 * 3_000.0 * (1.22 + 1.11 + 1.0) / 3 * F * 100
    attendu = _ecretee(calculee, (900_000, 1_200_000, 1_650_000, 2_250_000)) / F / 100
    assert attendu == pytest.approx(1_551.82, abs=0.01)
    assert _pension(simulateur, carriere).montant == pytest.approx(attendu, abs=0.01)


def test_le_minimum_de_l_article_17_bis_releve_la_pension_de_trente_ans(simulateur):
    """Article 17 bis (décret n° 70-126) : la pension qui rémunère trente années
    de services « ne peut être inférieure à » la somme de l'arrêté de révision,
    21 258 F pour 1980 (arrêté du 5 mai 1980, article 5), « sous réserve de
    l'article 13-4° », les trois quarts du salaire moyen. Sédentaire du
    1er janvier 1949 au 31 décembre 1979, né le 15 janvier 1920 : 30 années
    d'affiliation, salaire moyen 5 000 × (1,302 + 1,130 + 1) / 3 = 5 720 €,
    pension 30/60 × 5 720 = 2 860 € (18 760,37 F), portée à 21 258 F = 3 240,76 €,
    sous les trois quarts (4 290 €). Rouge avant le deuxième lot."""
    carriere = _carriere(SEDENTAIRE, 1920, 1949, 1979,
                         {1977: 5_000.0, 1978: 5_000.0, 1979: 5_000.0}, 60.0)
    assert _pension(simulateur, carriere).montant == pytest.approx(21_258 / F, abs=0.01)


def test_le_minimum_ne_passe_pas_les_trois_quarts_du_salaire_moyen(simulateur):
    """Le même agent payé 2 000 € de 1977 à 1979 : salaire moyen
    2 000 × 3,432 / 3 = 2 288 €, pension 30/60 × 2 288 = 1 144 € ; le minimum,
    3 240,76 €, passe les trois quarts du salaire moyen, 1 716 €, qui bornent
    la pension relevée."""
    carriere = _carriere(SEDENTAIRE, 1920, 1949, 1979,
                         {1977: 2_000.0, 1978: 2_000.0, 1979: 2_000.0}, 60.0)
    assert _pension(simulateur, carriere).montant == pytest.approx(
        0.75 * 2_000.0 * (1.302 + 1.130 + 1.0) / 3, abs=0.01)


def test_le_minimum_demande_trente_ans_de_services(simulateur):
    """Vingt-neuf années d'affiliation (agent du 1er janvier 1950 au 31 décembre
    1979) : pas de minimum ; la pension proportionnelle reste à
    29/60 × 5 720 = 2 764,67 €."""
    carriere = _carriere(SEDENTAIRE, 1920, 1950, 1979,
                         {1977: 5_000.0, 1978: 5_000.0, 1979: 5_000.0}, 60.0)
    assert _pension(simulateur, carriere).montant == pytest.approx(
        29 / 60 * 5_000.0 * (1.302 + 1.130 + 1.0) / 3, abs=0.01)


def test_le_minimum_de_l_actif_demande_vingt_cinq_ans_dont_quinze_actifs(simulateur):
    """Article 17 bis : « vingt-cinq années au moins si le titulaire a accompli
    au moins quinze années de services dans un emploi de la catégorie B ».
    Agent actif du 1er janvier 1954 au 31 décembre 1979, né le 15 janvier 1925,
    parti à cinquante-cinq ans : 25 années d'affiliation, salaire moyen
    5 720 €, pension 25/50 × 5 720 = 2 860 €, portée à 21 258 F = 3 240,76 €."""
    carriere = _carriere(ACTIF, 1925, 1954, 1979,
                         {1977: 5_000.0, 1978: 5_000.0, 1979: 5_000.0}, 55.0)
    assert _pension(simulateur, carriere).montant == pytest.approx(21_258 / F, abs=0.01)


@pytest.mark.parametrize("annee_naissance, mois, francs", [(1926, 8, 36_373), (1926, 11, 36_555)])
def test_le_minimum_presume_du_second_semestre_1986_est_servi(simulateur, annee_naissance,
                                                               mois, francs):
    """Second semestre 1986, somme qu'aucun texte lu ne fixe (fiche, version
    supposée) : de juillet à septembre, celle de janvier, 36 373 F (arrêté du
    20 février 1986, article 4) ; depuis le 1er octobre, revalorisée de 0,5 %
    comme les pensions, 36 555 F. Sédentaire né en 1926, agent de 1950 au
    31 décembre 1985 (35 années d'affiliation), à 8 000 € l'an : salaire moyen
    de 8 000 € au moins, pension de 35/60 de ce salaire, sous les 5 545 €
    de la somme tant que le salaire moyen reste sous 9 506 € ; portée à la
    somme, sous les trois quarts du salaire moyen (6 000 € au moins)."""
    carriere = Carriere(
        annee_naissance=annee_naissance, mois_naissance=mois - 1 if mois > 1 else 1,
        jour_naissance=15, sexe="H", age_liquidation=60.0, identifiant="1986",
        lignes=[AnneeCarriere(annee=an, revenu=8_000.0, trimestres_valides=4,
                              affiliation=SEDENTAIRE) for an in range(1950, 1986)])
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(francs / F, abs=0.01)


# La majoration pour enfants (loi du 22 juillet 1922, article 12, 4°) : fiche
# enfants_chemins_fer_secondaires, troisième lot.

TROIS_ENFANTS = {"nombre_enfants": 3, "naissances_enfants": ("1940-03", "1943-03", "1946-03")}


def _majoration(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = dict(next((a.par_regime for a in resultat.avantages_appliques
                        if a.code == "majoration_enfants"), ()))
    return resultat, servie.get("chemins_fer_secondaires", 0.0)


@pytest.mark.parametrize("sexe", ["H", "F"])
def test_la_majoration_de_dix_pour_cent_va_au_pere_comme_a_la_mere(simulateur, sexe):
    """Article 12, 4°, rédaction de l'ordonnance du 2 décembre 1944 (depuis 1943) :
    « La pension d'ancienneté [...] est majorée de 10 p. 100 pour tout agent ayant
    élevé trois enfants jusqu'à l'âge de 16 ans » ; aucune bonification de durée.
    Le sédentaire du test du soixantième, père ou mère de trois enfants nés en
    1940, 1943 et 1946 : 2 450,955 € de pension, 245,0955 € de majoration,
    2 696,05 € en tout ; la mère n'a pas d'années de plus."""
    carriere = _carriere(SEDENTAIRE, 1915, 1935, 1974,
                         {1972: 3_000.0, 1973: 3_300.0, 1974: 3_600.0}, 60.0,
                         sexe=sexe, **TROIS_ENFANTS)
    resultat, majoration = _majoration(simulateur, carriere)
    assert _pension(simulateur, carriere).montant == pytest.approx(2_450.955, abs=0.01)
    assert majoration == pytest.approx(245.0955, abs=0.01)


def test_avant_octobre_1968_la_retraite_proportionnelle_n_est_pas_majoree(simulateur):
    """Article 12, 4°, de 1943 à 1970 : seule « la pension d'ancienneté » est
    majorée, et depuis le 24 mars 1957 la pension de réforme après vingt-cinq ou
    trente ans (loi n° 57-354) ; la retraite proportionnelle de l'article 14 ne
    l'est pas. Le décret n° 70-126 (article 1er, II) ne vaut « qu'aux agents qui
    quittent le service après le 30 septembre 1968 ». Né le 15 janvier 1905,
    sédentaire de 1945 au 31 décembre 1964, parti à soixante ans : 19 années
    d'affiliation, retraite proportionnelle, aucune majoration."""
    carriere = _carriere(SEDENTAIRE, 1905, 1945, 1964, {}, 60.0, **TROIS_ENFANTS)
    resultat, majoration = _majoration(simulateur, carriere)
    assert _pension(simulateur, carriere).montant > 0.0
    assert majoration == 0.0


def test_apres_septembre_1968_toute_pension_est_majoree(simulateur):
    """Décret n° 70-126, article 1er, I : « Quelle que soit la nature de la
    pension », pour l'agent qui quitte le service après le 30 septembre 1968. Né
    le 15 janvier 1911, sédentaire de 1951 au 31 décembre 1970, parti à soixante
    ans en février 1971 : 19 années d'affiliation, salaire moyen 1 000 × (1,221 +
    1,102 + 1) / 3 = 1 107,67 € (arrêté du 28 mai 1971, article 2), retraite
    proportionnelle de 19/60 = 350,76 €, majorée de 10 %, 35,08 €."""
    carriere = _carriere(SEDENTAIRE, 1911, 1951, 1970, {}, 60.0, **TROIS_ENFANTS)
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(19 / 60 * 1_000.0 * (1.221 + 1.102 + 1) / 3,
                                            abs=0.01)
    resultat, majoration = _majoration(simulateur, carriere)
    assert majoration == pytest.approx(0.10 * 19 / 60 * 1_000.0 * (1.221 + 1.102 + 1) / 3,
                                       abs=0.01)


def test_la_pension_majoree_ne_passe_pas_le_dernier_salaire_d_activite(simulateur):
    """Article 12, 4° : « Les majorations pour enfants [...] ne pourront pas, en
    s'ajoutant à cette pension, la porter au delà du dernier salaire d'activité
    soumis à retenue pour pension ». Le sédentaire de 1915, à 4 000 € en 1972 et
    1973, 3 000 € en 1974 : salaire moyen (4 000 × 1,298 + 4 000 × 1,157 +
    3 000) / 3 = 4 273,33 €, pension 39/60 = 2 777,67 € ; 10 % la porteraient à
    3 055,43 €, au-delà des 3 000 € de 1974 : la majoration est de 222,33 €."""
    carriere = _carriere(SEDENTAIRE, 1915, 1935, 1974,
                         {1972: 4_000.0, 1973: 4_000.0, 1974: 3_000.0}, 60.0, **TROIS_ENFANTS)
    pension = _pension(simulateur, carriere)
    assert pension.montant == pytest.approx(
        39 / 60 * (4_000.0 * 1.298 + 4_000.0 * 1.157 + 3_000.0) / 3, abs=0.01)
    resultat, majoration = _majoration(simulateur, carriere)
    assert majoration == pytest.approx(222.33, abs=0.01)


def test_le_dernier_salaire_qui_borne_est_porte_comme_le_salaire_moyen(simulateur):
    """Le dernier salaire d'activité se compare à la pension aux euros de son
    entrée en jouissance : l'arrêté du 5 mai 1980 (article 2) affecte les salaires
    de 1970, 1971 et 1972 de 3,359, 2,992 et 2,661. Né le 15 janvier 1920,
    sédentaire de 1940 au 31 décembre 1972 à 1 000 € l'an, pension différée prise
    à soixante ans en février 1980 : 32 années d'affiliation, salaire moyen
    1 000 × (3,359 + 2,992 + 2,661) / 3 = 3 004 €, pension 32/60 = 1 602,13 €,
    relevée au minimum de l'article 17 bis dans la limite des trois quarts,
    2 253 € ; majorée de 10 % (décret n° 70-126, toute pension), 225,30 €, sous
    le dernier salaire porté, 2 661 €."""
    carriere = _carriere(SEDENTAIRE, 1920, 1940, 1972, {}, 60.0, **TROIS_ENFANTS)
    assert _pension(simulateur, carriere).montant == pytest.approx(2_253.0, abs=0.01)
    resultat, majoration = _majoration(simulateur, carriere)
    assert majoration == pytest.approx(225.30, abs=0.01)


def test_l_agent_parti_en_juin_1968_garde_la_regle_de_1957(simulateur):
    """Décret n° 70-126, article 1er, II : la règle de 1970 ne vaut « qu'aux
    agents qui quittent le service après le 30 septembre 1968 ». Né le 15 janvier
    1915, sédentaire de 1941 au 30 juin 1968, pension prise à soixante ans en
    1975 : 26 années et demie d'affiliation, retraite proportionnelle, que la
    règle de 1957 ne majore pas."""
    lignes = [AnneeCarriere(annee=an, revenu=1_000.0, trimestres_valides=4,
                            affiliation=SEDENTAIRE) for an in range(1941, 1968)]
    lignes.append(AnneeCarriere(annee=1968, revenu=500.0, trimestres_valides=2,
                                affiliation=SEDENTAIRE, fraction_annee=0.5))
    carriere = Carriere(annee_naissance=1915, mois_naissance=1, jour_naissance=15, sexe="H",
                        age_liquidation=60.0, identifiant="juin 1968", lignes=lignes,
                        **TROIS_ENFANTS)
    assert _pension(simulateur, carriere).montant > 0.0
    resultat, majoration = _majoration(simulateur, carriere)
    assert majoration == 0.0


def test_les_services_d_avant_1930_comptent_pour_l_anciennete(simulateur):
    """Loi du 22 juillet 1922, article 12, 4° (1943) : la pension d'ancienneté,
    trente ans de services, est majorée. Né le 15 janvier 1894, sédentaire de 1923
    au 31 décembre 1953, parti à soixante ans en 1954 : trente années
    d'affiliation, même si le modèle ne route au régime que les années depuis
    1930 ; sa pension est majorée de 10 %, ses trois enfants ayant passé seize ans."""
    carriere = _carriere(SEDENTAIRE, 1894, 1923, 1953, {}, 60.0, nombre_enfants=3,
                         naissances_enfants=("1925-03", "1928-03", "1931-03"))
    pension = _pension(simulateur, carriere)
    assert pension.montant > 0.0
    resultat, majoration = _majoration(simulateur, carriere)
    assert majoration == pytest.approx(0.10 * pension.montant, abs=0.01)


# --- Lot 4 : la limite d'âge (fiche ``limite_age_chemins_fer_secondaires``).

def test_le_sedentaire_est_admis_d_office_a_soixante_cinq_ans(simulateur):
    """Décret n° 54-25 du 9 janvier 1954, article 3 (JO du 10 janvier 1954,
    p. 421) : l'admission à la retraite est « obligatoirement d'office » à
    soixante-cinq ans pour l'agent dont la pension s'ouvre à soixante ans. Né le
    15 janvier 1925, agent depuis 1945, il saisit un départ à soixante-sept ans :
    il atteint soixante-cinq ans le 15 janvier 1990, et sa pension du régime part
    du 1er février 1990. Rouge avant le lot 4 : aucune limite n'était opposée au
    régime, et la pension partait du 1er février 1992."""
    carriere = _carriere(SEDENTAIRE, 1925, 1945, 1991, {}, 67.0)
    radiation = limite_age.radiation(simulateur.scenario_actuel, carriere)
    assert (radiation.fiche, radiation.limite, radiation.version, radiation.date) == (
        "limite_age_chemins_fer_secondaires", 65.0, "decret_de_1954", DateMois(1990, 2))
    assert _pension(simulateur, carriere).date_effet == "1990-02-01"


def test_l_actif_est_admis_d_office_a_soixante_ans(simulateur):
    """Même article 3 : soixante ans pour l'agent dont la pension d'ancienneté
    s'ouvre à cinquante-cinq ans (catégorie B, service actif). Né le 15 janvier
    1925, agent actif depuis 1945, il saisit un départ à soixante-deux ans : admis
    d'office le 15 janvier 1985, sa pension part du 1er février 1985."""
    carriere = _carriere(ACTIF, 1925, 1945, 1987, {}, 62.0)
    radiation = limite_age.radiation(simulateur.scenario_actuel, carriere)
    assert (radiation.limite, radiation.date) == (60.0, DateMois(1985, 2))
    assert _pension(simulateur, carriere).date_effet == "1985-02-01"


def test_avant_1954_le_maintien_en_activite_n_a_pas_de_borne(simulateur):
    """Loi du 22 juillet 1922, article 12, 2° (ordonnance du 2 décembre 1944) :
    maintenu en activité au-delà de l'âge de la retraite, l'agent voit son entrée
    en jouissance reculée « aussi longtemps que le titulaire restera en
    activité » ; aucune admission d'office n'est écrite avant le décret de 1954.
    Né le 15 janvier 1885, agent depuis 1930, il part à soixante-sept ans, en
    janvier 1952 : sa pension part du 1er février 1952."""
    carriere = _carriere(SEDENTAIRE, 1885, 1930, 1951, {}, 67.0)
    moteur = simulateur.scenario_actuel
    assert limite_age.radiation(moteur, carriere) is None
    assert [(d.date, d.motif) for d in departs.departs(moteur, carriere)] == [
        (DateMois(1952, 2), departs.MOTIF_DEPART)]


def _mixte(naissance, periodes, age):
    """Agent né le 15 janvier, `periodes` : (statut, première année, dernière)."""
    return Carriere(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=age, identifiant=f"mixte {naissance}",
        lignes=[AnneeCarriere(annee=an, revenu=1_000.0, trimestres_valides=4,
                              affiliation=statut)
                for statut, debut, fin in periodes for an in range(debut, fin + 1)])


def test_la_limite_suit_les_quinze_ans_de_service_actif_et_non_le_dernier_emploi(simulateur):
    """Décret n° 54-25, article 3 : la limite est de soixante ans pour l'agent
    « dont l'âge d'ouverture du droit à pension d'ancienneté est fixé à
    cinquante-cinq ans », celui qui a quinze ans de catégorie B (loi de 1922,
    article 12, 1°), quel que soit son dernier emploi. Né le 15 janvier 1910,
    actif de 1930 à 1949 (vingt ans), sédentaire ensuite : admis d'office à
    soixante ans, pension au 1er février 1970. Né le 15 janvier 1900,
    sédentaire de 1930 à 1951, actif depuis 1952 : huit ans de catégorie B à
    soixante ans, sa pension s'ouvre à soixante ans, et sa limite est de
    soixante-cinq : pension au 1er février 1965."""
    moteur = simulateur.scenario_actuel
    actif_puis_sedentaire = _mixte(1910, ((ACTIF, 1930, 1949), (SEDENTAIRE, 1950, 1977)), 67.0)
    radiation = limite_age.radiation(moteur, actif_puis_sedentaire)
    assert (radiation.limite, radiation.date) == (60.0, DateMois(1970, 2))
    sedentaire_puis_actif = _mixte(1900, ((SEDENTAIRE, 1930, 1951), (ACTIF, 1952, 1966)), 66.0)
    radiation = limite_age.radiation(moteur, sedentaire_puis_actif)
    assert (radiation.limite, radiation.date) == (65.0, DateMois(1965, 2))


# -- la revalorisation propre de la caisse, de 1956 au 1er octobre 1992 ------------

def _servie(simulateur, depart, jusqu_a):
    """Le coefficient qui porte une pension du régime de `depart` à `jusqu_a`."""
    pension = SimpleNamespace(regime="chemins_fer_secondaires", type_calcul="annuites")
    coefficient, _, _ = PensionServie(simulateur).coefficient(
        pension, depart.year, depart, jusqu_a, None)
    return coefficient


#: Les coefficients des arrêtés de révision, de 1981 au 1er juillet 1992 (arrêtés
#: du 22 avril 1981 au 23 mars 1992, fiche revalorisation_chemins_fer_secondaires).
DE_1981_A_1992 = (1.148, 1.153, 1.112, 1.0375, 1.0375, 1.036, 1.022, 1.020, 1.005,
                  1.017, 1.011, 1.026, 1.013, 1.013, 1.012, 1.0215, 1.013, 1.017,
                  1.008, 1.010, 1.018)


def test_la_pension_de_1980_suit_les_arretes_de_la_caisse_jusqu_en_1992(simulateur):
    """Les arrêtés de révision : « les pensions liquidées avec entrée en
    jouissance antérieure au 1er janvier [de l'année] sont revisées à partir de
    cette date en multipliant leur montant par le coefficient » de l'année, 1,148
    en 1981, 1,153 en 1982, 1,112 en 1983 ; depuis 1984, deux fractions par an
    (arrêté du 30 décembre 1983 et suivants). Une pension entrée en jouissance le
    1er février 1980 les reçoit toutes jusqu'au 1er juillet 1992 : 2,0547 fois
    son montant, et non les 2,0103 que la série du régime général lui donnait
    (le 1,064 du 1er juillet 1980 compris)."""
    attendu = 1.0
    for coefficient in DE_1981_A_1992:
        attendu *= coefficient
    assert _servie(simulateur, datetime.date(1980, 2, 1), datetime.date(1992, 9, 30)) \
        == pytest.approx(attendu, rel=1e-12)


def test_la_pension_entree_en_jouissance_le_1er_janvier_ne_recoit_pas_le_rapport_du_jour(
        simulateur):
    """Arrêté du 12 avril 1976, article 3 : seules les pensions « avec
    entrée en jouissance antérieure au 1er janvier 1976 » sont revisées à cette
    date. Celle du 1er décembre 1975 reçoit 1,197 ; celle du 1er janvier 1976,
    rien en 1976."""
    fin = datetime.date(1976, 12, 31)
    assert _servie(simulateur, datetime.date(1975, 12, 1), fin) == pytest.approx(1.197)
    assert _servie(simulateur, datetime.date(1976, 1, 1), fin) == pytest.approx(1.0)


def test_aucune_revalorisation_avant_la_revision_de_1956(simulateur):
    """Arrêté du 11 avril 1957, articles 2 et 4 : le rapport de 1954 sur 1953
    (1,05) est dans les coefficients de la nouvelle liquidation, et la première
    révision est celle du 1er janvier 1956, par le rapport de 1955 sur 1954 (1,10). La pension entrée en jouissance en juin 1954 ne
    reçoit pas le 1,09 du régime général du 1er avril 1955."""
    depart = datetime.date(1954, 6, 1)
    assert _servie(simulateur, depart, datetime.date(1955, 12, 31)) == pytest.approx(1.0)
    assert _servie(simulateur, depart, datetime.date(1956, 12, 31)) == pytest.approx(1.10)


def test_depuis_octobre_1992_la_pension_suit_le_regime_general(simulateur):
    """Code de la sécurité sociale, L. 715-1 et D. 715-1 : la Cnav gère la caisse
    depuis le 1er octobre 1992, et revalorise ses pensions comme celles du régime
    général. De la fin de septembre 1992 à la fin de 1993, la pension de 1980
    reçoit les seuls coefficients du régime général de 1993."""
    with open(LEGISLATION / "revalorisation_pensions.csv", encoding="utf-8") as flux:
        lignes = csv.DictReader(l for l in flux if not l.startswith("#"))
        de_1993 = [float(l["coefficient"]) for l in lignes
                   if l["date_effet"].startswith("1993-")]
    attendu = 1.0
    for coefficient in de_1993:
        attendu *= coefficient
    depart = datetime.date(1980, 2, 1)
    assert _servie(simulateur, depart, datetime.date(1993, 12, 31)) \
        / _servie(simulateur, depart, datetime.date(1992, 9, 30)) \
        == pytest.approx(attendu, rel=1e-12)


def test_l_entree_en_cours_d_annee_ne_recoit_que_les_fractions_qui_la_suivent(simulateur):
    """Arrêtés du 20 février et du 3 octobre 1986 : 1,020 au 1er janvier, 1,005 au
    1er octobre, pour les pensions entrées en jouissance avant chaque date. Entrée
    le 1er avril 1986 : 1,005 seul en 1986 ; le 1er octobre 1986 : rien."""
    fin = datetime.date(1986, 12, 31)
    assert _servie(simulateur, datetime.date(1986, 4, 1), fin) == pytest.approx(1.005)
    assert _servie(simulateur, datetime.date(1986, 10, 1), fin) == pytest.approx(1.0)


def test_la_pension_prise_avant_1954_ne_recoit_rien_en_1955(simulateur):
    """La pension concédée avant 1954 est liquidée de nouveau au 1er janvier 1954
    (décret n° 55-1513), puis revisée au 1er janvier 1956 par 1,10 (arrêté du
    11 avril 1957, article 4) : entrée le 1er décembre 1953, elle vaut 1,10 fois
    son montant fin 1956, et ne reçoit ni le 1,09 d'avril 1955 ni le 1,085
    d'avril 1956 du régime général."""
    assert _servie(simulateur, datetime.date(1953, 12, 1), datetime.date(1956, 12, 31)) \
        == pytest.approx(1.10)


def test_depuis_octobre_1992_la_revalorisation_du_jour_d_effet_n_est_pas_servie(simulateur):
    """L. 715-1 : la Cnav sert les pensions de la caisse « dans les mêmes
    conditions » que celles du régime général, dont la revalorisation ne vaut
    que pour les pensions ayant pris effet avant sa date. Entrée le 1er janvier
    1993 : rien du 1,013 de ce jour."""
    assert _servie(simulateur, datetime.date(1993, 1, 1), datetime.date(1993, 6, 30)) \
        == pytest.approx(1.0)


# LA RÉVERSION (fiche ``reversion_chemins_fer_secondaires``) : la moitié de la
# pension de l'agent à sa veuve (loi du 22 juillet 1922, article 18), sous la
# condition de mariage de 1922 (trois ans avant la cessation des fonctions, ou
# un enfant né des conjoints à cette date), puis, pour une réversion qui prend
# effet depuis le 19 février 1960 (décret n° 60-142), deux ans avant la
# cessation, sauf enfant issu du mariage avant elle ; à défaut, six ans de
# mariage au décès si le mari pouvait obtenir une pension d'ancienneté,
# jouissance différée aux cinquante-cinq ans de la veuve ; ou, avec un enfant
# issu du mariage au décès, trois ans de mariage avant le décès. Le texte ne
# nomme que la veuve. Pension de l'agent posée à 10 000 € par an.

PENSION_DE_L_AGENT = 10_000.0


def _reversion(simulateur, deces, mariage, naissance=1925, debut=1950, fin=1984,
               statut=SEDENTAIRE, sexe="H", conjoint_ne="1928", naissances=(),
               majoration=None, avant_le_depart=False):
    """La ligne de réversion du régime laissée par l'agent né le 15 janvier
    `naissance`, en service de `debut` à `fin`, parti à soixante ans, mort le
    jour `deces`."""
    from facade import reversion
    from retraite_notionnelle.donnees.chargement import Fiabilite
    from facade import avec_lignes
    profil = Carriere.depuis_profil(
        naissance, sexe, "salarie_prive_non_cadre", 21.0, 60.0, simulateur.macro,
        nombre_enfants=len(naissances), naissances_enfants=tuple(naissances),
        conjoint={"naissance": conjoint_ne, "sexe": "H" if sexe == "F" else "F",
                  "mariage": mariage, "ressources": None},
        deces=deces)
    carriere = avec_lignes(profil, _carriere(statut, naissance, debut, fin, {}, 60.0).lignes)
    options = {"majorations": {"chemins_fer_secondaires": majoration}} if majoration else {}
    resultat = reversion(simulateur.scenario_actuel,
                         [("chemins_fer_secondaires", PENSION_DE_L_AGENT, Fiabilite.HAUTE)],
                         carriere, int(deces[:4]), avant_le_depart=avant_le_depart, **options)
    ligne, = resultat.regimes
    return ligne


def test_la_veuve_recoit_la_moitie_de_la_pension(simulateur):
    """Article 18, rédaction du décret n° 60-142 : « La pension de retraite est
    réversible pour moitié au profit de la veuve ». Mariée en 1950, l'agent
    parti en février 1985 et mort le 10 juin 1995 : 5 000 € dès le 1er juillet
    1995."""
    ligne = _reversion(simulateur, "1995-06-10", "1950-06")
    assert (ligne.taux, ligne.montant, ligne.motif, ligne.version, ligne.date_effet) == (
        0.50, 5_000.0, "servie", "decret_de_1961", "1995-07-01")


def test_le_texte_ne_nomme_que_la_veuve(simulateur):
    """Aucune rédaction de l'article 18 ne donne de pension au veuf d'une
    agente."""
    ligne = _reversion(simulateur, "1995-06-10", "1950-06", sexe="F")
    assert (ligne.montant, ligne.motif) == (0.0, "veuve_seule")


@pytest.mark.parametrize(("mariage", "deces", "naissances", "montant", "effet"), [
    # Marié deux ans au moins avant la cessation (le dernier jour de service,
    # 31 décembre 1984) : servie.
    ("1982-12", "1987-06-10", (), 5_000.0, "1987-07-01"),
    # Un an avant la cessation, mort trois ans après, sans enfant : rien.
    ("1984-01", "1988-06-10", (), 0.0, "1988-07-01"),
    # Un enfant issu du mariage avant la cessation : servie, sans durée.
    ("1984-01", "1988-06-10", ("1984-10",), 5_000.0, "1988-07-01"),
    # Un enfant né après la cessation, trois ans de mariage au décès : servie.
    ("1984-01", "1988-06-10", ("1986-10",), 5_000.0, "1988-07-01"),
    # Un enfant né après la cessation, deux ans de mariage au décès : rien.
    ("1985-09", "1988-06-10", ("1986-10",), 0.0, "1988-07-01"),
    # Six ans de mariage au décès, sans enfant, après trente-cinq ans de
    # services : servie aux cinquante-cinq ans de la veuve, née en 1950.
    ("1986-01", "1995-06-10", (), 5_000.0, "2005-02-01"),
])
def test_les_conditions_de_mariage_du_decret_de_1960(simulateur, mariage, deces, naissances,
                                                      montant, effet):
    ligne = _reversion(simulateur, deces, mariage, naissances=naissances, conjoint_ne="1950")
    assert (ligne.montant, ligne.date_effet) == (montant, effet)


def test_les_six_ans_de_mariage_veulent_une_pension_d_anciennete(simulateur):
    """« Si le mari a obtenu ou pouvait obtenir au moment de son décès une
    pension d'ancienneté » : vingt années de services du sédentaire (1965 à
    1984), sous les trente de l'ancienneté, ne la lui ouvrent pas."""
    ligne = _reversion(simulateur, "1995-06-10", "1986-01", debut=1965, conjoint_ne="1950")
    assert (ligne.montant, ligne.motif) == (0.0, "mariage")


@pytest.mark.parametrize(("deces", "montant", "version"), [
    # Mort en 1958 : la règle de 1928, trois ans de mariage avant la
    # cessation (31 décembre 1954) ; marié en décembre 1952, rien.
    ("1958-06-10", 0.0, "regime_de_1943"),
    # Mort en 1961 : les deux ans du décret n° 60-142 suffisent.
    ("1961-06-10", 5_000.0, "decret_de_1960"),
])
def test_avant_1960_le_mariage_veut_trois_ans(simulateur, deces, montant, version):
    ligne = _reversion(simulateur, deces, "1952-12", naissance=1895, debut=1930, fin=1954,
                       conjoint_ne="1900")
    assert (ligne.montant, ligne.version) == (montant, version)


@pytest.mark.parametrize(("naissance", "debut", "fin", "deces", "majoration"), [
    # Parti en février 1985, après le 30 septembre 1968 : la moitié de la
    # majoration de 1 000 € suit la réversion (décret n° 70-126, article 1er,
    # I, e, et II).
    (1925, 1950, 1984, "1995-06-10", 500.0),
    # Parti en février 1965, avant : la majoration ne suit pas.
    (1905, 1930, 1964, "1975-06-10", 0.0),
])
def test_la_majoration_pour_enfants_suit_la_reversion_depuis_1970(simulateur, naissance, debut,
                                                                   fin, deces, majoration):
    ligne = _reversion(simulateur, deces, "1930-06", naissance=naissance, debut=debut, fin=fin,
                       conjoint_ne="1908", majoration=1_000.0)
    assert (ligne.majoration, ligne.montant) == (majoration, 5_000.0 + majoration)


def test_la_cessation_est_le_dernier_jour_de_service_au_reseau(simulateur):
    """Décret n° 70-126, article 1er, II : « agents qui quittent le service
    après le 30 septembre 1968 ». L'agent en service de 1946 à 1960, qui ne
    liquide qu'en février 1985, a quitté le service le 31 décembre 1960 : sa
    majoration ne suit pas la réversion. Marié en 1970, il ne l'était pas deux
    ans avant sa cessation, et ses quinze années de services ne lui ouvraient
    pas de pension d'ancienneté : rien à la veuve."""
    ligne = _reversion(simulateur, "1995-06-10", "1950-06", debut=1946, fin=1960,
                       majoration=1_000.0)
    assert (ligne.montant, ligne.majoration) == (5_000.0, 0.0)
    ligne = _reversion(simulateur, "1995-06-10", "1970-06", debut=1946, fin=1960)
    assert (ligne.montant, ligne.motif) == (0.0, "mariage")


@pytest.mark.parametrize(("mariage", "montant"), [("1952-01-01", 0.0), ("1951-12-31", 5_000.0)])
def test_trois_ans_de_mariage_avant_le_dernier_jour_de_service(simulateur, mariage, montant):
    """Article 18 de 1928 : « le mariage est de trois ans au moins antérieur à
    l'époque à laquelle le mari aura cessé ses fonctions ». Dernier jour de
    service le 31 décembre 1954 : le mariage du 1er janvier 1952 n'a pas trois
    ans, celui de la veille les a."""
    ligne = _reversion(simulateur, "1958-06-10", mariage, naissance=1895, debut=1930, fin=1954,
                       conjoint_ne="1900")
    assert ligne.montant == montant


@pytest.mark.parametrize(("deces", "montant", "version"), [
    # Mort le 5 février 1960 : « antérieurement au 14 février 1960 », l'ancienne
    # règle (décret n° 61-1141), les trois ans ; marié en décembre 1952, rien.
    ("1960-02-05", 0.0, "regime_de_1943"),
    ("1960-02-20", 5_000.0, "decret_de_1960"),
])
def test_le_deces_d_avant_le_14_fevrier_1960_garde_l_ancienne_regle(simulateur, deces, montant,
                                                                    version):
    ligne = _reversion(simulateur, deces, "1952-12", naissance=1895, debut=1930, fin=1954,
                       conjoint_ne="1900")
    assert (ligne.montant, ligne.version) == (montant, version)


def test_l_enfant_ne_au_deces_ouvre_la_jouissance_immediate(simulateur):
    """Six ans de mariage et un enfant né après la cessation : la jouissance
    est immédiate (« la jouissance de pension est immédiate »), non différée
    aux cinquante-cinq ans de la veuve, née en 1950."""
    ligne = _reversion(simulateur, "1995-06-10", "1986-01", naissances=("1987-05",),
                       conjoint_ne="1950")
    assert (ligne.montant, ligne.date_effet) == (5_000.0, "1995-07-01")


def test_l_agent_mort_en_service(simulateur):
    """Mort en service le 10 juin 1983, marié en 1982 sans enfant : rien ;
    marié en 1979, deux ans avant le décès qui fait la cessation : servie."""
    for mariage, montant in (("1982-06", 0.0), ("1979-06", 5_000.0)):
        ligne = _reversion(simulateur, "1983-06-10", mariage, avant_le_depart=True)
        assert ligne.montant == montant


# LES ORPHELINS (même fiche) : depuis le 1er janvier 1943 (ordonnance du
# 2 décembre 1944, article 10), chaque orphelin a, jusqu'à vingt et un ans,
# 10 % de la pension du père, la mère et les orphelins ne recevant pas plus que
# cette pension ; sans mère habile, ses droits passent aux orphelins, et les
# 10 % sont maintenus à partir du deuxième. Avant 1943 (loi du 22 juillet 1922,
# article 18), la demi-pension aux orphelins de moins de dix-huit ans, à défaut
# seulement de veuve habile. La ligne porte, hors du montant de la veuve, ce
# que les orphelins reçoivent ensemble depuis chaque jour où il change.


def test_chaque_orphelin_recoit_dix_pour_cent_jusqu_a_vingt_et_un_ans(simulateur):
    """Mort le 10 juin 1995, deux enfants nés le 1er mars 1976 et le 1er
    septembre 1980 : 2 000 € aux deux dès le 1er juillet 1995, 1 000 € depuis
    les vingt et un ans du premier, rien depuis ceux du second. La veuve garde
    sa moitié."""
    ligne = _reversion(simulateur, "1995-06-10", "1950-06", naissances=("1976-03", "1980-09"))
    assert ligne.montant == 5_000.0
    assert ligne.orphelins == (("1995-07-01", 2_000.0), ("1997-03-01", 1_000.0),
                               ("2001-09-01", 0.0))


def test_la_mere_et_les_orphelins_ne_recoivent_pas_plus_que_le_pere(simulateur):
    """Six orphelins : 6 000 € dépasseraient, avec les 5 000 € de la veuve, la
    pension du père ; ils sont réduits à 5 000 €, qu'ils gardent quand le
    premier atteint vingt et un ans, le 1er mars 1997, puis 4 000 € depuis les
    vingt et un ans du deuxième."""
    naissances = ("1976-03", "1977-03", "1978-03", "1979-03", "1980-03", "1981-03")
    ligne = _reversion(simulateur, "1995-06-10", "1950-06", naissances=naissances)
    assert ligne.orphelins[:2] == (("1995-07-01", 5_000.0), ("1998-03-01", 4_000.0))


def test_sans_mere_habile_ses_droits_passent_aux_orphelins(simulateur):
    """Mariée en septembre 1985, la veuve n'a pas trois ans de mariage au
    décès du 10 juin 1988 : rien pour elle. Ses droits, la moitié, passent aux
    orphelins, et les 10 % sont maintenus au second : 6 000 €, puis 5 000 €
    au seul plus jeune, puis rien."""
    ligne = _reversion(simulateur, "1988-06-10", "1985-09", naissances=("1986-10", "1987-11"),
                       conjoint_ne="1950")
    assert (ligne.montant, ligne.motif) == (0.0, "mariage")
    assert ligne.orphelins == (("1988-07-01", 6_000.0), ("2007-10-01", 5_000.0),
                               ("2008-11-01", 0.0))


@pytest.mark.parametrize(("mariage", "orphelins"), [
    # Marié moins de trois ans avant la cessation (31 décembre 1939), sans enfant né
    # avant elle : la veuve n'est pas habile ; l'orphelin né en mars 1940 a
    # la demi-pension jusqu'à dix-huit ans.
    ("1938-01", (("1941-07-01", 5_000.0), ("1958-03-01", 0.0))),
    # Marié six ans avant : la veuve a la moitié, l'orphelin rien.
    ("1933-01", ()),
])
def test_avant_1943_la_demi_pension_ne_va_aux_orphelins_qu_a_defaut_de_veuve(
        simulateur, mariage, orphelins):
    ligne = _reversion(simulateur, "1941-06-10", mariage, naissance=1880, debut=1930, fin=1939,
                       conjoint_ne="1890", naissances=("1940-03",))
    assert (ligne.version, ligne.orphelins) == ("loi_de_1928", orphelins)


def test_le_texte_ne_sert_que_les_orphelins_du_pere(simulateur):
    """« la pension attribuée ou qui aurait été attribuée au père » : les
    enfants de l'agente n'ont rien, comme son veuf."""
    ligne = _reversion(simulateur, "1995-06-10", "1950-06", sexe="F", naissances=("1980-09",))
    assert ligne.orphelins == ()


def test_trois_orphelins_recoivent_trente_pour_cent_juste(simulateur):
    """Trois orphelins à côté de la veuve : 3 × 10 % de 10 000 €, 3 000 €
    exactement (relecture : le produit des flottants donnait 3 000,0000000000005)."""
    ligne = _reversion(simulateur, "1995-06-10", "1950-06",
                       naissances=("1976-03", "1978-03", "1980-09"))
    assert ligne.orphelins[0] == ("1995-07-01", 3_000.0)


# -- les coefficients des salaires de 1984 à 1992 ------------------------------
def test_les_salaires_de_1990_sont_majores_des_coefficients_des_arretes(simulateur):
    """Arrêté du 26 décembre 1989, article 2 : pour l'entrée en jouissance du
    premier semestre 1990, les coefficients de l'arrêté du 29 décembre 1988
    revalorisés de 2,15 %, ceux de 1989 comptés pour 1 ; celui de 1988 est 1,012
    × 1,0215 = 1,033758, celui de 1987, 1 × 1,013 × 1,013 × 1,012 × 1,0215 =
    1,060810. Agent du 1er janvier 1950 au 31 décembre 1989, né le 15 janvier
    1930 : 39 années d'affiliation, pension dès le 1er février 1990 de 39/60 ×
    (15 000 × 1,060810 + 16 000 × 1,033758 + 17 000) / 3 = 10 714,66 €. Le
    modèle prenait les coefficients du régime général : 10 712,87 €."""
    carriere = _carriere(SEDENTAIRE, 1930, 1950, 1989,
                         {1987: 15_000.0, 1988: 16_000.0, 1989: 17_000.0}, 60.0)
    attendu = 39 / 60 * (15_000.0 * 1.013 * 1.013 * 1.012 * 1.0215
                         + 16_000.0 * 1.012 * 1.0215 + 17_000.0) / 3
    assert _pension(simulateur, carriere).montant == pytest.approx(attendu, abs=0.01)


def test_de_juillet_a_septembre_1986_les_coefficients_de_janvier_restent(simulateur):
    """Arrêté du 16 juin 1986 : la seconde revalorisation de 1986 n'a pas lieu au
    1er juillet ; celui du 3 octobre 1986 la fixe à 0,5 % au 1er octobre. Entrée en
    jouissance le 1er août 1986 : les coefficients de l'arrêté du 5 avril 1985
    revalorisés de 2 %, ceux de 1985 comptés pour 1 ; 1984 : 1,022 × 1,02, 1983 :
    1,0375 × 1,036 × 1,022 × 1,02. Agent né le 15 juillet 1926, du 1er janvier 1946
    au 31 décembre 1985, payé 10 000, 11 000 et 12 000 € de 1983 à 1985 : 39/60 ×
    (10 000 × 1,120467 + 11 000 × 1,04244 + 12 000) / 3 = 7 512,16 €, et non les
    7 466,55 € des coefficients du régime général."""
    lignes = [AnneeCarriere(annee=an, revenu={1983: 10_000.0, 1984: 11_000.0,
                                              1985: 12_000.0}.get(an, 1_000.0),
                            trimestres_valides=4, affiliation=SEDENTAIRE)
              for an in range(1946, 1986)]
    carriere = Carriere(annee_naissance=1926, mois_naissance=7, jour_naissance=15,
                        sexe="H", age_liquidation=60.0, identifiant="août 1986",
                        lignes=lignes)
    salaire = (10_000.0 * 1.0375 * 1.036 * 1.022 * 1.02 + 11_000.0 * 1.022 * 1.02
               + 12_000.0) / 3
    assert _pension(simulateur, carriere).montant == pytest.approx(39 / 60 * salaire,
                                                                   abs=0.01)


def test_la_part_des_employeurs_est_celle_des_textes_de_financement():
    """L'exploitant, les collectivités concédantes et l'État (fiche
    cotisation_chemins_fer_secondaires) : 7 % et au moins 1 % de 1933 à 1942,
    10 % et 1 % de 1943 à 1954 (loi du 18 novembre 1942, article 6 ; ordonnance du
    29 novembre 1944, article 8) ; au 1er janvier 1955, le décret n° 54-953, 13 %,
    8 % et 8 % ; 11 %, 2 % et 8 % depuis la loi n° 55-359 (article 49) ; 0,20 point
    de plus pour l'exploitant depuis le 1er août 1970 (décret n° 70-685) ; 12,60 %
    depuis 1974 (décret n° 74-171), 13 % depuis 1977 (décret n° 77-171) ; 14,60 %
    depuis le 1er février 1991 (décret n° 91-227), jusqu'en 1992. La série faisait défaut : la
    part était estimée par l'effort d'un salarié du privé."""
    from retraite_notionnelle.donnees.regimes import ContributionsEmployeurPubliques
    from retraite_notionnelle.donnees.chargement import Fiabilite

    employeurs = ContributionsEmployeurPubliques(RACINE / "data")
    reperes = ((1935, 0.08, Fiabilite.HAUTE), (1950, 0.11, Fiabilite.HAUTE),
               (1955, 0.29, Fiabilite.CERTIFIEE), (1960, 0.21, Fiabilite.CERTIFIEE),
               (1971, 0.212, Fiabilite.CERTIFIEE), (1975, 0.226, Fiabilite.CERTIFIEE),
               (1980, 0.23, Fiabilite.CERTIFIEE), (1991, 0.23, Fiabilite.CERTIFIEE),
               (1992, 0.246, Fiabilite.CERTIFIEE))
    for annee, taux, fiabilite in reperes:
        contribution = employeurs.taux("chemins_fer_secondaires", annee)
        assert contribution is not None, annee
        assert contribution.taux == pytest.approx(taux), annee
        assert contribution.nature == "appelee", annee
        assert contribution.fiabilite is fiabilite, annee
    # Depuis le 1er octobre 1992, l'État paie l'équilibre de la caisse (D. 715-4) :
    # aucun taux lu, le dernier est prolongé et le dit.
    assert employeurs.couverture("chemins_fer_secondaires") == (1923, 1992)
    assert employeurs.taux("chemins_fer_secondaires", 2000).projetee
