"""Les tables du droit de la caisse de retraite du personnel navigant (CRPN),
lues dans l'index LEGI du dépôt, rédaction par rédaction.

    python scripts/fetch/dila_index.py legi --mettre-a-jour   # l'index à jour
    python scripts/fetch/dila_legi_crpn.py                    # écrit le fichier
    python scripts/fetch/dila_legi_crpn.py --verifier         # dit s'il est à jour

Le fichier, `data/reference/legislation/crpn_par_version.csv`, porte ce que
chaque rédaction écrit elle-même, SANS FUSION (note de décision 0009, second
rectificatif) : les versions des fiches de la CRPN y désignent leurs lignes
par la date d'effet de la rédaction, son article et le paramètre. Les
rédactions lues sont celles de `REDACTIONS`, par leur identifiant LEGI :

* l'article 26 du décret n° 2011-1500, dans ses deux rédactions : les
  annuités d'ouverture de 2012 à 2019 (I), l'âge, les annuités et leur somme
  qui font le taux plein de 2012 à 2020 (II), les annuités du taux plein à
  cinquante-cinq ans, par année d'effet de 2022 à 2025 puis par génération
  (III), le coefficient de la première tranche de 2012 à 2020 (IV) ;
* R. 426-5 du code de l'aviation civile : les coefficients des tranches de
  2005, les valeurs « a » et « b » du salaire moyen indexé majoré depuis
  2012 ; R. 426-16-1-1 et R. 6527-44 : les tranches en plafonds ; R. 6527-41 :
  « b » ;
* R. 426-8, D. 6527-14 et D. 6527-15 : les taux d'appel des cotisations ;
* R. 426-18 : les coefficients de minoration d'avant cinquante ans.

La date d'effet d'une rédaction est celle que sa disposition d'application,
que LEGI porte en tête, écrit (« applicables aux pensions prenant effet à
compter du 1er janvier 2022 »), même antérieure à son entrée dans la base ;
à défaut, sa date de début dans la base. Une clé est une année d'effet, un
exercice, une génération ou un âge ; la ligne vaut de `cle` inclus à
`cle_fin` exclu, `2100` quand le texte ne borne pas.

Ce que le fichier ne porte pas, faute de texte dans l'index : les valeurs de
« a » de R. 6527-40, dans un tableau annexé que LEGI ne reproduit pas ; les
formules que le Journal officiel publie en image (le salaire moyen indexé
majoré, le coefficient TV, le coefficient d'anticipation de R. 426-18-1).
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sqlite3
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
INDEX = RACINE / "data" / "brut" / "dila" / "legi.sqlite"
SORTIE = RACINE / "data" / "reference" / "legislation" / "crpn_par_version.csv"

SANS_FIN = 2100
GENERATION_SANS_DEBUT = 1900
COLONNES = ("entree_en_vigueur", "id_legi", "article", "parametre", "cle_nom", "cle",
            "cle_fin", "valeur", "fiabilite")

MOIS = {"janvier": 1, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
        "juillet": 7, "août": 8, "septembre": 9, "octobre": 10, "novembre": 11,
        "décembre": 12}
NOMBRES = {"un": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
           "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "cinquante": 50, "soixante": 60}

DATE = r"(\d{1,2})(?:er)?\s+(" + "|".join(MOIS) + r")\s+(\d{4})"
APPLICATION = re.compile(
    r"^Conformément[^.]*?ces dispositions[^.]*?(?:à compter du|entrent en vigueur le)\s+"
    + DATE)


def _nombre(texte: str) -> float:
    return float(texte.replace(" ", "").replace(" ", "").replace(",", "."))


def date_d_effet(debut: str, texte: str) -> str:
    """La date que la disposition d'application en tête du texte écrit, ou
    sa date de début dans la base."""
    trouve = APPLICATION.search(texte.strip())
    if trouve is None:
        return debut
    jour, mois, annee = trouve.groups()
    return f"{int(annee):04d}-{MOIS[mois]:02d}-{int(jour):02d}"


def age_en_lettres(texte: str) -> float:
    """« cinquante et un ans et 6 mois » -> 51,5."""
    trouve = re.fullmatch(r"\s*(.+?) ans(?: et (\S+) mois)?\s*", texte)
    if trouve is None:
        raise ValueError(f"âge illisible : {texte!r}")
    annees = sum(NOMBRES[mot] for mot in re.split(r"[- ]+", trouve.group(1)) if mot != "et")
    mois = trouve.group(2)
    mois = 0 if mois is None else (int(mois) if mois.isdigit() else NOMBRES[mois])
    return annees + mois / 12


def annees_et_valeurs(texte: str) -> list[tuple[int, int, float]]:
    """« Du 1er janvier 2012 au 31 décembre 2012, à 16 annuités »."""
    return [(int(debut), int(fin) + 1, _nombre(valeur)) for debut, fin, valeur in re.findall(
        r"[Dd]u 1er janvier (\d{4}) au 31 décembre (\d{4}), à ([\d,]+) annuités", texte)]


def taux_par_exercice(texte: str) -> list[tuple[int, int, float]]:
    """Les taux d'appel : « 101 % pour l'exercice 2012 », « 105 % à compter de
    l'exercice 2016 », « A compter de l'exercice 2024, le taux d'appel est
    fixé à 111 % ». Un taux « à compter de » vaut jusqu'au suivant que le
    même texte écrit."""
    lignes = [(int(a), int(a) + 1, int(t) / 100)
              for t, a in re.findall(r"(\d+) % pour l'exercice (\d{4})", texte)]
    ouverts = [(int(a), int(t) / 100)
               for t, a in re.findall(r"(\d+) % à compter de l'exercice (\d{4})", texte)]
    ouverts += [(int(a), int(t) / 100) for a, t in re.findall(
        r"[Aa] compter de l'exercice (\d{4}), le taux d'appel est fixé à (\d+) %", texte)]
    ouverts.sort()
    for rang, (debut, taux) in enumerate(ouverts):
        fin = ouverts[rang + 1][0] if rang + 1 < len(ouverts) else SANS_FIN
        lignes.append((debut, fin, taux))
    return sorted(lignes)


def taux_maximum(texte: str) -> list[tuple[int, int, float]]:
    """« ne peut conduire à un taux d'appel supérieur à 110 % », pour les
    exercices du mécanisme : « A compter de l'exercice 2016 [et jusqu'à
    l'exercice 2023] »."""
    plafond = re.search(r"taux d'appel supérieur à (\d+) %", texte)
    periode = re.search(r"[Aa] compter de l'exercice (\d{4})(?: et jusqu'à l'exercice (\d{4}))?"
                        r", le conseil d'administration", texte)
    if plafond is None or periode is None:
        return []
    fin = SANS_FIN if periode.group(2) is None else int(periode.group(2)) + 1
    return [(int(periode.group(1)), fin, int(plafond.group(1)) / 100)]


