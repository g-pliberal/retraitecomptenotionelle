"""Le coût des six systèmes : ce qu'il a été depuis 1959, ce qu'il serait d'ici 2070.

Le modèle calcule des pensions individuelles. Ce module en tire une grandeur
collective, en deux temps qui n'ont pas le même statut et qu'il ne faut jamais
confondre.

LE PASSÉ — ce qui a été payé, et ce que les autres systèmes auraient coûté
--------------------------------------------------------------------------
    coût du système S en t = dépense OBSERVÉE en t × (masse S / masse actuelle)

La dépense observée vient de la DREES et n'est pas modélisée. Seul le RAPPORT
l'est : la moyenne des écarts de pension entre systèmes, pondérée par le poids
de chaque génération dans la masse de l'année. Un rapport est bien plus robuste
qu'un niveau — les erreurs de niveau du scénario 1, qui est l'étalon, se
retrouvent au dénominateur et s'annulent en grande partie.

L'AVENIR — ce que chaque système coûterait, de 2025 à 2070
-----------------------------------------------------------
La même formule, à un mot près : la dépense observée est remplacée par la
dépense que le modèle produit lui-même, ANCRÉE sur la dernière année publiée.

    coût du système S en t = ancrage × masse S en t
    ancrage = dépense de répartition observée en 2024 ÷ masse actuelle en 2024

Les deux expressions coïncident EXACTEMENT en 2024 — c'est la définition de
l'ancrage —, si bien que les courbes ne sautent pas au passage. Ce qui les fait
bouger après 2024 est ce qui doit les faire bouger : la pyramide des âges de
l'INSEE, et les pensions que chaque génération acquiert sous chaque système.

CE QUI PÈSE COMBIEN
-------------------
Le poids d'une génération une année donnée est son EFFECTIF RÉEL, lu dans les
projections de population de l'INSEE — observées jusqu'en 2023, projetées
ensuite. Le dépôt supposait auparavant toutes les générations de même taille ;
le baby-boom dément cette hypothèse d'un tiers, et elle interdisait toute
projection. Chaque génération de la grille en représente cinq : son poids est
l'effectif des cinq classes d'âge correspondantes, chacune partie l'année que
le droit de sa génération lui donne (:func:`_departs`), avec la pension de la
génération simulée.

CE QUE CHAQUE CAS TYPE PÈSE
---------------------------
Les douze cas types ont longtemps pesé d'un poids ÉGAL, faute de source. Ils ne
décrivent pas la population française — il y a près de cent fois moins de
retraités à la SNCF qu'à la Cnav —, et le biais avait un sens connu : les
départs très précoces, que le notionnel pénalise le plus, étaient
surreprésentés, si bien que l'écart affiché était un plancher. Chaque cas type
porte désormais l'effectif des retraités de sa caisse, publié par la DREES et
lu année par année (``castypes.poids_effectifs``). L'ancienne convention reste
disponible — ``ponderation="egale"`` — pour dire de combien elle déplaçait les
résultats, ce qu'aucun argument ne remplace.

CE QUE CE MODULE NE FAIT TOUJOURS PAS
-------------------------------------
1. **Un effectif de caisse n'est pas un effectif de personnes.** Un
   polypensionné compte dans chacune de ses caisses ; la pondération
   surreprésente donc les régimes dont les affiliés ont typiquement aussi une
   carrière au régime général. Le biais est l'inverse de celui de l'ancienne
   convention, et beaucoup plus petit.
2. **Le taux d'emploi et le taux de couverture sont supposés constants.** Le
   modèle compte des générations, non des cotisants : il suppose que la même
   proportion de chaque génération perçoit une pension, et que la carrière type
   ne change pas. La montée de l'activité féminine, elle, a déjà eu lieu ;
   c'est vers le passé que l'hypothèse est la plus fausse.
3. **Aucune règle de pilotage.** Un système notionnel réel porte un coefficient
   d'équilibre qui ajusterait toutes les pensions par un même facteur. Ce
   module CALCULE désormais ce facteur — voir ci-dessous —, mais il ne
   l'APPLIQUE pas : les courbes de coût restent celles d'un système qui ne se
   pilote pas. Le facteur étant commun, l'appliquer déplacerait les niveaux
   sans toucher aux écarts entre carrières.
4. **La grille s'arrête à 2,2 fois le salaire moyen.** Le plus haut des cas
   types est le cadre du privé ; le simulateur, lui, va jusqu'à dix fois
   le salaire moyen. Une règle qui ne mord qu'au-dessus de la grille ne
   déplace donc RIEN ici, ni en dépense ni en recette — le déplafonnement de
   l'assiette du 20 septembre 2026 a laissé coût, solde et coefficients
   identiques au centime, faute de quelqu'un pour être concerné.
5. **Les recettes réagissent sur deux points, et sur deux seulement.** Le
   solde ci-dessous confronte le coût de chaque système aux ressources du
   système actuel, corrigées de ce que le système en question ne peut pas
   encaisser.

   LA RECETTE SUIT LE DROIT. Ce que la branche famille et le fonds de
   solidarité vieillesse versent pour des droits que les scénarios notionnels
   ne servent pas — majorations pour enfants, minimum vieillesse — leur est
   RETIRÉ, année par année là où on le connaît (2013-2024), à part constante
   des ressources ailleurs. Ce qu'ils COTISENT au nom des parents au foyer, des
   chômeurs et des malades leur reste : le compte le crédite.

   LA RECETTE SUIT LE TAUX. Le scénario 6 remplace tous les taux par 18 % à
   compter de la bascule : sa part COTISÉE des ressources est multipliée par le
   rapport de ce que ce taux prélève sur les carrières de la grille à ce que le
   droit en vigueur y prélève. Ce rapport vaut 0,62 une fois la bascule passée,
   c'est-à-dire un taux moyen de 29 % aujourd'hui, et il ne bouge plus ensuite.
   Aucun autre scénario n'y touche : les scénarios 2 à 5 changent ce qui est
   PORTÉ AU COMPTE, non ce qui est PRÉLEVÉ, et l'employeur verse sa part dans
   tous les cas.

   Ce qui ne réagit toujours pas : les ressources NON cotisées — impôts et
   taxes affectés, subventions d'équilibre, un quart du total — reconduites
   telles quelles faute que le programme dise ce qu'il en ferait, ce qui est
   l'hypothèse la plus favorable au scénario 6 ; et les réserves financières
   des régimes, que le COR chiffre à part, le solde disant le flux et jamais le
   stock.

LE SOLDE, ET NON LE COÛT
-------------------------
Un coût n'est pas un solde : un système qui coûterait quatre fois moins
servirait quatre fois moins, ce qui est une autre affaire. Le second terme du
bilan vient du COR, seul à consolider dépenses ET ressources du système de
retraite sur un même périmètre (``donnees/equilibre.py`` dit pourquoi ce n'est
pas la DREES). De là, deux grandeurs par système et par année :

    ressources de S = ressources cotisées × rapport de recette de S
                      + ressources non cotisées
                      − recette non acquise (S notionnel)
    solde du système S = ressources de S − dépenses du COR × rapport S
    coefficient d'équilibre de S = ressources de S ÷ (dépenses × rapport S)

Le coefficient est le facteur par lequel il faudrait multiplier TOUTES les
pensions du système S pour que l'année tombe juste. Il vaut un quand le système
s'équilibre, moins de un quand il faut rogner. Pour le système actuel, dont le
rapport vaut un par construction et qui encaisse tout, il redonne exactement le
solde publié par le COR : c'est ce qui dit que le raccord ne triche pas. La
recette non acquise est ce que ``donnees/equilibre.py`` appelle ainsi : ce que
la CNAF et le fonds de solidarité vieillesse versent pour des droits qu'aucun
scénario notionnel ne sert, un peu plus d'un point de PIB.

Le périmètre du COR n'est pas celui de la dépense observée plus haut — 13,86 %
du PIB en 2024 contre 13,59 % pour la répartition obligatoire de la DREES. Rien
n'est mélangé pour autant : le RAPPORT du modèle est sans dimension, et c'est
la seule chose qu'on emprunte à une série pour l'appliquer à l'autre.
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Callable, Collection, Iterable, Mapping, NamedTuple, Sequence

from . import calage_cohortes, pont
from .config import ModeIndexation
from .castypes import (
    GRILLE_DU_COUT,
    VARIANTES_LIQUIDATION,
    CasType,
    exiger_le_portage,
    poids_effectifs,
    poids_egaux,
    primes_projetees_en_donnees,
)
from .donnees.assiette import AssietteActivite
from .donnees.chargement import Fiabilite, SerieAnnuelle, dans_un_instantane
from .donnees.depenses import GROUPES_DES_COMPTES, DepensesRetraite
from .donnees.distribution import (
    DistributionPensions,
    part_femmes as part_femmes_distribution,
)
from .donnees.taux import CourbeTauxSansRisque
from .donnees.effectifs import EffectifsRetraites
from .donnees.equilibre import (
    GROUPES_DU_MODELE,
    ORGANISMES,
    POSTES,
    ComptesRetraite,
    DecompositionDepense,
)
from .donnees.lvt import TaxeTerrain
from .donnees.tva import AssietteTva, TvaGardee
from .effet_retour import EffetRetour, EffetRetourAnnuel
from .integration_complementaires import CotisationsAPart
from .donnees.population import (CarrieresIncompletes, CohortesServies, Population,
                                 effectif_de_l_annee)
from .noyau import univers as univers_de_droit
from .revalorisation_servie import RevalorisationServie
from .reversion_gardee import StockDeReversion
from .donnees.minimum_vieillesse import MinimumVieillesse
from .donnees.simulateur import SimulateurDeDonnees
from .somme import somme_ordonnee

if TYPE_CHECKING:
    from .comportements import Depart
    from .indexation_programme import IndexationLiberale

#: Les six systèmes, dans l'ordre du tableau de comparaison. Ce sont les
#: attributs de ``Comparaison`` ; « actuel » est l'étalon et le dénominateur.
SCENARIOS: tuple[tuple[str, str], ...] = (
    ("actuel", "1. Système actuel"),
    ("notionnel_retroactif", "2. Notionnel rétroactif, part salariale"),
    ("notionnel_prospectif", "3. Notionnel dès la bascule, part salariale"),
    ("notionnel_retroactif_employeur", "4. Notionnel rétroactif, avec la part patronale"),
    ("notionnel_prospectif_employeur", "5. Notionnel dès la bascule, avec la part patronale"),
    ("notionnel_liberal", "6. Notionnel rétroactif, taux unique de 18 %, garantie vieillesse"),
)

#: La part du scénario 6 que l'IMPÔT finance : la garantie vieillesse, portée
#: à part de la pension contributive. Ce n'est pas un système, c'est une
#: composante d'un système — elle a sa masse et son rapport comme les autres,
#: pour que la page puisse dire ce que le scénario 6 demande aux cotisations
#: et ce qu'il demande au contribuable, mais elle n'entre dans aucun tableau
#: de comparaison comme une ligne à part entière.
COMPOSANTE_GARANTIE = "garantie_vieillesse_liberal"

#: Ce que la garantie REGARDE, cas type par cas type : la pension contributive
#: du scénario 6 et la rente du pilier capitalisé, comptées à partir de
#: soixante-cinq ans et revalorisées jusqu'à l'année. Ce n'est ni un système ni
#: une composante, et aucun tableau ne l'affiche : c'est la masse par laquelle
#: la distribution des pensions est DÉPLACÉE avant qu'on lui applique le
#: plancher — voir :class:`GarantieDistribution`.
RESSOURCES_GARANTIE = "ressources_garantie_liberal"

#: Les clés de la grille qui suivent la carrière de la PROPOSITION, et donc sa
#: date de départ : le scénario 6 et ce que sa garantie regarde. Son âge légal
#: de 65 ans peut les faire liquider après les autres
#: (:meth:`Pensionne.volet`).
CLES_LIBERALES: frozenset[str] = frozenset({"notionnel_liberal", RESSOURCES_GARANTIE})

#: Tout ce que la grille des cas types sait calculer : les six systèmes, et
#: les ressources que la garantie regarde.
CLES_CAS_TYPES: tuple[str, ...] = tuple(scenario for scenario, _ in SCENARIOS) + (
    RESSOURCES_GARANTIE,
)

#: Tout ce qui a un RAPPORT à la masse du système actuel : les six systèmes,
#: et la composante. La composante n'est pas calculée sur la grille — une
#: allocation différentielle ne se lit pas sur treize carrières — mais sur la
#: distribution des pensions, et son rapport est écrit après coup.
CLES_MASSES: tuple[str, ...] = tuple(scenario for scenario, _ in SCENARIOS) + (
    COMPOSANTE_GARANTIE,
)

#: Les deux BARÈMES DE PRÉLÈVEMENT dont une masse de cotisations est calculée.
#: Ils ne sont que deux parce qu'un seul scénario change ce qui est PRÉLEVÉ :
#: le 6, qui remplace tous les taux par 18 % à compter de la bascule. Les
#: scénarios 2 à 5 changent ce qui est PORTÉ AU COMPTE — la part salariale
#: seule, ou les deux parts — et non ce que la paie supporte : l'employeur
#: verse toujours sa part, elle finance toujours le système, et elle n'ouvre
#: simplement plus de droit à celui qui la voit passer. Confondre les deux
#: ferait dire au scénario 2 qu'il encaisse un tiers de moins, ce qui serait
#: faux.
TAUX_REELS = "taux_reels"
CLES_RECETTES: tuple[str, ...] = (TAUX_REELS, "notionnel_liberal")

#: Les REVENUS D'ACTIVITÉ de la grille, sous les âges du droit en vigueur et
#: sous ceux de la proposition. Ils ne diffèrent que par les années que l'âge
#: légal de 65 ans fait travailler en plus (``Parametres.age_legal_liberal``),
#: et leur rapport est de combien la proposition ÉLARGIT l'assiette que le COR
#: projette aux âges d'aujourd'hui : voir ``SoldeAnnuel.facteur_assiette``.
ASSIETTE_ACTUELLE = "assiette_actuelle"
ASSIETTE_LIBERALE = "assiette_liberale"
CLES_ASSIETTES: tuple[str, ...] = (ASSIETTE_ACTUELLE, ASSIETTE_LIBERALE)

#: Les deux façons d'établir la recette du scénario 6, et elles ne posent pas
#: la même question.
#:
#: ``assiette`` applique son taux de 18 % à l'ASSIETTE MESURÉE des revenus
#: d'activité, et lui retire les impôts et taxes affectés. C'est la convention
#: du programme, et elle tient en une phrase : un compte notionnel ne crédite
#: que ce qui est assis sur un revenu d'activité, et un impôt affecté n'ouvre
#: de droit à personne.
#:
#: ``rapport`` est l'ancienne convention, gardée pour mesurer ce qu'elle
#: valait : elle multipliait la part cotisée des ressources OBSERVÉES par le
#: rapport de deux taux LÉGAUX, et ne retirait aucun des trois postes non
#: contributifs. Elle est donc, depuis septembre 2026, un repère d'avant les
#: décisions du programme, et non une variante de leur calcul.
CONVENTION_ASSIETTE = "assiette"
CONVENTION_RAPPORT = "rapport"
CONVENTIONS_RECETTE: tuple[str, ...] = (CONVENTION_ASSIETTE, CONVENTION_RAPPORT)

#: CE QUE LES SCÉNARIOS NOTIONNELS FONT DE LA RÉVERSION, et il fallait le dire.
#:
#: Le modèle ne calcule aucune pension de réversion : elle concerne le conjoint
#: survivant et non l'assuré, et ``config.py`` la range depuis toujours parmi
#: les droits que l'étalon lui-même ne sert pas. Le rapport de masses par
#: lequel un scénario fait réagir la dépense ne décrit donc que les droits
#: DIRECTS — et il s'appliquait pourtant à une base qui porte les deux, ce qui
#: revenait à recalculer à la baisse une réversion que personne n'avait
#: recalculée. ``part_droits_derives`` sépare les deux ; reste à dire ce que le
#: scénario fait de la seconde, et c'est une décision, pas un calcul.
#:
#: ``supprimee`` est la convention du dépôt depuis le 19 septembre 2026, et
#: elle n'est pas un choix de plus : elle est la RÈGLE DÉJÀ APPLIQUÉE aux
#: trente-huit autres lignes. Les scénarios 2 à 6 retirent tous les avantages
#: non contributifs — minimum contributif, trimestres gratuits, majorations
#: pour enfants, départ anticipé —, et l'inventaire du dépôt range la réversion
#: parmi eux depuis toujours : « non contributif au sens strict, la cotisation
#: de l'assuré ayant déjà été rendue par sa propre pension », et « de très
#: loin, la PREMIÈRE dépense non contributive du système ». La servir dans un
#: compte notionnel était donc l'exception non écrite, pas la règle. C'est le
#: chemin de la Suède, où un compte notionnel ne verse qu'à son titulaire.
#:
#: Ce que ces cinq scénarios mesurent est d'ailleurs cela même : ce qu'une
#: retraite composée UNIQUEMENT de part contributive représente. Une pension de
#: réversion n'en est pas.
#:
#: ``servie`` reste calculable. Ce n'est pas le chemin de l'Italie, qui sert
#: la réversion mais la TARIFE : son coefficient de transformation compte la
#: pension du survivant, 1,460 des 19,049 années de rente de son diviseur à
#: 65 ans (note technique du décret du 20 novembre 2024, tableau C.2), et la
#: pension directe en est d'autant plus basse. ``servie`` ajoute la réversion
#: d'aujourd'hui sans charger le diviseur : elle la donne. Elle a été la
#: convention du dépôt pendant quelques heures, le temps que le volet C sépare
#: les deux masses et que le programme tranche ; on la garde pour lire ce
#: qu'elle vaut, comme on garde ``convention_recette="rapport"``. La tarifer
#: comme l'Italie est un choix du programme (action 138).
#:
#: LE SCÉNARIO 1 SERT LA RÉVERSION DANS TOUS LES CAS, et aucune convention ne
#: le touche : il est le droit en vigueur, et le droit en vigueur la sert.
#: ``masse_du_scenario`` l'écrit en premier.
CONVENTION_REVERSION_SERVIE = "servie"
CONVENTION_REVERSION_SUPPRIMEE = "supprimee"
CONVENTIONS_REVERSION: tuple[str, ...] = (
    CONVENTION_REVERSION_SERVIE, CONVENTION_REVERSION_SUPPRIMEE,
)

#: LE SCÉNARIO 6 GARDE LES RÉVERSIONS DÉJÀ SERVIES JUSQU'À EXTINCTION, sous la
#: convention ``supprimee`` : le programme l'a décidé le 7 novembre 2026
#: (décisions 16 et 28 de ``proposition/docs/feuille_de_route_programme.md``). Avant la
#: bascule, il sert donc toute la réversion du droit actuel, puis la part du
#: stock qui vit encore (:mod:`.reversion_gardee`) ; les décès d'après la
#: bascule n'y ouvrent plus de réversion publique. Les scénarios 2 à 5, qui
#: montrent ce que l'on a cotisé, n'en servent aucune.
CLES_REVERSION_GARDEE: frozenset[str] = frozenset({"notionnel_liberal"})

#: LE BILAN, POSTE PAR POSTE. Le COR publie la structure des ressources du
#: système de retraite en sept lignes — cotisations, contribution d'équilibre,
#: subventions, impôts et taxes, transferts avec leurs « dont », produits
#: financiers, autres produits. ``SoldeAnnuel.postes_ressources`` rend la
#: même chose pour CHAQUE système, en part de PIB, en appliquant à chaque
#: poste la règle que ``ressources_de`` applique au total : les deux se
#: somment exactement, et un test le tient. Les six premiers codes sont ceux
#: de ``equilibre.POSTES`` ; un « dont » dit ce que les cotisations de la
#: proposition doivent aux caisses encore à part ; quatre ventilent le poste des
#: transferts par celui qui paie, et les suivants l'impôt : ce qu'en verse le
#: fonds de solidarité vieillesse, seule part de ce poste que le modèle sache
#: nommer au système actuel, la TVA à taux unique que la proposition y
#: affecterait (``Parametres.taux_tva_liberal``, une variante), la part de TVA
#: qui va déjà aux retraites, qu'elle garderait
#: (``Parametres.tva_des_retraites_gardee``, une variante aussi), et la recette
#: qu'elle y porte, son point de taxe sur la valeur du terrain (décision 80 du
#: programme).
POSTES_RESSOURCES: tuple[str, ...] = tuple(poste.code for poste in POSTES)
DONT_COTISATIONS: tuple[str, ...] = ("cotisations_au_dela",)
DONT_TRANSFERTS: tuple[str, ...] = (
    "transferts_famille", "transferts_chomage", "transferts_assurances", "transferts_autres",
)
DONT_IMPOTS: tuple[str, ...] = (
    "impots_solidarite", "impots_tva", "impots_tva_gardee", "impots_lvt", "impots_autres",
)

#: Ce qu'un système verse, en trois lignes que ``masse_du_scenario`` sépare
#: déjà sans les nommer : les pensions de droit direct, la garantie vieillesse
#: — financée par l'impôt, hors du compte des cotisants, et redite ici pour
#: que le tableau la montre —, les pensions de réversion. Les deux premières
#: font la dépense du système ; la garantie s'y ajoute pour mémoire.
POSTES_DEPENSES: tuple[str, ...] = (
    "droits_directs", "droits_derives", "garantie_vieillesse",
)

#: Première génération dont une liquidation puisse tomber après le début de la
#: répartition (1941) : née en 1880, elle liquide à 61 ans en 1941. En deçà, le
#: modèle refuse — à juste titre — de calculer quoi que ce soit.
PREMIERE_GENERATION = 1880

#: Dernière génération retenue. Née en 2020, elle porte les cohortes nées de
#: 2018 à 2022, dont le militaire, radié à 48 ans et demi, part de 2066 à 2070 :
#: les suivantes ne serviraient aucune pension avant l'horizon de la
#: projection, et la simulation serait payée pour rien. La grille s'arrêtait à
#: 2015, pour un départ au plus tôt à 52 ans (action 138, étape 3).
DERNIERE_GENERATION = 2020

#: Pas de la grille de générations. Cinq ans suffisent : le rapport varie de
#: moins d'un point d'une génération à la suivante, et le pas commande
#: directement le temps de calcul de la page. Chaque génération retenue
#: représente les cinq classes d'âge qui l'entourent, dont elle porte l'effectif.
PAS_GENERATIONS = 5

#: Dernière année que les projections de population de l'INSEE couvrent. C'est
#: elle qui borne l'avenir, et non une décision du dépôt.
HORIZON = 2070

#: Âge auquel le rapport de dépendance démographique compte les « vieux » —
#: celui de l'INSEE, qui le publie sous cette définition.
AGE_DEPENDANCE = 65


def generations() -> tuple[int, ...]:
    return tuple(range(PREMIERE_GENERATION, DERNIERE_GENERATION + 1, PAS_GENERATIONS))


#: Les deux pondérations possibles des cas types. ``effectifs`` est celle des
#: résultats affichés ; ``egale`` est l'ancienne convention, gardée pour mesurer
#: ce qu'elle valait.
PONDERATIONS: tuple[str, ...] = ("effectifs", "egale")

#: Les deux côtés d'un bilan, et l'effectif qui pèse un cas type de chaque
#: côté : ses RETRAITÉS pour une masse de pensions, ses COTISANTS pour une
#: masse de cotisations. Un même mode de pondération se lit des deux côtés.
COTE_RETRAITES = "retraites"
COTE_COTISANTS = "cotisants"
COTES: tuple[str, ...] = (COTE_RETRAITES, COTE_COTISANTS)

#: Les deux façons de dater le départ des cas types, reprises de ``castypes``.
#: ``droit`` est celle des résultats affichés ; ``absolu`` est l'ancienne, où
#: toutes les générations partaient à l'âge écrit dans la grille.
LIQUIDATIONS: tuple[str, ...] = VARIANTES_LIQUIDATION

#: Les deux façons de compter l'année où une cohorte part. ``janvier`` est
#: celle des résultats affichés : la grille fait naître ses cas types en
#: janvier, et chaque cohorte compte toute l'année de son départ, dans ses
#: têtes comme dans ses masses. ``toute_l_annee`` la fait naître toute
#: l'année, et ne compte que ce qui en est parti, au mois (:func:`_partie`,
#: :func:`_servie`) : elle n'existe que pour mesurer ce que la première
#: déplace (action 138, étape 3, note « les naissances de l'année »).
NAISSANCES_EN_JANVIER = "janvier"
NAISSANCES_TOUTE_L_ANNEE = "toute_l_annee"
NAISSANCES: tuple[str, ...] = (NAISSANCES_EN_JANVIER, NAISSANCES_TOUTE_L_ANNEE)


@dataclass(frozen=True)
class DroitLiquide:
    """Pension annuelle de répartition en euros constants à sa date d'effet."""

    regime: str
    annee: int
    mois: int
    montant: float

    def versement(self, annee: int, etale: bool, coefficient=None) -> float:
        """Montant servi cette année, aux dates d'effet de cette caisse."""
        if annee < self.annee:
            return 0.0
        if coefficient is not None:
            return self.montant * coefficient(self.regime, self.annee, self.mois, etale)
        return self.montant * (_servie(annee, self.annee, self.mois) if etale else
                               _prorata_liquidation(annee, self.annee, self.mois))


def _coefficients_verses(revalorisation: RevalorisationServie, annee: int):
    """Un même coefficient par calendrier pour les masses et leur ventilation."""
    @functools.cache
    def coefficient(regime: str, depart: int, mois: int | None = None,
                    etale: bool = False) -> float:
        if mois is None:
            return coefficient_servi({regime: 1.0}, revalorisation, depart, annee)
        if revalorisation.regime_convenu(regime) == "agirc_arrco":
            mensualites = revalorisation.service_agirc_arrco(regime, depart, mois, annee, etale)
            if mensualites is not None:
                return mensualites
        duree = (_servie(annee, depart, mois) if etale else
                 _prorata_liquidation(annee, depart, mois))
        return duree * coefficient(regime, depart)

    return coefficient


@dataclass(frozen=True)
class Pensionne:
    """Un couple (cas type, génération), et la pension qu'il perçoit."""

    #: Code du cas type : c'est par lui que le couple reçoit son poids.
    code: str
    generation: int
    #: Année de liquidation : avant elle, aucune pension n'est servie.
    annee_liquidation: int
    #: Pension annuelle en euros constants, par scénario. Celles du scénario 6
    #: et de ce que sa garantie regarde sont celles de :attr:`propre` ; les
    #: masses les lisent par :meth:`volet`, cohorte par cohorte.
    pensions: dict[str, float]
    #: La proposition telle que la génération de la grille la vit : sa date de
    #: départ, que l'âge légal de 65 ans peut reporter, et tout ce qui en
    #: dépend. Voir :class:`VoletLiberal`.
    propre: "VoletLiberal"
    #: La même, de l'AUTRE CÔTÉ DE LA BASCULE : pour les cohortes voisines que
    #: la bascule sépare de la génération de la grille. ``None`` quand aucune
    #: ne l'est, ou quand la grille part avant la bascule et que l'âge légal
    #: ne change rien à ce couple.
    autre: "VoletLiberal | None" = None
    #: L'année de bascule, qui dit de quel côté tombe chaque cohorte.
    bascule: int = 0
    #: Ce que cette carrière VERSE, année par année, sous le droit en vigueur,
    #: et ses revenus d'activité. En euros courants de chaque année : seul le
    #: rapport à ce que la proposition prélève est lu, et il est sans
    #: dimension. Ce que prélève la proposition est dans les volets.
    cotisations: dict[str, dict[int, float]] = field(default_factory=dict)
    #: La part de sa pension du scénario 1 que sert chaque régime, à la
    #: liquidation : chacun l'a revalorisée sous son texte, et celle des
    #: régimes en points dont le COR projette la valeur de service ne suit pas
    #: les prix (:func:`coefficient_servi`).
    parts_regimes: dict[str, float] = field(default_factory=dict)
    #: Ce que touche chacune de ses cinq cohortes, en part de la pension
    #: de la carrière de la grille, partie au taux plein, du
    #: ``-_DEMI_TRANCHE`` au ``+_DEMI_TRANCHE`` : les arrivées après 21 ans et
    #: les carrières incomplètes des natifs la raccourcissent
    #: (:class:`~retraite_notionnelle.donnees.population.CarrieresIncompletes`,
    #: action 147, étapes 11 et 14). Vide, la cohorte touche la pension entière.
    completudes: tuple[float, ...] = ()
    #: Sous une variante démographique, ce que la masse salariale de la
    #: variante change au compte de la proposition de chacune de ses cinq
    #: cohortes, à sa liquidation (:func:`_capitaux_sous_la_variante`, action
    #: 138, étape 7). Vide, celle du central.
    capitaux: tuple[float, ...] = ()
    #: La survie de chacune de ses cinq cohortes RAPPORTÉE à celle de la
    #: population générale, année par année depuis sa liquidation : celle de
    #: la population que son diviseur lui rattache, ou de la sienne, pour
    #: l'inapte et l'ex-invalide (:func:`_survies`, action 138, étape 7).
    #: Vide, la population générale, celle de la pyramide.
    survies: tuple[tuple[float, ...], ...] = ()
    #: L'année où part chacune de ses cinq cohortes sous le droit en vigueur,
    #: du ``-_DEMI_TRANCHE`` au ``+_DEMI_TRANCHE`` : celle que le droit de SA
    #: génération donne au cas type (:func:`_departs`, action 138, étape 3).
    #: Vide, celle de la grille, décalée d'autant.
    departs: tuple[int, ...] = ()
    #: Quand ses cohortes naissent toute l'année (:func:`_nees_toute_l_annee`) :
    #: le mois où part, sous le droit en vigueur, la part de chacune née en
    #: janvier, comme la grille ; puis le mois où cette part atteint l'âge
    #: légal de la proposition, et 65 ans, où la garantie s'ouvre. Vide, chaque
    #: cohorte compte toute l'année de son départ.
    mois: tuple[int, ...] = ()
    mois_age_legal: int = 0
    mois_65_ans: int = 0
    #: Dates du droit pour les cinq cohortes de la grille, nées en janvier.
    #: Sert à mesurer les mois dus, sans étaler les naissances (champ mois).
    calendrier: tuple[int, ...] = ()
    #: Droits directs par génération et caisse pour le rapprochement avec
    #: le COR. Un emplacement absent conserve la convention de la grille.
    liquidations: tuple[tuple[DroitLiquide, ...] | None, ...] = ()
    #: Trimestres validés par les mêmes cohortes, avant toute correction de masse.
    validations: tuple[int | None, ...] = ()
    #: Motif d’ouverture, taux et supplément de surcote du départ de référence.
    conditions: tuple[tuple[str, float, float] | None, ...] = ()
    #: Choix mutuellement exclusifs au sein du profil pour le comparatif.
    choix: tuple[tuple[Depart, ...], ...] = ()

    def options(self, decalage: int) -> tuple[Depart, ...]:
        return self.choix[decalage + _DEMI_TRANCHE] if self.choix else ()

    def part_partie(self, decalage: int, annee: int) -> float:
        options = self.options(decalage)
        if options:
            return somme_ordonnee(d.part * _partie(annee, d.annee, d.mois) for d in options)
        return _partie(annee, self.liquidation(decalage), self.mois_de_depart(decalage))


    def droits(self, decalage: int) -> tuple[DroitLiquide, ...] | None:
        return self.liquidations[decalage + _DEMI_TRANCHE] if self.liquidations else None

    def liquidation(self, decalage: int) -> int:
        """L'année où part, sous le droit en vigueur, la cohorte née
        ``decalage`` ans après la génération de la grille."""
        if not self.departs:
            return self.annee_liquidation + decalage
        return self.departs[decalage + _DEMI_TRANCHE]

    def servie_par_le_droit(self, decalage: int) -> bool:
        """Une réforme qui ne commence qu'à la bascule (3 et 5) sert-elle à
        cette cohorte la pension du scénario 1 ? À qui est parti avant elle,
        même quand la génération de la grille part après ; et, faute d'en avoir
        simulé une autre, à toute la tranche dont la grille est partie avant."""
        return min(self.annee_liquidation, self.liquidation(decalage)) < self.bascule

    def pension_sous(self, cle: str, decalage: int) -> float:
        """La pension que le système ``cle`` sert à cette cohorte, à son
        départ, le volet de la proposition à part (:meth:`volet`)."""
        if cle in CLES_PROSPECTIVES and self.servie_par_le_droit(decalage):
            return self.pensions["actuel"]
        return self.pensions.get(cle, 0.0)

    def depart_liberal(self, decalage: int) -> int:
        """L'année où la même cohorte part sous la proposition. Quand l'âge
        légal reporte le départ de la génération de la grille, il reporte le
        sien à son âge à elle — à moins qu'elle ne parte plus tard ; sinon, la
        proposition la fait partir l'année du droit en vigueur."""
        depart = self.liquidation(decalage)
        volet = self.volet(decalage)
        if volet.annee_liquidation > self.annee_liquidation:
            return max(depart, volet.annee_liquidation + decalage)
        return depart

    def mois_de_depart(self, decalage: int) -> int | None:
        """Le mois où part, sous le droit en vigueur, la part née en janvier
        de la cohorte née ``decalage`` ans après la grille, quand elle naît
        toute l'année (:attr:`mois`) ; ``None`` quand elle compte toute l'année
        de son départ."""
        if not self.mois:
            return None
        return self.mois[decalage + _DEMI_TRANCHE]

    def mois_de_depart_liberal(self, decalage: int) -> int | None:
        """Le même, sous la proposition : le mois du droit en vigueur quand
        elle part avec lui, celui de son âge légal quand il la reporte."""
        if not self.mois:
            return None
        if self.depart_liberal(decalage) == self.liquidation(decalage):
            return self.mois_de_depart(decalage)
        return self.mois_age_legal

    def mois_d_ouverture_garantie(self, decalage: int) -> int | None:
        """Le mois où sa garantie s'ouvre : celui de son départ sous la
        proposition quand elle s'ouvre avec lui, celui de ses 65 ans sinon."""
        if not self.mois:
            return None
        if (self.volet(decalage).annee_ouverture_garantie + decalage
                == self.depart_liberal(decalage)):
            return self.mois_de_depart_liberal(decalage)
        return self.mois_65_ans

    def capital(self, decalage: int) -> float:
        """Ce que la variante change au compte de la proposition de la cohorte
        née ``decalage`` ans après la grille : un sous le central."""
        if not self.capitaux:
            return 1.0
        return self.capitaux[decalage + _DEMI_TRANCHE]

    def completude(self, decalage: int) -> float:
        """La part de la pension de la grille que touche, en moyenne, la
        cohorte née ``decalage`` ans après la génération de la grille. Elle
        pèse les MASSES de cette cohorte, et non ses têtes : un arrivé tard, une
        carrière incomplète, sont des retraités, à la pension plus courte."""
        if not self.completudes:
            return 1.0
        return self.completudes[decalage + _DEMI_TRANCHE]

    def survie(self, decalage: int, annee: int) -> float:
        """Ce que la mortalité de sa population fait, en ``annee``, à
        l'effectif que la pyramide donne à la cohorte née ``decalage`` ans
        après la grille : un jusqu'à la liquidation de la cohorte, et sous la
        population générale. Les masses la prennent à nombre de décès égal
        (:func:`_survies_alignees`) : qui meurt plus tôt ne touche plus rien, ne
        cotise plus."""
        if not self.survies:
            return 1.0
        rang = annee - self.liquidation(decalage)
        courbe = self.survies[decalage + _DEMI_TRANCHE]
        if rang <= 0 or not courbe:
            return 1.0
        return courbe[min(rang, len(courbe) - 1)]

    def volet(self, decalage: int) -> "VoletLiberal":
        """La proposition de la cohorte née ``decalage`` ans après la grille.

        Chaque génération de la grille en représente cinq, qui liquident
        chacune à sa date — celle du droit de sa génération
        (:meth:`liquidation`). Une cohorte
        dont le départ tombe avant la bascule est partie sous le droit en
        vigueur, SANS report, et sa proposition est le scénario 4 ; une
        cohorte qui la franchit part, elle, à l'âge légal. Quand la bascule
        passe entre deux cohortes d'une même génération, chacune reçoit le
        volet de son côté : faute de quoi le report de la génération ferait
        disparaître, dès 2025, des pensions que la réforme n'a pas pu toucher.
        """
        if self.autre is None:
            return self.propre
        franchit = self.liquidation(decalage) >= self.bascule
        grille_franchit = self.annee_liquidation >= self.bascule
        return self.propre if franchit == grille_franchit else self.autre


class CaisseDeLaProposition(NamedTuple):
    """Ce qu'une caisse doit à une pension de la proposition, par an et en euros
    constants : ``None`` est la retraite de base, et tout ce que la bascule
    absorbe (``parCaisse`` de ``moteur/js/scenario-notionnel.js``)."""

    caisse: str | None
    #: Ce qu'elle en sert elle-même, sous ses règles.
    droit: float
    #: Ce que les cotisations faites chez elle en vaudraient au compte.
    compte: float


class VersementAPart(NamedTuple):
    """Ce qu'un cotisant verse, une année, à une caisse que la proposition laisse à
    part et qui n'est pas encore entrée au compte, en euros courants
    (``versementsAPart`` de ``pont.mjs``)."""

    caisse: str
    #: Ce qu'elle en reçoit.
    verse: float
    #: Ce que l'assuré et son employeur versent en tout au-dessus du taux unique.
    au_dela: float


@dataclass(frozen=True)
class VoletLiberal:
    """Ce que la proposition sert et prélève à un couple, pour UNE date de départ.

    Les montants de la grille qui dépendent de l'âge auquel la proposition fait
    partir : tout le reste du couple n'en dépend pas.
    """

    #: Année de liquidation de la proposition : avant elle, rien n'est servi.
    annee_liquidation: int
    #: Année où la garantie vieillesse s'ouvre : celle de la liquidation si
    #: elle a lieu à 65 ans ou plus, celle des 65 ans sinon.
    annee_ouverture_garantie: int
    #: La pension CONTRIBUTIVE, en euros constants : la garantie est financée
    #: par l'impôt, et la porter ici la ferait payer deux fois. C'est ce que le
    #: couple touche une fois toutes ses caisses entrées au compte ; le chemin
    #: qui y mène se lit sur :attr:`caisses`.
    pension: float
    #: Ce que la garantie regarde — pension contributive et rente du pilier —,
    #: en euros constants.
    ressources_garantie: float
    #: Ce que le compte de la proposition reçoit, année par année, en euros courants.
    cotisations: dict[int, float] = field(default_factory=dict)
    #: Ce qu'un autre que l'assuré et son employeur y verse, pour une année sans
    #: travail (``legislation/cotisations_de_tiers.csv``).
    par_un_tiers: dict[int, float] = field(default_factory=dict)
    #: Les revenus d'activité de la carrière qu'elle fait travailler.
    assiette: dict[int, float] = field(default_factory=dict)
    #: Ce qu'elle verse, année par année, aux caisses qui restent à part : rien
    #: d'une année où toutes les siennes sont entrées au compte.
    a_part: dict[int, tuple[VersementAPart, ...]] = field(default_factory=dict)
    #: Ce que le PILIER CAPITALISÉ encaisse, prélève et détient, année par
    #: année, en euros courants : versement brut, frais sur versement, frais
    #: de gestion, encours de fin d'année. Vide pour qui n'a pas de pilier.
    pilier: dict[int, tuple[float, float, float, float]] = field(default_factory=dict)
    #: La rente du pilier, en euros courants de la liquidation : brute (le
    #: capital divisé par le diviseur) et nette des frais sur la réserve et
    #: sur arrérages. Le pilier sert une rente nominale constante.
    rente_pilier: tuple[float, float] = (0.0, 0.0)
    #: La part de ``pensions[RESSOURCES_GARANTIE]`` qui est cette rente, en
    #: euros constants à la liquidation. Elle ne se revalorise pas comme la
    #: pension notionnelle : ``_masses`` les sépare.
    rente_garantie: float = 0.0
    #: La pension, caisse par caisse, au départ. Vide, elle est toute de la base.
    caisses: tuple[CaisseDeLaProposition, ...] = ()

    def versee(self, annee: int) -> float:
        """Ce que la proposition prélève une année : sans ce qu'un tiers verse, que
        la page Coût compte parmi les transferts."""
        return self.cotisations.get(annee, 0.0) - self.par_un_tiers.get(annee, 0.0)

    @property
    def par_caisse(self) -> tuple[CaisseDeLaProposition, ...]:
        return self.caisses or (CaisseDeLaProposition(None, 0.0, self.pension),)

    def melange(self, autre: "VoletLiberal", part: float) -> "VoletLiberal":
        """Une cohorte dont ``part`` vit ce volet-ci, et le reste ``autre``.

        C'est la part des reportés en emploi
        (``Parametres.part_reportes_en_emploi``) : ceux qui travaillent jusqu'à
        l'âge légal et ceux qui l'attendent sans activité partent la même
        année, et tout ce que les masses lisent d'un volet — pensions,
        cotisations, revenus d'activité, flux du pilier — s'y somme par tête.
        Le mélange est donc exact, et un volet pris en entier est rendu tel
        quel : à un, le calcul est celui d'avant le paramètre, au bit près.
        """
        if part >= 1.0:
            return self
        if part <= 0.0:
            return autre
        if (self.annee_liquidation, self.annee_ouverture_garantie) != (
                autre.annee_liquidation, autre.annee_ouverture_garantie):
            raise ValueError("deux volets ne se mêlent que s'ils partent la même année")
        reste = 1.0 - part

        def somme(un: float, deux: float) -> float:
            return part * un + reste * deux

        def serie(un: dict[int, float], deux: dict[int, float]) -> dict[int, float]:
            return {annee: somme(un.get(annee, 0.0), deux.get(annee, 0.0))
                    for annee in sorted(set(un) | set(deux))}

        def par_caisse(les_miennes, les_siennes, genre):
            """La même somme, caisse par caisse : celle que l'un n'a pas y compte
            pour rien."""
            miennes, siennes = ({c.caisse: c[1:] for c in lignes}
                                for lignes in (les_miennes, les_siennes))
            return tuple(
                genre(caisse, *(somme(un, deux) for un, deux in zip(
                    miennes.get(caisse, (0.0, 0.0)), siennes.get(caisse, (0.0, 0.0)))))
                for caisse in dict.fromkeys((*miennes, *siennes)))

        vide = (0.0, 0.0, 0.0, 0.0)
        return VoletLiberal(
            annee_liquidation=self.annee_liquidation,
            annee_ouverture_garantie=self.annee_ouverture_garantie,
            pension=somme(self.pension, autre.pension),
            ressources_garantie=somme(self.ressources_garantie, autre.ressources_garantie),
            cotisations=serie(self.cotisations, autre.cotisations),
            par_un_tiers=serie(self.par_un_tiers, autre.par_un_tiers),
            assiette=serie(self.assiette, autre.assiette),
            a_part={
                annee: par_caisse(self.a_part.get(annee, ()), autre.a_part.get(annee, ()),
                                  VersementAPart)
                for annee in sorted(set(self.a_part) | set(autre.a_part))
            },
            pilier={
                annee: tuple(somme(un, deux) for un, deux in zip(
                    self.pilier.get(annee, vide), autre.pilier.get(annee, vide)))
                for annee in sorted(set(self.pilier) | set(autre.pilier))
            },
            rente_pilier=tuple(somme(un, deux) for un, deux in zip(
                self.rente_pilier, autre.rente_pilier)),
            rente_garantie=somme(self.rente_garantie, autre.rente_garantie),
            caisses=par_caisse(self.caisses, autre.caisses, CaisseDeLaProposition),
        )


@dataclass(frozen=True)
class PilierAnnuel:
    """Le pilier capitalisé de TOUS les cotisants, une année, PAR EURO VERSÉ.

    Ce n'est ni une ressource ni une dépense de la répartition : le pilier
    constitue un capital au nom de chacun. Ce qui compte ici est ce que
    l'enveloppe prélève sur l'ensemble des cotisants, et ce qu'elle leur sert,
    sous le régime de frais réglé.

    LA GRILLE NE DONNE QUE DES RAPPORTS, JAMAIS UN NIVEAU : c'est la règle de
    toute la page Coût, et elle vaut ici. Chaque grandeur est rapportée aux
    versements de l'année sur la même grille, en euros courants de la même
    année ; le niveau vient d'ailleurs — les versements du pilier sont
    l'assiette des revenus d'activité, ancrée sur le compte du COR, multipliée
    par :attr:`taux`. :meth:`niveaux` fait le produit.
    """

    annee: int
    #: Ce que le pilier prélève par euro de revenu d'activité, tous cotisants
    #: confondus : son taux, 10 %, en part de ceux qui le versent. On n'y verse
    #: qu'une fois sa caisse entrée au compte, avec le taux unique.
    taux: float
    #: Frais sur versement de l'année, par euro versé.
    frais_versement: float
    #: Frais de gestion de l'année, par euro versé.
    frais_gestion: float
    #: Encours de fin d'année, par euro versé dans l'année.
    encours: float
    #: Rentes de l'année avant les frais qui les grèvent, par euro versé.
    rentes_brutes: float
    #: Rentes servies, nettes, par euro versé.
    rentes: float

    @property
    def frais_accumulation(self) -> float:
        return self.frais_versement + self.frais_gestion

    @property
    def frais_rentes(self) -> float:
        return self.rentes_brutes - self.rentes

    @property
    def frais(self) -> float:
        """Tout ce que l'enveloppe prélève dans l'année, par euro versé."""
        return self.frais_accumulation + self.frais_rentes

    @property
    def taux_frais_encours(self) -> float:
        """Les frais de gestion de l'année rapportés à l'encours."""
        return self.frais_gestion / self.encours if self.encours > 0 else 0.0

    def niveaux(self, versements: float) -> dict[str, float]:
        """Chaque grandeur au niveau des ``versements`` donnés, même unité."""
        return {
            "versements": versements,
            "frais_versement": self.frais_versement * versements,
            "frais_gestion": self.frais_gestion * versements,
            "frais_accumulation": self.frais_accumulation * versements,
            "encours": self.encours * versements,
            "rentes_brutes": self.rentes_brutes * versements,
            "rentes": self.rentes * versements,
            "frais_rentes": self.frais_rentes * versements,
            "frais": self.frais * versements,
        }


@dataclass
class CoutAnnuel:
    """Le coût d'une année, observé puis recalculé pour chaque système."""

    annee: int
    #: Dépense observée, en millions d'euros courants.
    observee: float
    #: Coefficient de passage en euros constants de l'année de référence.
    coefficient_constants: float
    #: Part de la dépense observée dans le PIB de la même année.
    part_pib: float
    #: Rapport de la masse de chaque système à celle du système actuel.
    rapports: dict[str, float]
    #: Nombre de couples (cas type, génération) qui portent l'année.
    pensionnes: int
    #: Part de la masse versée qui est une pension de RÉVERSION, et que le
    #: rapport ne décrit pas — ``masse_du_scenario`` dit pourquoi.
    part_derives: float = 0.0
    #: La garantie de l'année, lue sur la distribution des pensions : le
    #: facteur de déplacement et les bénéficiaires, que la page redit.
    garantie: GarantieProjetee | None = None
    #: Les scénarios notionnels reconduisent-ils la réversion ? Non, depuis le
    #: 19 septembre 2026 : elle est un avantage non contributif, et ils les
    #: retirent tous. Voir ``CONVENTIONS_REVERSION``.
    reversion_servie: bool = False
    #: La bascule a-t-elle eu lieu ? Ne sert qu'aux réformes PROSPECTIVES, qui
    #: sont le système actuel avant elle et servent donc sa réversion ;
    #: après, elles ne la servent plus, à personne.
    reforme_en_vigueur: bool = True
    #: La part de la réversion du droit actuel que le scénario 6 sert encore :
    #: un avant la bascule, puis celle du stock des réversions servies à la
    #: bascule, qu'il garde jusqu'à leur extinction (décision 16 du programme,
    #: :mod:`.reversion_gardee`). Zéro par défaut : aucune réversion.
    part_reversion_gardee: float = 0.0
    #: La part de la dépense observée qui est une pension de répartition
    #: obligatoire : la seule que le rapport décrit.
    #: ``DepensesRetraite.part_repartition`` dit d'où elle vient.
    part_repartition: float = 1.0

    @property
    def pensions(self) -> float:
        """Les pensions de répartition obligatoire, en millions d'euros courants.

        C'est la base de tous les systèmes, le système actuel compris. Le reste
        du risque vieillesse-survie — aide à l'autonomie, retraite
        supplémentaire, minimum vieillesse — n'est la pension d'aucun d'eux :
        le compter dans le système actuel et le réduire dans les autres
        faisait passer pour une économie de retraite ce qui n'en était pas une.
        """
        return self.observee * self.part_repartition

    @property
    def part_pib_pensions(self) -> float:
        """La part de ces pensions dans le PIB de l'année."""
        return self.part_pib * self.part_repartition

    def cout(self, scenario: str) -> float:
        """Coût du système, en millions d'euros courants de l'année."""
        return masse_du_scenario(self.pensions, self.part_derives,
                                 self.rapports[scenario], scenario,
                                 self.reversion_servie, self.reforme_en_vigueur,
                                 self.part_reversion_gardee)

    def cout_constants(self, scenario: str) -> float:
        return self.cout(scenario) * self.coefficient_constants

    @property
    def observee_constants(self) -> float:
        return self.observee * self.coefficient_constants


def masse_du_scenario(base: float, part_derives: float, rapport: float,
                      scenario: str, reversion_servie: bool = False,
                      reforme_en_vigueur: bool = True,
                      part_gardee: float = 0.0) -> float:
    """Applique un rapport de masses à une base, et au seul morceau qu'il décrit.

    LE RAPPORT NE DÉCRIT QUE LES DROITS DIRECTS. Il est le quotient de deux
    masses de pensions calculées sur les treize cas types, qui n'ont ni conjoint
    ni survivant : aucune réversion n'y entre. La base, elle, porte les deux —
    un huitième de réversion en 2010, un dixième en 2024, un dix-huitième en
    2070. Multiplier l'une par l'autre, comme le modèle le faisait jusqu'au
    19 septembre 2026, revenait à réduire la réversion dans la même proportion
    que les pensions propres, sans que rien ne l'ait décidé.

    Le rapport ne multiplie donc que la part DIRECTE de la base. La part
    dérivée, elle, suit la convention du scénario, et la convention du dépôt est
    de ne PAS la servir : une pension de réversion est un avantage non
    contributif, et les scénarios notionnels les retirent tous.
    ``CONVENTIONS_REVERSION`` dit d'où vient cette règle.

    ``reforme_en_vigueur`` ne sert qu'aux réformes PROSPECTIVES, et à une seule
    chose : une réforme qui ne commence qu'à sa bascule ne peut rien avoir
    changé AVANT elle. Les scénarios 3 et 5 sont, par construction, le système
    actuel jusqu'à ce jour-là — ils y recopient ses pensions, et un test tient
    l'égalité de leurs courbes à l'euro près. Ils y servent donc la réversion
    comme lui. À compter de la bascule, ils ne la servent plus, à personne. Les
    réformes RÉTROACTIVES, elles, recalculent tout le monde depuis 1941 : le
    drapeau ne les concerne pas et vaut vrai pour elles.

    ``part_gardee`` ne sert qu'au SCÉNARIO 6, qui garde les réversions servies
    à la bascule jusqu'à leur extinction (décision 16 du programme, 7 novembre
    2026) : la part de la réversion du droit actuel qu'il sert encore cette
    année-là, un avant la bascule, puis de moins en moins
    (:mod:`.reversion_gardee`). Les scénarios 2 à 5 n'en servent rien
    (décision 28).

    DEUX CAS À PART. Le SYSTÈME ACTUEL rend sa base sans rien y toucher : il est
    le droit en vigueur, il sert la réversion, et aucune convention ne le
    touche. Son rapport vaut un et la formule le rendrait de toute façon, mais
    l'écrire évite qu'un arrondi ne fasse mentir l'identité. Et la GARANTIE
    VIEILLESSE n'est pas un système : c'est une allocation différentielle
    calculée, elle aussi, sur les seuls droits directs, et à laquelle on
    n'ajoute donc aucune réversion.
    """
    if scenario == "actuel":
        return base
    directe = base * (1.0 - part_derives) * rapport
    if scenario == COMPOSANTE_GARANTIE:
        return directe
    if reversion_servie:
        return directe + base * part_derives
    if scenario in CLES_PROSPECTIVES and not reforme_en_vigueur:
        return directe + base * part_derives
    if scenario in CLES_REVERSION_GARDEE:
        return directe + base * part_derives * part_gardee
    return directe


def rapport_derive(rapports: dict[str, float], scenario: str, derive: float) -> float:
    """Le rapport d'un système, si l'écart au COR tenait tout entier au système actuel.

    LA BORNE HAUTE DE LA FOURCHETTE (action 147, étape 3). La page prend au
    modèle un rapport de masses, qu'elle applique à la dépense du COR. Or la
    masse que le modèle donne au système actuel croît plus vite que la dépense
    du COR — 17,8 % du PIB en 2070 contre 15,3 —, parce que la pension moyenne
    de sa grille ne recule pas comme celle du COR. Deux lectures encadrent ce
    que l'écart fait au rapport. S'il est PARTAGÉ — une grille qui compte mal
    qui part, et quand, se trompe de la même façon sur toutes les règles —, le
    rapport est juste, et c'est celui de la page. S'il est PROPRE au système
    actuel — une règle du droit en vigueur que la grille sert mieux que le COR
    —, la masse des systèmes notionnels est juste et seule celle du système
    actuel est trop haute : le rapport doit être multiplié par ``derive``.

    Le système actuel garde son rapport, qui vaut un, et la garantie aussi :
    elle n'est pas lue sur la grille mais sur la distribution des pensions.
    """
    if scenario in ("actuel", COMPOSANTE_GARANTIE):
        return rapports[scenario]
    return rapports[scenario] * derive


@dataclass(frozen=True)
class FondsAnnuel:
    """Le fonds des mauvaises années de la proposition, une année, en millions
    d'euros constants (fiche ``fonds_des_mauvaises_annees``). Il est à côté du
    régime : ni sa dépense, ni son solde, ni sa dette ne le comptent."""

    #: Ce qu'il retient des pensions.
    recu: float
    #: Ce qu'il leur ajoute, l'année où l'indice du compte recule.
    paye: float
    #: Ce qu'il contient à la fin de l'année, placé comme la masse salariale.
    encours: float


def _encours_du_fonds(flux: Mapping[int, tuple[float, float]],
                      placement: Callable[[int], float]) -> dict[int, float]:
    """Ce que le fonds des mauvaises années contient à la fin de chaque année :
    ce qu'il avait, placé, ce qu'il reçoit, moins ce qu'il paie. ``placement``
    dit par quoi une année multiplie ce qu'il avait à la fin de la précédente."""
    encours: dict[int, float] = {}
    contenu = 0.0
    for annee, (recu, paye) in flux.items():
        contenu = (contenu * placement(annee) if encours else 0.0) + recu - paye
        encours[annee] = contenu
    return encours


@dataclass
class AvenirAnnuel:
    """Une année de la trajectoire de la répartition, observée ou projetée.

    UNITÉ. Contrairement au passé, dont la dépense est publiée en euros
    courants, cette série est tenue en euros CONSTANTS de l'année de référence.
    Ce n'est pas une préférence d'affichage : les pensions dont le modèle tire
    ses masses sont elles-mêmes en euros constants, et mêler les deux unités
    reviendrait à déflater deux fois. Les euros courants s'en déduisent par le
    même coefficient de prix, pris dans l'autre sens.
    """

    annee: int
    #: La base est-elle produite par le modèle plutôt que publiée ?
    projete: bool
    #: Coût du système actuel, en millions d'euros CONSTANTS de référence.
    base: float
    #: Coefficient de passage des euros de l'année aux euros constants.
    coefficient_constants: float
    #: Produit intérieur brut, en millions d'euros courants, observé ou projeté.
    pib: float
    rapports: dict[str, float]
    #: Rapport de dépendance démographique : 65 ans et plus sur 20-64 ans.
    dependance: float
    #: La garantie de l'année, lue sur la distribution des pensions.
    garantie: GarantieProjetee | None = None
    #: Rapport de la RECETTE de chaque système à celle du système actuel. Un
    #: partout, sauf pour le scénario 6 à compter de la bascule.
    rapports_recettes: dict[str, float] = field(default_factory=dict)
    #: De combien l'âge légal de la proposition ÉLARGIT l'assiette des revenus
    #: d'activité, par rapport aux âges du droit en vigueur : un avant la
    #: bascule, et partout où personne ne part avant 65 ans. Voir
    #: ``SoldeAnnuel.facteur_assiette``.
    facteur_assiette_liberal: float = 1.0
    #: De ce que reçoit chaque caisse encore à part, la part que ses cotisants
    #: versent au-dessus du taux unique, sur la grille (:func:`_masses_a_part`).
    #: :class:`~.integration_complementaires.CotisationsAPart` en tire une recette.
    parts_au_dela: dict[str, float] = field(default_factory=dict)
    #: Part de la masse versée qui est une pension de RÉVERSION, et que le
    #: rapport ne décrit pas — ``masse_du_scenario`` dit pourquoi.
    part_derives: float = 0.0
    #: Les scénarios notionnels reconduisent-ils la réversion ? Non, depuis le
    #: 19 septembre 2026 : elle est un avantage non contributif, et ils les
    #: retirent tous. Voir ``CONVENTIONS_REVERSION``.
    reversion_servie: bool = False
    #: La bascule a-t-elle eu lieu ? Ne sert qu'aux réformes PROSPECTIVES, qui
    #: sont le système actuel avant elle et servent donc sa réversion ;
    #: après, elles ne la servent plus, à personne.
    reforme_en_vigueur: bool = True
    #: La part de la réversion du droit actuel que le scénario 6 sert encore :
    #: un avant la bascule, puis celle du stock des réversions servies à la
    #: bascule, qu'il garde jusqu'à leur extinction (décision 16 du programme,
    #: :mod:`.reversion_gardee`). Zéro par défaut : aucune réversion.
    part_reversion_gardee: float = 0.0
    #: Le pilier capitalisé de l'année, tous cotisants, par euro versé ;
    #: ``None`` avant la bascule.
    pilier: PilierAnnuel | None = None
    #: Part de la masse du système actuel que les scénarios 3 et 5 servent
    #: encore selon le droit actuel : ``MASSE_STOCK`` sur la masse du système
    #: actuel. Un avant la bascule, puis de moins en moins.
    part_stock: float = 0.0
    #: Ce que serait le rapport de la proposition, la transition finie : chaque
    #: pension déjà servie par le compte (``MASSE_AU_COMPTE`` sur la masse du
    #: système actuel). Celui de ``rapports`` est au-dessus tant que la baisse
    #: des pensions n'est pas faite et qu'une caisse paie encore les siennes.
    rapport_au_compte: float = 1.0
    #: Le fonds des mauvaises années de la proposition ; ``None`` avant la
    #: bascule, et sans lui.
    fonds: FondsAnnuel | None = None
    #: Ce que le modèle donne lui-même au système actuel cette année-là, en
    #: millions d'euros constants : sa masse de pensions, mise à l'échelle par
    #: l'ancrage de la dernière année publiée. C'est la base des années
    #: projetées ; sur les années publiées, elle refait le passé par la
    #: mécanique qui projette l'avenir (:meth:`Avenir.reconstitution`).
    base_modele: float = 0.0
    #: Ce par quoi la base du modèle porte la réversion à la part que le COR
    #: projette cette année-là (``part_derives``) : un moins la part de
    #: l'année de l'ancrage, sur un moins celle de l'année. La masse du modèle
    #: n'a que des droits directs, et l'ancrage la convertit en une dépense
    #: qui compte la réversion à sa part de l'ancrage ; sans ce facteur, la
    #: réversion y gardait 10,4 % de la dépense jusqu'en 2070, quand le COR la
    #: fait tomber à 5,7 % (action 147, étape 8). Avant 2010, la série du COR
    #: reconduit sa première part. ``base_modele`` divisée par lui est la
    #: masse de droits directs, à l'échelle de l'ancrage.
    facteur_reversion: float = 1.0
    #: Les retraités que le modèle compte cette année-là : les cohortes de la
    #: grille parvenues à l'âge de départ de leur cas type, pesées comme dans
    #: la masse. Des têtes de cas type, non des personnes que l'INSEE compte :
    #: c'est leur RYTHME qui se confronte à celui des effectifs du COR
    #: (:meth:`Avenir.decomposition`).
    tetes: float = 0.0
    #: Le salaire moyen par tête de l'année, en indice réel — un l'année des
    #: euros constants : le dénominateur de la pension moyenne relative.
    salaire_reel: float = 0.0
    #: Ce que l'écart au COR ferait au RAPPORT s'il tenait tout entier au
    #: système actuel : la croissance de la masse que le modèle se donne,
    #: rapportée à celle de la dépense du COR, depuis la première année
    #: projetée. Un sur les années publiées, et partout sans compte du COR.
    #: Voir :func:`rapport_derive`.
    derive: float = 1.0
    #: Ce que la pyramide de la variante — l'hypothèse d'espérance de vie
    #: basse ou haute, ou les migrations basses ou hautes, arrivées tardives
    #: comprises — change cette année-là à la masse du système actuel,
    #: rapportée à la pyramide centrale : la dépense du COR, projetée sous la
    #: centrale, en est multipliée, dans la base comme dans le bilan. Un sous
    #: la centrale, sous la fécondité et sur les années publiées (action 138,
    #: étape 7).
    facteur_pyramide: float = 1.0
    #: Ce que la variante change au PIB de l'année : ses 20-64 ans rapportés
    #: à ceux du central (:meth:`Population.facteur_actifs`), l'emploi du COR,
    #: qui projette le PIB, suivant le central. ``pib`` en est déjà multiplié,
    #: et la dépense du COR, en part de PIB, divisée dans le bilan. Un sous la
    #: centrale et jusqu'en 2025 (action 138, étape 7).
    facteur_pib: float = 1.0
    #: La même base du modèle, régime par régime — chacun au bout de ses
    #: fusions, comme le COR le compte — et ses têtes : un polypensionné
    #: compte dans chacun des siens. Ce que
    #: :meth:`Avenir.decomposition_groupes` confronte au COR groupe par
    #: groupe (action 147, étape 5).
    masses_regimes: dict[str, float] = field(default_factory=dict)
    tetes_regimes: dict[str, float] = field(default_factory=dict)
    #: Dépense des deux complémentaires depuis 2018, ancrée et avant le
    #: facteur de réversion annuel, dans la même unité que masses_regimes.
    #: La pension moyenne reste calculée sur les seuls droits directs.
    depenses_complementaires: dict[str, float] = field(default_factory=dict)
    #: L'effet retour de l'année (action 138, étape 5) : ce que chaque euro
    #: d'économie des régimes des scénarios 2 à 5 coûte en ASPA et fait perdre
    #: en prélèvements sur les pensions. ``None`` sans distribution.
    effet_retour: EffetRetourAnnuel | None = None

    def depense_regime(self, regime: str) -> float:
        """Masse de la caisse avant le facteur de réversion commun à l'année."""
        if regime in self.depenses_complementaires:
            return self.depenses_complementaires[regime]
        return self.masses_regimes.get(regime, 0.0)

    @property
    def ecart_complementaires(self) -> float:
        """Écart signé aux droits directs annualisés, déjà ventilé entre les caisses."""
        return somme_ordonnee(
            depense - self.masses_regimes[caisse]
            for caisse, depense in self.depenses_complementaires.items())

    def cout_constants(self, scenario: str) -> float:
        """Coût du système, en millions d'euros constants de référence."""
        return masse_du_scenario(self.base, self.part_derives,
                                 self.rapports[scenario], scenario,
                                 self.reversion_servie, self.reforme_en_vigueur,
                                 self.part_reversion_gardee)

    def economie_constants(self, scenario: str) -> float:
        """Ce que le système épargne aux régimes face au système actuel, en
        millions d'euros constants : négatif quand il sert plus."""
        return self.cout_constants("actuel") - self.cout_constants(scenario)

    def effet_retour_constants(self, scenario: str) -> float:
        """Ce que l'économie des régimes coûte ailleurs, en millions d'euros
        constants : l'ASPA de plus, et la CSG, la CRDS, la CASA et l'impôt sur
        le revenu que les pensions ne paient plus (:mod:`.effet_retour`)."""
        if self.effet_retour is None:
            return 0.0
        return self.effet_retour.montant(scenario, self.economie_constants(scenario),
                                         self.pensions_propres_constants(scenario))

    def pensions_propres_constants(self, scenario: str) -> float:
        """Les pensions de droit direct que le système sert, en millions
        d'euros constants : sa base hors réversion, au rapport de sa grille."""
        return self.base * (1.0 - self.part_derives) * self.rapports[scenario]

    def gain_public_constants(self, scenario: str) -> float:
        """L'économie des régimes, moins son effet retour : ce que les
        finances publiques y gagnent, en millions d'euros constants."""
        return self.economie_constants(scenario) - self.effet_retour_constants(scenario)

    def cout_constants_derive(self, scenario: str) -> float:
        """Le même coût, si l'écart au COR tenait tout entier au système actuel."""
        return masse_du_scenario(self.base, self.part_derives,
                                 rapport_derive(self.rapports, scenario, self.derive),
                                 scenario, self.reversion_servie, self.reforme_en_vigueur,
                                 self.part_reversion_gardee)

    def part_pib_derive(self, scenario: str) -> float:
        if not self.pib:
            return 0.0
        return self.cout_constants_derive(scenario) / self.coefficient_constants / self.pib

    def cout(self, scenario: str) -> float:
        """Le même coût, ramené aux euros courants de son année."""
        return self.cout_constants(scenario) / self.coefficient_constants

    def part_pib(self, scenario: str) -> float:
        """Part du PIB : deux grandeurs de la même année, donc deux euros courants."""
        return self.cout(scenario) / self.pib if self.pib else 0.0

    def reprises_constants(self) -> float:
        """Ce que les successions rendent de la garantie, en euros constants."""
        return self.garantie.reprises_constants if self.garantie else 0.0

    def reprises(self) -> float:
        """Les mêmes reprises, en euros courants de l'année."""
        return self.reprises_constants() / self.coefficient_constants

    def part_pib_reprises(self) -> float:
        return self.reprises() / self.pib if self.pib else 0.0

    def garantie_nette_constants(self) -> float:
        """La garantie versée moins ce que les successions en rendent."""
        return self.cout_constants(COMPOSANTE_GARANTIE) - self.reprises_constants()


@dataclass(frozen=True)
class ServiceAnnuel:
    """Droits directs avant ancrage, personnes au 31 décembre et mois dus / 12."""

    masse: float
    beneficiaires: float
    annees_servies: float


#: Ce que répond une trajectoire à qui la compare au COR sans l'avoir demandé.
SANS_COMPARAISON = ("trajectoire sans comparaison au COR : memoire.cout(comparaison=True), "
                    "ou cout.comparer_au_cor")


@dataclass
class Avenir:
    """La trajectoire de la répartition, de 1990 à l'horizon des projections."""

    annees: list[AvenirAnnuel] = field(default_factory=list)
    #: Année à partir de laquelle la base cesse d'être publiée.
    premiere_annee_projetee: int = 0
    #: Année de bascule des scénarios prospectifs.
    annee_bascule: int = 0
    annee_euros: int = 0
    fiabilite: Fiabilite = Fiabilite.ESTIMEE
    #: L'ancrage : le prix, en euros constants, d'une unité de la masse du
    #: modèle — la dépense de la dernière année publiée sur la masse que le
    #: modèle donne cette année-là au système actuel. Zéro sans trajectoire.
    ancrage: float = 0.0
    #: Masse des cohortes de l'année, au prorata des mois dus, rapportée
    #: à la grille du bilan. ``None`` tant que la comparaison au COR n'a pas
    #: été demandée (:func:`comparer_au_cor`) ; vide si les dates sont
    #: indisponibles.
    rapport_service: dict[int, float] | None = None
    #: Prestation des CPS en millions courants à la dernière année ventilée.
    minimum_ancrage: float | None = None
    #: Issu du même passage que rapport_service, avec les mêmes poids.
    service: dict[int, ServiceAnnuel] | None = None

    @property
    def premiere_annee(self) -> int:
        return self.annees[0].annee

    @property
    def derniere_annee(self) -> int:
        return self.annees[-1].annee

    def projetees(self) -> list[AvenirAnnuel]:
        return [ligne for ligne in self.annees if ligne.projete]

    def facteur_perimetre_cor(self, comptes: ComptesRetraite | None) -> float | None:
        """Rapport des deux dépenses à la dernière observation commune.

        La base observée porte les secteurs de répartition de la DREES,
        en euros constants. Le COR publie une part du PIB courant, sur un
        champ plus large. Le rapport capte aussi les différences de mesure.
        C'est le rapport avant isolation du minimum. Aucune dépense de la grille
        et aucune valeur ultérieure du COR ne sert à le calculer.
        """
        if comptes is None:
            return None
        fin = min(self.premiere_annee_projetee - 1, comptes.derniere_annee_observee)
        reference = self.annee(fin)
        if reference is None or reference.projete or fin < comptes.premiere_annee:
            return None
        if reference.base <= 0 or reference.pib <= 0 or reference.coefficient_constants <= 0:
            raise ValueError(f"Dépense ou PIB non positif pour le raccord au COR en {fin}")
        pib_constant = reference.pib * reference.coefficient_constants
        return comptes.depense(fin) * pib_constant / reference.base

    def parts_pib_champ_cor(self, comptes: ComptesRetraite | None) -> dict[int, float]:
        """Estimer les dépenses comparables au COR en fraction du PIB.

        L'ancrage et la projection suivent chaque génération entre deux
        1ers janvier, en comptant les seuls mois de service.
        Pour la première année qui suit les CPS, on estime la variation du
        minimum vieillesse par celle de son financement par le FSV. Le
        minimum remplace sa valeur implicite dans le raccord. Les années
        suivantes conservent sa part estimée des dépenses. La série
        officielle et le bilan des réformes restent ceux de part_pib.
        """
        facteur = self.facteur_perimetre_cor(comptes)
        if facteur is None or comptes is None:
            return {}
        service = self.rapport_service
        if service is None:
            raise ValueError(SANS_COMPARAISON)
        debut = self.premiere_annee_projetee
        fin = min(debut - 1, comptes.derniere_annee_observee)
        reference = self.annee(fin)
        ancrage = service[fin] if service else 1.0
        if ancrage <= 0:
            raise ValueError(f"Masse de pensions nulle au raccord de {fin}")

        def courants(ligne):
            montant = ligne.base_modele / ligne.coefficient_constants
            return montant * service[ligne.annee] / ancrage if service else montant

        minimum = self.minimum_ancrage
        fsv = comptes.transferts.get("fsv_prestations")
        premiere = self.annee(debut)
        # Utiliser deux transferts effectivement observés, sans interpolation
        # ni extrapolation de la recette. La variation de 2022 présente une rupture.
        if (minimum is not None and fin == debut - 1 and fin >= 2022
                and fsv is not None and {fin, debut}.issubset(fsv.annees())
                and premiere is not None and debut <= comptes.derniere_annee_observee):
            prestation = minimum + (fsv(debut) - fsv(fin))
            montant = courants(premiere)
            if montant <= 0 or prestation < 0:
                raise ValueError(f"Montants incohérents au raccord du minimum en {debut}")
            facteur -= minimum / (reference.base / reference.coefficient_constants)
            facteur += prestation / montant
        return {ligne.annee: facteur * courants(ligne) / ligne.pib
                for ligne in self.projetees()}

    def cumul(self, scenario: str) -> float:
        """Cumul sur les seules années PROJETÉES, en millions d'euros constants.

        Le passé est déjà cumulé ailleurs, et sur une autre assiette : les
        mélanger dans un même total ferait un chiffre que personne ne saurait
        lire.
        """
        return somme_ordonnee(ligne.cout_constants(scenario) for ligne in self.projetees())

    def annee(self, millesime: int) -> AvenirAnnuel | None:
        for ligne in self.annees:
            if ligne.annee == millesime:
                return ligne
        return None

    def ecart_cumule(self, scenario: str) -> float:
        """Ce que le système ferait économiser (négatif) ou coûter en plus."""
        return self.cumul(scenario) - self.cumul("actuel")

    def part_effet_retour(self, scenario: str, debut: int, fin: int) -> float | None:
        """La part de l'économie des régimes, cumulée de ``debut`` à ``fin``,
        que l'effet retour reprend : ce que l'IPP chiffre de 20 à 25 %.
        ``None`` quand le système n'épargne rien sur la période."""
        lignes = [l for l in self.annees if debut <= l.annee <= fin]
        economie = somme_ordonnee(l.economie_constants(scenario) for l in lignes)
        if economie == 0.0:
            return None
        return somme_ordonnee(l.effet_retour_constants(scenario) for l in lignes) / economie

    def cumul_reprises(self) -> float:
        """Ce que les successions rendent sur les années projetées, en euros constants."""
        return somme_ordonnee(ligne.reprises_constants() for ligne in self.projetees())

    def decomposition(self, depuis: int) -> dict[int, tuple[float, float]]:
        """La trajectoire du système actuel en ses deux facteurs, comme le COR.

        La masse des pensions de droit direct est le produit d'un nombre de
        retraités et d'une pension moyenne ; rapportée au salaire moyen, cette
        pension est la « pension moyenne relative » que le COR publie
        (``decomposition_depense_retraite.csv``). Chaque année rend deux
        indices, un l'année ``depuis`` : celui des retraités du modèle, et
        celui de sa pension moyenne relative. Leur produit, multiplié par la
        croissance réelle du salaire moyen, est celle de la masse — c'est-à-dire
        de la base du modèle (``base_modele``), dont l'ancrage se simplifie.

        C'est ce qui dit d'où vient l'écart au COR (action 147, étape 2) : par
        les têtes, la grille compterait mal qui est à la retraite ; par la
        pension, elle compterait mal ce que chacun touche. Une année sans tête
        ou sans salaire est absente.
        """
        reference = self.annee(depuis)
        if (reference is None or reference.tetes <= 0.0
                or reference.salaire_reel <= 0.0 or reference.base_modele <= 0.0):
            return {}

        # En droits directs, comme la figure 2.3 du COR : la réversion que la
        # base porte est retirée (:attr:`AvenirAnnuel.facteur_reversion`).
        def pension_relative(ligne: AvenirAnnuel) -> float:
            return (ligne.base_modele / ligne.facteur_reversion
                    / ligne.tetes / ligne.salaire_reel)

        depart = pension_relative(reference)
        return {
            ligne.annee: (ligne.tetes / reference.tetes, pension_relative(ligne) / depart)
            for ligne in self.annees
            if ligne.tetes > 0.0 and ligne.salaire_reel > 0.0
        }

    def decomposition_service(self, depuis: int, *, par_annee_servie: bool = False
                              ) -> dict[int, tuple[float, float]]:
        """Effectifs et pension relative de la grille comparable au COR.

        Un bénéficiaire de plusieurs régimes compte une fois. Par défaut,
        le dénominateur est le stock de clôture. Le rapport entre mois servis
        et personnes joue alors dans la pension par personne. Pour isoler le
        calendrier, compter à la place les mois servis divisés par douze.
        Les deux décompositions restituent la même masse de droits directs.
        """
        if self.service is None:
            raise ValueError(SANS_COMPARAISON)
        mesures = {}
        for ligne in self.annees:
            service = self.service.get(ligne.annee)
            if service is None or service.masse <= 0 or ligne.salaire_reel <= 0:
                continue
            nombre = service.annees_servies if par_annee_servie else service.beneficiaires
            if nombre > 0:
                mesures[ligne.annee] = nombre, service.masse / nombre / ligne.salaire_reel
        if depuis not in mesures:
            return {}
        n0, p0 = mesures[depuis]
        return {an: (n / n0, p / p0) for an, (n, p) in mesures.items()}

    def decomposition_groupes(self, depuis: int,
                              groupes: dict[str, tuple[str, ...]]
                              ) -> dict[str, dict[int, tuple[float, float, float]]]:
        """La décomposition de :meth:`decomposition`, groupe de régimes par
        groupe de régimes, chaque groupe réunissant les régimes du modèle que
        ``groupes`` lui donne (``REGIMES_DU_MODELE``, ``GROUPES_DU_MODELE``).

        Chaque année rend trois indices, un l'année ``depuis`` : les têtes du
        groupe, sa pension moyenne relative, et sa dépense rapportée au PIB. Les
        deux premiers se confrontent à la figure 2.7 du COR, le troisième à sa
        figure 2.6. C'est le troisième qui dit ce que le groupe pèse dans
        l'écart : un retraité de régime n'est pas une personne, et le COR et
        la grille ne comptent pas les polypensionnés de la même façon — une
        pension moyenne d'un régime peut s'écarter sans que sa masse le fasse.
        Un groupe sans tête l'année ``depuis`` est absent.

        La dépense d'un groupe du COR compte sa réversion, et les masses par
        régime n'ont que les droits directs. Depuis 2018, l'Agirc-Arrco et
        l'Ircantec portent chacune leur part de la dépense commune, même
        quand on les examine séparément. Le troisième indice porte cette
        masse à la part de réversion que le COR projette pour l'ensemble
        (:attr:`AvenirAnnuel.facteur_reversion`), comme la base du modèle. La
        réversion reculant de 10,3 à 5,7 % de la dépense d'ici 2070, la
        comparer en droits directs prêtait au modèle deux points de plus en
        2050, cinq en 2070 (action 147, étape 13) ; la part de chaque groupe,
        que le classeur par régime de 2024 publie, suit celle de l'ensemble à
        trois dixièmes près pour LURA et les complémentaires.
        """
        resultat: dict[str, dict[int, tuple[float, float, float]]] = {}
        reference = self.annee(depuis)
        if reference is None or reference.salaire_reel <= 0.0 or reference.pib <= 0.0:
            return resultat

        def mesure(ligne: AvenirAnnuel, regimes: tuple[str, ...]) -> tuple[float, float, float]:
            masse = somme_ordonnee(ligne.masses_regimes.get(regime, 0.0) for regime in regimes)
            tetes = somme_ordonnee(ligne.tetes_regimes.get(regime, 0.0) for regime in regimes)
            relative = masse / tetes / ligne.salaire_reel if tetes > 0.0 else 0.0
            depense = somme_ordonnee(ligne.depense_regime(regime) for regime in regimes)
            return tetes, relative, (depense * ligne.facteur_reversion
                                     / (ligne.pib * ligne.coefficient_constants))

        for groupe, regimes in groupes.items():
            tetes, relative, part = mesure(reference, regimes)
            if tetes <= 0.0 or relative <= 0.0:
                continue
            resultat[groupe] = {}
            for ligne in self.annees:
                if ligne.salaire_reel <= 0.0 or ligne.pib <= 0.0:
                    continue
                t, r, p = mesure(ligne, regimes)
                resultat[groupe][ligne.annee] = (t / tetes, r / relative, p / part)
        return resultat

    def reconstitution(self) -> dict[int, float]:
        """Le passé refait par la mécanique de la projection, année publiée par
        année publiée.

        Chaque valeur rapporte la base que l'ancrage prête au modèle à la
        dépense observée : un si la projection, lancée à rebours depuis la
        dernière année publiée, retrouve ce qui a été dépensé. Elle ne vaut un
        par construction que cette année-là. Les autres disent ce que l'ancrage
        suppose sans le vérifier : que l'écart du modèle au réel est le même
        pour toutes les générations, et que la part de la réversion ne bouge
        pas. Une mécanique qui ne refait pas le passé n'a pas de raison de
        prédire l'avenir, et l'écart au COR en 2070 en est le symptôme.
        """
        return {ligne.annee: ligne.base_modele / ligne.base
                for ligne in self.annees if not ligne.projete and ligne.base > 0.0}

    def reconstitution_decomposee(self, retraites: SerieAnnuelle,
                                  derives: SerieAnnuelle
                                  ) -> dict[int, tuple[float, float, float]]:
        """La reconstitution du passé en ses trois facteurs, contre l'enquête
        annuelle auprès des caisses de la DREES (action 147, étape 18).

        ``retraites`` compte les PERSONNES qui touchent un droit direct, tous
        régimes réunis, ``derives`` la masse de la réversion, en euros
        courants : les deux viennent de la feuille A-Cadrage de l'EACR. Chaque
        année publiée de leur fenêtre rend trois rapports, un l'année
        d'ancrage, dont le produit est :meth:`reconstitution` : les têtes du
        modèle sur celles de l'enquête ; sa pension de droit direct par tête
        sur celle qu'on tire de la dépense observée, réversion retirée ; et
        ce que la réversion ajoute dans le modèle
        (:attr:`AvenirAnnuel.facteur_reversion`) sur ce qu'elle ajoute à la
        dépense observée. Le rapport des têtes ne mesure pas la grille seule :
        elle n'a pas de départ anticipé pour carrière longue, et le creux de
        2004 à 2009 est le leur.
        """
        ancrage = next((ligne for ligne in reversed(self.annees) if not ligne.projete), None)

        def facteurs(ligne: AvenirAnnuel) -> tuple[float, float, float] | None:
            annee = ligne.annee
            if (ligne.base <= 0.0 or ligne.tetes <= 0.0
                    or not retraites.premiere_annee <= annee <= retraites.derniere_annee
                    or not derives.premiere_annee <= annee <= derives.derniere_annee):
                return None
            directs = ligne.base - derives(annee) * ligne.coefficient_constants
            personnes = retraites(annee)
            if directs <= 0.0 or personnes <= 0.0:
                return None
            return (ligne.tetes / personnes,
                    ligne.base_modele / ligne.facteur_reversion / ligne.tetes
                    / (directs / personnes),
                    ligne.facteur_reversion / (ligne.base / directs))

        reference = facteurs(ancrage) if ancrage is not None else None
        if reference is None:
            return {}
        resultat: dict[int, tuple[float, float, float]] = {}
        for ligne in self.annees:
            if ligne.projete:
                continue
            courants = facteurs(ligne)
            if courants is not None:
                resultat[ligne.annee] = tuple(
                    courant / ref for courant, ref in zip(courants, reference))
        return resultat


@dataclass
class SoldeAnnuel:
    """Une année du bilan : ce qui rentre, ce que chaque système ferait sortir.

    Tout y est en PART DE PIB — l'unité du COR, et la seule où une recette de
    2002 et une projection de 2070 se comparent sans convention d'actualisation.
    ``pib`` porte le produit intérieur brut en millions d'euros courants quand
    il est PUBLIÉ, et zéro sinon : au-delà, un montant en milliards ne serait
    qu'une hypothèse de croissance déguisée en observation.
    """

    annee: int
    #: Le compte est-il projeté par le COR plutôt qu'observé ?
    projete: bool
    #: Ressources du système de retraite, en part de PIB.
    ressources: float
    #: Dépenses du système de retraite, en part de PIB, système actuel.
    depenses: float
    rapports: dict[str, float]
    #: PIB en millions d'euros courants, ou zéro hors de la fenêtre publiée.
    pib: float
    #: Ce que la branche famille et le fonds de solidarité vieillesse versent
    #: pour des droits que les scénarios notionnels ne servent pas, en part de
    #: PIB : une recette du système actuel, jamais la leur.
    retrait: float = 0.0
    #: Rapport de la recette de chaque système à celle du système actuel. Vide
    #: vaut un partout, c'est-à-dire l'ancienne convention : des recettes qui
    #: ne réagissent à rien.
    rapports_recettes: dict[str, float] = field(default_factory=dict)
    #: Part des ressources qui est une cotisation assise sur un revenu
    #: d'activité, la seule sur laquelle un changement de taux ait prise.
    part_contributive: float = 0.0
    #: Part des ressources qui est un impôt ou une taxe affectés : CSG, taxe
    #: sur les salaires, forfait social, C3S, taxes agricoles. Le scénario 6
    #: ne les reconduit pas, et ``ressources_de`` dit pourquoi.
    part_impots: float = 0.0
    #: La part de ``retrait`` dont la recette arrive par l'impôt et non par un
    #: transfert : ce que le fonds de solidarité vieillesse verse aux régimes,
    #: financé par une CSG qui est dans ``part_impots``. Qui retire le poste en
    #: entier doit cesser de retirer cette ligne — sans quoi la même somme
    #: sortirait deux fois.
    retrait_par_impot: float = 0.0
    #: Part des ressources qui est une subvention d'équilibre : ce que le budget
    #: de l'État comble aux régimes dont les cotisants ont disparu avant les
    #: retraités — la SNCF, les mines, les marins. Le scénario 6 ne la reconduit
    #: pas, et ``ressources_de`` dit pourquoi.
    part_subventions: float = 0.0
    #: Ce que le système prélève, rapporté à l'ASSIETTE des revenus d'activité
    #: et non au PIB. Zéro quand l'assiette n'est pas chargée, et la convention
    #: « assiette » se replie alors sur l'ancienne.
    taux_prelevement: float = 0.0
    #: Le taux unique que la proposition substitue à tous les autres.
    taux_liberal: float = 0.0
    #: Ce que l'âge légal de 65 ans fait à l'ASSIETTE sur laquelle ce taux est
    #: prélevé. L'assiette mesurée est celle que le COR projette, donc aux âges
    #: de départ du droit en vigueur ; sous la proposition, qui partait avant
    #: 65 ans travaille jusque-là, et cotise. Le facteur est le rapport des
    #: revenus d'activité de la grille sous les deux âges, pondérée par les
    #: cotisants comme la recette : un avant la bascule, plus de un après.
    facteur_assiette: float = 1.0
    #: Ce que les cotisants des caisses encore à part versent au-dessus de ce
    #: taux, caisse par caisse, en part de PIB : elles gardent leurs cotisations
    #: jusqu'à leur entrée au compte (décisions 40 et 154 du programme ;
    #: :class:`~.integration_complementaires.CotisationsAPart`). Vide quand
    #: toutes y sont entrées.
    cotisations_au_dela: dict[str, float] = field(default_factory=dict)
    #: Année à compter de laquelle ce taux s'applique. Avant elle, le
    #: scénario 6 prélève les taux réels comme tout le monde.
    annee_bascule: int = 0
    #: Comment la recette du scénario 6 est établie : ``assiette``, en
    #: appliquant son taux à l'assiette mesurée, ou ``rapport``, l'ancienne
    #: convention, qui lui appliquait un rapport de taux légaux.
    convention_recette: str = CONVENTION_RAPPORT
    #: Part de la masse versée qui est une pension de RÉVERSION, et que le
    #: rapport ne décrit pas — ``masse_du_scenario`` dit pourquoi.
    part_derives: float = 0.0
    #: Les scénarios notionnels reconduisent-ils la réversion ? Non, depuis le
    #: 19 septembre 2026 : elle est un avantage non contributif, et ils les
    #: retirent tous. Voir ``CONVENTIONS_REVERSION``.
    reversion_servie: bool = False
    #: La bascule a-t-elle eu lieu ? Ne sert qu'aux réformes PROSPECTIVES, qui
    #: sont le système actuel avant elle et servent donc sa réversion ;
    #: après, elles ne la servent plus, à personne.
    reforme_en_vigueur: bool = True
    #: La part de la réversion du droit actuel que le scénario 6 sert encore :
    #: un avant la bascule, puis celle du stock des réversions servies à la
    #: bascule, qu'il garde jusqu'à leur extinction (décision 16 du programme,
    #: :mod:`.reversion_gardee`). Zéro par défaut : aucune réversion.
    part_reversion_gardee: float = 0.0
    #: Part de chaque poste dans les ressources de l'année, au découpage du
    #: COR (``equilibre.POSTES``). ``part_contributive``, ``part_impots`` et
    #: ``part_subventions`` en sont des sommes ; le détail sert au tableau
    #: poste par poste, et à rien d'autre.
    parts: dict[str, float] = field(default_factory=dict)
    #: Ce que chaque payeur verse, en part de PIB : la branche famille,
    #: l'assurance chômage, le fonds de solidarité vieillesse. Les « dont »
    #: du tableau poste par poste.
    versements: dict[str, float] = field(default_factory=dict)
    #: Ce que les scénarios notionnels en perdent, payeur par payeur : les
    #: seules lignes dont le droit est supprimé (``PosteTransfert.
    #: droit_supprime``), dont la somme est ``retrait``. Les cotisations
    #: versées au nom d'une personne leur restent, le compte les crédite.
    retraits: dict[str, float] = field(default_factory=dict)
    #: Ce que l'assurance chômage et l'assurance maladie cotisent dans la
    #: proposition, à compter de la bascule, pour les chômeurs et les malades
    #: (décisions 97 et 99 du programme), en part de PIB : ce que le fonds de
    #: solidarité cotise pour eux dans le système actuel, au même tarif. Le
    #: fonds vit d'une CSG que la proposition ne garde pas.
    cotisations_des_assurances: float = 0.0
    #: Ce que la TVA à taux unique rapporte DE PLUS que les quatre taux
    #: d'aujourd'hui, en part de PIB, et que la proposition affecte à sa
    #: retraite : zéro avant la bascule, et zéro quand la TVA n'est pas
    #: réformée. ``tva_garantie`` et ``tva_de`` disent où elle va.
    tva_liberal: float = 0.0
    #: La part de TVA qui va déjà aux retraites, la compensation de la réduction
    #: générale à l'Agirc-Arrco, en part de PIB (``donnees/tva.py``,
    #: ``TvaGardee``), sous la variante où la proposition la garde. Zéro par
    #: défaut : l'État la reprend dès la bascule, comme les autres impôts
    #: affectés (décision 155 du programme, qui revient sur la 79).
    tva_gardee: float = 0.0
    #: Le point de taxe sur la valeur du terrain que la proposition donne aux
    #: retraites, sur les deux de sa LVT (décision 80), en part de PIB
    #: (``donnees/lvt.py``). Zéro avant la bascule.
    lvt_retraites: float = 0.0
    #: La garantie vieillesse de la proposition, nette de ce que les
    #: successions en reprennent, en part de PIB : celle de la trajectoire
    #: (``AvenirAnnuel``), que le chiffrage pour une loi de finances compte.
    #: Zéro avant la bascule. C'est la première chose que la TVA paie.
    garantie_liberal: float = 0.0
    #: Ce que la branche famille rembourse encore aux scénarios 3 et 5 après
    #: leur bascule, en part de PIB : les majorations pour enfants des
    #: pensions liquidées avant elle, qu'ils servent toujours. La ligne
    #: « majorations » de la CNAF, au prorata de ce que ces pensions pèsent
    #: (``AvenirAnnuel.part_stock``).
    majorations_stock: float = 0.0
    #: Ce que la CSG, la CRDS, la Casa et la cotisation maladie des
    #: complémentaires prennent vraiment à la masse des pensions, et l'année
    #: publiée dont il est le taux (``DepensesRetraite.taux_effectif``) : la
    #: dépense nette en vient. Le même pour tous les systèmes, la proposition ne
    #: changeant pas les prélèvements (action 138, étape 3).
    taux_effectif: float = 0.0
    annee_taux_effectif: int = 0

    def _tva_affectee(self, scenario: str) -> float:
        """Toute la TVA affectée à un système, en part de PIB : au scénario 6 seul.

        Jamais négative : un taux unique sous le taux moyen d'aujourd'hui
        coûterait, et une baisse de TVA ne se prend pas sur la retraite.
        """
        if scenario != "notionnel_liberal" or not 0 < self.annee_bascule <= self.annee:
            return 0.0
        return max(self.tva_liberal, 0.0)

    def tva_garantie(self, scenario: str) -> float:
        """La part de la TVA qui paie la garantie vieillesse, en part de PIB.

        LA TVA PAIE D'ABORD LA GARANTIE. Décision du Parti libéral, 23
        septembre 2026 : la garantie vieillesse est « financée par l'impôt »,
        et la TVA à taux unique est cet impôt. Elle en paie donc le coût net,
        et le régime unique ne reçoit que ce qui reste — sans quoi il
        afficherait un excédent qui n'est pas le sien, puisqu'il paie la
        garantie, et un coefficient d'équilibre qui promettrait de relever
        toutes les pensions avec l'argent des plus modestes. Quand la TVA ne
        suffit pas à la garantie, le reste est à la charge du budget, comme
        avant elle.
        """
        return min(self._tva_affectee(scenario), max(self.garantie_liberal, 0.0))

    def tva_de(self, scenario: str) -> float:
        """La TVA qui entre au régime d'un système, en part de PIB.

        DÉCISION DU PARTI LIBÉRAL, 23 SEPTEMBRE 2026. Les quatre taux de TVA
        cèdent la place à un taux unique, et ce qu'il rapporte de plus va à la
        retraite de la proposition, à compter de la bascule : la garantie
        vieillesse d'abord (``tva_garantie``), le régime unique ensuite. Ce
        n'est pas une cotisation : elle n'est portée au compte de personne et
        n'ouvre aucun droit. Elle comble ce que le compte notionnel laisse, et
        tient lieu du coefficient d'équilibre, qui rognerait sinon toutes les
        pensions. Aucun autre système ne la reçoit : ils ne sont pas la
        proposition.
        """
        return self._tva_affectee(scenario) - self.tva_garantie(scenario)

    def _proposition_en_vigueur(self, scenario: str) -> bool:
        return scenario == "notionnel_liberal" and 0 < self.annee_bascule <= self.annee

    def cotisations_au_dela_de(self, scenario: str) -> float:
        """Ce qu'un système encaisse au-dessus du taux unique, en part de PIB : la
        proposition seule, à compter de sa bascule, tant que des caisses restent à
        part. L'ancienne convention de recette l'a déjà dans son rapport de taux."""
        if not self._proposition_en_vigueur(scenario) or not self.recette_par_assiette:
            return 0.0
        return somme_ordonnee(self.cotisations_au_dela.values())

    def tva_gardee_de(self, scenario: str) -> float:
        """La part de TVA des retraites qu'un système garde, en part de PIB.

        UNE VARIANTE depuis le 31 décembre 2026. La décision 79 du programme, du 7
        novembre, laissait à la proposition ce seul impôt affecté ; la 155 le lui
        retire : l'argent de l'État cesse pour toutes les caisses en 2026,
        l'Agirc-Arrco comprise. ``Parametres.tva_des_retraites_gardee`` la
        rétablit, pour mesurer ce qu'elle pesait. Elle va à la proposition seule,
        à compter de sa bascule, et sous la convention de l'assiette : l'ancienne
        ne retire pas ces impôts, et la part de TVA y est encore — l'ajouter la
        compterait deux fois.
        """
        if not self._proposition_en_vigueur(scenario) or not self.recette_par_assiette:
            return 0.0
        return max(self.tva_gardee, 0.0)

    def lvt_de(self, scenario: str) -> float:
        """La taxe sur la valeur du terrain qui entre au régime d'un système,
        en part de PIB.

        DÉCISION DU PARTI LIBÉRAL, 7 NOVEMBRE 2026 (80 et 81 du programme) : la
        taxe foncière devient une taxe sur la valeur du terrain à 2 %, dont un
        point va aux retraites, dès les mois qui suivent le vote. Comme la TVA
        à taux unique, ce n'est pas une cotisation : elle n'est portée au
        compte de personne et n'ouvre aucun droit. Aucun autre système ne la
        reçoit.
        """
        if not self._proposition_en_vigueur(scenario):
            return 0.0
        return max(self.lvt_retraites, 0.0)

    def cotisations_des_assurances_de(self, scenario: str) -> float:
        """Ce que l'assurance chômage et l'assurance maladie versent au régime
        d'un système pour les chômeurs et les malades, en part de PIB.

        DÉCISIONS 97 ET 99 DU PROGRAMME, 9 NOVEMBRE 2026 : « L'assurance
        maladie et l'assurance chômage » cotisent pour eux, et leurs propres
        cotisations montent pour le payer. À la proposition seule, à compter de
        sa bascule et sous la convention de l'assiette : l'ancienne reconduit
        les impôts affectés, d'où le fonds de solidarité tire ce qu'il cotise
        dans les autres systèmes. Le prix est le forfait d'aujourd'hui, 90 % du
        Smic ; l'autre qu'envisage la décision 97, 18 % de l'allocation, reste
        à choisir.
        """
        if not self._proposition_en_vigueur(scenario) or not self.recette_par_assiette:
            return 0.0
        return self.cotisations_des_assurances

    def recettes_affectees_de(self, scenario: str) -> float:
        """Les recettes hors du travail de la proposition, en part de PIB : le
        point de LVT et, sous la variante qui la garde, la part de TVA. Elles
        entrent au régime, la garantie vieillesse restant à la charge du budget —
        le solde garantie comprise est le même de quelque côté qu'on les range."""
        return self.tva_gardee_de(scenario) + self.lvt_de(scenario)

    def depense(self, scenario: str) -> float:
        """Ce que le système coûterait cette année-là, en part de PIB.

        Le rapport ne multiplie que la part des droits DIRECTS de la base : il
        ne décrit qu'eux, et ``masse_du_scenario`` dit pourquoi.
        """
        return masse_du_scenario(self.depenses, self.part_derives,
                                 self.rapports[scenario], scenario,
                                 self.reversion_servie, self.reforme_en_vigueur,
                                 self.part_reversion_gardee)

    def depense_nette(self, scenario: str) -> float:
        """La même dépense, nette des prélèvements sociaux que ses pensions
        paient, en part de PIB : ce que l'Ageing Report publie à côté de la
        brute, sans l'impôt sur le revenu, que le dépôt n'agrège pas. La
        garantie vieillesse, comme l'ASPA, n'en paie pas : elle n'est pas plus
        dans la nette que dans ``depense``."""
        return self.depense(scenario) * (1.0 - self.taux_effectif)

    def ressources_de(self, scenario: str) -> float:
        """Ce qu'un système peut compter comme ressources, en part de PIB.

        Le système actuel encaisse tout. Un scénario notionnel perd deux
        choses, et il faut les distinguer parce qu'elles n'ont pas la même
        cause.

        LA RECETTE SUIT LE DROIT. Aucun scénario notionnel ne sert les
        majorations pour enfants ni le minimum vieillesse : il ne peut pas
        compter ce que la CNAF et le fonds de solidarité vieillesse versent
        pour ces droits-là. C'est ``retrait``, et il vaut pour les cinq — à
        compter du jour où chacun cesse de servir ces droits : dès l'origine
        pour les rétroactifs, à la bascule pour les scénarios 3 et 5, qui sont
        avant elle le système actuel. Ce qui est COTISÉ au nom d'une personne,
        il le garde, quel que soit le payeur : son compte porte les cotisations
        de la CNAF pour les parents au foyer, celles du fonds de solidarité
        pour les chômeurs et les malades, et celles de l'Unédic pour les points
        des chômeurs. Le dépôt retirait les deux premières jusqu'au 1er janvier
        2027, et laissait vides les années qu'elles paient.
        Et les scénarios 3 et 5 gardent, après leur bascule, ce que la
        branche famille rembourse des majorations des pensions liquidées avant
        elle : ils les servent toujours (``majorations_stock``). Ils les
        perdaient toutes jusqu'au 23 septembre 2026, 0,19 point de PIB en 2026.

        LA RECETTE SUIT LE TAUX. Le scénario 6 remplace tous les taux par 18 %
        à compter de la bascule ; ce qui est prélevé baisse donc, et la part
        COTISÉE des ressources baisse avec. Mais caisse par caisse : celle qui a
        des réserves garde ses cotisations jusqu'à son entrée au compte, et ses
        cotisants versent jusque-là plus que 18 % (décisions 40 et 154 du
        programme ; ``cotisations_au_dela_de``).

        LA CONTRIBUTION D'ÉQUILIBRE DE L'ÉTAT DISPARAÎT, ET L'ÉTAT COTISE À
        18 % COMME TOUT EMPLOYEUR. C'est une décision du Parti libéral, prise
        le 19 septembre 2026, et elle était jusque-là un ACCIDENT DE
        CONSTRUCTION plutôt qu'un choix : ce poste est marqué ``contributive``
        dans ``equilibre.py``, il entre donc dans ``part_contributive`` — 77,3 %
        des ressources, dont 65,6 de cotisations et 11,7 de contribution — et
        se trouve remplacé par les 18 %, sans que rien ne l'écrive. Le raccord
        est juste parce que l'assiette est celle des salaires et traitements de
        TOUTES les branches : les traitements des fonctionnaires y sont, et les
        18 % qu'on leur applique SONT ce que l'État verse désormais. Reconduire
        la contribution en plus la compterait deux fois.

        LES SUBVENTIONS D'ÉQUILIBRE NE SONT PAS RECONDUITES NON PLUS, et
        l'argument n'est pas comptable mais logique. Une subvention d'équilibre
        comble le compte d'un régime dont les cotisants ont disparu avant les
        retraités — la SNCF, les mines, les marins. **Le scénario 6 fusionne
        tous les régimes : cette catégorie cesse d'exister.** Il n'y a plus de
        retraité sans cotisants dès lors qu'il n'y a plus qu'un régime, et donc
        plus rien à équilibrer par le budget. Les pensions de ces régimes-là
        sont servies comme les autres : pour partie recalculées à la baisse par
        le notionnel, pour partie portées par les cotisants du système unifié.
        Décision du Parti libéral, 19 septembre 2026.

        Elle coûte 0,27 point de PIB au scénario 6, et c'est un coût qu'il faut
        se réjouir de payer : reconduire une subvention dont l'objet a disparu
        était l'hypothèse la plus flatteuse du modèle.

        LES IMPÔTS ET TAXES AFFECTÉS NE SONT PAS RECONDUITS — 14,1 % des
        ressources, 57 milliards en 2024. Décision du Parti libéral, 19
        septembre 2026, et il faut dire par quel argument elle NE passe PAS :
        on avait cru un temps que ce poste compensait les allègements généraux
        de cotisations patronales, qu'un système sans exonération ne consent
        pas, puis, le 19 septembre 2026, qu'il n'en portait rien, le compte de
        la CNAV n'ayant aucune ligne de TVA. Le COR dit le contraire pour le
        système entier (rapport annuel de 2026, tableau 2.2) : les impôts sur
        les revenus d'activité et sur la consommation, TVA reversée à
        l'Agirc-Arrco comprise, portent cette compensation. Ni l'une ni
        l'autre lecture ne fonde la décision, et l'argument qui vaut est celui
        qui vaut pour les 18 % : **un compte notionnel ne crédite que ce qui
        est assis sur un revenu d'activité.** Un impôt affecté n'acquiert de
        droits à personne ; le porter au crédit d'un système qui ne rend que ce
        qui a été cotisé, c'est lui prêter une recette sans contrepartie.

        LA TVA À TAUX UNIQUE Y RENTRE, et elle seule. Décision du Parti
        libéral, 23 septembre 2026 : ce qu'un taux unique de TVA rapporte de
        plus que les quatre taux d'aujourd'hui est affecté à la proposition, à
        compter de la bascule — à sa garantie vieillesse d'abord, à son régime
        ensuite. Le même argument la laisse hors de tout compte — elle
        n'acquiert de droits à personne —, mais elle n'y prétend pas : elle
        comble le déficit que les comptes laissent. ``tva_de`` dit pourquoi,
        et ``donnees/tva.py`` combien.

        UN POINT DE TAXE SUR LA VALEUR DU TERRAIN ENTRE. Décisions du Parti
        libéral, 7 novembre 2026 (80 et 81 du programme) : la taxe foncière
        devient une taxe sur la valeur du terrain à 2 %, dont un point aux
        retraites, 1,3 point de PIB, dès la bascule. ``lvt_de`` dit pourquoi,
        ``donnees/lvt.py`` combien. La fraction de TVA qui va déjà aux retraites —
        la compensation de la réduction générale à l'Agirc-Arrco, 0,36 point de PIB
        en 2026 — restait avec elle (décision 79) ; elle part avec les autres
        impôts affectés depuis le 31 décembre 2026 (décision 155), et n'est plus
        qu'une variante (``tva_gardee_de``).

        ET IL FAUT LE RETIRER UNE FOIS, PAS DEUX. Ce que le fonds de solidarité
        vieillesse verse pour le minimum vieillesse vient d'une CSG rangée dans
        ce poste, et il sortait DÉJÀ par ``retrait``, lu du côté de ce
        versement. Retirer le poste en entier sans toucher au retrait le ferait
        sortir deux fois. ``retrait_par_impot`` est cette somme, et elle est
        rendue au retrait à l'instant où le poste s'en va.

        CE QUE LE FONDS COTISAIT, LES ASSURANCES LE COTISENT (décisions 97 et
        99 du programme, 9 novembre 2026) : ``cotisations_des_assurances_de``.
        """
        if scenario == "actuel":
            return self.ressources
        if scenario in CLES_PROSPECTIVES and 0 < self.annee < self.annee_bascule:
            # AVANT LA BASCULE, UN SCÉNARIO « DÈS LA BASCULE » EST LE SYSTÈME
            # ACTUEL : il en sert les pensions — son rapport de dépense vaut un
            # —, il en encaisse donc toutes les recettes. Leur retirer déjà les
            # transferts des droits non contributifs, 1,18 point de PIB en 2025,
            # leur prêtait un déficit que leur construction seule fabriquait.
            return self.ressources
        if scenario == "notionnel_liberal" and self.recette_par_assiette:
            # Le taux plein sur l'assiette mesurée, et ce que versent en plus les
            # cotisants des caisses encore à part. Trois postes ne sont pas
            # reconduits — la contribution d'équilibre, qui est REMPLACÉE par
            # les 18 % appliqués aux traitements ; les subventions, dont la
            # fusion supprime l'objet ; les impôts affectés, qui n'acquièrent
            # de droits à personne. Ce qui reste : les transferts et les autres
            # produits, 7 % des ressources de 2024.
            pleine = (self.ressources * self.taux_liberal / self.taux_prelevement
                      * self.facteur_assiette + self.cotisations_au_dela_de(scenario))
            autres = self.ressources * (1.0 - self.part_contributive
                                        - self.part_subventions
                                        - self.part_impots)
            # La CSG du fonds de solidarité vieillesse vient de sortir avec le
            # poste : la retirer encore ici la retirerait deux fois. La TVA à
            # taux unique y rentre, à sa place : voir ``tva_de`` ; le point de
            # LVT aussi (``recettes_affectees_de``).
            return (pleine + autres - (self.retrait - self.retrait_par_impot)
                    + self.cotisations_des_assurances_de(scenario)
                    + self.tva_de(scenario) + self.recettes_affectees_de(scenario))
        rapport = self.rapports_recettes.get(scenario, 1.0)
        cotisees = self.ressources * self.part_contributive
        autres = self.ressources - cotisees
        return (cotisees * rapport + autres - self._retrait_de(scenario)
                + self.tva_de(scenario) + self.recettes_affectees_de(scenario))

    def _retrait_de(self, scenario: str) -> float:
        """Ce qu'un scénario notionnel retire, une fois sa bascule passée.

        ``retrait`` entier, sauf pour les scénarios 3 et 5 : les majorations
        des pensions qu'ils servent encore selon le droit actuel restent
        remboursées par la branche famille.
        """
        if scenario in CLES_PROSPECTIVES:
            return self.retrait - self.majorations_stock
        return self.retrait

    @property
    def recette_par_assiette(self) -> bool:
        """La convention du programme s'applique-t-elle à cette année ?

        Trois conditions, et la moindre manquante fait retomber sur l'ancienne
        convention plutôt que sur une division par zéro : la convention doit
        être demandée, l'assiette doit avoir été chargée, et la bascule doit
        avoir eu lieu — avant elle, le scénario 6 prélève les taux réels comme
        tout le monde.
        """
        return (
            self.convention_recette == CONVENTION_ASSIETTE
            and self.taux_prelevement > 0.0
            and self.taux_liberal > 0.0
            and 0 < self.annee_bascule <= self.annee
        )

    def solde(self, scenario: str) -> float:
        """Ressources moins dépenses, en part de PIB. Négatif : besoin de financement."""
        return self.ressources_de(scenario) - self.depense(scenario)

    def coefficient(self, scenario: str) -> float:
        """Facteur par lequel multiplier toutes les pensions pour tomber juste.

        Un quand le système s'équilibre, moins de un quand il faut rogner. Zéro
        rendu — plutôt qu'une division par zéro — si le système ne sert rien.
        """
        depense = self.depense(scenario)
        return self.ressources_de(scenario) / depense if depense > 0.0 else 0.0

    def solde_meur(self, scenario: str) -> float:
        """Le même solde en millions d'euros courants, et zéro si le PIB manque."""
        return self.solde(scenario) * self.pib

    def ressources_meur(self) -> float:
        """Ce qui rentre, en millions d'euros courants, et zéro si le PIB manque.

        Une part de PIB ne parle qu'à qui sait ce qu'est le PIB. Les euros, si —
        et c'est en euros que la page ouvre, avant de passer aux parts, qui sont
        la seule unité où 1959 et 2070 se comparent.
        """
        return self.ressources * self.pib

    def depense_meur(self, scenario: str) -> float:
        """Ce qui sort, en millions d'euros courants, et zéro si le PIB manque."""
        return self.depense(scenario) * self.pib

    def postes_ressources(self, scenario: str) -> dict[str, float]:
        """Les ressources d'un système, poste par poste, en part de PIB.

        C'est ``ressources_de`` écrit ligne à ligne, au découpage du rapport
        annuel du COR, et les lignes somment exactement au total : la même
        règle est appliquée à chaque poste, jamais une autre. Les postes du
        COR sont rendus sous leur code (``POSTES_RESSOURCES``) ; les « dont »
        (``DONT_COTISATIONS``, ``DONT_TRANSFERTS``, ``DONT_IMPOTS``) en détaillent
        trois et ne s'ajoutent pas au total.

        LE SYSTÈME ACTUEL encaisse chaque poste tel que le COR le publie, et
        les « dont » sont ce que la branche famille, l'assurance chômage et le
        fonds de solidarité vieillesse versent réellement — lus chez le payeur
        dans la fenêtre connue, à part constante des ressources ailleurs.

        LA PROPOSITION, à compter de la bascule et sous la convention de
        l'assiette, remplace la ligne des cotisations par 18 % de l'assiette
        des revenus d'activité, plus ce que versent au-dessus les cotisants des
        caisses encore à part (``cotisations_au_dela``), et met deux postes à
        zéro — la contribution
        d'équilibre de l'État, remplacée par ces 18 % appliqués aux
        traitements ; les subventions d'équilibre, dont la fusion des régimes
        supprime l'objet. Les impôts et taxes affectés, qui n'acquièrent de
        droits à personne, ne sont pas reconduits : le poste ne porte plus
        que son point de taxe sur la valeur du terrain (``impots_lvt``) et, sous
        les variantes qui les portent, la part de TVA qu'elle garderait
        (``impots_tva_gardee``) et la TVA à taux unique — ce qu'il en reste une
        fois la garantie vieillesse payée —, sur sa ligne ``impots_tva``.
        Des transferts, elle ne garde que ce qui ne paie pas un droit qu'elle
        a supprimé. ``ressources_de`` dit pourquoi, décision
        par décision.

        LES SCÉNARIOS 3 ET 5, avant la bascule, sont le système actuel, et
        leurs postes sont les siens : ``ressources_de`` dit pourquoi.

        LES AUTRES SCÉNARIOS NOTIONNELS, et la proposition avant sa bascule,
        gardent chaque poste à sa valeur, la part cotisée multipliée par le
        rapport de recette, et retranchent chez le payeur ce qu'ils ne peuvent
        pas compter : les deux transferts sur leur ligne, la CSG du fonds de
        solidarité sur celle de l'impôt.
        """
        total = self.ressources
        parts = self.parts
        famille = self.versements.get("famille", 0.0)
        chomage = self.versements.get("chomage", 0.0)
        solidarite = self.versements.get("solidarite", 0.0)
        # Ce qu'un scénario notionnel perd de chaque versement : les lignes
        # dont le droit est supprimé, et elles seules.
        retire = dict(self.retraits)
        if scenario in CLES_PROSPECTIVES and "famille" in retire:
            # Les majorations du stock restent remboursées : ``_retrait_de``.
            retire["famille"] -= self.majorations_stock
        garde_famille = famille - retire.get("famille", 0.0)
        garde_chomage = chomage - retire.get("chomage", 0.0)
        garde_solidarite = solidarite - retire.get("solidarite", 0.0)
        if scenario == "actuel" or (scenario in CLES_PROSPECTIVES
                                    and 0 < self.annee < self.annee_bascule):
            postes = {code: total * parts.get(code, 0.0) for code in POSTES_RESSOURCES}
            postes["transferts_famille"] = famille
            postes["transferts_chomage"] = chomage
            postes["transferts_assurances"] = 0.0
            postes["impots_solidarite"] = solidarite
            postes["impots_tva"] = 0.0
            postes["impots_tva_gardee"] = 0.0
            postes["impots_lvt"] = 0.0
        elif scenario == "notionnel_liberal" and self.recette_par_assiette:
            tva = self.tva_de(scenario)
            gardee, lvt = self.tva_gardee_de(scenario), self.lvt_de(scenario)
            assurances = self.cotisations_des_assurances_de(scenario)
            postes = {
                "cotisations": (total * self.taux_liberal / self.taux_prelevement
                                * self.facteur_assiette + self.cotisations_au_dela_de(scenario)),
                "contribution_equilibre_etat": 0.0,
                "subventions_equilibre": 0.0,
                "impots_et_taxes": tva + gardee + lvt,
                "transferts": (total * parts.get("transferts", 0.0)
                               - retire.get("famille", 0.0)
                               - retire.get("chomage", 0.0) + assurances),
                "autres_produits": total * parts.get("autres_produits", 0.0),
                "transferts_famille": garde_famille,
                "transferts_chomage": garde_chomage,
                "transferts_assurances": assurances,
                "impots_solidarite": 0.0,
                "impots_tva": tva,
                "impots_tva_gardee": gardee,
                "impots_lvt": lvt,
            }
        else:
            rapport = self.rapports_recettes.get(scenario, 1.0)
            tva = self.tva_de(scenario)
            gardee, lvt = self.tva_gardee_de(scenario), self.lvt_de(scenario)
            postes = {
                "cotisations": total * parts.get("cotisations", 0.0) * rapport,
                "contribution_equilibre_etat":
                    total * parts.get("contribution_equilibre_etat", 0.0) * rapport,
                "subventions_equilibre": total * parts.get("subventions_equilibre", 0.0),
                "impots_et_taxes": (total * parts.get("impots_et_taxes", 0.0)
                                    - retire.get("solidarite", 0.0) + tva + gardee + lvt),
                "transferts": (total * parts.get("transferts", 0.0)
                               - retire.get("famille", 0.0)
                               - retire.get("chomage", 0.0)),
                "autres_produits": total * parts.get("autres_produits", 0.0),
                "transferts_famille": garde_famille,
                "transferts_chomage": garde_chomage,
                "transferts_assurances": 0.0,
                "impots_solidarite": garde_solidarite,
                "impots_tva": tva,
                "impots_tva_gardee": gardee,
                "impots_lvt": lvt,
            }
        postes["cotisations_au_dela"] = self.cotisations_au_dela_de(scenario)
        postes["transferts_autres"] = (postes["transferts"] - postes["transferts_famille"]
                                       - postes["transferts_chomage"]
                                       - postes["transferts_assurances"])
        postes["impots_autres"] = (postes["impots_et_taxes"] - postes["impots_solidarite"]
                                   - postes["impots_tva"] - postes["impots_tva_gardee"]
                                   - postes["impots_lvt"])
        return postes

    def postes_depenses(self, scenario: str) -> dict[str, float]:
        """Ce qu'un système verse, en trois lignes et en part de PIB.

        ``droits_directs`` et ``droits_derives`` somment exactement à
        ``depense`` : la première est la part directe de la base multipliée
        par le rapport du système, la seconde est ce que ``masse_du_scenario``
        y ajoute — la réversion entière pour le système actuel, rien pour un
        scénario notionnel qui ne la sert pas. ``garantie_vieillesse`` est la
        composante que l'impôt finance, redite ici pour la proposition et
        nulle pour les autres : elle n'entre pas dans ``depense``, et ce
        tableau ne l'y ajoute pas non plus.
        """
        base = self.depenses
        directe_base = base * (1.0 - self.part_derives)
        if scenario == "actuel":
            return {
                "droits_directs": directe_base,
                "droits_derives": base * self.part_derives,
                "garantie_vieillesse": 0.0,
            }
        directs = directe_base * self.rapports[scenario]
        garantie = (directe_base * self.rapports.get(COMPOSANTE_GARANTIE, 0.0)
                    if scenario == "notionnel_liberal" else 0.0)
        return {
            "droits_directs": directs,
            "droits_derives": self.depense(scenario) - directs,
            "garantie_vieillesse": garantie,
        }


def annee_d_equilibre(soldes: Iterable[tuple[int, float]]) -> int | None:
    """Première année d'où les ``soldes``, pris par années croissantes, ne
    redeviennent plus négatifs ; ``None`` quand le dernier l'est."""
    equilibree = None
    for annee, valeur in soldes:
        if valeur < 0.0:
            equilibree = None
        elif equilibree is None:
            equilibree = annee
    return equilibree


@dataclass
class Solde:
    """Le bilan du système de retraite, de la première année du COR à son horizon."""

    annees: list[SoldeAnnuel] = field(default_factory=list)
    #: Première année que le COR projette plutôt qu'il n'observe.
    premiere_annee_projetee: int = 0
    #: Niveau du COMPTE observé — ce qui rentre et ce qui sort, sans modèle.
    fiabilite_observee: Fiabilite = Fiabilite.ESTIMEE
    #: Niveau de tout ce qui passe par un rapport de masses, c'est-à-dire de
    #: toutes les colonnes des cinq contrefactuels. Jamais mieux qu'estimé :
    #: aucune institution ne publie le solde d'un système qui n'a pas existé.
    fiabilite: Fiabilite = Fiabilite.ESTIMEE

    @property
    def premiere_annee(self) -> int:
        return self.annees[0].annee

    @property
    def derniere_annee(self) -> int:
        return self.annees[-1].annee

    @property
    def derniere_annee_observee(self) -> int:
        return self.premiere_annee_projetee - 1

    def observees(self) -> list[SoldeAnnuel]:
        return [ligne for ligne in self.annees if not ligne.projete]

    def projetees(self) -> list[SoldeAnnuel]:
        return [ligne for ligne in self.annees if ligne.projete]

    def annee(self, millesime: int) -> SoldeAnnuel | None:
        for ligne in self.annees:
            if ligne.annee == millesime:
                return ligne
        return None

    def solde_moyen(self, scenario: str, debut: int, fin: int) -> float:
        """Solde moyen sur une fenêtre, en part de PIB.

        C'est l'indicateur par lequel le COR juge la pérennité financière : un
        solde négatif une année donnée ne dit rien, une moyenne négative sur
        quarante ans dit tout.
        """
        lignes = [l for l in self.annees if debut <= l.annee <= fin]
        if not lignes:
            return 0.0
        return somme_ordonnee(ligne.solde(scenario) for ligne in lignes) / len(lignes)

    def premiere_annee_equilibree(self, scenario: str) -> int | None:
        """Première année PROJETÉE à partir de laquelle le système ne retombe
        plus en déficit, jusqu'à l'horizon.

        Une année d'excédent isolée n'en est pas une : le scénario libéral,
        positif en 2029 puis en déficit de 2030 à 2051, faisait écrire à la
        page Coût « les comptes se rééquilibrent en 2029 ». ``None`` quand le
        solde est négatif à l'horizon. La question ne se pose que sur
        l'avenir : le passé est ce qu'il a été.
        """
        return annee_d_equilibre(
            (ligne.annee, ligne.solde(scenario)) for ligne in self.projetees())



@dataclass(frozen=True)
class PensionFinancee:
    """Ce que les comptes financent d'une pension promise, sur la durée du service.

    LE PROBLÈME QUE CETTE CLASSE RÉSOUT. Le site affiche quatre pensions
    calculées sur une même carrière, et la première — le droit en vigueur — se
    lit comme une promesse tenue. Elle ne l'est pas : le système qui la sert
    est en déficit, et le COR projette ce déficit jusqu'en 2070. Un visiteur
    qui partira dans vingt ans lit donc un montant que les comptes de son
    année de départ ne financent pas. Le dire est la seule façon de ne pas
    mentir ; l'écrire en toutes lettres sans le chiffrer serait à peine mieux.

    CE QU'ELLE CALCULE. Le coefficient d'équilibre de ``SoldeAnnuel`` est déjà
    le facteur qui fait tomber une année juste. Il change d'une année à
    l'autre, et une pension se sert vingt ou trente ans : le coefficient de
    l'année du départ FLATTE donc qui part tôt, puisqu'il ignore les années où
    le déficit se creuse. Le coefficient retenu ici est la moyenne des
    coefficients annuels PONDÉRÉE PAR LA SURVIE — ce que le système finance
    sur la durée où la pension est effectivement servie, chaque année comptant
    pour la part des partants encore en vie.

    CE QU'ELLE N'EST PAS. Ce n'est pas une prévision, et le mot « prévision »
    n'a rien à faire ici : rogner toutes les pensions d'un même facteur est
    UNE façon d'équilibrer une année, ce n'est pas celle que le Parlement
    choisira. Les deux autres sont chiffrées à côté — la hausse de cotisation
    qui financerait le même manque, et le déficit laissé tel quel, c'est-à-dire
    emprunté. Aucune des trois n'est plus probable que les autres ; elles
    disent ensemble la TAILLE de l'écart, qui est le seul fait.

    CE QU'ELLE IGNORE. Le quatrième levier — reculer l'âge — ne se chiffre pas
    ici, parce qu'il ne s'applique pas à une pension déjà liquidée : il déplace
    la date du départ, et le simulateur le mesure déjà, en changeant l'âge.
    """

    scenario: str
    #: L'année du départ demandée, telle que la carrière la porte.
    annee_liquidation: int
    #: Première année du service que les comptes du COR couvrent. Elle vaut
    #: ``annee_liquidation`` sauf pour un départ antérieur à ces comptes.
    premiere_annee: int
    #: Dernière année du service couverte : l'horizon du COR, ou la fin de la
    #: courbe de survie quand celle-ci s'éteint avant.
    derniere_annee: int
    #: Coefficient d'équilibre de ``premiere_annee``, le seul qui se vérifie
    #: ligne à ligne dans le tableau de la page Coût.
    coefficient_depart: float
    #: La moyenne pondérée par la survie, sur la fenêtre couverte.
    coefficient: float
    #: Part de la rente — pondérée par la survie, elle aussi — que la fenêtre
    #: couvre. Moins de un quand la pension se sert au-delà de l'horizon du
    #: COR, et la page le dit plutôt que de prolonger une projection.
    part_couverte: float
    #: Le manque de ``premiere_annee``, en part de PIB. Positif quand le
    #: système est en déficit, négatif quand il a une marge.
    manque_pib: float
    #: Le même manque, en points de l'assiette des revenus d'activité.
    points_assiette: float
    #: Le même manque, en hausse relative des ressources cotisées.
    hausse_cotisations: float
    #: L'année de l'assiette qui a servi à convertir le manque en points.
    annee_assiette: int

    @property
    def manque(self) -> float:
        """De combien il faudrait rogner, en part de la pension. Négatif : une marge."""
        return 1.0 - self.coefficient

    @property
    def depart_couvert(self) -> bool:
        """Les comptes couvrent-ils l'année du départ elle-même ?"""
        return self.premiere_annee == self.annee_liquidation

    @property
    def entiere(self) -> bool:
        """La fenêtre couvre-t-elle toute la durée de service de la pension ?"""
        return self.part_couverte >= 0.999

    def servie(self, montant: float, hors_repartition: float = 0.0) -> float:
        """Le montant que les comptes financent, la capitalisation mise à part.

        Le coefficient est celui de la RÉPARTITION : il dit ce que les
        cotisations de l'année paient. Une rente capitalisée sort d'un
        placement déjà constitué, qu'aucun déficit de la répartition
        n'atteint — la multiplier reviendrait à faire porter à l'épargne le
        manque du système qui ne la détient pas.
        """
        return (montant - hors_repartition) * self.coefficient + hors_repartition


def financer(solde: Solde, assiette: AssietteActivite | None, scenario: str,
             annee_liquidation: int,
             poids: Sequence[float]) -> PensionFinancee | None:
    """Ce que les comptes financent de la pension du scénario, à cette date.

    ``poids`` porte, rang par rang à compter de l'année de liquidation, la
    part des partants encore en vie pendant l'année — la courbe de survie de
    la table qui a servi à convertir le capital, prise au milieu de chaque
    année. La pondération ne sort donc pas d'une convention de plus : c'est
    exactement la courbe dont le diviseur a été tiré.

    Rend ``None`` quand aucune année du service n'est couverte par les comptes
    du COR : un départ de 1980 n'a rien à lire dans un bilan qui commence en
    2002, et une page qui afficherait quand même un coefficient inventerait
    une lecture.
    """
    if not solde.annees:
        return None
    debut = max(annee_liquidation, solde.premiere_annee)
    numerateur = 0.0
    couvert = 0.0
    total = 0.0
    for rang, part in enumerate(poids):
        if part <= 0.0:
            continue
        annee = annee_liquidation + rang
        total += part
        ligne = solde.annee(annee)
        if annee < debut or ligne is None:
            continue
        numerateur += part * ligne.coefficient(scenario)
        couvert += part
    if couvert <= 0.0 or total <= 0.0:
        return None
    ligne_depart = solde.annee(debut)
    if ligne_depart is None:
        return None
    manque = -ligne_depart.solde(scenario)
    annee_assiette = assiette.derniere_annee if assiette is not None else 0
    part_assiette = (assiette.part_pib(annee_assiette)
                     if assiette is not None else 0.0)
    cotisees = ligne_depart.ressources_de(scenario) * ligne_depart.part_contributive
    return PensionFinancee(
        scenario=scenario,
        annee_liquidation=annee_liquidation,
        premiere_annee=debut,
        derniere_annee=min(annee_liquidation + len(poids) - 1,
                           solde.derniere_annee),
        coefficient_depart=ligne_depart.coefficient(scenario),
        coefficient=numerateur / couvert,
        part_couverte=couvert / total,
        manque_pib=manque,
        points_assiette=manque / part_assiette if part_assiette > 0.0 else 0.0,
        hausse_cotisations=manque / cotisees if cotisees > 0.0 else 0.0,
        annee_assiette=annee_assiette,
    )

@dataclass
class DetteAnnuelle:
    """Une année du stock : ce que les soldes cumulés depuis le départ pèsent.

    Tout est en PART DE PIB, comme le solde dont elle procède. Un stock POSITIF
    est une dette, un stock NÉGATIF une réserve : le même calcul rend les deux,
    et c'est voulu — un système qui encaisse plus qu'il ne sert accumule autant
    qu'un système qui sert plus qu'il n'encaisse, dans l'autre sens.
    """

    annee: int
    #: Croissance NOMINALE du PIB sur l'année, en fraction : c'est elle qui
    #: érode le stock rapporté au PIB.
    croissance: float
    #: Taux nominal auquel le stock de fin d'année précédente se refinance sur
    #: l'année — ou se place, si c'est une réserve —, en fraction.
    taux: float
    #: Stock en fin d'année, par système, en part de PIB.
    stocks: dict[str, float]
    #: Intérêts de l'année, par système, en part de PIB : ce que le stock de
    #: l'année précédente coûte (ou rapporte, en négatif) avant tout solde.
    interets: dict[str, float]
    #: Le solde de l'année, par système, tel que ``SoldeAnnuel.solde`` le rend.
    soldes: dict[str, float]

    def stock(self, scenario: str) -> float:
        return self.stocks[scenario]

    def interet(self, scenario: str) -> float:
        return self.interets[scenario]

    def solde(self, scenario: str) -> float:
        return self.soldes[scenario]


@dataclass
class Dette:
    """Le stock que les soldes à venir accumulent, de l'année de départ à l'horizon.

    LE SOLDE DIT LE FLUX ; CECI DIT LE STOCK. Un déficit qui se répète devient
    une dette, et une dette porte intérêt : à taux supérieur à la croissance,
    elle grossit d'elle-même, et c'est l'effet « boule de neige » que le solde
    seul ne montre pas. La récurrence est celle de toute dette publique
    rapportée au PIB :

        stock(t) = stock(t−1) × (1 + taux(t)) ÷ (1 + croissance(t)) − solde(t)

    avec, pour que l'identité se vérifie ligne à ligne,

        intérêts(t) = stock(t−1) × taux(t) ÷ (1 + croissance(t))
        stock(t)    = stock(t−1) ÷ (1 + croissance(t)) + intérêts(t) − solde(t)

    LE STOCK PART DE ZÉRO, à la dernière année observée. Ni la dette que le
    système porte aujourd'hui ni les réserves qu'il détient n'y sont : le COR
    les chiffre à part, et les ajouter ferait un stock de deux périmètres. Ce
    que la série dit est donc ce que les soldes À VENIR ajoutent — ou
    retirent —, et rien d'autre.

    LE TAUX EST LU, PAS CHOISI. C'est le taux à un an que la courbe des
    souverains les mieux notés de la zone euro, publiée par la BCE, implique
    pour chaque année : le forward à un an de ``CourbeTauxSansRisque``, celui-là
    même auquel le pilier capitalisé place ses versements. Le pilier et la dette
    lisent ainsi la même courbe, et personne n'a à prévoir un taux. Au-delà de
    la dernière maturité cotée, le taux est prolongé à plat et la fiabilité
    tombe à « estimée ». ``ecart_taux`` déplace ce taux d'un écart constant —
    un point en plus ou en moins —, ce qui est la seule sensibilité que la page
    montre : elle dit ce que le résultat doit à cette lecture.

    LA CROISSANCE EST CELLE DE LA PROJECTION : le PIB nominal de ``Avenir``,
    qui suit les hypothèses du COR composées avec sa trajectoire d'emploi — la
    même série que lit l'indexation des comptes, depuis que la page a cessé de
    se fabriquer un PIB à elle (action 65).

    LA DETTE PUBLIQUE EST POSÉE DESSOUS, PAS MÉLANGÉE. ``dette_publique_observee``
    porte ce que le pays doit déjà, au sens de Maastricht, tel que l'INSEE le
    publie année par année jusqu'au départ ; ``dette_publique`` tient ce
    niveau à plat, en part de PIB, et y ajoute le stock d'un système — comme
    si le reste des administrations publiques maintenait sa dette et que la
    retraite seule la déplaçait. Ce n'est pas une prévision de la dette du
    pays, qui dépend de soldes que ce module ne connaît pas ; c'est l'échelle
    à laquelle le stock d'un système se lit, et la distance entre deux
    systèmes y est exactement la distance entre leurs stocks.
    """

    annees: list[DetteAnnuelle] = field(default_factory=list)
    #: Année de départ, stock nul : la dernière année observée du solde.
    annee_depart: int = 0
    #: Écart appliqué au taux lu sur la courbe, en fraction (0,01 = un point).
    ecart_taux: float = 0.0
    #: Date de la courbe des taux dont le taux est lu.
    date_courbe: str = ""
    #: Dernière année où le taux est lu sur une maturité cotée ; au-delà, il
    #: est prolongé à plat.
    derniere_annee_cotee: int = 0
    #: Niveau du taux : celui de la courbe tant qu'elle est cotée, « estimée »
    #: au-delà. Le stock, lui, n'est jamais mieux qu'estimé.
    fiabilite_taux: Fiabilite = Fiabilite.ESTIMEE
    fiabilite: Fiabilite = Fiabilite.ESTIMEE
    #: La dette des administrations publiques observée, en part de PIB, par
    #: année, jusqu'à l'année de départ incluse. Vide quand la série manque.
    dette_publique_observee: dict[int, float] = field(default_factory=dict)
    #: L'année dont la dette publique observée sert de point de départ :
    #: l'année de départ elle-même, ou la dernière publiée avant elle.
    annee_dette_publique: int = 0

    @property
    def premiere_annee(self) -> int:
        return self.annees[0].annee

    @property
    def dette_publique_depart(self) -> float:
        """Ce que le pays doit au départ, en part de PIB ; zéro sans série."""
        return self.dette_publique_observee.get(self.annee_dette_publique, 0.0)

    def dette_publique(self, scenario: str, millesime: int) -> float:
        """La dette publique de départ, plus ce que le système y a ajouté.

        Le reste des administrations publiques est supposé tenir sa dette à
        plat, en part de PIB : seul le stock du système bouge. À l'année de
        départ, c'est la dette observée ; avant, la fonction ne dit rien de
        plus que ``dette_publique_observee``.
        """
        return self.dette_publique_depart + self.stock(scenario, millesime)

    @property
    def derniere_annee(self) -> int:
        return self.annees[-1].annee

    def annee(self, millesime: int) -> DetteAnnuelle | None:
        for ligne in self.annees:
            if ligne.annee == millesime:
                return ligne
        return None

    def stock(self, scenario: str, millesime: int) -> float:
        """Le stock en fin d'année, et zéro à l'année de départ ou avant."""
        ligne = self.annee(millesime)
        return ligne.stock(scenario) if ligne else 0.0

    def horizon(self, scenario: str) -> float:
        """Le stock à la dernière année, en part de PIB."""
        return self.annees[-1].stock(scenario) if self.annees else 0.0

    def cumul_soldes(self, scenario: str) -> float:
        """Ce que les soldes seuls accumulent, SANS intérêts, en points de PIB.

        Le signe est celui du stock : positif quand les déficits l'emportent.
        C'est le stock qu'on aurait à taux égal à la croissance, et la
        différence avec ``horizon`` est ce que l'effet boule de neige ajoute.
        """
        return -somme_ordonnee(ligne.solde(scenario) for ligne in self.annees)

    def cumul_interets(self, scenario: str) -> float:
        """Les intérêts cumulés sur la période, en points de PIB."""
        return somme_ordonnee(ligne.interet(scenario) for ligne in self.annees)

    def pic(self, scenario: str) -> DetteAnnuelle | None:
        """L'année où le stock est le plus haut, ``None`` s'il n'est jamais positif."""
        haut = None
        for ligne in self.annees:
            if ligne.stock(scenario) > 0.0 and (
                haut is None or ligne.stock(scenario) > haut.stock(scenario)
            ):
                haut = ligne
        return haut

    def premiere_annee_decroissance(self, scenario: str) -> int | None:
        """Première année où une dette positive cesse de croître, ``None`` sinon."""
        precedent = 0.0
        for ligne in self.annees:
            courant = ligne.stock(scenario)
            if precedent > 0.0 and courant < precedent:
                return ligne.annee
            precedent = courant
        return None


def calculer_dette(solde: Solde, avenir: Avenir, courbe: CourbeTauxSansRisque,
                   ecart_taux: float = 0.0,
                   dette_publique: SerieAnnuelle | None = None) -> Dette:
    """Le stock que les soldes projetés accumulent, système par système.

    Rien n'est resimulé : les soldes sont ceux de ``Solde``, le PIB celui de
    ``Avenir``, le taux celui de la courbe. La fonction ne fait que cumuler,
    et c'est ce qui la rend gratuite — et ce qui la borne aux années où le
    solde est PROJETÉ : le passé a été financé, et son stock est ailleurs.

    ``dette_publique`` est la série observée de la dette des administrations
    publiques, en part de PIB. Elle n'entre dans aucun cumul : elle est
    recopiée jusqu'à l'année de départ, et la dernière valeur publiée avant
    ou à cette année devient le point de départ de ``Dette.dette_publique``.
    """
    projetees = solde.projetees()
    if not projetees:
        return Dette()
    scenarios = [scenario for scenario, _ in SCENARIOS]
    stocks = {scenario: 0.0 for scenario in scenarios}
    fiabilite_taux = courbe.fiabilite_publiee
    lignes: list[DetteAnnuelle] = []
    for ligne in projetees:
        precedente = avenir.annee(ligne.annee - 1)
        courante = avenir.annee(ligne.annee)
        if precedente is None or courante is None or precedente.pib <= 0.0:
            break
        croissance = courante.pib / precedente.pib - 1.0
        placement = courbe.placement(ligne.annee - 1, 1)
        taux = placement.taux + ecart_taux
        fiabilite_taux = min(fiabilite_taux, placement.fiabilite)
        interets: dict[str, float] = {}
        soldes: dict[str, float] = {}
        for scenario in scenarios:
            interets[scenario] = stocks[scenario] * taux / (1.0 + croissance)
            soldes[scenario] = ligne.solde(scenario)
            stocks[scenario] = (
                stocks[scenario] / (1.0 + croissance)
                + interets[scenario] - soldes[scenario]
            )
        lignes.append(DetteAnnuelle(
            annee=ligne.annee,
            croissance=croissance,
            taux=taux,
            stocks=dict(stocks),
            interets=interets,
            soldes=soldes,
        ))
    if not lignes:
        return Dette()
    depart = lignes[0].annee - 1
    observee: dict[int, float] = {}
    annee_dette_publique = 0
    if dette_publique is not None:
        for annee in dette_publique.annees():
            if annee <= depart:
                observee[annee] = dette_publique(annee)
                annee_dette_publique = annee
    return Dette(
        annees=lignes,
        annee_depart=depart,
        ecart_taux=ecart_taux,
        date_courbe=courbe.date,
        derniere_annee_cotee=courbe.annee + courbe.maturite_maximale,
        fiabilite_taux=fiabilite_taux,
        fiabilite=Fiabilite.ESTIMEE,
        dette_publique_observee=observee,
        annee_dette_publique=annee_dette_publique,
    )


@dataclass
class Cout:
    """La série complète, et les cumuls qu'on en tire."""

    annees: list[CoutAnnuel] = field(default_factory=list)
    #: La trajectoire de la répartition, passé récent et avenir.
    avenir: Avenir = field(default_factory=Avenir)
    #: Le bilan : ce qui rentre face à ce que chaque système ferait sortir.
    solde: Solde = field(default_factory=Solde)
    #: Le stock que les soldes projetés accumulent, avec intérêts.
    dette: Dette = field(default_factory=Dette)
    #: La BORNE HAUTE de la fourchette : le même bilan et la même dette, si
    #: l'écart de la masse du modèle à la dépense du COR tenait tout entier au
    #: système actuel (:func:`rapport_derive`). Le système actuel n'y bouge pas.
    solde_derive: Solde = field(default_factory=Solde)
    dette_derive: Dette = field(default_factory=Dette)
    #: Année d'expression des euros constants.
    annee_euros: int = 0
    #: Générations effectivement simulées.
    generations: tuple[int, ...] = ()
    #: Cas types que le modèle a refusé de calculer, par motif.
    echecs: dict[str, int] = field(default_factory=dict)
    #: Pondération appliquée aux cas types : ``effectifs`` ou ``egale``.
    ponderation: str = "effectifs"
    #: Datation du départ des cas types : ``droit`` ou ``absolu``.
    liquidation: str = "droit"
    #: L'année du départ de chaque cohorte : comptée toute, ``janvier``, ou au
    #: mois, ses cas types nés toute l'année, ``toute_l_annee``.
    naissances: str = NAISSANCES_EN_JANVIER
    #: Convention de recette du scénario 6 : ``assiette`` ou ``rapport``.
    #: ``assiette`` est celle du programme, et celle que la page affiche depuis
    #: le 19 septembre 2026 ; ``rapport`` reste calculable pour dire ce qu'elle
    #: valait, comme ``ponderation="egale"`` garde l'ancienne pondération.
    convention_recette: str = CONVENTION_ASSIETTE
    #: Poids de chaque cas type la DERNIÈRE année observée — ce que la page
    #: affiche pour dire sur quoi ses agrégats reposent.
    poids: dict[str, float] = field(default_factory=dict)
    #: Les mêmes poids du côté de la RECETTE — les cotisants de chaque caisse
    #: et non ses retraités —, la même année. Égaux aux premiers sous
    #: ``ponderation="egale"``.
    poids_cotisants: dict[str, float] = field(default_factory=dict)
    fiabilite: Fiabilite = Fiabilite.ESTIMEE

    @property
    def premiere_annee(self) -> int:
        return self.annees[0].annee

    @property
    def derniere_annee(self) -> int:
        return self.annees[-1].annee

    def cumul(self, scenario: str) -> float:
        """Cumul depuis la première année, en millions d'euros CONSTANTS.

        Sommer des euros courants de 1959 et de 2024 n'aurait aucun sens : les
        premiers valent une vingtaine de fois les seconds. Le cumul est donc
        celui des montants ramenés à une même unité.
        """
        return somme_ordonnee(annee.cout_constants(scenario) for annee in self.annees)

    def cumul_observe(self) -> float:
        return somme_ordonnee(annee.observee_constants for annee in self.annees)

    def confondus_avec_actuel(self) -> tuple[str, ...]:
        """Scénarios dont le coût ne s'écarte JAMAIS de celui du système actuel.

        Sur la fenêtre observée, ce sont les scénarios prospectifs : leur
        bascule est postérieure à la dernière année publiée, si bien qu'aucune
        pension n'en est modifiée et que le rapport vaut exactement un. L'égalité
        est stricte et non approchée — le scénario prospectif RECOPIE la pension
        du scénario actuel pour qui a liquidé avant la bascule —, et c'est
        pourquoi elle se teste à l'identité.

        Le calcul est fait, et non écrit en dur : une bascule avancée avant la
        dernière année observée séparerait les courbes, et la page le montrerait.
        """
        return tuple(
            scenario for scenario, _ in SCENARIOS
            if scenario != "actuel"
            and all(ligne.rapports[scenario] == 1.0 for ligne in self.annees)
        )

    def annee(self, millesime: int) -> CoutAnnuel | None:
        for ligne in self.annees:
            if ligne.annee == millesime:
                return ligne
        return None


def _simulations(simulateur: SimulateurDeDonnees, cas: list[dict], comptes=(), capitaux=(),
                 ) -> tuple[dict[str, dict], dict[str, str]]:
    """Les cases de la grille simulées par le portage (``pont.grille_du_cout``),
    les lignes du compte des scénarios que ``comptes`` nomme et les capitaux de
    ceux que ``capitaux`` nomme compris. Les variantes d'une étude que le
    simulateur calcule passent au portage dans la demande
    (``Simulateur.univers_de_la_demande``, action 161)."""
    scenarios = [cle for cle, _ in SCENARIOS]
    return pont.grille_du_cout(cas, scenarios, simulateur.parametres,
                               pont.paquet_des_donnees(simulateur.parametres.racine_donnees),
                               univers=simulateur.univers_de_la_demande, comptes=comptes,
                               capitaux=capitaux, marge=_DEMI_TRANCHE)


#: Les carrières sur lesquelles le coût calcule la proposition seule, hors de la
#: comparaison du couple (:func:`_propositions`) : l'attente de l'âge légal sans
#: activité, et l'autre côté de la bascule, sans report ou reporté.
ATTENTE, SANS_REPORT, REPORTEE = "attente", "sans_report", "reportee"


def _propositions(parametres, carriere, prolongations: tuple, departs: tuple[int, ...]) -> dict:
    """Les carrières, nommées, sur lesquelles le coût calcule la proposition
    seule pour ce couple, sa grille partie avec ``carriere`` et ses cohortes
    les années de ``departs`` : celle qui attend l'âge légal sans activité,
    pour la part des reportés qui ne travaillent pas (:func:`_reporte`) ; et,
    quand la bascule passe entre ses cohortes, celle de l'autre côté
    (:func:`_autre_volet`) — la carrière elle-même, sans report, quand la
    grille part après la bascule, sinon la carrière reportée à l'âge légal.
    Rien quand l'âge légal ne reporte pas ce départ-là. ``prolongations``
    sont les deux carrières que l'âge légal dérive de ``carriere``,
    poursuivie jusqu'à lui ou attendue sans activité, ``(None, None)`` quand
    il ne la reporte pas (:func:`_grille_batie`) ; le portage les simule avec
    la grille."""
    reportee, attente = prolongations
    if reportee is None:
        return {}
    bascule = parametres.annee_bascule
    franchie = min(departs) < bascule <= max(departs)
    propositions = {}
    if parametres.part_reportes_en_emploi < 1.0 and (
            carriere.annee_liquidation >= bascule or franchie):
        propositions[ATTENTE] = attente
    if franchie:
        if carriere.annee_liquidation >= bascule:
            propositions[SANS_REPORT] = carriere
        else:
            propositions[REPORTEE] = reportee
    return propositions


@dans_un_instantane
def _grille_batie(simulateur: SimulateurDeDonnees, cas_types: tuple[CasType, ...],
                  liquidation: str, *, droits: dict | None = None) -> tuple[dict, dict, dict, dict]:
    """La grille du coût bâtie, avant la comparaison des scénarios : la carrière de
    chaque case, sous ``(code, génération)``, partie à l'âge que le pilote lui
    fixe et déformée, sous les conventions du COR, comme le COR projette ses
    cas types ; les motifs des cases que
    le droit écarte ; de chaque case, le départ de chacune de ses cinq
    cohortes sous le droit de sa génération, ``(année, mois)``, ou ``None``
    pour celle de la grille et pour une cohorte que la grille ne sait pas
    simuler ; et les deux carrières que l'âge légal de la proposition en
    dérive. Quand ``droits`` est fourni, conserver aussi les pensions
    des cohortes voisines à leur date d'effet. La comparaison fournira
    celles de la génération centrale.

    Le portage la date et la bâtit, d'une seule demande
    (``pont.carrieres_de_la_grille``, action 161, étape 6) : le Python ne lui
    passe que ce que chaque cas type décrit (``CasType.pour_le_portage``) et
    la part des primes que les conventions du COR projettent. Un cas type
    qu'il ne date pas est refusé (``castypes.exiger_le_portage``)."""
    if liquidation not in VARIANTES_LIQUIDATION:
        raise ValueError(
            f"variante de liquidation inconnue : {liquidation!r} "
            f"(attendu : {VARIANTES_LIQUIDATION})"
        )
    decalages = range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1)
    exiger_le_portage(simulateur.parametres, cas_types)

    def cle(cas: CasType, generation: int, decalage: int) -> str:
        return f"{cas.code}|{generation}|{decalage}"

    lus, refus = pont.carrieres_de_la_grille(
        [{"cle": cle(cas, generation, decalage),
          **cas.pour_le_portage(simulateur, generation + decalage),
          "rendre": ("droits" if droits is not None else "depart") if decalage else "carriere",
          "horizon": HORIZON}
         for cas in cas_types for generation in generations() for decalage in decalages],
        simulateur.parametres, primes_projetees_en_donnees(simulateur), liquidation,
        pont.paquet_des_donnees(simulateur.parametres.racine_donnees))
    carrieres, ecartees, voisines, prolongations = {}, {}, {}, {}
    for cas in cas_types:
        for generation in generations():
            case = cle(cas, generation, 0)
            if case in refus:
                ecartees[(cas.code, generation)] = refus[case]
                continue
            lu = lus[case]
            if droits is not None:
                for decalage in decalages:
                    voisine = lus.get(cle(cas, generation, decalage))
                    if voisine is not None and "droits" in voisine:
                        droits[cas.code, generation + decalage] = voisine
            carrieres[(cas.code, generation)] = lu["carriere"]
            prolongations[(cas.code, generation)] = (lu["reportee"], lu["attente"])
            voisines[(cas.code, generation)] = tuple(
                None if not decalage or cle(cas, generation, decalage) in refus
                else (lus[cle(cas, generation, decalage)]["annee"],
                      lus[cle(cas, generation, decalage)]["mois"])
                for decalage in decalages)
    return carrieres, ecartees, voisines, prolongations


@dans_un_instantane
def _carrieres_du_cout(simulateur: SimulateurDeDonnees, cas_types: tuple[CasType, ...],
                       liquidation: str, *, droits: dict | None = None
                       ) -> tuple[list[dict], dict, dict]:
    """Ce que le coût tire de sa grille bâtie (:func:`_grille_batie`), avant
    que rien ne se simule : chaque case, sa carrière et celles de ses
    propositions (:func:`_propositions`), sous sa clé et ses ``code`` et
    ``generation``, et si l'âge légal de la proposition reporte son départ
    (``reporte``) ; les années où partent ses cinq cohortes (:func:`_departs`) ;
    puis les motifs des cases que le droit écarte."""
    carrieres, ecartees, voisines, prolongations = _grille_batie(
        simulateur, cas_types, liquidation, droits=droits)
    departs = {cle: _departs(carriere.annee_liquidation, voisines[cle])
               for cle, carriere in carrieres.items()}
    cas = [{"cle": f"{code}|{generation}", "code": code, "generation": generation,
            "carriere": carriere,
            "calendrier": _mois_de_liquidation(carriere, voisines[(code, generation)]),
            "propositions": _propositions(simulateur.parametres, carriere,
                                          prolongations[(code, generation)],
                                          departs[(code, generation)]),
            "reporte": prolongations[(code, generation)][0] is not None}
           for (code, generation), carriere in carrieres.items()]
    return cas, departs, ecartees


def _pensionnes(simulateur: SimulateurDeDonnees, cas_types: tuple[CasType, ...],
                liquidation: str = "droit",
                ) -> tuple[list[Pensionne], dict[str, int]]:
    """Simule la grille et en tire, pour chaque couple, sa pension par système.

    Le portage date et bâtit chaque carrière — l'âge où le pilote la fait
    partir, ce que le droit écarte, ce que les conventions du COR déforment —
    et celles que la proposition fait partir ailleurs (:func:`_grille_batie`,
    action 161, étape 6), puis les simule (:func:`_simulations`, étape 5) ; le
    Python décrit les cas types et leurs conventions, et tire des simulations
    ce que le coût lit."""
    # La page Coût se lit contre le COR : elle suit ses conventions de
    # projection (``Parametres.conventions_cor``), que le simulateur
    # individuel ne suit pas. Et son scénario 1 ne sert pas l'ASPA, que la
    # dépense qu'elle multiplie ne compte pas (``part_repartition``). Jusqu'au
    # 11 octobre 2026, la grille la servait à l'artisan né de 1885 à 1905, à
    # l'exploitant agricole de 1890 à 1920, au libéral de 1885 à 1900, et
    # l'économie des années observées en était grossie (action 136).
    simulateur = simulateur.pour_la_projection()
    droits = {}
    cas, departs, ecartees = _carrieres_du_cout(simulateur, cas_types, liquidation, droits=droits)
    simulees, refusees = _simulations(simulateur, cas)
    macro = simulateur.macro
    annee_euros = simulateur.parametres.annee_euros_constants
    bascule = simulateur.parametres.annee_bascule
    # Les arrivées après 21 ans, que la pyramide compte, et les carrières
    # incomplètes des natifs, que la grille paierait au taux plein : une
    # convention de projection, comme celles du COR que la page suit.
    carrieres = (CarrieresIncompletes(simulateur.parametres.racine_donnees)
                 if simulateur.parametres.conventions_cor else None)
    cas_de = {cas_type.code: cas_type for cas_type in cas_types}
    pensionnes = []
    for un in cas:
        simulee = simulees.get(un["cle"])
        if simulee is None:
            continue
        carriere, code, generation = un["carriere"], un["code"], un["generation"]
        propositions = simulee["propositions"]
        propre = _volet(simulee["liberal"], simulee["coefficient_liberal"])
        if simulee["depart_reporte"]:
            propre = _reporte(simulateur, propre, propositions, annee_euros)
        # Ce que la proposition sert à une cohorte partie avant la bascule :
        # la pension du scénario dont elle part, le 4, ou le 5 quand on la
        # range parmi les réformes prospectives — ce que fait
        # `proposition/scripts/proposition_prospective.py`. Lu à l'appel, comme la liste.
        depart_avant = ("notionnel_prospectif_employeur"
                        if "notionnel_liberal" in CLES_PROSPECTIVES
                        else "notionnel_retroactif_employeur")
        autre = _autre_volet(simulateur, carriere, propre, macro, annee_euros, bascule,
                             simulee["pensions"][depart_avant],
                             departs[(code, generation)], propositions, un["reporte"])
        droits[code, generation] = simulee
        cohortes = [droits.get((code, generation + i))
                    for i in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1)]
        pensionnes.append(Pensionne(
            code=code,
            generation=generation,
            annee_liquidation=carriere.annee_liquidation,
            pensions={
                **{scenario: simulee["pensions"][scenario] for scenario, _ in SCENARIOS},
                # Le scénario 6 est ramené à sa part CONTRIBUTIVE : la garantie
                # est financée par l'impôt, elle ne pèse pas sur le compte des
                # cotisants, et la porter dans les deux lignes reviendrait à la
                # faire payer deux fois. C'est la symétrie de ce que la recette
                # fait déjà — la CSG de solidarité sort des ressources.
                "notionnel_liberal": propre.pension,
                # Ce que la garantie regarde : la pension contributive ET la
                # rente du pilier capitalisé, à la liquidation. La grille ne
                # sert plus à chiffrer le complément — elle n'a pas de queue
                # basse —, seulement à dire de combien les pensions du
                # scénario 6 déplacent la distribution observée.
                RESSOURCES_GARANTIE: propre.ressources_garantie,
            },
            propre=propre,
            autre=autre,
            bascule=bascule,
            parts_regimes=_parts_regimes(simulee["pension_actuelle"],
                                         simulee["pensions_par_regime"]),
            completudes=() if carrieres is None else tuple(
                carrieres.completude(generation + decalage)
                for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1)),
            survies=_survies(simulateur, simulee["population"], generation,
                             departs[(code, generation)], cas_de[code].mortalite),
            departs=departs[(code, generation)],
            calendrier=un["calendrier"],
            liquidations=tuple(None if c is None else tuple(DroitLiquide(*d) for d in c["droits"])
                               for c in cohortes),
            validations=tuple(None if c is None else c["trimestres_valides"] for c in cohortes),
            conditions=tuple(None if c is None else c["conditions"] for c in cohortes),
            cotisations={
                # Ce que le droit en vigueur prélève sur la carrière, régime par
                # régime, année par année et jusqu'en 2070 : le dénominateur du
                # rapport de recettes. C'est le compte du scénario 4, à la
                # contribution de l'État près : la recette compte son taux
                # entier, le compte la seule part que la Cour des comptes
                # rattache à la retraite de l'agent (``contribution_etat``).
                TAUX_REELS: dict(simulee["prelevement"]),
                # Les revenus d'activité aux âges du droit en vigueur ; ceux
                # de la proposition sont dans ses volets.
                ASSIETTE_ACTUELLE: _revenus_activite(carriere),
            },
        ))
    # Les motifs dans l'ordre de la grille, que le droit écarte une case ou
    # que la simulation la refuse.
    motifs: dict[str, int] = {}
    for un_cas in cas_types:
        for generation in generations():
            motif = ecartees.get((un_cas.code, generation),
                                 refusees.get(f"{un_cas.code}|{generation}"))
            if motif is not None:
                motifs[motif] = motifs.get(motif, 0) + 1
    return pensionnes, motifs


def _departs(annee_liquidation: int, voisines: tuple) -> tuple[int, ...]:
    """L'année où part, sous le droit en vigueur, chacune des cinq cohortes
    que la génération de la grille représente, partie elle en
    ``annee_liquidation`` (:attr:`Pensionne.departs`) : celle que le droit de
    SA génération donne au cas type, comme la grille la donne à la génération
    qu'elle simule (:func:`~.castypes.cases_de_la_grille`), sous le
    simulateur de la projection — le départ de chaque cohorte voisine,
    ``(année, mois)``, que la grille bâtie porte (:func:`_grille_batie`).

    LA GRILLE FAISAIT PARTIR LES CINQ À SON ÂGE. Jusqu'au 18 octobre 2026,
    chaque cohorte partait l'année de la génération qui la représente, décalée
    d'autant. Sous la suspension de 2026, la génération 1965 part avec 170
    trimestres, quand celles de 1966 et 1967 en doivent 172 : la grille les
    faisait partir un an trop tôt, et comptait 0,28 million de retraités de
    trop en 2030 ; d'autres, que le droit de leur génération fait partir plus
    tôt, l'étaient trop tard (action 138, étape 3, note « la grille »). La
    pension du bilan reste celle de la génération de la grille. La
    comparaison au COR liquide les droits de chacune. Une cohorte que la
    grille ne sait pas simuler garde la date de la grille."""
    return tuple(annee_liquidation + decalage if voisine is None else voisine[0]
                 for decalage, voisine in zip(range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1),
                                              voisines, strict=True))


def _mois_de_liquidation(carriere, voisines: tuple) -> tuple[int, ...]:
    """Les mois associés aux années de départ de :func:`_departs`."""
    return tuple(carriere.mois_liquidation if voisine is None else voisine[1]
                 for voisine in voisines)


def _nees_toute_l_annee(simulateur: SimulateurDeDonnees, cas_types: tuple[CasType, ...],
                        pensionnes: list[Pensionne], liquidation: str = "droit"
                        ) -> list[Pensionne]:
    """Les mêmes couples, leurs cohortes nées toute l'année
    (:data:`NAISSANCES_TOUTE_L_ANNEE`, :attr:`Pensionne.mois`) : le mois où
    part la part née en janvier de chacune, celui de la carrière que le droit
    de sa génération lui donne (:func:`_grille_batie`), ou celui de la
    génération de la grille pour une cohorte qu'elle ne sait pas simuler ; et
    ceux où elle atteint l'âge légal de la proposition et 65 ans. Les
    carrières se refont sans rien simuler, sous les conventions de la grille
    (:func:`_pensionnes`) : un couple ne garde que l'année de chaque départ.
    La grille se rebâtit comme le coût la bâtit (:func:`_grille_batie`), au
    portage."""
    simulateur = simulateur.pour_la_projection()
    carrieres, _ecartees, voisines, _ = _grille_batie(simulateur, cas_types, liquidation)
    age_legal = simulateur.parametres.age_legal_liberal
    nees = []
    for pensionne in pensionnes:
        cle = (pensionne.code, pensionne.generation)
        carriere = carrieres[cle]
        nees.append(replace(
            pensionne,
            mois=_mois_de_liquidation(carriere, voisines[cle]),
            mois_age_legal=0 if age_legal is None else carriere.date_de_l_age(age_legal).mois,
            mois_65_ans=carriere.date_de_l_age(MinimumVieillesse.AGE_OUVERTURE).mois))
    return nees


def _survies(simulateur: SimulateurDeDonnees, population: str | None, generation: int,
             departs: tuple[int, ...], propre: str = "") -> tuple[tuple[float, ...], ...]:
    """La survie des cinq cohortes d'un couple, rapportée à celle de la
    population générale, année par année depuis leur liquidation
    (:attr:`Pensionne.survies`, action 138, étape 7), chacune à l'âge et
    l'année où elle part (``departs``). ``population`` est celle que le
    diviseur rattache à sa carrière, telle que la simulation la rend, ou
    ``None`` sous la table commune. ``propre`` nomme la population d'un
    cas type qui ne vit pas comme celle de son diviseur
    (:attr:`~retraite_notionnelle.castypes.CasType.mortalite`) : l'inapte et
    l'ex-invalide, qui vivent comme les inaptes et les ex-invalides de la
    Cnav, et non comme le vingtile de leur salaire ; sous la table commune,
    ils vivent comme la pyramide, eux aussi.

    LES CAS TYPES NE VIVENT PLUS TOUS COMME LA POPULATION GÉNÉRALE. Jusqu'au
    17 octobre 2026, la pyramide de l'INSEE comptait les survivants de chaque
    cohorte, et le cadre vivait comme le salarié au SMIC, quand son diviseur
    le savait vivre plus longtemps. La population est celle du diviseur, le
    même interrupteur (``population_conversion``) : le vingtile de niveau de
    vie où la carrière se range, par son salaire ou par la pension que le droit
    en vigueur lui sert (:meth:`Convertisseur.population_pour_pension`) ;
    aucune, sous la table commune, et la cohorte vit alors comme la pyramide.
    Les deux courbes sont unisexes, par génération, comme la pyramide qu'elles
    corrigent : un cas type pèse les retraités de sa caisse, des deux sexes.
    Elles disent qui survit, et non combien : les masses les alignent sur la
    pyramide (:func:`_survies_alignees`).
    """
    if population is None:
        return ()
    population = propre or population
    mortalite = simulateur.mortalite
    survies = []
    for decalage, annee in zip(range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1), departs):
        depart = float(annee)
        age = float(annee - generation - decalage)
        generale = mortalite.courbe(age, depart, None, True, None)
        propre = mortalite.courbe(age, depart, None, True, population)
        survies.append(tuple(propre[rang] / generale[rang]
                             for rang in range(min(len(generale), len(propre)))))
    return tuple(survies)


def _parts_regimes(pension_annuelle: float,
                   pensions_par_regime: list[tuple[str, float]]) -> dict[str, float]:
    """La part de la pension du scénario 1, ``pension_annuelle``, que sert
    chaque régime, de ses pensions ``(régime, montant)``."""
    if pension_annuelle <= 0.0:
        return {}
    parts: dict[str, float] = {}
    for regime, montant in pensions_par_regime:
        if montant > 0.0:
            parts[regime] = parts.get(regime, 0.0) + montant / pension_annuelle
    return parts


def coefficient_actuel(parts: dict[str, float], revalorisation: RevalorisationServie,
                       annee_liquidation: int, annee: int) -> float:
    """Ce que vaut en ``annee``, en euros constants, un euro de pension du
    scénario 1 liquidé en ``annee_liquidation``, ``parts`` étant celles de
    :func:`parts_convenues`.

    Les prix pour tout ce que la loi y indexe — un coefficient de un —, et la
    valeur de service convenue pour les régimes en points dont le COR projette
    la trajectoire : l'Agirc-Arrco, au salaire moyen moins 1,16 point jusqu'en
    2037, moins 0,86 ensuite (:meth:`RevalorisationServie.coefficient_points`).
    La masse et l'engagement le lisent tous deux, comme la règle de
    :func:`regle_revalorisation`.
    """
    coefficient = 1.0
    if annee <= annee_liquidation:
        return coefficient
    for regime, part in parts.items():
        coefficient += part * (
            revalorisation.coefficient_points(regime, annee_liquidation, annee) - 1.0)
    return coefficient


def coefficient_servi(parts: dict[str, float], revalorisation: RevalorisationServie,
                      annee_liquidation: int, annee: int) -> float:
    """Ce que vaut en ``annee``, en euros constants, un euro de pension du
    scénario 1 liquidé en ``annee_liquidation``, ``parts`` étant
    :attr:`Pensionne.parts_regimes` : ce que le droit a servi à chaque régime
    jusqu'à son dernier barème
    (:meth:`RevalorisationServie.coefficient_historique`), puis la convention
    de :func:`coefficient_actuel`. Les masses et l'engagement le lisent ; le
    cycle de vie, qui mène le passé pension par pension, garde
    :func:`coefficient_actuel` (action 147, étape 19)."""
    coefficient = 1.0
    if annee <= annee_liquidation:
        return coefficient
    for regime, part in parts.items():
        coefficient += part * (
            _coefficient_du_regime(regime, revalorisation, annee_liquidation, annee) - 1.0)
    return coefficient


def _coefficient_du_regime(regime: str, revalorisation: RevalorisationServie,
                           annee_liquidation: int, annee: int) -> float:
    """Le terme d'un régime dans :func:`coefficient_servi`."""
    convenu = revalorisation.regime_convenu(regime)
    projete = (1.0 if convenu is None else
               revalorisation.coefficient_points(convenu, annee_liquidation, annee))
    return revalorisation.coefficient_historique(regime, annee_liquidation, annee) * projete


class ServiParLaProposition(NamedTuple):
    """Ce que la proposition sert une année d'une pension, en euros constants :
    :func:`servi_par_la_proposition`."""

    #: Ce que le régime, ou la caisse restée à part, en paie : sa dépense.
    paye: float
    #: Ce que le fonds des mauvaises années en retient, et ce qu'il y ajoute
    #: l'année où l'indice du compte recule.
    retenu: float = 0.0
    ajoute: float = 0.0
    #: Ce qu'elle servirait, la transition finie : toutes les caisses entrées, et
    #: la baisse des pensions faite. Ce qu'elle paie de plus est la transition.
    au_compte: float = 0.0

    @property
    def touche(self) -> float:
        """Ce que le retraité touche : la pension payée, moins ce que le fonds en
        retient, plus ce qu'il y ajoute."""
        return self.paye + self.ajoute - self.retenu


def caisses_de_la_cohorte(pensionne: Pensionne, decalage: int,
                          revalorisation: RevalorisationServie,
                          ) -> tuple[CaisseDeLaProposition, ...]:
    """Ce que chaque caisse doit, sous la proposition, à la cohorte née
    ``decalage`` ans après la génération de la grille : ce que ses cotisations
    valent au compte, à son départ ; et ce qu'elle lui sert elle-même, à son
    départ aussi, ou à la bascule pour qui est parti avant elle, dont la baisse se
    compte de là (décision 129).

    Prise après la bascule, la pension est celle du volet, caisse par caisse.
    Prise avant, ce que le droit en sert à la bascule est ce que chaque régime a
    servi jusque-là (:func:`_coefficient_du_regime`) ; ce qui n'est d'aucun
    régime — les majorations — est compté avec la base."""
    volet = pensionne.volet(decalage)
    depart = pensionne.depart_liberal(decalage)
    capital = pensionne.capital(decalage)
    bascule = revalorisation.annee_bascule
    if depart >= bascule:
        return tuple(CaisseDeLaProposition(caisse, droit, capital * compte)
                     for caisse, droit, compte in volet.par_caisse)
    comptes = {c.caisse: capital * c.compte for c in volet.par_caisse}
    parts = pensionne.parts_regimes
    actuel = pensionne.pensions["actuel"]
    droits: dict[str | None, float] = {None: 0.0}
    for regime, part in parts.items():
        caisse = revalorisation.caisse_de(regime)
        if caisse is not None:
            droits[caisse] = droits.get(caisse, 0.0) + actuel * part * _coefficient_du_regime(
                regime, revalorisation, depart, bascule)
    a_part = somme_ordonnee(droits.values())
    droits[None] = actuel * coefficient_servi(parts, revalorisation, depart, bascule) - a_part
    return tuple(CaisseDeLaProposition(caisse, droits.get(caisse, 0.0), comptes.get(caisse, 0.0))
                 for caisse in dict.fromkeys((*droits, *comptes)))


def servi_par_la_proposition(caisses: tuple[CaisseDeLaProposition, ...],
                             revalorisation: RevalorisationServie,
                             depart: int, annee: int) -> ServiParLaProposition:
    """Ce que la proposition sert en ``annee``, en euros constants, à une pension
    prise en ``depart``, de ce que chaque caisse lui doit
    (:func:`caisses_de_la_cohorte`) ; et, à part, ce que le fonds des mauvaises
    années en retient et y ajoute.

    AVANT qu'elle n'arrive, la proposition se confond avec le compte rétroactif
    dont elle part (:meth:`Pensionne.volet`). Ensuite, la pension prise avant elle
    va de ce que le droit en servait à la bascule à ce que le compte en aurait
    servi, et celle d'après, si l'une de ses caisses n'est pas encore entrée, de
    même : la règle est à :meth:`RevalorisationServie.coefficients_de_la_proposition`.

    La masse d'une année (:func:`_masses`), l'engagement acquis
    (:func:`calculer_engagements`) et le bilan du compte
    (:func:`~retraite_notionnelle.bilan_compte.profils_par_age`) la lisent."""
    # Sous une variante démographique, la proposition se revalorise sur la
    # masse salariale de la variante (:meth:`RevalorisationServie.pour_la_proposition`).
    proposition = revalorisation.proposition
    bascule = revalorisation.annee_bascule
    if annee < bascule:
        servi = (proposition.coefficient(depart, annee)
                 * somme_ordonnee(c.compte for c in caisses))
        return ServiParLaProposition(servi, au_compte=servi)
    fonds = proposition.taux_fonds
    # Au compte, une pension d'avant la bascule a suivi l'indice jusqu'à elle.
    jusqu_a_elle = proposition.coefficient(depart, bascule) if depart < bascule else 1.0
    depuis_elle = proposition.coefficient(max(depart, bascule), annee)
    paye = retenu = ajoute = au_compte = 0.0
    for caisse, droit, compte in caisses:
        compte *= jusqu_a_elle
        au_compte += compte * depuis_elle
        garde, prise, *_ = proposition.coefficients_de_la_proposition(caisse, depart, annee)
        payee = garde * droit + prise * compte
        paye += payee
        if not fonds:
            continue
        laisse, laisse_prise, pris, pris_prise = proposition.coefficients_de_la_proposition(
            caisse, depart, annee, fonds)
        retenue = pris * droit + pris_prise * compte
        retenu += retenue
        if proposition.indice_recule:
            ajoute += laisse * droit + laisse_prise * compte + retenue - payee
    return ServiParLaProposition(paye, retenu, ajoute, au_compte)


def coefficient_historique(parts: dict[str, float],
                           revalorisation: RevalorisationServie,
                           annee_liquidation: int, annee: int) -> float:
    """La part historique de :func:`coefficient_servi`, sans la convention :
    ce qu'une réforme PROSPECTIVE sert, jusqu'à la bascule, à qui est parti
    avant elle — la pension du scénario 1, sous son droit."""
    coefficient = 1.0
    if annee <= annee_liquidation:
        return coefficient
    for regime, part in parts.items():
        coefficient += part * (
            revalorisation.coefficient_historique(regime, annee_liquidation, annee)
            - 1.0)
    return coefficient


def parts_convenues(pensionne: Pensionne,
                    revalorisation: RevalorisationServie) -> dict[str, float]:
    """Les parts de :attr:`Pensionne.parts_regimes` que sert, au bout de ses
    fusions, un régime à valeur de service convenue, rangées sous lui."""
    parts: dict[str, float] = {}
    for regime, part in pensionne.parts_regimes.items():
        convenu = revalorisation.regime_convenu(regime)
        if convenu is not None:
            parts[convenu] = parts.get(convenu, 0.0) + part
    return parts


def _revenus_activite(carriere) -> dict[int, float]:
    """Le revenu d'activité de chaque année de la carrière, en euros courants."""
    return {ligne.annee: ligne.revenu for ligne in carriere.lignes if ligne.cotise}


def _volet(brut: dict, coefficient: float) -> VoletLiberal:
    """La proposition d'un couple pour un départ, de ce que la simulation en
    rend (``voletDuCout`` de ``pont.mjs``) : sa pension, caisse par caisse, sa
    garantie, ce qu'elle cotise et sur quels revenus ; les flux du pilier
    capitalisé, en euros courants, et sa rente, brute — le capital divisé par le
    diviseur — puis nette de ses frais. La pension est celle que le régime paie :
    ce que le fonds des mauvaises années en retient, :func:`_masses` le prend
    année par année.

    ``coefficient`` passe les euros de SON année de liquidation aux euros
    constants.
    """
    garantie, pilier = brut["garantie"], brut["pilier"]
    return VoletLiberal(
        annee_liquidation=brut["annee_liquidation"],
        annee_ouverture_garantie=garantie["annee_ouverture"],
        caisses=tuple(CaisseDeLaProposition(caisse, droit * coefficient, compte * coefficient)
                      for caisse, droit, compte in brut["caisses"]),
        pension=garantie["pension_contributive"] * coefficient,
        ressources_garantie=garantie["ressources"] * coefficient,
        cotisations=dict(brut["cotisations"]),
        par_un_tiers=dict(brut["par_un_tiers"]),
        assiette=dict(brut["revenus"]),
        a_part={annee: tuple(VersementAPart(*versement) for versement in versements)
                for annee, versements in brut["a_part"].items()},
        pilier={} if pilier is None else dict(pilier["annees"]),
        rente_pilier=((0.0, 0.0) if pilier is None
                      else (pilier["capital"] / pilier["diviseur"], pilier["rente_annuelle"])),
        rente_garantie=garantie["rente_capitalisee"] * coefficient,
    )


def _autre_volet(simulateur: SimulateurDeDonnees, carriere, propre: VoletLiberal, macro,
                 annee_euros: int, bascule: int, pension_d_avant: float,
                 departs: tuple[int, ...], propositions: dict,
                 reporte: bool) -> VoletLiberal | None:
    """La proposition de l'autre côté de la bascule, si une cohorte y tombe.

    Une génération de la grille en représente cinq, qui partent chacune
    l'année de ``departs``. Quand la bascule passe entre elles, les cohortes
    d'un côté partent sous le droit en vigueur et celles de l'autre sous la
    proposition : il faut les deux volets. Celui d'APRÈS se calcule sur la même
    carrière, reportée à l'âge légal ; il n'existe que si l'âge légal reporte
    ce départ-là.

    Celui d'AVANT est ``pension_d_avant``, la pension du scénario dont la
    proposition part — le 4, ou le 5 pour sa variante prospective
    (:func:`_avant_la_bascule`) : qui a liquidé avant la bascule n'a aucun
    mois au taux unique ni de pilier, et seule la garantie sépare sa
    proposition de ce scénario-là. La génération de la grille, partie après,
    en a. Jusqu'au 28 septembre 2026, la cohorte partie avant les héritait
    d'elle, report excepté : la dépense du scénario 6 s'écartait de celle du
    scénario 4 dès 2024, et la marche du taux unique ne valait plus rien
    l'année observée qu'à l'arrondi près.

    La proposition de l'autre côté est simulée avec la grille, sur la carrière
    que :func:`_propositions` a nommée pour ce couple. ``reporte`` dit si l'âge
    légal reporte le départ de la grille (:func:`_grille_batie`).
    """
    if carriere.age_liquidation is None:
        return None
    annee = carriere.annee_liquidation
    if not min(departs) < bascule <= max(departs):
        return None
    if annee >= bascule:
        # La grille part après : l'autre côté est celui d'avant, sans report.
        if not reporte:
            sans_report = propre
        else:
            simulee = propositions[SANS_REPORT]
            sans_report = _volet(
                simulee, macro.coefficient_prix(simulee["annee_liquidation"], annee_euros))
        return _avant_la_bascule(sans_report, pension_d_avant)
    if not reporte:
        return None
    # La grille part avant : l'autre côté est celui d'après, à l'âge légal.
    simulee = propositions[REPORTEE]
    coefficient = macro.coefficient_prix(simulee["annee_liquidation"], annee_euros)
    return _reporte(simulateur, _volet(simulee, coefficient), propositions, annee_euros)


def _avant_la_bascule(volet: VoletLiberal, pension: float) -> VoletLiberal:
    """Le volet d'une cohorte partie avant la bascule, tiré de celui de la
    génération de la grille, partie après.

    Sa pension est ``pension``, celle du scénario dont la proposition part —
    son compte est celui-là, au centime, partagé entre ses caisses comme celui
    de la grille —, et ce que la garantie regarde est
    cette pension seule : ni mois au taux unique, ni pilier, ni rente du
    pilier. Le reste est celui de la grille : l'année de liquidation, que la
    cohorte décale, l'ouverture de la garantie, et ce qu'elle cotise, que la
    recette ne lit pas avant la bascule (:func:`_rapports_recettes`).
    """
    compte = somme_ordonnee(c.compte for c in volet.par_caisse)
    part = pension / compte if compte > 0.0 else 0.0
    return replace(volet, pension=pension, ressources_garantie=pension, pilier={},
                   rente_pilier=(0.0, 0.0), rente_garantie=0.0,
                   caisses=tuple(CaisseDeLaProposition(c.caisse, 0.0, c.compte * part)
                                 for c in volet.caisses))


def _reporte(simulateur: SimulateurDeDonnees, en_emploi: VoletLiberal, propositions: dict,
             annee_euros: int) -> VoletLiberal:
    """Le volet d'un départ que l'âge légal reporte, pour toute la cohorte.

    ``en_emploi`` est celui de qui travaille jusqu'à l'âge légal ; la part
    ``1 − Parametres.part_reportes_en_emploi`` attend sans activité, sur la
    même carrière arrêtée à son départ d'avant, et liquide au même âge : la
    proposition de l'attente, simulée avec la grille (:func:`_propositions`).
    Rien ne se calcule de plus quand tous travaillent.
    """
    part = simulateur.parametres.part_reportes_en_emploi
    if part >= 1.0:
        return en_emploi
    attente = propositions[ATTENTE]
    coefficient = simulateur.macro.coefficient_prix(attente["annee_liquidation"], annee_euros)
    return en_emploi.melange(_volet(attente, coefficient), part)


#: Demi-largeur de la tranche d'âges qu'une génération de la grille représente.
_DEMI_TRANCHE = PAS_GENERATIONS // 2


#: Les masses que la revalorisation des pensions SERVIES atteint : les cinq
#: scénarios notionnels, et eux seuls. Le scénario 1 en est exclu parce que le
#: droit l'indexe sur les prix — article L. 161-23-1 du code de la sécurité
#: sociale, qui renvoie au coefficient de l'article L. 161-25 —, et la garantie
#: vieillesse parce que l'article L. 816-2 renvoie l'ASPA au même coefficient.
#: C'est cette asymétrie qui fait tout : une règle commune se simplifierait
#: dans le rapport de masses, celle-ci ne se simplifie pas.
CLES_REVALORISEES: frozenset[str] = frozenset(
    cle for cle, _ in SCENARIOS if cle != "actuel"
)

#: Les scénarios 3 et 5, dont la règle d'indexation NE COMMENCE QU'À LA
#: BASCULE : les univers de la proposition qui portent une transition
#: (``data/reference/univers/``, docs/architecture.md, § 4.8). Ce qu'une réforme prospective fait du STOCK — les pensions déjà
#: servies le jour où elle s'applique — est un choix, et il est réglé par
#: ``Parametres.revalorisation_stock`` (voir
#: :meth:`RevalorisationServie.coefficient_stock`). Par défaut, depuis le
#: 20 septembre 2026, le stock garde les prix que le droit lui a promis, et la
#: règle nouvelle ne vaut que pour les pensions liquidées à compter de la
#: bascule. En variante, la réforme fait passer tout le stock à sa règle le
#: jour de la bascule, comme le modèle le faisait jusque-là. Dans les deux
#: cas, elle n'agit jamais AVANT elle-même : une pension servie en 2010 a été
#: revalorisée sur les prix de 2010 à 2025, quoi qu'il advienne en 2026, et un
#: test tient l'égalité des courbes avant la bascule.
CLES_PROSPECTIVES: frozenset[str] = frozenset(
    u.id for u in univers_de_droit.notionnels() if u.transition is not None
)

#: Les quatre règles qu'une pension SERVIE suit, selon le système : les prix,
#: soit un coefficient de un en euros constants (1) ; l'indice du compte, toute
#: la retraite (2 et 4) ; le même, chaque caisse menant ses pensions par
#: cinquièmes de celle du droit à celle du compte, à sa date (la proposition, 6,
#: :func:`servi_par_la_proposition`) ; le même, pour une
#: réforme qui ne commence qu'à la bascule, et laisse aux pensions en cours leur
#: droit (3 et 5).
REGLE_PRIX = "prix"
REGLE_COMPTE = "compte"
REGLE_TRANSITION = "transition"
REGLE_PROSPECTIVE = "prospective"


def regle_revalorisation(cle: str) -> str:
    """La règle qu'une pension servie suit sous le système ``cle``.

    UNE SEULE FONCTION, PARCE QUE DEUX CALCULS DOIVENT DIRE LA MÊME CHOSE : la
    masse d'une année (:func:`_masses`) et l'engagement acquis
    (:func:`calculer_engagements`), qui somme ces mêmes pensions sur toute la
    retraite. Jusqu'au 23 septembre 2026, chacun décidait de son côté, et
    l'engagement revalorisait le système actuel sur la règle notionnelle
    quand ses masses, et l'ancrage qui les convertit en euros, le laissaient
    sur les prix.

    LES SCÉNARIOS RÉTROACTIFS PURS N'ONT PAS DE STOCK. Le compte y a toujours
    existé : aucune pension n'y a été liquidée sous un autre droit, et la
    diviser par l'espérance de vie suppose qu'elle suive l'indice du compte
    jusqu'au bout. Garder les prix aux pensions en cours à la bascule était une
    règle de la proposition ; elle leur était prêtée jusqu'au 31 décembre 2026,
    et leurs retraités recevaient moins que leur capital (action 199).

    LA PROPOSITION N'EN A PAS NON PLUS, ELLE A UNE TRANSITION : chaque caisse
    mène les pensions qu'elle sert à celles du compte, par cinquièmes, l'année où
    elle y entre. Jusqu'au 31 décembre 2026, la proposition les y portait toutes
    d'un coup, à la bascule, et leur gardait ensuite les prix (action 186,
    décisions 87, 109, 153 et 154).
    """
    if cle in CLES_PROSPECTIVES:
        return REGLE_PROSPECTIVE
    if cle == "notionnel_liberal":
        return REGLE_TRANSITION
    if cle in CLES_REVALORISEES:
        return REGLE_COMPTE
    return REGLE_PRIX


#: Les deux comptes de TÊTES que la grille rend avec ses masses : tous les
#: retraités qu'elle représente, et ceux d'entre eux qui ont atteint l'âge de
#: la garantie. Ils ne pèsent pas des euros mais des personnes — c'est par eux
#: que la distribution des pensions reçoit son effectif et sa pension moyenne.
TETES_TOUTES = "toutes"
ANNEES_SERVIES = "annees_servies"
TETES_GARANTIE = "garantie"

#: Ce que le fonds des mauvaises années retient des pensions de la proposition,
#: et ce qu'il y ajoute l'année où l'indice du compte recule (fiche
#: ``fonds_des_mauvaises_annees``). Ni l'un ni l'autre n'est dans la masse de la
#: proposition, qui est ce que le régime paie ; ce que la garantie regarde, si.
MASSE_FONDS_RECU = "fonds_recu"
MASSE_FONDS_PAYE = "fonds_paye"

#: La masse que la proposition servirait, la transition finie : chaque caisse
#: entrée au compte, et chaque pension menée à ce que le compte en sert
#: (:attr:`ServiParLaProposition.au_compte`). Ce qu'elle paie de plus est ce que
#: la transition coûte cette année-là.
MASSE_AU_COMPTE = "liberal_au_compte"

#: La masse que les scénarios 3 et 5 servent encore selon le DROIT ACTUEL : les
#: pensions liquidées avant l'année de la bascule, qu'ils rendent telles
#: quelles — majorations pour enfants comprises (voir ``prospectif`` de
#: ``moteur/js/scenario-notionnel.js``). Rapportée à la
#: masse du système actuel, elle dit quelle part des majorations la branche
#: famille leur rembourse encore après la bascule.
MASSE_STOCK = "stock_avant_bascule"


def _prorata_liquidation(annee: int, depart: int, mois: int) -> float:
    """Fraction de pension due dès le mois de liquidation, mois inclus."""
    if not 1 <= mois <= 12:
        raise ValueError(f"Mois de liquidation hors calendrier : {mois}")
    if annee != depart:
        return float(annee > depart)
    return (13 - mois) / 12


def _partie(annee: int, depart: int, mois: int | None) -> float:
    """La part d'une cohorte partie au 31 décembre de ``annee`` : rien avant
    l'année ``depart`` de son départ, tout après. Cette année-là, toute quand
    elle compte l'année entière (``mois`` à ``None``, la grille) ; née toute
    l'année (:data:`NAISSANCES_TOUTE_L_ANNEE`), ses nés de janvier à
    ``13 - mois`` : sa part née en janvier part le mois ``mois``, celle née le
    mois ``b`` le mois ``mois + b - 1``."""
    if annee < depart:
        return 0.0
    if annee > depart or mois is None:
        return 1.0
    return (13 - mois) / 12


def _servie(annee: int, depart: int, mois: int | None) -> float:
    """La part d'une année de sa pension que la même cohorte touche en
    ``annee`` : toute dès l'année de son départ quand elle la compte entière ;
    née toute l'année, sa part née le mois ``b`` touche les mois qui suivent
    son départ — 1/48 d'une année l'année d'un départ en novembre, 99/144 la
    suivante. Elle part en moyenne ``mois - 1 + 5,5`` mois après le 1er
    janvier de l'année ``depart``, et c'est ce que ses masses perdent."""
    if annee < depart:
        return 0.0
    if mois is None:
        return 1.0
    # Pour les douze mois de naissance, les durées décroissent de n à n − 11,
    # chacune bornée à [0, 12]. Dès n = 23, toutes valent douze. Sinon la
    # somme triangulaire perd les termes en trop en bas et en haut de la
    # fenêtre, deux fois la même somme de 1 à n − 12 quand n dépasse douze.
    n = 12 * (annee - depart) + 13 - mois
    if n >= 23:
        return 1.0
    if n <= 0:
        return 0.0
    excedent = max(0, n - 12)
    return (n * (n + 1) // 2 - excedent * (excedent + 1)) / 144


def _par_generation(pensionnes: list[Pensionne]) -> dict[int, list[Pensionne]]:
    groupes: dict[int, list[Pensionne]] = {}
    for p in pensionnes:
        groupes.setdefault(p.generation, []).append(p)
    return groupes


def _survies_alignees(pensionnes: list[Pensionne], poids_cas: dict[str, float],
                      annee: int) -> dict[tuple[str, int, int], float]:
    """Ce par quoi multiplier, en ``annee``, l'effectif que la pyramide donne
    à chaque cohorte de chaque couple — clé : son code, sa génération et son
    décalage —, À NOMBRE DE DÉCÈS ÉGAL (action 138, étape 7).

    La pyramide de l'INSEE compte les survivants de toute la population ; la
    mortalité propre des cas types n'en change que la répartition entre
    fortes et faibles pensions (misraa). Chaque survie
    (:meth:`Pensionne.survie`) est donc divisée par leur moyenne dans la
    cohorte, ses cas types pesés comme ``poids_cas`` les pèse. Rapportée à la
    population générale, la survie d'un vingtile garderait ce nombre dans une
    population où chaque vingtile pèse un vingtième ; la grille, qui n'en est
    pas une, en perdait : ses exploitants et ses salariés au SMIC des vieilles
    générations portaient l'écart de ses têtes à l'enquête auprès des caisses,
    en 2009, de −6,2 à −6,6 %. Un cas type seul de sa grille vit donc comme la
    pyramide. Vide quand aucun couple n'a de mortalité propre : la table
    commune."""
    if not any(pensionne.survies for pensionne in pensionnes):
        return {}
    # La part des cas types est la même pour les cinq années de naissance.
    # Parcourir chaque génération ensemble garde l'ordre des sommes et ne
    # demande qu'une fois la survie de chaque couple de la grille.
    alignees: dict[tuple[str, int, int], float] = {}
    for generation, couples in _par_generation(pensionnes).items():
        parts = [max(0.0, poids_cas.get(p.code, 0.0)) for p in couples]
        total = somme_ordonnee(parts)
        if total == 0.0:
            continue
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            survies = [p.survie(decalage, annee) for p in couples]
            survivants = somme_ordonnee(w * s for w, s in zip(parts, survies))
            if survivants > 0.0:
                for p, survie in zip(couples, survies):
                    alignees[p.code, generation, decalage] = survie * total / survivants
    return alignees


def _masses(pensionnes: list[Pensionne], population: Population | CohortesServies, annee: int,
            poids_cas: dict[str, float],
            revalorisation: RevalorisationServie, *,
            alignees: dict[tuple[str, int, int], float] | None = None,
            actuel_seul_au_prorata: bool = False,
            ) -> tuple[dict[str, float], int, dict[str, float]]:
    """Masse de pensions par système, une année donnée, et le nombre de couples.

    Avec actuel_seul_au_prorata, la seule masse du système actuel est
    calculée, en comptant les mois dus sur les effectifs moyens de chaque
    génération quand la pyramide est lue par cohorte. On compte aussi les
    personnes au 31 décembre et les années de pension versées. Le bilan conserve
    sa convention commune aux six systèmes.

    DEUX pondérations se composent ici, et elles ne disent pas la même chose.
    Celle de la GÉNÉRATION est démographique : chaque génération de la grille en
    représente cinq, parcourues une à une, dont le poids est l'effectif réel de
    la classe d'âge publié par l'INSEE, et chacune liquide sa propre année —
    celle que le droit de sa génération lui donne (:meth:`Pensionne.liquidation`),
    et non plus celle de la génération de la grille, décalée d'autant. Ce
    décalage n'est pas un raffinement gratuit : faire basculer les cinq cohortes
    le même jour ferait entrer cinq classes d'âge d'un coup dans la masse, et la
    trajectoire avancerait par marches de cinq ans au lieu de monter.

    Celle du CAS TYPE est sociologique : elle dit combien de retraités ont eu
    cette carrière-là, et vient des effectifs de caisse de la DREES. Sans elle,
    l'agent de conduite pèserait ce que pèse le salarié au salaire moyen.

    Ces deux-là pèsent des TÊTES. Trois autres pèsent des EUROS :
    ``poids_revalorise`` porte ce que la pension est devenue depuis la
    liquidation sous la règle d'indexation — voir :class:`RevalorisationServie`
    —, et ``poids_du_stock`` et ``poids_de_la_reforme`` font de même en ne
    comptant que ce qui suit la bascule, parce que les scénarios 3 et 5
    n'existent pas avant elle : le premier pèse les cohortes parties avant, qui
    gardent la pension du scénario 1, le second les autres. La garantie
    vieillesse garde le poids en têtes, parce que le droit l'indexe sur les prix
    et que les masses sont déjà en euros constants. Le
    scénario 1 sert ce que son droit a servi jusqu'au dernier barème, puis les
    prix, sauf la part de sa pension que sert l'Agirc-Arrco, dont le COR
    projette la valeur de service (``poids_actuel``, :func:`coefficient_servi`) ;
    les réformes prospectives, la même chose à qui est parti avant elles,
    jusqu'à la bascule (:func:`coefficient_historique`).

    Les poids en euros portent enfin ce que chaque cohorte touche de la
    pension d'une carrière complète (:meth:`Pensionne.completude`, action 147,
    étape 11) : la pyramide compte aussi les arrivés tard, dont la carrière
    française est courte. Les têtes ne le portent pas — un arrivé tard est un
    retraité —, et les poids en têtes non plus, sauf comme poids de masse
    (``poids_masse``).
    """
    masses = {cle: 0.0 for cle in CLES_CAS_TYPES}
    for cle in (MASSE_STOCK, MASSE_AU_COMPTE, MASSE_FONDS_RECU, MASSE_FONDS_PAYE):
        masses[cle] = 0.0
    tetes = {TETES_TOUTES: 0.0, TETES_GARANTIE: 0.0}
    if actuel_seul_au_prorata:
        tetes[ANNEES_SERVIES] = 0.0
    vivants = 0
    # La règle du scénario 6 est celle que `regle_revalorisation` lui donne,
    # la même fonction décidant pour la masse et pour l'engagement : celle du
    # stock des réformes prospectives dès qu'on la range parmi elles — ce que
    # fait `proposition/scripts/proposition_prospective.py`. Lue à l'appel, comme la liste.
    regle_liberale = regle_revalorisation("notionnel_liberal")
    # Les survivants de chaque cohorte : ceux de la pyramide, répartis entre
    # ses cas types au rythme de leur population (:func:`_survies_alignees`).
    if alignees is None:
        alignees = _survies_alignees(pensionnes, poids_cas, annee)

    coefficient = _coefficients_verses(revalorisation, annee)

    effectif_servi = effectif_de_l_annee(population)
    for pensionne in pensionnes:
        part = poids_cas.get(pensionne.code, 0.0)
        if part <= 0.0:
            continue
        poids = 0.0
        poids_masse = 0.0
        poids_actuel = 0.0
        poids_revalorise = 0.0
        # Ce qu'une réforme prospective sert, sous le droit d'avant elle et sous
        # le sien (:meth:`Pensionne.servie_par_le_droit`).
        poids_du_stock = 0.0
        poids_de_la_reforme = 0.0
        # La proposition se somme À PART, cohorte par cohorte : chacune a son
        # volet (:meth:`Pensionne.volet`), sa date de départ — que l'âge légal
        # peut reporter — et sa pension. Ses pensions ne sont pas servies dans
        # les années que le report fait travailler.
        masse_liberale = 0.0
        masse_au_compte = 0.0
        masse_garantie = 0.0
        fonds_recu = 0.0
        fonds_paye = 0.0
        poids_garantie = 0.0
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            age = annee - pensionne.generation - decalage
            survie = alignees.get((pensionne.code, pensionne.generation, decalage), 1.0)
            effectif = effectif_servi(age, annee) * survie
            # Ce que la cohorte touche de la pension d'une carrière complète
            # (:meth:`Pensionne.completude`) : il pèse ses MASSES, et non ses
            # têtes.
            pese = effectif * pensionne.completude(decalage)
            if actuel_seul_au_prorata and pensionne.choix and (options := pensionne.options(decalage)):
                stock = part * population.effectif(age, annee) * survie
                for d in options:
                    if d.annee > annee:
                        continue
                    tetes[TETES_TOUTES] += stock * d.part * _partie(annee, d.annee, d.mois)
                    tetes[ANNEES_SERVIES] += part * effectif * d.part * _servie(annee, d.annee, d.mois)
                    for droit in d.droits:
                        masses["actuel"] += part * pese * d.part * droit.versement(annee, True, coefficient)
                continue
            liquidation = pensionne.liquidation(decalage)
            # Née toute l'année, la cohorte ne compte de têtes que sa part
            # partie au 31 décembre, et de masses que les mois qu'elle touche
            # (:func:`_partie`, :func:`_servie`) ; la grille, toute l'année.
            mois = pensionne.mois_de_depart(decalage)
            partie = _partie(annee, liquidation, mois)
            if actuel_seul_au_prorata and partie <= 0.0:
                continue
            if partie > 0.0:
                part_servie = _servie(annee, liquidation, mois)
                if actuel_seul_au_prorata and mois is None and annee == liquidation:
                    part_servie = _prorata_liquidation(
                        annee, liquidation, pensionne.calendrier[decalage + _DEMI_TRANCHE])
                poids += effectif * partie
                if actuel_seul_au_prorata:
                    # Une personne au premier départ, même si d'autres
                    # pensions de la carrière s'ouvrent plusieurs années après.
                    tetes[TETES_TOUTES] += part * population.effectif(age, annee) * survie * partie
                    tetes[ANNEES_SERVIES] += part * effectif * part_servie
                    droits = pensionne.droits(decalage)
                    if droits is not None:
                        for droit in droits:
                            masses["actuel"] += part * pese * droit.versement(
                                annee, mois is not None, coefficient)
                        continue
                poids_masse += pese * part_servie
                poids_actuel += pese * part_servie * coefficient_servi(
                    pensionne.parts_regimes, revalorisation, liquidation, annee)
                if actuel_seul_au_prorata:
                    continue
                # Le poids revalorisé porte la revalorisation des pensions
                # SERVIES, et il faut qu'il soit à part : le coefficient
                # dépend de l'année de liquidation, qui n'est pas la même pour
                # les cinq cohortes de la tranche. Le sortir de la boucle
                # appliquerait à toutes celui de la génération du milieu, soit
                # deux ans d'indexation en trop d'un côté et en moins de
                # l'autre. C'est la règle du compte, toute la retraite : la
                # proposition, qui a la sienne, se somme à part.
                poids_revalorise += pese * part_servie * revalorisation.coefficient(
                    liquidation, annee)
                # Une réforme prospective sert à qui est parti avant elle la
                # pension du scénario 1, sous son droit jusqu'à la bascule.
                prospectif = pese * part_servie * revalorisation.coefficient_stock(
                    liquidation, annee
                ) * coefficient_historique(
                    pensionne.parts_regimes, revalorisation, liquidation,
                    min(annee, revalorisation.annee_bascule))
                if pensionne.servie_par_le_droit(decalage):
                    poids_du_stock += prospectif
                else:
                    poids_de_la_reforme += prospectif
            volet = pensionne.volet(decalage)
            depart = pensionne.depart_liberal(decalage)
            if annee < depart:
                continue
            if regle_liberale == REGLE_PROSPECTIVE:
                # Rangée parmi les réformes prospectives, elle sert à qui est
                # parti avant la bascule la pension du scénario 1, sous son
                # droit jusqu'à elle.
                sert = revalorisation.proposition.coefficient_stock(
                    depart, annee
                ) * coefficient_historique(
                    pensionne.parts_regimes, revalorisation, depart,
                    min(annee, revalorisation.annee_bascule)) * (
                    pensionne.pensions["actuel"] if pensionne.servie_par_le_droit(decalage)
                    else pensionne.capital(decalage) * volet.pension)
                servi = ServiParLaProposition(sert, au_compte=sert)
            else:
                servi = servi_par_la_proposition(
                    caisses_de_la_cohorte(pensionne, decalage, revalorisation),
                    revalorisation, depart, annee)
            part_liberale = pese * _servie(annee, depart, pensionne.mois_de_depart_liberal(decalage))
            masse_liberale += part_liberale * servi.paye
            masse_au_compte += part_liberale * servi.au_compte
            fonds_recu += part_liberale * servi.retenu
            fonds_paye += part_liberale * servi.ajoute
            # La garantie n'entre qu'à 65 ans, même pour qui est parti plus
            # tôt : avant, on ne touche pas le minimum vieillesse. Ce qu'elle
            # regarde se revalorise en DEUX morceaux : la pension du scénario 6
            # comme ce scénario la sert — la transition comprise, qui mène chaque
            # pension de ce que sa caisse en sert à ce que le compte en sert, et
            # une fois le fonds des mauvaises années passé —, et la rente du pilier comme le
            # pilier la sert, nominale et constante. Les deux étaient
            # revalorisées sur la masse salariale jusqu'au 23 septembre 2026.
            ouverture = volet.annee_ouverture_garantie + decalage
            if annee >= ouverture:
                mois_garantie = pensionne.mois_d_ouverture_garantie(decalage)
                poids_garantie += effectif * _partie(annee, ouverture, mois_garantie)
                masse_garantie += pese * _servie(annee, ouverture, mois_garantie) * (
                    servi.touche + revalorisation.coefficient_nominal(depart, annee)
                    * volet.rente_garantie
                )
        if poids <= 0.0:
            continue
        if actuel_seul_au_prorata:
            masses["actuel"] += part * poids_actuel * pensionne.pensions["actuel"]
            continue
        vivants += 1
        tetes[TETES_TOUTES] += part * poids
        tetes[TETES_GARANTIE] += part * poids_garantie
        for cle in CLES_CAS_TYPES:
            if cle == "notionnel_liberal":
                masses[cle] += part * masse_liberale
                continue
            if cle == RESSOURCES_GARANTIE:
                masses[cle] += part * masse_garantie
                continue
            regle = regle_revalorisation(cle)
            if regle == REGLE_PROSPECTIVE:
                masses[cle] += (part * poids_du_stock * pensionne.pensions["actuel"]
                                + part * poids_de_la_reforme * pensionne.pensions[cle])
                continue
            if regle == REGLE_COMPTE:
                poids_cle = poids_revalorise
            elif cle == "actuel":
                poids_cle = poids_actuel
            else:
                poids_cle = poids_masse
            masses[cle] += part * poids_cle * pensionne.pensions[cle]
        masses[MASSE_STOCK] += part * poids_du_stock * pensionne.pensions["actuel"]
        masses[MASSE_AU_COMPTE] += part * masse_au_compte
        masses[MASSE_FONDS_RECU] += part * fonds_recu
        masses[MASSE_FONDS_PAYE] += part * fonds_paye
    return masses, vivants, tetes


@dataclass(frozen=True)
class CoutGarantie:
    """Le coût annuel d'un plancher, et qui en bénéficie : ce que le portage
    rend du barème appliqué à une distribution (``coutGarantie`` de
    ``moteur/js/garantie.js``), relu par le pont (:func:`~.pont.garantie`)."""

    #: Plancher mensuel appliqué, dans les euros de la distribution.
    plancher_mensuel: float
    #: Rapport par lequel toutes les pensions ont été déplacées avant le barème.
    facteur: float
    #: Part des retraités dont la pension tombe sous le plancher.
    part_beneficiaires: float
    #: Nombre de retraités concernés.
    beneficiaires: float
    #: Complément moyen versé à un bénéficiaire, par mois.
    complement_moyen_mensuel: float
    #: Coût annuel total, en millions d'euros de la distribution.
    cout_annuel_meur: float


@dataclass(frozen=True)
class GarantieProjetee:
    """La garantie d'une année, chiffrée sur la distribution des pensions."""

    #: Rapport par lequel la distribution observée a été déplacée : la
    #: pension moyenne que la garantie regarde cette année-là, sur la pension
    #: moyenne du système actuel l'année de l'enquête. Un vaut « les pensions
    #: telles qu'elles sont ».
    facteur: float
    #: Retraités auxquels le barème est appliqué : ceux qui ont atteint
    #: soixante-cinq ans, sur l'échelle de l'enquête.
    effectif: float
    #: Ceux d'entre eux qui tombent sous le plancher ET la réclament.
    beneficiaires: float
    #: Coût annuel, en millions d'euros CONSTANTS de l'année de référence,
    #: pour ceux qui la réclament.
    cout_constants: float
    #: Ceux qui tombent sous le plancher, qu'ils la réclament ou non.
    ayants_droit: float = 0.0
    #: Part des ayants droit qui la réclament : ``beneficiaires`` sur
    #: ``ayants_droit``, et le coût dans la même proportion.
    taux_recours: float = 1.0
    #: Les avances que les décès de l'année libèrent, avec leurs intérêts, en
    #: millions d'euros constants : ce que les successions AURAIENT à rendre.
    avances_liberees_constants: float = 0.0
    #: Ce qu'elles rendent : la part ``part_reprise_immediate`` des avances
    #: libérées l'année même, et ce que le logement des couples rend des
    #: avances libérées ``report_annees`` plus tôt. Zéro avant la bascule, les
    #: avances commençant avec elle.
    reprises_constants: float = 0.0
    #: Les avances en cours en fin d'année, intérêts compris, en millions
    #: d'euros constants : la créance de l'État sur les bénéficiaires vivants.
    stock_avances_constants: float = 0.0
    #: Le taux réel de l'année, lu sur la courbe des taux et déflaté.
    taux_reel: float = 0.0
    #: La part de l'avance que la succession couvre, celle qui a servi :
    #: calculée sur le patrimoine des retraités, ou réglée. En valeur à la date
    #: du décès : ce que le logement rend plus tard y est ramené par les
    #: intérêts qu'il a courus.
    part_reprise: float = 0.0
    #: La durée moyenne d'une avance : l'espérance de vie à 65 ans de la
    #: population dont la mortalité a servi, en années.
    duree_avances: float = 0.0
    #: Cette population : le vingtile de niveau de vie où la pension moyenne
    #: des bénéficiaires les place, ou ``None`` pour la population générale.
    population_mortalite: str | None = None
    #: La part des femmes parmi les bénéficiaires, qui pèse les deux courbes
    #: de survie : les pensions des femmes sont plus basses, et elles vivent
    #: plus longtemps.
    part_femmes: float = 0.0
    #: Le nombre moyen d'avances qu'une succession porte : un bénéficiaire
    #: seul en laisse une, un couple de deux bénéficiaires en laisse deux sur
    #: la succession du survivant. Un vaut « chacun sa succession ».
    avances_par_succession: float = 1.0
    #: La part des avances libérées que les successions rendent SANS ATTENDRE,
    #: au décès du bénéficiaire. Le reste de ``part_reprise`` est le logement
    #: d'un couple, repris au décès du survivant, ``report_annees`` plus tard.
    part_reprise_immediate: float = 0.0
    #: Ce que la reprise du logement attend, en années entières : ce que vit
    #: en moyenne le conjoint survivant. Zéro sans report.
    report_annees: int = 0
    #: Ce qu'un euro d'avance est devenu quand le logement le rend : les
    #: intérêts de ``report_annees`` années au taux réel moyen. Un sans report.
    facteur_report: float = 1.0
    #: La part des décès de bénéficiaires qui surviennent en couple.
    deces_en_couple: float = 0.0
    #: Ce que vit ensuite le conjoint survivant, en années.
    duree_veuvage: float = 0.0


class GarantieDistribution:
    """Ce que la garantie vieillesse coûte chaque année, lu sur la distribution.

    LE PROBLÈME QU'ELLE RÉSOUT. La garantie du scénario 6 est une allocation
    sous condition de ressources : son coût est tout entier celui de la queue
    basse de la distribution des pensions, et treize carrières choisies pour couvrir les
    configurations du système n'ont pas de queue basse. Chiffrée sur les cas
    types, elle valait zéro de 2030 à 2070 avant le 19 septembre 2026, puis un
    ordre de grandeur ; ``limites.md`` disait qu'il fallait la remplacer.
    C'est fait ici : le barème est appliqué à la distribution que l'échantillon
    interrégimes de retraités de la DREES publie par tranches de cent euros —
    le portage sait le faire pour une année (``moteur/js/garantie.js``, que le
    pont fait appeler : note de décision 0007) —, et la grille ne sert plus
    qu'à dire de combien cette distribution BOUGE d'une année à l'autre.

    DEUX MOUVEMENTS, UN SEUL FACTEUR. Entre l'année de l'enquête et l'année
    ``t``, la distribution des ressources que la garantie regarde se déplace
    pour deux raisons : les pensions du scénario 6 ne sont pas celles du
    système actuel (le rapport contributif, plus la rente du pilier capitalisé
    qu'une allocation différentielle compte aussi), et les pensions montent en
    termes réels avec les salaires. Les deux se composent en un seul nombre,
    la pension moyenne que la garantie regarde en ``t`` sur la pension moyenne
    du système actuel l'année de l'enquête, l'une et l'autre par tête et en
    euros constants, l'une et l'autre lues sur la même grille. Le déplacement
    est proportionnel et uniforme — c'est la convention de
    ``moteur/js/garantie.js``, et elle reste un ordre de grandeur là où
    l'assiette observée est un calcul.

    L'EFFECTIF suit les têtes de la grille : les retraités de la DREES l'année
    de l'enquête, multipliés par le rapport des têtes de soixante-cinq ans et
    plus en ``t`` aux têtes de l'enquête. La garantie n'entre qu'à cet âge,
    comme l'ASPA ; qui a liquidé avant l'attend, et la distribution des
    pensions de ceux qui l'attendent est supposée celle de tous.

    LE PLANCHER est celui des paramètres, dans les euros de l'enquête : la
    garantie de base, plus l'allocation d'isolement si le foyer paramétré est
    une personne seule — le même que le simulateur applique à une carrière.
    L'enquête ne dit pas avec qui l'on vit ; la page donne l'autre plancher à
    côté, et le coût réel est entre les deux.

    CE QUI EST FIGÉ. La FORME de la distribution est celle de l'enquête, et
    elle est tenue constante : on la déplace, on ne la déforme pas. Avant
    l'année de l'enquête, le même déplacement est appliqué à rebours, ce qui
    fait du passé une extrapolation au même titre que l'avenir. Une seule
    méthode sur toute la série, plutôt qu'une falaise entre deux.

    LE RECOURS. La garantie se demande, comme l'ASPA, et le programme retient
    l'hypothèse que la DREES mesure sur celle-ci : un ayant droit sur deux la
    réclame (``Parametres.taux_recours_garantie``). Les bénéficiaires et le
    coût sont ceux qui réclament ; ``ayants_droit`` garde le compte de tous
    ceux qui tombent sous le plancher.

    LA FORME. Le barème est dégressif depuis le 9 novembre 2026 (décisions 100
    à 102 du programme) : ``part_retrait_entier`` et ``taux_retrait`` sont
    ceux des paramètres, les mêmes aux deux planchers, et « sous le plancher »
    se lit désormais « sous la sortie », une fois et demie le plancher, où le
    complément s'éteint (``complementGarantie``). Sans eux — un et un —, le
    barème est différentiel. Une forme qui n'en est pas une, c'est le barème
    qui la refuse, au premier chiffrage.
    """

    def __init__(self, distribution: DistributionPensions, plancher_mensuel: float,
                 pension_reference: float, effectif_par_tete: float,
                 vers_constants: float, taux_recours: float = 1.0,
                 distributions_sexe: dict[str, DistributionPensions] | None = None,
                 part_femmes: float = 0.0,
                 rapport_deplacement: float = 1.0,
                 plancher_majore: float | None = None,
                 part_seule: dict[str, float] | None = None,
                 population_mortalite: str | None = None, *,
                 part_retrait_entier: float = 1.0,
                 taux_retrait: float = 1.0) -> None:
        if not 0.0 < taux_recours <= 1.0:
            raise ValueError("le taux de recours est une part, entre zéro exclu et un")
        #: La forme du barème : la part du plancher jusqu'où la pension est
        #: retirée en entier, et ce qu'un euro de plus retire au-delà.
        self.part_retrait_entier = part_retrait_entier
        self.taux_retrait = taux_retrait
        if rapport_deplacement <= 0.0:
            raise ValueError("le rapport des deux facteurs doit être strictement positif")
        #: Les deux colonnes de sexe de l'enquête, et le poids de chacune. Elles
        #: ne servent que si le rapport diffère de un : à un, la convention
        #: uniforme s'applique et la colonne « ensemble » suffit — elle est
        #: d'ailleurs la seule qui soit exacte, le mélange des deux autres ne la
        #: redonnant qu'à l'arrondi de publication près.
        self.distributions_sexe = distributions_sexe
        self.part_femmes = part_femmes
        #: ``r = f_F / f_H`` : de combien les pensions des femmes tombent plus
        #: que celles des hommes. Un pour la convention uniforme.
        self.rapport_deplacement = rapport_deplacement
        #: Le plancher de qui vit SEUL — 800 + 250 €. ``plancher_mensuel`` est
        #: alors celui de qui vit à deux, et ``part_seule`` dit, sexe par sexe,
        #: dans quelle proportion les mélanger. ``None`` sert le plancher
        #: unique à tout le monde, comme avant le 21 septembre 2026.
        self.plancher_majore = plancher_majore
        #: Part des bénéficiaires de chaque sexe qui vit seule, moyennée sur
        #: les années vécues après 65 ans (INSEE, recensement 2021).
        self.part_seule = part_seule
        #: Le vingtile de niveau de vie des bénéficiaires, dont la mortalité
        #: pèse ces années vécues. Les reprises lisent la même table : une
        #: population décrite deux fois différemment dans le même calcul est
        #: exactement ce que ce module passe son temps à corriger.
        self.population_mortalite = population_mortalite
        self.distribution = distribution
        #: Part des ayants droit qui réclament la garantie.
        self.taux_recours = taux_recours
        #: Le plancher, dans les euros de l'enquête.
        self.plancher_mensuel = plancher_mensuel
        #: Pension moyenne du système actuel l'année de l'enquête, par tête et
        #: en euros constants de référence : le dénominateur du facteur.
        self.pension_reference = pension_reference
        #: Retraités de l'enquête par tête de la grille la même année.
        self.effectif_par_tete = effectif_par_tete
        #: Coefficient des euros de l'enquête aux euros constants de référence.
        self.vers_constants = vers_constants

    def chiffrer_distribution(self, effectif: float, facteur: float) -> CoutGarantie:
        """Le barème appliqué à la distribution, d'un seul facteur ou de deux.

        À ``rapport_deplacement = 1`` on lit la colonne « ensemble » de
        l'enquête, et c'est la seule lecture EXACTE : le mélange de ses deux
        colonnes de sexe ne la redonne qu'à l'arrondi de publication près, la
        DREES arrondissant ses parts au centième de point. Faire passer la
        convention uniforme par le mélange lui ferait donc perdre un
        dix-millième pour rien.

        Au-delà, chaque sexe est déplacé de son propre facteur, sous contrainte
        que la moyenne d'ensemble bouge du même — c'est ce que la grille de cas
        types a le dernier mot pour dire, et le rapport ne fait que le
        répartir.
        """
        # LE RACCOURCI NE VAUT QUE S'IL N'Y A RIEN À MÉLANGER. À rapport un ET
        # sans mélange de planchers, la colonne « ensemble » suffit, et elle
        # est la seule lecture exacte. Dès qu'un des deux mélanges est demandé,
        # il faut passer par les sexes — les planchers se mélangent dans une
        # proportion qui DÉPEND du sexe, et la colonne d'ensemble ne le sait
        # pas.
        [chiffre] = pont.garantie([self.appel_du_bareme(effectif, facteur)])
        return chiffre

    def appel_du_bareme(self, effectif: float, facteur: float) -> tuple:
        """L'appel du barème que :meth:`chiffrer_distribution` demande au
        portage (:func:`pont.garantie`, ``moteur/js/garantie.js``) : qui en
        chiffre plusieurs les demande d'un seul lot, comme l'effet retour
        pour l'ASPA d'une année."""
        if self.distributions_sexe is None or (
            self.rapport_deplacement == 1.0 and self.part_seule is None
        ):
            return ("cout_garantie", self.distribution, effectif, self.plancher_mensuel,
                    facteur, self.part_retrait_entier, self.taux_retrait)
        return ("cout_garantie_par_sexe",
                self.distributions_sexe["F"], self.distributions_sexe["H"],
                self.part_femmes, effectif, self.plancher_mensuel, facteur,
                self.rapport_deplacement, self.plancher_majore, self.part_seule,
                self.part_retrait_entier, self.taux_retrait)

    def facteurs_des_sexes(self, facteur: float) -> tuple[float, float]:
        """Les deux facteurs sous lesquels ce calage déplace chaque sexe."""
        if self.rapport_deplacement == 1.0 or self.distributions_sexe is None:
            return facteur, facteur
        moyenne_femmes, moyenne_hommes = pont.garantie([
            ("pension_moyenne", self.distributions_sexe[sexe]) for sexe in ("F", "H")])
        [facteurs] = pont.garantie([
            ("facteurs_par_sexe", moyenne_femmes, moyenne_hommes, self.part_femmes, facteur,
             self.rapport_deplacement)])
        return facteurs

    def chiffrer(self, masses: dict[str, float], tetes: dict[str, float]) -> GarantieProjetee:
        """La garantie d'une année, d'après les masses et les têtes de la grille."""
        tetes_garantie = tetes[TETES_GARANTIE]
        if tetes_garantie <= 0.0 or self.pension_reference <= 0.0:
            return GarantieProjetee(0.0, 0.0, 0.0, 0.0)
        facteur = masses[RESSOURCES_GARANTIE] / tetes_garantie / self.pension_reference
        if facteur <= 0.0:
            return GarantieProjetee(0.0, 0.0, 0.0, 0.0)
        effectif = self.effectif_par_tete * tetes_garantie
        chiffre = self.chiffrer_distribution(effectif, facteur)
        return GarantieProjetee(
            facteur=facteur,
            effectif=effectif,
            beneficiaires=chiffre.beneficiaires * self.taux_recours,
            cout_constants=chiffre.cout_annuel_meur * self.vers_constants * self.taux_recours,
            ayants_droit=chiffre.beneficiaires,
            taux_recours=self.taux_recours,
        )


def _garantie_distribution(simulateur: SimulateurDeDonnees, pensionnes: list[Pensionne],
                           population: Population | CohortesServies,
                           poids: Callable[[int], dict[str, float]],
                           revalorisation: "RevalorisationServie",
                           distribution: DistributionPensions | None = None,
                           ) -> GarantieDistribution:
    """Cale la distribution sur la grille, l'année de l'enquête."""
    if distribution is None:
        distribution = simulateur.distribution
    parametres = simulateur.parametres
    macro = simulateur.macro
    millesime = distribution.millesime
    masses, _, tetes = _masses(pensionnes, population, millesime, poids(millesime),
                               revalorisation)
    # LE PLANCHER D'UNE POPULATION N'EST PAS CELUI D'UNE PERSONNE, et le dépôt
    # servait le majoré à tout le monde jusqu'au 21 septembre 2026. La garantie
    # vaut 800 € par personne PLUS 250 € à qui vit seul : c'est un fait, pas
    # une convention, et le recensement le mesure âge par âge et par sexe. Le
    # dépôt le lit déjà pour les reprises sur succession ; il le lit désormais
    # ici aussi. ``situation_foyer`` reste ce qu'il a toujours été pour une
    # CARRIÈRE — le simulateur demande la vôtre — et ne décide plus pour tous.
    plancher = parametres.garantie_vieillesse_mensuelle
    plancher_majore = plancher + parametres.allocation_isolement_mensuelle
    vers_enquete = macro.coefficient_prix(
        parametres.annee_euros_garantie_vieillesse, millesime)
    toutes = tetes[TETES_TOUTES]
    reference = masses["actuel"] / toutes if toutes > 0.0 else 0.0
    # LA TABLE QUI PÈSE LES ANNÉES VÉCUES EST CELLE DES BÉNÉFICIAIRES, et non
    # celle de la population générale. Qui vit seul dépend de l'âge, et
    # combien d'années on passe à chaque âge dépend de la mortalité : les plus
    # modestes meurent plus tôt, pèsent donc moins les grands âges — ceux où
    # l'on vit seul —, et le recensement ne dit pas la même chose selon la
    # table qui le pèse. Le vingtile est celui de la pension moyenne de ceux
    # que le plancher MAJORÉ concerne : le plus large des deux, donc celui qui
    # dit qui pourrait être servi, et il est calculé ici une fois pour que les
    # reprises lisent la même table que le coût.
    mortalite = simulateur.mortalite
    population_mortalite = None
    facteur_enquete = (
        masses[RESSOURCES_GARANTIE] / tetes[TETES_GARANTIE] / reference
        if tetes[TETES_GARANTIE] > 0.0 and reference > 0.0 else 0.0
    )
    if facteur_enquete > 0.0 and mortalite.annee_niveaux_de_vie is not None:
        poids_tranches = 0.0
        somme_pensions = 0.0
        # Ce que le barème sert de chaque tranche, demandé au portage d'un
        # seul lot (``pont.garantie``).
        servies = pont.garantie([
            ("manque_moyen", tranche.borne_inferieure * facteur_enquete,
             (None if tranche.borne_superieure is None
              else tranche.borne_superieure * facteur_enquete),
             plancher_majore * vers_enquete,
             parametres.part_retrait_entier_garantie,
             parametres.taux_retrait_garantie)
            for tranche in distribution.tranches])
        for tranche, (concernee, _) in zip(distribution.tranches, servies, strict=True):
            if concernee <= 0.0:
                continue
            milieu = (tranche.borne_inferieure if tranche.borne_superieure is None
                      else 0.5 * (tranche.borne_inferieure + tranche.borne_superieure))
            poids_tranches += tranche.part * concernee
            somme_pensions += tranche.part * concernee * milieu * facteur_enquete
        if poids_tranches > 0.0:
            population_mortalite = mortalite.population_niveau_de_vie_euros(
                somme_pensions / poids_tranches
                * macro.coefficient_prix(millesime, mortalite.annee_niveaux_de_vie))
    couple = simulateur.vie_en_couple
    part_seule = {
        sexe: 1.0 - couple.part_moyenne(
            sexe,
            list(mortalite.courbe_survie(
                65, parametres.annee_bascule, sexe, True, population_mortalite)),
        )
        for sexe in ("F", "H")
    }
    # LE RAPPORT DES DEUX SEXES EST LU, PAS SUPPOSÉ, depuis le 21 septembre
    # 2026 : l'enquête publie la part de la durée validée qui n'a pas été
    # cotisée, et un compte notionnel ne crédite que ce qui l'a été. Un
    # paramètre réglé remplace la lecture — un le ramène à la convention
    # uniforme, celle d'avant.
    caracteristiques = simulateur.caracteristiques
    rapport = parametres.rapport_deplacement_sexe
    if rapport is None:
        rapport = caracteristiques.rapport_deplacement()
    return GarantieDistribution(
        distribution=distribution,
        distributions_sexe=simulateur.distributions_par_sexe,
        # La part des femmes parmi ceux que la distribution décrit : les
        # résidents en France, si elle ne garde qu'eux.
        part_femmes=getattr(distribution, "part_femmes_residents",
                            caracteristiques.part_femmes),
        rapport_deplacement=rapport,
        plancher_mensuel=plancher * macro.coefficient_prix(
            parametres.annee_euros_garantie_vieillesse, millesime),
        plancher_majore=plancher_majore * macro.coefficient_prix(
            parametres.annee_euros_garantie_vieillesse, millesime),
        part_seule=part_seule,
        population_mortalite=population_mortalite,
        pension_reference=reference,
        # L'échelle est celle des retraités de la DREES, résidents à
        # l'étranger compris : la distribution qui ne garde que les résidents
        # en France en porte la part, et l'effectif la suit.
        effectif_par_tete=(
            simulateur.effectifs.effectif("tous_regimes", millesime)
            * distribution.part_residents / toutes
            if toutes > 0.0 else 0.0
        ),
        vers_constants=macro.coefficient_prix(
            millesime, parametres.annee_euros_constants),
        taux_recours=parametres.taux_recours_garantie,
        part_retrait_entier=parametres.part_retrait_entier_garantie,
        taux_retrait=parametres.taux_retrait_garantie,
    )


@dataclass
class _ComplementairesSalaries:
    """Les personnes que servent ensemble l'Ircantec et l'Agirc-Arrco.

    Les années avant titularisation comprennent aussi du temps partiel ou
    une disponibilité. Les assimiler toutes à un contrat public attribue
    presque systématiquement l'Ircantec aux titulaires. Sur la grille
    complète on estime la répartition des affiliations dans le groupe,
    après fusion des droits, sans toucher aux carrières individuelles.
    """

    personnes: float = 0.0
    contractuels: float = 0.0

    def compter(self, code: str, regimes: Collection[str], effectif: float) -> None:
        """Une cohorte ne compte qu'une fois, même si elle touche les deux."""
        if "ircantec" in regimes or "agirc_arrco" in regimes:
            self.personnes += effectif
            if code == "contractuel_public" and "agirc_arrco" not in regimes:
                self.contractuels += effectif

    def repartir(self, tetes: dict[str, float], masses: dict[str, float],
                 ircantec: float, agirc_arrco: float | None, *,
                 pension_annuelle: float, part_carrieres_entieres: float,
                 pension_agirc_arrco: float | None = None) -> float:
        """Répartir le stock à dépense constante, en euros avant ancrage.

        Le cas type contractuel représente aussi des passages courts. Seules
        les carrières entières équivalentes sont réservées à l'Ircantec.
        Sans observation Agirc-Arrco, on garde la convention antérieure,
        aucun contrat public de ce cas type ne cumule les deux pensions.

        Dès que les deux moyennes sont connues, on rend séparément le
        solde entre l'enveloppe des deux caisses et leurs droits directs.
        Lui attribuer des bénéficiaires gonflerait leur pension moyenne.
        """
        reserves = self.contractuels
        if agirc_arrco is not None:
            reserves *= part_carrieres_entieres
        if not 0 <= reserves <= ircantec <= self.personnes:
            raise ValueError("Effectif Ircantec incompatible avec les carrières de la grille")
        maximum = self.personnes - reserves
        minimum = self.personnes - ircantec
        prive = maximum if agirc_arrco is None else min(maximum, max(minimum, agirc_arrco))
        if min(tetes.get("ircantec", 0.0), tetes.get("agirc_arrco", 0.0)) <= 0.0:
            raise ValueError("La grille doit servir les deux complémentaires des salariés")
        total = masses["ircantec"] + masses["agirc_arrco"]
        public = ircantec * pension_annuelle
        if not 0 < public < total:
            raise ValueError("Pension Ircantec incompatible avec la dépense des complémentaires")
        reste = total - public
        if pension_agirc_arrco is not None and pension_agirc_arrco <= 0:
            raise ValueError("Pension Agirc-Arrco non positive")
        masses["ircantec"] = public
        masses["agirc_arrco"] = reste if pension_agirc_arrco is None else prive * pension_agirc_arrco
        tetes["ircantec"], tetes["agirc_arrco"] = ircantec, prive
        return reste - masses["agirc_arrco"]


def _servies_par_regime(pensionnes: list[Pensionne], population: Population | CohortesServies, annee: int,
                        poids_cas: dict[str, float], revalorisation: RevalorisationServie,
                        alignees: dict[tuple[str, int, int], float],
                        complementaires: _ComplementairesSalaries | None = None,
                        *, prorata: bool = False,
                        ) -> Iterable[tuple[str, str, float, float]]:
    """Chaque cohorte servie une année, régime par régime : son cas type, le
    régime au bout de ses fusions, ses têtes et sa masse du scénario 1, aux
    survivants que ``alignees`` lui laisse (:func:`_survies_alignees`)."""
    for _, code, regime, n, masse in _servies_par_cohorte(
            pensionnes, population, annee, poids_cas, revalorisation, alignees,
            complementaires, prorata=prorata):
        yield code, regime, n, masse


def _servies_par_cohorte(pensionnes: list[Pensionne], population: Population | CohortesServies, annee: int,
                         poids_cas: dict[str, float], revalorisation: RevalorisationServie,
                         alignees: dict[tuple[str, int, int], float],
                         complementaires: _ComplementairesSalaries | None = None,
                         *, prorata: bool = False,
                         ) -> Iterable[tuple[int, str, str, float, float]]:
    """Conserver l'année de naissance jusqu'au dernier calage des survies."""
    # Le barème est commun aux carrières du régime liquidées la même
    # année. Cette table ne vit que le temps du calcul annuel.
    coefficient = _coefficients_verses(revalorisation, annee)

    regime_de_tete = functools.cache(revalorisation.regime_de_tete)
    for pensionne in pensionnes:
        part = poids_cas.get(pensionne.code, 0.0)
        if part <= 0.0 or not pensionne.parts_regimes:
            continue
        # Tant qu'aucune cohorte du cas type n'a liquidé, on peut éviter
        # de regrouper ses caisses et de parcourir ses cinq départs.
        premier = (min(pensionne.departs) if pensionne.departs
                   else pensionne.annee_liquidation - _DEMI_TRANCHE)
        if premier > annee and not (prorata and pensionne.choix):
            continue
        regroupees: dict[str, list[tuple[str, float]]] = {}
        for regime, part_regime in pensionne.parts_regimes.items():
            regroupees.setdefault(regime_de_tete(regime), []).append(
                (regime, part_regime))
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            liquidation = pensionne.liquidation(decalage)
            options = pensionne.options(decalage) if prorata and pensionne.choix else ()
            if options:
                # Ne pas écarter une décote antérieure au taux plein.
                liquidation = min(d.annee for d in options)
            if liquidation > annee:
                continue
            # Même née en décembre, la cohorte touche l'année entière
            # dès la deuxième année civile qui suit celle du départ.
            if options or annee >= liquidation + 2:
                partie = part_servie = 1.0
            else:
                mois = pensionne.mois_de_depart(decalage)
                partie = _partie(annee, liquidation, mois)
                if partie <= 0.0:
                    continue
                part_servie = _servie(annee, liquidation, mois)
                if prorata and mois is None and annee == liquidation:
                    part_servie = _prorata_liquidation(
                        annee, liquidation, pensionne.calendrier[decalage + _DEMI_TRANCHE])
            age = annee - pensionne.generation - decalage
            survie = alignees.get((pensionne.code, pensionne.generation, decalage), 1.0)
            effectif = part * population.effectif(age, annee) * survie
            servis = effectif * partie
            # Le nombre de bénéficiaires est un stock de fin d'année. Le
            # calage des masses suit la même exposition que _masses.
            if isinstance(population, CohortesServies):
                effectif = part * population.moyen(age, annee) * survie
            pese = effectif * pensionne.completude(decalage)
            droits = pensionne.droits(decalage) if prorata else None
            if options or droits is not None:
                # Une tête par caisse et par personne. Deux dates alternatives
                # appartiennent à deux fractions distinctes de la cohorte.
                stock = part * population.effectif(age, annee) * survie
                etale = bool(pensionne.mois)
                issues = ((d.part, d.droits) for d in options) if options else ((1.0, droits),)
                for proportion, lignes in issues:
                    par_caisse = {}
                    for droit in lignes:
                        montant = droit.versement(annee, etale, coefficient)
                        if montant <= 0.0:
                            continue
                        tete = regime_de_tete(droit.regime)
                        fraction = _partie(annee, droit.annee, droit.mois if etale else None)
                        n, m = par_caisse.get(tete, (0.0, 0.0))
                        par_caisse[tete] = max(n, fraction), m + montant
                    for tete, (fraction, montant) in par_caisse.items():
                        yield (pensionne.generation + decalage, pensionne.code, tete,
                               stock * proportion * fraction, pese * proportion * montant)
                continue
            if complementaires is not None:
                complementaires.compter(pensionne.code, regroupees, servis)
            pension_servie = pese * part_servie * pensionne.pensions["actuel"]
            for tete, parts in regroupees.items():
                valeur = 0.0
                for regime, fraction in parts:
                    valeur += fraction * coefficient(regime, liquidation)
                yield pensionne.generation + decalage, pensionne.code, tete, servis, pension_servie * valeur


def _masses_regimes(pensionnes: list[Pensionne], population: Population | CohortesServies, annee: int,
                    poids_cas: dict[str, float], revalorisation: RevalorisationServie,
                    poids_alignement: dict[str, float] | None = None, *,
                    effectifs: EffectifsRetraites | None = None,
                    ) -> tuple[dict[str, float], dict[str, float]]:
    """La masse du scénario 1 et ses têtes, régime par régime, une année.

    Le régime est pris au bout de ses fusions, comme le COR le compte ; la
    masse de chacun est sa part de la pension (:attr:`Pensionne.parts_regimes`),
    revalorisée par :func:`coefficient_servi`. Une tête compte dans
    chacun des régimes qui la servent. Pour reconstituer la dépense sur
    la grille nationale, :func:`_ventilation_regimes` rend aussi la dépense
    des deux complémentaires avant le calcul des droits directs.

    ``poids_alignement`` pèse la grille entière quand ``poids_cas`` n'en garde
    que quelques cas types : leurs survivants sont alors ceux que la grille leur
    laisse (:func:`_survies_alignees`). Sur la seule grille nationale, ``effectifs``
    permet de répartir le groupe des complémentaires des salariés à dépense
    constante (:class:`_ComplementairesSalaries`).
    """
    alignees = _survies_alignees(
        pensionnes, poids_cas if poids_alignement is None else poids_alignement, annee)
    masses, tetes, _ = _ventilation_regimes(
        pensionnes, population, annee, poids_cas, revalorisation, alignees, effectifs)
    return masses, tetes


def _ventilation_regimes(pensionnes: list[Pensionne], population: Population | CohortesServies, annee: int,
                         poids_cas: dict[str, float], revalorisation: RevalorisationServie,
                         alignees: dict[tuple[str, int, int], float],
                         effectifs: EffectifsRetraites | None,
                         ) -> tuple[dict[str, float], dict[str, float], float | None]:
    """Droits directs, bénéficiaires et enveloppe des deux caisses à ventiler."""
    groupe = _ComplementairesSalaries() if effectifs is not None else None
    masses: dict[str, float] = {}
    tetes: dict[str, float] = {}
    enveloppe = None
    for _, regime, effectif, masse in _servies_par_regime(
            pensionnes, population, annee, poids_cas, revalorisation, alignees, groupe):
        tetes[regime] = tetes.get(regime, 0.0) + effectif
        masses[regime] = masses.get(regime, 0.0) + masse
    if groupe is not None and effectifs is not None:
        cible = effectifs.beneficiaires_ircantec(annee)
        if cible is not None:
            pension, part = revalorisation.stock_ircantec(annee)
            prive = revalorisation.stock_agirc_arrco(annee)
            if prive is not None:
                # Conserver le total avant de remplacer les deux masses
                # par les droits directs. Même un écart nul doit être ventilé.
                enveloppe = masses.get("agirc_arrco", 0.0) + masses.get("ircantec", 0.0)
            groupe.repartir(
                tetes, masses, cible, effectifs.beneficiaires_agirc_arrco(annee),
                pension_annuelle=pension, part_carrieres_entieres=part,
                pension_agirc_arrco=prive)
    return masses, tetes, enveloppe


#: L'âge en deçà duquel la recette ne compte aucun cotisant : 50 ans, l'ancien
#: plancher de la pyramide, qu'elle garde depuis que la pyramide commence à 48
#: ans, où part le militaire (action 138, étape 3). Ce biais des cotisants de
#: moins de 50 ans, qui fausse le facteur d'assiette du scénario 6, est au
#: propriétaire (action 138, étape 19, « Trouvé en chemin » de la note du 14
#: octobre) : le corriger, c'est peser les cotisants par
#: ``bilan_compte.effectif_cotisant``.
AGE_MINIMAL_DES_COTISANTS = 50


def _effectif_cotisant(effectif: Callable[[int, int], float], age: int, annee: int) -> float:
    """L'effectif d'une classe d'âge qui cotise, nul sous
    :data:`AGE_MINIMAL_DES_COTISANTS`."""
    if age < AGE_MINIMAL_DES_COTISANTS:
        return 0.0
    return effectif(age, annee)


def _masses_cotisations(pensionnes: list[Pensionne], population: Population | CohortesServies,
                        annee: int, poids_cas: dict[str, float]) -> dict[str, float]:
    """Ce que les COTISANTS versent une année donnée, sous les deux barèmes.

    Le pendant de :func:`_masses`, du côté de la recette, et bâti sur la même
    grille : les mêmes carrières, les mêmes poids de cas types, les mêmes
    effectifs de classe d'âge. Une différence, et elle tient à ce qu'une
    cotisation n'est pas une pension. Une pension ne bouge plus après la
    liquidation, si bien que la cohorte voisine sert le même montant décalé
    d'un an ; une cotisation change chaque année de la carrière, et la cohorte
    née un an plus tôt verse, l'année ``t``, ce que la cohorte de la grille
    versait en ``t − 1``. C'est cette année-là qu'on va chercher.

    Le poids des cas types est celui des COTISANTS de leur caisse, et non de
    ses retraités : ``poids_cas`` vient ici de ``simulateur.cotisants``, la
    série que le COR publie et projette régime par régime. Jusqu'au 20
    septembre 2026, c'étaient les retraités qui servaient, faute d'une série de
    cotisants, et ``limites.md`` disait le biais : les régimes qui s'éteignent
    — dont les taux sont parmi les plus élevés — comptaient leurs retraités
    d'hier au lieu de leurs cotisants de demain, et poussaient le rapport vers
    le bas.
    """
    cles = CLES_RECETTES + CLES_ASSIETTES
    masses = {cle: 0.0 for cle in cles}
    # Passé la liquidation du droit en vigueur, ceux que la proposition fait
    # encore cotiser sont des survivants, que la grille répartit à ses poids.
    alignees = _survies_alignees(pensionnes, poids_cas, annee)
    effectif = effectif_de_l_annee(population)
    for pensionne in pensionnes:
        part = poids_cas.get(pensionne.code, 0.0)
        if part <= 0.0:
            continue
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            poids = (_effectif_cotisant(effectif, annee - pensionne.generation - decalage,
                                        annee)
                     * alignees.get((pensionne.code, pensionne.generation, decalage), 1.0))
            if poids <= 0.0:
                continue
            # Ce que la proposition prélève, et sur quels revenus, est celui
            # du volet de la cohorte : l'âge légal la fait peut-être cotiser
            # plus longtemps.
            volet = pensionne.volet(decalage)
            for cle in cles:
                if cle == "notionnel_liberal":
                    versee = volet.versee(annee - decalage)
                elif cle == ASSIETTE_LIBERALE:
                    versee = volet.assiette.get(annee - decalage, 0.0)
                else:
                    versee = pensionne.cotisations.get(cle, {}).get(annee - decalage, 0.0)
                if versee:
                    masses[cle] += part * poids * versee
    return masses


def _masses_a_part(pensionnes: list[Pensionne], population: Population | CohortesServies,
                   annee: int, poids_cas: dict[str, float]) -> dict[str, tuple[float, float]]:
    """Ce que les cotisants versent, une année, à chaque caisse que la proposition
    laisse à part et qui n'est pas entrée au compte : ce qu'elle en reçoit, et ce
    qu'ils versent en tout au-dessus du taux unique, en euros courants.

    Une caisse entre au compte à une DATE, et non à un âge : les cinq cohortes d'une
    génération de la grille lisent donc la même année civile, jusqu'à leur propre
    départ, comme :func:`_masses_pilier` le fait du pilier. Lues à l'âge de la grille,
    comme les cotisations de :func:`_masses_cotisations`, elles étaleraient l'entrée
    de l'Agirc-Arrco sur quatre ans.
    """
    masses: dict[str, tuple[float, float]] = {}
    alignees = _survies_alignees(pensionnes, poids_cas, annee)
    effectif = effectif_de_l_annee(population)
    for pensionne in pensionnes:
        part = poids_cas.get(pensionne.code, 0.0)
        if part <= 0.0:
            continue
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            versements = pensionne.volet(decalage).a_part.get(annee)
            if not versements or annee > pensionne.depart_liberal(decalage):
                continue
            poids = (part * _effectif_cotisant(
                effectif, annee - pensionne.generation - decalage, annee)
                * alignees.get((pensionne.code, pensionne.generation, decalage), 1.0))
            if poids <= 0.0:
                continue
            for caisse, verse, au_dela in versements:
                recu, plus = masses.get(caisse, (0.0, 0.0))
                masses[caisse] = (recu + poids * verse, plus + poids * au_dela)
    return masses


def _masses_pilier(pensionnes: list[Pensionne], population: Population | CohortesServies,
                   annee: int, poids_cotisants: dict[str, float],
                   poids_retraites: dict[str, float]) -> dict[str, float]:
    """Ce que le pilier capitalisé de TOUS les cotisants encaisse, prélève,
    détient et sert une année donnée, en euros courants.

    Bâti comme :func:`_masses_cotisations`, sur la même grille et les mêmes
    effectifs de classe d'âge, à une différence près : les cinq cohortes
    qu'une génération de la grille représente partagent l'ANNÉE CIVILE de son
    pilier, et non son âge. Une cotisation dépend de l'âge, et la cohorte
    voisine verse en ``t`` ce que la grille versait en ``t − 1`` ; un pilier
    dépend de dates — la bascule, les paliers de frais —, et la cohorte née
    deux ans plus tôt n'a pas deux ans d'encours de plus en 2026, elle en a
    zéro comme tout le monde. Chaque cohorte accumule donc au calendrier de la
    grille jusqu'à sa propre liquidation (:meth:`Pensionne.depart_liberal`),
    et touche ensuite la rente. Les flux d'accumulation pèsent les cotisants
    de chaque caisse, les rentes pèsent ses retraités, comme les pensions ; la
    rente est nominale et constante, comme le pilier la sert. L'encours, lui,
    est celui du 31 décembre, et pèse les cotisants de ce jour-là. ``revenus``
    sont ceux de tous les cotisants de l'année, pilier ou non : ce que le pilier
    en prélève dit combien de caisses sont entrées au compte.
    """
    masses = {cle: 0.0 for cle in ("revenus", "versements", "frais_versement",
                                   "frais_gestion", "encours", "rentes_brutes", "rentes")}
    # Les survivants que la grille répartit, à chacun de ses deux poids.
    cotisants = _survies_alignees(pensionnes, poids_cotisants, annee)
    retraites = _survies_alignees(pensionnes, poids_retraites, annee)
    effectif = effectif_de_l_annee(population)
    for pensionne in pensionnes:
        part_cotisants = poids_cotisants.get(pensionne.code, 0.0)
        part_retraites = poids_retraites.get(pensionne.code, 0.0)
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            age = annee - pensionne.generation - decalage
            poids = effectif(age, annee)
            if poids <= 0.0:
                continue
            # Le pilier est celui de la proposition, et celui du volet de la
            # cohorte : il accumule jusqu'à SON départ, que l'âge légal de
            # 65 ans peut avoir reporté.
            volet = pensionne.volet(decalage)
            depart = pensionne.depart_liberal(decalage)
            flux = volet.pilier.get(annee)
            cle = (pensionne.code, pensionne.generation, decalage)
            part = part_cotisants * cotisants.get(cle, 1.0) if annee <= depart else 0.0
            vivants = part * _effectif_cotisant(effectif, age, annee)
            masses["revenus"] += vivants * volet.assiette.get(annee, 0.0)
            if flux is not None and part > 0.0:
                versement, frais_v, frais_g, encours = flux
                masses["versements"] += vivants * versement
                masses["frais_versement"] += vivants * frais_v
                masses["frais_gestion"] += vivants * frais_g
                masses["encours"] += (
                    part * _effectif_cotisant(population.effectif, age, annee) * encours)
            if annee > depart and part_retraites > 0.0:
                brute, nette = volet.rente_pilier
                vivants = part_retraites * poids * retraites.get(cle, 1.0)
                masses["rentes_brutes"] += vivants * brute
                masses["rentes"] += vivants * nette
    return masses


def _rapports_recettes(masses: dict[str, float], annee: int,
                       bascule: int) -> dict[str, float]:
    """Rapport de la recette de chaque système à celle du système actuel.

    Un pour tous, sauf pour le scénario 6. Ce n'est pas une approximation :
    voir ``CLES_RECETTES``. Zéro cotisation au dénominateur — les années
    d'avant la première carrière de la grille — rend un rapport de un, qui est
    la valeur neutre et non un résultat.

    AVANT LA BASCULE, le rapport vaut un PAR CONSTRUCTION, et il est écrit
    plutôt que calculé. La raison est un effet de bord de la grille : chaque
    génération y représente les cinq classes d'âge qui l'entourent, et la
    cohorte née deux ans plus tôt verse, l'année ``t``, ce que la génération de
    la grille verse en ``t + 2``. Deux ans avant la bascule, ce ``t + 2`` est
    déjà à 18 %, et la recette de 2025 baissait alors d'un dixième de point de
    PIB pour une réforme qui n'a pas encore eu lieu. Après la bascule, le même
    décalage joue en sens inverse et s'éteint en deux ans : c'est la marche que
    ``limites.md`` décrit déjà du côté des pensions, et elle est bornée.

    L'ENTRÉE DE L'AGIRC-ARRCO AU COMPTE, en 2030, joue de même, et rien ne l'en
    corrige : la recette que ce rapport donne descend de 2028 à 2031 au lieu de
    tomber d'un coup. La lecture retenue ne passe pas par lui : elle prend, sur
    les assiettes de l'année, ce que les cotisants des caisses encore à part
    versent au-delà du taux unique (``SoldeAnnuel.cotisations_au_dela_de``).
    """
    rapports = {scenario: 1.0 for scenario, _ in SCENARIOS}
    reference = masses[TAUX_REELS]
    if annee >= bascule and reference > 0.0:
        rapports["notionnel_liberal"] = masses["notionnel_liberal"] / reference
    return rapports


def taux_tva_requis(solde: "Solde", parametres: Parametres,
                    tva: AssietteTva) -> tuple[float, int]:
    """Le taux unique de TVA qui couvrirait juste chaque année — un INDICATEUR.

    C'est la règle qui a fixé le taux jusqu'au 24 septembre 2026 : le taux qui
    couvre chaque année projetée, à compter de la bascule, le déficit du régime
    de la proposition garantie comprise, sans emprunter — celui de l'année la
    plus exigeante, rendue avec lui. Le taux a été FIXÉ à 20 % ce jour-là, puis
    la TVA retirée de la proposition : elle n'est plus qu'une variante
    (``Parametres.taux_tva_liberal`` positif), dont celui-ci dit la marge sous
    les hypothèses du moment. Un point de taux rapporte au régime la part de PIB
    de l'assiette de la TVA, tant que la TVA couvre déjà la garantie : le taux
    requis de chaque année s'en déduit, sans recalculer le coût. Rend
    ``(0.0, 0)`` quand la TVA n'est pas réformée.
    """
    taux = parametres.taux_tva_liberal
    part = tva.part_pib()
    lignes = [ligne for ligne in solde.projetees()
              if ligne.annee >= parametres.annee_bascule]
    if taux <= 0.0 or part <= 0.0 or not lignes:
        return (0.0, 0)
    exigeante = max(lignes, key=lambda ligne: taux - ligne.solde("notionnel_liberal") / part)
    return (taux - exigeante.solde("notionnel_liberal") / part, exigeante.annee)


def _facteur_assiette(masses: dict[str, float], annee: int, bascule: int) -> float:
    """De combien l'âge légal de la proposition élargit l'assiette, en ``annee``.

    Le rapport des revenus d'activité de la grille sous les âges de la
    proposition à ceux du droit en vigueur. Un avant la bascule, par
    construction et pour la raison que donne :func:`_rapports_recettes` : les
    cohortes voisines d'une génération de la grille y verraient déjà des
    années de travail que le report n'a pas encore imposées.
    """
    reference = masses.get(ASSIETTE_ACTUELLE, 0.0)
    if annee < bascule or reference <= 0.0:
        return 1.0
    return masses.get(ASSIETTE_LIBERALE, 0.0) / reference


def _tetes_par_poids(pensionnes, population: Population | CohortesServies) -> Callable[[int], dict[str, float]]:
    """Fonction qui rend les têtes que la pyramide donne à chaque cas type pour
    un poids d'un, une année donnée : l'effectif de chacune de ses cohortes
    déjà parties, comme :func:`_masses` les compte. L'alignement des survies,
    qui dépend des poids, n'y entre pas : il ne fait que répartir entre les cas
    types d'une cohorte les survivants de la pyramide.

    C'est ce qui divise sa caisse (:func:`~retraite_notionnelle.castypes.poids_effectifs`) :
    le militaire, radié à 48 ans, compte quatorze cohortes de plus que les
    civils, et la part de sa caisse dans le stock lui faisait compter d'autant
    plus de retraités qu'elle n'en a (action 138, étape 3). Les cas types du
    coût des avantages se comptent de même : il suffit que chaque couple dise
    son code, sa génération et l'année où part chaque cohorte.

    Au-delà de la dernière année que la pyramide projette, celles de cette
    année-là : l'engagement acquis et les facteurs de la dépense demandent
    leurs poids jusqu'à l'horizon, et les effectifs des caisses, que le COR ne
    projette pas plus loin, y sont reconduits."""
    memoire: dict[int, dict[str, float]] = {}

    def tetes(annee: int) -> dict[str, float]:
        annee = min(annee, population.derniere_annee)
        if annee not in memoire:
            termes: dict[str, list[float]] = {}
            for pensionne in pensionnes:
                cohortes = termes.setdefault(pensionne.code, [])
                # Ceux du coût des avantages ne disent que l'année de chaque
                # départ : ils comptent l'année entière, comme la grille.
                mois = getattr(pensionne, "mois_de_depart", lambda decalage: None)
                for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
                    partie = (pensionne.part_partie(decalage, annee) if getattr(pensionne, "choix", ())
                              else _partie(annee, pensionne.liquidation(decalage), mois(decalage)))
                    if partie > 0.0:
                        cohortes.append(population.effectif(
                            annee - pensionne.generation - decalage, annee) * partie)
            memoire[annee] = {code: somme_ordonnee(cohortes)
                              for code, cohortes in termes.items()}
        return memoire[annee]

    return tetes


def _ponderation(simulateur: SimulateurDeDonnees, mode: str,
                 cas_types: tuple[CasType, ...],
                 cote: str = COTE_RETRAITES,
                 tetes: Callable[[int], dict[str, float]] | None = None
                 ) -> Callable[[int], dict[str, float]]:
    """Fonction qui rend le poids de chaque cas type une année donnée.

    ``cote`` dit quel effectif pèse : les RETRAITÉS de la caisse, pour une
    masse de pensions, ou ses COTISANTS, pour une masse de cotisations. Les
    deux ne disent pas la même chose, et l'écart est le plus grand là où le
    rapport de recettes mord : la SNCF a 108 000 cotisants et 158 000 retraités
    en 2024, et n'a plus aucun cotisant en 2070.

    Les retraités se pèsent avec ``tetes``, les têtes de chaque cas type pour
    un poids d'un (:func:`_tetes_par_poids`), qui divisent leurs caisses : sans
    elles, un cas type qui part tôt compterait plus de retraités que sa caisse
    n'en a (action 138, étape 3). Les cotisants s'en passent, et le biais de
    ceux de moins de cinquante ans, que la pyramide ne compte pas, reste au
    propriétaire (``AGE_MINIMAL_DES_COTISANTS``).

    Les poids d'effectifs varient d'une année à l'autre — la France de 1960
    comptait plus d'exploitants agricoles que de fonctionnaires —, et chaque
    série a sa fenêtre : 2004-2024 pour les retraités de la DREES, 2010-2070
    pour les cotisants du COR. Hors d'elle, la répartition du bord est
    reconduite, et la série le dit en tombant au niveau ``estimee``.
    """
    if mode not in PONDERATIONS:
        raise ValueError(f"pondération inconnue : {mode!r} (attendu : {PONDERATIONS})")
    if cote not in COTES:
        raise ValueError(f"côté inconnu : {cote!r} (attendu : {COTES})")
    if mode == "egale":
        fixes = poids_egaux(cas_types)
        return lambda annee: fixes
    if (tetes is None) != (cote == COTE_COTISANTS):
        raise ValueError("les retraités se pèsent avec les têtes de leurs cas types, "
                         "les cotisants sans elles")
    effectifs = simulateur.cotisants if cote == COTE_COTISANTS else simulateur.effectifs
    memoire: dict[int, dict[str, float]] = {}

    def poids(annee: int) -> dict[str, float]:
        if annee not in memoire:
            memoire[annee] = poids_effectifs(effectifs, annee, cas_types,
                                             None if tetes is None else tetes(annee))
        return memoire[annee]

    return poids


#: L'écart à sa cible sous lequel un groupe est calé, et le nombre de passes
#: au bout duquel on renonce (:func:`_caler`). Un groupe qui n'a que ses propres
#: cas types l'est dès la première ; LURA et les complémentaires se partagent
#: ceux du privé, et c'est leur partage qui en demande cent à deux cents.
TOLERANCE_CALAGE = 1e-9
PASSES_CALAGE = 1000
#: D'où chercher les années du COR : il publie ses groupes depuis 2025.
PREMIERE_ANNEE_CALAGE = 2000


def _annees_du_cor(decomposition: DecompositionDepense) -> tuple[int, int] | None:
    """La première et la dernière année où le COR publie la dépense de ses six
    groupes ; ``None`` sans année où il les publie tous."""
    publiees = [annee for annee in range(PREMIERE_ANNEE_CALAGE, HORIZON + 1)
                if all(decomposition.valeur("depense_part_pib", groupe, annee) is not None
                       for groupe in GROUPES_DU_MODELE)]
    return (publiees[0], publiees[-1]) if publiees else None


def _caler(masses: dict[str, dict[str, float]], cibles: dict[str, float],
           depart: dict[str, float]) -> dict[str, float]:
    """Le coefficient de chaque cas type, tel que les masses se répartissent
    entre les groupes comme ``cibles``.

    ``masses`` donne ce que chaque cas type sert à chaque groupe ; ``depart``,
    les coefficients d'où partir, un sans rien. Chaque passe multiplie celui
    d'un cas type par la moyenne des corrections de ses groupes, pondérée par
    ce qu'il y touche : elle ne sépare pas ce que les groupes réunissent, qui
    garde donc le partage du départ. Un groupe que la grille ne sert pas, comme
    dans une grille réduite, reste de côté : sa dépense ne se répartit pas sur
    les autres.
    """
    servis = [groupe for groupe in cibles
              if cibles[groupe] > 0.0
              and any(groupes[groupe] > 0.0 for groupes in masses.values())]
    # Chaque cas type ne sert qu'une partie des groupes. On écarte les
    # zéros une fois, avant les passes, en gardant les deux ordres d'addition :
    # celui des cas types pour les masses, celui des cibles pour les corrections.
    lignes = []
    for groupes in masses.values():
        ligne = [(i, groupes[g]) for i, g in enumerate(servis) if groupes[g] != 0.0]
        lignes.append((ligne, somme_ordonnee(masse for _, masse in ligne)))
    coefficients = [depart.get(code, 1.0) for code in masses]
    total_cible = somme_ordonnee(cibles[g] for g in servis)
    parts = [cibles[g] / total_cible for g in servis]
    for _ in range(PASSES_CALAGE):
        par_groupe = [0.0] * len(servis)
        for coefficient, (ligne, _) in zip(coefficients, lignes):
            for i, masse in ligne:
                par_groupe[i] += coefficient * masse
        total = somme_ordonnee(par_groupe)
        corrections = [part / (masse / total) for part, masse in zip(parts, par_groupe)]
        if all(abs(correction - 1.0) < TOLERANCE_CALAGE for correction in corrections):
            break
        for rang, (ligne, montant) in enumerate(lignes):
            if montant > 0.0:
                corrige = 0.0
                for i, masse in ligne:
                    corrige += masse * corrections[i]
                coefficients[rang] *= corrige / montant
    return dict(zip(masses, coefficients))


def _profils_figes(masses: dict[str, dict[str, float]]) -> list[list[str]]:
    """Les profils de chaque caisse où l'artisan n'a aucun droit, qui gardent
    entre eux leurs proportions (:func:`_direction_rci`). Les complémentaires,
    que les salariés touchent en second, ne sont jamais une caisse à part, même
    en 2013, où aucun artisan parti n'y a encore droit."""
    return [[code for code, groupes in masses.items() if groupes[groupe] > 0.0]
            for groupe, droits in masses["artisan"].items()
            if droits <= 0.0 and groupe != "complementaires"]


def _direction_rci(poids: dict[str, float], bruts: dict[str, float],
                   masses: dict[str, dict[str, float]]) -> dict[str, float]:
    """Déplacer une unité de poids vers l'artisan au moindre changement
    relatif des autres carrières (distance du chi-deux).

    On garde la somme des poids et les parts de dépense des groupes, dans la
    même matrice que le premier calage. Pour un groupe de part p, la ligne à
    conserver est sa masse moins p fois la masse totale. La dernière équation
    est la somme opposée des autres.

    UNE CAISSE OÙ L'ARTISAN N'A AUCUN DROIT GARDE SES PROFILS dans les mêmes
    proportions (:func:`_profils_figes`) : le nombre des anciens indépendants n'apprend rien sur le
    partage entre policiers et administratifs, ni entre la SNCF et les
    industries électriques. Jusqu'au 31 décembre 2026, on tenait à la place
    le nombre de retraités et celui des bénéficiaires de la Cnav. L'artisan
    part tard : il fallait, pour garder ces deux nombres, gonfler les
    carrières qui partent tôt, et les policiers doublaient en 2070.

    En coordonnées relatives aux poids, projeter l'indicatrice de l'artisan
    perpendiculairement aux lignes à conserver (Gram-Schmidt pondéré).
    """
    codes = [c for c in poids if poids[c] > 0 and c in masses]
    if "artisan" not in codes:
        raise ValueError("Grille sans pension d’artisan pour le calage du RCI")
    parts = [poids[c] for c in codes]

    def produit(u, v):
        return somme_ordonnee(p * x * y for p, x, y in zip(parts, u, v))

    un = [1.] * len(codes)
    lignes = [un]
    totaux = [somme_ordonnee(masses[c].values()) / bruts[c] for c in codes]
    total = produit(totaux, un)
    for groupe in list(masses["artisan"])[:-1]:
        ligne = [masses[c][groupe] / bruts[c] for c in codes]
        fraction = produit(ligne, un) / total
        lignes.append([x - fraction * t for x, t in zip(ligne, totaux)])
    for membres in _profils_figes(masses):
        lignes.extend(calage_cohortes.proportions(
            parts, [codes.index(c) for c in membres if c in codes]))

    base = []

    def residu(ligne):
        for axe in base:
            projection = produit(ligne, axe)
            ligne = [x - projection * y for x, y in zip(ligne, axe)]
        return ligne

    for ligne in lignes:
        axe = residu(ligne)
        norme = math.sqrt(produit(axe, axe))
        if norme > 1e-12 * math.sqrt(produit(ligne, ligne)):
            base.append([x / norme for x in axe])
    direction = residu([float(c == "artisan") for c in codes])
    diviseur = poids["artisan"] * direction[codes.index("artisan")]
    if diviseur <= 1e-12:
        raise ValueError("Grille sans degré de liberté pour les bénéficiaires du RCI")
    return {c: poids[c] * x / diviseur for c, x in zip(codes, direction)}


def _caler_rci(poids: dict[str, float], direction: dict[str, float], cible: float,
               generations: dict[int, list[Pensionne]], population: Population | CohortesServies,
               annee: int, revalorisation: RevalorisationServie, *,
               prorata: bool = False) -> dict[str, float]:
    """Compter une fois les droits du RCI par cohorte, après les fusions.

    L'artisan est seul à les servir sur cette grille. Pour chaque déplacement
    x de son poids, la survie alignée de la cohorte est sa survie propre fois
    (parts + x × variation des parts) / (survivants + x × variation des
    survivants). Ce sont les deux sommes de :func:`_survies_alignees`,
    linéaires en x. Les préparer une seule fois évite de refaire les masses
    et les survies de la grille entière à chaque itération.
    """
    cohortes = []
    for generation, couples in generations.items():
        artisan = next((p for p in couples if p.code == "artisan"), None)
        if artisan is None:
            continue
        central = any(revalorisation.regime_de_tete(r) == "rci" for r in artisan.parts_regimes)
        if not central and not (prorata and artisan.liquidations):
            continue
        parts = [poids.get(p.code, 0.0) for p in couples]
        variations = [direction.get(p.code, 0.0) for p in couples]
        total, variation = somme_ordonnee(parts), somme_ordonnee(variations)
        for dec in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            droits = artisan.droits(dec) if prorata else None
            if prorata and artisan.choix and (options := artisan.options(dec)):
                fraction = somme_ordonnee(
                    o.part * max((_partie(annee, d.annee, d.mois) for d in o.droits
                                  if revalorisation.regime_de_tete(d.regime) == "rci"), default=0.0)
                    for o in options)
            elif droits is not None:
                fraction = max((_partie(annee, d.annee, d.mois if artisan.mois else None)
                                for d in droits if revalorisation.regime_de_tete(d.regime) == "rci"),
                               default=0.0)
            elif central:
                fraction = _partie(annee, artisan.liquidation(dec), artisan.mois_de_depart(dec))
            else:
                continue
            if fraction <= 0.0:
                continue
            n = population.effectif(annee - generation - dec, annee) * fraction
            survies = [p.survie(dec, annee) for p in couples]
            vivants = somme_ordonnee(w * s for w, s in zip(parts, survies))
            delta = somme_ordonnee(d * s for d, s in zip(variations, survies))
            cohortes.append((n * artisan.survie(dec, annee), total, variation, vivants, delta))

    x = 0.0
    for _ in range(10):
        servis = somme_ordonnee(n * (p + x * dp) / (v + x * dv)
                                 for n, p, dp, v, dv in cohortes)
        if servis <= 0.0:
            raise ValueError(f"{annee} : la grille ne sert aucun bénéficiaire du RCI")
        if abs((poids["artisan"] + x) * servis - cible) < 0.001:
            return {c: p + x * direction.get(c, 0.0) for c, p in poids.items()}
        x = cible / servis - poids["artisan"]
        if any(p + x * direction.get(c, 0.0) < 0 for c, p in poids.items()):
            raise ValueError(f"{annee} : la cible du RCI rend un poids négatif")
    raise ValueError(f"{annee} : le calage des bénéficiaires du RCI ne converge pas")


def _poids_servis(pensionnes, population, annee, revalorisation, initial, premier,
                  cible_rci, groupes, cibles, figes):
    """Préparer une fois les effectifs et montants avant pondération."""
    calage = calage_cohortes
    indices = {code: i for i, code in enumerate(initial)}
    groupe = {regime: calage.GROUPES + i for i, membres in enumerate(groupes.values())
              for regime in membres}
    cohortes = {}
    for p in pensionnes:
        j = indices[p.code]
        for dec in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            g = p.generation + dec
            if g not in cohortes:
                cohortes[g] = calage.Cohorte([], [])
            cohortes[g].survies.append((j, p.survie(dec, annee)))
    for g, code, regime, n, montant in _servies_par_cohorte(
            pensionnes, population, annee, dict.fromkeys(indices, 1.0), revalorisation, {},
            prorata=True):
        droits = cohortes[g].droits
        j = indices[code]
        if regime in groupe:
            droits.append((groupe[regime], j, montant))
        if regime == "rci":
            droits.append((calage.RCI, j, n))

    try:
        corrections = calage.ajuster(
            [c for c in cohortes.values() if c.droits], list(initial.values()),
            [premier[code] for code in indices], cible_rci, [cibles[g] for g in groupes],
            [[indices[code] for code in membres] for membres in figes])
    except ValueError as exc:
        raise ValueError(f"{annee} : {exc}") from exc
    return dict(zip(indices, corrections))


def _poids_par_groupe(poids: Callable[[int], dict[str, float]],
                      pensionnes: list[Pensionne], population: Population | CohortesServies,
                      revalorisation: RevalorisationServie,
                      decomposition: DecompositionDepense,
                      depenses: DepensesRetraite,
                      effectifs: EffectifsRetraites | None = None,
                      *, prorata: bool = False,
                      ) -> Callable[[int], dict[str, float]]:
    """Les poids des cas types, réglés chaque année sur ce que chaque groupe de
    régimes coûte cette année-là (action 147, étape 8 ; action 197).

    POURQUOI. Un seul ancrage convertissait la masse du modèle en euros, et
    gardait donc la STRUCTURE de la grille : en 2025, LURA y faisait 49,5 % de
    la masse, quand le COR lui en donne 42,5 ; la fonction publique d'État
    10,0 contre 15,3 ; les régimes spéciaux 2,2 contre 4,5. Les groupes ne
    croissant pas au même rythme, la structure fausse fait la pente. Réglés sur
    la seule année 2025 jusqu'au 26 décembre 2026, les poids gardaient cette
    année-là pour toutes les autres : en 2070, l'État dépassait encore d'un
    cinquième ce que le COR lui projette.

    COMMENT. On règle les POIDS des cas types plutôt que la seule masse du
    système actuel : chaque système en hérite, et les rapports de masses
    comparent toujours les mêmes carrières. Le rapport de la page est ainsi
    celui de chaque groupe, pesé de ce que ce groupe coûte l'année même. Chaque
    cas type reçoit un coefficient par année (:func:`_caler`), tel que la masse
    de droits directs du scénario 1 se répartisse comme la dépense :

    * à partir de la première année où le COR publie ses six groupes, entre
      eux, comme il la projette (``depense_part_pib``) ;
    * avant elle, entre les groupes des comptes de la DREES
      (:data:`~.donnees.depenses.GROUPES_DES_COMPTES`), comme leurs prestations
      ont évolué jusqu'à la dernière année des comptes. Le niveau reste celui
      du COR, les deux sources ne rangeant pas les mêmes caisses ensemble ; on
      part de ses coefficients, si bien que ce que les comptes réunissent — la
      CNRACL et les régimes spéciaux — garde le partage qu'il leur donne.

    Sur la grille complète, à partir de 2013, on règle ensuite le nombre de
    bénéficiaires du RCI en conservant les parts de cette matrice, et les
    proportions entre les carrières d'une caisse où l'artisan n'a aucun
    droit (:func:`_direction_rci`). La
    jointure reste celle des dépenses seules, pour ne pas déplacer les
    années antérieures à la création du RCI. Pour le comparatif au mois
    de service, corriger aussi les écarts dus au réalignement des survies
    dans chaque génération. Le bilan en années entières garde sa matrice.

    Hors des deux publications, avant 1990 et après l'horizon du COR, les
    coefficients de l'année la plus proche, sur les poids de l'année.

    CE QUI EST CONVENU. La cible est la dépense de chaque groupe, réversion
    comprise : le rapport de juin 2026 ne publie pas les droits directs par
    groupe. Les parts de la dernière année des comptes sont celles que le COR
    donne à la première des siennes. Les poids de chaque année sont ramenés à
    la somme qu'ils avaient : le calage déplace les carrières, il ne crée pas
    de retraités. Celui du RCI en ôte un peu, de 0,4 % en 2025 à 1,1 % en
    2070 : l'artisan part plus tard que les salariés dont il prend la place.
    Sans année où le COR publie les six groupes, les poids sont rendus tels
    quels.
    """
    bornes = _annees_du_cor(decomposition)
    if bornes is None:
        return poids
    premiere_cor, derniere_cor = bornes
    derniers_comptes = min(depenses.derniere_annee, premiere_cor)
    des_comptes = {groupe: regimes for groupe, (_, regimes) in GROUPES_DES_COMPTES.items()}

    # La grille complète est la seule où l'artisan représente à lui seul
    # les titulaires du RCI. Les études sur des sous-grilles, notamment,
    # ne portent pas à elles seules l'effectif national de la caisse.
    generations = _par_generation(pensionnes) if effectifs is not None else {}

    @functools.cache
    def masses(annee: int, au_cor: bool) -> dict[str, dict[str, float]]:
        """Ce que chaque cas type sert à chaque groupe, à ses poids d'effectifs."""
        groupes = GROUPES_DU_MODELE if au_cor else des_comptes
        bruts = poids(annee)
        servies: dict[str, dict[str, float]] = {}
        for code, regime, _, masse in _servies_par_regime(
                pensionnes, population, annee, bruts, revalorisation,
                _survies_alignees(pensionnes, bruts, annee), prorata=prorata):
            par_regime = servies.setdefault(code, {})
            par_regime[regime] = par_regime.get(regime, 0.0) + masse
        return {code: {groupe: somme_ordonnee(par_regime.get(regime, 0.0)
                                              for regime in membres)
                       for groupe, membres in groupes.items()}
                for code, par_regime in servies.items()}

    def comptes(groupe: str, annee: int) -> float:
        """Les prestations d'un groupe des comptes, une année."""
        return somme_ordonnee(depenses.depense_systeme(code, annee)
                              for code in GROUPES_DES_COMPTES[groupe][0])

    @functools.cache
    def a_la_jointure() -> dict[str, float]:
        """Ce que chaque groupe des comptes pèse la première année du COR, sous
        ses coefficients ; sans ceux que la grille ne sert pas."""
        regles = coefficients(premiere_cor)
        servies = masses(premiere_cor, False)
        niveaux = {groupe: somme_ordonnee(regles[code] * groupes[groupe]
                                          for code, groupes in servies.items())
                   for groupe in des_comptes}
        return {groupe: niveau for groupe, niveau in niveaux.items() if niveau > 0.0}

    @functools.cache
    def coefficients(annee: int) -> dict[str, float]:
        """Le coefficient de chaque cas type, une année des deux publications."""
        if annee >= premiere_cor:
            return _caler(masses(annee, True),
                          {groupe: decomposition.valeur("depense_part_pib", groupe, annee)
                           for groupe in GROUPES_DU_MODELE}, {})
        return _caler(masses(annee, False),
                      {groupe: niveau * comptes(groupe, annee) / comptes(groupe, derniers_comptes)
                       for groupe, niveau in a_la_jointure().items()},
                      coefficients(premiere_cor))

    @functools.cache
    def cales(millesime: int) -> dict[str, float]:
        bruts = poids(millesime)
        if (millesime > derniere_cor and effectifs is not None
                and effectifs.beneficiaires_rci(derniere_cor) is not None):
            # L'engagement dépasse le COR. Reconduire les coefficients du
            # bord, y compris le RCI, sans inventer de cible après le bord.
            bord = cales(derniere_cor)
            regles = {c: bord[c] / p for c, p in poids(derniere_cor).items() if p > 0.0}
        else:
            regles = coefficients(min(max(millesime, depenses.premiere_annee_ventilee),
                                      derniere_cor))
        recales = {code: part * regles.get(code, 1.0) for code, part in bruts.items()}
        somme = somme_ordonnee(recales.values())
        echelle = somme_ordonnee(bruts.values()) / somme if somme > 0.0 else 1.0
        resultat = {code: part * echelle for code, part in recales.items()}
        cible = effectifs.beneficiaires_rci(millesime) if effectifs is not None else None
        if cible is not None and resultat.get("artisan", 0.0) > 0.0:
            matrice = masses(millesime, millesime >= premiere_cor)
            direction = _direction_rci(resultat, bruts, matrice)
            premier = _caler_rci(resultat, direction, cible, generations, population,
                                 millesime, revalorisation, prorata=prorata)
            if not prorata:
                return premier
            # Reprendre les parts du premier réglage, avant le déplacement
            # vers l'artisan, avec les mêmes regroupements de caisses.
            groupes = GROUPES_DU_MODELE if millesime >= premiere_cor else des_comptes
            cibles = {g: somme_ordonnee(resultat[c] * ligne[g] / bruts[c]
                                        for c, ligne in matrice.items()) for g in groupes}
            return _poids_servis(pensionnes, population, millesime, revalorisation,
                                 resultat, premier, cible, groupes, cibles,
                                 _profils_figes(matrice))
        return resultat

    return cales


def _rapports(masses: dict[str, float], garantie: GarantieProjetee,
              base_constants: float, part_derives: float) -> dict[str, float]:
    """Le rapport de chaque masse à celle du système actuel, composante comprise.

    Les six systèmes viennent de la grille. La composante vient de la
    distribution, et son rapport est celui qui redonne son coût une fois
    appliqué à la base par ``masse_du_scenario`` — qui ne multiplie que les
    droits directs, la garantie n'ajoutant aucune réversion.
    """
    rapports = {scenario: masses[scenario] / masses["actuel"] for scenario, _ in SCENARIOS}
    directe = base_constants * (1.0 - part_derives)
    rapports[COMPOSANTE_GARANTIE] = (
        garantie.cout_constants / directe if directe > 0.0 else 0.0
    )
    return rapports


def _esperance_restante(courbe: Sequence[float], age: float) -> float:
    """Ce qu'il reste à vivre à ``age``, sur une courbe de survie tenue
    d'année en année depuis 65 ans, prise linéaire entre deux anniversaires.
    En deçà de 65 ans, les années qui manquent s'ajoutent à l'espérance à 65
    ans : la courbe ne dit rien avant, et la mortalité y est faible."""
    if age < 65.0:
        return _esperance_restante(courbe, 65.0) + (65.0 - age)
    rang = int(age - 65.0)
    fraction = age - 65.0 - rang

    def survie(k: int) -> float:
        return courbe[k] if k < len(courbe) else 0.0

    depart = survie(rang) * (1.0 - fraction) + survie(rang + 1) * fraction
    if depart <= 1e-12:
        return 0.0
    aire = 0.5 * (depart + survie(rang + 1)) * (1.0 - fraction)
    for k in range(rang + 1, len(courbe)):
        aire += 0.5 * (survie(k) + survie(k + 1))
    return aire / depart


def _deces_en_couple(couple, courbes: dict[str, Sequence[float]], part_femmes: float,
                     ecart_age: float) -> tuple[float, float]:
    """La part des décès de bénéficiaires qui surviennent en couple, et ce que
    le conjoint survivant vit ensuite, en moyenne sur ces décès.

    Le recensement dit, âge par âge et par sexe, qui vit en couple ; les
    courbes de survie des bénéficiaires disent à quel âge ils meurent. Le
    conjoint est de l'autre sexe, plus jeune de ``ecart_age`` quand c'est le
    mari qui meurt, plus âgé d'autant sinon, et il vit selon la courbe de son
    sexe — celle des bénéficiaires, qu'il le soit ou non.
    """
    en_couple = 0.0
    tous = 0.0
    veuvage = 0.0
    for sexe, poids in (("F", part_femmes), ("H", 1.0 - part_femmes)):
        courbe = courbes[sexe]
        autre = courbes["H" if sexe == "F" else "F"]
        ecart = ecart_age if sexe == "F" else -ecart_age
        for k in range(len(courbe)):
            deces = courbe[k] - (courbe[k + 1] if k + 1 < len(courbe) else 0.0)
            if deces <= 0.0:
                continue
            age = 65.0 + k + 0.5
            part = couple.part(age, sexe)
            tous += poids * deces
            en_couple += poids * deces * part
            veuvage += poids * deces * part * _esperance_restante(autre, age + ecart)
    if en_couple <= 0.0:
        return 0.0, 0.0
    return en_couple / tous, veuvage / en_couple


def _recouvrement(creance: float, patrimoines: Sequence[float], parametres,
                  deces_en_couple: float, facteur_report: float,
                  part_donateurs: float, donation: float) -> tuple[float, float]:
    """Ce qu'une créance rend, en moyenne sur une population de patrimoines :
    au décès, et au décès du conjoint survivant, en part de la créance.

    Les trois règles de la reprise, dans l'ordre où la succession les
    rencontre (``Parametres`` porte les sources et les hypothèses) :

    - l'ASSURANCE-VIE est hors succession, et la règle n'en reprend que les
      primes de la fenêtre : ce qui reste est saisissable ;
    - les DONATIONS de la fenêtre sont réintégrées chez les ménages donateurs,
      comme un actif de plus, pris tout de suite ;
    - au décès d'un bénéficiaire EN COUPLE, la créance est prise sur ce qui
      n'est pas le logement ; ce qui en reste attend le survivant, grossi de
      ``facteur_report``, et n'est pris que sur le logement, que seul un
      propriétaire a. Qui meurt seul rend tout de suite, sur tout.

    Le second nombre est en euros de l'année où il est rendu, intérêts
    compris : c'est lui que la trajectoire décale.
    """
    if creance <= 0.0 or not patrimoines:
        return 1.0, 0.0
    part_av = parametres.part_assurance_vie_patrimoine
    echappe = part_av * (1.0 - parametres.part_assurance_vie_reprise
                         if parametres.reprise_assurance_vie else 1.0)
    report = parametres.reprise_report_logement
    logement = parametres.part_logement_proprietaires
    proprietaire = parametres.patrimoine_minimal_proprietaire
    ajout = 0.0
    if parametres.reprise_donations:
        ajout = (donation * parametres.part_donations_fenetre
                 * parametres.part_donations_connues)
    else:
        part_donateurs = 0.0
    immediat = 0.0
    differe = 0.0
    for patrimoine in patrimoines:
        saisissable = patrimoine * (1.0 - echappe)
        part_logement = logement if patrimoine >= proprietaire else 0.0
        for poids, actif, dont_logement in (
                (1.0 - part_donateurs, saisissable, part_logement * saisissable),
                (part_donateurs, saisissable + ajout, part_logement * saisissable)):
            if poids <= 0.0:
                continue
            seul = min(creance, actif)
            if report:
                premier = min(creance, actif - dont_logement)
                second = min((creance - premier) * facteur_report, dont_logement)
            else:
                premier, second = seul, 0.0
            immediat += poids * ((1.0 - deces_en_couple) * seul + deces_en_couple * premier)
            differe += poids * deces_en_couple * second
    nombre = len(patrimoines)
    return immediat / nombre / creance, differe / nombre / creance


def _garder_les_reversions(lignes: list[AvenirAnnuel], simulateur: SimulateurDeDonnees) -> None:
    """La part de la réversion que le scénario 6 sert, année par année.

    Le programme garde les réversions servies à la bascule jusqu'à leur
    extinction (décision 16, 7 novembre 2026). Le stock vaut la réversion du
    droit actuel de l'année qui précède la bascule, en euros constants : il
    suit les prix, et ses bénéficiaires meurent
    (:class:`~.reversion_gardee.StockDeReversion`). Rapporté à la réversion du
    droit actuel de chaque année, il en est la part que le scénario 6 sert,
    sans jamais la dépasser. Avant la bascule, il la sert entière : tous ceux
    qui la touchent ont perdu leur conjoint avant elle. Sans année publiée
    avant la bascule, il n'y a pas de stock à mesurer, et rien n'est gardé.
    """
    bascule = simulateur.parametres.annee_bascule
    avant = [ligne for ligne in lignes if ligne.annee < bascule]
    reference = avant[-1].base * avant[-1].part_derives if avant else 0.0
    stock = StockDeReversion(simulateur.parametres.racine_donnees,
                             simulateur.mortalite, bascule)
    for ligne in lignes:
        if ligne.annee < bascule:
            ligne.part_reversion_gardee = 1.0
            continue
        reversion = ligne.base * ligne.part_derives
        ligne.part_reversion_gardee = (
            min(1.0, reference * stock.survie(ligne.annee) / reversion)
            if reversion > 0.0 else 0.0)


def _reprises_successions(lignes: list[AvenirAnnuel], simulateur: SimulateurDeDonnees,
                          garantie: GarantieDistribution) -> None:
    """Les avances de la garantie, leur intérêt, et ce que les successions rendent.

    LA GARANTIE EST UNE AVANCE. Le programme la reprend sur la succession dès
    le premier euro, avec intérêts, dans la limite de ce que la succession
    contient (action 47 de la feuille de route). Chaque euro versé à compter
    de la bascule devient donc une créance, qui court jusqu'au décès du
    bénéficiaire, et le coût net pour l'impôt est le versé moins ce que les
    successions rendent.

    LE TAUX EST LU, PAS CHOISI, comme celui de la dette : le forward à un an
    de la courbe des taux sans risque, déflaté par l'indice des prix de la
    projection — les avances sont tenues en euros constants, et un intérêt
    nominal sur une créance indexée compterait l'inflation deux fois.

    LES AVANCES SONT SUIVIES PAR ÂGE, PAS PAR TÊTE. La grille ne connaît pas
    chaque bénéficiaire ; elle connaît la population des bénéficiaires, et la
    table de mortalité dit comment elle se renouvelle. La population est
    supposée stationnaire sur la courbe de survie à 65 ans de la génération
    de la bascule : à chaque âge, sa part est proportionnelle aux survivants,
    et sa part de décès à ce que la courbe perd d'un âge au suivant. Un
    bénéficiaire d'un âge donné porte les compléments moyens des années
    écoulées depuis la bascule, au plus autant que son âge lui en laisse,
    capitalisés au taux réel. Les décès d'une année LIBÈRENT ces avances ; la
    succession en rend la part ``part_reprise_garantie``, et le reste est
    abandonné — c'est cette part-là que l'impôt finance pour de bon.

    LA COUVERTURE EST CALCULÉE, sauf réglage. Ce qu'une succession couvre de
    l'avance dépend du patrimoine des bénéficiaires, et le patrimoine des
    retraités selon leur PENSION n'est publié nulle part ; ce qui l'est, chez
    le COR sur l'enquête Patrimoine 2018, est le patrimoine des ménages
    retraités selon leur REVENU DISPONIBLE : le quart le plus modeste, et
    l'ensemble (``donnees/patrimoine.py``). La convention est celle-ci, et
    elle est écrite pour être discutée : chaque tranche de pension de
    l'enquête qui tombe sous le plancher reçoit une avance à la mort — son
    complément annuel capitalisé au taux réel moyen sur la durée moyenne d'une
    avance —, et la part que la succession en couvre est celle du quart le
    plus modeste pour les pensions du premier quart des retraités, celle de
    l'ensemble des retraités à partir de la médiane, et le mélange linéaire
    entre les deux ; la couverture retenue est la moyenne de ces parts, pesée
    par les avances. Une part réglée (``part_reprise_garantie``) remplace ce
    calcul.

    LA MORTALITÉ EST CELLE DES BÉNÉFICIAIRES, pas celle de tous : le vingtile
    de niveau de vie où leur pension moyenne les place, par la convention
    qui rattache déjà un cas type à un vingtile (``population_niveau_de_vie``
    du module de mortalité, docs/methodologie.md §5). Les avances sont plus
    courtes, et les décès les libèrent plus tôt. ET CE SONT SURTOUT DES
    FEMMES : leurs pensions sont plus basses, et l'enquête les distribue à
    part. La part des femmes parmi les bénéficiaires est celle des femmes
    sous le plancher, pesée par la part des femmes dans la population que
    l'enquête décrit — 52,8 %, que son classeur de caractéristiques PUBLIE
    (``donnees.caracteristiques``) et que le dépôt ajustait jusqu'au
    21 septembre 2026 sur les trois colonnes de la distribution —, et les deux
    courbes de survie sont mélangées dans cette proportion, au lieu de
    moitié-moitié. Les femmes vivant plus longtemps,
    les avances s'allongent d'autant. Ce poids venait des courbes de survie
    jusqu'au 21 septembre 2026, qui en tiraient 56,0 % en population
    stationnaire : un chiffre sur les 65 ans et plus, appliqué aux
    distributions de TOUS les retraités, et qui ne recomposait donc pas la
    colonne dont le coût est tiré.

    DEUX AVANCES SUR UNE SUCCESSION. Le patrimoine du fichier est celui d'un
    MÉNAGE, et une avance est celle d'une PERSONNE : confronter l'une à
    l'autre supposait que chaque bénéficiaire laisse seul sa succession. Or
    la règle reporte la reprise au décès du conjoint survivant, et deux
    bénéficiaires qui vivent ensemble laissent DEUX avances sur UNE
    succession — presque toujours celle de la femme, qui survit. Le modèle
    calcule donc le nombre moyen d'avances par succession : la part des
    bénéficiaires de chaque sexe qui vit en couple (INSEE, recensement 2021,
    ``donnees/vie_en_couple.py``, moyennée sur les années vécues après 65 ans),
    multipliée par la probabilité que le conjoint soit lui aussi sous le
    plancher — celle de l'autre sexe, les pensions du couple étant supposées
    INDÉPENDANTES. Elles ne le sont pas, et la corrélation des revenus dans un
    couple rendrait ce nombre plus grand. C'est l'avance MULTIPLIÉE par ce
    nombre qui est confrontée au patrimoine, et la couverture qui en résulte
    s'applique à toutes.

    CE QUI EST FIGÉ. Le complément moyen tient lieu de chacun, et rien n'est
    repris avant le décès — ni au premier décès d'un couple, ni sur une
    donation : la règle les prévoit, le modèle ne les distingue pas. « Vivre
    en couple » est une cohabitation au sens du recensement, or deux concubins
    ne se succèdent pas l'un à l'autre. Et une veuve n'hérite pas toujours de
    tout : le patrimoine que sa succession porte est celui du ménage tel que
    l'enquête le mesure, ni plus ni moins. Les lignes d'avant la bascule
    restent à zéro.
    """
    parametres = simulateur.parametres
    bascule = parametres.annee_bascule
    annee_euros = parametres.annee_euros_constants
    macro = simulateur.macro
    mortalite = simulateur.mortalite
    projetees = [ligne for ligne in lignes if ligne.annee >= bascule and ligne.garantie is not None]
    if not projetees:
        return

    # 1. Le taux réel de chaque année : le forward à un an, déflaté.
    taux_reels: dict[int, float] = {}
    for ligne in projetees:
        annee = ligne.annee
        nominal = simulateur.courbe_taux.placement(annee - 1, 1).taux
        inflation = (macro.coefficient_prix(annee - 1, annee_euros)
                     / macro.coefficient_prix(annee, annee_euros) - 1.0)
        taux_reels[annee] = (1.0 + nominal) / (1.0 + inflation) - 1.0
    taux_moyen = somme_ordonnee(taux_reels.values()) / len(taux_reels)

    # 2. Les bénéficiaires, tranche par tranche, à l'année de l'enquête : leur
    # poids, leur complément annuel en euros constants, leur pension dans les
    # euros de l'enquête, et leur rang parmi les retraités.
    calage = garantie
    distribution = calage.distribution
    millesime = distribution.millesime
    ligne_enquete = next((ligne for ligne in lignes if ligne.annee == millesime), None)
    deplacement = (
        ligne_enquete.garantie.facteur
        if ligne_enquete is not None and ligne_enquete.garantie is not None
        and ligne_enquete.garantie.facteur > 0.0 else 1.0
    )
    # LES BÉNÉFICIAIRES SONT CEUX QUE LA GARANTIE SERT, et il y en a quatre
    # sortes : deux sexes, deux planchers. Chacun a son facteur de déplacement
    # — les pensions des femmes tombent plus — et son plancher — 800 € à deux,
    # 1 050 € seul, dans la proportion que le recensement mesure. Les décrire
    # ici sous un seul facteur et un seul plancher ferait dire au suivi des
    # avances autre chose que ce que la dépense dit, sur la même population.
    poids_femmes = calage.part_femmes
    facteur_f, facteur_h = calage.facteurs_des_sexes(deplacement)
    # Les mêmes retraités que le calage : les résidents en France, si la
    # distribution qui le porte ne garde qu'eux.
    par_sexe = {
        sexe: DistributionPensions(parametres.racine_donnees, sexe=sexe,
                                   residence=getattr(distribution, "residence", "tous"))
        for sexe in ("F", "H")
    }
    majore = (calage.plancher_majore if calage.plancher_majore is not None
              else calage.plancher_mensuel)
    cas: list[tuple[str, float, float, float]] = []
    for sexe, poids, facteur_sexe in (("F", poids_femmes, facteur_f),
                                      ("H", 1.0 - poids_femmes, facteur_h)):
        seule = 0.0 if calage.part_seule is None else calage.part_seule[sexe]
        for plancher, poids_plancher in ((calage.plancher_mensuel, 1.0 - seule),
                                         (majore, seule)):
            if poids * poids_plancher > 0.0:
                cas.append((sexe, poids * poids_plancher, facteur_sexe, plancher))

    # Ce que le barème sert de chaque tranche de chaque sorte, demandé au
    # portage d'un seul lot (``pont.garantie``).
    servies = iter(pont.garantie([
        ("manque_moyen", tranche.borne_inferieure * facteur_sexe,
         (None if tranche.borne_superieure is None
          else tranche.borne_superieure * facteur_sexe),
         plancher, calage.part_retrait_entier, calage.taux_retrait)
        for sexe, _, facteur_sexe, plancher in cas
        for tranche in par_sexe[sexe].tranches]))
    tranches: list[tuple[float, float, float, float]] = []
    for sexe, poids_cas, facteur_sexe, plancher in cas:
        for tranche in par_sexe[sexe].tranches:
            concernee, manque = next(servies)
            if concernee <= 0.0:
                continue
            milieu = (tranche.borne_inferieure if tranche.borne_superieure is None
                      else 0.5 * (tranche.borne_inferieure + tranche.borne_superieure))
            tranches.append((
                poids_cas * tranche.part * concernee,
                manque / concernee * 12.0 * calage.vers_constants,
                milieu * facteur_sexe,
                # Le RANG reste celui de la distribution d'ensemble : c'est lui
                # qui rattache une pension au patrimoine de son quart, et le
                # patrimoine n'est pas publié par sexe.
                distribution.part_sous(milieu),
            ))
    poids_total = somme_ordonnee(poids for poids, _, _, _ in tranches)

    # 3. La mortalité des bénéficiaires : le vingtile de niveau de vie que le
    # calage a retenu, celui-là même qui a pesé les années vécues pour dire
    # qui vit seul. Les deux moitiés lisent ainsi la même table.
    population = calage.population_mortalite
    courbe_h = mortalite.courbe_survie(65, bascule, "H", True, population)
    courbe_f = mortalite.courbe_survie(65, bascule, "F", True, population)
    part_femmes = 0.5
    sous_plancher = {"F": 0.0, "H": 0.0}
    if poids_total > 0.0:
        # LE POIDS DES DEUX SEXES EST CELUI DE L'ENQUÊTE, et non celui que les
        # courbes de survie donnaient. Peser les femmes par leur espérance de
        # vie à 65 ans revenait à supposer la population stationnaire ET à
        # ignorer que l'enquête publie sa propre composition.
        # Les quatre sortes, que le portage chiffre d'un seul lot.
        sortes = [
            (sexe, poids_plancher, plancher, facteur_sexe)
            for sexe, facteur_sexe in (("F", facteur_f), ("H", facteur_h))
            for plancher, poids_plancher in (
                (calage.plancher_mensuel,
                 1.0 - (0.0 if calage.part_seule is None else calage.part_seule[sexe])),
                (majore, 0.0 if calage.part_seule is None else calage.part_seule[sexe]))
            if poids_plancher > 0.0
        ]
        chiffres = pont.garantie([
            ("cout_garantie", par_sexe[sexe], 1.0, plancher, facteur_sexe,
             calage.part_retrait_entier, calage.taux_retrait)
            for sexe, _, plancher, facteur_sexe in sortes])
        for sexe in ("F", "H"):
            sous_plancher[sexe] = somme_ordonnee(
                poids_plancher * chiffre.part_beneficiaires
                for (de_sexe, poids_plancher, _, _), chiffre in zip(sortes, chiffres, strict=True)
                if de_sexe == sexe
            )
        beneficiaires_f = poids_femmes * sous_plancher["F"]
        beneficiaires_h = (1.0 - poids_femmes) * sous_plancher["H"]
        if beneficiaires_f + beneficiaires_h > 0.0:
            part_femmes = beneficiaires_f / (beneficiaires_f + beneficiaires_h)
    longueur = max(len(courbe_h), len(courbe_f))
    survie = [
        s for s in (
            (1.0 - part_femmes) * (courbe_h[t] if t < len(courbe_h) else 0.0)
            + part_femmes * (courbe_f[t] if t < len(courbe_f) else 0.0)
            for t in range(longueur)
        ) if s > 1e-9
    ]
    if not survie:
        return
    total_survie = somme_ordonnee(survie)
    deces = [survie[k] - (survie[k + 1] if k + 1 < len(survie) else 0.0)
             for k in range(len(survie))]

    # 4. Le nombre moyen d'avances par succession : un bénéficiaire en couple
    # avec un autre bénéficiaire lui en laisse deux, celle du survivant.
    avances_par_succession = 1.0
    if poids_total > 0.0:
        couple = simulateur.vie_en_couple
        parts_sexe = {"F": part_femmes, "H": 1.0 - part_femmes}
        expositions = {"F": courbe_f, "H": courbe_h}
        conjoint = {"F": "H", "H": "F"}
        avances_par_succession += somme_ordonnee(
            parts_sexe[sexe]
            * couple.part_moyenne(sexe, list(expositions[sexe]))
            * sous_plancher[conjoint[sexe]]
            for sexe in ("F", "H")
        )

    # 5. La couverture : calculée sur le patrimoine des retraités, sauf réglage.
    # Les trois règles de la reprise y entrent par ``_recouvrement`` : la part
    # rendue au décès, et celle que le logement d'un couple rend au décès du
    # survivant, ``report`` années plus tard et grossie des intérêts courus.
    deces_couple, veuvage = _deces_en_couple(
        simulateur.vie_en_couple, {"F": courbe_f, "H": courbe_h}, part_femmes,
        parametres.ecart_age_couple)
    part = parametres.part_reprise_garantie
    report = 0
    facteur_report = 1.0
    if part is not None:
        immediate = part
    else:
        if parametres.reprise_report_logement:
            report = int(math.floor(veuvage + 0.5))
            facteur_report = (1.0 + taux_moyen) ** report
        patrimoine = simulateur.patrimoine
        bas = patrimoine.distribution("retraites_q1")
        haut = patrimoine.distribution("retraites")
        vers_bas = macro.coefficient_prix(annee_euros, bas.annee)
        vers_haut = macro.coefficient_prix(annee_euros, haut.annee)
        numerateur_immediat = 0.0
        numerateur_differe = 0.0
        denominateur = 0.0
        for poids, complement, _, rang in tranches:
            avance = (complement * ((1.0 + taux_moyen) ** total_survie - 1.0) / taux_moyen
                      if abs(taux_moyen) > 1e-12 else complement * total_survie)
            # Ce que la succession affronte n'est pas une avance, mais toutes
            # celles qu'elle porte.
            sur_succession = avance * avances_par_succession
            immediat_bas, differe_bas = _recouvrement(
                sur_succession * vers_bas, bas.grille, parametres, deces_couple,
                facteur_report, parametres.part_donateurs_modestes,
                parametres.donation_moyenne_modestes)
            immediat_haut, differe_haut = _recouvrement(
                sur_succession * vers_haut, haut.grille, parametres, deces_couple,
                facteur_report, parametres.part_donateurs_retraites,
                parametres.donation_moyenne_retraites)
            if rang <= 0.25:
                melange = 0.0
            elif rang >= 0.5:
                melange = 1.0
            else:
                melange = (rang - 0.25) / 0.25
            numerateur_immediat += poids * avance * (
                immediat_bas + (immediat_haut - immediat_bas) * melange)
            numerateur_differe += poids * avance * (
                differe_bas + (differe_haut - differe_bas) * melange)
            denominateur += poids * avance
        immediate = numerateur_immediat / denominateur if denominateur > 0.0 else 0.0
        differee = numerateur_differe / denominateur if denominateur > 0.0 else 0.0
        part = immediate + differee / facteur_report
    # Ce que le logement rend, en euros de l'année où il le rend, pour un euro
    # d'avance libérée ``report`` années plus tôt.
    differee_rendue = (part - immediate) * facteur_report

    # 6. Les avances, année par année.
    complements: dict[int, float] = {}
    croissance: dict[int, float] = {}
    liberees_par_annee: dict[int, float] = {}
    facteur = 1.0
    stock = 0.0
    for ligne in projetees:
        annee = ligne.annee
        taux_reel = taux_reels[annee]
        facteur *= 1.0 + taux_reel
        croissance[annee] = facteur
        garantie = ligne.garantie
        verse = garantie.cout_constants
        complements[annee] = (
            verse / garantie.beneficiaires if garantie.beneficiaires > 0.0 else 0.0
        )
        liberees = 0.0
        for k, part_deces in enumerate(deces):
            avance = 0.0
            for j in range(min(k, annee - bascule) + 1):
                avance += (complements.get(annee - j, 0.0)
                           * facteur / croissance.get(annee - j, facteur))
            liberees += part_deces / total_survie * avance
        liberees *= garantie.beneficiaires
        liberees_par_annee[annee] = liberees
        stock = stock * (1.0 + taux_reel) + verse - liberees
        ligne.garantie = replace(
            garantie,
            avances_liberees_constants=liberees,
            reprises_constants=(immediate * liberees + differee_rendue
                                * liberees_par_annee.get(annee - report, 0.0)),
            stock_avances_constants=stock,
            taux_reel=taux_reel,
            part_reprise=part,
            duree_avances=total_survie,
            population_mortalite=population,
            part_femmes=part_femmes,
            avances_par_succession=avances_par_succession,
            part_reprise_immediate=immediate,
            report_annees=report,
            facteur_report=facteur_report,
            deces_en_couple=deces_couple,
            duree_veuvage=veuvage,
        )


@dataclass(frozen=True)
class DureeGrille:
    """Trimestres tous régimes, y compris assimilations et majorations."""

    requis: int
    moyenne: float
    profils: dict[str, tuple[float, float]]


def _durees_de_la_grille(pensionnes: list[Pensionne], poids, carrieres: CarrieresIncompletes
                          ) -> dict[int, DureeGrille]:
    """Mesurer la durée déjà représentée avant le calage sur les dépenses.

    Les poids à 67 ans fixent la composition, y compris pour les assurés
    qui prolongent leur activité. Au sein d'une génération, le même effectif de la
    pyramide et le même diviseur de survie s'annulent dans la moyenne.
    Les durées de la figure 3.22 du COR ne sont pas plafonnées au taux plein.
    """
    groupes: dict[int, dict[str, tuple[float, float]]] = {}
    for p in pensionnes:
        for i, valides in enumerate(p.validations, -_DEMI_TRANCHE):
            g = p.generation + i
            if p.choix and (options := p.options(i)):
                valides = somme_ordonnee(d.part * d.valides for d in options)
            if g not in carrieres.requises or valides is None:
                continue
            an = g + 67
            part = poids(an).get(p.code, 0.0) * p.survie(i, an)
            if part > 0.0:
                groupes.setdefault(g, {})[p.code] = part, valides
    durees = {}
    for g, profils in groupes.items():
        total = somme_ordonnee(part for part, _ in profils.values())
        moyenne = somme_ordonnee(part * n for part, n in profils.values()) / total
        if moyenne <= 0.0:
            raise ValueError(f"Durée validée nulle pour la génération {g}")
        durees[g] = DureeGrille(carrieres.requises[g], moyenne, profils)
    return durees


def _ajuster_durees(pensionnes: list[Pensionne], durees: dict[int, DureeGrille]
                    ) -> list[Pensionne]:
    """Remplacer le dénominateur légal du facteur de durée une seule fois.

    La durée de la génération inclut déjà ses interruptions validées. Le
    facteur commun conserve le poids relatif des carrières courtes et longues,
    y compris les majorations. Les variantes migratoires conservent leur
    écart au central. Comme pour les natifs, prolonger le rapport aux bords.
    """
    if not durees:
        return pensionnes
    debut, fin = min(durees), max(durees)
    rapports = {g: d.requis / d.moyenne for g, d in durees.items()}

    def ajuster(p):
        return tuple(f * rapports[min(fin, max(debut, p.generation + i))]
                     for i, f in enumerate(p.completudes, -_DEMI_TRANCHE))

    return [replace(p, completudes=ajuster(p)) for p in pensionnes]


def _grille_de_service(pensionnes: list[Pensionne]) -> list[Pensionne]:
    """Répartir les naissances sur douze mois pour le seul comparatif.

    Les dates de droit ont été calculées pour une naissance en janvier.
    Le calendrier suffit à étaler chaque départ et les droits de ses caisses
    sur deux exercices, sans simuler douze carrières ni modifier le bilan.
    Les variantes déjà étalées gardent leurs propres dates.
    """
    return [replace(p, mois=p.calendrier) if p.calendrier and not p.mois else p
            for p in pensionnes]


def _service_comparable(simulateur: SimulateurDeDonnees, pensionnes: list[Pensionne],
                        population: Population | CohortesServies,
                        revalorisation: RevalorisationServie, decomposition: DecompositionDepense,
                        depenses: DepensesRetraite, *, cas_types: tuple[CasType, ...],
                        ponderation: str, effectifs: EffectifsRetraites | None,
                        tetes_par_poids=_tetes_par_poids,
                        ajuster_durees: bool = True,
                        etaler_naissances: bool = True,
                        comportements: bool = False) -> Callable[[int], ServiceAnnuel]:
    """Masse de droit direct pour la comparaison, avant ancrage et réversion.

    Recalculer les poids avec les stocks de clôture et les montants versés
    préserve les parts des groupes et la contrainte de bénéficiaires du RCI.
    Une pyramide brute et les naissances de janvier restent disponibles
    pour isoler chacun des changements en diagnostic.
    """
    if etaler_naissances:
        pensionnes = _grille_de_service(pensionnes)
    tetes = tetes_par_poids(pensionnes, population)
    poids = _ponderation(simulateur, ponderation, cas_types, tetes=tetes)
    if comportements:
        from .comportements import grille
        pensionnes = grille(simulateur, pensionnes, poids)
        tetes = tetes_par_poids(pensionnes, population)
        poids = _ponderation(simulateur, ponderation, cas_types, tetes=tetes)
    if ponderation == "effectifs":
        # Une cible nationale ne peut pas servir à redresser un sous-groupe.
        if (ajuster_durees and cas_types == GRILLE_DU_COUT
                and any(p.validations and p.completudes for p in pensionnes)):
            carrieres = CarrieresIncompletes(simulateur.parametres.racine_donnees)
            durees = _durees_de_la_grille(pensionnes, poids, carrieres)
            pensionnes = _ajuster_durees(pensionnes, durees)
        poids = _poids_par_groupe(poids, pensionnes, population, revalorisation,
                                  decomposition, depenses, effectifs, prorata=True)

    def service(annee: int) -> ServiceAnnuel:
        masses, _, nombres = _masses(pensionnes, population, annee, poids(annee),
                                     revalorisation, actuel_seul_au_prorata=True)
        return ServiceAnnuel(masses["actuel"], nombres[TETES_TOUTES], nombres[ANNEES_SERVIES])

    return service


def _avenir(pensionnes: list[Pensionne], depenses: DepensesRetraite,
            population: Population, simulateur: SimulateurDeDonnees,
            poids: Callable[[int], dict[str, float]],
            revalorisation: RevalorisationServie,
            reversion_servie: bool = False,
            poids_cotisants: Callable[[int], dict[str, float]] | None = None,
            garantie: GarantieDistribution | None = None,
            comptes: ComptesRetraite | None = None,
            pensionnes_centraux: list[Pensionne] | None = None,
            effectifs: EffectifsRetraites | None = None) -> Avenir:
    """La trajectoire de la répartition, de la première année ventilée à l'horizon.

    Jusqu'à la dernière année publiée par la DREES, la base est la dépense de
    répartition OBSERVÉE. Au-delà, elle est la dépense que le COR projette pour
    le système actuel (``comptes``), en part de PIB multipliée par le PIB de
    l'année : la page n'affiche plus pour le système actuel qu'une dépense
    officielle, observée puis projetée, et les autres systèmes en tirent la
    leur par le rapport de masses du modèle, comme le bilan le fait déjà.

    LA DÉPENSE QUE LE MODÈLE DONNE LUI-MÊME AU SYSTÈME ACTUEL N'EST PLUS UNE
    PROJECTION, ET C'EST UNE DÉCISION DU 5 OCTOBRE 2026 (action 147). Elle
    était la base des années projetées : la masse de pensions des cas types,
    mise à l'échelle par l'ancrage de la dernière année publiée. Elle donnait
    au système actuel 17,8 % du PIB en 2070 quand le COR en projette 15,3, sous
    les mêmes hypothèses, et ne refaisait pas le passé — un écart que sa
    décomposition situe tout entier dans la pension moyenne
    (:meth:`Avenir.decomposition`). Le lecteur qui refaisait le calcul ne
    retrouvait donc pas le chiffre officiel, et la page en portait deux pour le
    même système. Elle est gardée, année par année (``base_modele``), pour ce
    qu'elle contrôle : la reconstitution du passé et la décomposition. Sans
    compte du COR, elle redevient la base, comme avant.

    ``poids`` pèse les cas types dans les masses de PENSIONS, ``poids_cotisants``
    dans les masses de COTISATIONS ; sans le second, le premier sert aux deux,
    ce qui est l'ancienne convention.

    SOUS L'HYPOTHÈSE D'ESPÉRANCE DE VIE BASSE OU HAUTE (action 138, étape 7),
    la dépense du COR, projetée sous la mortalité centrale, se multiplie
    chaque année par ce que la pyramide de la variante change à la masse du
    système actuel : la même masse, des mêmes pensions — le système actuel
    n'a pas de diviseur —, comptée dans les deux pyramides. Sans quoi le
    système actuel ne bougerait pas sous la variante, et les autres, tirés de
    lui par leur rapport de masses, porteraient seuls l'effet de la longévité.
    Le COR ne publie pas ces variantes dans les comptes que le dépôt lit.

    SOUS UNE VARIANTE DE FÉCONDITÉ OU DE MIGRATIONS (même étape), de même : la
    masse du système actuel se compte dans la pyramide de la variante, les
    arrivées tardives de la variante comprises (``pensionnes`` les porte,
    ``pensionnes_centraux`` celles du central) ; et le PIB, projeté sur
    l'emploi du COR, qui suit le central, se multiplie par ce que la variante
    change aux 20-64 ans (``AvenirAnnuel.facteur_pib``). La fécondité ne touche
    que le second, ses naissances n'ayant pas 50 ans en 2070. Le PIB suit
    aussi, à quelques millièmes près, les variantes d'espérance de vie.
    """
    if poids_cotisants is None:
        poids_cotisants = poids
    if pensionnes_centraux is None:
        pensionnes_centraux = pensionnes
    # Chaque génération pèse ses propres effectifs, et non ceux de l'âge
    # voisin (:class:`CohortesServies`). Le reste de la pyramide se lit au
    # 1er janvier : les 20-64 ans, la dépendance.
    cohortes = CohortesServies(population, simulateur.mortalite)
    centrale = (CohortesServies(Population(simulateur.parametres.racine_donnees),
                                simulateur.mortalite)
                if population.variante != "centrale" else None)
    macro = simulateur.macro
    annee_euros = simulateur.parametres.annee_euros_constants
    derniere_publiee = depenses.derniere_annee

    masses_ancrage, _, _ = _masses(pensionnes, cohortes, derniere_publiee,
                                   poids(derniere_publiee), revalorisation)
    if garantie is None:
        garantie = _garantie_distribution(simulateur, pensionnes, cohortes,
                                          poids, revalorisation)
    if masses_ancrage["actuel"] <= 0.0:
        return Avenir()
    # L'effet retour se lit sur la distribution que la garantie a calée, sa
    # tranche ouverte remise à la moyenne publiée l'année de l'enquête.
    caracteristiques = simulateur.caracteristiques
    effet_retour = EffetRetour(
        simulateur, garantie,
        caracteristiques.valeur("pension_droit_direct_majorations", "ensemble")
        if caracteristiques.millesime == garantie.distribution.millesime else None,
        derniere=HORIZON)
    # L'ancrage est le prix, en euros constants de référence, d'une unité de la
    # masse du modèle. Les deux termes sont donc mis dans la MÊME unité avant
    # d'être divisés : la dépense publiée, en euros de son année, est ramenée
    # aux euros constants où les pensions du modèle sont déjà exprimées. Les
    # mélanger déflaterait deux fois, et ferait fondre la projection d'un tiers.
    # La masse est déjà celle du champ du COR, « hors RAFP » : la pension du
    # scénario 1 laisse de côté les régimes hors répartition, dont il est.
    ancrage = (
        depenses.repartition(derniere_publiee)
        * macro.coefficient_prix(derniere_publiee, annee_euros)
        / masses_ancrage["actuel"]
    )
    # La dépense de l'ancrage compte la réversion à sa part de cette année-là,
    # et la masse du modèle n'en a pas : chaque année, la base du modèle la
    # porte à la part que le COR projette (:attr:`AvenirAnnuel.facteur_reversion`).
    part_ancrage = depenses.part_droits_derives(derniere_publiee)

    # Le PIB publié est prolongé par la même série nominale que
    # l'indexation des comptes. La référence suit le PIB en volume du
    # COR de juin 2026 par période et le profil annuel de son emploi.
    # Les variantes démographiques ne modifient ensuite que le rapport
    # des effectifs d'âge actif à ceux de la pyramide centrale.
    derniere_pib = depenses.pib.derniere_annee
    pib_projete: dict[int, float] = {}
    courant = depenses.pib(derniere_pib)
    for annee in range(derniere_pib + 1, HORIZON + 1):
        courant *= 1.0 + macro.pib_nominal(annee)
        pib_projete[annee] = courant

    lignes: list[AvenirAnnuel] = []
    # Ce que le fonds des mauvaises années reçoit et paie, au niveau de la base.
    flux_du_fonds: dict[int, tuple[float, float]] = {}
    # Le rapport de la masse du modèle à la base, la première année projetée :
    # la dérive de chaque année suivante se mesure contre lui.
    jonction: float | None = None
    for annee in range(depenses.premiere_annee_ventilee, HORIZON + 1):
        poids_annee = poids(annee)
        # Les masses par système et par caisse pèsent les mêmes survivants.
        alignees = _survies_alignees(pensionnes, poids_annee, annee)
        masses, _, tetes = _masses(pensionnes, cohortes, annee, poids_annee,
                                   revalorisation, alignees=alignees)
        if masses["actuel"] <= 0.0:
            continue
        cotisations = _masses_cotisations(pensionnes, cohortes, annee,
                                          poids_cotisants(annee))
        projete = annee > derniere_publiee
        coefficient = macro.coefficient_prix(annee, annee_euros)
        pilier = None
        if annee >= simulateur.parametres.annee_bascule:
            flux = _masses_pilier(pensionnes, cohortes, annee,
                                  poids_cotisants(annee), poids_annee)
            if flux["versements"] > 0.0:
                pilier = PilierAnnuel(annee=annee, taux=flux["versements"] / flux["revenus"], **{
                    cle: flux[cle] / flux["versements"]
                    for cle in ("frais_versement", "frais_gestion", "encours",
                                "rentes_brutes", "rentes")
                })
        # La base du modèle est calculée chaque année, publiée ou non : la même
        # formule, appliquée au passé, est ce qui la contrôle.
        masses_regimes, tetes_regimes, enveloppe = _ventilation_regimes(
            pensionnes, cohortes, annee, poids_annee, revalorisation, alignees, effectifs)
        part_derives = depenses.part_droits_derives(annee)
        facteur_pyramide = 1.0
        reversion = (1.0 - part_ancrage) / (1.0 - part_derives)
        modele = ancrage * masses["actuel"] * reversion
        facteur_pib = population.facteur_actifs(annee) if annee > derniere_pib else 1.0
        pib = pib_projete.get(annee, depenses.pib(min(annee, derniere_pib))) * facteur_pib
        if not projete:
            base = depenses.repartition(annee) * coefficient
        elif comptes is not None and comptes.premiere_annee <= annee <= comptes.derniere_annee:
            # Le COR, en part de PIB, sur le PIB de l'année : publié jusqu'en
            # 2025, puis celui des hypothèses du COR, emploi compris. La part de
            # PIB affichée est donc exactement la sienne.
            base = comptes.depense(annee) * pib * coefficient
            if centrale is not None:
                masses_centrale, _, _ = _masses(pensionnes_centraux, centrale, annee,
                                                poids_annee, revalorisation)
                facteur_pyramide = masses["actuel"] / masses_centrale["actuel"]
                base *= facteur_pyramide / facteur_pib
        else:
            base = modele
        derive = 1.0
        if projete and base > 0.0:
            if jonction is None:
                jonction = modele / base
            derive = modele / base / jonction
        actifs = population.actifs(annee)
        if masses[MASSE_FONDS_RECU] > 0.0:
            unite = base * (1.0 - part_derives) / masses["actuel"]
            flux_du_fonds[annee] = (unite * masses[MASSE_FONDS_RECU],
                                    unite * masses[MASSE_FONDS_PAYE])
        projetee = garantie.chiffrer(masses, tetes)
        a_part = _masses_a_part(pensionnes, cohortes, annee, poids_cotisants(annee))
        lignes.append(AvenirAnnuel(
            annee=annee,
            projete=projete,
            base=base,
            coefficient_constants=coefficient,
            pib=pib,
            rapports=_rapports(masses, projetee, base, part_derives),
            garantie=projetee,
            dependance=population.effectif_tranche(
                AGE_DEPENDANCE, population.age_maximal, annee) / actifs
            if actifs else 0.0,
            rapports_recettes=_rapports_recettes(
                cotisations, annee, simulateur.parametres.annee_bascule),
            facteur_assiette_liberal=_facteur_assiette(
                cotisations, annee, simulateur.parametres.annee_bascule),
            parts_au_dela={caisse: au_dela / verse
                           for caisse, (verse, au_dela) in a_part.items()},
            part_derives=part_derives,
            reversion_servie=reversion_servie,
            reforme_en_vigueur=annee >= simulateur.parametres.annee_bascule,
            pilier=pilier,
            part_stock=masses[MASSE_STOCK] / masses["actuel"],
            rapport_au_compte=masses[MASSE_AU_COMPTE] / masses["actuel"],
            base_modele=modele,
            facteur_reversion=reversion,
            tetes=tetes[TETES_TOUTES],
            salaire_reel=(macro.coefficient_salaire_moyen(annee_euros, annee)
                          / macro.coefficient_prix(annee_euros, annee)),
            derive=derive,
            facteur_pyramide=facteur_pyramide,
            facteur_pib=facteur_pib,
            masses_regimes={regime: ancrage * masse
                            for regime, masse in masses_regimes.items()},
            tetes_regimes=tetes_regimes,
            depenses_complementaires=(
                depenses.ventiler_complementaires(annee, ancrage * enveloppe)
                if enveloppe is not None else {}),
            effet_retour=effet_retour.chiffrer(
                annee, masses, tetes[TETES_TOUTES],
                tetes[TETES_GARANTIE] / tetes[TETES_TOUTES] if tetes[TETES_TOUTES] else 0.0,
                masses[MASSE_STOCK]),
        ))
    _reprises_successions(lignes, simulateur, garantie)
    _garder_les_reversions(lignes, simulateur)
    # Le fonds est placé comme la masse salariale, que l'indice du compte suit,
    # le rendement servi d'avance par le diviseur mis à part.
    encours = _encours_du_fonds(flux_du_fonds, lambda annee: (
        (1.0 + simulateur.parametres.taux_anticipe_conversion)
        * revalorisation.proposition.coefficient(annee - 1, annee)))
    for ligne in lignes:
        if ligne.annee in encours:
            ligne.fonds = FondsAnnuel(*flux_du_fonds[ligne.annee], encours[ligne.annee])

    return Avenir(
        annees=lignes,
        premiere_annee_projetee=derniere_publiee + 1,
        annee_bascule=simulateur.parametres.annee_bascule,
        annee_euros=annee_euros,
        # Une trajectoire ne peut pas valoir mieux qu'estimée : sa démographie
        # est projetée, sa macroéconomie est une hypothèse, et son contrefactuel
        # n'a jamais existé.
        fiabilite=Fiabilite.ESTIMEE,
        ancrage=ancrage,
        minimum_ancrage=depenses.prestation("minimum_vieillesse", derniere_publiee),
    )


def _solde(avenir: Avenir, comptes: ComptesRetraite,
           derniere_annee_pib: int, assiette: AssietteActivite | None,
           taux_liberal: float, annee_bascule: int,
           convention: str, depenses: DepensesRetraite,
           reversion_servie: bool = False, tva_liberal: float = 0.0,
           derive: bool = False, tva_gardee: TvaGardee | None = None,
           lvt_retraites: float = 0.0,
           a_part: CotisationsAPart | None = None) -> Solde:
    """Le bilan, obtenu en croisant le compte du COR et les rapports du modèle.

    ``derive`` donne la BORNE HAUTE de la fourchette : chaque rapport notionnel
    y est multiplié par la dérive de son année (:func:`rapport_derive`), comme
    si l'écart de la masse du modèle à la dépense du COR tenait tout entier au
    système actuel.

    Aucune pension n'est resimulée ici : les rapports de masses sont ceux que
    ``_avenir`` a déjà calculés, année par année, et cette fonction ne fait que
    les appliquer à une autre série de dépenses. C'est ce qui rend la section
    gratuite en temps de calcul — et c'est aussi ce qui la borne : elle ne
    couvre que les années où les deux fenêtres se recouvrent.

    Le RAPPORT est la seule chose empruntée au modèle. Il est sans dimension,
    et c'est pourquoi on peut l'appliquer à une dépense dont le périmètre n'est
    pas celui sur lequel il a été calculé. La dépense du système actuel, elle,
    reste celle du COR de bout en bout : c'est ce qui fait que le solde du
    scénario 1 est exactement le solde publié, et non une reconstitution.
    Sauf sous une variante démographique, que le COR ne publie pas dans ses
    comptes : sa dépense, en part de PIB, y suit la pyramide de la variante
    (``AvenirAnnuel.facteur_pyramide``) et son PIB
    (``AvenirAnnuel.facteur_pib``), ses ressources, en part de PIB, non.

    ``tva_liberal`` est ce que la TVA à taux unique rapporte de plus, en part
    de PIB : la même chaque année, l'assiette gardant sa part de PIB, et nulle
    avant la bascule — voir ``donnees/tva.py``. Elle paie d'abord la garantie
    vieillesse de la trajectoire, que chaque ligne reçoit pour cela.

    ``tva_gardee`` est la part de TVA qui va déjà aux retraites, année par année,
    rapportée au PIB de la trajectoire, sous la variante où la proposition la
    garde, ``None`` sinon ; ``lvt_retraites``, son point de taxe sur la valeur du
    terrain, la même part de PIB chaque année. Nulles avant la bascule — voir
    ``SoldeAnnuel.tva_gardee_de`` et ``lvt_de``.

    ``a_part`` donne leur niveau aux cotisations que les caisses encore à part
    gardent, dont la grille ne dit que la part au-dessus du taux unique
    (``SoldeAnnuel.cotisations_au_dela``).
    """
    par_annee = {ligne.annee: ligne for ligne in avenir.annees}

    def pib_de(annee: int) -> float:
        """Le PIB de la trajectoire, publié puis projeté, en millions d'euros ;
        zéro pour une année qu'elle ne couvre pas."""
        return par_annee[annee].pib if annee in par_annee else 0.0

    def taux_prelevement(annee: int) -> float:
        """Le taux de prélèvement de l'année, mesuré puis suivi chez le COR.

        Deux temps, et ils n'ont pas le même statut. Le NIVEAU est mesuré sur
        une année où l'assiette est publiée — c'est tout ce que
        ``AssietteActivite.taux_prelevement`` sait faire, et c'est la seule
        chose que le dépôt certifie. Le PROFIL au-delà est lu chez le COR, qui
        projette ce taux dans la figure des déterminants de ses ressources.

        CE QUE CE SECOND TEMPS A CORRIGÉ. Le dépôt reconduisait le taux du bord
        tel quel, et faisait donc porter tout le recul des ressources à
        l'assiette : 42,5 % du PIB en 2025, 39,3 % en 2070. Il justifiait cette
        convention en disant que « c'est le COR qui tranche ». C'était une
        déduction tirée du total de ses ressources, non une lecture de sa
        projection — et elle le tranchait à l'envers. Le COR projette un taux
        qui BAISSE, de 32,14 % à 30,05 %, et une assiette qui tient sa part de
        PIB à un point près. La convention démentie faisait perdre 0,49 point
        de PIB de recette à la proposition en 2070.
        """
        if assiette is None:
            return 0.0
        reference = assiette.annee_de_reference(annee)
        mesure = assiette.taux_prelevement(comptes.ressource(reference), reference)
        return mesure * comptes.profil_taux(annee, reference)

    lignes = [
        SoldeAnnuel(
            annee=annee,
            projete=annee > comptes.derniere_annee_observee,
            ressources=comptes.ressource(annee),
            depenses=(comptes.depense(annee) * par_annee[annee].facteur_pyramide
                      / par_annee[annee].facteur_pib),
            rapports=({scenario: rapport_derive(par_annee[annee].rapports, scenario,
                                                par_annee[annee].derive)
                       for scenario in par_annee[annee].rapports}
                      if derive else par_annee[annee].rapports),
            pib=par_annee[annee].pib if annee <= derniere_annee_pib else 0.0,
            retrait=comptes.recette_non_acquise(annee),
            rapports_recettes=par_annee[annee].rapports_recettes,
            part_contributive=comptes.part_contributive(annee),
            part_impots=comptes.part("impots_et_taxes", annee),
            retrait_par_impot=comptes.recette_non_acquise(annee, par_impot=True),
            part_subventions=comptes.part("subventions_equilibre", annee),
            taux_prelevement=taux_prelevement(annee),
            taux_liberal=taux_liberal,
            facteur_assiette=par_annee[annee].facteur_assiette_liberal,
            cotisations_au_dela=(a_part.au_dela(annee, par_annee[annee].parts_au_dela)
                                 if a_part is not None else {}),
            annee_bascule=annee_bascule,
            convention_recette=convention,
            part_derives=depenses.part_droits_derives(annee),
            reversion_servie=reversion_servie,
            reforme_en_vigueur=annee >= annee_bascule,
            part_reversion_gardee=par_annee[annee].part_reversion_gardee,
            parts={poste.code: comptes.part(poste.code, annee) for poste in POSTES},
            versements={
                organisme.code: comptes.versement(annee, organisme.code)
                for organisme in ORGANISMES
            },
            retraits={
                organisme.code: comptes.recette_non_acquise(
                    annee, organisme=organisme.code)
                for organisme in ORGANISMES
            },
            cotisations_des_assurances=(comptes.versement_ligne(annee, "fsv_cotisations")
                                        if annee >= annee_bascule else 0.0),
            tva_liberal=tva_liberal if annee >= annee_bascule else 0.0,
            tva_gardee=(tva_gardee.part_pib(annee, pib_de)
                        if tva_gardee is not None and annee >= annee_bascule else 0.0),
            lvt_retraites=lvt_retraites if annee >= annee_bascule else 0.0,
            garantie_liberal=(par_annee[annee].part_pib(COMPOSANTE_GARANTIE)
                              - par_annee[annee].part_pib_reprises()
                              if annee >= annee_bascule else 0.0),
            majorations_stock=(comptes.versement_ligne(annee, "cnaf_majorations")
                               * par_annee[annee].part_stock),
            taux_effectif=depenses.taux_effectif(annee),
            annee_taux_effectif=depenses.annee_du_taux_effectif(annee),
        )
        for annee in comptes.annees() if annee in par_annee
    ]
    if not lignes:
        return Solde()
    return Solde(
        annees=lignes,
        premiere_annee_projetee=comptes.derniere_annee_observee + 1,
        fiabilite_observee=min(
            (comptes.fiabilite(ligne.annee) for ligne in lignes if not ligne.projete),
            default=Fiabilite.ESTIMEE,
        ),
        fiabilite=Fiabilite.ESTIMEE,
    )


#: Année jusqu'à laquelle court la somme des flux d'un engagement acquis. Les
#: cohortes de la grille qui portent un droit en 2021 sont nées avant 2004 ;
#: elles y ont quatre-vingt-seize ans, et ce qu'elles touchent encore après ne
#: se compte plus. C'est aussi l'horizon que le fichier d'hypothèses déclare
#: (``annee_fin_projection``) : au-delà, les séries macro ne projettent plus.
HORIZON_ENGAGEMENTS = 2100

#: Les écarts de taux d'actualisation dont la sensibilité est chiffrée, en
#: points au-dessus de la croissance du PIB. Zéro est la convention du COR ;
#: les autres disent de combien le niveau d'un engagement acquis dépend d'un
#: taux que personne n'observe.
ECARTS_ACTUALISATION: tuple[float, ...] = (0.0, 0.005, 0.01, 0.015, 0.02, 0.025, 0.03)


@dataclass(frozen=True)
class EngagementAcquis:
    """Ce que le système doit DÉJÀ, au titre des droits acquis à une date.

    LE STOCK, LÀ OÙ LE RESTE DE CE MODULE EST UN FLUX. Un solde dit ce qui
    manque une année ; ceci dit ce qui est dû pour le passé, que l'avenir
    cotise ou non. C'est la grandeur du tableau supplémentaire du SEC 2010, et
    la seule qu'un modèle en comptes notionnels produise nativement.

    POURQUOI ELLE SE CALCULE SANS CONVENTION DE PLUS. Actualiser demande un
    taux, et un taux est une décision — sauf que le COR en publie un : la note
    de sa figure du solde moyen dit que « le taux d'actualisation est supposé
    égal chaque année à la croissance annuelle du PIB », convention que le
    décret n° 2014-654 relatif au Comité de suivi des retraites encadre.
    Actualiser au rythme du PIB revient à SOMMER les flux exprimés en part de
    PIB : le facteur d'actualisation et le dénominateur se simplifient
    exactement. L'unité de tout le dépôt porte donc déjà l'actualisation, et
    l'engagement est la somme, année par année, de ce que les droits acquis
    feront verser, chacun rapporté au PIB de son année.

    CE QUE ``sensibilite`` SERT À DIRE. Que ce niveau n'est pas un fait. Un
    engagement acquis est une somme actualisée, et le même droit vaut deux
    fois moins sous un taux supérieur de trois points. Eurostat publie 397 %
    du PIB pour 2021 sous la convention du tableau 29 ; le dépôt trouve
    beaucoup plus sous celle du COR, et la différence est un taux, pas un
    droit. La page le montre plutôt que de choisir un chiffre.
    """

    annee: int
    #: Dernière année sommée. Au-delà, les cohortes concernées sont éteintes.
    horizon: int
    _par_scenario: dict[str, float]
    #: La part due à ceux qui ont DÉJÀ liquidé à la date de référence : leur
    #: pension entière est un droit acquis. Le reste est celle des actifs, au
    #: prorata de la carrière déjà faite.
    retraites: float
    actifs: float
    #: La part que le modèle somme APRÈS la dernière année que l'INSEE projette,
    #: où les effectifs ne sont plus lus mais déduits de la table de mortalité.
    #: Elle dit ce que l'extrapolation porte, et donc ce qu'elle risque.
    hors_projection: float
    #: Le même engagement du système actuel sous un taux d'actualisation
    #: SUPÉRIEUR à la croissance du PIB, écart par écart.
    _sensibilite: tuple[tuple[float, float], ...] = ()

    def part_pib(self, scenario: str = "actuel") -> float:
        """L'engagement acquis, en part du PIB de l'année de référence."""
        return self._par_scenario.get(scenario, 0.0)

    def sensibilite(self) -> tuple[tuple[float, float], ...]:
        return self._sensibilite

    def ecart_pour(self, cible: float) -> float | None:
        """L'écart de taux qui ramènerait l'engagement à ``cible``.

        Interpolé linéairement sur la grille chiffrée, et ``None`` si la cible
        est hors de sa portée : c'est ce qui permet à la page de dire de
        combien le taux du tableau 29 diffère de celui du COR sans que
        personne ait à le publier — aucun des deux producteurs ne le fait.
        """
        points = self._sensibilite
        for (ecart_bas, valeur_bas), (ecart_haut, valeur_haut) in zip(points, points[1:]):
            if valeur_haut <= cible <= valeur_bas:
                largeur = valeur_bas - valeur_haut
                if largeur <= 0.0:
                    return ecart_bas
                return ecart_bas + (ecart_haut - ecart_bas) * (valeur_bas - cible) / largeur
        return None


def _courbes_survie(mortalite, cohortes: set[int], depart: int,
                    horizon: int) -> dict[int, tuple[float, ...]]:
    """Survie de chaque cohorte à partir de ``depart``, table unisexe.

    L'INSEE ne projette sa pyramide que jusqu'en 2070, et ``Population`` REFUSE
    au-delà depuis le 20 septembre 2026 : elle recopiait l'année de bord, si
    bien que l'effectif des 85 ans de 2085 était celui des 85 ans de 2070, nés
    quinze ans plus tôt. C'est ici qu'est l'extrapolation juste, et elle est la
    seule : pour une cohorte DÉJÀ NÉE, on prolonge par sa propre survie. La
    table est l'unisexe du dépôt, celle qui sert déjà de diviseur aux comptes
    notionnels, prise en génération.
    """
    courbes: dict[int, tuple[float, ...]] = {}
    for cohorte in cohortes:
        age = depart - cohorte
        courbes[cohorte] = (
            mortalite.courbe(float(age), float(depart), None)
            if 0 <= age else ()
        )
    return courbes


def calculer_engagements(simulateur: SimulateurDeDonnees, depenses: DepensesRetraite,
                         population: Population, annee: int,
                         scenarios: Sequence[str],
                         cas_types: tuple[CasType, ...] = GRILLE_DU_COUT,
                         ponderation: str = "effectifs",
                         liquidation: str = "droit",
                         grille_simulee: tuple[list[Pensionne], dict[str, int]] | None = None,
                         ) -> EngagementAcquis:
    """L'engagement acquis à ``annee``, système par système, en part de PIB.

    LA CONVENTION D'ACQUISITION EST LE PRORATA TEMPORIS, et il faut la nommer :
    un actif qui a fait les trois quarts de sa carrière a acquis les trois
    quarts de sa pension. C'est la convention que le tableau 29 retient pour
    les régimes à prestations définies, et surtout c'est UNE convention
    appliquée aux six systèmes, ce qui est la condition pour que leurs
    engagements se comparent. Un compte notionnel donnerait la sienne sans
    approximation — le capital virtuel EST le droit acquis —, mais elle ne
    vaudrait que pour cinq des six systèmes, et l'étalon serait hors du
    tableau.

    CE QUE LA SOMME COURT. De ``annee`` à ``HORIZON_ENGAGEMENTS``, pour chaque
    couple (cas type, cohorte) de la grille : la pension qu'il touchera,
    pondérée par l'effectif survivant de sa cohorte et par le poids de sa
    caisse, multipliée par la fraction de carrière déjà faite, et rapportée au
    PIB de l'année. Les effectifs viennent de l'INSEE tant qu'il les projette,
    de la table de mortalité ensuite — ``hors_projection`` dit ce que cette
    seconde moitié pèse, et c'est peu.

    CE QUE DEVIENT LA PENSION UNE FOIS SERVIE est la règle de son système,
    celle de ses masses (:func:`regle_revalorisation`) : les prix pour le
    système actuel, que l'article L. 161-23-1 y indexe, la règle du compte
    pour les systèmes notionnels. Jusqu'au 23 septembre 2026, le système
    actuel suivait ici la règle notionnelle, plus rapide que les prix :
    son engagement de 2021 en était grossi d'un dixième.

    ``grille_simulee`` : ce que :func:`_pensionnes` rend pour ce simulateur,
    ces cas types et cette liquidation, quand l'appelant l'a déjà — la fabrique
    du paquet, le bilan du compte ; la grille ne se simule alors pas ici.
    """
    pensionnes, _ = (grille_simulee if grille_simulee is not None
                     else _pensionnes(simulateur, cas_types, liquidation))
    # Les effectifs de chaque génération, comme dans les masses.
    servis = CohortesServies(population, simulateur.mortalite)
    tetes_grille = _tetes_par_poids(pensionnes, servis)
    poids = _ponderation(simulateur, ponderation, cas_types, tetes=tetes_grille)
    macro = simulateur.macro
    annee_euros = simulateur.parametres.annee_euros_constants
    horizon = HORIZON_ENGAGEMENTS
    # Sous les conventions du COR, comme la grille (:func:`_pensionnes`).
    revalorisation = RevalorisationServie(
        simulateur.pour_la_projection(),
        min((p.annee_liquidation for p in pensionnes), default=horizon) - _DEMI_TRANCHE,
        horizon,
    )
    # Les poids recalés groupe par groupe, comme ceux de la trajectoire.
    if ponderation == "effectifs":
        poids = _poids_par_groupe(
            poids, pensionnes, servis, revalorisation, _decomposition(None, simulateur),
            depenses, _effectifs_nationaux(simulateur, ponderation, cas_types))

    derniere_publiee = depenses.derniere_annee
    masses_ancrage, _, _ = _masses(pensionnes, servis, derniere_publiee,
                                   poids(derniere_publiee), revalorisation)
    if masses_ancrage["actuel"] <= 0.0:
        return EngagementAcquis(annee, horizon, {}, 0.0, 0.0, 0.0)
    # Le prix d'une unité de masse du modèle, en euros constants de référence :
    # le même ancrage que la trajectoire, et pour la même raison, la réversion
    # portée chaque année à la part que le COR projette.
    ancrage = (
        depenses.repartition(derniere_publiee)
        * macro.coefficient_prix(derniere_publiee, annee_euros)
        / masses_ancrage["actuel"]
    )
    part_ancrage = depenses.part_droits_derives(derniere_publiee)
    reversion = {millesime: (1.0 - part_ancrage)
                 / (1.0 - depenses.part_droits_derives(millesime))
                 for millesime in range(annee, horizon + 1)}

    derniere_pib = depenses.pib.derniere_annee
    pib: dict[int, float] = {}
    courant = depenses.pib(derniere_pib)
    for millesime in range(annee, horizon + 1):
        if millesime <= derniere_pib:
            pib[millesime] = depenses.pib(millesime)
        else:
            courant *= 1.0 + macro.pib_nominal(millesime)
            pib[millesime] = courant
    # ``pib`` a été rempli dans l'ordre des années : la récurrence ci-dessus
    # suppose que la dernière année publiée précède la première projetée, ce
    # qui est vrai tant que ``annee`` est une année observée.
    poids_par_annee = {a: poids(a) for a in range(annee, horizon + 1)}
    # Les survivants de chaque cohorte, comme dans les masses dont
    # l'engagement est la somme (:func:`_survies_alignees`).
    alignees_par_annee = {a: _survies_alignees(pensionnes, poids_par_annee[a], a)
                          for a in range(annee, horizon + 1)}

    ages_debut = {cas.code: int(cas.age_debut) for cas in cas_types}
    cohortes = {
        pensionne.generation + decalage
        for pensionne in pensionnes
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1)
    }
    # La frontière est celle de la PYRAMIDE, et non celle du PIB : c'est
    # l'INSEE qui cesse de projeter les effectifs en 2070, quand la série de
    # PIB s'arrête cinq ans plus tôt et se prolonge, elle, par un taux.
    depart_survie = population.derniere_annee
    survies = _courbes_survie(simulateur.mortalite, cohortes, depart_survie, horizon)
    # Les facteurs d'actualisation, une fois par année plutôt qu'une fois par
    # couple : la boucle intérieure en compte des centaines de milliers.
    facteurs = {
        millesime: tuple((1.0 + ecart) ** (annee - millesime)
                         for ecart in ECARTS_ACTUALISATION)
        for millesime in range(annee, horizon + 1)
    }

    cles = list(dict.fromkeys(scenarios))
    # Chaque système revalorise ce qu'il sert selon SA règle, celle de ses
    # masses : l'ancrage ci-dessus convertit une masse du système actuel
    # restée sur les prix, et l'engagement ne peut pas la revaloriser
    # autrement sans cesser d'être la somme de ces masses.
    regles = {cle: regle_revalorisation(cle) for cle in cles}
    regles_utiles = set(regles.values())
    totaux = {cle: 0.0 for cle in cles}
    parts = {"retraites": 0.0, "actifs": 0.0, "hors_projection": 0.0}
    sensibilite = {ecart: 0.0 for ecart in ECARTS_ACTUALISATION}

    communes = [cle for cle in cles if cle not in CLES_LIBERALES]
    liberales = [cle for cle in cles if cle in CLES_LIBERALES]
    # Ce que chaque caisse doit à chaque cohorte, sous la proposition.
    par_caisse = REGLE_TRANSITION in regles_utiles
    for pensionne in pensionnes:
        servies = pensionne.parts_regimes
        for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            cohorte = pensionne.generation + decalage
            debut_carriere = cohorte + ages_debut[pensionne.code]
            courbe = survies.get(cohorte, ())
            effectif_bord = servis.moyen(depart_survie - cohorte, depart_survie)
            # Deux départs quand l'âge légal de la proposition reporte celui de
            # la cohorte : son engagement court alors d'une carrière plus
            # longue et d'une pension servie plus tard, celle de son volet.
            volet = pensionne.volet(decalage)
            montants_liberaux = {"notionnel_liberal": volet.pension,
                                 RESSOURCES_GARANTIE: volet.ressources_garantie}
            caisses = (caisses_de_la_cohorte(pensionne, decalage, revalorisation)
                       if par_caisse else ())
            liquidation = pensionne.liquidation(decalage)
            depart_liberal = pensionne.depart_liberal(decalage)
            departs = [(liquidation, communes, True)]
            if depart_liberal == liquidation:
                departs[0] = (liquidation, communes + liberales, True)
            elif liberales:
                departs.append((depart_liberal, liberales, False))
            for fin_carriere, cles_depart, etalon in departs:
                if fin_carriere <= debut_carriere:
                    continue
                acquis = (annee - debut_carriere) / (fin_carriere - debut_carriere)
                acquis = min(1.0, max(0.0, acquis))
                if acquis <= 0.0:
                    continue
                for millesime in range(max(annee, fin_carriere), horizon + 1):
                    part_caisse = poids_par_annee[millesime].get(pensionne.code, 0.0)
                    if part_caisse <= 0.0:
                        continue
                    if millesime <= depart_survie:
                        effectif = servis.moyen(millesime - cohorte, millesime)
                    else:
                        rang = millesime - depart_survie
                        effectif = effectif_bord * (courbe[rang] if rang < len(courbe) else 0.0)
                    effectif *= alignees_par_annee[millesime].get(
                        (pensionne.code, pensionne.generation, decalage), 1.0)
                    if effectif <= 0.0:
                        continue
                    # La complétude de la cohorte, comme dans les masses dont
                    # l'engagement est la somme (:meth:`Pensionne.completude`).
                    commun = (
                        acquis * part_caisse * effectif * pensionne.completude(decalage)
                        * ancrage * reversion[millesime]
                        / macro.coefficient_prix(millesime, annee_euros)
                        / pib[millesime]
                    )
                    coefficients = {
                        REGLE_PRIX: 1.0,
                        REGLE_COMPTE: revalorisation.coefficient(fin_carriere, millesime),
                    }
                    if REGLE_PROSPECTIVE in regles_utiles:
                        coefficients[REGLE_PROSPECTIVE] = revalorisation.coefficient_stock(
                            fin_carriere, millesime
                        ) * coefficient_historique(
                            servies, revalorisation, fin_carriere,
                            min(millesime, revalorisation.annee_bascule))
                    # Le scénario 1 sous son droit, puis sur les prix, sauf ce
                    # qu'il sert en points de l'Agirc-Arrco : la règle de ses
                    # masses.
                    actuel = coefficient_servi(servies, revalorisation,
                                               fin_carriere, millesime)
                    for cle in cles_depart:
                        # La proposition mêle ce que chaque caisse sert et ce que
                        # le compte en sert : elle se somme caisse par caisse.
                        if regles[cle] == REGLE_TRANSITION:
                            totaux[cle] += commun * servi_par_la_proposition(
                                caisses, revalorisation, fin_carriere, millesime).paye
                            continue
                        totaux[cle] += (commun * (actuel if cle == "actuel"
                                                  else coefficients[regles[cle]])
                                        * montants_liberaux.get(
                                            cle, pensionne.pension_sous(cle, decalage)))
                    # Les parts et la sensibilité sont celles de l'ÉTALON, et
                    # se lisent donc à sa date de départ.
                    if not etalon:
                        continue
                    valeur = commun * actuel * pensionne.pensions["actuel"]
                    parts["retraites" if acquis >= 1.0 else "actifs"] += valeur
                    if millesime > depart_survie:
                        parts["hors_projection"] += valeur
                    for ecart, facteur in zip(ECARTS_ACTUALISATION, facteurs[millesime]):
                        sensibilite[ecart] += valeur * facteur

    return EngagementAcquis(
        annee=annee,
        horizon=horizon,
        _par_scenario=totaux,
        retraites=parts["retraites"],
        actifs=parts["actifs"],
        hors_projection=parts["hors_projection"],
        _sensibilite=tuple((ecart, sensibilite[ecart]) for ecart in ECARTS_ACTUALISATION),
    )


#: Les règles d'indexation du compte que l'emploi fait bouger : la masse
#: salariale, et le PIB, que le dépôt fait suivre le même emploi. Les autres
#: regardent le salaire moyen, les prix ou la productivité, qu'une variante
#: démographique ne touche pas.
MODES_SUIVANT_L_EMPLOI = (ModeIndexation.MASSE_SALARIALE, ModeIndexation.PIB_NOMINAL)


def _facteur_emploi(simulateur: SimulateurDeDonnees,
                    population: Population) -> Callable[[int], float] | None:
    """Ce qu'une variante démographique change, chaque année, à la masse
    salariale qui indexe la proposition : ses 20-64 ans sur ceux du central
    (:meth:`Population.facteur_actifs`), la règle qui fait suivre au PIB la
    variante (``AvenirAnnuel.facteur_pib``). ``None`` sous le central, ou sous
    une indexation que l'emploi ne fait pas bouger."""
    if (population.variante == "centrale"
            or simulateur.parametres.mode_indexation not in MODES_SUIVANT_L_EMPLOI):
        return None
    return population.facteur_actifs


def _cotisations_comptees(pensionne: Pensionne, decalage: int,
                          ) -> tuple[int, list[tuple[int, float]]]:
    """L'année de liquidation de la cohorte née ``decalage`` ans après la
    grille, et ce que son compte de la proposition a reçu jusqu'à elle :
    ``(année, cotisation)``, dans l'ordre des années."""
    volet = pensionne.volet(decalage)
    liquidation = volet.annee_liquidation
    return liquidation, [(annee, cotisation)
                         for annee, cotisation in sorted(volet.cotisations.items())
                         if annee <= liquidation and cotisation > 0.0]


def _rendements_des_cotisations(simulateur: SimulateurDeDonnees, pensionnes: list[Pensionne],
                                ) -> dict[tuple[int, int], float]:
    """Ce que l'indexation rend à une cotisation de chaque année jusqu'à
    chaque liquidation de la grille : ``{(année, liquidation): coefficient}``.

    L'indexation ne s'écrit qu'en JavaScript (``moteur/js/indexation.js``,
    note de décision 0007) : le coût la demande au pont, d'un seul lot pour
    toute sa grille, chaque couple une fois (:func:`~.pont.indexation`)."""
    from . import pont

    couples = sorted({(annee, liquidation)
                      for pensionne in pensionnes
                      for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1)
                      for liquidation, cotisations in [_cotisations_comptees(pensionne, decalage)]
                      for annee, _ in cotisations})
    rendus = pont.indexation([("coefficient", *couple) for couple in couples],
                             simulateur.parametres)
    return dict(zip(couples, rendus, strict=True))


def _capitaux_sous_la_variante(pensionne: Pensionne, facteur: Callable[[int], float],
                               rendement: Callable[[int, int], float]) -> tuple[float, ...]:
    """Ce que la masse salariale de la variante change au compte de la
    proposition de chaque cohorte, à sa liquidation (action 138, étape 7).

    Une cotisation de l'année ``a``, revalorisée jusqu'à la liquidation ``L``,
    gagne sous la variante ``facteur(L) / facteur(a)`` : la masse de la variante
    est celle du central multipliée, chaque année, par ce que la variante
    change à l'emploi. Le compte gagne la moyenne de ce rapport, pondérée par
    ce que chaque cotisation pèse dans le compte du central :
    ``rendement(a, L)``, ce que l'indexation lui a rendu
    (:func:`_rendements_des_cotisations`). La cohorte née
    ``decalage`` ans après la grille cotise et liquide ``decalage`` ans plus
    tard, sur le même profil : son compte est celui de la grille, même quand
    le droit de sa génération la fait partir une autre année (:func:`_departs`).
    Le diviseur ne bouge pas : la variante ne touche pas l'espérance de vie."""
    capitaux = []
    for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
        liquidation, cotisations = _cotisations_comptees(pensionne, decalage)
        poids = [(annee, cotisation * rendement(annee, liquidation))
                 for annee, cotisation in cotisations]
        total = somme_ordonnee(p for _, p in poids)
        if total <= 0.0:
            capitaux.append(1.0)
            continue
        arrivee = facteur(liquidation + decalage)
        capitaux.append(somme_ordonnee(
            p * arrivee / facteur(annee + decalage) for annee, p in poids) / total)
    return tuple(capitaux)


def _sous_la_demographie(simulateur: SimulateurDeDonnees, pensionnes: list[Pensionne],
                         population: Population) -> list[Pensionne]:
    """La grille sous une variante démographique.

    Sous la fécondité ou les migrations, les complétudes de ses cohortes
    refaites sur les arrivées tardives de la variante
    (:class:`CarrieresIncompletes`), qui ne changent que sous les migrations.
    La grille simulée, elle, ne change pas : la variante ne touche pas le
    diviseur, et ``memoire.cout`` la partage avec le central.

    Sous toute variante, l'espérance de vie comprise, le compte de la
    proposition porté à la masse salariale de la variante
    (:func:`_capitaux_sous_la_variante`) ; sa pension servie la suit aussi,
    par :meth:`RevalorisationServie.pour_la_proposition`. Les autres systèmes
    notionnels gardent l'indexation du central : la grille ne garde pas leurs
    cotisations."""
    demographie = population.demographie
    if demographie != "centrale" and any(p.completudes for p in pensionnes):
        carrieres = CarrieresIncompletes(simulateur.parametres.racine_donnees,
                                         demographie)
        pensionnes = [
            replace(pensionne, completudes=tuple(
                carrieres.completude(pensionne.generation + decalage)
                for decalage in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1)))
            if pensionne.completudes else pensionne
            for pensionne in pensionnes
        ]
    facteur = _facteur_emploi(simulateur, population)
    if facteur is None:
        return pensionnes
    rendements = _rendements_des_cotisations(simulateur, pensionnes)
    return [replace(pensionne, capitaux=_capitaux_sous_la_variante(
                pensionne, facteur, lambda annee, liquidation: rendements[annee, liquidation]))
            for pensionne in pensionnes]


def _grille_et_revalorisation(
        simulateur: SimulateurDeDonnees, population: Population,
        cas_types: tuple[CasType, ...], liquidation: str, naissances: str,
        grille_simulee: tuple[list[Pensionne], dict[str, int]] | None,
        indexation_liberale: IndexationLiberale | None,
        ) -> tuple[list[Pensionne], list[Pensionne], dict[str, int], RevalorisationServie]:
    """La grille d'une variante du coût, sous la démographie de sa pyramide
    puis sous celle du central, ses échecs, et la revalorisation de ce qu'elle
    sert : ce que :func:`calculer_cout` et :func:`comparer_au_cor` lisent tous
    deux."""
    pensionnes, echecs = (grille_simulee if grille_simulee is not None
                          else _pensionnes(simulateur, cas_types, liquidation))
    if naissances == NAISSANCES_TOUTE_L_ANNEE:
        pensionnes = _nees_toute_l_annee(simulateur, cas_types, pensionnes, liquidation)
    centraux = pensionnes
    pensionnes = _sous_la_demographie(simulateur, pensionnes, population)
    # La seconde règle d'indexation, construite une fois pour les deux régimes
    # de la page — les années publiées et la projection. Elle part de la plus
    # ancienne liquidation de la grille, parce qu'un coefficient ne se rattrape
    # pas : il se cumule depuis le départ en retraite.
    # Sous les conventions du COR, comme la grille (:func:`_pensionnes`).
    revalorisation = RevalorisationServie(
        simulateur.pour_la_projection(),
        min((p.annee_liquidation for p in pensionnes), default=HORIZON) - _DEMI_TRANCHE,
        HORIZON,
    )
    # Sous une variante démographique, la proposition se revalorise sur la
    # masse salariale de la variante, comme son compte (:func:`_sous_la_demographie`).
    facteur_emploi = _facteur_emploi(simulateur, population)
    if facteur_emploi is not None:
        revalorisation = revalorisation.pour_la_proposition(facteur_emploi)
    # Les pensions du scénario 6 sous une voie de l'indexation du programme,
    # sur la masse salariale de la variante s'il y en a une.
    if indexation_liberale is not None:
        revalorisation = indexation_liberale.appliquer(
            revalorisation, simulateur.pour_la_projection())
    return pensionnes, centraux, echecs, revalorisation


def comparer_au_cor(cout: Cout, simulateur: SimulateurDeDonnees, depenses: DepensesRetraite,
                    population: Population, comptes: ComptesRetraite | None = None,
                    cas_types: tuple[CasType, ...] = GRILLE_DU_COUT, *,
                    grille_simulee: tuple[list[Pensionne], dict[str, int]] | None = None,
                    tetes_par_poids: Callable[[list[Pensionne], Population],
                                              Callable[[int], dict[str, float]]] = _tetes_par_poids,
                    indexation_liberale: IndexationLiberale | None = None) -> Cout:
    """Ce coût, sa trajectoire suivie au mois de service pour se comparer au
    COR (:meth:`Avenir.parts_pib_champ_cor`, :meth:`Avenir.decomposition_service`).

    Elle se demande à part, et :func:`calculer_cout` ne la fait pas : elle
    prend autant de temps que lui, et seules la page Coût et les mesures de
    l'écart au COR la lisent. Les données et la grille sont celles que le coût
    a reçues ; ses options se lisent sur lui.
    """
    pensionnes, _, _, revalorisation = _grille_et_revalorisation(
        simulateur, population, cas_types, cout.liquidation, cout.naissances,
        grille_simulee, indexation_liberale)
    avenir = cout.avenir
    service: dict[int, ServiceAnnuel] = {}
    if pensionnes and all(p.calendrier or p.mois for p in pensionnes):
        servir = _service_comparable(
            simulateur, pensionnes, CohortesServies(population, simulateur.mortalite),
            revalorisation, _decomposition(comptes, simulateur), depenses,
            cas_types=cas_types, ponderation=cout.ponderation,
            effectifs=_effectifs_nationaux(simulateur, cout.ponderation, cas_types),
            tetes_par_poids=tetes_par_poids,
            comportements=(cas_types == GRILLE_DU_COUT and cout.ponderation == "effectifs"
                           and cout.liquidation == "droit"))
        service = {ligne.annee: servir(ligne.annee) for ligne in avenir.annees}
    # La masse du bilan est la base du modèle sans son ancrage ni la réversion.
    rapports = {ligne.annee: service[ligne.annee].masse * avenir.ancrage
                * ligne.facteur_reversion / ligne.base_modele
                for ligne in avenir.annees if ligne.annee in service}
    return replace(cout, avenir=replace(avenir, service=service, rapport_service=rapports))


def _effectifs_nationaux(simulateur: SimulateurDeDonnees, ponderation: str,
                         cas_types: tuple[CasType, ...]) -> EffectifsRetraites | None:
    """Les effectifs des caisses, que seule la grille nationale porte entiers."""
    return (simulateur.effectifs if ponderation == "effectifs"
            and cas_types == GRILLE_DU_COUT else None)


def _decomposition(comptes: ComptesRetraite | None,
                   simulateur: SimulateurDeDonnees) -> DecompositionDepense:
    """La dépense du COR par groupe de régimes : lue sur le disque sans compte,
    les ressources restant un ajout, qui ne corrige rien de ce qui précède."""
    return comptes.decomposition if comptes is not None else DecompositionDepense(
        simulateur.parametres.racine_donnees / "reference" / "macro")


def calculer_cout(simulateur: SimulateurDeDonnees, depenses: DepensesRetraite,
                  population: Population,
                  comptes: ComptesRetraite | None = None,
                  cas_types: tuple[CasType, ...] = GRILLE_DU_COUT,
                  ponderation: str = "effectifs",
                  liquidation: str = "droit",
                  assiette: AssietteActivite | None = None,
                  convention_recette: str = CONVENTION_ASSIETTE,
                  convention_reversion: str = CONVENTION_REVERSION_SUPPRIMEE,
                  grille_simulee: tuple[list[Pensionne], dict[str, int]] | None = None,
                  tetes_par_poids: Callable[[list[Pensionne], Population],
                                            Callable[[int], dict[str, float]]] = _tetes_par_poids,
                  naissances: str = NAISSANCES_EN_JANVIER,
                  indexation_liberale: IndexationLiberale | None = None,
                  ) -> Cout:
    """Le coût observé, les cinq contrefactuels, et la trajectoire jusqu'en 2070.

    Les années où le modèle ne sert AUCUNE pension — celles d'avant la première
    liquidation possible — sont écartées : un rapport y serait une division par
    zéro, et non un résultat.

    ``ponderation`` choisit ce que chaque cas type pèse : ``effectifs``, les
    retraités de sa caisse publiés par la DREES dans les masses de pensions et
    ses cotisants publiés par le COR dans les masses de cotisations, ou
    ``egale``, l'ancienne convention. Le second n'existe que pour mesurer ce
    que le premier a déplacé.

    ``liquidation`` choisit l'âge auquel chaque cas type part : ``droit``,
    celui que le droit de sa génération lui ouvre, ou ``absolu``, l'âge écrit
    dans la grille — le même pour toutes les générations. Le second n'existe,
    lui aussi, que pour mesurer ce que le premier a déplacé : c'est par lui
    qu'on lit, sans argumenter, ce que valait un modèle qui faisait liquider
    la génération 1940 à l'âge légal de 2023.

    ``convention_reversion`` dit ce que les scénarios notionnels font de la
    RÉVERSION, qu'aucun d'eux ne calcule : ``supprimee``, comme en Suède, et
    c'est le défaut parce que la réversion est un avantage non contributif de
    plus ; ou ``servie``, reconduite telle quelle comme en Italie. Le scénario
    1 la sert dans les deux cas. Ce n'est pas un réglage d'affichage : la
    réversion pèse un dixième de la masse versée.

    ``grille_simulee`` : ce que :func:`_pensionnes` rend pour ce simulateur,
    ces cas types et cette liquidation, déjà calculé. C'est l'essentiel du
    calcul, et il ne dépend d'aucune autre option : ``memoire.cout`` le garde
    d'une variante à l'autre. Sans lui, la grille se simule ici.

    ``comptes`` porte le second terme du bilan — les ressources. Il est
    facultatif : sans lui, tout ce qui précède est calculé à l'identique et le
    solde reste vide, ce qui est exactement l'état du dépôt avant que ces
    ressources n'existent.

    ``tetes_par_poids`` : ce qui donne, de la grille simulée et de la pyramide,
    les têtes qui divisent les caisses des retraités (:func:`_tetes_par_poids`).
    La grille large, dont chaque variante a sa pseudo-caisse, y substitue
    celles de ses caisses réelles (``scripts/grille_large.py``).

    ``naissances`` dit comment chaque cohorte compte l'année de son départ :
    ``janvier``, toute l'année, ses cas types nés en janvier comme la grille ;
    ou ``toute_l_annee``, née toute l'année, ses têtes au 31 décembre et ses
    masses au mois (:func:`_nees_toute_l_annee`). Le second n'existe que pour
    mesurer ce que le premier déplace (``scripts/cout_naissances.py``).

    ``indexation_liberale`` revalorise les pensions du scénario 6 sous l'une
    des voies de l'indexation du programme (:mod:`.indexation_programme`,
    action 186, chantier 5), à compter de la bascule ; ``None``, le défaut,
    garde la règle du modèle. Sous une crise de l'emploi, la population est
    celle de la trajectoire (:class:`~.indexation_programme.PopulationSousChoc`).
    """
    if indexation_liberale is not None:
        indexation_liberale.verifier(population)
    if convention_recette not in CONVENTIONS_RECETTE:
        raise ValueError(
            f"convention de recette inconnue : {convention_recette!r} "
            f"(attendu : {CONVENTIONS_RECETTE})"
        )
    if convention_reversion not in CONVENTIONS_REVERSION:
        raise ValueError(
            f"convention de réversion inconnue : {convention_reversion!r} "
            f"(attendu : {CONVENTIONS_REVERSION})"
        )
    # Avant la grille, et non après : son refus tombait au bout d'une minute.
    if ponderation not in PONDERATIONS:
        raise ValueError(f"pondération inconnue : {ponderation!r} (attendu : {PONDERATIONS})")
    if naissances not in NAISSANCES:
        raise ValueError(f"naissances inconnues : {naissances!r} (attendu : {NAISSANCES})")
    population.verifier_hypothese(simulateur.parametres.hypothese_esperance_vie)
    reversion_servie = convention_reversion == CONVENTION_REVERSION_SERVIE
    pensionnes, pensionnes_centraux, echecs, revalorisation = _grille_et_revalorisation(
        simulateur, population, cas_types, liquidation, naissances, grille_simulee,
        indexation_liberale)
    # Chaque génération pèse ses propres effectifs (:class:`CohortesServies`).
    cohortes = CohortesServies(population, simulateur.mortalite)
    tetes_grille = tetes_par_poids(pensionnes, cohortes)
    poids = _ponderation(simulateur, ponderation, cas_types, tetes=tetes_grille)
    poids_cotisants = _ponderation(simulateur, ponderation, cas_types, COTE_COTISANTS)
    macro = simulateur.macro
    annee_euros = simulateur.parametres.annee_euros_constants
    # Les poids des retraités, recalés sur la dépense de chaque groupe du COR :
    # tout ce qui suit en hérite, la garantie comme la trajectoire. L'ancienne
    # convention, qui n'existe que pour mesurer, reste telle quelle.
    effectifs = _effectifs_nationaux(simulateur, ponderation, cas_types)
    if ponderation == "effectifs":
        poids = _poids_par_groupe(
            poids, pensionnes, cohortes, revalorisation,
            _decomposition(comptes, simulateur), depenses, effectifs)

    # La garantie vieillesse ne se lit pas sur la grille mais sur la
    # distribution des pensions ; la grille dit seulement de combien cette
    # distribution bouge. Calée une fois, l'année de l'enquête.
    garantie = _garantie_distribution(simulateur, pensionnes, cohortes, poids,
                                      revalorisation)

    lignes: list[CoutAnnuel] = []
    for annee in depenses.annees():
        masses, vivants, tetes = _masses(pensionnes, cohortes, annee, poids(annee),
                                         revalorisation)
        if masses["actuel"] <= 0.0:
            continue
        observee = depenses.depense(annee)
        coefficient = macro.coefficient_prix(annee, annee_euros)
        part_derives = depenses.part_droits_derives(annee)
        part_repartition = depenses.part_repartition(annee)
        projetee = garantie.chiffrer(masses, tetes)
        lignes.append(CoutAnnuel(
            annee=annee,
            observee=observee,
            coefficient_constants=coefficient,
            part_pib=depenses.part_pib(annee),
            rapports=_rapports(masses, projetee,
                               observee * part_repartition * coefficient, part_derives),
            garantie=projetee,
            pensionnes=vivants,
            part_derives=part_derives,
            reversion_servie=reversion_servie,
            reforme_en_vigueur=annee >= simulateur.parametres.annee_bascule,
            part_repartition=part_repartition,
        ))

    fiabilite = min(
        (depenses.fiabilite(ligne.annee) for ligne in lignes),
        default=Fiabilite.ESTIMEE,
    )
    avenir = _avenir(pensionnes, depenses, population, simulateur, poids,
                     revalorisation, reversion_servie, poids_cotisants, garantie,
                     comptes, pensionnes_centraux, effectifs)
    # Les années observées gardent la réversion comme la trajectoire ; celles
    # qu'elle ne couvre pas, d'avant ses ventilations, la servent entière
    # avant la bascule (:func:`_garder_les_reversions`).
    gardees = {ligne.annee: ligne.part_reversion_gardee for ligne in avenir.annees}
    for ligne in lignes:
        ligne.part_reversion_gardee = gardees.get(
            ligne.annee, 1.0 if ligne.annee < simulateur.parametres.annee_bascule else 0.0)
    # La TVA à taux unique que la proposition affecte à sa retraite : lue ici
    # plutôt que passée, pour que tout appelant la reçoive — elle est un terme
    # de la proposition, pas un réglage de page.
    tva = AssietteTva(simulateur.parametres.racine_donnees)
    # La recette hors du travail de la proposition, son point de taxe sur la
    # valeur du terrain (décisions 80 et 81 du programme), et la part de TVA qui va
    # déjà aux retraites, sous la variante où elle la garde.
    tva_gardee = (TvaGardee(simulateur.parametres.racine_donnees)
                  if simulateur.parametres.tva_des_retraites_gardee else None)
    lvt_retraites = TaxeTerrain(simulateur.parametres.racine_donnees).part_pib(
        simulateur.parametres.taux_lvt_retraites, simulateur.parametres.taux_lvt,
        simulateur.parametres.rendement_locatif_terrain)
    a_part = CotisationsAPart(simulateur.parametres.racine_donnees,
                              simulateur.parametres.taux_cotisation_liberal)

    def bilan(derive: bool) -> Solde:
        return _solde(
            avenir, comptes, depenses.pib.derniere_annee, assiette,
            simulateur.parametres.taux_cotisation_liberal,
            simulateur.parametres.annee_bascule, convention_recette,
            depenses, reversion_servie,
            tva.recette_supplementaire(simulateur.parametres.taux_tva_liberal),
            derive=derive, tva_gardee=tva_gardee, lvt_retraites=lvt_retraites, a_part=a_part,
        ) if comptes is not None and avenir.annees else Solde()

    solde = bilan(derive=False)
    # Seconde lecture de la fourchette : le bilan, si l'écart au COR tenait
    # tout entier au système actuel. Gratuite : aucune pension n'est resimulée.
    solde_derive = bilan(derive=True)
    dette_publique = comptes.dette_publique if comptes is not None else None
    return Cout(
        annees=lignes,
        avenir=avenir,
        solde=solde,
        dette=calculer_dette(solde, avenir, simulateur.courbe_taux,
                             dette_publique=dette_publique),
        solde_derive=solde_derive,
        dette_derive=calculer_dette(solde_derive, avenir, simulateur.courbe_taux,
                                    dette_publique=dette_publique),
        annee_euros=annee_euros,
        generations=generations(),
        echecs=echecs,
        ponderation=ponderation,
        liquidation=liquidation,
        naissances=naissances,
        convention_recette=convention_recette,
        poids=poids(depenses.derniere_annee),
        poids_cotisants=poids_cotisants(depenses.derniere_annee),
        # Le contrefactuel ne peut jamais valoir mieux qu'« estimé » : la
        # dépense observée est certifiée, le rapport qui la corrige ne l'est
        # pas et ne peut pas l'être — aucune institution ne publie ce qu'un
        # système qui n'a pas existé aurait coûté.
        fiabilite=min(fiabilite, Fiabilite.ESTIMEE),
    )
