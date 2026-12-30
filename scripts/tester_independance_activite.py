"""Recalculer 2025–2070 sans les dépenses ni les retraités futurs du COR.

    python scripts/tester_independance_activite.py

Chaque calcul part dans son propre processus, sans mémoire du modèle. La copie
conserve les marges d'activité, le PIB, les durées et le transfert FSV de 2025.
Le test contrôle aussi le paquet de données sur lequel Node recalcule les droits.
"""

from __future__ import annotations

import csv
import os
import shutil
import sys
from dataclasses import replace
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from retraite_notionnelle.config import Parametres, RACINE_DONNEES


TABLES = (
    "macro/comptes_retraite.csv",
    "macro/comptes_retraite_variantes.csv",
    "macro/decomposition_depense_retraite.csv",
    "macro/part_droits_derives.csv",
    "regimes/comptes_regimes.csv",
    "regimes/comptes_complementaires.csv",
    "regimes/retraites_projetes.csv",
)
CROISSANCE = "macro/croissance_depense_retraite.csv"


def _copie(destination: Path) -> int:
    """Couper aussi les soldes et les ressources des variantes et des caisses."""
    shutil.copytree(RACINE_DONNEES, destination, ignore=shutil.ignore_patterns(
        "brut", "agregats.json", "equilibre.json", "certification.json"))
    total = 0
    for table in (*TABLES, CROISSANCE):
        chemin = destination / "reference" / table
        with chemin.open(encoding="utf-8", newline="") as flux:
            lecteur = csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))
            lignes = list(lecteur)
        if table == CROISSANCE:
            gardees = [ligne for ligne in lignes if ligne["grandeur"] == "pib_volume"]
        else:
            gardees = [ligne for ligne in lignes if int(ligne["annee"]) <= 2024]
        if len(gardees) == len(lignes):
            raise AssertionError(f"Aucune ligne supprimée dans {table}")
        total += len(lignes) - len(gardees)
        with chemin.open("w", encoding="utf-8", newline="") as flux:
            sortie = csv.DictWriter(flux, fieldnames=lecteur.fieldnames)
            sortie.writeheader()
            sortie.writerows(gardees)
    return total


def _calcul(racine: Path | None):
    os.environ["CALCULS_SANS_MEMOIRE"] = "1"
    if racine is not None:
        # Détecter un accès à la table d'origine même si sa lecture ne change
        # pas le résultat (par exemple une racine implicite dans un chargeur).
        originales = {RACINE_DONNEES / "reference" / t for t in (*TABLES, CROISSANCE)}
        originales.update(RACINE_DONNEES / "derive" / t for t in ("agregats.json", "equilibre.json"))

        def garde(evenement, arguments):
            if evenement == "open" and isinstance(arguments[0], (str, bytes, os.PathLike)):
                chemin = Path(os.fsdecode(arguments[0])).resolve()
                if chemin in originales:
                    raise AssertionError(f"Lecture hors de la copie : {chemin}")

        sys.addaudithook(garde)

    from projection_activite import projeter
    from retraite_notionnelle import memoire, pont

    if racine is None:
        return projeter(Parametres())

    attendu = pont.paquet_des_donnees(racine)
    demander = pont._demander
    operations = set()

    def verifier(demande, paquet):
        if paquet != attendu:
            raise AssertionError("Le moteur utilise un autre paquet que celui de la copie")
        operations.update(demande)
        return demander(demande, paquet)

    with memoire.modele_modifie(), patch.object(pont, "_demander", verifier):
        resultat = projeter(replace(Parametres(), racine_donnees=racine))
    if not {"carrieres_de_la_grille", "grille_du_cout"} <= operations:
        raise AssertionError(f"Les droits n'ont pas été recalculés, appels reçus {operations}")
    return resultat


def main() -> None:
    with TemporaryDirectory() as dossier:
        copie = Path(dossier) / "data"
        total = _copie(copie)
        with get_context("spawn").Pool(2, maxtasksperchild=1) as processus:
            original, expurge = processus.map(_calcul, (None, copie), chunksize=1)
    annees = set(range(2025, 2071))
    if original.keys() != annees or expurge.keys() != annees:
        raise AssertionError("L'horizon doit couvrir exactement 2025 à 2070")
    for an in sorted(annees):
        if original[an] != expurge[an]:
            raise AssertionError(f"Écart en {an} : {original[an]!r} ≠ {expurge[an]!r}")
    print(f"{total} lignes retirées, droits recalculés, {len(annees)} années strictement identiques.")


if __name__ == "__main__":
    main()
