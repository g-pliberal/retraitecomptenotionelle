"""Les points de la CAFAT, la caisse des salariés de Nouvelle-Calédonie : achetés au prix de
leur année, servis à la valeur que la caisse fixe chaque 1er avril ; fiche
``cafat_valeurs_du_point``.

Les essais du calcul sont écrits sur le portage, dans ``tests/js/points-cafat.test.js``, leurs
montants tirés des fiches de la caisse et des rapports qui la jugent ; ce fichier les joue seuls
dans la suite rapide, et tient la série que la fabrique met au paquet.
"""

from __future__ import annotations

import csv
import shutil
import subprocess
from pathlib import Path

import pytest

from retraite_notionnelle.config import RACINE_DONNEES

RACINE = Path(__file__).resolve().parents[1]
CAFAT = "cafat_nouvelle_caledonie"
FRANC_CFP = 0.00838


def test_les_points_de_la_cafat_suivent_ses_textes():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/points-cafat.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]


def _lignes(table: str) -> list[dict[str, str]]:
    chemin = RACINE_DONNEES / "reference" / "regimes" / table
    with chemin.open(encoding="utf-8") as flux:
        return [ligne for ligne in csv.DictReader(l for l in flux if not l.startswith("#"))
                if ligne["regime"] == CAFAT]


def test_la_valeur_du_point_ne_baisse_jamais():
    """« En aucun cas, la valeur du point de retraite ne peut diminuer » (loi du pays
    n° 2001-016, Lp. 100-13) : la règle vaut pour les années lues, et pour celles que le dépôt
    interpole ou ramène par les prix, qui montent toutes depuis 1958."""
    service = {int(ligne["annee"]): float(ligne["valeur"])
               for ligne in _lignes("valeurs_point.csv") if ligne["mesure"] == "valeur_service"}
    assert sorted(service) == list(range(1958, 2027))
    assert all(service[annee] >= service[annee - 1] for annee in range(1959, 2027))


def test_seules_les_valeurs_lues_se_disent_hautes():
    """La caisse, la chambre des comptes et le CLEISS publient la valeur du point de 2014 et de
    2016 à 2026, et le prix d'achat de 2015 à 2026 ; le reste se déduit ou s'estime."""
    hautes = {(ligne["mesure"], int(ligne["annee"])) for ligne in _lignes("valeurs_point.csv")
              if ligne["fiabilite"] == "haute"}
    assert hautes == ({("valeur_service", annee) for annee in (2014, *range(2016, 2027))}
                      | {("salaire_reference", annee) for annee in range(2015, 2027)})


def test_la_valeur_du_point_change_chaque_1er_avril():
    dates = {ligne["date_effet"]: float(ligne["valeur"])
             for ligne in _lignes("valeurs_service_datees.csv")}
    assert set(dates) == {f"{annee}-04-01" for annee in range(2006, 2027)}
    assert dates["2022-04-01"] == pytest.approx(247.43 * FRANC_CFP, abs=5e-7)
    for annee in range(2023, 2027):
        assert dates[f"{annee}-04-01"] == pytest.approx(256.09 * FRANC_CFP, abs=5e-7), annee
