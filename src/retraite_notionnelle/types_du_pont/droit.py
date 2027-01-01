"""Les types du droit que le pont échange (action 161, étape 1 du retrait des
règles Python) : ce que les étapes du scénario 1 écrivent — pensions,
avantages, compléments, cumul, départs, foyer, liquidation, réversion,
seconde liquidation —, sans aucun corps de règle. Ils logeaient dans les
fichiers de ``droit/``, qui les réimportent le temps du retrait ; leurs jumeaux
sont ceux de ``moteur/js/droit/``.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from ..calendrier import DateMois
from ..donnees.chargement import Fiabilite
from ..noyau import vocabulaire
from ..somme import somme_ordonnee

if TYPE_CHECKING:
    from .carriere import Carriere

#: La version du schéma de l'étape que :meth:`Foyer.donnees` suit.
SCHEMA_DU_FOYER = 1

#: La version du schéma de la réversion que :meth:`Reversion.donnees` suit.
SCHEMA_DE_LA_REVERSION = 1



@dataclass(frozen=True)
class PensionRegime:
    """Pension annuelle brute servie par un régime."""

    regime: str
    montant: float
    type_calcul: str
    detail: str
    fiabilite: Fiabilite
    #: Quand les régimes liquident à des dates différentes
    #: (``moteur/js/droit/departs.js``) : la date d'effet de cette
    #: pension (AAAA-MM-JJ), et son montant à cette date, dans ses euros. Le
    #: champ ``montant`` est alors celui du départ déclaré — la pension servie
    #: avant lui y est menée, celle qui commence après y est ramenée par les
    #: prix. ``None`` pour un départ unique, où tout liquide à la même date.
    date_effet: str | None = None
    montant_a_l_effet: float | None = None
    #: La prestation versée en une fois, sous le seuil de points d'un régime
    #: qui en a un (le RAFP, décret n° 2004-569, article 9), ou la petite
    #: pension que son régime remplace par un versement unique — le régime
    #: général, l'Agirc-Arrco, l'Ircantec (:func:`~.completer.verser_en_capital`)
    #: — : ce capital, en euros de la liquidation ; ``None`` pour une rente.
    #: ``montant`` reste la rente qu'il remplace, et la réversion sait qu'il
    #: n'y en a pas après lui quand sa fiche le dit (``rien_apres_un_capital``).
    capital: float | None = None
    #: La majoration pour conjoint à charge que la pension porte (L. 351-13),
    #: depuis chaque date où elle change : ``((date, montant), ...)``, en
    #: euros courants, sans revalorisation. Celle de la date d'effet est dans
    #: ``montant`` ; la revalorisation sert celle de chaque échéance
    #: (:func:`majoration_du_conjoint`, fiche ``majoration_conjoint_a_charge``).
    conjoint: tuple[tuple[str, float], ...] = ()
    #: La majoration du commerçant dont le conjoint a l'âge (régime des
    #: conjoints de l'Organic, 1973-2003 ; fiche
    #: ``organic_conjoints_prestations``), aux euros de la date d'effet : elle
    #: est dans ``montant`` et se revalorise avec lui ; la réversion se compte
    #: sans elle.
    majoration_des_conjoints: float = 0.0
    #: Le minimum de pension des industries électriques et gazières (annexe 3,
    #: article 19, II ; ``moteur/js/droit/minimum_ieg.js``) : le complément qui
    #: porte la pension à lui, dans ``montant`` et aux mêmes euros, que la
    #: réversion se compte sans lui, et la durée de services qui l'ouvre —
    #: quinze, trente ou trente-cinq ans, zéro à moins —, dont chaque échéance
    #: le revoit. ``minimum_a_l_effet`` est celui que ``montant_a_l_effet``
    #: servait, qui n'est pas celui du départ déclaré quand il l'a précédé.
    minimum_ieg: float = 0.0
    annees_du_minimum: int = 0
    minimum_a_l_effet: float = 0.0
    #: Le salaire minimal de la même pension (annexe 3, article 19, I et IV ;
    #: ``moteur/js/droit/salaire_minimal_ieg.js``) après sa date d'effet, chaque
    #: fois ``((jour, rapport), ...)``, en multiples de la pension de cette date :
    #: ce que les relèvements de son coefficient en font, que la revalorisation
    #: sert ; ou, quand l'agent n'y a pas droit, la pension que sa réversion lit.
    releves_du_salaire_minimal: tuple[tuple[str, float], ...] = ()
    salaire_minimal_de_la_reversion: tuple[tuple[str, float], ...] = ()
    #: Ce que la réversion du régime général lit du maximum des pensions
    #: (fiche ``pension_maximale_regime_general``), aux euros de ``montant`` :
    #: ce que le maximum a retiré de la pension calculée, que la réversion
    #: reprend, la caisse la calculant sur la pension « sans être comparé[e] au
    #: minimum et au maximum » ; ce que la surcote ajoute à la pension ramenée,
    #: que le maximum de la réversion laisse passer (circulaire Cnav n° 2018-4,
    #: § 5) ; le coefficient de l'ajournement d'avant 1983 ou du taux acquis au
    #: 31 mars 1983, qui multiplie le maximum « opposable à l'assuré »
    #: (circulaire n° 120/82, § 4).
    ecretement_du_maximum: float = 0.0
    surcote: float = 0.0
    coefficient_du_maximum: float = 1.0
    #: Ce que le plafond du minimum contributif ne compte pas de la pension
    #: (R. 173-7), aux euros de ``montant`` : la surcote des trimestres cotisés
    #: après l'âge légal et au-delà de la durée du régime général. Rien quand un
    #: minimum de pension l'a effacée.
    hors_ecretement: float = 0.0
    #: La pension a-t-elle été liquidée sur la durée d'assurance maximum que sa
    #: date d'effet prenait en compte — 120 trimestres avant 1972, 128 en 1972,
    #: 136 en 1973, 144 en 1974 — ? Les majorations forfaitaires de 1972 à 1982
    #: le lisent (fiche ``majorations_forfaitaires_1972_1982``).
    sur_la_duree_maximum: bool = False
    #: La pension liquidée à nouveau à un jour, aux règles de ce jour, que la
    #: revalorisation sert depuis ce jour si elle passe la pension servie :
    #: ``(jour, montant en euros de ce jour)``. Les pensions de Mayotte servies
    #: au 1er janvier 2003 (ordonnance n° 2002-411, article 21, I ;
    #: ``liquider.liquidee_a_nouveau``). ``None`` : aucune.
    liquidee_a_nouveau: tuple[str, float] | None = None
    #: Les paliers de la pension : ``((jour, montant), ...)``, le montant que
    #: la pension vaut depuis chaque jour, aux euros de sa date d'effet, que la
    #: revalorisation sert s'il passe la pension servie. L'accroissement du code
    #: de 1964 accordé par quarts jusqu'au 1er décembre 1967 (loi n° 64-1339,
    #: article 5 ; ``liquider.liquidationParQuarts``). Vide : aucun.
    paliers: tuple[tuple[str, float], ...] = ()
    #: La pension de la caisse des navigants (première tranche) : les
    #: trimestres cotisés ou rachetés avant la limite de la pension, le facteur
    #: de sa décote, et les trimestres valables, gratuits compris, que la
    #: majoration temporaire lit (``temporaire.majorationNavigants``).
    #: ``None`` : une autre pension.
    navigants: tuple[float, float, float] | None = None
    #: La bonification pour enfants de cette pension des navigants, liquidée
    #: de 2005 au 31 octobre 2023 : sa part du plafond annuel de la sécurité
    #: sociale, décote faite, et le jour depuis lequel elle ne suit plus le
    #: plafond « en vigueur » (R. 6527-45 du code des transports), que la
    #: revalorisation lit (``revalorisation.bonificationAuPlafondALEcheance``).
    #: ``None`` : une autre pension.
    bonification_au_plafond: tuple[float, str] | None = None
    #: Les points d'une pension de l'ASV dont la valeur de service suit une
    #: grille par tranche d'acquisition (L. 645-5) : ``(points, ((année,
    #: points acquis), ...))``, que la revalorisation lit pour servir chaque
    #: exercice à sa valeur (``liquider.valeurDeLExercice``). ``None`` : une
    #: autre pension.
    points_de_la_grille: tuple[float, tuple[tuple[int, float], ...]] | None = None
    #: Les planchers auxquels l'étape « compléter » a comparé la pension,
    #: chacun ``(nature, montant)`` — ``minimum``, la pension minimum d'avant
    #: le 1er avril 1983 (L. 345) ; ``avts`` et ``pension_d_invalidite``, le
    #: plancher de la pension substituée (L. 341-15) —, et la pension d'avant
    #: eux, aux euros de sa date d'effet. Les majorations forfaitaires de 1972
    #: à 1982 relèvent celle-ci, et des planchers ceux que leur version nomme :
    #: elles s'appliquaient « au montant de base, avant comparaison au minimum
    #: et au maximum » (exposé de la Cnav, « Montant de la retraite personnelle »).
    planchers: tuple[tuple[str, float], ...] = ()
    avant_les_planchers: float = 0.0
    #: Le coefficient d'abattement qu'une pension de complémentaire
    #: d'indépendant a reçu, que sa réversion retire : « calculée sans qu'il
    #: soit tenu compte de l'abattement pratiqué sur la pension de l'assuré »
    #: (règlement du RCI, article 20) ; de même le coefficient d'anticipation
    #: de l'Agirc-Arrco (fiche ``reversion_agirc_arrco``) ; ou le coefficient,
    #: minoration comme majoration, de la complémentaire et de l'ASV d'un
    #: médecin, que sa réversion relève (règlements de la CARMF de 2026,
    #: articles 16 et 6). ``None`` : aucun.
    abattement_des_points: float | None = None
    #: La part, de 0 à 1, que la caisse de Nouvelle-Calédonie peut retenir de
    #: cette pension sans la porter sous son minimum (Lp. 232-6), que chaque
    #: échéance lit (``commun.minorationServie``). ``None`` : une autre pension,
    #: ou un calcul sans ce minimum.
    minoration_au_plus: float | None = None


@dataclass(frozen=True)
class AvantageApplique:
    """Effet en euros d'un avantage non contributif du droit positif.

    Les trois avantages s'appliquent dans cet ordre, et l'ordre compte : la
    MDA ajoute des trimestres, donc modifie la décote et la proratisation AVANT
    que la majoration ne multiplie, et le minimum ne comble qu'ensuite. Leurs
    effets s'additionnent exactement au total : c'est ce qui rend la cascade
    vérifiable ligne à ligne.
    """

    code: str
    libelle: str
    montant: float
    detail: str = ""
    #: Part de chaque régime, dans l'ordre des pensions, quand l'avantage se
    #: répartit entre eux — la majoration pour enfants, plafond compris, et le
    #: minimum contributif.
    par_regime: tuple[tuple[str, float], ...] = ()
    #: Ce que les enfants À CHARGE à la date d'effet ajoutent à la majoration
    #: pour enfants, régime par régime, depuis chaque date où leur nombre
    #: change, la première étant la date d'effet : ``((date, ((régime, part),
    #: ...)), ...)``. Les parts de la première sont dans ``par_regime`` ; elles
    #: cessent avec la charge (:func:`parts_de_la_majoration`, fiche
    #: ``majoration_enfants_a_charge_agirc_arrco``).
    a_charge: tuple[tuple[str, tuple[tuple[str, float], ...]], ...] = ()
    #: Ce que les enfants qui n'ont pas au départ l'âge que leur régime demande
    #: ajoutent à la majoration, depuis chaque jour où l'un d'eux l'atteint, la
    #: première étape, vide, étant la date d'effet (fiche
    #: ``majoration_enfants_debut``).
    a_venir: tuple[tuple[str, tuple[tuple[str, float], ...]], ...] = ()
    #: Le jour où ``par_regime`` se lit, quand ce n'est pas celui de la première
    #: étape : le départ déclaré, pour qui prend ses pensions à plusieurs dates.
    #: Les étapes d'une pension prise avant lui qu'il a passées y sont comprises.
    lue_au: str | None = None
    #: Les parts de la majoration pour enfants nés ou élevés, régime par régime,
    #: sans le coefficient d'anticipation qui a pu réduire celles de
    #: ``par_regime``, sous le même plafond : ce que la réversion reprend quand
    #: sa version le dit (:func:`parts_sans_anticipation`, fiche
    #: ``reversion_agirc_arrco``).
    par_regime_sans_anticipation: tuple[tuple[str, float], ...] = ()
    #: Les mêmes, avant ce plafond, qui borne la majoration de chaque allocataire :
    #: la réversion prend la sienne sur elles, à son taux et pour la part du
    #: conjoint, puis la compare à lui.
    par_regime_avant_plafond: tuple[tuple[str, float], ...] = ()


@dataclass(frozen=True)
class MajorationProportionnelle:
    """Ce que les plans de revalorisation de 1997 à 2008 ajoutent à la
    retraite proportionnelle du chef d'exploitation
    (:func:`majoration_retraite_proportionnelle`)."""

    #: Le nombre minimal annuel moyen de points, A ou C, et le nombre annuel
    #: moyen n de la pension, au plancher de seize.
    minimum: float
    moyenne: float
    #: Les années retenues, DCE, trente-sept et demie au plus.
    duree: float
    #: Les points ajoutés, minorés et réduits à la part servie, ceux des
    #: années de conjoint compris, et leur montant.
    points: float
    complement: float
    fiabilite: Fiabilite
    #: Ceux des années de conjoint et d'aide familial : le nombre minimal
    #: annuel B (ou C), les années retenues, les points qu'elles ajoutent,
    #: minorés (:func:`_points_des_conjoints`).
    conjoint_minimum: float = 0.0
    conjoint_annees: float = 0.0
    conjoint_points: float = 0.0


@dataclass(frozen=True)
class MinimumEcrete:
    """Ce que la révision du minimum contributif relit après le départ : sa
    majoration « est révisée lorsque le montant des avantages personnels de
    retraite a varié », et le plafond auquel le total des pensions se compare
    est celui de l'entrée en jouissance, « revalorisé [...] dans les
    conditions prévues à l'article L. 161-23-1 » (R. 173-8). En euros de la
    liquidation."""

    #: Le complément de tous les régimes, avant l'écrêtement. Celui d'une
    #: pension servie à un plancher plus haut ne se révise pas : ni lui, ni
    #: ``par_regime`` ne le comptent.
    avant_ecretement: float
    #: Ce qui sépare les pensions du plafond de l'article L. 173-2 : le
    #: plafond, moins les pensions sans le complément, leur majoration pour
    #: enfants comprise et leur surcote non, celles d'autres départs et les
    #: pensions étrangères qu'il compte ; négatif quand elles le dépassent.
    marge: float
    #: Le complément de chaque régime, après l'écrêtement.
    par_regime: tuple[tuple[str, float], ...]
    #: Ce qu'un euro de complément prend sous le plafond : lui, et la
    #: majoration pour enfants qui se calcule sur lui.
    poids: float = 1.0


@dataclass(frozen=True)
class PetitePension:
    """Ce que la majoration exceptionnelle des petites pensions relit d'une
    pension de base liquidée avant le 1er septembre 2023 (loi n° 2023-270,
    article 18, V ; décret n° 2023-754, article 3 ; circulaire Cnav
    n° 2023-21) : ``majorerLesPetitesPensions`` de ``moteur/js/revalorisation.js``
    la calcule le mois où elle est due, sur ce que les pensions servent alors.
    Ses régimes sont ceux qui portent le minimum contributif : le régime
    général, les régimes des artisans et des commerçants qu'il a intégrés,
    celui des salariés agricoles et celui des cultes. En euros de la date
    d'effet de la pension."""

    #: Le régime « concerné », qui sert la pension et doit la majoration.
    regime: str
    #: Liquidée au taux plein, par la durée, l'âge ou l'inaptitude
    #: (circulaire, 2.2).
    taux_plein: bool
    #: Les durées cotisée et validée dans le régime, en trimestres, et la
    #: durée d'assurance maximum de la génération (L. 351-1, troisième
    #: alinéa), qui proratise la majoration sur la première et son plafond
    #: sur la seconde (circulaire, 3.1 et 3.2.2).
    cotisee: int
    validee: int
    maximum: int
    #: Les trimestres cotisés tous régimes de base, français et étrangers,
    #: quatre par an au plus, l'AVPF exclue : cent vingt ouvrent la majoration
    #: (circulaire, 2.3).
    cotises_tous_regimes: int


