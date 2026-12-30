"""Contrôles hors réseau des fiches DREES 17 et 18 du panorama 2026."""
import csv
import json
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def extraction():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts" / "fetch"))
        import drees_comportements
        yield drees_comportements


@pytest.fixture(scope="module")
def releve(extraction):
    with extraction.SORTIE.open(encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    index = {}
    for ligne in lignes:
        assert bool(ligne["generation"]) != bool(ligne["annee"])
        axe = "generation" if ligne["generation"] else "annee"
        cle = axe, int(ligne[axe]), ligne["regime"], ligne["motif"]
        assert cle not in index
        assert 0 <= float(ligne["part_pct"]) <= 100
        assert bool(ligne["trimestres_moyens"]) == (ligne["motif"] in ("decote", "surcote"))
        index[cle] = ligne
    assert len(index) == 192
    return index


def test_les_motifs_de_depart_anticipe_restent_distincts(releve):
    publies = {an for axe, an, regime, _ in releve if axe == "generation" and regime == "tous_regimes"}
    assert publies == {*range(1930, 1946, 2), *range(1946, 1958)}
    parts = {motif: float(ligne["part_pct"]) for (axe, an, regime, motif), ligne in releve.items()
             if (axe, an, regime) == ("generation", 1957, "tous_regimes")}
    assert parts == {"carriere_longue": 24.5, "categorie_active": 7.0,
                     "motif_familial": 1.1, "autres_motifs": 2.9}
    for regime, pct in (("fonction_publique_etat_civile", 14), ("cnracl", 18)):
        case = releve["generation", 1957, regime, "carriere_longue"]
        assert float(case["part_pct"]) == pct
    assert ("generation", 1957, "regime_general", "carriere_longue") not in releve


def test_les_flux_reproduisent_les_effectifs_de_la_cnav_sans_ajouter_la_ssi(extraction, releve):
    annees = {(an, regime) for axe, an, regime, motif in releve
              if axe == "annee" and motif == "carriere_longue"}
    assert {an for an, regime in annees if regime == "ssi_base"} == set(range(2005, 2020))
    assert {an for an, regime in annees if regime == "fonction_publique_etat_civile"} == set(range(2010, 2025))
    assert len(annees) == 90
    temoin = extraction.RACINE / "tests" / "temoins" / "drees_eacr_tables_2026.json"
    h = json.loads(temoin.read_text(encoding="utf-8"))["conditions_liquidation"]["series"]
    cnav = h["0015"]["flux"]["ensemble"]["2024"]
    assert cnav["ensemble"] == 648346
    part = releve["annee", 2024, "regime_general", "carriere_longue"]["part_pct"]
    assert float(part) / 100 * cnav["ensemble"] == pytest.approx(113096, abs=1e-8)
    for motif in ("decote", "surcote"):
        part = releve["annee", 2024, "regime_general", motif]["part_pct"]
        assert round(100 * cnav[motif] / cnav["ensemble"], 1) == float(part)


def test_les_vingt_taux_et_trimestres_retrouvent_les_tableaux_complementaires(extraction, releve):
    temoin = extraction.RACINE / "tests" / "temoins" / "drees_panorama_2026_solde.json"
    valeurs = json.loads(temoin.read_text(encoding="utf-8"))["valeurs"]
    for motif in ("decote", "surcote"):
        tableau = valeurs["17_tableau_" + motif]
        for (_, regime), ligne in zip(extraction.CAISSES, tableau["valeurs"], strict=True):
            case = releve["annee", 2024, regime, motif]
            assert case["feuille"] == tableau["feuille"]
            assert (float(case["part_pct"]), float(case["trimestres_moyens"])) == tuple(ligne[:2])


def test_le_lecteur_refuse_les_mauvaises_colonnes_et_les_valeurs_manquantes(extraction):
    nom = "F17_Tableau compl - Decote"
    grille = {(1, 1): "2024", (3, 2): "avec décote", (3, 3): "trimestres de décote",
              (5, 1): "Régime général1", (5, 2): 13.4, (5, 3): 10.3}
    assert next(extraction.majorations_minorations({nom: grille})) == (
        None, 2024, "regime_general", "decote", 13.4, 10.3, nom)
    for cellule, faux in (((3, 2), "surcote"), ((5, 1), "CNRACL"), ((5, 2), 101), ((5, 3), None)):
        with pytest.raises(ValueError):
            next(extraction.majorations_minorations({nom: grille | {cellule: faux}}))


def test_la_verification_refuse_une_archive_differente_du_manifeste(extraction, tmp_path):
    archive = tmp_path / "classeurs.zip"
    archive.write_bytes(b"archive non conforme")
    with pytest.raises(ValueError, match="empreinte"):
        extraction.main(["--fichier", str(archive), "--verifier"])


def test_verifier_signale_un_fichier_perime_sans_le_reecrire(extraction, tmp_path, monkeypatch):
    destination = tmp_path / "releve.csv"
    monkeypatch.setattr(extraction, "RACINE", tmp_path)
    monkeypatch.setattr(extraction, "SORTIE", destination)
    monkeypatch.setattr(extraction, "extraire", lambda fichier: b"nouveau\n")
    destination.write_bytes(b"ancien\n")
    with pytest.raises(SystemExit, match="Écart"):
        extraction.main(["--verifier"])
    assert destination.read_bytes() == b"ancien\n"
    assert extraction.main([]) == 0
    assert extraction.main(["--verifier"]) == 0
