"""Cas types — le « cas général », par opposition au cas particulier.

Une simulation individuelle répond à « et moi ? ». Les cas types répondent à
« et globalement ? ». On croise un jeu de carrières représentatives avec un jeu
de générations, et l'on regarde comment la réforme déplace chacune d'elles.

Les carrières retenues suivent l'esprit des cas types du Conseil d'orientation
des retraites : elles ne prétendent pas décrire un individu réel, mais isoler
l'effet des règles à comportement donné. Elles couvrent volontairement les cas
extrêmes du système — le régime spécial à départ précoce et la carrière
interrompue — parce que ce sont eux que la réforme simulée déplace le plus.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, field, replace

from typing import TYPE_CHECKING

from .donnees.chargement import dans_un_instantane
from . import pont
from .somme import somme_ordonnee
from .types_du_pont.carriere import PROFIL_AUTOMATIQUE, PROFIL_SMIC, Carriere, Metier
from .types_du_pont.comparaison import Comparaison

if TYPE_CHECKING:  # pragma: no cover - annotation seulement
    from .donnees.effectifs import EffectifsRetraites
    from .donnees.simulateur import SimulateurDeDonnees as Simulateur


#: Les deux façons de dater le départ d'un cas type.
#:
#: ``droit`` est celle des résultats affichés : chaque génération liquide à
#: l'âge que SON droit lui ouvre. ``absolu`` est l'ancienne, gardée non comme
#: repli mais comme variante — l'âge écrit dans la grille, le même pour toutes
#: les générations, qui faisait partir la génération 1940 à soixante-quatre ans
#: en 2004 alors que la loi ne les lui a jamais demandés.
VARIANTES_LIQUIDATION: tuple[str, ...] = ("droit", "absolu")


@dataclass(frozen=True)
class CasType:
    """Une carrière de référence, indépendante de la génération."""

    code: str
    libelle: str
    affiliation: str
    age_debut: float
    #: L'âge de départ ÉCRIT. Il ne commande plus les résultats affichés : la
    #: règle ci-dessous le fait. Il reste parce que la variante ``absolu`` le
    #: lit, et parce qu'il est le point de départ de la recherche du point
    #: fixe — ce qui n'engage rien, la recherche ne s'arrêtant que sur un âge
    #: que le droit de la génération confirme.
    age_liquidation: float
    niveau_salaire: float
    #: Le défaut RÉSOUT le profil sur l'affiliation, et les fiches ci-dessous ne
    #: le nomment que là où elles en savent plus que l'affiliation : le
    #: sédentaire est de catégorie B et l'actif de catégorie C, ce que leur
    #: commentaire disait déjà sans que le modèle le lise.
    profil_carriere: str = PROFIL_AUTOMATIQUE
    sexe: str = "H"
    nombre_enfants: int = 0
    part_primes: float = 0.0
    interruptions_relatives: tuple[tuple[int, str], ...] = ()
    #: Caisses de ``effectifs_retraites.csv`` dont ce cas type porte les
    #: retraités. C'est par elles qu'il reçoit son POIDS dans les agrégats :
    #: voir :func:`poids_effectifs`. Une caisse réclamée par plusieurs cas types
    #: se partage entre eux, également sauf si chacun déclare la sienne.
    caisses: tuple[str, ...] = ()
    #: La part de ses caisses partagées que ce cas type porte, quand le
    #: partage n'est pas égal : ``(("cnracl", 0.2),)``. Ce que la caisse compte
    #: n'est pas une population homogène, et la part de chaque départ se
    #: publie (action 138, étape 3). Ou tous les cas types qui réclament une
    #: caisse dans la grille déclarent leur part, ou aucun : les parts déclarées
    #: sont ramenées à leur somme, si bien qu'un cas type seul de sa caisse,
    #: dans une grille réduite, la porte entière.
    parts_caisses: tuple[tuple[str, float], ...] = ()
    #: Ce qui DATE le départ, quand ce n'est pas un nombre. Trois règles, et
    #: chacune répond à la question « qu'est-ce qui, pour cette carrière-là,
    #: commande le départ ? ».
    #:
    #: ``taux_plein`` — le premier âge auquel la pension est SERVIE ENTIÈRE :
    #: l'âge d'ouverture si la durée requise y est atteinte, l'âge auquel elle
    #: l'est sinon, et de toute façon pas au-delà de l'âge d'annulation de la
    #: décote. Quand l'âge seul fait le taux, au régime général avant le 1er
    #: avril 1983, la durée n'y suffit pas (fiche ``decote_avant_1983``).
    #: C'est la règle du plus grand nombre, et celle des cas types du
    #: Conseil d'orientation des retraites : personne ne liquide volontairement
    #: avec huit trimestres de décote.
    #:
    #: ``ouverture`` — l'âge auquel le droit OUVRE la liquidation, sans égard
    #: à la durée. C'est celle des carrières dont un STATUT commande le départ :
    #: l'agent de conduite, l'agent des IEG. Leur cas type existe pour montrer
    #: ce départ-là. Elle suit tout ce que le droit fait varier — l'âge légal
    #: par génération, l'âge propre d'un régime spécial, et jusqu'à sa
    #: FERMETURE : l'agent de conduite né en 2000 est embauché après 2020,
    #: relève du régime général, et liquide donc à l'âge de celui-ci et non à
    #: cinquante-deux ans. La catégorie active l'a portée jusqu'au 14 octobre
    #: 2026 : le jaune pensions annexé au PLF 2027 a montré que ses agents n'en
    #: usent pas — les actifs de la CNRACL partent à 61,0 ans en 2025, trois
    #: ans et quart après l'ouverture du cas type, et 7,8 % seulement avec une
    #: décote (tableau B-5) —, et elle part depuis au taux plein, que le
    #: classement lui ouvre plus tôt qu'aux sédentaires (action 159, étape 5).
    #:
    #: ``services`` — l'âge d'entrée augmenté de :attr:`ecart_liquidation`
    #: années de services. La pension militaire ne s'ouvre pas à un âge mais à
    #: une durée : lui opposer un âge légal serait lui opposer ce que le droit
    #: ne lui oppose pas.
    regle_liquidation: str = "taux_plein"
    #: Le décalage que la règle applique à son âge de référence. Il ne sert
    #: plus qu'au militaire, où il porte la durée de services elle-même : le
    #: libéral l'a porté jusqu'au 22 septembre 2026 pour contourner un défaut du
    #: moteur, et l'a rendu avec lui.
    ecart_liquidation: float = 0.0
    commentaire: str = ""
    #: Sous les conventions de projection du COR seulement — la page Coût — :
    #: le statut des premières années, avant l'entrée dans le régime de
    #: l'affiliation, pendant
    #: :meth:`~retraite_notionnelle.donnees.macro.DonneesMacro.delai_entree_fonction_publique`
    #: années (action 147, étape 11 ; les deux fonctionnaires civils, au délai
    #: que mesurent les services du jaune pensions, depuis l'action 159,
    #: étape 5). Vide, la carrière n'a qu'un statut, et la page Cas types
    #: montre toujours celle-là : le droit d'une carrière, non une projection.
    affiliation_avant_entree: str = ""
    #: La série de ``macro/hypotheses_projection.yaml`` qui donne ce délai,
    #: génération par génération (:meth:`~retraite_notionnelle.donnees.macro.DonneesMacro.delai_entree`) :
    #: celle de l'État, que le COR fait croître de six ans d'ici la génération
    #: 2000, celle de la CNRACL ou celle des indépendants.
    serie_entree: str = "entree_fonction_publique"
    #: L'inaptitude au travail, reconnue à la demande de la pension (fiche
    #: ``inaptitude_au_travail``) : le taux plein dès l'âge légal, quelle que
    #: soit la durée (action 138, étape 7).
    inaptitude: bool = False
    #: La population dont ce cas type a la mortalité sur la page Coût, quand ce
    #: n'est pas celle que son diviseur lui rattache : une population de
    #: :class:`~retraite_notionnelle.donnees.mortalite.DonneesMortalite`
    #: (:func:`~retraite_notionnelle.cout._survies`). Vide, celle du diviseur.
    mortalite: str = ""

    def age_liquidation_pour(self, simulateur: Simulateur, generation: int,
                             variante: str = "droit") -> float:
        """L'âge auquel ce cas type liquide, étant né en ``generation`` : le
        portage le fixe (:func:`ages_de_la_grille`, ``ageDeDepart`` de
        ``moteur/js/pilote.js``) : le pilote Python, son jumeau, n'est plus
        appelé (action 161, étape 4)."""
        return ages_de_la_grille(simulateur, (self,), (generation,), variante)[
            (self.code, generation)]

    def construire(self, simulateur: Simulateur, generation: int,
                   variante: str = "droit") -> Carriere:
        return self.carriere_a(simulateur, generation,
                               self.age_liquidation_pour(simulateur, generation, variante))

    def carriere_a(self, simulateur: Simulateur, generation: int, age: float) -> Carriere:
        """La carrière de ce cas type liquidée à ``age``, et non à l'âge que
        le pilote fixe : celle que les indicateurs à chaque âge de départ
        balaient (``scripts/cycle_de_vie.py --ages``)."""
        delai = self._delai_d_entree(simulateur, generation)
        if delai > 0.0:
            return self._carriere_entree_tardive(simulateur, generation, age, delai)
        return self._carriere(simulateur, generation, age)

    def _delai_d_entree(self, simulateur: Simulateur, generation: int) -> float:
        """Les années que ce cas type, né en ``generation``, passe sous
        :attr:`affiliation_avant_entree` avant d'entrer dans son régime, sous
        les conventions du COR (:meth:`_carriere_entree_tardive`) ; zéro hors
        d'elles, ou sans autre statut avant l'entrée."""
        if not (self.affiliation_avant_entree and simulateur.parametres.conventions_cor):
            return 0.0
        return simulateur.macro.delai_entree(self.serie_entree, generation)

    def _carriere_entree_tardive(self, simulateur: Simulateur, generation: int,
                                 age_liquidation: float, delai: float) -> Carriere:
        """La carrière d'un assuré entré tard dans son régime : ses
        ``delai`` premières années sous :attr:`affiliation_avant_entree`, au
        même niveau de salaire, le reste dans le régime.

        L'âge de départ est celui que le pilote a fixé sur la carrière d'un
        seul statut : l'entrée tardive ne fait partir personne plus tard. Le
        pilote attendrait sinon que la petite pension du régime général soit
        elle aussi au taux plein — deux ans de plus pour la génération 1945,
        que le régime de l'État servait entière dès soixante ans —, ce
        qu'aucun fonctionnaire ne fait pour quelques euros.
        Le COR fait partir de même ses cas types au taux plein de leur régime
        principal.
        """
        carriere = simulateur.carriere_parcours(
            **self._options_d_entree_tardive(generation, age_liquidation, delai))
        return primes_projetees(carriere, simulateur.macro)

    def _options_d_entree_tardive(self, generation: int, age_liquidation: float,
                                  delai: float) -> dict:
        """Les options de la carrière d'un assuré entré tard dans son
        régime (:meth:`_carriere_entree_tardive`), celles de
        ``carriere_parcours`` : ses deux métiers, l'un après l'autre."""
        age_entree = self.age_debut + delai
        avant = self.affiliation_avant_entree
        # Le cas type du RCI représente aussi les commerçants. Pour les
        # années sans droits à cette complémentaire, on garde une activité
        # indépendante quand le premier métier finit avant la création du
        # NRIC (janvier 2004, décret 2004-848). Sinon, on suppose un emploi
        # salarié pour toute cette première période (action 197).
        if self.affiliation == "artisan" and generation + age_entree <= 2004:
            avant = "commercant"
        return {
            "annee_naissance": generation,
            "sexe": self.sexe,
            "metiers": [Metier(avant, self.age_debut, self.niveau_salaire),
                        Metier(self.affiliation, age_entree, self.niveau_salaire)],
            "age_liquidation": age_liquidation,
            "profil_carriere": self.profil_carriere,
            "interruptions": {
                int(generation + self.age_debut + decalage): motif
                for decalage, motif in self.interruptions_relatives
            },
            "nombre_enfants": self.nombre_enfants,
            "part_primes": self.part_primes,
            "identifiant": f"{self.libelle} (génération {generation})",
            **self._invalidite(),
        }

    def _invalidite(self) -> dict:
        """Ce que la carrière déclare de l'inaptitude (:attr:`inaptitude`)."""
        return {"invalidite": {"inaptitude": True}} if self.inaptitude else {}

    def options(self, generation: int, age_liquidation: float) -> dict:
        """Les options de la carrière d'un seul statut de ce cas type, né en
        ``generation`` et liquidé à ``age_liquidation`` : celles de
        ``carriere_simple``, du simulateur et de son portage, que
        ``scripts/cycle_de_vie.py`` passe au portage (action 161, étape 5)."""
        return {
            "annee_naissance": generation,
            "sexe": self.sexe,
            "affiliation": self.affiliation,
            "age_debut": self.age_debut,
            "age_liquidation": age_liquidation,
            "niveau_salaire": self.niveau_salaire,
            "profil_carriere": self.profil_carriere,
            "interruptions": {
                int(generation + self.age_debut + decalage): motif
                for decalage, motif in self.interruptions_relatives
            },
            "nombre_enfants": self.nombre_enfants,
            "part_primes": self.part_primes,
            "identifiant": f"{self.libelle} (génération {generation})",
            **self._invalidite(),
        }

    def _carriere(self, simulateur: Simulateur, generation: int,
                  age_liquidation: float) -> Carriere:
        carriere = simulateur.carriere_simple(**self.options(generation, age_liquidation))
        if not simulateur.parametres.conventions_cor:
            return carriere
        return primes_projetees(carriere, simulateur.macro)

    def pour_le_portage(self, simulateur: Simulateur, generation: int) -> dict:
        """Ce que le portage lit de ce cas type, né en ``generation``, pour
        dater son départ (``ageDeDepart`` de ``moteur/js/pilote.js``,
        ``pont.ages_de_depart``) et bâtir sa carrière
        (``pont.carrieres_de_la_grille``) sous les paramètres de
        ``simulateur`` : ce que sa règle lit ; les options de sa carrière d'un
        seul statut (:meth:`options`), sans l'âge, que la recherche fait
        varier ; et, s'il entre tard dans son régime sous les conventions du
        COR, les options de sa carrière de deux métiers
        (:meth:`_options_d_entree_tardive`), ``None`` sinon. Le Python garde
        la définition du cas type et ses conventions ; le portage, le moteur
        qui le date et le bâtit."""
        options = self.options(generation, 0.0)
        del options["age_liquidation"]
        entree = None
        delai = self._delai_d_entree(simulateur, generation)
        if delai > 0.0:
            entree = self._options_d_entree_tardive(generation, 0.0, delai)
            del entree["age_liquidation"]
            entree["metiers"] = [asdict(metier) for metier in entree["metiers"]]
        return {
            "regle": {"age_liquidation": self.age_liquidation,
                      "regle_liquidation": self.regle_liquidation,
                      "age_debut": self.age_debut,
                      "ecart_liquidation": self.ecart_liquidation},
            "options": options,
            "entree": entree,
        }


