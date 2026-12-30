"""Contrôle du Panorama DREES 2026 à partir des cellules publiées."""
import io
import json
from pathlib import Path

import pytest

from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
FICHIER = RACINE / "data/reference/macro/reversion_drees.csv"
TEMOIN = RACINE / "tests/temoins/drees_panorama_2026_solde.json"


@pytest.fixture(scope="module")
def lecture():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import extraire_reversion_drees
        yield extraire_reversion_drees


def test_stocks_avec_ou_sans_droit_propre_et_nouveaux(lecture):
    d = lecture.lire_drees(FICHIER)
    ref = json.loads(TEMOIN.read_text(encoding="utf-8"))["valeurs"]
    for annee, cellules in ref["03_tableau_1"].items():
        for nom, serie in (("femmes", d.femmes), ("hommes", d.hommes),
                           ("ensemble", d.stock), ("seul", d.seules)):
            assert serie[int(annee)] == round(1000 * cellules[nom]["valeur"])
    for annee, cellules in ref["03_graphique_1"].items():
        assert d.entrees[int(annee)] == round(1000 * cellules["nouveaux"]["valeur"])
    assert d.stock[2024] == 4_406_640 > d.seules[2024] == 886_130
    assert d.entrees[2024] == 258_600


def test_pyramide_et_montants_tous_pays(lecture):
    d = lecture.lire_drees(FICHIER)
    ref = json.loads(TEMOIN.read_text(encoding="utf-8"))["valeurs"]["03_graphique_3"]
    for col, sexe, serie in (("C", "F", d.reversion_seule), ("D", "F", d.cumul),
                             ("E", "H", d.cumul), ("F", "H", d.reversion_seule)):
        for classe, cellule in ref[col].items():
            age = 0 if classe == "moins_de_50" else int(classe.split("_")[0])
            assert serie[sexe, age] == abs(cellule["valeur"]) / 100
    assert somme_ordonnee(d.pyramide.values()) == pytest.approx(1.001)
    # Tableau complémentaire 3 de la fiche 5. Cellules M12, M13, M17, M18.
    assert d.montant_direct == {"F": 713, "H": 1654}
    assert d.montant_derive == {"F": 707, "H": 377}


@pytest.mark.parametrize("ancien, nouveau", [
    ("258600,personnes", "258.6,personnes"),
    ("258600,personnes", "258600,milliers"),
    (",4406640,", ",4407600,"),
    (",707.0,", ",nan,"),
    (",707.0,", ",0,"),
    ("cumul,F,90,11.8", "cumul,F,90,0.118"),
    ("2024,entrees", "2025,entrees"),
    ("2024,entrees", "2023,entrees"),
])
def test_unites_et_observations_incoherentes_refusees(lecture, tmp_path, ancien, nouveau):
    donnees = FICHIER.read_text(encoding="utf-8")
    assert ancien in donnees
    copie = tmp_path / "donnees.csv"
    copie.write_text(donnees.replace(ancien, nouveau), encoding="utf-8")
    with pytest.raises(ValueError):
        lecture.lire_drees(copie)


def test_refus_archive_non_epinglee(lecture):
    with pytest.raises(ValueError, match="Archive différente"):
        lecture.extraire(FICHIER, io.StringIO())