@dataclass(frozen=True)
class EligibleAgricole:
    """La pension des non-salariés agricoles, que la pension majorée de
    référence relève et dont le complément différentiel de la RCO lit les
    durées (``pensionMajoree`` de ``moteur/js/droit/completer.js``,
    ``complementDifferentiel`` de ``moteur/js/droit/completer.js``).

    Les deux minima ne comptent, avant 2026, que les périodes accomplies « à
    titre exclusif ou principal » ; depuis, aussi celles à titre secondaire
    (D. 732-110, D. 732-166-1). La qualité de chef se lit année par année
    (``Carriere.qualiteAgricole`` de ``moteur/js/carriere.js``).
    """

    #: Indice de la pension dans :attr:`Pensions.regimes`.
    indice: int
    #: Liquidée au taux plein dans le régime : durée requise, âge du taux
    #: plein, inaptitude ou handicap (L. 732-54-1, L. 732-63 depuis 2023).
    taux_plein: bool
    #: La durée tous régimes atteint-elle la durée requise ? Ce que le
    #: complément de la RCO demandait jusqu'en août 2023 (L. 732-63, I, 2°).
    duree_requise_atteinte: bool
    #: Coefficient de surcote déjà incorporé au montant, que la PMR retire
    #: avant de comparer (D. 732-111, D. 732-112).
    surcote: float
    #: Durée d'assurance non salariée agricole, en trimestres : celle des
    #: années, sans les trimestres pour enfants.
    duree: int
    #: Celle des années de chef d'exploitation, DCE : le reste de ``duree``
    #: est celui du conjoint collaborateur ou de l'aide familial, que la PMR
    #: servait à un montant réduit de 2009 à 2021, hors
    #: ``collaborateur_regularise``, et que le complément
    #: différentiel ne compte pas (D. 732-111, D. 732-166-1, II).
    chef: int
    #: Les trimestres pour enfants que le régime porte, que les durées
    #: comptent depuis 2026 (D. 732-110, D. 732-166-3).
    enfants: int
    #: La durée de référence DR, en trimestres : celle de la retraite
    #: forfaitaire (R. 732-61, 1°), 150 au moins (D. 732-111, D. 732-166-4).
    reference: int
    #: Celle des années de collaborateur de 1999 à 2008, que la PMR de 2009 à
    #: 2021 sert au montant du chef, présumées cotisées par qui a régularisé sa
    #: situation (D. 732-110, II, 3° ; D. 732-111) ; ``chef`` ne la compte pas.
    collaborateur_regularise: int = 0
    #: Celle des années de collaborateur d'avant 1999, du conjoint participant
    #: aux travaux, que les plans de revalorisation de 1998 à 2008 portent à un
    #: minimum de points (D. 732-123, D. 732-145) ; ``chef`` ne la compte pas.
    conjoint_avant_1999: int = 0
    #: Les trimestres des années au foyer que le régime général compte (L. 381-1), et ceux des
    #: enfants qu'il porte alors : la PMR d'une pension prise avant 2002 les ajoute à la durée
    #: exigée (D. 732-109, 1° et dernier alinéa).
    au_foyer: int = 0
    #: Ce que les points des trimestres d'enfants valent dans la pension, avant
    #: surcote (D. 732-74), que la moyenne des plans de revalorisation de 1997
    #: à 2008 ne lit pas (D. 732-113).
    pension_des_enfants: float = 0.0
    #: Les trimestres et les années de chef à titre secondaire que la retraite
    #: forfaitaire ne compte pas (``anneesHorsForfait`` de ``moteur/js/droit/liquider.js``) : la retraite
    #: proportionnelle est la pension moins le forfait des autres, et la durée
    #: de chef reconstituée d'une pension prise avant 1997 se minore de quinze
    #: points par année (D. 732-110, III).
    hors_forfait: int = 0
    annees_hors_forfait: int = 0


