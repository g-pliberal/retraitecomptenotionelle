"""Les affirmations du site, confrontées au modèle.

``tests/temoins/pages.json`` fige le texte des pages : il rend visible une
modification, il ne valide aucune affirmation. Ce fichier fait l'autre moitié
du travail, à partir du catalogue ``data/reference/site/affirmations.yaml`` —
c'est la mécanique d'``inventaire.yaml``, appliquée aux phrases du site.

Trois choses, et l'action 34 de la feuille de route dit pourquoi chacune :

* **L'extrait est encore là.** Chaque entrée porte un extrait verbatim, cherché
  dans les témoins des pages — le HTML que le portage JavaScript rend
  caractère pour caractère, donc le site. Une phrase réécrite sans repasser
  par le catalogue fait échouer le test.
* **Le contrôle passe.** Une entrée ``verifiee`` nomme un contrôle qui
  interroge le MODÈLE, jamais le texte. Une entrée ``contredite`` nomme
  l'action qui la refermera et un contrôle qui vérifie qu'elle est ENCORE
  contredite : il tombe le jour où l'action est faite, pour qu'on ne referme
  pas l'action en oubliant la phrase.
* **Rien n'échappe au catalogue.** Toute phrase forte des pages — le contenu
  des ``<strong>`` d'au moins trois mots, ou qui fait une phrase — est dans le
  catalogue, ou déclarée ``sans_portee``. Une phrase nouvelle ne peut pas
  entrer sans qu'on ait dit ce qu'elle engage.
* **Une affirmation sur le monde cite sa source.** La page Risque est une
  revue de littérature : ce que la Grèce a coupé, ce que les juges en ont
  fait. Aucun contrôle du modèle ne peut trancher cela, et ce n'est pas pour
  autant sans portée. L'état ``hors_modele`` le dit, et le test exige alors
  que la source soit citée dans la page même.

Les contrôles sont écrits ici, sous le nom que le catalogue leur donne, et
reçoivent le modèle chargé une fois pour le module. Un contrôle qui lit le
texte d'un témoin le fait pour vérifier qu'une branche du rendu SUIT le
modèle — jamais pour vérifier le texte par lui-même.
"""

from __future__ import annotations

import html
import json
import math
import re
from dataclasses import fields, replace
from functools import cached_property
from pathlib import Path
from statistics import median

import pytest
import yaml

from retraite_notionnelle.avantages import LIGNES_LUES
from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.castypes import GENERATIONS
from retraite_notionnelle.config import (
    RACINE_DONNEES,
    ModeIndexation,
    Parametres,
)
from retraite_notionnelle.contributions_equilibre import charger_contributions_equilibre
from retraite_notionnelle import memoire, pont
from retraite_notionnelle.cout import (
    CONVENTION_RAPPORT,
    financer,
)
from retraite_notionnelle.donnees.bilan import charger_bilan
from retraite_notionnelle.donnees.chargement import (
    Fiabilite, charger_serie_annuelle, journal_certification)
from retraite_notionnelle.donnees.distribution import DistributionPensions, part_femmes
from retraite_notionnelle.remuneration import AnneeComparee, charger_prelevements
from retraite_notionnelle.revalorisation_servie import RevalorisationServie
from retraite_notionnelle.cout import COMPOSANTE_GARANTIE
from retraite_notionnelle.donnees.equilibre import ORGANISMES, POSTES_TRANSFERTS
from retraite_notionnelle.donnees.regimes import charger_taux_appel
from retraite_notionnelle.integration_complementaires import _comptes
from retraite_notionnelle.contexte import Contexte
from retraite_notionnelle.web.site import ErreurSite, disponible, module, site

from outils_garantie import cout_garantie, cout_garantie_par_sexe
from outils_grille import grille_a_la_facade
from facade import Simulateur, fait, liquider
from outils_pont import Saisies, refus_de_la_saisie, saisie_du_portage, sous_le_reglage

#: Le texte du site n'est écrit qu'une fois, en JavaScript : ses constantes et
#: ses fonctions se lisent dans le portage, par node (``web/site.py``). Sans
#: node, rien du site ne se lit, et ses contrôles sont sautés.
pytestmark = pytest.mark.skipif(not disponible(),
                                reason="node absent : le site ne se lit pas sans lui")
g = module("gabarit")
pages = module("pages")
TITRES = pages.TITRES if disponible() else {}

RACINE = Path(__file__).resolve().parents[1]
CATALOGUE = RACINE / "data" / "reference" / "site" / "affirmations.yaml"
TEMOINS = RACINE / "tests" / "temoins" / "pages.json"
NEUTRE = RACINE / "neutre"
FEUILLE_DE_ROUTE = RACINE / "docs" / "feuille_de_route.md"
ARCHIVE_DE_LA_FEUILLE = RACINE / "docs" / "archives" / "feuille_de_route.md"
ETATS = ("verifiee", "contredite", "hors_modele", "sans_portee")
#: Longueur minimale d'un extrait. Elle ne vise pas la précision — c'est le
#: test de présence qui la donne — mais le hasard : une poignée de caractères
#: se retrouve dans n'importe quelle page, et l'entrée ne désignerait plus
#: rien. « En clair. » et « Réserve. » sont les deux plus courts du catalogue,
#: et leur point final les distingue.
LONGUEUR_MINIMALE_EXTRAIT = 8


def du_portage(fonction: str, *arguments, parametres: Parametres | None = None):
    """Ce que rend au portage une règle que les sondes de la prose appellent
    (``pont.droit``), sur le simulateur des ``parametres``, ceux de référence
    sans eux : ces contrôles n'interrogent plus le moteur Python (action 161,
    étape 9b)."""
    lus, refus = pont.droit({"rendu": (fonction, pont.SIMULATEUR, *arguments)}, parametres)
    assert not refus, refus
    return lus["rendu"]

# -- le texte des pages ------------------------------------------------------

_BALISE = re.compile(r"<[^>]+>")
_BLANCS = re.compile(r"\s+")
_FORT = re.compile(r"<strong[^>]*>(.*?)</strong>", re.S)
_MOT = re.compile(r"[^\W\d_]{2,}")


def normaliser(fragment: str) -> str:
    """Balises retirées, entités traduites, blancs repliés : ce qu'on lit."""
    return _BLANCS.sub(" ", html.unescape(_BALISE.sub("", fragment))).strip()


def phrase_forte(texte: str) -> bool:
    """Un ``<strong>`` qui affirme, par opposition à un chiffre ou à un mot.

    Au moins trois mots de deux lettres, ou une phrase entière — un point, un
    deux-points, une interrogation à la fin. « 26,7 ans », « réversion »,
    « Salaire net » sont des étiquettes et des nombres : le modèle les
    produit, la prose ne les affirme pas.

    Un texte d'un seul tenant, sans espace, n'est pas une phrase non plus :
    ``age_jouissance_militaire`` est le code d'une ligne du modèle, cité tel
    quel sous « ce que le modèle a refusé de mesurer ». Le mettre au catalogue
    reviendrait à y mettre des identifiants, que rien n'affirme.
    """
    if " " not in texte:
        return False
    return len(_MOT.findall(texte)) >= 3 or texte.endswith((".", ":", "?", "!"))


def _charger_temoins() -> dict[str, dict]:
    pages = json.loads(TEMOINS.read_text(encoding="utf-8"))
    # Le témoin garde le HTML en morceaux, une ligne ou un élément chacun
    # (``retraite_notionnelle.lignes``) : on le recoud.
    corps = {nom: "".join(page["corps"]) for nom, page in pages.items()}
    temoins = {
        nom: {
            "chemin": page["chemin"],
            # La saisie qui a produit le témoin : c'est elle qui dit si la page
            # a été calculée sous d'autres règles que celles par défaut, et
            # c'est plus sûr qu'une convention de nommage.
            "parametres": page.get("parametres", {}),
            "corps": corps[nom],
            "texte": normaliser(corps[nom]),
        }
        for nom, page in pages.items()
    }
    # Le pied de page est commun à toutes et n'est pas dans les témoins : il
    # entre sous le chemin « * », que le catalogue emploie pour lui.
    pied = g.pied() if disponible() else ""
    temoins["*pied"] = {"chemin": "*", "parametres": {}, "corps": pied,
                        "texte": normaliser(pied)}
    # L'édition neutre n'a pas de témoin : ses pages toutes faites en tiennent
    # lieu, et le catalogue les nomme « neutre:/cout ».
    for fichier in sorted(NEUTRE.rglob("index.html")):
        route = fichier.parent.relative_to(NEUTRE).as_posix()
        corps = re.search(r"<body.*</body>", fichier.read_text(encoding="utf-8"), re.S).group(0)
        temoins[f"neutre, {route}"] = {
            "chemin": "neutre:/" + ("simuler" if route == "." else route),
            "parametres": {}, "corps": corps, "texte": normaliser(corps)}
    return temoins


def _charger_catalogue() -> list[dict]:
    return yaml.safe_load(CATALOGUE.read_text(encoding="utf-8"))["affirmations"]


TEMOINS_PAR_NOM = _charger_temoins()
AFFIRMATIONS = _charger_catalogue()
PAR_ID = {entree["id"]: entree for entree in AFFIRMATIONS}


def pages_de(entree: dict) -> tuple[str, ...]:
    page = entree["page"]
    return tuple(page) if isinstance(page, list) else (page,)


def textes_de(chemin: str) -> list[str]:
    """Le texte de chaque témoin rendu sous ce chemin."""
    return [t["texte"] for t in TEMOINS_PAR_NOM.values() if t["chemin"] == chemin]


# -- le modèle, chargé une fois ---------------------------------------------


class Modele:
    """Le modèle sous les règles par défaut, et quelques carrières.

    Tout est paresseux et mémorisé : un contrôle qui ne regarde qu'une
    carrière ne paie pas le coût agrégé, et le coût n'est calculé qu'une fois
    pour tous ceux qui le lisent.

    Une carrière se saisit comme sur le site, par la requête d'une adresse :
    le portage la lit, en bâtit la carrière et la simule, par la façade des
    tests (``tests/outils_pont.py``, ``tests/facade.py`` ; action 161, étape
    9b). Une naissance s'y écrit avec son jour, que la saisie présumerait
    sinon. Le coût, les carrières types et les données qu'agrègent les pages
    se lisent dans le contexte, qui reste en Python.
    """

    def __init__(self) -> None:
        self.contexte = Contexte()
        self.saisies = Saisies(Simulateur)
        self.sim = self.saisies.simulateur()
        self.base = self.contexte.base
        self._simulations: dict[tuple, object] = {}

    def simuler_requete(self, **parametres):
        cle = tuple(sorted(parametres.items()))
        if cle not in self._simulations:
            self._simulations[cle] = self.saisies.simuler(parametres)
        return self._simulations[cle]

    # Les carrières que les contrôles se partagent.
    @cached_property
    def defaut(self):
        return self.simuler_requete()

    @cached_property
    def fonctionnaire(self):
        return self.simuler_requete(statut="fonctionnaire_etat", primes="0.2")

    @cached_property
    def artisan(self):
        return self.simuler_requete(statut="artisan")

    # Né en 1975, l'exemple du site jusqu'au 20 octobre 2026 : la garantie
    # complète sa pension, et c'est ce que ses contrôles éprouvent. L'exemple
    # du site, né en 2000, ne la reçoit pas au même revenu.
    @cached_property
    def smic(self):
        return self.simuler_requete(salaire="0.35", unite_revenu="moyen",
                                    naissance="1975-01-01", debut="20", liquidation="67")

    @cached_property
    def smic_en_couple(self):
        return self.simuler_requete(salaire="0.35", unite_revenu="moyen",
                                    naissance="1975-01-01", debut="20", liquidation="67",
                                    foyer="couple")

    @cached_property
    def deja_liquidee(self):
        """Une carrière liquidée en 2012, bien avant la bascule."""
        return self.simuler_requete(statut="agent_sncf_conduite", naissance="1960-01-01",
                                    liquidation="52", debut="20")

    @cached_property
    def haut_revenu(self):
        """Dix fois le salaire moyen : le plus haut revenu que le formulaire accepte."""
        return self.simuler_requete(salaire="10", unite_revenu="moyen",
                                    naissance="1990-01-01", debut="22", liquidation="64")

    @cached_property
    def cout(self):
        return self.contexte.cout()

    @cached_property
    def cout_compare(self):
        """Le même coût, sa trajectoire comparée à celle du COR."""
        return memoire.cout(self.base, comparaison=True)

    @cached_property
    def cout_convention_rapport(self):
        """Le même coût sous l'autre convention de recette de la proposition."""
        return memoire.cout(self.base, convention_recette=CONVENTION_RAPPORT)

    @cached_property
    def grille_cas_types(self):
        """Les treize carrières croisées avec sept générations, une fois,
        datées et simulées au portage, par la façade."""
        return grille_a_la_facade(self.sim)

    @cached_property
    def revalorisation_jusqu_en_2060(self):
        """Ce que la proposition sert d'une pension, caisse par caisse, sans le fonds."""
        return RevalorisationServie(self.sim, 2020, 2060)

    @cached_property
    def avantages(self):
        return self.contexte.avantages()

    @cached_property
    def inventaire(self):
        return self.contexte.inventaire_avantages()

    @cached_property
    def cumuls(self) -> dict[str, float]:
        """Ce que rend chaque règle que le site compare, calculé par le modèle :
        le coefficient de l'indexation du portage sous chacune."""
        return {libelle: du_portage(
            "indexation.coefficient", pages.ANNEE_VERSEMENT_COMPARE,
            pages.ANNEE_ARRIVEE_COMPAREE, parametres=replace(
                self.base, mode_indexation=ModeIndexation(mode),
                lissage_indexation=int(lissage)))
            for libelle, mode, lissage in pages.REGLES_COMPAREES}

    @property
    def solde(self):
        return self.cout.solde

    @property
    def observe(self):
        return self.solde.annee(self.solde.derniere_annee_observee)

    @property
    def horizon(self):
        return self.solde.annee(self.solde.derniere_annee)

    @property
    def projetees(self):
        return [ligne for ligne in self.solde.annees if ligne.projete]


@pytest.fixture(scope="module")
def modele() -> Modele:
    return Modele()


# -- les contrôles ------------------------------------------------------------
#
# Chacun porte le nom que le catalogue lui donne. Il reçoit le modèle et
# affirme ; un contrôle absent du registre fait échouer le test de forme.

CONTROLES: dict[str, object] = {}


def controle(*noms: str):
    def enregistrer(fonction):
        for nom in noms:
            assert nom not in CONTROLES, nom
            CONTROLES[nom] = fonction
        return fonction
    return enregistrer


def _proche(a: float, b: float, relatif: float = 1e-6) -> bool:
    return math.isclose(a, b, rel_tol=relatif, abs_tol=1e-9)


def _champs(classe) -> set[str]:
    return {champ.name for champ in fields(classe)}


# .. le compte, la conversion, la pension ....................................


@controle("compte_notionnel_en_euros")
def _(m: Modele):
    compte = m.defaut.notionnel_retroactif.compte
    assert compte.capital > 0
    assert _proche(compte.cotisations_versees,
                   sum(c.cotisation for c in compte.cotisations))
    assert compte.capital > compte.cotisations_versees > 0
    assert _proche(compte.rendement_cumule, compte.capital / compte.cotisations_versees)
    assert all(c.cotisation >= 0 for c in compte.cotisations)


@controle("inversion_niveau_unique")
def _(m: Modele):
    """La saisie par la pension donne le MÊME niveau à toutes les périodes.

    C'est la convention que la page annonce sous le champ, et elle n'a rien
    d'évident : une carrière à trois métiers pouvait très bien recevoir trois
    niveaux, puisque l'inversion n'en cherche qu'un et qu'il faut bien décider
    ce qu'on fait des autres. Le contrôle le lit sur la carrière que le modèle
    a effectivement construite, et non sur le texte : celle que le contexte du
    portage trouve en inversant la pension, la saisie n'ayant que lui.
    """
    carriere = dict(naissance="1955-06-01", debut="1975-01", liquidation="2017-06",
                    metier2_debut="1995-01", metier2_statut="artisan")
    comparaison = site().contexte.simuler(saisie_du_portage(
        {**carriere, "saisie_par": "pension", "pension": "1500"}))
    trouve = comparaison.niveau_inverse
    assert trouve is not None and trouve.atteinte
    # La carrière ne garde pas ses métiers — elle garde les ANNÉES qu'ils ont
    # produites —, et c'est donc sur elles que la convention se lit : la même
    # carrière décrite en revenus, chaque période portant le niveau trouvé,
    # doit produire exactement les mêmes années.
    niveau = repr(trouve.niveau)
    temoin = site().contexte.carriere(saisie_du_portage(
        {**carriere, "saisie_par": "revenu", "unite_revenu": "moyen",
         "salaire": niveau, "metier2_salaire": niveau}))
    obtenues = [ligne.revenu for ligne in comparaison.carriere.lignes]
    attendues = [ligne.revenu for ligne in temoin.lignes]
    assert obtenues == attendues, (
        "les périodes ne portent pas toutes le niveau trouvé"
    )


@controle("pension_egale_capital_sur_diviseur")
def _(m: Modele):
    retro = m.defaut.notionnel_retroactif
    assert _proche(retro.pension_annuelle * retro.conversion.diviseur,
                   retro.capital_notionnel)
    liberal = m.smic.notionnel_liberal
    garantie = liberal.garantie_vieillesse
    complement = garantie.complement if garantie.servie_a_la_liquidation else 0.0
    assert _proche(liberal.pension_annuelle + liberal.contribution_fonds,
                   liberal.capital_notionnel / liberal.conversion.diviseur + complement)
    assert retro.contribution_fonds == 0.0


@controle("pension_par_origine")
def _(m: Modele):
    """Chaque colonne du tableau « régime par régime » fait sa pension.

    Dans un compte, ce que chaque origine des cotisations y achète — sa part
    du capital sur le diviseur —, moins ce que le fonds des mauvaises années en
    retient dans la proposition, plus la garantie vieillesse quand elle est
    servie au départ ; au système 1, la pension de chaque régime en
    répartition, plus la majoration pour enfants et le minimum vieillesse que
    le moteur compte à côté des lignes. Le fonctionnaire y vérifie qu'un
    régime provisionné reste hors du compte comme hors du total.
    """
    for comparaison in (m.defaut, m.smic, m.fonctionnaire):
        for cle in ("notionnel_retroactif", "notionnel_retroactif_employeur",
                    "notionnel_liberal"):
            resultat = getattr(comparaison, cle)
            assert _proche(sum(resultat.compte.capital_par_regime.values()),
                           resultat.compte.capital)
            garantie = resultat.garantie_vieillesse
            complement = (garantie.complement if garantie is not None
                          and garantie.servie_a_la_liquidation else 0.0)
            assert _proche(resultat.compte.capital / resultat.conversion.diviseur
                           - resultat.contribution_fonds + complement,
                           resultat.pension_annuelle)
            assert not any(m.sim.catalogue[code].hors_repartition
                           for code in resultat.compte.capital_par_regime
                           if code in m.sim.catalogue)
        actuel = comparaison.actuel
        lignes = sum(p.montant for p in actuel.pensions_par_regime
                     if not m.sim.catalogue[p.regime].hors_repartition)
        a_cote = sum(a.montant for a in actuel.avantages_appliques
                     if a.code in ("majoration_enfants", "minimum_vieillesse"))
        assert _proche(lignes + a_cote, actuel.pension_annuelle)


@controle("diviseur_est_l_esperance_de_vie")
def _(m: Modele):
    conversion = m.defaut.notionnel_retroactif.conversion
    assert conversion.taux_anticipe == 0.0
    assert _proche(conversion.diviseur, conversion.esperance_residuelle)


@controle("cumul_sur_l_esperance_egale_le_capital")
def _(m: Modele):
    retro = m.defaut.notionnel_retroactif
    assert _proche(retro.pension_annuelle * retro.conversion.esperance_residuelle,
                   retro.capital_notionnel)


@controle("diviseur_par_generation")
def _(m: Modele):
    assert m.base.table_generation
    un = m.defaut.notionnel_retroactif.conversion
    autre = m.simuler_requete(naissance="1960-01-01",
                              liquidation="64").notionnel_retroactif.conversion
    assert "generation" in un.table
    assert un.age_liquidation == autre.age_liquidation
    assert not _proche(un.diviseur, autre.diviseur)


@controle("a_capital_egal_pension_egale")
def _(m: Modele):
    """Le diviseur ne dépend que de l'âge, de la date et de la population."""
    for comparaison in (m.defaut, m.fonctionnaire):
        resultat = comparaison.notionnel_retroactif
        carriere = comparaison.carriere
        conversion = resultat.conversion
        population = conversion.table.split("_generation_", 1)[1] \
            if "_generation_" in conversion.table else None
        diviseur = du_portage(
            "conversion.coefficient.diviseur", carriere.age_liquidation,
            carriere.annee_liquidation, carriere.sexe, carriere.mois_liquidation, population)
        assert _proche(diviseur, conversion.diviseur)
        assert _proche(resultat.pension_annuelle * diviseur, resultat.capital_notionnel)


@controle("indexation_masse_salariale_par_defaut")
def _(m: Modele):
    assert m.base.mode_indexation is ModeIndexation.MASSE_SALARIALE
    assert m.base.lissage_indexation == 1


@controle("premiere_ligne_indexation_par_defaut")
def _(m: Modele):
    saisie = module("saisie")
    assert (saisie.INDEXATIONS[0][0] == saisie.DEFAUTS["indexation"]
            == m.base.mode_indexation.value)


@controle("pension_actuelle_depend_du_statut")
def _(m: Modele):
    un, autre = m.defaut.actuel.pension_annuelle, m.fonctionnaire.actuel.pension_annuelle
    assert abs(un / autre - 1) > 0.01


@controle("interruption_ne_coute_que_ses_cotisations")
def _(m: Modele):
    """Trois ans sans travail : le compte y porte ce qu'un autre a cotisé, rien où personne ne
    paie, ce que verse la branche famille pour un parent au foyer ; les autres années ne
    bougent pas."""
    pleine = {c.annee: c for c in m.defaut.notionnel_retroactif.compte.cotisations}
    # Des années de la carrière : l'exemple du site a commencé en 2021.
    assert not any(pleine[annee].nulle for annee in (2035, 2036, 2037))
    for motif, payee in (("sans_activite", False), ("education_enfant", True)):
        hachee = m.simuler_requete(interruptions=f"2035:2037:{motif}").notionnel_retroactif
        trouee = {c.annee: c for c in hachee.compte.cotisations}
        assert set(trouee) == set(pleine)
        for annee, cotisation in trouee.items():
            if 2035 <= annee <= 2037:
                assert cotisation.cotisation == cotisation.verse_par_un_tiers
                assert (cotisation.cotisation > 0) is payee, motif
            else:
                assert _proche(cotisation.cotisation, pleine[annee].cotisation)
        assert _proche(hachee.pension_annuelle * hachee.conversion.diviseur,
                       hachee.capital_notionnel)


