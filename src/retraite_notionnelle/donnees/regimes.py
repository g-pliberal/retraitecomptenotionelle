"""Catalogue des régimes de retraite, de 1930 à aujourd'hui."""

from __future__ import annotations

import csv
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path

from .affiliations import FAMILLES_STATUT
from .axes import en_vigueur_au_jour, famille, tranches_de_l_annee, verifier_les_blocs
from .chargement import Fiabilite, au_mois, charger_yaml, une_fois_par_instantane

#: Familles de régimes reconnues.
FAMILLES = {
    "base_prive",
    "complementaire_prive",
    "fonction_publique",
    "special",
    "non_salarie",
    "agricole",
    "liberal",
    "additionnel_capitalise",
}

#: Étages d'une pension dans la retraite de l'assuré, que décrit
#: ``_schema.yaml`` : la page Simuler les écrit sous le système 1.
ETAGES = {"base", "complementaire", "integre", "additionnel"}

#: Assiettes reconnues et leur borne exprimée en plafonds de la Sécurité sociale.
#: ``None`` signifie « pas de borne supérieure ».
BORNES_ASSIETTE: dict[str, tuple[float, float | None]] = {
    "plafonnee": (0.0, 1.0),
    "deplafonnee": (0.0, None),
    "tranche_1": (0.0, 1.0),
    "tranche_a": (0.0, 1.0),
    "tranche_2": (1.0, 8.0),
    # Tranche 2 de l'Arrco d'AVANT la fusion : elle s'arrêtait à trois plafonds,
    # là où celle de l'Agirc-Arrco va jusqu'à huit. Les confondre donnait à un
    # non-cadre des droits sur une assiette que son régime n'a jamais couverte.
    "tranche_2_arrco": (1.0, 3.0),
    # Tranche B de l'Ircantec, et de l'IPACTE avant elle : l'article 7 du
    # décret n° 70-1277 limite l'assiette à « 4,75 fois le plafond fixé pour
    # les cotisations de retraite du régime général », et le décret
    # n° 91-1375 du 30 décembre 1991 la porte à huit « à compter du 1er
    # janvier 1992 » — elle prend alors la borne commune. Lui prêter huit
    # plafonds dès 1971 donnait des points sur une assiette que le régime
    # n'appelait pas ; la garder à 4,75 jusqu'en 2008 en retirait.
    "tranche_2_ircantec": (1.0, 4.75),
    "tranche_b": (1.0, 4.0),
    "tranche_c": (4.0, 8.0),
    # Tranches propres au régime de base des professions libérales : la
    # première s'arrêtait à 0,85 plafond avant 2015, la seconde part de zéro
    # depuis — les deux se recouvrent donc, et c'est bien la règle du régime.
    "plafonnee_085_pass": (0.0, 0.85),
    "tranche_085_5_pass": (0.85, 5.0),
    "plafonnee_5_pass": (0.0, 5.0),
    # Complémentaires des indépendants : le revenu y est plafonné à trois
    # plafonds, à quatre pour les artisans depuis 1997 (D. 635-4, rédaction du
    # 26 février 1997, puis D. 635-7), et la réforme de 2008 y découpe deux
    # tranches — l'article fixe la borne de la première à 33 276 € pour 2008,
    # qui est le plafond de cette année-là.
    "plafonnee_3_pass": (0.0, 3.0),
    "plafonnee_4_pass": (0.0, 4.0),
    "tranche_1_4_pass": (1.0, 4.0),
    # Cipav depuis 2023 : 9 % jusqu'au plafond, 22 % du plafond au triple.
    "tranche_1_3_pass": (1.0, 3.0),
    # Cipav en 2024 : la seconde tranche va jusqu'à trois plafonds et demi,
    # puis jusqu'à quatre depuis 2025 (article 2 du décret n° 79-262).
    "tranche_1_3_5_pass": (1.0, 3.5),
    # CARPIMKO depuis 2026 : 8,70 % entre un demi et trois plafonds.
    "tranche_05_3_pass": (0.5, 3.0),
    # CAVOM depuis 2016 : 12,5 % du revenu, jusqu'à huit plafonds. C'est la
    # borne la plus haute du catalogue libéral, et le décret la fixe en
    # plafonds — 384 480 € en 2026. Le décret n° 2015-1875 y montait par
    # marches : quatre plafonds en 2016, cinq, six, sept, huit en 2020.
    "plafonnee_6_pass": (0.0, 6.0),
    "plafonnee_7_pass": (0.0, 7.0),
    "plafonnee_8_pass": (0.0, 8.0),
    # Tranche B de la CPS polynésienne : entre 269 000 et 525 000 FCFP par
    # mois, soit 0,69 à 1,35 plafond national — la borne la plus proche.
    "tranche_1_2_pass": (1.0, 2.0),
    # Régime des conjoints de commerçants (D. 635-36, 1985-2003) : un taux
    # « des revenus ou de la part des revenus qui n'excèdent pas le tiers du
    # plafond », un autre « de la part des revenus comprise entre le tiers
    # et le montant dudit plafond ».
    "plafonnee_033_pass": (0.0, 1.0 / 3.0),
    "tranche_033_1_pass": (1.0 / 3.0, 1.0),
    # CAVAMAC : le plafond des commissions, que la caisse indexe sur la
    # commission MOYENNE et non sur celui de la Sécurité sociale — 625 777 €
    # en 2026, quand treize plafonds en valent 624 780. C'est la meilleure
    # approximation indexable ; l'écart atteint 6 % en 2024.
    "plafonnee_13_pass": (0.0, 13.0),
    # Complémentaires des sections libérales : la CARMF prélève jusqu'à
    # trois plafonds et demi, le RAAP des artistes-auteurs jusqu'à trois.
    "plafonnee_3_5_pass": (0.0, 3.5),
    # Complémentaire des chirurgiens-dentistes : sa tranche part d'un
    # plafond de 1997 à 2011 (décrets annuels), de 0,85 plafond jusqu'en
    # 2025, de 0,65 depuis la réforme de l'assiette sociale de 2026.
    "tranche_1_5_pass": (1.0, 5.0),
    "tranche_065_5_pass": (0.65, 5.0),
    "hors_primes": (0.0, None),
    "primes_uniquement": (0.0, None),
    "forfaitaire": (0.0, None),
    "sans_objet": (0.0, None),
}


@dataclass(frozen=True)
class TrancheSuperieure:
    """Les points gratuits d'une année d'ancienneté dans la tranche supérieure.

    « Un nombre de points déterminé en fonction du revenu professionnel moyen
    des trois années précédant la mise en vigueur du régime » (règlement de la
    complémentaire des avocats, article 16) : proportionnel à la part de ce
    revenu qui passe la première tranche, et au plus ``points_maximum``.
    """

    #: Années civiles d'avant la création du régime dont se prend la moyenne.
    annees_de_revenu: int
    #: Les bornes de la tranche, en euros ; chaque revenu s'arrête à la seconde.
    borne_basse_euros: float
    borne_haute_euros: float
    #: Points d'une année d'ancienneté à qui a la borne haute de revenu moyen.
    points_maximum: float
    annees_maximum: float


@dataclass(frozen=True)
class PointsGratuits:
    """Points attribués à la liquidation, sans cotisation, pour des années
    antérieures à la création du régime.

    C'est la RCO des non-salariés agricoles : créée en 2003, elle attribue au
    chef d'exploitation qui liquide depuis « 100 points de retraite
    complémentaire pour chacune des années de chef d'exploitation [...]
    accomplies avant le 1er janvier 2003 », dans la limite de « la différence
    entre trente-sept années et demie et le nombre d'années ayant donné lieu à
    affiliation » à la RCO (D. 732-154 du code rural), s'il réunit dix-sept
    ans et demi comme chef (D. 732-151) et le taux plein de son régime de base
    (L. 732-56, II, 2°, auquel renvoie le III).
    """

    #: Le régime de BASE dont les années ouvrent les points, celui où se
    #: comptent les dix-sept ans et demi, et dont le taux plein est la
    #: condition : le régime des non-salariés agricoles.
    regime: str
    #: Seules comptent les années accomplies AVANT le 1er janvier de cette
    #: année-là — celle où le régime qui attribue les points a été créé.
    avant: int
    points_par_annee: float
    #: Années validées dans ``regime`` à la date d'effet, toute la carrière,
    #: sans lesquelles rien n'est attribué.
    annees_minimum: float
    #: Plafond des années retenues, diminué des années d'affiliation au régime
    #: qui attribue les points.
    annees_maximum: float
    #: Date d'effet, (année, mois), à compter de laquelle la condition est
    #: d'avoir LIQUIDÉ au taux plein, par la durée ou par l'âge ; avant elle,
    #: il fallait réunir la durée requise pour ce taux (L. 732-56, II, 2°, dans
    #: sa version antérieure à la loi n° 2023-270 du 14 avril 2023).
    #: ``None`` : aucune condition de taux plein.
    taux_plein_depuis: tuple[int, int] | None = None
    #: Les statuts dont les années ouvrent les points : les points
    #: D'INTÉGRATION d'une population qui rejoint le régime. Ce sont ceux de la
    #: complémentaire de la CARCDSF, « 1,5 point par année civile complète
    #: d'exercice de l'activité libérale antérieure au 1er janvier 2009 dans la
    #: limite de 45 points » aux sages-femmes (décret n° 2008-1423, article 3) :
    #: seules comptent les années civiles complètes sous l'un de ces statuts,
    #: le plafond n'est pas diminué des années d'affiliation, et rien n'est
    #: dû à qui n'a pas exercé sous l'un d'eux depuis ``avant``, jamais
    #: affilié. ``None`` : les années de chef d'exploitation (la RCO).
    statuts: tuple[str, ...] | None = None
    #: Vrai quand il faut avoir exercé l'année même de la création, et non une
    #: année quelconque depuis : « tous les avocats en activité à la date de
    #: mise en oeuvre du régime » (règlement des avocats, article 15).
    en_activite_a_la_creation: bool = False
    #: Ceux que le règlement des avocats ajoute, pour quinze années au plus, à
    #: qui « cotis[ait] dans la tranche supérieure de revenus » (article 16) :
    #: voir :class:`TrancheSuperieure`. ``None`` : aucun.
    tranche_superieure: TrancheSuperieure | None = None


def _points_gratuits(fiche: dict | None) -> PointsGratuits | None:
    """La règle écrite dans une fiche, dates « AAAA-MM » comprises."""
    if not fiche:
        return None
    depuis = fiche.get("taux_plein_depuis")
    if depuis is not None:
        annee, mois = str(depuis).split("-")
        depuis = (int(annee), int(mois))
    statuts = fiche.get("statuts")
    return PointsGratuits(
        regime=str(fiche["regime"]),
        avant=int(fiche["avant"]),
        points_par_annee=float(fiche["points_par_annee"]),
        annees_minimum=float(fiche.get("annees_minimum", 0.0)),
        annees_maximum=float(fiche["annees_maximum"]),
        taux_plein_depuis=depuis,
        statuts=None if statuts is None else tuple(str(s) for s in statuts),
        en_activite_a_la_creation=bool(fiche.get("en_activite_a_la_creation", False)),
        tranche_superieure=(None if fiche.get("tranche_superieure") is None
                            else TrancheSuperieure(**fiche["tranche_superieure"])),
    )


@dataclass(frozen=True)
class PointsInvalidite:
    """Points attribués sans cotisation à l'assuré invalide.

    Ceux des complémentaires des artisans et des commerçants, pour chaque mois,
    ou trimestre, d'une pension d'invalidité totale et définitive ou
    d'incapacité partielle au métier.

    Au RCI, depuis 2013, « pour chaque mensualité de pension d'invalidité ou
    d'incapacité au métier, que cette prestation soit ou non versée », le
    quotient, « établi à la seconde décimale », des points cotisés avant
    l'arrêt du compte de la pension par les mois civils entiers d'activité
    qui les ont cotisés ; deux points par mois à qui n'en a cotisé aucun,
    depuis l'arrêté du 19 juin 2024 (règlement du RCI, article 9). Avant 2013,
    l'artisan avait seize points par trimestre, ou le quotient de ses points
    par ses trimestres cotisés, et le commerçant deux points par mois
    (annexe 1, 3). Fiche ``points_invalidite_independants``.

    Ceux des libéraux, pour chaque trimestre d'assurance de l'année où leur
    incapacité les exonère de cotiser : quatre cents points par an à la base
    (fiche ``cnavpl_points_d_incapacite``), et, au médecin, quatre à sa
    complémentaire et ceux de la cotisation forfaitaire à l'ASV (fiche
    ``carmf_points_d_invalidite``).
    """

    #: « mois » ou « trimestre » : l'unité de l'invalidité et de l'activité ;
    #: « trimestre_valide » : le trimestre d'assurance de l'année.
    par: str
    #: Le nombre par unité est-il le quotient des points cotisés ?
    proportionnels: bool
    #: Les points par unité quand rien n'a été cotisé, ou toujours sans
    #: ``proportionnels`` ; ``None`` : rien.
    forfait: float | None
    #: Le premier mois d'invalidité, (année, mois), que le forfait couvre.
    forfait_depuis: tuple[int, int] | None
    #: Les interruptions que la règle paie : l'invalidité, et la maladie quand
    #: l'incapacité temporaire exonère aussi.
    motifs: tuple[str, ...] = ("invalidite",)
    #: Les mois que la maladie doit durer dans l'année, ou davantage d'affilée.
    maladie_mois: int | None = None
    #: La première date d'effet de pension qui sert ces points, « AAAA-MM-JJ ».
    liquidation_depuis: str | None = None
    #: Faut-il avoir cotisé au régime avant de cesser d'exercer ?
    apres_cotisation: bool = False
    #: L'âge où l'allocation d'invalidité s'arrête, ou l'âge légal de la
    #: génération s'il vient plus tôt ; ``None`` : aucun terme.
    jusqu_a_l_age: float | None = None
    #: L'invalide qui cotise la même année à un autre métier n'a-t-il rien ?
    sans_autre_activite: bool = False
    #: La cotisation reste-t-elle due du malade ? Son année compte alors comme
    #: une année cotisée, sans les conditions faites à l'invalide.
    malade_cotise: bool = False

    @property
    def mois_par_unite(self) -> int:
        return 1 if self.par == "mois" else 3

    def part_au_forfait(self, annee: int) -> float:
        """La part des mois de l'année que le forfait couvre : un, zéro, ou
        celle des mois qui suivent ``forfait_depuis`` l'année où il commence,
        les mois d'une ligne n'étant pas datés."""
        if self.forfait_depuis is None:
            return 1.0
        debut, mois = self.forfait_depuis
        return min(1.0, max(0.0, (12 * (annee - debut) + 13 - mois) / 12))


def _points_invalidite(fiche: dict | None) -> PointsInvalidite | None:
    """La règle écrite dans une fiche, date « AAAA-MM » comprise."""
    if not fiche:
        return None
    if fiche["par"] not in ("mois", "trimestre", "trimestre_valide"):
        raise ValueError(f"points_invalidite : unité inconnue « {fiche['par']} »")
    motifs = tuple(fiche.get("motifs") or ("invalidite",))
    if not set(motifs) <= {"invalidite", "maladie"}:
        raise ValueError(f"points_invalidite : motif inconnu dans {motifs}")
    depuis = fiche.get("forfait_depuis")
    liquidation = fiche.get("liquidation_depuis")
    terme = fiche.get("jusqu_a_l_age")
    return PointsInvalidite(
        par=str(fiche["par"]),
        proportionnels=bool(fiche["proportionnels"]),
        forfait=None if fiche.get("forfait") is None else float(fiche["forfait"]),
        forfait_depuis=(None if depuis is None
                        else tuple(int(x) for x in str(depuis).split("-"))),
        motifs=motifs,
        maladie_mois=fiche.get("maladie_mois"),
        liquidation_depuis=None if liquidation is None else str(liquidation),
        apres_cotisation=bool(fiche.get("apres_cotisation", False)),
        jusqu_a_l_age=None if terme is None else float(terme),
        sans_autre_activite=bool(fiche.get("sans_autre_activite", False)),
        malade_cotise=bool(fiche.get("malade_cotise", False)),
    )

def _bornes_par_annee(fiche: dict | None) -> tuple[tuple[int, float], ...]:
    """``{2013: 37032, …}`` en paires (année, euros) triées ; ``()`` sans elles."""
    return tuple(sorted((int(annee), float(euros))
                        for annee, euros in (fiche or {}).items()))


def _jour_iso(jour) -> str | None:
    """Un jour du YAML, lu comme une date ou écrit AAAA-MM-JJ, en AAAA-MM-JJ."""
    if jour is None:
        return None
    texte = jour.isoformat() if hasattr(jour, "isoformat") else str(jour)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", texte):
        raise ValueError(f"{texte!r} n'est pas une date AAAA-MM-JJ")
    return texte


def _taux_avant(table, lieu: str) -> tuple[str, float] | None:
    """Le seul couple (jour, taux) d'une table d'une ligne, ou rien."""
    if not table:
        return None
    if len(table) != 1:
        raise ValueError(f"{lieu} : `taux_calcul_points_avant` ne porte qu'une ligne")
    (jour, taux), = table.items()
    return _jour_iso(jour), float(taux)


def _pension_forfaitaire_suit(valeur, lieu: str) -> str | None:
    """Ce que suit la pension forfaitaire : ``avts``, ``pensions``, ou rien."""
    if valeur is None:
        return None
    if valeur not in ("avts", "pensions"):
        raise ValueError(f"{lieu} : `pension_forfaitaire_suit` vaut « avts » ou "
                         f"« pensions », et non {valeur!r}")
    return valeur


def _valeur_point_suit(valeur, lieu: str) -> str | None:
    """Ce que suit la valeur du point écrite dans la fiche : ``pensions``, ou rien."""
    if valeur is None:
        return None
    if valeur != "pensions":
        raise ValueError(f"{lieu} : `valeur_point_suit` vaut « pensions », et non {valeur!r}")
    return valeur


def _seuil_du_forfait(seuil, lieu: str) -> tuple[int, str, str | None, int | None] | None:
    """Le seuil de durée d'un régime forfaitaire : les trimestres, ce qui est
    servi en deçà (``aucune``, ``avts``), le jour où il cesse de valoir pour
    les pensions qui prennent effet (``None`` : toujours), et les trimestres
    de l'inapte, quand le texte lui en demande moins (``None`` : les mêmes)."""
    if seuil is None:
        return None
    sous = seuil.get("sous_le_seuil")
    if sous not in ("aucune", "avts"):
        raise ValueError(f"{lieu} : `seuil_du_forfait.sous_le_seuil` vaut « aucune » ou "
                         f"« avts », et non {sous!r}")
    inapte = seuil.get("trimestres_de_l_inapte")
    return (int(seuil["trimestres"]), sous, _jour_iso(seuil.get("pensions_jusqu_au")),
            None if inapte is None else int(inapte))


def _exercice_a_l_annee(p, lieu: str) -> int | None:
    """Les mois qui font une année d'exercice. L'exercice d'avant le régime et le temps
    de guerre ne s'ajoutent qu'à un exercice compté ainsi."""
    mois = p.get("exercice_a_l_annee")
    if mois is None and (p.get("exercice_valide_avant") or p.get("temps_de_guerre_ajoute")):
        raise ValueError(f"{lieu} : `exercice_valide_avant` et `temps_de_guerre_ajoute` "
                         "s'ajoutent à l'exercice compté en années (`exercice_a_l_annee`)")
    return mois


def _temps_de_guerre_ajoute(regle, lieu: str) -> dict[str, str | int | None] | None:
    """À qui un régime ajoute son temps de guerre : `premiere_activite`, le statut
    que sa première activité doit être, et `commencee_depuis`, l'année depuis
    laquelle elle l'est ; ``None``, l'un et l'autre, à tous."""
    if regle is None:
        return None
    if set(regle) != {"premiere_activite", "commencee_depuis"} or (
            (regle["premiere_activite"] is None) != (regle["commencee_depuis"] is None)):
        raise ValueError(f"{lieu} : `temps_de_guerre_ajoute` s'écrit {{premiere_activite, "
                         f"commencee_depuis}}, dits ensemble ou nuls ensemble, et non {regle!r}")
    return {cle: regle[cle] for cle in ("premiere_activite", "commencee_depuis")}


def _effet_au_trimestre_civil(bornes, lieu: str) -> tuple[str, str | None] | None:
    """Les dates présumées qu'une période reporte au trimestre civil, [début,
    fin) au jour, en AAAA-MM-JJ ; ``None`` sans déclaration."""
    if bornes is None:
        return None
    if not isinstance(bornes, (list, tuple)) or len(bornes) != 2 or bornes[0] is None:
        raise ValueError(f"{lieu} : `effet_au_trimestre_civil` s'écrit [début, fin], "
                         f"au jour, et non {bornes!r}")
    # Le YAML lit un jour écrit AAAA-MM-JJ comme une date.
    debut, fin = (None if jour is None else
                  jour.isoformat() if hasattr(jour, "isoformat") else str(jour)
                  for jour in bornes)
    for jour in (debut, fin):
        if jour is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", jour):
            raise ValueError(f"{lieu} : `effet_au_trimestre_civil` porte {jour!r}, qui "
                             "n'est pas une date AAAA-MM-JJ")
    if fin is not None and fin <= debut:
        raise ValueError(f"{lieu} : `effet_au_trimestre_civil` finit le {fin}, avant "
                         f"son début, le {debut}")
    return debut, fin


def _complement(part: float) -> float:
    """Ce qu'un tiers verse pour un euro de l'assuré, quand il paie ``part``
    du total : 2 pour deux tiers, 1,5 pour 60 %."""
    return part / (1.0 - part) if part else 0.0


