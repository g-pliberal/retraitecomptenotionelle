"""Ce qui avertit sans bloquer (décision du propriétaire du 23 décembre 2026).

Un texte trop long ou mal formulé, une loi modifiée sans réponse depuis plus de
quatorze jours : la suite le dit, et n'arrête plus aucun envoi. Tout le reste
bloque, une erreur d'exécution de ces mêmes tests comprise.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import conftest
from test_niveaux import _fonctions

RACINE = Path(__file__).resolve().parents[1]


def _suite(dossier: Path, corps: str, github: bool = False) -> subprocess.CompletedProcess:
    """Un fichier d'essai du nom d'un test qui avertit, joué sous le vrai
    ``conftest.py``."""
    (dossier / "conftest.py").write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(RACINE / 'src')!r})\n"
        "import importlib.util\n"
        f"_s = importlib.util.spec_from_file_location('vrai', {str(RACINE / 'tests' / 'conftest.py')!r})\n"
        "_m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)\n"
        "pytest_runtest_makereport = _m.pytest_runtest_makereport\n"
        "pytest_terminal_summary = _m.pytest_terminal_summary\n", encoding="utf-8")
    (dossier / "test_consignes.py").write_text(corps, encoding="utf-8")
    env = {k: v for k, v in os.environ.items()
           if k != "GITHUB_ACTIONS" and not k.startswith("PYTEST_")}
    if github:
        env["GITHUB_ACTIONS"] = "true"
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                           "test_consignes.py"], cwd=dossier, env=env,
                          capture_output=True, text=True)


TROP_LONG = ("def test_une_consigne_tient_sous_deux_cents_lignes():\n"
             "    assert 201 < 200, 'CLAUDE.md fait 201 lignes'\n")


def test_un_texte_trop_long_avertit_sans_faire_echouer_la_suite(tmp_path):
    acheve = _suite(tmp_path, TROP_LONG)
    assert acheve.returncode == 0, acheve.stdout + acheve.stderr
    assert "CLAUDE.md fait 201 lignes" in acheve.stdout
    assert "::warning" not in acheve.stdout


def test_github_montre_l_avertissement_sur_la_course(tmp_path):
    acheve = _suite(tmp_path, TROP_LONG, github=True)
    lignes = [l for l in acheve.stdout.splitlines() if l.startswith("::warning")]
    assert len(lignes) == 1 and "CLAUDE.md fait 201 lignes" in lignes[0]


def test_une_erreur_d_execution_et_un_autre_test_bloquent_toujours(tmp_path):
    acheve = _suite(tmp_path,
                    "def test_une_consigne_tient_sous_deux_cents_lignes():\n"
                    "    raise OSError('fichier absent')\n\n"
                    "def test_autre():\n    assert False\n")
    assert acheve.returncode == 1 and "2 failed" in acheve.stdout


def test_chaque_test_qui_avertit_existe():
    assert [(f, t) for f, t in conftest.AVERTISSENT if t not in _fonctions(f)] == []
