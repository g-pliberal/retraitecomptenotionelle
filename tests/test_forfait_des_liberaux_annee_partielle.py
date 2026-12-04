"""Le forfait des complémentaires libérales, au prorata de l'année du départ.

Les essais sont écrits sur le portage, dans
``tests/js/forfait-des-liberaux-annee-partielle.test.js`` (les attendus posés
à la main sur les statuts de la CARCDSF, article 10, et les forfaits de 2025) ;
ce fichier les joue seuls dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_le_forfait_des_liberaux_suit_les_trimestres_de_l_annee_du_depart():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/forfait-des-liberaux-annee-partielle.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