@dataclass(frozen=True)
class PeriodeRegime:
    """Les paramètres d'un régime qu'une lecture assemble de ses quatre blocs
    (:meth:`Regime.a_la_date`, :meth:`Regime.de_l_annee`) : une ligne de
    liquidation, la structure, une ligne servie et une ligne de cotisation,
    dont ``debut`` et ``fin`` sont les années."""

    #: Code du régime dont cette période vient. Une période circule seule dans
    #: le moteur — `ouvrir.age_ouverture(moteur, periode, carriere)` ne reçoit
    #: qu'elle —, et
    #: certaines règles ont besoin de savoir DE QUEL RÉGIME elle est : la
    #: catégorie active et la pension militaire n'avancent l'âge que dans les
    #: régimes que leur statut route, non dans un régime spécial que la même
    #: carrière traverserait par ailleurs.
    regime: str
    debut: int
    fin: int | None
    type_calcul: str
    age_ouverture: float
    age_taux_plein: float
    duree_requise_trimestres: int | None
    #: La durée requise suit-elle la génération plutôt que l'année de
    #: liquidation ? Vrai depuis la loi Balladur pour les régimes alignés, la
    #: loi Fillon pour la fonction publique, leurs réformes propres pour les
    #: régimes spéciaux. La valeur ci-dessus sert alors de repli.
    duree_requise_par_generation: bool
    #: La table de durée requise PROPRE au régime, par génération, qui passe
    #: avant la table commune : `sncf_conduite`, `ratp`, `ieg_2014`
    #: (`legislation/duree_requise_regimes_speciaux.csv`). Leurs décrets
    #: écrivent chacun la sienne, et la suspension de 2026 ne les a pas touchés.
    duree_requise_table: tuple[str, ...]
    #: Le calendrier de durée requise lu à la DATE où l'assuré réunit les
    #: conditions, quand aucune table par génération ne répond :
    #: `regimes_speciaux_2008` (`legislation/duree_requise_calendriers.csv`).
    duree_requise_calendrier: str | None
    #: La surcote se compte-t-elle depuis l'âge du calendrier propre à la SNCF
    #: et à la RATP (`legislation/age_surcote_regimes_speciaux.csv`), et non
    #: depuis l'âge d'ouverture de la fiche ?
    age_surcote_regimes_speciaux: bool
    #: La table d'âges de surcote PROPRE au régime, par génération
    #: (`legislation/ages_surcote_regimes.csv`), que son décret écrit : celle de
    #: l'Opéra, de soixante à soixante-deux ans. `None` : l'âge commun.
    age_surcote_table: str | None
    #: L'âge d'ouverture suit-il la génération plutôt que l'année de
    #: liquidation ? Vrai pour les régimes alignés sur l'âge légal général.
    age_ouverture_par_generation: bool
    #: L'âge d'annulation de la décote suit-il la génération ? Vrai depuis la
    #: loi du 9 novembre 2010 pour les régimes alignés (65 -> 67 ans).
    age_taux_plein_par_generation: bool
    #: L'âge d'annulation de la décote se lit-il dans la période en vigueur
    #: l'année où l'assuré RÉUNIT LES CONDITIONS, et non dans celle de la
    #: liquidation ? Vrai aux IEG depuis 2025 : la CNIEG garde les paramètres
    #: d'avant la réforme de 2023 à qui a ouvert son droit avant le 1er
    #: janvier 2025, « quelle que soit la date d'effet » de sa pension.
    age_taux_plein_a_l_ouverture: bool
    #: Chaque annuité se liquide-t-elle au taux de la période qui couvre son
    #: année, et non à celui de la période de liquidation ? Vrai à la caisse
    #: des membres du CESE, dont le règlement fixe le pourcentage par annuité
    #: selon la date du mandat (article 17).
    annuites_au_taux_de_leur_annee: bool
    #: La durée requise qui pèse les annuités acquises l'année, quand chacune
    #: se liquide au taux de son année (``annuites_au_taux_de_leur_annee``) :
    #: un paramètre de cotisation, celui du mandat à la caisse du CESE,
    #: 142 trimestres jusqu'en 2004, puis 149, … (article 17).
    duree_requise_des_annuites: float | None
    #: Table d'âges PROPRE au régime, lue à la génération dans
    #: ``legislation/ages_regimes.csv`` : l'âge d'ouverture et l'âge du taux
    #: plein que le règlement d'une section écrit lui-même, et qui ne sont pas
    #: ceux du régime général. Elle passe avant les deux drapeaux ci-dessus ;
    #: ``None`` les laisse faire.
    age_table: str | None
    #: Le coefficient de minoration suit-il la génération ? Vrai pour les
    #: régimes alignés : la table de l'article R. 351-27 vaut aussi bien pour
    #: l'ancien droit (2,5 %) que pour la montée en charge de la loi Fillon.
    decote_par_generation: bool
    #: Le dénominateur de la PRORATISATION suit-il la table de l'article
    #: R. 351-6 plutôt que la durée requise pour le taux plein ? Ce sont deux
    #: paramètres distincts, et le moteur les confondait. Réservé aux régimes
    #: alignés sur le code de la sécurité sociale : la fonction publique et les
    #: régimes spéciaux ont la leur, calendaire, non modélisée.
    duree_proratisation_par_generation: bool
    #: Une durée de PRORATISATION écrite à la période, sous la durée requise :
    #: la retraite forfaitaire des exploitants agricoles de 1986 à 1989, sur
    #: trente-trois années et demie à trente-six et demie (décret n° 80-808,
    #: article 1er, version du 14 mars 1986) ; ou au-dessus : la SEITA, dont les
    #: annuités courent jusqu'aux trois quarts du traitement, quarante et une et
    #: deux tiers (décret n° 62-766, article 118). ``None`` ailleurs.
    duree_proratisation_trimestres: float | None
    #: Le nombre d'années retenues au salaire de référence suit-il la
    #: génération ? Vrai depuis la loi Balladur (dix à vingt-cinq années) ;
    #: ``"independants"`` pour les artisans et les commerçants, dont la table
    #: monte deux fois plus lentement (R. 634-1-1).
    salaire_reference_par_generation: bool | str
    #: La fiche datée qui dit, à la date d'effet, comment se forme le salaire
    #: annuel moyen (``salaire_annuel_moyen``, ``revenu_annuel_moyen_independants``) ;
    #: ``None`` : la moyenne annuelle des meilleures années, toute année de
    #: revenu comprise.
    regles_du_salaire_annuel_moyen: str | None
    #: Âge en deçà duquel la durée liquidable est PLAFONNÉE, et ce plafond en
    #: trimestres. Les marins sont seuls à porter cette règle : l'article R. 13
    #: de leur code fixe « le maximum des annuités liquidables dans les pensions
    #: d'ancienneté dont la liquidation est demandée avant cinquante-cinq ans
    #: […] à vingt-cinq annuités », là où la pension liquidée à cinquante-cinq
    #: ans en compte trente-sept et demie. Un marin parti à cinquante ans avec
    #: trente ans de mer ne touche donc pas 60 % du salaire forfaitaire, mais
    #: 50 %.
    duree_maximum_avant_age: float | None
    duree_maximum_avant_age_trimestres: int | None
    #: Le même article R. 13 lève ce plafond « au profit d'un marin âgé d'au
    #: moins cinquante-deux ans et demi, réunissant trente-sept annuités et
    #: demie de services » : l'âge, et la durée en trimestres.
    duree_maximum_levee_age: float | None
    duree_maximum_levee_trimestres: int | None
    #: Trimestres au plus que la pension retient, quand le dénominateur de la
    #: proratisation les dépasse : de 1972 à 1974, la pension du régime
    #: général et celle des salariés agricoles sont « égale[s] à autant de
    #: cent cinquantièmes de la pension calculée selon les taux prévus […]
    #: dans la limite de 128 » en 1972, de 136 en 1973, de 144 en 1974
    #: (décret n° 45-0179, article 72-1 ; décret n° 50-1225, article 59-1).
    trimestres_retenus_maximum: int | None
    #: L'ALLOCATION VIAGÈRE de l'ancien membre du CESE qui n'a pas cinq années
    #: de mandat (règlement de sa caisse, articles 7, 8 et 20) : en deçà de
    #: ``en_deca_de_trimestres`` trimestres au régime, les annuités acquises
    #: depuis ``reduite_des_l_annee`` ne comptent que pour ``coefficient``.
    #: Paires (clé, valeur) triées ; vide hors de cette caisse.
    allocation_viagere: tuple[tuple[str, float], ...]
    #: Âge d'ouverture ABAISSÉ pour qui réunit une durée de services dans le
    #: régime : « la double condition de cinquante ans d'âge et de vingt-cinq
    #: années de services » de l'article R. 2 du code des pensions de retraite
    #: des marins. Sans cette durée, c'est `age_ouverture` qui vaut.
    age_ouverture_services: float | None
    services_ouverture_annees: float | None
    #: En deçà de cette durée de services, la pension est SPÉCIALE : elle suit
    #: l'entrée en jouissance d'une autre pension de base, jamais avant
    #: `age_ouverture`, et s'ouvre à défaut à l'âge ci-dessous (R. 5 et
    #: L. 5552-12 du code des transports pour les marins : quinze ans, soixante).
    pension_speciale_services_annees: float | None
    pension_speciale_age_sans_autre_pension: float | None
    taux_plein: float | None
    #: Taux de liquidation que les BONIFICATIONS peuvent porter au-delà de
    #: ``taux_plein`` : « Le pourcentage maximum fixé à l'article L 13 peut-être
    #: augmenté de cinq points du chef des bonifications » (L. 12 CPCMR), soit
    #: 80 % pour un maximum de 75 %. Les services seuls ne le dépassent jamais.
    #: ``None`` : aucune bonification ne passe le maximum.
    taux_maximum_bonifie: float | None
    salaire_reference: str
    assiette: str
    taux_cotisation_retraite: float
    #: Périmètre du taux ci-dessus : ``total`` (salarié + employeur, cas du
    #: privé) ou ``agent_seul`` (retenue de l'agent seule, cas de la fonction
    #: publique et des régimes spéciaux).
    perimetre_taux: str
    #: Fraction du taux ci-dessus supportée par l'assuré lui-même ; le
    #: complément est la part de l'employeur. ``1.0`` couvre les non-salariés,
    #: qui n'ont pas d'employeur, et les périodes ``agent_seul``, dont le taux
    #: est déjà la seule retenue de l'agent.
    part_salariale: float
    decote_par_trimestre: float | None
    #: Barème de décote applicable. ``regime_aligne`` (défaut) applique le
    #: coefficient ci-dessus, éventuellement lu à la génération ;
    #: ``fonction_publique`` applique celui de l'article L. 14 du code des
    #: pensions, dont le coefficient ET l'âge d'annulation montent en charge de
    #: 2006 à 2020 (``legislation/decote_fonction_publique.csv``) ;
    #: ``regimes_speciaux`` applique le même barème avec QUATRE ANS DE RETARD,
    #: celui que la réforme de 2008 a donné aux régimes spéciaux — rien avant
    #: le 1er juillet 2010, un dixième du taux plein ensuite, 1,25 % seulement
    #: en 2019 (``legislation/decote_regimes_speciaux.csv``) ;
    #: ``regimes_speciaux_age_fixe`` en prend le coefficient mais garde l'âge
    #: d'annulation de la fiche, comme le V de l'article 14 le fait pour les
    #: catégories d'âge atypique — artistes du ballet, musiciens de l'orchestre.
    bareme_decote: str
    #: La durée d'assurance annule-t-elle la décote ? Vrai depuis l'ordonnance
    #: du 26 mars 1982, qui ouvre le taux plein à 60 ans à qui a la durée
    #: requise. Avant elle, le taux ne dépendait QUE de l'âge : 20 % à 60 ans
    #: majorés de 4 points par année différée jusqu'en 1971, 50 % à 65 ans
    #: diminués de 5 points par année anticipée ensuite. Une carrière longue
    #: n'y changeait rien.
    decote_annulee_par_la_duree: bool
    #: Le taux croît-il encore au-delà de l'âge du taux plein ? Jusqu'au 31
    #: mars 1983, au régime général et chez les salariés agricoles, « le taux
    #: de 50 % augmente, sans limitation, de 2,5 % par trimestre d'âge après
    #: 65 ans » (circulaire Cnav n° 22/83), comme il croissait de soixante à
    #: soixante-cinq ans ; et qui avait passé soixante-cinq ans au 1er avril
    #: 1983 garde le taux acquis au 31 mars (ordonnance n° 82-270, article 11).
    majoration_d_ajournement: bool
    #: L'écart au taux plein se compte-t-il en ANNÉES D'ASSURANCE accomplies
    #: après l'âge d'ouverture, et non en âge ? Le régime général avant 1951 :
    #: « 4 p. 100 du salaire annuel de base par année d'assurance accomplie
    #: postérieurement à cet âge » (ordonnance du 19 octobre 1945, article 63).
    ajournement_par_annee_d_assurance: bool
    #: LA DURÉE MAJORÉE APRÈS L'ÂGE DU TAUX PLEIN, qui remplace l'ajournement
    #: au 1er avril 1983 : « une majoration de sa durée d'assurance dans ce
    #: régime égale à 2,5 p. 100 par trimestre postérieur à son soixante-
    #: cinquième anniversaire », arrondie au trimestre supérieur, pour qui
    #: n'a pas la durée (décret n° 45-0179, article 70-6 ; R. 351-7 ; décret
    #: n° 50-1225, article 55-6, aux salariés agricoles). Voir
    #: ``dureeMajoreeApresTauxPlein`` de ``moteur/js/droit/liquider.js``.
    duree_majoree_apres_taux_plein: bool
    #: Depuis le 1er janvier 2004, la durée qui déclenche et borne la
    #: majoration est celle de TOUS les régimes de base, et la majoration se
    #: partage entre régimes alignés (L. 351-6 de la loi du 21 août 2003,
    #: R. 173-4-2) ; avant, le seul régime qui liquide.
    duree_majoree_tous_regimes: bool
    #: Les régimes dont la durée s'ajoute, sans être majorée, à la durée
    #: majorée du régime sous la limite qui la borne : les droits d'avant 1973
    #: des artisans et des commerçants, que D. 634-5 compte « sans que cette
    #: majoration puisse avoir pour effet de porter au-delà de 150 trimestres
    #: la durée totale des périodes d'assurance antérieures au 1er janvier 1973
    #: et postérieures au 31 décembre 1972 ».
    duree_majoree_bornee_avec: tuple[str, ...]
    #: Les régimes dont la pension s'ajoute à celle du régime, et la durée à sa
    #: durée, sous le minimum qui borne leur total : les droits d'avant 1973 des
    #: artisans et des commerçants, que le minimum ne peut porter, avec la
    #: pension d'après 1972, « à un montant supérieur au minimum de pension
    #: calculé au prorata de la durée totale d'assurance » (D. 634-6).
    pension_bornee_au_minimum_avec: tuple[str, ...]
    #: Les mêmes, de 1983 à 1989, sous le minimum entier : « à un montant
    #: supérieur à celui du minimum de base entier » (décret n° 73-937,
    #: article 7).
    pension_bornee_au_minimum_entier_avec: tuple[str, ...]
    #: Âge dès lequel une femme qui réunit la durée écrite dans les régimes
    #: nommés reçoit le taux de l'âge du taux plein : soixante-trois ans en
    #: 1978, soixante ans de 1979 au 31 mars 1983, pour trente-sept ans et demi
    #: d'assurance « dans le régime général ou dans ce régime et celui des
    #: salariés agricoles » (décret n° 45-0179, article 70-2, c).
    age_taux_plein_femmes: float | None
    duree_taux_plein_femmes_trimestres: int | None
    duree_taux_plein_femmes_regimes: tuple[str, ...]
    #: La décote se compte-t-elle sur la SEULE durée, l'âge ne faisant que
    #: l'annuler une fois atteint ? C'est la CRPN depuis le 1er janvier 2022 :
    #: « une décote égale à 5 % par annuité manquante » sous trente annuités
    #: (R. 6527-22 du code des transports), qui tombe à l'âge du premier alinéa
    #: de L. 6521-4, soixante ans (R. 6527-23). Le plus petit des deux manques,
    #: que le moteur prend partout ailleurs, retirait moins que le droit dès
    #: que l'âge était proche et la carrière courte.
    decote_par_la_duree_seule: bool
    #: Nombre maximal de trimestres de décote opposables. Vingt dans tous les
    #: régimes qui en appliquent une : au-delà, le taux ne descend plus.
    #: ``None`` lève le plafond.
    decote_trimestres_maximum: int | None
    #: Décote à DEUX PENTES d'un régime en points : les trimestres manquants
    #: au-delà de cet âge se comptent au second taux. La CAVP minore de 1,25 %
    #: par trimestre jusqu'à 65 ans et de 0,5 % de 65 ans à l'âge du taux
    #: plein. ``None`` : un seul taux.
    decote_palier_age: float | None
    decote_par_trimestre_apres_palier: float | None
    #: Taux plein ANTICIPÉ d'une affiliée, par enfant : d'autant d'années
    #: avant l'âge du taux plein, dans la limite du maximum. La CARCDSF l'ouvre
    #: « à raison d'une année d'anticipation par enfant mis au monde, dans la
    #: limite de 5 années ». ``None`` : aucun.
    taux_plein_anticipe_par_enfant_annees: float | None
    taux_plein_anticipe_maximum_annees: float | None
    surcote_par_trimestre: float | None
    #: Barème DATÉ de la surcote, lu trimestre par trimestre : ``regime_general``
    #: dans les versions de la fiche ``surcote_regime_general``,
    #: ``fonction_publique`` et ``cnbf`` dans ``legislation/surcote_baremes.csv`` ;
    #: ``None`` applique le taux plat ci-dessus à tous les trimestres.
    surcote_bareme: str | None
    #: LA MAJORATION APRÈS UN ÂGE de qui a atteint le pourcentage maximum : la
    #: fiche datée qui la porte (``majoration_apres_age_crpcen``, décret
    #: n° 90-1215, article 85), ou ``None``.
    majoration_apres_age: str | None
    #: L'ANTICIPATION de la pension avant l'âge de liquidation : la fiche datée
    #: qui la porte (``cafat_pension_de_base``, délibération n° 458, articles
    #: 1er à 4), dont la version de la date d'effet dit l'âge de liquidation,
    #: la limite en trimestres, l'abattement et la durée qui l'annule, ou
    #: ``None``.
    regles_de_l_anticipation: str | None
    #: Durée d'assurance totale, en trimestres, au-delà de laquelle une ligne du
    #: barème daté qui exige un rang de trimestre de surcote (le 1 % du « 2° »
    #: de D. 351-1-4) s'ouvre à la place de ce rang : la MSA des non-salariés,
    #: « au-delà de cent soixante-quatre trimestres » (D. 732-42, décret
    #: n° 2006-1611). ``None`` : le rang.
    surcote_seuil_de_duree: int | None
    #: Nombre de trimestres au-dessous duquel ne descend pas le seuil de la
    #: surcote d'un régime spécial réformé en 2008 : 160 (fiche
    #: ``surcote_regimes_speciaux``). ``None`` : la durée requise.
    surcote_seuil_minimal: int | None
    #: Part du salaire de référence que la surcote ne fait pas dépasser à la
    #: pension : 1 aux IEG, dont la caisse l'arrête à « 100 % du salaire de
    #: l'agent » (même fiche). ``None`` : aucune borne.
    pension_surcotee_maximum: float | None
    #: Barème d'abattement des régimes en points. ``decote_du_regime_de_base``
    #: applique le coefficient de minoration ci-dessus ; ``agirc_arrco``
    #: applique les coefficients d'anticipation propres à ce régime.
    abattement_points: str
    #: La table des coefficients d'anticipation PAR ÂGE que lit
    #: ``agirc_arrco``. ``None`` : celle des accords, par trimestre, de 0,43
    #: dix ans avant l'âge du taux plein à 0,99 un trimestre avant ;
    #: ``convention_1947`` : celle de l'article 6 de l'annexe I de la
    #: convention du 14 mars 1947, par année d'âge révolue, de 0,40 à
    #: cinquante-cinq ans à 0,93 à soixante-quatre, que l'Agirc a servie
    #: jusqu'en 1955. Voir
    #: ``coefficientConvention1947`` de ``moteur/js/droit/liquider.js``.
    bareme_anticipation: str | None
    #: Les points acquis dans la période gardent-ils le coefficient
    #: d'anticipation POUR ÂGE, même au taux plein ? Les points de l'Agirc
    #: constitués sur la tranche C jusqu'au 31 décembre 2015 : l'exonération
    #: au taux plein ne vaut que « sur les tranches A et B des
    #: rémunérations » (accords du 13 novembre 2003 et du 18 mars 2011), et
    #: l'annexe V de la convention de 1947 « n'est pas applicable aux droits
    #: constitués jusqu'au 31 décembre 2015 sur la tranche C ». Voir
    #: ``abattusALAge`` dans ``liquiderChaqueRegime`` de ``moteur/js/droit/liquider.js``.
    points_abattus_a_l_age: bool
    #: Barème de MAJORATION des régimes en points liquidés APRÈS le taux
    #: plein. ``aucune`` quand la fiche n'en écrit pas ; ``regime_general``
    #: compte les trimestres COTISÉS après l'âge légal et au-delà de la durée
    #: requise, comme la branche en annuités (CNAVPL, MSA des non-salariés) ;
    #: ``par_age_seul`` compte les trimestres civils ENTIERS écoulés depuis
    #: ``surcote_age_debut`` — l'âge du taux plein à défaut —, sans condition
    #: de durée, comme l'écrivent les statuts des sections libérales ;
    #: ``ircantec`` applique le IV de l'article 16 de l'arrêté du 30 décembre
    #: 1970 — 0,75 % par trimestre écoulé au-delà de l'âge du taux plein,
    #: 0,625 % par trimestre cotisé au-delà de la durée requise en deçà.
    surcote_points: str
    #: Bornes du décompte ``par_age_seul`` : âge de départ (``None`` : l'âge
    #: du taux plein), âge au-delà duquel plus rien ne compte, nombre maximal
    #: de trimestres, pas du décompte (4 : années pleines seulement), âge
    #: d'un second taux et ce taux, durée d'affiliation au régime exigée.
    surcote_age_debut: float | None
    surcote_age_maximum: float | None
    surcote_trimestres_maximum: int | None
    surcote_pas_trimestres: int
    surcote_palier_age: float | None
    surcote_par_trimestre_apres_palier: float | None
    surcote_affiliation_minimale_trimestres: int | None
    #: ``par_age_seul`` ne majore que les points de ces premières années de
    #: cotisation au régime : la Cipav, « uniquement aux points acquis au
    #: titre des trente premières années de cotisation » (statuts, article
    #: 3.15 ; décret n° 79-262, article 5-2, II). ``None`` : tous les points.
    surcote_premieres_annees: int | None
    #: ``par_age_seul`` ne majore que les points du compte arrêté à la fin de
    #: l'année (``annee``), ou du trimestre civil (``trimestre``), où tombe
    #: l'anniversaire de ``surcote_age_debut`` : la CAVEC de 2008 à 2018 (statuts,
    #: article 3.14, arrêtés du 22 février 2008 et du 9 février 2012). ``None`` :
    #: tous les points.
    surcote_compte_arrete: str | None
    #: Les années d'exercice dans le régime, de date à date, sans lesquelles
    #: la prestation n'est pas attribuée : l'ASV des médecins, « pendant au
    #: moins un an » (décret n° 72-968, article 7). ``None`` : sans condition.
    exercice_minimum_annees: int | None
    #: Les trimestres d'assurance dans le régime sans lesquels aucune pension
    #: n'est attribuée : Mayotte de 1992 à 2002, vingt (décret n° 87-175,
    #: articles 2 et 27). ``None`` : sans condition.
    assurance_minimum_trimestres: int | None
    #: Le premier jour d'exercice que la durée minimale compte, les années
    #: d'avant le régime comprises : l'ASV, dont les dispositions transitoires
    #: comptent l'exercice sous convention depuis le 1er juillet 1946, sous
    #: des conditions que le modèle présume remplies. ``None`` : les seules
    #: années où le métier cotise au régime.
    exercice_compte_depuis: str | None
    #: Les années de services sans lesquelles l'allocation n'est pas
    #: attribuée, et l'agent n'a que le remboursement de ses cotisations :
    #: l'IGRANTE, dix (arrêté du 17 février 1960, articles 9 et 23).
    #: ``None`` : sans condition.
    services_minimum_annees: int | None
    #: Les autres régimes dont la condition compte aussi les périodes, par
    #: familles, chacune dès un jour d'effet : ``((jour, (famille, …)), …)``.
    #: L'IGRANTE : les institutions de l'article L. 4 dès le 15 janvier 1963,
    #: les régimes spéciaux dès le 22 janvier 1967. Vide : les seuls services.
    services_des_autres_regimes: tuple[tuple[str, tuple[str, ...]], ...]
    #: ``par_age_seul`` ne compte que les trimestres COTISÉS depuis l'âge de
    #: départ du décompte, et non le temps écoulé : la CAVAMAC majore depuis
    #: 2024 « pour chaque année pleine cotisée dans le présent régime ».
    surcote_trimestres_cotises: bool
    #: ``par_age_seul`` court de l'âge où la pension pouvait être liquidée
    #: sans abattement : l'âge légal de droit commun dès que la durée du
    #: régime de base est atteinte, l'âge du taux plein sinon. La CARPIMKO
    #: majore « au-delà de l'âge auquel elle aurait pu être liquidée sans
    #: abattement » (statuts de 2015, article 12 ter ; règlement de 2026,
    #: article 5).
    surcote_depuis_la_duree: bool
    #: Avec lui, la dernière génération pour laquelle le décompte ne part pas
    #: avant l'âge légal de droit commun, la durée fût-elle atteinte plus
    #: tôt : la CARPIMKO de 2015 à 2023 ne sert au taux plein avant 65 ans la
    #: « GÉNÉRATION 1955 ET ANTÉRIEURE » que « liquidant leur pension du
    #: régime de base sans abattement » (statuts de 2015, articles 11, 2°, a,
    #: et 12 quater, 1°). ``None`` : dès la durée atteinte.
    surcote_age_legal_de_la_base_jusqu_a_la_generation: int | None
    #: ``par_age_seul`` court de l'âge d'ouverture de la période, lu à la
    #: génération, et non de ``surcote_age_debut`` : la CARMF et l'ASV
    #: majorent « après cet âge », celui du premier alinéa de L. 351-1, du
    #: 1er janvier au 29 mars 2017 (arrêtés des 30 novembre et 1er décembre
    #: 2016), avant « après l'âge de 62 ans » (arrêté du 22 mars 2017).
    surcote_depuis_l_age_legal: bool
    #: ``par_age_seul`` ne compte que les trimestres civils ENTIERS d'exercice
    #: au régime qui suivent le trimestre civil où tombe l'âge de départ du
    #: décompte : la CARCDSF majore « par trimestre civil entier d'exercice
    #: libéral suivant le dernier jour du trimestre civil incluant l'âge »
    #: (statuts de 2011, article 19, I, c ; règlement de 2026, article 3).
    surcote_trimestres_civils_d_exercice: bool
    #: Avec lui, deux taux selon la date du trimestre : ``surcote_par_trimestre``
    #: pour ceux accomplis depuis le 1er janvier de cette année,
    #: ``surcote_par_trimestre_d_avant`` pour les autres, chacun sous
    #: ``surcote_trimestres_maximum`` — la CARCDSF, 1 % avant 2024 dans la
    #: limite de 20 %, 1,25 % depuis dans la limite de 25 % (statuts de 2024,
    #: article 35, I, c). ``None`` : un seul taux.
    surcote_par_trimestre_depuis: int | None
    surcote_par_trimestre_d_avant: float | None
    #: ``par_age_seul`` compte du premier jour du trimestre civil qui suit
    #: celui où l'âge est atteint, jusqu'à la date d'effet, le palier et l'âge
    #: maximum lus de même : la CARMF et l'ASV majorent « par trimestre
    #: séparant le premier jour du trimestre civil suivant celui où le médecin
    #: atteint cet âge de la date d'effet de la retraite » (statuts, articles
    #: 15 et 12, depuis 2017).
    surcote_du_trimestre_civil_suivant: bool
    #: Plafond en euros de la majoration pour enfants, et année à laquelle il
    #: est publié. Le plafond suit ensuite la valeur de service du point.
    plafond_majoration_enfants: float | None
    plafond_majoration_annee: int | None
    #: Le régime au titre duquel le plafond s'oppose, et dont il suit la
    #: valeur du point : de 2012 à 2018, 1 000 € « au titre de l'Agirc et
    #: [...] au titre de l'Arrco » (accord du 18 mars 2011), chacun à part.
    #: ``None`` : un plafond commun à toute la complémentaire, celui du
    #: régime unifié depuis 2019, au point du régime de la fiche.
    plafond_majoration_regime: str | None
    #: Barème PROPRE de la majoration pour enfants, indexé par le nombre
    #: d'enfants — le dernier taux vaut au-delà. ``None`` : le barème commun
    #: de ``_taux_majoration_enfants``. Les marins bonifient dès DEUX enfants,
    #: 5 %, puis 10 % pour trois et 15 % au-delà (R. 14 de leur code).
    taux_majoration_enfants: tuple[float, ...] | None
    #: LA RÈGLE DES ENFANTS FIGÉE AU JOUR D'UN TRANSFERT : la majoration de
    #: durée (L. 351-4) que porte la période se lit dans la version de ce
    #: jour (AAAA-MM-JJ), non dans celle de la date d'effet. La rente de la
    #: Compagnie générale des eaux la compte « selon la réglementation en
    #: vigueur au 1er janvier 1991 » (circulaire Cnav n° 49/91, § 21), celle
    #: de la CCI de Roubaix selon celle du 1er janvier 1998 (n° 34/98,
    #: § 212). ``None`` : la version de la date d'effet.
    majoration_de_duree_lue_au: str | None
    #: La majoration de durée va à cette période AVANT le régime général :
    #: la retraitée d'avant le transfert, dont la majoration « avait été
    #: laissée à la charge de l'ex-régime spécial en application de l'art.
    #: R. 173-15 » (49/91, § 21, 1 ; 34/98, § 2121).
    majoration_de_duree_avant_le_regime_general: bool
    #: Nombre de points attribués quand l'assiette atteint le repère
    #: ci-dessous. Sert aux régimes dont le barème est écrit en POINTS et non
    #: en prix d'achat — le régime de base des libéraux, la complémentaire
    #: agricole. ``None`` : les points s'achètent, cf. ``valeurs_point.csv``.
    points_maximum: float | None
    #: Les ``points_maximum`` sont ceux de la cotisation ANNUELLE au repère, et
    #: une année incomplète n'en a que la part de ses mois : « le nombre de
    #: points acquis est calculé au prorata des cotisations acquittées »
    #: (D. 643-1). Faux : le barème rend les points d'une année entière, le
    #: repère et l'assiette d'une ligne incomplète étant réduits ensemble.
    #: Interrupteur, voir la fiche ``points_au_prorata_des_cotisations``.
    points_au_prorata_des_cotisations: bool
    #: Bornes de l'assiette exprimées EN EUROS plutôt qu'en plafonds de la
    #: Sécurité sociale. La plupart des régimes découpent leur assiette en
    #: multiples du plafond, qui suit les salaires ; d'autres la fixent en
    #: euros et ne l'indexent pas. C'est le cas des tranches de la
    #: complémentaire des avocats : 42 507 € en 2023, en 2025 et en 2026, alors
    #: que le plafond passait de 43 992 à 48 060 € sur la même période. Les
    #: exprimer en plafonds les ferait donc dériver. ``None`` : les bornes en
    #: plafonds ci-dessus s'appliquent.
    borne_basse_euros: float | None
    borne_haute_euros: float | None
    #: Pension annuelle servie à taux plein par un régime FORFAITAIRE, dans les
    #: euros de ``pension_forfaitaire_annee``, proratisée par la durée. Elle ne
    #: dépend pas du revenu : c'est tout l'objet d'un régime forfaitaire, et
    #: c'est ce qu'un compte notionnel supprime le plus radicalement.
    pension_forfaitaire_annuelle: float | None
    pension_forfaitaire_annee: int | None
    #: Ce que suit la pension forfaitaire, faute de quoi elle suit les prix
    #: depuis son millésime : ``avts``, l'allocation aux vieux travailleurs
    #: salariés à la date d'effet (la retraite forfaitaire agricole jusqu'au
    #: 9 août 2014, L. 732-24 et l'ancien article 1121) ; ``pensions``, les
    #: coefficients de L. 161-23-1 depuis son millésime (depuis le 10 août
    #: 2014, l'AVTS du 1er janvier 2014 « revalorisé »).
    pension_forfaitaire_suit: str | None
    #: Le second montant lu, ``(annee, euros)``, que la pension REJOINT : entre
    #: son millésime et cette année, aucun n'étant publié, elle va du premier à
    #: celui-ci à pas constant, une fois les prix retirés — la CNBF de juillet
    #: 1978 à 2014. ``None`` : elle suit les prix. Voir
    #: :meth:`~.macro.DonneesMacro.montant_entre_deux_lus`.
    pension_forfaitaire_rejoint: tuple[int, float] | None
    #: Nombre de points garantis chaque année à qui cotise au régime, quelle
    #: que soit son assiette. C'est la garantie minimale de points de l'Agirc :
    #: un objectif de 144 points par an de 1989 à 1996, de 120 de 1997 à 2018,
    #: écrit pour un taux contractuel de 16 % et proportionnel au taux de
    #: l'entreprise, y compris pour un cadre dont la tranche B est nulle. Ils
    #: ne sont pas gratuits : une cotisation forfaitaire les achète, au prix de
    #: tout autre point (convention du 14 mars 1947, art. 6, § 2, F), et le
    #: compte notionnel la reçoit. Le forfait publié, quand il existe, l'emporte
    #: sur cet objectif (``ValeursPoint.garantie``). Voir :meth:`points_garantis`.
    points_minimum_annuels: float | None
    #: Points attribués par TRIMESTRE VALIDÉ, sans égard au montant cotisé.
    #: C'est la règle du régime de base des professions libérales pour tout ce
    #: qui précède la réforme de 2004 : « les trimestres validés avant le
    #: 1er janvier 2004 sont convertis en points à raison de cent points par
    #: trimestre » (D. 643-1). Le droit d'avant 2004 n'était pas contributif —
    #: l'allocation vieillesse valait un quinzième de l'AVTS par année cotisée,
    #: la même pour tous —, et c'est pourquoi sa conversion ignore l'assiette.
    #: Le nombre de trimestres, lui, reste celui que le revenu a validés.
    points_par_trimestre_valide: float | None
    #: Le TAUX DE CALCUL DES POINTS, quand le régime le fixe à part de son taux
    #: de cotisation : l'Agirc-Arrco calcule les points à 6,20 % et 17 %, et
    #: appelle 7,87 % et 21,59 %, arrondis de 127 % de ces taux. Diviser la
    #: cotisation par le taux d'appel rendait 6,197 %. ``None`` : la
    #: cotisation divisée par le taux d'appel.
    taux_calcul_points: float | None
    #: L'ÉCRÊTEMENT du salaire de chaque année retenue, en plafonds : entier
    #: jusqu'au premier nombre, compté pour la part du deuxième au-delà, et
    #: pour rien au-delà du troisième — la CRPCEN, « pour moitié » de trois à
    #: sept plafonds (décret n° 90-1215, article 89). ``None`` : aucun.
    ecretement_salaire_reference: tuple[float, float, float | None] | None
    #: Le PLAFOND du salaire de référence, en traitements de l'indice 100 de
    #: la fonction publique, au-delà duquel la portion du salaire ne compte que
    #: pour ``part_au_dela_du_plafond`` : les marins, huit traitements et
    #: moitié (R. 11, 3° de leur code). ``None`` : aucun.
    plafond_en_traitements_de_l_indice_100: float | None
    part_au_dela_du_plafond: float | None
    #: POINTS D'AJUSTEMENT, qui s'ajoutent aux points par trimestre : leur
    #: nombre vaut ``points_ajustement_par_forfait`` fois la cotisation
    #: proportionnelle divisée par la cotisation forfaitaire, dans la limite
    #: de ``points_ajustement_maximum`` par an. C'est l'ASV des médecins depuis
    #: 2012 : 27 points pour le forfait, et « dans la limite de neuf points par
    #: an », l'ajustement multiplié par « les deux tiers » des 27 points et
    #: divisé par le forfait (décret n° 2011-1644, art. 3).
    points_ajustement_par_forfait: float | None
    #: SEUIL DU CAPITAL : en deçà de ce nombre de points, le régime verse un
    #: capital une fois au lieu d'une rente. C'est le RAFP, « servie sous forme
    #: de capital lorsque le nombre de points acquis est inférieur à 5 125 »
    #: (décret n° 2004-569, art. 9).
    capital_seuil_points: float | None
    #: LA RENTE OU LE CAPITAL selon la durée de services et les points : le
    #: RAVGDT depuis 2006 (``ravgdt``), quinze ans et 400 points au moins, des
    #: quinzièmes de sept à quinze ans, un capital de dix annuités en dessous
    #: (arrêté du 13 novembre 1963, article 16). ``None`` : une rente.
    rente_ou_capital: str | None
    points_ajustement_maximum: float | None
    #: BARÈME DE POINTS NOMMÉ, dont la formule vit dans le moteur parce qu'elle
    #: ne se laisse pas écrire en colonnes. Une seule valeur pour l'instant :
    #: ``msa_proportionnelle``, la retraite proportionnelle des non-salariés
    #: agricoles (R. 732-70 et R. 732-71 du code rural). Le nombre de points
    #: y dépend du revenu par quatre paliers — 15 points jusqu'à 400 SMIC
    #: horaires, une pente jusqu'à 800, un plateau à 30 jusqu'à deux fois le
    #: minimum contributif, puis une pente jusqu'au maximum M de l'année —, et
    #: la pension multiplie les points par 37,5 / la durée requise en années.
    bareme_points: str | None
    #: LA PENSION DES NON-SALARIÉS AGRICOLES DEPUIS 2026, que l'article
    #: L. 732-24 réécrit (loi n° 2025-199, article 87) : le revenu annuel moyen
    #: des meilleures années depuis 2016 (1°), la retraite forfaitaire sur la
    #: seule durée d'avant 2016 (2°, a), et la moyenne des points des
    #: meilleures années d'avant 2016, multipliée par le nombre de ces années
    #: (2°, b), le nombre d'années étant réparti par R. 173-3-2. Voir
    #: ``pensionDesNonSalariesAgricoles`` de ``moteur/js/droit/liquider.js``.
    meilleures_annees_non_salaries: bool
    #: Le calcul PROVISOIRE des pensions prenant effet en 2026 et en 2027 :
    #: l'ancienne section, la moyenne des points d'avant 2016 en plus (décret
    #: n° 2025-1409, article 6 ; loi n° 2025-199, article 87, VIII, B), puis
    #: le nouveau calcul fait au plus tard le 31 mars 2028, retenu s'il est plus
    #: favorable (décret n° 2025-1410, article 13).
    calcul_provisoire_non_salaries: bool
    #: BARÈME D'UN AUTRE RÉGIME. Le prix d'achat et la valeur de service du
    #: point sont ceux du régime nommé ici, et non ceux du code de la fiche.
    #: Une seule situation l'exige : une TRANCHE que tous les affiliés d'un
    #: régime ne cotisent pas. La tranche 2 de l'Arrco n'est due que par les
    #: non-cadres — les cadres cotisent l'Agirc au-dessus du plafond —, et elle
    #: forme donc une fiche à part, que l'affiliation donne aux uns et pas aux
    #: autres ; ses points restent des points Arrco.
    points_de: str | None
    #: VALEUR DE SERVICE DU POINT écrite dans la fiche, en euros de
    #: ``valeur_point_annee``, pour les régimes dont la caisse est seule à la
    #: publier et dont `valeurs_point.csv` ne porte donc rien de certifiable.
    #: Revalorisée sur les prix, comme la loi le prescrit (L. 161-23-1).
    valeur_point_euros: float | None
    valeur_point_annee: int | None
    #: ``pensions`` : la valeur écrite suit les coefficients de L. 161-23-1
    #: depuis son millésime, et les prix au-delà de la dernière revalorisation
    #: parue (R. 732-66 depuis 2026, « 4,589 euros au 1er janvier 2025 [...]
    #: revalorisée dans les conditions prévues à l'article L. 161-23-1 ») ;
    #: sinon, les prix.
    valeur_point_suit: str | None
    #: BARÈME DU TRIMESTRE : le nom d'une table ``legislation/bareme_trimestre_
    #: <nom>.csv`` qui donne, par date d'effet, la valeur du trimestre et le
    #: coefficient de majoration de la durée. La pension minière est « le
    #: produit de la durée de services par la valeur du trimestre de services
    #: de l'année de leur prise d'effet » (article 131 du décret n° 46-2769),
    #: durée affectée d'un coefficient de majoration (article 131-1) ; la table
    #: prime alors sur ``valeur_point_euros``.
    bareme_trimestre: str | None
    #: VALEUR DU POINT SELON LA GÉNÉRATION : le nom de la fiche de
    #: ``data/reference/regles/`` dont la version en vigueur à la date d'effet
    #: donne le multiplicateur de chaque génération, et dit si la série de
    #: ``valeurs_point.csv`` est la valeur de référence ou doit être ramenée à
    #: la base (``cavp_valeur_par_generation``, la complémentaire de la CAVP).
    valeur_par_generation: str | None
    #: VALEUR DE SERVICE PAR TRANCHE D'ANNÉES D'ACQUISITION : le nom de la
    #: fiche de ``data/reference/regles/`` dont la version en vigueur à la date
    #: d'effet donne, pour les points acquis dans chaque tranche d'années, une
    #: valeur propre (L. 645-5, deuxième alinéa : les ASV des professions de
    #: santé depuis 2006) ; les autres points gardent la valeur du régime.
    valeur_par_tranche: str | None
    #: PLAFOND DE LA DURÉE LIQUIDÉE, levé pour les trimestres accomplis avant un
    #: âge : « le nombre maximum de trimestres susceptibles d'être pris en
    #: compte pour le calcul de la pension est de cent-vingt ; toutefois, pour
    #: les affiliés qui ont réalisé cette durée avant l'âge de cinquante-cinq
    #: ans, les trimestres accomplis postérieurement sont pris en compte
    #: jusqu'à ce que cet âge soit atteint » (article 136 du même décret).
    trimestres_maximum: int | None
    trimestres_maximum_leve_avant_age: float | None
    #: Repère d'assiette, exprimé en heures de SMIC. ``None`` : le repère est
    #: la borne haute de l'assiette, en plafonds de la Sécurité sociale.
    assiette_repere_smic: float | None
    #: L'assiette est-elle relevée au repère quand elle lui est inférieure ?
    #: C'est l'assiette minimale de la complémentaire agricole.
    assiette_plancher: bool
    #: L'assiette EST le repère, quel que soit le revenu — et non un
    #: plancher. C'est la base forfaitaire du régime des cultes : les
    #: articles R. 382-89 et R. 382-90 l'égalent au SMIC mensuel, que
    #: l'assuré perçoive davantage, moins, ou rien du tout. Un ministre
    #: du culte n'a pas de salaire dont on prélèverait une fraction ; la
    #: congrégation et lui cotisent sur un forfait.
    assiette_forfaitaire: bool
    #: Le repère en heures de SMIC se compte-t-il au SMIC DE CHAQUE MOIS, et
    #: non à celui du 1er janvier ? La base forfaitaire des cultes « est égale,
    #: par mois, à la valeur horaire du salaire minimum de croissance en
    #: vigueur » (R. 382-89, R. 382-90 ; R. 721-29 et R. 721-30 depuis 1998) :
    #: un relèvement en cours d'année la relève au mois qu'il prend effet
    #: (``smicHoraireDesMois``, ``moteur/js/macro.js``).
    smic_du_mois: bool
    #: ASSIETTE MINIMALE, en plafonds annuels de la Sécurité sociale : la
    #: cotisation est due sur au moins cette assiette, quel que soit le
    #: revenu. C'est la forme de la CARPIMKO depuis 2026 — « l'assiette de
    #: cette cotisation est comprise entre un minimum et un maximum »,
    #: 50 % et 300 % du plafond (décret n° 2025-1076, art. 7 et 14). Un
    #: seuil qui relève l'assiette, et non un abattement qui la retranche.
    assiette_minimale_pass: float | None
    #: PLAFOND DES PRIMES, en fraction du TRAITEMENT INDICIAIRE — la part du
    #: revenu que les primes ne sont pas. Le RAFP cotise sur les primes « dans
    #: la limite de 20 % du traitement indiciaire brut total [...] perçu au
    #: cours de l'année considérée » (décret n° 2004-569, art. 2, dans toutes
    #: ses versions depuis 2004) : des primes qui font 25 % de la rémunération
    #: valent un tiers du traitement, et n'en cotisent que 15 %. Voir
    #: :meth:`part_du_revenu`.
    plafond_primes_traitement: float | None
    #: COTISATION PAR CLASSES : le régime ne prélève ni un taux ni un forfait
    #: mais un MONTANT par palier de revenu, lu dans `classes_cotisation.csv`.
    #: C'est la forme de la Cipav d'avant 2023.
    cotisation_par_classes: bool
    #: ASSIETTE PAR GRILLE : le régime cotise et liquide sur un SALAIRE
    #: FORFAITAIRE par catégorie, lu dans `salaires_forfaitaires.csv` sous ce
    #: code, et non sur la rémunération réelle. C'est le régime des marins :
    #: vingt catégories de fonction à bord, dont le montant est fixé par
    #: arrêté chaque année. Une carrière saisie porte un revenu, pas une
    #: fonction : le moteur range l'assuré, chaque année, dans la catégorie
    #: dont le forfait est le plus proche de son revenu annualisé.
    assiette_grille: str | None
    #: L'ASSIETTE N'EST PAS LE REVENU, mais une grandeur qui lui est
    #: proportionnelle et que la carrière saisie ne porte pas. Deux sections
    #: libérales sont dans ce cas, et c'est ce qui les tenait hors du
    #: catalogue : la CAVAMAC prélève sur les COMMISSIONS BRUTES que les
    #: compagnies versent à l'agent général, la CPRN sur les PRODUITS DE
    #: L'OFFICE du notaire. L'une et l'autre valent plusieurs fois le revenu
    #: professionnel qui reste à l'assuré une fois ses charges payées.
    #:
    #: Le facteur reconstitue cette grandeur : assiette = revenu × facteur,
    #: avant application des bornes. C'est une MOYENNE DE SECTION, prise dans
    #: les statistiques de la caisse, et elle ne décrit aucun assuré en
    #: particulier — deux agents généraux à même revenu n'ont pas les mêmes
    #: commissions. Le taux, lui, reste celui du texte : la fiche ne maquille
    #: pas le facteur en taux, elle le nomme.
    assiette_facteur_revenu: float | None
    #: COTISATION FORFAITAIRE, en euros de `cotisation_forfaitaire_annee`,
    #: qui s'AJOUTE à la cotisation proportionnelle. C'est la forme du
    #: complémentaire des chirurgiens-dentistes : 3 210,60 € en 2026,
    #: attribuant six points, PLUS 11,35 % du revenu. Ni un taux ni un
    #: forfait pur — les deux à la fois, et le modèle ne savait exprimer
    #: que le premier. Indexée sur les prix, comme la pension
    #: forfaitaire, faute d'une série publiée pour les années anciennes.
    cotisation_forfaitaire_euros: float | None
    cotisation_forfaitaire_annee: int | None
    avantages_non_contributifs: tuple[str, ...]
    #: Taux prélevé sur la TOTALITÉ de la rémunération, en plus du taux
    #: ci-dessus, et qui n'ouvre AUCUN droit — la cotisation « déplafonnée » du
    #: régime général, créée en 1991 pour l'employeur et 2004 pour le salarié.
    #:
    #: Le scénario 1 l'ignore, et c'est le droit : elle finance la solidarité
    #: sans rien acquérir. Les comptes notionnels la portent au compte, parce
    #: que leur principe est d'y inscrire ce qui a été VERSÉ. Elle est donc lue
    #: par le seul constructeur de compte, jamais par le calcul de la pension
    #: actuelle : la séparer d'un champ plutôt que d'une seconde période garantit
    #: qu'elle ne peut pas déplacer l'étalon par inadvertance.
    taux_cotisation_deplafonnee: float = 0.0
    #: Fraction de ce taux supportée par l'assuré. Elle n'a rien à voir avec
    #: celle du taux plafonné : en 2025, le salarié porte 0,40 point sur 2,42,
    #: soit 16,6 %, contre 44,7 % sur la part plafonnée.
    part_salariale_deplafonnee: float = 0.0
    #: LA PENSION DES CULTES EN DEUX FRACTIONS : celle des périodes d'avant
    #: 1998 aux règles du 31 décembre 1997, adaptées en 2006, et celle des
    #: suivantes aux règles du régime général (L. 382-27). Voir
    #: ``moteur/js/droit/cultes.js``.
    fractions_des_cultes: bool = False
    #: POINTS GRATUITS attribués à la liquidation pour les années d'avant la
    #: création du régime : voir :class:`PointsGratuits`. ``None`` partout
    #: ailleurs qu'à la RCO des non-salariés agricoles.
    points_gratuits: PointsGratuits | None = None
    #: POINTS D'INVALIDITÉ attribués pour chaque mois ou trimestre d'une
    #: invalidité : voir :class:`PointsInvalidite`. ``None`` partout ailleurs
    #: qu'aux complémentaires des artisans et des commerçants.
    points_invalidite: PointsInvalidite | None = None
    #: L'invalide du régime ne cotise pas sur l'activité qu'il cumule avec sa
    #: pension (D. 635-2 depuis 2013, au RCI) : ``invalide_exonere``.
    invalide_exonere: bool = False
    #: LE BARÈME DE L'ARTICLE 41 DE LA LOI DU 31 MARS 1873, que l'article 10
    #: de la loi locale du 15 novembre 1909 applique aux ministres des cultes
    #: d'Alsace-Moselle : rien sous dix années entières de services, puis
    #: 20/60, 1/60 par année jusqu'à trente, 1/120 au-delà, 45/60 au plus.
    bareme_de_1873: bool = False
    #: L'ÂGE DEPUIS LEQUEL L'INAPTE EST SERVI SANS COEFFICIENT, dans un régime
    #: en points, pour une pension que la période liquide : « À partir de 62
    #: ans » « En cas d'inaptitude au travail », écrivent les statuts de la
    #: CAVOM du 1er janvier 2016 au 31 décembre 2024 (article 14, I, 1°).
    #: ``None`` : l'inapte reçoit le coefficient de son âge ;
    #: ``age_legal_par_generation`` : l'âge de L. 161-17-2 de sa génération
    #: (CARCDSF, statuts de 2011, article 19, I, a).
    age_sans_coefficient_de_l_inapte: float | str | None = None
    #: L'INVALIDE DE LA CAISSE SERVI COMME L'INAPTE, dès le même âge : « Le
    #: médecin bénéficiant de l'allocation d'invalidité prévue par les statuts
    #: du régime invalidité-décès est admis au bénéfice de la retraite »
    #: (CARMF, article 31 de la complémentaire). La valeur : les affiliations
    #: dont la reprise arrête l'allocation, « toute profession de santé »
    #: (règlement invalidité-décès, article 2). ``None`` : l'invalide reçoit
    #: le coefficient de son âge s'il n'est pas reconnu inapte.
    invalide_sans_coefficient: tuple[str, ...] | None = None
    #: LA MAJORATION DE CEUX QUE LA SECTION SERT SANS COEFFICIENT — l'inapte
    #: (``age_sans_coefficient_de_l_inapte``), l'invalide
    #: (``invalide_sans_coefficient``), les ``categories_sans_coefficient`` —,
    #: à la place de celle de leur âge quand elle est plus forte : « il est
    #: fait application d'un coefficient de majoration de 13 % » (CARMF, depuis
    #: 2017). ``None`` : celle de leur âge.
    majoration_des_dispenses: float | None = None
    #: L'ASSURÉ HANDICAPÉ SERVI SANS COEFFICIENT, dans un régime en points,
    #: quand le départ anticipé des assurés handicapés (L. 351-1-3) ouvre la
    #: liquidation : « à partir de l'âge prévu à l'article L. 351-1-3 […],
    #: pour les assurés handicapés, dès lors que la pension du régime de base
    #: des travailleurs salariés est liquidée » (règlements de l'IRCEC depuis
    #: l'arrêté du 17 avril 2024).
    sans_coefficient_du_handicape: bool = False
    #: LA MINORATION LIT LA DURÉE DU TAUX PLEIN de la table commune, et non
    #: `duree_requise_table`, que le forfait et la valeur du point gardent : les
    #: non-salariés agricoles depuis 2009 (R. 732-39 du code rural).
    minoration_a_la_duree_du_taux_plein: bool = False
    #: LES CATÉGORIES SERVIES SANS COEFFICIENT, dans un régime en points, pour
    #: une pension que la période liquide, chacune aux conditions que sa fiche
    #: écrit à la date d'effet : l'ancien déporté ou interné, l'ancien
    #: combattant ou prisonnier de guerre, à la CARCDSF (statuts de 2007,
    #: article 20). ``None`` : aucune.
    categories_sans_coefficient: tuple[str, ...] | None = None
    #: LA CARRIÈRE LONGUE MINORÉE DE LA PREMIÈRE PENTE SEULE, de son âge au
    #: palier (``decote_palier_age``), pour une pension que la période
    #: liquide : « un coefficient de minoration égal à - 1,25 % par trimestre
    #: manquant jusqu'à l'âge de 65 ans », écrivent les statuts de la CAVP
    #: depuis le 10 janvier 2024 (article 15) et son règlement de 2026
    #: (article 12). ``False`` : la carrière longue reçoit la minoration de
    #: tous.
    carriere_longue_minoree_jusqu_au_palier: bool = False
    #: LA CARRIÈRE LONGUE N'OUVRE PAS CE RÉGIME, pour une pension que la
    #: période liquide : ses statuts n'ouvrent la pension qu'à leur âge, et ne
    #: nomment pas le départ pour carrière longue du régime de base (CARPIMKO,
    #: statuts de 2015, articles 11, 12 et 12 quater ; règlement de 2026,
    #: article 3). ``False`` : la carrière longue l'ouvre avec la base.
    fermee_a_la_carriere_longue: bool = False
    #: LA LONGUE CARRIÈRE MINORÉE D'UN COEFFICIENT FIXE, pour une pension que
    #: la période liquide : « Avec, dans les deux cas, l'application d'un
    #: coefficient de minoration de 15 % », écrivent les statuts de la CAVAMAC
    #: depuis le 1er janvier 2024 (article 16) et son règlement de 2026
    #: (article 5). ``None`` : la longue carrière reçoit la minoration de tous.
    carriere_longue_minoree_de: float | None = None
    #: L'ÂGE DEPUIS LEQUEL CE COEFFICIENT FIXE EST SERVI : « au plus tôt : - à
    #: 62 ans pour les assurés ayant commencé leur activité avant l'âge de
    #: 20 ans ; - à 63 ans pour les assurés ayant commencé leur activité avant
    #: l'âge de 21 ans » (mêmes articles). ``None`` : dès que la longue
    #: carrière ouvre la liquidation.
    carriere_longue_minoree_depuis_l_age: float | None = None
    #: L'ÂGE AUQUEL LA SECTION OUVRE SES DROITS À L'INAPTE, quand sa
    #: génération ouvre plus tard, pour une pension que la période liquide :
    #: « a) 62 ans pour les affiliés relevant du a du 2° de l'article
    #: L. 643-4 », écrivent les statuts de la CAVOM depuis le 1er janvier 2025
    #: (article 14, 1°). ``None`` : l'inapte attend l'âge de sa génération.
    age_ouverture_de_l_inapte: float | None = None
    #: L'ÂGE D'OUVERTURE DE L'INVALIDE, quand le régime arrête sa pension d'invalidité à
    #: cet âge : soixante ans, l'avocat, de novembre 1976 à 2003 (R. 723-55 ; décret
    #: n° 55-413, article 38-8). ``None`` : celui de chacun.
    age_ouverture_de_l_invalide: float | None = None
    #: L'ÂGE DE L'ANCIEN PRISONNIER OU COMBATTANT : la section ouvre ses droits
    #: à l'âge du palier de sa captivité (fiche
    #: ``taux_plein_anciens_combattants_prisonniers``), au plus tôt à l'âge que
    #: la table donne pour l'année de la date d'effet, la dernière année écrite
    #: qui la précède (décret n° 74-434, article 2). ``None`` : rien de propre.
    age_ouverture_des_anciens_combattants: dict[int, float] | None = None
    #: L'ÂGE DE LA SURCOTE DE QUI POUVAIT PARTIR AVANT UN `jour` : `age` (RATP,
    #: décret n° 2008-637, article 51-1, IX ; Banque de France, article 69,
    #: VI). ``None`` : l'âge de la période vaut pour tous.
    age_surcote_droit_ouvert_avant: dict[str, str | float] | None = None
    #: L'ENFANT INVALIDE À 80 % DANS LA MAJORATION POUR ENFANTS : il en compte
    #: `compte_pour`, reconnu tel avant ses `avant_l_age` ans, et vaut à son
    #: parent la majoration `enfant_unique` quand il est le seul (IEG, annexe
    #: 3, article 21, I). ``None`` : il compte pour un.
    majoration_enfant_invalide: dict[str, float] | None = None
    #: BORNES EN EUROS, ANNÉE PAR ANNÉE : celle que le régime fixe lui-même
    #: chaque année, et qui ne suit ni le plafond de la Sécurité sociale ni un
    #: montant figé. C'est le plafond propre de la première tranche du RCI de
    #: 2013 à 2024 (D. 635-7) : le plafond de 2013, revalorisé chaque année du
    #: plus petit des coefficients du revenu de référence et des pensions —
    #: 42 946 € en 2024, quand le plafond de la Sécurité sociale valait
    #: 46 368 €. Paires (année, euros) : chacune remplace, l'année qu'elle
    #: nomme, la borne que donne ``assiette``.
    borne_basse_par_annee: tuple[tuple[int, float], ...] = ()
    borne_haute_par_annee: tuple[tuple[int, float], ...] = ()
    #: Les deux bornes en plafonds de la Sécurité sociale, quand ``assiette`` n'en
    #: nomme pas de telles : celles des tranches de Polynésie au-delà du dernier
    #: arrêté lu, à la part du plafond qu'elles font cette année-là.
    bornes_en_plafonds: tuple[float, float] | None = None
    #: LA PENSION QUI PREND EFFET AU TRIMESTRE CIVIL : les dates présumées —
    #: le premier du mois qui suit la demande —, [début, fin) en AAAA-MM-JJ,
    #: que le texte du régime reporte « au premier jour du trimestre civil qui
    #: suit » (CAVOM, CARPIMKO, CAVP, CARMF depuis le 18 juillet 2026). Les
    #: bornes sont celles du texte lu, non celles de la période. ``None`` : la
    #: pension prend effet le premier du mois (``droit/departs.py``).
    effet_au_trimestre_civil: tuple[str, str | None] | None = None
    #: LE SEUIL DU FORFAIT : sous ce nombre de trimestres du régime, la
    #: pension forfaitaire n'est pas servie au prorata, mais rien (``aucune``)
    #: ou l'allocation aux vieux travailleurs salariés de la date d'effet au
    #: prorata des trimestres sur le seuil (``avts``), pour les pensions qui
    #: prennent effet avant le jour dit : la CNBF, trente ans d'exercice depuis
    #: 1955, vingt depuis le 28 novembre 1969 et, dès 1955, pour l'inapte (le
    #: quatrième terme), quinze depuis 1989 (R. 723-35), une fraction de
    #: l'allocation de 1992 à 2016 (L. 723-11 ; R. 723-37, 3°). ``None`` :
    #: aucun seuil.
    seuil_du_forfait: tuple[int, str, str | None, int | None] | None = None
    #: L'EXERCICE QUI COMPTE AVANT LE RÉGIME, statut par statut : les années
    #: d'un statut antérieures au jour dit comptent à la durée du régime, sans
    #: cotisation — l'exercice de la profession d'avocat avant la loi du
    #: 12 janvier 1948 (R. 723-36, R. 723-39). Vide : rien.
    exercice_valide_avant: tuple[tuple[str, str], ...] = ()
    #: L'EXERCICE COMPTÉ EN ANNÉES : les mois à partir desquels une fraction d'année
    #: d'exercice « compte pour un an », une moindre pour rien — six pour l'avocat,
    #: jusqu'en 2003 (décret n° 55-413, article 31 ; R. 723-38). ``None`` : la durée se
    #: compte en trimestres.
    exercice_a_l_annee: int | None = None
    #: L'INVALIDITÉ DÉFINITIVE n'est de l'exercice que « pour parfaire la durée minimale
    #: d'exercice donnant droit à une pension » (R. 723-55 ; décret n° 55-413, article
    #: 38-8, depuis novembre 1976) : elle fait atteindre le seuil du forfait, et rien
    #: au-delà.
    invalidite_parfait_l_exercice: bool = False
    #: LES PÉRIODES ASSIMILÉES à l'exercice, par leur nature : le service national de
    #: l'avocat, depuis le 26 décembre 2001 (L. 161-19). Vide : aucune.
    exercice_assimile: tuple[str, ...] = ()
    #: LE TEMPS DE GUERRE AJOUTÉ à l'âge et au temps d'exercice : l'avocat, de 1955 à
    #: 2003 (décret n° 55-413, article 29 ; R. 723-32) ; depuis novembre 1976, celui
    #: dont le barreau est la première activité, commencée après la guerre. ``None`` :
    #: rien ne s'ajoute.
    temps_de_guerre_ajoute: dict[str, str | int | None] | None = None
    #: LES ANNÉES DE STAGE, qui ne comptent pas à la durée liquidée : la loi du
    #: 22 juillet 1922 n'affilie l'agent des chemins de fer secondaires qu'après
    #: un an de service (article 3). Zéro : toutes comptent.
    annees_de_stage: int = 0
    #: L'AJOURNEMENT FIGÉ À UN JOUR : ``par_age_seul`` ne compte pas au-delà de
    #: l'âge que l'assuré avait atteint ce jour (AAAA-MM-JJ), quand il liquide
    #: après. L'Agirc cesse d'appliquer ses coefficients d'ajournement « à
    #: compter du 1er juillet 1956 », et garde à qui avait plus de
    #: soixante-cinq ans au 30 juin 1956 ceux « correspondant à l'âge atteint »
    #: ce jour-là (avenant du 14 juin 1955, article 1er). ``None`` : l'âge de
    #: la liquidation.
    surcote_a_l_age_atteint_le: str | None = None
    #: Le nombre des meilleures années du salaire annuel moyen, quand il n'est
    #: ni dix ni vingt-cinq : les cinq de Mayotte, de 1987 à 2005 (décret
    #: n° 87-175, article 9 ; décret n° 2003-589, article 7, II). ``None`` :
    #: celui que dit ``salaire_reference``.
    nombre_de_meilleures_annees: int | None = None
    #: Les TRIMESTRES au-delà desquels chacun ne compte plus que pour moitié
    #: dans la pension : les clercs de notaires avant 1970, un soixante-cinquième
    #: puis un cent trentième (décret du 30 juin 1939, article 24), un
    #: soixantième puis un cent vingtième (décret n° 51-721, article 22)
    #: au-delà de trente années. ``None`` : chacun compte en entier.
    trimestres_pour_moitie_au_dela: int | None = None
    #: Le salaire de référence sur les salaires RÉELLEMENT PERÇUS, sans les
    #: revaloriser : les clercs de notaires de 1951 à 1977 (décret n° 51-721,
    #: article 22, § 4), et le salaire moyen de 1939.
    salaires_reellement_percus: bool = False
    #: Le même nombre selon la génération, ``((génération, années), …)`` par
    #: génération croissante : les pensions de Mayotte de 2018 à 2027 (décret
    #: n° 2003-589, article 7, II, rédaction du 1er janvier 2018). ``()`` :
    #: aucune table.
    nombre_de_meilleures_annees_par_generation: tuple[tuple[int, int], ...] = ()
    #: Le jour où la pension servie est liquidée à nouveau aux règles de ce
    #: jour, si c'est plus favorable : les pensions de Mayotte au 1er janvier
    #: 2003 (ordonnance n° 2002-411, article 21, I). ``None`` : jamais.
    liquidee_a_nouveau_le: str | None = None
    #: LES TAUX PROPRES DES NON-SALARIÉS : ce que paie au régime général un
    #: assuré SANS EMPLOYEUR — l'artisan, le commerçant depuis 2018, le libéral
    #: non réglementé depuis 2019 —, à qui le droit fixe son barème (D. 633-3) :
    #: 17,15 % sous le plafond et 0,60 % sur la totalité, 0,72 % depuis 2025,
    #: là où le salarié et son employeur versent 15,45 % et 2,30 à 2,51 %.
    #: ``None`` : il paie les taux de la période. Datés année par année
    #: (``taux_cotisation_annuels.csv``), lus par le compte notionnel et la
    #: fiche de paie, jamais par la liquidation, que le taux ne change pas.
    taux_cotisation_non_salarie: float | None = None
    taux_cotisation_deplafonnee_non_salarie: float | None = None
    #: LA PART DE L'ASSURANCE MALADIE dans les prestations complémentaires de
    #: vieillesse (PCV, ex-ASV) des professionnels de santé conventionnés :
    #: la fraction de la cotisation TOTALE que les caisses d'assurance maladie
    #: versent pour lui (L. 645-2 et L. 645-3, L. 162-14-1, 5°). La fiche
    #: porte la part du professionnel seul, que le statut, sans employeur,
    #: paie ; ces fractions en tirent celle des caisses — deux tiers du
    #: forfait et de l'ajustement du médecin de secteur 1 (D. 645-3), deux
    #: tiers du forfait et 60 % de l'ajustement de l'auxiliaire médical, deux
    #: tiers du forfait et la moitié de l'ajustement du chirurgien-dentiste.
    #: Le compte notionnel les porte comme une part patronale ; le scénario 1
    #: en tire les points d'ajustement, que le texte compte sur la cotisation
    #: totale. 0 : l'assuré paie tout.
    part_assurance_maladie_forfait: float = 0.0
    part_assurance_maladie_taux: float = 0.0
    #: POINTS D'AJUSTEMENT AU PLAFOND : ceux qu'ouvre la cotisation
    #: d'ajustement appelée sur cinq plafonds, « au prorata de la cotisation
    #: acquittée » en deçà — le chirurgien-dentiste, un point de 2008 à 2017,
    #: 1,47 en 2018, 1,93 depuis 2019 (décret n° 2007-458, art. 2). ``None`` :
    #: aucun, ou ceux de ``points_ajustement_par_forfait``.
    points_ajustement_au_plafond: float | None = None
    #: L'ANNÉE DE REVENU de la cotisation, quand ce n'est pas celle de
    #: l'exercice, statut par statut : ``(("artisan", 2),)``, l'avant-dernière
    #: — l'artisan au RCO jusqu'aux cotisations de 2008 (décret n° 78-351,
    #: article 3 ; D. 635-4 ; D. 635-2). Vide : le revenu de l'année. Voir
    #: ``acquerir``.
    assiette_annee_de_revenu: tuple[tuple[str, int], ...] = ()
    #: LE FORFAIT DU DÉBUT D'EXERCICE, statut par statut : les diviseurs du
    #: plafond de l'année, ``(("artisan", (3, 2)),)`` — l'artisan au RCO de
    #: 1979 à 2008, « au tiers du plafond », puis « à la moitié dudit
    #: plafond » (décret n° 78-351, article 3, II ; D. 635-4 ; D. 635-7) ;
    #: de 2009 à 2011, régularisé, il n'est plus qu'un acompte. Vide : aucun
    #: forfait. Voir ``acquerir``.
    assiette_de_debut: tuple[tuple[str, tuple[int, ...]], ...] = ()
    #: LE FORFAIT DU DÉBUT D'ACTIVITÉ EN BASES MENSUELLES, statut par statut :
    #: les multiples de la base mensuelle de calcul des prestations familiales
    #: au 1er octobre de l'année précédente, ``(("commercant", (18, 27)),)``
    #: — le commerçant au NRCO de 2004 à 2008, sur « les revenus forfaitaires
    #: mentionnés au sixième alinéa de l'article L. 131-6 » (D. 635-10), dont
    #: la caisse fait forfait le plafond (circulaire RSI n° 2007/013, § 2.2) ;
    #: R. 242-16, règle des allocations familiales reprise pour la base par
    #: D. 633-6, pose les mêmes multiples. Vide : aucun forfait. Voir
    #: ``acquerir``.
    assiette_de_debut_en_bases_mensuelles: tuple[tuple[str, tuple[int, ...]], ...] = ()
    #: LE FORFAIT GRADUÉ SELON L'ANCIENNETÉ, en euros de
    #: `cotisation_forfaitaire_annee` : la première valeur l'année de
    #: l'inscription, la suivante l'année d'après, la dernière au-delà et dès
    #: soixante-cinq ans — la CNBF, « graduée suivant l'âge lors de la
    #: prestation de serment et l'ancienneté » (L. 723-5 ; L. 652-7). Vide :
    #: `cotisation_forfaitaire_euros` chaque année. Voir ``compte``.
    cotisation_forfaitaire_par_annee_d_exercice: tuple[float, ...] = ()
    #: LE FORFAIT PAR ÂGE D'INSCRIPTION ET PAR ANNÉE D'EXERCICE, en euros de la
    #: même année : par âge d'inscription atteint, les paliers
    #: ``(première année d'exercice, euros)`` — la CNBF en 1978 (Sénat, rapport
    #: n° 38, tableau n° 2). Vide : aucun.
    cotisation_forfaitaire_par_age_d_inscription: tuple[
        tuple[int, tuple[tuple[int, float], ...]], ...] = ()
    #: Le second barème lu, ``(annee, par année d'exercice)``, que chacun de ces
    #: montants REJOINT, comme ``pension_forfaitaire_rejoint`` : la CNBF de 1979
    #: à 2011. ``None`` : les prix.
    cotisation_forfaitaire_rejoint: tuple[int, tuple[float, ...]] | None = None
    #: LA PART DU FORFAIT REMISE l'année d'un accouchement : un quart à la
    #: CNBF depuis 2002 (L. 723-5-1 ; L. 652-8). Zéro : aucune.
    reduction_du_forfait_a_l_accouchement: float = 0.0
    #: LE FORFAIT DÛ ENTIER l'année de l'inscription ou de la cessation, et
    #: non au prorata des mois : la CNBF avant 2023, que R. 652-19 proratise
    #: depuis. Faux : au prorata, comme le revenu.
    forfait_entier_l_annee_partielle: bool = False
    #: L'ANNÉE DE CESSATION DUE ENTIÈRE, statut par statut : le premier jour
    #: d'une cessation que la règle couvre, ``(("agent_general_assurance",
    #: "2011-07-01"),)`` — la CAVAMAC, « due intégralement jusqu'au
    #: 31 décembre de l'année de cessation » (statuts de 2011, article 6).
    #: Vide : au prorata des mois. Voir ``acquerir``.
    cotisation_entiere_l_annee_de_cessation: tuple[tuple[str, str], ...] = ()
    #: LA PREMIÈRE ET LA DERNIÈRE ANNÉE AU TRIMESTRE CIVIL, et non au mois : la
    #: CARPV, « due à compter du premier jour du trimestre civil suivant son
    #: début d'activité » et « proratisée au nombre de trimestres » (statuts,
    #: article 44). Faux : au prorata des mois. Voir ``acquerir``.
    prorata_au_trimestre_civil: bool = False
    #: LE JOUR OÙ LE RÉGIME DEVIENT OBLIGATOIRE, « AAAA-MM-JJ », quand il tombe
    #: en cours d'année : cette année-là ne cotise, et n'ouvre de points, que
    #: pour les mois d'exercice qui le suivent — l'ASV des médecins, « à compter
    #: du 1er juillet 1972 ». ``None`` : l'année entière. Voir ``acquerir``.
    obligatoire_depuis: str | None = None
    #: LES PREMIERS TRIMESTRES CIVILS D'EXERCICE DISPENSÉS, ni cotisation ni
    #: points : leur nombre, les années où prend effet l'affiliation de ceux qui en
    #: bénéficient, et l'âge qu'ils n'ont pas ce jour-là, ``(4, 1997, 2006, 30)`` —
    #: la CARPV, « Les vétérinaires qui avaient été dispensés de cotisations pour
    #: les quatre premiers trimestres de leur activité libérale lors de leur
    #: inscription à la caisse entre 1997 et 2005 » (statuts captés en 2013, article
    #: 8 bis) ; la Cipav jusqu'en 2006 et la CAVEC jusqu'en 2007, « 4 premiers
    #: trimestres d'exercice, avant 30 ans » (Conseil d'orientation des retraites, 8
    #: avril 2009, document n° 11, annexe 3). ``None`` : aucun. Voir ``acquerir``.
    premiers_trimestres_dispenses: tuple[int, int, int, int] | None = None
    #: LA COTISATION APPELÉE L'ANNÉE SUIVANTE : le revenu de l'année est celui
    #: qu'appelle l'exercice d'après, à son plafond, à sa classe et à son prix
    #: du point, sans que les mois d'activité réduisent ses bornes — le RAAP
    #: (décret n° 62-420, article 2) et le RACL (décret n° 61-1304, article 3).
    #: Faux : l'exercice du revenu. Voir ``acquerir``, ``exerciceDAppel``.
    cotisation_appelee_l_annee_suivante: bool = False
    #: L'ARRONDI DES POINTS DE L'ANNÉE, au plus proche : 1, l'unité ; 100, le
    #: centième — les trois régimes de l'IRCEC. ``None`` : celui que la table
    #: du moteur dit, ou aucun. Voir ``acquerir``.
    arrondi_des_points_de_l_annee: int | None = None
    #: LES BORNES EN POINTS d'une cotisation annuelle, (minimum, maximum) :
    #: ``(20, 2750)`` au RACL, ``(0, 10000)`` au RACD. Sous le minimum, rien
    #: n'est dû ; au maximum, la cotisation ne croît plus. ``None`` : aucune.
    #: Voir ``acquerir``, ``bornesDesPoints``.
    bornes_en_points: tuple[int, int] | None = None
    #: LE MAXIMUM DE POINTS DE LA CARRIÈRE, que la pension ne dépasse pas :
    #: 120 000 au RACD, 90 000 avant 2014, 55 000 au RACL (règlements, articles
    #: 19 et 20). ``None`` : aucun. Voir ``acquerir``.
    points_maximum_de_la_carriere: int | None = None
    #: LES DROITS AU SEUL TAUX DE CALCUL, sur le chemin des cotisations portées
    #: au rendement : la part de la cotisation versée que ``taux_calcul_points``
    #: dit génératrice, la fraction du taux d'appel au-delà de 100 % n'ouvrant
    #: « pas de droit supplémentaire » — la CAVAMAC (décret n° 92-1372) — ; ou
    #: les droits d'un taux plus haut que le sien, ceux de la section C pour le
    #: régime des notaires d'Alsace-Moselle. Faux : toute la cotisation versée.
    #: Voir ``acquerir``.
    droits_au_taux_de_calcul: bool = False
    #: LE JOUR, « AAAA-MM-JJ », à partir duquel une pension qui prend effet
    #: compte l'année à la cotisation versée, et non plus à
    #: ``taux_calcul_points`` : le régime des notaires d'Alsace-Moselle, qui
    #: servait la pension de la section C jusqu'au règlement en vigueur le 18
    #: juillet 2026. ``None`` : le taux de calcul vaut toujours.
    taux_calcul_points_jusqu_au: str | None = None
    #: L'AUTRE TAUX DE CALCUL DES PENSIONS D'AVANT UN JOUR, (jour, taux) : à la
    #: complémentaire des avocats, 1,5 % en première tranche, que le décret
    #: n° 85-1374 a porté à 3 % le 1er janvier 1986 en doublant les points
    #: acquis depuis 1979. ``None`` : le même taux pour toutes.
    taux_calcul_points_avant: tuple[str, float] | None = None
    #: LA DISPENSE DE DROIT DU DÉBUT D'EXERCICE, sans points : le nombre
    #: d'années dispensées, l'âge que l'affilié ne doit pas avoir atteint
    #: quand l'exercice débute, la première année de cotisation que la fiche
    #: dispense, la part dispensée, ``(2, 40.0, 2027, None)`` — la CARMF depuis
    #: le 1er juillet 2026 (décret n° 49-579, articles 4, I, et 4-1, II). Sans
    #: condition d'âge et pour la seule part proportionnelle, ``(2, None, 2012,
    #: "proportionnelle")`` — la CARCDSF (statuts de 2011, article 11 ; décret
    #: n° 50-28, article 3-1). Les deux derniers termes : l'année se compte du
    #: trimestre civil où l'affiliation prend effet, ``(1, None, 2009, None, True,
    #: None)`` — la Cipav de 2009 à 2018 (guides de la caisse ; statuts, article
    #: 1.4) ; un revenu au plafond de la Sécurité sociale fait tomber la dispense,
    #: ``(1, None, 2019, None, None, True)`` — la Cipav de 2019 (guide, page 45).
    #: ``None`` : aucune dispense. Voir ``acquerir.dispense_de_debut``.
    dispense_de_debut: tuple[
        int, float | None, int, str | None, bool | None, bool | None] | None = None
    #: L'EXEMPTION DE DROIT PASSÉ UN ÂGE, sans points : l'âge, et la première
    #: année de cotisation que la fiche exempte, ``(75, 2027)`` — la CARMF
    #: depuis le 1er juillet 2026 (décret n° 49-579, articles 4, II, et 4-1,
    #: II) : les années civiles d'après celle de l'anniversaire. ``None`` :
    #: aucune exemption. Voir ``acquerir.exemption_passe_l_age``.
    exemption_passe_l_age: tuple[int, int] | None = None
    #: LE SEUIL D'AFFILIATION, en heures de SMIC horaire du 1er janvier de
    #: l'année du revenu : sous lui, ni cotisation ni points — le RAAP depuis
    #: les revenus de 2016, ``900.0`` (décret n° 62-420, article 2, I).
    #: ``None`` : aucun seuil. Voir ``sousLeSeuilDAffiliation``,
    #: moteur/js/droit/acquerir.js.
    seuil_d_affiliation_smic: float | None = None
    #: L'AFFILIATION À PARTIR D'UN ÂGE : rien avant l'année de cet
    #: anniversaire, les mois depuis le sien dans son année — l'UNIRS, « au plus
    #: tôt à partir du 21e anniversaire » (CEE 1967, p. 50), ``21.0``. ``None`` :
    #: dès le premier jour. Voir ``partAffiliee``, moteur/js/droit/acquerir.js.
    affiliation_des_l_age: float | None = None
    #: L'AFFILIATION JUSQU'À UN ÂGE : l'âge que l'affilié a « au plus » —
    #: 65, l'Arrco de 1962 à 1973 (annexe I, art. 4) : rien depuis le 65e
    #: anniversaire. Voir ``partAffiliee``, moteur/js/droit/acquerir.js.
    affiliation_age_au_plus: float | None = None

    def prise_en_charge(self, forfait: float, proportionnelle: float) -> float:
        """Ce que l'assurance maladie verse en plus de ce que paie le
        professionnel, son forfait et sa cotisation proportionnelle donnés."""
        return (forfait * _complement(self.part_assurance_maladie_forfait)
                + proportionnelle * _complement(self.part_assurance_maladie_taux))

    def taux_du_cotisant(self, sans_employeur: bool) -> tuple[float, float]:
        """Les taux plafonné et déplafonné que verse le cotisant : les taux
        propres d'un non-salarié quand la période en porte, ceux de la période
        sinon."""
        plafonne, deplafonne = self.taux_cotisation_retraite, self.taux_cotisation_deplafonnee
        if sans_employeur:
            if self.taux_cotisation_non_salarie is not None:
                plafonne = self.taux_cotisation_non_salarie
            if self.taux_cotisation_deplafonnee_non_salarie is not None:
                deplafonne = self.taux_cotisation_deplafonnee_non_salarie
        return plafonne, deplafonne

    @property
    def taux_cotisation_salarie(self) -> float:
        """Part du taux que l'assuré supporte lui-même."""
        return self.taux_cotisation_retraite * self.part_salariale

    def points_garantis(self, part: float, quotite: float) -> float | None:
        """Les points que la garantie minimale assure à une ligne de l'année,
        ou ``None`` si le régime n'en donne pas.

        Les points de la fiche sont ceux d'une année entière à temps plein, au
        taux contractuel de 16 % : la cotisation forfaitaire qui les achète
        « est proratisée » en cas de temps partiel, et selon la durée de
        présence en cas d'embauche ou de départ en cours d'année (Audiens
        Retraite Agirc, fiche « La GMP », 2018). Le scénario 1 et le compte
        notionnel les lisent tous deux par ``ValeursPoint.garantie``, qui leur
        préfère le forfait publié et les ramène au taux de la période.
        """
        if self.points_minimum_annuels is None:
            return None
        return self.points_minimum_annuels * part * quotite

    def part_du_revenu(self, revenu: float, part_primes: float,
                       part_soumise: float = 0.0) -> float:
        """Part de la rémunération que ce régime prend en compte.

        Un fonctionnaire cotise à la pension civile sur son seul traitement
        indiciaire, au RAFP sur ses seules primes, et les primes n'y entrent
        que jusqu'à ``plafond_primes_traitement`` du traitement. Les autres
        régimes prennent la rémunération entière. Le scénario 1 et le compte
        notionnel découpent tous deux par ici, pour ne pas diverger.

        ``part_soumise`` : la part de la rémunération qu'est la prime soumise
        à retenue d'un policier, d'un aide-soignant ou d'un sapeur-pompier
        (:meth:`~retraite_notionnelle.donnees.primes.PrimesSoumises.parts`).
        Elle est dans l'assiette de la pension civile, avec le traitement, et
        hors de celle du RAFP, qui plafonne les primes à 20 % du « traitement
        indiciaire brut total perçu au cours de l'année » (décret
        n° 2004-569, article 2) : du traitement seul.
        """
        if self.assiette == "primes_uniquement":
            primes = revenu * part_primes
            if self.plafond_primes_traitement is None:
                return primes
            return min(primes, self.plafond_primes_traitement
                       * revenu * (1.0 - part_primes - part_soumise))
        if self.assiette == "hors_primes":
            return revenu * (1.0 - part_primes)
        return revenu

    def bornes_assiette_en_pass(self) -> tuple[float, float | None]:
        return self.bornes_en_plafonds or BORNES_ASSIETTE.get(self.assiette, (0.0, None))

    def bornes_de_l_annee(self, annee: int) -> tuple[float | None, float | None]:
        """Les bornes en euros que la fiche fixe pour ``annee`` seule, ou
        ``None`` : celles de ``borne_basse_par_annee`` et
        ``borne_haute_par_annee``, que la fiche de paie lit aussi."""
        return (dict(self.borne_basse_par_annee).get(annee),
                dict(self.borne_haute_par_annee).get(annee))

    def bornes_en_euros(self, annee: int) -> tuple[float | None, float | None]:
        """Les bornes en euros qui priment, l'année ``annee``, sur celles en
        plafonds, ``None`` pour une borne qui reste en plafonds : les tranches
        que la caisse fixe en euros et n'indexe pas (``borne_basse_euros``,
        ``borne_haute_euros`` : la CNBF, la CARPIMKO), sinon celles de
        l'année seule (:meth:`bornes_de_l_annee` : le plafond propre du RCI).
        Ce sont celles de ``bornesAssietteEnEuros`` (``moteur/js/regimes.js``),
        que la fiche de paie donne à ses segments : une tranche fixée en euros sans borne
        haute est sans limite, quoi que dise son assiette en plafonds."""
        if (self.borne_basse_euros is not None
                or self.borne_haute_euros is not None):
            return (self.borne_basse_euros or 0.0,
                    math.inf if self.borne_haute_euros is None else self.borne_haute_euros)
        return self.bornes_de_l_annee(annee)