@controle("assiette_deplafonnee_apres_la_bascule")
def _(m: Modele):
    """Au plus haut revenu du formulaire, tout le revenu entre au compte.

    Ce contrôle a d'abord dit le contraire : il constatait le plafond de huit
    plafonds de la Sécurité sociale que le modèle posait par-dessus le régime
    fusionné, et tombait le jour où l'action 61 le lèverait. Elle est faite.

    La vérification porte sur la carrière la plus haute que le formulaire
    accepte — dix fois le salaire moyen —, parce que c'est la seule où la
    question se posait : en deçà de 9,2 fois le salaire moyen, aucun plafond
    n'a jamais mordu. AVANT, en revanche, les bornes des fiches rognent
    toujours, et elles le doivent : c'est ce que l'assuré a vraiment versé.
    L'Agirc-Arrco garde les siennes jusqu'à son entrée au compte, en 2030
    (décision 154). Seule la proposition les lève : les systèmes 2 et 3 gardent
    celles de chaque régime.
    """
    assert m.base.plafond_assiette_en_pass is None
    apres = [c for c in m.haut_revenu.notionnel_liberal.compte.cotisations
             if c.annee >= 2030 and not c.nulle]
    assert apres
    assert all(c.assiette_retenue >= c.revenu - 1.0 for c in apres)


@controle("cotisations_au_taux_du_regime")
def _(m: Modele):
    """Quatre ans après la bascule, la part salariale qui entre au compte est
    celle que chaque régime prélève : 6,90 et 0,40 % à la base (D. 242-4 du code
    de la sécurité sociale), 3,15 % à l'Agirc-Arrco pour un salarié sous le
    plafond ; 11,10 % du seul traitement (D. 61-1 du code des pensions), soit
    les quatre cinquièmes de la paie de cette fonctionnaire.
    """
    for comparaison, taux in ((m.defaut, 0.1045), (m.fonctionnaire, 0.8 * 0.1110)):
        (annee,) = [c for c in comparaison.notionnel_retroactif.compte.cotisations
                    if c.annee == 2030]
        assert _proche(annee.taux_effectif, taux)


# .. la bascule, le taux unique, le régime unique ...........................


@controle("taux_unique_une_fois_les_caisses_entrees")
def _(m: Modele):
    """Le taux est le même chaque année dès que toutes les caisses de l'assuré sont
    au compte : en 2026 pour un fonctionnaire, en 2030 pour un salarié du privé. Il
    valait pour tous à la bascule jusqu'au 31 décembre 2026 (décision 154)."""
    taux = m.base.taux_cotisation_liberal
    for comparaison, entree in ((m.fonctionnaire, 2026), (m.defaut, 2030)):
        cotisations = [c for c in comparaison.notionnel_liberal.compte.cotisations
                       if c.annee >= m.base.annee_bascule and not c.nulle]
        assert {c.annee for c in cotisations if _proche(c.taux_effectif, taux)} == {
            c.annee for c in cotisations if c.annee >= entree}
        assert comparaison.remuneration.entree == entree


@controle("cotisations_d_aujourd_hui_jusqu_a_l_entree")
def _(m: Modele):
    """Tant que sa complémentaire a des réserves, l'assuré garde ses cotisations
    (décision 154) : un salarié du privé jusqu'en 2029, sans la CEG ni la CET, et un
    artisan jusqu'à son départ, la complémentaire des indépendants n'entrant qu'après
    2070. La bascule menait tout le monde à 18 % en 2026."""
    remuneration = m.defaut.remuneration
    assert remuneration.entree == 2030
    for annee in remuneration.annees:
        verse = annee.proposition.retraite_totale / annee.droit_en_vigueur.retraite_totale
        assert (0.90 < verse < 1.0) if annee.annee < 2030 else verse < 0.90, annee.annee
    # Sous le plafond, 25,83 % : les 27,98 % d'aujourd'hui moins les 2,15 de la CEG,
    # que les pages écrivent par leurs constantes.
    fiche = remuneration.premiere.proposition
    assert _proche((fiche.retraite_salarie + fiche.retraite_employeur) / fiche.brut,
                   pages.TAUX_ACTUEL_TOTAL - pages.TAUX_CEG, 1e-4)
    artisan = m.artisan.remuneration
    assert artisan.entree is None
    assert all(_proche(annee.proposition.retraite_totale, annee.droit_en_vigueur.retraite_totale)
               for annee in artisan.annees)


@controle("regime_unique_apres_bascule")
def _(m: Modele):
    fusionne = m.sim.regime_fusionne
    assert fusionne.annee_bascule == m.base.annee_bascule
    assert fusionne.age_ouverture > 0
    assert fusionne.assiette == "deplafonnee"
    assert fusionne.taux_cotisation_retraite > 0
    assert fusionne.avantages_non_contributifs == ()


@controle("proposition_retroactive")
def _(m: Modele):
    """Une pension liquidée avant la bascule est recalculée, à la carrière comme au coût."""
    comparaison = m.deja_liquidee
    assert comparaison.carriere.annee_liquidation < m.base.annee_bascule
    assert not _proche(comparaison.notionnel_liberal.pension_annuelle,
                       comparaison.actuel.pension_annuelle, 1e-3)
    assert "notionnel_liberal" not in m.cout.confondus_avec_actuel()
    observees = [ligne for ligne in m.solde.annees if not ligne.projete]
    assert all(ligne.rapports["notionnel_liberal"] != 1.0 for ligne in observees)


@controle("baisse_du_stock_par_cinquiemes")
def _(m: Modele):
    """Par cinquièmes (décision 87) : la retraite de base de 2026 à 2030, celle de
    l'Agirc-Arrco de 2030, son entrée, à 2034 (décision 154). La dépense suit : plus
    de neuf dixièmes de celle du système actuel la première année, puis, d'année en
    année, plus près de ce qu'elle serait si toutes les caisses étaient au compte.
    Passé 2034, elle la dépasse encore de deux points : ce que servent les
    complémentaires qui ont encore des réserves."""
    servie = m.revalorisation_jusqu_en_2060
    for caisse, debut in ((None, 2026), ("agirc_arrco", 2030)):
        parts = [servie.coefficients_de_la_proposition(caisse, 2020, annee)[1]
                 / servie.coefficient(2026, annee) for annee in range(2026, 2037)]
        assert parts == pytest.approx(
            [min(1.0, max(0.0, (annee - debut + 1) / 5)) for annee in range(2026, 2037)])
    premiere = m.solde.annee(m.base.annee_bascule)
    assert premiere.depense("notionnel_liberal") / premiere.depense("actuel") > 0.9
    restes = {annee: ligne.rapports["notionnel_liberal"] - ligne.rapport_au_compte
              for annee, ligne in ((a, m.cout.avenir.annee(a)) for a in range(2026, 2051))}
    assert all(restes[annee] > restes[annee + 1] for annee in range(2026, 2034))
    assert restes[2026] > 0.2
    assert all(0.015 < restes[annee] < 0.025 for annee in range(2034, 2051))


@controle("pension_recalculee_suit_les_salaires")
def _(m: Modele):
    """Une fois sa caisse entrée au compte, une pension en cours suit la masse
    salariale, sans limite de durée (décision 153) : entre 2034 et 2060, elle
    gagne sur les prix ce que gagne le compte."""
    servie = m.revalorisation_jusqu_en_2060
    pour_un_euro = servie.coefficient(2034, 2060)
    assert pour_un_euro > 1.0
    for caisse in (None, "agirc_arrco"):
        verse = {annee: sum(servie.coefficients_de_la_proposition(caisse, 2020, annee)[:2])
                 for annee in (2034, 2060)}
        assert verse[2060] / verse[2034] == pytest.approx(pour_un_euro, rel=1e-12)


@controle("fonds_retient_un_centieme")
def _(m: Modele):
    """Le fonds des mauvaises années retient 1 % de la pension que le compte sert
    (décisions 107 et 138), dans la proposition seule, et la garantie complète ce
    qui reste."""
    for comparaison in (m.defaut, m.smic):
        liberal = comparaison.notionnel_liberal
        servie = liberal.capital_notionnel / liberal.conversion.diviseur
        assert _proche(liberal.contribution_fonds, 0.01 * servie)
        assert _proche(liberal.garantie_vieillesse.pension_contributive, 0.99 * servie)
        assert comparaison.notionnel_retroactif_employeur.contribution_fonds == 0.0


@controle("masse_salariale_en_recul_baisse_les_pensions")
def _(m: Modele):
    """En 2020 la masse salariale a reculé de 4 % : une pension qui la suit y perd
    des euros. Le fonds des mauvaises années, ouvert cinq ans plus tôt, l'aurait
    tenue (décision 147)."""
    simulateur = site().contexte.simulateur()
    en_euros = simulateur.macro.coefficient_prix(2019, 2020)
    servie = module("revalorisation").RevalorisationServie(
        simulateur, m.base.annee_debut_repartition, 2021)
    assert 0.95 < servie.coefficient(2019, 2020) * en_euros < 0.97
    ouverte = RevalorisationServie(Simulateur(replace(m.base, annee_bascule=2015)), 2010, 2021)
    tenue = ouverte.coefficient_soutenu(2015, 2020) / ouverte.coefficient_soutenu(2015, 2019)
    assert _proche(tenue * en_euros, 1.0)


@controle("complementaires_absentes_ou_trop_lourdes")
def _(m: Modele):
    """Aucune des treize carrières ne cotise à la caisse des avocats ni à celle des
    navigants, qui encaissent à elles deux moins d'un vingtième de point de PIB ;
    celles des contractuels publics font peser l'Ircantec plus de deux fois ce que le
    COR lui compte, dans les pensions de la génération qui part vers 2026."""
    regimes = {pension.regime for comparaison in m.grille_cas_types.resultats.values()
               for pension in comparaison.actuel.pensions_par_regime}
    assert "ircantec" in regimes
    assert not [regime for regime in regimes if regime.startswith(("cnbf", "crpn"))]
    comptes = _comptes(m.base.racine_donnees)
    assert 0.0 < sum(comptes[caisse, "ressources"][2026] for caisse in ("cnbf", "crpnpac")) < 0.0005
    masses = {"ircantec": 0.0, "toutes": 0.0}
    for code, poids in m.cout.poids.items():
        actuel = m.grille_cas_types.resultats[code.split("~")[0], 1960].actuel
        masses["toutes"] += poids * actuel.pension_annuelle
        masses["ircantec"] += poids * sum(
            pension.montant for pension in actuel.pensions_par_regime if pension.regime == "ircantec")
    part = comptes["ircantec", "depenses"][2026] / m.contexte.comptes().depense(2026)
    assert 2.0 < masses["ircantec"] / masses["toutes"] / part < 3.0


@controle("comptes_theoriques_hors_programme")
def _(m: Modele):
    """Les systèmes 2 et 3 sont le compte pur : ils recalculent toute carrière
    comme s'il avait toujours existé, celles d'avant la bascule comprises, et
    rien du programme n'y entre — ni garantie, ni rente capitalisée. « Il ne
    faut jamais les mélanger » (le propriétaire, 31 décembre 2026)."""
    for ancienne in (m.deja_liquidee.notionnel_retroactif,
                     m.deja_liquidee.notionnel_retroactif_employeur):
        assert not _proche(ancienne.pension_annuelle,
                           m.deja_liquidee.actuel.pension_annuelle, 1e-3)
    for theorique in (m.smic.notionnel_retroactif, m.smic.notionnel_retroactif_employeur):
        assert theorique.garantie_vieillesse is None
        assert theorique.capitalisation is None
    assert m.smic.notionnel_liberal.garantie_vieillesse.complement > 0
    assert m.smic.notionnel_liberal.capitalisation is not None


@controle("proposition_le_plus_souvent_sous_la_promesse")
def _(m: Modele):
    """La réponse de l'accueil à « Ma retraite va-t-elle baisser ? ».

    Elle dit : le plus souvent, plus basse que ce que le système actuel
    promet. La grille des cas types en décide — treize carrières, sept
    générations, l'écart du système 4 au système 1 que la page des carrières
    types affiche, rente capitalisée comprise. Le jour où la proposition sert
    davantage dans la moitié des cases, la réponse est à réécrire, et ce
    contrôle le dit.
    """
    ecarts = [comparaison.variation_totale("notionnel_liberal")
              for comparaison in m.grille_cas_types.resultats.values()]
    assert ecarts
    assert sum(ecart < 0.0 for ecart in ecarts) > len(ecarts) / 2


