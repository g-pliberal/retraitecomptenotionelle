"""La fiche de paie : coût du travail, salaire brut, salaire net.

Tout le reste du dépôt calcule des PENSIONS. Ce module calcule ce qui se passe
AVANT — ce qu'un actif touche pendant qu'il cotise —, et il n'existe que pour
une raison : une réforme qui change le taux de cotisation retraite change le
salaire net, et personne ne le chiffre jamais.

LES TROIS MONTANTS, ET CE QUI LES SÉPARE
----------------------------------------
    coût du travail = brut + cotisations patronales − réduction générale
    salaire net     = brut − cotisations salariales − CSG − CRDS

Le premier est ce que l'emploi coûte à l'employeur ; le dernier est ce qui
tombe sur le compte du salarié. Entre les deux, l'écart vaut aujourd'hui près
de la moitié du coût du travail, et la retraite en est le premier poste.

CE QUE CE MODULE NE DÉCIDE PAS, ET QUI EST ÉCRIT DANS LES DONNÉES
------------------------------------------------------------------
Les taux sont dans ``legislation/prelevements_remuneration.yaml`` pour tout ce
qui n'est pas la retraite, et dans les fiches de régime pour ce qui l'est :
la fiche de paie et le compte notionnel lisent donc la même grandeur au même
endroit, et ne peuvent pas diverger.

L'INCIDENCE : CE QUE L'EMPLOYEUR NE VERSE PLUS, LE SALARIÉ LE REÇOIT
--------------------------------------------------------------------
Une cotisation patronale n'apparaît pas sur la fiche de paie, et pourtant elle
est prélevée sur le travail du salarié : c'est du salaire différé, versé à une
caisse plutôt qu'à lui. La question — qui la supporte vraiment ? — a une
réponse à peu près consensuelle en économie du travail à long terme : le
salarié, par un salaire brut plus bas que ce que l'employeur aurait consenti.

Le module retient donc, **quand l'employeur est connu**, l'incidence intégrale
au salarié, et il la calcule au lieu de la postuler : le COÛT DU TRAVAIL est
tenu fixe — c'est ce que l'employeur a budgété pour ce poste, et aucune réforme
des retraites ne le change —, et le salaire brut est celui qui l'épuise sous les
nouveaux taux. Le net s'en déduit. C'est ce que veut dire « réduire l'écart
entre le net et le brut » : la baisse du prélèvement remonte dans le brut, puis
dans le net.

C'est une HYPOTHÈSE, la plus favorable à une baisse de cotisation, et le site
l'écrit là où il affiche le chiffre. La lecture prudente — seule la part
salariale bouge, l'employeur garde son économie — donne à peu près la moitié
du gain ; c'est :data:`Incidence.ASSIETTE`, et ce n'est pas qu'une variante de
confort : c'est la SEULE lecture disponible pour les statuts dont l'employeur
ne verse pas un prix du travail. Voir « quatre profils » plus bas.

LE PARTAGE DES 18 %, ET POURQUOI IL N'EST PAS ANODIN
-----------------------------------------------------
La proposition fixe un taux unique de 18 %, « salariale et patronale
additionnées », et ne dit pas qui porte quoi. **Le programme a tranché le
20 septembre 2026 : la part PATRONALE ne bouge pas, et toute la baisse va au
salarié.** Un salarié du privé verse aujourd'hui 11,31 points sur sa fiche et
son employeur 16,67, soit 27,98 en tout ; la proposition en prélève 23, dont
l'employeur garde les mêmes 16,67 et l'assuré ne porte plus que **6,33**. Les
18 % et les 5 % capitalisés suivent la même clé : 4,95 + 1,38 pour l'assuré,
13,05 + 3,62 pour l'employeur.

Le partage a été MESURÉ avant d'être choisi — ``proposition/scripts/partage_taux_unique.py``
met les quatre partages possibles en regard, et l'action 56 de la feuille de
route en tire la décision. Ce qui l'emporte tient en trois traits. La baisse
arrive **le lendemain** de la réforme, en entier, sans rien supposer de ce
qu'un employeur rendra : +182 € par mois au salaire moyen, +91 € au SMIC. Elle
ne **fuit pas** : le brut ne bouge pas, donc ni la CSG ni les autres branches
ne grossissent avec lui, là où une baisse de la part patronale leur en laisse
le quart en remontant. Et le **coût du travail bouge peu** : au SMIC, il monte
de 66 € par mois au jour 1, parce que la part patronale du pilier capitalisé
est hors du périmètre de la réduction générale et que l'employeur la verse
pour de bon ; la hausse diminue à mesure que la réduction s'éteint — 48 € à
1,2 SMIC, 30 € à 1,5, 12 € à 2 — et devient une baisse à 3 SMIC. Ce
paragraphe disait « à tous les niveaux sauf un » jusqu'au 23 septembre 2026.

Ce qu'il ne fait pas, et qu'il faut dire : il ne fait pas monter le salaire
BRUT, donc ni le crédit au compte ni les droits assis sur le brut. Le partage
inverse — toute la baisse à l'employeur — le ferait monter de 2,9 %, au prix
d'une hypothèse d'incidence, de plusieurs années d'attente, de rien du tout au
SMIC, et de 90 € de net par mois de moins une fois le long terme atteint.

Le dépôt a partagé **moitié-moitié** jusqu'au 20 septembre 2026, faute d'avoir
mesuré : ce partage faisait MONTER la part salariale, de 11,31 à 11,50 points,
et la fiche de paie du lendemain baissait de 7 € par mois au salaire moyen.

Les cinq points de capitalisation VOLONTAIRE ne sont pas sur la fiche de paie
du tout. Personne ne les impose, donc personne ne les prélève : la fiche de la
proposition s'arrête aux 23 points imposés, et son net est le net PLEIN. Ce que
l'assuré place ensuite sur un compte à son nom est un PLACEMENT pris sur ce
net, décidé seul, porté seul — et le coût du travail ne bouge pas quand il le
fait. Le modèle le chiffre à côté (:attr:`AnneeComparee.epargne_volontaire`),
sur la même assiette que le pilier, parce que la pension du scénario 6 le
compte : c'est la convention de comparaison à 28 % cotisés, et le site doit
pouvoir écrire ce qu'elle coûte sans la faire passer pour une retenue.

On attendrait ce partage sans effet sous l'incidence intégrale : à coût du
travail donné, ce qui n'est pas versé à une caisse est versé au salarié, quel
que soit le nom de la ligne. C'est FAUX, et les tests l'ont montré. Le partage
déplace le salaire net, pour deux raisons qui n'ont rien à voir l'une avec
l'autre :

1. **La CSG et la CRDS sont assises sur le BRUT**, non sur le coût du travail.
   Faire porter un point à l'employeur plutôt qu'au salarié rétrécit le brut,
   donc leur assiette, donc leur montant. Dix points déplacés valent un point
   de net. L'algèbre est courte : à coût C fixé, le net vaut
   ``C − brut × (taux total + autres patronaux + CSG-CRDS)``, et le brut, lui,
   décroît quand la part patronale grossit.
2. **La réduction générale n'efface que des cotisations PATRONALES.** En deçà
   de trois SMIC, plus la part patronale est grosse, plus l'allègement l'est,
   plus il reste de coût du travail à verser en salaire.

Les deux jouent dans le même sens, et fort : au salaire moyen comme à quatre
SMIC, faire porter les 23 points imposés entièrement à l'employeur plutôt qu'au
salarié vaut plusieurs milliers d'euros de net par an — mais au long terme
seulement, et amputés de ce que la CSG et les autres branches reprennent en
chemin. ``part_salariale_taux_unique`` rend le partage réglable, et deux tests
fixent les deux mécanismes.

C'est, au passage, un résultat sur le système actuel plus que sur la
proposition : notre droit fait dépendre le salaire net de la FRONTIÈRE entre
part salariale et part patronale, alors que cette frontière ne change rien à
ce que le travail coûte ni à ce qu'il rapporte au système.

Sous :data:`Incidence.ASSIETTE`, le partage cesse d'être neutre pour une raison
plus simple encore, et plus brutale : seule la part salariale est comptée, donc
déplacer un point vers l'employeur le fait disparaître de la fiche.

LA RÉDUCTION GÉNÉRALE, ET POURQUOI ELLE NE PEUT PAS ÊTRE IGNORÉE
-----------------------------------------------------------------
Depuis le 1er janvier 2026, la réduction générale dégressive unique annule au
niveau du SMIC la TOTALITÉ des cotisations patronales de son périmètre — son
coefficient maximal, 40,21 %, est exactement la somme de ces taux — et
s'éteint à trois SMIC. Deux conséquences, et la seconde est un résultat :

1. Sans elle, le coût du travail d'un salarié au SMIC serait surestimé de plus
   d'un quart.
2. **Au voisinage du SMIC, baisser la cotisation retraite de l'employeur ne
   rend rien**, parce qu'il n'en versait déjà plus. La loi le dit : le
   coefficient maximal est fixé « dans la limite de la somme des taux des
   cotisations et contributions incluses dans le périmètre ». Le modèle refait
   donc l'addition au lieu de figer le chiffre — un allègement ne peut pas
   alléger une cotisation qui n'existe plus. Le gain d'une baisse de cotisation
   est ainsi nul au SMIC, et croît jusqu'à trois SMIC.

   C'est l'inverse de ce qu'un tract dirait, et c'est le genre de chose qu'un
   modèle sert à trouver.

À QUI CE MODULE S'APPLIQUE : QUATRE PROFILS
--------------------------------------------
Il n'en a longtemps décrit qu'un — le salarié du privé —, et le site n'affichait
rien aux autres statuts. Il en décrit quatre, et le découpage n'est PAS celui
des familles de statut : c'est celui de ce que l'on sait de l'employeur.

``salarie_prive``
    L'employeur verse les cotisations du régime général et de la complémentaire,
    que la fiche du régime porte en totalité. La famille ``prive``, et les
    statuts de la famille ``special`` que la fermeture des régimes spéciaux a
    versés au régime général — l'agent SNCF, l'agent RATP, le mineur, le clerc
    de notaire —, ou qui y sont depuis l'origine : le personnel navigant. La CEG
    et la CET n'y sont dues qu'aux affiliés de l'Agirc-Arrco (``Poste.due_avec``).
``salarie_ircantec``
    Même chose, mais la complémentaire est l'Ircantec : la CEG, la CET et
    l'APEC, qui sont des contributions de l'Agirc-Arrco, ne sont pas dues. C'est
    l'agent non titulaire de la fonction publique.
``agent_seul``
    La fiche du régime ne porte QUE la retenue de l'agent, parce que ce que
    verse son employeur est un taux d'ÉQUILIBRE et non un prix du travail. Le
    fonctionnaire titulaire, le militaire, le marin, l'artiste de l'Opéra.
``independant``
    Pas d'employeur du tout : la cotisation est intégralement personnelle, et
    l'assiette n'est pas un salaire mais un revenu professionnel.

LA DÉCISION QUI N'EST PAS MÉCANIQUE : LE COÛT DU TRAVAIL D'UN FONCTIONNAIRE
----------------------------------------------------------------------------
La contribution de l'employeur public est un TAUX D'ÉQUILIBRE — 82,28 % du
traitement en 2026 pour l'État, 126,07 % de la solde de ses militaires,
37,65 % pour la CNRACL, voir ``legislation/contribution_employeur_public.csv``
et ``legislation/contribution_employeur_militaires.csv``. Il est fixé pour que le
compte d'affectation spéciale « Pensions » tombe juste, c'est-à-dire pour payer
les pensions d'aujourd'hui, et non parce que l'agent acquerrait 82 % de son
traitement en droits nouveaux.

L'appeler « coût du travail » et poser dessus l'incidence intégrale donnerait un
gain absurde : la baisse de 82,28 % à 11,50 % se lirait comme une augmentation
de salaire de soixante-dix points, alors que la dette de pensions que cette
contribution finance reste à payer. Tenir le traitement FIXE, à l'inverse, ne
rendrait rien du tout, comme si le taux d'équilibre n'avait jamais rien coûté à
l'employeur public : or c'est de l'argent public que la proposition libère.

Le module a longtemps retenu la seconde branche. Il retient depuis le
20 septembre 2026 la troisième, qui n'est pas un compromis mais une DÉCISION :
**la moitié de ce que l'employeur cesse de verser remonte dans le traitement,
l'autre moitié paie la dette de pensions déjà promises.** C'est
:data:`Incidence.PARTAGEE`, et ``Parametres.part_rendue_aux_salaires`` porte le
partage — à zéro, on retrouve exactement l'ancienne convention, ce qu'un test
vérifie. La ligne « coût du travail » reste absente : un taux d'équilibre n'est
toujours pas un prix du travail, et l'afficher comme tel dirait le contraire de
ce que ce partage suppose.

**Sauf ce qui payait des départs anticipés : l'État le garde en entier.**
Décision du 24 septembre 2026. Le taux d'équilibre de l'État paie aussi les
pensions servies avant l'âge de droit commun, aux catégories actives et
surtout aux militaires, et la proposition supprime ces départs. En rendre la
moitié à la solde aurait augmenté le militaire d'autant plus qu'il perdait un
avantage non contributif. Or ce qui n'est pas contributif se finance par
l'impôt, pas plus par le salaire que par le compte : seul le reste se partage. La part gardée est ``departs_anticipes`` : le poste
« avantages professionnels » du tableau n° 15 de la Cour des comptes
(``legislation/contribution_etat_retraite_seule.csv``), 33,8 points de la solde
d'un militaire et 1,5 point du traitement d'un civil en 2025, pris les autres
années dans la même proportion du taux versé que la part « retraite seule » du
compte. Les autres employeurs publics n'ont pas de décomposition : rien n'y est
gardé.

Le traitement d'un fonctionnaire d'État monte ainsi d'un quart sans primes,
d'un cinquième à un cinquième de primes, sur lesquelles l'État ne verse aucun
taux d'équilibre. C'est beaucoup, et deux réserves l'accompagnent dans
``docs/limites.md`` : la pension, elle, reste calculée sur le revenu de la
carrière et non sur ce traitement-là ; et le partage est un état d'arrivée, pas
un calendrier.

``independant`` tient l'assiette fixe, et ce n'est pas une hypothèse : il n'y a
pas d'employeur, donc rien à répercuter.

CE QUE PORTE LA FICHE D'UN AGENT PUBLIC
---------------------------------------
Sa rémunération entière : son traitement, ses primes et, depuis 2018,
l'indemnité compensatrice de la hausse de la CSG (décret n° 2017-1889), que la
ligne de carrière ne porte pas et que la fiche ajoute, calculée sur la carrière
(:func:`indemnites_de_la_carriere`). La retenue pour pension ne prend que le
traitement ; la RAFP, les primes et l'indemnité, dans la limite de 20 % du
traitement, 5 % à l'agent et 5 % à l'employeur, et la proposition la garde, une
réforme de la répartition ne l'atteignant pas. Le taux d'équilibre de
l'employeur public, enfin, est une part du traitement seul. Les trois depuis le
10 octobre 2026 (action 138, étape 12) : la fiche ne prélevait pas la RAFP,
n'ajoutait pas l'indemnité, et asseyait le taux d'équilibre sur les primes
aussi.

``profil_de_la_fiche`` choisit le profil ; ``fiche_de_paie_possible`` dit si le
statut est couvert ; le site n'affiche rien quand il ne l'est pas, et dit
pourquoi.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from pathlib import Path

from .calendrier import DateMois
from .donnees.chargement import Fiabilite, charger_yaml
from .donnees.forfaits_verses import charger_forfaits_verses
from .donnees.indemnite_csg import charger_indemnite_csg
from .donnees.macro import REGIME_DE_MAYOTTE
from .donnees.prelevements_historiques import FAMILLE_PAR_DEFAUT, famille_de_la_fiche
from .donnees.primes import charger_primes_soumises
from .donnees.regimes import (ContributionsEmployeurPubliques, PartRetraiteSeuleEtat,
                              charger_classes_cotisation)
from .donnees.taux_verses import charger_taux_verses
from .restitution import points_csg_rendus
from .somme import somme_ordonnee

#: Heures d'un temps plein sur une année : 35 heures sur 52 semaines. Sert à
#: convertir le SMIC horaire — la seule forme que le dépôt publie — en SMIC
#: annuel, qui est la référence de la réduction générale.
HEURES_ANNUELLES_TEMPS_PLEIN = 1820.0

#: Familles de statuts auxquelles la fiche de paie s'applique. Voir le
#: docstring du module : quatre profils, et le découpage n'est pas celui-ci.
#: Restent dehors ``agricole`` — dont les taux hors retraite sont ceux de la
#: MSA, qui ne sont pas ceux du régime général —, ``outre_mer``, dont chaque
#: collectivité a sa propre caisse, ``elus``, dont l'indemnité n'est pas un
#: salaire, et ``hors_emploi``, qui ne cotise pas.
FAMILLES_COUVERTES = frozenset({"prive", "public", "special", "independant"})


class Incidence(str, Enum):
    """Ce que le modèle tient FIXE quand il compare deux systèmes.

    * ``COUT_DU_TRAVAIL`` — l'employeur a budgété un coût pour ce poste, et ce
      qu'il ne verse plus en cotisations, il le verse en salaire. Le brut est
      recalculé par dichotomie. C'est l'incidence intégrale, la plus favorable
      à une baisse de cotisation.
    * ``ASSIETTE`` — le brut, le traitement ou le revenu professionnel ne bouge
      pas, et seule la part de l'assuré change. Lecture prudente, et la seule
      disponible quand il n'y a pas d'employeur.
    * ``PARTAGEE`` — la MOITIÉ de ce que l'employeur ne verse plus remonte dans
      l'assiette, l'autre moitié paie la dette qu'il finançait. C'est la
      décision du 20 septembre 2026 pour la contribution d'équilibre de l'État,
      et la seule des trois qui ne soit ni une hypothèse d'économiste ni un
      refus de trancher : elle dit à quoi sert l'argent.

      L'incidence intégrale prêterait au fonctionnaire les soixante-dix points
      que l'État cesse de verser, comme s'ils avaient été son salaire différé ;
      or ils payaient les pensions d'aujourd'hui, et ces pensions restent à
      payer. L'incidence sur l'assiette ne lui en rendrait aucun, comme si le
      taux d'équilibre n'avait jamais rien coûté à son employeur ; or c'est de
      l'argent public que la proposition libère. Le partage tranche entre les
      deux au lieu de choisir un bord.
    """

    COUT_DU_TRAVAIL = "cout_du_travail"
    ASSIETTE = "assiette"
    PARTAGEE = "partagee"


@dataclass(frozen=True)
class Segment:
    """Un taux, appliqué à la part du revenu comprise entre deux bornes.

    Les bornes sont exprimées en PLAFONDS ANNUELS de la Sécurité sociale, comme
    les fiches de régime les écrivent ; ``haut_en_plafonds`` à ``None`` signifie
    « sans limite ».

    Des segments peuvent se RECOUVRIR, et c'est voulu : la cotisation vieillesse
    déplafonnée porte sur la totalité du salaire par-dessus la cotisation
    plafonnée, comme la contribution d'équilibre technique. Une forme cumulative
    — « jusqu'à tant de plafonds » — ne saurait pas les représenter, et c'est
    pour cela que celle-ci est explicite.

    Une borne que le régime fixe en euros — le plafond propre du RCI de 2013 à
    2024, les tranches de la CNBF et de la CARPIMKO, que la caisse n'indexe
    pas : ``PeriodeRegime.bornes_en_euros`` — prime sur celle en plafonds :
    ``bas_euros``, ``haut_euros``, en euros ANNUELS, comme le plafond que la
    fiche reçoit.

    ``facteur`` : l'assiette du segment, en multiple du revenu de la fiche,
    quand elle n'est pas le revenu — les commissions de l'agent général, les
    produits de l'office du notaire (``assiette_facteur_revenu``). Les bornes
    portent sur elle, comme au compte : c'est l'assiette qui est plafonnée,
    non le revenu.
    """

    bas_en_plafonds: float
    haut_en_plafonds: float | None
    taux: float
    bas_euros: float | None = None
    haut_euros: float | None = None
    facteur: float = 1.0


def _montant(segments: tuple[Segment, ...], assiette: float,
             plafond_annuel: float) -> float:
    """Somme des taux appliqués segment par segment à une assiette."""
    total = 0.0
    for segment in segments:
        if segment.taux == 0.0:
            continue
        sienne = assiette * segment.facteur
        bas = (segment.bas_en_plafonds * plafond_annuel
               if segment.bas_euros is None else segment.bas_euros)
        if segment.haut_euros is not None:
            haut = min(sienne, segment.haut_euros)
        elif segment.haut_en_plafonds is None:
            haut = sienne
        else:
            haut = min(sienne, segment.haut_en_plafonds * plafond_annuel)
        if haut > bas:
            total += (haut - bas) * segment.taux
    return total


@dataclass(frozen=True)
class Classe:
    """Une classe d'un barème qui appelle un MONTANT selon le revenu : le
    revenu de la fiche jusqu'où elle vaut, en euros de l'année (``None`` pour
    la dernière), et ce qu'elle appelle."""

    revenu_maximum: float | None
    montant: float


