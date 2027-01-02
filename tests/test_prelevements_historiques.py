"""L'histoire des prélèvements sur les pensions et sur les salaires.

``prelevements_historiques.yaml``, qu'écrit ``scripts/fetch/ipp_prelevements_sociaux.py``
depuis les barèmes de l'IPP, donne aux indicateurs de cycle de vie nets les taux
de chaque année (action 138, étape 9). Ce module tient trois choses : que la
dernière marche de chaque série est le barème de l'année courante que le site
applique (``prelevements_remuneration.yaml``), hors de la maladie des pensions
de la SNCF et des mines, qu'il ne prélève pas encore ; que les marches connues
y sont, suppressions comprises, et que celles que le récupérateur lit aux
textes s'y relisent ; que le salaire net de l'année courante est celui de la
fiche de paie, et qu'une année ancienne en change ce que l'histoire dit.

Et la CSG déductible (action 138, étape 5) : la part que l'article 154
quinquies du code général des impôts déduit du revenu imposable, à chaque date
où ses versions la disent, et le net imposable qu'elle donne aux salaires et
aux pensions de chaque année.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
import sqlite3
import subprocess
import sys

import pytest

from retraite_notionnelle.config import RACINE_DONNEES, RACINE_PROJET, Parametres
from retraite_notionnelle.donnees import taux_verses
from retraite_notionnelle.donnees.chargement import charger_yaml
from retraite_notionnelle.donnees.prelevements_historiques import (
    CHEMIN,
    charger_prelevements_historiques,
)
from retraite_notionnelle.remuneration import charger_prelevements, fiche_depuis_brut
from retraite_notionnelle.web.site import module, site

from outils_pont import HistoireDuPortage

from facade import Simulateur

APRES = dt.date(2026, 6, 1)


@pytest.fixture(scope="module")
def historique():
    return charger_prelevements_historiques(RACINE_DONNEES)


@pytest.fixture(scope="module")
def courants():
    return charger_prelevements(RACINE_DONNEES)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur(Parametres())


@pytest.fixture(scope="module")
def prelevements() -> HistoireDuPortage:
    """Ce que l'histoire prélève, que le portage seul calcule."""
    if shutil.which("node") is None:
        pytest.skip("node absent : les prélèvements ne se calculent pas ici")
    return HistoireDuPortage()


@pytest.fixture(scope="module")
def portage():
    """Le cycle de vie, qui n'a plus qu'un exemplaire, le portage
    (``moteur/js/cycle-de-vie.js``, action 161) : le pont du site le fait
    tourner par node (``web/site.py``), et ses carrières s'y bâtissent
    (:func:`_au_portage`), aux options de ``carriere_simple``."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le cycle de vie ne se calcule pas ici")
    return module("cycle-de-vie")


@pytest.fixture(scope="module")
def simulateur_du_portage(portage):
    return site().contexte.simulateur()


def _au_portage(simulateur_du_portage, **options):
    """La carrière de ``carriere_simple`` aux ``options``, bâtie par le portage."""
    return simulateur_du_portage.carriere_simple(options)


def test_la_derniere_marche_des_pensions_est_le_bareme_du_site(historique, courants):
    """La CSG au taux plein, médian et réduit, la CRDS, la CASA et la maladie
    des complémentaires de l'année courante sont celles que le site prélève ;
    la maladie des pensions du régime général n'existe plus depuis 1998."""
    pensions = courants.pensions
    taux = {tranche.libelle: tranche.taux for tranche in pensions.bareme_csg}
    assert historique.taux_csg_pension(APRES, "plein") == pytest.approx(taux["taux plein"])
    assert historique.taux_csg_pension(APRES, "median") == pytest.approx(taux["taux médian"])
    assert historique.taux_csg_pension(APRES, "reduit") == pytest.approx(taux["taux réduit"])
    assert historique.pensions["crds"].valeur(APRES) == pytest.approx(pensions.crds)
    assert historique.pensions["casa"].valeur(APRES) == pytest.approx(pensions.casa)
    assert historique.pensions["maladie_complementaires"].valeur(APRES) == pytest.approx(
        pensions.maladie_complementaire)
    assert historique.pensions["maladie_regime_general"].valeur(APRES) == 0.0


def test_la_derniere_marche_des_salaires_est_la_fiche_du_site(historique, courants):
    """La CSG et la CRDS d'activité, et leur abattement jusqu'à quatre
    plafonds, sont celles de la fiche de paie ; la maladie, le veuvage, le
    chômage salariés et la solidarité des agents publics n'existent plus."""
    profil = courants.profil("salarie_prive")
    csg = historique.salaires["csg"].en_vigueur(APRES)
    assert csg["taux"] == pytest.approx(profil.csg)
    assert historique.salaires["crds"].valeur(APRES) == pytest.approx(profil.crds)
    abattement = profil.abattement_frais[0]
    assert (abattement.haut_en_plafonds, abattement.taux) == (
        4.0, pytest.approx(csg["abattement_jusqu_a_quatre_plafonds"]))
    for serie in ("maladie_prive", "veuvage_prive", "chomage_prive", "maladie_etat",
                  "maladie_collectivites", "solidarite_public"):
        assert not any(historique.salaires[serie].en_vigueur(APRES).values()), serie


def test_les_marches_connues_y_sont(historique):
    """Quelques marches, et les suppressions que l'IPP marque d'une ligne aux
    cellules vides."""
    pensions, salaires = historique.pensions, historique.salaires
    assert historique.taux_csg_pension(dt.date(2017, 6, 1), "plein") == pytest.approx(0.066)
    assert historique.taux_csg_pension(dt.date(2018, 6, 1), "plein") == pytest.approx(0.083)
    assert historique.taux_csg_pension(dt.date(1990, 6, 1), "plein") == 0.0
    assert historique.taux_csg_pension(dt.date(2018, 6, 1), "median") == 0.0
    assert pensions["maladie_regime_general"].valeur(dt.date(1997, 6, 1)) == pytest.approx(0.028)
    assert pensions["maladie_complementaires"].valeur(dt.date(1997, 6, 1)) == pytest.approx(0.038)
    assert pensions["maladie_complementaires"].valeur(dt.date(1998, 6, 1)) == pytest.approx(0.01)
    assert pensions["maladie_complementaires"].valeur(dt.date(1980, 6, 1)) == 0.0
    assert salaires["maladie_prive"].valeur(dt.date(1995, 6, 1), "tout_salaire") == pytest.approx(0.068)
    assert salaires["maladie_prive"].valeur(dt.date(2018, 6, 1), "tout_salaire") == 0.0
    assert salaires["chomage_prive"].valeur(dt.date(2018, 6, 1), "sous_plafond") == pytest.approx(0.0095)
    assert salaires["chomage_prive"].valeur(dt.date(2018, 11, 1), "sous_plafond") == 0.0
    assert salaires["veuvage_prive"].valeur(dt.date(2004, 6, 1), "tout_salaire") == pytest.approx(0.001)
    assert salaires["veuvage_prive"].valeur(dt.date(2004, 8, 1), "tout_salaire") == 0.0
    assert salaires["solidarite_public"].valeur(dt.date(2010, 6, 1)) == pytest.approx(0.01)


def test_la_maladie_du_salarie_de_1981_suit_le_point_exceptionnel(historique):
    """Le point exceptionnel du décret n° 79-650 porte la maladie du salarié à
    5,5 % jusqu'au 31 janvier 1981 ; l'article 2 du décret n° 67-803 la ramène à
    4,5 % ; le décret n° 81-1013 la refixe à 5,5 % des gains versés dès sa
    publication, le 14 novembre 1981 (articles 1er et 6). L'IPP tenait 5,5 % de
    1980 à 1987."""
    maladie = historique.salaires["maladie_prive"]
    for jour, taux in ((dt.date(1981, 1, 31), 0.055), (dt.date(1981, 2, 1), 0.045),
                       (dt.date(1981, 11, 13), 0.045), (dt.date(1981, 11, 14), 0.055)):
        assert maladie.valeur(jour, "tout_salaire") == pytest.approx(taux), jour


def test_la_maladie_de_la_fonction_publique_relevee_en_1987(historique):
    """Le décret n° 87-470 relève à titre exceptionnel, du 1er juillet 1987 au
    30 juin 1988, la maladie des agents de l'État et des collectivités à 5,15 %
    (articles 1er et 6), celle des pensions civiles, militaires et des ouvriers
    de l'État à 2,65 % (articles 7 à 9) ; le décret n° 88-795 tient ces taux
    depuis. L'IPP et la série lue aux textes sautaient cette première année."""
    avant, apres = dt.date(1987, 6, 30), dt.date(1987, 7, 1)
    pension = historique.pensions["maladie_fonction_publique"]
    assert pension.valeur(avant) == pytest.approx(0.0225)
    assert pension.valeur(apres) == pytest.approx(0.0265)
    for serie in ("maladie_etat", "maladie_collectivites"):
        salaire = historique.salaires[serie]
        assert salaire.valeur(avant, "tout_salaire") == pytest.approx(0.0475), serie
        assert salaire.valeur(apres, "tout_salaire") == pytest.approx(0.0515), serie


