#!/usr/bin/env python3
"""Le prix et la valeur du point des trois complémentaires des artistes-auteurs
(RAAP, RACD et RACL, gérés par l'IRCEC), de 1962 à 2026, saisis depuis les
publications de la caisse et les décrets.

    python scripts/fetch/ircec_points.py

Rien n'est téléchargé. Les trois régimes servent des points : la cotisation de
l'exercice divisée par le « coefficient de référence » de cet exercice, et la
pension en est le produit par la valeur de service (règlements du 17 avril 2024 :
RAAP, article 20 ; RACD, article 19 ; RACL, article 20). Le moteur les servait au
rendement de l'année du départ, revalorisées aux prix. L'année est ici celle de
l'EXERCICE : le RAAP et le RACL y appellent les revenus de l'année d'avant.

CE QUE LA CAISSE PUBLIE (``publiees``, niveau ``haute``) : les deux valeurs de
chaque régime de 2017 à 2026, dans ses guides de la retraite (2017, 2019, 2020,
2022 et 2026), ses rapports d'activité (2017 à 2025) et ses mémos des valeurs. Les
décrets annuels fixent le même coefficient au RAAP (74,89 € au n° 2017-730, 90,30 €
au n° 2026-1179) ; celui de 2019 (JORFARTI000039684604) répète les 75,58 € de 2018,
mais porte la classe spéciale à 461 €, six points de 76,91 €, le prix que la caisse
publie et applique : c'est lui qui est saisi. Les plafonds et le seuil en euros des
guides les recoupent : 20 points au RACL font 2 737 € de droits en 2020, 10 000 au
RACD 485 000 €.

CE QUE D'AUTRES RAPPORTENT D'ELLE (``relayees``, niveau ``moyenne``) : le RAAP de 2010
à 2016, tenu par un site d'auteurs (le-trait.fr) et par le CAAP, que les classes du
décret recoupent au demi-euro (douze points à 816 € en 2012) ; les trois régimes en
2014, au guide de la retraite de cette année-là, lu par extraits.

CE QUI EST ESTIMÉ (``estimees``, niveau ``estimee``).

- RAAP, prix d'achat de 1962 à 2009 : la classe d'office du décret divisée par ses
  six points ; de 1969 à 1971, celle de 1968 au rapport des plafonds. Le moteur sert
  ces années à six points, sans lire le prix. Valeur de service de 2008 et 2009, lue
  au graphique du rapport 2017 ; de 2007, la même avant le « réajustement conséquent
  de la valeur des points […] en 2008 (+ 20,1 %) […] sans modifier le rendement »
  (même rapport) ; de 2003, au rendement de 12,9 % de cette année-là (le-trait.fr), et
  de 2004 à 2006 au rendement interpolé, la baisse étant régulière « depuis 10 ans »
  en 2013 (La Charte des auteurs). Avant 2003, 12,9 % du prix de l'année : supposé.
- RACD, de 2012 à 2016 : le rendement de 10 % que trace la Cour des comptes (S2025-0834,
  graphique n° 1) et que la caisse dit « maintenu à ce niveau depuis 2006 » (rapport
  2017) ; la valeur de service interpolée entre 2014 et 2017. Avant 2014, la valeur de
  2014 ramenée aux prix, au même rendement, supposé avant 2006.
- RACL, de 2012 à 2016 : le prix monte de 5 % par an jusqu'en 2018, et le rendement de
  la Cour donne la valeur de service ; le seuil de 2016, 2 420 € de droits, rend
  7,865 €. Avant 2012, la valeur de service de 2012 ramenée aux prix, et un prix qui
  la divise par un rendement interpolé à taux constant entre trois années : 1964, où le
  « coefficient de référence » est fixé à 2,24 F (arrêté du 10 juillet 1964,
  JORFTEXT000000442797) ; 1996, 12,84 %, le double de 2017 (« plus de moitié moins
  qu'en 1996 », rapport 2017 : un minimum) ; 2012, 8,13 %. En 1962 et 1963, le prix de
  1964 ramené aux prix.

Aucune valeur de 2027 n'était publiée le 1er janvier 2027.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.donnees.chargement import charger_serie_annuelle  # noqa: E402

RAAP, RACD, RACL = "ircec_raap", "ircec_racd", "ircec_racl"
SORTIE = Path("data/brut/ircec_points.json")
FRANC = 6.55957
POINTS_DE_LA_CLASSE = 6

#: (prix d'achat, valeur de service) de chaque exercice, publiés par la caisse.
PUBLIES = {
    RAAP: {2017: (74.89, 8.24), 2018: (75.58, 8.31), 2019: (76.91, 8.46),
           2020: (77.83, 8.56), 2021: (78.37, 8.62), 2022: (79.15, 8.71),
           2023: (83.03, 9.05), 2024: (87.60, 9.55), 2025: (89.00, 9.70),
           2026: (90.30, 9.75)},
    RACD: {2017: (3.66, 0.366), 2018: (3.69, 0.369), 2019: (3.76, 0.376),
           2020: (3.88, 0.381), 2021: (3.97, 0.381), 2022: (4.01, 0.385),
           2023: (4.23, 0.398), 2024: (4.56, 0.411), 2025: (4.71, 0.419),
           2026: (4.78, 0.421)},
    RACL: {2017: (8.258, 0.530), 2018: (8.671, 0.535), 2019: (8.827, 0.545),
           2020: (8.896, 0.552), 2021: (8.903, 0.552), 2022: (8.992, 0.558),
           2023: (9.436, 0.576), 2024: (10.041, 0.602), 2025: (10.202, 0.612),
           2026: (10.304, 0.618)},
}
#: Ceux que d'autres rapportent d'elle.
RELAYES = {
    RAAP: {2010: (64.50, 7.70), 2011: (66.00, 7.79), 2012: (68.00, 7.94),
           2013: (71.00, 8.10), 2014: (73.00, 8.18), 2015: (74.67, 8.22),
           2016: (74.80, 8.23)},
    RACD: {2014: (3.64, 0.364)},
    RACL: {2014: (7.134, 0.526)},
}

#: RAAP : valeur de service lue au graphique du rapport 2017, hausse de 2008,
#: rendement de 2003.
SERVICE_DU_GRAPHIQUE = {2008: 7.40, 2009: 7.59}
HAUSSE_DE_2008 = 0.201
RENDEMENT_RAAP_2003 = 0.129
#: RACD : le rendement que la caisse tient.
RENDEMENT_RACD = 0.10
#: RACL : prix et valeur de service de 2012 à 2016, que rendent la hausse de 5 %
#: par an et les rendements de la Cour.
RACL_DEDUIT = {2012: (6.471, 0.526), 2013: (6.794, 0.526),
               2015: (7.490, 0.528), 2016: (7.865, 0.529)}
PRIX_RACL_1964 = 2.24 / FRANC
RENDEMENT_RACL_1996 = 2 * 0.0642
CREATION = {RAAP: 1962, RACD: 1964, RACL: 1962}


def _classe_d_office() -> dict[int, float]:
    """Le montant de la classe d'office du RAAP, par exercice, lu aux décrets."""
    chemin = RACINE / "data/reference/regimes/classes_cotisation.csv"
    with open(chemin, encoding="utf-8") as f:
        lignes = csv.DictReader(ligne for ligne in f if not ligne.startswith("#"))
        return {int(ligne["annee"]): float(ligne["cotisation"])
                for ligne in lignes if ligne["regime"] == RAAP}


