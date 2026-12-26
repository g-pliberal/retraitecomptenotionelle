"""Les régimes du personnel navigant de l'aviation civile : le régime général et
sa propre caisse, la CRPN, pour seule complémentaire.

« Le personnel navigant professionnel civil [...] bénéficie d'un régime
complémentaire de retraite auquel est affilié obligatoirement le personnel
salarié » (code de l'aviation civile, L. 426-1, LEGIARTI000006844378 ; code des
transports, L. 6527-1, LEGIARTI000042655816), et l'Agirc-Arrco n'affilie que
ceux « qui ne relèvent pas d'un régime complémentaire de retraite géré par une
institution de retraite complémentaire autorisée » (code de la sécurité sociale,
L. 921-1, LEGIARTI000047452643). La caisse le dit aux employeurs :
« contrairement à la plupart des salariés, les navigants professionnels salariés
basés en France ne relèvent pas des institutions de l'AGIRC ARRCO. Ils ont
l'obligation de cotiser à la CRPNPAC pour leur retraite complémentaire »
(fiches consignes de la CRPNPAC, net-entreprises.fr, février 2022) ; et la Cour
des comptes : « ce sont les seuls à bénéficier d'un régime de retraite
complémentaire distinct de celui de l'Agirc-Arrco » (S2025-1632, 10 décembre
2025). Le modèle les faisait cotiser à l'Agirc depuis 1947 et à l'Arrco depuis
1963, en plus de leur caisse, et leur servait les deux pensions.

Le régime naît de la loi n° 51-482 du 27 avril 1951, article 4, et du décret
n° 52-43 du 7 janvier 1952 (JORFTEXT000000687965), dont l'article 20 porte le
1er janvier 1952 : « la date du 01-01-1952 est substituée à celle du 27-04-1951 »
(notice du décret n° 53-9 du 5 janvier 1953, JORFTEXT000000675288 ; les deux
textes, au seul fac-similé, ne sont pas lus). Le modèle le faisait naître du
décret n° 63-8 du 5 janvier 1963 (JORFTEXT000000490868), qui le refond.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.affiliations import Affiliations
from retraite_notionnelle.donnees.regimes import CatalogueRegimes

CAISSE = {"crpnpac", "crpnpac_tranche_2"}


@pytest.fixture(scope="module")
def catalogue() -> CatalogueRegimes:
    return CatalogueRegimes(RACINE_DONNEES)


def test_le_navigant_n_a_que_sa_caisse_pour_complementaire():
    """Sont « valables pour la retraite [...] les périodes de services civils
    effectifs accomplis en qualité de navigant postérieurement à la date
    d'application du régime » (R. 426-13, a, LEGIARTI000006845213) ; celles
    d'avant ne le sont « que moyennant le rachat des droits » (R. 426-14,
    LEGIARTI000006845216), que le modèle ne prête pas."""
    affiliations = Affiliations(RACINE_DONNEES)
    for annee in range(1945, 1952):
        assert set(affiliations.regimes("personnel_navigant", annee)) == {"regime_general"}, annee
    for annee in range(1952, 2027):
        assert set(affiliations.regimes("personnel_navigant", annee)) == (
            {"regime_general"} | CAISSE), annee


@pytest.mark.parametrize("code", sorted(CAISSE))
def test_la_caisse_part_du_1er_janvier_1952(catalogue, code):
    """Ses cotisations et sa pension. Les taux de 1952 à 1962 ne sont pas lus : la
    fiche porte ceux du code de 1967, 6 % pour l'affilié et 12 % pour l'employeur,
    appelés à quatre cinquièmes, comme elle le fait déjà de 1963 à 1967."""
    regime = catalogue[code]
    assert regime.creation == 1952
    for annee in (1952, 1962, 1963):
        (periode,) = regime.de_l_annee(annee)
        assert periode.taux_cotisation_retraite == pytest.approx(0.8 * 0.18), annee
        assert periode.part_salariale == pytest.approx(1 / 3, abs=1e-4), annee
        assert periode.age_ouverture == 50, annee
