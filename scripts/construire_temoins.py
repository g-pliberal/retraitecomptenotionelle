#!/usr/bin/env python3
"""Fabrique les cas-témoins du moteur d'une carrière et des pages du site.

Le moteur JavaScript de ``moteur/js/`` fait foi (note de décision 0005) : une
règle s'y écrit d'abord, contre ses sources, et son jumeau Python la suit, au
bit près, jusqu'au retrait de sa paire (action 161). Ce script fige ce que le
site calcule et ce qu'il écrit :

* ``tests/temoins/simulations.json`` — un jeu de carrières et de réglages, avec
  la sortie complète de ``Comparaison.dictionnaire()`` pour chacun, que le
  portage simule comme le site la simule (``pont.simulations``) et que le
  Python écrit sous la table des types du pont. Le moteur Python, tant qu'il
  garde ses jumeaux, refait chacun (``tests/test_pont.py``) ;
* ``tests/temoins/pages.json`` — le HTML rendu de chaque page du site, par le
  site lui-même : son texte n'est écrit qu'en JavaScript (docs/architecture.md,
  § 8), et ``web/site.py`` le fait rendre par node, sur le paquet
  ``moteur/donnees.json`` — qu'il faut donc avoir reconstruit d'abord. Son
  ``corps`` est une liste de morceaux, une ligne ou un élément chacun
  (``retraite_notionnelle.lignes``), dont la concaténation rend la page ;
* ``tests/temoins/servis.json`` — le scénario 1 que le portage sert à chaque
  cas des confrontations des tests (``outils_pont.servi_et_fige``), refait de
  ses propres requêtes : la référence qui remplace le moteur Python qui les
  refaisait (action 161, étape 8b) ;
* ``tests/temoins/sorties.json`` — l'empreinte de ce que chaque script de
  comparaison de ``tests/js/`` écrit de chacune de ses entrées
  (``outils_sorties.sortie_figee``), refaite en relançant le script (action
  161, étape 8c) ;
* ``tests/temoins/valeurs.json`` — l'empreinte de ce que le portage rend à une
  fonction Python dans les confrontations du pont (``outils_valeurs.valeur_figee``),
  refaite en relançant, sous ``FIGER_VALEURS=1``, chaque test qui en fige une
  (action 161, étape 8d) ;
* ``tests/temoins/droit.json`` — l'empreinte de ce que le portage rend de
  chaque demande que les tests font au droit (``outils_pont.droit_et_fige``),
  refaite en relançant, sous ``FIGER_DROIT``, chaque test qui en fait une
  (action 161, étape 8e).

Ces fichiers sont versionnés : une différence de chiffre entre les deux
implémentations fait échouer la confrontation du moteur Python, et une
modification voulue du modèle, ou du texte du site, apparaît en diff dans le
dépôt, chiffre par chiffre et mot par mot. C'est ce qui rend le portage
vérifiable plutôt que crédible.

    python scripts/construire_temoins.py            # régénère les témoins
    python scripts/construire_temoins.py --verifier # échoue s'ils sont périmés
    python scripts/construire_temoins.py --servis   # le témoin des servis seul
    python scripts/construire_temoins.py --sorties  # le témoin des sorties seul
    python scripts/construire_temoins.py --valeurs  # le témoin des valeurs seul
    python scripts/construire_temoins.py --droit    # le témoin du droit seul
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle import pont  # noqa: E402
from retraite_notionnelle.donnees.affiliations import Affiliations  # noqa: E402
from retraite_notionnelle.config import RACINE_DONNEES  # noqa: E402
from retraite_notionnelle.lignes import html_en_morceaux  # noqa: E402
from retraite_notionnelle.web.site import module, rendre  # noqa: E402

DOSSIER = RACINE / "tests" / "temoins"
SIMULATIONS = DOSSIER / "simulations.json"
PAGES = DOSSIER / "pages.json"
#: Le témoin des servis (``tests/outils_pont.py``, :func:`servi_et_fige`) :
#: ce que le portage sert aux cas des confrontations du scénario 1, refait ici
#: de ses propres requêtes ; un cas neuf y entre par ``FIGER_SERVIS=1``.
SERVIS = DOSSIER / "servis.json"
#: Le témoin des sorties (``tests/outils_sorties.py``) : l'empreinte de ce que
#: les scripts de comparaison écrivent de leurs entrées ; une entrée neuve y
#: entre par ``FIGER_SORTIES=1``.
SORTIES = DOSSIER / "sorties.json"
#: Le témoin des valeurs (``tests/outils_valeurs.py``) : l'empreinte de ce que
#: le portage rend à une fonction Python, sous le nom que le test lui donne.
VALEURS = DOSSIER / "valeurs.json"
#: Le témoin du droit (``tests/outils_pont.py``) : l'empreinte de ce que le
#: portage rend de chaque demande au droit, sous l'empreinte de la demande.
DROIT = DOSSIER / "droit.json"

#: Réglages du cas de base. Chaque cas ci-dessous en dérive.
BASE = {
    "naissance": "1975", "sexe": "H", "statut": "salarie_prive_non_cadre",
    "debut": "21", "liquidation": "64", "salaire": "1", "profil": "ascendant",
    "primes": "0", "enfants": "0", "interruptions": "",
    "indexation": "triple_lock_inverse", "age_reference": "fixe_apres_bascule",
    "table": "unisexe", "conversion_acquis": "reference",
    "projection": "cor_reference", "emploi": "cor_2026", "stock": "prix",
    "bascule": "2026", "euros": "2026",
}

#: Statuts couverts par le balayage « un statut, une génération ». LA LISTE EST
#: EXHAUSTIVE, et un test l'y oblige : un statut absent d'ici n'est comparé à
#: rien: le portage JavaScript peut alors s'écarter du modèle Python sans que
#: rien ne le dise. C'est exactement ce qui est arrivé à `tranche_1_3_pass`,
#: ajoutée d'un seul côté — seul le témoin d'un statut qui l'empruntait l'a
#: montrée, et treize statuts n'en avaient aucun.
#: Les générations auxquelles chaque statut est simulé, en plus du cas de
#: base né en 1975 ; un test exige qu'il y en ait au moins cinq, dont une
#: née avant 1934 et une après 1961.
GENERATIONS_BALAYEES = (1925, 1935, 1945, 1955, 1965)

STATUTS = (
    "salarie_prive_non_cadre", "salarie_prive_cadre", "fonctionnaire_etat",
    "fonctionnaire_etat_actif", "fonctionnaire_etat_super_actif", "policier", "icna",
    "fonctionnaire_territorial_hospitalier",
    "fonctionnaire_territorial_hospitalier_actif", "fonctionnaire_hospitalier_actif",
    "aide_soignant",
    "fonctionnaire_territorial_hospitalier_super_actif", "sapeur_pompier_professionnel",
    "ouvrier_etat_actif", "militaire", "militaire_officier",
    "contractuel_public", "contractuel_public_non_cadre", "agent_sncf",
    "agent_sncf_conduite", "agent_ratp", "agent_ratp_tableau_a", "agent_ratp_sedentaire",
    "agent_ieg", "artisan", "commercant",
    "conjoint_collaborateur_artisan", "conjoint_collaborateur_commercant", "profession_liberale",
    "liberal_non_reglemente",
    "exploitant_agricole", "collaborateur_agricole", "salarie_agricole", "avocat", "marin",
    "agent_banque_de_france", "clerc_de_notaire", "mineur", "ouvrier_etat",
    "personnel_opera", "personnel_comedie_francaise", "sans_activite",
    "maitre_enseignement_prive", "maitre_enseignement_prive_instituteur",
    "medecin_liberal", "elu_local", "elu_local_affilie_en_1992",
    "elu_local_ayant_cesse_son_activite",
    "salarie_saint_pierre_et_miquelon", "salarie_mayotte", "independant_mayotte",
    "auteur_dramatique",
    "auteur_lyrique", "gerant_debit_tabac", "micro_entrepreneur", "parlementaire", "senateur",
    "membre_cese", "salarie_polynesie", "salarie_nouvelle_caledonie",
    "salarie_wallis_et_futuna", "fonctionnaire_pacifique",
    "salarie_regime_professionnel_integre", "chirurgien_dentiste_ou_sage_femme", "expert_comptable",
    "pharmacien", "biologiste_liberal", "sage_femme", "medecin_liberal_secteur_2", "auxiliaire_medical", "veterinaire", "officier_ministeriel",
    "artiste_auteur", "ecrivain", "ministre_du_culte", "membre_congregation",
    "personnel_navigant",
    "agent_general_assurance", "notaire", "notaire_alsace_moselle",
    "agent_seita", "agent_port_strasbourg", "agent_chemins_fer_secondaires",
    "agent_chemins_fer_secondaires_actif",
    "agent_statutaire_canssm",
    "agent_cci_roubaix", "agent_cci_paris",
    "agent_compagnie_generale_eaux", "ministre_culte_concordataire",
    "salarie_prive_non_cadre_entreprise_recente", "salarie_prive_cadre_entreprise_recente",
    "salarie_prive_non_cadre_generalise_en_1973",
)


def debut_admissible(statut: str, naissance: int,
                     affiliations: Affiliations | None = None) -> int | None:
    """L'âge de début du cas de base, ou le plus tardif que la fermeture admet.

    Un statut fermé aux nouveaux entrants — les mines depuis septembre 2010,
    la SEITA depuis juillet 1980 — ne se déclare qu'à qui y est entré avant, et le
    formulaire refuse les autres. Le balayage entre donc dans ces statuts
    l'année qui précède la fermeture quand vingt et un ans est trop tard, et
    renonce à la génération qui ne peut plus y entrer à quatorze ans : un
    agent des chemins de fer secondaires né en 1975 n'est qu'un salarié du
    privé, et son témoin ne comparerait rien.
    """
    affiliations = affiliations or Affiliations(RACINE_DONNEES)
    debut = int(BASE["debut"])
    fermeture = affiliations.fermeture_entrants(statut)
    if fermeture is None:
        return debut
    # La dernière année où l'on y entre encore : celle de la fermeture même,
    # quand elle tombe en cours d'année (les chemins de fer secondaires, au
    # 1er octobre 1954), la précédente quand elle tombe au 1er janvier.
    dernier = fermeture.annee - (1 if fermeture.mois == 1 else 0) - naissance
    if dernier < module("saisie").AGE_DEBUT_MINIMAL:
        return None
    return min(debut, dernier)


def lignes_releve(premiere: int, derniere: int, statut: str, revenu: float,
                  progression: float = 1.025,
                  trimestres: int | None = 4) -> str:
    """Un relevé de carrière écrit ligne à ligne, dans le format du formulaire.

    Les montants sont ceux de CHAQUE ANNÉE, en euros de cette année-là : c'est
    l'unité du relevé, et la seule du modèle qui ne passe par aucune conversion.
    La progression géométrique n'imite aucune carrière réelle — elle fabrique
    des montants distincts d'une année à l'autre, ce qu'il faut pour que le
    témoin voie bouger un salaire annuel moyen.
    """
    lignes = []
    for rang, annee in enumerate(range(premiere, derniere + 1)):
        montant = round(revenu * progression ** rang)
        suffixe = "" if trimestres is None else f":{trimestres}"
        lignes.append(f"{annee}:{statut}:{montant}{suffixe}")
    return ",".join(lignes)


def _cas_releve() -> list[tuple[str, dict]]:
    """Les carrières LUES, celles que le relevé décrit au lieu de les déduire.

    Ce chemin ne partage avec la carrière paramétrique que la construction de
    l'année — ``_ligne_annuelle`` — et tout le reste lui est propre : le format
    du relevé, ses refus, la fraction de l'année du départ, les trimestres
    déclarés qui l'emportent sur ceux que le montant commanderait. Sans ces cas,
    le portage JavaScript de tout cela ne serait comparé à rien.
    """
    prive = lignes_releve(1998, 2038, "salarie_prive_non_cadre", 14000)
    jusqu_en_2024 = lignes_releve(1998, 2024, "salarie_prive_non_cadre", 14000)
    return [
        # Le cas nu : quarante et une années pleines, quatre trimestres chacune.
        ("releve_prive", {"releve": prive}),
        # Sans les trimestres : le modèle les déduit du montant cotisé, comme
        # il le fait d'une carrière paramétrique.
        ("releve_sans_trimestres", {
            "releve": lignes_releve(1998, 2038, "salarie_prive_non_cadre",
                                    14000, trimestres=None),
        }),
        # Les trimestres DÉCLARÉS l'emportent : deux par an sur un salaire qui
        # en vaudrait quatre, c'est le temps partiel qu'aucun montant ne dit.
        ("releve_trimestres_declares", {
            "releve": lignes_releve(1998, 2038, "salarie_prive_non_cadre",
                                    14000, trimestres=2),
        }),
        # Deux régimes dans une vie, la coupure au 1er janvier : le relevé ne
        # connaît que l'année, il n'a donc pas d'année partagée.
        ("releve_deux_statuts", {
            "releve": lignes_releve(1998, 2015, "salarie_prive_non_cadre", 14000)
            + "," + lignes_releve(2016, 2038, "fonctionnaire_etat", 26000),
        }),
        # Entré à la RATP en mars 2023, avant sa fermeture de septembre : le mois
        # que le relevé ne porte pas, et que la page demande cette année-là.
        ("releve_entree_l_annee_de_la_fermeture", {
            "releve": lignes_releve(1998, 2022, "salarie_prive_non_cadre", 14000)
            + "," + lignes_releve(2023, 2038, "agent_ratp", 40000),
            "entree_agent_ratp": "2023-03",
        }),
        # Le champ « Interruptions » reste lu : il donne à l'année son motif, ce
        # que le relevé ne sait pas dire. Le revenu de la ligne devient alors le
        # salaire de référence des régimes complémentaires.
        ("releve_avec_interruption", {
            "releve": prive, "interruptions": "2005:2008:chomage_indemnise",
        }),
        # L'année du départ, tronquée par la date de liquidation : sept mois
        # travaillés, deux trimestres civils au plus, et un revenu que la
        # fraction annualise.
        ("releve_annee_du_depart_tronquee", {
            "releve": lignes_releve(1998, 2039, "salarie_prive_non_cadre", 14000),
            "liquidation": "64", "liquidation_mois": "8",
        }),
        # La fonction publique et son assiette de primes, qui ne se lit sur
        # aucun relevé et reste donc un paramètre.
        ("releve_fonction_publique", {
            "releve": lignes_releve(1998, 2038, "fonctionnaire_etat", 22000),
            "primes": "0.22",
        }),
        # Une carrière achevée, en euros d'avant l'euro : le relevé d'un assuré
        # né en 1950 porte des montants de 1970, et le modèle ne les convertit
        # pas — il les prend pour ce qu'ils sont, les euros de leur année.
        ("releve_generation_1950", {
            "naissance": "1950", "liquidation": "60",
            "releve": lignes_releve(1970, 2009, "salarie_prive_cadre", 3500),
        }),
        # Un trou dans la carrière : le relevé saute les années où rien n'a été
        # gagné, et rien ne les remplace — c'est ce qu'un relevé fait.
        ("releve_annees_manquantes", {
            "releve": lignes_releve(1998, 2010, "salarie_prive_non_cadre", 14000)
            + "," + lignes_releve(2018, 2038, "artisan", 25000),
        }),
        # Après sa dernière année, en revanche, le relevé se prolonge jusqu'au
        # départ : la dernière année poursuivie, son revenu au rythme du
        # salaire moyen (`releveProlonge`, moteur/js/contexte.js).
        ("releve_prolonge_jusqu_au_depart", {"releve": jusqu_en_2024}),
        # Les années ajoutées prennent le motif que la saisie leur donne :
        # chômage, puis plus d'activité du tout.
        ("releve_prolonge_interrompu", {
            "releve": jusqu_en_2024,
            "interruptions": "2028:2029:chomage_indemnise,2035:2039:sans_activite",
        }),
        # Une période à l'étranger vide les années qu'elle occupe.
        ("releve_prolonge_a_l_etranger", {
            "releve": jusqu_en_2024, "etranger1_pays": "DE",
            "etranger1_debut": "2030-01", "etranger1_fin": "2032-07",
            "etranger1_activite": "salariee",
        }),
        # La retraite progressive met à temps partiel les années qu'elle touche.
        ("releve_prolonge_progressive", {
            "releve": jusqu_en_2024, "progressive": "62", "quotite": "60",
        }),
        # La radiation pour invalidité arrête l'emploi de fonctionnaire qu'elle
        # clôt : le relevé ne se prolonge pas au-delà.
        ("releve_prolonge_radiation", {
            "releve": lignes_releve(1998, 2024, "fonctionnaire_etat", 22000),
            "radiation_invalidite": "2030-06", "taux_invalidite": "60",
        }),
    ]


def _cas() -> list[dict]:
    """Jeu de cas couvrant chaque branche du moteur au moins une fois."""
    cas: list[tuple[str, dict]] = [("base", {})]
    affiliations = Affiliations(RACINE_DONNEES)

    def cas_statut(nom: str, statut: str, naissance: int, date: str | None = None) -> None:
        debut = debut_admissible(statut, naissance, affiliations)
        if debut is None:
            return
        modifications = {"statut": statut, "naissance": date or str(naissance)}
        if debut != int(BASE["debut"]):
            modifications["debut"] = str(debut)
        cas.append((nom, modifications))

    # Un statut d'affiliation après l'autre : c'est le catalogue des régimes,
    # les assiettes à tranches et les régimes en points qui sont balayés ici.
    # Le statut de la base, né la même année, est le témoin ``base`` lui-même.
    for statut in STATUTS:
        if statut != BASE["statut"]:
            cas_statut(f"statut_{statut}", statut, int(BASE["naissance"]))

    # Générations : la même carrière déplacée dans le temps traverse toutes les
    # ruptures législatives, et l'écart d'indexation entre époques.
    for naissance in (1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2005):
        cas.append((f"generation_{naissance}", {"naissance": str(naissance)}))

    # CHAQUE STATUT À DEUX ÂGES DE PLUS, et c'est le balayage qui manquait. Le
    # balayage par statut ci-dessus ne connaît qu'une génération, née en 1975 :
    # il ne visite donc que les périodes RÉCENTES de chaque fiche de régime, et
    # un régime qui appliquerait le droit de 2023 à toute son histoire y passe
    # invisible. C'est ce qui est arrivé au régime des salariés agricoles, qui
    # portait une seule période de 1930 à aujourd'hui : la corriger n'a déplacé
    # aucun témoin.
    # Une carrière née en 1935 liquide vers 1999 — avant la réforme de 2003,
    # sous la durée requise de 150 ou 160 trimestres et les dix meilleures
    # années ; une carrière née en 1955 liquide vers 2019, entre Balladur et la
    # réforme de 2023.
    # UNE QUATRIÈME GÉNÉRATION, NÉE EN 1925, parce que les tables par génération
    # ne répondent pas toutes en deçà de 1934 : la durée requise n'y répondait
    # pas, et chaque fiche retombait sur la sienne — celle d'aujourd'hui. La
    # correction n'a déplacé aucun témoin, faute d'un cas assez vieux pour la
    # voir. Celle-ci liquide vers 1990.
    # DEUX GÉNÉRATIONS DE PLUS, NÉES EN 1945 ET 1965 : la première liquide
    # entre 2005 et 2010, sous la loi Fillon et avant la loi Woerth, la seconde
    # après 2027, à soixante-quatre ans et cent soixante-douze trimestres.
    # Aucune des quatre autres ne visitait ces deux états du droit.
    for naissance in GENERATIONS_BALAYEES:
        for statut in STATUTS:
            cas_statut(f"statut_{statut}_{naissance}", statut, naissance)
    # ET CHAQUE STATUT NÉ UN 20 SEPTEMBRE : un autre mois que janvier, un autre
    # jour que le 1er. Le jour décide du mois d'où les âges se comptent, le mois
    # des générations que la loi coupe en cours d'année ; les témoins naissaient
    # presque tous le 1er janvier, où une lecture de la naissance mal triée ne
    # fait aucun bruit (action 132).
    for statut in STATUTS:
        cas_statut(f"statut_{statut}_ne_le_20_septembre_1968", statut, 1968,
                   "1968-09-20")

    # Âges de liquidation : départ très anticipé, à l'heure, très différé ;
    # à soixante-quatre ans, l'âge de la base, c'est le témoin ``base``.
    for age in ("52", "57", "60", "62", "67", "70"):
        cas.append((f"liquidation_{age}", {"liquidation": age}))
    # LES DÉPARTS TRÈS TARDIFS, que la saisie accepte depuis le 10 octobre 2026
    # (action 151) : jusqu'au dernier âge que les tables de mortalité
    # convertissent en rente. Aucun témoin ne partait après soixante-dix ans, et
    # le diviseur n'était jamais pris si près de la fin des tables.
    for age in ("90", str(module("saisie").AGE_LIQUIDATION_MAXIMAL)):
        cas.append((f"liquidation_{age}", {"liquidation": age}))
    # LA LIMITE D'ÂGE DES FONCTIONNAIRES (action 151, étape 3) : le départ
    # saisi la passe, et la radiation des cadres arrête les services et date
    # la pension du code des pensions, avec les exceptions que le départ
    # demande — le maintien jusqu'à soixante-dix ans, le recul du parent de
    # trois enfants, les prolongations de l'actif —, ou la limite la plus haute
    # de sa catégorie pour le militaire, ou celle de 1975 pour un sédentaire
    # né en 1912.
    for nom, modifications in (
        ("limite_age_sedentaire", {"statut": "fonctionnaire_etat", "liquidation": "75"}),
        ("limite_age_sedentaire_trois_enfants", {
            "statut": "fonctionnaire_etat", "liquidation": "75", "enfants": "3"}),
        ("limite_age_policier", {"statut": "policier", "liquidation": "70"}),
        ("limite_age_aide_soignant_1952", {
            "statut": "aide_soignant", "naissance": "1952", "liquidation": "70"}),
        ("limite_age_officier", {"statut": "militaire_officier", "liquidation": "70"}),
        ("limite_age_sedentaire_1912", {
            "statut": "fonctionnaire_etat", "naissance": "1912", "liquidation": "72"}),
        # Étape 4 : l'agent contractuel, l'ouvrier de l'État, sédentaire sous
        # les paliers du décret de 2004 ou insalubre prolongé jusqu'à la
        # limite des autres, et le cheminot, chacun sous sa propre fiche.
        ("limite_age_contractuel", {"statut": "contractuel_public", "liquidation": "75"}),
        ("limite_age_ouvrier_insalubre", {"statut": "ouvrier_etat_actif", "liquidation": "75"}),
        ("limite_age_ouvrier_1945", {
            "statut": "ouvrier_etat", "naissance": "1945", "liquidation": "68"}),
        ("limite_age_cheminot_1960", {
            "statut": "agent_sncf", "naissance": "1960", "liquidation": "75"}),
        # Étape 6 : l'agent des IEG, dont la carrière incomplète ne prolonge pas
        # au-delà de la durée du taux maximum moins cent cinquante trimestres,
        # le personnel de l'Opéra, prolongé de dix trimestres, et l'agent de
        # la SEITA, à soixante-cinq ans sans exception.
        ("limite_age_ieg_1955", {
            "statut": "agent_ieg", "naissance": "1955", "debut": "40", "liquidation": "72"}),
        ("limite_age_opera_1950", {
            "statut": "personnel_opera", "naissance": "1950", "debut": "40",
            "liquidation": "70"}),
        ("limite_age_seita_1940", {
            "statut": "agent_seita", "naissance": "1940", "liquidation": "68"}),
        # Étape 8 : l'agent de la Banque de France né en 1958, à soixante-six
        # ans et trois mois (article 241), prolongé de dix trimestres pour
        # carrière incomplète (article 242-1).
        ("limite_age_banque_de_france_1958", {
            "statut": "agent_banque_de_france", "naissance": "1958", "debut": "40",
            "liquidation": "72"}),
        # Étape 9 : l'agent des IEG avant 2008, admis d'office à la retraite le
        # jour où il réunit ses vingt-cinq ans de services, passé cinquante-cinq
        # ans, ou à soixante ans sans eux (décret n° 54-50, article 2).
        ("limite_age_ieg_1940_entre_a_32_ans", {
            "statut": "agent_ieg", "naissance": "1940", "debut": "32", "liquidation": "68"}),
        ("limite_age_ieg_1940_entre_a_40_ans", {
            "statut": "agent_ieg", "naissance": "1940", "debut": "40", "liquidation": "68"}),
    ):
        cas.append((nom, modifications))
    cas.append(("liquidation_demi", {"liquidation": "64.5", "debut": "20.5"}))
    # LA DURÉE MAJORÉE APRÈS L'ÂGE DU TAUX PLEIN : 2,5 % de la durée par
    # trimestre écoulé au-delà de cet âge, pour qui n'a pas la durée (R. 351-7).
    # Aucun témoin ne partait si tard sans la durée, et la règle passait donc
    # inaperçue des deux moteurs. Ces deux-là commencent tard et partent après
    # l'âge : l'un sous la règle de 1983, bornée aux 150 trimestres du seul
    # régime général, l'autre sous celle de 2004, qui regarde tous les régimes.
    cas.append(("duree_majoree_regle_de_1983", {
        "naissance": "1925", "debut": "35", "liquidation": "68",
    }))
    cas.append(("duree_majoree_regle_de_2004", {"debut": "38", "liquidation": "69"}))
    # La même règle chez un artisan liquidé à part des salariés (D. 634-5).
    cas.append(("duree_majoree_artisan", {
        "statut": "artisan", "naissance": "1940", "debut": "35", "liquidation": "68",
    }))
    # LA TRANCHE C DE L'AGIRC D'AVANT 2016 : un cadre payé au-delà de quatre
    # plafonds, parti à soixante-deux ans avec la durée. Ses autres points
    # sont servis sans coefficient ; ceux de la tranche C constitués jusqu'en
    # 2015 gardent le coefficient pour âge, cinq ans avant soixante-sept ans.
    # Aucun témoin cadre n'était payé si haut.
    cas.append(("tranche_c_d_avant_2016", {
        "statut": "salarie_prive_cadre", "salaire": "8", "profil": "plat",
        "naissance": "1955", "debut": "20", "liquidation": "62",
    }))
    # Le même, né en 1960 et parti en 2022 : les points convertis à la fusion
    # de 2019 gardent la tranche C d'avant 2016 à part (accord du 17 novembre
    # 2017, articles 52 et 102).
    cas.append(("tranche_c_apres_la_fusion", {
        "statut": "salarie_prive_cadre", "salaire": "8", "profil": "plat",
        "naissance": "1960", "debut": "20", "liquidation": "62",
    }))
    # LE PLAFOND D'ÂGE DES MARINS : vingt-cinq annuités au plus si la pension
    # est demandée avant cinquante-cinq ans (R. 13 de leur code). Aucun témoin
    # ne visitait cette branche — celui-ci part à cinquante ans après une
    # carrière commencée à vingt, quand le régime plafonne à cent trimestres.
    cas.append(("marin_avant_cinquante_cinq", {
        "statut": "marin", "debut": "20", "liquidation": "50",
    }))
    # L'ABATTEMENT DES MARINS : au-delà de huit fois le traitement de l'indice
    # 100 (R. 11, 3° ; article 7 du décret n° 85-1148), la portion du forfait
    # ne compte que pour moitié. Aucune catégorie des grilles publiées ne l'a
    # atteint de 2008 à 2026 : ce marin de vingtième catégorie, né en 1990 et
    # parti le 1er juillet 2045, le passe sous le point gardé à sa valeur de 2027.
    cas.append(("marin_au_dela_du_plafond", {
        "statut": "marin", "salaire": "4", "profil": "plat",
        "naissance": "1990", "debut": "20", "liquidation": "55.5",
    }))

    # LE MOIS. Douze départs séparés d'un mois, pour que le diff montre ce que
    # chaque mois déplace — et surtout qu'il ne montre plus la marche de six à
    # sept pour cent que l'arrondi à l'année creusait au milieu de celle-ci.
    for mois in range(12):
        cas.append((f"liquidation_mois_{mois:02d}", {
            "liquidation": "64", "liquidation_mois": str(mois),
        }))
    # Une année d'entrée elle aussi incomplète, et un mois de naissance qui
    # décale tout : la carrière ne commence ni ne finit au 1er janvier. La
    # requête est écrite à l'ancienne — un âge, un mois —, et c'est ce qui la
    # rend utile : toute adresse partagée avant le calendrier doit continuer de
    # donner les mêmes chiffres.
    cas.append(("mois_carriere_decalee", {
        "naissance_mois": "9", "debut": "22", "debut_mois": "3",
        "liquidation": "64", "liquidation_mois": "7",
    }))
    # La même carrière, écrite comme le formulaire l'écrit désormais : des
    # dates. Née le 15 septembre 1975 — le jour que l'adresse d'avant présume,
    # faute de le dire —, entrée en décembre 1997, à vingt-deux ans et trois
    # mois, partie en mai 2040, au premier mois où elle a soixante-quatre ans
    # et sept mois révolus. Les deux témoins doivent porter les mêmes
    # chiffres, et un test le tient.
    cas.append(("mois_carriere_decalee_au_calendrier", {
        "naissance": "1975-09-15", "debut": "1997-12", "liquidation": "2040-05",
    }))
    # LA FIN D'ACTIVITÉ. Le formulaire supposait qu'on travaillait jusqu'au
    # mois du départ : une ligne sans emploi dit l'inverse, et c'est là que
    # l'écart se mesure. Trois façons de ne pas travailler, qui n'ouvrent pas
    # les mêmes droits — le chômage indemnisé valide des trimestres et fait
    # cotiser l'UNEDIC aux complémentaires, l'inactivité n'ouvre rien.
    for motif in ("sans_activite", "chomage_indemnise", "chomage_non_indemnise"):
        cas.append((f"fin_activite_{motif}", {
            "naissance": "1962-03-15", "debut": "1984-09",
            "liquidation": "2026-07", "metier2_debut": "2019-04",
            "metier2_statut": motif,
        }))
    # Un creux AU MILIEU, entre deux métiers : les années qu'il couvre ne
    # cotisent pas, mais le métier d'avant continue de les affilier — c'est à
    # son régime complémentaire que l'UNEDIC verse.
    cas.append(("creux_en_milieu_de_carriere", {
        "naissance": "1962-03-15", "debut": "1984-09", "liquidation": "2026-07",
        "metier2_debut": "2000-02", "metier2_statut": "chomage_indemnise",
        "metier3_debut": "2003-09", "metier3_statut": "artisan",
        "metier3_salaire": "1.2",
    }))
    # Un changement de métier daté au mois : ce que les âges entiers ne
    # savaient pas dire, et que le calendrier donne sans un champ de plus.
    cas.append(("metier_change_en_cours_d_annee", {
        "naissance": "1975-03-15", "debut": "1996-10", "liquidation": "2040-06",
        "metier2_debut": "2011-05", "metier2_statut": "artisan",
        "metier2_salaire": "1.4",
    }))
    # LE JOUR DE NAISSANCE. La pension prend effet le premier du mois qui suit
    # l'anniversaire, sauf pour qui est né un 1er (R. 351-37 ; circulaire Cnav
    # n° 2026-07) : le jour décide du mois d'où les âges se comptent, la
    # génération reste au vrai mois (action 132). Ces témoins naissent en
    # milieu de mois ou un 1er, en d'autres mois que janvier, et partent à une
    # date ou à un âge.
    # Les trois assurés de la circulaire n° 2026-07, à la date d'effet qu'elle
    # leur donne au plus tôt : né le 16 mai 1964, l'âge légal est atteint le
    # 16 février 2027 et la retraite prend effet au 1er mars.
    for nom, naissance, liquidation in (("1964_mai", "1964-05-16", "2027-03"),
                                        ("1965_fevrier", "1965-02-24", "2027-12"),
                                        ("1965_juillet", "1965-07-08", "2028-08")):
        cas.append((f"jour_cnav_2026_07_{nom}", {
            "naissance": naissance, "debut": "1986-09", "liquidation": liquidation,
        }))
    # Né un 1er, l'agent de la CNRACL a l'âge légal le jour même, et sa surcote
    # court du 1er juillet 2024 (juris-cnracl, « Calcul de la surcote »,
    # exemple 3) ; né un 15 du même mois, du mois qui suit.
    for jour in ("01", "15"):
        cas.append((f"jour_cnracl_surcote_ne_le_{jour}", {
            "statut": "fonctionnaire_territorial_hospitalier",
            "naissance": f"1962-01-{jour}", "debut": "1982-01", "liquidation": "2026-01",
        }))
    # Le fonctionnaire de la fiche F16494, né le 9 octobre 1964 : le taux plein
    # à 62 ans et 9 mois, le 1er août 2027, et quatre trimestres de surcote au
    # 1er octobre 2028.
    cas.append(("jour_fonction_publique_ne_le_9_octobre", {
        "statut": "fonctionnaire_etat", "naissance": "1964-10-09",
        "debut": "1985-01", "liquidation": "2028-10",
    }))
    # Le 4 décembre 2026, la mère d'un enfant invalide à 80 % (L. 24, I, 3°) :
    # née le 15 janvier 1965, fonctionnaire de l'État depuis 1990, son enfant
    # né en mars 1995 reconnu invalide en juin 2013, partie à cinquante ans.
    cas.append(("fonction_publique_mere_d_un_enfant_invalide", {
        "statut": "fonctionnaire_etat", "naissance": "1965-01-15", "sexe": "F",
        "debut": "1990-01", "liquidation": "50", "enfants": "1", "naissances": "1995-03",
        "enfant_invalide": "1:2013-06",
    }))
    # Un âge saisi, et non une date : le cadre né le 15 décembre qui part à
    # soixante-quatre ans change d'année de départ.
    cas.append(("jour_decembre_depart_a_un_age", {
        "statut": "salarie_prive_cadre", "naissance": "1961-12-15", "liquidation": "64",
    }))
    # La durée majorée après l'âge du taux plein : ses trimestres d'ajournement
    # partent du mois qui suit l'anniversaire, ou de celui-ci pour qui est né un
    # 1er (circulaire Cnav n° 8/89, point 12).
    for jour in ("01", "30"):
        cas.append((f"jour_ajournement_ne_le_{jour}", {
            "statut": "artisan", "naissance": f"1940-06-{jour}", "debut": "35",
            "liquidation": "68",
        }))
    # Un relevé, qui part à une date ; un régime spécial, qui a ses âges.
    cas.append(("jour_releve", {
        "naissance": "1963-11-20", "liquidation": "2027-06",
        "releve": lignes_releve(1985, 2027, "salarie_prive_non_cadre", 12000),
    }))
    cas.append(("jour_regime_special", {
        "statut": "agent_ratp", "naissance": "1966-04-12", "liquidation": "62",
    }))
    # Les deux générations que les textes coupent en cours d'année, de part et
    # d'autre de la coupure : 1er juillet 1951, 1er septembre 1961.
    for mois, cote in (("6", "avant"), ("8", "apres")):
        cas.append((f"generation_coupee_1951_{cote}", {
            "naissance": "1951", "naissance_mois": mois, "liquidation": "62",
        }))
    for mois, cote in (("8", "avant"), ("10", "apres")):
        cas.append((f"generation_coupee_1961_{cote}", {
            "naissance": "1961", "naissance_mois": mois, "liquidation": "62",
        }))
    # La revalorisation exceptionnelle du 1er juillet 2022 : deux liquidations
    # de la même année, de part et d'autre de la circulaire.
    for mois, cote in (("2", "avant"), ("8", "apres")):
        cas.append((f"revalorisation_juillet_2022_{cote}", {
            "naissance": "1958", "liquidation": "64", "liquidation_mois": mois,
        }))
    # LE CAS TYPE D'UN RETRAITÉ, que tests/test_revalorisation.py refait à la
    # main : un non-cadre né en janvier 1950, parti en janvier 2012 à 62 ans.
    # Sa pension de 2026 — celle du départ menée par les treize revalorisations
    # du régime général et la valeur du point Agirc-Arrco — tient ainsi le
    # portage JavaScript au chiffre refait sans le moteur.
    cas.append(("retraite_cas_type_2012", {
        "naissance": "1950", "debut": "20", "liquidation": "62",
        "salaire": "0.8", "unite_revenu": "moyen",
    }))

    # Règles de modélisation, une par une.
    # La règle de la base, ``triple_lock_inverse``, est le témoin ``base``.
    for mode in ("triple_lock_inverse_nominal",
                 "mediane_trois_taux", "moyenne_trois_taux",
                 "revalorisation_portee_au_compte", "pib_nominal",
                 "prix", "salaires"):
        cas.append((f"indexation_{mode}", {"indexation": mode}))
    # Le lissage est orthogonal à la règle : on fige les deux fenêtres offertes
    # sur le défaut, et la règle italienne — PIB nominal lissé sur cinq ans —
    # qui est la raison d'être du paramètre.
    for fenetre in ("2", "5", "17"):
        cas.append((f"lissage_{fenetre}", {"lissage": fenetre}))
    cas.append(("lissage_regle_italienne",
                {"indexation": "pib_nominal", "lissage": "5"}))
    # Le cas de base porte le DÉFAUT — 64 ans à partir de la bascule. Les trois
    # variantes sont balayées ici, le cliquet compris : c'est lui qui a été le
    # défaut jusqu'en septembre 2026, et le laisser hors du balayage aurait
    # retiré du portage la règle que quatre-vingts ans de liquidations
    # antérieures à la bascule continuent d'utiliser.
    for mode in ("cliquet_legal", "cliquet_puis_esperance_vie", "legal_sans_cliquet"):
        # Parti en 2005 sous une bascule de 2000, où les trois règles diffèrent
        # (60, 65 et au-delà) ; né en 1975, l'assuré avait 67 ans sous chacune.
        cas.append((f"age_reference_{mode}", {
            "age_reference": mode, "naissance": "1941", "bascule": "2000"}))
    cas.append(("table_par_sexe", {"table": "par_sexe"}))
    # Conversion des droits acquis : à l'âge de référence (défaut) ou à l'âge de
    # départ effectif, seul endroit du modèle où le passage aux comptes
    # notionnels peut retirer quelque chose à des droits déjà ouverts.
    cas.append(("conversion_acquis_liquidation", {"conversion_acquis": "liquidation"}))
    cas.append(("conversion_acquis_liquidation_tardive", {
        "conversion_acquis": "liquidation", "liquidation": "70",
    }))
    cas.append(("table_par_sexe_femme", {"table": "par_sexe", "sexe": "F"}))
    # La population de la table : la mortalité des fonctionnaires civils de
    # l'État, telle que leur régime la publie, à la place de celle de la
    # population générale — sur la carrière qu'elle décrit, et croisée avec
    # la table par sexe, puisque le facteur est calé sexe par sexe.
    cas.append(("population_fonctionnaires_civils", {
        "population": "fonctionnaires_civils_etat", "statut": "fonctionnaire_etat",
    }))
    cas.append(("population_fonctionnaires_civils_femme_par_sexe", {
        "population": "fonctionnaires_civils_etat", "statut": "fonctionnaire_etat",
        "table": "par_sexe", "sexe": "F",
    }))
    # Le vingtile de niveau de vie de l'INSEE : les 5 % les plus modestes, dont
    # le facteur est calé sur le rapport à l'ensemble de l'étude — le seul
    # chemin de calibration qui passe par cette règle.
    cas.append(("population_niveau_de_vie_modeste", {"population": "niveau_de_vie_v01"}))
    # LE TAUX DE L'ÉTAT PORTÉ ENTIER AU COMPTE : ce n'est plus le défaut
    # depuis le 24 septembre 2026, qui n'en porte que la part « retraite
    # seule » — le balayage des statuts la visite déjà, civils et militaires.
    # Un civil, dont la carrière passe par l'année que la Cour a mesurée ; un
    # militaire, qui y reçoit le taux entier des militaires, 126,07 % depuis
    # 2013 ; et un civil né en 1955, dont la carrière commence avant la série
    # de l'État — le repli sur l'effort du privé, que le réglage ne touche
    # pas — et la traverse ensuite.
    for nom, statut, naissance in (
        ("contribution_etat_entiere", "fonctionnaire_etat", "1975"),
        ("contribution_etat_entiere_militaire", "militaire", "1975"),
        ("contribution_etat_entiere_1955", "fonctionnaire_etat", "1955"),
    ):
        cas.append((nom, {"contribution_etat": "entiere",
                          "statut": statut, "naissance": naissance}))
    # Le rattachement par la pension : circulaire sous un compte notionnel, et
    # résolu par point fixe — le chemin que le témoin doit tenir des deux côtés.
    cas.append(("rattachement_pension", {"rattachement": "pension"}))
    cas.append(("rattachement_pension_smic", {"rattachement": "pension", "salaire": "0.55"}))
    for projection in ("cor_productivite_basse", "cor_productivite_haute"):
        cas.append((f"projection_{projection}", {"projection": projection}))
    # L'emploi constant après 2025 : la convention d'avant la trajectoire du
    # COR, qui ne déplace que les systèmes 2 à 6, par l'indexation.
    cas.append(("emploi_constant", {"emploi": "constant"}))
    # Les hypothèses d'espérance de vie basse et haute de l'INSEE : les
    # quotients projetés, donc le diviseur des systèmes 2 à 6, que les deux
    # moteurs doivent tirer des mêmes tables (action 138, étape 7).
    for hypothese in ("basse", "haute"):
        cas.append((f"esperance_vie_{hypothese}", {"esperance_vie": hypothese}))
    # La bascule de la base, 2026, pour la même naissance, est ``generation_1990``.
    for bascule in ("1980", "2000", "2040", "2060"):
        cas.append((f"bascule_{bascule}", {"bascule": bascule, "naissance": "1990"}))
    for euros in ("1980", "2000", "2050"):
        cas.append((f"euros_{euros}", {"euros": euros}))

    # Profils de rémunération et niveaux de revenu, y compris au-dessus du
    # plafond de la Sécurité sociale et sous le SMIC.
    for profil in ("plat", "fortement_ascendant"):
        cas.append((f"profil_{profil}", {"profil": profil}))
    # « 10 » est le maximum du formulaire, et il est là pour une raison précise :
    # c'est le seul niveau qui franchisse les huit plafonds de la Sécurité
    # sociale que le modèle posait jusqu'au 20 septembre 2026 par-dessus le
    # régime fusionné. Le plafond levé, l'assiette y vaut le revenu entier, et
    # ce témoin est ce qui tient les deux moteurs d'accord là-dessus.
    for salaire in ("0.2", "0.55", "1.5", "3", "8", "10"):
        cas.append((f"salaire_{salaire}", {"salaire": salaire}))

    # Le salaire saisi en euros : la division qui le ramène au multiple du
    # salaire moyen est le seul endroit où l'euro entre dans le modèle, et elle
    # doit donner le même chiffre des deux côtés du portage. Saisi en NET, le
    # défaut jusqu'au 4 octobre 2026 : le net remonte au brut par la fiche de
    # paie avant la division, et c'est ce chemin que ces deux témoins tiennent.
    cas.append(("revenu_en_euros", {
        "unite_revenu": "euros_mois", "salaire": "2500", "montants": "net",
    }))
    cas.append(("revenu_en_euros_par_metier", {
        "unite_revenu": "euros_mois", "salaire": "2000", "montants": "net",
        "metier2_debut": "38", "metier2_statut": "salarie_prive_cadre",
        "metier2_salaire": "4500",
    }))

    # Plusieurs métiers dans une vie. Ce qui est balayé ici, c'est le découpage
    # de la carrière entre statuts : le changement au 1er janvier, le changement
    # en cours d'année — avec l'égalité six mois contre six mois —, et la
    # traversée de régimes qui n'ont ni le même taux ni le même barème.
    cas.append(("metiers_prive_puis_fonctionnaire", {
        "metier2_debut": "42", "metier2_statut": "fonctionnaire_etat",
    }))
    cas.append(("metiers_prive_puis_independant", {
        "metier2_debut": "35", "metier2_statut": "artisan", "metier2_salaire": "1.6",
    }))
    cas.append(("metiers_trois_statuts", {
        "metier2_debut": "33", "metier2_statut": "contractuel_public",
        "metier2_salaire": "0.8",
        "metier3_debut": "48", "metier3_statut": "fonctionnaire_etat",
        "metier3_salaire": "1.3",
    }))
    # LA PENSION DIFFÉRÉE : un fonctionnaire qui quitte la fonction publique
    # avant de pouvoir liquider. Son dernier traitement suit les revalorisations
    # des pensions de la radiation à la mise en paiement (L. 25 du code des
    # pensions), et non le point d'indice ; radiation avant 2004 pour le second,
    # que la péréquation porte jusqu'en 2003.
    cas.append(("metiers_fonctionnaire_puis_prive", {
        "naissance": "1962", "statut": "fonctionnaire_etat",
        "metier2_debut": "50", "metier2_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("metiers_hospitalier_parti_avant_2004", {
        "naissance": "1955", "statut": "fonctionnaire_territorial_hospitalier",
        "metier2_debut": "40", "metier2_statut": "salarie_prive_cadre",
    }))
    # L'INTERPÉNÉTRATION : l'État, la CNRACL et le FSPOEIE liquident chacun les
    # services des deux autres, et le dernier régime sert une pension unique,
    # sur le traitement de fin de carrière et tous les services — même quand
    # un passage au privé les sépare. Le militaire qui devient territorial
    # garde, lui, sa pension militaire (L. 77).
    cas.append(("metiers_etat_puis_territorial", {
        "naissance": "1962", "statut": "fonctionnaire_etat",
        "metier2_debut": "40", "metier2_statut": "fonctionnaire_territorial_hospitalier",
    }))
    cas.append(("metiers_ouvrier_etat_puis_etat", {
        "naissance": "1962", "statut": "ouvrier_etat",
        "metier2_debut": "45", "metier2_statut": "fonctionnaire_etat",
    }))
    cas.append(("metiers_etat_prive_hospitalier", {
        "naissance": "1962", "statut": "fonctionnaire_etat",
        "metier2_debut": "30", "metier2_statut": "salarie_prive_non_cadre",
        "metier3_debut": "45", "metier3_statut": "fonctionnaire_territorial_hospitalier",
    }))
    cas.append(("metiers_militaire_puis_territorial", {
        "naissance": "1962", "statut": "militaire", "debut": "18",
        "metier2_debut": "38", "metier2_statut": "fonctionnaire_territorial_hospitalier",
    }))
    # UN DÉPART PAR RÉGIME (droit/departs.py) : l'aide-soignante passée du privé
    # à l'hôpital part à cinquante-sept ans, son régime général et son Arrco
    # attendent l'âge légal ; le militaire passé au privé touche sa pension dès
    # sa sortie de l'armée ; le policier qui a des primes attend l'âge légal
    # pour son RAFP.
    cas.append(("departs_prive_puis_categorie_active", {
        "naissance": "1965", "sexe": "F", "statut": "salarie_prive_non_cadre",
        "debut": "20", "liquidation": "57",
        "metier2_debut": "30", "metier2_statut": "fonctionnaire_territorial_hospitalier_actif",
    }))
    # La même, mère de trois enfants : chaque départ mesure par sa cascade ce
    # que les trimestres des enfants lui apportent, et le nombre d'appels de
    # liquider déclaré vaut par départ (docs/architecture.md, § 7.8).
    cas.append(("departs_prive_puis_categorie_active_trois_enfants", {
        "naissance": "1965", "sexe": "F", "statut": "salarie_prive_non_cadre",
        "debut": "20", "liquidation": "57", "enfants": "3",
        "metier2_debut": "30", "metier2_statut": "fonctionnaire_territorial_hospitalier_actif",
    }))
    # LA RETRAITE PROGRESSIVE (droit/progressive.py) : une salariée à 60 %
    # depuis novembre 2025, qui touche 40 % de sa pension provisoire ; un
    # fonctionnaire à 70 %, dont les services comptent à leur durée réelle ;
    # la tranche de 1990, dont la pension complète ne se recalcule pas ; la
    # durée de 160 trimestres de 2005 ; l'ancienne libérale salariée en 2016,
    # dont L. 351-15 liquide la pension de libérale, non la complémentaire ;
    # et une demande trop tôt, refusée.
    cas.append(("progressive_salariee_2025", {
        "naissance": "1965", "sexe": "F", "debut": "20", "liquidation": "64",
        "progressive": "2025-11", "quotite": "60",
    }))
    cas.append(("progressive_fonctionnaire_2024", {
        "naissance": "1963", "statut": "fonctionnaire_etat", "debut": "23",
        "liquidation": "64", "primes": "0.2", "progressive": "2024-03", "quotite": "70",
    }))
    cas.append(("progressive_tranches_1990", {
        "naissance": "1930", "debut": "20", "liquidation": "63",
        "progressive": "1990-06", "quotite": "50",
    }))
    cas.append(("progressive_160_trimestres_2005", {
        "naissance": "1945", "debut": "20", "liquidation": "62",
        "progressive": "2005-06", "quotite": "70",
    }))
    cas.append(("progressive_liberale_puis_salariee_2016", {
        "naissance": "1956", "sexe": "F", "statut": "profession_liberale", "debut": "22",
        "liquidation": "63", "metier2_debut": "35",
        "metier2_statut": "salarie_prive_non_cadre", "progressive": "2016-04", "quotite": "50",
    }))
    cas.append(("progressive_refusee_age", {
        "naissance": "1965", "sexe": "F", "debut": "20", "liquidation": "64",
        "progressive": "2023-05", "quotite": "60",
    }))
    # LE TEMPS PARTIEL (fiche temps_partiel_fonction_publique ; action 136,
    # étape 3) : le fonctionnaire de l'État de l'exemple du SRE, trente-neuf
    # ans de services dont dix à 80 %, que ses services comptent pour huit, et
    # sa durée d'assurance pour dix ; une salariée à mi-temps, dont la retraite
    # progressive reprend la quotité à son mois ; une agente territoriale dont
    # le relevé porte les années à 70 %, prolongé jusqu'au départ à 90 %.
    cas.append(("temps_partiel_fonctionnaire_etat", {
        "naissance": "1958-04-10", "statut": "fonctionnaire_etat", "debut": "1986-05",
        "liquidation": "2025-05", "temps_partiel": "2000:2009:80",
    }))
    cas.append(("temps_partiel_puis_progressive", {
        "naissance": "1965", "sexe": "F", "debut": "20", "liquidation": "64",
        "temps_partiel": "2020:2026:50", "progressive": "2025-11", "quotite": "60",
    }))
    cas.append(("temps_partiel_releve_territorial", {
        "naissance": "1966", "sexe": "F", "statut": "fonctionnaire_territorial_hospitalier",
        "debut": "22", "liquidation": "64",
        "releve": "2019:fonctionnaire_territorial_hospitalier:21000:4\n"
                  "2020:fonctionnaire_territorial_hospitalier:21500:4\n"
                  "2021:fonctionnaire_territorial_hospitalier:22000:4\n"
                  "2022:fonctionnaire_territorial_hospitalier:16100:4\n"
                  "2023:fonctionnaire_territorial_hospitalier:16700:4\n"
                  "2024:fonctionnaire_territorial_hospitalier:17200:4",
        "temps_partiel": "2022:2024:70, 2027:2030:90",
    }))
    # LES DISPENSES DE L'ASSIETTE MINIMALE (fiche assiette_minimale_independants ;
    # action 138, étape 18) : l'artisane au RSA, 3 000 € par an sur son relevé,
    # que rien ne dispense avant 2016 ; une salariée commerçante l'été, à côté,
    # dispensée depuis 2020 ; une infirmière libérale pensionnée d'invalidité,
    # 1 500 € par an sur son relevé, que D. 642-4 dispensait de 2004 à 2015,
    # sauf à la CARPIMKO.
    cas.append(("dispense_rsa_releve_artisane", {
        "naissance": "1962-03-15", "sexe": "F", "statut": "artisan", "debut": "1990-01",
        "liquidation": "2027-04",
        "releve": lignes_releve(1990, 2025, "artisan", 3000, progression=1.0, trimestres=None),
        "dispenses": "2010:2027:rsa",
    }))
    # Le minimum de la cotisation complémentaire, jusqu'en 2015 (action 177) :
    # un artisan à 300 € par an de 1979 à 2016 cotise au RCO sur 200 heures du
    # Smic, hors de ses deux forfaits de début, puis au RCI sur 5,25 % du
    # plafond, et sur ses 300 € en 2016.
    cas.append(("minimum_complementaire_artisan", {
        "naissance": "1955-06-10", "sexe": "M", "statut": "artisan", "debut": "1979-01",
        "liquidation": "2017-07",
        "releve": lignes_releve(1979, 2016, "artisan", 300, progression=1.0, trimestres=None),
    }))
    cas.append(("dispense_saisonniere_cumulee", {
        "naissance": "1970-05-20", "sexe": "F", "debut": "1992-09", "liquidation": "2034-06",
        "salaire": "0.9", "metier2_debut": "2015-06", "metier2_statut": "commercant",
        "metier2_salaire": "0.12", "metier2_cumul": "oui", "metier2_fin": "2030-01",
        "dispenses": "2018:2029:activite_saisonniere",
    }))
    cas.append(("dispense_liberale_pensionnee", {
        "naissance": "1968-09-10", "sexe": "F", "statut": "auxiliaire_medical",
        "debut": "2004-01", "liquidation": "2032-10",
        "releve": lignes_releve(2004, 2015, "auxiliaire_medical", 1500, progression=1.0,
                                trimestres=None),
        "dispenses": "2004:2015:pensionne",
    }))
    # LES INDÉPENDANTS DE MAYOTTE (fiche cssm_mayotte ; action 177, étape 8) :
    # l'artisane de Mayotte, 1 000 € par an sur son relevé depuis 2013, qui
    # cotise depuis 2019 sur 450 heures du Smic de Mayotte et valide alors
    # trois trimestres par an au lieu d'aucun.
    cas.append(("independante_mayotte_assiette_minimale", {
        "naissance": "1975-03-15", "sexe": "F", "statut": "independant_mayotte",
        "debut": "2013-01", "liquidation": "2042-04",
        "releve": lignes_releve(2013, 2025, "independant_mayotte", 1000, progression=1.0,
                                trimestres=None),
    }))
    # LES ANNÉES OUTRE-MER (action 177, étape 7) : né en 1940, à La Réunion de
    # 1960 à 1995 au plancher de la saisie, un dixième du salaire moyen, dont
    # les trimestres se valident jusqu'en 1995 au seuil de La Réunion, plus bas
    # que celui de la métropole (R. 753-21, R. 351-9) ; l'artisane de La Réunion
    # née en 1955, à 15 000 € par an de 1985 à 2014 puis à 300 € en 2015, que
    # l'exonération sous 390 € prive cette année-là de toute cotisation et de
    # tout droit (L. 756-3, D. 756-7).
    cas.append(("outre_mer_reunion_au_plancher", {
        "naissance": "1940-03-15", "debut": "1960-01", "liquidation": "2002-04",
        "salaire": "0.1", "outre_mer": "1960:1995:reunion",
    }))
    cas.append(("outre_mer_artisane_exoneree", {
        "naissance": "1955-01-01", "sexe": "F", "statut": "artisan", "debut": "1985-01",
        "liquidation": "2017-01",
        "releve": lignes_releve(1985, 2014, "artisan", 15000, progression=1.0,
                                trimestres=None) + ",2015:artisan:300",
        "outre_mer": "1985:2015:reunion",
    }))
    # LA LODEOM (action 138, étape 18) : le salarié de La Réunion, dont
    # l'employeur applique le barème d'innovation et de croissance, cotise
    # partout le même brut ; seule sa fiche de paie, que la page montre, change.
    # LE CONJOINT COLLABORATEUR (fiche conjoint_collaborateur_independants ;
    # action 138, étape 18) : la conjointe d'un commerçant, collaboratrice
    # depuis 1998, au tiers du revenu du chef, l'assurance volontaire d'avant
    # 2007 comprise ; et la même au forfait, que son revenu ne change pas, et
    # qui n'a rien avant 2007.
    cas.append(("conjoint_collaborateur_au_tiers", {
        "naissance": "1966-11-02", "sexe": "F", "debut": "1987-09", "liquidation": "2031-01",
        "salaire": "0.8", "metier2_debut": "1998-01",
        "metier2_statut": "conjoint_collaborateur_commercant", "metier2_salaire": "1.5",
        "collaborateur": "tiers",
    }))
    cas.append(("conjoint_collaborateur_au_forfait", {
        "naissance": "1966-11-02", "sexe": "F", "debut": "1987-09", "liquidation": "2031-01",
        "salaire": "0.8", "metier2_debut": "1998-01",
        "metier2_statut": "conjoint_collaborateur_commercant", "metier2_salaire": "1.5",
    }))
    cas.append(("lodeom_innovation_et_croissance", {
        "naissance": "1985-06-12", "sexe": "F", "debut": "2007-09", "liquidation": "2049-07",
        "salaire": "1.4", "lodeom": "innovation_et_croissance",
    }))
    # LA RÉVERSION DES NON-SALARIÉS AGRICOLES (fiche pension_majoree_reference ;
    # action 138, étape 8) : la conjointe collaboratrice partie en 2016, veuve
    # d'un exploitant depuis mars 2010, à 150 € par mois ; toutes ses périodes
    # au montant du chef (D. 732-110, II, 2°), qui en retranche ce que sa
    # réversion sert au départ.
    cas.append(("reversion_agricole_veuve_de_2010", {
        "naissance": "1952-01-15", "sexe": "F", "statut": "collaborateur_agricole",
        "debut": "1972-01", "liquidation": "2016-02", "salaire": "0.3",
        "reversion_agricole": "2010-03", "reversion_agricole_mensuel": "150",
    }))
    # LE CUMUL EMPLOI-RETRAITE : l'activité exercée après le départ, et ce que
    # chaque pension en garde (droit/cumul.py). Le cumul plafonné de la
    # première pension de 2022, réduite du dépassement, l'Agirc-Arrco
    # suspendue ; le retour chez le dernier employeur dans les six mois ; le
    # cumul intégral au taux plein ; la suspension d'une première pension de
    # 2011 ; la rupture avec le dernier employeur, en 1995 ; le fonctionnaire
    # contractuel, dont L. 85 déduit l'excédent sur le tiers de la pension ;
    # l'artisan redevenu artisan (L. 634-6) ; la carrière longue de 2028,
    # réduite de tout son revenu avant l'âge légal, puis servie entière faute
    # du seuil de 2027.
    cas.append(("cumul_plafonne_2022", {
        "naissance": "1960", "sexe": "F", "debut": "26", "liquidation": "62",
        "emploi_retraite": "2022-08", "emploi_retraite_fin": "2024-02",
    }))
    cas.append(("cumul_dernier_employeur_six_mois", {
        "naissance": "1960", "sexe": "F", "debut": "26", "liquidation": "62.25",
        "emploi_retraite": "2022-08", "emploi_retraite_fin": "2023-08",
        "emploi_retraite_employeur": "dernier",
    }))
    cas.append(("cumul_integral_2023", {
        "naissance": "1960", "sexe": "F", "debut": "20", "liquidation": "62",
        "emploi_retraite": "2023-02", "emploi_retraite_fin": "2025-02",
    }))
    cas.append(("cumul_suspendu_2012", {
        "naissance": "1951", "debut": "26", "liquidation": "60",
        "emploi_retraite": "2012-02", "emploi_retraite_fin": "2013-02",
    }))
    cas.append(("cumul_rupture_1995", {
        "naissance": "1934", "debut": "20", "liquidation": "61",
        "emploi_retraite": "1995-08", "emploi_retraite_fin": "1997-02",
        "emploi_retraite_employeur": "dernier",
    }))
    cas.append(("cumul_fonctionnaire_contractuel", {
        "naissance": "1962", "statut": "fonctionnaire_etat", "debut": "24",
        "liquidation": "62.5", "emploi_retraite": "2025-02", "emploi_retraite_fin": "2026-08",
        "emploi_retraite_statut": "contractuel_public",
    }))
    cas.append(("cumul_artisan", {
        "naissance": "1960", "statut": "artisan", "debut": "26", "liquidation": "62",
        "emploi_retraite": "2022-08", "emploi_retraite_fin": "2024-02",
    }))
    cas.append(("cumul_carriere_longue_2028", {
        "naissance": "1968", "debut": "17", "liquidation": "60",
        "emploi_retraite": "2029-02", "emploi_retraite_fin": "2032-02",
    }))
    # La première pension d'avant 2015, dont l'activité ouvre encore des droits
    # ordinaires jusqu'au 31 août 2023, la loi n° 2023-270 n'entrant en vigueur
    # que le 1er septembre (article 26, XII ; fiche
    # droits_apres_la_premiere_pension, version transition_2023).
    cas.append(("cumul_premiere_pension_de_2014_en_2023", {
        "naissance": "1953", "statut": "fonctionnaire_etat", "debut": "26",
        "liquidation": "61.5", "emploi_retraite": "2022-08", "emploi_retraite_fin": "2024-08",
    }))
    # La pension militaire de la première pension de 2027, que L. 86 du code
    # des pensions (rédaction du 31 décembre 2025) plafonne devant un employeur
    # public, au tiers de la pension et à la moitié du minimum garanti
    # (fiche cumul_emploi_retraite_fonction_publique ; action 192, étape 5).
    cas.append(("cumul_militaire_2027", {
        "naissance": "1982", "statut": "militaire", "debut": "20", "liquidation": "45",
        "emploi_retraite": "2028-02", "emploi_retraite_fin": "2030-02",
        "emploi_retraite_statut": "contractuel_public",
    }))
    # La complémentaire de l'artisan et du commerçant, qui suit leur base
    # (fiche cumul_emploi_retraite_complementaire_des_independants ; action
    # 138, étape 12) : suspendue avec elle pour une première pension de 2013 ;
    # servie entière quand la base n'est que réduite, puis, depuis juillet
    # 2024, réduite du dépassement comme elle ; pour la première pension de
    # 2028, réduite de ce que la base n'absorbe pas.
    cas.append(("cumul_commercant_suspendu_2013", {
        "naissance": "1952", "statut": "commercant", "debut": "26", "liquidation": "61",
        "emploi_retraite": "2013-08", "emploi_retraite_fin": "2015-02",
    }))
    cas.append(("cumul_artisan_2024", {
        "naissance": "1960", "statut": "artisan", "debut": "26", "liquidation": "62.25",
        "emploi_retraite": "2022-08", "emploi_retraite_fin": "2025-02",
        "emploi_retraite_salaire": "0.6",
    }))
    cas.append(("cumul_artisan_carriere_longue_2028", {
        "naissance": "1968", "statut": "artisan", "debut": "17", "liquidation": "60",
        "emploi_retraite": "2029-02", "emploi_retraite_fin": "2032-02",
        "emploi_retraite_salaire": "0.6",
    }))
    # Les autres complémentaires (fiches cumul_emploi_retraite_ircantec et
    # cumul_emploi_retraite_complementaires_des_liberaux ; action 138, étape
    # 12) : l'Ircantec de la contractuelle partie en 2020, réduite du
    # dépassement jusqu'en décembre, entière depuis 2021 ; la complémentaire du
    # médecin parti en 2016, qui perd ce que sa base n'absorbe pas ; celle du
    # notaire libéral, non due même sous le seuil.
    cas.append(("cumul_contractuelle_ircantec_2020", {
        "naissance": "1958", "statut": "contractuel_public", "debut": "26",
        "liquidation": "62.25", "emploi_retraite": "2020-08", "emploi_retraite_fin": "2022-02",
        "emploi_retraite_statut": "contractuel_public",
    }))
    cas.append(("cumul_medecin_carmf_2017", {
        "naissance": "1954", "debut": "26", "metier2_debut": "30",
        "metier2_statut": "medecin_liberal", "liquidation": "62",
        "emploi_retraite": "2017-02", "emploi_retraite_fin": "2018-08",
        "emploi_retraite_statut": "medecin_liberal", "emploi_retraite_salaire": "3",
    }))
    cas.append(("cumul_notaire_cprn_2022", {
        "naissance": "1960", "debut": "26", "metier2_debut": "30", "metier2_statut": "notaire",
        "liquidation": "62.25", "emploi_retraite": "2022-08", "emploi_retraite_fin": "2024-02",
        "emploi_retraite_statut": "notaire", "emploi_retraite_salaire": "0.3",
    }))
    # La base des non-salariés suspendue le nombre de mois que le dépassement
    # épuise (D. 634-11-5 ; action 138, étape 12) : le commerçant de 2013, à 65 %
    # du salaire moyen, l'est un mois en 2013, trois en 2014, un en 2015, sa
    # complémentaire avec elle ; et le médecin seulement libéral, que la durée
    # de L. 351-1 prive du cumul intégral.
    cas.append(("cumul_commercant_mois_suspendus_2013", {
        "naissance": "1952", "statut": "commercant", "debut": "26", "liquidation": "61",
        "emploi_retraite": "2013-08", "emploi_retraite_fin": "2015-02",
        "emploi_retraite_salaire": "0.65",
    }))
    cas.append(("cumul_medecin_seulement_liberal_2017", {
        "naissance": "1954", "statut": "medecin_liberal", "debut": "26", "liquidation": "62",
        "emploi_retraite": "2017-02", "emploi_retraite_fin": "2018-08",
        "emploi_retraite_statut": "medecin_liberal", "emploi_retraite_salaire": "3",
    }))
    # LES DROITS DE L'ACTIVITÉ APRÈS LE DÉPART (droit/seconde.py) : la nouvelle
    # pension et la seconde retraite de l'Agirc-Arrco en cumul intégral depuis
    # 2023, écrêtée à 5 % du plafond au-delà ; celle d'une première pension de
    # 2027, sans plafond, à l'âge du taux plein automatique ; les droits que
    # la pension militaire n'éteint pas ; ceux du fonctionnaire parti en 2011,
    # que le régime général, qui ne lui sert rien, ouvre encore. Celle du
    # commerçant, sur son revenu annuel moyen (R. 634-1, D. 634-3 ; action 138,
    # étape 12) : trente mois sur trois années civiles, et sa seconde retraite
    # du RCI sur ses mois de 2025 ; celle de l'artisane qui déclare moins que
    # l'assiette minimale, qui porte ses trimestres (D. 633-2).
    cas.append(("seconde_pension_2025", {
        "naissance": "1960", "sexe": "F", "debut": "20", "liquidation": "62.25",
        "unite_revenu": "moyen", "salaire": "1", "emploi_retraite": "2023-02",
        "emploi_retraite_fin": "2025-02", "emploi_retraite_salaire": "0.5",
    }))
    cas.append(("seconde_pension_commercant_2025", {
        "naissance": "1960", "sexe": "F", "debut": "20", "liquidation": "62.25",
        "unite_revenu": "moyen", "salaire": "1", "emploi_retraite": "2023-02",
        "emploi_retraite_fin": "2025-08", "emploi_retraite_salaire": "0.5",
        "emploi_retraite_statut": "commercant",
    }))
    cas.append(("seconde_pension_artisane_au_minimum_2026", {
        "naissance": "1960", "sexe": "F", "debut": "20", "liquidation": "62.25",
        "unite_revenu": "moyen", "salaire": "1", "emploi_retraite": "2024-01",
        "emploi_retraite_fin": "2026-01", "emploi_retraite_salaire": "0.1",
        "emploi_retraite_statut": "artisan",
    }))
    cas.append(("seconde_pension_plafonnee_2027", {
        "naissance": "1960", "sexe": "F", "debut": "20", "liquidation": "62.25",
        "unite_revenu": "moyen", "salaire": "1", "emploi_retraite": "2023-02",
        "emploi_retraite_fin": "2027-02", "emploi_retraite_salaire": "3",
    }))
    cas.append(("seconde_pension_carriere_longue_2036", {
        "naissance": "1968", "debut": "17", "liquidation": "60",
        "emploi_retraite": "2029-02", "emploi_retraite_fin": "2036-02",
    }))
    cas.append(("droits_pension_militaire", {
        "naissance": "1975", "statut": "militaire", "debut": "20", "liquidation": "45",
        "emploi_retraite": "2020-08", "emploi_retraite_fin": "2025-02",
        "emploi_retraite_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("droits_fonctionnaire_avant_2015", {
        "naissance": "1951", "statut": "fonctionnaire_etat", "debut": "26",
        "liquidation": "60.5", "emploi_retraite": "2012-02", "emploi_retraite_fin": "2013-02",
        "emploi_retraite_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("departs_militaire_puis_prive", {
        "naissance": "1965", "statut": "militaire", "debut": "18",
        "metier2_debut": "35", "metier2_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("departs_super_actif_rafp_a_l_age_legal", {
        "naissance": "1970", "statut": "fonctionnaire_etat_super_actif",
        "debut": "22", "liquidation": "54", "primes": "0.25",
    }))
    # LA DATE DE CHAQUE PENSION, DITE (droit/departs.py) : la fonctionnaire
    # venue du privé demande son régime général à soixante-sept ans, qui n'a
    # plus de décote ; la même le demande avant son départ, et le modèle le
    # sert au départ ; l'aide-soignante le demande avant l'âge légal, qui
    # seul le lui ouvre ; le militaire demande sa pension neuf ans après sa
    # sortie de l'armée ; la salariée d'un seul régime diffère toute sa
    # pension de deux ans.
    cas.append(("demande_regime_general_a_67_ans", {
        "naissance": "1960-05-10", "sexe": "F", "statut": "salarie_prive_non_cadre",
        "debut": "1985-09", "liquidation": "2022-06",
        "metier2_debut": "1998-09", "metier2_statut": "fonctionnaire_etat",
        "demande_regime_general": "2027-06",
    }))
    cas.append(("demande_avant_le_depart", {
        "naissance": "1960-05-10", "sexe": "F", "statut": "salarie_prive_non_cadre",
        "debut": "1985-09", "liquidation": "2022-06",
        "metier2_debut": "1998-09", "metier2_statut": "fonctionnaire_etat",
        "demande_regime_general": "2020-06",
    }))
    cas.append(("demande_avant_l_ouverture", {
        "naissance": "1965", "sexe": "F", "statut": "salarie_prive_non_cadre",
        "debut": "20", "liquidation": "57",
        "metier2_debut": "30", "metier2_statut": "fonctionnaire_territorial_hospitalier_actif",
        "demande_regime_general": "2025-01",
    }))
    cas.append(("demande_pension_militaire", {
        "naissance": "1965", "statut": "militaire", "debut": "18",
        "metier2_debut": "35", "metier2_statut": "salarie_prive_non_cadre",
        "demande_fonction_publique_etat": "2009-01",
    }))
    cas.append(("demande_seul_regime", {
        "naissance": "1960-05-10", "sexe": "F", "debut": "1985-09", "liquidation": "2022-06",
        "demande_regime_general": "2024-06",
    }))
    # L'INVALIDITÉ ET L'INAPTITUDE (droit/invalidite.py). L'ex-invalide dont la
    # carrière finit en invalidité : sa pension de vieillesse remplace d'office
    # sa pension d'invalidité à soixante-deux ans, avant son départ déclaré, au
    # taux plein ; la même, qui dit la date de sa pension d'invalidité ;
    # l'invalide qui travaille, qui la garde jusqu'à son départ ; le demandeur
    # d'emploi indemnisé, six mois de plus ; l'inapte reconnu à soixante-deux
    # ans, que l'âge légal de sa génération n'ouvrirait pas ; le contractuel
    # inapte, que l'Ircantec sert sans coefficient ; l'inapte de 2010, à
    # soixante ans ; l'ex-invalide de 1980, au taux de soixante-cinq ans.
    cas.append(("invalidite_substituee_a_62_ans", {
        "naissance": "1965-06-15", "debut": "1986-09", "liquidation": "2029-07",
        "interruptions": "2019:2029:invalidite",
    }))
    cas.append(("invalidite_datee_substituee_a_62_ans", {
        "naissance": "1965-06-15", "sexe": "F", "debut": "1990-09", "liquidation": "2027-07",
        "interruptions": "2012:2027:invalidite", "invalidite": "2012-04",
    }))
    cas.append(("invalidite_invalide_qui_travaille", {
        "naissance": "1965-06-15", "debut": "1990-09", "liquidation": "2029-07",
        "invalidite": "2015-03",
    }))
    cas.append(("invalidite_demandeur_d_emploi", {
        "naissance": "1960-03-15", "debut": "1980-09", "liquidation": "2024-07",
        "interruptions": "2012:2024:chomage_indemnise", "invalidite": "2014-01",
    }))
    cas.append(("inaptitude_a_62_ans", {
        "naissance": "1965-06-15", "sexe": "F", "debut": "1995-09", "liquidation": "2027-07",
        "inaptitude": "oui",
    }))
    cas.append(("inaptitude_contractuel_ircantec", {
        "naissance": "1964-02-10", "statut": "contractuel_public", "debut": "1992-09",
        "liquidation": "2026-03", "inaptitude": "oui",
    }))
    cas.append(("inaptitude_a_60_ans_en_2010", {
        "naissance": "1950-03-15", "debut": "1975-09", "liquidation": "2010-04",
        "inaptitude": "oui",
    }))
    # L'ASPA de l'inapte, à l'âge de la version et non à soixante-cinq ans
    # (R. 815-1) : au départ en 2022, et aujourd'hui pour l'inapte parti en
    # 2024 qui n'a pas soixante-cinq ans.
    cas.append(("inaptitude_aspa_au_depart", {
        "naissance": "1960-03-15", "debut": "1999-09", "liquidation": "2022-04",
        "salaire": "0.5", "inaptitude": "oui",
    }))
    cas.append(("inaptitude_aspa_aujourd_hui", {
        "naissance": "1962-03-15", "debut": "2000-09", "liquidation": "2024-04",
        "salaire": "0.5", "inaptitude": "oui",
    }))
    # LES AUTRES TAUX PLEINS DE L. 351-8 (fiches ``taux_plein_*``) : l'ancien
    # déporté parti à soixante ans en 2010 avec trente ans d'assurance ; l'ancien
    # combattant d'Algérie, trente mois de services, parti à soixante-deux ans
    # en 2002 ; l'ouvrière mère de trois enfants, à l'âge légal en 2022 ; le
    # travailleur manuel de 1978, dès soixante ans, assurances sociales
    # d'avant 1945 comprises.
    cas.append(("taux_plein_ancien_deporte", {
        "naissance": "1950-03-15", "debut": "1980-09", "liquidation": "2010-04",
        "deporte": "oui",
    }))
    cas.append(("taux_plein_ancien_combattant", {
        "naissance": "1940-03-15", "debut": "1964-09", "liquidation": "2002-04",
        "guerre": "30",
    }))
    cas.append(("taux_plein_mere_ouvriere", {
        "naissance": "1960-03-15", "sexe": "F", "debut": "1990-09",
        "liquidation": "2022-04", "enfants": "3", "travail_manuel": "ouvrier",
    }))
    # L'AGENT DE LA BANQUE DE FRANCE DONT L'EMPLOI OUVRE LE DROIT CINQ ANS PLUS
    # TÔT (action 191 ; fiche ``age_ouverture_banque_de_france_actifs``) : né en
    # 1962, parti à cinquante-sept ans en 2019, dix-neuf trimestres de décote.
    cas.append(("banque_de_france_emploi_classe", {
        "statut": "agent_banque_de_france", "naissance": "1962-01-15",
        "debut": "1990-02", "liquidation": "2019-02", "banque": "active",
    }))
    # LE PERSONNEL DE DIRECTION DE LA BANQUE DE FRANCE, AU SIXIÈME DEGRÉ (action
    # 191 ; fiche ``limite_age_banque_de_france``, colonnes de l'article 241 du
    # statut) : né en janvier 1950, entré à vingt-deux ans, il sert jusqu'à 64
    # ans et demi, sous sa limite de 65 ans, quand l'agent de droit commun, sa
    # carrière complète, part le 26 juillet 2012.
    cas.append(("banque_de_france_direction_6e_degre", {
        "statut": "agent_banque_de_france", "naissance": "1950-01-15",
        "debut": "1972-02", "liquidation": "2014-07", "banque": "direction_6",
    }))
    # L'ÉLECTRICIEN QUI DIT SES SERVICES ACTIFS ET INSALUBRES (action 193 ; fiche
    # ``bonification_services_classes_ieg``) : né en 1960, entré en 1984, parti à
    # soixante ans, dix ans et demi actifs et six insalubres, trois ans et neuf
    # mois de bonification ; et l'agent sédentaire de la même carrière, que le
    # droit ne laisse partir qu'à soixante et un ans et quatre mois.
    for services, annees in (("classes", ("10.5", "6")), ("sedentaires", ("0", ""))):
        cas.append((f"ieg_services_{services}", {
            "statut": "agent_ieg", "naissance": "1960-01-15", "debut": "1984-01",
            "liquidation": "2020-02", "services_actifs_ieg": annees[0],
            "services_insalubres_ieg": annees[1],
        }))
    # SON ÂGE DE DÉPART SUIT SES SERVICES (action 193 ; fiche
    # ``age_ouverture_ieg_actifs``), et chacun part au sien : l'agent de bureau,
    # à soixante-deux ans et neuf mois s'il est né en 1965, à soixante ans avant
    # juillet 2008 ; le né en 1970, à soixante ans et trois mois avec neuf années
    # de services actifs, à cinquante-sept ans et neuf mois avec dix de services
    # insalubres ; l'agent entré à quarante-cinq ans, avec ses dix-sept ans de
    # services.
    for nom, modifications in (
            ("agent_de_bureau", {
                "naissance": "1965", "liquidation": "62.75", "services_actifs_ieg": "0"}),
            ("agent_de_bureau_avant_2008", {
                "naissance": "1945", "liquidation": "60", "services_actifs_ieg": "0"}),
            ("neuf_annees_actives", {
                "naissance": "1970", "liquidation": "60.25", "services_actifs_ieg": "9"}),
            ("dix_annees_insalubres", {
                "naissance": "1970", "liquidation": "57.75", "services_actifs_ieg": "0",
                "services_insalubres_ieg": "10"}),
            ("entre_a_45_ans", {
                "statut": "salarie_prive_non_cadre", "naissance": "1965", "liquidation": "62",
                "metier2_debut": "45", "metier2_statut": "agent_ieg"})):
        cas.append((f"ieg_age_{nom}", {"statut": "agent_ieg", "debut": "22", **modifications}))
    # LE MICRO-ENTREPRENEUR SAISI PAR SON CHIFFRE D'AFFAIRES (action 138,
    # étape 12) : abattu de 71, 50 ou 34 % selon l'activité (L. 613-7, II), en
    # euros, en net, où il passe tel quel, et en multiples ; la Cipav routée
    # vers la CNAVPL et sa complémentaire.
    for activite, modifications in (
            ("vente", {"salaire": "3000"}),
            ("services", {"salaire": "2500", "montants": "net"}),
            ("liberal", {"salaire": "1.5", "unite_revenu": "moyen"}),
            ("cipav", {"salaire": "4000"})):
        cas.append((f"micro_entrepreneur_{activite}", {
            "statut": "micro_entrepreneur", "naissance": "1975-03-15",
            "debut": "2009-01", "liquidation": "2039-04", "micro": activite,
            "unite_revenu": "euros_mois", **modifications,
        }))
    # Ses trimestres se valident sur le revenu que sa cotisation achète, non
    # sur le revenu abattu (circulaire Cnav n° 2024-23) : 1 450 € de ventes
    # par mois en valident deux en 2025, et non trois, le taux de base des
    # indépendants passant à 17,87 % sans que la part de base suive ; 550 € de
    # recettes à la Cipav en valident deux, et non trois, l'assiette minimale
    # du libéral ne le touchant pas.
    for nom, activite, salaire in (("vente_au_seuil", "vente", "1450"),
                                   ("cipav_petites_recettes", "cipav", "550")):
        cas.append((f"micro_entrepreneur_{nom}", {
            "statut": "micro_entrepreneur", "naissance": "1975-03-15",
            "debut": "2009-01", "liquidation": "2039-04", "micro": activite,
            "unite_revenu": "euros_mois", "salaire": salaire,
        }))
    # L'ASSURANCE MALADIE DU MICRO-ENTREPRENEUR EN 2014 ET EN 2015 (action 177,
    # étape 6) : né en 1990, il commence en 2014 au plancher de la saisie, que
    # le profil de carrière abaisse d'un sixième ses premières années. Hors de
    # la maladie du RSI, ses ventes de 2015 valident un trimestre, et non
    # aucun (circulaire RSI n° 2016/010, point 1).
    cas.append(("micro_entrepreneur_hors_maladie_rsi", {
        "statut": "micro_entrepreneur", "naissance": "1990-03-15",
        "debut": "2014-01", "liquidation": "2054-04", "micro": "vente",
        "unite_revenu": "euros_mois", "salaire": "1230", "maladie": "hors_rsi",
    }))
    # L'INDICE MAJORÉ (action 138, étape 10) : le fonctionnaire de l'État saisi
    # par l'indice de son bulletin de paie, que le point de l'année fait
    # traitement, sans primes puis avec le cinquième de sa rémunération en
    # primes, que le traitement laisse.
    for nom, primes in (("", "0"), ("_et_primes", "0.2")):
        cas.append((f"fonctionnaire_indice_majore{nom}", {
            "statut": "fonctionnaire_etat", "naissance": "1975-03-15",
            "debut": "1998-09", "liquidation": "2039-04", "indice": "majore",
            "unite_revenu": "euros_mois", "salaire": "500", "primes": primes,
        }))
    cas.append(("taux_plein_travailleur_manuel_1978", {
        "naissance": "1918-03-15", "debut": "1933-09", "liquidation": "1978-04",
        "travail_manuel": "penible",
    }))
    # L'ASPA d'un couple (L. 815-9, D. 815-1, D. 815-2) : une petite carrière
    # partie à soixante-cinq ans en 2020, sous le plafond du couple, ses
    # ressources et celles du conjoint comptées. Un conjoint de cinquante-cinq
    # ans n'est pas allocataire : l'assuré reçoit tout ce qui manque, au plus
    # le montant d'une personne seule. Un conjoint de soixante-trois ans ne
    # l'est pas encore au départ, et l'est aujourd'hui : chacun reçoit la
    # moitié de ce qui manque au couple.
    petite_en_couple = {"naissance": "1955-03-15", "debut": "1994-01",
                        "liquidation": "2020-04", "unite_revenu": "moyen", "salaire": "0.2"}
    cas.append(("aspa_couple_un_seul_allocataire", {
        **petite_en_couple, "conjoint": "1965", "ressources_conjoint": "3000"}))
    cas.append(("aspa_couple_deux_allocataires_aujourd_hui", {
        **petite_en_couple, "conjoint": "1957", "ressources_conjoint": "6000"}))
    # LA MAJORATION POUR CONJOINT À CHARGE (L. 351-13 ; action 138, étape 17) :
    # le salarié parti en 1995, dont le conjoint sans ressources a déjà
    # soixante-cinq ans, reçoit 4 000 F par an au départ, 609,80 € aujourd'hui ;
    # celui dont le conjoint ne les a qu'en juin 1997, à compter de juillet.
    parti_en_1995 = {"naissance": "1930-03-15", "debut": "1952-09", "liquidation": "1995-04",
                     "ressources_conjoint": "0"}
    cas.append(("conjoint_a_charge_au_depart", {**parti_en_1995, "conjoint": "1928"}))
    cas.append(("conjoint_a_charge_a_ses_soixante_cinq_ans", {
        **parti_en_1995, "conjoint": "1932-06"}))
    # LA RETRAITE POUR INVALIDITÉ DES FONCTIONNAIRES : à la radiation des
    # cadres, à tout âge, sans décote. L'agent de l'État radié à quarante-cinq
    # ans, invalide à 70 % du fait du service, sa rente viagère et le plafond
    # du traitement ; l'hospitalière radiée à trente-quatre ans, invalide à
    # 80 %, portée à la moitié du traitement ; la territoriale aux dix ans de
    # services, au minimum garanti en quinzièmes ; l'agent de l'État radié qui
    # passe au privé, sa pension de fonctionnaire servie dès sa radiation ;
    # l'agent radié en 2000, avant la décote, sa rente à 45 %.
    cas.append(("invalidite_radiation_etat_imputable", {
        "naissance": "1975", "statut": "fonctionnaire_etat", "radiation_invalidite": "2020-06",
        "invalidite_imputable": "oui", "taux_invalidite": "70",
        "metier2_debut": "2020-06", "metier2_statut": "sans_activite",
    }))
    cas.append(("invalidite_radiation_hospitaliere_moitie_du_traitement", {
        "naissance": "1985", "statut": "fonctionnaire_territorial_hospitalier",
        "debut": "2012-09", "radiation_invalidite": "2019-09", "taux_invalidite": "80",
        "metier2_debut": "2019-09", "metier2_statut": "sans_activite",
    }))
    cas.append(("invalidite_radiation_minimum_garanti_quinziemes", {
        "naissance": "1980", "statut": "fonctionnaire_territorial_hospitalier",
        "debut": "2005-09", "salaire": "0.5", "radiation_invalidite": "2015-09",
        "taux_invalidite": "30", "metier2_debut": "2015-09", "metier2_statut": "sans_activite",
    }))
    cas.append(("invalidite_radiation_puis_prive", {
        "naissance": "1975", "statut": "fonctionnaire_etat", "primes": "0.2",
        "radiation_invalidite": "2020-06",
        "metier2_debut": "2020-06", "metier2_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("invalidite_radiation_en_2000", {
        "naissance": "1960", "statut": "fonctionnaire_etat", "radiation_invalidite": "2000-03",
        "invalidite_imputable": "oui", "taux_invalidite": "45",
        "metier2_debut": "2000-03", "metier2_statut": "sans_activite",
    }))
    cas.append(("invalidite_substituee_en_1980", {
        "naissance": "1920-03-15", "debut": "1936-09", "liquidation": "1982-07",
        "interruptions": "1975:1982:invalidite",
    }))
    # Le 28 octobre 2026, la catégorie de la pension d'invalidité (action 138,
    # étape 4) : le même ex-invalide, qui la date et la dit de première
    # catégorie, à 30 % du salaire annuel moyen ; sa pension de vieillesse
    # n'est plus portée à sa pension d'invalidité.
    cas.append(("invalidite_substituee_en_1980_premiere_categorie", {
        "naissance": "1920-03-15", "debut": "1936-09", "liquidation": "1982-07",
        "interruptions": "1975:1982:invalidite", "invalidite": "1975-01",
        "categorie_invalidite": "1",
    }))
    # LE DÉPART ANTICIPÉ DES ASSURÉS HANDICAPÉS (droit/invalidite.py, fiche
    # retraite_anticipee_handicap). Le salarié né en 1973 qui part à
    # cinquante-cinq ans avec ses 112 trimestres cotisés en situation de
    # handicap, au taux plein, majoré, l'Agirc-Arrco sans coefficient ; celui
    # dont la majoration s'écrête à la pension entière ; la fonctionnaire
    # hospitalière partie à cinquante-sept ans ; le fonctionnaire de l'État
    # handicapé, sans décote à son âge légal ; l'incapacité sans la durée, au
    # taux plein à soixante-deux ans ; le contractuel, que l'Ircantec sert sans
    # coefficient.
    cas.append(("handicap_depart_a_55_ans", {
        "naissance": "1973-06-01", "debut": "2000-04", "liquidation": "2028-06",
        "handicap": "1995-01",
    }))
    cas.append(("handicap_majoration_ecretee", {
        "naissance": "1973-06-01", "debut": "1992-01", "liquidation": "2032-06",
        "handicap": "1992-01",
    }))
    cas.append(("handicap_hospitaliere_a_57_ans", {
        "naissance": "1970-06-01", "sexe": "F", "statut": "fonctionnaire_territorial_hospitalier",
        "debut": "2004-01", "liquidation": "2027-06", "handicap": "2004-01",
    }))
    cas.append(("handicap_fonctionnaire_sans_decote", {
        "naissance": "1966-06-01", "statut": "fonctionnaire_etat", "debut": "2000-01",
        "liquidation": "2030-06", "handicap": "2020-01",
    }))
    cas.append(("handicap_taux_plein_a_62_ans", {
        "naissance": "1965-06-15", "debut": "2000-09", "liquidation": "2027-07",
        "handicap": "2020-01",
    }))
    cas.append(("handicap_contractuel_ircantec", {
        "naissance": "1973-06-01", "statut": "contractuel_public", "debut": "2000-04",
        "liquidation": "2028-06", "handicap": "1995-01",
    }))
    # LES CARRIÈRES HORS DE FRANCE (droit/etranger.py). Dix ans et demi au
    # Maroc avant la France : la convention de 2007 les fait compter pour le
    # taux, jamais pour la durée ; les mêmes en Algérie, en non-salarié, que
    # la convention ne vise pas, et dont seule l'activité d'avant 1983 compte ;
    # l'agent de l'État, dont l'Allemagne fait le taux plein et que le Maroc
    # laisse décoté ; la hospitalière passée par une organisation
    # internationale ; l'entré au Portugal à quinze ans, qui part en carrière
    # longue ; le Britannique d'avant 2021, sous l'accord de commerce et de
    # coopération ; l'activité d'avant 1983 dans un État sans accord.
    au_maroc = {"etranger1_pays": "MA", "etranger1_debut": "1980-01",
                "etranger1_fin": "1990-09"}
    ne_en_1962 = {"naissance": "1962-03-15", "debut": "1990-09", "liquidation": "2026-04"}
    cas.append(("etranger_maroc_taux_plein", {**ne_en_1962, **au_maroc}))
    cas.append(("etranger_algerie_non_salarie", {
        **ne_en_1962, **au_maroc, "etranger1_pays": "DZ",
        "etranger1_activite": "non_salariee"}))
    cas.append(("etranger_fonctionnaire_allemagne", {
        **ne_en_1962, **au_maroc, "statut": "fonctionnaire_etat", "etranger1_pays": "DE"}))
    cas.append(("etranger_fonctionnaire_maroc", {
        **ne_en_1962, **au_maroc, "statut": "fonctionnaire_etat"}))
    cas.append(("etranger_organisation_internationale", {
        **ne_en_1962, "statut": "fonctionnaire_territorial_hospitalier",
        "etranger1_pays": "OI", "etranger1_debut": "2011-01", "etranger1_fin": "2014-07"}))
    cas.append(("etranger_portugal_carriere_longue", {
        "naissance": "1958-05-15", "debut": "1985-01", "liquidation": "2018-06",
        "etranger1_pays": "PT", "etranger1_debut": "1974-03", "etranger1_fin": "1985-01"}))
    cas.append(("etranger_royaume_uni_puis_fonction_publique", {
        **ne_en_1962, "etranger1_pays": "GB", "etranger1_debut": "1985-01",
        "etranger1_fin": "1990-09", "metier2_debut": "2000-01",
        "metier2_statut": "fonctionnaire_etat"}))
    cas.append(("etranger_sans_accord_avant_1983", {
        "naissance": "1950-02-15", "debut": "1978-01", "liquidation": "2012-03",
        "etranger1_pays": "autre", "etranger1_debut": "1968-01",
        "etranger1_fin": "1978-01"}))
    # L'ASSURANCE VOLONTAIRE DES EXPATRIÉS (L. 742-1, R. 742-4 ; action 177,
    # étape 10) : la salariée partie de 2015 à 2024 hors de tout accord, qui
    # cotise en 3e catégorie, et que le régime général compte comme en France
    # sur le salaire forfaitaire, la moitié du plafond ; le jeune parti à
    # vingt ans, en 4e catégorie jusqu'au trimestre de ses vingt-deux ans, en
    # 1re ensuite.
    cas.append(("assurance_volontaire_3e_categorie", {
        "naissance": "1962-03-15", "debut": "1984-01", "liquidation": "2027-04",
        "etranger1_pays": "autre", "etranger1_debut": "2015-01",
        "etranger1_fin": "2025-01", "etranger1_avv": "3"}))
    cas.append(("assurance_volontaire_avant_22_ans", {
        "naissance": "1991-05-10", "debut": "2009-09", "liquidation": "2056-06",
        "etranger1_pays": "autre", "etranger1_debut": "2012-01",
        "etranger1_fin": "2016-01", "etranger1_avv": "1"}))
    # La pension nationale contre la pension proratisée, chacune à son
    # minimum : au petit salaire, cinq ans en Allemagne puis une carrière
    # française complète, la nationale l'emporte ; vingt-cinq ans en Espagne,
    # la proratisée, au minimum réduit à la part française de toute la
    # carrière ; les mêmes au Sénégal, sans comparaison, et une pension
    # sénégalaise qui écrête le minimum.
    petit_salaire = {"naissance": "1960-03-15", "liquidation": "2024-04",
                     "unite_revenu": "moyen", "salaire": "0.45"}
    en_espagne = {**petit_salaire, "debut": "2003-01", "etranger1_pays": "ES",
                  "etranger1_debut": "1978-01", "etranger1_fin": "2003-01"}
    cas.append(("etranger_allemagne_pension_nationale", {
        **petit_salaire, "debut": "1982-01", "etranger1_pays": "DE",
        "etranger1_debut": "1977-01", "etranger1_fin": "1982-01"}))
    cas.append(("etranger_espagne_minimum_proratise", en_espagne))
    cas.append(("etranger_senegal_minimum_ecrete", {
        **en_espagne, "etranger1_pays": "SN", "pension_etrangere1_pays": "SN",
        "pension_etrangere1": "750", "pension_etrangere1_debut": "2020-04"}))
    # La même pension sénégalaise, commencée un an après le départ : le
    # minimum, entier au départ, se révise aujourd'hui (R. 173-8).
    cas.append(("etranger_senegal_minimum_revise", {
        **en_espagne, "etranger1_pays": "SN", "pension_etrangere1_pays": "SN",
        "pension_etrangere1": "750", "pension_etrangere1_debut": "2025-01"}))
    # Un seul accord à la fois : le Japon, qui ne fait compter aucun État
    # tiers, plutôt que le Maroc, qui n'est pas lié au Japon ; la Tunisie, qui
    # fait compter l'Espagne, liée aux deux États (exemples du CLEISS).
    cas.append(("etranger_japon_maroc_un_seul_accord", {
        "naissance": "1963-03-15", "debut": "2001-01", "liquidation": "2026-01",
        "etranger1_pays": "JP", "etranger1_debut": "1982-01", "etranger1_fin": "1997-01",
        "etranger2_pays": "MA", "etranger2_debut": "1997-01", "etranger2_fin": "2001-01"}))
    cas.append(("etranger_espagne_tunisie_etat_tiers", {
        "naissance": "1964-03-15", "debut": "2002-01", "liquidation": "2027-01",
        "etranger1_pays": "ES", "etranger1_debut": "1984-01", "etranger1_fin": "1996-01",
        "etranger2_pays": "TN", "etranger2_debut": "1996-01", "etranger2_fin": "2002-01"}))
    # La liste d'États tiers datée : en 2016, celle de la circulaire Cnav
    # n° 2011/78, où la Roumanie compte avec le Maroc.
    cas.append(("etranger_maroc_roumanie_liste_de_2011", {
        "naissance": "1951-03-15", "debut": "2000-01", "liquidation": "2016-04",
        "etranger1_pays": "MA", "etranger1_debut": "1975-01", "etranger1_fin": "1990-01",
        "etranger2_pays": "RO", "etranger2_debut": "1990-01", "etranger2_fin": "2000-01"}))
    # LES PÉRIODES ASSIMILÉES (droit/compter.py, action 130, sixième domaine),
    # que la saisie déclare : un an de TUC avant l'embauche, pour une pension
    # prise depuis septembre 2023 ; l'apprenti de 1983, avant la fiche de
    # 2014, et celui de 2016, payé peu, que le complément porte ; quatre-vingts
    # jours de stage de la formation professionnelle dans une année sans
    # activité ; une sportive de haut niveau à vingt ans.
    entre_en_1987 = {"naissance": "1966-04-10", "debut": "1987-09",
                     "liquidation": "2030-05"}
    cas.append(("assimilee_tuc_avant_l_embauche", {
        **entre_en_1987, "assimilee1_motif": "stage_d_insertion",
        "assimilee1_dispositif": "tuc", "assimilee1_debut": "1985-10-01",
        "assimilee1_fin": "1986-10-01"}))
    cas.append(("assimilee_apprenti_avant_2014", {
        **entre_en_1987, "debut": "1983-09", "apprentissage": "1",
        "metier2_debut": "1985-09", "metier2_statut": "salarie_prive_non_cadre"}))
    cas.append(("assimilee_apprenti_paye_peu", {
        "naissance": "2000-02-20", "debut": "2016-09", "liquidation": "2065-03",
        "salaire": "0.15", "apprentissage": "1",
        "metier2_debut": "2018-09", "metier2_statut": "salarie_prive_non_cadre",
        "metier2_salaire": "0.8"}))
    cas.append(("assimilee_stage_sans_activite", {
        "naissance": "1970-05-12", "debut": "1992-09", "liquidation": "2034-06",
        "metier2_debut": "2016-01",
        "metier2_statut": "sans_activite", "metier3_debut": "2017-01",
        "metier3_statut": "salarie_prive_non_cadre", "metier3_salaire": "0.8",
        "assimilee1_motif": "stage_de_formation_professionnelle",
        "assimilee1_debut": "2016-03-07", "assimilee1_fin": "2016-07-01",
        "assimilee1_jours": "80"}))
    cas.append(("assimilee_sportive_de_haut_niveau", {
        "naissance": "1992-06-03", "sexe": "F", "debut": "2017-01",
        "liquidation": "2056-07", "assimilee1_motif": "sportif_de_haut_niveau",
        "assimilee1_debut": "2012-06-03", "assimilee1_fin": "2017-01-01"}))
    # L'ASPA n'est servie qu'à qui réside en France : une petite carrière,
    # quatre ans au Maroc puis vingt-six en France, repartie vivre au Maroc.
    cas.append(("etranger_residence_au_maroc_sans_aspa", {
        "naissance": "1955-03-15", "debut": "1994-01", "liquidation": "2020-04",
        "unite_revenu": "moyen", "salaire": "0.2", "etranger1_pays": "MA",
        "etranger1_debut": "1990-01", "etranger1_fin": "1994-01", "residence": "MA"}))
    # Les limites du domaine, levées : la même petite carrière en France huit
    # mois par an, qui garde l'ASPA de son départ en 2020 mais plus celle
    # d'aujourd'hui, et une pension marocaine qui la réduit d'autant ; les
    # années du salaire annuel moyen de la pension proratisée, réduites au
    # prorata des régimes étrangers équivalents (circulaire de 2008).
    petite_au_maroc = {"naissance": "1955-03-15", "debut": "1994-01",
                       "liquidation": "2020-04", "unite_revenu": "moyen", "salaire": "0.2",
                       "etranger1_pays": "MA", "etranger1_debut": "1990-01",
                       "etranger1_fin": "1994-01"}
    cas.append(("etranger_huit_mois_en_france", {**petite_au_maroc, "mois_en_france": "8"}))
    cas.append(("etranger_pension_marocaine_dans_l_aspa", {
        **petite_au_maroc, "pension_etrangere1_pays": "MA", "pension_etrangere1": "150",
        "pension_etrangere1_debut": "2019-01"}))
    cas.append(("etranger_salaire_moyen_reduit_2009", {
        "naissance": "1949-01-15", "debut": "1993-01", "liquidation": "2009-07",
        "etranger1_pays": "DE", "etranger1_debut": "1969-07", "etranger1_fin": "1988-01",
        "etranger2_pays": "BE", "etranger2_debut": "1988-01", "etranger2_fin": "1993-01"}))
    # LE MINIMUM VIEILLESSE DES COLLECTIVITÉS D'OUTRE-MER (droit/outre_mer.js) : la petite
    # carrière dans chacune, présumée y rester ; la calédonienne partie en métropole, le
    # Parisien installé à Papeete ; et la pension de la CAFAT prise avant 2007, qui porte
    # elle-même un minimum.
    petite = {"naissance": "1959-01-01", "sexe": "F", "debut": "1994-01",
              "liquidation": "2026-01", "unite_revenu": "moyen", "salaire": "0.2"}
    caledonienne = {**petite, "statut": "salarie_nouvelle_caledonie"}
    cas.append(("collectivite_nouvelle_caledonie", caledonienne))
    cas.append(("collectivite_nouvelle_caledonie_partie_en_metropole", {
        **caledonienne, "residence": "metropole"}))
    cas.append(("collectivite_nouvelle_caledonie_pension_de_2005", {
        **caledonienne, "naissance": "1945-01-01", "debut": "1983-01",
        "liquidation": "2005-01"}))
    cas.append(("collectivite_polynesie", {**petite, "statut": "salarie_polynesie"}))
    cas.append(("collectivite_polynesie_depuis_la_metropole", {
        **petite, "naissance": "1949-01-01", "debut": "1984-01", "liquidation": "2010-01",
        "residence": "PF"}))
    cas.append(("collectivite_wallis_et_futuna", {
        **petite, "statut": "salarie_wallis_et_futuna"}))
    cas.append(("collectivite_mayotte", {
        **petite, "statut": "salarie_mayotte", "interruptions": "2002:2025:sans_activite"}))
    cas.append(("collectivite_saint_pierre_et_miquelon", {
        **petite, "statut": "salarie_saint_pierre_et_miquelon"}))
    # LE RÉTABLISSEMENT : qui part sans la durée qui ouvre une pension — quinze
    # ans avant 2011, deux depuis — passe au régime général et à l'Ircantec,
    # le premier portant le dernier traitement dans la limite du plafond de
    # chaque année. Treize ans à l'hôpital partis en 1997, dix ans sous
    # l'uniforme partis en 1990 ; la même hospitalière, que la fin de carrière
    # sans activité fait entrer au salaire annuel moyen ; trois ans à l'État
    # partis en 2013, qui ont leur pension ; et quatre ans sous l'uniforme
    # partis en 2016, rétablis : engagé avant 2014, le militaire garde ses
    # quinze ans (loi n° 2014-40, article 42, II).
    cas.append(("metiers_hospitalier_treize_ans_puis_prive", {
        "naissance": "1962", "statut": "fonctionnaire_territorial_hospitalier",
        "metier2_debut": "35", "metier2_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("metiers_hospitalier_treize_ans_puis_sans_activite", {
        "naissance": "1962", "statut": "fonctionnaire_territorial_hospitalier",
        "metier2_debut": "35", "metier2_statut": "salarie_prive_non_cadre",
        "metier3_debut": "45", "metier3_statut": "sans_activite",
    }))
    cas.append(("metiers_militaire_dix_ans_puis_prive", {
        "naissance": "1962", "statut": "militaire", "debut": "18",
        "metier2_debut": "28", "metier2_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("metiers_etat_trois_ans_depuis_2011", {
        "naissance": "1985",
        "metier2_debut": "25", "metier2_statut": "fonctionnaire_etat",
        "metier3_debut": "28", "metier3_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("metiers_militaire_engage_en_2012_quatre_ans", {
        "naissance": "1985",
        "metier2_debut": "27", "metier2_statut": "militaire",
        "metier3_debut": "31", "metier3_statut": "salarie_prive_non_cadre",
    }))
    # Six métiers : le maximum du formulaire, et cinq changements rapprochés —
    # une année entière ne revient alors à aucun métier en totalité.
    cas.append(("metiers_maximum", {
        "naissance": "1960", "liquidation": "62",
        "metier2_debut": "40", "metier2_statut": "agent_sncf",
        "metier3_debut": "43", "metier3_statut": "avocat",
        "metier4_debut": "46", "metier4_statut": "marin",
        "metier5_debut": "49", "metier5_statut": "exploitant_agricole",
        "metier6_debut": "52", "metier6_statut": "salarie_prive_cadre",
    }))
    # Le changement tombe en cours d'année, et le mois de naissance décide
    # duquel des deux métiers l'année relève : juillet donne six mois contre
    # six — l'égalité revient au métier qui ouvre l'année.
    for mois, cote in (("5", "avant"), ("7", "egalite"), ("10", "apres")):
        cas.append((f"metiers_changement_en_cours_d_annee_{cote}", {
            "naissance_mois": mois, "metier2_debut": "42",
            "metier2_statut": "artisan", "metier2_salaire": "3",
        }))
    # Deux activités À LA FOIS, déclarées comme telles : la seconde s'ajoute à
    # la première au lieu de la remplacer. Un régime distinct qui sert sa
    # pension en plus, puis deux régimes alignés que la liquidation unique
    # réunit, sur une période bornée qui commence et finit en cours d'année —
    # là où le plafond de quatre trimestres et la somme des revenus d'une même
    # année se voient.
    cas.append(("cumul_salarie_et_liberal", {
        "metier2_debut": "35", "metier2_statut": "medecin_liberal",
        "metier2_salaire": "0.8", "metier2_cumul": "oui",
    }))
    cas.append(("cumul_salarie_et_artisan_borne", {
        "naissance_mois": "5", "salaire": "2",
        "metier2_debut": "40.25", "metier2_statut": "artisan",
        "metier2_salaire": "0.5", "metier2_cumul": "oui", "metier2_fin": "52.5",
    }))
    # Une interruption qui tombe sur le changement de métier : l'année n'est pas
    # cotisée, mais elle relève quand même d'un statut, et d'un seul.
    cas.append(("metiers_avec_interruption", {
        "naissance": "1970", "metier2_debut": "40", "metier2_statut": "artisan",
        "interruptions": "2008:2012:chomage_indemnise",
    }))

    # Interruptions de carrière, primes, enfants — ce que les scénarios
    # notionnels neutralisent.
    cas.append(("interruption_simple", {"interruptions": "2000:2004:education_enfant"}))
    # L'AVPF du père ne court que depuis le 1er janvier 1985 (fiche avpf ;
    # action 175, H7) : un homme, faiblement payé, au foyer de 1980 à 1986.
    cas.append(("interruption_pere_avant_1985", {
        "naissance": "1955", "salaire": "0.3",
        "interruptions": "1980:1986:education_enfant",
    }))
    cas.append(("interruption_multiple", {
        "interruptions": "1999:2001:chomage_indemnise, 2008:2009:maladie",
        "naissance": "1970",
    }))
    # LE CHÔMAGE AUX COMPLÉMENTAIRES (action 141). La solidarité — l'ASS, qui
    # suit l'assurance — vaut des points à 4 % à l'Arrco et à 8 % sur la
    # tranche B de l'Agirc avant 2019, à 12 % dans une entreprise née après
    # 1981, à 4 % au régime unifié ; le salaire de référence s'arrête à quatre
    # plafonds ; et rien n'est validé avant le 1er octobre 1967.
    cas.append(("chomage_puis_solidarite_cadre", {
        "statut": "salarie_prive_cadre", "salaire": "1.5", "naissance": "1965",
        "interruptions": "2010:2011:chomage_indemnise, 2012:2014:chomage_solidarite",
    }))
    cas.append(("solidarite_entreprise_recente", {
        "statut": "salarie_prive_cadre_entreprise_recente", "salaire": "1.5",
        "naissance": "1966",
        "interruptions": "2009:2010:chomage_indemnise, 2011:2013:chomage_solidarite",
    }))
    cas.append(("solidarite_regime_unifie", {
        "naissance": "1968",
        "interruptions": "2019:2020:chomage_indemnise, 2021:2023:chomage_solidarite",
    }))
    cas.append(("chomage_au_dela_de_quatre_plafonds", {
        "statut": "salarie_prive_cadre", "salaire": "8", "profil": "plat",
        "naissance": "1970", "interruptions": "2021:2022:chomage_indemnise",
    }))
    cas.append(("chomage_avant_1967", {
        "naissance": "1945-03-15", "debut": "1964-09", "liquidation": "2005-04",
        "interruptions": "1966:1968:chomage_indemnise",
    }))
    # La préretraite du FNE : les taux de la solidarité, la garantie minimale
    # de points à leur proportion, et un salaire de référence borné à deux
    # plafonds depuis 1998. Le salarié agricole n'a rien avant le 1er avril
    # 1974, quand l'assurance chômage le couvre.
    cas.append(("preretraite_fne_cadre", {
        "statut": "salarie_prive_cadre", "salaire": "3", "naissance": "1940",
        "liquidation": "60", "interruptions": "1997:1999:preretraite_fne",
    }))
    cas.append(("preretraite_fne_garantie", {
        "statut": "salarie_prive_cadre", "salaire": "0.9", "naissance": "1940",
        "liquidation": "60", "interruptions": "1997:1999:preretraite_fne",
    }))
    cas.append(("chomage_salarie_agricole", {
        "statut": "salarie_agricole", "naissance": "1940",
        "interruptions": "1972:1975:chomage_indemnise",
    }))
    # L'outre-mer. En Nouvelle-Calédonie, l'Arrco n'est obligatoire que depuis
    # 1995 : les années d'avant sont des services passés, validés sans
    # cotisation et absents du compte notionnel, et le chômage, que la CAFAT
    # indemnise, ne vaut aucun point. À Saint-Pierre-et-Miquelon, l'Unédic
    # indemnise, et l'Arrco valide.
    cas.append(("chomage_et_services_passes_caledoniens", {
        "statut": "salarie_nouvelle_caledonie", "naissance": "1950",
        "interruptions": "1990:1990:chomage_indemnise, 2003:2004:chomage_indemnise",
    }))
    cas.append(("chomage_saint_pierre_et_miquelon", {
        "statut": "salarie_saint_pierre_et_miquelon", "naissance": "1960",
        "interruptions": "2003:2004:chomage_indemnise",
    }))
    # Le régime des cultes, en deux fractions (`droit/cultes.py`). Avant 1998,
    # le maximum de l'année au prorata de cent cinquante trimestres, à
    # soixante-cinq ans, les années d'avant 1979 validées gratuitement ; de
    # 1998 à 2006, la même et celle des règles du régime général ; depuis le
    # décret n° 2006-1325, au taux plein, portée au minimum contributif, et à
    # taux minoré, au maximum décoté.
    cas.append(("cultes_avant_1998", {
        "statut": "ministre_du_culte", "naissance": "1925", "debut": "35",
        "liquidation": "65",
    }))
    cas.append(("cultes_deux_fractions_avant_2006", {
        "statut": "ministre_du_culte", "naissance": "1938", "debut": "20",
        "liquidation": "65",
    }))
    cas.append(("cultes_taux_plein_depuis_2010", {
        "statut": "ministre_du_culte", "naissance": "1950", "debut": "20",
    }))
    cas.append(("cultes_taux_minore", {
        "statut": "membre_congregation", "naissance": "1955", "debut": "30",
        "liquidation": "62",
    }))
    # L'indemnisation cesse au taux plein (L. 5421-4 du code du travail) : à
    # l'âge légal pour qui a la durée requise, à l'âge d'annulation de la
    # décote pour qui ne l'a pas. Les années de chômage d'après ne valent rien.
    cas.append(("chomage_au_dela_du_taux_plein", {
        "statut": "salarie_prive_cadre", "salaire": "1.5", "naissance": "1958",
        "debut": "20", "liquidation": "66",
        "interruptions": "2016:2024:chomage_indemnise",
    }))
    cas.append(("chomage_jusqu_a_l_annulation", {
        "naissance": "1950", "debut": "30", "liquidation": "67",
        "interruptions": "2008:2017:chomage_indemnise",
    }))
    # Les dates que les lignes ne disent pas. La convention de la préretraite
    # du FNE, prise à son premier millésime : d'avant le 1er avril 1984, elle
    # vaut les taux de l'assurance jusqu'au bout ; d'avant 1998, quatre
    # plafonds. La rupture qui précède l'ASS : d'avant le 1er juin 2000,
    # l'Arrco valide aux taux obligatoires, même après 2000. Et la coupure :
    # à soixante-cinq ans avant 1983, à l'âge légal avec la durée depuis le
    # 1er avril 1983.
    cas.append(("preretraite_fne_avant_1984", {
        "statut": "salarie_prive_cadre", "salaire": "2", "naissance": "1926",
        "debut": "18", "liquidation": "60",
        "interruptions": "1982:1985:preretraite_fne",
    }))
    cas.append(("preretraite_fne_entree_en_1996", {
        "statut": "salarie_prive_cadre", "salaire": "3", "naissance": "1939",
        "liquidation": "60", "interruptions": "1996:1998:preretraite_fne",
    }))
    cas.append(("solidarite_apres_une_rupture_de_1998", {
        "naissance": "1950", "liquidation": "60",
        "interruptions": "1998:1999:chomage_indemnise, 2000:2009:chomage_solidarite",
    }))
    cas.append(("chomage_apres_65_ans_avant_1983", {
        "naissance": "1912", "debut": "20", "liquidation": "67",
        "interruptions": "1974:1979:chomage_indemnise",
    }))
    cas.append(("chomage_coupe_en_avril_1983", {
        "naissance": "1921", "debut": "18", "liquidation": "65",
        "interruptions": "1980:1986:chomage_indemnise",
    }))
    # DEUX CASES QU'AUCUN CAS TYPE N'EXERÇAIT. Un fonctionnaire interrompu :
    # la pension de l'État se proratise sur les SERVICES, dont L. 9 écarte le
    # chômage. Et une carrière longue hachée : le départ anticipé compte la
    # durée COTISÉE, que D. 351-1-2 complète d'une liste fermée de périodes
    # réputées telles, chacune sous sa limite. Les deux règles ne tenaient
    # qu'aux tests Python, le portage ne leur était comparé sur rien.
    cas.append(("fonctionnaire_interrompu", {
        "statut": "fonctionnaire_etat", "sexe": "F", "enfants": "2",
        "interruptions": "2000:2004:chomage_indemnise",
    }))
    cas.append(("carriere_longue_hachee", {
        "naissance": "1965", "debut": "17", "liquidation": "60",
        "salaire": "0.8", "profil": "plat",
        "interruptions": "1990:1990:chomage_indemnise, 1995:1997:maternite",
    }))
    # La garantie minimale de points de l'Agirc, qu'aucun témoin n'exerçait
    # dans ses trois règles : une cadre payée sous le plafond, entrée en
    # juillet, au chômage une année et malade deux. Le plancher se proratise
    # sur l'année d'entrée, ne vaut pas pour le chômage (annexe I, art. 8 bis),
    # vaut pour la maladie (art. 8), et le compte reçoit sa cotisation.
    cas.append(("garantie_minimale_cadre_sous_le_plafond", {
        "statut": "salarie_prive_cadre", "sexe": "F", "salaire": "0.6",
        "profil": "plat", "debut": "22.5",
        "interruptions": "2005:2005:chomage_indemnise, 2008:2009:maladie",
    }))
    cas.append(("primes_fonction_publique", {
        "statut": "fonctionnaire_etat", "primes": "0.22",
    }))
    # Les trois régimes de l'IRCEC ont leur propre barème de minoration — 2,5 %
    # pour chacune des deux premières années manquantes, 5 % ensuite, ou le
    # coefficient du régime de base s'il est plus favorable — et le RAAP comme
    # le RACD majorent de 10 % la pension de qui a eu trois enfants. Les
    # témoins des statuts d'auteur ont tous une carrière complète et aucun
    # enfant : ni le barème ni la majoration n'étaient comparés au portage. Une
    # autrice dramatique entrée à quarante ans, mère de trois enfants, les fait
    # jouer tous les deux, au RAAP comme au RACD.
    cas.append(("auteur_dramatique_carriere_courte", {
        "statut": "auteur_dramatique", "naissance": "1970", "debut": "40",
        "enfants": "3", "sexe": "F",
    }))
    cas.append(("enfants", {"enfants": "3", "sexe": "F"}))
    # L'Ircantec majore le total de ses points de 10 % pour trois enfants, 5 %
    # de plus par enfant jusqu'à 30 % pour sept (article 15 de l'arrêté du
    # 30 décembre 1970) : le modèle servait 10 % à toutes. Deux contractuelles
    # du public, mères de quatre et de sept enfants.
    cas.append(("ircantec_quatre_enfants", {
        "statut": "contractuel_public", "enfants": "4", "sexe": "F"}))
    cas.append(("ircantec_sept_enfants", {
        "statut": "contractuel_public", "enfants": "7", "sexe": "F"}))

    # Les trimestres accordés au titre des enfants ne dépendent pas du seul
    # nombre d'enfants : la MDA n'existe pas avant 1972, elle vaut un an par
    # enfant jusqu'en 1974, elle va à la mère, et la fonction publique sert sa
    # propre bonification — un an par enfant né avant 2004, deux trimestres
    # ensuite. Un cas par branche, pour que la table se lise dans les témoins.
    # La carrière commence à trente ans : une carrière complète est au taux
    # plein et proratisée à un, et ces trimestres n'y déplacent rien — ils ne se
    # voient que sur une carrière incomplète, qui est aussi le cas où le droit
    # les a voulus.
    enfants = {"enfants": "3", "sexe": "F", "debut": "30"}
    cas.append(("enfants_carriere_incomplete", dict(enfants)))
    cas.append(("enfants_pere", {**enfants, "sexe": "H"}))
    cas.append(("enfants_avant_1972", {
        **enfants, "naissance": "1910", "liquidation": "60",
    }))
    cas.append(("enfants_loi_boulin", {
        **enfants, "naissance": "1913", "liquidation": "60",
    }))
    cas.append(("enfants_fonction_publique_nes_avant_2004", {
        **enfants, "statut": "fonctionnaire_etat", "naissance": "1960",
    }))
    cas.append(("enfants_fonction_publique_nes_depuis_2004", {
        **enfants, "statut": "fonctionnaire_etat", "naissance": "1985",
    }))
    # UN SEUL RÉGIME accorde ces trimestres, et R. 173-15 dit lequel : le
    # régime spécial qui peut servir une pension et où le droit est ouvert,
    # sinon le régime général. La fonctionnaire passée au privé garde sa
    # bonification, moins favorable que la MDA ; celle qui n'a servi qu'un an
    # avant 2011 n'a pas les quinze ans et reçoit la MDA ; celle recrutée après
    # la naissance d'un enfant né depuis 2004 aussi, faute d'avoir accouché
    # après son recrutement ; l'agente de la SNCF partie avant juillet 2008
    # sans ses quinze ans, de même.
    mixte = {"enfants": "2", "sexe": "F", "debut": "22"}
    cas.append(("enfants_fonctionnaire_puis_prive", {
        **mixte, "naissance": "1962", "statut": "fonctionnaire_etat",
        "metier2_debut": "50", "metier2_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("enfants_fonctionnaire_un_an_puis_prive", {
        **mixte, "naissance": "1962", "statut": "fonctionnaire_etat",
        "metier2_debut": "23", "metier2_statut": "salarie_prive_non_cadre",
    }))
    cas.append(("enfants_prive_puis_fonctionnaire_nes_avant_2004", {
        **mixte, "naissance": "1962",
        "metier2_debut": "40", "metier2_statut": "fonctionnaire_etat",
    }))
    cas.append(("enfants_prive_puis_fonctionnaire_nes_depuis_2004", {
        **mixte, "naissance": "1980",
        "metier2_debut": "40", "metier2_statut": "fonctionnaire_etat",
    }))
    cas.append(("enfants_sncf_partie_avant_2008", {
        **mixte, "naissance": "1962", "statut": "agent_sncf",
        "metier2_debut": "35", "metier2_statut": "salarie_prive_non_cadre",
    }))
    # Un an à l'État, un an à la CNRACL : chacun seul n'a pas les deux ans de
    # R. 4-1, mais les régimes interpénétrés se comptent ensemble, et c'est le
    # dernier, la CNRACL, qui accorde.
    cas.append(("enfants_etat_et_territorial_un_an_chacun", {
        **mixte, "naissance": "1980",
        "metier2_debut": "23", "metier2_statut": "fonctionnaire_etat",
        "metier3_debut": "24", "metier3_statut": "salarie_prive_non_cadre",
        "metier4_debut": "40", "metier4_statut": "fonctionnaire_territorial_hospitalier",
        "metier5_debut": "41", "metier5_statut": "salarie_prive_non_cadre",
    }))
    # Artisane liquidant avant l'absorption du RSI par la CNAV : c'est bien son
    # régime aligné qui porte les trimestres, comme l'article L. 634-2 le veut.
    cas.append(("enfants_regime_aligne", {
        **enfants, "statut": "artisan", "naissance": "1950",
    }))
    # L'exploitante agricole de trois enfants : la bonification d'un dixième
    # que le code rural sert depuis le 1er juillet 1974 (action 89).
    cas.append(("enfants_exploitante_agricole", {
        **enfants, "statut": "exploitant_agricole", "naissance": "1960",
    }))
    # CHAQUE ENFANT COMPTE À SA DATE (le domaine « les dates des enfants »,
    # docs/architecture.md, § 11). Une fonctionnaire dont un enfant naît avant
    # 2004 et deux après reçoit, enfant par enfant, la bonification de L. 12 b
    # puis la majoration de L. 12 bis. Celle qui a eu un enfant avant son
    # recrutement, né depuis 2004, le voit compter au régime général, et le
    # suivant, né en service, à l'État : le régime général est compétent « si
    # un ou plusieurs enfants n'ouvrent pas droit à majoration » dans le régime
    # spécial (circulaire Cnav 2017-01, fiches n° 6.2a et 6.2b). Une seule
    # naissance déclarée : la présomption pose les autres.
    cas.append(("enfants_dates_de_part_et_d_autre_de_2004", {
        **enfants, "statut": "fonctionnaire_etat", "naissance": "1972",
        "naissances": "1999,2004-11,2008",
    }))
    cas.append(("enfants_dates_avant_et_apres_le_recrutement", {
        **mixte, "naissance": "1980", "naissances": "2006,2012",
        "metier2_debut": "30", "metier2_statut": "fonctionnaire_etat",
    }))
    cas.append(("enfants_une_naissance_declaree", {
        **enfants, "statut": "fonctionnaire_etat", "naissance": "1975",
        "naissances": "1998",
    }))
    # LES RÉGIMES SPÉCIAUX QUI ONT LEUR FICHE (action 89) : la SNCF n'accorde
    # que deux trimestres de durée par enfant né après le recrutement, aucun
    # aux services ; la RATP une année de services par enfant né avant le
    # 1er juillet 2008, puis deux trimestres de durée pour le premier enfant de
    # la fratrie et quatre pour les suivants. Trois enfants de part et d'autre
    # de juillet 2008, nés après l'entrée au régime.
    cas.append(("enfants_sncf_trois_enfants", {
        **enfants, "statut": "agent_sncf", "naissance": "1975",
        "naissances": "2006,2009,2012",
    }))
    cas.append(("enfants_ratp_trois_enfants", {
        **enfants, "statut": "agent_ratp", "naissance": "1975",
        "naissances": "2006,2009,2012",
    }))
    # Les IEG doublent la bonification du second d'une fratrie de deux.
    cas.append(("enfants_ieg_trois_enfants", {
        **enfants, "statut": "agent_ieg", "naissance": "1975",
        "naissances": "2006,2009,2012",
    }))
    cas.append(("enfants_ieg_deux_enfants", {
        **enfants, "enfants": "2", "statut": "agent_ieg", "naissance": "1975",
        "naissances": "2006,2007",
    }))
    # La CRPCEN coupe au 1er juillet 2006 : quatre trimestres au taux avant,
    # deux puis quatre trimestres de durée ensuite.
    cas.append(("enfants_crpcen_trois_enfants", {
        **enfants, "statut": "clerc_de_notaire", "naissance": "1972",
        "naissances": "2003,2006-09,2009",
    }))
    # La Comédie-Française coupe au 1er juillet 2008, la Banque de France au 1er
    # avril 2007 : une année de services avant, deux trimestres de durée ensuite.
    cas.append(("enfants_comedie_francaise_trois_enfants", {
        **enfants, "statut": "personnel_comedie_francaise", "naissance": "1975",
        "naissances": "2005,2008-03,2010",
    }))
    cas.append(("enfants_banque_de_france_trois_enfants", {
        **enfants, "statut": "agent_banque_de_france", "naissance": "1975",
        "naissances": "2005,2007-02,2010",
    }))
    # LES ENFANTS À CHARGE de l'Agirc-Arrco (action 138, étape 17) : le salarié
    # parti en 2022 avec deux enfants de moins de dix-huit ans voit sa
    # complémentaire majorée de 10 %, puis de 5 % depuis janvier 2026, quand
    # l'aîné a dix-huit ans, et de rien en mai 2030.
    cas.append(("enfants_a_charge_agirc_arrco", {
        "statut": "salarie_prive_non_cadre", "naissance": "1960-03-15", "debut": "1982-09",
        "liquidation": "2022-04", "enfants": "2", "naissances": "2008,2012-05",
    }))
    # LE DÉPART ANTICIPÉ DES PARENTS DE TROIS ENFANTS (action 138, étape 17) :
    # la mère qui réunit quinze ans de services et son troisième enfant liquide
    # sa pension civile à tout âge. Avant 2004, à 150 trimestres et sans décote ;
    # née en 1955, elle garde la durée et la décote de 2007 ; née en 1965, elle a
    # celles de ses soixante ans, en 2025 ; le père n'y a rien. L'hospitalière
    # active partie en février 2011 garde l'ancien calcul, celle née en 1966 a
    # la durée de l'année de ses cinquante-sept ans.
    parents = {**enfants, "statut": "fonctionnaire_etat"}
    cas.append(("parents_trois_enfants_avant_2004", {
        **parents, "naissance": "1950", "debut": "25", "liquidation": "50",
        "naissances": "1976,1978,1981",
    }))
    cas.append(("parents_trois_enfants_ancien_calcul_decote", {
        **parents, "naissance": "1955", "debut": "38", "liquidation": "56",
        "naissances": "1980,1982,1985",
    }))
    cas.append(("parents_trois_enfants_nouveau_calcul", {
        **parents, "naissance": "1965", "debut": "23", "liquidation": "50",
        "naissances": "1990,1992,1995",
    }))
    cas.append(("parents_trois_enfants_pere", {
        **parents, "sexe": "H", "naissance": "1965", "debut": "23", "liquidation": "50",
        "naissances": "1990,1992,1995",
    }))
    cas.append(("parents_trois_enfants_active_fevrier_2011", {
        **parents, "statut": "fonctionnaire_hospitalier_actif", "naissance": "1961",
        "debut": "22", "liquidation": "50", "naissances": "1984,1986,1988",
    }))
    cas.append(("parents_trois_enfants_active_nouveau_calcul", {
        **parents, "statut": "fonctionnaire_hospitalier_actif", "naissance": "1966",
        "debut": "22", "liquidation": "50", "naissances": "1989,1991,1994",
    }))
    # LE PLAFOND DE L. 18 (action 138, étape 17) : la pension majorée pour
    # enfants du code des pensions bornée au traitement. Huit enfants au taux de
    # 80 %, partie en 2017, à l'État puis à la CNRACL : 100 % du traitement. La
    # surcote qui porte la pension au plafond lui retire sa majoration en 2017,
    # non plus en 2021, depuis la décision du Conseil d'État du 29 décembre
    # 2020 ; huit enfants et une surcote en 2022, le traitement et la surcote.
    huit = {**parents, "enfants": "8", "naissance": "1955", "debut": "22",
            "naissances": "1977,1979,1981,1983,1985,1987,1989,1991"}
    cas.append(("plafond_l18_huit_enfants", {**huit, "liquidation": "62"}))
    cas.append(("plafond_l18_huit_enfants_cnracl", {
        **huit, "statut": "fonctionnaire_territorial_hospitalier", "liquidation": "62",
    }))
    cas.append(("plafond_l18_huit_enfants_surcote", {**huit, "liquidation": "67"}))
    cas.append(("plafond_l18_surcote_2017", {
        **parents, "naissance": "1950", "debut": "22", "liquidation": "67",
        "naissances": "1972,1974,1976",
    }))
    cas.append(("plafond_l18_surcote_2021", {
        **parents, "naissance": "1954", "debut": "22", "liquidation": "67",
        "naissances": "1976,1978,1980",
    }))
    # LES BASCULES DES VERSIONS, là où le modèle datait à l'année ce que le
    # droit date au jour : la veille et le lendemain de trois bornes que les
    # fiches du domaine déclarent approchées. Chaque témoin fige ce que le
    # modèle rend, et la correction qui suivra le fera bouger, chiffre par
    # chiffre. Le b ter vaut pour les pensions prenant effet à compter du
    # 1er septembre 2026 ; la loi n° 75-3, pour celles d'après le 30 juin
    # 1974, avec sa condition de neuf ans d'éducation ; le décret de 2003 donne
    # un trimestre par année d'éducation de 2004 à mars 2010.
    cas.append(("enfants_b_ter_avant_septembre_2026", {
        **enfants, "enfants": "2", "statut": "fonctionnaire_etat_super_actif",
        "naissance": "1972", "debut": "22", "liquidation": "54.25",
        "naissances": "1998,2005",
    }))
    cas.append(("enfants_loi_75_3_juillet_1974", {
        **enfants, "enfants": "1", "naissance": "1914", "liquidation": "60.5",
    }))
    cas.append(("enfants_neuf_ans_d_education_avant_2004", {
        **enfants, "enfants": "2", "naissance": "1930", "liquidation": "60",
        "naissances": "1955,1985",
    }))
    cas.append(("enfants_un_trimestre_par_annee_d_education", {
        **enfants, "enfants": "2", "naissance": "1948", "liquidation": "60",
        "naissances": "1975,2004",
    }))
    # La loi Boulin ne visait que les mères d'AU MOINS DEUX enfants : le même
    # départ, avec un enfant, ne donne rien.
    cas.append(("enfants_loi_boulin_enfant_unique", {
        **enfants, "enfants": "1", "naissance": "1913", "liquidation": "60",
    }))
    # Une libérale : la CNAVPL rend aux mères la majoration de durée depuis le
    # 1er avril 2010 (L. 643-1-1), et c'est un régime EN POINTS qui la porte.
    # Deux enfants lui valent seize trimestres, et sa décote tombe à zéro.
    cas.append(("enfants_liberale", {
        **enfants, "statut": "profession_liberale", "enfants": "2",
        "naissance": "1964", "debut": "24", "liquidation": "62.75",
    }))
    # La CAVAMAC ne majore depuis 2024 que les années COTISÉES au-delà de
    # 67 ans : deux années de travail valent 10 %, deux années d'attente rien.
    agent_general = {"statut": "agent_general_assurance", "naissance": "1960",
                     "liquidation": "69"}
    cas.append(("agent_general_surcote_cotisee", dict(agent_general)))
    cas.append(("agent_general_surcote_sans_cotiser", {
        **agent_general, "interruptions": "2027:2028:sans_activite",
    }))

    # Surcote parentale : durée requise atteinte à 63 ans, trimestres pour
    # enfants, et une année de travail de plus que la loi de 2023 a imposée.
    parentale = {"enfants": "2", "sexe": "F", "debut": "18",
                 "naissance": "1968", "liquidation": "64"}
    cas.append(("surcote_parentale", dict(parentale)))
    cas.append(("surcote_parentale_pere", {**parentale, "sexe": "H"}))
    cas.append(("surcote_parentale_duree_incomplete", {**parentale, "debut": "30"}))
    cas.append(("surcote_parentale_fonction_publique", {
        **parentale, "statut": "fonctionnaire_etat",
    }))
    cas.append(("surcote_parentale_avec_surcote_ordinaire", {
        **parentale, "liquidation": "67",
    }))

    # La SNCF et la RATP ont leur table de durée requise, leur âge de référence
    # de la décote fixé à cinquante-sept ans et leur âge de surcote : trois
    # branches que le cas de base, né en 1975 et parti à soixante-quatre ans
    # avec 172 trimestres, ne visite pas.
    for nom, statut, naissance, liquidation in (
        ("sncf_depart_a_l_ouverture", "agent_sncf_conduite", 1980, "54"),
        ("ratp_duree_propre", "agent_ratp", 1966, "60"),
        ("sncf_surcote_apres_soixante_quatre_ans", "agent_sncf", 1975, "66"),
        ("ieg_duree_par_anciennete_active", "agent_ieg", 1968, "60"),
        ("ieg_depart_a_l_ouverture", "agent_ieg", 1968, "57.25"),
        # Des RETRAITÉS : la durée se lit au mois où ils ont réuni les
        # conditions (calendrier de 2008, table de 2014), l'âge à leur
        # génération — et non à l'année où ils sont partis.
        ("sncf_retraite_de_2010", "agent_sncf_conduite", 1960, "50"),
        ("ieg_generation_1965_partie_en_2025", "agent_ieg", 1965, "60"),
        ("ratp_generation_1970", "agent_ratp", 1970, "56"),
        # L'agent des ateliers : la moitié de ses onze ans de services d'après
        # cinquante ans, cinq ans au plus.
        ("ratp_ateliers_generation_1965", "agent_ratp_tableau_a", 1965, "61"),
        # L'agent de conduite né en 1970 réunit les conditions en 2021, avant
        # cinquante-cinq ans : il doit la durée de la génération qui les a ce
        # mois-là, 168 trimestres, et non les 169 de la sienne (article 12-1).
        ("sncf_generation_1970", "agent_sncf_conduite", 1970, "56"),
        # La surcote est celle du fonctionnaire, 1,25 % par trimestre depuis
        # 2009, dans la limite de vingt trimestres jusqu'au 31 décembre 2016
        # (article 13, II, du décret n° 2008-639 ; article 14, III, du décret
        # n° 68-382) : l'agent de conduite né en 1951, parti à sa limite d'âge
        # en 2016, en a vingt depuis ses soixante ans ; l'agent de l'Opéra né
        # en 1950, parti à soixante-six ans, plus de vingt, que la limite arrête.
        ("sncf_surcote_de_2016", "agent_sncf_conduite", 1951, "65"),
        ("opera_limite_de_la_surcote", "personnel_opera", 1950, "66"),
    ):
        cas_statut(nom, statut, naissance)
        assert cas[-1][0] == nom, f"{nom} : aucun âge d'entrée admissible"
        cas[-1][1]["liquidation"] = liquidation
    # La CRPCEN et la Comédie-Française, pour les pensions de 2017 et après,
    # demandent la durée en vigueur aux soixante ans de l'assuré (III de
    # l'article 85 du décret n° 90-1215, VI de l'article 12 du décret
    # n° 68-960). Le clerc né en mars 1957 ouvre son droit à soixante ans et
    # quatre mois, en juillet 2017, après la marche du calendrier de 2008 que
    # ses soixante ans précèdent : 164 trimestres, et non 165 ; le sociétaire
    # né en janvier 1958, en septembre 2018 : 165, et non 166.
    for nom, statut, date, liquidation in (
        ("crpcen_generation_1957_apres_soixante_ans", "clerc_de_notaire",
         "1957-03-15", "2017-08"),
        ("comedie_francaise_generation_1958_apres_soixante_ans",
         "personnel_comedie_francaise", "1958-01-15", "2018-10"),
    ):
        cas_statut(nom, statut, int(date[:4]), date)
        assert cas[-1][0] == nom, f"{nom} : aucun âge d'entrée admissible"
        cas[-1][1]["liquidation"] = liquidation

    # LA RÉVERSION (le domaine de la réversion, docs/architecture.md, § 11) :
    # l'assuré déclare son conjoint et son décès, après son départ, et le
    # scénario 1 liquide pour le survivant dans chacun de ses régimes. Un
    # salarié dont la veuve déclare ses ressources voit la réversion du régime
    # général écrêtée au plafond, pas celle de l'Agirc-Arrco ; un fonctionnaire
    # la sert à moitié, sans âge ni plafond ; un conjoint de quarante-cinq ans
    # attend ses cinquante-cinq ; un mariage de neuf mois, en 1995, n'ouvre rien
    # au régime général et tout à l'Arrco ; un décès à venir se chiffre en
    # euros du départ.
    reversion = {"naissance": "1958", "liquidation": "62", "conjoint": "1960",
                 "deces": "2023-05"}
    cas.append(("reversion_ressources_declarees", {
        **reversion, "ressources_conjoint": "15000"}))
    cas.append(("reversion_fonctionnaire", {
        **reversion, "statut": "fonctionnaire_etat", "primes": "0.2",
        "conjoint_sexe": "H"}))
    cas.append(("reversion_age_differe", {
        **reversion, "conjoint": "1975", "deces": "2021-06"}))
    # Le même conjoint, reconnu invalide en 2024 : l'Agirc-Arrco n'attend plus
    # ses cinquante-cinq ans, le régime général si (le quatrième domaine,
    # l'invalidité et l'inaptitude).
    cas.append(("reversion_conjoint_invalide", {
        **reversion, "conjoint": "1975", "deces": "2021-06",
        "conjoint_invalidite": "2024-02"}))
    # La CRPCEN reverse la moitié, sous la condition de mariage de L. 39 que
    # son article 113 emprunte (action 89).
    cas.append(("reversion_clerc_de_notaire", {
        **reversion, "statut": "clerc_de_notaire"}))
    # Les IEG, la moitié majoration comprise, sans durée du mariage quand il
    # précède la liquidation (action 89).
    cas.append(("reversion_agent_ieg", {
        **reversion, "statut": "agent_ieg", "liquidation": "57"}))
    # La SNCF, la moitié majorée pour trois enfants, sans durée du mariage
    # quand un enfant est né avant la cessation des fonctions ; un mariage de
    # vingt-trois mois contracté après le départ, sans enfant, n'ouvre rien ;
    # le survivant en concubinage au décès n'en jouit pas (décret n° 2008-639,
    # articles 18 et 19 ; action 138, étape 9).
    cas.append(("reversion_agent_sncf", {
        **reversion, "statut": "agent_sncf", "liquidation": "57", "enfants": "3"}))
    cas.append(("reversion_agent_sncf_mariage_tardif", {
        **reversion, "statut": "agent_sncf", "liquidation": "57", "mariage": "2021-06"}))
    cas.append(("reversion_agent_sncf_concubinage", {
        **reversion, "statut": "agent_sncf", "liquidation": "57",
        "nouvelle_union": "concubinage"}))
    # La pension de l'agent dépasse de peu le minimum de pension : sa
    # réversion ne descend pas sous 54 % de ce minimum, et la majoration pour
    # trois enfants en suit le montant (décret n° 2008-639, articles 15, 16 et
    # 18 ; action 138, étape 9).
    cas.append(("reversion_agent_sncf_minimum", {
        **reversion, "statut": "agent_sncf", "liquidation": "57", "enfants": "3",
        "salaire": "0.55"}))
    cas.append(("reversion_mariage_court_avant_2004", {
        "naissance": "1930", "liquidation": "60", "conjoint": "1935",
        "mariage": "1994-06", "deces": "1995-03"}))
    cas.append(("reversion_deces_a_venir", {
        "naissance": "1970", "conjoint": "1972", "deces": "2040-05"}))
    # Sans décès déclaré, la réversion d'essai d'un décès supposé juste après
    # le départ — ou en janvier de l'année courante pour qui est déjà parti
    # (présomption `deces_apres_le_depart`) : ce que la page montre.
    cas.append(("reversion_hypothese_au_depart", {"conjoint": "1977"}))
    cas.append(("reversion_hypothese_deja_parti", {
        "naissance": "1955", "liquidation": "62", "conjoint": "1957"}))
    # Le 4 octobre 2026 (action 142), la réversion du RAFP, de l'Ircantec et de
    # la complémentaire des indépendants : le fonctionnaire ci-dessus reverse
    # aussi la moitié de son RAFP. Le veuf de quarante-huit ans d'une
    # contractuelle, avec leurs deux enfants de moins de vingt et un ans, touche
    # tout de suite la moitié de son Ircantec, le régime général à cinquante-cinq
    # ans ; épousée deux ans avant sa mort, après son départ, elle ne lui en
    # laisse rien ; la veuve d'un artisan, aux ressources proches de deux
    # plafonds annuels, voit ses réversions complémentaires réduites au prorata ;
    # le fonctionnaire aux petites primes, payé de son RAFP en une fois, n'en
    # laisse rien non plus.
    cas.append(("reversion_contractuelle_deux_enfants", {
        **reversion, "statut": "contractuel_public", "sexe": "F", "conjoint": "1975",
        "conjoint_sexe": "H", "enfants": "2", "naissances": "2005,2008"}))
    cas.append(("reversion_contractuelle_mariage_court", {
        **reversion, "statut": "contractuel_public", "sexe": "F", "conjoint": "1950",
        "conjoint_sexe": "H", "mariage": "2021-06"}))
    cas.append(("reversion_artisan_plafond", {
        **reversion, "statut": "artisan", "ressources_conjoint": "86000"}))
    cas.append(("reversion_rafp_en_capital", {
        **reversion, "statut": "fonctionnaire_etat", "primes": "0.02"}))
    # Le 7 octobre 2026 (action 138, étape 4), la base de la réversion du
    # régime général : le petit salaire parti au taux plein, à soixante-sept
    # ans, et porté au minimum contributif laisse 54 % de sa pension sans lui.
    cas.append(("reversion_minimum_contributif", {
        "naissance": "1955", "liquidation": "67", "conjoint": "1962",
        "deces": "2024-05", "unite_revenu": "moyen", "salaire": "0.3"}))
    # Le 9 octobre 2026 (action 138, étape 4), le maximum de la réversion : le
    # cadre parti en 1990, dont le maximum des pensions a ramené la pension,
    # laisse à sa veuve 54 % de la pension calculée, menée jusqu'en 2005 ; mort
    # l'année de son départ, sa réversion est ramenée au maximum de l'année.
    maximum = {"naissance": "1925", "liquidation": "65", "conjoint": "1930",
               "salaire": "5", "statut": "salarie_prive_cadre"}
    cas.append(("reversion_maximum_des_pensions", {**maximum, "deces": "2005-05"}))
    cas.append(("reversion_au_maximum", {**maximum, "deces": "1990-09"}))
    # Le 9 octobre 2026 (action 138, étape 4), le plafond du ménage : la veuve
    # aux ressources déclarées, pacsée, compte celles de son nouveau conjoint
    # sous 1,6 fois le plafond ; salariée, elle voit son salaire abattu de 30 %.
    cas.append(("reversion_menage", {
        **reversion, "ressources_conjoint": "15000", "nouvelle_union": "pacs",
        "ressources_nouveau_conjoint": "16000"}))
    cas.append(("reversion_revenus_d_activite", {
        **reversion, "ressources_conjoint": "15000", "activite_conjoint": "15000"}))
    # Le 9 octobre 2026 (action 138, étape 4), l'assuré mort avant son départ
    # laisse la réversion de la pension qu'il eût obtenue à son décès : la mère
    # de trois enfants morte à cinquante-quatre ans, au taux plein de
    # l'inaptitude (R. 353-6), son veuf attendant ses cinquante-cinq ans ; le
    # fonctionnaire mort en activité, sans coefficient de minoration (L. 14, I).
    avant_le_depart = {"naissance": "1970", "liquidation": "64", "conjoint": "1972",
                       "deces": "2024-05"}
    cas.append(("reversion_deces_avant_le_depart", {
        **avant_le_depart, "sexe": "F", "conjoint_sexe": "H", "enfants": "3"}))
    cas.append(("reversion_fonctionnaire_mort_en_activite", {
        **avant_le_depart, "statut": "fonctionnaire_etat", "primes": "0.2"}))
    # Le 16 novembre 2026 (action 175, écart lourd n° 2 des circulaires), le
    # salarié mort en février 1972, dont la veuve a cinquante-cinq ans en 1976 :
    # sa pension se liquide aux règles de la date d'effet de la réversion
    # (R. 353-3), ramenée aux montants de 1972.
    cas.append(("reversion_deces_avant_le_depart_regles_de_l_effet", {
        "naissance": "1913", "liquidation": "65", "conjoint": "1921", "deces": "1972-02"}))
    # Le même jour, le partage entre conjoints et le remariage : le salarié marié
    # deux fois avant son dernier mariage laisse à sa veuve sa part de chaque
    # réversion, au prorata des mariages, le premier précédent conjoint, remarié,
    # n'étant plus de celui de l'Agirc-Arrco ; remariée en 2026, elle perd
    # l'Agirc-Arrco et garde le régime général. Le fonctionnaire divorcé laisse
    # à sa veuve, en concubinage dès 2024, sa part de la moitié de sa pension et
    # de son RAFP, jusque-là.
    partage = {**reversion, "mariage": "2005-06", "ex1": "1959", "ex1_mariage": "1980-06",
               "ex1_divorce": "1990-06", "ex1_remariage": "1993-02", "ex2": "1961",
               "ex2_mariage": "1991-03", "ex2_divorce": "2004-11"}
    cas.append(("reversion_partage_et_remariage", {
        **partage, "nouvelle_union": "mariage", "nouvelle_union_depuis": "2026-03",
        "ressources_conjoint": "15000"}))
    cas.append(("reversion_fonctionnaire_partage_concubinage", {
        **reversion, "statut": "fonctionnaire_etat", "primes": "0.2", "mariage": "2000-06",
        "ex1": "1959", "ex1_mariage": "1980-06", "ex1_divorce": "1995-06",
        "nouvelle_union": "concubinage", "nouvelle_union_depuis": "2024-09"}))
    # Le 9 octobre 2026 encore, le droit d'avant 2004 : la veuve d'un salarié
    # mort en 1971 attend ses cinquante-cinq ans au 1er janvier 1973 (décret
    # n° 72-1098), et sa réversion de 50 % est majorée de 4 % en 1982 et de
    # 3,846 % en 1995 ; celle d'un salarié mort en 1999 se cumule avec la
    # retraite qu'elle déclare dans la limite de D. 355-1 ; le veuf de la mère
    # morte avant son départ a ses deux enfants mineurs à charge, et la
    # majoration forfaitaire de L. 353-5.
    cas.append(("reversion_avant_1973", {
        "naissance": "1906", "liquidation": "65", "conjoint": "1916", "deces": "1971-03"}))
    cas.append(("reversion_cumul_avant_2004", {
        "naissance": "1925", "liquidation": "65", "conjoint": "1930", "deces": "1999-05",
        "ressources_conjoint": "6000"}))
    cas.append(("reversion_enfants_a_charge", {
        **avant_le_depart, "sexe": "F", "conjoint_sexe": "H", "enfants": "2",
        "naissances": "2012, 2014"}))
    # Le même jour, la septième partie : la veuve qui date sa propre retraite
    # après sa réversion de 1999 la voit réduite alors par la limite de cumul de
    # ce jour ; le veuf qui prend la sienne en 2029 perd la majoration pour
    # enfant à charge le mois suivant, avant que ses enfants n'aient dix-huit
    # ans ; le salarié parti en 1970 voit sa pension majorée de 6 % au 1er
    # décembre 1982, et la veuve de celui parti en 1971, mort en 1975, sa
    # réversion avec elle (lois n° 71-1132 à n° 82-599).
    cas.append(("reversion_cumul_a_sa_retraite", {
        "naissance": "1925", "liquidation": "65", "conjoint": "1940", "deces": "1999-05",
        "ressources_conjoint": "6000", "conjoint_retraite": "2001-03"}))
    cas.append(("reversion_enfants_jusqu_a_sa_retraite", {
        **avant_le_depart, "sexe": "F", "conjoint_sexe": "H", "enfants": "2",
        "naissances": "2012, 2014", "ressources_conjoint": "12000",
        "conjoint_retraite": "2029-01"}))
    cas.append(("retraite_majoree_en_1982", {"naissance": "1905", "liquidation": "65"}))
    cas.append(("reversion_majorations_avant_1983", {
        "naissance": "1906", "liquidation": "65", "conjoint": "1916", "deces": "1975-03"}))
    # Le 24 octobre 2026, la retraite du survivant qui suit sa réversion : la
    # veuve de 1999 qui prend la sienne en 2008 voit sa réversion recalculée aux
    # règles de ressources de 2004, ce jour-là ; le veuf de 2015, remarié en
    # 2018, voit la sienne révisée le mois qui suit sa retraite de 2020, son
    # ménage compté, pour la dernière fois (R. 353-1-1).
    cas.append(("reversion_recalculee_a_sa_retraite", {
        "naissance": "1925", "liquidation": "65", "conjoint": "1940", "deces": "1999-05",
        "ressources_conjoint": "12000", "conjoint_retraite": "2008-03"}))
    cas.append(("reversion_revisee_a_sa_retraite", {
        "naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
        "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "18000",
        "conjoint_retraite": "2020-07", "nouvelle_union": "mariage",
        "nouvelle_union_depuis": "2018-05", "ressources_nouveau_conjoint": "12000"}))
    # Le même jour, la réversion révisée avant la retraite du survivant, ou sans
    # elle (R. 353-1-1) : le veuf de 2015 qui travaille et se remarie en 2018,
    # révisée le mois qui suit, toujours révisable ; la veuve de 2010, sans
    # ressources, remariée avant son âge légal, où sa réversion se fige ; la
    # veuve de 2006 dont les cinquante-cinq ans abattent le salaire.
    cas.append(("reversion_revisee_au_menage", {
        "naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
        "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "15000",
        "activite_conjoint": "15000", "nouvelle_union": "mariage",
        "nouvelle_union_depuis": "2018-05", "ressources_nouveau_conjoint": "20000"}))
    cas.append(("reversion_figee_a_son_age_legal", {
        "naissance": "1945", "liquidation": "60", "conjoint": "1953-08", "deces": "2010-03",
        "nouvelle_union": "mariage", "nouvelle_union_depuis": "2014-09",
        "ressources_nouveau_conjoint": "28000"}))
    cas.append(("reversion_revisee_a_cinquante_cinq_ans", {
        "naissance": "1945", "liquidation": "60", "conjoint": "1953-09", "deces": "2006-10",
        "ressources_conjoint": "14000", "activite_conjoint": "14000"}))
    # Le même jour, le ménage qui se défait et l'activité qui cesse (R. 353-1-1) :
    # le veuf de 2015 pacsé en septembre, le pacs rompu en mars 2021, révisée
    # chaque fois le mois qui suit ; la veuve de 2006 qui cesse son activité en
    # février 2008, révisée en mars, ses cinquante-cinq ans n'abattant plus rien.
    cas.append(("reversion_revisee_quand_le_menage_se_defait", {
        "naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
        "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "25000",
        "activite_conjoint": "25000", "nouvelle_union": "pacs",
        "nouvelle_union_depuis": "2015-09", "nouvelle_union_fin": "2021-03",
        "ressources_nouveau_conjoint": "10000"}))
    cas.append(("reversion_revisee_a_la_fin_de_son_activite", {
        "naissance": "1945", "liquidation": "60", "conjoint": "1953-09", "deces": "2006-10",
        "ressources_conjoint": "14000", "activite_conjoint": "14000",
        "activite_conjoint_fin": "2008-02"}))
    # Le même jour, les ressources qui varient autrement (R. 353-1-1 ; circulaire
    # Cnav n° 2006-6, § 12) : la veuve de 2006, sans ressources, qui commence une
    # activité en mars 2007 ; le veuf de 2015 dont le salaire passe de 15 000 à
    # 25 000 € en mars 2018 ; remarié en mai 2018, sa conjointe dont les
    # ressources tombent de 20 000 à 12 000 € en janvier 2020.
    cas.append(("reversion_revisee_a_l_activite_reprise", {
        "naissance": "1945", "liquidation": "60", "conjoint": "1953-09", "deces": "2006-10",
        "activite_conjoint_variations": "2007-03:14000"}))
    variations = {"naissance": "1955", "liquidation": "60", "sexe": "F",
                  "conjoint": "1958-06", "conjoint_sexe": "H", "deces": "2015-03",
                  "ressources_conjoint": "15000", "activite_conjoint": "15000"}
    cas.append(("reversion_revisee_quand_son_salaire_change", {
        **variations, "activite_conjoint_variations": "2018-03:25000"}))
    cas.append(("reversion_revisee_quand_l_apport_du_menage_change", {
        **variations, "nouvelle_union": "mariage", "nouvelle_union_depuis": "2018-05",
        "ressources_nouveau_conjoint": "20000",
        "ressources_nouveau_conjoint_variations": "2020-01:12000"}))
    # Le 28 octobre 2026, ce qui prolonge la charge des enfants (action 138,
    # étape 4) : le veuf de 2024 garde la majoration pour son aînée, étudiante,
    # jusqu'à ses vingt ans, et pour son cadet, apprenti, jusqu'à la fin de son
    # contrat, en septembre 2033, au lieu de leurs dix-huit ans.
    cas.append(("reversion_enfants_etudiant_et_apprenti", {
        **avant_le_depart, "sexe": "F", "conjoint_sexe": "H", "enfants": "2",
        "naissances": "2012, 2014", "charge_enfants": "1:etudes, 2:apprentissage:2033-09"}))
    # Le même jour, l'enfant né après le départ (R. 353-10) : le père parti en
    # 2022, dont le fils naît en mai 2023, laisse à sa mort, en juin 2035, la
    # majoration pour enfant à charge à sa veuve ; mort en juin 2030, son enfant
    # posthume, né en février 2031, la lui ouvre le 1er mars, nulle à la date
    # d'effet de sa réversion.
    apres_le_depart = {"naissance": "1960", "sexe": "H", "liquidation": "62", "enfants": "1"}
    cas.append(("reversion_enfant_ne_apres_le_depart", {
        **apres_le_depart, "naissances": "2023-05", "conjoint": "1980", "deces": "2035-06"}))
    cas.append(("reversion_enfant_posthume", {
        **apres_le_depart, "naissances": "2031-02", "conjoint": "1975", "deces": "2030-06"}))
    # Le 31 décembre 2026, la réversion de l'Agirc d'un décès d'avant 2019 (action
    # 153) : dès les cinquante-cinq ans du veuf, à 60 % quand le régime général lui
    # sert la sienne ; à 55,2 %, le taux de ses cinquante-sept ans, quand ses
    # revenus l'en privent, jusqu'en juillet 2021, où ils ne comptent plus ; et
    # celle d'une cadre morte en activité, ouverte en février 2024, par les règles
    # de l'Arrco, sa majoration pour enfants entière.
    cadre_morte = {"naissance": "1950-03-15", "sexe": "F", "liquidation": "62",
                   "statut": "salarie_prive_cadre", "salaire": "2", "deces": "2016-05",
                   "enfants": "3", "naissances": "1976-04, 1978-06, 1980-06"}
    cas.append(("reversion_agirc_des_cinquante_cinq_ans", {
        **cadre_morte, "conjoint": "1963-03-15"}))
    cas.append(("reversion_agirc_minoree_puis_entiere", {
        **cadre_morte, "conjoint": "1959-03-15", "ressources_conjoint": "60000",
        "activite_conjoint": "60000", "activite_conjoint_fin": "2021-03"}))
    cas.append(("reversion_agirc_d_une_cadre_active", {
        **cadre_morte, "naissance": "1956-03-15", "conjoint": "1969-01-15"}))
    # Le 1er janvier 2027, un cadre marié trois fois : au conjoint épousé avant 1998,
    # l'Agirc et l'Arrco comptent aussi le mariage dissous avant juillet 1980.
    cas.append(("reversion_agirc_arrco_trois_conjoints", {
        "naissance": "1940", "liquidation": "60", "statut": "salarie_prive_cadre",
        "salaire": "2", "deces": "2016-05", "conjoint": "1950", "mariage": "1992-06",
        "ex1": "1941", "ex1_mariage": "1962-06", "ex1_divorce": "1975-06",
        "ex2": "1945", "ex2_mariage": "1980-09", "ex2_divorce": "1990-09"}))

    # Les carrières LUES sur un relevé, plutôt que reconstituées.
    cas.extend(_cas_releve())

    # Retraité de longue date : la bascule est postérieure à sa liquidation.
    cas.append(("deja_liquide", {"naissance": "1935", "liquidation": "60"}))
    cas.append(("liquidation_a_la_bascule", {"naissance": "1962", "liquidation": "64"}))

    return [{"nom": nom, "requete": {**BASE, **modifications}}
            for nom, modifications in cas]


def _fini(valeur):
    """Remplace NaN et les infinis par ``null``.

    ``json.dumps`` les écrit ``NaN`` et ``Infinity``, que la norme JSON ignore
    et que ``JSON.parse`` refuse. Le moteur Python en produit — l'écart au
    système actuel n'est pas défini quand ce système ne verse rien — là où les
    témoins, que le portage calcule, portent ``null``, que node écrit de même :
    la confrontation du moteur Python aux témoins (``tests/test_pont.py``) et
    les tests qui confrontent les deux moteurs sur un résultat entier
    (``tests/test_pcv_sante.py``, ``tests/test_reversion.py``) s'en servent.
    """
    if isinstance(valeur, float) and (valeur != valeur or valeur in (float("inf"), float("-inf"))):
        return None
    if isinstance(valeur, dict):
        return {cle: _fini(v) for cle, v in valeur.items()}
    if isinstance(valeur, list):
        return [_fini(v) for v in valeur]
    return valeur


def _simulations() -> dict:
    """Chaque témoin : sa requête, son résultat, et les appels de ``liquider``
    qu'il a faits, liquidations d'essai comprises (docs/architecture.md,
    § 7.8). Le portage, qui fait foi (note de décision 0005), simule chaque
    requête comme le site la simule (``pont.simulations``, action 161), et le
    Python relit son résultat sous la table des types du pont
    (``pont.resultat_des_donnees``), le zéro d'un champ flottant « 0.0 ». Le
    moteur Python, tant qu'il garde ses jumeaux, est confronté à chaque témoin,
    au bit près (``tests/test_pont.py``), et un test refuse qu'un témoin
    dépasse le nombre d'appels déclaré (``tests/test_liquidation.py``)."""
    cas = _cas()
    resultats, refusees = pont.simulations(
        [{"cle": un["nom"], "requete": un["requete"]} for un in cas])
    if refusees:
        raise ValueError(f"le portage refuse des témoins : {refusees}")
    return {un["nom"]: {"requete": un["requete"], **resultats[un["nom"]]} for un in cas}