@controle("ordre_de_grandeur_de_la_baisse")
def _(m: Modele):
    """De combien la retraite baisse, que l'accueil écrit à deux endroits.

    Trois médianes de la grille, recalculées ici case par case sans passer par
    ``ecarts_medians`` : la carrière à venir sans rien ajouter, la même les
    cinq points volontaires placés, et la pension d'AUJOURD'HUI d'un retraité,
    garantie vieillesse comprise. L'accueil ne les calcule pas, il les lit dans
    le bilan figé, dont le portage simule la grille (action 161, étape 5) : ce
    contrôle exige que la table porte celles du moteur Python, au bit près, que
    ce soient des baisses, et que les points volontaires la réduisent. Le jour
    où l'une d'elles change de signe, la réponse est à réécrire.
    """
    a_venir: list[float] = []
    volontaire: list[float] = []
    deja: list[float] = []
    for comparaison in m.grille_cas_types.resultats.values():
        aujourd_hui = comparaison.aujourd_hui
        if aujourd_hui is None:
            reference = comparaison.actuel.pension_annuelle
            liberal = comparaison.notionnel_liberal
            a_venir.append((liberal.pension_totale
                            - liberal.rente_capitalisation_volontaire) / reference - 1.0)
            volontaire.append(liberal.pension_totale / reference - 1.0)
        else:
            servie = (aujourd_hui.pension_totale("notionnel_liberal")
                      - aujourd_hui.rente_capitalisee_volontaire)
            deja.append(servie / aujourd_hui.pension("actuel") - 1.0)

    def mediane(valeurs: list[float]) -> float:
        return sorted(valeurs)[len(valeurs) // 2]

    fige = m.contexte.bilan().ecarts
    assert fige is not None, "le bilan figé ne porte pas les écarts médians"
    assert (fige.cases_a_venir, fige.cases_deja_liquidees) == (len(a_venir), len(deja))
    for nom, attendu in (("a_venir", mediane(a_venir)),
                         ("a_venir_volontaire", mediane(volontaire)),
                         ("deja_liquidees", mediane(deja))):
        assert getattr(fige, nom) == attendu, (nom, getattr(fige, nom), attendu)
    assert fige.a_venir < fige.a_venir_volontaire < 0.0
    assert fige.deja_liquidees < 0.0
    # L'ordre de grandeur annoncé en tête ne suppose pas l'épargne volontaire :
    # ses bornes sont les fractions des deux écarts qu'on touche sans rien
    # ajouter, et chacun a la sienne dans la phrase.
    ordre = pages._ordre_de_grandeur(site().contexte.bilan().ecarts)
    for ecart in (fige.a_venir, fige.deja_liquidees):
        assert pages._fraction_en_mots(-ecart) in ordre


@controle("les_cases_se_lisent_contre_la_promesse")
def _(m: Modele):
    """La clé de Carrières types : chaque case se lit contre une promesse.

    Celle du système actuel à la même carrière : la pension que la règle du
    scénario 1 calcule, rapportée telle quelle, sans coefficient d'équilibre
    — ni sur elle, ni sur la pension du système comparé. Quand la proposition
    reporte le départ à son âge légal, les deux pensions ne sont pas servies la
    même année : chacune est ramenée en euros constants depuis la sienne.
    """
    for comparaison in m.grille_cas_types.resultats.values():
        promesse = comparaison.en_euros_constants(comparaison.actuel.pension_annuelle)
        for scenario in pages.SCENARIOS_MONTRES[1:]:
            servie = comparaison.en_euros_constants(
                comparaison.pension_totale(scenario), scenario)
            assert _proche(comparaison.variation_totale(scenario),
                           servie / promesse - 1.0)
    ligne = m.horizon
    for scenario in pages.SCENARIOS_MONTRES:
        assert _proche(ligne.coefficient(scenario) * ligne.depense(scenario),
                       ligne.ressources_de(scenario))
    assert not _proche(ligne.coefficient("actuel"), 1.0, 1e-3)


@controle("generations_anciennes_cotisaient_moins")
def _(m: Modele):
    """La note du système 2 : qui perd le plus, et pourquoi.

    Les générations les plus anciennes perdent le plus parce qu'elles ont cotisé
    moins, pour une pension à peu près aussi élevée au regard du salaire.
    L'indice du compte n'y est pour rien : il a couru plus vite que les prix.
    """
    par_generation: dict[int, list[float]] = {}
    for comparaison in m.grille_cas_types.resultats.values():
        par_generation.setdefault(comparaison.carriere.annee_naissance, []).append(
            comparaison.variation("notionnel_retroactif"))
    medianes = {annee: median(ecarts) for annee, ecarts in par_generation.items()}
    assert sorted(medianes, key=medianes.get)[:2] == sorted(medianes)[:2], medianes

    def taux_moyen(comparaison) -> float:
        lignes = [ligne for ligne in comparaison.notionnel_retroactif.compte.cotisations
                  if ligne.revenu > 0]
        return sum(ligne.cotisation / ligne.revenu for ligne in lignes) / len(lignes)

    ancienne, recente = _salarie_moyen(m, 1940, 62), _salarie_moyen(m, 1970, 64)
    assert taux_moyen(ancienne) < 0.72 * taux_moyen(recente)
    assert ancienne.taux_remplacement_actuel > 0.95 * recente.taux_remplacement_actuel
    for arrivee in (1950, 1960, 1980, 2002):
        indice, prix = (
            du_portage("indexation.coefficient", 1941, arrivee,
                       parametres=replace(m.base, mode_indexation=mode))
            for mode in (ModeIndexation.MASSE_SALARIALE, ModeIndexation.PRIX))
        assert indice > prix, arrivee


@controle("le_compte_ne_recoit_que_ses_cotisations")
def _(m: Modele):
    """Ni partage de ce que laissent les morts, ni autre apport : le capital d'un
    compte est la somme de ses cotisations, chacune portée à l'année du départ."""
    for cle in ("notionnel_retroactif", "notionnel_retroactif_employeur"):
        compte = getattr(m.defaut, cle).compte
        portees = (c.cotisation * du_portage("indexation.coefficient", c.annee,
                                             compte.annee_liquidation)
                   for c in compte.cotisations)
        assert _proche(compte.capital, sum(portees)), cle


@controle("meme_carriere_meme_depart")
def _(m: Modele):
    """Les trois systèmes lisent une seule carrière, arrêtée au même départ :
    aucun ne suppose qu'on travaille plus ou qu'on parte plus tard."""
    for simulation in (m.defaut, m.fonctionnaire, m.artisan):
        revenus = [(l.annee, l.revenu) for l in simulation.carriere.lignes if l.revenu]
        seule, deux = (getattr(simulation, cle).compte for cle in (
            "notionnel_retroactif", "notionnel_retroactif_employeur"))
        assert seule.annee_liquidation == deux.annee_liquidation
        for compte in (seule, deux):
            assert [(c.annee, c.revenu) for c in compte.cotisations if c.revenu] == revenus


@controle("quatre_systemes_meme_carriere")
def _(m: Modele):
    assert len(pages.SCENARIOS_MONTRES) == 4 and pages.SCENARIOS_MONTRES[0] == "actuel"
    comparaison = m.defaut
    for scenario in pages.SCENARIOS_MONTRES:
        assert getattr(comparaison, scenario).pension_annuelle > 0
    assert comparaison.variation("notionnel_retroactif") == (
        comparaison.notionnel_retroactif.pension_annuelle
        / comparaison.actuel.pension_annuelle - 1.0)


# .. la garantie vieillesse ...................................................


@controle("garantie_individualisee")
def _(m: Modele):
    assert module("regimes").MinimumVieillesse.AGE_OUVERTURE == 65
    seul = m.smic.notionnel_liberal.garantie_vieillesse
    couple = m.smic_en_couple.notionnel_liberal.garantie_vieillesse
    coefficient = seul.coefficient_prix
    assert _proche(seul.base_annuelle, m.base.garantie_vieillesse_mensuelle * 12 * coefficient)
    assert _proche(seul.isolement_annuel,
                   m.base.allocation_isolement_mensuelle * 12 * coefficient)
    assert _proche(seul.plancher_annuel, seul.base_annuelle + seul.isolement_annuel)
    assert couple.isolement_annuel == 0.0
    assert _proche(couple.plancher_annuel, couple.base_annuelle)
    assert not any("conjoint" in nom for nom in _champs(Parametres))


@controle("garantie_comptee_a_part")
def _(m: Modele):
    liberal = m.smic.notionnel_liberal
    garantie = liberal.garantie_vieillesse
    assert garantie.servie_a_la_liquidation and garantie.complement > 0
    assert _proche(liberal.pension_annuelle - garantie.complement + liberal.contribution_fonds,
                   liberal.capital_notionnel / liberal.conversion.diviseur)
    assert m.cout.cumul(COMPOSANTE_GARANTIE) > 0
    assert "garantie_vieillesse" in m.horizon.postes_depenses("notionnel_liberal")


@controle("planchers_encadrent_le_cout")
def _(m: Modele):
    """Le coût retenu est ENTRE les deux planchers, et non sur le plus haut.

    La garantie vaut 800 € par personne, plus 250 € à qui vit seul : servir le
    majoré à toute la population était une borne haute, pas un chiffrage. Le
    calage mélange désormais les deux dans la proportion que le recensement
    mesure, sexe par sexe, et ce contrôle tient l'encadrement sur la grandeur
    qui compte — le coût de l'année de l'enquête, celui que la trajectoire
    porte.
    """
    millesime = m.sim.distribution.millesime
    ligne = m.cout.annee(millesime)
    assert ligne is not None and ligne.garantie is not None
    garantie = ligne.garantie
    # Les femmes vivent seules bien plus souvent : sans cet écart, peser par
    # sexe ne servirait à rien.
    seule = {
        sexe: 1.0 - m.sim.vie_en_couple.part_moyenne(
            sexe,
            # La courbe de survie de la garantie de population, que le coût
            # tire du simulateur du contexte, en Python (note de décision 0007).
            list(m.contexte.simulateur().mortalite.courbe_survie(
                65, m.base.annee_bascule, sexe, True, None)),
        )
        for sexe in ("F", "H")
    }
    assert seule["F"] > seule["H"]
    vers_enquete = m.sim.macro.coefficient_prix(
        m.base.annee_euros_garantie_vieillesse, millesime)
    vers_constants = m.sim.macro.coefficient_prix(
        millesime, m.base.annee_euros_constants)
    base = m.base.garantie_vieillesse_mensuelle * vers_enquete
    majore = base + m.base.allocation_isolement_mensuelle * vers_enquete
    bornes = [
        cout_garantie(m.sim.distribution, garantie.effectif, plancher,
                      garantie.facteur,
                      part_retrait_entier=m.base.part_retrait_entier_garantie,
                      taux_retrait=m.base.taux_retrait_garantie).cout_annuel_meur
        * vers_constants * m.base.taux_recours_garantie
        for plancher in (base, majore)
    ]
    assert bornes[0] < garantie.cout_constants < bornes[1]


@controle("deplacement_uniforme_borne_basse")
def _(m: Modele):
    """Le rapport est lu sur l'enquête, il vaut moins de un, et le modèle l'applique.

    La phrase affirme trois choses. Que le rapport est MESURÉ : il sort des
    caractéristiques des retraités par sexe, pas d'une hypothèse. Qu'il est
    inférieur à un : les pensions des femmes tombent plus. Et que le modèle
    l'applique : c'est ce que le calage de la trajectoire porte, et non un
    calcul de côté. Le reste se vérifie sous contrainte de masse — la moyenne
    d'ensemble reste déplacée du facteur que la grille donne, et seul le
    partage entre les deux sexes change.
    """
    mesure = m.sim.caracteristiques.rapport_deplacement()
    assert 0.5 < mesure < 1.0
    # Et c'est bien lui que la trajectoire applique.
    assert m.base.rapport_deplacement_sexe is None
    racine = m.base.racine_donnees
    millesime = m.sim.distribution.millesime
    colonnes = {
        sexe: DistributionPensions(racine, sexe=sexe, millesime=millesime)
        for sexe in ("F", "H")
    }
    poids = part_femmes(racine, millesime)
    ligne = m.cout.annee(millesime)
    assert ligne is not None and ligne.garantie is not None
    vers = m.sim.macro.coefficient_prix(
        m.base.annee_euros_garantie_vieillesse, millesime)
    plancher = (m.base.garantie_vieillesse_mensuelle
                + m.base.allocation_isolement_mensuelle) * vers
    effectif = m.sim.effectifs.effectif("tous_regimes", millesime)
    couts = [
        cout_garantie_par_sexe(colonnes["F"], colonnes["H"], poids, effectif,
                               plancher, ligne.garantie.facteur, rapport,
                               part_retrait_entier=m.base.part_retrait_entier_garantie,
                               taux_retrait=m.base.taux_retrait_garantie).cout_annuel_meur
        for rapport in (1.0, 0.95, 0.90, 0.85, 0.80)
    ]
    # Jamais moins : c'est une borne basse.
    assert couts == sorted(couts)
    assert couts[-1] > couts[0]
    # Et seconde : moins d'un dixième au bout de la fourchette.
    assert couts[-1] / couts[0] < 1.10


@controle("garantie_hors_masse_contributive")
def _(m: Modele):
    """La dépense du scénario 6 ne porte pas sa garantie, qui s'y AJOUTE.

    Financée par l'impôt, la garantie a quitté la masse contributive le
    19 septembre 2026. La preuve tient en une égalité : sur le passé observé,
    le scénario 6 et le scénario 4 prélèvent les mêmes taux et ne diffèrent
    que par elle — et par la réversion, que le scénario 6 sert entière avant
    la bascule (décision 16 du programme) : si leurs masses sont égales au
    centime, celle-ci retirée, c'est que la garantie n'est dans ni l'une ni
    l'autre. Et elle n'est pas nulle pour autant.
    """
    passe = m.cout.annee(m.cout.derniere_annee)
    gardee = (passe.pensions * passe.part_derives * passe.part_reversion_gardee
              * passe.coefficient_constants)
    assert gardee > 0.0
    assert passe.cout_constants("notionnel_liberal") == pytest.approx(
        passe.cout_constants("notionnel_retroactif_employeur") + gardee)
    assert passe.cout_constants(COMPOSANTE_GARANTIE) > 0.0
    # À l'horizon, le taux unique les sépare — dans l'autre sens : le
    # scénario 6 coûte MOINS, sa garantie restant par-dessus le marché.
    horizon = m.cout.avenir.annee(m.cout.avenir.derniere_annee)
    assert (horizon.cout_constants("notionnel_liberal")
            < horizon.cout_constants("notionnel_retroactif_employeur"))
    assert horizon.cout_constants(COMPOSANTE_GARANTIE) > 0.0
    # Et le bilan dit la même chose de l'autre côté : la composante n'entre
    # pas dans la dépense du système, elle est portée pour mémoire.
    postes = m.horizon.postes_depenses("notionnel_liberal")
    assert postes["garantie_vieillesse"] > 0.0
    assert (postes["droits_directs"] + postes["droits_derives"]
            == pytest.approx(m.horizon.depense("notionnel_liberal")))


@controle("garantie_remplace_les_minima")
def _(m: Modele):
    assert m.sim.regime_fusionne.avantages_non_contributifs == ()
    assert m.smic.actuel.minimum_applique
    assert m.smic.notionnel_liberal.garantie_vieillesse.complement > 0
    neutralisations = _champs(type(m.base.neutralisations))
    assert {"minimum_contributif", "minimum_garanti", "minimum_vieillesse_aspa",
            "pension_majoree_reference"} <= neutralisations


@controle("garantie_compte_la_rente_volontaire")
def _(m: Modele):
    liberal = m.smic.notionnel_liberal
    garantie = liberal.garantie_vieillesse
    assert liberal.capitalisation.rente_volontaire > 0
    assert _proche(garantie.rente_capitalisee, liberal.capitalisation.rente_annuelle)
    assert _proche(garantie.ressources,
                   garantie.pension_contributive + garantie.rente_capitalisee)


@controle("garantie_est_une_avance_reprise")
def _(m: Modele):
    avenir = m.cout.avenir
    assert avenir.cumul_reprises() > 0
    ligne = avenir.annee(avenir.derniere_annee)
    garantie = ligne.garantie
    assert garantie.avances_liberees_constants > 0
    # Ce qui est rendu au décès, plus ce que le logement des couples rend des
    # avances libérées ``report_annees`` plus tôt, intérêts courus.
    anterieure = avenir.annee(avenir.derniere_annee - garantie.report_annees).garantie
    assert _proche(ligne.reprises_constants(),
                   garantie.part_reprise_immediate * garantie.avances_liberees_constants
                   + (garantie.part_reprise - garantie.part_reprise_immediate)
                   * garantie.facteur_report * anterieure.avances_liberees_constants)
    # Aucun seuil d'actif net : l'ASPA en a un, la garantie n'en a pas.
    assert not any("seuil" in nom for nom in _champs(Parametres))


@controle("avances_par_succession")
def _(m: Modele):
    """Le conjoint survivant porte souvent la sienne : la succession en affronte plus d'une.

    Et le sens compte : une avance plus grosse est MOINS bien couverte par un
    patrimoine de ménage, non mieux. La part de reprise doit donc baisser
    quand le nombre d'avances par succession monte.
    """
    garantie = m.cout.avenir.annee(m.cout.avenir.derniere_annee).garantie
    assert 1.0 < garantie.avances_par_succession < 2.0
    assert 0 < garantie.part_reprise < 1


@controle("trois_regles_de_la_reprise")
def _(m: Modele):
    """Le logement attend le survivant, les donations reviennent, l'assurance-vie
    n'est reprise que sur la fenêtre : les trois règles jouent, chacune dans
    son sens, sur la couverture que la trajectoire retient."""
    from retraite_notionnelle.cout import _recouvrement
    garantie = m.cout.avenir.annee(m.cout.avenir.derniere_annee).garantie
    base = m.base
    assert base.reprise_report_logement and base.reprise_donations
    assert base.reprise_assurance_vie
    assert 0 < garantie.deces_en_couple < 1
    assert garantie.report_annees == int(garantie.duree_veuvage + 0.5) > 0
    assert garantie.facteur_report > 1
    assert 0 < garantie.part_reprise_immediate < garantie.part_reprise
    grille = m.sim.patrimoine.distribution("retraites").grille
    creance = 150_000.0

    def rendu(**reglage):
        parametres = replace(base, **reglage)
        immediat, differe = _recouvrement(
            creance, grille, parametres, garantie.deces_en_couple,
            garantie.facteur_report, parametres.part_donateurs_retraites,
            parametres.donation_moyenne_retraites)
        return immediat, differe
    immediat, differe = rendu()
    # Le report fait attendre une part : moins tout de suite, quelque chose après.
    sans_report = rendu(reprise_report_logement=False)
    assert immediat < sans_report[0] and differe > 0 == sans_report[1]
    # Les donations réintégrées rendent plus ; l'assurance-vie sans la règle, moins.
    assert rendu(reprise_donations=False)[0] < immediat
    assert rendu(reprise_assurance_vie=False)[0] < immediat


@controle("garantie_brute_et_nette")
def _(m: Modele):
    ligne = m.cout.avenir.annee(m.cout.avenir.derniere_annee)
    assert ligne.reprises_constants() > 0
    assert _proche(ligne.garantie_nette_constants(),
                   ligne.cout_constants(COMPOSANTE_GARANTIE) - ligne.reprises_constants())


@controle("part_de_reprise_lue_sur_le_patrimoine")
def _(m: Modele):
    """La part couverte est LUE sur le patrimoine des retraités.

    Elle était un réglage à un demi jusqu'au 20 septembre 2026 ; elle se
    calcule depuis sur la distribution de patrimoine. Un paramètre du modèle la
    remplace encore quand il est donné ; aucune page ne l'offre plus.
    """
    assert m.base.part_reprise_garantie is None
    part = m.cout.avenir.annee(m.cout.avenir.derniere_annee).garantie.part_reprise
    assert 0 < part < 1


@controle("garantie_servie_d_office")
def _(m: Modele):
    """La garantie compte tous ses ayants droit (décision 20 du programme) ;
    l'ASPA, qui se demande, garde le non-recours que la DREES mesure."""
    assert {"taux_recours_garantie", "taux_recours_aspa"} <= set(_champs(Parametres))
    assert m.base.taux_recours_garantie == 1.0
    assert m.base.taux_recours_aspa == 0.5
    garantie = m.cout.avenir.annee(m.cout.avenir.derniere_annee).garantie
    assert garantie.taux_recours == 1.0
    assert _proche(garantie.beneficiaires, garantie.ayants_droit)


@controle("garantie_degressive_au_dela_du_pivot")
def _(m: Modele):
    """Sous la moitié du plancher, une pension de plus ne change pas le total ;
    au-delà, chaque euro en laisse la moitié, jusqu'à la sortie."""
    from retraite_notionnelle.garantie import complement_garantie

    forme = (m.base.part_retrait_entier_garantie, m.base.taux_retrait_garantie)
    assert forme == (0.5, 0.5)
    for plancher in (800.0, 1050.0):
        total = lambda pension: pension + complement_garantie(plancher, pension, *forme)
        # Jusqu'au pivot, le plancher et rien de plus ; au-delà, la moitié.
        assert _proche(total(0.0), plancher) and _proche(total(0.5 * plancher), plancher)
        assert _proche(total(0.3 * plancher), plancher)
        assert _proche(total(plancher) - total(0.5 * plancher), 0.25 * plancher)
        assert _proche(total(1.5 * plancher), 1.5 * plancher)
        assert complement_garantie(plancher, 1.5 * plancher, *forme) == 0.0
    # Et le smicard à carrière complète le voit : il passe le plancher.
    garantie = m.smic.notionnel_liberal.garantie_vieillesse
    assert garantie.ressources > 0.5 * garantie.plancher_annuel
    if garantie.servie_a_la_liquidation:
        assert m.smic.notionnel_liberal.pension_totale > garantie.plancher_annuel


@controle("garantie_sert_au_dessus_du_plancher")
def _(m: Modele):
    """La garantie coûte sur les pensions sous sa SORTIE, et non plus sous le
    seul plancher.

    Le 9 novembre 2026, le programme la rend dégressive (décisions 100 à
    102) : la pension lui est retirée en entier jusqu'à la moitié du plancher,
    de moitié au-delà, et elle sert jusqu'à une fois et demie le plancher. La
    page le dit, et ses tableaux appliquent ce barème.
    """
    forme = dict(part_retrait_entier=m.base.part_retrait_entier_garantie,
                 taux_retrait=m.base.taux_retrait_garantie)
    assert forme == dict(part_retrait_entier=0.5, taux_retrait=0.5)
    distribution = m.contexte.distribution()
    effectif = m.sim.effectifs.effectif("tous_regimes", distribution.millesime)
    vers_enquete = m.sim.macro.coefficient_prix(
        m.base.annee_euros_garantie_vieillesse, distribution.millesime)
    plancher = m.base.garantie_vieillesse_mensuelle * vers_enquete
    chiffres = [cout_garantie(distribution, effectif, plancher * part, **forme)
                for part in (0.25, 0.5, 1.0)]
    couts = [c.cout_annuel_meur for c in chiffres]
    parts = [c.part_beneficiaires for c in chiffres]
    assert couts == sorted(couts) and couts[0] < couts[-1]
    assert parts == sorted(parts) and 0 < parts[-1] < 1
    # Les bénéficiaires sont ceux de la distribution sous la SORTIE, une fois
    # et demie le plancher, et non plus sous le plancher : la garantie regarde
    # au-dessus de lui.
    assert _proche(parts[-1], distribution.part_sous(1.5 * plancher), 1e-3)
    assert parts[-1] > distribution.part_sous(plancher) + 0.05
    # Et c'est ce barème que la trajectoire du modèle applique.
    ligne = m.cout.annee(distribution.millesime)
    differentielle = cout_garantie(
        distribution, ligne.garantie.effectif, plancher, ligne.garantie.facteur)
    assert ligne.garantie.ayants_droit > differentielle.beneficiaires


@controle("facteur_de_deplacement_inferieur_a_un")
def _(m: Modele):
    millesime = m.contexte.distribution().millesime
    ligne = m.cout.annee(millesime)
    assert ligne.garantie is not None
    assert 0 < ligne.garantie.facteur < 1


@controle("distribution_brute_de_droit_direct")
def _(m: Modele):
    assert "brutes de droit direct" in (DistributionPensions.__doc__ or "")


# .. le pilier capitalisé ......................................................


@controle("pilier_capitalise_en_plus")
def _(m: Modele):
    assert m.base.capitalisation_obligatoire
    liberal = m.defaut.notionnel_liberal
    assert liberal.capitalisation is not None and liberal.capitalisation.capital > 0
    assert _proche(liberal.pension_totale,
                   liberal.pension_annuelle + liberal.rente_capitalisation_obligatoire)
    # Une année qui place cotise aussi 18 % à la répartition, et elle seule : les
    # 5 % viennent avec le taux unique (décision 156).
    placees = {a.annee for a in liberal.capitalisation.annees if a.versement_brut > 0}
    au_taux_unique = {c.annee for c in liberal.compte.cotisations
                      if c.annee >= m.base.annee_bascule and not c.nulle
                      and _proche(c.taux_effectif, m.base.taux_cotisation_liberal)}
    assert placees == au_taux_unique and min(placees) == 2030


@controle("l_allocation_ne_vaut_que_sous_une_prime_de_terme")
def _(m: Modele):
    """Sous le réglage par défaut, adossement et roulement rendent le même euro.

    C'est ce que la page affirme, et c'est ce qui justifie le menu : la valeur
    de l'allocation est nulle tant que les forwards sont pris pour les taux
    futurs, et elle apparaît dès qu'une prime de terme est retirée. Le pilier
    d'un salarié né en 2004, parti à 64 ans en 2068, qui verse sur 30 000 € par
    an depuis la bascule, bâti par le portage : adossé, comme le moteur le
    place, ou placé à un an et renouvelé jusqu'au départ, une allocation
    décrite en données (``capitalisation.construire``, ``pont.mjs``).
    """
    assiettes = {annee: 30_000.0 for annee in range(m.base.annee_bascule, 2068)}
    roulement = {horizon: [[1, 1.0]] for horizon in range(1, 2068 - m.base.annee_bascule + 1)}

    def capital(parametres, repartitions=None) -> float:
        return du_portage("capitalisation.construire", assiettes, 2004, 64.0, 2068,
                          repartitions, parametres=parametres)["capital"]

    assert m.base.prime_terme_trente_ans == 0.0, "le site publie sous les forwards"
    defaut = sous_le_reglage("sous_regime_taux", "forwards", m.base)
    assert defaut == m.base
    assert _proche(capital(defaut), capital(defaut, roulement), relatif=1e-9)

    avec_prime = sous_le_reglage("sous_regime_taux", "prime", m.base)
    assert avec_prime.prime_terme_trente_ans > 0
    assert capital(avec_prime) > capital(avec_prime, roulement)


@controle("cinq_points_volontaires_separes")
def _(m: Modele):
    assert m.base.taux_capitalisation_obligatoire == 0.05
    assert m.base.taux_capitalisation_volontaire_applique == 0.05
    assert _proche(module("config").taux_capitalisation_applique(
        pont.parametres_en_donnees(m.base)), 0.10)
    pilier = m.defaut.notionnel_liberal.capitalisation
    assert _proche(pilier.taux_cotisation, 0.10)
    assert pilier.rente_volontaire > 0
    assert _proche(pilier.rente_obligatoire + pilier.rente_volontaire, pilier.rente_annuelle)


@controle("rente_volontaire_proportionnelle")
def _(m: Modele):
    pilier = m.defaut.notionnel_liberal.capitalisation
    assert _proche(pilier.rente_volontaire / pilier.rente_annuelle,
                   pilier.taux_cotisation_volontaire / pilier.taux_cotisation)


@controle("effort_inchange")
def _(m: Modele):
    propose = module("config").taux_retraite_propose(pont.parametres_en_donnees(m.base))
    assert round(propose * 100) == round(pages.TAUX_ACTUEL_TOTAL * 100)
    assert _proche(propose,
                   m.base.taux_cotisation_liberal + 0.10)


@controle("capital_capitalise_transmissible")
def _(m: Modele):
    pilier = m.defaut.notionnel_liberal.capitalisation
    assert pilier.capital > 0
    assert 0 < pilier.probabilite_deces_avant_liquidation < 1
    assert 0 < pilier.esperance_capital_transmis < pilier.capital
    # Le compte notionnel, lui, n'a rien à transmettre : aucun champ ne le dit.
    assert not any("transmis" in nom for nom in _champs(type(m.defaut.notionnel_retroactif.compte)))


@controle("pilier_sort_en_rente")
def _(m: Modele):
    pilier = m.defaut.notionnel_liberal.capitalisation
    # À la liquidation DE LA PROPOSITION, que son âge légal peut reporter.
    assert pilier.annee_liquidation == (
        m.defaut.carriere_de("notionnel_liberal").annee_liquidation)
    attendue = (pilier.capital / pilier.conversion.diviseur
                * pilier.facteur_encours_rente * (1 - pilier.frais_arrerages))
    assert _proche(pilier.rente_annuelle, attendue)


@controle("pilier_adosse_a_la_date_du_depart")
def _(m: Modele):
    """Un versement achète la maturité de son horizon, et rien d'autre.

    L'échelle de maturités qui glissait du long vers le court est tombée le
    20 septembre 2026 : sous les anticipations pures, le découpage laissait le
    capital inchangé au centime. Deux propriétés la remplacent, et ce sont
    elles que la page affirme : aucune maturité au-delà de l'horizon, aucune
    échéance avant le départ tant que la courbe couvre l'horizon.
    """
    capitalisation = module("capitalisation")
    for horizon in (2, 10, 17, 30, 40):
        lignes = capitalisation.repartition(horizon)
        assert len(lignes) == 1, (horizon, lignes)
        (maturite, poids), = lignes
        assert poids == 1.0
        assert maturite == min(horizon, capitalisation.MATURITE_MAXIMALE)
    pilier = m.defaut.notionnel_liberal.capitalisation
    for annee in pilier.annees:
        for maturite, _ in annee.placements:
            assert maturite <= annee.horizon


@controle("pilier_place_sur_la_courbe_sans_risque")
def _(m: Modele):
    pilier = m.defaut.notionnel_liberal.capitalisation
    assert pilier.date_courbe == m.sim.courbe_taux.date
    assert pilier.annees[0].placements


@controle("rendement_du_pilier_est_le_taux_interne")
def _(m: Modele):
    pilier = m.defaut.notionnel_liberal.capitalisation
    taux = pilier.taux_rendement_annuel
    assert pilier.interets > 0
    refait = sum(a.versement_brut * (1 + taux) ** (pilier.annee_liquidation - a.annee)
                 for a in pilier.annees if a.versement_brut > 0)
    assert _proche(refait, pilier.capital, 1e-6)


@controle("pilier_sans_annee_pour_rapporter")
def _(m: Modele):
    # Qui travaille jusqu'à un départ l'année même où son taux devient unique,
    # 2026 pour un fonctionnaire, 2030 pour un salarié du privé : un seul
    # versement, et pas une année pour rapporter. Le contrôle prenait une
    # carrière au chômage depuis 2019, dont le pilier recevait dix points que
    # personne ne versait ; il n'en reçoit plus rien. Parties à 65 ans passés :
    # l'âge légal de la proposition ne reporte pas ces départs.
    for statut, naissance, depart in (("fonctionnaire_etat", "1961-03-15", "2026-07"),
                                      ("salarie_prive_non_cadre", "1965-03-15", "2030-07")):
        comparaison = m.simuler_requete(
            statut=statut, naissance=naissance, debut="1988-09", liquidation=depart)
        assert not comparaison.depart_reporte
        pilier = comparaison.notionnel_liberal.capitalisation
        assert pilier is not None and pilier.actif
        assert pilier.interets == 0.0 and pilier.taux_rendement_annuel == 0.0
    chomeur = m.simuler_requete(
        naissance="1965-03-15", debut="1988-09", liquidation="2030-07",
        metier2_debut="2019-04", metier2_statut="chomage_indemnise")
    assert not chomeur.notionnel_liberal.capitalisation.actif


@controle("age_legal_reporte_le_depart")
def _(m: Modele):
    """Un départ avant l'âge légal, à compter de la bascule, est reporté à
    cet âge pour la seule proposition, et la carrière travaille jusque-là."""
    age = m.base.age_legal_liberal
    assert age == 65.0
    comparaison = m.defaut
    assert (comparaison.carriere.age_liquidation or 0.0) < age
    assert comparaison.carriere.annee_liquidation >= m.base.annee_bascule
    assert comparaison.depart_reporte
    reportee = comparaison.carriere_de("notionnel_liberal")
    assert reportee.age_liquidation == age
    assert reportee.derniere_annee > comparaison.carriere.derniere_annee
    assert comparaison.carriere_de("notionnel_retroactif_employeur") is comparaison.carriere


@controle("frais_baissent_par_paliers")
def _(m: Modele):
    for paliers in (m.base.frais_gestion_paliers, m.base.frais_versement_paliers,
                    m.base.frais_arrerages_paliers):
        valeurs = [valeur for _, valeur in paliers]
        assert valeurs == sorted(valeurs, reverse=True)
        assert valeurs[-1] < valeurs[0]
    assert 0 < m.base.convergence_frais_stock < 1


@controle("frais_du_pilier_sources")
def _(m: Modele):
    for nom in ("frais_versement_capitalisation", "frais_gestion_capitalisation",
                "frais_arrerages_capitalisation", "frais_encours_rente_capitalisation"):
        assert getattr(m.base, nom) >= 0
    sources = (RACINE / "data" / "sources.yaml").read_text(encoding="utf-8")
    assert "Observatoire des produits d'épargne financière" in sources


@controle("sources_du_pilier")
def _(m: Modele):
    series = journal_certification(m.sim.macro.racine).get("series", {})
    assert series["courbe_taux_sans_risque"].get("niveau", "certifiee") == "certifiee"
    sources = (RACINE / "data" / "sources.yaml").read_text(encoding="utf-8")
    assert "Banque centrale européenne" in sources
    assert "Observatoire des produits d'épargne financière" in sources


# .. la fiche de paie ...........................................................


@controle("prelevement_mensuel_du_salaire_moyen")
def _(m: Modele):
    """Ce que la retraite prélève chaque mois : les deux parts de la fiche."""
    _, niveau, profil = pages.NIVEAUX_RISQUE[1]
    comparaison = m.simuler_requete(naissance=f"{pages.NAISSANCE_RISQUE}-01-01",
                                    statut="salarie_prive_non_cadre",
                                    debut=str(pages.DEBUT_RISQUE),
                                    liquidation=str(pages.LIQUIDATION_RISQUE),
                                    salaire=str(niveau), unite_revenu="moyen",
                                    profil=profil)
    fiche = comparaison.remuneration.reference.droit_en_vigueur
    prelevement = fiche.retraite_totale / 12.0
    assert prelevement > 0
    # Les deux parts, et c'est ce que la phrase dit : ce que verse l'employeur
    # y est. Seule la réduction générale les sépare du total prélevé.
    assert fiche.retraite_salarie > 0 and fiche.retraite_employeur > 0
    assert normaliser(g.euros(prelevement)) in TEMOINS_PAR_NOM["risque"]["texte"]


@controle("fiche_de_paie_ecart_net")
def _(m: Modele):
    """L'écart affiché est celui des deux nets, quel qu'en soit le signe.

    Il était négatif tant que les cinq points volontaires sortaient du net
    affiché ; ils en sont sortis le 20 septembre 2026, et le chiffre est
    devenu positif. La phrase, elle, ne promet qu'une différence.
    """
    remuneration = m.defaut.remuneration
    reference = remuneration.reference
    assert _proche(remuneration.gain_net_mensuel,
                   (reference.proposition.net - reference.droit_en_vigueur.net) / 12)
    assert remuneration.gain_net_mensuel != 0.0


@controle("epargne_a_votre_nom")
def _(m: Modele):
    reference = m.defaut.remuneration.reference
    lignes = [l for l in reference.proposition.lignes
              if l.code == AnneeComparee.CODE_CAPITALISATION]
    assert lignes
    assert _proche(reference.epargne_a_votre_nom,
                   sum(l.salarie + l.employeur for l in lignes))


@controle("cout_du_travail_fixe")
def _(m: Modele):
    remuneration = m.defaut.remuneration
    assert remuneration.affiche_cout_du_travail
    reference = remuneration.reference
    assert _proche(reference.proposition.cout_du_travail,
                   reference.droit_en_vigueur.cout_du_travail)


@controle("partage_des_vingt_trois_points")
def _(m: Modele):
    """La part patronale ne bouge pas, et la retenue tombe d'autant.

    Le partage était moitié-moitié jusqu'au 20 septembre 2026 ; il laisse
    désormais à l'employeur ce qu'il verse aujourd'hui, et toute la baisse va
    à la retenue du salarié. Deux propriétés le disent : la part patronale de
    la proposition égale celle du droit en vigueur, et le brut ne bouge pas.
    """
    part = m.base.part_salariale_taux_unique
    assert 0 < part < 0.5
    total = m.base.taux_cotisation_liberal + m.base.taux_capitalisation_obligatoire
    # Ce que la page écrit : la part patronale des 23 points est exactement
    # celle qu'un employeur verse aujourd'hui, et la retenue est le reste.
    assert _proche(total * (1 - part), pages.TAUX_ACTUEL_PATRONAL, 1e-3)
    assert _proche(total * part, total - pages.TAUX_ACTUEL_PATRONAL, 1e-3)
    assert total * part < pages.TAUX_ACTUEL_SALARIAL
    # Et la baisse arrive sans passer par le brut : il ne bouge qu'à la marge,
    # par l'allègement recalculé, quand la retenue tombe de plus d'un tiers.
    reference = m.defaut.remuneration.reference
    avant, apres = reference.droit_en_vigueur, reference.proposition
    assert _proche(apres.cout_du_travail, avant.cout_du_travail)
    assert abs(apres.brut / avant.brut - 1) < 0.01
    assert apres.retraite_salarie < 0.75 * avant.retraite_salarie


@controle("volontaire_a_la_charge_de_l_assure")
def _(m: Modele):
    """Les cinq points rendus ne sont sur la fiche de personne, et pèsent leur montant.

    Ils étaient une ligne de la fiche jusqu'au 20 septembre 2026 ; ils sont
    devenus un virement que l'assuré décide, chiffré sur l'assiette de la
    proposition. Ce qui n'a pas changé : personne ne les cofinance, et ils ne
    déplacent ni le coût du travail, ni le brut, ni la CSG.
    """
    for comparaison in (m.defaut, m.fonctionnaire):
        reference = comparaison.remuneration.reference
        assert not any(l.code == "capitalisation_volontaire"
                       for l in reference.proposition.lignes)
        assert reference.epargne_volontaire > 0
        assert _proche(reference.epargne_volontaire,
                       reference.proposition.brut * reference.taux_epargne_volontaire)
        assert _proche(reference.net_apres_volontaire,
                       reference.proposition.net - reference.epargne_volontaire)


@controle("allegement_recalcule_sous_la_proposition")
def _(m: Modele):
    reference = m.smic.remuneration.reference
    avant, apres = reference.droit_en_vigueur, reference.proposition
    assert avant.reduction_generale > 0 and apres.reduction_generale > 0
    assert not _proche(avant.reduction_generale, apres.reduction_generale)


@controle("allegement_au_smic")
def _(m: Modele):
    """Au SMIC, le coefficient vaut la somme des taux visés : moins de retraite, moins de réduction, d'autant.

    De la réduction générale comme de la Lodeom, que la page dit à sa place
    quand l'employeur d'outre-mer l'applique."""
    from retraite_notionnelle.remuneration import charger_prelevements
    profil = charger_prelevements(m.base.racine_donnees).profil("salarie_prive")
    for reduction in (profil.reduction_generale, profil.lodeom):
        assert _proche(reduction.coefficient_maximal, sum(reduction.composantes.values()))
        un, autre = 0.16, 0.09
        assert _proche(reduction.coefficient_maximal_avec(un)
                       - reduction.coefficient_maximal_avec(autre), un - autre)


@controle("fiche_sans_prelevements_annexes")
def _(m: Modele):
    codes = {l.code for l in m.defaut.remuneration.reference.proposition.lignes}
    assert not codes & {"taxe_apprentissage", "formation_professionnelle",
                        "participation_construction", "versement_mobilite",
                        "prevoyance", "mutuelle"}


@controle("independant_sans_employeur")
def _(m: Modele):
    remuneration = m.artisan.remuneration
    assert remuneration.profil == "independant"
    assert not remuneration.affiche_cout_du_travail
    reference = remuneration.reference
    assert _proche(reference.proposition.brut, reference.droit_en_vigueur.brut)
    assert all(l.employeur == 0.0 for l in reference.proposition.lignes)
    assert not m.artisan.contribution_employeur.a_un_employeur


@controle("fonctionnaire_sans_cout_du_travail")
def _(m: Modele):
    """Aucun coût du travail affiché : ce que verse l'État est un taux d'équilibre.

    La rémunération, elle, ne se tient plus fixe depuis le 20 septembre 2026 :
    l'État cotisant 18 % comme tout employeur, la moitié de ce qu'il cesse de
    verser lui revient, et la page le dit depuis le 13 octobre — elle disait
    encore « tenu fixe ». La première ligne de la fiche est la rémunération
    entière, primes et indemnité compensatrice comprises : la page la nomme
    ainsi, et garde « traitement indiciaire brut » pour l'assiette du taux.
    """
    remuneration = m.fonctionnaire.remuneration
    assert remuneration.profil == "agent_seul"
    assert not remuneration.affiche_cout_du_travail
    assert remuneration.libelle_assiette.lower().startswith("rémunération")
    reference = remuneration.reference
    assert reference.proposition.brut > reference.droit_en_vigueur.brut
    assert reference.contribution_equilibre > 0


@controle("figure_a_du_jaune_2027")
def _(m: Modele):
    """Le cas type des figures A et A bis du jaune « Pensions » annexé au PLF
    2027 — 3 274 € bruts par mois, 24,60 % de primes —, décomposé par la fiche
    de paie du modèle et le taux d'équilibre de l'année, les autres charges
    patronales reprises de la figure : la retraite prend 40 % de la rémunération
    totale d'un civil au taux de 2025, 41 % à celui de 2026, 50 % d'un militaire.
    ``test_remuneration.py`` en refait les quatre chiffres de chaque figure."""
    from retraite_notionnelle.remuneration import contribution_equilibre, fiche_depuis_brut

    racine = m.base.racine_donnees

    def retraite(statut: str, annee: int, autres: float) -> int:
        fiche = fiche_depuis_brut(racine, m.sim.macro, m.sim.catalogue,
                                  m.sim.affiliations, statut, annee, 12 * 3274.0,
                                  0.246, 0.0)
        employeur = (contribution_equilibre(racine, m.sim.affiliations, statut, annee)
                     * 0.754 * fiche.brut + fiche.retraite_employeur)
        total = (fiche.brut + employeur) / (1.0 - autres)
        return round(100 * (employeur + fiche.retraite_salarie) / total)

    assert retraite("fonctionnaire_etat", 2025, 0.07) == 40
    assert retraite("fonctionnaire_etat", 2026, 0.07) == 41
    assert retraite("militaire", 2026, 0.06) == 50


@controle("allegement_absent_hors_prive")
def _(m: Modele):
    for comparaison in (m.fonctionnaire, m.artisan):
        reference = comparaison.remuneration.reference
        assert reference.droit_en_vigueur.reduction_generale == 0.0
        assert reference.proposition.reduction_generale == 0.0


@controle("part_employeur_publique_serie_a_part")
def _(m: Modele):
    employeur = m.fonctionnaire.contribution_employeur
    assert employeur.concerne_un_regime_public
    assert employeur.annees_par_origine
    assert set(employeur.annees_par_origine) <= set(pages.NATURES_PART_EMPLOYEUR)


@controle("avertissement_smic")
def _(m: Modele):
    assert m.smic.remuneration.bute_sur_le_smic
    assert not m.defaut.remuneration.bute_sur_le_smic


# .. la page de résultats .....................................................


@controle("taux_de_remplacement_definition")
def _(m: Modele):
    comparaison = m.defaut
    assert comparaison.dernier_revenu_annualise > 0
    assert _proche(comparaison.taux_remplacement_actuel,
                   comparaison.actuel.pension_annuelle / comparaison.dernier_revenu_annualise)


@controle("pension_d_aujourd_hui_revalorisee")
def _(m: Modele):
    comparaison = m.deja_liquidee
    aujourd_hui = comparaison.aujourd_hui
    assert aujourd_hui is not None and aujourd_hui.annee == m.base.annee_courante
    actuel = aujourd_hui.actuel
    # Chaque régime part du montant que le scénario 1 a liquidé…
    assert _proche(sum(r.au_depart for r in actuel.regimes if not r.hors_repartition)
                   + actuel.majoration_enfants + actuel.minimum_vieillesse_au_depart,
                   comparaison.actuel.pension_annuelle)
    # … et le revalorise par son texte, pas par l'indice des prix : c'est ce
    # que la page affichait jusqu'au 23 septembre 2026, et ce n'est pas ce que
    # le retraité touche.
    assert all(r.coefficient > 1.0 for r in actuel.regimes if r.au_depart > 0)
    par_les_prix = comparaison.actuel.pension_annuelle * m.sim.macro.coefficient_prix(
        comparaison.carriere.annee_liquidation, aujourd_hui.annee)
    assert not _proche(actuel.pension_annuelle, par_les_prix, 1e-3)
    # Qui n'est pas encore parti n'a pas de pension d'aujourd'hui.
    assert m.defaut.aujourd_hui is None


@controle("pensions_a_leur_date")
def _(m: Modele):
    """L'aide-soignante partie de l'hôpital à cinquante-sept ans touche sa
    pension de la CNRACL à son départ, et son Arrco, qui se demande dix ans
    au plus avant l'âge du taux plein (accord du 17 novembre 2017, article
    84, 2) ; son régime général attend l'âge légal (droit/departs.py). Le montant du système 1 les compte toutes, en euros du
    départ ; celui d'aujourd'hui, seulement celles qui sont déjà servies."""
    comparaison = m.simuler_requete(
        sexe="F", naissance="1965", debut="20", liquidation="57", metier2_debut="30",
        metier2_statut="fonctionnaire_territorial_hospitalier_actif")
    actuel = comparaison.actuel
    premier, second = actuel.departs
    assert premier.regimes == ("arrco", "arrco_tranche_2", "cnracl")
    assert premier.date_effet < second.date_effet
    assert "regime_general" in second.regimes
    assert _proche(sum(d.montant for d in actuel.departs),
                   actuel.pension_annuelle + actuel.pension_hors_repartition)
    servis = {r.regime for r in comparaison.aujourd_hui.actuel.regimes}
    assert int(second.date_effet[:4]) > m.base.annee_courante
    assert servis == {"arrco", "arrco_tranche_2", "cnracl"}


@controle("pension_substituee")
def _(m: Modele):
    """L'ex-invalide né en juin 1965, dont la carrière finit en invalidité et
    qui déclare partir à soixante-quatre ans : sa pension de vieillesse
    remplace d'office sa pension d'invalidité en juillet 2027, à soixante-deux
    ans, au taux plein, avec ses complémentaires (droit/invalidite.py)."""
    comparaison = m.simuler_requete(
        naissance="1965-06-15", debut="1986-09", liquidation="2029-07",
        interruptions="2019:2029:invalidite")
    [depart] = comparaison.actuel.departs
    assert (depart.date_effet, depart.motif) == ("2027-07-01", "invalidite")
    assert {"regime_general", "arrco"} <= set(depart.regimes)
    assert _proche(depart.montant, comparaison.actuel.pension_annuelle
                   + comparaison.actuel.pension_hors_repartition)


@controle("periodes_etrangeres_pour_le_taux")
def _(m: Modele):
    """Vingt-cinq ans en Espagne, puis 85 trimestres en France : les cent
    trimestres espagnols portent la durée du taux à 185, au-delà des 167
    requis, et la pension reste proratisée sur les 85 français
    (droit/etranger.py)."""
    comparaison = m.simuler_requete(
        naissance="1960-03-15", debut="2003-01", liquidation="2024-04",
        unite_revenu="moyen", salaire="0.45", etranger1_pays="ES",
        etranger1_debut="1978-01", etranger1_fin="2003-01")
    actuel = comparaison.actuel
    assert (actuel.trimestres_etrangers, actuel.trimestres_valides) == (100, 185)
    assert actuel.trimestres_valides >= actuel.trimestres_requis
    general = next(p for p in actuel.pensions_par_regime if p.regime == "regime_general")
    assert "× 85/167" in general.detail


@controle("periodes_etrangeres_sans_accord")
def _(m: Modele):
    """Aucune convention bilatérale ne vise les régimes du code des pensions :
    les années marocaines de l'agent de l'État ne lui valent aucun trimestre."""
    comparaison = m.simuler_requete(
        naissance="1962-03-15", statut="fonctionnaire_etat", debut="1990-09",
        liquidation="2026-04", etranger1_pays="MA", etranger1_debut="1980-01",
        etranger1_fin="1990-09")
    assert comparaison.actuel.trimestres_etrangers == 0
    sans = m.simuler_requete(naissance="1962-03-15", statut="fonctionnaire_etat",
                             debut="1990-09", liquidation="2026-04")
    assert comparaison.actuel.trimestres_valides == sans.actuel.trimestres_valides


@controle("pension_etrangere_a_part")
def _(m: Modele):
    """Une pension espagnole, servie à part : l'ASPA de la petite carrière, et
    la garantie de la proposition, baissent d'autant (droit/foyer.py) ; la
    pension française d'une carrière sans ASPA, que l'écrêtement du minimum
    ne touche pas pour une pension des règlements européens, ne bouge pas."""
    pension = dict(pension_etrangere1_pays="ES", pension_etrangere1="150",
                   pension_etrangere1_debut="2019-01")
    petite = dict(naissance="1955-03-15", debut="1994-01", liquidation="2020-04",
                  unite_revenu="moyen", salaire="0.2")

    def aspa(comparaison):
        return sum(a.montant for a in comparaison.actuel.avantages_appliques
                   if a.code == "minimum_vieillesse")

    sans, avec = m.simuler_requete(**petite), m.simuler_requete(**petite, **pension)
    assert 0 < aspa(avec) < aspa(sans)
    assert (avec.notionnel_liberal.garantie_vieillesse.complement
            < sans.notionnel_liberal.garantie_vieillesse.complement)
    normale = dict(naissance="1960-03-15", debut="1982-01", liquidation="2024-04")
    assert (m.simuler_requete(**normale, **pension).actuel.pension_annuelle
            == m.simuler_requete(**normale).actuel.pension_annuelle)


@controle("aspa_hors_de_france")
def _(m: Modele):
    """La petite carrière qui reçoit l'ASPA en France n'en reçoit rien au
    Maroc, ni au départ ni aujourd'hui (droit/foyer.py), ni la garantie
    vieillesse de la proposition ; ni en France, à six mois par an."""
    carriere = dict(naissance="1955-03-15", debut="1994-01", liquidation="2020-04",
                    unite_revenu="moyen", salaire="0.2")
    en_france = m.simuler_requete(**carriere)
    au_maroc = m.simuler_requete(**carriere, residence="MA")
    assert any(a.code == "minimum_vieillesse" and a.montant > 0
               for a in en_france.actuel.avantages_appliques)
    assert not any(a.code == "minimum_vieillesse"
                   for a in au_maroc.actuel.avantages_appliques)
    assert en_france.aujourd_hui.actuel.minimum_vieillesse > 0
    assert au_maroc.aujourd_hui.actuel.minimum_vieillesse == 0
    # La garantie de la proposition, qui la remplace, garde sa condition.
    assert en_france.notionnel_liberal.garantie_vieillesse.complement > 0
    assert au_maroc.notionnel_liberal.garantie_vieillesse.complement == 0
    assert au_maroc.aujourd_hui.garantie_vieillesse == 0
    # Et qui réside en France sans y passer assez de mois : six ne suffisent
    # pas, ni au départ, ni aujourd'hui.
    six_mois = m.simuler_requete(**carriere, mois_en_france="6")
    assert not any(a.code == "minimum_vieillesse"
                   for a in six_mois.actuel.avantages_appliques)
    assert six_mois.aujourd_hui.actuel.minimum_vieillesse == 0
    assert six_mois.notionnel_liberal.garantie_vieillesse.complement == 0


@controle("minimum_des_collectivites")
def _(m: Modele):
    """La petite carrière qui reçoit l'ASPA en métropole reçoit, dans chaque collectivité
    d'outre-mer, le minimum qui y est servi, à un autre montant ; à Wallis-et-Futuna,
    aucun. Au départ, en avril 2020, comme aujourd'hui (droit/outre_mer.js)."""
    carriere = dict(naissance="1955-03-15", debut="1994-01", liquidation="2020-04",
                    unite_revenu="moyen", salaire="0.2")

    def servi(**champs) -> tuple[str | None, float, float]:
        comparaison = m.simuler_requete(**carriere, **champs)
        au_depart = next((a for a in comparaison.actuel.avantages_appliques
                          if a.code == "minimum_vieillesse"), None)
        return (None if au_depart is None else au_depart.libelle,
                0.0 if au_depart is None else au_depart.montant,
                comparaison.aujourd_hui.actuel.minimum_vieillesse)

    en_metropole = servi()
    assert en_metropole[0] == "Minimum vieillesse (ASPA)"
    for statut in ("salarie_nouvelle_caledonie", "salarie_polynesie",
                   "salarie_saint_pierre_et_miquelon"):
        nom, au_depart, aujourd_hui = servi(statut=statut)
        assert nom is not None and nom != en_metropole[0]
        assert au_depart > 0 and aujourd_hui > 0
        assert servi(statut=statut, residence="metropole")[0] == en_metropole[0]
    # Une carrière entière en métropole, puis la retraite dans chacune.
    for code, attendu in (("NC", None), ("PF", None), ("WF", None), ("YT", None),
                          ("PM", "Minimum vieillesse (ASPA de Saint-Pierre-et-Miquelon)")):
        assert servi(residence=code)[0] == attendu
    assert servi(statut="salarie_wallis_et_futuna") == (None, 0.0, 0.0)


@controle("retraite_progressive_servie")
def _(m: Modele):
    """À 60 % depuis novembre 2025, la salariée touche 40 % de sa pension
    provisoire, et ses années à temps partiel portent leur quotité ; le
    plancher de la pension complète a son test (tests/test_retraite_progressive.py)."""
    comparaison = m.simuler_requete(
        sexe="F", naissance="1965", debut="20", liquidation="64",
        progressive="2025-11", quotite="60")
    progressive = comparaison.actuel.retraite_progressive
    assert progressive.ouverte and progressive.recalculee
    assert _proche(progressive.fraction, 0.4)
    assert _proche(progressive.montant_servi, 0.4 * progressive.montant_provisoire)
    assert all(_proche(l.quotite, 0.6) for l in comparaison.carriere.lignes
               if 2026 <= l.annee <= 2028)
    sans = m.simuler_requete(sexe="F", naissance="1965", debut="20", liquidation="64")
    assert sans.actuel.retraite_progressive is None


@controle("retraite_progressive_fermee")
def _(m: Modele):
    """Demandée à cinquante-huit ans en 2023, la retraite progressive n'est pas
    ouverte : elle s'ouvrait alors deux ans avant l'âge légal."""
    comparaison = m.simuler_requete(
        sexe="F", naissance="1965", debut="20", liquidation="64",
        progressive="2023-05", quotite="60")
    progressive = comparaison.actuel.retraite_progressive
    assert progressive.motif == "age" and progressive.fraction == 0.0
    assert progressive.montant_servi == 0.0
    assert progressive.age_minimum > comparaison.carriere.age_au(
        fait(comparaison.carriere, "retraite_progressive")[0])


@controle("demande_de_pension_non_retenue")
def _(m: Modele):
    """La fonctionnaire venue du privé qui demande son régime général à
    soixante-sept ans le touche ce jour-là ; demandé avant son départ, il est
    servi au départ ; l'aide-soignante qui le demande avant l'âge légal le
    touche à l'âge qui le lui ouvre (droit/departs.py)."""
    base = dict(sexe="F", naissance="1960-05-10", debut="1985-09", liquidation="2022-06",
                metier2_debut="1998-09", metier2_statut="fonctionnaire_etat")
    tard = m.simuler_requete(**base, demande_regime_general="2027-06")
    [demande] = tard.actuel.demandes
    assert demande.motif == "demande" and demande.retenue == demande.demandee
    assert [d.motif for d in tard.actuel.departs] == ["depart", "demande"]
    tot = m.simuler_requete(**base, demande_regime_general="2020-06")
    [demande] = tot.actuel.demandes
    assert demande.motif == "depart" and demande.retenue == tot.carriere.date_liquidation
    assert not tot.actuel.departs
    soignante = m.simuler_requete(
        sexe="F", naissance="1965", debut="20", liquidation="57", metier2_debut="30",
        metier2_statut="fonctionnaire_territorial_hospitalier_actif",
        demande_regime_general="2025-01")
    [demande] = soignante.actuel.demandes
    assert demande.motif == "ouverture" and demande.retenue > demande.demandee


@controle("cumul_emploi_retraite")
def _(m: Modele):
    """Revenue chez son dernier employeur trois mois après sa pension de mai
    2022, sans la durée requise, la salariée n'a rien jusqu'au sixième mois
    (D. 161-2-15), puis perd ce qui dépasse le plafond ; avec la durée, elle
    cumule entièrement (droit/cumul.py)."""
    comparaison = m.simuler_requete(
        sexe="F", naissance="1960", debut="26", liquidation="62.25",
        emploi_retraite="2022-08", emploi_retraite_fin="2023-08",
        emploi_retraite_employeur="dernier")
    cumul = comparaison.actuel.cumul
    assert cumul.tranches[0].statut == "non_due"
    assert any(t.statut in ("reduite", "suspendue") for t in cumul.tranches[1:])
    assert cumul.non_servi > 0
    assert _proche(cumul.non_servi, sum(t.reduction * t.mois for t in cumul.tranches))
    integral = m.simuler_requete(
        sexe="F", naissance="1960", debut="20", liquidation="62.25",
        emploi_retraite="2022-08", emploi_retraite_fin="2023-08")
    assert integral.actuel.cumul.integral_depuis is not None
    assert integral.actuel.cumul.non_servi == 0


@controle("sous_total_contributif")
def _(m: Modele):
    actuel = m.smic.actuel
    assert actuel.avantages_appliques
    assert _proche(actuel.total_contributif + sum(a.montant for a in actuel.avantages_appliques),
                   actuel.pension_annuelle)


@controle("liquidation_non_ouverte_signalee")
def _(m: Modele):
    comparaison = m.simuler_requete(liquidation="55", debut="30")
    assert not comparaison.actuel.liquidation_ouverte
    assert comparaison.actuel.motif_ouverture == "non_ouverte"
    assert comparaison.actuel.pension_annuelle > 0
    assert m.defaut.actuel.liquidation_ouverte


@controle("carriere_passee_sans_annee_projetee")
def _(m: Modele):
    derniere_observee = m.sim.macro.derniere_annee_observee
    annees = m.deja_liquidee.carriere.annees_cotisees
    assert annees and max(annees) <= derniere_observee
    assert max(m.defaut.carriere.annees_cotisees) > derniere_observee


@controle("carriere_lue_sur_releve")
def _(m: Modele):
    comparaison = m.simuler_requete(
        releve="2000:salarie_prive_non_cadre:24000\n2001:artisan:25000",
        naissance="1975-01-01")
    lignes = [(l.annee, l.affiliation, l.revenu) for l in comparaison.carriere.lignes]
    assert lignes[:2] == [(2000, "salarie_prive_non_cadre", 24000.0), (2001, "artisan", 25000.0)]
    # Puis sa dernière année, poursuivie jusqu'au départ (releveProlonge, contexte.js) :
    # rien n'y vient du métier du formulaire.
    depart = comparaison.carriere.date_liquidation
    derniere = depart.annee if depart.mois > 1 else depart.annee - 1
    assert [annee for annee, _, _ in lignes[2:]] == list(range(2002, derniere + 1))
    assert {affiliation for _, affiliation, _ in lignes[2:]} == {"artisan"}


@controle("saisie_hors_bornes_refusee")
def _(m: Modele):
    with pytest.raises(ErreurSite, match=refus_de_la_saisie("Départ à la retraite")):
        saisie_du_portage({"naissance": "1975", "liquidation": "12"})
    with pytest.raises(ErreurSite, match=refus_de_la_saisie("Nombre d'enfants")):
        saisie_du_portage({"naissance": "1975", "enfants": "999"})


def _mois_par_statut(m: Modele, **metiers) -> dict[tuple[int, str, str], int]:
    """Les mois de chaque ligne de la carrière, par année, statut et motif."""
    comparaison = m.simuler_requete(
        naissance="1962-03-15", debut="1984-09", liquidation="2026-07", **metiers)
    return {(l.annee, l.affiliation, l.type_periode): round(l.fraction_annee * 12)
            for l in comparaison.carriere.lignes}


@controle("annee_du_changement_au_mois")
def _(m: Modele):
    mois = _mois_par_statut(m, metier2_debut="2019-04", metier2_statut="artisan")
    assert mois[2018, "salarie_prive_non_cadre", "emploi"] == 12
    # Avril : trois mois de salarié, puis neuf d'artisan.
    assert mois[2019, "salarie_prive_non_cadre", "emploi"] == 3
    assert mois[2019, "artisan", "emploi"] == 9
    assert mois[2020, "artisan", "emploi"] == 12


@controle("periode_sans_emploi_par_annees")
def _(m: Modele):
    # Neuf mois de chômage en 2019, l'année est au chômage ; trois en 2020, à l'emploi.
    mois = _mois_par_statut(m, metier2_debut="2019-04", metier2_statut="chomage_indemnise",
                            metier3_debut="2020-04", metier3_statut="salarie_prive_non_cadre")
    statut = "salarie_prive_non_cadre"
    assert {cle: n for cle, n in mois.items() if cle[0] in (2018, 2019, 2020)} == {
        (2018, statut, "emploi"): 12, (2019, statut, "chomage_indemnise"): 12,
        (2020, statut, "emploi"): 12}


@controle("statut_ferme_apres_son_recrutement")
def _(m: Modele):
    affiliations = site().contexte.simulateur().affiliations

    def ratp(entree: DateMois):
        entree = module("calendrier").DateMois(entree.annee, entree.mois)
        for _, options in pages._options_statuts(affiliations, entree):
            for code, _, ouvert, attributs in options:
                if code == "agent_ratp":
                    return ouvert, attributs
        raise AssertionError("agent_ratp absent du menu")

    ouvert, attributs = ratp(DateMois(2024, 1))
    assert not ouvert and attributs.get("data-fermeture") == "2023-09"
    ouvert, _ = ratp(DateMois(2020, 1))
    assert ouvert


@controle("conversion_en_multiple_du_salaire_moyen", "revenu_saisi_en_euros_d_aujourd_hui")
def _(m: Modele):
    echelle = site().contexte.echelle(saisie_du_portage({"montants": "brut"}))
    assert echelle.moyen > 0
    assert _proche(echelle.niveau(2500.0), 2500.0 * 12 / echelle.moyen)
    assert _proche(echelle.mensuel(echelle.niveau(2500.0)), 2500.0)
    # « Euros d'aujourd'hui » : l'échelle est celle de l'année courante du
    # modèle, non celle du départ ni celle des euros constants.
    assert module("saisie").DEFAUTS["unite_revenu"] == "euros_mois"
    assert _proche(echelle.moyen, du_portage(
        "carriere.salaire_moyen_annuel", m.base.annee_courante))


@controle("ancrage_du_salaire_moyen")
def _(m: Modele):
    """Le niveau de 2024 est celui que l'INSEE publie, lu dans le fichier
    certifié — les salaires et traitements bruts sur l'emploi salarié —, et
    non un arrondi écrit à la main : 40 000 € l'a été jusqu'au 6 octobre 2026."""
    import csv

    chemin = RACINE / "data" / "reference" / "macro" / "salaire_moyen_niveau.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = {l["annee"]: l for l in csv.DictReader(
            ligne for ligne in flux if not ligne.startswith("#"))}
    assert lignes["2024"]["fiabilite"] == "certifiee"
    publie = float(lignes["2024"]["salaire_moyen_annuel"])
    assert du_portage("carriere.ancrage_salaire_moyen") == (2024, publie)
    assert du_portage("carriere.salaire_moyen_annuel", 2024) == publie


