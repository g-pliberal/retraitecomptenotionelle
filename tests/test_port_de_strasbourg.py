"""Le régime du port autonome de Strasbourg, au dernier texte officiel qui le décrit.

Son règlement est un acte de l'établissement, que le Journal officiel ne porte pas.
L'étude d'impact du projet de loi n° 2623, déposée à l'Assemblée nationale le
24 janvier 2020, le cite : elle dit quand le statut a cessé d'admettre de nouveaux
agents, ce qu'ils paient, et combien ils sont
(https://www.assemblee-nationale.fr/dyn/15/textes/l15b2623_etude-impact.pdf). La
fiche fermait le régime un an trop tard, d'après une phrase du port, et prêtait à
ses agents, depuis 1930, une retenue de 10,85 % que rien ne sourçait.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.affiliations import Affiliations
from retraite_notionnelle.donnees.caisses_du_site import bulles
from retraite_notionnelle.donnees.regimes import CatalogueRegimes, charger_inventaire

STATUT = "agent_port_strasbourg"


@pytest.fixture(scope="module")
def fiche() -> dict:
    return next(b for b in bulles(RACINE_DONNEES).values() if b["regime"] == "port_strasbourg")


def test_le_port_ne_recrute_plus_au_statut_depuis_le_1er_janvier_2015():
    """P. 881 : « il n'est plus possible de recruter des agents sous ce statut depuis le
    1er janvier 2015. Depuis cette date, il n'y a donc plus de nouveaux affiliés au
    régime spécial. »"""
    affiliations = Affiliations(RACINE_DONNEES)
    assert set(affiliations.regimes(STATUT, 2026, DateMois(2014, 12))) == {"port_strasbourg"}
    assert set(affiliations.regimes(STATUT, 2026, DateMois(2015, 1))) == {
        "regime_general", "ircantec"}
    ligne = next(l for l in charger_inventaire(RACINE_DONNEES) if l.code == "port_strasbourg")
    assert ligne.fermeture == 2015


@pytest.mark.parametrize("annee, taux", [
    # Les agents embauchés avant 1984 ne paient que les hausses des années 2010 :
    # 0,84 % en 2018 et 2,73 % en 2025 (p. 407 et 409), soit 0,30 + 2 × 0,27 et
    # 0,30 + 9 × 0,27. Avant elles, ils ne payaient rien.
    (1960, 0.0), (1983, 0.0),
    # Les autres paient 7,85 points de plus, en 2018 (8,69 − 0,84) comme en 2025
    # (10,58 − 2,73) : la retenue des fonctionnaires d'avant 2011, dont les marches
    # sont 7 % en 1984, 8,9 % en 1989 et 7,85 % depuis 1991.
    (1984, 0.07), (1990, 0.089), (1992, 0.0785), (2013, 0.0785),
    # Le port est à 0,10 point de la SNCF aux deux années lues ; elle retenait 8,15 %
    # en 2015, 8,20 % en 2016 et 8,52 % en 2017 (décret n° 2007-1056, article 2, VI).
    (2015, 0.0805), (2016, 0.0810), (2017, 0.0842),
    # P. 409, « Synthèse des taux de cotisations […] en 2018 » : « 8,69 % (salariés
    # embauchés après 1984) ».
    (2018, 0.0869),
    # P. 407 : « Pour les salariés embauchés après 1984, le taux atteindra 10,58 % en
    # 2025. » Sept marches égales de 2018 à 2025 : 0,27 point par an.
    (2019, 0.0896), (2024, 0.1031), (2025, 0.1058), (2026, 0.1058),
])
def test_la_retenue_des_agents_du_port_suit_celle_des_fonctionnaires_puis_de_la_sncf(annee, taux):
    periodes = CatalogueRegimes(RACINE_DONNEES)["port_strasbourg"].de_l_annee(annee)
    assert [p.taux_cotisation_retraite for p in periodes] == [pytest.approx(taux)]


def test_la_fiche_du_port_compte_138_cotisants_et_213_pensions(fiche):
    """P. 881 : « En 2019, on dénombre 138 cotisants au régime pour 213 pensions servies
    (dont 123 pensions directes). » P. 160 : le port verse « une contribution
    d'équilibre »."""
    assert "138" in fiche["fait"] and "213 pensions" in fiche["fait"]
    assert "2015" in fiche["fait"] and "2016" not in fiche["fait"] + fiche["pour"] + fiche["droits"]
    assert "contribution d'équilibre" in fiche["argent"]
