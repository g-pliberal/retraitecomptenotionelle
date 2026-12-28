"""Qui la complémentaire des libéraux minore, et de combien : section par section, au texte.

LES MÉDECINS (CARMF), À LA COMPLÉMENTAIRE COMME À L'ASV. Jusqu'au 31 décembre 2016, la
retraite est entière « à partir de 65 ans quelle que soit la durée d'assurance », ou « à
partir de l'âge minimum du régime de base dans les cas d'inaptitude, ancien combattant ou
grand invalide de guerre » ; sinon, « une minoration définitive de 5 % par année
d'anticipation avant 65 ans », 0,75 à 60 ans, 0,80 à 61 ans, 0,85 à 62 ans, 0,90 à 63 ans,
0,95 à 64 ans (CARMF, assemblée générale de 2015, « Régimes complémentaire et ASV - Âge de
départ à la retraite », et mars 2008 pour la complémentaire). L'ancien déporté ou interné
relève de l'article 17 des statuts, « à partir de 60 ans » puis de l'âge légal, et le
médecin invalide de la caisse de l'article 31 (arrêté du 28 septembre 2011,
JORFARTI000024612007).

Depuis le 1er janvier 2017, plus de minoration, et une majoration de 1,25 % par trimestre
après soixante-deux ans : les mêmes reçoivent « un coefficient de majoration de 13 % »
(complémentaire, articles 15 et 31, JORFARTI000033702968 ; ASV, article 12,
JORFARTI000033538061), le médecin invalide à la complémentaire seule. « En cas
d'obtention de la retraite pour inaptitude, qui pourra être sollicitée dès 62 ans, la
pension de vieillesse des régimes complémentaire et ASV sera majorée de +13 % » (guide de
la caisse, juin 2026, p. 11).
"""

from __future__ import annotations

import re

import pytest

from test_avocats_avant_2004 import parti, pension

MEDECIN = ("carmf_complementaire", "asv_conventionnes")


def coefficient(actuel: dict, regime: str) -> float:
    """Ce que la caisse retire ou ajoute aux points de la pension, que son montant suit."""
    detail = pension(actuel, regime)["detail"]
    dit = re.search(r"coefficient (?:d'anticipation|de majoration) ([0-9.]+)", detail)
    return float(dit[1]) if dit else 1.0


def medecin(naissance: str, liquidation: str, debut: str = "30", **plus) -> dict:
    return parti(naissance, liquidation, debut, statut="medecin_liberal", **plus)


# -- les médecins, avant 2017 ------------------------------------------------------


@pytest.mark.parametrize("naissance, liquidation, debut, attendu", [
    # Le 1er avril 1990, avec les cent cinquante trimestres d'alors.
    ("1928-03-15", "62", "23", 0.85),
    # Le 1er avril 2008, trente-cinq ans d'exercice.
    ("1948-03-15", "60", "25", 0.75),
    # Le 1er avril 2013, sa durée complète.
    ("1949-03-10", "64", "22", 0.95),
    # Le 1er septembre 2013, vingt-huit ans et demi avant son départ.
    ("1951-08-10", "62", "30", 0.85),
    # À soixante-cinq ans en 2013, vingt-cinq ans d'exercice.
    ("1948-03-15", "65", "40", 1.0),
])
def test_avant_2017_le_medecin_perd_cinq_pour_cent_par_annee_avant_65_ans(
        naissance, liquidation, debut, attendu):
    """La durée d'assurance n'y peut rien, à l'ASV comme à la complémentaire."""
    parti_tot = medecin(naissance, liquidation, debut)
    for regime in MEDECIN:
        assert coefficient(parti_tot, regime) == pytest.approx(attendu), regime


def test_l_asv_du_medecin_parti_a_64_ans_en_2013_se_pose_a_la_main():
    """Conventionné depuis le 1er juillet 1972, avant de s'installer à vingt-quatre ans en
    mars 1973 : la valeur de service de 2013, 13 € (décret n° 2011-1644, article 4), sur
    ses points, moins 5 %."""
    parti_tot = medecin("1949-03-10", "64", "24")
    detail = pension(parti_tot, "asv_conventionnes")["detail"]
    points = float(re.match(r"([0-9,.]+) points", detail)[1].replace(",", ""))
    assert "valeur de service 13 €" in detail
    assert pension(parti_tot, "asv_conventionnes")["montant"] == pytest.approx(
        points * 13 * 0.95, abs=0.1)


@pytest.mark.parametrize("naissance, liquidation, titre", [
    ("1948-03-15", "60", {"inaptitude": "oui"}),
    ("1954-03-15", "62", {"inaptitude": "oui"}),
    ("1935-03-15", "60", {"guerre": "54"}),
    # Vingt-sept mois en Algérie : soixante-trois ans.
    ("1940-03-15", "63", {"guerre": "27"}),
    ("1943-03-15", "60", {"deporte": "oui"}),
])
def test_avant_2017_l_inapte_l_ancien_combattant_et_l_interne_sont_servis_entiers(
        naissance, liquidation, titre):
    valide = medecin(naissance, liquidation)
    dispense = medecin(naissance, liquidation, **titre)
    for regime in MEDECIN:
        assert coefficient(valide, regime) < 1.0, regime
        assert coefficient(dispense, regime) == 1.0, regime


