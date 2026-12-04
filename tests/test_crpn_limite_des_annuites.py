"""La limite des annuités de la pension des navigants, servie par le moteur.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-limite-des-annuites.test.js``
(les attendus posés à la main sur R. 426-16-1 du code de l'aviation civile, dans ses
rédactions de 1984 et de 2012, R. 426-5, d, et R. 6527-40 du code des transports) ; ce
fichier les joue dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_la_limite_des_annuites_des_navigants_est_celle_du_texte():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-limite-des-annuites.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
