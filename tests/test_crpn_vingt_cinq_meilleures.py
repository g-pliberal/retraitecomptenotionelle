"""Le navigant de plus de vingt-cinq annuités : ses vingt-cinq meilleures comptent en
entier, les autres en partie, servies par le moteur.

Les essais sont écrits sur le portage, dans ``tests/js/crpn-vingt-cinq-meilleures.test.js``
(les attendus posés à la main sur la formule du salaire moyen indexé majoré, lue au Journal
officiel du 1er juillet 1995 et du 13 novembre 2011) ; ce fichier les joue dans la suite
rapide.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def test_les_annuites_au_dela_de_vingt_cinq_comptent_comme_le_texte_l_ecrit():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/crpn-vingt-cinq-meilleures.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