def _interpoler(debut: tuple[int, float], fin: tuple[int, float], annee: int) -> float:
    """Entre deux années, la croissance à taux constant."""
    (premiere, valeur), (derniere, atteinte) = debut, fin
    return valeur * (atteinte / valeur) ** ((annee - premiere) / (derniere - premiere))


def estimees() -> dict[str, dict[int, tuple[float, float]]]:
    """(prix, valeur de service) des exercices qu'aucune source ne donne."""
    inflation = charger_serie_annuelle(
        RACINE / "data/reference/macro/ipc_annuel.csv",
        colonne_valeur="variation", nom="inflation")
    plafond = charger_serie_annuelle(
        RACINE / "data/reference/macro/plafond_securite_sociale.csv",
        colonne_valeur="pass_eur", nom="plafond")

    def ramener(valeur: float, depuis: int, annee: int) -> float:
        """Une valeur de ``depuis`` aux prix d'une année antérieure."""
        for exercice in range(depuis, annee, -1):
            valeur /= 1 + inflation(exercice)
        return valeur

    classe = _classe_d_office()
    for annee in range(1969, 1972):
        classe[annee] = classe[1968] * plafond(annee) / plafond(1968)
    prix = {annee: montant / POINTS_DE_LA_CLASSE for annee, montant in classe.items()}
    service = dict(SERVICE_DU_GRAPHIQUE)
    service[2007] = service[2008] / (1 + HAUSSE_DE_2008)
    for annee in range(CREATION[RAAP], 2007):
        rendement = (RENDEMENT_RAAP_2003 if annee <= 2003 else _interpoler(
            (2003, RENDEMENT_RAAP_2003), (2007, service[2007] / prix[2007]), annee))
        service[annee] = rendement * prix[annee]
    raap = {annee: (prix[annee], service[annee]) for annee in range(CREATION[RAAP], 2010)}

    racd = {}
    (_, en_2014), (_, en_2017) = RELAYES[RACD][2014], PUBLIES[RACD][2017]
    for annee in (2015, 2016):
        racd[annee] = round(_interpoler((2014, en_2014), (2017, en_2017), annee), 3)
    for annee in range(CREATION[RACD], 2014):
        racd[annee] = ramener(en_2014, 2014, annee)
    racd = {annee: (valeur / RENDEMENT_RACD, valeur) for annee, valeur in racd.items()}

    racl = dict(RACL_DEDUIT)
    prix_2012, service_2012 = RACL_DEDUIT[2012]
    reperes = [(1964, ramener(service_2012, 2012, 1964) / PRIX_RACL_1964),
               (1996, RENDEMENT_RACL_1996), (2012, service_2012 / prix_2012)]
    for debut, fin in zip(reperes, reperes[1:]):
        for annee in range(debut[0], fin[0]):
            valeur = ramener(service_2012, 2012, annee)
            racl[annee] = (valeur / _interpoler(debut, fin, annee), valeur)
    for annee in range(CREATION[RACL], 1964):
        racl[annee] = (ramener(PRIX_RACL_1964, 1964, annee), ramener(service_2012, 2012, annee))
    return {RAAP: raap, RACD: racd, RACL: racl}


def series() -> dict[str, dict[str, float]]:
    """Les valeurs de chaque niveau, par clé de la table."""
    return {
        niveau: {
            f"{regime}|{annee}|{mesure}": round(valeur, 6)
            for regime, annees in table.items()
            for annee, valeurs in sorted(annees.items())
            for mesure, valeur in zip(("salaire_reference", "valeur_service"), valeurs)
        } for niveau, table in (
            ("publiees", PUBLIES), ("relayees", RELAYES), ("estimees", estimees()))
    }


def main() -> int:
    niveaux = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "guides, rapports d'activité et mémos de l'IRCEC ; décrets annuels ; "
                      "Cour des comptes, S2025-0834",
            "saisi_le": date.today().isoformat(),
            **niveaux,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : " + ", ".join(f"{len(v)} {n}" for n, v in niveaux.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
