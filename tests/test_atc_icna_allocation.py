"""L'allocation temporaire complémentaire des ICNA, servie par le moteur.

Les essais sont écrits sur le portage, dans
``tests/js/atc-icna-allocation.test.js`` (les attendus posés à la main sur la
loi n° 89-1007, article 6-1, et les arrêtés de l'indemnité spéciale de
qualification : dossier du projet ``architecture/atc-icna/``) ; ce fichier les
joue seuls dans la suite rapide, que l'essai de tout le dossier ne tient pas.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_l_allocation_des_icna_est_servie_comme_le_texte_le_dit():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/atc-icna-allocation.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