def test_la_maladie_des_agents_de_1991_suit_les_traitements_de_juillet(historique):
    """Le décret n° 91-615 porte la maladie des agents de l'État (article 3) et
    des collectivités (article 4) à 6,05 % des traitements versés à compter du
    1er juillet 1991 (article 5) ; l'IPP datait celle des collectivités du
    1er janvier."""
    for serie in ("maladie_etat", "maladie_collectivites"):
        salaire = historique.salaires[serie]
        assert salaire.valeur(dt.date(1991, 6, 30), "tout_salaire") == pytest.approx(0.0515), serie
        assert salaire.valeur(dt.date(1991, 7, 1), "tout_salaire") == pytest.approx(0.0605), serie


def test_la_maladie_des_agents_d_avant_1967_tient_les_taux_de_1967(historique):
    """Les barèmes de l'IPP prennent la maladie des agents publics en 1967 ;
    elle existait avant : ses premiers taux valent en deçà, et la donnée le dit.
    La CSG, née en 1991, ne prélève rien avant."""
    for serie in ("maladie_etat", "maladie_collectivites"):
        maladie = historique.salaires[serie]
        assert maladie.en_vigueur(dt.date(1960, 1, 1)) == maladie.marches[0][1], serie
    assert historique.salaires["csg"].en_vigueur(dt.date(1960, 1, 1)) == {}


#: Le taux salarial « maladie, maternité, invalidité, décès » que publie
#: l'Insee (« Séries longues sur les salaires dans le secteur privé », édition de
#: décembre 2025, https://www.insee.fr/fr/statistiques/8660332, fichier CS1), en
#: pour cent et en moyenne de l'année : les années de début et de fin, sous le
#: plafond (SS1), au-delà (SS2). Sans 1967, dont l'Insee donne un autre total que
#: les textes (``test_l_annee_1967_retient_neuf_mois_d_assurances_sociales``), ni
#: 1981, où il garde 5,5 % toute l'année
#: (``test_la_maladie_du_salarie_de_1981_suit_le_point_exceptionnel``).
MALADIE_DU_SALARIE_A_L_INSEE = (
    (1968, 1975, 3.5, 1.0), (1976, 1976, 4.13, 1.5), (1977, 1978, 4.5, 1.5),
    (1979, 1979, 4.92, 3.92), (1980, 1980, 5.5, 5.5), (1982, 1986, 5.5, 5.5),
    (1987, 1987, 5.7, 5.7), (1988, 1990, 5.9, 5.9), (1991, 1991, 6.35, 6.35),
    (1992, 1996, 6.8, 6.8), (1997, 1997, 5.5, 5.5), (1998, 2017, 0.75, 0.75),
)


@pytest.mark.exterieure("Insee, séries longues sur les salaires du privé, fichier CS1, "
                        "décembre 2025")
def test_la_maladie_du_salarie_est_celle_que_publie_l_insee(prelevements):
    """La maladie du salarié du privé, de 1968 à 2017, sous le plafond et
    au-delà : 3,5 % et 1 % en 1968, comme le titre du décret n° 67-803 dit
    « 3,50 % A LA CHARGE DU SALARIE ». De 1967 à 1979, l'IPP la donne en deux
    étages, l'un sous le plafond, l'autre sur tout le salaire : ils s'ajoutent."""
    for debut, fin, sous_le_plafond, au_dela in MALADIE_DU_SALARIE_A_L_INSEE:
        for annee in range(debut, fin + 1):
            un, deux = (sum(prelevements.maladie(dt.date(annee, mois, 1), "maladie_prive",
                                                 brut, 1.0) for mois in range(1, 13)) / 12
                        for brut in (1.0, 2.0))
            assert 100 * un == pytest.approx(sous_le_plafond, abs=0.006), annee
            assert 100 * (deux - un) == pytest.approx(au_dela, abs=0.006), annee


def test_l_annee_1967_retient_neuf_mois_d_assurances_sociales(prelevements):
    """Neuf mois de la cotisation unique, 6 % sous le plafond et rien au-delà,
    puis trois des deux qui la remplacent le 1er octobre : 3,5 % de maladie, dont
    1 % sur tout le salaire, et 3 % de vieillesse. Posé à la main :
    (9 × 6 + 3 × 6,5) / 12 = 6,125 % sous le plafond, 3 × 1 / 12 = 0,25 % au-delà."""
    vieillesse = taux_verses.de_l_annee(
        taux_verses.charger(RACINE_DONNEES)["regime_general"], 1967)[0]
    un, deux = (sum(prelevements.maladie(dt.date(1967, mois, 1), "maladie_prive", brut, 1.0)
                    for mois in range(1, 13)) / 12 for brut in (1.0, 2.0))
    assert 100 * (vieillesse + un) == pytest.approx(6.125, abs=1e-4)
    assert 100 * (deux - un) == pytest.approx(0.25, abs=1e-4)


@pytest.mark.exterieure("Insee, séries longues sur les salaires du privé, fichier CS3, "
                        "décembre 2025")
def test_le_salaire_net_des_annees_cinquante_est_celui_que_publie_l_insee(
        portage, simulateur_du_portage):
    """De 1950 à 1957, un non-cadre payé sous le plafond ne perd que les 6 % des
    assurances sociales, tous risques réunis (ordonnance n° 45-2250, article 32 :
    12 %, « la moitié […] à la charge du salarié ») : son net fait 94 % de son
    brut."""
    carriere = _au_portage(simulateur_du_portage, annee_naissance=1928, sexe="H",
                           affiliation="salarie_prive_non_cadre", age_debut=22,
                           age_liquidation=65, niveau_salaire=0.7)
    bruts = portage.revenus_d_activite(carriere)
    nets = portage.revenus_nets(simulateur_du_portage, carriere)
    for annee in range(1950, 1958):
        assert nets[annee] / bruts[annee] == pytest.approx(0.94, abs=1e-5), annee


def test_une_annee_qui_change_de_taux_preleve_la_moyenne_de_ses_mois():
    """La maladie des pensions naît le 1er juillet 1980 : 1 % sur le régime
    général, 2 % sur les complémentaires, la moitié de l'année."""
    if shutil.which("node") is None:
        pytest.skip("node absent : les prélèvements ne se calculent pas ici")
    # Les parts sont une ``Map``, que le pont du site ne sait pas recevoir.
    script = """
      import { readFileSync } from "node:fs";
      import { chargerPrelevementsHistoriques } from "./moteur/js/prelevements-historiques.js";
      const histoire = chargerPrelevementsHistoriques(
        JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
      const parts = new Map([["maladie_regime_general", 0.6], ["maladie_complementaires", 0.4]]);
      console.log(JSON.stringify([1980, 1979].map((a) => histoire.tauxPensionAnnuel(a, parts))));
    """
    execution = subprocess.run(["node", "--input-type=module", "-e", script],
                               cwd=RACINE_PROJET, capture_output=True, text=True,
                               encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr
    assert json.loads(execution.stdout) == [
        pytest.approx(0.5 * (0.01 * 0.6 + 0.02 * 0.4)), 0.0]


def test_la_maladie_des_pensions_des_autres_regimes_de_base(historique, courants):
    """La fonction publique, de 2,25 % en 1976 à 2,80 % en 1997 ; les retraités
    indépendants sur leur pension de base, 3 % jusqu'au 1er juillet 1987, que
    l'IPP porte à tort à 3,1 % au 1er janvier 1986 ; les salariés agricoles au
    taux du régime général ; plus rien depuis 1998, comme le site."""
    pensions = historique.pensions
    fonction_publique = pensions["maladie_fonction_publique"]
    assert fonction_publique.valeur(dt.date(1976, 6, 1)) == 0.0
    assert fonction_publique.valeur(dt.date(1980, 6, 1)) == pytest.approx(0.0225)
    assert fonction_publique.valeur(dt.date(1990, 6, 1)) == pytest.approx(0.0265)
    assert fonction_publique.valeur(dt.date(1996, 6, 1)) == pytest.approx(0.0305)
    assert fonction_publique.valeur(dt.date(1997, 6, 1)) == pytest.approx(0.028)
    independants = pensions["maladie_independants"]
    assert independants.valeur(dt.date(1984, 6, 1)) == pytest.approx(0.05)
    assert independants.valeur(dt.date(1986, 6, 1)) == pytest.approx(0.03)
    assert independants.valeur(dt.date(1990, 6, 1)) == pytest.approx(0.034)
    assert independants.valeur(dt.date(1997, 6, 1)) == pytest.approx(0.024)
    for serie in ("maladie_fonction_publique", "maladie_independants"):
        assert pensions[serie].valeur(APRES) == 0.0, serie
    regimes = historique.regimes_des_pensions
    assert {"regime_general", "msa_salaries"} <= regimes["maladie_regime_general"]
    assert {"fonction_publique_etat", "cnracl"} <= regimes["maladie_fonction_publique"]
    assert {"cancava", "cancava_avant_1973", "organic", "organic_avant_1973", "cnavpl",
            "cnbf"} == regimes["maladie_independants"]
    # Une pension n'est comptée que dans une cotisation, à une même date : la
    # SNCF passe le 14 novembre 2010 d'une série à l'autre ; une série qu'un
    # âge borne prend sa part aux autres avant lui (``avant_l_age``).
    relais = dt.date(2010, 11, 14)
    assert pensions["maladie_sncf"].valeur(relais) == 0.0
    assert pensions["maladie_sncf"].valeur(relais - dt.timedelta(days=1)) == 0.007
    assert pensions["maladie_sncf_sous_plafond"].valeur(relais - dt.timedelta(days=1)) == 0.0
    assert pensions["maladie_sncf_sous_plafond"].valeur(APRES) == 0.007
    groupes = [*(r for serie, r in regimes.items()
                 if serie != "maladie_sncf_sous_plafond" and serie not in historique.avant_l_age),
               courants.pensions.regimes_maladie]
    assert sum(len(g) for g in groupes) == len(frozenset().union(*groupes))


def test_la_pension_d_un_fonctionnaire_parti_avant_1998_paie_sa_maladie(
        portage, simulateur_du_portage):
    """Une fonctionnaire de la catégorie active, partie à 55 ans en 1995 : sa
    pension civile paie 2,65 % de maladie en 1995 et 2,80 % en 1997, en plus de
    la CSG, puis rien en 1998, quand la CSG monte de 2,8 points."""
    comparaison = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1940, sexe="F",
        affiliation="fonctionnaire_etat_actif", age_debut=22, age_liquidation=55,
        niveau_salaire=1.0))
    taux = portage.prelevements_par_annee(simulateur_du_portage, comparaison)
    part = portage.parts_assujetties(simulateur_du_portage, comparaison.actuel)[
        "maladie_fonction_publique"]
    assert part == pytest.approx(1.0)
    assert taux[1995] == pytest.approx(0.024 + 0.0265)
    assert taux[1997] == pytest.approx(0.034 + 0.005 + 0.028)
    assert taux[1998] == pytest.approx(0.062 + 0.005)