@dataclass
class Regime:
    code: str
    nom: str
    famille: str
    #: Base, complémentaire, intégré ou additionnel : voir :data:`ETAGES`.
    etage: str
    source_id: str
    fiabilite: Fiabilite
    creation: int
    fermeture: int | None
    extinction: int | None
    succede_a: tuple[str, ...]
    integre_dans: str | None
    population: str
    hors_repartition: bool
    #: Les quatre blocs du fichier de régime (note de décision 0009,
    #: amendement du 22 novembre 2026), chaque ligne lue champ par champ
    #: (:func:`_lire_ligne`) : la structure, la liquidation et le servi au
    #: jour, ``du`` et ``au`` en AAAA-MM-JJ, ``[du, au)`` ; la cotisation à
    #: l'année, ``du`` et ``au`` des années incluses, deux lignes de la même
    #: année étant deux tranches. ``moteur/js/regimes.js`` les lit du paquet.
    structure: tuple[dict, ...] = ()
    liquidation: tuple[dict, ...] = ()
    cotisation: tuple[dict, ...] = ()
    servi: tuple[dict, ...] = ()
    #: Les régimes qui comptent ses trimestres à leur propre durée, celle qui
    #: proratise leur pension : le régime général et celui des salariés
    #: agricoles, pour les assurances sociales de 1930 à 1944 (R. 351-9).
    duree_reprise_par: tuple[str, ...] = ()
    #: L'année où un régime ``hors_repartition`` passe en répartition : les
    #: assurances sociales de 1930, en 1941. ``None`` : jamais.
    repartition_depuis: int | None = None

    def provisionne(self, annee: int) -> bool:
        """Si ce que le régime prélève cette année-là est placé, et non versé
        aux pensions de l'année : le compte notionnel ne le reçoit pas."""
        return self.hors_repartition and (
            self.repartition_depuis is None or annee < self.repartition_depuis)

    # -- Les lectures à la date et à l'année -----------------------------------
    #
    # Note de décision 0009, amendement du 22 novembre 2026 ; ``Regime`` de
    # ``moteur/js/regimes.js``, dont ``a_la_date`` et ``de_l_annee`` sont les
    # jumeaux.

    @cached_property
    def _assembles(self) -> dict[tuple, PeriodeRegime]:
        return {}

    def _assembler(self, liquidation, structure, servi, cotisation) -> PeriodeRegime:
        """Les paramètres d'une ligne de liquidation, de la structure, d'une
        ligne servie et d'une ligne de cotisation, dont ``debut`` et ``fin``
        sont les années de la ligne de cotisation. Une même combinaison rend le
        même objet. Le moteur assemble sans la ligne qui manque, et ses champs
        y manquent ; des paramètres Python les portent tous : sans l'une des
        quatre lignes, le chargeur refuse."""
        for bloc, ligne in (("liquidation", liquidation), ("structure", structure),
                            ("servi", servi), ("cotisation", cotisation)):
            if ligne is None:
                raise ValueError(f"{self.code} : aucune ligne de {bloc} à assembler")
        rangs = tuple(None if ligne is None else next(
            rang for rang, l in enumerate(lignes) if l is ligne)
            for ligne, lignes in ((liquidation, self.liquidation),
                                  (structure, self.structure), (servi, self.servi),
                                  (cotisation, self.cotisation)))
        assemble = self._assembles.get(rangs)
        if assemble is None:
            champs = {}
            for ligne in (liquidation, structure, servi, cotisation):
                champs.update({c: v for c, v in ligne.items() if c not in ("du", "au")})
            assemble = PeriodeRegime(regime=self.code, debut=cotisation["du"],
                                     fin=cotisation["au"], **champs)
            self._assembles[rangs] = assemble
        return assemble

    def rangs(self, parametres: PeriodeRegime) -> tuple[int | None, ...]:
        """Les rangs, dans leurs blocs, des quatre lignes dont ces paramètres
        sont faits — liquidation, structure, servi, cotisation —, ``None`` pour
        une ligne absente : par eux, le pont les désigne au portage, dont les
        blocs ont les mêmes lignes. Des paramètres assemblés
        (:meth:`a_la_date`, :meth:`de_l_annee`) donnent ceux de leurs lignes."""
        for rangs, assemble in self._assembles.items():
            if assemble is parametres:
                return rangs
        raise ValueError(f"{self.code} : paramètres qui ne sont pas de ce régime")

    def par_rangs(self, rangs) -> PeriodeRegime:
        """Les paramètres assemblés des lignes de ces rangs (:meth:`rangs`)."""
        liquidation, structure, servi, cotisation = (
            None if rang is None else lignes[rang] for rang, lignes in zip(rangs, (
                self.liquidation, self.structure, self.servi, self.cotisation)))
        return self._assembler(liquidation, structure, servi, cotisation)

    def a_la_date(self, jour: str) -> PeriodeRegime | None:
        """Les paramètres qui liquident une pension prenant effet ce jour
        (AAAA-MM-JJ) : la ligne de liquidation, la structure et la ligne servie
        en vigueur ce jour-là, et la première tranche de la cotisation de son
        année. ``None`` quand aucune ligne de liquidation ne le couvre."""
        liquidation = en_vigueur_au_jour(self.liquidation, jour)
        if liquidation is None:
            return None
        tranches = tranches_de_l_annee(self.cotisation, int(jour[:4]))
        return self._assembler(liquidation, en_vigueur_au_jour(self.structure, jour),
                               en_vigueur_au_jour(self.servi, jour),
                               tranches[0] if tranches else None)

    def de_l_annee(self, annee: int, jour: str | None = None) -> tuple[PeriodeRegime, ...]:
        """Les paramètres d'une année d'acquisition, un par tranche, dans
        l'ordre : chaque ligne de cotisation qui couvre l'année, avec la
        liquidation, la structure et la ligne servie en vigueur au jour
        ``jour`` (AAAA-MM-JJ, le 1er janvier de l'année par défaut)."""
        jour = f"{annee:04d}-01-01" if jour is None else jour
        liquidation = en_vigueur_au_jour(self.liquidation, jour)
        structure = en_vigueur_au_jour(self.structure, jour)
        servi = en_vigueur_au_jour(self.servi, jour)
        return tuple(self._assembler(liquidation, structure, servi, cotisation)
                     for cotisation in tranches_de_l_annee(self.cotisation, annee))

    def ouvert(self, annee: int) -> bool:
        """Le régime accepte-t-il de nouveaux affiliés cette année-là ?"""
        if annee < self.creation:
            return False
        if self.fermeture is not None and annee >= self.fermeture:
            return False
        return True

    def vivant(self, annee: int) -> bool:
        """Le régime sert-il encore des droits cette année-là ?"""
        if annee < self.creation:
            return False
        return self.extinction is None or annee < self.extinction