@controle("legende_rouge_vert")
def _(m: Modele):
    assert "162, 71, 46" in g.Cellule("x", intensite=-0.5).style()
    assert "90, 116, 80" in g.Cellule("x", intensite=0.5).style()
    assert g.Cellule("x", intensite=0.0).style() == ""


@controle("le_moteur_du_site_fait_foi")
def _(m: Modele):
    """Le moteur du site fait foi (note de décision 0005) : les carrières
    témoins se simulent par lui, sans le moteur Python, ce qu'il en rend est
    figé, et ``tests/js/`` le fait les retrouver nombre par nombre. La page ne
    promet plus de jumeau Python refaisant les témoins : les tests qui l'y
    tenaient sont partis avec la phrase (action 161, étape 8q), et la page
    n'en parle plus. « Des centaines » de témoins : deux cents au moins. Les
    pages, dont le texte n'est écrit qu'en JavaScript depuis la phase 8, sont
    figées en témoins, que la suite fait rendre de nouveau et compare
    (``test_les_temoins_du_portage_sont_a_jour``)."""
    simulations = json.loads((RACINE / "tests" / "temoins" / "simulations.json")
                             .read_text(encoding="utf-8"))
    assert len(simulations) >= 200
    moteur = (RACINE / "tests" / "js" / "moteur.test.js").read_text(encoding="utf-8")
    assert "temoinsSimulations" in moteur
    pont = (RACINE / "tests" / "test_pont.py").read_text(encoding="utf-8")
    assert "def test_les_temoins_se_simulent_par_le_portage_sans_le_moteur_python" in pont
    assert "def test_le_portage_relu_par_la_table_redonne_les_temoins_a_l_octet" in pont
    assert "def test_le_moteur_python_refait" not in pont
    assert "def test_les_temoins_du_portage_sont_a_jour" in (
        RACINE / "tests" / "test_web.py").read_text(encoding="utf-8")
    methode = textes_de("/methode")
    assert methode and not any("jumeau" in texte for texte in methode)
    assert (RACINE / "moteur" / "js" / "pages.js").exists()
    assert len(TEMOINS_PAR_NOM) > 10