def _montant_de_la_classe(classes: tuple[Classe, ...], revenu: float) -> float:
    """Le montant de la classe où tombe le revenu, celui de la dernière
    au-delà de toutes ; zéro sans barème."""
    for classe in classes:
        if classe.revenu_maximum is None or revenu <= classe.revenu_maximum:
            return classe.montant
    return classes[-1].montant if classes else 0.0


def _forfait(part: float, brut: float, plafond_annuel: float) -> float:
    """Un forfait en part du plafond annuel : la complémentaire santé. Rien
    sur un revenu nul, qui n'est pas un emploi."""
    if part == 0.0 or brut <= 0:
        return 0.0
    return part * plafond_annuel


def _tranches(lignes) -> tuple[Segment, ...]:
    """Convertit la forme CUMULATIVE des données — commode à écrire — en segments.

    ``[{jusqu_en_plafonds: 1, taux: a}, {jusqu_en_plafonds: null, taux: b}]``
    devient ``[(0 → 1, a), (1 → ∞, b)]``.
    """
    segments: list[Segment] = []
    bas = 0.0
    for ligne in lignes or []:
        haut = (None if ligne.get("jusqu_en_plafonds") is None
                else float(ligne["jusqu_en_plafonds"]))
        segments.append(Segment(bas, haut, float(ligne["taux"])))
        if haut is None:
            break
        bas = haut
    return tuple(segments)


@dataclass(frozen=True)
class BaremeProgressif:
    """Un taux qui dépend du NIVEAU de l'assiette, et porte sur sa totalité.

    C'est la forme qu'a prise la loi pour les indépendants, et elle n'est pas
    celle d'un barème par tranches : « le taux de base de la cotisation
    d'assurance maladie et maternité des travailleurs indépendants fait l'objet
    d'une réduction lorsque le montant annuel de leur assiette de cotisations
    est inférieur à trois fois la valeur annuelle du plafond » (D. 621-2). Le
    taux réduit s'applique alors à TOUT le revenu, et non à la seule fraction
    comprise entre deux paliers — une modélisation par tranches marginales
    donnerait un montant tout autre.

    Entre deux paliers, le taux est interpolé linéairement, exactement comme les
    formules de l'article l'écrivent. En deçà du premier palier, c'est le taux
    de ce palier. Au-delà de ``jusqu_en_plafonds``, ce barème ne s'applique plus
    et les tranches du poste reprennent la main : la continuité au raccord est
    une propriété du droit, et un test l'exige.
    """

    jusqu_en_plafonds: float
    #: Couples (borne en plafonds, taux atteint à cette borne), triés.
    paliers: tuple[tuple[float, float], ...]

    def taux(self, assiette_en_plafonds: float) -> float:
        """Le taux applicable à la totalité de l'assiette, à ce niveau."""
        if not self.paliers:
            return 0.0
        premier_seuil, premier_taux = self.paliers[0]
        if assiette_en_plafonds <= premier_seuil:
            return premier_taux
        precedent_seuil, precedent_taux = self.paliers[0]
        for seuil, taux in self.paliers[1:]:
            if assiette_en_plafonds <= seuil:
                largeur = seuil - precedent_seuil
                if largeur <= 0:
                    return taux
                part = (assiette_en_plafonds - precedent_seuil) / largeur
                return precedent_taux + part * (taux - precedent_taux)
            precedent_seuil, precedent_taux = seuil, taux
        return precedent_taux


def _progressif(contenu) -> BaremeProgressif | None:
    if not contenu:
        return None
    paliers = tuple(
        (float(palier["en_plafonds"]), float(palier["taux"]))
        for palier in sorted(contenu["paliers"],
                             key=lambda p: float(p["en_plafonds"]))
    )
    return BaremeProgressif(
        jusqu_en_plafonds=float(contenu["jusqu_en_plafonds"]),
        paliers=paliers,
    )


@dataclass(frozen=True)
class Poste:
    """Un prélèvement, avec ses deux barèmes."""

    code: str
    libelle: str
    #: Finance-t-il la retraite ? Vrai pour la CEG et la CET, que les fiches
    #: de régime ne portent pas parce qu'elles n'acquièrent aucun droit. Faux
    #: pour l'APEC, que l'Agirc-Arrco recouvre avec elles mais qui finance le
    #: service de l'emploi des cadres : un scénario qui remplace la retraite
    #: la laisse en place.
    retraite: bool
    #: Entre-t-il dans le périmètre de la réduction générale (L. 241-13) ?
    dans_la_reduction_generale: bool
    salarie: tuple[Segment, ...]
    employeur: tuple[Segment, ...]
    #: Taux patronal retenu DANS le périmètre de la réduction générale quand il
    #: diffère du taux appelé : l'AT-MP n'y entre qu'à hauteur de l'arrêté que
    #: vise le I de l'article L. 241-13. ``None`` = le taux appelé lui-même.
    taux_dans_la_reduction: float | None = None
    #: Dû par les seuls cadres (APEC).
    cadres_seulement: bool = False
    #: Dû seulement si la rémunération dépasse un plafond, mais assis alors sur
    #: la totalité du salaire (CET).
    due_au_dela_de_un_plafond: bool = False
    #: Réduction du taux SALARIAL en deçà d'un certain revenu, applicable à la
    #: totalité de l'assiette. Propre aux indépendants ; ``None`` ailleurs.
    progressif: BaremeProgressif | None = None
    note: str = ""
    #: Les familles d'indépendants qui le doivent, quand il n'est pas celui de
    #: tous (``famille_de_la_fiche`` : l'artisan, le commerçant, le libéral,
    #: l'avocat) : l'indemnité journalière de chacun. ``None`` = toutes.
    familles: frozenset[str] | None = None
    #: La première année où il est dû : la complémentaire santé, depuis le
    #: 1er janvier 2016 (L. 911-7). ``None`` = toujours.
    depuis: int | None = None
    #: La dernière année où il est dû, quand un décret en change le taux : un
    #: second poste du même code prend la suite (``depuis``). ``None`` = toujours.
    jusqu_en: int | None = None
    #: Un montant fixe, en part du plafond ANNUEL, salarié et employeur, au
    #: lieu de taux : la complémentaire santé. Il s'ajoute aux segments.
    forfait_salarie: float = 0.0
    forfait_employeur: float = 0.0
    #: La saisie peut-elle en dire le montant (``Parametres.mutuelle_mensuelle``) ?
    reglable_par_la_saisie: bool = False
    #: Sa part patronale entre-t-elle dans l'assiette de la CSG et de la CRDS,
    #: sans abattement (L. 136-1-1) ? La complémentaire santé, la prévoyance.
    dans_l_assiette_csg: bool = False
    #: Les régimes dont l'un, dans le bloc retraite, le rend dû : la CEG et la
    #: CET, contributions de l'Agirc-Arrco, que ne doit pas qui a une autre
    #: complémentaire, ou aucune. Vide = dû quels que soient les régimes.
    due_avec: frozenset[str] = frozenset()

    def ecarte_par(self, bloc) -> bool:
        """Le bloc retraite manque-t-il des régimes qui le rendent dû ?"""
        return bool(self.due_avec) and not any(
            composante.code in self.due_avec for composante in bloc.composantes)

    def du(self, brut: float, plafond_annuel: float, cadre: bool,
           famille: str | None = None, annee: int | None = None) -> bool:
        """Le poste est-il dû ? ``famille`` : celle de la fiche, celle que
        ses régimes ne rangent ailleurs à défaut (``FAMILLE_PAR_DEFAUT``) ;
        ``annee`` : celle de la fiche, que ``depuis`` et ``jusqu_en`` bornent."""
        if self.depuis is not None and annee is not None and annee < self.depuis:
            return False
        if self.jusqu_en is not None and annee is not None and annee > self.jusqu_en:
            return False
        if (self.familles is not None
                and (famille or FAMILLE_PAR_DEFAUT) not in self.familles):
            return False
        if self.cadres_seulement and not cadre:
            return False
        if self.due_au_dela_de_un_plafond and brut <= plafond_annuel:
            return False
        return True

    def montant_salarie(self, assiette: float, plafond_annuel: float) -> float:
        """Ce que l'assuré supporte, barème progressif compris."""
        if (self.progressif is not None
                and assiette < self.progressif.jusqu_en_plafonds * plafond_annuel):
            return self.progressif.taux(assiette / plafond_annuel) * assiette
        return _montant(self.salarie, assiette, plafond_annuel)


@dataclass(frozen=True)
class AssietteAbattue:
    """L'abattement de l'assiette sociale d'un travailleur indépendant.

    Pour les périodes courant à compter du 1er janvier 2025, l'assiette de ses
    cotisations et de sa CSG est son revenu d'activité avant cotisations,
    diminué de 26 %, l'abattement ne descendant pas sous 1,76 % du plafond de
    la sécurité sociale ni ne passant 130 % (L. 136-3, III ; D. 136-5). Avant,
    pas d'abattement : l'assiette est le revenu professionnel.
    """

    depuis: int
    taux: float
    plancher_en_plafonds: float
    plafond_en_plafonds: float

    def abattement(self, revenu_brut: float, plafond_annuel: float) -> float:
        return min(max(self.taux * revenu_brut, self.plancher_en_plafonds * plafond_annuel),
                   self.plafond_en_plafonds * plafond_annuel)

    def assiette(self, revenu_brut: float, plafond_annuel: float, annee: int) -> float:
        """L'assiette d'un revenu brut, jamais négative : un revenu sous le
        plancher n'a pas d'assiette à abattre."""
        if annee < self.depuis:
            return revenu_brut
        return max(0.0, revenu_brut - self.abattement(revenu_brut, plafond_annuel))

    def revenu_brut(self, assiette: float, plafond_annuel: float, annee: int) -> float:
        """La réciproque : le revenu brut qui donne ``assiette``. L'abattement
        croît avec le revenu, et l'assiette aussi : il n'y en a qu'un, sauf
        pour une assiette nulle, que tout revenu sous le plancher donne, et
        dont on rend le plus grand, le plancher lui-même."""
        if annee < self.depuis:
            return assiette
        plancher = self.plancher_en_plafonds * plafond_annuel
        plafond = self.plafond_en_plafonds * plafond_annuel
        rapport = 1.0 / self.taux - 1.0
        if assiette <= plancher * rapport:
            return assiette + plancher
        if assiette >= plafond * rapport:
            return assiette + plafond
        return assiette / (1.0 - self.taux)


@dataclass(frozen=True)
class ReductionGenerale:
    """La réduction générale dégressive unique, et de quoi la recalculer."""

    libelle: str
    plafond_en_smic: float
    puissance: float
    #: Plancher du coefficient, quel que soit le salaire sous le plafond.
    taux_minimum: float
    #: Valeur maximale du coefficient — celle qu'atteint un salaire au SMIC —,
    #: et somme exacte des taux du périmètre : au SMIC, la réduction efface la
    #: TOTALITÉ des cotisations patronales qu'elle vise.
    coefficient_maximal: float
    #: Ces taux, poste par poste. Leur somme est ``coefficient_maximal``, et un
    #: test l'exige : c'est ce qui relie le coefficient aux barèmes.
    composantes: dict[str, float]
    #: Celles de ces composantes qui financent la retraite, et qu'un scénario
    #: remplace donc par les siennes.
    composantes_retraite: tuple[str, ...]

    @property
    def taux_retraite_inclus(self) -> float:
        """Points de cotisation retraite patronale compris dans le coefficient."""
        return somme_ordonnee(self.composantes[code] for code in self.composantes_retraite)

    def coefficient_maximal_avec(self, taux_retraite_employeur: float) -> float:
        """Le coefficient maximal quand la retraite patronale change de taux.

        La loi le plafonne à la somme des taux du périmètre : on retire la
        retraite d'aujourd'hui et on ajoute celle du scénario. Le résultat ne
        descend jamais sous le plancher.
        """
        return max(
            self.taux_minimum,
            self.coefficient_maximal - self.taux_retraite_inclus
            + taux_retraite_employeur,
        )

    def coefficient(self, brut: float, smic_annuel: float,
                    taux_retraite_employeur: float) -> float:
        """Coefficient applicable à ce salaire, entre zéro et son maximum."""
        if brut <= 0 or smic_annuel <= 0:
            return 0.0
        if brut >= self.plafond_en_smic * smic_annuel:
            return 0.0
        maximal = self.coefficient_maximal_avec(taux_retraite_employeur)
        delta = maximal - self.taux_minimum
        rapport = max(0.0, 0.5 * (self.plafond_en_smic * smic_annuel / brut - 1.0))
        coefficient = self.taux_minimum + round(delta * rapport ** self.puissance, 4)
        return min(maximal, coefficient)


@dataclass(frozen=True)
class BaremeLodeom:
    """Un des trois barèmes de la Lodeom (L. 752-3-2, III ; D. 752-7, II).

    Les seuils sont en SMIC annuels. Sous ``seuil_total``, l'exonération
    efface tout le périmètre ; jusqu'à ``palier_jusqu_en_smic``, quand il y en
    a un, elle s'en tient aux cotisations d'un salaire de ``seuil_total``
    SMIC ; elle décroît ensuite, et s'éteint à ``seuil_de_sortie``.
    """

    code: str
    libelle: str
    seuil_total: float
    seuil_de_sortie: float
    palier_jusqu_en_smic: float | None = None

    def montant(self, brut: float, smic_annuel: float, maximal: float) -> float:
        """L'exonération de ce salaire, avant que le périmètre ne la borne.

        ``maximal`` est T. Le coefficient de la partie dégressive s'arrondit à
        quatre décimales sans dépasser T, comme le BOSS le veut.
        """
        if brut <= 0 or smic_annuel <= 0 or brut >= self.seuil_de_sortie * smic_annuel:
            return 0.0
        if brut <= self.seuil_total * smic_annuel:
            return maximal * brut
        debut = self.seuil_total
        if self.palier_jusqu_en_smic is not None:
            if brut < self.palier_jusqu_en_smic * smic_annuel:
                return maximal * self.seuil_total * smic_annuel
            debut = self.palier_jusqu_en_smic
        coefficient = round(
            self.seuil_total * maximal / (self.seuil_de_sortie - debut)
            * (self.seuil_de_sortie * smic_annuel / brut - 1.0), 4)
        return min(maximal, coefficient) * brut


@dataclass(frozen=True)
class TauxReduitLodeom:
    """Un taux patronal réduit que l'employeur de la Lodeom garde (loi
    n° 2025-1403, article 40, V et VI), jusqu'à un montant fixe."""

    poste: str
    taux: float
    #: En multiples de 1 820 heures du SMIC horaire de référence.
    jusqu_en_smic_de_reference: float


