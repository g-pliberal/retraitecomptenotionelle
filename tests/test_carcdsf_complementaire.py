"""La complémentaire de la CARCDSF au texte : les sages-femmes.

Préparé le 24 novembre 2026 hors du dépôt, intégré le 5 décembre (action 191).
Chaque valeur attendue vient du texte, jamais du code :

- la Caisse autonome de retraite des sages-femmes françaises (CARSAF) n'avait pas de
  régime complémentaire : le décret n° 2008-1423 du 19 décembre 2008 ne fait reprendre
  par la CARCDSF que sa retraite de base, son invalidité-décès et ses prestations
  complémentaires de vieillesse (article 2), et soumet les sages-femmes « à compter du
  1er janvier 2009 à l'ensemble des règles applicables au régime d'assurance vieillesse
  complémentaire » (article 1er) ;
- à leur affiliation, « 1,5 point par année civile complète d'exercice de l'activité
  libérale antérieure au 1er janvier 2009 dans la limite de 45 points » ; « cette
  disposition n'est pas applicable aux sages-femmes qui, au 1er janvier 2009, ont
  liquidé leur pension au titre du régime de base » (article 3).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.affiliations import Affiliations
from retraite_notionnelle.types_du_pont.carriere import Metier

import facade
from facade import Carriere, Simulateur, releve

REGIME = "carcdsf_complementaire"


def _regimes(statut: str, annee: int) -> list[str]:
    (periode,) = [p for p in Affiliations(RACINE_DONNEES).periodes(statut)
                  if p["debut"] <= annee and (p["fin"] is None or annee <= p["fin"])]
    return periode["regimes"]


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _gratuits(simulateur, metiers, naissance=1955, liquidation=67.0, **kwargs):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=metiers, age_liquidation=liquidation,
        macro=simulateur.macro, mois_naissance=1, **kwargs)
    droits = releve.construire(simulateur.scenario_actuel, carriere).droits
    return droits.gratuits.get(REGIME, (0.0, None))[0]


@pytest.mark.parametrize("annee, affiliee", [(1984, False), (2008, False), (2009, True), (2026, True)])
def test_la_sage_femme_n_entre_a_la_complementaire_qu_en_2009(annee, affiliee):
    # Décret n° 2008-1423, articles 1er et 2.
    regimes = _regimes("sage_femme", annee)
    assert (REGIME in regimes) is affiliee
    assert "cnavpl" in regimes


@pytest.mark.parametrize("annee, affilie", [(1954, False), (1955, True), (1978, True)])
def test_le_chirurgien_dentiste_cotise_depuis_1955(annee, affilie):
    # Décret n° 55-16 du 3 janvier 1955 ; « mise en route le 1er janvier 1955 ».
    regimes = _regimes("chirurgien_dentiste_ou_sage_femme", annee)
    assert (REGIME in regimes) is affilie


def test_un_point_et_demi_par_annee_complete_d_avant_2009(simulateur):
    # Née en janvier 1955, libérale de janvier 1985 à son départ : 24 années civiles
    # complètes avant 2009 (1985 à 2008), 36 points (article 3).
    assert _gratuits(simulateur, [Metier("sage_femme", 30.0, 0.7)]) == pytest.approx(36.0)


def test_quarante_cinq_points_au_plus(simulateur):
    # Libérale dès 1977, à 22 ans : 32 années complètes, 48 points, ramenés à 45.
    assert _gratuits(simulateur, [Metier("sage_femme", 22.0, 0.7)]) == pytest.approx(45.0)


def test_l_annee_d_installation_incomplete_ne_compte_pas(simulateur):
    # Installée le 1er juillet 1985 (30,5 ans) : 1985 n'est pas une année civile
    # complète ; 23 années, 34,5 points.
    assert _gratuits(simulateur, [Metier("sage_femme", 30.5, 0.7)]) == pytest.approx(34.5)


def test_rien_a_qui_a_quitte_le_liberal_avant_2009(simulateur):
    # Libérale de 1985 à 2004, puis salariée : jamais affiliée à la complémentaire.
    metiers = [Metier("sage_femme", 30.0, 0.7), Metier("salarie_prive_non_cadre", 50.0)]
    assert _gratuits(simulateur, metiers) == 0.0


def test_rien_au_chirurgien_dentiste(simulateur):
    # Les points d'intégration ne vont qu'aux sages-femmes (article 3).
    assert _gratuits(simulateur, [Metier("chirurgien_dentiste_ou_sage_femme", 26.0, 2.0)]) == 0.0


def _avantage(simulateur, metiers, naissance=1955, liquidation=67.0, **kwargs):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=metiers, age_liquidation=liquidation,
        macro=simulateur.macro, mois_naissance=1, **kwargs)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {a.code: a for a in resultat.avantages_appliques}.get("points_gratuits_rco")


def test_les_points_d_integration_se_paient_a_la_valeur_de_service(simulateur):
    # Partie en janvier 2022 : 36 points à 27,55 €, la valeur de service de 2022
    # (mémento 2022 de la caisse), 991,80 € par an.
    avantage = _avantage(simulateur, [Metier("sage_femme", 30.0, 0.7)])
    assert avantage is not None and avantage.montant == pytest.approx(36 * 27.55, rel=1e-3)
    assert "sages-femmes" in avantage.detail and "chef" not in avantage.detail


def test_rien_a_qui_a_liquide_sa_base_avant_2009(simulateur):
    # Article 3, seconde phrase : « Cette disposition n'est pas applicable aux
    # sages-femmes qui, au 1er janvier 2009, ont liquidé leur pension au titre du régime
    # de base. » Née en 1943, base liquidée à 64 ans (2007), libérale jusqu'en 2011.
    gratuits = _gratuits(simulateur, [Metier("sage_femme", 25.0, 0.7)], naissance=1943,
                         liquidation=68.0, demandes_de_pension={"cnavpl": 64.0})
    assert gratuits == 0.0
