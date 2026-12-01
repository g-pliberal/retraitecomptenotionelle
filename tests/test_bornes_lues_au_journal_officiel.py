"""Deux bornes relues au fac-similé du Journal officiel (correction n° 15).

- Loi n° 83-430 du 31 mai 1983 (JO du 1er juin 1983), article 3 : « La
  pension de vieillesse, substituée à une pension d'invalidité, ne peut être
  inférieure au montant de l'allocation aux vieux travailleurs salariés » ;
  article 7 : « Les dispositions de l'article 3 sont applicables aux pensions
  de vieillesse substituées à des pensions d'invalidité à compter du 1er avril
  1983. » Le plancher de l'AVTS vaut donc dès le 1er avril 1983, non le 1er juin.
- Loi n° 75-1280 du 30 décembre 1975 (JO du 31 décembre 1975, p. 13607),
  article 1er : « Toutefois, la limite d'âge des professeurs titulaires du
  Collège de France reste fixée à soixante-dix ans. »
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.tables_du_droit import charger_yaml
from retraite_notionnelle.noyau import versions

pytestmark = pytest.mark.rapide

REGLES = RACINE_DONNEES / "reference" / "regles"


def _version(nom, date_effet):
    fiche = versions.preparer(charger_yaml(REGLES / f"{nom}.yaml"))
    return versions.applicable(fiche, {"liquidation.date_effet": date_effet})


@pytest.mark.parametrize("date_effet, attendue", [
    ("1983-03-01", "majoration_de_1961"),
    ("1983-04-01", "plancher_avts_1983"),
    ("1983-05-01", "plancher_avts_1983"),
    ("1983-06-01", "plancher_avts_1983"),
])
def test_le_plancher_de_l_avts_vaut_des_le_1er_avril_1983(date_effet, attendue):
    assert _version("pension_d_invalidite_substituee", date_effet)["id"] == attendue


def test_le_college_de_france_reste_a_soixante_dix_ans_en_1975():
    fiche = charger_yaml(REGLES / "limite_age_fonction_publique.yaml")
    loi, = (v for v in fiche["versions"] if v["id"] == "loi_de_1975")
    droit = " ".join(loi["contenu"]["droit"].split())
    assert "Collège de France reste fixée à soixante-dix ans" in droit
    assert "soixante-treize" not in droit