@dataclass(frozen=True)
class Lodeom:
    """L'exonération qui remplace la réduction générale en Guadeloupe, en
    Guyane, en Martinique et à La Réunion, et de quoi la recalculer."""

    libelle: str
    #: T : la somme des taux du périmètre pour un salaire au SMIC, la maladie
    #: et la famille à leurs taux réduits. Un test l'exige.
    coefficient_maximal: float
    composantes: dict[str, float]
    composantes_retraite: tuple[str, ...]
    #: Le SMIC horaire du 31 décembre 2023, d'où se comptent les seuils des
    #: taux réduits.
    smic_horaire_de_reference: float
    taux_reduits: tuple[TauxReduitLodeom, ...]
    baremes: dict[str, BaremeLodeom]

    @property
    def taux_retraite_inclus(self) -> float:
        """Points de cotisation retraite patronale compris dans T."""
        return somme_ordonnee(self.composantes[code] for code in self.composantes_retraite)

    def coefficient_maximal_avec(self, taux_retraite_employeur: float) -> float:
        """T quand la retraite patronale change de taux : la loi le borne à la
        somme des taux du périmètre, comme celui de la réduction générale."""
        return max(0.0, self.coefficient_maximal - self.taux_retraite_inclus
                   + taux_retraite_employeur)

    def taux_reduit(self, poste: str, brut: float) -> float | None:
        """Le taux réduit de ce poste à ce salaire, ou ``None``."""
        for reduit in self.taux_reduits:
            if reduit.poste == poste:
                seuil = (reduit.jusqu_en_smic_de_reference * self.smic_horaire_de_reference
                         * HEURES_ANNUELLES_TEMPS_PLEIN)
                return reduit.taux if brut <= seuil else None
        return None


@dataclass(frozen=True)
class ProfilRemuneration:
    """Tout ce que le droit prélève sur un revenu, hors retraite acquisitive.

    Un profil par situation d'employeur, et non par famille de statut : voir le
    docstring du module. C'est l'objet que ``ConstructeurFiche`` consomme.
    """

    code: str
    libelle: str
    #: Comment la page nomme les deux montants qu'elle affiche à coup sûr.
    libelle_assiette: str
    libelle_net: str
    #: La ligne « coût du travail » a-t-elle un sens pour ce profil ? Fausse dès
    #: que ce que verse l'employeur est un taux d'équilibre, ou qu'il n'y a pas
    #: d'employeur.
    cout_du_travail: bool
    incidence: Incidence
    annee: int
    postes: tuple[Poste, ...]
    csg_deductible: float
    csg_imposable: float
    crds: float
    abattement_frais: tuple[Segment, ...]
    #: ``None`` quand l'employeur n'y a pas droit — ou qu'il n'y en a pas.
    reduction_generale: ReductionGenerale | None
    fiabilite: Fiabilite
    #: L'abattement de l'assiette sociale de l'indépendant depuis 2025 ;
    #: ``None`` pour les autres profils.
    abattement_assiette: AssietteAbattue | None = None
    #: L'exonération Lodeom que l'employeur d'outre-mer peut recevoir à la
    #: place de la réduction générale ; ``None`` quand le profil n'en a pas.
    lodeom: Lodeom | None = None

    @property
    def csg(self) -> float:
        return self.csg_deductible + self.csg_imposable

    def assiette_abattue(self, revenu_brut: float, plafond_annuel: float,
                         annee: int) -> float:
        """L'assiette sociale que donne un revenu brut : abattu de 26 % depuis
        2025 pour un indépendant, lui-même sinon. La fiche reçoit l'assiette."""
        if self.abattement_assiette is None:
            return revenu_brut
        return self.abattement_assiette.assiette(revenu_brut, plafond_annuel, annee)

    def revenu_avant_abattement(self, assiette: float, plafond_annuel: float,
                                annee: int) -> float:
        """Le revenu brut d'où vient une assiette : la réciproque."""
        if self.abattement_assiette is None:
            return assiette
        return self.abattement_assiette.revenu_brut(assiette, plafond_annuel, annee)

    def taux_retraite_du_droit_en_vigueur(self) -> float:
        """Ce que le coefficient maximal compte aujourd'hui pour la retraite."""
        if self.reduction_generale is None:
            return 0.0
        return self.reduction_generale.taux_retraite_inclus


@dataclass(frozen=True)
class MaladieRegimeSpecial:
    """La cotisation maladie des pensions d'un régime spécial qui la prélève
    encore — la SNCF, les mines : son taux, sur la pension annuelle sous
    ``plafond_annuel`` (en euros de l'année ``annee``) quand il y en a un, ses
    régimes, et la série de l'histoire des prélèvements qui la porte ; les taux
    du non-résident de L. 131-9, sous le plafond et au-delà."""

    serie: str
    taux: float
    plafond_annuel: float | None
    annee: int
    regimes: frozenset[str]
    taux_non_resident: float = 0.0
    taux_non_resident_au_dela: float = 0.0

    def cotisation(self, montant: float, reversion: bool = False,
                   non_resident: bool = False) -> float:
        """Ce qu'elle prélève sur ``montant``, pension annuelle de ses régimes
        en euros de :attr:`annee` ; le plafond d'une réversion est de moitié
        (décret n° 2007-1056, art. 7, VII). Au ``non_resident``, ses taux de
        L. 131-9, dont celui de la part au-delà du plafond."""
        taux = self.taux_non_resident if non_resident else self.taux
        if self.plafond_annuel is None:
            return taux * montant
        plafond = self.plafond_annuel / 2.0 if reversion else self.plafond_annuel
        au_dela = self.taux_non_resident_au_dela if non_resident else 0.0
        return taux * min(montant, plafond) + au_dela * max(montant - plafond, 0.0)


@dataclass(frozen=True)
class TrancheCsgPension:
    """Un des quatre cas de l'article L. 136-8 : son taux de CSG, le seuil qui
    la borne pour la première part de quotient familial et sa majoration par
    demi-part, et ce qu'elle prélève en plus de la CSG."""

    libelle: str
    taux: float
    revenu_fiscal_maximum: float | None
    majoration_demi_part: float | None = None
    #: La tranche s'arrête-t-elle à son seuil compris ?
    maximum_inclus: bool = True
    crds: bool = True
    casa: bool = True
    #: La cotisation maladie des complémentaires (D. 242-9, 1°).
    maladie: bool = True


@dataclass(frozen=True)
class PrelevementsPension:
    """Ce qu'on paie une fois retraité — et non plus en travaillant.

    Une pension n'est pas un salaire : aucune cotisation sociale, puisqu'on
    n'acquiert plus de droits ; aucun abattement pour frais professionnels ; et
    un taux de CSG propre, que la loi fait dépendre du revenu fiscal de
    référence du foyer.

    Le taux est celui de la TRANCHE du foyer (:meth:`tranche`) : son revenu
    fiscal de référence, que la saisie dit ou que le simulateur présume de ses
    pensions (fiche ``csg_des_pensions_selon_le_revenu``), et ses parts.
    :attr:`taux_total`, :meth:`net` et :meth:`brut` gardent le taux plein, la
    borne haute que la page Coût prête à la masse des pensions.
    """

    csg_taux_plein: float
    crds: float
    casa: float
    bareme_csg: tuple[TrancheCsgPension, ...]
    #: Les points de CSG que l'article L. 131-8, 3° e reverse à la branche
    #: vieillesse : 2,94 des 8,30 prélevés sur une pension. Ne sert à aucun
    #: calcul de pension — une pension nette ne dépend pas de qui encaisse —,
    #: mais au COMPTE : cette part de la recette est prélevée sur la dépense.
    csg_affectee_vieillesse: float = 0.0
    #: La cotisation d'assurance maladie des pensions complémentaires de
    #: salariés (L. 131-2, 1° ; D. 242-8) : 1 %, sur ce que servent les régimes
    #: de :attr:`regimes_maladie`, majoration pour enfants exclue. Le scénario 1
    #: la prélève sur sa part complémentaire ; les cinq autres gardent le taux
    #: qui en résulte pour la même personne (``Montants``, dans
    #: ``moteur/js/contexte.js``).
    maladie_complementaire: float = 0.0
    regimes_maladie: frozenset[str] = frozenset()
    #: L'abattement de 10 % des pensions (CGI, art. 158, 5 a) : son taux, son
    #: minimum par pensionné et son maximum par foyer.
    abattement_taux: float = 0.0
    abattement_minimum: float = 0.0
    abattement_maximum: float = 0.0
    #: Les non-résidents (L. 131-9 ; D. 242-8) : la cotisation maladie sur la
    #: pension de base du régime général, celle sur les complémentaires, les
    #: régimes du premier taux, et les trimestres français qui ouvrent la prise
    #: en charge des soins hors de l'Union (L. 160-3, b).
    non_residents_regime_general: float = 0.0
    non_residents_complementaires: float = 0.0
    regimes_generaux: frozenset[str] = frozenset()
    non_residents_duree_minimale: int = 0
    #: La cotisation maladie des pensions de la SNCF et des mines, qui suit la
    #: tranche de CSG comme celle des complémentaires (R. 711-15).
    regimes_speciaux: tuple[MaladieRegimeSpecial, ...] = ()

    @property
    def taux_total(self) -> float:
        """Ce qui sépare une pension de BASE de sa nette : 9,1 %. Une
        complémentaire paie en plus :attr:`maladie_complementaire`."""
        return self.csg_taux_plein + self.crds + self.casa

    def net(self, brut: float) -> float:
        return brut * (1.0 - self.taux_total)

    def brut(self, net: float) -> float:
        """L'inverse : quelle pension brute laisse ce net.

        Sert à la saisie, où l'on peut taper un montant net.
        """
        reste = 1.0 - self.taux_total
        return net / reste if reste > 0 else net

    def seuil(self, tranche: TrancheCsgPension, parts: float) -> float | None:
        """Le seuil qui borne ``tranche`` pour un foyer de ``parts`` parts :
        celui de la première part, majoré pour chaque demi-part de plus, et
        d'une demi-majoration pour un quart de part, comme le fait la calculette
        fiscale de l'Agirc-Arrco (au demi-euro près, qu'elle arrondit au-dessus).
        Sans arrondi du nombre de demi-parts : ``round`` arrondit 0,5 à 0, quand
        ``Math.round`` l'arrondit à 1, et les deux moteurs divergeaient à 1,25
        part."""
        if tranche.revenu_fiscal_maximum is None:
            return None
        demi_parts = 2.0 * (parts - 1.0)
        return (tranche.revenu_fiscal_maximum
                + (tranche.majoration_demi_part or 0.0) * demi_parts)

    def tranche(self, revenu_fiscal: float, parts: float) -> TrancheCsgPension:
        """La tranche de L. 136-8 où tombe un revenu fiscal de référence."""
        for tranche in self.bareme_csg:
            seuil = self.seuil(tranche, parts)
            if seuil is None or revenu_fiscal < seuil or (
                    tranche.maximum_inclus and revenu_fiscal == seuil):
                return tranche
        return self.bareme_csg[-1]

    def taux_de_la_tranche(self, tranche: TrancheCsgPension) -> float:
        """La CSG de la tranche, et la CRDS et la CASA qu'elle prélève."""
        return (tranche.taux + (self.crds if tranche.crds else 0.0)
                + (self.casa if tranche.casa else 0.0))

    def maladie_de_la_tranche(self, tranche: TrancheCsgPension) -> float:
        """La cotisation maladie des complémentaires, si la tranche la prélève."""
        return self.maladie_complementaire if tranche.maladie else 0.0

    def maladie_des_regimes_speciaux(self, montants: dict[str, float],
                                     reversion: bool = False,
                                     non_resident: bool = False) -> float:
        """La cotisation maladie de la SNCF et des mines, en euros, sur
        ``montants``, la pension annuelle de chaque régime en euros de l'année
        des plafonds, au taux plein : la tranche de CSG décide ensuite si elle
        est due. Au ``non_resident``, ses taux de L. 131-9."""
        return somme_ordonnee(
            special.cotisation(somme_ordonnee(montants.get(regime, 0.0)
                                              for regime in sorted(special.regimes)),
                               reversion, non_resident)
            for special in self.regimes_speciaux)

    def revenu_fiscal_presume(self, pensions: list[float]) -> float:
        """Le revenu fiscal d'un foyer qui n'a que des pensions, une par
        pensionné : leur somme, moins l'abattement de 10 % — au moins le
        minimum par pensionné sans dépasser sa pension, au plus le maximum pour
        le foyer (CGI, art. 158, 5 a). La présomption
        ``aucun_autre_revenu_que_ses_pensions``. Son jumeau est
        ``revenuFiscalPresume``, dans ``moteur/js/remuneration.js``."""
        total = 0.0
        abattement = 0.0
        for pension in pensions:
            if pension <= 0:
                continue
            total += pension
            abattement += min(pension, max(self.abattement_taux * pension,
                                           self.abattement_minimum))
        return total - min(abattement, self.abattement_maximum)


def assiette_maladie(regimes: frozenset[str], actuel,
                     aujourd_hui=None) -> tuple[float, float]:
    """Ce que la cotisation maladie frappe dans la pension du scénario 1, et
    cette pension, dans les mêmes euros.

    ``actuel`` est le ``ResultatActuel`` du départ ; ``aujourd_hui``, pour qui
    est déjà parti, l'``ActuelAujourdhui`` de l'année courante, dont les
    montants remplacent ceux du départ. Les lignes des régimes ne portent pas
    la majoration pour enfants, que le moteur compte à part : L. 131-2, 1°
    l'exclut de l'assiette, et elle en reste dehors. Son jumeau est
    ``assietteMaladie``, dans ``moteur/js/remuneration.js``.
    """
    if aujourd_hui is not None:
        return (somme_ordonnee(r.aujourd_hui for r in aujourd_hui.regimes
                    if r.regime in regimes),
                aujourd_hui.pension_annuelle)
    return (somme_ordonnee(p.montant for p in actuel.pensions_par_regime
                if p.regime in regimes),
            actuel.pension_annuelle)


@dataclass(frozen=True)
class Prelevements:
    """Les quatre profils, tels que le fichier les écrit, et les pensions."""

    annee: int
    profils: dict[str, ProfilRemuneration]
    pensions: PrelevementsPension
    fiabilite: Fiabilite

    def profil(self, code: str) -> ProfilRemuneration:
        return self.profils[code]


def _poste(contenu) -> Poste:
    return Poste(
        code=contenu["code"],
        libelle=contenu["libelle"],
        retraite=bool(contenu.get("retraite", False)),
        dans_la_reduction_generale=bool(
            contenu.get("dans_la_reduction_generale", False)),
        salarie=_tranches(contenu.get("salarie")),
        employeur=_tranches(contenu.get("employeur")),
        taux_dans_la_reduction=(
            None if contenu.get("taux_dans_la_reduction") is None
            else float(contenu["taux_dans_la_reduction"])),
        cadres_seulement=bool(contenu.get("cadres_seulement", False)),
        due_au_dela_de_un_plafond=bool(
            contenu.get("due_au_dela_de_un_plafond", False)),
        progressif=_progressif(contenu.get("progressif")),
        note=contenu.get("note", ""),
        familles=(None if contenu.get("familles") is None
                  else frozenset(contenu["familles"])),
        depuis=None if contenu.get("depuis") is None else int(contenu["depuis"]),
        jusqu_en=None if contenu.get("jusqu_en") is None else int(contenu["jusqu_en"]),
        forfait_salarie=float((contenu.get("forfait_en_plafonds") or {}).get("salarie", 0.0)),
        forfait_employeur=float(
            (contenu.get("forfait_en_plafonds") or {}).get("employeur", 0.0)),
        reglable_par_la_saisie=bool(contenu.get("reglable_par_la_saisie", False)),
        due_avec=frozenset(contenu.get("due_avec") or ()),
        dans_l_assiette_csg=bool(contenu.get("dans_l_assiette_csg", False)),
    )


def _assiette_abattue(contenu) -> AssietteAbattue | None:
    if not contenu:
        return None
    return AssietteAbattue(
        depuis=int(contenu["depuis"]),
        taux=float(contenu["taux"]),
        plancher_en_plafonds=float(contenu["plancher_en_plafonds"]),
        plafond_en_plafonds=float(contenu["plafond_en_plafonds"]),
    )


def _reduction_generale(contenu) -> ReductionGenerale | None:
    if not contenu:
        return None
    return ReductionGenerale(
        libelle=contenu["libelle"],
        plafond_en_smic=float(contenu["plafond_en_smic"]),
        puissance=float(contenu["puissance"]),
        taux_minimum=float(contenu["taux_minimum"]),
        coefficient_maximal=float(contenu["coefficient_maximal"]),
        composantes={code: float(valeur)
                     for code, valeur in contenu["composantes"].items()},
        composantes_retraite=tuple(contenu["composantes_retraite"]),
    )


def _lodeom(contenu) -> Lodeom | None:
    if not contenu:
        return None
    return Lodeom(
        libelle=contenu["libelle"],
        coefficient_maximal=float(contenu["coefficient_maximal"]),
        composantes={code: float(valeur)
                     for code, valeur in contenu["composantes"].items()},
        composantes_retraite=tuple(contenu["composantes_retraite"]),
        smic_horaire_de_reference=float(contenu["smic_horaire_de_reference"]),
        taux_reduits=tuple(
            TauxReduitLodeom(poste=reduit["poste"], taux=float(reduit["taux"]),
                             jusqu_en_smic_de_reference=float(
                                 reduit["jusqu_en_smic_de_reference"]))
            for reduit in contenu["taux_reduits"]),
        baremes={
            code: BaremeLodeom(
                code=code, libelle=bareme["libelle"],
                seuil_total=float(bareme["seuil_total"]),
                seuil_de_sortie=float(bareme["seuil_de_sortie"]),
                palier_jusqu_en_smic=(None if bareme.get("palier_jusqu_en_smic") is None
                                      else float(bareme["palier_jusqu_en_smic"])))
            for code, bareme in contenu["baremes"].items()},
    )


