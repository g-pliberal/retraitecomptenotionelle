"""Le non-cadre d'un secteur sans complémentaire avant 1973.

L'accord du 8 décembre 1961 n'obligeait que les entreprises membres d'une
organisation adhérente au CNPF ; « un million d'actifs » restaient sans
complémentaire fin 1972 (rapport n° 185 du Sénat, 20 décembre 1972). Les
valeurs attendues viennent du texte, non du moteur : la loi n° 72-1223 du
29 décembre 1972 les affilie (art. 1er) au plus tard le 1er juillet 1973
(art. 6 ; arrêté d'extension du 25 juin 1973, art. 4) et fait valider leurs
services antérieurs « conformément aux règles » des institutions (art. 5,
devenu L. 921-3) : aucune cotisation complémentaire avant 1973, et aucune
complémentaire à une pension prise avant. Que les points validés soient ceux
du salarié couvert est la convention de la fiche, la loi renvoyant aux règles
des institutions, non lues. Dossier
« complementaire-1961-1972 » du 23 novembre 2026.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import PartCotisation

import facade
from facade import ConstructeurCompte, Simulateur
from facade import releve as _releve

COUVERT = "salarie_prive_non_cadre"
GENERALISE = "salarie_prive_non_cadre_generalise_en_1973"
COMPLEMENTAIRES = {"unirs", "arrco", "arrco_tranche_2"}


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(simulateur, affiliation, naissance):
    """Né le 15 janvier : le jour est déclaré, non présumé."""
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=affiliation, mois_naissance=1,
        jour_naissance=15, age_debut=21, age_liquidation=65, niveau_salaire=1.0,
        profil_carriere="plat")


def test_personne_ne_cotise_avant_la_generalisation(simulateur):
    constructeur = ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=PartCotisation.TOTALE))
    carriere = _carriere(simulateur, GENERALISE, 1930)
    for annee in (1958, 1961, 1962, 1965, 1972):
        assert constructeur.cotisation_annuelle(carriere, annee).regimes == ("regime_general",)
    assert "arrco" in constructeur.cotisation_annuelle(carriere, 1973).regimes


def test_les_services_anterieurs_sont_valides(simulateur):
    def points(statut):
        droits = _releve.construire(
            simulateur.scenario_actuel, _carriere(simulateur, statut, 1930)).droits
        return {(code, annee): valeur for code, annee, valeur, _ in droits.points}
    generalise, couvert = points(GENERALISE), points(COUVERT)
    for cle in (("unirs", 1955), ("unirs", 1958), ("unirs", 1961),
                ("arrco", 1962), ("arrco", 1972)):
        assert couvert[cle] > 0, cle
        assert generalise[cle] == pytest.approx(couvert[cle]), cle


def test_une_pension_d_avant_1973_n_a_pas_de_complementaire(simulateur):
    """Né le 15 janvier 1907, parti à 65 ans en 1972 : rien encore de validé."""
    avant = simulateur.scenario_actuel.calculer(_carriere(simulateur, GENERALISE, 1907))
    assert not {p.regime for p in avant.pensions_par_regime if p.montant > 0} & COMPLEMENTAIRES


def test_avant_21_ans_le_service_valide_vaut_l_annee_du_salarie_couvert(simulateur):
    """Né le 15 janvier 1940, au travail dès 16 ans : de 1958 à 1960, l'UNIRS
    existe et n'affilie qu'à 21 ans (règlement, CEE 1967, p. 50). Ces années sont
    donc, pour le salarié couvert aussi, des services passés, que le régime unique
    valide aux trois quarts (circulaire Arrco n° 98-15, GERESO B60.2) : même
    salaire, même année, 0,75 fois les points de l'aîné, qui a plus de 21 ans. La
    validation de 1973 suit « les règles auxquelles sont soumises ces
    institutions » (loi n° 72-1223, art. 5) : elle ne donne ni plus ni moins."""
    def points(statut, naissance=1940):
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation=statut, mois_naissance=1,
            jour_naissance=15, age_debut=16, age_liquidation=65, niveau_salaire=1.0,
            profil_carriere="plat")
        droits = _releve.construire(simulateur.scenario_actuel, carriere).droits
        return {(code, annee): valeur for code, annee, valeur, _ in droits.points}
    generalise, couvert, aine = points(GENERALISE), points(COUVERT), points(COUVERT, 1935)
    for annee in (1958, 1959, 1960):
        cle = ("unirs", annee)
        assert couvert[cle] == pytest.approx(0.75 * aine[cle]), annee
        assert generalise[cle] == pytest.approx(couvert[cle]), annee
    assert generalise[("unirs", 1961)] == pytest.approx(couvert[("unirs", 1961)])
