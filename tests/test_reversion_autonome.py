"""Passage annuel des survivants, des couples et des droits dérivés."""
from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs/mesures/197"


@pytest.fixture(scope="module")
def rev():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import reversion_autonome
        yield reversion_autonome


@pytest.fixture(scope="module")
def simulateur():
    return SimulateurDeDonnees(Parametres())


def test_une_cloture_sans_double_compte(rev):
    sim = SimpleNamespace(mortalite=SimpleNamespace(survie_annuelle=lambda a, an, s: 0.8))
    # Les dix nouvelles rentes rejoignent les quatre-vingts droits survivants
    # au même âge. Leurs montants diffèrent et doivent s'ajouter.
    stock = {("F", 74): (100, 1)}
    entrees = {"F": {75: 10}, "H": {}}
    coefs = rev.Calage(1, {"F": 1, "H": 1}, 1)
    fin, ligne = rev._passage(sim, 2025, stock, entrees, coefs, {"F": 500, "H": 250}, 1)
    assert ligne.stock_fin == 90
    assert fin["F", 75] == pytest.approx((90, 0.86))
    assert ligne.masse_entrees_meur == pytest.approx(0.06)
    assert ligne.reversion_meur == pytest.approx(0.93)
    assert ligne.pension_entree_eur == 6000


def test_extinction_et_absence_de_veuvages(rev):
    sim = SimpleNamespace(mortalite=SimpleNamespace(survie_annuelle=lambda *args: 0.0))
    coefs = rev.Calage(1, {"F": 1, "H": 1}, 1)
    fin, bilan = rev._passage(sim, 2025, {("F", 90): (4, 0.1)}, {"F": {}, "H": {}},
                               coefs, {"F": 500, "H": 250}, 1)
    assert not fin
    assert bilan.stock_fin == bilan.masse_fin_meur == bilan.pension_entree_eur == 0
    assert bilan.reversion_meur == 0.05


def test_un_couple_deux_survivants_ou_aucun(rev, simulateur):
    etat = rev._etat(simulateur.parametres.racine_donnees)
    # En l'absence de décès féminins, les seuls droits ouverts vont aux femmes.
    # Les décès doubles de la même année n'engendrent aucun nouveau stock.
    for survie_f, survie_h in ((1, 0), (0, 0), (0, 1)):
        sim = SimpleNamespace(parametres=simulateur.parametres, mortalite=SimpleNamespace(
            survie_annuelle=lambda age, an, s: survie_f if s == "F" else survie_h))
        flux = rev._couples(sim, etat, 2020, tendance=False)[2020]
        couples = somme_ordonnee(etat[2020, a, "H", "marie"] for a in range(60, 91))
        assert somme_ordonnee(flux["F"].values()) == pytest.approx(couples * survie_f)
        assert somme_ordonnee(flux["H"].values()) == pytest.approx(couples * survie_h)


def test_calage_et_indices(rev, simulateur):
    indices = dict.fromkeys(range(2025, 2071), 1.0)
    bilans, reference, coefficients = rev.simuler(simulateur, indices)
    assert reference == pytest.approx((38343 + 36550.9 * 119.95 / 118.39) / 2)
    assert coefficients.attribution["F"] > 1  # facteur d'extension du champ
    n, m = 4406640, 38343
    for b in bilans.values():
        assert b.stock_debut == pytest.approx(n)
        assert b.masse_debut_meur == pytest.approx(m)
        assert 0 < b.survivants <= b.stock_debut
        assert 0 < b.masse_survivante_meur <= b.masse_debut_meur
        assert 0 < b.entrees_femmes < b.entrees
        assert 0 < b.femmes_fin < b.stock_fin
        assert b.stock_fin == b.survivants + b.entrees
        assert b.masse_fin_meur == b.masse_survivante_meur + b.masse_entrees_meur
        assert b.reversion_meur == pytest.approx((m + b.masse_fin_meur) / 2)
        n, m = b.stock_fin, b.masse_fin_meur
    indices[2070] = 2.0
    choc, _, _ = rev.simuler(simulateur, indices)
    assert all(choc[a] == bilans[a] for a in range(2025, 2070))
    assert choc[2070].stock_fin == bilans[2070].stock_fin
    assert choc[2070].masse_survivante_meur == bilans[2070].masse_survivante_meur
    assert choc[2070].masse_entrees_meur == 2 * bilans[2070].masse_entrees_meur


@pytest.mark.parametrize("indices", [{}, {2026: 1}, {2025: 0}, {2025: float("nan")}])
def test_indices_invalides(rev, simulateur, indices):
    with pytest.raises(ValueError):
        rev.simuler(simulateur, indices)


def test_retrospective_aveugle_aux_reversions_de_2021_a_2024(rev, simulateur, tmp_path):
    from diagnostic_reversion import retrospectif
    import reversion_differee
    projection = dict.fromkeys(range(2021, 2025), 1)
    ref = rev.simuler(simulateur, projection, base=2020)
    racine = simulateur.parametres.racine_donnees
    for f in ("macro/reversion_drees.csv", "macro/droits_derives.csv", "regimes/pensions_moyennes.csv",
              "macro/ipc_decembre.csv", "macro/etat_matrimonial.csv", "macro/population_par_age.csv",
              "macro/population_active.csv", "macro/age_conjoncturel_depart.csv"):
        nom = Path("reference") / f
        fichier = tmp_path / nom
        fichier.parent.mkdir(parents=True, exist_ok=True)
        with (racine / nom).open() as lecteur, fichier.open("w") as sortie:
            for l in lecteur:
                if f.endswith("population_par_age.csv") or not l[0].isdigit() or int(l[:4]) <= 2020:
                    sortie.write(l)
    local = SimpleNamespace(mortalite=simulateur.mortalite,
                            parametres=replace(simulateur.parametres, racine_donnees=tmp_path))
    assert rev.simuler(local, projection, base=2020) == ref
    assert reversion_differee.simuler(local, projection, base=2020) == reversion_differee.simuler(
        simulateur, projection, base=2020)
    with (NOTE / "2026-12-30-reversion-retrospective.csv").open() as fichier:
        for l, b in zip(csv.DictReader(fichier), retrospectif(simulateur), strict=True):
            assert b == pytest.approx({k: float(v) for k, v in l.items()})


def test_projection_immediate_reproduit_les_46_services(rev):
    from projection_activite import projeter
    previsions = projeter(Parametres(), immediate=True)
    assert list(previsions) == list(range(2025, 2071))
    # Le relevé garde les chiffres de sa date. Les corrections du modèle les
    # déplacent un peu ; un centième dirait que la projection a changé.
    with (NOTE / "2026-12-30-reversion-autonome.csv").open() as fichier:
        for l, b in zip(csv.DictReader(fichier), previsions.values(), strict=True):
            assert b.annee == int(l["annee"])
            for k, v in vars(b).items():
                assert v == pytest.approx(float(l[k]), rel=0.01)
