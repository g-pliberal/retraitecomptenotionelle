"""Le forfait gradué de la CNBF, dans les cotisations que les droits portent.

Les essais sont écrits sur le portage, dans
``tests/js/forfait-gradue-de-la-cnbf-dans-les-droits.test.js`` (les attendus
posés à la main sur le barème de la caisse : L. 652-7, le forfait selon
l'ancienneté ; L. 652-8, le quart remis l'année d'un accouchement) ; ce
fichier les joue seuls dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_les_droits_portent_le_forfait_gradue_de_la_cnbf():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/forfait-gradue-de-la-cnbf-dans-les-droits.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
