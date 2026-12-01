"""La pension du mineur, lue au texte.

La passe du 24 septembre 2026 sur la Caisse des dépôts (action 89) a lu le
décret n° 46-2769 du 27 novembre 1946 — articles 125, 127, 131, 131-1, 131-2,
136, 139 et 181 —, le décret n° 2002-800 qui a créé le coefficient de
majoration, les arrêtés qui le fixent chaque année, les tableaux « Barèmes et
revalorisations » de la Caisse des dépôts de 2024 à 2026 et la fiche du COR.
Ce fichier tient ce qu'elle a corrigé.

**La pension est un produit de trois facteurs, et la fiche n'en portait que
deux.** Trimestres × valeur du trimestre (article 131), la durée « affectée
d'un coefficient de majoration déterminé en fonction de la date de prise
d'effet de la pension » (article 131-1) : 1,473 en 2026.

**La valeur du trimestre suit les pensions, non les prix** (article 181).
Portée par les prix depuis ses ancres, elle valait 102,49 € en 2026 pour
97,15 €. Trente ans de mine liquidés en 2026 : 17 172 € par an, quand le
modèle en servait 12 299.

**Cent vingt trimestres au plus, sauf ceux d'avant cinquante-cinq ans**
(article 136), et **l'âge est cinquante-cinq ans**, cinquante pour trente ans
de services (article 127) : la fiche ouvrait la pension à cinquante ans à
tous, et comptait tous les trimestres.

**Du 1er décembre 1946 à la loi du 4 septembre 1947, le trimestre vaut 450
anciens francs** : les articles 147, 148 et 226 du décret d'origine, lus au
fac-similé du Journal officiel du 3 décembre 1946 (action 191, correction
n° 9). Le dépôt y reportait la valeur de 1974 par les prix : 708 F, puis
1 056 F.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.chargement import Fiabilite
from retraite_notionnelle.donnees.regimes import CatalogueRegimes
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, commun

LEGISLATION = Path(RACINE_DONNEES) / "reference" / "legislation"

#: Les 382,08 F de l'article 131 au 1er juillet 1992, au taux officiel.
FRANCS_PAR_EURO = 6.55957
VALEUR_1992_FRANCS = 382.08


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _lire(chemin: Path) -> list[dict]:
    with chemin.open(encoding="utf-8") as flux:
        return list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))


def _mines(simulateur: Simulateur, naissance: int, debut: float, liquidation: float):
    """Un mineur né le 15 janvier : le jour se déclare, puisque la date du
    départ se compte depuis lui ; celui que la présomption pose a son test
    (``test_chronologie.py`` ; feuille de route, action 135, levier 2)."""
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation="mineur", jour_naissance=15,
        age_debut=debut, age_liquidation=liquidation)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "mines")
    return carriere, resultat, pension


# -- la valeur du trimestre ---------------------------------------------------

def test_la_valeur_du_trimestre_est_la_chaine_des_revalorisations_des_pensions():
    """Chaque ligne est la chaîne des coefficients de la Cnav depuis 1992.

    Partie des 382,08 F de l'article 131, multipliée par chaque
    revalorisation des pensions — en 2020, celle des pensions au-delà de
    2 014 € par mois, 0,3 % —, et par les 2 % du protocole du 27 septembre
    2001 au 1er janvier 2001, puis arrondie au centime à la fin : c'est ainsi
    qu'elle retombe sur toutes les valeurs publiées. Arrondie à chaque
    marche, elle donne 89,46 € en 2023, et la caisse en publie 89,47.
    """
    revalorisations = _lire(LEGISLATION / "revalorisation_pensions.csv")
    bareme = _lire(LEGISLATION / "bareme_trimestre_mines.csv")

    def coefficient(apres: str, jusqu_a: str) -> float:
        produit = 1.0
        for ligne in revalorisations:
            if not apres < ligne["date_effet"] <= jusqu_a:
                continue
            if ligne["mensuel_superieur_a"] or ligne["mensuel_au_plus"]:
                # 2020 : la tranche des pensions de plus de 2 014 € par mois.
                if ligne["mensuel_superieur_a"] != "2014" or ligne["mensuel_au_plus"]:
                    continue
            produit *= float(ligne["coefficient"])
        return produit

    valeur = VALEUR_1992_FRANCS / FRANCS_PAR_EURO
    precedente = None
    for ligne in bareme:
        if precedente is not None:
            valeur *= coefficient(precedente, ligne["date_effet"])
            if ligne["date_effet"] == "2001-01-01":
                valeur *= 1.02
        precedente = ligne["date_effet"]
        assert float(ligne["valeur_trimestre"]) == pytest.approx(round(valeur, 2), abs=1e-9), (
            ligne["date_effet"], valeur)


def test_la_table_porte_les_valeurs_que_les_textes_et_la_caisse_publient():
    """Les ancres : décret n° 2002-800, article 131 de 2015, barèmes de la
    Caisse des dépôts de 2024 à 2026, et les coefficients des arrêtés."""
    lignes = {l["date_effet"]: l for l in _lire(LEGISLATION / "bareme_trimestre_mines.csv")}
    publiees = {
        "1992-07-01": 58.25, "2001-01-01": 67.73, "2002-01-01": 69.22,
        "2013-04-01": 82.83, "2023-01-01": 89.47, "2024-01-01": 94.21,
        "2025-01-01": 96.28, "2026-01-01": 97.15,
    }
    for date, valeur in publiees.items():
        assert float(lignes[date]["valeur_trimestre"]) == valeur, date
    coefficients = {
        "2001-01-01": 1.17, "2003-01-01": 1.194, "2004-01-01": 1.2,
        "2006-01-01": 1.21, "2007-01-01": 1.228, "2008-01-01": 1.255,
        "2009-01-01": 1.287, "2010-04-01": 1.293, "2011-04-01": 1.294,
        "2012-04-01": 1.305, "2013-04-01": 1.319, "2015-10-01": 1.34,
        "2017-10-01": 1.351, "2019-01-01": 1.374, "2020-01-01": 1.395,
        "2022-01-01": 1.446, "2025-01-01": 1.454, "2026-01-01": 1.473,
    }
    for date, coefficient in coefficients.items():
        assert float(lignes[date]["coefficient"]) == coefficient, date
    # Avant le décret n° 2002-800, aucun coefficient.
    assert all(float(l["coefficient"]) == 1.0
               for date, l in lignes.items() if date < "2001-01-01")


# -- la pension ---------------------------------------------------------------

def test_trente_ans_de_mine_liquides_en_2026(simulateur):
    """120 × 1,473 × 97,15 € = 17 172,23 € par an. La fiche servait
    120 × 102,49 €, soit 12 299 €. Né le 15 janvier 1971, le mineur a
    cinquante-cinq ans au 1er février 2026."""
    carriere, _, pension = _mines(simulateur, 1971, 25, 55)
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == (2026, 2)
    assert pension.montant == pytest.approx(120 * 1.473 * 97.15, abs=1e-6)
    assert pension.detail == ("120.00 trimestres × coefficient de majoration de la "
                              "durée 1.473 × valeur du trimestre 97.15 €")


def test_la_valeur_et_le_coefficient_se_lisent_au_mois_de_l_effet(simulateur):
    """En 2009, le coefficient change au 1er janvier (arrêté du 7 mai 2009),
    la valeur au 1er avril avec la revalorisation des pensions."""
    baremes = simulateur.scenario_actuel.baremes_trimestre
    assert baremes.valeurs("mines", DateMois(2009, 3))[:2] == (76.97, 1.287)
    assert baremes.valeurs("mines", DateMois(2009, 4))[:2] == (77.74, 1.287)
    # Avant juillet 1992, la table se tait et la fiche reprend.
    assert baremes.valeurs("mines", DateMois(1992, 6)) is None


def test_au_dela_de_la_derniere_ligne(simulateur):
    """La valeur suit les prix de l'année écoulée, le coefficient le quotient
    de l'article 131-1 — salaire moyen sur prix de l'année écoulée, jamais
    moins que un —, et la fiabilité le dit."""
    actuel = simulateur.scenario_actuel
    macro = actuel.macro
    valeur, coefficient, fiabilite = actuel.baremes_trimestre.valeurs(
        "mines", DateMois(2028, 1))
    assert valeur == pytest.approx(
        97.15 * (1 + macro.inflation(2026)) * (1 + macro.inflation(2027)))
    attendu = 1.473
    for annee in (2026, 2027):
        attendu *= max(1.0, (1 + macro.salaire_moyen(annee)) / (1 + macro.inflation(annee)))
    assert coefficient == pytest.approx(attendu)
    assert fiabilite == Fiabilite.ESTIMEE


# -- le plafond et l'âge ------------------------------------------------------

@pytest.mark.parametrize("debut, liquidation, retenus", [
    (25, 55, 120),   # trente ans, le plafond tout juste
    (18, 60, 148),   # trente-sept ans avant cinquante-cinq : tous comptent
    (20, 62, 140),   # trente-cinq ans avant cinquante-cinq, sept après
    (30, 62, 120),   # trente-deux ans, dont vingt-cinq avant cinquante-cinq
])
def test_cent_vingt_trimestres_au_plus_sauf_avant_cinquante_cinq_ans(
        simulateur, debut, liquidation, retenus):
    """« Le nombre maximum de trimestres susceptibles d'être pris en compte
    pour le calcul de la pension est de cent-vingt ; toutefois, pour les
    affiliés qui ont réalisé cette durée avant l'âge de cinquante-cinq ans,
    les trimestres accomplis postérieurement sont pris en compte jusqu'à ce
    que cet âge soit atteint » (article 136)."""
    _, _, pension = _mines(simulateur, 1964, debut, liquidation)
    assert pension.detail.startswith(f"{retenus:.2f} trimestres ×"), pension.detail


@pytest.mark.parametrize("debut, liquidation, ouverte", [
    (20, 50, True),    # trente ans à cinquante ans
    (21, 50, False),   # vingt-neuf ans : il attend cinquante-cinq ans
    (30, 50, False),
    (30, 55, True),
])
def test_cinquante_cinq_ans_et_cinquante_a_trente_ans_de_services(
        simulateur, debut, liquidation, ouverte):
    """L'article 125 ouvre la pension à cinquante-cinq ans ; l'article 127
    abaisse cet âge d'un an par tranche de quatre années au fond, jusqu'à
    cinquante ans, pour qui compte trente années d'affiliation. Le modèle ne
    sait pas où le mineur a travaillé et lui prête l'âge du fond ; la fiche
    ouvrait la pension à cinquante ans à tous."""
    _, resultat, _ = _mines(simulateur, 1964, debut, liquidation)
    assert resultat.liquidation_ouverte is ouverte, resultat.motif_ouverture


# -- le décret d'origine : 1 800 F par année de service, au 1er décembre 1946 ----

#: Décret n° 46-2769 du 27 novembre 1946, rédaction d'origine (Journal officiel
#: du 3 décembre 1946, p. 10275 et 10280). Article 147 : « Le montant de la
#: pension dont bénéficient les affiliés est fixé à 54.000 F pour ceux qui
#: justifient, soit de cinquante-cinq ans d'âge et de trente années de travail
#: à la mine, soit de cinquante ans d'âge et de trente années de travail à la
#: mine, dont vingt années au moins au fond. Ce chiffre est majoré de 1.800 F
#: pour chaque année de service en sus de trente accomplie avant l'âge de
#: cinquante-cinq ans. » Article 148 : « Pour les affiliés qui justifient d'au
#: moins quinze années de travail à la mine, le montant de la pension est fixé
#: à 27.000 F, pour quinze années de service et s'accroît de 1.800 F par année
#: de service en sus de quinze. » Article 226 : « A compter du 1er décembre
#: 1946 le taux des prestations invalidité, vieillesse et décès prévues par le
#: code des retraites minières est porté à celui fixé pour ces prestations par
#: le présent décret. » 1 800 anciens francs l'année : 450 le trimestre, soit
#: 4,50 F de 1960. La loi n° 47-1700 du 4 septembre 1947 (Journal officiel du
#: 5 septembre 1947, JORFTEXT000000316037) substitue d'autres chiffres aux
#: articles 147 et 148 : l'index n'en porte que la notice.
ANCIENS_FRANCS_PAR_EURO = 100 * FRANCS_PAR_EURO
TRIMESTRE_DE_1946 = 450


def _mineur_parti_a_cinquante_cinq_ans(simulateur, naissance: int, mois: int, debut: float):
    """Le mineur né le 15 du mois, entré à la mine à l'âge `debut`, parti à
    cinquante-cinq ans : la date d'effet, les trimestres servis et la pension
    annuelle en anciens francs."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation="mineur", age_debut=debut, niveau_salaire=1.0)],
        age_liquidation=55.0, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "mines")
    return (commun.date_d_effet(carriere), float(pension.detail.split(" ")[0]),
            pension.montant * ANCIENS_FRANCS_PAR_EURO)