def test_la_maladie_des_pensions_des_exploitants_et_des_regimes_speciaux(historique):
    """Lues aux textes (action 138, étape 9, huitième partie) : les exploitants
    de 1990 à 1997, l'année 1993 tenue ; les régimes spéciaux placés sous le
    régime général et les clercs de notaires depuis le 31 juillet 1980, les IEG
    depuis le 22 novembre, leur relèvement de 1996 au 1er octobre ; la SNCF, la
    RATP et la Banque de France depuis le 1er juillet 1991, les mines depuis le
    1er juillet 1988 ; rien depuis 1998, sauf à la SNCF et aux mines. Une série
    ne prélève rien avant sa première marche."""
    pensions = historique.pensions

    def taux(serie, annee, mois=6):
        return pensions[serie].valeur(dt.date(annee, mois, 1))

    assert taux("maladie_exploitants", 1989) == 0.0
    for annee in (1990, 1993, 1996):
        assert taux("maladie_exploitants", annee) == pytest.approx(0.038), annee
    assert taux("maladie_exploitants", 1997) == pytest.approx(0.028)
    assert taux("maladie_regimes_speciaux", 1980, 7) == 0.0
    assert taux("maladie_regimes_speciaux", 1980, 8) == pytest.approx(0.015)
    assert taux("maladie_regimes_speciaux", 1987, 7) == pytest.approx(0.019)
    assert taux("maladie_regimes_speciaux", 1996, 8) == pytest.approx(0.0285)
    assert taux("maladie_ieg", 1980, 11) == 0.0
    assert taux("maladie_ieg", 1980, 12) == pytest.approx(0.015)
    assert taux("maladie_ieg", 1996, 9) == pytest.approx(0.019)
    assert taux("maladie_ieg", 1996, 10) == pytest.approx(0.0285)
    for serie in ("maladie_regimes_speciaux", "maladie_ieg", "maladie_ratp"):
        assert taux(serie, 1997, 3) == pytest.approx(0.0185), serie
        assert taux(serie, 1997, 9) == pytest.approx(0.028), serie
    assert taux("maladie_sncf", 1991, 6) == 0.0
    assert taux("maladie_sncf", 1991, 7) == pytest.approx(0.045)
    assert taux("maladie_sncf", 1997) == pytest.approx(0.035)
    assert taux("maladie_ratp", 1992) == pytest.approx(0.0165)
    assert taux("maladie_banque_de_france", 1996, 9) == pytest.approx(0.0305)
    assert taux("maladie_banque_de_france", 1997, 3) == pytest.approx(0.0205)
    assert taux("maladie_crpcen", 1985) == pytest.approx(0.015)
    assert taux("maladie_crpcen", 1986) == pytest.approx(0.0225)
    assert taux("maladie_crpcen", 1990) == pytest.approx(0.0265)
    assert taux("maladie_mines", 1988, 6) == 0.0
    assert taux("maladie_mines", 1990) == pytest.approx(0.034)
    assert taux("maladie_mines", 1997) == pytest.approx(0.033)
    for serie in ("maladie_exploitants", "maladie_regimes_speciaux", "maladie_ieg",
                  "maladie_ratp", "maladie_banque_de_france", "maladie_crpcen"):
        assert pensions[serie].valeur(APRES) == 0.0, serie
    assert pensions["maladie_sncf_sous_plafond"].valeur(APRES) == pytest.approx(0.007)
    assert pensions["maladie_mines"].valeur(APRES) == pytest.approx(0.005)
    regimes = historique.regimes_des_pensions
    assert regimes["maladie_exploitants"] == {"msa_non_salaries"}
    assert regimes["maladie_regimes_speciaux"] == {
        "opera_de_paris", "comedie_francaise", "chemins_fer_secondaires"}
    for regime in ("ieg", "sncf", "ratp", "banque_de_france", "crpcen", "mines"):
        assert regimes[f"maladie_{regime}"] == {regime}


def test_la_maladie_des_chemins_de_fer_secondaires_avant_60_ans(historique):
    """Le pensionné des chemins de fer secondaires supporte, « jusqu'à [son]
    soixantième anniversaire », 2,5 % de sa pension depuis le décret n° 54-102,
    publié le 28 janvier 1954 ; 2,9 % au 1er juillet 1987 (n° 87-463, puis
    88-787), 3,05 % au 1er juin 1996 (n° 96-471), 2,80 % en 1997 et non les
    3,80 % prévus (n° 96-1151) ; rien depuis 1998 (n° 97-1249). La série ne
    prélève sa part qu'avant ses 60 ans : passé, celle des régimes spéciaux
    placés sous le régime général (décret n° 50-1448, art. 6, § 3)."""
    serie = historique.pensions["maladie_chemins_fer_secondaires_avant_60_ans"]

    def taux(annee, mois=6, jour=1):
        return serie.valeur(dt.date(annee, mois, jour))

    assert taux(1954, 1, 27) == 0.0
    assert taux(1954, 1, 28) == pytest.approx(0.025)
    assert taux(1987, 6) == pytest.approx(0.025)
    assert taux(1987, 7) == pytest.approx(0.029)
    assert taux(1996, 5) == pytest.approx(0.029)
    assert taux(1996, 6) == pytest.approx(0.0305)
    assert taux(1997, 1) == pytest.approx(0.028)
    assert taux(1998, 1) == 0.0 and serie.valeur(APRES) == 0.0
    assert historique.regimes_des_pensions["maladie_chemins_fer_secondaires_avant_60_ans"] == {
        "chemins_fer_secondaires"}
    assert historique.avant_l_age == {"maladie_chemins_fer_secondaires_avant_60_ans": 60}


def test_la_pension_d_un_agent_sncf_paie_encore_sa_maladie(portage, simulateur_du_portage):
    """Un agent de la SNCF parti à 55 ans en 1990 : 4,50 % de sa pension en
    1992, en plus de la CSG ; 0,70 % de 1998 au 13 novembre 2010 ; depuis, 0,70 %
    de sa seule part sous le plafond, que la fiche de paie du site prélève
    aussi : l'année courante est la dernière marche de l'histoire."""
    comparaison = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1935, sexe="H", affiliation="agent_sncf",
        age_debut=20, age_liquidation=55, niveau_salaire=1.0))
    taux = portage.prelevements_par_annee(simulateur_du_portage, comparaison)
    parts = portage.parts_assujetties(simulateur_du_portage, comparaison.actuel, 1990)
    assert parts["maladie_sncf"] == pytest.approx(1.0)
    assert 0.9 < parts["maladie_sncf_sous_plafond"] < 1.0
    assert taux[1992] == pytest.approx(0.011 + 0.045)
    assert taux[1998] == pytest.approx(0.062 + 0.005 + 0.007)
    courant = portage.taux_de_prelevement(simulateur_du_portage, comparaison.actuel, 1990)
    assert courant == pytest.approx(0.091 + 0.007 * parts["maladie_sncf_sous_plafond"])
    assert taux[2030] == pytest.approx(courant)


def test_la_pension_des_chemins_de_fer_secondaires_paie_jusqu_a_60_ans(
        portage, simulateur_du_portage):
    """Un agent des chemins de fer secondaires au service actif, né le 15 janvier 1910, parti à
    55 ans en 1965 : la part de sa pension que sert le régime paie 2,5 %
    jusqu'à ses 60 ans, janvier 1970 compris, au premier jour duquel il ne les
    a pas ; puis rien jusqu'au 31 juillet 1980, quand naît la cotisation des
    régimes spéciaux placés sous le régime général. Rien d'autre ne prélève sa
    pension avant 1980. Le jour se déclare, puisque la coupure se compte
    depuis lui (feuille de route, action 135, levier 2)."""
    comparaison = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1910, sexe="H",
        affiliation="agent_chemins_fer_secondaires_actif", mois_naissance=1, jour_naissance=15,
        age_debut=20, age_liquidation=55, niveau_salaire=1.0))
    taux = portage.prelevements_par_annee(simulateur_du_portage, comparaison)
    part = portage.parts_assujetties(simulateur_du_portage, comparaison.actuel)[
        "maladie_regimes_speciaux"]
    # Embauché avant le 1er octobre 1954, il reste au régime jusqu'à son
    # départ (décret n° 54-953, article 4) : toute sa pension en vient.
    assert part == pytest.approx(1.0)
    assert taux[1965] == pytest.approx(0.025 * part)
    assert taux[1969] == pytest.approx(0.025 * part)
    assert taux[1970] == pytest.approx(0.025 * part / 12)
    assert taux[1971] == 0.0 and taux[1979] == 0.0


