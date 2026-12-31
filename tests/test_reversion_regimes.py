"""Entrées, sorties et transferts d'âge à marges de caisse constantes."""
from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

import pytest

from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee as total

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs/mesures/197"


@pytest.fixture(scope="module")
def rev():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import reversion_regimes
        yield reversion_regimes


@pytest.fixture(scope="module")
def sim():
    return SimulateurDeDonnees(Parametres())


def test_vieillissement_sans_sortie_fictive_et_pension_annuelle(rev):
    sim = SimpleNamespace(mortalite=SimpleNamespace(survie_annuelle=lambda a, an, s: 0.8))
    o = rev.diff.Ouvertures()
    o.ouvrir("F", 75, False, False, 10, 10)
    coefficients = rev.r.Calage(1, {"F": 1, "H": 1}, 1)
    stock = {(("F", True, 70), 74): (100, 1)}
    journal = []
    _, b = rev._avancer(sim, 2025, stock, o, coefficients, {"F": 500, "H": 250}, 1, None, journal)
    assert b.stock_fin == 90
    assert b.masse_fin_meur == pytest.approx(0.86)
    assert b.masse_entrees_meur == pytest.approx(b.masse_conjoints_meur + b.masse_ex_meur)
    source, cible = (l for l in journal if l["age_min"] in (70, 75))
    assert source["sorties"] == pytest.approx(20)
    assert source["age_sortant"] == cible["age_entrant"] == 80
    assert source["stock_fin"] == cible["sorties"] == 0
    assert cible["stock_fin"] == 90
    assert cible["masse_age_entrant_meur"] == pytest.approx(0.8)


def test_seuils(rev):
    assert [rev.tranche(a) for a in (49, 54, 55, 59, 60, 89, 90, 101)] == [0, 50, 55, 55, 60, 85, 90, 90]


def test_cohortes_du_stock_et_affiliations_des_nouveaux(rev, sim):
    journal = []
    indices = dict.fromkeys(range(2025, 2028), 1.0)
    bilans, _, _ = rev.simuler(sim, indices, journal=journal)
    ages, _, _ = rev.simuler(sim, indices, regimes=False)
    assert bilans == rev.simuler(sim, indices)[0]
    for an, b in bilans.items():
        assert b.entrees == ages[an].entrees
        assert b.survivants == ages[an].survivants
        assert b.masse_entrees_meur == pytest.approx(b.masse_conjoints_meur + b.masse_ex_meur)
        assert b.entrees == pytest.approx(b.immediates_conjoints + b.immediates_ex
                                          + b.differees_conjoints + b.differees_ex)
    assert bilans[2025].stock_debut == pytest.approx(4406640)
    assert bilans[2025].masse_debut_meur == pytest.approx(38343)
    postes = {(l["caisse"], l["age_min"]): l for l in journal if l["annee"] == 2025}
    assert postes["cnav", 0]["entrees"] == 0
    assert postes["cnracl", 0]["entrees"] > 0
    assert postes["ircantec", 0]["entrees"] == 0
    assert postes["ircantec", 50]["entrees"] > 0
    assert postes["cnav", 50]["entrees"] == 0
    assert postes["cnav", 55]["entrees"] > 0
    n = total(l["stock_debut"] for (c, a), l in postes.items() if c != rev.TOUS)
    assert n == pytest.approx(8463970)
    for c, (n, _, _) in rev._stocks(sim.parametres.racine_donnees).items():
        assert total(postes[c, a]["stock_debut"] for a in rev.AGES) == pytest.approx(total(n.values()))
    # La part des pensions récentes varie selon l'âge, y compris au-delà de 55 ans.
    def ancien(c, age):
        return postes[c, age]["stock_debut"] / postes[rev.TOUS, age]["stock_debut"]
    assert ancien("erafp", 55) > ancien("erafp", 90)
    assert ancien("canssm", 55) < ancien("canssm", 90)


def test_exposition_et_part_fixe_des_jeunes(rev, sim):
    journal, fixe = [], []
    indices = dict.fromkeys(range(2025, 2071), 1.0)
    central = rev.simuler(sim, indices, journal=journal, regimes=False)[0]
    variante = rev.simuler(sim, indices, journal=fixe, regimes=False, exposition_fixe=True)[0]
    for an in indices:
        assert central[an].entrees == pytest.approx(variante[an].entrees)
    assert journal[-len(rev.AGES)]["entrees"] < fixe[-len(rev.AGES)]["entrees"]
    assert central[2070].stock_fin < variante[2070].stock_fin


