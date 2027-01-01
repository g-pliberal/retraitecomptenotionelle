"""Brouillon des tests à voir rouges avant d'appliquer la fiche proposée de
l'UNIRS (dépôt « unirs-non-cadres-avant-1962 », 24 novembre 2026).

Les valeurs attendues viennent des textes, non du moteur :
- le régime commence le 1er janvier 1958 (étude CEE de 1967, p. 51 : « avant
  l'existence du régime (avant le 1-1-1958) ») et l'accord du 8 décembre 1961
  ne joue qu'« avec effet du 1er janvier 1962 » (art. 1er) ;
- l'assiette va jusqu'à trois plafonds (règlement de l'UNIRS, art. 10, cité
  par la CEE, p. 49) ;
- les retraites sont « calculées sur le taux uniforme de 4 % » depuis le
  1er janvier 1966 (accord du 18 novembre 1965, CEE, p. 49) : les points d'une
  année valent 4 % de l'assiette divisés par le salaire de référence de
  l'année (valeurs_point.csv, série `unirs`) ;
- la cotisation est d'au moins 2,5 %, à 60 % pour l'employeur (CEE, p. 49) ;
- les services antérieurs au 1er janvier 1958 sont validés sans cotisation
  (CEE, p. 51 ; règlement de l'UNIRS d'avril 1982, extrait GERESO B60.1).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from retraite_notionnelle.config import PartCotisation, RACINE_PROJET

import facade
from facade import ConstructeurCompte, Simulateur
from facade import releve as _releve

STATUT = "salarie_prive_non_cadre"


def _salaires_de_reference() -> dict[int, float]:
    chemin = Path(RACINE_PROJET) / "data/reference/regimes/valeurs_point.csv"
    lignes = (l for l in chemin.read_text().splitlines() if l and not l.startswith("#"))
    return {int(l[1]): float(l[3]) for l in csv.reader(lignes)
            if l[0] == "unirs" and l[2] == "salaire_reference"}


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(simulateur, naissance, niveau=1.0):
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=STATUT, mois_naissance=1,
        age_debut=21, age_liquidation=65, niveau_salaire=niveau, profil_carriere="plat")


def _points(simulateur, carriere):
    droits = _releve.construire(simulateur.scenario_actuel, carriere).droits
    return {(code, annee): valeur for code, annee, valeur, _ in droits.points}


def _compte(simulateur):
    return ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=PartCotisation.TOTALE))


def test_le_regime_cotise_de_1958_a_1961(simulateur):
    compte, carriere = _compte(simulateur), _carriere(simulateur, 1930)
    assert "unirs" not in compte.cotisation_annuelle(carriere, 1957).regimes
    for annee in (1958, 1961):
        assert "unirs" in compte.cotisation_annuelle(carriere, annee).regimes
        assert "arrco" not in compte.cotisation_annuelle(carriere, annee).regimes
    assert "arrco" in compte.cotisation_annuelle(carriere, 1962).regimes


def test_la_cotisation_est_de_2_5_pour_cent_jusqu_a_trois_plafonds(simulateur):
    carriere = _carriere(simulateur, 1930, niveau=2.5)
    revenu = {l.annee: l.revenu for l in carriere.lignes}[1959]
    plafond = simulateur.macro.plafond_securite_sociale(1959)
    assert plafond < revenu < 3 * plafond   # 2,5 salaires moyens : entre un et trois plafonds
    par_regime = dict(_compte(simulateur).cotisation_annuelle(carriere, 1959).par_regime)
    assert par_regime["unirs"] == pytest.approx(0.025 * revenu, rel=1e-6)


def test_les_points_valent_quatre_pour_cent_de_l_assiette(simulateur):
    reference, carriere = _salaires_de_reference(), _carriere(simulateur, 1930)
    revenu = {l.annee: l.revenu for l in carriere.lignes}
    points = _points(simulateur, carriere)
    for annee in (1958, 1961):
        assert points[("unirs", annee)] == pytest.approx(
            0.04 * revenu[annee] / reference[annee], rel=1e-6)


def test_les_services_d_avant_1958_sont_valides_sans_cotisation(simulateur):
    reference, carriere = _salaires_de_reference(), _carriere(simulateur, 1920)
    revenu = {l.annee: l.revenu for l in carriere.lignes}
    points = _points(simulateur, carriere)
    for annee in (1949, 1957):
        assert points[("unirs", annee)] == pytest.approx(
            0.04 * revenu[annee] / reference[annee], rel=1e-6)
        assert "unirs" not in _compte(simulateur).cotisation_annuelle(carriere, annee).regimes


def test_le_caledonien_lit_l_unirs_jusqu_en_1961(simulateur):
    """Ses services passés suivent le non-cadre de métropole : l'UNIRS jusqu'en
    1961, l'Arrco dès 1962 (accord du 8 décembre 1961, art. 1er), servis à une
    pension prise depuis 1995."""
    affiliations = simulateur.affiliations
    assert affiliations.services_passes("salarie_nouvelle_caledonie", 1961) == (
        frozenset({"unirs"}), 1995)
    assert affiliations.services_passes("salarie_nouvelle_caledonie", 1962) == (
        frozenset({"arrco", "arrco_tranche_2"}), 1995)


def test_l_affiliation_ne_commence_qu_au_vingt_et_unieme_anniversaire(simulateur):
    """« L'adhésion prenait effet au premier jour du contrat de travail et au
    plus tôt à partir du 21e anniversaire de l'intéressé » (CEE 1967, p. 50,
    règle que l'assemblée générale du 15 décembre 1965 garde). Né en juillet
    1939 et salarié dès 16 ans : aucune cotisation de 1958 à 1959, les six mois
    de juillet à décembre 1960, l'année 1961 entière. Parti en 2004, il a pour
    les mois d'avant les trois quarts des points, que le régime unique valide
    (lettre circulaire Arrco n° 98-15 du 11 mai 1998)."""
    reference = _salaires_de_reference()
    carriere = simulateur.carriere_simple(
        annee_naissance=1939, sexe="H", affiliation=STATUT, mois_naissance=7,
        age_debut=16, age_liquidation=65, niveau_salaire=1.0, profil_carriere="plat")
    revenu = {l.annee: l.revenu for l in carriere.lignes}
    points = _points(simulateur, carriere)
    compte = _compte(simulateur)
    for annee in (1958, 1959):
        assert points[("unirs", annee)] == pytest.approx(
            0.75 * 0.04 * revenu[annee] / reference[annee], rel=1e-6)
        assert dict(compte.cotisation_annuelle(carriere, annee).par_regime).get(
            "unirs", 0.0) == 0.0
    assert points[("unirs", 1960)] == pytest.approx(
        (6 * 0.75 + 6) / 12 * 0.04 * revenu[1960] / reference[1960], rel=1e-6)
    assert dict(compte.cotisation_annuelle(carriere, 1960).par_regime)["unirs"] == (
        pytest.approx(6 / 12 * 0.025 * revenu[1960], rel=1e-6))
    assert points[("unirs", 1961)] == pytest.approx(
        0.04 * revenu[1961] / reference[1961], rel=1e-6)


def test_l_annee_des_21_ans_n_est_pas_proratisee_deux_fois(simulateur):
    """Embauché le mois de ses 21 ans, en juillet 1960 : ses six mois de 1960
    sont tous affiliés, et donnent 4 % de leur salaire en points."""
    reference = _salaires_de_reference()
    carriere = simulateur.carriere_simple(
        annee_naissance=1939, sexe="H", affiliation=STATUT, mois_naissance=7,
        age_debut=21, age_liquidation=65, niveau_salaire=1.0, profil_carriere="plat")
    revenu = {l.annee: l.revenu for l in carriere.lignes}
    points = _points(simulateur, carriere)
    assert points[("unirs", 1960)] == pytest.approx(
        0.04 * revenu[1960] / reference[1960], rel=1e-6)


def test_les_services_passes_caledoniens_d_avant_21_ans_valent_75_pour_cent(simulateur):
    """La période de 1958 à 1961 ne sert au Calédonien que de barème à des
    services passés, que l'Arrco valide depuis 1995 : sans la borne d'affiliation
    de l'UNIRS, mais aux trois quarts avant 21 ans (guide réglementaire
    Agirc-Arrco, VII.1.2.2.3, 1)."""
    reference = _salaires_de_reference()
    carriere = simulateur.carriere_simple(
        annee_naissance=1939, sexe="H", affiliation="salarie_nouvelle_caledonie",
        mois_naissance=7, age_debut=16, age_liquidation=65, niveau_salaire=1.0,
        profil_carriere="plat")
    revenu = {l.annee: l.revenu for l in carriere.lignes}
    points = _points(simulateur, carriere)
    for annee, part in ((1958, 0.75), (1960, (6 * 0.75 + 6) / 12), (1961, 1.0)):
        assert points[("unirs", annee)] == pytest.approx(
            part * 0.04 * revenu[annee] / reference[annee], rel=1e-6), annee


def test_les_services_passes_d_avant_21_ans_valent_75_pour_cent(simulateur):
    """« Les années de services validables antérieures au 21e anniversaire du
    participant sont reconstituées mais le nombre de points correspondant est
    affecté du coefficient de 0,75 » (règlement de l'UNIRS, avril 1982) ;
    « L'abattement de 25 % est maintenu » au régime unique de 1999. Né en
    juillet 1929, salarié dès 16 ans, parti à 65 ans en 1994 : 1949 à 75 %,
    1950 à 75 % ses six premiers mois et entier les six autres, 1951 entier."""
    reference = _salaires_de_reference()
    carriere = simulateur.carriere_simple(
        annee_naissance=1929, sexe="H", affiliation=STATUT, mois_naissance=7,
        age_debut=16, age_liquidation=65, niveau_salaire=1.0, profil_carriere="plat")
    revenu = {l.annee: l.revenu for l in carriere.lignes}
    points = _points(simulateur, carriere)
    plein = {a: 0.04 * revenu[a] / reference[a] for a in (1949, 1950, 1951)}
    assert points[("unirs", 1949)] == pytest.approx(0.75 * plein[1949], rel=1e-6)
    assert points[("unirs", 1950)] == pytest.approx(
        (6 / 12 * 0.75 + 6 / 12) * plein[1950], rel=1e-6)
    assert points[("unirs", 1951)] == pytest.approx(plein[1951], rel=1e-6)


def test_la_regle_d_avant_21_ans_se_lit_a_la_date_d_effet():
    """Le règlement de 1958, supposé ne valider les services passés que depuis
    le 21e anniversaire (CEE 1967, p. 50) ; celui d'avril 1982 et le régime
    unique de 1999 les reconstituent avant, à 75 %, celui-ci depuis 16 ans."""
    from retraite_notionnelle.donnees.tables_du_droit import FichesDatees
    from retraite_notionnelle.config import RACINE_DONNEES

    fiches = FichesDatees(RACINE_DONNEES)
    for date, regle in (
            ("1970-01-01", {"coefficient_avant_l_age": 0.0}),
            ("1982-03-01", {"coefficient_avant_l_age": 0.0}),
            ("1982-04-01", {"coefficient_avant_l_age": 0.75}),
            ("2000-01-01", {"coefficient_avant_l_age": 0.75, "age_minimal": 16})):
        version = fiches.version_aux_dates("services_passes_unirs", {
            "liquidation.date_effet": date, "revenu.annee": "1950-01-01"})
        assert version["parametres"] == {"age": 21, **regle}, date


def test_une_pension_d_avant_avril_1982_ne_valide_rien_avant_21_ans(simulateur):
    """Le moteur lit la version à la date d'effet : né en juillet 1929,
    salarié dès 16 ans, parti en 1981 à 52 ans, sous le règlement de 1958 :
    1949 ne vaut rien, 1950 ses six derniers mois, 1951 entier."""
    reference = _salaires_de_reference()
    carriere = simulateur.carriere_simple(
        annee_naissance=1929, sexe="H", affiliation=STATUT, mois_naissance=7,
        age_debut=16, age_liquidation=52, niveau_salaire=1.0, profil_carriere="plat")
    revenu = {l.annee: l.revenu for l in carriere.lignes}
    points = _points(simulateur, carriere)
    plein = {a: 0.04 * revenu[a] / reference[a] for a in (1950, 1951)}
    assert points.get(("unirs", 1949), 0.0) == 0.0
    assert points[("unirs", 1950)] == pytest.approx(6 / 12 * plein[1950], rel=1e-6)
    assert points[("unirs", 1951)] == pytest.approx(plein[1951], rel=1e-6)