#: Les années dont le portage reçoit le traitement relatif
#: (:func:`primes_projetees_en_donnees`) : toutes celles qu'une carrière de la
#: grille du coût peut porter, de la génération 1878 entrée à seize ans aux
#: départs de la génération 2022, avec de la marge. Une ligne d'une autre année
#: arrête le portage, au lieu de garder sa part des primes.
ANNEES_DU_TRAITEMENT_RELATIF = range(1850, 2151)


def traitements_relatifs(macro) -> dict[str, dict[int, float]]:
    """Le traitement indiciaire de chaque statut à primes des cas types,
    rapporté au salaire moyen, année par année, 1 en 2025 : celui de la caisse
    qui le pensionne
    (:meth:`~retraite_notionnelle.donnees.macro.DonneesMacro.traitement_indiciaire_relatif`).

    Le statut d'avant l'entrée (:attr:`CasType.affiliation_avant_entree`) y est
    aussi, à 1 : un contractuel cotise au régime général et à l'Ircantec sur
    toute sa paie, et rien n'y dépend de la part de ses primes. Un statut
    absent arrête :func:`primes_projetees` et le portage, au lieu de garder sa
    part."""
    series: dict[str, dict[int, float]] = {}
    for cas in GRILLE_DU_COUT:
        if cas.part_primes > 0.0:
            (caisse,) = cas.caisses
            series[cas.affiliation] = {annee: macro.traitement_indiciaire_relatif(caisse, annee)
                                       for annee in ANNEES_DU_TRAITEMENT_RELATIF}
            if cas.affiliation_avant_entree:
                series[cas.affiliation_avant_entree] = dict.fromkeys(
                    ANNEES_DU_TRAITEMENT_RELATIF, 1.0)
    return series


