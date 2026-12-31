#!/usr/bin/env python3
"""Le prix et la valeur du point de la complémentaire de la CAVEC, de 1953 à
2027, saisis depuis les décrets et les publications de la caisse, de la CNAVPL
et du COR.

    python scripts/fetch/cavec_points.py

Rien n'est téléchargé. Le régime complémentaire des experts-comptables et des
commissaires aux comptes sert des points : l'article 2 du décret n° 53-506 en
attache un nombre à chaque classe de cotisation, et « le montant de la retraite
est égal au nombre de points acquis par l'intéressé multiplié par la valeur du
point » (statuts approuvés par l'arrêté du 22 février 2008, article 3.12,
JORFARTI000018197778 ; règlement de 2026, article 1.1.1, JORFARTI000054435943).
Le moteur servait ces cotisations au rendement de 2026, 8,33 %, revalorisées
aux prix, quand la caisse servait 12,65 % en 2000 et 10,60 % en 2009.

LES POINTS SONT CEUX D'AUJOURD'HUI. Au 1er janvier 2009, « la valeur de service
du point est divisée par 5, ainsi que la valeur du rachat du point ; le nombre
de points a été augmenté dans les mêmes proportions » (CNAVPL, document n° 11 de
la séance du COR du 8 avril 2009, page 26) : les 48 points de la classe 4 en
valent 240.

LE PRIX DU POINT (``salaire_reference``) : la première classe de l'exercice
(`regimes/classes_cotisation_epoques.yaml`, d'où le script la lit) divisée par
ses points d'aujourd'hui, 240 jusqu'en 2008, 48 de 2009 à 2025, 54 en 2026. Il
se vérifie : 9,43 € en 2008, 10 € en 2009, année où la Direction de la sécurité
sociale écrit « Valeur d'achat du point : 10,01 € » (même séance, document n° 11
bis). Niveau ``moyenne`` quand le décret de l'exercice est lu, ``estimee`` quand
son montant est ramené d'un autre au rapport des plafonds, avant 1980 seulement :
une année y inscrit alors les points de sa classe, sans que son prix soit connu.

LA VALEUR DE SERVICE, en points d'aujourd'hui.

- Niveau ``moyenne`` : 0,086 € en 1959 et 1969, 0,142 € en 1979, 0,686 € en 1989
  et 0,899 € en 1999 (« Brochure institutionnelle » de la caisse, page 4) ;
  1,061 € en 2009 (CNAVPL, même document, annexe 5) ; 1,123 € en 2016 (guide
  annuel de la caisse) ; 1,140 € en 2018 (COR, séance du 20 décembre 2018,
  document n° 7) ; 1,186 €, 1,20 €, 1,2672 €, 1,3450 €, 1,3710 €, 1,3850 € et
  1,3850 € de 2021 à 2027 (cavec.fr, articles du 3 janvier 2022 au 17 décembre
  2026 ; guides de la CNAVPL de 2024 à 2026).
- Niveau ``estimee`` : de 2000 à 2008, le rendement que la CNAVPL a tracé pour le
  COR (document n° 11, page 17), lu au vecteur du graphique, multiplié par le
  prix ; la croissance du point que publie la CAVAMAC (rapport annuel 2025,
  +39,3 % de 2005 à 2026) rend la même valeur de 2005, 0,994 €. 1,115 € en 2014,
  1,126 € en 2017 et 1,176 € en 2020, lues chez des tiers qui citent la caisse
  (docplayer.fr/11845174, anecs.org, la-retraite-en-clair.fr). Les années entre deux valeurs, à
  croissance constante.

Avant 1959, le moteur ramène la valeur de 1959 aux prix et le dit par la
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

from retraite_notionnelle.donnees.chargement import charger_serie_annuelle  # noqa: E402
from retraite_notionnelle.donnees.regimes import ClassesCotisation  # noqa: E402

REGIME = "cavec_complementaire"
SORTIE = Path("data/brut/cavec_points.json")

#: Points d'aujourd'hui de la première classe de la grille.
POINTS_DE_LA_CLASSE = ((1953, 2008, 48 * 5), (2009, 2025, 48), (2026, 2026, 54))
#: Exercices dont la grille est publiée entière (`classes_cotisation.csv`).
GRILLES_PUBLIEES = {2026}
#: Valeur de service publiée par la caisse, la CNAVPL ou le COR.
SERVICE_PUBLIE = {
    1959: 0.086, 1969: 0.086, 1979: 0.142, 1989: 0.686, 1999: 0.899,
    2009: 1.061, 2016: 1.123, 2018: 1.140, 2021: 1.186, 2022: 1.20,
    2023: 1.2672, 2024: 1.3450, 2025: 1.3710, 2026: 1.3850, 2027: 1.3850,
}
#: Rendement de l'année, en pourcentage, lu au vecteur du graphique de la
#: CNAVPL ; multiplié par le prix, il rend la valeur de service.
RENDEMENT_DU_GRAPHIQUE = {
    2000: 12.65, 2001: 12.59, 2002: 12.59, 2003: 12.60, 2004: 12.38,
    2005: 12.00, 2006: 11.61, 2007: 11.23, 2008: 11.01,
}
#: Valeur de service lue chez des tiers.
SERVICE_DES_TIERS = {2014: 1.115, 2017: 1.126, 2020: 1.176}


def entre_deux(valeurs: dict[int, float]) -> dict[int, float]:
    """Les années qui manquent entre deux valeurs, à croissance constante."""
    annees = sorted(valeurs)
    return {
        annee: round(valeurs[avant] * (valeurs[apres] / valeurs[avant])
                     ** ((annee - avant) / (apres - avant)), 4)
        for avant, apres in zip(annees, annees[1:])
        for annee in range(avant + 1, apres)
    }


def series() -> dict[str, dict[str, float]]:
    """Les valeurs ``saisies`` et ``estimees``, par clé de la table."""
    classes = ClassesCotisation(RACINE / "data")
    plafond = charger_serie_annuelle(
        RACINE / "data/reference/macro/plafond_securite_sociale.csv",
        colonne_valeur="pass_eur", nom="pass")
    epoques = yaml.safe_load(
        (RACINE / "data/reference/regimes/classes_cotisation_epoques.yaml")
        .read_text(encoding="utf-8"))[REGIME]["epoques"]
    lues = {int(a) for epoque in epoques for a in epoque["montants"]} | GRILLES_PUBLIEES
    prix: dict[int, float] = {}
    for debut, fin, points in POINTS_DE_LA_CLASSE:
        for annee in range(debut, fin + 1):
            millesime = classes.annee_grille(REGIME, annee)
            montant = (classes.grille(REGIME, annee)[0].cotisation
                       * plafond(annee) / plafond(millesime))
            prix[annee] = round(montant / points, 6)
    service = {annee: round(taux / 100 * prix[annee], 4)
               for annee, taux in RENDEMENT_DU_GRAPHIQUE.items()} | SERVICE_DES_TIERS
    service |= entre_deux(SERVICE_PUBLIE | service)
    niveaux: dict[str, dict[str, float]] = {"saisies": {}, "estimees": {}}
    for annee, valeur in prix.items():
        niveaux["saisies" if annee in lues else "estimees"][
            f"{REGIME}|{annee}|salaire_reference"] = valeur
    for nom, valeurs in (("saisies", SERVICE_PUBLIE), ("estimees", service)):
        for annee, valeur in valeurs.items():
            niveaux[nom][f"{REGIME}|{annee}|valeur_service"] = valeur
    return niveaux


def main() -> int:
    niveaux = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "décret n° 53-506, article 2 ; décrets annuels ; publications "
                      "de la CAVEC et de la CNAVPL ; documents du COR de 2009 et 2018",
            "saisi_le": date.today().isoformat(),
            **niveaux,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : " + ", ".join(f"{len(v)} {n}" for n, v in niveaux.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