@pytest.mark.parametrize("corriger", [False, True])
def test_retroprojection_sans_observation_future_ni_table_par_caisse(rev, sim, tmp_path, corriger):
    racine = sim.parametres.racine_donnees / "reference"
    for f in ("macro/reversion_drees.csv", "macro/droits_derives.csv", "regimes/pensions_moyennes.csv",
              "macro/ipc_decembre.csv", "macro/etat_matrimonial.csv", "macro/population_par_age.csv",
              "macro/population_active.csv", "macro/age_conjoncturel_depart.csv",
              "macro/reversion_beneficiaires.csv"):
        fichier = tmp_path / "reference" / f
        fichier.parent.mkdir(parents=True, exist_ok=True)
        with (racine / f).open() as lecteur, fichier.open("w") as sortie:
            for l in lecteur:
                if l.startswith("femmes_60_plus,"):
                    continue
                if f.endswith("population_par_age.csv") or not l[0].isdigit() or int(l[:4]) <= 2020:
                    sortie.write(l)
    local = SimpleNamespace(mortalite=sim.mortalite, parametres=replace(sim.parametres, racine_donnees=tmp_path))
    indices = dict.fromkeys(range(2021, 2025), 1.0)
    h = rev.mr.CENTRAL if corriger else None
    assert rev.simuler(local, indices, base=2020, mortalite=h) == rev.simuler(
        sim, indices, base=2020, mortalite=h)


def test_controle_retrospectif(rev, sim):
    from diagnostic_flux_reversion import retrospectif

    lignes, ages = retrospectif(sim)
    for nom, donnees in (("flux", lignes), ("ages", ages)):
        with (NOTE / f"2026-12-30-controle-{nom}-reversion.csv").open() as fichier:
            for l, b in zip(csv.DictReader(fichier), donnees, strict=True):
                assert b == pytest.approx({k: float(v) if v else None for k, v in l.items()})
    for k in ("entrees", "sorties", "stock"):
        avant, apres = (mean(abs(l[k+"_"+v]/l[k+"_drees"]-1) for l in lignes) for v in ("avant", "apres"))
        assert apres < avant
    assert all((l["stock_fin_drees"] is None) == (l["annee"] != 2024) for l in ages)
    avant, apres = (total(abs(l[k]-l["stock_fin_drees"]) for l in ages if l["annee"] == 2024)
                     for k in ("stock_fin_avant", "stock_fin"))
    assert apres < avant


def test_projection_a_mortalite_commune_sur_les_46_exercices(rev):
    from projection_activite import projeter

    with pytest.raises(ValueError):
        projeter(Parametres(), sans_regimes=True, immediate=True)
    projection = projeter(Parametres(), mortalite_commune=True)
    assert list(projection) == list(range(2025, 2071))
    # Le relevé garde les chiffres de sa date. Les corrections du modèle les
    # déplacent un peu ; un centième dirait que la projection a changé.
    with (NOTE / "2026-12-30-reversion-regimes.csv").open() as fichier:
        for l, b in zip(csv.DictReader(fichier), projection.values(), strict=True):
            assert b.annee == int(l["annee"])
            assert vars(b) == pytest.approx({k: float(l[k]) for k in vars(b)}, rel=0.01)
            assert not any("cor" in k for k in vars(b))


@pytest.mark.parametrize("corriger", [False, True])
def test_reversion_et_ventilation_sans_comptes_futurs_du_cor(rev, sim, tmp_path, corriger):
    from tester_independance_activite import _copie

    dossier = tmp_path / "donnees"
    assert _copie(dossier) > 0
    copie = SimulateurDeDonnees(replace(sim.parametres, racine_donnees=dossier))
    indices = {an: 1 + (an-2024)*0.01 for an in range(2025, 2071)}
    avec, sans = [], []
    h = rev.mr.CENTRAL if corriger else None
    assert rev.simuler(copie, indices, journal=sans, mortalite=h) == rev.simuler(
        sim, indices, journal=avec, mortalite=h)
    assert sans == avec
