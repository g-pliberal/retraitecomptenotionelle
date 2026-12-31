"""Ce que le moteur fait d'un univers de la proposition.

La pile se résout quand on fabrique les données (``docs/architecture.md``,
§ 4.8 et 13.5) : le moteur ne lit pas les couches une à une, il lit ce que
:func:`calcul_notionnel` en tire — le compte, rétroactif ou ouvert à la bascule
par une transition, les paramètres que les couches lui changent, le régime
unique qui remplace tous les autres à la bascule, le pilier capitalisé, la
garantie vieillesse, l'âge légal, la baisse par cinquièmes des pensions en
cours, le fonds des mauvaises années, et ce que la liquidation fictive de la
transition neutralise. C'est la fabrique qui le tire, pour le paquet
(``scripts/construire_donnees.py``) et pour la demande d'une étude : il reste
en Python (note de décision 0006), hors de ``scenarios/``, d'où il est venu le
15 novembre 2026 (action 161, étape 9e).

Il refuse ce qu'il ne sait pas faire (§ 6.7) : une fiche de la proposition qu'il
ne connaît pas, ou qu'une couche ajoute depuis une autre date que celle où il
l'applique ; un paramètre qu'il ne sait pas changer ; une neutralisation
qu'aucune liquidation ne connaît ; une combinaison que ses méthodes ne
calculent pas. Une valeur qu'il ne connaît pas l'arrête : c'est ce qui rend
l'ajout d'un univers sans risque.
"""

from __future__ import annotations

import typing
from dataclasses import dataclass
from enum import Enum

from ..config import Parametres
from .univers import ORIGINE, Univers

#: La transition qui ouvre le compte à la bascule.
_A_LA_BASCULE_DU_REVENU = {"date": "revenu.annee", "valeur": {"parametre": "annee_bascule"}}
_A_LA_BASCULE_DU_DEPART = {"date": "liquidation.date_effet", "valeur": {"parametre": "annee_bascule"}}
_A_LA_BASCULE_DE_L_ECHEANCE = {"date": "pension.echeance", "valeur": {"parametre": "annee_bascule"}}

#: Les fiches de la proposition que le moteur sait appliquer, et le ``depuis``
#: où il les applique : la couche qui les ajoute doit dire le même.
FICHES_DU_MOTEUR: dict[str, object] = {
    "compte_notionnel": ORIGINE,
    "indexation_du_compte": ORIGINE,
    "coefficient_de_conversion": ORIGINE,
    "age_de_reference": ORIGINE,
    "fusion_des_regimes": ORIGINE,
    "valorisation_des_droits_acquis": _A_LA_BASCULE_DU_REVENU,
    "capitalisation_obligatoire": _A_LA_BASCULE_DU_REVENU,
    "garantie_vieillesse": ORIGINE,
    "age_legal_de_la_proposition": _A_LA_BASCULE_DU_DEPART,
    "transition_des_pensions_en_cours": _A_LA_BASCULE_DE_L_ECHEANCE,
    "fonds_des_mauvaises_annees": _A_LA_BASCULE_DE_L_ECHEANCE,
}
#: Le compte, sans lequel le moteur ne calcule aucun univers de la proposition.
COMPTE = "compte_notionnel"
TRANSITION = "valorisation_des_droits_acquis"
#: Les paramètres qu'une couche sait changer, fiche par fiche : ce qui alimente
#: le compte, et la population dont la mortalité fait son diviseur.
PARAMETRES_DES_FICHES = {
    COMPTE: ("part_cotisation", "source_cotisations", "taux_cotisation_uniforme",
             "contributions_equilibre"),
    "coefficient_de_conversion": ("population_conversion",),
}
#: Ce qu'une couche d'un seul calcul sait neutraliser, et la neutralisation du
#: contexte de la liquidation qui l'applique (liste ``neutralisations``).
NEUTRALISATIONS_DU_CALCUL: dict[tuple[str, str], str] = {
    ("contributivite", "avantages_non_contributifs"): "avantages_non_contributifs",
    ("contributivite", "avpf"): "avpf",
    ("contributivite", "periodes_assimilees"): "periodes_assimilees",
    ("contributivite", "points_gratuits"): "points_gratuits",
    ("domaine", "decote_surcote"): "decote_surcote",
}


