"""Ce que la caisse des navigants compte des années sans vol, servi par le moteur.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-annees-sans-vol.test.js``
(les attendus posés à la main sur R. 426-13 et R. 426-14 du code de l'aviation civile,
de 1984 à 2023, sur R. 6527-28 à R. 6527-46 du code des transports, et sur les
conventions entre l'Unédic et la caisse) ; ce fichier les joue dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_les_annees_sans_vol_des_navigants_comptent_comme_le_texte_l_ecrit():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-annees-sans-vol.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