def primes_projetees(carriere: Carriere, macro) -> Carriere:
    """La carrière d'un cas type de fonctionnaire, son traitement et ses primes
    portés comme ils ont évolué, puis comme le COR les projette.

    Le cas type dit la paie et la part des primes de 2025. Le traitement d'une
    autre année est celui de 2025, fois le traitement relatif de sa caisse
    (:func:`traitements_relatifs`) ; la pension de la fonction publique, qui
    s'y liquide, en suivait sans cela le salaire moyen.

    APRÈS 2025, il décroche du salaire moyen jusqu'en 2037, et la part des
    primes monte d'autant, au fil des générations : la rémunération totale ne
    bouge pas (annexe méthodologique du rapport du COR de juin 2026, note 40).
    La pension des systèmes notionnels, qui cotisent sur la rémunération
    entière, ne bouge pas non plus.

    AVANT 2025, il était plus haut, et les primes ne l'étaient pas moins pour
    autant : elles suivent le salaire moyen, et la rémunération est la somme
    des deux. Un civil de l'État gagnait ainsi en 2005 un dixième de plus,
    rapporté au salaire moyen, qu'en 2025, ses primes faisant 16 % de sa paie
    et non 18 (action 197 ; de 2019 à 2024 seulement et d'une même série pour
    toutes les caisses, action 147, étape 9).

    Une même formule fait les deux : la paie est la somme du traitement et des
    primes de 2025, sans tomber sous celle de 2025. Seuls les cas types la
    suivent, et sous ``Parametres.conventions_cor`` seulement, que la page Coût
    allume : une personne qui saisit sa part des primes dit la sienne, et la
    page Cas types montre le droit des carrières, non une projection du COR.
    """
    series = traitements_relatifs(macro)

    def projetee(ligne):
        if not ligne.part_primes > 0.0:
            return ligne
        relatif = series[ligne.affiliation][ligne.annee]
        if relatif == 1.0:
            return ligne
        traitement = (1.0 - ligne.part_primes) * relatif
        paie = max(1.0, traitement + ligne.part_primes)
        return replace(ligne, revenu=ligne.revenu * paie, part_primes=1.0 - traitement / paie)

    lignes = [projetee(ligne) for ligne in carriere.lignes]
    if all(nouvelle is ancienne for nouvelle, ancienne in zip(lignes, carriere.lignes)):
        return carriere
    # Les seules lignes changent, comme ``Carriere.avec_lignes`` les change :
    # la carrière nue que rend le pont n'a pas cette méthode des règles.
    return replace(carriere, lignes=lignes)


def primes_projetees_en_donnees(simulateur: Simulateur) -> dict[str, dict[int, float]] | None:
    """Ce que le portage lit pour projeter la paie d'un cas type de
    fonctionnaire comme :func:`primes_projetees` (``primesProjetees`` de
    ``pont.mjs``) : le traitement indiciaire de chaque statut, rapporté au
    salaire moyen, année par année (:func:`traitements_relatifs`), sous les
    conventions du COR ; ``None`` hors d'elles, où la carrière garde sa part.
    La convention reste au Python, qui lit les mesures et l'hypothèse ; le
    portage n'en reçoit que les nombres."""
    if not simulateur.parametres.conventions_cor:
        return None
    return traitements_relatifs(simulateur.macro)


#: Les départs pour ancienneté de la CNRACL en 2025, au jaune pensions annexé
#: au PLF 2027 (tableau B-5, ``macro/caracteristiques_fonction_publique.csv``) :
#: en catégorie active, sédentaires, en carrière longue — ceux-ci sédentaires
#: aussi, le tableau B-3bis ne comptant d'actifs que les 10 597 premiers. Un
#: départ sur cinq est actif, et la grille n'en avait qu'un : la caisse entière
#: partait au taux plein de la catégorie active (action 138, étape 3). Le flux,
#: non le stock, que le jaune ne partage pas : ses retraités les plus âgés
#: comptaient plus d'actifs — les infirmiers l'étaient tous avant 2010 —, mais
#: la page Coût se joue dans la projection, que le flux d'aujourd'hui fait.
DEPARTS_CNRACL_2025 = {"active": 10_597, "sedentaire": 27_477, "carriere_longue": 15_054}
PART_ACTIVE_CNRACL = (DEPARTS_CNRACL_2025["active"]
                      / somme_ordonnee(DEPARTS_CNRACL_2025.values()))

#: Ce que le minimum garanti fait des départs sédentaires de la CNRACL,
#: carrières longues comprises, en 2025 (jaune pensions annexé au PLF 2027).
#: Un sur quatre y est porté : 26,5 % des sédentaires, 28,4 % des carrières
#: longues (tableau B-5). Ceux que la caisse y porte ont l'indice 413 (tableau
#: 83 : 415 à la territoriale, 407 à l'hospitalière, pesés des départs du
#: tableau 80) ; les autres ont celui qui rend aux sédentaires leur moyenne
#: (B-5 : 489,5 et 485,6). Un seul agent moyen n'avait jamais le minimum, que
#: son indice passait, et sa pension manquait d'autant (action 197).
PARTS_AU_MINIMUM_CNRACL_2025 = {"sedentaire": 0.265, "carriere_longue": 0.284}
INDICES_CNRACL_2025 = {"sedentaire": 489.5, "carriere_longue": 485.6}
#: ``versant: (départs au minimum garanti, leur indice)``.
AU_MINIMUM_CNRACL_2025 = {"fpt": (16_390, 415), "fph": (6_911, 407)}


def _moyenne_des_sedentaires(valeurs: Mapping[str, float]) -> float:
    """La moyenne des sédentaires et des carrières longues de la CNRACL,
    pesée de leurs départs de 2025."""
    return (somme_ordonnee(DEPARTS_CNRACL_2025[champ] * v for champ, v in valeurs.items())
            / somme_ordonnee(DEPARTS_CNRACL_2025[champ] for champ in valeurs))


PART_AU_MINIMUM_CNRACL = _moyenne_des_sedentaires(PARTS_AU_MINIMUM_CNRACL_2025)
INDICE_AU_MINIMUM_CNRACL = (
    somme_ordonnee(n * indice for n, indice in AU_MINIMUM_CNRACL_2025.values())
    / somme_ordonnee(n for n, _ in AU_MINIMUM_CNRACL_2025.values()))
INDICE_HORS_MINIMUM_CNRACL = (
    (_moyenne_des_sedentaires(INDICES_CNRACL_2025)
     - PART_AU_MINIMUM_CNRACL * INDICE_AU_MINIMUM_CNRACL) / (1.0 - PART_AU_MINIMUM_CNRACL))

#: Les départs pour ancienneté des civils de l'État en 2025, au même jaune
#: (tableau B-4, La Poste et Orange compris, comme la caisse que la DREES
#: compte) : sédentaires hors carrières longues, actifs ouverts à cinquante-sept
#: ans et à cinquante-deux, en carrière longue — ceux-ci sédentaires, les
#: actifs du tableau B-3 n'étant que les 8 899 des deux catégories actives. Le
#: sédentaire de catégorie B portait la caisse entière : un départ sur cinq est
#: actif (action 138, étape 3).
DEPARTS_ETAT_CIVILS_2025 = {"sedentaire": 28_209, "active_57": 5_552,
                            "active_52": 3_347, "carriere_longue": 4_704}
PART_ACTIVE_ETAT = (DEPARTS_ETAT_CIVILS_2025["active_57"]
                    / somme_ordonnee(DEPARTS_ETAT_CIVILS_2025.values()))
PART_SUPER_ACTIVE_ETAT = (DEPARTS_ETAT_CIVILS_2025["active_52"]
                          / somme_ordonnee(DEPARTS_ETAT_CIVILS_2025.values()))

#: Les nouveaux retraités de droit direct du régime général de 2020 à 2024,
#: par type de pension, aux séries labellisées de la Cnav
#: (``regimes/nouveaux_retraites_cnav.csv``) : un sur douze part pour
#: inaptitude au travail, presque autant en ex-invalides, et la Cnav n'avait
#: que des pensions normales (action 138, étape 7). Le flux, comme pour la
#: CNRACL : le poids d'un cas type est sa part de la caisse à la liquidation,
#: sa mortalité faisant ensuite le stock.
DEPARTS_CNAV_2020_2024 = {"normale": 2_815_070, "ex_invalide": 298_196,
                          "inaptitude": 284_204}
PART_INAPTES_CNAV = (DEPARTS_CNAV_2020_2024["inaptitude"]
                     / somme_ordonnee(DEPARTS_CNAV_2020_2024.values()))
PART_EX_INVALIDES_CNAV = (DEPARTS_CNAV_2020_2024["ex_invalide"]
                          / somme_ordonnee(DEPARTS_CNAV_2020_2024.values()))
#: Ce que chacune des quatre carrières du privé porte de la Cnav : le reste,
#: également, faute de savoir combien de ses retraités ont été cadres.
PART_PRIVE_CNAV = (1.0 - PART_INAPTES_CNAV - PART_EX_INVALIDES_CNAV) / 4

