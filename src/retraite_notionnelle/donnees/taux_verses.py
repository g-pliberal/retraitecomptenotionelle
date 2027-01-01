"""Ce que chaque régime a prélevé, au jour de chaque changement de taux.

Les fiches rangent leurs taux par année, au taux du 1er janvier, et n'ont pour
un régime public que la retenue de l'agent. Le compte notionnel porte ce qui a
été versé : ``legislation/taux_verses.csv`` lui donne le jour des changements
tombés en cours d'année et les taux que les fiches n'ont pas, et
``legislation/cps_polynesie_cotisations.csv`` ceux de la Polynésie. Ce module en
fait la moyenne de chaque année, que le paquet porte (``TauxVerses``,
``moteur/js/regimes.js``). Action 182.
"""

from __future__ import annotations

import csv
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from ..somme import somme_ordonnee
from .chargement import Fiabilite

#: Les quatre taux d'une ligne : l'assuré et l'employeur sur l'assiette de la
#: fiche, puis les deux mêmes sur la totalité du salaire.
COLONNES = ("assure", "employeur", "assure_totalite", "employeur_totalite")

#: Les deux régimes que la table de la Polynésie porte, et leurs colonnes.
_POLYNESIE = {
    "cps_polynesie": ("salarie_a", "employeur_a"),
    "cps_polynesie_tranche_b": ("salarie_b", "employeur_b"),
}

#: Les décimales gardées d'une moyenne : un taux en a six au plus.
_DECIMALES = 9


@dataclass(frozen=True)
class Marche:
    """Les taux d'un régime depuis ``jour``, en fraction ; ``None`` où la fiche,
    ou la série des employeurs publics, dit déjà le taux."""

    jour: date
    taux: tuple[float | None, ...]
    fiabilite: Fiabilite
    #: L'assiette en SMIC horaires de qui cotise sur un forfait.
    assiette_smic: float | None = None


def _fraction(texte: str) -> float | None:
    return float(texte) / 100.0 if texte.strip() else None