def _parties_romaines(texte: str) -> dict[str, str]:
    """Les parties I, II, III… d'un article, par leur chiffre romain."""
    reperes = list(re.finditer(r"(?:^|\s)(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s*―", texte))
    return {r.group(1): texte[r.end():(reperes[i + 1].start() if i + 1 < len(reperes)
                                      else len(texte))]
            for i, r in enumerate(reperes)}


def _article_26(texte: str, annee: int) -> list[tuple[str, str, str, int, int, float]]:
    parties = _parties_romaines(texte)
    sortie = []
    for debut, fin, valeur in annees_et_valeurs(parties.get("I", "")):
        sortie.append(("D2011-1500-26-I", "annuites_ouverture", "annee_d_effet", debut, fin,
                       valeur))
    deuxieme = parties.get("II", "")
    coupure = deuxieme.find("2° La somme")
    for debut, fin, age, annuites in re.findall(
            r"du 1er janvier (\d{4}) au 31 décembre (\d{4}), à (.+?) et ([\d,]+) annuités",
            deuxieme[:coupure]):
        sortie.append(("D2011-1500-26-II", "age_taux_plein", "annee_d_effet", int(debut),
                       int(fin) + 1, age_en_lettres(age)))
        sortie.append(("D2011-1500-26-II", "annuites_taux_plein", "annee_d_effet",
                       int(debut), int(fin) + 1, _nombre(annuites)))
    for debut, fin, somme in re.findall(
            r"du 1er janvier (\d{4}) au 31 décembre (\d{4}), à ([\d,]+)", deuxieme[coupure:]):
        sortie.append(("D2011-1500-26-II", "somme_taux_plein", "annee_d_effet", int(debut),
                       int(fin) + 1, _nombre(somme)))
    troisieme = parties.get("III", "")
    for debut, fin, valeur in re.findall(
            r"Du 1er janvier (\d{4}) au 31 décembre (\d{4}) : (\d+)", troisieme):
        sortie.append(("D2011-1500-26-III", "annuites_taux_plein_a_55_ans", "annee_d_effet",
                       int(debut), int(fin) + 1, float(valeur)))
    for valeur, annee_fin in re.findall(
            r"(\d+) annuités pour les personnes nées jusqu'au 31 décembre (\d{4})", troisieme):
        sortie.append(("D2011-1500-26-III", "annuites_taux_plein_a_55_ans", "generation",
                       GENERATION_SANS_DEBUT, int(annee_fin) + 1, float(valeur)))
    for valeur, generation in re.findall(
            r"(\d+) annuités pour les personnes nées en (\d{4})", troisieme):
        sortie.append(("D2011-1500-26-III", "annuites_taux_plein_a_55_ans", "generation",
                       int(generation), int(generation) + 1, float(valeur)))
    for exercice, coefficient in re.findall(
            r"Pour l'exercice (\d{4}), à ([\d,]+)", parties.get("IV", "")):
        sortie.append(("D2011-1500-26-IV", "coefficient_premiere_tranche", "exercice",
                       int(exercice), int(exercice) + 1, _nombre(coefficient)))
    return sortie


