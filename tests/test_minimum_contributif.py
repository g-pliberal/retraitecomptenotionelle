"""Les essais du minimum contributif, écrits sur le portage dans ``tests/js/``.

Leurs attendus sont posés sur les textes, jamais sur ce que le moteur rend :

* ``cumul-des-minimums`` — la limite du cumul des minimums, du 1er décembre 1984
  au 31 décembre 2003 : les dix exemples chiffrés de la circulaire ministérielle
  n° 84/22, puis des carrières entières, sur les anciens articles L. 173-2 et
  R. 173-6 à R. 173-14 du code de la sécurité sociale ;
* ``avpf-au-minimum`` — les trimestres de parent au foyer et d'aidant que la
  majoration compte depuis septembre 2023, à son seuil et à son calcul
  (L. 351-10, D. 351-2-2, circulaires Cnav n° 2005/30, 2009/17 et 2024/28).

Ce fichier les joue seuls dans la suite rapide, que l'essai de tout le dossier ne
tient pas.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("essai", ["cumul-des-minimums", "avpf-au-minimum"])
def test_le_minimum_contributif_suit_les_textes(essai):
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", f"tests/js/{essai}.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]
