"""Le greffon qui répartit la suite sur les cœurs
(``retraite_notionnelle/pytest_parallele.py``) : des fichiers entiers et
lourds, visés seuls, se répartissent comme la suite ; un cas précis ou un
fichier léger reste en série. Et la suite se découpe en tranches, une par
travail de la course de GitHub (``--tranche 2/4``, action 135)."""

from __future__ import annotations

import os
import re
import subprocess
import sys

import pytest

from retraite_notionnelle import pytest_parallele as greffon


def test_seuls_les_fichiers_entiers_et_lourds_se_repartissent(tmp_path):
    lourd = tmp_path / "test_lourd.py"
    lourd.write_text("#" * (greffon.POIDS_REPARTI + 1), encoding="utf-8")
    leger = tmp_path / "test_leger.py"
    leger.write_text("# une règle", encoding="utf-8")
    assert greffon._lourdes([str(lourd)])
    assert greffon._lourdes([str(tmp_path)])
    assert not greffon._lourdes([str(leger)])
    assert not greffon._lourdes([f"{lourd}::test_quelconque"])


# -- la suite en tranches (action 135) ----------------------------------------


def test_les_tranches_se_partagent_les_fichiers_selon_leur_duree():
    """Le fichier le plus long d'abord, chacun dans la tranche la moins
    chargée, la première à égalité. Posé à la main sur cinq fichiers de 10, 7,
    5, 4 et 3 secondes, en deux tranches : a (10) ; b (7) ; c avec b (12) ;
    d avec a (14) ; e avec b et c (15). Soit 14 et 15 secondes."""
    durees = {f"tests/{nom}.py": (s, s) for nom, s in zip("abcde", (10, 7, 5, 4, 3))}
    assert greffon.repartir(sorted(durees), durees, 2) == {
        "tests/a.py": 1, "tests/d.py": 1,
        "tests/b.py": 2, "tests/c.py": 2, "tests/e.py": 2}


def test_un_fichier_sans_duree_connue_pese_une_seconde():
    """Un fichier né depuis la dernière mesure, ou une suite jamais mesurée :
    une seconde chacun, et les fichiers se suivent alors d'une tranche à
    l'autre, dans l'ordre de leurs noms."""
    fichiers = [f"tests/{nom}.py" for nom in "abcde"]
    assert greffon.repartir(fichiers, {}, 2) == {
        "tests/a.py": 1, "tests/b.py": 2, "tests/c.py": 1, "tests/d.py": 2, "tests/e.py": 1}
    # Deux secondes pèsent plus qu'un fichier inconnu, qui pèse plus qu'une demie.
    assert greffon.repartir(["tests/n.py", "tests/a.py", "tests/z.py"],
                            {"tests/z.py": (2, 2), "tests/a.py": (0.5, 0.5)}, 3) == {
        "tests/z.py": 1, "tests/n.py": 2, "tests/a.py": 3}


def test_les_tranches_s_equilibrent_avec_et_sans_memoire_des_calculs():
    """Le 23 décembre 2026, pesées sans mémoire, les tranches d'une course qui
    l'avait reprise tenaient de 93 à 309 secondes. Posé à la main : sans
    mémoire, a tient tout le temps d'une moitié, c et d de l'autre ; avec, b
    tient la sienne et a ne pèse rien. Sans mémoire seule, a serait seul, et b,
    c et d ensemble : 20 secondes sur 20. Sur les deux, b va avec a : 10 et 10
    des deux côtés."""
    durees = {"tests/a.py": (10, 0), "tests/b.py": (0, 10), "tests/c.py": (5, 5),
              "tests/d.py": (5, 5)}
    assert greffon.repartir(sorted(durees), durees, 2) == {
        "tests/a.py": 1, "tests/b.py": 1, "tests/c.py": 2, "tests/d.py": 2}


def test_les_durees_se_lisent_d_un_tableau_a_deux_mesures():
    """Sans mémoire des calculs, puis avec ; une ligne qui n'en a qu'une, d'un
    tableau d'avant, vaut pour les deux."""
    texte = "# fichier\tsans\tavec\ntests/a.py\t12\t4\n\ntests/b.py\t3\n"
    assert greffon.lire_durees(texte) == {"tests/a.py": (12.0, 4.0), "tests/b.py": (3.0, 3.0)}


def test_la_garde_se_partage_sur_ce_que_durent_ses_propres_tests():
    """La garde des présomptions ne joue que les tests rapides, sans aucune
    mémoire : pesée sur ce que chaque fichier entier tient dans la suite, une
    de ses deux machines a joué 352 secondes et l'autre 224, le 30 décembre
    2026. Elle a sa mesure, la troisième ; un fichier qu'elle n'a pas encore
    mesuré se pèse comme dans la suite."""
    texte = "tests/a.py\t12\t4\t7\ntests/b.py\t3\t2\n"
    assert greffon.lire_durees(texte) == {"tests/a.py": (12.0, 4.0), "tests/b.py": (3.0, 2.0)}
    assert greffon.lire_durees(texte, garde=True) == {
        "tests/a.py": (7.0, 7.0), "tests/b.py": (3.0, 2.0)}


