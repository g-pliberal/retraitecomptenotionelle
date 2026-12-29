"""Les tests courts qu'un envoi rejoue : `scripts/tests_courts.py`.

`scripts/pousser.sh` le lance avec le filet des fichiers communs. En décembre
2026, 57 envois ont rougi `main` en touchant au calcul ou aux données, dont 17
sur un test de page que leur session n'avait pas touché (action 135) : la suite
rapide, qu'elle devait jouer, n'en a aucun. Chaque cas joue le script dans un
dépôt jetable, dont le `conftest.py` marque courts les tests qui ne se disent
pas longs.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "tests_courts.py"

#: Une règle et une page qui la dit, un fichier que GitHub refait, et une trace
#: de chaque passage, hors du dépôt.
_DEPOT = {
    "src/regle.txt": "un\n",
    "pages.txt": "un\n",
    ".gitattributes": "pages.txt -merge\n.github/durees.tsv -merge\n",
    # Ce que la suite lit pour se choisir n'est pas ce qu'un test compare.
    ".github/durees.tsv": "",
    ".gitignore": "__pycache__/\n",
    "tests/conftest.py": (
        "import os\n"
        "def pytest_configure(config):\n"
        "    config.addinivalue_line('markers', 'court: x')\n"
        "    with open(os.environ['PASSAGES'], 'a') as passages:\n"
        "        passages.write('x')\n"
        "    open('.github/durees.tsv').close()\n"
        "def pytest_collection_modifyitems(items):\n"
        "    for item in items:\n"
        "        if 'long' not in item.name:\n"
        "            item.add_marker('court')\n"),
    "tests/test_regle.py": (
        "from pathlib import Path\n\n"
        "def test_la_page_dit_la_regle():\n"
        "    assert Path('src/regle.txt').read_text() == 'un\\n'\n\n"
        "def test_long_et_casse():\n"
        "    assert Path('src/regle.txt').read_text() == 'un\\n'\n"),
    "tests/test_pages.py": (
        "from pathlib import Path\n\n"
        "def test_la_page_est_a_jour():\n"
        "    assert Path('pages.txt').read_text() == Path('src/regle.txt').read_text()\n"),
}


def _git(depot: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-c", "user.name=Essai", "-c", "user.email=e@exemple.fr",
                           *arguments], cwd=depot, capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout.strip()


def _commiter(depot: Path, fichiers: dict[str, str]) -> None:
    for nom, texte in fichiers.items():
        (depot / nom).parent.mkdir(parents=True, exist_ok=True)
        (depot / nom).write_text(texte, encoding="utf-8")
    _git(depot, "add", "-A")
    _git(depot, "commit", "--quiet", "-m", "un changement")


def _main_est_ici(depot: Path) -> None:
    _git(depot, "update-ref", "refs/remotes/origin/main", "HEAD")


@pytest.fixture
def depot(tmp_path) -> Path:
    depot = tmp_path / "depot"
    depot.mkdir()
    _git(depot, "init", "--quiet", "--initial-branch=main")
    _commiter(depot, _DEPOT)
    _main_est_ici(depot)
    return depot


def _jouer(depot: Path, **reglages: str) -> subprocess.CompletedProcess:
    environnement = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    return subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=depot, capture_output=True, text=True,
        encoding="utf-8", timeout=60,
        env={**environnement, "PASSAGES": str(depot.parent / "passages"), **reglages})


def _passages(depot: Path) -> int:
    passages = depot.parent / "passages"
    return len(passages.read_text()) if passages.exists() else 0


def test_un_test_de_page_que_le_calcul_casse_arrete_l_envoi(depot):
    """Le test long casse aussi, et ne se joue pas ; celui qui compare une page
    que GitHub refait n'arrête rien, et se dit."""
    _commiter(depot, {"src/regle.txt": "deux\n"})
    issue = _jouer(depot)
    assert issue.returncode == 1, issue.stdout + issue.stderr
    assert [ligne.split(" - ")[0] for ligne in issue.stdout.splitlines()
            if ligne.startswith(("FAILED", "ERROR"))] == [
        "FAILED tests/test_regle.py::test_la_page_dit_la_regle"]
    assert "tests/test_pages.py::test_la_page_est_a_jour" in issue.stdout
    assert "pages.txt" in issue.stdout

    _commiter(depot, {"tests/test_regle.py": _DEPOT["tests/test_regle.py"].replace("un", "deux")})
    assert _jouer(depot).returncode == 0