def _tranches_de_2005(texte: str, annee: int) -> list:
    sortie = [("R426-5", "coefficient_premiere_tranche", "exercice", int(a), int(a) + 1,
               _nombre(c)) for c, a in re.findall(
        r"(\d+,\d+) fois le plafond(?:(?!fois).)*?pour l'exercice (\d{4})", texte)]
    sortie += [("R426-5", "coefficient_premiere_tranche", "exercice", int(a), SANS_FIN,
                _nombre(c)) for c, a in re.findall(
        r"(\d+,\d+) fois le plafond à partir de l'exercice (\d{4})", texte)]
    deuxieme = re.search(r"deuxième tranche est fixée à (\w+) fois le plafond", texte)
    if deuxieme:
        sortie.append(("R426-5", "coefficient_deuxieme_tranche", "exercice", annee, SANS_FIN,
                       float(NOMBRES[deuxieme.group(1)])))
    return sortie


def _tranches_en_plafonds(article: str):
    def lire(texte: str, annee: int) -> list:
        sortie = []
        for rang, parametre in (("première", "coefficient_premiere_tranche"),
                                ("deuxième", "coefficient_deuxieme_tranche")):
            trouve = re.search(rf"limite supérieure de la {rang} tranche est fixée à (\w+) fois",
                               texte)
            if trouve:
                sortie.append((article, parametre, "exercice", annee, SANS_FIN,
                               float(NOMBRES[trouve.group(1)])))
        return sortie
    return lire