@dataclass(frozen=True)
class ContributionEmployeur:
    """Ce que l'employeur public a versé, une année, pour un régime."""

    taux: float
    #: ``appelee`` — taux fixé par décret ou par arrêté, effectivement prélevé.
    #: ``implicite`` — taux reconstitué a posteriori, l'État n'appelant aucune
    #: cotisation avant 2006.
    nature: str
    fiabilite: Fiabilite
    #: Vrai si la valeur prolonge la dernière année connue au-delà de la série.
    projetee: bool = False
    #: Vrai si c'est le taux que l'État verse pour ses MILITAIRES, et non celui
    #: de ses civils : le 1° de l'article L. 61 du code des pensions en fixe deux.
    militaire: bool = False


class ContributionsEmployeurPubliques:
    """Contribution employeur des régimes publics, année par année.

    Les fiches de régime ne portent, pour la fonction publique et les régimes
    spéciaux, que la retenue de l'agent. Cette table porte l'autre moitié, pour
    les trois régimes dont elle est publiée : l'État (reconstituée de 1995 à
    2005, appelée depuis 2006), la CNRACL (appelée depuis 1948) et la SNCF
    (T1 + T2, de 2007 à 2018).

    Deux bornes, traitées différemment, et c'est délibéré :

    * **avant** la première année d'un régime, la table ne rend rien. Il n'y a
      rien à extrapoler : l'État ne versait aucune cotisation en 1960, et lui en
      prêter une inventerait la donnée que tout ce fichier existe pour éviter.
      L'appelant estime alors la part patronale par l'effort d'un salarié du
      privé de la même année, et le résultat le dit.
    * **après** la dernière année connue, le dernier taux est prolongé, comme
      toute projection du modèle et avec la même conséquence : la fiabilité
      retombe à ``estimee``. Sans cela, une carrière qui se poursuit jusqu'en
      2060 basculerait au milieu sur une autre convention de calcul.

    L'État a DEUX taux, un pour ses civils et un pour ses militaires — 82,28 %
    et 126,07 % en 2026. Le second est dans un fichier à part,
    ``contribution_employeur_militaires.csv``, parce que ce n'est pas un régime
    de plus ; ``taux(..., militaire=True)`` le sert à partir de 2006, première
    année où l'État a versé une contribution. Avant, il n'y a qu'un taux
    implicite pour tout l'État, et le militaire le reçoit comme le civil.
    """

    #: Le régime dont les militaires ont leur propre taux.
    REGIME_DES_MILITAIRES = "fonction_publique_etat"

    def __init__(self, racine: Path) -> None:
        self._table: dict[str, dict[int, ContributionEmployeur]] = {}
        self._militaires: dict[int, ContributionEmployeur] = {}
        dossier = racine / "reference" / "legislation"
        chemin = dossier / "contribution_employeur_public.csv"
        if chemin.exists():
            with chemin.open(encoding="utf-8") as flux:
                lignes = (l for l in flux if not l.lstrip().startswith("#"))
                for ligne in csv.DictReader(lignes):
                    self._table.setdefault(ligne["regime"], {})[int(ligne["annee"])] = (
                        ContributionEmployeur(
                            taux=float(ligne["taux"]),
                            nature=ligne["nature"],
                            fiabilite=Fiabilite.depuis_texte(ligne["fiabilite"]),
                        )
                    )
        chemin = dossier / "contribution_employeur_militaires.csv"
        if chemin.exists():
            with chemin.open(encoding="utf-8") as flux:
                lignes = (l for l in flux if not l.lstrip().startswith("#"))
                for ligne in csv.DictReader(lignes):
                    self._militaires[int(ligne["annee"])] = ContributionEmployeur(
                        taux=float(ligne["taux"]),
                        nature=ligne.get("nature") or "appelee",
                        fiabilite=Fiabilite.depuis_texte(ligne["fiabilite"]),
                        militaire=True,
                    )

    def __bool__(self) -> bool:
        return bool(self._table)

    @property
    def regimes(self) -> tuple[str, ...]:
        return tuple(sorted(self._table))

    def couverture(self, regime: str) -> tuple[int, int] | None:
        """Première et dernière année publiées, ``None`` si le régime est absent."""
        annees = self._table.get(regime)
        return (min(annees), max(annees)) if annees else None

    def couverture_militaires(self) -> tuple[int, int] | None:
        """Première et dernière année du taux propre aux militaires."""
        annees = self._militaires
        return (min(annees), max(annees)) if annees else None

    def taux(self, regime: str, annee: int,
             militaire: bool = False) -> ContributionEmployeur | None:
        """Contribution employeur du régime cette année-là, ``None`` si inconnue.

        ``militaire`` : l'agent est un militaire. Pour l'État, et à partir de la
        première année de son taux propre, c'est ce taux qui est rendu ; il
        porte alors ``militaire=True``.
        """
        if (militaire and regime == self.REGIME_DES_MILITAIRES and self._militaires
                and annee >= min(self._militaires)):
            return self._en_vigueur(self._militaires, annee)
        return self._en_vigueur(self._table.get(regime), annee)

    @staticmethod
    def _en_vigueur(annees: dict[int, ContributionEmployeur] | None,
                    annee: int) -> ContributionEmployeur | None:
        if not annees:
            return None
        if annee in annees:
            return annees[annee]
        premiere, derniere = min(annees), max(annees)
        if annee < premiere:
            return None
        if annee > derniere:
            base = annees[derniere]
            return ContributionEmployeur(base.taux, base.nature, Fiabilite.ESTIMEE,
                                         projetee=True, militaire=base.militaire)
        # Trou interne : le taux reste en vigueur jusqu'à sa modification.
        precedente = max(a for a in annees if a < annee)
        return annees[precedente]


