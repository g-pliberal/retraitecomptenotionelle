"""La majoration temporaire des navigants, servie par le moteur.

Les essais sont écrits sur le portage, dans
``tests/js/crpn-majoration-temporaire.test.js`` (les attendus posés à la main
sur R. 426-16-1 du code de l'aviation civile, R. 6527-46 du code des
transports, l'article 26 du décret n° 2011-1500 et les plafonds de la sécurité
sociale de chaque année) ; ce fichier les joue dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_la_majoration_des_navigants_est_servie_comme_le_texte_le_dit():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-majoration-temporaire.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
