"""L'agent des industries électriques et gazières que la décote n'atteint pas.

« Le coefficient de minoration n'est pas applicable : a) Aux agents handicapés dont l'incapacité
permanente est au moins égale à 50 % […] ni aux agents mis en inactivité suite à une invalidité »
(annexe 3 du statut national, article 10, I) ; la rédaction du 1er janvier 2015 met 50 % où les
précédentes demandaient 80 %. La caisse en exempte les « invalides au moment de la liquidation »
et l'incapacité de 50 % « au moment de la liquidation » (CNIEG, circulaire n° 2024/15 du
30 octobre 2024, « La décote », § 2).
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

INVALIDE = {"pension": 55.0}
HANDICAPE = {"handicap": 40.0}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _taux(simulateur, naissance, entree, depart, titre, sortie=None, **options) -> float:
    """Le taux de la pension des IEG, en pour cent, décote comprise : l'agent de bureau né en
    janvier, embauché et parti à ces âges, passé ou non dans le privé avant."""
    metiers = [Metier("agent_ieg", entree)]
    if sortie is not None:
        metiers.append(Metier("salarie_prive_non_cadre", sortie))
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, jour_naissance=1,
        metiers=metiers, age_liquidation=depart, macro=simulateur.macro,
        invalidite={"services_actifs_ieg": 0, **titre}, **options)
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "ieg")
    return float(re.search(r"taux ([\d.]+)%", pension.detail)[1])


@pytest.mark.parametrize("titre, taux", [
    # Né en 1960, le droit ouvert à 61 ans et 4 mois, en mai 2021 : la décote s'annule à
    # 66 ans et 4 mois moins quatre trimestres. Parti à 62 ans, il lui en manque quatorze, à 1,25 %.
    ({}, 75 * (1 - 14 * 0.0125)),
    (INVALIDE, 75),
    (HANDICAPE, 75),
])
def test_ni_l_invalide_ni_le_handicape_n_ont_de_decote(simulateur, titre, taux):
    assert _taux(simulateur, 1960, 24.0, 62.0, titre) == pytest.approx(taux, abs=1e-3)


def test_l_incapacite_de_la_moitie_n_exempte_que_depuis_2015(simulateur):
    """Né en 1954, le droit ouvert à 60 ans, en janvier 2014 : 0,5 % par trimestre, et l'âge
    d'annulation à 65 ans moins onze trimestres. Parti en décembre 2014, six trimestres."""
    assert _taux(simulateur, 1954, 30.0, 60 + 11 / 12, HANDICAPE) == pytest.approx(
        75 * (1 - 6 * 0.005), abs=1e-3)
    assert _taux(simulateur, 1954, 30.0, 61.0, HANDICAPE) == pytest.approx(75, abs=1e-3)


@pytest.mark.parametrize("sortie", [40.0, 54.5, 54 + 11 / 12])
def test_qui_devient_invalide_apres_les_ieg_garde_la_decote(simulateur, sortie):
    """« Aux agents mis en inactivité suite à une invalidité » : celui qui avait quitté
    l'entreprise, et que le régime général a déclaré invalide à 55 ans, ne l'a pas été."""
    parti = _taux(simulateur, 1960, 24.0, 62.0, {}, sortie=sortie)
    assert parti < 75
    assert _taux(simulateur, 1960, 24.0, 62.0, INVALIDE, sortie=sortie) == parti


@pytest.mark.parametrize("motif, debut, invalide, exempte", [
    # Parti fin 2013 : un an de droits, et la pension part du mois suivant (article 33), en
    # janvier 2015, à 55 ans.
    ("sans_activite", 2014, 55.0, True), ("sans_activite", 2014, 55 + 1 / 12, False),
    ("chomage_non_indemnise", 2010, 55.0, False), ("chomage_indemnise", 2010, 55.0, True),
    # Trois ans par enfant : « à l'issue du congé parental », on retrouve ses droits (L. 161-9).
    ("education_enfant", 2012, 55.0, True), ("education_enfant", 2009, 55.0, False),
])
def test_qui_a_quitte_les_ieg_y_garde_ses_droits_un_an(simulateur, motif, debut, invalide, exempte):
    """L'invalidité se constate « pendant la période de perception des allocations chômage », « à
    laquelle s'ajoute une année », ou « pendant la période d'un an suivant la rupture […] du
    contrat de travail IEG » (CNIEG, circulaire n° 2024/05, § 1)."""
    taux = _taux(simulateur, 1960, 24.0, 62.0, {"pension": invalide}, nombre_enfants=1,
                 interruptions=dict.fromkeys(range(debut, 2022), motif))
    assert (taux == pytest.approx(75, abs=1e-3)) == exempte


@pytest.mark.parametrize("reprise, malade, exempte", [
    (2006, False, True), (2012, False, False), (2012, True, False),
])
def test_une_periode_d_invalidite_ne_dit_pas_a_elle_seule_qu_on_est_aux_ieg(
        simulateur, reprise, malade, exempte):
    """Entré en 1984, sans activité depuis 2005, puis invalide un an ou sept ans plus tard, après un
    an de maladie ou non."""
    annees = dict.fromkeys(range(2005, reprise), "sans_activite") | dict.fromkeys(
        range(reprise, 2022), "invalidite") | ({reprise - 1: "maladie"} if malade else {})
    taux = _taux(simulateur, 1960, 24.0, 62.0, {}, interruptions=annees)
    assert (taux == pytest.approx(75, abs=1e-3)) == exempte


def test_l_invalide_de_2025_n_a_pas_de_decote_non_plus(simulateur):
    """Le régime n'est fermé, depuis septembre 2023, qu'aux agents recrutés ensuite : né en 1965,
    entré à 25 ans, invalide à 60 ans en 2025, parti à 62."""
    assert _taux(simulateur, 1965, 25.0, 62.0, {"pension": 60.0}) == pytest.approx(75, abs=1e-3)
