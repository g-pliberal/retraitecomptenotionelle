"""Ce que prouvent les tests : leurs étiquettes, et le compte qu'en fait le
tableau de bord (``scripts/etiquettes.py`` ; action 194)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))

import conftest  # noqa: E402
import etiquettes  # noqa: E402

MODULE = '''
import pytest

pytestmark = pytest.mark.autre_modele("OpenFisca-France-Pension")


def test_des_deux_cotes():
    pass


@pytest.mark.lecture
def test_du_texte():
    pass


@pytest.mark.parametrize("annee", [2024, 2025])
@pytest.mark.exterieure("CNBF, barème du 16 janvier 2015", pension="cnbf")
def test_de_la_caisse(annee):
    pass
'''


def _ecrire(dossier: Path, nom: str, texte: str) -> Path:
    (dossier / nom).write_text(texte, encoding="utf-8")
    return dossier


def test_l_etiquette_la_plus_proche_du_test_l_emporte(tmp_path):
    lues = {e.test: e for e in etiquettes.lire(_ecrire(tmp_path, "test_un.py", MODULE))}
    assert lues["test_des_deux_cotes"].etiquette == "autre_modele"
    assert lues["test_des_deux_cotes"].source == "OpenFisca-France-Pension"
    assert lues["test_du_texte"].etiquette == "lecture"
    caisse = lues["test_de_la_caisse"]
    assert (caisse.etiquette, caisse.source, caisse.pension) == (
        "exterieure", "CNBF, barème du 16 janvier 2015", "cnbf")


def test_un_test_sans_etiquette_ne_prouve_rien(tmp_path):
    """Ce qui n'est pas dit ne se compte pas pour une preuve : un test neuf
    est notre lecture du texte tant qu'il ne nomme pas qui l'a contredit."""
    (lue,) = etiquettes.lire(_ecrire(tmp_path, "test_un.py", "def test_neuf():\n    pass\n"))
    assert (lue.etiquette, lue.source, lue.pension) == ("lecture", None, None)


@pytest.mark.parametrize("marque, faute", [
    ('exterieure()', "nomme sa source"),
    ('exterieure("la caisse")', "nomme sa source"),
    ('autre_modele()', "nomme sa source"),
    ('exterieure("CNBF, barème du 16 janvier 2015", pension="inconnu")', "régime inconnu"),
    ('exterieure("CNBF, barème du 16 janvier 2015", sur="cnbf")', "argument inconnu : sur"),
    ('photo("CNBF, barème du 16 janvier 2015")', "ne prend pas de source"),
])
def test_une_etiquette_mal_dite_se_refuse(tmp_path, marque, faute):
    texte = f"import pytest\n\n\n@pytest.mark.{marque}\ndef test_neuf():\n    pass\n"
    (erreur,) = etiquettes.controler(
        etiquettes.lire(_ecrire(tmp_path, "test_un.py", texte)), {"cnbf"})
    assert erreur.startswith("test_un.py::test_neuf : ") and faute in erreur


def test_chaque_etiquette_du_depot_est_bien_dite():
    assert etiquettes.controler(etiquettes.lire(), etiquettes.regimes()) == []


def test_pytest_connait_chaque_etiquette(pytestconfig):
    """``python -m pytest -m exterieure`` ne joue que les preuves extérieures."""
    connues = {ligne.split(":")[0].split("(")[0] for ligne in pytestconfig.getini("markers")}
    assert set(etiquettes.ETIQUETTES) <= connues
    assert sorted(conftest.ETIQUETTES) == sorted(etiquettes.ETIQUETTES)


def _exemple(attendu: dict, **champs) -> dict:
    return {"id": "un_exemple", "attendu": attendu, **champs}


def test_une_pension_entiere_se_compte_au_regime_qui_la_sert():
    exemples = [
        _exemple({"taux_liquidation": 0.5, "pension_base_sur_sam": 0.5}),
        _exemple({"pension_regime_general_mensuelle": 873.53},
                 ecart_connu={"modele": {"pension_regime_general_mensuelle": 870.0}}),
        _exemple({"pensions_annuelles_des_regimes": {"ieg": 12020.76, "agirc_arrco": 0.0}}),
        _exemple({"prestation_rafp": {"forme": "rente", "rente_annuelle": 302.4}}),
        # Ni l'une ni l'autre ne donne une pension : un âge, un droit fermé.
        _exemple({"age_ouverture": 62.0}),
        _exemple({"prestation_rafp": {"forme": "non_ouverte", "age_legal": 63.25}}),
    ]
    marquees = [etiquettes.Etiquette("test_un.py", "test_de_la_caisse", "exterieure",
                                     "CNBF, barème du 16 janvier 2015", "cnbf")]
    # En euros, en part du salaire, retrouvées : une part de salaire ne dit
    # rien du salaire de référence, la moitié du calcul.
    assert etiquettes.pensions_entieres(exemples, marquees) == {
        "regime_general": [1, 1, 1], "ieg": [1, 0, 1], "rafp": [1, 0, 1], "cnbf": [1, 0, 1]}


def test_un_regime_fondu_se_compte_a_celui_qui_l_a_repris():
    """L'Agirc et l'Arrco ont fusionné le 1er janvier 2019 (accord du 17
    novembre 2017) : leurs pensions sont de l'Agirc-Arrco, et s'y comptent."""
    import tableau_de_bord

    assert tableau_de_bord.chez_le_repreneur(
        {"agirc": [17, 0, 13], "unirs": [1, 0, 1], "agirc_arrco": [2, 0, 2],
         "cps_polynesie": [4, 0, 4]},
        {"agirc": "agirc_arrco", "unirs": "arrco", "arrco": "agirc_arrco",
         "agirc_arrco": None, "cps_polynesie": None},
        {"agirc_arrco"}) == {"agirc_arrco": [20, 0, 16], "cps_polynesie": [4, 0, 4]}


def test_le_tableau_de_bord_compte_les_preuves_et_non_les_tests_verts():
    import tableau_de_bord

    texte = "\n".join(tableau_de_bord.preuves_exterieures(
        {"regime_general": [0, 2, 1], "carpimko_complementaire": [1, 0, 1],
         "cps_polynesie": [4, 0, 4]},
        {"exterieure": 95, "autre_modele": 150, "photo": 20, "lecture": 8000},
        noms={"regime_general": ("Cnav", "base_prive"), "agirc_arrco": ("Agirc-Arrco", "x"),
              "carpimko_complementaire": ("Carpimko", "liberal"),
              "cps_polynesie": ("Polynésie", "base_prive")},
        retraites={"cnav": 600.0, "agirc_arrco": 300.0, "cnavpl_complementaire": 100.0},
        caisses={"regime_general": ["cnav"], "agirc_arrco": ["agirc_arrco"]}))
    assert ("**7 pensions entières** comparées à celles que quelqu'un d'autre publie, "
            "6 retrouvées ; 5 en euros") in texte
    # Un régime pèse par ses retraités, et ne compte que comparé en euros.
    assert "servent 10 % des pensions" in texte
    assert "| Cnav | 600 | **aucune** | 2 | 1 |" in texte
    assert "| Agirc-Arrco | 300 | **aucune** |  |  |" in texte
    assert "| complémentaires des libéraux | 100 | 1 |  | 1 |" in texte
    assert "| hors de l'enquête de la DREES |  | 4 |  | 4 |" in texte
    assert "**95 tests** sur 8\u202f265" in texte
