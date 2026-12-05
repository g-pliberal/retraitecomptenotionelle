"""Le taux d'appel des cotisations des navigants, exercice par exercice (fiche
``crpn_cotisation``).

R. 426-6 et R. 426-7 du code de l'aviation civile, rédaction du 1er janvier 2012,
puis D. 6527-12 et D. 6527-13 du code des transports : 7,668 % pour l'affilié et
13,632 % pour l'employeur. R. 426-8, rédaction de 2012, puis D. 6527-14 : appelés
à « 101 % pour l'exercice 2012 ; 2° 102 % pour l'exercice 2013 ; 3° 103 % pour
l'exercice 2014 ; 4° 104 % pour l'exercice 2015 ; 5° 105 % à compter de
l'exercice 2016 », relevés ensuite selon le fonds, sans dépasser 110 % ; la caisse
a appelé « 110 % en 2023 contre 109,5 % en 2022 » (rapport de gestion de
l'exercice 2023). R. 426-8, rédaction du décret n° 2021-570, puis D. 6527-15 :
« A compter de l'exercice 2024, le taux d'appel est fixé à 111 % ». « Les taux de
cotisation obtenus, après application du taux d'appel, sont arrondis à deux
décimales, au centième le plus proche » (R. 426-8) ; la caisse arrondit encore en
2026 : 8,51 % et 15,13 % (notice « Comment calculer vos cotisations 2026 »).

Chaque attendu est posé à la main : 7,668 × 1,095 = 8,39646, soit 8,40 ;
13,632 × 1,095 = 14,92704, soit 14,93 ; 23,33 % en 2022. Les taux de 2017 à 2021,
que le conseil fixe entre 105 % et 110 %, ne sont publiés dans rien de ce qui a
été lu. R. 426-8 ne les relève que d'un demi-point, plus un demi-point au choix du
conseil, d'une année sur l'autre, et ne les baisse jamais : les 109,5 % de 2022
en supposent au moins 108,5 % en 2021, 107,5 % en 2020, 106,5 % en 2019 et 105,5 %
en 2018. La fiche porte ces minimums, déclarés approchés, en attendant les
rapports de gestion de 2016 à 2022 et la réponse de la caisse.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import CatalogueRegimes

# Exercice : (part de l'affilié, part de l'employeur), en pour cent, arrondies.
TAUX_APPELES = {
    2012: (7.74, 13.77),   # 101 % : 7,74468 et 13,76832
    2013: (7.82, 13.90),   # 102 % : 7,82136 et 13,90464
    2014: (7.90, 14.04),   # 103 % : 7,89804 et 14,04096
    2015: (7.97, 14.18),   # 104 % : 7,97472 et 14,17728
    2016: (8.05, 14.31),   # 105 % : 8,0514 et 14,3136
    2017: (8.05, 14.31),   # 105 % au moins (109,5 % en 2022, cinq ans plus tard)
    2018: (8.09, 14.38),   # 105,5 % au moins : 8,08974 et 14,38176
    2019: (8.17, 14.52),   # 106,5 % au moins : 8,16642 et 14,51808
    2020: (8.24, 14.65),   # 107,5 % au moins : 8,2431 et 14,6544
    2021: (8.32, 14.79),   # 108,5 % au moins : 8,31978 et 14,79072
    2022: (8.40, 14.93),   # 109,5 % : 8,39646 et 14,92704
    2023: (8.43, 15.00),   # 110 % : 8,4348 et 14,9952
    **{annee: (8.51, 15.13) for annee in range(2024, 2028)},  # 111 % : 8,51148 et 15,13152
}


@pytest.fixture(scope="module")
def catalogue() -> CatalogueRegimes:
    return CatalogueRegimes(RACINE_DONNEES)


@pytest.mark.parametrize("code", ["crpnpac", "crpnpac_tranche_2"])
def test_chaque_exercice_est_appele_a_son_taux(catalogue, code):
    regime = catalogue[code]
    for annee, (affilie, employeur) in TAUX_APPELES.items():
        periode = regime.de_l_annee(annee)[0]
        assert periode.taux_cotisation_retraite == pytest.approx(
            (affilie + employeur) / 100, abs=1e-9), (code, annee)
        assert periode.taux_cotisation_salarie == pytest.approx(
            affilie / 100, abs=1e-5), (code, annee)
