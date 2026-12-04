"""La retraite forfaitaire agricole d'une pension prise de 1981 à 1985 est
entière à vingt-cinq années d'activité (action 131).

Code rural (ancien), article 1121, rédaction du 5 juillet 1980 au 8 janvier
1986 (LEGIARTI000006581008) : « 1° Une retraite forfaitaire dont le montant
maximal, attribué pour vingt-cinq années d'activité au moins, est égal à
celui que fixe l'article 1116 du présent code pour l'allocation de
vieillesse. Lorsque la durée d'activité a été inférieure à vingt-cinq ans,
le montant de la retraite est calculé proportionnellement à cette durée ».
Le décret n° 80-808, qui en fixe les conditions d'application, « s'applique
à compter du 1er janvier 1981 » (article 18, LEGIARTI000006769233). Depuis
la loi n° 86-19, la durée monte à trente-trois années et demie en 1986
(décret n° 80-808, article 1er, version du 14 mars 1986).

Les valeurs attendues sont posées à la main depuis ce texte : cent
trimestres donnent le forfait entier, quatre-vingts ses quatre cinquièmes.
"""
from __future__ import annotations

import re

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _forfait(simulateur, naissance: int, age: float, cheffe) -> tuple[float, str]:
    lignes = [AnneeCarriere(annee=annee, revenu=10_000.0, affiliation="exploitant_agricole")
              for annee in cheffe]
    carriere = Carriere(annee_naissance=naissance, mois_naissance=1, jour_naissance=15,
                        sexe="F", age_liquidation=age, lignes=lignes)
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "msa_non_salaries")
    lu = re.search(r"forfait ([\d,]+\.\d\d) € \((\d+/\d+)\)", pension.detail)
    assert lu, pension.detail
    return float(lu.group(1).replace(",", "")), lu.group(2)


def test_en_1983_vingt_huit_annees_donnent_le_forfait_entier(simulateur):
    """Née en 1918, cheffe de 1955 à 1982, partie à 65 ans en 1983 : 112
    trimestres, plus que les vingt-cinq années de l'article 1121."""
    assert _forfait(simulateur, 1918, 65.0, range(1955, 1983))[1] == "100/100"


def test_en_1983_vingt_annees_donnent_les_quatre_cinquiemes(simulateur):
    """La même, cheffe de 1963 à 1982 : vingt années, 80/100 du forfait
    entier de la même date."""
    entier, _ = _forfait(simulateur, 1918, 65.0, range(1955, 1983))
    partiel, prorata = _forfait(simulateur, 1918, 65.0, range(1963, 1983))
    assert prorata == "80/100"
    assert partiel == pytest.approx(entier * 0.8, abs=0.01)


def test_en_1986_la_duree_est_celle_de_la_loi_n_86_19(simulateur):
    """Née en 1921, cheffe de 1955 à 1985, partie à 65 ans en 1986 : trente
    et une années, sur les trente-trois et demie de 1986."""
    assert _forfait(simulateur, 1921, 65.0, range(1955, 1986))[1] == "124/134"
