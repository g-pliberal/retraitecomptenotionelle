"""Reprendre les stocks de réversion des 19 caisses de la fiche 3 DREES.

    python scripts/extraire_stocks_reversion.py ARCHIVE.zip > stocks_reversion.csv

L'archive est celle du Panorama DREES 2026 utilisée par extraire_reversion_drees.
Les quatre colonnes d'effectifs sont arrondies séparément à la dizaine.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
from math import isclose, isfinite
from pathlib import Path
from zipfile import ZipFile

from extraire_reversion_drees import SHA256
from fetch.lecture_xlsx import feuilles

CAISSES = {
    "Régime général2": "cnav",
    "Agirc-Arrco3": "agirc_arrco",
    "MSA salariés": "msa_salaries",
    "MSA non-salariés": "msa_exploitants",
    "MSA non-salariés complémentaire": "msa_exploitants_complementaire",
    "SSI complémentaire": "rci_complementaire",
    "FPE civils1": "fonction_publique_etat_civile",
    "FPE militaires": "fonction_publique_etat_militaire",
    "CNRACL1": "cnracl",
    "Ircantec": "ircantec",
    "RAFP": "erafp",
    "FSPOEIE": "fspoeie",
    "CNIEG": "cnieg",
    "SNCF": "sncf",
    "RATP": "ratp",
    "CRPCEN": "crpcen",
    "Banque de France": "banque_de_france",
    "CANSSM": "canssm",
    "Enim": "enim",
}
ANNEES = (2023, 2019, 2014)
ABSENCES = {("banque_de_france", 2014), ("canssm", 2014), ("enim", 2014), ("enim", 2019)}
ENTETES = {
    (1, 1): "Tableau 2 complémentaire. Effectifs de bénéficiaires d’une pension de droit dérivé, "
            "cumulée ou non avec une pension de droit direct dans le régime, par régime de retraite, fin 2024",
    (3, 2): "Effectifs (en milliers)",
    (3, 6): "Évolution (ensemble, en %)",
    (4, 2): "Femmes",
    (4, 3): "Hommes",
    (4, 4): "Ensemble",
    (4, 5): "dont bénéficiaires d’une pension de droit dérivé seule dans le régime",
    (4, 6): "2023-2024",
    (4, 7): "2019-2024",
    (4, 8): "2014-2024",
    (5, 1): "Bénéficiaires d'un droit dérivé,\ntous régimes1",
}
CHAMPS = ("caisse", "femmes", "hommes", "ensemble", "seules",
          "evolution_2023_pct", "evolution_2019_pct", "evolution_2014_pct", "fiabilite")


def _nombre(valeur, echelle, precision, caisse):
    if not isinstance(valeur, (float, int)) or not isfinite(valeur):
        raise ValueError(f"Valeur manquante ou invalide pour {caisse}")
    v = valeur * echelle
    arrondi = round(v, precision)
    if not isclose(v, arrondi, abs_tol=1e-8, rel_tol=0):
        raise ValueError(f"Précision inattendue pour {caisse}")
    return arrondi


def lire_tableau(grille):
    """Indice de ligne et de colonne à partir de zéro, comme lecture_xlsx."""
    for position, attendu in ENTETES.items():
        if str(grille.get(position, "")).strip() != attendu:
            raise ValueError(f"Intitulé ou unité inattendu à la position {position}")
    lignes = []
    for i, (nom, caisse) in enumerate(CAISSES.items(), 6):
        if grille.get((i, 1)) != nom:
            raise ValueError(f"Régime inattendu à la ligne {i + 1}, attendu {nom}")
        effectifs = [int(_nombre(grille.get((i, j)), 1000, -1, caisse)) for j in range(2, 6)]
        femmes, hommes, ensemble, seules = effectifs
        if min(effectifs) < 0 or seules > ensemble or abs(femmes + hommes - ensemble) > 10:
            raise ValueError(f"Effectifs incohérents pour {caisse}")
        evolutions = []
        for j, an in enumerate(ANNEES, 6):
            v = grille.get((i, j))
            if (caisse, an) in ABSENCES and v is None:
                evolutions.append("")
                continue
            taux = _nombre(v, 1, 1, caisse)
            if taux <= -100 or (caisse, an) in ABSENCES:
                raise ValueError(f"Évolution inattendue pour {caisse} depuis {an}")
            evolutions.append(taux)
        lignes.append((caisse, *effectifs, *evolutions, "haute"))
    return lignes


def extraire(archive: Path, sortie):
    donnees = archive.read_bytes()
    if hashlib.sha256(donnees).hexdigest() != SHA256:
        raise ValueError("Archive différente du Panorama DREES 2026 épinglé")
    with ZipFile(io.BytesIO(donnees)) as fichier:
        fiche = feuilles(fichier.read("fiche_03.xlsx"), ("F03_Tableau 2 compl",))
    lignes = lire_tableau(fiche["F03_Tableau 2 compl"])
    sortie.write("""# Bénéficiaires d'un droit dérivé par régime au 31 décembre 2024
# source_id: drees_panorama_retraites_2026_classeurs
# unite: personnes et évolutions cumulées du stock en pour cent
# fiabilite:
#   haute : Panorama DREES 2026, fiche 3, tableau 2 complémentaire, EACR et ANCETRE.
#
# Résidents en France et à l'étranger, vivants au 31 décembre, hors
# versements forfaitaires uniques. Une personne peut figurer dans plusieurs
# régimes. Chaque effectif est arrondi séparément à la dizaine.
# seules compte les bénéficiaires sans droit direct dans la même caisse.
# Les variations vont de la fin de l'année indiquée à fin 2024.
# Une cellule vide indique un taux non publié. À la MSA non-salariés,
# les données antérieures à 2015 excluent les résidents des DROM.
#
# Refaire avec scripts/extraire_stocks_reversion.py sur l'archive du manifeste.
""")
    tableau = csv.writer(sortie, lineterminator="\n")
    tableau.writerow(CHAMPS)
    tableau.writerows(lignes)


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("archive", type=Path)
    extraire(analyseur.parse_args().archive, sys.stdout)
