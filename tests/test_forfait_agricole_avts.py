"""La retraite forfaitaire agricole entière vaut l'allocation aux vieux
travailleurs salariés (AVTS) de la date d'effet jusqu'au 9 août 2014, puis
l'AVTS du 1er janvier 2014 revalorisée comme les pensions (action 131).

Code rural (ancien), article 1121, de 1980 à 2000 : « [...] retraite
forfaitaire dont le montant maximal [...] est égal à celui que fixe
l'article 1116 [...] pour l'allocation de vieillesse »
(LEGIARTI000006581008 à LEGIARTI000006581012) ; article 1116 : « Le
montant de l'allocation vieillesse est égal à celui de l'allocation aux
vieux travailleurs salariés » (LEGIARTI000006580998). Code rural (nouveau),
L. 732-24, du 22 juin 2000 au 9 août 2014 : « Une pension de retraite
forfaitaire dont le montant maximal [...] est égal à celui de l'allocation
aux vieux travailleurs salariés » (LEGIARTI000006585541 à
LEGIARTI000006585544) ; depuis le 10 août 2014 : « égal à celui de
l'allocation aux vieux travailleurs salariés au 1er janvier 2014 et est
revalorisé dans les conditions prévues à l'article L. 161-23-1 du code de
la sécurité sociale » (LEGIARTI000029354474, LEGIARTI000031688341).

Les valeurs attendues sont posées à la main depuis la série de l'AVTS
(`data/reference/legislation/pension_minimum_avant_1983.csv`, décrets
certifiés jusqu'en 2003) et les coefficients de revalorisation des pensions :
3 359,80 € au 1er janvier 2014, × 1,001 (octobre 2015) × 1,008 (octobre
2017) = 3 390,07 € en juillet 2018 ; jusqu'au 1er janvier 2025, × 1,003,
1,003, 1,004, 1,011, 1,04, 1,008, 1,053, 1,022 = 3 905,42 €, quand D. 732-62
écrit 3 905,37 €.
"""
from __future__ import annotations

import re

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _forfait(simulateur, naissance: int, mois: int, age: float, cheffe) -> tuple[float, str]:
    lignes = [AnneeCarriere(annee=annee, revenu=10_000.0, affiliation="exploitant_agricole")
              for annee in cheffe]
    carriere = Carriere(annee_naissance=naissance, mois_naissance=mois, jour_naissance=15,
                        sexe="F", age_liquidation=age, lignes=lignes)
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "msa_non_salaries")
    lu = re.search(r"forfait ([\d,]+\.\d\d) € \((\d+/\d+)\)", pension.detail)
    assert lu, pension.detail
    return float(lu.group(1).replace(",", "")), lu.group(2)


def test_en_juillet_1983_le_forfait_entier_est_l_avts_du_decret_83_551(simulateur):
    """Née en juin 1918, cheffe de 1955 à 1982, partie à 65 ans : effet au
    1er juillet 1983, AVTS de 11 750 F (décret n° 83-551), 1 791,28 €."""
    assert _forfait(simulateur, 1918, 6, 65.0, range(1955, 1983)) == (1791.28, "100/100")


def test_en_juillet_1983_vingt_annees_donnent_les_quatre_cinquiemes_de_l_avts(simulateur):
    montant, prorata = _forfait(simulateur, 1918, 6, 65.0, range(1963, 1983))
    assert prorata == "80/100"
    assert montant == pytest.approx(1791.28 * 0.8, abs=0.01)


def test_en_juillet_1995_le_forfait_entier_est_l_avts_du_decret_95_864(simulateur):
    """Née en juin 1935, partie à 60 ans : effet au 1er juillet 1995."""
    assert _forfait(simulateur, 1935, 6, 60.0, range(1955, 1995))[0] == pytest.approx(
        2532.18, abs=0.01)


def test_en_juillet_2014_l_avts_du_jour_en_septembre_celle_du_1er_janvier(simulateur):
    """Effet au 1er juillet 2014 : L. 732-24 renvoie encore à l'AVTS du jour,
    3 379,95 € depuis avril. Effet au 1er septembre 2014 : à l'AVTS du
    1er janvier 2014, 3 359,80 €, qu'aucune revalorisation n'a encore
    portée."""
    assert _forfait(simulateur, 1949, 6, 65.0, range(1970, 2014))[0] == pytest.approx(
        3379.95, abs=0.01)
    assert _forfait(simulateur, 1949, 8, 65.0, range(1970, 2014))[0] == pytest.approx(
        3359.80, abs=0.01)


def test_en_juillet_2018_l_avts_de_2014_revalorisee_comme_les_pensions(simulateur):
    assert _forfait(simulateur, 1956, 6, 62.0, range(1974, 2018))[0] == pytest.approx(
        3390.07, abs=0.01)


def test_en_juillet_2025_le_forfait_rejoint_celui_de_d_732_62(simulateur):
    """3 905,37 € au 1er janvier 2025 (D. 732-62) : la revalorisation au taux
    général, celui de 2020 compris (0,3 %), le retrouve au centime d'arrondi
    près."""
    assert _forfait(simulateur, 1960, 6, 65.0, range(1980, 2025))[0] == pytest.approx(
        3905.37, abs=0.10)


def test_en_juillet_2026_le_forfait_de_d_732_62_revalorise_comme_les_pensions(simulateur):
    """D. 732-62 depuis 2026 (LEGIARTI000053352584, décret n° 2025-1410) :
    « 3 905,37 euros annuel au 1er janvier 2025. Il est revalorisé dans les
    conditions prévues à l'article L. 161-23-1 » ; × 1,009 au 1er janvier
    2026 (circulaire Cnav 2025/29) = 3 940,52 €, et non 3 905,37 € ramenés
    aux prix (3 973,72 €). Née en juin 1961, cheffe de 1981 à 2015, partie à
    65 ans : 140 trimestres d'avant 2016 sur 168, 3 940,52 × 140 / 168 =
    3 283,77 €."""
    montant, prorata = _forfait(simulateur, 1961, 6, 65.0, range(1981, 2016))
    assert prorata == "140/168"
    assert montant == pytest.approx(3283.77, abs=0.01)


def test_au_dela_de_la_derniere_revalorisation_parue_le_forfait_suit_les_prix(simulateur):
    """Effet en juillet 2027 : la revalorisation de 2027 n'a pas paru ; le
    forfait de 2026, 3 940,52 €, suit les prix projetés de 2026 à 2027,
    comme L. 161-23-1 les fait suivre aux pensions."""
    prix = simulateur.scenario_actuel.macro.coefficient_prix(2026, 2027)
    montant, prorata = _forfait(simulateur, 1962, 6, 65.0, range(1981, 2016))
    assert prorata == "140/169"
    assert montant == pytest.approx(3940.52 * prix * 140 / 169, abs=0.01)
