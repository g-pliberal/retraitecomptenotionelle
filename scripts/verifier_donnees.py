#!/usr/bin/env python3
"""Recontrôle des données de référence contre les sources téléchargées.

    python scripts/fetch/insee_bdm.py            # dépose les sources
    python scripts/fetch/eurostat_esperance_vie.py
    python scripts/fetch/eurostat_hicp.py

    python scripts/verifier_donnees.py           # confronte, sans rien écrire
    python scripts/verifier_donnees.py --appliquer   # aligne et certifie

C'est ce script — et lui seul — qui a le droit de faire passer une valeur au
niveau ``certifiee``. Une valeur n'est certifiée que si elle a été confrontée
avec succès à un fichier source présent dans ``data/brut/``. Sans fichier
source, le contrôle est signalé comme impossible, jamais comme réussi.

Trois familles de contrôles
---------------------------

1. **Cohérence interne** — continuité des séries, absence de trous, plages
   plausibles. Ne dépend d'aucune source et ne certifie rien.

2. **Certification** — reconstruction de la série depuis le fichier source puis
   confrontation valeur par valeur. C'est le seul contrôle qui certifie.
   ``--appliquer`` aligne alors la série de référence sur la source : les
   valeurs qui divergent sont remplacées, les années absentes sont ajoutées, et
   toutes portent ensuite le niveau ``certifiee``. Les années hors de portée de
   la source ne sont pas touchées.

3. **Vraisemblance** — confrontation de l'inflation 1996-2025 à l'IPCH
   d'Eurostat. Ce contrôle ne certifie rien, et c'est délibéré : l'IPCH
   harmonisé et l'IPC national ne mesurent pas la même chose (traitement des
   remboursements de santé, pondérations, champ des ménages). L'écart atteint
   couramment 0,5 à 0,8 point (2022 : 5,2 % pour l'IPC, 5,9 % pour l'IPCH),
   sans qu'aucune des deux valeurs soit fausse. Le seuil d'alerte est donc fixé
   à 1,5 point, et aucune valeur ne passe au niveau ``certifiee`` par ce biais.

Ce qui reste hors de portée — inflation, salaires et productivité d'avant 1950,
plafond d'avant 2002, espérance de vie à 65 ans d'avant 1986, tables de
quotients, paramètres de régime — est énuméré dans docs/limites.md §1.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable
from retraite_notionnelle.donnees import tables_de_version
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data"
BRUT = DONNEES / "brut"
REFERENCE = DONNEES / "reference"

#: Les fichiers YAML du dossier des régimes qui ne sont pas des régimes (le
#: chargeur du catalogue en tient la même liste).
FICHIERS_HORS_REGIMES = ("inventaire.yaml", "pivots.yaml",
                         "classes_cotisation_epoques.yaml")


def _fiche_regime(code: str) -> dict:
    """La fiche d'un régime telle qu'elle est écrite, en quatre blocs : un
    fichier par régime."""
    from retraite_notionnelle.donnees.regimes import fiche_de_regime

    return fiche_de_regime(REFERENCE.parent, code)


def _fiches_regimes() -> list[dict]:
    """Les fiches écrites des régimes que le modèle calcule, dans l'ordre du
    catalogue (leur rang) ; les régimes qu'il ne calcule pas n'ont que leur
    ligne d'inventaire, sans ligne de liquidation."""
    from retraite_notionnelle.donnees.regimes import lire_fiche_de_regime

    fiches = [
        lire_fiche_de_regime(chemin)
        for chemin in sorted((REFERENCE / "regimes").glob("*.yaml"))
        if not chemin.name.startswith("_") and chemin.name not in FICHIERS_HORS_REGIMES
    ]
    return sorted((f for f in fiches if "liquidation" in f), key=lambda fiche: fiche["rang"])


def _lignes_de_cotisation(fiche: dict) -> list[dict]:
    """Les lignes de cotisation d'une fiche écrite, chacune avec ses années :
    ``debut``, la première, ``fin``, la dernière (``None`` si elle reste
    ouverte) — une ligne court de son ``du`` à la veille de son ``au``."""
    lignes = []
    for ligne in fiche.get("cotisation", []):
        au = ligne.get("au")
        lignes.append({**ligne, "debut": int(str(ligne["du"])[:4]),
                       "fin": None if au is None else int(str(au)[:4]) - 1})
    return lignes

#: Première année du fichier des espérances de vie : avant elle, aucune série
#: du dépôt n'en a besoin.
PREMIERE_ANNEE_ESPERANCE = 1946
#: Première année où l'OCDE publie e65. En deçà, personne ne la publie et le
#: dépôt la dérive des quotients observés.
PREMIERE_ANNEE_OCDE = 1960
#: Âge auquel la table doit au moins monter pour qu'une espérance à 65 ans
#: dérivée d'elle ait un sens. Les tables de Vallin et Meslé vont à 104 ans.
AGE_TERMINAL_MINIMAL = 100

#: Dérive cumulée au-delà de laquelle la reconstitution d'avant 1950 mérite
#: d'être reprise. Elle est fixée au double de ce que l'instrument mesure sur la
#: période certifiée : la série des coefficients s'y écarte déjà de 2,4 % de la
#: série mensuelle, et l'on ne saurait exiger d'elle mieux qu'elle ne vaut.
SEUIL_DERIVE_PRIX_ANCIENS = 0.05

#: Seuil d'alerte du contrôle de vraisemblance IPC / IPCH, en points de taux.
#: Fixé à 1,5 point : au-dessous, l'écart s'explique par la différence de
#: méthode entre indice national et indice harmonisé ; au-dessus, il y a
#: vraisemblablement une erreur de saisie.
SEUIL_VRAISEMBLANCE = 0.015

#: Année de chaînage entre l'indice des prix base 1980 (publié jusqu'en 1992)
#: et l'indice base 2015 (publié à partir de 1990). Les deux bases se
#: chevauchent sur 1990-1992 ; on bascule au plus tôt, la base récente étant
#: celle que l'INSEE tient à jour.
ANNEE_CHAINAGE_IPC = 1990

#: Trace de la dernière certification, écrite par ``--appliquer``. Le répertoire
#: data/brut/ n'étant pas versionné, c'est ce fichier qui rend la certification
#: vérifiable après coup : il dit quelle source, quel jour, combien de valeurs.
#:
#: Le jour est écrit DANS chaque fiche de série (``verifiee_le``), à chaque
#: passage du récupérateur, que les valeurs bougent ou non : une série
#: recontrôlée sans changement réécrivait une fiche identique, donc ne laissait
#: aucune trace, et le journal ne savait plus distinguer « recontrôlé hier,
#: inchangé » de « pas regardé depuis un mois ». Le champ global
#: ``dernier_passage_le`` n'est que la date du dernier ``--appliquer``, fût-il
#: partiel : c'est le maximum, et la page Données dit le minimum.
JOURNAL = DONNEES / "derive" / "certification.json"


# ---------------------------------------------------------------------------
# Lecture et écriture des CSV de référence, en préservant leur en-tête
# ---------------------------------------------------------------------------


def _table_reference(nom: str, cle: str, colonne: str) -> dict[float, float]:
    """Une table par génération ou par année, lue dans data/reference/legislation."""
    chemin = REFERENCE / "legislation" / nom
    if not chemin.exists():
        return {}
    return {
        float(ligne[cle]): float(ligne[colonne])
        for ligne in charger_csv(chemin)
    }


def charger_csv(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        return list(csv.DictReader(lignes))


def _lire(chemin: Path) -> tuple[list[str], list[str], list[dict[str, str]]]:
    """Renvoie (commentaires d'en-tête, noms de colonnes, lignes)."""
    texte = chemin.read_text(encoding="utf-8").splitlines()
    commentaires = [l for l in texte if l.lstrip().startswith("#")]
    utiles = [l for l in texte if l.strip() and not l.lstrip().startswith("#")]
    lecteur = csv.DictReader(utiles)
    return commentaires, list(lecteur.fieldnames or []), list(lecteur)


def _ecrire(chemin: Path, commentaires: list[str], champs: list[str],
            lignes: list[dict[str, str]]) -> None:
    sortie = ["\n".join(commentaires)] if commentaires else []
    tampon = []
    redacteur = csv.DictWriter(_Collecteur(tampon), fieldnames=champs, lineterminator="\n")
    redacteur.writeheader()
    redacteur.writerows(lignes)
    sortie.append("".join(tampon))
    chemin.write_text("\n".join(sortie), encoding="utf-8")


class _Collecteur:
    """Fichier minimal en mémoire, pour que csv.DictWriter écrive dans une liste."""

    def __init__(self, cible: list[str]) -> None:
        self._cible = cible

    def write(self, texte: str) -> None:
        self._cible.append(texte)


# ---------------------------------------------------------------------------
# Reconstruction des séries depuis les fichiers source
# ---------------------------------------------------------------------------


class SourceAbsente(FileNotFoundError):
    """Le fichier source nécessaire à un contrôle n'a pas été téléchargé."""


def _charge_bdm() -> dict[str, dict]:
    chemin = BRUT / "insee_bdm.json"
    if not chemin.exists():
        raise SourceAbsente(f"{chemin} absent (lancer scripts/fetch/insee_bdm.py)")
    return json.loads(chemin.read_text(encoding="utf-8"))["series"]


def _observations(nom: str) -> dict[str, float]:
    series = _charge_bdm()
    if nom not in series:
        raise SourceAbsente(
            f"série {nom!r} absente de data/brut/insee_bdm.json "
            f"(lancer scripts/fetch/insee_bdm.py --serie {nom})"
        )
    return series[nom]["observations"]


def _variations(indice: dict[str, float]) -> dict[int, float]:
    """Taux de variation annuels d'un indice de niveau."""
    annees = sorted(int(p) for p in indice)
    return {
        courante: indice[str(courante)] / indice[str(precedente)] - 1.0
        for precedente, courante in zip(annees, annees[1:])
        if courante == precedente + 1
    }


def _rapport(numerateur: str, denominateur: str) -> dict[str, float]:
    haut, bas = _observations(numerateur), _observations(denominateur)
    return {p: haut[p] / bas[p] for p in sorted(set(haut) & set(bas))}


def source_inflation() -> dict[tuple, float]:
    """Variation annuelle de l'IPC, indice base 1980 puis base 2015."""
    ancienne = _variations(_observations("ipc_base_1980"))
    recente = _variations(_observations("ipc_base_2015"))
    chainee = {a: v for a, v in ancienne.items() if a <= ANNEE_CHAINAGE_IPC}
    chainee.update({a: v for a, v in recente.items() if a > ANNEE_CHAINAGE_IPC})
    return {(str(a),): v for a, v in sorted(chainee.items())}


def source_prix_de_decembre() -> dict[tuple, float]:
    """L'indice des prix de chaque mois de décembre, base 100 en 2015."""
    return {(mois[:4],): indice for mois, indice in _observations("ipc_mensuel").items()
            if mois.endswith("-12")}


def source_salaire_moyen() -> dict[tuple, float]:
    """Variation nominale du salaire moyen par tête.

    SMPT = salaires et traitements bruts (D11) rapportés à l'emploi salarié
    intérieur en personnes physiques — la définition des comptes nationaux.
    """
    variations = _variations(_rapport("salaires_bruts", "emploi_salarie"))
    return {(str(a),): v for a, v in sorted(variations.items())}


def source_salaire_moyen_niveau() -> dict[tuple, float]:
    """Le même salaire moyen par tête, EN NIVEAU, en euros bruts annuels.

    Le rapport dont ``source_salaire_moyen`` ne garde que les variations : D11,
    en millions d'euros, sur l'emploi salarié, en milliers de personnes, d'où
    le facteur mille. C'est de lui que le modèle tire le niveau d'où il cumule
    les variations : un ancrage écrit à la main, 40 000 € en 2024, arrondissait
    ce niveau de 2,2 % (action 147, étape 16).
    """
    return {(annee,): valeur * 1000.0
            for annee, valeur in _rapport("salaires_bruts", "emploi_salarie").items()}


def source_masse_salariale() -> dict[tuple, float]:
    """Variation nominale de la masse salariale — l'assiette des cotisations.

    Salaires et traitements bruts (D11, total des branches), en euros courants,
    pris EN NIVEAU et non par tête : c'est le produit du salaire moyen par
    l'emploi salarié, et donc la grandeur dont dépend ce que la répartition
    peut servir. Le même agrégat sert de numérateur au salaire moyen par tête ;
    la différence entre les deux séries est exactement la croissance de
    l'emploi salarié.
    """
    variations = _variations(_observations("salaires_bruts"))
    return {(str(a),): v for a, v in sorted(variations.items())}


def _charge_revenu_mixte() -> dict[int, float]:
    """Revenu mixte brut des ménages, en millions d'euros courants.

    Le tableau économique d'ensemble de Melodi, filtré sur l'opération B3G du
    secteur S14 et sur le niveau. Les filtres sont RELUS dans le fichier : un
    téléchargement fait avec d'autres dimensions porterait le même nom et
    passerait sans cela pour la bonne série.
    """
    chemin = BRUT / "insee_revenu_mixte.json"
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent (lancer scripts/fetch/insee_revenu_mixte.py)"
        )
    charge = json.loads(chemin.read_text(encoding="utf-8"))
    attendus = {"STO": "B3G", "REF_SECTOR": "S14", "TRANSFORMATION": "N"}
    if charge.get("filtres") != attendus:
        raise SourceAbsente(
            f"{chemin} n'a pas été téléchargé avec les filtres attendus "
            f"{attendus} mais avec {charge.get('filtres')} "
            "(relancer scripts/fetch/insee_revenu_mixte.py)"
        )
    return {
        int(observation["dimensions"]["TIME_PERIOD"]):
            float(observation["measures"]["OBS_VALUE_NIVEAU"]["value"])
        for observation in charge["observations"]
    }


def source_assiette_salaires() -> dict[tuple, float]:
    """Salaires et traitements bruts (D11), EN NIVEAU et en millions d'euros.

    La même série que ``source_masse_salariale``, qui n'en garde que les
    variations. Le niveau est ce qu'il faut pour confronter un TAUX de
    cotisation à ce qui rentre : une variation ne dit pas sur quoi on prélève.
    """
    return {
        (str(annee), "salaires_bruts"): valeur
        for annee, valeur in sorted(
            (int(a), v) for a, v in _observations("salaires_bruts").items()
        )
    }


def source_masse_salariale_privee() -> dict[tuple, float]:
    """Assiette DÉPLAFONNÉE des cotisations du secteur privé, en millions d'euros.

    C'est l'assiette de la cotisation vieillesse déplafonnée de l'article
    L. 241-3 CSS — celle qui n'ouvre aucun droit et qui porte pourtant sur la
    TOTALITÉ de la rémunération. L'Urssaf la définit ainsi dans sa note
    méthodologique, et c'est elle qui la produit, à partir des déclarations
    sociales qu'elle recouvre.

    Ne pas la confondre avec ``salaires_bruts`` de ``assiette_activite.csv`` :
    celle-là est l'ensemble de l'économie au sens des comptes nationaux,
    fonction publique comprise, qui ne relève pas de L. 241-3. Sur 2024, 726
    milliards ici contre environ 1 050 là — l'écart n'est pas un désaccord,
    c'est un champ différent.

    Les années dont un trimestre n'est connu que par l'estimation précoce de
    l'Urssaf (T+50 jours) sont écartées de la certification : une estimation
    n'est pas une valeur du producteur au même titre qu'une autre, et le
    fichier ne doit pas mêler les deux sous la même fiabilité.
    """
    chemin = RACINE / "data" / "brut" / "urssaf_masse_salariale.json"
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent "
            f"(lancer scripts/fetch/urssaf_masse_salariale.py)"
        )
    sys.path.insert(0, str(RACINE / "scripts" / "fetch"))
    from urssaf_masse_salariale import annuel  # noqa: PLC0415

    charge = json.loads(chemin.read_text(encoding="utf-8"))
    return {
        (str(annee),): montant
        for annee, (montant, precoce) in sorted(annuel(charge["trimestres"]).items())
        if not precoce
    }


def source_assiette_revenu_mixte() -> dict[tuple, float]:
    """Revenu mixte brut des ménages (B3G du secteur S14), en millions d'euros.

    L'autre moitié de l'assiette des revenus d'activité : ce sur quoi les
    non-salariés cotisent. Mixte parce que cette grandeur rémunère
    indissociablement le travail de l'entrepreneur individuel et le capital
    qu'il engage — le compte national ne sait pas les séparer, et l'assiette
    sociale non plus.
    """
    return {
        (str(annee), "revenu_mixte"): valeur
        for annee, valeur in sorted(_charge_revenu_mixte().items())
    }


#: Les tranches d'âge retenues dans chacun des deux jeux INSEE, et rien de
#: plus : ce script écrit des tranches, il ne les interpole pas. Le MILIEU
#: qu'on prête à chacune est une décision de modèle, et il n'a donc qu'un seul
#: endroit — ``TRANCHES_SERIE`` et ``TRANCHES_CATEGORIE`` de ``carriere.py``.
TRANCHES_AGE_SERIES = ("Y_LT26", "Y26T30", "Y31T40", "Y41T50", "Y51T60", "Y_GT60")
TRANCHES_AGE_CATEGORIES = ("Y_LT30", "Y30T39", "Y40T49", "Y50T59", "Y_GE60")

#: Les quatre catégories socioprofessionnelles du jeu détaillé, sous le nom que
#: le modèle leur donne.
CATEGORIES_SALAIRE = {"3": "cadre", "4": "profession_intermediaire",
                      "5": "employe", "6": "ouvrier"}


def _charge_profil_salaire(fichier: str, attendus: dict[str, str]) -> list[dict]:
    """Observations d'un des deux jeux de profil salarial, filtres relus."""
    chemin = BRUT / fichier
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent "
            "(lancer scripts/fetch/insee_profil_salaire_age.py)"
        )
    charge = json.loads(chemin.read_text(encoding="utf-8"))
    if charge.get("filtres") != attendus:
        raise SourceAbsente(
            f"{chemin} n'a pas été téléchargé avec les filtres attendus "
            f"{attendus} mais avec {charge.get('filtres')} "
            "(relancer scripts/fetch/insee_profil_salaire_age.py)"
        )
    return charge["observations"]


def source_profil_salaire_age() -> dict[tuple, float]:
    """Salaire d'une tranche d'âge rapporté au salaire moyen de son année.

    Un RAPPORT, et non un montant : c'est la seule forme qui se transporte
    d'une année à l'autre sans convention de prix, et c'est celle dont le
    modèle a besoin, puisqu'il applique déjà la croissance du salaire moyen.

    Ce profil est AGRÉGÉ, donc impropre à décrire une carrière : il mélange
    l'effet d'âge et un effet de composition — les jeunes sont plus souvent
    dans les catégories les moins payées, si bien que son écart entre les
    bords vaut 0,46 en 2024 quand celui des ouvriers vaut 0,24. Ce qu'on lui
    demande est donc l'ÉVOLUTION de cet écart, qui est le seul endroit où
    l'effet de génération se lit : 1,19 entre 51-60 ans et 26-30 ans en 1962,
    1,47 en 2000, 1,35 en 2024.
    """
    attendus = {
        "DERA_MEASURE": "SALAIRE_NET_EQTP_MENSUEL_MOYEN_EUROS_CONSTANTS",
        "SEX": "_T", "PCS_ESE": "_T", "ACTIVITY": "_T", "QUANTILE": "_T",
        "WKTIME": "FT",
    }
    observations = _charge_profil_salaire(
        "insee_profil_salaire_age.json", attendus)
    par_annee: dict[int, dict[str, float]] = {}
    for observation in observations:
        dimensions = observation["dimensions"]
        valeur = observation["measures"].get("OBS_VALUE_NIVEAU", {}).get("value")
        if valeur is None:
            continue
        annee = int(dimensions["TIME_PERIOD"])
        par_annee.setdefault(annee, {})[dimensions["AGE"]] = float(valeur)

    valeurs: dict[tuple, float] = {}
    for annee in sorted(par_annee):
        moyenne = par_annee[annee].get("_T")
        if not moyenne:
            continue
        for tranche in TRANCHES_AGE_SERIES:
            brut = par_annee[annee].get(tranche)
            if brut is not None:
                valeurs[(str(annee), tranche)] = brut / moyenne
    return valeurs


#: Les centiles du salaire que la série longue publie, sous le nom que le dépôt
#: leur donne. Les plus anciennes années n'en portent que trois.
CENTILES_SALAIRE = {"CENTILE_10": "p10", "CENTILE_25": "p25", "CENTILE_50": "p50",
                    "CENTILE_75": "p75", "CENTILE_90": "p90", "CENTILE_95": "p95",
                    "CENTILE_99": "p99"}


def source_dispersion_salaires() -> dict[tuple, float]:
    """Les centiles du salaire du privé, rapportés au salaire moyen de l'année.

    Un RAPPORT, comme le profil par âge, et pour la même raison. Il dit ce
    qu'aucun cas type ne porte : la dispersion des salaires autour de la
    moyenne — le centile 10 à la moitié de la moyenne, le centile 99 à plus de
    trois fois et demie en 2024 —, que ``scripts/grille_large.py`` donne à la
    grille élargie. Une coupe de l'année, à temps complet : plus dispersée
    qu'un salaire de carrière, qu'une mobilité rapproche de la moyenne.
    """
    attendus = {
        "DERA_MEASURE": "SALAIRE_NET_EQTP_MENSUEL_MOYEN_EUROS_CONSTANTS",
        "SEX": "_T", "PCS_ESE": "_T", "ACTIVITY": "_T", "AGE": "_T",
        "WKTIME": "FT",
    }
    observations = _charge_profil_salaire("insee_dispersion_salaires.json", attendus)
    par_annee: dict[int, dict[str, float]] = {}
    for observation in observations:
        dimensions = observation["dimensions"]
        valeur = observation["measures"].get("OBS_VALUE_NIVEAU", {}).get("value")
        if valeur is None:
            continue
        annee = int(dimensions["TIME_PERIOD"])
        par_annee.setdefault(annee, {})[dimensions["QUANTILE"]] = float(valeur)

    valeurs: dict[tuple, float] = {}
    for annee in sorted(par_annee):
        moyenne = par_annee[annee].get("_T")
        if not moyenne:
            continue
        for code, centile in CENTILES_SALAIRE.items():
            brut = par_annee[annee].get(code)
            if brut is not None:
                valeurs[(str(annee), centile)] = brut / moyenne
    return valeurs


#: Les sexes de la série longue, sous le nom que le dépôt leur donne : celui de
#: l'EIR et des cas types.
SEXES_SALAIRE = {"F": "F", "M": "H"}


def source_dispersion_salaires_sexe() -> dict[tuple, float]:
    """Les centiles du salaire du privé de chaque sexe, et sa moyenne, rapportés
    au salaire moyen des DEUX sexes de l'année.

    Le dénominateur commun garde l'écart entre les sexes, que la série tous
    sexes efface : la grille élargie de la page Coût donnait aux hommes les
    salaires des femmes, et ses hommes touchaient le minimum contributif deux
    fois plus souvent que ceux de l'EACR (action 137). Le salaire moyen des
    femmes vaut 0,65 fois celui des hommes en 1955, 0,87 en 2024. La ligne
    ``moyenne`` d'un sexe porte sa moyenne : un centile divisé par elle se
    rapporte à la moyenne de son sexe.
    """
    attendus = {
        "DERA_MEASURE": "SALAIRE_NET_EQTP_MENSUEL_MOYEN_EUROS_CONSTANTS",
        "PCS_ESE": "_T", "ACTIVITY": "_T", "AGE": "_T", "WKTIME": "FT",
    }
    observations = _charge_profil_salaire("insee_dispersion_salaires_sexe.json", attendus)
    par_annee: dict[int, dict[tuple[str, str], float]] = {}
    for observation in observations:
        dimensions = observation["dimensions"]
        valeur = observation["measures"].get("OBS_VALUE_NIVEAU", {}).get("value")
        if valeur is None:
            continue
        annee = int(dimensions["TIME_PERIOD"])
        par_annee.setdefault(annee, {})[(dimensions["SEX"], dimensions["QUANTILE"])] = (
            float(valeur))

    points = {**CENTILES_SALAIRE, "_T": "moyenne"}
    valeurs: dict[tuple, float] = {}
    for annee in sorted(par_annee):
        moyenne = par_annee[annee].get(("_T", "_T"))
        if not moyenne:
            continue
        for code_sexe, sexe in SEXES_SALAIRE.items():
            for code, centile in points.items():
                brut = par_annee[annee].get((code_sexe, code))
                if brut is not None:
                    valeurs[(str(annee), sexe, centile)] = brut / moyenne
    return valeurs


#: Les tranches d'âge que la série longue de l'enquête Emploi croise avec le
#: sexe, sous leur code INSEE ; toutes ensemble, ``ensemble``.
TRANCHES_TEMPS_PARTIEL = {"Y15T24": "Y15T24", "Y25T49": "Y25T49", "Y_GE50": "Y_GE50",
                          "_T": "ensemble"}


def source_temps_partiel() -> dict[tuple, float]:
    """La part du temps partiel parmi les personnes en emploi, en pour cent, par
    sexe et par tranche d'âge.

    Les centiles du salaire sont en équivalent temps plein : ils disent ce que
    vaut une heure, non combien d'heures une année en compte, quand la pension
    compte le salaire de l'année. Cette part est la première pièce du volume de
    travail de la population de la page Coût (action 136, étape 6) ; la
    quotité d'un temps partiel, qu'aucun jeu de Melodi ne donne par sexe, en
    serait la seconde. Une valeur que l'INSEE dit non significative ne se
    certifie pas.
    """
    chemin = BRUT / "insee_temps_partiel.json"
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent (lancer scripts/fetch/insee_temps_partiel.py)"
        )
    charge = json.loads(chemin.read_text(encoding="utf-8"))
    attendus = {"EEC_MEASURE": "PT_WKTIME_IN_EMP_BY_SEX_AGE", "WKTIME": "PT",
                "EMPSTA": "1", "EMPFORM": "_T", "PCS": "_T", "EDUC": "_T"}
    if charge.get("filtres") != attendus:
        raise SourceAbsente(
            f"{chemin} n'a pas été téléchargé avec les filtres attendus "
            f"{attendus} mais avec {charge.get('filtres')} "
            "(relancer scripts/fetch/insee_temps_partiel.py)"
        )
    sexes = {**SEXES_SALAIRE, "_T": "ensemble"}
    valeurs: dict[tuple, float] = {}
    for observation in charge["observations"]:
        if observation.get("attributes", {}).get("OBS_STATUS") == "N":
            continue
        dimensions = observation["dimensions"]
        valeur = observation["measures"].get("OBS_VALUE_NIVEAU", {}).get("value")
        if valeur is None:
            continue
        valeurs[(dimensions["TIME_PERIOD"], sexes[dimensions["SEX"]],
                 TRANCHES_TEMPS_PARTIEL[dimensions["AGE"]])] = float(valeur)
    return dict(sorted(valeurs.items()))


#: Les tranches d'âge d'Eurostat, nommées comme celles de l'INSEE ; tous âges,
#: ``ensemble``. Celle des 25-54 ans chevauche celle des 50 ans ou plus :
#: Eurostat ne publie pas les 25-49 ans.
TRANCHES_QUOTITE = {"Y15-24": "Y15T24", "Y25-54": "Y25T54", "Y_GE50": "Y_GE50",
                    "Y_GE15": "ensemble"}

#: Les sexes d'Eurostat, sous le nom que le dépôt leur donne.
SEXES_EUROSTAT = {"F": "F", "M": "H", "T": "ensemble"}


def source_quotite_temps_partiel() -> dict[tuple, float]:
    """La quotité d'un temps partiel salarié : sa durée habituelle rapportée à
    celle d'un temps complet du même sexe et de la même tranche d'âge.

    Un RAPPORT, comme les centiles du salaire : c'est ce que la population de la
    page Coût multipliera au salaire en équivalent temps plein pour en faire
    le salaire de l'année. Une année qu'Eurostat dit peu fiable (drapeau ``u``)
    ne se certifie pas ; ses ruptures de série (``b``) et ses changements de
    définition (``d``) se gardent, et l'en-tête du fichier les dit.
    """
    chemin = BRUT / "eurostat_duree_temps_partiel.json"
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent (lancer scripts/fetch/eurostat_duree_temps_partiel.py)"
        )
    charge = json.loads(chemin.read_text(encoding="utf-8"))
    attendus = ("format=JSON&geo=FR&isco08=TOTAL&wstatus=SAL&unit=HR"
                "&worktime=PT&worktime=FT&sex=F&sex=M&sex=T"
                "&age=Y15-24&age=Y25-54&age=Y_GE50&age=Y_GE15")
    if charge.get("filtres") != attendus:
        raise SourceAbsente(
            f"{chemin} n'a pas été téléchargé avec les filtres attendus "
            f"{attendus} mais avec {charge.get('filtres')} "
            "(relancer scripts/fetch/eurostat_duree_temps_partiel.py)"
        )
    heures, drapeaux = charge["heures"], charge.get("drapeaux", {})
    valeurs: dict[tuple, float] = {}
    for cle, partiel in heures.items():
        temps, age, sexe, annee = cle.split("|")
        if temps != "PT":
            continue
        complet = heures.get(f"FT|{age}|{sexe}|{annee}")
        peu_fiable = any("u" in drapeaux.get(f"{t}|{age}|{sexe}|{annee}", "")
                         for t in ("PT", "FT"))
        if not complet or peu_fiable:
            continue
        valeurs[(annee, SEXES_EUROSTAT[sexe], TRANCHES_QUOTITE[age])] = partiel / complet
    return dict(sorted(valeurs.items()))


def source_persistance_smic() -> dict[tuple, float]:
    """Ce que deviennent, de 2008 à 2013, les salariés du privé payés au
    voisinage du Smic en 2007, en pour cent de la cohorte, par sexe ou par âge.

    Clé (origine, sexe, age, annee, etat). Le document de travail de la DG
    Trésor n° 2018/3 est le producteur : ses auteurs ont fait le calcul sur le
    panel DADS de l'Insee. Le récupérateur lit ses tableaux dans le PDF et en
    contrôle les comptes avant de rien écrire ; le PDF, que sa licence ne
    permet pas de republier, reste dans data/brut/.
    """
    charge = _lire_json("dgtresor_trajectoires_smic.json",
                        "scripts/fetch/dgtresor_trajectoires_smic.py")
    return {tuple(cle.split("|")): float(valeur)
            for cle, valeur in sorted(charge["serie"].items())}


def source_volume_travail() -> dict[tuple, float]:
    """Le volume de travail annuel moyen en équivalent temps plein, par sexe,
    âge, diplôme, catégorie, quotité et secteur : la figure 1 de la fiche
    « Revenu salarial » de l'INSEE (``Emploi, chômage, revenus du travail``,
    édition 2026), pour 2023.

    Clé (annee, caracteristique, modalite). Le classeur porte aussi le revenu
    salarial et le salaire en équivalent temps plein, dont le volume est à peu
    près le rapport : le récupérateur le vérifie, et seul le volume se certifie.
    """
    charge = _lire_json("insee_volume_travail.json", "scripts/fetch/insee_volume_travail.py")
    annee = str(charge["volume"]["annee"])
    valeurs: dict[tuple, float] = {}
    for cle, valeur in charge["volume"]["serie"].items():
        caracteristique, modalite, mesure = cle.split("|")
        if mesure == "volume_eqtp":
            valeurs[(annee, caracteristique, modalite)] = float(valeur)
    return dict(sorted(valeurs.items()))


def source_revenus_non_salaries() -> dict[tuple, float]:
    """Les revenus d'activité mensuels des non-salariés classiques en 2022 : la
    distribution des revenus positifs par sexe et par secteur, la part des
    revenus nuls ou déficitaires, l'effectif, et le revenu moyen de chaque
    sexe, revenus nuls compris ; les fiches 1.3 et 1.6 d'« Emploi et revenus
    des indépendants », édition 2025, que le récupérateur recoupe.

    Clé (annee, secteur, sexe, indicateur).
    """
    charge = _lire_json("insee_revenus_independants.json",
                        "scripts/fetch/insee_revenus_independants.py")
    annee = str(charge["revenus"]["annee"])
    return {(annee, *cle.split("|")): float(valeur)
            for cle, valeur in sorted(charge["revenus"]["serie"].items())}


def source_pensions_non_salaries() -> dict[tuple, float]:
    """La pension de droit direct tous régimes, fin 2020, des retraités
    résidant en France selon leur régime principal, et sexe par sexe :
    l'effectif, la moyenne et les quartiles ; la fiche 1.11 d'« Emploi et
    revenus des indépendants », édition 2025, sur l'EIR de la DREES.

    Clé (annee, regime_principal, sexe, indicateur).
    """
    charge = _lire_json("insee_revenus_independants.json",
                        "scripts/fetch/insee_revenus_independants.py")
    annee = str(charge["pensions"]["annee"])
    return {(annee, *cle.split("|")): float(valeur)
            for cle, valeur in sorted(charge["pensions"]["serie"].items())}


def source_heures_salariees() -> dict[tuple, float]:
    """Les heures salariées dans l'année, centile par centile, des salariés du
    privé de 24 à 62 ans et de ceux d'entre eux à bas revenu salarial : la
    figure 5 du dossier de l'INSEE et de la Dares sur les bas revenus
    salariaux (``Emploi, chômage, revenus du travail``, édition 2024), pour
    2019.

    Clé (annee, population, centile), le centile sur deux chiffres pour que le
    fichier se range dans son ordre. Le centième, non significatif, n'est pas
    publié.
    """
    charge = _lire_json("insee_volume_travail.json", "scripts/fetch/insee_volume_travail.py")
    annee = str(charge["heures"]["annee"])
    valeurs: dict[tuple, float] = {}
    for cle, valeur in charge["heures"]["serie"].items():
        population, centile = cle.split("|")
        valeurs[(annee, population, f"{int(centile):02d}")] = float(valeur)
    return dict(sorted(valeurs.items()))


def source_profil_salaire_categorie() -> dict[tuple, float]:
    """Profil d'âge INTRA-CATÉGORIE, rapporté à la moyenne de la catégorie.

    C'est le profil d'une carrière, et le seul : une personne progresse dans sa
    catégorie, elle ne traverse pas la structure d'emploi. Le jeu détaillé est
    le seul des trois à croiser l'âge et la catégorie — ni la série longue du
    privé ni celle du public ne le font, vérifié —, et il ne porte qu'une année.
    Sa forme est donc supposée stable dans le temps, ce que
    ``docs/limites.md`` dit et que rien ne démontre.
    """
    attendus = {
        "DERA_MEASURE": "SALAIRE_NET_EQTP_MENSUEL_MOYENNE",
        "SEX": "_T", "ACTIVITY": "_T", "NUMBER_EMPL": "_T", "QUANTILE": "_T",
        "WKTIME": "FT",
    }
    observations = _charge_profil_salaire(
        "insee_profil_salaire_categorie.json", attendus)
    par_categorie: dict[str, dict[str, float]] = {}
    for observation in observations:
        dimensions = observation["dimensions"]
        valeur = observation["measures"].get("OBS_VALUE_NIVEAU", {}).get("value")
        code = dimensions["PCS_ESE"]
        if valeur is None or code not in CATEGORIES_SALAIRE:
            continue
        par_categorie.setdefault(code, {})[dimensions["AGE"]] = float(valeur)

    valeurs: dict[tuple, float] = {}
    for code in sorted(par_categorie):
        moyenne = par_categorie[code].get("_T")
        if not moyenne:
            continue
        for tranche in TRANCHES_AGE_CATEGORIES:
            brut = par_categorie[code].get(tranche)
            if brut is not None:
                valeurs[(CATEGORIES_SALAIRE[code], tranche)] = brut / moyenne
    return valeurs


#: Les statuts de la fonction publique retenus, sous le nom que le modèle leur
#: donne. Les trois VERSANTS y figurent aussi — État, territoriale,
#: hospitalière —, et ce sont eux que les affiliations lisent par défaut : leur
#: profil pondère déjà les catégories par leurs effectifs réels, là où deviner
#: la catégorie de chaque affiliation serait réinventer ce que ce fichier vient
#: remplacer.
#:
#: ``PM`` est absent, et volontairement : ce n'est pas « personnels militaires »
#: mais « personnels médicaux », il n'existe que dans l'hospitalière, et il
#: vaut 6 765 € nets par mois. Les militaires ne sont dans aucun de ces jeux.
STATUTS_PUBLIC = {
    "F_A": "public_categorie_a", "F_B": "public_categorie_b",
    "F_C": "public_categorie_c", "NT": "public_non_titulaire",
}
VERSANTS_PUBLIC = {"1": "public_etat", "2": "public_territoriale",
                   "3": "public_hospitaliere"}


def source_profil_salaire_public() -> dict[tuple, float]:
    """Profil d'âge de la fonction publique, par statut et par versant.

    Le seul jeu de l'INSEE à croiser l'âge et le statut — la série longue du
    public ne le fait pas, vérifié — et il ne porte que 2023. Les pentes
    observées de moins de 30 ans à 50-59 ans sont très éloignées de celle du
    privé qu'on leur appliquait : ×1,11 pour un catégorie C et ×1,22 pour un
    catégorie B, contre ×1,30 pour un employé du privé, et ×1,56 pour un
    catégorie A contre ×1,86 pour un cadre.

    Les statuts sont lus tous versants confondus, les versants tous statuts
    confondus : le jeu croise les trois dimensions, mais une carrière n'est pas
    à la fois « catégorie B » et « territoriale » dans le modèle, dont les
    affiliations ne portent que l'une des deux.
    """
    attendus = {
        "DERA_MEASURE": "SALAIRE_NET_EQTP_MENSUEL_MOYENNE",
        "SEX": "_T", "PCS_ESE": "_T", "QUANTILE": "_T", "WKTIME": "FT",
    }
    observations = _charge_profil_salaire(
        "insee_profil_salaire_public.json", attendus)
    par_groupe: dict[str, dict[str, float]] = {}
    for observation in observations:
        dimensions = observation["dimensions"]
        valeur = observation["measures"].get("OBS_VALUE_NIVEAU", {}).get("value")
        if valeur is None:
            continue
        statut = dimensions["CIVILSERVANT_STATUS"]
        versant = dimensions["PUBLIC_LEGAL_FORM"]
        groupe = None
        if versant == "_T" and statut in STATUTS_PUBLIC:
            groupe = STATUTS_PUBLIC[statut]
        elif statut == "_T" and versant in VERSANTS_PUBLIC:
            groupe = VERSANTS_PUBLIC[versant]
        if groupe is not None:
            par_groupe.setdefault(groupe, {})[dimensions["AGE"]] = float(valeur)

    valeurs: dict[tuple, float] = {}
    for groupe in sorted(par_groupe):
        moyenne = par_groupe[groupe].get("_T")
        if not moyenne:
            continue
        for tranche in TRANCHES_AGE_CATEGORIES:
            brut = par_groupe[groupe].get(tranche)
            if brut is not None:
                valeurs[(groupe, tranche)] = brut / moyenne
    return valeurs


#: Les trois tranches d'âge que la France publie dans l'enquête européenne, et
#: les deux qui bornent une carrière. Y30-49 est là pour le contrôle, pas pour
#: la pente.
TRANCHES_SECTEUR = ("Y_LT30", "Y30-49", "Y_GE50")

#: La section qui sert de référence : l'ensemble de l'industrie, de la
#: construction et des services. C'est elle qui vaut un, et à laquelle chaque
#: secteur se rapporte.
SECTION_ENSEMBLE = "B-S"


def source_profil_salaire_secteur() -> dict[tuple, float]:
    """Salaire d'une tranche d'âge rapporté à celui du secteur, par vague.

    L'enquête européenne sur la structure des salaires est la SEULE source qui
    approche les régimes spéciaux : sa section ``D`` est le champ des industries
    électriques et gazières, sa section ``H`` celui où sont la SNCF et la RATP.
    Aucune source française ne ventile le salaire par âge pour ces populations.

    Elle est AGRÉGÉE par secteur, donc impropre à décrire une carrière : aucune
    des sources du dépôt ne croise l'âge, le secteur et la profession —
    vérifié chez Eurostat comme chez l'INSEE. Le modèle ne lui prend donc qu'un
    RAPPORT de pentes, secteur sur ensemble, et ``carriere.py`` dit ce que cela
    suppose.

    Les deux vagues sont gardées l'une et l'autre, et c'est ce qui permet de
    trier : un secteur dont le facteur bouge d'une vague à l'autre n'est que du
    bruit, et ``PROFIL_SECTEUR_PAR_AFFILIATION`` ne le nomme pas.
    """
    chemin = BRUT / "eurostat_profil_salaire_secteur.json"
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent "
            "(lancer scripts/fetch/eurostat_profil_salaire_secteur.py)"
        )
    charge = json.loads(chemin.read_text(encoding="utf-8"))
    valeurs: dict[tuple, float] = {}
    for vague, cellules in sorted(charge.get("vagues", {}).items()):
        totaux = {cle.split("|")[0]: v for cle, v in cellules.items()
                  if cle.endswith("|TOTAL")}
        for cle, brut in cellules.items():
            section, tranche = cle.split("|")
            if tranche not in TRANCHES_SECTEUR:
                continue
            moyenne = totaux.get(section)
            if moyenne:
                valeurs[(section, vague, tranche)] = brut / moyenne
    return valeurs


def source_pib_nominal() -> dict[tuple, float]:
    """Variation nominale du produit intérieur brut.

    PIB approche produit, prix courant (idbank 011779992). C'est l'assiette de
    la variante italienne de l'indexation des comptes notionnels ; le lissage
    sur cinq ans qu'elle applique est une règle du moteur, pas de la série, et
    ne figure donc pas ici.
    """
    variations = _variations(_observations("pib_nominal"))
    return {(str(a),): v for a, v in sorted(variations.items())}


def source_productivite() -> dict[tuple, float]:
    """Variation réelle de la productivité par tête.

    Valeur ajoutée en volume (prix chaînés) rapportée à l'emploi intérieur
    total en personnes physiques. Le concept est bien celui **par tête** retenu
    par le modèle, et non la productivité horaire — les deux divergent
    fortement après 1982.
    """
    variations = _variations(_rapport("valeur_ajoutee_volume", "emploi_total"))
    return {(str(a),): v for a, v in sorted(variations.items())}


#: Nombre minimal d'observations mensuelles concordantes pour retenir une année.
#:
#: Le plafond est fixé par arrêté pour l'ANNÉE CIVILE : ses douze mois sont
#: égaux par construction, et la dernière année à en avoir connu plusieurs est
#: 1961. Exiger les douze revenait donc à refuser de certifier, onze mois durant,
#: une valeur que le décret a déjà fixée — le plafond de 2026 restait `estimee`
#: alors que l'arrêté du 22 décembre 2025 le porte à 4 005 € par mois, et cette
#: fiabilité sous-évaluée se propageait à tout résultat qui touche au plafond.
#:
#: Trois suffisent donc, à trois conditions : qu'elles concordent — une année
#: dont les mois divergent est écartée plutôt que moyennée —, qu'elles ne soient
#: pas une observation isolée, et que la série couvre l'année DEPUIS JANVIER.
#: Cette dernière condition n'est pas une précaution de principe : la série
#: mensuelle de l'INSEE commence en août 2001, et retenir cette année-là sur ses
#: cinq derniers mois donnait 27 348 € contre les 27 349 € que porte le décret —
#: un euro d'arrondi, mais deux certifications qui se disputent la même ligne à
#: chaque exécution.
MOIS_MINIMAUX_PLAFOND = 3


def source_plafond() -> dict[tuple, float]:
    """Plafond annuel de la Sécurité sociale, à partir du plafond mensuel.

    Le plafond est fixé pour l'année civile : les observations d'une même année
    doivent être identiques, et une année où elles ne le sont pas est écartée
    plutôt que moyennée.
    """
    mensuel = _observations("plafond_mensuel")
    par_annee: dict[int, list[float]] = {}
    for periode, valeur in mensuel.items():
        par_annee.setdefault(int(periode[:4]), []).append(valeur)
    debuts = {int(periode[:4]): periode for periode in sorted(mensuel, reverse=True)}
    return {
        (str(annee),): round(valeurs[0] * 12)
        for annee, valeurs in sorted(par_annee.items())
        if len(valeurs) >= MOIS_MINIMAUX_PLAFOND and len(set(valeurs)) == 1
        and debuts[annee].endswith("-01")
    }


def source_pib_courant() -> dict[tuple, float]:
    """Produit intérieur brut en NIVEAU, prix courants, en millions d'euros.

    Le dépôt certifiait déjà la variation annuelle du PIB, qui suffit à
    l'indexation ; elle ne suffit pas à rapporter une dépense au PIB, ce qui
    demande le niveau. C'est la même série et le même idbank : on ne la
    récupère pas deux fois, on la lit deux fois.
    """
    niveaux = _observations("pib_nominal")
    return {(periode,): valeur for periode, valeur in sorted(niveaux.items())}


def source_dette_publique() -> dict[tuple, float]:
    """Dette des administrations publiques au sens de Maastricht, en part du PIB.

    L'INSEE publie la série en points de PIB et par trimestre ; le quatrième
    trimestre est le stock au 31 décembre rapporté au PIB des quatre derniers
    trimestres, c'est-à-dire la dette annuelle telle qu'elle est notifiée à
    la Commission européenne. Les trois autres trimestres ne sont pas lus : le
    dépôt ne connaît que des années. En FRACTION, comme comptes_retraite.csv,
    pour que les deux s'additionnent sans conversion.
    """
    observations = _observations("dette_publique")
    return {
        (periode[:4],): valeur / 100.0
        for periode, valeur in sorted(observations.items())
        if periode.endswith("-Q4")
    }


def source_courbe_taux_sans_risque() -> dict[tuple, float]:
    """Courbe zéro-coupon des souverains AAA de la zone euro, par maturité.

    Les clés portent la DATE d'observation autant que la maturité : une courbe
    est un instantané, et deux jours ne se mélangent pas. Le fichier de
    référence garde donc les courbes successives, et le modèle lit la plus
    récente.
    """
    brut = _lire_json("bce_courbe_taux.json", "scripts/fetch/bce_courbe_taux.py")
    valeurs: dict[tuple, float] = {}
    for cle, taux in brut["courbe"].items():
        _, jour, maturite = cle.split("|")
        valeurs[(jour, maturite)] = float(taux)
    return dict(sorted(valeurs.items()))


def _lire_json(nom_fichier: str, script: str) -> dict:
    chemin = BRUT / nom_fichier
    if not chemin.exists():
        raise SourceAbsente(f"{chemin} absent (lancer {script})")
    return json.loads(chemin.read_text(encoding="utf-8"))


def _serie_json(nom_fichier: str, script: str) -> dict[str, float]:
    return _lire_json(nom_fichier, script)["serie"]


#: Régimes dont la cotisation se lit ANNÉE PAR ANNÉE dans les barèmes datés
#: d'OpenFisca-France, et la série du fichier brut qui porte chacun. Les
#: salariés agricoles y portent la série du régime général, faute de mieux :
#: c'est vrai depuis 2014, où le II de l'article D. 741-35 du code rural renvoie
#: à l'article D. 242-4, et faux avant — leur employeur payait un point de moins,
#: ce que la lecture du Journal officiel a montré. Ces lignes ne servent donc
#: plus qu'aux années que cette lecture ne couvre pas, d'avant 1980. Les artisans
#: et les commerçants ont chacun leur série jusqu'à l'absorption dans le RSI, qui
#: reprend celle des artisans — identiques depuis l'alignement de 1973 —,
#: puis une cotisation déplafonnée depuis 2014.
TAUX_ANNUELS = (
    # régime, série plafonnée, série déplafonnée, première et dernière année
    ("regime_general", "serie", "serie", 1967, None),
    ("msa_salaries", "serie", "serie", 1967, None),
    ("cancava", "artisans_base_plafonnee", None, 1973, 2005),
    ("organic", "commercants_base_plafonnee", None, 1973, 2005),
    ("rsi", "artisans_base_plafonnee", "independants_base_deplafonnee", 2006, 2017),
)

#: L'année où l'artisan et le commerçant passent au régime général, en gardant
#: leur barème (``taux_plafonne_non_salarie``, ``taux_deplafonne_non_salarie``).
PREMIERE_ANNEE_NON_SALARIES_AU_REGIME_GENERAL = 2018

#: Régimes qui n'ont pas de barème propre et portent celui du régime général :
#: les cultes, dont la cotisation est celle du droit commun sur une assiette
#: forfaitaire. Ils suivent la série que le dépôt tient pour le régime
#: général — celle qu'il a certifiée depuis 1982 comprise —, et non une
#: transcription qui s'en écarterait ; la SUBSTITUTION reste une décision de
#: modélisation, d'où le niveau `haute`. La caisse de Mayotte n'en est plus
#: depuis le 4 décembre 2026 : son salarié cotise à ses taux, lus dans l'article
#: 4 du décret n° 2011-2085 depuis 2012 (`source_taux_cotisation_mayotte_salaries`)
#: et transcrits avant (`legislation/taux_cotisation_mayotte.csv`).
TAUX_ALIGNES = (
    ("cavimac", 1979),
)

#: La première année de la caisse de Saint-Pierre-et-Miquelon dans la table
#: annuelle (loi n° 87-563, en vigueur au 1er août 1987).
PREMIERE_ANNEE_SAINT_PIERRE_ET_MIQUELON = 1987


def source_taux_cotisation_annuels() -> dict[tuple, float]:
    """Les taux de cotisation vieillesse datés d'OpenFisca-France, par régime et par année.

    Les fiches de régime portaient un taux par PÉRIODE LÉGISLATIVE — une moyenne
    de dix à vingt-sept ans, écrite comme telle dans leurs notes —, quand le
    droit a changé ce taux presque chaque année : 8,5 % en 1967, 12,9 % en 1979,
    16,35 % en 1991, 17,87 % en 2024 au régime général. C'est la cotisation qui
    alimente le compte notionnel, et une moyenne de période prête à 1972 le
    taux de 1982. Cette source écrit la série annuelle que le chargeur des
    fiches applique année par année ; la fiche garde sa moyenne, qui ne sert
    plus qu'aux années que la série ne couvre pas — avant 1967 pour le régime
    général, avant 1973 pour les non-salariés.

    Quatre mesures : ``taux_plafonne`` (salarié et employeur, sous plafond),
    ``part_salariale`` (fraction du précédent supportée par le salarié),
    ``taux_deplafonne`` et ``part_salariale_deplafonnee``. Les non-salariés
    n'ont que les taux : ils paient tout, la fiche le sait.

    OpenFisca est une transcription des décrets, pas leur producteur : le
    niveau reste ``haute``, et elle ne touche pas aux lignes que la lecture du
    *Journal officiel* a certifiées — la règle du plafond ancien, où une
    transcription tierce ne peut ni certifier ni décertifier.
    """
    brut = _lire_json("openfisca_cotisations.json",
                      "scripts/fetch/openfisca_cotisations.py")
    independants = brut.get("independants", {})
    libres = _cles_non_certifiees(
        REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        ("regime", "annee", "mesure"))
    valeurs: dict[tuple, float] = {}
    for regime, plafonnee, deplafonnee, premiere, derniere in TAUX_ANNUELS:
        if plafonnee == "serie":
            for annee, composantes in sorted(brut["serie"].items()):
                if int(annee) < premiere or (derniere and int(annee) > derniere):
                    continue
                total = composantes["salarie_plafonnee"] + composantes["employeur_plafonnee"]
                valeurs[(regime, annee, "taux_plafonne")] = total
                valeurs[(regime, annee, "part_salariale")] = (
                    composantes["salarie_plafonnee"] / total
                )
                total_deplafonne = (composantes["salarie_deplafonnee"]
                                    + composantes["employeur_deplafonnee"])
                valeurs[(regime, annee, "taux_deplafonne")] = total_deplafonne
                valeurs[(regime, annee, "part_salariale_deplafonnee")] = (
                    composantes["salarie_deplafonnee"] / total_deplafonne
                    if total_deplafonne > 0 else 0.0
                )
            continue
        for annee, taux in sorted(independants.get(plafonnee, {}).items()):
            if int(annee) < premiere or (derniere and int(annee) > derniere):
                continue
            valeurs[(regime, annee, "taux_plafonne")] = taux
        if deplafonnee:
            for annee, taux in sorted(independants.get(deplafonnee, {}).items()):
                if int(annee) < premiere or (derniere and int(annee) > derniere):
                    continue
                valeurs[(regime, annee, "taux_deplafonne")] = taux
    # Le fichier n'existe pas encore au tout premier passage : rien n'y est
    # certifié, et tout est donc à écrire.
    if libres:
        valeurs = {cle: v for cle, v in valeurs.items() if cle in libres}
    return valeurs


def source_taux_cotisation_jorf() -> dict[tuple, float]:
    """Les taux de cotisation vieillesse lus dans les textes qui les fixent.

    Régime général depuis 1982 — article 2 du décret n° 81-1013 du 13 novembre
    1981, puis article D. 242-4 du code de la sécurité sociale — et salariés
    agricoles depuis 1980 — article 2 du décret n° 50-444 du 20 avril 1950, puis
    article D. 741-35 du code rural, qui renvoie au premier depuis 2014. Le taux
    retenu est celui en vigueur au 1er JANVIER, comme partout ailleurs dans le
    dépôt.

    Les quinze premières années du régime général, 1967 à 1981, ne sont pas ici,
    et c'est la base qui le dit : l'article 3 du décret n° 67-803 n'y a qu'une
    version, datée de 1967 et portant l'état de 1979. Elles restent transcrites
    d'OpenFisca, au niveau ``haute``.

    Le récupérateur refuse de rendre une série dès qu'un décret du *Journal
    officiel* annonce des taux de cotisation vieillesse de ces régimes sans que
    la chaîne des versions ou une surcharge déclarée l'explique ; la
    certification s'arrête alors avec lui.
    """
    charge = _lire_json("dila_taux_cotisation.json",
                        "scripts/fetch/dila_legi_taux_cotisation.py")
    inexpliques = charge.get("decrets_inexpliques") or []
    if inexpliques:
        raise SourceAbsente(
            f"{len(inexpliques)} décret(s) du JORF touchant ces taux ne sont "
            "expliqués ni par la chaîne des versions ni par une surcharge "
            f"déclarée — le premier est {inexpliques[0]}")
    valeurs: dict[tuple, float] = {}
    for regime, annees in sorted(charge["series"].items()):
        for annee, taux in sorted(annees.items()):
            plafonne = taux["employeur_plafonne"] + taux["salarie_plafonne"]
            deplafonne = taux["employeur_deplafonne"] + taux["salarie_deplafonne"]
            valeurs[(regime, annee, "taux_plafonne")] = plafonne
            valeurs[(regime, annee, "part_salariale")] = (
                taux["salarie_plafonne"] / plafonne if plafonne else 0.0)
            valeurs[(regime, annee, "taux_deplafonne")] = deplafonne
            valeurs[(regime, annee, "part_salariale_deplafonnee")] = (
                taux["salarie_deplafonne"] / deplafonne if deplafonne else 0.0)
    return valeurs


def source_taux_cotisation_non_salaries() -> dict[tuple, float]:
    """Le barème propre des artisans et des commerçants au régime général, lu
    dans les rédactions de l'article D. 633-3 du code de la sécurité sociale.

    Depuis 2018, l'artisan et le commerçant cotisent à la vieillesse de base du
    régime général, mais à leur barème — 17,15 % sous le plafond, 0,60 % sur la
    totalité, 0,72 % depuis 2025 —, et non à celui du salarié et de son
    employeur. Le récupérateur lit chaque rédaction dans l'index LEGI du dépôt
    et date chaque taux au 1er janvier, ou à la date d'application que la
    rédaction écrit. Les années 2014 à 2017, celles du RSI, restent à la
    transcription d'OpenFisca, que le journal compte à part.
    """
    charge = _lire_json("dila_taux_independants.json",
                        "scripts/fetch/dila_legi_taux_independants.py")
    valeurs: dict[tuple, float] = {}
    for annee, taux in sorted(charge["series"].items()):
        if int(annee) < PREMIERE_ANNEE_NON_SALARIES_AU_REGIME_GENERAL:
            continue
        valeurs[("regime_general", annee, "taux_plafonne_non_salarie")] = taux["plafonne"]
        valeurs[("regime_general", annee, "taux_deplafonne_non_salarie")] = taux["deplafonne"]
    return valeurs


def source_taux_cotisation_mayotte() -> dict[tuple, float]:
    """Le taux propre de l'indépendant de Mayotte, lu dans les rédactions de
    l'article 4-2 du décret n° 2011-2085.

    Depuis 2019, l'artisan et le commerçant de Mayotte cotisent à la vieillesse
    de base de la caisse de Mayotte à leur taux, que le I de l'article fixe
    « pour chaque année civile de 2019 à 2036 » — 5,85 % en 2019, 10,75 % en
    2026 —, « dans la limite du plafond » : rien sur la totalité. Le
    récupérateur date chaque taux au 1er janvier, ou à la date d'application
    que la rédaction écrit. De 2012 à 2018, aucun texte lu ne lui donne un taux
    propre : :func:`source_taux_cotisation_mayotte_presume` le présume.
    """
    charge = _lire_json("dila_taux_mayotte.json", "scripts/fetch/dila_legi_taux_mayotte.py")
    valeurs: dict[tuple, float] = {}
    for annee, taux in sorted(charge["series"].items()):
        valeurs[("cssm_mayotte", annee, "taux_plafonne_non_salarie")] = taux["plafonne"]
        valeurs[("cssm_mayotte", annee, "taux_deplafonne_non_salarie")] = taux["deplafonne"]
    return valeurs


def source_taux_cotisation_mayotte_presume() -> dict[tuple, float]:
    """Le taux de l'indépendant de Mayotte de 2012 à 2018, PRÉSUMÉ.

    L'article 28-2 de l'ordonnance n° 96-1122 lui fait devoir, depuis 2012, les
    cotisations du régime de base « dans la limite du plafond » ; l'article 4 du
    décret n° 2011-2085 en fixe le taux par une part salariale et une part
    patronale, sans nommer l'indépendant. La présomption la plus prudente que
    ces textes permettent : leur somme — 4,00 % + 9,90 % = 13,90 % en 2012,
    4,66 % + 9,90 % = 14,56 % en 2018 —, rien sur la totalité. Les valeurs sont
    lues dans l'index LEGI par ``scripts/fetch/dila_legi_taux_mayotte.py`` ;
    leur attribution à l'indépendant est présumée, d'où le niveau ``estimee``
    (action 177, relecture R-D).
    """
    charge = _lire_json("dila_taux_mayotte.json", "scripts/fetch/dila_legi_taux_mayotte.py")
    valeurs: dict[tuple, float] = {}
    for annee, taux in sorted(charge.get("presumees", {}).items()):
        valeurs[("cssm_mayotte", annee, "taux_plafonne_non_salarie")] = taux["plafonne"]
        valeurs[("cssm_mayotte", annee, "taux_deplafonne_non_salarie")] = taux["deplafonne"]
    return valeurs


def _taux_du_salarie_de_mayotte(annee: str, salariale: float, patronale: float,
                                valeurs: dict[tuple, float]) -> None:
    cle = ("cssm_mayotte", annee)
    valeurs[(*cle, "taux_plafonne")] = round(salariale + patronale, 6)
    valeurs[(*cle, "part_salariale")] = round(salariale / (salariale + patronale), 6)
    valeurs[(*cle, "taux_deplafonne")] = 0.0
    valeurs[(*cle, "part_salariale_deplafonnee")] = 0.0


def source_taux_cotisation_mayotte_salaries() -> dict[tuple, float]:
    """Le taux du salarié de Mayotte et de son employeur depuis 2012, lu dans
    les rédactions de l'article 4 du décret n° 2011-2085.

    Les deux premières colonnes du tableau, la vieillesse de base, salariale
    et patronale — 4,11 % et 9,90 % en 2012, 5,54 % et 9,90 % en 2026 —, dans la
    rédaction en vigueur le 1er janvier de l'année, comme partout dans la
    table ; « dans la limite du plafond » de la caisse (ordonnance
    n° 96-1122, article 28-2), rien sur la totalité. Le dépôt leur prêtait la
    série du régime général.
    """
    charge = _lire_json("dila_taux_mayotte.json", "scripts/fetch/dila_legi_taux_mayotte.py")
    if "salaries" not in charge:
        raise SourceAbsente("dila_taux_mayotte.json sans la série du salarié "
                            "(relancer scripts/fetch/dila_legi_taux_mayotte.py)")
    valeurs: dict[tuple, float] = {}
    for annee, taux in sorted(charge["salaries"].items()):
        _taux_du_salarie_de_mayotte(annee, taux["salariale"], taux["patronale"], valeurs)
    return valeurs


#: La dernière année que la transcription de Mayotte couvre : l'article 4 du
#: décret n° 2011-2085 prend la suite en 2012.
DERNIERE_ANNEE_MAYOTTE_TRANSCRITE = 2011


def _taux_mayotte_transcrits(niveau: str) -> dict[tuple, float]:
    """Les taux du salarié de Mayotte de 1987 à 2011, du niveau donné, au
    1er janvier de chaque année (`legislation/taux_cotisation_mayotte.csv`)."""
    chemin = REFERENCE / "legislation" / "taux_cotisation_mayotte.csv"
    textes = sorted(charger_csv(chemin), key=lambda ligne: ligne["du"])
    valeurs: dict[tuple, float] = {}
    for annee in range(int(textes[0]["du"][:4]), DERNIERE_ANNEE_MAYOTTE_TRANSCRITE + 1):
        en_vigueur = [ligne for ligne in textes if ligne["du"] <= f"{annee}-01-01"][-1]
        if en_vigueur["niveau"] == niveau:
            _taux_du_salarie_de_mayotte(str(annee), float(en_vigueur["salarie"]) / 100,
                                        float(en_vigueur["employeur"]) / 100, valeurs)
    return valeurs


def source_taux_cotisation_mayotte_decret_2003() -> dict[tuple, float]:
    """10 % à l'employeur, 4 % au salarié, de 2003 à 2011 (décret n° 2003-589,
    article 21)."""
    return _taux_mayotte_transcrits("certifiee")


def source_taux_cotisation_mayotte_notice() -> dict[tuple, float]:
    """Les mêmes taux en 2002, que la notice du décret n° 2003-589 dit
    inchangés par son article 21."""
    return _taux_mayotte_transcrits("moyenne")


def source_taux_cotisation_mayotte_montee() -> dict[tuple, float]:
    """De 1987 à 2001, les arrêtés préfectoraux, non lus : 14 %, le taux de
    2002, présumé, en borne haute pendant la montée en puissance jusqu'en 1991."""
    return _taux_mayotte_transcrits("estimee")


def _taux_saint_pierre_et_miquelon(niveau: str) -> dict[tuple, float]:
    """Les taux de l'archipel au 1er janvier de chaque année, du niveau donné.

    La transcription (`legislation/taux_cotisation_saint_pierre_et_miquelon.csv`)
    date chaque texte ; l'année prend celui qui est en vigueur au 1er janvier,
    comme partout ailleurs dans la table. « national » se lit dans la série
    du régime général de la table, telle que le dépôt la tient, et la table de
    l'archipel s'arrête donc là où s'arrête celle-ci : au-delà, la fiche.
    """
    chemin = REFERENCE / "legislation" / "taux_cotisation_saint_pierre_et_miquelon.csv"
    textes = sorted(charger_csv(chemin), key=lambda ligne: ligne["du"])
    general: dict[tuple[int, str], float] = {
        (int(ligne["annee"]), ligne["mesure"]): float(ligne["valeur"])
        for ligne in charger_csv(REFERENCE / "regimes" / "taux_cotisation_annuels.csv")
        if ligne["regime"] == "regime_general"
        and not ligne["mesure"].endswith("_non_salarie")
    }
    derniere = max(annee for annee, _ in general)
    valeurs: dict[tuple, float] = {}
    for annee in range(PREMIERE_ANNEE_SAINT_PIERRE_ET_MIQUELON, derniere + 1):
        jour = f"{annee}-01-01"
        en_vigueur = [ligne for ligne in textes if ligne["du"] <= jour][-1]
        if en_vigueur["niveau"] != niveau:
            continue

        def parts(employeur: str, salarie: str, taux: str, part: str) -> tuple[float, float]:
            if en_vigueur[employeur] == "national":
                total = general[(annee, taux)]
                return total - total * general[(annee, part)], total * general[(annee, part)]
            return float(en_vigueur[employeur]) / 100, float(en_vigueur[salarie]) / 100

        employeur, salarie = parts("employeur_plafonne", "salarie_plafonne",
                                   "taux_plafonne", "part_salariale")
        employeur += float(en_vigueur["majoration_employeur"]) / 100
        salarie += float(en_vigueur["majoration_salarie"]) / 100
        employeur_d, salarie_d = parts("employeur_deplafonne", "salarie_deplafonne",
                                       "taux_deplafonne", "part_salariale_deplafonnee")
        cle = ("cps_saint_pierre_et_miquelon", str(annee))
        valeurs[(*cle, "taux_plafonne")] = employeur + salarie
        valeurs[(*cle, "part_salariale")] = salarie / (employeur + salarie)
        valeurs[(*cle, "taux_deplafonne")] = employeur_d + salarie_d
        valeurs[(*cle, "part_salariale_deplafonnee")] = (
            salarie_d / (employeur_d + salarie_d) if employeur_d + salarie_d else 0.0)
    return valeurs


def source_taux_cotisation_saint_pierre_et_miquelon() -> dict[tuple, float]:
    """Les taux propres de Saint-Pierre-et-Miquelon lus dans leur texte.

    Arrêté du 29 janvier 1996, décret n° 89-110 (article 38-3), décret n°
    2017-1000 (article 6-2), loi n° 87-563 (article 4), et l'article 6 de
    l'arrêté du 12 septembre 1983 dans sa rédaction de 1984 : 9,5 % de 1987
    à 1989, 11 % en 1997, 11,5 % de 1998 à 2015, 11,86 % en 2016 montant à
    15,09 % en 2025, les taux nationaux en 2026 (correction n° 11 des JO).
    """
    return _taux_saint_pierre_et_miquelon("certifiee")


def source_taux_cotisation_saint_pierre_et_miquelon_analyse() -> dict[tuple, float]:
    """Les taux de l'archipel de 1990 à 1996, que l'index ne donne que par
    l'analyse du Journal officiel : 10,5 % de l'arrêté du 11 juillet 1989.
    Niveau ``haute`` tant que son JO, du 5 août 1989, n'est pas relu.
    """
    return _taux_saint_pierre_et_miquelon("haute")


def source_taux_cotisation_alignes() -> dict[tuple, float]:
    """Les régimes qui portent la série du régime général, faute d'en publier une.

    Les cultes n'ont pas de barème lisible :
    leurs fiches recopiaient la moyenne du régime général, et cette source leur
    donne sa série ANNÉE PAR ANNÉE, telle que le dépôt la tient — certifiée
    depuis 1982, transcrite avant. Elle la lit dans le fichier de référence
    lui-même, et non chez OpenFisca : deux copies du régime général qui
    divergeraient seraient pire qu'une approximation nommée.

    Niveau ``haute`` : la valeur est celle du régime général, mais la
    SUBSTITUTION est une décision de modélisation, comme l'UNIRS tenant lieu
    d'Arrco avant 1999.
    """
    chemin = REFERENCE / "regimes" / "taux_cotisation_annuels.csv"
    if not chemin.exists():
        return {}
    # Les taux propres des non-salariés du régime général (D. 633-3) ne sont
    # pas ceux des cultes ni de Mayotte.
    modele = {
        (ligne["annee"], ligne["mesure"]): float(ligne["valeur"])
        for ligne in charger_csv(chemin) if ligne["regime"] == "regime_general"
        and not ligne["mesure"].endswith("_non_salarie")
    }
    return {
        (regime, annee, mesure): valeur
        for regime, premiere in TAUX_ALIGNES
        for (annee, mesure), valeur in sorted(modele.items())
        if int(annee) >= premiere
    }


#: Première année où la DREES ventile le risque vieillesse-survie dans la
#: nomenclature d'organismes encore en vigueur. De 1981 à 1989 elle en publie
#: une autre — « Régime général de la Sécurité sociale », « Régimes spéciaux »,
#: « Régimes de l'État et des entreprises publiques » — dont les périmètres ne
#: se recoupent pas avec ceux de 1990 : le régime général d'alors inclut ce qui
#: est aujourd'hui réparti entre la Cnav et d'autres organismes, et les régimes
#: complémentaires ne sont pas encore distingués de l'Agirc et de l'Arrco.
#: Personne n'a publié le raccord ; ces neuf années restent donc hors de la
#: ventilation, et seul le total les couvre.
PREMIERE_ANNEE_VENTILATION = 1990

#: Regroupement des organismes des Comptes de la protection sociale en systèmes
#: de retraite lisibles. La DREES ventile par SECTEUR INSTITUTIONNEL — c'est la
#: logique de la comptabilité nationale, non celle des caisses —, si bien que
#: l'Agirc et l'Arrco y sont deux lignes jusqu'en 2017 et une seule depuis, et
#: que la CNRACL, la SNCF, la RATP et les IEG sont réunies sous « Autres régimes
#: spéciaux ». Le regroupement ci-dessous ne fait que nommer ce découpage ; il
#: n'en franchit aucune frontière, et n'invente donc aucun chiffre.
#:
#: L'ordre des entrées est celui de l'affichage : les régimes par répartition
#: d'abord, par masse décroissante, puis ce qui n'en relève pas.
REGIMES_CPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("regime_general", ("Caisse nationale d’assurance vieillesse",)),
    ("agirc_arrco", (
        "Association générale des institutions de retraite des cadres et "
        "association des régimes de retraite complémentaire des salariés",
        "Association des régimes de retraite complémentaire des salariés",
        "Association générale des institutions de retraite des cadres",
    )),
    ("fonction_publique_etat", ("Régimes pour les agents de l'Etat (y compris ex-L)",)),
    ("regimes_speciaux", ("Autres régimes spéciaux",)),
    ("exploitants_agricoles", ("Exploitants agricoles",)),
    ("professions_liberales", ("CNAVPL base complementaire",)),
    ("salaries_agricoles", ("Régime des salariés agricoles",)),
    ("ircantec", (
        "Institution de retraite complémentaire des agents non titulaires de "
        "l’État et des collectivités publiques",
    )),
    ("non_salaries_autres", ("Autres régimes non salariés",)),
    ("repartition_autres", (
        "Autres régimes complémentaires de salariés",
        "Autres fonds spéciaux",
        "Autres organismes du régime général",
        "Caisse nationale d’assurance maladie",
        "Caisse nationale des allocations familiales",
        "Caisse nationale de solidarité pour l'autonomie",
        "UNEDIC et autres régimes",
        "ODAC",
    )),
    ("solidarite_etat", (
        "Régime d'intervention sociale de l'État",
        "Régime des crédits d'impôts de l'État",
    )),
    ("aide_sociale_locale", (
        "Régime d'intervention sociale des départements",
        "Régime d'intervention sociale des régions",
    )),
    ("supplementaire", (
        "Autres regimes privés",
        "Entreprises d'assurance - contrats collectifs",
        "Institutions de prévoyance - contrats collectifs",
        "Institutions de retraite supplémentaire",
        "Mutuelles - contrats collectifs",
        "Organismes de retraite professionnelle supplémentaire - contrats collectifs",
        "Régime additionnel de la fonction publique",
    )),
)


#: Dernière année que l'INSEE tient pour OBSERVÉE dans son classeur de
#: projections : « estimations de population jusqu'en 2023 ; projections de
#: population 2026 à partir de 2024 », dit son pied de tableau. Le critère 2 du
#: manifeste — l'observé prime sur le projeté — passe exactement là.
DERNIERE_ANNEE_POPULATION_OBSERVEE = 2023


def _population() -> dict:
    return _lire_json("insee_projections_population.json",
                      "scripts/fetch/insee_projections_population.py")


def source_population_par_age() -> dict[tuple, float]:
    """Population au 1er janvier par âge, de 50 à 104 ans, 1962-2070.

    C'est la pièce qui manquait au dépôt pour passer du droit individuel au
    coût collectif : sans elle, il fallait supposer une population
    stationnaire, c'est-à-dire toutes les générations de même taille — ce que
    le baby-boom dément d'un tiers.

    Les années projetées entrent au niveau `estimee`, qui se propage jusqu'au
    résultat affiché : une projection ne se fait jamais passer pour une
    observation, fût-elle publiée par le producteur de l'observation.
    """
    return {
        tuple(cle.split("|")): effectif
        for cle, effectif in sorted(_population()["par_age"].items())
    }


def source_population_active() -> dict[tuple, float]:
    """Population des 20-64 ans, 1962-2070 — le dénominateur du PIB projeté.

    Elle ne sert à compter aucun retraité. Elle sert à projeter la richesse
    produite : la trajectoire d'emploi que porte `hypotheses_projection.yaml`
    n'entre que dans l'indexation des comptes, pas dans le PIB de la page
    Coût, qui suivrait sans cette série un emploi constant et gonflerait son
    dénominateur de 12 % en 2070.
    """
    return {
        (annee,): effectif
        for annee, effectif in sorted(_population()["actifs_20_64"].items())
    }


def source_arrivees_tardives() -> dict[tuple, float]:
    """Les arrivées après 21 ans, génération par génération (action 147,
    étape 11) : leur part à 64 ans, et ce qu'elles retirent à la pension
    d'une carrière française complète. Tirées par
    ``scripts/fetch/insee_projections_population.py`` des onglets
    ``population`` et ``deces`` du classeur que lit déjà la pyramide."""
    charge = _population()
    if "arrivees_tardives" not in charge:
        raise SourceAbsente(
            "arrivées tardives absentes du fichier brut (relancer "
            "scripts/fetch/insee_projections_population.py)")
    return {
        (generation, mesure): valeur
        for generation, mesures in sorted(charge["arrivees_tardives"].items())
        for mesure, valeur in sorted(mesures.items())
    }


#: Dernière année dont la pyramide est commune aux trois hypothèses
#: d'espérance de vie : les variantes ne s'écrivent qu'après.
DERNIERE_ANNEE_POPULATION_COMMUNE = 2025


def _population_variantes() -> dict:
    return _lire_json("insee_projections_population_variantes.json",
                      "scripts/fetch/insee_projections_population.py")


def source_population_par_age_variantes() -> dict[tuple, float]:
    """La pyramide des scénarios « espérance de vie basse » et « haute » des
    projections de population 2026 (action 138, étape 7), à partir de 2026 :
    la page Coût y compte ses retraités quand le diviseur lit la même
    hypothèse (``Parametres.hypothese_esperance_vie``) ; et celle des
    scénarios de migrations, sous ``Population(demographie=...)``. Ceux de
    la fécondité n'en ont pas : leur pyramide des 48 ans et plus est celle
    du central."""
    return {
        (hypothese, *cle.split("|")): effectif
        for hypothese, lu in sorted(_population_variantes().items())
        for cle, effectif in sorted(lu.get("par_age", {}).items(),
                                    key=lambda kv: tuple(map(int, kv[0].split("|"))))
        if int(cle.split("|")[0]) > DERNIERE_ANNEE_POPULATION_COMMUNE
    }


def source_population_active_variantes() -> dict[tuple, float]:
    """Les 20-64 ans des six scénarios d'une seule composante, à partir de
    2026."""
    return {
        (hypothese, annee): effectif
        for hypothese, lu in sorted(_population_variantes().items())
        for annee, effectif in sorted(lu["actifs_20_64"].items())
        if int(annee) > DERNIERE_ANNEE_POPULATION_COMMUNE
    }


def source_arrivees_tardives_variantes() -> dict[tuple, float]:
    """Les arrivées tardives des scénarios de migrations basse et haute,
    tirées de leurs classeurs comme celles du central."""
    return {
        (hypothese, generation, mesure): valeur
        for hypothese, lu in sorted(_population_variantes().items())
        for generation, mesures in sorted(lu.get("arrivees_tardives", {}).items())
        for mesure, valeur in sorted(mesures.items())
    }


def _cps() -> dict:
    return _lire_json("drees_cps.json", "scripts/fetch/drees_cps.py")


def source_depenses_retraite() -> dict[tuple, float]:
    """Prestations du risque vieillesse-survie, tous régimes, en millions d'euros.

    C'est l'agrégat que la DREES publie sans interruption depuis 1959, et la
    seule série longue française de dépenses de retraite qui vienne de son
    producteur. Il est plus large que « les retraites » : il porte aussi le
    minimum vieillesse, les prestations de dépendance des personnes âgées et la
    retraite supplémentaire. La ventilation par régime dit de combien, et la
    page « Coût » le montre.
    """
    return {(annee,): valeur for annee, valeur in sorted(_cps()["total"].items())}



def source_prestations_non_contributives() -> dict[tuple, float]:
    """Les prestations non contributives que les comptes de la protection
    sociale isolent, poste par poste et tous régimes.

    C'EST CE QUI MANQUAIT À LA PAGE « AVANTAGES ». Le modèle mesure un avantage
    en refaisant la pension sans lui, sur treize carrières types — et cette
    grille n'est pas une population : elle n'a aucun cas type de trois enfants,
    si bien que la majoration pour enfants y valait ZÉRO quand les comptes en
    portent près de huit milliards. Là où ces postes existent, ils remplacent la
    ligne calculée au lieu de la compléter : le producteur prime sur le modèle,
    et c'est le critère 1 de `data/sources.yaml`.

    Cinq lignes de l'inventaire n'avaient AUCUN chiffre et en ont un : la
    majoration pour tierce personne, celle pour conjoint à charge, celle des
    pensions de réversion, les pensions d'orphelin et les pensions servies au
    titre de l'inaptitude ou de l'invalidité.

    LA FENÊTRE EST COURTE, et c'est la limite de cette source : la DREES ne
    publie ce grain qu'à partir de 2020, quand le total du risque remonte à
    1959. Une série de cinq ans n'est pas une histoire ; elle est un ordre de
    grandeur, et la page le dit.
    """
    prestations = _cps().get("prestations") or {}
    if not prestations:
        raise SourceAbsente(
            "data/brut/drees_cps.json ne porte pas les prestations non "
            "contributives — relancer scripts/fetch/drees_cps.py"
        )
    return {
        (annee, poste): valeur
        for poste, serie in sorted(prestations.items())
        for annee, valeur in sorted(serie.items())
    }


def source_depenses_retraite_regimes() -> dict[tuple, float]:
    """Le même risque, ventilé par système, à partir de 1990.

    Les organismes que la DREES distingue sont regroupés selon ``REGIMES_CPS``.
    Le contrôle qui compte est celui de la somme : elle doit rendre le total,
    à l'euro près, chaque année — c'est ``controle_ventilation_depenses`` qui
    l'exerce.
    """
    par_systeme: dict[tuple, float] = {}
    regimes = _cps()["regimes"]
    for code, organismes in REGIMES_CPS:
        for organisme in organismes:
            for annee, valeur in regimes.get(organisme, {}).items():
                if int(annee) < PREMIERE_ANNEE_VENTILATION:
                    continue
                cle = (annee, code)
                par_systeme[cle] = par_systeme.get(cle, 0.0) + valeur
    return dict(sorted(par_systeme.items()))


#: Postes de la structure des ressources du système de retraite, du libellé que
#: le COR leur donne au code que le dépôt leur donne. Le libellé change de
#: ponctuation d'un rapport à l'autre ; il est donc comparé sans accents, replié
#: sur ses espaces, et sur son DÉBUT — c'est ce que fait ``_code_poste``.
POSTES_RESSOURCES: tuple[tuple[str, str], ...] = (
    ("cotisations", "cotisations sociales hors contribution d'equilibre"),
    ("contribution_equilibre_etat", "contribution d'equilibre au regime de la fpe"),
    ("impots_et_taxes", "itaf et prises en charge etat"),
    ("subventions_equilibre", "subventions d'equilibre versees par l'etat"),
    ("transferts", "transferts depuis organismes exterieurs"),
    ("autres_produits", "autres produits"),
)


def _cor_comptes() -> dict:
    return _lire_json("cor_comptes_retraite.json",
                      "scripts/fetch/cor_comptes_retraite.py")


def _sans_accents(texte: str) -> str:
    plie = unicodedata.normalize("NFD", texte)
    plie = "".join(c for c in plie if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", plie).strip().lower()


def _code_poste(libelle: str) -> str | None:
    plie = _sans_accents(libelle)
    for code, attendu in POSTES_RESSOURCES:
        if plie.startswith(attendu):
            return code
    return None


def _comptes_retraite(marqueur: str) -> dict[tuple, float]:
    """Dépenses et ressources du système de retraite, en part de PIB.

    ``marqueur`` vaut ``observe`` — les rapports à la Commission des comptes de
    la Sécurité sociale, consolidés par le COR — ou ``projete``, le scénario de
    référence de son dernier rapport. Les deux ne peuvent pas porter le même
    niveau de fiabilité : c'est le critère 2 du manifeste, et la frontière est
    datée par le producteur lui-même, qui marque ses colonnes.
    """
    comptes = _cor_comptes()["comptes"]
    valeurs: dict[tuple, float] = {}
    for poste in ("depenses", "ressources"):
        for annee, part in comptes[poste][marqueur].items():
            valeurs[(annee, poste)] = part
    return dict(sorted(valeurs.items()))


def source_comptes_retraite() -> dict[tuple, float]:
    """Le compte observé du système de retraite, 2002 à la dernière année connue."""
    return _comptes_retraite("observe")


def source_comptes_retraite_projetes() -> dict[tuple, float]:
    """Le même compte, projeté par le COR jusqu'à son horizon."""
    return _comptes_retraite("projete")


#: Écart toléré entre la référence des figures de sensibilité et le compte
#: principal. Les deux viennent du même exercice de projection et doivent
#: coïncider ; ce qui les sépare est l'arrondi de publication du classeur, que
#: le COR écrit au millionième.
TOLERANCE_SENSIBILITE = 1e-6


def _variantes_declarees() -> dict[str, dict[str, str]]:
    """Le nom de chaque variante du dépôt, et l'étiquette du COR qui lui répond.

    DEUX DIMENSIONS, DEUX CHEMINS DE RAPPROCHEMENT, ET AUCUN ÉCRIT EN DUR ICI.
    Pour la PRODUCTIVITÉ, le COR étiquette ses lignes par l'hypothèse
    elle-même — 0,01 et 0,004 —, et le dépôt porte cette hypothèse dans chacun
    de ses scénarios : le rapprochement se fait sur le nombre, comme
    ``source_ressources_eec`` le fait déjà, et le scénario par défaut est
    exclu puisqu'il EST le compte principal. Pour le CHÔMAGE, le COR étiquette
    par un libellé que rien ne calcule — « Var C5% » —, et
    ``hypotheses_projection.yaml`` le nomme sous ``etiquette_cor``.

    Rendu : ``{nom du dépôt: {"dimension": …, "etiquette": …}}``.
    """
    import yaml

    hypotheses = yaml.safe_load(
        (REFERENCE / "macro" / "hypotheses_projection.yaml").read_text(encoding="utf-8"))
    declarees: dict[str, dict[str, str]] = {}
    defaut = hypotheses["scenario_par_defaut"]
    for nom, scenario in hypotheses["scenarios"].items():
        if nom == defaut:
            continue
        declarees[nom] = {
            "dimension": "productivite",
            "etiquette": f"{round(float(scenario['productivite_reelle']), 4):g}",
        }
    for nom, variante in (hypotheses.get("variantes_chomage") or {}).items():
        declarees[nom] = {
            "dimension": "chomage",
            "etiquette": _sans_accents(str(variante["etiquette_cor"])),
        }
    return declarees


def source_comptes_variantes() -> dict[tuple, float]:
    """Le compte du système sous chaque variante du COR, en part de PIB.

    CE QUE CETTE SÉRIE APPORTE, ET QUI MANQUAIT. ``comptes_retraite.csv`` ne
    porte que la colonne « Sc. Ref ». Le dépôt lisait donc le même compte quel
    que soit le scénario demandé, si bien que la croissance déplaçait la
    dépense de ses systèmes notionnels — qui est calculée — sans déplacer celle
    du droit en vigueur, qui est empruntée. Un rapport qui monte à juste titre,
    appliqué à un niveau gelé, comptait deux fois dans le même sens.

    LE COR PUBLIE LA RÉPONSE, SOUS LA MÊME CONVENTION ET LE MÊME CHAMP. Ses
    figures de sensibilité — 2.22 pour la productivité, 2.21 pour le chômage
    dans le rapport de juin 2026 — republient la dépense et le solde du
    système, variante par variante, avec la même note de bas de feuille que le
    compte principal : convention EPR, hors produits et charges financières,
    ensemble des régimes légalement obligatoires, FSV compris, hors RAFP.

    LA RESSOURCE EST DÉRIVÉE, ET LA DÉRIVATION EST CONTRÔLÉE AVANT D'ÊTRE
    UTILISÉE. Ces figures ne publient pas la ressource ; elle est la somme de
    la dépense et du solde. On ne le suppose pas : la ligne de RÉFÉRENCE de
    chaque figure est confrontée au compte principal, dépense contre dépense et
    somme contre ressource, et un écart au-delà de l'arrondi de publication
    arrête le script. Si la référence de la figure redonne le compte certifié,
    la même arithmétique appliquée à ses autres lignes est légitime ; si elle
    ne le redonne pas, c'est que les deux figures ne sont pas du même exercice,
    et rien ne doit être écrit.

    LES ANNÉES OBSERVÉES NE SONT PAS ÉCRITES. Une variante commence à la
    dernière année observée, qu'elle partage avec toutes les autres : ce que
    le passé a été ne dépend d'aucune hypothèse. Le fichier ne porte donc que
    des années projetées, toutes au niveau ``projetee``.
    """
    sensibilite = _cor_comptes()["sensibilite"]
    principal = _cor_comptes()["comptes"]
    projete_depenses = principal["depenses"]["projete"]
    projete_ressources = principal["ressources"]["projete"]

    for dimension, grandeurs in sorted(sensibilite.items()):
        reference_depenses = grandeurs["depenses"]["reference"]
        reference_solde = grandeurs["solde"]["reference"]
        communes = sorted(set(reference_depenses) & set(projete_depenses))
        if not communes:
            raise SourceAbsente(
                f"la figure de sensibilité « {dimension} » ne recouvre aucune "
                f"année projetée du compte principal"
            )
        for annee in communes:
            ecart_depense = abs(reference_depenses[annee] - projete_depenses[annee])
            derivee = reference_depenses[annee] + reference_solde[annee]
            ecart_ressource = abs(derivee - projete_ressources[annee])
            if max(ecart_depense, ecart_ressource) > TOLERANCE_SENSIBILITE:
                raise SourceAbsente(
                    f"la référence de la figure « {dimension} » ne redonne pas le "
                    f"compte principal en {annee} : dépense {reference_depenses[annee]:.8f} "
                    f"contre {projete_depenses[annee]:.8f}, ressource dérivée "
                    f"{derivee:.8f} contre {projete_ressources[annee]:.8f}"
                )

    valeurs: dict[tuple, float] = {}
    for nom, declaree in sorted(_variantes_declarees().items()):
        grandeurs = sensibilite.get(declaree["dimension"])
        if grandeurs is None:
            raise SourceAbsente(
                f"aucune figure de sensibilité « {declaree['dimension']} » dans le "
                f"rapport du COR ; publiées : {sorted(sensibilite)}"
            )
        etiquette = declaree["etiquette"]
        if etiquette not in grandeurs["depenses"]:
            raise SourceAbsente(
                f"aucune variante « {etiquette} » dans la figure "
                f"« {declaree['dimension']} » du COR ; publiées : "
                f"{sorted(grandeurs['depenses'])}"
            )
        depenses = grandeurs["depenses"][etiquette]
        solde = grandeurs["solde"][etiquette]
        for annee in sorted(set(depenses) & set(solde)):
            if annee not in projete_depenses:
                continue
            valeurs[(annee, "depenses", nom)] = depenses[annee]
            valeurs[(annee, "ressources", nom)] = depenses[annee] + solde[annee]
    if not valeurs:
        raise SourceAbsente("aucune variante lisible dans les figures du COR")
    return dict(sorted(valeurs.items()))


def _taux_prelevement(marqueur: str) -> dict[tuple, float]:
    """Le taux de prélèvement du système, en part des revenus d'activité.

    C'est la série que le dépôt DÉDUISAIT jusqu'au 20 septembre 2026, et mal :
    il reconduisait au-delà de la dernière année d'assiette le taux de cette
    année-là, en tenant pour acquis que les ressources du COR reculent en part
    de PIB parce que l'assiette y progresse moins vite que le PIB. Le COR
    publie la réponse dans la figure des déterminants de ses ressources, et
    elle est l'inverse : le taux passe de 32,14 % en 2025 à 30,05 % en 2070,
    l'assiette restant à peu près stable en part de PIB. Une déduction n'est
    pas une lecture.
    """
    taux = _cor_comptes()["taux_prelevement"]
    return {(annee,): part for annee, part in sorted(taux[marqueur].items())}


#: Ce que la décomposition de la dépense nomme, du libellé du COR au code du
#: dépôt, comparé sans accents ni casse sur le DÉBUT du libellé. Les blocs de la
#: figure par régime, puis ses régimes ; les groupes de la figure de la dépense
#: par groupe ; les grandeurs du tableau des croissances.
BLOCS_REGIMES_DECOMPOSITION: tuple[tuple[str, str], ...] = (
    ("cotisants_par_retraite", "ratio cotisant"),
    ("pension_relative", "pension moyenne relative"),
)
REGIMES_DECOMPOSITION: tuple[tuple[str, str], ...] = (
    ("cnav", "cnav"),
    ("fpe", "fpe"),
    ("cnracl", "cnracl"),
    ("agirc_arrco", "agirc-arrco"),
)
#: Le bloc de la dépense par groupe que le dépôt retient : HORS transferts
#: internes, dont la somme est la dépense du compte consolidé — l'autre bloc
#: compte deux fois ce qu'un régime verse à un autre.
BLOC_GROUPES_DECOMPOSITION = "hors transferts internes"
GROUPES_DECOMPOSITION: tuple[tuple[str, str], ...] = (
    ("lura", "lura"),
    ("fpe", "fpe"),
    ("cnracl", "cnracl"),
    ("non_salaries_base", "non-salaries base"),
    ("regimes_speciaux", "regimes speciaux"),
    ("complementaires", "regimes complementaires"),
)
GRANDEURS_CROISSANCE: tuple[tuple[str, str], ...] = (
    ("depenses", "depenses"),
    ("retraites", "nombre de retraites"),
    ("pension_moyenne", "pension moyenne"),
    ("pib_volume", "pib en volume"),
)


def _decomposition_brute() -> dict:
    decomposition = _cor_comptes().get("decomposition")
    if decomposition is None:
        raise SourceAbsente(
            "data/brut/cor_comptes_retraite.json sans décomposition (relancer "
            "scripts/fetch/cor_comptes_retraite.py)")
    return decomposition


def _code(libelle: str, codes: tuple[tuple[str, str], ...]) -> str:
    plie = _sans_accents(libelle)
    for code, attendu in codes:
        if plie.startswith(attendu):
            return code
    raise ValueError(f"libellé du COR inconnu : {libelle!r}")


def _decomposition(marqueur: str) -> dict[tuple, float]:
    """Ce qui fait la dépense du système de retraite, chez le COR.

    Trois grandeurs : la pension moyenne de l'ensemble des retraités rapportée
    au revenu d'activité moyen (``pension_relative``), le nombre de cotisants
    par retraité de droit direct (``cotisants_par_retraite``) — ensemble, puis
    pour la Cnav, la FPE, la CNRACL et l'Agirc-Arrco —, et la dépense de chaque
    groupe de régimes en part de PIB (``depense_part_pib``). Les figures par
    régime et par groupe ne marquent aucune année « Obs » : elles commencent à
    la première année projetée et sont tout entières ``projetee``.
    """
    brute = _decomposition_brute()
    valeurs: dict[tuple, float] = {}
    for grandeur, rangee in brute["ensemble"].items():
        for annee, valeur in rangee[marqueur].items():
            valeurs[(annee, grandeur, "ensemble")] = valeur
    if marqueur == "projete":
        for titre, lignes in brute["regimes"].items():
            grandeur = _code(titre, BLOCS_REGIMES_DECOMPOSITION)
            for libelle, serie in lignes.items():
                regime = _code(libelle, REGIMES_DECOMPOSITION)
                for annee, valeur in serie.items():
                    valeurs[(annee, grandeur, regime)] = valeur
        for titre, lignes in brute["groupes"].items():
            if not _sans_accents(titre).startswith(BLOC_GROUPES_DECOMPOSITION):
                continue
            for libelle, serie in lignes.items():
                groupe = _code(libelle, GROUPES_DECOMPOSITION)
                for annee, valeur in serie.items():
                    valeurs[(annee, "depense_part_pib", groupe)] = valeur
    return dict(sorted(valeurs.items()))


#: La dernière génération que l'EIR de 2020 observe dans la figure des durées
#: d'assurance : celle qui avait 67 ans en 2020, l'âge où tous ont liquidé. Le
#: COR y écrit des trimestres entiers ; au-delà, des évolutions de TRAJECTOiRE.
DERNIERE_GENERATION_EIR_DUREES = 1953


def _durees_assurance(observees: bool) -> dict[tuple, float]:
    """La durée d'assurance moyenne des retraités de droit direct résidant en
    France, par génération et par sexe, en trimestres : observée par l'EIR de
    2020, puis projetée."""
    durees = _cor_comptes().get("durees_assurance")
    if durees is None:
        raise SourceAbsente(
            "data/brut/cor_comptes_retraite.json sans durées d'assurance (relancer "
            "scripts/fetch/cor_comptes_retraite.py)")
    valeurs: dict[tuple, float] = {}
    for sexe, serie in durees.items():
        for generation, trimestres in serie.items():
            if (int(generation) <= DERNIERE_GENERATION_EIR_DUREES) == observees:
                valeurs[(str(int(generation)), sexe)] = trimestres
    return dict(sorted(valeurs.items()))


def source_durees_assurance() -> dict[tuple, float]:
    """Les durées d'assurance des générations que l'EIR de 2020 observe."""
    return _durees_assurance(True)


def source_durees_assurance_projetees() -> dict[tuple, float]:
    """Les mêmes, des générations que le COR projette."""
    return _durees_assurance(False)


def source_decomposition() -> dict[tuple, float]:
    """La décomposition observée : l'ensemble des régimes, jusqu'à l'« Obs »."""
    return _decomposition("observe")


def source_decomposition_projetee() -> dict[tuple, float]:
    """La même, projetée, et les figures par régime et par groupe."""
    return _decomposition("projete")


def _croissances(observees: bool) -> dict[tuple, float]:
    """Les taux de croissance annuels moyens, sous-période par sous-période.

    Une sous-période est observée si elle s'achève au plus tard à la dernière
    année du compte que le COR marque « Obs » : 2002-2025 dans le rapport de
    juin 2026, les trois autres étant projetées.
    """
    derniere = max(int(a) for a in _cor_comptes()["comptes"]["depenses"]["observe"])
    valeurs: dict[tuple, float] = {}
    for libelle, taux in _decomposition_brute()["croissances"].items():
        grandeur = _code(libelle, GRANDEURS_CROISSANCE)
        for periode, valeur in taux.items():
            if (int(periode.split("-")[1]) <= derniere) == observees:
                valeurs[(periode, grandeur)] = valeur
    return dict(sorted(valeurs.items()))


def source_croissances() -> dict[tuple, float]:
    return _croissances(True)


def source_croissances_projetees() -> dict[tuple, float]:
    return _croissances(False)


def source_taux_prelevement() -> dict[tuple, float]:
    """Le taux observé, 2002 à la dernière année que le COR marque « Obs »."""
    return _taux_prelevement("observe")


def source_taux_prelevement_projete() -> dict[tuple, float]:
    """Le même taux, projeté par le COR dans son scénario de référence."""
    return _taux_prelevement("projete")


def _engagements_retraite() -> dict:
    return _lire_json("eurostat_engagements_retraite.json",
                      "scripts/fetch/eurostat_engagements_retraite.py")


def source_engagements_retraite() -> dict[tuple, float]:
    """Droits à pension acquis à date, en part de PIB, France.

    LE STOCK, LÀ OÙ TOUT LE RESTE EST UN FLUX. Le dépôt ne montre du système que
    ce qui rentre et ce qui sort dans l'année. L'autre moitié d'un compte est ce
    que le système DOIT DÉJÀ, au titre des droits que les vivants ont acquis, et
    le règlement (UE) n° 549/2013 la fait publier : le tableau supplémentaire
    sur les retraites, transmis tous les trois ans, poste ``F63_LE``.

    TROIS VALEURS, ET LEUR ÉCART EST L'INFORMATION. 368 % du PIB en 2015, 431 %
    en 2018, 397 % en 2021. Un droit acquis à date est une somme ACTUALISÉE :
    son niveau dépend d'un taux et d'hypothèses de revalorisation qui bougent
    d'une transmission à l'autre bien plus que les droits eux-mêmes. Soixante-
    trois points de PIB en trois ans, puis trente-quatre dans l'autre sens, ne
    sont pas des droits qui apparaissent et disparaissent. C'est pourquoi ce
    tableau est publié à part des comptes principaux, et pourquoi le dépôt le
    porte comme un ordre de grandeur et jamais comme une dette.
    """
    serie = _engagements_retraite()["serie"]
    valeurs: dict[tuple, float] = {}
    for cle, part in serie.items():
        annee, regime = cle.split("|")
        valeurs[(annee, regime)] = part
    return dict(sorted(valeurs.items()))


def source_ressources_eec() -> dict[tuple, float]:
    """Les ressources du système sous la convention EEC, scénario de référence.

    LA CONVENTION EST UNE HYPOTHÈSE, ET ELLE VAUT UN DEMI-POINT DE PIB. Sous
    **EPR**, celle de ``comptes_retraite.csv``, les contributions et
    subventions d'équilibre « évoluent de manière à équilibrer chaque année le
    solde » des régimes de fonctionnaires et des régimes spéciaux : l'État
    verse exactement ce qu'il faut, ces régimes ne montrent jamais de déficit,
    et le solde publié est celui des AUTRES régimes. Sous **EEC**, son effort
    est figé en part de PIB ; les besoins de ces régimes reculant en
    projection, l'État y verse plus que nécessaire et les ressources du système
    sont plus hautes. Le COR publie les deux, la seconde en données
    complémentaires de la figure des ressources, et personne d'autre ne le
    fait.

    QUELLE VARIANTE. Le bloc porte quatre lignes, étiquetées par leur
    hypothèse de productivité et non par un nom. On prend celle du scénario de
    référence du dépôt, lue dans ``hypotheses_projection.yaml`` — 0,7 % — de
    sorte qu'un changement de scénario de référence déplace cette série avec
    le reste, au lieu de la laisser sur une valeur écrite ici en dur.

    TOUT ENTIÈRE AU NIVEAU ``projetee``, Y COMPRIS SES DEUX PREMIÈRES ANNÉES.
    Le bloc commence en 2024, deux ans avant la frontière du compte principal,
    et n'y écrit pas les valeurs observées : 13,54 % en 2024 quand le compte en
    observe 13,81. C'est attendu — sous EEC l'État ne verse pas ce qu'il a
    versé, mais un effort figé —, et c'est pourquoi aucune année de cette série
    n'est une observation.
    """
    import yaml

    variantes = _cor_comptes()["ressources_eec"]
    hypotheses = yaml.safe_load(
        (REFERENCE / "macro" / "hypotheses_projection.yaml").read_text(encoding="utf-8"))
    reference = hypotheses["scenarios"][hypotheses["scenario_par_defaut"]]
    cherche = f"{round(float(reference['productivite_reelle']), 4):g}"
    if cherche not in variantes:
        raise SourceAbsente(
            f"aucune variante de productivité {cherche} dans le bloc EEC du COR ; "
            f"publiées : {sorted(variantes)}"
        )
    return {(annee,): part for annee, part in sorted(variantes[cherche].items())}


def source_structure_ressources() -> dict[tuple, float]:
    """Part de chaque poste dans les ressources du système de retraite.

    Elle dit ce que « ressources » contient : deux tiers de cotisations, mais
    aussi la contribution d'équilibre que l'État verse au régime de ses propres
    fonctionnaires, des impôts affectés et des transferts. Un système en comptes
    notionnels n'est pas financé par la même chose que ces quatre postes-là, et
    c'est ce qui borne la lecture du coefficient d'équilibre.
    """
    valeurs: dict[tuple, float] = {}
    for libelle, serie in _cor_comptes()["structure"].items():
        code = _code_poste(libelle)
        if code is None:
            continue
        for annee, part in serie.items():
            valeurs[(annee, code)] = part
    return dict(sorted(valeurs.items()))


#: Ce que le COR appelle chaque régime dans son classeur par régime, et le code
#: de caisse que le dépôt emploie. Le FSV n'y est pas : ce n'est pas un régime,
#: et sa feuille porte DEUX tableaux de financement dont les parts somment à 2.
#: La FPE est d'un seul tenant chez le COR, là où le dépôt sépare les civils
#: des militaires : on garde le bloc sous un code propre plutôt que de répartir
#: au jugé.
REGIMES_COR: dict[str, str] = {
    "Agirc-Arrco": "agirc_arrco",
    "BDF": "banque_de_france",
    "CANSSM": "canssm",
    "CNAV": "cnav",
    "CNAVPL_RB": "cnavpl",
    "CNAVPL_RC": "cnavpl_complementaire",
    "CNBF": "cnbf",
    "CNIEG": "cnieg",
    "CNRACL": "cnracl",
    "CPRPF": "sncf",
    "CRPCEN": "crpcen",
    "CRPNPAC": "crpnpac",
    "ENIM": "enim",
    "FPE": "fonction_publique_etat",
    "FSPOEIE": "fspoeie",
    "IRCANTEC": "ircantec",
    "MSA_NSA_RB": "msa_exploitants",
    "MSA_NSA_RCO": "msa_exploitants_complementaire",
    "MSA_SA": "msa_salaries",
    "RAFP": "erafp",
    "RATP": "ratp",
    "RCI": "rci_complementaire",
}

#: Les vingt-cinq libellés du bloc « Répartition du financement » ramenés à huit
#: postes. Les cinq premiers codes sont ceux de
#: ``structure_ressources_retraite.csv``, pour que l'agrégat et le détail par
#: régime se lisent avec le même vocabulaire ; les trois derniers n'existent
#: qu'ici, la ventilation par régime étant plus fine que celle du système.
POSTES_FINANCEMENT: dict[str, str] = {
    "Cotisations totales": "cotisations",
    "Cotisations salariés": "cotisations",
    "Cotisations patronales (DSPNR et DSF)": "cotisations",
    "Cotisations salariés et employeurs (opérateurs de l'État)": "cotisations",
    "Contribution d'équilibre de l'État": "contribution_equilibre_etat",
    "Contribution d'équilibre": "contribution_equilibre_etat",
    "Subvention d'équilibre": "subventions_equilibre",
    "ITAF et prises en charge État": "impots_et_taxes",
    "ITAF": "impots_et_taxes",
    "CTA (Itaf et prise en charge État)": "impots_et_taxes",
    "CSG": "impots_et_taxes",
    "Compensation démographique": "compensation_demographique",
    "Prises en charge FSV": "transferts",
    "Transferts entre organismes (externes)": "transferts",
    "Transferts entre organismes (internes)": "transferts",
    "Transferts externes (Cnaf)": "transferts",
    "Pec Aspa": "transferts",
    "Pec majo de pensions": "transferts",
    "Pec Mico": "transferts",
    "Pec cot chômage RB": "transferts",
    "Pec cot chômage RC": "transferts",
    "Autres pec cot": "transferts",
    "Produits de gestion, financiers": "autres_produits",
    "Produits de gestion, etc.": "autres_produits",
    "Besoin de financement": "besoin_de_financement",
}


def _cor_regimes() -> dict:
    return _lire_json("cor_regimes.json", "scripts/fetch/cor_regimes.py")


def source_structure_financement_regimes() -> dict[tuple, float]:
    """Qui finance chaque régime, poste par poste, de 2010 à 2070.

    C'est le détail de ce que ``structure_ressources_retraite.csv`` ne dit que
    pour le système entier. La question à laquelle il répond est celle que la
    page « Coût » ne sait pas poser : un scénario qui remplace tous les taux
    par 18 % déplace-t-il une charge vers l'État ou vers les caisses ? La
    réponse n'est pas la même selon le régime — les employeurs de l'État
    financent 86 % de sa fonction publique par leur contribution, dont 74
    points pour l'État lui-même (jaune pensions annexé au PLF 2027, tableau
    D-3), et l'État 61 % de la SNCF par une subvention, quand la CNRACL ne
    reçoit rien de lui et porte un besoin de financement que personne ne
    couvre.

    LES PARTS NE SOMMENT PAS TOUJOURS À UN, et on ne les normalise pas. Sur les
    134 couples (régime, année), 100 somment à un à un millième près ; les
    autres s'en écartent jusqu'à onze pour cent — l'Ircantec de 2010, dont les
    produits financiers pèsent 17,7 %, et la CNRACL de 2010 et 2023. C'est ce
    que le classeur publie ; corriger en silence reviendrait à inventer.
    """
    valeurs: dict[tuple, float] = {}
    for ligne in _cor_regimes()["valeurs"]:
        if "Répartition du financement" not in ligne["bloc"]:
            continue
        regime = REGIMES_COR.get(ligne["regime"])
        poste = POSTES_FINANCEMENT.get(ligne["serie"])
        if regime is None or poste is None:
            continue
        cle = (str(ligne["annee"]), regime, poste)
        valeurs[cle] = valeurs.get(cle, 0.0) + ligne["valeur"]
    return dict(sorted(valeurs.items()))


#: Les caisses complémentaires du classeur par régime, sous les codes de
#: ``REGIMES_COR`` : celles que les décisions 36 à 48 du programme laissent
#: vivre de leurs réserves jusqu'à leur intégration (action 186, chantier 6).
#: La CNBF y est d'un seul tenant, base et complémentaire, comme chez le COR ;
#: le RAFP, provisionné, n'en est pas.
COMPLEMENTAIRES_COR: tuple[str, ...] = (
    "agirc_arrco", "ircantec", "msa_exploitants_complementaire",
    "cnavpl_complementaire", "rci_complementaire", "cnbf", "crpnpac",
)

#: Les quatre blocs du compte d'une caisse que la projection lit, en part de
#: PIB, et leur poste. La série est celle du scénario de référence, que le
#: classeur nomme de trois façons.
POSTES_COMPTES: dict[str, str] = {
    "Dépenses totales en % du PIB": "depenses",
    "Ressources totales en % du PIB": "ressources",
    "Solde élargi en % du PIB": "solde_elargi",
    "Réserves en % du PIB": "reserves",
}
SERIES_DE_REFERENCE = frozenset({"Scénario de référence", "Sc réf", "Sc. Réf"})


def source_comptes_complementaires() -> dict[tuple, float]:
    """Le compte de chaque complémentaire, de 2010 à 2070, en part de PIB.

    Ce que ``structure_financement.csv`` ne porte qu'en parts, et à six dates :
    les dépenses, les ressources, le solde élargi et les réserves, chaque
    année, au scénario de référence du COR de juin 2024, à législation
    inchangée — CEG comprise pour l'Agirc-Arrco, impôts compris pour la
    complémentaire agricole. C'est la base de la projection que les décisions
    36 à 48 du programme déforment (``integration_complementaires.py``). Les
    ressources comprennent les produits financiers : leur différence aux
    dépenses est le solde élargi, au milliardième près.
    """
    valeurs: dict[tuple, float] = {}
    for ligne in _cor_regimes()["valeurs"]:
        regime = REGIMES_COR.get(ligne["regime"])
        poste = POSTES_COMPTES.get(ligne["bloc"])
        if (regime not in COMPLEMENTAIRES_COR or poste is None
                or ligne["serie"] not in SERIES_DE_REFERENCE):
            continue
        valeurs[(str(ligne["annee"]), regime, poste)] = ligne["valeur"]
    return dict(sorted(valeurs.items()))


#: Les deux blocs du compte d'une caisse en milliards d'euros de 2023, et leur
#: poste : ce que la page « Les régimes de retraite » trace d'année en année (action 193).
POSTES_COMPTES_EUROS: dict[str, str] = {
    "Dépenses totales en milliards d'euros 2023": "depenses",
    "Ressources totales en milliards d'euros 2023": "ressources",
}


def source_comptes_regimes() -> dict[tuple, float]:
    """Les dépenses et les ressources de chaque régime, 2010-2070, en
    milliards d'euros de 2023, au scénario de référence du COR de juin 2024.

    Le pendant en euros de ``comptes_complementaires.csv``, pour toutes les
    caisses du classeur, le régime général et la fonction publique d'État
    compris. Les ressources comprennent les produits financiers et ce que
    l'État verse à l'équilibre. L'année 2023 se recoupe aux comptes clos de la
    Commission des comptes de la Sécurité sociale à moins d'un millième près
    (``tests/test_page_caisses.py``).
    """
    valeurs: dict[tuple, float] = {}
    for ligne in _cor_regimes()["valeurs"]:
        regime = REGIMES_COR.get(ligne["regime"])
        poste = POSTES_COMPTES_EUROS.get(ligne["bloc"])
        if regime is None or poste is None or ligne["serie"] not in SERIES_DE_REFERENCE:
            continue
        valeurs[(str(ligne["annee"]), regime, poste)] = ligne["valeur"]
    return dict(sorted(valeurs.items()))


#: Les deux blocs du classeur du COR qui portent les effectifs de cotisants, et
#: l'unité que chacun annonce. Le classeur écrit « en millions » sur dix-sept
#: feuilles et « en milliers » sur trois — CRPCEN, CRPNPAC, FSPOEIE —, et la
#: série est rendue en PERSONNES, pour qu'un lecteur n'ait pas à savoir cela.
BLOCS_COTISANTS_COR: dict[str, float] = {
    "Effectifs de cotisants en millions": 1e6,
    "Effectifs de cotisants en milliers": 1e3,
}
#: La feuille dont l'en-tête ment sur l'unité de ses cotisants. Celle du
#: FSPOEIE écrit « en milliers » au-dessus de 0,0173 pour 2024 : des MILLIONS,
#: 17 349 cotisants, que le jaune pensions annexé au PLF 2027 recoupe — 17 144
#: au 31 décembre 2023, 16 079 un an plus tard (tableau D-5 bis) —, quand ses
#: retraités, annoncés en milliers eux aussi, le sont bien. Lue sur son
#: en-tête, la série comptait dix-sept cotisants (action 159, étape 6).
UNITE_COTISANTS_CORRIGEE: dict[str, float] = {"fspoeie": 1e6}


def source_cotisants_regimes() -> dict[tuple, float]:
    """Les cotisants de chaque régime, observés puis projetés, 2010-2070.

    C'est la série que la page « Coût » n'avait pas : le poids d'un cas type
    parmi les COTISANTS y était celui qu'il a parmi les RETRAITÉS de sa caisse,
    faute de mieux, et ``limites.md`` disait que cette approximation
    surreprésente les régimes qui s'éteignent. Le classeur du COR est la seule
    source publique qui donne les cotisants des treize caisses des cas types à
    la même maille, l'Ircantec et le RCI compris, et qui les PROJETTE : la
    CNIEG y tombe de 136 287 cotisants en 2023 à 51 en 2070, la SNCF à zéro,
    ce qu'aucune reconduction d'effectifs de retraités ne saurait imiter.

    Seule la ligne « Ensemble » est retenue ; le classeur ventile aussi par
    sexe, et la pondération n'en a pas l'usage. Le régime, le bloc et la
    série sont ceux du fichier brut ; rien n'est complété : l'année de départ
    varie d'une feuille à l'autre — 2010 le plus souvent, 2015 pour la FPE,
    2019 pour le RCI, 2023 pour la CNRACL et la CNBF — et une absence reste
    une absence. La fonction publique d'État est d'un seul tenant, civils et
    militaires confondus, comme partout dans ce classeur ; le partage est une
    décision du modèle, écrite dans ``donnees/cotisants.py``.
    """
    valeurs: dict[tuple, float] = {}
    for ligne in _cor_regimes()["valeurs"]:
        facteur = BLOCS_COTISANTS_COR.get(ligne["bloc"])
        if facteur is None or ligne["serie"] != "Ensemble":
            continue
        regime = REGIMES_COR.get(ligne["regime"])
        if regime is None:
            continue
        facteur = UNITE_COTISANTS_CORRIGEE.get(regime, facteur)
        valeurs[(str(ligne["annee"]), regime)] = ligne["valeur"] * facteur
    return dict(sorted(valeurs.items()))


#: Les deux blocs du classeur du COR qui portent les retraités de droit direct,
#: et l'unité que chacun annonce : « en milliers » pour CRPCEN, CRPNPAC et
#: FSPOEIE, « en millions » ailleurs. La série est rendue en PERSONNES.
BLOCS_RETRAITES_COR: dict[str, float] = {
    "Effectifs de retraités de droit direct en millions (tous scénarios)": 1e6,
    "Effectifs de retraités de droit direct en milliers (tous scénarios)": 1e3,
}
#: La fonction publique d'État, seule feuille du classeur qui partage ses
#: retraités entre civils et militaires : on garde les deux lignes, sous les
#: codes de caisse de la DREES, et l'ensemble, que le COR publie « sans double
#: comptes » et que leur somme dépasse : qui a les deux pensions y compte deux
#: fois (action 193, 22 décembre 2026).
VERSANTS_FPE_COR: dict[str, str] = {
    "Civils": "fonction_publique_etat_civile",
    "Militaires": "fonction_publique_etat_militaire",
    "Ensemble": "fonction_publique_etat",
}


def source_retraites_regimes() -> dict[tuple, float]:
    """Les retraités de droit direct de chaque régime, observés puis projetés.

    Le pendant de ``source_cotisants_regimes`` du côté des pensions. La DREES
    compte les retraités de chaque caisse jusqu'en 2024, et la page « Coût »
    reconduisait au-delà la répartition de cette année-là : la fonction
    publique d'État y gardait sa part quand le COR tient ses retraités stables
    jusqu'en 2070, et la CNRACL la sienne quand il les fait croître de moitié.
    Le classeur les projette ; c'est le seul à le faire régime par régime
    (action 147 de la feuille de route, étape 9).

    Seule la ligne « Ensemble » est retenue, sauf pour la fonction publique
    d'État, dont le classeur publie aussi les civils et les militaires : ils
    sont gardés à côté de l'ensemble, sous les codes de caisse de la DREES, que
    la grille des cas types emploie. Rien n'est complété : l'année de départ
    varie d'une feuille à l'autre, comme pour les cotisants.
    """
    valeurs: dict[tuple, float] = {}
    for ligne in _cor_regimes()["valeurs"]:
        facteur = BLOCS_RETRAITES_COR.get(ligne["bloc"])
        if facteur is None:
            continue
        if ligne["regime"] == "FPE":
            caisse = VERSANTS_FPE_COR.get(ligne["serie"])
        elif ligne["serie"] == "Ensemble":
            caisse = REGIMES_COR.get(ligne["regime"])
        else:
            caisse = None
        if caisse is None:
            continue
        valeurs[(str(ligne["annee"]), caisse)] = ligne["valeur"] * facteur
    return dict(sorted(valeurs.items()))


#: Les trois blocs du classeur du COR qui portent la ventilation d'une masse de
#: pensions. Le troisième sert de FILET : dix des vingt-deux régimes ne publient
#: pas leur droit dérivé à part, et la différence entre la masse de prestations
#: et le droit direct le rend, à ceci près qu'elle porte aussi le petit résidu
#: de prestations qui n'est ni l'un ni l'autre — 0,3 % des prestations chez les
#: douze régimes où les trois blocs permettent de le mesurer.
BLOCS_MASSES_COR: dict[str, str] = {
    "direct": "Masse de pensions de droit direct en milliards d'euros 2023",
    "derive": "Masse de pensions de droit dérivé en milliards d'euros 2023",
    "prestations": "Masse de prestations en milliards d'euros 2023",
}

#: Le seul régime du classeur que le périmètre du système de retraite exclut :
#: le RAFP est de la capitalisation, et ``equilibre.py`` le dit déjà de
#: l'agrégat. Le FSV, lui, n'a pas de masse de pensions à ventiler.
HORS_PERIMETRE_MASSES: frozenset[str] = frozenset({"RAFP", "FSV"})


def source_part_droits_derives() -> dict[tuple, float]:
    """La part des pensions de RÉVERSION dans la masse versée, 2010-2070.

    Elle répond à une question que le modèle posait mal. Le rapport de masses
    par lequel ``cout.py`` fait réagir la dépense est celui des droits DIRECTS
    des cas types ; la base à laquelle il s'applique, elle, porte les droits
    dérivés — un huitième de la masse en 2010, un dix-huitième en 2070. Sans
    cette part, le modèle recalculait à la baisse une réversion qu'il ne
    calcule pas.

    CONSTRUITE, ET NON LUE TELLE QUELLE. Douze des vingt-deux régimes du
    classeur publient leur droit dérivé à part ; pour les dix autres — dont la
    fonction publique d'État et la CNRACL, qui pèsent — c'est la différence
    entre la masse de prestations et le droit direct, ce qui l'augmente du
    résidu décrit sous ``BLOCS_MASSES_COR``. Le RAFP est écarté, le périmètre
    du système de retraite excluant la capitalisation.

    CONTRÔLÉE CHEZ UN AUTRE PRODUCTEUR, ET C'EST LE POINT FORT DE CETTE SÉRIE.
    Les Comptes de la protection sociale de la DREES ventilent les pensions en
    droit direct (poste ``E11-21.1``) et droit dérivé (``E11-22.1``) depuis
    2020. Deux producteurs, deux périmètres, deux nomenclatures : sur les cinq
    années communes, les parts s'écartent de 0,06 point au plus et de 0,01
    point deux fois. ``controle_part_droits_derives`` l'exerce à chaque
    vérification.
    """
    masses: dict[int, dict[str, float]] = {}
    for ligne in _cor_regimes()["valeurs"]:
        if ligne["regime"] in HORS_PERIMETRE_MASSES:
            continue
        for cle, bloc in BLOCS_MASSES_COR.items():
            if ligne["bloc"] == bloc:
                par_regime = masses.setdefault(ligne["annee"], {})
                par_regime[f"{ligne['regime']}|{cle}"] = ligne["valeur"]
    parts: dict[tuple, float] = {}
    for annee, valeurs in sorted(masses.items()):
        regimes = {nom.split("|", 1)[0] for nom in valeurs}
        derive = prestations = 0.0
        for regime in regimes:
            presta = valeurs.get(f"{regime}|prestations")
            direct = valeurs.get(f"{regime}|direct")
            if presta is None or direct is None:
                continue
            prestations += presta
            derive += valeurs.get(f"{regime}|derive", presta - direct)
        if prestations > 0.0:
            parts[(str(annee),)] = derive / prestations
    return parts


#: Les deux sous-postes du risque vieillesse-survie que la DREES publie depuis
#: 2020, et la catégorie du dépôt qu'ils portent.
POSTES_PENSIONS_CPS: dict[str, str] = {
    "E11-21.1": "direct",
    "E11-22.1": "derive",
}


def source_pensions_droits() -> dict[tuple, float]:
    """Les pensions de droit direct et de droit dérivé, en millions d'euros.

    C'est le producteur de la dépense qui ventile lui-même sa dépense, et c'est
    donc la ventilation la mieux établie qui existe. Elle est courte — la DREES
    ne publie ces deux sous-postes que depuis 2020, là où le risque entier
    remonte à 1959 — et c'est pour cela qu'elle ne sert pas de série au modèle :
    elle CONTRÔLE ``part_droits_derives.csv``, qui, lui, couvre 2010-2070.

    La somme des deux vaut 401,4 milliards en 2024, contre 426,7 pour le risque
    vieillesse-survie tout entier : l'écart est le minimum vieillesse, les
    prestations de dépendance et la retraite supplémentaire, que le poste large
    porte aussi.
    """
    pensions = _cps()["pensions"]
    valeurs: dict[tuple, float] = {}
    for code, categorie in POSTES_PENSIONS_CPS.items():
        for annee, montant in pensions.get(code, {}).items():
            valeurs[(str(annee), categorie)] = montant
    return dict(sorted(valeurs.items()))


#: Postes de la ventilation des transferts, tels que ``ccss_transferts_retraite.py``
#: les écrit : deux lignes de la CNAF, deux de l'Unédic, deux du fonds de
#: solidarité vieillesse.
POSTES_TRANSFERTS: tuple[str, ...] = (
    "cnaf_avpf", "cnaf_majorations", "unedic_agirc_arrco", "unedic_ircantec",
    "fsv_cotisations", "fsv_prestations",
)


def _ccss_transferts() -> dict:
    return _lire_json("ccss_transferts_retraite.json",
                      "scripts/fetch/ccss_transferts_retraite.py")


def source_transferts_retraite() -> dict[tuple, float]:
    """Ce que la CNAF et l'Unédic versent à la retraite, en millions d'euros.

    Lu du côté de celui qui paie, dans les rapports à la Commission des comptes
    de la Sécurité sociale : la fiche de la CNAF pour l'AVPF et les majorations
    pour enfants, celles de l'Agirc-Arrco et de l'Ircantec pour les points de
    retraite complémentaire des chômeurs. C'est la part du poste « transferts »
    du COR que le compte notionnel ne peut pas supposer acquise, puisqu'il
    supprime les droits qu'elle finance.
    """
    valeurs: dict[tuple, float] = {}
    for poste in POSTES_TRANSFERTS:
        for annee, montant in _ccss_transferts()["series"].get(poste, {}).items():
            valeurs[(annee, poste)] = montant
    return dict(sorted(valeurs.items()))


#: Les deux impôts du poste « impôts et taxes affectés » qui sont assis sur une
#: rémunération, tels que ``ccss_impots_retraite.py`` les écrit.
POSTES_IMPOTS_REMUNERATION: tuple[str, ...] = (
    "taxe_sur_les_salaires", "forfait_social",
)


def _ccss_impots() -> dict:
    return _lire_json("ccss_impots_retraite.json",
                      "scripts/fetch/ccss_impots_retraite.py")


def source_impots_retraite_remuneration() -> dict[tuple, float]:
    """Ce que la retraite encaisse d'impôts assis sur une rémunération.

    Deux lignes de la section CNAV de la fiche « contributions sociales et
    recettes fiscales brutes » des rapports à la Commission des comptes de la
    Sécurité sociale : la taxe sur les salaires, dont l'article L. 131-8, 1° du
    code de la sécurité sociale verse 58,35 % à la branche vieillesse, et le
    forfait social, que l'article L. 241-3, 1° lui donne en entier.

    C'est la part du poste « impôts et taxes affectés » que la proposition peut
    RENDRE AU SALAIRE, puisque c'est la seule qui en sort. Le reste du poste est
    assis sur du capital, sur des pensions ou sur un chiffre d'affaires.
    """
    valeurs: dict[tuple, float] = {}
    for poste in POSTES_IMPOTS_REMUNERATION:
        for annee, montant in _ccss_impots()["series"].get(poste, {}).items():
            valeurs[(annee, poste)] = montant
    return dict(sorted(valeurs.items()))


def _eacr() -> dict:
    return _lire_json("drees_eacr.json", "scripts/fetch/drees_eacr.py")


#: Caisses de l'EACR, du code que la DREES leur donne au nom que ce dépôt leur
#: donne. Deux raisons de ne pas garder le code brut : il ne dit rien à la
#: lecture, et la DREES RENUMÉROTE — la Cnav porte 0010 jusqu'en 2019 puis 0015,
#: sur un champ légèrement plus large (13,80 contre 13,96 million en 2019, seule
#: année où les deux coexistent). Les deux codes font une seule série, et là où
#: ils se recouvrent c'est le PLUS RÉCENT qui l'emporte : la DREES a cessé de
#: publier l'ancien, et le nouveau est celui qu'elle prolonge.
CAISSES_EACR: tuple[tuple[str, str], ...] = (
    ("0000", "tous_regimes"),
    ("0010", "cnav"),
    ("0015", "cnav"),
    ("0012", "fonction_publique_etat_civile"),
    ("0013", "fonction_publique_etat_militaire"),
    ("0019", "cssm_mayotte"),
    ("0021", "msa_salaries"),
    ("0022", "msa_exploitants"),
    ("0023", "msa_exploitants_complementaire"),
    ("0032", "cnracl"),
    ("0033", "fspoeie"),
    ("0043", "rci_complementaire"),
    ("0060", "sncf"),
    ("0061", "sncf_coordination"),
    ("0070", "enim"),
    ("0080", "canssm"),
    ("0090", "cavimac"),
    ("0100", "cnieg"),
    ("0300", "ratp"),
    ("0301", "ratp_coordination"),
    ("0500", "crpcen"),
    ("0600", "banque_de_france"),
    ("1000", "ircantec"),
    ("2100", "cnavpl"),
    ("2200", "cnavpl_complementaire"),
    ("2201", "cnbf"),
    ("2202", "cnbf_complementaire"),
    ("3000", "erafp"),
    ("5600", "agirc_arrco"),
)


def _par_caisse_eacr(effectifs: dict[str, dict[str, float]]) -> dict[tuple, float]:
    """Un effectif de l'EACR, du code de la DREES au nom du dépôt : là où deux
    codes d'une même caisse se recouvrent, le plus récent l'emporte."""
    inconnues = set(effectifs) - {code for code, _ in CAISSES_EACR}
    if inconnues:
        raise SourceAbsente(
            "caisses EACR absentes de CAISSES_EACR : " + ", ".join(sorted(inconnues))
        )
    par_caisse: dict[tuple, tuple[str, float]] = {}
    for code, nom in CAISSES_EACR:
        for annee, valeur in effectifs.get(code, {}).items():
            cle = (annee, nom)
            if code >= par_caisse.get(cle, ("", 0.0))[0]:
                par_caisse[cle] = (code, valeur)
    return {cle: valeur for cle, (_, valeur) in par_caisse.items()}


def source_effectifs_retraites() -> dict[tuple, float]:
    """Effectifs de retraités de droit direct, caisse par caisse et année par année.

    Le dénombrement exhaustif de l'enquête annuelle auprès des caisses de
    retraite. Il sert à PONDÉRER les cas types de la page « Coût » : sans lui,
    l'agent de conduite pèse ce que pèse le salarié au salaire moyen.

    Une caisse absente de ``CAISSES_EACR`` ferait échouer le contrôle plutôt que
    de disparaître en silence : la DREES ajoute des caisses d'une campagne à
    l'autre — la Cavimac est apparue en 2023 —, et une série qu'on ne nomme pas
    est une série qu'on ne voit pas.
    """
    return _par_caisse_eacr(_eacr()["effectifs"])


def source_pensions_moyennes() -> dict[tuple, float]:
    """La pension mensuelle moyenne de droit direct, caisse par caisse et année
    par année : la colonne ``m1`` du tableau des effectifs, des mêmes retraités.

    La page des caisses la montre ; aucun calcul ne la lit.
    """
    charge = _eacr()
    if "pensions" not in charge:
        raise SourceAbsente(
            "data/brut/drees_eacr.json ne porte pas la pension moyenne — "
            "relancer scripts/fetch/drees_eacr.py"
        )
    return _par_caisse_eacr(charge["pensions"]["series"])


def source_effectifs_reversions() -> dict[tuple, float]:
    """Les veuves et les veufs qui n'ont que la réversion, caisse par caisse.

    Le champ ``dders`` du même tableau : avec le droit direct, il fait tous les
    bénéficiaires de la caisse, sans compter deux fois qui a les deux. La page
    des caisses le donne à côté des retraités ; aucun calcul ne le lit.
    """
    charge = _eacr()
    if "reversions_seules" not in charge:
        raise SourceAbsente(
            "data/brut/drees_eacr.json ne porte pas la réversion seule — "
            "relancer scripts/fetch/drees_eacr.py"
        )
    return _par_caisse_eacr(charge["reversions_seules"])


def source_droits_derives() -> dict[tuple, float]:
    """Masse des pensions de réversion, caisse par caisse et année par année.

    LA SEULE LIGNE DE L'INVENTAIRE DES AVANTAGES NON CONTRIBUTIFS QUI SE LISE
    AU LIEU DE SE CALCULER, et de très loin la plus lourde. Le modèle décrit
    une carrière, pas un ménage : il n'a ni conjoint, ni date de décès, ni
    ressources du survivant, et ne saura donc jamais produire une réversion. La
    DREES, elle, la dénombre caisse par caisse depuis 2004.

    LA MASSE EST UN PRODUIT, et chacun de ses deux termes vient d'une cellule
    différente du même tableau : le NOMBRE de bénéficiaires d'un droit dérivé
    (champ ``ddert``) et le MONTANT MENSUEL MOYEN de ce droit-là (colonne
    ``m2``). Douze mois plus tard, on a des euros.

    DEUX PIÈGES, ET ILS COÛTENT CHER.

    Le premier est la colonne. ``mont`` porte la pension TOTALE du
    bénéficiaire, droit direct compris ; ``m2`` la seule part dérivée. Prendre
    la première doublerait la masse — 745,60 € contre 326,70 € à la Cnav en
    2020. Le classeur se contrôle d'ailleurs lui-même : la moyenne des ``m2``
    de ``dders`` (dérivé seul) et de ``cumd`` (cumul des deux), pondérée par
    leurs effectifs, vaut exactement le ``m2`` de ``ddert``.

    Le second est la somme des caisses. Un polypensionné touche une réversion à
    la Cnav ET à l'Agirc-Arrco : la somme des effectifs compte deux fois la
    même veuve — 8,5 millions de bénéficiaires au lieu de 4,4. Les MASSES, en
    revanche, s'additionnent sans double compte, puisque chaque caisse verse la
    sienne. La ligne ``tous_regimes`` (code 0000) est la seule qui compte des
    PERSONNES, et c'est elle que le modèle lit ; les caisses ne sont là que
    pour la ventilation, et leur somme la recoupe à 2 % près.
    """
    charge = _eacr().get("droits_derives") or {}
    series = charge.get("series") or {}
    if not series:
        raise SourceAbsente(
            "data/brut/drees_eacr.json ne porte pas les droits dérivés — "
            "relancer scripts/fetch/drees_eacr.py"
        )
    inconnues = set(series) - {code for code, _ in CAISSES_EACR}
    if inconnues:
        raise SourceAbsente(
            "caisses EACR absentes de CAISSES_EACR : " + ", ".join(sorted(inconnues))
        )
    par_caisse: dict[tuple, tuple[str, float]] = {}
    for code, nom in CAISSES_EACR:
        for annee, (beneficiaires, montant) in series.get(code, {}).items():
            cle = (annee, nom)
            # En millions d'euros, comme toutes les masses du dépôt.
            masse = beneficiaires * montant * 12.0 / 1e6
            if code >= par_caisse.get(cle, ("", 0.0))[0]:
                par_caisse[cle] = (code, masse)
    return {cle: valeur for cle, (_, valeur) in par_caisse.items()}


#: Les caisses qui servent le minimum contributif dans l'EACR : la Cnav sous
#: ses deux codes, que la feuille des minima relaie aussi — 0010 jusqu'à la
#: campagne de 2019, 0015 depuis, qui reprend toutes les années depuis 2012 —,
#: et la MSA salariés.
CAISSES_MINIMUM_CONTRIBUTIF: tuple[tuple[str, str], ...] = (
    ("0010", "cnav"),
    ("0015", "cnav"),
    ("0021", "msa_salaries"),
)

#: Les régimes alignés, au sens de l'Études et résultats n° 1297 et de
#: TRAJECTOiRE : le régime général, indépendants compris, et la MSA salariés.
CAISSES_ALIGNEES = ("cnav", "msa_salaries")

#: La première année de liquidation où la somme des deux caisses compte des
#: PERSONNES. Avant la liquidation unique des régimes alignés (Lura, pensions
#: prenant effet depuis le 1er juillet 2017), un polypensionné des deux caisses
#: liquide dans chacune et compte dans les deux flux : 96 % des liquidants de
#: la MSA salariés étaient polypensionnés en 2012, selon l'étude. La Lura se
#: met en place sur deux ans : les liquidations uniques font 19 % du flux de la
#: MSA salariés en 2017, 60 % en 2018, 72 % en 2019, 76 à 78 % ensuite (champ
#: ``nl_ddir``, modalité ``Liq = Lura`` du cadrage), et le minimum moyen que
#: la caisse sert, proratisé jusque-là à sa part de la carrière, passe de 34 €
#: en 2016 à 47 € en 2017, 74 € en 2018, puis 95 à 99 € depuis 2019. Et 2019 est la
#: première année que la Cnav porte sous le code 0015 au dénominateur comme au
#: numérateur : un même champ, indépendants compris — le nouveau code y compte
#: 32 287 liquidants de plus que l'ancien, dont 32 751 de plus au titre de la
#: Lura, ce que la Sécurité sociale des indépendants liquidait.
PREMIERE_ANNEE_REGIMES_ALIGNES = 2019


def _minimum_contributif_eacr() -> tuple[dict[tuple, list], dict[tuple, float]]:
    """Les bénéficiaires du minimum contributif et le flux des nouveaux retraités
    de l'EACR, aux caisses du dépôt : ``(année, caisse, sexe) -> cellule``.

    Le numérateur et le dénominateur passent chacun par la règle des effectifs :
    où les deux codes de la Cnav se recouvrent, le plus récent l'emporte. Les
    bénéficiaires des années 2012 à 2018 viennent donc des campagnes récentes,
    sous le code 0015, et leurs liquidants de l'ancien code, le seul qui les
    porte ; en 2019, seule année où les deux flux coexistent, le nouveau compte
    5 % de liquidants de plus.
    """
    charge = _eacr().get("minimum_contributif") or {}
    beneficiaires = charge.get("beneficiaires") or {}
    flux = (charge.get("liquidants") or {}).get("series") or {}
    if not beneficiaires or not flux:
        raise SourceAbsente(
            "data/brut/drees_eacr.json ne porte pas le minimum contributif — "
            "relancer scripts/fetch/drees_eacr.py"
        )

    def par_caisse(series: dict) -> dict[tuple, object]:
        retenues: dict[tuple, tuple[str, object]] = {}
        for code, nom in CAISSES_MINIMUM_CONTRIBUTIF:
            for sexe, serie in series.get(code, {}).items():
                for annee, cellule in serie.items():
                    cle = (annee, nom, sexe)
                    if code >= retenues.get(cle, ("", None))[0]:
                        retenues[cle] = (code, cellule)
        return {cle: cellule for cle, (_, cellule) in retenues.items()}

    return par_caisse(beneficiaires), par_caisse(flux)


def _alignes(valeurs: dict[tuple, float]) -> list[tuple[tuple, list[tuple]]]:
    """Les ``(année, régimes alignés, sexe)`` dont les deux caisses ont une
    valeur, chacun avec les clés de ses deux caisses, depuis
    :data:`PREMIERE_ANNEE_REGIMES_ALIGNES`."""
    couples = sorted({(annee, sexe) for annee, _, sexe in valeurs
                      if int(annee) >= PREMIERE_ANNEE_REGIMES_ALIGNES})
    sortie = []
    for annee, sexe in couples:
        cles = [(annee, caisse, sexe) for caisse in CAISSES_ALIGNEES]
        if all(cle in valeurs for cle in cles):
            sortie.append(((annee, "regimes_alignes", sexe), cles))
    return sortie


def source_minimum_contributif_liquidants() -> dict[tuple, float]:
    """La part des nouveaux retraités dont la pension est portée au minimum contributif.

    Caisse par caisse, sexe par sexe, année de liquidation par année : les
    bénéficiaires de la feuille E-Minima du second classeur de l'EACR,
    rapportés aux nouveaux retraités de droit direct de la même caisse, vivants
    au 31 décembre (champ ``nl_ddir`` du cadrage). C'est la part que l'Études et
    résultats n° 1297 de la DREES trace (graphique 1), et la mesure que le
    dépôt oppose à ses grilles de carrières (action 137) : TRAJECTOiRE la
    surestime, dit l'étude elle-même (note 7).

    Et la part des régimes alignés réunis (``regimes_alignes``), le champ de
    TRAJECTOiRE : les bénéficiaires des deux caisses rapportés à leurs deux
    flux, depuis la première année où la somme compte des personnes
    (:data:`PREMIERE_ANNEE_REGIMES_ALIGNES`).
    """
    beneficiaires, flux = _minimum_contributif_eacr()
    nombres = {cle: cellule[0] for cle, cellule in beneficiaires.items()}
    liquidants = {cle: nombre for cle, nombre in flux.items() if nombre}
    parts = {
        cle: 100.0 * nombre / liquidants[cle]
        for cle, nombre in sorted(nombres.items())
        if cle in liquidants
    }
    for cle, cles in _alignes(parts):
        parts[cle] = (100.0 * somme_ordonnee(nombres[c] for c in cles)
                      / somme_ordonnee(liquidants[c] for c in cles))
    return dict(sorted(parts.items()))


def _bareme_minimum_majore() -> list[tuple[str, float]]:
    """Le minimum contributif majoré annuel, à chaque date où il change, dans
    l'ordre."""
    return sorted(
        (ligne["date"], float(ligne["valeur"]))
        for ligne in charger_csv(REFERENCE / "legislation" / "minimum_contributif.csv")
        if ligne["mesure"] == "montant_majore"
    )


def _minimum_majore_mensuel(annee: int, bareme: list[tuple[str, float]]) -> float | None:
    """Le plus haut minimum contributif majoré MENSUEL en vigueur dans l'année :
    celui du 1er janvier, et ceux qui le relèvent en cours d'année — 847,57 €
    en 2023, après les 747,57 € de janvier. ``bareme`` : les montants annuels
    datés, dans l'ordre."""
    debut, fin = f"{annee}-01-01", f"{annee}-12-31"
    en_vigueur = [valeur for jour, valeur in bareme if jour <= debut][-1:]
    en_vigueur += [valeur for jour, valeur in bareme if debut < jour <= fin]
    return max(en_vigueur) / 12.0 if en_vigueur else None


def _montants_minimum_contributif() -> tuple[dict[tuple, float], dict[tuple, tuple]]:
    """Les montants moyens du minimum contributif des nouveaux retraités que la
    certification retient, et ceux que son contrôle rejette, chacun avec le
    minimum majoré mensuel de son année.

    La colonne ``m1`` de la feuille E-Minima est, pour les régimes du privé, le
    « montant moyen de mico » (documentation de l'EACR, table E-Minima) : le
    complément moyen que le minimum ajoute, en euros bruts par mois, comme
    tous les montants de l'enquête. Il ne peut dépasser le minimum majoré
    lui-même : une valeur au-delà n'est pas un montant, et se rejette sans se
    corriger — la MSA salariés de 2022 y recopie l'effectif (13 227 ; 5 771
    femmes ; 7 456 hommes).

    Les régimes alignés, depuis :data:`PREMIERE_ANNEE_REGIMES_ALIGNES` : la
    moyenne des deux caisses, pondérée par leurs bénéficiaires, quand l'une et
    l'autre passent le contrôle.
    """
    beneficiaires, _ = _minimum_contributif_eacr()
    bareme = _bareme_minimum_majore()
    retenus: dict[tuple, float] = {}
    rejetes: dict[tuple, tuple[float, float | None]] = {}
    for cle, (_, montant, _, _) in sorted(beneficiaires.items()):
        if montant is None:
            continue
        plafond = _minimum_majore_mensuel(int(cle[0]), bareme)
        if plafond is not None and 0.0 < montant <= plafond:
            retenus[cle] = montant
        else:
            rejetes[cle] = (montant, plafond)
    for cle, cles in _alignes(retenus):
        poids = [beneficiaires[c][0] for c in cles]
        retenus[cle] = (somme_ordonnee(p * retenus[c] for p, c in zip(poids, cles))
                        / somme_ordonnee(poids))
    return dict(sorted(retenus.items())), rejetes


def source_minimum_contributif_montant() -> dict[tuple, float]:
    """Le montant moyen du minimum contributif servi aux nouveaux retraités qui
    en bénéficient, en euros bruts par mois (:func:`_montants_minimum_contributif`)."""
    return _montants_minimum_contributif()[0]


def source_distribution_pensions() -> dict[tuple, float]:
    """Part des retraités par tranche de cent euros de pension brute mensuelle.

    L'échantillon interrégimes de retraités, seule source française qui dise
    non pas la moyenne d'un régime mais la RÉPARTITION des pensions
    individuelles. Elle sert à chiffrer la garantie vieillesse du scénario 6,
    qui est une allocation différentielle : son coût est celui de la queue
    basse de cette distribution, et ne se lit sur aucun cas type.
    """
    charge = _lire_json(
        "drees_distribution_pensions.json",
        "scripts/fetch/drees_distribution_pensions.py",
    )
    # Le millésime de l'EIR est une CLÉ et non une note d'en-tête : les pensions
    # d'une distribution sont dans les euros de son année, et l'enquête paraît
    # tous les quatre ans. Une campagne nouvelle ajoutera ses lignes sans
    # effacer celles de la précédente.
    annee = str(charge["millesime"])
    return {
        (annee, borne, sexe): part
        for sexe, serie in charge["parts"].items()
        for borne, part in serie.items()
    }


def source_caracteristiques_retraites() -> dict[tuple, float]:
    """Ce que les carrières doivent aux droits non cotisés, par sexe.

    Le même échantillon interrégimes qui porte la distribution des pensions
    porte, dans un autre classeur du même millésime, les caractéristiques des
    retraités par sexe. Elles servent à mesurer de combien le scénario 6
    déplace les pensions des femmes PLUS que celles des hommes : un compte
    notionnel ne crédite que ce qui a été cotisé, et un quart de la durée
    validée des femmes ne l'a pas été contre un dixième de celle des hommes.
    """
    charge = _lire_json(
        "drees_caracteristiques_retraites.json",
        "scripts/fetch/drees_caracteristiques_retraites.py",
    )
    annee = str(charge["millesime"])
    return {
        (annee, indicateur, sexe): valeur
        for indicateur, serie in charge["valeurs"].items()
        for sexe, valeur in serie.items()
    }


def source_pensions_residence() -> dict[tuple, float]:
    """Les retraités selon qu'ils résident en France ou à l'étranger.

    Le même classeur que ``source_caracteristiques_retraites``, feuille
    « Naissance-Résidence » : l'effectif, les deux pensions moyennes de droit
    direct et les onze quantiles publiés, pour trois colonnes — les résidents
    à l'étranger, en France, et l'ensemble. La garantie vieillesse du
    scénario 6, qui remplace l'ASPA et en garde la condition de résidence,
    ne se chiffre que sur la deuxième ; la distribution des pensions porte la
    troisième.
    """
    charge = _lire_json(
        "drees_caracteristiques_retraites.json",
        "scripts/fetch/drees_caracteristiques_retraites.py",
    )
    if "residence" not in charge:
        raise SourceAbsente(
            "drees_caracteristiques_retraites.json sans feuille de résidence "
            "(relancer scripts/fetch/drees_caracteristiques_retraites.py)")
    annee = str(charge["millesime"])
    return {
        (annee, residence, indicateur, sexe): valeur
        for residence, indicateurs in charge["residence"].items()
        for indicateur, serie in indicateurs.items()
        for sexe, valeur in serie.items()
    }


def source_pensions_brutes_nettes() -> dict[tuple, float]:
    """La pension moyenne brute et la nette de tous les retraités, de 2008 à
    2022 ; les années qui suivent, du panorama de 2026, en appoint
    (``source_pensions_brutes_nettes_panorama``).

    Le tableau 2.1-a des « Effectifs de retraités, montants des pensions et
    âges de départ à la retraite », fin 2022, que
    ``scripts/fetch/drees_pension_nette.py`` lit et dépose : les montants
    mensuels moyens au 31 décembre, de droit direct et toutes pensions
    comprises, bruts et nets de la CSG, de la CRDS, de la Casa et de la
    cotisation maladie des complémentaires. Leur rapport est le taux que les
    prélèvements sociaux prennent à la masse des pensions, d'où la page Coût
    tire sa dépense nette (action 138, étape 3).

    Clé (annee, indicateur).
    """
    charge = _lire_json("drees_pension_nette.json", "scripts/fetch/drees_pension_nette.py")
    return {
        (annee, indicateur): valeur
        for annee, valeurs in charge["montants"].items()
        for indicateur, valeur in valeurs.items()
    }


def source_quintiles_eqcc() -> dict[tuple, float]:
    """Les retraités selon le quintile de leur pension en équivalent carrière
    complète.

    Le même classeur que ``source_caracteristiques_retraites``, feuille
    « QuintilesEQCC » : la pension de droit direct divisée par la somme des
    coefficients de proratisation des régimes de base, la durée retirée. Pour
    chaque quintile et l'ensemble, chaque sexe : les effectifs, la
    proratisation et les pensions moyennes, la part au minimum de pension du
    régime principal, la durée validée hors majorations et ses cinq tranches.
    Ce qu'une carrière courte acquiert par année validée s'y lit (action 136,
    étape 6).
    """
    charge = _lire_json(
        "drees_caracteristiques_retraites.json",
        "scripts/fetch/drees_caracteristiques_retraites.py",
    )
    if "quintiles_eqcc" not in charge:
        raise SourceAbsente(
            "drees_caracteristiques_retraites.json sans feuille des quintiles EQCC "
            "(relancer scripts/fetch/drees_caracteristiques_retraites.py)")
    annee = str(charge["millesime"])
    return {
        (annee, quintile, indicateur, sexe): valeur
        for quintile, indicateurs in charge["quintiles_eqcc"].items()
        for indicateur, serie in indicateurs.items()
        for sexe, valeur in serie.items()
    }


def source_quintiles_eqcc_residents() -> dict[tuple, float]:
    """Les retraités RÉSIDANT EN FRANCE selon le quintile de leur pension en
    équivalent carrière complète.

    Le classeur des résidents du même jeu et du même millésime, feuille
    « QuintilesEQCC » : les mêmes indicateurs que ``source_quintiles_eqcc``,
    et d'autres — la durée validée majorations comprises, la durée cotisée,
    la part des départs avec décote, la part de chaque régime principal. La
    population de la page ne compte que des résidents : c'est contre eux
    qu'elle se mesure (action 136, étape 6).
    """
    charge = _lire_json(
        "drees_caracteristiques_retraites.json",
        "scripts/fetch/drees_caracteristiques_retraites.py",
    )
    if "quintiles_eqcc_residents" not in charge:
        raise SourceAbsente(
            "drees_caracteristiques_retraites.json sans les quintiles EQCC des "
            "résidents (relancer scripts/fetch/drees_caracteristiques_retraites.py)")
    annee = str(charge["millesime"])
    return {
        (annee, quintile, indicateur, sexe): valeur
        for quintile, indicateurs in charge["quintiles_eqcc_residents"].items()
        for indicateur, serie in indicateurs.items()
        for sexe, valeur in serie.items()
    }


def source_conditions_selon_l_age_residents() -> dict[tuple, float]:
    """Les retraités RÉSIDANT EN FRANCE selon la condition de leur liquidation
    et leur âge au 31 décembre de l'enquête.

    Le classeur des résidents, feuille « CondLiquidation » : pour chaque
    condition, et pour tous, l'effectif, l'âge moyen et la part de chaque
    tranche d'âge de cinq ans. La population de la page y prend la décote des
    générations d'avant 1950, que l'EIR ne suit pas une à une (action 138,
    étape 14).

    Clé (annee, condition, indicateur, sexe).
    """
    charge = _lire_json(
        "drees_caracteristiques_retraites.json",
        "scripts/fetch/drees_caracteristiques_retraites.py",
    )
    if "conditions_selon_l_age_residents" not in charge:
        raise SourceAbsente(
            "drees_caracteristiques_retraites.json sans les conditions selon l'âge des "
            "résidents (relancer scripts/fetch/drees_caracteristiques_retraites.py)")
    annee = str(charge["millesime"])
    return {
        (annee, condition, indicateur, sexe): valeur
        for condition, indicateurs in charge["conditions_selon_l_age_residents"].items()
        for indicateur, serie in indicateurs.items()
        for sexe, valeur in serie.items()
    }


def source_departs_generations() -> dict[tuple, float]:
    """Les retraités nés en 1950 et en 1953 selon leur âge de liquidation, la
    place de leur départ par rapport à l'âge légal et à l'âge d'annulation de
    la décote, la condition de leur liquidation dans leur régime principal, et
    leur résidence, en France ou à l'étranger.

    Les classeurs d'une génération du même jeu que les caractéristiques des
    retraités, que ``scripts/fetch/drees_departs_generations.py`` lit et
    vérifie : la population de la page se juge sur eux (action 138, étape 14).

    Clé (generation, tableau, colonne, sexe, indicateur).
    """
    charge = _lire_json("drees_departs_generations.json",
                        "scripts/fetch/drees_departs_generations.py")
    return {
        (generation, tableau, colonne, sexe, indicateur): valeur
        for generation, lu in sorted(charge["generations"].items())
        for tableau, colonnes in lu["tableaux"].items()
        for colonne, sexes in colonnes.items()
        for sexe, indicateurs in sexes.items()
        for indicateur, valeur in indicateurs.items()
    }


def source_quintiles_eqcc_generations() -> dict[tuple, float]:
    """Les retraités nés en 1950 et en 1953 selon le quintile de leur pension en
    équivalent carrière complète, chaque génération rangée en elle-même.

    Les mêmes classeurs d'une génération que ``source_departs_generations``,
    feuille « QuintilesEQCC » : par quintile et par sexe, les indicateurs des
    quintiles de tous les retraités, la durée validée et la durée cotisée, la
    part des départs en carrière longue et avec décote. L'écart de la durée
    cotisée à la durée validée hors majorations y est la masse assimilée de la
    génération selon le rang, que la population compare à celle du stock
    (action 138, étape 14).

    Clé (generation, quintile, indicateur, sexe).
    """
    charge = _lire_json("drees_departs_generations.json",
                        "scripts/fetch/drees_departs_generations.py")
    if any("quintiles_eqcc" not in lu for lu in charge["generations"].values()):
        raise SourceAbsente(
            "drees_departs_generations.json sans les quintiles EQCC des générations "
            "(relancer scripts/fetch/drees_departs_generations.py)")
    return {
        (generation, quintile, indicateur, sexe): valeur
        for generation, lu in sorted(charge["generations"].items())
        for quintile, indicateurs in lu["quintiles_eqcc"].items()
        for indicateur, serie in indicateurs.items()
        for sexe, valeur in serie.items()
    }


def source_premier_trimestre() -> dict[tuple, float]:
    """La part des affiliés d'avant 23 ans qui ont validé un trimestre, et
    cotisé un trimestre, à chaque âge de 16 à 23 ans, génération par
    génération, sexe par sexe.

    Les données détaillées de l'EIC 2017 que
    ``scripts/fetch/drees_premier_trimestre.py`` lit et vérifie : la
    population de la page en tire l'âge d'entrée de ses carrières pleines
    (action 138, étape 14).

    Clé (generation, sexe, trimestre, age).
    """
    charge = _lire_json("drees_premier_trimestre.json",
                        "scripts/fetch/drees_premier_trimestre.py")
    return {
        (str(ligne["generation"]), ligne["sexe"], ligne["trimestre"], str(ligne["age"])):
        ligne["part"]
        for ligne in charge["parts"]
    }


def source_natures_assimilees() -> dict[tuple, float]:
    """La part des affiliés d'avant 23 ans qui ont validé un trimestre de
    service national, de maladie, de chômage ou d'AVPF, et le cumul de ces
    trimestres par affilié, à 60 ans ou au dernier âge que l'échantillon voit,
    et à ce dernier âge aussi quand il passe 60 ans ; aux mêmes âges, le
    cumul des trimestres validés et celui des trimestres cotisés ; génération
    par génération, sexe par sexe.

    Les données détaillées de l'EIC 2017 que
    ``scripts/fetch/drees_natures_assimilees.py`` lit et vérifie : la
    population de la page en tire la nature des périodes assimilées de ses
    carrières pleines (action 138, étape 14), et ce que compte au-delà la
    masse assimilée qui les plafonne.

    Clé (generation, sexe, nature, indicateur, age).
    """
    charge = _lire_json("drees_natures_assimilees.json",
                        "scripts/fetch/drees_natures_assimilees.py")
    return {
        (str(ligne["generation"]), ligne["sexe"], ligne["nature"], ligne["indicateur"],
         str(ligne["age"])): ligne["valeur"]
        for ligne in charge["valeurs"]
    }


def source_age_conjoncturel() -> dict[tuple, float]:
    """L'âge conjoncturel de départ à la retraite, par sexe, depuis 2004.

    Un indicateur synthétique — les taux de liquidation par âge de l'année
    appliqués à une génération fictive —, donc indépendant de la pyramide des
    âges. C'est ce qui le rend comparable à l'âge de départ de la grille de
    cas types, qui n'a pas de pyramide non plus : ``scripts/age_conjoncturel.py``
    en tire le biais d'âge de la grille, que docs/limites.md § 5 ter énonçait
    sans pouvoir le chiffrer.
    """
    charge = _lire_json(
        "drees_age_conjoncturel.json",
        "scripts/fetch/drees_age_conjoncturel.py",
    )
    return {
        (annee, sexe): age
        for annee, serie in charge["valeurs"].items()
        for sexe, age in serie.items()
    }


#: La dernière année du jeu du portail quand il a été lu, le 21 septembre
#: 2026 : le panorama prend le relais après elle si le jeu n'est pas là.
DERNIERE_ANNEE_AGE_CONJONCTUREL_PORTAIL = 2022


def _panorama_2026() -> dict:
    return _lire_json("drees_panorama_2026.json", "scripts/fetch/drees_panorama_classeurs.py")


def _serie_panorama(cle: str) -> dict:
    """Une série du panorama de 2026 ; un fichier lu avant qu'elle n'y entre
    ne la porte pas, et la source est alors absente, non fausse."""
    charge = _panorama_2026()
    if cle not in charge:
        raise SourceAbsente(f"drees_panorama_2026.json ne porte pas « {cle} » "
                            "(relancer scripts/fetch/drees_panorama_classeurs.py)")
    return charge[cle]


def source_age_conjoncturel_panorama() -> dict[tuple, float]:
    """L'âge conjoncturel de départ des années que le portail n'a pas encore.

    Le panorama de 2026 (fiche 15, graphique 1) chiffre 2023 et 2024, que le
    jeu du portail, arrêté à 2022, ne porte pas ; il révise aussi d'un à
    quatre centièmes quelques années anciennes. Il ne prend donc le relais
    qu'APRÈS la dernière année du portail : une année n'a jamais deux
    sources. Source d'appoint : quand le portail aura ces années, elle n'aura
    plus rien à dire (action 178, étape 2).
    """
    panorama = _panorama_2026()["age_conjoncturel"]
    try:
        derniere = max(int(annee) for annee, _ in source_age_conjoncturel())
    except SourceAbsente:
        derniere = DERNIERE_ANNEE_AGE_CONJONCTUREL_PORTAIL
    return {(annee, sexe): age for annee, sexes in panorama.items() if int(annee) > derniere
            for sexe, age in sexes.items()}


#: La dernière année du tableau 2.1-a quand il a été lu, le 24 octobre 2026
#: (fin 2022) : le panorama prend le relais après elle si le tableau n'est
#: pas là.
DERNIERE_ANNEE_PENSIONS_BRUTES_NETTES_DREES = 2022


def source_pensions_brutes_nettes_panorama() -> dict[tuple, float]:
    """La pension moyenne brute et la nette des années que le tableau 2.1-a
    n'a pas encore.

    Le panorama de 2026 (fiche 5, tableau 1 complémentaire bis), sur le même
    champ — les retraités résidant en France ou à l'étranger —, redonne le
    tableau à l'euro près de 2008 à 2022 et chiffre 2023 et 2024. Il ne prend
    le relais qu'APRÈS la dernière année du tableau : une année n'a jamais
    deux sources. Source d'appoint : quand le tableau aura ces années, elle
    n'aura plus rien à dire (action 178, étape 2, décision du propriétaire du
    3 novembre 2026).

    Clé (annee, indicateur).
    """
    panorama = _serie_panorama("pensions_moyennes")
    try:
        derniere = max(int(annee) for annee, _ in source_pensions_brutes_nettes())
    except SourceAbsente:
        derniere = DERNIERE_ANNEE_PENSIONS_BRUTES_NETTES_DREES
    return {(annee, indicateur): valeur for annee, valeurs in panorama.items()
            if int(annee) > derniere for indicateur, valeur in valeurs.items()}


def source_cumul_emploi_retraite() -> dict[tuple, float]:
    """Les retraités qui cumulent une activité et leur retraite, 2014 à 2024.

    Le panorama de 2026, fiche 22, tableau 1 : leur nombre, en milliers, leur
    part parmi les retraités et celle des femmes. La DREES les calcule sur
    l'enquête Emploi de l'INSEE : un SONDAGE, d'où le niveau ``haute``, comme
    l'âge de départ par catégorie. Le code exclut le cumul ; ces effectifs
    serviront la décision que le propriétaire en prendra (action 178, étape 2).

    Clé (annee, dispositif, regime, indicateur).
    """
    return {(annee, "cumul", "tous_regimes", indicateur): valeur
            for annee, grandeurs in _panorama_2026()["cumul"].items()
            for indicateur, valeur in grandeurs.items()}


def source_retraite_progressive() -> dict[tuple, float]:
    """Les bénéficiaires de la retraite progressive, par régime.

    Le panorama de 2026, fiche 22, tableau 2, de l'EACR : leur nombre en
    2015, 2023 et 2024 et, pour 2024, les femmes, les hommes, la part des
    femmes, la part parmi les retraités de 60 à 69 ans et l'âge moyen. Le
    code exclut la retraite progressive, comme le cumul.

    Clé (annee, dispositif, regime, indicateur).
    """
    return {(annee, "retraite_progressive", regime, indicateur): valeur
            for regime, annees in _panorama_2026()["retraite_progressive"].items()
            for annee, grandeurs in annees.items()
            for indicateur, valeur in grandeurs.items()}


def source_pensions_invalidite() -> dict[tuple, float]:
    """Les pensions d'invalidité de droit direct, du panorama de 2026.

    Fiche 25, de l'EACR : les bénéficiaires depuis 2015 et leur pension
    moyenne en euros constants de 2024 (graphique 1) ; fin 2024, par régime,
    leur nombre, leur âge moyen, la part des femmes (tableau 1), les nouveaux
    de l'année (tableau 2), la pension mensuelle brute (tableau 3) et la
    dépense annualisée (tableau 4). Le dépôt ne lisait que les têtes du
    31 décembre 2022, caisse par caisse (``pensionnes_de_2022.json``).

    Clé (annee, regime, indicateur).
    """
    return {(annee, regime, indicateur): valeur
            for annee, regimes in _panorama_2026()["invalidite"].items()
            for regime, grandeurs in regimes.items()
            for indicateur, valeur in grandeurs.items()}


def source_retraite_progressive_cnav() -> dict[tuple, float]:
    """La retraite progressive au régime général depuis 1989.

    Le panorama de 2026, fiche 22, graphique 1 : les assurés en retraite
    progressive, chaque année depuis 1989, que la DREES reprend du recueil
    statistique de la Cnav — une transcription, d'où le niveau ``haute``.
    Source d'APPOINT : les trois années du tableau 2, de l'EACR, gardent leur
    source, que le graphique redonne à l'unité près (action 178, étape 6).

    Clé (annee, dispositif, regime, indicateur).
    """
    eacr = _panorama_2026()["retraite_progressive"].get("regime_general", {})
    return {(annee, "retraite_progressive", "regime_general", "beneficiaires"): effectif
            for annee, effectif in _serie_panorama("retraite_progressive_cnav").items()
            if annee not in eacr}


def source_pensions_invalidite_age() -> dict[tuple, float]:
    """Les pensions d'invalidité de droit direct, par âge et par sexe.

    Le panorama de 2026, fiche 25, de l'EACR : le graphique 2, l'ensemble des
    bénéficiaires de fin 2024 par âge, de 20 à 70 ans ; son complément, les
    femmes et les hommes, de 2014 à 2024. Des personnes, arrondies à la
    dizaine (action 178, étape 6).

    Clé (annee, sexe, age).
    """
    return {(annee, sexe, age): effectif
            for annee, sexes in _serie_panorama("invalidite_par_age").items()
            for sexe, ages in sexes.items()
            for age, effectif in ages.items()}


def source_minimum_vieillesse_regimes() -> dict[tuple, float]:
    """Les allocataires du minimum vieillesse par régime de versement.

    Le panorama de 2026, fiche 27, tableau 1, fin 2024 : l'ASV, l'Aspa, leur
    somme, les allocations de premier étage et l'allocation supplémentaire
    d'invalidité, par régime, et par territoire au régime général, à la MSA
    des non-salariés et au total ; l'enquête de la DREES sur les allocations
    du minimum vieillesse, avec la Caisse des dépôts et le FSV (action 178,
    étape 6).

    Clé (annee, regime, territoire, allocation).
    """
    return {(annee, regime, territoire, allocation): effectif
            for annee, regimes in _serie_panorama("minimum_vieillesse_regimes").items()
            for regime, territoires in regimes.items()
            for territoire, allocations in territoires.items()
            for allocation, effectif in allocations.items()}


def source_minimum_vieillesse_effectifs() -> dict[tuple, float]:
    """Les allocataires de l'ASV ou de l'Aspa depuis 1960.

    Le panorama de 2026, fiche 27, graphique 1 : leur nombre au 31 décembre,
    en milliers, depuis 1960 ; leur part parmi les 60 ans ou plus depuis 1990,
    parmi les 65 ans ou plus depuis 2009 (action 178, étape 6).

    Clé (annee, indicateur).
    """
    return {(annee, indicateur): valeur
            for annee, grandeurs in _serie_panorama("minimum_vieillesse_effectifs").items()
            for indicateur, valeur in grandeurs.items()}


#: Fiche 23 : ce que l'enquête Emploi mesure du profil des cumulants — un
#: sondage, d'où ``haute`` —, et ce que l'EACR, l'EIC et l'EIR comptent.
CHAMPS_CUMUL_ENQUETE_EMPLOI = frozenset({"age", "csp", "temps_travail"})


def _profil_cumul(enquete_emploi: bool) -> dict[tuple, float]:
    return {tuple(cle): valeur for *cle, valeur in _serie_panorama("cumul_profil")
            if (cle[1] in CHAMPS_CUMUL_ENQUETE_EMPLOI) == enquete_emploi}


def source_cumul_profil_enquete_emploi() -> dict[tuple, float]:
    """Le profil des cumulants, de l'enquête Emploi de l'INSEE.

    Le panorama de 2026, fiche 23 : leurs tranches d'âge de 2014 à 2024,
    France hors Mayotte (le complément du tableau 1), leurs catégories et
    leur temps de travail en 2024 (tableaux 2 et 3), par sexe (action 178,
    étape 6).

    Clé (annee, champ, regime, modalite, sexe, indicateur).
    """
    return _profil_cumul(True)


def source_cumul_profil_regimes() -> dict[tuple, float]:
    """Le cumul dans un même régime, et celui de la génération 1950.

    Le panorama de 2026, fiche 23 : les cumulants de quatre caisses, de l'EACR
    (tableau 4), leur part par âge (graphique 1), et la part des retraités nés
    en 1950 qui ont cumulé avant 67 ans, par régime de retraite et d'emploi
    (tableaux 5 et 6, l'EIC et l'EIR) (action 178, étape 6).

    Clé (annee, champ, regime, modalite, sexe, indicateur).
    """
    return _profil_cumul(False)


def _rapport_emploi_retraites(emploi: bool) -> dict[tuple, float]:
    return {(annee, indicateur): valeur
            for annee, grandeurs in _serie_panorama("rapport_emploi_retraites").items()
            for indicateur, valeur in grandeurs.items()
            if (indicateur == "emploi_interieur_milliers") == emploi}


def source_rapport_emploi_retraites() -> dict[tuple, float]:
    """Les retraités de droit direct, de 2004 à 2024, que la DREES compte.

    Le panorama de 2026, fiche 1, graphique 1 : ceux qui résident en France
    ou à l'étranger, puis en France seulement, en milliers (action 178,
    étape 6). Clé (annee, indicateur).
    """
    return _rapport_emploi_retraites(False)


def source_rapport_emploi_retraites_emploi() -> dict[tuple, float]:
    """L'emploi intérieur de 2004 à 2024, que la DREES reprend des comptes
    nationaux de l'INSEE pour le rapporter aux retraités : une transcription,
    d'où ``haute`` (fiche 1, graphique 1). Clé (annee, indicateur)."""
    return _rapport_emploi_retraites(True)


def _generations_panorama(ancetre: bool) -> dict[tuple, float]:
    """Les séries par génération ; la part des polypensionnés des générations
    nées après 1953 est estimée par le modèle Ancetre, non comptée dans l'EIR."""
    return {tuple(cle): valeur for *cle, valeur in _serie_panorama("retraites_generations")
            if (cle[1] == "polypension" and int(cle[0]) > 1953) == ancetre}


def source_retraites_generations() -> dict[tuple, float]:
    """Les retraités par génération, de l'EIR de 2020 et de l'EACR.

    Le panorama de 2026 : la part des polypensionnés (fiche 1, graphique 3),
    l'âge de la première liquidation (fiche 16, tableau 1 et graphique 5) et
    de la liquidation dans le régime principal (tableau 2), le taux de
    liquidation et le motif du taux plein (fiche 17, graphiques 1 et 3), la
    décote et la surcote par régime (graphiques 4 et 5) (action 178, étape 6).

    Clé (generation, champ, regime, modalite, sexe, indicateur).
    """
    return _generations_panorama(False)


def source_retraites_generations_ancetre() -> dict[tuple, float]:
    """La part des polypensionnés des générations 1954 à 1957, que la DREES
    estime par son modèle Ancetre (fiche 1, graphique 3) : ``haute``.

    Clé (generation, champ, regime, modalite, sexe, indicateur).
    """
    return _generations_panorama(True)


def source_reversion_beneficiaires() -> dict[tuple, float]:
    """Les bénéficiaires d'une réversion, du panorama de 2026, fiche 3.

    Le graphique 2 : la part des femmes de 60 ans ou plus résidant en France
    qui touchent une réversion, avec ou sans droit direct, de 2004 à 2024 ;
    le graphique 4 : la part des personnes vivantes fin 2020 qui en ont
    touché une, par groupe de générations et par âge (action 178, étape 6).

    Clé (champ, periode, modalite).
    """
    return {(champ, periode, modalite): valeur
            for champ, periode, modalite, _, valeur in _serie_panorama("reversion")}


def source_durees_validees_actifs() -> dict[tuple, float]:
    """Les durées validées par les actifs, de l'EIC de 2021, et de 2013 pour
    la génération 1942 : le panorama de 2026, fiche 12, graphiques 1 à 5
    (action 178, étape 3).

    Clé (generation, champ, groupe, modalite, sexe, indicateur).
    """
    return {tuple(cle): valeur for *cle, valeur in _serie_panorama("durees_validees")}


def source_fins_de_carriere() -> dict[tuple, float]:
    """La situation des assurés en fin de carrière, de l'EIC de 2021, et de
    2013 pour la génération 1942 : le panorama de 2026, fiche 21, graphiques
    1 et 2, tableaux 1 à 3 (action 178, étape 3).

    Clé (generation, champ, groupe, modalite, sexe, indicateur).
    """
    return {tuple(cle): valeur for *cle, valeur in _serie_panorama("fins_de_carriere")}


def source_age_depart_csp() -> dict[tuple, float]:
    """L'âge conjoncturel de départ, par catégorie socioprofessionnelle.

    Le grain en dessous du tous régimes. Celui-là ne juge que la somme des
    treize cas types ; celui-ci dit lequel part de travers. La clé est le
    NUMÉRO du groupe dans la nomenclature de l'INSEE, non son libellé, qui se
    réécrit d'une édition à l'autre.

    Le niveau accordé est ``haute`` et non ``certifiee`` : la DREES produit
    bien ce chiffre, mais d'un SONDAGE — l'enquête Emploi —, et elle avertit
    elle-même que ses indicateurs par catégorie sont bruités et se lisent en
    moyenne pluriannuelle. Une valeur d'une année ne soutient pas ce que
    ``certifiee`` promet ailleurs dans le dépôt.
    """
    charge = _lire_json(
        "drees_age_depart_csp.json",
        "scripts/fetch/drees_age_depart_csp.py",
    )
    return {
        (annee, groupe): age
        for groupe, serie in charge["valeurs"].items()
        for annee, age in serie.items()
    }


def source_esperances() -> dict[tuple, float]:
    """Espérances de vie : e0 et e60 par l'INSEE, e65 par l'OCDE.

    L'INSEE publie e0, e1, e20, e40 et e60 depuis 1946, **jamais e65** — dont la
    calibration a pourtant besoin pour fixer la pente de la force de mortalité.
    C'est la seule raison pour laquelle une donnée française transite ici par
    l'OCDE, qui la publie depuis 1960 et la tient de l'INSEE. Eurostat la publie
    aussi mais seulement depuis 1986 : elle sert de contrôle croisé.
    """
    valeurs: dict[tuple, float] = {}
    for mesure in ("e0", "e60"):
        for sexe in ("H", "F"):
            for periode, valeur in _observations(f"{mesure}_{sexe}").items():
                valeurs[(periode, sexe, mesure)] = valeur

    ocde = _serie_json("oecd_esperance_vie.json", "scripts/fetch/oecd_esperance_vie.py")
    for cle, valeur in ocde.items():
        annee, sexe, mesure = cle.split("|")
        if mesure == "e65":
            valeurs[(annee, sexe, mesure)] = valeur
    return dict(sorted(valeurs.items()))


def source_esperance_65_derivee() -> dict[tuple, float]:
    """Espérance de vie à 65 ans d'avant 1960, dérivée des quotients observés.

    L'OCDE ne remonte pas plus haut, et l'INSEE ne publie jamais e65 : ces
    années restaient saisies depuis les tables TD/TV, et les années qu'aucune
    saisie ne couvrait — 1947 à 1949, 1951 à 1959 — étaient simplement
    interpolées. Or le dépôt a mieux depuis qu'il porte les tables de Vallin et
    Meslé : **les quotients du moment eux-mêmes**, certifiés, de 1899 à 1985 et
    jusqu'à 104 ans. Une espérance de vie n'est rien d'autre que leur somme
    cumulée ; il n'y avait donc plus de raison de la saisir.

    La méthode se contrôle d'elle-même : appliquée à e60, que l'INSEE publie et
    que le dépôt certifie, elle retrouve la valeur publiée à moins d'un dixième
    d'année sur toute la période. Appliquée à e65 après 1960, elle retrouve
    l'OCDE dans la même marge. C'est ce double recoupement, et non la formule,
    qui autorise à s'en servir là où personne ne publie.

    Niveau ``haute`` et non ``certifiee`` : la valeur est calculée, non
    confrontée à une publication. Elle est en revanche RECALCULÉE à chaque
    exécution depuis un fichier certifié, ce qu'aucune saisie ne peut offrir.
    """
    chemin = REFERENCE / "mortalite" / "quotients_periode.csv"
    if not chemin.exists():
        raise SourceAbsente(f"{chemin} absent (lancer scripts/fetch/ined_vallin_mesle.py)")

    quotients: dict[tuple[int, str], dict[int, float]] = {}
    for ligne in charger_csv(chemin):
        quotients.setdefault(
            (int(ligne["annee"]), ligne["sexe"]), {}
        )[int(ligne["age"])] = float(ligne["qx"])

    valeurs: dict[tuple, float] = {}
    for (annee, sexe), table in quotients.items():
        if not (PREMIERE_ANNEE_ESPERANCE <= annee < PREMIERE_ANNEE_OCDE):
            continue
        if AGE_TERMINAL_MINIMAL not in table:
            # Une table tronquée trop bas rendrait une espérance trop courte.
            continue
        total, survie, age = 0.0, 1.0, 65
        while age in table:
            survie *= 1.0 - table[age]
            total += survie
            age += 1
        valeurs[(str(annee), sexe, "e65")] = round(total + 0.5, 2)
    return dict(sorted(valeurs.items()))


def source_quotients() -> dict[tuple, float]:
    """Quotients de mortalité par âge — les vraies tables du moment.

    Leur présence dispense le modèle de sa calibration paramétrique aux âges
    couverts. Ils vont jusqu'à 98 ans, le dernier âge dont les décès et les
    populations d'Eurostat tirent un carré : au-delà, la loi de
    Gompertz-Makeham reprend la main, raccordée à leur dernier quotient. Ils
    s'arrêtaient aux cases de la table d'Eurostat, à 84 puis 94 ans selon les
    millésimes, jusqu'au 18 octobre 2026 (action 138, étape 7).

    Ils ne sont plus la table d'Eurostat telle quelle depuis le 10 octobre 2026
    (action 138, étape 7) : le récupérateur les refait des décès par année de
    naissance et des populations au 1er janvier, génération par génération,
    comme l'INSEE, puis les convertit à l'âge exact comme les quotients
    projetés. La table d'Eurostat suppose que chaque génération passe une
    demi-année dans chaque carré de Lexis, ce qui est faux aux générations
    nées pendant les deux guerres : la génération 1941 y gagnait 0,3 an
    d'espérance de vie à 60 ans. Niveau ``certifiee`` : les décès et les
    populations sont ceux du producteur, et les quotients par âge atteint
    qu'on en tire retrouvent ceux que l'INSEE publie, à l'arrondi près, ce que
    le récupérateur contrôle à chaque exécution.
    """
    serie = _serie_json("eurostat_quotients.json", "scripts/fetch/eurostat_mortalite.py")
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(serie.items(),
                                  key=lambda kv: (int(kv[0].split("|")[0]),
                                                  kv[0].split("|")[1],
                                                  int(kv[0].split("|")[2])))
    }


def source_esperances_projetees() -> dict[tuple, float]:
    """Espérances de vie d'APRÈS 2025, publiées par l'INSEE avec ses quotients
    projetés.

    Ces années étaient saisies à la main aux seules années rondes, depuis un
    exercice de projection périmé, jusqu'à une année — 2080 — qui dépassait
    l'horizon de la source dont elle se réclamait ; au-delà, la série était
    gelée, ce qui revenait à supposer l'espérance de vie arrêtée vingt ans avant
    la fin de la projection.

    Les projections de population 2026 de l'INSEE publient les quotients de
    mortalité par âge et par année jusqu'en 2125, et sous chaque table e0, e60
    et e65 année par année. Jusqu'au 7 octobre 2026, le dépôt DÉRIVAIT ces
    espérances des quotients, les croyant inédites à 65 ans ; la somme des
    survies d'une table par âge atteint les sous-estimait de 0,12 an au plus.
    Elles sont désormais reprises telles que l'INSEE les publie. Plus
    d'interpolation entre années rondes, plus d'extrapolation muette, plus de
    gel — la projection du modèle s'arrête en 2100, la source va vingt-cinq ans
    plus loin.

    Niveau ``projetee``, qui vaut ``estimee`` dans le modèle : la valeur vient
    du producteur, mais elle décrit un avenir. Une projection ne se fait jamais
    passer pour une observation, fût-elle publiée par l'INSEE.
    """
    serie = _serie_json("insee_projections_mortalite.json",
                        "scripts/fetch/insee_projections_mortalite.py")
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(serie.items(),
                                  key=lambda kv: (int(kv[0].split("|")[0]),
                                                  kv[0].split("|")[1],
                                                  kv[0].split("|")[2]))
    }


def source_quotients_projetes() -> dict[tuple, float]:
    """Quotients de mortalité par âge des années PROJETÉES, 2026-2125.

    L'hypothèse centrale des projections de population 2026 de l'INSEE, que le
    modèle lit âge par âge depuis le 7 octobre 2026 au lieu de la loi de
    Gompertz-Makeham qu'il calait sur e60 et e65 (action 138, étape 7). Calée
    sur deux espérances, la loi rendait bien la durée de service à 60 et 65
    ans, mais pas la forme de la mortalité : elle faisait vivre les très vieux
    trop longtemps, jusqu'à un an d'espérance de trop à 85 ans.

    L'INSEE indexe ses quotients par âge atteint dans l'année ; le récupérateur
    les convertit en quotients d'âge exact, ceux que le modèle lit, et contrôle
    la conversion contre les espérances que l'INSEE publie. Niveau
    ``projetee`` : la valeur vient du producteur, mais elle décrit un avenir.
    """
    serie = _serie_json("insee_quotients_projetes.json",
                        "scripts/fetch/insee_projections_mortalite.py")
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(serie.items(),
                                  key=lambda kv: (int(kv[0].split("|")[0]),
                                                  kv[0].split("|")[1],
                                                  int(kv[0].split("|")[2])))
    }


def source_quotients_projetes_variante(hypothese: str) -> Callable[[], dict[tuple, float]]:
    """Quotients par âge des années projetées sous l'hypothèse d'espérance de
    vie ``basse`` ou ``haute`` des projections de population 2026 de l'INSEE.

    Les mêmes feuilles que la centrale, lues et converties de même, et
    contrôlées de même contre les espérances que l'INSEE publie sous chacune.
    Elles encadrent la centrale de trois ans d'espérance de vie à la
    naissance en 2070 ; le diviseur les lit en variante
    (``Parametres.hypothese_esperance_vie``, action 138, étape 7), et la page
    Coût avec la pyramide de la même hypothèse.
    """
    def source() -> dict[tuple, float]:
        serie = _serie_json("insee_quotients_projetes_variantes.json",
                            "scripts/fetch/insee_projections_mortalite.py")
        lues = [cle.split("|") for cle in serie if cle.startswith(f"{hypothese}|")]
        return {
            tuple(cle[1:]): serie["|".join(cle)]
            for cle in sorted(lues, key=lambda c: (int(c[1]), c[2], int(c[3])))
        }
    return source


def source_esperances_projetees_variantes() -> dict[tuple, float]:
    """Espérances de vie à la naissance, à 60 et à 65 ans publiées par l'INSEE
    sous les tables des hypothèses d'espérance de vie basse et haute.

    Aucun calcul ne les lit : la loi de Gompertz-Makeham, la seule qui se cale
    sur des espérances, ne sert plus à aucune année projetée. Elles sont la
    mesure contre laquelle la table de chaque variante se contrôle, à
    l'exécution du récupérateur comme dans ``tests/test_donnees.py``.
    """
    serie = _serie_json("insee_projections_mortalite_variantes.json",
                        "scripts/fetch/insee_projections_mortalite.py")
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(serie.items(),
                                  key=lambda kv: (kv[0].split("|")[0],
                                                  int(kv[0].split("|")[1]),
                                                  kv[0].split("|")[2],
                                                  kv[0].split("|")[3]))
    }


def source_quotients_anciens() -> dict[tuple, float]:
    """Quotients de mortalité par âge d'AVANT 1986, reconstitués par l'INED.

    Eurostat ne publie rien avant 1986, et `docs/limites.md` tenait la Human
    Mortality Database pour la seule à remonter plus haut — donc hors d'atteinte
    d'un script, puisqu'elle exige une inscription. Elle n'est pas la seule :
    les tables de Vallin et Meslé, publiées par l'INED, couvrent 1806-1997 par
    année d'âge jusqu'à 104 ans, et l'INED en sert librement le fichier.

    Les deux sources se recouvrent de 1986 à 1997 et concordent à un demi-point
    de pourcentage près ; le dépôt reprend l'INED jusqu'en 1985 et laisse à
    Eurostat, producteur de la donnée observée, tout ce qu'il publie.

    S'y ajoutent, de 1986 à 1997, les seuls âges de 99 à 104 ans : les décès et
    les populations d'Eurostat s'arrêtent à 99 ans atteints, d'où ses quotients
    jusqu'à 98 ans, et ses classes ouvertes n'en sont pas des quotients. Ce
    n'est donc pas un panachage — c'est une source là où l'autre se tait. Ces
    144 valeurs ne déplacent presque aucune simulation ; elles servent à
    AUDITER la loi paramétrique qui prend le relais au-delà du dernier âge
    observé, et `tests/test_donnees.py` fige l'écart qu'elles révèlent. Le
    complément commençait à 95 ans jusqu'au 18 octobre 2026 (action 138,
    étape 7) : un fichier brut d'avant porte encore 95 à 98 ans, qu'Eurostat
    couvre désormais, et qu'on écarte.
    """
    sys.path.insert(0, str(RACINE / "scripts" / "fetch"))
    from ined_vallin_mesle import (  # noqa: PLC0415
        PREMIER_AGE_COMPLEMENT, PREMIERE_ANNEE_GRANDS_AGES)

    serie = _serie_json("ined_vallin_mesle.json", "scripts/fetch/ined_vallin_mesle.py")
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(serie.items(),
                                  key=lambda kv: (int(kv[0].split("|")[0]),
                                                  kv[0].split("|")[1],
                                                  int(kv[0].split("|")[2])))
        if (int(cle.split("|")[0]) < PREMIERE_ANNEE_GRANDS_AGES
            or int(cle.split("|")[2]) >= PREMIER_AGE_COMPLEMENT)
    }


def _charge_points() -> dict:
    chemin = BRUT / "openfisca_points.json"
    if not chemin.exists():
        raise SourceAbsente(f"{chemin} absent (lancer scripts/fetch/openfisca_points.py)")
    return json.loads(chemin.read_text(encoding="utf-8"))


def _cles_points(cle_json: str, substituees: bool) -> dict[tuple, float]:
    charge = _charge_points()
    a_part = set(charge.get("cles_substituees", []))
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(charge[cle_json].items())
        if (cle in a_part) is substituees
    }


def source_valeurs_point_ircantec() -> dict[tuple, float]:
    """Barèmes de l'Ircantec publiés par la Caisse des dépôts, qui la gère.

    Producteur de la donnée, donc seule source de ce fichier qui puisse être
    certifiée. Elle couvre 1971-2021 ; la suite vient de la page du régime
    (:func:`source_valeurs_point_ircantec_publiees`), ce qui précède reste
    transcrit d'OpenFisca.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("cdc_ircantec.json", "scripts/fetch/cdc_ircantec.py").items()
        )
    }


#: Valeur du point, salaire de référence et pourcentage d'appel de l'Ircantec
#: au-delà de la série de la Caisse des dépôts, lus sur la page « Valeur du
#: point » de l'Ircantec (https://www.ircantec.retraites.fr/retraite/valeur-point)
#: et dans ses paramètres annuels, le 23 septembre 2026. Même convention que la
#: Caisse des dépôts : la valeur en vigueur en FIN d'année — 0,47887 € en 2017,
#: fixée au 1er octobre 2017 —, soit pour 2022 celle du 1er juillet, 0,51211 €,
#: et non celle du 1er janvier, 0,49241 €, qu'OpenFisca transcrivait. Les points
#: de l'IGRANTE et de l'IPACTE sont servis à la valeur de l'Ircantec. Le
#: pourcentage d'appel de 2026 est le rapport du taux de cotisation appelé au
#: taux contractuel de la tranche A, 7,11 % / 5,60 %, et non les 127 % que le
#: jaune pensions annexé au PLF 2027 dit « fixé » au 1er janvier 2026 (page 79,
#: note 82) : c'est un écart déclaré (action 159, étape 3). Les taux appelés
#: sont arrondis au centième — 2,24 % × 1,27 donne 2,8448 %, appelés 2,84 % —,
#: et la caisse compte les points sur le taux contractuel. Le rapport rend donc
#: exactement les points de la tranche A, que 1,27 diminuerait de 0,03 % ;
#: ceux de la tranche B, dont le rapport propre vaut 19,81 / 15,60, sont
#: surestimés de 0,02 %.
VALEURS_POINT_IRCANTEC_PUBLIEES = {
    2022: {"valeur_service": 0.51211},
    2023: {"valeur_service": 0.51621, "salaire_reference": 5.329, "taux_appel": 1.25},
    2024: {"valeur_service": 0.54357, "salaire_reference": 5.611, "taux_appel": 1.25},
    2025: {"valeur_service": 0.55553, "salaire_reference": 5.735, "taux_appel": 1.25},
    2026: {"valeur_service": 0.56053, "salaire_reference": 5.787,
           "taux_appel": round(7.11 / 5.60, 6)},
}


def source_valeurs_point_ircantec_publiees() -> dict[tuple, float]:
    """Les barèmes de l'Ircantec depuis 2022, là où la Caisse des dépôts
    s'arrête : saisis depuis la page du régime, voir
    :data:`VALEURS_POINT_IRCANTEC_PUBLIEES`.

    La table s'arrêtait à la valeur de janvier 2022, et le rendement moyen de
    2009 à 2021 prolongeait tout le reste.
    """
    valeurs: dict[tuple, float] = {}
    for annee, mesures in VALEURS_POINT_IRCANTEC_PUBLIEES.items():
        for mesure, valeur in mesures.items():
            valeurs[("ircantec", str(annee), mesure)] = valeur
        for predecesseur in ("igrante", "ipacte"):
            valeurs[(predecesseur, str(annee), "valeur_service")] = (
                mesures["valeur_service"])
    return dict(sorted(valeurs.items()))


#: Cotisation forfaitaire ANNUELLE de la garantie minimale de points de
#: l'Agirc, salarié et employeur ensemble, taux d'appel compris : ce que payait
#: le cadre dont la tranche B n'atteignait pas ce forfait. Transcrite le
#: 2 octobre 2026 du barème IPP qu'OpenFisca-France reprend
#: (`prelevements_sociaux/regimes_complementaires_retraite_secteur_prive/gmp/
#: cotisation_forfaitaire_annuelle`, `gmp_cot_f_a`), qui cite les circulaires
#: Agirc de 2005 à 2017 et, avant 2005, les barèmes de la fédération. En francs
#: jusqu'en 2001. 2015 n'a pas de ligne : le forfait de 2014 y restait en
#: vigueur, le salaire de référence ayant été gelé.
COTISATION_GMP_FRANCS = {
    1989: 2843.0, 1990: 3068.0, 1991: 3196.1, 1992: 3276.9, 1993: 3307.3,
    1994: 3364.6, 1995: 3612.6, 1996: 3605.4, 1997: 3339.0, 1998: 3465.0,
    1999: 3703.5, 2000: 3958.5, 2001: 4018.5,
}
COTISATION_GMP_EUROS = {
    2002: 622.50, 2003: 633.00, 2004: 648.00, 2005: 663.96, 2006: 682.00,
    2007: 707.00, 2008: 731.00, 2009: 744.00, 2010: 753.72, 2011: 770.28,
    2012: 787.68, 2013: 795.12, 2014: 796.08, 2016: 816.84, 2017: 844.56,
    2018: 872.52,
}


def source_valeurs_point_gmp() -> dict[tuple, float]:
    """Le forfait de la garantie minimale de points, 1989-2018 : voir
    :data:`COTISATION_GMP_FRANCS`.

    C'est le forfait du taux contractuel de 16 %. Le moteur en tire les
    points de la garantie au prix de l'année — 144 points en 1989 et en 1990
    à ce taux, puis 120 dès 1997 —, au prorata du taux de la période, et le
    compte notionnel ce qui a été versé. Sans lui, le dépôt supposait 120
    points dès 1989, quand l'accord du 8 décembre 1988 en donnait 144 à 16 %
    jusqu'à ce que l'accord du 25 avril 1996 (art. 7) les ramène à 120.
    """
    valeurs = {("agirc", str(annee), "cotisation_garantie"): francs / 6.55957
               for annee, francs in COTISATION_GMP_FRANCS.items()}
    valeurs.update({("agirc", str(annee), "cotisation_garantie"): euros
                    for annee, euros in COTISATION_GMP_EUROS.items()})
    return dict(sorted(valeurs.items()))


def source_valeurs_point_agirc_arrco() -> dict[tuple, float]:
    """Barèmes publiés par la fédération Agirc-Arrco, qui les fixe.

    Producteur de la donnée, donc seule source de ces lignes qui puisse être
    certifiée. Sa compilation porte le régime unifié depuis 2019, mais aussi les
    tables d'avant la fusion — l'Agirc de 1947 à 2018, l'Arrco de 1999 à 2018 et
    l'UNIRS de 1961 à 1998, la caisse dont le barème tient lieu de point Arrco
    avant l'unification. Ces 260 valeurs venaient d'OpenFisca ; elles viennent
    désormais de qui les a décidées, et la transcription les rendait juste, à
    cinq centièmes de millime près.

    La valeur d'achat y va un an plus loin que la valeur de service : la
    fédération la publie par année civile, quand la valeur de service dépend de
    la décision de novembre. Le récupérateur n'invente pas celle qui manque.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("agirc_arrco_valeurs_point.json",
                        "scripts/fetch/agirc_arrco_valeurs_point.py").items()
        )
    }


def source_valeurs_point_agirc_arrco_en_cours() -> dict[tuple, float]:
    """Valeur de service en vigueur dans l'année en cours, pas encore arrêtée.

    La fédération fixe cette valeur au 1er novembre ; la règle du dépôt retient
    celle du 31 décembre. L'année qui suit la dernière décision a donc une valeur
    OPPOSABLE — celle reconduite depuis le 1er janvier — sans être arrêtée.

    Ne rien écrire n'était pas neutre : faute de barème, le modèle prolongeait la
    dernière valeur par les PRIX, servant 1,46378 € pour 2026 là où la fédération
    publie un gel à 1,4386 € jusqu'au 1er novembre 2026. Entre inventer une
    décision et reconduire celle qui est en vigueur, la seconde a une source —
    d'où un niveau en retrait, et non une absence.

    Source d'appoint : de la parution de la compilation de novembre au
    31 décembre, l'année a sa décision, que la fédération certifie, et la
    suivante n'a pas commencé — rien à reconduire.
    """
    charge = _lire_json("agirc_arrco_valeurs_point.json",
                        "scripts/fetch/agirc_arrco_valeurs_point.py")
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(charge.get("serie_en_cours", {}).items())
    }


#: Les séries de taux moyens que la page Coût reprend de Trajectoire : le
#: régime et l'assiette de la fiche qu'elles redatent, la colonne de
#: ``paramCotis.csv``, et les années de la fiche. L'UNIRS et l'Arrco se
#: partagent la tranche 1, l'Agirc-Arrco la reprend en 2019 ; sa tranche 2,
#: 17 % au minimum comme en moyenne, n'a rien à redater.
TAUX_MOYENS_TRAJECTOIRE = (
    ("unirs", "tranche_1", "txCotARRCOsalempl_t1", 1957, 1961),
    ("arrco", "tranche_1", "txCotARRCOsalempl_t1", 1961, 2018),
    ("arrco_tranche_2", "tranche_2_arrco", "txCotARRCOsalempl_t2", 1961, 2018),
    ("agirc", "tranche_b", "txCotAGIRCsalempl_TB", 1948, 2018),
    ("agirc", "tranche_c", "txCotAGIRCsalempl_TC", 1991, 2018),
    ("agirc_arrco", "tranche_1", "txCotARRCOsalempl_t1", 2019, 2019),
)


def source_taux_moyens_agirc_arrco() -> dict[tuple, float]:
    """Le taux contractuel MOYEN de l'Agirc-Arrco, tranche par tranche.

    Les fiches portent le taux MINIMAL que l'accord imposait, et les cas types
    du COR le taux moyen des entreprises : 5,42 % au lieu de 4 % sur la
    tranche 1 de l'Arrco jusqu'en 1993, 13,9 % au lieu de 8 % sur la tranche B
    de l'Agirc. La série est celle du modèle Trajectoire de la DREES, qui
    calcule les cas types du COR (``scripts/fetch/drees_taux_moyens.py``) ;
    une transcription de modélisateur, qui ne va donc pas au-delà de ``haute``.

    Une ligne par CHANGEMENT de taux, comme un barème : la première année de
    la fiche, puis chaque année où le taux diffère de la précédente. Le taux
    d'une année est le dernier écrit à cette année ou avant.
    """
    charge = _lire_json("drees_taux_moyens.json", "scripts/fetch/drees_taux_moyens.py")
    valeurs: dict[tuple, float] = {}
    for regime, assiette, colonne, debut, fin in TAUX_MOYENS_TRAJECTOIRE:
        serie = {int(annee): taux for annee, taux in charge["valeurs"][colonne].items()}
        precedent = None
        for annee in range(debut, fin + 1):
            taux = serie.get(annee)
            if taux is None or taux == precedent:
                continue
            valeurs[(regime, assiette, str(annee))] = taux
            precedent = taux
    return dict(sorted(valeurs.items()))


def source_valeurs_point_erafp() -> dict[tuple, float]:
    """Valeurs du point du RAFP, publiées par l'ERAFP qui les fixe.

    Son conseil d'administration arrête chaque année la valeur d'acquisition et
    la valeur de service : c'est le producteur, et la transcription d'OpenFisca
    s'efface devant lui — elle répétait d'ailleurs en 2021 la valeur
    d'acquisition de 2020, ce qui majorait de 0,4 % les points achetés cette
    année-là, et elle s'arrêtait cinq ans avant le tableau publié.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("erafp_valeurs_point.json",
                        "scripts/fetch/erafp_valeurs_point.py").items()
        )
    }


def source_valeurs_point() -> dict[tuple, float]:
    """Salaires de référence, valeurs de service et taux d'appel, par régime.

    Ces trois grandeurs suffisent à reconstituer exactement une pension en
    points : la cotisation d'une année divisée par le salaire de référence et
    par le taux d'appel donne les points acquis, que la valeur de service
    convertit en rente à la liquidation.

    Ce que les producteurs publient eux-mêmes est retiré d'ici — la Caisse des
    dépôts pour l'Ircantec, la fédération pour l'Agirc-Arrco, l'ERAFP pour le
    RAFP : deux contrôles ne doivent pas se disputer les mêmes lignes, et le
    producteur l'emporte sur la transcription. Si l'un de ces fichiers manque,
    OpenFisca reprend sa couverture — au niveau ``haute``, comme il se doit.
    """
    valeurs = _cles_points("serie", substituees=False)
    producteurs: set[tuple] = set()
    for source in (source_valeurs_point_ircantec,
                   source_valeurs_point_ircantec_publiees,
                   source_valeurs_point_agirc_arrco,
                   source_valeurs_point_agirc_arrco_en_cours,
                   source_valeurs_point_erafp):
        try:
            producteurs |= set(source())
        except SourceAbsente:
            continue
    # Et ce que le TEXTE corrige : une valeur saisie depuis l'arrêté (le salaire
    # de référence IPACTE de 1955) prime sur la transcription qui la porte
    # fausse. Sans cette soustraction, les deux contrôles se disputeraient la
    # clé — écart perpétuel, et journal de certification faux d'une ligne.
    producteurs |= set(source_valeurs_point_texte())
    return {cle: valeur for cle, valeur in valeurs.items() if cle not in producteurs}


def source_valeurs_point_substituees() -> dict[tuple, float]:
    """Valeurs de l'UNIRS servant de point Arrco avant l'unification de 1999.

    Publiées, mais pour une autre caisse que celle que le modèle appelle
    « arrco » — d'où un niveau en retrait, que la fédération publie ces valeurs
    ou non. Ce qui est certifié, c'est le barème de l'UNIRS, qui figure sous ce
    nom dans le fichier ; la SUBSTITUTION, elle, est une décision de
    modélisation, et aucune source ne la porte.

    La valeur, en revanche, est celle du producteur dès qu'il la publie : ce
    serait écrire le même franc de deux façons que de laisser la ligne
    ``arrco`` sur l'arrondi d'OpenFisca quand la ligne ``unirs`` porte la
    conversion exacte.
    """
    substituees = _cles_points("serie", substituees=True)
    try:
        producteur = source_valeurs_point_agirc_arrco()
    except SourceAbsente:
        return substituees
    return {
        cle: producteur.get(("unirs", *cle[1:]), valeur)
        for cle, valeur in substituees.items()
    }


def source_valeurs_point_cnbf() -> dict[tuple, float]:
    """Valeurs du point des avocats, dans les barèmes annuels de la CNBF.

    La caisse est le producteur : c'est son propre barème, publié chaque
    janvier. Aucune autre source ne les porte — ni OpenFisca, ni les barèmes
    IPP, ni la législation consolidée, dépouillée deux fois pour s'en assurer.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("cnbf_baremes.json", "scripts/fetch/cnbf_baremes.py").items()
        )
    }


def source_valeurs_point_cnbf_d_avant_2017(niveau: str) -> Callable[[], dict[tuple, float]]:
    """Prix d'acquisition et valeur de service du point de la complémentaire des
    avocats de 1979 à 2016, à un niveau de fiabilité : lus dans les barèmes de
    2015 et 2016 de la caisse (``haute``) ; 2014, que le barème suivant et la
    règle des 2,4 points rendent (``moyenne``) ; déduits des points gratuits de
    1979 et du plafond de la sécurité sociale, ou du rendement d'un mémoire
    d'actuariat (``estimee``)."""
    def source() -> dict[tuple, float]:
        charge = _lire_json("cnbf_points.json", "scripts/fetch/cnbf_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[niveau].items())}
    return source


def source_valeurs_point_carmf() -> dict[tuple, float]:
    """Prix et valeur du point de la complémentaire des médecins, de 1996 à la
    dernière année de « La chronologie des chiffres de la CARMF ».

    La caisse est le producteur. Le prix du point est le dixième de la
    cotisation maximale, qui attribue dix points ; la valeur est celle « à 65
    ans » jusqu'en 2016 et « à 62 ans » depuis 2017.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("carmf_chronologie.json", "scripts/fetch/carmf_chronologie.py").items()
        )
    }


def source_valeurs_point_carmf_saisies() -> dict[tuple, float]:
    """L'année en cours, que la chronologie ne porte pas encore : saisie
    depuis les chiffres clés du site de la caisse, au niveau ``moyenne``."""
    charge = _lire_json("carmf_chronologie.json", "scripts/fetch/carmf_chronologie.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["saisies"].items())}


def source_valeurs_point_cipav_saisies() -> dict[tuple, float]:
    """Prix et valeur du point de la complémentaire de la Cipav, saisis depuis
    les textes et les fiches de la caisse : le prix est la cotisation de la
    classe de référence divisée par ses points (décret n° 79-262, article 2),
    puis le coût d'acquisition ; la valeur de service, en 2009 et depuis 2015."""
    charge = _lire_json("cipav_points.json", "scripts/fetch/cipav_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["saisies"].items())}


def source_valeurs_point_cipav_estimees() -> dict[tuple, float]:
    """Ce que ni un texte ni la caisse ne donnent : la valeur de service de 2000
    à 2008, tirée du rendement que la CNAVPL a tracé, et de 2010 à 2014, lue chez
    des tiers."""
    charge = _lire_json("cipav_points.json", "scripts/fetch/cipav_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["estimees"].items())}


def source_valeurs_point_cavom(niveau: str) -> Callable[[], dict[tuple, float]]:
    """Prix et valeur du point de la complémentaire de la CAVOM. ``textes`` :
    la valeur d'achat que porte depuis 2016 le décret des cotisations de
    l'exercice. ``saisies`` : de 1979 à 2015, la classe spéciale du décret
    divisée par ses points (décret n° 79-265, article 2), et la valeur de
    service que publient la caisse, la CNAVPL ou le COR. ``estimees`` : la
    valeur de service des autres années depuis 2000."""

    def source() -> dict[tuple, float]:
        charge = _lire_json("cavom_points.json", "scripts/fetch/cavom_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[niveau].items())}

    return source


def source_valeurs_point_cavp_saisies() -> dict[tuple, float]:
    """Valeur du trimestre de la complémentaire de la CAVP, en répartition, de
    2008 à 2026 hors 2009-2011 et 2014-2015 : le quart de la valeur de l'année
    validée que publie la caisse, celle des nés depuis 1956, ou celle des nés
    jusqu'en 1952 divisée par 0,96 avant 2018."""
    charge = _lire_json("cavp_points.json", "scripts/fetch/cavp_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["saisies"].items())}


def source_valeurs_point_cavp_estimees() -> dict[tuple, float]:
    """La valeur du trimestre de 2009 à 2011, 2014 et 2015, que rien ne
    donne : interpolée au taux constant entre deux valeurs publiées."""
    charge = _lire_json("cavp_points.json", "scripts/fetch/cavp_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["estimees"].items())}


def source_valeurs_point_carpv_saisies() -> dict[tuple, float]:
    """Prix d'achat et valeur de service du point de la complémentaire de la
    CARPV : le prix de 2001 à 2015, 30 actes ordinaux × l'appel, que publiait
    la caisse ; de 2016 à 2025, le décret annuel ; la valeur de service, de
    1997 à 2026 hors huit années, lue chez la caisse, et 1996 tirée de 1997 et
    de sa variation publiée."""
    charge = _lire_json("carpv_points.json", "scripts/fetch/carpv_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["saisies"].items())}


def source_valeurs_point_carpv_estimees() -> dict[tuple, float]:
    """La valeur de service de 2014, 2018, 2020, 2021 et 2022, que seules des
    pages de tiers donnent."""
    charge = _lire_json("carpv_points.json", "scripts/fetch/carpv_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["estimees"].items())}


def source_valeurs_point_carcdsf_saisies() -> dict[tuple, float]:
    """Prix d'achat et valeur de service du point de la complémentaire de la
    CARCDSF : le prix, forfait du décret annuel divisé par ses points (décret
    n° 50-28, article 2), de 1981 à 2025 hors cinq années, et celui de 2026
    que publie la caisse ; la valeur de
    service publiée par la caisse de 1999 à 2026 hors sept années."""
    charge = _lire_json("carcdsf_points.json", "scripts/fetch/carcdsf_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["saisies"].items())}


def source_valeurs_point_carcdsf_estimees() -> dict[tuple, float]:
    """Le prix présumé d'avant 1981 et interpolé de 1983, 1986 à 1988 et 1991 ;
    la valeur de service d'avant 1999 et des années introuvables."""
    charge = _lire_json("carcdsf_points.json", "scripts/fetch/carcdsf_points.py")
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["estimees"].items())}


def source_valeurs_point_carpimko(niveau: str) -> Callable[[], dict[tuple, float]]:
    """Prix d'achat et valeur de service du point de la complémentaire de la
    CARPIMKO, à un niveau de fiabilité : le forfait des décrets annuels divisé
    par ses points et la valeur que publient la caisse et la CNAVPL
    (``haute``) ; le coût de 2026, lu sur la calculette, et la valeur de 2000,
    déduite du rendement imprimé (``moyenne``) ; ce qui est ramené sur les
    prix, interpolé ou lu sur un graphique (``estimee``)."""
    def source() -> dict[tuple, float]:
        charge = _lire_json("carpimko_points.json", "scripts/fetch/carpimko_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[niveau].items())}
    return source


def source_valeurs_point_cafat(niveau: str) -> Callable[[], dict[tuple, float]]:
    """Prix d'achat et valeur de service du point de la CAFAT, à un niveau de
    fiabilité : les fiches des paramètres de la caisse, l'annexe de la chambre
    des comptes et le guide du CLEISS (``haute``) ; ce qu'un arrêté ou un rapport
    laisse déduire (``moyenne``) ; entre deux valeurs connues, et le prix d'avant
    2015, les prix à la consommation et les rendements lus (``estimee``)."""
    def source() -> dict[tuple, float]:
        charge = _lire_json("cafat_points.json", "scripts/fetch/cafat_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[niveau].items())}
    return source


def source_valeurs_point_cavec(niveau: str) -> Callable[[], dict[tuple, float]]:
    """Prix d'achat et valeur de service du point de la complémentaire de la
    CAVEC, à un niveau de fiabilité : la première classe du décret de l'exercice
    divisée par ses points, et la valeur que publient la caisse, la CNAVPL ou le
    COR (``saisies``) ; la classe ramenée au plafond, la valeur lue sur un
    graphique, chez un tiers ou interpolée (``estimees``)."""
    def source() -> dict[tuple, float]:
        charge = _lire_json("cavec_points.json", "scripts/fetch/cavec_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[niveau].items())}
    return source


def source_valeurs_point_cavamac(niveau: str) -> Callable[[], dict[tuple, float]]:
    """Prix d'achat et valeur de service du point de la complémentaire de la
    CAVAMAC, à un niveau de fiabilité : ce que publient la caisse, la CNAVPL ou
    le COR (``saisies``) ; ce qui se tire d'un graphique, du rendement de 5,04 %
    ou des prix (``estimees``)."""
    def source() -> dict[tuple, float]:
        charge = _lire_json("cavamac_points.json", "scripts/fetch/cavamac_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[niveau].items())}
    return source


def source_valeurs_point_ircec(niveau: str) -> Callable[[], dict[tuple, float]]:
    """Prix d'achat et valeur de service du point du RAAP, du RACD et du RACL,
    les complémentaires des artistes-auteurs, à un niveau de fiabilité : ce que
    publient l'IRCEC et les décrets (``publiees``) ; ce que d'autres rapportent
    d'elle (``relayees``) ; ce qui se tire d'un rendement publié, de la classe
    d'office du décret ou des prix (``estimees``)."""
    def source() -> dict[tuple, float]:
        charge = _lire_json("ircec_points.json", "scripts/fetch/ircec_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[niveau].items())}
    return source


def source_valeurs_point_cprn(section: str, niveau: str) -> Callable[[], dict[tuple, float]]:
    """Le point d'une section de la complémentaire des notaires, à un niveau de
    fiabilité (action 193) : la valeur de service du point B, le prix d'achat et
    la valeur de service du point C, lus chez la caisse (``certifiee``), dans le
    rapport de l'IGAS (``haute``), déduits ou lus sur une courbe
    (``estimee``)."""
    def source() -> dict[tuple, float]:
        charge = _lire_json("cprn_points.json", "scripts/fetch/cprn_points.py")
        return {tuple(cle.split("|")): valeur
                for cle, valeur in sorted(charge[section][niveau].items())}
    return source


def source_valeurs_point_cnavpl() -> dict[tuple, float]:
    """Taux des deux tranches des professions libérales, dans les recueils CNAVPL.

    La caisse est le producteur, et la seule à publier ce nombre : le décret
    annuel ne fixe qu'un coefficient de revalorisation, jamais le montant.

    La VALEUR DE SERVICE que le recueil imprime n'est pas reprise ici : il la
    date du 1er janvier, quand ``valeurs_point.csv`` porte la valeur en vigueur
    au 31 décembre, et les deux diffèrent en 2022 — 0,5795 € au 1er janvier,
    0,6027 € depuis le 1er juillet. Elle se certifie par
    :func:`source_valeurs_service_cnavpl`, qui lit la série datée et contrôle
    qu'elle rend, au 1er janvier, ce que chaque recueil imprime.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("cnavpl_recueils.json", "scripts/fetch/cnavpl_recueils.py").items()
        )
        if not cle.endswith("|valeur_service")
    }


def source_valeurs_service_cnavpl() -> dict[tuple, float]:
    """Valeur de service du point des libéraux depuis 2004, datée par la CNAVPL.

    La page « Cotiser pour sa retraite » de la caisse porte la série entière,
    chaque valeur avec sa date d'effet ; le récupérateur en tire la valeur en
    vigueur au 31 décembre de chaque année, après l'avoir confrontée à
    D. 643-1 pour 2004 et 2005 et aux recueils statistiques depuis 2021.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("cnavpl_valeur_service.json",
                        "scripts/fetch/cnavpl_valeur_service.py").items()
        )
    }


def source_valeurs_point_independants() -> dict[tuple, float]:
    """Prix et valeur du point des complémentaires artisans et commerçants.

    Ces deux régimes — le complémentaire des artisans de 1979 à 2012, le
    Nouveau régime des indépendants des commerçants de 2004 à 2012 — sont
    déclarés EN POINTS par leurs fiches, et n'avaient aucune valeur de point :
    le moteur retombait sur le rendement instantané, qui portait pour eux le
    6,74 % du RCI d'aujourd'hui. Leur rendement réel valait 11,95 % en 1980.

    Les barèmes IPP les portent, et sont une TRANSCRIPTION : le niveau est donc
    `haute`, jamais `certifiee`, comme pour OpenFisca. Le RCI qui leur succède
    en 2013 est déjà couvert ; ce contrôle s'arrête en 2012 pour ne pas
    revendiquer deux fois les mêmes lignes. Huit valeurs, où l'IPP s'écarte des
    tables de l'ex-RSI que publie la Cnav, sont celles de la caisse (action 177).
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("ipp_points_independants.json",
                        "scripts/fetch/ipp_points_independants.py").items()
        )
    }


def source_valeurs_point_rci_cnav() -> dict[tuple, float]:
    """Prix et valeur du point du RCI depuis 2024, dans les barèmes de la Cnav.

    La transcription d'OpenFisca s'arrête en 2023 ; le modèle retombait ensuite
    sur le rendement de 2013, 6,74 %, quand celui de 2024 est de 6,20 %. La Cnav,
    qui liquide ces pensions, reprend les valeurs du conseil de la protection
    sociale des travailleurs indépendants : une transcription, niveau `haute`.
    Le récupérateur ne garde que les années qu'OpenFisca ne porte pas, et refuse
    d'écrire si les années communes diffèrent.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("cnav_baremes_rci.json",
                        "scripts/fetch/cnav_baremes_rci.py").items()
        )
    }


def source_valeurs_point_avant_1973() -> dict[tuple, float]:
    """Valeur du point de retraite des droits d'avant 1973 des artisans et
    des commerçants (action 138, étape 18).

    La Cnav la publie depuis 2020 dans sa base de législation, et cite pour
    1988 à 2019 les fiches « Valeur du point de retraite RVB » du RSI ; l'IPP
    la transcrit avant. Ce sont des transcriptions de la décision de la caisse
    nationale, puis de la revalorisation de L. 161-25 : niveau `haute`.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("cnav_points_avant_1973.json",
                        "scripts/fetch/cnav_points_avant_1973.py").items()
        )
    }


def source_valeurs_point_msa() -> dict[tuple, float]:
    """Valeur de service du point de la complémentaire agricole, dans le code rural.

    Fixée chaque année par décret, à l'article D. 732-166, dont la base LEGI de
    la DILA garde toutes les versions datées. C'est la publication officielle,
    non une transcription : le niveau est donc celui du producteur.
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("dila_legi_msa.json", "scripts/fetch/dila_legi_msa.py").items()
        )
    }


def source_minimum_contributif() -> dict[tuple, float]:
    """Minimum contributif, minimum majoré et plafond, dans le code.

    `docs/limites.md` a longtemps écrit que ces montants ne figuraient dans
    aucune source machine ouverte, et qu'il n'y avait donc pas de chemin de
    certification à écrire. C'était la même erreur que pour la MSA : la donnée
    est dans la loi, il fallait chercher par le NUMÉRO D'ARTICLE. R. 351-25
    porte le montant de 1983, D. 351-2-1 les deux montants de 2004, 2006, 2008
    et septembre 2023, D. 173-21-0-0-1 le plafond d'écrêtement. La base LEGI en
    garde toutes les versions datées ; chaque ancre est écrite à la date que le
    texte lui donne (``mesure``, ``date``).
    """
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(
            _serie_json("dila_legi_minimum_contributif.json",
                        "scripts/fetch/dila_legi_minimum_contributif.py").items()
        )
    }


def source_minimum_contributif_cnav() -> dict[tuple, float]:
    """Ce que la Cnav a servi entre les ancres du code, date par date.

    Le code ne fixe que cinq dates ; la loi revalorise entre elles — comme les
    pensions jusqu'en 2023, selon le SMIC depuis. Le barème de la caisse porte
    chacune de ces revalorisations depuis le 1er avril 1983, et le plafond
    d'écrêtement à chaque relèvement du SMIC depuis 2012. Transcription de la
    caisse : niveau ``haute``, et seulement aux dates que la base LEGI ne
    certifie pas — sur les siennes, le récupérateur a vérifié que les deux
    sources concordent au centime.
    """
    serie = _serie_json("cnav_minimum_contributif.json",
                        "scripts/fetch/cnav_minimum_contributif.py")
    try:
        certifiees = set(source_minimum_contributif())
    except SourceAbsente:
        certifiees = set()
    return {cle: valeur for cle, valeur in (
        (tuple(brute.split("|")), v) for brute, v in sorted(serie.items()))
        if cle not in certifiees}


def source_point_indice() -> dict[tuple, float]:
    """Traitement annuel d'un point d'indice de la fonction publique.

    Une seule grandeur en dépend, mais elle est décisive : la référence du
    MINIMUM GARANTI, que l'article L. 17 du code des pensions fixe au
    traitement de l'indice majoré 227 au 1er janvier 2004. Le recoupement se
    fait tout seul — 227 × 52,7558 = 11 975,57 € par an, soit les 997,96 € par
    mois que publie le Service des retraites de l'État.

    Transcription tierce du Journal officiel par OpenFisca-France : niveau
    `haute`, jamais `certifiee`. Elle ne garde que ce que le *Journal officiel*
    lui-même ne donne pas — les années d'avant 1996, dont la chaîne des versions
    de l'article 3 du décret de 1985 est incomplète dans le dump LEGI.
    """
    serie = _serie_json("openfisca_point_indice.json",
                        "scripts/fetch/openfisca_point_indice.py")
    try:
        journal_officiel = set(source_point_indice_jo())
    except SourceAbsente:
        journal_officiel = set()
    return {(annee,): valeur for annee, valeur in sorted(serie.items())
            if (annee,) not in journal_officiel}


def source_point_indice_jo() -> dict[tuple, float]:
    """Le même point d'indice, lu dans le décret qui le fixe.

    Article 3 du décret n° 85-1148 du 24 octobre 1985, dont la base LEGI garde
    chaque version datée : « La valeur annuelle du traitement […] afférents à
    l'indice 100 majoré […] est fixée à 5 907,34 € ». C'est le *Journal
    officiel*, non sa transcription — et la confrontation a corrigé deux
    arrondis, dont celui de 2002, que le décret de bascule fixe à 5 181,75 €
    quand la conversion des 33 990 F donne 5 181,74 €.
    """
    serie = _serie_json("dila_legi_point_indice.json",
                        "scripts/fetch/dila_legi_point_indice.py")
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_grilles_etat(colonne: str) -> Callable[[], dict[tuple, float]]:
    """Une colonne des grilles indiciaires de l'État, lue au Noyau RH du CISIRH
    (action 158) : l'indice, le rang ou une durée de chaque version d'échelon,
    l'indice majoré de chaque version du barème, sous leur clé
    « identifiant|début »."""
    def source() -> dict[tuple, float]:
        valeurs = _lire_json("cisirh_grilles.json", "scripts/fetch/cisirh_grilles.py")[colonne]
        return {tuple(cle.split("|")): float(valeur) for cle, valeur in sorted(valeurs.items())}
    return source


def source_grilles_legi(versant: str, serie: str) -> Callable[[], dict[tuple, float]]:
    """Le rang ou l'indice brut des échelons de la territoriale, de
    l'hospitalière, des militaires ou de l'État d'avant le Noyau RH
    (``etat_legi``), lus au LEGI par l'index du dépôt (action 158) : chaque
    période sous sa clé « texte|grille|échelon|début » ; à part, les périodes
    dont la colonne est présumée (``_presume``)."""
    def source() -> dict[tuple, float]:
        valeurs = _lire_json("dila_legi_grilles.json",
                             "scripts/fetch/dila_legi_grilles.py")[versant][serie]
        return {tuple(cle.split("|")): float(valeur) for cle, valeur in sorted(valeurs.items())}
    return source


def source_reclassements(serie: str) -> Callable[[], dict[tuple, float]]:
    """Le rang de l'échelon d'origine ou d'accueil de chaque ligne des tableaux
    de reclassement, lus au LEGI par l'index du dépôt (action 158) : sous la clé
    « texte|article|tableau|ligne »."""
    def source() -> dict[tuple, float]:
        valeurs = _lire_json("dila_legi_reclassements.json",
                             "scripts/fetch/dila_legi_reclassements.py")[serie]
        return {tuple(cle.split("|")): float(valeur) for cle, valeur in sorted(valeurs.items())}
    return source


def source_durees(serie: str) -> Callable[[], dict[tuple, float]]:
    """Le rang de l'échelon ou l'une de ses durées, en mois, de chaque ligne des
    tableaux de durées d'échelon que les statuts écrivent, lus au LEGI par
    l'index du dépôt (action 158) : sous la clé « texte|article|tableau|ligne »."""
    def source() -> dict[tuple, float]:
        valeurs = _lire_json("dila_legi_durees.json", "scripts/fetch/dila_legi_durees.py")[serie]
        return {tuple(cle.split("|")): float(valeur) for cle, valeur in sorted(valeurs.items())}
    return source


def source_bareme_indices(serie: str) -> Callable[[], dict[tuple, float]]:
    """L'indice majoré de chaque indice brut, version par version du barème du
    décret n° 82-1105 depuis 1983, transcrit par Épicycle (action 158) : chaque
    période sous sa clé « indice brut|début » ; à part, les valeurs que le
    récupérateur corrige (``indice_majore_corrige``)."""
    def source() -> dict[tuple, float]:
        valeurs = _lire_json("epicycle_bareme.json",
                             "scripts/fetch/epicycle_bareme.py")[serie]
        return {tuple(cle.split("|")): float(valeur) for cle, valeur in sorted(valeurs.items())}
    return source


def source_smic() -> dict[tuple, float]:
    """SMIC horaire en vigueur au 1er janvier — décrets de relèvement, base LEGI.

    Le SMIC n'est pas fixé par un article de code mais par un décret annuel, et
    c'est le *Journal officiel* qui le porte : la transcription d'OpenFisca, qui
    tenait lieu de source, plafonnait à ``haute``. Les années dont le décret
    manque au dump ne sont pas rendues — voir le récupérateur, qui refuse de
    combler un trou par la valeur de l'année d'avant.
    """
    serie = _serie_json("dila_legi_smic.json", "scripts/fetch/dila_legi_smic.py")
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_smic_releves() -> dict[tuple, float]:
    """SMIC horaire relevé EN COURS D'ANNÉE — mêmes décrets, base LEGI.

    Les relèvements qui ne tombent pas un 1er janvier, par date d'effet, depuis
    juillet 1998 : ceux dont le décret est dans la base. Les arrêtés de
    l'article L. 3231-5 (2008, 2011, 2021 à 2023, 2026) n'y sont pas, et leurs
    lignes restent à la saisie.
    """
    releves = _lire_json("dila_legi_smic.json", "scripts/fetch/dila_legi_smic.py")["releves"]
    return {(date_effet,): valeur for date_effet, valeur in sorted(releves.items())}


#: La première année où les séries longues de l'INSEE comptent le salaire
#: minimum sur 35 heures (tableau SM01) : la durée légale passe à 35 heures le
#: 1er février 2000 dans les entreprises de plus de vingt salariés (loi du
#: 19 janvier 2000), le 1er janvier 2002 dans les autres.
ANNEE_SMIC_35_HEURES = 2000

#: 35 heures pendant 52 semaines : l'année du SMIC mensualisé, que l'INSEE
#: écrit « 151,67 heures par mois » et calcule sur 1 820 heures par an.
HEURES_ANNUELLES_35_HEURES = 35 * 52

#: Le SMIC se fixe au centime d'euro depuis 2002 : la série mensuelle de la BDM
#: le porte alors exactement, et doit refaire au centime l'annuel de l'INSEE.
ANNEE_SMIC_EN_EUROS = 2002


def source_smic_annuel() -> dict[tuple, float]:
    """Le salaire minimum brut d'une année entière à temps complet, en euros.

    Trois morceaux d'une même source, l'INSEE. Le tableau SM02 de ses séries
    longues sur les salaires jusqu'en 1999, sur la durée légale d'avant les
    35 heures — 173,33 heures par mois jusqu'en 1981, 169 ensuite — ; le
    tableau SM01 de 2000 à 2012, sur 35 heures ; au-delà, la moyenne des douze
    barèmes horaires de l'année que porte la BDM, fois 1 820 heures. SM01 et
    la BDM doivent donner le même annuel au centime sur les années qu'ils
    partagent depuis que le SMIC se fixe en euros : sans quoi le relais ne se
    prend pas. Une année dont la BDM n'a pas encore les douze mois n'est pas
    rendue.
    """
    chemin = BRUT / "insee_sls_smic.json"
    if not chemin.exists():
        raise SourceAbsente(f"{chemin} absent (lancer scripts/fetch/insee_sls_smic.py)")
    tableaux = json.loads(chemin.read_text(encoding="utf-8"))["tableaux"]
    valeurs = {int(annee): ligne["annuel"] for annee, ligne in tableaux["SM02"]["annees"].items()
               if int(annee) < ANNEE_SMIC_35_HEURES}
    valeurs.update({int(annee): ligne["annuel"]
                    for annee, ligne in tableaux["SM01"]["annees"].items()})
    derniere_sls = max(valeurs)
    mensuel = _observations("smic_horaire_mensuel")
    for annee in sorted({int(periode[:4]) for periode in mensuel}):
        mois = [mensuel.get(f"{annee}-{rang:02d}") for rang in range(1, 13)]
        if annee < ANNEE_SMIC_EN_EUROS or None in mois:
            continue
        annuel = round(HEURES_ANNUELLES_35_HEURES * somme_ordonnee(mois) / 12, 2)
        if annee <= derniere_sls:
            if abs(annuel - valeurs[annee]) > 0.005:
                raise ValueError(
                    f"SMIC annuel {annee} : {annuel:.2f} € depuis la BDM, "
                    f"{valeurs[annee]:.2f} € dans le tableau SM01 de l'INSEE")
            continue
        valeurs[annee] = annuel
    return {(str(annee),): valeur for annee, valeur in sorted(valeurs.items())}


def _parametres_retraite() -> dict[str, float]:
    return _serie_json("dila_legi_parametres_retraite.json",
                       "scripts/fetch/dila_legi_parametres_retraite.py")


def _table_legi(prefixe: str) -> dict[tuple, float]:
    """Une des tables par génération lues dans la loi, mise en forme de clés.

    La clé de génération peut porter des décimales : deux textes coupent une
    génération en cours d'année — le 1er juillet 1951, le 1er septembre 1961 —,
    et le récupérateur rend alors un segment par valeur, `1951.5` désignant le
    premier juillet. Le tri lisait ces clés avec ``int`` et les refusait.
    """
    return {
        (cle.split("|")[1],): valeur
        for cle, valeur in sorted(_parametres_retraite().items(),
                                  key=lambda kv: float(kv[0].split("|")[1]))
        if cle.startswith(f"{prefixe}|")
    }


def source_age_ouverture() -> dict[tuple, float]:
    """Âge d'ouverture des droits par génération — L. 161-17-2 et D. 161-2-1-9.

    Depuis la loi n° 2025-1403 (suspension de la réforme de 2023), la loi
    porte elle-même la table des nés à compter du 1er septembre 1961 ; le
    décret, qu'elle n'a pas réécrit, ne vaut plus que pour les autres. Le
    récupérateur lit les deux, chaque version recouvrant les mois qu'elle
    nomme à compter de sa date d'effet.

    `docs/limites.md` tenait ces tables pour hors de portée : « Légifrance
    expose une API, mais elle demande une clé et renvoie du texte juridique, non
    des paramètres. » Les deux moitiés de la phrase étaient vraies et la
    conclusion fausse. La base LEGI de la DILA est ouverte, et le texte
    juridique EST la table : « Soixante-deux ans et trois mois pour les assurés
    nés entre le 1er septembre 1961 et le 31 décembre 1961 inclus. »

    Depuis le 19 novembre 2026 (note de décision 0009, étape 2), cette table
    est une VUE : les versions de la fiche `age_legal_par_generation` sont la
    source de l'âge légal, chacune désignant ses lignes dans
    `age_legal_par_version.csv`, que :func:`source_age_legal_par_version`
    certifie rédaction par rédaction. La table du droit en vigueur est celle
    de la dernière version, résolue (`donnees/tables_de_version.py`) ; elle ne
    se confronte plus à la fusion du récupérateur, mais à ce que les versions
    fabriquent, et `--appliquer` l'écrit.
    """
    return _vue_de_l_age_legal("age_ouverture_requis.csv")


def source_age_annulation_decote() -> dict[tuple, float]:
    """L'âge du taux plein par génération — une VUE des versions de la fiche
    `age_annulation_decote` (note de décision 0009, étape 3) : l'âge de chaque
    génération est celui de la version sous laquelle elle l'atteint, les deux
    dernières lisant l'âge légal par un renvoi (L. 351-8, 1°). Elle se
    confronte à ce que les versions fabriquent, et `--appliquer` l'écrit."""
    return {(generation,): age
            for generation, age in tables_de_version.vue_de_l_age_du_taux_plein()}


def _vue_de_l_age_legal(nom: str) -> dict[tuple, float]:
    try:
        vues = tables_de_version.vues_de_l_age_legal()
    except FileNotFoundError as absent:
        raise SourceAbsente(f"{absent.filename} absent (la table des versions "
                            "s'écrit d'abord : --appliquer)") from absent
    return {(generation,): age for generation, age in vues[nom]}


def source_age_legal_par_version() -> dict[tuple, float]:
    """L'âge d'ouverture que chaque rédaction de L. 161-17-2 et de
    D. 161-2-1-9 écrit, sans fusion : la table de chaque version de la fiche
    `age_legal_par_generation` (note de décision 0009, second rectificatif).

    Clé : la date d'effet de la rédaction, lue dans la disposition
    d'application que LEGI porte en tête ; son article ; la génération qui
    ouvre la ligne et la première qu'elle ne vise plus (`2100` sans fin). La
    fiche déclare les versions et désigne ici leurs lignes ; aucune table ne
    se recopie à la main dans une fiche.
    """
    brut = _lire_json("dila_legi_parametres_retraite.json",
                      "scripts/fetch/dila_legi_parametres_retraite.py")
    if "age_ouverture_par_version" not in brut:
        raise SourceAbsente("data/brut/dila_legi_parametres_retraite.json d'avant le "
                            "19 novembre 2026 (relancer "
                            "scripts/fetch/dila_legi_parametres_retraite.py)")
    return {
        (str(ligne["entree_en_vigueur"]), str(ligne["article"]),
         tables_de_version.cle(tables_de_version.rang(ligne["generation"])),
         tables_de_version.cle(tables_de_version.rang(ligne["generation_fin"]))):
        float(ligne["age"])
        for ligne in brut["age_ouverture_par_version"]
    }


def source_duree_requise_par_version() -> dict[tuple, float]:
    """La durée requise que chaque rédaction de L. 161-17-3, de R. 351-27 et
    de R. 351-45 (partie par partie) écrit, sans fusion : la table des versions
    de la fiche `duree_requise_par_generation` (note de décision 0009,
    étape 3). Clé : la date d'effet de la rédaction, son article, la
    génération qui ouvre la ligne et la première qu'elle ne vise plus."""
    brut = _lire_json("dila_legi_parametres_retraite.json",
                      "scripts/fetch/dila_legi_parametres_retraite.py")
    if "duree_requise_par_version" not in brut:
        raise SourceAbsente("data/brut/dila_legi_parametres_retraite.json d'avant le "
                            "21 novembre 2026 (relancer "
                            "scripts/fetch/dila_legi_parametres_retraite.py)")
    return {
        (str(ligne["entree_en_vigueur"]), str(ligne["article"]),
         tables_de_version.cle(tables_de_version.rang(ligne["generation"])),
         tables_de_version.cle(tables_de_version.rang(ligne["generation_fin"]))):
        float(ligne["trimestres"])
        for ligne in brut["duree_requise_par_version"]
    }


#: Les décrets des générations 1953 à 1957, ligne par ligne de la table des
#: versions : (date d'effet, article, première génération, fin) par génération.
DECRETS_DE_LA_DUREE = {
    1953: ("2011-01-01", "D2010-1734 art. 9", "1953", "1955"),
    1954: ("2011-01-01", "D2010-1734 art. 9", "1953", "1955"),
    1955: ("2011-08-03", "D2011-916 art. 1", "1955", "1956"),
    1956: ("2012-12-30", "D2012-1487 art. 1", "1956", "1957"),
    1957: ("2013-12-16", "D2013-1155 art. 1", "1957", "1958"),
}


def source_duree_requise_decrets_par_version() -> dict[tuple, float]:
    """Les décrets des générations 1953 à 1957, aux lignes de la table des
    versions qui les portent ; deux générations d'un même décret disent la
    même durée, ou la source est refusée."""
    lues: dict[tuple, float] = {}
    for (generation,), valeur in source_duree_requise_decrets().items():
        cle = DECRETS_DE_LA_DUREE.get(int(float(generation)))
        if cle is None:
            continue
        if lues.setdefault(cle, valeur) != valeur:
            raise SourceAbsente(f"{cle[1]} : deux durées pour une même ligne")
    return lues


def source_duree_requise() -> dict[tuple, float]:
    """Durée d'assurance requise par génération — L. 161-17-3."""
    return _table_legi("duree_requise")


def source_duree_requise_1993() -> dict[tuple, float]:
    """Durée requise des générations 1934-1942 — R. 351-45 II.

    `docs/limites.md` tenait ces générations pour hors de portée : « leur montée
    en charge vient de la loi du 22 juillet 1993 […], dont les tableaux ne sont
    pas des textes consolidés séparés ». Vrai, et sans portée : le tableau n'est
    pas un texte séparé, il est CODIFIÉ — à l'article R. 351-45, une disposition
    transitoire abrogée en 2009 que la base garde.

    L'article scope sa table aux pensions prenant effet avant 2003 ; le dépôt
    l'indexe sur la seule génération. L'écart n'existe que pour un assuré de ces
    générations liquidant après 2002, et le récupérateur le documente.
    """
    return _table_legi("duree_requise_1993")


def source_duree_requise_decrets() -> dict[tuple, float]:
    """Durée requise des générations 1953 à 1957, dans leurs décrets.

    L'article L. 161-17-3 ne porte la table qu'à compter de la génération
    1958 ; celles d'avant relèvent de décrets pris sous l'ancien article
    L. 351-1, que `docs/limites.md` tenait pour hors de portée parce que « LEGI
    ne les expose sous aucun numéro d'article ». Ils n'ont pas de numéro utile,
    mais ils ont une phrase : « […] sont fixées à 166 trimestres pour les
    assurés nés en 1955 ». Quatre décrets couvrent 1953 à 1957.
    """
    serie = _serie_json("dila_legi_duree_requise.json",
                        "scripts/fetch/dila_legi_duree_requise.py")
    return {(generation,): valeur for generation, valeur in sorted(serie.items())}


def source_coefficient_minoration() -> dict[tuple, float]:
    """Coefficient de minoration par génération — R. 351-27 II."""
    return _table_legi("coefficient_minoration")


def source_duree_proratisation() -> dict[tuple, float]:
    """Durée maximale prise en compte par la proratisation — R. 351-6 II.

    À ne pas confondre avec la durée REQUISE, et le modèle les a confondues :
    la loi de 1993 a fait monter la première de deux trimestres par génération
    sur les seules générations 1944-1948, quand la seconde montait de dix
    trimestres sur dix générations. Un assuré né en 1945 se voyait diviser par
    160 là où l'article divise par 154.

    L'article couvre les générations d'avant 1944 à 1947 et renvoie au-delà à
    la durée du troisième alinéa de L. 351-1 : la ligne 1948 de la table du
    dépôt est cette jonction, et reste hors de portée de la certification.
    """
    return _table_legi("duree_proratisation")


def source_annees_salaire_reference() -> dict[tuple, float]:
    """Années retenues au salaire annuel moyen, par génération — R. 351-29-1.

    Dix années jusqu'à la génération 1933, vingt-cinq à partir de 1948, et une
    de plus par génération entre les deux. Le paramètre se lit à l'année de
    NAISSANCE : le lire à l'année de liquidation, comme le faisait le modèle,
    opposait vingt-cinq années à des générations auxquelles la loi n'en a jamais
    opposé plus de dix.
    """
    return _table_legi("annees_salaire_reference")


def source_annees_revenu_annuel_moyen_independants() -> dict[tuple, float]:
    """Années retenues au revenu annuel moyen des artisans et des commerçants,
    par génération — R. 634-1-1.

    Dix années jusqu'à la génération 1933, une de plus toutes les deux
    générations jusqu'à quinze pour 1942-1943, puis une par génération jusqu'à
    vingt-cinq pour les assurés nés après 1952 : deux fois plus lentement que
    pour les salariés, à qui le modèle les alignait.
    """
    return _table_legi("annees_revenu_annuel_moyen_independants")


def source_heures_par_trimestre() -> dict[tuple, float]:
    """Heures de SMIC à cotiser pour valider un trimestre — R. 351-9.

    200 heures depuis 1972, 150 depuis 2014. C'est ce qui décide du nombre de
    trimestres qu'une année de petit salaire valide, donc de la décote.
    """
    return _table_legi("heures_par_trimestre")


def _decote_fonction_publique(mesure: str) -> dict[tuple, float]:
    serie = _serie_json("dila_legi_decote_fonction_publique.json",
                        "scripts/fetch/dila_legi_decote_fonction_publique.py")
    return {
        (cle.split("|")[1],): valeur
        for cle, valeur in sorted(serie.items())
        if cle.startswith(f"{mesure}|")
    }


def source_decote_fp_coefficient() -> dict[tuple, float]:
    """Coefficient de minoration de la fonction publique, année par année.

    Article 66 III de la loi du 21 août 2003, qui déroge à l'article L. 14 du
    code des pensions le temps de la montée en charge : un huitième de point
    par trimestre en 2006, un et quart à compter de 2015. Opposer la cible à
    une liquidation de 2008 décote dix fois trop.
    """
    return _decote_fonction_publique("coefficient")


def source_decote_fp_trimestres() -> dict[tuple, float]:
    """Trimestres retranchés à la limite d'âge, année par année.

    L'âge d'annulation de la décote n'est pas un âge en propre dans la fonction
    publique : c'est la limite d'âge du grade, diminuée de seize trimestres en
    2006 et d'un seul en 2019. Le même tableau les porte.
    """
    return _decote_fonction_publique("trimestres_avant_limite")


def _minimum_garanti(mesure: str) -> dict[tuple, float]:
    serie = _serie_json("dila_legi_minimum_garanti.json",
                        "scripts/fetch/dila_legi_minimum_garanti.py")
    return {
        (cle.split("|")[1],): valeur
        for cle, valeur in sorted(serie.items())
        if cle.startswith(f"{mesure}|")
    }


def source_minimum_garanti_indice() -> dict[tuple, float]:
    """Indice majoré de référence du minimum garanti, 2004-2013.

    Article 66 V de la loi du 21 août 2003, qui déroge aux a et b de l'article
    L. 17 du code des pensions le temps de la montée en charge. C'est le même
    article que celui de la décote de la fonction publique, un tableau plus bas.
    """
    return _minimum_garanti("indice_majore")


def source_minimum_garanti_part() -> dict[tuple, float]:
    """Fraction du traitement de référence servie à quinze ans de services."""
    return _minimum_garanti("part_15_ans")


def source_minimum_garanti_points_15_30() -> dict[tuple, float]:
    """Points gagnés par trimestre de services de quinze ans au seuil suivant."""
    return _minimum_garanti("points_15_30")


def source_minimum_garanti_points_30_40() -> dict[tuple, float]:
    """Points gagnés par trimestre au-delà de ce seuil, jusqu'à quarante ans."""
    return _minimum_garanti("points_30_40")


def source_minimum_garanti_seuil() -> dict[tuple, float]:
    """Borne haute de la première pente, en trimestres.

    La loi l'écrit en toutes lettres et parfois en demi-années : « Vingt-cinq
    ans et demi » fait 102 trimestres.
    """
    return _minimum_garanti("trimestres_seuil")


def source_minimum_garanti_bonifications() -> dict[tuple, float]:
    """Trimestres de bonification que le minimum compte au plus, 2004-2013.

    L'alinéa qui suit le tableau : « dans la limite de : - cinq ans de
    bonifications en 2004 ; […] - un an de bonifications en 2008 ».
    """
    return _minimum_garanti("bonifications_trimestres")


def _cles_non_certifiees(chemin: Path, cles: tuple[str, ...]) -> set[tuple]:
    """Les lignes d'une table que la base LEGI n'a pas certifiées.

    Une transcription tierce ne peut ni certifier ni DÉCERTIFIER : versée au
    niveau ``haute``, elle ne doit toucher qu'aux lignes qui ne sont pas déjà
    au-dessus. C'est la règle du plafond ancien, qui s'efface devant le
    *Journal officiel*, écrite une fois pour toutes les sources OpenFisca.
    """
    if not chemin.exists():
        return set()
    return {
        tuple(ligne[c] for c in cles)
        for ligne in charger_csv(chemin)
        if ligne.get("fiabilite") != "certifiee"
    }


def _tables_generation_openfisca() -> dict[str, dict[float, float]]:
    charge = _lire_json("openfisca_parametres_generation.json",
                        "scripts/fetch/openfisca_parametres_generation.py")
    return {
        serie: {float(g): float(v) for g, v in table.items()}
        for serie, table in charge["series"].items()
    }


def _en_escalier(table: dict[float, float], generation: float) -> float | None:
    """Lecture en escalier, comme ``TableParGeneration`` : la valeur du dernier
    bloc qui commence avant la génération demandée."""
    applicables = [g for g in table if g <= generation]
    return table[max(applicables)] if applicables else None


def source_duree_requise_openfisca() -> dict[tuple, float]:
    """Durée requise des générations que la base LEGI ne certifie pas.

    Les générations 1943 à 1952 — 160 « vient de la règle générale », 161 à
    164 sont dans des décrets absents de la base — sont confrontées à la table
    d'OpenFisca-France-Pension, transcrite des mêmes circulaires par d'autres
    mains. Niveau ``haute``, et rien de plus ; les lignes certifiées ne sont
    pas touchées.
    """
    table = _tables_generation_openfisca()["duree_requise"]
    return {
        cle: valeur
        for cle in sorted(_cles_non_certifiees(
            REFERENCE / "legislation" / "duree_assurance_requise.csv", ("generation",)),
            key=lambda c: float(c[0]))
        if (valeur := _en_escalier(table, float(cle[0]))) is not None
    }


def source_age_annulation_openfisca() -> dict[tuple, float]:
    """Âge d'annulation de la décote, par génération, chez OpenFisca.

    Source d'appoint, sur les seules lignes que la vue des versions de la
    fiche ``age_annulation_decote`` ne couvre pas (note de décision 0009,
    étape 3) : depuis que cette vue les écrit toutes, elle n'a plus rien à
    verser, et sa trace se retire du journal. La table reste recontrôlée par
    ``controle_vraisemblance_age_annulation``.
    """
    table = _tables_generation_openfisca()["age_annulation_decote"]
    couvertes = set(source_age_annulation_decote())
    return {
        cle: valeur
        for cle in sorted(_cles_non_certifiees(
            REFERENCE / "legislation" / "age_annulation_decote.csv", ("generation",)),
            key=lambda c: float(c[0]))
        if cle not in couvertes
        and (valeur := _en_escalier(table, float(cle[0]))) is not None
    }


#: Âge d'ouverture d'un sédentaire de la fonction publique avant la réforme de
#: 2010 : la table d'OpenFisca est par génération, celle du dépôt par année
#: d'ouverture du droit, et c'est cet âge qui passe de l'une à l'autre.
AGE_OUVERTURE_SEDENTAIRE_AVANT_2010 = 60


def source_duree_requise_fonction_publique_openfisca() -> dict[tuple, float]:
    """Montée en charge de la loi de 2003 dans la fonction publique, chez OpenFisca.

    Le dépôt la tient du texte, par année d'ouverture du droit ; OpenFisca la
    transcrit par génération. Pour un sédentaire les deux se correspondent à
    soixante ans près, et c'est ce que ce contrôle vérifie — au niveau
    ``haute``, la table étant lue dans un article, non produite par lui.
    """
    table = _tables_generation_openfisca()["duree_requise_fonction_publique"]
    cles = _cles_non_certifiees(
        REFERENCE / "legislation" / "duree_requise_fonction_publique.csv",
        ("annee_ouverture",))
    return {
        (str(int(generation) + AGE_OUVERTURE_SEDENTAIRE_AVANT_2010),): valeur
        for generation, valeur in sorted(table.items())
        if (str(int(generation) + AGE_OUVERTURE_SEDENTAIRE_AVANT_2010),) in cles
    }


def source_carriere_longue() -> dict[tuple, float]:
    """Portes du départ anticipé pour carrière longue — D. 351-1-1.

    Clé : date d'effet de la version en année décimale (`2023.667` pour le
    1er septembre 2023), génération (`1900` pour la règle générale du I,
    `1963.667` pour une adaptation du II ouverte au 1er septembre 1963), la
    première génération que la porte ne vise plus (`1954` pour « nés en
    1953 », `2100` sans fin), âge de début d'activité, trimestres cotisés
    au-delà de la durée requise, et trimestres d'assurance au-delà d'elle
    (`8` sous les rédactions de 2003 et de 2010, rien depuis). Le récupérateur
    lit les versions depuis celle du 1er septembre 2023 — le I et le II,
    celui-ci résolu contre la table d'âge en vigueur à la date d'effet — et
    n'ouvre pas de date d'effet à une version qui ne change aucune porte.
    Depuis l'action 27 bis, il lit aussi les rédactions de 2003, de 2011 et de
    2012, dont les portes sont groupées par génération sous des en-têtes
    « Pour les assurés nés en 1953 : » ; depuis l'action 138, étape 21, la fin
    de chaque bloc et la durée d'assurance de leur chapeau.
    """
    brut = _lire_json("dila_legi_parametres_retraite.json",
                      "scripts/fetch/dila_legi_parametres_retraite.py")

    def decimale(annee: int, mois: int) -> str:
        return f"{annee + (mois - 1) / 12.0:.3f}".rstrip("0").rstrip(".")

    def cle_generation(generation: float) -> str:
        return decimale(int(generation), int(round((generation - int(generation)) * 12)) + 1)

    portes = {}
    for porte in brut.get("carriere_longue", []):
        texte = str(porte["entree_en_vigueur"])
        annee, mois = int(texte[:4]), int(texte[5:7]) if len(texte) >= 7 else 1
        assurance = porte["trimestres_assurance_supplementaires"]
        portes[(decimale(annee, mois), cle_generation(float(porte["generation"])),
                cle_generation(float(porte["generation_fin"])),
                str(int(porte["age_debut_maximum"])),
                str(int(porte["trimestres_supplementaires"])),
                "" if assurance is None else str(int(assurance)))] = float(porte["age_depart"])
    return portes


def source_carriere_longue_par_version() -> dict[tuple, float]:
    """Les portes que chaque rédaction de D. 351-1-1 écrit, sans résoudre ses
    renvois : la table des versions de la fiche `carriere_longue` (note de
    décision 0009, étape 3). Clé : la date d'effet de la rédaction, au jour,
    lue dans sa disposition d'application ; la génération qui ouvre la porte,
    la première qu'elle ne vise plus, l'âge de début, les trimestres cotisés et
    d'assurance au-delà de la durée requise. Ce que le II écrit par renvoi à
    l'âge légal n'est pas une ligne : la version porte le renvoi, que
    `tests/test_carriere_longue_versions.py` confronte au récupérateur."""
    brut = _lire_json("dila_legi_parametres_retraite.json",
                      "scripts/fetch/dila_legi_parametres_retraite.py")
    if "carriere_longue_par_version" not in brut:
        raise SourceAbsente("data/brut/dila_legi_parametres_retraite.json d'avant le "
                            "21 novembre 2026 (relancer "
                            "scripts/fetch/dila_legi_parametres_retraite.py)")
    portes = {}
    for porte in brut["carriere_longue_par_version"]:
        assurance = porte["trimestres_assurance_supplementaires"]
        portes[(str(porte["entree_en_vigueur"]),
                tables_de_version.cle(tables_de_version.rang(porte["generation"])),
                tables_de_version.cle(tables_de_version.rang(porte["generation_fin"])),
                str(int(porte["age_debut_maximum"])),
                str(int(porte["trimestres_supplementaires"])),
                "" if assurance is None else str(int(assurance)))] = float(porte["age_depart"])
    return portes


def _point_insee() -> dict[str, dict[int, float]]:
    """Valeur de service du point Agirc, Arrco et Agirc-Arrco, au 31 décembre.

    L'INSEE diffuse ces barèmes en série mensuelle. La convention du dépôt
    retient la valeur en vigueur au 31 décembre : c'est donc l'observation de
    décembre qu'on garde, et une année dont il manque n'est pas reconstituée.
    """
    par_regime: dict[str, dict[int, float]] = {}
    for nom, regime in (
        ("point_arrco", "arrco"),
        ("point_agirc", "agirc"),
        ("point_agirc_arrco", "agirc_arrco"),
    ):
        par_regime[regime] = {
            int(periode[:4]): valeur
            for periode, valeur in sorted(_observations(nom).items())
            if periode[5:7] == "12"
        }
    return par_regime


def source_valeurs_point_insee() -> dict[tuple, float]:
    """Ce que l'INSEE ajoute aux valeurs du point d'OpenFisca, et lui seul.

    L'INSEE n'est pas le producteur de ces barèmes — l'Agirc-Arrco l'est — si
    bien que cette série ne prime pas sur la transcription là où les deux se
    recouvrent : ``controle_vraisemblance_point_insee`` les y confronte, et
    c'est tout. Ce qu'elle apporte, c'est la fin de la série : OpenFisca
    s'arrête à sa dernière année publiée, l'INSEE continue.

    Elle s'efface AUSSI devant le producteur lui-même, depuis que la fédération
    Agirc-Arrco est lue directement. Sans cela, l'INSEE reprenait la valeur de
    service de 2025 — la seule qu'OpenFisca n'ait pas — et la reversait au
    niveau ``haute`` après que le producteur l'avait certifiée : la dernière
    certification écrite gagne, et c'était la moins bien placée.
    """
    connues = set(_cles_points("serie", substituees=False))
    for source in (source_valeurs_point_agirc_arrco,
                   source_valeurs_point_agirc_arrco_en_cours):
        try:
            connues |= set(source())
        except SourceAbsente:
            continue
    return {
        (regime, str(annee), "valeur_service"): valeur
        for regime, valeurs in sorted(_point_insee().items())
        for annee, valeur in sorted(valeurs.items())
        if (regime, str(annee), "valeur_service") not in connues
    }


def source_valeurs_point_texte() -> dict[tuple, float]:
    """Ce qu'aucune transcription machine ne porte, saisi depuis le texte."""
    charge = _charge_points()
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge["complements"].items())}


def source_valeurs_point_estimees() -> dict[tuple, float]:
    """Prolongements assumés, sans texte : le taux d'appel des prédécesseurs de
    l'Ircantec, emprunté à son successeur. Niveau ``estimee``, et rien de plus :
    ce n'est ni une lecture ni une transcription."""
    charge = _charge_points()
    return {tuple(cle.split("|")): valeur
            for cle, valeur in sorted(charge.get("complements_estimes", {}).items())}


def source_minimum_vieillesse() -> dict[tuple, float]:
    """Montant de l'ASPA, lu dans l'article D. 815-1 du code.

    Le dépôt le tenait d'une saisie sur Légifrance. L'article le porte, daté, et
    la base LEGI en garde les versions — mais il n'est pas réécrit à chaque
    revalorisation : il s'arrête en 2020 et saute 2013 et 2015-2017. Les ancres
    que le dépôt tient d'ailleurs comblent ce qu'il tait, au niveau ``haute``.

    Le montant lu est l'ANNUEL que le texte fixe, non douze fois le mensuel
    arrondi : neuf centimes séparent les deux en 2010, et c'est le texte qui
    dit lequel est la grandeur.
    """
    serie = _serie_json("dila_legi_minimum_vieillesse.json",
                        "scripts/fetch/dila_legi_minimum_vieillesse.py")
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_minimum_vieillesse_couple() -> dict[tuple, float]:
    """Montant de l'ASPA d'un couple dont les deux membres sont allocataires,
    lu dans le b) de l'article D. 815-1 — c'est aussi le plafond de ressources
    du couple, que D. 815-2 lui égale.

    Le même article que la personne seule, et le même silence : six montants
    datés, en 2006, 2009, octobre 2014 et de 2018 à 2020. Le barème de la Cnav
    comble les autres années, au niveau ``haute``.
    """
    serie = _lire_json("dila_legi_minimum_vieillesse.json",
                       "scripts/fetch/dila_legi_minimum_vieillesse.py")["serie_couple"]
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_minimum_vieillesse_couple_cnav() -> dict[tuple, float]:
    """Le montant du couple que la Cnav a servi les années que l'article tait.

    Le barème de la caisse porte chaque revalorisation depuis 2006 ; le
    récupérateur en tire le montant en vigueur au 31 décembre de chaque année,
    et a vérifié qu'il redonne au centime les ancres de l'article. Transcription
    de la caisse : niveau ``haute``, et seulement aux années que la base LEGI
    ne certifie pas.
    """
    serie = _lire_json("cnav_minimum_vieillesse.json",
                       "scripts/fetch/cnav_minimum_vieillesse.py")["serie_couple"]
    try:
        certifiees = set(source_minimum_vieillesse_couple())
    except SourceAbsente:
        certifiees = set()
    return {(annee,): valeur for annee, valeur in sorted(serie.items())
            if (annee,) not in certifiees}


def source_minimum_reversion_cnav() -> dict[tuple, float]:
    """Le minimum de la réversion du régime général (D. 353-1), par la Cnav.

    L'article ne l'écrit en euros que depuis 2026 ; le barème de la caisse
    porte chaque montant depuis 1941, avec le texte qui le fixe, et le
    récupérateur en tire le montant en vigueur au 31 décembre de chaque année,
    après avoir vérifié qu'il redonne celui de l'article. Transcription de la
    caisse : niveau ``haute``.
    """
    serie = _lire_json("cnav_reversion.json",
                       "scripts/fetch/cnav_reversion.py")["serie_minimum"]
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_salaire_validant_trimestre_cnav() -> dict[tuple, float]:
    """Le salaire qui valide un trimestre de 1946 à 1971 (R. 351-9), par la Cnav.

    18 F de 1946 à 1948, puis le quart de l'allocation aux vieux travailleurs
    salariés en vigueur au 1er janvier, que le barème de la caisse date texte
    par texte depuis 1941 ; le récupérateur a vérifié que son barème des seuils
    redonne ce quart au centime. Transcription de la caisse : niveau ``haute``,
    hors les années que les textes redisent.
    """
    serie = _lire_json("cnav_avts.json", "scripts/fetch/cnav_avts.py")["seuil_trimestre"]
    try:
        relus = set(source_salaire_validant_trimestre_journal_officiel())
    except SourceAbsente:
        relus = set()
    return {(annee,): valeur for annee, valeur in sorted(serie.items())
            if (annee,) not in relus}


def source_salaire_validant_trimestre_journal_officiel() -> dict[tuple, float]:
    """Le même seuil, relu dans les textes, aux années où il se certifie.

    De 1946 à 1948, les 18 F que les rédactions de R. 351-9 de 1985 à 2025
    écrivent ; de 1949 à 1971, le quart de l'AVTS en vigueur au 1er janvier,
    quand le Journal officiel redit ce montant à sa date — la notice du décret
    n° 70-879 pour 1971, les montants d'avant 1970 n'étant dans l'index que par
    leur titre (``scripts/fetch/jorf_avts.py``). La Cnav garde les autres
    années, au niveau ``haute``.
    """
    serie = _lire_json("jorf_avts.json", "scripts/fetch/jorf_avts.py")["seuil_trimestre"]
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def _seuil_outre_mer_cnav(colonne: str) -> dict[tuple, float]:
    """Une colonne de l'outre-mer du barème des seuils de la Cnav, de 1948 à 1995."""
    bareme = _lire_json("cnav_avts.json", "scripts/fetch/cnav_avts.py")["bareme_seuil"]
    return {(annee,): ligne[colonne] for annee, ligne in sorted(bareme.items())
            if ligne[colonne] is not None}


def source_salaire_validant_outre_mer_antilles_guyane_cnav() -> dict[tuple, float]:
    """Le salaire qui valide un trimestre en Guadeloupe, en Guyane et en
    Martinique (R. 753-21, puis le SMIC du département de R. 351-9), par la
    Cnav ; le récupérateur a vérifié qu'il redonne au centime les SMIC que le
    Journal officiel écrit. Transcription de la caisse : niveau ``haute``.
    """
    return _seuil_outre_mer_cnav("antilles_guyane")


def source_salaire_validant_outre_mer_reunion_cnav() -> dict[tuple, float]:
    """Le même seuil, à La Réunion. Niveau ``haute``."""
    return _seuil_outre_mer_cnav("reunion")


def _annees_relues_au_journal_officiel() -> set[tuple]:
    """Les années du minimum vieillesse d'avant l'ASPA dont toute la ligne est
    relue au Journal officiel ; aucune si le certificateur n'a pas tourné."""
    try:
        annees = _lire_json("jorf_avts.json", "scripts/fetch/jorf_avts.py")["annees_certifiees"]
    except SourceAbsente:
        return set()
    return {(str(annee),) for annee in annees}


def _deux_etages_cnav(serie: str) -> dict[tuple, float]:
    """Une colonne du minimum vieillesse d'avant l'ASPA, par la Cnav : le
    montant en vigueur au 31 décembre de chaque année, jusqu'en 2006, hors les
    années que le Journal officiel certifie."""
    valeurs = _lire_json("cnav_avts.json", "scripts/fetch/cnav_avts.py")[serie]
    relues = _annees_relues_au_journal_officiel()
    return {(annee,): valeur for annee, valeur in sorted(valeurs.items())
            if int(annee) <= 2006 and (annee,) not in relues}


def _deux_etages_journal_officiel(colonne: str) -> dict[tuple, float]:
    """Une colonne du minimum vieillesse d'avant l'ASPA, relue au Journal
    officiel et dans LEGI, décret par décret (``scripts/fetch/jorf_avts.py``) :
    aux seules années dont toute la ligne — l'AVTS, l'allocation supplémentaire
    d'un et de deux allocataires, les deux plafonds — se retrouve dans un texte
    à sa date, puisque la ligne n'a qu'un niveau de fiabilité. De 1982 à 2003 :
    avant, les décrets de l'allocation supplémentaire sont hors de l'index ;
    après, un arrêté ne fixe qu'un coefficient."""
    valeurs = _lire_json("jorf_avts.json", "scripts/fetch/jorf_avts.py")[f"serie_{colonne}"]
    return {(annee,): valeur for annee, valeur in sorted(valeurs.items())}


def source_avts_journal_officiel() -> dict[tuple, float]:
    """Le premier étage, relu au Journal officiel."""
    return _deux_etages_journal_officiel("avts")


def source_allocation_supplementaire_journal_officiel() -> dict[tuple, float]:
    """Le second étage d'un allocataire, relu au Journal officiel."""
    return _deux_etages_journal_officiel("supplementaire")


def source_allocation_supplementaire_menage_journal_officiel() -> dict[tuple, float]:
    """Le second étage de deux allocataires mariés, relu au Journal officiel :
    fixé pour le couple depuis 1992 ; deux fois le montant de chacun avant."""
    return _deux_etages_journal_officiel("supplementaire_menage")


def source_plafond_minimum_vieillesse_journal_officiel() -> dict[tuple, float]:
    """Le plafond de ressources d'une personne seule, relu au Journal officiel."""
    return _deux_etages_journal_officiel("plafond")


def source_plafond_couple_minimum_vieillesse_journal_officiel() -> dict[tuple, float]:
    """Le plafond de ressources d'un couple marié, relu au Journal officiel."""
    return _deux_etages_journal_officiel("plafond_couple")


def source_pension_minimum_avant_1983_journal_officiel() -> dict[tuple, float]:
    """L'AVTS à chacune de ses dates, et la pension minimum de vieillesse
    qu'elle fixe jusqu'au 1er janvier 1983, quand un texte la redit à la même
    date (``scripts/fetch/jorf_avts.py``, ``certifiees``) : par sa notice ou son
    titre depuis 1970, par son article de 1982 au 1er janvier 2003. Après, un
    arrêté puis la caisse n'appliquent qu'un coefficient, et la Cnav garde ces
    dates au niveau ``haute`` (action 138, étape 6)."""
    certifiees = _lire_json("jorf_avts.json", "scripts/fetch/jorf_avts.py")["certifiees"]
    return {(cle.split("|")[1],): valeur["euros"]
            for cle, valeur in sorted(certifiees.items()) if cle.startswith("avts|")}


def source_pension_minimum_avant_1983_cnav() -> dict[tuple, float]:
    """L'AVTS à chacune des dates que la Cnav date, depuis l'ordonnance du
    2 février 1945 qui en fait la pension minimum de vieillesse, hors les dates
    que le Journal officiel redit. Niveau ``haute``."""
    datee = _lire_json("cnav_avts.json", "scripts/fetch/cnav_avts.py")["datee"]
    try:
        relues = set(source_pension_minimum_avant_1983_journal_officiel())
    except SourceAbsente:
        relues = set()
    return {(jour,): valeur for jour, valeur in sorted(
                (cle.split("|")[1], valeur) for cle, valeur in datee.items()
                if cle.startswith("avts|"))
            if jour >= "1945-01-01" and (jour,) not in relues}


def source_avts_cnav() -> dict[tuple, float]:
    """Le premier étage : l'allocation aux vieux travailleurs salariés, depuis
    la loi du 14 mars 1941. Niveau ``haute``."""
    return _deux_etages_cnav("serie_avts")


def source_allocation_supplementaire_cnav() -> dict[tuple, float]:
    """Le second étage : l'allocation supplémentaire d'un allocataire, depuis
    1956. Niveau ``haute``."""
    return _deux_etages_cnav("serie_as_seul")


def source_allocation_supplementaire_menage_cnav() -> dict[tuple, float]:
    """L'allocation supplémentaire de deux allocataires, depuis juillet 1982.
    Niveau ``haute``."""
    return _deux_etages_cnav("serie_as_couple")


def source_plafond_minimum_vieillesse_cnav() -> dict[tuple, float]:
    """Le plafond de ressources d'une personne seule, depuis 1956. Niveau ``haute``."""
    return _deux_etages_cnav("serie_plafond_seul")


def source_plafond_couple_minimum_vieillesse_cnav() -> dict[tuple, float]:
    """Le plafond de ressources d'un couple marié, depuis 1956. Niveau ``haute``."""
    return _deux_etages_cnav("serie_plafond_couple")


def source_plafond_majoration_reversion_cnav() -> dict[tuple, float]:
    """Le plafond trimestriel de la majoration de 11,1 % (D. 353-4), par la Cnav.

    L'article n'en écrit que la valeur de 2010 ; le barème de la caisse porte
    chaque revalorisation depuis. Niveau ``haute``.
    """
    serie = _lire_json("cnav_reversion.json",
                       "scripts/fetch/cnav_reversion.py")["serie_plafond"]
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_limite_cumul_reversion_cnav() -> dict[tuple, float]:
    """La limite forfaitaire de cumul de la réversion d'avant juillet 2004
    (D. 355-1), par la Cnav : 73 % du maximum des pensions depuis décembre
    1982, que le récupérateur confronte au barème du maximum. Niveau ``haute``.
    """
    serie = _lire_json("cnav_reversion.json",
                       "scripts/fetch/cnav_reversion.py")["serie_limite"]
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_majoration_forfaitaire_enfant_reversion_cnav() -> dict[tuple, float]:
    """La majoration forfaitaire de la réversion par enfant à charge (L. 353-5,
    R. 353-11), par la Cnav, portée à l'année ; le récupérateur a vérifié les
    deux montants de l'article. Niveau ``haute``.
    """
    serie = _lire_json("cnav_reversion.json",
                       "scripts/fetch/cnav_reversion.py")["serie_enfant"]
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def source_minimum_garanti_reference() -> dict[tuple, float]:
    """Traitement de référence du minimum garanti, par le service qui le sert.

    L'article L. 17 le définit comme le traitement de l'indice majoré 227 au
    1er janvier 2004, revalorisé comme les pensions. Le Service des retraites de
    l'État publie les deux bornes de cette chaîne — l'ancre et le montant
    courant, daté —, et c'est lui qui liquide : ce n'est pas une transcription
    du barème, c'est le barème opposé à l'assuré.

    L'ancre de 2004 se trouve ainsi confirmée par un TROISIÈME chemin, après le
    produit 227 × point d'indice que ``controle_vraisemblance_minimum_garanti``
    refait déjà. Les années intermédiaires ne sont pas publiées et restent
    transcrites.
    """
    serie = _serie_json("sre_minimum_garanti.json",
                        "scripts/fetch/sre_minimum_garanti.py")
    return {(annee,): valeur for annee, valeur in sorted(serie.items())}


def _salaires_forfaitaires_marins(niveau: str) -> dict[tuple, float]:
    """Les montants de la série des marins que le récupérateur range à ``niveau``."""
    donnees = _lire_json("jorf_salaires_forfaitaires_marins.json",
                         "scripts/fetch/jorf_salaires_forfaitaires_marins.py")
    niveaux = donnees.get("niveaux", {})
    return {
        tuple(cle.split("|")): valeur
        for cle, valeur in sorted(donnees["serie"].items())
        if niveaux.get(cle, "certifiee") == niveau
    }


def source_salaires_forfaitaires_marins() -> dict[tuple, float]:
    """Les salaires forfaitaires des marins, par catégorie et par année, au JORF.

    Cotisations et pensions des marins sont assises sur un salaire FORFAITAIRE
    par catégorie de fonction à bord, non sur la rémunération réelle. Le
    *Journal officiel* en est le producteur : un décret, puis un arrêté
    « portant majoration des salaires forfaitaires » publie les vingt
    montants ; ``scripts/fetch/jorf_salaires_forfaitaires_marins.py`` les lit
    dans l'index du dépôt depuis 2008, de 1948 à 2007 dans les transcriptions
    du Journal officiel, imprimé puis électronique
    (``data/reference/textes/apportes/``), et retient la grille en vigueur au
    1er juillet. Ici, les montants que la chaîne des textes établit sans doute.
    """
    return _salaires_forfaitaires_marins("certifiee")


def source_salaires_forfaitaires_marins_haute() -> dict[tuple, float]:
    """Les salaires forfaitaires des marins qu'un texte non lu peut avoir
    changés avant le 1er juillet : 1949 et 1950 (``NIVEAUX`` du récupérateur,
    qui dit lequel)."""
    return _salaires_forfaitaires_marins("haute")


def source_salaires_forfaitaires_marins_moyenne() -> dict[tuple, float]:
    """Les salaires forfaitaires des marins dont le montant même reste en
    doute : 1948, où la grille ne vaut au 1er juillet que pour la pêche ; la
    9e catégorie de 1983, imprimée avec une coquille."""
    return _salaires_forfaitaires_marins("moyenne")


ENTETE_SALAIRES_FORFAITAIRES = (
    "# Salaires forfaitaires des marins, par catégorie et par année",
    "# source_id: jorf_salaires_forfaitaires_marins",
    "# unite: euros courants par an",
    "#",
    "# Cotisations et pensions des marins ne sont pas assises sur le salaire",
    "# réel mais sur un SALAIRE FORFAITAIRE fixé par catégorie de fonction à",
    "# bord — vingt catégories, de l'apprenti à la vingtième — dont le",
    "# montant est fixé par arrêté (décret n° 2020-649, réécrivant le décret",
    "# n° 48-1709). Chaque arrêté est lu dans l'index JORF du dépôt — les",
    "# décrets et arrêtés de 1948 à 2007, au Journal officiel imprimé puis",
    "# électronique, dans leurs transcriptions (data/reference/textes/apportes/) —,",
    "# et la grille retenue pour une année est celle en vigueur au 1er juillet,",
    "# en euros au centime : le franc de 1960 vaut cent anciens francs, l'euro",
    "# 6,55957 francs.",
    "#",
    "# 1951 manque : sa grille du 1er juillet est dans un texte que le dépôt ne",
    "# lit pas encore. Les montants de 1949 et 1950 sont `haute`, un",
    "# texte non lu pouvant les avoir changés avant le 1er juillet ; ceux de 1948",
    "# et la 9e catégorie de 1983, `moyenne` (le récupérateur dit pourquoi,",
    "# `NIVEAUX`).",
    "#",
    "# Une carrière saisie porte un revenu, pas une fonction à bord : le",
    "# moteur range le marin, chaque année, dans la catégorie dont le forfait",
    "# est le plus proche de son revenu annualisé — convention nommée dans",
    "# la fiche `marins` —, et cotise comme il liquide sur ce forfait. Une",
    "# année sans grille prend la grille lue la plus proche, ramenée par le",
    "# salaire moyen (estimee).",
    "#",
    "# Écrit par scripts/verifier_donnees.py --appliquer depuis",
    "# data/brut/jorf_salaires_forfaitaires_marins.json.",
)


#: Part de la cotisation d'assurances sociales d'avant 1967 que le modèle
#: attribue à la vieillesse : celle que l'ordonnance du 21 août 1967 lui a
#: donnée en séparant les branches — 8,5 points sur 21 (3 + 5,5 pour la
#: vieillesse, 6 + 15 en tout au 1er octobre 1967, décret n° 67-803).
PART_VIEILLESSE_AVANT_1967 = 8.5 / 21.0
_TAUX_AVANT_1967 = re.compile(
    r"^(\d\d)/(\d\d)/(19[4-6]\d)\s*([\d,]+)%\s*([\d,]+)%\s*([\d,]+)%", re.M
)


def source_taux_avant_1967() -> dict[tuple, float]:
    """Le régime général avant 1967 : la cotisation d'assurances sociales, et sa
    part vieillesse par convention.

    Avant l'ordonnance du 21 août 1967, la cotisation des assurances sociales
    couvrait maladie, maternité, invalidité, vieillesse et décès d'un seul
    taux, et aucun texte n'en isolait la part vieillesse. Le tableau « Taux de
    cotisation vieillesse des assurances sociales (maladie et vieillesse) du
    régime général (1945-1967) » du document du COR « L'évolution des
    paramètres du régime de la CNAV » (d'après la Cnav) date chaque taux et
    son texte : 6 % salarié et 6 % employeur au 1er janvier 1945 (ordonnance
    du 30 décembre 1944), 6 % et 10 % au 1er janvier 1947, 12,5 % employeur
    en 1959, 13,5 % en 1961, 14,25 % en 1962, 15 % au 1er septembre 1966.

    La part vieillesse est une CONVENTION, nommée et unique : la part que
    l'ordonnance de 1967 a donnée à la vieillesse en séparant les branches
    (8,5 points sur 21). Elle vaut 4,86 % en 1945, 6,48 % de 1947 à 1958,
    7,49 % en 1959, 7,89 % en 1961, 8,20 % en 1962, 8,50 % en 1966 — la
    cotisation de 1966 retrouve exactement celle du 1er octobre 1967. La
    Cnav, elle, retient « un taux de 9 % » pour les périodes antérieures au
    1er octobre 1967 dans ses calculs de validation. Niveau ``estimee``, parce
    que la convention n'est pas un texte ; les taux globaux, eux, sont datés.
    """
    chemin = BRUT / "sites_institutionnels" / "cor_parametres_cnav_2009.pdf"
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent (lancer scripts/fetch/sites_institutionnels.py)"
        )
    sys.path.insert(0, str(RACINE / "scripts" / "fetch"))
    from lecture_pdf import texte_pdf  # noqa: E402

    texte = texte_pdf(chemin.read_bytes()).replace("\u202f", " ")
    bornes: list[tuple[int, int, float, float]] = []
    for jour, mois, annee, salarie, _, employeur in _TAUX_AVANT_1967.findall(texte):
        bornes.append((int(annee), int(mois), float(salarie.replace(",", ".")),
                       float(employeur.replace(",", "."))))
    if not bornes:
        raise SourceAbsente(f"{chemin} : tableau des taux 1945-1967 introuvable")
    bornes.sort()
    valeurs: dict[tuple, float] = {}
    for annee in range(1945, 1967):
        # Le taux en vigueur au 1er janvier ; l'année 1966 prend celui du
        # 1er septembre, qui est celui que 1967 reconduit.
        en_vigueur = [b for b in bornes if (b[0], b[1]) <= (annee, 12)]
        if not en_vigueur:
            continue
        _, _, salarie, employeur = en_vigueur[-1]
        total = (salarie + employeur) / 100.0 * PART_VIEILLESSE_AVANT_1967
        valeurs[("regime_general", str(annee), "taux_plafonne")] = total
        valeurs[("regime_general", str(annee), "part_salariale")] = salarie / (salarie + employeur)
        valeurs[("regime_general", str(annee), "taux_deplafonne")] = 0.0
        valeurs[("regime_general", str(annee), "part_salariale_deplafonnee")] = 0.0
        valeurs[("msa_salaries", str(annee), "taux_plafonne")] = total
        valeurs[("msa_salaries", str(annee), "part_salariale")] = salarie / (salarie + employeur)
    return valeurs


#: La dernière année du plafond que l'INSEE porte au dépôt. À relever quand sa
#: série porte la suivante : le Journal officiel la lui laisse alors.
DERNIERE_ANNEE_DU_PLAFOND_INSEE = 2026


def source_plafond_journal_officiel() -> dict[tuple, float]:
    """Plafond de la Sécurité sociale d'avant 2002, dans les décrets qui le fixent.

    Et celui de l'année que l'arrêté fixe avant que l'INSEE n'en publie les
    premiers mois : 2027, 4 075 € par mois (arrêté du 18 novembre 2026).

    Le plafond n'est pas une statistique, c'est un décret : le *Journal
    officiel* en est le producteur, et la base JORF de la DILA le porte. Les
    années 2002 et suivantes viennent de l'INSEE, qui publie le plafond mensuel
    et l'emporte pour cette période ; celles d'avant venaient d'OpenFisca, une
    transcription tierce plafonnée à ``haute``.

    La chaîne des décrets est complète depuis 1963, mais leur RÉDACTION ne l'est
    pas : le récupérateur ne rend que les années dont il a lu le montant, jamais
    une année reconduite ni une année calculée à partir d'un taux. Sa
    documentation les recense une à une.
    """
    serie = _serie_json("jorf_plafond_securite_sociale.json",
                        "scripts/fetch/jorf_plafond_securite_sociale.py")
    derniere = DERNIERE_ANNEE_DU_PLAFOND_INSEE
    try:
        derniere = max([derniere, *(int(annee) for annee, in source_plafond())])
    except SourceAbsente:
        pass
    return {
        (annee,): round(valeur)
        for annee, valeur in sorted(serie.items())
        if int(annee) < 2002 or int(annee) > derniere
    }


def source_plafond_ancien() -> dict[tuple, float]:
    """Plafond de la Sécurité sociale d'avant 2002, par OpenFisca-France.

    Bornée à 2001 : au-delà, le plafond publié par l'INSEE est une source
    primaire, qui l'emporte. Les années 2002-2026 servent de contrôle croisé
    entre les deux, sans être versées ici.

    Elle s'efface AUSSI devant le *Journal officiel*, pour les années qu'il
    porte. Non que l'appliquer d'abord et laisser la certification l'écraser
    ensuite donnerait un autre fichier — l'ordre de la liste suffirait —, mais
    parce que le JOURNAL DE CERTIFICATION consignerait alors soixante et onze
    valeurs versées au niveau ``haute`` quand le fichier n'en porterait que
    cinquante-neuf. Une trace qui décrit autre chose que ce qui a été écrit ne
    vaut rien, et c'est un test qui l'a dit.
    """
    serie = _serie_json("openfisca_plafond.json", "scripts/fetch/openfisca_plafond.py")
    try:
        lues = set(source_plafond_journal_officiel())
    except SourceAbsente:
        lues = set()
    return {
        (annee,): round(valeur)
        for annee, valeur in sorted(serie.items())
        if int(annee) < 2002 and (annee,) not in lues
    }


def _contributions_employeur(nom: str) -> dict[str, float]:
    """Une des quatre séries de contribution employeur publique."""
    chemin = BRUT / "contribution_employeur_public.json"
    if not chemin.exists():
        raise SourceAbsente(
            f"{chemin} absent "
            "(lancer scripts/fetch/contribution_employeur_public.py)"
        )
    return json.loads(chemin.read_text(encoding="utf-8"))["series"][nom]


def source_employeur_etat_appele() -> dict[tuple, float]:
    """Contribution employeur de l'État appelée depuis 2006, agents civils.

    Fiche « Historique des taux de cotisations » du Service des retraites de
    l'État, qui appelle la cotisation : source PRIMAIRE, donc certifiable. Le
    script de récupération la recoupe année par année contre la transcription
    OpenFisca des mêmes décrets.
    """
    return {
        (annee, "fonction_publique_etat"): taux
        for annee, taux in sorted(
            _contributions_employeur("fonction_publique_etat_explicite").items())
    }


def source_employeur_etat_implicite() -> dict[tuple, float]:
    """Taux de cotisation employeur IMPLICITE de l'État, 1995-2005.

    Reconstitution publiée par l'annexe « pensions » au projet de loi de
    finances pour 2011, transcrite par OpenFisca. Deux raisons de ne pas
    dépasser `haute` : ce n'est pas le producteur qui la sert, et ce n'est pas
    un taux appelé mais une simulation du compte du régime, sur un périmètre
    plus étroit que celui du CAS.
    """
    return {
        (annee, "fonction_publique_etat"): taux
        for annee, taux in sorted(
            _contributions_employeur("fonction_publique_etat_implicite").items())
    }


def source_employeur_public_texte() -> dict[tuple, float]:
    """Taux employeur qu'aucune transcription machine ne porte, saisis du décret.

    Le décret n° 2025-86 du 30 janvier 2025 programme quatre marches de trois
    points pour la CNRACL — 34,65 % en 2025, puis 37,65 %, 40,65 % et 43,65 % —
    quand la transcription d'OpenFisca s'arrête à la première. Les ignorer
    revenait à prolonger le taux de 2025 au niveau ``estimee``, c'est-à-dire à
    ne pas voir une hausse déjà publiée au *Journal officiel*.

    Saisies depuis le texte, ni transcrites par un tiers ni recoupées : niveau
    ``moyenne``, comme le taux d'appel Agirc-Arrco.
    """
    charge = _lire_json("contribution_employeur_public.json",
                        "scripts/fetch/contribution_employeur_public.py")
    couvertes = _annees_cnracl_du_journal_officiel()
    return {
        (annee, regime): taux
        for cle, taux in sorted(charge.get("complements", {}).items())
        for regime, annee in [cle.split("|")]
        if (annee, regime) not in couvertes
    }


def source_employeur_cnracl_jo() -> dict[tuple, float]:
    """Contribution employeur à la CNRACL, lue dans le décret qui la fixe.

    Article 5 II du décret n° 91-613 du 28 juin 1991, dont la base LEGI garde
    vingt versions datées : « Le taux de la contribution sur les traitements
    […] est fixé à 31,65 % ». Elle couvre 1993 à 2028 — y compris les trois
    marches que le décret du 30 janvier 2025 programme jusqu'en 2028, et que le
    dépôt tenait pour une saisie.

    Le I du même article porte la RETENUE de l'agent, et la contribution
    supplémentaire qui suit le II est un autre prélèvement : ni l'un ni l'autre
    n'entre ici.

    Elle couvre aussi 1984-1988. L'avant-1993 n'était pas hors de portée : il
    était cherché dans les décrets modificatifs — qui ne portent qu'un
    remplacement — au lieu de l'article 3 du décret de 1947, qu'ils modifiaient
    et dont la base garde les versions datées. Le récupérateur n'en rend que les
    années dont la chaîne est sûre ; voir sa documentation.
    """
    serie = _serie_json("dila_legi_cnracl.json", "scripts/fetch/dila_legi_cnracl.py")
    return {(annee, "cnracl"): taux for annee, taux in sorted(serie.items())}


def _annees_cnracl_du_gestionnaire() -> set[tuple]:
    try:
        return set(source_employeur_cnracl_gestionnaire())
    except SourceAbsente:
        return set()


def _annees_cnracl_du_journal_officiel() -> set[tuple]:
    try:
        return set(source_employeur_cnracl_jo())
    except SourceAbsente:
        return set()


def source_employeur_cnracl() -> dict[tuple, float]:
    """Contribution employeur à la CNRACL, depuis 1948.

    La fonction publique territoriale et hospitalière n'a jamais eu le problème
    de l'État : ses employeurs cotisent à une caisse, dont le taux est fixé par
    décret depuis 1947. Transcription OpenFisca des décrets et des barèmes de la
    Caisse des dépôts : niveau `haute`.

    Elle ne garde que ce que le *Journal officiel* ne rend pas — les années
    d'avant 1993, dont les taux sont dans les décrets abrogés que celui de 1991
    a remplacés.
    """
    couvertes = _annees_cnracl_du_journal_officiel() | _annees_cnracl_du_gestionnaire()
    return {
        (annee, "cnracl"): taux
        for annee, taux in sorted(_contributions_employeur("cnracl").items())
        if (annee, "cnracl") not in couvertes
    }


def source_employeur_cnracl_gestionnaire() -> dict[tuple, float]:
    """Contribution employeur de la CNRACL, chez qui gère le régime.

    La documentation juridique de la CNRACL — `juris-cnracl.retraites.fr`, que
    la Caisse des dépôts tient pour les employeurs territoriaux et hospitaliers
    — publie l'historique des taux par période, du 19 septembre 1947 à
    aujourd'hui. La Caisse GÈRE la CNRACL : c'est le producteur, et non une
    transcription tierce, d'où le niveau `certifiee` là où OpenFisca plafonnait
    à `haute`.

    Comme la source OpenFisca qu'elle remplace, elle ne garde que ce que le
    *Journal officiel* ne rend pas : entre le texte et le tableau de celui qui
    l'applique, c'est le texte qui l'emporte — critère 1 de `data/sources.yaml`.

    Les deux sources se sont accordées sur les soixante-dix-neuf années, au
    centième de point près, le 22 septembre 2026 : ce qui change n'est donc pas
    un chiffre, c'est ce qu'on peut en dire.
    """
    serie = _serie_json("juris_cnracl_taux.json",
                        "scripts/fetch/juris_cnracl_taux.py")
    couvertes = _annees_cnracl_du_journal_officiel()
    return {
        (cle.split("|")[1], "cnracl"): taux
        for cle, taux in serie.items()
        if cle.startswith("contribution|")
        and (cle.split("|")[1], "cnracl") not in couvertes
    }


def source_employeur_sncf_textes() -> dict[tuple, float]:
    """Contribution employeur de la SNCF, lue dans ses deux textes.

    T1 est arrêté chaque année et publié au *Journal officiel* ; T2 est au IV de
    l'article 2 du décret n° 2007-1056, que la base LEGI garde daté. Leur somme
    est ce que l'entreprise verse, et elle n'est lisible que là où ses deux
    termes le sont — c'est-à-dire de 2007 à 2011, le décret cessant ensuite de
    chiffrer T2 pour le faire évoluer par formule.

    Le T1 retenu est le DÉFINITIF de l'année, arrêté l'exercice une fois connu,
    non le provisionnel appelé en décembre : les deux diffèrent de six dixièmes
    de point en 2018.
    """
    serie = _serie_json("sncf_contribution_employeur.json",
                        "scripts/fetch/sncf_contribution_employeur.py")
    return {
        (cle.split("|")[1], "sncf"): taux
        for cle, taux in sorted(serie.items())
        if cle.startswith("taux|")
    }


def _annees_sncf_des_textes() -> set[tuple]:
    try:
        return set(source_employeur_sncf_textes())
    except SourceAbsente:
        return set()


def _employeur_du_journal_officiel(regime: str) -> dict[tuple, float]:
    """Une des séries lues dans les textes par ``dila_legi_contribution_employeur``."""
    charge = _lire_json("dila_contribution_employeur.json",
                        "scripts/fetch/dila_legi_contribution_employeur.py")
    return {
        (annee, regime): taux
        for annee, taux in sorted(charge["series"].get(regime, {}).items())
    }


def source_employeur_etat_militaires() -> dict[tuple, float]:
    """Contribution de l'État pour ses MILITAIRES, 2006-2026.

    Le 1° de l'article L. 61 du code des pensions porte deux taux, un pour les
    personnels civils et un pour les militaires ; le premier vient de la fiche
    du Service des retraites de l'État, le second des décrets qui le fixent,
    lus dans la base LEGI par ``dila_legi_contribution_employeur`` : 100 % en
    2006, 126,07 % depuis 2013. Le texte, et non la fiche du service, qui
    porte 106,83 % pour 2010 là où le décret n° 2010-53 fixe 108,63 %.
    """
    return {(annee,): taux for (annee, _), taux
            in _employeur_du_journal_officiel("fonction_publique_etat_militaires").items()}


def source_employeur_ratp() -> dict[tuple, float]:
    """Contribution de la RATP à la caisse de son personnel, 2007-2025.

    Arrêtés annuels pris pour l'article 2 du décret n° 2005-1637 du 26 décembre
    2005 : « le taux définitif de la cotisation à la charge de la Régie autonome
    des transports parisiens […] est fixé à 19,43 % pour l'exercice 2024 ». Le
    taux retenu est le DÉFINITIF de l'exercice, non le provisionnel appelé
    d'avance, et l'arrêté modificatif du 23 juin 2020 l'emporte sur celui qu'il
    corrige.

    Ce que ce taux n'est pas : les droits spécifiques du régime, que l'État
    finance jusqu'à 45 000 agents (article 4 du même décret), n'y sont pas. Un
    taux d'employeur, non un taux d'équilibre.
    """
    return _employeur_du_journal_officiel("ratp")


def source_employeur_ieg() -> dict[tuple, float]:
    """Contribution des employeurs à la CNIEG, 2005-2020.

    Arrêtés annuels pris pour l'article 3 du décret n° 2005-278 du 24 mars
    2005, qui approuvent la délibération du conseil d'administration de la
    caisse « établissant à 29,70 % le taux définitif de la cotisation à la
    charge des employeurs […] pour l'exercice 2020 ».

    La série s'arrête à 2020 parce que le texte cesse de chiffrer : l'arrêté du
    29 décembre 2021 remplace la fixation annuelle par une formule, et un taux
    qui évolue par renvoi n'est écrit nulle part. Même mur que la composante T2
    de la SNCF.
    """
    return _employeur_du_journal_officiel("ieg")


def source_employeur_sncf_avant_2007() -> dict[tuple, float]:
    """Contribution employeur de la SNCF avant la réforme de 2007, 1992-2006.

    « Le taux de la cotisation d'assurance vieillesse due pour le personnel en
    activité relevant du régime spécial […] est fixé à 36,29 p. 100, soit
    28,44 p. 100 à la charge de l'employeur et 7,85 p. 100 à la charge de
    l'agent » — II de l'article 8 du décret n° 91-613 du 28 juin 1991, abrogé
    le 29 juin 2007 par le décret qui institue les composantes T1 et T2.

    2007 n'est pas rendue : l'arrêté qui fixe T1 « pour l'année 2007 » date
    l'exercice entier, et le dépôt porte déjà cette année-là au titre de la
    somme T1 + T2.
    """
    return _employeur_du_journal_officiel("sncf")


def source_employeur_mines() -> dict[tuple, float]:
    """Cotisation de l'exploitant au régime minier, 1984-2026.

    Article 52 du décret n° 46-2769 du 27 novembre 1946 jusqu'en 1992 — « la
    cotisation de l'exploitant est fixée à 7,75 p. 100 des salaires » —, puis
    article 90 du même décret, qui reprend le 1er janvier 1993 : « à hauteur de
    15,60 %, soit 7,75 % à la charge des employeurs et 7,85 % à la charge des
    salariés ». Le taux n'a pas bougé en quarante-trois ans.

    Deux choses n'y sont pas. La contribution de l'État, « une cotisation
    correspondant à 22 % des salaires » plus un complément d'équilibre, qui
    pèse près de trois fois celle de l'exploitant mais n'est pas une cotisation
    d'employeur. Et les 1,6 % dus depuis 1991 sur la TOTALITÉ des rémunérations :
    la fiche du régime a une assiette plafonnée, où ils ne trouveraient pas leur
    place.
    """
    return _employeur_du_journal_officiel("mines")


def source_employeur_opera() -> dict[tuple, float]:
    """Contribution de l'Opéra national de Paris à sa caisse, 1992-2026.

    II de l'article 6 du décret n° 91-613 du 28 juin 1991, qui fixe « le taux de
    la contribution mentionnée au 2° de l'article 4 du décret du 5 avril 1968 ».
    Cette contribution est, aux termes de l'article qu'il vise, « égale à un
    pourcentage des rémunérations soumises à retenues pour pension » : la même
    assiette que la retenue de l'agent, ce qui rend leur somme lisible.
    """
    return _employeur_du_journal_officiel("opera_de_paris")


def source_employeur_comedie_francaise() -> dict[tuple, float]:
    """Contribution de la Comédie-Française à sa caisse, 1992-2026.

    II de l'article 7 du décret n° 91-613 du 28 juin 1991, jumeau de l'article 6
    et renvoyant de la même façon au 2° de l'article 4 du décret n° 68-960 du
    11 octobre 1968.
    """
    return _employeur_du_journal_officiel("comedie_francaise")


def source_employeur_fspoeie() -> dict[tuple, float]:
    """Contribution de l'employeur au FSPOEIE, le régime des ouvriers de
    l'État, 2000-2026.

    Le tableau des taux de contribution employeur du jaune pensions annexé au
    PLF 2027 (tableau 14), lu par ``scripts/fetch/sre_jaune_pensions.py`` :
    24 % jusqu'en 2008, 27, 30 et 33 % de 2009 à 2011 (décret n° 2008-1328),
    puis un taux arrimé à celui d'un non-cadre du privé, 35,01 % depuis 2019.
    Le document est celui de l'État qui fixe ce taux, avec la Caisse des dépôts
    qui gère le fonds. La subvention d'équilibre des ministères n'y est pas,
    comme le dit sa note : ce n'est pas une cotisation d'employeur.
    """
    tables = _lire_json("sre_jaune_pensions_2027.json",
                        "scripts/fetch/sre_jaune_pensions.py")["tables"]
    return {
        (annee, "fspoeie"): float(taux["fspoeie"])
        for annee, taux in sorted(tables["taux_employeur"].items())
    }


def source_employeur_fspoeie_avant_2000() -> dict[tuple, float]:
    """Contribution de l'employeur au FSPOEIE avant le jaune, 1983-1999.

    Le IV de l'article 28 du décret n° 65-836 du 24 septembre 1965 : « le taux
    de la contribution de l'Etat est fixé à 9 % des mêmes émoluments », depuis
    le décret n° 82-301, pour les rémunérations dues à compter du 1er avril
    1982. Puis les décrets qui fixent ce taux à côté de l'article : 10,34 % à
    compter du 1er février 1991 (n° 91-239, article 3), 24 % à compter du
    1er janvier 1999 (n° 98-1169, article 1er). Lus dans la base LEGI par
    ``dila_legi_contribution_employeur``, au 1er janvier : 1991 garde 9 %, et
    1982 n'est pas rendue, la base ne gardant aucune version de l'article
    d'avant le décret de 1982. Ce sont les deux dates que le texte du jaune
    donne sans leur jour : « fixé en 1991 à 10,34 % », « porté à 24 % en
    1999 ».
    """
    return _employeur_du_journal_officiel("fspoeie")


def _employeurs_des_chemins_de_fer_secondaires(depuis: int, jusqu: int) -> dict[tuple, float]:
    """La part des employeurs de la caisse autonome mutuelle des chemins de fer
    secondaires au 1er janvier de chaque année : la somme de ce que versent
    l'exploitant (majoration de 1970 comprise), les collectivités concédantes et
    l'État, lue dans la version de la fiche `cotisation_chemins_fer_secondaires`
    en vigueur ce jour-là (ses bornes sont au jour du versement du salaire). La
    même assiette que la retenue de l'agent, plafonnée jusqu'en 1942."""
    import yaml

    fiche = yaml.safe_load((REFERENCE / "regles" / "cotisation_chemins_fer_secondaires.yaml")
                           .read_text(encoding="utf-8"))
    serie = {}
    for annee in range(depuis, jusqu + 1):
        jour = date(annee, 1, 1)
        for version in fiche["versions"]:
            debut, fin = version["bornes"]["revenu.annee"]
            if (debut is None or debut <= jour) and (fin is None or jour < fin):
                break
        else:
            continue
        parametres = version["contenu"].get("parametres") or {}
        if "taux_exploitant" not in parametres:
            continue
        taux = somme_ordonnee([
            parametres["taux_exploitant"], parametres.get("majoration_exploitant", 0.0),
            parametres.get("taux_collectivites_concedantes",
                           parametres.get("taux_autorites_concedantes", 0.0)),
            parametres.get("taux_etat", parametres.get("taux_etat_au_moins", 0.0))])
        serie[(str(annee), "chemins_fer_secondaires")] = round(taux, 6)
    return serie


def source_employeur_chemins_fer_secondaires_avant_1955() -> dict[tuple, float]:
    """L'exploitant et l'État, 1923-1954 : les taux de l'article 7 de la loi du
    22 juillet 1922 (6 %, 6,5 % en 1930, 7 % en 1933), majorés de 3 points depuis
    le 28 décembre 1942 (loi du 18 novembre 1942, article 6, puis ordonnance du
    29 novembre 1944, article 8) ; l'État verse « au moins » 1 % (article 8), que
    la série prend pour ce qu'il est, un plancher : d'où son niveau `haute`, et
    non `certifiee`."""
    return _employeurs_des_chemins_de_fer_secondaires(1923, 1954)


def source_employeur_chemins_fer_secondaires() -> dict[tuple, float]:
    """L'exploitant, les collectivités concédantes et l'État, 1955-2012 : au
    1er janvier 1955, le décret n° 54-953 (13 %, 8 % et 8 %) ; depuis le 5 avril
    1955, la loi n° 55-359, article 49 (11 %, 2 % et 8 %) ; 0,20 point de plus
    pour l'exploitant depuis le 1er août 1970 (décret n° 70-685) ; 12,60 % en 1974
    (décret n° 74-171), 13 % en 1977 (décret n° 77-171), 14,60 % depuis le
    1er février 1991 (décret n° 91-227), 2 % et 8 % des collectivités et de
    l'État au décret n° 91-613 (article 12). Jusqu'en 1992 : depuis le 1er
    octobre 1992, l'État verse la différence entre les dépenses et les recettes
    de la caisse (D. 715-4), non plus 8 % des salaires, et L. 715-1 ne nomme
    plus les collectivités ; la série s'arrête là, et le modèle prolonge le
    dernier taux au niveau `estimee`."""
    return _employeurs_des_chemins_de_fer_secondaires(1955, 1992)


def source_employeur_sncf() -> dict[tuple, float]:
    """Contribution employeur de la SNCF, T1 + T2, 2007-2018.

    T1 est calée sur ce que coûteraient les mêmes salariés au régime général et
    aux complémentaires du privé ; T2 finance les droits spécifiques du régime
    et son déséquilibre démographique. Leur somme est ce que l'entreprise verse.

    Transcription OpenFisca : elle ne garde que les années dont les textes ne
    portent pas les deux composantes.
    """
    couvertes = _annees_sncf_des_textes()
    return {
        (annee, "sncf"): taux
        for annee, taux in sorted(_contributions_employeur("sncf").items())
        if (annee, "sncf") not in couvertes
    }


# ---------------------------------------------------------------------------
# Contrôles de certification
# ---------------------------------------------------------------------------


#: Les mesures du jaune pensions qui sont des effectifs ou des euros, donc des
#: entiers ; les autres — durées en trimestres, proportions — sont des
#: décimaux. Deux certifications sur le même fichier, parce qu'un format
#: unique écrirait « 404478.000 » ou « 27 ».
MESURES_JAUNE_ENTIERES = frozenset({"effectif", "beneficiaires", "gain_mensuel_eur", "departs"})


def _valeurs_jaune() -> dict[tuple, float]:
    """Les quatre tableaux du jaune pensions, à plat : l'édition annexée au
    PLF 2027 (``scripts/fetch/sre_jaune_pensions.py``, édition par défaut).

    Clé : (tableau, ligne, population, mesure). Dans A-7 la ligne est la
    bonification et la mesure ``beneficiaires`` ou ``duree_trimestres`` —
    plus une ligne ``ensemble`` qui porte l'``effectif`` du régime ; dans le
    tableau 50 la ligne est la colonne du document (une bonification, ou
    ``ensemble``) et la mesure le bloc (``proportion``, ``gain_trimestres``,
    ``gain_mensuel_eur``) ; dans B-1 la ligne est celle du document et la
    mesure ``departs`` ; dans B-22, comme dans A-7, la ligne est la
    bonification, ou ``ensemble`` pour l'``effectif``. Une cellule « n.d. »
    n'est pas une valeur : elle n'entre pas.
    """
    tables = _lire_json("sre_jaune_pensions_2027.json",
                        "scripts/fetch/sre_jaune_pensions.py")["tables"]
    valeurs: dict[tuple, float] = {}
    a7 = tables["A-7"]
    for population, valeur in a7["effectif"].items():
        if valeur is not None:
            valeurs[("A-7", "ensemble", population, "effectif")] = float(valeur)
    for code, table in a7["bonifications"].items():
        for mesure in ("beneficiaires", "duree_trimestres"):
            for population, valeur in table[mesure].items():
                if valeur is not None:
                    valeurs[("A-7", code, population, mesure)] = float(valeur)
    for bloc, populations in tables["50"].items():
        for population, colonnes in populations.items():
            for colonne, valeur in colonnes.items():
                if valeur is not None:
                    valeurs[("50", colonne, population, bloc)] = float(valeur)
    for ligne, contenu in tables["B-1"].items():
        for population, valeur in contenu["valeurs"].items():
            if valeur is not None:
                valeurs[("B-1", ligne, population, "departs")] = float(valeur)
    # Le tableau B-22, lu avec les référents : la ligne est la bonification,
    # ou ``ensemble`` pour l'effectif de pensions.
    for population, ligne, _, mesure, valeur in _referents_jaune(tables)["B-22"]:
        if valeur is not None:
            valeurs[("B-22", ligne, population, mesure)] = float(valeur)
    return dict(sorted(valeurs.items()))


def source_pap_plf_2026() -> dict[tuple, float]:
    """Les projets annuels de performances du PLF 2026, lus dans leurs PDF.

    Clé (annee, regime, poste), celle de ``pap_regimes_subventionnes.csv``.
    Le PAP transcrit les données des caisses : niveau ``haute``, et les
    lignes que le lecteur ne sait pas lire — les âges moyens de départ,
    écrits en années et mois sur trois lignes enchevêtrées — gardent leur
    niveau de saisie.
    """
    serie = _serie_json("pap_plf_2026.json", "scripts/fetch/pap_plf_2026.py")
    valeurs: dict[tuple, float] = {}
    for cle, valeur in serie.items():
        annee, regime, poste = cle.split("|")
        valeurs[(annee, regime, poste)] = float(valeur)
    return dict(sorted(valeurs.items()))


def source_jaune_effectifs() -> dict[tuple, float]:
    """Les effectifs et les euros du jaune pensions : des entiers."""
    return {cle: v for cle, v in _valeurs_jaune().items() if cle[3] in MESURES_JAUNE_ENTIERES}


def source_jaune_taux() -> dict[tuple, float]:
    """Les durées et les proportions du jaune pensions : des décimaux."""
    return {cle: v for cle, v in _valeurs_jaune().items() if cle[3] not in MESURES_JAUNE_ENTIERES}


def _referents_jaune(tables: dict) -> dict[str, list[list]]:
    """Les tableaux référents du JSON du jaune 2027 : par numéro, une liste
    de [population, champ, modalité, indicateur, valeur]."""
    if "referents" not in tables:
        raise SourceAbsente("les référents manquent au JSON du jaune 2027 "
                            "(relancer scripts/fetch/sre_jaune_pensions.py)")
    return tables["referents"]


def source_jaune_referents() -> dict[tuple, float]:
    """Les tableaux référents du jaune pensions annexé au PLF 2027 — le stock
    au 31 décembre 2025 (A-1 à A-6, A-8), le flux de 2025 et ses séries
    (B-1 à B-21) —, lus case par case par
    ``scripts/fetch/sre_jaune_referents.py``. Le B-22, les bonifications du
    flux, va à ``bonifications_jaune.csv``.

    Clé (tableau, population, champ, modalite, indicateur). Une case sans
    objet (« n.d. », « n.p. », le tiret) n'est pas une valeur : elle n'entre
    pas.
    """
    tables = _lire_json("sre_jaune_pensions_2027.json",
                        "scripts/fetch/sre_jaune_pensions.py")["tables"]
    valeurs: dict[tuple, float] = {}
    for tableau, cases in _referents_jaune(tables).items():
        if tableau == "B-22":
            continue
        for population, champ, modalite, indicateur, valeur in cases:
            if valeur is not None:
                valeurs[(tableau, population, champ, modalite, indicateur)] = float(valeur)
    return dict(sorted(valeurs.items()))


#: Les populations du jaune dont le flux donne le traitement des cas types de
#: fonctionnaires, et la caisse de chacune.
CAISSES_DU_TRAITEMENT = {"fpe_civils": "fonction_publique_etat_civile",
                         "fpe_militaires": "fonction_publique_etat_militaire",
                         "cnracl_total": "cnracl"}


def _flux_du_jaune(tableau: str, indicateur: str) -> dict[tuple[str, str], float]:
    """Une série annuelle du flux de droit direct du jaune 2027, clé
    (annee, caisse), pour les caisses de :data:`CAISSES_DU_TRAITEMENT`."""
    return {(modalite, CAISSES_DU_TRAITEMENT[population]): valeur
            for (lu, population, champ, modalite, mesure), valeur
            in source_jaune_referents().items()
            if lu == tableau and mesure == indicateur and champ == "droit_direct"
            and population in CAISSES_DU_TRAITEMENT}


#: L'écart admis entre les deux documents les années qu'ils publient tous
#: deux : 0,9 % chez les militaires en 2018, l'arrondi ailleurs.
ECART_DES_INDICES = 0.01


def source_indice_liquidation() -> dict[tuple, float]:
    """L'indice moyen des pensions de droit direct entrées en paiement dans
    l'année, caisse par caisse, clé (annee, caisse) : le jaune pensions annexé
    au PLF 2027 (tableau B-14) dès qu'il le publie, depuis 2016 ; avant, les
    séries longues de la DGAFP, depuis 2000. De 2016 à 2020, les deux se
    recoupent, ou la certification s'arrête."""
    longues = {(str(ligne["annee"]), ligne["caisse"]): float(ligne["indice"])
               for ligne in _lire_json("dgafp_series_longues.json",
                                       "scripts/fetch/dgafp_series_longues.py")["indices"]}
    jaune = _flux_du_jaune("B-14", "indice_liquidation")
    if not jaune:
        raise SourceAbsente("l'indice de liquidation manque au JSON du jaune 2027 "
                            "(relancer scripts/fetch/sre_jaune_pensions.py)")
    for cle in sorted(longues.keys() & jaune.keys()):
        if abs(longues[cle] / jaune[cle] - 1.0) > ECART_DES_INDICES:
            raise ValueError(f"l'indice de {cle} vaut {longues[cle]:g} à la DGAFP, "
                             f"{jaune[cle]:g} au jaune")
    return dict(sorted({**longues, **jaune}.items()))


def source_part_minimum_garanti() -> dict[tuple, float]:
    """La part des pensions de droit direct de l'année portées au minimum
    garanti, à l'État, clé (annee, caisse) : tableau B-21 du jaune pensions
    annexé au PLF 2027. L'indice de la CNRACL, lui, compte toutes ses pensions :
    sa part n'entre pas."""
    return {cle: valeur
            for cle, valeur in _flux_du_jaune("B-21", "part_minimum_garanti").items()
            if cle[1] != "cnracl"}


def source_jaune_ministeres() -> dict[tuple, float]:
    """La figure 3B du jaune pensions annexé au PLF 2027 : la part des crédits
    de chaque ministère que trace chacune de ses parts, lue sur ses tracés par
    ``scripts/fetch/sre_jaune_ministeres.py``. Clé (annee, ministere, part),
    l'année étant celle des crédits."""
    tables = _lire_json("sre_jaune_pensions_2027.json",
                        "scripts/fetch/sre_jaune_pensions.py")["tables"]
    if "3B" not in tables:
        raise SourceAbsente("la figure 3B manque au JSON du jaune 2027 "
                            "(relancer scripts/fetch/sre_jaune_pensions.py)")
    return {("2027", ministere, part): float(valeur)
            for ministere, parts in tables["3B"]["ministeres"].items()
            for part, valeur in parts.items()}


#: Colonnes-clés qui se trient en NOMBRE et non en texte. Sans elles, la borne
#: « 1000 » d'une tranche de pension tomberait entre « 100 » et « 200 ».
CLES_NUMERIQUES = frozenset({"annee", "date_effet", "generation", "borne_mensuelle",
                             "maturite", "indice_brut"})


def _cle_de_tri(ligne: dict, cles: tuple[str, ...]) -> tuple:
    """La clé d'une ligne, numérique pour les colonnes qui le sont.

    ``date_effet`` est numérique dans certains fichiers (une année décimale) et
    une date ISO dans d'autres (« 1998-07-01 », les relèvements du SMIC) : une
    valeur qui ne se lit pas en nombre se trie comme du texte, et les dates ISO
    se trient ainsi dans l'ordre du temps.
    """
    try:
        return tuple(float(ligne[c]) if c in CLES_NUMERIQUES else ligne[c]
                     for c in cles)
    except ValueError:
        return tuple(ligne[c] for c in cles)


@dataclass(frozen=True)
class Certification:
    """Confrontation d'une série de référence à sa source."""

    nom: str
    chemin: Path
    cles: tuple[str, ...]
    colonne: str
    source: Callable[[], dict[tuple, float]]
    origine: str
    #: Décimales écrites dans le fichier ; ``None`` écrit chaque valeur au
    #: plus court — « 3307 », « 0.57 », « 35.25 » —, pour un fichier dont les
    #: postes n'ont pas tous la même unité.
    decimales: int | None
    tolerance: float
    unite: str = ""
    #: colonnes fixes à renseigner sur les lignes créées de toutes pièces
    gabarit: dict[str, str] = field(default_factory=dict)
    #: Niveau accordé aux valeurs confrontées. ``certifiee`` suppose que la
    #: source soit le producteur de la donnée ; une transcription tierce, même
    #: sourcée et reprise automatiquement, ne va pas au-delà de ``haute``.
    niveau: str = "certifiee"
    #: en-tête à écrire si le fichier de référence n'existe pas encore
    entete: tuple[str, ...] = ()
    #: Source d'APPOINT : elle ne comble que ce que les autres ne couvrent pas,
    #: et peut donc légitimement n'avoir rien à dire. Sans ce drapeau, une telle
    #: source vide serait indiscernable d'un récupérateur cassé — et le contrôle
    #: qui exige qu'une série certifiée apporte au moins une valeur doit rester
    #: sévère pour toutes les autres.
    complementaire: bool = False

    def format(self, valeur: float) -> str:
        if self.decimales is None:
            return f"{valeur:.6f}".rstrip("0").rstrip(".")
        return f"{valeur:.{self.decimales}f}" if self.decimales else f"{valeur:.0f}"

    def confronter(self, appliquer: bool) -> tuple[list[str], dict | None]:
        """Confronte la série à sa source.

        Rend les messages et la trace à consigner : un dictionnaire vide quand
        il n'y a rien à consigner, et ``None`` quand la trace existante doit au
        contraire être RETIRÉE du journal.
        """
        try:
            attendu = self.source()
        except SourceAbsente as erreur:
            return [f"IGNORÉ  {self.nom} : {erreur}"], {}

        if not attendu and self.complementaire:
            # ``None`` et non ``{}`` : le journal se complète d'ordinaire, mais
            # une trace qui affirme une certification qui n'a plus lieu doit
            # être RETIRÉE, pas conservée.
            return [
                f"RIEN    {self.nom} : {self.origine} n'ajoute rien, tout ce "
                "qu'elle couvre l'est déjà par une source mieux placée"
            ], None

        if not self.chemin.exists():
            if not appliquer:
                return [
                    f"ABSENT  {self.nom} : {self.chemin.name} n'existe pas encore, "
                    f"{len(attendu)} valeurs à créer — relancer avec --appliquer"
                ], {}
            self.chemin.parent.mkdir(parents=True, exist_ok=True)
            champs = [*self.cles, self.colonne, "fiabilite"]
            self.chemin.write_text(
                "\n".join(self.entete) + "\n" + ",".join(champs) + "\n",
                encoding="utf-8",
            )

        commentaires, champs, lignes = _lire(self.chemin)
        par_cle = {tuple(l[c] for c in self.cles): l for l in lignes}

        identiques, corrigees, ajoutees, ecarts = 0, [], [], []
        for cle, valeur in attendu.items():
            texte = self.format(valeur)
            ligne = par_cle.get(cle)
            if ligne is None:
                ajoutees.append(cle)
                if appliquer:
                    neuve = {c: "" for c in champs}
                    neuve.update(self.gabarit)
                    neuve.update(dict(zip(self.cles, cle)))
                    neuve[self.colonne] = texte
                    neuve["fiabilite"] = self.niveau
                    lignes.append(neuve)
                continue
            ancienne = float(ligne[self.colonne])
            if abs(ancienne - valeur) > self.tolerance:
                corrigees.append((cle, ancienne, valeur, ligne["fiabilite"]))
                ecarts.append(
                    f"ÉCART   {self.nom} {'/'.join(cle)} : référence "
                    f"{self.format(ancienne)}{self.unite}, source {texte}{self.unite} "
                    f"(niveau {ligne['fiabilite']})"
                )
            else:
                identiques += 1
            if appliquer:
                ligne[self.colonne] = texte
                ligne["fiabilite"] = self.niveau

        if appliquer:
            lignes.sort(key=lambda l: _cle_de_tri(l, self.cles))
            _ecrire(self.chemin, commentaires, champs, lignes)

        verbe = ("versées au niveau " + self.niveau) if appliquer else "confrontables"
        messages = [
            f"OK      {self.nom} : {len(attendu)} valeurs {verbe} depuis {self.origine} "
            f"— {identiques} identiques, {len(corrigees)} corrigées, "
            f"{len(ajoutees)} ajoutées"
        ]
        messages.extend(ecarts[:12])
        if len(ecarts) > 12:
            messages.append(f"        … et {len(ecarts) - 12} autres écarts")

        journal = {
            "source": self.origine,
            "niveau": self.niveau,
            # Le jour du passage, valeurs changées ou non : c'est ce qui rend
            # l'absence de diff lisible — la fiche a été relue ce jour-là.
            "verifiee_le": date.today().isoformat(),
            # Deux contrôles peuvent porter sur les mêmes LIGNES et des COLONNES
            # différentes — la décote de la fonction publique, dont un article
            # fixe le coefficient et l'âge d'annulation dans le même tableau.
            # Sans le nom de la colonne, on ne saurait pas si deux traces
            # comptent deux fois les mêmes lignes.
            "colonne": self.colonne,
            "valeurs": len(attendu),
            "identiques": identiques,
            "corrigees": len(corrigees),
            "ajoutees": len(ajoutees),
            "empreinte": hashlib.sha256(
                "".join(f"{'/'.join(c)}={self.format(v)};"
                        for c, v in attendu.items()).encode()
            ).hexdigest()[:16],
        }
        return messages, journal


ENTETE_AGE_LEGAL_PAR_VERSION = (
    "# Âge légal d'ouverture des droits, VERSION PAR VERSION",
    "# ------------------------------------------------------",
    "# source_id: dila_legi_parametres_retraite",
    "#",
    "# La table de chaque version de la fiche `age_legal_par_generation` (note de",
    "# décision 0009, étape 2) : ce que chaque rédaction de L. 161-17-2 et de",
    "# D. 161-2-1-9 du code de la sécurité sociale écrit elle-même, SANS FUSION.",
    "# Le récupérateur (`scripts/fetch/dila_legi_parametres_retraite.py`,",
    "# `age_ouverture_par_version`) lit chaque rédaction dans l'index LEGI, et",
    "# `scripts/verifier_donnees.py --appliquer` écrit ce fichier : aucune ligne",
    "# ne s'y saisit à la main.",
    "#",
    "# `entree_en_vigueur` est la date d'effet de la rédaction, lue dans la",
    "# disposition d'application que LEGI porte en tête (« s'appliquent aux",
    "# pensions prenant effet à compter du 1er septembre 2026 »), à défaut son",
    "# entrée en vigueur. `generation` ouvre la ligne, `generation_fin` est la",
    "# première génération qu'elle ne vise plus (`2100` : sans fin) ; une coupure",
    "# en cours d'année porte des décimales, `1961.667` pour le 1er septembre",
    "# 1961. Une rédaction qui n'écrit aucun âge de plus ni de moins que la",
    "# précédente du même article n'ouvre pas de date d'effet : celle de la loi",
    "# n° 2025-199, qui ne retire de L. 161-17-2 que l'article du code rural.",
    "#",
    "# Ce que le fichier NE DIT PAS, et que la fiche dit : quelles rédactions",
    "# font une version, de quelle date d'effet à quelle autre elle vaut, et quel",
    "# texte décide quand deux se contredisent. La loi de 2025 n'écrit rien ici",
    "# des assurés nés avant le 1er septembre 1961, qu'elle renvoie à « sa",
    "# rédaction antérieure » ; le décret de 2023, qu'elle n'a pas réécrit, y",
    "# garde les 63 ans de la génération 1964, que la loi dément.",
    "#",
    "# La table du droit en vigueur, `age_ouverture_requis.csv`, est une vue",
    "# fabriquée depuis ces lignes et les versions de la fiche",
    "# (`src/retraite_notionnelle/donnees/tables_de_version.py`).",
)

CERTIFICATIONS = (
    Certification(
        nom="courbe_taux_sans_risque",
        chemin=REFERENCE / "macro" / "courbe_taux_sans_risque.csv",
        cles=("date", "maturite"),
        colonne="taux_continu",
        source=source_courbe_taux_sans_risque,
        origine="BCE, portail de données, jeu YC (souverains AAA, Svensson)",
        decimales=8,
        tolerance=1e-8,
        entete=(
            "# Courbe des taux sans risque de la zone euro — zéro-coupon par maturité",
            "# source_id: bce_courbe_taux_aaa",
            "# unite: taux zéro-coupon à COMPOSITION CONTINUE, en fraction. Le taux",
            "#        annuel équivalent est exp(taux_continu) - 1 ; la conversion est",
            "#        faite par le modèle, pas à la saisie.",
            "# fiabilite:",
            "#   certifiee : valeurs relevées sur le portail de données de la BCE, qui",
            "#               estime et publie cette courbe, et recontrôlées par",
            "#               scripts/verifier_donnees.py.",
            "#",
            "# Une courbe est un INSTANTANÉ : chaque ligne porte sa date d'observation,",
            "# et le modèle lit la plus récente. Les courbes passées restent ici pour",
            "# que l'on puisse refaire un calcul tel qu'il a été publié.",
            "#",
            "# Ces taux servent au seul pilier de capitalisation obligatoire de la",
            "# proposition : ils disent à quel taux un versement se place pour une durée",
            "# donnée, et, par leurs forwards implicites, à quel taux les versements des",
            "# années suivantes se placeront. La courbe AAA rend moins que l'OAT",
            "# française — 51 points de base au 10 ans en septembre 2026 — et c'est",
            "# voulu : cet écart rémunère un risque de crédit, qu'un régime obligatoire",
            "# ne peut pas promettre. Voir docs/methodologie.md.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="masse_salariale_privee",
        chemin=REFERENCE / "macro" / "masse_salariale_privee.csv",
        cles=("annee",),
        colonne="montant_meur",
        source=source_masse_salariale_privee,
        origine="Urssaf, jeu open data « masse salariale du secteur privé, France entière »",
        decimales=1,
        tolerance=0.05,
        unite=" M€",
        entete=(
            "# Masse salariale du secteur privé — l'assiette DÉPLAFONNÉE",
            "# source_id: urssaf_masse_salariale",
            "# unite: millions d'euros courants",
            "# fiabilite:",
            "#   certifiee (1997-) : somme des quatre trimestres de l'estimation",
            "#             stabilisée de l'Urssaf (T+60 jours), recontrôlée par",
            "#             scripts/verifier_donnees.py. Seules les années COMPLÈTES",
            "#             entrent : une année à trois trimestres n'est pas une",
            "#             année basse, c'est une année fausse.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À chiffrer ce que l'on cotise SANS RIEN ACQUÉRIR. La cotisation",
            "# vieillesse déplafonnée de l'article L. 241-3 CSS n'ouvre aucun droit",
            "# — le salaire annuel de base est borné au plafond par R. 351-29, les",
            "# trimestres à quatre par an par R. 351-9 — et elle porte pourtant sur",
            "# la TOTALITÉ de la rémunération, dès le premier euro. C'est le versant",
            "# symétrique des avantages non contributifs, et le dépôt ne le portait",
            "# nulle part : voir docs/frontiere_contributive.md.",
            "#",
            "# POURQUOI PAS `salaires_bruts` DE assiette_activite.csv",
            "# -------------------------------------------------------",
            "# Parce que ce n'est pas le même champ. Les comptes nationaux couvrent",
            "# toute l'économie, fonction publique comprise, qui ne relève pas de",
            "# L. 241-3 ; l'Urssaf ne couvre que le secteur privé du régime général,",
            "# et sa note méthodologique DÉFINIT sa masse salariale comme",
            "# « l'assiette déplafonnée des cotisations sociales ». Sur 2024, 726",
            "# milliards ici contre environ 1 050 là. Prendre l'une pour l'autre",
            "# surestimerait de 45 % toute masse de cotisation du privé.",
            "#",
            "# CE QU'ELLE NE COUVRE PAS. Rien avant 1997, l'Urssaf ne remontant pas",
            "# plus haut ; et rien de la fonction publique, dont la contribution",
            "# employeur relève d'une autre question — le taux du compte",
            "# d'affectation spéciale est fixé pour ÉQUILIBRER, non pour acquérir.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="inflation",
        chemin=REFERENCE / "macro" / "ipc_annuel.csv",
        cles=("annee",),
        colonne="variation",
        source=source_inflation,
        origine="INSEE BDM, idbanks 000008965 et 001764363",
        decimales=5,
        tolerance=5e-4,
        unite="",
    ),
    Certification(
        nom="ipc_decembre",
        chemin=REFERENCE / "macro" / "ipc_decembre.csv",
        cles=("annee",),
        colonne="indice",
        source=source_prix_de_decembre,
        origine="INSEE BDM, idbank 001759970",
        decimales=2,
        tolerance=0.005,
        entete=(
            "# Indice des prix à la consommation du mois de décembre, France",
            "# source_id: insee_bdm_ipc_mensuel",
            "# unite: indice, base 100 en 2015, ensemble des ménages, tabac compris",
            "# fiabilite:",
            "#   certifiee : mois de décembre de la série mensuelle de l'INSEE,",
            "#             recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT, ET CE QU'ELLE N'EST PAS",
            "# -------------------------------------------------",
            "# À mettre en euros d'une seule année les pensions moyennes du",
            "# 31 décembre (`regimes/pensions_moyennes.csv`), comme la DREES le",
            "# fait au panorama des retraités, « en glissement annuel au",
            "# 31 décembre ». Le modèle, lui, déflate par la moyenne de l'année",
            "# (`ipc_annuel.csv`) : de 2022 à 2024, les prix montent de 5,1 % d'un",
            "# décembre à l'autre, et de 7,0 % d'une moyenne annuelle à l'autre.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="salaire_moyen",
        chemin=REFERENCE / "macro" / "salaire_moyen.csv",
        cles=("annee",),
        colonne="variation_nominale",
        source=source_salaire_moyen,
        origine="INSEE BDM, idbanks 011785411 et 011793486",
        decimales=5,
        tolerance=5e-4,
    ),
    Certification(
        nom="salaire_moyen_niveau",
        chemin=REFERENCE / "macro" / "salaire_moyen_niveau.csv",
        cles=("annee",),
        colonne="salaire_moyen_annuel",
        source=source_salaire_moyen_niveau,
        origine="INSEE BDM, idbanks 011785411 et 011793486",
        decimales=2,
        tolerance=0.005,
        unite=" €",
        entete=(
            "# Salaire moyen par tête (SMPT), EN NIVEAU — ensemble de l'économie",
            "# source_id: insee_bdm_smpt_niveau (comptes nationaux annuels, base 2020)",
            "# unite: euros bruts annuels courants, par salarié",
            "# fiabilite:",
            "#   certifiee (1949-2025) : salaires et traitements bruts (D11, total des",
            "#             branches, idbank 011785411, millions d'euros) rapportés à",
            "#             l'emploi salarié intérieur en personnes physiques (idbank",
            "#             011793486, milliers), recontrôlés par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# Le même rapport que salaire_moyen.csv, qui n'en garde que les",
            "# variations. Le modèle cumule celles-ci à partir du niveau d'UNE année,",
            "# lu ici (carriere.ANNEE_ANCRAGE_SALAIRE_MOYEN) : c'est ce qui donne des",
            "# euros aux multiples du salaire moyen — les cas types, le repère du",
            "# site. Il était écrit à la main, 40 000 € en 2024, un arrondi de 2,2 %",
            "# (feuille de route, action 147, étapes 15 et 16).",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="masse_salariale",
        chemin=REFERENCE / "macro" / "masse_salariale.csv",
        cles=("annee",),
        colonne="variation_nominale",
        source=source_masse_salariale,
        origine="INSEE BDM, idbank 011785411",
        decimales=5,
        tolerance=5e-4,
        entete=(
            "# Masse salariale — variation annuelle nominale, ensemble de l'économie",
            "# source_id: insee_bdm_masse_salariale (comptes nationaux annuels, base 2020)",
            "# unite: taux de variation annuel nominal, en fraction",
            "# fiabilite:",
            "#   certifiee (1950-2025) : salaires et traitements bruts (D11, total des",
            "#             branches, idbank 011785411) pris EN NIVEAU, recontrôlés par",
            "#             scripts/verifier_donnees.py.",
            "#   estimee   (1930-1949) : les comptes nationaux ne remontent pas avant",
            "#             1949, et aucune série d'emploi salarié ne couvre la guerre.",
            "#             Ces vingt années reprennent donc la variation du SALAIRE",
            "#             MOYEN, c'est-à-dire supposent l'emploi salarié constant.",
            "#             L'hypothèse est fausse — l'emploi s'est effondré puis",
            "#             reconstitué — mais elle est la seule qui n'invente rien, et",
            "#             la fiabilité `estimee` se propage jusqu'au résultat.",
            "#",
            "# C'est l'assiette des cotisations : le taux de rendement qu'un système en",
            "# répartition peut servir sans changer son taux de cotisation (Samuelson",
            "# 1958, Aaron 1966). La différence avec salaire_moyen.csv est exactement la",
            "# croissance de l'emploi salarié : ×2,14 sur 1950-2025.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="assiette_salaires",
        chemin=REFERENCE / "macro" / "assiette_activite.csv",
        cles=("annee", "poste"),
        colonne="montant_meur",
        source=source_assiette_salaires,
        origine="INSEE BDM, idbank 011785411 (D11, total des branches)",
        decimales=1,
        tolerance=0.05,
        unite=" M€",
        entete=(
            "# Assiette des revenus d'activité, en niveau — France",
            "# source_id: insee_assiette_activite",
            "# unite: millions d'euros courants",
            "# fiabilite:",
            "#   certifiee (1949-) : comptes nationaux annuels base 2020, lus chez",
            "#             l'INSEE et recontrôlés par scripts/verifier_donnees.py.",
            "#             `salaires_bruts` vient de la banque de données",
            "#             macroéconomiques (idbank 011785411), `revenu_mixte` du",
            "#             tableau économique d'ensemble exposé par Melodi",
            "#             (opération B3G, secteur S14).",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire SUR QUOI l'on prélève, et donc ce qu'un taux de cotisation",
            "# rapporte réellement. Le reste du dépôt travaille en rapports — de",
            "# masses de pension, de cotisations — parce qu'un rapport est robuste ;",
            "# mais un rapport de taux LÉGAUX appliqué à des ressources OBSERVÉES",
            "# transporte avec lui la structure du dénominateur, exonérations",
            "# comprises. C'est cette série qui permet de le voir : en 2024, les",
            "# deux postes font 1 250 Md€, soit 42,5 % du PIB, et le système de",
            "# retraite y prélève 24,9 points de cotisations là où le taux légal",
            "# d'un salarié type est de 28 à 29 %.",
            "#",
            "# LES DEUX POSTES, ET POURQUOI IL EN FAUT DEUX",
            "# ---------------------------------------------",
            "# `salaires_bruts` est l'assiette des salariés : c'est sur le salaire",
            "# brut que les deux parts de la cotisation sont calculées, et c'est",
            "# aussi sur le traitement que l'État verse sa contribution d'équilibre.",
            "# `revenu_mixte` est celle des non-salariés. Les additionner suppose",
            "# que l'on tienne le revenu mixte pour un revenu du TRAVAIL, ce qu'il",
            "# n'est qu'en partie : il rémunère aussi le capital de l'entrepreneur",
            "# individuel. Le compte national ne les sépare pas, l'assiette sociale",
            "# non plus, et la convention est donc celle des deux.",
            "#",
            "# UN CONTRÔLE EXTERNE, ET IL TOMBE À 3,8 %",
            "# -----------------------------------------",
            "# Le tableau 2.11 du rapport annuel du COR chiffre l'ajustement",
            "# nécessaire à l'équilibre DEUX FOIS : en pour-cent de la masse de",
            "# pension et en points de taux de prélèvement. Le rapport des deux",
            "# donne son assiette sans qu'il ait eu à la publier — 3,19 fois la",
            "# masse de pension, soit 1 298 Md€ en 2024 contre 1 250 ici. Les deux",
            "# routes sont indépendantes : l'une ne doit rien au COR, l'autre rien",
            "# à l'INSEE.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="assiette_revenu_mixte",
        chemin=REFERENCE / "macro" / "assiette_activite.csv",
        cles=("annee", "poste"),
        colonne="montant_meur",
        source=source_assiette_revenu_mixte,
        origine="INSEE Melodi, DD_CNA_TEE (B3G du secteur S14)",
        decimales=1,
        tolerance=0.05,
        unite=" M€",
    ),
    Certification(
        nom="profil_salaire_age",
        chemin=REFERENCE / "macro" / "profil_salaire_age.csv",
        cles=("annee", "tranche"),
        colonne="salaire_relatif",
        source=source_profil_salaire_age,
        origine="INSEE Melodi, DS_DERA_PRIVE_SERIES_LONGUES",
        decimales=4,
        tolerance=5e-4,
        entete=(
            "# Salaire par tranche d'âge, rapporté au salaire moyen de l'année",
            "# source_id: insee_profil_salaire_age",
            "# unite: rapport sans dimension (1,00 = salaire moyen de l'année)",
            "# fiabilite:",
            "#   certifiee (1962-2024, tranches 26-60) : salaire net mensuel en",
            "#             équivalent temps plein, à temps complet, euros constants,",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#   certifiee (1996-2024, moins de 26 et plus de 60) : mêmes séries, que",
            "#             l'INSEE ne ventile pas plus tôt sur ces deux bords.",
            "#",
            "# CE QUE CE FICHIER N'EST PAS. Un profil de carrière. Il est AGRÉGÉ :",
            "# il mélange l'effet d'âge et un effet de composition, les jeunes étant",
            "# plus souvent dans les catégories les moins payées. Son écart entre",
            "# les bords vaut 0,46 en 2024, celui des ouvriers 0,24 — le lire comme",
            "# une carrière individuelle surestimerait la progression du double.",
            "# Le modèle ne lui demande que l'ÉVOLUTION de cet écart, qui porte",
            "# l'effet de génération : 1,19 entre 51-60 ans et 26-30 ans en 1962,",
            "# 1,47 en 2000, 1,35 en 2024. La FORME vient de",
            "# profil_salaire_categorie.csv.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="dispersion_salaires",
        chemin=REFERENCE / "macro" / "dispersion_salaires.csv",
        cles=("annee", "centile"),
        colonne="salaire_relatif",
        source=source_dispersion_salaires,
        origine="INSEE Melodi, DS_DERA_PRIVE_SERIES_LONGUES (centiles)",
        decimales=4,
        tolerance=5e-4,
        entete=(
            "# Centiles du salaire du privé, rapportés au salaire moyen de l'année",
            "# source_id: insee_dispersion_salaires",
            "# unite: rapport sans dimension (1,00 = salaire moyen de l'année)",
            "# fiabilite:",
            "#   certifiee : salaire net mensuel en équivalent temps plein, à temps",
            "#             complet, tous âges, euros constants ; trois centiles",
            "#             avant 1976, cinq de 1976 à 1993, sept depuis 1994 ;",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire ce que la grille de treize cas types déplace sur la page Coût",
            "# (scripts/grille_large.py, action 136, étape 6) : un cas type est UN",
            "# niveau de salaire, quand le centile 10 du privé vaut la moitié de la",
            "# moyenne et le centile 99 plus de trois fois et demie. Aucun calcul",
            "# du site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. La dispersion d'un salaire de CARRIÈRE : une",
            "# coupe de l'année, à temps complet, plus dispersée que la moyenne",
            "# d'une vie de travail, qu'une mobilité rapproche du centre, et sans",
            "# le temps partiel, qui étirerait le bas.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="dispersion_salaires_sexe",
        chemin=REFERENCE / "macro" / "dispersion_salaires_sexe.csv",
        cles=("annee", "sexe", "centile"),
        colonne="salaire_relatif",
        source=source_dispersion_salaires_sexe,
        origine="INSEE Melodi, DS_DERA_PRIVE_SERIES_LONGUES (centiles par sexe)",
        decimales=4,
        tolerance=5e-4,
        entete=(
            "# Centiles du salaire du privé par sexe, rapportés au salaire moyen des",
            "# deux sexes de l'année",
            "# source_id: insee_dispersion_salaires_sexe",
            "# unite: rapport sans dimension (1,00 = salaire moyen des deux sexes)",
            "# fiabilite:",
            "#   certifiee : salaire net mensuel en équivalent temps plein, à temps",
            "#             complet, tous âges, euros constants ; la moyenne de",
            "#             chaque sexe depuis 1951 ; p10 et p50 en 1955, 1960, 1965",
            "#             et 1970, puis chaque année depuis 1975, p90 de même",
            "#             depuis 1960 ; p25 et p75 depuis 1976 ; p95 et p99 depuis",
            "#             1994 ; recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# LE DÉNOMINATEUR EST COMMUN AUX DEUX SEXES, et c'est ce qui garde leur",
            "# écart : la ligne « moyenne » d'un sexe porte son salaire moyen — 0,92",
            "# pour les femmes et 1,06 pour les hommes en 2024 —, et un centile",
            "# divisé par elle se rapporte à la moyenne de son sexe.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À donner à chaque sexe ses salaires dans la population de la page",
            "# Coût (action 136, étape 6) : la grille élargie prêtait aux hommes",
            "# ceux des femmes, et ses hommes touchaient le minimum contributif deux",
            "# fois plus souvent que ceux de l'EACR (action 137). Aucun calcul du",
            "# site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. Le salaire que la pension compte : une coupe de",
            "# l'année, à temps complet, sans le temps partiel ni l'année",
            "# incomplète, et plus dispersée qu'un salaire de carrière.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="temps_partiel",
        chemin=REFERENCE / "macro" / "temps_partiel.csv",
        cles=("annee", "sexe", "tranche"),
        colonne="part",
        source=source_temps_partiel,
        origine="INSEE Melodi, DD_EEC_SERIES (enquête Emploi, temps partiel)",
        decimales=1,
        tolerance=0.05,
        unite=" %",
        entete=(
            "# Part du temps partiel parmi les personnes en emploi, par sexe et âge",
            "# source_id: insee_temps_partiel",
            "# unite: pour cent des personnes en emploi du sexe et de la tranche",
            "# fiabilite:",
            "#   certifiee (1975-2025) : séries longues de l'enquête Emploi, France",
            "#             entière, personnes en emploi, salariées ou non ;",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Au volume de travail de la population de la page Coût (action 136,",
            "# étape 6) : les centiles du salaire (dispersion_salaires_sexe.csv)",
            "# sont en équivalent temps plein, quand la pension compte le salaire",
            "# de l'année. Le temps partiel des femmes passe de 17,2 % en 1975 à",
            "# 32,0 % en 2000, puis 26,7 % en 2024 ; celui des hommes, de 3,3 % à",
            "# 8,7 %. Aucun calcul du site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. Une quotité : elle dit combien travaillent à",
            "# temps partiel, non combien d'heures, qu'aucun jeu de Melodi ne donne",
            "# par sexe. Ni le seul secteur privé : elle compte aussi les",
            "# non-salariés et la fonction publique.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="quotite_temps_partiel",
        chemin=REFERENCE / "macro" / "quotite_temps_partiel.csv",
        cles=("annee", "sexe", "tranche"),
        colonne="quotite",
        source=source_quotite_temps_partiel,
        origine="Eurostat, lfsa_ewhuis (France, salariés, durée habituelle)",
        decimales=4,
        tolerance=5e-4,
        entete=(
            "# Quotité du temps partiel des salariés, par sexe et âge : la durée",
            "# habituelle d'un temps partiel rapportée à celle d'un temps complet",
            "# source_id: eurostat_duree_temps_partiel",
            "# unite: rapport sans dimension (1,00 = durée habituelle d'un temps",
            "#        complet du même sexe et de la même tranche d'âge)",
            "# fiabilite:",
            "#   certifiee (1983-2025) : enquête française sur les forces de",
            "#             travail, rediffusée par Eurostat ; salariés, toutes",
            "#             professions, durée habituelle hebdomadaire dans",
            "#             l'emploi principal ; une année dite peu fiable ne se",
            "#             certifierait pas ; recontrôlé par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# POURQUOI EUROSTAT. L'INSEE mesure la durée, mais ne la publie par",
            "# sexe que dans le texte de sa fiche « Temps partiel », une année par",
            "# édition, sans celle d'un temps complet. Eurostat la redonne : 23,5",
            "# heures pour les femmes à temps partiel en 2025, comme la fiche, et",
            "# 22,1 pour les hommes, quand la fiche, hors apprentis, dit 21,9.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Au volume de travail de la population de la page Coût (action 136,",
            "# étape 6), avec la part du temps partiel (temps_partiel.csv) : la",
            "# quotité est ce qui reste du salaire en équivalent temps plein dans",
            "# le salaire de l'année. Un temps partiel de femme vaut 0,53 temps",
            "# complet en 1983, 0,61 en 2000, 0,62 en 2025 ; d'homme, 0,63, 0,58",
            "# et 0,56. Aucun calcul du site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. La quotité d'une personne : une moyenne, quand",
            "# un temps partiel va de moins de 15 heures à plus de 30. Et une série",
            "# d'un seul tenant : elle se rompt en 2003 (l'enquête en continu),",
            "# 2005, 2006, 2014, 2021 et 2024, et sa définition change en 2021.",
            "# La tranche des 25-54 ans chevauche celle des 50 ans ou plus.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="persistance_smic",
        chemin=REFERENCE / "macro" / "persistance_smic.csv",
        cles=("origine", "sexe", "age", "annee", "etat"),
        colonne="part",
        source=source_persistance_smic,
        origine="DG Trésor, document de travail n° 2018/3 (panel DADS 2007-2013)",
        decimales=1,
        tolerance=0.05,
        unite=" %",
        entete=(
            "# Persistance au voisinage du Smic : ce que deviennent, de 2008 à 2013,",
            "# les salariés du privé payés au voisinage du Smic en 2007, par sexe ou",
            "# par âge",
            "# source_id: dgtresor_trajectoires_smic",
            "# unite: pour cent de la cohorte de 2007 (une origine, un sexe, un âge)",
            "# fiabilite:",
            "#   certifiee (2008-2013) : DG Trésor, document de travail n° 2018/3,",
            "#             tableau 7 et annexe 3 (tableaux A et B), sur le panel",
            "#             DADS de l'Insee ; lus dans le document, dont les comptes",
            "#             sont contrôlés ; recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# origine : voisinage, les salariés de 18 à 65 ans payés au voisinage",
            "#   du Smic en 2007, de 80 % à 105 % du Smic horaire net ; superieur,",
            "#   ceux payés au-dessus, tous âges et deux sexes.",
            "# sexe, age : F ou H, de Y18T24 à Y50T65 (l'âge en 2007), ou ensemble.",
            "#   Le document croise l'origine avec le sexe OU avec l'âge, jamais",
            "#   avec les deux.",
            "# etat : hors_champ (sorti de l'emploi salarié privé : chômage,",
            "#   inactivité, retraite, fonction publique, étranger), voisinage,",
            "#   superieur ; puis, dans superieur, de_1_05_a_1_10, de_1_10_a_1_30,",
            "#   de_1_30_a_1_60 et plus_de_1_60, en Smic horaire.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Au bas de l'échelle de la population de la page Coût (action 136,",
            "# étape 6), dont la seconde version n'a plus d'homme au Smic toute sa",
            "# carrière. Six ans après, 7,8 % des hommes et 13,3 % des femmes payés",
            "# au voisinage du Smic en 2007 y sont encore, 13 et 22 % de ceux restés",
            "# dans le champ, comme 25 % des 35-49 ans et un sur huit des 18-24 ans.",
            "# Aucun calcul du site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. Une carrière : six années d'une cohorte, celle",
            "# d'une crise, et une sortie du champ qui ne dit pas si l'on revient.",
            "# Ni un salaire de l'année : un salaire HORAIRE, temps partiel compris.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="volume_travail",
        chemin=REFERENCE / "macro" / "volume_travail.csv",
        cles=("annee", "caracteristique", "modalite"),
        colonne="volume",
        source=source_volume_travail,
        origine="INSEE, Emploi, chômage, revenus du travail 2026, fiche Revenu salarial",
        decimales=2,
        tolerance=0.005,
        entete=(
            "# Volume de travail annuel moyen en équivalent temps plein, par sexe,",
            "# âge, diplôme, catégorie, quotité et secteur",
            "# source_id: insee_volume_travail",
            "# unite: année d'équivalent temps plein par salarié et par an (1,00 = une",
            "#        année entière à temps complet)",
            "# fiabilite:",
            "#   certifiee (2023) : INSEE, « Emploi, chômage, revenus du travail »,",
            "#             édition 2026, fiche « Revenu salarial », figure 1 ; panel",
            "#             Tous salariés, privé et fonction publique, hors",
            "#             apprentis, stagiaires, élus, salariés agricoles et des",
            "#             particuliers employeurs ; le diplôme, en 2022 ;",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Au volume de travail de la population de la page Coût (action 136,",
            "# étape 6) : ses salaires sont ceux d'une année entière, quand un",
            "# salarié en travaille 0,74 s'il est une femme, 0,79 s'il est un",
            "# homme ; 0,48 avant 25 ans, 0,86 de 50 à 54 ; 0,85 à temps complet,",
            "# que les entrées, les sorties et le chômage coupent, 0,51 à temps",
            "# partiel. Aucun calcul du site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. Le volume d'une carrière : celui des salariés",
            "# présents dans l'année, une année sans salaire n'y comptant pas. Ni un",
            "# croisement : le sexe et l'âge s'y lisent l'un sans l'autre.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="heures_salariees",
        chemin=REFERENCE / "macro" / "heures_salariees.csv",
        cles=("annee", "population", "centile"),
        colonne="heures",
        source=source_heures_salariees,
        origine="INSEE et Dares, Emploi, chômage, revenus du travail 2024, dossier bas revenus salariaux",
        decimales=0,
        tolerance=0.5,
        unite=" h",
        entete=(
            "# Heures salariées dans l'année, centile par centile : les salariés du",
            "# privé, et ceux d'entre eux à bas revenu salarial",
            "# source_id: insee_heures_salariees",
            "# unite: heures salariées dans l'année (1 820 = un temps complet de",
            "#        35 heures toute l'année)",
            "# fiabilite:",
            "#   certifiee (2019) : INSEE, « Emploi, chômage, revenus du travail »,",
            "#             édition 2024, dossier « Dans le secteur privé, la",
            "#             moitié des salariés qui avaient un bas revenu salarial",
            "#             en 2011 sont dans la même situation 8 ans plus tard »",
            "#             (Emmanuel Berger, Dares), figure 5 ; panel Tous",
            "#             salariés ; recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# population : ensemble, les salariés du privé de 24 à 62 ans payés au",
            "#   moins 0,8 Smic de l'heure, un mois et 152 heures dans l'année, hors",
            "#   apprentis, stagiaires et salariés des particuliers employeurs ;",
            "#   bas_revenus, ceux d'entre eux dans les 20 % des revenus salariaux",
            "#   les plus bas deux années de suite.",
            "# centile : de 00 à 99 ; le centième, non significatif, n'est pas publié.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Au volume de travail des carrières du bas, dans la population de la",
            "# page Coût (action 136, étape 6) : la moitié des salariés du privé",
            "# travaillent moins de 1 813 heures dans l'année, la moitié de ceux à",
            "# bas revenu salarial moins de 755. Aucun calcul du site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. Une distribution par sexe : le dossier n'en",
            "# donne que la composition (57 % de femmes parmi les bas revenus",
            "# salariaux). Ni celle des carrières : celle des salariés d'une année.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="revenus_non_salaries",
        chemin=REFERENCE / "macro" / "revenus_non_salaries.csv",
        cles=("annee", "secteur", "sexe", "indicateur"),
        colonne="valeur",
        source=source_revenus_non_salaries,
        origine="INSEE, Emploi et revenus des indépendants 2025, fiches 1.3 et 1.6",
        decimales=None,
        tolerance=0.05,
        entete=(
            "# Revenus d'activité mensuels des non-salariés classiques en 2022 : leur",
            "# distribution par sexe et par secteur",
            "# source_id: insee_revenus_non_salaries",
            "# unite: euros par mois (quantiles, moyenne) ; pour cent (part_nuls) ;",
            "#        milliers (effectifs)",
            "# fiabilite:",
            "#   certifiee (2022) : INSEE, « Emploi et revenus des indépendants »,",
            "#             Insee Références, édition 2025, fiche 1.6 (figures 1 et",
            "#             4) et fiche 1.3 (figure 1) ; base Non-salariés 2022 ;",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# secteur : ensemble, les non-salariés classiques, sexe par sexe ; ou",
            "#   l'un des sept secteurs de la fiche 1.3, les deux sexes réunis :",
            "#   industrie (hors artisanat commercial), construction, commerce (et",
            "#   artisanat commercial), transports (et entreposage),",
            "#   services_entreprises (et services mixtes), services_particuliers,",
            "#   sante (et action sociale).",
            "# indicateur : effectifs, au 31 décembre ; part_nuls, la part des",
            "#   revenus nuls ou déficitaires ; d1, q1, mediane, q3, d9 et c99, les",
            "#   quantiles des revenus positifs ; moyenne, revenus nuls compris.",
            "# Le champ : la France hors Mayotte, les non-salariés en activité au",
            "# 31 décembre, hors micro-entrepreneurs, hors agriculture, hors taxés",
            "# d'office. Le revenu : le bénéfice net des cotisations sociales payées",
            "# dans l'année et des charges, avant la CSG non déductible et la CRDS,",
            "# l'assiette des cotisations personnelles ; annualisé, ramené à une",
            "# année entière d'affiliation ; nul en cas de déficit.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À donner à l'artisan de la population de la page Coût (action 138,",
            "# étape 14) la dispersion des revenus des non-salariés de son sexe, au",
            "# lieu de celle des salaires : le premier décile des hommes non",
            "# salariés vaut 0,22 fois leur médiane, celui des hommes salariés du",
            "# privé à temps complet 0,61. Aucun calcul du site ne la lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. La distribution des seuls artisans et",
            "# commerçants : celle des non-salariés classiques compte aussi les",
            "# professions libérales, dans la santé et les services aux",
            "# entreprises ; et la fiche par sexe ne donne pas le 99e centile. Ni",
            "# celle d'une carrière : une coupe de l'année, ses chocs passagers",
            "# compris.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pensions_non_salaries",
        chemin=REFERENCE / "macro" / "pensions_non_salaries.csv",
        cles=("annee", "regime_principal", "sexe", "indicateur"),
        colonne="valeur",
        source=source_pensions_non_salaries,
        origine="INSEE, Emploi et revenus des indépendants 2025, fiche 1.11 (DREES, EIR 2020)",
        decimales=None,
        tolerance=0.5,
        entete=(
            "# Pension de droit direct des retraités selon leur régime principal,",
            "# fin 2020 : les anciens non-salariés",
            "# source_id: insee_pensions_non_salaries",
            "# unite: euros bruts par mois (moyenne, quartiles) ; milliers",
            "#        (effectifs)",
            "# fiabilite:",
            "#   certifiee (2020) : INSEE, « Emploi et revenus des indépendants »,",
            "#             Insee Références, édition 2025, fiche 1.11, figure 1 ;",
            "#             DREES, EIR 2020 ; recontrôlé par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# regime_principal : celui où le retraité a fait la plus grande part",
            "#   de sa carrière ; artisans_commercants, exploitants_agricoles,",
            "#   professions_liberales, leur ensemble non_salaries, et ensemble,",
            "#   tous les retraités.",
            "# indicateur : effectifs ; moyenne, q1, mediane et q3 de la pension",
            "#   totale de droit direct, tous régimes, majoration pour trois",
            "#   enfants comprise, hors réversion et minimum vieillesse.",
            "# Le champ : les retraités de droit direct résidant en France au 31",
            "# décembre 2020.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À juger l'artisan de la population de la page Coût (action 138,",
            "# étape 14) : les classeurs de la DREES ne nomment pas les anciens",
            "# artisans et commerçants, 500 000 retraités dont la pension moyenne,",
            "# 1 230 €, vaut 0,80 fois celle de tous. Aucun calcul du site ne la",
            "# lit.",
            "#",
            "# CE QU'ELLE N'EST PAS. Les quartiles de la DREES : la ligne de tous",
            "# les retraités redonne ses effectifs et ses moyennes",
            "# (pensions_residence.csv), mais non ses quartiles des femmes — 730,",
            "# 1 140 et 1 720 €, pour 598, 1 013 et 1 613 —, quand ceux des hommes",
            "# s'en écartent de 51 € au plus. Un quartile de la fiche se compare",
            "# donc à celui de tous les retraités de la fiche.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="profil_salaire_categorie",
        chemin=REFERENCE / "macro" / "profil_salaire_categorie.csv",
        cles=("categorie", "tranche"),
        colonne="salaire_relatif",
        source=source_profil_salaire_categorie,
        origine="INSEE Melodi, DS_DERA_PRIVE_ANNUEL (2024)",
        decimales=4,
        tolerance=5e-4,
        entete=(
            "# Profil d'âge par catégorie socioprofessionnelle, privé, 2024",
            "# source_id: insee_profil_salaire_categorie",
            "# unite: rapport sans dimension (1,00 = moyenne de la catégorie)",
            "# fiabilite:",
            "#   certifiee (2024) : salaire net mensuel en équivalent temps plein, à",
            "#             temps complet, recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# C'EST LE PROFIL D'UNE CARRIÈRE, et le seul : une personne progresse",
            "# dans sa catégorie, elle ne traverse pas la structure d'emploi. Ce jeu",
            "# est le seul des trois à croiser l'âge et la catégorie — ni la série",
            "# longue du privé ni celle du public ne le font — et il ne porte qu'une",
            "# année. Sa forme est donc supposée stable dans le temps, ce que rien",
            "# ne démontre et que docs/limites.md dit.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="profil_salaire_public",
        chemin=REFERENCE / "macro" / "profil_salaire_statut_public.csv",
        cles=("statut", "tranche"),
        colonne="salaire_relatif",
        source=source_profil_salaire_public,
        origine="INSEE Melodi, DS_DERA_PUBLIC_ANNUEL (2023)",
        decimales=4,
        tolerance=5e-4,
        entete=(
            "# Profil d'âge de la fonction publique, par statut et par versant",
            "# source_id: insee_profil_salaire_public",
            "# unite: rapport sans dimension (1,00 = moyenne du groupe)",
            "# fiabilite:",
            "#   certifiee (2023) : salaire net mensuel en équivalent temps plein, à",
            "#             temps complet, recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# Le profil du privé qu'on appliquait aux fonctionnaires était trop",
            "# pentu pour les catégories B et C — ×1,30 servi contre ×1,22 et ×1,11",
            "# observés de 26 à 55 ans — et trop plat pour un catégorie A, qui fait",
            "# ×1,56. Les trois VERSANTS sont ici pour les affiliations, qui ne",
            "# portent pas la catégorie : leur profil pondère les catégories par",
            "# leurs effectifs réels, et ne suppose rien.",
            "#",
            "# CE QU'IL N'Y A PAS : les militaires. Le code PM de ce jeu désigne les",
            "# personnels MÉDICAUX de l'hospitalière, à 6 765 € nets par mois, et non",
            "# des militaires. Aucun jeu de l'INSEE ne porte la solde indiciaire par",
            "# âge : les cas types militaires gardent le profil de l'État.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="profil_salaire_secteur",
        chemin=REFERENCE / "macro" / "profil_salaire_secteur.csv",
        cles=("secteur", "vague", "tranche"),
        colonne="salaire_relatif",
        source=source_profil_salaire_secteur,
        origine="Eurostat, earn_ses18_20 et earn_ses22_20 (France)",
        decimales=4,
        tolerance=5e-4,
        entete=(
            "# Profil de salaire par âge et par section d'activité, France",
            "# source_id: eurostat_profil_salaire_secteur",
            "# unite: rapport sans dimension (1,00 = moyenne de la section)",
            "# fiabilite:",
            "#   certifiee (2018, 2022) : enquête quadriennale sur la structure des",
            "#             salaires, salaire mensuel brut moyen, recontrôlé par",
            "#             scripts/verifier_donnees.py. La France ne publie que trois",
            "#             tranches d'âge à ce niveau ; 2010 et 2014 ne répondent pas,",
            "#             2006 n'a pas la dimension d'activité.",
            "#",
            "# POURQUOI CETTE SOURCE EXISTE ICI. Les régimes spéciaux portaient le",
            "# profil des employés du privé faute de mieux. La section D est le champ",
            "# des industries électriques et gazières, la section H celui où sont la",
            "# SNCF et la RATP : aucune source FRANÇAISE ne ventile le salaire par âge",
            "# pour ces populations.",
            "#",
            "# CE QU'ELLE N'EST PAS : un profil de carrière. Elle est AGRÉGÉE par",
            "# secteur — aucune source ne croise l'âge, le secteur et la profession,",
            "# vérifié chez Eurostat comme chez l'INSEE. Le modèle ne lui prend qu'un",
            "# RAPPORT de pentes, secteur sur ensemble, ce qui suppose ce rapport",
            "# identique à l'intérieur des catégories et en agrégé. Rien ne le",
            "# démontre, et docs/limites.md le dit.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pib_nominal",
        chemin=REFERENCE / "macro" / "pib_nominal.csv",
        cles=("annee",),
        colonne="variation_nominale",
        source=source_pib_nominal,
        origine="INSEE BDM, idbank 011779992",
        decimales=5,
        tolerance=5e-4,
        entete=(
            "# Produit intérieur brut — variation annuelle nominale, France",
            "# source_id: insee_bdm_pib (comptes nationaux annuels, base 2020)",
            "# unite: taux de variation annuel nominal, en fraction",
            "# fiabilite:",
            "#   certifiee (1950-2025) : PIB approche produit, prix courant",
            "#             (idbank 011779992), recontrôlé par",
            "#             scripts/verifier_donnees.py.",
            "#   estimee   (1930-1949) : les comptes nationaux ne remontent pas avant",
            "#             1949. Ces vingt années reprennent la variation du salaire",
            "#             moyen, faute de mieux — même convention que",
            "#             masse_salariale.csv, et même réserve.",
            "#",
            "# Sert la variante « à l'italienne » de l'indexation : l'Italie revalorise",
            "# les comptes notionnels sur la moyenne géométrique du PIB nominal des cinq",
            "# dernières années. Le LISSAGE est appliqué par le moteur, pas ici : cette",
            "# série est la variation annuelle brute, seule grandeur que l'INSEE publie",
            "# et donc seule grandeur certifiable.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pib_courant",
        chemin=REFERENCE / "macro" / "pib_courant.csv",
        cles=("annee",),
        colonne="pib_meur",
        source=source_pib_courant,
        origine="INSEE BDM, idbank 011779992",
        decimales=0,
        tolerance=0.51,
        unite=" M€",
        entete=(
            "# Produit intérieur brut en NIVEAU, prix courants, France",
            "# source_id: insee_bdm_pib (comptes nationaux annuels, base 2020)",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   certifiee (1949-2025) : PIB approche produit, prix courant",
            "#             (idbank 011779992), recontrôlé par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# pib_nominal.csv porte la VARIATION de la même série, qui suffit à",
            "# l'indexation. Rapporter une dépense au PIB demande le NIVEAU, et c'est",
            "# la seule raison d'être de ce fichier : il ne double pas une donnée, il",
            "# en lit une autre grandeur.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="dette_publique",
        chemin=REFERENCE / "macro" / "dette_publique.csv",
        cles=("annee",),
        colonne="part_pib",
        source=source_dette_publique,
        origine="INSEE BDM, idbank 010777608 (quatrième trimestre)",
        decimales=3,
        tolerance=5.1e-4,
        entete=(
            "# Dette des administrations publiques au sens de Maastricht, France",
            "# source_id: insee_bdm_dette_publique (comptes nationaux, base 2020)",
            "# unite: part du produit intérieur brut, en fraction",
            "# fiabilite:",
            "#   certifiee (1995-…) : stock au 31 décembre rapporté au PIB des quatre",
            "#             derniers trimestres, quatrième trimestre de la série",
            "#             trimestrielle en point de PIB (idbank 010777608),",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# C'est la dette de TOUTES les administrations publiques — État,",
            "# organismes divers, collectivités locales, Sécurité sociale —, brute et",
            "# consolidée, au périmètre que la France notifie à la Commission",
            "# européenne. Elle ne sert à aucun calcul de pension : la page Coût la",
            "# pose sous ce que chaque système de retraite accumule, pour que le",
            "# stock d'un système se lise à l'échelle de celui que le pays porte déjà.",
            "#",
            "# POURQUOI LE QUATRIÈME TRIMESTRE D'UNE SÉRIE TRIMESTRIELLE",
            "# --------------------------------------------------------",
            "# Les séries annuelles de la BDM sont restées dans les bases 2010 et",
            "# 2014 des comptes nationaux ; seule la trimestrielle est en base 2020,",
            "# celle de pib_courant.csv. Un rapport au PIB ne se lit que dans la",
            "# base du PIB qu'on lui oppose, et le stock au 31 décembre rapporté au",
            "# PIB des quatre derniers trimestres EST la dette annuelle.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="population_par_age",
        chemin=REFERENCE / "macro" / "population_par_age.csv",
        cles=("annee", "age"),
        colonne="effectif",
        source=lambda: {
            cle: valeur for cle, valeur in source_population_par_age().items()
            if int(cle[0]) <= DERNIERE_ANNEE_POPULATION_OBSERVEE
        },
        origine="INSEE, estimations de population, scénario central des "
                "projections 2026",
        decimales=0,
        tolerance=0.51,
        entete=(
            "# Population au 1er janvier par âge, France, 48 ans et plus",
            "# source_id: insee_projections_population",
            "# unite: personnes",
            "# fiabilite:",
            "#   certifiee (1962-2023) : estimations de population de l'INSEE,",
            "#             recontrôlées par scripts/verifier_donnees.py contre",
            "#             l'onglet `population` du classeur du scénario central.",
            "#   estimee   (2024-2070) : projections de population 2026, scénario",
            "#             central. Une projection ne se fait pas passer pour une",
            "#             observation, fût-elle publiée par le producteur de",
            "#             l'observation : c'est le critère 2 du manifeste, et la",
            "#             frontière est datée par l'INSEE lui-même en pied de",
            "#             tableau.",
            "#",
            "# POURQUOI 48 ANS ET PLUS, ET PAS TOUS LES ÂGES",
            "# ----------------------------------------------",
            "# Cette série ne sert qu'à compter des RETRAITÉS. Aucune pension de",
            "# droit direct n'est servie avant 48 ans — le cas type qui part le plus",
            "# tôt, le militaire radié à 48 ans et demi, part l'année de ses 48 ans.",
            "# Jusqu'au 24 octobre 2026, la série commençait à 50 ans, et lui",
            "# retirait ses deux premières années de pension (action 138, étape 3).",
            "# Reprendre les premiers âges quadruplerait le poids du paquet que",
            "# charge le site sans déplacer un seul chiffre.",
            "#",
            "# Au-delà de 104 ans, le classeur regroupe sous « 105 ans ou plus » :",
            "# 1 570 personnes en 2024, deux millionièmes de la population. Ce",
            "# regroupement reste dehors.",
            "#",
            "# Champ : France métropolitaine jusqu'en 1994, France hors Mayotte de",
            "# 1995 à 2013, France entière ensuite — celui de l'INSEE, non retouché.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="population_par_age_projetee",
        chemin=REFERENCE / "macro" / "population_par_age.csv",
        cles=("annee", "age"),
        colonne="effectif",
        source=lambda: {
            cle: valeur for cle, valeur in source_population_par_age().items()
            if int(cle[0]) > DERNIERE_ANNEE_POPULATION_OBSERVEE
        },
        origine="INSEE, projections de population 2026, scénario central",
        decimales=0,
        tolerance=0.51,
        niveau="projetee",
    ),
    Certification(
        nom="arrivees_tardives",
        chemin=REFERENCE / "macro" / "arrivees_tardives.csv",
        cles=("generation", "mesure"),
        colonne="valeur",
        source=source_arrivees_tardives,
        origine="INSEE, projections de population 2026, scénario central : "
                "population au 1er janvier et décès par âge, 1962-2070",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
        entete=(
            "# Les arrivées tardives : ce qu'elles retirent à la pension d'une génération",
            "# source_id: insee_projections_population",
            "# unite: fraction de la génération à 64 ans (arrivees) ; fraction de la",
            "#        pension d'une carrière française complète (manque)",
            "# fiabilite:",
            "#   estimee (1941-2005) : tirée des onglets `population` et `deces` du",
            "#             classeur du scénario central, par",
            "#             scripts/fetch/insee_projections_population.py. Une",
            "#             reconstitution : ni l'INSEE ni le COR ne la publient.",
            "#",
            "# À QUOI ELLE SERT (action 147, étape 11)",
            "# ----------------------------------------",
            "# La page Coût compte ses retraités dans la pyramide de l'INSEE, et sert",
            "# à chacun la pension d'une carrière française complète. Une génération y",
            "# gagne pourtant, après 21 ans, des résidents arrivés à l'âge adulte, dont",
            "# la carrière française est courte : le COR attribue à « l'arrivée de",
            "# nombreux retraités issus du solde migratoire et dont la pension serait",
            "# plus faible » une part du recul de sa pension moyenne (rapport de juin",
            "# 2026, partie 2, chapitre 1). Sous les conventions de projection, la masse",
            "# de pensions d'une génération est multipliée par un moins `manque`",
            "# (cout.py, Pensionne.completude) ; ses têtes ne bougent pas.",
            "#",
            "# CE QUI EST MESURÉ",
            "# -----------------",
            "# `arrivees` : le solde migratoire POSITIF de chaque âge de 22 à 64 ans,",
            "# porté à 64 ans par la survie de la génération, rapporté à sa population",
            "# à 64 ans. Le solde d'une génération est sa population au 1er janvier",
            "# suivant, moins celle de l'année, plus ses décès : observé jusqu'en 2022,",
            "# ajustements des recensements compris ; l'hypothèse du scénario central",
            "# ensuite (+ 150 000 par an dès 2026). `manque` : chaque arrivée à l'âge a",
            "# travaille en France (64 - a) / (64 - 21) d'une carrière. Deux bornes",
            "# basses : la pension tenue proportionnelle aux années — l'EIR 2020 donne",
            "# aux retraités nés à l'étranger 81 % de la pension des natifs, pour 90 %",
            "# de leur durée validée —, et un solde net des départs.",
            "#",
            "# Ni 1962 (les rapatriés, des carrières françaises), ni les deux",
            "# changements de champ de 1995 et 2014, remplacés par la moyenne des",
            "# années voisines. La première génération, 1941, est la première dont la",
            "# carrière commence dans la pyramide ; les plus anciennes prennent sa",
            "# valeur, les plus jeunes celle de 2005.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    Certification(
        nom="population_active",
        chemin=REFERENCE / "macro" / "population_active.csv",
        cles=("annee",),
        colonne="effectif",
        source=lambda: {
            cle: valeur for cle, valeur in source_population_active().items()
            if int(cle[0]) <= DERNIERE_ANNEE_POPULATION_OBSERVEE
        },
        origine="INSEE, estimations de population, scénario central des "
                "projections 2026",
        decimales=0,
        tolerance=0.51,
        entete=(
            "# Population des 20 à 64 ans au 1er janvier, France",
            "# source_id: insee_projections_population",
            "# unite: personnes",
            "# fiabilite:",
            "#   certifiee (1962-2023) : estimations de population de l'INSEE.",
            "#   estimee   (2024-2070) : projections de population 2026, scénario",
            "#             central.",
            "#",
            "# À QUOI ELLE SERT, ET À QUOI ELLE NE SERT PAS",
            "# ---------------------------------------------",
            "# Elle ne compte aucun retraité : elle projette le DÉNOMINATEUR d'une",
            "# part de PIB. hypotheses_projection.yaml suppose l'emploi salarié",
            "# constant au-delà de la dernière année observée, et le dit neutre.",
            "# L'hypothèse est effectivement neutre pour l'indexation des comptes,",
            "# qui ne dépend que d'un taux de croissance ; elle ne l'est pas du tout",
            "# pour une dépense rapportée au PIB, où elle prêterait à la France de",
            "# 2070 douze pour cent d'actifs qu'aucune projection ne lui donne.",
            "#",
            "# Ce n'est pas non plus la population ACTIVE au sens du BIT — le",
            "# classeur de l'INSEE ne la projette pas. C'est la population d'âge",
            "# actif, dont on suppose le taux d'emploi constant. L'écart entre les",
            "# deux est une hypothèse assumée, et elle est écrite là où elle joue :",
            "# docs/limites.md, §5 ter.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="population_active_projetee",
        chemin=REFERENCE / "macro" / "population_active.csv",
        cles=("annee",),
        colonne="effectif",
        source=lambda: {
            cle: valeur for cle, valeur in source_population_active().items()
            if int(cle[0]) > DERNIERE_ANNEE_POPULATION_OBSERVEE
        },
        origine="INSEE, projections de population 2026, scénario central",
        decimales=0,
        tolerance=0.51,
        niveau="projetee",
    ),
    Certification(
        nom="population_par_age_variantes",
        chemin=REFERENCE / "macro" / "population_par_age_variantes.csv",
        cles=("hypothese", "annee", "age"),
        colonne="effectif",
        source=source_population_par_age_variantes,
        origine="INSEE, projections de population 2026, scénarios d'espérance "
                "de vie et de migrations bas et hauts",
        decimales=0,
        tolerance=0.51,
        niveau="projetee",
        entete=(
            "# Population au 1er janvier par âge, France, 48 ans et plus, sous les",
            "# hypothèses d'espérance de vie et de migrations basses et hautes",
            "# source_id: insee_projections_population",
            "# unite: personnes",
            "# hypothese: basse | haute (espérance de vie) | migrations_basse |",
            "#            migrations_haute",
            "#",
            "# Les scénarios « espérance de vie basse » et « haute » des projections",
            "# de population 2026 de l'INSEE (14_ev_basse.xlsx, 13_ev_haute.xlsx),",
            "# qui ne diffèrent du central que par la mortalité : trois ans",
            "# d'espérance de vie à la naissance de moins, ou de plus, en 2070. La",
            "# même disposition, les mêmes âges que population_par_age.csv, à partir",
            "# de 2026 seulement : jusqu'en 2025, la pyramide est celle du central,",
            "# que les trois hypothèses partagent.",
            "#",
            "# La page Coût y compte ses retraités quand Parametres.",
            "# hypothese_esperance_vie vaut « basse » ou « haute » : la population",
            "# suit alors la même mortalité que le diviseur et les survies de",
            "# cohortes (quotients_projetes_basse.csv, quotients_projetes_haute.csv ;",
            "# action 138, étape 7).",
            "#",
            "# Les scénarios « solde migratoire bas » et « haut » (16_smi_bas.xlsx,",
            "# 15_smi_haut.xlsx : + 70 000 et + 230 000 par an, au lieu de + 150 000),",
            "# sous Population(demographie=\"migrations_basse\" | \"migrations_haute\"),",
            "# que la page Coût seule lit : ils ne touchent pas le diviseur. Ils",
            "# s'écartent du central dès 2024 ; comme les autres, ils ne s'écrivent",
            "# qu'à partir de 2026. Ceux de la fécondité n'ont pas de ligne ici : leurs",
            "# naissances n'ont pas 48 ans en 2070, et leur pyramide est celle du",
            "# central, au résident près.",
            "#",
            "# fiabilite: projetee — une projection du producteur, qui vaut estimee",
            "# dans le modèle.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    Certification(
        nom="population_active_variantes",
        chemin=REFERENCE / "macro" / "population_active_variantes.csv",
        cles=("hypothese", "annee"),
        colonne="effectif",
        source=source_population_active_variantes,
        origine="INSEE, projections de population 2026, scénarios d'espérance "
                "de vie, de fécondité et de migrations bas et hauts",
        decimales=0,
        tolerance=0.51,
        niveau="projetee",
        entete=(
            "# Population des 20 à 64 ans au 1er janvier, France, sous les",
            "# hypothèses d'espérance de vie, de fécondité et de migrations",
            "# basses et hautes",
            "# source_id: insee_projections_population",
            "# unite: personnes",
            "# hypothese: basse | haute (espérance de vie) | fecondite_basse |",
            "#            fecondite_haute | migrations_basse | migrations_haute",
            "#",
            "# Le rapport de dépendance de la page Coût, sous les mêmes scénarios que",
            "# population_par_age_variantes.csv, à partir de 2026 ; et, rapportés aux",
            "# 20-64 ans du central, ce que la variante change au PIB que la page",
            "# projette sur l'emploi du COR (cout.py, AvenirAnnuel.facteur_pib).",
            "# Fécondité : 1,70 ou 1,20 enfant par femme (11_fec_haute.xlsx,",
            "# 12_fec_basse.xlsx), au lieu de 1,45 ; elle n'entre dans les 20-64 ans",
            "# qu'à partir de 2046.",
            "#",
            "# fiabilite: projetee — une projection du producteur, qui vaut estimee",
            "# dans le modèle.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    Certification(
        nom="arrivees_tardives_variantes",
        chemin=REFERENCE / "macro" / "arrivees_tardives_variantes.csv",
        cles=("hypothese", "generation", "mesure"),
        colonne="valeur",
        source=source_arrivees_tardives_variantes,
        origine="INSEE, projections de population 2026, scénarios de solde "
                "migratoire bas et haut : population au 1er janvier et décès par "
                "âge, 1962-2070",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
        entete=(
            "# Les arrivées tardives sous les hypothèses de migrations basse et haute",
            "# source_id: insee_projections_population",
            "# unite: comme arrivees_tardives.csv",
            "# hypothese: migrations_basse | migrations_haute",
            "# fiabilite:",
            "#   estimee (1941-2005) : tirée, comme arrivees_tardives.csv, des onglets",
            "#             `population` et `deces` des classeurs 16_smi_bas.xlsx et",
            "#             15_smi_haut.xlsx (+ 70 000 et + 230 000 par an au lieu de",
            "#             + 150 000), par scripts/fetch/insee_projections_population.py.",
            "#",
            "# Sous Population(demographie=\"migrations_basse\" | \"migrations_haute\")",
            "# (action 138, étape 7), la page Coût multiplie la masse de pensions de",
            "# chaque génération par un moins le `manque` de la variante, et non du",
            "# central : plus d'arrivées tardives, des pensions plus courtes. Le",
            "# facteur des carrières incomplètes des natifs reste celui du central.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    Certification(
        nom="depenses_retraite",
        chemin=REFERENCE / "macro" / "depenses_retraite.csv",
        cles=("annee",),
        colonne="depenses_meur",
        source=source_depenses_retraite,
        origine="DREES, Comptes de la protection sociale, risque vieillesse-survie",
        decimales=1,
        tolerance=0.051,
        unite=" M€",
        entete=(
            "# Dépenses du risque vieillesse-survie, tous régimes, France",
            "# source_id: drees_comptes_protection_sociale",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   certifiee (1959-2024) : prestations du poste E11-2 des Comptes de la",
            "#             protection sociale, recontrôlées par",
            "#             scripts/verifier_donnees.py contre l'API de la DREES.",
            "#",
            "# CE QUE CE POSTE CONTIENT, ET CE QU'IL N'EST PAS",
            "# ------------------------------------------------",
            "# C'est le risque vieillesse-survie TOUT ENTIER : pensions de droit direct",
            "# et de droit dérivé, mais aussi minimum vieillesse, prestations liées à la",
            "# dépendance des personnes âgées, retraite supplémentaire par",
            "# capitalisation. Il est donc PLUS LARGE que « les dépenses de retraite »",
            "# au sens où le Conseil d'orientation des retraites les entend, et le",
            "# dépasse d'environ 6 % : 426,7 milliards en 2024 contre 401,4 milliards",
            "# pour les seules pensions de droit direct et de droit dérivé.",
            "#",
            "# C'est pourtant lui qu'on retient, et pour une raison : il est le seul",
            "# niveau que la DREES publie SANS INTERRUPTION depuis 1959. Les",
            "# sous-postes ne le sont que depuis 2020. Un agrégat continu sur",
            "# soixante-six ans, dont on sait dire ce qu'il contient, vaut mieux qu'un",
            "# agrégat plus juste qui commence il y a cinq ans.",
            "#",
            "# depenses_retraite_regimes.csv le ventile, et cette ventilation permet",
            "# d'en retrancher ce qui ne relève pas de la répartition obligatoire.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="depenses_retraite_regimes",
        chemin=REFERENCE / "macro" / "depenses_retraite_regimes.csv",
        cles=("annee", "regime"),
        colonne="depenses_meur",
        source=source_depenses_retraite_regimes,
        origine="DREES, Comptes de la protection sociale, risque vieillesse-survie "
                "par organisme",
        decimales=1,
        tolerance=0.051,
        unite=" M€",
        entete=(
            "# Dépenses du risque vieillesse-survie, ventilées par système, France",
            "# source_id: drees_comptes_protection_sociale",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   certifiee (1990-2024) : prestations du poste E11-2 par organisme,",
            "#             regroupées selon REGIMES_CPS dans",
            "#             scripts/verifier_donnees.py, qui les recontrôle contre",
            "#             l'API de la DREES et vérifie que leur somme rend le total.",
            "#",
            "# POURQUOI LA VENTILATION NE COMMENCE QU'EN 1990",
            "# -----------------------------------------------",
            "# La DREES ventile bien le risque depuis 1981, mais dans une nomenclature",
            "# différente — « Régime général de la Sécurité sociale », « Régimes",
            "# spéciaux », « Régimes de l'État et des entreprises publiques » — dont",
            "# les périmètres ne se recoupent pas avec ceux de 1990 : les",
            "# complémentaires n'y sont pas encore séparées de l'Agirc et de l'Arrco.",
            "# Personne n'a publié le raccord. Ces neuf années sont une impasse, et",
            "# le total, lui, les couvre depuis 1959.",
            "#",
            "# LE DÉCOUPAGE EST CELUI DE LA COMPTABILITÉ NATIONALE",
            "# ----------------------------------------------------",
            "# La DREES ventile par SECTEUR INSTITUTIONNEL et non par caisse. Deux",
            "# conséquences qu'il faut connaître pour lire ces chiffres :",
            "#   * « regimes_speciaux » réunit la CNRACL, la SNCF, la RATP, les IEG et",
            "#     les autres — la fonction publique territoriale et hospitalière y est",
            "#     donc, et non avec l'État ;",
            "#   * « regime_general » absorbe, à compter de 2020, les artisans et les",
            "#     commerçants, dont le régime a été adossé à la Cnav.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="comptes_retraite",
        chemin=REFERENCE / "macro" / "comptes_retraite.csv",
        cles=("annee", "poste"),
        colonne="part_pib",
        source=source_comptes_retraite,
        origine="COR, rapport annuel, comptes du système de retraite "
                "(rapports à la CCSS consolidés)",
        decimales=6,
        tolerance=5.1e-7,
        # Une consolidation de comptes produits par d'autres ne peut pas être
        # certifiée : c'est le critère 1 du manifeste, le même qui plafonne
        # OpenFisca. Le COR est pourtant seul à l'établir, et c'est à ce titre
        # qu'elle entre.
        niveau="haute",
        entete=(
            "# Dépenses et ressources du système de retraite, en part du PIB",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: part du produit intérieur brut, en fraction",
            "# fiabilite:",
            "#   haute    (2002-…) : compte observé du système de retraite, consolidé",
            "#             par le COR depuis les rapports à la Commission des comptes",
            "#             de la Sécurité sociale, recontrôlé par",
            "#             scripts/verifier_donnees.py contre les classeurs de données",
            "#             du dernier rapport annuel.",
            "#   projetee (…-2070) : scénario de référence du même rapport. Une",
            "#             projection ne se fait pas passer pour une observation ; la",
            "#             frontière est celle que le COR marque lui-même, colonne par",
            "#             colonne, « Obs » puis « Sc. Ref ».",
            "#",
            "# POURQUOI LE COR ET NON LA DREES, QUI PUBLIE LES DÉPENSES",
            "# ---------------------------------------------------------",
            "# Les Comptes de la protection sociale, d'où vient depenses_retraite.csv,",
            "# NE VENTILENT PAS LEURS RESSOURCES PAR RISQUE : le jeu 305 de la DREES",
            "# ne porte que des prestations, et son classeur annexe donne les",
            "# ressources de la protection sociale tout entière, maladie et famille",
            "# comprises. Il n'existe donc pas de « recettes du risque vieillesse »",
            "# chez le producteur des dépenses. Le compte du SYSTÈME DE RETRAITE,",
            "# lui, est publié — dépenses, ressources et solde du même périmètre,",
            "# sous la même convention — et par le seul COR.",
            "#",
            "# CE N'EST PAS LE PÉRIMÈTRE DE depenses_retraite.csv",
            "# ---------------------------------------------------",
            "# Champ : ensemble des régimes de retraite français légalement",
            "# obligatoires, y compris le FSV, hors RAFP. C'est plus étroit que le",
            "# risque vieillesse-survie de la DREES — ni dépendance, ni",
            "# capitalisation — et un peu plus large que sa « répartition",
            "# obligatoire » : 13,86 % du PIB en 2024 contre 13,59 %. Les deux séries",
            "# ne se soustraient donc pas l'une de l'autre, et le solde de ce fichier",
            "# est celui de SES DEUX colonnes, jamais d'une colonne empruntée ailleurs.",
            "#",
            "# Convention EPR, hors produits et charges financières, hors dotations et",
            "# reprises sur provisions — celle sous laquelle le COR suit l'objectif de",
            "# pérennité financière.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="comptes_retraite_projetes",
        chemin=REFERENCE / "macro" / "comptes_retraite.csv",
        cles=("annee", "poste"),
        colonne="part_pib",
        source=source_comptes_retraite_projetes,
        origine="COR, rapport annuel, scénario de référence",
        decimales=6,
        tolerance=5.1e-7,
        niveau="projetee",
    ),
    Certification(
        nom="comptes_retraite_variantes",
        chemin=REFERENCE / "macro" / "comptes_retraite_variantes.csv",
        cles=("annee", "poste", "variante"),
        colonne="part_pib",
        source=source_comptes_variantes,
        origine="COR, rapport annuel, figures de sensibilité de la dépense et "
                "du solde aux hypothèses de productivité et de chômage",
        decimales=6,
        tolerance=5.1e-7,
        niveau="projetee",
        entete=(
            "# Le compte du système de retraite sous chaque variante du COR, en part du PIB",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: part du produit intérieur brut, en fraction",
            "# fiabilite:",
            "#   projetee (2026-2070) : figures de sensibilité du rapport annuel. Une",
            "#             variante est une projection de part en part ; aucune de ses",
            "#             années n'est une observation.",
            "#",
            "# CE QUE CE FICHIER RÉPARE",
            "# --------------------------",
            "# comptes_retraite.csv ne porte que la colonne « Sc. Ref ». Le dépôt lisait",
            "# donc le même compte quel que soit le scénario demandé : choisir la",
            "# variante haute de productivité déplaçait la dépense des systèmes",
            "# notionnels, qui est CALCULÉE, sans déplacer celle du droit en vigueur,",
            "# qui est EMPRUNTÉE. Le rapport des deux montait à juste titre — un compte",
            "# notionnel indexé sur la masse salariale profite moins de la croissance",
            "# qu'un droit indexé sur les prix — mais il était appliqué à un niveau gelé,",
            "# et comptait donc deux fois dans le même sens. La proposition perdait",
            "# 0,58 point de PIB en 2070 pour la seule raison qu'on avait demandé plus",
            "# de croissance.",
            "#",
            "# DEUX DIMENSIONS, QUE LE COR SÉPARE ET QUI NE SE DÉDUISENT PAS",
            "# --------------------------------------------------------------",
            "# Les variantes de PRODUCTIVITÉ tiennent toutes le chômage à 7 % ; les",
            "# variantes de CHÔMAGE tiennent toutes la productivité à 0,7 %. Une",
            "# croissance plus forte n'apporte pas moins de chômage dans l'exercice du",
            "# COR, et le dépôt ne le suppose pas davantage. Les noms de variantes sont",
            "# ceux de hypotheses_projection.yaml, qui porte aussi l'étiquette sous",
            "# laquelle chaque figure les écrit.",
            "#",
            "# LA RESSOURCE EST DÉRIVÉE, ET LA DÉRIVATION EST CONTRÔLÉE",
            "# ----------------------------------------------------------",
            "# Ces figures publient la DÉPENSE et le SOLDE, jamais la ressource, qui est",
            "# la somme des deux. La ligne de référence de chaque figure est confrontée",
            "# au compte principal avant qu'une seule valeur ne soit écrite : si elle le",
            "# redonne au millionième, la même arithmétique vaut pour ses autres lignes.",
            "# Sur le rapport de juin 2026, elle le redonne.",
            "#",
            "# CE QUE CE FICHIER NE PORTE PAS. Le taux de prélèvement, que le COR ne",
            "# publie que dans le scénario de référence (figure 2.9) : profil_taux garde",
            "# donc la forme de la référence sous toutes les variantes. Et la STRUCTURE",
            "# des ressources, publiée elle aussi pour la seule référence.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="taux_prelevement_retraite",
        chemin=REFERENCE / "macro" / "taux_prelevement_retraite.csv",
        cles=("annee",),
        colonne="taux",
        source=source_taux_prelevement,
        origine="COR, rapport annuel, déterminants de l'évolution des "
                "ressources du système de retraite",
        decimales=5,
        tolerance=5.1e-6,
        niveau="haute",
        entete=(
            "# Taux de prélèvement du système de retraite, en part des revenus d'activité",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: part des revenus d'activité, en fraction",
            "# fiabilite:",
            "#   haute    (2002-…) : taux observé, calculé par le SG-COR sur les",
            "#             rapports à la Commission des comptes de la Sécurité",
            "#             sociale et les comptes nationaux de l'INSEE, recontrôlé",
            "#             par scripts/verifier_donnees.py contre le classeur du",
            "#             dernier rapport annuel.",
            "#   projetee (…-2070) : scénario de référence du même rapport.",
            "#",
            "# CE QUE CETTE SÉRIE TRANCHE, ET QUI ÉTAIT DÉDUIT À L'ENVERS",
            "# -----------------------------------------------------------",
            "# Les ressources du COR reculent en part de PIB sur l'horizon projeté :",
            "# 13,95 % en 2025, 12,91 % en 2070. Les deux colonnes de",
            "# comptes_retraite.csv ne disent pas POURQUOI — si l'assiette rétrécit",
            "# ou si le taux baisse —, et la réponse décide de ce qu'un taux unique",
            "# rapporterait : la proposition prélève 18 % d'une assiette, et cette",
            "# assiette est le quotient des ressources par ce taux.",
            "#",
            "# Le dépôt tenait le taux pour constant au-delà de la dernière année",
            "# d'assiette publiée, et faisait donc porter tout le recul à",
            "# l'assiette — 42,5 % du PIB en 2025, 39,3 % en 2070 sous cette",
            "# convention. C'est l'inverse : le COR projette un TAUX qui baisse,",
            "# de 32,14 % à 30,05 %, et une assiette qui tient sa part de PIB à un",
            "# point près. La convention démentie coûtait 0,49 point de PIB de",
            "# recette à la proposition en 2070, et 0,29 en moyenne sur",
            "# 2026-2070.",
            "#",
            "# CE QUE LE DÉPÔT EN PREND, ET CE QU'IL N'EN PREND PAS",
            "# -----------------------------------------------------",
            "# Le PROFIL, jamais le NIVEAU. « Revenus d'activité » n'est pas tout à",
            "# fait l'assiette d'assiette_activite.csv — salaires et traitements",
            "# bruts plus revenu mixte des ménages —, et les deux taux diffèrent de",
            "# 2 % en 2025 : 32,14 % ici, 32,84 % mesuré là. Le dépôt garde sa",
            "# mesure pour l'année d'ancrage, qui est celle où son assiette est",
            "# certifiée, et n'emprunte à cette série que le rapport d'une année",
            "# projetée à cette année-là. Un niveau emprunté à une définition",
            "# voisine déplacerait la recette de 2 % sans que rien ne le dise.",
            "#",
            "# Convention EPR, hors produits et charges financières : la même que",
            "# comptes_retraite.csv, et il le faut — le taux est le quotient de ces",
            "# ressources-là par l'assiette.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="taux_prelevement_retraite_projete",
        chemin=REFERENCE / "macro" / "taux_prelevement_retraite.csv",
        cles=("annee",),
        colonne="taux",
        source=source_taux_prelevement_projete,
        origine="COR, rapport annuel, scénario de référence",
        decimales=5,
        tolerance=5.1e-6,
        niveau="projetee",
    ),
    Certification(
        nom="decomposition_depense_retraite",
        chemin=REFERENCE / "macro" / "decomposition_depense_retraite.csv",
        cles=("annee", "grandeur", "groupe"),
        colonne="valeur",
        source=source_decomposition,
        origine="COR, rapport annuel, déterminants de la masse des pensions",
        decimales=7,
        tolerance=5.1e-8,
        niveau="haute",
        entete=(
            "# Ce qui fait la dépense du système de retraite, observé puis projeté par le COR",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: selon la grandeur — pension_relative en fraction du revenu",
            "#        d'activité moyen brut, cotisants_par_retraite en cotisants par",
            "#        retraité de droit direct, depense_part_pib en fraction du PIB",
            "# fiabilite:",
            "#   haute    (2002-…) : ensemble des régimes, années que le COR marque",
            "#             « Obs » (figure 2.3 du rapport de juin 2026), recontrôlé",
            "#             par scripts/verifier_donnees.py contre son classeur.",
            "#   projetee (…-2070) : scénario de référence du même rapport, et les",
            "#             figures par régime (2.7) et par groupe de régimes (2.6),",
            "#             qui ne marquent aucune année observée.",
            "#",
            "# À QUOI CE FICHIER SERT",
            "# ------------------------",
            "# À CONTRÔLER la trajectoire du système actuel que le modèle refait de",
            "# ses cas types, et à dire OÙ elle s'écarte de celle du COR (action 147,",
            "# étape 2). La masse des pensions rapportée au PIB est, à part des",
            "# revenus d'activité dans le PIB près, le produit de deux facteurs : le",
            "# nombre de retraités par cotisant, et la pension moyenne rapportée au",
            "# revenu d'activité moyen. Le COR publie les deux, pour l'ensemble et",
            "# pour quatre régimes ; le modèle peut calculer les siens. Une seule",
            "# grandeur entre dans un calcul : la dépense par groupe, sur laquelle",
            "# les poids des cas types de la page Coût se règlent chaque année à",
            "# partir de 2025 (cout._poids_par_groupe ; actions 147 et 197).",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE LE LIRE",
            "# --------------------------------------",
            "# 1. La pension moyenne est celle des retraités de DROIT DIRECT résidant",
            "#    en France ; le revenu d'activité moyen, celui des personnes en",
            "#    emploi, indemnisation de l'activité partielle comprise en 2020 et",
            "#    2021. Une pension de réversion n'y entre pas.",
            "# 2. Par régime, un retraité est un retraité de la caisse : un",
            "#    polypensionné compte dans chacune des siennes, et la pension",
            "#    moyenne relative d'un régime est celle qu'il verse, non celle de",
            "#    ses retraités.",
            "# 3. La dépense par groupe est HORS transferts internes : la somme des",
            "#    six groupes est la dépense de comptes_retraite.csv. LURA réunit la",
            "#    Cnav, les salariés agricoles et les indépendants que la liquidation",
            "#    unique sert ensemble.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="decomposition_depense_retraite_projetee",
        chemin=REFERENCE / "macro" / "decomposition_depense_retraite.csv",
        cles=("annee", "grandeur", "groupe"),
        colonne="valeur",
        source=source_decomposition_projetee,
        origine="COR, rapport annuel, scénario de référence",
        decimales=7,
        tolerance=5.1e-8,
        niveau="projetee",
    ),
    Certification(
        nom="croissance_depense_retraite",
        chemin=REFERENCE / "macro" / "croissance_depense_retraite.csv",
        cles=("periode", "grandeur"),
        colonne="taux",
        source=source_croissances,
        origine="COR, rapport annuel, taux de croissance par sous-période",
        decimales=7,
        tolerance=5.1e-8,
        niveau="haute",
        entete=(
            "# Taux de croissance annuels moyens de la dépense de retraite et de ce qui la fait",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: taux annuel moyen sur la sous-période, en fraction",
            "# fiabilite:",
            "#   haute    : sous-période achevée à la dernière année que le COR",
            "#             marque « Obs » (tableau 2.1 du rapport de juin 2026).",
            "#   projetee : sous-périodes du scénario de référence du même rapport.",
            "#",
            "# Quatre grandeurs : la dépense en euros constants (depenses), le nombre",
            "# de retraités ayant au moins un droit direct (retraites), la pension",
            "# moyenne réelle (pension_moyenne) et le PIB en volume (pib_volume).",
            "# C'est la seule publication du COR qui donne le RYTHME des effectifs",
            "# de retraités : la figure d'ensemble ne les donne que rapportés aux",
            "# cotisants. Le modèle s'y confronte pour dire si sa trajectoire",
            "# s'écarte de celle du COR par les têtes ou par la pension.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="croissance_depense_retraite_projetee",
        chemin=REFERENCE / "macro" / "croissance_depense_retraite.csv",
        cles=("periode", "grandeur"),
        colonne="taux",
        source=source_croissances_projetees,
        origine="COR, rapport annuel, scénario de référence",
        decimales=7,
        tolerance=5.1e-8,
        niveau="projetee",
    ),
    Certification(
        nom="duree_assurance_generations",
        chemin=REFERENCE / "macro" / "duree_assurance_generations.csv",
        cles=("generation", "sexe"),
        colonne="trimestres",
        source=source_durees_assurance,
        origine="COR, rapport annuel, durée moyenne d'assurance par génération (EIR 2020)",
        decimales=4,
        tolerance=5.1e-5,
        niveau="haute",
        entete=(
            "# Durée d'assurance moyenne des retraités de droit direct résidant en France,",
            "# par génération et par sexe",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: trimestres validés tous régimes, majorations de durée comprises",
            "# fiabilite:",
            "#   haute    (1940-1953) : l'EIR de 2020 de la DREES, que le COR publie",
            "#             (figure 3.22 du rapport de juin 2026) : les générations",
            "#             qui avaient 67 ans en 2020 ; recontrôlé par",
            "#             scripts/verifier_donnees.py contre son classeur.",
            "#   projetee (1954-2000) : le même EIR, prolongé par les évolutions que",
            "#             le modèle TRAJECTOiRE projette, sous les hypothèses du COR",
            "#             de juin 2026.",
            "#",
            "# À QUOI CE FICHIER SERT",
            "# ------------------------",
            "# À dire ce qui manque aux carrières réelles. La grille fait partir",
            "# chacune de ses carrières au taux plein, avec la durée requise de sa",
            "# génération ; les retraités d'une génération en ont validé, en",
            "# moyenne, ce que ce fichier dit. La page Coût en tire la complétude de",
            "# chaque génération — sa durée moyenne, rapportée à sa durée requise —,",
            "# qui pèse ses masses de pensions et non ses têtes, sous les",
            "# conventions de projection du COR (donnees/population.py,",
            "# CarrieresIncompletes ; action 147, étape 14). Elle porte les",
            "# carrières courtes des femmes des générations 1940 à 1950, les",
            "# arrivées tardives et l'entrée plus tardive dans la vie active des",
            "# générations récentes, sous une durée requise qui s'allonge.",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE LE LIRE",
            "# --------------------------------------",
            "# 1. Le champ est celui des RÉSIDENTS en France, comme la pyramide du",
            "#    modèle. La figure 3.2 du même rapport, qui compte aussi les",
            "#    retraités résidant à l'étranger, donne des durées plus courtes",
            "#    d'un an et demi, et le même profil d'une génération à l'autre.",
            "# 2. La figure laisse vides les générations 1941, 1943 et 1945 : elles",
            "#    ne sont pas inventées ici, et le modèle les interpole.",
            "# 3. Les majorations de durée — pour enfants surtout — y sont : elles",
            "#    relèvent la durée des femmes au-dessus de celle des hommes dès la",
            "#    génération 1953.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="duree_assurance_generations_projetee",
        chemin=REFERENCE / "macro" / "duree_assurance_generations.csv",
        cles=("generation", "sexe"),
        colonne="trimestres",
        source=source_durees_assurance_projetees,
        origine="COR, rapport annuel, durée moyenne d'assurance par génération (TRAJECTOiRE)",
        decimales=4,
        tolerance=5.1e-5,
        niveau="projetee",
    ),
    Certification(
        nom="engagements_retraite",
        chemin=REFERENCE / "macro" / "engagements_retraite.csv",
        cles=("annee", "regime"),
        colonne="part_pib",
        source=source_engagements_retraite,
        origine="Eurostat, tableau supplémentaire sur les retraites du SEC 2010 "
                "(nasa_10_pens1, poste F63_LE)",
        decimales=4,
        tolerance=5.1e-5,
        # Eurostat n'est pas le producteur : c'est l'INSEE qui transmet, et
        # Eurostat qui diffuse. C'est le critère 1 du manifeste, le même qui
        # plafonne les comptes consolidés du COR.
        niveau="haute",
        entete=(
            "# Droits à pension acquis à date, France, en part du PIB",
            "# source_id: eurostat_engagements_retraite",
            "# unite: part du produit intérieur brut, en fraction",
            "# fiabilite:",
            "#   haute (2015, 2018, 2021) : tableau supplémentaire sur les retraites",
            "#             du SEC 2010, poste F63_LE — droits à pension dans le bilan",
            "#             de clôture —, transmis par l'INSEE et diffusé par Eurostat,",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# LE STOCK, LÀ OÙ TOUT LE RESTE DU DÉPÔT EST UN FLUX",
            "# ---------------------------------------------------",
            "# Le site ne montre du système que ce qui rentre et ce qui sort dans",
            "# l'année. L'autre moitié d'un compte est ce que le système DOIT DÉJÀ,",
            "# au titre des droits que les vivants ont acquis à ce jour. Le",
            "# règlement (UE) n° 549/2013 la fait publier tous les trois ans, et",
            "# elle manquait au dépôt — alors que son modèle est en comptes",
            "# notionnels, où ce stock est la somme des capitaux virtuels.",
            "#",
            "# L'ORDRE DE GRANDEUR EST CE QU'ON EN RETIENT : près de QUATRE ANNÉES",
            "# de production, contre quatorze pour-cent de PIB de dépense annuelle.",
            "# Un système de retraite porte un engagement d'environ trente fois son",
            "# flux d'une année. Presque tout est par répartition : le poste",
            "# `repartition` vaut le total à l'unité près, la France déclarant zéro",
            "# au titre des régimes par capitalisation.",
            "#",
            "# ET L'ÉCART ENTRE LES TROIS TRANSMISSIONS EST L'AUTRE INFORMATION.",
            "# 368 % du PIB en 2015, 431 % en 2018, 397 % en 2021 : soixante-trois",
            "# points de PIB en trois ans, puis trente-quatre dans l'autre sens. Ce",
            "# ne sont pas des droits qui apparaissent et disparaissent. Un droit",
            "# acquis à date est une somme ACTUALISÉE, et son niveau dépend d'un",
            "# taux d'actualisation et d'hypothèses de revalorisation qui bougent",
            "# d'une transmission à l'autre bien plus que les droits eux-mêmes.",
            "# C'est pourquoi ce tableau est publié à part des comptes principaux,",
            "# et pourquoi personne ne le porte au bilan des administrations.",
            "#",
            "# CE QUE LE DÉPÔT N'EN FAIT PAS. Il ne le compare pas au sien, et il",
            "# n'en a pas. Un scénario notionnel produit nativement la moitié de",
            "# cette grandeur — le capital virtuel des ACTIFS en est la définition —,",
            "# mais pas celle des retraités, dont le capital a été converti en rente",
            "# à la liquidation. Les additionner demanderait de refaire ce que fait",
            "# le tableau 29, table de mortalité et taux d'actualisation compris, et",
            "# le résultat dépendrait de ce taux autant que le sien.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="ressources_eec_retraite",
        chemin=REFERENCE / "macro" / "ressources_eec_retraite.csv",
        cles=("annee",),
        colonne="part_pib",
        source=source_ressources_eec,
        origine="COR, rapport annuel, ressources du système de retraite, "
                "données complémentaires sous convention EEC",
        decimales=6,
        tolerance=5.1e-7,
        niveau="projetee",
        entete=(
            "# Ressources du système de retraite sous la convention EEC, en part du PIB",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: part du produit intérieur brut, en fraction",
            "# fiabilite:",
            "#   projetee (2024-2069) : données complémentaires de la figure des",
            "#             ressources du rapport annuel, variante de productivité du",
            "#             scénario de référence, recontrôlées par",
            "#             scripts/verifier_donnees.py contre le classeur.",
            "#",
            "# CE QUE CETTE SÉRIE SERT À DIRE : QU'UNE CONVENTION EST UNE HYPOTHÈSE",
            "# ---------------------------------------------------------------------",
            "# comptes_retraite.csv est sous convention EPR, et cette ligne-là de son",
            "# en-tête est la plus lourde de conséquences : sous EPR, les",
            "# contributions et subventions d'équilibre « évoluent de manière à",
            "# équilibrer chaque année le solde » des régimes de fonctionnaires et",
            "# des régimes spéciaux. L'État y verse exactement ce qu'il faut, ces",
            "# régimes ne montrent JAMAIS de déficit, et le solde publié est celui",
            "# des autres régimes — un déficit d'après bouclage, non d'avant.",
            "#",
            "# Sous EEC, l'effort de l'État est figé en part de PIB. Les besoins de",
            "# ces régimes reculant en projection — moins de fonctionnaires, et des",
            "# primes qui montent plus vite que le traitement, donc une assiette de",
            "# cotisation qui passe de 10,4 % du PIB à 8,9 % —, l'État y verse à",
            "# terme plus que nécessaire.",
            "#",
            "# L'ÉCART CHANGE DE SIGNE, ET C'EST CE QUI LE REND INTÉRESSANT. EEC",
            "# donne MOINS de ressources à court terme — jusqu'à 0,67 point de PIB",
            "# de moins en 2028, l'effort figé étant sous le besoin tant que les",
            "# régimes de fonctionnaires pèsent encore —, passe au-dessus en 2047,",
            "# et rend 0,49 point de plus en 2069 : 13,40 % contre 12,92 %. Sur",
            "# 2026-2069 la moyenne des deux conventions ne diffère pas de deux",
            "# centièmes de point. Aucune ne flatte : l'une creuse le déficit de",
            "# demain, l'autre celui d'après-demain.",
            "#",
            "# Aucune des deux n'est plus vraie que l'autre : elles disent ce que",
            "# l'État ferait, et l'État n'a rien promis. Le dépôt calcule sous EPR,",
            "# qui est celle sous laquelle le COR suit son objectif de pérennité",
            "# financière, et affiche ce que l'autre donnerait.",
            "#",
            "# POURQUOI AUCUNE ANNÉE N'EST OBSERVÉE, PAS MÊME 2024 ET 2025",
            "# ------------------------------------------------------------",
            "# Le bloc commence deux ans avant la frontière du compte principal et",
            "# n'y écrit pas les valeurs observées : 13,54 % en 2024 quand le compte",
            "# en observe 13,81. C'est attendu — sous EEC l'État ne verse pas ce",
            "# qu'il a versé — et c'est pourquoi la série entre tout entière au",
            "# niveau projetee.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="structure_ressources_retraite",
        chemin=REFERENCE / "macro" / "structure_ressources_retraite.csv",
        cles=("annee", "poste"),
        colonne="part",
        source=source_structure_ressources,
        origine="COR, rapport annuel, structure des ressources du système de retraite",
        decimales=5,
        tolerance=5.1e-6,
        niveau="haute",
        entete=(
            "# Structure des ressources du système de retraite, par poste",
            "# source_id: cor_comptes_systeme_retraite",
            "# unite: part des ressources de l'année, en fraction",
            "# fiabilite:",
            "#   haute (2004-…) : parts publiées par le COR dans son rapport annuel,",
            "#             calculées par le SG-COR sur les rapports à la Commission",
            "#             des comptes de la Sécurité sociale, et recontrôlées par",
            "#             scripts/verifier_donnees.py contre le classeur du rapport.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire ce que « ressources » contient. Deux tiers sont des cotisations",
            "# assises sur des revenus d'activité, c'est-à-dire la seule chose qu'un",
            "# compte notionnel sache créditer. Le reste ne l'est pas : la",
            "# contribution d'équilibre que l'État verse au régime de ses propres",
            "# fonctionnaires — dont le taux est fixé pour ÉQUILIBRER et non pour",
            "# acquérir —, des impôts et taxes affectés, des subventions d'équilibre",
            "# aux régimes spéciaux, des transferts de la branche famille et de",
            "# l'Unédic. Le coefficient d'équilibre de la page « Coût » suppose ces",
            "# ressources-là inchangées ; ces parts disent de quoi cette hypothèse",
            "# est faite.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="part_droits_derives",
        chemin=REFERENCE / "macro" / "part_droits_derives.csv",
        cles=("annee",),
        colonne="part",
        source=source_part_droits_derives,
        origine="COR, compléments du rapport annuel de juin 2024, "
                "masses de pensions de droit direct et de droit dérivé",
        decimales=6,
        tolerance=5.1e-7,
        niveau="haute",
        entete=(
            "# La part des pensions de RÉVERSION dans la masse versée",
            "# source_id: cor_regimes",
            "# unite: part de la masse de prestations, en fraction",
            "# fiabilite:",
            "#   haute (2010-2070) : masses publiées par le COR dans les",
            "#             compléments de son rapport annuel, recomposées par",
            "#             scripts/verifier_donnees.py et recontrôlées contre la",
            "#             ventilation que la DREES publie de son côté.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À ne pas recalculer une réversion que le modèle ne calcule pas.",
            "# Le rapport de masses par lequel cout.py fait réagir la dépense est",
            "# celui des droits DIRECTS des treize cas types ; la base à laquelle",
            "# il s'applique porte aussi les droits dérivés. Sans cette part, un",
            "# scénario notionnel réduisait la réversion dans la même proportion",
            "# que les pensions de droit direct, sans que rien ne l'ait décidé.",
            "#",
            "# CE QU'ELLE DIT, ET IL FAUT LE LIRE",
            "# -----------------------------------",
            "# La réversion recule, et c'est la projection du COR qui le dit :",
            "# 12,4 % de la masse en 2010, 10,4 % en 2024, 9,5 % en 2040, 5,7 %",
            "# en 2070. Les carrières des femmes se rapprochent de celles des",
            "# hommes, et une pension de réversion différentielle s'éteint à",
            "# mesure que la pension propre du survivant monte.",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE S'EN SERVIR",
            "# ------------------------------------------",
            "# 1. ELLE EST CONSTRUITE. Douze des vingt-deux régimes du classeur",
            "#    publient leur droit dérivé à part ; pour les dix autres — dont",
            "#    la fonction publique d'État et la CNRACL, qui pèsent — c'est la",
            "#    différence entre la masse de prestations et le droit direct.",
            "#    Cette différence porte aussi un petit résidu de prestations qui",
            "#    n'est ni l'un ni l'autre : 0,3 % des prestations là où les trois",
            "#    blocs permettent de le mesurer. La part est donc très",
            "#    légèrement surestimée, et jamais de plus de ce résidu.",
            "# 2. LE MILLÉSIME est celui des compléments de JUIN 2024, seul",
            "#    publié, quand le reste du dépôt tourne sur le COR 2026.",
            "# 3. HORS DE 2010-2070, la valeur de bord est reconduite, et la",
            "#    fiabilité tombe à « estimée » : la dépense observée remonte à",
            "#    1959, cette ventilation non.",
            "# 4. LE RAFP EST ÉCARTÉ, le périmètre du système de retraite",
            "#    excluant la capitalisation ; le FSV n'a pas de masse de",
            "#    pensions à ventiler.",
            "#",
            "# pensions_droits.csv porte la ventilation de la DREES, qui la",
            "# contrôle sur 2020-2024.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pensions_droits",
        chemin=REFERENCE / "macro" / "pensions_droits.csv",
        cles=("annee", "categorie"),
        colonne="montant_meur",
        source=source_pensions_droits,
        origine="DREES, Comptes de la protection sociale, postes E11-21.1 et "
                "E11-22.1",
        decimales=2,
        tolerance=0.011,
        unite=" M€",
        niveau="certifiee",
        entete=(
            "# Pensions de droit direct et de droit dérivé, tous régimes, France",
            "# source_id: drees_comptes_protection_sociale",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   certifiee (2020-2024) : sous-postes E11-21.1 et E11-22.1 des",
            "#             Comptes de la protection sociale, recontrôlés par",
            "#             scripts/verifier_donnees.py contre l'API de la DREES.",
            "#",
            "# POURQUOI SI COURT, ET POURQUOI QUAND MÊME",
            "# ------------------------------------------",
            "# La DREES ne publie ces deux sous-postes que depuis 2020, là où le",
            "# risque vieillesse-survie entier remonte à 1959. Cinq années ne",
            "# font pas une série, et celle-ci n'en est pas une : elle CONTRÔLE",
            "# part_droits_derives.csv, qui couvre 2010-2070 mais vient du COR.",
            "# Deux producteurs qui trouvent la même part de réversion à six",
            "# centièmes de point près valent mieux qu'un seul qui l'affirme.",
            "#",
            "# CE QUE LEUR SOMME N'EST PAS",
            "# ----------------------------",
            "# 401,4 milliards en 2024, contre 426,7 pour le risque",
            "# vieillesse-survie entier de depenses_retraite.csv. L'écart est le",
            "# minimum vieillesse, les prestations liées à la dépendance des",
            "# personnes âgées et la retraite supplémentaire, que le poste large",
            "# porte aussi.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="comptes_complementaires",
        chemin=REFERENCE / "regimes" / "comptes_complementaires.csv",
        cles=("annee", "regime", "poste"),
        colonne="part_pib",
        source=source_comptes_complementaires,
        origine="COR, compléments du rapport annuel de juin 2024, "
                "projections détaillées par régime",
        decimales=9,
        tolerance=5.1e-10,
        niveau="haute",
        entete=(
            "# Le compte de chaque caisse complémentaire, année par année, jusqu'en 2070",
            "# source_id: cor_regimes",
            "# unite: part du PIB de l'année, en fraction",
            "# fiabilite:",
            "#   haute (2010-2070) : compléments du rapport annuel du COR de juin",
            "#             2024, classeur des projections détaillées par régime,",
            "#             scénario de référence ; recontrôlés par",
            "#             scripts/verifier_donnees.py contre le classeur.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À projeter chaque complémentaire sous les décisions 36 à 48 du",
            "# programme (integration_complementaires.py, action 186, chantier 6) :",
            "# une caisse vit de ses cotisations et de ses réserves, et rejoint le",
            "# régime général l'année où elles s'épuisent. Le classeur en donne la",
            "# trajectoire à législation inchangée ; la projection en retire ce que",
            "# les décisions coupent.",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE S'EN SERVIR",
            "# ------------------------------------------",
            "# 1. LE MILLÉSIME : celui de juin 2024, le seul publié",
            "#    (structure_financement.csv dit pourquoi).",
            "# 2. LES POSTES : depenses et ressources totales, produits financiers",
            "#    compris dans les ressources ; solde_elargi, leur différence ;",
            "#    reserves, en fin d'année, que le COR ramène à zéro quand elles",
            "#    s'épuisent, un « besoin de financement » couvrant alors le solde.",
            "# 3. LA CNBF est d'un seul tenant, base et complémentaire.",
            "# 4. LES ANNÉES de départ varient : 2019 pour le RCI, 2023 pour la CNBF.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="comptes_regimes",
        chemin=REFERENCE / "regimes" / "comptes_regimes.csv",
        cles=("annee", "regime", "poste"),
        colonne="montant_md",
        source=source_comptes_regimes,
        origine="COR, compléments du rapport annuel de juin 2024, "
                "projections détaillées par régime",
        decimales=6,
        tolerance=5.1e-7,
        niveau="haute",
        entete=(
            "# Les dépenses et les ressources de chaque caisse, année par année, jusqu'en 2070",
            "# source_id: cor_regimes",
            "# unite: milliards d'euros constants de 2023",
            "# fiabilite:",
            "#   haute (2010-2070) : compléments du rapport annuel du COR de juin",
            "#             2024, classeur des projections détaillées par régime,",
            "#             scénario de référence ; recontrôlés par",
            "#             scripts/verifier_donnees.py contre le classeur.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À la page « Les régimes de retraite » (action 193) : ce que chaque caisse",
            "# encaisse et dépense, d'année en année. comptes_complementaires.csv",
            "# en porte la part de PIB. Coût prolonge la pension Agirc-Arrco",
            "# au rythme de la dépense par retraité après le dernier barème.",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE S'EN SERVIR",
            "# ------------------------------------------",
            "# 1. LE MILLÉSIME : celui de juin 2024, le seul publié",
            "#    (structure_financement.csv dit pourquoi) ; observé jusqu'en",
            "#    2023, projeté au-delà, à législation inchangée.",
            "# 2. DES EUROS DE 2023, non des euros courants : 2023 se recoupe aux",
            "#    comptes clos de la Commission des comptes de la Sécurité sociale",
            "#    (FPE 60,2 Md€, CNRACL 27,0 Md€ de charges vieillesse), les autres",
            "#    années non.",
            "# 3. LES RESSOURCES comprennent les produits financiers et ce que",
            "#    l'État ou d'autres caisses versent à l'équilibre : là où elles",
            "#    égalent les dépenses (FPE, SNCF, RATP), un tiers comble l'écart.",
            "# 4. LA CNBF est d'un seul tenant, base et complémentaire.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="structure_financement_regimes",
        chemin=REFERENCE / "regimes" / "structure_financement.csv",
        cles=("annee", "regime", "poste"),
        colonne="part",
        source=source_structure_financement_regimes,
        origine="COR, compléments du rapport annuel de juin 2024, "
                "projections détaillées par régime",
        decimales=6,
        tolerance=5.1e-7,
        niveau="haute",
        entete=(
            "# Qui finance chaque régime : cotisations, État, transferts, et ce",
            "# que personne ne couvre",
            "# source_id: cor_regimes",
            "# unite: part du financement du régime pour l'année, en fraction",
            "# fiabilite:",
            "#   haute (2010-2070) : parts publiées par le COR dans les",
            "#             compléments de son rapport annuel, et recontrôlées par",
            "#             scripts/verifier_donnees.py contre son classeur.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À répondre à une question que structure_ressources_retraite.csv",
            "# ne sait poser que pour le système entier : un scénario qui",
            "# remplace tous les taux par 18 % déplace-t-il une charge vers",
            "# l'ÉTAT ou vers les CAISSES ? La réponse dépend du régime. Les",
            "# employeurs de l'État financent 86 % de sa fonction publique par",
            "# leur contribution — l'État lui-même 74 points, ses établissements",
            "# publics, La Poste et Orange le reste (jaune pensions annexé au",
            "# PLF 2027, tableau D-3) —, et l'État 61 % de la SNCF par une",
            "# subvention ; la CNRACL ne reçoit rien de lui et porte un besoin",
            "# de financement que personne ne couvre — 7 % en 2023, 49 % en 2070.",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE S'EN SERVIR",
            "# ------------------------------------------",
            "# 1. LE MILLÉSIME. Ces parts viennent des compléments du rapport de",
            "#    JUIN 2024, seul millésime publié : ni 2025 ni 2026 ne les ont",
            "#    reconduits. Le reste du dépôt tourne sur le COR 2026. Mélanger",
            "#    les deux coudrait deux exercices de projection.",
            "# 2. LES ANNÉES. Six seulement — 2010, 2015, 2023, 2030, 2040, 2050",
            "#    et 2070 selon les régimes — parce que le classeur ne publie",
            "#    cette ventilation qu'à ces dates-là. Ce n'est pas une série",
            "#    annuelle, et interpoler serait inventer.",
            "# 3. LES PARTS NE SOMMENT PAS TOUJOURS À UN. Cent couples (régime,",
            "#    année) sur 134 somment à un à un millième près ; les autres",
            "#    s'en écartent jusqu'à onze pour cent. C'est ce que le classeur",
            "#    publie, et on ne normalise pas.",
            "# 4. LA FONCTION PUBLIQUE D'ÉTAT EST D'UN SEUL TENANT, civils et",
            "#    militaires confondus, là où le reste du dépôt les sépare.",
            "# 5. LE SCHÉMA DE FINANCEMENT A CHANGÉ DEPUIS. Ces parts décrivent une",
            "#    subvention d'État versée AU régime. Depuis le 1er janvier 2025, la",
            "#    CNAV équilibre en dernier ressort les régimes fermés — SNCF, RATP,",
            "#    mines, SEITA, CNIEG, CRPCEN, Banque de France, entre autres (3° de",
            "#    l'article L. 134-3 CSS) — et l'État la compense par crédits",
            "#    budgétaires (8° de l'article L. 241-3), nets de la compensation",
            "#    démographique et des cotisations que la fermeture a portées au",
            "#    régime général et à l'Agirc-Arrco. Lu dans les projets annuels de",
            "#    performances du PLF 2026 (`pap_regimes_subventionnes.csv`) ; le",
            "#    classeur du COR, antérieur, ne le connaît pas, et le poste",
            "#    `subventions_equilibre` d'après 2025 est à lire comme « ce que le",
            "#    régime coûte à la solidarité nationale », par la CNAV ou par l'État.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="cotisants_regimes",
        chemin=REFERENCE / "regimes" / "cotisants.csv",
        cles=("annee", "caisse"),
        colonne="cotisants",
        source=source_cotisants_regimes,
        origine="COR, compléments du rapport annuel de juin 2024, "
                "projections détaillées par régime",
        decimales=0,
        tolerance=0.51,
        unite=" cotisants",
        niveau="haute",
        entete=(
            "# Cotisants de chaque régime, observés puis projetés",
            "# source_id: cor_regimes",
            "# unite: personnes",
            "# fiabilite:",
            "#   haute (2010-2070) : effectifs publiés par le COR dans les",
            "#             compléments de son rapport annuel, et recontrôlés par",
            "#             scripts/verifier_donnees.py contre son classeur.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À PONDÉRER les cas types du côté de la RECETTE. La page « Coût »",
            "# fait réagir la recette du système 4 par un rapport de cotisations",
            "# calculé sur la grille des cas types ; chaque cas type y pesait",
            "# jusqu'ici le nombre de RETRAITÉS de sa caisse, faute d'une série",
            "# de cotisants, ce qui surreprésentait les régimes qui s'éteignent.",
            "# Cette série donne les cotisants, et les projette : la SNCF n'en a",
            "# plus aucun en 2070, la CNIEG cinquante et un.",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE S'EN SERVIR",
            "# ------------------------------------------",
            "# 1. LE MILLÉSIME. Ces effectifs viennent des compléments du rapport",
            "#    de JUIN 2024, seul millésime publié : ni 2025 ni 2026 ne les",
            "#    ont reconduits. Le reste du dépôt tourne sur le COR 2026.",
            "# 2. L'ANNÉE DE DÉPART VARIE d'une caisse à l'autre : 2010 le plus",
            "#    souvent, 2015 pour la fonction publique d'État, 2019 pour le",
            "#    RCI, 2023 pour la CNRACL. Hors de la fenêtre de chaque caisse,",
            "#    la valeur de bord est reconduite au niveau « estimée ».",
            "# 3. UN COTISANT DE CAISSE N'EST PAS UNE PERSONNE : un polyaffilié",
            "#    compte dans chacune de ses caisses. Les poids qu'on en tire sont",
            "#    RELATIFS, comme ceux des retraités.",
            "# 4. LA FONCTION PUBLIQUE D'ÉTAT EST D'UN SEUL TENANT, civils et",
            "#    militaires confondus. Le partage entre les deux cas types qui",
            "#    la réclament est une décision du modèle, écrite dans",
            "#    donnees/cotisants.py.",
            "# 5. LA FEUILLE DU FSPOEIE MENT SUR SON UNITÉ : « en milliers »",
            "#    au-dessus de valeurs en millions. Elles sont rendues en",
            "#    personnes, 17 349 cotisants en 2024 et non dix-sept, ce que le",
            "#    jaune pensions annexé au PLF 2027 recoupe (tableau D-5 bis :",
            "#    16 079 au 31 décembre 2024).",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="retraites_regimes",
        chemin=REFERENCE / "regimes" / "retraites_projetes.csv",
        cles=("annee", "caisse"),
        colonne="retraites",
        source=source_retraites_regimes,
        origine="COR, compléments du rapport annuel de juin 2024, "
                "projections détaillées par régime",
        decimales=0,
        tolerance=0.51,
        unite=" retraités",
        niveau="haute",
        entete=(
            "# Retraités de droit direct de chaque régime, observés puis projetés",
            "# source_id: cor_regimes",
            "# unite: personnes",
            "# fiabilite:",
            "#   haute (2010-2070) : effectifs publiés par le COR dans les",
            "#             compléments de son rapport annuel, et recontrôlés par",
            "#             scripts/verifier_donnees.py contre son classeur.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À PROLONGER la pondération des cas types au-delà de la dernière",
            "# enquête de la DREES (effectifs_retraites.csv, 2004-2024). La page",
            "# « Coût » y reconduisait la répartition de 2024 : la fonction",
            "# publique d'État gardait sa part des retraités jusqu'en 2070, quand",
            "# le COR tient ses civils en recul et l'ensemble de ses retraités",
            "# stable, et la CNRACL la sienne, quand il la fait croître de",
            "# moitié. Les caisses que la grille prolonge ainsi sont nommées dans",
            "# donnees/effectifs.py (action 147 de la feuille de route, étape 9).",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE S'EN SERVIR",
            "# ------------------------------------------",
            "# 1. LE MILLÉSIME. Ces effectifs viennent des compléments du rapport",
            "#    de JUIN 2024, seul millésime publié : ni 2025 ni 2026 ne les",
            "#    ont reconduits. Le reste du dépôt tourne sur le COR 2026.",
            "# 2. L'ANNÉE DE DÉPART VARIE d'une caisse à l'autre : 2010 le plus",
            "#    souvent, 2015 pour la fonction publique d'État, 2019 pour le",
            "#    RCI, 2023 pour la CNRACL.",
            "# 3. UN RETRAITÉ DE CAISSE N'EST PAS UNE PERSONNE : un polypensionné",
            "#    compte dans chacune de ses caisses, et l'Ircantec ou le RCI,",
            "#    dont les retraités ont presque tous une autre pension, croissent",
            "#    bien plus vite que les personnes.",
            "# 4. LA FONCTION PUBLIQUE D'ÉTAT est partagée par le COR lui-même",
            "#    entre civils et militaires, sous les codes de la DREES. La",
            "#    ligne fonction_publique_etat est son ensemble, « sans double",
            "#    comptes » : civils et militaires n'y somment pas, parce que qui",
            "#    touche les deux pensions compte dans chacun. Ne pas additionner",
            "#    les trois.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="transferts_retraite",
        chemin=REFERENCE / "macro" / "transferts_retraite.csv",
        cles=("annee", "poste"),
        colonne="montant_meur",
        source=source_transferts_retraite,
        origine="rapports à la Commission des comptes de la Sécurité sociale, "
                "fiches CNAF, Agirc-Arrco, Ircantec et CNAV",
        decimales=1,
        tolerance=0.06,
        unite=" M€",
        niveau="haute",
        entete=(
            "# Ce que la branche famille et l'assurance chômage versent à la retraite",
            "# source_id: dss_ccss_transferts_retraite",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   haute (2011-…) : comptes arrêtés, lus dans les rapports à la",
            "#             Commission des comptes de la Sécurité sociale — fiche de",
            "#             la CNAF (AVPF, majorations pour enfants), fiches de",
            "#             l'Agirc-Arrco et de l'Ircantec (points des chômeurs payés",
            "#             par l'Unédic) —, recontrôlés par scripts/verifier_donnees.py",
            "#             contre le rapport de l'année suivante, et confrontés au",
            "#             « dont CNAF, dont Unédic » du COR là où il existe.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Le poste « transferts d'organismes extérieurs » du compte du système",
            "# de retraite est un agrégat. Cette série le ventile par celui qui paie :",
            "# la CNAF finance les droits liés aux enfants — cotisations d'assurance",
            "# vieillesse des parents au foyer, majorations de pension pour trois",
            "# enfants —, l'Unédic les points de retraite complémentaire des",
            "# chômeurs. Le compte notionnel du dépôt SUPPRIME les droits que la",
            "# CNAF finance ; il ne peut pas compter comme acquise la recette qui",
            "# les paie, et c'est ici qu'on lit ce qu'elle vaut.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="impots_retraite_remuneration",
        chemin=REFERENCE / "macro" / "impots_retraite_remuneration.csv",
        cles=("annee", "poste"),
        colonne="montant_meur",
        source=source_impots_retraite_remuneration,
        origine="rapports à la Commission des comptes de la Sécurité sociale, "
                "fiche « contributions sociales et recettes fiscales brutes », "
                "section CNAV",
        decimales=1,
        tolerance=0.06,
        unite=" M€",
        niveau="haute",
        entete=(
            "# Les impôts de la retraite qui sont assis sur une rémunération",
            "# source_id: dss_ccss_impots_retraite",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   haute (2019-…) : comptes arrêtés, lus dans la fiche",
            "#             « contributions sociales et recettes fiscales brutes »",
            "#             des rapports à la Commission des comptes de la Sécurité",
            "#             sociale, section CNAV, recontrôlés par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# La proposition du Parti libéral cesse d'affecter à la retraite les",
            "# impôts et taxes qui la financent, et rend la moitié de cette recette",
            "# aux salaires. Encore faut-il savoir ce qui, dans ce poste, est",
            "# prélevé SUR UNE RÉMUNÉRATION : le reste est assis sur du capital,",
            "# sur des pensions ou sur un chiffre d'affaires, et le rendre au",
            "# salarié n'aurait pas de sens. Le droit en désigne deux, et deux",
            "# seulement :",
            "#",
            "#   taxe sur les salaires   article 231 du code général des impôts,",
            "#                           dont l'article L. 131-8, 1° du code de la",
            "#                           sécurité sociale verse 58,35 % à la branche",
            "#                           vieillesse ;",
            "#   forfait social          article L. 137-15, dont l'article L. 241-3,",
            "#                           1° donne le produit ENTIER à l'assurance",
            "#                           vieillesse.",
            "#",
            "# Et il dit aussi, ce qui est le résultat le plus contre-intuitif de",
            "# cette lecture, que la CSG sur les revenus d'ACTIVITÉ ne finance",
            "# aucune retraite : ses 9,20 points vont à la CNAF (0,95), à",
            "# l'assurance maladie (4,25), à la CADES (0,45), à l'Unédic (1,47) et",
            "# à la CNSA (2,08) — 9,20 exactement (L. 131-8, 3°).",
            "#",
            "# La série commence en 2019 : jusque-là, le fonds de solidarité",
            "# vieillesse recevait sa propre fraction de ces deux impôts, et la",
            "# seule section CNAV aurait sous-estimé le total sans le dire. Depuis",
            "# le 1er janvier 2019, l'article L. 135-3 ne laisse au fonds que de",
            "# la CSG.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="prestations_non_contributives",
        chemin=REFERENCE / "macro" / "prestations_non_contributives.csv",
        cles=("annee", "poste"),
        colonne="montant_meur",
        source=source_prestations_non_contributives,
        origine="DREES, Comptes de la protection sociale",
        decimales=2,
        tolerance=0.006,
        unite=" M€",
        entete=(
            "# Les prestations non contributives que les comptes isolent",
            "# source_id: drees_comptes_protection_sociale",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   certifiee (2020-…) : postes du risque vieillesse-survie des",
            "#             Comptes de la protection sociale, tous régimes,",
            "#             recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À chiffrer les avantages non contributifs que le modèle ne sait",
            "# pas mesurer, et surtout ceux qu'il mesurait FAUX. Un avantage se",
            "# mesure ici en refaisant la pension sans lui, sur treize carrières",
            "# types ; or cette grille n'est pas une population. Aucun de ses cas",
            "# types n'a trois enfants, si bien que la majoration pour enfants y",
            "# valait zéro quand les comptes en portent près de huit milliards.",
            "#",
            "# LE PRODUCTEUR PRIME SUR LE MODÈLE, et c'est le critère 1 de",
            "# data/sources.yaml : là où ces postes existent, ils REMPLACENT la",
            "# ligne calculée au lieu de la compléter.",
            "#",
            "# CE QUE CETTE SÉRIE N'EST PAS",
            "# -----------------------------",
            "# Une histoire. La DREES ne publie ce grain qu'à partir de 2020,",
            "# quand le total du risque remonte à 1959 : cinq années ne font pas",
            "# une tendance, elles font un ordre de grandeur. La page le dit.",
            "#",
            "# Et une partition. Les postes ne se recouvrent pas mais ne couvrent",
            "# pas tout : les bonifications de service, les départs anticipés pour",
            "# handicap et le compte de pénibilité n'ont de poste nulle part.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="droits_derives",
        chemin=REFERENCE / "macro" / "droits_derives.csv",
        cles=("annee", "caisse"),
        colonne="masse_meur",
        source=source_droits_derives,
        origine="DREES, enquête annuelle auprès des caisses de retraite (EACR)",
        decimales=1,
        tolerance=0.06,
        unite=" M€",
        entete=(
            "# La réversion : ce que les caisses versent aux survivants",
            "# source_id: drees_eacr",
            "# unite: millions d'euros courants de l'année",
            "# fiabilite:",
            "#   certifiee (2004-2024) : effectifs et montant mensuel moyen du",
            "#             droit dérivé, feuille A-Cadrage du classeur diffusé par",
            "#             la DREES, recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À chiffrer la première dépense non contributive du système, et la",
            "# seule ligne de `legislation/avantages_non_contributifs.yaml` que le",
            "# modèle ne calculera jamais : il décrit une carrière, pas un ménage,",
            "# et n'a ni conjoint, ni date de décès, ni ressources du survivant.",
            "# Là où les autres avantages se mesurent en retirant une règle et en",
            "# refaisant la pension, celui-ci se LIT.",
            "#",
            "# COMMENT LA MASSE EST OBTENUE",
            "# -----------------------------",
            "# Par un produit : le nombre de bénéficiaires d'un droit dérivé",
            "# (champ `ddert` du classeur) par le montant mensuel moyen de ce",
            "# droit-là (colonne `m2`), sur douze mois. La colonne compte : `mont`",
            "# porterait la pension TOTALE du bénéficiaire, droit direct compris,",
            "# et doublerait la masse.",
            "#",
            "# CE QUE LA SOMME DES CAISSES N'EST PAS",
            "# --------------------------------------",
            "# Un effectif de personnes. Un polypensionné touche une réversion à",
            "# la Cnav ET à l'Agirc-Arrco, et la somme des caisses compte deux fois",
            "# la même veuve : 8,5 millions de bénéficiaires contre 4,4 au « Tous",
            "# régimes ». Les MASSES, elles, s'additionnent sans double compte,",
            "# chaque caisse versant la sienne — et leur somme recoupe la ligne",
            "# `tous_regimes` à 2 % près, ce qui est le contrôle interne de cette",
            "# série.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="effectifs_retraites",
        chemin=REFERENCE / "regimes" / "effectifs_retraites.csv",
        cles=("annee", "caisse"),
        colonne="effectifs",
        source=source_effectifs_retraites,
        origine="DREES, enquête annuelle auprès des caisses de retraite (EACR)",
        decimales=0,
        tolerance=0.51,
        unite=" retraités",
        entete=(
            "# Retraités de droit direct, par caisse, France",
            "# source_id: drees_eacr",
            "# unite: personnes",
            "# fiabilite:",
            "#   certifiee (2004-2024) : effectifs de l'enquête annuelle auprès des",
            "#             caisses de retraite, feuille A-Cadrage du classeur diffusé",
            "#             par la DREES, recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# UNE CAISSE PEUT MANQUER UNE ANNÉE, ET CE N'EST PAS UN OUBLI",
            "# ------------------------------------------------------------",
            "# La DREES ne publie pas toutes les caisses toutes les années : la",
            "# coordination RATP paraît en 2020, 2021, 2023 et 2024, et pas en",
            "# 2022. Le dépôt reconduit alors la dernière valeur connue, comme",
            "# il le fait partout ; mais la série se charge en `ponctuelle` et",
            "# non en escalier, si bien que l'année reconduite tombe au niveau",
            "# `estimee`. Une enquête n'est pas un barème : l'année absente",
            "# d'un barème n'a pas changé, celle d'une enquête n'a pas été",
            "# MESURÉE, et la dire certifiée prêterait au producteur un chiffre",
            "# qu'il n'a pas publié. Le niveau `certifiee` annoncé ci-dessus",
            "# vaut donc pour les années ÉCRITES, et pour elles seules.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À PONDÉRER les cas types de la page « Coût ». Ils ont d'abord pesé",
            "# d'un poids égal, faute de source : l'agent de conduite comptait",
            "# autant que le salarié au salaire moyen, alors qu'il y a cent fois",
            "# moins de retraités à la SNCF qu'à la Cnav. Ces effectifs disent le",
            "# rapport, et la page le porte désormais.",
            "#",
            "# LA CAISSE EST DÉSIGNÉE PAR SON CODE",
            "# ------------------------------------",
            "# La DREES rebaptise ses caisses sans changer leur code — « SSI",
            "# complémentaire » est devenue « RCI complémentaire » —, et elle en",
            "# renumérote : la Cnav porte le code 0010 jusqu'en 2019 puis 0015,",
            "# sur un champ légèrement plus large. Le code est donc conservé tel",
            "# quel, la colonne `caisse` porte le libellé de la dernière campagne,",
            "# et le raccord des deux codes d'une même caisse est une décision du",
            "# modèle, écrite dans donnees/effectifs.py.",
            "#",
            "# CE QU'UN EFFECTIF DE CAISSE N'EST PAS",
            "# --------------------------------------",
            "# Ce n'est pas un effectif de personnes : un polypensionné compte dans",
            "# chacune de ses caisses, et la somme des caisses dépasse d'un tiers le",
            "# « Tous régimes » (code 0000) qui, lui, compte les personnes. C'est la",
            "# raison pour laquelle les poids des cas types sont RELATIFS et que",
            "# docs/limites.md §5 bis dit le sens du biais qui reste.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pensions_moyennes",
        chemin=REFERENCE / "regimes" / "pensions_moyennes.csv",
        cles=("annee", "caisse"),
        colonne="pension",
        source=source_pensions_moyennes,
        origine="DREES, enquête annuelle auprès des caisses de retraite (EACR)",
        decimales=1,
        tolerance=0.051,
        unite=" €",
        entete=(
            "# Pension mensuelle moyenne de droit direct, par caisse, France",
            "# source_id: drees_eacr",
            "# unite: euros bruts par mois, en euros de l'année",
            "# fiabilite:",
            "#   certifiee (2004-2024) : enquête annuelle auprès des caisses de",
            "#             retraite, feuille A-Cadrage, champ `ddir`, colonne `m1`,",
            "#             recontrôlées par scripts/verifier_donnees.py ; recoupées",
            "#             au panorama de la DREES de 2026, fiche 5, tableaux 1 et 2",
            "#             complémentaires, par tests/test_pensions_moyennes.py.",
            "#",
            "# QUI, ET QUOI",
            "# -------------",
            "# Les retraités de droit direct d'`effectifs_retraites.csv`, vivants au",
            "# 31 décembre, où qu'ils résident ; dans la fonction publique, les",
            "# titulaires d'une pension d'invalidité de 62 ans ou plus en sont. Leur",
            "# pension est celle de leur travail, minimum de pension compris : sans",
            "# la réversion, ni la majoration pour trois enfants, ni le minimum",
            "# vieillesse. Un versement forfaitaire unique n'est pas une pension :",
            "# la RAFP n'a ici que ses rentes, et non ses capitaux.",
            "# UNE EXCEPTION : `cssm_mayotte`, dont la DREES ne publie que la",
            "# pension totale de tous les bénéficiaires, réversion comprise.",
            "#",
            "# CE N'EST PAS CE QUE TOUCHE UN RETRAITÉ",
            "# ---------------------------------------",
            "# Chaque caisse ne compte que ce qu'elle verse ; un retraité touche",
            "# d'ordinaire plusieurs pensions, et une carrière courte dans une",
            "# caisse n'y laisse qu'une petite pension. Seule la ligne",
            "# `tous_regimes` compte des personnes, et leurs pensions réunies.",
            "#",
            "# LES RUPTURES",
            "# -------------",
            "# `cnav` : le régime général sans les artisans et les commerçants",
            "# jusqu'en 2018 (code 0010 de la DREES), avec eux depuis 2019 (0015).",
            "# Sur un même champ, la DREES trouve 2,8 % de hausse de 2014 à 2024,",
            "# prix déduits ; la série en ferait 8,5. `agirc_arrco` commence en",
            "# 2018, l'Agirc et l'Arrco réunies.",
            "# `msa_exploitants` : sans les résidents des départements et régions",
            "# d'outre-mer avant 2016. Le fichier diffusé n'a aucun montant pour la",
            "# CNAVPL, ni pour ses complémentaires.",
            "#",
            "# Coût lit 2004 et 2024 pour l’Ircantec, 2024 pour l’Agirc-Arrco. Ne pas modifier",
            "# ces valeurs à la main : elles seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="effectifs_reversions",
        chemin=REFERENCE / "regimes" / "effectifs_reversions.csv",
        cles=("annee", "caisse"),
        colonne="reversions_seules",
        source=source_effectifs_reversions,
        origine="DREES, enquête annuelle auprès des caisses de retraite (EACR)",
        decimales=0,
        tolerance=0.51,
        unite=" veuves et veufs",
        entete=(
            "# Veuves et veufs qui n'ont que la réversion, par caisse, France",
            "# source_id: drees_eacr",
            "# unite: personnes",
            "# fiabilite:",
            "#   certifiee (2004-2024) : effectifs de l'enquête annuelle auprès des",
            "#             caisses de retraite, feuille A-Cadrage, champ `dders`,",
            "#             recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# Au 31 décembre, qui touche une réversion de la caisse sans y avoir de",
            "# pension pour son propre travail. Avec `effectifs_retraites.csv`, tous",
            "# les bénéficiaires de la caisse, une fois chacun. Une personne compte",
            "# dans chacune de ses caisses. Sert à la page des caisses, à côté des",
            "# retraités ; aucun calcul ne le lit.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="minimum_contributif_liquidants",
        chemin=REFERENCE / "regimes" / "minimum_contributif_liquidants.csv",
        cles=("annee", "caisse", "sexe"),
        colonne="part",
        source=source_minimum_contributif_liquidants,
        origine="DREES, enquête annuelle auprès des caisses de retraite (EACR)",
        decimales=2,
        tolerance=0.005,
        unite=" %",
        entete=(
            "# Part des nouveaux retraités dont la pension est portée au minimum contributif",
            "# source_id: drees_eacr",
            "# unite: pour cent des nouveaux retraités de droit direct de la caisse",
            "# fiabilite:",
            "#   certifiee (2012-2024) : feuille E-Minima du second classeur de",
            "#             l'EACR diffusé par la DREES, rapportée au champ nl_ddir de",
            "#             sa feuille A-Cadrage, recontrôlées par",
            "#             scripts/verifier_donnees.py. L'année 2024 est une",
            "#             ESTIMATION de la DREES, que la campagne de 2025 remplacera.",
            "#",
            "# CE QUE LA PART COMPTE",
            "# ----------------------",
            "# Au numérateur, les nouveaux retraités de l'année dont la pension a été",
            "# portée au minimum contributif ; au dénominateur, les nouveaux",
            "# retraités de droit direct de la même caisse, vivants au 31 décembre.",
            "# C'est la part que l'Études et résultats n° 1297 de la DREES trace",
            "# (février 2024, graphique 1) : 17,5 % au régime général et 25,1 % à la",
            "# MSA salariés pour les liquidants de 2021, que ce fichier redonne. Le",
            "# sexe n'est ventilé que depuis 2022.",
            "#",
            "# UNE ANNÉE GROSSIT D'UNE CAMPAGNE À L'AUTRE",
            "# -------------------------------------------",
            "# La Cnav transmet ses chiffres avec un an de retard, et ceux d'une",
            "# année croissent à mesure que ses dossiers se traitent : les",
            "# liquidants de 2021 comptent 14,9 % de bénéficiaires à la campagne de",
            "# 2021, 17,5 % à celle de 2022. Le millésime le plus RÉCENT est",
            "# retenu, comme pour les effectifs : 27,1 % en 2012, là où l'étude,",
            "# plus ancienne, lisait 27,6 %. Le type a changé de nom",
            "# (mico_servi jusqu'à la campagne de 2022, mico_traité_servi depuis,",
            "# la Cnav ne distinguant plus les dossiers traités) ; la dernière année",
            "# est l'estimation de la DREES (mico_estimation_drees).",
            "#",
            "# LES DEUX CODES DE LA CNAV",
            "# --------------------------",
            "# Le plus récent l'emporte, au numérateur comme au dénominateur : les",
            "# bénéficiaires viennent du code 0015, qui reprend toutes les années",
            "# depuis 2012, et les liquidants de 2012 à 2018 de l'ancien code 0010,",
            "# le seul qui les porte. En 2019, seule année où les deux flux",
            "# coexistent, le nouveau compte 5 % de liquidants de plus.",
            "#",
            "# LES RÉGIMES ALIGNÉS RÉUNIS",
            "# ---------------------------",
            "# La caisse regimes_alignes est le champ de TRAJECTOiRE : le régime",
            "# général, indépendants compris, et la MSA salariés, leurs",
            "# bénéficiaires rapportés à leurs deux flux. Elle commence en 2019,",
            "# première année où la somme compte des PERSONNES. Avant la",
            "# liquidation unique des régimes alignés (Lura, pensions prenant effet",
            "# depuis le 1er juillet 2017), un polypensionné des deux caisses",
            "# liquide dans chacune et compte dans les deux flux : 96 % des",
            "# liquidants de la MSA salariés étaient polypensionnés en 2012, selon",
            "# l'étude. La Lura s'installe en deux ans : 19 % du flux de la MSA",
            "# salariés en 2017, 60 % en 2018, 72 % en 2019, 76 à 78 % ensuite",
            "# (modalité Liq = Lura du cadrage), et le minimum moyen que la caisse",
            "# sert n'atteint qu'en 2019 son niveau d'après la Lura",
            "# (minimum_contributif_montant.csv). 2019 est aussi la première année",
            "# que la Cnav porte sous le code 0015 aux deux termes de la part, un",
            "# même champ, indépendants compris : le nouveau code y compte 32 287",
            "# liquidants de plus que l'ancien, dont 32 751 de plus au titre de la",
            "# Lura, ce que la Sécurité sociale des indépendants liquidait.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À CONFRONTER : le modèle ne la lit pas. scripts/part_minimum_contributif.py",
            "# y oppose la part que les grilles de carrières de la page Coût",
            "# calculent au scénario 1, et data/reference/referents.yaml celle que",
            "# TRAJECTOiRE publie (action 137).",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="minimum_contributif_montant",
        chemin=REFERENCE / "regimes" / "minimum_contributif_montant.csv",
        cles=("annee", "caisse", "sexe"),
        colonne="montant",
        source=source_minimum_contributif_montant,
        origine="DREES, enquête annuelle auprès des caisses de retraite (EACR)",
        decimales=1,
        tolerance=0.05,
        unite=" €",
        entete=(
            "# Montant moyen du minimum contributif des nouveaux retraités qui en bénéficient",
            "# source_id: drees_eacr",
            "# unite: euros courants bruts par mois",
            "# fiabilite:",
            "#   certifiee (2012-2023) : colonne m1 de la feuille E-Minima du second",
            "#             classeur de l'EACR diffusé par la DREES, recontrôlée par",
            "#             scripts/verifier_donnees.py, qui rejette toute valeur",
            "#             au-delà du minimum contributif majoré mensuel de l'année.",
            "#",
            "# CE QUE LE MONTANT EST",
            "# ----------------------",
            "# Pour les régimes du privé, la colonne m1 de la table E-Minima est le",
            "# « montant moyen de mico » (documentation de l'EACR, version du 18 mai",
            "# 2026) : le complément moyen que le minimum ajoute à la pension des",
            "# nouveaux retraités qu'il relève, non la pension portée au minimum,",
            "# en euros bruts par mois comme tous les montants de l'enquête. C'est",
            "# ce que l'Études et résultats n° 1297 de la DREES appelle le montant",
            "# moyen du Mico, ou le gain mensuel moyen (tableaux 1 et 3). Les",
            "# nouveaux retraités, leurs caisses et leurs années sont ceux de",
            "# minimum_contributif_liquidants.csv, sous la même règle des deux",
            "# codes de la Cnav : le plus récent l'emporte.",
            "#",
            "# LE CONTRÔLE",
            "# ------------",
            "# Un complément ne peut dépasser le minimum lui-même : une valeur",
            "# au-delà du plus haut minimum majoré mensuel en vigueur dans l'année",
            "# (legislation/minimum_contributif.csv : 847,57 € en 2023) est rejetée,",
            "# et non corrigée. La MSA salariés de 2022 l'est : sa colonne y recopie",
            "# l'effectif (13 227 ; 5 771 femmes ; 7 456 hommes). 2024 n'a pas de",
            "# montant : l'estimation de la DREES ne porte que l'effectif.",
            "#",
            "# LA MSA SALARIÉS ET LA LIQUIDATION UNIQUE",
            "# -----------------------------------------",
            "# 34 à 47 € de 2012 à 2017, 74 € en 2018, 95 à 99 € depuis 2019. Avant",
            "# la liquidation unique des régimes alignés (Lura, pensions prenant",
            "# effet depuis le 1er juillet 2017), chaque caisse proratisait son",
            "# minimum à sa part de la carrière, et 96 % des liquidants de la MSA",
            "# salariés étaient polypensionnés en 2012 ; depuis, la caisse qui",
            "# liquide sert un seul minimum, pour toute la carrière alignée. La",
            "# documentation de l'EACR le dit de la pension moyenne de ses",
            "# nouveaux liquidants, en forte hausse à partir de 2017. La Lura",
            "# s'installe en deux ans : 19 % du flux de la caisse en 2017, 60 % en",
            "# 2018, 72 % en 2019, 76 à 78 % ensuite.",
            "#",
            "# LES RÉGIMES ALIGNÉS RÉUNIS",
            "# ---------------------------",
            "# La caisse regimes_alignes, depuis 2019, comme dans",
            "# minimum_contributif_liquidants.csv : la moyenne des deux caisses,",
            "# pondérée par leurs bénéficiaires, les années où l'une et l'autre",
            "# passent le contrôle, donc ni 2022 ni 2024.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À CONFRONTER : le modèle ne la lit pas. scripts/part_minimum_contributif.py",
            "# y oppose, en euros de 2023, le minimum moyen que les grilles de",
            "# carrières de la page Coût servent au scénario 1, et celui que",
            "# TRAJECTOiRE publie (action 137).",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="caracteristiques_retraites",
        chemin=REFERENCE / "macro" / "caracteristiques_retraites.csv",
        cles=("annee", "indicateur", "sexe"),
        colonne="valeur",
        source=source_caracteristiques_retraites,
        origine="DREES, échantillon interrégimes de retraités (EIR)",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# Caractéristiques des retraités par sexe",
            "# source_id: drees_eir_caracteristiques",
            "# unite: milliers, euros par mois, pour cent, années — selon l'indicateur",
            "# fiabilite:",
            "#   certifiee : feuille « Quintiles », colonne « Ensemble », du",
            "#             classeur « Caractéristiques de tous les retraités » de",
            "#             l'EIR, diffusé par la DREES et recontrôlé par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À mesurer de combien le scénario 6 déplace les pensions des femmes",
            "# PLUS que celles des hommes. Le modèle déplaçait toute la",
            "# distribution d'un facteur unique, en sachant que le scénario retire",
            "# des droits non cotisés que les femmes détiennent plus souvent — donc",
            "# que son coût était une borne basse, d'un montant que personne ne",
            "# mesurait. Deux indicateurs suffisent :",
            "#",
            "#   duree_validee_non_cotisee  un compte notionnel ne crédite que ce",
            "#       qui a été cotisé : une année validée sans cotisation n'y porte",
            "#       RIEN, qu'elle vienne de l'AVPF, du chômage, de la maladie ou",
            "#       d'une majoration de durée. C'est le terme qui domine.",
            "#   pension_droit_direct et pension_droit_direct_majorations  leur",
            "#       écart est la majoration pour enfants, proportionnelle à la",
            "#       pension : elle pèse donc un peu MOINS chez les femmes, dont",
            "#       les pensions sont plus basses. Ce terme joue à l'envers de",
            "#       l'intuition, et c'est pourquoi il vaut mieux le lire.",
            "#",
            "# `effectifs` porte en outre le poids des deux sexes — 52,8 % de",
            "# femmes en 2020 —, que le dépôt AJUSTAIT jusque-là sur les trois",
            "# colonnes de la distribution faute de le lire quelque part.",
            "#",
            "# CE QUI N'Y EST PAS, ET QUI IRAIT DANS LE MÊME SENS : ce que le",
            "# minimum de pension APPORTE à ses bénéficiaires. Le classeur en donne",
            "# la part — 46,5 % des femmes contre 26,1 % des hommes — et non le",
            "# montant. Le retirer creuserait l'écart davantage.",
            "#",
            "# CE QUI ANCRE LA GRILLE ÉLARGIE de scripts/grille_large.py (action",
            "# 136, étape 6) : la durée cotisée et la durée validée hors",
            "# majorations, les cinq tranches de durée validée, avec et sans les",
            "# majorations, les monopensionnés et les polypensionnés de deux",
            "# régimes de base selon leur régime principal — des PERSONNES, là où",
            "# les effectifs de caisse comptent un polypensionné dans chacune des",
            "# siennes. Le classeur intitule la durée validée hors majorations",
            "# « durée cotisée hors majoration » ; scripts/fetch/drees_",
            "# caracteristiques_retraites.py dit pourquoi c'est l'intitulé qui se",
            "# trompe.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pensions_residence",
        chemin=REFERENCE / "macro" / "pensions_residence.csv",
        cles=("annee", "residence", "indicateur", "sexe"),
        colonne="valeur",
        source=source_pensions_residence,
        origine="DREES, échantillon interrégimes de retraités (EIR)",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# Les retraités selon leur lieu de résidence",
            "# source_id: drees_eir_caracteristiques",
            "# unite: milliers de retraités (effectifs), euros bruts par mois",
            "# fiabilite:",
            "#   certifiee : feuille « Naissance-Résidence » du classeur",
            "#             « Caractéristiques de tous les retraités » de l'EIR,",
            "#             diffusé par la DREES et recontrôlé par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# `residence` : etranger, france, ensemble — les colonnes « Retraités",
            "# résidents à l'étranger », « Retraités résidents en France » et",
            "# « Ensemble ». `indicateur` : effectifs ; pension_droit_direct et",
            "# pension_droit_direct_majorations, les deux moyennes de droit direct,",
            "# sans et avec les majorations pour enfants ; d1 à d9, q1, mediane et",
            "# q3, les quantiles publiés de la seconde.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À retirer de la distribution des pensions les retraités qui résident",
            "# à l'étranger. Le tableau de la distribution les compte — « résidants",
            "# en France ou à l'étranger », dit sa note —, et la garantie vieillesse",
            "# du scénario 6 ne les sert pas : elle remplace l'ASPA, qui exige une",
            "# résidence stable et régulière en France (article L. 815-1). Ils",
            "# sont 5,5 % des retraités, et presque tous sous le plancher : leur",
            "# pension française moyenne est de 437 € brut par mois, parce que leur",
            "# carrière française a été courte. Les compter gonflait le coût de la",
            "# garantie d'un sixième environ.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pensions_brutes_nettes",
        chemin=REFERENCE / "macro" / "pensions_brutes_nettes.csv",
        cles=("annee", "indicateur"),
        colonne="valeur",
        source=source_pensions_brutes_nettes,
        origine="DREES, tableau 2.1-a (EIR, modèle Ancetre)",
        decimales=0,
        tolerance=0.5,
        unite=" €",
        entete=(
            "# La pension moyenne brute et la nette de tous les retraités",
            "# source_id: drees_pension_nette",
            "# unite: euros courants par mois, montant moyen au 31 décembre",
            "# fiabilite:",
            "#   certifiee : tableau 2.1-a du classeur « Les effectifs de",
            "#             retraités, montants des pensions et âges de départ à la",
            "#             retraite », fin 2022, diffusé par la DREES et",
            "#             recontrôlé par scripts/verifier_donnees.py ; 2023 et",
            "#             2024, que ce tableau n'a pas encore, du panorama « Les",
            "#             retraités et les retraites » de 2026 (fiche 5, tableau",
            "#             1 complémentaire bis, même champ, lu par",
            "#             scripts/fetch/drees_panorama_classeurs.py), en appoint.",
            "#",
            "# `indicateur` : brute_directe et nette_directe, la pension de droit",
            "# direct, majoration pour trois enfants comprise ; brute_totale et",
            "# nette_totale, droit dérivé compris. La nette déduit la CSG, la",
            "# CRDS, la Casa et la cotisation maladie des complémentaires ; ni",
            "# l'ASPA ni les versements forfaitaires uniques n'y sont. Les",
            "# retraités résident en France ou à l'étranger.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire ce que les prélèvements sociaux prennent VRAIMENT à la masse",
            "# des pensions, un moins la nette sur la brute : 6,8 % en 2022, 6,9 %",
            "# en 2024, et non les 9,1 % du taux plein, parce que les petites",
            "# pensions sont exonérées ou au taux réduit et que les retraités de",
            "# l'étranger ne paient rien (src/retraite_notionnelle/depense_nette.py).",
            "# La page Coût en tire la dépense nette de chaque système, au taux de",
            "# son année, puis au dernier publié (DepensesRetraite.taux_effectif).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pensions_brutes_nettes_panorama",
        chemin=REFERENCE / "macro" / "pensions_brutes_nettes.csv",
        cles=("annee", "indicateur"),
        colonne="valeur",
        source=source_pensions_brutes_nettes_panorama,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 5",
        decimales=0,
        tolerance=0.5,
        unite=" €",
        complementaire=True,
    ),
    Certification(
        nom="quintiles_eqcc",
        chemin=REFERENCE / "macro" / "quintiles_eqcc.csv",
        cles=("annee", "quintile", "indicateur", "sexe"),
        colonne="valeur",
        source=source_quintiles_eqcc,
        origine="DREES, échantillon interrégimes de retraités (EIR)",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# Les retraités selon le quintile de leur pension en équivalent",
            "# carrière complète",
            "# source_id: drees_eir_caracteristiques",
            "# unite: milliers de retraités (effectifs), pour cent (proratisation,",
            "#        parts), euros bruts par mois (pensions), années (durée)",
            "# fiabilite:",
            "#   certifiee : feuille « QuintilesEQCC » du classeur « Caractéristiques",
            "#             de tous les retraités » de l'EIR, diffusé par la DREES",
            "#             et recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# `quintile` : q1 à q5, les quintiles de la pension de droit direct",
            "# en équivalent carrière complète de tous les retraités, les deux",
            "# sexes réunis, et ensemble — un retraité sur cent n'a pas de",
            "# quintile, que l'ensemble compte. La pension en équivalent carrière",
            "# complète est la pension divisée par la somme des coefficients de",
            "# proratisation des régimes de base : « 950 / (20 % + 60 %) =",
            "# 1 188 € » ; elle « neutralise l'effet de la proratisation » sans",
            "# dire ce qu'aurait été la pension d'une carrière complète (DREES,",
            "# Conseil d'orientation des retraites, séance du 24 novembre 2022).",
            "# `indicateur` : effectifs ; coefficient_proratisation, moyen ;",
            "# pension_droit_direct et pension_droit_direct_majorations, les deux",
            "# moyennes de droit direct, sans et avec les majorations pour",
            "# enfants ; part_minimum_pension_regime_principal ;",
            "# duree_validee_hors_majoration, moyenne, que le classeur intitule",
            "# « durée cotisée hors majoration » ; et ses cinq tranches,",
            "# part_duree_validee_hors_majoration_moins_10 à _40_plus, en pour",
            "# cent des retraités du quintile.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire ce qu'une carrière courte acquiert par année validée. La",
            "# proratisation retirée, le quintile est celui du gain d'une année ;",
            "# croisé avec les tranches de durée, il range les carrières courtes",
            "# au bas de l'échelle : chez les femmes, le premier quintile compte",
            "# 23,1 % de carrières de moins de dix années validées hors",
            "# majorations, le dernier 0,4 %. La population de",
            "# scripts/grille_large.py (action 136, étape 6) donne aux carrières",
            "# courtes les salaires de tout leur sexe, à des années pleines : la",
            "# série dit où elle devrait les ranger.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="quintiles_eqcc_residents",
        chemin=REFERENCE / "macro" / "quintiles_eqcc_residents.csv",
        cles=("annee", "quintile", "indicateur", "sexe"),
        colonne="valeur",
        source=source_quintiles_eqcc_residents,
        origine="DREES, échantillon interrégimes de retraités (EIR)",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# Les retraités résidant en France selon le quintile de leur pension",
            "# en équivalent carrière complète",
            "# source_id: drees_eir_caracteristiques",
            "# unite: milliers de retraités (effectifs), pour cent (proratisation,",
            "#        parts), euros bruts par mois (pensions), années (durées)",
            "# fiabilite:",
            "#   certifiee : feuille « QuintilesEQCC » du classeur « Caractéristiques",
            "#             de tous les retraités résidant en France » de l'EIR,",
            "#             diffusé par la DREES et recontrôlé par",
            "#             scripts/verifier_donnees.py.",
            "#",
            "# Les quintiles de quintiles_eqcc.csv, mais des seuls retraités qui",
            "# résident en France : rangés entre eux, chaque quintile en compte le",
            "# cinquième. `quintile` : q1 à q5, et ensemble. `indicateur` : ceux de",
            "# quintiles_eqcc.csv — effectifs ; coefficient_proratisation ;",
            "# pension_droit_direct et pension_droit_direct_majorations ;",
            "# part_minimum_pension_regime_principal ;",
            "# duree_validee_hors_majoration, que le classeur intitule « durée",
            "# cotisée hors majoration », et ses cinq tranches —, et d'autres :",
            "# duree_validee, majorations comprises ; duree_cotisee ;",
            "# part_decote, la part des départs avec décote ; part_mono_<régime>",
            "# et part_poly_<régime>, la part des monopensionnés et des",
            "# polypensionnés de deux régimes de base dont c'est le régime",
            "# principal, aux codes de caracteristiques_retraites.csv — en pour",
            "# cent des retraités du quintile. Une case vide du classeur s'y lit",
            "# zéro : aucun militaire au premier quintile des hommes.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À mesurer la population de scripts/grille_large.py (action 136,",
            "# étape 6), qui ne compte que des résidents : ceux de l'étranger,",
            "# 5,5 % des retraités, ont des carrières françaises courtes, que les",
            "# quintiles de tous les retraités rangent avec les autres. Et à dire",
            "# ce que la population n'a pas : 8,8 % des résidentes sont parties",
            "# avec une décote, 17,5 % de celles du premier quintile ; la",
            "# population part au taux plein.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="conditions_selon_l_age_residents",
        chemin=REFERENCE / "macro" / "conditions_selon_l_age_residents.csv",
        cles=("annee", "condition", "indicateur", "sexe"),
        colonne="valeur",
        source=source_conditions_selon_l_age_residents,
        origine="DREES, échantillon interrégimes de retraités (EIR)",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# Les retraités résidant en France selon la condition de leur",
            "# liquidation, leur âge au 31 décembre de l'enquête et leur régime",
            "# de base principal",
            "# source_id: drees_eir_caracteristiques",
            "# unite: milliers de retraités (effectifs), années (âge moyen), pour",
            "#        cent (les tranches d'âge, les régimes)",
            "# fiabilite:",
            "#   certifiee : feuille « CondLiquidation » du classeur",
            "#             « Caractéristiques de tous les retraités résidant en",
            "#             France » de l'EIR, diffusé par la DREES et recontrôlé",
            "#             par scripts/verifier_donnees.py.",
            "#",
            "# Les retraités de droit direct résidant en France, rangés par la",
            "# condition de leur liquidation dans leur régime principal.",
            "# `condition` : carriere_longue, decote, decote_inapplicable,",
            "# surcote, invalidite, inaptitude, autres_motifs, taux_plein_age,",
            "# taux_plein_duree, et ensemble, tous les retraités ; un sur cent n'a",
            "# pas de condition connue. `indicateur` : effectifs ; age_moyen, au",
            "# 31 décembre ; age_moins_50, age_50_55 (de 50 à 54 ans) à",
            "# age_80_85, age_85_plus, la part de la tranche d'âge parmi les",
            "# retraités de la condition ; part_mono_<régime> et",
            "# part_poly_<régime>, la part des monopensionnés et des",
            "# polypensionnés de deux régimes de base de chaque régime principal",
            "# parmi eux (regime_general, fonction_publique_etat_civile,",
            "# fonction_publique_etat_militaire, msa_salaries, cnracl,",
            "# regimes_speciaux, msa_non_salaries, professions_liberales) ; une",
            "# case vide du classeur se lisant zéro.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire la décote de chaque tranche d'âge du stock : la part des",
            "# décotés parmi les retraités de la tranche est l'effectif des",
            "# décotés fois leur part dans la tranche, divisé par celui de tous",
            "# fois la leur. 8,8 % des résidentes de 85 ans et plus de 2020 sont",
            "# parties avec une décote, 4,6 % de celles de 75 à 79 ans, 12,1 % de",
            "# celles de 65 à 69 ans. La population de scripts/grille_large.py y",
            "# prend la décote des générations d'avant 1950, que l'EIR ne suit",
            "# pas une à une (action 138, étape 14). Et celle des régimes",
            "# spéciaux : 4,6 + 1,1 % des 321 milliers de résidents partis avec",
            "# une décote, parmi les 140 milliers des leurs à qui elle",
            "# s'appliquait, sans ceux dont la décote est inapplicable ni ceux",
            "# sans condition connue : 13 %, et 21 % des femmes. La population en",
            "# fait décoter ses agents des IEG et de la conduite. Aucun calcul du",
            "# site ne la lit.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="departs_generations",
        chemin=REFERENCE / "macro" / "departs_generations.csv",
        cles=("generation", "tableau", "colonne", "sexe", "indicateur"),
        colonne="valeur",
        source=source_departs_generations,
        origine="DREES, échantillon interrégimes de retraités (EIR), classeurs d'une génération",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# Les retraités nés en 1950 et en 1953 selon leur âge de liquidation,",
            "# les conditions de leur départ et leur résidence",
            "# source_id: drees_eir_generations",
            "# unite: milliers de retraités (effectifs), pour cent (le reste)",
            "# fiabilite:",
            "#   certifiee : feuilles « ÂgeLiq_Détails », « ÂgeLiq »,",
            "#             « CondLiquidation » et « Naissance-Résidence » des",
            "#             classeurs « Caractéristiques des retraités nés en 1950",
            "#             (EIR 2016) » et « nés en 1953 (EIR 2020) », diffusés par",
            "#             la DREES et recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# Chaque génération vue l'année de son enquête, en 2016 à 66 ans, en",
            "# 2020 à 67 ans : ses retraités de droit direct, tous lieux de",
            "# résidence, rangés par une colonne de l'un des quatre tableaux. Les",
            "# âges et les conditions sont ceux du régime principal.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# tableau : age_liquidation, l'âge de liquidation (avant_60, 60 à 66,",
            "#   67_plus pour les nés en 1953) ; position, la place du départ",
            "#   (avant_age_legal, age_legal, entre l'âge légal et l'âge",
            "#   d'annulation de la décote, age_annulation, apres_annulation) ;",
            "#   condition, la condition de la liquidation (carriere_longue, decote,",
            "#   decote_inapplicable, surcote, invalidite, inaptitude,",
            "#   autres_motifs, taux_plein_age, taux_plein_duree) ; residence, la",
            "#   résidence (france, etranger), sans le lieu de naissance que la",
            "#   feuille croise avec elle. Chaque tableau a sa colonne ensemble,",
            "#   toute la génération.",
            "# indicateur : effectifs ; part, la part de la colonne dans la",
            "#   génération ; carriere_complete, la part des carrières complètes",
            "#   parmi les retraités de la colonne ; et, dans les tableaux",
            "#   age_liquidation, position et residence, condition_<condition>,",
            "#   la part des départs de la colonne pris dans cette condition, une",
            "#   case vide du classeur se lisant zéro. Un retraité sur cent n'a pas",
            "#   de condition connue, et, à 65 ans, une femme née en 1953 sur neuf.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À juger les départs de la population de scripts/grille_large.py",
            "# (action 138, étape 14) génération par génération, quand l'EACR les",
            "# compte année par année, en vagues que les réformes découpent : 46,0 %",
            "# des nés en 1950 sont partis à 60 ans, 14,3 % des nés en 1953 avec",
            "# une surcote, 28,3 % des hommes nés en 1953 en carrière longue. Et à",
            "# donner à la population, qui ne compte que des résidents, la décote",
            "# des seuls résidents de chaque génération : 11,9 % des résidentes",
            "# nées en 1953 sont parties avec une décote, 29,9 % de celles de",
            "# l'étranger, 12,4 % de toutes. Aucun calcul du site ne la lit.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="quintiles_eqcc_generations",
        chemin=REFERENCE / "macro" / "quintiles_eqcc_generations.csv",
        cles=("generation", "quintile", "indicateur", "sexe"),
        colonne="valeur",
        source=source_quintiles_eqcc_generations,
        origine="DREES, échantillon interrégimes de retraités (EIR), classeurs d'une génération",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# Les retraités nés en 1950 et en 1953 selon le quintile de leur",
            "# pension en équivalent carrière complète",
            "# source_id: drees_eir_generations",
            "# unite: milliers de retraités (effectifs), pour cent (proratisation,",
            "#        parts), euros bruts par mois (pensions), années (durées)",
            "# fiabilite:",
            "#   certifiee : feuille « QuintilesEQCC » des classeurs",
            "#             « Caractéristiques des retraités nés en 1950 (EIR",
            "#             2016) » et « nés en 1953 (EIR 2020) », diffusés par la",
            "#             DREES et recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# Chaque génération vue l'année de son enquête, en 2016 à 66 ans, en",
            "# 2020 à 67 ans, ses retraités de droit direct, tous lieux de",
            "# résidence, rangés entre eux : chaque quintile en compte le",
            "# cinquième. `quintile` : q1 à q5, et ensemble. `indicateur` : ceux",
            "# de quintiles_eqcc.csv — effectifs ; coefficient_proratisation ;",
            "# pension_droit_direct et pension_droit_direct_majorations ;",
            "# part_minimum_pension_regime_principal ;",
            "# duree_validee_hors_majoration, que le classeur intitule « durée",
            "# cotisée hors majoration », et ses cinq tranches —, et d'autres :",
            "# duree_validee, majorations comprises ; duree_cotisee ;",
            "# part_carriere_longue et part_decote, la part des départs en",
            "# carrière longue et avec décote, en pour cent des retraités du",
            "# quintile.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire la masse assimilée de chaque génération selon le rang :",
            "# l'écart de la durée cotisée à la durée validée hors majorations, que",
            "# la population de scripts/grille_large.py prend au stock des",
            "# résidents de 2020 (quintiles_eqcc_residents.csv) et qui n'y va pas",
            "# de même (action 138, étape 14). Les hommes nés en 1950 du premier",
            "# quintile ont validé 28 années hors majorations, dont 25 cotisées,",
            "# ceux des trois derniers 41, dont 39 ; ceux du stock de 2020, 9,8 %",
            "# de leur durée sans cotisation au cinquième quintile. Aucun calcul",
            "# du site ne la lit.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="premier_trimestre",
        chemin=REFERENCE / "macro" / "premier_trimestre.csv",
        cles=("generation", "sexe", "trimestre", "age"),
        colonne="part",
        source=source_premier_trimestre,
        origine="DREES, échantillon interrégimes de cotisants (EIC) 2017, données détaillées",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# La part des affiliés d'avant 23 ans qui ont validé, et cotisé, un",
            "# trimestre à chaque âge de 16 à 23 ans, par génération et par sexe",
            "# source_id: drees_eic_droits_valides",
            "# unite: pour cent des affiliés d'avant 23 ans",
            "# fiabilite:",
            "#   certifiee : indicateur « Part_aff », champ « Aff_avant_23ans », du",
            "#             fichier « eic2017_data_drees_er » du jeu « Les droits",
            "#             validés au cours de la carrière », diffusé par la DREES",
            "#             et recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# Chaque génération que l'échantillon interrégimes de cotisants de",
            "# 2017 suit — 1942, 1946, 1950, puis une sur deux de 1954 à 1994 —,",
            "# parmi ses affiliés d'avant 23 ans : la part de ceux qui avaient",
            "# validé, à la fin de l'année de cet âge ou avant, au moins un",
            "# trimestre de ce type.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# trimestre : valide, un trimestre validé, de quelque nature qu'il soit",
            "#   (activité, service national, chômage, maladie, AVPF) ; cotise, un",
            "#   trimestre validé au titre de l'activité professionnelle.",
            "# age : l'âge atteint dans l'année, de 16 à 23 ans ; la part de 16 ans",
            "#   compte aussi les trimestres d'avant.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À faire entrer les carrières pleines de la population de",
            "# scripts/grille_large.py (action 138, étape 14) à l'âge de leur premier",
            "# trimestre cotisé : la condition d'entrée de la carrière longue se lit",
            "# sur les trimestres cotisés à la fin de l'année des 16, 17 ou 20 ans",
            "# (D. 351-1-1). 38,2 % des hommes nés en 1950 avaient cotisé un",
            "# trimestre à la fin de l'année de leurs 16 ans, 77,7 % de ceux nés en",
            "# 1954 à celle de leurs 19 ans. Aucun calcul du site ne la lit.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="natures_assimilees",
        chemin=REFERENCE / "macro" / "natures_assimilees.csv",
        cles=("generation", "sexe", "nature", "indicateur", "age"),
        colonne="valeur",
        source=source_natures_assimilees,
        origine="DREES, échantillon interrégimes de cotisants (EIC) 2017, données détaillées",
        decimales=1,
        tolerance=0.05,
        entete=(
            "# La part des affiliés d'avant 23 ans qui ont validé un trimestre de",
            "# service national, de maladie, de chômage ou d'AVPF, et le cumul de",
            "# ces trimestres par affilié, à 60 ans ou au dernier âge vu, par",
            "# génération et par sexe ; au dernier âge vu aussi, quand il passe",
            "# 60 ans ; et, aux mêmes âges, le cumul des trimestres validés et celui",
            "# des trimestres cotisés",
            "# source_id: drees_eic_natures_assimilees",
            "# unite: pour cent des affiliés d'avant 23 ans (part) ; trimestres par",
            "#        affilié d'avant 23 ans (cumul)",
            "# fiabilite:",
            "#   certifiee : indicateurs « Part_aff » et « Cum_trim », types « SN »,",
            "#             « Maladie », « Chômage » et « AVPF », et « Cum_trim » seul,",
            "#             types « Validé » et « Cotisé », champ « Aff_avant_23ans »,",
            "#             du fichier « eic2017_data_drees_er » du jeu « Les droits",
            "#             validés au cours de la carrière », diffusé par la DREES et",
            "#             recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# Chaque génération que l'échantillon interrégimes de cotisants de",
            "# 2017 suit — 1942, 1946, 1950, puis une sur deux de 1954 à 1994 —,",
            "# parmi ses affiliés d'avant 23 ans, à la fin de l'année de ses 60 ans,",
            "# ou de l'âge qu'elle avait en 2017 si elle n'en avait pas 60 ; et,",
            "# pour celles qu'il voit au-delà, à la fin de l'année de cet âge-là :",
            "# 71 ans, le dernier que le fichier publie, pour 1942 et 1946, 67 pour",
            "# 1950, 63 pour 1954, 61 pour 1956.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# nature : service_national, un trimestre validé au titre du service",
            "#   national ; maladie, au titre de la maladie, de la maternité, de",
            "#   l'invalidité et des accidents du travail ; chomage, au titre du",
            "#   chômage, de la préretraite, de la reconversion et de la formation ;",
            "#   avpf, au titre de l'assurance vieillesse des parents au foyer. Des",
            "#   trimestres « utiles », ceux qui portent l'année vers ses quatre",
            "#   trimestres validés. Et deux totaux : valide, les trimestres validés",
            "#   de quelque nature qu'ils soient, quatre par an au plus, majorations",
            "#   ôtées ; cotise, ceux de l'activité professionnelle. Leur écart, les",
            "#   quatre natures ôtées, est ce qu'aucune d'elles ne dit.",
            "# indicateur : part, la part des affiliés qui en ont validé au moins un,",
            "#   à cet âge ou avant ; cumul, le nombre de ces trimestres par affilié,",
            "#   qu'il en ait ou non. Le cumul sur la part dit combien en a chacun de",
            "#   ceux qui en ont : quatre trimestres de service, dix-sept de maladie,",
            "#   treize de chômage pour les hommes nés en 1950 ; vingt-six d'AVPF",
            "#   pour les femmes. Les deux totaux n'ont que leur cumul.",
            "# age : 60 ans, ou l'âge de la génération en 2017 ; et ce dernier âge",
            "#   quand il passe 60 ans.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À donner leur nature aux périodes assimilées des carrières pleines",
            "# de la population de scripts/grille_large.py (action 138, étape 14) :",
            "# la carrière longue répute cotisés le service national et la maladie,",
            "# quatre trimestres chacun, dans toutes ses rédactions, le chômage",
            "# depuis novembre 2012 seulement, l'AVPF depuis septembre 2023",
            "# (D. 351-1-2). 35,1 % des hommes nés en 1950 avaient validé un",
            "# trimestre de service national à 60 ans, 12,6 % un de maladie, 32,5 %",
            "# un de chômage ; 39,8 % des femmes un d'AVPF. La population ne lit",
            "# que les natures, à 60 ans au plus. Le reste dit ce que compte au-delà",
            "# la masse assimilée de l'EIR, qui plafonne ces natures : les hommes",
            "# nés en 1950 avaient validé à 60 ans 9,7 trimestres sans les cotiser,",
            "# dont 8,1 des quatre natures, et 0,6 de plus à 67 ans. Aucun calcul du",
            "# site ne la lit.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="age_conjoncturel_depart",
        chemin=REFERENCE / "macro" / "age_conjoncturel_depart.csv",
        cles=("annee", "sexe"),
        colonne="age",
        source=source_age_conjoncturel,
        origine="DREES, panorama « Les retraités et les retraites »",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        entete=(
            "# Âge conjoncturel moyen de départ à la retraite, par sexe",
            "# source_id: drees_age_conjoncturel",
            "# unite: années",
            "# fiabilite:",
            "#   certifiee : jeu « Âge conjoncturel moyen de départ à la retraite,",
            "#             selon le sexe » du portail open data de la DREES, figure",
            "#             du panorama « Les retraités et les retraites », recontrôlé",
            "#             par scripts/verifier_donnees.py ; 2023 et 2024, que ce jeu n'a",
            "#             pas encore, du panorama de 2026 (fiche 15, graphique 1, lu",
            "#             par scripts/fetch/drees_panorama_classeurs.py), en appoint.",
            "#",
            "# CE QUE CET ÂGE EST, ET CE QU'IL N'EST PAS",
            "# ------------------------------------------",
            "# Ce n'est pas l'âge moyen de ceux qui ont liquidé dans l'année : celui-là",
            "# suit la taille des générations qui se présentent, et monte quand une",
            "# classe creuse arrive à l'âge de partir. C'est un indicateur SYNTHÉTIQUE,",
            "# construit comme un indice conjoncturel de fécondité — les taux de",
            "# liquidation par âge de l'année, appliqués à une génération fictive.",
            "# Il ne dépend donc que des comportements et des règles de l'année.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À chiffrer le biais d'âge de la grille de cas types. docs/limites.md",
            "# § 5 ter l'énonçait sans le mesurer : « la grille part donc, en moyenne,",
            "# un peu plus tard que la France réelle ; l'âge conjoncturel de départ",
            "# que publie la DREES permettrait de le chiffrer, et il n'est pas dans",
            "# le dépôt. » scripts/age_conjoncturel.py fait la mesure.",
            "#",
            "# Cette série ne porte AUCUNE pension et n'entre dans aucun calcul du",
            "# site : elle mesure la grille, elle ne la corrige pas.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="age_conjoncturel_depart_panorama",
        chemin=REFERENCE / "macro" / "age_conjoncturel_depart.csv",
        cles=("annee", "sexe"),
        colonne="age",
        source=source_age_conjoncturel_panorama,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 15",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        complementaire=True,
    ),
    Certification(
        nom="cumul_emploi_retraite",
        chemin=REFERENCE / "macro" / "cumul_emploi_retraite.csv",
        cles=("annee", "dispositif", "regime", "indicateur"),
        colonne="valeur",
        source=source_cumul_emploi_retraite,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 22, tableau 1",
        decimales=None,
        tolerance=0.005,
        niveau="haute",
        entete=(
            "# Le cumul d'une activité avec la retraite, et la retraite progressive",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: selon l'indicateur — milliers, personnes, %, années",
            "# fiabilite:",
            "#   haute : cumul (2014-2024), fiche 22, tableau 1, du panorama de la",
            "#           DREES « Les retraités et les retraites », édition 2026,",
            "#           calculé sur l'enquête Emploi de l'INSEE : un sondage ;",
            "#   certifiee : retraite_progressive (2015, 2023, 2024), fiche 22,",
            "#           tableau 2, de l'EACR ;",
            "#   haute : retraite_progressive du régime général, les autres années",
            "#           depuis 1989, fiche 22, graphique 1, que la DREES reprend du",
            "#           recueil statistique de la Cnav (action 178, étape 6). Tous",
            "#           lus dans le classeur de la fiche par",
            "#           scripts/fetch/drees_panorama_classeurs.py et recontrôlés par",
            "#           scripts/verifier_donnees.py.",
            "#",
            "# `indicateur` : pour le cumul, cumulants_milliers, part_retraites_pct",
            "# (parmi les retraités) et part_femmes_pct, retraite progressive",
            "# comprise ; pour la retraite progressive, beneficiaires, femmes et",
            "# hommes (personnes), part_femmes_pct, part_retraites_60_69_pct (parmi",
            "# les retraités de l'année âgés de 60 à 69 ans) et age_moyen (années).",
            "# Le régime `ensemble` réunit le régime général, la MSA salariés, la",
            "# fonction publique de l'État civile et la CNRACL.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À rien encore : le code exclut le cumul et la retraite progressive.",
            "# Ces effectifs — 619 000 cumulants en 2024, 42 440 personnes en",
            "# retraite progressive — sont là pour la décision que le propriétaire",
            "# prendra de ces deux dispositifs (action 178, étape 2).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="retraite_progressive",
        chemin=REFERENCE / "macro" / "cumul_emploi_retraite.csv",
        cles=("annee", "dispositif", "regime", "indicateur"),
        colonne="valeur",
        source=source_retraite_progressive,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 22, tableau 2",
        decimales=None,
        tolerance=0.005,
    ),
    Certification(
        nom="pensions_invalidite",
        chemin=REFERENCE / "macro" / "pensions_invalidite.csv",
        cles=("annee", "regime", "indicateur"),
        colonne="valeur",
        source=source_pensions_invalidite,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 25",
        decimales=None,
        tolerance=0.005,
        entete=(
            "# Les pensions d'invalidité de droit direct, par régime",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: selon l'indicateur — milliers, années, %, euros, millions d'euros",
            "# fiabilite:",
            "#   certifiee : fiche 25 du panorama de la DREES « Les retraités et les",
            "#             retraites », édition 2026, de l'EACR, lue dans le",
            "#             classeur de la fiche par",
            "#             scripts/fetch/drees_panorama_classeurs.py et recontrôlée",
            "#             par scripts/verifier_donnees.py.",
            "#",
            "# `indicateur` : beneficiaires_milliers, au 31 décembre ;",
            "# pension_moyenne_euros_2024, la pension mensuelle moyenne en euros",
            "# constants de 2024 (graphique 1, l'ensemble, 2015-2024) ; fin 2024,",
            "# par régime, age_moyen, part_femmes_pct (tableau 1),",
            "# nouveaux_milliers, les nouveaux bénéficiaires de l'année (tableau 2),",
            "# montant_mensuel_euros, brut, à l'euro (tableau 3), et depenses_meur,",
            "# la dépense annualisée, réversion comprise (tableau 4).",
            "#",
            "# LE CHAMP EST CELUI DE LA DREES",
            "# -------------------------------",
            "# Le régime général (la CNAM), la MSA, la CNIEG, l'ENIM, la CRPCEN, la",
            "# Banque de France ; pour la fonction publique et la CNRACL, les",
            "# pensions d'invalidité servies avant l'âge d'ouverture des droits. La",
            "# SNCF et la RATP n'y sont pas. Fin 2022, les caisses de la table I de",
            "# l'EACR (tests/temoins/pensionnes_de_2022.json) en font 842 298, les",
            "# 842 300 du graphique 1.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À tenir à jour, montants compris, ce que le dépôt ne lisait que pour",
            "# 2022 (action 178, étape 2) : l'invalidité est l'une des sorties",
            "# d'activité que l'âge légal ne fait pas reculer.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    # Les séries des classeurs du panorama de 2026 que le PDF ne chiffre pas
    # (action 178, étape 6).
    Certification(
        nom="retraite_progressive_cnav",
        chemin=REFERENCE / "macro" / "cumul_emploi_retraite.csv",
        cles=("annee", "dispositif", "regime", "indicateur"),
        colonne="valeur",
        source=source_retraite_progressive_cnav,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 22, "
                "graphique 1 (recueil statistique de la Cnav)",
        decimales=None,
        tolerance=0.005,
        niveau="haute",
        complementaire=True,
    ),
    Certification(
        nom="pensions_invalidite_age",
        chemin=REFERENCE / "macro" / "pensions_invalidite_age.csv",
        cles=("annee", "sexe", "age"),
        colonne="beneficiaires",
        source=source_pensions_invalidite_age,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 25, graphique 2",
        decimales=0,
        tolerance=0.5,
        entete=(
            "# Les pensions d'invalidité de droit direct, par âge et par sexe",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: personnes, au 31 décembre, arrondies à la dizaine",
            "# fiabilite:",
            "#   certifiee : fiche 25 du panorama de la DREES « Les retraités et les",
            "#             retraites », édition 2026, de l'EACR : le graphique 2",
            "#             (l'ensemble, fin 2024) et son complément (les femmes et",
            "#             les hommes, de 2014 à 2024), lus dans le classeur de la",
            "#             fiche par scripts/fetch/drees_panorama_classeurs.py et",
            "#             recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# `sexe` : ensemble (le graphique 2, 2024 seulement), F et H (le",
            "# complément). `age` : l'âge atteint au 31 décembre, de 20 à 70 ans.",
            "#",
            "# DES PERSONNES, NON DES MILLIERS",
            "# --------------------------------",
            "# L'en-tête du graphique dit « en milliers » ; ses âges font pourtant",
            "# 843 430 bénéficiaires, les 843 400 du tableau 1",
            "# (pensions_invalidite.csv), et le texte de la fiche les cite en",
            "# personnes : « 9 540 d'entre elles ont 40 ans ». Chaque case étant",
            "# arrondie à la dizaine, les femmes et les hommes du complément font",
            "# 843 460 en 2024. La part dans la population, que la feuille donne au",
            "# dixième, se recalcule de l'estimation de la population de l'INSEE.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire où l'invalidité se loge : elle croît avec l'âge jusqu'à 61 ans,",
            "# 78 050 bénéficiaires, près de 9 % de la population de cet âge, puis",
            "# tombe à 13 820 à 62 ans, quand les pensions se changent en retraite à",
            "# l'âge d'ouverture des droits. Le dépôt n'en lisait que les effectifs",
            "# et les montants, par régime ; aucun calcul du site ne la lit",
            "# (action 178, étape 6).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="minimum_vieillesse_regimes",
        chemin=REFERENCE / "macro" / "minimum_vieillesse_regimes.csv",
        cles=("annee", "regime", "territoire", "allocation"),
        colonne="allocataires",
        source=source_minimum_vieillesse_regimes,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 27, tableau 1",
        decimales=0,
        tolerance=0.5,
        entete=(
            "# Les allocataires du minimum vieillesse, par régime de versement",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: personnes, au 31 décembre, arrondies à la dizaine",
            "# fiabilite:",
            "#   certifiee : fiche 27, tableau 1, du panorama de la DREES « Les",
            "#             retraités et les retraites », édition 2026 — l'enquête",
            "#             de la DREES sur les allocations du minimum vieillesse,",
            "#             la Caisse des dépôts et le FSV —, lu dans le classeur",
            "#             de la fiche par scripts/fetch/drees_panorama_classeurs.py",
            "#             et recontrôlé par scripts/verifier_donnees.py.",
            "#",
            "# `regime` : le régime qui verse, `ensemble` pour le total ; sncf,",
            "# canssm, enim, fspoeie, cnracl, fonction_publique_etat et autres sont",
            "# des lignes de regimes_speciaux ; champ_enquete_drees, les dix",
            "# organismes de la métropole et les deux caisses des DROM que",
            "# l'enquête interroge. `territoire` : ensemble, metropole, drom.",
            "# `allocation` : asv (l'allocation supplémentaire, ancien L. 815-2),",
            "# aspa (L. 815-1), asv_aspa (l'une ou l'autre, le minimum vieillesse),",
            "# premier_etage (les allocations qui portent à l'AVTS), asi",
            "# (l'allocation supplémentaire d'invalidité, L. 815-24). Une case",
            "# « <100 » n'a pas de ligne ; les évolutions depuis 2023 et les parts",
            "# par caisse du tableau ne se reportent pas.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire qui sert le minimum vieillesse : 653 550 de ses 754 460",
            "# allocataires au régime général, 65 850 au Saspa, 58 700 dans les",
            "# DROM. Les allocataires par âge et par ménage, que lit la mesure du",
            "# recours (action 138, étape 14), sont ceux de l'INSEE",
            "# (allocataires_minimum_vieillesse.csv) ; aucun calcul du site ne lit",
            "# celle-ci (action 178, étape 6).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="minimum_vieillesse_effectifs",
        chemin=REFERENCE / "macro" / "minimum_vieillesse_effectifs.csv",
        cles=("annee", "indicateur"),
        colonne="valeur",
        source=source_minimum_vieillesse_effectifs,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 27, graphique 1",
        decimales=None,
        tolerance=0.005,
        entete=(
            "# Les allocataires du minimum vieillesse depuis 1960",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: milliers d'allocataires, au 31 décembre ; pour cent",
            "# fiabilite:",
            "#   certifiee : fiche 27, graphique 1, du panorama de la DREES « Les",
            "#             retraités et les retraites », édition 2026 — l'EACR,",
            "#             l'enquête sur les allocations du minimum vieillesse, le",
            "#             FSV, les estimations de population de l'INSEE —, lu",
            "#             dans le classeur de la fiche par",
            "#             scripts/fetch/drees_panorama_classeurs.py et recontrôlé",
            "#             par scripts/verifier_donnees.py.",
            "#",
            "# `indicateur` : allocataires_milliers, les allocataires de l'ASV ou",
            "# de l'Aspa (depuis 1960) ; part_60_plus_pct, leur part parmi les 60",
            "# ans ou plus (depuis 1990) ; part_65_plus_pct, parmi les 65 ans ou",
            "# plus (depuis 2009). Le total de 2024, 754, arrondit les 754 460 du",
            "# tableau 1 (minimum_vieillesse_regimes.csv).",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À situer le minimum vieillesse dans son histoire : près de 2,5",
            "# millions d'allocataires en 1960, 11 % des 60 ans ou plus en 1990,",
            "# moins de 4 % depuis 2010, un creux en 2017, 550 300, puis une",
            "# remontée avec les revalorisations exceptionnelles de 2018 à 2020.",
            "# Aucun calcul du site ne la lit (action 178, étape 6).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="cumul_profil_enquete_emploi",
        chemin=REFERENCE / "macro" / "cumul_emploi_retraite_profil.csv",
        cles=("annee", "champ", "regime", "modalite", "sexe", "indicateur"),
        colonne="valeur",
        source=source_cumul_profil_enquete_emploi,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 23, "
                "tableaux 1 à 3 (enquête Emploi)",
        decimales=None,
        tolerance=0.005,
        niveau="haute",
        entete=(
            "# Le profil des retraités qui cumulent un emploi et leur retraite",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: selon l'indicateur — personnes, milliers, %",
            "# fiabilite:",
            "#   haute : champs age, csp et temps_travail, fiche 23, tableaux 1 (son",
            "#           complément) à 3, du panorama de la DREES « Les retraités et",
            "#           les retraites », édition 2026, calculés sur l'enquête Emploi",
            "#           de l'INSEE : un sondage ;",
            "#   certifiee : champs meme_regime (tableau 4 et graphique 1, l'EACR) et",
            "#           generation_1950 (tableaux 5 et 6, l'EIC et l'EIR). Tous lus",
            "#           dans le classeur de la fiche par",
            "#           scripts/fetch/drees_panorama_classeurs.py et recontrôlés par",
            "#           scripts/verifier_donnees.py.",
            "#",
            "# LES COLONNES",
            "# ------------",
            "# champ : age, les cumulants de 55 ans ou plus résidant en France hors",
            "#   Mayotte, par tranche d'âge (`modalite` 55_59, 60_64, dont 60_61 et",
            "#   62_64, 65_69, 70_plus, et 55_plus, l'ensemble), de 2014 à 2024 —",
            "#   cumulants (personnes), part_population_pct, part_retraites_pct,",
            "#   part_emploi_pct, repartition_pct, part_femmes_pct ; la France",
            "#   métropolitaine, à gauche du complément, ne se reporte pas ; csp et",
            "#   temps_travail, en 2024, par sexe — part_cumulants_pct et",
            "#   part_emploi_non_retraites_pct, la part parmi les personnes de 55",
            "#   ans ou plus en emploi et non retraitées ; 80_pct et 50_pct sont le",
            "#   temps partiel à 80 % et à mi-temps, que le classeur écrit en",
            "#   nombres (0,8 et 0,5) ;",
            "# meme_regime : les retraités qui cumulent dans le régime de leur",
            "#   pension, par caisse (`regime`) — cumulants_milliers (2013, 2022 à",
            "#   2024, le régime général s'arrêtant en 2022), part_femmes_pct et",
            "#   part_retraites_pct, hors nouveaux retraités de l'année, par sexe",
            "#   (`modalite` ensemble), puis par âge de 61 à 80 ans (`modalite`",
            "#   l'âge), en 2024, sauf la Cnav, en 2022 ;",
            "# generation_1950 : part_ayant_cumule_pct, la part des retraités nés en",
            "#   1950 qui ont cumulé au moins une année entre leur départ et leurs",
            "#   67 ans, vus vivants fin 2020 (`annee` 2020) : par régime de",
            "#   retraite principal (`regime`) et d'emploi principal (`modalite`",
            "#   emploi_…), puis, dans la fonction publique, par sexe.",
            "#",
            "# CE QUE LA FICHE SE CONTREDIT",
            "# ----------------------------",
            "# Son chapeau dit 21,4 % de la génération 1950 en cumul avant 67 ans ;",
            "# son texte et son tableau 5, 22,7 %, que le fichier suit. Son texte",
            "# cite l'EIR de 2020 et l'EIC de 2021, ses tableaux l'EIC de 2020 et",
            "# l'EIR de 2021.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À rien encore : le code exclut le cumul. Elle dit qui cumule — des",
            "# cadres et des indépendants pour 43 %, à temps partiel pour 70,5 % —,",
            "# pour la décision que le propriétaire prendra de ce dispositif, à côté",
            "# des effectifs de cumul_emploi_retraite.csv (action 178, étape 6).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="cumul_profil_regimes",
        chemin=REFERENCE / "macro" / "cumul_emploi_retraite_profil.csv",
        cles=("annee", "champ", "regime", "modalite", "sexe", "indicateur"),
        colonne="valeur",
        source=source_cumul_profil_regimes,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 23, "
                "tableaux 4 à 6 et graphique 1 (EACR, EIC, EIR)",
        decimales=None,
        tolerance=0.005,
    ),
    Certification(
        nom="rapport_emploi_retraites",
        chemin=REFERENCE / "macro" / "rapport_emploi_retraites.csv",
        cles=("annee", "indicateur"),
        colonne="valeur",
        source=source_rapport_emploi_retraites,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 1, graphique 1",
        decimales=None,
        tolerance=0.005,
        entete=(
            "# Les personnes en emploi et les retraités de droit direct, 2004-2024",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: milliers",
            "# fiabilite:",
            "#   certifiee : retraites_milliers et retraites_france_milliers, fiche 1,",
            "#             graphique 1, du panorama de la DREES « Les retraités et les",
            "#             retraites », édition 2026 (l'EIR, le modèle Ancetre) ;",
            "#   haute : emploi_interieur_milliers, que la DREES reprend des comptes",
            "#           nationaux de l'INSEE. Lus dans le classeur de la fiche par",
            "#           scripts/fetch/drees_panorama_classeurs.py et recontrôlés par",
            "#           scripts/verifier_donnees.py.",
            "#",
            "# `indicateur` : retraites_milliers, les retraités de droit direct",
            "# vivants au 31 décembre, résidant en France ou à l'étranger (la ligne",
            "# « Tous régimes » de effectifs_retraites.csv) ; retraites_france_milliers,",
            "# ceux qui résident en France ; emploi_interieur_milliers. Le rapport",
            "# du graphique, 1,77 personne en emploi par retraité en 2024, est",
            "# emploi_interieur_milliers / retraites_milliers. La DREES dit fragiles",
            "# les retraités de 2018 et 2019, tirés d'Ancetre, et revus à la baisse,",
            "# en 2020, ceux qui résident à l'étranger : une rupture de série.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Aux référents : le rapport entre personnes en emploi et retraités que",
            "# la DREES observe, et les retraités qui résident en France ; aucun",
            "# calcul du site ne la lit (action 178, étape 6).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="rapport_emploi_retraites_emploi",
        chemin=REFERENCE / "macro" / "rapport_emploi_retraites.csv",
        cles=("annee", "indicateur"),
        colonne="valeur",
        source=source_rapport_emploi_retraites_emploi,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 1, graphique 1 "
                "(INSEE, comptes nationaux)",
        decimales=None,
        tolerance=0.005,
        niveau="haute",
    ),
    Certification(
        nom="retraites_generations",
        chemin=REFERENCE / "macro" / "retraites_generations.csv",
        cles=("generation", "champ", "regime", "modalite", "sexe", "indicateur"),
        colonne="valeur",
        source=source_retraites_generations,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiches 1, 16 et 17 "
                "(EIR 2020, EACR)",
        decimales=None,
        tolerance=0.005,
        entete=(
            "# Les retraités par génération : polypension, âge et taux de liquidation",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: pour cent, ou années pour les âges moyens",
            "# fiabilite:",
            "#   certifiee : fiches 1 (graphique 3), 16 (tableaux 1 et 2, graphique 5)",
            "#             et 17 (graphiques 1, 3, 4 et 5) du panorama de la DREES",
            "#             « Les retraités et les retraites », édition 2026, de l'EIR",
            "#             de 2020 et de l'EACR ;",
            "#   haute : la part des polypensionnés des générations 1954 à 1957, que",
            "#           la DREES estime par le modèle Ancetre. Lus dans les classeurs",
            "#           des fiches par scripts/fetch/drees_panorama_classeurs.py et",
            "#           recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# LES CHAMPS",
            "# ----------",
            "# polypension : la part des polypensionnés, par sexe, générations 1926",
            "#   à 1957, à 66 ou 67 ans (fiche 1) ;",
            "# age_premiere_liquidation : la répartition par âge de la première",
            "#   liquidation (part_pct) — générations paires de 1930 à 1952",
            "#   (graphique 5), puis 1953 par sexe, avec son âge moyen (tableau 1 ;",
            "#   ses colonnes de résidence ne se reportent pas, et le graphique, qui",
            "#   l'arrondit autrement, ne donne pas 1953) ;",
            "# age_liquidation_regime_principal : les nés en 1953 par régime",
            "#   principal — age_moyen, age_moyen_hors_departs_avant_aod,",
            "#   part_pct par âge, part_retraites_pct (fiche 16, tableau 2) ;",
            "# taux_liquidation : la répartition par taux de liquidation et motif du",
            "#   taux plein dans le régime de base principal — 1953 par sexe",
            "#   (graphique 1, sans ses colonnes de résidence), les générations paires",
            "#   de 1928 à 1952 (graphique 3) ; taux_plein réunit les motifs qui le",
            "#   suivent, sauf la surcote ;",
            "# decote, surcote : la part des retraités partis avec l'une ou l'autre,",
            "#   par régime, générations 1938 (ou 1940) à 1957 (graphiques 4 et 5) ;",
            "#   de 1939 à 1945, chaque génération impaire vaut, à la décimale, la",
            "#   moyenne de ses voisines, dans chaque colonne : un trait du graphique",
            "#   plutôt qu'une mesure, les graphiques 5 de la fiche 16 et 3 de la",
            "#   fiche 17 ne portant que des générations paires.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Aux référents : à confronter, génération par génération, les départs,",
            "# les taux de liquidation et la polypension de la grille de cas types,",
            "# qui ne compte aucun polyaffilié (action 178, étape 4) ; aucun calcul",
            "# du site ne la lit (action 178, étape 6).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="retraites_generations_ancetre",
        chemin=REFERENCE / "macro" / "retraites_generations.csv",
        cles=("generation", "champ", "regime", "modalite", "sexe", "indicateur"),
        colonne="valeur",
        source=source_retraites_generations_ancetre,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 1, graphique 3 "
                "(modèle Ancetre)",
        decimales=None,
        tolerance=0.005,
        niveau="haute",
    ),
    Certification(
        nom="reversion_beneficiaires",
        chemin=REFERENCE / "macro" / "reversion_beneficiaires.csv",
        cles=("champ", "periode", "modalite"),
        colonne="part_pct",
        source=source_reversion_beneficiaires,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 3, "
                "graphiques 2 et 4",
        decimales=None,
        tolerance=0.005,
        entete=(
            "# Les bénéficiaires d'une pension de réversion, en part de la population",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: pour cent",
            "# fiabilite:",
            "#   certifiee : fiche 3, graphiques 2 et 4, du panorama de la DREES",
            "#             « Les retraités et les retraites », édition 2026 (l'EIR, le",
            "#             modèle Ancetre, la population de l'INSEE), lus dans le",
            "#             classeur de la fiche par",
            "#             scripts/fetch/drees_panorama_classeurs.py et recontrôlés",
            "#             par scripts/verifier_donnees.py.",
            "#",
            "# champ femmes_60_plus : `periode`, l'année, de 2004 à 2024 ; `modalite`,",
            "#   reversion_et_droit_direct ou reversion_seule — la part des femmes de",
            "#   60 ans ou plus résidant en France, vivantes au 31 décembre (graphique",
            "#   2) ;",
            "# champ generations : `periode`, le groupe de générations (avant_1935,",
            "#   puis 1936_1940 à 1966_1970 ; 1935 est donc du premier) ; `modalite`,",
            "#   la tranche d'âge (moins_50, 50_54 à 80_84) — la part des personnes",
            "#   vivantes fin 2020 qui ont touché une réversion à cet âge, sans tenir",
            "#   compte de la mortalité différentielle (graphique 4, l'EIR de 2020).",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Aux référents : la réversion du dépôt n'est qu'une masse",
            "# (droits_derives.csv) ; ces parts disent qui la touche, à quel âge et",
            "# dans quelle génération, de quoi confronter celle que le modèle",
            "# calculera ; aucun calcul du site ne la lit (action 178, étape 6).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="durees_validees_actifs",
        chemin=REFERENCE / "macro" / "durees_validees_actifs.csv",
        cles=("generation", "champ", "groupe", "modalite", "sexe", "indicateur"),
        colonne="valeur",
        source=source_durees_validees_actifs,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 12 (EIC 2021)",
        decimales=None,
        tolerance=0.005,
        entete=(
            "# Les durées d'assurance validées par les actifs, par génération : l'EIC",
            "# de 2021",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: trimestres ; pour cent (part_pct) ; années",
            "#        (age_premiere_annee_complete)",
            "# fiabilite:",
            "#   certifiee : fiche 12 (graphiques 1 à 5) du panorama de la DREES",
            "#             « Les retraités et les retraites », édition 2026 :",
            "#             l'échantillon interrégimes de cotisants de 2021, et celui",
            "#             de 2013 pour la génération 1942. Lus dans le classeur de",
            "#             la fiche par scripts/fetch/drees_panorama_classeurs.py et",
            "#             recontrôlés par scripts/verifier_donnees.py.",
            "#",
            "# LES CHAMPS",
            "# ----------",
            "# Un âge est atteint au 31 décembre de l'année (en différence de",
            "# millésime) ; un trimestre non cotisé ne compte que s'il est « utile »,",
            "# s'il porte l'année vers quatre ; ce qui ne s'ajoute qu'à la",
            "# liquidation — majorations pour enfants, périodes à l'étranger — n'y",
            "# est pas (page 113). `modalite` est la nature des trimestres, toutes",
            "# quand elle n'est pas dite.",
            "# cumul : les trimestres validés à la fin de l'âge `groupe` — 30 ans, par",
            "#   sexe (graphique 1) ; 49 ans, par sexe (graphique 2) ; 25 à 55 ans,",
            "#   génération 1966 (graphique 3) ; et, `modalite` chomage, ceux du",
            "#   chômage, de la préretraite, de la reconversion et de la formation,",
            "#   de 20 à 60 ans, les deux sexes ensemble (graphique 4) ;",
            "# debut_de_carriere : l'âge moyen de la première année de quatre",
            "#   trimestres, et la part des affiliés qui n'en ont validé aucune",
            "#   avant ou en 2021 (graphique 1) ;",
            "# rythme : les trimestres validés de l'âge à l'âge que `groupe` borne,",
            "#   20_24 à 55_59, puis 30_49, 40_49 et 50_59, hors ceux qui ont liquidé",
            "#   à la borne haute ou avant (graphique 2) ; la note les dit",
            "#   surestimés avant 50 ans pour les générations nées après 1972, à",
            "#   réviser avec l'EIC de 2025 ;",
            "# composition : la part de chaque nature dans les trimestres validés à",
            "#   chaque âge, génération 1966 (graphique 3) ;",
            "# validations_de_l_annee : les trimestres de chaque nature validés dans",
            "#   l'année de l'âge `groupe`, de 22 à 62 ans, en 2020 ou en 2021",
            "#   (graphique 5), rangés à la génération paire qui avait cet âge l'une",
            "#   des deux années : 1998 à 22 et 23 ans, 1958 à 62 ans.",
            "#",
            "# CE QUE LE CLASSEUR DIT DE TRAVERS",
            "# ---------------------------------",
            "# La note du graphique 5 dit « la génération 1958 pour déterminer les",
            "# validations à 61 et 62 ans », quand la règle qu'elle énonce donne",
            "# 1960 à 61 ans. Le champ du graphique 2 dit « en vie au 31 décembre",
            "# 2013 pour la génération 2013 » : la génération 1942 ; celui du",
            "# graphique 1 ne nomme que 2021, quand le PDF nomme 2013 pour 1942.",
            "# L'écart entre femmes et hommes du graphique 2, leur différence, ne se",
            "# reporte pas. Les feuilles « Graphique 1 (2) » à « Graphique 5 (2) »",
            "# et « Synthese » sont celles de l'édition précédente, de l'EIC de 2017.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Elle est à côté de l'EIC de 2017, que le dépôt lit au portail de",
            "# données (premier_trimestre.csv, natures_assimilees.csv, le témoin de",
            "# la durée validée) : quatre ans de plus, jusqu'à la génération 1998,",
            "# pour les carrières de la grille et de la population de la page Coût,",
            "# qu'une confrontation lira. La page Simuler en lit l'âge moyen de la",
            "# première année de quatre trimestres, d'où part chaque génération du",
            "# bilan d'une vie ; aucun autre calcul du site ne la lit (action 178,",
            "# étape 3, et action 138, étape 9).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="fins_de_carriere",
        chemin=REFERENCE / "macro" / "fins_de_carriere.csv",
        cles=("generation", "champ", "groupe", "modalite", "sexe", "indicateur"),
        colonne="valeur",
        source=source_fins_de_carriere,
        origine="DREES, panorama « Les retraités et les retraites » 2026, fiche 21 (EIC 2021)",
        decimales=None,
        tolerance=0.005,
        entete=(
            "# La situation des assurés en fin de carrière, par génération : l'EIC",
            "# de 2021",
            "# source_id: drees_panorama_retraites_2026_classeurs",
            "# unite: pour cent (part_pct) ; transitions (nombre_moyen)",
            "# fiabilite:",
            "#   certifiee : fiche 21 (graphiques 1 et 2, tableaux 1 à 3) du panorama",
            "#             de la DREES « Les retraités et les retraites », édition",
            "#             2026 : l'échantillon interrégimes de cotisants de 2021, et",
            "#             celui de 2013 pour la génération 1942. Lus dans le",
            "#             classeur de la fiche par",
            "#             scripts/fetch/drees_panorama_classeurs.py et recontrôlés",
            "#             par scripts/verifier_donnees.py.",
            "#",
            "# LES CHAMPS",
            "# ----------",
            "# La situation principale d'une année (encadré 1, page 183) : retraite",
            "# l'année de la liquidation, cumul_emploi_retraite ensuite si l'assuré",
            "# travaille ou valide encore (la retraite progressive comprise) ;",
            "# avant, preretraite, puis emploi, avpf, chomage ou maladie_invalidite",
            "# selon les trimestres validés les plus nombreux ; absence, l'année",
            "# sans trimestre ni inscription comme demandeur d'emploi, dans aucune",
            "# caisse de l'EIC. L'âge est atteint au 31 décembre ; le champ, les",
            "# affiliés une fois au moins à une caisse de l'EIC, hors absents et",
            "# retraités dès 50 ans.",
            "# situation_par_age : la part de chaque situation à l'âge `groupe` —",
            "#   59 ans, générations 1942 à 1962 (graphique 1) ; 50 à 67 ans,",
            "#   génération 1954 (graphique 2), qui redonne le premier à 59 ans ;",
            "# situation_avant_liquidation : celle de l'année qui précède la",
            "#   liquidation, chez les liquidants de 67 ans ou avant, générations",
            "#   1942 à 1954 (tableau 1) ; `groupe` ensemble par sexe, ou, en 1954,",
            "#   les deux sexes ensemble selon le départ — avant l'âge d'ouverture",
            "#   des droits (61 ans et 7 mois), à lui, avant l'âge d'annulation de",
            "#   la décote (66 ans et 7 mois), à lui ou après — et selon le travail",
            "#   après 50 ans ; l'absence y comprend l'AVPF ;",
            "# trajectoire : la part de chaque trajectoire de 50 à 67 ans,",
            "#   génération 1954 (tableau 2) ; sans_non_emploi, avec_non_emploi et",
            "#   sans_depart_a_67_ans font 100, les autres en sont des parties ;",
            "# transitions : les liquidants de 67 ans ou avant, génération 1954,",
            "#   par nombre de changements de situation de 50 à 67 ans, et ce",
            "#   nombre en moyenne (`modalite` ensemble), y compris ou hors ceux",
            "#   entre retraite et cumul (tableau 3).",
            "#",
            "# CE QUE LE CLASSEUR DIT DE TRAVERS",
            "# ---------------------------------",
            "# Le champ du graphique 1 nomme les générations 1942, 1946, 1950,",
            "# 1954, 1958 et 1962 ; le graphique porte aussi 1956 et 1960. La",
            "# lecture du tableau 2 dit « 21 % des femmes nées en 1954 ont été",
            "# successivement au chômage puis en emploi avant de partir à la",
            "# retraite » : 21 % est la part d'une seule période de non-emploi entre",
            "# l'emploi et la retraite, dont l'emploi, puis le chômage, puis la",
            "# retraite ne font que 8,9 %. Les feuilles « REVISIONS » et",
            "# « Synthese » comparent à l'édition précédente, de l'EIC de 2017 ;",
            "# l'encadré 2, de l'enquête Emploi, ne se reporte pas ici.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À confronter les fins de carrière de la grille de cas types et les",
            "# carrières inactives de la population de la page Coût (action 138,",
            "# étape 14) ; aucun calcul du site ne la lit (action 178, étape 3).",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="age_depart_csp",
        chemin=REFERENCE / "macro" / "age_depart_csp.csv",
        cles=("annee", "csp"),
        colonne="age",
        source=source_age_depart_csp,
        origine="DREES, enquête Emploi de l'INSEE (âge de départ par CSP)",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        niveau="haute",
        entete=(
            "# Âge conjoncturel de départ à la retraite, par catégorie "
            "socioprofessionnelle",
            "# source_id: drees_age_depart_csp",
            "# unite: années",
            "# csp: numéro du groupe dans la nomenclature des professions et",
            "#      catégories socioprofessionnelles de l'INSEE ; 9 est la ligne",
            "#      « toutes CSP confondues », qui n'est pas un groupe.",
            "# fiabilite:",
            "#   haute : jeu « Âge de départ à la retraite et conditions de fin de",
            "#           carrière selon la catégorie socioprofessionnelle » du portail",
            "#           open data de la DREES, repris par",
            "#           scripts/fetch/drees_age_depart_csp.py et recontrôlé par",
            "#           scripts/verifier_donnees.py. Pas `certifiee` : la source est",
            "#           un SONDAGE — l'enquête Emploi de l'INSEE —, et la DREES",
            "#           avertit que ses indicateurs par catégorie sont bruités et se",
            "#           lisent en moyenne sur plusieurs années.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À dire LEQUEL des treize cas types part de travers. La série tous",
            "# régimes (age_conjoncturel_depart.csv) ne juge que leur somme, et un",
            "# cas type qui partirait deux ans trop tard compensé par un autre deux",
            "# ans trop tôt la laisserait juste. La correspondance entre cas types et",
            "# catégories est dans data/reference/macro/cas_types_csp.yaml, avec la",
            "# raison écrite de chaque cas type laissé hors champ ;",
            "# scripts/age_depart_csp.py fait la comparaison.",
            "#",
            "# Cette série ne porte aucune pension et n'entre dans aucun calcul du",
            "# site : elle mesure la grille, elle ne la corrige pas.",
            "#",
            "# Ne pas modifier les valeurs à la main : elles seraient écrasées au",
            "# prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="distribution_pensions",
        chemin=REFERENCE / "macro" / "distribution_pensions.csv",
        cles=("annee", "borne_mensuelle", "sexe"),
        colonne="part_pct",
        source=source_distribution_pensions,
        origine="DREES, échantillon interrégimes de retraités (EIR)",
        decimales=2,
        tolerance=0.005,
        unite=" %",
        entete=(
            "# Distribution de la pension mensuelle brute de droit direct",
            "# source_id: drees_eir_distribution",
            "# unite: pour cent des retraités de droit direct, par tranche de 100 €",
            "# fiabilite:",
            "#   certifiee : tableau 1 du classeur « Distribution des pensions",
            "#             mensuelles » de l'EIR, diffusé par la DREES et recontrôlé",
            "#             par scripts/verifier_donnees.py.",
            "#",
            "# `annee` est le millésime de l'enquête, qui paraît tous les quatre ans :",
            "# les montants sont dans les euros de cette année-là, et le modèle les y",
            "# ramène avant de leur appliquer un barème.",
            "#",
            "# `borne_mensuelle` est la borne INFÉRIEURE de la tranche, en euros par",
            "# mois : 700 est la tranche de 700 à 800 euros. La dernière — 4500 — est",
            "# ouverte : le classeur ne découpe pas au-delà.",
            "#",
            "# POURQUOI LA PENSION BRUTE DE DROIT DIRECT, ET PAS UNE AUTRE",
            "# ------------------------------------------------------------",
            "# Le classeur porte huit tableaux ; celui-ci est le seul qui soit dans",
            "# la même grandeur que la pension du modèle. BRUTE, parce que le modèle",
            "# ne calcule aucun prélèvement social. DE DROIT DIRECT, parce que la",
            "# réversion est hors du modèle par construction — il décrit une",
            "# carrière, pas un ménage. Une réserve reste, sans remède dans cette",
            "# source : le tableau comprend la majoration pour trois enfants, que les",
            "# scénarios notionnels ne servent pas.",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# À chiffrer la garantie vieillesse du scénario 6, qui est une allocation",
            "# différentielle : son coût est celui de la queue basse de cette",
            "# distribution, et ne se lit sur aucun cas type.",
            "#",
            "# Ne pas modifier les valeurs certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="productivite",
        chemin=REFERENCE / "macro" / "productivite.csv",
        cles=("annee",),
        colonne="variation_reelle",
        source=source_productivite,
        origine="INSEE BDM, idbanks 011785223 et 011793334",
        decimales=5,
        tolerance=5e-4,
    ),
    Certification(
        nom="plafond",
        chemin=REFERENCE / "macro" / "plafond_securite_sociale.csv",
        cles=("annee",),
        colonne="pass_eur",
        source=source_plafond,
        origine="INSEE BDM, idbank 000822494",
        decimales=0,
        tolerance=0.5,
        unite=" €",
    ),
    Certification(
        nom="plafond_ancien",
        chemin=REFERENCE / "macro" / "plafond_securite_sociale.csv",
        cles=("annee",),
        colonne="pass_eur",
        source=source_plafond_ancien,
        origine="OpenFisca-France, plafond_securite_sociale_annuel.yaml",
        decimales=0,
        tolerance=0.5,
        unite=" €",
        niveau="haute",
    ),
    # Les deux se partagent l'avant-2002 sans se recouvrir : `plafond_ancien`
    # s'efface devant les années que celle-ci porte. Voir sa documentation —
    # c'est le journal de certification, non le fichier, qui l'exigeait.
    Certification(
        nom="minimum_garanti_reference",
        chemin=REFERENCE / "legislation" / "minimum_garanti_montants.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_minimum_garanti_reference,
        origine="Service des retraites de l'État, page du minimum garanti",
        decimales=6,
        tolerance=5e-7,
        unite=" €",
    ),
    Certification(
        nom="minimum_vieillesse",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_minimum_vieillesse,
        origine="DILA, base LEGI, code de la sécurité sociale, article D. 815-1",
        decimales=6,
        tolerance=5e-7,
        unite=" €",
    ),
    Certification(
        nom="minimum_vieillesse_couple",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_couple.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_minimum_vieillesse_couple,
        origine="DILA, base LEGI, code de la sécurité sociale, article D. 815-1, b",
        decimales=6,
        tolerance=5e-7,
        unite=" €",
    ),
    Certification(
        nom="minimum_vieillesse_couple_cnav",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_couple.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_minimum_vieillesse_couple_cnav,
        origine="Cnav, barèmes « Montant de l'allocation de solidarité aux personnes "
                "âgées » et « Plafond de ressources pour l'allocation de solidarité "
                "aux personnes âgées »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
        complementaire=True,
    ),
    Certification(
        nom="minimum_reversion_cnav",
        chemin=REFERENCE / "legislation" / "minimum_reversion.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_minimum_reversion_cnav,
        origine="Cnav, barème « Montant minimum de la retraite de réversion »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="salaire_validant_trimestre_cnav",
        chemin=REFERENCE / "legislation" / "salaire_validant_trimestre_avant_1972.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_salaire_validant_trimestre_cnav,
        origine="Cnav, barèmes « Allocation aux vieux travailleurs salariés […] - "
                "Montant » et « Salaire validant un trimestre »",
        # Un seuil : le salaire qui tombe pile dessus le valide, ce que six
        # décimales arrondies au-dessus empêchaient.
        decimales=9,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="salaire_validant_trimestre_journal_officiel",
        chemin=REFERENCE / "legislation" / "salaire_validant_trimestre_avant_1972.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_salaire_validant_trimestre_journal_officiel,
        origine="DILA, base LEGI (R. 351-9) et base JORF (l'AVTS au 1er janvier)",
        decimales=9,
        tolerance=5e-3,
        unite=" €",
    ),
    Certification(
        nom="salaire_validant_outre_mer_antilles_guyane_cnav",
        chemin=REFERENCE / "legislation" / "salaire_validant_trimestre_outre_mer.csv",
        cles=("annee",),
        colonne="antilles_guyane",
        source=source_salaire_validant_outre_mer_antilles_guyane_cnav,
        origine="Cnav, barème « Salaire validant un trimestre », colonne "
                "« Guadeloupe, Guyane, Martinique »",
        decimales=9,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="salaire_validant_outre_mer_reunion_cnav",
        chemin=REFERENCE / "legislation" / "salaire_validant_trimestre_outre_mer.csv",
        cles=("annee",),
        colonne="reunion",
        source=source_salaire_validant_outre_mer_reunion_cnav,
        origine="Cnav, barème « Salaire validant un trimestre », colonne « Réunion »",
        decimales=9,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="avts_cnav",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="avts",
        source=source_avts_cnav,
        origine="Cnav, barème « Allocation aux vieux travailleurs salariés […] - Montant »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="allocation_supplementaire_cnav",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="supplementaire",
        source=source_allocation_supplementaire_cnav,
        origine="Cnav, barème « Allocation supplémentaire - Montant »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="allocation_supplementaire_menage_cnav",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="supplementaire_menage",
        source=source_allocation_supplementaire_menage_cnav,
        origine="Cnav, barème « Allocation supplémentaire - Montant »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="plafond_minimum_vieillesse_cnav",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="plafond",
        source=source_plafond_minimum_vieillesse_cnav,
        origine="Cnav, barème « Allocation supplémentaire - Plafond de ressources »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="plafond_couple_minimum_vieillesse_cnav",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="plafond_couple",
        source=source_plafond_couple_minimum_vieillesse_cnav,
        origine="Cnav, barème « Allocation supplémentaire - Plafond de ressources »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    # Les années que le Journal officiel redit, ligne entière : les cinq
    # colonnes y passent ensemble au niveau « certifiee », la Cnav ne gardant
    # que les autres (action 138, étape 6).
    Certification(
        nom="avts_journal_officiel",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="avts",
        source=source_avts_journal_officiel,
        origine="DILA, bases JORF et LEGI, décrets fixant le montant de divers "
                "avantages de vieillesse et de l'allocation supplémentaire",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
    ),
    Certification(
        nom="allocation_supplementaire_journal_officiel",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="supplementaire",
        source=source_allocation_supplementaire_journal_officiel,
        origine="DILA, bases JORF et LEGI, décrets fixant le montant de divers "
                "avantages de vieillesse et de l'allocation supplémentaire",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
    ),
    Certification(
        nom="allocation_supplementaire_menage_journal_officiel",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="supplementaire_menage",
        source=source_allocation_supplementaire_menage_journal_officiel,
        origine="DILA, bases JORF et LEGI, décrets fixant le montant de divers "
                "avantages de vieillesse et de l'allocation supplémentaire",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
    ),
    Certification(
        nom="plafond_minimum_vieillesse_journal_officiel",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="plafond",
        source=source_plafond_minimum_vieillesse_journal_officiel,
        origine="DILA, bases JORF et LEGI, décrets fixant le montant de divers "
                "avantages de vieillesse et de l'allocation supplémentaire",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
    ),
    Certification(
        nom="plafond_couple_minimum_vieillesse_journal_officiel",
        chemin=REFERENCE / "legislation" / "minimum_vieillesse_avant_2007.csv",
        cles=("annee",),
        colonne="plafond_couple",
        source=source_plafond_couple_minimum_vieillesse_journal_officiel,
        origine="DILA, bases JORF et LEGI, décrets fixant le montant de divers "
                "avantages de vieillesse et de l'allocation supplémentaire",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
    ),
    # L'AVTS à chacune de ses dates : la pension minimum de vieillesse
    # jusqu'au 1er janvier 1983, le maximum de points de R. 732-70 depuis. Le
    # Journal officiel certifie ce qu'un texte redit, la Cnav garde le reste.
    Certification(
        nom="pension_minimum_avant_1983_cnav",
        chemin=REFERENCE / "legislation" / "pension_minimum_avant_1983.csv",
        cles=("date",),
        colonne="valeur",
        source=source_pension_minimum_avant_1983_cnav,
        origine="Cnav, barème « Allocation aux vieux travailleurs salariés […] - Montant »",
        decimales=None,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="pension_minimum_avant_1983_journal_officiel",
        chemin=REFERENCE / "legislation" / "pension_minimum_avant_1983.csv",
        cles=("date",),
        colonne="valeur",
        source=source_pension_minimum_avant_1983_journal_officiel,
        origine="DILA, bases JORF et LEGI, décrets fixant le montant de divers "
                "avantages de vieillesse",
        decimales=None,
        tolerance=5e-3,
        unite=" €",
    ),
    Certification(
        nom="plafond_majoration_reversion_cnav",
        chemin=REFERENCE / "legislation" / "plafond_majoration_reversion.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_plafond_majoration_reversion_cnav,
        origine="Cnav, barème « Plafond de ressources pour la majoration de la "
                "retraite de réversion »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="limite_cumul_reversion_cnav",
        chemin=REFERENCE / "legislation" / "limite_cumul_reversion.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_limite_cumul_reversion_cnav,
        origine="Cnav, barème « Limite forfaitaire de cumul pour la retraite de "
                "réversion »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="majoration_forfaitaire_enfant_reversion_cnav",
        chemin=REFERENCE / "legislation" / "majoration_forfaitaire_enfant_reversion.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_majoration_forfaitaire_enfant_reversion_cnav,
        origine="Cnav, barème « Montant mensuel de la majoration forfaitaire pour "
                "charge d'enfant »",
        decimales=6,
        tolerance=5e-3,
        unite=" €",
        niveau="haute",
    ),
    Certification(
        nom="plafond_journal_officiel",
        chemin=REFERENCE / "macro" / "plafond_securite_sociale.csv",
        cles=("annee",),
        colonne="pass_eur",
        source=source_plafond_journal_officiel,
        origine="DILA, base JORF, décrets portant fixation du plafond de la "
                "sécurité sociale",
        decimales=0,
        tolerance=0.5,
        unite=" €",
    ),
    Certification(
        nom="esperances_vie",
        chemin=REFERENCE / "mortalite" / "esperances_vie.csv",
        cles=("annee", "sexe", "mesure"),
        colonne="valeur",
        source=source_esperances,
        origine="INSEE BDM (e0, e60) et OCDE DSD_HEALTH_STAT@DF_LE (e65)",
        decimales=2,
        tolerance=0.05,
        unite=" ans",
    ),
    Certification(
        nom="valeurs_point",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point,
        origine="OpenFisca-France-Pension, paramètres des régimes en points",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        entete=(
            "# Valeurs d'achat et de service du point, régime par régime",
            "# source_id: openfisca_points (Agirc depuis 1947, Ircantec depuis 1949)",
            "#",
            "# mesure :",
            "#   salaire_reference : prix d'achat du point, en euros courants de l'année.",
            "#                       cotisation / (taux_appel × salaire_reference) = points acquis",
            "#   valeur_service    : rente annuelle servie par un point, euros courants",
            "#   taux_appel        : écart entre ce qui est prélevé et ce qui ouvre des",
            "#                       droits. 1,25 depuis 1995 : cotiser 125 € n'acquiert",
            "#                       que 100 € de points.",
            "#",
            "# Règle annuelle : valeur en vigueur au 31 décembre de l'année. Le salaire",
            "# de référence change au 1er janvier, la valeur de service au 1er avril",
            "# autrefois et au 1er novembre aujourd'hui.",
            "#",
            "# fiabilite :",
            "#   haute   : transcription OpenFisca du texte de la circulaire",
            "#   moyenne : valeurs de l'UNIRS tenant lieu de point Arrco avant son",
            "#             unification de 1999, ou valeur saisie depuis le texte légal",
            "#",
            "# Repère de contrôle : Agirc-Arrco 2025, salaire de référence 20,1877 €,",
            "# valeur de service 1,4386 €, taux d'appel 1,27 — soit un rendement",
            "# instantané de 5,61 %, la valeur que publie le régime.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    Certification(
        nom="valeurs_point_ircantec",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_ircantec,
        origine="Caisse des dépôts, barèmes Ircantec (IRC_BAR_01 et IRC_BAR_02)",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="valeurs_point_ircantec_publiees",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_ircantec_publiees,
        origine="Ircantec, page « Valeur du point » et paramètres annuels, "
                "2022-2026, lus le 23 septembre 2026",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
    ),
    Certification(
        nom="valeurs_point_gmp",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_gmp,
        origine="OpenFisca-France, barème IPP de la cotisation forfaitaire "
                "annuelle de la garantie minimale de points (gmp_cot_f_a), "
                "transcrit le 2 octobre 2026",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
    ),
    Certification(
        nom="valeurs_point_agirc_arrco",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_agirc_arrco,
        origine="Fédération Agirc-Arrco, compilation des valeurs de point "
                "(régime unifié, Agirc, Arrco et UNIRS)",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="valeurs_point_agirc_arrco_en_cours",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_agirc_arrco_en_cours,
        origine="Fédération Agirc-Arrco, valeur en vigueur dans l'année en cours",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        complementaire=True,
    ),
    Certification(
        nom="taux_moyens_agirc_arrco",
        chemin=REFERENCE / "regimes" / "taux_moyens_agirc_arrco.csv",
        cles=("regime", "assiette", "annee"),
        colonne="taux",
        source=source_taux_moyens_agirc_arrco,
        origine="DREES, modèle Trajectoire 1.1.2, paramètres de cotisation "
                "(paramCotis.csv)",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        entete=(
            "# Taux contractuel MOYEN de l'Agirc-Arrco, tranche par tranche",
            "# source_id: drees_trajectoire_taux_moyens",
            "# unite: taux contractuel, salarié et employeur, HORS taux d'appel",
            "# fiabilite:",
            "#   haute : paramètres du modèle Trajectoire de la DREES, qui calcule",
            "#           les cas types du COR, recontrôlés par",
            "#           scripts/verifier_donnees.py ; la tranche 1 de 1990 à",
            "#           2025 l'est aussi contre la figure 3.1 du rapport du COR",
            "#           de juin 2026 (tests/test_taux_moyens.py).",
            "#",
            "# À QUOI CETTE SÉRIE SERT",
            "# ------------------------",
            "# Les fiches de l'Arrco et de l'Agirc portent le taux MINIMAL que",
            "# l'accord imposait : 4 % sur la tranche 1 jusqu'en 1995, 8 % sur la",
            "# tranche B jusqu'en 1993. Les entreprises cotisaient le plus souvent",
            "# au-dessus, et leurs salariés acquéraient des points à leur taux :",
            "# 5,42 % et 13,9 % en moyenne. Les cas types du COR cotisent au taux",
            "# moyen (rapport de juin 2026, notes des figures 3.3 et 3.4) ; la page",
            "# Coût, qui se lit contre lui, aussi : sous les conventions du COR",
            "# (Parametres.conventions_cor), le chargeur des fiches redate leurs",
            "# périodes au taux moyen, cotisation et points ensemble",
            "# (donnees/regimes.py, dater_les_taux_moyens ; action 147 de la",
            "# feuille de route, étape 10). Le simulateur individuel en fait le taux",
            "# du salarié du privé jusqu'en 2018 (fiche",
            "# taux_des_entreprises_agirc_arrco, action 194) ; les autres statuts",
            "# gardent le taux minimal, et depuis 2019 tous ont le taux unique.",
            "#",
            "# CE QU'IL FAUT SAVOIR AVANT DE S'EN SERVIR",
            "# ------------------------------------------",
            "# 1. UNE LIGNE PAR CHANGEMENT, comme un barème : la première année de",
            "#    la fiche, puis chaque année où le taux change. Le taux d'une",
            "#    année est le dernier écrit à cette année ou avant ; la dernière",
            "#    ligne vaut au-delà.",
            "# 2. HORS TAUX D'APPEL : la cotisation est ce taux multiplié par le",
            "#    taux d'appel de l'année (valeurs_point.csv), les points ce taux",
            "#    rapporté au salaire de référence.",
            "# 3. UNE MOYENNE DE MODÉLISATEUR : 5,42 % de 1955 à 1993 sur la",
            "#    tranche 1, sans variation ; la tranche B varie chaque année.",
            "#    Depuis 2019, la tranche 1 garde 6,61 % au lieu de 6,20 % : les",
            "#    taux supérieurs des entreprises qui les appliquaient.",
            "#",
            "# Ne pas modifier ces valeurs à la main : elles seraient écrasées",
            "# au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="valeurs_point_rafp",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_erafp,
        origine="ERAFP, évolution des valeurs du point depuis la création du RAFP",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="valeurs_point_cnbf",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cnbf,
        origine="CNBF, barèmes annuels des cotisations et prestations",
        decimales=6,
        tolerance=5e-7,
    ),
    # Le même point, avant les barèmes que le récupérateur sait lire.
    *(Certification(
        nom=f"valeurs_point_cnbf_{niveau}",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cnbf_d_avant_2017(niveau),
        origine=origine,
        decimales=6,
        tolerance=5e-7,
        niveau=niveau,
    ) for niveau, origine in (
        ("haute",
         "CNBF, barèmes des cotisations et prestations de 2015 et de 2016 (une image)"),
        ("moyenne",
         "Barème de la CNBF de 2015 : valeur de service « sans changement », prix divisé "
         "par les 2,4 points de l'arrêté du 20 juin 2014"),
        ("estimee",
         "Prix de 1979 déduit des points gratuits du règlement (décret n° 79-316, "
         "articles 15 et 16), et jusqu'en 2013 porté par le plafond de la sécurité "
         "sociale ; valeur de service de 2012 et 2013 au rendement d'un mémoire "
         "d'actuariat (Institut des actuaires, 2017, annexe 6)"),
    )),
    Certification(
        nom="valeurs_point_carmf",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_carmf,
        origine="CARMF, La chronologie des chiffres de la CARMF 2025 : cotisation "
                "maximale et points attribués, valeur du point",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="valeurs_point_carmf_saisies",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_carmf_saisies,
        origine="CARMF, chiffres clés de 2026 lus sur le site de la caisse le "
                "20 novembre 2026 : 19 849 € de cotisation maximale pour 11,52 "
                "points, 77,14 € le point",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="valeurs_point_cipav_saisies",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cipav_saisies,
        origine="Décret n° 79-262, article 2 (points des classes, coût "
                "d'acquisition du point), décrets annuels des cotisations, "
                "guide de 2009 et fiches pratiques de 2018 à 2026 de la Cipav "
                "(valeur de service)",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="valeurs_point_cipav_estimees",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cipav_estimees,
        origine="Valeur de service : de 2000 à 2008, rendement du graphique de la "
                "CNAVPL (COR, 8 avril 2009, document n° 11), multiplié par le "
                "prix ; de 2011 à 2014, lue chez des tiers qui citent la caisse ; "
                "2010, entre les deux, à croissance constante",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    *(Certification(
        nom=f"valeurs_point_cavom_{niveau}",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cavom(niveau),
        origine=origine,
        decimales=6,
        tolerance=5e-7,
        niveau=fiabilite,
    ) for niveau, fiabilite, origine in (
        ("textes", "haute",
         "Valeur d'achat du point fixée par le décret des cotisations de "
         "chaque exercice, de 2016 à 2026"),
        ("saisies", "moyenne",
         "Décret n° 79-265, article 2 (points des classes), décrets annuels "
         "des cotisations de 1979 à 2015 ; valeur de service de 2009, 2018, "
         "2021 et 2023 à 2026 : CNAVPL et COR, guides de la CAVOM"),
        ("estimees", "estimee",
         "Valeur de service : de 2000 à 2008, rendement tracé par la CNAVPL "
         "pour le COR en 2009 × prix du décret ; de 2014 à 2016, mémoire "
         "d'actuariat ; en 2017, 2019, 2020 et 2022, 6,12 % du prix ; entre "
         "2009 et 2014, interpolée"),
    )),
    Certification(
        nom="valeurs_point_cavp_saisies",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cavp_saisies,
        origine="Mémentos, guides pratiques et chiffres clés de la CAVP de "
                "2012 à 2026, COR (2008 et 2018) : valeur de l'année validée, "
                "divisée par quatre",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="valeurs_point_cavp_estimees",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cavp_estimees,
        origine="Valeur du trimestre de 2009 à 2011, 2014 et 2015, interpolée "
                "au taux constant entre deux valeurs publiées",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    Certification(
        nom="valeurs_point_carpv_saisies",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_carpv_saisies,
        origine="Décret n° 50-1318, article 2 (points des classes), site de la "
                "CARPV (prix d'achat de 2001 à 2015, valeur de service de 1996 "
                "à 2015), décrets annuels de 2016 à 2025, livrets et rapport "
                "annuel de 2023 à 2026",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="valeurs_point_carpv_estimees",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_carpv_estimees,
        origine="Valeur de service de 2014, 2018, 2020, 2021 et 2022, lue "
                "sur des pages de tiers",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    Certification(
        nom="valeurs_point_carcdsf_saisies",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_carcdsf_saisies,
        origine="Décret n° 50-28, article 2 (points du forfait), décrets "
                "annuels des cotisations de 1981 à 2025, bulletins, mémentos "
                "et guides de la CARCDSF de 1999 à 2026",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="valeurs_point_carcdsf_estimees",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_carcdsf_estimees,
        origine="Prix du point présumé avant 1981, interpolé en 1983, de 1986 "
                "à 1988 et en 1991 ; valeur de service ramenée sur les prix "
                "avant 1991, lue sur un graphique de 1991 à 1998, interpolée "
                "ou tenue d'un tiers ensuite",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    # Le point de la complémentaire des auxiliaires médicaux, à trois niveaux.
    *(Certification(
        nom=f"valeurs_point_carpimko_{niveau}",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_carpimko(niveau),
        origine=origine,
        decimales=6,
        tolerance=5e-7,
        niveau=niveau,
    ) for niveau, origine in (
        ("haute",
         "Décrets annuels des cotisations de 1980 à 2025 (forfait divisé par ses "
         "points, règlement de 2026, III, article 1er) ; CARPIMKO, « Evolution de la "
         "valeur du point », 2010 à 2025, et « Calcul de ma retraite », 2026 ; CNAVPL, "
         "18 € en 2009 (COR, 8 avril 2009)"),
        ("moyenne",
         "Coût d'acquisition de 2026, calculette de la CARPIMKO ; valeur de service de "
         "2000, déduite des 23,07 % de rendement que la CNAVPL écrit (COR, 8 avril 2009), "
         "et de 2016, que la caisse ne liste pas, inchangée depuis 2015"),
        ("estimee",
         "Prix du point ramené sur les prix avant 1980, interpolé en 1982 ; valeur de "
         "service de 2001 à 2008, graphique de la CNAVPL (COR, 8 avril 2009, p. 16), "
         "interpolée en 2004"),
    )),
    # Le point de la CAFAT, à trois niveaux.
    *(Certification(
        nom=f"valeurs_point_cafat_{niveau}",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cafat(niveau),
        origine=origine,
        decimales=6,
        tolerance=5e-7,
        niveau=niveau,
    ) for niveau, origine in (
        ("haute",
         "CAFAT, fiches des paramètres de janvier 2017 à juillet 2026 ; chambre "
         "territoriale des comptes de Nouvelle-Calédonie, « CAFAT, exercices 2020 et "
         "suivants », 2022, annexe 7 ; CLEISS, guide de 2014"),
        ("moyenne",
         "Valeur de service déduite : 1958 à 1960 et 1969, du salaire horaire de référence "
         "(arrêtés n° 61/472 et n° 69-488) ; 2006, 2008 et 2015, de l'avis n° 09/2006 du "
         "conseil économique et social et du rapport de la chambre, page 62 et annexe 7"),
        ("estimee",
         "Valeur de service interpolée entre deux années connues, sur les prix avant 2006 ; "
         "prix d'achat d'avant 2015 au rendement de l'année, porté au taux de 14 % (conseil "
         "économique et social, avis n° 12/2008 ; délibération n° 300 de 1961)"),
    )),
    # Le point de la complémentaire des experts-comptables et celui des agents
    # généraux d'assurance, à deux niveaux chacun.
    *(Certification(
        nom=f"valeurs_point_{caisse}_{niveau}",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source(niveau),
        origine=origine,
        decimales=6,
        tolerance=5e-7,
        niveau=fiabilite,
    ) for caisse, source, niveau, fiabilite, origine in (
        ("cavec", source_valeurs_point_cavec, "saisies", "moyenne",
         "Décret n° 53-506, article 2 (points des classes, multipliés par cinq au "
         "1er janvier 2009 : COR, 8 avril 2009), décrets annuels des cotisations "
         "de 1984 à 2025 ; valeur de service : CAVEC, CNAVPL et COR"),
        ("cavec", source_valeurs_point_cavec, "estimees", "estimee",
         "Prix d'une année sans décret lu : la classe ramenée au rapport des "
         "plafonds ; valeur de service de 2000 à 2008, rendement tracé par la "
         "CNAVPL pour le COR en 2009 × prix ; de 2014, 2017 et 2020, lue chez des "
         "tiers ; entre deux années lues, interpolée"),
        ("cavamac", source_valeurs_point_cavamac, "saisies", "moyenne",
         "Coefficient de référence et valeur de service de 2009 et 2018 (COR), de "
         "2022 à 2027 (CAVAMAC, guides de la CNAVPL)"),
        ("cavamac", source_valeurs_point_cavamac, "estimees", "estimee",
         "Valeur de service de 2005 à 2021, croissance tracée au rapport annuel "
         "2025 de la CAVAMAC ; prix au rendement de 5,04 % depuis 2005, à celui "
         "que la CNAVPL a tracé pour le COR de 2000 à 2004, ramené aux prix avant"),
    )),
    # Le point des trois complémentaires des artistes-auteurs, à trois niveaux.
    *(Certification(
        nom=f"valeurs_point_ircec_{niveau}",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_ircec(lot),
        origine=origine,
        decimales=6,
        tolerance=5e-7,
        niveau=niveau,
    ) for lot, niveau, origine in (
        ("publiees", "haute",
         "IRCEC, guides de la retraite de 2017, 2019, 2020, 2022 et 2026, rapports "
         "d'activité 2017 à 2025, mémos des valeurs ; décrets annuels du RAAP "
         "(coefficient de référence)"),
        ("relayees", "moyenne",
         "RAAP de 2010 à 2016, le-trait.fr et CAAP, recoupés par les classes des "
         "décrets ; RACD et RACL en 2014, guide de la retraite de 2014 lu par extraits"),
        ("estimees", "estimee",
         "RAAP avant 2010 : classe d'office du décret divisée par six points, et "
         "valeur de service au rendement publié (12,9 % en 2003, 12,2 % en 2007 et "
         "2008) ; RACD : 10 % de rendement, valeur de service ramenée aux prix avant "
         "2014 ; RACL : rendements de la Cour des comptes de 2012 à 2016, puis "
         "interpolés entre 1964 (2,24 F au décret), 1996 et 2012"),
    )),
    # Les deux points de la complémentaire des notaires, à trois niveaux
    # chacun (action 191 pour la section B, 193 pour la section C).
    *(Certification(
        nom=f"valeurs_point_cprn_{lettre}_{niveau}",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cprn(section, niveau),
        origine=origine,
        decimales=6,
        tolerance=5e-7,
        niveau=niveau,
    ) for lettre, section, niveau, origine in (
        ("section_b", "cprn_section_b", "certifiee",
         "CPRN, rapports d'activité 2016 à 2025 et Fil d'info n° 10 (valeur de "
         "service du point B)"),
        ("section_b", "cprn_section_b", "haute",
         "IGAS, rapport n° 2012-110P, tableau 4 (valeur de service du point B, 2004 à "
         "2012), et les valeurs de 2020 et de 2024 déduites de deux hausses publiées"),
        ("section_b", "cprn_section_b", "estimee",
         "CPRN : 2013 et 2014 lues sur la courbe du rapport d'activité 2023, p. 17"),
        ("section_c", "cprn_complementaire", "certifiee",
         "CPRN, rapports d'activité 2016 à 2025, guide du nouvel affilié 2024 et Fil "
         "d'info n° 10 (coût d'acquisition et valeur de service du point C)"),
        ("section_c", "cprn_complementaire", "haute",
         "IGAS, rapport n° 2012-110P, tableau 4 (coût d'acquisition et valeur de "
         "service du point C, 2004 à 2012) ; CPRN, Fil d'info n° 9 (coût de 2014) et "
         "n° 8 et 10 (valeur de 2020, déduite de deux hausses publiées)"),
        ("section_c", "cprn_complementaire", "estimee",
         "CPRN : valeur de service de 2013 et 2014 lue sur la courbe du rapport "
         "d'activité 2023, p. 17 ; coût de 2013 interpolé"),
    )),
    Certification(
        nom="valeurs_point_cnavpl",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_cnavpl,
        origine="CNAVPL, recueils statistiques annuels",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="valeurs_service_cnavpl",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_service_cnavpl,
        origine="CNAVPL, « Cotiser pour sa retraite », valeur de service du "
                "point depuis 2004, au 31 décembre",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="valeurs_point_independants",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_independants,
        origine="IPP, barèmes des régimes de retraite des indépendants ; huit "
                "valeurs des tables de l'ex-RSI que publie la Cnav",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
    ),
    Certification(
        nom="valeurs_point_msa",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_msa,
        origine="DILA, base LEGI, code rural D. 732-166",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="age_annulation_decote_openfisca",
        chemin=REFERENCE / "legislation" / "age_annulation_decote.csv",
        cles=("generation",),
        colonne="age",
        source=source_age_annulation_openfisca,
        origine="OpenFisca-France-Pension, aad.yaml du régime général",
        decimales=2,
        tolerance=0.01,
        unite=" ans",
        niveau="haute",
        complementaire=True,
    ),
    Certification(
        nom="duree_requise_fonction_publique_openfisca",
        chemin=REFERENCE / "legislation" / "duree_requise_fonction_publique.csv",
        cles=("annee_ouverture",),
        colonne="trimestres",
        source=source_duree_requise_fonction_publique_openfisca,
        origine="OpenFisca-France-Pension, trimtp.yaml de la pension civile, "
                "colonne de 2003",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
        niveau="haute",
        complementaire=True,
    ),
    Certification(
        nom="minimum_contributif",
        chemin=REFERENCE / "legislation" / "minimum_contributif.csv",
        cles=("mesure", "date"),
        colonne="valeur",
        source=source_minimum_contributif,
        origine="DILA, base LEGI, code de la sécurité sociale R. 351-25, "
                "D. 351-2-1 et D. 173-21-0-0-1",
        decimales=6,
        tolerance=5e-3,
        unite=" €/an",
    ),
    Certification(
        nom="minimum_contributif_cnav",
        chemin=REFERENCE / "legislation" / "minimum_contributif.csv",
        cles=("mesure", "date"),
        colonne="valeur",
        source=source_minimum_contributif_cnav,
        origine="Cnav, barèmes « Montant minimum de la retraite personnelle » et "
                "« Plafond de retraites personnelles pour l'attribution du minimum »",
        decimales=6,
        tolerance=5e-3,
        unite=" €/an",
        niveau="haute",
        complementaire=True,
    ),
    Certification(
        nom="valeurs_point_insee",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_insee,
        origine="INSEE BDM, idbanks 000849395, 000822495 et 010593202",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        # Elle ne sert que la fin de la série, là où ni OpenFisca ni la
        # fédération ne vont : depuis que celle-ci est lue directement, elle
        # peut n'avoir plus rien à ajouter.
        complementaire=True,
    ),
    Certification(
        nom="valeurs_point_unirs",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_substituees,
        origine="UNIRS tenant lieu de point Arrco avant 1999 — barème de la "
                "fédération Agirc-Arrco, substitution du dépôt",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="valeurs_point_rci_cnav",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_rci_cnav,
        origine="Cnav, base de législation : barèmes du point RCI "
                "(circulaires Cnav 2023/33, 2024/36 et 2025/31)",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
    ),
    Certification(
        nom="valeurs_point_avant_1973",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_avant_1973,
        origine="Cnav, base de législation : barème de la valeur du point des "
                "droits d'avant 1973 (circulaires 2020/5 à 2025/29) et fiches RVB "
                "du RSI de 1988 à 2019 ; IPP avant 1988",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
    ),
    Certification(
        nom="valeurs_point_texte",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_texte,
        origine="Valeurs saisies dans le texte : ANI du 17 novembre 2017, art. 3 ; "
                "arrêté du 12 décembre 1951, art. 8 (LEGIARTI000006381673) ; "
                "annexe de l'arrêté du 17 février 1960 (LEGIARTI000006381707)",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="valeurs_point_estimees",
        chemin=REFERENCE / "regimes" / "valeurs_point.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_valeurs_point_estimees,
        origine="Taux d'appel de l'Ircantec 1971 prolongé sur l'IPACTE et l'IGRANTE "
                "(décret 70-1277, art. 7, LEGIARTI000006368121)",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    # L'âge légal : la table de chaque version d'abord, lue dans LEGI, puis
    # les trois vues qui s'en fabriquent (note de décision 0009, étape 2).
    Certification(
        nom="age_legal_par_version",
        chemin=REFERENCE / "legislation" / "age_legal_par_version.csv",
        cles=("entree_en_vigueur", "article", "generation", "generation_fin"),
        colonne="age",
        source=source_age_legal_par_version,
        origine="DILA, base LEGI, code de la sécurité sociale L. 161-17-2 "
                "et D. 161-2-1-9, rédaction par rédaction",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        entete=ENTETE_AGE_LEGAL_PAR_VERSION,
    ),
    Certification(
        nom="age_ouverture_requis",
        chemin=REFERENCE / "legislation" / "age_ouverture_requis.csv",
        cles=("generation",),
        colonne="age",
        source=source_age_ouverture,
        origine="DILA, base LEGI, code de la sécurité sociale L. 161-17-2 "
                "et D. 161-2-1-9, par les versions de la fiche "
                "age_legal_par_generation",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
    ),
    Certification(
        nom="age_annulation_decote",
        chemin=REFERENCE / "legislation" / "age_annulation_decote.csv",
        cles=("generation",),
        colonne="age",
        source=source_age_annulation_decote,
        origine="DILA, base LEGI, code de la sécurité sociale L. 351-8, 1°, et "
                "R. 351-27, par les versions de la fiche age_annulation_decote",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        niveau="haute",
    ),
    # La durée requise : la table de chaque version, lue dans LEGI (note de
    # décision 0009, étape 3), puis la table par génération.
    Certification(
        nom="duree_requise_par_version",
        chemin=REFERENCE / "legislation" / "duree_requise_par_version.csv",
        cles=("entree_en_vigueur", "article", "generation", "generation_fin"),
        colonne="trimestres",
        source=source_duree_requise_par_version,
        origine="DILA, base LEGI, code de la sécurité sociale L. 161-17-3, "
                "R. 351-27 et R. 351-45, rédaction par rédaction",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="duree_requise_par_version_decrets",
        chemin=REFERENCE / "legislation" / "duree_requise_par_version.csv",
        cles=("entree_en_vigueur", "article", "generation", "generation_fin"),
        colonne="trimestres",
        source=source_duree_requise_decrets_par_version,
        origine="DILA, base LEGI, décrets pris pour l'application de la loi du "
                "21 août 2003 et de celle du 9 novembre 2010",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="duree_assurance_requise",
        chemin=REFERENCE / "legislation" / "duree_assurance_requise.csv",
        cles=("generation",),
        colonne="trimestres",
        source=source_duree_requise,
        origine="DILA, base LEGI, code de la sécurité sociale L. 161-17-3",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="duree_assurance_requise_openfisca",
        chemin=REFERENCE / "legislation" / "duree_assurance_requise.csv",
        cles=("generation",),
        colonne="trimestres",
        source=source_duree_requise_openfisca,
        origine="OpenFisca-France-Pension, trimtp.yaml du régime général",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
        niveau="haute",
        complementaire=True,
    ),
    Certification(
        nom="duree_assurance_requise_decrets",
        chemin=REFERENCE / "legislation" / "duree_assurance_requise.csv",
        cles=("generation",),
        colonne="trimestres",
        source=source_duree_requise_decrets,
        origine="DILA, base LEGI, décrets pris pour l'application de la loi du "
                "21 août 2003 et de celle du 9 novembre 2010",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="duree_assurance_requise_1993",
        chemin=REFERENCE / "legislation" / "duree_assurance_requise.csv",
        cles=("generation",),
        colonne="trimestres",
        source=source_duree_requise_1993,
        origine="DILA, base LEGI, code de la sécurité sociale R. 351-45 II",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="coefficient_minoration",
        chemin=REFERENCE / "legislation" / "coefficient_minoration.csv",
        cles=("generation",),
        colonne="coefficient",
        source=source_coefficient_minoration,
        origine="DILA, base LEGI, code de la sécurité sociale R. 351-27",
        decimales=5,
        tolerance=5e-6,
    ),
    Certification(
        nom="carriere_longue",
        chemin=REFERENCE / "legislation" / "carriere_longue.csv",
        # Deux portes de 2004 partagent date, génération et âge de début —
        # 56 ans avec huit trimestres de plus, 58 ans avec quatre : le
        # supplément fait partie de la clé. La fin de la porte et la durée
        # d'assurance qu'elle exige en sont aussi : une porte étendue au-delà
        # des générations que le texte nomme n'est plus la sienne.
        cles=("date_effet", "generation", "generation_fin", "age_debut_maximum",
              "trimestres_supplementaires", "trimestres_assurance_supplementaires"),
        colonne="age_depart",
        source=source_carriere_longue,
        origine="DILA, base LEGI, code de la sécurité sociale L. 351-1-1 "
                "et D. 351-1-1 (I et II)",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        gabarit={"trimestres_debut": "5", "trimestres_supplementaires": "0"},
    ),
    # La table des versions de la fiche `carriere_longue` (note de décision
    # 0009, étape 3) : les portes écrites, rédaction par rédaction, sans les
    # renvois à l'âge légal, que la fiche déclare.
    Certification(
        nom="carriere_longue_par_version",
        chemin=REFERENCE / "legislation" / "carriere_longue_par_version.csv",
        cles=("entree_en_vigueur", "generation", "generation_fin", "age_debut_maximum",
              "trimestres_supplementaires", "trimestres_assurance_supplementaires"),
        colonne="age_depart",
        source=source_carriere_longue_par_version,
        origine="DILA, base LEGI, code de la sécurité sociale D. 351-1-1 (I et II), "
                "rédaction par rédaction",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        gabarit={"trimestres_debut": "5", "trimestres_supplementaires": "0"},
    ),
    Certification(
        nom="duree_proratisation",
        chemin=REFERENCE / "legislation" / "duree_proratisation.csv",
        cles=("generation",),
        colonne="trimestres",
        source=source_duree_proratisation,
        origine="DILA, base LEGI, code de la sécurité sociale R. 351-6 II",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="annees_revenu_annuel_moyen_independants",
        chemin=REFERENCE / "legislation" / "annees_revenu_annuel_moyen_independants.csv",
        cles=("generation",),
        colonne="annees",
        source=source_annees_revenu_annuel_moyen_independants,
        origine="DILA, base LEGI, code de la sécurité sociale R. 634-1-1",
        decimales=0,
        tolerance=0.5,
        unite=" années",
    ),
    Certification(
        nom="annees_salaire_reference",
        chemin=REFERENCE / "legislation" / "annees_salaire_reference.csv",
        cles=("generation",),
        colonne="annees",
        source=source_annees_salaire_reference,
        origine="DILA, base LEGI, code de la sécurité sociale R. 351-29-1",
        decimales=0,
        tolerance=0.5,
        unite=" années",
    ),
    Certification(
        nom="validation_trimestres",
        chemin=REFERENCE / "legislation" / "validation_trimestres.csv",
        cles=("annee",),
        colonne="heures",
        source=source_heures_par_trimestre,
        origine="DILA, base LEGI, code de la sécurité sociale R. 351-9",
        decimales=0,
        tolerance=0.5,
        unite=" heures",
    ),
    Certification(
        nom="smic_horaire",
        chemin=REFERENCE / "macro" / "smic_horaire.csv",
        cles=("annee",),
        colonne="smic_horaire",
        source=source_smic,
        origine="DILA, base LEGI, décrets portant relèvement du salaire minimum "
                "de croissance",
        decimales=6,
        tolerance=5e-7,
        unite=" €",
    ),
    Certification(
        nom="smic_horaire_releves",
        chemin=REFERENCE / "macro" / "smic_horaire_releves.csv",
        cles=("date_effet",),
        colonne="smic_horaire",
        source=source_smic_releves,
        origine="DILA, base LEGI, décrets portant relèvement du salaire minimum "
                "de croissance (relèvements en cours d'année)",
        decimales=6,
        tolerance=5e-7,
        unite=" €",
    ),
    Certification(
        nom="smic_annuel",
        chemin=REFERENCE / "macro" / "smic_annuel.csv",
        cles=("annee",),
        colonne="smic_annuel",
        source=source_smic_annuel,
        origine="INSEE, séries longues sur les salaires (tableaux SM02 et SM01), "
                "puis BDM, idbank 000822484",
        decimales=2,
        tolerance=0.005,
        unite=" €",
        entete=(
            "# Salaire minimum brut d'une année entière à temps complet, en euros courants",
            "# ---------------------------------------------------------------------------",
            "# source_id: insee_sls_smic",
            "#",
            "# Le SMIG jusqu'en 1969, le SMIC ensuite. Le salaire horaire minimum MOYEN",
            "# de l'année — il change en cours d'année, en juillet jusqu'en 2009 —, fois",
            "# la durée légale : 40 heures par semaine (173,33 heures par mois) jusqu'en",
            "# 1981, 39 heures (169) de 1982 à 1999, 35 heures (151,67) depuis 2000.",
            "#",
            "# fiabilite:",
            "#   certifiee (1951-2012) : INSEE, « Séries longues sur les salaires",
            "#             (1950-2010) », tableau SM02 jusqu'en 1999 (salaire minimum",
            "#             avant le passage aux 35 heures), SM01 depuis 2000 (pour",
            "#             35 heures hebdomadaires) — calculés par l'INSEE sur les",
            "#             barèmes exacts, en francs.",
            "#   certifiee (2013-2025) : la moyenne des douze barèmes mensuels de la",
            "#             banque de données macroéconomiques (idbank 000822484), fois",
            "#             1 820 heures. Elle refait SM01 au centime de 2002 à 2012.",
            "#",
            "# La garantie mensuelle de rémunération, qui a maintenu de 2000 à 2005 le",
            "# salaire des smicards passés aux 35 heures, n'y est pas : l'INSEE donne",
            "# les deux durées sur ces années, et le passage se fait à la sienne.",
            "#",
            "# Sert le cas type « salarié au niveau du SMIC », dont le salaire est celui",
            "# de chaque année (action 147, étape 16). La validation des trimestres",
            "# garde le barème horaire du 1er janvier, smic_horaire.csv, qui est celui",
            "# que la caisse oppose.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="decote_fonction_publique_coefficient",
        chemin=REFERENCE / "legislation" / "decote_fonction_publique.csv",
        cles=("annee",),
        colonne="coefficient",
        source=source_decote_fp_coefficient,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 III",
        decimales=5,
        tolerance=5e-6,
    ),
    Certification(
        nom="decote_fonction_publique_trimestres",
        chemin=REFERENCE / "legislation" / "decote_fonction_publique.csv",
        cles=("annee",),
        colonne="trimestres_avant_limite",
        source=source_decote_fp_trimestres,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 III",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="minimum_garanti_indice",
        chemin=REFERENCE / "legislation" / "minimum_garanti.csv",
        cles=("annee",),
        colonne="indice_majore",
        source=source_minimum_garanti_indice,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 V",
        decimales=0,
        tolerance=0.5,
        unite="",
    ),
    Certification(
        nom="minimum_garanti_part",
        chemin=REFERENCE / "legislation" / "minimum_garanti.csv",
        cles=("annee",),
        colonne="part_15_ans",
        source=source_minimum_garanti_part,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 V",
        decimales=3,
        tolerance=0.0005,
        unite="",
    ),
    Certification(
        nom="minimum_garanti_points_15_30",
        chemin=REFERENCE / "legislation" / "minimum_garanti.csv",
        cles=("annee",),
        colonne="points_15_30",
        source=source_minimum_garanti_points_15_30,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 V",
        decimales=6,
        tolerance=5e-07,
        unite="",
    ),
    Certification(
        nom="minimum_garanti_points_30_40",
        chemin=REFERENCE / "legislation" / "minimum_garanti.csv",
        cles=("annee",),
        colonne="points_30_40",
        source=source_minimum_garanti_points_30_40,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 V",
        decimales=6,
        tolerance=5e-07,
        unite="",
    ),
    Certification(
        nom="minimum_garanti_seuil",
        chemin=REFERENCE / "legislation" / "minimum_garanti.csv",
        cles=("annee",),
        colonne="trimestres_seuil",
        source=source_minimum_garanti_seuil,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 V",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="minimum_garanti_bonifications",
        chemin=REFERENCE / "legislation" / "minimum_garanti.csv",
        cles=("annee",),
        colonne="bonifications_trimestres",
        source=source_minimum_garanti_bonifications,
        origine="DILA, base LEGI, loi n° 2003-775 du 21 août 2003, article 66 V",
        decimales=0,
        tolerance=0.5,
        unite=" trimestres",
    ),
    Certification(
        nom="point_indice_fonction_publique",
        chemin=REFERENCE / "legislation" / "point_indice_fonction_publique.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_point_indice,
        origine="OpenFisca-France, point_indice_en_euros.yaml",
        decimales=4,
        tolerance=5e-5,
        niveau="haute",
    ),
    Certification(
        nom="point_indice_journal_officiel",
        chemin=REFERENCE / "legislation" / "point_indice_fonction_publique.csv",
        cles=("annee",),
        colonne="valeur",
        source=source_point_indice_jo,
        origine="DILA, base LEGI, décret n° 85-1148 du 24 octobre 1985, article 3",
        decimales=4,
        tolerance=5e-5,
    ),
    # Les grilles indiciaires de l'État (action 158) : par version d'échelon,
    # son rang, son indice et ses trois durées, en mois ; par version du
    # barème, l'indice majoré payé de chaque indice brut.
    *(Certification(
        nom=f"grilles_etat_{colonne}",
        chemin=REFERENCE / "grilles" / "etat" / f"{fichier}.csv",
        cles=cles,
        colonne=colonne,
        source=source_grilles_etat(colonne),
        origine="CISIRH, Noyau RH de l'État, juillet 2026 (version 26.00.00)",
        decimales=0,
        tolerance=0.5,
    ) for fichier, cles, colonne in (
        ("echelons", ("echelon", "debut"), "rang"),
        ("echelons", ("echelon", "debut"), "indice"),
        ("echelons", ("echelon", "debut"), "duree_min"),
        ("echelons", ("echelon", "debut"), "duree_moy"),
        ("echelons", ("echelon", "debut"), "duree_max"),
        ("indices", ("indice_brut", "debut"), "indice_majore"),
    )),
    # Les grilles de la territoriale, de l'hospitalière et des militaires
    # (action 158), lues au LEGI, et celles de l'État d'avant le Noyau RH
    # (``etat_legi``) : le rang et l'indice brut de chaque période d'échelon ;
    # ceux dont le texte aplati ne dit pas la colonne, présumée, au niveau
    # ``estimee``.
    *(Certification(
        nom=f"grilles_{versant}_{serie}",
        chemin=REFERENCE / "grilles" / versant / "echelons.csv",
        cles=("texte", "grille", "echelon", "debut"),
        colonne=serie.removesuffix("_presume"),
        source=source_grilles_legi(versant, serie),
        origine="DILA, base LEGI, textes d'échelonnement indiciaire, par l'index du dépôt",
        decimales=0,
        tolerance=0.5,
        niveau="estimee" if serie.endswith("_presume") else "certifiee",
        complementaire=serie.endswith("_presume"),
    ) for versant in ("territoriale", "hospitaliere", "militaires", "etat_legi")
      for serie in ("rang", "indice", "rang_presume", "indice_presume")),
    # Le barème du décret n° 82-1105 depuis 1983 (action 158) : la transcription
    # d'Épicycle, tierce, au niveau ``haute`` — la version de juillet 1999,
    # qu'elle omet et que les décrets déduisent, comprise ; les huit valeurs
    # qu'elle recopie de l'indice brut suivant, corrigées, au niveau ``estimee``.
    *(Certification(
        nom=f"bareme_indices{suffixe}",
        chemin=REFERENCE / "grilles" / "bareme" / "indices.csv",
        cles=("indice_brut", "debut"),
        colonne="indice_majore",
        source=source_bareme_indices(f"indice_majore{suffixe.removesuffix('s')}"),
        origine="Épicycle, data.gouv.fr, correspondances des indices bruts et majorés",
        decimales=0,
        tolerance=0.5,
        niveau="estimee" if suffixe else "haute",
        complementaire=bool(suffixe),
    ) for suffixe in ("", "_corriges")),
    # Les reclassements d'une grille à la suivante (action 158) : le rang des
    # échelons d'origine et d'accueil de chaque ligne des tableaux de
    # correspondance que les statuts écrivent, lus au LEGI.
    *(Certification(
        nom=f"reclassements_{serie}",
        chemin=REFERENCE / "grilles" / "reclassements" / "lignes.csv",
        cles=("texte", "article", "tableau", "ligne"),
        colonne=serie,
        source=source_reclassements(serie),
        origine="DILA, base LEGI, tableaux de reclassement des statuts, par l'index du dépôt",
        decimales=0,
        tolerance=0.5,
    ) for serie in ("rang_origine", "rang_nouveau")),
    # La durée des échelons (action 158) : le rang de l'échelon et chacune des
    # durées, en mois, que les tableaux des statuts écrivent — la durée unique,
    # moyenne, minimale, maximale —, lus au LEGI.
    *(Certification(
        nom=f"durees_echelon_{serie}",
        chemin=REFERENCE / "grilles" / "durees" / "lignes.csv",
        cles=("texte", "article", "tableau", "ligne"),
        colonne=serie,
        source=source_durees(serie),
        origine="DILA, base LEGI, tableaux de durées d'échelon des statuts, par l'index du dépôt",
        decimales=0,
        tolerance=0.5,
    ) for serie in ("rang", "duree", "duree_moyenne", "duree_minimale", "duree_maximale")),
    Certification(
        nom="esperances_projetees",
        chemin=REFERENCE / "mortalite" / "esperances_vie.csv",
        cles=("annee", "sexe", "mesure"),
        colonne="valeur",
        source=source_esperances_projetees,
        origine="INSEE, projections de population 2026, espérances publiées "
                "sous les quotients projetés",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        niveau="projetee",
    ),
    Certification(
        nom="esperance_65_derivee",
        chemin=REFERENCE / "mortalite" / "esperances_vie.csv",
        cles=("annee", "sexe", "mesure"),
        colonne="valeur",
        source=source_esperance_65_derivee,
        origine="dérivée des quotients INED de Vallin et Meslé",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        niveau="haute",
    ),
    Certification(
        nom="quotients_mortalite_projetes",
        chemin=REFERENCE / "mortalite" / "quotients_projetes.csv",
        cles=("annee", "sexe", "age"),
        colonne="qx",
        source=source_quotients_projetes,
        origine="INSEE, projections de population 2026, quotients de "
                "l'hypothèse centrale convertis à l'âge exact",
        decimales=6,
        tolerance=5e-7,
        niveau="projetee",
        entete=(
            "# Quotients de mortalité par âge — années projetées, France",
            "# source_id: insee_projections_mortalite",
            "# unite: probabilité de décès entre deux âges exacts, entre 0 et 1",
            "#",
            "# L'hypothèse centrale des projections de population 2026 de l'INSEE,",
            "# de 2026 à 2125 et de 0 à 120 ans. Le modèle lit ce fichier après",
            "# quotients_periode.csv et avant sa loi de Gompertz-Makeham : pour une",
            "# année projetée, la loi ne sert plus à aucun âge (action 138, étape 7).",
            "# Au-delà de 2125, les quotients de 2125.",
            "#",
            "# CONVERTIS, NON RECOPIÉS. L'INSEE indexe ses quotients par âge atteint",
            "# dans l'année : un parallélogramme du diagramme de Lexis, de l'âge exact",
            "# x - 1 à x + 1. Le modèle lit des carrés, de l'âge exact x à x + 1.",
            "# Chaque carré prend la moyenne géométrique des survies des deux",
            "# parallélogrammes qui l'encadrent :",
            "#     1 - q(x) = racine de (1 - q'(x)) (1 - q'(x + 1)),",
            "# et 120 ans garde le sien. La table convertie retrouve à moins de",
            "# 0,05 an les espérances à 60 et 65 ans que l'INSEE publie, ce que le",
            "# récupérateur contrôle à chaque exécution. À 0 an, la conversion",
            "# ignore que les décès de la première année tombent dans ses premières",
            "# semaines : aucun calcul du modèle ne part de la naissance.",
            "#",
            "# fiabilite: projetee — une projection du producteur, qui vaut estimee",
            "# dans le modèle.",
            "#",
            "# Champ : France.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    *(Certification(
        nom=f"quotients_mortalite_projetes_{hypothese}",
        chemin=REFERENCE / "mortalite" / f"quotients_projetes_{hypothese}.csv",
        cles=("annee", "sexe", "age"),
        colonne="qx",
        source=source_quotients_projetes_variante(hypothese),
        origine=f"INSEE, projections de population 2026, quotients de "
                f"l'hypothèse d'espérance de vie {hypothese} convertis à l'âge exact",
        decimales=6,
        tolerance=5e-7,
        niveau="projetee",
        entete=(
            f"# Quotients de mortalité par âge — années projetées, France, "
            f"espérance de vie {hypothese}",
            "# source_id: insee_projections_mortalite",
            "# unite: probabilité de décès entre deux âges exacts, entre 0 et 1",
            "#",
            f"# L'hypothèse d'espérance de vie {hypothese} des projections de",
            "# population 2026 de l'INSEE, de 2026 à 2125 et de 0 à 120 ans :",
            "# l'espérance de vie à la naissance y est, en 2070, de trois ans "
            + ("sous" if hypothese == "basse" else "au-dessus de"),
            "# celle de l'hypothèse centrale (Insee Première n° 2108). Le modèle",
            "# lit ce fichier à la place de quotients_projetes.csv quand",
            f"# Parametres.hypothese_esperance_vie vaut « {hypothese} » : toute la",
            "# mortalité d'une simulation, son diviseur d'abord (action 138,",
            "# étape 7), la page Coût aussi. Au-delà de 2125, les",
            "# quotients de 2125 ; en 2025, sous toute hypothèse, l'observé.",
            "#",
            "# CONVERTIS, NON RECOPIÉS, comme ceux de l'hypothèse centrale (voir",
            "# l'en-tête de quotients_projetes.csv). La table convertie retrouve à",
            "# moins de 0,05 an les espérances à 60 et 65 ans que l'INSEE publie",
            "# sous la même feuille (esperances_vie_variantes.csv), ce que le",
            "# récupérateur contrôle à chaque exécution.",
            "#",
            "# fiabilite: projetee — une projection du producteur, qui vaut estimee",
            "# dans le modèle.",
            "#",
            "# Champ : France.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ) for hypothese in ("basse", "haute")),
    Certification(
        nom="esperances_projetees_variantes",
        chemin=REFERENCE / "mortalite" / "esperances_vie_variantes.csv",
        cles=("hypothese", "annee", "sexe", "mesure"),
        colonne="valeur",
        source=source_esperances_projetees_variantes,
        origine="INSEE, projections de population 2026, espérances publiées "
                "sous les quotients des hypothèses d'espérance de vie basse et haute",
        decimales=2,
        tolerance=0.005,
        unite=" ans",
        niveau="projetee",
        entete=(
            "# Espérances de vie projetées, hypothèses d'espérance de vie basse et",
            "# haute, France",
            "# source_id: insee_projections_mortalite",
            "# unite: années",
            "# hypothese: basse | haute",
            "# sexe: H | F",
            "# mesure: e0 (à la naissance), e60 (à 60 ans), e65 (à 65 ans)",
            "#",
            "# Publiées par l'INSEE sous chaque table de quotients des hypothèses",
            "# basse et haute de ses projections de population 2026, de 2026 à",
            "# 2125, arrondies au centième. L'hypothèse centrale est dans",
            "# esperances_vie.csv. Aucun calcul ne les lit : elles contrôlent les",
            "# tables quotients_projetes_basse.csv et quotients_projetes_haute.csv,",
            "# à 0,05 an près à 60 et 65 ans (le récupérateur et",
            "# tests/test_donnees.py).",
            "#",
            "# fiabilite: projetee — une projection du producteur, qui vaut estimee",
            "# dans le modèle.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    Certification(
        nom="quotients_mortalite_anciens",
        chemin=REFERENCE / "mortalite" / "quotients_periode.csv",
        cles=("annee", "sexe", "age"),
        colonne="qx",
        source=source_quotients_anciens,
        origine="INED, tables de Vallin et Meslé, quotients du moment par âge",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="quotients_mortalite",
        chemin=REFERENCE / "mortalite" / "quotients_periode.csv",
        cles=("annee", "sexe", "age"),
        colonne="qx",
        source=source_quotients,
        origine="Eurostat, décès par année de naissance et population au 1er "
                "janvier, quotients par génération convertis à l'âge exact",
        decimales=6,
        tolerance=5e-7,
        entete=(
            "# Quotients de mortalité par âge — tables du moment, France",
            "# source_id: eurostat_deces_generation",
            "# unite: probabilité de décès entre deux âges exacts, entre 0 et 1",
            "#",
            "# Ce fichier PRIME sur la calibration paramétrique : dès qu'un couple",
            "# (année, sexe, âge) y figure, le moteur l'utilise tel quel et n'appelle",
            "# pas la loi de Gompertz-Makeham. Au-delà de 98 ans, le dernier âge",
            "# dont les décès et les populations d'Eurostat tirent un carré, et hors",
            "# des années couvertes, la loi paramétrique reprend la main : c'est un",
            "# raccord assumé, pas un oubli.",
            "#",
            "# CALCULÉS PAR GÉNÉRATION, comme l'INSEE, des décès par année de",
            "# naissance et des populations au 1er janvier, puis convertis à l'âge",
            "# exact comme les quotients projetés (scripts/fetch/eurostat_mortalite.py).",
            "#",
            "# Champ : France métropolitaine jusqu'en 1997, France entière ensuite.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    # -- contribution employeur des régimes publics --------------------------
    # Quatre séries dans un seul fichier, de trois niveaux différents : le taux
    # appelé par l'État depuis 2006 vient de son producteur et se certifie ; le
    # taux implicite d'avant 2006 est une reconstitution budgétaire transcrite
    # par un tiers ; la CNRACL et la SNCF sont des transcriptions de décrets et
    # d'arrêtés. Le fichier est créé par la première d'entre elles.
    Certification(
        nom="employeur_public_etat",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_etat_appele,
        origine="Service des retraites de l'État, fiche « Historique des taux "
                "de cotisations »",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_etat_implicite",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_etat_implicite,
        origine="OpenFisca-France, taux implicite du jaune « pensions » du PLF 2011",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        gabarit={"nature": "implicite"},
    ),
    Certification(
        nom="employeur_public_texte",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_public_texte,
        origine="Décret n° 2025-86 du 30 janvier 2025 (montée en charge CNRACL)",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
        gabarit={"nature": "appelee"},
        # Elle ne comble que ce qu'aucune autre source ne porte : depuis que le
        # décret est lu dans la base LEGI, la saisie n'a plus rien à ajouter.
        complementaire=True,
    ),
    Certification(
        nom="employeur_public_cnracl_journal_officiel",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_cnracl_jo,
        origine="DILA, base LEGI, décret n° 91-613 du 28 juin 1991, article 5 II, "
                "et décret n° 47-1846 du 19 septembre 1947, article 3",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_cnracl",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_cnracl,
        origine="OpenFisca-France, décrets CNRACL et barèmes de la Caisse des dépôts",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        gabarit={"nature": "appelee"},
            # Elle s'efface devant le texte ET devant le gestionnaire : depuis
        # que le tableau de la CNRACL est lu, il ne lui reste rien à combler.
        complementaire=True,
),
    # Le tableau du GESTIONNAIRE, qui relève les quarante années qu'OpenFisca
    # ne pouvait que transcrire. Elle vient après la ligne ci-dessus : les deux
    # couvrent les mêmes années, et c'est la dernière qui écrit le niveau.
    Certification(
        nom="employeur_public_cnracl_gestionnaire",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_cnracl_gestionnaire,
        origine="CNRACL, documentation juridique, « Cotisations — historique "
                "des taux applicables »",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_sncf",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_sncf,
        origine="OpenFisca-France, arrêtés annuels fixant les composantes T1 et T2",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        gabarit={"nature": "appelee"},
    ),
    # Comme pour la CNRACL : la transcription s'efface devant les années que
    # les textes portent, pour que le journal de certification dise ce que le
    # fichier contient et non ce qu'il aurait contenu.
    Certification(
        nom="employeur_public_sncf_textes",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_sncf_textes,
        origine="DILA, arrêtés annuels du taux T1 (base JORF) et décret "
                "n° 2007-1056 du 28 juin 2007, article 2 IV (base LEGI)",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    # -- les six régimes que le Journal officiel portait sans qu'on l'ait lu --
    # Ils étaient rangés ensemble sous la ligne « rien / tout » de limites.md,
    # et leur part patronale était celle d'un salarié du privé. Deux formes de
    # texte les portent : l'arrêté annuel, pour les deux régimes adossés au
    # régime général en 2005-2006, et la version datée d'un article, pour les
    # quatre autres. Voir scripts/fetch/dila_legi_contribution_employeur.py.
    Certification(
        nom="employeur_public_ratp",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_ratp,
        origine="DILA, arrêtés annuels pris pour l'article 2 du décret "
                "n° 2005-1637 du 26 décembre 2005",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_ieg",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_ieg,
        origine="DILA, arrêtés annuels pris pour l'article 3 du décret "
                "n° 2005-278 du 24 mars 2005",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_sncf_avant_2007",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_sncf_avant_2007,
        origine="DILA, base LEGI, décret n° 91-613 du 28 juin 1991, article 8 II",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_mines",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_mines,
        origine="DILA, base LEGI, décret n° 46-2769 du 27 novembre 1946, "
                "articles 52 puis 90",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_opera",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_opera,
        origine="DILA, base LEGI, décret n° 91-613 du 28 juin 1991, article 6 II",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    Certification(
        nom="employeur_public_comedie_francaise",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_comedie_francaise,
        origine="DILA, base LEGI, décret n° 91-613 du 28 juin 1991, article 7 II",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    # -- les chemins de fer secondaires, tirés de la fiche de leur cotisation --
    # Les textes de financement de la caisse autonome mutuelle, lus au Journal
    # officiel et dans LEGI version par version (action 191).
    Certification(
        nom="employeur_public_chemins_fer_secondaires_avant_1955",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_chemins_fer_secondaires_avant_1955,
        origine="fiche cotisation_chemins_fer_secondaires : loi du 22 juillet 1922, "
                "article 7, loi du 18 novembre 1942, article 6, ordonnance du "
                "29 novembre 1944, article 8 (l'État « au moins » 1 %)",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
        niveau="haute",
    ),
    Certification(
        nom="employeur_public_chemins_fer_secondaires",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_chemins_fer_secondaires,
        origine="fiche cotisation_chemins_fer_secondaires : décret n° 54-953, loi "
                "n° 55-359, article 49, décrets n° 70-685, n° 74-171, n° 77-171 et "
                "n° 91-227, n° 91-613, article 12",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    # -- le FSPOEIE, sorti de la ligne « rien / tout » de limites.md ----------
    # Le jaune pensions du PLF 2027 en publie la série depuis 2000, dans le
    # tableau qui donne aussi celles de l'État et de la CNRACL (action 159,
    # étape 3).
    Certification(
        nom="employeur_public_fspoeie",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_fspoeie,
        origine="Direction du budget, jaune pensions annexé au PLF 2027, "
                "tableau 14 (taux de contribution employeur)",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    # Avant 2000, les décrets qui fixent le taux, que le texte du jaune date
    # sans leur jour (action 159, étape 3).
    Certification(
        nom="employeur_public_fspoeie_avant_2000",
        chemin=REFERENCE / "legislation" / "contribution_employeur_public.csv",
        cles=("annee", "regime"),
        colonne="taux",
        source=source_employeur_fspoeie_avant_2000,
        origine="DILA, base LEGI, décret n° 65-836 du 24 septembre 1965, "
                "article 28 IV, puis décrets n° 91-239 du 1er mars 1991, "
                "article 3, et n° 98-1169 du 21 décembre 1998, article 1er",
        decimales=6,
        tolerance=5e-7,
        gabarit={"nature": "appelee"},
    ),
    # -- l'État pour ses militaires : un second taux au 1° de l'article L. 61 --
    # Un fichier à part, parce que ce n'est pas un régime de plus : c'est le
    # même, pour une autre population, et la table des régimes publics compte
    # ses régimes.
    Certification(
        nom="employeur_public_etat_militaires",
        chemin=REFERENCE / "legislation" / "contribution_employeur_militaires.csv",
        cles=("annee",),
        colonne="taux",
        source=source_employeur_etat_militaires,
        origine="DILA, base LEGI, décrets fixant le taux de la contribution "
                "employeur de l'État pour les personnels militaires (n° 2006-23 "
                "à n° 2012-1507)",
        decimales=6,
        tolerance=5e-7,
        entete=(
            "# Contribution EMPLOYEUR de l'État pour ses MILITAIRES, par année",
            "# source_id: dila_legi_contribution_employeur",
            "# unite: fraction de l'assiette de la retenue pour pension (solde",
            "#        indiciaire brut ; les primes en sont exclues)",
            "#",
            "# Le 1° de l'article L. 61 du code des pensions civiles et militaires de",
            "# retraite fixe DEUX taux de contribution à la charge de l'État : l'un pour",
            "# les personnels civils — la ligne `fonction_publique_etat` de",
            "# contribution_employeur_public.csv —, l'autre pour les personnels",
            "# militaires, ici. Celui des militaires est plus du double : 100 % en 2006,",
            "# 126,07 % depuis 2013, quand le civil passait de 49,90 % à 74,28 %, puis",
            "# à 82,28 % en 2026. Comme lui, c'est un taux d'ÉQUILIBRE : il paie toutes",
            "# les pensions militaires de l'année, départs anticipés compris.",
            "#",
            "# D'OÙ VIENNENT CES TAUX. Des décrets qui les fixent, lus dans la base LEGI",
            "# par scripts/fetch/dila_legi_contribution_employeur.py : n° 2006-23,",
            "# 2006-1798, 2008-53, 2008-1534, 2010-53, 2011-11 et 2011-2037, puis",
            "# l'article 1er du décret n° 2012-1507 du 27 décembre 2012 dans ses trois",
            "# rédactions — les décrets n° 2025-61 et n° 2025-1341, qui ont relevé le",
            "# taux civil, n'ont pas touché celui des militaires. Chaque taux est daté",
            "# par l'entrée en vigueur que son décret écrit, le 1er janvier de l'année.",
            "#",
            "# DEUX SOURCES SE TROMPENT D'UNE ANNÉE, ET LE DÉCRET TRANCHE. La fiche",
            "# « Historique des taux de cotisations » du Service des retraites de",
            "# l'État porte 106,83 % pour 2010, là où le décret n° 2010-53 fixe",
            "# 108,63 % : deux chiffres intervertis. Les données du graphique n° 23 de",
            "# la Cour des comptes (22 septembre 2026) portent 101,5 % pour 2007, là où",
            "# le décret n° 2006-1798 fixe 101,05 %. OpenFisca-France transcrit les",
            "# deux années comme le décret.",
            "#",
            "# AVANT 2006, RIEN. L'État ne versait aucune contribution : les pensions",
            "# étaient payées sur crédits budgétaires. Le taux implicite que l'annexe",
            "# « pensions » au projet de loi de finances pour 2011 a reconstitué pour",
            "# 1995-2005 est un seul taux pour l'État, et le modèle le prête au",
            "# militaire comme au civil.",
            "#",
            "# Fichier écrit par scripts/verifier_donnees.py --appliquer : ne pas",
            "# modifier à la main.",
        ),
    ),
    Certification(
        nom="taux_cotisation_avant_1967",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_avant_1967,
        origine="COR d'après la Cnav, taux des assurances sociales 1945-1967 ; "
                "part vieillesse conventionnelle de 8,5/21",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    Certification(
        nom="salaires_forfaitaires_marins",
        chemin=REFERENCE / "regimes" / "salaires_forfaitaires.csv",
        cles=("regime", "annee", "categorie"),
        colonne="montant_annuel",
        source=source_salaires_forfaitaires_marins,
        origine="DILA, base JORF, décrets et arrêtés portant majoration des "
                "salaires forfaitaires des marins ; ceux de 1948 à 2007, du "
                "Journal officiel imprimé puis électronique, par leurs "
                "transcriptions",
        decimales=2,
        tolerance=0.005,
        unite=" €",
        entete=ENTETE_SALAIRES_FORFAITAIRES,
    ),
    # Les montants des marins dont la chaîne des textes laisse un doute, sur le
    # même fichier : un texte non lu qui peut avoir changé la grille avant le
    # 1er juillet (`haute`), un montant même incertain (`moyenne`). Le
    # récupérateur dit lesquels et pourquoi (`NIVEAUX`).
    Certification(
        nom="salaires_forfaitaires_marins_haute",
        chemin=REFERENCE / "regimes" / "salaires_forfaitaires.csv",
        cles=("regime", "annee", "categorie"),
        colonne="montant_annuel",
        source=source_salaires_forfaitaires_marins_haute,
        origine="DILA, Journal officiel imprimé, décrets et arrêtés portant "
                "majoration des salaires forfaitaires des marins, par leurs "
                "transcriptions ; un texte suivant, non lu, peut avoir changé "
                "la grille avant le 1er juillet",
        decimales=2,
        tolerance=0.005,
        unite=" €",
        niveau="haute",
        entete=ENTETE_SALAIRES_FORFAITAIRES,
    ),
    Certification(
        nom="salaires_forfaitaires_marins_moyenne",
        chemin=REFERENCE / "regimes" / "salaires_forfaitaires.csv",
        cles=("regime", "annee", "categorie"),
        colonne="montant_annuel",
        source=source_salaires_forfaitaires_marins_moyenne,
        origine="DILA, Journal officiel imprimé, décret n° 48-1709 et "
                "arrêté du 23 décembre 1982, par leurs transcriptions ; le "
                "montant même reste en doute",
        decimales=2,
        tolerance=0.005,
        unite=" €",
        niveau="moyenne",
        entete=ENTETE_SALAIRES_FORFAITAIRES,
    ),
    # La lecture du Journal officiel PASSE EN PREMIER : les deux sources qui
    # suivent ne touchent qu'aux lignes qu'elle ne couvre pas, l'une parce
    # qu'une transcription tierce ne décertifie pas, l'autre parce qu'elle
    # recopie la série du régime général telle que celle-ci vient d'être écrite.
    Certification(
        nom="taux_cotisation_journal_officiel",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_jorf,
        origine="DILA, base LEGI, code de la sécurité sociale D. 242-4 et "
                "décret n° 81-1013 ; code rural D. 741-35 et décret n° 50-444",
        decimales=6,
        tolerance=5e-7,
    ),
    # Le barème propre des artisans et des commerçants au régime général,
    # depuis 2018 : deux mesures à part, que seuls lisent la fiche de paie et
    # le compte d'un assuré sans employeur.
    Certification(
        nom="taux_cotisation_non_salaries",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_non_salaries,
        origine="DILA, base LEGI, code de la sécurité sociale D. 633-3",
        decimales=6,
        tolerance=5e-7,
    ),
    # Le taux propre de l'indépendant de Mayotte, depuis 2019 : les deux mêmes
    # mesures, à la caisse de Mayotte (action 177).
    Certification(
        nom="taux_cotisation_mayotte",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_mayotte,
        origine="DILA, base LEGI, décret n° 2011-2085 du 30 décembre 2011, article 4-2",
        decimales=6,
        tolerance=5e-7,
    ),
    # De 2012 à 2018, présumé : la somme des deux parts de l'article 4, lue,
    # attribuée à l'indépendant faute d'un texte qui le nomme (action 177).
    Certification(
        nom="taux_cotisation_mayotte_presume",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_mayotte_presume,
        origine="DILA, base LEGI, décret n° 2011-2085 du 30 décembre 2011, article 4 ; "
                "attribution à l'indépendant présumée",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    # Le salarié de Mayotte et son employeur, à leurs taux (4 décembre 2026) :
    # l'article 4 du décret n° 2011-2085 depuis 2012, l'article 21 du décret
    # n° 2003-589 de 2003 à 2011, sa notice en 2002, une présomption avant.
    Certification(
        nom="taux_cotisation_mayotte_salaries",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_mayotte_salaries,
        origine="DILA, base LEGI, décret n° 2011-2085 du 30 décembre 2011, article 4",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="taux_cotisation_mayotte_decret_2003",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_mayotte_decret_2003,
        origine="DILA, base LEGI, décret n° 2003-589 du 1er juillet 2003, article 21",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="taux_cotisation_mayotte_notice",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_mayotte_notice,
        origine="DILA, base JORF, notice du décret n° 2003-589 (JORFTEXT000000240389)",
        decimales=6,
        tolerance=5e-7,
        niveau="moyenne",
    ),
    Certification(
        nom="taux_cotisation_mayotte_montee",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_mayotte_montee,
        origine="présomption : le taux de 2002, de 1987 à 2001 (arrêtés préfectoraux non lus)",
        decimales=6,
        tolerance=5e-7,
        niveau="estimee",
    ),
    Certification(
        nom="taux_cotisation_annuels",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_annuels,
        origine="OpenFisca-France, barèmes datés de la cotisation vieillesse "
                "(cnav, artisans, commerçants, indépendants)",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
        entete=(
            "# Taux de cotisation vieillesse ANNÉE PAR ANNÉE, régime par régime",
            "# source_id: dila_legi_taux_cotisation",
            "#",
            "# Les fiches de data/reference/regimes/ portent un taux par période",
            "# législative — une moyenne de dix à vingt-sept ans, écrite comme telle",
            "# dans leurs notes. Le droit a changé ce taux presque chaque année, et",
            "# c'est lui qui alimente le compte notionnel. Le chargeur des fiches",
            "# (CatalogueRegimes) découpe donc chaque période `plafonnee` de ces",
            "# régimes selon cette table, année par année ; la moyenne de la fiche",
            "# ne sert plus qu'aux années que la table ne couvre pas.",
            "#",
            "# mesure :",
            "#   taux_plafonne              : salarié + employeur, sous plafond",
            "#   part_salariale             : fraction du précédent supportée par le salarié",
            "#   taux_deplafonne            : salarié + employeur, sur la totalité du salaire",
            "#   part_salariale_deplafonnee : fraction du précédent supportée par le salarié",
            "#",
            "# Les non-salariés (cancava, organic, rsi) n'ont que les taux : ils",
            "# paient tout, et la fiche le sait (part_salariale : 1).",
            "#",
            "# Les articles qui fixent le taux sont lus par",
            "# scripts/fetch/dila_legi_taux_cotisation.py et versés `certifiee` ;",
            "# data/brut/openfisca_cotisations.json ne comble que le reste, au",
            "# niveau `haute` — OpenFisca transcrit les décrets sans en être le",
            "# producteur. Les cultes portent la série du régime général, faute",
            "# d'un barème propre ; Mayotte et Saint-Pierre-et-Miquelon, leurs",
            "# taux propres (legislation/taux_cotisation_mayotte.csv,",
            "# legislation/taux_cotisation_saint_pierre_et_miquelon.csv).",
            "#",
            "# Écrit par scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    # Saint-Pierre-et-Miquelon, à ses taux propres (correction n° 11 des JO) :
    # lus dans leur article, ou dans l'analyse que le Journal officiel donne
    # de l'arrêté de 1989.
    Certification(
        nom="taux_cotisation_saint_pierre_et_miquelon",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_saint_pierre_et_miquelon,
        origine="DILA, bases JORF et LEGI, arrêté du 12 septembre 1983 art. 6 (rédaction "
                "de 1984), arrêté du 29 janvier 1996, décret n° 89-110 art. 38-3, "
                "décret n° 2017-1000 art. 6-2, loi n° 87-563 art. 4",
        decimales=6,
        tolerance=5e-7,
    ),
    Certification(
        nom="taux_cotisation_saint_pierre_et_miquelon_analyse",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_saint_pierre_et_miquelon_analyse,
        origine="DILA, base JORF, analyse de l'arrêté du 11 juillet 1989 "
                "(Saint-Pierre-et-Miquelon)",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
    ),
    Certification(
        nom="taux_cotisation_alignes",
        chemin=REFERENCE / "regimes" / "taux_cotisation_annuels.csv",
        cles=("regime", "annee", "mesure"),
        colonne="valeur",
        source=source_taux_cotisation_alignes,
        origine="la série du régime général du dépôt, que les cultes "
                "portent faute d'un barème propre",
        decimales=6,
        tolerance=5e-7,
        niveau="haute",
    ),
    Certification(
        nom="bonifications_jaune_effectifs",
        chemin=REFERENCE / "legislation" / "bonifications_jaune.csv",
        cles=("tableau", "ligne", "population", "mesure"),
        colonne="valeur",
        source=source_jaune_effectifs,
        origine="Direction du budget, jaune pensions annexé au PLF 2027 (données "
                "du Service des retraites de l'État, de la CNRACL et du FSPOEIE), "
                "tableaux A-7, 50, B-1 et B-22",
        decimales=0,
        tolerance=0.5,
        entete=(
            "# Les bonifications de service, dénombrées par celui qui les paie",
            "# source_id: sre_jaune_pensions_2027",
            "#",
            "# Le « Rapport sur les pensions de retraite de la fonction publique »,",
            "# annexe au projet de loi de finances (le jaune budgétaire), est le seul",
            "# document public qui dénombre les bonifications de service. Quatre de",
            "# ses tableaux sont ici, à plat, lus dans le PDF par",
            "# scripts/fetch/sre_jaune_pensions.py :",
            "#",
            "# tableau A-7  : pensions EN PAIEMENT fin 2025 (un stock). ligne = la",
            "#                bonification ; mesure = beneficiaires (nombre de pensions",
            "#                qui en portent une) ou duree_trimestres (durée moyenne",
            "#                chez ces seuls bénéficiaires). La ligne `ensemble` porte",
            "#                l'effectif de droit direct du régime (mesure effectif).",
            "#                Le document confond bénéfices de campagne et cinquième",
            "#                (ligne campagne_ou_cinquieme) ; hors_l12 sont les",
            "#                bonifications hors article L. 12 du CPCMR — police,",
            "#                surveillants, douanes, contrôleurs aériens.",
            "# tableau 50   : FLUX des liquidants de 2025. ligne = la bonification, ou",
            "#                ensemble ; mesure = proportion (part des liquidants qui",
            "#                en bénéficient, en fraction), gain_trimestres (gain",
            "#                moyen en durée d'assurance) ou gain_mensuel_eur (gain",
            "#                sur le montant mensuel de la pension, en euros — la",
            "#                seule valorisation publiée de ces dispositifs).",
            "#                L'encart qui le porte ne date pas son flux : c'est",
            "#                celui de 2025, que le tableau B-22 dénombre et où",
            "#                chaque part se retrouve, sauf une.",
            "#                LA CASE (enfant, fpe_civils, proportion) EST FAUSSE",
            "#                DANS LE DOCUMENT : 4,0 %, quand l'ensemble est à",
            "#                56,7 % et que le B-22 compte 20 736 bénéficiaires",
            "#                sur 47 104 pensions, 44,0 %. Elle reste ici telle",
            "#                qu'il l'imprime ; aucune fiche ne la cite.",
            "# tableau B-1  : pensions de droit direct entrées en paiement en 2025 ;",
            "#                seules les lignes complètes du document sont ici,",
            "#                mesure departs.",
            "# tableau B-22 : le flux de 2025 du tableau 50, dénombré. ligne = la",
            "#                bonification, celles du tableau 50 ; mesure =",
            "#                beneficiaires ou duree_trimestres (durée moyenne chez",
            "#                ces seuls bénéficiaires). La ligne `ensemble` porte",
            "#                l'effectif des pensions entrées en paiement (mesure",
            "#                effectif), celui du B-1.",
            "#",
            "# population : fpe_civils_hors_poste_orange, fpe_civils, fpe_militaires,",
            "#              fpt, fph (A-7, B-22) ; fpe_civils, fpe_militaires, fpt,",
            "#              fph (50) ; plus fpe_total, ouvriers_etat, cnracl_total (B-1).",
            "#",
            "# fiabilite :",
            "#   certifiee : lu dans le document du producteur et recontrôlé par",
            "#               scripts/verifier_donnees.py. Le document ne se télécharge",
            "#               pas depuis une session (budget.gouv.fr refuse) : son",
            "#               miroir est dans data/sources.yaml, avec son empreinte,",
            "#               et scripts/fetch/source_locale.py --recuperer le lit.",
            "#",
            "# Les fiches de avantages_non_contributifs.yaml renvoient ici par leur",
            "# champ `denombrement` ; un test exige que chaque chiffre qu'elles citent",
            "# du jaune soit une valeur de ce fichier.",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="bonifications_jaune_taux",
        chemin=REFERENCE / "legislation" / "bonifications_jaune.csv",
        cles=("tableau", "ligne", "population", "mesure"),
        colonne="valeur",
        source=source_jaune_taux,
        origine="Direction du budget, jaune pensions annexé au PLF 2027, "
                "tableaux A-7, 50 et B-22 (durées et proportions)",
        decimales=3,
        tolerance=5e-4,
    ),
    Certification(
        nom="caracteristiques_fonction_publique",
        chemin=REFERENCE / "macro" / "caracteristiques_fonction_publique.csv",
        cles=("tableau", "population", "champ", "modalite", "indicateur"),
        colonne="valeur",
        source=source_jaune_referents,
        origine="Direction du budget, jaune pensions annexé au PLF 2027 (données "
                "du Service des retraites de l'État, de la CNRACL et du FSPOEIE), "
                "tableaux A-1 à A-6, A-8, B-1 à B-21 et 60 à 108",
        # Chaque indicateur a son unité — effectifs, années, trimestres,
        # fractions, euros — : le fichier écrit chaque valeur au plus court,
        # telle que le document l'imprime.
        decimales=None,
        tolerance=5e-7,
        entete=(
            "# Les pensions de la fonction publique, stock et flux, dites par ceux qui les paient",
            "# source_id: sre_jaune_pensions_2027",
            "#",
            "# Le « Rapport sur les pensions de retraite de la fonction publique »,",
            "# annexe au projet de loi de finances pour 2027 (le jaune budgétaire),",
            "# publie les caractéristiques des pensions que servent le Service des",
            "# retraites de l'État, la CNRACL et le FSPOEIE. Les tableaux de ses",
            "# annexes A et B, et ceux du corps du rapport qui les prolongent, sont",
            "# ici, à plat, lus case par case dans le PDF par",
            "# scripts/fetch/sre_jaune_referents.py ; le B-22, les bonifications du",
            "# flux, va à legislation/bonifications_jaune.csv, avec le tableau 50.",
            "#",
            "# Clé : tableau, population, champ, modalite, indicateur. Le champ dit",
            "# la part du régime (droit direct ou dérivé, motif de départ,",
            "# catégorie, administration) ; la modalité, la case d'une répartition",
            "# (année, âge, tranche d'âge, sexe, catégorie hiérarchique, grade),",
            "# ensemble sinon.",
            "#",
            "# LE STOCK, les pensions EN PAIEMENT au 31 décembre :",
            "# tableau A-1    : en 2025 ; champ = droit_direct ou droit_derive.",
            "# tableau A-2    : en 2025, par tranche d'âge (modalite moins_de_35,",
            "#                  35-39, ..., 90-94, plus_de_94).",
            "# tableau A-3    : les effectifs de 2016 à 2025 (modalite = l'année ;",
            "#                  2019-2025 porte l'évolution sur la période,",
            "#                  indicateurs evolution et evolution_annuelle).",
            "# tableau A-4    : la pension moyenne de 2016 à 2025 (2020-2025,",
            "#                  l'évolution).",
            "# tableau A-5    : la pension moyenne de 2024 et de 2025, par sexe.",
            "# tableau A-6    : la part au minimum garanti, de 2010 à 2025.",
            "# tableau A-8    : les déciles de la pension en 2025, par sexe",
            "#                  (modalite ensemble, hommes, femmes).",
            "#",
            "# LE FLUX, les pensions entrées en paiement :",
            "# tableau B-1    : en 2025 ; champ = ensemble, ou, pour une ligne",
            "#                  d'effectifs, son motif de départ : invalidite,",
            "#                  carriere_longue, motifs_familiaux, categorie_active.",
            "# tableau B-2    : le même, par sexe (modalite hommes, femmes).",
            "# tableau B-3    : à l'État, par motif de départ : champ = anciennete",
            "#                  (carrières longues comprises), motifs_familiaux,",
            "#                  invalidite ; categorie_active, ceux des départs",
            "#                  pour ancienneté qui en bénéficient.",
            "# tableau B-3bis : le même, à la CNRACL.",
            "# tableau B-4    : les départs pour ancienneté des civils de l'État, par",
            "#                  catégorie : champ = sedentaire (hors carrières",
            "#                  longues), active_57, active_52, carriere_longue ; et",
            "#                  tous les départs des militaires, par armée",
            "#                  (population militaires_terre_mer_air,",
            "#                  militaires_gendarmerie) et par grade (champ",
            "#                  non_officiers, officiers).",
            "# tableau B-5    : les départs pour ancienneté de la CNRACL, par",
            "#                  catégorie : champ = sedentaire, active, carriere_longue.",
            "# tableaux B-6 à B-9 : en 2025, par âge à la mise en paiement (modalite",
            "#                  = l'âge ; moins_de_40 et plus_de_65 aux bornes, 30",
            "#                  et 58 pour les militaires), champ = le motif de",
            "#                  départ : les civils de l'État (B-6), les militaires",
            "#                  par grade (B-7), la territoriale (B-8),",
            "#                  l'hospitalière (B-9).",
            "# tableau B-10   : en 2025, par administration (champ), catégorie",
            "#                  hiérarchique (modalite a, b, c, indetermine) et sexe.",
            "# tableau B-11   : les pensions de réversion de 2025 (champ",
            "#                  droit_derive), l'ouvrant droit mort en activité ou",
            "#                  en retraite (modalite deces_en_activite,",
            "#                  deces_en_retraite).",
            "# tableau B-12   : les entrées en paiement de 2016 à 2025 (2020-2025,",
            "#                  l'évolution).",
            "# tableau B-13   : les décès de pensionnés en 2025, par sexe, et la",
            "#                  durée moyenne de perception de leur pension.",
            "# tableau B-14   : la pension, l'indice et le taux de liquidation du",
            "#                  flux, de 2016 à 2025 ; la valeur annuelle moyenne du",
            "#                  point (population fonction_publique).",
            "# tableau B-15   : la pension moyenne du flux de 2024 et de 2025.",
            "# tableaux B-16, B-17 : en 2025, par catégorie hiérarchique et sexe,",
            "#                  hors invalidité (champ hors_invalidite) puis pour",
            "#                  invalidité.",
            "# tableaux B-18, B-19 : les militaires, par grade et sexe, de même.",
            "# tableau B-20   : les déciles de la pension du flux de 2025, hors",
            "#                  invalidité, par sexe.",
            "# tableau B-21   : la part au minimum garanti du flux, de 2016 à 2025.",
            "#",
            "# LE CORPS DU RAPPORT (parties IV et V), ses tableaux :",
            "# tableau 60     : le nombre de pensionnés en 1990, 2000, 2015, 2024 et",
            "#                  2025, la part de chaque versant, la progression.",
            "# tableau 66     : les entrées en paiement de 2024 et de 2025.",
            "# tableaux 67, 68 : l'âge à la radiation des cadres et à la liquidation",
            "#                  en 2024 et 2025, puis, au 68, des sédentaires et des",
            "#                  actifs (champ sedentaire, active), en mois.",
            "# tableau 69     : l'âge de liquidation des civils de l'État, et des",
            "#                  salariés du régime général, de 1990 à 2025, en mois.",
            "# tableau 70     : les départs de 2025 par motif, hors militaires.",
            "# tableau 73     : la part des liquidants encore rémunérés l'année d'avant.",
            "# tableaux 75, 76 : la pension moyenne du stock et du flux en 2000, 2010",
            "#                  et 2025 ; indicateurs _de_2025, en euros de 2025.",
            "# tableau 78     : la pension des départs pour ancienneté en 2024.",
            "# tableau 79     : la durée validée du flux de 2025, en mois.",
            "# tableaux 80, 83 à 85 : le minimum garanti dans le flux de 2025 (champ",
            "#                  minimum_garanti, ou hors_minimum_garanti au 83).",
            "# tableau 86     : la décristallisation, son surcoût pour 2016",
            "#                  (modalite : ce qui est décristallisé).",
            "# tableaux 101, 102 : l'âge de première mise en paiement depuis 2005,",
            "#                  des civils partis pour ancienneté par sexe, et de la",
            "#                  CNRACL par type de départ.",
            "# tableaux 103 à 106 : la surcote et la décote depuis 2004, à l'État",
            "#                  puis à la CNRACL.",
            "# tableau 107    : le taux de liquidation des civils partis pour",
            "#                  ancienneté, hors minimum garanti, depuis 2004.",
            "# tableau 108    : la pension et le taux du flux de 2025 par catégorie",
            "#                  hiérarchique et par grade.",
            "#",
            "# population : fpe_civils_hors_poste_orange, fpe_civils (La Poste et",
            "#              Orange compris), fpe_militaires, fpe_total, ouvriers_etat",
            "#              (le FSPOEIE), fpt, fph, cnracl_total ; fpe_et_cnracl, les",
            "#              trois versants ; regime_general, le privé (tableau 69) ;",
            "#              au B-4, les armées.",
            "#",
            "# indicateur, et son unité :",
            "#   effectif, departs, entrees, deces, et leurs parts par sexe,",
            "#   effectif_orphelins, effectif_invalidite ...... nombre de pensions",
            "#   part_trois_versants, part_departs,",
            "#   part_departs_anciennete ..................... fraction",
            "#   part_hommes, part_femmes, part_decote, part_surcote, part_taux_plein,",
            "#   part_taux_80, part_minimum_garanti, part_majoration_enfants,",
            "#   part_remuneres_avant_liquidation ............. fraction (0.418 = 41,8 %)",
            "#   taux_liquidation, taux_liquidation_hors_decote_surcote, taux_decote,",
            "#   taux_surcote, taux_liquidation_normal, et avec surcote ou",
            "#   décote, evolution, evolution_annuelle ....... fraction",
            "#   age_moyen et par sexe, age_radiation,",
            "#   age_premiere_mise_en_paiement,",
            "#   duree_perception_ans ......................... années",
            "#   age_radiation_mois, age_liquidation_mois,",
            "#   services_mois, bonifications_mois,",
            "#   duree_validee_mois ........................... mois",
            "#   services_trimestres, bonifications_trimestres,",
            "#   duree_tous_regimes_trimestres ................ trimestres",
            "#   indice_liquidation ........................... indice majoré",
            "#   pension_principale_eur, pension_avec_accessoires_eur et par sexe,",
            "#   perte_decote_eur, gain_surcote_eur, majoration_enfants_eur,",
            "#   decile_1_eur à decile_9_eur, et les pensions",
            "#   avant et avec le minimum garanti ............. euros bruts par mois",
            "#   cout_decote_meur, cout_surcote_meur .......... millions d'euros",
            "#   surcout_annuel_eur ........................... euros par an",
            "#   valeur_point_annuelle_eur .................... euros par an",
            "#",
            "# Ce que le document dit de ses moyennes : le taux, la perte ou le",
            "# bénéfice de la décote et de la surcote se calculent sur leurs seuls",
            "# bénéficiaires, et la majoration pour enfants sur les siens ; à l'État,",
            "# le taux et l'indice de liquidation hors pensions portées au minimum",
            "# garanti. Une case « n.d. », « n.p. », « n.s. » ou un tiret n'est pas",
            "# une valeur : elle n'est pas ici.",
            "#",
            "# CE QUE LE DOCUMENT DIT CONTRE LUI-MÊME. Ses tableaux se recoupent —",
            "# les sexes font l'effectif, les régimes leur total, les âges, les",
            "# catégories et les grades leur ensemble, une moyenne est celle de ses",
            "# parts, et chaque case imprimée deux fois l'est à l'identique, à",
            "# l'arrondi près —, sauf en dix-sept points : les âges des B-8 et B-9",
            "# ne font que les neuf dixièmes de leurs totaux, les départs de la",
            "# CNRACL en catégorie active du B-2 dépassent d'un quart ceux du B-1,",
            "# les taux des catégories de la territoriale, au tableau 108, sont ceux",
            "# de l'hospitalière, et treize écarts sont plus petits. Chaque case",
            "# reste telle qu'il l'imprime ; scripts/fetch/sre_jaune_referents.py",
            "# les déclare une à une (INCOHERENCES_DU_DOCUMENT), et un test exige",
            "# que rien d'autre ne se contredise. La valeur « annuelle moyenne » du",
            "# point, au B-14, reste à 58,64 € en 2024 et en 2025, la moyenne de",
            "# 2023, quand il vaut 59,07 € depuis le 1er juillet 2023",
            "# (legislation/point_indice_fonction_publique.csv).",
            "#",
            "# fiabilite :",
            "#   certifiee : lu dans le document du producteur et recontrôlé par",
            "#               scripts/verifier_donnees.py. Le document ne se télécharge",
            "#               pas depuis une session (budget.gouv.fr refuse) : son",
            "#               miroir est dans data/sources.yaml, avec son empreinte,",
            "#               et scripts/fetch/source_locale.py --recuperer le lit.",
            "#",
            "# À QUOI CE FICHIER SERT : à confronter le modèle aux pensions réelles",
            "# de la fonction publique, sans qu'aucun calcul le lise",
            "# (memoire.HORS_DU_MODELE). tests/test_flux_fonction_publique.py met en",
            "# regard des départs de 2025 les trois cas types statutaires, chacun",
            "# parti en 2025 : le fonctionnaire sédentaire de l'État, l'agent de",
            "# catégorie active de la CNRACL, le militaire (action 159, étape 4).",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="indice_liquidation_fonction_publique",
        chemin=REFERENCE / "macro" / "indice_liquidation_fonction_publique.csv",
        cles=("annee", "caisse"),
        colonne="indice",
        source=source_indice_liquidation,
        origine="DGAFP, séries longues de l'édition 2021 (figure 5.3-2), puis jaune "
                "pensions annexé au PLF 2027 (tableau B-14)",
        decimales=1,
        tolerance=0.051,
        entete=(
            "# L'indice auquel se liquident les pensions de la fonction publique, chaque année",
            "# source_id: dgafp_series_longues, sre_jaune_pensions_2027",
            "# unite: indice majoré",
            "# fiabilite:",
            "#   certifiee (2000-2015) : DGAFP, séries longues, figure 5.3-2, lue par",
            "#             scripts/fetch/dgafp_series_longues.py ;",
            "#   certifiee (2016-2025) : jaune pensions annexé au PLF 2027, tableau",
            "#             B-14. Les deux documents se recoupent de 2016 à 2020, à",
            "#             l'arrondi près, à 1 % près chez les militaires.",
            "#",
            "# CE QUE C'EST",
            "# -------------",
            "# L'indice moyen des pensions de droit direct ENTRÉES EN PAIEMENT dans",
            "# l'année : le flux, et non les pensions en cours. Fois la valeur du",
            "# point (legislation/point_indice_fonction_publique.csv), c'est le",
            "# traitement sur lequel ces pensions se calculent. Les civils de l'État",
            "# comptent La Poste et Orange, la CNRACL ses deux versants.",
            "#",
            "# LES RUPTURES",
            "# -------------",
            "# 2013, l'État : l'indice ne compte plus les pensions portées au minimum",
            "# garanti (jaune, tableau 97, note 1, et tableau B-14, note 5). Le",
            "# modèle les y remet, par leur part de l'année",
            "# (part_minimum_garanti_fonction_publique.csv) et leur indice. Sans",
            "# cela, il croirait le traitement des militaires monté d'un dixième en",
            "# un an. La CNRACL compte toujours toutes ses pensions.",
            "# 2011 : les parents de trois enfants, partis en nombre avant la fin de",
            "# leur départ anticipé, tirent l'indice des civils de 612 à 599. Rien",
            "# ne le corrige : ce sont bien les pensions de l'année.",
            "# 2013, les militaires : les soldes de réserve entrent dans le champ.",
            "#",
            "# À QUOI CE FICHIER SERT : au traitement des cas types de fonctionnaires",
            "# de la page Coût, rapporté au salaire moyen, chaque année passée",
            "# (DonneesMacro.traitement_indiciaire_relatif ; action 197).",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="part_minimum_garanti_fonction_publique",
        chemin=REFERENCE / "macro" / "part_minimum_garanti_fonction_publique.csv",
        cles=("annee", "caisse"),
        colonne="part",
        source=source_part_minimum_garanti,
        origine="Direction du budget, jaune pensions annexé au PLF 2027, tableau B-21",
        decimales=3,
        tolerance=0.00051,
        entete=(
            "# La part des nouvelles pensions de l'État portées au minimum garanti, chaque année",
            "# source_id: sre_jaune_pensions_2027, sre_jaune_pensions",
            "# unite: fraction (0.056 = 5,6 %)",
            "# fiabilite:",
            "#   certifiee (2016-2025) : jaune pensions annexé au PLF 2027, tableau",
            "#             B-21, recontrôlé par scripts/verifier_donnees.py ;",
            "#   haute (2013-2015) : le même tableau, à l'édition annexée au PLF 2026",
            "#             (page 261), recopié ; la suivante commence en 2016.",
            "#",
            "# Les pensions de droit direct entrées en paiement dans l'année. L'indice",
            "# que l'État publie (indice_liquidation_fonction_publique.csv) les laisse",
            "# de côté depuis 2013 : cette part les y remet.",
            "#",
            "# Ne pas modifier les années certifiées à la main : elles seraient",
            "# écrasées au prochain scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="credits_ministeres",
        chemin=REFERENCE / "macro" / "credits_ministeres.csv",
        cles=("annee", "ministere", "part"),
        colonne="valeur",
        source=source_jaune_ministeres,
        origine="Direction du budget, jaune pensions annexé au PLF 2027, figure 3B "
                "(décomposition des crédits budgétaires des ministères), lue sur ses tracés",
        # Six décimales, celles du lecteur : la page arrondit au dixième de
        # point, et un premier arrondi au dix-millième faisait d'une part de
        # 1,048 point une de 1,05, qu'elle montrait à 1,1.
        decimales=6,
        tolerance=5e-7,
        entete=(
            "# Ce que chaque ministère verse au compte « Pensions », en part de ses crédits",
            "# source_id: sre_jaune_pensions_2027",
            "#",
            "# Le « Rapport sur les pensions de retraite de la fonction publique »,",
            "# annexe au projet de loi de finances pour 2027 (le jaune budgétaire),",
            "# décompose, page 24, les crédits que le PLF ouvre à dix-sept ministères",
            "# (figure 3B), sans en imprimer une valeur : ses barres sont des tracés,",
            "# lus par scripts/fetch/sre_jaune_ministeres.py, et chaque part est la",
            "# longueur de son rectangle rapportée à l'axe, que ses graduations",
            "# donnent. Le producteur pose ses points sur une grille de 0,12 point :",
            "# chaque valeur se lit à 0,0005 près, et une part de 0,000476, un pas,",
            "# n'a que l'épaisseur minimale du tracé, sous le dixième de point.",
            "#",
            "# Clé : annee (celle des crédits, 2027), ministere, part. Les parts, en",
            "# fraction des crédits du ministère :",
            "#   t2_cas                 : la contribution employeur au CAS « Pensions »",
            "#                            sur les dépenses de personnel (titre 2) ;",
            "#   t3_cas                 : celle que les opérateurs de l'Enseignement",
            "#                            supérieur versent sur leurs crédits de",
            "#                            fonctionnement (titre 3), pour ce seul",
            "#                            ministère ;",
            "#   cotisations_salariales : la retenue des fonctionnaires, estimée sur",
            "#                            leur traitement indiciaire ;",
            "#   reste_personnel        : les autres dépenses de personnel ;",
            "#   reste_depenses         : les dépenses hors personnel.",
            "# La Santé et les Transports, qui ne versent pas de contribution, ne",
            "# sont pas sur la figure.",
            "#",
            "# CE QUE LE TEXTE IMPRIME S'Y RETROUVE, à l'arrondi près : les parts de",
            "# l'Éducation nationale et de l'Intérieur, en points et en milliards",
            "# (pages 7, 10, 11, 12 et 24), la Justice au bas de « entre 18 et 28 % »",
            "# (page 25), les deux derniers ministères sous 1 %. Deux points s'en",
            "# écartent, déclarés par le lecteur (INCOHERENCES_3B) : LA BARRE DE",
            "# L'ENSEIGNEMENT SUPÉRIEUR FAIT 119,1 % DE L'AXE, son reste des dépenses",
            "# comptant aussi les 19,1 points de son T3 CAS, et la borne basse de",
            "# « entre 20 % et 32 % », page 25, ajoute les parts arrondies de la",
            "# Justice, 18 et 2 %, quand la figure en trace 20,9. Chaque part reste",
            "# telle que la figure la trace.",
            "#",
            "# fiabilite :",
            "#   certifiee : lu dans le document du producteur et recontrôlé par",
            "#               scripts/verifier_donnees.py. Le document ne se télécharge",
            "#               pas depuis une session (budget.gouv.fr refuse) : son",
            "#               miroir est dans data/sources.yaml, avec son empreinte,",
            "#               et scripts/fetch/source_locale.py --recuperer le lit.",
            "#",
            "# À QUOI CE FICHIER SERT : à dire, sur la page Coût, ce que pèse dans le",
            "# budget de chaque ministère la contribution d'équilibre que l'État verse",
            "# aux retraites de ses fonctionnaires (action 159, étape 8). Aucun calcul",
            "# du modèle ne le lit (memoire.HORS_DU_MODELE).",
            "#",
            "# Ne pas modifier à la main : les valeurs seraient écrasées au prochain",
            "# scripts/verifier_donnees.py --appliquer.",
        ),
    ),
    Certification(
        nom="pap_regimes_subventionnes",
        chemin=REFERENCE / "regimes" / "pap_regimes_subventionnes.csv",
        cles=("annee", "regime", "poste"),
        colonne="valeur",
        source=source_pap_plf_2026,
        origine="Direction du budget, projets annuels de performances annexés au PLF 2026 "
                "(mission Régimes sociaux et de retraite, CAS Pensions), lus dans le PDF",
        # Chaque poste a son unité et ses décimales : le fichier les garde.
        decimales=None,
        tolerance=5e-3,
        # Le PAP transcrit les données des caisses ; une transcription tierce,
        # même lue par un script, ne monte pas au-dessus de `haute`.
        niveau="haute",
    ),
)


# ---------------------------------------------------------------------------
# Contrôles sans source : cohérence interne
# ---------------------------------------------------------------------------


def controle_coherence_interne() -> list[str]:
    """Vérifications qui ne dépendent d'aucune source externe."""
    messages: list[str] = []

    fichiers = {
        "ipc_annuel.csv": ("variation", -0.15, 0.70),
        "salaire_moyen.csv": ("variation_nominale", -0.15, 0.70),
        "masse_salariale.csv": ("variation_nominale", -0.15, 0.70),
        "pib_nominal.csv": ("variation_nominale", -0.15, 0.70),
        "productivite.csv": ("variation_reelle", -0.15, 0.20),
        "emploi_projete.csv": ("croissance_emploi", -0.03, 0.03),
    }
    for nom, (colonne, mini, maxi) in fichiers.items():
        lignes = charger_csv(REFERENCE / "macro" / nom)
        annees = [int(l["annee"]) for l in lignes]
        trous = set(range(min(annees), max(annees) + 1)) - set(annees)
        if trous:
            messages.append(f"TROU    {nom} : années manquantes {sorted(trous)}")
        for ligne in lignes:
            valeur = float(ligne[colonne])
            if not mini <= valeur <= maxi:
                messages.append(
                    f"SUSPECT {nom} {ligne['annee']} : {valeur:.3%} hors plage plausible"
                )
        certifiees = somme_ordonnee(1 for l in lignes if l["fiabilite"] == "certifiee")
        messages.append(
            f"OK      {nom} : {len(lignes)} années, {min(annees)}-{max(annees)}, "
            f"{certifiees} certifiées"
        )

    plafond = charger_csv(REFERENCE / "macro" / "plafond_securite_sociale.csv")
    precedent = None
    for ligne in plafond:
        valeur = float(ligne["pass_eur"])
        if precedent is not None and valeur < precedent:
            messages.append(
                f"SUSPECT plafond {ligne['annee']} : recul de {precedent:.0f} à {valeur:.0f} €"
            )
        precedent = valeur
    messages.append(f"OK      plafond : {len(plafond)} années")

    esperances = charger_csv(REFERENCE / "mortalite" / "esperances_vie.csv")
    par_mesure: dict[str, list[int]] = {}
    table: dict[tuple[int, str], dict[str, float]] = {}
    for ligne in esperances:
        annee, sexe = int(ligne["annee"]), ligne["sexe"]
        par_mesure.setdefault(ligne["mesure"], []).append(annee)
        table.setdefault((annee, sexe), {})[ligne["mesure"]] = float(ligne["valeur"])
    for mesure, annees in sorted(par_mesure.items()):
        certifiees = somme_ordonnee(1 for l in esperances
                         if l["mesure"] == mesure and l["fiabilite"] == "certifiee")
        messages.append(
            f"OK      esperances_vie {mesure} : {len(annees)} lignes, "
            f"{min(annees)}-{max(annees)}, {certifiees} certifiées"
        )

    # Le rapport e65/e60 est le seul contrôle qui détecte une valeur cohérente
    # prise isolément mais incompatible avec sa voisine : c'est lui qui pilote
    # la pente de la force de mortalité calibrée.
    for (annee, sexe), valeurs in sorted(table.items()):
        if "e60" in valeurs and "e65" in valeurs:
            rapport = valeurs["e65"] / valeurs["e60"]
            if not 0.6 < rapport < 0.95:
                messages.append(
                    f"SUSPECT esperances_vie {annee}/{sexe} : rapport e65/e60 "
                    f"de {rapport:.3f}, hors plage plausible"
                )
    return messages


#: Familles de régimes dont les assurés ONT un employeur : leur
#: `taux_cotisation_retraite` est un total, et la fiche doit dire qui en paie
#: quelle part. Les autres familles — non-salariés, libéraux — n'ont pas
#: d'employeur, et le défaut `part_salariale: 1.0` y est le bon.
FAMILLES_AVEC_EMPLOYEUR = {
    "base_prive", "complementaire_prive", "additionnel_capitalise",
}

#: Régimes de familles mixtes dont les assurés sont des salariés. `agricole`
#: réunit la MSA des salariés, qui a un employeur, et celle des non-salariés,
#: qui n'en a pas.
REGIMES_SALARIES_HORS_FAMILLE = {"msa_salaries"}


def controle_ventilation_depenses() -> list[str]:
    """La ventilation par système doit rendre le total, année par année.

    C'est le seul contrôle qui vaille sur un regroupement : il ne dit pas que
    les libellés sont bien choisis, mais il dit qu'aucun organisme n'a été
    oublié ni compté deux fois — et c'est exactement ce qu'un regroupement
    écrit à la main risque.
    """
    messages: list[str] = []
    total = {
        int(l["annee"]): float(l["depenses_meur"])
        for l in charger_csv(REFERENCE / "macro" / "depenses_retraite.csv")
    }
    ventile: dict[int, float] = {}
    systemes: set[str] = set()
    for ligne in charger_csv(REFERENCE / "macro" / "depenses_retraite_regimes.csv"):
        annee = int(ligne["annee"])
        ventile[annee] = ventile.get(annee, 0.0) + float(ligne["depenses_meur"])
        systemes.add(ligne["regime"])

    if not ventile:
        return ["ABSENT  ventilation des dépenses : aucune ligne"]

    # Un dixième de million d'euros par système : l'écart d'arrondi que la
    # somme peut légitimement accumuler, et rien de plus.
    marge = 0.1 * len(systemes)
    for annee in sorted(ventile):
        attendu = total.get(annee)
        if attendu is None:
            messages.append(
                f"SUSPECT ventilation des dépenses {annee} : ventilée mais absente "
                f"du total"
            )
        elif abs(ventile[annee] - attendu) > marge:
            messages.append(
                f"ÉCART   ventilation des dépenses {annee} : somme des systèmes "
                f"{ventile[annee]:.1f} M€, total {attendu:.1f} M€"
            )
    annees = sorted(ventile)
    messages.append(
        f"OK      ventilation des dépenses : {len(systemes)} systèmes, "
        f"{annees[0]}-{annees[-1]}, somme conforme au total"
    )
    return messages


def controle_part_droits_derives() -> list[str]:
    """Deux producteurs doivent trouver la même part de réversion.

    ``part_droits_derives.csv`` vient du COR et couvre 2010-2070 ;
    ``pensions_droits.csv`` vient de la DREES, qui est le producteur de la
    dépense, et ne couvre que 2020-2024. Sur ces cinq années, les deux parts
    doivent coïncider — et elles coïncident à six centièmes de point près, deux
    fois à un centième, alors que rien ne les y oblige : deux enquêtes
    différentes, deux périmètres différents, deux nomenclatures différentes.

    C'est le seul contrôle externe dont cette série dispose, et il est
    exigeant : un demi-point d'écart signalerait qu'un régime manque au
    numérateur ou au dénominateur du calcul construit à partir du classeur.
    """
    messages: list[str] = []
    cor = {
        int(l["annee"]): float(l["part"])
        for l in charger_csv(REFERENCE / "macro" / "part_droits_derives.csv")
    }
    drees: dict[int, dict[str, float]] = {}
    for ligne in charger_csv(REFERENCE / "macro" / "pensions_droits.csv"):
        drees.setdefault(int(ligne["annee"]), {})[ligne["categorie"]] = float(
            ligne["montant_meur"]
        )
    if not cor or not drees:
        return ["ABSENT  part des droits dérivés : une des deux séries manque"]

    communes = sorted(set(cor) & set(drees))
    pire = 0.0
    for annee in communes:
        lignes = drees[annee]
        total = lignes.get("direct", 0.0) + lignes.get("derive", 0.0)
        if total <= 0.0:
            continue
        ecart = abs(lignes["derive"] / total - cor[annee])
        pire = max(pire, ecart)
        if ecart > 0.005:
            messages.append(
                f"ÉCART   part des droits dérivés {annee} : COR {cor[annee]:.4f}, "
                f"DREES {lignes['derive'] / total:.4f}"
            )
    if not communes:
        messages.append("SUSPECT part des droits dérivés : aucune année commune")
    else:
        messages.append(
            f"OK      part des droits dérivés : {len(communes)} années communes "
            f"({communes[0]}-{communes[-1]}), écart maximal "
            f"{pire * 100:.2f} point entre le COR et la DREES"
        )
    return messages


def controle_solde_retraite() -> list[str]:
    """Le solde publié par le COR doit être la différence de ses deux colonnes.

    Le dépôt n'écrit pas le solde : il l'obtient en retranchant les dépenses des
    ressources. Ce contrôle confronte ce calcul au solde que le COR publie à
    part, dans une autre figure du même rapport. Deux choses s'y vérifient d'un
    coup : que les deux séries écrites viennent bien du même compte — un
    millésime mélangé à un autre se verrait ici —, et que l'arrondi à six
    décimales de part de PIB ne mange pas le solde, qui vaut deux millièmes.

    Le second contrôle porte sur la structure des ressources, dont les parts
    doivent sommer à un : c'est le même contrôle que celui de la ventilation
    des dépenses, et il dit la même chose — rien d'oublié, rien compté deux fois.
    """
    messages: list[str] = []
    try:
        publie = _cor_comptes()["comptes"]["solde"]
    except SourceAbsente as erreur:
        return [f"IGNORÉ  solde du système de retraite : {erreur}"]

    attendu = {int(a): v for marqueur in publie.values() for a, v in marqueur.items()}
    ecrit: dict[int, dict[str, float]] = {}
    for ligne in charger_csv(REFERENCE / "macro" / "comptes_retraite.csv"):
        ecrit.setdefault(int(ligne["annee"]), {})[ligne["poste"]] = float(
            ligne["part_pib"])

    if not ecrit:
        return ["ABSENT  solde du système de retraite : aucune ligne"]

    # Deux séries arrondies au millionième : leur différence est juste au
    # deux-millionièmes près, et rien au-delà ne serait de l'arrondi.
    marge = 2e-6
    ecarts = 0
    for annee in sorted(ecrit):
        compte = ecrit[annee]
        if set(compte) != {"depenses", "ressources"}:
            messages.append(
                f"SUSPECT comptes du système de retraite {annee} : "
                f"{sorted(compte)} au lieu des deux postes attendus"
            )
            continue
        calcule = compte["ressources"] - compte["depenses"]
        reference = attendu.get(annee)
        if reference is None:
            messages.append(
                f"SUSPECT solde du système de retraite {annee} : année écrite "
                f"mais absente du solde publié"
            )
        elif abs(calcule - reference) > marge:
            ecarts += 1
            messages.append(
                f"ÉCART   solde du système de retraite {annee} : ressources "
                f"moins dépenses {calcule:+.6f}, solde publié {reference:+.6f}"
            )
    annees = sorted(ecrit)
    if not ecarts:
        messages.append(
            f"OK      solde du système de retraite : {annees[0]}-{annees[-1]}, "
            f"ressources moins dépenses conformes au solde publié"
        )

    parts: dict[int, float] = {}
    postes: set[str] = set()
    for ligne in charger_csv(REFERENCE / "macro" / "structure_ressources_retraite.csv"):
        annee = int(ligne["annee"])
        parts[annee] = parts.get(annee, 0.0) + float(ligne["part"])
        postes.add(ligne["poste"])
    if not parts:
        return [*messages, "ABSENT  structure des ressources : aucune ligne"]
    marge_parts = 1e-5 * len(postes)
    for annee in sorted(parts):
        if abs(parts[annee] - 1.0) > marge_parts:
            messages.append(
                f"ÉCART   structure des ressources {annee} : les parts somment "
                f"à {parts[annee]:.5f} et non à 1"
            )
    annees = sorted(parts)
    messages.append(
        f"OK      structure des ressources : {len(postes)} postes, "
        f"{annees[0]}-{annees[-1]}, parts sommant à un"
    )
    return messages


def controle_base_comptable_retraite() -> list[str]:
    """Le compte du COR et le PIB du dépôt sont-ils sur la même base ?

    POURQUOI CE CONTRÔLE EXISTE. ``comptes_retraite.csv`` ne porte que des
    PARTS DE PIB : le COR ne publie pas ses deux colonnes en euros, et le dépôt
    ne peut donc pas les rebaser lui-même. Une part de PIB n'est pourtant pas
    une grandeur sans convention — elle dépend de la base des comptes
    nationaux sous laquelle son dénominateur a été calculé, et un changement de
    base déplace un ratio de 13 % d'un ou deux dixièmes de point, c'est-à-dire
    de l'ordre du solde lui-même. Le dépôt rapporte, lui, la dépense de la
    DREES à ``pib_courant.csv``, comptes nationaux base 2020 ; si le COR était
    sur une autre base, le recoupement des deux périmètres — moins de trois
    dixièmes de point, et c'est le seul contrôle externe dont ces deux séries
    disposent — serait en partie un effet de base, et ne dirait plus rien.

    CE QUE LE CONTRÔLE FAIT. Le COR publie une fois par rapport, et une seule,
    la structure de ses ressources EN MILLIARDS D'EUROS : c'est le tableau dont
    ``lire_ventilation`` tire déjà le « dont CNAF » et le « dont Unédic ». Son
    total est à un poste près celui du compte — il inclut les produits
    financiers, que la convention du compte exclut —, et le retrancher donne
    les ressources du périmètre, en euros. Divisées par le PIB du dépôt, elles
    doivent retrouver la part que le COR publie. Elles la retrouvent à deux
    centièmes de point : les deux séries sont sur la même base, la note de la
    figure le dit (« comptes nationaux de l'Insee base 2020 »), et ce contrôle
    est ce qui s'en apercevrait si un rapport à venir changeait de base sans
    le dire.
    """
    try:
        cor = _cor_comptes().get("ventilation_transferts", {})
    except SourceAbsente as erreur:
        return [f"IGNORÉ  base comptable du compte du COR : {erreur}"]
    annees = sorted(
        annee for annee, lignes in cor.items()
        if {"total_ressources", "produits_financiers"} <= set(lignes)
    )
    if not annees:
        return ["IGNORÉ  base comptable du compte du COR : aucun total en euros"]

    pib = {
        int(ligne["annee"]): float(ligne["pib_meur"])
        for ligne in charger_csv(REFERENCE / "macro" / "pib_courant.csv")
    }
    part = {
        int(ligne["annee"]): float(ligne["part_pib"])
        for ligne in charger_csv(REFERENCE / "macro" / "comptes_retraite.csv")
        if ligne["poste"] == "ressources"
    }

    # Deux dixièmes de point sépareraient deux bases des comptes nationaux ;
    # cinq centièmes laissent passer l'arrondi du milliard et la révision d'un
    # PIB encore provisoire, et rien de plus.
    marge = 5e-4
    messages: list[str] = []
    for cle in annees:
        annee = int(cle)
        if annee not in pib or annee not in part:
            continue
        lignes = cor[cle]
        montant = lignes["total_ressources"] - lignes["produits_financiers"]
        calcule = montant / pib[annee]
        if abs(calcule - part[annee]) > marge:
            messages.append(
                f"ÉCART   base comptable du compte du COR {annee} : "
                f"{montant / 1000:.1f} Md€ sur un PIB de {pib[annee] / 1000:.1f} Md€ "
                f"font {calcule:.4f} du PIB, le COR publie {part[annee]:.4f} — "
                f"les deux séries ne sont pas sur la même base"
            )
        else:
            messages.append(
                f"OK      base comptable du compte du COR {annee} : "
                f"{montant / 1000:.1f} Md€ de ressources sur un PIB de "
                f"{pib[annee] / 1000:.1f} Md€ font {calcule:.4f}, contre "
                f"{part[annee]:.4f} publiés — même base 2020"
            )
    return messages or ["IGNORÉ  base comptable du compte du COR : aucune année commune"]


def controle_transferts_retraite() -> list[str]:
    """Ce que la CNAF et l'Unédic versent doit recouper ce que le COR en dit.

    Le COR ventile le poste « transferts » de la dernière année de chaque
    rapport annuel — « dont CNAF », « dont Unédic » — depuis 2023. Le dépôt lit
    la même chose chez celui qui paie, dans les rapports à la CCSS, et sur plus
    d'années. Les deux lectures doivent se recouper : EXACTEMENT pour l'Unédic,
    dont le « dont » du COR est la somme des lignes Agirc-Arrco et Ircantec ; à
    quelques pour cent pour la CNAF, dont le COR consolide les versements du
    côté des régimes qui les reçoivent et n'attrape pas tout ce qu'elle verse.
    Un écart plus grand dirait qu'une des deux lectures a changé de périmètre.
    """
    try:
        cor = _cor_comptes().get("ventilation_transferts", {})
    except SourceAbsente as erreur:
        return [f"IGNORÉ  ventilation des transferts : {erreur}"]
    if not cor:
        return ["IGNORÉ  ventilation des transferts : le COR n'en publie aucune"]

    ecrit: dict[int, dict[str, float]] = {}
    chemin = REFERENCE / "macro" / "transferts_retraite.csv"
    if chemin.exists():
        for ligne in charger_csv(chemin):
            ecrit.setdefault(int(ligne["annee"]), {})[ligne["poste"]] = float(
                ligne["montant_meur"])
    if not ecrit:
        return ["ABSENT  ventilation des transferts : aucune ligne"]

    marges = {"cnaf": 0.05, "unedic": 0.005}
    sommes = {
        "cnaf": ("cnaf_avpf", "cnaf_majorations"),
        "unedic": ("unedic_agirc_arrco", "unedic_ircantec"),
    }
    messages: list[str] = []
    ecarts = 0
    communes = sorted(int(a) for a in cor if int(a) in ecrit)
    for annee in communes:
        for organisme, postes in sommes.items():
            if any(poste not in ecrit[annee] for poste in postes):
                continue
            lu = somme_ordonnee(ecrit[annee][poste] for poste in postes)
            publie = cor[str(annee)][organisme]
            if abs(lu - publie) > marges[organisme] * publie:
                ecarts += 1
                messages.append(
                    f"ÉCART   ventilation des transferts {annee} {organisme} : "
                    f"CCSS {lu:.1f} M€, COR {publie:.1f} M€"
                )
    if not communes:
        messages.append(
            "SUSPECT ventilation des transferts : aucune année commune entre la "
            "série et le COR"
        )
    elif not ecarts:
        messages.append(
            f"OK      ventilation des transferts : {communes[0]}-{communes[-1]}, "
            "CNAF et Unédic conformes au « dont » du COR"
        )
    return messages


def controle_part_salariale() -> list[str]:
    """Aucune période de salariés ne doit oublier sa répartition.

    Le défaut `part_salariale: 1.0` dit « toute la cotisation est personnelle ».
    C'est vrai d'un artisan et d'une période `agent_seul`, dont le taux est déjà
    la seule retenue de l'agent. C'est faux de toute période dont le taux est un
    total employeur compris : l'oublier ferait porter au compte, sous le
    scénario 2, une part patronale qui n'a rien à y faire — sans que rien ne le
    signale.

    Ce contrôle ne dépend d'aucune source et ne certifie rien : il vérifie que
    la fiche dit ce qu'elle doit dire, et que la valeur est plausible.
    """
    anomalies: list[str] = []
    verifiees = 0
    for fiche in _fiches_regimes():
        attendue = (fiche["famille"] in FAMILLES_AVEC_EMPLOYEUR
                    or fiche["code"] in REGIMES_SALARIES_HORS_FAMILLE)
        for periode in _lignes_de_cotisation(fiche):
            borne = f"{fiche['code']} {periode['debut']}-{periode.get('fin')}"
            part = periode.get("part_salariale")
            if periode.get("perimetre_taux") == "agent_seul":
                if part is not None:
                    anomalies.append(
                        f"SUSPECT part salariale {borne} : période `agent_seul`, "
                        "dont le taux est déjà la seule retenue de l'agent — "
                        "`part_salariale` n'y a pas de sens"
                    )
                continue
            if attendue and part is None:
                anomalies.append(
                    f"MANQUE  part salariale {borne} : période de salariés sans "
                    "`part_salariale`, le compte y porterait la part patronale"
                )
                continue
            if part is None:
                continue
            verifiees += 1
            if not 0.0 < float(part) <= 1.0:
                anomalies.append(
                    f"SUSPECT part salariale {borne} : {part}, hors de ]0, 1]"
                )
    messages = [
        f"OK      part salariale : {verifiees} périodes renseignées, "
        f"{len(anomalies)} anomalie(s)"
    ]
    messages.extend(anomalies)
    return messages


def controle_vraisemblance_inflation() -> list[str]:
    """Confronte la série d'inflation à l'IPCH d'Eurostat.

    Contrôle de vraisemblance uniquement : les deux indices divergent
    légitimement, seul un écart important trahit une erreur de saisie.
    """
    source = BRUT / "eurostat_hicp.json"
    if not source.exists():
        return [
            f"IGNORÉ  vraisemblance inflation : {source} absent "
            "(lancer scripts/fetch/eurostat_hicp.py)"
        ]

    reference = {
        int(annee): valeur
        for annee, valeur in json.loads(source.read_text(encoding="utf-8"))["serie"].items()
    }
    saisi = {
        int(ligne["annee"]): float(ligne["variation"])
        for ligne in charger_csv(REFERENCE / "macro" / "ipc_annuel.csv")
    }

    communes = sorted(set(reference) & set(saisi))
    anomalies = []
    ecart_moyen = 0.0
    for annee in communes:
        ecart = reference[annee] - saisi[annee]
        ecart_moyen += ecart
        if abs(ecart) > SEUIL_VRAISEMBLANCE:
            anomalies.append(
                f"SUSPECT inflation {annee} : référence {saisi[annee]:.2%}, "
                f"IPCH {reference[annee]:.2%} — écart de {abs(ecart):.2%}, "
                "trop élevé pour la seule différence IPC/IPCH"
            )
    if communes:
        ecart_moyen /= len(communes)

    messages = [
        f"OK      vraisemblance inflation : {len(communes)} années comparées à l'IPCH, "
        f"{len(anomalies)} au-delà du seuil de {SEUIL_VRAISEMBLANCE:.1%}",
        f"        écart moyen IPCH − IPC : {ecart_moyen:+.2%} "
        "(positif attendu, l'IPCH est structurellement au-dessus)",
    ]
    return messages + anomalies


def controle_vraisemblance_esperance_65() -> list[str]:
    """Confronte l'espérance de vie à 65 ans de l'OCDE à celle d'Eurostat.

    Les deux organisations rediffusent le chiffre INSEE : elles doivent
    coïncider. Un désaccord signalerait que l'une des deux a changé de champ —
    France métropolitaine contre France entière, par exemple — et donc que la
    série retenue n'est plus homogène avec les espérances à 60 ans, qui viennent
    directement de l'INSEE.
    """
    try:
        ocde = _serie_json("oecd_esperance_vie.json", "scripts/fetch/oecd_esperance_vie.py")
        eurostat = _serie_json("eurostat_esperance_vie.json",
                               "scripts/fetch/eurostat_mortalite.py")
    except SourceAbsente as erreur:
        return [f"IGNORÉ  vraisemblance espérance à 65 ans : {erreur}"]

    communes = [c for c in set(ocde) & set(eurostat) if c.endswith("|e65")]
    ecarts = {c: abs(ocde[c] - eurostat[c]) for c in communes}
    depassements = [
        f"SUSPECT espérance à 65 ans {cle.replace('|', '/')} : OCDE {ocde[cle]}, "
        f"Eurostat {eurostat[cle]} — les deux devraient rediffuser le même chiffre INSEE"
        for cle, ecart in sorted(ecarts.items()) if ecart > 0.05
    ]
    maximum = max(ecarts.values()) if ecarts else 0.0
    return [
        f"OK      vraisemblance espérance à 65 ans : {len(communes)} valeurs "
        f"comparées OCDE / Eurostat, écart maximal {maximum:.2f} an",
    ] + depassements


#: L'article L. 351-8 1° définit l'âge d'annulation de la décote par rapport à
#: l'âge d'ouverture : « augmenté de cinq années » jusqu'à la réforme de 2023,
#: « de trois années » depuis — et la cible est la même, 67 ans.
ANNULATION_APRES_OUVERTURE = 5.0
AGE_ANNULATION_CIBLE = 67.0


def controle_vraisemblance_age_annulation() -> list[str]:
    """Recalcule l'âge d'annulation de la décote depuis l'âge d'ouverture.

    Cette table-là n'est pas certifiable : aucun texte ne l'écrit génération par
    génération. Ce que le code écrit, c'est une RÈGLE — l'article L. 351-8 1°
    donne « l'âge prévu à l'article L. 161-17-2 augmenté de cinq années »,
    devenu trois années quand la réforme de 2023 a porté l'âge d'ouverture à
    64 ans, la cible restant 67. La table du dépôt est donc la table certifiée
    des âges d'ouverture, décalée et plafonnée.

    On ne la certifie pas pour autant — une valeur calculée n'est pas une valeur
    confrontée, et c'est la règle qui vaut pour l'espérance de vie dérivée. Mais
    on la recontrôle : si une réforme déplaçait l'âge d'ouverture sans que
    celui-ci suive, l'écart se verrait ici plutôt que dans une pension.
    """
    ouverture = _table_reference("age_ouverture_requis.csv", "generation", "age")
    annulation = _table_reference("age_annulation_decote.csv", "generation", "age")
    if not ouverture or not annulation:
        return ["IGNORÉ  vraisemblance âge d'annulation : table absente"]

    bornes = sorted(ouverture)
    ecarts = []
    for generation, age in sorted(annulation.items()):
        applicables = [b for b in bornes if b <= generation]
        if not applicables:
            continue
        attendu = min(ouverture[applicables[-1]] + ANNULATION_APRES_OUVERTURE,
                      AGE_ANNULATION_CIBLE)
        if abs(attendu - age) > 0.01:
            ecarts.append(
                f"SUSPECT âge d'annulation, génération {generation:g} : table "
                f"{age:g} ans, règle de L. 351-8 {attendu:g} ans"
            )
    return [
        f"OK      vraisemblance âge d'annulation : {len(annulation)} générations "
        f"comparées à l'âge d'ouverture certifié majoré de "
        f"{ANNULATION_APRES_OUVERTURE:g} ans, {len(ecarts)} en désaccord",
    ] + ecarts


#: L'article L. 17 du code des pensions fixe la référence du minimum garanti à
#: « la valeur du traitement brut afférent à l'indice majoré 227 au 1er janvier
#: 2004 ».
INDICE_REFERENCE_MINIMUM_GARANTI = 227
ANNEE_REFERENCE_MINIMUM_GARANTI = 2004


def controle_vraisemblance_minimum_garanti() -> list[str]:
    """Recalcule la référence du minimum garanti depuis le point d'indice.

    L'article L. 17 la définit comme le traitement de l'indice majoré 227 au
    1er janvier 2004, et le dépôt porte le montant que l'État publie —
    997,96 € par mois, soit 11 975,57 € l'an. Le point d'indice de 2004 étant
    désormais lu dans son décret, les deux chemins doivent se rejoindre :
    227 × 52,7558 = 11 975,57.

    Le montant reste `haute`, parce qu'il est transcrit d'une publication et non
    confronté à un fichier du producteur. Mais un écart entre les deux chemins
    signalerait qu'une des deux séries a bougé sans l'autre.
    """
    points = _table_reference("point_indice_fonction_publique.csv", "annee", "valeur")
    montants = _table_reference("minimum_garanti_montants.csv", "annee", "valeur")
    annee = float(ANNEE_REFERENCE_MINIMUM_GARANTI)
    if annee not in points or annee not in montants:
        return ["IGNORÉ  vraisemblance minimum garanti : ancre de 2004 absente"]

    calcule = INDICE_REFERENCE_MINIMUM_GARANTI * points[annee]
    ecart = abs(calcule - montants[annee])
    messages = [
        f"OK      vraisemblance minimum garanti : référence de 2004 publiée "
        f"{montants[annee]:.2f} €, recalculée {calcule:.2f} € "
        f"({INDICE_REFERENCE_MINIMUM_GARANTI} × {points[annee]:.4f})",
    ]
    if ecart > 0.01:
        messages.append(
            f"SUSPECT minimum garanti : les deux chemins s'écartent de "
            f"{ecart:.2f} € — le point d'indice ou le montant publié a bougé"
        )
    return messages


def controle_vraisemblance_cotisations() -> list[str]:
    """Confronte les taux du régime général saisis à ceux d'OpenFisca-France.

    Ce contrôle ne corrige rien : les fiches de régime sont des YAML structurés
    par périodes législatives, où un taux résume plusieurs années. Le rapprocher
    d'une série annuelle demande un arbitrage — quelle moyenne, sur quelles
    bornes — qui doit rester une décision explicite, prise à la main et tracée
    dans les notes de la fiche. Le rôle du contrôle est de dire quand l'écart
    devient assez grand pour appeler cette décision.
    """
    chemin = BRUT / "openfisca_cotisations.json"
    if not chemin.exists():
        return [
            f"IGNORÉ  vraisemblance cotisations : {chemin} absent "
            "(lancer scripts/fetch/openfisca_cotisations.py)"
        ]

    serie = json.loads(chemin.read_text(encoding="utf-8"))["serie"]
    couverture = {int(a) for a in serie}
    regime = _fiche_regime("regime_general")

    messages, anomalies = [], []
    comparees = 0
    for periode in _lignes_de_cotisation(regime):
        debut = max(int(periode["debut"]), min(couverture))
        fin = min(int(periode["fin"] or max(couverture)), max(couverture))
        annees = [a for a in range(debut, fin + 1) if a in couverture]
        if not annees:
            continue
        comparees += 1

        # PLAFONNÉE ET DÉPLAFONNÉE SÉPARÉMENT. La fiche porte les deux taux :
        # celui qui s'arrête au plafond et celui qui court sur la totalité du
        # salaire. Les confronter un par un — plutôt que leur somme au `total`
        # d'OpenFisca — attrape la faute que la somme masque : deux erreurs de
        # sens contraire qui se compensent, et qui ne portent pourtant pas sur
        # la même assiette.
        def _moyenne(*cles: str) -> float:
            return somme_ordonnee(
                somme_ordonnee(serie[str(a)][cle] for cle in cles) for a in annees
            ) / len(annees)

        for libelle, cles, champ in (
            ("cotisations", ("salarie_plafonnee", "employeur_plafonnee"),
             "taux_cotisation_retraite"),
            ("cotisation déplafonnée",
             ("salarie_deplafonnee", "employeur_deplafonnee"),
             "taux_cotisation_deplafonnee"),
        ):
            publie = _moyenne(*cles)
            saisi = float(periode.get(champ) or 0.0)
            if abs(publie - saisi) > 0.002:
                anomalies.append(
                    f"SUSPECT {libelle} regime_general "
                    f"{periode['debut']}-{periode['fin']} : "
                    f"fiche {saisi:.2%}, OpenFisca {publie:.2%} en moyenne sur "
                    f"{annees[0]}-{annees[-1]}"
                )

        # La RÉPARTITION salarié/employeur, sur les mêmes années. C'est elle qui
        # sépare les scénarios 2 et 3 des scénarios 4 et 5 : une erreur d'un
        # dixième s'y voit autant qu'une erreur de taux. Elle se contrôle sur
        # chaque taux, et non sur leur somme : la déplafonnée est presque
        # entièrement patronale, la plafonnée se partage à peu près par moitié.
        for libelle, part_cle, total_cles, champ in (
            ("part salariale", "salarie_plafonnee",
             ("salarie_plafonnee", "employeur_plafonnee"), "part_salariale"),
            ("part salariale déplafonnée", "salarie_deplafonnee",
             ("salarie_deplafonnee", "employeur_deplafonnee"),
             "part_salariale_deplafonnee"),
        ):
            parts = [
                serie[str(a)][part_cle] / somme_ordonnee(serie[str(a)][cle] for cle in total_cles)
                for a in annees
                if somme_ordonnee(serie[str(a)][cle] for cle in total_cles) > 0
            ]
            if not parts or periode.get(champ) is None:
                continue
            publiee = somme_ordonnee(parts) / len(parts)
            saisie = float(periode[champ])
            if abs(publiee - saisie) > 0.01:
                anomalies.append(
                    f"SUSPECT {libelle} regime_general "
                    f"{periode['debut']}-{periode['fin']} : fiche {saisie:.2%}, "
                    f"OpenFisca {publiee:.2%} en moyenne sur "
                    f"{annees[0]}-{annees[-1]}"
                )
    messages.append(
        f"OK      vraisemblance cotisations : {comparees} périodes du régime général "
        f"comparées à OpenFisca — taux et répartition salarié/employeur —, "
        f"{len(anomalies)} au-delà du seuil"
    )
    messages.append(
        "        avant 1967 aucune transcription n'existe : les taux y restent saisis"
    )

    # Les COMPLÉMENTAIRES pèsent, dans la pension d'un salarié du privé, plus
    # lourd que tous les autres régimes réunis après le régime général. Leurs
    # taux étaient au niveau `estimee` faute de série ; OpenFisca en porte une,
    # dated depuis 1962, et par TRANCHE — ce qui permet enfin de confronter
    # chaque période de fiche à la sienne.
    tranches = {
        "tranche_1": "tranche_1", "tranche_a": "tranche_1",
        "tranche_2_arrco": "tranche_2", "tranche_2": "tranche_2",
        # La tranche B de l'Ircantec s'arrête à 4,75 plafonds jusqu'en 1991 et
        # à huit ensuite : deux assiettes pour une seule tranche de barème,
        # qui se confronte à la même série.
        "tranche_2_ircantec": "tranche_2",
        "tranche_b": "tranche_2", "tranche_c": "tranche_3",
    }
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    par_regime = brut.get("complementaires", {})
    parts_publiees = brut.get("part_salariale", {})
    variante = brut.get("variante_retenue", "?")
    # Les fiches « entreprises nouvelles » portent l'autre barème d'adhésion :
    # elles se confrontent à sa série, pas à celle du dépôt.
    variantes = brut.get("complementaires_variantes", {})
    parts_variantes = brut.get("part_salariale_variantes", {})
    # La tranche 2 des non-cadres emprunte le barème de l'Arrco (`points_de`) :
    # elle se confronte à la série de l'Arrco, sur sa propre assiette.
    complementaires = 0
    for regime in _fiches_regimes():
        if regime["famille"] != "complementaire_prive":
            continue
        code_serie = regime["code"]
        if code_serie not in par_regime:
            points_de = regime["structure"].get("points_de")
            if isinstance(points_de, list):
                points_de = next((c["regime"] for c in points_de if c.get("regime")), None)
            code_serie = points_de or code_serie
        if regime["code"].endswith("_entreprises_nouvelles"):
            annuel = variantes.get(code_serie, {}).get("entreprises_nouvelles")
            parts_regime = parts_variantes.get(code_serie, {}).get(
                "entreprises_nouvelles", {})
            variante_fiche = "entreprises_nouvelles"
        else:
            annuel = par_regime.get(code_serie)
            parts_regime = parts_publiees.get(code_serie, {})
            variante_fiche = variante
        if not annuel:
            continue
        couverture = {int(a) for a in annuel}
        for periode in _lignes_de_cotisation(regime):
            tranche = tranches.get(periode.get("assiette"))
            if tranche is None:
                continue
            debut = max(int(periode["debut"]), min(couverture))
            fin = min(int(periode["fin"] or max(couverture)), max(couverture))
            annees = [a for a in range(debut, fin + 1)
                      if a in couverture and annuel[str(a)].get(tranche)]
            if not annees:
                continue
            complementaires += 1
            publie = somme_ordonnee(annuel[str(a)][tranche] for a in annees) / len(annees)
            saisi = float(periode["taux_cotisation_retraite"])
            # DEPUIS LA TRANCHE B3, LES PÉRIODES SONT EXACTES : une par valeur
            # de « contractuel × appel », si bien que le seuil descend d'un
            # demi-point à cinq centièmes — l'arrondi de la fiche, rien de
            # plus. Un écart plus grand est une période qui ne suit plus la
            # série, ou une série qu'OpenFisca a corrigée depuis.
            if abs(publie - saisi) > 0.0005:
                anomalies.append(
                    f"SUSPECT cotisations {regime['code']} {periode['debut']}-"
                    f"{periode['fin']} {periode['assiette']} : fiche {saisi:.2%}, "
                    f"OpenFisca ({variante_fiche}) {publie:.2%} en moyenne sur "
                    f"{annees[0]}-{annees[-1]}"
                )
            parts = [parts_regime[str(a)][tranche] for a in annees
                     if str(a) in parts_regime
                     and tranche in parts_regime[str(a)]]
            if not parts and variante_fiche == "entreprises_nouvelles":
                # Le barème salarié/employeur de la tranche 2 des entreprises
                # nouvelles ne porte que cette tranche, numérotée 1 chez OpenFisca.
                parts = [next(iter(parts_regime[str(a)].values())) for a in annees
                         if str(a) in parts_regime and parts_regime[str(a)]]
            if parts and periode.get("part_salariale") is not None:
                publiee = somme_ordonnee(parts) / len(parts)
                saisie = float(periode["part_salariale"])
                # Même seuil que pour le régime général : un centième. La
                # série salarié d'OpenFisca reste parfois en retard d'une
                # marche d'appel sur la série employeur (Agirc 1953 et 1989).
                if abs(publiee - saisie) > 0.01:
                    anomalies.append(
                        f"SUSPECT part salariale {regime['code']} "
                        f"{periode['debut']}-{periode['fin']} "
                        f"{periode['assiette']} : fiche {saisie:.2%}, "
                        f"OpenFisca {publiee:.2%} en moyenne sur "
                        f"{annees[0]}-{annees[-1]}"
                    )
    messages.append(
        f"OK      vraisemblance cotisations : {complementaires} périodes des "
        f"complémentaires du privé comparées à leurs taux effectifs par tranche "
        f"et à leur répartition salarié/employeur (barème « {variante} »)"
    )

    # LES RÉGIMES PUBLICS ET LES NON-SALARIÉS. Leurs fiches portaient des taux
    # saisis depuis des rapports, un par période ; OpenFisca-France transcrit
    # les barèmes datés — retenue pour pension de l'article L. 61, cotisation
    # de base des artisans et des commerçants, complémentaires, professions
    # libérales. Même confrontation que pour le régime général : une moyenne
    # sur les années de la période, un seuil de deux dixièmes de point.
    par_famille = {"public": brut.get("public", {}),
                   "independants": brut.get("independants", {})}
    publics_et_independants = 0
    for code, assiette, famille, series, *champ in CONFRONTATIONS_TAUX:
        champ = champ[0] if champ else "taux_cotisation_retraite"
        regime = _fiche_regime(code)
        tables = [par_famille[famille].get(s) for s in series]
        if not all(tables):
            continue
        couverture = set.intersection(*({int(a) for a in t} for t in tables))
        for periode in _lignes_de_cotisation(regime):
            if periode.get("assiette") != assiette:
                continue
            debut = max(int(periode["debut"]), min(couverture))
            fin = min(int(periode["fin"] or max(couverture)), max(couverture))
            annees = [a for a in range(debut, fin + 1) if a in couverture]
            if not annees:
                continue
            publics_et_independants += 1
            publie = somme_ordonnee(somme_ordonnee(t[str(a)] for t in tables) for a in annees) / len(annees)
            saisi = float(periode.get(champ) or 0.0)
            if abs(publie - saisi) > 0.002:
                libelle = "cotisation déplafonnée" if "deplafonnee" in champ else "cotisations"
                anomalies.append(
                    f"SUSPECT {libelle} {code} {periode['debut']}-{periode['fin']} "
                    f"{assiette} : fiche {saisi:.2%}, OpenFisca {publie:.2%} en "
                    f"moyenne sur {annees[0]}-{annees[-1]}"
                )
    messages.append(
        f"OK      vraisemblance cotisations : {publics_et_independants} périodes "
        f"des régimes publics et des non-salariés comparées aux barèmes "
        f"d'OpenFisca-France"
    )
    return messages + anomalies


def controle_ancrage_taux_cotisation() -> list[str]:
    """Ce que valent les taux que le dépôt ne peut PAS certifier.

    Deux séries restent transcrites : le régime général d'avant 1982, que la
    base LEGI ne date pas, et les complémentaires du privé, dont les taux ne
    sont dans aucun texte réglementaire. Elles viennent d'OpenFisca-France, qui
    transcrit lui-même les barèmes de l'Institut des politiques publiques.

    Ce contrôle ne les certifie pas et ne le prétend pas : l'IPP est l'AMONT
    d'OpenFisca, et les confronter vérifie une copie contre son original. Ce
    qu'il ajoute tient en trois lignes.

    * l'IPP et OpenFisca doivent dire la même chose, année par année, à la règle
      du 1er janvier — un écart est une erreur de transcription, et il en avait
      déjà été trouvé ;
    * chaque marche de l'IPP nomme un texte et sa date au *Journal officiel* :
      ``ipp_taux_cotisation.py`` vérifie que ce texte y est, ce jour-là, sous ce
      numéro. La CHRONOLOGIE devient vérifiable même quand la VALEUR ne l'est
      pas, et c'est la chronologie dont dépend la règle du 1er janvier ;
    * pour l'Agirc et l'Arrco, l'IPP laisse lui-même la colonne du *Journal
      officiel* vide et cite des accords collectifs. C'est la démonstration,
      mécanique et non affirmée, que ces taux ne se certifieront pas.

    Et il compte les décrets que la série IGNORE — ceux qu'aucune marche de
    l'IPP ne rejoint. Chacun doit s'expliquer, et ``DECRETS_SANS_EFFET`` de
    ``ipp_taux_cotisation.py`` porte la raison ; il n'en reste aucun. Le plus
    long à établir a été le décret n° 79-650 du 30 juillet 1979, qui a relevé
    les taux du régime général du 1er août 1979 au 31 janvier 1981, donc au
    1er janvier 1980 ET au 1er janvier 1981 : le dépôt en a conclu deux ans
    durant que ses taux de ces deux années étaient trop bas. Ils ne le sont
    pas — c'est le point exceptionnel du plan Barrot, sur la seule cotisation
    maladie du salarié, et le recueil statistique de la Cnav donne la
    vieillesse plafonnée à 12,90 % du 1er janvier 1979 au 1er janvier 1984.
    """
    try:
        ipp = _lire_json("ipp_taux_cotisation.json",
                         "scripts/fetch/ipp_taux_cotisation.py")
        openfisca = _lire_json("openfisca_cotisations.json",
                               "scripts/fetch/openfisca_cotisations.py")
    except SourceAbsente as erreur:
        return [f"IGNORÉ  ancrage des taux de cotisation : {erreur}"]

    messages, anomalies = [], []

    # 1. La copie contre son original, année par année.
    compares = 0
    for annee, composantes in sorted(ipp["serie_cnav"].items()):
        chez_openfisca = openfisca["serie"].get(annee)
        if chez_openfisca is None:
            continue
        compares += 1
        for champ, valeur in composantes.items():
            autre = chez_openfisca.get(champ, 0.0)
            if abs(autre - valeur) > 5e-6:
                anomalies.append(
                    f"SUSPECT taux de cotisation {annee} {champ} : IPP "
                    f"{valeur:.4%}, OpenFisca {autre:.4%} — OpenFisca transcrit "
                    "l'IPP, un écart est une erreur de recopie")
    messages.append(
        f"OK      ancrage des taux de cotisation : {compares} années du régime "
        "général confrontées à la source AMONT d'OpenFisca (l'IPP) — c'est une "
        "copie vérifiée, non une seconde lecture")

    # 2. L'ancrage de chaque marche au Journal officiel.
    for nom, marches in sorted(ipp["baremes"].items()):
        ancrees = [m for m in marches if m.get("ancrage") == "ancrée"]
        if len(ancrees) == len(marches):
            messages.append(
                f"OK      ancrage {nom} : {len(marches)}/{len(marches)} marches "
                "retrouvées au Journal officiel, au numéro et à la date que "
                "l'IPP annonce")
            continue
        manquantes = [m for m in marches if m.get("ancrage") != "ancrée"]
        raisons = sorted({m.get("ancrage", "?") for m in manquantes})
        citee = next((m["reference"] for m in manquantes if m["reference"]), "")
        messages.append(
            f"OK      ancrage {nom} : {len(ancrees)}/{len(marches)} marches "
            f"ancrées — pour les autres, {' ; '.join(raisons)}"
            + (f" (« {citee[:60]} »)" if citee else ""))

    # 3. Ce que la corroboration de 1981 dit, et ce que la série ignore.
    corroboration = ipp.get("corroboration_1981") or {}
    verdict = corroboration.get("verdict", "non vérifiée")
    if verdict.startswith("le Journal officiel confirme"):
        messages.append(
            "OK      corroboration 1981 : la notice du décret n° 81-1013, seule "
            "du JORF ancien à porter les chiffres, donne le niveau que la série "
            "porte — 8,20 % employeur, 4,70 % salarié")
    else:
        anomalies.append(f"SUSPECT corroboration 1981 : {verdict}")

    ignores = ipp.get("decrets_ignores") or []
    if ignores:
        messages.append(
            f"        {len(ignores)} décret(s) du Journal officiel qu'aucune "
            "marche ne rejoint, sur 1967-1981 — à expliquer un par un, dans "
            "DECRETS_SANS_EFFET : un décret vu n'est pas une année fausse, "
            "c'est une année dont personne n'a encore dit ce que le texte lui "
            "fait :")
        messages.extend(f"        {ligne}" for ligne in ignores)
    return messages + anomalies


# -- recoupement aux barèmes de l'IPP (action 89) ------------------------------

#: Où l'IPP range ses paramètres de retraite, sous ``parameters/``.
_IPP = "retraites/"
_IPP_RG = _IPP + "secteur_prive/regime_general_cnav/"
_IPP_FP = _IPP + "secteur_public/pension_civile/"
_IPP_COMPLEMENTAIRES = _IPP + "secteur_prive/regimes_complementaires/"
_IPP_AVANT_1973 = "valeur_point_retraite_{}_regime_base_droits_acquis_avant_1973"


def _ipp_en_vigueur(valeurs: dict, jour: str) -> tuple[str | None, float | None]:
    """La marche de l'IPP en vigueur au ``jour`` (AAAA-MM-JJ) : sa date et sa
    valeur. Une valeur nulle ferme le paramètre : l'IPP n'y dit plus rien."""
    dates = [d for d in sorted(valeurs) if d <= jour]
    return (dates[-1], valeurs[dates[-1]]) if dates else (None, None)


def _ipp_en_euros(jour: str, valeur: float, unite: str, euros_des: int = 2002) -> float:
    """``euros``, ``francs`` jusqu'à ``euros_des``, ou ``anciens francs``
    jusqu'en 1959 puis des francs : l'unité dans laquelle l'IPP écrit la série."""
    annee = int(jour[:4])
    if unite == "euros" or annee >= euros_des:
        return valeur
    if unite == "anciens francs" and annee < 1960:
        valeur /= 100
    return valeur / 6.55957


def _demi_unite(texte: str) -> float:
    """L'arrondi d'une valeur écrite : la moitié de son dernier chiffre."""
    return 0.5 * 10 ** -(len(texte.split(".")[1]) if "." in texte else 0)


def _arrondi_ipp(valeur: float) -> float:
    """L'arrondi d'une valeur de l'IPP ; un entier y est tenu pour exact."""
    return 0.0 if float(valeur).is_integer() else _demi_unite(repr(float(valeur)))


def _marches_datees(depot: dict[str, str], ipp: dict, *, coefficient: bool = False,
                    unite: str = "euros",
                    euros_des: int = 2002) -> list[tuple[str, float, float, float]]:
    """Deux séries datées, comparées à chaque date de l'une ou de l'autre sur la
    période qu'elles couvrent toutes deux : (date, dépôt, IPP, tolérance).

    Une série de niveaux se lit à la valeur en vigueur ; une série de
    coefficients, à sa date, et vaut 1 là où rien n'est revalorisé. La
    tolérance est l'arrondi le plus large des deux lectures."""
    dates_ipp = sorted(d for d, v in ipp.items() if v is not None)
    if not depot or not dates_ipp:
        return []
    debut, fin = max(min(depot), dates_ipp[0]), min(max(depot), dates_ipp[-1])
    rendu = []
    for jour in sorted(set(depot) | set(ipp)):
        if not debut <= jour <= fin:
            continue
        if coefficient:
            texte = depot.get(jour)
            brute = ipp.get(jour)
            rendu.append((jour, float(texte) if texte else 1.0,
                          1.0 if brute is None else brute,
                          _demi_unite(texte) if texte else 5e-7))
            continue
        texte = depot[max(d for d in depot if d <= jour)]
        date_ipp, brute = _ipp_en_vigueur(ipp, jour)
        if brute is not None:
            rendu.append((jour, float(texte),
                          _ipp_en_euros(date_ipp, brute, unite, euros_des),
                          max(_demi_unite(texte), _ipp_en_euros(
                              date_ipp, _arrondi_ipp(brute), unite, euros_des))))
    return rendu


def _rapports_de_colonnes(colonnes: dict[str, dict[int, str]],
                          coefficients: dict) -> list[tuple[str, float, float, float]]:
    """La Cnav publie des colonnes, l'IPP des coefficients. Le rapport de deux
    colonnes voisines, lu sur l'année du plus fort coefficient — l'arrondi y
    pèse le moins —, face au produit des coefficients que l'IPP date entre
    elles. La tolérance est d'un demi pour mille, ou l'arrondi des deux
    valeurs s'il est plus large : toutes les colonnes de la Cnav ne sont pas
    le produit exact de la précédente (celle du 1er juillet 1990 s'en écarte
    de 0,4 % selon l'année), et la plus petite revalorisation, 1,001 en 2015,
    reste au-dessus. Les années trop proches de la colonne, qu'elle porte
    parfois au coefficient 1, sont laissées."""
    dates = sorted(colonnes)
    rendu = []
    for avant, apres in zip(dates, dates[1:]):
        communes = [annee for annee in colonnes[avant]
                    if annee in colonnes[apres] and annee < int(avant[:4]) - 1]
        if not communes:
            continue
        annee = max(communes, key=lambda a: float(colonnes[avant][a]))
        x, y = colonnes[avant][annee], colonnes[apres][annee]
        rapport = float(y) / float(x)
        produit = 1.0
        for jour, valeur in sorted(coefficients.items()):
            if avant < jour <= apres and valeur is not None:
                produit *= valeur
        rendu.append((apres, rapport, produit, rapport * max(
            5e-4, _demi_unite(x) / float(x) + _demi_unite(y) / float(y))))
    return rendu


def _ipp_generation(feuilles: dict, prefixe: str, generation: float, jour: str,
                    age: bool = False) -> float | None:
    """Ce que l'IPP donne aux assurés d'une génération, sous la législation du
    ``jour`` : sa feuille ``after_AAAA_MM_JJ`` de la plus tardive date de
    naissance qui les précède, ``before_…`` à défaut. Le dépôt écrit 1961,667
    les assurés nés à compter du 1er septembre 1961. Un âge se lit en années et
    en mois."""
    annee = int(generation)
    naissance = f"{annee:04d}_{round((generation - annee) * 12) + 1:02d}_01"
    noms = {chemin[len(prefixe) + 1:].split("/")[0]
            for chemin in feuilles if chemin.startswith(prefixe + "/")}
    apres = sorted(n for n in noms if n.startswith("after_") and n[6:] <= naissance)
    avant = sorted(n for n in noms if n.startswith("before_"))
    if not apres and not avant:
        return None
    feuille = f"{prefixe}/{apres[-1] if apres else avant[0]}"

    def lire(chemin: str) -> float | None:
        return (_ipp_en_vigueur(feuilles[chemin]["valeurs"], jour)[1]
                if chemin in feuilles else None)

    if not age:
        return lire(feuille)
    annees = lire(feuille + "/annee")
    return None if annees is None else annees + (lire(feuille + "/mois") or 0) / 12


def _verdict_ipp(nom: str, comparaisons: list[tuple[str, float, float, float]],
                 declares: dict[str, str]) -> list[str]:
    """OK si les deux lectures concordent à l'arrondi du dépôt, hors les écarts
    que le dépôt a tranchés ; SUSPECT un écart que rien ne déclare, comme une
    déclaration que l'IPP rejoint ou qui ne vise plus aucune marche."""
    concordent, tranches, suspects, vues = 0, [], [], set()
    for cle, depot, ipp, tolerance in comparaisons:
        vues.add(cle)
        ecart = abs(depot - ipp) > tolerance + 1e-12
        if cle in declares and ecart:
            tranches.append(cle)
        elif cle in declares:
            suspects.append(
                f"SUSPECT recoupement à l'IPP, {nom} {cle} : déclaré "
                f"({declares[cle][:40]}…), mais l'IPP y concorde — ôter la déclaration")
        elif ecart:
            suspects.append(
                f"SUSPECT recoupement à l'IPP, {nom} {cle} : le dépôt lit {depot:.6g}, "
                f"l'IPP {ipp:.6g} ; rien ne le déclare")
        else:
            concordent += 1
    suspects.extend(
        f"SUSPECT recoupement à l'IPP, {nom} {cle} : déclaré, mais ne vise aucune "
        "marche comparée — ôter la déclaration"
        for cle in sorted(set(declares) - vues))
    ligne = f"OK      recoupement à l'IPP, {nom} : {concordent} marches concordent"
    if tranches:
        pluriel = "s" if len(tranches) > 1 else ""
        ligne += (f", {len(tranches)} écart{pluriel} tranché{pluriel} par le dépôt "
                  f"({', '.join(tranches)})")
    return [ligne] + suspects


def _ipp_pensions(feuilles: dict) -> list:
    """Les revalorisations des pensions du régime général. En 2020, le dépôt
    module le taux selon le montant ; l'IPP ne porte que la tranche sans
    plafond, 1,003."""
    depot = {ligne["date_effet"]: ligne["coefficient"]
             for ligne in charger_csv(REFERENCE / "legislation" / "revalorisation_pensions.csv")
             if not ligne["mensuel_au_plus"]}
    return _marches_datees(depot, feuilles[_IPP_RG + "revalorisation_pension"]["valeurs"],
                           coefficient=True)


def _ipp_salaires(feuilles: dict) -> list:
    """Les colonnes de la Cnav des salaires portés au compte, face aux
    coefficients annuels de l'IPP, depuis la colonne de l'arrêté du 2 octobre
    1952 : avant, chaque année de perception avait le sien, et le rapport de
    deux colonnes n'y vaut pas revalorisation (en-tête de la table ancienne)."""
    colonnes: dict[str, dict[int, str]] = {}
    for fichier in ("revalorisation_salaires_anciennes.csv", "revalorisation_salaires.csv"):
        for ligne in charger_csv(REFERENCE / "legislation" / fichier):
            if ligne["date_effet"] >= "1952-04-01":
                colonnes.setdefault(ligne["date_effet"], {})[
                    int(ligne["annee_perception"])] = ligne["coefficient"]
    return _rapports_de_colonnes(colonnes, feuilles[_IPP_RG + "reval_s"]["valeurs"])


def _ipp_pensions_fonction_publique(feuilles: dict) -> list:
    depot = {ligne["date_effet"]: ligne["coefficient"] for ligne in charger_csv(
        REFERENCE / "legislation" / "revalorisation_pensions_fonction_publique.csv")}
    return _marches_datees(depot, feuilles[_IPP_FP + "revalorisation_pension"]["valeurs"],
                           coefficient=True)


def _ipp_valeurs_de_service(regime: str, parametre: str, unite: str, depuis: str = "",
                            euros_des: int = 2002) -> Callable[[dict], list]:
    """Les valeurs de service datées d'un régime en points."""
    def lire(feuilles: dict) -> list:
        depot = {ligne["date_effet"]: ligne["valeur"]
                 for ligne in charger_csv(REFERENCE / "regimes" / "valeurs_service_datees.csv")
                 if ligne["regime"] == regime and ligne["date_effet"] >= depuis}
        return _marches_datees(depot, feuilles[parametre]["valeurs"], unite=unite,
                               euros_des=euros_des)
    return lire


def _ipp_avpf(feuilles: dict) -> list:
    depot = {ligne["date_effet"]: ligne["assiette_mensuelle"]
             for ligne in charger_csv(REFERENCE / "legislation" / "assiette_avpf.csv")}
    return _marches_datees(depot, feuilles[
        "prestations_sociales/solidarite_insertion/minimum_vieillesse/avpf/"
        "salaire_forfaitaire/metropole"]["valeurs"], unite="francs")


def _ipp_par_generation(fichier: str, lectures: tuple[tuple[str, str, bool], ...],
                        jour: str, garder: Callable[[dict], bool] = lambda ligne: True,
                        cle: str = "generation") -> Callable[[dict], list]:
    """Une table rangée par génération : chaque colonne lue, face à la feuille
    de l'IPP de la génération, sous la législation du ``jour``."""
    def lire(feuilles: dict) -> list:
        for _, prefixe, _ in lectures:
            if not any(chemin.startswith(prefixe + "/") for chemin in feuilles):
                raise KeyError(prefixe)
        rendu = []
        for ligne in charger_csv(REFERENCE / "legislation" / fichier):
            if not garder(ligne):
                continue
            for colonne, prefixe, age in lectures:
                valeur = _ipp_generation(feuilles, prefixe, float(ligne[cle]), jour, age)
                if valeur is not None:
                    rendu.append((f"{ligne[cle]} {colonne}", float(ligne[colonne]),
                                  float(valeur), _demi_unite(ligne[colonne])))
        return rendu
    return lire


def _ipp_services_actifs(feuilles: dict) -> list:
    rendu = []
    for classement, nom in (("active", "actif"), ("super_active", "super_actif")):
        prefixe = (f"{_IPP_FP}duree_seuil_{nom}/"
                   f"duree_service_minimale_considere_comme_{nom}")
        lire = _ipp_par_generation(
            "duree_services_actifs.csv", (("annees_requises", prefixe, False),),
            "9999-12-31", lambda ligne, c=classement: ligne["classement"] == c,
            cle="annee_atteinte")
        rendu += [(f"{classement} {c}", *reste) for c, *reste in lire(feuilles)]
    return rendu


#: La surcote du régime général et de la fonction publique : (barème, début,
#: rang minimum, après 65 ans) -> le paramètre de l'IPP et sa date.
_SURCOTE_IPP = {
    ("fonction_publique", "2004", "1", "0"): (None, "2004-01-01"),
    ("fonction_publique", "2009", "1", "0"): (None, "2009-01-01"),
}

#: Les lignes du régime général, dans les versions de la fiche
#: ``surcote_regime_general`` (note de décision 0009, étape 3) : (version,
#: premier jour des trimestres, rang minimum, après l'âge majoré) → feuille de
#: l'IPP et jour où la lire.
_SURCOTE_IPP_DES_VERSIONS = {
    ("loi_de_2003", "2004-01-01", 1, False): ("apres_01_01_2004/moins_de_4_trimestres",
                                              "2004-01-01"),
    ("decret_de_2006", "2004-01-01", 1, False): ("apres_01_01_2004/moins_de_4_trimestres",
                                                 "2007-01-01"),
    ("decret_de_2006", "2004-01-01", 5, False): ("apres_01_01_2004/plus_de_5_trimestres",
                                                 "2007-01-01"),
    ("decret_de_2006", "2004-01-01", 1, True): ("apres_01_01_2004/partir_65_ans", "2007-01-01"),
    ("lfss_2009", "2009-01-01", 1, False): ("apres_01_01_2009", "2009-04-01"),
}


def _ipp_surcote(feuilles: dict) -> list:
    rendu = []
    lues = []
    for ligne in charger_csv(REFERENCE / "legislation" / "surcote_baremes.csv"):
        cle = (ligne["bareme"], ligne["debut"], ligne["rang_minimum"], ligne["apres_65_ans"])
        if cle in _SURCOTE_IPP:
            lues.append((" ".join(cle), ligne["taux"], *_SURCOTE_IPP[cle]))
    import yaml

    fiche = yaml.safe_load((REFERENCE / "regles" / "surcote_regime_general.yaml")
                           .read_text(encoding="utf-8"))
    for version in fiche["versions"]:
        for ligne in (version["contenu"].get("parametres") or {}).get("lignes") or []:
            cle = (version["id"], str(ligne["depuis"]), int(ligne["rang_minimum"]),
                   bool(ligne["apres_l_age_majore"]))
            if cle in _SURCOTE_IPP_DES_VERSIONS:
                lues.append((f"regime_general {cle[0]} {cle[2]} {int(cle[3])}",
                             str(ligne["taux"]), *_SURCOTE_IPP_DES_VERSIONS[cle]))
    for nom, valeur, feuille, jour in lues:
        parametre = (_IPP_FP + "surcote/taux_surcote_par_trimestre" if feuille is None
                     else _IPP_RG + "surcote/taux_surcote_par_trimestre_cotise_selon_"
                     "date_cotisation/" + feuille)
        taux = _ipp_en_vigueur(feuilles[parametre]["valeurs"], jour)[1]
        if taux is not None:
            rendu.append((nom, float(valeur), taux, _demi_unite(valeur)))
    return rendu


#: Ce que l'IPP lit autrement que le dépôt, et que le dépôt a tranché : la clé
#: de la marche, et le constat du registre (``baremes_ipp``) qui le dit.
_IPP_E11 = ("E11 : l'IPP omet cette revalorisation des salaires portés au compte, "
            "que sa propre série des pensions porte")
_IPP_E14 = ("E14 : l'IPP y avance une date, décale une valeur d'un an, recopie celle "
            "des artisans ou perd un chiffre ; le dépôt suit les fiches de la Cnav")

#: Les tables qu'aucun autre contrôle ne recoupe, et ce que l'IPP en porte :
#: (nom, lecture, écarts tranchés).
RECOUPEMENTS_IPP: tuple[tuple[str, Callable[[dict], list], dict[str, str]], ...] = (
    ("revalorisation_pensions", _ipp_pensions, {}),
    ("revalorisation_salaires", _ipp_salaires,
     {"1983-07-01": _IPP_E11, "1989-01-01": _IPP_E11}),
    ("revalorisation_pensions_fonction_publique", _ipp_pensions_fonction_publique, {}),
    # Les actifs que la réforme de 2023 n'atteint pas, nés avant le 1er septembre
    # 1966 : l'IPP s'arrête à la loi de 2010 (E6).
    ("categorie_active", _ipp_par_generation(
        "categorie_active.csv",
        (("age_ouverture", _IPP_FP + "aod_a/age_ouverture_droits_fonction_publique_"
          "active_selon_annee_naissance", True),
         ("age_annulation", _IPP_FP + "la_a/age_limite_fonction_publique_active_selon_"
          "annee_naissance", True)),
        "9999-12-31",
        lambda ligne: ligne["classement"] == "active" and float(ligne["generation"]) < 1966.6),
     {}),
    ("duree_services_actifs", _ipp_services_actifs, {}),
    ("surcote_baremes", _ipp_surcote, {}),
    ("assiette_avpf", _ipp_avpf,
     {"2014-01-01": "l'IPP arrondit à l'euro 169 fois le SMIC du 1er juillet 2013, "
                    "1 593,67 €"}),
    ("valeurs_service_datees, agirc", _ipp_valeurs_de_service(
        "agirc", _IPP_COMPLEMENTAIRES + "agirc/point/valeur_point_en_euros", "euros"), {}),
    # Sa colonne en euros arrondit les francs à quatre décimales : la nominale,
    # en francs jusqu'en 2000, se lit au centime près.
    ("valeurs_service_datees, arrco", _ipp_valeurs_de_service(
        "arrco", _IPP_COMPLEMENTAIRES + "arrco/point/valeur_point_en_nominal", "francs",
        euros_des=2001), {}),
    ("valeurs_service_datees, unirs", _ipp_valeurs_de_service(
        "unirs", _IPP_COMPLEMENTAIRES + "unirs/point/valeur_point_en_euros", "euros"),
     {"1996-01-01": "E15 : l'IPP date du 1er avril 1996 la valeur que la compilation "
                    "de la fédération sert dès le 1er janvier"}),
    ("valeurs_service_datees, agirc_arrco", _ipp_valeurs_de_service(
        "agirc_arrco", _IPP_COMPLEMENTAIRES + "agirc_arrco/point/valeur_point_en_euros",
        "euros"), {}),
    # Avant 1988, le dépôt tient ces valeurs de l'IPP lui-même
    # (cnav_points_avant_1973.py) : les comparer ne vérifierait qu'une copie.
    ("valeurs_service_datees, cancava_avant_1973", _ipp_valeurs_de_service(
        "cancava_avant_1973", _IPP + "independants/pt_cancava/"
        + _IPP_AVANT_1973.format("cancava") + "/valeur_annuelle", "francs", "1988-01-01"),
     {"2003-07-01": _IPP_E14}),
    ("valeurs_service_datees, organic_avant_1973", _ipp_valeurs_de_service(
        "organic_avant_1973", _IPP + "independants/pt_organic/"
        + _IPP_AVANT_1973.format("organic") + "/valeur_point_acquis_par_cotisations",
        "francs", "1988-01-01"),
     {"2009-04-01": _IPP_E14, "2011-04-01": _IPP_E14, "2012-04-01": _IPP_E14}),
)


def controle_recoupement_ipp() -> list[str]:
    """Une seconde lecture des tables qu'aucun autre contrôle ne recoupe.

    Les barèmes de l'Institut des politiques publiques transcrivent, date par
    date, les paramètres que le dépôt lit au Journal officiel ou chez la
    caisse. Ce contrôle les y confronte et ne certifie rien : l'IPP est une
    source secondaire, et c'est lui qui s'est trompé chaque fois que les deux
    lectures divergeaient (action 89, le 19 octobre 2026). Chaque écart
    tranché a son constat au registre (``baremes_ipp``) ; un écart neuf est
    SUSPECT jusqu'à ce qu'un texte le tranche. Les tables certifiées par
    ailleurs n'y sont pas : leur source primaire les recontrôle déjà.
    """
    try:
        brut = _lire_json("ipp_baremes_retraites.json",
                          "scripts/fetch/ipp_baremes_retraites.py")
    except SourceAbsente as erreur:
        return [f"IGNORÉ  recoupement à l'IPP : {erreur}"]
    feuilles = brut["feuilles"]
    marches = somme_ordonnee(len(feuille["valeurs"]) for feuille in feuilles.values())
    citees = somme_ordonnee(
        len(set(feuille["valeurs"]) & set(feuille.get("references") or {}))
        for feuille in feuilles.values())
    messages = [
        f"        recoupement à l'IPP, commit {brut.get('commit', '?')} du "
        f"{brut.get('date', '?')} : {len(feuilles)} paramètres, {marches} marches, "
        f"dont {citees} citent leur texte — une seconde lecture, qui ne certifie rien"]
    for nom, lire, declares in RECOUPEMENTS_IPP:
        try:
            comparaisons = lire(feuilles)
        except KeyError as manque:
            messages.append(f"IGNORÉ  recoupement à l'IPP, {nom} : l'IPP ne porte pas "
                            f"{manque}")
            continue
        if not comparaisons:
            messages.append(f"IGNORÉ  recoupement à l'IPP, {nom} : aucune marche commune")
            continue
        messages.extend(_verdict_ipp(nom, comparaisons, declares))
    return messages


#: Régime, assiette -> séries d'OpenFisca à additionner pour obtenir
#: la grandeur que la fiche porte, et le champ de la fiche quand ce n'est pas
#: `taux_cotisation_retraite`. La retenue de l'agent (`agent_seul`) se lit
#: telle quelle ; le RAFP additionne ses deux parts ; les ouvriers de l'État
#: suivent l'article L. 61 par renvoi, et donc la série de l'État.
CONFRONTATIONS_TAUX = (
    ("fonction_publique_etat", "hors_primes",
     "public", ("fonction_publique_etat",)),
    ("cnracl", "hors_primes", "public", ("cnracl",)),
    ("fspoeie", "hors_primes",
     "public", ("fonction_publique_etat",)),
    ("rafp", "primes_uniquement",
     "public", ("rafp_salarie", "rafp_employeur")),
    ("cancava", "plafonnee",
     "independants", ("artisans_base_plafonnee",)),
    ("organic", "plafonnee",
     "independants", ("commercants_base_plafonnee",)),
    ("rsi", "plafonnee",
     "independants", ("artisans_base_plafonnee",)),
    ("rsi", "plafonnee",
     "independants", ("independants_base_deplafonnee",), "taux_cotisation_deplafonnee"),
    ("rco_artisans", "plafonnee",
     "independants", ("rco_artisans_tranche_1",)),
    ("rco_artisans", "tranche_1_4_pass",
     "independants", ("rco_artisans_tranche_2",)),
    ("rci", "plafonnee", "independants", ("rci_tranche_1",)),
    ("rci", "tranche_1_4_pass",
     "independants", ("rci_tranche_2",)),
    ("cnavpl", "plafonnee_085_pass",
     "independants", ("cnavpl_tranche_1_085",)),
    ("cnavpl", "tranche_085_5_pass",
     "independants", ("cnavpl_tranche_2_085_5",)),
    ("cnavpl", "plafonnee", "independants", ("cnavpl_tranche_1",)),
    ("cnavpl", "plafonnee_5_pass",
     "independants", ("cnavpl_tranche_2",)),
)


def controle_vraisemblance_minimum_contributif() -> list[str]:
    """Confronte les montants servis du minimum contributif à OpenFisca-France-Pension.

    Le fichier du dépôt porte chaque date de revalorisation : les ancres du
    code, certifiées depuis la base LEGI, et entre elles ce que la Cnav a
    servi, transcrit de son barème au niveau ``haute``. OpenFisca transcrit
    les mêmes circulaires : on oppose à chaque ligne transcrite le montant
    qu'il porte À LA MÊME DATE — et rien quand il n'en porte aucune, sa série
    s'arrêtant en 2023.

    Un contrôle, pas une certification : les deux sont des transcriptions, à
    quelques centimes l'une de l'autre — douze mensualités arrondies contre un
    montant annuel —, et la ligne garde la valeur que la caisse publie.
    """
    try:
        changements = _lire_json("openfisca_minimum_contributif.json",
                                 "scripts/fetch/openfisca_minimum_contributif.py")["changements"]
    except SourceAbsente as erreur:
        return [f"IGNORÉ  vraisemblance minimum contributif : {erreur}"]
    lignes = charger_csv(REFERENCE / "legislation" / "minimum_contributif.csv")
    comparees, ecarts = 0, []
    for ligne in lignes:
        if ligne["fiabilite"] == "certifiee":
            continue
        cle = f"{ligne['mesure']}|{ligne['date']}"
        if cle not in changements:
            continue
        comparees += 1
        publie, saisi = changements[cle], float(ligne["valeur"])
        if abs(publie - saisi) > 0.5:
            ecarts.append(
                f"SUSPECT minimum contributif {cle} : fiche {saisi:.2f} €, "
                f"OpenFisca {publie:.2f} €"
            )
    return [
        f"OK      vraisemblance minimum contributif : {comparees} montants servis "
        f"comparés aux circulaires transcrites par OpenFisca-France-Pension, "
        f"{len(ecarts)} au-delà de cinquante centimes",
    ] + ecarts


def controle_montant_minimum_contributif() -> list[str]:
    """Dit les montants moyens du minimum contributif que la certification
    rejette, parce qu'ils dépassent le minimum majoré mensuel de leur année
    (:func:`_montants_minimum_contributif`).

    Un rejet n'est pas une anomalie à examiner : la valeur reste hors du
    fichier, et la ligne dit pourquoi, pour qu'aucune ne disparaisse sans
    bruit.
    """
    try:
        retenus, rejetes = _montants_minimum_contributif()
    except SourceAbsente as erreur:
        return [f"IGNORÉ  montant du minimum contributif : {erreur}"]
    messages = [
        f"OK      montant du minimum contributif : {len(retenus)} montants moyens "
        f"sous le minimum majoré mensuel de leur année, {len(rejetes)} rejetés"
    ]
    for cle, (montant, plafond) in rejetes.items():
        borne = (f"un minimum majoré de {plafond:.2f} € par mois" if plafond is not None
                 else "aucun minimum majoré connu cette année-là")
        messages.append(f"REJETÉ  minimum_contributif_montant {'/'.join(cle)} : "
                        f"{montant:.1f} € pour {borne}")
    return messages


def controle_vraisemblance_prix_anciens() -> list[str]:
    """Confronte l'inflation reconstituée d'avant 1950 à la seule série de
    l'INSEE qui remonte plus haut.

    `docs/limites.md` a longtemps écrit que le tableau « IPC depuis 1901 »
    n'existait qu'en fichier tableur, et que ce n'était « plus le format qui
    bloque, c'est l'adresse ». L'adresse est un IDBANK : `010605954`, le
    coefficient de transformation du franc et de l'euro, que la Banque de
    données macroéconomiques sert depuis 1901 par la même API que tout le
    reste.

    **Elle ne remplace pas la série saisie, et c'est mesurable.** Publiée à
    deux décimales sur une base 100 en 2015, elle vaut 0,20 en 1935 : un
    centième y pèse cinq points de taux, et les variations annuelles qu'on en
    tirerait seraient du bruit — la série donne +3,9 % pour 1930 quand le dépôt
    porte −2,5 %, et 0,0 % pour 1934 quand il porte −5,7 %. Le contrôle porte
    donc sur la DÉRIVE CUMULÉE, seule grandeur que cette précision autorise.

    L'étalonnage du contrôle est donné par la période où le dépôt est certifié :
    sur 1949-2025, la série des coefficients s'écarte déjà de 2,4 % de la série
    mensuelle certifiée. Un écart du même ordre sur 1930-1949 ne dit donc rien
    d'autre que la précision de l'instrument.
    """
    chemin = BRUT / "insee_bdm.json"
    if not chemin.exists():
        return [f"IGNORÉ  vraisemblance prix anciens : {chemin} absent "
                "(lancer scripts/fetch/insee_bdm.py)"]

    series = json.loads(chemin.read_text(encoding="utf-8"))["series"]
    coefficients = series.get("coefficient_prix_1901", {}).get("observations")
    if not coefficients:
        return ["IGNORÉ  vraisemblance prix anciens : série 010605954 absente "
                "du téléchargement"]
    indice = {int(a): float(v) for a, v in coefficients.items() if len(a) == 4}

    saisi = {int(l["annee"]): float(l["variation"])
             for l in charger_csv(REFERENCE / "macro" / "ipc_annuel.csv")}

    messages = []
    for debut, fin, etiquette in ((1930, 1949, "reconstituée"),
                                  (1949, 2025, "certifiée")):
        if debut not in indice or fin not in indice:
            continue
        publiee = indice[fin] / indice[debut]
        cumulee = 1.0
        for annee in range(debut + 1, fin + 1):
            cumulee *= 1.0 + saisi.get(annee, 0.0)
        ecart = cumulee / publiee - 1.0
        messages.append(
            f"OK      vraisemblance prix anciens {debut}-{fin} ({etiquette}) : "
            f"dépôt ×{cumulee:.2f}, INSEE 010605954 ×{publiee:.2f}, "
            f"écart cumulé {ecart:+.1%}"
        )
        if abs(ecart) > SEUIL_DERIVE_PRIX_ANCIENS:
            messages.append(
                f"SUSPECT prix anciens {debut}-{fin} : {ecart:+.1%} de dérive "
                f"cumulée, au-delà du seuil de "
                f"{SEUIL_DERIVE_PRIX_ANCIENS:.0%}"
            )
    return messages


def controle_vraisemblance_rendements() -> list[str]:
    """Confronte les rendements saisis aux valeurs du point désormais connues.

    ``rendements_points.csv`` n'est plus la source principale : le moteur
    accumule des points là où il a le prix d'achat. Le fichier reste utilisé
    pour les régimes que la série ne couvre pas, et ce contrôle mesure de
    combien ses estimations s'écartaient de la réalité — le rendement
    instantané n'étant rien d'autre que
    ``valeur_service / (taux_appel × salaire_reference)``.
    """
    try:
        valeurs = _charge_points()
    except SourceAbsente as erreur:
        return [f"IGNORÉ  vraisemblance rendements : {erreur}"]

    serie = {**valeurs["serie"], **valeurs["complements"]}

    def au(regime: str, annee: int, mesure: str, defaut: float | None = None):
        candidates = [
            cle for cle in serie
            if cle.startswith(f"{regime}|") and cle.endswith(f"|{mesure}")
            and int(cle.split("|")[1]) <= annee
        ]
        if not candidates:
            return defaut
        return serie[max(candidates, key=lambda cle: int(cle.split("|")[1]))]

    lignes = charger_csv(REFERENCE / "regimes" / "rendements_points.csv")
    comparees, ecarts = 0, []
    for ligne in lignes:
        regime, debut, fin = ligne["regime"], int(ligne["debut"]), int(ligne["fin"])
        publies = []
        for annee in range(debut, min(fin, 2026) + 1):
            reference = au(regime, annee, "salaire_reference")
            service = au(regime, annee, "valeur_service")
            if reference and service:
                publies.append(service / (reference * au(regime, annee, "taux_appel", 1.0)))
        if not publies:
            continue
        comparees += 1
        calcule = somme_ordonnee(publies) / len(publies)
        saisi = float(ligne["rendement"])
        if abs(calcule - saisi) > 0.005:
            ecarts.append(
                f"SUSPECT rendement {regime} {debut}-{fin} : fiche {saisi:.2%}, "
                f"valeurs du point {calcule:.2%} en moyenne"
            )
    return [
        f"OK      vraisemblance rendements : {comparees} périodes confrontées aux "
        f"valeurs du point, {len(ecarts)} au-delà de 0,5 point",
        "        les régimes sans valeur du point publiée restent calculés au rendement",
    ] + ecarts


def controle_vraisemblance_ircantec() -> list[str]:
    """Confronte les barèmes Ircantec du producteur à ceux d'OpenFisca.

    C'est le seul régime pour lequel le dépôt dispose des deux : la Caisse des
    dépôts, qui gère l'Ircantec, et OpenFisca, qui la transcrit. Mesurer leur
    écart, c'est mesurer ce que vaut la transcription là où on ne peut pas la
    confronter — c'est-à-dire pour tous les autres régimes en points.
    """
    try:
        producteur = _serie_json("cdc_ircantec.json", "scripts/fetch/cdc_ircantec.py")
        transcription = _charge_points()["serie"]
    except SourceAbsente as erreur:
        return [f"IGNORÉ  vraisemblance Ircantec : {erreur}"]

    communes = sorted(set(producteur) & set(transcription))
    ecarts = [
        f"        écart {cle.replace('|', '/')} : Caisse des dépôts "
        f"{producteur[cle]}, OpenFisca {transcription[cle]}"
        for cle in communes
        if abs(producteur[cle] - transcription[cle]) > 1e-4
    ]
    return [
        f"OK      vraisemblance Ircantec : {len(communes)} valeurs comparées "
        f"producteur / transcription, {len(ecarts)} en désaccord",
    ] + ecarts[:6]


def controle_vraisemblance_point_insee() -> list[str]:
    """Confronte les valeurs du point d'OpenFisca à celles que l'INSEE publie.

    L'Ircantec mise à part, aucun producteur ne diffuse ses barèmes en série :
    la transcription d'OpenFisca était donc invérifiable pour les régimes qui
    pèsent le plus lourd, l'Agirc et l'Arrco. L'INSEE en diffuse la valeur de
    service depuis 2001, mensuelle, sous trois idbanks. Ce n'est pas le
    producteur, mais c'est une seconde transcription publique et indépendante :
    leur accord dit ce que vaut la première là où on ne peut pas remonter à la
    caisse.

    La tolérance est plus large que partout ailleurs — l'INSEE arrondit à quatre
    décimales, quand OpenFisca garde la conversion exacte depuis les francs.
    """
    try:
        insee = _point_insee()
        transcription = _cles_points("serie", substituees=False)
    except SourceAbsente as erreur:
        return [f"IGNORÉ  vraisemblance point Agirc-Arrco : {erreur}"]

    comparees, ecarts, ajoutees = 0, [], 0
    for regime, valeurs in sorted(insee.items()):
        for annee, valeur in sorted(valeurs.items()):
            cle = (regime, str(annee), "valeur_service")
            if cle not in transcription:
                ajoutees += 1
                continue
            comparees += 1
            if abs(transcription[cle] - valeur) > 1e-4:
                ecarts.append(
                    f"        écart {regime}/{annee} : INSEE {valeur}, "
                    f"OpenFisca {transcription[cle]}"
                )

    messages = [
        f"OK      vraisemblance point Agirc-Arrco : {comparees} années comparées "
        f"INSEE / OpenFisca, {len(ecarts)} en désaccord",
    ]
    if ajoutees:
        messages.append(
            f"        {ajoutees} année(s) que seul l'INSEE couvre, versées au "
            f"niveau haute : la transcription s'arrête avant lui"
        )
    return messages + ecarts[:6]


def controle_vraisemblance_plafond() -> list[str]:
    """Confronte le plafond d'OpenFisca à celui publié par l'INSEE, sur 2002-2026.

    C'est ce recoupement qui autorise à se servir d'OpenFisca pour les années
    anciennes : là où les deux sources se recouvrent, elles doivent tomber
    d'accord au centime près, faute de quoi la transcription est suspecte.
    """
    try:
        openfisca = _serie_json("openfisca_plafond.json",
                                "scripts/fetch/openfisca_plafond.py")
        insee = {cle[0]: valeur for cle, valeur in source_plafond().items()}
    except SourceAbsente as erreur:
        return [f"IGNORÉ  vraisemblance plafond : {erreur}"]

    communes = sorted(set(openfisca) & set(insee))
    anomalies = [
        f"SUSPECT plafond {annee} : OpenFisca {openfisca[annee]:.0f} €, "
        f"INSEE {insee[annee]:.0f} € — transcription à revoir"
        for annee in communes if abs(openfisca[annee] - insee[annee]) > 1.0
    ]
    return [
        f"OK      vraisemblance plafond : {len(communes)} années comparées "
        f"OpenFisca / INSEE, {len(anomalies)} en désaccord",
    ] + anomalies


# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    analyseur.add_argument(
        "--appliquer", action="store_true",
        help="aligne les séries de référence sur les sources et les certifie",
    )
    arguments = analyseur.parse_args(argv)

    messages: list[str] = []
    journal: dict[str, dict] = {}
    retires: set[str] = set()
    for certification in CERTIFICATIONS:
        lignes, trace = certification.confronter(arguments.appliquer)
        messages.extend(lignes)
        if trace is None:
            retires.add(certification.nom)
        elif trace:
            journal[certification.nom] = trace

    messages.append("")
    messages.extend(controle_coherence_interne())
    messages.extend(controle_ventilation_depenses())
    messages.extend(controle_part_droits_derives())
    messages.extend(controle_solde_retraite())
    messages.extend(controle_base_comptable_retraite())
    messages.extend(controle_transferts_retraite())
    messages.extend(controle_part_salariale())
    messages.append("")
    messages.extend(controle_vraisemblance_inflation())
    messages.extend(controle_vraisemblance_prix_anciens())
    messages.extend(controle_vraisemblance_esperance_65())
    messages.extend(controle_vraisemblance_age_annulation())
    messages.extend(controle_vraisemblance_minimum_garanti())
    messages.extend(controle_vraisemblance_plafond())
    messages.extend(controle_vraisemblance_cotisations())
    messages.extend(controle_ancrage_taux_cotisation())
    messages.extend(controle_recoupement_ipp())
    messages.extend(controle_vraisemblance_minimum_contributif())
    messages.extend(controle_montant_minimum_contributif())
    messages.extend(controle_vraisemblance_rendements())
    messages.extend(controle_vraisemblance_ircantec())
    messages.extend(controle_vraisemblance_point_insee())

    for message in messages:
        print(message)

    if arguments.appliquer and (journal or retires):
        # Le journal se COMPLÈTE, il ne se remplace pas. Les récupérateurs sont
        # indépendants et lents : on lance rarement les onze d'un coup, et
        # réécrire le fichier à partir des seules sources présentes ce jour-là
        # effacerait la trace de toutes les autres — c'est-à-dire la seule
        # pièce qui, sur un dépôt fraîchement cloné, dise d'où viennent les
        # valeurs certifiées.
        JOURNAL.parent.mkdir(parents=True, exist_ok=True)
        consigne = {}
        if JOURNAL.exists():
            consigne = json.loads(JOURNAL.read_text(encoding="utf-8")).get("series", {})
        consigne.update(journal)
        for nom in retires:
            consigne.pop(nom, None)
        JOURNAL.write_text(
            json.dumps({"dernier_passage_le": date.today().isoformat(),
                        "series": consigne},
                       ensure_ascii=False, indent=1, sort_keys=True),
            encoding="utf-8",
        )
        print(f"\nCertification consignée dans {JOURNAL.relative_to(RACINE)}")
    elif not arguments.appliquer:
        print(
            "\nAucune valeur n'a été écrite : relancer avec --appliquer pour "
            "aligner les séries sur les sources et les faire passer au niveau "
            "certifiee. Ce qui reste hors de portée d'une source automatisable "
            "est énuméré dans docs/limites.md §1."
        )

    anomalies = [m for m in messages
                 if m.startswith(("ÉCART", "TROU", "SUSPECT", "MANQUE"))]
    if anomalies:
        print(f"\n{len(anomalies)} point(s) à examiner", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
