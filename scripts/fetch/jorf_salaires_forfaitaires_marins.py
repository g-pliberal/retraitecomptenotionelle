#!/usr/bin/env python3
"""Les salaires forfaitaires des marins, catégorie par catégorie, lus au Journal officiel.

    python scripts/fetch/jorf_salaires_forfaitaires_marins.py

Cotisations et pensions des marins ne sont pas assises sur le salaire réel mais
sur un SALAIRE FORFAITAIRE fixé par catégorie de fonction à bord — vingt
catégories, de l'apprenti (1re) au capitaine au long cours (20e) —, dont « le
montant est fixé par arrêté des ministres chargés de la mer, de la sécurité
sociale et du budget » (décret n° 2020-649, réécrivant le décret n° 48-1709).
Ces arrêtés « portant majoration des salaires forfaitaires servant de base au
calcul des contributions des armateurs, des cotisations et des pensions des
marins » paraissent chaque année depuis 2008 avec leur tableau complet dans
l'index ; les textes antérieurs de l'index (décrets de 1956 à 1961, arrêtés de
1991 à 2007) n'en portent que le visa ou le titre. Les arrêtés du 29 décembre
2004, du 2 janvier 2006 — et son rectificatif — et du 26 décembre 2006 portent
leur tableau au Journal officiel électronique, que l'index n'a pas repris ; les
décrets de 1948 à 1971 et les arrêtés de 1973 à 2004, au Journal officiel
imprimé, dont les fac-similés de la DILA ont été lus le 29 novembre 2026. Les
uns et les autres sont transcrits dans ``data/reference/textes/apportes/``
(``*_salaires_forfaitaires_marins.md``), où le script les lit.

Le script lit ces textes dans l'index JORF du dépôt (``dila_index.py jorf``)
et dans les transcriptions, en extrait la date d'effet et les vingt montants
annuels, rectificatif appliqué, convertis en euros — le franc du 1er janvier
1960 vaut cent anciens francs, l'euro 6,55957 francs, au centime le plus
proche —, et retient pour chaque année la grille EN VIGUEUR AU 1ER JUILLET — les
textes prennent effet tantôt au 1er janvier, tantôt au 1er mai —, convention
nommée ici et nulle part ailleurs. Il laisse vides les années dont la grille du
1er juillet est dans un texte qu'il ne lit pas (``NON_LUS``), et donne à chaque
montant son niveau : ``certifiee`` par défaut, ``haute`` ou ``moyenne`` quand la
chaîne des textes laisse un doute (``NIVEAUX``). ``verifier_donnees.py
--appliquer`` en fait ``data/reference/regimes/salaires_forfaitaires.csv``.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "scripts" / "fetch"))

from dila_index import chemin_index  # noqa: E402

SORTIE = RACINE / "data" / "brut" / "jorf_salaires_forfaitaires_marins.json"
TRANSCRIPTIONS = RACINE / "data" / "reference" / "textes" / "apportes"
CATEGORIES = 20

MOIS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5,
    "juin": 6, "juillet": 7, "août": 8, "aout": 8, "septembre": 9,
    "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12,
}
_EFFET = re.compile(
    r"(?:pour compter du|applicable au|à compter du)\s+(1er|\d{1,2})\s+([a-zéû]+)\s+(\d{4})",
    re.I,
)
#: Les tournures de la date d'effet dans les textes transcrits, de 1948 à 2007 :
#: « auront effet du 1er juillet 1948 », « modifiés à partir du 1er janvier
#: 1956 », « pour compter du 1er mai 1967 », « applicable au 1er juillet 1992 ».
_EFFET_TRANSCRIT = re.compile(
    r"(?:pour compter du|à compter du|applicable au|à partir du|effet du)\s+(1er|\d{1,2})\s+"
    r"([a-zéû]+)\s+(\d{4})",
    re.I,
)
_LIGNE = re.compile(r"(?<!\d)(\d{1,2})\s+((?:\d{1,3}\s)*\d{1,3},\d{2})\s+((?:\d{1,3}\s)*\d{1,3},\d{2})")

#: Le franc du 1er janvier 1960 vaut cent anciens francs (ordonnance n° 58-1341
#: du 27 décembre 1958, article 1er) ; l'euro, 6,55957 francs depuis le
#: 1er janvier 2002 (règlement (CE) n° 2866/98 du 31 décembre 1998), taux que
#: le paragraphe d'explication publié avec le décret n° 2001-1203 dit appliquer
#: « avec arrondissement à la deuxième décimale ».
NOUVEAU_FRANC = "1960-01-01"
EURO = "2002-01-01"
FRANCS_PAR_EURO = Decimal("6.55957")
CENTIME = Decimal("0.01")

#: Les années dont la grille du 1er juillet est dans un texte que le dépôt ne
#: lit pas : la série les laisse vides plutôt que d'y reporter la grille d'avant,
#: et le moteur les ramène de la grille lue la plus proche par le salaire moyen
#: (fiabilité estimée). Le décret de 1951 n'a pas de texte indexé le jour de sa
#: parution.
NON_LUS = {
    1951: "décret n° 51-326 du 14 mars 1951, qui modifie le décret n° 48-1709 "
          "(visas du décret n° 52-540)",
}

#: Les textes lus pour leur seule date d'effet : chacun suit la grille du
#: 1er juillet de son année sans la changer, faute de rétroagir avant.
#: - décret n° 65-893 du 22 octobre 1965 (Journal officiel du 24 octobre 1965,
#:   p. 9406) : « pour compter du 1er octobre 1965 » ;
#: - décret n° 66-547 du 27 juillet 1966 (Journal officiel du 29 juillet 1966,
#:   p. 6536) : « pour compter du 1er août 1966 » ;
#: - arrêté du 2 octobre 1975 (Journal officiel du 12 octobre 1975,
#:   p. 10569) : « pour
#:   compter du 1er septembre 1975 » ;
#: - arrêté du 22 septembre 1988 (Journal officiel du 30 septembre 1988,
#:   p. 12347) : « pour compter du 1er octobre 1988 » ;
#: - arrêté du 19 septembre 1991 (Journal officiel du 25 septembre 1991,
#:   p. 12516) : « pour compter du 1er septembre 1991 ».

#: Le niveau des montants dont la chaîne des textes laisse un doute ; tous les
#: autres sont ``certifiee``. Une année entière, ou une catégorie d'une année.
NIVEAUX = {
    1948: ("moyenne", "la grille du décret n° 48-1709 ne vaut au 1er juillet 1948 que pour "
                      "l'armement de la pêche, le commerce l'attendant au 1er octobre "
                      "(article 4)"),
    1949: ("haute", "le décret n° 51-326 du 14 mars 1951, non lu, modifie le décret "
                    "n° 48-1709 et peut rétroagir"),
    1950: ("haute", "le décret n° 51-326 du 14 mars 1951, non lu, modifie le décret "
                    "n° 48-1709 et peut rétroagir"),
    (1983, 9): ("moyenne", "le Journal officiel publie 83 230,86 F par an et 6 936,66 F par "
                           "mois, douzième d'un montant voisin de 83 239,9 F ; le rectificatif "
                           "du 18 janvier 1983 est au Journal officiel complémentaire n° 14 de ce "
                           "jour, que le fac-similé du Journal ne contient pas"),
}


def _nombre(texte: str) -> float:
    return float(texte.replace(" ", "").replace("\xa0", "").replace(" ", "").replace(",", "."))


def _decimal(texte: str) -> Decimal:
    return Decimal(texte.replace(" ", "").replace("\xa0", "").replace(" ", "").replace(",", "."))


def unite(date_effet: str) -> str:
    """L'unité des montants d'un texte, de sa date d'effet : l'ancien franc, le
    franc, puis l'euro."""
    if date_effet < NOUVEAU_FRANC:
        return "AF"
    return "F" if date_effet < EURO else "€"


