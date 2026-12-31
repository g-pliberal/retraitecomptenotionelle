#!/usr/bin/env python3
"""Le prix et la valeur du point de la complémentaire de la CAVOM, de 1979 à
2026, saisis depuis les textes, les guides de la caisse et ceux de la CNAVPL.

    python scripts/fetch/cavom_points.py

Rien n'est téléchargé. Le régime complémentaire des officiers ministériels
sert des points : la pension est le produit des points acquis par la valeur de
service, et chaque année achète les siens à son prix.

LE PRIX DU POINT (``salaire_reference``), en points d'aujourd'hui.

- De 1979 à 2015, le décret n° 79-265, article 2, attache à chaque classe de
  cotisation des points au prorata de son montant, la classe spéciale en
  portant deux : le prix est la classe spéciale du décret de l'exercice
  (`regimes/classes_cotisation_epoques.yaml`, d'où le script la lit) divisée
  par ses points — deux, multipliés par dix au 1er janvier 2013 (vingt points
  d'aujourd'hui) jusqu'en 2012, dix-huit de 2013 à 2015 (décret n° 2012-1522,
  dont l'article 3 porte le facteur dix). Niveau ``moyenne``.
- Depuis 2016, la cotisation est proportionnelle et « il est attribué à chaque
  affilié un nombre de points de retraite […] correspondant à la division du
  montant de la cotisation effectivement acquittée par la valeur d'achat du
  point » (statuts, arrêté du 30 décembre 2015, JORFARTI000031740853). Le
  décret des cotisations de chaque exercice porte cette valeur d'achat :
  niveau ``haute``. Le moteur servait ces cotisations au rendement de 2016,
  6,12 %, revalorisées aux prix.

LA VALEUR DE SERVICE, en points d'aujourd'hui.

- Niveau ``moyenne`` : 27,30 € en 2009, soit 2,73 € depuis la conversion par
  dix (CNAVPL, document n° 11 de la séance du COR du 8 avril 2009, annexe 5) ;
  2,82 € en 2018 (COR, séance du 20 décembre 2018, document n° 7) ; 2,91 €,
  3,1163 € et 3,3745 € en 2021, 2023 et 2026 (guides de la caisse) ; 3,2659 €
  et 3,3312 € en 2024 et 2025 (guides de la CNAVPL).
- Niveau ``estimee`` : de 2000 à 2008, le rendement que la CNAVPL a tracé pour
  le COR (même document, page 17), lu au vecteur du graphique, multiplié par le
  prix du décret. Le texte du document en écrit les deux bouts, 17,51 % et
  13 %, et la croissance du point que publie la CAVAMAC (rapport annuel 2025,
  +34,2 % de 2005 à 2026) rend la même valeur de 2005, 2,51 €. De 2014 à 2016,
  2,80 €, lue dans un mémoire d'actuariat (annexe 6, rendement × valeur
  d'achat) ; de 2010 à 2013, la droite de 2,73 à 2,80 €. Le même mémoire la
  recoupe : il compte en 2012 et 2013 le prix de 2014 (674 € la classe, sa figure
  n° 9), et ses rendements de 8,23 et 7,37 % en font 2,77 et 2,76 €, pour 2,77 et
  2,79 € ici. En 2017, 2019, 2020 et 2022, 6,12 % du prix d'achat, le
  rendement que la caisse publie et que vérifient les sept années lues depuis
  2016.

Une année sans valeur garde la dernière connue ; avant 2000, le moteur ramène
celle de 2000 aux prix et le dit par la fiabilité.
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
#: « Valeur d'achat du point » du décret de l'exercice, et l'article qui la
#: porte. Celle de 2018 est la seconde : le décret n° 2018-1033 a remplacé les
#: 45,98 € du n° 2017-730.
PRIX_DES_DECRETS = {
    2016: 45.76,    # n° 2015-1802, article 2, JORFARTI000031733606
    2017: 45.76,    # n° 2017-730, JORFARTI000034579624
    2018: 46.08,    # n° 2018-1033, article 1er, JORFARTI000037646709
    2019: 46.73,    # JORFARTI000039684598
    2020: 47.39,    # JORFARTI000042760102
    2021: 47.58,    # JORFARTI000043798498
    2022: 48.29,    # JORFARTI000046792893
    2023: 50.9199,  # JORFARTI000048729109
    2024: 53.3641,  # n° 2024-1214, article 6, JORFARTI000050854377
    2025: 54.4317,  # JORFARTI000052565553
    2026: 55.1390,  # n° 2026-1179, article 11, JORFARTI000055260101
}
#: Valeur de service lue dans un document de la CNAVPL ou du COR (2009, 2018,
#: 2024, 2025) ou dans un guide de la caisse (2021, 2023, 2026).
SERVICE_PUBLIE = {2009: 2.73, 2018: 2.82, 2021: 2.91, 2023: 3.1163,
                  2024: 3.2659, 2025: 3.3312, 2026: 3.3745}
#: Rendement de l'année, en pourcentage, lu au vecteur du graphique de la
#: CNAVPL ; multiplié par le prix du décret, il rend la valeur de service.
RENDEMENT_DU_GRAPHIQUE = {
    2000: 17.51, 2001: 17.32, 2002: 16.75, 2003: 15.95, 2004: 15.44,
    2005: 14.97, 2006: 14.50, 2007: 14.06, 2008: 13.54,
}
#: Valeur de service lue dans le mémoire d'actuariat.
SERVICE_DU_MEMOIRE = {2014: 2.80, 2015: 2.80, 2016: 2.80}
#: Rendement publié de la section depuis 2016 (guide de la caisse) : pour les
#: années dont la valeur de service n'est pas lue, arrondie au centime comme
#: elle l'était jusqu'en 2022.
RENDEMENT_PUBLIE = 0.0612
SERVICE_AU_RENDEMENT = (2017, 2019, 2020, 2022)


def series() -> dict[str, dict[str, float]]:
    """Les valeurs de chaque niveau, par clé de la table : ``textes`` pour les
    prix des décrets depuis 2016, ``saisies`` et ``estimees``."""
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
    textes = {f"{REGIME}|{annee}|salaire_reference": prix
              for annee, prix in PRIX_DES_DECRETS.items()}

    service = {annee: round(taux / 100
                            * saisies[f"{REGIME}|{annee}|salaire_reference"], 4)
               for annee, taux in RENDEMENT_DU_GRAPHIQUE.items()}
    service |= SERVICE_DU_MEMOIRE
    debut, fin = 2009, min(SERVICE_DU_MEMOIRE)
    pas = (service[fin] - SERVICE_PUBLIE[debut]) / (fin - debut)
    service |= {annee: round(SERVICE_PUBLIE[debut] + pas * (annee - debut), 4)
                for annee in range(debut + 1, fin)}
    service |= {annee: round(RENDEMENT_PUBLIE * PRIX_DES_DECRETS[annee], 2)
                for annee in SERVICE_AU_RENDEMENT}
    for annee, valeur in SERVICE_PUBLIE.items():
        saisies[f"{REGIME}|{annee}|valeur_service"] = valeur
    for annee, valeur in service.items():
        estimees[f"{REGIME}|{annee}|valeur_service"] = valeur
    return {"textes": textes, "saisies": saisies, "estimees": estimees}


def main() -> int:
    niveaux = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "décret n° 79-265, article 2 ; décrets annuels ; guides de la "
                      "CAVOM et de la CNAVPL ; documents du COR de 2009 et 2018",
            "saisi_le": date.today().isoformat(),
            **niveaux,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : " + ", ".join(f"{len(v)} {n}" for n, v in niveaux.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
