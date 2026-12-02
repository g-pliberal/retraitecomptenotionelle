#!/usr/bin/env python3
"""Le prix et la valeur du point de la complémentaire de la CAVOM, de 1979 à
2015, saisis depuis les textes et les guides de la caisse.

    python scripts/fetch/cavom_points.py

Rien n'est téléchargé. Le régime complémentaire des officiers ministériels
sert des points : le décret n° 79-265, article 2, attache à chaque classe de
cotisation des points au prorata de son montant, la classe spéciale en
portant deux, et la pension est le produit des points acquis par la valeur de
service. Le moteur servait ces cotisations au rendement de 2016 (6,12 %),
revalorisées aux prix : une année de 1984 y valait 13,7 centimes de pension
de 2026 par euro cotisé, 38,7 centimes au texte.

LE PRIX DU POINT (``salaire_reference``), en points d'aujourd'hui, de 1979 à
2015 : la classe spéciale du décret de l'exercice
(`regimes/classes_cotisation_epoques.yaml`, d'où le script la lit) divisée par
ses points — deux, multipliés par dix au 1er janvier 2013 (vingt points
d'aujourd'hui) jusqu'en 2012, dix-huit de 2013 à 2015 (décret n° 2012-1522).
Le décret de chaque exercice étant lu, le niveau est ``moyenne`` ; le facteur
dix de la conversion est celui de l'article 3 du décret n° 2012-1522. Depuis 2016, la cotisation est proportionnelle et le
moteur la sert au rendement publié (`rendements_points.csv`) : le prix d'achat
de 2016 à 2024 n'est pas au Journal officiel, et le prolonger depuis 2015
achèterait les points trop bon marché.

LA VALEUR DE SERVICE. 3,3745 € en 2026, 3,1163 € en 2023 et 2,91 € en 2021
(guides de la caisse) : ``moyenne``. De 2012 à 2016 (2,55, 2,58, 2,80, 2,80 et
2,80 €), elle n'est lue que dans le mémoire d'actuariat (annexe 6, rendement
× valeur d'achat) : ``estimee``. Une année sans valeur garde la dernière
connue ; avant 2012, le moteur ramène celle de 2012 aux prix et le dit par la
fiabilité.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.donnees.regimes import ClassesCotisation  # noqa: E402

REGIME = "cavom_complementaire"
SORTIE = Path("data/brut/cavom_points.json")

#: Points d'aujourd'hui que porte la classe spéciale : deux, dix fois,
#: jusqu'en 2012 ; dix-huit de 2013 à 2015.
POINTS_DE_LA_CLASSE = ((1979, 2012, 20), (2013, 2015, 18))
#: Valeur de service lue dans les guides de la caisse.
SERVICE_DE_LA_CAISSE = {2021: 2.91, 2023: 3.1163, 2026: 3.3745}
#: Valeur de service lue dans le mémoire d'actuariat.
SERVICE_DU_MEMOIRE = {2012: 2.55, 2013: 2.58, 2014: 2.80, 2015: 2.80, 2016: 2.80}


def series() -> tuple[dict[str, float], dict[str, float]]:
    """Les valeurs saisies et les valeurs estimées, par clé de la table."""
    classes = ClassesCotisation(RACINE / "data")
    epoques = yaml.safe_load(
        (RACINE / "data/reference/regimes/classes_cotisation_epoques.yaml")
        .read_text(encoding="utf-8"))[REGIME]
    lues = set(epoques["montants"])
    saisies: dict[str, float] = {}
    estimees: dict[str, float] = {}
    for debut, fin, points in POINTS_DE_LA_CLASSE:
        for annee in range(debut, fin + 1):
            if classes.annee_grille(REGIME, annee) != annee:
                raise SystemExit(f"{annee} : pas de grille de classes pour cet exercice")
            # La première classe de la grille, divisée par son multiple de la
            # classe spéciale : en 1979, la classe B, quatre fois.
            multiple = next(e["multiples"][0] for e in epoques["epoques"]
                            if e["debut"] <= annee <= e["fin"])
            prix = round(classes.grille(REGIME, annee)[0].cotisation
                         / (multiple * points), 6)
            cible = saisies if annee in lues else estimees
            cible[f"{REGIME}|{annee}|salaire_reference"] = prix
    for annee, valeur in SERVICE_DE_LA_CAISSE.items():
        saisies[f"{REGIME}|{annee}|valeur_service"] = valeur
    for annee, valeur in SERVICE_DU_MEMOIRE.items():
        estimees[f"{REGIME}|{annee}|valeur_service"] = valeur
    return saisies, estimees


def main() -> int:
    saisies, estimees = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "décret n° 79-265, article 2 ; décrets annuels ; guides de la CAVOM",
            "saisi_le": date.today().isoformat(),
            "saisies": saisies,
            "estimees": estimees,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : {len(saisies)} valeurs saisies, {len(estimees)} estimées")
    return 0


if __name__ == "__main__":
    sys.exit(main())
