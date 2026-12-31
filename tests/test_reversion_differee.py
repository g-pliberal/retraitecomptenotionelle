"""Tester les délais, l'exposition au divorce et la projection sans les cibles."""
from __future__ import annotations

import csv
from pathlib import Path
from statistics import mean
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
        import reversion_differee
        yield reversion_differee


@pytest.fixture(scope="module")
def sim():
    return SimulateurDeDonnees(Parametres())


@pytest.mark.parametrize("hypothese", [
    {"exposition_ex": -1}, {"mois_suivant": 1.01}, {"exposition_ex": float("nan")},
    {"duree_conjoint": 0}, {"duree_ex": float("inf")}, {"duree_ex": -1},
])
def test_domaines(rev, hypothese):
    with pytest.raises(ValueError):
        rev.Hypotheses(**hypothese)


def test_date_effet_et_attente_de_la_retraite(rev):
    assert dict(rev._dates(70, 63, 1/12)) == pytest.approx({0: 11/12, 1: 1/12})
    assert dict(rev._dates(62, 62.5, 1/12)) == pytest.approx({0: 11/24, 1: 13/24})
    # Le décès en décembre n'ajoute pas une année à une demande déjà différée.
    assert dict(rev._dates(61, 63.25, 1/12)) == {2: 0.75, 3: 0.25}


def test_deux_ans_en_attente_et_deces_avant_attribution(rev):
    mort = SimpleNamespace(survie_annuelle=lambda *args: 0.9)
    # 100 ex-épouses, un quart de droit chacune.
    debut = [("F", 61, True, 2, 100, 25)]
    a, b = rev.Ouvertures(), rev.Ouvertures()
    suite = rev._avancer(mort, 2024, debut, a)
    assert a.attente["F", "deces"] == pytest.approx(10)
    assert a.attente["F", "fin"] == 90
    assert not a.effectifs["F"]
    assert rev._avancer(mort, 2025, suite, b) == []
    assert b.attente["F", "deces"] == pytest.approx(9)
    assert b.effectifs["F"] == {63: 81}
    assert b.unites["F"] == {63: 20.25}
    assert b.n["F", True, True] == 81


def test_partage_seulement_si_concurrence(rev):
    # Cinq ex, dont trois se partagent un droit avec le conjoint actuel.
    c, e = rev._partager(7, 5, 3, 0.25)
    assert (c, e) == (6.25, 2.75)
    assert c + e == 7 + 5 - 3
    assert rev._partager(0, 5, 3, 0.25) == (0, 5)
    assert rev._partager(1, 5, 3, 0.25) == (0.75, 4.25)


def test_calage_unique_conservation_et_droits_partages(rev, sim):
    indices = dict.fromkeys(range(2025, 2071), 1.0)
    bilans, _, coefs = rev.simuler(sim, indices)
    etat = rev.r._etat(sim.parametres.racine_donnees)
    drees = rev.r.lire_drees(sim.parametres.racine_donnees / "reference/macro/reversion_drees.csv")
    flux = dict(rev._calendrier(sim, etat, 2024, 2024, rev.CENTRAL))
    assert list(flux) == [2021, 2022, 2023, 2024]
    ouvertures = somme_ordonnee(coefs.attribution[s] * somme_ordonnee(v.effectifs[s].values())
                                for v in flux.values() for s in rev.r.SEXES)
    assert ouvertures == pytest.approx(somme_ordonnee(drees.entrees[a] for a in flux))
    precedent = flux[2024].detail(coefs, drees.montant_derive, 1.0).attente_fin
    assert precedent > 0
    for b in bilans.values():
        assert b.attente_debut == precedent
        precedent = b.attente_fin
        assert b.attente_fin == pytest.approx(b.attente_debut + b.mises_en_attente - b.deces_attente
                                              - b.differees_conjoints - b.differees_ex)
        assert b.attente_fin >= b.mises_en_attente - 1e-8
        assert b.entrees == pytest.approx(b.immediates_conjoints + b.immediates_ex
                                         + b.differees_conjoints + b.differees_ex)
        assert b.masse_entrees_meur == pytest.approx(b.masse_conjoints_meur + b.masse_ex_meur)
        assert b.stock_fin == pytest.approx(b.survivants + b.entrees)
        assert b.masse_fin_meur == pytest.approx(b.masse_survivante_meur + b.masse_entrees_meur)


def test_sans_ex_ni_delais_retrouve_le_modele_initial(rev, sim):
    indices = dict.fromkeys(range(2021, 2025), 1.0)
    ancien, ref, calage = rev.r.simuler(sim, indices, base=2020)
    hypothese = rev.Hypotheses(exposition_ex=0, mois_suivant=0)
    nouveau, ref2, calage2 = rev.simuler(sim, indices, base=2020, hypothese=hypothese)
    assert ref == ref2
    assert calage2.attribution == pytest.approx(calage.attribution)
    for an, b in nouveau.items():
        assert b.attente_fin == b.attente_debut == b.immediates_ex == b.differees_ex == 0
        assert {k: getattr(b, k) for k in vars(ancien[an])} == pytest.approx(vars(ancien[an]), rel=1e-12)


def test_le_prorata_change_les_euros_sans_deplacer_les_personnes(rev, sim):
    indices = dict.fromkeys(range(2025, 2031), 1.0)
    a, b = (rev.simuler(sim, indices, hypothese=rev.VARIANTES[k])[0][2030]
            for k in ("ex_court", "ex_long"))
    assert a.entrees == b.entrees
    assert a.stock_fin == b.stock_fin
    assert a.masse_ex_meur < b.masse_ex_meur
    assert a.masse_conjoints_meur > b.masse_conjoints_meur


def test_previsions_avant_lecture_des_entrees_drees(rev, sim):
    from diagnostic_reversion import retrospectif

    with (NOTE / "2026-12-30-reversion-differee-retrospective.csv").open() as fichier:
        lignes = list(csv.DictReader(fichier))
    calcul = list(retrospectif(sim, avec_delais=True))
    for l, b in zip(lignes, calcul, strict=True):
        assert b == pytest.approx({k: float(v) for k, v in l.items()})
    assert mean(abs(l["ecart_entrees_pct"]) for l in calcul) < mean(
        abs(l["ecart_entrees_avant_pct"]) for l in calcul)


def test_projection_sans_regimes_sur_les_46_exercices(rev):
    from projection_activite import projeter

    with pytest.raises(ValueError):
        projeter(Parametres(), part_fixe=True, immediate=True)
    projection = projeter(Parametres(), sans_regimes=True)
    assert list(projection) == list(range(2025, 2071))
    # Le relevé garde les chiffres de sa date. Les corrections du modèle les
    # déplacent un peu ; un centième dirait que la projection a changé.
    with (NOTE / "2026-12-30-reversion-differee.csv").open() as fichier:
        for l, b in zip(csv.DictReader(fichier), projection.values(), strict=True):
            assert b.annee == int(l["annee"])
            assert vars(b) == pytest.approx({k: float(l[k]) for k in vars(b)}, rel=0.01)
            assert not any("cor" in k for k in vars(b))