@dataclass(frozen=True)
class ChefDExploitation:
    """Ce que le relèvement de septembre 2023 relit d'un chef d'exploitation
    parti avant : le taux plein ouvre depuis les points gratuits et le
    complément différentiel de la RCO à qui n'avait pas la durée requise tous
    régimes (loi n° 2023-270, article 18, VI) ;
    ``releverLesExploitants`` de ``moteur/js/revalorisation.js`` les
    calcule au 1er septembre 2023, sur ce que ses pensions servent alors."""

    #: Le régime de base des non-salariés agricoles.
    regime: str
    #: Son taux plein, la durée requise, ses durées et sa durée de référence
    #: (:class:`EligibleAgricole`).
    eligible: object
    #: Les points de RCO acquis à la liquidation au titre des années de chef,
    #: par cotisation ou à titre gratuit : le N du complément (D. 732-166-4,
    #: :func:`points_rco_de_chef`).
    points: float
    #: Les points gratuits que le taux plein ouvre, quand la durée requise ne
    #: les avait pas ouverts à la liquidation (L. 732-56, D. 732-154).
    gratuits: float
    #: Le complément différentiel a-t-il été servi à la liquidation ?
    complement: bool


@dataclass(frozen=True)
class ExploitantAgricole:
    """Ce que la révision des pensions des non-salariés agricoles déjà
    liquidées relit de leur liquidation : les plans de revalorisation de 1997
    à 2008, servis chaque année à la règle des pensions dues cette année-là —
    celles prises avant 1997 comprises —, puis la pension majorée de référence
    que la loi n° 2008-1330 ouvre en 2009 aux pensions prises avant
    (``reviserLesExploitants`` de ``moteur/js/revalorisation.js``)."""

    #: Le régime de base des non-salariés agricoles.
    regime: str
    #: La carrière du départ qui l'a liquidée, sa date d'effet comprise.
    carriere: object
    #: Son :class:`EligibleAgricole`.
    eligible: object
    #: Sa durée d'assurance, en trimestres.
    trimestres: int
    #: La pension de base avant les plans et la pension majorée de référence.
    pension: PensionRegime
    #: La majoration des plans servie à la liquidation (:class:`MajorationProportionnelle`).
    plans: MajorationProportionnelle | None
    #: La pension majorée de référence servie à la liquidation, en euros de
    #: la date d'effet : celle d'une pension prise de 2009 à 2021 se refait
    #: depuis 2022 à la règle unique (loi n° 2021-1679, article 1er, II).
    pmr: float = 0.0
    #: La durée de chef d'une pension prise avant 1997, en trimestres, que ses
    #: points au compte reconstituent pour la pension majorée de référence de
    #: 2009 (:func:`duree_de_chef_reconstituee`) ; ``None`` pour une autre.
    chef_reconstitue: float | None = None


#: Ce que le droit fait d'une pension, pour un mois d'activité.
LIBRE = "libre"


INTEGRAL = "integral"


PLAFONNEE = "plafonnee"


NON_DUE = "non_due"


SUSPENDUE = "suspendue"


REDUITE = "reduite"


SEUIL_NON_PUBLIE = "seuil_non_publie"


NON_CALCULE = "non_calcule"


#: L'ordre où se dit le statut d'un mois : celui de la pension la plus
#: touchée.
PRIORITE = (NON_DUE, SUSPENDUE, REDUITE, SEUIL_NON_PUBLIE, NON_CALCULE, PLAFONNEE,
            INTEGRAL, LIBRE)


@dataclass(frozen=True)
class PensionEnCumul:
    """Ce que le droit fait d'une pension, des mois d'une tranche."""

    regime: str
    #: :data:`LIBRE`, :data:`INTEGRAL`, :data:`PLAFONNEE`, :data:`NON_DUE`,
    #: :data:`SUSPENDUE`, :data:`REDUITE`, :data:`SEUIL_NON_PUBLIE` ou
    #: :data:`NON_CALCULE`.
    statut: str
    #: La version de la fiche qui le dit, et pourquoi.
    regle: str
    motif: str
    #: La pension du mois, et ce qui n'en est pas servi, en euros de l'année.
    montant: float
    reduction: float
    #: Le plafond mensuel de la règle qui la touche, ou ``None``.
    plafond: float | None = None

    def donnees(self) -> dict:
        return {"regime": self.regime, "statut": self.statut, "regle": self.regle,
                "motif": self.motif, "montant": self.montant, "reduction": self.reduction,
                "plafond": self.plafond}


@dataclass(frozen=True)
class TrancheDeCumul:
    """Des mois consécutifs d'une même année, où le droit traite chaque pension
    de la même façon. Les montants sont mensuels, en euros de l'année."""

    debut: DateMois
    #: Le premier mois qui n'en est plus.
    fin: DateMois
    #: Le revenu brut de l'activité, et toutes les pensions servies, avant
    #: réduction.
    revenu: float
    pensions: float
    #: Le plafond de la règle qui touche la pension, ou ``None``.
    plafond: float | None
    par_regime: tuple[PensionEnCumul, ...]

    @property
    def mois(self) -> int:
        return self.fin.rang - self.debut.rang

    @property
    def reduction(self) -> float:
        """Ce qui n'est pas servi, par mois."""
        return somme_ordonnee(p.reduction for p in self.par_regime)

    @property
    def principale(self) -> PensionEnCumul | None:
        """La pension qui dit le statut de la tranche : la plus touchée."""
        return min(self.par_regime, key=lambda p: PRIORITE.index(p.statut), default=None)

    @property
    def statut(self) -> str:
        principale = self.principale
        return principale.statut if principale is not None else LIBRE

    def donnees(self) -> dict:
        principale = self.principale
        return {"debut": jour(self.debut), "fin": jour(self.fin), "mois": self.mois,
                "statut": self.statut,
                "regle": principale.regle if principale is not None else None,
                "motif": principale.motif if principale is not None else None,
                "revenu": self.revenu, "pensions": self.pensions, "plafond": self.plafond,
                "reduction": self.reduction,
                "par_regime": [p.donnees() for p in self.par_regime]}


@dataclass(frozen=True)
class Cumul:
    """L'activité exercée après le départ, et ce que chaque pension en garde."""

    debut: DateMois
    fin: DateMois
    affiliation: str
    #: ``dernier`` ou ``autre``.
    employeur: str
    #: Le groupe de régimes dont relève l'activité (:func:`groupe_de_l_activite`).
    groupe: str | None
    #: Le mois où le cumul devient intégral, s'il le devient pendant l'activité.
    integral_depuis: DateMois | None
    tranches: tuple[TrancheDeCumul, ...]

    @property
    def non_servi(self) -> float:
        """Ce que l'activité fait perdre de pension, en tout, en euros de
        chaque année."""
        return somme_ordonnee(t.reduction * t.mois for t in self.tranches)

    def donnees(self) -> dict:
        return {"debut": jour(self.debut), "fin": jour(self.fin),
                "affiliation": self.affiliation, "employeur": self.employeur,
                "groupe": self.groupe,
                "integral_depuis": (jour(self.integral_depuis)
                                    if self.integral_depuis is not None else None),
                "non_servi": self.non_servi,
                "tranches": [t.donnees() for t in self.tranches]}