# .. le coût, le solde, le coefficient ........................................


@controle("deux_parts_non_financees_distinctes")
def _(m: Modele):
    """Les deux « non financé » de la page Risque ne sont pas la même grandeur.

    L'un compare UNE PENSION à ce que les cotisations de cet assuré-là
    achèteraient ; l'autre compare LES DÉPENSES du système à ses recettes, une
    année donnée. Ils se lisaient tous deux « non financé », côte à côte, et
    un lecteur pouvait les additionner. Ce contrôle tient la phrase qui
    l'interdit : les deux parts existent, elles diffèrent, et la première est
    la plus grosse parce qu'elle ne compte que les cotisations.
    """
    comparaison = m.defaut
    promis = comparaison.actuel.pension_annuelle
    finance = comparaison.notionnel_retroactif_employeur.pension_annuelle
    part_promise = 1.0 - finance / promis
    ligne = m.horizon
    part_horizon = -ligne.solde("actuel") / ligne.depense("actuel")
    assert 0.0 < part_horizon < part_promise
    # Le second compte tout ce que le système encaisse, le premier les seules
    # cotisations : la part non cotisée des ressources est ce qui les sépare.
    assert ligne.part_contributive < 1.0


@controle("les_ecarts_bougent_si_chaque_systeme_s_equilibre")
def _(m: Modele):
    """Les quatre systèmes n'ont pas le même coefficient, et les écarts bougent.

    La page Cas types a affirmé pendant un temps que le coefficient
    d'équilibre « multiplierait les cases par le même facteur », et le
    catalogue la tenait pour vérifiée sous un contrôle qui vérifiait autre
    chose — que le coefficient n'est pas appliqué. La phrase était fausse deux
    fois : un facteur COMMUN laisserait ces cases inchangées, une case étant
    déjà un rapport de deux pensions ; et il n'y a pas un facteur mais quatre.
    Ce contrôle tient la phrase qui l'a remplacée.
    """
    ligne = m.horizon
    coefficients = {scenario: ligne.coefficient(scenario)
                    for scenario in pages.SCENARIOS_MONTRES}
    assert len(set(round(valeur, 6) for valeur in coefficients.values())) == len(
        pages.SCENARIOS_MONTRES), coefficients
    # La grille et le solde du site, ceux que sa page Cas types lit : figés
    # sous la référence depuis le 11 octobre 2026 (action 150).
    deplacement, cases = pages._deplacement_des_ecarts(
        site().contexte.cas_types(), site().contexte.bilan(), "notionnel_liberal")
    assert cases > 50, cases
    # « Déplacerait les écarts » n'est pas une figure de style : le
    # déplacement médian se compte en points, pas en centièmes de point.
    assert deplacement > 0.01, deplacement


@controle("coefficient_jamais_applique", "coefficient_calcule_jamais_applique")
def _(m: Modele):
    """Le coefficient est calculé ; la dépense ne le porte pas.

    Sert aux deux états : ``verifiee`` pour les phrases qui disent que le
    modèle n'applique rien, ``contredite`` pour celles qui promettent qu'un
    système notionnel se règle chaque année. L'action 11, qui appliquera le
    coefficient, ramènera la dépense à la recette : ce contrôle tombera, et
    le catalogue avec lui.
    """
    ecarts = [abs(ligne.coefficient("notionnel_liberal") - 1.0) for ligne in m.projetees]
    assert max(ecarts) > 0.01
    ligne = m.horizon
    for scenario in pages.SCENARIOS_MONTRES:
        assert _proche(ligne.coefficient(scenario) * ligne.depense(scenario),
                       ligne.ressources_de(scenario))
    # Appliqué, il ramènerait la dépense à la recette CHAQUE année : on le
    # vérifie là où il s'écarte le plus de un, l'horizon pouvant tomber presque
    # à l'équilibre — c'est le cas depuis que la moitié seulement des reportés
    # travaillent (action 138, étape 3).
    pire = max(m.projetees, key=lambda l: abs(l.coefficient("notionnel_liberal") - 1.0))
    assert not _proche(pire.depense("notionnel_liberal"),
                       pire.ressources_de("notionnel_liberal"), 1e-3)


@controle("note_du_coefficient_suit_son_signe")
def _(m: Modele):
    """Les deux pages composent leur lecture depuis le solde, et disent son signe.

    Elles la portaient en dur : Cas types promettait « supérieur à un chaque
    année » quand le tableau de Coût chiffrait 0,92. Les deux lectures se
    calculent depuis ``_reglage_proposition`` depuis le 20 septembre 2026, et
    ce contrôle vérifie que les nombres écrits sont ceux du solde.
    """
    reglage = pages._reglage_proposition(site().contexte.cout().solde)
    assert reglage["total"] > 0
    sous_un = reglage["sous_un"] == reglage["total"]
    assert sous_un == all(ligne.coefficient("notionnel_liberal") < 1.0
                          for ligne in m.projetees)
    dernier = reglage["dernier"]
    cout = TEMOINS_PAR_NOM["cout"]["texte"]
    cas_types = TEMOINS_PAR_NOM["cas_types"]["texte"]
    # La page Coût nomme l'écart du dernier coefficient, dans le bon sens, avec
    # assez de décimales pour ne pas l'écrire 1,00, d'un côté de un ou de l'autre.
    sens = "un manque de" if dernier < 1.0 else "une marge de"
    decimales = pages.decimales_hors_de_un(dernier)
    ecart = abs(1.0 - dernier)
    attendu = normaliser(f"de la proposition en {reglage['fin']} disent {sens} "
                         f"{g.pourcentage(ecart, decimales=decimales - 2)}")
    assert attendu in cout, attendu
    # Cas types dit de quel côté de un se tient la proposition : dessous
    # partout, dessus partout, ou — depuis le 23 septembre 2026 — dessous
    # certaines années seulement, qu'elle compte.
    if sous_un:
        cote = "ce facteur est inférieur à un de"
    elif reglage["sous_un"] == 0:
        cote = "ce facteur est supérieur à un sur chacune"
    else:
        cote = (f"ce facteur est inférieur à un {reglage['sous_un']} années sur "
                f"{reglage['total']}")
    assert cote in cas_types, cote
    for nom, texte in (("cout", cout), ("cas_types", cas_types)):
        # Cas types écrit le dernier coefficient dès qu'une année est sous un.
        if nom == "cout" or reglage["sous_un"]:
            assert normaliser(g.nombre(dernier, decimales)) in texte, nom
        if reglage["sous_un"]:
            assert normaliser(g.nombre(reglage["minimum"], 2)) in texte, nom
            assert str(reglage["annee_minimum"]) in texte, nom


@controle("convention_comptable_est_une_hypothese")
def _(m: Modele):
    """Le déficit publié est d'APRÈS bouclage, et l'autre convention le dit.

    Sous EPR, ce que l'État verse aux régimes de fonctionnaires et aux régimes
    spéciaux suit chaque année ce qu'il faut pour les équilibrer : ces régimes
    ne montrent jamais de déficit, et le solde du système est celui des autres.
    Sous EEC, son effort est figé en part de PIB. Le COR publie les deux, et
    c'est la seule mesure française de ce qu'une convention comptable déplace.

    Trois choses tenues ici. Que l'écart CHANGE DE SIGNE : l'effort figé est
    sous le besoin tant que les régimes de fonctionnaires pèsent, au-dessus
    ensuite. Que la page écrive les deux soldes de l'année où les deux
    conventions se rejoignent. Et qu'elle nomme l'année du croisement, qui est
    ce qui empêche de lire l'écart comme un biais constant.
    """
    comptes = site().contexte.comptes()
    eec = m.contexte.comptes().ressources_eec
    debut, fin = eec.premiere_annee, eec.derniere_annee
    ecarts = {annee: comptes.solde_eec(annee) - comptes.solde(annee)
              for annee in range(debut, fin + 1)}
    assert min(ecarts.values()) < 0 < max(ecarts.values()), "l'écart ne change pas de signe"
    croisement = next(annee for annee in sorted(ecarts) if ecarts[annee] >= 0)

    cout = TEMOINS_PAR_NOM["cout"]["texte"]
    assert str(croisement) in cout, croisement
    for valeur in (comptes.solde(fin), comptes.solde_eec(fin)):
        assert normaliser(g.pourcentage(valeur, signe=True, decimales=1)) in cout, valeur
    # La convention du compte principal est nommée, faute de quoi le lecteur ne
    # saurait pas laquelle des deux il lit.
    assert "équilibre permanent des régimes" in cout


@controle("compte_en_brut_et_recette_circulaire")
def _(m: Modele):
    """Le compte est en brut, et une part de sa recette sort de sa dépense.

    Deux choses que la page dit depuis le 20 septembre 2026, et que rien ne
    disait avant.

    LE BRUT. Les pensions du compte sont celles qui sont VERSÉES, avant CSG,
    CRDS, CASA et cotisation maladie des complémentaires. La masse nette est
    celle du bilan, au taux que ces prélèvements prennent vraiment à la masse,
    que la DREES mesure : un moins la pension nette sur la brute, la dernière
    année publiée tenue ensuite. Jusqu'au 28 octobre 2026, la page la
    chiffrait au taux plein, 9,1 %, et la disait « au plus » ; c'en était la
    plus petite valeur, les pensions modestes étant exonérées ou au taux
    réduit (action 138, étape 3). Le contrôle exige que la page écrive les
    deux masses, et que le net soit sous le brut, mais au-dessus de ce que le
    taux plein en laisserait.

    LA RECETTE CIRCULAIRE. L'article L. 131-8 reverse 2,94 des 8,30 points de
    CSG d'une pension à la branche vieillesse : une part de ce que le compte
    encaisse est prélevée sur ce qu'il verse. Le contrôle exige que cette part
    soit strictement comprise entre zéro et le tiers de la CSG d'une pension,
    et que la page écrive le montant.
    """
    depenses = m.contexte.depenses()
    pensions = charger_prelevements(m.base.racine_donnees).pensions
    annee = min(depenses.pensions_droits["direct"].derniere_annee,
                depenses.derniere_annee)
    masse = sum(depenses.pensions_droits[c](annee) for c in ("direct", "derive"))
    pib = depenses.pib(annee)
    brute, nette = masse / pib, masse / pib * (1.0 - depenses.taux_effectif(annee))
    assert brute * (1.0 - pensions.taux_total) < nette < brute, (nette, brute)

    taux = pensions.csg_affectee_vieillesse
    assert 0.0 < taux < pensions.csg_taux_plein, taux
    # Un tiers, et pas davantage : la CSG d'une pension finance aussi la
    # maladie et la CADES, et une part qui approcherait le taux entier dirait
    # qu'on a confondu l'affectation avec le prélèvement.
    assert taux / pensions.csg_taux_plein < 0.40

    cout = TEMOINS_PAR_NOM["cout"]["texte"]
    for valeur in (brute, nette):
        assert normaliser(g.pourcentage(valeur, decimales=2)) in cout, valeur
    assert normaliser(g.nombre(taux * 100, 2)) in cout, taux


