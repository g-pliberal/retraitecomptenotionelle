#!/usr/bin/env python3
"""La valeur du trimestre de la complémentaire de la CAVP, en répartition, de
2008 à 2026, saisie depuis les publications de la caisse.

    python scripts/fetch/cavp_points.py

Rien n'est téléchargé. La pension du volet en répartition est « le produit du
nombre de trimestres de cotisations validés par la valeur d'un trimestre de
retraite » (règlement du 10 juillet 2026, article 9 ; statuts du 11 mai 2009,
article 13) : un point est un trimestre (`points_par_trimestre_valide: 1`), et
la valeur du point, le quart de la valeur de l'année validée que vote le
conseil d'administration.

LA SÉRIE est celle des nés depuis 1956, « applicable à l'âge du taux plein
fixé au 1° de l'article L. 351-8 » (règlement de 2026, article 8) ; les autres
générations la reçoivent multipliée par leur coefficient (fiche
`cavp_valeur_par_generation`). Avant 2018, la caisse ne publie que la valeur
des nés jusqu'en 1952, comme en 2019 et 2021 : la série la divise par 0,96,
le rapport que la caisse
sert (264,58 / 275,61 en 2018, 275,28 / 286,754 en 2020), et le coefficient de
0,96 la rend telle quelle. Les valeurs lues ou tirées d'une valeur lue par ce
rapport ou par une revalorisation publiée sont ``moyenne`` ; 2009 à 2011, 2014
et 2015, que rien ne donne, sont interpolées au taux constant, ``estimee``.
Avant 2008, le moteur ramène la valeur de 2008 par les prix.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date
from pathlib import Path

REGIME = "cavp_complementaire"
SORTIE = Path("data/brut/cavp_points.json")
#: Valeur des nés jusqu'en 1952, rapportée à celle des nés depuis 1956.
RAPPORT = 0.96

#: Valeur de l'année validée des nés depuis 1956 (taux plein à 67 ans).
TAUX_PLEIN_A_67_ANS = {
    2018: 275.61,   # mémento 2018 ; COR, 20 décembre 2018, document n° 7, p. 12
    2020: 286.754,  # conseil d'administration de 2019 : 11 972 € pour 167 trimestres
    2022: 294.84,   # chiffres clés 2022
    2023: 308.40,   # « Quelles revalorisations en 2023 ? » : 12 953 € pour 42 annuités
    2024: 320.75,   # mémento 2024
    2025: 326.84,   # mémento 2025
    2026: 328.80,   # chiffres clés de juillet 2026 : 13 974 € pour 42,5 annuités
}
#: Valeur des nés jusqu'en 1952, seule publiée avant 2018, et en 2019 et 2021.
NES_AVANT_1953 = {
    2008: 207.00,  # COR, 8 avril 2009, document n° 11 bis (montants 2008)
    2012: 254.00,  # guide pratique, octobre 2012 : 10 414 € pour 41 annuités
    2013: 259.10,  # guide pratique, octobre 2013 : 10 623 € pour 41 annuités
    2016: 264.58,  # mémento 2016
    2017: 264.58,  # mémento 2017
    2019: 269.89,  # mémento 2019, générations 1952 et précédentes
    2021: 279.41,  # mémento 2021, générations 1952 et précédentes
}


def series() -> tuple[dict[str, float], dict[str, float]]:
    """Les valeurs du trimestre saisies et estimées, par clé de la table."""
    annuites = {a: v / RAPPORT for a, v in NES_AVANT_1953.items()}
    annuites.update(TAUX_PLEIN_A_67_ANS)
    estimees_annuelles: dict[int, float] = {}
    for debut, fin in ((2008, 2012), (2013, 2016)):
        for k in range(1, fin - debut):
            estimees_annuelles[debut + k] = annuites[debut] * math.exp(
                math.log(annuites[fin] / annuites[debut]) * k / (fin - debut))
    cle = f"{REGIME}|{{}}|valeur_service"
    saisies = {cle.format(a): round(v / 4, 6) for a, v in sorted(annuites.items())}
    estimees = {cle.format(a): round(v / 4, 6)
                for a, v in sorted(estimees_annuelles.items())}
    return saisies, estimees


def main() -> int:
    saisies, estimees = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "mémentos, guides et chiffres clés de la CAVP ; COR",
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