@dataclass(frozen=True)
class CalculNotionnel:
    """Ce que le moteur fait d'un univers de la proposition."""

    univers: str
    #: L'intitulé que porte le résultat.
    libelle: str
    #: Une transition : le droit réel jusqu'à la bascule, les droits acquis
    #: valorisés, puis le compte ; sinon, le compte depuis l'origine.
    prospectif: bool
    #: Les paramètres que les couches changent, résolus, par nom.
    modifications: tuple[tuple[str, object], ...]
    #: Un régime unique remplace tous les régimes à la bascule ; sinon, chacun
    #: garde ses taux et son assiette.
    fusion: bool
    capitalisation: bool
    garantie: bool
    age_legal: bool
    #: Les pensions déjà servies à la bascule vont par cinquièmes à celle du
    #: compte, chaque caisse à sa date.
    transition: bool
    #: 1 % des pensions, dès la bascule, pour les années où l'indice du compte
    #: les ferait baisser.
    fonds: bool
    #: Ce que la liquidation fictive de la transition neutralise.
    neutralisations: frozenset[str]

    def donnees(self) -> dict:
        """Ce que le paquet du site porte : le portage ne résout pas les
        couches, la fabrication l'a fait (§ 13.5). Tiré sans paramètres, un
        paramètre qui se lit dans un autre y reste un renvoi,
        ``{"parametre": "taux_cotisation_liberal"}``, que le site lit sous ses
        propres réglages."""
        return {
            "univers": self.univers, "libelle": self.libelle,
            "prospectif": self.prospectif,
            "modifications": {nom: (valeur.value if isinstance(valeur, Enum) else valeur)
                              for nom, valeur in self.modifications},
            "fusion": self.fusion,
            "capitalisation": self.capitalisation, "garantie": self.garantie,
            "age_legal": self.age_legal, "transition": self.transition,
            "fonds": self.fonds,
            "neutralisations": sorted(self.neutralisations),
        }


def calcul_notionnel(univers: Univers, parametres: Parametres | None) -> CalculNotionnel:
    """Ce que le moteur fait de ``univers``, sous ``parametres`` ; ce qu'il ne
    sait pas faire l'arrête. Sans paramètres, les valeurs restent telles que
    les couches les écrivent : c'est la forme que le paquet du site porte."""
    nom = univers.id
    if univers.est_le_droit_reel:
        raise ValueError(f"univers {nom} : le droit réel se calcule par l'échéancier")
    for couche in univers.de_l_univers:
        for operation in couche.operations:
            if operation.operation in ("ajouter", "ajouter_une_transition"):
                attendu = FICHES_DU_MOTEUR.get(operation.fiche)
                if operation.fiche not in FICHES_DU_MOTEUR:
                    raise ValueError(f"univers {nom} : le moteur ne sait pas appliquer "
                                     f"la fiche {operation.fiche}")
                if couche.depuis != attendu:
                    raise ValueError(f"univers {nom} : le moteur applique {operation.fiche} "
                                     f"depuis {attendu}, la couche {couche.id} dit {couche.depuis}")
            if operation.operation == "changer_un_parametre" and couche.depuis != ORIGINE:
                raise ValueError(f"univers {nom} : le moteur ne change un paramètre que depuis "
                                 f"l'origine, la couche {couche.id} dit {couche.depuis}")
    if not univers.ajoute(COMPTE):
        raise ValueError(f"univers {nom} : le moteur ne calcule la proposition que sur "
                         "le compte notionnel, qu'aucune couche n'ajoute")

    types = typing.get_type_hints(Parametres)
    modifications = {}
    for fiche, parametre, valeur in univers.changements:
        if parametre not in PARAMETRES_DES_FICHES.get(fiche, ()):
            raise ValueError(f"univers {nom} : le moteur ne sait pas changer "
                             f"{fiche}.{parametre}")
        if parametres is None:
            pass                        # la forme du paquet, que le site résout
        elif isinstance(valeur, dict):
            valeur = getattr(parametres, valeur["parametre"])
        elif isinstance(types[parametre], type) and issubclass(types[parametre], Enum):
            valeur = types[parametre](valeur)
        modifications[parametre] = valeur

    neutralisations = set()
    for operation in univers.calcul:
        cle = operation.selecteur
        if operation.operation != "neutraliser" or cle not in NEUTRALISATIONS_DU_CALCUL:
            raise ValueError(f"univers {nom} : aucune liquidation ne sait « {operation} »")
        neutralisations.add(NEUTRALISATIONS_DU_CALCUL[cle])

    prospectif = univers.transition is not None
    if prospectif and univers.transition.transition != TRANSITION:
        raise ValueError(f"univers {nom} : le moteur ne connaît que la transition {TRANSITION}")
    capitalisation = univers.ajoute("capitalisation_obligatoire")
    garantie = univers.ajoute("garantie_vieillesse")
    if capitalisation and not garantie:
        raise ValueError(f"univers {nom} : le pilier se sert avec la garantie, qui le regarde")
    transition = univers.ajoute("transition_des_pensions_en_cours")
    if transition and prospectif:
        raise ValueError(f"univers {nom} : une réforme qui commence à la bascule laisse leur "
                         "droit aux pensions en cours, qui n'ont donc pas de transition")
    fonds = univers.ajoute("fonds_des_mauvaises_annees")
    if fonds and not transition:
        raise ValueError(f"univers {nom} : le fonds des mauvaises années prend sur les pensions "
                         "en cours comme sur les nouvelles, et ne va qu'avec leur transition")
    return CalculNotionnel(
        univers=nom,
        libelle=univers.libelle or univers.nom,
        prospectif=prospectif,
        modifications=tuple(sorted(modifications.items())),
        fusion=univers.ajoute("fusion_des_regimes"),
        capitalisation=capitalisation,
        garantie=garantie,
        age_legal=univers.ajoute("age_legal_de_la_proposition"),
        transition=transition,
        fonds=fonds,
        neutralisations=frozenset(neutralisations),
    )
