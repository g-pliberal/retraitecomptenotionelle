#!/usr/bin/env python3
"""L'indice auquel se liquident les pensions de la fonction publique, chaque année de 2000 à 2020 (DGAFP, séries longues).

    python scripts/fetch/dgafp_series_longues.py
    python scripts/fetch/dgafp_series_longues.py --fichier ~/Téléchargements/FT5.3-SL_Montant_pensions_FP.xlsx

POURQUOI CETTE SOURCE
---------------------
La pension d'un fonctionnaire est une part de son dernier traitement, et ce
traitement est un indice fois la valeur du point. Le point s'est à peine relevé
de 2010 à 2022 ; l'indice, lui, a monté presque chaque année. Leur produit,
rapporté au salaire moyen, dit de combien le traitement a décroché du reste des
salaires (action 197). Le jaune pensions annexé au PLF 2027 publie l'indice
moyen des pensions de l'année depuis 2016 (tableau B-14) ; avant, les séries
longues que la DGAFP joint à son rapport annuel remontent à 2000.

CE QU'ON EN GARDE : de la figure 5.3-2, l'indice de liquidation du flux de
droit direct — les pensions entrées en paiement dans l'année — des trois
caisses que les cas types portent : les civils de l'État, La Poste et Orange
compris ; les militaires ; la CNRACL, ses deux versants réunis. Le reste de la
feuille — les civils sans La Poste ni Orange, chaque versant de la CNRACL, les
ouvriers de l'État, dont un retraité sur cent a une pension indiciaire, la
réversion — n'est pas gardé.

TROIS ANNÉES À PART, que rien ici ne corrige. En 2011, l'indice des civils
recule de 612 à 599 : les parents de trois enfants sont partis en nombre avant
que leur départ anticipé ne se ferme (jaune pensions annexé au PLF 2027, § sur
la pension des nouveaux pensionnés). En 2013, celui de l'État change de champ :
il ne compte plus les pensions portées au minimum garanti, ce que le classeur
ne dit pas et que le jaune écrit (tableau 97, note 1 ; tableau B-14, note 5).
Celui des militaires en monte de 489 à 545, celui des civils de 633 à 645, et
le modèle les remet au champ d'avant
(``DonneesMacro.traitement_indiciaire_relatif``). La même année, les soldes de
réserve entrent dans le champ des militaires (note 3 de la figure).

CE QUE LE LECTEUR VÉRIFIE. Les années se suivent, chaque caisse a son indice
chaque année, et l'indice, le point et le taux de liquidation de la feuille
refont sa pension moyenne : celle-ci les dépasse, des accessoires — majoration
pour enfants, nouvelle bonification indiciaire — et du minimum garanti, de
moins d'un quart ; depuis 2013, où l'indice et le taux de l'État laissent les
plus petites pensions que la moyenne garde, elle peut leur être inférieure
d'un dixième. Une ligne prise pour une autre ne passe pas.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lecture_xlsx import feuilles  # noqa: E402
from source_locale import (  # noqa: E402
    BRUT, lire_ou_telecharger, option_fichier, telecharger)

SOURCE = (
    "https://www.fonction-publique.gouv.fr/files/files/ArchivePortailFP"
    "/www.fonction-publique.gouv.fr/files/files/statistiques/series_longues"
    "/series-longues-2021/FT5.3-SL_Montant_pensions_FP.xlsx"
)
#: L'empreinte du classeur lu le 26 décembre 2026 : l'édition 2021, archivée.
SHA256 = "c95c87d56f77cb19f8f3bdb1c8db17377bc104c76b319bd331056ba6fa3d23dd"
SORTIE = BRUT / "dgafp_series_longues.json"

FEUILLE = "5.3-2"

#: Les populations gardées, sous le nom de leur caisse au dépôt
#: (``effectifs_retraites.csv``).
CAISSES = {
    "Pensions civiles y compris La Poste et Orange": "fonction_publique_etat_civile",
    "Pensions militaires": "fonction_publique_etat_militaire",
    "Fonction publique territoriale et hospitalière": "cnracl",
}

DROIT_DIRECT, DROIT_DERIVE = "Flux droit direct", "Flux droit dérivé"
PENSION = "Pension mensuelle moyenne (en euros)"
INDICE = "Indice de liquidation"
#: Le taux qui fait la pension, puis celui de la CNRACL avant 2004, où la
#: feuille n'a que le second.
TAUX = ("Taux de liquidation (en %)", "Taux de liquidation hors décote/surcote (en %)")
POINT = "Valeur annuelle moyenne du point d'indice"

#: Ce que la pension moyenne peut valoir de l'indice fois le point fois le
#: taux : 0,91 chez les militaires en 2013, 1,17 à la CNRACL en 2012.
PENSION_SUR_PRINCIPALE = (0.9, 1.25)


def _intitule(valeur: float | str | None) -> str:
    """Un intitulé sans ses insécables, ses sauts de ligne ni son appel de note."""
    if not isinstance(valeur, str):
        return ""
    return re.sub(r"\s*\(\d\)$", "", " ".join(valeur.split()))


def lire(grille: dict[tuple[int, int], float | str]) -> dict[tuple[int, str], float]:
    """L'indice moyen des pensions de droit direct entrées en paiement chaque
    année, ``{(année, caisse): indice}``, vérifié comme le dit l'en-tête du
    module. ``grille`` est la feuille que rend ``lecture_xlsx.feuilles``."""
    entetes = {colonne: int(valeur) for (ligne, colonne), valeur in grille.items()
               if ligne == 2 and isinstance(valeur, float)}
    annees = [entetes[colonne] for colonne in sorted(entetes)]
    trous = sorted(set(range(annees[0], annees[-1] + 1)) - set(annees)) if annees else []
    if not annees or trous or annees != sorted(annees):
        raise RuntimeError(f"les années ne se suivent pas : {annees}, il manque {trous}")

    lignes: dict[tuple[str, str], int] = {}
    population, droit = "", ""
    for ligne in range(3, max(ligne for ligne, _ in grille) + 1):
        if _intitule(grille.get((ligne, 0))) == POINT:
            lignes[("", POINT)] = ligne
        population = _intitule(grille.get((ligne, 1))) or population
        intitule = _intitule(grille.get((ligne, 2)))
        if intitule in (DROIT_DIRECT, DROIT_DERIVE):
            droit = intitule
        elif droit == DROIT_DIRECT and intitule:
            lignes.setdefault((population, intitule), ligne)

    def valeur(cle: tuple[str, str], colonne: int) -> float | None:
        lue = grille.get((lignes.get(cle, -1), colonne))
        return lue if isinstance(lue, float) else None

    lu: dict[tuple[int, str], float] = {}
    for population, caisse in CAISSES.items():
        for colonne, annee in sorted(entetes.items()):
            indice = valeur((population, INDICE), colonne)
            pension = valeur((population, PENSION), colonne)
            point = valeur(("", POINT), colonne)
            taux = next((lu_ for nom in TAUX
                         if (lu_ := valeur((population, nom), colonne)) is not None), None)
            if None in (indice, pension, point, taux):
                raise RuntimeError(f"{caisse}, {annee} : il manque l'indice, la pension, "
                                   f"le taux ou le point ({indice}, {pension}, {taux}, {point})")
            principale = indice * point * taux / 100.0 / 12.0
            bas, haut = PENSION_SUR_PRINCIPALE
            if not bas <= pension / principale <= haut:
                raise RuntimeError(f"{caisse}, {annee} : l'indice {indice:g}, au taux de "
                                   f"{taux:g} %, fait {principale:.0f} € de pension par mois, "
                                   f"et la feuille en dit {pension:.0f}")
            lu[(annee, caisse)] = indice
    return dict(sorted(lu.items()))


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    option_fichier(analyseur)
    arguments = analyseur.parse_args()
    try:
        contenu = lire_ou_telecharger(SOURCE, telecharger, arguments.fichier, sha256=SHA256)
        lu = lire(feuilles(contenu, (FEUILLE,))[FEUILLE])
    except (urllib.error.HTTPError, urllib.error.URLError, KeyError, RuntimeError,
            ValueError) as erreur:
        print(f"DGAFP indisponible : {erreur}", file=sys.stderr)
        return 1
    charge = {"source": SOURCE, "lu_le": date.today().isoformat(),
              "indices": [{"annee": annee, "caisse": caisse, "indice": indice}
                          for (annee, caisse), indice in lu.items()]}
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(charge, ensure_ascii=False, indent=1), encoding="utf-8")
    annees = sorted({annee for annee, _ in lu})
    print(f"{len(lu)} indices, de {annees[0]} à {annees[-1]}, écrits dans {SORTIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
