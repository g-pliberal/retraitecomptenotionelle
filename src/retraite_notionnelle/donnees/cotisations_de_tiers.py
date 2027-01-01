"""Ce que la Sécurité sociale verse à la retraite de base pour qui ne travaille pas.

Le fonds de solidarité vieillesse, et depuis 2026 la branche vieillesse, cotise
pour le chômeur, l'appelé et le malade sur une assiette en heures de SMIC :
``legislation/cotisations_de_tiers.csv`` la date. Le compte notionnel porte cette
cotisation, lue dans le paquet (``CotisationsDeTiers``,
``moteur/js/cotisations-de-tiers.js``). Action 199.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from ..somme import somme_ordonnee
from .chargement import Fiabilite


@dataclass(frozen=True)
class Assiette:
    """Ce sur quoi un tiers cotise, depuis ``jour``, pour une année entière."""

    jour: date
    heures: float
    regimes: tuple[str, ...]
    fiabilite: Fiabilite


def charger(racine: Path) -> dict[str, tuple[Assiette, ...]]:
    """Les assiettes de chaque motif d'interruption, dans l'ordre des dates."""
    chemin = racine / "reference" / "legislation" / "cotisations_de_tiers.csv"
    table: dict[str, list[Assiette]] = {}
    with chemin.open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(l for l in flux if not l.startswith("#")):
            if not ligne["texte"].strip():
                raise ValueError(f"cotisations_de_tiers : une assiette sans texte, {ligne}")
            jour = date.fromisoformat(ligne["date_effet"])
            if jour.day != 1:
                raise ValueError(f"cotisations_de_tiers : {jour} n'ouvre pas un mois")
            for motif in ligne["motif"].split():
                table.setdefault(motif, []).append(Assiette(
                    jour, float(ligne["heures_par_an"]), tuple(ligne["regimes"].split()),
                    Fiabilite.depuis_texte(ligne["fiabilite"])))
    return {motif: tuple(sorted(lues, key=lambda a: a.jour)) for motif, lues in table.items()}


def _de_l_annee(assiettes: tuple[Assiette, ...], annee: int) -> list:
    """L'assiette d'une année, moyenne de ses douze mois, les régimes qui la
    reçoivent à sa fin et ce qu'elle vaut."""
    en_vigueur = [next((a for a in reversed(assiettes) if a.jour <= date(annee, mois, 1)), None)
                  for mois in range(1, 13)]
    return [annee, round(somme_ordonnee(a.heures for a in en_vigueur if a) / 12, 6),
            list(en_vigueur[-1].regimes), int(min(a.fiabilite for a in en_vigueur if a))]


def pour_le_paquet(racine: Path) -> dict[str, list[list]]:
    """Par motif, une ligne par année où l'assiette change ; la dernière vaut pour
    toutes les suivantes."""
    sortie: dict[str, list[list]] = {}
    for motif, assiettes in sorted(charger(racine).items()):
        lignes: list[list] = []
        for annee in range(assiettes[0].jour.year, assiettes[-1].jour.year + 2):
            lue = _de_l_annee(assiettes, annee)
            if not lignes or lignes[-1][1:] != lue[1:]:
                lignes.append(lue)
        sortie[motif] = lignes
    return sortie