def en_euros(montant: Decimal, unite_du_texte: str) -> float:
    """Un montant publié, en euros au centime le plus proche."""
    if unite_du_texte == "AF":
        montant = montant / 100
    if unite_du_texte in ("AF", "F"):
        montant = montant / FRANCS_PAR_EURO
    return float(montant.quantize(CENTIME, ROUND_HALF_UP))


def lire_tableau(texte: str) -> dict[int, float] | None:
    """Les vingt montants annuels d'un arrêté, ou ``None`` s'il n'en porte pas."""
    texte = texte.replace(" ", " ").replace("\xa0", " ")
    # « Par jour », « par jour », « PAR JOUR » : la casse de l'en-tête change
    # avec les années, pas le tableau.
    trouve = re.search(r"par jour", texte, re.I)
    if trouve is None:
        return None
    debut = trouve.start()
    montants: dict[int, float] = {}
    attendue = 1
    for trouve in _LIGNE.finditer(texte[debut:]):
        categorie = int(trouve.group(1))
        if categorie != attendue:
            continue
        montants[categorie] = _nombre(trouve.group(2))
        attendue += 1
        if attendue > CATEGORIES:
            break
    return montants if len(montants) == CATEGORIES else None


def _jour(trouve: re.Match) -> date:
    jour = 1 if trouve.group(1).lower() == "1er" else int(trouve.group(1))
    return date(int(trouve.group(3)), MOIS[trouve.group(2).lower()], jour)


