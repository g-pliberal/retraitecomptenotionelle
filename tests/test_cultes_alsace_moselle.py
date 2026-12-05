"""La pension de l'État des ministres des cultes d'Alsace-Moselle, servie.

Loi locale du 15 novembre 1909, article 10, et loi du 31 mars 1873, article
41, dans la traduction publiée par le décret n° 2013-395 (fiche
``cultes_alsace_moselle_pension``) : après dix années de services, et
l'incapacité que l'âge présume — soixante ans depuis l'arrêté du 29 mai 2001
—, le ministre reçoit 20/60 de son traitement, 1/60 de plus par année
entière de la onzième à la trentième, 1/120 au-delà, 45/60 au plus ; rien
sous dix années. Depuis le décret n° 2007-1341, le traitement est celui de
la grille indiciaire de l'arrêté du 8 octobre 2007.

Cas posés à la main (fiche, version ``decret_2007``) : un curé de quarante
années à l'indice majoré 565, traitement de 33 376,47 € par an (point
d'indice : 5 907,34 € pour l'indice 100), reçoit 45/60, 25 032,35 € ; un
pasteur de vingt-cinq années, 35/60 ; un desservant de douze années, 22/60 ;
un ministre parti après huit années, rien. Le traitement de la carrière est
celui que la saisie donne : la grille n'est pas lue par le modèle.
"""

from __future__ import annotations

import shutil

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

STATUT = "ministre_culte_concordataire"
REGIME = "cultes_alsace_moselle"
TRAITEMENT_DU_CURE = 565 * 5_907.34 / 100


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage ne se fait pas tourner ici")
    return Simulateur()


def _pension(simulateur, annees: int, traitement: float = TRAITEMENT_DU_CURE) -> float:
    """La pension du régime d'un ministre né le 15 janvier 1966, parti à
    soixante ans, en février 2026, après ``annees`` années de services
    entières, les dernières avant son départ."""
    lignes = [AnneeCarriere(annee=a, revenu=traitement, affiliation=STATUT)
              for a in range(2026 - annees, 2026)]
    carriere = Carriere(annee_naissance=1966, mois_naissance=1, jour_naissance=15,
                        sexe="H", age_liquidation=60.0, lignes=lignes)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return sum(p.montant for p in resultat.pensions_par_regime if p.regime == REGIME)


def test_le_cure_de_quarante_annees_recoit_les_quarante_cinq_soixantiemes(simulateur):
    assert _pension(simulateur, 40) == pytest.approx(25_032.35, abs=0.01)


@pytest.mark.parametrize(("annees", "soixantiemes"), [(25, 35), (12, 22), (10, 20), (30, 40),
                                                      (35, 42.5), (45, 45)])
def test_le_bareme_de_la_loi_de_1873(simulateur, annees, soixantiemes):
    assert _pension(simulateur, annees) == pytest.approx(
        TRAITEMENT_DU_CURE * soixantiemes / 60, abs=0.01)


def test_rien_sous_dix_annees_de_services(simulateur):
    assert _pension(simulateur, 8) == 0.0


@pytest.mark.parametrize(("mois_naissance", "ouverte"), [(3, False), (7, True)])
def test_soixante_ans_suffisent_depuis_le_25_juin_2001(simulateur, mois_naissance, ouverte):
    """L'arrêté du 29 mai 2001 remplace « 65 » par « 60 » à l'article 7 du
    règlement du 19 mars 1910, à compter du 25 juin 2001 : le ministre né en
    mars 1941, à soixante ans en avril 2001, ne peut encore partir ; celui né
    en juillet 1941, à soixante ans en août, le peut, à 40/60 pour trente
    années."""
    lignes = [AnneeCarriere(annee=a, revenu=20_000.0, affiliation=STATUT)
              for a in range(1971, 2001)]
    carriere = Carriere(annee_naissance=1941, mois_naissance=mois_naissance, jour_naissance=15,
                        sexe="H", age_liquidation=60.0, lignes=lignes)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.liquidation_ouverte is ouverte
    assert resultat.age_ouverture_opposable == (60.0 if ouverte else 65.0)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == REGIME)
    assert "× taux 66.667% (barème de 1873, 30 années entières" in pension.detail
