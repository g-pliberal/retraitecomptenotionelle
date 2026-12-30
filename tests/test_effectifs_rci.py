"""Les personnes et les droits directs du RCI, après calage de la dépense."""

import csv
import shutil
from fractions import Fraction
from pathlib import Path

import pytest

from retraite_notionnelle import memoire
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.effectifs import EffectifsRetraites


def _serie(nom, champ):
    chemin = RACINE_DONNEES / "reference" / "regimes" / nom
    with chemin.open(encoding="utf-8") as flux:
        return {int(l["annee"]): int(l[champ])
                for l in csv.DictReader(l for l in flux if not l.startswith("#"))
                if l["caisse"] == "rci_complementaire"}


def _cibles():
    enquete = _serie("effectifs_retraites.csv", "effectifs")
    cor = _serie("retraites_projetes.csv", "retraites")
    assert set(enquete) == set(range(2013, 2025))
    assert enquete[2024] == 1_202_469 and cor[2024] == 1_175_071
    return {**enquete, **{a: Fraction(enquete[2024] * cor[a], cor[2024])
                          for a in range(2025, 2071)}}


def test_les_beneficiaires_du_rci_sont_servis_apres_le_calage():
    """Après fusion, même un bénéficiaire de plusieurs pensions du RCI
    ne compte qu'une fois. L'écart maximal admis est une demi-personne."""
    avenir = memoire.cout().avenir
    for annee, cible in _cibles().items():
        ligne = avenir.annee(annee)
        assert ligne.tetes_regimes["rci"] == pytest.approx(float(cible), abs=0.5), annee
        assert ligne.tetes_regimes["rci"] < ligne.tetes
        assert ligne.masses_regimes["rci"] > 0


def test_la_cible_est_un_effectif_distinct_du_poids_relatif():
    effectifs = EffectifsRetraites(RACINE_DONNEES)
    assert effectifs.beneficiaires_rci(2012) is None
    assert effectifs.beneficiaires_rci(2071) is None
    for annee, cible in _cibles().items():
        assert effectifs.beneficiaires_rci(annee) == pytest.approx(float(cible), abs=1e-8)
    assert effectifs.beneficiaires_rci(2070) != effectifs.effectif("rci_complementaire", 2070)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_effectifs_et_le_raccord_sans_arrondi(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_effectifs_rci import cibles_catala

    assert cibles_catala() == _cibles()


def test_z3_prouve_le_raccord(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_effectifs_rci import prouver_raccord

    prouver_raccord()


def _ponderations():
    """Même grille et mêmes comptes, avec et sans contrainte de bénéficiaires."""
    from retraite_notionnelle import Parametres, cout
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.donnees.depenses import DepensesRetraite
    from retraite_notionnelle.donnees.equilibre import ComptesRetraite
    from retraite_notionnelle.donnees.population import Population
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    parametres = Parametres()
    simulateur = SimulateurDeDonnees(parametres)
    pensionnes, _ = memoire.grille_du_cout(parametres)
    population = Population(RACINE_DONNEES)
    revalorisation = cout.RevalorisationServie(
        simulateur.pour_la_projection(),
        min(p.annee_liquidation for p in pensionnes) - cout._DEMI_TRANCHE, cout.HORIZON)
    comptes = ComptesRetraite(RACINE_DONNEES)
    depenses = DepensesRetraite(RACINE_DONNEES)

    def ponderer(avec_rci):
        tetes = cout._tetes_par_poids(pensionnes, population)
        bruts = cout._ponderation(simulateur, "effectifs", GRILLE_DU_COUT, tetes=tetes)
        return cout._poids_par_groupe(
            bruts, pensionnes, population, revalorisation, comptes.decomposition,
            depenses, simulateur.effectifs if avec_rci else None, tetes)

    return ponderer, pensionnes, population, revalorisation


def test_le_rci_redistribue_les_carrieres_sans_ajouter_de_personnes():
    from retraite_notionnelle import cout

    ponderer, pensionnes, population, revalorisation = _ponderations()
    avant, apres = ponderer(False), ponderer(True)
    assert apres(2012) == avant(2012)
    tetes = cout._tetes_par_poids(pensionnes, population)
    for annee in (2013, 2024, 2025, 2050, 2070):
        initial, corrige = avant(annee), apres(annee)
        assert min(corrige.values()) >= 0
        assert sum(corrige.values()) == pytest.approx(sum(initial.values()), abs=1e-12)
        # Conservation exacte sur la pyramide, puis à 0,002 % près après
        # réalignement des survies aux poids de la cohorte.
        def personnes(poids):
            return sum(poids[c] * n for c, n in tetes(annee).items())

        assert personnes(corrige) == pytest.approx(personnes(initial), rel=1e-12)
        reference = cout._masses(pensionnes, population, annee, initial, revalorisation)[2]
        ligne = memoire.cout().avenir.annee(annee)
        assert ligne.tetes == pytest.approx(reference[cout.TETES_TOUTES], rel=2e-5)
        cnav = cout._masses_regimes(pensionnes, population, annee, initial, revalorisation)[1]
        assert ligne.tetes_regimes["regime_general"] == pytest.approx(
            cnav["regime_general"], rel=0.002)
    # L'engagement acquis dépasse la dernière année publiée.
    assert apres(2071) == pytest.approx(apres(2070), abs=1e-12)


if __name__ == "__main__":
    # python tests/test_effectifs_rci.py — isoler le coût de la contrainte
    # sur la même grille, sans inclure sa simulation ni les contrôles.
    from statistics import median
    from time import process_time_ns

    ponderer, *_ = _ponderations()
    durees = {False: [], True: []}
    for passage in range(7):
        for avec_rci in (reversed(durees) if passage % 2 else durees):
            debut = process_time_ns()
            poids = ponderer(avec_rci)
            for annee in range(1990, 2071):
                poids(annee)
            if passage:
                durees[avec_rci].append((process_time_ns() - debut) / 1e9)
    sans, avec = map(median, durees.values())
    print(f"81 années, médiane CPU sur six passages par version. Sans contrainte RCI "
          f"{sans:.3f} s, avec {avec:.3f} s ({avec / sans - 1:+.1%}).")