@dataclass(frozen=True)
class PosteContributionEtat:
    """Une ligne du tableau de la Cour : un poste, ce qu'il coûte, ce qu'il pèse."""

    population: str
    poste: str
    #: Milliards d'euros de l'année mesurée ; négatif pour une déduction.
    montant: float
    #: En points de l'assiette de la retenue, cotisation de l'agent déduite.
    taux: float


class PartRetraiteSeuleEtat:
    """Ce que paie la contribution de l'État employeur, poste par poste.

    Le taux que l'État verse au compte d'affectation spéciale « Pensions » est
    un taux d'ÉQUILIBRE : il paie toutes les pensions de l'année. La Cour des
    comptes l'a décomposé pour 2025 et n'en rattache à la retraite de l'agent
    lui-même que 44,1 % du traitement pour un civil et 51,2 % pour un
    militaire ; le reste paie l'invalidité avant 62 ans, les majorations pour
    enfants, les départs anticipés et un rapport démographique plus
    défavorable que celui de l'ensemble des régimes.

    Une seule année est mesurée : ``annee``. Deux postes servent, chacun en
    proportion du taux versé cette année-là : ``retraite_stricto_sensu``, ce
    que le compte reçoit sous ``ContributionEtat.RETRAITE_SEULE``, et
    ``avantages_professionnels``, les départs anticipés, que l'État garde en
    entier sur la fiche de paie de la proposition (``remuneration.py``).
    """

    def __init__(self, racine: Path) -> None:
        self.annee: int | None = None
        self.postes: tuple[PosteContributionEtat, ...] = ()
        chemin = (racine / "reference" / "legislation"
                  / "contribution_etat_retraite_seule.csv")
        if not chemin.exists():
            return
        with chemin.open(encoding="utf-8") as flux:
            lignes = list(csv.DictReader(
                l for l in flux if not l.lstrip().startswith("#")))
        annees = {int(ligne["annee"]) for ligne in lignes}
        if len(annees) != 1:
            raise ValueError(f"{chemin.name} : une seule année attendue, {sorted(annees)}")
        self.annee = annees.pop()
        self.postes = tuple(
            PosteContributionEtat(ligne["population"], ligne["poste"],
                                  float(ligne["montant"]), float(ligne["taux"]))
            for ligne in lignes
        )

    def __bool__(self) -> bool:
        return bool(self.postes)

    def taux(self, population: str, poste: str = "retraite_stricto_sensu") -> float:
        """Taux d'un poste l'année mesurée : ``civils`` ou ``militaires``.

        Le taux « retraite seule » par défaut. Un poste que la Cour RETIRE est
        négatif, comme elle l'imprime : les départs anticipés d'un militaire
        valent −0,338.
        """
        for ligne in self.postes:
            if ligne.population == population and ligne.poste == poste:
                return ligne.taux
        raise KeyError((population, poste))


#: Un franc vaut 1/6,55957 euro (règlement (CE) n° 2866/98 du Conseil).
FRANCS_PAR_EURO = 6.55957


def _montants_du_fichier(racine: Path, renvoi: dict | None) -> dict[int, float]:
    """Les montants de la classe de référence lus dans un CSV du dépôt,
    exercice par exercice (``montants_fichier`` : ``fichier``, ``colonne``),
    vide sans renvoi : la section B des notaires les tient avec le prix et la
    valeur de son point (`regimes/cprn_section_b_parametres.csv`)."""
    if not renvoi:
        return {}
    chemin = racine / "reference" / renvoi["fichier"]
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        return {int(l["annee"]): float(l[renvoi["colonne"]])
                for l in csv.DictReader(lignes) if l[renvoi["colonne"]].strip()}


def _indice_des_prix(racine: Path):
    """L'indice des prix à la consommation en niveau, ses variations chaînées."""
    from .chargement import charger_serie_annuelle

    variations = charger_serie_annuelle(
        racine / "reference" / "macro" / "ipc_annuel.csv",
        colonne_valeur="variation", nom="inflation",
    )
    niveaux = {variations.premiere_annee: 1.0}
    for annee in range(variations.premiere_annee + 1, variations.derniere_annee + 1):
        niveaux[annee] = niveaux[annee - 1] * (1 + variations(annee))
    return niveaux.__getitem__


def _au_plus_proche(valeurs: dict, annee: int, indice):
    """La valeur lue de cet exercice, ``haute`` ; sinon la plus proche qui le
    précède, ou la première, ramenée au rapport de l'indice, ``estimee``.

    Une valeur est un nombre ou une liste de nombres (des bornes).
    ``(None, ESTIMEE)`` si rien n'est lu.
    """
    if not valeurs:
        return None, Fiabilite.ESTIMEE
    if annee in valeurs:
        return valeurs[annee], Fiabilite.HAUTE
    anterieures = [a for a in valeurs if a < annee]
    source = max(anterieures) if anterieures else min(valeurs)
    rapport = indice(annee) / indice(source)
    valeur = valeurs[source]
    if isinstance(valeur, list):
        return [v * rapport for v in valeur], Fiabilite.ESTIMEE
    return valeur * rapport, Fiabilite.ESTIMEE


@dataclass(frozen=True)
class ClasseCotisation:
    """Un palier : jusqu'à ce revenu, ce montant."""

    #: Borne haute du palier, incluse. ``None`` pour le dernier, qui n'en a pas.
    revenu_maximum: float | None
    #: Montant dû, en euros de l'année de la grille.
    cotisation: float
    fiabilite: Fiabilite
    #: Les points que la classe ouvre, quand le texte les écrit et que le
    #: régime les sert tels quels, sans les acheter au prix du point : la
    #: section B des notaires, la CARPV jusqu'en 2000, dont le prix du point
    #: n'est pas publié (``points_de_la_classe``). ``None`` ailleurs.
    points: float | None = None


class ClassesCotisation:
    """Cotisations par CLASSES, pour les régimes qui prélèvent un montant.

    Une fiche sait porter un taux et un forfait. Plusieurs complémentaires
    libéraux ne prélèvent ni l'un ni l'autre : ils rangent l'assuré dans une
    classe selon son revenu, et chaque classe a son montant. C'est une fonction
    en escalier, et c'était la seule forme que le catalogue ne savait pas
    exprimer.

    La classe est SUBIE, pas choisie, et c'est ce qui la rend modélisable : la
    fiche pratique 2022 de la Cipav écrit du complémentaire que « son montant
    est DÉTERMINÉ selon ce tableau », quand elle écrit de l'invalidité-décès,
    juste à côté, que l'assuré « a la possibilité de CHOISIR sa classe ». Seule
    la première forme entre ici.

    ANNÉES SANS GRILLE PUBLIÉE : c'est la grille la plus récente qui précède
    l'exercice qui s'applique, bornes et montants ramenés par l'appelant au
    rapport des plafonds de la Sécurité sociale des deux années, parce que les
    grilles sont écrites en plafonds. Un exercice antérieur à toute grille
    connue prend la plus ancienne, ramenée de la même façon.
    """

    def __init__(self, racine: Path) -> None:
        self._table: dict[str, dict[int, list[ClasseCotisation]]] = {}
        self._regles: dict[str, dict[str, list[dict]]] = {}
        chemin = racine / "reference" / "regimes" / "classes_cotisation.csv"
        if not chemin.exists():
            return
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            for ligne in csv.DictReader(lignes):
                borne = ligne["revenu_maximum"].strip()
                self._table.setdefault(ligne["regime"], {}).setdefault(
                    int(ligne["annee"]), []
                ).append(ClasseCotisation(
                    revenu_maximum=float(borne) if borne else None,
                    cotisation=float(ligne["cotisation"]),
                    fiabilite=Fiabilite.depuis_texte(ligne["fiabilite"]),
                ))
        for grilles in self._table.values():
            for classes in grilles.values():
                # Les paliers sans borne ferment la grille : ils passent en fin.
                classes.sort(key=lambda c: (c.revenu_maximum is None,
                                            c.revenu_maximum or 0.0))
        self._deplier_epoques(racine)

    def _decalage_du_revenu(self, regime: str, annee: int) -> int:
        """De combien d'années le revenu qui range l'assuré précède l'exercice."""
        return next((int(r["decalage"])
                     for r in self._regles.get(regime, {}).get("annee_de_revenu", [])
                     if int(r["debut"]) <= annee
                     and (r["fin"] is None or annee <= int(r["fin"]))), 0)

    def _deplier_epoques(self, racine: Path) -> None:
        """Une grille par exercice, tirée des textes de chaque époque.

        `classes_cotisation_epoques.yaml` porte les classes de l'article 2,
        rédaction par rédaction, le montant de la classe de référence que fixe
        le décret annuel, et les bornes que la caisse publie ; son en-tête dit
        les conventions, que voici. Un exercice sans montant lu prend le
        montant lu le plus proche qui le précède, ou le premier, ramené au
        rapport des plafonds, ou des prix sous `ramene_aux_prix` (la CARPV, dont
        l'acte les suivait) ; de même des bornes, qu'une époque de moins de
        classes prend rang pour rang, et qui suivent, sous
        `bornes_au_plafond_du_revenu`, le plafond de l'année du revenu qu'elles
        rangent. Une époque qui a un `taux_appel` (la
        CARPV de 1997 à 2015) multiplie chaque année le montant par le taux
        que le décret de l'exercice fixe, le montant lu étant d'abord ramené
        à un appel de 100 % par le `taux_appel` qu'il porte. Une époque peut
        écrire les points que chacune de ses classes ouvre
        (`points_de_la_classe`), et n'avoir pas de bornes (`sans_bornes`) :
        la CARPV d'avant 1997, dont la classe suit l'âge. Une grille
        entière publiée, lue dans le CSV, l'emporte.
        """
        chemin = racine / "reference" / "regimes" / "classes_cotisation_epoques.yaml"
        if not chemin.exists():
            return
        from .chargement import charger_serie_annuelle

        plafond = charger_serie_annuelle(
            racine / "reference" / "macro" / "plafond_securite_sociale.csv",
            colonne_valeur="pass_eur", nom="pass",
        )
        contenu = charger_yaml(chemin)
        self._regles = {
            regime: {cle: [dict(r) for r in (regles.get(cle) or [])]
                     for cle in ("annee_de_revenu", "classe_de_debut", "majoration",
                                 "classe_selon_l_age")}
            for regime, regles in (contenu.pop("regles", None) or {}).items()
        }
        for regime, spec in contenu.items():
            publiees = self._table.setdefault(regime, {})
            bornes = {int(a): [float(b) for b in v]
                      for a, v in (spec.get("bornes") or {}).items()}
            indice = _indice_des_prix(racine) if spec.get("ramene_aux_prix") else plafond
            indice_des_bornes = (
                (lambda annee, regime=regime:
                 plafond(annee - self._decalage_du_revenu(regime, annee)))
                if spec.get("bornes_au_plafond_du_revenu") else indice)
            reference_points = float(spec.get("points_reference") or 1.0)
            # Les points de chaque classe, servis tels quels (la section B des
            # notaires), et les montants lus dans un fichier à part.
            avec_points = bool(spec.get("points_de_la_classe"))
            montants_lus = _montants_du_fichier(racine, spec.get("montants_fichier"))
            for epoque in spec["epoques"]:
                montants = montants_lus or {
                    int(a): float(m["montant"]) / (
                        FRANCS_PAR_EURO if m.get("monnaie") == "FRF" else 1.0
                    ) / float(m.get("taux_appel", 1.0))
                    for a, m in (epoque.get("montants")
                                 or spec.get("montants") or {}).items()
                }
                taux_appel = {int(a): float(t["taux"])
                              for a, t in (epoque.get("taux_appel") or {}).items()}
                multiples = epoque.get("multiples") or [
                    p / reference_points for p in epoque["points"]
                ]
                points = epoque.get("points_de_la_classe") or (
                    [m * reference_points for m in multiples] if avec_points
                    else [None] * len(multiples))
                for annee in range(int(epoque["debut"]), int(epoque["fin"]) + 1):
                    if annee in publiees:
                        continue
                    unite, fiab_unite = _au_plus_proche(montants, annee, indice)
                    if unite is None:
                        continue
                    if taux_appel:
                        unite *= taux_appel[annee]
                    seuils, fiab_bornes = _au_plus_proche(bornes, annee, indice_des_bornes)
                    if not bornes and spec.get("sans_bornes"):
                        # Une classe qui ne suit pas le revenu n'a pas de
                        # borne à estimer : seul le montant fait la fiabilité.
                        fiab_bornes = Fiabilite.HAUTE
                    fiabilite = min(fiab_unite, fiab_bornes)
                    seuils = ([] if epoque.get("sans_bornes")
                              else list(seuils or [])[: len(multiples) - 1])
                    publiees[annee] = [
                        ClasseCotisation(
                            revenu_maximum=(seuils[rang] if rang < len(seuils)
                                            else None),
                            cotisation=round(unite * multiple, 2),
                            fiabilite=fiabilite,
                            points=points[rang],
                        )
                        for rang, multiple in enumerate(multiples)
                    ]

    def __bool__(self) -> bool:
        return bool(self._table)

    @property
    def regimes(self) -> tuple[str, ...]:
        return tuple(sorted(self._table))

    def annee_grille(self, regime: str, annee: int) -> int | None:
        """Millésime de la grille qui s'applique à cet exercice."""
        grilles = self._table.get(regime)
        if not grilles:
            return None
        anterieures = [a for a in grilles if a <= annee]
        return max(anterieures) if anterieures else min(grilles)

    def grille(self, regime: str, annee: int
               ) -> tuple[ClasseCotisation, ...] | None:
        millesime = self.annee_grille(regime, annee)
        if millesime is None:
            return None
        return tuple(self._table[regime][millesime])

    @staticmethod
    def _regle(regles: list[dict], annee: int) -> dict | None:
        for regle in regles:
            if regle["debut"] <= annee and (regle["fin"] is None
                                            or annee <= regle["fin"]):
                return regle
        return None

    @staticmethod
    def _selon_le_debut(regles: list[dict], premiere: int) -> list[dict]:
        """Les règles qui valent pour l'assuré entré cette année-là :
        ``entres_depuis`` et ``entres_avant`` bornent l'année de sa première
        ligne cotisée (le premier serment du notaire)."""
        return [r for r in regles
                if (r.get("entres_depuis") is None or premiere >= int(r["entres_depuis"]))
                and (r.get("entres_avant") is None or premiere < int(r["entres_avant"]))]

    def majoration(self, regime: str, annee: int, carriere, affiliation: str) -> float:
        """Le coefficient qui majore la cotisation de la classe, 1 sans règle :
        115 % pour le notaire assermenté depuis 2014 (annexe 1 des statuts de
        2013 et de 2017). Il ne touche pas aux points."""
        if not (self._regles.get(regime) or {}).get("majoration"):
            return 1.0
        premiere = min((l.annee for l in carriere.lignes
                        if l.affiliation == affiliation and l.cotise),
                       default=annee)
        return self.majoration_des_entres(regime, annee, premiere)

    def majoration_des_entres(self, regime: str, annee: int, premiere: int) -> float:
        """:meth:`majoration` de l'assuré entré l'année ``premiere`` : la fiche
        de paie, qui n'a pas de carrière, la lit sur l'entrée dans le statut."""
        regles = (self._regles.get(regime) or {}).get("majoration") or []
        regle = self._regle(self._selon_le_debut(regles, premiere), annee)
        return 1.0 if regle is None else float(regle["coefficient"])

    def classe_d_office(self, regime: str, annee: int, premiere: int) -> int | None:
        """Le rang de la classe que la règle impose à l'assuré entré l'année
        ``premiere`` pour toute l'époque (``annees`` nul : la classe d'office
        du notaire qui n'opte pas), ``None`` sinon. La classe des seules
        premières années (la Cipav, la CAVEC) n'en est pas une : la fiche de
        paie, qui n'a pas de carrière, ne la prélève pas."""
        regles = (self._regles.get(regime) or {}).get("classe_de_debut") or []
        debut = self._regle(self._selon_le_debut(regles, premiere), annee)
        if debut is None or debut.get("annees") is not None:
            return None
        return int(debut["rang"])

    def points(self, regime: str, annee: int, revenu: float,
               coefficient: float = 1.0, rang: int | None = None) -> float | None:
        """Les points que la classe de :meth:`cotisation` ouvre, ``None`` si
        la grille n'en écrit pas."""
        classes = self.grille(regime, annee)
        if not classes:
            return None
        if rang is not None:
            return classes[min(rang, len(classes) - 1)].points
        for classe in classes:
            borne = classe.revenu_maximum
            if borne is None or revenu <= borne * coefficient:
                return classe.points
        return classes[-1].points

    def cotisation(self, regime: str, annee: int, revenu: float,
                   coefficient: float = 1.0, rang: int | None = None,
                   ) -> tuple[float, Fiabilite] | None:
        """Montant dû pour ce revenu, ``None`` si le régime n'a pas de grille.

        ``coefficient`` ramène la grille de son millésime à l'exercice demandé :
        il multiplie les bornes ET les montants, faute de quoi l'indexation
        ferait glisser tout le monde d'une classe. ``rang`` impose une classe,
        celle du début d'activité.
        """
        classes = self.grille(regime, annee)
        if not classes:
            return None
        if rang is not None:
            classe = classes[min(rang, len(classes) - 1)]
            return classe.cotisation * coefficient, classe.fiabilite
        for classe in classes:
            borne = classe.revenu_maximum
            if borne is None or revenu <= borne * coefficient:
                return classe.cotisation * coefficient, classe.fiabilite
        dernier = classes[-1]
        return dernier.cotisation * coefficient, dernier.fiabilite


#: Les grilles de classes déjà lues, par la signature de leurs fichiers.
_CLASSES: dict[tuple, ClassesCotisation] = {}


@une_fois_par_instantane
def charger_classes_cotisation(racine: Path) -> ClassesCotisation:
    """Les grilles de classes, gardées sur la signature de leurs fichiers :
    celles que la fiche de paie appelle, comme le compte (``moteur/compte.py``)."""
    signature: list = [str(racine)]
    for chemin in (racine / "reference" / "regimes" / "classes_cotisation.csv",
                   racine / "reference" / "regimes" / "classes_cotisation_epoques.yaml",
                   racine / "reference" / "regimes" / "cprn_section_b_parametres.csv",
                   racine / "reference" / "macro" / "plafond_securite_sociale.csv"):
        if chemin.exists():
            etat = chemin.stat()
            signature.append((chemin.name, etat.st_mtime_ns, etat.st_size))
    cle = tuple(signature)
    if cle not in _CLASSES:
        _CLASSES[cle] = ClassesCotisation(racine)
    return _CLASSES[cle]


@dataclass(frozen=True)
class SalaireForfaitaire:
    categorie: int
    montant: float
    fiabilite: Fiabilite


class SalairesForfaitaires:
    """Grilles de salaires forfaitaires par catégorie, régime par régime.

    Le régime des marins ne cotise ni ne liquide sur le salaire réel mais sur
    un forfait par catégorie de fonction à bord, publié chaque année par
    arrêté ; `salaires_forfaitaires.csv` les porte depuis 2008, lus au
    Journal officiel. Une carrière saisie porte un revenu, pas une fonction :
    :meth:`forfait` range l'assuré dans la catégorie dont le montant est le
    plus proche de son revenu annualisé — convention nommée, la seule qui
    rende la grille applicable à une carrière décrite par un revenu.

    Hors des années publiées, la grille la plus proche est ramenée par le
    salaire moyen de l'économie, et le résultat le dit : fiabilité
    ``estimee``.
    """

    def __init__(self, racine: Path) -> None:
        self._table: dict[str, dict[int, list[SalaireForfaitaire]]] = {}
        chemin = racine / "reference" / "regimes" / "salaires_forfaitaires.csv"
        if not chemin.exists():
            return
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            for ligne in csv.DictReader(lignes):
                self._table.setdefault(ligne["regime"], {}).setdefault(
                    int(ligne["annee"]), []
                ).append(SalaireForfaitaire(
                    categorie=int(ligne["categorie"]),
                    montant=float(ligne["montant_annuel"]),
                    fiabilite=Fiabilite.depuis_texte(ligne["fiabilite"]),
                ))
        for grilles in self._table.values():
            for grille in grilles.values():
                grille.sort(key=lambda c: c.montant)

    def __bool__(self) -> bool:
        return bool(self._table)

    @property
    def regimes(self) -> tuple[str, ...]:
        return tuple(sorted(self._table))

    def annees(self, regime: str) -> tuple[int, ...]:
        return tuple(sorted(self._table.get(regime, {})))

    def forfait(self, regime: str, annee: int, revenu_annuel: float,
                indice_salaire) -> tuple[float, int, Fiabilite] | None:
        """Le forfait de la catégorie la plus proche du revenu, sa catégorie,
        et ce qu'il vaut.

        ``indice_salaire`` est une fonction année -> salaire moyen, qui sert
        à ramener la grille la plus proche aux années qu'aucun arrêté ne
        couvre. À égalité de distance, la catégorie la plus basse.
        """
        grilles = self._table.get(regime)
        if not grilles:
            return None
        if annee in grilles:
            grille, coefficient, hors_grille = grilles[annee], 1.0, False
        else:
            proche = min(grilles, key=lambda a: (abs(a - annee), a))
            grille = grilles[proche]
            coefficient = indice_salaire(annee) / indice_salaire(proche)
            hors_grille = True
        meilleur = min(
            grille,
            key=lambda c: (abs(c.montant * coefficient - revenu_annuel), c.categorie),
        )
        fiabilite = Fiabilite.ESTIMEE if hors_grille else meilleur.fiabilite
        return meilleur.montant * coefficient, meilleur.categorie, fiabilite