#: Le bloc JSON de la page reprend les mêmes chiffres que les témoins
#: numériques, mais formatés par ``json.dumps`` : sa comparaison ne dirait rien
#: du rendu et ne ferait que constater que Python et JavaScript n'écrivent pas
#: les flottants de la même façon. On le retire des deux côtés.
_BLOC_JSON = re.compile(r'(<pre class="json">).*?(</pre>)', re.DOTALL)


def sans_bloc_json(html: str) -> str:
    return _BLOC_JSON.sub(r"\1\2", html)


#: Les pages dont le formulaire est le sujet, qui le gardent entier dans leur
#: témoin : le simulateur vierge, la saisie refusée, chaque état du formulaire
#: — plusieurs métiers, un relevé, une pension saisie, les multiples du salaire
#: moyen, le conjoint, l'après-départ. Les autres n'en figent que la balise :
#: un changement du formulaire réécrivait les cinquante et une pages du
#: simulateur, il ne réécrit plus que celles-ci (30 septembre 2026). Les trois
#: pages qui agrègent y étaient pour leur bloc de réglages, qu'elles n'ont plus
#: depuis le 10 octobre 2026. Le portage retire le même bloc avant de comparer
#: (``tests/js/moteur.test.js``).
FORMULAIRE_ENTIER = frozenset({
    "simuler", "simuler_saisie_refusee", "simuler_plusieurs_metiers",
    "simuler_releve", "simuler_par_pension", "simuler_revenu_en_multiples",
    "simuler_reversion", "simuler_demande_de_pension", "simuler_radiation_invalidite",
    "simuler_carriere_hors_de_france", "simuler_handicap", "simuler_micro_entrepreneur",
    "simuler_periodes_assimilees", "simuler_conjoint_collaborateur",
    "simuler_reversion_agricole", "simuler_indice_majore", "simuler_reversion_revisee",
    "simuler_invalidite_categorie",
})
_FORMULAIRE = re.compile(r'(<form class="carte"[^>]*>).*?(</form>)', re.DOTALL)


