"""Stocks, entrées et montants bruts de réversion du Panorama DREES 2026.

    python scripts/extraire_reversion_drees.py ARCHIVE.zip > reversion_drees.csv

Fiches 3 et 5, France et étranger. La pyramide est arrondie au dixième
de point par cellule. Elle décrit le stock de fin 2024. Les montants EIR
de 2020 comprennent les majorations pour trois enfants ou plus.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from zipfile import ZipFile

from retraite_notionnelle.somme import somme_ordonnee

# data/sources.yaml, drees_panorama_retraites_2026_classeurs.
SHA256 = "ec7503f813b0a7e38b76c6aade302afa482f927e7d83386922be0522aaf64911"
AGES = (0, *range(50, 91, 5))  # 0 = moins de 50 ans, 90 = 90 ans ou plus
SEXES = ("F", "H")
CHAMPS = ("annee", "indicateur", "sexe", "age_min", "valeur", "unite", "fiabilite")
COLONNES = (("F", "reversion_seule"), ("F", "cumul"), ("H", "cumul"), ("H", "reversion_seule"))


@dataclass(frozen=True)
class ReversionDrees:
    stock: dict[int, int]
    femmes: dict[int, int]
    hommes: dict[int, int]
    seules: dict[int, int]
    entrees: dict[int, int]
    cumul: dict[tuple[str, int], float]
    reversion_seule: dict[tuple[str, int], float]
    montant_direct: dict[str, float]
    montant_derive: dict[str, float]

    @property
    def pyramide(self):
        """Fraction du total des bénéficiaires, tous sexes, avant normalisation."""
        return {k: v + self.cumul[k] for k, v in self.reversion_seule.items()}


def extraire(archive: Path, sortie):
    from fetch.lecture_xlsx import feuilles

    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Archive différente du Panorama DREES 2026 épinglé")
    with ZipFile(archive) as fichier:
        fiche = feuilles(fichier.read("fiche_03.xlsx"))
        pensions = feuilles(fichier.read("fiche_05.xlsx"))["F05-Tableau 3 compl"]

    sortie.write("""# Pensions de droit dérivé, tous régimes, France et étranger
