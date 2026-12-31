"""Les relevés datés de ``docs/mesures/``, et les scripts qui les refont.

Un relevé garde les chiffres du jour que sa note commente. Une correction du
modèle déplace ceux que le script rend aujourd'hui, sans récrire ce relevé.
"""

from __future__ import annotations

import csv
from pathlib import Path


def meme_forme(texte: str, releve: Path, cles: int) -> None:
    """Le script rend encore ce relevé : les mêmes colonnes, les mêmes lignes,
    que leurs ``cles`` premières colonnes nomment, et les mêmes cases vides."""
    refait, publie = (list(csv.reader(contenu.splitlines()))
                      for contenu in (texte, releve.read_text(encoding="utf-8")))
    assert refait[0] == publie[0]
    assert [ligne[:cles] for ligne in refait] == [ligne[:cles] for ligne in publie]
    assert [[not case for case in ligne] for ligne in refait] == [
        [not case for case in ligne] for ligne in publie]