def sans_formulaire(html: str) -> str:
    return _FORMULAIRE.sub(r"\1\2", html)


#: Un jeu de règles qui n'est pas celui par défaut : l'indexation sur les prix
#: au lieu de la masse salariale, la bascule décalée de quatre ans, et la part
#: patronale portée au compte. Il servait aussi aux trois pages qui agrègent,
#: jusqu'au 10 octobre 2026 ; seul le simulateur l'applique désormais.
REGLES_AUTRES = {
    "indexation": "prix", "bascule": "2030", "part_cotisation": "totale",
    # Et le stock réindexé à la bascule : la convention d'avant le
    # 20 septembre 2026.
    "stock": "reindexe",
    # Et le taux de l'État porté entier au compte, et non la seule part que la
    # Cour des comptes rattache à la retraite — le défaut depuis le
    # 24 septembre 2026.
    "contribution_etat": "entiere",
}


def _pages() -> dict:
    demandes = [
        ("simuler", "/simuler", {}),
        ("simuler_calcul", "/simuler", BASE),
        ("simuler_femme_interrompue", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1968", "statut": "salarie_prive_non_cadre",
            "interruptions": "1995:1999:education_enfant", "enfants": "2",
            "salaire": "0.9",
        }),
        # Le micro-entrepreneur (action 138, étape 12) : salarié, puis
        # micro-entrepreneur saisi par son chiffre d'affaires ; le menu de son
        # activité, et le champ qui dit « chiffre d'affaires ». Puis le même,
        # saisi par sa pension : le revenu trouvé remonte en chiffre d'affaires.
        ("simuler_micro_entrepreneur", "/simuler", {
            **BASE, "unite_revenu": "euros_mois", "salaire": "2800",
            "metier2_debut": "2015-01", "metier2_statut": "micro_entrepreneur",
            "metier2_salaire": "4000", "micro": "services",
        }),
        ("simuler_micro_entrepreneur_par_pension", "/simuler", {
            **BASE, "statut": "micro_entrepreneur", "debut": "2009-01",
            "unite_revenu": "euros_mois", "salaire": "3500", "micro": "vente",
            "saisie_par": "pension", "pension": "900",
        }),
        # L'indice majoré (action 138, étape 10) : la fonctionnaire de l'État
        # saisie par son indice, avec le cinquième de sa rémunération en primes ;
        # le menu, et le champ qui dit l'indice et son traitement. Puis la même,
        # saisie par sa pension : le revenu trouvé remonte en indice.
        ("simuler_indice_majore", "/simuler", {
            **BASE, "sexe": "F", "statut": "fonctionnaire_etat",
            "unite_revenu": "euros_mois", "indice": "majore", "salaire": "520",
            "primes": "0.2",
        }),
        ("simuler_indice_majore_par_pension", "/simuler", {
            **BASE, "sexe": "F", "statut": "fonctionnaire_etat", "naissance": "1958-03",
            "debut": "1981-09", "liquidation": "2021-04", "unite_revenu": "euros_mois",
            "indice": "majore", "salaire": "520", "primes": "0.2",
            "situation": "retraite", "saisie_par": "pension", "pension": "2200",
        }),
        # L'avocat né en 1990 (action 186) : sa caisse entre au compte en 2042, avant
        # son départ ; 18 % et 5 % sont alors à sa charge en entier, là où l'artisan
        # garde ses cotisations jusqu'au bout.
        ("simuler_avocat", "/simuler", {
            **BASE, "statut": "avocat", "naissance": "1990", "debut": "26"}),
        # La Lodeom (action 138, étape 18) : le salarié dont l'employeur
        # d'outre-mer applique le barème de compétitivité renforcée ; sa fiche de
        # paie dit l'exonération à la place de la réduction générale.
        ("simuler_lodeom", "/simuler", {**BASE, "lodeom": "competitivite_renforcee"}),
        # Le conjoint collaborateur (action 138, étape 18) : salariée, puis
        # collaboratrice de son conjoint artisan à 50 % de son revenu ; le menu
        # de l'option, et le champ qui dit « revenu du chef d'entreprise ».
        ("simuler_conjoint_collaborateur", "/simuler", {
            **BASE, "sexe": "F", "unite_revenu": "euros_mois", "salaire": "2200",
            "metier2_debut": "2010-01", "metier2_statut": "conjoint_collaborateur_artisan",
            "metier2_salaire": "3200", "collaborateur": "moitie",
        }),
        # La réversion des non-salariés agricoles (action 138, étape 8) : la
        # conjointe collaboratrice veuve d'un exploitant depuis 2010 ; les deux
        # champs de sa réversion, et la PMR qui la retranche.
        ("simuler_reversion_agricole", "/simuler", {
            **BASE, "naissance": "1952-01-15", "sexe": "F",
            "statut": "collaborateur_agricole", "debut": "1972-01",
            "liquidation": "2016-02", "salaire": "0.3",
            "reversion_agricole": "2010-03", "reversion_agricole_mensuel": "150",
        }),
        ("simuler_regime_special", "/simuler", {
            **BASE, "statut": "agent_sncf_conduite", "naissance": "1960", "liquidation": "52",
        }),
        # La réversion (le domaine de la réversion, docs/architecture.md, § 11) :
        # le bloc « Conjoint » rempli, et la section qui dit ce que le conjoint
        # recevrait si l'assuré décédait juste après son départ — la réversion
        # du régime général réduite au plafond, celles de l'Agirc-Arrco
        # entières.
        ("simuler_reversion", "/simuler", {
            **BASE, "naissance": "1962-03-15", "liquidation": "2026-10",
            "conjoint": "1964", "ressources_conjoint": "14000",
        }),
        # La majoration pour enfant à charge servie après la date d'effet de la
        # réversion (action 138, étape 4) : l'enfant posthume, né en février
        # 2031 du père mort en juin 2030, l'ouvre le 1er mars, et la carte la
        # dit en plus, à sa date.
        ("simuler_reversion_enfant_posthume", "/simuler", {
            **BASE, "naissance": "1960", "liquidation": "62", "enfants": "1",
            "naissances": "2031-02", "conjoint": "1975", "deces": "2030-06",
        }),
        # Les révisions de la réversion (action 138, étape 4) : le veuf de 2030
        # dont le salaire change, puis cesse, pacsé en 2034 avec une conjointe
        # dont les ressources changent, et seul de nouveau en 2037 ; les quatre
        # champs qui les disent, et la carte qui dit chaque révision et les
        # ressources qu'elle retient.
        ("simuler_reversion_revisee", "/simuler", {
            **BASE, "naissance": "1960", "sexe": "F", "liquidation": "62",
            "conjoint": "1975-01", "deces": "2030-06", "ressources_conjoint": "30000",
            "activite_conjoint": "30000", "activite_conjoint_fin": "2036-05",
            "activite_conjoint_variations": "2033-01:33000", "nouvelle_union": "pacs",
            "nouvelle_union_depuis": "2034-10", "nouvelle_union_fin": "2037-04",
            "ressources_nouveau_conjoint": "14000",
            "ressources_nouveau_conjoint_variations": "2035-06:9000",
        }),
        # UN DÉPART PAR RÉGIME (droit/departs.py) : l'aide-soignante partie de
        # l'hôpital, dont le régime général et l'Arrco attendent l'âge légal.
        # Partie en 2022, sa pension d'aujourd'hui ne les compte pas encore ;
        # partant en 2034, elle lit quand sa retraite sera complète.
        ("simuler_departs_echelonnes", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1965", "debut": "20", "liquidation": "57",
            "metier2_debut": "30",
            "metier2_statut": "fonctionnaire_territorial_hospitalier_actif",
        }),
        # L'ex-invalide (droit/invalidite.py) : sa pension de vieillesse remplace
        # sa pension d'invalidité à soixante-deux ans, avant son départ déclaré,
        # et la page dit pourquoi elle commence à cette date.
        ("simuler_invalidite_substituee", "/simuler", {
            **BASE, "naissance": "1965-06-15", "debut": "1986-09", "liquidation": "2029-07",
            "interruptions": "2019:2029:invalidite",
        }),
        # La catégorie de la pension d'invalidité (action 138, étape 4) :
        # l'ex-invalide de 1975, substitué en avril 1980, la dit de troisième ;
        # le formulaire la rend, et la ligne du plancher de sa pension de
        # vieillesse la dit, sans présomption.
        ("simuler_invalidite_categorie", "/simuler", {
            **BASE, "naissance": "1920-03-15", "debut": "1936-09", "liquidation": "1982-07",
            "interruptions": "1975:1982:invalidite", "invalidite": "1975-01",
            "categorie_invalidite": "3",
        }),
        # Le fonctionnaire radié des cadres pour invalidité : sa pension à la
        # radiation, à tout âge, et la page dit pourquoi à cette date.
        ("simuler_radiation_invalidite", "/simuler", {
            **BASE, "statut": "fonctionnaire_territorial_hospitalier", "naissance": "1985",
            "debut": "2012-09", "radiation_invalidite": "2019-09", "taux_invalidite": "80",
            "metier2_debut": "2019-09", "metier2_statut": "sans_activite",
        }),
        # LA LIMITE D'ÂGE (droit/limite_age.py, action 151) : le policier saisi
        # parti à soixante-dix ans est radié des cadres à soixante-sept, ses
        # deux prolongations présumées ; le contractuel saisi parti à
        # soixante-quinze voit son contrat prendre fin à soixante-dix.
        ("simuler_limite_d_age_policier", "/simuler", {
            **BASE, "statut": "policier", "liquidation": "70",
        }),
        ("simuler_limite_d_age_contractuel", "/simuler", {
            **BASE, "statut": "contractuel_public", "liquidation": "75",
        }),
        # Le salarié handicapé parti à cinquante-cinq ans (droit/invalidite.py) :
        # son formulaire, figé entier, montre le dépliant ouvert et l'incapacité
        # datée ; la page, sa pension au taux plein, majorée.
        ("simuler_handicap", "/simuler", {
            **BASE, "naissance": "1973-06-01", "debut": "2000-04", "liquidation": "2028-06",
            "handicap": "1995-01",
        }),
        # LES CARRIÈRES HORS DE FRANCE (droit/etranger.py) : vingt-cinq ans en
        # Espagne comptent pour le taux, jamais pour la durée qui proratise, et
        # la page dit laquelle des deux pensions l'accord sert, et que l'ASPA
        # ne se sert pas à qui réside en Espagne ; son formulaire, figé entier,
        # montre le bloc rempli, une pension espagnole comprise. L'agent de
        # l'État, dont aucun accord ne fait compter les années marocaines.
        ("simuler_carriere_hors_de_france", "/simuler", {
            **BASE, "naissance": "1960-03-15", "debut": "2003-01", "liquidation": "2024-04",
            "unite_revenu": "moyen", "salaire": "0.45", "etranger1_pays": "ES",
            "etranger1_debut": "1978-01", "etranger1_fin": "2003-01", "residence": "ES",
            "pension_etrangere1_pays": "ES", "pension_etrangere1": "600",
            "pension_etrangere1_debut": "2027-04",
        }),
        # LES PÉRIODES ASSIMILÉES (droit/compter.py) : un an de TUC et un
        # apprentissage ; son formulaire, figé entier, montre le bloc rempli.
        ("simuler_periodes_assimilees", "/simuler", {
            **BASE, "naissance": "1966-04-10", "debut": "1983-09", "liquidation": "2030-05",
            "apprentissage": "1", "metier2_debut": "1985-09",
            "metier2_statut": "salarie_prive_non_cadre", "metier2_salaire": "1.0",
            "assimilee1_motif": "stage_d_insertion", "assimilee1_dispositif": "tuc",
            "assimilee1_debut": "1985-10-01", "assimilee1_fin": "1986-10-01",
        }),
        ("simuler_hors_de_france_sans_accord", "/simuler", {
            **BASE, "naissance": "1962-03-15", "statut": "fonctionnaire_etat",
            "debut": "1990-09", "liquidation": "2026-04", "etranger1_pays": "MA",
            "etranger1_debut": "1980-01", "etranger1_fin": "1990-09",
        }),
        # La retraite progressive, ouverte puis refusée faute d'âge.
        ("simuler_retraite_progressive", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1965", "debut": "20", "liquidation": "64",
            "progressive": "2025-11", "quotite": "60",
        }),
        ("simuler_retraite_progressive_fermee", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1965", "debut": "20", "liquidation": "64",
            "progressive": "2023-05", "quotite": "60",
        }),
        # Le cumul emploi-retraite : le retour chez le dernier employeur, dont la
        # pension n'est pas due six mois puis réduite du dépassement ; le
        # fonctionnaire contractuel, dont L. 85 déduit l'excédent.
        ("simuler_cumul_emploi_retraite", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1960", "debut": "26", "liquidation": "62.25",
            "emploi_retraite": "2022-08", "emploi_retraite_fin": "2023-08",
            "emploi_retraite_employeur": "dernier",
        }),
        ("simuler_cumul_fonctionnaire", "/simuler", {
            **BASE, "naissance": "1962", "statut": "fonctionnaire_etat", "debut": "24",
            "liquidation": "62.5", "emploi_retraite": "2025-02",
            "emploi_retraite_fin": "2026-08", "emploi_retraite_statut": "contractuel_public",
        }),
        # La nouvelle pension et la seconde retraite de l'Agirc-Arrco, en cumul
        # intégral depuis 2023.
        ("simuler_seconde_pension", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1960", "debut": "20", "liquidation": "62.25",
            "unite_revenu": "moyen", "salaire": "1", "emploi_retraite": "2023-02",
            "emploi_retraite_fin": "2025-02", "emploi_retraite_salaire": "0.5",
        }),
        # La fonctionnaire partie en 2011, salariée ensuite : son activité ouvre
        # le régime général et l'Arrco, qui la servent à sa fin.
        ("simuler_regimes_nouveaux", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1951", "statut": "fonctionnaire_etat",
            "debut": "26", "liquidation": "60.5", "emploi_retraite": "2012-02",
            "emploi_retraite_fin": "2016-08", "emploi_retraite_statut": "salarie_prive_non_cadre",
        }),
        # La date de chaque pension, dite : la fonctionnaire venue du privé
        # demande son régime général à soixante-sept ans, et sa pension de
        # fonctionnaire avant son départ, que le modèle sert au départ.
        ("simuler_demande_de_pension", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1960-05-10", "debut": "1985-09",
            "liquidation": "2022-06", "metier2_debut": "1998-09",
            "metier2_statut": "fonctionnaire_etat",
            "demande_regime_general": "2027-06", "demande_fonction_publique_etat": "2020-06",
        }),
        ("simuler_departs_echelonnes_a_venir", "/simuler", {
            **BASE, "sexe": "F", "naissance": "1975", "debut": "20", "liquidation": "59",
            "metier2_debut": "30",
            "metier2_statut": "fonctionnaire_territorial_hospitalier_actif",
        }),
        # Le quatrième profil de fiche de paie — celui d'un agent public non
        # titulaire, qui relève du régime général et de l'Ircantec. Les trois
        # autres sont déjà couverts : le salarié du privé par `simuler_calcul`,
        # le fonctionnaire par `simuler_rafp`, l'indépendant par
        # `simuler_notionnel_plus_genereux`. Sans ce cas, le portage du bloc
        # « Et pendant que vous cotisez » n'était comparé que sur trois d'entre
        # eux, et c'est le genre de trou qui se voit six mois plus tard.
        ("simuler_agent_non_titulaire", "/simuler", {
            **BASE, "statut": "contractuel_public",
        }),
        ("simuler_indexation_prix", "/simuler", {**BASE, "indexation": "prix"}),
        ("simuler_conversion_acquis", "/simuler", {
            **BASE, "conversion_acquis": "liquidation",
        }),
        # Carrière entièrement interrompue : capital notionnel nul, donc aucune
        # cascade à afficher — et surtout aucune division par zéro.
        ("simuler_carriere_vide", "/simuler", {
            **BASE, "interruptions": "1996:2038:chomage_indemnise",
        }),
        # La saisie PAR LA PENSION, et les trois refus qu'elle peut rendre.
        # L'inversion est une dichotomie de dix-huit coupes : c'est la seule
        # boucle du site dont le résultat dépend de l'ordre des opérations
        # flottantes, et ces quatre témoins sont ce qui garantit que les deux
        # moteurs la parcourent pas pour pas.
        # Le chemin réel : on se déclare retraité, et la saisie suit. Les
        # dates de BASE étant celles d'un actif, ce témoin fige aussi la phrase
        # du désaccord — le premier clic de qui vient pour sa pension.
        ("simuler_par_pension", "/simuler", {
            **BASE, "situation": "retraite", "pension": "1500",
        }),
        # Une situation de retraité COHÉRENTE avec ses dates : aucune phrase de
        # désaccord, et la date de départ dit « effectif » et non « souhaité ».
        ("simuler_retraite_coherent", "/simuler", {
            **BASE, "situation": "retraite", "pension": "1500",
            "naissance": "1955", "debut": "20", "liquidation": "62",
        }),
        # Et le retraité qui préfère donner ce qu'il gagnait : l'échappatoire.
        ("simuler_retraite_par_revenu", "/simuler", {
            **BASE, "situation": "retraite", "saisie_par": "revenu",
            "naissance": "1955", "debut": "20", "liquidation": "62",
        }),
        # La pension saisie dans l'autre mode que le défaut : nette, depuis
        # que le brut l'est (4 octobre 2026).
        ("simuler_par_pension_nette", "/simuler", {
            **BASE, "saisie_par": "pension", "pension": "2400",
            "montants": "net",
        }),
        # Au-dessus de ce que le statut peut acquérir : le plafond de tranche.
        ("simuler_pension_trop_haute", "/simuler", {
            **BASE, "saisie_par": "pension", "pension": "9000",
        }),
        # Au-dessous du minimum contributif et de l'ASPA : le plancher.
        ("simuler_pension_trop_basse", "/simuler", {
            **BASE, "saisie_par": "pension", "pension": "1",
        }),
        ("simuler_saisie_refusee", "/simuler", {**BASE, "liquidation": "12"}),
        # Un refus alors qu'on saisissait en multiples : le formulaire repart de
        # ses valeurs par défaut, mais dans l'unité où l'on travaillait.
        ("simuler_saisie_refusee_en_multiples", "/simuler", {
            **BASE, "liquidation": "12", "unite_revenu": "moyen", "salaire": "1.2",
        }),
        # Bornes que seul le formulaire opposait autrefois : une adresse forgée
        # à la main les franchissait, et la page affichait sans broncher des
        # pensions à soixante chiffres. Les trois cas figent, côté Python
        # comme côté JavaScript, le refus qui les arrête.
        ("simuler_euros_hors_bornes", "/simuler", {**BASE, "euros": "9999"}),
        ("simuler_bascule_hors_bornes", "/simuler", {**BASE, "bascule": "1900"}),
        ("simuler_enfants_hors_bornes", "/simuler", {**BASE, "enfants": "999"}),
        # Ni la bascule ni l'année des euros ne valent leur défaut : c'est le
        # cas qui débusque un texte citant une année écrite en dur — le chapeau
        # annonçait « à compter de 2026 » quand le scénario 3 partait de 2035.
        # Le scénario 2 AU-DESSUS du scénario 1 : la trajectoire annonçait
        # « l'écart se creuse » en affichant un montant négatif.
        ("simuler_notionnel_plus_genereux", "/simuler", {
            **BASE, "statut": "profession_liberale", "liquidation": "70",
            "salaire": "4", "unite_revenu": "moyen",
        }),
        # Liquidation en cours d'année : la trajectoire ne doit rien tracer
        # avant le départ, quand elle partait de l'âge entier précédent.
        ("simuler_depart_en_cours_d_annee", "/simuler", {
            **BASE, "liquidation_mois": "6",
        }),
        ("simuler_annees_deplacees", "/simuler", {
            **BASE, "bascule": "2035", "euros": "2000",
        }),
        # Départ dans l'année de référence : les deux unités se confondent et
        # chaque scénario n'affiche qu'un chiffre. C'est la branche que les
        # textes d'unité doivent traiter à part.
        ("simuler_depart_annee_reference", "/simuler", {
            **BASE, "naissance": "1962", "liquidation": "64", "euros": "2026",
        }),
        # Une carrière en trois métiers : le formulaire porte alors trois lignes
        # remplies et une quatrième vide, et la page récapitule le parcours.
        ("simuler_plusieurs_metiers", "/simuler", {
            **BASE, "naissance": "1968", "liquidation": "64",
            "metier2_debut": "34", "metier2_statut": "contractuel_public",
            "metier2_salaire": "0.8",
            "metier3_debut": "47", "metier3_statut": "artisan",
            "metier3_salaire": "1.5",
        }),
        # Une ligne qui n'est pas un métier : la légende la nomme « période,
        # sans emploi », le champ de revenu disparaît, et le résumé dit à quel
        # âge l'activité s'arrête.
        ("simuler_periode_sans_emploi", "/simuler", {
            **BASE, "naissance": "1962-03-15", "debut": "1984-09",
            "liquidation": "2026-07", "metier2_debut": "2019-04",
            "metier2_statut": "chomage_indemnise",
        }),
        # Le même départ, mais au travail jusqu'au bout : le pilier reçoit un
        # seul versement, l'année de la bascule, et n'a pas un an pour
        # rapporter. Sans emploi, il ne recevait rien — la page le dit. Née
        # en 1961 et partie à 65 ans passés : l'âge légal de la proposition ne
        # reporte pas ce départ.
        ("simuler_depart_l_annee_de_la_bascule", "/simuler", {
            **BASE, "naissance": "1961-03-15", "debut": "1984-09",
            "liquidation": "2026-07",
        }),
        # Une activité AJOUTÉE à celle en cours : la légende dit « en plus »,
        # sa date de fin est remplie, et le résumé dit les deux activités côte
        # à côte au lieu de l'une après l'autre.
        ("simuler_cumul", "/simuler", {
            **BASE, "naissance": "1968", "liquidation": "64",
            "metier2_debut": "36", "metier2_statut": "medecin_liberal",
            "metier2_salaire": "0.6", "metier2_cumul": "oui", "metier2_fin": "58",
        }),
        # Une date de fin sans que l'activité se déclare ajoutée : rien n'est
        # deviné, la saisie est refusée.
        ("simuler_cumul_non_declare", "/simuler", {
            **BASE, "metier2_debut": "40", "metier2_statut": "artisan",
            "metier2_salaire": "1", "metier2_fin": "50",
        }),
        # Une ligne de métier laissée à moitié remplie : la page doit le dire,
        # et dire ce qui manque.
        ("simuler_metier_incomplet", "/simuler", {**BASE, "metier2_debut": "40"}),
        # Une carrière LUE sur un relevé : le dépliant s'ouvre, la zone de
        # saisie porte les lignes, et le récapitulatif dit que les métiers du
        # formulaire n'ont pas servi.
        ("simuler_releve", "/simuler", {
            **BASE, "releve": lignes_releve(1998, 2038,
                                            "salarie_prive_non_cadre", 14000),
        }),
        # Un relevé refusé : la phrase cite la ligne fautive, et le formulaire
        # doit repartir sans elle.
        ("simuler_releve_refuse", "/simuler", {
            **BASE, "releve": "2005:salarie_prive_non_cadre:24000:9",
        }),
        # Quatre blocs de la page de résultats qu'aucun témoin n'atteignait —
        # le portage y était comparé par le seul tirage au hasard, qui ne dit
        # pas en diff ce qu'un changement déplace. Le tableau des indexations
        # ne paraît que sur la règle par défaut, la rente RAFP que pour un
        # fonctionnaire à primes, le minimum contributif que sous son plafond,
        # et l'avertissement d'ouverture que sur un départ que le droit refuse.
        ("simuler_indexation_par_defaut", "/simuler", {**BASE, "indexation": "masse_salariale"}),
        ("simuler_rafp", "/simuler", {
            **BASE, "statut": "fonctionnaire_etat", "primes": "0.2",
        }),
        # Le même fonctionnaire, le taux de l'État porté entier : l'origine de
        # la part patronale redevient la contribution appelée, et le
        # paragraphe qui l'accompagne dit à quelle question ce taux répond.
        # La page précédente, aux réglages par défaut, dit l'inverse.
        ("simuler_contribution_etat_entiere", "/simuler", {
            **BASE, "statut": "fonctionnaire_etat", "primes": "0.2",
            "contribution_etat": "entiere",
        }),
        ("simuler_minimum_contributif", "/simuler", {
            **BASE, "salaire": "0.35", "debut": "20", "liquidation": "67",
        }),
        ("simuler_liquidation_non_ouverte", "/simuler", {
            **BASE, "liquidation": "55", "debut": "30",
        }),
        # Le système 1 au format de « Mon estimation retraite », un total
        # recopié à deux des âges : la colonne de l'écart, et ses deux signes.
        ("simuler_estimation_recopiee", "/simuler", {
            **BASE, "estimation_legal": "2500", "estimation_automatique": "3100",
        }),
        # Le revenu fiscal dit, qui remplace la présomption et fixe la tranche
        # de CSG (action 138, étape 2), en net.
        ("simuler_revenu_fiscal_dit", "/simuler", {
            **BASE, "montants": "net", "revenu_fiscal": "40000",
        }),
        # Hors de France, sous les règlements européens : la cotisation maladie
        # des non-résidents, au lieu de la CSG (action 138, étape 2).
        ("simuler_non_resident", "/simuler", {
            **BASE, "montants": "net", "residence": "ES",
        }),
        # En Nouvelle-Calédonie, le complément de retraite de solidarité au lieu de
        # l'ASPA : la note qui le dit, le nom du minimum dans les montants et par année.
        ("simuler_nouvelle_caledonie", "/simuler", {
            "naissance": "1959-01-01", "sexe": "F", "debut": "1994-01",
            "liquidation": "2026-01", "unite_revenu": "moyen", "salaire": "0.2",
            "statut": "salarie_nouvelle_caledonie", "montants": "net",
        }),
        # Le salaire saisi en euros : le formulaire change de libellé et donne
        # l'échelle chiffrée, au lieu du multiple que personne ne connaît.
        ("simuler_revenu_en_euros", "/simuler", {
            **BASE, "unite_revenu": "euros_mois", "salaire": "2500",
        }),
        # Un salaire qui, converti, sort des bornes du modèle : le refus doit
        # redire ces bornes en euros, pas en multiples du salaire moyen.
        ("simuler_revenu_hors_bornes", "/simuler", {
            **BASE, "unite_revenu": "euros_mois", "salaire": "200",
        }),
        # L'autre unité : libellés, aide et lien de bascule changent tous les
        # trois, et le lien doit porter les montants déjà convertis.
        ("simuler_revenu_en_multiples", "/simuler", {
            **BASE, "unite_revenu": "moyen", "salaire": "1.2",
        }),
        # La bascule avec plusieurs métiers : le lien convertit chacun d'eux,
        # et c'est le seul endroit du site qui écrive une adresse complète.
        ("simuler_bascule_plusieurs_metiers", "/simuler", {
            **BASE, "unite_revenu": "euros_mois", "salaire": "2900",
            "metier2_debut": "40", "metier2_statut": "artisan",
            "metier2_salaire": "4200",
        }),
        # L'hypothèse d'espérance de vie haute de l'INSEE : le réglage écrit
        # dans l'adresse, la courbe de survie tirée de ses quotients, et ce
        # que les trois hypothèses font du système 2 (action 138, étape 7).
        ("simuler_esperance_vie_haute", "/simuler", {**BASE, "esperance_vie": "haute"}),
        ("programme", "/", {}),
        # La page « Cumul versé » n'est plus : son adresse rend les résultats
        # du simulateur, que les témoins ci-dessus couvrent, et
        # `ANCIENNES_ROUTES` le tient. Même chose pour « Sources », plus bas.
        ("cas_types", "/cas-types", {}),
        ("cout", "/cout", {}),
        ("avantages", "/avantages", {}),
        # Les trois pages agrégées n'ont plus de témoin sous d'autres règles
        # depuis le 10 octobre 2026 : elles ne montrent que la référence, et
        # une adresse réglée les rend à l'identique, sous un encadré
        # (`test_une_adresse_reglee_rend_la_reference_sous_un_encadre`).
        # Une adresse qui ne porte QUE des réglages : le formulaire s'affiche
        # réglé, et aucun résultat n'est calculé — c'est ce qui permet aux
        # liens du site d'emporter les réglages jusqu'au simulateur sans y
        # déclencher le calcul d'une carrière que personne n'a saisie.
        ("simuler_regles_seules", "/simuler", REGLES_AUTRES),
        # La cascade posée sur l'horizon : le seul témoin qui emprunte l'autre
        # branche du sélecteur d'année, celle où le PIB n'est plus publié mais
        # projeté, où la cotisation unique pèse enfin, et où les reprises sur
        # successions ont une marche.
        ("cout_cascade_horizon", "/cout", {"cascade": "2070"}),
        # Les schémas des flux sur l'horizon, la cascade ailleurs : le seul
        # témoin où les successions paient une vraie part de la garantie, et
        # où chacun des deux sélecteurs doit garder dans ses liens l'année que
        # l'autre a posée.
        ("cout_flux_horizon", "/cout", {"flux": "2070", "cascade": "2040"}),
        # Et une année refusée : elle doit retomber sur l'année mesurée plutôt
        # que lever quoi que ce soit. Celle des schémas retombe sur la
        # bascule : 2025 est une année de la cascade, pas des schémas, qui ne
        # dessinent pas une caisse qui n'existe pas.
        ("cout_cascade_hors_liste", "/cout", {"cascade": "1999", "flux": "2025"}),
        # Le solveur inverse (action 138, étape 10) : le tableau des leviers
        # vise un déficit d'un point de PIB au lieu de l'équilibre, et la
        # phrase du COR, qui ne chiffre que l'équilibre, y cède la place.
        ("cout_solde_vise", "/cout", {"solde": "-1"}),
        ("methode", "/methode", {}),
        ("risque", "/risque", {}),
        ("partager", "/partager", {}),
        ("saviez_vous", "/saviez-vous", {}),
        ("regimes", "/regimes", {}),
    ]
    inconnues = FORMULAIRE_ENTIER - {nom for nom, _, _ in demandes}
    assert not inconnues, f"FORMULAIRE_ENTIER nomme des pages sans témoin : {inconnues}"
    pages = {}
    for nom, chemin, parametres in demandes:
        titre, corps = rendre(chemin, parametres)
        corps = sans_bloc_json(corps)
        retire = corps if nom in FORMULAIRE_ENTIER else sans_formulaire(corps)
        # Le HTML en morceaux, que ses lecteurs recousent : une page tenait sur
        # des lignes de centaines de milliers de caractères, et son diff aussi.
        pages[nom] = {"chemin": chemin, "parametres": parametres, "titre": titre,
                      "corps": html_en_morceaux(retire)}
        if retire != corps:
            pages[nom]["formulaire_retire"] = True
    return pages