@controle("le_compte_est_un_flux_et_le_stock_existe")
def _(m: Modele):
    """Le site montre des flux ; le stock existe, il est publié, il est grand.

    Tout ce que la page Coût affiche est un flux : ce qui rentre et ce qui sort
    dans l'année. L'autre moitié d'un compte est ce que le système doit DÉJÀ,
    au titre des droits acquis, et le règlement (UE) n° 549/2013 la fait
    transmettre tous les trois ans. Elle manquait au dépôt jusqu'au
    20 septembre 2026 — ce qui est le comble pour un modèle en comptes
    notionnels, où ce stock est la somme des capitaux virtuels.

    Trois choses tenues ici. Que le stock soit d'un tout autre ORDRE que le
    flux : au moins vingt fois la dépense d'une année. Que les années soient
    celles qui ont été TRANSMISES, et non reconduites de bord en bord, faute de
    quoi la page daterait de 2024 un engagement de 2021. Et que la page écrive
    les trois valeurs, qui disent ensemble ce qu'aucune ne dit seule : un
    engagement actualisé bouge de soixante points de PIB sans qu'aucun droit
    n'ait changé.
    """
    comptes = m.contexte.comptes()
    annees = comptes.annees_engagements()
    assert len(annees) >= 3, annees
    # Une transmission tous les trois ans : des années espacées, et aucune
    # valeur reconduite entre elles.
    assert all(b - a == 3 for a, b in zip(annees, annees[1:])), annees
    assert annees[-1] < comptes.derniere_annee_observee

    for annee in annees:
        stock = comptes.engagements(annee)
        assert stock > 20 * comptes.depense(annee), (annee, stock)
        # La répartition porte tout, ou presque : la France déclare zéro au
        # titre des régimes par capitalisation.
        assert comptes.engagements(annee, "repartition") == pytest.approx(stock, abs=0.05)

    # L'écart entre transmissions, qui est ce que la page en dit.
    valeurs = [comptes.engagements(annee) for annee in annees]
    assert max(valeurs) - min(valeurs) > 0.40, valeurs

    cout = TEMOINS_PAR_NOM["cout"]["texte"]
    for annee, valeur in zip(annees, valeurs):
        assert str(annee) in cout, annee
        assert normaliser(g.pourcentage(valeur, decimales=0)) in cout, valeur


@controle("engagement_acquis_du_depot")
def _(m: Modele):
    """Le dépôt calcule son propre engagement acquis, et l'écart est un taux.

    C'EST LA GRANDEUR QU'UN COMPTE NOTIONNEL DOIT SAVOIR DIRE. Le dépôt la
    portait de l'extérieur — le tableau supplémentaire du SEC 2010 — sans
    produire la sienne. Il la produit depuis le 20 septembre 2026, sous la
    convention que le COR publie : « le taux d'actualisation est supposé égal
    chaque année à la croissance annuelle du PIB ». Actualiser au rythme du PIB
    revient à sommer des parts de PIB, et c'est ce qui rend le calcul possible
    sans décider d'un taux.

    Quatre choses tenues ici. Que l'engagement soit d'un autre ORDRE que le
    flux — au moins vingt fois la dépense d'une année. Que ses deux moitiés
    somment au total, retraités et actifs au prorata. Que l'extrapolation
    au-delà de la pyramide de l'INSEE ne porte qu'une petite part, faute de
    quoi le résultat dirait surtout la table de mortalité. Et qu'un écart de
    taux POSITIF et modeste ramène l'engagement du dépôt sur celui qu'Eurostat
    publie : c'est la démonstration que le niveau d'un engagement acquis est un
    taux, et non un droit.
    """
    engagement = m.contexte.bilan().engagements
    assert engagement is not None, "la table figée ne porte pas l'engagement"
    comptes = m.contexte.comptes()
    total = engagement.part_pib()
    assert total > 20 * comptes.depense(engagement.annee), total
    assert engagement.retraites + engagement.actifs == pytest.approx(total, rel=1e-9)
    assert 0.0 < engagement.hors_projection < 0.15 * total, engagement.hors_projection

    # La proposition promet moins, donc elle doit moins.
    assert 0.0 < engagement.part_pib("notionnel_liberal") < total

    ecart = engagement.ecart_pour(engagement.publie)
    assert ecart is not None, "la grille de sensibilité ne couvre pas le publié"
    assert 0.0 < ecart < 0.05, ecart
    # La sensibilité décroît : un taux plus élevé ne peut pas valoir plus.
    valeurs = [valeur for _, valeur in engagement.sensibilite()]
    assert valeurs == sorted(valeurs, reverse=True), valeurs

    cout = TEMOINS_PAR_NOM["cout"]["texte"]
    for valeur in (total, engagement.retraites, engagement.actifs,
                   engagement.part_pib("notionnel_liberal")):
        assert normaliser(g.pourcentage(valeur, decimales=0)) in cout, valeur


@controle("bilan_du_compte_du_depot")
def _(m: Modele):
    """Le bilan du compte à la manière suédoise (action 138, étape 19), tel que
    le modèle le calcule à la dernière année dont le COR publie les réserves :
    le système actuel doit plus que ses cotisations et ses réserves ne portent,
    son ratio d'équilibre est sous un ; la proposition, qui promet moins, doit
    moins et porte mieux ce qu'elle doit. La page écrit les deux ratios et les
    deux dettes."""
    from retraite_notionnelle.bilan_compte import Reserves, bilans_gardes

    annee = Reserves.charger(m.base.racine_donnees).derniere_annee()
    bilans = bilans_gardes(m.contexte, annee, list(pages.SCENARIOS_MONTRES))
    actuel, proposition = bilans["actuel"], bilans["notionnel_liberal"]
    assert actuel.ratio_equilibre < 1.0, actuel.ratio_equilibre
    assert proposition.dette < actuel.dette
    assert proposition.ratio_equilibre > actuel.ratio_equilibre

    cout = TEMOINS_PAR_NOM["cout"]["texte"]
    for bilan in (actuel, proposition):
        assert normaliser(f"{g.pourcentage(bilan.dette, decimales=0)} du PIB") in cout
        assert normaliser(g.nombre(bilan.ratio_equilibre, 2)) in cout


@controle("d_autres_cotisent_pour_qui_ne_travaille_pas")
def _(m: Modele):
    """La branche famille et le fonds de solidarité cotisent, chaque année
    connue : la recette en reste aux comptes, et les années d'un parent au foyer
    y portent ce que la branche famille verse pour lui."""
    comptes = m.contexte.comptes()
    for annee in range(2011, comptes.derniere_annee_observee + 1):
        for poste in ("cnaf_avpf", "fsv_cotisations"):
            assert comptes.transfert(poste, annee) > 0, (poste, annee)
    postes = m.observe.postes_ressources("notionnel_retroactif")
    assert _proche(postes["transferts_famille"],
                   comptes.versement_ligne(m.observe.annee, "cnaf_avpf"))
    assert _proche(postes["transferts_chomage"], m.observe.versements["chomage"])
    assert _proche(postes["impots_solidarite"],
                   comptes.versement_ligne(m.observe.annee, "fsv_cotisations"))
    au_foyer = m.simuler_requete(interruptions="2035:2037:education_enfant")
    absences = {ligne.annee for ligne in au_foyer.carriere.lignes if ligne.revenu_avpf > 0}
    assert absences == {2035, 2036, 2037}
    for cle in ("notionnel_retroactif", "notionnel_retroactif_employeur",
                "notionnel_liberal"):
        payees = {ligne.annee: ligne for ligne in getattr(au_foyer, cle).compte.cotisations
                  if ligne.verse_par_un_tiers > 0}
        assert absences == set(payees), cle
        assert all(_proche(ligne.cotisation, ligne.verse_par_un_tiers)
                   for ligne in payees.values()), cle


@controle("cotisations_des_tiers_datees")
def _(m: Modele):
    """Un chômeur de 1993 et un malade de 2009 ne reçoivent rien, ceux de 1994 et
    de 2011 une cotisation : la table datée des textes, `cotisations_de_tiers.csv`."""
    for motif, sans, avec in (("chomage_indemnise", 1993, 1994), ("maladie", 2009, 2011)):
        compte = m.simuler_requete(
            naissance="1960", interruptions=f"{sans}:{avec}:{motif}",
        ).notionnel_retroactif_employeur.compte
        verse = {ligne.annee: ligne.verse_par_un_tiers for ligne in compte.cotisations}
        assert verse[sans] == 0.0, motif
        assert verse[avec] > 0.0, motif


@controle("systeme_2_ne_porte_que_la_part_salariale")
def _(m: Modele):
    """Le système 3 est le système 2 plus la part patronale, et coûte plus : la
    règle qui revalorise les deux comptes est la même."""
    une, deux = m.defaut.notionnel_retroactif.compte, m.defaut.notionnel_retroactif_employeur.compte
    for seule, entiere in zip(une.cotisations, deux.cotisations, strict=True):
        assert seule.annee == entiere.annee
        assert _proche(seule.cotisation, entiere.cotisation - entiere.part_employeur)
    assert m.cout.cumul("notionnel_retroactif") < m.cout.cumul(
        "notionnel_retroactif_employeur") < m.cout.cumul("actuel")


@controle("systemes_theoriques_accumulent_une_reserve")
def _(m: Modele):
    cout = TEMOINS_PAR_NOM["cout"]["texte"]
    for scenario in ("notionnel_retroactif", "notionnel_retroactif_employeur"):
        stock = m.cout.dette.horizon(scenario)
        assert stock < 0, (scenario, stock)
        assert normaliser(g.pourcentage(-stock, decimales=0)) in cout


@controle("deficit_se_creuse")
def _(m: Modele):
    """Le solde du système actuel se creuse, et les pages écrivent ses nombres."""
    assert m.horizon.solde("actuel") < m.observe.solde("actuel") < 0
    risque = TEMOINS_PAR_NOM["risque"]["texte"]
    for annee in (2030, 2045, m.solde.derniere_annee):
        ligne = m.solde.annee(annee)
        # La page écrit ces soldes en POINTS de PIB, sans le signe pour cent :
        # « −0,2 point de PIB en 2030, −0,9 en 2045 et −2,4 en 2070 ».
        points = normaliser(g.nombre(abs(ligne.solde("actuel")) * 100, 1))
        assert points in risque, (annee, points)


@controle("deficit_observe_de_l_ordre_du_pas")
def _(m: Modele):
    assert 0.0005 < abs(m.observe.solde("actuel")) < 0.01


@controle("part_de_l_impot_doublee")
def _(m: Modele):
    comptes = m.contexte.comptes()
    debut, fin = comptes.premiere_annee_ventilee, comptes.derniere_annee_ventilee
    assert fin - debut >= 18
    portage = site().contexte.comptes()
    rapport = portage.part_groupe("impots", fin) / portage.part_groupe("impots", debut)
    assert 1.7 <= rapport <= 2.5


@controle("chaque_euro_a_sa_caisse")
def _(m: Modele):
    """Dans la proposition, chaque recette a UNE caisse, et une seule.

    Et cela À CHAQUE ANNÉE que la carte des flux propose : le lecteur choisit
    la sienne, de la bascule à l'horizon, et la phrase doit tenir sur toutes.
    """
    annees = pages._annees_flux(site().contexte.cout().solde, m.base.annee_bascule)
    assert annees[0] == m.base.annee_bascule and annees[-1] == m.solde.derniere_annee
    # Le budget de l'État n'entre plus au régime unique, sous aucune forme :
    # ni impôt affecté, ni contribution d'équilibre, ni subvention. Le système
    # actuel, lui, encaisse les trois. Depuis le 23 septembre 2026, la TVA à
    # taux unique y entre : un impôt affecté à sa caisse, qui n'est pas le
    # budget de l'État. Depuis le 9 novembre, de même, la part de TVA qui va
    # déjà aux retraites et un point de taxe sur la valeur du terrain
    # (décisions 79 à 81 du programme), et rien d'autre des impôts affectés.
    budget = ("impots_et_taxes", "contribution_equilibre_etat", "subventions_equilibre")
    libelles = lambda caisse: {noeud.libelle for noeud in caisse.sources}
    for annee in annees:
        compte = pages._compte_flux(site().contexte, annee)
        ligne = compte.ligne
        assert ligne.recette_par_assiette, (annee, "le taux unique doit s'appliquer")
        proposition = ligne.postes_ressources("notionnel_liberal")
        actuel = ligne.postes_ressources("actuel")
        for code in budget:
            impots = (proposition["impots_tva"] + proposition["impots_tva_gardee"]
                      + proposition["impots_lvt"]) if code == "impots_et_taxes" else 0.0
            assert _proche(proposition[code], impots), (annee, code)
            assert actuel[code] > 0.0, (annee, code)
        # Ce qui reste au régime unique : les cotisations au taux unique, et
        # deux lignes qui ne viennent pas de l'impôt.
        assert proposition["cotisations"] > 0.0, annee
        # L'impôt paie la garantie HORS du compte du régime : elle n'est pas
        # dans sa dépense, qui n'est faite que de pensions.
        depenses = ligne.postes_depenses("notionnel_liberal")
        assert compte.garantie > 0.0, annee
        assert _proche(depenses["droits_directs"] + depenses["droits_derives"],
                       ligne.depense("notionnel_liberal")), annee
        # Le pilier est placé à part : sa recette n'est pas une ressource du
        # régime.
        assert compte.capitalise > 0.0, annee
        # Et la carte le dessine ainsi : aucun ruban d'« impôts » n'entre au
        # régime unique, quand il en entre un aux régimes d'aujourd'hui ; la
        # TVA à taux unique y entre sous son nom, comme le terrain.
        pib = compte.pib
        payeurs = libelles(pages._caisse_flux(ligne, pib, "notionnel_liberal", "", "C"))
        assert "Impôts" not in payeurs, annee
        assert ("TVA" in payeurs) == (ligne.tva_de("notionnel_liberal") > 0.0), annee
        assert ("Taxe sur le terrain" in payeurs) == (proposition["impots_lvt"] > 0.0), annee
        assert "Impôts" in libelles(pages._caisse_flux(ligne, pib, "actuel", "", "C")), annee


@controle("depense_totale_et_repartition")
def _(m: Modele):
    depenses = m.contexte.depenses()
    derniere = depenses.derniere_annee
    assert depenses.depense(derniere) > depenses.repartition(derniere) > 0


@controle("transferts_ensemble_somme")
def _(m: Modele):
    comptes = m.contexte.comptes()
    annee = min(comptes.derniere_annee_transferts, m.solde.derniere_annee_observee)
    for organisme in ORGANISMES:
        postes = [p.code for p in POSTES_TRANSFERTS if p.organisme == organisme.code]
        assert postes
        assert _proche(comptes.transfert_organisme(organisme.code, annee),
                       sum(comptes.transfert(code, annee) for code in postes))


@controle("retrait_des_transferts")
def _(m: Modele):
    ligne = m.observe
    comptes = m.contexte.comptes()
    assert _proche(ligne.retrait, sum(comptes.versement_ligne(ligne.annee, code)
                                      for code in ("cnaf_majorations", "fsv_prestations")))
    assert _proche(ligne.ressources_de("notionnel_retroactif"), ligne.ressources - ligne.retrait)
    assert m.sim.regime_fusionne.avantages_non_contributifs == ()


@controle("projection_s_ecarte_du_cor")
def _(m: Modele):
    # Le contrôle de la page suit les cohortes qui servent à sa part de PIB.
    # Les ratios annuels du bilan restent vérifiés séparément.
    avenir = m.cout_compare.avenir
    debut, fin = avenir.premiere_annee_projetee, avenir.derniere_annee
    comptes = m.contexte.comptes()

    def part(ligne):
        return ligne.base_modele / ligne.coefficient_constants / ligne.pib

    ecart = (part(avenir.annee(fin)) / part(avenir.annee(debut))
             / (comptes.depense(fin) / comptes.depense(debut)))
    comparees = avenir.parts_pib_champ_cor(comptes)
    facteur = avenir.facteur_perimetre_cor(comptes)
    assert facteur * part(avenir.annee(debut)) < comptes.depense(debut)
    assert -0.02 < 100 * (comparees[debut] - comptes.depense(debut)) < 0
    assert comparees[2040] > comptes.depense(2040)
    assert comparees[fin] > comptes.depense(fin)
    pic = max(comparees, key=lambda a: abs(comparees[a] - comptes.depense(a)))
    assert pic == 2039
    assert 0.3 < 100 * (comparees[pic] - comptes.depense(pic)) < 0.4
    service = avenir.rapport_service
    assert _proche(comparees[fin] / comparees[debut],
                   part(avenir.annee(fin)) * service[fin]
                   / (part(avenir.annee(debut)) * service[debut]))
    # Le bilan et sa borne haute utilisent toujours la convention annuelle.
    assert abs(ecart - 1.0) < 0.005
    assert _proche(ecart, avenir.annee(fin).derive)
    assert min(ligne.derive for ligne in avenir.projetees()) < 1.0
    tetes, pension = avenir.decomposition_service(debut)[fin]
    ligne, origine = avenir.annee(fin), avenir.annee(debut)
    assert _proche(tetes * pension * ligne.salaire_reel / origine.salaire_reel,
                   (ligne.base_modele * service[fin] / ligne.facteur_reversion)
                   / (origine.base_modele * service[debut] / origine.facteur_reversion))
    decomposition = comptes.decomposition
    assert abs(tetes / decomposition.indice_croissance(
        "retraites", avenir.premiere_annee_projetee, avenir.derniere_annee) - 1) < 0.03
    assert pension > 0.01 + decomposition.indice(
        "pension_relative", "ensemble", avenir.premiere_annee_projetee, avenir.derniere_annee)


@controle("fourchette_basse_est_la_page")
def _(m: Modele):
    # La colonne « écart partagé » est le bilan de la page, sans dérive.
    for ligne in m.solde.annees:
        assert ligne.rapports == m.cout.avenir.annee(ligne.annee).rapports


@controle("fourchette_haute_derive")
def _(m: Modele):
    haut = m.cout.solde_derive
    for ligne, basse in zip(haut.annees, m.solde.annees):
        derive = m.cout.avenir.annee(ligne.annee).derive
        assert _proche(ligne.rapports["notionnel_liberal"],
                       basse.rapports["notionnel_liberal"] * derive)
        assert _proche(ligne.solde("actuel"), basse.solde("actuel"))


@controle("fourchette_deux_lectures")
def _(m: Modele):
    # Le modèle croise le COR à l'horizon : la dépense finale et le coefficient n'y bougent pas
    # d'un demi-centième, dans un sens ou dans l'autre. Le cumul porte sur tous les exercices.
    scenario = "notionnel_liberal"
    haut = m.cout.solde_derive
    debut, fin = m.solde.premiere_annee_projetee, m.solde.derniere_annee
    horizon = m.cout.avenir.annee(fin)
    assert horizon.part_pib_derive(scenario) == pytest.approx(
        horizon.part_pib(scenario), rel=0.005)
    assert haut.annee(haut.derniere_annee).coefficient(scenario) == pytest.approx(
        m.horizon.coefficient(scenario), rel=0.005)
    assert (haut.solde_moyen(scenario, debut, haut.derniere_annee)
            > m.solde.solde_moyen(scenario, debut, fin))
    assert m.cout.dette_derive.horizon(scenario) < m.cout.dette.horizon(scenario)


@controle("leviers_du_cor")
def _(m: Modele):
    # Le classeur du COR (figure 2.24) donne, chaque année, la trajectoire
    # spontanée de chaque levier et son niveau d'équilibre ; le levier est leur
    # écart, ou leur rapport pour la pension. Les écarts du 19 octobre 2026 :
    # 0,05 an, 0,07 point de taux et 0,7 point de pension au plus.
    from retraite_notionnelle.leviers import leviers_du_modele

    cor = json.loads((RACINE / "tests" / "temoins" / "cor_leviers_2026.json").read_text(
        encoding="utf-8"))["leviers"]
    annuels = leviers_du_modele(m.base, "actuel").annuels
    for annee in range(2030, 2071):
        cle, modele = str(annee), annuels[annee]
        age = cor["age"]["equilibre"][cle] - cor["age"]["spontane"][cle]
        taux = (cor["taux_prelevement"]["equilibre"][cle]
                - cor["taux_prelevement"]["spontane"][cle])
        pension = (cor["pension_relative"]["equilibre"][cle]
                   / cor["pension_relative"]["spontane"][cle] - 1.0)
        assert abs(modele.pension - pension) < 0.01, (annee, modele.pension, pension)
        assert abs(modele.prelevement - taux) < 0.001, (annee, modele.prelevement, taux)
        assert abs(modele.age - age) < 0.1, (annee, modele.age, age)


@controle("trajectoire_du_cor")
def _(m: Modele):
    comptes = m.contexte.comptes()
    for ligne in m.cout.avenir.projetees():
        assert _proche(ligne.part_pib("actuel"), comptes.depense(ligne.annee))


@controle("projection_du_cor")
def _(m: Modele):
    assert m.base.scenario_projection == "cor_reference"


@controle("dix_huit_pour_cent_de_l_assiette")
def _(m: Modele):
    ligne = m.horizon
    assert m.base.taux_cotisation_liberal == 0.18
    assert ligne.recette_par_assiette and ligne.taux_liberal == 0.18
    # L'assiette mesurée, élargie de ce que l'âge légal fait cotiser en plus. Ce
    # qu'une caisse encore à part prélève au-delà de 18 % a sa ligne à lui.
    postes = ligne.postes_ressources("notionnel_liberal")
    assert _proche(postes["cotisations"] - postes["cotisations_au_dela"],
                   ligne.ressources * ligne.taux_liberal / ligne.taux_prelevement
                   * ligne.facteur_assiette)
    assert 0.0 < postes["cotisations_au_dela"] < 0.02 * postes["cotisations"]


@controle("autre_convention_de_recette")
def _(m: Modele):
    """L'autre lecture est plus GÉNÉREUSE, et d'environ deux tiers de point de
    PIB : elle n'a jamais retiré la part de TVA des retraites, que la convention
    retenue a gardée du 9 novembre au 31 décembre 2026, et que l'État reprend
    depuis dès la bascule (décision 155) ; l'écart n'était que d'un quart de point
    entre-temps. Les deux reçoivent le point de taxe sur la valeur du terrain, et
    ce que les caisses encore à part prélèvent au-delà de 18 %.

    Le contrôle le plus cher du fichier : il recalcule le coût agrégé sous
    l'autre convention. Il le vaut — la note affirmait le contraire, « plus
    sévère d'un point de PIB », jusqu'au 20 septembre 2026, et la convention
    retenue est justement celle qui ne reconduit ni les impôts affectés ni les
    subventions d'équilibre.
    """
    solde, autre = m.solde, m.cout_convention_rapport.solde
    debut, fin = solde.premiere_annee_projetee, solde.derniere_annee
    ecart = (autre.solde_moyen("notionnel_liberal", debut, fin)
             - solde.solde_moyen("notionnel_liberal", debut, fin))
    assert 0.006 <= ecart <= 0.0075, ecart


@controle("postes_somment_aux_totaux")
def _(m: Modele):
    recettes = [code for code, _, rang in pages.LIGNES_RECETTES if rang == "poste"]
    depenses = [code for code, _, rang in pages.LIGNES_DEPENSES if rang == "poste"]
    for ligne in (m.observe, m.horizon):
        for scenario in ("actuel", "notionnel_liberal"):
            postes = ligne.postes_ressources(scenario)
            assert _proche(sum(postes[code] for code in recettes),
                           ligne.ressources_de(scenario), 1e-4)
            postes = ligne.postes_depenses(scenario)
            assert _proche(sum(postes[code] for code in depenses),
                           ligne.depense(scenario), 1e-4)


