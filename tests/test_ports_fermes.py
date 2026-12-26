"""Les retraites des ports de Bordeaux, du Havre et de Marseille, aux textes qui les ferment.

La fiche disait leurs règlements inédits, et ne savait d'aucun s'il était fermé : le
site les comptait parmi les régimes en cours. Le Journal officiel porte pourtant les
règlements de Marseille (décret n° 59-809, n° 156 du 8 juillet 1959, p. 6803 à 6805) et
du Havre (décret n° 62-152, n° 34 du 10 février 1962, p. 1470 à 1472), lus sur le
fac-similé. Pour Bordeaux, le Sénat dit la date et cite le décret (rapport n° 134
(2015-2016), tome VII, article 18 et sa note 21,
https://www.senat.fr/rap/l15-134-7/l15-134-75.html).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.caisses_du_site import bulles
from retraite_notionnelle.donnees.regimes import charger_inventaire

CODE = "ports_autonomes_titulaires"


@pytest.fixture(scope="module")
def fiche() -> dict:
    return next(b for b in bulles(RACINE_DONNEES).values() if b["regime"] == CODE)


def test_les_trois_ports_sont_fermes_et_versent_encore(fiche):
    """Marseille : « Il est mis fin, à compter du 1er juillet 1959, au fonctionnement des
    régimes spéciaux de retraites » (article 2), et le règlement annexé ne vaut que pour
    les agents « tributaires, à la date du 30 juin 1959 » (annexe, article 1er). Le Havre :
    de même au 1er janvier 1962, pour les tributaires du 31 décembre 1961. Bordeaux : « le
    régime du GPMB ne gère plus, depuis 1952, les risques vieillesse et invalidité »."""
    assert fiche["role"] == "ferme"
    for annee in ("1952", "1959", "1962"):
        assert annee in fiche["fait"], annee
    ligne = next(l for l in charger_inventaire(RACINE_DONNEES) if l.code == CODE)
    # La fiche en réunit trois : elle se ferme avec le dernier.
    assert ligne.fermeture == 1962


def test_la_pension_des_ports_est_un_minimum_garanti(fiche):
    """Le Havre : soixante-deux ans (article 5), « un soixantième par annuité liquidable »
    (article 7 a). Marseille : soixante ans, « autant de cinquantièmes du dernier
    traitement » que d'années (article 5 a). La caisse les paie « sous déduction des
    retraites, pensions ou allocations servies » par le régime général et les
    complémentaires (Le Havre, article 11 ; Marseille, article 16) : la fiche disait que
    cette pension s'ajoutait au régime général."""
    calcul = fiche["calcul"]
    for attendu in ("1/60", "62 ans", "1/50", "60 ans", "ce qui manque"):
        assert attendu in calcul, attendu
    assert "s'ajoute" not in calcul


def test_la_fiche_ne_dit_plus_que_les_reglements_sont_inedits(fiche):
    assert "pas publiés" not in fiche["simulateur"]
    assert "on ne sait pas" not in fiche["simulateur"]


def test_marseille_paie_encore_deux_cent_vingt_personnes(fiche):
    """Cour des comptes, rapport particulier sur le Grand Port maritime de Marseille,
    délibéré le 18 juillet 2016, p. 92 : « Le régime est fermé depuis 1959 et l'effectif
    des personnes concernées, 220 aujourd'hui, décroit annuellement »
    (https://www.ccomptes.fr/fr/documents/34195)."""
    assert "220" in fiche["fait"] and "Cour des comptes" in fiche["fait"]
