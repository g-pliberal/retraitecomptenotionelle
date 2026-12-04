"""L'ouverture du droit à la pension des navigants depuis 2012, servie par le moteur.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-ouverture-du-droit.test.js``
(les attendus posés à la main sur R. 426-11, I, et R. 426-12 du code de l'aviation
civile, rédaction de 2012, l'article 26, I du décret n° 2011-1500, et R. 6527-21 du
code des transports) ; ce fichier les joue dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_l_ouverture_du_droit_des_navigants_est_celle_du_texte():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-ouverture-du-droit.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