def jour(date_mois: DateMois) -> str:
    return f"{date_mois.annee:04d}-{date_mois.mois:02d}-01"


@dataclass(frozen=True)
class DemandeExaminee:
    """Une pension dont la personne dit la date de demande, et la date où le
    modèle la sert : la demandée quand elle vient après la présumée, la
    présumée sinon, avec sa raison."""

    regime: str
    demandee: DateMois
    #: Le mois où la pension commence ; ``None`` sans pension de ce régime.
    retenue: DateMois | None
    #: ``demande`` : la date demandée ; ``depart``, ``ouverture``, ``sortie``,
    #: ``invalidite``, ``radiation`` ou ``limite_d_age`` : la date présumée,
    #: que la demande
    #: n'avance pas ;
    #: ``ensemble`` : celle de la pension que la loi lui attache ;
    #: ``sans_pension`` : la carrière n'a pas de pension dans ce régime.
    motif: str

    def donnees(self) -> dict:
        return {"regime": self.regime, "demandee": jour(self.demandee),
                "retenue": None if self.retenue is None else jour(self.retenue),
                "motif": self.motif}


#: Les trois barèmes de l'allocation : une personne seule ; un couple dont la
#: personne est seule allocataire, au plus le montant d'une personne seule
#: (D. 815-1, a) ; un couple dont les deux membres le sont, qui se partagent
#: le montant du couple par moitié (D. 815-1, b).
PERSONNE_SEULE = "personne_seule"


COUPLE = "couple"


DEUX_ALLOCATAIRES = "deux_allocataires"


#: Ce que la cascade des avantages dit de chacun.
DETAILS = {
    PERSONNE_SEULE: "allocation différentielle, barème d'une personne seule",
    COUPLE: ("allocation différentielle, plafond du couple, au plus le montant "
             "d'une personne seule"),
    DEUX_ALLOCATAIRES: ("allocation différentielle, barème d'un couple "
                        "d'allocataires, servie par moitié"),
}


#: Ce qu'elle en dit avant 2007, quand le minimum tient en deux étages.
DETAILS_DEUX_ETAGES = {
    PERSONNE_SEULE: ("allocation aux vieux travailleurs salariés et allocation "
                     "supplémentaire, sous le plafond d'une personne seule"),
    COUPLE: ("allocation aux vieux travailleurs salariés et allocation "
             "supplémentaire, sous le plafond du couple"),
    DEUX_ALLOCATAIRES: ("allocation aux vieux travailleurs salariés et allocation "
                        "supplémentaire du ménage, sous le plafond du couple, "
                        "servie par moitié"),
}


@dataclass(frozen=True)
class Foyer:
    """Ce que l'étape « foyer et net » écrit, à une date."""

    personne: str
    #: La date à laquelle les ressources sont lues : l'effet de la
    #: liquidation, ou l'échéance (AAAA-MM-JJ).
    date: str | None
    #: Toutes les pensions que le bénéficiaire reçoit, régimes provisionnés,
    #: majorations et pensions étrangères compris.
    ressources: float
    #: L'ASPA : le complément jusqu'au barème, nul quand les ressources
    #: l'atteignent — pour un couple d'allocataires, la part de la personne.
    minimum_vieillesse: float
    #: Le barème lu, quand l'allocation est ouverte : celui d'une personne
    #: seule, ou le plafond du couple.
    plafond: float | None
    fiabilite: Fiabilite
    #: Celles des ressources qu'un autre État sert, à part des pensions
    #: françaises : l'allocation ne complète que ce qu'elles laissent.
    etrangeres: float = 0.0
    #: Le barème du foyer : :data:`PERSONNE_SEULE`, :data:`COUPLE` ou
    #: :data:`DEUX_ALLOCATAIRES`.
    bareme: str = PERSONNE_SEULE
    #: Les ressources du conjoint, que le plafond du couple compte avec les
    #: siennes : déclarées, nulles sinon ; nulles sans conjoint.
    ressources_conjoint: float = 0.0
    #: Avant 2007, le minimum à deux étages (:func:`avant_l_aspa`) : il ne
    #: porte pas les ressources au plafond, qu'il ne fait que borner.
    deux_etages: bool = False
    #: La collectivité d'outre-mer où elle réside et dont elle a le minimum,
    #: ``None`` en métropole.
    collectivite: str | None = None
    #: Le nom de l'allocation, et ce que la cascade des avantages en dit quand
    #: le barème du foyer ne le dit pas.
    libelle: str = "Minimum vieillesse (ASPA)"
    detail: str | None = None

    def avantage(self) -> AvantageApplique:
        """L'ASPA, ou le minimum de la collectivité, sous la forme où la
        cascade des avantages la dit."""
        return AvantageApplique(
            code="minimum_vieillesse",
            libelle=self.libelle,
            montant=self.minimum_vieillesse,
            detail=(self.detail
                    or (DETAILS_DEUX_ETAGES if self.deux_etages else DETAILS)[self.bareme]),
        )

    def servie_avec(self, pensions: float) -> float:
        """Les pensions françaises de la personne et l'allocation, ensemble :
        le barème d'une personne seule, moins ce que les pensions étrangères,
        servies à part, en remplissent ; dans un couple, ses pensions et sa
        part de l'allocation, que le barème ne dit plus ; avant 2007, ses
        pensions et les deux étages, que le plafond borne sans les y porter ;
        de même ses pensions et le minimum de sa collectivité."""
        if (self.bareme == PERSONNE_SEULE and not self.deux_etages
                and self.collectivite is None):
            return self.plafond - self.etrangeres
        return pensions + self.minimum_vieillesse

    def donnees(self) -> dict:
        """Le foyer, tel que le schéma de l'étape le décrit."""
        return {"schema_version": SCHEMA_DU_FOYER, "personne": self.personne,
                "date": self.date, "ressources": self.ressources,
                "etrangeres": self.etrangeres, "bareme": self.bareme,
                "ressources_conjoint": self.ressources_conjoint,
                "collectivite": self.collectivite,
                "minimum_vieillesse": self.minimum_vieillesse,
                "fiabilite": self.fiabilite.name.lower()}


@dataclass(frozen=True)
class Demande:
    """La demande (contrat C.6, ``demande``)."""

    personne: str
    #: La date d'effet (AAAA-MM-JJ) ; ``None`` pour une carrière sans départ.
    date_effet: str | None
    #: L'événement qui l'appelle — sa sorte au vocabulaire — et sa date.
    evenement: str = "depart"
    date_evenement: str | None = None
    motif: str = "vieillesse"
    nature: str = "definitive"
    #: Les régimes que la demande vise ; aucun : tous ceux où un droit est
    #: acquis, quand ils liquident tous au même départ (:mod:`.departs`).
    regimes: tuple[str, ...] = ()

    def donnees(self) -> dict:
        """La demande, telle que le contrat C.6 la décrit. Les régimes qu'elle
        ne nomme pas encore sont un manque, que le tableau de bord compte."""
        donnee = {"personne": self.personne, "date_effet": self.date_effet,
                  "evenement": {"sorte": self.evenement,
                                "date": self.date_evenement or self.date_effet},
                  "motif": self.motif, "nature": self.nature}
        if self.regimes:
            donnee["regimes"] = list(self.regimes)
        return donnee


@dataclass(frozen=True)
class Mesure:
    """Ce qu'une liquidation d'essai mesure (contrat C.6, ``mesure``)."""

    code: str
    neutralisation: str
    montant: float


@dataclass(frozen=True)
class EligiblePlafondEnfants:
    """La pension d'un régime du code des pensions, dont le plafond de L. 18,
    V, borne la majoration pour enfants au traitement qui l'a liquidée, ou
    celle d'un régime spécial dont le règlement écrit le même plafond
    (:func:`~.completer.majoration_sous_le_traitement`, fiches
    ``majoration_enfants_plafond_fonction_publique``,
    ``majoration_enfants_plafond_regimes_speciaux`` et
    ``majoration_enfants_plafond_crpcen``)."""

    #: Indice de la pension dans :attr:`Pensions.regimes`.
    indice: int
    #: Le traitement ou la solde de L. 15, ou le salaire de référence du régime
    #: spécial, en euros par an à la date d'effet.
    traitement: float
    #: La part du montant que la surcote de L. 14, III, y ajoute, en euros :
    #: depuis la décision du Conseil d'État du 29 décembre 2020, la pension se
    #: compare au traitement sans elle.
    surcote: float
    #: La pension proportionnelle du code de 1948, que son article 18, V, ne
    #: majore pas pour enfants (fiche ``decompte_des_services_fonction_publique``).
    proportionnelle: bool = False


#: Ce qui ouvre la demande, ou ce qui la ferme.
OUVERTE = "ouverte"