@lru_cache(maxsize=4)
def _charger(chemin: str, signature: tuple) -> Prelevements:
    contenu = charger_yaml(Path(chemin))
    annee = int(contenu["annee"])
    fiabilite = Fiabilite.depuis_texte(contenu.get("fiabilite", "haute"))
    profils: dict[str, ProfilRemuneration] = {}
    for code, fiche in contenu["profils"].items():
        contributions = fiche["contributions_sociales"]
        profils[code] = ProfilRemuneration(
            code=code,
            libelle=fiche["libelle"],
            libelle_assiette=fiche["libelle_assiette"],
            libelle_net=fiche["libelle_net"],
            cout_du_travail=bool(fiche["cout_du_travail"]),
            incidence=Incidence(fiche["incidence"]),
            annee=annee,
            postes=tuple(_poste(poste) for poste in fiche.get("postes") or []),
            csg_deductible=float(contributions["csg_deductible"]),
            csg_imposable=float(contributions["csg_imposable"]),
            crds=float(contributions["crds"]),
            abattement_frais=_tranches(
                contributions.get("abattement_frais_professionnels")),
            reduction_generale=_reduction_generale(
                fiche.get("reduction_generale")),
            fiabilite=fiabilite,
            abattement_assiette=_assiette_abattue(fiche.get("assiette_abattue")),
            lodeom=_lodeom(fiche.get("lodeom")),
        )
    pensions = contenu["pensions"]
    return Prelevements(
        annee=annee,
        profils=profils,
        pensions=PrelevementsPension(
            csg_taux_plein=float(pensions["csg_taux_plein"]),
            crds=float(pensions["crds"]),
            casa=float(pensions["casa"]),
            csg_affectee_vieillesse=float(
                pensions.get("csg_affectee_vieillesse", 0.0)),
            maladie_complementaire=float(
                (pensions.get("maladie_complementaire") or {}).get("taux", 0.0)),
            regimes_maladie=frozenset(
                (pensions.get("maladie_complementaire") or {}).get("regimes") or ()),
            abattement_taux=float(
                (pensions.get("abattement_pensions") or {}).get("taux", 0.0)),
            abattement_minimum=float(
                (pensions.get("abattement_pensions") or {}).get("minimum_par_pensionne", 0.0)),
            abattement_maximum=float(
                (pensions.get("abattement_pensions") or {}).get("maximum_par_foyer", 0.0)),
            non_residents_regime_general=float(
                (pensions.get("non_residents") or {}).get("regime_general", 0.0)),
            non_residents_complementaires=float(
                (pensions.get("non_residents") or {}).get("complementaires", 0.0)),
            regimes_generaux=frozenset(
                (pensions.get("non_residents") or {}).get("regimes_generaux") or ()),
            non_residents_duree_minimale=int(
                (pensions.get("non_residents") or {}).get("duree_minimale_trimestres", 0)),
            bareme_csg=tuple(
                TrancheCsgPension(
                    libelle=tranche["libelle"],
                    taux=float(tranche["taux"]),
                    revenu_fiscal_maximum=(
                        None if tranche.get("revenu_fiscal_maximum") is None
                        else float(tranche["revenu_fiscal_maximum"])),
                    majoration_demi_part=(
                        None if tranche.get("majoration_demi_part") is None
                        else float(tranche["majoration_demi_part"])),
                    maximum_inclus=bool(tranche.get("maximum_inclus", True)),
                    crds=bool(tranche.get("crds", True)),
                    casa=bool(tranche.get("casa", True)),
                    maladie=bool(tranche.get("maladie", True)),
                )
                for tranche in pensions["bareme_csg"]
            ),
            regimes_speciaux=tuple(
                MaladieRegimeSpecial(
                    serie=str(special["serie"]), taux=float(special["taux"]),
                    plafond_annuel=(None if special.get("plafond_annuel") is None
                                    else float(special["plafond_annuel"])),
                    annee=int(special["annee"]),
                    regimes=frozenset(special.get("regimes") or ()),
                    taux_non_resident=float(special.get("taux_non_resident") or 0.0),
                    taux_non_resident_au_dela=float(
                        special.get("taux_non_resident_au_dela") or 0.0))
                for special in pensions.get("maladie_regimes_speciaux") or ()),
        ),
        fiabilite=fiabilite,
    )


def charger_prelevements(racine_donnees: Path) -> Prelevements:
    """Les profils de prélèvements hors retraite, mémorisés sur la signature.

    Même convention que ``charger_serie_annuelle`` : un fichier modifié est
    relu sans qu'on ait à vider quoi que ce soit.
    """
    chemin = racine_donnees / "reference" / "legislation" / "prelevements_remuneration.yaml"
    try:
        etat = chemin.stat()
        signature = (etat.st_mtime_ns, etat.st_size)
    except OSError:
        signature = ()
    return _charger(str(chemin), signature)


@dataclass(frozen=True)
class ComposanteRetraite:
    """Un étage du financement de la retraite, avec ses deux barèmes."""

    code: str
    libelle: str
    salarie: tuple[Segment, ...]
    employeur: tuple[Segment, ...]
    #: Entre-t-il dans le périmètre de la réduction générale ? Vrai de la
    #: vieillesse de base et de la complémentaire légalement obligatoire, que
    #: le I de l'article L. 241-13 nomme l'une et l'autre. Faux du pilier
    #: capitalisé de la proposition, qui n'est ni l'une ni l'autre.
    dans_la_reduction_generale: bool = True
    #: Un régime provisionné, la RAFP : hors du compte notionnel, mais prélevé
    #: sur la fiche, et que la proposition garde, puisqu'une réforme de la
    #: répartition ne l'atteint pas.
    hors_repartition: bool = False
    #: Ce que l'étage appelle en MONTANT, hors de tout taux, en euros de
    #: l'année : son forfait (``cotisation_forfaitaire_euros``), part de
    #: l'assuré et part de l'employeur ; et, quand il range l'assuré dans une
    #: classe selon son revenu (``cotisation_par_classes``), les montants de
    #: ses classes, dont ``part_salariale_des_classes`` revient à l'assuré.
    forfait_salarie: float = 0.0
    forfait_employeur: float = 0.0
    classes: tuple[Classe, ...] = ()
    part_salariale_des_classes: float = 1.0

    def salarial(self, brut: float, plafond_annuel: float) -> float:
        """Ce que l'assuré verse à cet étage : ses taux, son forfait, sa classe."""
        return (_montant(self.salarie, brut, plafond_annuel) + self.forfait_salarie
                + _montant_de_la_classe(self.classes, brut)
                * self.part_salariale_des_classes)

    def patronal(self, brut: float, plafond_annuel: float) -> float:
        """Ce que l'employeur verse à cet étage."""
        return (_montant(self.employeur, brut, plafond_annuel) + self.forfait_employeur
                + _montant_de_la_classe(self.classes, brut)
                * (1.0 - self.part_salariale_des_classes))

    def taux_employeur_premiere_tranche(self) -> float:
        """Taux patronal sur la première tranche — celui qu'un décret additionne.

        Le décret qui fixe le coefficient maximal de la réduction générale
        additionne des taux de PREMIÈRE TRANCHE : 8,55 % de vieillesse
        plafonnée, 4,72 % d'Agirc-Arrco. C'est cette grandeur qu'un scénario
        déplace, et c'est donc elle qu'on additionne ici.
        """
        return somme_ordonnee(segment.taux for segment in self.employeur
                   if segment.bas_en_plafonds < 1.0)


@dataclass(frozen=True)
class BlocRetraite:
    """Ce qu'un système prélève pour la retraite, étage par étage.

    Les contributions d'équilibre — CEG, CET —, qui n'acquièrent aucun
    droit et que les fiches de régime ne portent donc pas, viennent du profil
    plutôt que d'ici. Un système qui remplace le financement de la retraite les
    remplace aussi, et c'est ce que dit
    ``remplace_les_contributions_d_equilibre``.
    """

    libelle: str
    composantes: tuple[ComposanteRetraite, ...]
    remplace_les_contributions_d_equilibre: bool = False
    #: Points de CSG d'activité que le système RETIRE de la fiche, en fraction
    #: du brut abattu — 0,0112 pour 1,12 point. Nul pour le droit en vigueur.
    #: C'est la moitié des impôts affectés que la proposition rend aux
    #: salaires, une fois la taxe sur les salaires et le forfait social
    #: supprimés : voir ``restitution.py``, qui la calcule, et qui dit
    #: pourquoi cette CSG-là ne finançait aucune retraite.
    csg_rendue: float = 0.0
    #: Part de la contribution d'équilibre d'un employeur public que le système
    #: rend à l'assiette. Ne sert qu'à ``Incidence.PARTAGEE``.
    part_rendue_aux_salaires: float = 0.0
    #: Taux d'équilibre que l'employeur public verse AUJOURD'HUI, en fraction
    #: du traitement. Ne sert qu'à ``Incidence.PARTAGEE``.
    contribution_equilibre_actuelle: float = 0.0
    #: Ce que ce taux paie de départs anticipés, en fraction du traitement :
    #: l'employeur le GARDE en entier, et seul le reste se partage. Ne sert
    #: qu'à ``Incidence.PARTAGEE``.
    departs_anticipes: float = 0.0
    #: La part du brut de la fiche qui est le traitement, l'assiette de la
    #: retenue et du taux d'équilibre : sans les primes ni l'indemnité
    #: compensatrice de la CSG. Ne sert qu'à ``Incidence.PARTAGEE``.
    part_traitement: float = 1.0

    def taux_employeur(self, brut: float, plafond_annuel: float) -> float:
        """Ce que l'employeur verse pour la retraite, rapporté au brut."""
        return self.patronal(brut, plafond_annuel) / brut if brut else 0.0

    def salarial(self, brut: float, plafond_annuel: float) -> float:
        return somme_ordonnee(c.salarial(brut, plafond_annuel) for c in self.composantes)

    def patronal(self, brut: float, plafond_annuel: float) -> float:
        return somme_ordonnee(c.patronal(brut, plafond_annuel) for c in self.composantes)

    def taux_employeur_dans_la_reduction(self, profil: ProfilRemuneration) -> float:
        """Points de retraite patronale que le coefficient maximal doit compter.

        Les étages de ce bloc qui sont dans le périmètre, plus les contributions
        d'équilibre du profil quand le système les conserve : c'est exactement
        ce que le décret additionne aujourd'hui, et exactement ce qu'il
        additionnerait demain.
        """
        total = somme_ordonnee(c.taux_employeur_premiere_tranche()
                    for c in self.composantes if c.dans_la_reduction_generale)
        if not self.remplace_les_contributions_d_equilibre:
            for poste in profil.postes:
                if (poste.retraite and poste.dans_la_reduction_generale
                        and not poste.ecarte_par(self)):
                    total += somme_ordonnee(segment.taux for segment in poste.employeur
                                 if segment.bas_en_plafonds < 1.0)
        return total


@dataclass(frozen=True)
class Ligne:
    """Une ligne de la fiche de paie."""

    code: str
    libelle: str
    retraite: bool
    salarie: float
    employeur: float


@dataclass(frozen=True)
class FicheDePaie:
    """Une année de rémunération, décomposée.

    Tous les montants sont ANNUELS et en euros courants de ``annee``. Quand le
    profil n'a pas d'employeur — ou que sa contribution n'est pas un prix du
    travail —, les barèmes patronaux sont vides : ``cout_du_travail`` vaut alors
    ``brut``, et la page n'affiche pas la ligne.
    """

    annee: int
    cout_du_travail: float
    brut: float
    net: float
    lignes: tuple[Ligne, ...]
    #: Montant de la réduction générale — ou de l'exonération Lodeom qui la
    #: remplace outre-mer (:attr:`lodeom`) —, déjà retranché du coût du travail.
    reduction_generale: float
    fiabilite: Fiabilite
    #: Part de la retraite dans le coefficient maximal de la réduction
    #: générale, posée à la construction : c'est la clé par laquelle la loi
    #: répartit la réduction entre les organismes qui l'encaissent.
    part_retraite_dans_la_reduction: float = 0.0
    #: Le barème de la Lodeom que l'employeur applique ; vide sous la
    #: réduction générale.
    lodeom: str = ""

    @property
    def cotisations_salariales(self) -> float:
        return self.brut - self.net

    @property
    def cotisations_patronales(self) -> float:
        return self.cout_du_travail - self.brut

    @property
    def retraite_salarie(self) -> float:
        return somme_ordonnee(ligne.salarie for ligne in self.lignes if ligne.retraite)

    @property
    def retraite_employeur(self) -> float:
        return somme_ordonnee(ligne.employeur for ligne in self.lignes if ligne.retraite)

    @property
    def retraite_totale(self) -> float:
        """Ce qui est prélevé pour la retraite, les deux parts réunies.

        Nette de la réduction générale : au voisinage du SMIC, l'employeur ne
        verse pas ce que le barème affiche. Sans cette correction, le
        prélèvement retraite d'un salarié au SMIC serait surestimé de seize
        points, et le gain d'une baisse de taux avec lui.
        """
        return max(0.0, self.retraite_salarie + self.retraite_employeur
                   - self._reduction_imputee_a_la_retraite())

    def _reduction_imputee_a_la_retraite(self) -> float:
        """Part de la réduction générale qui porte sur la retraite.

        La loi répartit la réduction entre les organismes « en fonction de la
        part que représente le taux de ces cotisations dans la valeur maximale
        fixée par le décret ». Le modèle applique la même clé.
        """
        return self.reduction_generale * self.part_retraite_dans_la_reduction

    @property
    def taux_retraite(self) -> float:
        """Prélèvement retraite rapporté au coût du travail."""
        return self.retraite_totale / self.cout_du_travail if self.cout_du_travail else 0.0

    @property
    def ecart_brut_net(self) -> float:
        """La part du brut qui n'arrive pas sur le compte du salarié."""
        return self.cotisations_salariales / self.brut if self.brut else 0.0

    @property
    def part_qui_arrive(self) -> float:
        """Ce que l'assuré touche, rapporté à ce que son emploi coûte.

        Quand le profil n'affiche pas de coût du travail, le dénominateur est le
        brut : la grandeur devient « ce qui reste sur cent euros de traitement »,
        et la page la nomme ainsi.
        """
        return self.net / self.cout_du_travail if self.cout_du_travail else 0.0