#: Jeu de cas types couvrant les principales configurations du système.
CAS_TYPES: tuple[CasType, ...] = (
    CasType(
        code="smic_carriere_complete",
        libelle="Salarié au niveau du SMIC, carrière complète",
        affiliation="salarie_prive_non_cadre",
        # Le SMIC de chaque année, à temps complet, et non une part fixe du
        # salaire moyen : 0,55 l'arrondissait, quand il en a valu 0,40 en 1970
        # et 0,52 en 2024 (action 147, étape 16).
        age_debut=18, age_liquidation=64, niveau_salaire=1.0,
        profil_carriere=PROFIL_SMIC,
        caisses=("cnav",),
        parts_caisses=(("cnav", PART_PRIVE_CNAV),),
        commentaire="Carrière longue à bas salaire : le cas où les minima pèsent le plus.",
    ),
    CasType(
        code="salaire_moyen",
        libelle="Salarié au salaire moyen",
        affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=64, niveau_salaire=1.0,
        caisses=("cnav",),
        parts_caisses=(("cnav", PART_PRIVE_CNAV),),
        commentaire="Référence centrale.",
    ),
    CasType(
        code="cadre",
        libelle="Cadre du privé",
        affiliation="salarie_prive_cadre",
        age_debut=23, age_liquidation=64, niveau_salaire=2.2,
        caisses=("cnav",),
        parts_caisses=(("cnav", PART_PRIVE_CNAV),),
        commentaire="Forte part de rémunération au-dessus du plafond.",
    ),
    CasType(
        code="carriere_interrompue",
        libelle="Carrière interrompue (5 ans hors emploi)",
        affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=64, niveau_salaire=0.9,
        sexe="F", nombre_enfants=2,
        caisses=("cnav",),
        parts_caisses=(("cnav", PART_PRIVE_CNAV),),
        interruptions_relatives=tuple((decalage, "education_enfant") for decalage in range(8, 13)),
        commentaire=(
            "Cinq années sans cotisation. Le système actuel les couvre par des "
            "trimestres assimilés, par l'AVPF (qui porte au compte un salaire au SMIC) et par la majoration de durée d'assurance ; le compte "
            "notionnel ne couvre rien. Les deux premiers ne se voient guère ici : "
            "sur une carrière de plus de vingt-cinq années portées au compte, "
            "les années au SMIC n'entrent pas dans les vingt-cinq meilleures, et "
            "les trimestres assimilés ne servent que si la durée requise n'est "
            "pas atteinte. C'est un résultat, pas une omission."
        ),
    ),
    CasType(
        code="fonctionnaire_sedentaire",
        libelle="Fonctionnaire sédentaire (catégorie B)",
        affiliation="fonctionnaire_etat",
        age_debut=22, age_liquidation=64, niveau_salaire=1.2,
        part_primes=0.18,
        profil_carriere="public_categorie_b",
        caisses=("fonction_publique_etat_civile",),
        parts_caisses=(("fonction_publique_etat_civile",
                        1.0 - PART_ACTIVE_ETAT - PART_SUPER_ACTIVE_ETAT),),
        affiliation_avant_entree="contractuel_public",
        commentaire="Traitement indiciaire hors primes ; les primes relèvent du RAFP.",
    ),
    CasType(
        code="fonctionnaire_actif",
        libelle="Fonctionnaire de catégorie active (départ anticipé)",
        affiliation="fonctionnaire_territorial_hospitalier_actif",
        # L'agent actif moyen des départs de 2025 à la CNRACL, au jaune pensions
        # annexé au PLF 2027 (tableau B-5 ; action 159, étape 5) : mis en
        # paiement à 61,0 ans, à l'indice 508, après 127,6 trimestres de
        # services, 7,8 % seulement avec une décote. Le cas type partait à
        # l'âge d'ouverture, au niveau de 1,1 salaire moyen : trois ans et
        # quart trop tôt, sur un traitement d'un cinquième trop haut, deux
        # erreurs qui se compensaient. Le taux plein rend le départ, à
        # soixante-deux ans pour la génération qui part en 2025 ; le niveau de
        # 0,9, l'indice ; l'entrée tardive de la page Coût, les services.
        age_debut=22, age_liquidation=62, niveau_salaire=0.9,
        part_primes=0.22,
        profil_carriere="public_categorie_c",
        caisses=("cnracl",),
        parts_caisses=(("cnracl", PART_ACTIVE_CNRACL),),
        affiliation_avant_entree="contractuel_public",
        serie_entree="entree_cnracl",
        commentaire=(
            "Aide-soignant, agent technique territorial : l'emploi est classé, "
            "et l'article L. 24 lui ouvre la pension cinq ans avant les "
            "sédentaires — cinquante-cinq ans jusqu'à la génération 1956, "
            "cinquante-sept ensuite, cinquante-neuf pour celles que la réforme "
            "de 2023 atteint. Il ne part pas pour autant à cet âge : comme les "
            "actifs de la CNRACL, mis en paiement à 61 ans en 2025 et presque "
            "tous sans décote, il attend le taux plein, que le classement lui "
            "ouvre plus tôt qu'aux sédentaires."
        ),
    ),
    CasType(
        code="militaire",
        libelle="Militaire non officier (radiation après vingt-sept ans et demi de services)",
        affiliation="militaire",
        # Le militaire moyen des départs pour ancienneté du jaune budgétaire
        # (annexe au PLF 2026, action 152) : 110,1 trimestres de services et
        # une radiation à 48,7 ans en 2024 (tableau B-3) ; un indice de
        # liquidation qui vaut de 0,83 à 0,98 salaire moyen de 2003 à 2024,
        # 0,90 en moyenne (tableau 98), soit 1,15 salaire moyen primes
        # comprises, le profil de l'État portant la solde de la radiation à
        # 1,05 fois sa moyenne. Le cas type partait à quarante-quatre ans
        # après vingt-cinq ans de services, au niveau de 0,95 salaire moyen :
        # un non-officier des armées parti tôt, quand il porte le poids de tous.
        age_debut=21, age_liquidation=48.5, niveau_salaire=1.15,
        part_primes=0.25,
        caisses=("fonction_publique_etat_militaire",),
        regle_liquidation="services", ecart_liquidation=27.5,
        commentaire=(
            "La pension militaire ne s'ouvre pas à un âge mais à une durée : "
            "dix-sept ans de services pour un non-officier. C'est le départ le "
            "plus précoce du système, et celui qu'un compte notionnel déplace le plus : plus de trente ans de rente pour vingt-sept ans et demi de cotisations. "
            "Le cas type est le militaire moyen des départs de 2024, radié à "
            "quarante-huit ans et demi, à la solde moyenne de tous, officiers "
            "compris. Il lui manque les bénéfices de campagne et les "
            "bonifications de service aérien, que le simulateur ne saisit pas. "
            "La solde indiciaire seule ouvre des droits ; les indemnités, plus "
            "lourdes que les primes de la fonction publique civile, relèvent du "
            "RAFP."
        ),
    ),
    CasType(
        code="agent_sncf_conduite",
        libelle="Agent de conduite SNCF",
        affiliation="agent_sncf_conduite",
        age_debut=20, age_liquidation=52, niveau_salaire=1.1,
        caisses=("sncf",),
        regle_liquidation="ouverture",
        commentaire=(
            "Écart à l'âge de référence parmi les plus élevés du système : "
            "cinquante ans jusqu'aux départs de 2016, cinquante-quatre au terme "
            "de la montée en charge. Entré avant 2009, il ajoute à ses services "
            "jusqu'à cinq ans de bonification de traction. Le régime est fermé "
            "aux embauches depuis 2020, et la règle en tire la conséquence : la "
            "génération 2000, entrée après la fermeture, relève du régime "
            "général et liquide à l'âge de celui-ci."
        ),
    ),
    CasType(
        code="agent_ieg",
        libelle="Agent des industries électriques et gazières",
        affiliation="agent_ieg",
        age_debut=21, age_liquidation=57, niveau_salaire=1.4,
        caisses=("cnieg",),
        regle_liquidation="ouverture",
        commentaire=(
            "Régime spécial fermé aux embauches depuis 2023. L'agent, à qui le "
            "calcul prête dix-sept ans de services actifs, part à l'âge du "
            "millésime de départ : cinquante-cinq ans jusqu'en 2016, "
            "cinquante-neuf à compter de 2034."
        ),
    ),
    CasType(
        code="artisan",
        libelle="Artisan",
        affiliation="artisan",
        age_debut=24, age_liquidation=64, niveau_salaire=0.9,
        caisses=("rci_complementaire",),
        commentaire="Assiette de cotisation plus faible que celle d'un salarié.",
    ),
    CasType(
        code="exploitant_agricole",
        libelle="Chef d'exploitation agricole",
        affiliation="exploitant_agricole",
        age_debut=20, age_liquidation=64, niveau_salaire=0.5,
        caisses=("msa_exploitants",),
        commentaire=(
            "Retraite majoritairement forfaitaire aujourd'hui : la part non "
            "contributive disparaît intégralement dans les systèmes notionnels."
        ),
    ),
    CasType(
        code="profession_liberale",
        libelle="Profession libérale",
        affiliation="profession_liberale",
        age_debut=27, age_liquidation=66, niveau_salaire=1.9,
        caisses=("cnavpl",),
        commentaire="Régime de base CNAVPL et complémentaire Cipav, la section par "
                    "défaut, à 1,9 salaire moyen depuis le 1er janvier 2027 : il y "
                    "touche 2 282 € par mois en 2024, sept dixièmes des carrières "
                    "complètes que la DREES observe (3 220 €), comme il le faisait à "
                    "1,5 quand la Cipav était servie trop haut ; il en touchait la "
                    "moitié une fois ses classes corrigées. "
                    "Un libéral d'une section spécialisée — auxiliaires "
                    "médicaux, pharmaciens, notaires — aurait un complémentaire "
                    "différent, et celui-là n'est pas paramétré. Il a porté "
                    "jusqu'au 22 septembre 2026 une règle à lui, « ouverture plus "
                    "deux ans », qui n'était qu'un contournement : le moteur ne "
                    "savait pas opposer de durée à une carrière tout en points, et "
                    "le taux plein lui rendait donc l'âge d'ouverture. Le défaut "
                    "corrigé, la règle ordinaire le date comme les autres, et le "
                    "COR la confirme — son cas type n° 13, un médecin libéral de "
                    "secteur 1 né en 1960, « peut prétendre à un départ à 62 ans » "
                    "et « atteint le taux plein à 66 ans et 9 mois », quand cette "
                    "fiche donne 62,00 et 67,00 pour la même génération."),
    CasType(
        code="contractuel_public",
        libelle="Agent contractuel de la fonction publique",
        affiliation="contractuel_public",
        age_debut=24, age_liquidation=64, niveau_salaire=0.85,
        caisses=("ircantec",),
        commentaire="Régime général + Ircantec.",
    ),
)

