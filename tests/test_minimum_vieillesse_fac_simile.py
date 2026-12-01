"""Le minimum vieillesse de 1970 à 1981, relu au fac-similé du Journal officiel.

Correction n° 14 des Journaux officiels manquants. Les décrets de
l'allocation supplémentaire ne sont pas dans l'index JORF du dépôt, et les
notices des décrets de l'AVTS ne redisent pas toujours le plafond : les lignes
1970 à 1981 de ``minimum_vieillesse_avant_2007.csv`` restaient à la Cnav,
au niveau ``haute``. Les fac-similés les redisent toutes, décret par décret.
Chaque valeur attendue est posée à la main, en francs, depuis le texte :

- 1970 : décret n° 69-879, article 1er, 1 250 F au 1er janvier 1970 (JO du
  27 septembre 1969) ; l'AVTS (1 750 F) et le plafond (4 500 F, 6 750 F) du
  décret n° 70-879, déjà certifiés par sa notice ;
- de 1971 à 1981, le décret de l'AVTS (article 1er, en 1972 l'article 2) et
  celui de l'allocation supplémentaire (article 1er, le montant ; article 2,
  les « montants limites annuels », en 1972 les articles 2 et 3), parus au
  même Journal officiel.

Le décret n° 75-210 écrit « 18 avril 1975 » à ses articles 1er et 2, et
« 1er avril » à son article 3 ; le décret n° 75-209, du même jour, porte le
même plafond « à compter du 1er avril 1975 ». La ligne, au 31 décembre, n'en
dépend pas.
"""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.rapide

RACINE = Path(__file__).resolve().parents[1]
CSV = RACINE / "data" / "reference" / "legislation" / "minimum_vieillesse_avant_2007.csv"
FRANCS_PAR_EURO = 6.55957

#: année : AVTS, allocation supplémentaire, plafond seul, plafond du ménage,
#: en francs par an, au 31 décembre.
LIGNES = {
    1970: (1_750, 1_250, 4_500, 6_750),
    1971: (1_850, 1_550, 4_900, 7_350),
    1972: (2_100, 2_400, 6_000, 9_000),
    1973: (2_250, 2_550, 6_100, 9_600),
    1974: (3_000, 3_300, 7_200, 12_600),
    1975: (3_500, 3_800, 8_200, 14_600),
    1976: (4_000, 4_500, 9_400, 17_000),
    1977: (5_250, 5_750, 11_900, 22_000),
    1978: (5_800, 6_200, 12_900, 24_000),
    1979: (7_400, 7_200, 15_500, 29_200),
    1980: (7_900, 7_700, 16_500, 31_200),
    1981: (9_400, 11_000, 21_300, 40_800),
}

#: Les dates d'effet que les décrets écrivent, pour la ligne de l'année.
EFFETS = {
    1971: "1971-10-01", 1972: "1972-10-01", 1973: "1973-07-01", 1974: "1974-07-01",
    1975: "1975-04-01", 1976: "1976-07-01", 1977: "1977-12-01", 1978: "1978-07-01",
    1979: "1979-12-01", 1980: "1980-06-01", 1981: "1981-07-01",
}


def _lignes():
    with CSV.open(encoding="utf-8") as fichier:
        lignes = [l for l in fichier if not l.startswith("#")]
    return {int(r["annee"]): r for r in csv.DictReader(lignes)}


def _module():
    chemin = RACINE / "scripts" / "fetch" / "jorf_avts.py"
    spec = importlib.util.spec_from_file_location("jorf_avts_fac_simile", chemin)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("annee", sorted(LIGNES))
def test_la_ligne_est_certifiee_aux_montants_du_journal_officiel(annee):
    ligne = _lignes()[annee]
    avts, supplementaire, plafond, plafond_couple = LIGNES[annee]
    assert ligne["fiabilite"] == "certifiee"
    for colonne, francs in (("avts", avts), ("supplementaire", supplementaire),
                            ("plafond", plafond), ("plafond_couple", plafond_couple)):
        assert float(ligne[colonne]) * FRANCS_PAR_EURO == pytest.approx(francs, abs=0.01), colonne
    assert ligne["supplementaire_menage"] == ""


def test_1969_reste_a_la_caisse():
    """Le décret n° 69-878 redit l'AVTS et le plafond, pas l'allocation de
    1 050 F du décret n° 69-60 : la ligne n'a qu'un niveau."""
    assert _lignes()[1969]["fiabilite"] == "haute"


@pytest.mark.parametrize("annee", sorted(EFFETS))
def test_les_lectures_redisent_les_quatre_montants_a_leur_date(annee):
    lus = {(e.serie, e.date): e for e in _module().enonces_du_fac_simile()}
    avts, supplementaire, plafond, plafond_couple = LIGNES[annee]
    effet = EFFETS[annee]
    for serie, francs in (("avts", avts), ("as_seul", supplementaire),
                          ("plafond_seul", plafond), ("plafond_couple", plafond_couple)):
        enonce = lus[(serie, effet)]
        assert enonce.euros * FRANCS_PAR_EURO == pytest.approx(francs, abs=0.01), serie
        assert enonce.forme == "fac-similé"


def test_l_allocation_de_1970_est_celle_du_decret_69_879():
    lus = {(e.serie, e.date): e for e in _module().enonces_du_fac_simile()}
    enonce = lus[("as_seul", "1970-01-01")]
    assert enonce.euros * FRANCS_PAR_EURO == pytest.approx(1_250, abs=0.01)
    assert enonce.decret == "69-879"


def test_le_18_avril_1975_est_declare():
    """La date que le décret n° 75-210 imprime est gardée, et dite."""
    lus = [e for e in _module().enonces_du_fac_simile() if e.decret == "75-210"]
    assert lus and all("18 avril 1975" in e.date_de for e in lus if e.serie != "avts")
