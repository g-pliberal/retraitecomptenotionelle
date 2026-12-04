"""La décote des navigants de 2012 à 2021, servie par le moteur.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-decote-2012.test.js``
(les attendus posés à la main sur R. 426-11, II, A du code de l'aviation civile,
rédaction du 1er janvier 2012, l'article 26, II du décret n° 2011-1500 et les
plafonds de la sécurité sociale de chaque année) ; ce fichier les joue dans la
suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_la_decote_des_navigants_de_2012_a_2021_est_celle_du_texte():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-decote-2012.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