def servis(figes: dict[str, dict]) -> dict[str, dict]:
    """Chaque cas du témoin des servis, servi de nouveau par le portage
    (:func:`pont.scenario_actuel`) : sa clé, sa requête, et ce qui en est
    servi, ou le motif de son refus (action 161, étape 8b)."""
    cas = [{**entree["cas"], "cle": empreinte} for empreinte, entree in figes.items()]
    servis_, refus = pont.scenario_actuel(cas) if cas else ({}, {})
    return {empreinte: {"cle": entree["cle"], "cas": entree["cas"],
                        **({"refus": refus[empreinte]} if empreinte in refus
                           else {"servi": json.loads(json.dumps(servis_[empreinte]))})}
            for empreinte, entree in figes.items()}


def sorties(figes: dict[str, dict]) -> dict[str, dict]:
    """Chaque entrée du témoin des sorties, son script relancé
    (``outils_sorties.refaire``, action 161, étape 8c)."""
    sys.path.insert(0, str(RACINE / "tests"))
    from outils_sorties import refaire

    return refaire(figes)


#: Pytest sur tous les cœurs : des tests visés un à un tourneraient sinon en
#: série (``retraite_notionnelle/pytest_parallele.py``). Relancés pour figer,
#: et non pour juger, ces tests gardent leurs assertions telles qu'écrites :
#: pytest les récrirait à la lecture, ce qui la double.
PYTEST_REPARTI = (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                  "--assert=plain", "-n", "auto", "--dist", "worksteal")