def date_effet(texte: str, publication: str) -> date:
    trouve = _EFFET.search(texte)
    if trouve is None:
        return date.fromisoformat(publication)
    return _jour(trouve)


def date_effet_transcrite(corps: str, publication: str) -> date:
    """La date d'effet d'un tableau transcrit : la dernière que le texte annonce
    avant le tableau — l'article qui le précède, ou son titre —, à défaut la
    première qui le suit (« Art. 4. — Les dispositions des articles 1er et 2
    ci-dessus auront effet du 1er juillet 1948… »), à défaut la publication."""
    tableau = _LIGNE_TRANSCRITE.search(corps)
    debut = tableau.start() if tableau else len(corps)
    avant = [t for t in _EFFET_TRANSCRIT.finditer(corps) if t.start() < debut]
    if avant:
        return _jour(avant[-1])
    apres = _EFFET_TRANSCRIT.search(corps, debut)
    return _jour(apres) if apres else date.fromisoformat(publication)


def lire_arretes(db: sqlite3.Connection) -> list[dict]:
    lignes = db.execute(
        "SELECT id, date, titre, texte FROM doc WHERE nature = 'Article ARRETE' "
        "AND titre LIKE '%salaires forfaitaires%' AND titre LIKE '%marins%' "
        "ORDER BY date"
    ).fetchall()
    arretes = []
    for ident, publication, titre, texte in lignes:
        montants = lire_tableau(texte or "")
        if montants is None:
            continue
        arretes.append({
            "id": ident, "publication": publication, "titre": titre,
            "date_effet": date_effet(texte, publication).isoformat(),
            "unite": "€",
            "montants": {str(c): m for c, m in sorted(montants.items())},
        })
    return arretes


#: Une ligne du tableau d'une transcription : « | 10 | 25243,53 | 70,12 | »,
#: « | 1 | 60000 | 5000 | » en anciens francs.
_LIGNE_TRANSCRITE = re.compile(
    r"^\|\s*(\d{1,2})\s*\|\s*(\d[\d \xa0 ]*(?:,\d{2})?)\s*\|\s*(\d[\d \xa0 ]*(?:,\d{2})?)\s*\|$",
    re.M)
#: Le rectificatif, comme le Journal officiel l'écrit : « au lieu de :
#: « 25243,53 », lire : « 25243,83 » ».
_RECTIFICATIF = re.compile(
    r"au lieu de\s*:\s*«\s*(\d[\d \xa0 ]*,\d{2})\s*»\s*,\s*lire\s*:\s*«\s*(\d[\d \xa0 ]*,\d{2})\s*»")
_PUBLICATION = re.compile(r"du\s+(1er|\d{1,2})\s+([a-zéû]+)\s+(\d{4})", re.I)


def lire_transcription(brut: str) -> dict | None:
    """Un texte transcrit : son identifiant, sa publication, sa date d'effet, l'unité
    de ses montants et ses vingt montants annuels en euros, le rectificatif qu'il
    porte appliqué ; ``None`` s'il ne porte pas un tableau de vingt catégories."""
    import yaml

    morceaux = re.match(r"---\n(.*?)\n---\n(.*)\Z", brut, re.S)
    if morceaux is None:
        return None
    entete, corps = yaml.safe_load(morceaux.group(1)), morceaux.group(2)
    publies = {int(c): _decimal(an) for c, an, _ in _LIGNE_TRANSCRITE.findall(corps)}
    for faux, juste in _RECTIFICATIF.findall(corps):
        visees = [c for c, m in publies.items() if m == _decimal(faux)]
        if len(visees) != 1:
            raise ValueError(f"{entete['texte']} : le rectificatif « {faux} » ne vise pas un montant, et un seul")
        publies[visees[0]] = _decimal(juste)
    if sorted(publies) != list(range(1, CATEGORIES + 1)):
        return None
    jour = _PUBLICATION.search(entete["publication"])
    publication = date(int(jour.group(3)), MOIS[jour.group(2).lower()],
                       1 if jour.group(1).lower() == "1er" else int(jour.group(1))).isoformat()
    effet = date_effet_transcrite(corps, publication).isoformat()
    unite_du_texte = unite(effet)
    lu = {
        "id": entete["adresse"].rstrip("/").rsplit("/", 1)[-1],
        "publication": publication,
        "titre": entete["titre"],
        "date_effet": effet,
        "unite": unite_du_texte,
        "montants": {str(c): en_euros(m, unite_du_texte) for c, m in sorted(publies.items())},
        "transcription": entete["texte"],
    }
    if unite_du_texte != "€":
        lu["montants_publies"] = {str(c): float(m) for c, m in sorted(publies.items())}
    return lu


