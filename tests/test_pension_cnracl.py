"""La pension des agents hospitaliers et territoriaux, face à leurs départs de chaque année (action 197).

La grille de la page Coût servait aux retraités de la CNRACL une pension d'un
cinquième à un quart trop basse, toutes les années. Deux causes. Les services
de l'agent sédentaire se tenaient au tableau B-5 du jaune pensions, qui les
sous-compte et que ses autres tableaux contredisent. Et un seul agent moyen
n'avait jamais le minimum garanti, quand un départ sur quatre y est porté.

Le taux de liquidation, lui, est publié chaque année depuis 2000 : il juge ici
les trois agents de la caisse. La pension en cours se juge dans
``test_controle_drees_panorama.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))

import flux_fonction_publique as flux  # noqa: E402

AGENTS = [cas for cas in GRILLE_DU_COUT if cas.caisses == ("cnracl",)]

#: Le taux de liquidation hors décote et surcote des pensions de droit direct
#: de la CNRACL entrées en paiement dans l'année, en pour cent : DGAFP, séries
#: longues, figure 5.3-2, « Fonction publique territoriale et hospitalière ».
#: 2011 n'y est pas : les parents de trois enfants, partis en nombre avant la
#: fin de leur départ anticipé, l'ont creusé à 54,0.
TAUX_AVANT_2016 = {2000: 56.7, 2001: 57.4, 2002: 57.7, 2003: 57.7, 2004: 57.3, 2005: 57.4,
                   2006: 56.9, 2007: 56.7, 2008: 56.9, 2009: 56.6, 2010: 56.6, 2012: 55.4,
                   2013: 55.6, 2014: 55.8, 2015: 55.42}


@pytest.fixture(scope="module")
def jaune() -> dict:
    return flux.referents_publies()


@pytest.fixture(scope="module")
def departs() -> dict[int, dict[str, tuple[float, float]]]:
    """``{année: {agent: (pension, traitement)}}`` : les départs de chaque
    année où le droit fait partir les trois agents, avant le minimum garanti."""
    simulateur = SimulateurDeDonnees(Parametres()).pour_la_projection()
    annees = range(2000, 2026)
    lus = flux.departs_annonces(simulateur, AGENTS, annees)
    resultat = {}
    for annee in annees:
        try:
            resultat[annee] = {cas.code: flux.pension_et_traitement(
                flux.depart_en(lus, cas, annee)[1]) for cas in AGENTS}
        except ValueError:  # une année qu'aucune génération n'a pour départ
            continue
    return resultat


def _moyenne(valeurs: dict[str, float]) -> float:
    parts = {cas.code: dict(cas.parts_caisses)["cnracl"] for cas in AGENTS}
    return sum(parts[code] * v for code, v in valeurs.items()) / sum(parts.values())


def test_les_services_que_le_jaune_imprime_au_b5_ne_font_pas_ses_taux(jaune):
    """Pourquoi l'entrée tardive se lit sur le taux et non sur les services du
    B-5 : 75 % des services et bonifications sur la durée requise, de 166 à 172
    trimestres pour les générations de 2025, font le taux aux actifs, et un
    dixième de moins que lui aux sédentaires. Et les trois motifs du B-3bis ne
    refont pas les services que le B-1 donne à leur ensemble."""
    def ligne(tableau, champ, indicateur):
        return jaune[(tableau, "cnracl_total", champ, "ensemble", indicateur)]

    def refait(champ, duree):
        return 0.75 * (ligne("B-5", champ, "services_trimestres")
                       + ligne("B-5", champ, "bonifications_trimestres")) / duree

    taux = {champ: ligne("B-5", champ, "taux_liquidation_hors_decote_surcote")
            for champ in ("active", "sedentaire")}
    assert refait("active", 172) < taux["active"] < refait("active", 166)
    assert refait("sedentaire", 166) < 0.94 * taux["sedentaire"]
    motifs = ("anciennete", "motifs_familiaux", "invalidite")
    departs = {m: ligne("B-3bis", m, "departs") for m in motifs}
    moyenne = (sum(departs[m] * ligne("B-3bis", m, "services_trimestres") for m in motifs)
               / sum(departs.values()))
    assert moyenne < 0.92 * ligne("B-1", "ensemble", "services_trimestres")


def test_le_taux_des_departs_de_la_cnracl_suit_celui_de_chaque_annee(departs, jaune):
    """De 2000 à 2024, à un point et demi de celui de tout le flux ; en 2025,
    à un point de celui des départs pour ancienneté (B-3bis), que les trois
    agents représentent, l'invalidité faisant 17 % du flux cette année-là,
    pour 12,5 % en 2024. Un seul agent sédentaire, à dix-sept ans de délai,
    tombait de cinq à dix points trop bas."""
    publies = {annee: taux / 100 for annee, taux in TAUX_AVANT_2016.items()} | {
        annee: jaune[("B-14", "cnracl_total", "droit_direct", str(annee),
                      "taux_liquidation_hors_decote_surcote")] for annee in range(2016, 2025)}
    publies[2025] = jaune[("B-3bis", "cnracl_total", "anciennete", "ensemble",
                           "taux_liquidation_hors_decote_surcote")]
    compares = sorted(set(departs) & set(publies))
    assert len(compares) >= 15 and compares[-1] == 2025
    for annee in compares:
        taux = _moyenne({code: p / t for code, (p, t) in departs[annee].items()})
        assert taux == pytest.approx(publies[annee], abs=0.015), annee


def test_l_agent_au_minimum_a_l_indice_et_le_taux_de_ceux_que_la_caisse_y_porte(departs, jaune):
    """Tableaux 83 et 85 : l'indice de 415 à la territoriale et 407 à
    l'hospitalière, le taux de 38,9 et 39,0 % avant le minimum garanti ; et
    l'indice moyen de la caisse reste celui des départs pour ancienneté,
    491,6 (B-3bis)."""
    point = flux.point_annuel(2025)
    pension, traitement = departs[2025]["fonctionnaire_actif~au_minimum"]
    indices = [jaune[("83", versant, "minimum_garanti", "ensemble", "indice_liquidation")]
               for versant in ("fpt", "fph")]
    assert min(indices) * 0.985 < traitement / point < max(indices) * 1.015
    assert pension / traitement == pytest.approx(
        jaune[("85", "fpt", "minimum_garanti", "ensemble", "taux_liquidation_normal")], abs=0.01)
    indice = _moyenne({code: t / point for code, (_, t) in departs[2025].items()})
    assert indice == pytest.approx(jaune[("B-3bis", "cnracl_total", "anciennete", "ensemble",
                                          "indice_liquidation")], rel=0.015)
