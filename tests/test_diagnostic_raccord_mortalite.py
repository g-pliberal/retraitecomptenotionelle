"""Le raccord de mortalité ne voit que e60 pour le millésime masqué."""
from __future__ import annotations

import csv
from math import sqrt
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

import pytest

from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.mortalite import DonneesMortalite

RACINE = Path(__file__).resolve().parents[1]
CONTROLE = RACINE / "docs/mesures/197/2026-12-30-mortalite-raccord.csv"


@pytest.fixture(scope="module")
def raccord():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import diagnostic_raccord_mortalite
        yield diagnostic_raccord_mortalite


@pytest.fixture(scope="module")
def mort():
    return DonneesMortalite(Parametres().racine_donnees, cache_disque=False)


@pytest.fixture(scope="module")
def lignes(raccord, mort):
    return list(raccord.diagnostic(mort))


def test_masquage_des_quotients_et_de_e65(raccord, mort):
    # La table fournie à la prévision interdit toute autre lecture. Choisir
    # 2020, dont e65 diffère nettement de la moyenne des deux années voisines.
    voisins = (2019, 2021)
    cible = mort._e60["F"].brut(2020)

    def survie(age, an, sexe):
        assert an in voisins and sexe == "F"
        return mort.survie_annuelle(age, an, sexe)

    def e65(an):
        assert an in voisins
        return mort._e65["F"].brut(an)

    masque = SimpleNamespace(survie_annuelle=survie,
                             _e60={"F": SimpleNamespace(brut={2020: cible}.__getitem__)},
                             _e65={"F": SimpleNamespace(brut=e65)})
    prevu = raccord.prevoir(masque, 2020, "F")
    assert prevu == raccord.prevoir(mort, 2020, "F")
    assert set(prevu) == set(range(60, 120))
    survivants, duree = 1., 0.
    for a, (_, q_pont, q_recale) in prevu.items():
        assert 1 - q_pont == pytest.approx(sqrt(survie(a, 2019, "F") * survie(a, 2021, "F")))
        duree += survivants * (1 - q_recale / 2)
        survivants *= 1 - q_recale
    assert duree == pytest.approx(cible.valeur, abs=1e-10)


def test_seuls_les_triplets_observes_sont_notes(lignes, mort):
    attendus = {(an, s, a) for an in range(2007, 2024) for s in ("F", "H") for a in range(60, 99)
                if a != 98 or an > 2010}
    assert len(lignes) == len(attendus) == 1318
    assert {(l["annee"], l["sexe"], l["age"]) for l in lignes} == attendus
    for l in lignes:
        assert l["q_observe"] == mort._quotients_observes[l["annee"], l["sexe"]][l["age"]]


def test_table_publiee_et_erreurs_en_points(raccord, lignes):
    with CONTROLE.open(encoding="utf-8") as f:
        for recalcule, publie in zip(lignes, csv.DictReader(f), strict=True):
            assert publie.keys() == recalcule.keys()
            assert publie["sexe"] == recalcule["sexe"]
            for cle, valeur in recalcule.items():
                if cle != "sexe":
                    assert float(publie[cle]) == pytest.approx(valeur, abs=1e-8)
            for nom in raccord.METHODES:
                q = recalcule[f"q_{nom}"]
                assert 0 <= q <= 1
                erreur = 100 * abs(q - recalcule["q_observe"])
                assert recalcule[f"erreur_{nom}_points"] == pytest.approx(erreur, abs=1.1e-10)
    ages_eleves = [l for l in lignes if l["age"] >= 90]
    assert len(ages_eleves) == 298
    for groupe in (lignes, ages_eleves):
        loi, pont, recale = (mean(l[f"erreur_{m}_points"] for l in groupe) for m in raccord.METHODES)
        assert recale < pont < loi
