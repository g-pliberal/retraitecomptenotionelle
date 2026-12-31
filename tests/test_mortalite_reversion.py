"""Contrôles du champ d'application, des générations et des deux projections."""
from __future__ import annotations

import csv
import io
from pathlib import Path
from statistics import mean

import pytest

from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee as total

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs/mesures/197"


@pytest.fixture(scope="module")
def mr():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import mortalite_reversion
        yield mortalite_reversion


@pytest.fixture(scope="module")
def sim():
    return SimulateurDeDonnees(Parametres())


def test_ages_ouverts_sans_perdre_centenaire(mr, sim):
    racine = sim.parametres.racine_donnees
    pop = Population(racine)
    etat = mr.r._etat(racine)
    ages = mr.ages_eleves(sim.mortalite, pop, etat, 2020)
    for s, poids in ages.items():
        assert min(poids.values()) > 0
        assert set(poids) == set(range(90, 120))
        assert total(poids.values()) == pytest.approx(1)
        assert poids[105] == pytest.approx(
            poids[104] * sim.mortalite.survie_annuelle(104.5, 2020, s))
    assert ages["F"][100]/ages["F"][90] > ages["H"][100]/ages["H"][90]


def test_apprentissage_et_controle_distincts(mr, sim):
    from diagnostic_mortalite_reversion import controle_veufs

    controle = controle_veufs(sim)
    assert len(controle) == 28
    assert all(l["erreur_commune"] is None for l in controle if l["annee"] < 2013)
    for s in mr.r.SEXES:
        hors = [l for l in controle if l["sexe"] == s and l["annee"] >= 2013]
        assert len(hors) == 7
        assert mean(abs(l["erreur_differentielle"]) for l in hors) < mean(
            abs(l["erreur_commune"]) for l in hors)
    avant = mr.rapports(controle, fin=2013)
    for l in controle:
        if l["annee"] >= 2013:
            l["pertes"] *= 1.1
    assert mr.rapports(controle, fin=2013) == avant


def test_retirer_les_89_ans_du_differentiel(mr):
    lignes = [dict(annee=2019, sexe=s, debut_89=100, pertes=20, attendues=15, attendues_89=5)
              for s in mr.r.SEXES]
    assert mr.rapports(lignes) == {"F": 1.5, "H": 1.5}
    with pytest.raises(ValueError):
        mr.rapports(lignes[:1])


def test_raccord_limite_a_la_reversion_en_2025(mr, sim):
    h = mr.avec_raccord(sim, mr.CENTRAL)
    table = mr.Raccord(sim.mortalite, h.exposants)
    for s, cible in (("F", 28.), ("H", 23.9)):
        survies = [table.survie_annuelle(a, 2025, s) for a in range(60, 120)]
        assert mr.esperance(survies, 1) == pytest.approx(cible, abs=1e-10)
        assert table.survie_annuelle(90, 2025, s) < sim.mortalite.survie_annuelle(90, 2025, s)
        for an in (2020, 2024, 2026, 2070):
            assert table.survie_annuelle(93.5, an, s) == sim.mortalite.survie_annuelle(93.5, an, s)


@pytest.mark.parametrize("p, cible", [([0.9, 0.8], 3), ([1.2], 0.7), ([0.8], float("nan"))])
def test_esperance_incompatible(mr, p, cible):
    with pytest.raises(ValueError):
        mr.exposant(p, cible)


@pytest.mark.parametrize("n,q", [(-1, 0.1), (10, -1), (100, float("nan"))])
def test_risque_invalide(mr, n, q):
    with pytest.raises(ValueError):
        mr.coefficient([(n, q, False), (100, 0.1, False)], 20)


def test_validation_reproduit_les_quatre_fichiers(mr, sim):
    import diagnostic_mortalite_reversion as diag

    lignes, ages = diag.diagnostic.retrospectif(sim, mortalite=mr.CENTRAL)
    variantes = list(diag.variantes(sim, lignes, ages))
    for nom, donnees in (("controle", lignes), ("ages", ages), ("veufs", diag.controle_veufs(sim)),
                         ("variantes", variantes)):
        flux = io.StringIO()
        diag.diagnostic.ecrire(flux, donnees)
        assert flux.getvalue() == (NOTE / f"2026-12-30-mortalite-{nom}.csv").read_text(encoding="utf-8")
    cles = {v["variante"]: v for v in variantes}
    assert (cles["central"]["ecart_final_90"] < cles["sans_differentielle"]["ecart_final_90"]
            < cles["sans_ex_stock"]["ecart_final_90"] < cles["temoin"]["ecart_final_90"])
    assert cles["central"]["sorties"] < total(l["sorties_drees"] for l in lignes)


def test_projection_par_defaut_sur_les_46_exercices(mr):
    from projection_activite import projeter

    with pytest.raises(ValueError):
        projeter(Parametres(), immediate=True, mortalite_commune=True)
    projection = projeter(Parametres())
    assert list(projection) == list(range(2025, 2071))
    # Le relevé garde les chiffres de sa date. Les corrections du modèle les
    # déplacent un peu ; un centième dirait que la projection a changé.
    with (NOTE / "2026-12-30-mortalite-reversion.csv").open() as fichier:
        for l, b in zip(csv.DictReader(fichier), projection.values(), strict=True):
            assert b.annee == int(l["annee"])
            assert vars(b) == pytest.approx({k: float(l[k]) for k in vars(b)}, rel=0.01)
            assert not any("cor" in k for k in vars(b))
