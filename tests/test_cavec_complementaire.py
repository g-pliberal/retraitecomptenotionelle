"""La complémentaire des experts-comptables (CAVEC) : le report après 65 ans et les débutants.

LE REPORT. Les statuts ne majorent pas toujours toute la pension de qui la prend après 65 ans :

- arrêté du 22 février 2008, article 3.14 (JORFARTI000018197778) : « Le compte de points de
  l'assuré qui diffère la liquidation de la retraite au-delà du 65e anniversaire est majoré de
  1,25 % par trimestre plein de prorogation dans la limite de 25 %. La majoration s'applique au
  compte de points arrêté au 31 décembre de l'année du 65e anniversaire. Les points provenant
  des cotisations versées pendant cette période de prorogation ne bénéficient pas de cette
  majoration » ;
- arrêté du 9 février 2012 (JORFARTI000025395367), en vigueur le 24 février 2012 : « les mots :
  « au 31 décembre de l'année » sont remplacés par les mots : « à la fin du trimestre » » ;
- arrêté du 20 août 2018, article 13 (JORFARTI000037363871), en vigueur le 5 septembre 2018 :
  « une majoration de 0,75 % par trimestre plein de prorogation au-delà de cet âge, dans la
  limite maximale de 15 % », sans compte arrêté ; 1,25 % et 25 % depuis le 7 juillet 2025.

LES DÉBUTANTS. « 1ère année d'activité salariée ou non salariée, avant 30 ans : exonération —
Pas de points » (CNAVPL, document n° 11 de la séance du Conseil d'orientation des retraites du
8 avril 2009, annexe 3) : ce que permettait l'article 4 du décret n° 53-506
(LEGIARTI000006770092), depuis le 31 décembre 1956. Les statuts de 2008 n'exonèrent plus que
l'incapacité et l'invalidité (article 3.8) : la ligne décrit donc ceux d'avant. SUPPOSÉ : que
cette année fasse quatre trimestres civils, comme la caisse l'écrit de la Cipav.

LES POINTS de chaque exercice sont posés à la main, pour 40 000 € de revenu l'avant-dernière
année : 284 en classe C depuis 2009, et ceux de la classe la plus basse, 240 jusqu'en 2008 et
48 ensuite, à qui n'avait pas encore de revenu. La classe la plus basse est aussi celle des deux
premières années d'exercice depuis 2012.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

import facade
from facade import Carriere, Simulateur, releve

REGIME = "cavec_complementaire"


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(naissance: int, mois: int, annees: range, age: float, **autres) -> Carriere:
    """Un expert-comptable né le 10 du mois, à 40 000 € par an, parti à cet âge."""
    return Carriere.depuis_lignes(
        naissance, "H",
        [AnneeCarriere(annee=annee, affiliation="expert_comptable", revenu=40_000.0,
                       trimestres_valides=4)
         for annee in annees],
        age_liquidation=age, mois_naissance=mois, jour_naissance=10, **autres)


def _points(simulateur, carriere: Carriere, annee: int) -> float:
    droits = releve.construire(simulateur.scenario_actuel, carriere).droits
    return sum(nombre for regime, exercice, nombre, *_ in droits.points
               if regime == REGIME and exercice == annee)


def _cotisation(simulateur, carriere: Carriere, annee: int) -> float:
    """La cotisation de l'exercice au régime, telle que le compte la porte."""
    constructeur = facade.ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres)
    return dict(constructeur.cotisation_annuelle(carriere, annee).par_regime).get(REGIME, 0.0)