def test_un_envoi_qui_ne_touche_ni_au_calcul_ni_aux_pages_n_en_joue_aucun(depot):
    _commiter(depot, {"scripts/outil.py": "x = 1\n", "src/CLAUDE.md": "une consigne\n",
                      "tests/test_regle.py": "def test_casse():\n    assert False\n"})
    assert _jouer(depot).returncode == 0
    assert _passages(depot) == 0


def test_le_meme_changement_ne_se_rejoue_pas(depot):
    """`main` avance pendant l'envoi, qu'il faut relancer : le filet des fichiers
    communs se rejoue sur les deux réunis, les tests courts répondent du
    changement de la session, qui n'a pas bougé."""
    _commiter(depot, {"src/autre.txt": "deux\n"})
    assert _jouer(depot).returncode == 0
    joues = _passages(depot)
    assert joues > 0
    _git(depot, "checkout", "--quiet", "--detach", "origin/main")
    _commiter(depot, {"docs/note.md": "une autre session\n"})
    _main_est_ici(depot)
    _git(depot, "cherry-pick", "main")
    assert _jouer(depot).returncode == 0
    assert _passages(depot) == joues
    _commiter(depot, {"src/autre.txt": "trois\n"})
    assert _jouer(depot).returncode == 0
    assert _passages(depot) > joues


def test_un_rouge_que_main_porte_deja_n_arrete_pas_l_envoi(depot):
    """Celui qui a rougi `main` le répare ; les autres continuent d'envoyer."""
    _commiter(depot, {".github/etat_suite.yaml": (
        'etat: rouge\nechecs:\n  - "FAILED tests/test_regle.py::test_la_page_dit_la_regle'
        ' - AssertionError"\n'), "src/regle.txt": "deux\n"})
    _main_est_ici(depot)
    _commiter(depot, {"src/autre.txt": "x\n"})
    issue = _jouer(depot)
    assert issue.returncode == 0, issue.stdout + issue.stderr
    assert "déjà rouge sur main" in issue.stdout


_SANS_FIN = "import time\n\ndef test_sans_fin():\n    time.sleep(50)\n"


def test_des_tests_qui_n_en_finissent_pas_laissent_partir_l_envoi(depot):
    """Une machine trop chargée ne retient pas un envoi : le hook de fin de tour
    n'a que dix minutes, et GitHub joue tout."""
    _commiter(depot, {"src/autre.txt": "deux\n", "tests/test_sans_fin.py": _SANS_FIN})
    debut = time.monotonic()
    issue = _jouer(depot, TESTS_COURTS_SECONDES="3")
    assert issue.returncode == 0, issue.stdout + issue.stderr
    assert time.monotonic() - debut < 20
    assert "n'ont pas fini" in issue.stdout


def test_ce_qui_a_casse_avant_la_limite_arrete_l_envoi(depot):
    """Le 29 décembre 2026, un envoi rejoué qui cassait des pages serait parti :
    les tests n'avaient pas fini, et ce qu'ils avaient trouvé se perdait."""
    _commiter(depot, {"src/regle.txt": "deux\n", "tests/test_sans_fin.py": _SANS_FIN})
    issue = _jouer(depot, TESTS_COURTS_SECONDES="3")
    assert issue.returncode == 1, issue.stdout + issue.stderr
    assert "FAILED tests/test_regle.py::test_la_page_dit_la_regle" in issue.stdout


def test_le_tri_ne_retient_pas_un_envoi_au_dela_de_sa_limite(depot):
    """Cent échecs à rejouer un à un passeraient les dix minutes du hook."""
    _commiter(depot, {"src/regle.txt": "deux\n"})
    issue = _jouer(depot, TESTS_COURTS_TRI="0")
    assert issue.returncode == 0, issue.stdout + issue.stderr
    assert "2 tests courts en échec, non triés" in issue.stdout
