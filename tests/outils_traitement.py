"""Le dernier traitement d'un fonctionnaire chez OpenFisca-France-Pension, à côté du nôtre.

OpenFisca ne lit le point d'indice qu'au 1er janvier : le traitement de l'année d'avant le départ
lui donne un indice, au point du 1er janvier de cette année-là, et cet indice le traitement de la
pension, au point du 1er janvier du départ. Le dépôt lit le traitement de l'année au point moyen
de ses douze mois, et la pension à celui du dernier jour de service (L. 15 du code des pensions,
``tests/test_dernier_traitement.py``). Une hausse survenue dans l'année sépare les deux ; les
témoins d'OpenFisca se confrontent, au reste, à la même précision.
"""

from __future__ import annotations

import csv
from functools import lru_cache

from retraite_notionnelle.config import RACINE_PROJET


@lru_cache(maxsize=1)
def _releves() -> list[tuple[str, float]]:
    """Chaque relèvement du point, en euros, au plus haut des indices en 1994."""
    chemin = RACINE_PROJET / "data" / "reference" / "legislation" / "point_indice_releves.csv"
    with chemin.open(encoding="utf-8") as flux:
        return [(ligne["date_effet"],
                 float(ligne["valeur"]) / (6.55957 if ligne["unite"] == "F" else 1.0))
                for ligne in csv.DictReader(l for l in flux if not l.startswith("#"))
                if not ligne["indice_maximum"]]


def point(annee: int, mois: int) -> float:
    """Le point du premier jour de ce mois."""
    return [valeur for date, valeur in _releves() if date <= f"{annee}-{mois:02d}-01"][-1]


def point_moyen(annee: int) -> float:
    """Celui des douze mois de l'année, en moyenne."""
    return sum(point(annee, mois) for mois in range(1, 13)) / 12


def du_depot_a_openfisca(depart: int) -> float:
    """Ce qui mène le traitement que le dépôt liquide au 1er janvier de cette année à celui
    d'OpenFisca : un, sans hausse dans l'année d'avant."""
    openfisca = point(depart, 1) / point(depart - 1, 1)
    return openfisca / (point(depart - 1, 12) / point_moyen(depart - 1))
