"""Les caisses de la page « Les régimes de retraite » : ce que le site montre de chacune.

Demandée par le propriétaire le 17 novembre 2026 (action 193). Le site montre,
pour chaque grande caisse de retraite, combien de cotisants paient pour un
retraité, d'où vient son argent, ses réserves et, pour une caisse en points,
le prix et la valeur du point. Ce module lit ces chiffres dans les fichiers du
dépôt qui les portent, à une année fixe chacun, et les rend au paquet du site
(``scripts/construire_donnees.py``, clé ``caisses``) ; le texte de la page,
lui, est dans ``moteur/js/pages.js``.

LES ANNÉES. Les effectifs de tête sont les derniers observés, la même année
pour les cotisants et pour les retraités (note de décision 0010) : les
cotisants aux Comptes de la Sécurité sociale, les retraités de droit direct à
l'enquête de la DREES, le rapport de la caisse à défaut. Aucune année n'est
écrite ici : une édition nouvelle, saisie dans son tableau, passe en tête
d'elle-même. Le financement est celui de 2023 et les courbes courent jusqu'en
2070, des compléments du rapport du COR de juin 2024, le seul millésime qui
les ventile par caisse ; les réserves, celles de fin 2025 (rapport du COR de
juin 2026, tableau 2.3) ; le point, celui de 2026.

LES POSTES DU FINANCEMENT, regroupés en six pour un lecteur : les cotisations ;
les impôts et taxes affectés ; l'État, qu'il verse comme employeur
(contribution d'équilibre) ou comme garant (subvention) ; les autres caisses,
par les transferts et la compensation démographique ; les placements et le
reste (autres produits) ; et ce que personne ne finance (besoin de
financement). Les parts sont rendues telles que publiées, sans les ramener à un.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from ..somme import somme_ordonnee
from .chargement import charger_yaml

ANNEE_FINANCEMENT = 2023
ANNEE_POINT = 2026
#: La dernière année observée des compléments du COR de juin 2024, sauf celle
#: qu'une caisse déclare (``observe_par_le_cor``).
ANNEE_OBSERVEE_DU_COR = 2023

#: L'écart entre le COR et l'observé au-delà duquel la fiche s'explique
#: (``docs/definitions.md``, « Deux sources en désaccord »).
ECART_A_EXPLIQUER = 0.05

#: Les postes du COR, et le poste du site où chacun va.
POSTES = {
    "cotisations": "cotisations",
    "impots_et_taxes": "impots",
    "contribution_equilibre_etat": "etat",
    "subventions_equilibre": "etat",
    "transferts": "autres_caisses",
    "compensation_demographique": "autres_caisses",
    "autres_produits": "placements_et_divers",
    "besoin_de_financement": "non_finance",
}


@dataclass(frozen=True)
class Caisse:
    """Une caisse de la page, et ses codes dans chacun des fichiers."""

    ident: str
    #: Ses codes dans ``cotisants.csv`` et ``retraites_projetes.csv``.
    effectifs: tuple[str, ...]
    #: Son code dans ``structure_financement.csv``.
    financement: str
    #: Ses codes dans ``reserves_regimes.csv`` ; vide, elle n'y est pas.
    reserves: tuple[str, ...] = ()
    #: Son code dans ``valeurs_point.csv``, pour une caisse dont le site
    #: chiffre le point.
    point: str | None = None
    #: D'où viennent ses cotisants et ses retraités de tête : « CCSS »,
    #: « DREES », « CAISSE » (``effectifs_caisses_propres.csv``) ou « COR ».
    tete: tuple[str, str] = ("CCSS", "DREES")
    #: Son code dans ``effectifs_caisses_propres.csv``, s'il y est.
    propre: str | None = None
    #: La dernière année que le COR a observée, quand il donne la tête.
    observe_par_le_cor: int | None = None
    #: Faux, la courbe ne montre que l'observé, faute de comprendre celle du COR.
    courbe_du_cor: bool = True


#: Les caisses, dans l'ordre de la page : par famille, la plus grande d'abord.
CAISSES: tuple[Caisse, ...] = (
    Caisse("cnav", ("cnav",), "cnav", tete=("CAISSE", "CAISSE"), propre="regime_general"),
    Caisse("agirc_arrco", ("agirc_arrco",), "agirc_arrco", ("agirc_arrco",), "agirc_arrco",
           tete=("CAISSE", "DREES"), propre="agirc_arrco"),
    Caisse("fpe", ("fonction_publique_etat",), "fonction_publique_etat"),
    Caisse("cnracl", ("cnracl",), "cnracl", ("cnracl",)),
    Caisse("ircantec", ("ircantec",), "ircantec", ("ircantec",), "ircantec"),
    Caisse("rafp", ("erafp",), "erafp", ("erafp",), "rafp",
           tete=("CAISSE", "CAISSE"), propre="rafp"),
    Caisse("rci", ("rci_complementaire",), "rci_complementaire", ("rci_complementaire",),
           # Le COR donne des cotisants pour 2023, mais sa fiche écrit qu'ils
           # « s'élèveraient » à 1,7 million, et leur hausse, 2,2 %, est celle
           # de ses projections de 2024 et 2025.
           observe_par_le_cor=2022),
    Caisse("cnavpl", ("cnavpl",), "cnavpl", ("cnavpl", "cnavpl_complementaire"),
           tete=("CCSS", "CCSS")),
    Caisse("cnbf", ("cnbf",), "cnbf", ("cnbf", "cnbf_complementaire"),
           tete=("CAISSE", "CAISSE"), propre="cnbf"),
    Caisse("msa_exploitants", ("msa_exploitants",), "msa_exploitants"),
    Caisse("msa_salaries", ("msa_salaries",), "msa_salaries"),
    Caisse("sncf", ("sncf",), "sncf"),
    Caisse("ratp", ("ratp",), "ratp"),
    Caisse("cnieg", ("cnieg",), "cnieg"),
    Caisse("enim", ("enim",), "enim"),
    Caisse("mines", ("canssm",), "canssm"),
    Caisse("banque_de_france", ("banque_de_france",), "banque_de_france", ("banque_de_france",)),
    Caisse("crpcen", ("crpcen",), "crpcen", ("crpcen",),
           # 60 378 cotisants en 2023, 71 544 en 2024, dans un régime fermé.
           courbe_du_cor=False),
    # Deux régimes que le COR suit aussi, et qui ont leur fiche depuis le
    # 7 décembre 2026 (Gilles : « tous les régimes traités de la même façon »).
    Caisse("fspoeie", ("fspoeie",), "fspoeie"),
    Caisse("crpn", ("crpnpac",), "crpnpac", ("crpnpac",),
           tete=("CAISSE", "CAISSE"), propre="crpnpac"),
)


@dataclass(frozen=True)
class Section:
    """Une complémentaire de profession libérale, que le COR ne suit pas : sa
    fiche prend les cotisants et les allocataires de droit direct de sa
    section, au recueil statistique de la CNAVPL (Gilles, 7 décembre 2026 :
    « tous les régimes traités de la même façon »)."""

    ident: str
    #: Son code dans ``effectifs_sections_cnavpl.csv``.
    section: str
    #: Son code dans ``valeurs_point.csv``, quand le prix et la valeur du
    #: point y sont publiés tous deux.
    point: str | None = None
    #: Son code dans ``effectifs_caisses_propres.csv``, quand sa caisse compte
    #: les cotisants et les retraités de la complémentaire elle-même : ils
    #: passent en tête, et la courbe reste celle du régime de base.
    propre: str | None = None


#: Les complémentaires des dix sections, la plus grande d'abord.
SECTIONS: tuple[Section, ...] = (
    Section("cipav", "cipav", "cipav_complementaire"),
    Section("carmf", "carmf", "carmf_complementaire", "carmf_complementaire"),
    Section("carpimko", "carpimko"),
    Section("cavp", "cavp"),
    Section("carcdsf", "carcdsf", "carcdsf_complementaire"),
    Section("cavamac", "cavamac"),
    Section("cavec", "cavec"),
    Section("cprn", "cprn"),
    Section("carpv", "carpv", "carpv_complementaire"),
    Section("cavom", "cavom"),
)


@dataclass(frozen=True)
class RegimeCcss:
    """Un petit régime de base que le COR ne suit pas : sa fiche prend ses
    cotisants et ses bénéficiaires d'une pension de vieillesse au rapport à
    la Commission des comptes de la Sécurité sociale (``effectifs_ccss.csv``,
    7 décembre 2026)."""

    ident: str
    #: Son code dans ``effectifs_ccss.csv``, celui de sa fiche de règles.
    regime: str
    #: Son code dans ``effectifs_retraites.csv``, quand la DREES compte à part
    #: ses retraités de droit direct.
    drees: str | None = None


#: Les régimes spéciaux qui cotisent encore, la plus grande caisse d'abord,
#: puis les régimes fermés, qui n'ont plus de cotisant (7 décembre 2026).
CCSS: tuple[RegimeCcss, ...] = (
    RegimeCcss("cavimac", "cavimac", "cavimac"),
    RegimeCcss("opera_de_paris", "opera_de_paris"),
    RegimeCcss("comedie_francaise", "comedie_francaise"),
    RegimeCcss("seita", "seita"),
    RegimeCcss("regies_ferroviaires_outre_mer", "regies_ferroviaires_outre_mer"),
    RegimeCcss("chemin_fer_franco_ethiopien", "chemin_fer_franco_ethiopien"),
)


@dataclass(frozen=True)
class RegimePropre:
    """Un régime que ni le COR ni la Commission des comptes ne comptent : sa
    fiche prend ses cotisants, ses retraités et ses réserves au rapport de sa
    caisse (``effectifs_caisses_propres.csv``, 7 décembre 2026)."""

    ident: str
    #: Son code dans ``effectifs_caisses_propres.csv``, celui de sa fiche.
    regime: str


#: Les complémentaires des artistes-auteurs, les caisses d'outre-mer, puis
#: l'ASV des médecins, que la CARMF compte au 1er juillet, et les deux tranches
#: de la CPS de Polynésie, que compte le COSR de Polynésie française ; les
#: gérants de débits de tabac, que compte le projet annuel de performances de
#: la mission « Régimes sociaux et de retraite » ; les fonctionnaires de
#: Nouvelle-Calédonie, que compte leur gouvernement ; les salariés de
#: Wallis-et-Futuna, que compte l'IEOM ; le personnel statutaire de la CANSSM,
#: que compte la Caisse des dépôts, et les parlementaires, dont l'Assemblée
#: et le Sénat comptent les pensionnés (8 décembre 2026).
PROPRES: tuple[RegimePropre, ...] = (
    RegimePropre("ircec_raap", "ircec_raap"),
    RegimePropre("ircec_racd", "ircec_racd"),
    RegimePropre("ircec_racl", "ircec_racl"),
    RegimePropre("cafat_nouvelle_caledonie", "cafat_nouvelle_caledonie"),
    RegimePropre("cssm_mayotte", "cssm_mayotte"),
    RegimePropre("asv_conventionnes", "asv_conventionnes"),
    RegimePropre("cps_polynesie", "cps_polynesie"),
    RegimePropre("cps_polynesie_tranche_b", "cps_polynesie_tranche_b"),
    RegimePropre("gerants_debits_tabac", "gerants_debits_tabac"),
    RegimePropre("fonctionnaires_pacifique", "fonctionnaires_pacifique"),
    RegimePropre("wallis_et_futuna", "wallis_et_futuna"),
    RegimePropre("canssm_personnel", "canssm_personnel"),
    RegimePropre("assemblees_parlementaires", "assemblees_parlementaires"),
)


@dataclass(frozen=True)
class RegimeSansChiffre:
    """Un régime dont aucun rapport ne publie à part les cotisants ni les
    retraités : sa fiche le dit, et le bloc ``caisse`` de son régime nomme la
    source cherchée (``effectifs_manquent``), plutôt que de le laisser sans
    fiche (Gilles, 7 décembre 2026)."""

    ident: str


#: Les quatre autres troisièmes étages des professions de santé, que leurs
#: caisses ne comptent que tous régimes confondus ; la section B des notaires
#: et le RAAP au taux aménagé, comptés avec la CPRN et le RAAP ; puis huit
#: régimes de la fonction publique, fermés, payés par l'État ou gérés en
#: fonds, dont personne ne publie les effectifs à part (8 décembre 2026) ;
#: enfin sept régimes de base et complémentaires du privé, que leur caisse
#: compte avec ceux d'un plus grand régime, ou ne compte pas ; enfin treize
#: régimes spéciaux et quatre de non-salariés, fermés, gérés en fonds, ou
#: comptés avec un plus grand (8 décembre 2026).
SANS_CHIFFRES: tuple[RegimeSansChiffre, ...] = (
    RegimeSansChiffre("asv_auxiliaires_medicaux"),
    RegimeSansChiffre("asv_chirurgiens_dentistes"),
    RegimeSansChiffre("asv_sages_femmes"),
    RegimeSansChiffre("asv_directeurs_laboratoire"),
    RegimeSansChiffre("cprn_section_b"),
    RegimeSansChiffre("ircec_raap_taux_amenage"),
    RegimeSansChiffre("crfom"),
    RegimeSansChiffre("fonctionnaires_algerie_maroc_tunisie"),
    RegimeSansChiffre("crfm_mayotte"),
    RegimeSansChiffre("caisses_locales_alsace_moselle"),
    RegimeSansChiffre("cultes_alsace_moselle"),
    RegimeSansChiffre("retrep"),
    RegimeSansChiffre("atc_icna"),
    RegimeSansChiffre("cantonniers_etat"),
    RegimeSansChiffre("cps_saint_pierre_et_miquelon"),
    RegimeSansChiffre("caisse_francais_etranger"),
    RegimeSansChiffre("arrco_cultes"),
    RegimeSansChiffre("carcom"),
    RegimeSansChiffre("elus_locaux_ircantec"),
    RegimeSansChiffre("regimes_professionnels_integres"),
    RegimeSansChiffre("parlement_europeen"),
    RegimeSansChiffre("crpnpac_tranche_2"),
    RegimeSansChiffre("enseignants_prive_additionnel"),
    RegimeSansChiffre("port_strasbourg"),
    RegimeSansChiffre("ports_autonomes_titulaires"),
    RegimeSansChiffre("chemins_fer_secondaires"),
    RegimeSansChiffre("ortf"),
    RegimeSansChiffre("crcgmf"),
    RegimeSansChiffre("sudac"),
    RegimeSansChiffre("cese_membres"),
    RegimeSansChiffre("elus_locaux_avant_1992"),
    RegimeSansChiffre("elus_pacifique"),
    RegimeSansChiffre("assemblee_union_francaise"),
    RegimeSansChiffre("sapeurs_pompiers_volontaires"),
    RegimeSansChiffre("micro_entrepreneurs"),
    RegimeSansChiffre("cancava_avant_1973"),
    RegimeSansChiffre("organic_avant_1973"),
    RegimeSansChiffre("entrepreneurs_batiment"),
)


@dataclass(frozen=True)
class Complementaire:
    """Une complémentaire dont la DREES compte les retraités de droit direct
    (``effectifs_retraites.csv``) et dont la loi affilie les cotisants du
    régime de base : sa fiche prend les uns et les autres, aux années où les
    deux sont publiés (7 décembre 2026). Les cotisants sont l'observé le plus
    récent (22 décembre 2026) : ceux de la caisse ou des Comptes de la
    Sécurité sociale, et, avant eux, ceux que le COR a observés."""

    ident: str
    #: Son code dans ``effectifs_retraites.csv``.
    drees: str
    #: Le code de son régime de base dans les tableaux de cotisants.
    base: str
    #: Le tableau qui compte ses cotisants, « CCSS » ou « CAISSE ».
    cotisants: str
    #: La dernière année des cotisants du COR qui précèdent, ``None`` sans eux.
    cor_jusqu_en: int | None = None
    #: Son code dans ``valeurs_point.csv``, quand le prix et la valeur du
    #: point y sont publiés tous deux.
    point: str | None = None


#: La complémentaire des exploitants agricoles, dont le code rural, L. 732-56,
#: affilie le chef d'exploitation (I), et depuis 2011 le collaborateur et
#: l'aide familial (IV) ; celle des avocats, que le code de la sécurité
#: sociale, L. 654-1, institue pour tous.
COMPLEMENTAIRES: tuple[Complementaire, ...] = (
    Complementaire("msa_rco", "msa_exploitants_complementaire", "msa_exploitants",
                   "CCSS", cor_jusqu_en=2022),
    Complementaire("cnbf_complementaire", "cnbf_complementaire", "cnbf", "CAISSE",
                   point="cnbf_complementaire"),
)


def _lignes(chemin: Path):
    with chemin.open(encoding="utf-8") as fichier:
        yield from csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#"))


def _series(chemin: Path, colonne: str) -> dict[str, dict[int, int]]:
    """Les effectifs de chaque année, par code (action 193, 6 décembre
    2026)."""
    lus: dict[str, dict[int, int]] = {}
    for ligne in _lignes(chemin):
        lus.setdefault(ligne["caisse"], {})[int(ligne["annee"])] = int(float(ligne[colonne]))
    return lus


def _demographie(codes, cotisants, retraites) -> dict[str, list[int]]:
    """Les années où chaque code de la caisse a ses cotisants et ses
    retraités, et leurs sommes : la démographie de la caisse dans le temps."""
    communes = set.intersection(*(set(serie[code]) for serie in (cotisants, retraites)
                                  for code in codes))
    annees = sorted(communes)
    return {
        "annees": annees,
        "cotisants": [somme_ordonnee(cotisants[code][a] for code in codes) for a in annees],
        "retraites": [somme_ordonnee(retraites[code][a] for code in codes) for a in annees],
    }


@dataclass(frozen=True)
class Observes:
    """Les effectifs observés, par source, code et année : ce qui peut passer
    en tête d'une fiche."""

    cotisants: dict[str, dict[str, dict[int, int]]]
    retraites: dict[str, dict[str, dict[int, int]]]
    reversions: dict[str, dict[str, dict[int, int]]]
    #: Le nom que ``effectifs_caisses_propres.csv`` donne à la source.
    noms: dict[tuple[str, int], str]

    def nom(self, source: str, code: str, annee: int) -> str:
        return self.noms[code, annee] if source == "CAISSE" else source