def relances(temoins=(VALEURS, DROIT), lancer=subprocess.run) -> dict[Path, dict]:
    """Les témoins que des tests refont, refaits à neuf d'un seul lancement :
    celui des valeurs par chaque test qui en fige une
    (``outils_valeurs.tests_qui_figent``), sous ``FIGER_VALEURS=1``, sur un
    témoin vide, à part (action 161, étape 8d) ; celui du droit par chaque
    test qui l'appelle (``outils_pont.tests_qui_appellent_le_droit``),
    ``FIGER_DROIT`` nommant le fichier où leurs demandes s'écrivent, à part
    (étape 8e). Un test qui échoue avant de figer laisse sa valeur, ou sa
    demande, absente : la suite le dit."""
    sys.path.insert(0, str(RACINE / "tests"))
    from outils_pont import tests_qui_appellent_le_droit
    from outils_valeurs import tests_qui_figent

    refaits, tests, figer = {}, [], {}
    with tempfile.TemporaryDirectory() as dossier:
        valeurs, demandes = Path(dossier) / "valeurs.json", Path(dossier) / "demandes.jsonl"
        if VALEURS in temoins:
            valeurs.write_text("{}\n", encoding="utf-8")
            tests += tests_qui_figent()
            figer |= {"FIGER_VALEURS": "1", "TEMOIN_DES_VALEURS": str(valeurs)}
        if DROIT in temoins:
            demandes.touch()
            tests += tests_qui_appellent_le_droit()
            figer |= {"FIGER_DROIT": str(demandes)}
        lancer([*PYTEST_REPARTI, *(f"tests/{test}" for test in tests)],
               cwd=RACINE, check=False, capture_output=True, env={**os.environ, **figer})
        if VALEURS in temoins:
            refaits[VALEURS] = json.loads(valeurs.read_text(encoding="utf-8"))
        if DROIT in temoins:
            refaits[DROIT] = dict(json.loads(ligne) for ligne in
                                  demandes.read_text(encoding="utf-8").splitlines())
    return refaits


