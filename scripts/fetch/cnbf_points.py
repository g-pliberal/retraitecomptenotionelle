#!/usr/bin/env python3
"""Le prix et la valeur du point de la complémentaire des avocats avant les
barèmes que lit ``cnbf_baremes.py`` : de 1979 à 2016.

    python scripts/fetch/cnbf_points.py

Rien n'est téléchargé. Le règlement du régime, annexé au décret n° 79-316, fait
de chaque cotisation des points, « en divisant le montant de la cotisation,
corrigé par référence au taux de base […], par le coût d'acquisition du point
fixé chaque année par l'assemblée générale en fonction de l'évolution des
revenus moyens de la profession » (article 9, LEGIARTI000006772058). Le Journal
officiel ne porte aucun de ces montants, et la caisse ne met en ligne ses
barèmes que depuis 2015.

LE PRIX D'ACQUISITION (``salaire_reference``).

- Niveau ``haute`` : 8,7298 € en 2015 et 8,9830 € en 2016, lus dans les barèmes
  de la caisse, dont le second est une image.
- Niveau ``moyenne`` : 8,5252 € en 2014. L'arrêté du 20 juin 2014 fait croître
  le prix d'au moins « 2,4 points » de plus que la valeur de service
  (JORFARTI000029175827, article 2) ; celle-ci étant « sans changement » en 2015,
  8,7298 / 1,024 = 8,5252, et le rendement de 2014 que donne un mémoire
  d'actuariat, 10,87 %, le vérifie (0,9265 / 8,5252). Un site tiers écrit 8,552,
  un chiffre en moins.
- Niveau ``estimee`` : 10 F en 1979, DÉDUIT des points gratuits que la création
  du régime attribue. Ils valent « 120 points par année d'ancienneté » (article
  15) et, au titre de la tranche supérieure, au plus 720, « en fonction de la
  moyenne, prise en compte à hauteur de 80 %, des revenus professionnels des
  années 1976, 1977 et 1978 plafonnés à 200 000 francs à laquelle sont appliquées
  les règles de calcul d'acquisition des points en 2ème tranche pour l'année
  1979 » (même mémoire, page 31). Le plafond vaut quatre fois la première
  tranche, comme de 2012 à 2014 et comme l'écrit le rapport du Sénat : 6 % de
  80 % de 150 000 F, soit 7 200 F pour 720 points. Et 3 % de 80 % de la première
  tranche, 50 000 F, font bien 1 200 F pour 120 points.
- Niveau ``estimee`` : de 1980 à 2013, le plafond de la sécurité sociale multiplié
  par le rapport du prix à ce plafond, interpolé à taux constant entre 1979 et
  2014 (+ 0,56 % par an). Il donne 8,3608 € en 2013 ; la première tranche, passée
  de 40 857 à 41 674 €, en donnerait 8,3581.

LA VALEUR DE SERVICE.

- Niveau ``haute`` : 0,9265 € en 2015 et 0,9311 € en 2016 (barèmes).
- Niveau ``moyenne`` : 0,9265 € en 2014, le barème de 2015 la disant inchangée.
- Niveau ``estimee`` : le prix estimé multiplié par le rendement. Celui de 2012 et
  de 2013 est publié (même mémoire, annexe 6), 11,07 % et 10,98 %. En 1978, « le
  rendement prévu est de 12,50 % » (Sénat, rapport n° 38, 25 octobre 1978, page
  13), soit 1,25 F le point ; de 1980 à 2011, il est interpolé à taux constant.

LES TRANCHES (:func:`tranches`), que la fiche du régime porte année par année :
50 000 et 200 000 F en 1979, déduits comme le prix ; 39 860 et 159 440 € en 2012
(perlib.fr, page de la CNBF) ; 40 857 et 163 428 € en 2013 (Lexbase, 9 octobre
2014) ; 41 674 et 166 696 € en 2014. Entre 1979 et 2012, la première suit le
plafond de la sécurité sociale, son rapport à ce plafond étant interpolé de même,
de 0,93 à 1,10 ; la seconde va « de un à quatre plafonds de la tranche A » (même
rapport).
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.donnees.chargement import charger_serie_annuelle  # noqa: E402

REGIME = "cnbf_complementaire"
SORTIE = Path("data/brut/cnbf_points.json")
FRANC = 6.55957

CREATION = 1979
PREMIERE_TRANCHE_DE_1979 = 50_000 / FRANC
#: Prix d'acquisition et valeur de service des barèmes de la caisse.
BAREMES = {2015: (8.7298, 0.9265), 2016: (8.9830, 0.9311)}
#: 2014, que le barème de 2015 et la règle des 2,4 points rendent.
DEDUIT_DE_2015 = {2014: (8.5252, 0.9265)}
#: 6 % de 80 % de la tranche supérieure de 1979, pour 720 points.
PRIX_DE_1979 = 0.06 * 0.8 * 3 * PREMIERE_TRANCHE_DE_1979 / 720
#: Rendement du mémoire d'actuariat, annexe 6.
RENDEMENT_DU_MEMOIRE = {2012: 0.1107, 2013: 0.1098}
#: Rapport du Sénat n° 38 (1978-1979), page 13.
RENDEMENT_PREVU = 0.125
PREMIERE_TRANCHE_PUBLIEE = {2012: 39_860, 2013: 40_857, 2014: 41_674}


def _plafond():
    return charger_serie_annuelle(
        RACINE / "data/reference/macro/plafond_securite_sociale.csv",
        colonne_valeur="pass_eur", nom="pass")


def _au_plafond(debut: int, valeur: float, fin: int, arrivee: float) -> dict[int, float]:
    """Les années de ``debut`` à ``fin`` : le plafond multiplié par un rapport que
    ses deux bouts donnent, interpolé à taux constant."""
    plafond = _plafond()
    depart = valeur / plafond(debut)
    derive = (arrivee / plafond(fin) / depart) ** (1 / (fin - debut))
    return {annee: plafond(annee) * depart * derive ** (annee - debut)
            for annee in range(debut, fin + 1)}


def tranches() -> dict[int, tuple[float, float]]:
    """La première tranche et le plafond de la cotisation, en euros, de 1979 à 2014."""
    premiere = {annee: round(valeur) for annee, valeur in _au_plafond(
        CREATION, PREMIERE_TRANCHE_DE_1979, 2012, PREMIERE_TRANCHE_PUBLIEE[2012]).items()}
    premiere[CREATION] = round(PREMIERE_TRANCHE_DE_1979, 2)
    premiere |= PREMIERE_TRANCHE_PUBLIEE
    return {annee: (valeur, round(4 * valeur, 2)) for annee, valeur in sorted(premiere.items())}


def series() -> dict[str, dict[str, float]]:
    """Niveau de fiabilité -> les valeurs, par clé de la table."""
    prix = _au_plafond(CREATION, PRIX_DE_1979, 2014, DEDUIT_DE_2015[2014][0])
    niveaux: dict[str, dict[str, float]] = {"haute": {}, "moyenne": {}, "estimee": {}}
    for niveau, lues in (("haute", BAREMES), ("moyenne", DEDUIT_DE_2015)):
        for annee, (achat, service) in lues.items():
            niveaux[niveau][f"{REGIME}|{annee}|salaire_reference"] = achat
            niveaux[niveau][f"{REGIME}|{annee}|valeur_service"] = service
    for annee in range(CREATION, 2014):
        niveaux["estimee"][f"{REGIME}|{annee}|salaire_reference"] = round(prix[annee], 4)
    derive = (RENDEMENT_DU_MEMOIRE[2012] / RENDEMENT_PREVU) ** (1 / (2012 - CREATION))
    rendements = {annee: RENDEMENT_PREVU * derive ** (annee - CREATION)
                  for annee in range(CREATION, 2012)} | RENDEMENT_DU_MEMOIRE
    for annee, rendement in rendements.items():
        niveaux["estimee"][f"{REGIME}|{annee}|valeur_service"] = round(
            prix[annee] * rendement, 4)
    return niveaux


def main() -> int:
    niveaux = series()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps({
            "source": "CNBF, barèmes de 2015 et 2016 ; règlement annexé au décret "
                      "n° 79-316 ; Sénat, rapport n° 38 de 1978 ; mémoire d'actuariat de 2017",
            "saisi_le": date.today().isoformat(),
            **niveaux,
        }, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
    )
    print(f"{SORTIE} : " + ", ".join(f"{len(v)} {n}" for n, v in niveaux.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