def _colonne(lignes, cle: str, colonne: str) -> dict[str, dict[int, int]]:
    """Une colonne d'effectifs, par code et par année, sans ses cases vides."""
    lus: dict[str, dict[int, int]] = {}
    for ligne in lignes:
        if ligne[colonne]:
            lus.setdefault(ligne[cle], {})[int(ligne["annee"])] = int(float(ligne[colonne]))
    return lus


def _observes(regimes: Path, cotisants_du_cor, retraites_du_cor) -> Observes:
    ccss = list(_lignes(regimes / "effectifs_ccss.csv"))
    propres = list(_lignes(regimes / "effectifs_caisses_propres.csv"))
    drees = _colonne(_lignes(regimes / "effectifs_retraites.csv"), "caisse", "effectifs")
    reversions = _colonne(
        _lignes(regimes / "effectifs_reversions.csv"), "caisse", "reversions_seules")
    # La fonction publique d'État : la DREES compte à part les civils et les
    # militaires. Qui touche les deux pensions s'ôte une fois, au nombre que
    # le COR en trouve, l'écart entre ses deux versants et leur ensemble.
    etat, civils, militaires = ("fonction_publique_etat", "fonction_publique_etat_civile",
                                "fonction_publique_etat_militaire")
    drees[etat] = {
        annee: drees[civils][annee] + drees[militaires][annee]
        - (retraites_du_cor[civils][annee] + retraites_du_cor[militaires][annee]
           - ensemble)
        for annee, ensemble in retraites_du_cor[etat].items()
        if annee in drees[civils] and annee in drees[militaires]}
    reversions[etat] = {annee: n + reversions[militaires][annee]
                        for annee, n in reversions[civils].items()
                        if annee in reversions[militaires]}
    droit_direct = _colonne(ccss, "regime", "droit_direct")
    beneficiaires = _colonne(ccss, "regime", "beneficiaires")
    return Observes(
        cotisants={"CCSS": _colonne(ccss, "regime", "cotisants"),
                   "CAISSE": _colonne(propres, "regime", "cotisants")},
        retraites={"DREES": drees, "CCSS": droit_direct,
                   "CAISSE": _colonne(propres, "regime", "beneficiaires")},
        reversions={"DREES": reversions,
                    "CCSS": {code: {a: beneficiaires[code][a] - n for a, n in serie.items()}
                             for code, serie in droit_direct.items()},
                    "CAISSE": _colonne(propres, "regime", "reversions")},
        noms={(l["regime"], int(l["annee"])): l["source"] for l in propres},
    )