class ConstructeurFiche:
    """Construit une fiche de paie sous un bloc retraite donné, pour un profil.

    ``lodeom``, le barème de la Lodeom de l'employeur, met cette exonération à
    la place de la réduction générale et rend à la maladie et à la famille
    leurs taux réduits. Un profil qui n'en a pas l'ignore ; un barème que le
    profil ne connaît pas est refusé.

    ``famille``, celle d'un indépendant (:func:`famille_du_statut`), choisit
    les postes qui ne sont pas ceux de tous : l'indemnité journalière de
    l'artisan et du commerçant, celle du libéral, aucune pour l'avocat.
    """

    def __init__(self, profil: ProfilRemuneration, lodeom: str = "",
                 famille: str | None = None) -> None:
        self.profil = profil
        self.famille = famille
        self.bareme_lodeom: BaremeLodeom | None = None
        if lodeom and profil.lodeom is not None:
            if lodeom not in profil.lodeom.baremes:
                raise ValueError(f"barème Lodeom inconnu : {lodeom} ; connus : "
                                 + ", ".join(profil.lodeom.baremes))
            self.bareme_lodeom = profil.lodeom.baremes[lodeom]

    # -- pièces --------------------------------------------------------------

    def _employeur(self, poste: Poste, brut: float, plafond: float) -> float:
        """La part patronale d'un poste, à son taux réduit sous la Lodeom ;
        son forfait, que la saisie peut régler (``mutuelle``)."""
        if self.bareme_lodeom is not None:
            taux = self.profil.lodeom.taux_reduit(poste.code, brut)
            if taux is not None:
                return brut * taux
        return _montant(poste.employeur, brut, plafond) + _forfait(
            poste.forfait_employeur, brut, plafond)

    def _salarie(self, poste: Poste, brut: float, plafond: float) -> float:
        """La part salariale d'un poste, son forfait compris."""
        return poste.montant_salarie(brut, plafond) + _forfait(
            poste.forfait_salarie, brut, plafond)

    def _maximal(self, taux_retraite: float) -> float | None:
        """Le coefficient maximal de l'allègement de l'employeur — T sous la
        Lodeom, celui de la réduction générale sinon —, ``None`` sans
        allègement."""
        if self.bareme_lodeom is not None:
            return self.profil.lodeom.coefficient_maximal_avec(taux_retraite)
        if self.profil.reduction_generale is not None:
            return self.profil.reduction_generale.coefficient_maximal_avec(taux_retraite)
        return None

    def _lignes(self, bloc: BlocRetraite, brut: float, plafond: float,
                cadre: bool, annee: int | None = None) -> tuple[Ligne, ...]:
        lignes = [
            Ligne(code=composante.code, libelle=composante.libelle, retraite=True,
                  salarie=composante.salarial(brut, plafond),
                  employeur=composante.patronal(brut, plafond))
            for composante in bloc.composantes
        ]
        patronale = 0.0
        for poste in self.profil.postes:
            if poste.retraite and bloc.remplace_les_contributions_d_equilibre:
                continue
            if poste.ecarte_par(bloc):
                continue
            if not poste.du(brut, plafond, cadre, self.famille, annee):
                continue
            employeur = self._employeur(poste, brut, plafond)
            lignes.append(Ligne(
                code=poste.code, libelle=poste.libelle, retraite=poste.retraite,
                salarie=self._salarie(poste, brut, plafond),
                employeur=employeur,
            ))
            # La part patronale de la complémentaire santé et de la prévoyance
            # entre dans l'assiette de la CSG et de la CRDS, sans abattement.
            if poste.dans_l_assiette_csg:
                patronale += employeur
        contributions = self._csg_crds(bloc, brut, plafond, patronale)
        if contributions:
            lignes.append(contributions)
        return tuple(lignes)

    def _csg_crds(self, bloc: BlocRetraite, brut: float,
                  plafond: float, patronale: float = 0.0) -> Ligne | None:
        """La CSG et la CRDS, diminuées des points que le système rend.

        Le taux ne peut pas devenir négatif : un système qui rendrait plus que
        la CSG ne prélève rien, il ne verse pas. Le libellé dit que la ligne a
        bougé, et la page dit de combien — une fiche qui afficherait « CSG et
        CRDS » au même libellé pour deux taux différents ne se relirait pas.
        """
        plein = self.profil.csg + self.profil.crds
        taux = max(0.0, plein - bloc.csg_rendue)
        if taux <= 0:
            return None
        abattement = _montant(self.profil.abattement_frais, brut, plafond)
        libelle = "CSG et CRDS allégées" if bloc.csg_rendue > 0 else "CSG et CRDS"
        return Ligne(code="csg_crds", libelle=libelle, retraite=False,
                     salarie=(brut - abattement + patronale) * taux, employeur=0.0)

    def _perimetre_reduction(self, bloc: BlocRetraite, brut: float,
                             plafond: float, cadre: bool) -> float:
        """Cotisations patronales que la réduction générale peut effacer."""
        total = somme_ordonnee(
            composante.patronal(brut, plafond)
            for composante in bloc.composantes
            if composante.dans_la_reduction_generale
        )
        for poste in self.profil.postes:
            if not poste.dans_la_reduction_generale:
                continue
            if poste.retraite and bloc.remplace_les_contributions_d_equilibre:
                continue
            if poste.ecarte_par(bloc):
                continue
            if not poste.du(brut, plafond, cadre, self.famille):
                continue
            if poste.taux_dans_la_reduction is not None:
                total += brut * poste.taux_dans_la_reduction
            else:
                total += self._employeur(poste, brut, plafond)
        return total

    def _reduction(self, bloc: BlocRetraite, brut: float, plafond: float,
                   smic_annuel: float, cadre: bool) -> float:
        taux_retraite = bloc.taux_employeur_dans_la_reduction(self.profil)
        if self.bareme_lodeom is not None:
            # Elle REMPLACE la réduction générale, même au-delà du seuil où
            # elle s'éteint : les deux ne se cumulent pas (L. 752-3-2, VI), et
            # le simulateur de l'Urssaf écarte l'une dès que l'autre s'applique.
            montant = self.bareme_lodeom.montant(
                brut, smic_annuel, self._maximal(taux_retraite))
        elif self.profil.reduction_generale is not None:
            montant = self.profil.reduction_generale.coefficient(
                brut, smic_annuel, taux_retraite) * brut
        else:
            return 0.0
        if montant <= 0:
            return 0.0
        # Une réduction ne peut pas excéder ce qui est dû : c'est la règle, et
        # c'est aussi ce qui empêche le coût du travail de devenir négatif.
        return min(montant, self._perimetre_reduction(bloc, brut, plafond, cadre))

    # -- la fiche ------------------------------------------------------------

    def fiche(self, annee: int, brut: float, plafond_annuel: float,
              smic_annuel: float, bloc: BlocRetraite,
              cadre: bool = False) -> FicheDePaie:
        """La fiche de paie d'une année, à revenu brut donné."""
        lignes = self._lignes(bloc, brut, plafond_annuel, cadre, annee)
        reduction = self._reduction(bloc, brut, plafond_annuel, smic_annuel, cadre)
        salariales = somme_ordonnee(ligne.salarie for ligne in lignes)
        patronales = somme_ordonnee(ligne.employeur for ligne in lignes)
        part_retraite = 0.0
        taux_retraite = bloc.taux_employeur_dans_la_reduction(self.profil)
        maximal = self._maximal(taux_retraite)
        if maximal is not None:
            part_retraite = taux_retraite / maximal if maximal > 0 else 0.0
        return FicheDePaie(
            annee=annee,
            cout_du_travail=brut + patronales - reduction,
            brut=brut,
            net=brut - salariales,
            lignes=lignes,
            reduction_generale=reduction,
            fiabilite=self.profil.fiabilite,
            part_retraite_dans_la_reduction=min(1.0, part_retraite),
            lodeom=self.bareme_lodeom.code if self.bareme_lodeom is not None else "",
        )

    def brut_a_cout_donne(self, cout: float, plafond_annuel: float,
                          smic_annuel: float, bloc: BlocRetraite,
                          cadre: bool = False, annee: int | None = None) -> float:
        """Le revenu brut qui épuise un coût du travail donné.

        C'est l'incidence intégrale : l'employeur a budgété ``cout`` pour ce
        poste, et ce qu'il ne verse plus en cotisations, il le verse en salaire.
        Le coût du travail croît strictement avec le brut — chaque taux est
        positif et la réduction générale décroît —, si bien qu'une dichotomie
        converge sans hypothèse supplémentaire.
        """
        if cout <= 0:
            return 0.0
        bas, haut = 0.0, cout
        for _ in range(80):
            milieu = (bas + haut) / 2
            fiche = self.fiche(annee, milieu, plafond_annuel, smic_annuel, bloc, cadre)
            if fiche.cout_du_travail < cout:
                bas = milieu
            else:
                haut = milieu
        return (bas + haut) / 2

    def brut_a_net_donne(self, net: float, plafond_annuel: float,
                         smic_annuel: float, bloc: BlocRetraite,
                         cadre: bool = False, annee: int | None = None) -> float:
        """Le revenu brut dont il reste ``net`` une fois tout retiré.

        L'inverse de la fiche de paie, et il sert à la SAISIE : le lecteur qui
        connaît son net — la plupart des gens — le tape tel quel, et le modèle,
        qui ne raisonne qu'en brut, remonte jusqu'à lui.

        Le net croît avec le brut : chaque taux est inférieur à un, et ceux qui
        dépendent du niveau — les tranches, les barèmes progressifs des
        indépendants — ne font que changer la pente ; seule une classe, qui
        appelle un montant par paliers, le fait reculer d'un saut à son seuil,
        où la dichotomie s'arrête alors. Elle suffit donc, comme pour le coût
        du travail. La borne haute part de trois fois le net, et double tant
        qu'elle n'y suffit pas : un forfait prend plus des deux tiers d'un
        petit revenu, 1 988 € à la CNBF en 2026.
        """
        if net <= 0:
            return 0.0
        bas, haut = net, net * 3.0
        for _ in range(60):
            if self.fiche(annee, haut, plafond_annuel, smic_annuel, bloc, cadre).net >= net:
                break
            bas, haut = haut, haut * 2.0
        for _ in range(80):
            milieu = (bas + haut) / 2
            fiche = self.fiche(annee, milieu, plafond_annuel, smic_annuel, bloc, cadre)
            if fiche.net < net:
                bas = milieu
            else:
                haut = milieu
        return (bas + haut) / 2

    def brut_partage(self, actuelle: FicheDePaie, plafond_annuel: float,
                     smic_annuel: float, bloc: BlocRetraite,
                     cadre: bool = False) -> float:
        """Le brut quand la MOITIÉ de ce que l'employeur libère lui revient.

        C'est ``Incidence.PARTAGEE``, et elle n'existe que pour un employeur
        public dont la contribution est un taux d'ÉQUILIBRE : 82,28 % du
        traitement pour l'État en 2026, 37,65 % pour la CNRACL. Cette
        contribution n'est pas sur la fiche de paie — elle ne figure ni dans le
        brut ni dans les cotisations patronales du profil, qui sont vides —,
        et c'est ``contribution_equilibre_actuelle`` qui la porte.

        Le calcul est celui du coût du travail, décalé d'un cran :

            dépense actuelle  = traitement × (1 + taux d'équilibre)
            dépense si rien ne bougeait = ce que la proposition prélève sur le
                                          même traitement
            libéré            = la différence
            gardé             = ce que le taux d'équilibre paie de départs
                                anticipés, que la proposition supprime
            dépense retenue   = dépense actuelle − gardé
                                − (1 − part rendue) × (libéré − gardé)

        et le traitement est celui qui épuise la dépense retenue sous les
        nouveaux taux. À part rendue nulle, on retrouve l'assiette fixe ; à un,
        l'incidence intégrale de ce que l'employeur ne garde pas. Garder une
        part revient exactement à la retirer du taux d'équilibre : la dépense
        actuelle et le libéré baissent du même montant.

        **Le taux d'équilibre et les départs anticipés sont des parts du
        TRAITEMENT**, l'assiette de la retenue (``contribution_employeur_public.csv``) :
        ``part_traitement`` en retire les primes et l'indemnité compensatrice
        de la CSG, que la fiche porte. Jusqu'au 10 octobre 2026, ils portaient
        sur la rémunération entière, et la dépense libérée d'une fonctionnaire
        à un cinquième de primes était trop haute d'un tiers.

        **Sans taux d'équilibre connu, on retombe sur l'assiette fixe.** Un
        régime dont la série employeur ne couvre pas l'année ne libère rien
        qu'on sache chiffrer, et lui appliquer la formule ferait BAISSER le
        traitement — la proposition prélèverait une part patronale que
        l'employeur ne versait pas.
        """
        if bloc.contribution_equilibre_actuelle <= 0.0:
            return actuelle.brut
        traitement = actuelle.brut * bloc.part_traitement
        equilibre = traitement * bloc.contribution_equilibre_actuelle
        depense_actuelle = actuelle.cout_du_travail + equilibre
        a_traitement_inchange = self.fiche(
            actuelle.annee, actuelle.brut, plafond_annuel, smic_annuel, bloc, cadre
        ).cout_du_travail
        libere = max(0.0, depense_actuelle - a_traitement_inchange)
        garde = min(libere, traitement * bloc.departs_anticipes)
        retenue = (depense_actuelle - garde
                   - (1.0 - bloc.part_rendue_aux_salaires) * (libere - garde))
        return self.brut_a_cout_donne(
            retenue, plafond_annuel, smic_annuel, bloc, cadre, actuelle.annee)

    def brut_sous_la_proposition(self, actuelle: FicheDePaie, plafond_annuel: float,
                                 smic_annuel: float, bloc: BlocRetraite,
                                 cadre: bool = False) -> float:
        """Le brut à retenir sous le nouveau système, selon l'incidence du profil.

        Trois lignes, mais c'est là que se joue la décision du module : tenir le
        coût du travail fixe quand l'employeur est connu, tenir l'assiette fixe
        quand il n'y en a pas, partager quand ce qu'il verse est un taux
        d'équilibre.
        """
        if self.profil.incidence is Incidence.PARTAGEE:
            return self.brut_partage(
                actuelle, plafond_annuel, smic_annuel, bloc, cadre)
        if self.profil.incidence is Incidence.ASSIETTE:
            return actuelle.brut
        return self.brut_a_cout_donne(
            actuelle.cout_du_travail, plafond_annuel, smic_annuel, bloc, cadre,
            actuelle.annee)


# -- les blocs retraite des scénarios ---------------------------------------
#
# Ils sont construits ICI, mais à partir des fiches de régime : la fiche de paie
# prélève exactement ce que le compte notionnel encaisse. Écrire les taux une
# seconde fois aurait garanti qu'ils divergent un jour.


