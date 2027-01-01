"""Séries macroéconomiques : prix, salaires, productivité, plafond."""

from __future__ import annotations

import math
import sys
from bisect import bisect_right
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from .chargement import (
    Fiabilite, SerieAnnuelle, charger_serie_annuelle, charger_table_csv, charger_yaml)

#: Première année où les salaires portés au compte sont revalorisés sur les
#: PRIX et non plus sur les salaires. Avant elle, les arrêtés annuels de
#: revalorisation suivaient l'évolution des salaires ; à partir de 1987 ils
#: suivent celle des prix, ce que la loi du 22 juillet 1993 a ensuite inscrit
#: dans le code en retenant l'indice hors tabac. C'est une date de droit, pas
#: un choix de modélisation : elle est isolée ici pour être lisible d'un coup
#: d'œil et déplaçable d'un seul geste si la source venait à la préciser.
ANNEE_REVALORISATION_SUR_LES_PRIX = 1987

#: L'assurance vieillesse des parents au foyer naît le 1er juillet 1972 (loi
#: n° 72-8 du 3 janvier 1972) : aucune assiette avant.
ANNEE_CREATION_AVPF = 1972

#: Le père n'y entre, comme la mère, qu'au 1er janvier 1985 : la caisse
#: affilie les hommes « depuis le 01/07/1979 », et « Du 01/07/1979 au
#: 31/12/1984 [...] uniquement s'ils assumaient la charge d'un enfant ou d'un
#: adulte handicapé » (exposé « Parent au foyer - AVPF » de la Cnav ; circulaire
#: Cnav 25/79 du 6 mars 1979), ce que la saisie ne dit pas (fiche ``avpf``).
ANNEE_AVPF_DES_HOMMES = 1985

#: Heures de SMIC de l'assiette MENSUELLE de l'AVPF, « 169 fois le salaire
#: horaire minimum de croissance en vigueur au 1er juillet de l'année civile
#: précédente » (R. 381-3, rédactions de 2002 et de 2023).
HEURES_AVPF_PAR_MOIS = 169

#: Une année de SMIC à temps complet sur 35 heures : 35 heures pendant 52
#: semaines, les « 151,67 heures par mois » du SMIC mensualisé, que l'INSEE
#: et le barème calculent sur 151,666… et non sur leur arrondi. C'est la durée
#: qui prolonge ``smic_annuel.csv`` au-delà de la dernière année publiée.
HEURES_ANNUELLES_SMIC = 35 * 52

#: Les départements d'outre-mer, chacun avec la colonne de son seuil au barème
#: de la Cnav (``legislation/salaire_validant_trimestre_outre_mer.csv``) : la
#: Guadeloupe, la Guyane et la Martinique en partagent une, La Réunion a la
#: sienne, son SMIC ayant été le plus bas jusqu'en 1991.
DEPARTEMENTS_D_OUTRE_MER = {"guadeloupe": "antilles_guyane", "guyane": "antilles_guyane",
                            "martinique": "antilles_guyane", "reunion": "reunion"}

#: Le régime de retraite des salariés de Mayotte, qui n'est pas un département
#: de L. 751-1 : sa caisse valide les trimestres au salaire minimum en vigueur
#: à Mayotte (décret n° 87-175, art. 3 ; décret n° 2003-589, art. 8). Les
#: statuts que le routage y porte (:attr:`DonneesMacro.statuts_de_mayotte`)
#: valident au Smig mahorais.
REGIME_DE_MAYOTTE = "cssm_mayotte"
#: La tranche A des salariés de Polynésie française, dont le salaire de
#: référence s'arrête au plafond du territoire (:attr:`DonneesMacro.plafond_polynesie`).
REGIME_DE_POLYNESIE = "cps_polynesie"

#: AVANT 1946, LA RETENUE (R. 351-9, rédactions de 1985 à 2025 ; décret
#: n° 45-0179, article 71) : les périodes d'assurance comptent « du 1er juillet
#: 1930 », six mois cette année-là ; de 1936 à 1945, un trimestre par « retenue
#: au moins égale à 15 anciens francs », 0,15 F, en euros.
DEBUT_DES_ASSURANCES_SOCIALES = 1930
MOIS_ASSURES_EN_1930 = 6
RETENUE_D_UN_TRIMESTRE = 0.15 / 6.55957


def lire_smic_releve(racine: Path, annee: int) -> tuple[int, float] | None:
    """Le dernier relèvement du SMIC en cours d'``annee``, lu sur le fichier."""
    import csv

    chemin = racine / "reference" / "macro" / "smic_horaire_releves.csv"
    if not chemin.exists():
        return None
    dernier: tuple[int, float] | None = None
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        for ligne in csv.DictReader(lignes):
            an, mois, _ = (int(x) for x in ligne["date_effet"].split("-"))
            if an == annee and mois > 1 and (dernier is None or mois >= dernier[0]):
                dernier = (mois, float(ligne["smic_horaire"]))
    return dernier


def lire_smic_releves(racine: Path) -> tuple[tuple[str, float], ...]:
    """Tous les relèvements du SMIC en cours d'année, ``(date d'effet, valeur)``,
    dans l'ordre des dates. Chacun prend effet le premier jour d'un mois : la
    base des cultes, qui les lit, se compte mois par mois."""
    import csv

    chemin = racine / "reference" / "macro" / "smic_horaire_releves.csv"
    if not chemin.exists():
        return ()
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        releves = tuple(sorted((ligne["date_effet"], float(ligne["smic_horaire"]))
                               for ligne in csv.DictReader(lignes)))
    for date_effet, _ in releves:
        if not date_effet.endswith("-01"):
            raise ValueError(f"smic_horaire_releves.csv : {date_effet} n'est pas un 1er du mois")
    return releves


def _trimestres_au_seuil(revenu: float, seuil: float) -> int:
    """Les trimestres qu'un revenu valide au seuil d'un trimestre, quatre au plus."""
    if seuil <= 0:
        return 4
    # UN REVENU QUI TOMBE PILE SUR LE SEUIL LE VALIDE. L'assiette minimale
    # des indépendants vaut 450 SMIC horaires, trois seuils exactement ;
    # mais 450 × 11,88 / (150 × 11,88) donne 2,999… en virgule flottante,
    # et la division entière rendait deux trimestres en 2025 là où la
    # CNAVPL et la CAVAMAC en écrivent trois.
    return max(0, min(4, int(revenu / seuil + 1e-9)))


def charger_plafond_de_mayotte(racine: Path) -> SerieAnnuelle:
    """Le plafond annuel des cotisations de la caisse de Mayotte, en euros : de
    1987 à 2004, le fichier écrit à la main
    (``legislation/mayotte_plafond_avant_2005.csv`` : la note de la caisse de
    2021, le décret n° 2003-589, article 21) ; depuis 2005, première année
    entière du barème de la Cnav (``legislation/mayotte_smig_et_plafond.csv``),
    que son récupérateur écrit. Le paquet et :attr:`DonneesMacro.plafond_mayotte`
    la lisent tous deux d'ici."""
    legislation = racine / "reference" / "legislation"
    bareme = charger_serie_annuelle(
        legislation / "mayotte_smig_et_plafond.csv", colonne_valeur="plafond_annuel",
        nom="plafond_mayotte", sauter_les_vides=True)
    avant = charger_serie_annuelle(
        legislation / "mayotte_plafond_avant_2005.csv", colonne_valeur="plafond_annuel",
        nom="plafond_mayotte")
    valeurs = {annee: avant.brut(annee) for annee in avant.annees()
               if annee < bareme.premiere_annee}
    valeurs.update({annee: bareme.brut(annee) for annee in bareme.annees()})
    return SerieAnnuelle(valeurs, "plafond_mayotte", "escalier")


def charger_plafond_de_polynesie(racine: Path) -> SerieAnnuelle:
    """Le plafond annuel de la tranche A de la Caisse de prévoyance sociale de
    Polynésie française, en euros, depuis 1968 : la somme des plafonds mensuels
    que fixent les arrêtés, à 8,38 euros les 1 000 F
    (``legislation/cps_polynesie_plafonds.csv``, colonne ``plafond_a_annuel``).
    Le paquet et :attr:`DonneesMacro.plafond_polynesie` la lisent tous deux d'ici."""
    return charger_serie_annuelle(
        racine / "reference" / "legislation" / "cps_polynesie_plafonds.csv",
        colonne_valeur="plafond_a_annuel", nom="plafond_polynesie")