def _tete(observes: Observes, sources: tuple[str, str], codes: tuple[str, str]) -> dict:
    """La dernière année où les cotisants et les retraités sont observés tous
    deux, leurs nombres, et les veuves et les veufs à côté."""
    cotisants = observes.cotisants[sources[0]][codes[0]]
    retraites = observes.retraites[sources[1]][codes[1]]
    annee = max(set(cotisants) & set(retraites))
    reversions = observes.reversions[sources[1]].get(codes[1], {}).get(annee)
    return {
        "cotisants": cotisants[annee],
        "retraites": retraites[annee],
        **({"reversions": reversions} if reversions else {}),
        "sources_de_tete": {
            "cotisants": observes.nom(sources[0], codes[0], annee),
            "retraites": observes.nom(sources[1], codes[1], annee)},
        "annee": annee,
    }


def _ecart_du_cor(cor: dict[str, dict[int, int]], observe: dict[str, dict[int, int]],
                  jusqu_en: int) -> dict | None:
    """Les effectifs dont le COR s'éloigne de plus de ``ECART_A_EXPLIQUER``, la
    dernière année où l'un des deux le fait."""
    ecarts = [(annee, mesure)
              for mesure, serie in observe.items() for annee in serie
              if annee <= jusqu_en and annee in cor[mesure]
              and all(annee in autre for autre in observe.values())
              and abs(cor[mesure][annee] / serie[annee] - 1) > ECART_A_EXPLIQUER]
    if not ecarts:
        return None
    derniere = max(annee for annee, _ in ecarts)
    return {"annee": derniere, "mesures": [
        {"mesure": mesure, "cor": cor[mesure][derniere], "observe": observe[mesure][derniere]}
        for annee, mesure in ecarts if annee == derniere]}


