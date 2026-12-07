"""Les clercs de notaires partis avant le 1er août 1970 : leurs anciennes règles.

Lues au fac-similé du Journal officiel (dossier du projet, `fac-similes-jo`) :

- décret du 30 juin 1939 (JO du 2 juillet 1939), article 24 : « La pension est
  égale à autant de soixante-cinquièmes du salaire annuel moyen résultant des
  cotisations versées après l'âge de trente ans que l'assuré compte d'années
  d'assurance » ; au-delà de trente années, « un cent trentième dudit salaire
  moyen par année d'assurance au-dessus de trente années, sans pouvoir dépasser
  55 p. 100 » ;
- décret n° 51-721 du 8 juin 1951 (JO du 9 juin 1951, en vigueur le 1er juillet,
  article 48), article 22 : « autant de soixantièmes du salaire annuel de base
  [...] que l'assuré compte d'années d'assurance » ; au-delà de trente années,
  « un cent-vingtième [...] sans pouvoir dépasser 60 p. 100 » ; le salaire de
  base, « le salaire annuel moyen réellement perçu par l'assuré au cours des dix
  dernières années d'assurances accomplies avant l'âge de soixante ans », « compté
  que pour moitié pour la part excédant deux fois le plafond » ;
- décret n° 54-1140 du 7 novembre 1954 (JO du 19 novembre 1954), qui remplace le
  § 4 : « au cours des dix meilleures années consécutives d'assurance », pour
  moitié au-delà de « trois fois le plafond », sans borne haute.

Le modèle servait, depuis 1937, les cinquantièmes jusqu'à 75 % du décret
n° 77-44, sur les dix meilleures années, non consécutives, revalorisées,
écrêtées de trois à sept plafonds.

Les assurés sont nés le 15 janvier, clercs du 1er janvier de la première année
au 31 décembre de la dernière, et partent à soixante ans : la pension prend
effet en février. Les salaires sont nominaux (« réellement perçus »), en euros.
Les valeurs attendues sont posées à la main depuis les textes.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import Parametres
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

from facade import Carriere, Simulateur

CLERC = "clerc_de_notaire"


@pytest.fixture(scope="module")
def simulateur():
    return Simulateur(Parametres())


def _pension(simulateur, naissance, debut, fin, salaires):
    carriere = Carriere(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=60.0, identifiant=f"clerc {naissance}",
        lignes=[AnneeCarriere(annee=an, revenu=salaires(an), trimestres_valides=4,
                              affiliation=CLERC)
                for an in range(debut, fin + 1)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return next(p for p in resultat.pensions_par_regime if p.regime == "crpcen")


def test_de_1939_a_1951_des_soixante_cinquiemes_du_salaire_moyen(simulateur):
    """Né en 1882, clerc de 1937 à 1941, parti en février 1942 : cinq années,
    5/65 du salaire annuel moyen de toute sa carrière au régime (il a plus de
    trente ans depuis 1937), (200 + 220 + 240 + 260 + 280) / 5 = 240 €, soit
    18,46 € par an. Le modèle servait 5/50 × 75 % des dix meilleures années
    revalorisées."""
    pension = _pension(simulateur, 1882, 1937, 1941, lambda an: 200.0 + 20 * (an - 1937))
    assert pension.montant == pytest.approx(5 / 65 * 240.0, abs=0.01)


def test_de_1951_a_1954_les_dix_dernieres_annees_avant_soixante_ans(simulateur):
    """Né en 1892, clerc de 1937 à 1951, parti en février 1952 : quinze années,
    15/60. Payé 40 € de 1937 à 1941, 100 € de 1942 à 1950 et 20 € en 1951, sous
    deux plafonds chaque année : les dix dernières années, 1942 à 1951, font
    (9 × 100 + 20) / 10 = 92 €, et non les 94 € des dix meilleures (1941 à
    1950). Pension 15/60 × 92 = 23 €."""
    salaires = {1951: 20.0}
    pension = _pension(simulateur, 1892, 1937, 1951,
                       lambda an: salaires.get(an, 40.0 if an <= 1941 else 100.0))
    assert pension.montant == pytest.approx(15 / 60 * 92.0, abs=0.01)


def test_de_1954_a_1970_un_cent_vingtieme_au_dela_de_trente_annees(simulateur):
    """Né en 1910, clerc de 1937 à 1969, parti en février 1970 : trente-trois
    années, 30/60 + 3/120 = 52,5 % (le modèle servait 132/150 × 75 % = 66 %).
    Payé 500 € avant 1960, 1 000 € ensuite, sous trois plafonds : les dix
    meilleures années consécutives, 1960 à 1969, font 1 000 €. Pension 525 €."""
    pension = _pension(simulateur, 1910, 1937, 1969,
                       lambda an: 500.0 if an < 1960 else 1_000.0)
    assert pension.montant == pytest.approx(0.525 * 1_000.0, abs=0.01)


def test_de_1954_a_1970_les_dix_meilleures_annees_consecutives(simulateur):
    """Le même clerc, payé 500 € de 1937 à 1954, 1 500 € de 1955 à 1959 et de
    1965 à 1969, 600 € de 1960 à 1964 : toute suite de dix années qui touche
    les cinq de 600 € fait (5 × 1 500 + 5 × 600) / 10 = 1 050 €, celle de 1950
    à 1959, 1 000 € ; les dix meilleures non consécutives auraient fait
    1 500 €. Pension 52,5 % × 1 050 = 551,25 €."""
    pension = _pension(simulateur, 1910, 1937, 1969,
                       lambda an: 500.0 if an < 1955 else (600.0 if 1960 <= an <= 1964
                                                           else 1_500.0))
    assert pension.montant == pytest.approx(0.525 * 1_050.0, abs=0.01)


def test_de_1954_a_1970_pour_moitie_au_dela_de_trois_plafonds_sans_borne(simulateur):
    """Le même clerc, payé 20 000 € de 1960 à 1969, plus de sept plafonds en
    1969 (7 × 2 488 = 17 416 €) : chaque année compte trois plafonds, puis la
    moitié du reste, sans la borne de sept plafonds que le décret n° 70-654
    pose en 1970. Les plafonds de 1960 à 1969 font en moyenne 1 768,30 € :
    salaire de base 20 000 / 2 + 1,5 × 1 768,30 = 12 652,45 €, pension
    52,5 % de ce salaire, 6 642,54 €."""
    pension = _pension(simulateur, 1910, 1937, 1969,
                       lambda an: 500.0 if an < 1960 else 20_000.0)
    assert pension.montant == pytest.approx(0.525 * 12_652.45, abs=0.01)
