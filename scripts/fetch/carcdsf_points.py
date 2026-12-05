#!/usr/bin/env python3
"""Le prix d'achat et la valeur de service du point de la complémentaire de la
CARCDSF, saisis depuis les décrets annuels et les publications de la caisse.

    python scripts/fetch/carcdsf_points.py

Rien n'est téléchargé. Le décret n° 50-28 du 6 janvier 1950, article 2, fait
acheter des points : la classe I obligatoire en ouvre douze de 1981 à 1985,
l'appel général dix-huit de 1986 à 1996, la cotisation forfaitaire six depuis
1997, et la proportionnelle « un nombre de points supplémentaires variable,
obtenu en divisant le montant de cette cotisation par le coût d'acquisition
d'un point de retraite, attribué au titre de la cotisation forfaitaire »
(LEGIARTI000006760436). Le moteur servait ces cotisations au rendement : une
chirurgienne-dentiste née en 1955, installée en 1981 et partie à 67 ans, en
tirait 14 860,51 € ; aux points, 18 250,03 €.

LE PRIX D'ACHAT (``salaire_reference``), sans appel (taux d'appel de 1) : le
forfait du décret de l'année divisé par les points qu'il ouvre — 4 980 F pour
douze points en 1981 (décret n° 81-870), 9 120 F en 1990 (n° 90-311), 8 100 F
pour six en 1997 (n° 97-830), 448,40 € en 2020, 518 € en 2024 et 529,80 € en
2025 (n° 2020-1738, 2024-1214 et 2025-1076) — ; le forfait de 2026 n'est écrit
que par la caisse. Les décrets de 1983, de 1986 à 1988 et
de 1991 manquent à l'index : leur prix est interpolé (``estimee``), et le
forfait de la fiche en est le multiple, si bien que leurs points n'en
dépendent pas. Avant 1981 (``estimee``), aucun nombre de points n'est lu :
douze présumés, d'après la classe I de 1981 et les 4 400 F de 1980 (décret
n° 80-371), au prix de 1980 ramené sur les prix.

LA VALEUR DE SERVICE, que la caisse fixe chaque année : 136 F de 1999 à 2001
(Lettre de la CARCD n° 8, bulletins), puis les bulletins, mémentos et guides
jusqu'aux 31,82 € de 2026. Introuvables, et interpolées (``estimee``) : 2006,
2013, 2015, 2016, 2018 et 2019 ; 2014 ne vient que d'une fiche de Gereso. De
1991 à 1998, lue sur un graphique de la caisse ; avant 1991, la valeur de 1991
ramenée sur les prix. Les sources, année par année, sont dans le dossier du
projet (carcdsf-complementaire, textes.md).

Préparé le 24 novembre 2026, saisi le 5 décembre 2026.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

REGIME = "carcdsf_complementaire"
SORTIE = Path("data/brut/carcdsf_points.json")
FRANC = 6.55957

#: Prix d'achat du point lu au décret de l'année ou chez la caisse, en francs
#: jusqu'en 2001.
PRIX_EN_FRANCS = {
    1981: 415, 1982: 465, 1984: 545, 1985: 580, 1989: 716, 1990: 760,
    1992: 985, 1993: 1035, 1994: 1140, 1995: 1300, 1996: 1340, 1997: 1350,
    1998: 1470, 1999: 1600, 2000: 1700, 2001: 1700,
}
PRIX_EN_EUROS = {
    2002: 277.0, 2003: 295.0, 2004: 309.0, 2005: 324.0, 2006: 340.0,
    2007: 352.0, 2008: 360.0, 2009: 368.0, 2010: 372.0, 2011: 378.0,
    2012: 388.0, 2013: 399.0, 2014: 407.0, 2015: 416.0, 2016: 419.0,
    2017: 426.0, 2018: 433.0, 2019: 444.0, 2020: 448.4, 2021: 448.4,
    2022: 461.5, 2023: 493.3, 2024: 518.0, 2025: 529.8, 2026: 535.1,
}
#: Prix présumé (avant 1981) ou interpolé (1983, 1986 à 1988, 1991), en euros.
PRIX_ESTIMES = {
    1955: 11.235425, 1956: 11.45901, 1957: 11.850336, 1958: 13.639025,
    1959: 14.477553, 1960: 14.980648, 1961: 15.483698, 1962: 16.210348,
    1963: 16.992983, 1964: 17.551882, 1965: 17.999104, 1966: 18.502179,
    1967: 19.005254, 1968: 19.843765, 1969: 21.129443, 1970: 22.247402,
    1971: 23.477238, 1972: 24.930479, 1973: 26.719241, 1974: 30.408634,
    1975: 33.98621, 1976: 37.284231, 1977: 40.749801, 1978: 44.43888,
    1979: 49.246278, 1980: 55.897973, 1983: 76.742835, 1986: 93.207329,
    1987: 98.253392, 1988: 103.558617, 1991: 131.89889,
}
#: Valeur de service lue chez la caisse.
SERVICE_DE_LA_CAISSE = {
    1999: 136 / FRANC, 2000: 136 / FRANC, 2001: 136 / FRANC, 2002: 20.74,
    2003: 20.95, 2004: 21.26, 2005: 21.58, 2007: 22.3, 2008: 22.56,
    2009: 23.05, 2010: 23.1, 2011: 23.38, 2012: 23.73, 2017: 24.71,
    2020: 26.53, 2021: 26.88, 2022: 27.55, 2023: 29.34, 2024: 30.81,
    2025: 31.5, 2026: 31.82,
}
#: Valeur de service ramenée sur les prix, lue sur un graphique, interpolée,
#: ou tenue d'un tiers.
SERVICE_ESTIME = {
    1955: 1.951361, 1956: 1.990193, 1957: 2.058158, 1958: 2.368816,
    1959: 2.514451, 1960: 2.601828, 1961: 2.689198, 1962: 2.815402,
    1963: 2.951329, 1964: 3.048398, 1965: 3.126072, 1966: 3.213445,
    1967: 3.300819, 1968: 3.446451, 1969: 3.669747, 1970: 3.863913,
    1971: 4.07751, 1972: 4.329908, 1973: 4.640579, 1974: 5.28135,
    1975: 5.902701, 1976: 6.475499, 1977: 7.077396, 1978: 7.718113,
    1979: 8.553058, 1980: 9.70832, 1981: 11.009235, 1982: 12.310196,
    1983: 13.49456, 1984: 14.494507, 1985: 15.339102, 1986: 15.746815,
    1987: 16.241895, 1988: 16.678802, 1989: 17.28074, 1990: 17.863274,
    1991: 18.446331, 1992: 19.513474, 1993: 19.970821, 1994: 20.275719,
    1995: 20.351944, 1996: 20.428168, 1997: 20.580617, 1998: 20.733066,
    2006: 21.94, 2013: 24.03, 2014: 24.34, 2015: 24.46, 2016: 24.58,
    2018: 25.29, 2019: 25.9,
}


def series() -> tuple[dict[str, float], dict[str, float]]:
    """Les valeurs saisies et estimées, par clé de la table."""
    saisies: dict[str, float] = {}
    estimees: dict[str, float] = {}
    for annee in range(1955, 2027):
        saisies[f"{REGIME}|{annee}|taux_appel"] = 1.0
    for annee, prix in PRIX_EN_FRANCS.items():
        saisies[f"{REGIME}|{annee}|salaire_reference"] = round(prix / FRANC, 6)
    for annee, prix in PRIX_EN_EUROS.items():
        saisies[f"{REGIME}|{annee}|salaire_reference"] = prix
    for annee, service in SERVICE_DE_LA_CAISSE.items():
        saisies[f"{REGIME}|{annee}|valeur_service"] = round(service, 6)
    for annee, prix in PRIX_ESTIMES.items():
        estimees[f"{REGIME}|{annee}|salaire_reference"] = prix
    for annee, service in SERVICE_ESTIME.items():
        estimees[f"{REGIME}|{annee}|valeur_service"] = service
    return dict(sorted(saisies.items())), dict(sorted(estimees.items()))


def main() -> int:
    saisies, estimees = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "décret n° 50-28, article 2 ; décrets annuels des "
                      "cotisations ; bulletins, mémentos et guides de la CARCDSF",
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
