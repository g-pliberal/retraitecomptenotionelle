#!/usr/bin/env python3
"""Le prix d'achat et la valeur de service du point de la CAFAT, la caisse des
salariés de Nouvelle-Calédonie, de 1958 à 2026.

    python scripts/fetch/cafat_points.py

Rien n'est téléchargé. Le conseil d'administration de la caisse fixe chaque année la
valeur du point et la « valeur de référence », son prix d'achat (loi du pays
n° 2001-016, Lp. 100-12 et Lp. 100-13 ; délibération n° 458 du 8 janvier 2009, articles
11, 3° et 12) : il en décide au mois de mars (chambre territoriale des comptes), et le
point vaut du 1er avril au 31 mars (fiches de la caisse). Le Journal officiel de la
Nouvelle-Calédonie ne publie pas ces décisions. Mille francs CFP font 8,38 euros.

LA VALEUR DE SERVICE, en francs CFP.

- Niveau ``haute`` : 238,26 en avril 2016, puis chaque année jusqu'à 256,09 en
  avril 2023, gelée depuis, jusqu'au 31 mars 2027 au moins : fiches des paramètres
  de la caisse, de janvier 2017 à juillet 2026. 232,88 au deuxième trimestre
  2014 : guide du CLEISS.
- Niveau ``moyenne`` : déduites. 2015, de la moyenne de l'année que donne la
  chambre territoriale des comptes, 236,02 (« CAFAT, exercices 2020 et suivants »,
  2022, annexe 7) : un quart de 232,88 et trois quarts de 237,07 ; la même règle
  rend sa moyenne de 2016, 237,96. 2008, de sa page 62 : « de 2008 à 2016, la valeur
  du point a été revalorisée de 2,5 % par an en moyenne […] pour s'établir à 237,96 » ;
  c'est une moyenne de l'année, et un taux arrondi, soit 0,4 % d'incertitude.
  2006, des 31 590 F par mois que 1 995 points rapportaient en septembre (conseil
  économique et social, avis n° 09/2006, II-2, b), soit 190,02 F le point. De 1958 à
  1960 et en 1969, 0,375 salaire de référence, le SMIG horaire (délibération n° 300,
  article 8) : 48 F (arrêté n° 61/472 CG du 20 novembre 1961), puis 70 F aux prix de
  mars 1969 (arrêté n° 69-488 CG du 6 novembre 1969).
- Niveau ``estimee`` : entre deux valeurs connues depuis 2006, la même hausse chaque
  année. Avant, les prix de la métropole, faute de ceux du territoire : la valeur de
  1985 est celle de 2006 qu'ils ramènent ; plus tôt, ce qu'elle gagne sur eux se répartit
  également. En 1985, 2 394 points par an remplacent le minimum de 10 à 14 années de
  salariat, 6 000 F par mois aux prix de mars 1969 (délibérations n° 270 du 3 décembre
  1970 et n° 111 du 24 juillet 1985) : le point retrouvé est à 2 % près.

LE PRIX D'ACHAT, au taux de cotisation de 14 % que le modèle projette sur toute la
carrière. « Toute augmentation du taux de la cotisation engendre une augmentation
proportionnelle de la valeur de référence » (Lp. 100-12) : à un autre taux, le prix
change d'autant, et les points non.

- Niveau ``haute`` : 2 280,42 en 2015, 2 845,44 en 2026 (annexe 7 de la chambre,
  puis fiches des paramètres).
- Niveau ``estimee`` : la valeur de service divisée par le rendement de l'année. 2001,
  2007 et 2008 : 12,45 %, 10,98 % et 10,35 %, celui-ci prévu (conseil économique et
  social, avis n° 12/2008, page 4), au taux de 13 % en vigueur de janvier 1999 à mars
  2009 (délibérations n° 264/CP du 17 mars 1998, article 40 nouveau, et n° 458, article
  30, qui passe à 14 % le 1er avril 2009), donc à 13/14 au taux de 14 %. De 1961
  à 1974 : 4 % de cotisation, un point par salaire de référence, servi 0,375 salaire
  de référence (délibération n° 300 du 17 juin 1961, articles 3 et 8), soit 1,5 % du
  salaire par année ; prolongé jusqu'en 1958. De 1975 à 1985, le salaire de référence suit
  les prix et le point le SMIG (délibération n° 107 du 21 juin 1974) : la ligne droite
  jusqu'au rendement de 2001. La hausse du SMIG le permet : selon qu'elle vient avant ou
  après 1974, le rendement de 1985 va de 10,71 à 12,02 %, et celui de 2001 est de 11,56 %.
  De 1985 à 2000, celui de 2001 ; de 2002 à 2006 et de 2009 à 2014, la ligne droite.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.donnees.chargement import charger_serie_annuelle  # noqa: E402

REGIME = "cafat_nouvelle_caledonie"
SORTIE = Path("data/brut/cafat_points.json")
FRANC_CFP = 0.00838

#: La naissance du régime dans le modèle, et l'année où sa caisse se met à fixer le point.
CREATION, REFORME = 1958, 1985
#: Le taux de cotisation du modèle, et celui des rendements d'avant avril 2009.
TAUX, TAUX_D_AVANT_2009 = 0.14, 0.13

#: La valeur du point au 1er avril, en francs CFP.
SERVICE_PUBLIE = {
    2014: 232.88,
    2016: 238.26, 2017: 239.62, 2018: 242.62, 2019: 244.46, 2020: 244.46, 2021: 245.44,
    2022: 247.43, 2023: 256.09, 2024: 256.09, 2025: 256.09, 2026: 256.09,
}
#: La moyenne de 2015 et de 2016 à l'annexe 7 de la chambre.
MOYENNES = {2015: 236.02, 2016: 237.96}
#: Le salaire horaire de référence, en francs CFP ; en 1969, aux prix de mars.
SALAIRE_DE_REFERENCE = {1958: 48, 1959: 48, 1960: 48, 1969: 70}
SERVICE_DEDUIT = {
    **{annee: 0.375 * salaire for annee, salaire in SALAIRE_DE_REFERENCE.items()},
    2006: round(31_590 * 12 / 1_995, 2),
    2008: round(MOYENNES[2016] / 1.025 ** 8, 2),
    2015: round((MOYENNES[2015] - SERVICE_PUBLIE[2014] / 4) * 4 / 3, 2),
}
#: La valeur de référence de l'année, en francs CFP.
ACHAT_PUBLIE = {
    2015: 2280.42, 2016: 2321.93, 2017: 2358.00, 2018: 2407.10, 2019: 2452.37, 2020: 2481.52,
    2021: 2517.31, 2022: 2564.04, 2023: 2681.57, 2024: 2709.95, 2025: 2738.93, 2026: 2845.44,
}
#: Le rendement, valeur de service sur prix d'achat, au taux de 14 %.
RENDEMENTS = {
    CREATION: 0.375 * 0.04 / TAUX,
    1974: 0.375 * 0.04 / TAUX,
    REFORME: 0.1245 * TAUX_D_AVANT_2009 / TAUX,
    2001: 0.1245 * TAUX_D_AVANT_2009 / TAUX,
    2007: 0.1098 * TAUX_D_AVANT_2009 / TAUX,
    2008: 0.1035 * TAUX_D_AVANT_2009 / TAUX,
    2015: SERVICE_DEDUIT[2015] / ACHAT_PUBLIE[2015],
}


def _entre(connues: dict[int, float], annee: int, geometrique: bool) -> float:
    """La valeur d'une année, entre les deux années connues qui l'encadrent."""
    avant = max(a for a in connues if a <= annee)
    if avant == annee:
        return connues[annee]
    apres = min(a for a in connues if a > annee)
    part = (annee - avant) / (apres - avant)
    if geometrique:
        return connues[avant] * (connues[apres] / connues[avant]) ** part
    return connues[avant] + (connues[apres] - connues[avant]) * part


def valeurs_de_service() -> dict[int, float]:
    """La valeur du point de chaque année, en francs CFP."""
    inflation = charger_serie_annuelle(
        RACINE / "data/reference/macro/ipc_annuel.csv", colonne_valeur="variation", nom="inflation")
    connues = SERVICE_PUBLIE | SERVICE_DEDUIT
    lue_en_continu = min(annee for annee in connues if annee > REFORME)
    prix = {CREATION: 1.0}
    for annee in range(CREATION + 1, lue_en_continu + 1):
        prix[annee] = prix[annee - 1] * (1 + inflation(annee))
    reelles = {annee: valeur / prix[annee] for annee, valeur in connues.items() if annee in prix}
    reelles[REFORME] = reelles[lue_en_continu]
    anciennes = {annee: _entre(reelles, annee, geometrique=True) * prix[annee] for annee in prix}
    return anciennes | {annee: _entre(connues, annee, geometrique=True)
                        for annee in range(lue_en_continu, max(connues) + 1)}


def rendement(annee: int) -> float:
    """Le rendement d'une année d'avant 2015, au taux de 14 %."""
    return _entre(RENDEMENTS, annee, geometrique=False)


def series() -> dict[str, dict[str, float]]:
    """Niveau de fiabilité -> les valeurs, en euros, par clé de la table."""
    niveaux: dict[str, dict[str, float]] = {"haute": {}, "moyenne": {}, "estimee": {}}
    for annee, valeur in valeurs_de_service().items():
        niveau = ("haute" if annee in SERVICE_PUBLIE
                  else "moyenne" if annee in SERVICE_DEDUIT else "estimee")
        niveaux[niveau][f"{REGIME}|{annee}|valeur_service"] = round(valeur * FRANC_CFP, 6)
        achat = ACHAT_PUBLIE.get(annee)
        niveaux["estimee" if achat is None else "haute"][
            f"{REGIME}|{annee}|salaire_reference"] = round(
                (valeur / rendement(annee) if achat is None else achat) * FRANC_CFP, 6)
    return {niveau: dict(sorted(valeurs.items())) for niveau, valeurs in niveaux.items()}


def main() -> int:
    niveaux = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "CAFAT, fiches des paramètres de 2017 à 2026 ; chambre territoriale des "
                      "comptes de Nouvelle-Calédonie, 2022 ; CLEISS, 2014 ; conseil économique "
                      "et social, avis n° 09/2006 et 12/2008",
            "saisi_le": date.today().isoformat(),
            **niveaux,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : " + ", ".join(
        f"{len(valeurs)} au niveau {niveau}" for niveau, valeurs in niveaux.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