def _cas(code: str) -> CasType:
    return next(cas for cas in CAS_TYPES if cas.code == code)


#: Les deux agents SÉDENTAIRES de la CNRACL, que la page Coût pèse avec
#: l'actif et que la page Cas types ne montre pas : la même carrière de
#: catégorie C, hors de l'emploi classé. Ils partent au taux plein des
#: sédentaires — ceux de la CNRACL sont mis en paiement à 64,0 ans en 2025,
#: trois ans après les actifs (tableau B-5). L'un est de ceux que le minimum
#: garanti porte, à petit indice et entré très tard à la caisse
#: (:data:`AGENT_AU_MINIMUM_CNRACL`) ; celui-ci, des autres, à l'indice 516
#: contre 508 à l'actif, d'où son niveau, et entré tard aussi
#: (``entree_cnracl_sedentaire``). Les trois portent la caisse dans la
#: proportion de leurs départs (:data:`PART_ACTIVE_CNRACL`,
#: :data:`PART_AU_MINIMUM_CNRACL`). Le code de chacun dit de quel cas type il
#: est la variante : les poids que la page affiche l'y rapportent
#: (:func:`cas_type_affiche`).
AGENT_SEDENTAIRE_CNRACL = replace(
    _cas("fonctionnaire_actif"),
    code="fonctionnaire_actif~sedentaire",
    libelle="Agent sédentaire de la fonction publique territoriale ou hospitalière",
    affiliation="fonctionnaire_territorial_hospitalier",
    age_liquidation=64,
    niveau_salaire=round(0.9 * INDICE_HORS_MINIMUM_CNRACL / 508, 2),
    parts_caisses=(("cnracl", (1.0 - PART_ACTIVE_CNRACL) * (1.0 - PART_AU_MINIMUM_CNRACL)),),
    serie_entree="entree_cnracl_sedentaire",
    commentaire=(
        "Agent technique, adjoint administratif territorial ou hospitalier, "
        "hors catégorie active : trois départs sur cinq de la CNRACL. La "
        "pension ne s'ouvre qu'à l'âge légal, et il part au taux plein."
    ),
)

#: Celui que le minimum garanti porte : un départ sédentaire sur quatre, à
#: l'indice 413, au taux de 39 % avant le minimum (tableaux 83 et 85).
AGENT_AU_MINIMUM_CNRACL = replace(
    AGENT_SEDENTAIRE_CNRACL,
    code="fonctionnaire_actif~au_minimum",
    libelle="Agent territorial ou hospitalier au minimum garanti",
    niveau_salaire=round(0.9 * INDICE_AU_MINIMUM_CNRACL / 508, 2),
    parts_caisses=(("cnracl", (1.0 - PART_ACTIVE_CNRACL) * PART_AU_MINIMUM_CNRACL),),
    serie_entree="entree_cnracl_au_minimum",
    commentaire=(
        "Agent d'entretien, agent des écoles : titularisé tard, à petit "
        "indice, il a une vingtaine d'années de services, et le minimum "
        "garanti relève sa pension."
    ),
)

#: Les deux fonctionnaires ACTIFS de l'État, que la page Coût pèse avec le
#: sédentaire de catégorie B et que la page Cas types ne montre pas : la même
#: carrière, dans un emploi classé. Les actifs ouverts à cinquante-sept ans —
#: douaniers de la surveillance, instituteurs d'hier — sont mis en paiement à
#: 61,9 ans en 2025, à l'indice 757,9 contre 735,3 aux sédentaires ; ceux
#: ouverts à cinquante-deux — policiers, surveillants pénitentiaires —, à 58,3
#: ans, à l'indice 768,2, avec 22,9 trimestres de bonification du cinquième
#: (tableau B-4). Chacun part au
#: taux plein de sa catégorie, et porte la caisse dans la proportion de ses
#: départs (:data:`PART_ACTIVE_ETAT`, :data:`PART_SUPER_ACTIVE_ETAT`).
FONCTIONNAIRE_ACTIF_ETAT = replace(
    _cas("fonctionnaire_sedentaire"),
    code="fonctionnaire_sedentaire~actif",
    libelle="Fonctionnaire de l'État de catégorie active",
    affiliation="fonctionnaire_etat_actif",
    age_liquidation=62,
    niveau_salaire=round(1.2 * 757.9 / 735.3, 2),
    parts_caisses=(("fonction_publique_etat_civile", PART_ACTIVE_ETAT),),
    commentaire=(
        "Douanier de la surveillance, instituteur d'avant le corps des "
        "professeurs des écoles : "
        "l'emploi classé ouvre la pension cinq ans avant les sédentaires, et "
        "il part au taux plein de sa catégorie."
    ),
)
FONCTIONNAIRE_SUPER_ACTIF_ETAT = replace(
    _cas("fonctionnaire_sedentaire"),
    code="fonctionnaire_sedentaire~super_actif",
    libelle="Fonctionnaire de l'État de catégorie super-active",
    affiliation="policier",
    age_liquidation=57,
    niveau_salaire=round(1.2 * 768.2 / 735.3, 2),
    parts_caisses=(("fonction_publique_etat_civile", PART_SUPER_ACTIVE_ETAT),),
    commentaire=(
        "Policier, et le surveillant de prison avec lui, qui n'a ses règles que "
        "depuis 1996 : la pension s'ouvre dix ans avant les sédentaires, la "
        "bonification du cinquième s'ajoute aux services, et il part au taux "
        "plein de sa catégorie."
    ),
)

#: L'INAPTE de la Cnav, que la page Coût pèse avec les quatre carrières du
#: privé et que la page Cas types ne montre pas (action 138, étape 7) : les
#: nouveaux retraités de 2021 pour inaptitude au travail hors ex-invalides,
#: que la Cnav décrit (étude 2023-014, tableaux 2 à 4), anciens titulaires de
#: l'AAH et autres inaptes, entrés à vingt ans, avec 116 trimestres en
#: moyenne, dont quelque 76 cotisés, et un salaire annuel moyen de 68 % du
#: SMIC. Le chômage fait l'essentiel de leurs périodes assimilées, et se mêle
#: à l'emploi à tout âge jusque vers cinquante ans (graphiques 1 et 5 à 8) :
#: le cas type passe au chômage indemnisé une année sur trois, de vingt et un
#: à quarante-huit ans, l'AVPF, la majoration pour enfants et la maladie, qu'il
#: n'a pas, se fondant dans son chômage. À 0,90 SMIC, il a le salaire annuel
#: moyen publié, né en 1959 et parti en 2021 ; jusqu'au 19 octobre 2026, ses
#: 116 trimestres étaient tous cotisés, à 70 % du SMIC, pour 55 %. Il porte la
#: part de la caisse que ses départs lui donnent (:data:`PART_INAPTES_CNAV`) et
#: vit au rythme des inaptes de la Cnav, quatre ans de moins à 62 ans que les
#: pensions normales (Cadr'@ge n° 40, ``esperances_vie_pensions_cnav.csv``).
#: Variante du salarié au SMIC, auquel les poids que la page affiche le
#: rapportent (:func:`cas_type_affiche`).
INAPTE_CNAV = replace(
    _cas("smic_carriere_complete"),
    code="smic_carriere_complete~inapte",
    libelle="Salarié reconnu inapte au travail",
    age_debut=20, niveau_salaire=0.9,
    interruptions_relatives=(
        tuple((decalage, "chomage_indemnise") for decalage in range(1, 29, 3))
        + tuple((decalage, "inactivite") for decalage in range(29, 50))),
    parts_caisses=(("cnav", PART_INAPTES_CNAV),),
    inaptitude=True,
    mortalite="cnav_inaptitude",
    commentaire=(
        "À 0,90 SMIC de vingt à quarante-sept ans, au chômage une année sur "
        "trois, sans activité après quarante-huit ans : reconnu inapte au "
        "travail à la demande de sa pension, il a le taux plein dès l'âge "
        "légal, quelle que soit sa durée — soixante-deux ans, que la réforme "
        "de 2023 lui garde. Sous la proposition, son compte porte de son "
        "chômage ce que d'autres cotisent pour lui, à la base depuis 1994 et aux "
        "complémentaires ; il se liquide à l'âge légal de tous, et l'invalidité "
        "le couvre jusque-là."
    ),
)