def _valeurs_a_et_b(article: str):
    def lire(texte: str, annee: int) -> list:
        sortie = [(article, "plafond_a_jours", "annee_d_effet", int(a), int(a) + 1, _nombre(v))
                  for a, v in re.findall(
            r"pour les pensions prenant effet en (\d{4}), à la valeur la plus faible[^;]*? et "
            r"([\d  ]+\d)", texte)]
        tableau = re.search(r"b prend les valeurs suivantes(.*)", texte)
        if tableau:
            corps = tableau.group(1)
            annees = [int(a) for a in re.findall(r"\b(\d{4})\b", corps.split("b =")[0])]
            ouverte = re.search(r"compter de (\d{4})", corps, flags=re.IGNORECASE)
            valeurs = [_nombre(v) for v in re.findall(r"\d+,\d+", corps.split("b =")[1])]
            bornes = [(a, a + 1) for a in annees if not ouverte or a != int(ouverte.group(1))]
            if ouverte:
                bornes.append((int(ouverte.group(1)), SANS_FIN))
            if len(bornes) != len(valeurs):
                raise ValueError(f"{article} : {len(bornes)} années, {len(valeurs)} valeurs de b")
            sortie += [(article, "coefficient_b", "annee_d_effet", debut, fin, valeur)
                       for (debut, fin), valeur in zip(bornes, valeurs)]
        return sortie
    return lire


def _taux_d_appel(article: str):
    def lire(texte: str, annee: int) -> list:
        sortie = [(article, "taux_d_appel", "exercice", d, f, t)
                  for d, f, t in taux_par_exercice(texte)]
        sortie += [(article, "taux_d_appel_maximum", "exercice", d, f, t)
                   for d, f, t in taux_maximum(texte)]
        return sortie
    return lire


def _minoration(texte: str, annee: int) -> list:
    return [("R426-18", "coefficient_minoration", "age", int(a), int(a) + 1, _nombre(c))
            for a, c in re.findall(r"(\d{2}) ans / (0,\d+)", texte)]


#: Les rédactions lues, par leur identifiant LEGI, et leur lecteur.
REDACTIONS = {
    "LEGIARTI000006845236": _minoration,
    "LEGIARTI000006845237": _minoration,
    "LEGIARTI000006845193": _tranches_de_2005,
    "LEGIARTI000024779267": _article_26,
    "LEGIARTI000044496248": _article_26,
    "LEGIARTI000024780851": _tranches_en_plafonds("R426-16-1-1"),
    "LEGIARTI000048325150": _tranches_en_plafonds("R6527-44"),
    "LEGIARTI000024795119": _valeurs_a_et_b("R426-5"),
    "LEGIARTI000043495485": _valeurs_a_et_b("R426-5"),
    "LEGIARTI000048325140": _valeurs_a_et_b("R6527-40"),
    "LEGIARTI000048325144": _valeurs_a_et_b("R6527-41"),
    "LEGIARTI000024795139": _taux_d_appel("R426-8"),
    "LEGIARTI000043495476": _taux_d_appel("R426-8"),
    "LEGIARTI000048438223": _taux_d_appel("D6527-14"),
    "LEGIARTI000048438507": _taux_d_appel("D6527-15"),
}


#: Les rédactions lues sans qu'aucune valeur ne s'y lise : R. 6527-40 renvoie
#: « a » à un tableau annexé, que l'index ne reproduit pas.
SANS_VALEUR_LISIBLE = {"LEGIARTI000048325140"}


def _texte(valeur: float) -> str:
    return f"{valeur:.6f}".rstrip("0").rstrip(".")


