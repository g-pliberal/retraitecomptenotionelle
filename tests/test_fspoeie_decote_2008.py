"""La décote des ouvriers de l'État dont le droit s'ouvre en 2008 : 0,325 %.

Les essais sont écrits sur le portage, dans ``tests/js/fspoeie-decote-2008.test.js``
(les attendus posés à la main sur l'article 50, III du décret n° 2004-1056,
versions de 2004 et de 2011, et l'article 66, III de la loi n° 2003-775) ; ce
fichier les joue dans la suite rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_la_decote_2008_des_ouvriers_de_l_etat_est_celle_du_decret():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/fspoeie-decote-2008.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