@dataclass(frozen=True)
class ReversionRegime:
    """La réversion d'un régime du défunt."""

    regime: str
    #: La pension du défunt dans ce régime, à l'année des montants.
    base: float
    montant: float
    motif: str
    fiche: str | None = None
    version: str | None = None
    texte: str | None = None
    taux: float = 0.0
    #: La date d'effet (AAAA-MM-JJ) : le premier jour du mois qui suit le
    #: décès, ou qui suit l'âge requis.
    date_effet: str | None = None
    fiabilite: Fiabilite = Fiabilite.ESTIMEE
    #: La part du montant qui reverse la majoration pour enfants du défunt, à
    #: côté de ``taux`` × ``base`` : l'Agirc-Arrco la reverse en entier, comme
    #: l'Arrco avant 2019, quand l'Agirc la reversait à ce taux.
    majoration: float = 0.0
    #: Le minimum que D. 353-1 garantit à cette réversion du régime général ou
    #: d'un régime aligné, soixantièmes et prorata faits, ou l'article 18 du
    #: décret n° 2008-639 à celle de la SNCF, l'article 19, II, de l'annexe 3 au
    #: statut national à celle des IEG, sa part faite ; 0 sans lui.
    minimum: float = 0.0
    #: Les 4 % de la pension du défunt que les IEG ajoutent sous condition de
    #: ressources (même annexe, article 23), compris dans le montant.
    prestation_complementaire: float = 0.0
    #: La majoration de 10 % du survivant de trois enfants (L. 353-1, R. 353-2),
    #: comprise dans le montant.
    majoration_trois_enfants: float = 0.0
    #: La majoration de 11,1 % du survivant aux petites retraites (L. 353-6),
    #: et le jour où elle commence : comprise dans le montant quand elle
    #: commence au plus tard à la date d'effet de la ligne, à part sinon.
    majoration_petites_retraites: float = 0.0
    majoration_petites_retraites_effet: str | None = None
    #: La part de ``base`` que le minimum contributif y ajoute (L. 351-10) :
    #: la réversion du régime général et des régimes alignés se calcule sans
    #: elle, sur ``base - minimum_contributif``.
    minimum_contributif: float = 0.0
    #: Ce que le maximum des pensions avait retiré de ``base``, que la
    #: réversion du régime général reprend, et le maximum de cette réversion :
    #: son taux du maximum des pensions de l'année, l'ajournement d'avant 1983
    #: le majorant, et de la surcote du défunt ; 0 sans lui.
    ecretement_du_maximum: float = 0.0
    maximum: float = 0.0
    #: Le plafond de ressources auquel la réversion se mesure — celui d'une
    #: personne seule ou du ménage au régime général, deux plafonds de la
    #: Sécurité sociale à la complémentaire des indépendants —, et les
    #: ressources qu'il retient à côté d'elle : celles du survivant, ses
    #: revenus d'activité abattus, celles de son nouveau conjoint s'il vit en
    #: couple, les réversions des autres régimes de base ; 0 sans plafond.
    plafond: float = 0.0
    ressources_retenues: float = 0.0
    #: Ce plafond est-il celui du ménage : le survivant vit en couple au jour
    #: qu'il mesure, et les ressources de son nouveau conjoint s'ajoutent aux
    #: siennes, sous 1,6 fois le plafond d'une personne seule au régime
    #: général, sous le même à la complémentaire des indépendants. Non quand
    #: l'union se forme après ce jour — la révision qui suit la compte —, ni
    #: avant juillet 2004, qui ne compte que ses ressources personnelles.
    plafond_du_menage: bool = False
    #: Les mois de la période de référence de ces ressources, à la date
    #: d'effet (R. 353-1) : les trois mois civils qui la précèdent, les douze
    #: quand celles des trois mois excèdent le quart du plafond ; 0 quand la
    #: version les compare sur l'année, à leur montant de ce jour.
    periode_de_reference: int = 0
    #: Le moment que précèdent ces mois : la date d'effet (``date_d_effet``),
    #: depuis juillet 2004 ; avant, la demande (``demande``), puis le décès
    #: (``deces``) quand la condition n'est pas remplie à la demande — le
    #: dernier examiné quand elle ne l'est à aucun. ``None`` sans plafond.
    ressources_examinees_au: str | None = None
    #: Les moments dont la version a examiné les ressources, dans l'ordre,
    #: jusqu'à celui-là : aucun de ceux qui le précèdent ne remplissait la
    #: condition — avant juillet 2004, la demande refusée, quand les ressources
    #: retenues sont celles du décès. Vide quand ``ressources_examinees_au``
    #: est ``None``.
    moments_examines: tuple[str, ...] = ()
    #: La part du survivant dans la réversion du régime, partagée avec les
    #: précédents conjoints au prorata des mariages (L. 353-3) : 1 sans eux.
    part: float = 1.0
    #: Le jour où l'union nouvelle du survivant éteint la réversion
    #: (``perte_au_remariage``), quand elle suit la date d'effet ; ``None``
    #: sinon.
    fin: str | None = None
    #: Le jour d'où l'union nouvelle du survivant fige la réversion, payée
    #: « sans augmentation de taux » (``gel_au_remariage``, loi n° 48-1450,
    #: article 32, X), et celui où il en recouvre l'intégralité (loi
    #: n° 64-1339, article 10), ``None`` quand l'union dure ; ``None`` sans gel.
    gel: str | None = None
    gel_leve: str | None = None
    #: La limite de cumul de la réversion d'avant juillet 2004 avec les
    #: retraites personnelles du survivant (D. 355-1) : la plus haute de la
    #: limite forfaitaire, de la limite calculée et de la réversion même ;
    #: 0 sans elle.
    limite_cumul: float = 0.0
    #: La majoration forfaitaire pour enfant à charge (L. 353-5), comprise
    #: dans le montant, et ce qu'elle devient ensuite : depuis chaque jour où
    #: le nombre des enfants à charge change, ``(jour, montant)``, la dernière
    #: étape nulle — le dernier enfant n'est plus à charge, ou le survivant a
    #: sa propre retraite.
    majoration_forfaitaire_enfants: float = 0.0
    majoration_forfaitaire_enfants_etapes: tuple[tuple[str, float], ...] = ()
    #: Les majorations forfaitaires qui relèvent la réversion après sa date
    #: d'effet — 4 % au 1er décembre 1982, 3,846 % au 1er janvier 1995 —,
    #: chacune ``(jour, montant)``, hors du montant.
    majorations_forfaitaires: tuple[tuple[str, float], ...] = ()
    #: Le jour où la retraite personnelle du survivant, qui suit la date
    #: d'effet, revoit la réversion d'avant juillet 2004 par la limite de cumul
    #: de ce jour (D. 355-1), et ce qu'elle en retire alors, majoration de 10 %
    #: comprise, hors du montant : ``None`` et 0 sans elle. ``limite_cumul``
    #: est alors la limite de ce jour.
    cumul_effet: str | None = None
    reduction_du_cumul: float = 0.0
    #: Le jour de la dernière révision de la réversion sous le plafond de
    #: ressources (R. 353-1-1) — le recalcul aux règles de 2004 qu'ouvre la
    #: retraite du survivant quand elle les précède, la révision qui suit sa
    #: retraite, le ménage qu'il forme ou ses cinquante-cinq ans sinon —, et ce
    #: qu'elle en retire alors, majoration de 10 % comprise, négatif quand elle
    #: y ajoute, hors du montant : ``None`` et 0 sans révision. ``revisions``
    #: les dit toutes, ``(jour, ce qu'elle retire)``, dans l'ordre. À l'Agirc
    #: d'un décès d'avant 2019, le jour où la réversion du régime de base rend à
    #: la réversion minorée son taux plein, et ce qu'elle y ajoute.
    revision_effet: str | None = None
    reduction_de_la_revision: float = 0.0
    revisions: tuple[tuple[str, float], ...] = ()
    #: Les ressources que chaque révision retient à côté de la réversion, par
    #: an, ``(jour, ressources)`` dans l'ordre de ``revisions`` : celles des
    #: trois mois qui la précèdent (:func:`_ressources_de_la_periode`), et les
    #: réversions des autres régimes de base ce jour-là.
    ressources_des_revisions: tuple[tuple[str, float], ...] = ()
    #: Celles de ces révisions qui portent la réversion des IEG à leur salaire
    #: minimal du jour (annexe 3 au statut national, article 19, I ;
    #: ``moteur/js/droit/salaire_minimal_ieg.js``) : leurs jours.
    releves_du_salaire_minimal: tuple[str, ...] = ()
    #: Le jour d'où la réversion soumise aux règles de ressources n'est plus
    #: révisable (R. 353-1-1) : trois mois après la retraite que le survivant
    #: date ; sa date d'effet quand il a, sans la dater, des retraites ; le
    #: mois qui suit son âge légal quand il n'a ni retraite ni activité ;
    #: ``None`` quand il travaille sans retraite datée, et pour la réversion
    #: d'avant juillet 2004 qu'aucune retraite n'a recalculée.
    derniere_revision: str | None = None
    #: Ce que les orphelins du défunt reçoivent ensemble, par an, hors du
    #: montant du survivant, depuis chaque jour où il change, ``(jour,
    #: montant)``, la dernière étape nulle : servi aux chemins de fer
    #: secondaires seuls (fiche ``reversion_chemins_fer_secondaires``) ; vide
    #: ailleurs, et sans orphelin.
    orphelins: tuple[tuple[str, float], ...] = ()
    #: Ce que l'abattement des complémentaires des indépendants avait retiré de
    #: ``base``, que leur réversion reprend (règlement du RCI, article 20) ; à
    #: l'Agirc-Arrco, ce que le coefficient d'anticipation en avait retiré, dans
    #: la limite de ``base`` pour la réversion ; ou, au médecin, sa minoration
    #: d'avant 2017 et ce qui manque à sa majoration depuis ; 0 sans eux.
    abattement_repris: float = 0.0
    #: La réversion de l'Agirc que l'Arrco règle, celle d'un assuré mort en
    #: activité avant 2019 et liquidée depuis décembre 2023 (avenant n° 19 du 14
    #: décembre 2023) : la majoration pour enfants s'y reverse en entier.
    regles_de_l_arrco: bool = False
    #: Un mariage que le défunt avait dissous compte-t-il au survivant avec le
    #: sien, dans ``part`` : à l'Agirc-Arrco, celui d'avant juillet 1980, au
    #: conjoint marié avant le 13 janvier 1998.
    part_avec_un_ancien_mariage: bool = False

    def donnees(self) -> dict:
        return {"regime": self.regime, "base": self.base, "taux": self.taux,
                "montant": self.montant, "motif": self.motif,
                "date_effet": self.date_effet, "fiche": self.fiche,
                "version": self.version, "texte": self.texte,
                "fiabilite": self.fiabilite.name.lower(),
                "majoration": self.majoration, "minimum": self.minimum,
                **({"prestation_complementaire": self.prestation_complementaire}
                   if self.prestation_complementaire else {}),
                "majoration_trois_enfants": self.majoration_trois_enfants,
                "majoration_petites_retraites": self.majoration_petites_retraites,
                "majoration_petites_retraites_effet":
                    self.majoration_petites_retraites_effet,
                "minimum_contributif": self.minimum_contributif,
                "ecretement_du_maximum": self.ecretement_du_maximum,
                "maximum": self.maximum, "plafond": self.plafond,
                "ressources_retenues": self.ressources_retenues,
                "plafond_du_menage": self.plafond_du_menage,
                "periode_de_reference": self.periode_de_reference,
                "ressources_examinees_au": self.ressources_examinees_au,
                "moments_examines": list(self.moments_examines), "part": self.part,
                "fin": self.fin, "gel": self.gel, "gel_leve": self.gel_leve,
                "limite_cumul": self.limite_cumul,
                "majoration_forfaitaire_enfants": self.majoration_forfaitaire_enfants,
                "majoration_forfaitaire_enfants_etapes": [
                    {"date": jour, "montant": montant}
                    for jour, montant in self.majoration_forfaitaire_enfants_etapes],
                "majorations_forfaitaires": [
                    {"date": jour, "montant": montant}
                    for jour, montant in self.majorations_forfaitaires],
                "cumul_effet": self.cumul_effet,
                "reduction_du_cumul": self.reduction_du_cumul,
                "revision_effet": self.revision_effet,
                "reduction_de_la_revision": self.reduction_de_la_revision,
                "revisions": [{"date": jour, "reduction": reduction,
                               "ressources": dict(self.ressources_des_revisions).get(jour)}
                              for jour, reduction in self.revisions],
                **({"releves_du_salaire_minimal": list(self.releves_du_salaire_minimal)}
                   if self.releves_du_salaire_minimal else {}),
                "derniere_revision": self.derniere_revision,
                # Les orphelins ne s'écrivent que servis : les témoins des
                # autres régimes ne changent pas.
                **({"orphelins": [{"date": jour, "montant": montant}
                                  for jour, montant in self.orphelins]}
                   if self.orphelins else {}),
                **({"abattement_repris": self.abattement_repris}
                   if self.abattement_repris else {}),
                **({"regles_de_l_arrco": True} if self.regles_de_l_arrco else {}),
                **({"part_avec_un_ancien_mariage": True}
                   if self.part_avec_un_ancien_mariage else {})}


