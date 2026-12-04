"""Le conjoint et les membres de la famille du chef d'exploitation agricole,
avant le 1er janvier 1994 : la retraite forfaitaire seule, sans retraite
proportionnelle (action 131, correction B du dossier
« droits-agricoles-avant-1981 »).

Code rural (ancien), article 1122, rédaction du 5 juillet 1980
(LEGIARTI000006581025) : le conjoint du chef « perçoit la retraite de base
prévue au 1° de l'article 1121 ». Article 1122-1, rédaction du 5 juillet 1980
(LEGIARTI000006581028) : les membres de la famille « ont droit à la retraite
forfaitaire prévue à l'article 1121, 1° » ; rédactions du 8 janvier 1986, du
25 janvier 1990 et du 4 janvier 1992 (LEGIARTI000006581029 à 031) : « Le
conjoint [...] et les membres de la famille ont droit à la pension de retraite
forfaitaire », sans retraite proportionnelle, hors l'option de partage des
points du ménage de 1992 (un choix que le simulateur ne saisit pas). Rédaction
du 1er janvier 1994 (LEGIARTI000006581032) : l'aide familial majeur a
« également droit à la retraite proportionnelle ».

Les valeurs attendues sont posées à la main depuis ces textes : avant 1994,
ni points ni cotisation portée au rendement ; la durée, et donc la retraite
forfaitaire, ne bougent pas.
"""
from __future__ import annotations

import pytest

from facade import Carriere, Simulateur, acquerir, compter, coordonner
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _collaborateur(naissance: int, debut: int, fin: int, age: float) -> Carriere:
    """Collaborateur ou aide familial de `debut` à `fin`, à 10 000 € par an."""
    return Carriere(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="F",
        age_liquidation=age,
        lignes=[AnneeCarriere(annee=annee, revenu=10_000.0,
                              affiliation="collaborateur_agricole")
                for annee in range(debut, fin + 1)])


def _droits(simulateur, carriere):
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    points = {annee for regime, annee, _, _ in droits.points
              if regime == "msa_non_salaries"}
    cotisees = {annee for regime, annee, _ in droits.cotisations
                if regime == "msa_non_salaries"}
    return points, cotisees


def test_avant_1994_ni_points_ni_rendement(simulateur):
    """Née en 1930, collaboratrice de 1952 à 1989, partie à soixante ans en
    1990 : aucune année au rendement ni au barème, et la pension se réduit à
    la retraite forfaitaire de ses 150 trimestres."""
    carriere = _collaborateur(1930, 1952, 1989, 60.0)
    points, cotisees = _droits(simulateur, carriere)
    assert points == set()
    assert cotisees == set()
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "msa_non_salaries")
    assert "rendement" not in pension.detail, pension.detail
    assert "forfait 2,082.15 € (150/150)" in pension.detail, pension.detail


def test_de_1990_a_1993_pas_de_points_du_bareme_des_chefs(simulateur):
    """Née en 1945, collaboratrice de 1975 à 2004, partie à soixante ans en
    2005 : les points commencent en 1994, quand l'aide familial majeur entre
    à la retraite proportionnelle ; 1975 à 1993 n'ont rien."""
    points, cotisees = _droits(simulateur, _collaborateur(1945, 1975, 2004, 60.0))
    assert points == set(range(1994, 2005))
    assert cotisees == set()
