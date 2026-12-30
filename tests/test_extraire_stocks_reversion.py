"""Contrôles des effectifs par caisse, fiche 3 du Panorama DREES 2026."""
import csv
import io
import json
from pathlib import Path

import pytest

from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data/reference"
FICHIER = DONNEES / "regimes/stocks_reversion.csv"
TEMOIN = RACINE / "tests/temoins/drees_panorama_2026_solde.json"


@pytest.fixture(scope="module")
def lecture():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import extraire_stocks_reversion
        yield extraire_stocks_reversion


def _lignes(chemin):
    with chemin.open(encoding="utf-8") as flux:
        return list(csv.DictReader(ligne for ligne in flux if not ligne.startswith("#")))


def test_effectifs_et_codes_des_caisses_contre_eacr(lecture):
    lignes = _lignes(FICHIER)
    assert len(lignes) == len(set(lecture.CAISSES.values())) == 19
    assert [r["caisse"] for r in lignes] == list(lecture.CAISSES.values())
    seules = {r["caisse"]: int(r["reversions_seules"])
              for r in _lignes(DONNEES / "regimes/effectifs_reversions.csv")
              if r["annee"] == "2024"}
    masses = {r["caisse"]: float(r["masse_meur"])
              for r in _lignes(DONNEES / "macro/droits_derives.csv")
              if r["annee"] == "2024"}
    for r in lignes:
        assert abs(seules[r["caisse"]] - int(r["seules"])) <= 5
        assert masses[r["caisse"]] > 0
    # Une personne compte dans toutes les caisses qui lui versent une réversion.
    assert somme_ordonnee(int(r["ensemble"]) for r in lignes) == 8_463_970


def test_unites_et_cellules_absentes(lecture):
    stocks = {r["caisse"]: r for r in _lignes(FICHIER)}
    ref = json.loads(TEMOIN.read_text(encoding="utf-8"))["valeurs"]["03_tableau_2_compl"]
    assert int(stocks["cnav"]["ensemble"]) == round(ref["regime_general"]["valeur"] * 1000)
    for an in lecture.ANNEES:
        assert float(stocks["cnracl"][f"evolution_{an}_pct"]) == ref[f"cnracl_{an}_2024"]["valeur"]
    assert float(stocks["ircantec"]["evolution_2023_pct"]) == ref["ircantec_2023_2024"]["valeur"]
    assert stocks["msa_exploitants_complementaire"]["evolution_2023_pct"] == "0.0"
    assert {(c, an) for c, r in stocks.items() for an in lecture.ANNEES
            if r[f"evolution_{an}_pct"] == ""} == {
        ("banque_de_france", 2014), ("canssm", 2014), ("enim", 2014), ("enim", 2019),
    }


@pytest.fixture
def grille(lecture):
    cellules = dict(lecture.ENTETES)
    for i, (nom, r) in enumerate(zip(lecture.CAISSES, _lignes(FICHIER), strict=True), 6):
        cellules[i, 1] = nom
        for j, cle in enumerate(("femmes", "hommes", "ensemble", "seules"), 2):
            cellules[i, j] = int(r[cle]) / 1000
        for j, an in enumerate(lecture.ANNEES, 6):
            if valeur := r[f"evolution_{an}_pct"]:
                cellules[i, j] = float(valeur)
    return cellules


def test_relecture_et_arrondis_independants(lecture, grille):
    lignes = lecture.lire_tableau(grille)
    assert [list(map(str, r)) for r in lignes] == [list(r.values()) for r in _lignes(FICHIER)]
    assert lignes[-1][:4] == ("enim", 38_980, 590, 39_560)


@pytest.mark.parametrize("position, valeur", [
    ((3, 2), "Effectifs (en personnes)"),
    ((3, 6), "Évolution (en fraction)"),
    ((4, 2), "Hommes"),
    ((4, 7), "2018-2024"),
    ((6, 1), "Agirc-Arrco3"),
    ((6, 2), 2603.831),
    ((6, 3), -1),
    ((6, 4), 2846.73),
    ((6, 5), 2900),
    ((6, 6), None),
    ((6, 6), 0.001),
    ((6, 7), -100),
    ((6, 8), float("nan")),
    ((24, 8), 0.0),
])
def test_refus_cellules_alterees(lecture, grille, position, valeur):
    grille[position] = valeur
    with pytest.raises(ValueError):
        lecture.lire_tableau(grille)


def test_refus_archive_non_epinglee(lecture):
    with pytest.raises(ValueError, match="Archive différente"):
        lecture.extraire(FICHIER, io.StringIO())