@controle("trois_postes_disparaissent")
def _(m: Modele):
    """Les trois postes du système actuel ne sont pas reconduits. Le poste des
    impôts affectés ne porte, pour la proposition, que son point de taxe sur la
    valeur du terrain (décisions 80, 81 et 155 du programme), et ce que les
    variantes y ajoutent, la TVA à taux unique ou la part de TVA gardée."""
    ligne = m.horizon
    disparus = ("contribution_equilibre_etat", "subventions_equilibre", "impots_et_taxes")
    proposition = ligne.postes_ressources("notionnel_liberal")
    actuel = ligne.postes_ressources("actuel")
    assert proposition["contribution_equilibre_etat"] == 0.0
    assert proposition["subventions_equilibre"] == 0.0
    assert _proche(proposition["impots_et_taxes"], _impots_de_la_proposition(proposition))
    assert _proche(proposition["impots_autres"], 0.0)
    assert proposition["impots_solidarite"] == 0.0
    assert all(actuel[code] > 0 for code in disparus)
    assert actuel["impots_tva"] == 0.0
    assert actuel["impots_tva_gardee"] == 0.0 and actuel["impots_lvt"] == 0.0


def _impots_de_la_proposition(postes) -> float:
    """Ce que la proposition porte au poste des impôts : le point de LVT, et sous
    les variantes la TVA à taux unique ou la part de TVA gardée."""
    return postes["impots_tva"] + postes["impots_tva_gardee"] + postes["impots_lvt"]


@controle("recettes_trois_reactions")
def _(m: Modele):
    ligne = m.horizon
    assert m.observe.retrait > 0 and ligne.recette_par_assiette
    disparus = ("contribution_equilibre_etat", "subventions_equilibre", "impots_et_taxes")
    postes = ligne.postes_ressources("notionnel_liberal")
    # Le poste des impôts ne porte plus que la TVA à taux unique, qui n'est
    # pas une ressource reconduite mais ajoutée — et rien depuis que la
    # proposition ne réforme plus la TVA, le 24 septembre 2026.
    assert all(postes[code] == 0.0 for code in disparus[:2])
    assert _proche(postes["impots_et_taxes"], _impots_de_la_proposition(postes))
    # La quatrième réaction : l'âge légal élargit l'assiette, après la bascule
    # et pas avant.
    assert ligne.facteur_assiette > 1.0
    assert all(l.facteur_assiette == 1.0 for l in m.solde.annees
               if l.annee < m.base.annee_bascule)
    # « Trois postes : 27 % des ressources en 2024, 29 % en 2070 » — la prose
    # écrit ces deux parts en toutes lettres ; elles ne doivent pas dériver.
    for annee, attendu in ((2024, 0.27), (2070, 0.29)):
        parts = m.solde.annee(annee).parts
        part = sum(parts[code] for code in disparus)
        assert abs(part - attendu) <= 0.015, (annee, part)


@controle("pas_d_elasticite_d_assiette")
def _(m: Modele):
    assert not any("elasticit" in nom for nom in _champs(Parametres))


@controle("pas_de_parametre_de_couverture")
def _(m: Modele):
    assert not any("couverture" in nom for nom in _champs(Parametres))


@controle("effectifs_de_caisse_se_recoupent")
def _(m: Modele):
    effectifs = m.sim.effectifs
    annee = effectifs.serie("tous_regimes").derniere_annee
    tous = effectifs.effectif("tous_regimes", annee)
    somme = sum(effectifs.effectif(c, annee) for c in effectifs.caisses() if c != "tous_regimes")
    assert somme > tous > 0


@controle("reconstitution_mince_avant_1975")
def _(m: Modele):
    assert m.base.annee_debut_repartition == 1941
    lignes = m.cout.annees
    assert lignes[0].pensionnes * 2 < lignes[-1].pensionnes


@controle("pas_des_generations")
def _(m: Modele):
    """La grille du COÛT va de cinq en cinq — celle des cas types, de dix en dix."""
    generations = m.cout.generations
    assert {b - a for a, b in zip(generations, generations[1:])} == {5}
    assert len(generations) > len(GENERATIONS)


@controle("trois_leviers_du_meme_manque")
def _(m: Modele):
    """Les trois façons de combler le manque d'une année disent la même taille.

    La page en affiche trois — rogner les pensions, lever sur l'assiette,
    emprunter — et la phrase qu'elle met en gras promet qu'aucune n'est une
    prévision, c'est-à-dire qu'elles ne se distinguent que par l'unité. Si
    elles cessaient de se déduire l'une de l'autre, la page chiffrerait trois
    écarts différents sous un seul mot.
    """
    part = financer(m.solde, m.contexte.assiette(), "actuel", 2050,
                    tuple(1.0 for _ in range(20)))
    ligne = m.solde.annee(2050)
    assert part.manque_pib == pytest.approx(-ligne.solde("actuel"), rel=1e-12)
    assert part.manque_pib / ligne.depense("actuel") == pytest.approx(
        1 - part.coefficient_depart, rel=1e-12)
    assert part.points_assiette > part.manque_pib > 0.0
    assert part.hausse_cotisations > 0.0


@controle("bilan_fige_egale_le_modele")
def _(m: Modele):
    """La table que la page lit dit ce que le modèle calcule.

    Le coefficient d'équilibre coûte dix-huit secondes : la page des
    résultats lit une table figée plutôt que de le recalculer chez le lecteur.
    La note que ce contrôle tient dit d'où viennent ces chiffres — et ce
    serait une fausse déclaration si la table s'écartait du modèle.
    """
    bilan = charger_bilan(m.base.racine_donnees)
    assert bilan.premiere_annee == m.solde.premiere_annee
    assert bilan.derniere_annee == m.solde.derniere_annee
    for annee in (bilan.premiere_annee, 2026, 2050, bilan.derniere_annee):
        for scenario in ("actuel", "notionnel_retroactif",
                         "notionnel_retroactif_employeur", "notionnel_liberal"):
            assert bilan.annee(annee).coefficient(scenario) == pytest.approx(
                m.solde.annee(annee).coefficient(scenario), rel=1e-9)


@controle("scenario_6_garde_les_reversions_servies")
def _(m: Modele):
    """La proposition garde les réversions servies à la bascule, et n'en ouvre
    plus : le programme les garde jusqu'à leur extinction (décision 16), au seul
    scénario 6 (décision 28).

    Les phrases du site l'ont démenti du 7 novembre au 31 décembre 2026 : elles
    disaient que la proposition n'en servait aucune.
    """
    assert all(not ligne.reversion_servie for ligne in m.solde.annees)

    def servie(annee, scenario):
        return m.solde.annee(annee).postes_depenses(scenario)["droits_derives"]

    # Toutes avant la bascule ; ensuite de moins en moins, chaque année ; plus
    # rien à l'horizon, quand le système actuel en ouvre toujours.
    bascule, horizon = m.base.annee_bascule, m.solde.derniere_annee
    avant = bascule - 1
    assert servie(avant, "notionnel_liberal") == pytest.approx(servie(avant, "actuel"))
    parts = [servie(annee, "notionnel_liberal") / servie(annee, "actuel")
             for annee in range(avant, horizon + 1)]
    assert all(suivante < part for part, suivante in zip(parts, parts[1:]))
    assert 0.0 < parts[bascule + 4 - avant] < 1.0
    assert parts[-1] < 0.01 and servie(horizon, "actuel") > 0.0
    # Les scénarios 2 à 5, eux, n'en servent aucune.
    for scenario in ("notionnel_retroactif", "notionnel_retroactif_employeur"):
        assert m.solde.annee(bascule + 4).postes_depenses(scenario)[
            "droits_derives"] == pytest.approx(0.0, abs=1e-15), scenario


# .. la cascade : le compte tombe-t-il juste ? ...............................
#
# C'est la propriété qui fait toute la valeur de cette figure : les marches
# somment EXACTEMENT à l'écart des deux totaux, sinon la dernière barre ne
# retombe pas où elle devrait. Le dessin le montre à l'œil, et un écart d'un
# millième s'y verrait mal — d'où ces contrôles, qui refont la somme.


def _somme_cascade(marches) -> float:
    """Ce que les marches déplacent, totaux exclus."""
    return sum(marche.valeur for marche in marches if not marche.total)


def _cascade_de(m: Modele, ligne, base: float, part_reprise: float = 0.0):
    """Les marches d'une année, nommées sous les réglages du modèle."""
    return pages._marches_cascade(
        base, ligne.part_derives, ligne.rapports,
        pages._libelles_cascade(site().contexte, ligne.part_derives, part_reprise,
                                ligne.part_reversion_gardee),
        part_reprise, ligne.part_reversion_gardee,
        m.cout.avenir.annee(ligne.annee).rapport_au_compte)


@controle("cascade_somme_exactement")
def _(m: Modele):
    """Les marches tombent exactement sur la dépense de la proposition, les
    réversions qu'elle garde comprises (décision 16 du programme) : toutes à
    l'année observée, une part de moins en moins grande ensuite. La figure les
    disait supprimées jusqu'au 31 décembre 2026, et sa dernière barre tombait
    court d'autant : 43 milliards en 2025."""
    en_route = m.solde.annee(m.base.annee_bascule + 4)
    for ligne, base in ((m.observe, m.observe.depense_meur("actuel")),
                        (en_route, en_route.depense_meur("actuel")),
                        (m.horizon, m.horizon.depense_meur("actuel"))):
        marches = _cascade_de(m, ligne, base)
        arrivee = (ligne.depense_meur("notionnel_liberal")
                   + ligne.depense_meur(COMPOSANTE_GARANTIE)) / 1000
        assert _proche(base / 1000 + _somme_cascade(marches), arrivee)
        # L'ordre ne change pas le total, et c'est ce que la page affirme :
        # les marches sont additives, non composées.
        assert _proche(_somme_cascade(marches),
                       _somme_cascade(list(reversed(marches))))

    # Et la même chose sur la trajectoire, où toutes les mesures mordent : la
    # garantie y vient NETTE des reprises, qui sont une marche de plus.
    horizon = m.cout.avenir.annee(m.cout.avenir.derniere_annee)
    garantie = horizon.cout_constants(COMPOSANTE_GARANTIE)
    part_reprise = horizon.reprises_constants() / garantie
    assert 0.0 < part_reprise < 1.0
    marches = _cascade_de(m, horizon, horizon.cout_constants("actuel"), part_reprise)
    arrivee = (horizon.cout_constants("notionnel_liberal")
               + horizon.garantie_nette_constants()) / 1000
    depart = horizon.cout_constants("actuel") / 1000
    assert _proche(depart + _somme_cascade(marches), arrivee)


@controle("cascade_cotisation_unique_sans_effet_avant_la_bascule")
def _(m: Modele):
    bascule = m.base.annee_bascule
    assert m.solde.derniere_annee_observee < bascule
    # Ce que la marche vaut à l'année observée : rien, au dixième de milliard
    # que la page écrit près. Aucun retraité de cette année-là n'a acquis un
    # seul droit sous le taux unique.
    # Le libellé se DÉDUIT du réglage, comme l'étiquette de la figure : l'écrire
    # ici en toutes lettres referait l'erreur que la figure ne fait plus.
    nom = pages.MARCHES_SYSTEMES["notionnel_liberal"][0].format(
        **pages._libelles_cascade(site().contexte, m.observe.part_derives, 0.0, 1.0))
    marches = _cascade_de(m, m.observe, m.observe.depense_meur("actuel"))
    taux_unique = next(marche for marche in marches if marche.libelle == nom)
    assert g.signe_cascade(taux_unique.valeur, 1) == g.nombre(0.0, 1)
    # Et ce qu'elle vaut à l'horizon, quand toutes les générations sont passées
    # sous elle : la plus lourde des mesures après le recalcul lui-même.
    horizon = m.cout.avenir.annee(m.cout.avenir.derniere_annee)
    loin = _cascade_de(m, horizon, horizon.cout_constants("actuel"))
    assert next(marche for marche in loin
                if marche.libelle == nom).valeur < -1.0


@controle("cascade_ne_porte_que_la_depense")
def _(m: Modele):
    """Aucune marche ne vient des RESSOURCES, et le total est la dépense."""
    marches = _cascade_de(m, m.observe, m.observe.depense_meur("actuel"))
    depart = m.observe.depense_meur("actuel") / 1000
    assert not _proche(depart, m.observe.ressources_meur() / 1000)
    # La somme rejoint la DÉPENSE de la proposition, jamais son solde : si la
    # cascade portait un côté de recette, elle n'y retomberait pas.
    arrivee = (m.observe.depense_meur("notionnel_liberal")
               + m.observe.depense_meur(COMPOSANTE_GARANTIE)) / 1000
    assert _proche(depart + _somme_cascade(marches), arrivee)
    assert not _proche(arrivee, m.observe.ressources_de("notionnel_liberal")
                       * m.observe.pib / 1000)


@controle("cout_estime")
def _(m: Modele):
    assert m.cout.fiabilite is Fiabilite.ESTIMEE


@controle("fiabilite_des_trois_sources")
def _(m: Modele):
    depenses = m.contexte.depenses()
    assert depenses.fiabilite(depenses.derniere_annee) is Fiabilite.CERTIFIEE
    assert m.contexte.comptes().fiabilite(m.solde.derniere_annee_observee) is Fiabilite.HAUTE
    assert m.cout.fiabilite is Fiabilite.ESTIMEE


@controle("ponderation_par_les_effectifs")
def _(m: Modele):
    cout = m.cout
    assert cout.ponderation == "effectifs"
    assert _proche(sum(cout.poids.values()), 1.0)
    assert _proche(sum(cout.poids_cotisants.values()), 1.0)
    assert cout.poids != cout.poids_cotisants


@controle("capitalisation_hors_du_bilan")
def _(m: Modele):
    ligne = m.horizon
    for scenario in ("actuel", "notionnel_liberal"):
        cles = set(ligne.postes_ressources(scenario)) | set(ligne.postes_depenses(scenario))
        assert not any("capitalis" in cle for cle in cles)
    assert ligne.taux_liberal == m.base.taux_cotisation_liberal


# .. la dette ...................................................................


@controle("impots_abandonnes_partages_en_deux")
def _(m: Modele):
    """La recette abandonnée va moitié aux salaires, moitié à la dette."""
    from retraite_notionnelle.restitution import _restitution

    assert m.base.part_rendue_aux_salaires == 0.5
    restitution = _restitution(m.base.racine_donnees, m.base.part_rendue_aux_salaires,
                               m.base.annee_bascule, m.base.tva_des_retraites_gardee)
    ligne = restitution.annuelle(restitution.derniere_annee)
    assert ligne.poste_abandonne > 0
    assert _proche(ligne.rendu, ligne.poste_abandonne * m.base.part_rendue_aux_salaires)
    assert _proche(ligne.rendu + ligne.eteint_de_dette, ligne.poste_abandonne)
    # La part de TVA des retraites se partage comme le reste : la proposition l'a
    # gardée jusqu'au 31 décembre 2026, et la coupe dès la bascule (décision 155).
    bascule = restitution.annuelle(m.base.annee_bascule)
    assert m.solde.annee(m.base.annee_bascule).tva_gardee == bascule.tva_gardee == 0.0
    # La CTA, supprimée (décision 88), revient aux factures, non au partage.
    assert bascule.cta_supprimee > 0
    assert _proche(bascule.rendu + bascule.eteint_de_dette,
                   restitution.poste_affecte(m.base.annee_bascule) - bascule.cta_supprimee)


@controle("deux_impots_sur_la_remuneration_supprimes")
def _(m: Modele):
    """Les deux impôts assis sur une rémunération sont supprimés, pas rendus par un détour."""
    from retraite_notionnelle.restitution import POSTES_REMUNERATION, _restitution

    codes = {code for code, _ in POSTES_REMUNERATION}
    assert codes == {"taxe_sur_les_salaires", "forfait_social"}
    restitution = _restitution(m.base.racine_donnees, m.base.part_rendue_aux_salaires)
    ligne = restitution.annuelle(restitution.derniere_annee)
    assert 0 < ligne.supprime_sur_la_remuneration < ligne.rendu


@controle("points_de_csg_rendus")
def _(m: Modele):
    """Le solde de la moitié rendue passe par la CSG d'activité, en points d'assiette."""
    from retraite_notionnelle.restitution import _restitution, points_csg_rendus

    restitution = _restitution(m.base.racine_donnees, m.base.part_rendue_aux_salaires,
                               m.base.annee_bascule, m.base.tva_des_retraites_gardee)
    # L'année que la page chiffre : la bascule.
    annee = m.base.annee_bascule
    points = points_csg_rendus(m.base.racine_donnees, annee,
                               m.base.part_rendue_aux_salaires, m.base.annee_bascule,
                               m.base.tva_des_retraites_gardee)
    assert 0.005 < points < 0.02
    assert _proche(points, restitution.annuelle(annee).points_csg)
    attendu = normaliser(f"baisse de {g.nombre(points * 100, 2)} point")
    assert attendu in TEMOINS_PAR_NOM["programme"]["texte"], attendu


@controle("restitution_hors_du_solde")
def _(m: Modele):
    """Le partage ne touche ni les ressources ni les dépenses du bilan."""
    ligne = m.horizon
    for scenario in ("actuel", "notionnel_liberal"):
        cles = set(ligne.postes_ressources(scenario)) | set(ligne.postes_depenses(scenario))
        assert not any("restitution" in cle or "csg" in cle for cle in cles)
    # Le poste des impôts ne porte, pour la proposition, que le point de LVT et
    # ce que les variantes y ajoutent : la restitution concerne ceux qu'elle
    # abandonne.
    postes = ligne.postes_ressources("notionnel_liberal")
    assert _proche(postes["impots_et_taxes"], _impots_de_la_proposition(postes))


@controle("dette_cumule_les_soldes")
def _(m: Modele):
    dette = m.cout.dette
    assert _proche(dette.cumul_soldes("actuel"),
                   -sum(ligne.solde("actuel") for ligne in dette.annees))


@controle("dette_part_de_zero")
def _(m: Modele):
    premiere = m.cout.dette.annees[0]
    for scenario in pages.SCENARIOS_MONTRES:
        assert _proche(premiere.stock(scenario), -premiere.solde(scenario))


@controle("dette_publique_observee")
def _(m: Modele):
    dette = m.cout.dette
    assert dette.dette_publique_observee
    assert _proche(dette.dette_publique_depart,
                   dette.dette_publique_observee[dette.annee_dette_publique])
    assert dette.dette_publique_depart > 0.5


@controle("dette_publique_tenue_a_plat")
def _(m: Modele):
    dette = m.cout.dette
    for scenario in ("actuel", "notionnel_liberal"):
        for annee in range(dette.annee_depart, dette.derniere_annee + 1):
            assert _proche(dette.dette_publique(scenario, annee) - dette.stock(scenario, annee),
                           dette.dette_publique_depart)


@controle("taux_de_la_dette_lu_sur_la_courbe")
def _(m: Modele):
    dette = m.cout.dette
    assert dette.date_courbe == m.sim.courbe_taux.date
    assert all(-0.05 < ligne.taux < 0.15 for ligne in dette.annees)


# .. les avantages non contributifs ..........................................


def _dispositifs(m: Modele):
    return [a for a in m.inventaire.avantages if a.famille != "ecarts_structurels"]


@controle("un_seul_dispositif_a_l_origine")
def _(m: Modele):
    dispositifs = _dispositifs(m)
    premiere = min(a.creation for a in dispositifs)
    assert sum(1 for a in dispositifs if a.creation == premiere) == 1


@controle("part_des_avantages_chiffres_un_cinquieme")
def _(m: Modele):
    derniere = m.avantages.derniere
    assert 0.15 <= derniere.gratuit / derniere.observee <= 0.30


@controle("modele_et_postes_lus_distincts")
def _(m: Modele):
    derniere = m.avantages.derniere
    assert derniere.gratuit_modele < derniere.gratuit
    assert set(m.avantages.lignes_modele) <= set(m.avantages.lignes)


@controle("part_sans_droits_de_la_tranche_1")
def _(m: Modele):
    """Sous le plafond, 38 % du versement n'achète aucun point.

    Le nombre est un rapport de taux publiés, pas une estimation : le taux
    appelé et la contribution d'équilibre général d'un côté, le taux de calcul
    des points de l'autre. La tranche 1 est la seule que paie un salaire sous
    le plafond. « Près de trois fois plus » qu'au régime de base se mesure à
    ce que la cotisation déplafonnée pèse dans ce que ce salaire y verse.
    """
    (tranche,) = [t for t in m.contexte.frontiere().tranches
                  if t.verse_sous_plafond is not None]
    assert tranche.nom == "Tranche 1"
    assert round(tranche.part_sous_plafond, 2) == 0.38
    plafonnee, deplafonnee = (
        charger_serie_annuelle(
            RACINE_DONNEES / "reference" / "regimes" / "taux_cotisation_annuels.csv",
            "valeur", interpolation="escalier",
            filtre={"regime": "regime_general", "mesure": mesure})(2026)
        for mesure in ("taux_plafonne", "taux_deplafonne"))
    base = deplafonnee / (plafonnee + deplafonnee)
    assert 2.5 < tranche.part_sous_plafond / base < 3.0


@controle("assiette_deplafonnee_est_entiere")
def _(m: Modele):
    """La masse est le taux fois TOUTE l'assiette, pas une fraction d'elle.

    C'est l'erreur que la page dénonce, et c'est donc celle qu'il faut
    interdire au calcul : si quelqu'un glissait un jour un facteur — la part
    au-dessus du plafond, une proportion de cadres —, le produit cesserait
    d'être exact et rien ne le dirait.
    """
    annees = m.contexte.frontiere().annees
    assert annees
    for annee in annees:
        assert _proche(annee.total_md, annee.assiette_md * annee.taux, 1e-9)


@controle("cotisations_steriles_sont_un_plancher")
def _(m: Modele):
    """Le total ne porte que le régime général, et la page le dit.

    Deux façons de le vérifier sans rien supposer : l'assiette employée est
    celle du secteur privé, donc strictement inférieure aux salaires bruts des
    comptes nationaux de la même année ; et la complémentaire n'apporte aucune
    masse, seulement des taux.
    """
    frontiere = m.contexte.frontiere()
    nationale = m.contexte.assiette()
    for annee in frontiere.annees:
        brute = nationale.poste("salaires_bruts", annee.annee) / 1000.0
        assert 0.0 < annee.assiette_md < brute
    for tranche in frontiere.tranches:
        assert not hasattr(tranche, "masse_md")


