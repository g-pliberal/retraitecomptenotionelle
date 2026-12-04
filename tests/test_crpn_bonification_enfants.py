"""La bonification pour enfants des navigants, servie par le moteur.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-bonification-enfants.test.js``
(les attendus posés à la main sur R. 426-16-1 du code de l'aviation civile, dans ses
rédactions de 1984, 2005 et 2013, et R. 6527-45 du code des transports, et sur les
barèmes 2026 de la caisse) ; ce fichier les joue dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_la_bonification_pour_enfants_des_navigants_est_celle_du_texte():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-bonification-enfants.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
