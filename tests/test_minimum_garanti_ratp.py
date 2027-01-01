"""Le minimum garanti de la RATP (décret n° 2008-637, article 27, 1°).

« La pension ne peut être inférieure : 1° Au montant garanti dans les conditions prévues par
l'article L. 17 du code des pensions […] pour une pension calculée sur vingt-cinq annuités
liquidables. Toutefois, dans le cas d'une pension calculée dans le présent régime sur moins de
vingt-cinq annuités liquidables, ce montant est réduit de 4 % par année manquante ». L'ancien
règlement, article 32, disait de même. Depuis 2017, il faut le taux plein, ou l'âge où s'annule la
décote, minoré de neuf trimestres pour qui atteint l'âge d'ouverture en 2017 à un en 2021 (article
51-1, VII) ; qui avait avant 2017 l'âge de l'ancien article 6 garde l'ancien droit (décret
n° 2011-292, article 13, III).

LES MONTANTS SONT PUBLIÉS : ceux de vingt-cinq ans de services aux tableaux du Bulletin officiel du
service des pensions, de 2007 à 2012 ; et, au 1er octobre 2017, « Maximum pour 25 ans de service
(963,04 €) et proratisé en deçà » (Cour des comptes, juillet 2019, tableau n° 5). Les autres en
suivent les revalorisations : 0,8 % ce mois-là, 0,3 % en janvier 2019, 1 % en janvier 2020, 0,4 % en
janvier 2021.
"""

from __future__ import annotations

import json
import re

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

PRIVE = "salarie_prive_non_cadre"
TABLEAU_B, TABLEAU_A, SEDENTAIRE = "agent_ratp", "agent_ratp_tableau_a", "agent_ratp_sedentaire"

#: Par mois, pour vingt-cinq annuités : la Cour des comptes, et la chaîne des revalorisations.
EN_OCTOBRE_2017 = 963.04
EN_JANVIER_2017 = EN_OCTOBRE_2017 / 1.008
EN_2019 = EN_OCTOBRE_2017 * 1.003
EN_2020 = EN_2019 * 1.01


def _publie(annee: int, ans: int = 25) -> float:
    """Le montant mensuel du Bulletin officiel, au 1er janvier, pour tant d'années de services."""
    temoin = json.loads((RACINE_DONNEES.parent / "tests" / "temoins"
                         / "sre_minimum_garanti_2006_2012.json").read_text(encoding="utf-8"))
    return temoin["montants"][str(annee)][4 * ans - 60]


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _pension(simulateur, naissance, *emplois, depart, mois=1, niveau=0.3, **options):
    """La pension de la RATP de l'agent né le 1er de ce mois, à 30 % du salaire moyen, qui prend ces
    emplois et sa retraite au 1er de ces mois ; et les trimestres qu'elle liquide."""
    ne = DateMois(naissance, mois)

    def age(date):
        return (DateMois(*date).rang - ne.rang) / 12

    resultat = simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=1, sexe=options.pop("sexe", "H"),
        age_liquidation=age(depart), macro=simulateur.macro,
        metiers=[Metier(statut, age(debut), niveau_salaire=niveau) for statut, debut in emplois],
        **options))
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "ratp")
    return pension, int(re.search(r"× (\d+)/\d", pension.detail).group(1))


def _servi(pension) -> bool:
    return "porté au minimum garanti" in pension.detail


@pytest.mark.exterieure("Cour des comptes, juillet 2019, tableau n° 5")
@pytest.mark.parametrize("entree, trimestres, part", [
    ((1992, 10), 100, 1.0), ((1997, 10), 80, 0.80), ((2002, 10), 60, 0.60), ((1982, 10), 140, 1.0)])
def test_le_montant_que_la_cour_des_comptes_releve(simulateur, entree, trimestres, part):
    """Agent sédentaire né en octobre 1955, parti à soixante-deux ans : vingt-cinq ans, vingt, quinze ;
    trente-cinq n'en donnent pas davantage."""
    pension, liquides = _pension(simulateur, 1955, (SEDENTAIRE, entree), mois=10, depart=(2017, 10))
    assert liquides == trimestres
    assert pension.montant == pytest.approx(12 * part * EN_OCTOBRE_2017, abs=0.15)


