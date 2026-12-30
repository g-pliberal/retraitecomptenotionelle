#!/usr/bin/env python3
"""Les taux de première liquidation par âge des résidents de France de 2004 à 2024.

    python scripts/fetch/drees_primo_liquidants.py
    python scripts/fetch/drees_primo_liquidants.py --fichier classeurs.zip --verifier

DREES, « Les retraités et les retraites », édition 2026 du 14 octobre 2026,
fiche 16, graphique 2. Source DREES, modèle ANCETRE, et Insee, bilan
démographique. Licence ouverte Etalab 2.0.

La feuille contient les 21 années, même si le graphique n'en montre que
quatre. Chaque taux est un pourcentage de la population de cet âge au
31 décembre. L'année moins cet âge donne l'année de naissance.

Le manifeste data/sources.yaml fournit les empreintes SHA-256 de l'archive
et du classeur. À défaut de fichier local, le script lit le miroir déclaré.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drees_panorama_classeurs as panorama  # noqa: E402
from source_locale import lire_ou_telecharger, option_fichier, telecharger  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
SORTIE = (RACINE / "docs" / "mesures" / "197"
          / "2026-12-29-les-premiers-departs-drees.csv")
TEMOIN = RACINE / "tests" / "temoins" / "drees_panorama_2026_solde.json"
AGES = range(50, 71)


def lire_taux(grille: dict) -> dict[tuple[int, int], float]:
    """Les cellules C5 à W25, après contrôle des en-têtes et de chaque valeur."""
    taux = {}
    for colonne, annee in enumerate(range(2004, 2025), start=2):
        if grille.get((3, colonne)) != annee:
            raise ValueError(f"Colonne de l'année {annee} introuvable")
        for ligne, age in enumerate(AGES, start=4):
            if grille.get((ligne, 1)) != f"{age} ans":
                raise ValueError(f"Ligne des {age} ans introuvable")
            valeur = grille.get((ligne, colonne))
            if not isinstance(valeur, (int, float)) or not 0 <= valeur <= 100:
                raise ValueError(f"Taux invalide en {annee} à {age} ans ({valeur!r})")
            taux[annee, age] = valeur
    return taux


def verifier_temoin(taux: dict[tuple[int, int], float]) -> None:
    """Les deux graphiques concordent en 2024. En 2023, chacun a sa série."""
    valeurs = json.loads(TEMOIN.read_text(encoding="utf-8"))["valeurs"]
    for age in AGES:
        for annee in (2023, 2024):
            cellule = valeurs["16_graphique_2"][str(annee)][str(age)]
            if taux[annee, age] != cellule["valeur"]:
                raise ValueError(f"Écart au graphique 2 en {annee} à {age} ans")
        if taux[2024, age] != valeurs["16_graphique_1"]["primo_ensemble_2024"][str(age)]["valeur"]:
            raise ValueError(f"Écart au graphique 1 en 2024 à {age} ans")


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    option_fichier(analyseur)
    analyseur.add_argument("--verifier", action="store_true",
                           help="Comparer au CSV du dépôt sans le réécrire.")
    options = analyseur.parse_args(argv)
    jeu = panorama._jeu()
    octets = lire_ou_telecharger(jeu["url"], telecharger, options.fichier,
                                 nom_local=jeu["fichier_local"], miroir=jeu["miroir"],
                                 sha256=jeu["sha256"])
    with zipfile.ZipFile(io.BytesIO(octets)) as archive:
        feuilles = panorama._classeur(archive, jeu, "fiche_16.xlsx")
    taux = lire_taux(feuilles["F16_Graphique 2"])
    verifier_temoin(taux)
    texte = io.StringIO()
    sortie = csv.writer(texte, lineterminator="\n")
    sortie.writerow(("annee", "age_au_31_decembre", "generation", "taux_france_pct"))
    sortie.writerows((an, age, an - age, valeur) for (an, age), valeur in taux.items())
    contenu = texte.getvalue().encode("utf-8")
    if options.verifier:
        if SORTIE.read_bytes() != contenu:
            raise SystemExit(f"Écart avec {SORTIE.relative_to(RACINE)}")
    else:
        SORTIE.write_bytes(contenu)
    print(f"{SORTIE.relative_to(RACINE)} ({len(taux)} taux)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