@controle("les_deux_versants_ne_se_soustraient_pas")
def _(m: Modele):
    """Ce qu'on cotise sans rien acquérir n'entre pas dans ce qui est servi.

    La page l'affirme au lecteur ; le contrôle l'exige du code. Les deux
    agrégats sont construits de part et d'autre de la frontière — l'un depuis
    des prestations décomposées, l'autre depuis une assiette et un taux — et
    aucune ligne de l'un ne doit porter le nom d'une ligne de l'autre, sans
    quoi une somme deviendrait possible sans qu'on s'en aperçoive.
    """
    lignes = set(m.avantages.derniere.lignes) | set(m.avantages.lignes_modele)
    assert "frontiere" not in lignes
    assert not (lignes & {"cotisation_deplafonnee", "taux_appel", "ceg", "cet"})


@controle("ecart_de_la_complementaire_a_deux_noms")
def _(m: Modele):
    """L'écart entre ce qu'on verse et ce qu'on acquiert se décompose en deux.

    Le pourcentage d'appel d'abord, qui majore le taux d'acquisition sans rien
    donner de plus, arrondi au centième (accord du 17 novembre 2017, article
    36) ; les deux contributions d'équilibre ensuite, aux taux que lève la
    fiche de paie : la générale sur chaque tranche, et la technique, sur les
    deux, au seul salaire qui dépasse le plafond (article 37). Rien ne reste.
    """
    frontiere = m.contexte.frontiere()
    assert frontiere.pourcentage_appel > 1.0
    paie = charger_contributions_equilibre(RACINE_DONNEES)
    generale, technique = (paie[code].baremes[-1].tranches(cadre=False)
                           for code in ("ceg", "cet"))
    for tranche, ceg in zip(frontiere.tranches, generale, strict=True):
        appele = round(tranche.acquisitif * frontiere.pourcentage_appel, 4)
        assert _proche(tranche.verse_au_dessus, appele + ceg.taux + technique[0].taux)
        if tranche.verse_sous_plafond is not None:
            assert _proche(tranche.verse_sous_plafond, appele + ceg.taux)


@controle("taux_d_appel_rabais_puis_prelevement")
def _(m: Modele):
    """Le pourcentage d'appel de l'Agirc valait 78 % en 1952 : sous 100 %, on
    versait moins que le taux qui achète les points. Passé 100 %, on verse
    plus, et c'est depuis lors un prélèvement sans contrepartie."""
    appels = charger_taux_appel(RACINE_DONNEES)["agirc"]
    rabais = [annee for annee, taux in appels.items() if taux < 1.0]
    prelevement = [annee for annee, taux in appels.items() if taux > 1.0]
    assert min(rabais) == 1952 and appels[1952] == 0.78
    assert max(rabais) < min(prelevement)


@controle("plus_grosse_ligne_lue")
def _(m: Modele):
    lignes = m.avantages.derniere.lignes
    assert max(lignes, key=lignes.get) in LIGNES_LUES


@controle("poste_publie_remplace_le_calcul")
def _(m: Modele):
    derniere = m.avantages.derniere
    communes = set(LIGNES_LUES) & set(m.avantages.lignes_modele)
    assert communes
    for ligne in communes:
        assert not _proche(derniere.lignes[ligne], derniere.modele[ligne], 1e-3)


@controle("fenetre_des_postes_publies")
def _(m: Modele):
    lues = frozenset(LIGNES_LUES) & frozenset(m.avantages.lignes)
    publiees = [a.annee for a in m.avantages.annees if lues <= frozenset(a.lignes)]
    assert publiees
    assert len(publiees) <= 10
    assert publiees[0] > m.avantages.annees[0].annee + 40


@controle("minimum_vieillesse_s_est_eteint")
def _(m: Modele):
    """Il pesait le plus au début de la série, et s'est éteint. Le seuil de
    20 % venait du minimum d'avant 2007 pris au montant de 2006 ramené sur
    les prix, qui le surestimait ; à deux étages, l'AVTS puis l'allocation
    supplémentaire (action 138, étape 6), il fait 14 % de la dépense de 1959,
    depuis que les années d'avant le 1er juillet 1930 ne valident plus rien.

    La page lui donne sa part à lui la première année. Le modèle n'y
    reconstitue avec lui que la pension minimum d'avant 1983, au montant de
    l'AVTS, que la ligne du minimum contributif porte (`droit/completer.py`),
    et, depuis le 20 novembre 2026, les périodes assimilées d'avant 1945, que
    la durée du régime général compte avec les années des assurances
    sociales (R. 351-9), et, depuis le 27 décembre, les années que la SNCF et
    la RATP ajoutent aux services de leurs roulants : moins d'un centième de la
    dépense chacune. Les carrières de 1959, nées avant les assurances sociales,
    sont courtes."""
    premiere = next(a for a in m.avantages.annees if a.observee)
    assert set(premiere.modele) <= {
        "minimum_vieillesse", "minimum_contributif", "periodes_assimilees",
        "bonifications_regimes_speciaux"}
    assert all(premiere.modele["minimum_vieillesse"] > montant
               for ligne, montant in premiere.modele.items() if ligne != "minimum_vieillesse")
    assert premiere.modele.get("periodes_assimilees", 0.0) < 0.01 * premiere.observee
    assert premiere.modele.get("bonifications_regimes_speciaux", 0.0) < 0.01 * premiere.observee
    parts = [(a.annee, a.modele.get("minimum_vieillesse", 0.0) / a.observee)
             for a in m.avantages.annees if a.observee]
    assert parts[0][1] == max(part for _, part in parts)
    assert parts[0][1] > 0.05
    assert parts[-1][1] < 0.01


@controle("des_dispositifs_restent_sans_chiffre")
def _(m: Modele):
    lignes = m.avantages.derniere.lignes
    assert any(not lignes.get(a.ligne_cascade or a.code) for a in m.inventaire.avantages)


@controle("annuites_anticipees_rapportees_au_montant")
def _(m: Modele):
    """Le rapport est compté sur le modèle, et la page écrit ce compte — ou se
    tait quand il n'y a plus de montant à rapporter.

    La seconde branche n'est pas théorique : le contrôle d'isolement de
    `avantages.py` refuse un montant dont le retrait déplacerait aussi la
    proratisation. Il l'accepte pour la catégorie active depuis le
    22 septembre 2026 — la durée requise propre aux emplois classés est l'un de
    ses effets (`DUREE_REQUISE_EST_L_AVANTAGE`) —, mais le garde-fou vaut pour
    les autres. Le jour où il ne resterait plus de montant, ce contrôle
    exigera le silence plutôt qu'un rapport que rien ne calcule.
    """
    derniere = m.avantages.derniere
    montant = sum(derniere.lignes.get(ligne, 0.0) for ligne in m.avantages.lignes_modele
                  if m.inventaire.famille_de_ligne(ligne) == "age_et_bonifications")
    texte = TEMOINS_PAR_NOM["avantages"]["texte"]
    assert derniere.anticipee > 0
    if montant <= 0:
        assert "fois ce que les mêmes dispositifs ajoutent" not in texte
        return
    assert derniere.anticipee > montant
    attendu = f"soit {g.nombre(derniere.anticipee / montant, 0)} fois"
    assert attendu in texte


@controle("decote_plafonnee_a_vingt_trimestres")
def _(m: Modele):
    assert liquider._coefficient_anticipation(20, 20) is not None
    assert liquider._coefficient_anticipation(21, 20) is None


@controle("ecarts_structurels_hors_comptage")
def _(m: Modele):
    inventaire = m.inventaire
    assert len(inventaire.par_famille("ecarts_structurels")) == 3
    assert inventaire.familles[-1].code == "ecarts_structurels"


@controle("etalon_applique_les_avantages")
def _(m: Modele):
    etats = {a.code: a.etat_modele for a in m.inventaire.avantages}
    for code in ("avpf", "majoration_duree_assurance", "minimum_contributif",
                 "minimum_garanti", "surcote_parentale", "majoration_enfants",
                 "minimum_vieillesse"):
        assert etats[code] == "chiffre", code


# .. la méthode : l'indexation ..............................................


def _salarie_moyen(m: Modele, naissance: int, depart: int, **reglages):
    """Un salarié moyen du privé, au travail depuis ses 21 ans."""
    return m.simuler_requete(
        unite_revenu="moyen", salaire="1", statut="salarie_prive_non_cadre",
        naissance=f"{naissance}-01-01", debut=f"{naissance + 21}-01-01",
        liquidation=f"{naissance + depart}-01-01", **reglages)


@controle("ce_qui_entre_au_compte_pese_le_plus")
def _(m: Modele):
    """Une part ou les deux, puis la règle : les trois écarts que la page écrit."""
    def baisse(scenario, regle="masse_salariale"):
        return -_salarie_moyen(m, 1975, 64, indexation=regle).variation(scenario)

    une_part = baisse("notionnel_retroactif")
    les_deux = baisse("notionnel_retroactif_employeur")
    par_regle = {regle.value: baisse("notionnel_retroactif_employeur", regle.value)
                 for regle in ModeIndexation}
    la_plus_severe = max(par_regle.values())
    assert la_plus_severe == par_regle["triple_lock_inverse"]
    assert une_part - les_deux > la_plus_severe - les_deux > 0
    methode = TEMOINS_PAR_NOM["methode"]["texte"]
    for ecart in (une_part, les_deux, la_plus_severe):
        assert normaliser(g.pourcentage(ecart, decimales=0)) in methode, ecart


@controle("l_inflation_depasse_la_productivite_deux_annees_sur_trois")
def _(m: Modele):
    """Ce qui rend le triple lock inversé si sévère : son terme réel l'emporte
    chaque année où les prix montent plus vite que la productivité."""
    macro = m.contexte.simulateur().macro
    annees = range(1945, 1986)
    severes = [annee for annee in annees
               if macro.inflation(annee) > macro.productivite(annee)]
    assert 0.6 < len(severes) / len(annees) < 0.72, len(severes)


@controle("la_masse_salariale_reduit_l_ecart")
def _(m: Modele):
    for naissance in range(1930, 2001, 10):
        for scenario in ("notionnel_retroactif", "notionnel_retroactif_employeur"):
            retenue, pratiquee = (
                _salarie_moyen(m, naissance, 64, indexation=regle).variation(scenario)
                for regle in ("masse_salariale", "revalorisation_portee_au_compte"))
            assert retenue > pratiquee, (naissance, scenario)


@controle("triple_lock_est_un_minimum")
def _(m: Modele):
    triple = replace(m.base, mode_indexation=ModeIndexation.TRIPLE_LOCK_INVERSE,
                     lissage_indexation=1)
    for annee in (1975, 1995, 2015):
        taux, inflation, salaire_moyen, productivite = du_portage(
            "indexation.taux", annee, parametres=triple)
        assert _proche(taux, min(inflation, salaire_moyen, productivite))


@controle("revalorisation_pratiquee_pres_de_cinq_fois_les_prix")
def _(m: Modele):
    rapport = m.cumuls["Revalorisation réellement pratiquée"] / m.cumuls["Indexation sur les prix"]
    assert 4 < rapport < 6


@controle("masse_salariale_onze_fois_les_prix")
def _(m: Modele):
    rapport = (m.cumuls["Masse salariale (règle d'équilibre)"]
               / m.cumuls["Indexation sur les prix"])
    assert 9 < rapport < 13


@controle("lissage_absorbe_la_loterie")
def _(m: Modele):
    coefficients = {}
    for lissage in (1, 5):
        lisse = replace(m.base, mode_indexation=ModeIndexation.PIB_NOMINAL,
                        lissage_indexation=lissage)
        for arrivee in (2019, 2020):
            coefficients[lissage, arrivee] = du_portage(
                "indexation.coefficient", 1980, arrivee, parametres=lisse)
    assert coefficients[1, 2020] < coefficients[1, 2019]
    assert coefficients[5, 2020] >= coefficients[5, 2019]


@controle("montants_au_net_ou_au_brut")
def _(m: Modele):
    """Le pied affirme que le lecteur choisit son unité : les deux existent.

    Il affirmait « Les montants sont bruts » alors que le défaut était le NET
    depuis la bascule, et rien ne tenait la phrase : elle était fausse en bas
    de chaque page, y compris celles qu'on projette. Ce contrôle exige les
    deux modes, le net par défaut et en tête — ce que la personne touche,
    depuis le 5 novembre 2026, le brut de l'estimation officielle restant à
    un clic —, et une conversion qui fasse bien descendre un brut vers un net.
    """
    saisie = module("saisie")
    assert [code for code, _ in saisie.MODES_MONTANT] == ["net", "brut"]
    assert saisie.DEFAUTS["montants"] == "net"
    assert saisie.Saisie({"montants": "net"}).en_net
    assert not saisie.Saisie({"montants": "brut"}).en_net
    pensions = charger_prelevements(m.contexte.base.racine_donnees).pensions
    assert 0.0 < pensions.taux_total < 0.2
    assert pensions.net(1_000.0) < 1_000.0
    assert _proche(pensions.brut(pensions.net(1_000.0)), 1_000.0)


@controle("series_macro_certifiees")
def _(m: Modele):
    macro = m.sim.macro
    for serie in (macro.inflation, macro.salaire_moyen, macro.productivite):
        assert all(serie.brut(annee).fiabilite is Fiabilite.CERTIFIEE
                   for annee in range(1950, 2026)), serie.nom


# .. le relevé de carrière déposé .............................................


@controle("le_releve_depose_devient_la_carriere")
def _(m: Modele):
    """Un relevé déposé donne une carrière que le simulateur calcule.

    La promesse du formulaire est celle-là et pas une autre : on pose le
    document, la carrière s'écrit. Le contrôle la refait de bout en bout — les
    lignes du relevé, la saisie qu'elles rendent, la page qui la calcule — sur
    un relevé à la forme de ceux des caisses.
    """
    from retraite_notionnelle.web.site import module, rendre

    # Le lecteur du relevé est celui du site, que node fait tourner.
    lecteur = module("releve-lu")
    lecture = lecteur.lire_releve([
        "Relevé de carrière",
        "Régime général",
        "Année Employeur Revenu Trimestres retenus",
        "2010 SOCIETE 29 500 4",
        "2011 SOCIETE 30 100 4",
    ])
    assert [ligne.annee for ligne in lecture.lignes] == [2010, 2011]
    parametres = lecteur.parametres_de(lecture)
    assert parametres["releve"].startswith("2010:salarie_prive_non_cadre:29500:4")
    _, corps = rendre("/simuler", {
        "naissance": "1985-01-01", "depart": "2050-01-01",
        "releve": parametres["releve"],
    })
    assert 'class="erreur"' not in corps


#: Tout ce qui ferait sortir un octet de la page. Les formes sont celles d'un
#: APPEL — « fetch( », « new WebSocket » — et non le mot seul : les
#: commentaires de ces fichiers citent `scripts/fetch/lecture_pdf.py`, qui est
#: un chemin et non une requête.
SORTIES = ("fetch(", "XMLHttpRequest", "sendBeacon(", "new WebSocket",
           "new EventSource", "new Image(", "location.href =", ".submit(",
           "import(\"http", "src =")


def _sans_commentaires(source: str) -> str:
    """Le code seul : un commentaire peut nommer ce que le code s'interdit."""
    sans_blocs = re.sub(r"/\*.*?\*/", " ", source, flags=re.S)
    return "\n".join(ligne for ligne in sans_blocs.splitlines()
                      if not ligne.lstrip().startswith(("//", "*")))


@controle("le_releve_ne_quitte_pas_la_page")
def _(m: Modele):
    """Le fichier déposé est lu sur place, et rien ne l'envoie nulle part.

    C'est la phrase la plus engageante du formulaire, et la seule qu'un lecteur
    ne peut pas vérifier lui-même : un relevé de carrière est le document le
    plus personnel qu'une administration française délivre. Le contrôle lit
    donc le code qui le manipule — les deux modules de lecture, le relevé des
    droits qui convertit ses points en revenus, et la section du dépôt dans le
    routeur, `moteur/js/routeur.js` — et refuse tout ce qui ouvrirait une
    connexion. Il refuse
    aussi un `name` sur le champ de fichier : un formulaire en GET porterait
    sinon le nom du fichier dans l'adresse.
    """
    routeur = (RACINE / "moteur" / "js" / "routeur.js").read_text(encoding="utf-8")
    debut = routeur.index("// -- le relevé de carrière déposé")
    depot = routeur[debut:routeur.index("// -- navigation", debut)]
    sources = {"routeur.js (dépôt)": depot}
    for nom in ("lecture-pdf.js", "releve-lu.js", "droit/releve.js"):
        sources[nom] = (RACINE / "moteur" / "js" / nom).read_text(encoding="utf-8")
    for nom, source in sources.items():
        code = _sans_commentaires(source)
        for sortie in SORTIES:
            assert sortie not in code, f"{nom} : « {sortie} » y ouvrirait une sortie"

    corps = next(temoin["corps"] for temoin in TEMOINS_PAR_NOM.values()
                 if temoin["chemin"] == "/simuler")
    champ = re.search(r'<input type="file"[^>]*>', corps)
    assert champ is not None, "le champ de dépôt a disparu du formulaire"
    assert "name=" not in champ.group(0), (
        "le champ de fichier porte un `name` : son nom partirait dans l'adresse"
    )


# -- les tests ----------------------------------------------------------------


def _etats_des_actions() -> dict[int, str]:
    """Le numéro et l'état de chaque action de la feuille de route, qu'elle
    soit ouverte, dans la feuille, ou close, dans son archive."""
    motif = re.compile(r"^### (\d+)\. .* — `([^`]+)`\s*$", re.M)
    return {int(numero): etat
            for fichier in (ARCHIVE_DE_LA_FEUILLE, FEUILLE_DE_ROUTE)
            for numero, etat in motif.findall(fichier.read_text(encoding="utf-8"))}


def test_le_catalogue_est_bien_forme():
    assert AFFIRMATIONS, "catalogue vide"
    assert len(PAR_ID) == len(AFFIRMATIONS), "identifiants en double"
    actions = _etats_des_actions()
    chemins = set(TITRES) | {"*"} | {f"neutre:{route}" for route in TITRES}
    for entree in AFFIRMATIONS:
        ident = entree["id"]
        assert entree["etat"] in ETATS, ident
        assert set(pages_de(entree)) <= chemins, (ident, entree["page"])
        assert len(entree["extrait"]) >= LONGUEUR_MINIMALE_EXTRAIT, ident
        assert entree.get("porte"), ident
        if entree["etat"] == "sans_portee":
            assert "controle" not in entree and "action" not in entree, ident
            continue
        if entree["etat"] == "hors_modele":
            assert "controle" not in entree and "action" not in entree, ident
            assert entree.get("source"), ident
            continue
        assert entree["controle"] in CONTROLES, (ident, entree["controle"])
        if entree["etat"] == "contredite":
            action = entree["action"]
            assert isinstance(action, int) and action in actions, (ident, action)
            assert actions[action] != "fait", (
                f"{ident} : l'action {action} est faite, la phrase reste contredite"
            )


@pytest.mark.parametrize("ident", sorted(PAR_ID))
def test_l_extrait_est_encore_dans_la_page(ident):
    """Une phrase réécrite sans repasser par le catalogue : échec."""
    entree = PAR_ID[ident]
    extrait = normaliser(entree["extrait"])
    for chemin in pages_de(entree):
        textes = textes_de(chemin)
        assert textes, f"{ident} : aucun témoin sous {chemin}"
        assert any(extrait in texte for texte in textes), (
            f"{ident} : « {entree['extrait']} » n'est plus dans {chemin}"
        )


@pytest.mark.parametrize(
    "ident",
    sorted(i for i, e in PAR_ID.items() if e["etat"] in ("verifiee", "contredite")))
def test_le_controle_passe(modele, ident):
    """``verifiee`` : le modèle fait ce que la phrase dit. ``contredite`` : il ne le fait toujours pas."""
    entree = PAR_ID[ident]
    CONTROLES[entree["controle"]](modele)


def test_rien_n_echappe_au_catalogue():
    """Toute phrase forte des pages est au catalogue, ou déclarée sans portée."""
    extraits = [normaliser(e["extrait"]) for e in AFFIRMATIONS]
    echappees: list[str] = []
    vues: set[str] = set()
    for nom, temoin in TEMOINS_PAR_NOM.items():
        for brut in _FORT.findall(temoin["corps"]):
            texte = normaliser(brut)
            if texte in vues or not phrase_forte(texte):
                continue
            vues.add(texte)
            if not any(extrait in texte or texte in extrait for extrait in extraits):
                echappees.append(f"[{temoin['chemin']}] {texte}")
    assert not echappees, (
        "phrases fortes hors catalogue — les ajouter à "
        "data/reference/site/affirmations.yaml, avec un contrôle ou en sans_portee :\n"
        + "\n".join(sorted(echappees))
    )


@pytest.mark.parametrize(
    "ident", sorted(i for i, e in PAR_ID.items() if e["etat"] == "hors_modele"))
def test_l_affirmation_hors_modele_cite_sa_source(ident):
    """Le modèle ne peut pas la trancher : la page doit au moins dire d'où elle vient."""
    entree = PAR_ID[ident]
    source = normaliser(entree["source"])
    for chemin in pages_de(entree):
        assert any(source in texte for texte in textes_de(chemin)), (
            f"{ident} : « {entree['source']} » n'est pas cité dans {chemin}"
        )


def test_aucun_controle_orphelin():
    """Un contrôle que plus aucune entrée ne nomme est du code mort."""
    nommes = {e["controle"] for e in AFFIRMATIONS if "controle" in e}
    assert set(CONTROLES) == nommes, sorted(set(CONTROLES) ^ nommes)


# .. les caisses (action 193) ................................................

@controle("rendement_du_point_des_caisses")
def _(m: Modele):
    """Le prix, la valeur et le taux d'appel du point que la page « Les
    caisses » chiffre sont ceux que le simulateur applique en 2026."""
    import json
    paquet = json.loads((Path(__file__).resolve().parents[1] / "moteur" / "donnees.json")
                        .read_text(encoding="utf-8"))
    serie = paquet["valeurs_point"]

    def en_2026(code: str, mesure: str, defaut: float | None = None) -> float:
        valeurs = serie.get(f"{code}|{mesure}")
        if not valeurs:
            return defaut
        return valeurs[max(a for a in valeurs if int(a) <= 2026)][0]

    for ident, code in (("agirc_arrco", "agirc_arrco"), ("ircantec", "ircantec"),
                        ("rafp", "rafp")):
        point = paquet["caisses"][ident]["point"]
        assert _proche(point["prix"], en_2026(code, "salaire_reference")), ident
        assert _proche(point["valeur"], en_2026(code, "valeur_service")), ident
        assert _proche(point["appel"], en_2026(code, "taux_appel", 1.0)), ident
