"""Le conjoint du chef d'exploitation agricole n'a droit à la retraite
forfaitaire, pour une pension prise avant le 8 janvier 1986, que s'il ne
touche aucun avantage d'un autre régime de sécurité sociale (action 131).

Code rural (ancien), article 1122, rédaction du 5 juillet 1980
(LEGIARTI000006581025) : « le conjoint du chef d'exploitation, âgé de
soixante-cinq ans [...], perçoit la retraite de base prévue au 1° de
l'article 1121 s'il n'est pas lui-même bénéficiaire d'un avantage au titre
d'un régime de sécurité sociale ». Rédaction du 8 janvier 1986 (loi n° 86-19,
LEGIARTI000006581026) : l'article ne parle plus que de la réversion, et
l'article 1122-1 (LEGIARTI000006581029) donne au conjoint la retraite
forfaitaire « dans les conditions prévues au 1° du premier alinéa de
l'article 1121 », sans plus de condition de non-cumul.

Les valeurs attendues sont posées à la main depuis ce texte : avant 1986, le
forfait ne compte pas les trimestres de conjoint de qui touche une pension
d'un autre régime de base ; il compte ceux du chef, et ceux du conjoint
qu'aucun autre régime ne pensionne ; depuis, rien ne change. La loi n° 86-19
vaut pour les pensions prenant effet depuis le 1er janvier 1986, comme la
période qu'elle ouvre dans regimes/msa_non_salaries.yaml.
"""
from __future__ import annotations

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(naissance: int, age: float, salariee=(), conjointe=(), cheffe=(), mois=1,
              salaire=3_000.0) -> Carriere:
    lignes = [AnneeCarriere(annee=annee, revenu=salaire,
                            affiliation="salarie_prive_non_cadre") for annee in salariee]
    lignes += [AnneeCarriere(annee=annee, revenu=10_000.0,
                             affiliation="collaborateur_agricole") for annee in conjointe]
    lignes += [AnneeCarriere(annee=annee, revenu=10_000.0,
                             affiliation="exploitant_agricole") for annee in cheffe]
    return Carriere(annee_naissance=naissance, mois_naissance=mois, jour_naissance=15,
                    sexe="F", age_liquidation=age, lignes=lignes)


def _agricole(simulateur, carriere):
    return next((p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                 if p.regime == "msa_non_salaries"), None)


def test_avant_1986_la_conjointe_pensionnee_ailleurs_n_a_pas_le_forfait(simulateur):
    """Née en 1918, salariée de 1936 à 1949, conjointe de 1952 à 1982, partie
    à 65 ans en 1983 : sa pension du régime général lui ôte la retraite
    forfaitaire de conjoint, et rien d'autre ne lui en revient."""
    pension = _agricole(simulateur, _carriere(1918, 65.0, salariee=range(1936, 1950),
                                              conjointe=range(1952, 1983)))
    assert pension is None or pension.montant == 0.0, pension
    if pension is not None:
        assert "art. 1122" in pension.detail, pension.detail


def test_avant_1986_la_conjointe_sans_autre_pension_garde_le_forfait(simulateur):
    """La même, sans années de salariée : ses 124 trimestres passent les
    vingt-cinq années de l'article 1121 (1980), le forfait est entier."""
    pension = _agricole(simulateur, _carriere(1918, 65.0, conjointe=range(1952, 1983)))
    assert "forfait 1,722.67 € (100/100)" in pension.detail, pension.detail
    assert "art. 1122" not in pension.detail, pension.detail


def test_avant_1986_les_annees_de_cheffe_gardent_le_forfait(simulateur):
    """Salariée de 1936 à 1949, conjointe de 1952 à 1969, cheffe de 1970 à
    1982 : le forfait compte ses 52 trimestres de cheffe, et eux seuls, sur
    les cent de l'article 1121 (1980) : 52 centièmes du forfait entier,
    l'AVTS de février 1983, 1 722,674 € (non arrondi), 895,79 €."""
    pension = _agricole(simulateur, _carriere(1918, 65.0, salariee=range(1936, 1950),
                                              conjointe=range(1952, 1970),
                                              cheffe=range(1970, 1983)))
    assert "forfait 895.79 € (52/100)" in pension.detail, pension.detail
    assert "72 trimestres de conjoint" in pension.detail, pension.detail


def test_depuis_1986_la_conjointe_cumule(simulateur):
    """Née en 1925, salariée de 1943 à 1949, conjointe de 1952 à 1989, partie
    en 1990 : la loi n° 86-19 a levé la condition, le forfait est entier."""
    pension = _agricole(simulateur, _carriere(1925, 65.0, salariee=range(1943, 1950),
                                              conjointe=range(1952, 1990)))
    assert "forfait 2,256.25 € (150/150)" in pension.detail, pension.detail


def test_des_trimestres_sans_pension_ailleurs_gardent_le_forfait(simulateur):
    """Une année salariée en 1936, à 50 €, qui ne lui vaut aucune pension :
    elle n'est « bénéficiaire » d'aucun avantage, et garde son forfait."""
    carriere = _carriere(1918, 65.0, salariee=[1936], conjointe=range(1952, 1983), salaire=50.0)
    autres = [p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
              if p.regime != "msa_non_salaries" and p.montant > 0]
    assert autres == []
    assert "forfait 1,722.67 € (100/100)" in _agricole(simulateur, carriere).detail


def test_une_pension_de_janvier_1986_suit_la_loi_nouvelle(simulateur):
    """Née en décembre 1921, partie à 64 ans, le 1er janvier 1986 : un départ
    que seule la loi n° 86-19 ouvre, et qui en suit la règle du cumul."""
    pension = _agricole(simulateur, _carriere(1921, 64.0, salariee=range(1939, 1950),
                                              conjointe=range(1952, 1986), mois=12))
    assert "art. 1122" not in pension.detail, pension.detail
    assert pension.montant > 0