def lignes(index: Path = INDEX) -> list[dict[str, str]]:
    """Les lignes du fichier, lues dans l'index, dans l'ordre où il les écrit."""
    if not index.exists():
        raise FileNotFoundError(
            f"{index} absent : lancer `python scripts/fetch/dila_index.py legi --recuperer`, "
            "puis `--mettre-a-jour`")
    db = sqlite3.connect(index)
    sortie = []
    for identifiant, lecteur in REDACTIONS.items():
        trouve = db.execute("SELECT date, texte FROM doc WHERE id = ?", (identifiant,)).fetchone()
        if trouve is None:
            raise LookupError(f"{identifiant} absent de l'index")
        effet = date_d_effet(*trouve)
        lues = lecteur(trouve[1], int(effet[:4]))
        if not lues and identifiant not in SANS_VALEUR_LISIBLE:
            raise ValueError(f"{identifiant} : aucune valeur lue")
        for article, parametre, cle_nom, cle, cle_fin, valeur in lues:
            sortie.append({"entree_en_vigueur": effet, "id_legi": identifiant,
                           "article": article, "parametre": parametre, "cle_nom": cle_nom,
                           "cle": str(cle), "cle_fin": str(cle_fin), "valeur": _texte(valeur),
                           "fiabilite": "certifiee"})
    db.close()
    return sorted(sortie, key=lambda l: (l["entree_en_vigueur"], l["article"], l["parametre"],
                                         l["cle_nom"], float(l["cle"])))


ENTETE = """\
# Tables du droit de la caisse de retraite du personnel navigant (CRPN),
# VERSION PAR VERSION
# ----------------------------------------------------------------------
# source_id: dila_legi_crpn
# {etat}
#
# Ce que chaque rédaction écrit elle-même, SANS FUSION (note de décision
# 0009) : `scripts/fetch/dila_legi_crpn.py` lit chaque rédaction dans l'index
# LEGI et écrit ce fichier ; aucune ligne ne s'y saisit à la main. Les versions
# des fiches de la CRPN (`regles/crpn_*.yaml`, `regles/decote_crpn.yaml`) y
# désignent leurs lignes par `entree_en_vigueur`, `article` et `parametre`.
#
# `entree_en_vigueur` est la date d'effet de la rédaction, lue dans la
# disposition d'application que LEGI porte en tête, à défaut sa date de début
# dans la base. `cle_nom` dit ce que la clé compte : l'année où la pension
# prend effet (`annee_d_effet`), l'exercice des cotisations ou des tranches
# (`exercice`), la génération ou l'âge ; la ligne vaut de `cle` inclus à
# `cle_fin` exclu, 2100 quand le texte ne borne pas, et la génération 1900
# ouvre « les personnes nées jusqu'au ». Les coefficients des tranches sont
# des multiples du plafond annuel de la sécurité sociale ; les taux d'appel,
# des fractions (1,11 pour 111 %) ; « a » un nombre de jours.
#
# Ce que le fichier NE DIT PAS, et que les fiches disent : quelles rédactions
# font une version, et laquelle prime quand deux se contredisent (la
# rédaction de 2012 de l'article 26, III, remplacée avant de servir ;
# D. 6527-14, dont le 5° « 105 % à compter de l'exercice 2016 » cède à
# D. 6527-15 dès l'exercice 2024).
"""


def ecrire(index: Path = INDEX, sortie: Path = SORTIE) -> str:
    db = sqlite3.connect(index)
    meta = dict(db.execute("SELECT cle, valeur FROM meta"))
    db.close()
    etat = (f"index LEGI du dépôt : {meta.get('dump', '?')}, incréments appliqués jusqu'au "
            f"{meta.get('dernier_increment', '?')}")
    flux = io.StringIO()
    flux.write(ENTETE.format(etat=etat))
    ecrivain = csv.DictWriter(flux, fieldnames=COLONNES, lineterminator="\n")
    ecrivain.writeheader()
    ecrivain.writerows(lignes(index))
    sortie.write_text(flux.getvalue(), encoding="utf-8")
    return etat


def _lues(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8") as flux:
        return list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))


def main(arguments: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--verifier", action="store_true",
                         help="dire si le fichier est celui que l'index donne, sans l'écrire")
    options = parseur.parse_args(arguments)
    if options.verifier:
        a_jour = _lues(SORTIE) == lignes(INDEX)
        print("à jour" if a_jour else f"{SORTIE} n'est pas celui que l'index donne")
        return 0 if a_jour else 1
    etat = ecrire()
    print(f"{SORTIE.relative_to(RACINE)} écrit ({etat})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
