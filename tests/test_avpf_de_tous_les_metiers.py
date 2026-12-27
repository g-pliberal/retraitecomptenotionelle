"""L'assurance vieillesse des parents au foyer, au régime général pour tous les métiers.

« La personne isolée et, pour un couple, l'un ou l'autre de ses membres n'exerçant pas d'activité
professionnelle […] est affilié obligatoirement à l'assurance vieillesse du régime général de sécurité
sociale » (code de la sécurité sociale, L. 381-1) : l'artisane, l'avocate, l'exploitante ou la salariée
agricole au foyer comme la salariée du privé. La CNAF y cotise, et le salaire est porté au compte : il
ouvre une pension à lui seul. Le modèle laissait ces années à la caisse du métier, qui n'en gardait
que les trimestres, et ne servait rien à qui n'avait jamais cotisé d'autre au régime général.
"""

from __future__ import annotations

import re

import pytest

from facade import Carriere, Simulateur, coordonner

PRIVE = "salarie_prive_non_cadre"
HOPITAL = "fonctionnaire_territorial_hospitalier"


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _carriere(s: Simulateur, annees: list[tuple[range, str]], foyer: range, statut_du_foyer: str,
              naissance: int = 1960, depart: float = 67) -> Carriere:
    """Les années travaillées et leur statut, celles passées au foyer sous `statut_du_foyer` : celles
    d'un père, à qui ses trois enfants n'ajoutent ni trimestre ni salaire."""
    return Carriere.depuis_releve(
        annee_naissance=naissance, sexe="H", jour_naissance=15, macro=s.macro,
        age_liquidation=depart, nombre_enfants=3, releve=[
            *[{"annee": annee, "affiliation": statut, "type_periode": "emploi", "trimestres": 4,
               "revenu": 25000.0} for periode, statut in annees for annee in periode],
            *[{"annee": annee, "affiliation": statut_du_foyer, "type_periode": "education_enfant",
               "trimestres": 4, "revenu": 0.0} for annee in foyer]])


def _bases(s: Simulateur, carriere: Carriere) -> dict:
    """Les pensions de base en annuités, par régime."""
    return {p.regime: p for p in s.scenario_actuel.calculer(carriere).pensions_par_regime
            if p.montant and p.type_calcul != "points"}


def _trimestres(pension) -> int:
    return int(re.search(r"× (\d+)/\d+", pension.detail).group(1))


def _salaire(pension) -> float:
    return float(re.search(r"SR ([\d,.]+) €", pension.detail).group(1).replace(",", ""))


def test_l_avpf_ouvre_une_pension_a_elle_seule(s):
    """Vingt ans au foyer, puis à l'hôpital : le régime général liquide la moyenne des vingt salaires
    que la CNAF y a portés, revalorisés, sur quatre-vingts trimestres."""
    foyer = range(1985, 2005)
    pensions = _bases(s, _carriere(s, [(range(2005, 2024), HOPITAL)], foyer, PRIVE))
    moyenne = sum(s.macro.revenu_avpf(annee) * s.macro.coefficient_revalorisation_portee_au_compte(
        annee, 2027, 2) for annee in foyer) / 20
    assert _trimestres(pensions["regime_general"]) == 80
    assert _salaire(pensions["regime_general"]) == pytest.approx(moyenne, abs=0.01)
    assert _trimestres(pensions["cnracl"]) == 76


@pytest.mark.parametrize("statut", [
    "artisan", "commercant", "avocat", "auxiliaire_medical", "exploitant_agricole",
    "salarie_agricole", "ministre_du_culte", "membre_congregation"])
@pytest.mark.parametrize("naissance, depart", [(1950, 65), (1960, 67)])
def test_l_annee_au_foyer_va_au_regime_general(s, statut, naissance, depart):
    """Dix ans au foyer entre deux périodes du même métier : quarante trimestres au régime général,
    seuls ou avec ceux du régime aligné qu'il liquide."""
    carriere = _carriere(s, [(range(1975, 1985), statut), (range(1995, 2012), statut)],
                         range(1985, 1995), statut, naissance, depart)
    lignes = coordonner.retablir(s.scenario_actuel, carriere).lignes
    assert {ligne.validee_par for ligne in lignes if ligne.revenu_avpf > 0} == {"regime_general"}
    pensions = _bases(s, carriere)
    if "regime_general" in pensions:
        assert _trimestres(pensions["regime_general"]) == 40
    else:
        assert any("regime_general" in p.detail for p in pensions.values())


def test_l_artisan_au_foyer_a_la_pension_du_salarie(s):
    """Une seule retraite, tous salaires et revenus réunis (L. 173-1-2, I, 3°) : qui a gagné autant
    dans le privé a la même."""
    def base(statut):
        return sum(p.montant for p in _bases(s, _carriere(
            s, [(range(1985, 1995), statut), (range(2005, 2016), statut)], range(1995, 2005),
            statut)).values())

    assert base("artisan") == pytest.approx(base(PRIVE), abs=0.01)


@pytest.mark.parametrize("statut", [HOPITAL, "agent_sncf", "fonctionnaire_etat"])
def test_l_agent_dont_le_regime_compte_l_annee_ne_change_pas(s, statut):
    """« Aucune affiliation ne peut intervenir […] lorsque, au titre du ou des enfants considérés et de
    la même période, la personne concernée bénéficie […] de périodes d'assurance attribuées par des
    régimes spéciaux » (L. 381-1, dernier alinéa)."""
    carriere = _carriere(s, [(range(1985, 1995), statut), (range(1998, 2016), statut)],
                         range(1995, 1998), statut)
    lignes = coordonner.retablir(s.scenario_actuel, carriere).lignes
    assert {ligne.validee_par for ligne in lignes} == {""}


def test_le_pere_d_avant_1985_n_est_affilie_a_rien(s):
    """L'homme n'a l'assurance vieillesse des parents au foyer que depuis le 1er janvier 1985."""
    carriere = _carriere(s, [(range(1975, 1980), "artisan"), (range(1990, 2012), "artisan")],
                         range(1980, 1990), "artisan", 1955)
    lignes = coordonner.retablir(s.scenario_actuel, carriere).lignes
    assert {ligne.annee for ligne in lignes if ligne.validee_par} == set(range(1985, 1990))