def test_a_60_ans_la_pension_des_chemins_de_fer_secondaires_change_de_cotisation(
        portage, simulateur_du_portage):
    """Un agent des chemins de fer secondaires au service actif, né le 15 janvier 1930, parti à
    55 ans en 1985 : la part de sa pension que sert le régime paie 2,7 % en
    1987, la moyenne des 2,5 % et des 2,9 % du décret n° 87-463, et 2,9 % en
    1989 ; au 1er février 1990, il a 60 ans, et elle paie la cotisation des
    régimes spéciaux placés sous le régime général, 1,9 %, dont le décret
    n° 80-598 laissait jusque-là « régis par les dispositions qui les
    concernent » ceux qui en payaient une. Sa pension n'est comptée qu'une
    fois, avant comme après, et son revenu imposable déduit l'une et l'autre.
    Le jour se déclare, comme celui du test qui précède."""
    comparaison = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1930, sexe="H",
        affiliation="agent_chemins_fer_secondaires_actif", mois_naissance=1, jour_naissance=15,
        age_debut=20, age_liquidation=55, niveau_salaire=1.0))
    taux = portage.prelevements_par_annee(simulateur_du_portage, comparaison)
    imposables = portage.parts_imposables_par_annee(simulateur_du_portage, comparaison)
    apres = portage.parts_assujetties(simulateur_du_portage, comparaison.actuel, 1985)
    avant = portage.parts_assujetties(simulateur_du_portage, comparaison.actuel, 1985,
                                      avant_l_age=60)
    general = apres.get("maladie_regime_general", 0.0)
    complementaires = apres.get("maladie_complementaires", 0.0)
    secondaires = apres["maladie_regimes_speciaux"]
    # Embauché en 1950, il reste au régime jusqu'à son départ (décret
    # n° 54-953, article 4) : toute sa pension en vient.
    assert secondaires == pytest.approx(1.0)
    assert avant["maladie_chemins_fer_secondaires_avant_60_ans"] == pytest.approx(secondaires)
    assert avant["maladie_regimes_speciaux"] == 0.0
    assert "maladie_chemins_fer_secondaires_avant_60_ans" not in apres
    assert sum(apres.values()) == pytest.approx(1.0) and sum(avant.values()) == pytest.approx(1.0)
    assert taux[1987] == pytest.approx(
        0.012 * general + 0.027 * secondaires + 0.022 * complementaires)
    assert taux[1989] == pytest.approx(
        0.014 * general + 0.029 * secondaires + 0.024 * complementaires)
    assert taux[1990] == pytest.approx(
        0.014 * general + (0.029 + 11 * 0.019) / 12 * secondaires + 0.024 * complementaires)
    assert imposables[1989] == pytest.approx(1.0 - taux[1989])
    assert imposables[1990] == pytest.approx(1.0 - taux[1990])


def test_le_plafond_de_la_sncf_est_celui_du_texte_revalorise(courants):
    """4 × 5 128 € au 14 novembre 2010 (décret n° 2010-1362), revalorisés
    « dans les mêmes conditions que les pensions » (décret n° 2007-1056,
    art. 7, VII) jusqu'au 1er janvier de l'année du plafond : chaque
    coefficient de L. 161-23-1, la tranche de 2020 d'une pension mensuelle de
    la taille du plafond. Une revalorisation de plus, et le plafond se refait."""
    import csv
    import math

    sncf, = [s for s in courants.pensions.regimes_speciaux if "sncf" in s.regimes]
    chemin = RACINE_DONNEES / "reference" / "legislation" / "revalorisation_pensions.csv"
    with chemin.open(encoding="utf-8") as fichier:
        lignes = list(csv.DictReader(l for l in fichier if not l.startswith("#")))
    trimestriel = 5128.0
    for ligne in sorted(lignes, key=lambda l: l["date_effet"]):
        effet = dt.date.fromisoformat(ligne["date_effet"])
        if not dt.date(2010, 11, 14) < effet <= dt.date(sncf.annee, 1, 1):
            continue
        mensuel = trimestriel / 3.0
        if ((ligne["mensuel_superieur_a"] and mensuel <= float(ligne["mensuel_superieur_a"]))
                or (ligne["mensuel_au_plus"] and mensuel > float(ligne["mensuel_au_plus"]))):
            continue
        trimestriel *= float(ligne["coefficient"])
    assert sncf.plafond_annuel == pytest.approx(4.0 * trimestriel, abs=0.5)
    assert sncf.taux == 0.007 and math.isclose(
        sncf.cotisation(2.0 * sncf.plafond_annuel), 0.007 * sncf.plafond_annuel)
    assert sncf.cotisation(sncf.plafond_annuel, reversion=True) == pytest.approx(
        0.007 * sncf.plafond_annuel / 2.0)
    mines, = [s for s in courants.pensions.regimes_speciaux if "mines" in s.regimes]
    assert mines.plafond_annuel is None and mines.cotisation(30000.0) == pytest.approx(150.0)


def test_la_fiche_de_paie_du_site_prelieve_la_maladie_de_la_sncf(simulateur_du_portage,
                                                                  courants):
    """Sur le site, au taux plein : la pension d'un agent de la SNCF paie 9,1 %
    et 0,70 % de sa part sous le plafond ; exonéré de CSG, rien ; un mineur,
    0,50 % de toute sa pension. Les montants du site sont ceux du portage
    (``Montants``, ``moteur/js/contexte.js``)."""
    contexte, saisie = module("contexte"), module("saisie").Saisie
    pensions = simulateur_du_portage.bareme_prelevements.pensions
    actuel = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1965, sexe="H", affiliation="agent_sncf",
        age_debut=20, age_liquidation=57, niveau_salaire=3.0)).actuel
    part = contexte.part_des_regimes_speciaux(pensions, actuel, None, 1.0)
    assert 0.0 < part < 0.007
    montants = contexte.Montants.du_foyer(saisie({"montants": "net"}), pensions, actuel)
    assert montants.taux_pension == pytest.approx(courants.pensions.taux_total + part)
    assert montants.pension_du_regime(1000.0, "sncf") == pytest.approx(1000.0 * (1 - 0.091 - 0.007))
    assert montants.pension_du_regime(1000.0, "regime_general") == pytest.approx(909.0)
    exonere = contexte.Montants.du_foyer(saisie({"montants": "net", "revenu_fiscal": 5000}),
                                         pensions, actuel)
    assert exonere.taux_pension == 0.0
    assert exonere.pension_du_regime(1000.0, "sncf") == pytest.approx(1000.0)
    mineur = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1965, sexe="H", affiliation="mineur",
        age_debut=20, age_liquidation=57, niveau_salaire=1.0)).actuel
    regimes = {p.regime for p in mineur.pensions_par_regime}
    if "mines" in regimes:
        mines = sum(p.montant for p in mineur.pensions_par_regime if p.regime == "mines")
        assert contexte.part_des_regimes_speciaux(pensions, mineur) == pytest.approx(
            0.005 * mines / mineur.pension_annuelle)


def _lectures():
    """Ce que le récupérateur lit aux textes pour la maladie des pensions."""
    sys.path.insert(0, str(RACINE_PROJET / "scripts" / "fetch"))
    import maladie_des_pensions

    return maladie_des_pensions


def test_la_maladie_lue_aux_textes_est_la_donnee():
    """Chaque série que le récupérateur lit aux textes est dans la donnée,
    marche pour marche, et ses régimes aussi, et l'âge qui en borne une : la
    donnée a été refaite."""
    lectures = _lectures()
    contenu = charger_yaml(RACINE_DONNEES / CHEMIN)
    for nom, marches in lectures.PENSIONS_LUES_AUX_TEXTES.items():
        ecrites = contenu["pensions"][nom]
        assert [(str(m["depuis"]), float(m["taux"])) for m in ecrites] == [
            (m["depuis"], m["taux"]) for m in marches], nom
    assert {nom: tuple(regimes) for nom, regimes in contenu["regimes_des_pensions"].items()} == (
        lectures.REGIMES_DES_PENSIONS)
    assert contenu["avant_l_age"] == lectures.AVANT_L_AGE


def test_la_maladie_lue_aux_textes_se_relit_dans_l_index():
    """Chaque marche lue aux textes cite les mots de l'article de LEGI, de
    l'article ou de la notice du JORF qui la fixent, quand les index sont là
    (``python scripts/fetch/dila_index.py legi --recuperer``, de même ``jorf``)."""
    bases = {}
    for nom in ("legi", "jorf"):
        chemin = RACINE_DONNEES / "brut" / "dila" / f"{nom}.sqlite"
        if chemin.exists():
            bases[nom] = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    if not bases:
        pytest.skip("les index LEGI et JORF ne sont pas là")
    relues = 0
    try:
        for nom, marches in _lectures().PENSIONS_LUES_AUX_TEXTES.items():
            for marche in marches:
                assert marche["lu"], (nom, marche["depuis"])
                for identifiant, mots in marche["lu"]:
                    base = bases.get("legi" if identifiant.startswith("LEGI") else "jorf")
                    if base is None:
                        continue
                    lu = base.execute("select texte from doc where id = ?",
                                      (identifiant,)).fetchone()
                    assert lu, (nom, marche["depuis"], identifiant)
                    texte = " ".join(lu[0].replace(" ", " ").replace("\xa0", " ").split())
                    assert " ".join(mots.split()) in texte, (nom, marche["depuis"], identifiant)
                    relues += 1
    finally:
        for base in bases.values():
            base.close()
    assert relues


