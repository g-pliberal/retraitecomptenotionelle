"""La proposition se branche sur le calcul et s'en débranche (action 200).

Les essais sont écrits sur le portage, dans
``tests/js/proposition-branchee.test.js`` : sans elle, le moteur rend les mêmes
scénarios 1 à 5 au bit près ; sous un autre nom, les mêmes montants. Ce fichier
les joue seuls dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_le_calcul_tourne_sans_la_proposition_et_sans_changer_un_resultat():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/proposition-branchee.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