def bloc_droit_en_vigueur(catalogue, affiliations, statut: str, annee: int,
                          part_primes: float = 0.0, macro=None,
                          annee_entree: int | DateMois | None = None) -> BlocRetraite:
    """Ce que le droit en vigueur prélève pour la retraite, par régime.

    **Les régimes de la date d'entrée dans le statut**, ``annee_entree``, comme
    le compte les lit (:meth:`~.carriere.Affiliations.regimes`) : un régime
    fermé ne l'est qu'aux nouveaux entrants, et l'agent de la SNCF recruté
    avant 2020, ceux de la RATP, des IEG, de la CRPCEN et de la Banque de France
    recrutés avant septembre 2023, le mineur recruté avant septembre 2010,
    l'agent de la SEITA en fonctions avant juillet 1980, celui du port de
    Strasbourg recruté avant 2015 et le libéral non réglementé installé avant
    2019 paient le leur jusqu'à leur retraite. Sans elle, les
    régimes d'un nouvel entrant de l'année : la fiche les prenait à tous
    jusqu'au 18 octobre 2026, et prélevait à ces assurés, passé la fermeture,
    le régime général et l'Agirc-Arrco, ou le RCI, que le compte ne reçoit pas
    (action 138, étape 9).

    **Les primes d'un fonctionnaire.** Le brut de la fiche est la
    rémunération entière ; un régime dont l'assiette est le seul traitement
    (``hors_primes`` : la pension civile, la CNRACL) n'en prélève que la part
    hors primes, ``1 − part_primes``, comme ``PeriodeRegime.part_du_revenu``
    le fait pour le compte : ses taux en sont réduits d'autant. La retenue
    n'est pas assise sur les primes. La prime que la loi assujettit à la
    retenue — l'indemnité de sujétions spéciales du policier, la prime
    spéciale de sujétion de l'aide-soignant, l'indemnité de feu du
    sapeur-pompier — n'est pas dans la part de primes, l'assiette du RAFP :
    elle est dans le reste, et ses retenues et contributions supplémentaires
    s'y ajoutent (:meth:`~.donnees.primes.PrimesSoumises.taux_supplementaires`).

    **La RAFP**, assise sur les primes dans la limite de 20 % du traitement
    seul, est un étage à part (:func:`_etage_hors_repartition`) : provisionnée,
    hors du compte notionnel, elle est prélevée sur la fiche comme sur la paie,
    5 % par l'agent et 5 % par l'employeur. Elle ne l'était pas jusqu'au
    10 octobre 2026 : le net d'un agent à primes était trop haut d'autant.
    L'indemnité compensatrice de la CSG compte avec les primes dans
    ``part_primes`` quand la fiche la porte (:func:`part_primes_de_la_fiche`).

    Un étage par régime : la vieillesse de base et sa part déplafonnée d'un
    côté, la complémentaire de l'autre, chacun avec ses bornes d'assiette et
    son partage salarié/employeur, lus dans la fiche.

    **Un non-salarié paie tout.** La fiche d'un régime partagé avec des salariés
    — un artisan relève du régime général — porte la répartition 45/55 d'un
    salarié : le taux est le bon, la répartition ne le concerne pas. C'est ce
    que dit ``sans_employeur`` dans ``affiliations.yaml``, et
    ``moteur/compte.py`` en tire déjà la même conséquence pour le compte
    notionnel. Sans ce correctif, la fiche de paie d'un artisan aurait montré un
    employeur qui n'existe pas et aurait sous-estimé de moitié ce qu'il verse.

    **Ce que la caisse fixe hors des taux et des plafonds**, comme le compte le
    reçoit (``ConstructeurCompte``) : les tranches qu'elle fixe en euros et
    n'indexe pas (:meth:`~.donnees.regimes.PeriodeRegime.bornes_en_euros` :
    la CNBF, la CARPIMKO) ; l'assiette qui n'est pas le revenu
    (``assiette_facteur_revenu`` : les commissions de l'agent général, les
    produits de l'office du notaire) ; le forfait, dû quel que soit le revenu
    (``cotisation_forfaitaire_euros``), ramené de son année par les prix ; la
    classe où tombe le revenu (``cotisation_par_classes`` : la Cipav jusqu'en
    2022, la CAVEC, la CARPV), dans la grille de son millésime ramenée par le
    rapport des plafonds. Les deux derniers exigent ``macro``. La fiche les
    ignorait jusqu'au 18 octobre 2026 : la complémentaire de la CNBF y
    prélevait 59,4 % du revenu d'un avocat en 2026, la somme des taux de ses
    cinq tranches, et la Cipav n'y paraissait qu'en 2023 (action 138, étape 9).
    La classe se lit sur le revenu de la fiche, et non sur celui de l'année
    que le texte désigne, la précédente ou l'avant-dernière ; la classe des
    premières années n'y joue pas : la fiche n'a pas de carrière
    (``ClassesCotisation.revenuRetenu`` du portage). La classe d'office du notaire et
    ses 115 % depuis 2014 s'y lisent sur l'entrée dans le statut, comme le
    compte les lit sur le premier serment (``_classes_de_l_annee``). Le médecin de secteur 2 paie seul
    ses prestations complémentaires de vieillesse depuis 1980, la part de
    l'assurance maladie comprise, comme le compte la lui porte.

    Ce bloc vaut pour les systèmes 1, 2 et 3 du site : ils ne changent PAS ce
    qui est prélevé, seulement ce qui est porté au compte. C'est la raison pour
    laquelle la fiche de paie de ces trois systèmes est la même, au centime.

    Les taux propres d'un statut (``Affiliations.taux_propres`` : le maître du
    privé, à l'Arrco et à l'Agirc ; le salarié du privé, au taux moyen des
    entreprises jusqu'en 2018) ne sont lus que par le portage, qui sert le
    site : cette copie, que seuls les tests appellent, leur prête encore le taux
    minimal des fiches de ces régimes.
    """
    sans_employeur = affiliations.sans_employeur(statut)
    # Le médecin de secteur 2 paie seul, depuis 1980, ses prestations
    # complémentaires de vieillesse, dont l'assurance maladie paie les deux
    # tiers en secteur 1 (``Affiliations.sans_prise_en_charge``).
    paie_seul = affiliations.sans_prise_en_charge(statut, annee)
    # L'année d'entrée dans le statut, qui tient lieu de premier serment à la
    # classe d'office et aux 115 % du notaire ; sans elle, l'année même.
    premiere = (annee if annee_entree is None
                else annee_entree.annee if isinstance(annee_entree, DateMois)
                else int(annee_entree))
    verses = charger_taux_verses(catalogue.racine)
    forfaits = charger_forfaits_verses(catalogue.racine)
    composantes: list[ComposanteRetraite] = []
    for code in affiliations.regimes(statut, annee, annee_entree):
        if code not in catalogue:
            continue
        regime = catalogue[code]
        if regime.provisionne(annee):
            etage = _etage_hors_repartition(catalogue, regime, statut, annee,
                                            part_primes, sans_employeur)
            if etage is not None:
                composantes.append(etage)
            continue
        salarie: list[Segment] = []
        employeur: list[Segment] = []
        forfait_salarie = forfait_employeur = 0.0
        classes: tuple[Classe, ...] = ()
        part_des_classes = 1.0
        periodes = regime.de_l_annee(annee)
        for periode in periodes:
            basse, haute = periode.bornes_assiette_en_pass()
            # Les bornes en euros, qui priment : le plafond propre du RCI de
            # l'année, les tranches que la CNBF et la CARPIMKO fixent en euros.
            basse_euros, haute_euros = periode.bornes_en_euros(annee)
            # Le salarié et l'indépendant de Mayotte cotisent sous le plafond
            # de leur caisse, et non sous celui de la Sécurité sociale (décret
            # n° 2003-589, art. 21 ; ordonnance n° 96-1122, art. 28-2 ; décret
            # n° 2011-2085, art. 4-2), comme le compte le leur porte.
            if code == REGIME_DE_MAYOTTE:
                plafond = _exige_la_macro(macro, code, periode).plafond_de_cotisations(
                    annee, mayotte=True)
                if basse_euros is None:
                    basse_euros = basse * plafond
                if haute_euros is None and haute is not None:
                    haute_euros = haute * plafond
            # L'assiette qui n'est pas le revenu, que le facteur reconstitue
            # avant les bornes, comme au compte.
            facteur = (1.0 if periode.assiette_facteur_revenu is None
                       else periode.assiette_facteur_revenu)
            part = 1.0 if sans_employeur else periode.part_salariale
            # L'année où le régime devient obligatoire, ses seuls mois depuis ce
            # jour, sur les taux et le forfait, comme au compte.
            due = _part_obligatoire(periode, annee)
            # LA CLASSE, quand la période en appelle une : ni le taux ni le
            # forfait n'y ont alors de rôle, c'est la grille qui décide.
            if periode.cotisation_par_classes:
                grille = _classes_de_l_annee(catalogue, code, annee,
                                             _exige_la_macro(macro, code, periode), facteur,
                                             premiere)
                if grille:
                    if classes:
                        raise ValueError(f"{code} {annee} : deux grilles de classes la même "
                                         "année, quand la fiche n'en appelle qu'une")
                    classes, part_des_classes = grille, part
                    continue
            # LE FORFAIT, dû quel que soit le revenu : la cotisation de
            # croisière de la CNBF, celles de la CARMF, de la CAVP, de la
            # CARCDSF, de la CARPIMKO et des PCV, ramenées par les prix ; ou la
            # somme que la profession a versée cette année-là, comme au compte.
            verse = (forfaits.de(code, annee, statut) if periode is periodes[0] else None)
            if verse is not None or periode.cotisation_forfaitaire_euros:
                rejoint = periode.cotisation_forfaitaire_rejoint
                forfait = verse[0] if verse is not None else (
                    _exige_la_macro(macro, code, periode).montant_entre_deux_lus(
                        periode.cotisation_forfaitaire_euros,
                        periode.cotisation_forfaitaire_annee or annee,
                        rejoint and (rejoint[0], rejoint[1][-1]), annee))
                if paie_seul:
                    forfait += periode.prise_en_charge(forfait, 0.0)
                forfait_salarie += forfait * part * due
                forfait_employeur += forfait * (1.0 - part) * due
            # La remise forfaitaire de 1991 à 1995, ôtée de la cotisation de l'assuré.
            if periode is periodes[0]:
                forfait_salarie -= forfaits.remise(code, annee, statut) * due
            traitement = 1.0 - part_primes if periode.assiette == "hors_primes" else 1.0
            # L'artisan et le commerçant, au régime général depuis 2018, paient
            # leur barème propre (D. 633-3), comme le compte le leur porte.
            du_cotisant = periode.taux_du_cotisant(sans_employeur)[0] or 0.0
            # LES TAUX VERSÉS cette année-là, chaque changement à son jour,
            # comme le compte les reçoit ; ceux de la fiche où la table se
            # tait. Ce que verse l'employeur d'un régime dont la fiche n'a que
            # la retenue de l'agent reste hors de la fiche de paie.
            lus = verses.de(code, annee, statut)
            agent_seul = periode.perimetre_taux == "agent_seul"
            du_salarie, de_l_employeur = du_cotisant * part, du_cotisant * (1.0 - part)
            if sans_employeur:
                if lus is not None and lus.total is not None:
                    du_salarie = lus.total
            elif lus is not None:
                if lus.assure is not None:
                    du_salarie = lus.assure
                if lus.employeur is not None and not agent_seul:
                    de_l_employeur = lus.employeur
            du_salarie *= traitement * due
            de_l_employeur *= traitement * due
            if paie_seul:
                du_salarie += periode.prise_en_charge(0.0, du_salarie)
            if du_salarie or de_l_employeur:
                salarie.append(Segment(basse, haute, du_salarie,
                                       basse_euros, haute_euros, facteur))
                employeur.append(Segment(basse, haute, de_l_employeur,
                                         basse_euros, haute_euros, facteur))
            # Les retenues et contributions supplémentaires du policier, de
            # l'aide-soignant et du sapeur-pompier professionnel, chacune sur
            # son assiette, en taux de la rémunération entière, comme le
            # compte les porte (`legislation/primes_soumises_a_retenue.yaml`).
            if periode.assiette == "hors_primes":
                sup_salarie, sup_employeur = charger_primes_soumises(
                    catalogue.racine).taux_supplementaires(statut, code, annee, part_primes)
                if sans_employeur:
                    sup_salarie, sup_employeur = sup_salarie + sup_employeur, 0.0
                if sup_salarie:
                    salarie.append(Segment(0.0, None, sup_salarie))
                if sup_employeur:
                    employeur.append(Segment(0.0, None, sup_employeur))
            # La part déplafonnée porte sur la totalité du salaire, par-dessus
            # la précédente : c'est un segment de plus, non une tranche.
            sur_tout, part_de_l_assure = verses.sur_la_totalite(
                code, periode, annee, sans_employeur, statut)
            part_deplafonnee = 1.0 if sans_employeur or agent_seul else part_de_l_assure
            taux_deplafonne = (sur_tout * (part_de_l_assure if agent_seul else 1.0)
                               * traitement * due)
            if taux_deplafonne:
                salarie.append(Segment(0.0, None, taux_deplafonne * part_deplafonnee,
                                       facteur=facteur))
                employeur.append(Segment(0.0, None,
                                         taux_deplafonne * (1.0 - part_deplafonnee),
                                         facteur=facteur))
        if not (salarie or employeur or forfait_salarie or forfait_employeur or classes):
            continue
        composantes.append(ComposanteRetraite(
            code=code, libelle=regime.nom, salarie=tuple(salarie),
            employeur=tuple(employeur), dans_la_reduction_generale=True,
            forfait_salarie=forfait_salarie, forfait_employeur=forfait_employeur,
            classes=classes, part_salariale_des_classes=part_des_classes,
        ))
    return BlocRetraite(
        libelle="Retraite (droit en vigueur)",
        composantes=tuple(composantes),
        remplace_les_contributions_d_equilibre=False,
    )


def _part_obligatoire(periode, annee: int) -> float:
    """La part de l'année ``annee`` que le régime fait cotiser quand il y devient
    obligatoire (``obligatoire_depuis`` : l'ASV des médecins, le second semestre
    de 1972) ; une année entière les autres fois. Jumeau de ``partObligatoire``
    (``droit/acquerir.js``), qui lit aussi les mois d'une carrière."""
    if periode.obligatoire_depuis is None:
        return 1.0
    an, mois = map(int, periode.obligatoire_depuis.split("-")[:2])
    return (13 - mois) / 12 if an == annee else 1.0


def _exige_la_macro(macro, code: str, periode):
    """La macro, qu'un forfait exige pour ses prix et une classe pour ses
    plafonds : sans elle, la fiche ne les tairait pas, elle refuse."""
    if macro is None:
        raise ValueError(f"{code} {periode.debut} : un forfait se ramène par les prix et "
                         "une classe par le plafond ; la fiche de ce régime exige la macro")
    return macro


def _classes_de_l_annee(catalogue, code: str, annee: int, macro,
                        facteur: float, premiere: int | None = None
                        ) -> tuple[Classe, ...]:
    """Les classes du régime l'année ``annee``, en euros de l'année et en
    revenu de la fiche : la grille de son millésime, bornes et montants ramenés
    ensemble par le rapport des plafonds, comme au compte
    (``ConstructeurCompte._cotisation_par_classes``), ses bornes divisées par le
    facteur de l'assiette. Vide sans grille.

    Pour l'assuré entré l'année ``premiere`` (l'année même sans elle), la
    seule classe que la règle lui impose pour toute l'époque, la classe
    d'office du notaire, et les montants majorés comme au compte : les 115 %
    du notaire assermenté depuis 2014 (``ClassesCotisation.classe_d_office``,
    ``ClassesCotisation.majoration_des_entres``)."""
    table = charger_classes_cotisation(catalogue.racine)
    millesime = table.annee_grille(code, annee)
    grille = table.grille(code, annee)
    if millesime is None or not grille:
        return ()
    reference = macro.plafond_securite_sociale(millesime)
    if reference <= 0:
        return ()
    coefficient = macro.plafond_securite_sociale(annee) / reference
    premiere = annee if premiere is None else premiere
    rang = table.classe_d_office(code, annee, premiere)
    if rang is not None:
        grille = (grille[min(rang, len(grille) - 1)],)
    majoration = table.majoration_des_entres(code, annee, premiere)
    return tuple(
        Classe(revenu_maximum=(None if rang is not None or classe.revenu_maximum is None
                               else classe.revenu_maximum * coefficient / facteur),
               montant=classe.cotisation * coefficient * majoration)
        for classe in grille)


def _etage_hors_repartition(catalogue, regime, statut: str, annee: int,
                            part_primes: float,
                            sans_employeur: bool) -> ComposanteRetraite | None:
    """L'étage d'un régime provisionné : la RAFP, sur les primes dans la
    limite de 20 % du traitement seul, la prime soumise à retenue n'y entrant
    pas, en taux de la rémunération entière — l'assiette même du compte et du
    scénario 1 (``PeriodeRegime.part_du_revenu``). Hors du périmètre de la
    réduction générale, qui ne connaît ni la RAFP ni la fonction publique.
    ``None`` quand rien n'est prélevé : pas de primes, ou pas de période."""
    salarie: list[Segment] = []
    employeur: list[Segment] = []
    for periode in regime.de_l_annee(annee):
        soumise = (charger_primes_soumises(catalogue.racine).parts(
            statut, annee, part_primes).soumise
            if periode.assiette == "primes_uniquement" else 0.0)
        taux = (periode.taux_cotisation_retraite or 0.0) * periode.part_du_revenu(
            1.0, part_primes, soumise)
        if not taux:
            continue
        basse, haute = periode.bornes_assiette_en_pass()
        part = 1.0 if sans_employeur else periode.part_salariale
        salarie.append(Segment(basse, haute, taux * part))
        employeur.append(Segment(basse, haute, taux * (1.0 - part)))
    if not salarie:
        return None
    return ComposanteRetraite(
        code=regime.code, libelle=regime.nom, salarie=tuple(salarie),
        employeur=tuple(employeur), dans_la_reduction_generale=False,
        hors_repartition=True,
    )


def part_primes_de_la_fiche(revenu: float, part_primes: float, indemnite: float) -> float:
    """La part de primes du brut de la fiche, ``revenu + indemnite`` :
    l'indemnité compensatrice de la CSG compte avec les primes, hors de
    l'assiette de la retenue et dans celle de la RAFP (circulaire du 15 janvier
    2018, IV, 3), si bien que le traitement garde ses euros."""
    brut = revenu + indemnite
    if indemnite <= 0.0 or brut <= 0.0:
        return part_primes
    return (part_primes * revenu + indemnite) / brut


def bloc_taux_unique(taux_repartition: float, taux_capitalisation: float = 0.0,
                     part_salariale: float = 0.0633 / 0.23,
                     libelle_repartition: str = "Retraite, compte notionnel",
                     libelle_capitalisation: str = "Retraite, part capitalisée",
                     csg_rendue: float = 0.0,
                     part_rendue_aux_salaires: float = 0.0,
                     contribution_equilibre_actuelle: float = 0.0,
                     departs_anticipes: float = 0.0,
                     conservees: tuple[ComposanteRetraite, ...] = (),
                     part_traitement: float = 1.0,
                     ) -> BlocRetraite:
    """Le bloc de la proposition : un taux unique, au premier euro, sans plafond.

    ``part_salariale`` partage chaque taux entre l'assuré et son employeur. La
    proposition ne le dit pas ; le programme laisse à l'employeur les 16,67
    points qu'il verse aujourd'hui et ramène l'assuré de 11,31 à 6,33, d'où le
    défaut ``0,0633 / 0,23``. Le docstring du module dit pourquoi ce choix,
    qu'on croirait sans effet, en a un : la CSG est assise sur le brut, et la
    réduction générale n'efface que du patronal.

    Le pilier capitalisé est un étage à part, et hors du périmètre de la
    réduction générale : il n'est ni une assurance sociale, ni un régime
    complémentaire légalement obligatoire au sens de l'article L. 921-4.

    **Les cinq points VOLONTAIRES n'y sont pas.** Le bloc ne porte que ce que
    la proposition impose : une épargne que l'assuré décide seul n'est pas une
    retenue sur salaire, et la mettre ici ferait baisser un net que la
    proposition ne baisse pas. Elle est chiffrée à part, sur le net, par
    :attr:`AnneeComparee.epargne_volontaire`.

    **Ce qu'elle garde** (``conservees``) : les étages des régimes provisionnés
    du droit en vigueur, la RAFP. « Une réforme de la répartition ne les atteint
    pas » : le README les sert à l'identique dans les six scénarios, cotisés
    jusqu'au départ ; la fiche les prélève donc sous les deux systèmes, au même
    taux de la rémunération entière.
    """
    composantes = [ComposanteRetraite(
        code="regime_unifie", libelle=libelle_repartition,
        salarie=(Segment(0.0, None, taux_repartition * part_salariale),),
        employeur=(Segment(0.0, None, taux_repartition * (1.0 - part_salariale)),),
        dans_la_reduction_generale=True,
    )]
    if taux_capitalisation:
        composantes.append(ComposanteRetraite(
            code="capitalisation", libelle=libelle_capitalisation,
            salarie=(Segment(0.0, None, taux_capitalisation * part_salariale),),
            employeur=(Segment(0.0, None,
                               taux_capitalisation * (1.0 - part_salariale)),),
            dans_la_reduction_generale=False,
        ))
    composantes.extend(conservees)
    return BlocRetraite(
        libelle="Retraite (proposition)",
        composantes=tuple(composantes),
        remplace_les_contributions_d_equilibre=True,
        csg_rendue=csg_rendue,
        part_rendue_aux_salaires=part_rendue_aux_salaires,
        contribution_equilibre_actuelle=contribution_equilibre_actuelle,
        departs_anticipes=departs_anticipes,
        part_traitement=part_traitement,
    )


def bloc_taux_unique_sans_employeur(
        taux_repartition: float, taux_capitalisation: float = 0.0,
        csg_rendue: float = 0.0,
        conservees: tuple[ComposanteRetraite, ...] = (),
        ) -> BlocRetraite:
    """Le même bloc pour qui n'a pas d'employeur : il porte les 18 % en entier.

    La proposition additionne « salariale et patronale ». Un indépendant est les
    deux à la fois — c'est déjà vrai aujourd'hui de ses 26 points —, et lui
    prêter un employeur pour la moitié de la charge fabriquerait un gain qui
    n'existe pas.
    """
    return bloc_taux_unique(taux_repartition, taux_capitalisation,
                            part_salariale=1.0, csg_rendue=csg_rendue,
                            conservees=conservees)


def contribution_equilibre(racine_donnees: Path, affiliations, statut: str,
                           annee: int, annee_entree: int | DateMois | None = None) -> float:
    """Ce que l'employeur public verse aujourd'hui, en fraction du traitement,
    aux régimes du statut à sa date d'entrée (:func:`bloc_droit_en_vigueur`).

    Zéro quand aucune série ne couvre le régime cette année-là : la fiche
    retombe alors sur l'assiette fixe, et ``brut_partage`` dit pourquoi c'est
    la seule issue prudente.

    Les régimes d'un statut sont additionnés parce qu'ils le sont déjà
    ailleurs : un agent peut relever d'un régime de base et d'un régime
    additionnel, et la contribution de son employeur est la somme des deux.

    Pour un militaire, l'État verse son taux propre — 126,07 % de la solde en
    2026, quand il verse 82,28 % du traitement d'un civil —, et c'est celui-là
    qu'il cesserait de verser.
    """
    table = _contributions_publiques(racine_donnees)
    militaire = statut in affiliations.categories_militaires
    total = 0.0
    for code in affiliations.regimes(statut, annee, annee_entree):
        contribution = table.taux(code, annee, militaire)
        if contribution is not None:
            total += contribution.taux
    return total


