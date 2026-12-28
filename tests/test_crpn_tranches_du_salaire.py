"""Les deux tranches du salaire moyen des navigants, servies par le moteur.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-tranches-du-salaire.test.js``
(les attendus posés à la main sur R. 426-5 et R. 426-16-1 du code de l'aviation civile,
sur R. 6527-43 et R. 6527-44 du code des transports, sur la notice de la caisse et sur les
plafonds publiés) ; ce fichier les joue dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_le_salaire_moyen_des_navigants_se_coupe_comme_le_texte_l_ecrit():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-tranches-du-salaire.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