def _pension(simulateur, carriere: Carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension, = (p for p in resultat.pensions_par_regime if p.regime == REGIME)
    return pension


# --- Le report après 65 ans ------------------------------------------------------------------

@pytest.mark.parametrize("naissance,mois,annees,age,acquis,majores,taux,arrete", [
    # Statuts de 2008. 65 ans le 10 mai 2009, pension au 1er juin 2011 : huit trimestres, sur
    # les points de 2007 à 2009, 240 + 240 + 284 ; les 284 de 2010 ne sont pas majorés.
    (1944, 5, range(2007, 2011), 67.0, 1_048, 764, 0.10, "31 décembre 2009"),
    # Parti le 1er décembre 2009, l'année de ses 65 ans : rien n'est acquis après le 31, tout
    # est majoré, les onze mois de 2009 compris.
    (1944, 5, range(2007, 2010), 65.5, 480 + 284 * 11 / 12, 480 + 284 * 11 / 12, 0.025, None),
    # Le même sous les statuts de 2012, 65 ans le 10 février 2013 : un trimestre de 2013, trois
    # de ses onze mois.
    (1948, 2, range(2009, 2014), 65.75, 664 + 284 * 11 / 12, 735, 0.0375, "31 mars 2013"),
    # Statuts de 2012. 65 ans le 10 mai 2013, compte arrêté au 30 juin : 48 + 48 + 284 + 284 de
    # 2009 à 2012, et la moitié des 284 de 2013. Départ au 1er juin 2015.
    (1948, 5, range(2009, 2015), 67.0, 1_232, 806, 0.10, "30 juin 2013"),
    # 65 ans le 10 février 2013 : un trimestre de 2013.
    (1948, 2, range(2009, 2015), 67.0, 1_232, 735, 0.10, "31 mars 2013"),
    # 65 ans le 10 novembre 2013 : toute l'année 2013.
    (1948, 11, range(2009, 2015), 67.0, 1_232, 948, 0.10, "31 décembre 2013"),
    # La règle est celle du jour de la pension : 65 ans le 10 mai 2009 sous les statuts de 2008,
    # pension au 1er juin 2012 sous ceux de 2012, compte arrêté au 30 juin 2009. Douze trimestres
    # sur 240 + 240 + 142 ; 2009 à 2011 apportent 284 chacune.
    (1944, 5, range(2007, 2012), 68.0, 1_332, 622, 0.15, "30 juin 2009"),
    # Statuts de 2018 : 0,75 % par trimestre, sur tous les points. 65 ans le 10 mai 2017, pension
    # au 1er juin 2019.
    (1952, 5, range(2013, 2019), 67.0, 1_232, 1_232, 0.06, None),
])
def test_le_report_ne_majore_que_le_compte_que_les_statuts_arretent(
        simulateur, naissance, mois, annees, age, acquis, majores, taux, arrete):
    carriere = _carriere(naissance, mois, annees, age)
    pension = _pension(simulateur, carriere)
    service = simulateur.scenario_actuel.valeurs_point.service(
        REGIME, carriere.date_liquidation.annee)[0]
    assert pension.montant == pytest.approx((acquis + taux * majores) * service, abs=0.02), (
        pension.detail)
    if arrete is None:
        assert "arrêté" not in pension.detail
    else:
        assert f"points acquis au {arrete}" in pension.detail


# --- Les débutants ---------------------------------------------------------------------------

@pytest.mark.parametrize("naissance,mois,installation,attendus", [
    # Avant trente ans, les quatre premiers trimestres civils.
    (1963, 1, 1990, {1990: 0, 1991: 240}),
    # Installé le 1er octobre 1990 : du quatrième trimestre au troisième de 1991.
    (1963, 10, 1990, {1990: 0, 1991: 60}),
    # À trente ans le jour où l'affiliation prend effet : rien de dispensé.
    (1960, 1, 1990, {1990: 240}),
    # Affilié le 1er juillet 2007, ses quatre trimestres courent jusqu'au 30 juin 2008.
    (1980, 7, 2007, {2007: 0, 2008: 120}),
    # Depuis les statuts de 2008, aucune mesure.
    (1980, 1, 2008, {2008: 240, 2009: 48}),
    (1985, 1, 2012, {2012: 48, 2013: 48}),
    # L'article 4 du décret ne le permet que depuis le 31 décembre 1956.
    (1930, 1, 1956, {1956: 240}),
    (1930, 1, 1957, {1957: 0, 1958: 240}),
])
def test_les_debutants_de_moins_de_trente_ans_ne_cotisent_ni_n_acquierent(
        simulateur, naissance, mois, installation, attendus):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="expert_comptable",
                        age_debut=float(installation - naissance), niveau_salaire=1.0)],
        age_liquidation=65.0, macro=simulateur.macro, mois_naissance=mois, jour_naissance=1)
    for annee, points in attendus.items():
        assert _points(simulateur, carriere, annee) == pytest.approx(points, abs=0.01), annee
        cotisation = _cotisation(simulateur, carriere, annee)
        assert (cotisation == 0) == (points == 0), annee