def construire(seulement_les_servis: bool = False,
               seulement_les_sorties: bool = False,
               seulement_les_valeurs: bool = False,
               seulement_le_droit: bool = False) -> dict[Path, bytes]:
    fichiers = {}
    seul = (seulement_les_servis or seulement_les_sorties or seulement_les_valeurs
            or seulement_le_droit)

    def figes(temoin: Path) -> dict[str, dict]:
        return json.loads(temoin.read_text(encoding="utf-8")) if temoin.exists() else {}

    # Quatre témoins ont leurs processus à eux — des tests et des scripts
    # relancés, le site — et partent d'abord, tous à la fois. Les deux autres se
    # demandent au pont, un seul processus, et se font ici, l'un après l'autre
    # (geste 5 du diagnostic du 2 décembre ; action 135).
    a_relancer = [temoin for temoin, demande in ((VALEURS, seulement_les_valeurs),
                                                 (DROIT, seulement_le_droit))
                  if demande or not seul]
    with ThreadPoolExecutor(max_workers=3) as fils:
        a_part = {}
        relancees = fils.submit(relances, a_relancer) if a_relancer else None
        if seulement_les_sorties or not seul:
            a_part[SORTIES] = fils.submit(sorties, figes(SORTIES))
        if not seul:
            a_part[PAGES] = fils.submit(_pages)
        if seulement_les_servis or not seul:
            fichiers[SERVIS] = servis(figes(SERVIS))
        if not seul:
            fichiers[SIMULATIONS] = _simulations()
        for chemin, futur in a_part.items():
            fichiers[chemin] = futur.result()
        if relancees is not None:
            fichiers |= relancees.result()
    return {
        chemin: (json.dumps(contenu, ensure_ascii=False, sort_keys=True, indent=1) + "\n")
        .encode("utf-8")
        for chemin, contenu in fichiers.items()
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--verifier", action="store_true",
        help="ne rien écrire ; échouer si les témoins versionnés sont périmés",
    )
    analyseur.add_argument(
        "--servis", action="store_true",
        help="ne refaire que le témoin des servis, en quelques secondes",
    )
    analyseur.add_argument(
        "--sorties", action="store_true",
        help="ne refaire que le témoin des sorties",
    )
    analyseur.add_argument(
        "--valeurs", action="store_true",
        help="ne refaire que le témoin des valeurs, en relançant les tests qui en figent",
    )
    analyseur.add_argument(
        "--droit", action="store_true",
        help="ne refaire que le témoin du droit, en relançant les tests qui l'appellent",
    )
    arguments = analyseur.parse_args(argv)

    attendus = construire(seulement_les_servis=arguments.servis,
                          seulement_les_sorties=arguments.sorties,
                          seulement_les_valeurs=arguments.valeurs,
                          seulement_le_droit=arguments.droit)

    if arguments.verifier:
        for chemin, contenu in attendus.items():
            if not chemin.exists() or chemin.read_bytes() != contenu:
                print(f"{chemin.relative_to(RACINE)} est périmé — lancer "
                      "python scripts/construire_temoins.py", file=sys.stderr)
                return 1
        print("témoins à jour")
        return 0

    DOSSIER.mkdir(parents=True, exist_ok=True)
    for chemin, contenu in attendus.items():
        chemin.write_bytes(contenu)
        print(f"{chemin.relative_to(RACINE)} : {len(contenu) / 1024:.0f} Ko")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