def _lignes(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8") as flux:
        return list(csv.DictReader(l for l in flux if not l.startswith("#")))


def _verifier(code: str, marches: tuple[Marche, ...]) -> None:
    """Refuse la table qui ne dit pas une année entière."""
    jours = [marche.jour for marche in marches]
    if jours != sorted(set(jours)):
        raise ValueError(f"taux_verses, {code} : les dates ne sont pas en ordre")
    if (jours[0].month, jours[0].day) != (1, 1):
        raise ValueError(f"taux_verses, {code} : la première ligne, du {jours[0]}, "
                         "n'est pas d'un 1er janvier, et son année resterait sans taux")
    for avant, apres in zip(marches, marches[1:]):
        if (apres.jour.month, apres.jour.day) == (1, 1):
            continue
        if [t is None for t in avant.taux] != [t is None for t in apres.taux]:
            raise ValueError(f"taux_verses, {code} : une case de {apres.jour.year} "
                             "est remplie une partie de l'année seulement")


def charger(racine: Path, polynesie: bool = True) -> dict[str, tuple[Marche, ...]]:
    """Les changements de taux de chaque régime, dans l'ordre des dates."""
    dossier = racine / "reference" / "legislation"
    table: dict[str, list[Marche]] = {}
    for ligne in _lignes(dossier / "taux_verses.csv"):
        if not ligne["texte"].strip():
            raise ValueError(f"taux_verses, {ligne['regime']}, {ligne['date_effet']} : "
                             "une ligne sans texte")
        table.setdefault(ligne["regime"], []).append(Marche(
            date.fromisoformat(ligne["date_effet"]),
            tuple(_fraction(ligne[colonne]) for colonne in COLONNES),
            Fiabilite.depuis_texte(ligne["fiabilite"]),
            float(ligne["assiette_smic"]) if ligne["assiette_smic"] else None))
    if polynesie:
        for code, colonnes in _POLYNESIE.items():
            lues = [Marche(date.fromisoformat(ligne["date_effet"]),
                           (*(_fraction(ligne[c]) for c in colonnes), None, None),
                           Fiabilite.HAUTE)
                    for ligne in _lignes(dossier / "cps_polynesie_cotisations.csv")
                    if ligne[colonnes[0]].strip()]
            # Le régime naît un 1er janvier ; ses cotisations, le 1er avril 1968.
            debut = date(lues[0].jour.year, 1, 1)
            if lues[0].jour != debut:
                lues.insert(0, Marche(debut, (0.0, 0.0, None, None), Fiabilite.HAUTE))
            table[code] = lues
    for code, marches in table.items():
        _verifier(code, tuple(marches))
    return {code: tuple(marches) for code, marches in table.items()}


def _part_de_l_annee(debut: date, annee: int) -> float:
    """La part de l'année qui reste à courir le jour ``debut``, chaque mois
    comptant également, un mois entamé au prorata de ses jours."""
    if debut.year < annee:
        return 1.0
    jours = monthrange(debut.year, debut.month)[1]
    return (12 - debut.month + (jours - debut.day + 1) / jours) / 12


def de_l_annee(marches: tuple[Marche, ...], annee: int
               ) -> tuple[float | None, float | None, float | None, float | None, Fiabilite]:
    """Les quatre taux de l'année, moyenne de ses douze mois, et ce qu'ils
    valent ; ``None`` où la fiche parle."""
    utiles = [m for m in marches if m.jour.year <= annee]
    en_cours = [m for m in utiles if m.jour.year == annee and m.jour > date(annee, 1, 1)]
    au_1er_janvier = [m for m in utiles if m not in en_cours][-1:]
    cours = au_1er_janvier + en_cours
    if not au_1er_janvier:
        return (None, None, None, None, Fiabilite.CERTIFIEE)
    parts = [_part_de_l_annee(m.jour, annee) for m in cours] + [0.0]
    poids = [part - suivante for part, suivante in zip(parts, parts[1:])]
    moyennes = [
        None if cours[0].taux[rang] is None
        else round(somme_ordonnee(p * m.taux[rang] for p, m in zip(poids, cours)), _DECIMALES)
        for rang in range(len(COLONNES))]
    dits = [m.fiabilite for m in cours if any(t is not None for t in m.taux)]
    return (*moyennes, min(dits, default=Fiabilite.CERTIFIEE))


def pour_le_paquet(racine: Path, polynesie: bool = True) -> dict[str, list[list]]:
    """Par régime, une ligne par année où les taux changent : l'année, les quatre
    taux, leur fiabilité et, de qui cotise sur un forfait, son assiette au
    1er janvier ; la dernière vaut pour toutes les suivantes."""
    sortie: dict[str, list[list]] = {}
    for code, marches in sorted(charger(racine, polynesie).items()):
        lignes: list[list] = []
        for annee in range(marches[0].jour.year, marches[-1].jour.year + 2):
            *taux, fiabilite = de_l_annee(marches, annee)
            assiette = [m.assiette_smic for m in marches if m.jour <= date(annee, 1, 1)][-1]
            valeurs = [*taux, int(fiabilite), *([] if assiette is None else [assiette])]
            if not lignes or lignes[-1][1:] != valeurs:
                lignes.append([annee, *valeurs])
        sortie[code] = lignes
    return sortie


@dataclass(frozen=True)
class TauxDeLAnnee:
    """Les taux d'un régime une année ; ``None`` où la fiche parle."""

    assure: float | None
    employeur: float | None
    assure_totalite: float | None
    employeur_totalite: float | None

    @property
    def total(self) -> float | None:
        if self.assure is None or self.employeur is None:
            return None
        return self.assure + self.employeur


class TauxVerses:
    """Les taux versés, comme le portage les lit (``TauxVerses``,
    ``moteur/js/regimes.js``) : la copie Python de la fiche de paie en vit."""

    def __init__(self, racine: Path) -> None:
        self._lignes = pour_le_paquet(racine)

    def de(self, regime: str, annee: int, affiliation: str | None = None
           ) -> TauxDeLAnnee | None:
        lignes = (self._lignes.get(f"{regime}/{affiliation}")
                  or self._lignes.get(regime) or [])
        utiles = [ligne for ligne in lignes if ligne[0] <= annee]
        return TauxDeLAnnee(*utiles[-1][1:5]) if utiles else None

    def sur_la_totalite(self, regime: str, periode, annee: int, sans_employeur: bool = False,
                        affiliation: str | None = None) -> tuple[float, float]:
        """Le taux prélevé sur tout le salaire, et la part qu'en paie l'assuré."""
        taux = periode.taux_du_cotisant(sans_employeur)[1] or 0.0
        part = periode.part_salariale_deplafonnee
        lus = self.de(regime, annee, affiliation)
        if lus is None or (lus.assure_totalite is None and lus.employeur_totalite is None):
            return taux, part
        assure = taux * part if lus.assure_totalite is None else lus.assure_totalite
        total = assure + (taux * (1.0 - part) if lus.employeur_totalite is None
                          else lus.employeur_totalite)
        return total, assure / total if total > 0 else 0.0


@lru_cache(maxsize=4)
def charger_taux_verses(racine: Path) -> TauxVerses:
    """La table d'un dossier de données, lue une fois."""
    return TauxVerses(racine)
