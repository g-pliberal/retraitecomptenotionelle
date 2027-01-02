#!/usr/bin/env python3
"""Fabrique ce que le site charge : ``moteur/donnees.json``, le paquet de données.

Et trois tables, dans ``data/derive/`` : deux que le modèle Python relit comme
des données, ``equilibre.json``, le bilan figé, et
``calibrations_mortalite.json``, les lois de mortalité calibrées ; et
``agregats.json``, ce que les pages qui agrègent lisent du modèle.

Le site s'exécute en JavaScript ; les données, elles, restent écrites en YAML et
en CSV dans ``data/``, où elles sont lisibles, commentées et recontrôlées contre
leurs sources. Ce script fait le pont : il charge les données **par les
chargeurs Python du modèle** — donc avec exactement les mêmes conversions,
valeurs par défaut et niveaux de fiabilité — et les écrit en un seul fichier
JSON que le navigateur récupère en une requête.

Faire passer les données par le modèle Python plutôt que de relire les fichiers
à la main est délibéré : la normalisation (champs absents, ``None``, familles de
régimes, niveaux de fiabilité) n'existe qu'à un seul endroit, et le paquet ne
peut pas diverger de ce que calcule la référence.

La feuille de style, elle, ne se fabrique plus : ``moteur/style.css`` est sa
source, écrite une fois, comme tout le texte du site depuis la phase 8. Ce script
l'extrayait du rendu Python, ``web/gabarit.py``, que la phase a retiré.

    python scripts/construire_donnees.py            # reconstruit les fichiers
    python scripts/construire_donnees.py --verifier # échoue s'ils sont périmés

Ils sont versionnés dans le dépôt, pour que le site n'ait aucune étape de
construction : ouvrir l'adresse suffit. Il faut donc les reconstruire après toute
modification des données — le test ``test_le_paquet_est_a_jour`` y veille.
"""

from __future__ import annotations

import argparse
import functools
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.donnees.affiliations import Affiliations  # noqa: E402
from retraite_notionnelle.donnees import caisses_du_site  # noqa: E402
from retraite_notionnelle.donnees.caracteristiques import CaracteristiquesRetraites  # noqa: E402
from retraite_notionnelle.donnees.credits_ministeres import CreditsMinisteres  # noqa: E402
from retraite_notionnelle.donnees.assiette import POSTES_ASSIETTE  # noqa: E402
from retraite_notionnelle.donnees.chargement import (  # noqa: E402
    Fiabilite,
    SerieAnnuelle,
    ValeurAnnuelle,
    charger_accords_internationaux,
    charger_serie_annuelle,
    charger_yaml,
    compter_institutions,
    journal_certification,
)
from retraite_notionnelle.donnees.depenses import CATEGORIES_DROITS, SYSTEMES  # noqa: E402
from retraite_notionnelle.donnees.macro import (  # noqa: E402
    DEPARTEMENTS_D_OUTRE_MER, charger_plafond_de_mayotte, charger_plafond_de_polynesie,
    lire_smic_releve, lire_smic_releves)
from retraite_notionnelle.donnees.equilibre import (  # noqa: E402
    POSTES,
    POSTES_TRANSFERTS,
    ComptesRetraite,
    variantes_disponibles,
)
from retraite_notionnelle.donnees.distribution import (  # noqa: E402
    DistributionPensions,
)
from retraite_notionnelle.donnees.patrimoine import PatrimoineMenages  # noqa: E402
from retraite_notionnelle.donnees.transition import (  # noqa: E402
    transition_des_pensions_en_cours,
)
from retraite_notionnelle.donnees.vie_en_couple import VieEnCouple  # noqa: E402
from retraite_notionnelle.avantages import charger_avantages  # noqa: E402
from retraite_notionnelle.donnees.cotisants import EffectifsCotisants  # noqa: E402
from retraite_notionnelle.donnees.effectifs import EffectifsRetraites  # noqa: E402
from retraite_notionnelle.donnees.frais import FraisEpargneRetraite  # noqa: E402
from retraite_notionnelle.donnees.mortalite import (  # noqa: E402
    QUOTIENTS_PROJETES,
    DonneesMortalite,
    serialiser_calibrations,
)
from retraite_notionnelle.noyau import univers as univers_de_droit  # noqa: E402
from retraite_notionnelle.donnees import (  # noqa: E402
    cotisations_de_tiers, droits_contrefactuels, forfaits_verses, taux_verses)
from retraite_notionnelle.noyau import vocabulaire  # noqa: E402
from retraite_notionnelle.lignes import json_en_lignes  # noqa: E402
from retraite_notionnelle.remuneration import charger_prelevements  # noqa: E402
from retraite_notionnelle.restitution import POSTES_REMUNERATION  # noqa: E402
from retraite_notionnelle.donnees.population import (  # noqa: E402
    AGE_MINIMAL, CarrieresIncompletes, Population)
from retraite_notionnelle.donnees.taux import CourbeTauxSansRisque  # noqa: E402
from retraite_notionnelle.donnees.regimes import (  # noqa: E402
    CatalogueRegimes,
    charger_gestionnaires,
    charger_inventaire,
    charger_taux_moyens,
)
from retraite_notionnelle.noyau.calcul_notionnel import calcul_notionnel  # noqa: E402
from retraite_notionnelle.donnees.tables_du_droit import (  # noqa: E402
    AgesJouissanceMilitaire,
    AgesSurcoteRegimes,
    AgesSurcoteRegimesSpeciaux,
    AnneesRevenuAnnuelMoyenIndependants,
    AnneesSalaireReference,
    CarriereLongue,
    charger_ages,
    CarrieresHorsDeFrance,
    FichesDatees,
    CoefficientsMinoration,
    DureesProratisation,
    DureesServicesActifs,
    Invalidites,
    MajorationsPourEnfants,
    Rendements,
    Reversions,
    ServicesOuvrantPension,
    SurcoteParentale,
    ValeursPoint,
)

DONNEES = RACINE / "data"
PAQUET = RACINE / "moteur" / "donnees.json"
#: Le bilan des quatre systèmes, figé sous les réglages de référence. Versionné
#: dans ``data/`` parce que le modèle Python le relit comme une donnée — voir
#: ``donnees/bilan.py`` —, et embarqué tel quel dans le paquet du navigateur.
EQUILIBRE = DONNEES / "derive" / "equilibre.json"
#: Ce que les trois pages qui agrègent lisent du modèle, fabriqué sous les
#: réglages de référence : elles ne calculent plus chez le lecteur depuis le
#: 11 octobre 2026 (action 150). ``moteur/js/agregats.js`` la relit, et le
#: paquet l'embarque telle quelle.
AGREGATS = DONNEES / "derive" / "agregats.json"
#: Les lois de mortalité calibrées, avec l'empreinte de leurs entrées. Écrites
#: ici et nulle part ailleurs : le test de fraîcheur du paquet les vérifie, et
#: une loi calée sur des cibles qui ont changé ne peut plus survivre en silence.
CALIBRATIONS = DONNEES / "derive" / "calibrations_mortalite.json"

#: Version du format. À incrémenter si la structure du paquet change, pour
#: qu'un site en cache ne lise pas un paquet qu'il ne comprend pas : le site
#: attend la sienne (``VERSION_PAQUET``, ``moteur/js/contexte.js``), et redemande
#: au serveur un paquet qui n'a pas celle-là, depuis le 11 octobre 2026.
VERSION = 62


def _serie(serie: SerieAnnuelle) -> dict:
    """Série annuelle en trois tableaux parallèles — compact et sans ambiguïté."""
    annees = list(serie.annees())
    return {
        "interpolation": serie.interpolation,
        "annees": annees,
        "valeurs": [serie.brut(a).valeur for a in annees],
        "fiabilites": [int(serie.brut(a).fiabilite) for a in annees],
    }


def _series() -> dict:
    macro = DONNEES / "reference" / "macro"
    mortalite = DONNEES / "reference" / "mortalite" / "esperances_vie.csv"
    ages = DONNEES / "reference" / "legislation" / "ages_reference.csv"

    series = {
        "inflation": charger_serie_annuelle(
            macro / "ipc_annuel.csv", "variation", nom="inflation"),
        "salaire_moyen": charger_serie_annuelle(
            macro / "salaire_moyen.csv", "variation_nominale", nom="salaire_moyen_nominal"),
        # Le même salaire moyen EN NIVEAU : d'où se cumulent les croissances.
        "salaire_moyen_niveau": charger_serie_annuelle(
            macro / "salaire_moyen_niveau.csv", "salaire_moyen_annuel",
            nom="salaire_moyen_niveau"),
        # Le salaire minimum d'une année entière à temps complet : le revenu du
        # cas type au SMIC (action 147, étape 16).
        "smic_annuel": charger_serie_annuelle(
            macro / "smic_annuel.csv", "smic_annuel", nom="smic_annuel"),
        "masse_salariale": charger_serie_annuelle(
            macro / "masse_salariale.csv", "variation_nominale",
            nom="masse_salariale_nominale"),
        "pib_nominal": charger_serie_annuelle(
            macro / "pib_nominal.csv", "variation_nominale", nom="pib_nominal"),
        # La croissance de l'emploi projetée par le COR, 2026-2070 : elle
        # compose la masse salariale et le PIB au-delà de la dernière
        # observation, sous la trajectoire `cor_2026`.
        "emploi_projete": charger_serie_annuelle(
            macro / "emploi_projete.csv", "croissance_emploi", nom="croissance_emploi"),
        "productivite": charger_serie_annuelle(
            macro / "productivite.csv", "variation_reelle", nom="productivite_reelle"),
        "pass": charger_serie_annuelle(
            macro / "plafond_securite_sociale.csv", "pass_eur", nom="pass"),
        "smic_horaire": charger_serie_annuelle(
            macro / "smic_horaire.csv", "smic_horaire", nom="smic_horaire"),
        "heures_par_trimestre": charger_serie_annuelle(
            DONNEES / "reference" / "legislation" / "validation_trimestres.csv",
            "heures", nom="heures_par_trimestre"),
        # Le salaire qui valide un trimestre de 1946 à 1971 (R. 351-9) : 18 F,
        # puis le trimestre de l'allocation aux vieux travailleurs salariés.
        "salaire_validant_avant_1972": charger_serie_annuelle(
            DONNEES / "reference" / "legislation"
            / "salaire_validant_trimestre_avant_1972.csv",
            "valeur", nom="salaire_validant_avant_1972"),
        # Avant 1946, la retenue des assurances sociales : leur plafond
        # d'assujettissement de 1930 à 1946, et la part de l'assuré dans la
        # double contribution de 1936 à 1945 (R. 351-9).
        "plafond_assujettissement_avant_1947": charger_serie_annuelle(
            DONNEES / "reference" / "legislation"
            / "plafond_assujettissement_avant_1947.csv",
            "valeur", nom="plafond_assujettissement_avant_1947"),
        "taux_retenue_avant_1946": charger_serie_annuelle(
            DONNEES / "reference" / "legislation" / "taux_retenue_avant_1946.csv",
            "valeur", nom="taux_retenue_avant_1946"),
        # La base mensuelle des prestations familiales au 1er octobre, de 2003
        # à 2007 : le forfait du commerçant qui commence, à sa complémentaire
        # jusqu'en 2008 : le plafond de L. 131-6 (D. 635-10), que la caisse
        # fait forfait ; R. 242-16, règle des allocations familiales reprise
        # pour la base par D. 633-6, pose les mêmes multiples (action 177).
        "base_mensuelle_prestations_familiales": charger_serie_annuelle(
            DONNEES / "reference" / "legislation"
            / "base_mensuelle_prestations_familiales.csv",
            "valeur", nom="base_mensuelle_prestations_familiales"),
        # Le même seuil outre-mer, de 1948 à 1995, une série par colonne du
        # barème de la Cnav (R. 753-21, puis le SMIC du département).
        **{f"salaire_validant_outre_mer_{colonne}": charger_serie_annuelle(
               DONNEES / "reference" / "legislation"
               / "salaire_validant_trimestre_outre_mer.csv",
               colonne, nom=f"salaire_validant_outre_mer_{colonne}")
           for colonne in sorted(set(DEPARTEMENTS_D_OUTRE_MER.values()))},
        # Mayotte : le salaire minimum en vigueur à Mayotte au 1er janvier,
        # depuis 2002, et ses heures qui valident un trimestre, 200 puis 150
        # depuis 2017 (décret n° 2003-589, art. 8 ; action 177, étape 3).
        "smig_mayotte": charger_serie_annuelle(
            DONNEES / "reference" / "legislation" / "mayotte_smig_et_plafond.csv",
            "smig_horaire", nom="smig_mayotte"),
        "heures_par_trimestre_mayotte": charger_serie_annuelle(
            DONNEES / "reference" / "legislation" / "validation_trimestres_mayotte.csv",
            "heures", nom="heures_par_trimestre_mayotte"),
        # Le plafond de la caisse de sécurité sociale de Mayotte, depuis 1987,
        # qui borne le salaire annuel moyen de son régime (décret n° 87-175,
        # art. 9 ; décret n° 2003-589, art. 7).
        "plafond_mayotte": charger_plafond_de_mayotte(DONNEES),
        # Le plafond de la tranche A de la Caisse de prévoyance sociale de
        # Polynésie française, depuis 1968, qui borne le salaire de référence
        # de sa pension (fiche cps_polynesie_pension_des_salaries).
        "plafond_polynesie": charger_plafond_de_polynesie(DONNEES),
    }
    for sexe in ("H", "F"):
        for mesure in ("e60", "e65"):
            series[f"{mesure}_{sexe}"] = charger_serie_annuelle(
                mortalite, "valeur", nom=f"{mesure}_{sexe}", interpolation="lineaire",
                filtre={"sexe": sexe, "mesure": mesure},
            )
    # Les âges légaux n'ont pas de colonne de fiabilité : le modèle les qualifie
    # de « haute ». On passe par le même chargeur que lui pour ne pas diverger.
    series["age_taux_plein_legal"] = charger_ages(ages, "age_taux_plein_legal")
    series["age_reference"] = charger_ages(ages, "age_reference")

    return {nom: _serie(serie) for nom, serie in sorted(series.items())}


def _smic_horaire_releve() -> list | None:
    """Le dernier relèvement du SMIC en cours de la dernière année du barème.

    ``[mois, valeur]``, ou ``None`` : le portage en part pour prolonger la série
    comme le modèle, depuis le dernier SMIC en vigueur et non depuis janvier.
    """
    serie = charger_serie_annuelle(
        DONNEES / "reference" / "macro" / "smic_horaire.csv", "smic_horaire",
        nom="smic_horaire")
    releve = lire_smic_releve(DONNEES, serie.derniere_annee)
    return None if releve is None else [releve[0], releve[1]]


def _depenses() -> dict:
    """Dépenses observées : le total, sa ventilation par système, et le PIB.

    Ces séries ne servent à AUCUN calcul de pension : elles ne portent que la
    page « Coût ». Elles passent quand même par le paquet, et par les mêmes
    chargeurs que le reste, pour la même raison que tout le reste — le site ne
    lit jamais data/ directement.
    """
    macro = DONNEES / "reference" / "macro"
    series = {
        "total": charger_serie_annuelle(
            macro / "depenses_retraite.csv", "depenses_meur",
            nom="depenses_retraite"),
        "pib_courant": charger_serie_annuelle(
            macro / "pib_courant.csv", "pib_meur", nom="pib_courant"),
        # La réversion, lue et non modélisée : le modèle décrit une carrière,
        # pas un ménage. Elle voyage avec les dépenses parce qu'elle en est une.
        # Le MODE suit celui de `donnees/depenses.py`, et il le faut : le
        # paquet porte l'interpolation de chaque série, et le navigateur
        # l'applique telle quelle. Deux déclarations du même fichier qui ne
        # s'accorderaient pas feraient dire deux choses aux deux portages sur
        # une année absente — et aucun témoin ne le verrait, le site n'en
        # affichant aucune.
        "droits_derives": charger_serie_annuelle(
            macro / "droits_derives.csv", "masse_meur", nom="droits_derives",
            filtre={"caisse": "tous_regimes"}, interpolation="ponctuelle"),
    }
    # Les postes non contributifs des comptes, sous leur propre clé : ils sont
    # LUS dans le fichier et non écrits ici, pour qu'un poste ajouté aux comptes
    # récupérés voyage sans qu'aucune liste ne le répète.
    from retraite_notionnelle.donnees.depenses import _postes_non_contributifs
    chemin = macro / "prestations_non_contributives.csv"
    prestations = {
        poste: charger_serie_annuelle(
            chemin, "montant_meur", nom=f"prestation_{poste}",
            filtre={"poste": poste})
        for poste in (_postes_non_contributifs(chemin) if chemin.exists() else ())
    }
    for systeme in SYSTEMES:
        series[systeme.code] = charger_serie_annuelle(
            macro / "depenses_retraite_regimes.csv", "depenses_meur",
            nom=f"depenses_{systeme.code}", filtre={"regime": systeme.code})
    # La part de RÉVERSION dans la masse versée, et la ventilation de la DREES
    # qui la contrôle. La première sert au calcul — elle dit quel morceau de la
    # base un rapport de droits directs a le droit de multiplier ; la seconde
    # ne sert qu'à la page, qui montre d'où vient la première.
    series["part_droits_derives"] = charger_serie_annuelle(
        macro / "part_droits_derives.csv", "part", nom="part_droits_derives")
    for categorie in CATEGORIES_DROITS:
        series[f"pensions_{categorie}"] = charger_serie_annuelle(
            macro / "pensions_droits.csv", "montant_meur",
            nom=f"pensions_{categorie}", filtre={"categorie": categorie})
    paquet = {nom: _serie(serie) for nom, serie in sorted(series.items())}
    paquet["prestations"] = {
        poste: _serie(serie) for poste, serie in sorted(prestations.items())
    }
    return paquet


