"""La cotisation minimale du libéral, l'année où il déclare un revenu nul.

D. 642-4 n'excepte pas l'année au revenu nul : « le montant de la cotisation
annuelle ne peut être inférieur à celui de la cotisation qui serait due au
titre d'un revenu égal à 200 fois le montant horaire du salaire minimum de
croissance » (LEGIARTI000006738120, 2004), puis « ne peut être calculée sur
une assiette inférieure à 5,25 % » (LEGIARTI000025629881, 2012), « 11,5 % »
du plafond de la sécurité sociale (LEGIARTI000031799405, 2016), « 450 fois le
montant horaire du salaire minimum » (LEGIARTI000048838321, cotisations de
2023). Le libéral qui déclare 0 € cotise sur l'assiette minimale, et acquiert
les points qu'elle donne (D. 643-1) : autant qu'à 1 €.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

from facade import Simulateur, releve


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _points(simulateur, annee, revenu):
    carriere = simulateur.carriere_releve(
        1962, "F", [LigneRelevee(annee, "profession_liberale", revenu)], 67.0)
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    return round(sum(n for code, a, n, *_ in points if code == "cnavpl" and a == annee), 6)


def test_l_annee_au_revenu_nul_acquiert_les_points_de_l_assiette_minimale(simulateur):
    """En 2020, 11,5 % du plafond : 525 × 0,115 + 25 × 0,115 / 5 = 60,95 points."""
    assert _points(simulateur, 2020, 0.0) == pytest.approx(60.95, abs=1e-6)


@pytest.mark.parametrize("annee", [2008, 2013, 2015, 2020, 2024])
def test_l_annee_au_revenu_nul_vaut_l_annee_a_un_euro(simulateur, annee):
    assert _points(simulateur, annee, 0.0) == _points(simulateur, annee, 1.0)
    assert _points(simulateur, annee, 0.0) > 0


def _points_de(simulateur, statut, annee, revenu, code):
    carriere = simulateur.carriere_releve(
        1962, "F", [LigneRelevee(annee, statut, revenu)], 67.0)
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    return round(sum(n for c, a, n, *_ in points if c == code and a == annee), 6)


def test_depuis_2023_la_cipav_ne_donne_aucun_point_a_l_annee_au_revenu_nul(simulateur):
    """Décret n° 79-262, article 2, I, depuis l'exercice 2023 : une cotisation
    sur deux tranches du revenu, sans minimum ; à 0 €, rien."""
    for annee in (2023, 2024, 2025):
        assert _points_de(simulateur, "profession_liberale", annee, 0.0,
                          "cipav_complementaire") == 0.0


def test_l_asv_garde_son_forfait_l_annee_au_revenu_nul(simulateur):
    """« une cotisation forfaitaire annuelle obligatoire » (L. 645-2) : le
    revenu nul ne l'exempte pas : ses points sont ceux d'un euro, à la part
    proportionnelle de cet euro près."""
    for statut, code in (("medecin_liberal", "asv_conventionnes"),
                         ("auxiliaire_medical", "asv_auxiliaires_medicaux")):
        nul = _points_de(simulateur, statut, 2020, 0.0, code)
        assert nul > 0
        assert nul == pytest.approx(_points_de(simulateur, statut, 2020, 1.0, code), abs=1e-3)