@dataclass(frozen=True)
class Reversion:
    """Ce que la liquidation d'une réversion écrit : régime par régime."""

    #: Le survivant, et le défunt dont les régimes servent la réversion.
    personne: str
    defunt: str
    #: Le décès (AAAA-MM-JJ), et l'année dont les montants sont les euros.
    deces: str
    annee: int
    #: Les ressources du survivant hors réversions, et si elles sont présumées.
    ressources: float
    ressources_presumees: bool
    regimes: tuple[ReversionRegime, ...]
    #: Le décès est-il supposé (présomption ``deces_apres_le_depart``) plutôt
    #: que déclaré ?
    deces_suppose: bool = False
    #: Le défunt est-il mort avant son départ ? La réversion porte alors sur
    #: la pension qu'il « eût obtenue » à son décès (R. 353-6).
    avant_le_depart: bool = False

    @property
    def total(self) -> float:
        return somme_ordonnee(r.montant for r in self.regimes)

    def donnees(self) -> dict:
        return {"schema_version": SCHEMA_DE_LA_REVERSION, "personne": self.personne,
                "defunt": self.defunt, "deces": self.deces,
                "deces_suppose": self.deces_suppose,
                "avant_le_depart": self.avant_le_depart, "annee": self.annee,
                "ressources": self.ressources,
                "ressources_presumees": self.ressources_presumees,
                "total": self.total,
                "regimes": [r.donnees() for r in self.regimes]}


@dataclass(frozen=True)
class PeriodeDeDroits:
    """Des mois consécutifs d'activité que le droit traite de même."""

    debut: DateMois
    fin: DateMois
    #: :data:`NOUVELLE_PENSION`, :data:`ETEINTS`, :data:`DERNIER_EMPLOYEUR` ou
    #: :data:`REGIMES_NON_LIQUIDES`.
    motif: str
    #: La version de la fiche ``droits_apres_la_premiere_pension``.
    regle: str

    def donnees(self) -> dict:
        return {"debut": jour(self.debut), "fin": jour(self.fin), "motif": self.motif,
                "regle": self.regle}


@dataclass(frozen=True)
class NouvellePension:
    """La nouvelle pension d'un régime, ou la seconde retraite complémentaire."""

    regime: str
    date_effet: DateMois
    #: Les trimestres validés et le salaire mensuel moyen de la période — le
    #: revenu annuel moyen, pour l'indépendant —, en euros de l'année de la
    #: date d'effet ; les points, pour l'Agirc-Arrco.
    trimestres: int
    salaire_mensuel: float
    points: float
    #: Par an, avant le plafond, le plafond, et le montant servi, en euros de
    #: l'année de la date d'effet.
    brute: float
    plafond: float | None
    montant: float
    revenu_annuel_moyen: float = 0.0
    #: Le versement forfaitaire unique qui la remplace, en euros de sa date
    #: d'effet, ou ``None`` : la seconde pension du RCI de moins de quarante
    #: points (fiche ``versement_unique_rci``) ; ``montant`` reste la pension
    #: qu'il remplace.
    capital: float | None = None

    def donnees(self) -> dict:
        return {"regime": self.regime, "date_effet": jour(self.date_effet),
                "trimestres": self.trimestres, "salaire_mensuel": self.salaire_mensuel,
                "revenu_annuel_moyen": self.revenu_annuel_moyen,
                "points": self.points, "brute": self.brute, "plafond": self.plafond,
                "montant": self.montant, "capital": self.capital}


@dataclass(frozen=True)
class PensionDeRegimeNouveau:
    """La pension d'un régime que l'activité après le départ ouvre, liquidée à
    sa date : par an, en euros de cette date."""

    regime: str
    date_effet: DateMois
    montant: float
    detail: str
    #: Le versement unique qui remplace la pension trop petite, ou ``None``.
    capital: float | None = None

    def donnees(self) -> dict:
        return {"regime": self.regime, "date_effet": jour(self.date_effet),
                "montant": self.montant, "detail": self.detail, "capital": self.capital}


@dataclass(frozen=True)
class DroitsApresDepart:
    """Ce que l'activité après le départ ouvre de droits, mois par mois, et
    les pensions nouvelles qu'elle constitue."""

    periodes: tuple[PeriodeDeDroits, ...]
    pensions: tuple[NouvellePension, ...]
    #: Les régimes de base de l'activité dont le modèle ne calcule pas la
    #: nouvelle pension.
    non_calcules: tuple[str, ...]
    #: Les pensions des régimes qui n'en servaient pas, que l'activité ouvre
    #: (:func:`liquider_les_regimes_nouveaux`).
    regimes_nouveaux: tuple[PensionDeRegimeNouveau, ...] = ()

    @property
    def montant(self) -> float:
        return somme_ordonnee(p.montant for p in self.pensions)

    def donnees(self) -> dict:
        return {"periodes": [p.donnees() for p in self.periodes],
                "pensions": [p.donnees() for p in self.pensions],
                "non_calcules": list(self.non_calcules), "montant": self.montant,
                "regimes_nouveaux": [p.donnees() for p in self.regimes_nouveaux]}


