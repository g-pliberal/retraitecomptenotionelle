#!/usr/bin/env python3
"""Le prix et la valeur du point de la complémentaire de la CAVAMAC, de 1968 à
2027, saisis depuis les publications de la caisse, de la CNAVPL et du COR.

    python scripts/fetch/cavamac_points.py

Rien n'est téléchargé. Le régime complémentaire des agents généraux d'assurance
sert des points : « le nombre de points de retraite acquis […] est égal au
rapport entre le montant de la cotisation et le coefficient de référence (prix
d'achat du point) », et la pension en est le produit par la valeur de service
(statuts approuvés en 2011, JORFARTI000024270173 ; arrêté du 20 novembre 2017,
JORFARTI000036100364 ; règlement de 2026, articles 1er et 15,
JORFARTI000054436046). La cotisation qui achète est la part statutaire, 6,30 %
des commissions, sans la fraction du taux d'appel qui dépasse 100 % (fiche du
régime, `taux_calcul_points`). Le moteur la servait à 5,04 %, revalorisée aux
prix.

LA VALEUR DE SERVICE.

- Niveau ``moyenne`` : 0,326 € en 2009 (CNAVPL, document n° 11 de la séance du
  COR du 8 avril 2009, annexe 5) ; 0,3511 € en 2018 (COR, séance du 20 décembre
  2018, document n° 7) ; 0,3653 € en 2022 (rapport annuel 2025 de la caisse) ;
  0,3829 €, 0,3994 €, 0,4082 €, 0,4123 € et 0,4218 € de 2023 à 2027 (fiches de la
  caisse et guides de la CNAVPL).
- Niveau ``estimee`` : de 2005 à 2021, la croissance annuelle du point que la
  caisse trace (même rapport, page 10), lue au vecteur du graphique et remontée
  depuis 2022. Elle repasse à deux dix-millièmes près par les 0,326 € de 2009 et les
  0,3511 € de 2018.

LE PRIX D'ACHAT (``salaire_reference``).

- Niveau ``moyenne`` : 6,463 € en 2009, que rendent les trois cas types de la
  Direction de la sécurité sociale (même séance de 2009, document n° 11 bis :
  34 308 € de commissions à 6,30 % y achètent 334,43 points, « valeur d'achat du
  point : 6,46 € ») ; 6,966 € en 2018 (COR) ; 7,597 €, 7,9246 €, 8,0992 €,
  8,1806 € et 8,3690 € de 2023 à 2027 (caisse).
- Niveau ``estimee`` : de 2005 à 2022, la valeur de service divisée par 5,04 %, le
  rendement que la caisse maintient et que ces sept années vérifient. De 2000 à
  2004, par le rendement de l'année, celui que la CNAVPL a tracé pour le COR
  (document n° 11, page 17) rendu à la part statutaire par le taux d'appel : de
  5,84 % à 4,96 %, la valeur de 2005 étant ramenée aux prix. Avant 2000, aucun
  prix ni rendement n'est publié : celui de 2000 ramené aux prix, soit 5,84 %
  chaque année — un minimum, la réforme de 1998 ayant visé « à diminuer le
  rendement ».

Avant 2005, le moteur ramène la valeur de 2005 aux prix et le dit par la
fiabilité.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.donnees.chargement import charger_serie_annuelle  # noqa: E402

REGIME = "cavamac_complementaire"
SORTIE = Path("data/brut/cavamac_points.json")

#: Valeur de service publiée par la caisse, la CNAVPL ou le COR.
SERVICE_PUBLIE = {
    2009: 0.326, 2018: 0.3511, 2022: 0.3653, 2023: 0.3829, 2024: 0.3994,
    2025: 0.4082, 2026: 0.4123, 2027: 0.4218,
}
#: Croissance du point au 1er janvier, en pourcentage, lue au graphique.
CROISSANCE_DU_GRAPHIQUE = {
    2006: 2.32, 2007: 1.30, 2008: 1.91, 2009: 2.20, 2010: 0.31, 2011: 1.69,
    2012: 1.69, 2013: 1.50, 2014: 1.16, 2015: 0.0, 2016: 0.0, 2017: 0.21,
    2018: 0.92, 2019: 1.54, 2020: 1.01, 2021: 0.39, 2022: 1.11,
}
#: Coefficient de référence publié, ou rendu par les cas types de 2009.
PRIX_PUBLIE = {
    2009: 6.463, 2018: 6.966, 2023: 7.597, 2024: 7.9246, 2025: 8.0992,
    2026: 8.1806, 2027: 8.3690,
}
#: Rendement de la part statutaire que la caisse maintient depuis 2005.
RENDEMENT_CONSTANT = 0.0504
#: Rendement de la cotisation appelée, en pourcentage, au graphique de la
#: CNAVPL, et le taux d'appel de l'année.
RENDEMENT_APPELE = {
    2000: (4.584, 1.275), 2001: (4.484, 1.275), 2002: (4.291, 1.295),
    2003: (4.085, 1.295), 2004: (3.473, 1.429),
}
CREATION = 1968


def series() -> dict[str, dict[str, float]]:
    """Les valeurs ``saisies`` et ``estimees``, par clé de la table."""
    inflation = charger_serie_annuelle(
        RACINE / "data/reference/macro/ipc_annuel.csv",
        colonne_valeur="variation", nom="inflation")

    def ramener(valeur: float, depuis: int, annee: int) -> float:
        """Une valeur de ``depuis`` aux prix d'une année antérieure."""
        for exercice in range(depuis, annee, -1):
            valeur /= 1 + inflation(exercice)
        return valeur

    service: dict[int, float] = {2022: SERVICE_PUBLIE[2022]}
    for annee in range(2022, 2005, -1):
        service[annee - 1] = service[annee] / (1 + CROISSANCE_DU_GRAPHIQUE[annee] / 100)

    achat = {annee: valeur / RENDEMENT_CONSTANT for annee, valeur in service.items()}
    for annee, (rendement, appel) in RENDEMENT_APPELE.items():
        achat[annee] = ramener(service[2005], 2005, annee) / (rendement / 100 * appel)
    premier = min(RENDEMENT_APPELE)
    for annee in range(CREATION, premier):
        achat[annee] = ramener(achat[premier], premier, annee)

    niveaux: dict[str, dict[str, float]] = {"saisies": {}, "estimees": {}}
    for mesure, publiees, estimees in (
            ("valeur_service", SERVICE_PUBLIE, service),
            ("salaire_reference", PRIX_PUBLIE, achat)):
        for annee, valeur in publiees.items():
            niveaux["saisies"][f"{REGIME}|{annee}|{mesure}"] = valeur
        for annee, valeur in sorted(estimees.items()):
            if annee not in publiees:
                niveaux["estimees"][f"{REGIME}|{annee}|{mesure}"] = round(valeur, 4)
    return niveaux


def main() -> int:
    niveaux = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "publications de la CAVAMAC ; documents du COR de 2009 et 2018 ; "
                      "guides de la CNAVPL",
            "saisi_le": date.today().isoformat(),
            **niveaux,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : " + ", ".join(f"{len(v)} {n}" for n, v in niveaux.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
