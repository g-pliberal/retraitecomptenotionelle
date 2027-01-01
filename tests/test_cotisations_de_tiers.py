"""Ce qu'un tiers cotise à la retraite de qui ne travaille pas : la table des textes.

Les assiettes attendues sont posées à la main, des articles que la table nomme.
Le compte qui les reçoit est à ``tests/js/cotisations-de-tiers.test.js``.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from retraite_notionnelle.donnees import cotisations_de_tiers
from retraite_notionnelle.donnees.chargement import charger_periodes_non_travaillees

DONNEES = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def paquet():
    return cotisations_de_tiers.pour_le_paquet(DONNEES)


def _heures(paquet, motif, annee):
    return [ligne[1] for ligne in paquet[motif] if ligne[0] <= annee][-1]


def test_l_assiette_du_chomeur_est_celle_de_r_135_16(paquet):
    """60 % de 169 heures par mois en 1994, 90 % dès l'exercice 1996, 90 % de
    1 820 heures par an dès l'exercice 2015."""
    for motif in ("chomage_indemnise", "chomage_solidarite", "preretraite_fne"):
        assert paquet[motif][0][0] == 1994
        assert _heures(paquet, motif, 1995) == pytest.approx(0.60 * 169 * 12)
        assert _heures(paquet, motif, 1996) == pytest.approx(0.90 * 169 * 12)
        assert _heures(paquet, motif, 2014) == pytest.approx(0.90 * 169 * 12)
        assert _heures(paquet, motif, 2040) == pytest.approx(0.90 * 1820)
    assert paquet["chomage_non_indemnise"][0][0] == 1995


def test_le_malade_compte_sept_heures_par_jour_qui_valide(paquet):
    """R. 135-16-3 : 7 heures de SMIC par journée, et il en faut soixante pour
    valider un trimestre, quatre-vingt-dix pour la maternité depuis 2014
    (R. 351-12). L'année 2010 n'en a que les six derniers mois."""
    for motif in ("maladie", "accident_travail"):
        assert paquet[motif][0][:2] == [2010, 7 * 60 * 4 / 2]
        assert _heures(paquet, motif, 2011) == 7 * 60 * 4
    assert _heures(paquet, "maternite", 2013) == 7 * 60 * 4
    assert _heures(paquet, "maternite", 2014) == 7 * 90 * 4
    assert _heures(paquet, "invalidite", 2011) == 1820


def test_chaque_motif_est_une_periode_du_modele(paquet):
    """Un motif que la saisie ne connaît pas ne serait jamais versé ; celui du
    parent au foyer a sa propre assiette."""
    assert set(paquet) < set(charger_periodes_non_travaillees(DONNEES))
    assert "education_enfant" not in paquet


def test_chaque_regime_de_la_table_a_sa_fiche():
    with (DONNEES / "reference/legislation/cotisations_de_tiers.csv").open(
            encoding="utf-8") as flux:
        lignes = list(csv.DictReader(l for l in flux if not l.startswith("#")))
    codes = {code for ligne in lignes for code in ligne["regimes"].split()}
    assert all((DONNEES / f"reference/regimes/{code}.yaml").exists() for code in codes)