def _codes_de_tete(caisse: Caisse) -> tuple[str, str]:
    """Ses codes dans les tableaux de cotisants et de retraités observés."""
    return tuple(caisse.propre if source == "CAISSE" else caisse.effectifs[0]
                 for source in caisse.tete)


#: Les codes que le COR a fusionnés depuis : l'Agirc et l'Arrco, séparées
#: dans ses tableaux jusqu'à fin 2015, se lisent comme l'Agirc-Arrco.
FUSIONS = {"agirc": "agirc_arrco", "arrco": "agirc_arrco"}


def _reserves_par_annee(regimes: Path) -> dict[str, dict[int, float]]:
    """Les réserves de chaque code, fin d'année : de 2012 à 2024 dans
    ``reserves_regimes_historique.csv``, fin 2025 dans ``reserves_regimes.csv``
    (action 193, 6 décembre 2026)."""
    lus: dict[str, dict[int, list[float]]] = {}
    lignes = list(_lignes(regimes / "reserves_regimes_historique.csv"))
    lignes += [l for l in _lignes(regimes / "reserves_regimes.csv") if l["poste"] == "reserves"]
    for ligne in lignes:
        code = FUSIONS.get(ligne["regime"], ligne["regime"])
        lus.setdefault(code, {}).setdefault(int(ligne["annee"]), []).append(
            float(ligne["montant_md"]))
    return {code: {annee: somme_ordonnee(m) for annee, m in annees.items()}
            for code, annees in lus.items()}