def test_le_prive_de_1995_paie_maladie_veuvage_chomage_et_csg(prelevements, simulateur):
    """Sous le plafond, en 1995 : la CSG de 2,4 % sur tout le brut, que l'IPP
    n'abat pas avant 1998, la maladie de 6,8 %, le veuvage de 0,1 %, le
    chômage de 2,42 %."""
    plafond = simulateur.macro.plafond_securite_sociale(1995)
    brut = 0.8 * plafond
    assert prelevements.hors_retraite_annuel("prive", 1995, brut, plafond) == pytest.approx(
        brut * (0.024 + 0.068 + 0.001 + 0.0242))


def test_le_salaire_net_de_l_annee_courante_est_celui_de_la_fiche(
        simulateur, portage, simulateur_du_portage):
    """L'année courante, l'histoire et la fiche de paie disent la même chose ;
    une année ancienne retire ce que ses taux retiraient de plus."""
    carriere = _au_portage(
        simulateur_du_portage, annee_naissance=1970, sexe="H",
        affiliation="salarie_prive_non_cadre", age_debut=21, age_liquidation=67,
        niveau_salaire=1.0)
    nets = portage.revenus_nets(simulateur_du_portage, carriere)
    bruts = portage.revenus_d_activite(carriere)
    courante = simulateur.parametres.annee_courante
    fiche = fiche_depuis_brut(simulateur.parametres.racine_donnees, simulateur.macro,
                              simulateur.catalogue, simulateur.affiliations,
                              "salarie_prive_non_cadre", courante, bruts[courante])
    assert nets[courante] == pytest.approx(fiche.net, rel=1e-12)
    # La complémentaire santé, que la fiche porte depuis 2016 (L. 911-7), et
    # la CSG sur sa part patronale mises à part : 1996 retirait plus. En 1995,
    # la remise de 42 F par mois courait encore, jusqu'en août.
    sante = next(l for l in fiche.lignes if l.code == "complementaire_sante")
    sans_sante = nets[courante] + sante.salarie + sante.employeur * 0.097
    assert nets[1996] / bruts[1996] < sans_sante / bruts[courante]


#: Les postes de la fiche d'un indépendant que l'histoire refait.
REFAITS = ("maladie_maternite", "indemnites_journalieres", "famille", "csg_crds")


def test_l_annee_courante_d_un_independant_est_la_fiche_du_site(prelevements, courants,
                                                                 simulateur):
    """L'année courante, la maladie et l'indemnité journalière des artisans et
    commerçants, les allocations familiales, la CSG et la CRDS de l'histoire
    sont, au centime, celles de la fiche de paie, du taux réduit des petits
    revenus aux tranches des plus grands."""
    annee = courants.annee
    plafond = simulateur.macro.plafond_securite_sociale(annee)
    for niveau in (0.1, 0.3, 0.5, 0.8, 1.2, 1.6, 2.5, 3.5, 6.0):
        revenu = niveau * plafond
        fiche = fiche_depuis_brut(RACINE_DONNEES, simulateur.macro, simulateur.catalogue,
                                  simulateur.affiliations, "commercant", annee, revenu)
        refaits = sum(l.salarie for l in fiche.lignes if l.code in REFAITS)
        autres = sum(l.salarie for l in fiche.lignes if l.code not in REFAITS)
        assert prelevements.hors_retraite_annuel("commercant", annee, revenu, plafond, autres) == (
            pytest.approx(refaits, rel=1e-9)), niveau


def test_les_marches_des_independants_y_sont(prelevements):
    """Les tranches de l'IPP qui s'ajoutent, ses marches corrigées par les
    décrets, et les barèmes des textes depuis 2013 ; l'indemnité journalière des
    seuls artisans de 1995 à 2000, des libéraux depuis 2021, que l'avocat ne
    paie pas."""
    plafond = 40_000.0

    def taux(famille, jour, niveau):
        revenu = niveau * plafond
        return prelevements.maladie_independant(famille, jour, revenu, plafond) / revenu

    assert taux("commercant", dt.date(1985, 6, 1), 0.8) == pytest.approx(0.031 + 0.0845)
    assert taux("commercant", dt.date(1985, 6, 1), 2.0) == pytest.approx(
        (0.031 + 0.0845 * 2.0) / 2.0)
    # Le décret n° 91-745 vaut à l'échéance du 1er octobre 1991, et le décret
    # n° 92-295 porte 9,75 % à celle du 1er octobre 1992 : l'IPP les avance.
    assert taux("commercant", dt.date(1991, 9, 1), 0.8) == pytest.approx(0.031 + 0.0885)
    assert taux("commercant", dt.date(1991, 11, 1), 0.8) == pytest.approx(0.031 + 0.0915)
    assert taux("commercant", dt.date(1993, 6, 1), 0.8) == pytest.approx(0.031 + 0.0975)
    assert taux("liberal", dt.date(1984, 6, 1), 0.8) == pytest.approx(0.037 + 0.0795)
    assert taux("liberal", dt.date(1984, 11, 1), 0.8) == pytest.approx(0.031 + 0.0845)
    assert taux("artisan", dt.date(1996, 6, 1), 0.8) - taux("commercant", dt.date(1996, 6, 1),
                                                             0.8) == pytest.approx(0.005)
    assert taux("commercant", dt.date(2015, 6, 1), 0.8) == pytest.approx(0.065 + 0.007)
    # 2018 : le taux réduit sous 40 % du plafond, et 6,5 % sur tout le revenu
    # au-delà de cinq plafonds ; la fraction au-delà seulement depuis mai 2020.
    assert taux("commercant", dt.date(2018, 6, 1), 0.2) == pytest.approx(
        0.0085 + (0.022 + 0.05 / 1.1 * 0.4 - 0.0085) / 2.0)
    assert taux("commercant", dt.date(2018, 6, 1), 6.0) == pytest.approx(0.065)
    assert taux("commercant", dt.date(2021, 6, 1), 6.0) == pytest.approx(
        (0.072 * 5.0 + 0.065) / 6.0)
    assert taux("liberal", dt.date(2022, 6, 1), 0.3) == pytest.approx(0.003)
    assert taux("avocat", dt.date(2022, 6, 1), 0.3) == 0.0
    # Décret n° 2026-1179, articles 1er et 14 : 0,40 % depuis le 1er janvier
    # 2027, sous trois plafonds ; l'avocat, qui paie la même maladie, n'en paie pas.
    for jour, attendu in ((dt.date(2026, 12, 1), 180.0), (dt.date(2027, 1, 1), 240.0)):
        assert (prelevements.maladie_independant("liberal", jour, 60_000.0, 48_060.0)
                - prelevements.maladie_independant("avocat", jour, 60_000.0, 48_060.0)
                ) == pytest.approx(attendu)
    assert taux("commercant", dt.date(1969, 6, 1), 0.8) == 0.0

    def famille(jour, niveau):
        revenu = niveau * plafond
        return prelevements.famille_independant(jour, revenu, plafond) / revenu

    assert famille(dt.date(1990, 6, 1), 0.8) == pytest.approx(0.021 + 0.049)
    assert famille(dt.date(2010, 6, 1), 0.8) == pytest.approx(0.054)
    assert famille(dt.date(2016, 6, 1), 1.25) == pytest.approx(0.0215 + 0.031 / 2.0)
    assert famille(dt.date(2016, 6, 1), 0.8) == pytest.approx(0.0215)
    # Forfaitaire avant 1974, que l'IPP ne chiffre pas : ses taux de 1974 valent
    # en deçà.
    assert famille(dt.date(1970, 6, 1), 0.8) == famille(dt.date(1975, 6, 1), 0.8)


def test_la_csg_d_un_independant_porte_sur_ses_cotisations_jusqu_en_2024(historique, prelevements):
    """Jusqu'en 2024, la CSG et la CRDS d'un indépendant portent sur son revenu
    augmenté de ses cotisations personnelles (L. 136-3) ; depuis l'assiette
    unique, sur son revenu."""
    plafond, revenu, autres = 46_000.0, 40_000.0, 9_000.0
    for annee, ajoutees in ((1995, True), (2024, True), (2025, False)):
        jour = dt.date(annee, 6, 1)
        cotisations = (prelevements.maladie_independant("commercant", jour, revenu, plafond)
                       + prelevements.famille_independant(jour, revenu, plafond))
        taux = historique.salaires["csg"].valeur(jour) + historique.salaires["crds"].valeur(jour)
        assiette = revenu + (autres + cotisations if ajoutees else 0.0)
        assert prelevements.hors_retraite("commercant", jour, revenu, plafond, autres) == (
            pytest.approx(cotisations + taux * assiette)), annee


