"""Les services des agents de la RATP dont la pension a pris effet avant juillet 2008 :
additionnés, arrondis une fois au semestre, le temps partiel à sa fraction.

Le modèle les comptait en trimestres civils entiers, chaque année à part, et le temps partiel
en entier. Le règlement d'avant juillet 2008 néglige la fraction de semestre de moins de trois
mois et compte six mois pour l'autre (article 30, II) ; le décret n° 2008-48 du 15 janvier 2008
y met la fraction de trimestre de quarante-cinq jours au 1er juillet (article 1er, 11° et 12°,
JORFARTI000017881442). Le temps partiel : l'agent peut racheter « les périodes de temps partiel
non travaillées antérieures au 1er juillet 2008 » (arrêté du 16 mars 2009,
JORFTEXT000020671777), que sa pension ne comptait donc pas.

Chaque cas est posé à la main : l'agent né le 1er du mois entre au mois de son anniversaire et
part au premier du mois où il atteint l'âge demandé ; ses services courent de l'un à l'autre, à
trente jours le mois.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

pytestmark = pytest.mark.rapide

DETAIL = re.compile(r"× taux ([0-9]+[.,][0-9]+) ?% × ([0-9]+)/([0-9]+)")


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _trimestres(simulateur: Simulateur, statut: str, naissance: tuple[int, int], entree: float,
                depart: float, a_mi_temps=()) -> int:
    """Les trimestres que la pension liquide."""
    annee, mois = naissance
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, sexe="H", mois_naissance=mois, jour_naissance=1,
        metiers=[Metier(statut, entree, 1.0)], age_liquidation=depart,
        macro=simulateur.macro, part_primes=0.0,
        temps_partiel={a: 0.5 for a in a_mi_temps} or None)
    pension = {p.regime: p for p in simulateur.scenario_actuel.calculer(
        carriere).pensions_par_regime}["ratp"]
    return int(DETAIL.search(pension.detail).group(2))


@pytest.mark.parametrize("naissance, entree, depart, trimestres", [
    # Janvier 1975 à avril 2007 : 32 ans et 3 mois, 64 semestres et trois mois.
    pytest.param((1947, 1), 28.0, 60.25, 130, id="trois_mois_en_font_six"),
    # Janvier 1975 à mars 2007 : un mois de moins, 64 semestres et deux mois.
    pytest.param((1947, 1), 28.0, 60 + 2 / 12, 128, id="deux_mois_se_negligent"),
    # Septembre 1974 à mars 2007 : 32 ans et demi, deux années entamées.
    pytest.param((1946, 9), 28.0, 60.5, 130, id="deux_annees_entamees"),
    # Avril 1975 à juin 2008 : 33 ans et deux mois, négligés ; mai 1975 à juillet 2008 : les
    # deux mêmes mois, soixante jours, font un trimestre.
    pytest.param((1947, 4), 28.0, 61 + 2 / 12, 132, id="juin_2008"),
    pytest.param((1947, 5), 28.0, 61 + 2 / 12, 133, id="juillet_2008"),
])
def test_la_ratp_arrondit_au_semestre_jusqu_en_juin_2008(
        simulateur, naissance, entree, depart, trimestres):
    assert _trimestres(simulateur, "agent_ratp_sedentaire", naissance, entree,
                       depart) == trimestres


@pytest.mark.parametrize("naissance, depart, trimestres", [
    # Janvier 1975 à avril 2007 : 32 ans et 3 mois ; après cinquante ans, depuis janvier 2002,
    # cinq ans et trois mois, dont la moitié s'ajoute : 2 ans, 7 mois et demi. En tout 34 ans,
    # 10 mois et demi : 69 semestres et quatre mois et demi.
    pytest.param((1952, 1), 55.25, 140, id="tableau_a"),
    # Un mois de moins : 32 ans et 2 mois, et 2 ans et 7 mois : 34 ans et 9 mois, 69
    # semestres et trois mois.
    pytest.param((1952, 1), 55 + 2 / 12, 140, id="tableau_a_un_mois_de_moins"),
    # Deux de moins : 32 ans et 1 mois, et 2 ans, 6 mois et demi : 34 ans, 7 mois et demi, 69
    # semestres et un mois et demi.
    pytest.param((1952, 1), 55 + 1 / 12, 138, id="tableau_a_deux_mois_de_moins"),
])
def test_les_annees_ajoutees_s_arrondissent_avec_les_services(
        simulateur, naissance, depart, trimestres):
    assert _trimestres(simulateur, "agent_ratp_tableau_a", naissance, 23.0,
                       depart) == trimestres


@pytest.mark.parametrize("naissance, depart, trimestres", [
    # Trente ans, de janvier 1975 à janvier 2005, dont dix à mi-temps : vingt-cinq ans.
    pytest.param((1945, 1), 60.0, 100, id="janvier_2005"),
    # Trente ans, d'août 1978 à août 2008 : autant, au droit de 2008.
    pytest.param((1948, 8), 60.0, 100, id="aout_2008"),
])
def test_le_temps_partiel_compte_a_sa_fraction(simulateur, naissance, depart, trimestres):
    assert _trimestres(simulateur, "agent_ratp_sedentaire", naissance, 30.0, depart,
                       range(1980, 1990)) == trimestres