@pytest.mark.exterieure("Bulletin officiel, minimum garanti publié de 2006 à 2012")
@pytest.mark.parametrize("annee", [2007, 2008, 2010, 2012])
def test_les_montants_du_bulletin_officiel(simulateur, annee):
    """Vingt-cinq ans et davantage, à soixante ans, un 1er janvier ; en 2007 et en janvier 2008, sous
    l'ancien règlement : « au chiffre retenu en pareil cas pour […] les fonctionnaires de l'Etat »."""
    pension, _ = _pension(simulateur, annee - 60, (SEDENTAIRE, (annee - 30, 1)), depart=(annee, 1))
    assert pension.montant == pytest.approx(12 * _publie(annee), abs=0.15)


@pytest.mark.parametrize("emploi, options, trimestres", [
    (SEDENTAIRE, {}, 80),
    # Au tableau B, un cinquième de plus : vingt-quatre annuités.
    (TABLEAU_B, {}, 96),
    # Une année par enfant né en service.
    (SEDENTAIRE, {"sexe": "F", "nombre_enfants": 2,
                  "naissances_enfants": ("1981-03-01", "1984-03-01")}, 88)])
def test_les_annees_ajoutees_sont_des_annuites_liquidables(simulateur, emploi, options, trimestres):
    """Vingt ans à la RATP, de 1980 à 1999, puis le privé, départ en janvier 2010, à soixante ans :
    « 4 % par année manquante », sur ce que la pension liquide."""
    pension, liquides = _pension(
        simulateur, 1950, (emploi, (1980, 1)), (PRIVE, (2000, 1)), depart=(2010, 1), **options)
    assert liquides == trimestres
    assert pension.montant == pytest.approx(12 * trimestres / 100 * _publie(2010), abs=0.15)


def test_avant_2017_la_decote_n_y_fait_rien(simulateur):
    """Sédentaire né en 1952, parti à soixante ans, en janvier 2012, après trente ans : il lui en
    manque plus de dix, et le minimum n'exige rien."""
    pension, _ = _pension(simulateur, 1952, (SEDENTAIRE, (1982, 1)), depart=(2012, 1))
    assert "décote" in pension.detail or "taux 7" in pension.detail
    assert _servi(pension)


@pytest.mark.parametrize("depart, servi", [((2020, 5), False), ((2020, 6), True)])
def test_depuis_2017_il_faut_l_age_minore(simulateur, depart, servi):
    """Sédentaire né en janvier 1958, entré à trente ans. Son âge d'ouverture, soixante ans et huit
    mois, tombe en septembre 2018 ; la décote s'annule cinq ans après, moins six trimestres, à
    soixante-quatre ans et deux mois ; moins sept trimestres pour le minimum, à soixante-deux ans et cinq
    mois, le 1er juin 2020."""
    pension, _ = _pension(simulateur, 1958, (SEDENTAIRE, (1988, 1)), depart=depart)
    assert _servi(pension) is servi
    if servi:
        assert pension.montant == pytest.approx(12 * EN_2020, abs=0.15)


@pytest.mark.parametrize("debut_du_prive, servi", [((1976, 1), True), ((1985, 1), False)])
def test_ou_la_duree_du_taux_plein(simulateur, debut_du_prive, servi):
    """Le même, agent depuis 1990 et parti en janvier 2019, à soixante et un ans : avec quatorze ans de
    privé avant, quarante-trois ans, plus que les 167 trimestres ; avec cinq, trente-quatre."""
    pension, liquides = _pension(simulateur, 1958, (PRIVE, debut_du_prive), (SEDENTAIRE, (1990, 1)),
                                 depart=(2019, 1))
    assert liquides == 116
    assert _servi(pension) is servi
    if servi:
        assert pension.montant == pytest.approx(12 * EN_2019, abs=0.15)