@pytest.mark.parametrize("choix", ["0/2", "3/2", "1", "a/b", "1/0"])
def test_une_tranche_mal_dite_arrete_la_suite(choix):
    """Une tranche hors de ses bornes ne jouerait aucun test, et dirait vert."""
    with pytest.raises(pytest.UsageError):
        greffon.lire_tranche(choix)


class _Config:
    def __init__(self, racine, tranche):
        self.rootpath, self._tranche, self.ecartes = racine, tranche, []
        self.hook = self

    def getoption(self, nom, defaut=None):
        return self._tranche if nom == "tranche" else defaut

    def pytest_deselected(self, items):
        self.ecartes += items


class _Test:
    def __init__(self, nodeid):
        self.nodeid = nodeid


def test_chaque_test_se_joue_dans_une_tranche_et_une_seule(tmp_path):
    """Les tranches d'une course jouent ensemble toute la suite, chaque test
    une fois, et tous les tests d'un fichier dans la même, pour que les
    calculs qu'ils partagent ne se fassent qu'une fois. Les durées se lisent
    dans ``.github/durees_suite.tsv``, que la course écrit."""
    (tmp_path / ".github").mkdir()
    (tmp_path / greffon.DUREES).write_text(
        "tests/test_a.py\t10\ntests/test_b.py\t7\ntests/test_c.py\t5\n", encoding="utf-8")
    noms = ["tests/test_a.py::test_1", "tests/test_b.py::test_1", "tests/test_b.py::T::test_2",
            "tests/test_c.py::test_1[x]", "tests/test_d.py::test_1"]
    joues = {}
    for rang in (1, 2):
        tests = [_Test(nom) for nom in noms]
        config = _Config(tmp_path, f"{rang}/2")
        greffon.pytest_collection_modifyitems(config, tests)
        joues[rang] = [t.nodeid for t in tests]
        assert sorted(joues[rang] + [t.nodeid for t in config.ecartes]) == sorted(noms)
    # a (10), puis b (7), c avec b (12), et d, inconnu (1), avec a (11).
    assert joues == {1: [noms[0], noms[4]], 2: noms[1:4]}
    # Sans tranche, rien ne s'écarte.
    tests = [_Test(nom) for nom in noms]
    config = _Config(tmp_path, None)
    greffon.pytest_collection_modifyitems(config, tests)
    assert len(tests) == len(noms) and not config.ecartes


@pytest.mark.parametrize("decalees, attendu", [
    ("", [["test_b.py::test_b"], ["test_c.py::test_c", "test_d.py::test_d"]]),
    ("1", [["test_c.py::test_c"], ["test_b.py::test_b", "test_d.py::test_d"]])])
def test_les_tranches_de_la_garde_se_partagent_les_seuls_tests_rapides(
        tmp_path, decalees, attendu):
    """La garde des présomptions joue ``-m rapide`` en tranches : le partage se
    fait entre les tests que ``-m`` a choisis. Fait avant ce choix, il
    donnerait ici les trois fichiers rapides à la même machine : a, lent, vaut
    10 secondes, et b, c et d, rapides, 5, 4 et 1. Sous ses présomptions, ils
    se pèsent à sa mesure à elle : 2, 6 et 3."""
    (tmp_path / ".github").mkdir()
    (tmp_path / greffon.DUREES).write_text(
        "test_a.py\t10\t10\ntest_b.py\t5\t5\t2\ntest_c.py\t4\t4\t6\n"
        "test_d.py\t1\t1\t3\n", encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]\nmarkers =\n    rapide\n", encoding="utf-8")
    for nom, marque in {"a": "", "b": "@pytest.mark.rapide\n",
                        "c": "@pytest.mark.rapide\n", "d": "@pytest.mark.rapide\n"}.items():
        (tmp_path / f"test_{nom}.py").write_text(
            f"import pytest\n\n{marque}def test_{nom}():\n    pass\n", encoding="utf-8")
    joues = []
    for rang in (1, 2):
        sortie = subprocess.run(
            [sys.executable, "-m", "pytest", "-p", "retraite_notionnelle.pytest_parallele",
             "-p", "no:cacheprovider", "-n0", "-m", "rapide", "--tranche", f"{rang}/2", "-v"],
            cwd=tmp_path, capture_output=True, text=True, check=True,
            env=os.environ | {greffon.PRESOMPTIONS_DECALEES: decalees}).stdout
        joues.append(re.findall(r"test_\w\.py::test_\w", sortie))
    assert joues == attendu