def test_le_net_d_un_independant_suit_les_prelevements_de_son_annee(
        simulateur, portage, simulateur_du_portage):
    """L'année courante, le net d'un commerçant est celui de sa fiche de paie ;
    en 1985, il perd 11,55 % de maladie et 9 % d'allocations familiales sous le
    plafond, et pas de CSG. La carrière se bâtit des deux côtés, des mêmes
    options : le portage en calcule les nets, le Python ce que la fiche de
    l'année en attend."""
    options = dict(annee_naissance=1950, sexe="H", affiliation="commercant", age_debut=21,
                   age_liquidation=64, niveau_salaire=1.0)
    carriere = simulateur.carriere_simple(**options)
    nets = portage.revenus_nets(simulateur_du_portage,
                                _au_portage(simulateur_du_portage, **options))
    courante = simulateur.parametres.annee_courante
    jeune = _au_portage(
        simulateur_du_portage, annee_naissance=1975, sexe="H", affiliation="commercant",
        age_debut=25, age_liquidation=64, niveau_salaire=1.0)
    revenu = portage.revenus_d_activite(jeune)[courante]
    fiche = fiche_depuis_brut(simulateur.parametres.racine_donnees, simulateur.macro,
                              simulateur.catalogue, simulateur.affiliations, "commercant",
                              courante, revenu)
    assert portage.revenus_nets(simulateur_du_portage, jeune)[courante] == pytest.approx(
        fiche.net, rel=1e-12)
    ligne = next(l for l in carriere.lignes if l.annee == 1985)
    fiche_1985 = fiche_depuis_brut(simulateur.parametres.racine_donnees, simulateur.macro,
                                   simulateur.catalogue, simulateur.affiliations,
                                   "commercant", 1985, ligne.revenu_annualise)
    refaits = sum(l.salarie for l in fiche_1985.lignes if l.code in REFAITS)
    plafond = simulateur.macro.plafond_securite_sociale(1985)
    assert ligne.revenu_annualise < plafond
    attendu = fiche_1985.net + refaits - ligne.revenu_annualise * (0.031 + 0.0845 + 0.09)
    assert nets[1985] == pytest.approx(attendu * ligne.fraction_annee, rel=1e-9)


def test_chaque_marche_dit_son_ancrage_au_journal_officiel():
    """Chaque marche porte le texte du Journal officiel qu'elle cite, tel que
    l'index JORF de la DILA le trouve à la date que l'IPP annonce (``jorf``), ou
    ce qui manque pour l'y trouver (``ancrage``) : la cotisation maladie des
    pensions de 1980 est le décret n° 80-298, publié le 26 avril 1980 ; la date
    de publication du décret n° 2012-853, que l'IPP met un an trop tard, se
    voit."""
    contenu = charger_yaml(RACINE_DONNEES / CHEMIN)
    for partie in ("pensions", "salaires", "independants"):
        for nom, marches in contenu[partie].items():
            for marche in marches:
                assert ("jorf" in marche) != ("ancrage" in marche), (partie, nom, marche["depuis"])
    assert contenu["pensions"]["maladie_regime_general"][0]["jorf"] == "JORFTEXT000000328902"
    solidarite = {m["depuis"]: m for m in contenu["salaires"]["solidarite_public"]}
    assert "2012-07-06" in solidarite["2012-07-01"]["ancrage"]
    fonction_publique = {m["depuis"]: m for m in contenu["pensions"]["maladie_fonction_publique"]}
    assert fonction_publique["1988-07-01"]["jorf"] == "JORFTEXT000000693584"


def _decrets():
    """La garde des décrets qu'aucune marche ne rejoint."""
    sys.path.insert(0, str(RACINE_PROJET / "scripts" / "fetch"))
    import decrets_des_prelevements

    return decrets_des_prelevements


def test_chaque_decret_des_taux_rejoint_une_marche_ou_dit_pourquoi():
    """Chaque décret du Journal officiel que la requête de la garde ramène
    depuis 1967 — son titre annonce les taux d'une cotisation maladie, de
    veuvage, d'allocations familiales, des pensionnés ou des retraités — est
    cité par une marche, ou dit ce qu'il fait à l'histoire : rien, le plus
    souvent, ou ce qu'elle ne porte pas encore. Comme ``ipp_taux_cotisation.py``
    pour la vieillesse, quand l'index JORF est là (``python
    scripts/fetch/dila_index.py jorf --recuperer``). Aucun décret n'est déclaré
    que la requête ne ramène pas, ou qu'une marche cite."""
    chemin = RACINE_DONNEES / "brut" / "dila" / "jorf.sqlite"
    if not chemin.exists():
        pytest.skip("l'index JORF n'est pas là")
    decrets = _decrets()
    contenu = charger_yaml(RACINE_DONNEES / CHEMIN)
    marches = [marche for partie in ("pensions", "salaires", "independants")
               for serie in contenu[partie].values() for marche in serie]
    base = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    try:
        assert decrets.decrets_ignores(base, marches) == []
        ramenes = {decrets.cle(ident, titre) for ident, _, titre in decrets.candidats(base)}
        cites = decrets.numeros_cites(base, marches)
    finally:
        base.close()
    sans_effet, en_suspens = set(decrets.DECRETS_SANS_EFFET), set(decrets.DECRETS_EN_SUSPENS)
    assert not sans_effet & en_suspens
    assert sans_effet | en_suspens <= ramenes
    assert not (sans_effet | en_suspens) & cites


def test_une_pension_nette_suit_les_prelevements_de_chaque_annee(
        portage, simulateur_du_portage):
    """Partie en 2014 : sa pension perd 7,4 % et la maladie des
    complémentaires en 2015, 9,1 % et la même maladie depuis 2018, dernière
    marche tenue au-delà."""
    comparaison = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1950, sexe="H",
        affiliation="salarie_prive_non_cadre", age_debut=21, age_liquidation=64,
        niveau_salaire=1.0))
    taux = portage.prelevements_par_annee(simulateur_du_portage, comparaison)
    courant = portage.taux_de_prelevement(simulateur_du_portage, comparaison.actuel)
    maladie = courant - 0.091
    assert taux[2015] == pytest.approx(0.066 + 0.005 + 0.003 + maladie)
    assert taux[2040] == pytest.approx(courant)
    convention = portage.convention_nette(simulateur_du_portage, comparaison)
    assert convention.nette
    assert convention.retenu(2015) == pytest.approx(1.0 - taux[2015])


# -- La date d'effet des marches de l'IPP (action 138, étape 9) -----------------

def _dates():
    """La garde des dates d'effet des marches de l'IPP."""
    sys.path.insert(0, str(RACINE_PROJET / "scripts" / "fetch"))
    import dates_des_marches

    return dates_des_marches


def test_des_mots_disent_leur_date_d_effet():
    """Des mots disent une date écrite en lettres ou en chiffres ; le lendemain
    de celle que précède « postérieures au » ou « jusqu'au » ; l'année la plus
    proche d'un jour et d'un mois qui n'ont pas la leur ; le 1er janvier d'une
    année ou d'un exercice."""
    dites = _dates().dates_dites
    assert "1980-07-01" in dites("VERSES AU TITRE DES PERIODES POSTERIEURES AU 30-06-1980")
    assert "2001-01-01" in dites("dues au titre des périodes d'activité postérieures au "
                                 "31 décembre 2000")
    assert "1991-07-01" in dites("versés à compter du 1er juillet 1991")
    assert "1998-01-01" in dites("aux revenus perçus à compter du 1 er janvier 1998")
    assert "1979-08-01" in dites("DU 01-08 AU 31-12-1979")
    assert "2018-10-01" in dites("Pour l'année 2018, [...] à compter du 1er octobre")
    assert "1990-01-01" in dites("dues au titre de l'année 1990")
    assert "2007-01-01" in dites("cotisations exigibles à partir de l'exercice 2007")
    assert "1991-01-01" not in dites("versés à compter du 1er juillet 1991")
    assert dites("Art. L. 136-1, 2,4 p. 100, 29784F") == set()


def test_chaque_marche_de_l_ipp_dit_sa_date_ou_pourquoi():
    """Chaque marche de l'IPP a sa date lue dans un document de l'index — un
    article, la notice ou le titre d'un texte du JORF, une version d'article de
    LEGI —, ou dit pourquoi elle ne l'est pas ; aucune ne l'est deux fois, et
    aucune date lue ou déclarée ne vise une marche que la donnée n'a pas."""
    dates = _dates()
    marches = _script().marches_de_l_ipp(charger_yaml(RACINE_DONNEES / CHEMIN))
    lues, non_lues = dates.cles(dates.DATES_LUES), dates.cles(dates.DATES_NON_LUES)
    assert len(lues) == sum(len(series) for _, series, _, _ in dates.DATES_LUES)
    assert len(non_lues) == sum(len(series) for _, series, _ in dates.DATES_NON_LUES)
    assert not lues & non_lues
    assert lues | non_lues == set(marches)
    assert dates.marches_sans_date(marches) == []


def test_les_dates_lues_se_relisent_dans_l_index():
    """Les mots de chaque date lue sont dans le titre ou le texte du document de
    l'index qu'elle nomme, et ils disent la date de ses marches, quand les index
    sont là (``python scripts/fetch/dila_index.py jorf --recuperer``, de même
    ``legi``)."""
    bases = {}
    for nom in ("legi", "jorf"):
        chemin = RACINE_DONNEES / "brut" / "dila" / f"{nom}.sqlite"
        if chemin.exists():
            bases[nom] = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    if not bases:
        pytest.skip("les index LEGI et JORF ne sont pas là")
    dates = _dates()
    relues = 0
    try:
        for depuis, series, identifiant, mots in dates.DATES_LUES:
            assert depuis in dates.dates_dites(mots), (depuis, series)
            base = bases.get("legi" if identifiant.startswith("LEGI") else "jorf")
            if base is None:
                continue
            lu = base.execute("select titre, texte from doc where id = ?",
                              (identifiant,)).fetchone()
            assert lu, (depuis, series, identifiant)
            texte = " ".join(f"{lu[0]} {lu[1]}".split())
            assert " ".join(mots.split()) in texte, (depuis, series, identifiant)
            relues += 1
    finally:
        for base in bases.values():
            base.close()
    assert relues