@pytest.mark.parametrize("naissance, servi", [(1966, True), (1967, False)])
def test_qui_avait_son_age_avant_2017_garde_l_ancien_droit(simulateur, naissance, servi):
    """Au tableau B depuis ses vingt-quatre ans, parti à cinquante et un, avec une décote. Né le 1er
    janvier 1966, il avait en janvier 2016 les cinquante ans et les vingt-cinq ans de services de l'ancien
    article 6. Né un an plus tard, le 1er janvier 2017 : son âge d'ouverture, cinquante ans et quatre
    mois, tombe en mai 2017, la décote s'annule à cinquante-trois ans et quatre mois, et le minimum
    commence neuf trimestres plus tôt, à cinquante et un ans et un mois."""
    pension, _ = _pension(simulateur, naissance, (TABLEAU_B, (naissance + 24, 1)),
                          depart=(naissance + 51, 1))
    assert _servi(pension) is servi
    if servi:
        assert pension.montant == pytest.approx(12 * EN_JANVIER_2017, abs=0.15)


@pytest.mark.parametrize("emploi, naissance, entree, depart, mensuel", [
    # Cinquante ans, vingt-cinq ans de services, moins un de chaque : en juillet 2016.
    pytest.param(TABLEAU_B, 1967, 1991, 2017, EN_JANVIER_2017, id="tableau_b"),
    # Soixante ans, trente ans de services, moins un de chaque : en juillet 2016 aussi.
    pytest.param(SEDENTAIRE, 1957, 1986, 2018, EN_OCTOBRE_2017, id="bureaux"),
])
def test_l_enfant_avance_l_age_qui_garde_l_ancien_droit(simulateur, emploi, naissance, entree, depart,
                                                        mensuel):
    """L'âge « qui leur est applicable en vertu des 2°, 3° et 4° de l'article 6 » s'entend « sous réserve
    des dispositions des articles 9 à 11 », et l'article 9 le réduit d'un an par enfant né avant juillet
    2008. Née en juillet, entrée en juillet, la mère part en juillet avec une décote ; sans enfant, elle
    n'avait pas son âge avant 2017."""
    situation = (simulateur, naissance, (emploi, (entree, 7)))
    mere, _ = _pension(*situation, depart=(depart, 7), mois=7, sexe="F", nombre_enfants=1,
                       naissances_enfants=("1996-03-01",))
    assert mere.montant == pytest.approx(12 * mensuel, abs=0.15)
    sans_enfant, _ = _pension(*situation, depart=(depart, 7), mois=7, sexe="F")
    assert not _servi(sans_enfant)


def test_le_parent_d_un_enfant_invalide_l_a_a_tout_age(simulateur):
    """« Pour les motifs prévus au 1° de l'article 6 » : une mère sédentaire née en 1975, entrée en 1998,
    part en janvier 2020, à quarante-cinq ans ; vingt-deux ans, et un pour son enfant : 92 %."""
    options = {"sexe": "F", "nombre_enfants": 1, "naissances_enfants": ("2003-03-01",)}
    pension, liquides = _pension(simulateur, 1975, (SEDENTAIRE, (1998, 1)), depart=(2020, 1),
                                 enfants_invalides=[{"enfant": 1, "depuis": None}], **options)
    assert liquides == 92
    assert pension.montant == pytest.approx(12 * 0.92 * EN_2020, abs=0.15)


def test_la_mere_de_trois_enfants_n_en_a_pas_le_motif(simulateur):
    """Elle part « par dérogation à l'article 6 » (article 51-1, I, 1°) : il lui faut le taux plein. Née
    en 1970, entrée en 1993, trois enfants avant 2009, elle part en janvier 2018, à quarante-huit ans."""
    pension, _ = _pension(
        simulateur, 1970, (SEDENTAIRE, (1993, 1)), depart=(2018, 1), sexe="F", nombre_enfants=3,
        naissances_enfants=("1996-03-01", "1999-03-01", "2002-03-01"))
    assert not _servi(pension)
