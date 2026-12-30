"""Les bénéficiaires de droit direct de l'Ircantec."""

import csv
import math
import shutil
from fractions import Fraction
from pathlib import Path

import pytest

from retraite_notionnelle.config import RACINE_DONNEES


def _serie(nom, champ):
    chemin = RACINE_DONNEES / "reference" / "regimes" / nom
    with chemin.open(encoding="utf-8") as flux:
        return {int(l["annee"]): int(l[champ])
                for l in csv.DictReader(l for l in flux if not l.startswith("#"))
                if l["caisse"] == "ircantec"}


def _cibles():
    enquete = _serie("effectifs_retraites.csv", "effectifs")
    cor = _serie("retraites_projetes.csv", "retraites")
    assert set(enquete) == set(range(2004, 2025))
    assert enquete[2024] == 2_108_941 and cor[2024] == 2_091_322
    return {**enquete, **{a: Fraction(enquete[2024] * cor[a], cor[2024])
                          for a in range(2025, 2071)}}


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_67_effectifs_de_l_ircantec(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_effectifs_rci import cibles_catala

    assert cibles_catala("ircantec") == _cibles()


def test_z3_verifie_le_raccord_et_la_demi_personne_de_l_ircantec(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_effectifs_rci import dans_la_tolerance, prouver_partage, prouver_raccord

    prouver_raccord()
    prouver_partage()
    cibles = _cibles()
    for cible in cibles.values():
        assert dans_la_tolerance(round(cible), cible)
    for signe in (-1, 1):
        limite = cibles[2024] + signe * 0.5
        assert dans_la_tolerance(limite, cibles[2024])
        assert not dans_la_tolerance(math.nextafter(limite, signe * math.inf), cibles[2024])


def test_effectifs_ircantec_sur_la_grille_complete():
    from retraite_notionnelle import memoire
    from retraite_notionnelle.donnees.effectifs import EffectifsRetraites

    avenir = memoire.cout().avenir
    effectifs = EffectifsRetraites(RACINE_DONNEES)
    for annee, cible in _cibles().items():
        ligne = avenir.annee(annee)
        assert ligne.tetes_regimes["ircantec"] == pytest.approx(float(cible), abs=0.5), annee
        assert ligne.masses_regimes["ircantec"] > 0
        assert effectifs.beneficiaires_ircantec(annee) == pytest.approx(float(cible), abs=1e-8)
    assert effectifs.beneficiaires_ircantec(2003) is None
    assert effectifs.beneficiaires_ircantec(2071) is None
    assert effectifs.beneficiaires_ircantec(2070) != effectifs.effectif("ircantec", 2070)


@pytest.mark.parametrize("souhaite, attendu", [(20, 70), (75, 75), (99, 90), (None, 90)])
def test_les_deux_complementaires_se_partagent_les_memes_personnes(souhaite, attendu):
    from retraite_notionnelle.cout import _ComplementairesSalaries

    # 100 personnes, dont dix contractuels exclusivement à l'Ircantec.
    # Les cinq qui ont déjà les deux pensions ne comptent qu'une fois.
    groupe = _ComplementairesSalaries()
    groupe.compter("contractuel_public", {"ircantec"}, 10)
    groupe.compter("titulaire", {"ircantec"}, 25)
    groupe.compter("mixte", {"ircantec", "agirc_arrco"}, 5)
    groupe.compter("prive", {"agirc_arrco"}, 60)
    groupe.compter("autre", {"rci"}, 9)
    tetes = {"ircantec": 40., "agirc_arrco": 65., "rci": 9.}
    masses = {"ircantec": 80., "agirc_arrco": 390., "rci": 10.}
    groupe.repartir(tetes, masses, 30, souhaite, pension_annuelle=2,
                    part_carrieres_entieres=1)
    assert tetes == {"ircantec": 30, "agirc_arrco": attendu, "rci": 9}
    assert masses["rci"] == 10
    assert masses["ircantec"] + masses["agirc_arrco"] == pytest.approx(470)
    assert masses["ircantec"] == 60 and masses["agirc_arrco"] == 410


def test_la_cible_peut_depasser_le_nombre_initial_mais_pas_le_groupe():
    from retraite_notionnelle.cout import _ComplementairesSalaries

    groupe = _ComplementairesSalaries(personnes=100, contractuels=10)
    tetes = {"ircantec": 20., "agirc_arrco": 80.}
    masses = {"ircantec": 40., "agirc_arrco": 480.}
    for impossible in (9, 101):
        with pytest.raises(ValueError, match="Ircantec"):
            groupe.repartir(tetes, masses, impossible, 80, pension_annuelle=2,
                            part_carrieres_entieres=1)
    with pytest.raises(ValueError, match="Pension Ircantec"):
        groupe.repartir(tetes, masses, 30, 80, pension_annuelle=20,
                        part_carrieres_entieres=1)
    groupe.repartir(tetes, masses, 30, 80, pension_annuelle=2,
                    part_carrieres_entieres=1)
    assert tetes["ircantec"] == 30
    assert masses["ircantec"] > 40
    assert sum(masses.values()) == pytest.approx(520)


def _grille():
    from retraite_notionnelle import Parametres, cout, facteurs_depense
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    parametres = Parametres()
    pensionnes, population, poids = facteurs_depense.grille_ponderee(parametres)
    simulateur = SimulateurDeDonnees(parametres)
    revalorisation = cout.RevalorisationServie(
        simulateur.pour_la_projection(), min(p.annee_liquidation for p in pensionnes)
        - cout._DEMI_TRANCHE, cout.HORIZON)

    def caisses(annee, avec_calage):
        return cout._masses_regimes(
            pensionnes, population, annee, poids(annee), revalorisation,
            effectifs=simulateur.effectifs if avec_calage else None)

    return caisses


def test_la_repartition_conserve_les_masses_et_les_autres_caisses():
    from retraite_notionnelle import memoire

    caisses = _grille()
    avenir = memoire.cout().avenir
    for annee in range(1990, 2071):
        brutes, avant = caisses(annee, False)
        masses, apres = caisses(annee, True)
        ligne = avenir.annee(annee)
        assert apres == ligne.tetes_regimes
        assert masses == pytest.approx({k: v / avenir.ancrage
                                        for k, v in ligne.masses_regimes.items()}, rel=1e-12)
        if annee < 2004:
            assert (brutes, avant) == (masses, apres)
            continue
        assert avant.keys() == apres.keys() and brutes.keys() == masses.keys()
        for k in set(avant) - {"ircantec", "agirc_arrco"}:
            assert apres[k] == avant[k] and masses[k] == brutes[k]
        # Le groupe conserve sa dépense. L'écart entre les deux droits
        # directs et cette dépense ne va plus aux retraités Agirc-Arrco.
        ecart = ligne.ecart_complementaires / avenir.ancrage
        if annee < 2018:
            assert ecart == 0
        assert (masses["ircantec"] + masses["agirc_arrco"] + ecart
                == pytest.approx(brutes["ircantec"] + brutes["agirc_arrco"], rel=1e-14))
        if annee == 2018:
            assert apres["agirc_arrco"] == 11_657_834
        if annee == 2024:
            assert apres["agirc_arrco"] == 12_795_748
            assert apres["ircantec"] < avant["ircantec"]
            assert masses["ircantec"] < brutes["ircantec"]
        if annee == 2070:
            assert apres["ircantec"] > avant["ircantec"]
            # Seules les carrières entières équivalentes restent exclusives.
            # L'écart passe de 9,98 % à 7,08 % sous le COR.
            assert 0.92 * 21_629_287 < apres["agirc_arrco"] < 21_629_287


if __name__ == "__main__":
    # python tests/test_effectifs_ircantec.py — sur la même grille, après le
    # calcul des poids, comparer l'agrégation annuelle avec et sans partage.
    from statistics import mean, median
    from time import process_time_ns

    caisses = _grille()
    durees = {False: [], True: []}
    effectifs = {False: {}, True: {}}
    for passage in range(7):
        for partage in (reversed(durees) if passage % 2 else durees):
            debut = process_time_ns()
            for annee in range(1990, 2071):
                _, tetes = caisses(annee, partage)
                if passage == 0:
                    effectifs[partage][annee] = tetes["ircantec"]
            if passage:
                durees[partage].append((process_time_ns() - debut) / 1e9)
    sans, avec = map(median, durees.values())
    print(f"81 années, médiane CPU sur six passages par version. Sans partage "
          f"{sans:.3f} s, avec {avec:.3f} s ({avec / sans - 1:+.1%}).")
    cor = _serie("retraites_projetes.csv", "retraites")
    for partage, serie in effectifs.items():
        ecart = mean(abs(serie[a] / cor[a] - 1) for a in range(2025, 2071))
        print(f"{'Avec' if partage else 'Sans'} partage, {serie[2024]:.0f} bénéficiaires "
              f"en 2024 et {serie[2070]:.0f} en 2070. Écart relatif absolu moyen au COR "
              f"de 2025 à 2070 de {ecart:.2%}.")
