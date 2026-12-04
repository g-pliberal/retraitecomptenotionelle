"""Les régimes des élus : ce que leurs règlements écrivent, et que le compte porte.

Chaque valeur attendue vient du texte, cité au-dessus du test, jamais du moteur.
Préparé le 23 novembre 2026 (fichiers du projet, ``regimes-des-elus/``),
adopté correction par correction.
"""
import pytest

from facade import Carriere, ConstructeurCompte, Simulateur
from retraite_notionnelle.config import PartCotisation
from retraite_notionnelle.types_du_pont.carriere import Metier


@pytest.fixture(scope="module")
def simulateur():
    return Simulateur()


def _cotisation_de_l_assemblee(s, carriere, annee, part):
    k = ConstructeurCompte(s.macro, s.catalogue, s.affiliations, s.indexation,
                           s.parametres.avec(part_cotisation=part))
    return dict(k.cotisation_annuelle(carriere, annee).par_regime)["assemblees_parlementaires"]


def test_la_subvention_de_l_assemblee_double_la_retenue_du_depute_au_compte(simulateur):
    # Règlement de la Caisse de pensions des députés, consolidé au 1er janvier 2018
    # (JO du 4 janvier 2018), article 2 : la caisse est alimentée « 1° par une
    # retenue » sur l'indemnité du député, et « 4° par la subvention inscrite dans
    # la Dotation égale au double des retenues opérées sur les indemnités des
    # députés ». L'effort contributif total est donc trois fois la retenue, dont le
    # député paie le tiers. Député de 2017 à 2022, né le 15 mars 1970 ; en 2021 la
    # retenue est de 10,85 % (arrêté des Questeurs).
    s = simulateur
    c = Carriere.depuis_parcours(
        annee_naissance=1970, mois_naissance=3, jour_naissance=15, sexe="H",
        age_liquidation=64.0, macro=s.macro,
        metiers=[Metier("salarie_prive_cadre", 23.0, 2.0), Metier("parlementaire", 47.0, 2.5),
                 Metier("salarie_prive_cadre", 52.0, 2.0)])
    retenue = _cotisation_de_l_assemblee(s, c, 2021, PartCotisation.SALARIALE)
    totale = _cotisation_de_l_assemblee(s, c, 2021, PartCotisation.TOTALE)
    assert retenue > 0
    assert totale == pytest.approx(3 * retenue, rel=1e-3)
