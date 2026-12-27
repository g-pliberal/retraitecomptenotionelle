"""Le minimum garanti de la Banque de France suit la réforme de 2012, lue au
règlement annexé au décret n° 2007-262 et au décret n° 2012-701.

Jusqu'au décret n° 2012-701 du 7 mai 2012, l'article 34 du règlement servait
le minimum « aux fins de liquidation de la pension », sans condition, et le c,
un quinzième par année, sous quinze ans (LEGIARTI000020085558). Son article 27
récrit l'article 34 comme L. 17 du code des pensions : le minimum n'est dû
qu'à la durée du pourcentage maximum, à l'âge où s'annule la décote, ou à
l'invalidité ; sous quinze ans, hors invalidité, le d rapporte le montant du a
à la durée de l'article 31 (LEGIARTI000026140060). Son article 38 ajoute au
III de l'article 72 la minoration de cet âge : neuf trimestres pour qui
atteint l'âge d'ouverture en 2016, sept, cinq, trois et un jusqu'en 2020.

L'article 41, IV, du décret n° 2012-701 fait valoir les deux « aux pensions
prenant effet à compter du 1er janvier 2016 » ; l'agent qui avait atteint
avant cette date l'âge de liquidation de l'ancien article 26, a — soixante
ans, cinquante-cinq dans les emplois classés — garde l'ancien article 34.

Le dépôt appliquait à la Banque la date de la fonction publique, 2011, sans
la minoration ni le d (action 191, écart A5 du 4 décembre 2026). Les âges
attendus sont posés à la main : la limite d'âge du premier semestre 1956,
65 ans et 3 mois (fiche `limite_age_banque_de_france`), moins sept
trimestres (article 70), donne 63 ans et demi ; minorée de neuf trimestres,
61 ans et 3 mois.

Le minimum compte des « années de services effectifs » (article 34). Les années
des enfants, bonifications de l'article 12, n'y entrent que « dans la limite de :
- 5 ans de bonification en 2007 ; - 4 ans de bonification en 2008 ; - 3 ans de
bonification en 2009 ; - 2 ans de bonification en 2010 ; - 1 an de bonification en
2011 » (article 71, II, dans les rédactions de 2007 et de 2009). Le dépôt les y
comptait toutes, à toute date. Son barème reste celui de la fonction publique, que
ces tests lisent au modèle : ils ne tiennent que la durée comptée.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _pension(simulateur: Simulateur, naissance: int, mois: int, entree: float,
             liquidation: float, salaire: float = 0.4):
    """Une carrière privée, puis la Banque de France jusqu'au départ. L'agent
    naît le 15 de son mois, que chaque cas dit entier : ses dates d'effet en
    dépendent."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=mois, jour_naissance=15,
        metiers=[Metier("salarie_prive_non_cadre", 22.0, 0.3),
                 Metier("agent_banque_de_france", entree, salaire)],
        age_liquidation=liquidation, macro=simulateur.macro, part_primes=0.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return resultat, {p.regime: p for p in resultat.pensions_par_regime}[
        "banque_de_france"]


def _services(pension) -> int:
    """Les trimestres de services que la pension rémunère, lus à son détail :
    leur décompte n'est pas l'objet de ces tests."""
    return int(re.search(r"× (\d+)/\d+", pension.detail).group(1))


@pytest.mark.parametrize("liquidation", [61.25, 62.5, 63.0])
def test_l_age_du_minimum_est_minore_de_neuf_trimestres_en_2016(
        simulateur, liquidation):
    """Né en février 1956, l'agent ouvre son droit à 60 ans et 3 mois (article
    72, I, 1°, b), en mai 2016 : l'âge qui lui ouvre le minimum sans la durée
    est 63 ans et demi moins neuf trimestres, 61 ans et 3 mois. Parti à cet
    âge ou après, avec une décote, il reçoit le minimum."""
    resultat, pension = _pension(simulateur, 1956, 2, 45.0, liquidation)
    assert resultat.taux_liquidation < 0.75, "la pension doit porter une décote"
    assert "porté au minimum garanti" in pension.detail


def test_avant_l_age_minore_le_minimum_reste_ferme(simulateur):
    """Le même, parti à 61 ans, un trimestre avant l'âge minoré."""
    _, pension = _pension(simulateur, 1956, 2, 45.0, 61.0)
    assert "porté au minimum garanti" not in pension.detail


@pytest.mark.parametrize("naissance, mois, liquidation", [
    # Pension de juillet 2015 : l'article 34 de 2012 ne vaut pas encore.
    (1953, 6, 62.0),
    # Soixante ans en juin 2015, avant le 1er janvier 2016 : l'agent garde
    # l'ancien article 34 pour sa pension de juillet 2017 (article 41, IV).
    (1955, 6, 62.0),
])
def test_l_ancien_article_34_sert_le_minimum_sans_condition(
        simulateur, naissance, mois, liquidation):
    resultat, pension = _pension(simulateur, naissance, mois, 45.0, liquidation)
    assert resultat.taux_liquidation < 0.75, "la pension doit porter une décote"
    assert "porté au minimum garanti" in pension.detail


