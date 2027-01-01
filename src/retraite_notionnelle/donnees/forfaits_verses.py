"""Ce que l'assuré a versé en somme fixe, et ce qu'on lui a remis de même.

Jusqu'en 2003, la retraite de base des professions libérales coûtait la même
somme à tous les membres d'une profession, fixée chaque année par décret :
``legislation/forfaits_verses.csv`` la porte, avec l'ASV du médecin. De février
1991 à août 1995, chacun déduisait de sa cotisation 42 F par mois :
``legislation/remise_forfaitaire.csv``. Le compte notionnel les lit dans le paquet
(``ForfaitsVerses``, ``moteur/js/regimes.js``), et la fiche de paie après lui.
Action 199.
"""

from __future__ import annotations

import csv
from datetime import date
from functools import lru_cache
from pathlib import Path

from ..somme import somme_ordonnee
from .chargement import Fiabilite

#: La section professionnelle de chaque statut du modèle.
PROFESSIONS = {
    "cnavpl": {
        "medecin_liberal": "medecins",
        "medecin_liberal_secteur_2": "medecins",
        "chirurgien_dentiste_ou_sage_femme": "chirurgiens_dentistes",
        "sage_femme": "sages_femmes",
        "pharmacien": "pharmaciens",
        "biologiste_liberal": "pharmaciens",
        "auxiliaire_medical": "auxiliaires_medicaux",
        "veterinaire": "veterinaires",
        "agent_general_assurance": "agents_d_assurances",
        "expert_comptable": "experts_comptables",
        "notaire": "notaires",
        "notaire_alsace_moselle": "notaires",
        "officier_ministeriel": "officiers_ministeriels",
        "profession_liberale": "architectes",
        "liberal_non_reglemente": "architectes",
        "artiste_auteur": "arts_graphiques_et_plastiques",
        "auteur_dramatique": "musiciens_auteurs_et_compositeurs",
        "auteur_lyrique": "musiciens_auteurs_et_compositeurs",
    },
    "asv_conventionnes": {
        "medecin_liberal": "medecins",
        "medecin_liberal_secteur_2": "medecins",
    },
}

#: La profession dont toutes les années sont lues, et que les autres suivent.
_REFERENCE = "medecins"
_EUROS = {"F": 1.0 / 6.55957, "EUR": 1.0}

Serie = dict[int, tuple[float, Fiabilite]]


def _lignes(racine: Path, table: str) -> list[dict[str, str]]:
    chemin = racine / "reference" / "legislation" / f"{table}.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = list(csv.DictReader(l for l in flux if not l.startswith("#")))
    for ligne in lignes:
        if not ligne["texte"].strip():
            raise ValueError(f"{table} : une somme sans texte, {ligne}")
    return lignes


def _lues(racine: Path) -> dict[str, dict[str, Serie]]:
    """Les sommes de la table, en euros au centime, par régime et par profession."""
    table: dict[str, dict[str, Serie]] = {}
    for ligne in _lignes(racine, "forfaits_verses"):
        table.setdefault(ligne["regime"], {}).setdefault(ligne["profession"], {})[
            int(ligne["annee"])] = (
                round(float(ligne["montant"]) * _EUROS[ligne["monnaie"]], 2),
                Fiabilite.depuis_texte(ligne["fiabilite"]))
    return table


def remises(racine: Path) -> dict[str, dict]:
    """La remise forfaitaire de chaque régime : les statuts qui ne l'ont pas, et la
    somme de chaque année à temps plein, en euros au centime."""
    table: dict[str, dict] = {}
    for ligne in _lignes(racine, "remise_forfaitaire"):
        debut, fin = (date.fromisoformat(ligne[c]) for c in ("date_effet", "date_fin"))
        table[ligne["regime"]] = {
            "sauf": ligne["sauf"].split(),
            "montants": [[annee, round(
                ((fin.month if annee == fin.year else 12)
                 - (debut.month if annee == debut.year else 1) + 1)
                * float(ligne["montant_mensuel"]) * _EUROS[ligne["monnaie"]], 2)]
                for annee in range(debut.year, fin.year + 1)]}
    return table


def _completee(lue: Serie, reference: Serie) -> Serie:
    """La série d'une profession, chaque année sans ligne prise à celle du médecin au
    rapport des années lues voisines : la plus proche avant la première ou après la
    dernière, la moyenne des deux entre elles."""
    complete = dict(lue)
    for annee in set(reference) - set(lue):
        voisines = [max((a for a in lue if a < annee), default=None),
                    min((a for a in lue if a > annee), default=None)]
        rapports = [lue[a][0] / reference[a][0] for a in voisines if a is not None]
        complete[annee] = (
            round(reference[annee][0] * somme_ordonnee(rapports) / len(rapports), 2),
            Fiabilite.MOYENNE if len(rapports) == 2 else Fiabilite.ESTIMEE)
    return complete


def charger(racine: Path) -> dict[str, dict[str, Serie]]:
    """Par régime et par profession, la somme de chaque année pleine, en euros."""
    return {regime: {profession: _completee(serie, professions[_REFERENCE])
                     for profession, serie in professions.items()}
            for regime, professions in _lues(racine).items()}


def pour_le_paquet(racine: Path) -> dict[str, dict]:
    """Par régime, la profession de chaque statut et, pour chacune, ses années :
    la somme en euros et sa fiabilité."""
    return {regime: {
        "professions": PROFESSIONS[regime],
        "montants": {profession: [[annee, montant, int(fiabilite)]
                                  for annee, (montant, fiabilite) in sorted(serie.items())]
                     for profession, serie in sorted(professions.items())},
    } for regime, professions in sorted(charger(racine).items())}


class ForfaitsVerses:
    """Les sommes versées et remises, comme le portage les lit (``ForfaitsVerses``,
    ``moteur/js/regimes.js``) : la copie Python de la fiche de paie en vit."""

    def __init__(self, racine: Path) -> None:
        self._table = charger(racine)
        self._remises = remises(racine)

    def de(self, regime: str, annee: int, affiliation: str | None
           ) -> tuple[float, Fiabilite] | None:
        """La somme due pour une année pleine, et sa fiabilité ; ``None`` où la
        fiche du régime parle."""
        profession = PROFESSIONS.get(regime, {}).get(affiliation)
        return self._table.get(regime, {}).get(profession, {}).get(annee)

    def remise(self, regime: str, annee: int, affiliation: str | None) -> float:
        """Ce que l'assuré à temps plein déduisait de sa cotisation cette année-là."""
        lue = self._remises.get(regime)
        if lue is None or affiliation in lue["sauf"]:
            return 0.0
        return dict(lue["montants"]).get(annee, 0.0)


@lru_cache(maxsize=4)
def charger_forfaits_verses(racine: Path) -> ForfaitsVerses:
    """La table d'un dossier de données, lue une fois."""
    return ForfaitsVerses(racine)