def _comptes_retraite() -> dict:
    """Le compte du système de retraite : dépenses, ressources, structure.

    Ces séries ne servent à AUCUN calcul de pension non plus. Elles portent la
    section « solde » de la page « Coût », et elles passent par le paquet et par
    les mêmes chargeurs que tout le reste : le site ne lit jamais data/
    directement.
    """
    macro = DONNEES / "reference" / "macro"
    comptes = macro / "comptes_retraite.csv"
    series = {
        poste: charger_serie_annuelle(
            comptes, "part_pib", nom=f"comptes_retraite_{poste}",
            filtre={"poste": poste})
        for poste in ("depenses", "ressources")
    }
    # Le MÊME compte sous chaque variante du COR — productivité, chômage —,
    # sur ses seules années projetées. Sans lui, le site lit le scénario de
    # référence quel que soit le scénario demandé : la croissance déplace alors
    # la dépense des systèmes notionnels, qui est calculée, sans déplacer celle
    # du droit en vigueur, qui est empruntée.
    for variante in variantes_disponibles(macro):
        for poste in ("depenses", "ressources"):
            series[f"variante_{variante}_{poste}"] = charger_serie_annuelle(
                macro / "comptes_retraite_variantes.csv", "part_pib",
                nom=f"comptes_variante_{variante}_{poste}",
                filtre={"poste": poste, "variante": variante})
    for poste in POSTES:
        series[poste.code] = charger_serie_annuelle(
            macro / "structure_ressources_retraite.csv", "part",
            nom=f"structure_{poste.code}", filtre={"poste": poste.code})
    # Le taux de prélèvement projeté par le COR, en part des revenus
    # d'activité : ce qui dit que ses ressources reculent en part de PIB parce
    # que le TAUX baisse, et non parce que l'assiette rétrécit. Sans lui, la
    # recette de la proposition perd un demi-point de PIB en 2070.
    series["taux_prelevement"] = charger_serie_annuelle(
        macro / "taux_prelevement_retraite.csv", "taux",
        nom="taux_prelevement_retraite")
    # Les mêmes ressources sous l'autre convention comptable du COR : ce qui
    # permet à la page de dire que sa convention est une hypothèse, et ce
    # qu'elle vaut.
    series["ressources_eec"] = charger_serie_annuelle(
        macro / "ressources_eec_retraite.csv", "part_pib",
        nom="ressources_eec_retraite")
    # Les droits à pension acquis à date : le stock, à côté des flux.
    for regime in ("tous_regimes", "repartition"):
        series[f"engagements_{regime}"] = charger_serie_annuelle(
            macro / "engagements_retraite.csv", "part_pib",
            nom=f"engagements_{regime}", filtre={"regime": regime},
            # Transmis tous les trois ans : deux années sur trois n'ont pas été
            # mesurées. Même mode que `donnees/equilibre.py`.
            interpolation="ponctuelle")
    # Ce que la branche famille et l'assurance chômage versent, en millions
    # d'euros : la ventilation du poste « transferts », lue chez celui qui paie.
    for poste in POSTES_TRANSFERTS:
        series[f"transferts_{poste.code}"] = charger_serie_annuelle(
            macro / "transferts_retraite.csv", "montant_meur",
            nom=f"transferts_{poste.code}", filtre={"poste": poste.code})
    # Les deux impôts du poste « impôts et taxes affectés » qui sont assis sur
    # une rémunération — taxe sur les salaires et forfait social —, en millions
    # d'euros : ce que la proposition SUPPRIME plutôt que de le rendre par la
    # CSG. Voir `restitution.py`.
    for code, _ in POSTES_REMUNERATION:
        series[f"impots_remuneration_{code}"] = charger_serie_annuelle(
            macro / "impots_retraite_remuneration.csv", "montant_meur",
            nom=f"impots_remuneration_{code}", filtre={"poste": code})
    # L'assiette des revenus d'activité, en millions d'euros : ce sur quoi la
    # proposition prélève ses 18 %. Sans elle, un taux affiché ne se convertit
    # pas en recette.
    for code, _ in POSTES_ASSIETTE:
        series[f"assiette_{code}"] = charger_serie_annuelle(
            macro / "assiette_activite.csv", "montant_meur",
            nom=f"assiette_{code}", filtre={"poste": code})
    # La dette de toutes les administrations publiques, en part de PIB : ce
    # que le pays porte déjà, sous quoi la page Coût pose le stock de chaque
    # système. Elle ne sert à aucun calcul.
    series["dette_publique"] = charger_serie_annuelle(
        macro / "dette_publique.csv", "part_pib", nom="dette_publique")
    # Ce qui FAIT la dépense chez le COR — pension moyenne relative, cotisants
    # par retraité, dépense par groupe de régimes —, et les croissances par
    # sous-période : le contrôle que la page oppose à la trajectoire du
    # modèle. Aucun calcul ne les lit.
    decomposition = ComptesRetraite(DONNEES).decomposition
    for (grandeur, groupe), serie in decomposition.series.items():
        series[f"decomposition_{grandeur}_{groupe}"] = serie
    paquet = {nom: _serie(serie) for nom, serie in sorted(series.items())}
    paquet["croissances"] = {
        f"{debut}-{fin}": dict(sorted(taux.items()))
        for (debut, fin), taux in sorted(decomposition.croissances.items())
    }
    # La TVA que l'Agirc-Arrco reçoit, en part de PIB, sur les années que le
    # rapport publie : sous la variante qui la lui garde, le partage la
    # retranche du poste avant de le couper en deux (``restitution.py``). Le PIB
    # qui la rapporte est celui que le coût projette ; le portage n'a qu'à la lire.
    from retraite_notionnelle.restitution import Restitution
    restitution = Restitution(DONNEES, tva_gardee=True)
    if restitution.gardee:
        compensation = restitution.gardee._compensation
        paquet["tva_gardee"] = {
            str(annee): restitution.gardee.part_pib(
                annee, restitution.pib_de_la_trajectoire)
            for annee in range(compensation.premiere_annee,
                               compensation.derniere_annee + 1)
        }
    # La CTA, que la proposition supprime (décision 88), en part de PIB, sur
    # les années que sa série porte : le partage la retranche aussi.
    if restitution.cta:
        serie = restitution.cta.serie
        paquet["cta_supprimee"] = {
            str(annee): restitution.cta.part_pib(annee, restitution.pib_de_la_trajectoire)
            for annee in range(serie.premiere_annee, serie.derniere_annee + 1)
        }
    return paquet


def _tva() -> dict:
    """Les assiettes de la TVA, taux par taux : ce que le scénario 6 en tire.

    Ce que rapporte, en 2025, un point de plus sur chaque taux — brut, et net
    de la TVA que paient les administrations elles-mêmes —, lu dans le
    Trésor-Éco n° 371. Le portage en tire, comme ``donnees/tva.py``, ce que la
    TVA à taux unique de la proposition rapporte de plus que les quatre taux
    d'aujourd'hui. Les lignes gardent l'ordre du fichier : les sommes se font
    dans le même ordre des deux côtés, et tombent donc au bit près.
    """
    from retraite_notionnelle.donnees.chargement import charger_table_csv
    from retraite_notionnelle.donnees.tva import AssietteTva

    chemin = DONNEES / "reference" / "macro" / "assiette_tva.csv"
    brut, fiabilites = charger_table_csv(chemin, ("annee", "taux"), "point_brut_meur")
    net, _ = charger_table_csv(chemin, ("annee", "taux"), "point_net_meur")
    annee = AssietteTva(DONNEES).annee
    return {
        "annee": annee,
        "lignes": [
            {
                "taux": float(taux),
                "point_brut_meur": brut[(millesime, taux)],
                "point_net_meur": net[(millesime, taux)],
                "fiabilite": int(fiabilite),
            }
            for (millesime, taux), fiabilite in zip(brut, fiabilites)
            if int(millesime) == annee
        ],
    }


def _effectifs_retraites() -> dict:
    """Retraités de droit direct par caisse — la pondération des cas types.

    Ces séries ne servent à AUCUNE pension : elles ne portent que les agrégats
    de la page « Coût », où elles disent ce que chaque cas type pèse.
    """
    effectifs = EffectifsRetraites(DONNEES)
    return {
        caisse: _serie(effectifs.serie(caisse)) for caisse in effectifs.caisses()
    }


def _effectifs_cotisants() -> dict:
    """Cotisants par caisse — la pondération des cas types côté recette.

    Les deux versants de la fonction publique d'État sont déjà partagés par le
    chargeur Python, à la clé qu'il documente : le portage n'a pas à connaître
    cette décision, il reçoit les caisses telles que la grille les nomme.
    """
    cotisants = EffectifsCotisants(DONNEES)
    return {
        caisse: _serie(cotisants.serie(caisse)) for caisse in cotisants.caisses()
    }


def _distribution_pensions() -> dict:
    """Distribution des pensions : ce qui chiffre un plancher différentiel.

    Les tranches sont écrites en trois tableaux parallèles, comme les séries :
    la borne inférieure, la borne supérieure — ``null`` pour la tranche ouverte
    du haut — et la part des retraités.
    """
    # Celle des résidents en France, que la garantie sert : la soustraction est
    # faite ici, une fois, et le site lit son résultat avec la part des
    # résidents qui met l'effectif à l'échelle.
    distribution = DistributionPensions(DONNEES, residence="france")
    return {
        "millesime": distribution.millesime,
        "sexe": distribution.sexe,
        "fiabilite": int(distribution.fiabilite),
        "bornes_inferieures": [t.borne_inferieure for t in distribution.tranches],
        "bornes_superieures": [t.borne_superieure for t in distribution.tranches],
        "parts": [t.part for t in distribution.tranches],
        "part_residents": distribution.part_residents,
        "part_femmes_residents": distribution.part_femmes_residents,
    }


def _vie_en_couple() -> dict:
    """Qui vit en couple après 65 ans : ce qui regroupe deux avances sur une
    succession. Les parts sont écrites sous une clé « âge|sexe|mode »."""
    couple = VieEnCouple(DONNEES)
    return {
        "annee": couple.annee,
        "fiabilite": int(couple.fiabilite),
        "age_minimal": couple.age_minimal,
        "age_maximal": couple.age_maximal,
        "parts": {
            f"{age}|{sexe}|{mode}": couple.part(age, sexe, mode)
            for age in range(couple.age_minimal, couple.age_maximal + 1)
            for sexe in ("F", "H")
            for mode in ("couple", "seul")
        },
    }


def _debuts_de_carriere() -> dict:
    """L'âge moyen de la première année de quatre trimestres, par sexe : d'où le
    bilan d'une vie fait commencer chaque génération
    (`Contexte.debutDansLaGeneration`, `contexte.js`). Les années de la série sont
    des générations ; la DREES en mesure une sur deux, l'âge s'interpole entre."""
    import csv

    ages: dict[str, dict[int, ValeurAnnuelle]] = {"F": {}, "H": {}}
    chemin = DONNEES / "reference" / "macro" / "durees_validees_actifs.csv"
    with chemin.open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(l for l in flux if not l.lstrip().startswith("#")):
            if ligne["indicateur"] == "age_premiere_annee_complete" and ligne["sexe"] in ages:
                generation = int(ligne["generation"])
                ages[ligne["sexe"]][generation] = ValeurAnnuelle(
                    generation, float(ligne["valeur"]), Fiabilite.depuis_texte(ligne["fiabilite"]))
    return {sexe: _serie(SerieAnnuelle(valeurs, "debuts_de_carriere", "lineaire"))
            for sexe, valeurs in ages.items()}


def _ages_moyens_de_depart() -> dict:
    """L'âge moyen de départ de chaque génération, que publie le COR : le bilan
    d'une vie le met en regard du départ qu'il calcule
    (`Contexte.ageMoyenDeDepart`, `contexte.js`)."""
    import csv

    chemin = DONNEES / "reference" / "macro" / "age_depart_generations.csv"
    with chemin.open(encoding="utf-8") as flux:
        ages = {int(ligne["generation"]): ValeurAnnuelle(
                    int(ligne["generation"]), float(ligne["age"]),
                    Fiabilite.depuis_texte(ligne["fiabilite"]))
                for ligne in csv.DictReader(l for l in flux if not l.startswith("#"))}
    return _serie(SerieAnnuelle(ages, "ages_moyens_de_depart", "lineaire"))


def _caracteristiques_retraites() -> dict:
    """Ce que les carrières doivent aux droits non cotisés, par sexe.

    Six indicateurs seulement, mais ce sont eux qui disent de combien le
    scénario 6 déplace les pensions des femmes PLUS que celles des hommes.
    """
    c = CaracteristiquesRetraites(DONNEES)
    return {
        "millesime": c.millesime,
        "fiabilite": int(c.fiabilite),
        "valeurs": {
            f"{indicateur}|{sexe}": c.valeur(indicateur, sexe)
            for indicateur in ("effectifs", "pension_droit_direct",
                               "pension_droit_direct_majorations",
                               "duree_validee_non_cotisee", "duree_validee",
                               "coefficient_proratisation", "part_minimum_pension",
                               "beneficiaires_minimum_pension",
                               "beneficiaires_minimum_regime_principal")
            for sexe in ("F", "H", "ensemble")
        },
    }


def _credits_ministeres() -> dict:
    """Ce que chaque ministère verse au compte « Pensions », en part de ses
    crédits : la figure 3B du jaune pensions annexé au PLF 2027, que la page
    Coût montre. Les parts sont écrites sous une clé « ministère|part »."""
    credits = CreditsMinisteres(DONNEES)
    return {
        "annee": credits.annee,
        "fiabilite": int(credits.fiabilite),
        "parts": {f"{ministere}|{part}": valeur
                  for (ministere, part), valeur in sorted(credits.parts().items())},
    }


def _distribution_pensions_sexes() -> dict:
    """La même distribution, femmes et hommes à part : elle pèse les sexes
    parmi les bénéficiaires de la garantie, dont la mortalité en dépend."""
    return {
        sexe: {
            "millesime": d.millesime,
            "fiabilite": int(d.fiabilite),
            "bornes_inferieures": [t.borne_inferieure for t in d.tranches],
            "bornes_superieures": [t.borne_superieure for t in d.tranches],
            "parts": [t.part for t in d.tranches],
            "part_residents": d.part_residents,
        }
        for sexe in ("F", "H")
        for d in (DistributionPensions(DONNEES, sexe=sexe, residence="france"),)
    }


def _patrimoine_menages() -> dict:
    """Le patrimoine des ménages : par population, ses statistiques publiées."""
    patrimoine = PatrimoineMenages(DONNEES)
    return {
        "patrimoine": patrimoine.patrimoine,
        "populations": {
            population: {
                "annee": patrimoine.annee(population),
                "fiabilite": int(patrimoine.fiabilite(population)),
                "statistiques": patrimoine.statistiques(population),
            }
            for population in patrimoine.populations
        },
    }


def _population() -> dict:
    """Pyramide des âges : une matrice année × âge, et l'effectif d'âge actif.

    Écrite en trois tableaux parallèles plutôt qu'en dictionnaire de couples :
    six mille effectifs indexés par « 1962|50 » coûteraient trois fois leur
    poids en clés, pour la même information.
    """
    population = Population(DONNEES)
    annees = population.annees()
    ages = list(range(AGE_MINIMAL, population.age_maximal + 1))
    carrieres = CarrieresIncompletes(DONNEES)
    generations = range(carrieres.premiere_generation, carrieres.derniere_generation + 1)
    return {
        "annees": annees,
        "ages": ages,
        "effectifs": [
            [population.effectif(age, annee) for age in ages] for annee in annees
        ],
        "fiabilites": [int(population.fiabilite(annee)) for annee in annees],
        "actifs": _serie(population.actifs),
        # La complétude de chaque génération — ses arrivées tardives et les
        # carrières incomplètes de ses natifs —, de la première à la dernière
        # que les deux fichiers mesurent (action 147, étapes 11 et 14).
        "completudes": {
            "premiere_generation": carrieres.premiere_generation,
            "completudes": [carrieres.completude(generation) for generation in generations],
        },
    }


def _quotients(projetes: bool = False) -> dict:
    """Quotients de mortalité observés, ou projetés, indexés « année|sexe »
    puis par âge."""
    donnees = DonneesMortalite(DONNEES, cache_disque=False)
    table_lue = (donnees._quotients_projetes if projetes
                 else donnees._quotients_observes) or {}
    return {
        f"{annee}|{sexe}": {str(age): qx for age, qx in sorted(table.items())}
        for (annee, sexe), table in sorted(table_lue.items())
    }


def _quotients_variantes() -> dict:
    """Les quotients projetés des hypothèses d'espérance de vie basse et
    haute, en ÉCARTS à la centrale, en millionièmes.

    ``{"premiere_annee": 2026, "hypotheses": {hypothese: {sexe: lignes}}}`` :
    une ligne par année, de la première à la dernière projetée, de 121
    entiers, un par âge de 0 à 120 ans ; la première porte les écarts de son
    année, chacune des suivantes ce que les écarts gagnent sur ceux de l'année
    d'avant. Les deux tables entières pèseraient chacune sur le paquet ce que
    la centrale y pèse, 87 Ko compressés ; leurs écarts, 89 Ko à elles deux,
    et ce qu'ils gagnent d'une année sur l'autre, 44. Le navigateur les
    cumule et les rajoute à la centrale (``quotientsProjetes``,
    ``moteur/js/mortalite.js``) : tout se fait sur des entiers, les tables
    étant écrites au millionième, et il retrouve au bit près les quotients
    que le Python lit.
    """
    centrale = DonneesMortalite(DONNEES, cache_disque=False)._quotients_projetes or {}
    annees = sorted({annee for annee, _ in centrale})
    sexes = sorted({sexe for _, sexe in centrale})
    if annees != list(range(annees[0], annees[-1] + 1)):
        raise ValueError("années projetées non contiguës")
    hypotheses: dict[str, dict] = {}
    for hypothese in QUOTIENTS_PROJETES:
        if hypothese == "centrale":
            continue
        table = DonneesMortalite(DONNEES, cache_disque=False,
                                 hypothese=hypothese)._quotients_projetes
        if set(table) != set(centrale):
            raise ValueError(f"l'hypothèse {hypothese} ne couvre pas les années et "
                             "les sexes de la centrale")
        par_sexe: dict[str, list[list[int]]] = {}
        for sexe in sexes:
            lignes: list[list[int]] = []
            precedents: list[int] | None = None
            for annee in annees:
                reference, quotients = centrale[(annee, sexe)], table[(annee, sexe)]
                ages = sorted(quotients)
                if ages != list(range(len(ages))) or sorted(reference) != ages:
                    raise ValueError(f"âges de {annee}|{sexe} ({hypothese}) autres que "
                                     "ceux de la centrale, ou non contigus depuis 0")
                ecarts = [round(quotients[age] * 1e6) - round(reference[age] * 1e6)
                          for age in ages]
                lignes.append(ecarts if precedents is None
                              else [e - p for e, p in zip(ecarts, precedents)])
                precedents = ecarts
            par_sexe[sexe] = lignes
        hypotheses[hypothese] = par_sexe
    return {"premiere_annee": annees[0], "hypotheses": hypotheses}


_TABLE_CALIBRATIONS: dict[str, list] | None = None


def _table_calibrations() -> dict[str, list]:
    """Les lois de toutes les années de la série, avec leur empreinte.

    Relues de ``data/derive/calibrations_mortalite.json`` quand leurs entrées
    n'ont pas changé, recalibrées sinon. Calculées une fois par exécution : le
    paquet et le fichier de calibration en sont deux lectures.
    """
    global _TABLE_CALIBRATIONS
    if _TABLE_CALIBRATIONS is None:
        _TABLE_CALIBRATIONS = DonneesMortalite(DONNEES).table_calibrations()
    return _TABLE_CALIBRATIONS


def _calibrations() -> dict:
    """Paramètres de Makeham pour TOUTES les années utiles, pas seulement celles
    déjà rencontrées.

    Le modèle borne l'année aux extrémités de la série d'espérances de vie : le
    domaine est donc fini et connu. En le calibrant intégralement ici, le
    navigateur n'a plus qu'à lire une table — il ne refait aucune bissection, et
    les deux implémentations partent des mêmes paramètres au bit près.

    Rien n'est écrit ici : le fichier de calibration est une sortie comme les
    autres (:func:`sorties`), et ``--verifier`` ne doit rien écrire.
    """
    return {cle: list(valeur[:2])
            for cle, valeur in sorted(_table_calibrations().items())}


def _populations() -> dict:
    """Les facteurs de mortalité des populations particulières, calibrés une
    fois pour toutes, uniques ou par tranche d'âge : le navigateur les lit,
    il ne recalibre rien."""
    donnees = DonneesMortalite(DONNEES, cache_disque=False)
    return {
        "facteurs": donnees.facteurs_populations(),
        "esperances": {
            f"{population}|{sexe}": list(donnees._reference_population(population, sexe))
            for population in donnees.populations
            for sexe in DonneesMortalite.SEXES
            if f"{population}|{sexe}" in donnees.facteurs_populations()
        },
        "niveaux_de_vie": {str(v): n for v, n in sorted(donnees._niveaux_de_vie.items())},
        "annee_niveaux_de_vie": donnees.annee_niveaux_de_vie,
        # Les populations publiées à plusieurs âges — les types de pension de
        # la Cnav —, leurs espérances et leurs facteurs par tranche d'âge
        # (action 161, étape 9l) : le coût les lit au portage.
        "esperances_par_age": {
            f"{population}|{sexe}": [annee, {str(age): e for age, e in sorted(esperances.items())}]
            for population, sexes in sorted(donnees._esperances_par_age.items())
            for sexe, (annee, esperances) in sorted(sexes.items())
        },
        "facteurs_par_age": {
            f"{population}|{sexe}": [list(t) for t in donnees.facteurs_par_age(population, sexe)]
            for population, sexes in sorted(donnees._esperances_par_age.items())
            for sexe in sorted(sexes)
        },
    }


def _blocs_du_paquet(regime) -> dict:
    """Les quatre blocs d'un régime, que le paquet porte au moteur (note 0009,
    amendement du 22 novembre 2026) : les lignes du chargeur, chacune écrite
    comme le paquet écrit ses champs (:func:`_champs_du_paquet`), dans son
    bloc seul. Les champs d'une ligne se lisent sur des paramètres assemblés
    d'elle et de la première ligne de chaque autre bloc, que le filtre du bloc
    écarte ensuite."""
    from retraite_notionnelle.donnees.axes import famille
    from retraite_notionnelle.donnees.regimes import PeriodeRegime

    temoins = {bloc: getattr(regime, bloc)[0]
               for bloc in ("liquidation", "structure", "servi", "cotisation")}
    blocs = {}
    for bloc, temoin in temoins.items():
        lignes = []
        for ligne in getattr(regime, bloc):
            champs = {}
            for autre in (*(t for b, t in temoins.items() if b != bloc), ligne):
                champs.update({c: v for c, v in autre.items() if c not in ("du", "au")})
            parametres = PeriodeRegime(regime=regime.code, debut=0, fin=None, **champs)
            lignes.append({"du": ligne["du"], "au": ligne["au"], **{
                c: v for c, v in _champs_du_paquet(parametres).items() if famille(c) == bloc}})
        blocs[bloc] = lignes
    return {bloc: blocs[bloc] for bloc in ("structure", "liquidation", "servi", "cotisation")}