def _historique_reserves(codes, par_annee) -> dict[str, list] | None:
    """Les années où chaque code de la caisse a ses réserves, et leur somme :
    une année où l'un manque est sautée plutôt que comptée à moitié."""
    if not codes or any(code not in par_annee for code in codes):
        return None
    annees = sorted(set.intersection(*(set(par_annee[code]) for code in codes)))
    return {
        "annees": annees,
        "montants_md": [round(somme_ordonnee(par_annee[code][a] for code in codes), 2)
                        for a in annees],
    }


def _comptes(chemin: Path) -> dict[str, dict[str, dict[int, float]]]:
    """Les dépenses et les ressources de chaque code, d'année en année, en
    milliards d'euros de 2023 (``comptes_regimes.csv``, action 193)."""
    lus: dict[str, dict[str, dict[int, float]]] = {}
    for ligne in _lignes(chemin):
        lus.setdefault(ligne["regime"], {}).setdefault(ligne["poste"], {})[
            int(ligne["annee"])] = float(ligne["montant_md"])
    return lus


def _compte(codes, comptes) -> dict[str, list]:
    """Les années où chaque code de la caisse a ses deux postes, et leurs
    sommes, arrondies au million."""
    annees = sorted(set.intersection(*(set(comptes[code][poste]) for code in codes
                                       for poste in ("depenses", "ressources"))))
    return {"annees": annees, **{
        poste: [round(somme_ordonnee(comptes[code][poste][a] for code in codes), 3)
                for a in annees]
        for poste in ("depenses", "ressources")}}


def _point(chemin: Path) -> dict[str, dict[str, float]]:
    """Le prix, la valeur et le taux d'appel du point de chaque code, à la
    dernière année publiée jusqu'à ``ANNEE_POINT``."""
    derniers: dict[tuple[str, str], tuple[int, float]] = {}
    for ligne in _lignes(chemin):
        annee = int(ligne["annee"])
        cle = (ligne["regime"], ligne["mesure"])
        if annee <= ANNEE_POINT and annee >= derniers.get(cle, (0, 0.0))[0]:
            derniers[cle] = (annee, float(ligne["valeur"]))
    point: dict[str, dict[str, float]] = {}
    for (code, parametre), (_, valeur) in derniers.items():
        point.setdefault(code, {})[parametre] = valeur
    return point


def _sous_plafond(racine: Path) -> dict[str, float]:
    """Ce que verse à l'Agirc-Arrco un salaire sous le plafond de la Sécurité
    sociale, salarié et employeur ensemble, et ce qui en achète des points. Le
    taux appelé n'est pas tout : la contribution d'équilibre général s'y ajoute,
    sans droits. Mêmes taux que la page « Droits non cotisés »."""
    taux = charger_yaml(racine / "reference" / "legislation" / "frontiere_contributive.yaml")[
        "taux_agirc_arrco"]["tranches"][0]
    plafonds = {int(ligne["annee"]): float(ligne["pass_eur"]) for ligne in _lignes(
        racine / "reference" / "macro" / "plafond_securite_sociale.csv")}
    return {
        "plafond_mensuel": round(plafonds[ANNEE_POINT] / 12),
        "verse": round(taux["taux_appele"] + taux["contribution_equilibre_general"], 6),
        "acquisitif": taux["taux_calcul_des_points"],
    }


