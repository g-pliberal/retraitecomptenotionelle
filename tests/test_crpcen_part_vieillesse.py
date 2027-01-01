"""La part vieillesse de la cotisation des clercs de notaire, de 1984 à 2017.

Correction n° 18 des Journaux officiels, décision 7. Jusqu'en 2017, le 3° du
paragraphe 1er de l'article 3 de la loi du 12 juillet 1937 est une seule
cotisation de l'assuré, vieillesse et maladie ensemble ; le décret de 2018 en
ôte la maladie, que la caisse dit de vieillesse seule depuis (13,68 % prévus,
12,93 % servis). Les arrêtés de répartition des ressources de la caisse
(68 % en 1984, 81,38 % en 2012, 78,34 % en 2013) sont des régularisations
après coup, qui répartissent tout le produit : ils ne disent pas un taux. La
part vieillesse se lit donc comme le taux de l'assuré moins la cotisation
maladie du salarié du privé, chacun au 1er janvier, posés à la main depuis le
texte :

- le taux de l'assuré : décret n° 83-515, article 1er, rédaction du décret
  n° 84-66 (15,17 % de 1984 à 1985) ; décret n° 85-1093, article 17 (15,50 % au 11 octobre 1985) ; décret
  n° 86-896 (16,20 % au 1er août 1986) ; décret n° 87-467 (16,80 % du 1er
  juillet 1987 au 30 juin 1988), que le décret n° 88-791 reconduit au 1er
  juillet 1988, puis l'article 30 du décret n° 90-1215 ; décret n° 91-613, article 4, 2° : 16,65 % au 1er juillet
  1991, 15,35 % au 28 décembre 1996, 10,60 % au 30 décembre 1997, 12,23 % en
  2010, 13,23 % au 16 avril 2011, puis 13,38 % en 2014, 13,43 % en 2015,
  13,48 % en 2016 et 13,63 % en 2017 ;
- la maladie du salarié : décret n° 81-1013, article 1er, puis D. 242-3 :
  5,50 % ; 5,90 % du 1er juillet 1987 au 30 juin 1988, « à titre exceptionnel et
  par dérogation à l'article D. 242-3 » (décret n° 87-453, article 1er,
  LEGIARTI000006770335), puis par D. 242-3 depuis le 24 juin 1988 ; 6,80 % au 29
  juin 1991, 5,50 % au 29 décembre 1996, 0,75 % au 30 décembre 1997.

De 1992 à 2009, le reste est le même, 9,85 % ; en 2017, 12,88 %, à 0,05
point des 12,93 % que le décret de 2018 écrit seul.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.donnees.regimes import CatalogueRegimes

from test_donnees import RACINE_DONNEES

pytestmark = pytest.mark.rapide

#: année : (taux de l'assuré, maladie du salarié du privé), au 1er janvier.
TAUX = {
    1984: (15.17, 5.50), 1985: (15.17, 5.50), 1986: (15.50, 5.50),
    1987: (16.20, 5.50), 1988: (16.80, 5.90), 1989: (16.80, 5.90),
    1990: (16.80, 5.90), 1991: (16.80, 5.90), 1992: (16.65, 6.80),
    1993: (16.65, 6.80), 1994: (16.65, 6.80), 1995: (16.65, 6.80),
    1996: (16.65, 6.80), 1997: (15.35, 5.50),
    **{annee: (10.60, 0.75) for annee in range(1998, 2010)},
    2010: (12.23, 0.75), 2011: (12.23, 0.75), 2012: (13.23, 0.75),
    2013: (13.23, 0.75), 2014: (13.38, 0.75), 2015: (13.43, 0.75),
    2016: (13.48, 0.75), 2017: (13.63, 0.75),
}


@pytest.fixture(scope="module")
def crpcen():
    return CatalogueRegimes(RACINE_DONNEES)["crpcen"]


def _taux(regime, annee):
    lignes = [l for l in regime.cotisation if l["du"] <= annee <= l["au"]]
    assert len(lignes) == 1, annee
    return lignes[0]["taux_cotisation_retraite"]


@pytest.mark.parametrize("annee", sorted(TAUX))
def test_la_part_vieillesse_est_le_taux_moins_la_maladie_du_prive(crpcen, annee):
    assure, maladie = TAUX[annee]
    assert _taux(crpcen, annee) == pytest.approx((assure - maladie) / 100, abs=1e-9)


def test_2018_garde_le_taux_que_le_decret_ecrit_seul(crpcen):
    assert _taux(crpcen, 2018) == pytest.approx(0.1293)