def test_avant_2017_l_ancien_combattant_de_huit_mois_attend_soixante_quatre_ans():
    """« Soixante-quatre ans, si cette durée est d'au moins six mois » : à soixante-trois
    ans, la minoration de chacun."""
    assert coefficient(medecin("1940-03-15", "63", guerre="8"), "carmf_complementaire") == 0.90
    assert coefficient(medecin("1940-03-15", "64", guerre="8"), "carmf_complementaire") == 1.0


@pytest.mark.parametrize("naissance, liquidation, attendu", [
    ("1950-03-15", "62", 1.0),
    ("1956-03-15", "62", 1.13),
])
def test_le_medecin_que_la_caisse_pensionne_pour_invalidite_est_admis_a_la_retraite(
        naissance, liquidation, attendu):
    """« Le médecin bénéficiant de l'allocation d'invalidité prévue par les statuts du
    régime invalidité-décès est admis au bénéfice de la retraite » à l'âge légal (article
    31 de la complémentaire, JORFARTI000024612007), son nombre de points « affecté d'un
    coefficient de majoration de 13 % » depuis 2017 (JORFARTI000033702968)."""
    annee = int(naissance[:4]) + int(liquidation)
    invalide = medecin(naissance, liquidation, interruptions=f"{annee - 6}:{annee}:invalidite")
    assert coefficient(invalide, "carmf_complementaire") == attendu


@pytest.mark.parametrize("ensuite, attendu", [
    ("salarie_prive_cadre", 1.13),
    ("auxiliaire_medical", 1.0),
    ("medecin_liberal", 1.0),
])
def test_l_invalide_de_la_caisse_garde_son_titre_hors_des_professions_de_sante(ensuite, attendu):
    """« Le service de l'allocation cesse en cas de reprise par le médecin de toute profession
    de santé, ou par le conjoint collaborateur, de toute activité professionnelle » (règlement
    du régime invalidité-décès, article 2, JORFARTI000054435859) : pensionné depuis ses
    cinquante-deux ans, en 2008, il reprend un métier en 2011, et part le 1er avril 2018."""
    repris = medecin("1956-03-15", "62", interruptions="2008:2010:invalidite", invalidite="52",
                     metier2_statut=ensuite, metier2_debut="54")
    assert coefficient(repris, "carmf_complementaire") == attendu


# -- les médecins, depuis 2017 -----------------------------------------------------


@pytest.mark.parametrize("naissance, liquidation, titre, attendu, valide", [
    # Le 1er avril 2018, à soixante-deux ans.
    ("1956-03-15", "62", {"inaptitude": "oui"}, 1.13, 1.0),
    # Le 1er janvier 2017, né en 1954 : l'arrêté du 21 décembre 2016 a remplacé les 11 %
    # que celui du 30 novembre lui donnait.
    ("1954-12-15", "62", {"inaptitude": "oui"}, 1.13, 1.0125),
    # Le 1er avril 2019, à soixante-quatre ans : huit mois de guerre, et huit trimestres à
    # 1,25 % pour les autres.
    ("1955-03-15", "64", {"guerre": "8"}, 1.13, 1.10),
    # À soixante-trois ans, ces huit mois ne donnent rien.
    ("1955-03-15", "63", {"guerre": "8"}, 1.05, 1.05),
    # Le 1er avril 2025, à soixante-trois ans, vingt-sept mois de guerre : l'âge que le
    # décret du 7 juillet 2024 donne à la loi du 21 novembre 1973, que l'article nomme, est
    # de deux ans avant celui du taux plein (D. 351-2), soixante-cinq ans. La fiche déclare
    # l'autre lecture, les soixante-trois ans de 1974.
    ("1962-03-15", "63", {"guerre": "27"}, 1.05, 1.05),
    # Le 1er avril 2022, à soixante-six ans : la majoration de l'âge est la plus forte.
    ("1956-03-15", "66", {"inaptitude": "oui"}, 1.18, 1.18),
    # Le 1er avril 2025, à soixante-deux ans, neuf mois avant l'âge légal du valide.
    ("1963-03-15", "62", {"inaptitude": "oui"}, 1.13, None),
])
def test_depuis_2017_l_inapte_et_l_ancien_combattant_ont_treize_pour_cent_de_plus(
        naissance, liquidation, titre, attendu, valide):
    autre = medecin(naissance, liquidation)
    dispense = medecin(naissance, liquidation, **titre)
    for regime in MEDECIN:
        assert coefficient(dispense, regime) == pytest.approx(attendu), regime
        if valide is None:
            assert not autre["liquidation_ouverte"]
        else:
            assert coefficient(autre, regime) == pytest.approx(valide), regime


def test_l_asv_ne_majore_pas_l_invalide_que_nul_n_a_reconnu_inapte():
    """L'article 12 de l'ASV nomme l'inapte, non le titulaire de l'allocation d'invalidité."""
    invalide = medecin("1956-03-15", "62", interruptions="2012:2018:invalidite")
    assert coefficient(invalide, "asv_conventionnes") == 1.0
    inapte = medecin("1956-03-15", "62", interruptions="2012:2018:invalidite", inaptitude="oui")
    assert coefficient(inapte, "asv_conventionnes") == 1.13