def _regimes() -> list[dict]:
    catalogue = CatalogueRegimes(DONNEES)
    fiches = []
    # Ordre de chargement, et non ordre alphabétique : la fusion des régimes
    # départage les ex æquo par le premier rencontré, et c'est ce régime-là que
    # le rapport de simulation cite comme origine du paramètre retenu.
    for regime in catalogue:
        fiches.append({
            "code": regime.code,
            "nom": regime.nom,
            "famille": regime.famille,
            "etage": regime.etage,
            "source_id": regime.source_id,
            "fiabilite": int(regime.fiabilite),
            "creation": regime.creation,
            "fermeture": regime.fermeture,
            "extinction": regime.extinction,
            "succede_a": list(regime.succede_a),
            "integre_dans": regime.integre_dans,
            "population": regime.population,
            "hors_repartition": regime.hors_repartition,
            "duree_reprise_par": list(regime.duree_reprise_par) or None,
            "repartition_depuis": regime.repartition_depuis,
            **_blocs_du_paquet(regime),
        })
    return fiches


def _champs_du_paquet(p) -> dict:
    """Les champs de paramètres de régime tels que le paquet les écrit."""
    return {
                "type_calcul": p.type_calcul,
                "age_ouverture": p.age_ouverture,
                "age_taux_plein": p.age_taux_plein,
                "duree_requise_trimestres": p.duree_requise_trimestres,
                "duree_requise_par_generation": p.duree_requise_par_generation,
                "duree_requise_table": list(p.duree_requise_table),
                "duree_requise_calendrier": p.duree_requise_calendrier,
                "age_surcote_regimes_speciaux": p.age_surcote_regimes_speciaux,
                "age_surcote_table": p.age_surcote_table,
                "duree_proratisation_par_generation":
                    p.duree_proratisation_par_generation,
                "duree_proratisation_trimestres": p.duree_proratisation_trimestres,
                "age_ouverture_par_generation": p.age_ouverture_par_generation,
                "taux_plein": p.taux_plein,
                "taux_maximum_bonifie": p.taux_maximum_bonifie,
                "salaire_reference": p.salaire_reference,
                "assiette": p.assiette,
                "taux_cotisation_retraite": p.taux_cotisation_retraite,
                "taux_cotisation_deplafonnee": p.taux_cotisation_deplafonnee,
                "part_salariale_deplafonnee": p.part_salariale_deplafonnee,
                "perimetre_taux": p.perimetre_taux,
                "part_salariale": p.part_salariale,
                "age_taux_plein_par_generation": p.age_taux_plein_par_generation,
                "age_table": p.age_table,
                "decote_par_generation": p.decote_par_generation,
                "salaire_reference_par_generation": p.salaire_reference_par_generation,
                "decote_par_trimestre": p.decote_par_trimestre,
                "bareme_decote": p.bareme_decote,
                "duree_maximum_avant_age": p.duree_maximum_avant_age,
                "duree_maximum_avant_age_trimestres":
                    p.duree_maximum_avant_age_trimestres,
                "decote_annulee_par_la_duree": p.decote_annulee_par_la_duree,
                "decote_par_la_duree_seule": p.decote_par_la_duree_seule,
                "decote_trimestres_maximum": p.decote_trimestres_maximum,
                "surcote_par_trimestre": p.surcote_par_trimestre,
                "surcote_bareme": p.surcote_bareme,
                "majoration_apres_age": p.majoration_apres_age,
                "regles_de_l_anticipation": p.regles_de_l_anticipation,
                "surcote_seuil_de_duree": p.surcote_seuil_de_duree,
                "surcote_seuil_minimal": p.surcote_seuil_minimal,
                "pension_surcotee_maximum": p.pension_surcotee_maximum,
                "abattement_points": p.abattement_points,
                "surcote_points": p.surcote_points,
                "surcote_age_debut": p.surcote_age_debut,
                "surcote_age_maximum": p.surcote_age_maximum,
                "surcote_trimestres_maximum": p.surcote_trimestres_maximum,
                "surcote_pas_trimestres": p.surcote_pas_trimestres,
                "surcote_palier_age": p.surcote_palier_age,
                "surcote_par_trimestre_apres_palier":
                    p.surcote_par_trimestre_apres_palier,
                "surcote_affiliation_minimale_trimestres":
                    p.surcote_affiliation_minimale_trimestres,
                "plafond_majoration_enfants": p.plafond_majoration_enfants,
                "plafond_majoration_annee": p.plafond_majoration_annee,
                "plafond_majoration_regime": p.plafond_majoration_regime,
                "points_maximum": p.points_maximum,
                "points_minimum_annuels": p.points_minimum_annuels,
                "points_par_trimestre_valide": p.points_par_trimestre_valide,
                "points_ajustement_par_forfait": p.points_ajustement_par_forfait,
                "points_ajustement_maximum": p.points_ajustement_maximum,
                "taux_calcul_points": p.taux_calcul_points,
                "ecretement_salaire_reference": (
                    None if p.ecretement_salaire_reference is None
                    else list(p.ecretement_salaire_reference)),
                "plafond_en_traitements_de_l_indice_100":
                    p.plafond_en_traitements_de_l_indice_100,
                "part_au_dela_du_plafond": p.part_au_dela_du_plafond,
                "capital_seuil_points": p.capital_seuil_points,
                "bareme_points": p.bareme_points,
                "rente_ou_capital": p.rente_ou_capital,
                "points_de": p.points_de,
                "valeur_point_euros": p.valeur_point_euros,
                "valeur_point_annee": p.valeur_point_annee,
                "valeur_point_suit": p.valeur_point_suit,
                "bareme_trimestre": p.bareme_trimestre,
                "valeur_par_generation": p.valeur_par_generation,
                "valeur_par_tranche": p.valeur_par_tranche,
                "trimestres_maximum": p.trimestres_maximum,
                "trimestres_maximum_leve_avant_age": (
                    p.trimestres_maximum_leve_avant_age),
                "borne_basse_euros": p.borne_basse_euros,
                "borne_haute_euros": p.borne_haute_euros,
                "pension_forfaitaire_annuelle": p.pension_forfaitaire_annuelle,
                "pension_forfaitaire_annee": p.pension_forfaitaire_annee,
                "pension_forfaitaire_suit": p.pension_forfaitaire_suit,
                "assiette_repere_smic": p.assiette_repere_smic,
                "assiette_plancher": p.assiette_plancher,
                "assiette_forfaitaire": p.assiette_forfaitaire,
                "invalide_exonere": p.invalide_exonere,
                "bareme_de_1873": p.bareme_de_1873,
                "smic_du_mois": p.smic_du_mois,
                "assiette_minimale_pass": p.assiette_minimale_pass,
                "cotisation_par_classes": p.cotisation_par_classes,
                "assiette_grille": p.assiette_grille,
                "assiette_facteur_revenu": p.assiette_facteur_revenu,
                "cotisation_forfaitaire_euros": p.cotisation_forfaitaire_euros,
                "cotisation_forfaitaire_annee": p.cotisation_forfaitaire_annee,
                "avantages_non_contributifs": list(p.avantages_non_contributifs),
                # La période de 2025 de la CRPCEN le pose : absent, le moteur
                # JavaScript le lit faux.
                **({"age_taux_plein_a_l_ouverture": True}
                   if p.age_taux_plein_a_l_ouverture else {}),
                # Les périodes de la caisse du CESE le posent : absent, le
                # moteur JavaScript liquide toutes les annuités au taux de
                # la période de liquidation.
                **({"annuites_au_taux_de_leur_annee": True}
                   if p.annuites_au_taux_de_leur_annee else {}),
                # Ce qui pèse leurs annuités, sur les mêmes périodes.
                **({"duree_requise_des_annuites": p.duree_requise_des_annuites}
                   if p.duree_requise_des_annuites is not None else {}),
                # Six périodes le posent, de 1972 à 1974 au régime
                # général et aux salariés agricoles : absent, le moteur
                # JavaScript le lit nul.
                **({"trimestres_retenus_maximum": p.trimestres_retenus_maximum}
                   if p.trimestres_retenus_maximum is not None else {}),
                # Les clercs de notaires avant 1977 seuls : absents, le moteur
                # JavaScript compte chaque trimestre en entier, et revalorise
                # les salaires du salaire de référence.
                **({"trimestres_pour_moitie_au_dela": p.trimestres_pour_moitie_au_dela}
                   if p.trimestres_pour_moitie_au_dela is not None else {}),
                **({"salaires_reellement_percus": True}
                   if p.salaires_reellement_percus else {}),
                # La dernière période de la caisse du CESE le pose : absent,
                # le moteur JavaScript sert la pension normale à tout mandat.
                **({"allocation_viagere": dict(p.allocation_viagere)}
                   if p.allocation_viagere else {}),
                # Les périodes du RCO des artisans jusqu'en 2008 le posent :
                # absent, le moteur JavaScript lit le revenu de l'année.
                **({"assiette_annee_de_revenu": dict(p.assiette_annee_de_revenu)}
                   if p.assiette_annee_de_revenu else {}),
                # Celles du RCO des artisans jusqu'en 2011 : absent, aucun
                # forfait de début d'exercice.
                **({"assiette_de_debut": {statut: list(diviseurs) for statut, diviseurs
                                          in p.assiette_de_debut}}
                   if p.assiette_de_debut else {}),
                # Celles de la CNBF : absent, le forfait de croisière
                # chaque année, sans remise à l'accouchement.
                **({"cotisation_forfaitaire_par_annee_d_exercice": list(
                       p.cotisation_forfaitaire_par_annee_d_exercice)}
                   if p.cotisation_forfaitaire_par_annee_d_exercice else {}),
                # Celles de la CNBF jusqu'en 2011 : absents, le forfait ne
                # dépend pas de l'âge d'inscription, et les montants suivent
                # les prix.
                **({"cotisation_forfaitaire_par_age_d_inscription":
                       p.cotisation_forfaitaire_par_age_d_inscription}
                   if p.cotisation_forfaitaire_par_age_d_inscription else {}),
                **({"cotisation_forfaitaire_rejoint": dict(zip(
                       ("annee", "par_annee_d_exercice"), p.cotisation_forfaitaire_rejoint))}
                   if p.cotisation_forfaitaire_rejoint else {}),
                **({"pension_forfaitaire_rejoint": dict(zip(
                       ("annee", "euros"), p.pension_forfaitaire_rejoint))}
                   if p.pension_forfaitaire_rejoint else {}),
                **({"forfait_entier_l_annee_partielle": True}
                   if p.forfait_entier_l_annee_partielle else {}),
                # Celles de la CAVAMAC depuis 2011 : absent, l'année de
                # cessation au prorata de ses mois.
                **({"cotisation_entiere_l_annee_de_cessation": dict(
                       p.cotisation_entiere_l_annee_de_cessation)}
                   if p.cotisation_entiere_l_annee_de_cessation else {}),
                # La CARPV depuis 2013 : absent, au prorata des mois.
                **({"prorata_au_trimestre_civil": True}
                   if p.prorata_au_trimestre_civil else {}),
                # L'ASV des médecins, des auxiliaires et des directeurs de
                # laboratoire : absent, l'année entière.
                **({"obligatoire_depuis": p.obligatoire_depuis}
                   if p.obligatoire_depuis else {}),
                # La CARPV de 1997 à 2012, la Cipav et la CAVEC jusqu'en
                # 2007 : absent, aucun trimestre dispensé.
                **({"premiers_trimestres_dispenses": dict(zip(
                       ("trimestres", "affilies_depuis", "affilies_avant", "avant_l_age"),
                       p.premiers_trimestres_dispenses))}
                   if p.premiers_trimestres_dispenses else {}),
                # Le RAAP et le RACL : absent, l'exercice est l'année du revenu.
                **({"cotisation_appelee_l_annee_suivante": True}
                   if p.cotisation_appelee_l_annee_suivante else {}),
                # Les trois régimes de l'IRCEC : absent, l'arrondi que la table
                # du moteur dit, ou aucun.
                **({"arrondi_des_points_de_l_annee": p.arrondi_des_points_de_l_annee}
                   if p.arrondi_des_points_de_l_annee is not None else {}),
                # Le RACL et le RACD : absent, aucune borne en points.
                **({"bornes_en_points": dict(zip(("minimum", "maximum"),
                                                 p.bornes_en_points))}
                   if p.bornes_en_points is not None else {}),
                # Les mêmes : absent, la pension compte tous les points acquis.
                **({"points_maximum_de_la_carriere": p.points_maximum_de_la_carriere}
                   if p.points_maximum_de_la_carriere is not None else {}),
                # Celles de la CAVAMAC : absent, toute la cotisation versée
                # ouvre des droits.
                **({"droits_au_taux_de_calcul": True}
                   if p.droits_au_taux_de_calcul else {}),
                # Le régime des notaires d'Alsace-Moselle : absent, le taux de
                # calcul vaut pour toutes les pensions.
                **({"taux_calcul_points_jusqu_au": p.taux_calcul_points_jusqu_au}
                   if p.taux_calcul_points_jusqu_au else {}),
                # Celui des avocats d'avant 1986 : absent, le même taux pour
                # toutes les pensions.
                **({"taux_calcul_points_avant": list(p.taux_calcul_points_avant)}
                   if p.taux_calcul_points_avant else {}),
                **({"reduction_du_forfait_a_l_accouchement":
                       p.reduction_du_forfait_a_l_accouchement}
                   if p.reduction_du_forfait_a_l_accouchement else {}),
                # Celles du NRCO des commerçants de 2004 à 2008 : absent,
                # aucun forfait en bases mensuelles.
                **({"assiette_de_debut_en_bases_mensuelles": {
                       statut: list(multiples) for statut, multiples
                       in p.assiette_de_debut_en_bases_mensuelles}}
                   if p.assiette_de_debut_en_bases_mensuelles else {}),
                # La période de la CARMF de 2026, celles de la CARCDSF
                # depuis 2012, celles de la Cipav de 2009 à 2019 : absente,
                # aucune dispense de début d'exercice ; sans `avant_l_age`,
                # aucune condition d'âge ; sans `part`, toute la cotisation ;
                # sans `au_trimestre_civil`, dès le mois de l'entrée ; sans
                # `sous_le_plafond`, quel que soit le revenu.
                **({"dispense_de_debut": {
                       cle: valeur for cle, valeur in zip(
                           ("annees", "avant_l_age", "depuis", "part",
                            "au_trimestre_civil", "sous_le_plafond"),
                           p.dispense_de_debut) if valeur is not None}}
                   if p.dispense_de_debut else {}),
                # La période de la CARMF de 2026 : absente, aucune
                # exemption passé un âge.
                **({"exemption_passe_l_age": dict(zip(
                       ("age", "depuis"), p.exemption_passe_l_age))}
                   if p.exemption_passe_l_age else {}),
                # Le RAAP depuis 2016 : absente, aucun seuil d'affiliation.
                **({"seuil_d_affiliation_smic": p.seuil_d_affiliation_smic}
                   if p.seuil_d_affiliation_smic is not None else {}),
                # La période de l'UNIRS de 1958 : absente, l'affiliation dès
                # le premier jour.
                **({"affiliation_des_l_age": p.affiliation_des_l_age}
                   if p.affiliation_des_l_age is not None else {}),
                **({"affiliation_age_au_plus": p.affiliation_age_au_plus}
                   if p.affiliation_age_au_plus is not None else {}),
                # La fiche datée du salaire annuel moyen, aux seules
                # périodes qui y renvoient : absente, la moyenne annuelle.
                **({"regles_du_salaire_annuel_moyen": p.regles_du_salaire_annuel_moyen}
                   if p.regles_du_salaire_annuel_moyen else {}),
                **_regles_d_avant_1983(p),
                **_duree_majoree(p),
                **_minimum_borne(p),
                **_points_abattus(p),
                **_points_au_prorata(p),
                **_bareme_anticipation(p),
                **_ajournement_fige(p),
                **_liquidation_de_mayotte(p),
                **_non_salaries_2026(p),
                **_fractions_des_cultes(p),
                **_regles_des_marins(p),
                **_regles_des_sections(p),
                **_enfants_figes_au_transfert(p),
                **_plafond_des_primes(p),
                **_points_gratuits(p),
                **_points_invalidite(p),
                **_bornes_par_annee(p),
                **_taux_des_non_salaries(p),
                **_assurance_maladie(p),
    }