def lire(racine: Path) -> dict[str, dict]:
    """Chaque caisse de la page : ses effectifs, son financement regroupé,
    ses effectifs d'année en année (``demographie``), ses dépenses et ses
    ressources d'année en année (``comptes``), ses réserves
    (``None`` si le COR ne lui en compte pas) et son point
    (``None`` si le site ne le chiffre pas)."""
    regimes = racine / "reference" / "regimes"

    financement: dict[str, dict[str, float]] = {}
    for ligne in _lignes(regimes / "structure_financement.csv"):
        if int(ligne["annee"]) != ANNEE_FINANCEMENT:
            continue
        poste = POSTES[ligne["poste"]]
        parts = financement.setdefault(ligne["regime"], {})
        parts[poste] = round(parts.get(poste, 0.0) + float(ligne["part"]), 6)

    reserves: dict[str, tuple[float, int | None]] = {}
    for ligne in _lignes(regimes / "reserves_regimes.csv"):
        if ligne["poste"] == "reserves":
            mois = ligne["mois_prestations"]
            reserves[ligne["regime"]] = (float(ligne["montant_md"]), int(mois) if mois else None)

    points = _point(regimes / "valeurs_point.csv")
    series_cotisants = _series(regimes / "cotisants.csv", "cotisants")
    series_retraites = _series(regimes / "retraites_projetes.csv", "retraites")
    observes = _observes(regimes, series_cotisants, series_retraites)
    reserves_par_annee = _reserves_par_annee(regimes)
    comptes = _comptes(regimes / "comptes_regimes.csv")

    caisses: dict[str, dict] = {}
    for caisse in CAISSES:
        lues = [reserves[code] for code in caisse.reserves if code in reserves]
        p = points.get(caisse.point) if caisse.point else None
        code = caisse.effectifs[0]
        codes = _codes_de_tete(caisse)
        tete = _tete(observes, caisse.tete, codes)
        cor = {"cotisants": series_cotisants[code], "retraites": series_retraites[code]}
        observe = {"cotisants": observes.cotisants[caisse.tete[0]][codes[0]],
                   "retraites": observes.retraites[caisse.tete[1]][codes[1]]}
        # La RAFP n'a pas de rapport : le COR y compte des rentes et des
        # capitaux, l'ERAFP des rentes (``sans_rapport``, sa fiche).
        ecart = None if caisse.ident == "rafp" else _ecart_du_cor(cor, observe, tete["annee"])
        caisses[caisse.ident] = {
            **tete,
            **({"ecart_du_cor": ecart} if ecart else {}),
            "demographie": _demographie((code,), series_cotisants, series_retraites)
            if caisse.courbe_du_cor else _demographie(
                ("",), {"": observe["cotisants"]}, {"": observe["retraites"]}),
            # Où l'observé du COR s'arrête et où sa projection commence ;
            # ``None``, la courbe n'a que de l'observé.
            "observe_jusqu_en": (caisse.observe_par_le_cor or ANNEE_OBSERVEE_DU_COR)
            if caisse.courbe_du_cor else None,
            "comptes": _compte(caisse.effectifs, comptes),
            "financement": {poste: part for poste, part in financement[caisse.financement].items()
                            if part > 0},
            "annee_financement": ANNEE_FINANCEMENT,
            "reserves": None if not lues else {
                "montant_md": round(somme_ordonnee(m for m, _ in lues), 1),
                "mois": lues[0][1] if len(lues) == 1 else None,
            },
            "historique_reserves": _historique_reserves(caisse.reserves, reserves_par_annee),
            "point": None if p is None else {
                "prix": p["salaire_reference"],
                "valeur": p["valeur_service"],
                "appel": p.get("taux_appel", 1.0),
                **({"sous_plafond": _sous_plafond(racine)}
                   if caisse.ident == "agirc_arrco" else {}),
            },
            "source": "COR",
        }
    for section in SECTIONS:
        caisses[section.ident] = _fiche_de_section(section, regimes, points, observes)
    for regime in CCSS:
        caisses[regime.ident] = _fiche_de_la_ccss(regime, regimes, observes)
    for propre in PROPRES:
        caisses[propre.ident] = _fiche_de_sa_caisse(propre, regimes)
    for sans in SANS_CHIFFRES:
        caisses[sans.ident] = _fiche_sans_chiffre()
    for complementaire in COMPLEMENTAIRES:
        caisses[complementaire.ident] = _fiche_de_la_complementaire(
            complementaire, series_cotisants, observes, points)
    return caisses