class CotisationsDesCultes:
    """Les cotisations vieillesse forfaitaires du régime des cultes, 1979-1997.

    Avant 1998, le régime n'appelait ni un taux ni un forfait du SMIC, mais
    deux montants par assuré non retraité, fixés chaque année par arrêté : la
    cotisation forfaitaire de l'assuré (décret n° 79-607, art. 24 ; R. 721-29
    du code de 1985) et la cotisation de solidarité de sa collectivité
    (art. 25 ; R. 721-30). ``legislation/cultes_cotisations_forfaitaires.csv``
    les porte ; depuis 1998, la fiche du régime reprend la main.
    """

    def __init__(self, racine: Path) -> None:
        self._table: dict[int, tuple[float, float, Fiabilite]] = {}
        chemin = racine / "reference" / "legislation" / "cultes_cotisations_forfaitaires.csv"
        if not chemin.exists():
            return
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            for ligne in csv.DictReader(lignes):
                self._table[int(ligne["annee"])] = (
                    float(ligne["assure"]),
                    float(ligne["solidarite"]),
                    min(Fiabilite.depuis_texte(ligne["fiabilite_assure"]),
                        Fiabilite.depuis_texte(ligne["fiabilite_solidarite"])),
                )

    def montants(self, annee: int) -> tuple[float, float, Fiabilite] | None:
        """La cotisation de l'assuré et celle de sa collectivité pour une
        année entière, en euros, et ce qu'elles valent ; ``None`` hors des
        années qu'un arrêté fixe."""
        return self._table.get(annee)


#: Champ de la période que chaque mesure de `taux_cotisation_annuels.csv`
#: remplace.
_MESURES_TAUX_ANNUELS = {
    "taux_plafonne": "taux_cotisation_retraite",
    "part_salariale": "part_salariale",
    "taux_deplafonne": "taux_cotisation_deplafonnee",
    "part_salariale_deplafonnee": "part_salariale_deplafonnee",
    # Les taux propres des non-salariés au régime général (D. 633-3).
    "taux_plafonne_non_salarie": "taux_cotisation_non_salarie",
    "taux_deplafonne_non_salarie": "taux_cotisation_deplafonnee_non_salarie",
}


def charger_taux_annuels(racine: Path) -> dict[str, dict[int, dict[str, float]]]:
    """``taux_cotisation_annuels.csv`` : régime -> année -> champ -> valeur.

    Absent, le fichier ne change rien : les fiches gardent leurs moyennes.
    """
    chemin = racine / "reference" / "regimes" / "taux_cotisation_annuels.csv"
    if not chemin.exists():
        return {}
    table: dict[str, dict[int, dict[str, float]]] = {}
    with chemin.open(encoding="utf-8") as flux:
        lignes = list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))
    for ligne in lignes:
        champ = _MESURES_TAUX_ANNUELS.get(ligne["mesure"])
        if champ is None:
            raise ValueError(
                f"{chemin.name} : mesure inconnue {ligne['mesure']!r} "
                f"({ligne['regime']}, {ligne['annee']})"
            )
        table.setdefault(ligne["regime"], {}).setdefault(int(ligne["annee"]), {})[
            champ
        ] = float(ligne["valeur"])
    return table


def _morceau(ligne: dict, debut: int, fin: int | None, champs: dict) -> dict:
    """La ligne de cotisation réduite aux années [``debut``, ``fin``], ces
    champs changés."""
    return {**ligne, "du": debut, "au": fin, **champs}


def dater_les_taux(cotisation: tuple[dict, ...],
                   annuels: dict[int, dict[str, float]],
                   ) -> tuple[dict, ...]:
    """Découpe les lignes de cotisation ``plafonnee`` d'un régime selon ses
    taux annuels.

    Une fiche porte un taux par PÉRIODE LÉGISLATIVE — huit périodes de 1945 à
    aujourd'hui pour le régime général, et un taux moyen dans chacune, écrit
    comme tel dans ses notes : « une moyenne de période, à affiner ». Le
    droit a changé ce taux presque chaque année, et c'est lui qui alimente le
    compte notionnel : la moyenne 1972-1982 prêtait à 1972 les 12,9 % de 1979,
    quand il cotisait 8,75 %.

    Chaque ligne dont l'assiette est ``plafonnee`` — celle que la table
    décrit — est donc réécrite année par année : le taux, sa part salariale,
    la cotisation déplafonnée et sa part sont ceux de la table quand elle a
    l'année, ceux de la fiche sinon ; les années consécutives identiques sont
    refondues en une ligne, et la dernière garde la borne de la fiche — une
    ligne ouverte reste ouverte, au dernier taux connu. Le reste de la ligne
    est recopié tel quel, et la liquidation ne change pas.
    """
    if not annuels:
        return cotisation
    derniere_annee = max(annuels)
    resultat: list[dict] = []
    for ligne in cotisation:
        if ligne["assiette"] != "plafonnee" or ligne["perimetre_taux"] == "agent_seul":
            resultat.append(ligne)
            continue
        fin = derniere_annee if ligne["au"] is None else min(ligne["au"], derniere_annee)
        annees = [a for a in range(ligne["du"], fin + 1) if a in annuels]
        if not annees:
            resultat.append(ligne)
            continue
        # Les valeurs de chaque année de la ligne, table puis fiche.
        valeurs = []
        for annee in range(ligne["du"], fin + 1):
            champs = {champ: ligne[champ] for champ in _MESURES_TAUX_ANNUELS.values()}
            champs.update(annuels.get(annee, {}))
            valeurs.append((annee, champs))
        # Refonte des années consécutives identiques.
        tranches: list[tuple[int, int, dict[str, float]]] = []
        for annee, champs in valeurs:
            if tranches and tranches[-1][2] == champs:
                tranches[-1] = (tranches[-1][0], annee, champs)
            else:
                tranches.append((annee, annee, champs))
        for rang, (debut, fin_tranche, champs) in enumerate(tranches):
            derniere = rang == len(tranches) - 1
            resultat.append(_morceau(ligne, debut, ligne["au"] if derniere else fin_tranche,
                                     champs))
    return tuple(resultat)


def _bareme(chemin: Path, colonnes: tuple[str, ...], valeur: str,
            filtre=None) -> dict[tuple[str, ...] | str, dict[int, float]]:
    """Un barème CSV : clé -> année -> valeur, commentaires sautés."""
    table: dict = {}
    if not chemin.exists():
        return table
    with chemin.open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(l for l in flux if not l.lstrip().startswith("#")):
            if filtre is not None and not filtre(ligne):
                continue
            cle = tuple(ligne[c] for c in colonnes) if len(colonnes) > 1 else ligne[colonnes[0]]
            table.setdefault(cle, {})[int(ligne["annee"])] = float(ligne[valeur])
    return table


def charger_taux_moyens(racine: Path) -> dict[tuple[str, str], dict[int, float]]:
    """``taux_moyens_agirc_arrco.csv`` : (régime, assiette) -> année -> taux
    contractuel moyen, hors taux d'appel. Absent, rien ne se redate."""
    return _bareme(racine / "reference" / "regimes" / "taux_moyens_agirc_arrco.csv",
                   ("regime", "assiette"), "taux")


def charger_taux_appel(racine: Path) -> dict[str, dict[int, float]]:
    """Les taux d'appel de ``valeurs_point.csv`` : barème -> année -> taux."""
    return _bareme(racine / "reference" / "regimes" / "valeurs_point.csv",
                   ("regime",), "valeur", lambda ligne: ligne["mesure"] == "taux_appel")


def _en_vigueur(bareme: dict[int, float], annee: int) -> float | None:
    """La dernière valeur écrite à ``annee`` ou avant, ``None`` avant la première."""
    anterieures = [a for a in bareme if a <= annee]
    return bareme[max(anterieures)] if anterieures else None


def dater_les_taux_moyens(code: str, regime: Regime,
                          moyens: dict[tuple[str, str], dict[int, float]],
                          appels: dict[str, dict[int, float]],
                          ) -> tuple[dict, ...]:
    """Les lignes de cotisation de l'Agirc-Arrco au taux MOYEN des entreprises.

    Une fiche porte le taux contractuel MINIMAL de l'accord — 4 % sur la
    tranche 1 de l'Arrco jusqu'en 1995, 8 % sur la tranche B de l'Agirc
    jusqu'en 1993 —, quand les entreprises cotisaient presque toutes au-dessus
    et que leurs salariés acquéraient des points à leur taux. Les cas types du
    COR cotisent au taux moyen ; la page Coût, sous ses conventions
    (``Parametres.conventions_cor``), aussi : chaque ligne dont l'assiette a
    une série dans ``taux_moyens_agirc_arrco.csv`` est réécrite année par
    année, le taux de cotisation devenant le taux moyen multiplié par le taux
    d'appel de l'année, et, depuis 2019, le taux de calcul des points devenant
    le taux moyen lui-même. La cotisation et les points changent ENSEMBLE : le
    compte notionnel prélève ce que la pension a acheté. Une année d'avant la
    série garde la fiche ; les années identiques se refondent, et la dernière
    garde la borne de la fiche, comme :func:`dater_les_taux`.
    """
    resultat: list[dict] = []
    for ligne in regime.cotisation:
        serie = moyens.get((code, ligne["assiette"]))
        if not serie:
            resultat.append(ligne)
            continue
        structure = en_vigueur_au_jour(regime.structure, f"{ligne['du']:04d}-01-01")
        appel_du_bareme = appels.get((structure or {}).get("points_de") or code, {})
        fin = max(ligne["du"], max(serie)) if ligne["au"] is None else ligne["au"]
        tranches: list[tuple[int, int, dict[str, float]]] = []
        for annee in range(ligne["du"], fin + 1):
            moyen = _en_vigueur(serie, annee)
            champs: dict[str, float] = {}
            if moyen is not None and ligne["taux_calcul_points"]:
                champs = {"taux_calcul_points": moyen,
                          "taux_cotisation_retraite": moyen * ligne["taux_cotisation_retraite"]
                          / ligne["taux_calcul_points"]}
            elif moyen is not None:
                appel = _en_vigueur(appel_du_bareme, annee)
                champs = {"taux_cotisation_retraite": moyen * (1.0 if appel is None else appel)}
            if tranches and tranches[-1][2] == champs:
                tranches[-1] = (tranches[-1][0], annee, champs)
            else:
                tranches.append((annee, annee, champs))
        for rang, (debut, fin_tranche, champs) in enumerate(tranches):
            derniere = rang == len(tranches) - 1
            resultat.append(_morceau(ligne, debut, ligne["au"] if derniere else fin_tranche,
                                     champs))
    return tuple(resultat)


#: Les fichiers YAML du dossier des régimes qui ne sont pas des régimes : tout
#: autre fichier ``*.yaml`` en est un, hors ceux dont le nom commence par
#: « _ » (le schéma, le référentiel des gestionnaires).
FICHIERS_HORS_REGIMES = ("inventaire.yaml", "pivots.yaml",
                         "classes_cotisation_epoques.yaml")


#: Les champs du bloc ``inventaire`` d'un fichier de régime (``_schema.yaml``).
CHAMPS_DE_L_INVENTAIRE = ("section", "rang", "nom", "gestionnaire",
                          "couverture", "statuts", "textes", "manque", "raison_hors_champ")

#: Les champs du bloc ``caisse`` d'un fichier de régime : la bulle de la page
#: « Les régimes de retraite », que le calcul ne lit pas (action 196, décision du
#: propriétaire du 7 décembre 2026). ``ident`` est l'adresse de la fiche sur la
#: page, ``rang`` sa place, de dix en dix ; ``chiffres``, où lire ses effectifs.
#: Qui elle couvre est la ``population`` du régime ; ses textes, ceux de la ligne
#: d'inventaire qui portent ``fiche``.
CHAMPS_DE_LA_CAISSE = ("ident", "rang", "famille", "raison_de_la_famille",
                       "role", "court", "nom", "gere_par", "reunit",
                       "mode", "droits", "calcul", "argent", "reserves",
                       "cotisants_manquent", "effectifs_manquent", "decide", "fait",
                       "sans_rapport", "simulateur", "statuts_avertis", "exemple",
                       "chiffres", "relue")

#: Ce qu'est une fiche du site qui ne compte pas comme un régime en cours
#: (``caisse.role``, décrit dans ``_schema.yaml``) ; sans ce champ, un régime.
ROLES_DE_LA_CAISSE = ("ferme", "renvoi", "part", "prestation")

#: Les interrupteurs d'une période, et ce qu'ils valent quand elle n'en pose
#: pas. Un interrupteur choisit une règle au lieu de porter un paramètre ; il ne
#: prend pas de valeur, il RENVOIE à la fiche de ``data/reference/regles/`` qui
#: décrit la règle, et c'est elle qui déclare la valeur (``code.interrupteurs``)
#: et dit ce que le moteur en fait (``code.moteur``). Ils étaient écrits en
#: valeurs jusqu'à la phase 6 (docs/architecture.md, § 11) : c'est ce
#: contournement du noyau que le § 13.4 nomme.
INTERRUPTEURS: dict[str, object] = {
    "duree_requise_par_generation": False,
    "age_ouverture_par_generation": False,
    "age_taux_plein_par_generation": False,
    "age_taux_plein_a_l_ouverture": False,
    "annuites_au_taux_de_leur_annee": False,
    "age_surcote_regimes_speciaux": False,
    "decote_par_generation": False,
    "duree_proratisation_par_generation": False,
    "salaire_reference_par_generation": False,
    "regles_du_salaire_annuel_moyen": None,
    "decote_annulee_par_la_duree": True,
    "majoration_d_ajournement": False,
    "ajournement_par_annee_d_assurance": False,
    "duree_majoree_apres_taux_plein": False,
    "duree_majoree_tous_regimes": False,
    "decote_par_la_duree_seule": False,
    "surcote_trimestres_cotises": False,
    "surcote_depuis_la_duree": False,
    "surcote_depuis_l_age_legal": False,
    "surcote_trimestres_civils_d_exercice": False,
    "surcote_du_trimestre_civil_suivant": False,
    "assiette_plancher": False,
    "assiette_forfaitaire": False,
    "invalide_exonere": False,
    "bareme_de_1873": False,
    "points_au_prorata_des_cotisations": False,
    "cotisation_par_classes": False,
    "bareme_decote": "regime_aligne",
    "surcote_bareme": None,
    "majoration_apres_age": None,
    "regles_de_l_anticipation": None,
    "abattement_points": "decote_du_regime_de_base",
    "bareme_anticipation": None,
    "points_abattus_a_l_age": False,
    "surcote_points": "aucune",
    "bareme_points": None,
    "rente_ou_capital": None,
    "meilleures_annees_non_salaries": False,
    "calcul_provisoire_non_salaries": False,
    "fractions_des_cultes": False,
    "valeur_par_generation": None,
    "valeur_par_tranche": None,
}


def interrupteurs_de_la_fiche(racine: Path, fiche: str) -> dict:
    """Les interrupteurs qu'une fiche de la carte déclare, et leur valeur."""
    chemin = racine / "reference" / "regles" / f"{fiche}.yaml"
    if not chemin.exists():
        raise KeyError(fiche)
    return dict((charger_yaml(chemin).get("code") or {}).get("interrupteurs") or {})


def resoudre_les_renvois(periode: dict, racine: Path, lieu: str,
                         lues: dict[str, dict] | None = None) -> dict:
    """La période, chaque interrupteur remplacé par la valeur que déclare sa fiche.

    Un interrupteur absent, ou nul, vaut son défaut. Une valeur écrite à la
    place d'un renvoi, une fiche qui n'existe pas, une fiche qui ne déclare pas
    le champ arrêtent le chargement : aucun ne vaut « le défaut » sans le dire.
    ``lues`` garde, d'une période à l'autre, les fiches déjà lues : deux mille
    renvois n'en visent qu'une quarantaine.
    """
    lues = {} if lues is None else lues
    resolue = {cle: valeur for cle, valeur in periode.items() if cle not in INTERRUPTEURS}
    for champ in INTERRUPTEURS:
        renvoi = periode.get(champ)
        if renvoi is None:
            continue
        if not isinstance(renvoi, str):
            raise ValueError(
                f"{lieu} : `{champ}` renvoie à une fiche de data/reference/regles/, "
                f"et non à la valeur {renvoi!r}")
        if renvoi not in lues:
            try:
                lues[renvoi] = interrupteurs_de_la_fiche(racine, renvoi)
            except KeyError:
                raise ValueError(f"{lieu} : `{champ}` renvoie à la fiche {renvoi}, "
                                 "qui n'existe pas") from None
        declares = lues[renvoi]
        if champ not in declares:
            raise ValueError(f"{lieu} : la fiche {renvoi} ne déclare pas `{champ}` "
                             "dans `code.interrupteurs`")
        resolue[champ] = declares[champ]
    return resolue


def fichiers_de_regimes(racine: Path) -> tuple[tuple[Path, dict], ...]:
    """Tous les fichiers de régime, calculés ou non, dans l'ordre de leurs noms.

    Un fichier par régime, dans ``data/reference/regimes/``, nommé de son
    code : ``sncf.yaml`` pour ``sncf``. Chacun porte sa ligne d'inventaire, le
    bloc ``inventaire``. Ceux que le modèle calcule — couverture ``modelise``
    ou ``partiel`` — portent en plus leur rang et leurs périodes ; les autres,
    leur identité et leur ligne seulement.
    """
    dossier = racine / "reference" / "regimes"
    fichiers: list[tuple[Path, dict]] = []
    for chemin in sorted(dossier.glob("*.yaml")):
        if chemin.name.startswith("_") or chemin.name in FICHIERS_HORS_REGIMES:
            continue
        fiche = lire_fiche_de_regime(chemin)
        if fiche.get("code") != chemin.stem:
            raise ValueError(
                f"{chemin.name} : un fichier de régime porte le code qui le nomme, "
                f"pas {fiche.get('code')!r}"
            )
        ligne = fiche.get("inventaire")
        if not isinstance(ligne, dict):
            raise ValueError(f"{chemin.name} : pas de ligne d'inventaire (le bloc `inventaire`)")
        inconnus = set(ligne) - set(CHAMPS_DE_L_INVENTAIRE)
        if inconnus:
            raise ValueError(
                f"{chemin.name} : champs inconnus dans `inventaire` : {sorted(inconnus)}")
        caisse = fiche.get("caisse", {})
        inconnus = set(caisse) - set(CHAMPS_DE_LA_CAISSE)
        if inconnus:
            raise ValueError(
                f"{chemin.name} : champs inconnus dans `caisse` : {sorted(inconnus)}")
        for champ, admis in (("famille", FAMILLES_STATUT), ("role", ROLES_DE_LA_CAISSE)):
            if champ in caisse and caisse[champ] not in admis:
                raise ValueError(
                    f"{chemin.name} : `caisse.{champ}` inconnu : {caisse[champ]!r}")
        calcule = ligne.get("couverture") in COUVERTURES_CALCULEES
        if calcule != ("liquidation" in fiche):
            raise ValueError(
                f"{chemin.name} : un régime {ligne.get('couverture')!r} "
                + ("porte des blocs de paramètres" if not calcule
                   else "sans bloc de liquidation")
            )
        fichiers.append((chemin, fiche))
    return tuple(fichiers)


def fiches_de_regimes(racine: Path) -> tuple[tuple[Path, dict], ...]:
    """Les fiches des régimes que le modèle calcule, écrites, dans l'ordre du catalogue.

    L'ordre est celui des rangs, et il n'est pas indifférent : à égalité, la
    fusion des régimes (``moteur/fusion.py``) retient le premier rencontré, et
    une moyenne s'additionne dans cet ordre. Les rangs sont ceux de l'ordre où
    les cinq fichiers d'avant la phase 6 (docs/architecture.md, § 11)
    chargeaient leurs régimes, de dix en dix.

    La fiche ÉCRITE, en quatre blocs, avant que :func:`dater_les_taux` ne
    découpe sa cotisation : c'est ce que lisent les contrôles qui confrontent
    un taux saisi à sa source.
    """
    fiches = [(chemin, fiche) for chemin, fiche in fichiers_de_regimes(racine)
              if "liquidation" in fiche]
    rangs: dict[int, str] = {}
    for chemin, fiche in fiches:
        if type(fiche.get("rang")) is not int:
            raise ValueError(f"{chemin.name} : rang manquant, ou qui n'est pas un entier")
        if fiche["rang"] in rangs:
            raise ValueError(
                f"{chemin.name} : rang {fiche['rang']} déjà pris par "
                f"{rangs[fiche['rang']]}"
            )
        rangs[fiche["rang"]] = fiche["code"]
    return tuple(sorted(fiches, key=lambda couple: couple[1]["rang"]))


def lire_fiche_de_regime(chemin: Path) -> dict:
    """Un fichier de régime, tel qu'il s'écrit : en quatre blocs, un par axe
    (note de décision 0009, amendement du 22 novembre 2026), pour un régime
    que le modèle calcule ; sa seule ligne d'inventaire sinon."""
    return charger_yaml(chemin)


def fiche_de_regime(racine: Path, code: str) -> dict:
    """La fiche écrite d'un régime, par son code, en quatre blocs."""
    chemin = racine / "reference" / "regimes" / f"{code}.yaml"
    if code.startswith("_") or chemin.name in FICHIERS_HORS_REGIMES or not chemin.exists():
        raise KeyError(f"aucun fichier de régime pour {code!r}")
    return lire_fiche_de_regime(chemin)


def _entier_si_rond(valeur: float) -> float:
    """Une durée en trimestres, entière quand elle l'est : 142 au CESE, 177,78
    à la CCI de Paris (0,80 / 0,018 × 4, le rendement de 1,8 % par annuité)."""
    return int(valeur) if valeur.is_integer() else valeur


