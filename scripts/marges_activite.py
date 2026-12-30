"""Marges d'emploi et de chômage pour les 19 profils du coût.

Les cotisants par caisse donnent des poids relatifs. Les personnes en emploi
donnent le total à répartir, car une personne peut cotiser à plusieurs caisses.
Voir l'annexe 197, « Marges d'activité » pour le raccord entre millésimes.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import TYPE_CHECKING

from retraite_notionnelle.donnees.cotisants import partage_fonction_publique_etat
from retraite_notionnelle.somme import somme_ordonnee

if TYPE_CHECKING:
    from retraite_notionnelle.castypes import CasType

ANNEES = range(2024, 2071)
SECTEURS = (
    "cnav", "ircantec", "fonction_publique_etat_civile",
    "fonction_publique_etat_militaire", "cnracl", "sncf", "cnieg",
    "rci_complementaire", "msa_exploitants", "cnavpl",
)
_CAISSES = (
    "cnav", "ircantec", "fonction_publique_etat", "fspoeie", "cnracl", "sncf", "cnieg",
    "rci_complementaire", "msa_exploitants", "msa_salaries", "cnavpl", "cnbf",
)


@dataclass(frozen=True)
class Marge:
    annee: int
    cotisants: dict[str, float]  # personnes en emploi, un secteur par personne
    emploi: float
    chomeurs: float
    actifs: float
    taux_chomage: float  # fraction de la population active
    affiliations: dict[str, float]  # poids bruts par secteur avant normalisation


def secteur(cas: CasType) -> str:
    """L'unique secteur du cas dans la grille du coût."""
    if len(cas.caisses) != 1 or cas.caisses[0] not in SECTEURS:
        raise ValueError(f"Secteur absent ou ambigu pour {cas.caisses}")
    return cas.caisses[0]


def _lignes(chemin: Path):
    with chemin.open(encoding="utf-8", newline="") as fichier:
        yield from csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#"))


def _affiliations(chemin: Path) -> dict[int, dict[str, float]]:
    """Ventile la CNAV et l'État une seule fois, sans cumul base et complémentaire."""
    par_an = {an: {} for an in ANNEES}
    for ligne in _lignes(chemin):
        an, caisse = int(ligne["annee"]), ligne["caisse"]
        if an not in par_an or caisse not in _CAISSES:
            continue
        if caisse in par_an[an]:
            raise ValueError(f"Doublon de cotisants en {an} pour {caisse}")
        valeur = float(ligne["cotisants"])
        if not isfinite(valeur) or valeur < 0:
            raise ValueError(f"Cotisants invalides en {an} pour {caisse}")
        par_an[an][caisse] = valeur

    partage = partage_fonction_publique_etat()
    resultat = {}
    for an, caisses in par_an.items():
        absentes = sorted(set(_CAISSES) - caisses.keys())
        if absentes:
            raise ValueError(f"Caisses manquantes en {an} : {absentes}")
        if caisses["ircantec"] > caisses["cnav"]:
            raise ValueError(f"Ircantec supérieure à la CNAV en {an}")
        # Les contractuels sont déjà dans la CNAV. Les salariés agricoles
        # partagent le profil salarié et les avocats le profil libéral.
        caisses["cnav"] -= caisses["ircantec"]
        caisses["cnav"] += caisses.pop("msa_salaries")
        caisses["cnavpl"] += caisses.pop("cnbf")
        etat = caisses.pop("fonction_publique_etat")
        caisses.update({cle: etat * fraction for cle, fraction in partage.items()})
        # Le SRE de TRAJECTOiRE regroupe l'État et ses ouvriers. Le partage
        # du SRE entre civils et militaires s'applique avant cet ajout.
        caisses["fonction_publique_etat_civile"] += caisses.pop("fspoeie")
        resultat[an] = {cle: caisses[cle] for cle in SECTEURS}
    return resultat


def _emploi_chomage(macro: Path) -> dict[int, tuple[float, float]]:
    """Emploi en personnes et taux de chômage annuel en fraction."""
    observations = [
        float(ligne["valeur"]) * 1000
        for ligne in _lignes(macro / "rapport_emploi_retraites.csv")
        if ligne["annee"] == "2024" and ligne["indicateur"] == "emploi_interieur_milliers"
    ]
    if len(observations) != 1 or not isfinite(observations[0]) or observations[0] <= 0:
        raise ValueError("Emploi intérieur 2024 absent, dupliqué ou invalide")
    # Insee, enquête Emploi 2024. Les deux ancres de 2025 figurent dans
    # l'en-tête d'emploi_projete.csv (COR, juin 2026).
    resultat = {2024: (observations[0], 0.074), 2025: (30_600_000.0, 0.077)}
    projections = {}
    for ligne in _lignes(macro / "emploi_projete.csv"):
        an = int(ligne["annee"])
        if an not in ANNEES or an < 2026:
            continue
        if an in projections:
            raise ValueError(f"Doublon de projection d'emploi en {an}")
        projections[an] = float(ligne["croissance_emploi"]), float(ligne["taux_chomage"])

    for an in range(2026, 2071):
        if an not in projections:
            raise ValueError(f"Projection d'emploi manquante en {an}")
        croissance, taux = projections[an]
        # La croissance publiée dans le dépôt incorpore déjà l'effet du chômage.
        emploi = resultat[an - 1][0] * (1 + croissance)
        # Même contrôle des unités du taux BIT que dans gestionParametres.R.
        if not isfinite(emploi) or emploi <= 0 or not 0.01 <= taux <= 0.30:
            raise ValueError(f"Emploi ou chômage invalide en {an}")
        resultat[an] = emploi, taux
    return resultat


def lire_marges(racine_donnees: Path) -> dict[int, Marge]:
    """Construit les cibles annuelles en ne lisant que les séries d'activité."""
    reference = racine_donnees / "reference"
    affiliations = _affiliations(reference / "regimes" / "cotisants.csv")
    marges = {}
    for an, (emploi, taux) in _emploi_chomage(reference / "macro").items():
        brut = affiliations[an]
        total = somme_ordonnee(brut.values())
        if not isfinite(total) or total <= 0:
            raise ValueError(f"Total des affiliations invalide en {an}")
        cotisants = {cle: valeur / total * emploi for cle, valeur in brut.items()}
        actifs = emploi / (1 - taux)
        marges[an] = Marge(an, cotisants, emploi, actifs * taux, actifs, taux, brut)
    return marges
