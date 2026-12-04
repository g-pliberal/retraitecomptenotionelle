"""Le cadre à l'Arrco, sous le plafond, seulement depuis 1974.

L'accord du 8 décembre 1961 exclut les cadres de la convention de 1947
(annexe I, art. 4). Les valeurs attendues viennent du texte, non du moteur :
le protocole d'accord du 6 juin 1973, agréé par arrêté du 23 décembre 1974
(Journal officiel du 29 décembre 1974, p. 13222-13223, lu au fac-similé),
oblige à les affilier à une institution de l'Arrco (art. 1er), à 4 % sous le
plafond (art. 2), le 1er janvier 1974 quand leur taux de tranche B est d'au
plus 12 % (art. 3) — le cas du taux contractuel de 8 % que porte la fiche
de l'Agirc. Leurs services antérieurs sont validables (accord consolidé de
2018, annexe A, art. 21, § 2) : la pension prise depuis 1974 les sert, le
compte notionnel n'en porte rien. Dossier « complementaire-1961-1972 » du
23 novembre 2026, § 6.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import PartCotisation

import facade
from facade import ConstructeurCompte, Simulateur
from facade import releve as _releve

CADRES = ("salarie_prive_cadre", "salarie_prive_cadre_entreprise_recente")


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(simulateur, affiliation, naissance):
    """Né le 15 janvier, au double du salaire moyen : le jour est déclaré."""
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=affiliation, mois_naissance=1,
        jour_naissance=15, age_debut=21, age_liquidation=65, niveau_salaire=2.0,
        profil_carriere="plat")


@pytest.mark.parametrize("statut", CADRES)
def test_le_cadre_ne_cotise_a_l_arrco_que_depuis_1974(simulateur, statut):
    constructeur = ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=PartCotisation.TOTALE))
    carriere = _carriere(simulateur, statut, 1930)
    for annee in (1961, 1962, 1968, 1973):
        regimes = constructeur.cotisation_annuelle(carriere, annee).regimes
        assert "arrco" not in regimes and "agirc" in regimes, (annee, regimes)
    assert "arrco" in constructeur.cotisation_annuelle(carriere, 1974).regimes


@pytest.mark.parametrize("statut", CADRES)
def test_les_services_anterieurs_sont_valides_depuis_1974(simulateur, statut):
    assert simulateur.affiliations.services_passes(statut, 1965) == (frozenset({"arrco"}), 1974)
    assert simulateur.affiliations.services_passes(statut, 1974) == (frozenset(), 0)
    droits = _releve.construire(
        simulateur.scenario_actuel, _carriere(simulateur, statut, 1930)).droits
    points = {(code, annee): valeur for code, annee, valeur, _ in droits.points}
    for annee in (1961, 1965, 1973, 1974):
        assert points.get(("arrco", annee), 0.0) > 0, annee


def test_une_pension_d_avant_1974_n_a_pas_d_arrco(simulateur):
    """Né le 15 janvier 1908, parti à 65 ans en 1973 : il relevait de l'Agirc
    seule, l'obligation de 1974 ne l'a pas atteint."""
    resultat = simulateur.scenario_actuel.calculer(
        _carriere(simulateur, "salarie_prive_cadre", 1908))
    montants = {p.regime: p.montant for p in resultat.pensions_par_regime}
    assert montants.get("arrco", 0.0) == 0.0
    assert montants.get("agirc", 0.0) > 0