#: La lecture de chaque champ d'une ligne d'un fichier de régime, ``lieu``
#: nommant la ligne dans les messages : la valeur écrite, mise à son type, ou
#: son défaut quand la ligne ne l'écrit pas. Chaque champ ne lit que lui-même,
#: et chaque ligne porte tous les champs de son bloc (:func:`axes.famille`).
_LECTURES: dict[str, Callable[[dict, str], object]] = {
    "type_calcul": lambda p, lieu: p["type_calcul"],
    # Au mois : la CRPCEN écrit 65,33 pour 65 ans et 4 mois.
    "age_ouverture": lambda p, lieu: au_mois(float(p["age_ouverture"])),
    "age_taux_plein": lambda p, lieu: au_mois(float(p["age_taux_plein"])),
    "duree_requise_trimestres": lambda p, lieu: (
        None if p.get("duree_requise_trimestres") is None
        else int(p["duree_requise_trimestres"])
    ),
    "duree_requise_par_generation": lambda p, lieu: bool(
        p.get("duree_requise_par_generation", False)
    ),
    "duree_requise_table": lambda p, lieu: (
        (p["duree_requise_table"],)
        if isinstance(p.get("duree_requise_table"), str)
        else tuple(p.get("duree_requise_table") or ())
    ),
    "duree_requise_calendrier": lambda p, lieu: p.get("duree_requise_calendrier"),
    "age_surcote_table": lambda p, lieu: p.get("age_surcote_table"),
    "age_surcote_regimes_speciaux": lambda p, lieu: bool(
        p.get("age_surcote_regimes_speciaux", False)
    ),
    "age_ouverture_par_generation": lambda p, lieu: bool(
        p.get("age_ouverture_par_generation", False)
    ),
    "age_taux_plein_par_generation": lambda p, lieu: bool(
        p.get("age_taux_plein_par_generation", False)
    ),
    "annuites_au_taux_de_leur_annee": lambda p, lieu: bool(
        p.get("annuites_au_taux_de_leur_annee", False)),
    "duree_requise_des_annuites": lambda p, lieu: (
        None if p.get("duree_requise_des_annuites") is None
        else _entier_si_rond(float(p["duree_requise_des_annuites"]))),
    "age_taux_plein_a_l_ouverture": lambda p, lieu: bool(
        p.get("age_taux_plein_a_l_ouverture", False)
    ),
    "age_table": lambda p, lieu: p.get("age_table"),
    "decote_par_generation": lambda p, lieu: bool(p.get("decote_par_generation", False)),
    "duree_proratisation_par_generation": lambda p, lieu: bool(
        p.get("duree_proratisation_par_generation", False)
    ),
    "duree_proratisation_trimestres": lambda p, lieu: p.get("duree_proratisation_trimestres"),
    "salaire_reference_par_generation": lambda p, lieu: (
        p.get("salaire_reference_par_generation") or False
    ),
    "regles_du_salaire_annuel_moyen": lambda p, lieu: p.get("regles_du_salaire_annuel_moyen"),
    "duree_maximum_avant_age": lambda p, lieu: (
        None if p.get("duree_maximum_avant_age") is None
        else float(p["duree_maximum_avant_age"])
    ),
    "duree_maximum_avant_age_trimestres": lambda p, lieu: (
        None if p.get("duree_maximum_avant_age_trimestres") is None
        else int(p["duree_maximum_avant_age_trimestres"])
    ),
    "duree_maximum_levee_age": lambda p, lieu: (
        None if p.get("duree_maximum_levee_age") is None
        else float(p["duree_maximum_levee_age"])
    ),
    "duree_maximum_levee_trimestres": lambda p, lieu: (
        None if p.get("duree_maximum_levee_trimestres") is None
        else int(p["duree_maximum_levee_trimestres"])
    ),
    "trimestres_retenus_maximum": lambda p, lieu: (
        None if p.get("trimestres_retenus_maximum") is None
        else int(p["trimestres_retenus_maximum"])
    ),
    "allocation_viagere": lambda p, lieu: tuple(sorted(
        (str(cle), float(valeur))
        for cle, valeur in (p.get("allocation_viagere") or {}).items())),
    "age_ouverture_services": lambda p, lieu: (
        None if p.get("age_ouverture_services") is None
        else float(p["age_ouverture_services"])
    ),
    "services_ouverture_annees": lambda p, lieu: (
        None if p.get("services_ouverture_annees") is None
        else float(p["services_ouverture_annees"])
    ),
    "pension_speciale_services_annees": lambda p, lieu: (
        None if p.get("pension_speciale_services_annees") is None
        else float(p["pension_speciale_services_annees"])
    ),
    "pension_speciale_age_sans_autre_pension": lambda p, lieu: (
        None if p.get("pension_speciale_age_sans_autre_pension") is None
        else float(p["pension_speciale_age_sans_autre_pension"])
    ),
    "taux_plein": lambda p, lieu: None if p.get("taux_plein") is None else float(p["taux_plein"]),
    "taux_maximum_bonifie": lambda p, lieu: (
        None if p.get("taux_maximum_bonifie") is None
        else float(p["taux_maximum_bonifie"])
    ),
    "salaire_reference": lambda p, lieu: p.get("salaire_reference", "sans_objet"),
    "assiette": lambda p, lieu: p.get("assiette", "deplafonnee"),
    "taux_cotisation_retraite": lambda p, lieu: float(p["taux_cotisation_retraite"]),
    "perimetre_taux": lambda p, lieu: p.get("perimetre_taux", "total"),
    "part_salariale": lambda p, lieu: float(p.get("part_salariale", 1.0)),
    "taux_cotisation_deplafonnee": lambda p, lieu: float(
        p.get("taux_cotisation_deplafonnee", 0.0)
    ),
    "part_salariale_deplafonnee": lambda p, lieu: float(
        p.get("part_salariale_deplafonnee", 0.0)
    ),
    "decote_par_trimestre": lambda p, lieu: (
        None if p.get("decote_par_trimestre") is None
        else float(p["decote_par_trimestre"])
    ),
    "bareme_decote": lambda p, lieu: p.get("bareme_decote", "regime_aligne"),
    "decote_annulee_par_la_duree": lambda p, lieu: bool(
        p.get("decote_annulee_par_la_duree", True)
    ),
    "majoration_d_ajournement": lambda p, lieu: bool(
        p.get("majoration_d_ajournement", False)
    ),
    "ajournement_par_annee_d_assurance": lambda p, lieu: bool(
        p.get("ajournement_par_annee_d_assurance", False)
    ),
    "duree_majoree_apres_taux_plein": lambda p, lieu: bool(
        p.get("duree_majoree_apres_taux_plein", False)
    ),
    "duree_majoree_tous_regimes": lambda p, lieu: bool(
        p.get("duree_majoree_tous_regimes", False)
    ),
    "duree_majoree_bornee_avec": lambda p, lieu: tuple(
        p.get("duree_majoree_bornee_avec") or ()
    ),
    "pension_bornee_au_minimum_avec": lambda p, lieu: tuple(
        p.get("pension_bornee_au_minimum_avec") or ()
    ),
    "pension_bornee_au_minimum_entier_avec": lambda p, lieu: tuple(
        p.get("pension_bornee_au_minimum_entier_avec") or ()
    ),
    "age_taux_plein_femmes": lambda p, lieu: (
        None if p.get("age_taux_plein_femmes") is None
        else float(p["age_taux_plein_femmes"])
    ),
    "duree_taux_plein_femmes_trimestres": lambda p, lieu: (
        None if p.get("duree_taux_plein_femmes_trimestres") is None
        else int(p["duree_taux_plein_femmes_trimestres"])
    ),
    "duree_taux_plein_femmes_regimes": lambda p, lieu: tuple(
        p.get("duree_taux_plein_femmes_regimes") or ()
    ),
    "decote_par_la_duree_seule": lambda p, lieu: bool(
        p.get("decote_par_la_duree_seule", False)
    ),
    "decote_trimestres_maximum": lambda p, lieu: (
        None if "decote_trimestres_maximum" in p
        and p["decote_trimestres_maximum"] is None
        else int(p.get("decote_trimestres_maximum", 20))
    ),
    "decote_palier_age": lambda p, lieu: (
        None if p.get("decote_palier_age") is None
        else float(p["decote_palier_age"])
    ),
    "decote_par_trimestre_apres_palier": lambda p, lieu: (
        None if p.get("decote_par_trimestre_apres_palier") is None
        else float(p["decote_par_trimestre_apres_palier"])
    ),
    "taux_plein_anticipe_par_enfant_annees": lambda p, lieu: (
        None if p.get("taux_plein_anticipe_par_enfant_annees") is None
        else float(p["taux_plein_anticipe_par_enfant_annees"])
    ),
    "taux_plein_anticipe_maximum_annees": lambda p, lieu: (
        None if p.get("taux_plein_anticipe_maximum_annees") is None
        else float(p["taux_plein_anticipe_maximum_annees"])
    ),
    "surcote_par_trimestre": lambda p, lieu: (
        None if p.get("surcote_par_trimestre") is None
        else float(p["surcote_par_trimestre"])
    ),
    "surcote_bareme": lambda p, lieu: p.get("surcote_bareme"),
    "majoration_apres_age": lambda p, lieu: p.get("majoration_apres_age"),
    "regles_de_l_anticipation": lambda p, lieu: p.get("regles_de_l_anticipation"),
    "surcote_seuil_de_duree": lambda p, lieu: (
        None if p.get("surcote_seuil_de_duree") is None
        else int(p["surcote_seuil_de_duree"])
    ),
    "surcote_seuil_minimal": lambda p, lieu: (
        None if p.get("surcote_seuil_minimal") is None
        else int(p["surcote_seuil_minimal"])
    ),
    "pension_surcotee_maximum": lambda p, lieu: (
        None if p.get("pension_surcotee_maximum") is None
        else float(p["pension_surcotee_maximum"])
    ),
    "abattement_points": lambda p, lieu: p.get("abattement_points", "decote_du_regime_de_base"),
    "bareme_anticipation": lambda p, lieu: p.get("bareme_anticipation"),
    "points_abattus_a_l_age": lambda p, lieu: bool(p.get("points_abattus_a_l_age", False)),
    "surcote_points": lambda p, lieu: p.get("surcote_points", "aucune"),
    "surcote_age_debut": lambda p, lieu: (
        None if p.get("surcote_age_debut") is None
        else float(p["surcote_age_debut"])
    ),
    "surcote_age_maximum": lambda p, lieu: (
        None if p.get("surcote_age_maximum") is None
        else float(p["surcote_age_maximum"])
    ),
    "surcote_trimestres_maximum": lambda p, lieu: (
        None if p.get("surcote_trimestres_maximum") is None
        else int(p["surcote_trimestres_maximum"])
    ),
    "surcote_pas_trimestres": lambda p, lieu: int(p.get("surcote_pas_trimestres") or 1),
    "surcote_palier_age": lambda p, lieu: (
        None if p.get("surcote_palier_age") is None
        else float(p["surcote_palier_age"])
    ),
    "surcote_par_trimestre_apres_palier": lambda p, lieu: (
        None if p.get("surcote_par_trimestre_apres_palier") is None
        else float(p["surcote_par_trimestre_apres_palier"])
    ),
    "surcote_affiliation_minimale_trimestres": lambda p, lieu: (
        None if p.get("surcote_affiliation_minimale_trimestres") is None
        else int(p["surcote_affiliation_minimale_trimestres"])
    ),
    "surcote_premieres_annees": lambda p, lieu: (
        None if p.get("surcote_premieres_annees") is None
        else int(p["surcote_premieres_annees"])
    ),
    "surcote_compte_arrete": lambda p, lieu: (
        None if p.get("surcote_compte_arrete") is None
        else str(p["surcote_compte_arrete"])
    ),
    "exercice_minimum_annees": lambda p, lieu: (
        None if p.get("exercice_minimum_annees") is None
        else int(p["exercice_minimum_annees"])
    ),
    "assurance_minimum_trimestres": lambda p, lieu: (
        None if p.get("assurance_minimum_trimestres") is None
        else int(p["assurance_minimum_trimestres"])
    ),
    "exercice_compte_depuis": lambda p, lieu: (
        None if p.get("exercice_compte_depuis") is None
        else str(p["exercice_compte_depuis"])
    ),
    "services_minimum_annees": lambda p, lieu: (
        None if p.get("services_minimum_annees") is None
        else int(p["services_minimum_annees"])
    ),
    "services_des_autres_regimes": lambda p, lieu: tuple(
        (str(autre["depuis"]), tuple(str(f) for f in autre["familles"]))
        for autre in (p.get("services_des_autres_regimes") or ())
    ),
    "surcote_trimestres_cotises": lambda p, lieu: bool(p.get("surcote_trimestres_cotises", False)),
    "surcote_depuis_la_duree": lambda p, lieu: bool(p.get("surcote_depuis_la_duree", False)),
    "surcote_age_legal_de_la_base_jusqu_a_la_generation": lambda p, lieu: (
        None
        if p.get("surcote_age_legal_de_la_base_jusqu_a_la_generation") is None
        else int(p["surcote_age_legal_de_la_base_jusqu_a_la_generation"])
    ),
    "surcote_depuis_l_age_legal": lambda p, lieu: bool(
        p.get("surcote_depuis_l_age_legal", False)),
    "surcote_trimestres_civils_d_exercice": lambda p, lieu: bool(
        p.get("surcote_trimestres_civils_d_exercice", False)),
    "surcote_par_trimestre_depuis": lambda p, lieu: (
        None if p.get("surcote_par_trimestre_depuis") is None
        else int(p["surcote_par_trimestre_depuis"])
    ),
    "surcote_par_trimestre_d_avant": lambda p, lieu: (
        None if p.get("surcote_par_trimestre_d_avant") is None
        else float(p["surcote_par_trimestre_d_avant"])
    ),
    "surcote_du_trimestre_civil_suivant": lambda p, lieu: bool(
        p.get("surcote_du_trimestre_civil_suivant", False)),
    "plafond_majoration_enfants": lambda p, lieu: (
        None if p.get("plafond_majoration_enfants") is None
        else float(p["plafond_majoration_enfants"])
    ),
    "taux_majoration_enfants": lambda p, lieu: (
        None if p.get("taux_majoration_enfants") is None
        else tuple(float(t) for t in p["taux_majoration_enfants"])
    ),
    "majoration_de_duree_lue_au": lambda p, lieu: (
        None if p.get("majoration_de_duree_lue_au") is None
        else str(p["majoration_de_duree_lue_au"])
    ),
    "majoration_de_duree_avant_le_regime_general": lambda p, lieu: bool(
        p.get("majoration_de_duree_avant_le_regime_general", False)),
    "plafond_majoration_annee": lambda p, lieu: (
        None if p.get("plafond_majoration_annee") is None
        else int(p["plafond_majoration_annee"])
    ),
    "plafond_majoration_regime": lambda p, lieu: p.get("plafond_majoration_regime"),
    "points_maximum": lambda p, lieu: (
        None if p.get("points_maximum") is None
        else float(p["points_maximum"])
    ),
    "points_au_prorata_des_cotisations": lambda p, lieu: bool(
        p.get("points_au_prorata_des_cotisations", False)),
    "borne_basse_euros": lambda p, lieu: (
        None if p.get("borne_basse_euros") is None
        else float(p["borne_basse_euros"])
    ),
    "borne_haute_euros": lambda p, lieu: (
        None if p.get("borne_haute_euros") is None
        else float(p["borne_haute_euros"])
    ),
    "borne_basse_par_annee": lambda p, lieu: _bornes_par_annee(p.get("borne_basse_par_annee")),
    "borne_haute_par_annee": lambda p, lieu: _bornes_par_annee(p.get("borne_haute_par_annee")),
    "bornes_en_plafonds": lambda p, lieu: (
        None if p.get("bornes_en_plafonds") is None
        else tuple(float(borne) for borne in p["bornes_en_plafonds"])),
    "pension_forfaitaire_annuelle": lambda p, lieu: (
        None if p.get("pension_forfaitaire_annuelle") is None
        else float(p["pension_forfaitaire_annuelle"])
    ),
    "pension_forfaitaire_annee": lambda p, lieu: (
        None if p.get("pension_forfaitaire_annee") is None
        else int(p["pension_forfaitaire_annee"])
    ),
    "pension_forfaitaire_suit": lambda p, lieu: _pension_forfaitaire_suit(
        p.get("pension_forfaitaire_suit"), lieu),
    "pension_forfaitaire_rejoint": lambda p, lieu: (
        None if p.get("pension_forfaitaire_rejoint") is None
        else (int(p["pension_forfaitaire_rejoint"]["annee"]),
              float(p["pension_forfaitaire_rejoint"]["euros"]))
    ),
    "points_minimum_annuels": lambda p, lieu: (
        None if p.get("points_minimum_annuels") is None
        else float(p["points_minimum_annuels"])
    ),
    "capital_seuil_points": lambda p, lieu: (
        None if p.get("capital_seuil_points") is None
        else float(p["capital_seuil_points"])
    ),
    "points_ajustement_par_forfait": lambda p, lieu: (
        None if p.get("points_ajustement_par_forfait") is None
        else float(p["points_ajustement_par_forfait"])
    ),
    "points_ajustement_maximum": lambda p, lieu: (
        None if p.get("points_ajustement_maximum") is None
        else float(p["points_ajustement_maximum"])
    ),
    "part_assurance_maladie_forfait": lambda p, lieu: float(
        p.get("part_assurance_maladie_forfait") or 0.0),
    "part_assurance_maladie_taux": lambda p, lieu: float(
        p.get("part_assurance_maladie_taux") or 0.0),
    "points_ajustement_au_plafond": lambda p, lieu: (
        None if p.get("points_ajustement_au_plafond") is None
        else float(p["points_ajustement_au_plafond"])
    ),
    "assiette_annee_de_revenu": lambda p, lieu: tuple(sorted(
        (str(statut), int(decalage)) for statut, decalage
        in (p.get("assiette_annee_de_revenu") or {}).items())),
    "assiette_de_debut": lambda p, lieu: tuple(sorted(
        (str(statut), tuple(int(d) for d in diviseurs)) for statut, diviseurs
        in (p.get("assiette_de_debut") or {}).items())),
    "cotisation_forfaitaire_par_annee_d_exercice": lambda p, lieu: tuple(
        float(v) for v in p.get("cotisation_forfaitaire_par_annee_d_exercice") or ()),
    "cotisation_forfaitaire_par_age_d_inscription": lambda p, lieu: tuple(sorted(
        (int(age), tuple(sorted((int(rang), float(v)) for rang, v in paliers.items())))
        for age, paliers
        in (p.get("cotisation_forfaitaire_par_age_d_inscription") or {}).items())),
    "cotisation_forfaitaire_rejoint": lambda p, lieu: (
        None if p.get("cotisation_forfaitaire_rejoint") is None
        else (int(p["cotisation_forfaitaire_rejoint"]["annee"]),
              tuple(float(v) for v
                    in p["cotisation_forfaitaire_rejoint"]["par_annee_d_exercice"]))
    ),
    "forfait_entier_l_annee_partielle": lambda p, lieu: bool(
        p.get("forfait_entier_l_annee_partielle") or False),
    "droits_au_taux_de_calcul": lambda p, lieu: bool(
        p.get("droits_au_taux_de_calcul") or False),
    "taux_calcul_points_jusqu_au": lambda p, lieu: _jour_iso(
        p.get("taux_calcul_points_jusqu_au")),
    "taux_calcul_points_avant": lambda p, lieu: _taux_avant(
        p.get("taux_calcul_points_avant"), lieu),
    "cotisation_entiere_l_annee_de_cessation": lambda p, lieu: tuple(sorted(
        (str(statut), str(depuis)) for statut, depuis
        in (p.get("cotisation_entiere_l_annee_de_cessation") or {}).items())),
    "prorata_au_trimestre_civil": lambda p, lieu: bool(
        p.get("prorata_au_trimestre_civil") or False),
    "obligatoire_depuis": lambda p, lieu: _jour_iso(p.get("obligatoire_depuis")),
    "premiers_trimestres_dispenses": lambda p, lieu: (
        None if p.get("premiers_trimestres_dispenses") is None
        else tuple(int(p["premiers_trimestres_dispenses"][cle])
                   for cle in ("trimestres", "affilies_depuis", "affilies_avant",
                               "avant_l_age"))
    ),
    "cotisation_appelee_l_annee_suivante": lambda p, lieu: bool(
        p.get("cotisation_appelee_l_annee_suivante") or False),
    "arrondi_des_points_de_l_annee": lambda p, lieu: (
        None if p.get("arrondi_des_points_de_l_annee") is None
        else int(p["arrondi_des_points_de_l_annee"])),
    "bornes_en_points": lambda p, lieu: (
        None if p.get("bornes_en_points") is None
        else (int(p["bornes_en_points"].get("minimum") or 0),
              int(p["bornes_en_points"]["maximum"]))),
    "reduction_du_forfait_a_l_accouchement": lambda p, lieu: float(
        p.get("reduction_du_forfait_a_l_accouchement") or 0.0),
    "assiette_de_debut_en_bases_mensuelles": lambda p, lieu: tuple(sorted(
        (str(statut), tuple(int(m) for m in multiples)) for statut, multiples
        in (p.get("assiette_de_debut_en_bases_mensuelles") or {}).items())),
    "dispense_de_debut": lambda p, lieu: (
        None if p.get("dispense_de_debut") is None
        else (int(p["dispense_de_debut"]["annees"]),
              None if p["dispense_de_debut"].get("avant_l_age") is None
              else float(p["dispense_de_debut"]["avant_l_age"]),
              int(p["dispense_de_debut"]["depuis"]),
              p["dispense_de_debut"].get("part"),
              bool(p["dispense_de_debut"].get("au_trimestre_civil")) or None,
              bool(p["dispense_de_debut"].get("sous_le_plafond")) or None)
    ),
    "exemption_passe_l_age": lambda p, lieu: (
        None if p.get("exemption_passe_l_age") is None
        else (int(p["exemption_passe_l_age"]["age"]),
              int(p["exemption_passe_l_age"]["depuis"]))
    ),
    "seuil_d_affiliation_smic": lambda p, lieu: (
        None if p.get("seuil_d_affiliation_smic") is None
        else float(p["seuil_d_affiliation_smic"])
    ),
    "affiliation_des_l_age": lambda p, lieu: (
        None if p.get("affiliation_des_l_age") is None
        else float(p["affiliation_des_l_age"])
    ),
    "affiliation_age_au_plus": lambda p, lieu: (
        None if p.get("affiliation_age_au_plus") is None
        else float(p["affiliation_age_au_plus"])
    ),
    "points_par_trimestre_valide": lambda p, lieu: (
        None if p.get("points_par_trimestre_valide") is None
        else float(p["points_par_trimestre_valide"])
    ),
    "taux_calcul_points": lambda p, lieu: (
        None if p.get("taux_calcul_points") is None
        else float(p["taux_calcul_points"])
    ),
    "ecretement_salaire_reference": lambda p, lieu: (
        None if p.get("ecretement_salaire_reference") is None
        else tuple(None if x is None else float(x)
                   for x in p["ecretement_salaire_reference"])
    ),
    "plafond_en_traitements_de_l_indice_100": lambda p, lieu: (
        None if p.get("plafond_en_traitements_de_l_indice_100") is None
        else float(p["plafond_en_traitements_de_l_indice_100"])
    ),
    "part_au_dela_du_plafond": lambda p, lieu: (
        None if p.get("part_au_dela_du_plafond") is None
        else float(p["part_au_dela_du_plafond"])
    ),
    "bareme_points": lambda p, lieu: p.get("bareme_points"),
    "rente_ou_capital": lambda p, lieu: p.get("rente_ou_capital"),
    "meilleures_annees_non_salaries": lambda p, lieu: bool(
        p.get("meilleures_annees_non_salaries", False)
    ),
    "calcul_provisoire_non_salaries": lambda p, lieu: bool(
        p.get("calcul_provisoire_non_salaries", False)
    ),
    "fractions_des_cultes": lambda p, lieu: bool(p.get("fractions_des_cultes", False)),
    "age_sans_coefficient_de_l_inapte": lambda p, lieu: (
        p.get("age_sans_coefficient_de_l_inapte")
        if p.get("age_sans_coefficient_de_l_inapte") in (
            None, "age_legal_par_generation")
        else float(p["age_sans_coefficient_de_l_inapte"])
    ),
    "invalide_sans_coefficient": lambda p, lieu: (
        None if p.get("invalide_sans_coefficient") is None
        else tuple(p["invalide_sans_coefficient"])
    ),
    "majoration_des_dispenses": lambda p, lieu: (
        None if p.get("majoration_des_dispenses") is None
        else float(p["majoration_des_dispenses"])
    ),
    "minoration_a_la_duree_du_taux_plein": lambda p, lieu: bool(
        p.get("minoration_a_la_duree_du_taux_plein", False)),
    "sans_coefficient_du_handicape": lambda p, lieu: bool(
        p.get("sans_coefficient_du_handicape", False)
    ),
    "categories_sans_coefficient": lambda p, lieu: (
        None if p.get("categories_sans_coefficient") is None
        else tuple(p["categories_sans_coefficient"])
    ),
    "carriere_longue_minoree_jusqu_au_palier": lambda p, lieu: bool(
        p.get("carriere_longue_minoree_jusqu_au_palier", False)
    ),
    "fermee_a_la_carriere_longue": lambda p, lieu: bool(
        p.get("fermee_a_la_carriere_longue", False)
    ),
    "carriere_longue_minoree_de": lambda p, lieu: (
        None if p.get("carriere_longue_minoree_de") is None
        else float(p["carriere_longue_minoree_de"])
    ),
    "carriere_longue_minoree_depuis_l_age": lambda p, lieu: (
        None if p.get("carriere_longue_minoree_depuis_l_age") is None
        else float(p["carriere_longue_minoree_depuis_l_age"])
    ),
    "age_ouverture_de_l_inapte": lambda p, lieu: (
        None if p.get("age_ouverture_de_l_inapte") is None
        else float(p["age_ouverture_de_l_inapte"])
    ),
    "age_ouverture_de_l_invalide": lambda p, lieu: (
        None if p.get("age_ouverture_de_l_invalide") is None
        else float(p["age_ouverture_de_l_invalide"])
    ),
    "age_ouverture_des_anciens_combattants": lambda p, lieu: (
        None if p.get("age_ouverture_des_anciens_combattants") is None
        else {int(annee): float(age)
              for annee, age in p["age_ouverture_des_anciens_combattants"].items()}
    ),
    "age_surcote_droit_ouvert_avant": lambda p, lieu: (
        None if p.get("age_surcote_droit_ouvert_avant") is None
        else {cle: str(valeur) if cle == "jour" else float(valeur)
              for cle, valeur in p["age_surcote_droit_ouvert_avant"].items()}
    ),
    "majoration_enfant_invalide": lambda p, lieu: (
        None if p.get("majoration_enfant_invalide") is None
        else {cle: float(valeur) for cle, valeur
              in p["majoration_enfant_invalide"].items()}
    ),
    "points_de": lambda p, lieu: p.get("points_de"),
    "valeur_point_euros": lambda p, lieu: (
        None if p.get("valeur_point_euros") is None
        else float(p["valeur_point_euros"])
    ),
    "valeur_point_suit": lambda p, lieu: _valeur_point_suit(
        p.get("valeur_point_suit"), lieu),
    "valeur_point_annee": lambda p, lieu: (
        None if p.get("valeur_point_annee") is None
        else int(p["valeur_point_annee"])
    ),
    "bareme_trimestre": lambda p, lieu: p.get("bareme_trimestre"),
    "valeur_par_generation": lambda p, lieu: p.get("valeur_par_generation"),
    "valeur_par_tranche": lambda p, lieu: p.get("valeur_par_tranche"),
    "trimestres_maximum": lambda p, lieu: (
        None if p.get("trimestres_maximum") is None
        else int(p["trimestres_maximum"])
    ),
    "trimestres_maximum_leve_avant_age": lambda p, lieu: (
        None if p.get("trimestres_maximum_leve_avant_age") is None
        else float(p["trimestres_maximum_leve_avant_age"])
    ),
    "points_maximum_de_la_carriere": lambda p, lieu: (
        None if p.get("points_maximum_de_la_carriere") is None
        else int(p["points_maximum_de_la_carriere"])),
    "assiette_repere_smic": lambda p, lieu: (
        None if p.get("assiette_repere_smic") is None
        else float(p["assiette_repere_smic"])
    ),
    "assiette_plancher": lambda p, lieu: bool(p.get("assiette_plancher", False)),
    "assiette_forfaitaire": lambda p, lieu: bool(p.get("assiette_forfaitaire", False)),
    "invalide_exonere": lambda p, lieu: bool(p.get("invalide_exonere", False)),
    "bareme_de_1873": lambda p, lieu: bool(p.get("bareme_de_1873", False)),
    "smic_du_mois": lambda p, lieu: bool(p.get("smic_du_mois", False)),
    "assiette_minimale_pass": lambda p, lieu: (
        None if p.get("assiette_minimale_pass") is None
        else float(p["assiette_minimale_pass"])
    ),
    "plafond_primes_traitement": lambda p, lieu: (
        None if p.get("plafond_primes_traitement") is None
        else float(p["plafond_primes_traitement"])
    ),
    "cotisation_par_classes": lambda p, lieu: bool(
        p.get("cotisation_par_classes", False)
    ),
    "assiette_grille": lambda p, lieu: p.get("assiette_grille"),
    "assiette_facteur_revenu": lambda p, lieu: (
        None if p.get("assiette_facteur_revenu") is None
        else float(p["assiette_facteur_revenu"])
    ),
    "cotisation_forfaitaire_euros": lambda p, lieu: (
        None if p.get("cotisation_forfaitaire_euros") is None
        else float(p["cotisation_forfaitaire_euros"])
    ),
    "cotisation_forfaitaire_annee": lambda p, lieu: (
        None if p.get("cotisation_forfaitaire_annee") is None
        else int(p["cotisation_forfaitaire_annee"])
    ),
    "avantages_non_contributifs": lambda p, lieu: tuple(p.get("avantages_non_contributifs") or ()),
    # Les taux propres du non-salarié : aucun fichier ne les écrit, et
    # :func:`dater_les_taux` les date depuis `taux_cotisation_annuels.csv`.
    "taux_cotisation_non_salarie": lambda p, lieu: p.get("taux_cotisation_non_salarie"),
    "taux_cotisation_deplafonnee_non_salarie": lambda p, lieu: p.get(
        "taux_cotisation_deplafonnee_non_salarie"),
    "points_gratuits": lambda p, lieu: _points_gratuits(p.get("points_gratuits")),
    "points_invalidite": lambda p, lieu: _points_invalidite(p.get("points_invalidite")),
    "seuil_du_forfait": lambda p, lieu: _seuil_du_forfait(p.get("seuil_du_forfait"), lieu),
    "exercice_valide_avant": lambda p, lieu: tuple(sorted(
        (str(statut), _jour_iso(jour))
        for statut, jour in (p.get("exercice_valide_avant") or {}).items())),
    "exercice_a_l_annee": lambda p, lieu: _exercice_a_l_annee(p, lieu),
    "invalidite_parfait_l_exercice": lambda p, lieu: bool(p.get("invalidite_parfait_l_exercice")),
    "exercice_assimile": lambda p, lieu: tuple(p.get("exercice_assimile") or ()),
    "temps_de_guerre_ajoute": lambda p, lieu: _temps_de_guerre_ajoute(
        p.get("temps_de_guerre_ajoute"), lieu),
    "annees_de_stage": lambda p, lieu: int(p.get("annees_de_stage") or 0),
    "effet_au_trimestre_civil": lambda p, lieu: _effet_au_trimestre_civil(
        p.get("effet_au_trimestre_civil"),
        lieu),
    "surcote_a_l_age_atteint_le": lambda p, lieu: _jour_du_champ(
        p.get("surcote_a_l_age_atteint_le"), "surcote_a_l_age_atteint_le", lieu),
    "trimestres_pour_moitie_au_dela": lambda p, lieu: (
        None if p.get("trimestres_pour_moitie_au_dela") is None
        else int(p["trimestres_pour_moitie_au_dela"])),
    "salaires_reellement_percus": lambda p, lieu: bool(
        p.get("salaires_reellement_percus", False)),
    "nombre_de_meilleures_annees": lambda p, lieu: (
        None if p.get("nombre_de_meilleures_annees") is None
        else int(p["nombre_de_meilleures_annees"])),
    "nombre_de_meilleures_annees_par_generation": lambda p, lieu: tuple(sorted(
        (int(generation), int(annees)) for generation, annees in
        (p.get("nombre_de_meilleures_annees_par_generation") or {}).items())),
    "liquidee_a_nouveau_le": lambda p, lieu: _jour_du_champ(
        p.get("liquidee_a_nouveau_le"), "liquidee_a_nouveau_le", lieu),
}


def _jour_ecrit(valeur) -> str:
    """Un jour du fichier, que le YAML lit en date, en AAAA-MM-JJ."""
    return valeur.isoformat() if hasattr(valeur, "isoformat") else str(valeur)


def _jour_du_champ(valeur, champ: str, lieu: str) -> str | None:
    """Le jour qu'un champ d'une ligne écrit, en AAAA-MM-JJ ; ``None`` sans
    lui. Tout autre chose qu'un jour est refusé."""
    if valeur is None:
        return None
    jour = _jour_ecrit(valeur)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", jour):
        raise ValueError(f"{lieu} : `{champ}` porte {jour!r}, qui n'est pas une date "
                         "AAAA-MM-JJ")
    return jour


def _lire_ligne(bloc: str, ecrite: dict, lieu: str) -> dict:
    """Les champs d'un bloc qu'une ligne écrite porte, chacun lu à son type
    (:data:`_LECTURES`), ceux qu'elle n'écrit pas à leur défaut."""
    return {champ: lire(ecrite, lieu) for champ, lire in _LECTURES.items()
            if famille(champ) == bloc}