def _fiche_de_la_complementaire(regime: Complementaire, cotisants_du_cor, observes: Observes,
                                points) -> dict:
    """La fiche d'une complémentaire : ses retraités selon la DREES, les
    cotisants observés de sa base, sans trou jusqu'à la dernière année que
    les deux ont en commun ; ce que le dépôt n'a pas encore pour elle reste
    vide."""
    tete = _tete(observes, (regime.cotisants, "DREES"), (regime.base, regime.drees))
    retraites = observes.retraites["DREES"][regime.drees]
    base = {**({a: n for a, n in cotisants_du_cor[regime.base].items()
                if a <= regime.cor_jusqu_en} if regime.cor_jusqu_en else {}),
            **observes.cotisants[regime.cotisants][regime.base]}
    derniere = tete["annee"]
    premiere = derniere
    while premiere - 1 in retraites and premiere - 1 in base:
        premiere -= 1
    annees = list(range(premiere, derniere + 1))
    p = points.get(regime.point) if regime.point else None
    return {
        **tete,
        "demographie": {
            "annees": annees,
            "cotisants": [base[a] for a in annees],
            "retraites": [retraites[a] for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None,
        "historique_reserves": None,
        "point": None if p is None else {
            "prix": p["salaire_reference"],
            "valeur": p["valeur_service"],
            "appel": p.get("taux_appel", 1.0),
        },
        "source": "DREES",
    }


def _fiche_de_sa_caisse(regime: RegimePropre, regimes: Path) -> dict:
    """La fiche d'un régime que compte sa caisse : cotisants (``None`` quand
    elle ne les publie pas) et retraités d'année en année, sans trou jusqu'à
    la dernière, les réserves que publie le rapport de la dernière, et les
    conjoints survivants quand il les compte à part (``reversions``)."""
    lignes = {int(l["annee"]): l for l in _lignes(regimes / "effectifs_caisses_propres.csv")
              if l["regime"] == regime.regime}
    derniere = max(lignes)
    premiere = derniere
    while premiere - 1 in lignes:
        premiere -= 1
    annees = list(range(premiere, derniere + 1))

    def cotisants(annee: int) -> int | None:
        valeur = lignes[annee]["cotisants"]
        return int(valeur) if valeur else None

    fin = lignes[derniere]
    return {
        "cotisants": cotisants(derniere),
        "retraites": int(fin["beneficiaires"]),
        **({"reversions": int(fin["reversions"])} if fin["reversions"] else {}),
        "demographie": {
            "annees": annees,
            "cotisants": [cotisants(a) for a in annees],
            "retraites": [int(lignes[a]["beneficiaires"]) for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None if not fin["reserves_md"] else {
            "montant_md": float(fin["reserves_md"]),
            "mois": int(fin["reserves_mois"]) if fin["reserves_mois"] else None,
            "annee": derniere,
        },
        "historique_reserves": None,
        "point": None,
        "source": fin["source"],
        "annee": derniere,
    }


def _fiche_sans_chiffre() -> dict:
    """La fiche d'un régime dont aucun effectif n'est publié à part : rien
    d'inventé, tout vide."""
    return {
        "cotisants": None, "retraites": None, "demographie": None, "comptes": None,
        "financement": None, "reserves": None, "historique_reserves": None,
        "point": None, "source": None, "annee": None,
    }


def _fiche_de_la_ccss(regime: RegimeCcss, regimes: Path, observes: Observes) -> dict:
    """La fiche d'un régime que suit la Commission des comptes : ses
    cotisants et ses bénéficiaires d'année en année, sans trou jusqu'à la
    dernière ; ses retraités de droit direct à la place des bénéficiaires,
    quand la DREES les compte ; ce que le dépôt n'a pas encore pour lui reste
    vide."""
    serie: dict[int, tuple[int, int]] = {}
    for ligne in _lignes(regimes / "effectifs_ccss.csv"):
        if ligne["regime"] == regime.regime:
            serie[int(ligne["annee"])] = (int(ligne["cotisants"]), int(ligne["beneficiaires"]))
    tete: dict = {}
    if regime.drees:
        tete = _tete(observes, ("CCSS", "DREES"), (regime.regime, regime.drees))
        retraites = observes.retraites["DREES"][regime.drees]
        serie = {a: (n, retraites[a]) for a, (n, _) in serie.items() if a in retraites}
    derniere = max(serie)
    premiere = derniere
    while premiere - 1 in serie:
        premiere -= 1
    annees = list(range(premiere, derniere + 1))
    return {
        "cotisants": serie[derniere][0],
        "retraites": serie[derniere][1],
        "demographie": {
            "annees": annees,
            "cotisants": [serie[a][0] for a in annees],
            "retraites": [serie[a][1] for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None,
        "historique_reserves": None,
        "point": None,
        "source": "CCSS",
        "annee": derniere,
        **tete,
    }


def _fiche_de_section(section: Section, regimes: Path, points,
                      observes: Observes) -> dict:
    """La fiche d'une complémentaire libérale : les effectifs de sa section,
    la dernière année du recueil, et leur suite sans trou jusqu'à elle ; ce
    que le COR ne publie pas pour elle (financement, comptes, réserves) reste
    vide plutôt qu'inventé. La caisse qui compte sa complémentaire à part la
    met en tête (``propre``)."""
    serie: dict[int, tuple[int, int]] = {}
    for ligne in _lignes(regimes / "effectifs_sections_cnavpl.csv"):
        if ligne["section"] == section.section:
            serie[int(ligne["annee"])] = (int(ligne["cotisants"]), int(ligne["allocataires"]))
    derniere = max(serie)
    premiere = derniere
    while premiere - 1 in serie:
        premiere -= 1
    annees = list(range(premiere, derniere + 1))
    p = points.get(section.point) if section.point else None
    return {
        "cotisants": serie[derniere][0],
        "retraites": serie[derniere][1],
        "demographie": {
            "annees": annees,
            "cotisants": [serie[a][0] for a in annees],
            "retraites": [serie[a][1] for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None,
        "historique_reserves": None,
        "point": None if p is None else {
            "prix": p["salaire_reference"],
            "valeur": p["valeur_service"],
            "appel": p.get("taux_appel", 1.0),
        },
        "source": "CNAVPL",
        "annee": derniere,
        **(_tete(observes, ("CAISSE", "CAISSE"), (section.propre, section.propre))
           if section.propre else {}),
    }


#: Les organismes du référentiel (``_gestionnaires.yaml``) et leurs codes dans
#: ``effectifs_retraites.csv``, l'enquête annuelle de la DREES auprès des
#: caisses : la démographie des caisses que le COR ne suit pas, la Cavimac ou
#: le FSPOEIE, et de toutes les autres qu'elle dénombre (action 193,
#: 6 décembre 2026). Une caisse que la DREES ne publie pas, une section de la
#: CNAVPL par exemple, n'est pas ici.
RETRAITES_DREES: dict[str, tuple[str, ...]] = {
    "cnav": ("cnav",),
    "msa": ("msa_salaries", "msa_exploitants"),
    "agirc_arrco": ("agirc_arrco",),
    "ircantec": ("ircantec",),
    "etat": ("fonction_publique_etat_civile", "fonction_publique_etat_militaire"),
    "cnracl": ("cnracl",),
    "fspoeie": ("fspoeie",),
    "erafp": ("erafp",),
    "cprp_sncf": ("sncf",),
    "crp_ratp": ("ratp",),
    "cnieg": ("cnieg",),
    "enim": ("enim",),
    "crpcen": ("crpcen",),
    "banque_de_france": ("banque_de_france",),
    "cavimac": ("cavimac",),
    "cpsti": ("rci_complementaire",),
    "cnavpl": ("cnavpl",),
    "cnbf": ("cnbf",),
}


#: Les sections de la CNAVPL, et la CREA, que la DREES ne compte pas une à
#: une : leurs cotisants et allocataires de droit direct, du recueil
#: statistique 2025 de la CNAVPL (``effectifs_sections_cnavpl.csv``,
#: 7 décembre 2026).
SECTIONS_CNAVPL = ("cprn", "cavom", "carmf", "carcdsf", "cavp", "carpimko", "carpv",
                   "cavamac", "cavec", "cipav", "crea")


def retraites_des_organismes(racine: Path) -> dict[str, dict]:
    """Les retraités de droit direct de chaque organisme, aux années où la
    DREES publie tous ses codes : la somme compte une fois par régime le
    polypensionné, comme l'enquête. Les sections de la CNAVPL, que la DREES
    ne dénombre pas, viennent du recueil de la CNAVPL, avec leurs cotisants ;
    ``source`` dit d'où vient chaque série."""
    series: dict[str, dict[int, int]] = {}
    for ligne in _lignes(racine / "reference" / "regimes" / "effectifs_retraites.csv"):
        series.setdefault(ligne["caisse"], {})[int(ligne["annee"])] = int(float(ligne["effectifs"]))
    lus: dict[str, dict] = {}
    for organisme, codes in RETRAITES_DREES.items():
        annees = sorted(set.intersection(*(set(series.get(code, {})) for code in codes)))
        if annees:
            lus[organisme] = {
                "annees": annees,
                "retraites": [somme_ordonnee(series[code][a] for code in codes) for a in annees],
                "source": "DREES",
            }
    sections: dict[str, dict[int, tuple[int, int]]] = {}
    for ligne in _lignes(racine / "reference" / "regimes" / "effectifs_sections_cnavpl.csv"):
        sections.setdefault(ligne["section"], {})[int(ligne["annee"])] = (
            int(ligne["cotisants"]), int(ligne["allocataires"]))
    for section in SECTIONS_CNAVPL:
        annees = sorted(sections[section])
        lus[section] = {
            "annees": annees,
            "retraites": [sections[section][a][1] for a in annees],
            "cotisants": [sections[section][a][0] for a in annees],
            "source": "CNAVPL",
        }
    return lus


#: Les champs du bloc ``caisse`` que le portage nomme autrement.
NOMS_DU_PORTAGE = {"gere_par": "gerePar", "cotisants_manquent": "cotisantsManquent",
                   "effectifs_manquent": "effectifsManquent",
                   "sans_rapport": "sansRapport"}


#: Un nombre qu'une phrase lit dans la règle de son régime, et l'unité qui suit.
_NOMBRE_DE_LA_REGLE = re.compile(r"\{regle\.(\w+)\.(\d+)\.(\w+)\}(\s[%€])?")


def ligne_en_vigueur(fiche: dict, bloc: str, tranche: int) -> dict:
    """La ligne d'une tranche en vigueur au jour où la fiche a été relue
    (``caisse.relue``), dans un bloc daté d'une fiche de régime : une ligne
    écrite d'avance attend son tour. Sans relecture, la dernière."""
    le = str(((fiche.get("caisse") or {}).get("relue") or {}).get("le", "9999"))
    siennes = [ligne for ligne in fiche.get(bloc) or []
               if ligne.get("tranche", 1) == tranche and str(ligne["du"]) <= le]
    return siennes[-1] if siennes else {}


def nombre_ecrit(valeur: float, unite: str) -> str:
    """Un nombre de la règle, à la française : une part en pour cent, et un
    montant au centime avec ses deux décimales (« 6,10 € »)."""
    lu = Decimal(str(valeur)) * (100 if unite.strip() == "%" else 1)
    lu = lu.quantize(Decimal(1)) if lu == lu.to_integral_value() else lu.normalize()
    if unite.strip() == "€" and lu.as_tuple().exponent == -1:
        lu = lu.quantize(Decimal("0.01"))
    return f"{lu:,f}".replace(",", " ").replace(".", ",")


def phrase_ecrite(texte: str, fiche: dict) -> str:
    """Une phrase de la fiche, les nombres de sa règle écrits : le code
    ``{regle.<bloc>.<tranche>.<champ>}`` lit la ligne en vigueur (:func:`ligne_en_vigueur`)."""
    def lire_la_regle(trouve: re.Match) -> str:
        bloc, tranche, champ, unite = trouve.groups(default="")
        valeur = ligne_en_vigueur(fiche, bloc, int(tranche)).get(champ)
        if valeur is None:
            raise ValueError(f"la phrase lit {bloc}.{tranche}.{champ}, que la règle n'a pas")
        return nombre_ecrit(valeur, unite) + unite

    return _NOMBRE_DE_LA_REGLE.sub(lire_la_regle, texte)


def regle_en_vigueur(fiche: dict, le: str) -> dict:
    """Ce qu'une fiche de régime dit de sa règle à une date et depuis : les
    lignes de ses blocs datés que cette date n'a pas closes, sans leurs notes, et
    ce que le modèle en couvre. Ce que les phrases de la fiche racontent."""
    regle = {bloc: [{cle: valeur for cle, valeur in ligne.items() if cle != "notes"}
                    for ligne in fiche.get(bloc) or []
                    if not ligne.get("au") or str(ligne["au"]) > le]
             for bloc in ("liquidation", "cotisation", "servi")}
    inventaire = fiche.get("inventaire") or {}
    regle["inventaire"] = {cle: inventaire[cle] for cle in
                           ("couverture", "manque", "raison_hors_champ") if cle in inventaire}
    return regle


def empreinte_de_la_regle(fiche: dict, le: str) -> str:
    """L'empreinte de :func:`regle_en_vigueur`, que ``caisse.relue`` garde
    depuis la dernière relecture des phrases (``scripts/relire_fiche.py``)."""
    ecrite = json.dumps(regle_en_vigueur(fiche, le), sort_keys=True, default=str,
                        ensure_ascii=False)
    return hashlib.sha256(ecrite.encode()).hexdigest()[:12]


def bulles(racine: Path) -> dict[str, dict]:
    """Le texte de chaque bulle de la page, lu dans le bloc ``caisse`` du
    fichier de son régime (action 196), rangé par ``rang``.

    Chaque bulle nomme son régime, le fichier qui la porte, et prend son nom
    pour titre quand elle n'en écrit pas un à elle ; ses textes sont
    rendus en paires « référence, identifiant », comme le portage les cite.
    """
    from .regimes import fichiers_de_regimes

    lues = []
    for _, fiche in fichiers_de_regimes(racine):
        caisse = fiche.get("caisse")
        if not caisse:
            continue
        bulle = {"regime": fiche["code"], "nom": fiche.get("nom")}
        for champ, valeur in caisse.items():
            if champ in ("ident", "raison_de_la_famille", "relue"):
                continue
            if champ == "textes":
                valeur = [[t["reference"], t.get("id")] for t in valeur]
            elif isinstance(valeur, str):
                valeur = phrase_ecrite(valeur, fiche)
            bulle[NOMS_DU_PORTAGE.get(champ, champ)] = valeur
        lues.append((caisse["rang"], caisse["ident"], bulle))
    return {ident: bulle for _, ident, bulle in sorted(lues, key=lambda l: l[0])}


def regimes_des_fiches(racine: Path) -> set[str]:
    """Les régimes qui ont une fiche sur le site : le seul compte que la page,
    son inventaire et ``docs/regimes.md`` donnent (22 décembre 2026)."""
    return {bulle["regime"] for bulle in bulles(racine).values()}