def departs_anticipes(racine_donnees: Path, affiliations, statut: str,
                      annee: int, annee_entree: int | DateMois | None = None) -> float:
    """Ce que ce taux paie de départs anticipés, en fraction du traitement.

    L'État le garde en entier quand la proposition supprime ces départs :
    voir le docstring du module. C'est le poste « avantages professionnels »
    du tableau de la Cour, rapporté au taux versé l'année qu'elle mesure, sur
    la série dont le taux de l'agent vient. C'est la convention du compte pour
    la part « retraite seule » (``parts_retraite_seule``, dans
    ``moteur/compte.py``) : 1,5 / 78,28 pour un civil, 33,8 / 126,07 pour un
    militaire sur son propre taux. Chacun garde ainsi exactement le chiffre de
    la Cour l'année qu'elle a mesurée. Pour un militaire, c'est 33,8 points
    chaque année depuis 2013, son taux n'ayant pas bougé.

    Zéro pour tout autre employeur : seul l'État a sa décomposition.
    """
    cour = _part_retraite_seule(racine_donnees)
    if not cour:
        return 0.0
    table = _contributions_publiques(racine_donnees)
    militaire = statut in affiliations.categories_militaires
    population = "militaires" if militaire else "civils"
    total = 0.0
    for code in affiliations.regimes(statut, annee, annee_entree):
        if code != table.REGIME_DES_MILITAIRES:
            continue
        contribution = table.taux(code, annee, militaire)
        if contribution is None:
            continue
        verse = table.taux(code, cour.annee, contribution.militaire).taux
        total += (contribution.taux
                  * -cour.taux(population, "avantages_professionnels") / verse)
    return total


@lru_cache(maxsize=4)
def _contributions_publiques(racine: Path) -> ContributionsEmployeurPubliques:
    return ContributionsEmployeurPubliques(racine)


@lru_cache(maxsize=4)
def _part_retraite_seule(racine: Path) -> PartRetraiteSeuleEtat:
    return PartRetraiteSeuleEtat(racine)


# -- l'indemnité compensatrice de la hausse de la CSG ------------------------
#
# Depuis le 1er janvier 2018, l'agent public touche, en plus de son traitement
# et de ses primes, une indemnité qui compense la hausse de 1,7 point de la CSG
# (décret n° 2017-1889 ; ``legislation/indemnite_compensatrice_csg.yaml``). La
# ligne de carrière ne la porte pas : la fiche de paie l'y ajoute.


def beneficiaire_indemnite_csg(affiliations, catalogue, statut: str, annee: int) -> bool:
    """Le statut ouvre-t-il l'indemnité, cette année-là ? Un agent public que
    la fiche décrit au profil ``agent_seul`` : fonctionnaire, militaire,
    ouvrier de l'État. Ni le contractuel, ni les statuts spéciaux. L'année ne
    sert qu'au profil : depuis quand l'indemnité est due, c'est la table qui
    le dit."""
    table = _table_indemnite(catalogue)
    try:
        famille = affiliations.famille(statut)
    except KeyError:
        return False
    return (famille in table.familles
            and profil_de_la_fiche(affiliations, catalogue, statut, annee) in table.profils)


def _table_indemnite(catalogue):
    """La table du décret, lue à la racine des données du catalogue."""
    return charger_indemnite_csg(catalogue.racine)


def _deduits_de_reference(catalogue, affiliations, macro, statut: str,
                          remuneration: float, part_primes: float,
                          bloc: BlocRetraite | None = None) -> float:
    """Ce que le I de l'article 2 déduit de la rémunération de 2017 : la CES
    qu'elle payait, sur sa rémunération nette de la retenue et de la RAFP,
    que le bloc du droit en vigueur de 2017 prélève — ``bloc``, quand
    l'appelant l'a déjà —, le traitement net de sa retenue décidant du seuil."""
    table = _table_indemnite(catalogue)
    annee = table.annee_de_reference
    plafond = macro.plafond_securite_sociale(annee)
    if bloc is None:
        bloc = bloc_droit_en_vigueur(catalogue, affiliations, statut, annee, part_primes,
                                     macro)
    retenue = somme_ordonnee(c.salarial(remuneration, plafond)
                             for c in bloc.composantes if not c.hors_repartition)
    rafp = somme_ordonnee(c.salarial(remuneration, plafond)
                          for c in bloc.composantes if c.hors_repartition)
    return table.contribution_de_solidarite(
        remuneration, retenue + rafp, (1.0 - part_primes) * remuneration - retenue, plafond)


def _remunerations_d_agent_public(carriere, catalogue, affiliations):
    """Les lignes d'agent public bénéficiaire depuis 2017, et la rémunération
    annualisée de chacune de leurs années : deux lignes la même année
    s'additionnent, leurs mois aussi, jusqu'à l'année pleine."""
    table = _table_indemnite(catalogue)
    lignes = []
    remunerations: dict[int, float] = {}
    parts: dict[int, float] = {}
    for ligne in carriere.lignes:
        if ligne.annee < table.annee_de_reference or not ligne.cotise:
            continue
        if not beneficiaire_indemnite_csg(affiliations, catalogue, ligne.affiliation,
                                          ligne.annee):
            continue
        part = carriere.part_retenue_ligne(ligne)
        if part <= 0.0:
            continue
        lignes.append(ligne)
        remunerations[ligne.annee] = remunerations.get(ligne.annee, 0.0) + ligne.revenu
        parts[ligne.annee] = parts.get(ligne.annee, 0.0) + part
    annualisees = {annee: revenu / min(1.0, parts[annee])
                   for annee, revenu in remunerations.items()}
    return lignes, annualisees


def indemnites_de_la_carriere(carriere, macro, catalogue, affiliations) -> dict[int, float]:
    """L'indemnité de chaque année d'agent public bénéficiaire, en euros de
    l'année, pour une année pleine, tirée de la carrière elle-même : la
    rémunération annualisée de 2017 et la CES qu'elle payait, ou celle de la
    première année depuis 2018, puis chaque réévaluation
    (:meth:`~.donnees.indemnite_csg.IndemniteCompensatrice.montants`)."""
    table = _table_indemnite(catalogue)
    lignes, annualisees = _remunerations_d_agent_public(carriere, catalogue, affiliations)
    reference = next((l for l in lignes if l.annee == table.annee_de_reference), None)
    deduits = 0.0
    if reference is not None:
        deduits = _deduits_de_reference(
            catalogue, affiliations, macro, reference.affiliation,
            annualisees[table.annee_de_reference], reference.part_primes)
    return table.montants(annualisees, deduits)


def indemnites_des_lignes(carriere, macro, catalogue, affiliations) -> list[float]:
    """L'indemnité de chaque ligne de la carrière, dans leur ordre, pour une
    année pleine : celle de son année, au prorata de son revenu annualisé dans
    la rémunération annualisée de l'année — l'année entière pour qui change de
    statut en cours d'année, la part de chaque emploi pour qui en cumule deux.
    Nulle hors des lignes d'agent public bénéficiaire."""
    montants = indemnites_de_la_carriere(carriere, macro, catalogue, affiliations)
    if not montants:
        return [0.0] * len(carriere.lignes)
    eligibles, annualisees = _remunerations_d_agent_public(carriere, catalogue, affiliations)
    retenues = {id(ligne) for ligne in eligibles}
    resultat = []
    for ligne in carriere.lignes:
        montant = montants.get(ligne.annee, 0.0)
        annee = annualisees.get(ligne.annee, 0.0)
        if id(ligne) not in retenues or montant <= 0.0 or annee <= 0.0:
            resultat.append(0.0)
            continue
        resultat.append(montant * ligne.revenu_annualise / annee)
    return resultat


def indemnite_stylisee(macro, catalogue, affiliations, statut: str, annee: int,
                       part_primes: float):
    """Ce que la saisie, qui ne connaît qu'un montant, prête d'indemnité à qui
    gagne ``revenu`` l'année ``annee`` : un agent du même statut, payé fin
    2017, dont la rémunération a suivi le salaire moyen. Une fonction du
    revenu, ou ``None`` quand le statut n'y a pas droit."""
    from .donnees.salaire_moyen import salaire_moyen_annuel

    table = _table_indemnite(catalogue)
    if annee < table.debut or not beneficiaire_indemnite_csg(
            affiliations, catalogue, statut, annee):
        return None
    reference = table.annee_de_reference
    courant = salaire_moyen_annuel(macro, annee)
    poids = {a: salaire_moyen_annuel(macro, a) / courant
             for a in range(reference, annee + 1)}
    bloc = bloc_droit_en_vigueur(catalogue, affiliations, statut, reference, part_primes,
                                 macro)

    def indemnite(revenu: float) -> float:
        if revenu <= 0.0:
            return 0.0
        remunerations = {a: revenu * p for a, p in poids.items()}
        deduits = _deduits_de_reference(catalogue, affiliations, macro, statut,
                                        remunerations[reference], part_primes, bloc)
        return table.montants(remunerations, deduits).get(annee, 0.0)

    return indemnite


# -- à quel profil un statut appartient --------------------------------------


def famille_du_statut(affiliations, code_profil: str, statut: str,
                      annee: int, annee_entree: int | DateMois | None = None) -> str | None:
    """La famille de la fiche de ``statut`` l'année ``annee`` : celle d'un
    indépendant, que ses régimes de base de l'année disent, à sa date
    d'entrée — l'artisan, le commerçant, le libéral, l'avocat
    (``famille_de_la_fiche``), dont les postes diffèrent —, ou celle de son
    profil."""
    return famille_de_la_fiche(code_profil,
                               affiliations.regimes(statut, annee, annee_entree))


def profil_de_la_fiche(affiliations, catalogue, statut: str, annee: int,
                       annee_entree: int | DateMois | None = None) -> str | None:
    """Le profil de fiche de paie d'un statut, ou ``None`` si aucun ne convient,
    aux régimes de sa date d'entrée (:func:`bloc_droit_en_vigueur`).

    Le découpage est celui de ce que l'on SAIT de l'employeur, et non celui des
    familles de statut — parce que c'est cela qui décide si une ligne « coût du
    travail » veut dire quelque chose :

    1. pas d'employeur du tout (``sans_employeur``) → ``independant`` ;
    2. au moins un régime dont la fiche ne porte que la retenue de l'agent
       (``perimetre_taux == "agent_seul"``) → ``agent_seul``. C'est le
       fonctionnaire, le militaire, le marin, l'artiste de l'Opéra : la part
       employeur existe, mais c'est un taux d'équilibre ;
    3. la famille ``public`` sans régime à retenue, c'est l'agent non titulaire
       → ``salarie_ircantec``, qui ne doit ni CEG, ni CET, ni APEC ;
    4. le reste → ``salarie_prive``. Y tombent les statuts de la famille
       ``special`` que la fermeture des régimes spéciaux a versés au régime
       général et à l'Agirc-Arrco, pour qui y entre depuis : leur fiche de paie
       est bel et bien celle d'un salarié du privé. L'agent entré avant garde
       le profil de son régime. Le navigant y est aussi, sans la CEG ni la CET :
       sa complémentaire est sa caisse.

    La distinction (2) se lit dans les fiches de régime plutôt que dans une
    liste de statuts : c'est elle qui suivra toute seule si un régime spécial
    de plus est fermé.
    """
    try:
        famille = affiliations.famille(statut)
    except KeyError:
        return None
    if famille not in FAMILLES_COUVERTES:
        return None
    if affiliations.part_salariale_seule(statut):
        # Un auteur n'a pas de fiche de paie : voir ``fiche_de_paie_possible``.
        return None
    if famille == "independant" or affiliations.sans_employeur(statut):
        return "independant"
    for code in affiliations.regimes(statut, annee, annee_entree):
        if code not in catalogue:
            continue
        regime = catalogue[code]
        if regime.provisionne(annee):
            continue
        for periode in regime.de_l_annee(annee):
            if periode.perimetre_taux == "agent_seul":
                return "agent_seul"
    if famille == "public":
        return "salarie_ircantec"
    return "salarie_prive"


def fiche_de_paie_possible(affiliations, statut: str) -> bool:
    """La fiche de paie sait-elle décrire ce statut ?

    Ne regarde que la famille, parce que c'est tout ce qu'un formulaire connaît
    avant d'avoir une année : le choix du profil, lui, demande le catalogue et
    une année, et c'est ``profil_de_la_fiche`` qui le fait.

    Restent dehors les salariés agricoles — la MSA a ses propres taux hors
    retraite —, l'outre-mer, dont chaque collectivité a sa caisse, les élus,
    dont l'indemnité de fonction n'est pas un salaire, et qui n'a pas d'emploi.

    Et les AUTEURS, bien qu'ils soient de la famille du privé : leur précompte
    n'est pas une fiche de paie. Ils paient la vieillesse d'un salarié, mais
    ni son assurance chômage ni sa complémentaire — la leur est le RAAP —, et
    le diffuseur ne verse qu'une contribution de 1 % là où un employeur paie
    une quarantaine de points. La fiche du salarié leur prêtait l'un et
    l'autre : mieux vaut rien qu'un net faux.
    """
    if affiliations.part_salariale_seule(statut):
        return False
    try:
        return affiliations.famille(statut) in FAMILLES_COUVERTES
    except KeyError:
        return False


def smic_annuel(macro, annee: int) -> float:
    """SMIC annuel d'un temps plein, en euros courants de l'année."""
    return macro.smic_horaire(annee) * HEURES_ANNUELLES_TEMPS_PLEIN


# -- ce qu'un actif touche, système par système ------------------------------


@dataclass(frozen=True)
class AnneeComparee:
    """Une année d'activité, sous le droit en vigueur et sous la proposition."""

    annee: int
    droit_en_vigueur: FicheDePaie
    proposition: FicheDePaie
    #: Coefficient de passage aux euros constants de l'année de référence.
    coefficient_euros_constants: float = 1.0
    #: Le taux des cinq points rendus que le site suppose placés, sur
    #: l'assiette de la proposition. Il n'est PAS dans ``proposition`` : la
    #: fiche s'arrête à ce que la proposition impose, et ce placement se
    #: chiffre à côté, pris sur le net.
    taux_epargne_volontaire: float = 0.0
    #: Points de CSG d'activité que la proposition rend cette année-là, en
    #: fraction du brut abattu. Déjà retranchés de ``proposition`` ; gardés ici
    #: pour que la page puisse dire de combien la ligne a bougé.
    csg_rendue: float = 0.0
    #: Taux d'équilibre que l'employeur public verse aujourd'hui, nul pour tout
    #: autre profil. Gardé pour la même raison : la page doit pouvoir écrire
    #: d'où vient le traitement supplémentaire.
    contribution_equilibre: float = 0.0
    #: Ce que ce taux paie de départs anticipés, que l'employeur garde en
    #: entier. Gardé pour que la page dise ce qui ne se partage pas.
    departs_anticipes: float = 0.0
    #: L'indemnité compensatrice de la hausse de la CSG, en euros de l'année,
    #: déjà dans le brut du droit en vigueur ; nulle hors des agents publics.
    #: La proposition la garde : elle est dans son brut aussi.
    indemnite_csg: float = 0.0

    @property
    def gain_net(self) -> float:
        """Ce que la proposition ajoute au revenu net, en euros de l'année."""
        return self.proposition.net - self.droit_en_vigueur.net

    @property
    def gain_net_constant(self) -> float:
        return self.gain_net * self.coefficient_euros_constants

    #: Code de la ligne capitalisée de la fiche : celle que la proposition
    #: impose. La volontaire n'a pas de ligne, elle n'est pas prélevée.
    CODE_CAPITALISATION = "capitalisation"

    @property
    def epargne_a_votre_nom(self) -> float:
        """Le pilier capitalisé imposé : prélevé sur le net, mais acquis à l'assuré.

        Il n'est pas une cotisation perdue : il alimente un compte transmissible
        aux héritiers tant qu'il n'est pas liquidé. Le site l'affiche à part du
        gain, parce que le confondre avec lui serait compter deux fois, et le
        passer sous silence serait compter une fois de trop.

        Seule la cotisation OBLIGATOIRE y est : c'est la seule que la fiche
        prélève. Les cinq points volontaires sont :attr:`epargne_volontaire`.
        """
        return somme_ordonnee(ligne.salarie + ligne.employeur
                   for ligne in self.proposition.lignes
                   if ligne.code == self.CODE_CAPITALISATION)

    @property
    def epargne_volontaire(self) -> float:
        """Les cinq points rendus, si l'assuré les place : pris sur le net.

        Ce n'est pas une ligne de la fiche, c'est un virement que l'assuré
        décide, et le modèle le chiffre sur l'assiette de la proposition — la
        même que le pilier —, entièrement à sa charge : personne ne cofinance
        une épargne qu'on décide seul. Il ne touche ni au coût du travail, ni
        au brut, ni à la CSG, qui est assise sur le brut : il ne déplace que ce
        qui reste du net, d'exactement son montant.
        """
        return self.proposition.brut * self.taux_epargne_volontaire

    @property
    def net_apres_volontaire(self) -> float:
        """Ce qui reste du net PLEIN une fois les cinq points rendus placés.

        C'est le second net que le site écrit : celui de qui suit la
        convention de comparaison à 28 % cotisés, et dont la rente du
        scénario 6 est calculée.
        """
        return self.proposition.net - self.epargne_volontaire

    @property
    def gain_net_apres_volontaire(self) -> float:
        """Ce que la proposition ajoute au net de qui place les points rendus."""
        return self.net_apres_volontaire - self.droit_en_vigueur.net

    @property
    def brut_sous_le_smic(self) -> bool:
        """L'incidence intégrale ferait-elle passer le brut sous le SMIC ?

        Le cas se produit quand la proposition prélève PLUS que le droit en
        vigueur à coût du travail donné. Il est alors impossible en droit : le
        salaire minimum est un plancher. C'est un avertissement, et le site le
        porte. Sous l'incidence sur l'assiette, le brut ne bouge pas : la
        question ne se pose pas.
        """
        return self.proposition.brut < self.droit_en_vigueur.brut and (
            self.proposition.brut < self._smic)

    _smic: float = 0.0