def test_la_pension_miniere_de_1946_est_celle_du_decret_d_origine(simulateur):
    """Quinze années de service, 27 000 F ; seize, 28 800 F (article 148) : au
    1er décembre 1946, premier jour de l'article 226, comme au 1er septembre
    1947, dernier mois d'avant la loi du 4 septembre 1947. Le dépôt reportait
    la valeur de 1974 par les prix, 708 F le trimestre en 1946 et 1 056 F en
    1947 : 45 302 F et 67 591 F pour seize années. Entré à quarante ans tout
    juste, le mineur n'aurait que cinquante-neuf trimestres au modèle
    (26 550 F) : le test le fait entrer trois mois plus tôt."""
    for naissance, mois, effet in ((1891, 11, "1946-12-01"), (1892, 8, "1947-09-01")):
        assert _mineur_parti_a_cinquante_cinq_ans(simulateur, naissance, mois, 39.75) == (
            effet, 60.0, pytest.approx(27000, abs=0.01))
        assert _mineur_parti_a_cinquante_cinq_ans(simulateur, naissance, mois, 38.75) == (
            effet, 64.0, pytest.approx(28800, abs=0.01))


def test_la_valeur_de_1946_vaut_du_1er_decembre_1946_a_la_loi_de_1947(simulateur):
    """« A compter du 1er décembre 1946 » (article 226), jusqu'à la loi
    n° 47-1700, publiée le 5 septembre 1947. La veille et le lendemain, faute
    de texte lu, la valeur de 1974 reportée par les prix : au 1er novembre
    1946 comme au 1er octobre 1947, le trimestre n'est pas à 450 F. Le test
    n'en fixe pas le montant, qu'aucun texte lu ne donne."""
    lignes = {ligne["du"]: ligne for ligne in CatalogueRegimes(RACINE_DONNEES)["mines"].servi}
    avant, decret, apres = lignes["1930-01-01"], lignes["1946-12-01"], lignes["1947-09-05"]
    assert (avant["au"], decret["au"], apres["au"]) == (
        "1946-12-01", "1947-09-05", "1975-01-01")
    assert decret["valeur_point_euros"] * ANCIENS_FRANCS_PAR_EURO == pytest.approx(
        TRIMESTRE_DE_1946, abs=1e-4)
    assert decret.get("valeur_point_annee") is None
    for ligne in (avant, apres):
        assert (ligne["valeur_point_euros"], ligne["valeur_point_annee"]) == (11.32, 1974)
    for naissance, mois, effet in ((1891, 10, "1946-11-01"), (1892, 9, "1947-10-01")):
        date, trimestres, francs = _mineur_parti_a_cinquante_cinq_ans(
            simulateur, naissance, mois, 38.75)
        assert date == effet
        assert francs / trimestres != pytest.approx(TRIMESTRE_DE_1946, abs=1)
