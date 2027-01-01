#!/usr/bin/env python3
"""Le prix d'achat et la valeur de service du point de la complémentaire de la
CARPV, saisis depuis les textes et les publications de la caisse.

    python scripts/fetch/carpv_points.py

Rien n'est téléchargé. La classe de cotisation ouvre des points (décret
n° 50-1318, article 2, version de 1997 : « Les cotisations des classes […] A,
B, C et D donnent respectivement droit à […] 12, 16, 20 et 24 points de
retraite » ; depuis 2026, A, B, C, D et E, 12, 17, 21, 25 et 28 points),
achetés au prix de l'année, et servis à la valeur du point que fixe le conseil
d'administration (statuts consolidés de 2013, article 27 ; règlement de 2026,
article 4). Le moteur servait ces
cotisations au rendement de l'année du départ, revalorisées aux prix : un
vétérinaire en classe B de 2019 à 2026 en tirait 4 239,46 € par an au lieu de
4 484,50 €.

LE PRIX D'ACHAT (``salaire_reference``), appel compris, d'où un taux d'appel
de 1 : l'appel de la CARPV ne retranche pas de points. De 2001 à 2015, « 30
AMO depuis 1997 X taux d'appel » (site de la caisse, rc-cotisation.html,
captures de 2008 à 2013 ; les-cotisations/rc, 2015 et 2016) ; de 2016 à 2025,
le décret annuel des cotisations (en 2018, 460 € : décret n° 2018-1033,
article 1er, qui remplace les 461 € du décret n° 2017-730) ; 2026, 10 234 €
pour 17 points (livret 2026 de la caisse). Avant 2001, la caisse ne donne que
« 1997 à 2001 | 77,0 % | 11,24 * » avec « * Valeur en 2001 » : aucun prix n'est
saisi, et ces années comptent les points de leur classe, que le décret de 1997
écrit et qui se déduisent avant lui (`classes_cotisation_epoques.yaml`,
`points_de_la_classe`).

LA VALEUR DE SERVICE, fixée chaque 1er janvier par le conseil
d'administration : table « Point de retraite / Variation » de la caisse de
1997 à 2013 (rc-prestations, captures de 2010 à 2013), et 1996 tirée de 30,70 €
et de sa variation de -4,00 % ; 34,62 € en 2015 (lexique de la caisse) ;
livrets et rapport annuel de 2023 à 2026. Cinq années ne viennent que de
pages de tiers, au niveau ``estimee`` : 2014 (34,62 €, gestiondepatrimoine.com),
2018 (34,76 €, mon-assurance-madelin.fr, avec le point de base de 0,5672 €),
2020 (35,78 €, la-retraite-en-clair.fr, avec les cotisations de 2020), 2021
(35,78 €, strategies-sociales.com, novembre 2021) et 2022 (36,16 €, Lefebvre
Dalloz, EDIXIT de juillet 2022, que recoupe le rendement de 7,18 % que la
caisse publie pour 2022). Une année sans valeur (2016, 2017, 2019) garde la
dernière connue : les 36,42 € que PagesJaunes donne pour 2016 ne sont pas
repris, entre les 34,62 € de 2015 et les 34,76 € de 2018 lus ailleurs.

Préparé le 24 novembre 2026 (dossier du projet, carpv-complementaire), saisi
le 4 décembre 2026 ; 2014, 2020 et 2022 ajoutées le même jour.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

REGIME = "carpv_complementaire"
SORTIE = Path("data/brut/carpv_points.json")

#: Prix d'achat du point, appel compris.
PRIX_D_ACHAT = {
    2001: 260.00, 2002: 270.32, 2003: 280.32, 2004: 303.45, 2005: 316.85,
    2006: 334.53, 2007: 352.94, 2008: 368.93, 2009: 386.45, 2010: 397.50,
    2011: 402.60, 2012: 415.41, 2013: 426.00, 2014: 428.74, 2015: 441.17,
    2016: 446.00, 2017: 451.50, 2018: 460.00, 2019: 469.20, 2020: 473.44,
    2021: 487.64, 2022: 503.74, 2023: 539.00, 2024: 570.26, 2025: 591.36,
    2026: 10_234 / 17,
}
#: Valeur de service lue chez la caisse.
SERVICE_DE_LA_CAISSE = {
    1996: 30.70 / 0.96, 1997: 30.70, 1998: 31.06, 1999: 31.21, 2000: 31.40,
    2001: 32.03, 2002: 32.16, 2003: 32.40, 2004: 32.70, 2005: 32.96,
    2006: 33.26, 2007: 33.22, 2008: 32.92, 2009: 33.32, 2010: 32.92,
    2011: 33.34, 2012: 33.89, 2013: 34.40, 2015: 34.62, 2023: 37.79,
    2024: 39.42, 2025: 39.50, 2026: 39.54,
}
#: Valeur de service lue sur des pages de tiers seulement.
SERVICE_DE_TIERS = {
    2014: 34.62, 2018: 34.76, 2020: 35.78, 2021: 35.78, 2022: 36.16,
}


def series() -> tuple[dict[str, float], dict[str, float]]:
    """Les valeurs saisies et estimées, par clé de la table."""
    saisies: dict[str, float] = {}
    for annee, prix in PRIX_D_ACHAT.items():
        saisies[f"{REGIME}|{annee}|salaire_reference"] = round(prix, 6)
        saisies[f"{REGIME}|{annee}|taux_appel"] = 1.0
    for annee, service in SERVICE_DE_LA_CAISSE.items():
        saisies[f"{REGIME}|{annee}|valeur_service"] = round(service, 2)
    estimees = {f"{REGIME}|{annee}|valeur_service": service
                for annee, service in SERVICE_DE_TIERS.items()}
    return dict(sorted(saisies.items())), dict(sorted(estimees.items()))


def main() -> int:
    saisies, estimees = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "décret n° 50-1318, article 2 ; décrets annuels ; site, "
                      "livrets et rapport annuel de la CARPV",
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