def test_le_seuil_de_solidarite_suit_le_point_de_mars_et_de_septembre_1988(historique):
    """La valeur du point est fixée « à compter du 1er mars 1988 », puis « à
    compter du 1er septembre 1988 » (décret n° 85-1148, article 3, LEGI) ; le
    seuil de la contribution de solidarité, que l'IPP tient du Fonds de
    solidarité, change avec elle, et non le 21 et le 23 du mois."""
    seuil = historique.salaires["solidarite_public"]
    for jour, francs in ((dt.date(1988, 2, 29), 5621.5), (dt.date(1988, 3, 1), 5677.75),
                         (dt.date(1988, 8, 31), 5677.75), (dt.date(1988, 9, 1), 5734.0)):
        assert seuil.valeur(jour, "seuil_mensuel") == pytest.approx(francs / 6.55957, abs=0.006), jour


def test_l_ancrage_prend_le_texte_cite_et_non_celui_qui_le_vise():
    """Le texte que l'IPP cite, et non un texte du même jour dont le titre le
    vise : la fin de la contribution de solidarité est la loi de finances pour
    2018, et non le décret n° 2017-1889 « pris en application de l'article 113
    de la loi n° 2017-1837 »."""
    contenu = charger_yaml(RACINE_DONNEES / CHEMIN)
    solidarite = {m["depuis"]: m for m in contenu["salaires"]["solidarite_public"]}
    assert solidarite["2018-01-01"]["jorf"] == "JORFTEXT000036339197"


def test_le_seuil_de_solidarite_suit_l_indice_brut_259_de_1988_a_1990(historique):
    """Le seuil est le traitement « afférent à l'indice brut 259 » (loi
    n° 82-939, article 4, de 1987 à 1997, LEGI). L'indice majoré qui lui répond
    gagne deux points le 1er octobre 1988 (décret n° 88-1067) et un le
    1er février 1989 (décret n° 89-64), comme ceux des indices bruts 100, 175,
    209 et 308 que nomment les articles 7 à 9 du décret n° 85-1148 ; le point
    passe à 27 798 F le 1er mars 1989. Posé à la main, le traitement annuel,
    arrondi au franc : 27 523 F × 2,52 = 69 358 F ; × 2,53 = 69 633 F ;
    27 798 F × 2,53 = 70 329 F ; 28 129 F × 2,53 = 71 166 F, et non l'indice 254
    que l'IPP prend dès septembre 1989, qui ne vient qu'avec le point du
    1er janvier 1990 (décret n° 90-321) : 28 270 F × 2,54 = 71 806 F."""
    seuil = historique.salaires["solidarite_public"]
    for jour, annuel in ((dt.date(1988, 9, 30), 68_808), (dt.date(1988, 10, 1), 69_358),
                         (dt.date(1989, 1, 31), 69_358), (dt.date(1989, 2, 1), 69_633),
                         (dt.date(1989, 2, 28), 69_633), (dt.date(1989, 3, 1), 70_329),
                         (dt.date(1989, 8, 31), 70_329), (dt.date(1989, 9, 1), 71_166),
                         (dt.date(1989, 12, 31), 71_166), (dt.date(1990, 1, 1), 71_806)):
        assert seuil.valeur(jour, "seuil_mensuel") == pytest.approx(
            annuel / 12 / 6.55957, abs=0.006), jour


def test_le_seuil_de_solidarite_suit_les_baremes_a_de_1990_et_de_1991(historique):
    """Un barème A vaut jusqu'au suivant : le décret n° 91-1191 remplace, à
    l'article 1er du décret n° 82-1105, « à compter du 1er janvier 1990 » par
    « à compter du 1er août 1991 », et le décret n° 98-462 ces mots par « à
    compter du 1er juillet 1998 ». L'indice brut 259 reste donc à l'indice
    majoré 254 en février 1991, où l'IPP prend sans référence le 259, et passe
    à 256 avec les deux points du 1er août 1991, et non à 261. Posé à la main,
    au point de chaque date (décret n° 85-1148, article 3 ; en 1994, celui des
    indices majorés jusqu'à 275), le traitement annuel arrondi au franc :
    28 973 F × 2,54 = 73 591 F jusqu'au 31 juillet 1991 ; puis, à 2,56,
    29 118 F, 74 542 F ; 29 408 F, 75 284 F ; 29 784 F, 76 247 F ; 30 190 F,
    77 286 F ; 30 711 F, 78 620 F ; 31 018 F, 79 406 F ; 31 173 F, 79 803 F ;
    31 422 F, 80 440 F ; 31 799 F, 81 405 F ; 32 244 F, 82 545 F ; 32 405 F,
    82 957 F ; 32 567 F, 83 372 F, jusqu'au 31 décembre 1997."""
    seuil = historique.salaires["solidarite_public"]
    for jour, annuel in ((dt.date(1991, 1, 31), 73_591), (dt.date(1991, 2, 1), 73_591),
                         (dt.date(1991, 7, 31), 73_591), (dt.date(1991, 8, 1), 74_542),
                         (dt.date(1991, 11, 1), 75_284), (dt.date(1992, 2, 1), 76_247),
                         (dt.date(1992, 10, 1), 77_286), (dt.date(1993, 2, 1), 78_620),
                         (dt.date(1994, 1, 1), 79_406), (dt.date(1994, 8, 1), 79_803),
                         (dt.date(1994, 12, 1), 80_440), (dt.date(1995, 3, 1), 81_405),
                         (dt.date(1995, 11, 1), 82_545), (dt.date(1997, 3, 1), 82_957),
                         (dt.date(1997, 10, 1), 83_372), (dt.date(1997, 12, 31), 83_372)):
        assert seuil.valeur(jour, "seuil_mensuel") == pytest.approx(
            annuel / 12 / 6.55957, abs=0.006), jour


def test_les_baremes_a_et_les_points_du_seuil_se_relisent_dans_l_index():
    """Les mots qui datent chaque barème A, et ceux qui fixent le point de
    chaque marche du seuil de 1991 à 1997, sont dans le document de l'index
    qu'ils nomment ; les seconds disent le point et la date de leur marche,
    quand les index sont là. La marche porte le texte qu'elle cite."""
    script = _script()
    contenu = charger_yaml(RACINE_DONNEES / CHEMIN)
    solidarite = {str(m["depuis"]): m for m in contenu["salaires"]["solidarite_public"]}
    assert "1991-02-01" not in solidarite
    assert solidarite["1991-08-01"]["jorf"] == "JORFTEXT000000538342"
    assert solidarite["1994-01-01"]["ancrage"] == "lue dans LEGI (LEGIARTI000006454438)"
    assert [depuis for depuis, *_ in script.POINTS_DU_SEUIL] == [
        "1991-08-01", "1991-11-01", "1992-02-01", "1992-10-01", "1993-02-01", "1994-01-01",
        "1994-08-01", "1994-12-01", "1995-03-01", "1995-11-01", "1997-03-01", "1997-10-01"]
    bases = {}
    for nom in ("legi", "jorf"):
        chemin = RACINE_DONNEES / "brut" / "dila" / f"{nom}.sqlite"
        if chemin.exists():
            bases[nom] = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    if not bases:
        pytest.skip("les index LEGI et JORF ne sont pas là")
    dates = _dates()
    try:
        lus = [(identifiant, mots) for _, _, identifiant, mots in script.BAREMES_A]
        for depuis, point, _, identifiant, mots in script.POINTS_DU_SEUIL:
            assert depuis in dates.dates_dites(mots), depuis
            assert f"{point:,}".replace(",", " ") in mots or str(point) in mots, depuis
            lus.append((identifiant, mots))
        for identifiant, mots in lus:
            base = bases.get("legi" if identifiant.startswith("LEGI") else "jorf")
            if base is None:
                continue
            lu = base.execute("select titre, texte from doc where id = ?",
                              (identifiant,)).fetchone()
            assert lu, identifiant
            assert " ".join(mots.split()) in " ".join(f"{lu[0]} {lu[1]}".split()), identifiant
    finally:
        for base in bases.values():
            base.close()


def test_un_arrete_s_ancre_a_son_jour_et_a_ce_qu_il_agree():
    """Un arrêté n'a pas de numéro, et son jour en nomme d'autres : la
    convention d'assurance chômage de 1993 n'est pas agréée par l'arrêté du
    même jour sur les pharmaciens inspecteurs, ni celle de 2006 par celui qui
    agrée l'accord des apprentis du secteur public. Le titre d'un arrêté dit
    aussi le risque de sa série et la convention qu'il agrée : celui de 1993
    est l'article que l'index publie le 5 janvier, comme l'IPP le dit."""
    contenu = charger_yaml(RACINE_DONNEES / CHEMIN)
    chomage = {m["depuis"]: m for m in contenu["salaires"]["chomage_prive"]}
    assert chomage["1993-08-01"]["jorf"] == "JORFARTI000001192740"
    assert chomage["2006-01-01"]["jorf"] != "JORFTEXT000000454533"
    assert chomage["1985-07-01"]["jorf"] == "JORFTEXT000000497155"
    assert chomage["1997-01-01"]["jorf"] == "JORFARTI000001797659"
    chemin = RACINE_DONNEES / "brut" / "dila" / "jorf.sqlite"
    if not chemin.exists():
        pytest.skip("l'index JORF n'est pas là")
    base = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    try:
        titre = base.execute("select titre from doc where id = ?",
                             (chomage["2006-01-01"]["jorf"],)).fetchone()[0]
    finally:
        base.close()
    assert titre.startswith("Arrêté du 23 février 2006 portant agrément de la convention du "
                            "18 janvier 2006 relative à l'aide au retour à l'emploi et à "
                            "l'indemnisation du chômage")