def _fondre(lignes: list[dict]) -> tuple[dict, ...]:
    """Les lignes au jour, deux lignes contiguës aux mêmes champs fondues en
    une : deux lignes écrites qui ne diffèrent que par leurs textes ou leurs
    notes n'en font qu'une."""
    fondues: list[dict] = []
    for ligne in lignes:
        champs = repr(sorted((c, v) for c, v in ligne.items() if c not in ("du", "au")))
        if fondues and fondues[-1][0] == champs and fondues[-1][1]["au"] == ligne["du"]:
            fondues[-1][1]["au"] = ligne["au"]
        else:
            fondues.append((champs, dict(ligne)))
    return tuple(ligne for _, ligne in fondues)


def _blocs_de_la_fiche(fiche: dict, chemin: Path, racine: Path,
                       renvois: dict[str, dict]) -> dict[str, tuple[dict, ...]]:
    """Les quatre blocs d'un fichier de régime, chaque ligne lue champ par
    champ (:func:`_lire_ligne`), ses renvois résolus
    (:func:`resoudre_les_renvois`).

    La liquidation et le servi gardent leurs lignes au jour ; un régime sans
    servi écrit en a une, à ses défauts, sur toute sa liquidation. La
    structure s'écrit une fois, ``points_de`` pouvant changer à des dates
    (``[{du, regime}, …]``) : elle se lit en lignes au jour sur la
    liquidation. La cotisation garde ses années, ``au`` inclus."""
    code = fiche["code"]
    verifier_les_blocs(fiche)

    def lue(bloc: str, ecrite: dict) -> dict:
        lieu = f"{chemin.name}, {bloc} du {ecrite.get('du')}"
        return _lire_ligne(bloc, resoudre_les_renvois(ecrite, racine, lieu, renvois), lieu)

    liquidation = [{"du": _jour_ecrit(l["du"]),
                    "au": None if l.get("au") is None else _jour_ecrit(l["au"]),
                    **lue("liquidation", l)} for l in fiche["liquidation"]]
    debut, fin = liquidation[0]["du"], liquidation[-1]["au"]
    servi = [{"du": _jour_ecrit(l["du"]),
              "au": None if l.get("au") is None else _jour_ecrit(l["au"]),
              **lue("servi", l)} for l in fiche.get("servi") or ()] or [
        {"du": debut, "au": fin, **lue("servi", {})}]
    ecrite = fiche["structure"]
    points_de = ecrite.get("points_de")
    if isinstance(points_de, list):
        coupures = [(max(_jour_ecrit(x["du"]), debut), x["regime"]) for x in points_de]
        coupures = [(du, regime) for rang, (du, regime) in enumerate(coupures)
                    if rang + 1 == len(coupures) or coupures[rang + 1][0] > debut]
        if coupures[0][0] != debut:
            raise ValueError(f"{code} : `points_de` ne dit rien au {debut}")
    else:
        coupures = [(debut, points_de)]
    structure = [{"du": du, "au": coupures[rang + 1][0] if rang + 1 < len(coupures) else fin,
                  **lue("structure", {"type_calcul": ecrite["type_calcul"],
                                      "points_de": regime})}
                 for rang, (du, regime) in enumerate(coupures)]
    cotisation = [{"du": int(_jour_ecrit(l["du"])[:4]),
                   "au": None if l.get("au") is None else int(_jour_ecrit(l["au"])[:4]) - 1,
                   **lue("cotisation", l)} for l in fiche["cotisation"]]
    return {"structure": _fondre(structure), "liquidation": _fondre(liquidation),
            "servi": _fondre(servi), "cotisation": tuple(cotisation)}


class CatalogueRegimes:
    """Ensemble des régimes chargés depuis ``data/reference/regimes/``.

    Un fichier par régime, dans l'ordre de leurs rangs : voir
    :func:`fiches_de_regimes`. Les taux de cotisation des régimes que
    `taux_cotisation_annuels.csv` couvre sont datés année par année au
    chargement : voir :func:`dater_les_taux`. Le portage JavaScript reçoit les
    périodes ainsi découpées dans le paquet de données, et n'a rien à refaire.

    ``taux_moyens`` redate en outre les périodes de l'Agirc-Arrco au taux
    moyen des entreprises (:func:`dater_les_taux_moyens`) : la convention de
    la page Coût (``Parametres.conventions_cor``), que le paquet porte en
    table et que le portage applique lui-même.
    """

    def __init__(self, racine: Path, taux_moyens: bool = False) -> None:
        self.racine = racine
        self.taux_moyens = taux_moyens
        self._regimes: dict[str, Regime] = {}
        self.taux_annuels = charger_taux_annuels(racine)
        dossier = racine / "reference" / "regimes"
        renvois: dict[str, dict] = {}
        for chemin, fiche in fiches_de_regimes(racine):
            regime = self._construire(fiche, chemin, racine, renvois)
            if regime.code in self.taux_annuels:
                regime = replace(regime, cotisation=dater_les_taux(
                    regime.cotisation, self.taux_annuels[regime.code]))
            self._regimes[regime.code] = regime
        if not self._regimes:
            raise ValueError(f"aucun régime chargé depuis {dossier}")
        inconnus = set(self.taux_annuels) - set(self._regimes)
        if inconnus:
            raise ValueError(
                "taux_cotisation_annuels.csv nomme des régimes sans fiche : "
                + ", ".join(sorted(inconnus))
            )
        moyens = charger_taux_moyens(racine)
        inconnus = {code for code, _ in moyens} - set(self._regimes)
        if inconnus:
            raise ValueError(
                "taux_moyens_agirc_arrco.csv nomme des régimes sans fiche : "
                + ", ".join(sorted(inconnus))
            )
        if taux_moyens and moyens:
            appels = charger_taux_appel(racine)
            for code in sorted({code for code, _ in moyens}):
                self._regimes[code] = replace(
                    self._regimes[code], cotisation=dater_les_taux_moyens(
                        code, self._regimes[code], moyens, appels))

    @staticmethod
    def _construire(fiche: dict, chemin: Path, racine: Path,
                    renvois: dict[str, dict]) -> Regime:
        manquants = {"code", "nom", "famille", "fiabilite"} - set(fiche)
        if manquants:
            raise ValueError(f"{chemin.name} : champs manquants {sorted(manquants)}")
        if fiche["famille"] not in FAMILLES:
            raise ValueError(
                f"{chemin.name} / {fiche['code']} : famille inconnue {fiche['famille']!r}"
            )
        if fiche.get("etage") not in ETAGES:
            raise ValueError(
                f"{chemin.name} / {fiche['code']} : étage inconnu {fiche.get('etage')!r}"
            )
        blocs = _blocs_de_la_fiche(fiche, chemin, racine, renvois)
        return Regime(
            code=fiche["code"],
            nom=fiche["nom"],
            famille=fiche["famille"],
            etage=fiche["etage"],
            source_id=fiche.get("source_id", ""),
            fiabilite=Fiabilite.depuis_texte(fiche["fiabilite"]),
            creation=int(fiche["creation"]),
            fermeture=None if fiche.get("fermeture") is None else int(fiche["fermeture"]),
            extinction=None if fiche.get("extinction") is None else int(fiche["extinction"]),
            succede_a=tuple(fiche.get("succede_a") or ()),
            integre_dans=fiche.get("integre_dans"),
            population=" ".join((fiche.get("population") or "").split()),
            hors_repartition=bool(fiche.get("hors_repartition", False)),
            **blocs,
            duree_reprise_par=tuple(fiche.get("duree_reprise_par") or ()),
            repartition_depuis=(None if fiche.get("repartition_depuis") is None
                                else int(fiche["repartition_depuis"])),
        )

    # -- accès ---------------------------------------------------------------

    def __getitem__(self, code: str) -> Regime:
        if code not in self._regimes:
            raise KeyError(
                f"régime inconnu : {code!r}. Régimes disponibles : "
                + ", ".join(sorted(self._regimes))
            )
        return self._regimes[code]

    def __contains__(self, code: str) -> bool:
        return code in self._regimes

    def __iter__(self):
        return iter(self._regimes.values())

    def __len__(self) -> int:
        return len(self._regimes)

    @cached_property
    def codes(self) -> tuple[str, ...]:
        return tuple(sorted(self._regimes))

    def en_repartition(self) -> tuple[Regime, ...]:
        return tuple(r for r in self if not r.hors_repartition)

    def ouverts(self, annee: int) -> tuple[Regime, ...]:
        return tuple(r for r in self if r.ouvert(annee))

    def resoudre_succession(self, code: str, annee: int) -> str:
        """Suit la chaîne d'absorption jusqu'au régime réellement compétent.

        Exemple : ``organic`` en 2010 renvoie ``rsi`` ; en 2020, ``regime_general``.
        """
        vu = {code}
        courant = self[code]
        while courant.extinction is not None and annee >= courant.extinction:
            suivant = courant.integre_dans
            if suivant is None or suivant in vu:
                break
            vu.add(suivant)
            courant = self[suivant]
        return courant.code


# ---------------------------------------------------------------------------
# L'inventaire : tous les régimes, calculés ou non
# ---------------------------------------------------------------------------

#: Ce que le dépôt sait faire d'un régime de l'inventaire.
COUVERTURES = ("modelise", "partiel", "a_modeliser", "prestation", "routage", "hors_champ")
#: Les couvertures d'un régime que le modèle calcule : il est au catalogue.
COUVERTURES_CALCULEES = ("modelise", "partiel")


@dataclass(frozen=True)
class RegimeInventaire:
    """Une ligne de ``data/reference/regimes/inventaire.yaml``, que
    ``scripts/construire_inventaire.py`` fabrique depuis les fichiers de régimes
    (voir :func:`lignes_d_inventaire`).

    Le catalogue ne connaît que les régimes qu'il calcule ; l'inventaire les
    nomme tous — vivants, disparus, et ceux qu'on ne calculera pas — avec,
    pour chacun, ce qui manque au dépôt. Un régime ``modelise`` ou ``partiel``
    a une fiche au catalogue sous le même code ; ``a_modeliser`` et
    ``hors_champ`` n'en ont pas, et disent pourquoi. ``prestation`` est servie
    pour un temps à côté de la pension (``moteur/js/droit/temporaire.js``), sans
    barème ni cotisation au catalogue. ``routage`` est la ligne
    qui n'est pas un régime mais une AFFILIATION — l'élu local à l'Ircantec,
    le micro-social — : un statut du catalogue la porte, et ``manque`` dit
    ce que ce statut ne lit pas encore.
    """

    code: str
    nom: str
    famille: str
    population: str
    creation: int | None
    fermeture: int | None
    extinction: int | None
    succede_a: tuple[str, ...]
    integre_dans: str | None
    couverture: str
    statuts: tuple[str, ...]
    textes: tuple[dict, ...]
    manque: str
    raison_hors_champ: str
    #: Les organismes qui gèrent le régime, codes de ``_gestionnaires.yaml`` :
    #: celui d'aujourd'hui, ou le dernier qui l'a géré en propre ; vide quand
    #: aucune source du dépôt ne le nomme.
    gestionnaires: tuple[str, ...] = ()

    @property
    def au_catalogue(self) -> bool:
        return self.couverture in COUVERTURES_CALCULEES

    def dictionnaire(self) -> dict:
        return {
            "code": self.code,
            "nom": self.nom,
            "famille": self.famille,
            "population": self.population,
            "creation": self.creation,
            "fermeture": self.fermeture,
            "extinction": self.extinction,
            "succede_a": list(self.succede_a),
            "integre_dans": self.integre_dans,
            "couverture": self.couverture,
            "statuts": list(self.statuts),
            "textes": [dict(t) for t in self.textes],
            "manque": self.manque,
            "raison_hors_champ": self.raison_hors_champ,
            "gestionnaires": list(self.gestionnaires),
        }


@dataclass(frozen=True)
class Gestionnaire:
    """Un organisme qui gère des régimes : une caisse, un service, un fonds.

    ``operateur`` est l'organisme à qui il confie sa gestion — la Caisse des
    dépôts gère la CNRACL ; ``collectif`` dit qu'il nomme un ensemble
    d'organismes, les caisses communales d'avant 1945 par exemple.
    """

    code: str
    nom: str
    operateur: str | None = None
    collectif: bool = False
    note: str = ""
    #: L'année où l'organisme naît, et le texte qui le crée ; ``None`` quand
    #: le dépôt ne l'a pas (la page prend alors les dates de ses régimes).
    creation: dict | None = None
    #: L'année où il disparaît, et le texte qui le supprime.
    fin: dict | None = None
    #: Sans date à lui, pourquoi il garde celles de ses régimes : un ensemble
    #: de caisses, une caisse d'employeur, un texte fondateur que le dépôt
    #: n'a pas (action 193, 7 décembre 2026).
    dates_de_ses_regimes: str = ""
    #: Ce qu'il est (constat du 7 décembre 2026, action 196) : une caisse, ou
    #: un ensemble de caisses (``collectif``), l'État, un opérateur qui gère
    #: pour d'autres (la Caisse des dépôts), une fédération d'institutions
    #: (l'Agirc, l'Arrco), un employeur qui sert lui-même les pensions.
    nature: str = "caisse"
    #: Ses codes dans ``effectifs_retraites.csv``, l'enquête annuelle de la
    #: DREES auprès des caisses ; vide, elle ne le publie pas.
    drees: tuple[str, ...] = ()
    #: Vrai pour une section de la CNAVPL (et la CREA), que la DREES ne compte
    #: pas à part et que son recueil statistique dénombre, sous le même code
    #: (``effectifs_sections_cnavpl.csv``).
    section_cnavpl: bool = False


#: Les natures d'organisme ; la page des caisses les nomme (`pages.js`).
NATURES_D_ORGANISME = ("caisse", "ensemble", "etat", "operateur", "federation", "employeur")


def _date_d_organisme(chemin: Path, code: str, valeur) -> dict | None:
    if valeur is None:
        return None
    if set(valeur) != {"annee", "texte"}:
        raise ValueError(f"{chemin.name} / {code} : une date porte `annee` et `texte`")
    return {"annee": int(valeur["annee"]), "texte": " ".join(str(valeur["texte"]).split())}


def _nature(chemin: Path, code, champs: dict) -> str:
    """La nature d'un organisme : un ensemble quand il est ``collectif``, une
    caisse quand le référentiel ne dit rien d'autre."""
    defaut = "ensemble" if champs.get("collectif") else "caisse"
    nature = str(champs.get("nature") or defaut)
    if nature not in NATURES_D_ORGANISME:
        raise ValueError(f"{chemin.name} / {code} : nature inconnue {nature!r}")
    if (nature == "ensemble") != bool(champs.get("collectif")):
        raise ValueError(f"{chemin.name} / {code} : un ensemble, et lui seul, est `collectif`")
    return nature


def charger_gestionnaires(racine: Path) -> dict[str, Gestionnaire]:
    """Le référentiel des organismes, ``reference/regimes/_gestionnaires.yaml``."""
    chemin = racine / "reference" / "regimes" / "_gestionnaires.yaml"
    organismes: dict[str, Gestionnaire] = {}
    for code, champs in (charger_yaml(chemin).get("gestionnaires") or {}).items():
        inconnus = set(champs) - {"nom", "operateur", "collectif", "note", "creation", "fin",
                                  "dates_de_ses_regimes", "nature", "drees", "section_cnavpl"}
        if inconnus:
            raise ValueError(f"{chemin.name} / {code} : champs inconnus {sorted(inconnus)}")
        organismes[str(code)] = Gestionnaire(
            code=str(code),
            nom=" ".join(str(champs["nom"]).split()),
            operateur=champs.get("operateur"),
            collectif=bool(champs.get("collectif", False)),
            note=" ".join(str(champs.get("note") or "").split()),
            creation=_date_d_organisme(chemin, code, champs.get("creation")),
            fin=_date_d_organisme(chemin, code, champs.get("fin")),
            dates_de_ses_regimes=" ".join(str(champs.get("dates_de_ses_regimes") or "").split()),
            nature=_nature(chemin, code, champs),
            drees=tuple(champs.get("drees") or ()),
            section_cnavpl=bool(champs.get("section_cnavpl", False)),
        )
    return organismes


def _gestionnaires(valeur) -> tuple[str, ...]:
    if valeur is None:
        return ()
    return (str(valeur),) if isinstance(valeur, str) else tuple(str(v) for v in valeur)


def _annee(valeur) -> int | None:
    return None if valeur is None else int(valeur)


def charger_inventaire(racine: Path) -> tuple[RegimeInventaire, ...]:
    """L'inventaire, dans l'ordre du fichier, validé champ par champ."""
    chemin = racine / "reference" / "regimes" / "inventaire.yaml"
    contenu = charger_yaml(chemin)
    lignes: list[RegimeInventaire] = []
    codes: set[str] = set()
    for fiche in contenu.get("inventaire", []):
        manquants = {"code", "nom", "famille", "population", "couverture",
                     "statuts", "textes"} - set(fiche)
        if manquants:
            raise ValueError(
                f"{chemin.name} / {fiche.get('code', '?')} : champs manquants "
                f"{sorted(manquants)}"
            )
        code = str(fiche["code"])
        if code in codes:
            raise ValueError(f"{chemin.name} : code dupliqué {code}")
        codes.add(code)
        if fiche["famille"] not in FAMILLES:
            raise ValueError(f"{chemin.name} / {code} : famille inconnue {fiche['famille']!r}")
        if fiche["couverture"] not in COUVERTURES:
            raise ValueError(
                f"{chemin.name} / {code} : couverture inconnue {fiche['couverture']!r}"
            )
        if fiche["couverture"] == "routage" and not fiche.get("statuts"):
            raise ValueError(
                f"{chemin.name} / {code} : une ligne `routage` doit nommer son statut"
            )
        textes = tuple(
            {"reference": str(t["reference"]), "id": t.get("id")}
            for t in fiche["textes"] or ()
        )
        if not textes:
            raise ValueError(f"{chemin.name} / {code} : aucun texte de référence")
        lignes.append(RegimeInventaire(
            code=code,
            nom=str(fiche["nom"]),
            famille=str(fiche["famille"]),
            population=" ".join(str(fiche["population"]).split()),
            creation=_annee(fiche.get("creation")),
            fermeture=_annee(fiche.get("fermeture")),
            extinction=_annee(fiche.get("extinction")),
            succede_a=tuple(fiche.get("succede_a") or ()),
            integre_dans=fiche.get("integre_dans"),
            couverture=str(fiche["couverture"]),
            statuts=tuple(fiche["statuts"] or ()),
            textes=textes,
            manque=" ".join(str(fiche.get("manque") or "").split()),
            raison_hors_champ=" ".join(str(fiche.get("raison_hors_champ") or "").split()),
            gestionnaires=_gestionnaires(fiche.get("gestionnaire")),
        ))
    if not lignes:
        raise ValueError(f"aucun régime dans {chemin}")
    return tuple(lignes)


def sections_d_inventaire(racine: Path) -> dict[str, str]:
    """Les sections de l'inventaire, dans son ordre : leur code, et leur titre."""
    schema = charger_yaml(racine / "reference" / "regimes" / "_schema.yaml")
    return dict(schema["champs_regime"]["inventaire"]["champs"]["section"]["valeurs"])


def lignes_d_inventaire(racine: Path) -> list[tuple[str, dict]]:
    """Les lignes de l'inventaire, faites des fichiers de régimes : (section, ligne).

    C'est la vue que ``scripts/construire_inventaire.py`` écrit dans
    ``inventaire.yaml`` : section par section, dans l'ordre des rangs. Le nom
    est celui de la ligne quand elle le raccourcit, celui du régime sinon ; la
    population, la famille, les dates et la lignée sont toujours ceux du régime,
    qui ne les écrit qu'une fois.
    """
    sections = list(sections_d_inventaire(racine))
    places: dict[tuple[int, int], str] = {}
    lignes: list[tuple[tuple[int, int], str, dict]] = []
    for chemin, fiche in fichiers_de_regimes(racine):
        bloc = fiche["inventaire"]
        if bloc.get("section") not in sections:
            raise ValueError(f"{chemin.name} : section d'inventaire inconnue "
                             f"{bloc.get('section')!r}")
        if type(bloc.get("rang")) is not int:
            raise ValueError(f"{chemin.name} : rang d'inventaire manquant, ou qui "
                             "n'est pas un entier")
        place = (sections.index(bloc["section"]), bloc["rang"])
        if place in places:
            raise ValueError(f"{chemin.name} : rang {bloc['rang']} de la section "
                             f"{bloc['section']} déjà pris par {places[place]}")
        places[place] = fiche["code"]
        ligne = {
            "code": fiche["code"],
            "nom": bloc.get("nom", fiche.get("nom")),
            "famille": fiche.get("famille"),
            "population": fiche.get("population"),
        }
        for champ in ("creation", "fermeture", "extinction", "succede_a", "integre_dans"):
            ligne[champ] = fiche.get(champ)
        for champ in ("gestionnaire", "couverture", "statuts", "textes", "manque",
                      "raison_hors_champ"):
            if champ in bloc:
                ligne[champ] = bloc[champ]
        if "textes" in ligne:
            # `fiche` ne regarde que la page du site.
            ligne["textes"] = [{cle: texte[cle] for cle in ("reference", "id") if cle in texte}
                               for texte in ligne["textes"]]
        lignes.append((place, bloc["section"], ligne))
    return [(section, ligne) for _, section, ligne in sorted(lignes, key=lambda l: l[0])]


# ---------------------------------------------------------------------------
# Le calendrier des réformes et les articles pivots
# ---------------------------------------------------------------------------

#: Drapeaux d'une période qui lisent un paramètre à la génération plutôt
#: qu'à l'année : ce sont eux qui peuvent « absorber » une réforme sans
#: qu'une période nouvelle commence.
DRAPEAUX_PAR_GENERATION = (
    "duree_requise_par_generation",
    "age_ouverture_par_generation",
    "age_taux_plein_par_generation",
    # La table d'âges d'une section se lit à la génération, comme les deux
    # drapeaux qui précèdent.
    "age_table",
    "decote_par_generation",
    "duree_proratisation_par_generation",
    "salaire_reference_par_generation",
    # Pas un drapeau par génération, mais un barème DATÉ : une période qui le
    # porte lit le taux de chaque trimestre de surcote à sa date, et absorbe
    # donc les changements de taux sans coupure.
    "surcote_bareme",
    # De même la fiche datée de la majoration après un âge.
    "majoration_apres_age",
    # De même la fiche datée de l'anticipation, dont les seuils changent au
    # jour de la date d'effet.
    "regles_de_l_anticipation",
    # De même la fiche datée du salaire annuel moyen : une période qui y
    # renvoie lit la version de la date d'effet de chaque pension.
    "regles_du_salaire_annuel_moyen",
)


@dataclass(frozen=True)
class Reforme:
    """Une ligne de ``data/reference/legislation/reformes.yaml``."""

    code: str
    date: str
    annee: int
    texte: dict
    parametres: tuple[str, ...]
    regimes: tuple[str, ...]
    absorbee_par: tuple[str, ...]
    non_appliquee: dict[str, str]


def charger_reformes(racine: Path) -> tuple[Reforme, ...]:
    chemin = racine / "reference" / "legislation" / "reformes.yaml"
    contenu = charger_yaml(chemin)
    reformes: list[Reforme] = []
    codes: set[str] = set()
    for fiche in contenu.get("reformes", []):
        manquants = {"code", "date", "texte", "parametres", "regimes"} - set(fiche)
        if manquants:
            raise ValueError(f"{chemin.name} / {fiche.get('code', '?')} : {sorted(manquants)}")
        code = str(fiche["code"])
        if code in codes:
            raise ValueError(f"{chemin.name} : réforme dupliquée {code}")
        codes.add(code)
        date = str(fiche["date"])
        if len(date) < 4 or not date[:4].isdigit():
            raise ValueError(f"{chemin.name} / {code} : date illisible {date!r}")
        absorbee = tuple(fiche.get("absorbee_par") or ())
        inconnus = set(absorbee) - set(DRAPEAUX_PAR_GENERATION)
        if inconnus:
            raise ValueError(f"{chemin.name} / {code} : drapeaux inconnus {sorted(inconnus)}")
        reformes.append(Reforme(
            code=code,
            date=date,
            annee=int(date[:4]),
            texte={"reference": str(fiche["texte"]["reference"]),
                   "id": fiche["texte"].get("id")},
            parametres=tuple(fiche["parametres"] or ()),
            regimes=tuple(fiche["regimes"] or ()),
            absorbee_par=absorbee,
            non_appliquee={
                str(k): " ".join(str(v).split())
                for k, v in (fiche.get("non_appliquee") or {}).items()
            },
        ))
    if not reformes:
        raise ValueError(f"aucune réforme dans {chemin}")
    return tuple(sorted(reformes, key=lambda r: r.date))


@dataclass(frozen=True)
class Pivot:
    """Un article de code ou de décret qui porte un paramètre d'une fiche."""

    texte: str
    num: str
    parametres: tuple[str, ...]


def charger_pivots(racine: Path) -> tuple[dict[str, tuple[Pivot, ...]], dict[str, str]]:
    """Rend (pivots par régime, raison ``hors_legi`` par régime)."""
    chemin = racine / "reference" / "regimes" / "pivots.yaml"
    contenu = charger_yaml(chemin)
    pivots: dict[str, tuple[Pivot, ...]] = {}
    hors_legi: dict[str, str] = {}
    for code, valeur in (contenu.get("pivots") or {}).items():
        if isinstance(valeur, dict) and "hors_legi" in valeur:
            hors_legi[str(code)] = " ".join(str(valeur["hors_legi"]).split())
            pivots[str(code)] = ()
            continue
        if not isinstance(valeur, list) or not valeur:
            raise ValueError(f"{chemin.name} / {code} : ni pivots ni raison hors_legi")
        pivots[str(code)] = tuple(
            Pivot(texte=str(p["texte"]), num=str(p.get("num") or ""),
                  parametres=tuple(p.get("parametres") or ()))
            for p in valeur
        )
    return pivots, hors_legi


def reformes_non_portees(catalogue: "CatalogueRegimes",
                         reformes: tuple[Reforme, ...],
                         tolerance: int = 1) -> list[tuple[str, str, str]]:
    """Les couples (réforme, régime) que la fiche ne porte ni ne déclare.

    Une réforme est PORTÉE par une fiche si une ligne de cotisation commence
    l'année d'effet à ``tolerance`` près — ou une ligne de liquidation, quand
    la réforme ne touche pas la cotisation —, ou si une ligne de liquidation en
    vigueur cette année-là lève un des drapeaux qui l'absorbent, ou si le
    régime est déclaré dans ``non_appliquee`` avec sa raison. Un régime
    qu'aucune ligne de cotisation ne couvre à la date — pas encore créé, déjà
    éteint — n'est pas concerné. Rend une liste de (code réforme, code
    régime, diagnostic).
    """
    manques: list[tuple[str, str, str]] = []
    for reforme in reformes:
        for code in reforme.regimes:
            if code not in catalogue:
                continue
            if code in reforme.non_appliquee:
                continue
            regime = catalogue[code]
            actives = tranches_de_l_annee(regime.cotisation, reforme.annee)
            if not actives:
                continue
            coupures = [l["du"] for l in regime.cotisation]
            if "taux_cotisation_retraite" not in reforme.parametres:
                coupures += [int(l["du"][:4]) for l in regime.liquidation]
            coupee = any(abs(annee - reforme.annee) <= tolerance for annee in coupures)
            if coupee:
                continue
            debut, fin = f"{reforme.annee:04d}-01-01", f"{reforme.annee + 1:04d}-01-01"
            absorbee = any(ligne.get(drapeau, False)
                           for ligne in regime.liquidation
                           if ligne["du"] < fin and (ligne["au"] is None or debut < ligne["au"])
                           for drapeau in reforme.absorbee_par)
            if absorbee:
                continue
            debuts = sorted({l["du"] for l in actives})
            manques.append((reforme.code, code,
                            f"période(s) active(s) depuis {debuts} sans coupure en "
                            f"{reforme.annee} ni drapeau {list(reforme.absorbee_par) or '—'}"))
    return manques