#: L'EX-INVALIDE de la Cnav, que la page Coût pèse avec les quatre carrières
#: du privé et que la page Cas types ne montre pas (action 138, étape 7) : les
#: nouveaux retraités de 2021 dont la pension de vieillesse a remplacé la
#: pension d'invalidité (L. 341-15), que la Cnav décrit (étude 2023-014,
#: tableaux 2 à 4 et graphique 3) — un premier trimestre l'année de leurs
#: dix-huit ans, 171 trimestres en moyenne, dont 64 % cotisés, un salaire
#: annuel moyen de 97 % du SMIC de 2021. Entré en invalidité l'année de ses
#: quarante-six ans, il a la part cotisée publiée : le chômage, la maladie et
#: l'AVPF, qui font avec l'invalidité le reste de leur durée, se fondent dans
#: la sienne, quand, à cinquante-cinq ans, un ex-invalide sur quatre travaille
#: encore et la moitié touche sa pension d'invalidité (graphique 3). À
#: 1,29 SMIC, il a le salaire annuel moyen publié, né en 1959 et parti en
#: 2021, quand le SMIC de chaque année, que ce salaire revalorise sur les
#: prix, n'en ferait que 75 %. Il porte la part de la caisse que ses départs
#: lui donnent (:data:`PART_EX_INVALIDES_CNAV`) et vit au rythme des
#: ex-invalides de la Cnav, à soixante-deux ans six ans de moins que les
#: pensions normales chez les hommes et quatre chez les femmes, plus vite que
#: les inaptes (Cadr'@ge n° 40, ``esperances_vie_pensions_cnav.csv``).
#: Variante du salarié au SMIC, auquel les poids que la page affiche le
#: rapportent (:func:`cas_type_affiche`).
EX_INVALIDE_CNAV = replace(
    _cas("smic_carriere_complete"),
    code="smic_carriere_complete~ex_invalide",
    libelle="Salarié ex-invalide",
    age_liquidation=62, niveau_salaire=1.29,
    interruptions_relatives=tuple((decalage, "invalidite") for decalage in range(28, 52)),
    parts_caisses=(("cnav", PART_EX_INVALIDES_CNAV),),
    mortalite="cnav_ex_invalide",
    commentaire=(
        "À 1,29 SMIC de dix-huit à quarante-cinq ans, en invalidité ensuite : "
        "à l'âge légal, la pension de vieillesse remplace sa pension "
        "d'invalidité, au taux plein quelle que soit sa durée — soixante-deux "
        "ans, que la réforme de 2023 lui garde. Sous la proposition, son compte "
        "se liquide à l'âge légal de tous, et l'invalidité, où seul un tiers "
        "cotise, sur un forfait, le couvre jusque-là."
    ),
)

#: La grille de la page Coût. L'artisan y représente tous les titulaires
#: d'une rente RCI, même après un bref passage chez les indépendants.
#: La carrière mixte ne vaut que pour cette grille, sous les conventions
#: de projection. Le cas individuel et la grille des avantages restent
#: ceux d'un artisan sur toute la carrière.
GRILLE_DU_COUT: tuple[CasType, ...] = tuple(
    replace(cas, affiliation_avant_entree="salarie_prive_non_cadre",
            serie_entree="entree_independants") if cas.code == "artisan" else cas
    for cas in CAS_TYPES
) + (
    AGENT_SEDENTAIRE_CNRACL, AGENT_AU_MINIMUM_CNRACL, FONCTIONNAIRE_ACTIF_ETAT,
    FONCTIONNAIRE_SUPER_ACTIF_ETAT, INAPTE_CNAV, EX_INVALIDE_CNAV)

#: La carrière HEURTÉE de la maquette Osiris de la DSS (étude d'impact du
#: projet de loi instituant un système universel de retraite, 2020, p. 202) :
#: le non-cadre au salaire moyen du tiers inférieur à chaque âge, environ
#: 30 000 € par an quand le salaire moyen en fait 38 000, qui perd son emploi à
#: quarante-deux ans. L'ARE deux ans, l'ASS deux ans, puis un an et demi de
#: chômage non indemnisé, que deux années portent : le droit n'en valide que
#: quatre trimestres, un an après la fin de l'indemnisation. Inactif ensuite,
#: jusqu'au départ.
#:
#: Elle n'est d'AUCUNE des deux grilles, et c'est au propriétaire d'en décider
#: (action 138, étape 19, 18 octobre 2026) : partie au taux plein par l'âge,
#: soixante-cinq puis soixante-sept ans, elle fait partir la grille plus tard
#: que la France réelle à tout poids qu'on lui donne dans la Cnav — 0,56 an en
#: moyenne à 12 %, la part des départs au taux plein par l'âge des nés en 1950
#: et 1953 (EIR), au lieu de 0,29 —, la grille n'ayant pas les départs
#: anticipés qui la compenseraient, carrières longues, inaptitude, invalidité.
CARRIERE_HEURTEE = CasType(
    code="carriere_heurtee",
    libelle="Carrière heurtée (chômage à 42 ans)",
    affiliation="salarie_prive_non_cadre",
    age_debut=22, age_liquidation=67, niveau_salaire=0.79,
    caisses=("cnav",),
    interruptions_relatives=(
        tuple((decalage, "chomage_indemnise") for decalage in (20, 21))
        + tuple((decalage, "chomage_solidarite") for decalage in (22, 23))
        + tuple((decalage, "chomage_non_indemnise") for decalage in (24, 25))
        + tuple((decalage, "inactivite") for decalage in range(26, 49))),
    commentaire=(
        "Vingt ans d'emploi, puis le chômage et l'inactivité. Le système "
        "actuel valide les trimestres de l'ARE, de l'ASS et d'un an "
        "de chômage non indemnisé, et l'Agirc-Arrco donne des points "
        "pendant l'indemnisation ; le compte notionnel porte de ces années ce "
        "que d'autres cotisent, à la base depuis 1994 et aux complémentaires. "
        "Loin de la durée requise, il part au taux plein par l'âge."
    ),
)


def cas_type_affiche(code: str) -> str:
    """Le cas type de la page dont ``code`` est la variante, lui-même sinon."""
    return code.split("~", 1)[0]


#: Générations couvertes par défaut : de la première génération entièrement
#: couverte par la Sécurité sociale aux actifs entrés récemment.
GENERATIONS = (1940, 1950, 1960, 1970, 1980, 1990, 2000)


def poids_effectifs(effectifs: "EffectifsRetraites", annee: int,
                    cas_types: tuple[CasType, ...] = CAS_TYPES,
                    tetes: Mapping[str, float] | None = None) -> dict[str, float]:
    """Poids de chaque cas type une année donnée, tirés des effectifs de caisse.

    La grille des cas types n'est pas un échantillon : elle couvre les
    configurations du système, pas sa population. Rien ne s'oppose à ce qu'on
    l'utilise pour un AGRÉGAT, à condition de rendre à chaque configuration son
    poids réel — et c'est ce que les effectifs de la DREES donnent.

    **La règle.** Chaque cas type reçoit l'effectif de ses caisses. Une caisse
    réclamée par plusieurs cas types se partage entre eux selon la part que
    chacun déclare (:attr:`CasType.parts_caisses`) quand elle se publie — la
    CNRACL entre ses départs actifs et sédentaires, au jaune pensions —, et
    ÉGALEMENT sinon : la Cnav est la caisse des quatre carrières du privé, et
    rien ne dit combien de ses retraités ont été cadres, combien ont été au
    SMIC. C'est la seule part de convention égalitaire qui subsiste, et elle ne
    joue plus qu'à l'intérieur du salariat privé — non plus entre un agent de
    conduite et un salarié moyen.

    **Les poids sont normalisés** : leur somme vaut un. Seul leur rapport
    importe — la masse de pensions est de toute façon divisée par celle du
    scénario actuel — et la normalisation rend le résultat lisible.

    **Les têtes de chaque cas type divisent sa caisse**, quand ``tetes`` les
    donne : l'effectif que la pyramide lui compte l'année même pour un poids
    d'un (``cout._tetes_par_poids``). Le poids s'applique à chaque génération
    entière, et un cas type qui part tôt y compte plus d'années de retraite
    que les autres : pesé de la part de sa caisse dans le stock, le militaire,
    radié à 48 ans, faisait 29,5 % des retraités de l'État de la grille en
    2024, pour 18,7 % (action 138, étape 3). Chaque caisse se divise par les
    têtes de ses cas types, pesées de leurs parts : elle compte dans la grille
    la part des retraités qu'elle a, et ses cas types se la partagent toujours
    selon leurs départs. Une caisse dont aucun cas type n'a encore de retraité
    ne pèse rien cette année-là. Sans ``tetes``, la part du stock : le côté
    des cotisants la garde.

    Un cas type sans caisse reçoit un poids nul et disparaît de l'agrégat ; ce
    serait une erreur silencieuse, et le contrôle qui l'interdit est dans les
    tests.
    """
    parts = parts_des_caisses(cas_types)
    diviseurs = ({} if tetes is None else
                 _tetes_des_caisses(cas_types, parts, tetes))
    bruts = {
        cas.code: somme_ordonnee(
            effectifs.effectif(caisse, annee) * parts[(cas.code, caisse)]
            / diviseurs.get(caisse, 1.0)
            for caisse in cas.caisses if diviseurs.get(caisse, 1.0) > 0.0
        )
        for cas in cas_types
    }
    total = somme_ordonnee(bruts.values())
    if total <= 0 and tetes is not None:
        return {code: 0.0 for code in bruts}
    if total <= 0:
        raise ValueError(f"aucun effectif connu en {annee} pour pondérer les cas types")
    return {code: poids / total for code, poids in bruts.items()}