# source_id: drees_panorama_retraites_2026_classeurs
# unite: personnes, pour cent du stock ou euros bruts par mois
# fiabilite:
#   haute : Panorama DREES 2026, EIR et modèle ANCETRE.
#
# Fiche 3, tableau 1 et graphique 1. Stock au 31 décembre (dont réversion
# seule) et nouveaux bénéficiaires de l'année. Ruptures de série en 2008,
# 2012, 2016 et 2020 au changement de source.
# Fiche 3, graphique 3. Pyramide du stock de fin 2024 par sexe, avec
# ou sans pension propre. Les parts arrondies totalisent 100,1 %.
# age_min = 0 pour les moins de 50 ans, 90 pour les 90 ans ou plus.
# Fiche 5, tableau 3 complémentaire. Droit direct et droit dérivé moyens
# des bénéficiaires d'une réversion fin 2020, majorations pour enfants incluses.
#
# Refaire avec scripts/extraire_reversion_drees.py sur l'archive du manifeste.
""")
    csvsortie = csv.writer(sortie, lineterminator="\n")
    csvsortie.writerow(CHAMPS)
    stock = fiche["F03_Tableau 1"]
    flux = fiche["F03_Graphique 1"]
    for an in range(2004, 2025):
        i = an - 1999
        # En 2020 le renvoi de note est accolé au millésime. Les ruptures
        # du graphique concernent les vagues EIR de 2008, 2012, 2016, 2020.
        if stock[i, 1] != ("20201" if an == 2020 else an):
            raise ValueError(f"Année du stock DREES inattendue en {an}")
        for j, (indicateur, sexe) in enumerate((
                ("stock", "F"), ("stock", "H"), ("stock", "ensemble"), ("seules", "ensemble")), 2):
            csvsortie.writerow((an, indicateur, sexe, "", round(stock[i, j] * 1000), "personnes", "haute"))
        if an > 2004:
            if flux[an - 2003, 1] != (f"{an} 1" if an in (2008, 2012, 2016, 2020) else an):
                raise ValueError(f"Année des entrées DREES inattendue en {an}")
            n = round(flux[an - 2003, 2] * 1000)
            csvsortie.writerow((an, "entrees", "ensemble", "", n, "personnes", "haute"))

    pyramide = fiche["F03_Graphique 3"]
    for i, age in enumerate(AGES, 4):
        for j, (sexe, nature) in enumerate(COLONNES, 2):
            # Le signe négatif place les barres des femmes à gauche sur le graphique.
            part = pyramide[i, j] * (-1 if sexe == "F" else 1)
            csvsortie.writerow((2024, nature, sexe, age, part or 0.0, "pour_cent", "haute"))
    # Colonne M du classeur, bénéficiaires d'un droit dérivé, tous pays.
    for ligne, sexe in ((11, "F"), (16, "H")):
        for i, montant in enumerate(("montant_direct", "montant_derive"), ligne):
            csvsortie.writerow((2020, montant, sexe, "", pensions[i, 12], "euros_mensuels", "haute"))


def lire_drees(chemin: Path, *, fin=2024) -> ReversionDrees:
    """Lire les effectifs en personnes et convertir les pourcentages en fractions."""
    if fin not in (2020, 2024):
        raise ValueError("Millésime DREES de référence invalide")
    cellules = {}
    with chemin.open(encoding="utf-8", newline="") as flux:
        lignes = csv.DictReader(x for x in flux if not x.startswith("#"))
        if tuple(lignes.fieldnames or ()) != CHAMPS:
            raise ValueError("Colonnes inattendues pour les réversions DREES")
        for l in lignes:
            if fin == 2020 and int(l["annee"]) > fin:
                continue
            cle = (int(l["annee"]), l["indicateur"], l["sexe"], l["age_min"], l["unite"])
            v = float(l["valeur"])
            if cle in cellules or not isfinite(v) or v < 0 or l["fiabilite"] != "haute":
                raise ValueError(f"Valeur invalide ou dupliquée pour {cle}")
            cellules[cle] = v

    def lire(an, indicateur, sexe, unite, age=""):
        cle = (an, indicateur, sexe, str(age), unite)
        if cle not in cellules:
            raise ValueError(f"Observation manquante pour {cle}")
        return cellules.pop(cle)

    def personnes(serie, sexe="ensemble"):
        valeurs = {}
        for an in range(2005 if serie == "entrees" else 2004, fin + 1):
            n = lire(an, serie, sexe, "personnes")
            if n <= 0 or not n.is_integer():
                raise ValueError(f"Effectif invalide pour {serie} en {an}")
            valeurs[an] = int(n)
        return valeurs

    def parts(nature):
        if fin < 2024:
            return {}
        return {(s, a): lire(2024, nature, s, "pour_cent", a) / 100 for s in SEXES for a in AGES}

    def euros(nature):
        return {s: lire(2020, nature, s, "euros_mensuels") for s in SEXES}

    d = ReversionDrees(personnes("stock"), personnes("stock", "F"), personnes("stock", "H"),
                       personnes("seules"), personnes("entrees"), parts("cumul"),
                       parts("reversion_seule"), euros("montant_direct"), euros("montant_derive"))
    if cellules:
        raise ValueError(f"Observation inattendue {next(iter(cellules))}")
    if min(d.montant_derive.values()) <= 0:
        raise ValueError("Montant de droit dérivé nul")
    for an, n in d.stock.items():
        # Effectifs arrondis à la dizaine, séparément par sexe et au total.
        if abs(d.femmes[an] + d.hommes[an] - n) > 10 or d.seules[an] > n or d.entrees.get(an, 0) > n:
            raise ValueError(f"Effectifs de réversion incohérents en {an}")
    if fin == 2020:
        return d
    for sexe, nombres in (("F", d.femmes), ("H", d.hommes)):
        part = somme_ordonnee(v for (s, _), v in d.pyramide.items() if s == sexe)
        if abs(part - nombres[2024] / d.stock[2024]) > 0.01:
            raise ValueError(f"Pyramide de réversion incohérente pour {sexe}")
    return d


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("archive", type=Path)
    extraire(analyseur.parse_args().archive, sys.stdout)
