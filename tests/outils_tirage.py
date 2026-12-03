"""Le tirage d'un statut qui ne se redistribue pas quand un statut naît.

``choisir`` tire, pour une place donnée, le statut dont l'empreinte avec la
place est la plus petite (hachage de rendez-vous). Ajouter un statut ne change
le tirage que des places où il l'emporte ; l'ordre de la liste n'y fait rien.
Voir ``tests/test_tirages_stables.py``.
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterable


def _empreinte(*parties) -> bytes:
    return hashlib.sha256(":".join(map(str, parties)).encode("utf-8")).digest()


def choisir(graine, *place, parmi: Iterable[str]) -> str:
    """Le statut tiré à cette place, pour cette graine."""
    return min(parmi, key=lambda code: _empreinte(graine, *place, code))
