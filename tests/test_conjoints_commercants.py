"""La cotisation additionnelle du régime des conjoints des commerçants, lue au JO.

Le décret n° 75-455 du 5 juin 1975 (JO du 11 juin 1975, p. 5797) ouvre le
régime « à compter du 1er janvier 1973 » (article 8) et fixe, article 4, II :

- a) « Pour chacune des années 1973 et 1974, la cotisation est fixée
  forfaitairement à 50 F » : un forfait, aucun taux ; 50 F / 6,55957 = 7,62 € ;
- b) « Pour chacune des années 1975 et 1976 […] 0,50 p. 100 des revenus […]
  qui n'excèdent pas le tiers du plafond […] ; 1,82 p. 100 de la part des
  revenus comprise entre le tiers et le montant dudit plafond ».

Le modèle prélevait, pour 1973 et 1974, les taux de 1985 projetés en arrière.
"""
from __future__ import annotations

import pytest

from retraite_notionnelle.remuneration import bloc_droit_en_vigueur
from facade import Simulateur

CODE = "organic_conjoints_batiment"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _composante(simulateur, annee: int):
    bloc = bloc_droit_en_vigueur(simulateur.catalogue, simulateur.affiliations,
                                 "commercant", annee, macro=simulateur.macro)
    return next(c for c in bloc.composantes if c.code == CODE)


@pytest.mark.parametrize("annee", [1973, 1974])
def test_1973_et_1974_un_forfait_de_50_francs_sans_taux(simulateur, annee):
    composante = _composante(simulateur, annee)
    assert composante.forfait_salarie == pytest.approx(50 / 6.55957, abs=0.005)
    assert sum(s.taux for s in composante.salarie) == 0.0


def test_1975_deux_tranches_a_0_50_et_1_82(simulateur):
    composante = _composante(simulateur, 1975)
    assert composante.forfait_salarie == 0.0
    assert sorted(round(s.taux, 4) for s in composante.salarie) == [0.005, 0.0182]