def _tetes_des_caisses(cas_types: tuple[CasType, ...],
                       parts: Mapping[tuple[str, str], float],
                       tetes: Mapping[str, float]) -> dict[str, float]:
    """Les têtes de chaque caisse pour un poids d'un : celles des cas types
    qui la réclament, pesées de la part que chacun en porte."""
    caisses = dict.fromkeys(caisse for cas in cas_types for caisse in cas.caisses)
    return {caisse: somme_ordonnee(parts[(cas.code, caisse)] * tetes.get(cas.code, 0.0)
                                   for cas in cas_types if caisse in cas.caisses)
            for caisse in caisses}


def parts_des_caisses(cas_types: tuple[CasType, ...] = CAS_TYPES
                      ) -> dict[tuple[str, str], float]:
    """La part de chaque caisse que chaque cas type porte, ``(code, caisse)``.

    Égale entre les cas types qui la réclament, sauf s'ils déclarent tous la
    leur, ramenée alors à la somme des parts déclarées. Un partage où les uns
    déclarent et les autres non lève : il n'y a pas de bonne façon de le lire.
    """
    reclamants: dict[str, list[CasType]] = {}
    for cas in cas_types:
        for caisse in cas.caisses:
            reclamants.setdefault(caisse, []).append(cas)
    parts: dict[tuple[str, str], float] = {}
    for caisse, cas_de_la_caisse in reclamants.items():
        declarees = [dict(cas.parts_caisses).get(caisse) for cas in cas_de_la_caisse]
        if all(part is None for part in declarees):
            for cas in cas_de_la_caisse:
                parts[(cas.code, caisse)] = 1.0 / len(cas_de_la_caisse)
            continue
        if any(part is None for part in declarees) or any(part <= 0.0 for part in declarees):
            raise ValueError(f"la caisse {caisse!r} : parts déclarées par les uns, "
                             f"non par les autres, ou nulles")
        total = somme_ordonnee(declarees)
        for cas, part in zip(cas_de_la_caisse, declarees):
            parts[(cas.code, caisse)] = part / total
    return parts


def poids_egaux(cas_types: tuple[CasType, ...] = CAS_TYPES) -> dict[str, float]:
    """L'ANCIENNE convention, gardée comme variante et non comme repli.

    Elle ne sert plus à calculer les résultats affichés ; elle sert à dire de
    combien elle les déplaçait, ce qu'aucun argument ne remplace.
    """
    return {cas.code: 1.0 / len(cas_types) for cas in cas_types}


@dataclass
class ResultatCasTypes:
    """Grille cas type × génération."""

    resultats: dict[tuple[str, int], Comparaison] = field(default_factory=dict)
    echecs: dict[tuple[str, int], str] = field(default_factory=dict)

    #: Les cinq grilles, dans l'ordre, avec le titre qui les introduit.
    GRILLES = (
        ("notionnel_retroactif",
         "scénario 2, notionnel RÉTROACTIF, part salariale seule"),
        ("notionnel_prospectif",
         "scénario 3, notionnel PROSPECTIF, part salariale seule"),
        ("notionnel_retroactif_employeur",
         "scénario 4, notionnel RÉTROACTIF, part patronale comprise"),
        ("notionnel_prospectif_employeur",
         "scénario 5, notionnel PROSPECTIF, part patronale comprise"),
        ("notionnel_liberal",
         "scénario 6, notionnel RÉTROACTIF, taux unique de 18 %, garantie vieillesse"),
    )

    def tableau(self, cas_types=CAS_TYPES, generations=GENERATIONS) -> str:
        lignes = [
            "Écart de pension par rapport au système actuel, par scénario",
            "(en euros constants ; négatif = pension plus faible qu'aujourd'hui)",
        ]
        for scenario, titre in self.GRILLES:
            lignes += [
                "",
                f"Écart de pension — {titre}",
                "",
                f"{'Cas type':<46} " + " ".join(f"{g:>7}" for g in generations),
                "-" * (46 + 8 * len(generations)),
            ]
            for cas in cas_types:
                cellules = []
                for generation in generations:
                    comparaison = self.resultats.get((cas.code, generation))
                    if comparaison is None:
                        cellules.append(f"{'—':>7}")
                    else:
                        cellules.append(f"{comparaison.variation(scenario):>+7.0%}")
                lignes.append(f"{cas.libelle[:45]:<46} " + " ".join(cellules))

        if self.echecs:
            lignes += ["", "Cas non calculés :"]
            for (code, generation), motif in sorted(self.echecs.items()):
                lignes.append(f"  {code} / {generation} : {motif}")
        return "\n".join(lignes)

    def dictionnaire(self) -> dict:
        return {
            f"{code}|{generation}": comparaison.dictionnaire()
            for (code, generation), comparaison in self.resultats.items()
        }


@dans_un_instantane
def cases_de_la_grille(
    simulateur: Simulateur,
    cas_types: tuple[CasType, ...] = CAS_TYPES,
    generations: tuple[int, ...] = GENERATIONS,
    liquidation: str = "droit",
    paquet: bytes | None = None,
) -> tuple[dict[tuple[str, int], dict], dict[tuple[str, int], str]]:
    """Les cases de la grille que le portage simule (``pont.carrieres``,
    action 161, étape 5) : les options de la carrière d'un seul statut de
    chacune, partie à l'âge que le pilote lui fixe ; puis les motifs des cases
    que le droit écarte, une liquidation avant l'origine de la répartition
    ou aucun régime actif sur la période. Le portage les date
    et les écarte, sur ``paquet`` ou sur ``moteur/donnees.json``
    (:func:`departs_au_portage`, étape 6), et lui seul : un cas type qu'il
    ne date pas est refusé (:func:`exiger_le_portage`). Sous les conventions
    de projection du COR, la carrière d'un cas type se déforme
    (:func:`primes_projetees`, l'entrée tardive) : ses options ne la disent
    plus, et elle passe en données (``pont.carrieres_de_la_grille``)."""
    if simulateur.parametres.conventions_cor:
        raise ValueError("les conventions de projection du COR ne passent pas au portage")
    exiger_le_portage(simulateur.parametres, cas_types)
    if liquidation not in VARIANTES_LIQUIDATION:
        raise ValueError(
            f"variante de liquidation inconnue : {liquidation!r} "
            f"(attendu : {VARIANTES_LIQUIDATION})"
        )
    cohortes = {f"{cas.code}|{generation}": (cas, generation)
                for cas in cas_types for generation in generations}
    departs, refus = departs_au_portage(simulateur, cohortes, liquidation, paquet)
    return ({(cas.code, generation): cas.options(generation, departs[cle][0])
             for cle, (cas, generation) in cohortes.items() if cle in departs},
            {(cas.code, generation): refus[cle]
             for cle, (cas, generation) in cohortes.items() if cle in refus})


def batie_au_portage(parametres, cas_types: Iterable[CasType]) -> bool:
    """La grille se date-t-elle et se bâtit-elle au portage (action 161,
    étape 6) ? Quand le portage refait ce que chacun de ses cas types date et
    bâtit (:func:`decrit_au_portage`) : ``CasType``, et ``CasTypeLarge``, de
    ``scripts/grille_large.py``, qui récrit sa carrière et son âge, et ce qu'il
    en passe au portage (étape 7)."""
    return all(decrit_au_portage(type(cas)) for cas in cas_types)


def exiger_le_portage(parametres, cas_types: Iterable[CasType]) -> None:
    """``ValueError`` si l'un de ces cas types ne se date pas au portage
    (:func:`batie_au_portage`) : la grille ne se date, ne se bâtit et ne se
    liquide plus qu'au portage, et le moteur Python ne la refait plus en repli
    (action 161)."""
    if not batie_au_portage(parametres, cas_types):
        raise ValueError("un cas type que le portage ne date pas (castypes.decrit_au_portage) : "
                         "la grille ne se date plus qu'au portage")