@dataclass
class DonneesMacro:
    """Accès unifié aux séries annuelles servant à l'indexation et aux assiettes.

    Au-delà de la dernière année observée, les séries sont prolongées par le
    scénario de projection choisi (``reference/macro/hypotheses_projection.yaml``)
    et non par la dernière valeur connue. Les années projetées portent la
    fiabilité la plus basse, ce qui se propage jusqu'au résultat final.
    """

    racine: Path
    scenario_projection: str | None = None
    #: Trajectoire de l'emploi au-delà de la dernière observation (clé de
    #: ``trajectoires_emploi``) ; ``None`` prend le défaut du fichier.
    trajectoire_emploi: str | None = None

    @cached_property
    def _hypotheses(self) -> dict:
        return charger_yaml(
            self.racine / "reference" / "macro" / "hypotheses_projection.yaml"
        )

    @cached_property
    def projection(self) -> dict:
        """Le scénario retenu : une variante du COR, ou l'un des jeux de
        référence d'une autre institution, qui se nomment de même."""
        hypotheses = self._hypotheses
        nom = self.scenario_projection or hypotheses.get("scenario_par_defaut")
        scenarios = {**(hypotheses.get("jeux_de_reference") or {}),
                     **hypotheses.get("scenarios", {})}
        if nom not in scenarios:
            raise KeyError(
                f"scénario de projection inconnu : {nom!r}. Disponibles : "
                + ", ".join(sorted(scenarios))
            )
        return {**scenarios[nom], "code": nom,
                "fin": int(hypotheses.get("annee_fin_projection", 2100))}

    @cached_property
    def trajectoire(self) -> dict:
        """La trajectoire d'emploi retenue, telle que le fichier la décrit."""
        hypotheses = self._hypotheses
        nom = self.trajectoire_emploi or hypotheses.get(
            "trajectoire_emploi_par_defaut", "constant")
        trajectoires = hypotheses.get("trajectoires_emploi", {})
        if nom not in trajectoires:
            raise KeyError(
                f"trajectoire d'emploi inconnue : {nom!r}. Disponibles : "
                + ", ".join(sorted(trajectoires))
            )
        return {**(trajectoires[nom] or {}), "code": nom}

    def _prolonger(self, serie: SerieAnnuelle, cle: str) -> SerieAnnuelle:
        return serie.prolongee(float(self.projection[cle]), self.projection["fin"])

    @cached_property
    def emploi(self) -> SerieAnnuelle:
        """Croissance annuelle de l'EMPLOI, sur les seules années projetées.

        Nulle partout sous la trajectoire ``constant`` ; lue dans le fichier de
        la trajectoire sinon, et nulle au-delà de sa dernière année — 2070 pour
        le COR, qui n'y projette rien. La série ne commence qu'à la première
        année projetée : avant, l'emploi est dans les séries observées.
        """
        from .chargement import ValeurAnnuelle

        debut = self.annee_derniere_observation_declaree + 1
        fin = self.projection["fin"]
        valeurs = {
            annee: ValeurAnnuelle(annee, 0.0, Fiabilite.ESTIMEE)
            for annee in range(debut, fin + 1)
        }
        fichier = self.trajectoire.get("fichier")
        if fichier:
            serie = charger_serie_annuelle(
                self.racine / "reference" / "macro" / fichier,
                colonne_valeur="croissance_emploi",
                nom="croissance_emploi",
            )
            for annee in serie.annees():
                if debut <= annee <= fin:
                    valeurs[annee] = ValeurAnnuelle(
                        annee, serie(annee), min(serie.fiabilite(annee),
                                                 Fiabilite.ESTIMEE))
        return SerieAnnuelle(valeurs, "croissance_emploi", "escalier")

    @cached_property
    def facteurs_pib_cor(self) -> dict[int, float]:
        """Correction du PIB nominal par emploi, commune aux variantes du COR.

        Le tableau 2.1 de juin 2026 donne des taux moyens en volume, emploi
        compris. On en retire la croissance géométrique de l'emploi central
        avant de composer avec l'emploi de chaque année. L'inflation sert de
        déflateur, comme pour les dépenses. Le facteur multiplie le coefficient
        nominal hors emploi et laisse aux variantes leurs écarts relatifs.
        """
        reglage = self._hypotheses["calage_pib"]
        reference = self._hypotheses["scenarios"][reglage["scenario"]]
        emploi = self.emploi if self.trajectoire["code"] == reglage["emploi"] else (
            DonneesMacro(self.racine, trajectoire_emploi=reglage["emploi"]).emploi)
        taux, _ = charger_table_csv(
            self.racine / "reference" / "macro" / "croissance_depense_retraite.csv",
            ("periode", "grandeur"), "taux")
        debut_projection = self.annee_derniere_observation_declaree
        facteurs = {}
        for (periode, grandeur), croissance in taux.items():
            debut, fin = map(int, periode.split("-"))
            if grandeur != "pib_volume" or fin <= debut_projection:
                continue
            annees = range(debut + 1, fin + 1)
            if debut < debut_projection or fin <= debut or any(a in facteurs for a in annees):
                raise ValueError(f"Période de PIB en volume incompatible : {periode}")
            cumul = math.prod(1 + emploi(a) for a in annees)
            hors_emploi = (1 + croissance) / cumul ** (1 / len(annees))
            ajustement = hors_emploi * (1 + reference["inflation"]) / (1 + reference["pib_nominal"])
            facteurs.update(dict.fromkeys(annees, ajustement))
        if set(facteurs) != set(range(debut_projection + 1, reglage["fin"] + 1)):
            raise ValueError("Série incomplète du PIB en volume du COR")
        return facteurs

    def _prolonger_avec_emploi(self, serie: SerieAnnuelle, cle: str) -> SerieAnnuelle:
        """Prolonge une assiette : le taux du scénario COMPOSÉ avec l'emploi.

        ``(1 + taux) × (1 + emploi de l'année) − 1``, année par année. Le taux
        du fichier d'hypothèses est donné à emploi constant. Pour le PIB des
        scénarios COR, on corrige d'abord le rythme par emploi.
        """
        from .chargement import ValeurAnnuelle

        valeurs = {annee: serie.brut(annee) for annee in serie.annees()}
        base = 1 + float(self.projection[cle])
        ajustements = (self.facteurs_pib_cor if cle == "pib_nominal"
                       and self.projection["code"] in self._hypotheses["scenarios"] else {})
        premiere_projetee = self.annee_derniere_observation_declaree + 1
        for annee in range(serie.derniere_annee + 1, self.projection["fin"] + 1):
            emploi = self.emploi(annee) if annee >= premiere_projetee else 0.0
            valeurs[annee] = ValeurAnnuelle(
                annee, base * ajustements.get(annee, 1.0) * (1 + emploi) - 1,
                Fiabilite.ESTIMEE)
        return SerieAnnuelle(valeurs, serie.nom, serie.interpolation)

    @cached_property
    def derniere_annee_observee(self) -> int:
        """Dernière année dont l'indexation ne doit rien à une hypothèse.

        Déduite des séries elles-mêmes — la dernière année que les trois
        assiettes portent au-dessus de ``estimee`` — et non lue dans le fichier
        d'hypothèses, qui la DÉCLARE de son côté. Les deux doivent coïncider, et
        un test le vérifie : une déclaration qui ne se contrôle pas finit par
        mentir, et celle-ci sert à dire au lecteur du site à partir de quelle
        année son résultat repose sur un scénario.
        """
        return min(
            max(a for a in serie.annees() if serie.fiabilite(a) > Fiabilite.ESTIMEE)
            for serie in (self.inflation, self.salaire_moyen, self.masse_salariale)
        )

    @property
    def annee_derniere_observation_declaree(self) -> int:
        """Ce que le fichier d'hypothèses annonce, à confronter à l'observé."""
        return int(self._hypotheses["annee_derniere_observation"])

    @cached_property
    def inflation(self) -> SerieAnnuelle:
        """Variation annuelle de l'indice des prix à la consommation."""
        serie = charger_serie_annuelle(
            self.racine / "reference" / "macro" / "ipc_annuel.csv",
            colonne_valeur="variation",
            nom="inflation",
        )
        return self._prolonger(serie, "inflation")

    @cached_property
    def salaire_moyen(self) -> SerieAnnuelle:
        """Variation annuelle NOMINALE du salaire moyen par tête."""
        serie = charger_serie_annuelle(
            self.racine / "reference" / "macro" / "salaire_moyen.csv",
            colonne_valeur="variation_nominale",
            nom="salaire_moyen_nominal",
        )
        return self._prolonger(serie, "salaire_moyen_nominal")

    @cached_property
    def salaire_moyen_niveau(self) -> SerieAnnuelle:
        """Le salaire moyen par tête EN NIVEAU, en euros bruts annuels courants,
        des années que les comptes nationaux publient.

        Le même rapport que :attr:`salaire_moyen`, qui n'en garde que les
        variations : le modèle les cumule à partir du niveau d'une année, lu
        ici (:func:`~retraite_notionnelle.donnees.salaire_moyen.ancrage_salaire_moyen`).
        """
        return charger_serie_annuelle(
            self.racine / "reference" / "macro" / "salaire_moyen_niveau.csv",
            colonne_valeur="salaire_moyen_annuel",
            nom="salaire_moyen_niveau",
        )

    @cached_property
    def _smic_annuel_publie(self) -> SerieAnnuelle:
        return charger_serie_annuelle(
            self.racine / "reference" / "macro" / "smic_annuel.csv",
            colonne_valeur="smic_annuel",
            nom="smic_annuel",
        )

    def smic_annuel(self, annee: int) -> float:
        """Le salaire minimum brut d'une année ENTIÈRE à temps complet, en
        euros de cette année : le revenu du cas type « au niveau du SMIC ».

        Publié par l'INSEE de 1951 à la dernière année complète
        (``smic_annuel.csv``) : le barème moyen de l'année fois la durée légale
        — 40 heures par semaine jusqu'en 1981, 39 ensuite, 35 depuis 2000.
        Au-delà, 1 820 heures du barème horaire du modèle, mois par mois :
        celui de janvier, puis chaque relèvement à compter de son mois
        (``smic_horaire_releves.csv``). Avant le premier
        SMIG, le rapport de 1951 au salaire moyen, faute de minimum légal :
        c'est la seule hypothèse qui n'invente rien.
        """
        publie = self._smic_annuel_publie
        if annee < publie.premiere_annee:
            premiere = publie.premiere_annee
            return publie(premiere) * self.coefficient_salaire_moyen(premiere, annee)
        if annee <= publie.derniere_annee:
            return publie(annee)
        return HEURES_ANNUELLES_SMIC * self._smic_horaire_des_mois(annee)

    def _smic_horaire_des_mois(self, annee: int) -> float:
        """La moyenne du SMIC horaire en vigueur chaque mois de l'année : celui
        du 1er janvier, puis chaque relèvement à compter de son mois."""
        releves = {int(jour[5:7]): valeur for jour, valeur in self.smic_horaire_releves
                   if int(jour[:4]) == annee}
        courant = self.smic_horaire(annee)
        if not releves:
            return courant
        somme = 0.0
        for mois in range(1, 13):
            courant = releves.get(mois, courant)
            somme += courant
        return somme / 12

    @cached_property
    def masse_salariale(self) -> SerieAnnuelle:
        """Variation annuelle NOMINALE de la masse salariale — l'assiette.

        Salaires et traitements bruts du total des branches, pris en niveau :
        le produit du salaire moyen par l'emploi salarié. C'est le taux de
        rendement qu'un système en répartition peut servir sans changer son
        taux de cotisation, et donc, dans la théorie des comptes notionnels, le
        taux d'indexation de référence.

        Au-delà de la dernière observation, le salaire moyen du scénario est
        composé avec la trajectoire d'emploi : voir :attr:`emploi`.
        """
        serie = charger_serie_annuelle(
            self.racine / "reference" / "macro" / "masse_salariale.csv",
            colonne_valeur="variation_nominale",
            nom="masse_salariale_nominale",
        )
        return self._prolonger_avec_emploi(serie, "masse_salariale_nominale")

    @cached_property
    def pib_nominal(self) -> SerieAnnuelle:
        """Variation annuelle NOMINALE du produit intérieur brut.

        Assiette plus large que la masse salariale : elle capte le déplacement
        de la valeur ajoutée vers les revenus non salariaux, que la masse
        salariale subit. C'est celle que l'Italie retient pour revaloriser les
        comptes notionnels, lissée sur cinq ans — le lissage est appliqué par
        ``Indexation`` de ``moteur/js/indexation.js``, pas ici.
        """
        serie = charger_serie_annuelle(
            self.racine / "reference" / "macro" / "pib_nominal.csv",
            colonne_valeur="variation_nominale",
            nom="pib_nominal",
        )
        return self._prolonger_avec_emploi(serie, "pib_nominal")

    @cached_property
    def productivite(self) -> SerieAnnuelle:
        """Variation annuelle RÉELLE de la productivité du travail par tête."""
        serie = charger_serie_annuelle(
            self.racine / "reference" / "macro" / "productivite.csv",
            colonne_valeur="variation_reelle",
            nom="productivite_reelle",
        )
        return self._prolonger(serie, "productivite_reelle")

    @cached_property
    def smic_horaire(self) -> SerieAnnuelle:
        """SMIC horaire brut, en euros courants, barème du 1er janvier.

        Sert à la validation des trimestres : un trimestre s'acquiert par un
        montant cotisé, pas par le temps qui passe. Au-delà de la dernière
        valeur publiée, le SMIC suit la croissance du salaire moyen — c'est son
        indexation légale, à laquelle s'ajoutent des coups de pouce que le
        modèle ne prétend pas anticiper.
        """
        serie = charger_serie_annuelle(
            self.racine / "reference" / "macro" / "smic_horaire.csv",
            colonne_valeur="smic_horaire",
            nom="smic_horaire",
        )
        return self._prolonger_par_salaire(
            serie, "smic_horaire", self.smic_horaire_releve(serie.derniere_annee))

    def _prolonger_par_salaire(self, serie: SerieAnnuelle, nom: str,
                               releve: tuple[int, float] | None = None) -> SerieAnnuelle:
        """``serie`` prolongée au-delà de sa dernière valeur publiée par la
        croissance du salaire moyen du scénario, en ``estimee`` : un salaire
        minimum, que son indexation légale porte au rythme des salaires.
        ``releve``, le dernier relèvement de l'année publiée, (mois, valeur)."""
        from .chargement import ValeurAnnuelle

        valeurs = {a: serie.brut(a) for a in serie.annees()}
        courant = serie(serie.derniere_annee)
        croissance = float(self.projection["salaire_moyen_nominal"])
        for annee in range(serie.derniere_annee + 1, self.projection["fin"] + 1):
            if releve is not None and annee == serie.derniere_annee + 1:
                # UN SMIC NE BAISSE PAS : janvier suivant part du dernier
                # relèvement en vigueur, porté au même rythme sur les mois qui
                # restent — voir ``smic_horaire_releves.csv``.
                mois, valeur = releve
                courant = valeur * (1 + croissance) ** ((13 - mois) / 12)
            else:
                courant *= 1 + croissance
            valeurs[annee] = ValeurAnnuelle(annee, courant, Fiabilite.ESTIMEE)
        return SerieAnnuelle(valeurs, nom, "escalier")

    @cached_property
    def smig_mayotte(self) -> SerieAnnuelle:
        """Le salaire minimum horaire en vigueur à Mayotte au 1er janvier, en
        euros : le Smig, puis, depuis 2018, le Smic de Mayotte, aux barèmes de
        la Cnav depuis 2002 (``legislation/mayotte_smig_et_plafond.csv``).
        Au-delà de la dernière valeur publiée, il suit la croissance du salaire
        moyen, comme le SMIC (:attr:`smic_horaire`)."""
        serie = charger_serie_annuelle(
            self.racine / "reference" / "legislation" / "mayotte_smig_et_plafond.csv",
            colonne_valeur="smig_horaire",
            nom="smig_mayotte",
        )
        return self._prolonger_par_salaire(serie, "smig_mayotte")

    @cached_property
    def heures_par_trimestre_mayotte(self) -> SerieAnnuelle:
        """Heures du Smig mahorais qui valident un trimestre à Mayotte : 200
        depuis 1987, 150 depuis 2017 (décret n° 87-175, art. 3 ; décret
        n° 2003-589, art. 8 ; ``legislation/validation_trimestres_mayotte.csv``)."""
        return charger_serie_annuelle(
            self.racine / "reference" / "legislation" / "validation_trimestres_mayotte.csv",
            colonne_valeur="heures",
            nom="heures_par_trimestre_mayotte",
        )

    @cached_property
    def statuts_de_mayotte(self) -> frozenset[str]:
        """Les statuts que le routage porte au régime des salariés de Mayotte
        (``legislation/affiliations.yaml``) : leurs trimestres se valident au
        Smig mahorais (:meth:`trimestres_valides`)."""
        profils = charger_yaml(
            self.racine / "reference" / "legislation" / "affiliations.yaml"
        ).get("affiliations", {})
        return frozenset(
            code for code, profil in profils.items()
            if any(REGIME_DE_MAYOTTE in (periode.get("regimes") or ())
                   for periode in profil.get("periodes", ()))
        )

    def smic_horaire_releve(self, annee: int) -> tuple[int, float] | None:
        """Le dernier relèvement du SMIC en cours d'``annee`` : (mois, valeur).

        ``None`` si l'année n'en a pas connu après son barème de janvier, ou si
        le fichier n'existe pas. Seul le dernier compte : c'est lui qui est en
        vigueur au 31 décembre.
        """
        return lire_smic_releve(self.racine, annee)

    @cached_property
    def smic_horaire_releves(self) -> tuple[tuple[str, float], ...]:
        """Les relèvements du SMIC en cours d'année (``smic_horaire_releves.csv``)."""
        return lire_smic_releves(self.racine)

    def smic_horaire_au_1er_juillet(self, annee: int) -> float:
        """Le SMIC horaire en vigueur le 1er juillet de cette année : le barème
        de janvier, ou le dernier relèvement qui l'a remplacé d'ici là
        (``smic_horaire_releves.csv``)."""
        courant = self.smic_horaire(annee)
        for jour, valeur in self.smic_horaire_releves:
            if int(jour[:4]) == annee and int(jour[5:7]) <= 7:
                courant = valeur
        return courant

    @cached_property
    def assiette_avpf(self) -> tuple[tuple[str, float], ...]:
        """L'assiette forfaitaire MENSUELLE de l'assurance vieillesse des
        parents au foyer, à chaque date du barème de la Cnav, du 1er juillet
        1972 au dernier publié (``legislation/assiette_avpf.csv``)."""
        import csv

        chemin = self.racine / "reference" / "legislation" / "assiette_avpf.csv"
        if not chemin.exists():
            return ()
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            return tuple(sorted((ligne["date_effet"], float(ligne["assiette_mensuelle"]))
                                for ligne in csv.DictReader(lignes)))

    @cached_property
    def _revenus_avpf(self) -> dict[int, float]:
        return {}

    def revenu_avpf(self, annee: int) -> float:
        """Le salaire qu'une année ENTIÈRE d'assurance vieillesse des parents
        au foyer porte au compte, en euros de cette année.

        La somme des assiettes mensuelles de ses douze mois, telles que la Cnav
        les a fixées : rien avant le 1er juillet 1972, où l'AVPF naît (loi du
        3 janvier 1972). Au-delà du barème, la règle de l'article R. 381-3 :
        169 heures par mois du SMIC en vigueur au 1er juillet de l'année
        précédente. Le modèle portait 1 820 heures du SMIC de janvier de
        l'année, 9 à 10 % de trop peu depuis 1982, 12,5 % avant.
        """
        connu = self._revenus_avpf.get(annee)
        if connu is not None:
            return connu
        datees = self.assiette_avpf
        if datees and annee <= int(datees[-1][0][:4]):
            total = 0.0
            for mois in range(1, 13):
                rang = bisect_right(datees, (f"{annee:04d}-{mois:02d}-01", float("inf")))
                if rang:
                    total += datees[rang - 1][1]
        elif annee < ANNEE_CREATION_AVPF:
            total = 0.0
        else:
            total = (12 * HEURES_AVPF_PAR_MOIS
                     * self.smic_horaire_au_1er_juillet(annee - 1))
        self._revenus_avpf[annee] = total
        return total

    @cached_property
    def heures_par_trimestre(self) -> SerieAnnuelle:
        """Heures de SMIC à cotiser pour valider un trimestre, par année.

        200 heures depuis 1972, 150 depuis 2014. Avant 1972 le seuil n'est pas
        un nombre d'heures : :attr:`salaire_validant_avant_1972`.
        """
        return charger_serie_annuelle(
            self.racine / "reference" / "legislation" / "validation_trimestres.csv",
            colonne_valeur="heures",
            nom="heures_par_trimestre",
        )

    @cached_property
    def salaire_validant_avant_1972(self) -> SerieAnnuelle:
        """Le salaire qui valide un trimestre de 1946 à 1971, en euros.

        R. 351-9 : 18 F de 1946 à 1948, puis, de 1949 à 1971, « le montant
        trimestriel de l'allocation aux vieux travailleurs salariés au 1er
        janvier de l'année considérée » — celui des villes de plus de 5 000
        habitants jusqu'en 1962 (``legislation/salaire_validant_trimestre_avant_1972.csv``).
        """
        return charger_serie_annuelle(
            self.racine / "reference" / "legislation"
            / "salaire_validant_trimestre_avant_1972.csv",
            colonne_valeur="valeur",
            nom="salaire_validant_avant_1972",
        )

    @cached_property
    def salaire_validant_outre_mer(self) -> dict[str, SerieAnnuelle]:
        """Le salaire qui valide un trimestre outre-mer de 1948 à 1995, en euros,
        par colonne du barème de la Cnav : R. 753-21 jusqu'en 1971, puis 200
        heures du SMIC du département au 1er janvier (R. 351-9)
        (``legislation/salaire_validant_trimestre_outre_mer.csv``).
        """
        chemin = (self.racine / "reference" / "legislation"
                  / "salaire_validant_trimestre_outre_mer.csv")
        return {colonne: charger_serie_annuelle(chemin, colonne_valeur=colonne,
                                                nom=f"salaire_validant_outre_mer_{colonne}")
                for colonne in sorted(set(DEPARTEMENTS_D_OUTRE_MER.values()))}

    @cached_property
    def base_mensuelle_prestations_familiales(self) -> SerieAnnuelle:
        """La base mensuelle de calcul des prestations familiales au 1er octobre,
        de 2003 à 2007 : dix-huit puis vingt-sept fois celle de l'année
        précédente font le forfait du commerçant qui commence, à sa
        complémentaire jusqu'en 2008 : le plafond de L. 131-6 (D. 635-10),
        que la caisse fait forfait ; R. 242-16, règle des allocations
        familiales reprise pour la base par D. 633-6, pose les mêmes
        multiples (``legislation/base_mensuelle_prestations_familiales.csv``)."""
        return charger_serie_annuelle(
            self.racine / "reference" / "legislation"
            / "base_mensuelle_prestations_familiales.csv",
            colonne_valeur="valeur",
            nom="base_mensuelle_prestations_familiales",
        )

    @cached_property
    def plafond_assujettissement_avant_1947(self) -> SerieAnnuelle:
        """Le plafond d'assujettissement aux assurances sociales de 1930 à 1946, en
        euros : le salarié payé au-delà n'était pas assuré, ne subissait aucune
        retenue et ne valide rien (loi du 30 avril 1930, article 1er ;
        ``legislation/plafond_assujettissement_avant_1947.csv``)."""
        return charger_serie_annuelle(
            self.racine / "reference" / "legislation"
            / "plafond_assujettissement_avant_1947.csv",
            colonne_valeur="valeur",
            nom="plafond_assujettissement_avant_1947",
        )

    @cached_property
    def taux_retenue_avant_1946(self) -> SerieAnnuelle:
        """La part de l'assuré dans la double contribution des assurances
        sociales, de 1936 à 1945 : 4 %, puis 5,5 % sur l'année 1945
        (``legislation/taux_retenue_avant_1946.csv``)."""
        return charger_serie_annuelle(
            self.racine / "reference" / "legislation" / "taux_retenue_avant_1946.csv",
            colonne_valeur="valeur",
            nom="taux_retenue_avant_1946",
        )

    @cached_property
    def statuts_assures_sociaux(self) -> frozenset[str]:
        """Les statuts que le routage porte aux assurances sociales de 1930 à
        1944 (``legislation/affiliations.yaml``) : leur retenue fait les
        trimestres d'avant 1946. Le fonctionnaire, l'agent d'un régime spécial,
        l'indépendant n'y étaient pas, et leurs années gardent leur décompte."""
        profils = charger_yaml(
            self.racine / "reference" / "legislation" / "affiliations.yaml"
        ).get("affiliations", {})
        return frozenset(
            code for code, profil in profils.items()
            if any("assurances_sociales" in (periode.get("regimes") or ())
                   for periode in profil.get("periodes", ()))
        )

    def _assujetti(self, revenu: float, annee: int, fraction: float) -> bool:
        """Le salaire de l'année, sur ses mois travaillés, ne dépasse pas le
        plafond d'assujettissement aux assurances sociales, ou l'année n'en a
        plus. Un micro-euro de marge : un salaire pile sur le plafond reste
        assujetti."""
        plafond = self.plafond_assujettissement_avant_1947
        if not plafond.premiere_annee <= annee <= plafond.derniere_annee:
            return True
        return revenu <= plafond(annee) * fraction + 1e-6

    def _trimestres_de_la_retenue(self, revenu: float, annee: int,
                                  fraction: float) -> int:
        """Les trimestres d'un assuré social avant 1946, que R. 351-9 lit sur la
        retenue : rien avant le 1er juillet 1930 ; de 1930 à 1935, des
        cotisations journalières, soixante par trimestre, que le salaire ne dit
        pas — un par trimestre civil travaillé, deux en 1930 ; de 1936 à 1945,
        autant que la retenue de l'année paie de fois 15 anciens francs."""
        if annee < DEBUT_DES_ASSURANCES_SOCIALES:
            return 0
        taux = self.taux_retenue_avant_1946
        if annee < taux.premiere_annee:
            if annee == DEBUT_DES_ASSURANCES_SOCIALES:
                return min(MOIS_ASSURES_EN_1930, round(12 * fraction)) // 3
            return 4
        return _trimestres_au_seuil(taux(annee) * revenu, RETENUE_D_UN_TRIMESTRE)

    def trimestres_valides(self, revenu: float, annee: int, outre_mer: str = "",
                           fraction: float = 1.0, assure_social: bool = True,
                           mayotte: bool = False) -> int:
        """Trimestres qu'un revenu d'activité valide dans l'année.

        Quatre au plus, et zéro si le revenu n'atteint pas le seuil du premier :
        200 heures de SMIC depuis 1972, 150 depuis 2014 ; de 1946 à 1971, le
        salaire que R. 351-9 fixe, 18 F puis le trimestre de l'allocation aux
        vieux travailleurs salariés. Avant 1946, la règle se lit sur la retenue
        des assurances sociales (:meth:`_trimestres_de_la_retenue`), et jusqu'en
        1946 le salarié payé au-delà de leur plafond d'assujettissement n'en
        subissait aucune.

        ``outre_mer``, le département où l'assuré a travaillé dans l'année (une
        clef de :data:`DEPARTEMENTS_D_OUTRE_MER`), lui donne son seuil : aucun
        trimestre avant 1948, puis :attr:`salaire_validant_outre_mer` jusqu'en
        1995 ; depuis 1996, le SMIC y est celui de la métropole.

        ``fraction``, la part de l'année que la carrière couvre, proratise le
        plafond d'assujettissement et dit les mois assurés de 1930 ;
        ``assure_social``, que le statut de l'année relevait des assurances
        sociales (:attr:`statuts_assures_sociaux`) : les autres gardent avant
        1946 quatre trimestres par année travaillée.

        ``mayotte``, que le statut de l'année relevait du régime des salariés
        de Mayotte (:attr:`statuts_de_mayotte`), lui donne le seuil de sa
        caisse depuis 2002, la première année du Smig mahorais.
        """
        if revenu <= 0:
            return 0
        if mayotte and annee >= self.smig_mayotte.premiere_annee:
            # MAYOTTE. Le modèle validait les années des salariés de Mayotte
            # au SMIC national : le décret n° 2003-589 (art. 8) les valide au
            # salaire minimum en vigueur à Mayotte, plus bas, fois 200 heures
            # jusqu'en 2016 et 150 depuis (action 177, étape 3).
            return _trimestres_au_seuil(revenu, self.seuil_d_un_trimestre(annee, mayotte=True))
        if outre_mer and annee <= self._salaire_validant_du_departement(outre_mer).derniere_annee:
            # L'OUTRE-MER. Le modèle validait les années travaillées outre-mer
            # au seuil de la métropole : R. 753-21 et R. 351-9 leur donnent le
            # leur, plus bas de 1949 à 1951 et de 1972 à 1995, et rien n'y
            # comptait avant 1948 (action 138, étape 6).
            return _trimestres_au_seuil(revenu, self.seuil_d_un_trimestre(annee, outre_mer))
        if annee < self.heures_par_trimestre.premiere_annee:
            # LE SEUIL D'AVANT 1972. Le modèle validait quatre trimestres à toute
            # année travaillée, en écrivant qu'« aucun seuil de montant
            # n'existait » : R. 351-9 en fixe un depuis 1946 (action 138, étape 6).
            # AVANT 1946, LA RETENUE. Il en validait encore quatre au cadre payé
            # au-delà du plafond d'assujettissement, qui ne cotisait pas, et en
            # 1929 : la retenue des assurances sociales les fait (étape 6).
            if assure_social and not self._assujetti(revenu, annee, fraction):
                return 0
            if annee < self.salaire_validant_avant_1972.premiere_annee:
                return (self._trimestres_de_la_retenue(revenu, annee, fraction)
                        if assure_social else 4)
        return _trimestres_au_seuil(revenu, self.seuil_d_un_trimestre(annee))

    def seuil_d_un_trimestre(self, annee: int, outre_mer: str = "",
                             mayotte: bool = False) -> float | None:
        """Le revenu d'activité qui valide un trimestre dans l'année, en euros
        courants : 200 heures de SMIC depuis 1972, 150 depuis 2014 ; de 1946 à
        1971, le salaire que R. 351-9 fixe, 18 F puis le trimestre de
        l'allocation aux vieux travailleurs salariés.

        ``outre_mer`` lui donne celui du département (:meth:`trimestres_valides`),
        infini avant 1948, quand rien n'y comptait. ``None`` avant 1946 : aucun
        montant ne les fait, mais la retenue des assurances sociales
        (:meth:`_trimestres_de_la_retenue`). C'est le seuil qu'un relevé de
        carrière se lit contre, année par année (action 138, étape 10).
        ``mayotte`` lui donne celui de la caisse de Mayotte depuis 2002 : 200
        heures du Smig mahorais du 1er janvier jusqu'en 2016, 150 depuis.
        """
        if mayotte and annee >= self.smig_mayotte.premiere_annee:
            return self.heures_par_trimestre_mayotte(annee) * self.smig_mayotte(annee)
        if outre_mer:
            serie = self._salaire_validant_du_departement(outre_mer)
            if annee < serie.premiere_annee:
                return math.inf
            if annee <= serie.derniere_annee:
                return serie(annee)
        heures = self.heures_par_trimestre
        if annee >= heures.premiere_annee:
            return heures(annee) * self.smic_horaire(annee)
        anciens = self.salaire_validant_avant_1972
        return anciens(annee) if annee >= anciens.premiere_annee else None

    def _salaire_validant_du_departement(self, outre_mer: str) -> SerieAnnuelle:
        """La série de :attr:`salaire_validant_outre_mer` du département
        ``outre_mer``, une clef de :data:`DEPARTEMENTS_D_OUTRE_MER`."""
        if outre_mer not in DEPARTEMENTS_D_OUTRE_MER:
            raise ValueError(f"département d'outre-mer inconnu : {outre_mer!r}")
        return self.salaire_validant_outre_mer[DEPARTEMENTS_D_OUTRE_MER[outre_mer]]

    @cached_property
    def plafond_securite_sociale(self) -> SerieAnnuelle:
        """Plafond annuel de la Sécurité sociale, en euros courants.

        Au-delà de la dernière valeur publiée, le plafond suit la croissance du
        salaire moyen, conformément à l'article L. 241-3 du code de la sécurité
        sociale.
        """
        serie = charger_serie_annuelle(
            self.racine / "reference" / "macro" / "plafond_securite_sociale.csv",
            colonne_valeur="pass_eur",
            nom="pass",
        )
        return self._prolonger_comme_le_plafond(serie, "pass")

    def _prolonger_comme_le_plafond(self, serie: SerieAnnuelle, nom: str) -> SerieAnnuelle:
        """``serie`` prolongée au-delà de sa dernière valeur publiée par la
        croissance du salaire moyen, en ``estimee``, sauf si les hypothèses
        l'interdisent (``plafond_suit_salaire_moyen``)."""
        from .chargement import ValeurAnnuelle

        if not self._hypotheses.get("plafond_suit_salaire_moyen", True):
            return serie

        valeurs = {a: serie.brut(a) for a in serie.annees()}
        courant = serie(serie.derniere_annee)
        croissance = float(self.projection["salaire_moyen_nominal"])
        for annee in range(serie.derniere_annee + 1, self.projection["fin"] + 1):
            courant *= 1 + croissance
            valeurs[annee] = ValeurAnnuelle(annee, courant, Fiabilite.ESTIMEE)
        return SerieAnnuelle(valeurs, nom, "escalier")

    @cached_property
    def plafond_mayotte(self) -> SerieAnnuelle:
        """Le plafond annuel des cotisations de la caisse de sécurité sociale de
        Mayotte, en euros, depuis 1987 (:func:`charger_plafond_de_mayotte`).
        Au-delà de la dernière valeur publiée, il suit la croissance du salaire
        moyen, comme le plafond de la Sécurité sociale."""
        return self._prolonger_comme_le_plafond(
            charger_plafond_de_mayotte(self.racine), "plafond_mayotte")

    @cached_property
    def plafond_polynesie(self) -> SerieAnnuelle:
        """Le plafond annuel de la tranche A des salariés de Polynésie française,
        en euros, depuis 1968 (:func:`charger_plafond_de_polynesie`). Au-delà du
        dernier arrêté lu, il garde la part du plafond de la Sécurité sociale qu'il
        fait cette année-là, comme les bornes des fichiers de régime des deux
        tranches (``bornes_en_plafonds``) : l'un sans les autres, une bande du
        salaire compterait deux fois, ou aucune."""
        from .chargement import ValeurAnnuelle

        serie = charger_plafond_de_polynesie(self.racine)
        derniere, plafond = serie.derniere_annee, self.plafond_securite_sociale
        part = serie(derniere) / plafond(derniere)
        valeurs = {a: serie.brut(a) for a in serie.annees()}
        valeurs.update({a: ValeurAnnuelle(a, part * plafond(a), Fiabilite.ESTIMEE)
                        for a in range(derniere + 1, self.projection["fin"] + 1)})
        return SerieAnnuelle(valeurs, "plafond_polynesie", "escalier")

    def plafond_de_cotisations(self, annee: int, mayotte: bool = False,
                               polynesie: bool = False) -> float:
        """Le plafond annuel des cotisations de l'année, en euros : celui de la
        Sécurité sociale, ou, au régime des salariés de Mayotte (``mayotte``),
        celui de sa caisse depuis 1987 (:attr:`plafond_mayotte`), ou, à la
        tranche A des salariés de Polynésie (``polynesie``), celui du
        territoire depuis 1968 (:attr:`plafond_polynesie`)."""
        if mayotte and annee >= self.plafond_mayotte.premiere_annee:
            return self.plafond_mayotte(annee)
        if polynesie and annee >= self.plafond_polynesie.premiere_annee:
            return self.plafond_polynesie(annee)
        return self.plafond_securite_sociale(annee)

    # -- grandeurs dérivées --------------------------------------------------

    @cached_property
    def _stock_agirc_arrco(self) -> tuple[dict[int, float], int]:
        """Pensions annuelles par bénéficiaire, en euros de l'année jusqu'au
        dernier barème, puis en euros de cette dernière année.

        On ne lit qu'un montant de l'EACR. En 2018, l'enquête compte déjà
        les deux caisses ensemble et le point Arrco devient à la fusion un
        point unifié. Après le dernier barème, seule l'évolution des charges
        par retraité du COR 2024 prolonge la moyenne. Les charges ne sont
        pas elles-mêmes une masse de pensions de droit direct.
        """
        dossier = self.racine / "reference" / "regimes"
        ancrage = self._hypotheses["stock_agirc_arrco"]["ancrage"]
        pensions, _ = charger_table_csv(dossier / "pensions_moyennes.csv",
                                        ("caisse", "annee"), "pension")
        valeurs, _ = charger_table_csv(dossier / "valeurs_point.csv",
                                       ("regime", "mesure", "annee"), "valeur")
        tarifs = {int(a): valeur for (regime, mesure, a), valeur in valeurs.items()
                  if regime == "agirc_arrco" and mesure == "valeur_service"}
        tarifs[2018] = valeurs["arrco", "valeur_service", "2018"]
        dernier = max(tarifs)
        points = 12 * pensions["agirc_arrco", str(ancrage)] / tarifs[ancrage]
        annuelles = {a: points * tarifs[a] for a in range(2018, dernier + 1)}
        comptes, _ = charger_table_csv(dossier / "comptes_regimes.csv",
                                       ("regime", "poste", "annee"), "montant_md")
        retraites, _ = charger_table_csv(dossier / "retraites_projetes.csv",
                                         ("caisse", "annee"), "retraites")

        def par_retraite(annee: int) -> float:
            charge = comptes["agirc_arrco", "depenses", str(annee)]
            effectif = retraites["agirc_arrco", str(annee)]
            if charge <= 0 or effectif <= 0:
                raise ValueError(f"{annee} : compte ou effectif Agirc-Arrco invalide")
            return charge / effectif

        reference = par_retraite(dernier)
        horizon = max(int(a) for caisse, a in retraites if caisse == "agirc_arrco")
        for annee in range(dernier + 1, horizon + 1):
            annuelles[annee] = annuelles[dernier] * par_retraite(annee) / reference
        return annuelles, dernier

    def stock_agirc_arrco(self, annee: int, euros: int) -> float | None:
        """Pension annuelle moyenne en euros constants sur le champ unifié."""
        if annee < 2018:
            return None
        pensions, dernier = self._stock_agirc_arrco
        if annee not in pensions:
            return None
        return pensions[annee] / self.coefficient_prix(euros, min(annee, dernier))

    @cached_property
    def _stock_ircantec(self) -> tuple[dict[int, float], float]:
        """Pension annuelle moyenne en euros courants, jusqu'au dernier point.

        Les deux observations de la DREES donnent des équivalents de points
        du stock, pas les points acquis pendant une carrière individuelle.
        Les années intermédiaires restent disponibles pour le contrôle.
        """
        reglage = self._hypotheses["stock_ircantec"]
        debut, fin = reglage["debut"], reglage["fin"]
        part = reglage["part_carrieres_entieres"]
        if not (debut < fin and 0 <= part <= 1):
            raise ValueError("Hypothèses du stock Ircantec incohérentes")
        dossier = self.racine / "reference" / "regimes"
        pensions, _ = charger_table_csv(dossier / "pensions_moyennes.csv",
                                        ("caisse", "annee"), "pension")
        valeurs, _ = charger_table_csv(dossier / "valeurs_point.csv",
                                       ("regime", "mesure", "annee"), "valeur")
        tarifs = {int(a): valeur for (regime, mesure, a), valeur in valeurs.items()
                  if regime == "ircantec" and mesure == "valeur_service"}

        def points(annee: int) -> float:
            return 12 * pensions["ircantec", str(annee)] / tarifs[annee]

        initial, final = points(debut), points(fin)
        annuelles = {}
        for annee in range(debut, max(tarifs) + 1):
            progression = (min(annee, fin) - debut) / (fin - debut)
            annuelles[annee] = (initial + progression * (final - initial)) * tarifs[annee]
        return annuelles, part

    def stock_ircantec(self, annee: int, euros: int) -> tuple[float, float]:
        """Pension annuelle en euros constants et part des contrats entiers.

        Après le dernier barème, le point conserve son pouvoir d'achat.
        """
        pensions, part = self._stock_ircantec
        reference = min(annee, max(pensions))
        return pensions[reference] / self.coefficient_prix(euros, reference), part

    def coefficient_prix(self, annee_depart: int, annee_arrivee: int) -> float:
        """Coefficient de passage d'euros de ``annee_depart`` en euros de ``annee_arrivee``.

        Sert à exprimer tous les résultats dans une unité comparable — sans quoi
        confronter une pension liquidée en 1975 à une pension de 2026 n'a aucun
        sens.
        """
        if annee_arrivee == annee_depart:
            return 1.0
        if annee_arrivee > annee_depart:
            coefficient = 1.0
            for annee in range(annee_depart + 1, annee_arrivee + 1):
                coefficient *= 1 + self.inflation(annee)
            return coefficient
        return 1.0 / self.coefficient_prix(annee_arrivee, annee_depart)

    def montant_entre_deux_lus(self, montant: float, annee_depart: int,
                               rejoint: tuple[int, float] | None, annee: int) -> float:
        """Un montant lu en ``annee_depart``, en euros de ``annee`` : par les prix.

        ``rejoint``, ``(année, euros)``, est le montant lu suivant, quand rien
        n'est publié entre les deux. [HYPOTHÈSE] Ce que les prix n'expliquent pas
        de l'un à l'autre se répartit alors à pas constant sur les années qui les
        séparent : le forfait et la pension de la CNBF, lus en 1978 puis en 2012
        et en 2014 (fiches ``cnbf_cotisation_forfaitaire`` et ``baremes_cnbf``).
        """
        par_les_prix = montant * self.coefficient_prix(annee_depart, annee)
        if rejoint is None:
            return par_les_prix
        arrivee, euros = rejoint
        ecart = euros / (montant * self.coefficient_prix(annee_depart, arrivee))
        return par_les_prix * ecart ** ((annee - annee_depart) / (arrivee - annee_depart))

    def coefficient_salaire_moyen(self, annee_depart: int, annee_arrivee: int) -> float:
        """Coefficient de passage par le salaire moyen par tête, d'une année à
        l'autre : le produit de ses croissances nominales.

        Prolonge un barème que son texte indexe sur les salaires : la valeur
        d'achat du point Agirc-Arrco, au-delà du dernier barème publié
        (``regimes/prolongement_points.csv``).
        """
        if annee_arrivee == annee_depart:
            return 1.0
        if annee_arrivee > annee_depart:
            coefficient = 1.0
            for annee in range(annee_depart + 1, annee_arrivee + 1):
                coefficient *= 1 + self.salaire_moyen(annee)
            return coefficient
        return 1.0 / self.coefficient_salaire_moyen(annee_arrivee, annee_depart)

    @cached_property
    def _traitement_a_venir(self) -> tuple[int, dict[int, float]]:
        """Le traitement indiciaire relatif au salaire moyen, année par année,
        de l'année de base à la fin du raccord : voir
        :meth:`traitement_indiciaire_relatif`."""
        regle = self._hypotheses.get("traitement_indiciaire")
        if not regle:
            return 0, {}
        base = int(regle["annee_base"])
        nominal, reel, raccord = regle["nominal"], regle["reel"], regle["raccord"]
        fin = int(raccord["jusqu_a"])
        relatif = {base: 1.0}
        indice = 1.0
        for annee in range(base + 1, fin + 1):
            salaire = 1.0 + self.salaire_moyen(annee)
            prix = 1.0 + self.inflation(annee)
            borne_reelle = (1.0 + float(reel["taux"])) * prix
            if int(nominal["depuis"]) <= annee <= int(nominal["jusqu_a"]):
                traitement = 1.0 + float(nominal["taux"])
            elif int(reel["depuis"]) <= annee <= int(reel["jusqu_a"]):
                traitement = borne_reelle
            elif int(raccord["depuis"]) <= annee:
                duree = fin - int(raccord["depuis"]) + 1
                part = (annee - int(raccord["depuis"]) + 1) / duree
                traitement = borne_reelle + (salaire - borne_reelle) * part
            else:
                traitement = salaire
            indice *= traitement / salaire
            relatif[annee] = indice
        return base, relatif

    @cached_property
    def _point_indice(self) -> SerieAnnuelle:
        """La valeur annuelle d'un point d'indice majoré, au 1er janvier."""
        return charger_serie_annuelle(
            self.racine / "reference" / "legislation" / "point_indice_fonction_publique.csv",
            colonne_valeur="valeur",
            nom="point_indice_fonction_publique",
        )

    def _du_flux_de(self, caisse: str, fichier: str, colonne: str) -> SerieAnnuelle:
        """Une mesure annuelle des pensions que ``caisse`` a mises en paiement."""
        return charger_serie_annuelle(
            self.racine / "reference" / "macro" / fichier, colonne_valeur=colonne,
            nom=f"{colonne}:{caisse}", interpolation="ponctuelle", filtre={"caisse": caisse})

    def indice_de_liquidation(self, caisse: str, annee: int) -> float:
        """L'indice majoré moyen auquel se liquident les pensions de droit
        direct que ``caisse``, de la fonction publique, met en paiement dans
        l'année (``macro/indice_liquidation_fonction_publique.csv``) ; celui du
        bord au-delà des années publiées.

        TOUTES les pensions de l'année. Depuis 2013, l'indice que l'État publie
        laisse celles que le minimum garanti relève ; elles y reviennent, à
        leur part de l'année
        (``macro/part_minimum_garanti_fonction_publique.csv``) et à leur
        indice, rapporté à celui des autres (``minimum_garanti`` de
        ``macro/hypotheses_projection.yaml``, qui dit la mesure et sa preuve).
        """
        indice = self._du_flux_de(caisse, "indice_liquidation_fonction_publique.csv",
                                  "indice")(annee)
        laissees = self._hypotheses["traitement_indiciaire"]["minimum_garanti"]
        indices = laissees["indices"].get(caisse)
        if indices is None or annee < int(laissees["laisse_depuis"]):
            return indice
        part = self._du_flux_de(caisse, "part_minimum_garanti_fonction_publique.csv",
                                "part")(annee)
        return indice * (1.0 - part + part * indices["au_minimum"] / indices["les_autres"])

    def _traitement(self, caisse: str, annee: int) -> float:
        """Le traitement moyen auquel se liquident les pensions que ``caisse``
        met en paiement dans l'année, en euros : l'indice, fois le point, dont
        la moyenne de l'année est celle de ses deux 1er janvier."""
        return (self.indice_de_liquidation(caisse, annee)
                * (self._point_indice(annee) + self._point_indice(annee + 1)) / 2.0)

    @cached_property
    def _traitements_passes(self) -> dict[str, dict[int, float]]:
        """Le même, de chaque caisse, chaque année mesurée avant l'année de
        base."""
        base, _ = self._traitement_a_venir
        indices, _ = charger_table_csv(
            self.racine / "reference" / "macro" / "indice_liquidation_fonction_publique.csv",
            ("caisse", "annee"), "indice")
        passes: dict[str, dict[int, float]] = {}
        for caisse, annee in ((caisse, int(annee)) for caisse, annee in indices):
            if annee < base:
                passes.setdefault(caisse, {})[annee] = (
                    self._traitement(caisse, annee) / self._traitement(caisse, base)
                    * self.coefficient_salaire_moyen(annee, base))
        return passes

    def traitement_indiciaire_relatif(self, caisse: str, annee: int) -> float:
        """Le traitement indiciaire des fonctionnaires que ``caisse`` pensionne,
        rapporté au salaire moyen, 1 l'année de base (``traitement_indiciaire``
        de ``macro/hypotheses_projection.yaml``).

        APRÈS ELLE, la convention du COR (annexe méthodologique du rapport de
        juin 2026, note 40), la même pour toutes les caisses : le traitement
        croît de 0,1 % en euros courants en 2026 et 2027, de 0,1 % en euros
        constants de 2028 à 2032, puis rejoint en cinq ans le salaire moyen,
        qu'il suit dès 2038. Il décroche donc du salaire moyen, et la part des
        primes monte d'autant
        (:meth:`~retraite_notionnelle.castypes.CasType.construire`). La
        dernière valeur au-delà du raccord.

        AVANT ELLE, le décrochage déjà fait, mesuré chaque année depuis 2000 :
        l'indice auquel la caisse liquide ses pensions de l'année
        (:meth:`indice_de_liquidation`), fois le point, rapportés au salaire
        moyen (action 197). La première année mesurée, reconduite avant elle ;
        1 sans la règle.
        """
        base, a_venir = self._traitement_a_venir
        if not a_venir:
            return 1.0
        if annee >= base:
            return a_venir[min(annee, max(a_venir))]
        passe = self._traitements_passes[caisse]
        return passe[max(annee, min(passe))]

    def delai_entree_fonction_publique(self, generation: int) -> float:
        """Les années qu'un fonctionnaire de l'État né en ``generation`` passe
        sous un autre statut avant d'entrer dans son régime
        (``entree_fonction_publique`` de ``macro/hypotheses_projection.yaml``,
        action 147, étape 11 ; action 159, étape 5).

        Deux pour la génération 1944, six pour la génération 1961 : ce qui
        sépare la carrière du cas type, à son départ, des services que le
        jaune pensions mesure aux départs de 2004 et de 2025 (annexe au PLF
        2027, tableau 95). Six de plus pour la génération 2000, la durée de
        services retenue pour la proratisation baissant « d'environ 6 ans »
        (rapport du COR de juin 2026, note 69).
        """
        return self.delai_entree("entree_fonction_publique", generation)

    def delai_entree(self, serie: str, generation: int) -> float:
        """Les années qu'un assuré né en ``generation`` passe
        sous un autre statut avant d'entrer dans son régime, lues dans la
        série ``serie`` de ``macro/hypotheses_projection.yaml`` (État, CNRACL
        ou indépendants). En ligne droite entre les
        points de la série, la valeur du bord au-delà, zéro sans elle. Seuls
        les cas types la lisent, sous les conventions du COR
        (:meth:`~retraite_notionnelle.castypes.CasType.construire`).
        """
        points = sorted((int(point["generation"]), float(point["annees"]))
                        for point in self._hypotheses.get(serie) or ())
        if not points:
            return 0.0
        if generation <= points[0][0]:
            return points[0][1]
        for (debut, avant), (fin, apres) in zip(points, points[1:]):
            if generation <= fin:
                return avant + (apres - avant) * (generation - debut) / (fin - debut)
        return points[-1][1]

    def coefficient_smic(self, annee_depart: int, annee_arrivee: int) -> float:
        """Coefficient de passage par le SMIC, d'une année à l'autre.

        Plusieurs montants du droit positif ne suivent ni les prix ni les
        salaires mais **le salaire minimum de croissance** : le plafond
        d'écrêtement du minimum contributif depuis février 2014, les deux
        montants du minimum lui-même depuis la réforme du 14 avril 2023. Les
        revaloriser sur les prix, comme le faisait le modèle, les décrochait
        d'autant que le SMIC a progressé plus vite.
        """
        depart = self.smic_horaire(annee_depart)
        return self.smic_horaire(annee_arrivee) / depart if depart > 0 else 1.0

    @cached_property
    def revalorisation_portee_au_compte(self) -> list[tuple[int, int, dict[int, float]]]:
        """Colonnes de revalorisation publiées par la Cnav, par date d'effet.

        Une colonne par circulaire : année de la date d'effet, MOIS de cette
        date, et le coefficient par année de perception. Triées par date.

        Le mois n'était pas conservé — seul un drapeau disait si la date était
        le 1er janvier. Or les circulaires ne prennent pas toutes effet au
        1er janvier, et deux d'entre elles portent la même année : la
        revalorisation exceptionnelle du 1er juillet 2022 dépasse celle du
        1er janvier de 3,9 %. Sans le mois, toutes les liquidations de 2022
        lisaient la colonne de janvier, y compris celles du second semestre,
        auxquelles la caisse oppose celle de juillet.

        Le coefficient entre deux années se lit dans UNE colonne, par rapport de
        deux de ses valeurs. Une seule colonne suffirait donc en théorie ; en
        pratique la caisse tronque sa table à trois décimales et repart chaque
        année de la précédente, si bien que reconstruire une colonne depuis une
        autre dérive avec la distance — 0,02 % à deux ans, 0,16 % à sept.
        """
        return self._colonnes_de_revalorisation("revalorisation_salaires.csv")

    @cached_property
    def revalorisation_portee_au_compte_anciennes(
            self) -> list[tuple[int, int, dict[int, float]]]:
        """Les colonnes de la Cnav d'AVANT octobre 2017, par date d'effet.

        Quatre-vingt-huit, de l'arrêté du 14 mai 1946 à la colonne d'octobre
        2015 (``revalorisation_salaires_anciennes.csv``). Elles ne servent qu'à
        la date où elles sont en vigueur
        (:meth:`colonne_de_revalorisation_en_vigueur`), jamais par rapport de
        deux de leurs valeurs : avant 1952, l'arrêté fixait un coefficient par
        année de perception, et ce rapport n'y vaut pas revalorisation.
        Jusqu'au 5 octobre 2026, le modèle reconstruisait toute liquidation
        d'avant 2017 depuis la colonne d'octobre 2017, et ``docs/limites.md``
        disait la dérive « invérifiable ».
        """
        return self._colonnes_de_revalorisation("revalorisation_salaires_anciennes.csv")

    @cached_property
    def revalorisation_cotisations_1930_1944(
            self) -> list[tuple[int, int, dict[int, float]]]:
        """Les colonnes de la Cnav des COTISATIONS de 1930 à 1944, par date
        d'effet, de l'arrêté du 14 mai 1946 à la dernière édition du barème
        (``revalorisation_cotisations_1930_1944.csv``) : le moteur en tire le
        salaire revalorisé des années des assurances sociales
        (``coefficientDesAssurancesSociales``, moteur/js/macro.js)."""
        return self._colonnes_de_revalorisation("revalorisation_cotisations_1930_1944.csv")

    def _colonnes_de_revalorisation(self, fichier: str
                                    ) -> list[tuple[int, int, dict[int, float]]]:
        import csv

        chemin = self.racine / "reference" / "legislation" / fichier
        if not chemin.exists():
            return []
        colonnes: dict[str, dict[int, float]] = {}
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            for ligne in csv.DictReader(lignes):
                colonnes.setdefault(ligne["date_effet"], {})[
                    int(ligne["annee_perception"])
                ] = float(ligne["coefficient"])
        return sorted(
            (int(effet[:4]), int(effet[5:7]), table)
            for effet, table in colonnes.items()
        )

    @cached_property
    def _colonnes_en_vigueur(self) -> tuple[list[tuple[int, int]],
                                            list[tuple[dict[int, float], int]]]:
        """Toutes les colonnes publiées, anciennes et récentes, triées par date
        d'effet : leurs dates, et chacune avec sa dernière année de perception."""
        toutes = sorted(self.revalorisation_portee_au_compte_anciennes
                        + self.revalorisation_portee_au_compte,
                        key=lambda colonne: (colonne[0], colonne[1]))
        return ([(annee, mois) for annee, mois, _ in toutes],
                [(table, max(table)) for _, _, table in toutes])

    def colonne_de_revalorisation_en_vigueur(
            self, annee: int, mois: int = 1) -> tuple[dict[int, float], int] | None:
        """La colonne que la caisse oppose à une liquidation du premier jour de
        ce mois, et sa dernière année de perception.

        La plus récente dont la date d'effet ne lui est pas postérieure : une
        colonne vaut jusqu'à la suivante — celle d'avril 1953 jusqu'en mars
        1955, celle d'octobre 2017 jusqu'à la fin de 2018. ``None`` avant la
        première, et après l'année de la dernière, qui ne dit rien des
        revalorisations suivantes.
        """
        dates, colonnes = self._colonnes_en_vigueur
        rang = bisect_right(dates, (annee, mois)) - 1
        if rang < 0:
            return None
        if rang == len(dates) - 1 and annee > dates[rang][0]:
            return None
        return colonnes[rang]

    def coefficient_revalorisation_portee_au_compte(self, annee_depart: int,
                                                    annee_arrivee: int,
                                                    mois_arrivee: int = 1) -> float:
        """Revalorisation d'un salaire PORTÉ AU COMPTE, telle que l'arrêté la fixe.

        C'est la grandeur qui commande le salaire annuel moyen : la moyenne
        porte sur les N MEILLEURES années, et « meilleures » se juge sur des
        salaires revalorisés — changer les coefficients ne déplace donc pas
        seulement le niveau de chaque année, cela change lesquelles sont
        retenues. Le modèle l'approchait par « les salaires jusqu'en 1986, les
        prix depuis », ce qui SUR-revalorisait les salaires anciens de 12 % sur
        quarante ans.

        Le coefficient est d'abord celui de la colonne EN VIGUEUR à la date de
        liquidation (:meth:`colonne_de_revalorisation_en_vigueur`), que la
        caisse oppose sans calcul ; depuis que le dépôt lit toutes ses
        colonnes, de 1946 à 2026, c'est le cas de toute liquidation de ces
        années-là. C'est le mois qui désigne la colonne : un départ du
        1er août 2022 relève de la circulaire du 1er juillet, un départ du
        1er mars 2022 de celle du 1er janvier, et les deux diffèrent de 3,9 %.
        Un salaire plus récent que la colonne n'a encore reçu aucune
        revalorisation : coefficient 1.

        Au-delà de la dernière colonne, on prolonge chaque coefficient au
        millième inférieur après chaque hausse de prix, comme la caisse le
        fait à chacun de ses passages depuis 1993. Pour les salaires sans ancre, le rapport
        de deux valeurs de la colonne récente la plus proche
        (:meth:`coefficient_revalorisation_par_rapport`). ``docs/limites.md``
        dit ce que chacun coûte.
        """
        if annee_arrivee == annee_depart:
            return 1.0
        if annee_arrivee < annee_depart:
            return 1.0 / self.coefficient_revalorisation_portee_au_compte(
                annee_arrivee, annee_depart
            )
        fin = self.derniere_liquidation_revalorisee
        if fin is not None and annee_arrivee > fin:
            table = self.revalorisation_portee_au_compte[-1][2]
            # Parue en cours d'année, la colonne porte déjà le salaire de l'année.
            initial = table.get(annee_depart, 1.0 if annee_depart >= fin else None)
            if initial is not None:
                # Comme dans macro.js, garder des millièmes entiers. Tolérer
                # l'erreur binaire du produit à la frontière de deux entiers.
                milliemes = round(initial * 1000)
                for annee in range(max(fin, annee_depart) + 1, annee_arrivee + 1):
                    produit = milliemes * (1 + self.inflation(annee))
                    milliemes = int(produit + sys.float_info.epsilon * produit)
                return milliemes / 1000
        en_vigueur = self.colonne_de_revalorisation_en_vigueur(annee_arrivee, mois_arrivee)
        if en_vigueur is not None:
            table, derniere = en_vigueur
            if annee_depart in table:
                return table[annee_depart]
            if annee_depart > derniere:
                return 1.0
        return self.coefficient_revalorisation_par_rapport(
            annee_depart, annee_arrivee, mois_arrivee)

    def coefficient_revalorisation_par_rapport(self, annee_depart: int,
                                               annee_arrivee: int,
                                               mois_arrivee: int = 1) -> float:
        """La revalorisation de ``annee_depart`` à ``annee_arrivee``, lue par
        RAPPORT de deux valeurs d'une colonne récente, de 2017 ou après.

        Trois chemins, du plus sûr au moins sûr :

        1. la colonne récente de l'année d'arrivée, en vigueur à son mois ;
        2. sinon la colonne récente la PLUS PROCHE, par rapport de deux de ses
           valeurs. Ancrer sur la plus proche plutôt que sur la plus récente
           réduit la dérive que les arrondis de la caisse accumulent, beaucoup
           en moyenne, deux fois au pire ;
        3. hors de toute colonne, l'ancienne approximation, ancrée sur la borne
           connue quand il y en a une.

        C'est aussi le taux annuel que lit le mode d'indexation
        ``revalorisation_portee_au_compte`` : le rapport de deux années
        consécutives. Il ne lit que les colonnes récentes, qui sont
        multiplicatives ; les anciennes ne servent qu'en vigueur.
        """
        if annee_arrivee == annee_depart:
            return 1.0
        if annee_arrivee < annee_depart:
            return 1.0 / self.coefficient_revalorisation_par_rapport(
                annee_arrivee, annee_depart
            )
        colonnes = self.revalorisation_portee_au_compte
        if not colonnes:
            return self.coefficient_revalorisation_salaires(annee_depart, annee_arrivee)

        en_vigueur = [
            table for annee, mois, table in colonnes
            if annee == annee_arrivee and mois <= mois_arrivee
            and annee_depart in table
        ]
        if en_vigueur:
            return en_vigueur[-1][annee_depart]

        # La colonne la plus proche qui porte les deux années. Une colonne dont
        # la date d'effet est POSTÉRIEURE à la liquidation ne peut pas servir
        # pour l'année de celle-ci : son millésime porte déjà une revalorisation
        # que l'assuré n'a pas connue.
        candidates = [
            (abs(annee - annee_arrivee), table)
            for annee, mois, table in colonnes
            if annee_depart in table and annee_arrivee in table
            and (annee != annee_arrivee or mois <= mois_arrivee)
        ]
        if candidates:
            _, table = min(candidates, key=lambda c: c[0])
            return table[annee_depart] / table[annee_arrivee]

        # Au-delà de la dernière colonne, on ANCRE sur elle et on n'approche que
        # le bout du chemin : une liquidation en 2030 lit les circulaires
        # jusqu'en 2026 et n'approche que quatre années, au lieu de tout
        # approcher. En deçà de la première année publiée, il n'y a rien sur
        # quoi ancrer.
        derniere, _, table = colonnes[-1]
        if annee_arrivee > derniere and annee_depart in table:
            return table[annee_depart] * self.coefficient_revalorisation_salaires(
                derniere, annee_arrivee
            )
        return self.coefficient_revalorisation_salaires(annee_depart, annee_arrivee)

    @cached_property
    def derniere_liquidation_revalorisee(self) -> int | None:
        """Dernière année de liquidation que les circulaires publiées couvrent."""
        colonnes = self.revalorisation_portee_au_compte
        return colonnes[-1][0] if colonnes else None

    def coefficient_revalorisation_salaires(self, annee_depart: int,
                                            annee_arrivee: int) -> float:
        """Revalorisation d'un salaire porté au compte, de ``annee_depart`` à
        ``annee_arrivee``.

        Ce n'est pas l'indice des prix. Les salaires inscrits au compte d'un
        assuré sont revalorisés chaque année par un coefficient fixé par
        arrêté, et cet arrêté n'a pas toujours suivi les prix : jusqu'au milieu
        des années 1980, il suivait **l'évolution des salaires**. La bascule
        date de 1987, la loi du 22 juillet 1993 l'ayant ensuite inscrite dans
        la loi et rattachée à l'indice des prix hors tabac.

        L'écart n'est pas un détail de méthode. Sur les Trente Glorieuses, les
        salaires ont crû nettement plus vite que les prix : appliquer la règle
        des prix à ces années-là, comme le faisait le modèle, ramenait au
        compte des salaires anciens très en dessous de ce que le droit y a
        réellement inscrit, et minorait d'autant le salaire de référence des
        carrières commencées avant 1987.

        **Cette règle n'est plus qu'un REPLI.** Les coefficients des arrêtés
        eux-mêmes sont désormais dans le dépôt, et
        :meth:`coefficient_revalorisation_portee_au_compte` les sert là où ils
        existent — c'est-à-dire partout où le salaire de référence est calculé
        sur des années réellement portées au compte. Cette approximation ne vaut
        plus que hors de leur plage, et pour les régimes qui ne portent pas de
        salaire à un compte.
        """
        if annee_arrivee == annee_depart:
            return 1.0
        if annee_arrivee < annee_depart:
            return 1.0 / self.coefficient_revalorisation_salaires(
                annee_arrivee, annee_depart
            )
        coefficient = 1.0
        for annee in range(annee_depart + 1, annee_arrivee + 1):
            if annee >= ANNEE_REVALORISATION_SUR_LES_PRIX:
                coefficient *= 1 + self.inflation(annee)
            else:
                coefficient *= 1 + self.salaire_moyen(annee)
        return coefficient
