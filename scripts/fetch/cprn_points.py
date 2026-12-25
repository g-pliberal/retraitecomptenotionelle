#!/usr/bin/env python3
"""Le point de la complémentaire des notaires (CPRN) : prix d'achat et valeur de
service du point C, valeur de service du point B, saisis depuis les
publications de la caisse et le rapport de l'IGAS.

    python scripts/fetch/cprn_points.py

Rien n'est téléchargé. « Au titre de la section C, il est attribué à chaque
cotisant un nombre de points correspondant à la division du montant de la
cotisation par le coût d'acquisition du point C » (règlement du régime, arrêté
du 10 juillet 2026, annexe I, article 3, LEGIARTI000054437637). Jusqu'au 25
décembre 2026, le moteur servait ces cotisations au rendement de l'année du
départ, revalorisées aux prix, et croyait que rien n'était publié entre 2013 et
2023. Le point C sert aussi le régime spécial des notaires d'Alsace-Moselle,
aux mêmes deux valeurs (« Section C et Régime de Colmar et Metz »).

LE PRIX D'ACHAT DU POINT C (``salaire_reference``), « coût d'acquisition du
point », sans taux d'appel. De 2004 à 2012, IGAS, rapport n° 2012-110P, tableau
4 (source CRN), au niveau ``haute``. Depuis 2015, 17,69 €, inchangé : rapports
d'activité 2016 (p. 18), 2017 (p. 16), 2018 (p. 25), 2021 (p. 29), 2022
(p. 25), 2024 (p. 13) et 2025 (p. 13) ; les décrets annuels l'écrivent depuis
2019 (« valeur d'acquisition du point de la section C : 17,69 euros » :
n° 2019-1484, 2020-1738, 2021-945, 2022-1633, 2023-1351, 2024-1214, 2025-1076
et 2026-1179). Le même en 2014 : « La valeur d'acquisition du point est de ce
fait figée depuis 2014 » (Fil d'info n° 9, mars 2020, p. 3), au niveau
``haute``. 2013 n'est publié nulle part : entre 16,64 € et 17,69 €, au taux
constant.

LA VALEUR DE SERVICE DU POINT C, au 1er janvier : même tableau de l'IGAS de
2004 à 2012 ; mêmes rapports ensuite, le guide du nouvel affilié de 2024 pour
2024, et pour 2021 la lettre de la caisse, « 0,8104 € (+ 1,30 %) » (Fil d'info
n° 10, octobre 2020, p. 2). 2020 s'en déduit, 0,8000 €, comme de 2019 et des
« + 1,78 % » de l'année (n° 8, janvier 2020, p. 4) : niveau ``haute``.

LA COURBE DU RAPPORT 2023 (p. 17), « Évolution relative des valeurs de point
par rapport à l'inflation », donne les années que rien n'écrit : 2013 et 2014,
pour les deux sections. Ses repères sont tracés en vecteurs, en pourcentage de
hausse depuis 2006 ; calés sur les quinze années connues de chaque point, ils
les rendent à 0,13 point près. D'où + 16,9 et + 19,8 % pour C, + 9,4 et
+ 10,5 % pour B : au niveau ``estimee``.

LA VALEUR DE SERVICE DU POINT B se lit dans
``regimes/cprn_section_b_parametres.csv``, avec la source de chaque année ;
ce script ne fait que la porter à la confrontation. Son prix d'achat n'entre
pas ici : la classe ouvre ses points tels quels.

Saisi le 25 décembre 2026 (action 193).
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SORTIE = Path("data/brut/cprn_points.json")
SECTION_B = "cprn_section_b"
SECTION_C = "cprn_complementaire"
PARAMETRES_B = RACINE / "data/reference/regimes/cprn_section_b_parametres.csv"

#: Coût d'acquisition du point C : IGAS, tableau 4, puis la caisse.
PRIX_IGAS = {2004: 12.95, 2005: 13.87, 2006: 14.88, 2007: 16.34, 2008: 17.73,
             2009: 18.71, 2010: 18.37, 2011: 17.18, 2012: 16.64}
PRIX_DE_LA_CAISSE = {annee: 17.69 for annee in range(2015, 2027)}
#: « Figée depuis 2014 » : Fil d'info n° 9.
PRIX_FIGE = {2014: 17.69}
#: Valeur de service du point C : IGAS, tableau 4, puis la caisse.
SERVICE_IGAS = {2004: 0.5816, 2005: 0.5927, 2006: 0.6058, 2007: 0.6185, 2008: 0.6321,
                2009: 0.6498, 2010: 0.6583, 2011: 0.6702, 2012: 0.6848}
SERVICE_DE_LA_CAISSE = {2015: 0.7404, 2016: 0.7488, 2017: 0.7536, 2018: 0.7632,
                        2019: 0.7860, 2021: 0.8104, 2022: 0.8200, 2023: 0.8630,
                        2024: 0.9083, 2025: 0.9283, 2026: 0.9422}
#: Hausses publiées par le Fil d'info : n° 8 pour 2020.
HAUSSE_2020 = 0.0178
#: Hausse du point C depuis 2006, lue sur la courbe du rapport 2023.
COURBE_C = {2013: 0.169, 2014: 0.198}


def section_c() -> dict[str, dict[str, float]]:
    """Le prix et la valeur de service du point C, par niveau de fiabilité."""
    niveaux = {
        "certifiee": (PRIX_DE_LA_CAISSE, SERVICE_DE_LA_CAISSE),
        "haute": (
            {**PRIX_IGAS, **PRIX_FIGE},
            {**SERVICE_IGAS, 2020: round(SERVICE_DE_LA_CAISSE[2019] * (1 + HAUSSE_2020), 4)},
        ),
        "estimee": (
            {2013: round((PRIX_IGAS[2012] * PRIX_FIGE[2014]) ** 0.5, 2)},
            {annee: round(SERVICE_IGAS[2006] * (1 + hausse), 3)
             for annee, hausse in COURBE_C.items()},
        ),
    }
    return {niveau: {
        **{f"{SECTION_C}|{annee}|salaire_reference": prix for annee, prix in achats.items()},
        **{f"{SECTION_C}|{annee}|valeur_service": valeur for annee, valeur in services.items()},
    } for niveau, (achats, services) in niveaux.items()}


def section_b() -> dict[str, dict[str, float]]:
    """La valeur de service du point B, par niveau de fiabilité, lue dans la
    table des paramètres de la section."""
    lignes = [ligne for ligne in PARAMETRES_B.read_text(encoding="utf-8").splitlines()
              if not ligne.startswith("#")]
    niveaux: dict[str, dict[str, float]] = {}
    for ligne in csv.DictReader(lignes):
        if ligne["valeur_service_b"]:
            niveaux.setdefault(ligne["fiabilite_valeur"], {})[
                f"{SECTION_B}|{ligne['annee']}|valeur_service"] = float(ligne["valeur_service_b"])
    return niveaux


def main() -> int:
    series = {SECTION_B: section_b(), SECTION_C: section_c()}
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "IGAS, rapport n° 2012-110P, tableau 4 ; CPRN, rapports "
                      "d'activité 2016 à 2025, guides du nouvel affilié et "
                      "Fil d'info n° 8, 9 et 10 ; "
                      "décrets annuels des cotisations",
            "saisi_le": date.today().isoformat(),
            **series,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    for section, niveaux in series.items():
        print(f"{section} : " + ", ".join(
            f"{len(valeurs)} au niveau {niveau}" for niveau, valeurs in sorted(niveaux.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