#: Le motif d'un départ daté au départ déclaré (``droit/departs.py``).
MOTIF_DEPART = "depart"

#: La fiche de la limite d'âge de la fonction publique (``droit/limite_age.py``).
FICHE_DE_LA_LIMITE = "limite_age_fonction_publique"


@dataclass(frozen=True)
class DureesDesCultes:
    """Les trimestres de la CAVIMAC, rangés par fraction ; chaque année
    plafonnée à ses trimestres civils, comme toute durée d'un régime."""

    #: Les trimestres d'avant 1979, validés gratuitement.
    avant_1979: int
    #: Les trimestres d'assurance de 1979 à 1997, assimilés compris.
    de_1979_a_1997: int
    #: Ceux de ces derniers qui ont porté cotisation.
    cotises_de_1979_a_1997: int
    #: Les trimestres d'assurance depuis 1998, enfants compris.
    depuis_1998: int
    #: Ceux de ces derniers qui ont porté cotisation.
    cotises_depuis_1998: int

    @property
    def avant_1998(self) -> int:
        """La durée que la fraction d'avant 1998 proratise."""
        return self.avant_1979 + self.de_1979_a_1997


@dataclass(frozen=True)
class PrestationRafp:
    """La prestation du RAFP, telle que l'ERAFP la verse : une rente à partir
    de 5 125 points, un capital en deçà, versé en une fois ou en deux.
    ``premiere_fraction`` et ``mois_du_solde`` ne valent que pour le second."""

    forme: str  # « rente », « capital » ou « capital_fractionne »
    capital: float | None = None
    conversion: float | None = None
    premiere_fraction: float | None = None
    mois_du_solde: int | None = None
    seuil_du_fractionnement: int | None = None


@dataclass(frozen=True)
class PensionMajoree:
    """Ce que la pension majorée de référence ajoute à la pension de base des
    non-salariés agricoles, et ce qu'elle a lu (:func:`pension_majoree`)."""

    #: La PMR entière de la date d'effet, en euros par an.
    entiere: float
    #: La durée retenue et la durée de référence, en trimestres.
    duree: int
    reference: int
    #: La majoration avant l'écrêtement, et après.
    avant_ecretement: float
    complement: float
    #: Le plafond de l'écrêtement.
    plafond: float
    fiabilite: Fiabilite
    #: De 2009 à 2021, le montant réduit, PMR2, et les trimestres qui le
    #: reçoivent, DM2 : ceux du conjoint collaborateur et de l'aide familial
    #: (D. 732-111) ; ``duree`` les compte aussi.
    reduite: float | None = None
    duree_reduite: int = 0
    #: La réversion que le régime sert, par an, retranchée de la PMR et
    #: comptée au plafond (D. 732-112, D. 732-114).
    reversion: float = 0.0


@dataclass(frozen=True)
class TrimestresEnfant:
    """Ce qu'un enfant ouvre, et le régime qui le porte."""

    #: L'enfant, tel que la chronologie le nomme.
    enfant: str
    #: Sa naissance (AAAA-MM-JJ), déclarée ou présumée.
    naissance: str
    #: Code du régime dans lequel le droit attribue ses trimestres.
    regime: str
    #: Dispositif qui les accorde : ``mda``, ``bonifications``, ou celui d'un
    #: régime spécial qui a sa fiche (``enfants_sncf``, ``enfants_ratp``,
    #: ``enfants_ieg``, ``enfants_crpcen``, ``enfants_comedie_francaise``,
    #: ``enfants_banque_de_france``), ou celui de Mayotte
    #: (``enfants_mayotte``).
    dispositif: str
    #: La fiche et la version appliquées, et le texte qui fait naître celle-ci.
    fiche: str
    version: str
    texte: str | None
    #: Trimestres accordés pour cet enfant. Ils jouent sur la durée
    #: d'assurance tous régimes, donc sur la décote et la surcote.
    trimestres: int
    #: Ceux d'entre eux qui entrent dans les SERVICES du régime, et relèvent
    #: donc son prorata. Une bonification en est ; la majoration de durée
    #: d'assurance de L. 12 bis n'en est pas.
    services: int
    fiabilite: Fiabilite


@dataclass(frozen=True)
class MajorationEnfants:
    """Trimestres dus au titre des enfants, enfant par enfant.

    Chaque enfant a son régime : la priorité entre régimes (R. 173-15) se lit
    pour chacun, et le régime général accorde ceux qu'un régime spécial
    n'ouvre pas — « si un ou plusieurs enfants n'ouvrent pas droit à
    majoration » (circulaire Cnav 2017-01, fiches n° 6.2a et 6.2b, point 3).
    """

    #: Les enfants qui ouvrent un droit, dans l'ordre de leurs filiations.
    enfants: tuple[TrimestresEnfant, ...]

    @property
    def trimestres(self) -> int:
        """Trimestres accordés au total, tous enfants confondus."""
        return somme_ordonnee(enfant.trimestres for enfant in self.enfants)

    @property
    def services(self) -> int:
        """Ceux d'entre eux qui entrent aux services, tous enfants confondus."""
        return somme_ordonnee(enfant.services for enfant in self.enfants)

    @property
    def fiabilite(self) -> Fiabilite:
        """La fiabilité la plus basse des enfants."""
        return min(enfant.fiabilite for enfant in self.enfants)

    def par_regime(self) -> dict[str, tuple[int, int]]:
        """Les trimestres et les services que porte chaque régime, dans l'ordre
        de son premier enfant."""
        sommes: dict[str, tuple[int, int]] = {}
        for enfant in self.enfants:
            trimestres, services = sommes.get(enfant.regime, (0, 0))
            sommes[enfant.regime] = (trimestres + enfant.trimestres,
                                     services + enfant.services)
        return sommes

    @property
    def regimes(self) -> list[str]:
        """Les régimes qui portent des trimestres d'enfants."""
        return list(self.par_regime())

    @property
    def dispositifs(self) -> list[str]:
        """Les dispositifs qui les accordent, dans l'ordre des enfants."""
        return list(dict.fromkeys(enfant.dispositif for enfant in self.enfants))


@dataclass(frozen=True)
class PlancherDeLaSubstitution:
    """Le plancher de la pension de vieillesse qui remplace la pension
    d'invalidité, à sa date d'effet, en euros par an : le montant entier de
    l'allocation aux vieux travailleurs salariés, ou la pension d'invalidité
    liquidée avant le 31 mai 1983 quand elle est plus haute (L. 341-15)."""

    #: Le régime dont la pension se compare au plancher.
    regime: str
    montant: float
    avts: float
    #: La pension d'invalidité d'avant juin 1983, revalorisée ; ``None`` quand
    #: elle n'est pas un plancher.
    pension_d_invalidite: float | None
    #: Sa catégorie, et la présomption qui la pose.
    categorie: int | None
    presomption: str | None
    version: str
    fiabilite: Fiabilite


@dataclass(frozen=True)
class Recul:
    """Une exception qui recule ou prolonge la limite : de quel âge à quel âge
    elle garde l'agent en fonctions, la version de sa fiche, et si le modèle
    la présume demandée et accordée (``presumee``) ou si elle est de droit."""

    nom: str
    fiche: str
    version: str
    depuis: float
    jusqu_a: float
    presumee: bool


@dataclass(frozen=True)
class Radiation:
    """La radiation des cadres par limite d'âge d'une carrière.

    ``date`` est le premier mois de la pension, celui qui suit l'anniversaire ;
    ``limite``, la limite de l'emploi, avant tout recul ; ``reculs``, les
    exceptions qui la reculent jusqu'à la radiation, dans l'ordre de la loi.
    ``forcee`` dit que la radiation précède la fin des services que la saisie
    déclare : les services s'arrêtent là, et la pension part de ce jour ;
    sinon, l'agent quitte le service avant la limite que les exceptions lui
    ouvrent, et la radiation est sa sortie. ``fiche`` est celle de la limite :
    la radiation n'arrête que les services de son emploi."""

    date: DateMois
    age: float
    limite: float
    classe: str
    affiliation: str
    version: str
    regimes: frozenset[str]
    reculs: tuple[Recul, ...]
    forcee: bool
    fiche: str = FICHE_DE_LA_LIMITE

    @property
    def presumees(self) -> tuple[Recul, ...]:
        """Les exceptions que le modèle présume demandées et accordées."""
        return tuple(recul for recul in self.reculs if recul.presumee)