# -- La CSG déductible et le net imposable (action 138, étape 5) ----------------

def _script():
    """Le récupérateur, qui dit ce que les textes déduisent."""
    sys.path.insert(0, str(RACINE_PROJET / "scripts" / "fetch"))
    import ipp_prelevements_sociaux

    return ipp_prelevements_sociaux


def test_la_csg_deductible_est_celle_des_textes(historique, courants):
    """La part de la CSG que le revenu imposable déduit (CGI, art. 154
    quinquies), à chaque date où les textes la disent : rien avant 1997, un
    point en 1997, puis la part de l'assurance maladie. Sa dernière marche,
    6,8 points d'un revenu d'activité, est celle de la fiche de paie du site."""
    for texte in _script().DEDUCTIBLE_AUX_TEXTES:
        jour = dt.date.fromisoformat(texte["depuis"])
        for cle, attendu in texte["taux"].items():
            partie, nom = cle.split(".")
            serie = getattr(historique, partie)[nom]
            assert serie.valeur(jour, "deductible") == pytest.approx(attendu), (cle, jour)
    avant = dt.date(1996, 12, 1)
    assert historique.salaires["csg"].valeur(avant, "deductible") == 0.0
    for taux in ("plein", "median", "reduit"):
        assert historique.csg_deductible_pension(avant, taux) == 0.0
    for profil in ("salarie_prive", "agent_seul", "independant"):
        assert historique.salaires["csg"].valeur(APRES, "deductible") == pytest.approx(
            courants.profil(profil).csg_deductible), profil


def test_les_parts_deductibles_se_lisent_dans_legi():
    """Les versions de l'article 154 quinquies, et de L. 136-8 pour 1998, que
    le récupérateur cite disent, mot pour mot, la part qu'il en tire, quand
    l'index LEGI est là (``python scripts/fetch/dila_index.py legi --recuperer``)."""
    base = RACINE_DONNEES / "brut" / "dila" / "legi.sqlite"
    if not base.exists():
        pytest.skip("l'index LEGI n'est pas là")
    connexion = sqlite3.connect(f"file:{base}?mode=ro", uri=True)
    try:
        for texte in _script().DEDUCTIBLE_AUX_TEXTES:
            lus = [connexion.execute("select texte from doc where id = ?", (identifiant,))
                   .fetchone() for identifiant in texte["legi"]]
            assert all(lus), texte["legi"]
            tout = " ".join(" ".join(lu[0].replace("\u202f", " ").replace("\xa0", " ").split())
                            for lu in lus)
            for mots in texte["lu"]:
                assert mots in tout, (texte["depuis"], mots)
    finally:
        connexion.close()


def test_le_salaire_imposable_de_l_annee_courante_est_celui_de_la_fiche(
        simulateur, courants, portage, simulateur_du_portage):
    """L'année courante, le salaire imposable est le brut de la fiche de paie
    moins ses cotisations et sa CSG déductible, sur le brut abattu de 1,75 %
    et sur la part patronale de la complémentaire santé ; cette part patronale
    s'y ajoute (CGI, art. 83, 1° quater, dernier alinéa) : la salariale, que
    la fiche compte dans les cotisations, s'en déduit."""
    carriere = _au_portage(
        simulateur_du_portage, annee_naissance=1970, sexe="H",
        affiliation="salarie_prive_non_cadre", age_debut=21, age_liquidation=67,
        niveau_salaire=1.0)
    imposables = portage.revenus_imposables(simulateur_du_portage, carriere)
    bruts = portage.revenus_d_activite(carriere)
    courante = simulateur.parametres.annee_courante
    fiche = fiche_depuis_brut(simulateur.parametres.racine_donnees, simulateur.macro,
                              simulateur.catalogue, simulateur.affiliations,
                              "salarie_prive_non_cadre", courante, bruts[courante])
    profil = courants.profil("salarie_prive")
    cotisations = sum(l.salarie for l in fiche.lignes if l.code != "csg_crds")
    sante = next(l for l in fiche.lignes if l.code == "complementaire_sante").employeur
    assiette = fiche.brut * (1.0 - profil.abattement_frais[0].taux) + sante
    assert imposables[courante] == pytest.approx(
        fiche.brut - cotisations - profil.csg_deductible * assiette + sante, rel=1e-9)
    assert set(imposables) == set(portage.revenus_nets(simulateur_du_portage, carriere))


def test_ce_qu_un_salaire_paie_sans_le_deduire_suit_les_textes(prelevements, simulateur):
    """Sous le plafond, ce que la paie retire sans que le revenu imposable le
    déduise : toute la CSG jusqu'en 1996, la CRDS depuis 1996 ; 2,4 points de
    CSG depuis 1997, sur le brut abattu de 5 % en 1998, de 3 % en 2005, de
    1,75 % depuis 2012. La contribution de solidarité d'un agent public se
    déduit (CGI, art. 83, 2° ter) ; la CSG d'un indépendant porte sur son
    revenu augmenté de ses cotisations."""
    for annee, part in ((1990, 0.0), (1995, 0.024), (1997, 0.029), (1998, 0.029 * 0.95),
                        (2005, 0.029 * 0.97), (2012, 0.029 * 0.9825), (2020, 0.029 * 0.9825)):
        plafond = simulateur.macro.plafond_securite_sociale(annee)
        for famille in ("prive", "contractuel", "agent"):
            assert prelevements.non_deductibles_annuel(famille, annee, 0.8 * plafond, plafond) == (
                pytest.approx(part * 0.8 * plafond)), (famille, annee)
    jour, plafond, revenu, autres = dt.date(2020, 6, 1), 41_136.0, 40_000.0, 9_000.0
    cotisations = (prelevements.maladie_independant("commercant", jour, revenu, plafond)
                   + prelevements.famille_independant(jour, revenu, plafond))
    assert prelevements.non_deductibles("commercant", jour, revenu, plafond, autres) == (
        pytest.approx(0.029 * (revenu + autres + cotisations)))


def test_la_pension_imposable_suit_la_csg_deductible_de_chaque_annee(
        portage, simulateur_du_portage):
    """Partie en 2014, la pension d'un salarié du privé est imposable moins
    4,2 % de CSG et la maladie de sa part complémentaire jusqu'en 2017, moins
    5,9 % depuis : la CRDS, la CASA et 2,4 points de CSG restent imposables.
    Celle d'une fonctionnaire partie en 1995 ne déduit que sa maladie jusqu'en
    1996, un point de CSG de plus en 1997, 3,8 points seuls depuis 1998."""
    comparaison = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1950, sexe="H",
        affiliation="salarie_prive_non_cadre", age_debut=21, age_liquidation=64,
        niveau_salaire=1.0))
    parts = portage.parts_imposables_par_annee(simulateur_du_portage, comparaison)
    prelevements = portage.prelevements_par_annee(simulateur_du_portage, comparaison)
    assert set(parts) == set(prelevements)
    maladie = prelevements[2015] - (0.066 + 0.005 + 0.003)
    assert maladie > 0.0
    assert parts[2015] == pytest.approx(1.0 - 0.042 - maladie)
    assert parts[2020] == pytest.approx(1.0 - 0.059 - maladie)
    assert prelevements[2020] - (1.0 - parts[2020]) == pytest.approx(0.024 + 0.005 + 0.003)
    fonctionnaire = simulateur_du_portage.simuler(_au_portage(
        simulateur_du_portage, annee_naissance=1940, sexe="F",
        affiliation="fonctionnaire_etat_actif", age_debut=22, age_liquidation=55,
        niveau_salaire=1.0))
    parts = portage.parts_imposables_par_annee(simulateur_du_portage, fonctionnaire)
    assert parts[1995] == pytest.approx(1.0 - 0.0265)
    assert parts[1997] == pytest.approx(1.0 - 0.01 - 0.028)
    assert parts[1998] == pytest.approx(1.0 - 0.038)


def test_la_csg_que_rend_la_proposition_baisse_la_part_deductible(
        portage, simulateur_du_portage):
    """Après la bascule, le scénario 6 laisse un net plus fort du même brut ;
    son net imposable garde la part non déductible du droit en vigueur."""
    carriere = _au_portage(
        simulateur_du_portage, annee_naissance=1985, sexe="H",
        affiliation="salarie_prive_cadre", age_debut=22, age_liquidation=64,
        niveau_salaire=1.0)
    nets = portage.revenus_nets(simulateur_du_portage, carriere)
    imposables = portage.revenus_imposables(simulateur_du_portage, carriere)
    nets_6 = portage.revenus_nets(simulateur_du_portage, carriere, proposition=True)
    imposables_6 = portage.revenus_imposables(simulateur_du_portage, carriere,
                                              proposition=True)
    apres = [annee for annee in nets if nets_6[annee] > nets[annee] + 1.0]
    assert apres
    for annee in apres:
        assert imposables_6[annee] - nets_6[annee] == pytest.approx(
            imposables[annee] - nets[annee]), annee