@dataclass(frozen=True)
class RemunerationActif:
    """Ce qu'un actif touche entre la bascule et son départ, dans les deux systèmes.

    Vide — donc absente du site — pour qui a déjà liquidé, et pour tout statut
    que la fiche de paie ne sait pas décrire.
    """

    statut: str
    libelle_statut: str
    cadre: bool
    annees: tuple[AnneeComparee, ...]
    #: Millésime des taux hors retraite. Ils sont appliqués tels quels aux
    #: années à venir : le modèle ne prétend pas prévoir la prochaine LFSS.
    millesime_bareme: int
    fiabilite: Fiabilite
    #: Le profil retenu, et ce que la page doit en savoir pour écrire ses
    #: libellés et ses hypothèses.
    profil: str = "salarie_prive"
    libelle_profil: str = "Salarié"
    libelle_assiette: str = "Salaire brut"
    libelle_net: str = "Salaire net"
    affiche_cout_du_travail: bool = True
    incidence: Incidence = Incidence.COUT_DU_TRAVAIL
    #: Part de ce que l'employeur libère qui remonte dans l'assiette, sous
    #: ``Incidence.PARTAGEE``. La page en a besoin pour écrire « la moitié ».
    part_rendue_aux_salaires: float = 0.0
    #: La première année où l'assuré verse le taux unique et les 5 % capitalisés,
    #: toutes ses caisses entrées au compte ; ``None`` s'il part avant.
    entree: int | None = None
    #: La première année d'activité sous la réforme finie ; ``None`` quand
    #: ``annees[0]`` l'est déjà, ou que l'assuré part avant.
    cible: AnneeComparee | None = None

    @property
    def csg_rendue(self) -> float:
        """Les points de CSG d'activité rendus l'année de référence."""
        return self.reference.csg_rendue

    @property
    def contribution_equilibre(self) -> float:
        """Ce que l'employeur public verse aujourd'hui, l'année de référence."""
        return self.reference.contribution_equilibre

    @property
    def departs_anticipes(self) -> float:
        """Ce qu'il en garde en entier, l'année de référence : les départs anticipés."""
        return self.reference.departs_anticipes

    @property
    def indemnite_csg_mensuelle(self) -> float:
        """L'indemnité compensatrice de la CSG de l'année de référence, par mois."""
        return self.reference.indemnite_csg / 12.0

    @property
    def premiere(self) -> AnneeComparee:
        """La première année d'activité, telle que la proposition la fait : au
        taux d'aujourd'hui tant qu'une caisse de l'assuré reste à part."""
        return self.annees[0]

    @property
    def reference(self) -> AnneeComparee:
        """Celle qu'on affiche : la même année, sous la réforme finie."""
        return self.premiere if self.cible is None else self.cible

    @property
    def gain_net_mensuel(self) -> float:
        return self.reference.gain_net / 12.0

    @property
    def gain_net_cumule(self) -> float:
        """Somme des gains jusqu'au départ, en euros constants de la référence."""
        return somme_ordonnee(annee.gain_net_constant for annee in self.annees)

    @property
    def epargne_cumulee(self) -> float:
        """Ce que le pilier capitalisé imposé aura prélevé, en euros constants."""
        return somme_ordonnee(annee.epargne_a_votre_nom * annee.coefficient_euros_constants
                   for annee in self.annees)

    @property
    def epargne_volontaire_mensuelle(self) -> float:
        """Les cinq points rendus de l'année de référence, par mois, s'ils sont placés."""
        return self.reference.epargne_volontaire / 12.0

    @property
    def epargne_volontaire_cumulee(self) -> float:
        """Ce que les seuls points rendus auront placé, en euros constants."""
        return somme_ordonnee(annee.epargne_volontaire * annee.coefficient_euros_constants
                   for annee in self.annees)

    @property
    def gain_net_mensuel_apres_volontaire(self) -> float:
        """Le gain de net de qui place les points rendus, par mois."""
        return self.reference.gain_net_apres_volontaire / 12.0

    @property
    def verse_le_volontaire(self) -> bool:
        """Y a-t-il seulement des points rendus à montrer ?"""
        return any(annee.epargne_volontaire > 0 for annee in self.annees)

    @property
    def bute_sur_le_smic(self) -> bool:
        return any(annee.brut_sous_le_smic for annee in self.annees)


def remuneration_de_la_carriere(carriere, macro, catalogue, affiliations,
                                parametres) -> RemunerationActif | None:
    """Les fiches de paie d'une carrière, de la bascule au départ.

    ``None`` quand il n'y a rien à montrer : aucune année d'activité après la
    bascule — la personne a déjà liquidé, et sa pension ne dépend plus d'aucune
    cotisation —, ou un statut que ce module ne sait pas décrire. Chaque fiche
    lit les régimes de la date d'entrée dans le statut, que la carrière donne
    (:func:`bloc_droit_en_vigueur`).
    """
    debut = max(parametres.annee_bascule, carriere.premiere_annee)
    annees_actives = [
        annee for annee in range(debut, carriere.annee_liquidation + 1)
        if (ligne := carriere.ligne(annee)) is not None and ligne.cotise
        and ligne.revenu > 0
    ]
    if not annees_actives:
        return None

    statut = carriere.ligne(annees_actives[0]).affiliation
    entree = affiliations.date_entree(carriere, statut, annees_actives[0])
    code_profil = profil_de_la_fiche(
        affiliations, catalogue, statut, annees_actives[0], entree)
    if code_profil is None:
        return None

    prelevements = charger_prelevements(parametres.racine_donnees)
    profil = prelevements.profil(code_profil)
    # La fiche d'une année est celle de son employeur : un constructeur par
    # barème de la Lodeom que les lignes déclarent, la réduction générale sinon,
    # et par famille d'indépendant, que les régimes de l'année disent.
    constructeurs: dict[tuple[str, str | None], ConstructeurFiche] = {}

    def constructeur_de(lodeom: str, famille: str | None) -> ConstructeurFiche:
        if (lodeom, famille) not in constructeurs:
            constructeurs[lodeom, famille] = ConstructeurFiche(profil, lodeom, famille)
        return constructeurs[lodeom, famille]

    # « Cadre » n'est pas une famille d'affiliation : c'est la seule chose qui
    # sépare deux statuts du privé pour la cotisation APEC, qui vaut 0,024 %.
    cadre = "cadre" in statut and "non_cadre" not in statut
    capitalisation = (parametres.taux_capitalisation_obligatoire
                      if parametres.capitalisation_obligatoire else 0.0)
    # Les cinq points rendus ne sont pas dans le bloc : la fiche s'arrête à ce
    # que la proposition impose, et leur placement se chiffre sur chaque année,
    # pris sur le net.
    volontaire = parametres.taux_capitalisation_volontaire_applique
    sans_employeur = affiliations.sans_employeur(statut)
    rendue = parametres.part_rendue_aux_salaires
    # La contribution d'équilibre ne concerne que le profil dont l'employeur en
    # verse une : la chercher pour un salarié du privé la trouverait nulle, et
    # coûterait un chargement de série par carrière.
    partage = profil.incidence is Incidence.PARTAGEE
    # L'indemnité compensatrice de la CSG d'un agent public, tirée de toute la
    # carrière : celle de 2017, ou de l'entrée, et ses réévaluations.
    indemnites = (indemnites_de_la_carriere(carriere, macro, catalogue, affiliations)
                  if beneficiaire_indemnite_csg(affiliations, catalogue, statut,
                                                annees_actives[0])
                  else {})

    def bloc_propose(annee: int, actuel: BlocRetraite,
                     part_traitement: float) -> BlocRetraite:
        """Le bloc de la proposition l'année ``annee``.

        Il est reconstruit à chaque année parce que deux de ses trois nouveautés
        en dépendent : les points de CSG rendus suivent le poste abandonné, que
        le COR projette année par année, et le taux d'équilibre de l'employeur
        public suit sa propre série. Le coût est nul — le bloc est trois
        segments — et l'alternative aurait figé un taux sur toute une carrière.
        Il garde les étages provisionnés du droit en vigueur de l'année, la
        RAFP, que la proposition n'atteint pas — sauf quand le compte les
        convertit (``isoler_capitalisation`` à faux) : ils sont alors de la
        répartition, et le taux unique les remplace.
        """
        csg = points_csg_rendus(parametres.racine_donnees, annee, rendue,
                                parametres.annee_bascule,
                                parametres.tva_des_retraites_gardee)
        conservees = (tuple(c for c in actuel.composantes if c.hors_repartition)
                      if parametres.isoler_capitalisation else ())
        if sans_employeur:
            return bloc_taux_unique_sans_employeur(
                parametres.taux_cotisation_liberal, capitalisation,
                csg_rendue=csg, conservees=conservees)
        return bloc_taux_unique(
            parametres.taux_cotisation_liberal, capitalisation,
            part_salariale=parametres.part_salariale_taux_unique,
            csg_rendue=csg,
            part_rendue_aux_salaires=rendue,
            contribution_equilibre_actuelle=contribution_equilibre(
                parametres.racine_donnees, affiliations, statut, annee, entree)
            if partage else 0.0,
            departs_anticipes=departs_anticipes(
                parametres.racine_donnees, affiliations, statut, annee, entree)
            if partage else 0.0,
            conservees=conservees,
            part_traitement=part_traitement,
        )

    comparees: list[AnneeComparee] = []
    for annee in annees_actives:
        ligne = carriere.ligne(annee)
        part = carriere.part_retenue(annee)
        if part <= 0:
            continue
        # Une année incomplète ne se compare pas à une année pleine : on
        # annualise le revenu, et le plafond comme le SMIC restent annuels.
        revenu = ligne.revenu / part if part < 1.0 else ligne.revenu
        # L'indemnité compensatrice s'ajoute au traitement et aux primes, et
        # compte avec les primes : hors de la retenue, dans la RAFP.
        indemnite = indemnites.get(annee, 0.0)
        brut = revenu + indemnite
        primes = part_primes_de_la_fiche(revenu, ligne.part_primes, indemnite)
        plafond = macro.plafond_securite_sociale(annee)
        smic = smic_annuel(macro, annee)
        actuel_bloc = bloc_droit_en_vigueur(catalogue, affiliations, statut, annee,
                                            primes, macro, entree)
        propose = bloc_propose(annee, actuel_bloc, 1.0 - primes)
        constructeur = constructeur_de(
            ligne.lodeom, famille_du_statut(affiliations, code_profil, statut, annee, entree))
        fiche_actuelle = constructeur.fiche(
            annee, brut, plafond, smic, actuel_bloc, cadre)
        brut_propose = constructeur.brut_sous_la_proposition(
            fiche_actuelle, plafond, smic, propose, cadre)
        fiche_proposee = constructeur.fiche(
            annee, brut_propose, plafond, smic, propose, cadre)
        comparees.append(AnneeComparee(
            annee=annee,
            droit_en_vigueur=fiche_actuelle,
            proposition=fiche_proposee,
            coefficient_euros_constants=macro.coefficient_prix(
                annee, parametres.annee_euros_constants),
            taux_epargne_volontaire=volontaire,
            csg_rendue=propose.csg_rendue,
            contribution_equilibre=propose.contribution_equilibre_actuelle,
            departs_anticipes=propose.departs_anticipes,
            indemnite_csg=indemnite,
            _smic=smic,
        ))

    if not comparees:
        return None
    return RemunerationActif(
        statut=statut,
        libelle_statut=affiliations.libelle(statut),
        cadre=cadre,
        annees=tuple(comparees),
        millesime_bareme=profil.annee,
        fiabilite=profil.fiabilite,
        profil=profil.code,
        libelle_profil=profil.libelle,
        libelle_assiette=profil.libelle_assiette,
        libelle_net=profil.libelle_net,
        affiche_cout_du_travail=profil.cout_du_travail,
        incidence=profil.incidence,
        part_rendue_aux_salaires=rendue,
    )


def salaire_brut_depuis_net(racine_donnees, macro, catalogue, affiliations,
                            statut: str, annee: int, net_annuel: float,
                            part_primes: float = 0.0,
                            annee_entree: int | DateMois | None = None) -> float:
    """Le revenu brut annuel dont il reste ``net_annuel`` — ou lui-même.

    C'est l'entrée du mode « net » de la saisie : le lecteur qui connaît son
    net le tape tel quel, et le modèle, qui ne raisonne qu'en brut, remonte
    jusqu'à lui par la fiche de paie de son statut, et de sa part de primes
    (:func:`bloc_droit_en_vigueur`).

    Rend le net INCHANGÉ quand le statut n'a pas de fiche de paie — l'exploitant
    agricole, l'élu, l'outre-mer. Mieux vaut un brut approché par un net qu'un
    refus de calculer ; le site dit alors, sous le champ, qu'il n'a pas su
    convertir et que le nombre est lu comme un brut.

    **Le net d'un agent public comprend son indemnité compensatrice de la
    CSG**, que le brut rendu ne porte pas — c'est son traitement et ses
    primes —, et que la saisie lui prête stylisée (:func:`indemnite_stylisee`) :
    la fiche de paie de sa carrière retrouve alors le net saisi, à l'écart près
    entre sa carrière et le salaire moyen.

    ``annee_entree`` : l'entrée dans le statut, dont la fiche lit les régimes
    (:func:`bloc_droit_en_vigueur`) ; sans elle, ceux d'un nouvel entrant.
    """
    if net_annuel <= 0:
        return net_annuel
    code_profil = profil_de_la_fiche(affiliations, catalogue, statut, annee, annee_entree)
    if code_profil is None:
        return net_annuel
    profil = charger_prelevements(racine_donnees).profil(code_profil)
    cadre = "cadre" in statut and "non_cadre" not in statut
    plafond = macro.plafond_securite_sociale(annee)
    smic = smic_annuel(macro, annee)
    constructeur = ConstructeurFiche(
        profil, famille=famille_du_statut(affiliations, code_profil, statut, annee,
                                          annee_entree))
    indemnite = indemnite_stylisee(macro, catalogue, affiliations, statut, annee,
                                   part_primes)
    if indemnite is None:
        return constructeur.brut_a_net_donne(
            net_annuel, plafond, smic,
            bloc_droit_en_vigueur(catalogue, affiliations, statut, annee, part_primes, macro,
                                  annee_entree),
            cadre, annee,
        )
    # La même dichotomie que `brut_a_net_donne`, sur le traitement et les
    # primes : le net croît avec eux, l'indemnité aussi.
    bas, haut = 0.0, net_annuel * 3.0
    for _ in range(80):
        milieu = (bas + haut) / 2
        fiche = _fiche_avec_indemnite(constructeur, catalogue, affiliations, statut,
                                      annee, milieu, part_primes, indemnite(milieu),
                                      plafond, smic, cadre, macro, annee_entree)
        if fiche.net < net_annuel:
            bas = milieu
        else:
            haut = milieu
    return (bas + haut) / 2


def _fiche_avec_indemnite(constructeur: ConstructeurFiche, catalogue, affiliations,
                          statut: str, annee: int, revenu: float, part_primes: float,
                          indemnite: float, plafond: float, smic: float,
                          cadre: bool, macro,
                          annee_entree: int | DateMois | None = None) -> FicheDePaie:
    """La fiche du droit en vigueur de ``revenu``, l'indemnité compensatrice
    ajoutée au brut et comptée avec les primes."""
    primes = part_primes_de_la_fiche(revenu, part_primes, indemnite)
    return constructeur.fiche(
        annee, revenu + indemnite, plafond, smic,
        bloc_droit_en_vigueur(catalogue, affiliations, statut, annee, primes, macro,
                              annee_entree), cadre)


def salaire_net_depuis_brut(racine_donnees, macro, catalogue, affiliations,
                            statut: str, annee: int, brut_annuel: float,
                            part_primes: float = 0.0,
                            annee_entree: int | DateMois | None = None) -> float:
    """Le revenu net annuel que laisse ``brut_annuel`` — ou lui-même.

    Le sens direct, et il sert à la BASCULE : passer du mode brut au mode net
    doit décrire la même carrière, donc traduire le nombre saisi et non le
    relire. Même repli que son inverse pour les statuts sans fiche de paie.
    """
    if brut_annuel <= 0:
        return brut_annuel
    fiche = fiche_depuis_brut(racine_donnees, macro, catalogue, affiliations,
                              statut, annee, brut_annuel, part_primes,
                              annee_entree=annee_entree)
    return brut_annuel if fiche is None else fiche.net


def fiche_depuis_brut(racine_donnees, macro, catalogue, affiliations,
                      statut: str, annee: int, brut_annuel: float,
                      part_primes: float = 0.0,
                      indemnite: float | None = None,
                      annee_entree: int | DateMois | None = None) -> FicheDePaie | None:
    """La fiche de paie du droit en vigueur d'un revenu brut annuel de
    ``statut``, l'année ``annee``, dont ``part_primes`` sont des primes :
    celle dont :func:`salaire_net_depuis_brut` lit le net. ``None`` pour un
    statut sans fiche de paie.

    ``indemnite`` : l'indemnité compensatrice de la CSG que le brut de la
    fiche ajoute au revenu, celle que la carrière donne
    (:func:`indemnites_de_la_carriere`) ; à défaut, celle que la saisie prête
    (:func:`indemnite_stylisee`).

    ``annee_entree`` : l'entrée dans le statut, dont la fiche lit les régimes
    (:func:`bloc_droit_en_vigueur`) ; sans elle, ceux d'un nouvel entrant."""
    code_profil = profil_de_la_fiche(affiliations, catalogue, statut, annee, annee_entree)
    if code_profil is None:
        return None
    profil = charger_prelevements(racine_donnees).profil(code_profil)
    cadre = "cadre" in statut and "non_cadre" not in statut
    if indemnite is None:
        stylisee = indemnite_stylisee(macro, catalogue, affiliations, statut, annee,
                                      part_primes)
        indemnite = stylisee(brut_annuel) if stylisee is not None else 0.0
    return _fiche_avec_indemnite(
        ConstructeurFiche(profil, famille=famille_du_statut(
            affiliations, code_profil, statut, annee, annee_entree)),
        catalogue, affiliations, statut, annee, brut_annuel, part_primes, indemnite,
        macro.plafond_securite_sociale(annee), smic_annuel(macro, annee), cadre, macro,
        annee_entree)


def conversion_possible(affiliations, catalogue, statut: str, annee: int) -> bool:
    """Le modèle sait-il convertir un net en brut pour ce statut ?"""
    return profil_de_la_fiche(affiliations, catalogue, statut, annee) is not None