#: Ce qui date et bâtit la carrière d'un cas type, et que
#: :meth:`CasType.pour_le_portage` décrit au portage.
DATENT_ET_BATISSENT = ("age_liquidation_pour", "construire", "carriere_a", "_delai_d_entree",
                       "_carriere_entree_tardive", "_options_d_entree_tardive", "options",
                       "_invalidite", "_carriere")


def decrit_au_portage(classe: type) -> bool:
    """Le portage refait-il ce que les cas types de ``classe`` datent et
    bâtissent ? Oui quand chacune des méthodes qui le font
    (:data:`DATENT_ET_BATISSENT`) vient de la classe qui écrit ce que le
    portage lit d'eux (``pour_le_portage``), ou de l'une de ses parentes. Une
    sous-classe qui récrirait sa carrière ou son âge sans récrire ce qu'elle
    passe au portage se daterait et se bâtirait en Python, qui seul voit ses
    méthodes ; le portage la simulerait ensuite comme toute autre."""
    if not (isinstance(classe, type) and issubclass(classe, CasType)):
        return False

    def source(nom: str) -> type:
        return next(parente for parente in classe.__mro__ if nom in vars(parente))

    decrite = source("pour_le_portage").__mro__
    return all(source(nom) in decrite for nom in DATENT_ET_BATISSENT)


def age_lu(cas: CasType, age: float, attendu: bool = False) -> float:
    """L'âge que le portage fixe à ``cas``, sous le type que le pilote Python
    lui donne : l'âge écrit, tel qu'il est écrit — un entier, souvent —, quand
    le cas type part à cet âge ; le flottant du portage sinon. Le pilote
    Python rend l'âge écrit lui-même quand le droit ne le déplace pas, et la
    table des agrégats l'écrit sans décimale (``figer_cas_types``) : sur les
    5 220 cohortes de la grille du coût, sous les paramètres de référence et
    ceux de la projection, la règle refait chaque type (action 161, étape 6).
    Un âge que l'attente d'un cas type de la grille élargie fixe
    (``attendu``, ``CasTypeLarge.age_liquidation_pour``) est un flottant, même
    égal à l'âge écrit (étape 7)."""
    if attendu:
        return age
    return cas.age_liquidation if age == cas.age_liquidation else age


def departs_au_portage(simulateur: Simulateur, cohortes: Mapping[str, tuple[CasType, int]],
                       liquidation: str = "droit", paquet: bytes | None = None,
                       ) -> tuple[dict[str, tuple[float, int, int]], dict[str, str]]:
    """Le départ de chaque cohorte, ``{clé: (cas type, génération)}``, que le
    portage date et bâtit comme une case de la grille
    (``pont.carrieres_de_la_grille``), sur ``paquet`` ou, sans lui, sur
    ``moteur/donnees.json``, comme le pont : sous sa clé, ``(âge, année, mois)``, l'âge
    sous le type du Python (:func:`age_lu`) ; puis, sous leur clé, les motifs
    des cohortes que le droit écarte."""
    lus, refus = pont.carrieres_de_la_grille(
        [{"cle": cle, **cas.pour_le_portage(simulateur, generation), "rendre": "depart"}
         for cle, (cas, generation) in cohortes.items()],
        simulateur.parametres, primes_projetees_en_donnees(simulateur), liquidation,
        paquet)
    return ({cle: (age_lu(cohortes[cle][0], lu["age"], lu.get("attendu", False)), lu["annee"],
                   lu["mois"])
             for cle, lu in lus.items()}, refus)


@dans_un_instantane
def ages_de_la_grille(
    simulateur: Simulateur,
    cas_types: tuple[CasType, ...] = CAS_TYPES,
    generations: tuple[int, ...] = GENERATIONS,
    liquidation: str = "droit",
    paquet: bytes | None = None,
) -> dict[tuple[str, int], float]:
    """L'âge auquel part chaque case de la grille, ``(code, génération)``,
    celles que le droit écarte comprises : celui qu'écrit la table
    (``figer_cas_types``). Le portage le fixe (``pont.ages_de_depart``), sous
    le type du Python (:func:`age_lu`), sur ``paquet`` ou sur
    ``moteur/donnees.json`` ; un cas type qu'il ne date pas est refusé
    (:func:`exiger_le_portage`)."""
    exiger_le_portage(simulateur.parametres, cas_types)
    cases = {f"{cas.code}|{generation}": (cas, generation)
             for cas in cas_types for generation in generations}
    ages, attendus, refus = pont.ages_de_depart(
        [{"cle": cle, **cas.pour_le_portage(simulateur, generation)}
         for cle, (cas, generation) in cases.items()],
        simulateur.parametres, primes_projetees_en_donnees(simulateur), liquidation,
        paquet)
    if refus:
        raise ValueError(f"le portage ne date pas ces cases : {refus}")
    return {(cas.code, generation): age_lu(cas, ages[cle], cle in attendus)
            for cle, (cas, generation) in cases.items()}


@dataclass(frozen=True)
class EcartsMedians:
    """L'ordre de grandeur de ce que la proposition change, lu sur la grille.

    La grille dit carrière par carrière ce que la proposition sert, rapporté à
    ce que le système actuel promet. La question qu'on lui pose d'abord est
    plus courte — « de combien ma retraite baisse-t-elle ? » — et elle appelle
    trois nombres, parce qu'elle a trois lecteurs.

    - Qui n'est PAS ENCORE à la retraite, et ne place rien : la répartition et
      les cinq points capitalisés obligatoires, la rente des cinq points rendus
      retirée. C'est ce qu'il touche sans rien ajouter.
    - Le même, les cinq points rendus placés : l'écart que la grille affiche,
      le « jusqu'à » du simulateur.
    - Qui est DÉJÀ à la retraite : sa pension d'AUJOURD'HUI, recalculée et
      garantie vieillesse comprise, rapportée à celle qu'il touche. Pas celle
      du départ, que la grille affiche : la garantie ne s'ouvre qu'à
      soixante-cinq ans, les deux pensions n'ont pas été revalorisées de la
      même façon depuis, et c'est la pension d'aujourd'hui que la bascule
      recalculerait.

    DES MÉDIANES, parce qu'un ordre de grandeur doit dire la carrière du
    milieu, pas celle que la moyenne tire vers les régimes à départ précoce.
    Médiane basse — l'élément de rang ``n // 2`` des écarts rangés par ordre
    croissant —, la convention de ``_deplacement_des_ecarts``. Les cases
    pèsent chacune autant, comme sur la page qui affiche la grille ; l'action
    113 de la feuille de route dit ce qu'une pondération par les effectifs y
    changerait.

    Des nombres signés : négatifs quand la proposition sert moins.
    """

    a_venir: float
    a_venir_volontaire: float
    deja_liquidees: float
    cases_a_venir: int
    cases_deja_liquidees: int


def _mediane_basse(valeurs: list[float]) -> float:
    rangees = sorted(valeurs)
    return rangees[len(rangees) // 2]


def ecarts_medians(cases: Iterable[dict],
                   scenario: str = "notionnel_liberal") -> EcartsMedians:
    """Les trois écarts médians de ``scenario`` au système actuel, sur les
    cases de la grille que le portage a simulées (``pont.carrieres``, action
    161, étape 5), sous ce scénario.

    Une carrière est déjà à la retraite si le simulateur lui a calculé une
    pension d'aujourd'hui, c'est-à-dire si elle a liquidé avant l'année
    courante ; les autres sont à venir. Un groupe vide est une erreur, et non
    une médiane qui vaudrait zéro : l'accueil l'écrirait.
    """
    a_venir: list[float] = []
    a_venir_volontaire: list[float] = []
    deja_liquidees: list[float] = []
    for lu in cases:
        aujourd_hui = lu["aujourd_hui"]
        if aujourd_hui is None:
            reference = lu["pension_annuelle"]
            if reference <= 0.0:
                continue
            totale = lu["pensions_totales"][scenario]
            volontaire = lu["rentes_volontaires"][scenario]
            a_venir.append((totale - volontaire) / reference - 1.0)
            a_venir_volontaire.append(totale / reference - 1.0)
        else:
            reference = aujourd_hui["pension_annuelle"]
            if reference <= 0.0:
                continue
            servie = (aujourd_hui["pensions_totales"][scenario]
                      - (aujourd_hui["rente_capitalisee_volontaire"]
                         if scenario == "notionnel_liberal" else 0.0))
            deja_liquidees.append(servie / reference - 1.0)
    if not a_venir or not deja_liquidees:
        raise ValueError(
            "écarts médians : aucune carrière "
            + ("à venir" if not a_venir else "déjà liquidée")
            + " dans la grille"
        )
    return EcartsMedians(
        a_venir=_mediane_basse(a_venir),
        a_venir_volontaire=_mediane_basse(a_venir_volontaire),
        deja_liquidees=_mediane_basse(deja_liquidees),
        cases_a_venir=len(a_venir),
        cases_deja_liquidees=len(deja_liquidees),
    )
