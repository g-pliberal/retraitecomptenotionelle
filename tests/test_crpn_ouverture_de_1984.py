"""L'ouverture du droit à la pension des navigants de 1984 à 1995, et sa minoration.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-ouverture-de-1984.test.js``
(les attendus posés à la main sur R. 426-15-1, R. 426-15-2 et R. 426-18 du code de
l'aviation civile, rédactions du 1er juillet 1984) ; ce fichier les joue dans la suite
rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_l_ouverture_des_navigants_de_1984_est_celle_du_texte():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-ouverture-de-1984.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
