"""La cotisation vieillesse de Saint-Pierre-et-Miquelon : les taux de l'archipel.

Correction n° 11 des Journaux officiels manquants. Le modèle prêtait à la
caisse de prévoyance sociale la série du régime général (14,8 % en 1988),
quand des arrêtés et des décrets propres à l'archipel la fixent bien plus bas.
Chaque valeur attendue est posée à la main depuis le texte, au 1er janvier
de l'année, convention de la table annuelle :

- arrêté du 20 mars 1984 (JO du 30 mars 1984, analyse), remplaçant l'article
  6 de l'arrêté du 12 septembre 1983 (JO du 9 octobre 1983, p. 3060, 8,5 %) :
  9,5 %, 5 % employeur et 4,50 % salarié ;
- arrêté du 11 juillet 1989 (JO du 5 août 1989, analyse) : 10,5 %, 5 % et
  5,5 %, au 1er septembre 1989 ;
- arrêté du 29 janvier 1996 (JO du 31 janvier 1996), article 1er : 5,5 % et
  5,5 % pour les rémunérations versées depuis le 1er février 1996, la part
  salariale à 6 % au 1er janvier 1998 ;
- décret n° 89-110, article 38-3 (2016-2025), puis décret n° 2017-1000,
  article 6-2 : la table des parts plafonnées, et des parts déplafonnées de
  2027 à 2029 ; article 6-3 : 0,10 % de plus pour chacun depuis 2025 ;
- loi n° 87-563, article 4, IV, 1° : les taux nationaux de L. 241-3 sous le
  plafond depuis 2026, sur la totalité depuis 2030.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import CatalogueRegimes

pytestmark = pytest.mark.rapide


@pytest.fixture(scope="module")
def archipel():
    catalogue = CatalogueRegimes(RACINE_DONNEES)
    return catalogue["cps_saint_pierre_et_miquelon"], catalogue["regime_general"]


def _taux(regime, annee):
    periode = regime.de_l_annee(annee)[0]
    return (periode.taux_cotisation_retraite, periode.part_salariale,
            periode.taux_cotisation_deplafonnee, periode.part_salariale_deplafonnee)


@pytest.mark.parametrize("annee, employeur, salarie", [
    # 9,5 % de l'arrêté de 1984, encore en vigueur au 1er janvier 1989.
    (1987, 0.05, 0.045),
    (1988, 0.05, 0.045),
    (1989, 0.05, 0.045),
    # 10,5 % depuis le 1er septembre 1989.
    (1990, 0.05, 0.055),
    (1995, 0.05, 0.055),
    # Au 1er janvier 1996, l'arrêté du 29 janvier 1996 ne s'applique pas
    # encore : il vise les rémunérations versées depuis le 1er février.
    (1996, 0.05, 0.055),
    (1997, 0.055, 0.055),
    (1998, 0.055, 0.06),
    (2015, 0.055, 0.06),
    # Décret n° 89-110, article 38-3.
    (2016, 0.0578, 0.0608),
    (2020, 0.0689, 0.0641),
    (2024, 0.0800, 0.0674),
    # 2025 : la table, plus 0,10 % et 0,10 % (décret n° 2017-1000, art. 6-3).
    (2025, 0.0827 + 0.0010, 0.0682 + 0.0010),
])
def test_la_cotisation_plafonnee_est_celle_des_textes_de_l_archipel(archipel, annee, employeur, salarie):
    spm, _ = archipel
    taux, part, deplafonne, _ = _taux(spm, annee)
    assert taux == pytest.approx(employeur + salarie, abs=1e-6)
    assert part == pytest.approx(salarie / (employeur + salarie), abs=1e-5)
    # Aucune part déplafonnée avant 2027 (décret n° 89-110, art. 38-3).
    assert deplafonne == 0.0


def test_un_salarie_paye_60_000_francs_en_1988_cotise_5_700_francs(archipel):
    """L'exemple de la note, refait : 9,5 % et non les 14,8 % du régime général."""
    spm, general = archipel
    taux, part, _, _ = _taux(spm, 1988)
    assert 60_000 * taux == pytest.approx(5_700, abs=0.5)
    assert 60_000 * taux * part == pytest.approx(2_700, abs=0.5)
    assert _taux(general, 1988)[0] == pytest.approx(0.148)


def test_en_2026_le_taux_national_sous_le_plafond_plus_la_majoration(archipel):
    """Loi n° 87-563, art. 4, IV, 1° et V ; décret n° 2017-1000, art. 6-3."""
    spm, general = archipel
    taux_rg, part_rg, _, _ = _taux(general, 2026)
    taux, part, deplafonne, _ = _taux(spm, 2026)
    assert taux == pytest.approx(taux_rg + 0.002, abs=1e-6)
    assert part == pytest.approx((taux_rg * part_rg + 0.001) / (taux_rg + 0.002), abs=1e-5)
    assert deplafonne == 0.0


@pytest.mark.parametrize("annee, employeur, salarie", [
    (2027, 0.0048, 0.0010),
    (2028, 0.0095, 0.0020),
    (2029, 0.0142, 0.0030),
])
def test_la_part_deplafonnee_monte_de_2027_a_2029(archipel, annee, employeur, salarie):
    spm, general = archipel
    taux, _, deplafonne, part_deplafonnee = _taux(spm, annee)
    assert deplafonne == pytest.approx(employeur + salarie, abs=1e-6)
    assert part_deplafonnee == pytest.approx(salarie / (employeur + salarie), abs=1e-5)
    # Sous le plafond, le taux national de la dernière année connue, majoré.
    assert taux == pytest.approx(_taux(general, 2026)[0] + 0.002, abs=1e-6)


def test_en_2030_les_taux_nationaux_sur_la_totalite(archipel):
    spm, general = archipel
    _, _, deplafonne_rg, part_deplafonnee_rg = _taux(general, 2026)
    taux, _, deplafonne, part_deplafonnee = _taux(spm, 2030)
    assert deplafonne == pytest.approx(deplafonne_rg, abs=1e-6)
    assert part_deplafonnee == pytest.approx(part_deplafonnee_rg, abs=1e-4)
    assert taux == pytest.approx(_taux(general, 2026)[0] + 0.002, abs=1e-6)
