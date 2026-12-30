#!/usr/bin/env python3
"""Départs anticipés, décotes et surcotes, DREES, panorama 2026, fiches 17 et 18.

    python scripts/fetch/drees_comportements.py
    python scripts/fetch/drees_comportements.py --fichier classeurs.zip --verifier

Licence ouverte Etalab 2.0. Retraités de droit direct en France ou à
l'étranger. Séparer les générations (EIR 2020, ANCETRE et EACR, ou EACR
2024 pour le tableau 1) des flux annuels par régime (EACR). Le régime
général inclut les indépendants à partir de 2020. La DREES a estimé la
part des carrières longues des exploitants en 2014. Les moyennes de
trimestres de 2024 portent sur les seuls départs avec décote ou surcote.
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
import zipfile
from math import isfinite
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drees_panorama_classeurs as panorama  # noqa: E402
from source_locale import lire_ou_telecharger, option_fichier, telecharger  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
SORTIE = (RACINE / "docs" / "mesures" / "197"
          / "2026-12-29-les-comportements-drees.csv")
GENERATIONS = (*range(1930, 1946, 2), *range(1946, 1958))
MOTIFS = (
    ("Carrière longue", "carriere_longue"),
    ("Catégorie active de la fonction publique", "categorie_active"),
    ("Motif familial", "motif_familial"),
    ("Autres motifs de départ anticipé1", "autres_motifs"),
)
CAISSES = (
    ("Régime général1", "regime_general"),
    ("MSA salariés", "msa_salaries"),
    ("MSA non-salariés", "msa_exploitants"),
    ("FPE civils", "fonction_publique_etat_civile"),
    ("CNRACL", "cnracl"),
    ("CRPCEN", "crpcen"),
    ("SNCF", "sncf"),
    ("CNIEG", "cnieg"),
    ("RATP", "ratp"),
    ("Banque de France", "banque_de_france"),
)


def _attendre(grille, ligne, colonne, attendu):
    if grille.get((ligne, colonne)) != attendu:
        raise ValueError(f"En-tête inattendu en {(ligne, colonne)}, attendu {attendu!r}")


def _valeur(grille, ligne, colonne, *, trimestres=False):
    x = grille.get((ligne, colonne))
    if (type(x) not in (int, float) or not isfinite(x)
            or not (x > 0 if trimestres else 0 <= x <= 100)):
        raise ValueError(f"Valeur invalide en {(ligne, colonne)} ({x!r})")
    return x


def anticipes(fiche):
    """Les âges légaux varient. Ne confondre aucun autre motif avec la carrière longue."""
    nom = "F18_Graphique 2"
    g = fiche[nom]
    for j, (titre, _) in enumerate(MOTIFS, 2):
        _attendre(g, 4, j, titre)
    for i, generation in enumerate(GENERATIONS, 5):
        _attendre(g, i, 1, generation)
        for j, (_, motif) in enumerate(MOTIFS, 2):
            yield generation, None, "tous_regimes", motif, _valeur(g, i, j), None, nom

    nom = "F18_Tableau 1"
    g = fiche[nom]
    if "1957" not in g[1, 1] or "carrière longue" not in g[10, 1]:
        raise ValueError("Génération ou motif du tableau 1 inattendu")
    for j, (titre, regime) in enumerate(CAISSES[3:5], 2):
        _attendre(g, 4, j, titre)
        yield 1957, None, regime, "carriere_longue", _valeur(g, 10, j), None, nom

    nom = "F18_Graphique 3"
    g = fiche[nom]
    # Avant l'intégration au régime général, la SSI a sa propre série.
    caisses = (CAISSES[0], ("SSI base1", "ssi_base"), CAISSES[1],
               ("MSA non-salariés2", "msa_exploitants"), CAISSES[3])
    for i, (titre, regime) in enumerate(caisses, 4):
        _attendre(g, i, 1, titre)
        for j, an in enumerate(range(2005, 2025), 2):
            _attendre(g, 3, j, an)
            if ((regime == "ssi_base" and an >= 2020)
                    or (regime == "fonction_publique_etat_civile" and an < 2010)):
                _attendre(g, i, j, None)
                continue
            yield None, an, regime, "carriere_longue", _valeur(g, i, j), None, nom


def majorations_minorations(fiche):
    for motif, libelle in (("decote", "décote"), ("surcote", "surcote")):
        nom = "F17_Tableau compl - " + motif.capitalize()
        g = fiche[nom]
        if ("2024" not in g[1, 1] or libelle not in g[3, 2]
                or f"trimestres de {libelle}" not in " ".join(g[3, 3].split())):
            raise ValueError(f"En-tête du tableau {nom} inattendu")
        for i, (titre, regime) in enumerate(CAISSES, 5):
            _attendre(g, i, 1, titre)
            yield (None, 2024, regime, motif, _valeur(g, i, 2),
                   _valeur(g, i, 3, trimestres=True), nom)


def extraire(fichier: Path | None) -> bytes:
    jeu = panorama._jeu()
    contenu = lire_ou_telecharger(jeu["url"], telecharger, fichier,
                                  nom_local=jeu["fichier_local"], miroir=jeu["miroir"],
                                  sha256=jeu["sha256"])
    texte = io.StringIO()
    sortie = csv.writer(texte, lineterminator="\n")
    sortie.writerow(("generation", "annee", "regime", "motif", "part_pct",
                     "trimestres_moyens", "feuille"))
    with zipfile.ZipFile(io.BytesIO(contenu)) as archive:
        sortie.writerows(anticipes(panorama._classeur(archive, jeu, "fiche_18.xlsx")))
        sortie.writerows(majorations_minorations(panorama._classeur(archive, jeu, "fiche_17.xlsx")))
    return texte.getvalue().encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    option_fichier(analyseur)
    analyseur.add_argument("--verifier", action="store_true", help="Comparer sans réécrire le CSV.")
    options = analyseur.parse_args(argv)
    contenu = extraire(options.fichier)
    if options.verifier:
        if SORTIE.read_bytes() != contenu:
            raise SystemExit(f"Écart avec {SORTIE.relative_to(RACINE)}")
    else:
        SORTIE.write_bytes(contenu)
    print(f"{SORTIE.relative_to(RACINE)} ({len(contenu.splitlines()) - 1} observations)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