def _regles_des_marins(p) -> dict:
    """Les champs que seule la fiche des marins porte, et seulement là.

    Écrits sur chaque période de chaque régime, ils pèseraient 140 Ko de
    ``null`` dans le paquet ; le moteur JavaScript lit leur absence comme leur
    nullité.
    """
    champs = {
        "duree_maximum_levee_age": p.duree_maximum_levee_age,
        "duree_maximum_levee_trimestres": p.duree_maximum_levee_trimestres,
        "age_ouverture_services": p.age_ouverture_services,
        "services_ouverture_annees": p.services_ouverture_annees,
        "pension_speciale_services_annees": p.pension_speciale_services_annees,
        "pension_speciale_age_sans_autre_pension":
            p.pension_speciale_age_sans_autre_pension,
        "taux_majoration_enfants": (list(p.taux_majoration_enfants)
                                    if p.taux_majoration_enfants else None),
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _enfants_figes_au_transfert(p) -> dict:
    """La règle des enfants figée au jour du transfert de la Compagnie générale
    des eaux et de la CCI de Roubaix, et seulement là : le moteur JavaScript
    lit leur absence comme la règle de la date d'effet, après le régime
    général."""
    champs = {
        "majoration_de_duree_lue_au": p.majoration_de_duree_lue_au,
        "majoration_de_duree_avant_le_regime_general":
            p.majoration_de_duree_avant_le_regime_general or None,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _regles_des_sections(p) -> dict:
    """Les champs que seules quelques sections libérales portent, et seulement là.

    La décote à deux pentes de la CAVP, le taux plein anticipé des mères de la
    CARCDSF, la surcote par années cotisées de la CAVAMAC, l'âge de l'inapte
    servi sans coefficient de la CAVOM et celui où elle l'ouvre, la date d'effet
    au trimestre civil de quatre sections : même raison que
    pour les marins, le moteur JavaScript lit leur absence comme leur nullité.
    """
    champs = {
        "decote_palier_age": p.decote_palier_age,
        "decote_par_trimestre_apres_palier": p.decote_par_trimestre_apres_palier,
        "taux_plein_anticipe_par_enfant_annees":
            p.taux_plein_anticipe_par_enfant_annees,
        "taux_plein_anticipe_maximum_annees": p.taux_plein_anticipe_maximum_annees,
        # La surcote de la CAVAMAC depuis 2024, par années COTISÉES.
        "surcote_trimestres_cotises": p.surcote_trimestres_cotises or None,
        # La surcote de la CARPIMKO, depuis l'âge où la durée est atteinte.
        "surcote_depuis_la_duree": p.surcote_depuis_la_duree or None,
        # Pas avant l'âge légal de la base, jusqu'à cette génération.
        "surcote_age_legal_de_la_base_jusqu_a_la_generation":
            p.surcote_age_legal_de_la_base_jusqu_a_la_generation,
        # La surcote de la CARMF et de l'ASV de janvier à mars 2017, depuis
        # l'âge légal de la génération.
        "surcote_depuis_l_age_legal": p.surcote_depuis_l_age_legal or None,
        # La surcote de la CARCDSF, par trimestre civil entier d'exercice.
        "surcote_trimestres_civils_d_exercice":
            p.surcote_trimestres_civils_d_exercice or None,
        # Ses deux taux depuis 2024, selon la date du trimestre.
        "surcote_par_trimestre_depuis": p.surcote_par_trimestre_depuis,
        "surcote_par_trimestre_d_avant": p.surcote_par_trimestre_d_avant,
        # La surcote de la CARMF et de l'ASV, du trimestre civil qui suit l'âge.
        "surcote_du_trimestre_civil_suivant":
            p.surcote_du_trimestre_civil_suivant or None,
        # Le report de la Cipav, sur les points des trente premières années.
        "surcote_premieres_annees": p.surcote_premieres_annees,
        # Celui de la CAVEC de 2008 à 2018, sur le compte arrêté à 65 ans.
        "surcote_compte_arrete": p.surcote_compte_arrete,
        # L'ASV des médecins, attribuée après un an d'exercice au moins.
        "exercice_minimum_annees": p.exercice_minimum_annees,
        # Mayotte de 1992 à 2002 : aucune pension sous vingt trimestres.
        "assurance_minimum_trimestres": p.assurance_minimum_trimestres,
        # Ce qu'elle compte : l'exercice sous convention depuis juillet 1946.
        "exercice_compte_depuis": p.exercice_compte_depuis,
        # L'IGRANTE : dix années de services, sinon le remboursement.
        "services_minimum_annees": p.services_minimum_annees,
        "services_des_autres_regimes": [
            {"depuis": depuis, "familles": list(familles)}
            for depuis, familles in p.services_des_autres_regimes],
        # L'inapte de la CAVOM de 2016 à 2024, sans coefficient dès 62 ans.
        "age_sans_coefficient_de_l_inapte": p.age_sans_coefficient_de_l_inapte,
        # L'invalide de la CARMF, servi comme l'inapte tant qu'il n'a repris aucune
        # de ces professions, et les 13 % de plus que tous deux ont depuis 2017.
        "invalide_sans_coefficient": (
            None if p.invalide_sans_coefficient is None
            else list(p.invalide_sans_coefficient)),
        "majoration_des_dispenses": p.majoration_des_dispenses,
        "sans_coefficient_du_handicape": p.sans_coefficient_du_handicape,
        "minoration_a_la_duree_du_taux_plein": p.minoration_a_la_duree_du_taux_plein,
        # L'ancien déporté et l'ancien combattant de la CARCDSF, sans coefficient.
        "categories_sans_coefficient": (
            None if p.categories_sans_coefficient is None
            else list(p.categories_sans_coefficient)),
        # La carrière longue de la CAVP depuis 2024, à la première pente seule.
        "carriere_longue_minoree_jusqu_au_palier": (
            p.carriere_longue_minoree_jusqu_au_palier or None),
        # La CARPIMKO, que la carrière longue de la base n'ouvre pas.
        "fermee_a_la_carriere_longue": p.fermee_a_la_carriere_longue or None,
        # La longue carrière de la CAVAMAC depuis 2024, à 15 % dès 62 ans.
        "carriere_longue_minoree_de": p.carriere_longue_minoree_de,
        "carriere_longue_minoree_depuis_l_age":
            p.carriere_longue_minoree_depuis_l_age,
        # L'inapte de la CAVOM depuis 2025, ouvert à 62 ans.
        "age_ouverture_de_l_inapte": p.age_ouverture_de_l_inapte,
        "age_ouverture_de_l_invalide": p.age_ouverture_de_l_invalide,
        "age_ouverture_des_anciens_combattants": (
            None if p.age_ouverture_des_anciens_combattants is None
            else {str(annee): age for annee, age
                  in sorted(p.age_ouverture_des_anciens_combattants.items())}),
        # La surcote de qui pouvait partir avant 2025 : la RATP et la Banque de
        # France.
        "age_surcote_droit_ouvert_avant": p.age_surcote_droit_ouvert_avant,
        # L'enfant invalide que la majoration pour enfants compte pour deux :
        # les IEG depuis juillet 2008.
        "majoration_enfant_invalide": p.majoration_enfant_invalide,
        # La pension servie au premier jour du trimestre civil qui suit : la
        # CAVOM, la CARPIMKO, la CAVP, la CARMF depuis le 18 juillet 2026.
        "effet_au_trimestre_civil": (list(p.effet_au_trimestre_civil)
                                     if p.effet_au_trimestre_civil else None),
        # La CNBF : le seuil de durée de son forfait jusqu'aux pensions de
        # 2016, et l'exercice d'avant le 12 janvier 1948.
        "seuil_du_forfait": (dict(zip(("trimestres", "sous_le_seuil", "pensions_jusqu_au",
                                       "trimestres_de_l_inapte"), p.seuil_du_forfait))
                             if p.seuil_du_forfait else None),
        "exercice_valide_avant": (dict(p.exercice_valide_avant)
                                  if p.exercice_valide_avant else None),
        # Les mois qui font une année de cet exercice, jusqu'en 2003.
        "exercice_a_l_annee": p.exercice_a_l_annee,
        "invalidite_parfait_l_exercice": p.invalidite_parfait_l_exercice or None,
        "exercice_assimile": list(p.exercice_assimile) or None,
        # Et le temps de guerre qu'elle ajoute à l'âge et à l'exercice.
        "temps_de_guerre_ajoute": p.temps_de_guerre_ajoute,
        # Les années de stage, hors de la durée liquidée (loi du 22 juillet
        # 1922, article 3).
        "annees_de_stage": p.annees_de_stage or None,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _regles_d_avant_1983(p) -> dict:
    """L'ajournement et le taux des femmes d'avant le 1er avril 1983, et
    seulement là : les périodes du régime général et des salariés agricoles
    d'avant 1983. Même raison que pour les marins : le moteur JavaScript lit
    leur absence comme leur fausseté, ou leur nullité.
    """
    champs = {
        "majoration_d_ajournement": p.majoration_d_ajournement or None,
        "ajournement_par_annee_d_assurance":
            p.ajournement_par_annee_d_assurance or None,
        "age_taux_plein_femmes": p.age_taux_plein_femmes,
        "duree_taux_plein_femmes_trimestres": p.duree_taux_plein_femmes_trimestres,
        "duree_taux_plein_femmes_regimes":
            list(p.duree_taux_plein_femmes_regimes) or None,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _duree_majoree(p) -> dict:
    """La durée majorée après l'âge du taux plein, et seulement là : les
    périodes du régime général et des salariés agricoles depuis 1983. Même
    raison que pour les marins : le moteur JavaScript lit leur absence comme
    leur fausseté.
    """
    champs = {
        "duree_majoree_apres_taux_plein": p.duree_majoree_apres_taux_plein or None,
        "duree_majoree_tous_regimes": p.duree_majoree_tous_regimes or None,
        "duree_majoree_bornee_avec": list(p.duree_majoree_bornee_avec) or None,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _minimum_borne(p) -> dict:
    """Les droits d'avant 1973 qui bornent le minimum des artisans et des
    commerçants, et seulement là : les périodes de la CANCAVA, de l'ORGANIC et
    du RSI depuis 1983. Même raison que pour les marins.
    """
    champs = {
        "pension_bornee_au_minimum_avec": list(p.pension_bornee_au_minimum_avec) or None,
        "pension_bornee_au_minimum_entier_avec":
            list(p.pension_bornee_au_minimum_entier_avec) or None,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _points_abattus(p) -> dict:
    """Les points qui gardent le coefficient pour âge au taux plein, et
    seulement là : les périodes de la tranche C de l'Agirc jusqu'en 2015.
    Même raison que pour les marins.
    """
    return {"points_abattus_a_l_age": True} if p.points_abattus_a_l_age else {}


def _points_au_prorata(p) -> dict:
    """Les points d'un barème en points comptés au prorata des cotisations, et
    seulement là : les périodes de la CNAVPL depuis 2004. Même raison que pour
    les marins : le moteur JavaScript lit son absence comme sa fausseté.
    """
    return ({"points_au_prorata_des_cotisations": True}
            if p.points_au_prorata_des_cotisations else {})


def _bareme_anticipation(p) -> dict:
    """La table d'anticipation par âge qui n'est pas celle des accords, et
    seulement là : celle de la convention de 1947, à la période de l'Agirc qui
    finit le 30 juin 1955. Même raison que pour les marins.
    """
    return {"bareme_anticipation": p.bareme_anticipation} if p.bareme_anticipation else {}


def _ajournement_fige(p) -> dict:
    """Le jour dont l'âge atteint fige la majoration par âge seul, et
    seulement là : la période de l'Agirc qui part du 1er juillet 1956. Même
    raison que pour les marins.
    """
    return ({"surcote_a_l_age_atteint_le": p.surcote_a_l_age_atteint_le}
            if p.surcote_a_l_age_atteint_le else {})


def _liquidation_de_mayotte(p) -> dict:
    """Le nombre des meilleures années du salaire annuel moyen qui n'est ni
    dix ni vingt-cinq, à l'année d'effet ou à la génération, et le jour d'une
    liquidation à nouveau, seulement là : les périodes de Mayotte de 1987 à
    2027 (décret n° 87-175, article 9 ; décret n° 2003-589, article 7, II ;
    ordonnance n° 2002-411, article 21, I).
    """
    return ({"nombre_de_meilleures_annees": p.nombre_de_meilleures_annees}
            if p.nombre_de_meilleures_annees is not None else {}) | (
        {"nombre_de_meilleures_annees_par_generation": [
            list(paire) for paire in p.nombre_de_meilleures_annees_par_generation]}
        if p.nombre_de_meilleures_annees_par_generation else {}) | (
        {"liquidee_a_nouveau_le": p.liquidee_a_nouveau_le}
        if p.liquidee_a_nouveau_le else {})


def _fractions_des_cultes(p) -> dict:
    """La pension des cultes en deux fractions, et seulement là. Même raison
    que pour les marins : le moteur JavaScript lit son absence comme sa
    nullité.
    """
    return {"fractions_des_cultes": True} if p.fractions_des_cultes else {}


def _bornes_par_annee(p) -> dict:
    """Les bornes en euros que la fiche fixe année par année — le plafond propre
    du RCI de 2013 à 2024 —, et celles qu'elle écrit en plafonds — les tranches de
    Polynésie au-delà du dernier arrêté —, et seulement là. Même raison que pour les
    marins : le moteur JavaScript lit leur absence comme une borne de l'assiette."""
    champs = {
        "borne_basse_par_annee": dict(p.borne_basse_par_annee) or None,
        "borne_haute_par_annee": dict(p.borne_haute_par_annee) or None,
        "bornes_en_plafonds": p.bornes_en_plafonds,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _assurance_maladie(p) -> dict:
    """La part de l'assurance maladie dans les prestations complémentaires de
    vieillesse des professionnels de santé conventionnés, et les points
    d'ajustement au plafond du chirurgien-dentiste, et seulement là. Même
    raison que pour les marins : le moteur JavaScript lit leur absence comme
    une part nulle et aucun point."""
    champs = {
        "part_assurance_maladie_forfait": p.part_assurance_maladie_forfait or None,
        "part_assurance_maladie_taux": p.part_assurance_maladie_taux or None,
        "points_ajustement_au_plafond": p.points_ajustement_au_plafond,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _taux_des_non_salaries(p) -> dict:
    """Les taux propres de l'assuré sans employeur au régime général (D. 633-3),
    et seulement là. Même raison que pour les marins : le moteur JavaScript lit
    leur absence comme les taux de la période."""
    champs = {
        "taux_cotisation_non_salarie": p.taux_cotisation_non_salarie,
        "taux_cotisation_deplafonnee_non_salarie": p.taux_cotisation_deplafonnee_non_salarie,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _non_salaries_2026(p) -> dict:
    """La pension des non-salariés agricoles de L. 732-24 dans sa rédaction de
    2026, et son calcul provisoire de 2026 et 2027, et seulement là. Même
    raison que pour les marins.
    """
    champs = {
        "meilleures_annees_non_salaries": p.meilleures_annees_non_salaries or None,
        "calcul_provisoire_non_salaries": p.calcul_provisoire_non_salaries or None,
    }
    return {cle: valeur for cle, valeur in champs.items() if valeur is not None}


def _plafond_des_primes(p) -> dict:
    """Le plafond des primes du RAFP, 20 % du traitement, et seulement là.

    Même raison que pour les marins : le moteur JavaScript lit son absence
    comme sa nullité.
    """
    if p.plafond_primes_traitement is None:
        return {}
    return {"plafond_primes_traitement": p.plafond_primes_traitement}


def _points_invalidite(p) -> dict:
    """Les points d'invalidité des complémentaires des artisans et des
    commerçants, et des régimes des libéraux, et seulement là. Même raison que
    pour les marins ; la date se transmet en (année, mois). Ce que les seconds
    ajoutent à la règle ne s'écrit que chez eux."""
    regle = p.points_invalidite
    if regle is None:
        return {}
    return {"points_invalidite": {
        "par": regle.par,
        "proportionnels": regle.proportionnels,
        "forfait": regle.forfait,
        "forfait_depuis": (None if regle.forfait_depuis is None
                           else list(regle.forfait_depuis)),
        **({"motifs": list(regle.motifs)} if regle.motifs != ("invalidite",) else {}),
        **({"maladie_mois": regle.maladie_mois} if regle.maladie_mois is not None else {}),
        **({"liquidation_depuis": regle.liquidation_depuis}
           if regle.liquidation_depuis is not None else {}),
        **({"apres_cotisation": True} if regle.apres_cotisation else {}),
        **({"jusqu_a_l_age": regle.jusqu_a_l_age}
           if regle.jusqu_a_l_age is not None else {}),
        **{cle: True for cle in ("sans_autre_activite", "malade_cotise")
           if getattr(regle, cle)},
    }}

def _points_gratuits(p) -> dict:
    """Les points gratuits de la RCO agricole et de la complémentaire des avocats,
    et les points d'intégration des sages-femmes à celle de la CARCDSF.

    Même raison que pour les marins. La date se transmet en (année, mois), la
    forme que le moteur compare au mois de liquidation.
    """
    regle = p.points_gratuits
    if regle is None:
        return {}
    return {"points_gratuits": {
        "regime": regle.regime,
        "avant": regle.avant,
        "points_par_annee": regle.points_par_annee,
        "annees_minimum": regle.annees_minimum,
        "annees_maximum": regle.annees_maximum,
        "taux_plein_depuis": (None if regle.taux_plein_depuis is None
                              else list(regle.taux_plein_depuis)),
        "statuts": None if regle.statuts is None else list(regle.statuts),
        **({"en_activite_a_la_creation": True} if regle.en_activite_a_la_creation else {}),
        **({} if regle.tranche_superieure is None
           else {"tranche_superieure": vars(regle.tranche_superieure)}),
    }}


def _affiliations() -> dict:
    affiliations = Affiliations(DONNEES)
    return {
        code: {
            "libelle": affiliations.libelle(code),
            "famille": affiliations.famille(code),
            "sans_employeur": affiliations.sans_employeur(code),
            "part_salariale_seule": affiliations.part_salariale_seule(code),
            "categorie_active": affiliations.categorie_active(code),
            "pension_militaire": affiliations.pension_militaire(code),
            "releve_par": affiliations.releve_par(code),
            "periodes": list(affiliations.periodes(code)),
            **({"meme_contrat_que": list(autres)}
               if (autres := affiliations.meme_contrat_que(code)) else {}),
            **({} if (emploi := affiliations.emploi(code)) is None
               else {"emploi": emploi}),
            **({} if (fiche := affiliations.taux_propres(code)) is None
               else {"taux_propres": fiche}),
            **({} if (fin := affiliations.taux_propres_jusqu_en(code)) is None
               else {"taux_propres_jusqu_en": fin}),
            **_sans_prise_en_charge(affiliations, code),
            **({} if affiliations.au_menu(code) else {"menu": False}),
            **({} if (bareme := affiliations.assurance_volontaire(code)) is None
               else {"assurance_volontaire": bareme}),
        }
        for code in affiliations.codes
    }


def _sans_prise_en_charge(affiliations: Affiliations, code: str) -> dict:
    """L'année depuis laquelle le statut paie seul ses prestations
    complémentaires de vieillesse (le médecin de secteur 2), et seulement
    là : le moteur JavaScript lit son absence comme une prise en charge."""
    depuis = affiliations.sans_prise_en_charge_depuis(code)
    return {} if depuis is None else {"sans_prise_en_charge_depuis": depuis}


def _valeurs_point() -> dict:
    valeurs = ValeursPoint(DONNEES)
    return {
        f"{regime}|{mesure}": {
            str(annee): [valeur, int(fiabilite)]
            for annee, (valeur, fiabilite) in sorted(table.items())
        }
        for (regime, mesure), table in sorted(valeurs._table.items())
    }


def _valeurs_service_datees() -> dict:
    """La valeur de service au jour où elle prend effet : ``regime`` ->
    lignes [année, mois, valeur, fiabilité], dans l'ordre des dates."""
    valeurs = ValeursPoint(DONNEES)
    return {
        regime: [[annee, mois, valeur, int(fiabilite)]
                 for (annee, mois), (valeur, fiabilite) in zip(dates, lignes)]
        for regime, (dates, lignes) in sorted(valeurs._datees.items())
    }


def _prolongement_points() -> dict:
    """Ce que suit le prix d'achat d'un point au-delà du dernier barème publié :
    ``regime`` -> [indice, décalage en années, fiabilité du prix prolongé]."""
    valeurs = ValeursPoint(DONNEES)
    return {
        regime: [suit, decalage, int(fiabilite)]
        for regime, (suit, decalage, fiabilite) in sorted(valeurs._prolongements.items())
    }


def _taux_moyens() -> dict:
    """Le taux contractuel moyen de l'Agirc-Arrco : ``regime|assiette`` ->
    {année : taux}. Le paquet le porte ; le portage ne redate les périodes
    que sous ``conventions_cor`` (``CatalogueRegimes``, ``tauxMoyens``)."""
    return {
        f"{regime}|{assiette}": {str(annee): taux for annee, taux in sorted(serie.items())}
        for (regime, assiette), serie in sorted(charger_taux_moyens(DONNEES).items())
    }


def _conventions_points() -> dict:
    """Ce que le COR suppose d'une valeur du point au-delà du dernier
    barème : ``regime|mesure`` -> lignes [depuis, indice, écart, décalage].
    Le paquet les porte toutes ; le moteur ne les lit que sous
    ``conventions_cor``."""
    valeurs = ValeursPoint(DONNEES, conventions=True)
    return {
        f"{regime}|{mesure}": [list(ligne) for ligne in lignes]
        for (regime, mesure), lignes in sorted(valeurs._conventions.items())
    }


def _classes_cotisation() -> dict:
    """Grilles de cotisation par classes, régime par régime et par millésime.

    Une ligne : borne haute du palier (``null`` pour le dernier, qui n'en a
    pas), montant, fiabilité, et les points de la classe quand le régime les
    sert tels quels (la section B des notaires). Les paliers sont déjà triés à
    la lecture.
    """
    from retraite_notionnelle.donnees.regimes import ClassesCotisation

    classes = ClassesCotisation(DONNEES)
    return {
        f"{regime}|{annee}": [
            [c.revenu_maximum, c.cotisation, int(c.fiabilite)]
            + ([] if c.points is None else [c.points]) for c in grille
        ]
        for regime, grilles in sorted(classes._table.items())
        for annee, grille in sorted(grilles.items())
    }


def _classes_cotisation_regles() -> dict:
    """L'année de revenu et la classe de début d'activité, régime par régime
    (`classes_cotisation_epoques.yaml`, bloc ``regles``)."""
    from retraite_notionnelle.donnees.regimes import ClassesCotisation

    return {regime: regles for regime, regles
            in sorted(ClassesCotisation(DONNEES)._regles.items())}


def _salaires_forfaitaires() -> dict:
    """Grilles de salaires forfaitaires par catégorie : ``regime|annee`` ->
    liste de [catégorie, montant annuel, fiabilité]."""
    from retraite_notionnelle.donnees.regimes import SalairesForfaitaires

    grilles = SalairesForfaitaires(DONNEES)
    return {
        f"{regime}|{annee}": [[c.categorie, c.montant, int(c.fiabilite)] for c in grille]
        for regime, annees in sorted(grilles._table.items())
        for annee, grille in sorted(annees.items())
    }


def _conversions_points() -> list:
    """Coefficients de conversion des points, aux fusions et aux changements
    d'unité. Une ligne : régime, année d'effet, successeur, coefficient,
    fiabilité — le successeur étant vide pour un changement d'échelle interne.
    """
    from retraite_notionnelle.donnees.tables_du_droit import ConversionsPoints

    conversions = ConversionsPoints(DONNEES)
    lignes = [
        [regime, c.annee_effet, successeur, c.coefficient, int(c.fiabilite)]
        for (regime, successeur), c in sorted(conversions._fusions.items())
    ]
    lignes += [
        [regime, c.annee_effet, "", c.coefficient, int(c.fiabilite)]
        for regime, conversions_regime in sorted(conversions._echelles.items())
        for c in conversions_regime
    ]
    return sorted(lignes)


def _rendements() -> list:
    rendements = Rendements(DONNEES)
    return [
        [regime, debut, fin, valeur, int(fiabilite)]
        for regime, debut, fin, valeur, fiabilite in rendements._table
    ]





def _revalorisation_cotisations() -> list:
    """Les colonnes de la Cnav des cotisations de 1930 à 1944, sous la forme
    de celles des salaires (``_revalorisation_salaires``)."""
    from retraite_notionnelle.donnees.macro import DonneesMacro

    return [
        [annee, mois, min(table),
         [table[a] for a in range(min(table), max(table) + 1)]]
        for annee, mois, table in DonneesMacro(DONNEES).revalorisation_cotisations_1930_1944
    ]


def _revalorisation_salaires(anciennes: bool = False) -> list:
    """Colonnes de revalorisation publiées par la Cnav, par date d'effet :
    celles des circulaires depuis octobre 2017, ou, ``anciennes``, celles de
    1946 à octobre 2015, que le moteur ne lit qu'à leur date.

    Une colonne : année de la date d'effet, mois de cette date, première année
    de perception, puis les coefficients d'affilée — ils courent sans trou, si
    bien qu'un tableau suffit et que le paquet n'a pas à répéter des milliers de
    fois une clé.
    """
    from retraite_notionnelle.donnees.macro import DonneesMacro

    macro = DonneesMacro(DONNEES)
    return [
        [annee, mois, min(table),
         [table[a] for a in range(min(table), max(table) + 1)]]
        for annee, mois, table
        in (macro.revalorisation_portee_au_compte_anciennes if anciennes
            else macro.revalorisation_portee_au_compte)
    ]


def _assiette_avpf() -> list:
    """L'assiette mensuelle de l'AVPF à chaque date du barème de la Cnav."""
    from retraite_notionnelle.donnees.macro import DonneesMacro

    return [[jour, valeur] for jour, valeur in DonneesMacro(DONNEES).assiette_avpf]


def _revalorisation_pensions() -> dict:
    """Les revalorisations des pensions servies, date d'effet par date d'effet.

    Une ligne : date ISO, coefficient, bornes mensuelles des tranches de 2020
    (``null`` ailleurs), fiabilité. Les références des textes restent dans les
    fichiers : la page ne les cite pas.
    """
    from retraite_notionnelle.donnees.revalorisations import RevalorisationsPensions

    revalorisations = RevalorisationsPensions(DONNEES)

    def lignes(serie):
        return [
            [r.date_effet.isoformat(), r.coefficient, r.superieur_a, r.au_plus,
             int(r.fiabilite)]
            for r in serie
        ]

    return {
        "generales": lignes(revalorisations.generales),
        "fonction_publique": lignes(revalorisations.fonction_publique),
    }


def _contribution_employeur_public() -> dict:
    """Part employeur des régimes publics, indexée « régime|année »."""
    from retraite_notionnelle.donnees.regimes import ContributionsEmployeurPubliques

    table = ContributionsEmployeurPubliques(DONNEES)._table
    return {
        f"{regime}|{annee}": [
            contribution.taux, contribution.nature, int(contribution.fiabilite)
        ]
        for regime, annees in sorted(table.items())
        for annee, contribution in sorted(annees.items())
    }


def _contribution_employeur_militaires() -> dict:
    """Part employeur de l'État pour ses militaires, indexée par année."""
    from retraite_notionnelle.donnees.regimes import ContributionsEmployeurPubliques

    table = ContributionsEmployeurPubliques(DONNEES)._militaires
    return {
        str(annee): [contribution.taux, contribution.nature, int(contribution.fiabilite)]
        for annee, contribution in sorted(table.items())
    }


def _contribution_etat_retraite_seule() -> dict:
    """Le tableau de la Cour qui décompose la contribution de l'État, poste par poste."""
    from retraite_notionnelle.donnees.regimes import PartRetraiteSeuleEtat

    table = PartRetraiteSeuleEtat(DONNEES)
    return {
        "annee": table.annee,
        "postes": [[p.population, p.poste, p.montant, p.taux] for p in table.postes],
    }


def _assiette_minimale_independants() -> list:
    """Assiette minimale du régime de base des indépendants, règle par règle."""
    from retraite_notionnelle.donnees.chargement import charger_assiettes_minimales

    return [
        [sorted(r.statuts), sorted(r.regimes), r.debut, r.fin,
         r.heures_smic, r.part_pass, r.proratise, r.jours_minimum, r.euros,
         r.revenu_nul]
        for r in charger_assiettes_minimales(DONNEES)
    ]


def _dispenses_assiette_minimale() -> dict:
    """Les dispenses de l'assiette minimale des indépendants, par motif :
    les statuts, les années, et si elles touchent les complémentaires."""
    from retraite_notionnelle.donnees.chargement import (
        charger_dispenses_assiette_minimale)

    return {motif: [sorted(r.statuts), r.debut, r.fin, r.complementaires]
            for motif, r in sorted(charger_dispenses_assiette_minimale(DONNEES).items())}


def _exoneration_independants_outre_mer() -> list:
    """L'exonération de toute cotisation des indépendants d'outre-mer sous un
    revenu (L. 756-3, L. 756-5, D. 756-7) : les statuts, les années, le montant,
    absent de 1973 à 1975, où tout revenu est exonéré (décret n° 75-1098,
    article 11)."""
    from retraite_notionnelle.donnees.chargement import charger_exonerations_outre_mer

    return [[sorted(r.statuts), r.debut, r.fin, r.euros]
            for r in charger_exonerations_outre_mer(DONNEES)]


def _abattement_independants_outre_mer() -> list:
    """L'abattement du revenu des indépendants d'outre-mer non exonérés, de 1976
    à 1981 (décret n° 75-1098, articles 3 et 10) : les statuts, les années, le
    taux, et les régimes de base qui calculent leurs droits sur le revenu
    abattu."""
    from retraite_notionnelle.donnees.chargement import charger_exonerations_outre_mer

    return [[sorted(r.statuts), r.debut, r.fin, r.abattement, sorted(r.regimes_abattus)]
            for r in charger_exonerations_outre_mer(DONNEES) if r.abattement > 0]


def _validation_micro() -> dict:
    """Le rapport du revenu qui valide les trimestres du micro-entrepreneur à
    son revenu abattu, par activité et par année (``micro_social.yaml``)."""
    from retraite_notionnelle.donnees.chargement import charger_validation_micro

    return {activite: {str(annee): rapport for annee, rapport in par_annee.items()}
            for activite, par_annee in sorted(charger_validation_micro(DONNEES).items())}


def _cotisation_micro() -> dict:
    """Le forfait de retraite du micro-entrepreneur, par activité : les deux
    régimes qui le reçoivent et, par année, leurs taux sur le revenu abattu
    (``micro_social.yaml``)."""
    from retraite_notionnelle.donnees.chargement import charger_cotisation_micro

    return {activite: {"regimes": list(regimes),
                       "taux": {str(annee): list(taux) for annee, taux in par_annee.items()}}
            for activite, (regimes, par_annee)
            in sorted(charger_cotisation_micro(DONNEES).items())}


def _compensation_micro() -> dict:
    """La compensation de l'État à l'auto-entrepreneur, de 2009 à 2015 : les
    activités qu'elle touche, son plancher et son seuil, en heures de SMIC
    par année (``micro_social.yaml``)."""
    from retraite_notionnelle.donnees.chargement import charger_compensation_micro

    compensation = charger_compensation_micro(DONNEES)
    return {"activites": list(compensation["activites"]),
            "plancher": {str(annee): h for annee, h in compensation["plancher"].items()},
            "seuil": {str(annee): h for annee, h in compensation["seuil"].items()}}


def _seuils_micro(cle: str = "seuils") -> dict:
    """Les seuils que la caisse publie : par activité et par année, le revenu
    abattu qui valide un à quatre trimestres (``micro_social.yaml``) ; ``cle``
    choisit la table, ``seuils_hors_maladie_rsi`` pour qui ne relève pas de la
    maladie du RSI en 2014 et en 2015."""
    from retraite_notionnelle.donnees.chargement import charger_seuils_micro

    return {activite: {str(annee): list(seuils) for annee, seuils in par_annee.items()}
            for activite, par_annee in sorted(charger_seuils_micro(DONNEES, cle).items())}


def _periodes_non_travaillees() -> dict:
    """Ce qu'ouvre chaque motif d'interruption."""
    from retraite_notionnelle.donnees.chargement import charger_periodes_non_travaillees

    return {
        motif: [regle.trimestres_assimiles,
                regle.ouvre_droits_complementaires, int(regle.fiabilite),
                regle.avpf, regle.services_fonction_publique,
                regle.services_plafond_trimestres_par_enfant,
                regle.reputes_cotises_nature,
                regle.cotisations_complementaires_versees]
        for motif, regle in sorted(charger_periodes_non_travaillees(DONNEES).items())
    }


def _prelevements_historiques() -> dict:
    """L'histoire des prélèvements sur les pensions et sur les salaires
    (``legislation/prelevements_historiques.yaml``), telle que le Python la lit
    (:mod:`retraite_notionnelle.donnees.prelevements_historiques`) : les
    revenus nets des indicateurs de cycle de vie du portage, et la convention
    du COR (``moteur/js/prelevements-historiques.js``). Chaque série garde ses
    marches, datées, leurs paliers en couples."""
    from retraite_notionnelle.donnees.prelevements_historiques import (
        charger_prelevements_historiques,
    )

    historique = charger_prelevements_historiques(DONNEES)

    def series(groupe) -> dict:
        return {nom: {"tenue_avant": serie.tenue_avant,
                      "marches": [[debut.isoformat(),
                                   {cle: [list(p) for p in valeur] if cle == "paliers" else valeur
                                    for cle, valeur in sorted(valeurs.items())}]
                                  for debut, valeurs in serie.marches]}
                for nom, serie in sorted(groupe.items())}

    return {
        "lu_le": historique.lu_le,
        "pensions": series(historique.pensions),
        "salaires": series(historique.salaires),
        "independants": series(historique.independants),
        "regimes_des_pensions": {serie: sorted(regimes) for serie, regimes
                                 in sorted(historique.regimes_des_pensions.items())},
        "avant_l_age": dict(sorted(historique.avant_l_age.items())),
    }


def _impot_revenu() -> dict:
    """Les barèmes de l'impôt sur le revenu (``legislation/impot_revenu.yaml``),
    marche par marche, tels que le Python les lit
    (:mod:`retraite_notionnelle.donnees.impot_revenu`), sans leurs clés de
    source autres que l'année : l'impôt des indicateurs de cycle de vie du
    portage (``moteur/js/impot-revenu.js``)."""
    from retraite_notionnelle.donnees.impot_revenu import (
        CLES_DE_SOURCE,
        charger_baremes_impot_revenu,
    )

    baremes = charger_baremes_impot_revenu(DONNEES)
    return {
        "lu_le": baremes.lu_le,
        "premiere_annee": baremes.premiere_annee,
        "series": {nom: [{cle: valeur for cle, valeur in sorted(marche.items())
                          if cle == "annee" or cle not in CLES_DE_SOURCE}
                         for marche in marches]
                   for nom, marches in sorted(baremes.series.items())},
    }


def _contributions_equilibre() -> dict:
    """Les contributions d'équilibre de l'Agirc-Arrco
    (``legislation/contributions_equilibre_agirc_arrco.yaml``), telles que le
    Python les lit (:mod:`retraite_notionnelle.contributions_equilibre`) :
    les indicateurs de cycle de vie du portage les ajoutent à ce qu'une
    carrière verse (``moteur/js/contributions-equilibre.js``)."""
    from retraite_notionnelle.contributions_equilibre import charger_contributions_equilibre

    regles = charger_contributions_equilibre(DONNEES)

    def tranches(liste) -> list[dict]:
        return [{"jusqu_en_plafonds": t.jusqu_en_plafonds, "salarie": t.salarie,
                 "employeur": t.employeur} for t in liste]

    return {
        "regimes_cadres": sorted(regles.regimes_cadres),
        "contributions": [{
            "code": c.code,
            "regimes": sorted(c.regimes),
            "jusqu_au": None if c.jusqu_au is None else c.jusqu_au.isoformat(),
            "statuts_exclus": sorted(c.statuts_exclus),
            "due_au_dela_de_plafonds": c.due_au_dela_de_plafonds,
            "baremes": [{"debut": b.debut.isoformat(), "cadres": tranches(b.cadres),
                         "non_cadres": tranches(b.non_cadres)} for b in c.baremes],
        } for c in regles.contributions],
    }


def _indemnite_compensatrice_csg() -> dict:
    """L'indemnité compensatrice de la hausse de la CSG des agents publics
    (``legislation/indemnite_compensatrice_csg.yaml``), telle que le Python la
    lit (:mod:`retraite_notionnelle.donnees.indemnite_csg`)."""
    from retraite_notionnelle.donnees.indemnite_csg import charger_indemnite_csg

    table = charger_indemnite_csg(DONNEES)
    return {
        "debut": table.debut,
        "familles": sorted(table.familles),
        "profils": sorted(table.profils),
        "annee_de_reference": table.annee_de_reference,
        "taux_hausse_csg": table.taux_hausse_csg,
        "coefficient": table.coefficient,
        "taux_ces": table.taux_ces,
        "plafond_ces_en_pss": table.plafond_ces_en_pss,
        "seuil_ces_annuel": table.seuil_ces_annuel,
        "taux_recrutes": table.taux_recrutes,
        "reevaluations": [
            {"annee": r.annee, "chaque_annee": r.chaque_annee, "sens": r.sens,
             "seulement_remuneres_fin_2017": r.seulement_remuneres_fin_2017}
            for r in table.reevaluations],
    }


def _primes_soumises_a_retenue() -> dict:
    """Les primes que la loi assujettit à la retenue pour pension, et les
    retenues supplémentaires de leur statut
    (``legislation/primes_soumises_a_retenue.yaml``), telles que le Python les
    lit (:mod:`retraite_notionnelle.donnees.primes`)."""
    from retraite_notionnelle.donnees.primes import charger_primes_soumises

    table = charger_primes_soumises(DONNEES)
    return {
        "primes": [
            {"code": p.code, "fiche": p.fiche, "statuts": sorted(p.statuts),
             "regime": p.regime,
             "taux": [[d.isoformat(), t] for d, t in p.taux],
             "integration": [[a, part] for a, part in p.integration]}
            for p in table.primes],
        "supplementaires": [
            {"statuts": sorted(s.statuts), "regime": s.regime, "motif": s.motif,
             "assiette": s.assiette,
             "taux": [[d.isoformat(), sal, emp] for d, sal, emp in s.taux]}
            for s in table.supplementaires],
    }


def _chomage_complementaires() -> dict:
    """Ce que les régimes complémentaires font d'une année de chômage
    (``legislation/chomage_complementaires.yaml``), tel que le Python le lit."""
    from retraite_notionnelle.donnees.chargement import charger_chomage_complementaires

    regles = charger_chomage_complementaires(DONNEES)
    return {
        "motifs": dict(regles.motifs),
        "plafond_salaire_reference": regles.plafond_salaire_reference,
        "validation_depuis": {code: [annee, mois]
                              for code, annee, mois in regles.validation_depuis},
        "validation_depuis_affiliations": {
            affiliation: [annee, mois]
            for affiliation, annee, mois in regles.validation_depuis_affiliations},
        "sans_validation": sorted(regles.sans_validation),
        "duree_minimale_jusqu": regles.duree_minimale_jusqu,
        "duree_minimale_jours": regles.duree_minimale_jours,
        "fne_plafond_salaire_reference": regles.fne_plafond_salaire_reference,
        "fne_plafond_depuis": regles.fne_plafond_depuis,
        "fin_indemnisation_duree_depuis": (
            None if regles.fin_indemnisation_duree_depuis is None
            else list(regles.fin_indemnisation_duree_depuis)),
        "solidarite_depuis": regles.solidarite_depuis,
        "solidarite_versement": regles.solidarite_versement,
        "solidarite_taux": {code: [taux, depuis]
                            for code, taux, depuis in regles.solidarite_taux},
        "assurance_part_cotisation": regles.assurance_part_cotisation,
        "assurance_participation_reversee": regles.assurance_participation_reversee,
        "participation": [list(palier) for palier in regles.participation],
    }


def _profil_salaire(fichier: str, cle: str) -> dict:
    """Profil salarial, groupé par sa première clé puis par tranche d'âge.

    Deux niveaux plutôt qu'une clé composite : JavaScript n'a pas de tuple, et
    une clé « 1962|Y26T30 » se recolle mal. Le portage lit donc
    ``paquet.profil_salaire_age["1962"]["Y26T30"]``.
    """
    from retraite_notionnelle.donnees.chargement import charger_table_csv

    table, _ = charger_table_csv(
        DONNEES / "reference" / "macro" / fichier, (cle, "tranche"),
        "salaire_relatif",
    )
    groupes: dict[str, dict[str, float]] = {}
    for (groupe, tranche), valeur in sorted(table.items()):
        groupes.setdefault(groupe, {})[tranche] = valeur
    return groupes


def _profil_salaire_secteur() -> dict:
    """Profil par secteur, à trois niveaux : section, vague, tranche d'âge."""
    from retraite_notionnelle.donnees.chargement import charger_table_csv

    table, _ = charger_table_csv(
        DONNEES / "reference" / "macro" / "profil_salaire_secteur.csv",
        ("secteur", "vague", "tranche"), "salaire_relatif",
    )
    groupes: dict[str, dict[str, dict[str, float]]] = {}
    for (section, vague, tranche), valeur in sorted(table.items()):
        groupes.setdefault(section, {}).setdefault(vague, {})[tranche] = valeur
    return groupes


def _table_par_generation(classe) -> dict:
    """Paramètre législatif indexé sur l'année de naissance."""
    # La clé s'écrit comme JavaScript l'écrirait : « 1951 » et non « 1951.0 »,
    # « 1951.5 » pour une génération que le texte coupe au 1er juillet. Le
    # portage relit ces clés par ``String(Number(cle))``, et une décimale de
    # trop les ferait manquer.
    return {(str(int(generation)) if float(generation).is_integer()
             else str(generation)): [valeur, int(fiabilite)]
            for generation, (valeur, fiabilite) in sorted(classe(DONNEES)._table.items())}


def _ages_surcote_regimes() -> dict:
    """Âge d'où un régime spécial compte la surcote, par table et par
    génération (``age_surcote_table``)."""
    ages = AgesSurcoteRegimes(DONNEES)
    return {
        table: {
            (str(int(generation)) if float(generation).is_integer()
             else str(generation)): [age, int(fiabilite)]
            for generation, (age, fiabilite) in sorted(lignes.items())
        }
        for table, lignes in sorted(ages._table.items())
    }


def _ages_regimes() -> dict:
    """Âges propres à un régime, par génération : ouverture, taux plein,
    fiabilité et, quand la table en écrit un, coefficient de minoration et âge
    au-delà duquel la majoration ne court plus."""
    from retraite_notionnelle.donnees.tables_du_droit import AgesRegimes

    ages = AgesRegimes(DONNEES)
    return {
        table: {
            (str(int(generation)) if float(generation).is_integer()
             else str(generation)): [ouverture, taux_plein, int(fiabilite),
                                     ages._decotes[table].get(generation),
                                     ages._surcotes[table].get(generation)]
            for generation, (ouverture, taux_plein, fiabilite)
            in sorted(lignes.items())
        }
        for table, lignes in sorted(ages._table.items())
    }


def _categorie_active() -> dict:
    """Âges de la catégorie active et de la super-active, par génération."""
    from retraite_notionnelle.donnees.tables_du_droit import AgesCategorieActive

    table = AgesCategorieActive(DONNEES)._table
    return {
        classement: {
            (str(int(generation)) if float(generation).is_integer()
             else str(generation)): [
                derogation.age_ouverture, derogation.age_annulation,
                derogation.services_requis, int(derogation.fiabilite),
                derogation.duree_requise,
            ]
            for generation, derogation in sorted(valeurs.items())
        }
        for classement, valeurs in sorted(table.items())
    }


def _durees_services_militaires(classe=None) -> dict:
    """Durée qui ouvre la pension militaire, par année d'atteinte ; ou, de
    ``classe``, l'âge anticipé ou minoré des emplois classés."""
    from retraite_notionnelle.donnees.tables_du_droit import DureesServicesMilitaires

    table = (classe or DureesServicesMilitaires)(DONNEES)._table
    return {
        categorie: {
            (str(int(annee)) if float(annee).is_integer() else str(annee)):
                [annees, int(fiabilite)]
            for annee, (annees, fiabilite) in sorted(valeurs.items())
        }
        for categorie, valeurs in sorted(table.items())
    }


def _minimum_contributif() -> dict:
    """Les montants datés du minimum contributif, de sa majoration et du
    plafond, à chaque date de revalorisation, et la fiche dont le moteur lit la
    règle de la date d'effet."""
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.tables_du_droit import MinimumContributif

    minimum = MinimumContributif(DONNEES, DonneesMacro(DONNEES))
    return {
        "montants": {mesure: [[jour, valeur, int(fiabilite)]
                              for jour, valeur, fiabilite in datees]
                     for mesure, datees in sorted(minimum._table.items())},
        "fiche": minimum.fiche(),
    }


def _revalorisation_de_mayotte() -> list:
    """Les coefficients des arrêtés de Mayotte de 2004 à 2012, [date d'effet,
    coefficient], sur les salaires portés au compte et les pensions servies
    (ordonnance n° 2002-411, article 13 ; `legislation/mayotte_revalorisation.csv`),
    que le moteur substitue à ceux du régime général sur ces dates."""
    import csv

    chemin = DONNEES / "reference" / "legislation" / "mayotte_revalorisation.csv"
    with chemin.open(encoding="utf-8") as flux:
        return sorted([ligne["date"], float(ligne["coefficient"])] for ligne in
                      csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))


def _minimum_de_mayotte() -> dict:
    """Les montants datés du minimum de pension des salariés de Mayotte et de
    sa majoration, en euros par an (décret n° 2003-589, article 15 ;
    `legislation/mayotte_minimum.csv`), que le moteur lit comme ceux du
    minimum contributif (`MinimumContributif`)."""
    import csv

    chemin = DONNEES / "reference" / "legislation" / "mayotte_minimum.csv"
    montants: dict[str, list] = {}
    with chemin.open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(l for l in flux if not l.lstrip().startswith("#")):
            montants.setdefault(ligne["mesure"], []).append([
                ligne["date"], float(ligne["valeur"]),
                int(Fiabilite.depuis_texte(ligne["fiabilite"]))])
    return {"montants": {mesure: sorted(datees) for mesure, datees in sorted(montants.items())}}


def _pension_majoree_reference() -> dict:
    """Les montants datés de la pension majorée de référence des non-salariés
    agricoles et des plafonds de son écrêtement, et la fiche dont le moteur lit
    la règle de la date d'effet."""
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.tables_du_droit import PensionMajoreeReference

    pmr = PensionMajoreeReference(DONNEES, DonneesMacro(DONNEES))
    return {
        "montants": {mesure: [[jour, valeur, int(fiabilite)]
                              for jour, valeur, fiabilite in datees]
                     for mesure, datees in sorted(pmr._table.items())},
        "fiche": pmr.fiche(),
    }


def _complement_differentiel_rco() -> dict:
    """Le SMIC net agricole horaire de chaque 1er janvier, que le complément
    différentiel de la RCO lit, et la fiche de sa règle."""
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.tables_du_droit import ComplementDifferentielRco

    complement = ComplementDifferentielRco(DONNEES, DonneesMacro(DONNEES))
    return {
        "smic_net": [[annee, valeur, int(fiabilite)]
                     for annee, (valeur, fiabilite) in sorted(complement.table().items())],
        "fiche": complement.fiche(),
    }


def _durees_requises_regimes() -> dict:
    """Durée requise propre à un régime spécial, par table et par génération,
    avec le mois (rang) à compter duquel chaque table vaut, l'âge auquel une
    table se lit, l'âge de liquidation à partir duquel elle vaut et celui avant
    lequel le droit doit s'ouvrir, quand elle en porte."""
    from retraite_notionnelle.donnees.tables_du_droit import DureesRequisesRegimes

    tables = DureesRequisesRegimes(DONNEES)
    return {
        table: {
            "depuis": tables._depuis[table],
            **({"age_de_lecture": tables._age_de_lecture[table]}
               if table in tables._age_de_lecture else {}),
            **({"age_minimum": tables._age_minimum[table]}
               if table in tables._age_minimum else {}),
            **({"ouverture_avant": tables._ouverture_avant[table]}
               if table in tables._ouverture_avant else {}),
            "lignes": {
                (str(int(generation)) if float(generation).is_integer()
                 else str(generation)): [trimestres, retranche, int(fiabilite)]
                for generation, (trimestres, retranche, fiabilite)
                in sorted(valeurs.items())
            },
        }
        for table, valeurs in sorted(tables._table.items())
    }


def _calendriers_duree_requise() -> dict:
    """Durée requise lue au mois où les conditions sont réunies (rang)."""
    from retraite_notionnelle.donnees.tables_du_droit import CalendriersDureeRequise

    return {
        nom: [[depuis, trimestres, int(fiabilite)]
              for depuis, trimestres, fiabilite in valeurs]
        for nom, valeurs in sorted(CalendriersDureeRequise(DONNEES)._table.items())
    }

def _durees_requises_fonction_publique() -> dict:
    """Durée de services de la fonction publique, 2004-2008, par année d'ouverture."""
    from retraite_notionnelle.donnees.tables_du_droit import DureesRequisesFonctionPublique

    return {
        str(annee): [trimestres, int(fiabilite)]
        for annee, (trimestres, fiabilite)
        in sorted(DureesRequisesFonctionPublique(DONNEES)._table.items())
    }


def _durees_requises_avant_soixante_ans() -> dict:
    """Durée des droits ouverts avant soixante ans, par règle et rang de mois."""
    from retraite_notionnelle.donnees.tables_du_droit import DureesRequisesAvantSoixanteAns

    return {
        regle: {str(rang): [trimestres, int(fiabilite)]
                for rang, (trimestres, fiabilite) in sorted(valeurs.items())}
        for regle, valeurs
        in sorted(DureesRequisesAvantSoixanteAns(DONNEES)._table.items())
    }


def _decote_fonction_publique() -> dict:
    """Barème de décote de l'article L. 14, par année d'ouverture du droit."""
    from retraite_notionnelle.donnees.tables_du_droit import DecoteFonctionPublique

    return {
        str(annee): [trimestres, coefficient, int(fiabilite)]
        for annee, (trimestres, coefficient, fiabilite)
        in sorted(DecoteFonctionPublique(DONNEES)._table.items())
    }


def _decote_ouvriers_etat() -> dict:
    """Barème de décote des ouvriers de l'État, par année d'ouverture du droit."""
    from retraite_notionnelle.donnees.tables_du_droit import DecoteOuvriersEtat

    return {
        str(annee): [trimestres, coefficient, int(fiabilite)]
        for annee, (trimestres, coefficient, fiabilite)
        in sorted(DecoteOuvriersEtat(DONNEES)._table.items())
    }


def _decote_regimes_speciaux() -> dict:
    """Barème de décote des régimes spéciaux, par année d'ouverture du droit."""
    from retraite_notionnelle.donnees.tables_du_droit import DecoteRegimesSpeciaux

    return {
        str(annee): [trimestres, coefficient, int(fiabilite)]
        for annee, (trimestres, coefficient, fiabilite)
        in sorted(DecoteRegimesSpeciaux(DONNEES)._table.items())
    }


def _minimum_garanti() -> dict:
    """Barème de l'article L. 17, point d'indice et montants servis."""
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.tables_du_droit import MinimumGaranti

    minimum = MinimumGaranti(DONNEES, DonneesMacro(DONNEES))
    return {
        "bareme": {
            str(annee): [indice, part, bas, haut, seuil, int(fiabilite), bonifications,
                         plancher]
            for annee, (indice, part, bas, haut, seuil, fiabilite, bonifications, plancher)
            in sorted(minimum._bareme.items())
        },
        "point_indice": {str(annee): [valeur, int(fiabilite)]
                         for annee, (valeur, fiabilite)
                         in sorted(minimum._point.items())},
        # Le point à chaque relèvement, depuis 1960 : le dernier traitement des fonctionnaires,
        # les pensions servies et les minimums d'avant 2004, le point calédonien d'avant 2010.
        "point_releves": [[*ligne[:5], int(ligne[5])] for ligne in minimum._point_releves],
        "montants": {str(annee): [valeur, int(fiabilite)]
                     for annee, (valeur, fiabilite)
                     in sorted(minimum._montants.items())},
        # Le traitement de l'indice 100 (article 7 du décret n° 85-1148) : celui
        # du premier alinéa, que le plafond des marins lit (R. 11, 3°), et celui
        # du second, pour le minimum garanti d'avant 2004.
        "indice_100": [[*ligne[:4], int(ligne[4])] for ligne in minimum._indice_100],
        "indice_100_du_minimum": [[*ligne[:4], int(ligne[4])]
                                  for ligne in minimum._indice_100_du_minimum],
    }


def _baremes_trimestre() -> dict:
    """Valeur du trimestre et coefficient de majoration, par date d'effet."""
    from retraite_notionnelle.calendrier import DateMois
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.tables_du_droit import BaremesTrimestre

    baremes = BaremesTrimestre(DONNEES, DonneesMacro(DONNEES))
    return {
        nom: [[date.annee, date.mois, valeur, coefficient, int(fiabilite)]
              for date, valeur, coefficient, fiabilite
              in ((DateMois.depuis_rang(rang), valeur, coefficient, fiabilite)
                  for rang, valeur, coefficient, fiabilite in baremes.lignes(nom))]
        for nom in baremes.noms()
    }


def _maximum_des_cultes() -> dict:
    """Les ancres du maximum de la pension des cultes, indexées par année."""
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.revalorisations import RevalorisationsPensions
    from retraite_notionnelle.donnees.tables_du_droit import MaximumDesCultes

    table = MaximumDesCultes(DONNEES, DonneesMacro(DONNEES),
                             RevalorisationsPensions(DONNEES))._table
    return {str(annee): [valeur, int(fiabilite)]
            for annee, (valeur, fiabilite) in sorted(table.items())}


def _cotisations_des_cultes() -> dict:
    """Les cotisations forfaitaires du régime des cultes de 1979 à 1997, par
    année : celle de l'assuré, celle de sa collectivité, et leur fiabilité."""
    from retraite_notionnelle.donnees.regimes import CotisationsDesCultes

    table = CotisationsDesCultes(DONNEES)._table
    return {str(annee): [assure, solidarite, int(fiabilite)]
            for annee, (assure, solidarite, fiabilite) in sorted(table.items())}


def _minimum_vieillesse_avant_2007() -> dict:
    """Le minimum vieillesse à deux étages, de 1941 à 2006 : par année, l'AVTS,
    l'allocation supplémentaire d'un et de deux allocataires, les plafonds d'une
    personne seule et d'un couple (``null`` quand le barème n'en a pas), et la
    fiabilité."""
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.minimum_vieillesse import MinimumVieillesse

    table = MinimumVieillesse(DONNEES, DonneesMacro(DONNEES))._deux_etages
    return {str(annee): [e.avts, e.supplementaire, e.supplementaire_menage, e.plafond,
                         e.plafond_couple, int(e.fiabilite)]
            for annee, e in sorted(table.items())}


def _minimum_vieillesse(couple: bool = False) -> dict:
    """Barème de l'ASPA par année : personne seule, ou couple d'allocataires."""
    from retraite_notionnelle.donnees.macro import DonneesMacro
    from retraite_notionnelle.donnees.minimum_vieillesse import MinimumVieillesse

    minimum = MinimumVieillesse(DONNEES, DonneesMacro(DONNEES))
    table = minimum._table_couple if couple else minimum._table
    return {str(annee): [valeur, int(fiabilite)]
            for annee, (valeur, fiabilite) in sorted(table.items())}


def _series_de_la_reversion() -> dict:
    """Le minimum de la réversion du régime général et le plafond de sa
    majoration de 11,1 %, par année : ``{nom: {annee: [valeur, fiabilité]}}``."""
    return {nom: {str(annee): [valeur, int(fiabilite)]
                  for annee, (valeur, fiabilite) in sorted(table.items())}
            for nom, table in Reversions(DONNEES).series().items()}


def _versions_des_fiches() -> dict:
    """Les fiches de la carte que le moteur lit, réduites à ce qu'il en lit :
    leurs dates qui décident, et chaque version avec ses bornes, son texte et
    ses paramètres (``noyau/versions.py``). Aujourd'hui, les trimestres des
    enfants, la réversion, l'invalidité et l'inaptitude, les carrières hors de
    France, dont chaque fiche dit aussi ses régimes, et les périodes que la
    carrière longue répute cotisées."""
    return (MajorationsPourEnfants(DONNEES).fiches() | Reversions(DONNEES).fiches()
            | Invalidites(DONNEES).fiches() | CarrieresHorsDeFrance(DONNEES).fiches()
            | CarriereLongue(DONNEES).fiches())


def _accords_internationaux() -> dict:
    """Le tableau des accords qui coordonnent les retraites françaises avec
    celles d'un autre État (domaine des carrières hors de France) : le
    contexte du site y contrôle l'État d'une période ou d'une pension
    étrangère, comme celui du Python."""
    return charger_accords_internationaux(DONNEES)


def _dossier_vocabulaire() -> Path:
    """Lire le vocabulaire dans le même jeu que les données du calcul."""
    return DONNEES / "reference" / "vocabulaire"


def _presomptions() -> dict:
    """Les présomptions du vocabulaire (docs/architecture.md, § 5.6) : ce que
    chacune dit et sa valeur. La chronologie du site en lit la valeur quand
    elle complète ce que la saisie ne dit pas, comme celle du Python la lit
    au vocabulaire."""
    return {nom: {"dit": presomption["dit"], "valeur": presomption["valeur"]}
            for nom, presomption in sorted(vocabulaire.presomptions(_dossier_vocabulaire()).items())}


def _sortes_d_evenement() -> dict:
    """Ce que chaque sorte d'événement appelle (docs/architecture.md, § 7.4) :
    ``liquider``, avec quel motif et quelle nature. L'échéancier du site le
    lit, comme celui du Python le lit au vocabulaire."""
    sortes = vocabulaire.valeurs(_dossier_vocabulaire())["listes"]["sortes_d_evenement"]["valeurs"]
    return {nom: {cle: sorte[cle] for cle in ("liquider", "motif", "nature") if cle in sorte}
            for nom, sorte in sorted(sortes.items())}


def _neutralisations() -> list[str]:
    """Ce qu'un calcul peut neutraliser (docs/architecture.md, § 4.8 et 6.4) :
    le contexte de la liquidation du site refuse le reste, comme celui du
    Python."""
    return sorted(vocabulaire.liste("neutralisations", _dossier_vocabulaire()))


def _univers() -> list[dict]:
    """Les six scénarios, chacun un univers de droit (docs/architecture.md,
    § 4.8), dans l'ordre de leurs numéros. Le site ne résout pas les couches :
    la fabrication l'a fait (§ 13.5), et il lit ce que le moteur en tire. Un
    paramètre qu'une couche lit dans un autre — le taux unique, dans
    ``taux_cotisation_liberal`` — y reste un renvoi, que le site lit sous ses
    propres réglages."""
    return [{"id": u.id, "numero": u.numero, "nom": u.nom, "couches": list(u.couches),
             "calcul": None if u.est_le_droit_reel else calcul_notionnel(u, None).donnees()}
            for u in univers_de_droit.charger().values()]


def _services_ouvrant_pension() -> dict:
    """Durée de services qui ouvre une pension, par régime spécial et par date
    de radiation : la condition de priorité de R. 173-15."""
    return {
        regime: [[depuis, annees, en_fonctions, int(fiabilite), age, en_service_au, pension_depuis]
                 for depuis, annees, en_fonctions, fiabilite, age, en_service_au, pension_depuis
                 in regles]
        for regime, regles in sorted(ServicesOuvrantPension(DONNEES)._table.items())
    }


def _surcote_parentale() -> list:
    """Surcote parentale : âge d'ouverture, taux, plafond, par période."""
    return [
        [debut, fin, age, taux, maximum, int(fiabilite)]
        for debut, fin, age, taux, maximum, fiabilite
        in SurcoteParentale(DONNEES)._table
    ]


def _majoration_enfants_points() -> dict:
    """Majoration pour enfants des points, par régime, période d'acquisition et
    années de service."""
    from retraite_notionnelle.donnees.tables_du_droit import MajorationsEnfantsPoints

    return {
        code: [[debut, fin, list(bareme), int(fiabilite), servi_debut, servi_fin]
               for debut, fin, bareme, fiabilite, servi_debut, servi_fin in lignes]
        for code, lignes in sorted(MajorationsEnfantsPoints(DONNEES)._table.items())
    }


def _sans_zeros(valeur: float) -> str:
    texte = f"{valeur:.3f}".rstrip("0").rstrip(".")
    return texte


def _surcote_baremes() -> list:
    """Barème daté de la surcote : une ligne par taux, par barème."""
    from retraite_notionnelle.donnees.tables_du_droit import SurcoteBaremes

    return [
        [bareme, debut, fin, rang, int(apres_65), taux, maximum, int(fiabilite), effet_depuis]
        for bareme, debut, fin, rang, apres_65, taux, maximum, fiabilite, effet_depuis
        in SurcoteBaremes(DONNEES)._lignes
    ]


def _hypotheses() -> dict:
    from retraite_notionnelle.donnees.macro import DonneesMacro

    contenu = charger_yaml(DONNEES / "reference" / "macro" / "hypotheses_projection.yaml")
    return {
        "annee_fin_projection": int(contenu.get("annee_fin_projection", 2100)),
        # La première année projetée en dépend : c'est là que l'emploi entre.
        "annee_derniere_observation": int(contenu["annee_derniere_observation"]),
        "scenario_par_defaut": contenu.get("scenario_par_defaut"),
        "facteurs_pib_cor": DonneesMacro(DONNEES).facteurs_pib_cor,
        "plafond_suit_salaire_moyen": bool(contenu.get("plafond_suit_salaire_moyen", True)),
        "scenarios": contenu.get("scenarios", {}),
        # Les hypothèses d'autres institutions, que le site ne propose pas,
        # mais que le portage nomme comme le Python (``DonneesMacro``).
        "jeux_de_reference": contenu.get("jeux_de_reference") or {},
        "trajectoire_emploi_par_defaut": contenu.get(
            "trajectoire_emploi_par_defaut", "constant"),
        "trajectoires_emploi": contenu.get("trajectoires_emploi", {}),
        "traitement_indiciaire": contenu.get("traitement_indiciaire"),
        "entree_fonction_publique": contenu.get("entree_fonction_publique") or [],
    }


def _courbe_taux_sans_risque() -> dict:
    """La dernière courbe publiée, telle que le pilier capitalisé la lit.

    Une seule date — la plus récente : le paquet sert le calcul, pas l'archive.
    Les courbes antérieures restent dans le fichier de référence, pour qui veut
    refaire un chiffre tel qu'il a été publié.
    """
    courbe = CourbeTauxSansRisque(DONNEES)
    return {
        "date": courbe.date,
        "maturites": list(courbe.maturites),
        "taux_continus": [courbe.zero_continu(m) for m in courbe.maturites],
        "fiabilite": int(courbe.fiabilite_publiee),
    }


def _constats() -> dict:
    """Les deux constats de la page Partager (action 189, étape 2), lus aux
    données : les crédits de l'État de 2026 pour les retraites de la SNCF et
    de la RATP (programme 198, ``pap_regimes_subventionnes.csv``), et
    l'excédent de trésorerie de la CNIEG que la CTA remplit, estimé par la CRE
    à la fin de 2025 (``excedent_cnieg.csv``). La carte n'écrit aucun montant
    à la main : elle les lit ici."""
    from retraite_notionnelle.donnees.chargement import charger_table_csv

    regimes = DONNEES / "reference" / "regimes"
    credits, _ = charger_table_csv(
        regimes / "pap_regimes_subventionnes.csv", ("annee", "regime", "poste"), "valeur")
    annee_credits = max(int(annee) for annee, regime, poste in credits
                        if regime == "sncf" and poste == "credits_etat_meur")
    excedents, _ = charger_table_csv(
        regimes / "excedent_cnieg.csv", ("annee", "poste"), "montant_md")
    # L'estimation de la fin d'année passée, non la prévision de 2030.
    annee_excedent = 2025
    return {
        "credits_etat_sncf_ratp": {
            "annee": annee_credits,
            "sncf_meur": credits[(str(annee_credits), "sncf", "credits_etat_meur")],
            "ratp_meur": credits[(str(annee_credits), "ratp", "credits_etat_meur")],
        },
        "excedent_cnieg": {
            "annee": annee_excedent,
            "montant_md": excedents[(str(annee_excedent), "excedent_tresorerie")],
        },
    }


def _frais_epargne_retraite() -> dict:
    """Le barème de frais du PER, avec de quoi le citer sur la page Données."""
    frais = FraisEpargneRetraite(DONNEES)
    return {
        "annee_reference": frais.annee_reference,
        "publication": frais.publication,
        "fiabilite": int(frais.fiabilite),
        "postes": {
            cle: {
                "valeur": poste.valeur,
                "valeur_retenue": poste.valeur_retenue,
                "paliers": [list(palier) for palier in poste.paliers],
                "assiette": poste.assiette,
                "libelle": poste.libelle,
                "note": poste.note,
            }
            for cle, poste in sorted(frais.postes.items())
        },
    }


def _prelevements_remuneration() -> dict:
    """Les prélèvements hors retraite — ce qui sépare un brut d'un net.

    Passe par le chargeur du modèle, comme tout le reste : les segments y sont
    déjà développés depuis la forme cumulative du fichier, si bien que le
    portage n'a pas à refaire cette conversion — donc pas à la refaire
    autrement. Le paquet porte les QUATRE PROFILS, le portage choisissant le
    sien comme le modèle choisit le sien.
    """
    prelevements = charger_prelevements(DONNEES)

    def segments(suite) -> list:
        return [{"bas": s.bas_en_plafonds, "haut": s.haut_en_plafonds,
                 "taux": s.taux} for s in suite]

    def progressif(bareme) -> dict | None:
        if bareme is None:
            return None
        return {
            "jusqu_en_plafonds": bareme.jusqu_en_plafonds,
            "paliers": [{"en_plafonds": seuil, "taux": taux}
                        for seuil, taux in bareme.paliers],
        }

    def reduction(bareme) -> dict | None:
        if bareme is None:
            return None
        return {
            "libelle": bareme.libelle,
            "plafond_en_smic": bareme.plafond_en_smic,
            "puissance": bareme.puissance,
            "taux_minimum": bareme.taux_minimum,
            "coefficient_maximal": bareme.coefficient_maximal,
            "composantes": dict(sorted(bareme.composantes.items())),
            "composantes_retraite": list(bareme.composantes_retraite),
        }

    def lodeom(exoneration) -> dict:
        return {
            "libelle": exoneration.libelle,
            "coefficient_maximal": exoneration.coefficient_maximal,
            "composantes": dict(sorted(exoneration.composantes.items())),
            "composantes_retraite": list(exoneration.composantes_retraite),
            "smic_horaire_de_reference": exoneration.smic_horaire_de_reference,
            "taux_reduits": [
                {"poste": reduit.poste, "taux": reduit.taux,
                 "jusqu_en_smic_de_reference": reduit.jusqu_en_smic_de_reference}
                for reduit in exoneration.taux_reduits],
            "baremes": {
                code: {"code": bareme.code, "libelle": bareme.libelle,
                       "seuil_total": bareme.seuil_total,
                       "seuil_de_sortie": bareme.seuil_de_sortie,
                       "palier_jusqu_en_smic": bareme.palier_jusqu_en_smic}
                for code, bareme in exoneration.baremes.items()},
        }

    def profil(fiche) -> dict:
        contenu = {
            "code": fiche.code,
            "libelle": fiche.libelle,
            "libelle_assiette": fiche.libelle_assiette,
            "libelle_net": fiche.libelle_net,
            "cout_du_travail": fiche.cout_du_travail,
            "incidence": fiche.incidence.value,
            "annee": fiche.annee,
            "fiabilite": int(fiche.fiabilite),
            "csg_deductible": fiche.csg_deductible,
            "csg_imposable": fiche.csg_imposable,
            "crds": fiche.crds,
            "abattement_frais": segments(fiche.abattement_frais),
            "postes": [
                {
                    "code": poste.code,
                    "libelle": poste.libelle,
                    "retraite": poste.retraite,
                    "dans_la_reduction_generale": poste.dans_la_reduction_generale,
                    "taux_dans_la_reduction": poste.taux_dans_la_reduction,
                    "cadres_seulement": poste.cadres_seulement,
                    "due_au_dela_de_un_plafond": poste.due_au_dela_de_un_plafond,
                    "progressif": progressif(poste.progressif),
                    "salarie": segments(poste.salarie),
                    "employeur": segments(poste.employeur),
                    # Les familles d'indépendants qui le doivent, quand il
                    # n'est pas celui de tous : l'indemnité journalière.
                    "familles": None if poste.familles is None else sorted(poste.familles),
                    # La complémentaire santé (L. 911-7) : son année, son
                    # forfait en part du plafond, que la saisie peut régler,
                    # et sa part patronale dans l'assiette de la CSG.
                    "depuis": poste.depuis,
                    "jusqu_en": poste.jusqu_en,
                    "forfait_salarie": poste.forfait_salarie,
                    "forfait_employeur": poste.forfait_employeur,
                    "reglable_par_la_saisie": poste.reglable_par_la_saisie,
                    "dans_l_assiette_csg": poste.dans_l_assiette_csg,
                    # Les régimes qui la rendent due : la CEG et la CET, à
                    # l'Agirc-Arrco et à ses voisins.
                    "due_avec": sorted(poste.due_avec),
                }
                for poste in fiche.postes
            ],
            "reduction_generale": reduction(fiche.reduction_generale),
            # L'abattement de l'assiette sociale de l'indépendant (L. 136-3).
            "assiette_abattue": (
                None if fiche.abattement_assiette is None else {
                    "depuis": fiche.abattement_assiette.depuis,
                    "taux": fiche.abattement_assiette.taux,
                    "plancher_en_plafonds": fiche.abattement_assiette.plancher_en_plafonds,
                    "plafond_en_plafonds": fiche.abattement_assiette.plafond_en_plafonds,
                }),
        }
        # La Lodeom, outre-mer, à la place de la réduction générale : seul le
        # profil qui en a une la porte, et le portage lit son absence comme
        # celle de l'exonération.
        if fiche.lodeom is not None:
            contenu["lodeom"] = lodeom(fiche.lodeom)
        return contenu

    return {
        "annee": prelevements.annee,
        "fiabilite": int(prelevements.fiabilite),
        "profils": {code: profil(fiche)
                    for code, fiche in sorted(prelevements.profils.items())},
        # Ce qu'on paie une fois retraité, et non plus en travaillant : c'est
        # lui qui permet au site d'écrire une pension NETTE, donc de la
        # comparer à un salaire net plutôt qu'à côté de lui.
        "pensions": {
            "csg_taux_plein": prelevements.pensions.csg_taux_plein,
            "crds": prelevements.pensions.crds,
            "casa": prelevements.pensions.casa,
            "csg_affectee_vieillesse":
                prelevements.pensions.csg_affectee_vieillesse,
            # La cotisation maladie des complémentaires : son taux, et les
            # régimes qui la prélèvent, triés pour que le paquet ne dépende
            # pas de l'ordre d'un ensemble.
            "maladie_complementaire": {
                "taux": prelevements.pensions.maladie_complementaire,
                "regimes": sorted(prelevements.pensions.regimes_maladie),
            },
            "bareme_csg": [
                {"libelle": tranche.libelle, "taux": tranche.taux,
                 "revenu_fiscal_maximum": tranche.revenu_fiscal_maximum,
                 "majoration_demi_part": tranche.majoration_demi_part,
                 "maximum_inclus": tranche.maximum_inclus,
                 "crds": tranche.crds, "casa": tranche.casa,
                 "maladie": tranche.maladie}
                for tranche in prelevements.pensions.bareme_csg
            ],
            "abattement_pensions": {
                "taux": prelevements.pensions.abattement_taux,
                "minimum_par_pensionne": prelevements.pensions.abattement_minimum,
                "maximum_par_foyer": prelevements.pensions.abattement_maximum,
            },
            "non_residents": {
                "regime_general": prelevements.pensions.non_residents_regime_general,
                "complementaires": prelevements.pensions.non_residents_complementaires,
                "regimes_generaux": sorted(prelevements.pensions.regimes_generaux),
                "duree_minimale_trimestres":
                    prelevements.pensions.non_residents_duree_minimale,
            },
            # La cotisation maladie des pensions de la SNCF et des mines, et
            # ses taux du non-résident de L. 131-9.
            "maladie_regimes_speciaux": [
                {"serie": special.serie, "taux": special.taux,
                 "plafond_annuel": special.plafond_annuel, "annee": special.annee,
                 "regimes": sorted(special.regimes),
                 "taux_non_resident": special.taux_non_resident,
                 "taux_non_resident_au_dela": special.taux_non_resident_au_dela}
                for special in prelevements.pensions.regimes_speciaux
            ],
        },
    }


def _inventaire() -> list:
    """Tous les régimes, calculés ou non, tels que la page « Données » les liste."""
    return [ligne.dictionnaire() for ligne in charger_inventaire(DONNEES)]


def _gestionnaires() -> dict:
    """Les organismes qui gèrent les régimes, que la page Méthode joint à
    l'inventaire : leur nom, et à qui chacun confie sa gestion (action 188) ;
    leurs dates et leurs retraités, pour la page « Les régimes de retraite » (action 193)."""
    from retraite_notionnelle.donnees.caisses_du_site import retraites_des_organismes

    retraites = retraites_des_organismes(DONNEES)
    return {
        code: {"nom": organisme.nom, "operateur": organisme.operateur,
               "creation": organisme.creation, "fin": organisme.fin,
               "dates_de_ses_regimes": organisme.dates_de_ses_regimes or None,
               "nature": organisme.nature,
               "retraites": retraites.get(code)}
        for code, organisme in charger_gestionnaires(DONNEES).items()
    }


def _avantages() -> dict:
    """Les trente-neuf avantages non contributifs, et les familles qui les rangent.

    C'est une DONNÉE et non un résultat : la frise de la page « Avantages » ne
    suppose aucun calcul, et c'est ce qui la rend sûre là où les masses de la
    même page sont des planchers. Le portage la relit telle quelle.
    """
    inventaire = charger_avantages(DONNEES)
    return {
        "familles": [
            {"code": famille.code, "libelle": famille.libelle, "quoi": famille.quoi}
            for famille in inventaire.familles
        ],
        "avantages": [avantage.dictionnaire() for avantage in inventaire.avantages],
    }



def _frontiere() -> dict:
    """Le versant `cotisation` de la frontière — chiffré une fois, ici.

    C'est une DÉRIVÉE, non une donnée brute : le produit du taux déplafonné par
    l'assiette de l'Urssaf. Le portage la relit au lieu de la recalculer, et un
    témoin vérifie que les deux disent la même chose. C'est la règle du dépôt —
    un chiffre qui dépend de la porte par laquelle on entre n'est pas un
    chiffre —, appliquée au moins cher : il n'y a ici aucun modèle à porter,
    seulement un produit déjà fait.
    """
    from retraite_notionnelle.frontiere import charger_frontiere

    return charger_frontiere(DONNEES).dictionnaire()


def _bilan(contexte=None, paquet: bytes | None = None) -> dict:
    """Le bilan des quatre systèmes comparés, année par année, en part de PIB.

    C'est la seule entrée du paquet qui coûte un calcul complet — dix-huit
    secondes : le coefficient d'équilibre d'un système est un rapport de
    masses, et une masse suppose la grille des cas types simulée sous chaque
    système et pondérée par les effectifs. La page des résultats en a besoin
    pour dire ce que les comptes financent de la pension qu'elle affiche, et
    elle ne peut pas le calculer chez le lecteur : d'où cette table.

    « Pourquoi changer » et « Partager » la lisent aussi, depuis le 7 octobre
    2026 : elles ne prennent aucun réglage, et refaisaient le coût entier chez
    le lecteur — cinq secondes — pour en lire quelques chiffres. La table porte
    donc aussi la dépense et le PIB de chaque année, et les trois carrières
    d'exemple de « Pourquoi changer ».

    Elle est calculée sous les réglages de RÉFÉRENCE, et ``donnees/bilan.py``
    dit ce que ce figeage coûte et ce qu'il ne coûte pas. La grille des cas
    types et les trois carrières d'exemple se simulent par le portage, sur
    ``paquet`` — les octets d'un paquet de données ; sans lui, sur
    ``moteur/donnees.json``.
    """
    from retraite_notionnelle import pont
    from retraite_notionnelle.contexte import Contexte
    from retraite_notionnelle.web.site import module

    # ``contexte`` n'est pas une option de commodité : c'est ce qui permet au
    # test du paquet de réutiliser le coût que d'autres tests du même module
    # ont déjà calculé, au lieu de payer les dix-huit secondes une seconde
    # fois. Il doit porter les réglages de RÉFÉRENCE, comme celui-ci.
    contexte = contexte or Contexte()
    solde = contexte.cout().solde
    assiette = contexte.assiette()
    # Les systèmes que le site compare : c'est lui qui les choisit, dans son
    # texte (``SCENARIOS_MONTRES`` de ``moteur/js/pages.js``), et le bilan les suit.
    scenarios = list(module("pages").SCENARIOS_MONTRES)
    # Le PIB de la dernière année PUBLIÉE, et elle seule : au-delà, un montant
    # en milliards ne serait qu'une hypothèse de croissance déguisée en
    # observation. C'est ce qui permet à la page de dire un manque de 2070 en
    # euros — « au PIB d'aujourd'hui », et elle l'écrit.
    publiees = [ligne for ligne in solde.annees if ligne.pib > 0.0]
    # L'ENGAGEMENT ACQUIS, à la dernière date qu'Eurostat transmette : c'est
    # par elle que le chiffre du dépôt et celui du tableau 29 se comparent, et
    # la choisir ailleurs comparerait deux millésimes. Douze secondes de plus,
    # pour la même raison que le reste de cette table : la page ne peut pas
    # sommer quatre-vingts années de flux chez le lecteur. Sur la grille que
    # le coût vient de simuler, et que la mémoire des calculs garde : vingt
    # secondes de moins que de la simuler ici une seconde fois (action 135).
    from retraite_notionnelle import memoire
    from retraite_notionnelle.cout import calculer_engagements

    comptes = contexte.comptes()
    annee_engagement = comptes.annees_engagements()[-1]
    engagement = calculer_engagements(
        contexte.simulateur(), contexte.depenses(), contexte.population(),
        annee_engagement, scenarios,
        grille_simulee=memoire.grille_du_cout(contexte.base))
    # LES ÉCARTS MÉDIANS DE LA GRILLE, que l'accueil écrit en réponse à « ma
    # retraite va-t-elle baisser ? ». Pour la même raison : l'accueil ne
    # simule rien, et il se rend toujours sous les réglages de référence, ceux
    # de cette table. Le portage simule la grille, comme celle des agrégats
    # (action 161, étape 5) : le Python fixe l'âge de chaque départ et écarte
    # ce que le droit écarte, node simule, au bit près du moteur Python.
    from dataclasses import asdict

    from retraite_notionnelle.castypes import cases_de_la_grille, ecarts_medians

    scenario = "notionnel_liberal"
    options, _ = cases_de_la_grille(contexte.simulateur(), paquet=paquet)
    grille, _ = pont.carrieres([{"cle": f"{code}|{generation}", "options": carriere}
                                for (code, generation), carriere in options.items()],
                               [scenario], paquet)
    ecarts = ecarts_medians(grille.values(), scenario)
    # LES TROIS CARRIÈRES D'EXEMPLE DE « POURQUOI CHANGER », pour la même
    # raison encore : la page ne prend aucun réglage, et ses trois simulations
    # coûtaient une seconde au lecteur. La saisie vient du site
    # (``saisieRisque`` de ``moteur/js/pages.js``), et la table la garde avec
    # chaque exemple : une page qui en demande une autre n'y trouve rien, et
    # simule. Le portage les simule comme le site simule une saisie.
    from retraite_notionnelle.donnees.bilan import SCENARIO_FINANCE, exemple_de

    pages = module("pages")
    saisies = [dict(pages.saisie_risque(niveau, profil))
               for _, niveau, profil in pages.NIVEAUX_RISQUE]
    lus, refus = pont.saisies([{"cle": str(rang), "saisie": saisie}
                               for rang, saisie in enumerate(saisies)],
                              [SCENARIO_FINANCE], paquet)
    if refus:
        raise ValueError(f"le portage refuse des carrières d'exemple : {refus}")
    exemples = [asdict(exemple_de(saisie, lus[str(rang)]))
                for rang, saisie in enumerate(saisies)]
    return {
        "ecarts_medians": asdict(ecarts),
        "exemples_risque": exemples,
        "engagements": {
            "annee": engagement.annee,
            "horizon": engagement.horizon,
            "scenarios": {s: engagement.part_pib(s) for s in scenarios},
            "retraites": engagement.retraites,
            "actifs": engagement.actifs,
            "hors_projection": engagement.hors_projection,
            "sensibilite": [{"ecart": ecart, "part_pib": part}
                            for ecart, part in engagement.sensibilite()],
            "publie": comptes.engagements(annee_engagement),
        },
        "premiere_annee_projetee": solde.premiere_annee_projetee,
        "annee_assiette": assiette.derniere_annee,
        "part_pib_assiette": assiette.part_pib(assiette.derniere_annee),
        "annee_pib": publiees[-1].annee if publiees else 0,
        "pib": publiees[-1].pib if publiees else 0.0,
        "annees": [
            {
                "annee": ligne.annee,
                "projete": ligne.projete,
                "part_contributive": ligne.part_contributive,
                "coefficients": {s: ligne.coefficient(s) for s in scenarios},
                "soldes": {s: ligne.solde(s) for s in scenarios},
                "ressources": {s: ligne.ressources_de(s) for s in scenarios},
                "depenses": {s: ligne.depense(s) for s in scenarios},
                # Nul au-delà de la dernière année publiée, comme dans le solde.
                "pib": ligne.pib,
            }
            for ligne in solde.annees
        ],
    }


#: Les hypothèses que la page Coût compare, pour chaque composante de la
#: projection démographique, dans l'ordre de son tableau.
HYPOTHESES = ("basse", "centrale", "haute")


def _variantes(base) -> dict[tuple[str, str], functools.partial]:
    """Le coût sous chaque hypothèse que la page Coût compare à celle de
    ``base`` : l'espérance de vie de l'INSEE (action 138, étape 7), puis la
    fécondité et les migrations, que le diviseur ne lit pas. Six calculs que
    ``memoire`` garde, et qui ne se lisent pas l'un l'autre."""
    from retraite_notionnelle import memoire

    return {
        **{("esperance_vie", hypothese): functools.partial(
            memoire.cout, base.avec(hypothese_esperance_vie=hypothese))
           for hypothese in HYPOTHESES if hypothese != base.hypothese_esperance_vie},
        **{(composante, hypothese): functools.partial(
            memoire.cout, base, demographie=f"{composante}_{hypothese}")
           for composante in ("fecondite", "migrations")
           for hypothese in HYPOTHESES if hypothese != "centrale"},
    }


def calculs_lourds(base) -> list[functools.partial]:
    """Ce que le bilan et les agrégats demandent de plus long : le coût central,
    que presque tout attend, les avantages, la comparaison du coût au COR, puis
    les variantes. :func:`main` les fait d'avance, ensemble
    (``memoire.d_avance``)."""
    from retraite_notionnelle import memoire

    return [functools.partial(memoire.cout, base), functools.partial(memoire.avantages, base),
            functools.partial(memoire.cout, base, comparaison=True), *_variantes(base).values()]


def _agregats(contexte=None, paquet: bytes | None = None) -> dict:
    """Ce que les trois pages qui agrègent lisent du modèle, sous la référence.

    Coût, Carrières types et Droits non cotisés se calculaient chez le
    lecteur, sous les réglages de l'adresse, par le portage JavaScript du
    coût : de trois à huit secondes à la première visite. Elles ne montrent
    plus que la référence depuis le 11 octobre 2026 (action 150), et ce
    qu'elles lisent d'une règle du modèle est calculé ici, une fois.
    ``donnees/agregats.py`` dit ce que la table porte, et ce qu'elle laisse au
    paquet.

    Les systèmes sont ceux que le site compare (``SCENARIOS_MONTRES`` de
    ``moteur/js/pages.js``), comme dans le bilan. La grille des carrières
    types et les départs du classement se calculent par le portage, sur
    ``paquet`` — les octets d'un paquet de données ; sans lui, sur
    ``moteur/donnees.json``.
    """
    from retraite_notionnelle.avantages import (
        LIBELLES_MOTIFS, LIGNES_LUES, MOTIFS, NEUTRALISATIONS,
    )
    from retraite_notionnelle.castypes import (
        CAS_TYPES, GENERATIONS, ages_de_la_grille, cases_de_la_grille,
    )
    from retraite_notionnelle.contexte import Contexte
    from retraite_notionnelle.cout import (
        COMPOSANTE_GARANTIE, calculer_dette, masse_du_scenario, taux_tva_requis,
    )
    from retraite_notionnelle.donnees.tva import AssietteTva
    from retraite_notionnelle.bilan_compte import Reserves, bilans_gardes
    from retraite_notionnelle.donnees.agregats import (
        figer_avantages, figer_bilan_compte, figer_cas_types, figer_cout, figer_departs,
        figer_leviers, figer_variantes,
    )
    from retraite_notionnelle.leviers import leviers_du_modele
    from retraite_notionnelle import memoire, pont
    from retraite_notionnelle.web.site import module

    contexte = contexte or Contexte()
    simulateur = contexte.simulateur()
    pages = module("pages")
    compares = [scenario for scenario in pages.SCENARIOS_MONTRES if scenario != "actuel"]
    # LA GRILLE DE CARRIÈRES TYPES, ET LES DEUX DÉPARTS QUE COMPARE DROITS NON
    # COTISÉS : le cas type actif, et la même carrière déclassée, partis au
    # même âge, que la page choisit (``CLASSEMENT_COMPARE``). Le portage les
    # simule (action 161, étape 5) : le Python fixe l'âge de chaque départ et
    # écarte les cases que le droit écarte, node calcule le reste, au bit près
    # du moteur Python, ce que ``test_agregats.py`` exige.
    options, echecs = cases_de_la_grille(simulateur, paquet=paquet)
    demandes = [{"cle": f"{code}|{generation}", "options": carriere}
                for (code, generation), carriere in options.items()]
    classement = pages.CLASSEMENT_COMPARE
    cas = next(cas for cas in CAS_TYPES if cas.code == classement["cas"])
    affiliations = (cas.affiliation, classement["declassement"])
    demandes += [{"cle": f"classement|{generation}|{affiliation}",
                  "options": {**cas.options(generation, classement["age"]),
                              "affiliation": affiliation}}
                 for generation in classement["generations"] for affiliation in affiliations]
    lus, refus = pont.carrieres(demandes, compares, paquet)
    for cle, motif in refus.items():
        if cle.startswith("classement|"):
            raise ValueError(f"le portage refuse le départ {cle} du classement : {motif}")
        code, generation = cle.split("|")
        echecs[(code, int(generation))] = motif
    grille = {(code, generation): lus[f"{code}|{generation}"]
              for code, generation in options if f"{code}|{generation}" in lus}
    departs = {
        generation: figer_departs(*(lus[f"classement|{generation}|{affiliation}"]
                                    for affiliation in affiliations))
        for generation in classement["generations"]
    }
    # LA DETTE SOUS UN TAUX DÉCALÉ, dans les deux sens : la page Coût cite ce
    # qu'un point de taux de plus ou de moins ferait du stock à l'horizon
    # (``ECART_TAUX_DETTE``).
    # La page y compare aussi la trajectoire du modèle à celle du COR.
    cout = memoire.cout(contexte.base, comparaison=True)
    ecart = pages.ECART_TAUX_DETTE
    decalees = {decalage: calculer_dette(cout.solde, cout.avenir, simulateur.courbe_taux,
                                         decalage)
                for decalage in (-ecart, ecart)}
    variantes = {cle: calcul() for cle, calcul in _variantes(contexte.base).items()}
    reserves = Reserves.charger(contexte.base.racine_donnees)
    return {
        # LE COÛT AGRÉGÉ : le passé et l'avenir de chaque système, le bilan
        # de chaque année et la dette qu'il accumule. La page Coût le lit en
        # entier, la cascade de chaque année que son sélecteur offre comprise.
        "cout": figer_cout(cout, list(pages.SCENARIOS_MONTRES), list(pages.SYSTEMES_BILAN),
                           COMPOSANTE_GARANTIE, masse_du_scenario, decalees,
                           taux_tva_requis(cout.solde, contexte.base, AssietteTva(DONNEES)),
                           comptes=contexte.comptes()),
        # LA GRILLE DE CARRIÈRES TYPES : treize cas, sept générations, et
        # l'âge où chacun part. La page la montre telle quelle.
        "cas_types": figer_cas_types(grille, echecs,
                                     ages_de_la_grille(simulateur, paquet=paquet),
                                     CAS_TYPES, GENERATIONS, compares),
        # CE QUE COÛTENT LES AVANTAGES NON CONTRIBUTIFS, année par année, que
        # Droits non cotisés montre et que Coût cite.
        "avantages": figer_avantages(contexte.avantages(), LIGNES_LUES, NEUTRALISATIONS,
                                     {motif: LIBELLES_MOTIFS[motif] for motif in MOTIFS}),
        "classement": {
            "cas": classement["cas"], "age": classement["age"],
            "declassement": classement["declassement"], "departs": departs,
        },
        # LE COÛT SOUS LES TROIS HYPOTHÈSES D'ESPÉRANCE DE VIE DE L'INSEE
        # (action 138, étape 7) : la page Coût, calculée sous la centrale,
        # dit dans un tableau ce que les deux variantes en déplacent. Et sous
        # les variantes de fécondité et de migrations : la même table.
        **{composante: figer_variantes(
            {hypothese: variantes.get((composante, hypothese), cout)
             for hypothese in HYPOTHESES},
            list(pages.SCENARIOS_MONTRES), pages.ANNEES_ESPERANCE_VIE)
           for composante in ("esperance_vie", "fecondite", "migrations")},
        # LE BILAN DU COMPTE, À LA MANIÈRE SUÉDOISE (action 138, étape 19) : ce
        # que chaque système doit au titre des droits acquis, et ce que ses
        # cotisations et ses réserves peuvent porter, à la dernière année dont
        # le COR publie les réserves. Sur la grille que le coût a simulée ;
        # ``memoire`` le garde.
        "bilan_compte": figer_bilan_compte(
            bilans_gardes(contexte, reserves.derniere_annee(), list(pages.SCENARIOS_MONTRES)),
            reserves.rendement(reserves.derniere_annee())),
        # LES LEVIERS DE L'ÉQUILIBRE, À LA MANIÈRE DU COR (action 138, étape
        # 3) : ce que la pension, le taux de prélèvement ou l'âge devrait
        # faire, seul, pour équilibrer chaque système chaque année, et
        # l'ajustement immédiat qui l'équilibrerait en moyenne jusqu'à chaque
        # horizon du COR. Lus sur le bilan du coût, que ``memoire`` garde. Puis
        # LE SOLVEUR INVERSE (action 138, étape 10) : les mêmes leviers pour
        # chaque solde que la page propose de viser, aux années où elle les
        # montre.
        "leviers": figer_leviers({
            scenario: leviers_du_modele(contexte.base, scenario,
                                        soldes_vises=tuple(pages.SOLDES_VISES),
                                        annees_visees=tuple(pages.ANNEES_LEVIERS))
            for scenario in pages.SCENARIOS_MONTRES}),
    }


def construire_agregats(contexte=None, paquet: bytes | None = None) -> bytes:
    """La table des pages qui agrègent, écrite dans ``data/derive/``, chaque
    élément sur sa ligne (``json_en_lignes``) ; le portage en calcule une part
    sur ``paquet`` (:func:`_agregats`).

    Un NaN ne passerait pas : le JSON ne l'écrit pas, et le navigateur
    refuserait le paquet entier. Mieux vaut que la fabrication s'arrête ici.
    """
    table = _agregats(contexte, paquet)
    json.dumps(table, allow_nan=False)
    return (json_en_lignes(table) + "\n").encode("utf-8")


def construire_bilan(contexte=None, paquet: bytes | None = None) -> bytes:
    """La table figée, écrite dans ``data/derive/`` et relue par le modèle ;
    le portage en simule une part sur ``paquet`` (:func:`_bilan`).

    Chaque année sur sa ligne (``json_en_lignes``) : le diff d'un changement
    montre les années qu'il déplace.
    """
    return (json_en_lignes(_bilan(contexte, paquet)) + "\n").encode("utf-8")

def construire(bilan: bytes, agregats: bytes) -> bytes:
    """Paquet complet, à contenu identique pour des données identiques.

    ``bilan`` est le contenu de ``data/derive/equilibre.json``, et ``agregats``
    celui de ``data/derive/agregats.json``, passés plutôt que relus :
    ``--verifier`` ne doit rien écrire, et les fichiers doivent porter les
    mêmes octets que le paquet.
    """
    paquet = {
        "version": VERSION,
        "series": _series(),
        "smic_horaire_releve": _smic_horaire_releve(),
        "smic_horaire_releves": [list(r) for r in lire_smic_releves(DONNEES)],
        "assiette_avpf": _assiette_avpf(),
        "hypotheses": _hypotheses(),
        "courbe_taux_sans_risque": _courbe_taux_sans_risque(),
        "frais_epargne_retraite": _frais_epargne_retraite(),
        "constats": _constats(),
        "prelevements_remuneration": _prelevements_remuneration(),
        "quotients": _quotients(),
        "quotients_projetes": _quotients(projetes=True),
        "quotients_projetes_variantes": _quotients_variantes(),
        "calibrations": _calibrations(),
        "populations": _populations(),
        "regimes": _regimes(),
        "inventaire": _inventaire(),
        "gestionnaires": _gestionnaires(),
        "frontiere": _frontiere(),
        "avantages": _avantages(),
        "affiliations": _affiliations(),
        "valeurs_point": _valeurs_point(),
        "valeurs_service_datees": _valeurs_service_datees(),
        "prolongement_points": _prolongement_points(),
        "conventions_points": _conventions_points(),
        "taux_moyens": _taux_moyens(),
        "rendements_points": _rendements(),
        "conversions_points": _conversions_points(),
        "classes_cotisation": _classes_cotisation(),
        "classes_cotisation_regles": _classes_cotisation_regles(),
        "salaires_forfaitaires": _salaires_forfaitaires(),
        "durees_requises_regimes": _durees_requises_regimes(),
        "calendriers_duree_requise": _calendriers_duree_requise(),
        "durees_proratisation": _table_par_generation(DureesProratisation),
        "revalorisation_salaires": _revalorisation_salaires(),
        "revalorisation_salaires_anciennes": _revalorisation_salaires(anciennes=True),
        "revalorisation_cotisations_1930_1944": _revalorisation_cotisations(),
        "revalorisation_pensions": _revalorisation_pensions(),
        # L'âge légal n'est plus une table du paquet : le moteur le lit dans
        # les versions de sa fiche (``fiches_datees``,
        # ``age_legal_par_generation``, note de décision 0009), et, sous un
        # droit contrefactuel, dans la fiche que sa pile de couches a résolue
        # (``droits_contrefactuels``).
        "ages_surcote_regimes_speciaux": _table_par_generation(AgesSurcoteRegimesSpeciaux),
        "ages_surcote_regimes": _ages_surcote_regimes(),
        # L'âge du taux plein non plus : le moteur le lit dans les versions de
        # sa fiche (``age_annulation_decote``, note de décision 0009, étape 3).
        "ages_regimes": _ages_regimes(),
        "categorie_active": _categorie_active(),
        "durees_services_militaires": _durees_services_militaires(),
        "durees_services_actifs": _durees_services_militaires(DureesServicesActifs),
        "ages_jouissance_militaire": _table_par_generation(AgesJouissanceMilitaire),
        "coefficients_minoration": _table_par_generation(CoefficientsMinoration),
        "annees_salaire_reference": _table_par_generation(AnneesSalaireReference),
        "annees_revenu_annuel_moyen_independants": _table_par_generation(
            AnneesRevenuAnnuelMoyenIndependants),
        "fiches_datees": FichesDatees(DONNEES).fiches(),
        "droits_contrefactuels": droits_contrefactuels.pour_le_paquet(
            FichesDatees(DONNEES).fiches(), DONNEES),
        "periodes_non_travaillees": _periodes_non_travaillees(),
        "chomage_complementaires": _chomage_complementaires(),
        "primes_soumises_a_retenue": _primes_soumises_a_retenue(),
        "indemnite_compensatrice_csg": _indemnite_compensatrice_csg(),
        "contributions_equilibre": _contributions_equilibre(),
        "prelevements_historiques": _prelevements_historiques(),
        "impot_revenu": _impot_revenu(),
        "assiette_minimale_independants": _assiette_minimale_independants(),
        "dispenses_assiette_minimale": _dispenses_assiette_minimale(),
        "exoneration_independants_outre_mer": _exoneration_independants_outre_mer(),
        "abattement_independants_outre_mer": _abattement_independants_outre_mer(),
        "validation_micro": _validation_micro(),
        "cotisation_micro": _cotisation_micro(),
        "compensation_micro": _compensation_micro(),
        "seuils_micro": _seuils_micro(),
        "seuils_micro_hors_maladie_rsi": _seuils_micro("seuils_hors_maladie_rsi"),
        "profil_salaire_age": _profil_salaire("profil_salaire_age.csv", "annee"),
        "profil_salaire_categorie": _profil_salaire(
            "profil_salaire_categorie.csv", "categorie"),
        "profil_salaire_statut_public": _profil_salaire(
            "profil_salaire_statut_public.csv", "statut"),
        "profil_salaire_secteur": _profil_salaire_secteur(),
        "contribution_employeur_public": _contribution_employeur_public(),
        "contribution_employeur_militaires": _contribution_employeur_militaires(),
        "contribution_etat_retraite_seule": _contribution_etat_retraite_seule(),
        # Ce que chaque régime a prélevé, l'année coupée par un texte comprise, la
        # somme fixe de chaque profession et la remise de chaque assuré : le compte et
        # la fiche de paie les lisent (`TauxVerses`, action 182 ; `ForfaitsVerses`, 199).
        "taux_verses": taux_verses.pour_le_paquet(DONNEES),
        "forfaits_verses": forfaits_verses.pour_le_paquet(DONNEES),
        "remise_forfaitaire": forfaits_verses.remises(DONNEES),
        # Et ce qu'un tiers a cotisé pour qui ne travaillait pas (`CotisationsDeTiers`).
        "cotisations_de_tiers": cotisations_de_tiers.pour_le_paquet(DONNEES),
        "minimum_contributif": _minimum_contributif(),
        "minimum_de_mayotte": _minimum_de_mayotte(),
        "revalorisation_de_mayotte": _revalorisation_de_mayotte(),
        "pension_majoree_reference": _pension_majoree_reference(),
        "complement_differentiel_rco": _complement_differentiel_rco(),
        "cultes_maximum_pension": _maximum_des_cultes(),
        "cultes_cotisations_forfaitaires": _cotisations_des_cultes(),
        "minimum_garanti": _minimum_garanti(),
        "baremes_trimestre": _baremes_trimestre(),
        "minimum_vieillesse": _minimum_vieillesse(),
        "minimum_vieillesse_couple": _minimum_vieillesse(couple=True),
        "minimum_vieillesse_avant_2007": _minimum_vieillesse_avant_2007(),
        **_series_de_la_reversion(),
        "durees_requises_fonction_publique": _durees_requises_fonction_publique(),
        "durees_requises_avant_soixante_ans": _durees_requises_avant_soixante_ans(),
        "decote_fonction_publique": _decote_fonction_publique(),
        "decote_ouvriers_etat": _decote_ouvriers_etat(),
        "decote_regimes_speciaux": _decote_regimes_speciaux(),
        "versions_des_fiches": _versions_des_fiches(),
        "presomptions": _presomptions(),
        "accords_internationaux": _accords_internationaux(),
        "sortes_d_evenement": _sortes_d_evenement(),
        "neutralisations": _neutralisations(),
        "univers": _univers(),
        # L'entrée de chaque caisse au compte de la proposition, et les années que ses
        # pensions mettent à le rejoindre (`Transition`, `transition.js`).
        "transition_des_pensions_en_cours": transition_des_pensions_en_cours(),
        "services_ouvrant_pension": _services_ouvrant_pension(),
        "surcote_parentale": _surcote_parentale(),
        "majoration_enfants_points": _majoration_enfants_points(),
        "surcote_baremes": _surcote_baremes(),
        "depenses": _depenses(),
        "comptes_retraite": _comptes_retraite(),
        "tva": _tva(),
        "population": _population(),
        "effectifs_retraites": _effectifs_retraites(),
        "effectifs_cotisants": _effectifs_cotisants(),
        # La page « Les régimes de retraite » (action 193) : effectifs, financement,
        # réserves et point de chaque grande caisse.
        "caisses": caisses_du_site.lire(DONNEES),
        # Le texte de leurs bulles, lu dans le bloc `caisse` de chaque fichier
        # de régime (action 196).
        "bulles_des_caisses": caisses_du_site.bulles(DONNEES),
        "distribution_pensions": _distribution_pensions(),
        "patrimoine_menages": _patrimoine_menages(),
        "distribution_pensions_sexes": _distribution_pensions_sexes(),
        "caracteristiques_retraites": _caracteristiques_retraites(),
        "credits_ministeres": _credits_ministeres(),
        "vie_en_couple": _vie_en_couple(),
        "debuts_de_carriere": _debuts_de_carriere(),
        "ages_moyens_de_depart": _ages_moyens_de_depart(),
        "certification": journal_certification(DONNEES),
        # Le manifeste des sources n'entre pas dans le paquet — le site n'en
        # affiche pas le détail —, mais son COMPTE est un repère de la page
        # Données, et il était écrit en dur dans les deux portages.
        "institutions_citees": compter_institutions(DONNEES),
        # Le bilan tel que ``data/derive/equilibre.json`` le porte, jamais
        # recalculé ici : les deux côtés du portage lisent alors les mêmes
        # octets, et un écart de la table au modèle se voit à un seul
        # endroit — le diff de ce fichier.
        "bilan_equilibre": json.loads(bilan.decode("utf-8")),
        # Ce que les pages qui agrègent lisent du modèle, pour la même raison.
        "agregats": json.loads(agregats.decode("utf-8")),
    }
    # Le JSON compact, passé à la ligne entre les éléments de ce qui dépasse
    # trois cents caractères : un ``grep`` rend une ligne courte, non le
    # paquet entier, et le navigateur ne reçoit qu'un octet de plus par ligne.
    return (json_en_lignes(paquet) + "\n").encode("utf-8")


def sorties(contexte=None) -> dict[Path, bytes]:
    """Les quatre fichiers versionnés, dans l'ordre où ils se construisent.

    Le bilan et les agrégats viennent d'abord, et le paquet reçoit leurs
    octets plutôt que de les recalculer : les tables de ``data/`` et celles du
    navigateur ne peuvent alors pas diverger d'un chiffre.
    """
    # Le portage calcule une part du bilan et des agrégats sur les données du
    # jour, dont le paquet n'est pas encore écrit : ce paquet-là, sans eux,
    # que la simulation d'une carrière ne lit pas.
    provisoire = construire(b"{}", b"{}")
    bilan = construire_bilan(contexte, provisoire)
    agregats = construire_agregats(contexte, provisoire)
    return {EQUILIBRE: bilan, AGREGATS: agregats, PAQUET: construire(bilan, agregats),
            CALIBRATIONS: serialiser_calibrations(_table_calibrations()).encode("utf-8")}


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--verifier", action="store_true",
        help="ne rien écrire ; échouer si les fichiers versionnés sont périmés",
    )
    arguments = analyseur.parse_args(argv)
    from retraite_notionnelle import Parametres, memoire

    if not arguments.verifier:
        # Le coût demande ses séries au portage, qui lit le paquet du dépôt :
        # celui des sources du jour, sous le bilan et les agrégats d'avant.
        PAQUET.write_bytes(construire(EQUILIBRE.read_bytes(), AGREGATS.read_bytes()))
    with memoire.d_avance(calculs_lourds(Parametres())):
        attendus = sorties()

    if arguments.verifier:
        for chemin, contenu in attendus.items():
            if not chemin.exists():
                print(f"{chemin.relative_to(RACINE)} est absent — lancer "
                      "python scripts/construire_donnees.py", file=sys.stderr)
                return 1
            if chemin.read_bytes() != contenu:
                print(f"{chemin.relative_to(RACINE)} est périmé — lancer "
                      "python scripts/construire_donnees.py", file=sys.stderr)
                return 1
        print("paquet à jour")
        return 0

    for chemin, contenu in attendus.items():
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(contenu)
        print(f"{chemin.relative_to(RACINE)} : {len(contenu) / 1024:.0f} Ko")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