def test_sous_quinze_ans_le_nouveau_droit_sert_le_d(simulateur):
    """Né en mars 1962, entré à 54 ans, parti à 66 ans et 9 mois, à l'âge où
    s'annule sa décote (67 ans moins un trimestre), avec moins de quinze ans
    de services. Le d lui sert la référence × services/168, 168 trimestres
    étant la durée de l'article 31 de sa génération (article 69, III) ; le c
    lui aurait servi services/60 × 57,5 %, 1,6 fois plus. La référence est
    celle de la fonction publique : depuis le 1er septembre 2023, le a de
    l'article 34 est le SMIC net (décret n° 2023-693), que le modèle ne porte
    pas encore (approximation déclarée par la fiche) ; le test tient la
    seule forme du d."""
    _, pension = _pension(simulateur, 1962, 3, 54.0, 66.75, salaire=0.2)
    reference = simulateur.scenario_actuel.minimum_garanti.reference(2029)[0]
    services = _services(pension)
    assert services < 60
    assert "porté au minimum garanti" in pension.detail
    assert pension.montant == pytest.approx(reference * services / 168, rel=1e-6)


def test_sous_quinze_ans_l_ancien_droit_garde_le_c(simulateur):
    """Né en juin 1955, entré à 50 ans, parti à 62 ans, en juillet 2017 :
    l'ancien article 34, c, un quinzième de 57,5 % de la référence par
    année de services effectifs."""
    _, pension = _pension(simulateur, 1955, 6, 50.0, 62.0)
    reference = simulateur.scenario_actuel.minimum_garanti.reference(2017)[0]
    services = _services(pension)
    assert services < 60
    assert "porté au minimum garanti" in pension.detail
    assert pension.montant == pytest.approx(reference * 0.575 * services / 60, rel=1e-6)


def _mere(simulateur: Simulateur, naissance: int, entree: int, depart: int,
          enfants: tuple[str, ...], salaire: float = 0.2, quotite: float | None = None):
    """Née le 1er janvier, au privé depuis ses dix-huit ans, à la Banque de France
    du 1er janvier de ses ``entree`` ans au 1er janvier de ses ``depart`` ans, à la
    ``quotite`` d'un temps plein."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=1, sexe="F",
        metiers=[Metier("salarie_prive_non_cadre", 18, 0.3),
                 Metier("agent_banque_de_france", entree, salaire)],
        age_liquidation=depart, macro=simulateur.macro, part_primes=0.0,
        nombre_enfants=len(enfants), naissances_enfants=enfants,
        temps_partiel=quotite and dict.fromkeys(
            range(naissance + entree, naissance + depart), quotite))
    pension = {p.regime: p for p in simulateur.scenario_actuel.calculer(
        carriere).pensions_par_regime}["banque_de_france"]
    assert "porté au minimum garanti" in pension.detail, pension.detail
    return pension


@pytest.mark.parametrize("naissance, entree, annees", [(1961, 41, 22), (1965, 34, 30)])
def test_les_annees_des_enfants_n_entrent_pas_au_minimum(
        simulateur, naissance, entree, annees):
    """Deux enfants nés en mars 2005 et en mars 2006 bonifient la pension de deux ans
    (article 12), pas son minimum : vingt-deux années de services effectifs, en janvier
    2024, en donnent 57,5 % et sept fois 2,5 points, 75 % ; trente, en janvier 2029,
    95 %. Le modèle en servait 80 et 96 %."""
    depart = entree + annees
    pension = _mere(simulateur, naissance, entree, depart, ("2005-03-01", "2006-03-01"),
                    salaire=0.35)
    reference = simulateur.scenario_actuel.minimum_garanti.reference(naissance + depart)[0]
    part = 0.575 + 0.025 * (annees - 15)
    assert pension.montant == pytest.approx(reference * part, rel=1e-6)


@pytest.mark.parametrize("annee, bonifications", [
    (2008, 4), (2009, 3), (2010, 2), (2011, 1), (2012, 0)])
def test_jusqu_en_2011_le_minimum_compte_des_bonifications_bornees(
        simulateur, annee, bonifications):
    """Dix-neuf années de services et six enfants, un chaque mois de mars à compter de
    l'année qui suit l'entrée : le b compte les bonifications dans la limite de l'année
    (article 71, II), et plus aucune en 2012."""
    entree = annee - 19
    pension = _mere(simulateur, annee - 60, 41, 60,
                    tuple(f"{entree + rang}-03-01" for rang in range(1, 7)))
    attendu, _ = simulateur.scenario_actuel.minimum_garanti.montant(
        annee, 4 * (19 + bonifications))
    assert pension.montant == pytest.approx(attendu, rel=1e-6)


@pytest.mark.parametrize("entree, comptes", [(35, 50), (31, 58), (29, 62 + 8)])
def test_a_mi_temps_les_annees_des_enfants_n_entrent_qu_au_b(
        simulateur, entree, comptes):
    """Née en janvier 1950, à mi-temps à la Banque jusqu'en janvier 2010, deux enfants.
    Vingt-cinq ans comptent « pour la totalité de leur durée » au droit à pension
    (article 8), et pour douze ans et demi au minimum (article 34), qui sert le c, « par
    année de services effectifs ». Les bonifications n'entrent qu'au b (article 71, II), et
    n'y mènent pas : à quatorze ans et demi de services, c'est encore le c (Conseil d'État,
    28 février 2007, n° 288769, sur la même phrase de la loi n° 2003-775). Entrée deux ans
    plus tôt, elle a quinze ans et demi de services, et le b les compte."""
    pension = _mere(simulateur, 1950, entree, 60, ("1987-03-01", "1989-03-01"),
                    quotite=0.5)
    attendu, _ = simulateur.scenario_actuel.minimum_garanti.montant(2010, comptes)
    assert pension.montant == pytest.approx(attendu, rel=1e-6)