@dataclass(frozen=True)
class DepartParentTroisEnfants:
    """Ce que le départ anticipé du parent de trois enfants ouvre à un
    fonctionnaire, une fois sa carrière lue (:func:`depart_parent_trois_enfants`)."""

    #: L'âge où les conditions sont réunies — quinze ans de services, le
    #: troisième enfant ou l'enfant invalide —, d'où la pension s'ouvre à tout âge.
    age_ouverture: float
    #: L'année à laquelle se lisent la durée requise et le barème de décote :
    #: celle des conditions réunies, ou, hors de l'ancien calcul, celle des
    #: soixante ans, ou de l'âge de la catégorie active.
    annee_des_parametres: int
    #: Vrai quand l'ancien calcul demeure (loi n° 2010-1330, article 44, IV, 1°
    #: et 2°) : l'assuré garde aussi l'article L. 17 d'avant cette loi, le
    #: minimum garanti sans condition.
    ancien_calcul: bool
    #: Le motif du départ : ``trois_enfants``, ou ``enfant_invalide``, le
    #: parent d'un enfant de plus d'un an invalide à 80 %, qui a toujours
    #: l'année de ses conditions.
    motif: str
    #: La version de la fiche qui vaut.
    version: str
    fiabilite: Fiabilite


@dataclass(frozen=True)
class Progressive:
    """Une demande de retraite progressive, et ce que le droit en fait."""

    #: Le mois où elle prend effet, et la quotité du temps partiel gardé.
    date: DateMois
    quotite: float
    #: ``ouverte``, ou ce qui la ferme : ``avant_1988``, ``activite``,
    #: ``regimes``, ``quotite``, ``age``, ``duree``.
    motif: str
    #: La fraction servie ; nulle quand la demande n'est pas ouverte.
    fraction: float = 0.0
    #: Les régimes qui liquident à titre provisoire : de base, puis les
    #: complémentaires qui les suivent.
    bases: frozenset[str] = frozenset()
    complementaires: frozenset[str] = frozenset()
    age_minimum: float | None = None
    duree_requise: int | None = None
    trimestres: int | None = None

    @property
    def ouverte(self) -> bool:
        return self.motif == OUVERTE

    @property
    def date_effet(self) -> str:
        return jour(self.date)

    @property
    def regimes(self) -> frozenset[str]:
        return self.bases | self.complementaires


@dataclass(frozen=True)
class RevenuDesPoints:
    """Le revenu que des points supposent."""

    #: Le revenu entier le plus bas, en euros de l'année, dont l'étage crédite
    #: au moins les points lus.
    revenu: int
    #: Les points sont le plus haut que le barème ouvre : tout revenu au-delà
    #: de ``revenu`` aurait ouvert les mêmes, et celui de l'assuré a pu le
    #: dépasser.
    au_plafond: bool


@dataclass(frozen=True)
class DerogationActive:
    """Ce que le classement d'un emploi déplace, pour une génération."""

    #: Le classement dont l'âge s'ouvre (``CLASSEMENTS_ACTIFS``).
    classement: str
    #: Âge anticipé (catégorie active) ou minoré (super-active) : L. 24, I, 1°.
    age_ouverture: float
    #: Âge d'annulation de la décote : limite d'âge du grade jusqu'en 2023,
    #: article L. 14 bis ensuite.
    age_annulation: float
    #: Années de services classés d'avant la loi de 2010 — quinze, vingt-cinq
    #: en super-active —, que ``DureesServicesActifs`` relève selon l'année où
    #: elles sont atteintes ; sans la durée relevée, rien de tout cela ne vaut.
    services_requis: float
    #: Durée de services et bonifications requise, quand le classement en a une
    #: qui lui soit propre — « par dérogation à l'article L. 13 ». ``None``
    #: avant les marches de 2023 (septembre 1966, septembre 1971) : la durée
    #: est alors celle de l'année d'ouverture du droit, que
    #: ``DureesRequisesAvantSoixanteAns`` porte.
    duree_requise: int | None
    fiabilite: Fiabilite
    #: Le mois où sont faits les services que l'âge demande ; ``None`` sans carrière.
    acquise: DateMois | None = None


@dataclass(frozen=True)
class TrimestresAccordes:
    """Ce qu'une version de fiche accorde pour UN enfant, et ce qu'elle exige.

    ``trimestres`` joue sur la durée d'assurance ; ``services``, qui en est un
    sous-ensemble, entre au prorata du régime qui les porte. ``condition``
    compare la naissance de l'enfant au recrutement et à la radiation, dans un
    régime spécial ; ``compter.bonification_ouverte`` la lit.
    """

    fiche: str
    version: str
    texte: str | None
    trimestres: int
    services: int
    condition: str
    fiabilite: Fiabilite


@dataclass(frozen=True)
class ConversionPoint:
    """Ce que devient un point à une fusion, ou à un changement d'unité."""

    annee_effet: int
    #: Régime qui reprend les points, ou ``None`` pour un changement d'échelle
    #: interne au régime lui-même.
    successeur: str | None
    #: Un point d'origine vaut ce nombre de points d'arrivée.
    coefficient: float
    fiabilite: Fiabilite


@dataclass(frozen=True)
class Depart:
    """Un départ : le mois où il prend effet, et les régimes qui y liquident."""

    date: DateMois
    #: Les régimes qui liquident ce mois-là ; vide pour le départ unique, où
    #: tous liquident ensemble.
    regimes: frozenset[str] = field(default_factory=frozenset)
    #: ``depart``, au départ déclaré ; ``ouverture``, un régime qui n'ouvrait
    #: pas encore ; ``sortie``, la pension militaire, demandée à la sortie de
    #: l'armée ; ``demande``, la date que la personne demande ;
    #: ``invalidite``, la pension de vieillesse qui remplace la pension
    #: d'invalidité ; ``radiation``, la pension du fonctionnaire radié des
    #: cadres pour invalidité ; ``limite_d_age``, celle du fonctionnaire ou du
    #: militaire radié par limite d'âge ; ``trimestre_civil``, la
    #: complémentaire que son texte sert au trimestre civil qui suit.
    motif: str = MOTIF_DEPART

    @property
    def date_effet(self) -> str:
        """La date d'effet (AAAA-MM-JJ) : le premier jour du mois."""
        return f"{self.date.annee:04d}-{self.date.mois:02d}-01"

    @property
    def unique(self) -> bool:
        """Le départ unique, où tous les régimes liquident ensemble."""
        return not self.regimes


#: Ce qu'un calcul peut neutraliser : la liste ``neutralisations`` du
#: vocabulaire, que le contexte refuse de dépasser.
NEUTRALISATIONS = frozenset(vocabulaire.liste("neutralisations"))


@dataclass(frozen=True)
class PensionServie:
    """Une pension déjà liquidée, que les départs suivants voient servie : ce
    qu'elle vaut au mois de leur date d'effet, son régime, et sa propre date
    d'effet (AAAA-MM-JJ), que le versement forfaitaire unique lit : il ne
    reste, depuis 2016, qu'à qui a pris sa première retraite avant."""

    regime: str
    montant: float
    date_effet: str | None = None


@dataclass(frozen=True)
class Etat:
    """L'état que la liquidation lit : la chronologie du réseau, par sa vue,
    la carrière, et le journal de l'échéancier (§ 7.4) ; et les pensions que
    les départs précédents servent déjà, menées jusqu'à la date d'effet
    (:class:`PensionServie`) : le minimum contributif s'écrête sur
    elles aussi (L. 173-2, R. 173-7).

    Après une retraite progressive (``droit/progressive``), ``initiales`` porte
    la pension provisoire de chacun de ses régimes de base, menée jusqu'à la
    date d'effet : la pension complète ne peut descendre sous elle ; elle
    l'est, quand ``recalcul`` est faux, avant le décret du 8 juin 2006."""

    carriere: Carriere
    journal: object | None = None
    servies: tuple = ()
    initiales: tuple = ()
    recalcul: bool = True

    @property
    def total_servi(self) -> float:
        """Ce que les pensions déjà servies valent, par an, à la date d'effet."""
        return somme_ordonnee(servie.montant for servie in self.servies)


@dataclass(frozen=True)
class Contexte:
    """Le contexte d'une liquidation (§ 7.3) : l'univers, la date
    d'observation, l'hypothèse, et ce qu'une couche d'un seul calcul
    neutralise (liste ``neutralisations`` du vocabulaire)."""

    #: L'univers : aujourd'hui le droit réel, dont le moteur du scénario 1
    #: tient les tables, jusqu'aux fiches (phase 6) ; dans les tests, celui
    #: d'un simulateur de la façade.
    univers: object
    neutralisations: frozenset[str] = frozenset()
    #: La date d'observation : ``None``, celle de la fabrication des données.
    observation: str | None = None
    hypothese: object | None = None

    def __post_init__(self) -> None:
        inconnues = self.neutralisations - NEUTRALISATIONS
        if inconnues:
            raise ValueError(f"neutralisations inconnues du vocabulaire : {sorted(inconnues)}")

    def neutralise(self, nom: str) -> bool:
        return nom in self.neutralisations

    def neutralisant(self, *noms: str) -> Contexte:
        """Le même contexte, qui neutralise aussi ``noms`` : celui d'une
        liquidation d'essai."""
        return replace(self, neutralisations=self.neutralisations | frozenset(noms))

    def donnees(self) -> dict:
        return {"univers": "droit_reel", "observation": self.observation,
                "hypothese": self.hypothese,
                "neutralisations": sorted(self.neutralisations)}