def lire_transcriptions(dossier: Path = TRANSCRIPTIONS) -> list[dict]:
    """Les textes transcrits dans ``data/reference/textes/apportes/``, décrets et
    arrêtés."""
    arretes = []
    for chemin in sorted(dossier.glob("*_salaires_forfaitaires_marins.md")):
        arrete = lire_transcription(chemin.read_text(encoding="utf-8"))
        if arrete is not None:
            arretes.append(arrete)
    return arretes


def serie_annuelle(arretes: list[dict]) -> dict[str, float]:
    """La grille en vigueur au 1er juillet de chaque année : ``"annee|categorie"``,
    sauf les années dont le texte n'est pas lu (``NON_LUS``)."""
    serie: dict[str, float] = {}
    if not arretes:
        return serie
    par_effet = sorted(arretes, key=lambda a: a["date_effet"])
    premiere = date.fromisoformat(par_effet[0]["date_effet"]).year
    derniere = date.today().year
    for annee in range(premiere, derniere + 1):
        if annee in NON_LUS:
            continue
        pivot = date(annee, 7, 1).isoformat()
        en_vigueur = [a for a in par_effet if a["date_effet"] <= pivot]
        if not en_vigueur:
            continue
        for categorie, montant in en_vigueur[-1]["montants"].items():
            serie[f"marins|{annee}|{categorie}"] = montant
    return serie


def niveaux(serie: dict[str, float]) -> dict[str, str]:
    """Le niveau de chaque montant de la série qui n'est pas ``certifiee``."""
    hors = {}
    for cle in serie:
        _, annee, categorie = cle.split("|")
        niveau = NIVEAUX.get((int(annee), int(categorie))) or NIVEAUX.get(int(annee))
        if niveau is not None:
            hors[cle] = niveau[0]
    return hors


def main() -> int:
    chemin = chemin_index("jorf")
    if not chemin.exists():
        print(f"{chemin} absent — python scripts/fetch/dila_index.py jorf --recuperer",
              file=sys.stderr)
        return 1
    db = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    lus = lire_arretes(db)
    deja = {a["id"] for a in lus}
    transcrits = [a for a in lire_transcriptions() if a["id"] not in deja]
    arretes = sorted([*lus, *transcrits], key=lambda a: a["date_effet"])
    serie = serie_annuelle(arretes)
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps({
        "source": "DILA, base JORF : arrêtés portant majoration des salaires forfaitaires "
                  "servant de base au calcul des contributions des armateurs, des "
                  "cotisations et des pensions des marins ; les décrets de 1948 à 1971 "
                  "et les arrêtés de 1973 à 2004, du Journal officiel imprimé, et ceux "
                  "de 2005 à 2007, du Journal officiel électronique, par leurs "
                  "transcriptions (data/reference/textes/apportes/)",
        "convention": "grille en vigueur au 1er juillet de l'année, en euros au centime",
        "recupere_le": date.today().isoformat(),
        "non_lus": {str(annee): texte for annee, texte in NON_LUS.items()},
        "arretes": arretes,
        "serie": serie,
        "niveaux": niveaux(serie),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    annees = sorted({cle.split("|")[1] for cle in serie})
    print(f"{len(arretes)} textes lus, {len(serie)} montants écrits dans {SORTIE.relative_to(RACINE)}"
          f" ({annees[0]}-{annees[-1]})" if annees else "aucun arrêté lisible")
    for a in arretes:
        print(f"  {a['id']}  effet {a['date_effet']}  {a['unite']:>2}  1re {a['montants']['1']:>10.2f}"
              f"  20e {a['montants']['20']:>10.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
