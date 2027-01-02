"""Tests du contenu du site.

Le site tourne entièrement dans le navigateur, et son texte n'est écrit qu'une
fois, en JavaScript (``moteur/js/pages.js`` et ``gabarit.js``). Ces tests le
lisent là où il est, par :mod:`retraite_notionnelle.web.site` ; ce qu'ils
confrontent aux pages vient du Python : les agrégats, qui ne se calculent
que là, et les simulations du jumeau du moteur, que les témoins tiennent au
bit près sur le JavaScript, qui fait foi (note de décision 0005) — sur la
carrière que le portage bâtit de la saisie, par le pont : la saisie n'a plus
qu'un exemplaire, le sien (action 161, étape 6).

Trois fichiers le testent : celui-ci, les pages, leur rendu et ce que le
site charge ; ``test_web_saisie.py``, la saisie ; ``test_web_revues.py``,
les revues du 15 septembre 2026 et ce qu'elles ont fait naître. Ce qu'ils
se partagent est dans ``outils_web.py``.
"""

from __future__ import annotations

import dataclasses
import html
import itertools
import json
import math
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

import pytest

from retraite_notionnelle import fabrique
from retraite_notionnelle.cout import COMPOSANTE_GARANTIE
from retraite_notionnelle.donnees.bilan import EcartsFiges
from retraite_notionnelle.donnees.chargement import (
    DonneeInsuffisante,
    charger_periodes_non_travaillees,
)
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.remuneration import charger_prelevements
from retraite_notionnelle.web.site import Donnee, disponible, module, rendre, site
from outils_pont import RefusDuPortage, Saisies, saisie_du_portage
from outils_web import (
    FEUILLE_DE_STYLE, LIGNE_D_UN_AUTRE_METIER, SIMULATION_TEMOIN, TITRES, _hors_depliants,
    _sans_blocs, contexte, g, montants_du_portage, page, page_et_routeur, pages, saisies,
)


#: Le site, en JavaScript : ses pages et ses modules se lisent par node
#: (``web/site.py``), le Python ne les rendant plus depuis la phase 8. Sans
#: node, rien du site ne se lit, et ses tests sont sautés.
pytestmark = pytest.mark.skipif(not disponible(),
                                reason="node absent : le site ne se lit pas sans lui")
#: La saisie du portage : ses bornes, ses menus, sa classe.
SAISIE = module("saisie")


# -- pages -------------------------------------------------------------------


@pytest.mark.parametrize("chemin", ["/", "/simuler", "/cas-types", "/methode"])
def test_les_pages_repondent(page, chemin):
    texte = page(chemin)
    assert "Retraite à comptes notionnels" in texte


def test_accueil_sans_parametres_ne_calcule_rien(page):
    """Une visite nue montre le formulaire, pas des résultats surgis de nulle part."""
    texte = page("/simuler")
    # Le titre de la page est devenu son affiche ; la carte qui porte les
    # champs s'intitule « Votre carrière ».
    assert "Votre carrière, calculée" in texte
    assert 'name="naissance"' in texte
    assert "Résultats" not in texte


def test_l_accueil_ne_dit_plus_le_rendement_le_meme_pour_tous(page):
    """« Le rendement est le même pour tous » quitte l'accueil (action 186,
    décision 128) : vraie de l'indexation d'une année, fausse à quelques
    dixièmes près sur une vie entière."""
    texte = page("/")
    assert "En quoi ce serait plus juste" in texte
    assert "rendement est le même pour tous" not in texte


def test_simulation_affiche_les_quatre_systemes(page):
    """Les quatre systèmes comparés, nommés par leur assiette.

    Les libellés ont changé à la refonte : « Notionnel rétroactif » ne disait
    rien à qui n'avait pas lu la page Méthode. Ce qui distingue un système de
    l'autre est maintenant dans son titre — l'assiette, dite du point de vue
    du lecteur : ce qu'il a cotisé, sa part seule ou les deux —, et depuis
    quand la carrière est recalculée est dans la glose.
    """
    texte = page("/simuler", naissance=1960, statut="agent_sncf",
                 debut=20, liquidation=52)
    for attendu in ("1. Système de répartition actuel",
                    "2. Ce que vous avez cotisé, part salariale seule",
                    "3. Ce que vous avez cotisé, part salariale + patronale",
                    "4. La proposition du Parti libéral français",
                    "recalculée depuis 1941", "Résultats"):
        assert attendu in texte


def test_le_depliant_de_chaque_systeme_dit_de_quel_systeme_il_parle():
    """Ce que mesure chaque système se déplie sous sa carte (action 173) :
    quatre dépliants « Ce qu'il mesure » à la suite, qu'une synthèse vocale
    parcourt sans voir les cartes. Chacun lui dit de quel système il parle,
    dans un texte caché à l'œil, qui a déjà la carte sous les yeux."""
    corps = rendre("/simuler", {"naissance": "1975"})[1]
    sommaires = re.findall(r'<details class="mesure"><summary>(.*?)</summary>', corps, re.S)
    assert len(sommaires) == 4
    for sommaire, numero in zip(sommaires, "1234"):
        assert "Ce qu'il mesure" in sommaire
        assert re.search(rf'<span class="hors-ecran"> : {numero}\. [^<]+</span>', sommaire), \
            sommaire


def test_la_pension_etrangere_de_qui_reside_en_france_dit_ses_prelevements(page):
    """La pension suisse d'un résident de France paie la CSG, la CRDS et la
    CASA de la tranche de son foyer (CSS, L. 136-1 et L. 137-41 ;
    BOI-RES-RSA-000219) : au taux plein, 8,3 + 0,5 + 0,3 = 9,1 %, soit
    136,50 € par mois sur 1 500 €. Au Portugal, rien de cela."""
    requete = dict(naissance="1958-03-15", statut="salarie_prive_non_cadre",
                   debut="1980-01", liquidation="2022-04", pension_etrangere1_pays="CH",
                   pension_etrangere1="1500", pension_etrangere1_debut="2022-04")
    texte = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", page("/simuler", **requete))))
    assert "la CSG, la CRDS et la CASA" in texte
    assert "9,1 %" in texte and re.search(r"13[67] € par mois", texte), texte[:0]
    dehors = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", page("/simuler", **requete, residence="PT")))
    assert "la CSG, la CRDS et la CASA" not in dehors


def test_la_saisie_est_reinjectee_dans_le_formulaire(page):
    """L'adresse porte les paramètres : la page doit être rechargeable telle quelle.

    Les âges d'une adresse ancienne reviennent en dates, puisque c'est ce que le
    formulaire demande depuis qu'il porte des calendriers : né en 1955 —
    présumé le 15 janvier, et la page le dit —, entré à dix-huit ans, en
    janvier 1973, parti à cinquante-cinq, au 1er février 2010 (R. 351-37).
    """
    texte = page("/simuler", naissance=1955, statut="mineur",
                 debut=18, liquidation=55)
    assert 'id="naissance" name="naissance" value="1955-01-15"' in texte
    assert "jour présumé" in texte
    assert 'id="debut" name="debut" value="1973-01-01"' in texte
    assert 'id="liquidation" name="liquidation" value="2010-02-01"' in texte
    assert '<option value="mineur" selected data-fermeture="2010-09">' in texte


def test_le_calendrier_se_lit_et_se_rend(page):
    """Une carrière datée au mois : le formulaire la rend telle qu'elle a été
    saisie, et l'âge qu'elle fait s'écrit sous le champ. Né le 15 mars 1962,
    on commence à travailler en septembre 1984 à 22 ans et 6 mois, et l'on a
    64 ans et 3 mois révolus au 1er juillet 2026 : un départ se compte du
    mois qui suit l'anniversaire (R. 351-37)."""
    texte = page("/simuler", naissance="1962-03-15", debut="1984-09",
                 liquidation="2026-07")
    assert 'id="naissance" name="naissance" value="1962-03-15"' in texte
    assert 'id="debut" name="debut" value="1984-09-01"' in texte
    assert 'id="liquidation" name="liquidation" value="2026-07-01"' in texte
    assert "soit 22 ans et 6 mois" in texte
    assert "soit 64 ans et 3 mois" in texte
    assert "jour présumé" not in texte


def test_saisie_invalide_affiche_un_message_et_pas_de_trace(page):
    texte = page("/simuler", naissance=1700)
    assert "Saisie refusée" in texte
    assert "Traceback" not in texte


def test_carriere_impossible_est_signalee_sans_planter(page):
    texte = page("/simuler", naissance=1990, statut="salarie_prive_non_cadre",
                 debut=30, liquidation=45)
    assert "Traceback" not in texte


#: Le titre de la décomposition tel qu'il s'écrit dans la page : il y est le
#: résumé d'une section repliée, où les apostrophes sont échappées.
DECOMPOSITION = html.escape("D'où vient l'écart")


def test_la_decomposition_par_regle_d_indexation_est_presente(page):
    """Le point le plus contre-intuitif du modèle doit être exposé, pas caché."""
    texte = page("/simuler", naissance=1960, statut="salarie_prive_non_cadre",
                 debut=20, liquidation=62)
    assert DECOMPOSITION in texte
    assert "Triple lock inversé, tout en nominal" in texte
    assert texte.count("Rendement cumulé") >= 1


def test_pas_de_decomposition_si_l_indexation_est_deja_choisie(page):
    texte = page("/simuler", naissance=1960, statut="salarie_prive_non_cadre",
                 debut=20, liquidation=62, indexation="prix")
    assert DECOMPOSITION not in texte


# -- résultats bruts ---------------------------------------------------------
#
# Ce que la page publie sous « Les résultats complets en JSON », et que le
# portage JavaScript doit retrouver à l'identique.


def test_statuts_proposes():
    donnees = pages.statuts(site().contexte)
    codes = {entree["code"] for entree in donnees}
    assert "salarie_prive_non_cadre" in codes
    assert all(entree["libelle"] for entree in donnees)


def test_simulation_en_dictionnaire(saisies):
    donnees = saisies.simuler(
        {"naissance": "1975", "statut": "fonctionnaire_etat",
         "debut": "23", "liquidation": "64", "primes": "0.2"}
    ).dictionnaire()
    assert donnees["assure"]["annee_naissance"] == 1975
    scenarios = donnees["scenarios"]
    assert scenarios["actuel"]["pension_annuelle"] > 0
    assert scenarios["notionnel_retroactif"]["pension_annuelle"] > 0
    assert donnees["fiabilite"]


def test_un_statut_ferme_est_refuse_a_qui_y_entre_apres_la_fermeture(saisies):
    """Un jeune d'aujourd'hui ne peut pas se déclarer mineur.

    Le régime des mines est fermé aux recrutés depuis le 1er septembre 2010
    (décret n° 2010-975). Le routage le savait et envoyait ce mineur-là au
    régime général, en silence : la page affichait « Mineur » au-dessus d'une
    pension de salarié du privé. Le refus dit la date d'entrée, la date de
    fermeture et le statut de droit commun qui porte le même calcul. Le refus
    est celui du portage, qui bâtit la carrière.
    """
    with pytest.raises(RefusDuPortage) as refus:
        saisies.simuler(
            {"naissance": "2000", "statut": "mineur", "debut": "20", "liquidation": "64"})
    message = str(refus.value)
    assert "« Mineur »" in message
    assert "depuis septembre 2010" in message
    assert "commence en janvier 2020" in message
    assert "« Salarié du secteur privé, non cadre »" in message

    # Le même statut, pour qui y était avant : accepté, et au régime des mines.
    comparaison = saisies.simuler(
        {"naissance": "1980", "statut": "mineur", "debut": "20", "liquidation": "64"})
    regimes = {p.regime for p in comparaison.actuel.pensions_par_regime}
    assert "mines" in regimes


def test_la_fermeture_se_lit_au_mois_et_sur_la_date_d_entree(saisies):
    """La loi ferme la RATP « aux recrutés à compter du 1er septembre 2023 ».

    Né en décembre 2001, entré à vingt et un ans : décembre 2022, avant la
    fermeture, régime spécial. Un second métier commencé en octobre 2022 l'est
    aussi ; en octobre 2023, il est recruté après la fermeture.
    """
    def regimes(champs):
        return {p.regime for p in saisies.simuler(champs).actuel.pensions_par_regime}

    avant = {"naissance": "2001", "naissance_mois": "12", "statut": "agent_ratp",
             "debut": "21", "liquidation": "64"}
    assert "ratp" in regimes(avant)
    with pytest.raises(RefusDuPortage, match="septembre 2023"):
        regimes({**avant, "naissance": "2002", "naissance_mois": "9"})

    second_metier = {"naissance": "1975", "naissance_mois": "10",
                     "statut": "salarie_prive_non_cadre", "debut": "21",
                     "liquidation": "64", "metier2_debut": "47",
                     "metier2_statut": "agent_ratp", "metier2_salaire": "1"}
    assert "ratp" in regimes(second_metier)
    with pytest.raises(RefusDuPortage, match=r"Métier n° 2 : le statut"):
        regimes({**second_metier, "metier2_debut": "48"})


def test_changer_d_emploi_dans_l_entreprise_n_est_pas_y_entrer(page, saisies):
    """La SNCF ne recrute plus au statut depuis 2020 : l'agent de 2012 qui conduit des trains depuis 2022 y
    était déjà ; le salarié du privé n'y entre plus. Le menu et le calcul le disent de même, au relevé
    comme aux métiers."""
    champs = {"naissance": "1985", "statut": "agent_sncf", "debut": "27", "liquidation": "60",
              "metier2_debut": "37", "metier2_statut": "agent_sncf_conduite", "metier2_salaire": "1"}
    prive = {**champs, "statut": "salarie_prive_non_cadre"}
    assert {p.regime for p in saisies.simuler(champs).actuel.pensions_par_regime} == {"sncf"}
    with pytest.raises(RefusDuPortage, match="Métier n° 2 : le statut"):
        saisies.simuler(prive)
    fermee = '<option value="agent_sncf" disabled data-fermeture="2020-01"'
    assert fermee not in page("/simuler", **champs)
    assert fermee in page("/simuler", **prive)

    def releve(premier):
        return {"naissance": "1985", "liquidation": "60", "releve": "\n".join(
            f"{annee}:{premier if annee < 2022 else 'agent_sncf_conduite'}:30000"
            for annee in range(2012, 2025))}
    assert {p.regime for p in saisies.simuler(releve("agent_sncf")).actuel.pensions_par_regime} == {
        "sncf"}
    with pytest.raises(RefusDuPortage, match="fermé aux recrutés depuis 2020"):
        saisies.simuler(releve("salarie_prive_non_cadre"))


def test_le_releve_ne_demande_pas_le_mois_d_un_changement_d_emploi(page):
    """Le statut de la RATP ferme en septembre 2023 : le relevé doit dire le mois de qui y entre cette
    année-là, non de qui, agent depuis 2010, y change d'emploi."""
    def demande(premier):
        return "entree_agent_ratp_sedentaire" in page("/simuler", naissance=1985, liquidation=62,
            releve="\n".join(f"{annee}:{premier if annee < 2023 else 'agent_ratp_sedentaire'}:30000"
                             for annee in range(2010, 2025)))
    assert demande("salarie_prive_non_cadre")
    assert not demande("agent_ratp")


def test_le_menu_des_statuts_est_date(page, saisies):
    """Chaque statut dit entre quelles dates il se déclare, et le menu grise
    ceux que l'entrée saisie ferme — sauf la sélection, qu'un navigateur
    n'enverrait pas si elle était désactivée."""
    texte = page("/simuler", naissance=1975, statut="salarie_prive_non_cadre",
                 debut=21, liquidation=64)
    assert ">Mineur (recrutés avant septembre 2010)<" in texte
    assert ">Artiste-auteur (peintre, illustrateur, photographe…) (depuis 1949)<" in texte
    assert ">Écrivain ou traducteur (depuis 1957)<" in texte
    assert ">Salarié du secteur privé, non cadre<" in texte
    # Entré en 1996 : la SEITA (fermée en juillet 1980) est grisée, les mines non.
    assert '<option value="agent_seita" disabled data-fermeture="1980-07">' in texte
    assert '<option value="mineur" data-fermeture="2010-09">' in texte
    # La sélection reste choisissable, même fermée à cette date.
    texte = page("/simuler", naissance=1975, statut="agent_seita", debut=21, liquidation=64)
    assert '<option value="agent_seita" selected data-fermeture="1980-07">' in texte
    assert "Saisie refusée" in texte

    # Un statut dont les régimes changent sans qu'il se ferme n'est pas daté,
    # et se déclare à toute date : le libéral non réglementé installé en 2020
    # est au régime général et au RCI, celui de 2010 à la Cipav.
    assert (">Profession libérale non réglementée (consultant, formateur, coach, "
            "développeur…) (depuis 1949)<") in texte
    def regimes(champs):
        return {p.regime for p in saisies.simuler(champs).actuel.pensions_par_regime}
    assert regimes({"naissance": "1995", "statut": "liberal_non_reglemente",
                    "debut": "25", "liquidation": "64"}) >= {"regime_general", "rci"}
    assert regimes({"naissance": "1985", "statut": "liberal_non_reglemente",
                    "debut": "25", "liquidation": "64"}) >= {"cnavpl", "cipav_complementaire"}

    dates = {s["code"]: s for s in pages.statuts(site().contexte)}
    assert dates["mineur"]["fermeture_entrants"] == "2010-09"
    assert dates["mineur"]["releve_par"] == "salarie_prive_non_cadre"
    assert dates["artiste_auteur"]["ouverture"] == 1949
    assert dates["ecrivain"]["ouverture"] == 1957
    assert dates["salarie_prive_non_cadre"]["fermeture_entrants"] is None


def test_statut_inconnu_est_refuse(saisies):
    """La saisie est bien formée : c'est le catalogue des régimes qui tranche."""
    with pytest.raises(RefusDuPortage, match="astronaute"):
        saisies.simuler({"naissance": "1975", "statut": "astronaute",
                         "debut": "23", "liquidation": "64"})


# -- rendu -------------------------------------------------------------------


def test_les_nombres_sont_a_la_francaise():
    assert g.euros(1234567) == "1 234 567 €"
    assert g.pourcentage(-0.937, signe=True) == "-93,7 %"
    assert g.pourcentage(0.5, signe=True) == "+50,0 %"


def test_franciser_les_libelles_du_moteur():
    assert g.franciser("SR 17,542 € × taux 63.75%") == (
        "SR 17 542 € × taux 63,75 %"
    )


def test_l_echappement_protege_des_injections(page):
    texte = page("/simuler", interruptions="<script>alert(1)</script>")
    assert "<script>alert(1)</script>" not in texte
    assert "&lt;script&gt;" in texte


def test_cellule_teintee_selon_la_valeur():
    assert "background" in g.Cellule("-90 %", intensite=-0.9).style()
    assert g.Cellule("+0 %", intensite=0.0).style() == ""
    rendu = g.tableau(["a"], [[g.Cellule("x", intensite=-0.5)]], ["nombre"])
    assert "rgba(162, 71, 46" in rendu


# -- rendu commun aux deux modes ---------------------------------------------


@pytest.mark.parametrize("chemin", ["/", "/simuler", "/cas-types", "/methode"])
def test_rendre_produit_un_corps_pour_chaque_page(chemin):
    titre, corps = rendre(chemin)
    assert titre
    assert len(corps) > 500


@pytest.mark.parametrize("chemin", ["/simuler", "/cas-types", "/methode"])
def test_les_ages_rendus_ne_doublent_pas_leur_unite(chemin):
    """« 64 ans ans ».

    L'âge s'écrivait « 64 » et les appelants ajoutaient « ans ». Le jour où il
    s'est mis à s'écrire « 64 ans et 7 mois », l'unité s'est retrouvée en
    double sur chaque page — et aucun test ne pouvait le voir, puisque les deux
    portages étaient d'accord et que les témoins avaient été régénérés avec la
    faute. Celui-ci regarde le texte rendu.
    """
    import re

    _, corps = rendre(chemin, {
        "naissance": "1962", "naissance_mois": "3", "debut": "22",
        "liquidation": "64", "liquidation_mois": "7",
        "statut": "salarie_prive_non_cadre",
    })
    for faute in ("ans ans", "mois mois", "ans et ans"):
        assert faute not in corps, f"{faute!r} dans {chemin}"
    # Et l'âge s'y lit bien en ans et en mois.
    if chemin == "/simuler":
        assert re.search(r"64 ans et 7 mois", corps)


def test_rendre_ignore_un_chemin_inconnu():
    titre, _ = rendre("/n-importe-quoi")
    assert titre == "Programme"


def test_rendre_ne_leve_jamais_sur_une_saisie_invalide():
    _, corps = rendre("/simuler", {"naissance": "1700"})
    assert "Saisie refusée" in corps


def test_statuts():
    codes = {entree["code"] for entree in pages.statuts(site().contexte)}
    assert "salarie_prive_non_cadre" in codes


# -- liens -------------------------------------------------------------------


def test_les_liens_sont_relatifs_a_la_page_ou_ils_sont_ecrits():
    """Sur GitHub Pages le site est servi dans un sous-chemin, et la copie du
    parti dans un autre : pas de lien absolu. Une page est un dossier et
    l'accueil la racine ; un lien va de l'un à l'autre par un chemin relatif
    (action 174)."""
    _, corps = rendre("/simuler")
    assert 'href="../cas-types/"' in g.entete("/simuler")
    assert 'href="cas-types/"' in g.entete("/")
    assert 'href="/cas-types' not in g.entete("/simuler")
    # Le formulaire du simulateur vise sa propre page ; celui de l'accueil, le
    # simulateur.
    assert 'action="./"' in corps
    assert 'action="simuler/"' in rendre("/")[1]


def test_une_page_ecrit_ses_liens_depuis_son_propre_dossier():
    """`rendre` pose la page dont il écrit le corps : chaque lien, résolu depuis
    son dossier, mène à la page qu'il désigne, et le même lien s'écrit autrement
    depuis l'accueil et depuis une page."""
    accueil = rendre("/")[1]
    cout = rendre("/cout")[1]
    assert 'href="methode/"' in accueil and 'href="../methode/"' not in accueil
    assert 'href="../methode/"' in cout and 'href="methode/"' not in cout
    # Rendre une page n'oublie pas la précédente : la suivante repart de la sienne.
    assert 'href="methode/"' in rendre("/")[1]


def test_un_lien_porte_la_section_visee_derriere_le_croisillon():
    """La section d'une page est un mot derrière le `#`, les réglages du lecteur
    viennent après : `../methode/#sources&indexation=prix`. Le lien reste une
    adresse que l'on peut copier."""
    rendre("/cout", {})
    assert g.lien("/methode", "sources") == "../methode/#sources"
    rendre("/cout", {"indexation": "prix"})
    assert g.lien("/methode", "sources") == "../methode/#sources&indexation=prix"
    assert g.lien("/methode") == "../methode/#indexation=prix"
    assert g.lien("/cout") == "./#indexation=prix"
    assert g.route("/methode", "sources") == "../methode/#sources"
    assert g.route("/methode") == "../methode/"
    assert g.lienAvecRequete("/simuler", "naissance=1970&sexe=F") \
        == "../simuler/#naissance=1970&sexe=F"
    rendre("/", {})
    assert g.lien("/methode") == "methode/"


def test_aucun_renvoi_vers_un_service_qui_n_existe_pas():
    """Il n'y a pas de serveur : proposer une adresse d'API serait un lien mort."""
    _, corps = rendre("/simuler", {"naissance": "1960",
                                      "statut": "salarie_prive_non_cadre",
                                      "debut": "20", "liquidation": "62"})
    assert "/api/" not in corps
    assert "Les résultats complets en JSON" in corps


@pytest.mark.parametrize(("naissance", "statut", "debut", "liquidation", "dite"), [
    ("1960", "salarie_prive_non_cadre", "20", "62", True),   # déjà parti
    ("1975", "salarie_prive_cadre", "22", "64", True),       # pas encore
    ("2000", "salarie_prive_non_cadre", "20", "64", False),  # au taux unique de 2019
    ("1975", "salarie_agricole", "22", "64", False),         # au taux obligatoire
    ("1900", "salarie_prive_non_cadre", "20", "60", False),  # parti en 1960, sous l'UNIRS
    ("1975", "fonctionnaire_etat", "22", "64", False),
])
def test_la_bulle_du_systeme_1_dit_la_moyenne_des_entreprises(
        naissance, statut, debut, liquidation, dite):
    """Jusqu'en 2018, l'entreprise choisissait son taux à l'Arrco et à l'Agirc,
    au-dessus du minimum de l'accord, et la saisie ne le demande pas : la page dit
    qu'elle prend la moyenne, et où lire les points que l'on a vraiment."""
    corps = rendre("/simuler", {"naissance": naissance, "statut": statut,
                                "debut": debut, "liquidation": liquidation})[1]
    bulle = re.search(r'Comment la complémentaire est-elle comptée.*?role="note" popover>'
                      r"(.*?)</span>", corps, re.S)
    texte = bulle.group(1) if bulle else ""
    assert ("nous prenons la moyenne des entreprises" in texte) is dite, texte
    assert ("votre relevé de carrière" in texte) is dite, texte


# -- ce que charge le site ---------------------------------------------------


def _construction():
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "construire_donnees.py"
    specification = importlib.util.spec_from_file_location("construire_donnees", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


#: L'écart relatif que tolère, hors de Linux, la comparaison d'un fichier
#: fabriqué : la libm de Windows déplace la dernière décimale de quelques
#: flottants, de 7 · 10⁻¹⁴ au plus le 4 octobre 2026. Le portage, lui,
#: tolère 10⁻⁹ (``tests/js/comparer.mjs``).
TOLERANCE_HORS_LINUX = 1e-12


def _egaux_a_la_tolerance(ecrit, attendu, tolerance: float = TOLERANCE_HORS_LINUX) -> bool:
    """Deux JSON lus : mêmes clés, mêmes types, mêmes chaînes, et des
    flottants égaux à ``tolerance`` près, en écart relatif."""
    if type(ecrit) is not type(attendu):
        return False
    if isinstance(ecrit, float):
        return (math.isclose(ecrit, attendu, rel_tol=tolerance)
                or math.isnan(ecrit) and math.isnan(attendu))
    if isinstance(ecrit, dict):
        return ecrit.keys() == attendu.keys() and all(
            _egaux_a_la_tolerance(ecrit[cle], attendu[cle], tolerance) for cle in ecrit)
    if isinstance(ecrit, list):
        return len(ecrit) == len(attendu) and all(
            _egaux_a_la_tolerance(a, b, tolerance) for a, b in zip(ecrit, attendu))
    return ecrit == attendu


def _fichier_a_jour(chemin: Path, contenu: bytes, plateforme: str = sys.platform) -> bool:
    """Le fichier versionné est-il ce que le dépôt en fabrique ?

    Au bit près sous Linux, où la CI le fabrique et le compare. Ailleurs, ce
    que la CI a écrit ne se refait pas au bit près, et l'échec n'apprendrait
    rien qu'un vrai oubli ne dise pareil : un JSON qui n'en diffère qu'à la
    dernière décimale de ses flottants est à jour.
    """
    ecrit = chemin.read_bytes()
    if ecrit == contenu:
        return True
    if plateforme == "linux" or chemin.suffix != ".json":
        return False
    return _egaux_a_la_tolerance(json.loads(ecrit), json.loads(contenu))


def test_le_paquet_est_a_jour(contexte):
    """Le paquet et la feuille de style servis au site doivent refléter le dépôt.

    S'il échoue : ``python scripts/construire_donnees.py``. Au bit près sous
    Linux ; ailleurs, à la dernière décimale près (``_fichier_a_jour``).

    Le contexte du module est passé au constructeur, et ce n'est pas une
    élégance : depuis que le paquet embarque le bilan figé, le construire
    suppose le coût agrégé, soit dix-huit secondes. Les autres tests de ce
    module l'ont déjà calculé sous les mêmes réglages, et la mémoire du
    contexte est partagée.

    Juste après une régénération réussie, rien à refaire : l'empreinte de ce
    que le paquet lit et écrit n'a pas bougé (``fabrique.py`` ; GitHub, après
    un envoi, reprend la mémoire de la fabrique de sa course, et chaque nuit
    refait tout).
    """
    if fabrique.compare_ailleurs("paquet"):
        pytest.skip("paquet inchangé depuis la dernière fabrication")
    construction = _construction()
    for chemin, contenu in construction.sorties(contexte).items():
        assert chemin.exists(), f"{chemin.name} est absent"
        assert _fichier_a_jour(chemin, contenu), (
            f"{chemin.name} est périmé — lancer python scripts/construire_donnees.py"
        )


def test_le_bilan_du_paquet_prend_la_grille_que_le_cout_a_simulee(monkeypatch):
    """L'engagement acquis du bilan se somme sur la grille du coût, sous les
    réglages de référence : celle que le coût vient de simuler et que la
    mémoire des calculs garde (``memoire.grille_du_cout``). La fabrique la lui
    passe au lieu de la laisser se simuler une seconde fois, vingt secondes
    (action 135). Le coût est lu de sa table figée, et le test s'arrête à
    l'engagement : il ne regarde que la grille qu'il reçoit."""
    from retraite_notionnelle import cout, memoire
    from retraite_notionnelle.contexte import Contexte

    class Arret(Exception):
        pass

    class SurLaTable(Contexte):
        def cout(self):
            return site().contexte.cout()

    gardee, demandees, recues = ([], {}), [], []

    def grille_du_cout(parametres, *autres):
        demandees.append((parametres, autres))
        return gardee

    def engagements(*arguments, grille_simulee=None, **options):
        recues.append(grille_simulee)
        raise Arret

    monkeypatch.setattr(memoire, "grille_du_cout", grille_du_cout)
    monkeypatch.setattr(cout, "calculer_engagements", engagements)
    with pytest.raises(Arret):
        _construction()._bilan(SurLaTable())
    assert demandees == [(Parametres(), ())]
    assert len(recues) == 1 and recues[0] is gardee


def test_le_paquet_contient_les_donnees_du_modele():
    import json

    construction = _construction()
    paquet = json.loads(construction.PAQUET.read_text(encoding="utf-8"))

    assert paquet["version"] == construction.VERSION
    assert {"series", "regimes", "inventaire", "gestionnaires", "affiliations", "quotients",
            "calibrations", "valeurs_point", "rendements_points", "hypotheses"} <= set(paquet)
    # Le référentiel des organismes, que la page Méthode joint à l'inventaire
    # (action 188) : leur nom, et à qui chacun confie sa gestion ; sa date de
    # création, son texte et ses retraités, pour la page « Les régimes de retraite »
    # (action 193).
    cnracl = paquet["gestionnaires"]["cnracl"]
    assert cnracl["nom"] == \
        "Caisse nationale de retraites des agents des collectivités locales (CNRACL)"
    assert cnracl["operateur"] == "caisse_des_depots"
    assert cnracl["creation"] == {"annee": 1945, "texte": "Ordonnance n° 45-993 du 17 mai 1945"}
    assert cnracl["fin"] is None
    from retraite_notionnelle.donnees.regimes import CatalogueRegimes
    from retraite_notionnelle.config import RACINE_DONNEES

    assert len(paquet["regimes"]) == len(CatalogueRegimes(RACINE_DONNEES))
    assert {"inflation", "salaire_moyen", "productivite", "pass"} <= set(paquet["series"])


def test_toutes_les_calibrations_de_mortalite_sont_livrees():
    """Le navigateur lit une table, il ne recalibre rien.

    La calibration est une double bissection : la refaire dans la page coûterait
    du temps et ferait dépendre le résultat de la ``libm`` du navigateur. On
    vérifie donc que le paquet couvre tout le domaine où le modèle la consulte.
    """
    import json

    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.mortalite import DonneesMortalite

    paquet = json.loads(_construction().PAQUET.read_text(encoding="utf-8"))
    mortalite = DonneesMortalite(RACINE_DONNEES, cache_disque=False)
    for sexe in DonneesMortalite.SEXES:
        serie = mortalite._e60[sexe]
        for annee in range(serie.premiere_annee, serie.derniere_annee + 1):
            assert f"{annee}|{sexe}" in paquet["calibrations"]


def test_les_temoins_du_portage_sont_a_jour():
    """Les chiffres que doit retrouver le portage JavaScript.

    S'il échoue : ``python scripts/construire_temoins.py`` — et relire le diff,
    qui montre exactement quels montants le changement déplace. Juste après
    une régénération réussie, rien à refaire (``fabrique.py``). Au bit près
    sous Linux ; ailleurs, à la dernière décimale près (``_fichier_a_jour``).
    """
    if fabrique.compare_ailleurs("témoins"):
        pytest.skip("témoins inchangés depuis la dernière fabrication")
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "construire_temoins.py"
    specification = importlib.util.spec_from_file_location("construire_temoins", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    for fichier, contenu in module.construire().items():
        assert fichier.exists(), f"{fichier.name} est absent"
        assert _fichier_a_jour(fichier, contenu), (
            f"{fichier.name} est périmé — lancer python scripts/construire_temoins.py"
        )


def test_hors_de_linux_un_fichier_fabrique_se_compare_a_la_derniere_decimale_pres():
    """La comparaison des deux tests précédents, hors de Linux : un ulp passe ;
    un écart relatif de 10⁻⁹, ce que le portage tolère encore, échoue, comme
    toute clé, toute chaîne ou tout type qui change."""
    temoin = {"pension": 1234.56, "taux": [0.1, 0.2], "nom": "cas", "annees": 42}
    assert _egaux_a_la_tolerance(temoin, {**temoin, "pension": math.nextafter(1234.56, 2e3)})
    assert not _egaux_a_la_tolerance(temoin, {**temoin, "pension": 1234.56 * (1 + 1e-9)})
    assert not _egaux_a_la_tolerance(temoin, {**temoin, "decote": 0.0})
    assert not _egaux_a_la_tolerance(temoin, {c: v for c, v in temoin.items() if c != "nom"})
    assert not _egaux_a_la_tolerance(temoin, {**temoin, "nom": "autre cas"})
    assert not _egaux_a_la_tolerance(temoin, {**temoin, "annees": 42.0})
    assert not _egaux_a_la_tolerance(temoin, {**temoin, "taux": [0.1]})


def test_sous_linux_un_fichier_fabrique_se_compare_au_bit_pres(tmp_path):
    """La CI, sous Linux, ne tolère rien : un ulp y rend le fichier périmé.
    Ailleurs, seul un JSON se compare à la tolérance."""
    ecrit = json.dumps({"pension": 1234.56}).encode("utf-8")
    un_ulp = json.dumps({"pension": math.nextafter(1234.56, 2e3)}).encode("utf-8")
    temoin, texte = tmp_path / "temoin.json", tmp_path / "temoin.txt"
    temoin.write_bytes(ecrit)
    texte.write_bytes(ecrit)
    assert not _fichier_a_jour(temoin, un_ulp, "linux")
    assert _fichier_a_jour(temoin, un_ulp, "win32")
    assert not _fichier_a_jour(texte, un_ulp, "win32")


def test_une_adresse_d_avant_le_calendrier_et_ses_dates_font_les_memes_chiffres():
    """Les deux témoins de la carrière décalée : l'un écrit à l'ancienne — un
    âge, un mois, et pas de jour, présumé le 15 —, l'autre en dates, née le 15
    septembre 1975, entrée en décembre 1997 et partie au 1er mai 2040, au mois
    qui suit son anniversaire (R. 351-37). Ils décrivent la même carrière et
    portent les mêmes chiffres, au bit près : sans quoi tout lien partagé
    avant le calendrier mentirait."""
    import json

    chemin = Path(__file__).resolve().parent / "temoins" / "simulations.json"
    temoins = json.loads(chemin.read_text(encoding="utf-8"))
    ancienne = temoins["mois_carriere_decalee"]
    nouvelle = temoins["mois_carriere_decalee_au_calendrier"]
    assert (ancienne["requete"]["naissance"], ancienne["requete"]["naissance_mois"]) == (
        "1975", "9")
    assert nouvelle["requete"]["naissance"] == "1975-09-15"
    assert ancienne["resultat"] == nouvelle["resultat"]


def test_le_balayage_des_temoins_couvre_tous_les_statuts():
    """Un statut sans témoin n'est comparé à rien, des deux côtés du portage.

    Le balayage « un statut, une génération » se voulait le catalogue entier ;
    il en oubliait treize, dont les huit sections libérales écrites depuis. Ce
    n'est pas une lacune de couverture ordinaire : c'est le SEUL dispositif qui
    confronte `moteur/js/` au modèle Python, et il ne confronte que ce qu'il
    simule. `tranche_1_3_pass`, ajoutée d'un seul côté, n'a été prise que parce
    qu'un statut du balayage l'empruntait — la même faute sur une borne que seul
    un officier ministériel traverse serait passée sans bruit.

    La liste reste écrite à la main, pour qu'on voie ce qui est couvert ; ce
    test la force à rester complète.
    """
    import importlib.util
    from pathlib import Path

    from facade import Simulateur

    codes = set(Simulateur().affiliations.codes)
    chemin = Path(__file__).resolve().parents[1] / "scripts" / "construire_temoins.py"
    specification = importlib.util.spec_from_file_location("construire_temoins", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    # Un statut hors du menu des métiers ne se balaie pas en métier, que la
    # saisie refuse : l'assurance volontaire des expatriés a ses témoins à
    # elle, sur une période hors de France (action 177, étape 10).
    affiliations = Simulateur().affiliations
    hors_menu = {code for code in codes if not affiliations.au_menu(code)}
    assert hors_menu <= {"assure_volontaire_expatrie"}, hors_menu
    assert any("etranger1_avv" in cas["requete"] for cas in module._cas()), (
        "aucun témoin de l'assurance volontaire des expatriés")
    manquants = codes - hors_menu - set(module.STATUTS)
    assert not manquants, (
        "statuts sans témoin, donc sans comparaison Python/JavaScript : "
        + ", ".join(sorted(manquants))
    )
    inconnus = set(module.STATUTS) - codes
    assert not inconnus, "statuts balayés mais absents du routage : " + ", ".join(
        sorted(inconnus)
    )


def test_le_portage_javascript_retrouve_les_chiffres_du_modele():
    """Lance ``node --test`` : le moteur du site, qui fait foi, passe ses essais et ses témoins.

    TOUS les fichiers d'essai du dossier y passent, et la liste se lit sur le
    disque : elle était écrite en dur, et le jour où le lecteur de PDF a reçu
    les siens ils ne tournaient nulle part. Un fichier ajouté au dossier est
    lancé ici sans que personne ait à y penser.
    """
    import shutil
    import subprocess
    from pathlib import Path

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")

    racine = Path(__file__).resolve().parents[1]
    fichiers = sorted(
        str(chemin.relative_to(racine))
        for chemin in (racine / "tests" / "js").glob("*.test.js")
    )
    assert fichiers, "aucun fichier d'essai JavaScript trouvé"
    execution = subprocess.run(
        ["node", "--test", *fichiers],
        cwd=racine, capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert execution.returncode == 0, execution.stdout + execution.stderr


def _requetes_au_hasard(statuts: list[str] | None = None) -> list[dict]:
    """Les requêtes du test suivant : soixante carrières tirées au hasard,
    graine fixe, donc reproductibles. Chaque carrière a son propre tirage, et
    ses statuts se tirent par ``choisir`` : un statut qui naît ne redistribue
    pas les autres (``tests/test_tirages_stables.py``)."""
    import random

    from outils_tirage import choisir

    graine = 20260828
    if statuts is None:
        statuts = list(Saisies().simulateur().affiliations.codes)
    requetes = []
    for rang in range(60):
        alea = random.Random(f"{graine}:{rang}")
        places = iter(range(100))

        def tirer_un_statut() -> str:
            return choisir(graine, rang, next(places), parmi=statuts)

        # Les âges sont tirés EN MOIS, et le mois de naissance avec : c'est là
        # que le portage a le plus de chances de diverger, puisque le mois
        # commande la date de liquidation, les mois cotisés de l'année du
        # départ, les trimestres civils qu'ils valident et le diviseur.
        debut = alea.randint(14 * 12, 30 * 12)
        liquidation = alea.randint(max(41 * 12, debut + 12), 75 * 12)
        requete = {
            "naissance": str(alea.randint(1900, 2005)),
            "naissance_mois": str(alea.randint(1, 12)),
            "sexe": alea.choice(["H", "F"]),
            "statut": tirer_un_statut(),
            "debut": str(debut // 12),
            "debut_mois": str(debut % 12),
            "liquidation": str(liquidation // 12),
            "liquidation_mois": str(liquidation % 12),
            "salaire": f"{alea.uniform(0.1, 9):.3f}",
            "profil": alea.choice([code for code, _ in SAISIE.PROFILS]),
            "primes": f"{alea.uniform(0, 0.6):.3f}",
            "enfants": str(alea.randint(0, 6)),
            "indexation": alea.choice([code for code, _ in SAISIE.INDEXATIONS]),
            # Fenêtre quelconque, et non plus l'une des trois autrefois
            # proposées : c'est la saisie libre qu'il s'agit de contrôler.
            "lissage": str(alea.randint(1, SAISIE.LISSAGE_MAXIMUM)),
            "age_reference": alea.choice([code for code, _ in SAISIE.AGES_REFERENCE]),
            "table": alea.choice([code for code, _ in SAISIE.TABLES]),
            "population": alea.choice([code for code, _ in SAISIE.POPULATIONS]),
            "rattachement": alea.choice([code for code, _ in SAISIE.RATTACHEMENTS]),
            "projection": alea.choice([code for code, _ in SAISIE.PROJECTIONS]),
            "bascule": str(alea.randint(1945, 2065)),
            "euros": str(alea.randint(1945, 2065)),
            "interruptions": alea.choice(["", f"{alea.randint(1985, 2005)}:"
                                          f"{alea.randint(2006, 2015)}:education_enfant"]),
        }
        # Plusieurs métiers : la carrière se coupe en tranches, chacune sous son
        # statut. C'est le découpage qui est tiré au hasard ici — combien de
        # changements, à quels âges, vers quels régimes —, parce que c'est là
        # que les deux implémentations peuvent se séparer sans qu'on le voie.
        possibles = range(debut // 12 + 1, liquidation // 12)
        changements = sorted(alea.sample(
            possibles, min(alea.randint(0, 3), len(possibles))
        ))
        for rang, age_changement in enumerate(changements, start=2):
            requete[f"metier{rang}_debut"] = str(age_changement)
            requete[f"metier{rang}_statut"] = tirer_un_statut()
            requete[f"metier{rang}_salaire"] = f"{alea.uniform(0.1, 9):.3f}"
        requetes.append(requete)
    return requetes


def test_le_portage_javascript_concorde_sur_des_carrieres_tirees_au_hasard():
    """Les témoins figés couvrent des cas choisis ; celui-ci, des cas non prévus.

    Un portage se trompe rarement là où on l'a regardé. On tire donc des
    carrières au hasard — graine fixe, donc reproductible —, et le portage
    les simule. Ce qu'il en rend, vu identique à ce que le moteur Python
    calculait, refus compris, est figé au témoin des valeurs (action 161,
    étape 8n) : le site se rejoue à chaque passage, et tout ce qui bouge se
    voit.
    """
    import shutil

    from outils_pont import simulations_du_portage
    from outils_valeurs import valeur_figee

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")

    sorties = simulations_du_portage(_requetes_au_hasard())
    assert len(sorties) == 60
    calculees = sum("resultat" in sortie for sortie in sorties)
    assert 0 < calculees < 60, f"{calculees} carrières calculées sur 60"
    # Un témoin par carrière : deux chantiers qui en déplacent chacun
    # quelques-unes se fusionnent entrée par entrée (`.gitattributes`, `cles`).
    for rang, sortie in enumerate(sorties):
        assert valeur_figee(f"carrières tirées au hasard/{rang:02d}", sortie) == sortie


@pytest.mark.parametrize("nom,champs", [
    ("carrière ordinaire", {"naissance": "1975"}),
    # Un régime PROVISIONNÉ : sa rente est retirée des cinq scénarios, donc du
    # total. Posée au-dessus de lui, sa ligne faisait un tableau qui ne
    # s'additionnait pas — 33 176,69 + 667,12 valait 33 176,69 à l'écran.
    ("fonctionnaire, rente RAFP",
     {"naissance": "1960", "statut": "fonctionnaire_etat", "primes": "0.2"}),
    # Un minimum contributif : il est déjà compris dans la ligne du régime qui
    # le sert, et le sous-total l'en retire avant que la ligne suivante ne le
    # rende visible.
    ("bas salaire, minimum contributif",
     {"naissance": "1955", "unite_revenu": "moyen", "salaire": "0.4"}),
])
def test_le_tableau_du_detail_s_additionne_a_l_ecran(nom, champs):
    """Ce que la page affirme du tableau doit se vérifier sur les nombres AFFICHÉS.

    Pas sur ceux du modèle : un lecteur additionne ce qu'il lit. Le contrôle
    porte donc sur le HTML rendu, lignes de régime d'un côté, total de l'autre,
    la ligne « hors total » exclue puisqu'elle s'annonce comme telle.
    """
    corps = rendre("/simuler", champs)[1]
    debut = corps.index("de quoi votre pension actuelle est faite")
    tableau = corps[debut:corps.index("</table>", debut)]
    lignes = re.findall(r"<tr>(.*?)</tr>", tableau, re.S)

    def somme(cellules: str) -> float:
        montant = re.search(r"([\d\u202f]+,\d{2})\u202f€", cellules)
        return float(montant.group(1).replace("\u202f", "").replace(",", "."))

    regimes, total = [], None
    for ligne in lignes[1:]:                       # la première est l'en-tête
        if "Pension du système actuel" in ligne:
            total = somme(ligne)
        elif ("hors total" in ligne or "Sous-total" in ligne
              # La première cellule d'une ligne est un en-tête de ligne
              # depuis que les tableaux en portent : les deux balises sont
              # admises ici, faute de quoi les lignes « + avantage » ne
              # seraient plus exclues et le total serait compté deux fois.
              or re.search(r"<t[dh][^>]*>\+ ", ligne)
              # Une ligne en retrait détaille l'étage du dessus, dont la
              # ligne porte déjà la somme.
              or re.search(r'<t[dh][^>]*><span class="dont">', ligne)):
            continue
        elif "€" in ligne:
            regimes.append(somme(ligne))

    assert total is not None, f"{nom} : pas de ligne de total"
    assert regimes, f"{nom} : aucune ligne de régime"
    # La tolérance suit le NOMBRE DE LIGNES, et c'est de l'arithmétique, non de
    # la complaisance : chaque ligne est arrondie au centime pour l'affichage,
    # le total l'est une seule fois, et les arrondis peuvent s'ajouter jusqu'à
    # un demi-centime par ligne. Un seuil fixe à un centime passait tant que les
    # arrondis se compensaient ; il tombait au premier tableau où ils ne le
    # faisaient pas, sans qu'aucune ligne ne soit fausse. Ce que ce test doit
    # garder est que l'écran S'ADDITIONNE, pas que les flottants tombent juste.
    tolerance = 0.005 * len(regimes) + 0.005
    assert sum(regimes) == pytest.approx(total, abs=tolerance), (
        f"{nom} : les lignes affichées font {sum(regimes):.2f} €, "
        f"le total affiché {total:.2f} €"
    )


def _systeme_actuel(champs: dict[str, str]) -> tuple[int, str]:
    """Le montant du système 1, tel qu'il s'affiche, et la ligne qui le compose
    — dans le dépliant de sa carte, avant ce qu'il mesure."""
    corps = rendre("/simuler", champs)[1]
    bloc = _bloc(corps, '<div class="scenario">', '<div class="glose">')
    montant = re.search(r'<span class="chiffre principal">.*?'
                        r'<span class="somme">([^<]+)</span>', bloc, re.S).group(1)
    composition = bloc.partition('<span class="composition">')[2]
    ligne = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", composition)))
    return int(re.sub(r"\D", "", montant)), ligne.strip()


@pytest.mark.parametrize("nom,champs,libelles", [
    ("cadre", {"naissance": "1962", "statut": "salarie_prive_cadre", "debut": "22",
               "liquidation": "64", "unite_revenu": "moyen", "salaire": "1.6"},
     ["retraite de base", "retraite complémentaire"]),
    # Trois étages : l'ASV des médecins conventionnés s'ajoute aux deux autres.
    ("médecin", {"naissance": "1965", "statut": "medecin_liberal", "debut": "28",
                 "liquidation": "66", "unite_revenu": "moyen", "salaire": "2"},
     ["retraite de base", "retraite complémentaire", "retraite additionnelle"]),
    # Déjà parti : les montants sont ceux d'aujourd'hui, chaque régime
    # revalorisé par sa règle, et la majoration pour enfants avec eux.
    ("retraité, deux enfants", {"naissance": "1945", "statut": "salarie_prive_cadre",
                                "debut": "20", "liquidation": "60", "enfants": "2",
                                "unite_revenu": "moyen", "salaire": "1.5"},
     ["retraite de base", "retraite complémentaire"]),
    # Le minimum vieillesse, qu'aucun régime ne sert : un terme à part.
    ("petite pension, minimum vieillesse",
     {"naissance": "1950", "sexe": "F", "debut": "30", "liquidation": "65",
      "unite_revenu": "moyen", "salaire": "0.15"},
     ["retraite de base", "retraite complémentaire", "minimum vieillesse"]),
])
def test_le_systeme_actuel_dit_sa_base_et_ses_complementaires(nom, champs, libelles):
    """Sous le montant du système 1, ce qu'il additionne : la retraite de base,
    puis ce qui s'y ajoute. Les parts sont arrondies à l'euro, et font le
    montant affiché : un lecteur les additionne de tête."""
    montant, ligne = _systeme_actuel(champs)
    termes = re.findall(r"(\d[\d   ]*) ?€ de ([^+]+?)(?: \+|$)", ligne)
    assert [libelle.strip() for _, libelle in termes] == [
        f"{libelle}" for libelle in libelles], f"{nom} : {ligne}"
    parts = [int(re.sub(r"\D", "", euros)) for euros, _ in termes]
    assert sum(parts) == montant, f"{nom} : {ligne} ne fait pas {montant} €"


@pytest.mark.parametrize("nom, champs, base, libelles", [
    ("parti en avril 1970, porté à la pension minimum",
     {"naissance": "1905-03-15", "debut": "1945-03", "liquidation": "1970-04",
      "salaire": "0.18"}, 228.36,
     ["retraite de base", "retraite complémentaire", "minimum vieillesse"]),
    ("ex-invalide d'avril 1969, porté à la pension minimum",
     {"naissance": "1909-03-15", "debut": "1945-03", "liquidation": "1969-04",
      "salaire": "0.12", "interruptions": "1960:1969:invalidite"}, 247.25,
     ["retraite de base", "retraite complémentaire", "minimum vieillesse"]),
    # En brut : la ligne se compare à « Votre pension, de votre départ à
    # aujourd'hui », brute dans les deux modes.
    ("au minimum contributif, majorée en septembre 2023",
     {"naissance": "1955", "liquidation": "67", "unite_revenu": "moyen", "salaire": "0.3",
      "montants": "brut"},
     None, ["retraite de base", "retraite complémentaire"]),
])
def test_la_composition_du_systeme_actuel_dit_ce_que_chaque_regime_sert(nom, champs, base,
                                                                         libelles):
    """Pour qui est déjà parti, la ligne sous le montant du système 1 dit ce
    que chaque étage sert aujourd'hui : la pension que « Votre pension, de
    votre départ à aujourd'hui » écrit en 2026 pour chaque régime, avec ce que
    « faire vivre » y retire ou y ajoute. Elle menait chaque pension par son
    seul coefficient : le salarié parti en avril 1970, porté à la pension
    minimum, touche en 2026 du régime général 20,96 € × 11,5478 − 13,70 € =
    228,36 € par mois, le plancher que les majorations forfaitaires de 1972 à
    1982 ne relèvent pas retiré ; l'ex-invalide d'avril 1969, 19,69 € ×
    13,3097 − 14,84 € = 247,25 € ; l'ASPA les porte l'un et l'autre à
    1 043,59 € par mois. Ni l'un ni l'autre ne reçoit la hausse du 1er avril de
    son départ (1,119 en 1970, 1,0435 en 1969), qui va aux pensions prenant
    effet avant ce jour. La pension au minimum contributif liquidée en 2022
    reçoit la majoration de septembre 2023, que le coefficient ne mène pas.
    Les termes dépassaient le total, et la page taisait la ligne."""
    montant, ligne = _systeme_actuel(champs)
    termes = re.findall(r"(\d[\d   ]*) ?€ de ([^+]+?)(?: \+|$)", ligne)
    assert [libelle.strip() for _, libelle in termes] == libelles, f"{nom} : {ligne!r}"
    parts = [int(re.sub(r"\D", "", euros)) for euros, _ in termes]
    assert sum(parts) == montant, f"{nom} : {ligne} ne fait pas {montant} €"
    corps = rendre("/simuler", champs)[1]
    chemin = _bloc(corps, 'id="resultats-aujourdhui"', "</details>")
    general = next(c for c in _cellules(chemin) if c[0].startswith("Régime général"))
    servie, = _nombres(general[3])
    assert abs(parts[0] - servie) < 1, f"{nom} : {ligne}, {servie} € servis"
    if base is not None:
        assert servie == pytest.approx(base, abs=0.02)
        assert montant == 1044


def test_un_regime_integre_se_dit_d_une_seule_pension():
    """Un agent de la SNCF n'a pas de complémentaire : son régime tient les
    deux rôles, et la ligne le dit au lieu de ne rien écrire."""
    montant, ligne = _systeme_actuel({"naissance": "1960", "statut": "agent_sncf",
                                      "liquidation": "57"})
    assert montant > 0
    assert ligne.startswith("une seule pension, sans complémentaire à part"), ligne
    assert "€" not in ligne


def test_la_composition_se_tait_tant_qu_une_pension_reste_a_venir():
    """L'aide-soignante partie de l'hôpital en 2022, à cinquante-sept ans,
    attend l'âge légal pour son régime général et son Arrco (droit/departs.py) :
    sa pension d'aujourd'hui ne les compte pas encore. La ligne sous le montant
    ne dit pas « une seule pension, sans complémentaire à part » de qui en
    aura deux autres ; elle se tait, comme avant que la composition suive ce
    que chaque régime sert."""
    montant, ligne = _systeme_actuel({"sexe": "F", "naissance": "1965", "debut": "20",
                                      "liquidation": "57", "metier2_debut": "30",
                                      "metier2_statut": "fonctionnaire_territorial_hospitalier_actif"})
    assert montant > 0
    assert ligne == "", ligne


def _chemin_de_la_pension(champs: dict[str, str]) -> tuple[str, list[list[str]]]:
    """Le dépliant « Votre pension, de votre départ à aujourd'hui » : son texte
    et les lignes de son tableau."""
    corps = rendre("/simuler", champs)[1]
    bloc = _bloc(corps, 'id="resultats-aujourdhui"', "</details>")
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", bloc))), _cellules(bloc)


@pytest.mark.parametrize("nom, champs, au_depart, en_2026, ecart", [
    # 10 480,40 + 126,12 € servis au départ, ×1,0090 ; les prix, ×1,0175. La caisse coupe
    # le salaire moyen de la carrière, 191 395,91 €, à quatre plafonds de 2025, 188 400 € :
    # 1,85 % au-dessous et 1,4 % au-dessus (code des transports, R. 6527-43 et R. 6527-44),
    # sur 433 mois, celui de janvier 2025, volé avant le départ du 1er février, compris.
    ("navigant parti en 2025, son régime général à venir",
     {"naissance": "1965", "statut": "personnel_navigant", "debut": "24",
      "liquidation": "60", "salaire": "5"}, 10606.52, 10701.98, "-0,8"),
    # Une seule pension servie, ×1,0312 ; les prix, ×1,0271.
    ("mineur parti en 2024, sa complémentaire à venir",
     {"naissance": "1968", "statut": "mineur", "debut": "20", "liquidation": "56",
      "salaire": "1"}, 1589.32, 1638.91, "+0,4"),
    # La majoration de 10 % de la seule pension servie, 158,93 € ; celle de la
    # complémentaire viendra avec elle.
    ("le même, trois enfants",
     {"naissance": "1968", "statut": "mineur", "debut": "20", "liquidation": "56",
      "salaire": "1", "enfants": "3"}, 1748.25, 1802.80, "+0,4"),
])
def test_le_chemin_de_la_pension_ne_compte_au_depart_que_ce_qui_est_servi(
        nom, champs, au_depart, en_2026, ecart):
    """Une pension qui n'a pas commencé n'est ni dans le total du départ ni dans
    celui d'aujourd'hui. Le premier la comptait seul, et la page annonçait au
    navigant une baisse de 35,5 % qu'il n'a pas subie. Chaque total est la
    somme de ses lignes, et l'écart est celui de ces deux totaux, aux prix
    près."""
    texte, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "profil": "ascendant",
         "montants": "brut", **champs})
    rang = next(i for i, c in enumerate(cellules) if c[0] == "Pension du système actuel")
    lignes = cellules[1:rang]
    for colonne, attendu in ((1, au_depart), (3, en_2026)):
        total, = _nombres(cellules[rang][colonne])
        assert total == pytest.approx(attendu, abs=0.02), nom
        assert total == pytest.approx(
            sum(_nombres(ligne[colonne])[0] for ligne in lignes), abs=0.03), nom
    assert re.search(rf"soit {re.escape(ecart)}\s%", texte), f"{nom} : {texte}"
    assert "n'ont pas encore commencé" in texte, nom


def test_le_chemin_de_la_pension_dit_la_majoration_commencee_depuis():
    """Le sous-officier parti en février 2020 ne reçoit la majoration de ses trois
    enfants que depuis les seize ans du troisième, en septembre 2024 (code des
    pensions, L. 18, IV) : sa ligne part de rien, et vaut aujourd'hui dix pour cent de
    la pension qui la porte."""
    champs = {"sexe": "H", "unite_revenu": "moyen", "montants": "brut",
              "naissance": "1980-01-15", "statut": "militaire", "debut": "20",
              "liquidation": "40", "salaire": "1", "enfants": "3",
              "naissances": "2005,2007,2008-09"}
    texte, cellules = _chemin_de_la_pension(champs)
    lignes = {c[0]: c for c in cellules}
    pension = next(c for c in cellules[1:] if not c[0].startswith("+"))
    majoration = lignes["+ Majoration pour enfants"]
    total = lignes["Pension du système actuel"]
    assert _nombres(majoration[1]) == [0.0]
    assert "commencée quand un enfant a rempli la condition du régime" in majoration[4]
    assert _nombres(majoration[3])[0] == pytest.approx(
        0.10 * _nombres(pension[3])[0], abs=0.02)
    assert _nombres(total[1])[0] == pytest.approx(_nombres(pension[1])[0], abs=0.02)
    assert _nombres(total[3])[0] == pytest.approx(
        _nombres(pension[3])[0] + _nombres(majoration[3])[0], abs=0.02)
    # Les revalorisations ne se comparent aux prix que sur la même pension : la
    # majoration, que le départ ne servait pas, n'en est pas une.
    assert total[2] == "—"
    assert "plus la majoration pour enfants commencée depuis" in texte
    compare = re.search(r"vaudrait ([\d\s]+,\d+)\s€.*?Celle que vous touchez, sans la majoration "
                        r"commencée depuis, est de ([\d\s]+,\d+)\s€, soit ([-+]\d+,\d)\s%", texte)
    assert compare is not None, texte
    aux_prix, servie, ecart = (float(re.sub(r"\s", "", n).replace(",", "."))
                               for n in compare.groups())
    assert servie == pytest.approx(_nombres(pension[3])[0], abs=0.02)
    assert ecart == pytest.approx(100.0 * (servie / aux_prix - 1.0), abs=0.06)
    # Sous le montant du système 1, la composition compte la majoration servie.
    _, ligne = _systeme_actuel(champs)
    assert ligne != ""


def test_le_chemin_de_la_pension_dit_ce_que_le_minimum_contributif_cede():
    """L'ancien fonctionnaire parti en février 2022 avec le minimum contributif que le
    plafond de ses pensions réduit : la majoration de sa pension de l'État, commencée en
    septembre 2024, retire autant au régime général (code de la sécurité sociale,
    R. 173-8). Son coefficient ne fait plus sa pension, et la ligne dit pourquoi ; l'une
    et l'autre se compensent, et la phrase sur les prix ne compte ni l'une ni l'autre."""
    texte, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": "1960-01-15",
         "statut": "fonctionnaire_etat", "debut": "20", "salaire": "1", "liquidation": "62",
         "metier2_debut": "35", "metier2_statut": "salarie_prive_non_cadre",
         "metier2_salaire": "0,3", "enfants": "3", "naissances": "2001,2003,2008-09"})
    general = next(c for c in cellules if c[0].startswith("Régime général"))
    majoration = next(c for c in cellules if c[0].endswith("depuis le départ"))
    cede = re.search(r"moins ([\d,]+)\s€ de minimum contributif et de sa majoration", general[4])
    assert cede is not None, general
    assert float(cede.group(1).replace(",", ".")) == pytest.approx(
        _nombres(majoration[3])[0], abs=0.02)
    servie = re.search(r"sans la majoration commencée depuis ni la révision du minimum contributif, "
                       r"est de ([\d\s]+,\d+)\s€", texte)
    assert servie is not None, texte
    total = next(c for c in cellules if c[0] == "Pension du système actuel")
    assert float(re.sub(r"\s", "", servie.group(1)).replace(",", ".")) == pytest.approx(
        _nombres(total[3])[0], abs=0.03)


@pytest.mark.parametrize("nom, naissance, debuts, salaires, depart, naissances, regime, refait, hors", [
    ("complément différentiel", "1957-01-15", ("30", "41"), ("0,52", "0,18"), "67", "1995-03,1998-07,2015-04",
     "Retraite complémentaire obligatoire des non-salariés agricoles",
     "complément différentiel, refait depuis sur l'ensemble de vos pensions",
     "la révision du complément différentiel"),
    # Depuis le 1er décembre 2026, elle cède moins : son plafond suit le SMIC (code rural,
    # D. 732-113, II). Celui du complément suit les prix (D. 732-166-5-2), et le complément,
    # qui se calcule après elle, cède à son tour.
    ("pension majorée de référence", "1957-01-15", ("31", "41"), ("0,52", "0,18"), "67", "1995-03,1998-07,2015-04",
     "Régime des non-salariés agricoles",
     "pension majorée de référence, refaite depuis sur l'ensemble de vos pensions",
     "la pension majorée de référence refaite depuis ni la révision du complément différentiel"),
])
def test_le_chemin_de_la_pension_dit_ce_que_la_garantie_agricole_cede(
        nom, naissance, debuts, salaires, depart, naissances, regime, refait, hors):
    """Gazier dix ou onze ans, moins que n'en demande le minimum de pension de la branche, puis
    exploitant agricole : la majoration de sa pension du gaz commence aux neuf ans de
    son troisième enfant, et ce que le régime agricole lui garantit se refait
    (code rural, D. 732-114 pour la pension majorée de référence, D. 732-166-5-2 pour le
    complément différentiel). La ligne nomme ce qui cède, et non le minimum contributif, de
    sorte qu'elle tombe juste ; la phrase sur les prix n'y compte rien de ce qui a cédé."""
    texte, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": naissance,
         "statut": "agent_ieg", "debut": debuts[0], "salaire": salaires[0], "liquidation": depart,
         "metier2_debut": debuts[1], "metier2_statut": "exploitant_agricole",
         "metier2_salaire": salaires[1], "enfants": "3", "naissances": naissances})
    assert "minimum contributif" not in texte, nom
    ligne = next(c for c in cellules if c[0].startswith(regime))
    cede = re.search(rf"moins ([\d,]+)\s€ de {re.escape(refait)}\)", ligne[4])
    assert cede is not None, ligne
    cede = float(cede.group(1).replace(",", "."))
    [au_depart], [servie] = _nombres(ligne[1]), _nombres(ligne[3])
    coefficient = float(ligne[2].removeprefix("×").replace(",", "."))
    assert servie == pytest.approx(au_depart * coefficient - cede, abs=0.04), nom
    commencee = next(c for c in cellules if c[0].endswith("depuis le départ"))
    total = next(c for c in cellules if c[0] == "Pension du système actuel")
    menee = re.search(rf"sans la majoration commencée depuis ni {re.escape(hors)}, "
                      r"est de ([\d\s]+,\d+)\s€", texte)
    assert menee is not None, texte
    cedes = sum(float(m.replace(",", ".")) for c in cellules
                for m in re.findall(r"\(moins ([\d,]+)\s€ de ", c[-1]))
    assert float(re.sub(r"\s", "", menee.group(1)).replace(",", ".")) == pytest.approx(
        _nombres(total[3])[0] - _nombres(commencee[3])[0] + cedes, abs=0.03), nom


@pytest.mark.parametrize("troisieme, points", [
    ("2008-06", "points ouverts en septembre 2023, refaits depuis sur l'ensemble de vos pensions"),
    ("1999-06", "points ouverts en septembre 2023 aux exploitants partis au taux plein"),
])
def test_le_chemin_de_la_pension_dit_les_points_ouverts_en_septembre_2023(troisieme, points):
    """Clerc de notaire, puis exploitant agricole parti au taux plein en février 2023 : le
    1er septembre lui ouvre le complément différentiel (loi n° 2023-270, article 18, VI),
    refait en 2024 quand son troisième enfant a seize ans (code rural, D. 732-166-5-2). La
    ligne de la complémentaire tombe juste, et la phrase sur les prix ne compte pas ces
    points : elle compare la pension du départ, chaque ligne à son coefficient, que le
    troisième enfant y ait compté ou non."""
    texte, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": "1956-01-10",
         "statut": "clerc_de_notaire", "debut": "28", "salaire": "0,7", "liquidation": "67",
         "metier2_debut": "44", "metier2_statut": "exploitant_agricole",
         "metier2_salaire": "0,25", "enfants": "3", "naissances": f"1985-03,1988-07,{troisieme}"})
    menees = {c[0]: _nombres(c[1])[0] * float(c[2].removeprefix("×").replace(",", "."))
              for c in cellules[1:] if c[2].startswith("×") and c[0] != "Pension du système actuel"}
    ligne = next(c for c in cellules if "non-salariés agricoles (RCO)" in c[0])
    ouverts = re.search(rf"plus ([\d,]+)\s€ de {re.escape(points)}\)", ligne[4])
    assert ouverts is not None, ligne
    assert _nombres(ligne[3])[0] == pytest.approx(
        menees[ligne[0]] + float(ouverts.group(1).replace(",", ".")), abs=0.04)
    menee = re.search(r"sans (?:la majoration commencée depuis ni )?les points ouverts en "
                      r"septembre 2023, est de ([\d\s]+,\d+)\s€", texte)
    assert menee is not None, texte
    assert float(re.sub(r"\s", "", menee.group(1)).replace(",", ".")) == pytest.approx(
        sum(menees.values()), abs=0.1)


def test_le_chemin_de_la_pension_se_tait_quand_la_revision_retire_les_points_ouverts():
    """Le clerc devenu exploitant dont la majoration, commencée en 2024, retire tous les
    points ouverts en septembre 2023 : sa complémentaire vaut celle du départ menée par la
    valeur du point. La ligne n'a rien à ajouter, et ne parle pas du minimum contributif,
    que personne ne lui sert."""
    _, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": "1956-01-10",
         "statut": "clerc_de_notaire", "debut": "28", "salaire": "0,65", "liquidation": "67",
         "metier2_debut": "47", "metier2_statut": "exploitant_agricole",
         "metier2_salaire": "0,25", "enfants": "3", "naissances": "1985-03,1988-07,2008-06"})
    ligne = next(c for c in cellules if "non-salariés agricoles (RCO)" in c[0])
    assert _nombres(ligne[3])[0] == pytest.approx(
        _nombres(ligne[1])[0] * float(ligne[2].removeprefix("×").replace(",", ".")), abs=0.02)
    assert ligne[4] == "valeur de service du point, année après année"


#: L'agent des industries électriques et gazières de l'exemple de la caisse (« Un assuré, comptant 17 ans
#: de durée de services »), dont aucun n'est actif, sans autre ressource.
_DIX_SEPT_ANS_AUX_IEG = {
    "sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": "1953-01-15",
    "statut": "agent_ieg", "debut": "25", "salaire": "0,5", "liquidation": "62", "services_actifs_ieg": "0",
    "metier2_debut": "42", "metier2_statut": "sans_activite"}


@pytest.mark.parametrize("champs, sens, servie, releve", [
    # Ses salaires de 2023 passent le plafond de 2024 ; ceux de janvier 2024, non celui de 2025.
    ({"naissance": "1962-01-15", "statut": "salarie_prive_non_cadre", "debut": "30", "salaire": "0,2",
      "metier2_debut": "45", "metier2_statut": "agent_ieg", "metier2_salaire": "0,6"},
     "plus", 1010.74, False),
    # « servies à compter du 1er juillet 2008 » : la pension de 2005 l'a depuis, comme le coefficient de
    # 2008 de son salaire minimal.
    ({"naissance": "1943-01-15"}, "plus", 1010.74, True),
    # Ses salaires de 2025 le suspendent en 2026.
    ({"emploi_retraite": "2024-02", "emploi_retraite_fin": "2026-02",
      "emploi_retraite_statut": "salarie_prive_non_cadre", "emploi_retraite_salaire": "1"},
     "moins", None, False),
], ids=["ouvert l'année d'après", "ouvert en 2008", "suspendu par un emploi"])
def test_le_chemin_de_la_pension_dit_le_minimum_des_ieg_que_l_annee_revise(champs, sens, servie, releve):
    """Le minimum de pension des industries électriques et gazières se paie tant que « les ressources des
    bénéficiaires, appréciées sur l'année civile précédente » ne passent pas un plafond (annexe 3 au statut
    national, article 19, II) : la ligne dit ce qu'il ajoute ou retire à la pension du départ, menée par
    son coefficient, et tombe juste ; la phrase sur les prix ne le compte pas. 1 010,74 € en 2026
    (CNIEG)."""
    texte, cellules = _chemin_de_la_pension({**_DIX_SEPT_ANS_AUX_IEG, **champs})
    ligne = next(c for c in cellules if "industries électriques et gazières" in c[0])
    et_du_salaire = ", et de salaire minimal de la branche, relevé depuis" if releve else ""
    revu = re.search(rf"\({sens} ([\d,]+)\s€ de minimum de pension, revu chaque année sur vos "
                     rf"ressources de l'année précédente{et_du_salaire}\)", ligne[4])
    assert revu is not None, ligne
    ecart = float(revu.group(1).replace(",", ".")) * (1 if sens == "plus" else -1)
    [au_depart], [en_2026] = _nombres(ligne[1]), _nombres(ligne[3])
    menee = au_depart * float(ligne[2].removeprefix("×").replace(",", "."))
    assert en_2026 == pytest.approx(menee + ecart, abs=0.1)
    if servie is not None:
        assert en_2026 == pytest.approx(servie, abs=0.015)
    assert "minimum contributif" not in texte
    total = next(c for c in cellules if c[0] == "Pension du système actuel")
    assert total[2] == "—"
    ni_du_salaire = " ni le relèvement du salaire minimal de la branche" if releve else ""
    comparee = re.search(rf"sans la révision du minimum de pension{ni_du_salaire}, est de ([\d\s]+,\d+)\s€",
                         texte)
    assert comparee is not None, texte
    aspa = sum(_nombres(c[3])[0] for c in cellules if c[0].startswith("+ Minimum vieillesse"))
    assert float(re.sub(r"\s", "", comparee.group(1)).replace(",", ".")) == pytest.approx(
        _nombres(total[3])[0] - aspa - ecart, abs=0.03)


@pytest.mark.parametrize("statut, naissance, regime, regle", [
    ("agent_ieg", "1953-01-15", "industries électriques et gazières",
     "taux des fonctionnaires depuis 2009, sauf 0,4\u202f% au 1er avril 2009 ; avant, la règle du régime "
     "général tient lieu de la péréquation"),
    ("agent_ieg", "1954-01-15", "industries électriques et gazières",
     "taux des fonctionnaires depuis 2009, sauf 0,4\u202f% au 1er avril 2009"),
    # Partie au 1er mai 2009, sa pension n'a pas reçu cette revalorisation.
    ("agent_ieg", "1954-04-15", "industries électriques et gazières",
     "taux des fonctionnaires depuis 2009"),
    # L'arrêté ne nomme pas les clercs de notaire.
    ("clerc_de_notaire", "1953-01-15", "clercs", "taux des fonctionnaires depuis 2009 ; avant, la "
     "règle du régime général tient lieu de la péréquation"),
], ids=["parti en 2008", "parti en février 2009", "parti en mai 2009", "clerc parti en 2008"])
def test_le_chemin_de_la_pension_dit_la_hausse_d_avril_2009_des_regimes_speciaux(
        statut, naissance, regime, regle):
    """« Le coefficient de revalorisation applicable au 1er avril 2009 […] est égal à 1,004 » pour les
    industries électriques et gazières, la SNCF, la RATP, l'Opéra de Paris et la Comédie-Française (arrêté
    du 30 avril 2009, article 1er), quand les fonctionnaires reçoivent 1 % : la règle suivie le dit aux
    pensions qui l'ont reçu."""
    _, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": naissance,
         "statut": statut, "debut": "20", "salaire": "1", "liquidation": "55"})
    ligne = next(c for c in cellules if regime in c[0])
    assert ligne[4] == regle


@pytest.mark.parametrize("champs, au_depart, en_2026", [
    # Trois quarts du salaire de trente-cinq ans d'ancienneté au coefficient 269,4 en février 2009 ; 271,5
    # depuis 2016. Les pensions ont pris 26,3 % depuis (tests/test_minimum_pension_ieg.py).
    ({"naissance": "1954-01-15", "debut": "20", "salaire": "0,5"},
     13 * 475.92 * 2.694 * 1.315 * 1.24 / 16, 1.263425 * 271.5 / 269.4),
    # Parti en février 2003 sur son seul salaire, il l'a depuis le 1er juillet 2008 : 1 660,92 € ce jour-là,
    # 0,8 % de plus en septembre.
    ({"naissance": "1948-01-15", "debut": "18", "salaire": "0,4"}, None,
     13 * 470.72 * 2.694 * 1.30 * 1.24 / 16 * 1.008 * 1.263425 * 271.5 / 269.4),
], ids=["parti en 2009", "parti en 2003"])
def test_le_chemin_de_la_pension_dit_le_salaire_minimal_des_ieg_releve_depuis(champs, au_depart, en_2026):
    """« Les prestations servies […] le sont sur la base des coefficients hiérarchiques minimaux suivants »,
    selon la « période de versement » (annexe 3 au statut national, article 19, I) : ce que la pension en
    cours en a reçu n'est pas une revalorisation. La ligne le dit à part de son coefficient, et tombe juste ;
    la phrase sur les prix ne le compte pas."""
    texte, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "statut": "agent_ieg", "liquidation": "55",
         **champs})
    ligne = next(c for c in cellules if "industries électriques et gazières" in c[0])
    releve = re.search(r"\(plus ([\d\s]+,\d+)\s€ de salaire minimal de la branche, relevé depuis\)", ligne[4])
    assert releve is not None, ligne
    ajoute = float(re.sub(r"\s", "", releve[1]).replace(",", "."))
    [depart], [servie] = _nombres(ligne[1]), _nombres(ligne[3])
    assert servie == pytest.approx(en_2026 if au_depart is None else au_depart * en_2026, abs=0.02)
    if au_depart is not None:
        assert depart == pytest.approx(au_depart, abs=0.01)
        assert ajoute == pytest.approx(servie * (1 - 269.4 / 271.5), abs=0.02)
    menee = depart * float(ligne[2].removeprefix("×").replace(",", "."))
    assert servie == pytest.approx(menee + ajoute, abs=0.1)
    total = next(c for c in cellules if c[0] == "Pension du système actuel")
    assert (total[2], _nombres(total[3])) == ("—", [servie])
    comparee = re.search(r"sans le relèvement du salaire minimal de la branche, est de ([\d\s]+,\d+)\s€", texte)
    assert comparee is not None, texte
    assert float(re.sub(r"\s", "", comparee[1]).replace(",", ".")) == pytest.approx(menee, abs=0.1)


def test_le_chemin_de_la_pension_ne_dit_rien_du_minimum_des_ieg_que_rien_ne_revise():
    """Servi depuis le départ, il suit la pension : 855,81 € en février 2015, 1 010,74 € en 2026. La ligne
    n'a rien à ajouter à son coefficient ; elle disait « moins 0,00 € de minimum contributif »."""
    texte, cellules = _chemin_de_la_pension(_DIX_SEPT_ANS_AUX_IEG)
    ligne = next(c for c in cellules if "industries électriques et gazières" in c[0])
    assert (_nombres(ligne[1]), ligne[4]) == ([855.81], "taux des fonctionnaires depuis 2009")
    assert _nombres(ligne[3])[0] == pytest.approx(1010.74, abs=0.015)
    assert "minimum contributif" not in texte and "minimum de pension" not in texte


def test_le_chemin_d_une_pension_des_ieg_prise_avant_le_depart_part_de_ce_qu_elle_servait():
    """Radié en février 2003, cinq ans avant que le minimum existe, il touchait 263,08 €, et non le minimum
    de son départ de 2010 ramené à 2003. La ligne part de ce qu'il touchait, et dit le minimum et le salaire
    minimal d'aujourd'hui, le reste jusqu'à 1 010,74 € ; le total compte celui de 2010, 803,20 €, et rien
    ne s'y révise depuis."""
    texte, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": "1943-01-15",
         "statut": "sans_activite", "debut": "40", "salaire": "0,3", "liquidation": "67",
         "metier2_debut": "43", "metier2_statut": "agent_ieg", "metier2_salaire": "0,3",
         "services_actifs_ieg": "0"})
    ligne = next(c for c in cellules if "industries électriques et gazières" in c[0])
    assert "commencée en février 2003 : montant de cette date" in ligne[0]
    assert _nombres(ligne[1]) == [263.08]
    en_2026 = _nombres(ligne[3])[0]
    assert en_2026 == pytest.approx(1010.74, abs=0.015)
    menee = 263.08 * float(ligne[2].removeprefix("×").replace(",", "."))
    revu = re.search(r"\(plus ([\d,]+)\s€ de minimum de pension, revu chaque année", ligne[4])
    assert float(revu.group(1).replace(",", ".")) == pytest.approx(en_2026 - menee, abs=0.05)
    total = next(c for c in cellules if c[0] == "Pension du système actuel")
    aspa = sum(_nombres(c[3])[0] for c in cellules if c[0].startswith("+ Minimum vieillesse"))
    assert _nombres(total[1]) == [803.20]
    assert _nombres(total[3])[0] == pytest.approx(en_2026 + aspa, abs=0.015)
    assert total[2].startswith("×") and "sans la révision du minimum" not in texte


@pytest.mark.parametrize("champs", [
    {"statut": "exploitant_agricole", "debut": "35", "salaire": "0,25", "enfants": "0"},
    {"statut": "clerc_de_notaire", "debut": "24", "salaire": "0,3", "metier2_debut": "44",
     "metier2_statut": "salarie_prive_non_cadre", "metier2_salaire": "0,1", "enfants": "3",
     "naissances": "1985-03,1988-07,2008-06"},
])
def test_le_chemin_de_la_pension_se_compare_aux_prix_hors_minimum_vieillesse(champs):
    """Partis en février 2023 avec le minimum vieillesse, dont ce qui a commencé depuis
    prend la place, points de septembre 2023 pour l'un, majoration de 2024 pour l'autre :
    il ne s'ajoute donc pas à la pension comparée. Les pensions ont gagné 5,3, 2,2 et 0,9 %
    (coefficients de L. 161-23-1 de janvier 2024, 2025 et 2026), les prix 4,8 % : il reste
    3,6 %."""
    texte, cellules = _chemin_de_la_pension(
        {"sexe": "H", "unite_revenu": "moyen", "montants": "brut", "naissance": "1956-01-10",
         "liquidation": "67", **champs})
    lignes = {c[0]: c for c in cellules}
    allocation, total = lignes["+ Minimum vieillesse (ASPA)"], lignes["Pension du système actuel"]
    assert _nombres(allocation[1])[0] > 250.0
    compare = re.search(r"votre pension de départ, hors minimum vieillesse, vaudrait ([\d\s]+,\d+)"
                        r"\s€.*?Celle que vous touchez, hors minimum vieillesse et sans [^,]+, est "
                        r"de ([\d\s]+,\d+)\s€, soit ([-+]\d+,\d)\s%", texte)
    assert compare is not None, texte
    aux_prix, servie, ecart = (float(re.sub(r"\s", "", n).replace(",", "."))
                               for n in compare.groups())
    depart = _nombres(total[1])[0] - _nombres(allocation[1])[0]
    assert aux_prix == pytest.approx(depart * 1.0476, rel=2e-4)
    assert servie == pytest.approx(depart * 1.053 * 1.022 * 1.009, rel=5e-4)
    assert ecart == 3.6
    assert total[2] == "—"


def test_le_chemin_de_la_pension_ne_perd_pas_tout_quand_rien_n_est_servi():
    """Le salarié parti en 2025 qui ne demande son régime général que pour 2027
    ne touche encore rien : sa pension n'a pas commencé, elle n'a pas baissé de
    100 %."""
    texte, cellules = _chemin_de_la_pension(
        {"naissance": "1963", "sexe": "H", "debut": "20", "liquidation": "62",
         "unite_revenu": "moyen", "salaire": "1", "demande_regime_general": "2027-05"})
    assert "pas encore commencé" in texte
    assert "100,0" not in texte and "a pris effet" not in texte, texte
    assert cellules == []


def test_le_chemin_de_la_pension_date_celle_qui_n_a_pas_commence_au_depart():
    """Le mineur parti en février 2015 ne touche sa complémentaire qu'en février
    2020, à soixante ans : ses 425,15 € sont ceux de sa date, non des euros de
    2015, et la colonne ne fait donc pas le total. La ligne le dit ; celle des
    mines, servie dès le départ, ne dit rien."""
    _, cellules = _chemin_de_la_pension(
        {"naissance": "1960", "sexe": "H", "statut": "mineur", "debut": "20",
         "liquidation": "55", "unite_revenu": "moyen", "salaire": "1",
         "profil": "ascendant", "montants": "brut"})
    mines = next(c for c in cellules if "CANSSM" in c[0])
    complementaire = next(c for c in cellules if "CARCOM" in c[0])
    assert _nombres(complementaire[1]) == [425.15]
    assert "commencée en février 2020" in complementaire[0]
    assert "euros de 2020" in complementaire[0]
    assert "commencée" not in mines[0]


def test_le_chemin_de_la_pension_se_tait_sur_l_avenir_quand_tout_est_servi():
    """Toutes ses pensions servies, le lecteur ne lit rien de pensions à venir."""
    texte, _ = _chemin_de_la_pension({"naissance": "1945", "liquidation": "60"})
    assert "pas encore commencé" not in texte


@pytest.mark.parametrize("residence", [None, "ES"])
def test_la_cotisation_de_la_sncf_reste_sur_son_regime_integre(saisies, residence):
    """Décret n° 2007-1056, art. 7, IV : l'agent de la SNCF paie 0,70 % de SA
    pension, sous le plafond. Venu au chemin de fer après vingt-trois ans dans
    le privé, il a aussi une retraite de base et une complémentaire : la ligne
    sous le montant laisse toute la cotisation sur son régime intégré, au lieu
    d'en prendre une part à chaque étage au prorata de son montant. Chaque
    étage est, à moins d'un euro, sa part brute moins la CSG, la CRDS et la
    CASA du taux plein, 1 % de la complémentaire et 0,70 % de la SNCF.

    Résidant en Espagne, sans pension espagnole, la France le soigne : ni CSG,
    ni CRDS, ni CASA (L. 136-1), mais 3,20 % de la base et 4,20 % de la
    complémentaire (L. 131-9 ; D. 242-8), et 3,90 % de la SNCF sous le
    plafond, 3,20 % au-delà (art. 7, IV, second alinéa) — que la page ne
    prenait pas avant le 18 octobre 2026, le paquet ne portant pas ces taux."""
    champs = {"naissance": "1970", "statut": "salarie_prive_cadre", "debut": "22",
              "liquidation": "65", "unite_revenu": "moyen", "salaire": "1.5",
              "metier2_debut": "45", "metier2_statut": "agent_sncf", "montants": "net"}
    if residence is not None:
        champs["residence"] = residence
    comparaison = saisies.simuler(champs)
    assert comparaison.aujourd_hui is None
    montants = montants_du_portage(champs)
    catalogue = saisies.simulateur().catalogue
    bruts = {}
    for pension in comparaison.actuel.pensions_par_regime:
        etage = catalogue[pension.regime].etage
        bruts[etage] = (bruts.get(etage, 0.0)
                        + pension.montant * comparaison.coefficient_euros_constants / 12)
    pensions = charger_prelevements(Parametres().racine_donnees).pensions
    plafond = pensions.regimes_speciaux[0].plafond_annuel / 12
    if residence is None:
        assert montants.tranche == "taux plein"
        sociaux, base, complementaire, sncf, au_dela = pensions.taux_total, 0.0, 0.01, 0.007, 0.0
    else:
        assert montants.non_resident and montants.couvert
        sociaux, base, complementaire, sncf, au_dela = 0.0, 0.032, 0.042, 0.039, 0.032
    assert bruts["integre"] > plafond
    attendu = {
        "régime intégré": bruts["integre"] * (1 - sociaux) - sncf * plafond
        - au_dela * (bruts["integre"] - plafond),
        "retraite de base": bruts["base"] * (1 - sociaux - base),
        "retraite complémentaire": bruts["complementaire"] * (1 - sociaux - complementaire),
    }
    montant, ligne = _systeme_actuel(champs)
    affiches = {libelle: int(re.sub(r"\D", "", euros)) for euros, libelle in re.findall(
        r"(\d[\d   ]*) ?€ de (régime intégré|retraite de base|retraite complémentaire)",
        ligne)}
    assert affiches.keys() == attendu.keys(), ligne
    for libelle, euros in affiches.items():
        assert abs(euros - attendu[libelle]) < 1, (
            f"{libelle} : {euros} € affichés, {attendu[libelle]:.2f} € attendus")
    assert sum(affiches.values()) == montant


def test_la_reversion_de_la_sncf_paie_sa_cotisation_sous_la_moitie_du_plafond(saisies):
    """Décret n° 2007-1056, art. 7, VII : les plafonds de la SNCF sont
    « réduits de moitié concernant les titulaires d'une pension de
    réversion ». Dans la carte de la réversion, la pension de l'agent paie
    ses 0,70 % sous le plafond entier, la réversion de son conjoint sous la
    moitié, et sur elle seule : la majoration pour enfants qu'elle reverse ne
    paie que la CSG, la CRDS et la CASA (L. 131-2, 1°). La ligne dit que
    cette majoration est la moitié de celle de l'agent (décret n° 2008-639,
    article 18). Au taux plein, pour un décès supposé cette année."""
    champs = {"naissance": "1960", "statut": "agent_sncf", "liquidation": "57",
              "unite_revenu": "moyen", "salaire": "2", "enfants": "3", "conjoint": "1962",
              "montants": "net"}
    comparaison = saisies.simuler(champs)
    montants = montants_du_portage(champs)
    assert montants.tranche == "taux plein"
    reversion = comparaison.dictionnaire()["reversion"]
    ligne, = reversion["regimes"]
    coefficient = saisies.simulateur().macro.coefficient_prix(
        reversion["annee"], int(saisie_du_portage(champs).euros))
    base, servie, majoration = (ligne[cle] * coefficient / 12
                                for cle in ("base", "montant", "majoration"))
    pensions = charger_prelevements(Parametres().racine_donnees).pensions
    plafond = pensions.regimes_speciaux[0].plafond_annuel / 12
    taux = pensions.taux_total
    assert base > plafond and servie - majoration > plafond / 2 and majoration > 0
    attendus = (base * (1 - taux) - 0.007 * plafond,
                servie * (1 - taux) - 0.007 * plafond / 2,
                majoration * (1 - taux))
    carte = _bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                  "Les systèmes 2 et 3")
    cellules = next(c for c in _cellules(carte) if "SNCF" in c[0])
    (votre,), (sa, dont) = _nombres(cellules[1]), _nombres(cellules[3])
    for affiche, attendu in zip((votre, sa, dont), attendus):
        assert abs(affiche - attendu) < 1, f"{affiche} € affichés, {attendu:.2f} € attendus"
    assert "de majoration pour enfants, la moitié de la vôtre" in cellules[3]


#: Un salarié du privé parti à soixante-deux ans, en 2022, père de trois
#: enfants, qui réside en Espagne sans pension espagnole : la France le soigne.
_NON_RESIDENT_TROIS_ENFANTS = {"naissance": "1960", "liquidation": "62", "enfants": "3",
                               "conjoint": "1962", "residence": "ES", "montants": "net"}


@pytest.mark.parametrize("ajout", [
    {},
    # Mort en juin 2035, quand sa conjointe a cinquante-cinq ans et son dernier
    # enfant, né en mai 2021, quatorze. Né après le départ, il n'aurait donné
    # aucune majoration à l'Agirc-Arrco (circulaire 2020-02-DRJ, fiche 4, II.1).
    {"sexe": "H", "naissances": "2005, 2008, 2021-05", "conjoint": "1980",
     "deces": "2035-06"},
], ids=["trois enfants", "dont un à charge"])
def test_le_non_resident_ne_paie_rien_sur_les_majorations_pour_enfants_de_la_reversion(
        saisies, ajout):
    """L. 131-2, 1° soumet à la cotisation d'assurance maladie les avantages de
    retraite du régime général, « à l'exclusion des bonifications ou
    majorations pour enfants autres que les annuités supplémentaires ». La
    réversion du régime général « est majorée lorsque le bénéficiaire remplit
    les conditions fixées à l'article L. 351-12 » (L. 353-1), de 10 %
    (R. 353-2), et son titulaire a droit à « une majoration forfaitaire de sa
    pension de réversion pour chaque enfant dont il a la charge » (L. 353-5).
    Le non-résident que la France soigne paie 3,20 % de la base du régime
    général et 4,20 % des complémentaires (L. 131-9 ; D. 242-8), sur aucune
    d'elles : la carte de la réversion les ôtait de l'assiette à l'Agirc-Arrco,
    qui reverse la majoration du défunt, et non au régime général, qui majore
    la réversion du survivant. Chaque ligne, chaque majoration et le total, à
    moins d'un euro du calcul posé à la main."""
    champs = {**_NON_RESIDENT_TROIS_ENFANTS, **ajout}
    montants = montants_du_portage(champs)
    assert montants.non_resident and montants.couvert
    reversion = saisies.simuler(champs).dictionnaire()["reversion"]
    coefficient = saisies.simulateur().macro.coefficient_prix(
        reversion["annee"], int(saisie_du_portage(champs).euros))
    complementaires = charger_prelevements(Parametres().racine_donnees).pensions.regimes_maladie

    def nette(ligne):
        taux = (0.032 if ligne["regime"] == "regime_general"
                else 0.042 if ligne["regime"] in complementaires else 0.0)
        hors_assiette = (ligne["majoration"] + ligne["majoration_trois_enfants"]
                         + ligne["majoration_forfaitaire_enfants"])
        return (ligne["montant"] - taux * (ligne["montant"] - hors_assiette)) * coefficient / 12

    generale = next(ligne for ligne in reversion["regimes"] if ligne["regime"] == "regime_general")
    trois, a_charge = (generale[cle] * coefficient / 12
                       for cle in ("majoration_trois_enfants", "majoration_forfaitaire_enfants"))
    assert trois > 0 and (a_charge > 0) == bool(ajout)
    assert any(ligne["majoration"] > 0 for ligne in reversion["regimes"])
    carte = _bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                  "Les systèmes 2 et 3")
    cellules = _cellules(carte)[1:]
    attendus = [nette(ligne) for ligne in reversion["regimes"]]
    affiches = [_nombres(cellule[3])[0] for cellule in cellules]
    assert len(affiches) == len(attendus) + 1, cellules
    for (regime, *_), affiche, attendu in zip(cellules, affiches, attendus + [sum(attendus)]):
        assert abs(affiche - attendu) < 1, (
            f"{regime} : {affiche} € affichés, {attendu:.2f} € attendus")
    cellule = next(c[3] for c in cellules if c[0].startswith("Régime général"))
    for motif, attendu in (("pour trois enfants", trois), ("pour enfants à charge", a_charge)):
        dont = re.findall(rf"dont ([\d ]+) € de majoration {motif}", cellule)
        assert [abs(float(euros.replace(" ", "")) - attendu) < 1 for euros in dont] == (
            [True] if attendu > 0 else []), f"{cellule} ; {attendu:.2f} € attendus"


def test_la_majoration_pour_enfant_servie_apres_la_date_d_effet_se_dit():
    """« La majoration est due à la date d'entrée en jouissance de la pension
    de réversion si, à cette date, les conditions d'ouverture du droit à cette
    majoration sont remplies ou à compter du premier jour du mois suivant la
    date à laquelle ces conditions sont satisfaites » (R. 353-10). L'enfant
    posthume, né en février 2031 du père mort en juin 2030, l'ouvre à sa veuve
    le 1er mars, nulle à la date d'effet de sa réversion, le 1er juillet 2030,
    jusqu'au mois qui suit sa majorité, mars 2049 : 113,59 € par mois, le
    barème de 2026, l'année des montants d'un décès à venir. La carte la dit en
    plus à sa date, comme la majoration de 11,1 % qui commence après la date
    d'effet, quand elle la taisait. Sans activité ni retraite, la veuve née en
    1975 garde sa réversion révisable « à compter du 1er jour du mois qui suit
    l'âge légal » (R. 353-1-1), soixante-quatre ans : février 2039."""
    champs = {"naissance": "1960", "sexe": "H", "liquidation": "62", "enfants": "1",
              "naissances": "2031-02", "conjoint": "1975", "deces": "2030-06",
              "montants": "brut", "unite_revenu": "euros_mois", "salaire": "3500"}
    carte = _bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                  "Les systèmes 2 et 3")
    cellules = next(c for c in _cellules(carte) if c[0].startswith("Régime général"))
    assert cellules[4] == "juillet 2030"
    assert ("(114 € de plus à partir de mars 2031, majoration pour enfants à charge, "
            "plus rien à partir de mars 2049 ; révisable jusqu'en février 2039)") \
        in cellules[3], cellules[3]


@pytest.mark.parametrize("deces, gardee", [("2025-12", True), ("2026-01", False),
                                          ("2030-06", False)])
def test_la_carte_dit_ce_que_la_proposition_fait_de_la_reversion(contexte, deces, gardee):
    """« Décès avant la bascule : réversion du droit actuel » : la décision 16 du
    programme et sa lecture par le propriétaire, le 7 novembre 2026. La carte
    disait « aucune réversion » à tous dans la proposition, au conjoint d'un
    assuré mort en 2025 comme aux autres, quand la page Coût en sert encore 42
    milliards en 2026 (action 186)."""
    assert contexte.base.annee_bascule == 2026
    champs = {"naissance": "1955", "liquidation": "64", "conjoint": "1957", "deces": deces,
              "montants": "brut", "unite_revenu": "euros_mois", "salaire": "3500"}
    carte = _texte_du_cumul(_bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                                  "Ce que ce montant suppose"))
    assert "Les systèmes 2 et 3 n'en servent aucune" in carte
    garde = ("Notre proposition garde celle-ci, comme toutes les réversions d'un décès "
             "d'avant 2026 : votre conjoint toucherait la même.")
    fin = ("Notre proposition n'en ouvre plus : elle ne garde que les réversions d'un décès "
           "d'avant 2026.")
    assert (garde in carte, fin in carte) == (gardee, not gardee), carte


def test_les_pages_disent_que_la_proposition_garde_les_reversions_deja_versees(contexte):
    """La même décision 16, sur les pages figées. Jusqu'au 31 décembre 2026,
    l'accueil disait deux fois « aucune réversion », et la page Coût « Seul le
    système actuel sert la pension de réversion », au-dessus de schémas qui en
    montraient (action 186)."""
    pages = {chemin: _texte_du_cumul(rendre(chemin, {})[1])
             for chemin in ("/", "/cout", "/methode")}
    for chemin, phrases in {
        "/": ("Les réversions déjà versées continuent, jusqu'à la mort de ceux qui les touchent",
              "Celle qui la touche déjà la garde, jusqu'à sa mort. Mais à compter de 2026, un "
              "décès n'ouvre plus de réversion"),
        "/cout": ("La proposition garde les réversions déjà versées, et n'en ouvre plus.",),
        "/methode": ("Le système 4 garde aussi les réversions d'un décès d'avant la bascule, "
                     "jusqu'à leur extinction, et n'en ouvre plus.",),
    }.items():
        for phrase in phrases:
            assert phrase in pages[chemin], (chemin, phrase)
    for chemin, texte in pages.items():
        for phrase in ("sert aucune réversion", "ne sert pas de pension de réversion",
                       "Seul le système actuel sert la pension de réversion",
                       "Réversion supprimée", "réversion n'est plus servie"):
            assert phrase not in texte, (chemin, phrase)


@pytest.mark.parametrize("variation, revisions", [
    ("2033-01:33000", "58 € de moins à partir de février 2033, révisée sur 21 700 € de "
                      "ressources par an ; 117 € de moins à partir d'avril 2033, révisée sur "
                      "23 100 €"),
    ("2033-01:27000", "58 € de plus à partir de février 2033, révisée sur 20 300 € de "
                      "ressources par an ; 117 € de plus à partir d'avril 2033, révisée sur "
                      "18 900 €"),
    ("2033-01:30000", "sans changement à partir de février 2033, révisée sur 21 000 € de "
                      "ressources par an"),
])
def test_la_carte_dit_les_revisions_de_la_reversion_et_leurs_ressources(variation, revisions):
    """La réversion du régime général « est révisable en cas de variation dans
    le montant des ressources » (R. 353-1-1), le mois qui suit chaque
    changement, sur les ressources des trois mois qui précèdent la révision.
    Le veuf de 2030 gagne 30 000 € par an ; à cinquante-cinq ans, à la date
    d'effet de sa réversion, le 1er juillet 2030, le régime général n'en compte
    que 70 % (R. 353-1) : sous le plafond de 2 080 fois le SMIC horaire de
    janvier 2026, 12,02 €, elle est écrêtée à 25 001,60 − 21 000 = 4 001,60 €
    par an, 333 € par mois. Son salaire passe à 33 000 € en janvier 2033 : le
    1er février, les trois mois retiennent 70 % de 31 000 €, 21 700 €, qui lui
    retirent 700 € par an, 58 € par mois ; le 1er avril, 70 % de 33 000 €,
    23 100 €, 1 400 € de plus, 117 € par mois. Son salaire tombé à 27 000 €,
    les révisions lui rendent de même 58 €, puis 117 € ; resté à 30 000 €,
    celle de février ne change rien. Il travaille, sans retraite datée : elle
    reste révisable jusqu'à sa retraite (circulaire Cnav n° 2007-35, § 222) ;
    sa retraite datée de mars 2034, jusqu'au 1er juin, trois mois après. La
    carte disait le montant de la date d'effet, et taisait ce qui le révise."""
    champs = {"naissance": "1960", "sexe": "F", "liquidation": "62", "conjoint": "1975-01",
              "deces": "2030-06", "ressources_conjoint": "30000",
              "activite_conjoint": "30000", "activite_conjoint_variations": variation,
              "montants": "brut"}
    for ajout, jusqu_a in (({}, "jusqu'à sa retraite"),
                           ({"conjoint_retraite": "2034-03"}, "jusqu'en juin 2034")):
        carte = _bloc(rendre("/simuler", {**champs, **ajout})[1], 'id="resultats-reversion"',
                      "Les systèmes 2 et 3")
        cellules = next(c for c in _cellules(carte) if c[0].startswith("Régime général"))
        assert cellules[4] == "juillet 2030"
        assert cellules[3].startswith("333 € (réduite : avec ses ressources, elle "
                                      "dépasserait le plafond)"), cellules[3]
        assert ("(ressources des trois mois qui précèdent sa date d'effet : 21 000 € "
                f"par an ; {revisions} ; révisable {jusqu_a}") in cellules[3], cellules[3]


@pytest.mark.parametrize("depuis, debut", [
    ({"nouvelle_union_depuis": "2034-03"},
     "333 € (réduite : avec ses ressources, elle dépasserait le plafond)"),
    ({}, "250 € (réduite : avec les ressources du ménage, elle dépasserait le plafond)"),
])
def test_la_ligne_ecretee_ne_dit_le_menage_que_forme_a_sa_date_d_effet(depuis, debut):
    """« Le plafond annuel de ressources du ménage » (R. 353-1-1) ne mesure la
    réversion que du ménage formé. Le veuf de 2030 qui gagne 30 000 €, pacsé en
    mars 2034 avec une conjointe qui apporte 16 000 € par an, vit seul le
    1er juillet 2030 : sa réversion y est écrêtée sur ses seules ressources,
    70 % de son salaire, à 25 001,60 − 21 000 = 4 001,60 € par an, 333 € par
    mois ; son union ouvre la révision du 1er avril, sous le plafond de
    1,6 fois 25 001,60 €, 40 002,56 €, que 37 000 € de ressources laissent à
    3 002,56 € : 999,04 € de moins par an, 83 € par mois. La ligne disait
    « avec les ressources du ménage » dès qu'une union était dite. Pacsé dès
    le décès, il y est en ménage : 250 € par mois."""
    champs = {"naissance": "1960", "sexe": "F", "liquidation": "62", "conjoint": "1975-01",
              "deces": "2030-06", "ressources_conjoint": "30000",
              "activite_conjoint": "30000", "nouvelle_union": "pacs",
              "ressources_nouveau_conjoint": "16000", "montants": "brut", **depuis}
    carte = _bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                  "Les systèmes 2 et 3")
    cellules = next(c for c in _cellules(carte) if c[0].startswith("Régime général"))
    assert cellules[4] == "juillet 2030"
    assert cellules[3].startswith(debut), cellules[3]
    if depuis:
        assert "83 € de moins à partir d'avril 2034" in cellules[3], cellules[3]


@pytest.mark.parametrize("ajout, jusqu_a", [
    ({}, " ; révisable jusqu'à sa retraite"),
    ({"conjoint_retraite": "2034-03"}, " ; révisable jusqu'en juin 2034"),
])
def test_la_carte_dit_revisable_la_reversion_que_rien_ne_revise(ajout, jusqu_a):
    """La réversion du régime général « est révisable en cas de variation dans
    le montant des ressources » (R. 353-1-1), même quand aucune ne change. Le
    veuf de 2030 qui gagne 30 000 € sans que rien change la garde révisable
    jusqu'à sa retraite, qu'il ne date pas (circulaire Cnav n° 2007-35,
    § 222) ; datée de mars 2034, « trois mois après » (R. 353-1-1), jusqu'en
    juin 2034. La carte ne le disait qu'avec une révision, et la ligne qui
    n'en avait pas ne se distinguait pas de celle de l'Agirc-Arrco, que ses
    ressources ne réduisent pas."""
    champs = {"naissance": "1960", "sexe": "F", "liquidation": "62", "conjoint": "1975-01",
              "deces": "2030-06", "ressources_conjoint": "30000",
              "activite_conjoint": "30000", "montants": "brut", **ajout}
    carte = _bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                  "Les systèmes 2 et 3")
    cellules = _cellules(carte)
    general = next(c for c in cellules if c[0].startswith("Régime général"))
    assert ("ressources des trois mois qui précèdent sa date d'effet : 21 000 € "
            "par an" + jusqu_a) in general[3], general[3]
    complementaires = [c for c in cellules
                       if "Agirc-Arrco" in c[0] or "complémentaire des salariés" in c[0]]
    assert len(complementaires) == 2
    for complementaire in complementaires:
        assert "révisable" not in complementaire[3], complementaire[3]


def _reversion_des_ieg(**ajout) -> list[str]:
    """La ligne des industries électriques et gazières dans la carte de la réversion de l'agent de
    l'exemple de la caisse, s'il mourait cette année."""
    carte = _bloc(rendre("/simuler", {**_DIX_SEPT_ANS_AUX_IEG, "conjoint": "1955-06", **ajout})[1],
                  'id="resultats-reversion"', "Les systèmes 2 et 3")
    return [html.unescape(re.sub(r"\s+", " ", cellule)) for cellule in next(
        c for c in _cellules(carte) if "industries électriques et gazières" in c[0])]


@pytest.mark.parametrize("ajout, servie", [
    # Sans ressource : la prestation complémentaire, puis le minimum, 1 010,74 € en 2026 (CNIEG).
    ({}, "1 011 € (portée au minimum de la réversion) (dont 31 € de prestation complémentaire, 4 % de "
         "votre pension ; revue chaque année sur ses ressources de l'année précédente)"),
    # Sous le plafond de 2026, 25 001,60 €, puis au-dessus de celui de 2027, 2 080 fois 12,51 € : ses
    # ressources de 2026 comptent en plus onze mois de réversion, sans les 4 % ni le minimum.
    ({"ressources_conjoint": "22500"},
     "1 011 € (portée au minimum de la réversion) (ressources de l'année précédente : 22 500 € par an ; "
     "dont 31 € de prestation complémentaire, 4 % de votre pension ; 622 € de moins à partir de "
     "janvier 2027, révisée sur 26 775 € de ressources par an ; revue chaque année)"),
    # Au-dessus dès la première année : ni l'une ni l'autre.
    ({"ressources_conjoint": "30000"},
     "389 € (ressources de l'année précédente : 30 000 € par an, au-dessus du plafond de la prestation "
     "complémentaire de 4 % et du minimum ; revue chaque année)"),
], ids=["sans ressource", "sous le plafond la première année", "au-dessus du plafond"])
def test_la_carte_dit_le_minimum_et_les_quatre_pour_cent_des_ieg(ajout, servie):
    """La branche des industries électriques et gazières ajoute à la moitié de la pension 4 % de celle-ci
    (annexe 3 au statut national, article 23), et porte la réversion au minimum des années de services de
    l'agent (article 19, II), l'un et l'autre sous « les ressources des bénéficiaires, appréciées sur l'année
    civile précédente » : la carte dit chacun, les ressources retenues et ce qu'elles changent l'année
    suivante. Révisable sans date de fin, elle ne l'est pas « jusqu'à sa retraite », comme au régime général.
    Votre pension s'y lit sans son propre minimum, que la réversion ne compte pas."""
    cellules = _reversion_des_ieg(**ajout)
    assert cellules[1] == "777 € (sans votre minimum de pension, que la réversion ne compte pas)"
    assert cellules[3] == servie


@pytest.mark.parametrize("ajout, dit", [
    # Quatorze ans de services et une décote : sa pension de 2020 n'a pas le salaire minimal, la réversion si.
    ({}, True),
    # Né en 1953, parti en 2015 sans les quinze ans qu'il fallait alors, il ne l'a pas non plus ; mort en
    # 2016, sa réversion ne l'a pas davantage.
    ({"naissance": "1953-01-15", "deces": "2016-05"}, False),
    # Après quarante-quatre ans de services, sa pension l'a déjà.
    ({"debut": "18", "metier2_debut": "", "metier2_statut": ""}, False),
], ids=["décote", "mort avant 2017", "il l'a déjà"])
def test_la_carte_dit_le_salaire_minimal_que_seule_la_reversion_des_ieg_a(ajout, dit):
    """« Le I s'applique aux pensions de vieillesse de droit direct lorsque… » (annexe 3 au statut national,
    article 19, IV) : le salaire minimal vaut sans condition pour la réversion prise depuis 2017. Quand la
    pension de l'agent ne l'a pas, la carte dit pourquoi celle qu'elle réverse est plus haute."""
    cellules = _reversion_des_ieg(**{"naissance": "1958-01-15", "salaire": "0,3", "metier2_debut": "39",
                                     **ajout})
    assert ("(calculée, pour la réversion seule, sur le salaire minimal de la branche)" in cellules[1]) == dit


def test_la_carte_dit_ce_que_le_salaire_minimal_ajoute_a_la_reversion_des_ieg_en_cours():
    """« Les prestations servies » suivent le salaire minimal (annexe 3 au statut national, article 19, I), les
    réversions comprises, depuis le 1er juillet 2008 : la carte dit que la hausse de ce jour et celles de
    2010, 2012, 2014 et 2016 viennent de lui, et non des ressources de la veuve, revues le même jour."""
    servie = _reversion_des_ieg(naissance="1948-01-15", debut="18", liquidation="55", salaire="0,4",
                                metier2_debut="", metier2_statut="", services_actifs_ieg="", deces="2007-05",
                                ressources_conjoint="30000")[3]
    assert re.search(r"\d+ € de plus à partir de juillet 2008, relevée au salaire minimal de la branche, "
                     r"révisée sur [\d ]+ € de ressources par an ;", servie), servie
    assert servie.count("relevée au salaire minimal de la branche") == 5, servie


_MORT_EN_1985 = {"debut": "1945-03", "conjoint": "1912", "deces": "1985-06"}


@pytest.mark.parametrize("champs, nom", [
    ({**_MORT_EN_1985, "naissance": "1905-03-15", "liquidation": "1970-04", "salaire": "0.18"},
     "de pension minimum"),
    ({**_MORT_EN_1985, "naissance": "1909-03-15", "liquidation": "1969-04", "salaire": "0.12",
      "interruptions": "1960:1969:invalidite"}, "de pension minimum"),
    ({**_MORT_EN_1985, "naissance": "1909-03-15", "liquidation": "1969-04", "salaire": "0.3",
      "interruptions": "1960:1969:invalidite"}, "du plancher de la pension substituée"),
    ({"naissance": "1955", "liquidation": "67", "unite_revenu": "moyen", "salaire": "0.3",
      "conjoint": "1962", "deces": "2024-05"}, "de minimum contributif"),
])
def test_la_carte_nomme_le_minimum_que_la_reversion_ne_compte_pas(champs, nom):
    """La réversion du régime général se calcule sur la pension du défunt
    « avant comparaison au minimum » : sans le minimum contributif, sans la
    pension minimum d'avant le 1er avril 1983, au montant de l'AVTS, qu'il
    remplace (L. 345), sans le plancher de la pension substituée de
    l'ex-invalide (L. 341-15). L'étape « compléter » les écrit sous un même
    code, chacun sous son libellé ; la carte disait « de minimum contributif »
    la part de chacun. Le salarié parti en avril 1970 et l'ex-invalide d'avril
    1969 portés à la pension minimum, celui que sa pension d'invalidité
    relève, morts en juin 1985 ; le salarié de 1955 au minimum contributif,
    mort en mai 2024."""
    carte = _bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                  "Les systèmes 2 et 3")
    cellules = next(c for c in _cellules(carte) if c[0].startswith("Régime général"))
    assert re.search(rf"\(dont [\d ]+ € {nom}, que la réversion ne compte pas\)",
                     cellules[1]), cellules[1]


@pytest.mark.parametrize("ajout, effet, ressources", [
    ({}, "juillet 2030",
     "ressources des trois mois qui précèdent sa date d'effet : 21 000 € par an"),
    ({"conjoint": "1980-01", "ressources_conjoint": "20000", "activite_conjoint": "20000",
      "activite_conjoint_variations": "2034-11:60000"}, "février 2035",
     "ressources des douze mois qui précèdent sa date d'effet : 21 000 € par an, "
     "celles des trois derniers dépassant le plafond"),
])
def test_la_carte_dit_les_mois_des_ressources_de_la_date_d_effet(ajout, effet, ressources):
    """« Les ressources à prendre en compte lors de la demande sont celles
    afférentes aux trois mois civils précédant la date d'effet de la pension
    de réversion. Lorsqu'elles excèdent le quart du plafond [...], il leur est
    substitué celles afférentes aux douze mois civils précédant cette date »
    (R. 353-1, depuis le 25 août 2004). Le veuf de 2030, né en janvier 1975,
    gagne 30 000 € par an : les trois mois qui précèdent sa date d'effet, le
    1er juillet 2030, en retiennent 70 %, 21 000 € par an, qui écrêtent sa
    réversion. Né en janvier 1980, il ne la reçoit qu'à cinquante-cinq ans, le
    1er février 2035 ; il gagne 20 000 € par an, puis 60 000 € depuis novembre
    2034 : novembre, décembre et janvier valent, à 70 %, 42 000 € par an, plus
    que le plafond de 2 080 fois 12,02 €, 25 001,60 € ; les douze mois de
    février 2034 à janvier 2035, 70 % de 9 × 20 000 / 12 + 3 × 60 000 / 12 =
    30 000 €, 21 000 €. La carte disait que ses ressources réduisent la
    réversion, sans dire lesquelles."""
    champs = {"naissance": "1960", "sexe": "F", "liquidation": "62", "conjoint": "1975-01",
              "deces": "2030-06", "ressources_conjoint": "30000",
              "activite_conjoint": "30000", "montants": "brut", **ajout}
    carte = _bloc(rendre("/simuler", champs)[1], 'id="resultats-reversion"',
                  "Les systèmes 2 et 3")
    cellules = next(c for c in _cellules(carte) if c[0].startswith("Régime général"))
    assert cellules[4] == effet
    assert f"({ressources}" in cellules[3], cellules[3]


@pytest.mark.parametrize("ajout, effet, ressources, demande", [
    ({"ressources_conjoint": "40000", "activite_conjoint": "40000",
      "activite_conjoint_fin": "1999-01"}, "juillet 2000",
     "ressources des trois mois qui précèdent sa demande : 0 € par an", True),
    ({"ressources_conjoint": "0", "activite_conjoint": "0",
      "activite_conjoint_variations": "1997-01:40000"}, "juillet 2000",
     "ressources des trois mois qui précèdent votre décès : 0 € par an, celles des mois "
     "qui précèdent sa demande dépassant le plafond)", True),
    ({"ressources_conjoint": "40000", "activite_conjoint": "40000", "euros": "1996"},
     "juillet 2000",
     "ressources des douze mois qui précèdent votre décès : 40 000 € par an, celles des "
     "trois derniers et celles des mois qui précèdent sa demande dépassant le plafond)", True),
    ({"naissance": "1905", "liquidation": "65", "conjoint": "1907-03", "deces": "1972-06",
      "ressources_conjoint": "3000", "activite_conjoint": "3000", "euros": "1972"},
     "juillet 1972",
     "ressources des douze mois qui précèdent votre décès : 3 000 € par an, celles des "
     "trois derniers dépassant le plafond)", False),
])
def test_avant_juillet_2004_la_carte_dit_les_mois_de_la_demande_ou_du_deces(
        ajout, effet, ressources, demande):
    """De juillet 1974 à juin 2004, les ressources s'apprécient « soit à la
    date de la demande, soit, si la condition n'est pas remplie à cette date,
    à la date du décès » (circulaire Cnav n° 31/75, § 233), sur « les trois
    mois civils précédant la date de la demande », ou les douze (R. 353-1,
    rédaction du 30 novembre 1990) ; le modèle présume la demande le mois qui
    précède la date d'effet. La veuve de 1996, née en juin 1945, reçoit sa
    réversion le 1er juillet 2000, à cinquante-cinq ans. Son activité, qui lui
    rapportait 40 000 € par an, cesse en janvier 1999 : mars, avril et mai
    2000, les trois mois qui précèdent sa demande, présumée en juin, ne portent
    rien, et la carte dit la présomption. Sans activité au décès, en mars
    1996, elle en prend une en janvier 1997, qui lui rapporte 40 000 € par an :
    les trois mois qui précèdent sa demande, puis les douze, passent le
    plafond, 2 080 fois le SMIC horaire, moins de 15 000 € ; ceux qui
    précèdent le décès, de décembre 1995 à février 1996, ne portent rien. La
    carte dit alors que ceux de la demande, examinés d'abord, dépassaient le
    plafond, et la présomption qui la date (`moments_examines`) : elle ne
    disait que les mois du décès. Active à 40 000 € par an du décès à sa
    demande, elle passe le plafond aux deux moments : « Si les ressources
    examinées à la date de la demande et à la date du décès dépassaient le
    plafond autorisé, la demande était rejetée » (exposé de la Cnav,
    « Condition de ressources ») ; la carte, en euros de 1996, dit les douze
    mois du décès, 40 000 € par an, et ce qui les a fait retenir. Avant
    juillet 1974, les ressources s'apprécient « à la date du décès de
    l'assuré », seule (décret n° 71-123, article 2) : la veuve de 1972, née en
    mars 1907, qui gagne 3 000 € par an, plus que 2 080 fois 3,94 francs, n'a
    ni demande examinée ni présomption."""
    champs = {"naissance": "1935", "sexe": "H", "liquidation": "60", "conjoint": "1945-06",
              "deces": "1996-03", "montants": "brut", **ajout}
    corps = rendre("/simuler", champs)[1]
    carte = _bloc(corps, 'id="resultats-reversion"', "Les systèmes 2 et 3")
    cellules = next(c for c in _cellules(carte) if c[0].startswith("Régime général"))
    assert cellules[4] == effet
    assert f"({ressources}" in cellules[3], cellules[3]
    suppose = _bloc(corps, "Ce que ce montant suppose", "</p>")
    assert ("une demande de réversion le mois qui précède sa date d'effet" in suppose) == demande


def test_le_detail_range_la_base_avant_les_complementaires():
    """Le moteur rend les régimes dans l'ordre alphabétique de leurs codes,
    l'Agirc avant le régime général. Le détail les range par étage — la base,
    puis les complémentaires, chacune en retrait sous leur somme —, et la
    somme est celle des lignes affichées."""
    corps = rendre("/simuler", {"naissance": "1962", "statut": "salarie_prive_cadre",
                                "debut": "22", "liquidation": "64",
                                "unite_revenu": "moyen", "salaire": "1.6"})[1]
    tableau = _bloc(corps, "de quoi votre pension actuelle est faite", "</table>")
    ordre = ["Retraite de base", "Régime général", "Retraite complémentaire<br>",
             "Retraite complémentaire des cadres (Agirc)",
             "Retraite complémentaire des salariés (Arrco)",
             "<li>Retraite complémentaire Agirc-Arrco", "<strong>Pension du système actuel"]
    rangs = [tableau.index(texte) for texte in ordre]
    assert rangs == sorted(rangs)
    complementaires = _nombres(_bloc(tableau, "Retraite complémentaire<br>",
                                     "Pension du système actuel"))
    somme, *lignes = complementaires
    assert len(lignes) == 3 and round(sum(lignes), 2) == somme


def _euros(texte: str) -> list[int]:
    """Les montants à l'euro d'un texte, dans l'ordre où ils s'y lisent."""
    return [int(re.sub(r"\D", "", euros))
            for euros in re.findall(r"(\d[\d   ]*) ?€", texte)]


@pytest.mark.parametrize("nom,champs", [
    ("carrière ordinaire", {"naissance": "1975"}),
    ("cadre", {"naissance": "1962", "statut": "salarie_prive_cadre", "debut": "22",
               "liquidation": "64", "unite_revenu": "moyen", "salaire": "1.6"}),
    ("petit salaire", {"naissance": "1980", "unite_revenu": "moyen", "salaire": "0.6"}),
    ("haut salaire", {"naissance": "1985", "statut": "salarie_prive_cadre",
                      "unite_revenu": "moyen", "salaire": "3.2"}),
    ("fonctionnaire", {"naissance": "1975", "sexe": "F", "statut": "fonctionnaire_etat",
                       "debut": "22", "liquidation": "64", "primes": "0.2"}),
    ("médecin", {"naissance": "1965", "statut": "medecin_liberal", "debut": "28",
                 "liquidation": "66", "unite_revenu": "moyen", "salaire": "2"}),
    ("montants bruts", {"naissance": "1990", "montants": "brut",
                        "unite_revenu": "moyen", "salaire": "1.3"}),
])
def test_la_ligne_de_la_proposition_fait_ses_montants(nom, champs):
    """Sous le montant de la proposition, la répartition et la rente
    obligatoire font le plancher « sans rien ajouter », et le plancher plus la
    rente volontaire fait le montant affiché : à l'euro, comme un lecteur les
    additionne. Arrondis un à un, 2 316 + 10 + 10 y faisaient 2 336 € sous
    « jusqu'à 2 337 ». Le plancher est aussi celui que le résumé écrit en tête
    de page. Le cadre parti en 2027 et le médecin n'ont pas de rente : leur
    complémentaire garde des réserves le jour de leur départ, et le pilier ne
    vient qu'avec le taux unique (décision 156) ; leur montant est le plancher."""
    corps = rendre("/simuler", champs)[1]
    bloc = _bloc(corps, '<span class="titre">4. La proposition',
                 '<div class="glose">')
    montant = int(re.sub(r"\D", "", re.search(
        r'<span class="chiffre principal">.*?<span class="somme">([^<]+)</span>',
        bloc, re.S).group(1)))
    ligne = html.unescape(re.sub(r"\s+", " ", re.sub(
        r"<[^>]+>", " ", bloc.partition('<span class="composition">')[2])))
    resume = _bloc(corps, "Avec notre proposition", "</p>")
    if nom in ("cadre", "médecin"):
        assert ligne == "" and _euros(resume)[0] == montant, f"{nom} : {ligne} {resume}"
        return
    repartition, obligatoire, plancher, volontaire = _euros(ligne)
    assert repartition + obligatoire == plancher, f"{nom} : {ligne}"
    assert plancher + volontaire == montant, f"{nom} : {ligne} sous {montant} €"
    assert _euros(resume)[:2] == [plancher, montant], f"{nom} : {resume}"


def _centimes(cellule: str) -> float | None:
    """Le montant d'une case, au centime, négatif sous un « − » ; ``None`` pour
    un tiret."""
    montant = re.search(r"(−\s)?([\d ]+,\d{2}) €", cellule)
    if montant is None:
        assert "—" in cellule, cellule
        return None
    signe = -1 if montant.group(1) else 1
    return signe * float(montant.group(2).replace(" ", "").replace(",", "."))


@pytest.mark.parametrize("civil, civile, dates", [
    ("fonctionnaire_etat", None, ["pension_militaire", "fonction_publique_etat"]),
    ("fonctionnaire_territorial_hospitalier", "CNRACL", ["pension_militaire", "cnracl"]),
])
def test_la_page_montre_les_deux_pensions_du_militaire_devenu_fonctionnaire(
        civil, civile, dates):
    """Vingt ans sous l'uniforme, puis un emploi public civil : le calcul du système 1
    a une ligne par pension, la militaire d'abord, qui mène à la fiche du régime de
    l'État ; les quatre systèmes, un compte par régime, les réunissent sous ce régime ;
    le formulaire propose la date de chacune, et nul statut que le modèle s'est fait."""
    corps = rendre("/simuler", {
        "naissance": "1962", "statut": "militaire", "debut": "18", "liquidation": "64",
        "unite_revenu": "moyen", "salaire": "1", "metier2_debut": "38",
        "metier2_statut": civil})[1]
    armee, etat = ("Pension militaire de retraite", "Régime des pensions civiles et militaires")

    def lignes(titre: str) -> list[tuple[str, float | None]]:
        rangees = re.findall(r"<tr>(.*?)</tr>", _bloc(corps, titre, "</table>"), re.S)[1:]
        cellules = [re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", rangee, re.S) for rangee in rangees]
        return [(html.unescape(libelle), _centimes(montant)) for libelle, montant, *_ in cellules
                if 'class="dont"' in libelle]

    calcul = lignes("Pension du système actuel, régime par régime")
    assert armee in calcul[0][0] and (civile or etat) in calcul[1][0], calcul
    fiche = re.search(r'href="([^"]*#caisse-[^"]*)"', calcul[0][0]).group(1)
    militaire_seul = rendre("/simuler", {
        "naissance": "1962", "statut": "militaire", "debut": "18", "liquidation": "45"})[1]
    assert f'<a href="{fiche}">{etat}' in html.unescape(militaire_seul)

    systemes = "Les quatre systèmes, régime par régime, en euros de"
    [origine] = [montant for libelle, montant in lignes(systemes) if etat in libelle]
    assert origine == pytest.approx(
        sum(montant for _, montant in calcul[:2 if civile is None else 1]), abs=0.011)
    assert armee not in _bloc(corps, systemes, "</table>")
    assert re.findall(r'<input type="date" id="demande_(\w+)"', corps) == dates
    assert "pension_militaire:" not in corps


@pytest.mark.parametrize("champs, titre", [
    ({"metier2_debut": "38"}, "vous gardez votre pension militaire"),
    # Engagé en 2015, sorti après huit ans : l'armée le pensionne à l'âge légal.
    ({"naissance": "1995", "debut": "20", "metier2_debut": "28", "liquidation": "65"},
     "une seule pension"),
    # Dix ans sous l'uniforme avant 2014 : aucune pension militaire à garder.
    ({"metier2_debut": "28"}, None),
    ({"metier2_debut": "38", "metier2_statut": "salarie_prive_non_cadre"}, None),
])
def test_la_page_dit_ce_que_le_calcul_suppose_du_choix_du_militaire(champs, titre):
    """Le militaire pensionné qui entre dans la fonction publique civile peut renoncer à sa
    pension pour une seule, sur toute sa carrière (code des pensions, article L. 77). Le
    calcul suppose qu'il la garde, sauf quand elle attendrait l'âge légal, et la page le dit."""
    corps = rendre("/simuler", {
        "naissance": "1962", "statut": "militaire", "debut": "18", "liquidation": "64",
        "metier2_statut": "fonctionnaire_territorial_hospitalier", **champs})[1]
    assert re.findall(r"<strong>Militaire puis agent public : (.*?)\.</strong>", corps) == (
        [] if titre is None else [titre])


def test_la_pension_militaire_demandee_comme_celle_de_l_etat_garde_sa_date():
    """L'agent communal que l'armée pensionne n'a qu'une pension de l'État : une
    adresse qui en dit la date sous le code du régime date la militaire, et le
    formulaire la montre à son champ, sans en ouvrir un second."""
    corps = rendre("/simuler", {
        "naissance": "1962", "statut": "militaire", "debut": "18", "liquidation": "64",
        "metier2_debut": "38", "metier2_statut": "fonctionnaire_territorial_hospitalier",
        "demande_fonction_publique_etat": "2003-01-01"})[1]
    champs = re.findall(r'<input type="date" id="demande_(\w+)"[^>]*?value="([^"]*)"', corps)
    assert champs == [("pension_militaire", "2003-01-01"), ("cnracl", "")]
    assert "servie depuis le 1er janvier 2003" in html.unescape(corps)
    assert "n'est pas retenue" not in html.unescape(corps)


@pytest.mark.parametrize("nom,champs", [
    # Le système 4 y part un an plus tard, et le régime unique a sa ligne.
    ("carrière ordinaire", {"naissance": "1975"}),
    ("cadre", {"naissance": "1962", "statut": "salarie_prive_cadre", "debut": "22",
               "liquidation": "64", "unite_revenu": "moyen", "salaire": "1.6"}),
    ("fonctionnaire, rente RAFP",
     {"naissance": "1960", "statut": "fonctionnaire_etat", "primes": "0.2"}),
    ("mère de trois enfants", {"naissance": "1968", "sexe": "F", "enfants": "3"}),
    ("médecin, trois étages", {"naissance": "1965", "statut": "medecin_liberal",
                               "debut": "28", "liquidation": "66",
                               "unite_revenu": "moyen", "salaire": "2"}),
    ("petite pension, minimum vieillesse et garantie",
     {"naissance": "1950", "sexe": "F", "debut": "30", "liquidation": "65",
      "unite_revenu": "moyen", "salaire": "0.15"}),
])
def test_le_tableau_par_origine_s_additionne_colonne_par_colonne(saisies, nom, champs):
    """Les quatre systèmes, régime par régime : chaque colonne fait son total
    sur les montants AFFICHÉS, à un demi-centime près par ligne, comme le
    tableau du système 1 ; l'étage de plusieurs régimes fait, lui, au centime,
    la somme des lignes qui le suivent. Les totaux sont ceux que la page écrit
    ailleurs — la pension du système 1, celle de la chaîne du système 2 — et,
    pour le système 4, celle du modèle ramenée aux euros du même départ."""
    corps = rendre("/simuler", champs)[1]
    debut = corps.index("Les quatre systèmes, régime par régime, en euros de")
    tableau = corps[debut:corps.index("</table>", debut)]
    lignes = []
    for ligne in re.findall(r"<tr>(.*?)</tr>", tableau, re.S)[1:]:
        cellules = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", ligne, re.S)
        lignes.append((cellules[0], [_centimes(c) for c in cellules[1:]]))
    *detail, (libelle_total, totaux) = lignes
    assert "Pension de répartition" in libelle_total, nom

    retrait = '<span class="dont">'
    feuilles = []
    for rang, (libelle, montants) in enumerate(detail):
        suivantes = []
        for autre, autres in detail[rang + 1:]:
            if not autre.startswith(retrait):
                break
            suivantes.append(autres)
        if suivantes and not libelle.startswith(retrait):
            for colonne, montant in enumerate(montants):
                presents = [s[colonne] for s in suivantes if s[colonne] is not None]
                assert montant == (round(sum(presents), 2) if presents else None), (
                    f"{nom} : {libelle}, colonne {colonne + 1}")
        else:
            feuilles.append(montants)
    for colonne, total in enumerate(totaux):
        presents = [f[colonne] for f in feuilles if f[colonne] is not None]
        assert sum(presents) == pytest.approx(
            total, abs=0.005 * len(presents) + 0.005), f"{nom} : système {colonne + 1}"

    systeme1 = _bloc(corps, "de quoi votre pension actuelle est faite", "</table>")
    assert totaux[0] == _centimes(_bloc(systeme1, "<strong>Pension du système actuel",
                                        "</tr>")), nom
    chaine = _bloc(corps, "Construction du compte notionnel rétroactif", "</table>")
    assert totaux[1] == _nombres(_bloc(chaine, "Pension annuelle, en euros de",
                                       "</tr>"))[-1], nom
    resultat = saisies.simuler(champs).dictionnaire()
    liberal = resultat["scenarios"]["notionnel_liberal"]["pension_annuelle"]
    ramene = (liberal * resultat["liquidation_liberal"]["coefficient_euros_constants"]
              / resultat["unite"]["coefficient"])
    assert totaux[3] == round(ramene, 2), nom
    if champs.get("statut") == "fonctionnaire_etat":
        assert "Hors tableau : Retraite additionnelle de la fonction publique" in corps


@pytest.mark.parametrize("nom,champs,garantie", [
    ("petite pension, que la garantie complète",
     {"naissance": "1975", "debut": "22", "liquidation": "67", "salaire": "0.6"}, True),
    ("bon salaire, sans garantie",
     {"naissance": "1970", "debut": "22", "liquidation": "66", "salaire": "1.6"}, False),
])
def test_le_detail_de_la_proposition_ote_ce_que_le_fonds_retient(nom, champs, garantie):
    """Le fonds des mauvaises années retient 1 % de la pension que le compte sert,
    avant que la garantie ne complète ce qui reste (décision 147 du programme).
    Le détail du système 4 annonçait le capital divisé par le diviseur, et
    affichait un centième de moins. Les montants sont refaits ici sur ce que la
    page écrit : le capital, le diviseur, la rente."""
    corps = rendre("/simuler", {**champs, "unite_revenu": "moyen",
                                "statut": "salarie_prive_non_cadre"})[1]
    etapes = {ligne[0].split(")")[0]: ligne for ligne in _cellules(_bloc(
        corps, "La garantie vieillesse du système 4, étape par étape", "</table>"))}
    pension, retenu, rente, ressources, aide, servie = (
        _centimes(etapes[cle][2]) for cle in ("d", "d′", "e", "f", "g", "h"))
    capital = _nombres(_bloc(corps, "capital vaut ", " contre "))[0]
    diviseur = float(etapes["d"][1].rsplit("divisé par ", 1)[1].replace(",", "."))
    assert pension == pytest.approx(capital / diviseur, abs=0.05), nom
    assert etapes["d′"][0] == "d′) − fonds des mauvaises années"
    assert etapes["d′"][1].replace(" ", " ").startswith("1 % de d")
    assert retenu == pytest.approx(-0.01 * pension, abs=0.006), nom
    assert etapes["f"][1] == "d − d′ + e"
    assert ressources == pytest.approx(pension + retenu + rente, abs=0.011), nom
    assert etapes["h"][1] == "d − d′ + g dès le départ"
    assert servie == pytest.approx(pension + retenu + aide, abs=0.011), nom
    assert (aide > 0.0) is garantie, nom
    # Et la même ligne au tableau des quatre systèmes, qui en fait son total.
    origines = {ligne[0]: ligne for ligne in _cellules(_bloc(
        corps, "Les quatre systèmes, régime par régime, en euros de", "</table>"))}
    assert [_centimes(case) for case in origines["Fonds des mauvaises années"][1:]] == [
        None, None, None, retenu]


def _nombres(bloc: str) -> list[float]:
    """Les montants d'un fragment de HTML, dans l'ordre où ils s'y lisent."""
    return [float(m.replace("\u202f", "").replace(",", "."))
            for m in re.findall(r"([\d\u202f]+(?:,\d+)?)\u202f€", bloc)]


def _cellules(tableau: str) -> list[list[str]]:
    return [[re.sub(r"<[^>]+>", "", c) for c in
             re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", ligne, re.S)]
            for ligne in re.findall(r"<tr>(.*?)</tr>", tableau, re.S)]


def _bloc(corps: str, debut: str, fin: str) -> str:
    rang = corps.index(debut)
    return corps[rang:corps.index(fin, rang)]


@pytest.mark.parametrize("nom,champs", [
    ("carrière ordinaire", {"naissance": "1975"}),
    ("cadre", {"naissance": "1980", "statut": "salarie_prive_cadre",
               "unite_revenu": "moyen", "salaire": "2.5"}),
    ("artisan", {"naissance": "1970", "statut": "artisan"}),
    ("régime spécial", {"naissance": "1960", "statut": "agent_sncf",
                        "liquidation": "52"}),
    ("polypensionné", {"naissance": "1968", "unite_revenu": "moyen",
                       "salaire": "1", "metier2_debut": "40",
                       "metier2_statut": "artisan", "metier2_salaire": "1.5"}),
])
def test_les_chaines_de_calcul_se_refont_depuis_l_ecran(nom, champs):
    """Chaque ligne d'une chaîne doit se retrouver depuis celles du dessus.

    C'est ce que la page promet : « la chaîne de calcul est arithmétique ». Le
    contrôle porte donc sur les nombres AFFICHÉS, coefficients compris — un
    coefficient trop court rend la chaîne infaisable même quand le modèle a
    raison. Les bornes ne sont pas choisies : elles se déduisent des précisions
    d'affichage, et suivront si celles-ci changent.
    """
    corps = rendre("/simuler", champs)[1]
    pas_diviseur = 0.5 * 10 ** -pages.DECIMALES_DIVISEUR
    pas_facteur = 0.5 * 10 ** -pages.DECIMALES_FACTEUR

    # -- la cascade du scénario 1 au scénario 3 -----------------------------
    # Muette quand la bascule est postérieure au départ : il n'y a alors pas de
    # phase notionnelle à détailler, et le reste de la page le dit.
    if "Du scénario 1 au scénario 3" in corps:
        _verifier_cascade(nom, corps, pas_diviseur, pas_facteur)

    # -- le compte du scénario 2 --------------------------------------------
    compte = _bloc(corps, "Cotisations effectivement versées", "</table>")
    cotisations, capital, pension = _nombres(compte)[:3]
    rendement, diviseur = (
        float(x.replace("\u202f", "").replace(",", "."))
        for x in re.findall(r">×?([\d\u202f]+,\d+)(?: \(|</td>)", compte)[:2]
    )
    borne = 0.5 + cotisations * pas_facteur + rendement * 0.5
    assert abs(cotisations * rendement - capital) <= borne, f"{nom} : capital"
    borne = 0.01 + capital * pas_diviseur / diviseur + 0.5 / diviseur
    assert abs(capital / diviseur - pension) <= borne, f"{nom} : pension"


def _verifier_cascade(nom, corps, pas_diviseur, pas_facteur):
    """Les six lignes qui mènent du scénario 1 au scénario 3."""
    cascade = _bloc(corps, "Du scénario 1 au scénario 3", "</table>")
    rangs = {ligne[0][0]: ligne for ligne in _cellules(cascade)
             if ligne and ligne[0][:2] in ("a)", "b)", "c)", "d)", "e)", "f)")}
    valeur = {cle: _nombres(" ".join(ligne))[0] for cle, ligne in rangs.items()}
    coefficient = {
        cle: float(re.search(r"([\d\u202f]+,\d+)", ligne[1]).group(1)
                   .replace("\u202f", "").replace(",", "."))
        for cle, ligne in rangs.items()
        if re.search(r"([\d\u202f]+,\d+)", ligne[1])
    }

    # a) est au centime, b) à l'euro : chacun apporte sa propre imprécision.
    borne = 0.5 + valeur["a"] * pas_diviseur + coefficient["b"] * 0.005
    assert abs(valeur["a"] * coefficient["b"] - valeur["b"]) <= borne, f"{nom} : b)"
    borne = 0.5 + valeur["b"] * pas_facteur + coefficient["c"] * 0.5
    assert abs(valeur["b"] * coefficient["c"] - valeur["c"]) <= borne, f"{nom} : c)"
    assert abs(valeur["c"] + valeur["d"] - valeur["e"]) <= 1.5, f"{nom} : e)"
    borne = 0.5 + valeur["f"] * pas_diviseur / coefficient["f"] + 0.5 / coefficient["f"]
    assert abs(valeur["e"] / coefficient["f"] - valeur["f"]) <= borne, f"{nom} : f)"


def test_le_salaire_net_des_cartes_est_celui_de_la_fiche_de_paie():
    """Le même nombre est écrit à deux endroits : il doit y être le même.

    Ce test remplace celui qui vérifiait « mensuel × 12 = annuel » sur chaque
    carte. Le total annuel a quitté l'affichage — une pension se pense au mois,
    comme un salaire —, et avec lui le recoupement qu'il permettait. Le salaire
    net en offre un autre, et meilleur : il est écrit une fois en tête de
    chaque carte, et une seconde fois dans la fiche de paie repliée. Deux
    chemins de calcul, deux rendus, un seul nombre attendu. En net, le défaut
    depuis le 5 novembre 2026, demandé ici pour qu'il ne dépende pas du défaut ;
    en brut, la carte dit le salaire brut.
    """
    corps = rendre("/simuler", {**SIMULATION_TEMOIN, "montants": "net"})[1]
    blocs = re.findall(r'<div class="scenario">(.*?)<div class="barre', corps, re.S)
    assert len(blocs) == 4, f"{len(blocs)} systèmes affichés, quatre attendus"
    # Le nombre des cartes est NU depuis que l'unité est passée sous lui
    # (« 2 540,34 » puis « € net/mois ») : `_nombres` cherche un symbole et n'en
    # trouve plus. On le lit donc directement, à la française.
    def _nu(texte: str) -> float:
        return float(texte.replace("\u202f", "").replace(",", "."))

    cartes = [_nu(re.search(r'class="chiffre salaire">\s*'
                            r'<span class="categorie">salaire</span>\s*'
                            r'<span class="somme">(.*?)</span>',
                            bloc, re.S).group(1))
              for bloc in blocs]
    # La ligne « Salaire net » du tableau : deux cellules, le droit en vigueur
    # puis la proposition. Les trois premières cartes portent la première.
    ligne = re.search(r"<strong>Salaire net</strong>.*?</tr>", corps, re.S).group(0)
    tableau = _nombres(re.sub(r"<[^>]+>", " ", ligne))
    assert len(tableau) == 2, f"la ligne du tableau porte {len(tableau)} nombres"
    # La carte est à l'euro, la fiche de paie au centime : ils ne diffèrent
    # que de l'arrondi.
    for rang, attendu in enumerate([tableau[0]] * 3 + [tableau[1]]):
        assert abs(cartes[rang] - attendu) <= 0.5, (
            f"carte {rang + 1} : {cartes[rang]} en tête, {attendu} dans la fiche"
        )


#: Les seuils de chaque barème de la Lodeom, en SMIC (L. 752-3-2, III) :
#: l'exonération totale, le palier de l'innovation et de la croissance, la
#: sortie.
SEUILS_LODEOM = {
    "competitivite": ("barème de compétitivité", ["1,3 SMIC", "2,2 SMIC"]),
    "competitivite_renforcee": ("barème de compétitivité renforcée",
                                ["2 SMIC", "2,7 SMIC"]),
    "innovation_et_croissance": ("barème d'innovation et de croissance",
                                 ["1,7 SMIC", "2,5 SMIC", "3,5 SMIC"]),
}


def _allegement(corps: str) -> str:
    """Le paragraphe de la fiche de paie qui explique l'allègement, en clair."""
    trouve = re.search(r"<p><strong>L'allègement sur les bas salaires est calculé, "
                       r"pas ignoré\.</strong>(.*?)</p>", corps, re.S)
    assert trouve, "la fiche de paie n'explique pas l'allègement"
    return " ".join(re.sub(r"<[^>]+>", " ", html.unescape(trouve.group(1)))
                    .replace(" ", " ").replace("\xa0", " ").split())


@pytest.mark.parametrize("bareme", list(SEUILS_LODEOM))
def test_l_allegement_de_la_fiche_de_paie_dit_la_lodeom(bareme):
    """Outre-mer, l'employeur de la Lodeom ne reçoit pas la réduction générale
    (L. 752-3-2, VI) : l'explication de l'allègement nomme l'exonération et
    son barème, sa valeur maximale T, 32,41 % au 1er janvier 2026 (BOSS,
    § 1380), et ses seuils, au lieu des 40,21 % et des trois SMIC de la
    réduction générale, qu'elle garde sans la Lodeom."""
    libelle, seuils = SEUILS_LODEOM[bareme]
    texte = _allegement(rendre("/simuler", {**SIMULATION_TEMOIN, "lodeom": bareme})[1])
    assert "Lodeom" in texte and libelle in texte, texte
    assert "32,41 %" in texte, texte
    positions = [texte.find(seuil) for seuil in seuils]
    assert -1 not in positions and positions == sorted(positions), (seuils, texte)
    assert "40,21" not in texte and "trois SMIC" not in texte, texte
    sans = _allegement(rendre("/simuler", SIMULATION_TEMOIN)[1])
    assert "40,21 %" in sans and "trois SMIC" in sans and "Lodeom" not in sans


def test_les_colonnes_derivees_de_la_page_cout_se_refont():
    """Écarts et économies de la page Coût, reconstitués depuis les cumuls affichés.

    Ces colonnes ne sont pas des mesures : ce sont des différences et des
    rapports entre deux nombres de la même ligne ou de la ligne de référence.
    Elles doivent donc se retrouver, aux arrondis d'affichage près.
    """
    corps = rendre("/cout", {})[1]
    tableaux = re.findall(r"<table.*?</table>", corps, re.S)
    for tableau in tableaux:
        lignes = _cellules(tableau)
        entete = lignes[0] if lignes else []
        if not any("Écart" in cellule for cellule in entete):
            continue
        rang_cumul = next(i for i, c in enumerate(entete) if c.startswith("Cumul"))
        rang_ecart = next(i for i, c in enumerate(entete) if "Écart" in c)
        rang_economie = next((i for i, c in enumerate(entete) if "économie" in c), None)

        def milliards(cellule: str) -> float:
            return float(re.search(r"(-?[\d\u202f]+(?:,\d+)?)", cellule)
                         .group(1).replace("\u202f", "").replace(",", "."))

        reference = None
        for ligne in lignes[1:]:
            cumul = milliards(ligne[rang_cumul])
            if reference is None:
                reference = cumul
                continue
            if "—" in ligne[rang_ecart]:
                # La composante « dont garantie vieillesse » du scénario 6 :
                # une part d'une ligne, pas un système, et sans écart à refaire.
                continue
            ecart = float(re.search(r"(-?[\d,+]+)\u202f%", ligne[rang_ecart])
                          .group(1).replace(",", ".").lstrip("+"))
            attendu = (cumul / reference - 1) * 100
            assert abs(attendu - ecart) <= 0.1, f"écart : {ligne[0][:30]}"
            if rang_economie is not None and "—" not in ligne[rang_economie]:
                economie = milliards(ligne[rang_economie])
                assert abs((cumul - reference) - economie) <= 1.5, (
                    f"économie : {ligne[0][:30]}"
                )


@pytest.mark.parametrize("nom,champs", [
    ("départ à l'âge de référence", {"naissance": "1975", "liquidation": "67"}),
    ("départ anticipé de deux ans", {"naissance": "1975", "liquidation": "62"}),
    # Dix ans d'anticipation : le coefficient tombe à 0,43, et la formule
    # affichée donnait deux fois trop sans dire pourquoi.
    ("départ très anticipé", {"naissance": "1975", "debut": "30", "liquidation": "55"}),
    ("bas salaire", {"naissance": "1955", "unite_revenu": "moyen", "salaire": "0.4"}),
])
def test_la_formule_affichee_retrouve_la_pension_du_regime(saisies, nom, champs):
    """La colonne « Calcul » doit produire le montant de la ligne.

    Elle est écrite pour être refaite : points × valeur de service, cotisations
    × rendement, et le coefficient d'anticipation quand il s'applique. Ce
    dernier manquait, si bien qu'à dix ans d'anticipation la formule donnait
    2,3 fois le montant affiché.
    """
    comparaison = saisies.simuler(champs)
    for pension in comparaison.actuel.pensions_par_regime:
        if "points ×" not in pension.detail:
            continue
        points = re.search(r"([\d,]+\.\d+) points × valeur de service ([\d.]+)",
                           pension.detail)
        refait = float(points.group(1).replace(",", "")) * float(points.group(2))
        cotisations = re.search(
            r"cotisations revalorisées ([\d,]+) € × rendement ([\d.]+)%",
            pension.detail,
        )
        if cotisations:
            refait += (float(cotisations.group(1).replace(",", ""))
                       * float(cotisations.group(2)) / 100)
        anticipation = re.search(r"coefficient d'anticipation ([\d.]+)", pension.detail)
        if anticipation:
            refait *= float(anticipation.group(1))
        # Les points sont affichés au centième et les cotisations à l'euro :
        # l'écart ne peut venir que de là.
        assert refait == pytest.approx(pension.montant, abs=0.25), (
            f"{nom}, {pension.regime} : « {pension.detail} » donne {refait:,.2f} €, "
            f"la ligne affiche {pension.montant:,.2f} €"
        )


def _montant_a_sa_date(pension) -> float:
    """Le montant d'une pension à sa date d'effet, que sa formule produit :
    celui de la ligne, sauf pour une pension servie à une autre date que le
    départ déclaré, que la ligne mène à ce départ."""
    return pension.montant if pension.montant_a_l_effet is None else pension.montant_a_l_effet


def _refaire_la_formule(detail: str) -> float | None:
    """Le montant que produit une formule affichée, ou None si elle n'en est pas une.

    Les deux familles : régimes en points — points × valeur de service, plus
    éventuellement cotisations × rendement, le tout multiplié par un coefficient
    d'anticipation — et régimes en annuités — salaire de référence × taux ×
    durée, éventuellement porté au minimum contributif.
    """
    def sans_virgules(texte: str) -> float:
        return float(texte.replace(",", ""))

    def fraction_des_cultes() -> float:
        """La fraction d'avant 1998 du régime des cultes : le maximum au prorata
        de la durée, décoté ou surcoté, et ses majorations au minimum
        contributif."""
        trouve = re.search(r"avant 1998, maximum ([\d,]+\.\d+) € × (\d+)/(\d+)"
                           r"(?: × (?:décote|surcote) ([\d.]+))?([^=]*)=", detail)
        if not trouve:
            return 0.0
        maximum, retenus, duree, coefficient, majorations = trouve.groups()
        return (sans_virgules(maximum) * int(retenus) / int(duree) * float(coefficient or 1.0)
                + sum(sans_virgules(m) for m in re.findall(r"\+ ([\d,]+\.\d+) € pour",
                                                            majorations)))

    if detail.startswith("avant 1998, maximum"):
        return fraction_des_cultes()
    annuites = re.match(r"(?:SR|forfait) ([\d,]+\.\d+) € × taux ([\d.]+)% × (\d+)/(\d+)",
                        detail)
    if annuites:
        reference, taux, acquis, requis = annuites.groups()
        montant = sans_virgules(reference) * float(taux) / 100 * int(acquis) / int(requis)
        # Le taux maximum atteint : les bonifications de L. 12 portent le
        # pourcentage de 75 à 80 %, et le prorata s'y arrête — à 80/75 dans les
        # trois régimes du code des pensions, dont le taux plein est de 75 %.
        maximum = re.search(r"taux maximum (\d+)% atteint", detail)
        if maximum:
            montant = min(montant, sans_virgules(reference) * float(taux) / 100
                          * int(maximum.group(1)) / 75)
        surcote = re.search(r"surcote parentale ([\d.]+)%", detail)
        if surcote:
            montant *= 1 + float(surcote.group(1)) / 100
        # Les quatre planchers disent de combien ils relèvent la pension.
        plancher = re.search(
            r"porté au minimum (?:contributif|garanti|de pension|de Mayotte) par \+ ([\d,]+\.\d+) €",
            detail)
        # Le salaire minimal des industries électriques et gazières dit ce qu'il ajoute.
        minimal = re.search(r"relevée au salaire minimal de la branche par \+ ([\d,]+\.\d+) €", detail)
        # Le supplément de pension de l'aide-soignant, servi après la décote et
        # le minimum garanti, dit son montant.
        supplements = re.findall(
            r"supplément de [\d.]+% du traitement[^,]*, ([\d,]+\.\d+) €", detail)
        # Le talon des navigants dit ce qu'il ajoute, la décote faite
        # (R. 6527-47, `releverAuTalon`).
        talon = re.search(r"relevée au talon de [^:]*: \+ ([\d,]+\.\d+) €", detail)
        # Ce que la caisse retient de toutes ses pensions, en Nouvelle-Calédonie,
        # se prend sur la pension de ses services (Lp. 232-5), avant que le minimum
        # de la caisse ne la relève.
        retenue = re.search(r", moins ([\d.]+)% que la caisse retient", detail)
        return ((montant + fraction_des_cultes()
                 + (sans_virgules(talon.group(1)) if talon else 0.0))
                * (1 - float(retenue.group(1)) / 100 if retenue else 1.0)
                + (sans_virgules(minimal.group(1)) if minimal else 0.0)
                + (sans_virgules(plancher.group(1)) if plancher else 0.0)
                + sum(sans_virgules(supplement) for supplement in supplements))

    # La pension agricole que borne la moitié du plafond (L. 732-24, III) :
    # le plafond, et la surcote qui le majore.
    plafond = re.match(r"moitié du plafond ([\d,]+\.\d+) €"
                       r"(?: × coefficient de majoration ([\d.]+))?", detail)
    if plafond:
        return sans_virgules(plafond.group(1)) * float(plafond.group(2) or 1.0)

    points = re.search(r"([\d,]+\.\d+) points × valeur de service ([\d.]+)", detail)
    # La part des non-salariés agricoles depuis 2026 qui se calcule sur le
    # revenu annuel moyen des années depuis 2016 : revenu × taux × durée.
    revenu = re.search(
        r"revenu annuel moyen ([\d,]+\.\d+) € × taux ([\d.]+)% × (\d+)/(\d+)", detail)
    if not points and not revenu:
        return None
    montant = 0.0
    if points:
        montant = sans_virgules(points.group(1)) * float(points.group(2))
        # Coefficient de durée de la proportionnelle agricole : « 37,5 /
        # durée requise », affiché à la suite de la valeur de service parce
        # qu'il ne multiplie que les points, ni le forfait ni les cotisations.
        duree = re.search(
            r"points × valeur de service [\d.]+ € × ([\d.]+)", detail)
        if duree:
            montant *= float(duree.group(1))
    if revenu:
        montant += (sans_virgules(revenu.group(1)) * float(revenu.group(2)) / 100
                    * int(revenu.group(3)) / int(revenu.group(4)))
    # Part forfaitaire d'un régime MIXTE : la retraite forfaitaire agricole,
    # proratisée sur la durée, s'ajoute aux points.
    forfait = re.search(r"forfait ([\d,]+\.\d+) € \(\d+/\d+\)", detail)
    if forfait:
        montant += sans_virgules(forfait.group(1))
    cotisations = re.search(
        r"cotisations revalorisées ([\d,]+) € × rendement ([\d.]+)%", detail)
    if cotisations:
        montant += sans_virgules(cotisations.group(1)) * float(cotisations.group(2)) / 100
    # Les annuités du chef agricole d'avant 1981, portées au plancher (R. 732-69,
    # décret n° 68-571) : ce qu'elles ajoutent au rendement de leurs cotisations.
    annuites_du_chef = re.search(
        r"annuités de chef d'avant 1981 : [^=]*?([\d,]+\.\d+) € de plus que leur rendement",
        detail)
    if annuites_du_chef:
        montant += sans_virgules(annuites_du_chef.group(1))
    # Le coefficient d'un régime en points se nomme par ce qu'il fait :
    # « anticipation » quand il retire, « majoration » quand il ajoute — c'est
    # le cas de l'Ircantec liquidée après le taux plein, et lui seul.
    coefficient = re.search(
        r"coefficient (?:d'anticipation|de majoration) ([\d.]+)", detail)
    if coefficient:
        montant *= float(coefficient.group(1))
    # La majoration du report de la CAFAT d'avant juin 1985 dit son montant.
    report = re.search(r"majoration du report de \d+ trimestres[^:]*: ([\d,]+\.\d+) €", detail)
    if report:
        montant += sans_virgules(report.group(1))
    # Les deux minima des exploitants disent ce qu'ils ajoutent : la pension
    # majorée de référence en euros, le complément de la RCO en points, à la
    # valeur de service de la formule.
    majoree = re.search(
        r"porté à la pension majorée de référence par \+ ([\d,]+\.\d+) €", detail)
    if majoree:
        montant += sans_virgules(majoree.group(1))
    differentiel = re.search(r"complément différentiel de ([\d,]+) points", detail)
    if differentiel and points:
        montant += sans_virgules(differentiel.group(1)) * float(points.group(2))
    return montant


def test_toute_formule_affichee_retrouve_le_montant_de_sa_ligne(saisies):
    """Balayage de tous les statuts, à l'heure et anticipé.

    La colonne « Calcul » est écrite pour être refaite. Trois facteurs y
    manquaient : le coefficient d'anticipation des régimes en points — 2,3 fois
    d'écart à dix ans d'anticipation —, les décimales des points, et le montant
    du relèvement au minimum contributif.
    """
    ecarts = []
    controlees = 0
    branches = set()
    # Deux branches que le balayage par statut n'atteint pas : le minimum
    # garanti de la fonction publique, qui demande une carrière très courte, et
    # la surcote parentale, qui demande une mère de trois enfants au-delà de
    # l'âge de référence. Elles sont nommées, sans quoi elles resteraient
    # muettes — le minimum garanti l'est resté jusqu'ici.
    particuliers = [
        ("fonctionnaire_etat", {"naissance": "1950", "statut": "fonctionnaire_etat",
                                "debut": "40", "liquidation": "62",
                                "unite_revenu": "moyen", "salaire": "0.3"}),
        # Génération 1969 : âge légal de 64 ans, donc quatre trimestres dans
        # l'année qui le précède. La fenêtre reste ouverte aux générations 1965
        # à 1968, dont la suspension de 2026 laisse l'âge légal entre 63 ans et
        # 63 ans et 9 mois.
        ("surcote parentale", {"naissance": "1969", "sexe": "F", "enfants": "3",
                               "debut": "20", "liquidation": "64",
                               "unite_revenu": "moyen", "salaire": "1"}),
    ]
    for statut in [affiliation["code"] for affiliation in pages.statuts(site().contexte)]:
        # Quatre carrières par statut : complète, très anticipée, ancienne, et
        # une carrière COURTE — c'est elle qui déclenche les planchers, minimum
        # contributif et minimum garanti, et aucune des trois autres ne les
        # atteignait. Le relèvement au minimum garanti est resté sans montant
        # affiché jusqu'à ce que celle-ci l'exerce.
        for naissance, debut, liquidation in (("1975", "21", "67"),
                                              ("1975", "30", "55"),
                                              ("1955", "20", "64"),
                                              ("1960", "38", "64")):
            champs = {"naissance": naissance, "statut": statut, "debut": debut,
                      "liquidation": liquidation, "unite_revenu": "moyen",
                      "salaire": "0.4"}
            try:
                comparaison = saisies.simuler(champs)
            except (RefusDuPortage, DonneeInsuffisante, KeyError, ValueError):
                continue
            for pension in comparaison.actuel.pensions_par_regime:
                refait = _refaire_la_formule(pension.detail)
                if refait is None or pension.montant == 0:
                    continue
                controlees += 1
                for marqueur in ("minimum contributif", "minimum garanti",
                                 "minimum de pension", "coefficient d'anticipation",
                                 "coefficient de majoration", "surcote parentale",
                                 "pension majorée de référence",
                                 "complément différentiel", "que la caisse retient",
                                 "salaire minimal de la branche"):
                    if marqueur in pension.detail:
                        branches.add(marqueur)
                # Les grandeurs de la formule sont arrondies pour l'affichage :
                # un euro sur le salaire de référence, un centime sur les points.
                # Une pension servie avant le départ — celle du militaire radié
                # à sa limite d'âge — a sa formule à sa date d'effet.
                montant = _montant_a_sa_date(pension)
                if abs(refait - montant) > 0.25:
                    ecarts.append(
                        f"{statut}/{naissance}/{liquidation} {pension.regime} : "
                        f"« {pension.detail[:70]} » donne {refait:,.2f} €, "
                        f"la ligne affiche {montant:,.2f} €"
                    )
    for nom, champs in particuliers:
        for pension in saisies.simuler(champs).actuel.pensions_par_regime:
            refait = _refaire_la_formule(pension.detail)
            if refait is None or pension.montant == 0:
                continue
            controlees += 1
            for marqueur in ("minimum contributif", "minimum garanti",
                             "minimum de pension", "coefficient d'anticipation",
                             "coefficient de majoration", "surcote parentale",
                             "pension majorée de référence", "complément différentiel",
                             "que la caisse retient", "salaire minimal de la branche"):
                if marqueur in pension.detail:
                    branches.add(marqueur)
            if abs(refait - _montant_a_sa_date(pension)) > 0.25:
                ecarts.append(
                    f"{nom} {pension.regime} : « {pension.detail[:70]} » donne "
                    f"{refait:,.2f} €, la ligne affiche {_montant_a_sa_date(pension):,.2f} €"
                )

    assert not ecarts, "\n".join(ecarts[:8])
    # Un balayage qui n'exerce rien passe toujours : le compte et la liste des
    # branches sont le garde-fou. Écrit une première fois, ce test dépaquetait
    # mal les statuts et contrôlait ZÉRO formule, en vert.
    assert controlees > 150, f"{controlees} formules seulement ont été refaites"
    assert branches == {"minimum contributif", "minimum garanti", "minimum de pension",
                        "coefficient d'anticipation",
                        "coefficient de majoration", "surcote parentale",
                        "pension majorée de référence", "complément différentiel",
                        "que la caisse retient", "salaire minimal de la branche"}, (
        f"branches non exercées : {branches}"
    )


def test_les_selecteurs_du_resume_vocal_existent_dans_le_html():
    """Le résumé lu par les synthèses vocales vise des classes du HTML rendu.

    Elles vivent dans deux fichiers que rien ne relie : le sélecteur est écrit
    dans ``index.html``, la classe dans ``moteur/js/pages.js``. « .mensuel » y a été visé
    pendant tout ce temps sans jamais exister, si bien que l'annonce se
    réduisait au titre — exactement ce que cette région est là pour éviter.
    """
    from pathlib import Path

    racine = Path(__file__).resolve().parents[1]
    amorce = page_et_routeur()
    resume = amorce[amorce.index("function resume("):amorce.index("function chargement(")]
    selecteurs = re.findall(r'querySelector(?:All)?\("([^"]+)"\)', resume)
    assert selecteurs, "le résumé vocal ne vise plus aucune classe"

    # Deux rendus : « .erreur » n'existe que sur le chemin du refus, les autres
    # que sur celui du calcul. Chaque classe visée doit exister dans l'un des deux.
    classes = set()
    for champs in ({"naissance": "1975"}, {"naissance": "1700"}):
        for attribut in re.findall(r'class="([^"]*)"',
                                   rendre("/simuler", champs)[1]):
            classes.update(attribut.split())
    for selecteur in selecteurs:
        for classe in re.findall(r"\.([a-z-]+)", selecteur):
            assert classe in classes, (
                f"« {selecteur} » vise « .{classe} », absent du HTML rendu"
            )


def test_le_resume_vocal_annonce_bien_les_montants():
    """Et le sélecteur doit trouver quelque chose, pas seulement exister.

    L'étiquette compte autant que le montant : le système 4 annonce
    « retraite jusqu'à », et `resume()` dans ``index.html`` reprend ce qui
    suit le mot « retraite » pour que l'annonce vocale dise le plafond comme
    un plafond. Un scénario dont l'étiquette ne commencerait plus par
    « retraite » ferait dire à l'oreille autre chose qu'à l'œil.
    """
    corps = rendre("/simuler", {"naissance": "1975"})[1]
    blocs = re.findall(r'<div class="scenario">(.*?)<div class="barre', corps, re.S)
    assert len(blocs) == 4
    etiquettes = []
    for bloc in blocs:
        assert re.search(r'class="titre">[^<]+<', bloc), "système sans titre"
        trouve = re.search(r'class="chiffre principal">\s*<span class="categorie">'
                           r'(retraite[^<]*)</span>\s*<span class="somme">[^<]+<',
                           bloc)
        assert trouve, "scénario sans montant mis en avant"
        etiquettes.append(trouve.group(1))
    # Un seul plafond, et c'est celui de la proposition : les trois autres
    # systèmes ne dépendent d'aucune décision de l'assuré.
    assert etiquettes[:3] == ["retraite"] * 3
    assert etiquettes[3] == "retraite jusqu'à"


def test_le_portage_javascript_arrondit_comme_python():
    """Les demis, là où les deux langages divergent par défaut.

    ``round`` va au pair en Python, ``Math.round`` monte en JavaScript. Le lien
    de bascule d'unité écrit un nombre arrondi : s'il différait d'un côté, le
    site et la référence n'enverraient pas vers la même adresse. Les valeurs
    balayées ici sont choisies pour tomber PILE sur un demi — seizièmes et
    huitièmes, exacts en binaire — puisque c'est le seul cas litigieux.
    """
    import json
    import random
    import shutil
    import struct
    import subprocess
    import tempfile
    from pathlib import Path

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")

    alea = random.Random(20260910)
    valeurs = set()
    for n in range(1, 2000):
        # n/16 et n/8 sont exacts en binaire : leur 4e et 3e décimale est un 5
        # franc, et c'est la parité du chiffre précédent qui doit trancher.
        valeurs.update((n / 16, n / 8, n / 2, n / 1000))
    for _ in range(2000):
        valeurs.add(alea.uniform(0.1, 10))
        valeurs.add(alea.uniform(0, 40000))
        # Des doubles quelconques, tirés bit à bit : aucune structure décimale.
        tire = struct.unpack("<d", struct.pack("<Q", alea.getrandbits(64)))[0]
        if tire == tire and 0 <= abs(tire) < 1e15:
            valeurs.add(abs(tire))

    cas = [{"x": x, "attendus": [f"{round(x, d):g}" for d in range(5)]}
           for x in sorted(valeurs)]

    racine = Path(__file__).resolve().parents[1]
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8",
                                     delete=False) as fichier:
        json.dump(cas, fichier)
        chemin = fichier.name
    try:
        execution = subprocess.run(
            ["node", "tests/js/comparer-arrondis.mjs", chemin],
            cwd=racine, capture_output=True, text=True, encoding="utf-8", check=False,
        )
    finally:
        Path(chemin).unlink(missing_ok=True)
    assert execution.returncode == 0, execution.stdout + execution.stderr


def _refus_du_modele(saisies, requete: dict) -> str | None:
    """Le refus que le pont rapporte de cette saisie — celui de la saisie du
    portage, ou de sa carrière —, ou ``None`` si le moteur Python la calcule."""
    try:
        saisies.simuler(requete)
    except RefusDuPortage as erreur:
        return str(erreur)
    return None


def _refus_de_la_page(corps: str) -> str | None:
    """Le refus que la page écrit, ou ``None`` si elle calcule."""
    trouve = re.search(r'<div class="erreur"><strong>Saisie refusée\.</strong> (.*?)</div>',
                       corps, re.S)
    return html.unescape(trouve.group(1)) if trouve else None


#: Ce qu'un rendu ne doit jamais laisser passer : un nombre que le calcul n'a
#: pas su écrire, une valeur absente, un objet écrit tel quel.
TROUS = ("NaN", "undefined", "Infinity", "[object Object]")


def test_les_pages_au_hasard_calculent_et_refusent_comme_le_modele(saisies):
    """Des saisies auxquelles personne n'a pensé, dans les deux unités et
    jusqu'à leurs bords.

    Jusqu'à la phase 8, ce test comparait ces pages, caractère par caractère, à
    celles que rendait le Python — le texte du site était écrit deux fois. Il
    ne l'est plus qu'en JavaScript ; ce qui reste à confronter, ce sont les
    deux moteurs. Une saisie que le modèle refuse, la page la refuse du même
    mot ; une saisie qu'il calcule, la page la rend sans trou — ni ``NaN``, ni
    ``undefined``, ni ``Infinity``. La comparaison des seuls résultats
    (``tests/js/comparer.mjs``) ne voit ni les libellés, ni les aides chiffrées,
    ni le lien de bascule d'unité : c'est là que ces trous se logeraient. La
    saisie n'a plus qu'un exemplaire, le portage (action 161, étape 6) : le
    refus du modèle est celui que le pont en rapporte, et le moteur Python
    simule la carrière de toute saisie que la page calcule.
    """
    import random

    alea = random.Random(20260910)
    statuts = list(saisies.simulateur().affiliations.codes)
    # Les bords comptent plus que le milieu : ce sont eux que l'arrondi fait
    # basculer d'un côté ou de l'autre des bornes du modèle.
    echelle = site().contexte.echelle(SAISIE.Saisie())
    plancher, plafond = round(echelle.mensuel(0.1)), round(echelle.mensuel(10))
    euros = [str(plancher - 1), str(plancher), str(plafond), str(plafond + 1),
             "0", "3500", "1", f"{alea.uniform(1, 40000):.2f}"]
    multiples = ["0.099", "0.1", "10", "10.001", "1", "0.0005",
                 f"{alea.uniform(0.1, 10):.4f}", f"{alea.uniform(0.1, 10):.6f}"]

    requetes = []
    for _ in range(40):
        unite = alea.choice(["euros_mois", "moyen"])
        debut = alea.randint(14, 30)
        requete = {
            "naissance": str(alea.randint(1900, 2005)),
            "naissance_mois": str(alea.randint(1, 12)),
            "sexe": alea.choice(["H", "F"]),
            "statut": alea.choice(statuts),
            "debut": str(debut),
            "liquidation": str(alea.randint(max(41, debut + 1), 75)),
            "unite_revenu": unite,
            "salaire": alea.choice(euros if unite == "euros_mois" else multiples),
            "profil": alea.choice([code for code, _ in SAISIE.PROFILS]),
        }
        for rang, age in enumerate(sorted(alea.sample(
                range(debut + 1, int(requete["liquidation"])),
                min(alea.randint(0, 2), max(0, int(requete["liquidation"]) - debut - 1)),
        )), start=2):
            requete[f"metier{rang}_debut"] = str(age)
            requete[f"metier{rang}_statut"] = alea.choice(statuts)
            requete[f"metier{rang}_salaire"] = alea.choice(
                euros if unite == "euros_mois" else multiples
            )
        requetes.append(requete)

    # LA SAISIE PAR LA PENSION A SA PROPRE SÉRIE, et elle est plus courte parce
    # qu'elle coûte vingt fois plus cher : chacune de ces pages inverse le
    # scénario 1 par une dichotomie de dix-huit coupes. C'est la seule boucle
    # du site dont le résultat dépend de l'ordre des opérations flottantes —
    # une différence d'un ulp sur une comparaison et les deux moteurs prennent
    # des branches différentes —, et c'est donc celle qu'il faut le plus
    # sûrement comparer sur des carrières auxquelles personne n'a pensé. Les
    # montants tirés balaient les trois refus autant que les inversions qui
    # aboutissent.
    for _ in range(12):
        debut = alea.randint(14, 30)
        requetes.append({
            "naissance": str(alea.randint(1930, 2000)),
            "naissance_mois": str(alea.randint(1, 12)),
            "sexe": alea.choice(["H", "F"]),
            "statut": alea.choice(statuts),
            "debut": str(debut),
            "liquidation": str(alea.randint(max(41, debut + 1), 75)),
            "montants": alea.choice(["net", "brut"]),
            "saisie_par": "pension",
            "pension": alea.choice(
                ["1", "500", "1200", "1500", "2400", "9000",
                 f"{alea.uniform(200, 5000):.2f}"]
            ),
        })

    for requete in requetes:
        corps = re.sub(r'(<pre class="json">).*?(</pre>)', r"\1\2",
                       rendre("/simuler", requete)[1], flags=re.S)
        assert _refus_de_la_page(corps) == _refus_du_modele(saisies, requete), requete
        for trou in TROUS:
            assert trou not in corps, (trou, requete)


def test_les_refus_de_saisie_disent_le_mot_du_modele(saisies):
    """Un refus est une page comme une autre, et le modèle en dit le mot.

    Le tirage au hasard de la page précédente ne produit guère que des
    carrières valides : il ne dirait rien des phrases que le simulateur écrit
    quand il refuse. Ce sont pourtant elles que le lecteur lit le plus
    souvent, et elles citent des bornes — années, motifs, âges — que les deux
    moteurs pourraient écrire autrement sans qu'aucun chiffre ne bouge. La
    saisie n'a plus qu'un exemplaire, le portage (action 161, étape 6) : le
    refus de la page doit être celui que le pont rapporte de la saisie, mot
    pour mot, et chaque saisie tomber du côté que ce test lui assigne.
    """
    refuses = [
        {"interruptions": "0:999999999:chomage_indemnise"},
        {"interruptions": "1200:1300:maladie"},
        # Une année qu'aucun des deux moteurs n'écrit pareil une fois relue :
        # « 1e+21 » en JavaScript, l'entier exact en Python.
        {"interruptions": "999999999999999999999:2000:maladie"},
        {"interruptions": "0009999:2000:maladie"},
        {"interruptions": "-1990:2000:maladie"},
        {"interruptions": "2004:2003:maladie"},
        {"interruptions": "1998:2002:educaton_enfant"},
        {"interruptions": "1995-1997"},
        {"naissance": "inf"},
        {"naissance": "1_975"},
        {"naissance": "1700"},
        {"unite_revenu": "euros_mois", "salaire": "nan"},
        {"unite_revenu": "euros_mois", "salaire": "1e400"},
        {"unite_revenu": "euros_mois", "salaire": "1"},
        {"debut": "12"},
        {"liquidation": "120"},
        {"enfants": "99"},
        {"primes": "0.99"},
        {"euros": "9999"},
        {"statut": "astronaute"},
        {"metier2_debut": "18", "metier2_statut": "salarie_prive_cadre"},
        # L'invalidité et l'inaptitude (docs/architecture.md, § 11) : un champ
        # orphelin, une réponse qui n'en est pas une, une date hors de la
        # carrière, un taux hors de ses bornes, une radiation qui ne clôt
        # aucun emploi de fonctionnaire civil, ou que la carrière ne suit pas.
        {"taux_invalidite": "50"},
        {"inaptitude": "peut-etre"},
        {"invalidite": "1980-01"},
        {"radiation_invalidite": "2010-01", "taux_invalidite": "150"},
        {"radiation_invalidite": "2010-01"},
        {"statut": "fonctionnaire_etat", "radiation_invalidite": "2010-01"},
        # L'invalidité du conjoint : sans conjoint, illisible, avant sa naissance.
        {"conjoint_invalidite": "2024-02"},
        {"conjoint": "1962", "conjoint_invalidite": "2024-13"},
        {"conjoint": "1962", "conjoint_invalidite": "1961-12"},
        # Sa propre retraite : sans conjoint, illisible, avant sa naissance.
        {"conjoint_retraite": "2024-02"},
        {"conjoint": "1962", "conjoint_retraite": "2024-13"},
        {"conjoint": "1962", "conjoint_retraite": "1961-12"},
        # Son ménage et ses revenus d'activité : sans conjoint, une union que la
        # saisie ne connaît pas, des revenus d'activité au-delà de ses
        # ressources, les ressources d'un nouveau conjoint sans union.
        {"nouvelle_union": "pacs"},
        {"conjoint": "1962", "nouvelle_union": "veuvage"},
        {"conjoint": "1962", "ressources_conjoint": "4000", "activite_conjoint": "4100"},
        {"conjoint": "1962", "ressources_nouveau_conjoint": "5000"},
        # Les carrières hors de France (docs/architecture.md, § 11) : une ligne
        # incomplète, une activité ou un État que la saisie ne connaît pas, la
        # France, des dates hors de la carrière ou qui se chevauchent, une
        # pension sans montant, un État absent du tableau des accords.
        {"etranger1_pays": "DE"},
        {"etranger1_pays": "DE", "etranger1_debut": "1990-01", "etranger1_fin": "1992-01",
         "etranger1_activite": "independante"},
        {"etranger1_pays": "FR", "etranger1_debut": "1990-01", "etranger1_fin": "1992-01"},
        {"etranger1_pays": "Maroc", "etranger1_debut": "1990-01", "etranger1_fin": "1992-01"},
        {"etranger1_pays": "DE", "etranger1_debut": "1988-01", "etranger1_fin": "1992-01"},
        {"etranger1_pays": "DE", "etranger1_debut": "2035-01", "etranger1_fin": "2042-01"},
        {"etranger1_pays": "DE", "etranger1_debut": "1995-01", "etranger1_fin": "1999-01",
         "etranger2_pays": "AT", "etranger2_debut": "1998-12", "etranger2_fin": "2001-01"},
        {"pension_etrangere1_pays": "DE", "pension_etrangere1_debut": "2040-01"},
        {"pension_etrangere1_pays": "DE", "pension_etrangere1": "300",
         "pension_etrangere1_debut": f"{1975 + SAISIE.AGE_LIQUIDATION_MAXIMAL + 1}-01"},
        {"etranger1_pays": "ZZ", "etranger1_debut": "1995-01", "etranger1_fin": "1999-01"},
        {"residence": "OI"},
        # La réversion des non-salariés agricoles (action 138, étape 8) : un
        # montant sans mois, un mois sans montant, illisible, au mois de la
        # naissance, du 15 janvier présumé, un montant négatif.
        {"reversion_agricole_mensuel": "150"},
        {"reversion_agricole": "2010-03"},
        {"reversion_agricole": "2010-13", "reversion_agricole_mensuel": "150"},
        {"reversion_agricole": "1975-01", "reversion_agricole_mensuel": "150"},
        {"reversion_agricole": "2010-03", "reversion_agricole_mensuel": "-1"},
        # La charge des enfants (action 138, étape 4) : un enfant sans naissance
        # dite, des études qui finissent le mois de la naissance.
        {"enfants": "2", "naissances": "1995", "charge_enfants": "2:etudes"},
        {"enfants": "1", "naissances": "1995", "charge_enfants": "1:etudes:1995-01"},
        # La catégorie de la pension d'invalidité (action 138, étape 4) : sans
        # la pension qu'elle qualifie, hors des trois de L. 341-4.
        {"categorie_invalidite": "2"},
        {"invalidite": "2020-03", "categorie_invalidite": "4"},
    ]
    # Les voisines immédiates de ces refus, qui doivent au contraire calculer :
    # une borne posée d'un cran trop loin se verrait ici, et nulle part ailleurs.
    acceptees = [
        {"interruptions": "1995:1999:education_enfant"},
        {"interruptions": f"{SAISIE.ANNEE_CARRIERE_MINIMALE}:1990:sans_activite"},
        {"unite_revenu": "euros_mois", "salaire": "1e3"},
        {"enfants": str(SAISIE.ENFANTS_MAXIMUM)},
        {"inaptitude": "oui"},
        {"invalidite": "2020-03"},
        {"statut": "fonctionnaire_etat", "radiation_invalidite": "2010-01",
         "metier2_debut": "2010-01", "metier2_statut": "sans_activite"},
        {"statut": "fonctionnaire_etat", "radiation_invalidite": "2010-06",
         "invalidite_imputable": "oui", "taux_invalidite": "60",
         "metier2_debut": "2010-06", "metier2_statut": "salarie_prive_non_cadre"},
        {"conjoint": "1962", "conjoint_invalidite": "1962-02"},
        {"conjoint": "1962", "conjoint_retraite": "1962-02"},
        {"conjoint": "1962", "ressources_conjoint": "4000", "activite_conjoint": "4000",
         "nouvelle_union": "concubinage", "ressources_nouveau_conjoint": "0"},
        {"etranger1_pays": "DE", "etranger1_debut": "1989-01", "etranger1_fin": "1992-01",
         "etranger1_activite": "non_salariee", "pension_etrangere1_pays": "DE",
         "pension_etrangere1": "300", "pension_etrangere1_debut": "2050-01",
         "residence": "PT"},
        {"etranger1_pays": "autre", "etranger1_debut": "1995-01", "etranger1_fin": "1999-01",
         "etranger2_pays": "OI", "etranger2_debut": "1999-01", "etranger2_fin": "2001-01"},
        {"reversion_agricole": "1975-02", "reversion_agricole_mensuel": "0"},
        {"enfants": "2", "naissances": "1995", "charge_enfants": "1:etudes"},
        {"enfants": "1", "naissances": "1995", "charge_enfants": "1:etudes:1995-02"},
        {"invalidite": "2020-03", "categorie_invalidite": "3"},
    ]

    for champs_, refuse in ((refuses, True), (acceptees, False)):
        for champs in champs_:
            requete = {"naissance": "1975", **champs}
            page = _refus_de_la_page(rendre("/simuler", requete)[1])
            modele = _refus_du_modele(saisies, requete)
            # Le test ne vaut que si chaque saisie tombe du côté attendu : une
            # borne relâchée les ferait toutes calculer, et la comparaison
            # passerait sans rien couvrir.
            assert (page is not None) is refuse, (
                f"{requete} : le simulateur "
                + ("calcule au lieu de refuser" if refuse else "refuse au lieu de calculer"))
            assert page == modele, requete


def _sans_nan(valeur):
    """NaN et infinis en ``null`` : la norme JSON ne connaît qu'eux."""
    if isinstance(valeur, float) and (valeur != valeur or valeur in (
            float("inf"), float("-inf"))):
        return None
    if isinstance(valeur, dict):
        return {cle: _sans_nan(v) for cle, v in valeur.items()}
    if isinstance(valeur, list):
        return [_sans_nan(v) for v in valeur]
    return valeur


def test_la_page_ne_depend_d_aucun_service_exterieur():
    """« Tout doit déjà être là » : aucune requête vers un tiers au chargement,
    d'aucune des neuf pages."""
    from pathlib import Path

    racine = Path(__file__).resolve().parents[1]
    routeur = (racine / "moteur" / "js" / "routeur.js").read_text(encoding="utf-8")
    coquille = (racine / "moteur" / "page.html").read_text(encoding="utf-8")
    # Le texte des pages vient du dépôt, au premier calcul (action 174, étape 5).
    assert 'import("./pages.js")' in routeur
    pages_html = {route: (racine / g.dossierDe(route) / "index.html").read_text(encoding="utf-8")
                  for route in g.PAGES}
    for route, texte in pages_html.items():
        niveau = "" if route == "/" else "../"
        assert f'href="{niveau}moteur/style.css"' in texte, route
        assert f'src="{niveau}moteur/js/routeur.js"' in texte, route
        assert "cdn.jsdelivr.net" not in texte, route

    #: Les deux polices de l'affiche sont servies par le dépôt — les charger
    #: chez Google aurait emporté l'adresse IP du lecteur chez un tiers à
    #: chaque visite, et fait mentir la phrase « rien n'est envoyé ».
    feuille = FEUILLE_DE_STYLE
    assert "fonts.googleapis.com" not in feuille
    assert "fonts.gstatic.com" not in feuille
    polices = Path(__file__).resolve().parents[1] / "moteur" / "polices"
    for fichier in re.findall(r"url\((polices/[^)]+)\)", feuille):
        assert (polices.parent / fichier).is_file(), f"police absente : {fichier}"
    #: Public Sans en deux jeux, latin et latin-ext ; Jost, la police des
    #: titres du parti, en un seul (8 novembre 2026) ; Atkinson Hyperlegible,
    #: la police très lisible du panneau « Affichage », en deux graisses et
    #: une italique (action 189, étape 7). Les autres sont leurs replis, le
    #: temps qu'elles arrivent : des polices du système, qui ne chargent rien.
    declarees = re.findall(r"@font-face\s*\{[^}]*\}", feuille)
    servies = [police for police in declarees if "url(polices/" in police]
    assert len(servies) == 6
    assert all(re.search(r"src:\s*local\(", police) and "url(" not in police
               for police in declarees if police not in servies)

    #: Seules adresses tolérées dans le routeur et la coquille des pages, et
    #: aucune n'est chargée avec la page : le dépôt lui-même (liens que le
    #: lecteur suit s'il le veut), l'espace de noms SVG, qui n'est jamais
    #: requêté, et l'intention de publication de X, que le bouton « Publier sur
    #: X » ouvre dans un onglet — c'est une navigation demandée par le lecteur,
    #: pas une requête faite dans son dos.
    autorisees = ("https://github.com/g-pliberal/", "http://www.w3.org/2000/svg",
                  "https://x.com/intent/post")
    for nom, texte in (("routeur.js", routeur), ("page.html", coquille)):
        for hote in ("http://", "https://"):
            for morceau in texte.split(hote)[1:]:
                adresse = hote + morceau.split('"')[0]
                assert adresse.startswith(autorisees), (
                    f"adresse extérieure dans {nom} : {adresse}"
                )

    #: Les pages, elles, citent leurs sources : des liens que le lecteur suit
    #: s'il le veut. Aucune balise n'y charge rien d'ailleurs que du dépôt ; la
    #: seule adresse extérieure d'un ``<link>`` est l'adresse canonique, que les
    #: moteurs de recherche lisent et que le navigateur ne requête pas.
    chargeurs = re.compile(r"<(?:link|script|img|iframe|source|video|audio|object|embed)\b"
                           r"[^>]*?\b(?:href|src|data)=\"(https?://[^\"]+)\"")
    for route, texte in pages_html.items():
        sans_canonique = re.sub(r'<link rel="canonical"[^>]*>', "", texte)
        assert chargeurs.findall(sans_canonique) == [], f"{route} charge un service extérieur"
        assert "@import" not in sans_canonique and "url(http" not in sans_canonique, route


def test_le_site_attend_la_version_du_paquet():
    """Le paquet porte sa version, et le site attend la même.

    Le routeur redemande au serveur, sans cache, tout paquet qui n'a pas la
    version que son code lit (``VERSION_PAQUET``, ``moteur/js/contexte.js``) :
    un navigateur qui garde un paquet d'avant ne le donne plus à des pages qui
    ne le comprennent pas (11 octobre 2026). Les deux nombres ne doivent donc
    jamais se quitter.
    """
    from pathlib import Path

    paquet = json.loads((Path(__file__).resolve().parents[1] / "moteur" / "donnees.json")
                        .read_text(encoding="utf-8"))
    assert paquet["version"] == _construction().VERSION
    assert module("contexte").VERSION_PAQUET == paquet["version"]
    page = page_et_routeur()
    assert "paquet.version !== VERSION_PAQUET" in page
    assert re.search(r'fetch\(PAQUET, \{ cache: "reload" \}\)', page)


def test_le_pied_est_pose_hors_du_contenu_remplace():
    """Un ``<footer>`` dans ``<main>`` n'est pas un repère « contentinfo ».

    Il disparaît alors de la navigation par repères des lecteurs d'écran. Le
    pied est donc écrit dans chaque page toute faite, après ``<main>`` et
    jamais dedans (action 174) ; le routeur ne le pose plus, et le rendu d'une
    page ne réinjecte que le corps : le pied est statique, le reconstruire à
    chaque calcul ne servait rien non plus.
    """
    from pathlib import Path

    racine = Path(__file__).resolve().parents[1]
    routeur = (racine / "moteur" / "js" / "routeur.js").read_text(encoding="utf-8")
    assert "contenu.innerHTML = corps;" in routeur, (
        "le rendu d'une page ne doit réinjecter que le corps"
    )
    assert "gabarit.pied()" not in routeur, "le routeur ne pose plus le pied : la page l'a"
    for route in g.PAGES:
        texte = (racine / g.dossierDe(route) / "index.html").read_text(encoding="utf-8")
        assert texte.count("<footer>") == 1, route
        assert texte.index("</main>") < texte.index("<footer>"), (
            f"{route} : le pied doit suivre <main>, non s'y trouver"
        )


def test_le_resultat_est_annonce_aux_lecteurs_d_ecran():
    """Le contenu de ``<main>`` est remplacé en bloc : rien ne le signale.

    Sans région annoncée, valider le formulaire ne produit aucun retour audible
    — alors que c'est l'interaction centrale du site.
    """
    import re
    from pathlib import Path

    page = page_et_routeur()

    region = re.search(r'<p id="annonce"[^>]*>', page)
    assert region, "la région d'annonce a disparu de la page"
    assert 'aria-live="polite"' in region.group(0), "la région doit être annoncée poliment"
    assert 'role="status"' in region.group(0)
    assert "hors-ecran" in region.group(0), "la région ne doit pas s'afficher"

    # Les trois issues d'un rendu doivent s'entendre : résultat, refus, échec.
    assert page.count("annoncer(") >= 3, (
        "le résultat, le refus de saisie et l'échec de calcul doivent tous être annoncés"
    )


def test_le_moteur_javascript_est_versionne():
    """Le site n'a aucune étape de construction : tout ce qu'il charge est là."""
    from pathlib import Path

    moteur = Path(__file__).resolve().parents[1] / "moteur"
    assert (moteur / "donnees.json").exists()
    assert (moteur / "style.css").exists()

    modules = {chemin.name for chemin in (moteur / "js").iterdir()}
    attendus = {
        "format.js", "serie.js", "config.js", "macro.js", "mortalite.js",
        "regimes.js", "indexation.js", "conversion.js", "fusion.js",
        "age-reference.js", "carriere.js", "compte.js", "scenario-actuel.js",
        "scenario-notionnel.js", "simulateur.js", "gabarit.js",
        "pages.js", "saisie.js", "contexte.js", "restitution.js",
    }
    assert attendus <= modules, f"manquant : {attendus - modules}"

    #: Le portage ne tire aucune bibliothèque : il ne doit rien importer
    #: d'autre que lui-même — un module de moteur/js/droit/ remonte d'un cran,
    #: sans sortir du dossier.
    dossier = (moteur / "js").resolve()
    for chemin in dossier.rglob("*.js"):
        for ligne in chemin.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("import ") and " from " in ligne:
                origine = ligne.rsplit(" from ", 1)[1].strip(' ;"')
                cible = (chemin.parent / origine).resolve()
                assert origine.startswith(("./", "../")) and dossier in cible.parents, (
                    f"{chemin.name} importe depuis l'extérieur : {origine}"
                )

# -- palette des scénarios ----------------------------------------------------

#: Bornes du contrôle de palette catégorielle, en OKLCh / OKLab. Elles viennent
#: du validateur de la compétence « dataviz », qui les applique en dehors de ce
#: dépôt ; on en reprend ici les trois qui se calculent sans simuler une vision
#: daltonienne. La quatrième — séparation sous deutéranopie et protanopie — a
#: été vérifiée à l'extérieur au moment où la palette a été posée, et c'est elle
#: qui a fait rejeter la précédente : sa pire paire voisine tombait à ΔE 4,3.
#: La bande est celle du fond clair de la charte du parti (8 novembre 2026) :
#: des teintes moyennes à sombres, qui se voient sur le blanc. Elle était de
#: 0,70 à 0,87 sur le vert profond de l'affiche.
BANDE_LUMINOSITE = (0.40, 0.65)
CHROMA_MINIMAL = 0.10
ECART_MINIMAL_VISION_NORMALE = 15.0

SCENARIOS_COLORES = ("actuel", "retroactif", "retroactif-employeur", "liberal")


def _oklab(hexa: str) -> tuple[float, float, float]:
    """sRGB hexadécimal vers OKLab. Formules de Björn Ottosson."""
    canaux = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in canaux
    ]
    l = (0.4122214708 * r + 0.5363325363 * v + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * v + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * v + 0.6299787005 * b) ** (1 / 3)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def _simuler_daltonisme(hexa: str, genre: str) -> str:
    """La couleur telle qu'un œil deutéranope ou protanope la reçoit.

    Matrices de Viénot, Brettel et Mollon (1999), la référence usuelle : on
    passe en espace LMS, on écrase le cône manquant en le reconstruisant depuis
    les deux autres, et on revient en sRGB.
    """
    canaux = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in canaux
    ]
    grand_l = 17.8824 * r + 43.5161 * v + 4.11935 * b
    moyen = 3.45565 * r + 27.1554 * v + 3.86714 * b
    court = 0.0299566 * r + 0.184309 * v + 1.46709 * b
    if genre == "deuteranopie":
        grand_l2, moyen2, court2 = grand_l, 0.494207 * grand_l + 1.24827 * court, court
    else:
        grand_l2, moyen2, court2 = 2.02344 * moyen - 2.52581 * court, moyen, court
    rouge = 0.080944 * grand_l2 - 0.130504 * moyen2 + 0.116721 * court2
    vert = -0.0102485 * grand_l2 + 0.0540194 * moyen2 - 0.113615 * court2
    bleu = -0.000365294 * grand_l2 - 0.00412163 * moyen2 + 0.693513 * court2

    def encoder(canal: float) -> int:
        canal = max(0.0, min(1.0, canal))
        canal = (12.92 * canal if canal <= 0.0031308
                 else 1.055 * canal ** (1 / 2.4) - 0.055)
        return round(max(0.0, min(1.0, canal)) * 255)

    return "#%02x%02x%02x" % (encoder(rouge), encoder(vert), encoder(bleu))


def _palette() -> list[str]:
    """Les six couleurs de scénario lues dans la feuille de style."""
    return [_couleur(nom) for nom in SCENARIOS_COLORES]


def test_la_palette_des_scenarios_reste_lisible():
    """Six courbes qui se croisent ne peuvent pas être séparées par la couleur
    seule si cette couleur est trop pâle ou trop proche de sa voisine.

    La palette précédente échouait aux trois contrôles : quatre de ses cinq
    couleurs passaient sous le plancher de chroma — elles lisaient gris —, et sa
    pire paire voisine tombait à ΔE 11,8 en vision normale, sous le plancher de
    15. Ce test ne rejoue pas la simulation daltonienne, mais il arrête la
    dérive qui l'avait provoquée.
    """
    couleurs = _palette()
    assert len(set(couleurs)) == 4, "deux systèmes partagent une couleur"
    bas, haut = BANDE_LUMINOSITE
    for couleur in couleurs:
        clarte, a, b = _oklab(couleur)
        assert bas <= clarte <= haut, (
            f"{couleur} : clarté {clarte:.3f} hors de la bande {bas}–{haut}"
        )
        assert (a * a + b * b) ** 0.5 >= CHROMA_MINIMAL, (
            f"{couleur} : chroma trop faible, la couleur lit gris"
        )
    for premiere, seconde in itertools.combinations(couleurs, 2):
        x, y = _oklab(premiere), _oklab(seconde)
        ecart = 100 * sum((u - v) ** 2 for u, v in zip(x, y)) ** 0.5
        assert ecart >= ECART_MINIMAL_VISION_NORMALE, (
            f"{premiere} et {seconde} : ΔE {ecart:.1f}, sous le plancher de "
            f"{ECART_MINIMAL_VISION_NORMALE:.0f} en vision normale"
        )
    # ET SOUS DALTONISME. C'est le contrôle que la palette à six couleurs ne
    # pouvait pas passer — le meilleur arrangement possible y descendait à
    # ΔE 8,6, et aucun choix de teintes n'y changeait rien : six catégories ne
    # se distinguent pas toutes pour un œil qui confond le rouge et le vert. À
    # quatre, la contrainte se relâche, et il est tenu. Il est donc vérifié ici
    # plutôt que sous-traité à une relecture extérieure.
    for genre in ("deuteranopie", "protanopie"):
        vues = [_simuler_daltonisme(couleur, genre) for couleur in couleurs]
        for premiere, seconde in itertools.combinations(vues, 2):
            x, y = _oklab(premiere), _oklab(seconde)
            ecart = 100 * sum((u - v) ** 2 for u, v in zip(x, y)) ** 0.5
            assert ecart >= ECART_MINIMAL_VISION_NORMALE, (
                f"{genre} : {premiere} et {seconde} se confondent (ΔE "
                f"{ecart:.1f})"
            )
    # La couleur n'est pas seule pour autant : le tracé porte aussi son motif
    # de tirets, qui ne se perd jamais, et la légende le reprend.
    pleine = g.Serie("Pleine", (1.0, 2.0, 3.0), "var(--actuel)")
    tiretee = g.Serie("Tiretée", (1.0, 2.0, 3.0), "var(--liberal)", tirets=True)
    trace = g.graphique("t", (2000, 2001, 2002), (pleine, tiretee))
    assert trace.count("stroke-dasharray") >= 1, (
        "une série en tirets doit se distinguer autrement que par sa couleur"
    )


# -- accessibilité -------------------------------------------------------------
#
# Le site ne déclare plus son accessibilité — le site d'accueil porte cette
# déclaration —, mais il continue de la mesurer. Une promesse écrite se périme
# au premier changement de gabarit ; ces contrôles-là ne se périment pas.

#: Plancher de contraste des textes courants, et des textes agrandis ou des
#: contours de composants — WCAG 2.1, critères 1.4.3 et 1.4.11.
CONTRASTE_TEXTE = 4.5
CONTRASTE_COMPOSANT = 3.0


def _couleur(nom: str) -> str:
    """Une variable de la feuille de style, telle que l'écran la rend.

    La première définition est celle de ``:root``, le fond clair de la page,
    où s'écrit presque tout ; les zones pétrole — le bandeau, l'affiche, les
    cartes à publier — redéfinissent les mêmes variables, et l'écran les
    mesure (``test_ecrans.py``). Seule la première compte donc ici. Les
    suivantes sont celles du bloc ``@media print``, qui reteinte toute la
    palette en noir sur blanc pour ne pas coûter une cartouche par page, et
    qu'aucun écran ne voit.
    """
    ecran = FEUILLE_DE_STYLE.split("@media print")[0]
    trouvees = re.findall(rf"--{nom}:\s*(#[0-9a-f]{{6}})\s*;", ecran)
    assert trouvees, f"couleur « --{nom} » absente de la feuille de style"
    return trouvees[0]


def _luminance(hexa: str) -> float:
    """Luminance relative, au sens de WCAG 2.1."""
    canaux = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in canaux
    ]
    return 0.2126 * r + 0.7152 * v + 0.0722 * b


def _contraste(premiere: str, seconde: str) -> float:
    claire, sombre = sorted((_luminance(premiere), _luminance(seconde)),
                            reverse=True)
    return (claire + 0.05) / (sombre + 0.05)


def test_les_textes_tiennent_le_plancher_de_contraste():
    """Tout ce qui s'écrit, sur chacun des trois fonds de la page.

    ``--texte-doux`` porte les aides de saisie, les gloses, les graduations des
    graphiques et le pied de page : c'est la couleur la plus employée du site
    après le texte courant, et la première à céder quand la palette bouge. Elle
    a déjà cédé une fois — l'aide sous chaque libellé de champ était peinte à
    80 % d'opacité, ce qui la ramenait à 4,23:1 sur le fond clair.
    """
    for fond in ("fond", "fond-carte", "fond-appui"):
        for texte in ("texte", "texte-doux", "accent", "alerte"):
            mesure = _contraste(_couleur(texte), _couleur(fond))
            assert mesure >= CONTRASTE_TEXTE, (
                f"--{texte} sur --{fond} tombe à {mesure:.2f}:1, "
                f"sous le plancher de {CONTRASTE_TEXTE}:1"
            )


def test_le_contour_des_champs_se_distingue_du_fond():
    """Un champ de saisie se reconnaît à son contour : encore faut-il le voir.

    WCAG 1.4.11 demande 3:1 entre un composant d'interface et ce qui l'entoure.
    Le filet décoratif ``--trait`` plafonne à 1,4:1 — c'est voulu, il ne porte
    aucune information —, et les champs ont donc leur propre couleur de bord.
    """
    for fond in ("fond", "fond-carte"):
        mesure = _contraste(_couleur("trait-champ"), _couleur(fond))
        assert mesure >= CONTRASTE_COMPOSANT, (
            f"le contour des champs tombe à {mesure:.2f}:1 sur "
            f"--{fond}, sous le plancher de {CONTRASTE_COMPOSANT}:1"
        )


def test_la_feuille_de_style_respecte_le_reglage_mouvement_reduit():
    """La jauge d'attente glisse sans fin ; une animation sans fin rend malade.

    Le système le signale, et la feuille l'écoute — WCAG 2.2.2 et 2.3.3.
    """
    bloc = FEUILLE_DE_STYLE.split("@media (prefers-reduced-motion: reduce)")
    assert len(bloc) == 2, "la feuille ne tient pas compte du mouvement réduit"
    assert "animation-iteration-count: 1 !important" in bloc[1], (
        "une animation qui boucle doit cesser de boucler"
    )


@pytest.mark.parametrize("chemin", list(TITRES))
def test_chaque_tableau_porte_un_titre_et_des_en_tetes_de_ligne(chemin):
    """Un tableau sans titre s'annonce « tableau, 7 colonnes, 12 lignes ».

    Et sans en-tête de ligne, une cellule lue au hasard n'est rattachée à rien :
    la synthèse vocale énonce « moins 31 % » sans dire de quel cas type ni de
    quelle génération. RGAA 4.1, critères 5.4 et 5.7.
    """
    corps = rendre(chemin, {})[1]
    tableaux = re.findall(r"<table[^>]*>(.*?)</table>", corps, re.S)
    for rang, tableau_html in enumerate(tableaux, start=1):
        assert tableau_html.startswith("<caption>"), (
            f"{chemin} : le tableau n° {rang} n'a pas de titre"
        )
        lignes = re.findall(r"<tr[^>]*>(.*?)</tr>", tableau_html, re.S)
        for ligne in lignes[1:]:
            assert ligne.startswith("<th ") and 'scope="row"' in ligne, (
                f"{chemin} : une ligne du tableau n° {rang} n'a pas d'en-tête"
            )


@pytest.mark.parametrize("chemin", list(TITRES))
def test_toute_zone_defilante_est_atteignable_au_clavier(chemin):
    """Une boîte qui défile sans être focusable est hors d'atteinte au clavier.

    Les moteurs ne s'accordent pas sur ce point — Firefox rend focusables les
    boîtes défilantes, les autres non —, et un tableau plus large que l'écran
    devient alors impossible à parcourir sans souris. WCAG 2.1.1.
    """
    corps = rendre(chemin, {})[1]
    for ouverture in re.findall(r'<div class="defilant"[^>]*>', corps):
        assert 'tabindex="0"' in ouverture, (
            f"{chemin} : zone défilante inatteignable au clavier — {ouverture}"
        )


@pytest.mark.parametrize("chemin", [*TITRES, "résultats"])
def test_aucun_titre_ne_saute_un_niveau(page, chemin):
    """Une synthèse vocale parcourt une page par ses titres : un ``<h3>`` posé
    sous le ``<h1>``, sans ``<h2>`` entre eux, lui fait croire qu'une partie
    manque. WCAG 1.3.1, et la règle ``heading-order`` d'axe, que joue
    Lighthouse (action 174). Lui ne lit que ce que la page montre à
    l'ouverture, hors des sections repliées et des onglets cachés ; une
    synthèse vocale lit aussi ce qu'on déplie : sous « Pour aller plus loin »,
    les intertitres d'une section repliée sont des ``<h3>``."""
    rendu = page("/simuler", **SIMULATION_TEMOIN) if chemin == "résultats" else page(chemin)
    for vue, corps in (("à l'ouverture", _hors_depliants(rendu)), ("dépliée", rendu)):
        titres = [(int(niveau), html.unescape(re.sub(r"<[^>]+>", "", texte)).strip()[:50])
                  for niveau, texte in re.findall(r"<h([1-6])\b[^>]*>(.*?)</h\1>", corps, re.S)]
        sauts = [f"h{avant} « {titre_avant} » → h{apres} « {titre} »"
                 for (avant, titre_avant), (apres, titre) in zip(titres, titres[1:])
                 if apres > avant + 1]
        assert not sauts, f"{chemin}, {vue} : {sauts}"


#: Les éléments HTML sans balise fermante, que les lecteurs ci-dessous
#: n'empilent pas.
ELEMENTS_VIDES = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
                  "meta", "source", "track", "wbr"}


class _IntertitresDesDepliants(HTMLParser):
    """Le niveau du premier intertitre de chaque section repliée, et celui du
    titre sous lequel elle se pose. Ce que contient une section ne vaut que
    pour elle : la section suivante se pose sous le même titre."""

    def __init__(self):
        super().__init__()
        self.pile: list[str] = []
        self.niveau = 1
        #: Par section ouverte : le niveau sous lequel elle se pose, sa
        #: profondeur dans la pile, et si son premier intertitre reste à lire.
        self.sections: list[list] = []
        self.fautes: list[tuple[int, int]] = []

    def handle_starttag(self, balise, attributs):
        classes = (dict(attributs).get("class") or "").split()
        if balise == "details" and "section" in classes:
            self.sections.append([self.niveau, len(self.pile) + 1, True])
        if re.fullmatch(r"h[1-6]", balise):
            niveau = int(balise[1])
            section = self.sections[-1] if self.sections else None
            # Un intertitre est un enfant de `.dedans`, enfant de la section.
            if (section and section[2] and len(self.pile) == section[1] + 1
                    and self.pile[-1] == "div"):
                section[2] = False
                if niveau != section[0] + 1:
                    self.fautes.append((section[0], niveau))
            self.niveau = niveau
        if balise not in ELEMENTS_VIDES:
            self.pile.append(balise)

    def handle_endtag(self, balise):
        while self.pile:
            ouverte = self.pile.pop()
            if ouverte == "details" and self.sections and self.sections[-1][1] == len(self.pile) + 1:
                self.niveau = self.sections.pop()[0]
            if ouverte == balise:
                break


@pytest.mark.parametrize("chemin", [*TITRES, "résultats"])
def test_une_section_repliee_s_ouvre_sur_le_niveau_sous_son_titre(page, chemin):
    """Une section repliée se range sous le titre qui la précède : son premier
    intertitre est d'un niveau plus bas, un ``<h3>`` sous un ``<h2>`` — que la
    section voisine en porte ou non (action 174). Sans quoi ses ``<h4>``, posés
    après les ``<h3>`` d'une voisine, passent pour leurs enfants."""
    rendu = page("/simuler", **SIMULATION_TEMOIN) if chemin == "résultats" else page(chemin)
    lecteur = _IntertitresDesDepliants()
    lecteur.feed(rendu)
    lecteur.close()
    fautes = sorted({f"h{titre} puis h{intertitre}" for titre, intertitre in lecteur.fautes})
    assert not fautes, f"{chemin} : {fautes}"


class _FiguresLegendees(HTMLParser):
    """Les figures d'une page qui portent un rôle ET une légende en
    ``<figcaption>`` enfant : la pile des éléments ouverts dit qui est le
    parent de chaque légende."""

    def __init__(self):
        super().__init__()
        self.pile: list[list] = []
        self.fautes: list[str] = []

    def handle_starttag(self, balise, attributs):
        if balise == "figcaption" and self.pile and self.pile[-1][0] == "figure":
            self.pile[-1][2] = True
        if balise not in ELEMENTS_VIDES:
            attributs = dict(attributs)
            libelle = f'{attributs.get("class", "")} « {attributs.get("aria-label", "")[:40]} »'
            self.pile.append([balise, attributs.get("role"), False, libelle])

    def handle_endtag(self, balise):
        while self.pile:
            ouverte, role, legendee, libelle = self.pile.pop()
            if ouverte == "figure" and role and legendee:
                self.fautes.append(f'figure {libelle} : role="{role}"')
            if ouverte == balise:
                break


@pytest.mark.parametrize("chemin", [*TITRES, "résultats"])
def test_une_figure_legendee_ne_porte_pas_de_role(page, chemin):
    """Une ``<figure>`` dont un enfant est un ``<figcaption>`` n'accepte aucun
    rôle hors ``doc-example`` (ARIA in HTML ; règle ``aria-allowed-role``
    d'axe). Lighthouse la compte dans l'arbre d'accessibilité que lisent les
    agents (action 174) : un ``role="group"`` sur un graphique légendé y fait
    échouer la page. Son rôle implicite, ``figure``, nommé par son
    ``aria-label``, ne l'annonce pas pour autant comme une image. Toute la
    page, sections repliées comprises : dépliées, elles comptent aussi."""
    rendu = page("/simuler", **SIMULATION_TEMOIN) if chemin == "résultats" else page(chemin)
    lecteur = _FiguresLegendees()
    lecteur.feed(rendu)
    lecteur.close()
    assert not lecteur.fautes, f"{chemin} : {sorted(set(lecteur.fautes))}"


@pytest.mark.parametrize("chemin", list(TITRES))
def test_aucune_information_ne_vit_dans_une_infobulle(chemin):
    """``title`` ne s'ouvre ni au clavier, ni au doigt, ni sous synthèse vocale.

    Les gloses des douze cas types et des huit systèmes y ont vécu : elles sont
    désormais en clair, sous le tableau qu'elles expliquent.
    """
    corps = rendre(chemin, {})[1]
    assert ' title="' not in corps, (
        f"{chemin} : une information n'est accessible qu'au survol de la souris"
    )


def test_chaque_champ_du_formulaire_porte_une_etiquette(page):
    """Un champ sans étiquette est un champ dont personne ne sait ce qu'il veut.

    Le contrôle vaut aussi pour les listes déroulantes, et ignore les champs
    cachés, qui ne sont pas saisis.
    """
    texte = page("/simuler")
    etiquetes = set(re.findall(r'<label for="([^"]+)"', texte))
    for balise in re.findall(r"<(?:input|select)\b[^>]*>", texte):
        if 'type="hidden"' in balise:
            continue
        identifiant = re.search(r'id="([^"]+)"', balise)
        assert identifiant, f"champ sans identifiant : {balise}"
        assert identifiant.group(1) in etiquetes, (
            f"champ sans étiquette : {identifiant.group(1)}"
        )


def test_les_metiers_forment_des_groupes_de_champs_nommes(page):
    """« Revenu brut mensuel » est le même libellé dans chaque bloc de métier.

    Seul le rang les distingue : il doit donc être la LÉGENDE d'un groupe, qui
    est énoncée avec chacun des champs qu'elle couvre, et non un intertitre, qui
    ne se voit qu'à l'œil. WCAG 3.3.2.
    """
    texte = page("/simuler", naissance=1975, metier2_debut=40,
                 metier2_statut="artisan")
    groupes = re.findall(r'<fieldset class="metier[^"]*">(.{0,80})', texte, re.S)
    assert len(groupes) >= 2, "les métiers ne forment plus des groupes de champs"
    for debut in groupes:
        assert debut.startswith('<legend class="rang">'), (
            f"un groupe de métier n'a pas de légende : {debut!r}"
        )
    # La ligne encore vide, elle, est un dépliant : c'est son résumé qui la
    # nomme, et la nommer deux fois ferait lire deux titres pour une période
    # qui n'existe pas.
    vide = re.search(r'<details class="metier facultatif">(.*?)</summary>',
                     texte, re.S)
    assert vide and "<span>Ajouter une période" in vide.group(1), (
        "la ligne à remplir n'annonce plus ce qu'elle ajoute"
    )


#: Ce qu'on LIT à l'ouverture d'une page : bulles fermées, dépliants fermés,
#: menus repliés. C'est la mesure qui compte pour le texte d'un formulaire —
#: tout le reste attend qu'on le demande.
def _mots_visibles(corps: str) -> int:
    texte = re.sub(r'<span class="bulle"[^>]*popover>.*?</span>', " ", corps, flags=re.S)
    # Un bouton caché ne se lit pas davantage : « Réinitialiser » ne paraît,
    # devant l'exemple, qu'à la première frappe, et c'est alors un contrôle.
    texte = re.sub(r"<button\b[^>]*\bhidden>.*?</button>", " ", texte, flags=re.S)
    texte = re.sub(r"<option\b.*?</option>", " ", texte, flags=re.S)
    texte = _sans_blocs(texte, "div",
                        rf'<div class="panneau"[^>]*\bhidden>|{LIGNE_D_UN_AUTRE_METIER}')

    def replie(trouve: re.Match) -> str:
        bloc = trouve.group(0)
        if re.match(r"<details[^>]*\bopen", bloc):
            return bloc.replace("<details", "<div", 1)
        resume = re.search(r"<summary>.*?</summary>", bloc, re.S)
        return resume.group(0) if resume else " "

    # Du dedans vers le dehors : un dépliant peut en tenir un autre (les
    # anciens régimes d'une ligne, dans le détail du calcul).
    restants = 1
    while restants:
        texte, restants = re.subn(r"<details\b(?:(?!<details\b).)*?</details>", replie,
                                  texte, flags=re.S)
    return len(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", texte)).split())


def test_le_simulateur_tient_en_peu_de_mots():
    """Le formulaire s'ouvrait sur quatre-vingt-dix mots avant le premier champ.

    Ce qui est nécessaire pour remplir un champ ou lire un chiffre reste écrit ;
    tout ce qui explique, nuance ou justifie s'ouvre sous un point
    d'interrogation. Ce test tient la porte fermée : la prose revient toujours,
    une phrase à la fois.
    """
    # LA BARRE A BOUGÉ DEUX FOIS LE MÊME JOUR, le 22 septembre 2026, et elle
    # redescend. Elle était montée de trois mots pour une bascule « Je saisis :
    # mon revenu / ma pension » — un CONTRÔLE, que ce compte ne sait pas
    # distinguer d'une phrase. Cette bascule a été remplacée le jour même par
    # la question qui la rendait inutile — « Vous êtes : en activité / à la
    # retraite » —, qui coûte autant mais répond à sa place, et la date de
    # départ n'a plus à dire « effectif, ou souhaité » quand on vient de
    # l'apprendre. La barre descend donc SOUS ce qu'elle valait avant les deux
    # changements. C'est le seul sens dans lequel on la déplace sans se
    # justifier ; la monter demande, chaque fois, qu'un contrôle l'exige.
    # Le 28 septembre 2026, elle monte de trois mots pour un contrôle : le
    # dépliant « Conjoint et réversion », qui ouvre les champs du conjoint (le
    # domaine de la réversion), et dont les champs restent repliés.
    # Le 30 septembre 2026, elle monte de quatre mots pour un contrôle : le
    # dépliant « Retraite progressive et cumul emploi-retraite » (le domaine
    # des départs multiples), dont les champs restent repliés eux aussi. Le
    # même jour, deux de plus : le titre dit aussi « dates des pensions », les
    # champs où l'assuré date chaque pension, repliés avec les autres.
    # Le 1er octobre 2026, elle monte de trois mots pour un contrôle : le
    # dépliant « Invalidité et inaptitude » (le domaine de l'invalidité et de
    # l'inaptitude), dont les champs restent repliés. Le même jour, de quatre :
    # le dépliant « Carrière hors de France » (le domaine des carrières hors de
    # France), replié lui aussi.
    # Le 4 octobre 2026, elle monte de deux mots pour un contrôle : la
    # bascule des montants dit « net avant impôt », le mot d'Info-retraite.
    # Le 8 octobre 2026, de deux encore : le dépliant de l'invalidité dit
    # aussi « taux plein », les champs de l'ancien déporté, de l'ancien
    # combattant et du travail manuel (L. 351-8, 3° à 5°), repliés avec eux.
    # Le 16 octobre 2026, de quatre pour un contrôle : le dépliant
    # « Apprentissage et périodes assimilées » (le sixième domaine), replié.
    # Le 20 octobre 2026, de cinq pour un contrôle : le dépôt du relevé sort
    # de son dépliant et ouvre le formulaire, premier mode de remplissage à la
    # demande du propriétaire — son libellé, d'où le relevé se télécharge, et
    # la saisie à la main, repliée ; son explication passe sous un point
    # d'interrogation.
    vierge = rendre("/simuler", {})[1]
    assert _mots_visibles(vierge) <= 191, "le formulaire reprend de la prose"

    # Les résultats, de 1 700 à 1 300 le 23 octobre 2026 (action 173, étape
    # 4) : ils en montraient 1 365, et 1 286 une fois leurs redites ôtées.
    resultats = rendre("/simuler", {
        "naissance": "1962-03-15", "debut": "1984-09", "liquidation": "2026-07",
        "unite_revenu": "euros_mois", "salaire": "2600",
    })[1]
    assert _mots_visibles(resultats) <= 1300, "les résultats reprennent de la prose"


def test_le_sexe_ne_change_rien_par_defaut(saisies):
    """C'est ce qui justifie sa place dans les options de modélisation.

    Il ne compte que de deux façons — table de conversion par sexe, majoration
    de durée d'assurance réservée à la mère —, et les deux réglages qui les
    commandent sont eux-mêmes dans les options.
    """
    base = {"naissance": "1962-03-15", "debut": "1984-09",
            "liquidation": "2026-07", "unite_revenu": "euros_mois",
            "salaire": "2600"}

    def resultat(**champs) -> str:
        import json
        dictionnaire = saisies.simuler({**base, **champs}).dictionnaire()
        # Le résultat REDIT le sexe saisi : c'est ce qui a servi à calculer,
        # et le comparer reviendrait à comparer la saisie à elle-même.
        dictionnaire["assure"].pop("sexe")
        return json.dumps(dictionnaire, sort_keys=True)

    assert resultat(sexe="H") == resultat(sexe="F")
    assert resultat(sexe="H", table="par_sexe") != resultat(sexe="F", table="par_sexe")
    # La population de la table est un réglage de MODÉLISATION, pas
    # d'identité : sans effet par défaut, et le même pour les deux sexes.
    assert (resultat(sexe="H", population="fonctionnaires_civils_etat")
            == resultat(sexe="F", population="fonctionnaires_civils_etat"))
    assert resultat(population="fonctionnaires_civils_etat") != resultat()
    assert resultat(sexe="H", enfants="2") != resultat(sexe="F", enfants="2")
    # Et le champ n'est plus dans la grille d'identité : il est dans le
    # dépliant des options, avec la table et les enfants.
    corps = rendre("/simuler", {})[1]
    avant_options = corps.split('<details class="options">')[0]
    assert 'id="sexe"' not in avant_options
    assert 'id="sexe"' in corps


def test_les_champs_qui_decrivent_la_personne_sont_reconnaissables(page):
    """WCAG 1.3.5 : un champ qui demande une information sur l'utilisateur doit
    dire laquelle, pour que le navigateur et les aides à la saisie la
    reconnaissent."""
    texte = page("/simuler")
    # « bday » et non « bday-year » : le champ demande la date entière depuis
    # qu'il ouvre un calendrier, et c'est elle que la norme nomme « bday ».
    # Chrome, dont l'autoremplissage ne connaît que les trois jetons séparés,
    # la dit « non standard » dans son onglet « Issues » : l'alerte est admise,
    # pour cette raison, par `test_ecrans.py` (`ALERTES_ADMISES`).
    assert 'id="naissance"' in texte and 'autocomplete="bday"' in texte
    assert 'id="sexe"' in texte and 'autocomplete="sex"' in texte


def test_le_lien_d_evitement_ouvre_chaque_page():
    """Premier élément parcouru au clavier, et seul moyen d'atteindre le contenu
    sans retraverser l'en-tête à chaque page. RGAA 12.7."""
    entete = g.entete("/")
    assert entete.startswith('<a class="evitement" href="#contenu">'), entete[:80]
    assert 'aria-label="Navigation principale"' in entete, (
        "le repère de navigation doit porter un nom"
    )


def test_le_pied_avertit_depuis_toute_page():
    """Le pied est posé une fois, à côté de ``<main>``, et ne dépend donc pas
    de la page affichée : ce qu'il dit, il le dit partout."""
    pied = g.pied()
    assert "aucune valeur officielle" in pied, (
        "le pied doit dire que le simulateur n'engage aucune caisse"
    )
    assert "info-retraite.fr" in pied, "le pied doit renvoyer à la caisse"
    assert "CC BY-SA 4.0" in pied, "le pied doit dire sous quelle licence citer"


def test_le_pied_se_range_en_trois_colonnes():
    """Le pied du site du parti est une bande pétrole rangée en colonnes,
    chacune sous son titre (``.pied__grille``, « Fonction publique : les
    chiffres », 9 novembre 2026). Celui-ci dit toujours les mêmes choses, sous
    trois titres : le site et ce qu'il ne vaut pas, le modèle ouvert et ses
    licences, ce qu'il faut savoir avant de citer un chiffre ; le pont vers le
    site du parti ferme la bande."""
    import re

    pied = g.pied()
    assert re.findall(r"<h2>(.*?)</h2>", pied) == [
        module("edition").EDITION.nom, "Modèle ouvert", "Avant de citer un chiffre"]
    assert pied.count('<div class="colonne">') == 3
    colonnes, bas = pied.split('<p class="retour-site">')
    assert "aucune valeur officielle" in colonnes.split("<h2>")[1]
    assert "CC BY-SA 4.0" in colonnes.split("<h2>")[2]
    assert "lire les limites" in colonnes.split("<h2>")[3]
    assert "Parti libéral français" in bas


def test_le_menu_du_telephone_porte_son_pictogramme():
    """Sur un téléphone, le bouton du menu est celui du site du parti : les
    trois traits, et le mot « Menu » à côté."""
    import re

    bouton = re.search(r'<button type="button" class="menu"[^>]*>(.*?)</button>',
                       g.entete("/"), re.S).group(1)
    assert bouton == g.icone("menu") + "<span>Menu</span>"


def test_le_bandeau_porte_le_bouton_de_l_affichage():
    """À droite de la marque, avant le menu du téléphone, comme sur le site du
    parti : le pictogramme des réglages et le mot « Affichage ». Le bouton dit
    qu'il ouvre un dialogue, et lequel (action 189, étape 7)."""
    import re

    entete = g.entete("/")
    bouton = re.search(r'<button type="button" class="affichage"([^>]*)>(.*?)</button>',
                       entete, re.S)
    assert bouton.group(2) == g.icone("settings") + "<span>Affichage</span>"
    assert 'aria-haspopup="dialog"' in bouton.group(1)
    assert 'aria-controls="affichage"' in bouton.group(1)
    assert entete.index('class="marque"') < bouton.start() < entete.index('class="menu"')
    # Le panneau n'est pas dans l'en-tête, que le routeur récrit à chaque rendu.
    assert "<dialog" not in entete


def test_le_panneau_affichage_tient_en_trois_reglages_sans_theme_sombre():
    """Le propriétaire, le 9 novembre 2026, retient du panneau de son autre
    site la taille du texte, la police très lisible et l'espacement ; le thème
    sombre n'en est pas. Chaque réglage s'ouvre sur sa valeur par défaut, un
    bouton y ramène, et le panneau dit où vont ces choix."""
    import re

    panneau = g.panneauAffichage()
    assert panneau.startswith('<dialog id="affichage"') and panneau.endswith("</dialog>")
    assert re.findall(r"<legend>(.*?)</legend>", panneau) == [
        "Taille du texte", "Police de caractères", "Espacement du texte"]
    choix = re.findall(r'<label><input type="radio" name="(\w+)" value="([\w-]+)"( checked)?>'
                       r"(.*?)</label>", panneau)
    assert [(nom, valeur, texte) for nom, valeur, _, texte in choix] == [
        ("taille", "normal", "Normale"), ("taille", "grand", "Grande"),
        ("taille", "tres-grand", "Très grande"),
        ("police", "standard", "Standard"), ("police", "lisible", "Très lisible"),
        ("interligne", "normal", "Normal"), ("interligne", "large", "Aéré")]
    assert [valeur for _, valeur, coche, _ in choix if coche] == ["normal", "standard", "normal"]
    assert [(r["nom"], [valeur for valeur, _ in r["choix"]]) for r in g.REGLAGES_AFFICHAGE] == [
        ("taille", ["normal", "grand", "tres-grand"]), ("police", ["standard", "lisible"]),
        ("interligne", ["normal", "large"])]
    assert "<button type=\"button\" data-retablir>Rétablir les réglages par défaut</button>" in panneau
    assert "<button type=\"button\" data-fermer>Fermer</button>" in panneau
    assert "Ces choix restent dans votre navigateur" in panneau
    assert "sombre" not in panneau.lower() and "theme" not in panneau.lower()


def test_le_panneau_affichage_se_ferme_au_fond_par_le_navigateur():
    """Un clic sur le fond ferme le panneau : c'est le navigateur qui le fait,
    par ``closedby="any"`` (fiche « light-dismiss a dialog » de Modern Web
    Guidance, 15 novembre 2026). Le script ne le rattrape plus que là où
    l'attribut manque — Safari, au 15 novembre 2026 —, et le dit par le test
    de ``closedBy``."""
    panneau = g.panneauAffichage()
    assert panneau.startswith('<dialog id="affichage" closedby="any" ')
    routeur = page_et_routeur()
    assert '"closedBy" in HTMLDialogElement.prototype' in routeur


def test_les_reglages_d_affichage_ne_quittent_pas_le_navigateur():
    """Le panneau dit que ces choix restent dans le navigateur du lecteur : le
    routeur ne les lit et ne les écrit que dans son stockage local, et ne
    demande au réseau que le paquet de données, un fichier du site."""
    import re

    routeur = (Path(__file__).resolve().parents[1] / "moteur" / "js" / "routeur.js").read_text(
        encoding="utf-8")
    code = re.sub(r"(?m)^\s*//.*$", "", routeur)
    usages = re.findall(r"[^\n]*\bMEMOIRE_AFFICHAGE\b[^\n]*", code)
    assert usages and all("localStorage." in usage for usage in usages), usages
    assert set(re.findall(r"\bfetch\(([^,)]*)", code)) == {"PAQUET"}
    for envoi in ("sendBeacon", "XMLHttpRequest", "WebSocket", "document.cookie"):
        assert envoi not in code, envoi


def test_le_site_ne_porte_aucune_mention_legale():
    """Le simulateur est encarté dans partiliberalfrancais.fr, qui l'édite et
    l'héberge : l'identification de l'éditeur, la politique de données
    personnelles et la déclaration d'accessibilité sont les siennes.

    Deux déclarations concurrentes valent moins qu'une, et celle d'ici se
    périmait sans que rien ne le dise — elle nommait GitHub, Inc. comme
    hébergeur, ce qui n'est vrai que de l'adresse GitHub Pages. Le test
    empêche qu'elle revienne par une page ou un pied de page.
    """
    interdits = ("Mentions légales", "Directeur de la publication",
                 "directeur de la publication", "a-completer",
                 "conformité partielle", "règlement (UE) 2016/679",
                 "défenseurdesdroits", "RGAA")
    pages = [("pied", g.pied())] + [
        (chemin, rendre(chemin, {})[1]) for chemin in TITRES
    ]
    for ou, corps in pages:
        for interdit in interdits:
            assert interdit not in corps, f"{interdit!r} est revenu sur {ou}"


def test_la_page_des_donnees_dit_sous_quelle_licence_reprendre():
    """Ce que l'hôte ne peut pas porter à la place du dépôt : ses licences.

    Une mention légale se délègue à l'éditeur du site d'accueil ; la licence
    du code, celle des infographies et l'obligation de citer le producteur
    d'une série, non — elles portent sur ce fichier-ci.
    """
    _, corps = rendre("/methode", {})
    assert "Apache 2.0" in corps
    assert "CC BY-SA" in corps
    assert "Licence Ouverte" in corps
    assert "cite le producteur, pas ce site" in corps


def test_chaque_page_du_site_est_comparee_au_portage():
    """Une page qui n'a pas de témoin n'est comparée à rien.

    Les deux rendus — Python et JavaScript — ne divergeraient alors qu'à
    l'écran, et personne ne le saurait avant un lecteur.
    """
    import json
    from pathlib import Path

    temoins = json.loads(
        (Path(__file__).resolve().parent / "temoins" / "pages.json")
        .read_text(encoding="utf-8")
    )
    couverts = {page["chemin"] for page in temoins.values()}
    assert set(TITRES) <= couverts, (
        f"pages sans témoin : {set(TITRES) - couverts} — les ajouter à "
        "scripts/construire_temoins.py"
    )


def test_le_focus_ne_retombe_pas_au_debut_du_document_apres_un_rendu():
    """``<main>`` est remplacé en bloc : ce qui avait le focus vient de
    disparaître, et le navigateur le renvoie sur ``<body>``. Au clavier, la
    tabulation suivante repart alors du tout début du document."""
    from pathlib import Path

    page = page_et_routeur()
    assert 'main id="contenu" tabindex="-1"' in page, (
        "<main> doit pouvoir recevoir le focus"
    )
    assert "function reprendre(" in page and "reprendre(contenu, {" in page

    #: Sauf au tout premier rendu : le focus est alors là où le navigateur l'a
    #: laissé, c'est-à-dire au début du document — d'où le lien d'évitement est
    #: le premier élément qu'une tabulation rencontre. Le déplacer dans <main>
    #: dès le chargement rendrait ce lien inatteignable en avant, et la page
    #: perdrait le raccourci même qu'elle offre.
    assert "let premierRendu = true;" in page
    assert "if (premierRendu) {" in page

    #: Le lien d'évitement ne peut pas se contenter de son « #contenu » : ici
    #: l'adresse EST la route, et l'écrire renverrait le simulateur à sa page
    #: d'accueil, perdant la simulation en cours.
    assert 'closest("a.evitement")' in page and "evenement.preventDefault()" in page


# -- la description détaillée des graphiques -----------------------------------


def test_un_graphique_descend_sous_l_axe_quand_une_serie_est_negative():
    """Une réserve se trace sous l'axe, et l'axe monte dans le cadre.

    Tant que rien n'est négatif, le plancher vaut zéro et l'axe des abscisses
    est au bas du cadre : c'est l'échelle de tous les graphiques du site, et
    elle ne doit pas bouger. Une valeur négative abaisse le plancher d'un
    nombre entier de pas, si bien que zéro reste une graduation ; l'axe passe
    alors par zéro, et le repère vertical descend jusqu'au plancher, pas
    jusqu'à l'axe.
    """
    positive = g.Serie("Dette", (0.0, 10.0, 30.0), "var(--actuel)")
    negative = g.Serie("Réserve", (0.0, -20.0, -50.0), "var(--liberal)")

    sans = g.graphique("t", (2025, 2026, 2027), (positive,), repere=2026)
    axe = re.search(r'<line class="axe"[^>]*y1="([\d.]+)"', sans).group(1)
    assert axe == str(g.HAUTEUR_TRACE - g.MARGE_BAS) + ".0"
    assert re.findall(r'<text class="graduation"[^>]*>(-?[\d,]+)</text>', sans)[:6] == [
        "0", "10", "20", "30", "40", "50"]

    avec = g.graphique("t", (2025, 2026, 2027), (positive, negative), repere=2026)
    graduations = re.findall(r'<text class="graduation"[^>]*>(-?[\d,]+)</text>', avec)
    # Amplitude 80 : le pas passe à 20, le plancher tombe à -60 (un multiple
    # du pas sous -50), le sommet à 40 (le premier multiple au-dessus de 30).
    assert graduations[:7] == ["-60", "-40", "-20", "0", "20", "40", "2025"]
    axe = float(re.search(r'<line class="axe"[^>]*y1="([\d.]+)"', avec).group(1))
    assert g.MARGE_HAUT < axe < g.HAUTEUR_TRACE - g.MARGE_BAS
    repere = float(re.search(r'<line class="repere"[^>]*y2="([\d.]+)"', avec).group(1))
    assert repere == g.HAUTEUR_TRACE - g.MARGE_BAS
    # La courbe négative finit plus bas que l'axe, la positive plus haut.
    chemins = re.findall(r'<path class="courbe"[^>]*d="([^"]+)"', avec)
    assert float(chemins[0].split()[-1]) < axe < float(chemins[1].split()[-1])


def test_un_graphique_porte_le_tableau_de_ses_points():
    """Un tracé est une image ; le tableau de ses points en est la description.

    Le tableau est produit par la fonction qui trace, à partir des mêmes séries
    : c'est ce qui garantit qu'il ne peut pas s'en écarter. Le contrôle porte
    donc sur ce que cette fonction restitue — toutes les valeurs, un tiret là où
    la série n'en a pas, et les valeurs PROPRES de chaque série même quand le
    graphique les empile.
    """
    series = (
        g.Serie("Première", (1.0, None, 3.0), "var(--serie-1)"),
        g.Serie("Seconde", (10.0, 20.0, 30.0), "var(--serie-2)"),
    )
    for empile in (False, True):
        html = g.graphique("Un essai", (1990, 1991, 1992), series,
                           unite="Md €", empile=empile)
        detail = html[html.index('<details class="donnees-graphique">'):]
        assert "année par année (3 lignes)" in detail

        lignes = re.findall(r"<tr>(.*?)</tr>", detail, re.S)
        assert len(lignes) == 4, "une ligne d'en-tête et trois années"
        assert "Première (Md €)" in lignes[0] and "Seconde (Md €)" in lignes[0]

        valeurs = [re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", ligne)
                   for ligne in lignes[1:]]
        assert valeurs == [
            ["1990", "1", "10"],
            # La série n'a pas de valeur cette année-là : la courbe s'y
            # interrompt, et le tableau ne l'invente pas davantage.
            ["1991", "—", "20"],
            ["1992", "3", "30"],
        ], valeurs


def test_le_tableau_d_un_graphique_nomme_ce_que_porte_son_axe():
    """La trajectoire d'un retraité se lit en âges, non en années : une colonne
    « Année » pour une suite d'âges serait un contresens, et c'est la seule
    chose que le tracé ne dit pas de lui-même."""
    series = (g.Serie("Cumul", (0.0, 31.0), "var(--actuel)"),)
    html = g.graphique("Un essai", (64, 65), series, nom_abscisse="Âge")
    assert "âge par âge (2 lignes)" in html
    assert '<th class="" scope="col">Âge</th>' in html


def test_la_cascade_suit_la_liste_des_systemes():
    """Aucun système ne peut entrer dans le site sans entrer dans la cascade.

    ``SCENARIOS_MONTRES`` est le seul endroit où les systèmes sont listés, et
    la cascade en déduit ses marches. Reste ce qu'une main doit écrire : le NOM
    de chaque marche. Ce test tient les deux listes face à face, de sorte
    qu'ajouter un système au site fasse tomber le test plutôt que sortir une
    figure à qui il manque une marche — laquelle sommerait encore juste, ce qui
    est le pire des cas : fausse et d'apparence intacte.
    """
    assert pages.SCENARIOS_MONTRES[0] == "actuel", "l'étalon ouvre la chaîne"
    assert set(pages.MARCHES_SYSTEMES) == set(pages.SCENARIOS_MONTRES[1:]), (
        "MARCHES_SYSTEMES et SCENARIOS_MONTRES ont divergé : "
        f"{set(pages.MARCHES_SYSTEMES) ^ set(pages.SCENARIOS_MONTRES[1:])}"
    )
    # Et l'ordre des marches est celui de la liste, non celui du dictionnaire.
    libelles = pages._libelles_cascade(site().contexte, 0.1, 0.4, 0.25)
    rapports = {code: 1.0 for code in pages.SCENARIOS_MONTRES}
    rapports[COMPOSANTE_GARANTIE] = 0.0
    marches = pages._marches_cascade(1000.0, 0.1, rapports, libelles, 0.0, 0.25)
    attendus = ["Fin des nouvelles réversions"] + [
        pages.MARCHES_SYSTEMES[code][0].format(**libelles)
        for code in pages.SCENARIOS_MONTRES[1:]
    ] + ["Garantie vieillesse"]
    assert [marche.libelle for marche in marches] == attendus
    # Cent de réversion, dont le quart est encore servi : la marche n'en ôte
    # que les trois autres quarts, en milliards.
    assert marches[0].valeur == pytest.approx(-0.075)

    # Tant que toutes les pensions ne sont pas au compte, ce que la proposition
    # sert de plus que lui est une marche à part, et non un effet de sa
    # cotisation : le compte à 0,8 du système actuel, elle en ôte un cinquième
    # de 900, que le passage par étapes rend.
    marches = pages._marches_cascade(1000.0, 0.1, rapports, libelles, 0.0, 0.25, 0.8)
    assert [marche.libelle for marche in marches] == attendus[:-1] + [
        "Passage par étapes", "Garantie vieillesse"]
    assert marches[-3].valeur == pytest.approx(-0.18)
    assert marches[-2].valeur == pytest.approx(0.18)


@pytest.mark.parametrize("annee", [2026, 2030, 2050])
def test_la_cascade_met_a_part_ce_que_la_proposition_verse_au_dela_du_compte(annee):
    """En 2026, la proposition verse encore presque tout ce que les pensions en
    cours touchaient, et l'Agirc-Arrco garde ses règles : ce supplément n'est
    pas un effet de la cotisation unique, c'est le passage par étapes
    (décisions 87 et 154 du programme). La page ne le montrait plus, faute de
    lire le rapport sous son nom. Il dure tant qu'une caisse est à part."""
    ligne = site().contexte.cout().solde.annee(annee)
    au_compte = site().contexte.cout().avenir.annee(annee).rapport_au_compte
    pib = pages._pib_de_conversion(site().contexte.comptes(), annee) / 1000
    directe = ligne.depense("actuel") * (1.0 - ligne.part_derives) * pib
    corps = html.unescape(rendre("/cout", {"cascade": str(annee)})[1])
    marches = {ligne_[0]: ligne_[1] for ligne_ in _cellules(_bloc(
        corps, "Les chiffres de cette cascade", "</table>")) if ligne_}
    passage = next(valeur for nom, valeur in marches.items()
                   if nom.startswith("Passage par étapes"))
    attendu = directe * (ligne.rapports["notionnel_liberal"] - au_compte)
    assert attendu > 1.0
    assert float(passage.replace("+", "").replace(",", ".")) == pytest.approx(attendu, abs=0.06)
    glose = next(nom for nom in marches if nom.startswith("Passage par étapes"))
    assert "chaque complémentaire garde ses règles tant qu'elle a des réserves" in glose


@pytest.mark.parametrize("annee", [2026, 2030, 2050])
def test_la_cascade_et_les_schemas_de_la_page_cout_disent_la_meme_depense(contexte, annee):
    """Deux figures d'une même page, une même année, un même total.

    La cascade ôtait toute la réversion quand les schémas en montraient encore
    42 milliards en 2026 : le modèle garde celles qui sont servies à la bascule
    (décision 16 du programme, 7 novembre 2026), et la cascade ne le savait
    pas. Chaque figure avait son test, et aucun ne les comparait : la page a
    porté les deux totaux du 7 novembre au 31 décembre 2026.
    """
    corps = html.unescape(rendre("/cout", {"cascade": str(annee), "flux": str(annee)})[1])
    lignes = [ligne for ligne in _cellules(_bloc(
        corps, "Les chiffres de cette cascade", "</table>")) if ligne]

    compte = pages._compte_flux(site().contexte, annee)
    depenses = compte.ligne.postes_depenses("notionnel_liberal")
    attendue = (depenses["droits_directs"] + depenses["droits_derives"]
                + compte.garantie - compte.reprises) * compte.pib / 1000
    arrivee = next(ligne for ligne in lignes if ligne[0].startswith("La proposition"))
    assert float(arrivee[-1].replace(",", ".")) == pytest.approx(attendue, abs=0.06)
    # Et la réversion qu'elle garde est celle que le schéma de l'année dessine.
    gardee = _milliards_flux(depenses["droits_derives"] * compte.pib)
    usages = [ligne[-1] for ligne in _cellules(corps)
              if ligne[:2] == ["Régime unique", "Pensions de réversion"]]
    assert usages == [gardee]


def test_aucune_etiquette_de_cascade_n_ecrit_un_nombre_en_dur(contexte):
    """Un chiffre d'étiquette se recalcule, ou il ment au premier réglage.

    Le taux de la proposition est un réglage que l'adresse porte, et la part de
    réversion dans la masse versée tombe d'un dixième aujourd'hui à un
    dix-huitième en 2070. Les gabarits d'étiquette ne portent donc aucun
    chiffre : ils portent des accolades, que ``_libelles_cascade`` remplit.
    """
    chiffre = re.compile(r"\d")
    for code, (libelle, glose) in {**pages.MARCHES_SYSTEMES, **pages.MARCHES_HORS_SYSTEMES}.items():
        assert not chiffre.search(libelle), f"{code} : chiffre en dur dans « {libelle} »"
        assert not chiffre.search(glose), f"{code} : chiffre en dur dans sa glose"
    # Et le rendu, lui, en porte : les accolades ont bien été remplies.
    corps = rendre("/cout", {})[1]
    taux = g.pourcentage(contexte.base.taux_cotisation_liberal, decimales=0)
    assert f"Cotisation unique de {taux}" in corps


@pytest.mark.parametrize("chemin", list(TITRES))
def test_aucun_graphique_n_est_livre_sans_ses_chiffres(chemin):
    """Le tableau est émis par ``graphique()`` : il ne peut donc pas manquer.

    Ce test le vérifie sur les pages réellement rendues — c'est lui qui
    échouerait si quelqu'un réécrivait un tracé à la main, hors de la fonction
    qui en produit la description.
    """
    corps = rendre(chemin, {})[1]
    traces = corps.count('<figure class="graphique"')
    tableaux = corps.count('<details class="donnees-graphique">')
    assert traces == tableaux, (
        f"{chemin} : {traces} graphiques pour {tableaux} tableaux de données"
    )


def test_le_graphique_de_la_trajectoire_porte_ses_ages():
    """Sur la page de résultats, le seul graphique qui ne se lit pas en années."""
    corps = rendre("/simuler", {
        "naissance": "1975", "statut": "salarie_prive_non_cadre",
        "debut": "21", "liquidation": "64", "salaire": "3500",
        "unite_revenu": "euros_mois",
    })[1]
    assert "âge par âge" in corps
    assert '<th class="" scope="col">Âge</th>' in corps


def test_le_tableau_des_regles_d_indexation_sort_bien_du_modele(contexte):
    """Les seuls chiffres du site qui soient écrits à la main.

    La page Méthode affiche, pour neuf règles d'indexation, le rendement cumulé
    1941-2025 et la part du pouvoir d'achat conservée. Ces valeurs ne sont pas
    calculées au rendu : elles sont dans le gabarit, en toutes lettres, parce
    qu'elles ne dépendent d'aucune carrière et coûteraient neuf parcours de
    quatre-vingt-cinq ans à chaque affichage de la page.

    Le prix de ce choix est qu'elles peuvent se démentir en silence — ce qui
    était arrivé à l'une d'elles. Ce test les recalcule depuis le modèle.

    La convention des bornes est celle de ``coefficient`` : une somme versée en
    1940 est revalorisée à partir de l'année suivante, donc par les taux de 1941
    à 2025 inclus — ce que l'intitulé de la colonne appelle « appliquée
    1941-2025 ».
    """
    from dataclasses import replace

    from retraite_notionnelle import pont
    from retraite_notionnelle.config import ModeIndexation

    simulateur = contexte.simulateur()

    def cumul(mode: ModeIndexation, lissage: int = 1) -> float:
        """Le rendement cumulé de 1940 à 2025, que le portage seul calcule
        (``pont.indexation``)."""
        parametres = replace(simulateur.parametres, mode_indexation=mode,
                             lissage_indexation=lissage)
        return pont.indexation([("coefficient", 1940, 2025)], parametres)[0]

    prix = cumul(ModeIndexation.PRIX)
    attendues = [
        ("Triple lock inversé, littéral", ModeIndexation.TRIPLE_LOCK_INVERSE, 1),
        ("Moyenne des trois taux", ModeIndexation.MOYENNE_TROIS_TAUX, 1),
        ("Triple lock inversé, tout en nominal",
         ModeIndexation.TRIPLE_LOCK_INVERSE_NOMINAL, 1),
        ("Indexation sur les prix", ModeIndexation.PRIX, 1),
        ("Médiane des trois taux", ModeIndexation.MEDIANE_TROIS_TAUX, 1),
        ("Revalorisation réellement pratiquée",
         ModeIndexation.REVALORISATION_PORTEE_AU_COMPTE, 1),
        ("Masse salariale (règle d'équilibre)", ModeIndexation.MASSE_SALARIALE, 1),
        ("PIB nominal", ModeIndexation.PIB_NOMINAL, 1),
        ("PIB nominal lissé sur 5 ans (Italie)", ModeIndexation.PIB_NOMINAL, 5),
    ]

    corps = rendre("/methode", {})[1]
    debut = corps.index("Règle appliquée 1941-2025")
    tableau_html = corps[debut:corps.index("</table>", debut)]
    # La mise en valeur d'une cellule — la ligne littérale est en gras — n'est
    # pas son contenu : on compare des nombres, pas du balisage.
    def texte(cellule: str) -> str:
        return re.sub(r"<[^>]+>", "", cellule).strip()

    lignes = {
        cellules[0]: cellules[1:]
        for cellules in (
            [texte(cellule)
             for cellule in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", ligne)]
            for ligne in re.findall(r"<tr>(.*?)</tr>", tableau_html, re.S)
        )
        if cellules
    }

    # Le cumul des prix ne se répète plus sur chaque ligne : c'est la ligne
    # « Indexation sur les prix », qui conserve 100 % (action 173, étape 10).
    entete = corps[corps.rindex("<thead>", 0, debut):corps.index("</thead>", debut)]
    assert [texte(cellule) for cellule in re.findall(r"<th[^>]*>(.*?)</th>", entete)] == [
        "Règle appliquée 1941-2025", "Comptes", "Pouvoir d&#x27;achat conservé"]
    for libelle, mode, lissage in attendues:
        assert libelle in lignes, f"ligne « {libelle} » absente du tableau"
        comptes, conserve = lignes[libelle]
        valeur = cumul(mode, lissage)
        assert comptes == "×" + g.nombre(valeur, 1), (
            f"{libelle} : la page affiche {comptes}, le modèle donne "
            f"×{g.nombre(valeur, 1)}"
        )
        attendu = g.pourcentage(valeur / prix, decimales=1)
        assert conserve == attendu, (
            f"{libelle} : la page conserve {conserve}, le modèle donne {attendu}"
        )

    # La prose qui entoure le tableau cite deux de ses chiffres. Le premier est
    # calculé comme lui ; le second est une phrase — « près de cinq fois les
    # prix » —, qui n'est vraie que dans une fourchette. Elle y est.
    reference = cumul(ModeIndexation.REVALORISATION_PORTEE_AU_COMPTE) / prix
    assert 4.5 <= reference < 5.5, (
        f"la page dit « près de cinq fois les prix » pour un rapport de "
        f"{reference:.2f} : la phrase ne tient plus"
    )
    assert f"×{g.nombre(cumul(ModeIndexation.TRIPLE_LOCK_INVERSE), 1)}" in corps


def test_la_correction_des_trois_generations_se_retrouve():
    """Le seul chiffre du site qui reste écrit à la main, et pourquoi.

    La page Méthode dit de combien la ligne de neutralisation — revalorisation
    réellement pratiquée plutôt qu'indexation sur les prix — déplace l'écart du
    scénario 2, pour trois générations. Le calculer à l'affichage demande six
    simulations, soit plus d'une seconde : c'est le seul endroit où la mesure
    coûte trop cher pour être refaite à chaque page.

    Elle est donc écrite, et vérifiée ici. Le texte nomme désormais la carrière
    — un salarié du privé non cadre au salaire moyen, de 20 à 62 ans —, sans
    quoi personne, ce test compris, ne pourrait refaire le calcul.
    """
    from dataclasses import replace

    from facade import Simulateur
    from retraite_notionnelle.config import ModeIndexation, Parametres

    def correction(generation: int) -> float:
        ecarts = {}
        for mode in (ModeIndexation.PRIX,
                     ModeIndexation.REVALORISATION_PORTEE_AU_COMPTE):
            simulateur = Simulateur(replace(Parametres(), mode_indexation=mode))
            carriere = simulateur.carriere_simple(
                annee_naissance=generation, sexe="H",
                affiliation="salarie_prive_non_cadre", age_debut=20,
                age_liquidation=62, niveau_salaire=1.0,
                profil_carriere="ascendant")
            ecarts[mode] = simulateur.simuler(carriere).variation(
                "notionnel_retroactif") * 100
        return (ecarts[ModeIndexation.REVALORISATION_PORTEE_AU_COMPTE]
                - ecarts[ModeIndexation.PRIX])

    corps = rendre("/methode", {})[1]
    assert "un salarié du privé non cadre" in corps, (
        "la page doit dire sur quelle carrière ces points sont mesurés"
    )
    for generation, attendu in ((1920, 5.4), (1945, 0.0), (1958, -0.5)):
        mesure = correction(generation)
        assert round(mesure, 1) == attendu, (
            f"génération {generation} : la page annonce {attendu:+.1f} point(s), "
            f"le modèle en donne {mesure:+.1f}"
        )
        signe = "+" if attendu >= 0 else "-"
        écrit = f"{signe}{abs(attendu):.1f}".replace(".", ",")
        assert écrit in corps, f"« {écrit} » a disparu de la page"


def test_le_README_ne_compte_plus_ses_tests():
    """Le nombre de tests décrit le dépôt lui-même, et il sort de la prose.

    Le README annonçait 321 tests et `docs/limites.md` 390 quand le dépôt en
    comptait 520. Une sonde, `tests()`, les avait ensuite tenus justes ; mais
    le compte change à chaque session, et chaque test ajouté obligeait à
    récrire trois phrases. L'architecture tranche (`docs/architecture.md`,
    § 9.3) : les chiffres qui décrivent le dépôt lui-même — ses lignes, ses
    tests — sortent de la prose, et un script les affiche à la demande,
    `python scripts/tableau_de_bord.py --cout`. Ce test tient la règle là où
    le compte s'écrivait : l'arborescence du README, qu'aucune ancre ne
    pouvait tenir, et les deux phrases qui portaient la sonde.
    """
    import re
    from pathlib import Path

    racine = Path(__file__).resolve().parents[1]
    limites = sorted((racine / "docs" / "limites").glob("*.md"))
    for chemin in ("README.md", "docs/limites.md",
                   *(p.relative_to(racine).as_posix() for p in limites)):
        texte = (racine / chemin).read_text(encoding="utf-8")
        comptes = re.findall(r"\d[\d\s]*\s+tests (?:Python|couvrent)|<!--chiffre:tests\(\)-->", texte)
        assert not comptes, (
            f"{chemin} compte encore ses tests ({comptes}) : ce chiffre ne s'écrit "
            "plus, `python scripts/tableau_de_bord.py --cout` l'affiche")


def test_le_README_montre_la_simulation_que_le_modele_calcule_vraiment():
    """Le bloc d'exemple du README doit être le résultat, pas son souvenir.

    Le §3 du README colle la sortie de ``comparaison.tableau()`` pour une
    fonctionnaire née en 1975. C'est la pièce la plus lue du dépôt, et rien ne
    l'obligeait à suivre le modèle : elle avait dérivé de 1,7 % sur la pension du
    scénario 1 sans que personne ne s'en aperçoive, et l'écart du scénario 4 y
    valait +7,0 % quand le modèle en servait +9,0 %. Ce test la recalcule.
    """
    from pathlib import Path

    from facade import Simulateur
    from retraite_notionnelle import Parametres

    simulateur = Simulateur(Parametres())
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1975, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=22, age_liquidation=64,
        part_primes=0.2, profil_carriere="ascendant",
    ))
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    # Le README ne colle pas tout le tableau : il garde les six scénarios, la
    # ligne hors répartition et le bloc « qui verse la cotisation ». Ce sont
    # exactement les lignes qui portent des chiffres, et donc celles qui dérivent.
    portees = re.compile(r"^(?:\d\. |   hors répartition|  (?:part |total|contribution))")
    verifiees = 0
    for ligne in comparaison.tableau().split("\n"):
        if not portees.match(ligne):
            continue
        verifiees += 1
        # Sans ses espaces de fin : `construire_tableaux_md.py` écrit le bloc
        # ligne par ligne `rstrip()`-ée, et la ligne du pilier, qui n'a pas de
        # colonne d'écart, n'était plus retrouvée pour ses seuls blancs.
        ligne = ligne.rstrip()
        assert ligne in readme, (
            "le bloc d'exemple du README a dérivé : le modèle écrit\n"
            f"  {ligne}\net le README ne le porte pas"
        )
    assert verifiees >= 10, "le tableau n'a plus la forme que le README colle"


def test_le_README_n_ecrit_a_la_main_ni_statuts_ni_regimes():
    """Deux comptes annoncés en quatre endroits, et rien ne les recoupait.

    Le README écrivait « les 22 statuts et les 37 régimes du catalogue », et
    répétait le second deux fois de plus ; `docs/limites.md` l'écrivait deux
    fois encore. Ce sont des chiffres de données, pas de prose : ils bougent
    chaque fois qu'une fiche ou un statut est ajouté. Ce test les recompta
    d'abord, puis rougit la suite le 14 octobre 2026 (« README.md annonce
    74 régimes, le dépôt en compte 76 »). Ils ne s'écrivent plus à la main
    (action 163) : ancrés, `verifier_prose.py` les tient, et GitHub les
    récrit ; un compte ancré ne se lit pas ici, son ancre le sépare de son nom.
    """
    from pathlib import Path

    racine = Path(__file__).resolve().parents[1]
    limites = sorted((racine / "docs" / "limites").glob("*.md"))
    for nom in ("README.md", "docs/limites.md",
                *(p.relative_to(racine).as_posix() for p in limites)):
        texte = (racine / nom).read_text(encoding="utf-8")
        assert re.findall(r"\d+ (?:statuts|régimes|fiches de régime|fiches du catalogue)",
                          texte) == [], nom


def test_les_bornes_d_assiette_sont_les_memes_des_deux_cotes():
    """Le JavaScript recopie la table des tranches : elle doit rester à jour.

    `BORNES_ASSIETTE` existe deux fois — dans `donnees/regimes.py` et dans
    `moteur/js/regimes.js` — parce que le portage ne lit pas le Python. Une
    tranche ajoutée d'un seul côté ne fait échouer aucun import : le JavaScript
    retombe sur `[0, null]`, c'est-à-dire SANS PLAFOND, et le régime prélève
    alors sur la totalité du revenu. C'est exactement ce qui est arrivé en
    ajoutant `tranche_1_3_pass` pour la Cipav : le portage cotisait 39 146 €
    là où le modèle en cotisait 19 356, sans qu'aucune erreur soit levée — seul
    le témoin l'a vu.
    """
    import re
    from pathlib import Path

    from retraite_notionnelle.donnees.regimes import BORNES_ASSIETTE

    racine = Path(__file__).resolve().parents[1]
    source = (racine / "moteur" / "js" / "regimes.js").read_text(encoding="utf-8")
    bloc = re.search(r"BORNES_ASSIETTE = Object\.freeze\(\{(.*?)\}\);",
                     source, re.S)
    assert bloc, "la table des bornes n'est plus reconnaissable dans le portage"

    js = {}
    for nom, basse, haute in re.findall(
        r"^\s*(\w+):\s*\[([\d.]+),\s*([\d.]+|null)\]", bloc.group(1), re.M
    ):
        js[nom] = (float(basse), None if haute == "null" else float(haute))

    assert js == dict(BORNES_ASSIETTE), (
        "les tranches divergent entre le modèle et son portage : "
        f"seulement en Python {sorted(set(BORNES_ASSIETTE) - set(js))}, "
        f"seulement en JavaScript {sorted(set(js) - set(BORNES_ASSIETTE))}"
    )


def _termes(expression: str) -> tuple[set[str], set[str]]:
    """Les fichiers qu'une sonde de poids ajoute, et ceux qu'elle retire."""
    morceaux = re.split(r"\s([+-])\s", f"+ {expression.strip()}"[2:])
    ajoutes, retires = {morceaux[0].strip()}, set()
    for signe, terme in zip(morceaux[1::2], morceaux[2::2]):
        (ajoutes if signe == "+" else retires).add(terme.strip())
    return ajoutes, retires


def test_le_README_dit_le_vrai_poids_d_une_page_et_du_moteur():
    """Ce qu'une page transfère, ce que le premier calcul y ajoute, et qui le tient.

    Ce test mesurait `moteur/donnees.json` seul, à cinq pour cent près, pour
    une phrase qui annonçait TOUT le premier chargement — les données, la
    feuille de style, les vingt-cinq modules préchargés et la page. Il est
    donc resté vert pendant que la phrase dérivait de 310 Ko à plus du
    double : il recoupait la mauvaise grandeur.

    Les pages arrivent toutes faites, et le moteur se charge à la demande
    (action 174, étapes 4 et 5) : lire une page ne demande que son texte et de
    quoi l'animer. La sonde de ce poids nomme donc exactement les modules que le
    démarrage importe (``tests/test_demarrage.py``), la feuille de style et la
    page ; celle du moteur, tout le reste du portage, hors la lecture d'un relevé
    qui ne part qu'au dépôt d'un fichier ; celle du paquet, le paquet. Chacune
    porte ses deux sondes, que
    `tests/test_prose.py::test_aucun_chiffre_ancre_n_a_derive` recalcule à
    chaque exécution. Ce qui reste à tenir ici, c'est qu'on ne puisse pas les
    retirer, ni les faire mentir sur ce que le navigateur demande.
    """
    import re
    from pathlib import Path

    from test_demarrage import AU_DEMARRAGE

    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    demarrage = {f"moteur/js/{module_js}" for module_js in AU_DEMARRAGE}
    page = re.search(
        r"Lire une page transfère .*?<!--chiffre:poids_comprime\(([^)]*)\)-->[\d  ]+<!--/--> Ko compressés\s*"
        r"\(<!--chiffre:poids\(([^)]*)\)-->[\d  ]+<!--/--> Ko bruts\)", readme, re.S)
    assert page, "le README ne dit plus, sous sonde, ce qu'une page transfère"
    for charge in page.groups():
        assert _termes(charge) == (demarrage | {"moteur/style.css", "index.html"}, set()), (
            f"la sonde du poids d'une page ne nomme pas ce que le démarrage charge : {charge}")
    moteur = re.search(
        r"le premier calcul\s+y\s+ajoute\s+le\s+moteur,\s+<!--chiffre:poids_comprime\(([^)]*)\)-->[\d  ]+"
        r"<!--/--> Ko compressés", readme, re.S | re.I)
    assert moteur, "le README ne dit plus, sous sonde, ce que pèse le moteur"
    ajoutes, retires = _termes(moteur.group(1))
    assert ajoutes == {"moteur/js/*.js", "moteur/js/droit/*.js"}
    assert retires == demarrage | {"moteur/js/lecture-pdf.js", "moteur/js/releve-lu.js"}
    paquet = re.search(
        r"le paquet\s+de données, <!--chiffre:poids_comprime\(([^)]*)\)-->[\d  ]+<!--/--> Ko compressés "
        r"\(<!--chiffre:poids\(([^)]*)\)-->[\d  ]+<!--/--> Ko bruts\)", readme)
    assert paquet, "le README ne dit plus, sous sonde, ce que pèse le paquet de données"
    assert paquet.groups() == ("moteur/donnees.json", "moteur/donnees.json")


def test_le_balayage_des_temoins_visite_six_generations():
    """Chaque statut est simulé à plusieurs générations, pour que les périodes
    ANCIENNES des fiches soient visitées autant que les récentes.

    Le balayage n'en connaissait qu'une, née en 1975 : corriger le régime des
    salariés agricoles n'avait déplacé aucun témoin. Il en faut au moins
    cinq en plus du cas de base, dont une née avant 1934 — les tables par
    génération ne répondent pas toutes en deçà — et une après 1961, qui
    liquide sous la loi de 2023.
    """
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "construire_temoins.py"
    specification = importlib.util.spec_from_file_location("construire_temoins", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    generations = set(module.GENERATIONS_BALAYEES)
    assert len(generations) >= 5
    assert min(generations) < 1934
    assert max(generations) > 1961
    noms = {c["nom"] if isinstance(c, dict) else c[0] for c in module._cas()}
    # Un statut fermé aux nouveaux entrants n'est balayé qu'aux générations
    # qui peuvent encore y entrer : l'agent des chemins de fer secondaires né
    # en 1975 n'est qu'un salarié du privé, et le formulaire le refuse.
    for statut in module.STATUTS:
        for naissance in generations:
            attendu = module.debut_admissible(statut, naissance) is not None
            assert (f"statut_{statut}_{naissance}" in noms) == attendu, (statut, naissance)
    assert module.debut_admissible("agent_chemins_fer_secondaires", 1975) is None
    assert module.debut_admissible("agent_chemins_fer_secondaires", 1935) == 19
    assert module.debut_admissible("mineur", 1975) == 21


def test_aucun_temoin_ne_repete_la_requete_d_un_autre():
    """Deux témoins de même requête rendent le même résultat au bit près : le
    second ne garde rien que le premier ne garde. Les boucles du balayage
    repassaient par la valeur de la base (l'âge de 64 ans, l'indexation par
    défaut, le statut du salarié non cadre, la bascule de 2026), et quatre
    témoins doublaient ainsi ``base`` ou ``generation_1990`` (tri des tests du
    21 novembre 2026)."""
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "construire_temoins.py"
    specification = importlib.util.spec_from_file_location("construire_temoins", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    vus: dict[str, str] = {}
    doublons = []
    for cas in module._cas():
        cle = json.dumps(cas["requete"], sort_keys=True)
        if cle in vus:
            doublons.append((vus[cle], cas["nom"]))
        vus.setdefault(cle, cas["nom"])
    assert doublons == []


def test_les_temoins_de_l_age_de_reference_distinguent_leurs_regles():
    """Trois règles, trois âges : pour l'assuré né en 1975, les trois témoins
    rendaient 67 ans au bit près, et confondre deux règles passait inaperçu.
    Parti en 2005, sous une bascule de 2000 : sans cliquet, les 60 ans du taux
    plein depuis l'ordonnance n° 82-270 du 26 mars 1982 ; au cliquet, les 65
    ans d'avant elle, qui ne redescendent pas ; prolongé par l'espérance de
    vie depuis la bascule, au-delà de 65 ans."""
    import json

    chemin = Path(__file__).resolve().parent / "temoins" / "simulations.json"
    temoins = json.loads(chemin.read_text(encoding="utf-8"))
    ages = {mode: temoins[f"age_reference_{mode}"]["resultat"]["age_reference"]["age"]
            for mode in ("legal_sans_cliquet", "cliquet_legal", "cliquet_puis_esperance_vie")}
    assert ages["legal_sans_cliquet"] == 60
    assert ages["cliquet_legal"] == 65
    assert 65 < ages["cliquet_puis_esperance_vie"] < 67


# -- le ruban entre deux courbes ----------------------------------------------


def _rubans(html: str) -> list[tuple[str, str]]:
    """Les rubans d'écart d'un graphique : leur teinte et leur chemin."""
    return re.findall(r'<path class="ecart (plus|moins)" d="([^"]+)"/>', html)


def test_le_ruban_d_ecart_se_peint_du_cote_de_celle_qui_est_au_dessus():
    """Vert là où la première série passe au-dessus, rouge là où elle passe dessous.

    C'est ce qui fait qu'un graphique de ressources et de dépenses se lit sans
    savoir lire un graphique : l'écart n'est plus à mesurer à l'œil, il est
    peint. Encore faut-il qu'il le soit du bon côté, et sur la bonne portion.
    """
    haute = g.Serie("Ce qui rentre", (12.0, 10.0), "var(--serie-5)")
    basse = g.Serie("Ce qui sort", (10.0, 12.0), "var(--serie-2)")
    html = g.graphique("Un essai", (2000, 2001), (haute, basse), ecart=(0, 1))
    rubans = _rubans(html)
    assert [teinte for teinte, _ in rubans] == ["plus", "moins"], (
        "le ruban doit changer de teinte au croisement"
    )


def test_le_ruban_d_ecart_change_de_teinte_a_l_intersection_exacte():
    """Et non à l'année suivante.

    Les deux courbes se croisent au milieu du segment : le ruban vert doit
    s'arrêter là, le rouge y commencer, et les deux s'y rejoindre en un point —
    même abscisse, même ordonnée. Sans cette interpolation, une moitié de
    l'année serait peinte de la mauvaise couleur, ce qui se voit.
    """
    haute = g.Serie("Ce qui rentre", (12.0, 10.0), "var(--serie-5)")
    basse = g.Serie("Ce qui sort", (10.0, 12.0), "var(--serie-2)")
    html = g.graphique("Un essai", (2000, 2001), (haute, basse), ecart=(0, 1))
    rubans = _rubans(html)

    def sommets(chemin: str) -> list[tuple[float, float]]:
        return [(float(x), float(y))
                for x, y in re.findall(r"[ML](-?[\d.]+) (-?[\d.]+)", chemin)]

    fin_du_vert = sommets(rubans[0][1])
    debut_du_rouge = sommets(rubans[1][1])
    # Le dernier point du bord supérieur du vert et le premier du rouge : c'est
    # le croisement, et il est le même des deux côtés.
    croisement = fin_du_vert[1]
    assert croisement == debut_du_rouge[0], (
        f"les deux rubans ne se rejoignent pas : {croisement} ≠ {debut_du_rouge[0]}"
    )
    # Le croisement est à mi-chemin des deux années — les deux courbes sont
    # symétriques — et le ruban y est d'épaisseur nulle.
    milieu = (g.MARGE_GAUCHE + g.LARGEUR_TRACE - g.MARGE_DROITE) / 2
    assert abs(croisement[0] - milieu) < 0.2, croisement
    epaisseur = [point for point in fin_du_vert if point[0] == croisement[0]]
    assert len({point[1] for point in epaisseur}) == 1, (
        "au croisement, les deux bords du ruban doivent porter la même ordonnée"
    )


def test_le_ruban_d_ecart_se_tait_sur_une_annee_manquante():
    """Un ruban interpolé par-dessus un trou affirmerait un écart que personne
    n'a mesuré. La courbe, elle, s'y interrompt déjà."""
    haute = g.Serie("Ce qui rentre", (12.0, None, 10.0), "var(--serie-5)")
    basse = g.Serie("Ce qui sort", (10.0, 11.0, 12.0), "var(--serie-2)")
    html = g.graphique("Un essai", (2000, 2001, 2002), (haute, basse), ecart=(0, 1))
    assert _rubans(html) == [], "un trou dans la série ne doit rien peindre"


def test_le_ruban_d_ecart_se_nomme_dans_la_legende():
    """La couleur seule ne porte jamais de sens : WCAG 1.4.1."""
    series = (g.Serie("A", (2.0, 3.0), "var(--serie-5)"),
              g.Serie("B", (1.0, 4.0), "var(--serie-2)"))
    html = g.graphique("Un essai", (2000, 2001), series, ecart=(0, 1),
                       libelle_ecart="L'écart entre les deux")
    assert "L&#x27;écart entre les deux" in html
    assert '<span class="pastille ecart-plus">' in html
    assert '<span class="pastille ecart-moins">' in html


# -- les mots du glossaire -----------------------------------------------------


def test_un_mot_du_glossaire_ne_coupe_pas_son_paragraphe():
    """Le piège dans lequel ce dépliant est tombé une fois.

    ``<details>`` fait partie des balises dont l'analyseur HTML FERME un ``<p>``
    ouvert : un mot du glossaire posé au milieu d'une phrase coupait le
    paragraphe en deux, et la fin de la phrase tombait à la ligne, hors du
    paragraphe. Le mot est donc un ``<button>``, qui est du contenu de phrase.
    """
    assert "<details" not in g.mot("répartition", "Les cotisations d'aujourd'hui…")
    # Un `<span role="button">`, et non un `<button>` : Chromium rend tout bouton
    # en bloc en ligne, qui ne coule pas dans une phrase.
    assert 'role="button" tabindex="0"' in g.mot("répartition", "Les cotisations d'aujourd'hui…")
    assert "<button" not in g.mot("répartition", "Les cotisations d'aujourd'hui…")


@pytest.mark.parametrize("chemin", list(TITRES))
def test_aucun_depliant_ne_coupe_un_paragraphe(chemin):
    """Et la règle vaut pour toute la page, pas seulement pour le glossaire.

    ``<details>``, ``<div>``, ``<ul>``, ``<h2>`` ferment un ``<p>`` ouvert. Le
    navigateur ne s'en plaint pas : il referme et continue, et la mise en page
    se décale sans que rien ne le dise. Ce contrôle regarde ce que le gabarit
    écrit, avant que l'analyseur ne le corrige.
    """
    corps = rendre(chemin, {})[1]
    for paragraphe in re.findall(r"<p\b[^>]*>(.*?)</p>", corps, re.S):
        for balise in ("<details", "<div", "<ul", "<ol", "<h2", "<h3", "<h4",
                       "<table", "<figure", "<section"):
            assert balise not in paragraphe, (
                f"{chemin} : {balise} dans un paragraphe — l'analyseur HTML y "
                f"fermera le <p>, et la suite de la phrase tombera hors de lui"
            )


@pytest.mark.parametrize("chemin", list(TITRES))
def test_chaque_mot_du_glossaire_porte_sa_definition(chemin):
    """Un mot signalé sans définition serait un bouton qui n'ouvre rien.

    Le bouton porte ``aria-expanded`` — sans quoi une synthèse vocale l'annonce
    comme un bouton ordinaire, sans dire qu'il déplie quelque chose — et la
    bulle le suit immédiatement, repliée : c'est sur cette adjacence que le
    script d'``index.html`` s'appuie pour la trouver.
    """
    corps = rendre(chemin, {})[1]
    mots = re.findall(r'<span class="mot">(.*?)</span></span>', corps, re.S)
    assert len(mots) == corps.count('<span class="mot">'), (
        f"{chemin} : un mot du glossaire est mal formé"
    )
    for mot in mots:
        # Deux ancres possibles : le mot de jargon, souligné dans la phrase, et
        # l'appel — un point d'interrogation posé après un titre ou un libellé
        # de champ, qui n'a pas de texte et doit donc porter son nom.
        assert mot.startswith(
            '<span class="terme" role="button" tabindex="0" aria-expanded="false">'
        ) or re.match(
            r'<button type="button" class="terme appel" aria-expanded="false" '
            r'aria-label="[^"]+"><svg class="icone" ', mot,
        ), mot[:90]
        bulle = re.search(r'<span class="bulle" role="note" popover>(.*)', mot, re.S)
        assert bulle and bulle.group(1).strip(), f"{chemin} : mot sans définition"


@pytest.mark.parametrize("chemin", list(TITRES))
def test_aucune_page_ne_montre_de_balise_echappee(chemin):
    """Une balise échappée s'affiche en toutes lettres au lecteur.

    La légende d'un tableau est échappée par ``g.tableau``, et c'est voulu :
    elle n'est qu'une phrase. Deux légendes de la page Pourquoi changer y
    avaient pourtant reçu un mot du glossaire, et le visiteur lisait, sous le
    titre « Combien la retraite vous prend-elle chaque mois ? », une ligne de
    ``<span class="mot">`` et de ``role="button"`` — la première chose qu'un
    nouveau venu y voyait, relevée le 23 septembre 2026. Le mot du glossaire
    se pose dans une phrase, jamais dans une légende.
    """
    corps = rendre(chemin, {})[1]
    echappees = re.findall(r"&lt;/?[a-z][a-z0-9]*\b", corps)
    assert not echappees, f"{chemin} : balises affichées en clair, {echappees[:3]}"


@pytest.mark.parametrize("chemin", list(TITRES))
def test_aucune_page_n_echappe_deux_fois_un_caractere(page, chemin):
    """Une apostrophe échappée deux fois s'affiche « &#x27; ». ``g.tableau``
    échappe ses en-têtes, et l'unité d'un graphique l'était déjà : dans les
    chiffres dépliés de leurs graphiques, la page Régimes comptait en « milliards
    d&#x27;euros » et la page Simuler en « milliers d&#x27;euros », relevé le
    2 janvier 2027."""
    corps = page(chemin, **(_VIE_AU_SALAIRE_MOYEN if chemin == "/simuler" else {}))
    doubles = re.findall(r"[^<>]*&amp;#?\w+;[^<>]*", corps)
    assert not doubles, f"{chemin} : caractères affichés en code, {doubles[:3]}"


# -- la bibliothèque de pictogrammes -----------------------------------------


def _icones_vendues() -> dict[str, str]:
    """Les originaux de ``moteur/icones/``, réduits à leur tracé.

    Le fichier est celui de Lucide, recopié sans retouche : la table du gabarit
    doit en dire exactement le contenu, sans quoi le site dessinerait autre
    chose que ce que le dossier prétend contenir.
    """
    from pathlib import Path

    dossier = Path(__file__).resolve().parents[1] / "moteur" / "icones"
    trace = {}
    for fichier in sorted(dossier.glob("*.svg")):
        dedans = re.search(r"<svg\b[^>]*>(.*?)</svg>", fichier.read_text(
            encoding="utf-8"), re.S).group(1)
        trace[fichier.stem] = "".join(
            ligne.strip() for ligne in dedans.splitlines()
        )
    return trace


def test_les_pictogrammes_disent_ce_que_leurs_fichiers_disent():
    """La table du gabarit est une COPIE, et doit le rester.

    Elle existe parce que le portage JavaScript n'utilise aucune bibliothèque et
    que la page ne charge aucune ressource tierce : le tracé est donc écrit dans
    le code. Rien ne garantirait alors qu'il soit celui de Lucide — sinon ce
    test, qui rouvre les originaux.
    """
    vendus = _icones_vendues()
    assert vendus, "le dossier des pictogrammes est vide"
    assert set(g.ICONES) == set(vendus), (
        "la table et le dossier ne portent pas les mêmes pictogrammes : "
        f"{set(g.ICONES) ^ set(vendus)}"
    )
    for nom, trace in vendus.items():
        assert g.ICONES[nom] == trace, f"le tracé de « {nom} » s'écarte de son fichier"


# -- le pont vers le site parent ---------------------------------------------
#
# La page est servie sous partiliberalfrancais.fr/retraite/, et parfois dans un
# cadre de la page d'accueil de ce site. Elle n'en charge rien ; elle n'y
# renvoie que par un lien, et ce lien doit ressortir de tout cadre.


def test_le_pont_vers_le_site_parent_ressort_de_tout_cadre():
    """Un seul pont, en pied de page, et rien du site parent dans l'en-tête.

    ``target="_top"`` : ouvert dans le cadre que la page d'accueil du site
    ouvre sur le simulateur, un lien ordinaire chargerait le site DANS le
    cadre. Hors cadre, l'attribut ne change rien. L'en-tête, lui, ne porte
    aucune adresse extérieure : il a porté le pont, en petites capitales
    au-dessus du nom du site, et c'était une rangée de plus sur chacune des
    neuf pages pour dire d'où l'on vient ; la navigation du site n'y est pas
    recopiée non plus, elle se périmerait à sa prochaine mise en page.
    """
    import re

    pont = f'href="{module("edition").EDITION.siteParent.adresse}" target="_top"'
    entete = g.entete("/")
    assert pont in g.pied()
    assert pont not in entete
    exterieures = set(re.findall(r'href="(https?://[^"]+)"', entete))
    assert exterieures == set(), exterieures
    # Dans le cadre, le site pose ``plf-embedded`` sur ``<body>`` ; sa propre
    # navigation est alors juste au-dessus, et le pont ferait doublon.
    assert "body.plf-embedded footer .retour-site" in FEUILLE_DE_STYLE


def test_le_site_ne_dessine_plus_aucun_pictogramme_a_la_main():
    """Ni emoji, ni caractère détourné en icône.

    C'est ce qui rendait l'ancienne icône de page laide et instable : un emoji
    n'a pas le même dessin d'un système à l'autre, et aucune grille commune avec
    le reste. La règle vaut pour le HTML rendu, la page qui le porte et la
    feuille de style.
    """
    from pathlib import Path

    racine = Path(__file__).resolve().parents[1]
    emoji = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")
    for chemin in TITRES:
        corps = rendre(chemin, {})[1]
        assert not emoji.findall(corps), f"{chemin} porte un emoji"
    for fichier in ("index.html", "moteur/js/routeur.js", "moteur/style.css"):
        texte = (racine / fichier).read_text(encoding="utf-8")
        assert not emoji.findall(texte), f"{fichier} porte un emoji"


def test_l_icone_du_site_est_un_fichier_de_la_meme_grille():
    """L'icône de page est le seul pictogramme que le navigateur charge : elle
    doit être un dessin, du même jeu que les autres, et non un caractère."""
    from pathlib import Path

    racine = Path(__file__).resolve().parents[1]
    icone = (racine / "moteur" / "icone.svg").read_text(encoding="utf-8")
    page = page_et_routeur()
    assert 'href="moteur/icone.svg"' in page, "la page ne charge plus son icône"
    assert "<text" not in icone, "l'icône du site est redevenue un caractère"
    # Le même tracé que le pictogramme de la bibliothèque, au trait près.
    for trace in re.findall(r'd="([^"]+)"', g.ICONES["trending-up"]):
        assert trace in icone, "l'icône du site s'écarte du jeu de pictogrammes"
    assert 'stroke-width="2"' in icone


def _regles_du_telephone() -> str:
    """Le contenu de la requête média des écrans étroits."""
    return FEUILLE_DE_STYLE.split("@media (max-width: 34rem)")[1].split("\n}\n")[0]


def test_le_titre_d_un_scenario_ne_reserve_pas_de_hauteur_sur_telephone():
    """``flex: 1 1 14rem`` donne une largeur en ligne, une HAUTEUR en colonne.

    L'entête d'un scénario passe en colonne sous 34 rem, et le raccourci écrit
    pour la disposition en ligne y réservait 224 px sous chaque intitulé : six
    trous d'un tiers d'écran entre les six titres et leurs montants, si bien
    que le premier chiffre de la page tombait sous la ligne de flottaison. La
    règle qui rend au titre sa hauteur de texte est dans cette requête média,
    et doit y rester.
    """
    telephone = _regles_du_telephone()
    assert ".scenario .entete { flex-direction: column;" in telephone
    assert ".scenario .titre { flex: 0 1 auto; max-width: 100%; }" in telephone


def test_le_montant_d_un_scenario_se_replie_plutot_que_de_deborder():
    """Le téléphone ne rend pas la page avec la police ni la taille demandées.

    Aucun des empattements de la charte n'existe sur Android, qui y substitue
    un serif plus large, et le système grossit le texte par-dessus. Une somme
    qui ne se coupe pas dans une rangée qui ne se replie pas finissait donc
    hors de la carte : « par mois, en euros d'aujourd'hui » sortait de l'écran,
    et emportait la page entière dans un défilement horizontal. Les libellés se
    replient, les sommes non, la rangée passe à la ligne en dernier recours.
    """
    telephone = _regles_du_telephone()
    montant = telephone.split(".scenario .montant {")[1].split("}")[0]
    assert "flex-wrap: wrap" in montant
    # `margin-left: auto` cale le montant à droite de l'entête, ce qui n'a de
    # sens qu'en ligne : en colonne, il poussait la somme seule contre le bord
    # droit de l'écran, loin du titre qu'elle chiffre.
    assert "margin-left: 0" in montant
    chiffre = telephone.split(".scenario .chiffre {")[1].split("}")[0]
    assert "white-space: normal" in chiffre and "min-width: 0" in chiffre
    assert ".scenario .chiffre .somme { white-space: nowrap; }" in telephone


def test_l_appel_d_une_bulle_tient_la_cible_tactile():
    """24 px de côté, au doigt comme au pouce (WCAG 2.5.8).

    Le padding seul dimensionnait l'appel en proportion du texte qui le porte :
    dans une glose ou une note, il tombait à 19 px. Les minima l'en empêchent.
    """
    regle = FEUILLE_DE_STYLE.split(".mot > .terme.appel {")[1].split("}")[0]
    assert "min-width: 1.5rem" in regle and "min-height: 1.5rem" in regle


def test_tous_les_depliants_portent_le_meme_chevron():
    """Le marqueur natif d'un ``<details>`` n'a ni la même forme ni la même
    taille d'un navigateur à l'autre : chaque résumé porte donc le chevron du
    jeu, et la feuille de style masque celui du navigateur."""
    for chemin in TITRES:
        corps = rendre(chemin, {})[1]
        resumes = re.findall(r"<summary>(.{0,40})", corps, re.S)
        for debut in resumes:
            assert debut.startswith('<svg class="icone" '), (
                f"{chemin} : un dépliant sans chevron — {debut!r}"
            )
    style = FEUILLE_DE_STYLE
    assert 'summary::marker { content: ""; }' in style
    assert "details[open] > summary > .icone { transform: rotate(180deg); }" in style


def test_le_script_du_site_sait_ouvrir_les_mots_du_glossaire():
    """Le basculement vit dans ``index.html``, en écoute déléguée.

    Posé sur chaque bouton, il disparaîtrait avec lui : le contenu de ``<main>``
    est remplacé en bloc à chaque rendu. Ce test tient l'accord entre ce que le
    gabarit écrit et ce que la page sait ouvrir.
    """
    from pathlib import Path

    page = page_et_routeur()
    assert '.closest?.(".mot > .terme")' in page
    assert 'setAttribute("aria-expanded"' in page
    # Échap referme, et laisse le focus au mot (WCAG 1.4.13) : c'est le
    # navigateur qui le fait d'une bulle `popover`, ce que joue
    # `test_une_bulle_du_glossaire_est_tenue_par_le_navigateur`.
    assert "togglePopover" in page


# -- la discipline de la page Coût ---------------------------------------------


#: Ce que chaque page peut imposer à qui l'ouvre : mots de PROSE, tracés
#: ouverts, tableaux ouverts, et mots DANS LES TABLEAUX. Les bornes sont celles
#: de la refonte, arrondies vers le haut : elles n'interdisent pas d'écrire,
#: elles interdisent de revenir à une page qu'on ne lit pas.
#:
#: LA PROSE ET LES TABLEAUX ONT ÉTÉ SÉPARÉS le 21 septembre 2026, et c'est ce
#: qui a permis de RENDRE à la page Avantages le plafond qu'on lui avait
#: desserré la veille. Un tableau se parcourt du regard, une phrase se lit :
#: les compter ensemble faisait qu'ajouter un dispositif à l'inventaire —
#: c'est-à-dire faire le travail que cette page existe pour montrer — coûtait
#: du budget de PROSE, et poussait à relever le plafond à chaque découverte.
#: Deux découvertes en deux jours l'avaient déjà fait une fois.
#:
#: Le quatrième nombre est donc le budget des tableaux. Il vaut ``None`` pour
#: la page Avantages, dont les tableaux SONT l'inventaire : il se calcule alors
#: à ``MOTS_PAR_DISPOSITIF`` par ligne, et grandit tout seul avec elle. C'est la
#: seule page où une donnée commande un budget, et c'est la seule dont le
#: contenu soit une liste que le dépôt allonge.
#:
#: La borne de « /simuler » vaut pour le formulaire et pour la page de
#: résultats (`test_la_page_de_resultats_replie_son_detail`) : ce sont les
#: résultats qui l'atteignent, le formulaire n'en montrant que cent cinquante
#: depuis que les options de ses menus ne comptent plus.
BUDGETS_DE_LECTURE: dict[str, tuple[int, int, int]] = {
    # Deux tableaux sur l'accueil : celui qui oppose les deux systèmes terme à
    # terme, et celui du plancher — l'argument le plus parlant du site, remonté
    # en haut de page par la revue de septembre 2026. Plus l'entrée, deux
    # lignes et un bouton qui disent que le site est un simulateur.
    # Les tableaux sont passés de 240 à 245 mots le 7 octobre 2026 : la ligne
    # « Votre retraite » dit la baisse médiane en fractions CALCULÉES
    # (`ordreDeGrandeur`), « d'un quart » quand les deux écarts médians
    # tombent sur la même, « d'un cinquième à un quart » sinon — trois mots de
    # plus, qu'un écart de 22,6 % passé à 22,5 % a suffi à écrire.
    # Serrées le 23 octobre 2026 (action 173, étape 3), de 470 à 390 mots de
    # prose et de 245 à 230 dans les tableaux : « on peut dire la même chose en
    # moins de mots ». Ce qui partait n'était que redite — l'exemple du
    # plancher que son tableau donne à la ligne suivante, le mécanisme que les
    # trois gestes détaillent, la répartition des 18 % que le chiffre de la
    # carte porte déjà.
    # Les tableaux passent de 230 à 236 mots le 31 décembre 2026 (action 189) :
    # la ligne du décès avant la retraite disait que les cotisations « restent
    # au système », qui peut en servir une réversion, et que tout le capital
    # revient aux héritiers, quand seule l'épargne leur revient.
    "/": (390, 0, 2, 236),
    # Serrée le 23 octobre 2026 (action 173, étape 4), de 1 500 mots à 1 020 :
    # les résultats de la simulation témoin en montraient 1 091, dont ce que la
    # page redisait — le report de l'âge légal compté deux fois, la rente
    # volontaire qu'on ne place pas, le détail annoncé sous son titre.
    "/simuler": (1020, 0, 0, 0),
    # Partager ne porte que des cartes : leur texte est court par
    # construction — il doit tenir dans une image de 1200 × 675.
    # Serrée le 24 octobre 2026 (action 173, étape 7), de 400 mots à 340, pour
    # 372 lus : sous le texte prêt à coller, une note disait que le bouton de
    # chaque carte copie ce message, quand il copie celui de sa carte, et
    # l'encadré redisait le filigrane que le chapeau de l'affiche décrit.
    # Relevée le 9 novembre 2026 (action 189, étape 2), de 340 à 440 mots : les
    # deux cartes de constat que le propriétaire a ajoutées, la SNCF et la RATP,
    # les factures d'énergie, portent 90 mots avec leur légende, leur source,
    # leur barre et leur pied (430 lus).
    "/partager": (440, 0, 0, 0),
    # Le saviez-vous ? en porte douze, rangées sous quatre titres : une
    # cinquantaine de mots par carte, barre de partage et pied compris. Ce
    # qui explique chaque règle, et le lien vers son texte, sont repliés sous
    # la carte (673 mots ouverts le 4 octobre 2026).
    # Serrée le 24 octobre 2026 (action 173, étape 7), de 700 mots à 640 : le
    # chapeau de l'affiche redisait les « textes à l'appui » de son titre, et
    # celui de la réversion énumérait ce que ses trois cartes disent.
    # Desserrée de 5 mots le 16 novembre 2026 (action 189, étape 2) : la note
    # finale dit « 1 € cotisé, les mêmes droits pour tous », comme l'accueil.
    "/saviez-vous": (645, 0, 0, 0),
    # Les caisses (action 193) : une affiche, ses bulles et une note, 184 mots
    # le 17 novembre 2026 ; chaque caisse se lit dans sa fiche, repliée.
    # Relevée le 7 décembre 2026, de 200 à 300 mots, pour 294 lus : à la
    # demande de Gilles, chaque bulle nomme la caisse qui gère son régime, et
    # l'affiche compte les régimes qui servent encore des pensions. Ce sont des
    # étiquettes de la carte, que le décompte ne distingue pas d'une phrase,
    # comme celles des flux de Coût ; les 71 autres régimes sont repliés.
    # De 300 à 400, pour 373 lus, le même jour : Gilles veut « tous les
    # régimes traités de la même façon », et chaque régime qui gagne sa fiche
    # gagne sa bulle ; les dix complémentaires des libéraux d'abord.
    # De 400 à 420, pour 416 lus, le même jour : les bulles de la RCO agricole
    # et de la complémentaire des avocats, huit mots chacune. Relevée juste
    # assez, en attendant que Gilles choisisse entre un budget qui suit le
    # nombre de fiches et des familles repliées.
    # De 420 à 430, pour 425 lus, le même jour : la bulle de l'ASV des
    # médecins, que la CARMF compte, cinq mots. Toujours juste assez, la même
    # décision attendant Gilles.
    # De 430 à 450, pour 444 lus, le même jour : les bulles des deux tranches
    # de la CPS de Polynésie, que compte le COSR, sept mots chacune. Juste
    # assez encore, la même décision attendant Gilles.
    # De 450 à 505, pour 501 lus, le même jour : sept bulles de plus, huit
    # mots chacune, les quatre autres troisièmes étages des professions de
    # santé, la section B des notaires, le RAAP à demi-taux, dont aucun
    # effectif n'est publié à part, et les gérants de débits de tabac. Juste
    # assez, la même décision attendant Gilles.
    # De 505 à 590, pour 586 lus, le 8 décembre : neuf bulles de plus, la
    # fonction publique (la CLR de Nouvelle-Calédonie, comptée par son
    # gouvernement, et huit régimes sans effectif publié à part), neuf mots
    # environ chacune. Juste assez, la même décision attendant Gilles.
    # De 590 à 650, pour 648 lus, le 8 décembre : huit bulles de plus, les
    # régimes de base et complémentaires du privé (Wallis-et-Futuna, compté
    # par l'IEOM, et sept sans effectif publié à part), huit mots environ
    # chacune. Juste assez, la même décision attendant Gilles.
    # De 650 à 880, pour 873 lus, le 8 décembre : les dix-neuf dernières
    # bulles, quinze régimes spéciaux et quatre de non-salariés, chacune son
    # nom court, « effectifs ? » ou son compte, et sa caisse ; la liste
    # repliée des régimes sans fiche, vide, disparaît. Tous les régimes ont
    # désormais leur bulle : le budget ne bougera plus qu'avec l'inventaire.
    # Gilles a tranché le 8 décembre : « Pas trop de problème avec les mots.
    # Il y a beaucoup de contenu, on garde le contenu. » Le budget suit les
    # fiches, sans repli par famille.
    "/regimes": (880, 0, 0, 0),
    # Cas types et Données ont gagné, à la revue de septembre 2026, ce qu'un
    # lecteur doit lire AVANT les chiffres : la clé de lecture des grilles et
    # la trajectoire du système actuel pour l'une, le résumé en langage
    # courant pour l'autre. Les bornes suivent, d'un paragraphe chacune.
    # Serrée le 24 octobre 2026 (action 173, étape 8), de 500 mots de prose à
    # 450, pour 497 lus, et de 310 à 270 dans la grille, qui en montrait 279 :
    # la clé redisait le chapeau de l'affiche, chaque case rapportée à la même
    # carrière, et la légende de la grille le titre de son panneau.
    "/cas-types": (450, 0, 1, 270),
    # Coût tenait à 700 mots, et les atteignait exactement. La carte des flux,
    # le 23 septembre 2026, en ajoute deux cent trente : cent dix de prose — sa
    # question, sa réponse, sa source — et cent vingt d'étiquettes, le nom et
    # le montant de chacun des nœuds de ses deux schémas, que le décompte ne
    # sait pas distinguer d'une phrase. Les tracés ouverts restent deux : un
    # schéma de Sankey n'est pas un graphique dans le temps, et le test de la
    # page le compte à part. Son année se choisit depuis le même jour, comme
    # celle de la cascade : vingt-deux mots de plus — le sélecteur, une phrase
    # de la source qui dit à quel PIB les flux sont comptés, et les
    # successions, qui rendent une part de la garantie et paient avec l'impôt.
    # Le bilan du compte à la suédoise, le 19 octobre 2026 (action 138, étape
    # 19), est replié : sept mots de plus, ceux de son titre dans le plan.
    # Serrée le 24 octobre 2026 (action 173, étape 5), de 977 mots à 940 : le
    # résumé redisait le manque que le chiffre voisin porte, la note des
    # pointillés la légende de leur courbe, et « Pour aller plus loin »
    # s'annonçait d'une phrase que son titre dit.
    # Le 7 novembre 2026, 946 : le scénario 6 garde les réversions servies à
    # la bascule (décision 16 du programme, action 186), et son schéma des
    # flux en porte le nœud, six mots d'étiquette, « Pensions de réversion
    # 42 Md € ». La règle du 23 septembre : une étiquette de nœud se paie.
    # Le 9 novembre 2026, 962 : la part de TVA gardée et le point de taxe sur
    # la valeur du terrain entrent au régime de la proposition (décisions 79
    # à 81 du programme, action 186). Son schéma des flux en porte le nœud,
    # « Terrain et TVA 51 Md € », et la phrase de la carte les nomme, treize
    # mots : sans eux, « chaque euro a sa caisse » tairait d'où vient un
    # sixième de la recette.
    # Le 31 décembre 2026, 967 : le fonds des mauvaises années (décision 147,
    # action 186) est replié : cinq mots de plus, ceux de son titre dans le
    # plan.
    "/cout": (967, 2, 0, 0),
    # LA SEULE PAGE DU SITE QUI DÉPASSE LE MILLIER DE MOTS, et c'est son objet
    # même. Elle affirme qu'il existe trente-neuf avantages non contributifs :
    # elle doit donc les NOMMER tous, dire ce que chacun coûte, et — pour les
    # vingt-quatre qui n'ont pas de montant — pourquoi il manque. Cela fait sept
    # tableaux et huit cents mots, qu'on ne peut pas replier sans défaire la
    # page : une liste cachée derrière un dépliant ne prouve rien.
    #
    # LA BORNE SUIT L'INVENTAIRE, et c'est assumé : elle est passée de 1900 à
    # 1950 mots le jour où trois dispositifs de plus ont été trouvés dans les
    # comptes de la protection sociale — l'indemnité temporaire de résidence
    # outre-mer, la retraite du combattant et la majoration des assurés
    # handicapés. Chacun coûte une ligne de tableau et son libellé. Refuser ces
    # mots-là reviendrait à choisir la longueur de la page contre son
    # exhaustivité, qui est sa seule raison d'être. En revanche la borne ne
    # suit PAS la prose : tout mot ajouté qui ne nomme pas un dispositif doit
    # en déloger un autre. Puis de 1950 à 2000 le 20 septembre 2026, pour la
    # quarante-troisième ligne : les bonifications de services de la SNCF et
    # de la RATP, que les fiches déclaraient et que personne n'avait
    # inventoriées.
    #
    # Quatre graphiques ouverts, contre deux sur Coût, et c'est délibéré : ils
    # ne répondent pas à la même question et n'ont pas le même statut. Le
    # premier COMPTE des lignes d'inventaire et ne calcule rien ; le deuxième
    # chiffre ce que les avantages coûtent, au meilleur niveau connu, sur les
    # cinq ans où les comptes détaillent leurs postes ; le troisième donne la
    # même décomposition sur soixante-six ans, du modèle seul, parce qu'une
    # série de cinq points ne montre aucune évolution ; le quatrième mesure des
    # annuités, qui est une autre grandeur encore.
    #
    # LE TROISIÈME EST LE PRIX D'UNE HONNÊTETÉ, et on ne peut pas le replier.
    # Les postes publiés s'arrêtent à 2020 et la réversion à 2004 : une page qui
    # promet « l'évolution du coût au cours du temps » et montre cinq points ne
    # tient pas sa promesse, et une page qui empilerait ces séries sur toute la
    # longueur dessinerait des falaises qui ne sont que des débuts de
    # publication. Deux tracés, deux périmètres, chacun cohérent de bout en
    # bout. Les replier reviendrait à demander au lecteur de déplier pour
    # comprendre que les chiffres ne s'additionnent pas.
    #
    # LE PLAFOND DE PROSE EST PLUS SERRÉ QU'AVANT LE DESSERRAGE. Le 21
    # septembre 2026, l'ajout d'une
    # quatrième carte — que cotise-t-on sans rien acquérir ? — avait fait
    # passer le plafond de 2 000 à 2 250 mots, faute de place : la page était
    # exactement à 1 997. Le lendemain, deux dispositifs de plus le faisaient
    # à nouveau sauter, et l'on voyait le défaut : c'étaient les SEPT TABLEAUX
    # de l'inventaire, ouverts à dessein depuis que la page a cessé de
    # promettre quarante dispositifs sans les nommer, qui consommaient la
    # moitié du budget. Les tableaux comptent désormais à part, et la prose
    # est tenue à 1 300 mots — moins que les 2 000 d'avant le desserrage, et
    # bien moins que les 2 250 d'après. Ce que le total autorise a grandi,
    # puisque les lignes ont leur propre plafond ; ce qu'on peut IMPOSER À LIRE
    # a diminué. Et ajouter un dispositif ne coûte plus une phrase à personne.
    #
    # Le budget des tableaux vaut ``None`` : il se calcule sur l'inventaire.
    # Serrée le 24 octobre 2026 (action 173, étape 9), de 1 300 mots de prose
    # à 1 070, pour 1 163 lus : le résumé redisait les deux montants que les
    # repères posent dessous, le chapeau de l'inventaire ses colonnes, le
    # tracé long son titre, et « Pour aller plus loin » s'annonçait.
    "/avantages": (1070, 5, 8, None),
    # Méthode et Sources font une page depuis le 23 septembre 2026. Leurs
    # bornes s'additionnaient à 700 mots de prose, pour 631 lus ; la page
    # fusionnée en montre 557 — un seul « En clair », plus de plan —, et sa
    # borne est serrée d'autant.
    # Serrée le 24 octobre 2026 (action 173, étape 10), de 600 mots de prose à
    # 470, pour 557 lus, et de 120 à 90 dans le tableau, qui en montrait 100 :
    # l'« En clair » et la deuxième opération disaient tous deux la règle par
    # défaut, que la note du tableau redisait ; la troisième conséquence était
    # la deuxième phrase du résumé ; la note des sources redisait la date de
    # vérification que porte la fiche voisine ; et la colonne des prix
    # répétait neuf fois le cumul que la ligne « Indexation sur les prix »
    # donne.
    "/methode": (470, 0, 1, 90),
    # Risque répond à la question d'un lecteur qui n'a pas fait d'économie
    # en deux cartes, chacune avec le tableau qui la montre : les cas
    # documentés à l'étranger, et le compte projeté du COR. Ce sont ces deux
    # tableaux, et le plan de douze sections, qui portent le budget ; la
    # prose ouverte tient en trois cents mots. Tout le reste est replié.
    # Les tableaux sont passés de 250 à 270 mots le 23 septembre 2026 : le
    # compte du COR y dit chaque part du PIB aussi en milliards, dix cases de
    # quatre mots de plus, et rien d'autre n'y est entré.
    # Serrée le 24 octobre 2026 (action 173, étape 6), de 650 mots de prose à
    # 560, pour 636 lus, et de 270 à 180 dans les tableaux, qui en montrent
    # 177 : le résumé redisait le premier poste de la fiche de paie que la
    # première carte chiffre, la proposition s'annonçait en « trois choses »
    # qu'elle énumère, et « Pour aller plus loin » d'une phrase que le plan dit.
    "/risque": (560, 0, 2, 180),
}


#: Ce qu'une ligne de l'inventaire coûte, en mots, aux tableaux de la page
#: Avantages : le libellé du dispositif, son coût, et — quand la case est vide
#: — la phrase qui dit pourquoi. Vingt-six en moyenne sur les quarante-cinq
#: lignes d'aujourd'hui ; trente laisse de quoi écrire une raison un peu
#: longue sans que le test se plaigne de ce qu'il devrait encourager.
MOTS_PAR_DISPOSITIF = 30


def _mots(html: str) -> int:
    return len(re.sub(r"<[^>]+>", " ", html).split())


@pytest.mark.parametrize("chemin", list(TITRES))
def test_aucune_page_ne_depasse_son_budget_de_lecture(contexte, chemin):
    """Le temps du lecteur n'est pas gratuit, et le site le dépensait.

    Les six pages alignaient de mille à six mille mots dépliés, seize tableaux
    et sept graphiques, sans qu'aucune ne dise par où commencer. Tout ce
    qu'elles doivent pouvoir justifier est toujours là — rien n'a été retiré —,
    mais replié : une pile de titres qui se parcourt du regard, et qui s'ouvre
    là où l'on veut savoir.

    Ce test tient la discipline page par page. Il ne dit pas quoi écrire ; il
    dit combien on peut en imposer avant que le lecteur ait choisi de lire.
    """
    mots_max, traces_max, tableaux_max, mots_tableaux_max = \
        BUDGETS_DE_LECTURE[chemin]
    visible = _hors_depliants(rendre(chemin, {})[1])

    # LA PROSE ET LES TABLEAUX NE SE LISENT PAS DE LA MÊME FAÇON, et les
    # compter ensemble faisait payer à la prose ce qu'un inventaire coûte en
    # lignes. Ils sont donc mesurés à part — voir l'en-tête des budgets.
    sans_tableaux = re.sub(r"<table\b.*?</table>", " ", visible, flags=re.S)
    mots = _mots(sans_tableaux)
    assert mots <= mots_max, (
        f"{chemin} : {mots} mots de prose à traverser avant d'avoir rien "
        f"déplié, {mots_max} au plus"
    )

    if mots_tableaux_max is None:
        # La page Avantages MONTRE l'inventaire : ses tableaux grandissent avec
        # lui, et leur budget aussi. C'est la seule page dont une donnée
        # commande le plafond, et c'est la seule dont le contenu soit une liste
        # que le dépôt a vocation à allonger.
        mots_tableaux_max = MOTS_PAR_DISPOSITIF * len(
            contexte.inventaire_avantages().avantages
        )
    mots_tableaux = _mots(visible) - mots
    assert mots_tableaux <= mots_tableaux_max, (
        f"{chemin} : {mots_tableaux} mots dans les tableaux ouverts, "
        f"{mots_tableaux_max} au plus"
    )
    traces = visible.count('<figure class="graphique"')
    assert traces <= traces_max, f"{chemin} : {traces} graphiques ouverts"
    tableaux = visible.count("<table")
    assert tableaux <= tableaux_max, f"{chemin} : {tableaux} tableaux ouverts"


#: Ce qu'une page porte TOUT DÉPLIÉE, tableaux compris : ce que lit celui qui
#: ouvre tout. Le budget de lecture borne ce qu'une page impose ; celui-ci, ce
#: qu'elle propose. Sans lui, ce qu'on ôtait du chemin pouvait grossir, replié,
#: sans que rien ne le dise : l'accueil portait 4 920 mots au matin du
#: 23 octobre 2026, dont 1 121 sous la seule question des petites retraites, qui
#: redisait trois fois ses montants, et 4 489 le soir (action 173, étape 3). Les
#: menus déroulants et les bulles du glossaire n'y comptent pas : personne ne
#: les lit à la suite ; le JSON des résultats non plus, qu'on copie. Les bases
#: non plus, les tables qu'un champ cherche et que des menus filtrent — les
#: 176 séries recontrôlées et les 114 régimes de Méthode et sources, douze mille
#: mots le 24 octobre 2026 — : on y cherche une ligne, et le dépôt les allonge
#: à chaque série certifiée, à chaque régime recensé, que le budget aurait
#: fait payer à la prose (action 173, étape 10). Une page dont on resserre les
#: mots y prend sa ligne, à son adresse.
BUDGETS_DEPLIES: dict[str, int] = {
    # 4 565 mots le 31 décembre 2026 (actions 186 et 189), pour 4 500 : l'accueil
    # dit que la proposition garde les réversions déjà versées, et les phrases
    # sur le solde et sur les femmes citent les chiffres de leurs tableaux.
    "/": 4565,
    # Simuler tout déplié : le formulaire et les résultats de la simulation
    # témoin, 7 092 mots le 23 octobre 2026 (action 173, étape 4). Ils disaient
    # cinq fois que les cinq points volontaires se placent ou se gardent.
    # Le 28 octobre 2026, 7 297 mots : le dépliant « Votre revenu, avant et
    # après le départ » (action 138, étape 9) en ajoute 462, dont 426 dans ses
    # deux tableaux, la pension par étage et le revenu de vingt et une années.
    # Le même jour, 7 350 mots : les quatre champs qui révisent la réversion
    # (action 138, étape 4) en ajoutent 41, leurs libellés et leurs exemples.
    # Puis 7 362 : la catégorie de la pension d'invalidité (action 138, étape
    # 4) en ajoute 12, son libellé et son indication, son menu n'y comptant pas.
    # Le 3 novembre 2026, 7 375 : les années outre-mer (action 177, étape 7) en
    # ajoutent 13, leur libellé et leur exemple ; trois redites ôtées en rendent
    # 20, et la page en porte 7 355. L'aide brève du revenu redisait le brut et
    # le mois de son libellé ; la note de l'épargne, que les points volontaires
    # ne sont pas prélevés, ce que le haut de la section a dit ; l'estimation
    # officielle, que ce qu'on y recopie reste dans le navigateur, ce que le
    # chapeau dit pour toute la saisie.
    # Le 23 décembre 2026, 7 378 mots pour 7 362 : les anciens régimes, un par
    # un, sous le tableau des quatre systèmes, que leur repreneur réunit.
    # Le 28 décembre 2026, 7 391 (action 193) : sous le métier, les trois
    # régimes de salariés du privé que le simulateur ne calcule pas, 13 mots.
    # Le 31 décembre 2026, 7 393 (action 189) : les « systèmes 2, 3 et 4 » de
    # deux champs, qui en comptaient six.
    "/simuler?" + urlencode(SIMULATION_TEMOIN): 7393,
    # Coût tout déplié : 33 549 mots le 24 octobre 2026 (action 173, étape 5),
    # dont près de dix-sept mille dans les tableaux des graphiques, que
    # l'étape laisse tels quels. Ses dépliants redisaient ce que la légende
    # d'un tracé, la ligne d'un tableau ou le dépliant voisin venaient de dire.
    # Le 7 novembre 2026, 33 293 : la réversion que le scénario 6 garde
    # (décision 16, action 186) en ajoute 43, son nœud du schéma des flux, sa
    # ligne dans le tableau du schéma et dans celui des dépenses, et un cran
    # de l'axe de la dette ; rien d'autre n'a bougé.
    # Le 9 novembre 2026, 33 312 : les deux recettes hors du travail de la
    # proposition (décisions 79 à 81) ont leur nœud au schéma des flux, leurs
    # deux lignes au tableau poste par poste, et leur phrase dans la carte et
    # dans deux notes.
    "/cout": 33312,
    # Pourquoi changer tout déplié : 5 128 mots le 24 octobre 2026 (action 173,
    # étape 6). Ses dépliants finissaient souvent sur une phrase qui redisait
    # ce que leur chiffre ou leur phrase en gras venait d'établir.
    "/risque": 4950,
    # Partager ne replie rien : sa ligne est celle de son budget de lecture, et
    # elle dira si un dépliant y naît pour porter ce que la page a ôté
    # (action 173, étape 7).
    # Relevée avec son budget de lecture, le 9 novembre 2026 : deux cartes de plus.
    "/partager": 440,
    # Le saviez-vous ? tout déplié : 1 229 mots le 24 octobre 2026 (action 173,
    # étape 7). Ce que dit le texte, sous une carte, redisait parfois la carte
    # elle-même : la rente du RAFP à partir du seuil, les quarante ans des TUC.
    "/saviez-vous": 1190,
    # Carrières types tout déplié : 2 844 mots le 24 octobre 2026 (action 173,
    # étape 8), dont 1 170 dans ses quatre tableaux, les trois grilles et les
    # âges, et 640 dans les gloses des treize carrières, que le modèle écrit
    # (`castypes.py`) : l'étape les laisse. Ses dépliants redisaient le haut de
    # la page, la promesse contre laquelle se lit chaque case, l'âge légal de
    # la proposition, et définissaient deux mots que le glossaire définit.
    "/cas-types": 2750,
    # Droits non cotisés tout déplié : 7 617 mots le 24 octobre 2026 (action
    # 173, étape 9), dont 4 948 dans ses vingt et un tableaux, que l'étape
    # laisse : c'est l'inventaire. Ses dépliants annonçaient « trois choses »
    # qui étaient cinq, et renvoyaient au tableau que la carte venait de nommer.
    # Desserrée le 21 novembre 2026, de 7 470 à 7 650, pour quatre dispositifs
    # que le moteur servait sans que la page les nomme — l'ASV des soignants
    # conventionnés, le départ immédiat des fonctionnaires parents de trois
    # enfants, la majoration des hospitaliers actifs, le taux plein sans la
    # durée — : chacun coûte une ligne dans deux tableaux et son nom dans la
    # phrase des lignes pas encore mesurées. Comme la borne repliée, celle-ci
    # suit l'inventaire, pas la prose.
    # Puis à 7 700 le même jour (action 193) : chaque dispositif dit ce que le
    # modèle en fait dans les mots de la page des caisses, « calculé, chiffré »,
    # « pas encore calculé »…, 46 mots sur 53 lignes ; la prose en a rendu trois.
    # Puis à 7 770 le 4 décembre 2026 (action 191) : deux minima de pension
    # entrent à l'inventaire, le talon des navigants et le minimum de Mayotte,
    # chacun sa ligne dans les deux tableaux (7 766 mots).
    # Puis à 7 830 le 5 décembre 2026 (action 191) : le minimum de pension des
    # chemins de fer secondaires entre à l'inventaire, sa ligne dans les deux
    # tableaux et son nom dans la phrase des lignes pas encore mesurées
    # (7 826 mots).
    # Puis à 7 930 le 27 décembre 2026 (action 193) : le départ anticipé des
    # parents aux industries électriques et gazières entre à l'inventaire, sa
    # ligne dans les deux tableaux et son nom dans la phrase des lignes pas
    # encore mesurées (7 927 mots).
    "/avantages": 7930,
    # Méthode et sources tout déplié, hors ses deux bases : 5 944 mots le
    # 24 octobre 2026 (action 173, étape 10). Ses dépliants redisaient trois
    # fois que le choix des maturités ne change rien sous les taux à terme,
    # deux fois ce qu'au-delà de trente ans la courbe ne cote plus, et
    # finissaient sur une garantie qui ignorerait la rente du pilier, quand le
    # même dépliant venait de dire qu'elle la reprend.
    "/methode": 5650,
}


@pytest.mark.parametrize("adresse", list(BUDGETS_DEPLIES))
def test_une_page_depliee_tient_son_budget(adresse):
    """Moins de mots, sans perdre une idée : une idée se dit une fois par page,
    et chaque réponse repliée ne redit pas ce que sa voisine ou le haut de la
    page a dit."""
    chemin, _, requete = adresse.partition("?")
    corps = rendre(chemin, dict(parse_qsl(requete)))[1]
    sans_bulles = re.sub(r'<span class="bulle"[^>]*popover>.*?</span>', " ", corps,
                         flags=re.S)
    lu = re.sub(r"<select\b[^>]*>.*?</select>", " ", sans_bulles, flags=re.S)
    lu = re.sub(r"<pre\b[^>]*>.*?</pre>", " ", lu, flags=re.S)
    lu = _sans_blocs(lu, "div", LIGNE_D_UN_AUTRE_METIER)
    for base in re.findall(r'data-cible="([^"]+)"', lu):
        lu = re.sub(rf'<table id="{base}">.*?</table>', " ", lu, flags=re.S)
    mots = _mots(lu)
    assert mots <= BUDGETS_DEPLIES[adresse], (
        f"{chemin} : {mots} mots tout déplié, {BUDGETS_DEPLIES[adresse]} au plus"
    )


def test_la_page_de_resultats_replie_son_detail():
    """Qui vient de calculer sa pension veut son chiffre, pas une leçon.

    La page alignait sous ses six montants sept sections ouvertes — un
    graphique, neuf tableaux, quatre mille mots —, soit dix écrans de téléphone
    à traverser après le résultat. Tout y est encore, rangé dans des sections
    nommées qu'on ouvre une par une ; ce test tient la discipline, et la même
    borne de mots que le formulaire : les résultats n'ajoutent rien à ce qu'il
    faut traverser.
    """
    mots_max = BUDGETS_DE_LECTURE["/simuler"][0]
    corps = rendre("/simuler", SIMULATION_TEMOIN)[1]
    assert "Résultats" in corps, "la simulation témoin ne calcule rien"

    visible = _hors_depliants(corps)
    mots = len(re.sub(r"<[^>]+>", " ", visible).split())
    assert mots <= mots_max, (
        f"{mots} mots à traverser sur la page de résultats, {mots_max} au plus"
    )
    # Le seul tableau ouvert est un résultat, non un détail : le système 1 au
    # format de l'estimation officielle (action 142, étape 3).
    assert visible.count("<table") == visible.count(
        'class="carte estimation-officielle"'), "un tableau de détail reste ouvert"
    assert visible.count('<figure class="graphique"') == 0, (
        "un graphique reste ouvert"
    )
    # Et le détail est là, replié : six sections, plus lourdes à elles seules
    # que tout ce qui reste ouvert. Il y en avait sept ; celle qui détaillait
    # « du système 1 au système 3, ligne à ligne » est partie avec les variantes
    # « dès la bascule », dont elle expliquait la conversion des droits acquis.
    assert len(re.findall(r'<details class="section"[ >]', corps)) >= 6
    assert len(visible) < len(corps) / 2, (
        "le détail replié pèse moins que ce qui reste ouvert"
    )


#: Les pages assez longues pour avoir un détail à ranger. Trajectoire et
#: Partager n'en sont pas : la première porte un graphique et deux
#: paragraphes, la seconde quatre cartes. Leur imposer trois sections repliées
#: reviendrait à leur demander d'abord d'en écrire le contenu.
@pytest.mark.parametrize("chemin", ["/", "/cas-types", "/cout", "/methode",
                                    "/risque"])
def test_chaque_page_range_son_detail_dans_des_sections(chemin):
    """Replier n'est pas supprimer : ce qui sort du chemin doit y être rangé.

    Une page qui tiendrait son budget de lecture en ayant simplement perdu la
    moitié de son contenu passerait le test précédent. Celui-ci vérifie
    l'autre moitié du marché : le détail est là, dans des sections nommées, et
    il pèse plus que ce qui reste ouvert.
    """
    corps = rendre(chemin, {})[1]
    # Un panneau d'onglet replié est une section nommée qu'on ouvre à la
    # demande, comme un dépliant : la page Cas types en range quatre.
    sections = (len(re.findall(r'<details class="section"[ >]', corps))
                + len(re.findall(r'<div class="panneau"[^>]*\bhidden>', corps)))
    assert sections >= 3, f"{chemin} : {sections} sections repliées"
    visible = _hors_depliants(corps)
    assert len(visible) < len(corps) / 2, (
        f"{chemin} : le détail replié pèse moins que ce qui reste ouvert"
    )
    # Et chaque section porte un titre qui dit ce qu'elle contient : c'est lui
    # qui tient lieu de sommaire.
    for titre in re.findall(r'<details class="section"(?: id="[^"]+")?><summary>(.*?)</summary>',
                            corps):
        assert len(titre.split()) >= 3, f"{chemin} : section mal nommée — {titre}"


def test_la_page_cout_ventile_ce_que_d_autres_caisses_versent():
    """Le poste « transferts » est ventilé par celui qui paie, et la page en tire
    la seule chose que le coefficient ne dit pas : la recette suit le droit."""
    corps = rendre("/cout", {})[1]
    texte = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corps)))
    assert "Ce que d'autres caisses versent" in texte
    assert "Assurance vieillesse des parents au foyer" in texte
    assert "Points Agirc-Arrco des chômeurs" in texte
    assert "Deux de ces recettes financent des droits que les systèmes" in texte
    # Ce qu'un autre cotise au nom de quelqu'un va à son compte : sa recette reste.
    assert "Une cotisation compte, quel que soit celui qui la verse." in texte
    # Le dépliant dit que le coefficient retire les deux qui ne cotisent pour personne, et ce
    # qu'on lirait sans ce retrait, sur deux des systèmes comparés.
    assert "Le coefficient d'équilibre les retire" in texte
    assert re.search(r"la proposition afficherait \d,\d\d en 20\d\d au lieu de \d,\d\d", texte)
    assert "et le système 2" in texte


def test_la_page_cout_dit_au_rythme_de_qui_chaque_cas_type_survit():
    """Les poids de la page Coût, depuis la mortalité différentielle des cas
    types (action 138, étape 7) : les effectifs de chaque génération restent
    ceux de la pyramide de l'INSEE, et chaque cas type y survit, depuis son
    départ, au rythme du vingtile de niveau de vie où son diviseur le range, à
    nombre de décès égal (``cout._survies_alignees``) — ce que fait la
    référence, la seule que la page montre, dont le diviseur suit ce vingtile.
    Chaque variante de la grille du coût qui vit à part (``CasType.mortalite``)
    s'y nomme, avec le cas type dont la table des poids la compte
    (``cas_type_affiche``), sans ligne à elle, et la population qu'elle suit :
    l'inapte et l'ex-invalide, avec le salarié au SMIC, au rythme des inaptes
    et des ex-invalides de la Cnav."""
    from retraite_notionnelle import Parametres
    from retraite_notionnelle.castypes import GRILLE_DU_COUT, cas_type_affiche
    from retraite_notionnelle.config import POPULATION_PAR_NIVEAU_DE_VIE

    corps = rendre("/cout", {})[1]
    section = re.search(r'<details class="section" id="cout-scenarios">.*?</details>',
                        corps, re.S)
    assert section, "la page Coût n'a pas les quatre systèmes comparés"
    texte = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", section.group(0))))
    assert Parametres().population_conversion == POPULATION_PAR_NIVEAU_DE_VIE
    assert ("Les poids sont les effectifs réels de chaque génération, lus dans la "
            "pyramide des âges de l'INSEE. Dans chacune, chaque cas type survit, depuis "
            "son départ, au rythme du vingtile de niveau de vie où son diviseur le "
            "range, à nombre de décès égal : la pyramide garde ses survivants, et seule "
            "change leur répartition entre fortes et faibles pensions.") in texte
    # Ce que la page en dit, variante par variante : une variante de plus qui
    # vivrait à part ferait tomber ce test, et se nommerait.
    poids = "Ce que chaque carrière type pèse dans ces chiffres"
    a_la_cnav = (
        "Le salarié reconnu inapte au travail et le salarié ex-invalide, comptés avec le "
        f"salarié au SMIC dans le dépliant « {poids} », survivent, eux, l'un au rythme "
        "des inaptes de la Cnav, l'autre au rythme de ses ex-invalides.")
    nommees = {
        "smic_carriere_complete~inapte": (
            "smic_carriere_complete", "cnav_inaptitude", a_la_cnav),
        "smic_carriere_complete~ex_invalide": (
            "smic_carriere_complete", "cnav_ex_invalide", a_la_cnav),
    }
    a_part = {cas.code: cas for cas in GRILLE_DU_COUT if cas.mortalite}
    assert set(a_part) == set(nommees)
    tableau = re.search(r'<details class="section" id="cout-poids">.*?</details>', corps, re.S)
    assert tableau and f"<span>{poids}</span>" in tableau.group(0)
    lignes = {html.unescape(ligne) for ligne in
              re.findall(r'<th class="[^"]*" scope="row">(.*?)</th>', tableau.group(0))}
    libelles = {cas.code: cas.libelle for cas in GRILLE_DU_COUT}
    for code, (affiche, population, phrase) in nommees.items():
        assert (cas_type_affiche(code), a_part[code].mortalite) == (affiche, population)
        assert libelles[affiche] in lignes and libelles[code] not in lignes, code
        assert phrase in texte, code


def test_la_page_cout_dit_que_chaque_caisse_se_divise_par_les_tetes_de_ses_cas_types():
    """La colonne « Retraités » de la table des poids de Coût montre, depuis le
    24 octobre 2026, une part des départs : chaque caisse se divise par les
    têtes que la pyramide donne à ses cas types, le poids valant pour chaque
    génération (``castypes.poids_effectifs``, action 138, étape 3). La phrase
    qui présente la table disait encore qu'un cas type pèse les retraités de
    sa caisse ; le modèle refuse désormais de les peser sans ces têtes. Depuis
    le 26 décembre 2026, elle dit aussi que chaque année a son réglage, les
    comptes de la DREES jusqu'à leur dernière année, le COR ensuite, et non
    plus la seule année 2025 (``cout._poids_par_groupe``, action 197)."""
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.cout import _ponderation

    with pytest.raises(ValueError, match="têtes de leurs cas types"):
        _ponderation(None, "effectifs", GRILLE_DU_COUT)
    corps = rendre("/cout", {})[1]
    section = re.search(r'<details class="section" id="cout-poids">.*?</details>', corps, re.S)
    assert section, "la page Coût n'a pas la table des poids"
    texte = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", section.group(0))))
    assert "début de carrière salarié" in texte and "RCI" in texte
    assert "dans le commerce s'il finit avant 2004" in texte
    assert ("effectifs du RCI et de l'Ircantec suivent la DREES jusqu'en 2024, "
            "puis la croissance du COR") in texte
    assert "cumuler Ircantec et Agirc-Arrco" in texte
    assert "points moyens de l'Ircantec" in texte
    assert "pension moyenne de l'Agirc-Arrco" in texte
    assert "dépense commune" in texte and "parts de la DREES" in texte
    assert ("il pèse sa part des départs : les retraités de sa caisse, publiés par la "
            "DREES, divisés par les têtes que la pyramide donne aux cas types de la "
            "caisse, puis réglés chaque année pour que chaque groupe de régimes pèse "
            "ce qu'il coûte cette année-là, selon les comptes de la DREES jusqu'en 2024, "
            "selon le COR ensuite.") in texte
    assert "pèse les retraités de sa caisse" not in texte


def test_la_page_cout_montre_le_bilan_du_compte_de_chaque_systeme():
    """Le bilan du compte à la manière suédoise (action 138, étape 19), après
    la dette que les soldes à venir accumulent : pour chacun des quatre
    systèmes, la durée de rotation, l'actif de cotisation et la dette des
    droits acquis, en part du PIB et en milliards, le ratio d'équilibre et le
    taux de cotisation d'équilibre, tels que la table figée les porte, à la
    dernière année dont le COR publie les réserves ; et ces réserves, et ce
    qu'elles ont rapporté."""
    bilan = _table_figee().bilan_compte
    corps = rendre("/cout", {})[1]
    section = re.search(r'<details class="section" id="cout-bilan-compte">.*?</details>',
                        corps, re.S)
    assert section, "la page Coût n'a pas le bilan du compte"
    assert corps.index(' id="cout-dette"') < section.start()
    tableau = re.search(rf"<caption><span>Le bilan de chaque système fin {bilan.annee}"
                        r".*?</table>", section.group(0), re.S)
    assert tableau, "le bilan du compte n'a pas son tableau"
    lignes = re.findall(r'<tr><th class="" scope="row">(\d)\. .*?</th>(.*?)</tr>',
                        tableau.group(0), re.S)
    assert [numero for numero, _ in lignes] == ["1", "2", "3", "4"]
    for (scenario, _), (_, cellules) in zip(pages.SCENARIOS_COMPARES, lignes):
        systeme = bilan.systemes[scenario]
        valeurs = re.findall(r'<td class="nombre">(.*?)</td>', cellules)
        assert len(valeurs) == 5, scenario
        assert valeurs[0] == f"{g.nombre(systeme.duree_rotation, 1)} ans", scenario
        assert valeurs[1].startswith(
            f"{g.pourcentage(systeme.actif_cotisation, decimales=0)} · "), scenario
        assert valeurs[2].startswith(f"{g.pourcentage(systeme.dette, decimales=0)} · "), scenario
        assert valeurs[3] == g.nombre(systeme.ratio_equilibre, 2), scenario
        assert valeurs[4] == g.pourcentage(systeme.taux_cotisation_equilibre,
                                           decimales=1), scenario
    # Les retours à la ligne de la source, et eux seuls : l'espace fine du
    # pourcentage est un blanc pour ``\s``.
    texte = re.sub(r"[ \n]+", " ", section.group(0))
    actuel = bilan.systemes["actuel"]
    assert f"{g.pourcentage(actuel.reserves, decimales=1)} du PIB" in texte
    assert f"rapporté {g.pourcentage(bilan.rendement, decimales=1)} en {bilan.annee}" in texte


def _table_figee() -> Donnee:
    """La table des agrégats telle que la fabrique l'écrit
    (``data/derive/agregats.json``), ses objets lus aussi en attributs :
    l'attendu des pages qui agrègent, que le lecteur du portage dont elles se
    servent ne fournit pas (note de décision 0005)."""
    from retraite_notionnelle.config import RACINE_DONNEES

    return json.loads((RACINE_DONNEES / "derive" / "agregats.json").read_text(encoding="utf-8"),
                      object_hook=Donnee)


def _ecart_signe(valeur: float, decimales: int) -> str:
    """« +3,0 » ou « -2,5 », sans signe quand l'arrondi tombe sur zéro."""
    texte = g.nombre(abs(valeur), decimales)
    if texte == g.nombre(0.0, decimales):
        return texte
    return ("+" if valeur > 0 else "-") + texte


def test_la_page_cout_donne_les_trois_leviers_de_l_equilibre():
    """Sous le coefficient d'équilibre, les trois leviers qui feraient tomber
    une année juste, à la manière du COR (action 138, étape 3) : rogner la
    pension, relever le taux de prélèvement, reculer l'âge, pour chacun des
    quatre systèmes, aux années ``ANNEES_LEVIERS``, tels que la table figée
    les porte ; une case vide quand nul âge des bornes cherchées n'équilibre
    l'année, et la page dit ces bornes ; et l'ajustement immédiat qui
    équilibrerait en moyenne jusqu'à l'horizon, le « tax gap » du COR, pour
    le système actuel et pour la proposition."""
    leviers = _table_figee().leviers
    fin = leviers.annees[-1]
    assert pages.ANNEES_LEVIERS[-1] == fin
    corps = rendre("/cout", {})[1]
    section = re.search(r'<details class="section" id="cout-equilibre">.*?</details>',
                        corps, re.S)
    assert section, "la page Coût n'a pas la section du coefficient d'équilibre"
    tableau = re.search(r"<caption><span>Ce que chaque levier, seul, devrait faire"
                        r".*?</table>", section.group(0), re.S)
    assert tableau, "les leviers n'ont pas leur tableau"
    entetes = re.findall(r'<th class="[^"]*" scope="col">(.*?)</th>', tableau.group(0))
    assert entetes[1:] == [f"{levier} {annee}" for annee in pages.ANNEES_LEVIERS
                           for levier in ("Pension", "Taux", "Âge")]
    lignes = re.findall(r'<tr><th class="" scope="row">(\d)\. .*?</th>(.*?)</tr>',
                        tableau.group(0), re.S)
    assert [numero for numero, _ in lignes] == ["1", "2", "3", "4"]

    vides = 0
    for (scenario, _), (_, cellules) in zip(pages.SCENARIOS_COMPARES, lignes):
        attendues = []
        for annee in pages.ANNEES_LEVIERS:
            ligne = leviers.systemes[scenario].annuels[str(annee)]
            attendues += _cellules_des_leviers(ligne)
            vides += ligne.age is None
        assert re.findall(r'<td class="nombre">(.*?)</td>', cellules) == attendues, scenario
    # Les retours à la ligne de la source, et eux seuls : l'espace fine est un
    # blanc pour ``\s``.
    texte = re.sub(r"[ \n]+", " ", section.group(0))
    actuel, proposition = (leviers.systemes[scenario].horizons[str(fin)].tax_gap
                           for scenario in ("actuel", "notionnel_liberal"))
    points = "point" + ("s" if abs(100 * actuel) >= 2 else "")
    assert (f"de {leviers.debut} à {fin}, le « tax gap » du COR, vaut "
            f"{_ecart_signe(100 * actuel, 1)}\u202f{points} de taux "
            f"pour le système actuel, {_ecart_signe(100 * proposition, 1)} pour la "
            "proposition") in texte
    bas, haut = leviers.recul
    bornes = (f"aucun âge, de {g.nombre(-bas, 0)} ans plus tôt à {g.nombre(haut, 0)} ans "
              "plus tard, n'équilibrerait l'année")
    assert (bornes in texte) == bool(vides)


def test_la_page_cout_resout_les_leviers_a_l_envers_pour_un_solde_vise():
    """Le solveur inverse (action 138, étape 10 ; registre,
    ``simulateur_aurain``) : au-dessus du tableau des leviers, un sélecteur
    « Solde visé » propose les soldes que la table porte, de deux points de
    PIB de déficit à un d'excédent, l'équilibre compris, et le tableau donne,
    pour le solde choisi, ce que chaque levier, seul, devrait faire, tel que
    la table le fige — un déficit de 1 % du PIB, ici. Sans regard, ou pour un
    solde que la liste n'a pas, c'est l'équilibre. Les liens du sélecteur
    gardent l'année de la cascade, et ceux de la cascade le solde visé."""
    leviers = _table_figee().leviers
    assert leviers.soldes_vises == list(pages.SOLDES_VISES)
    rang_vise = leviers.soldes_vises.index(-0.01)

    def section(regards: dict) -> tuple[str, str]:
        corps = rendre("/cout", regards)[1]
        trouvee = re.search(r'<details class="section" id="cout-equilibre">.*?</details>',
                            corps, re.S)
        assert trouvee, "la page Coût n'a pas la section du coefficient d'équilibre"
        return trouvee.group(0), corps

    def selecteur(html_: str, legende: str) -> str:
        trouve = re.search(rf'<div class="bascule" role="group" aria-label="{legende}">.*?</div>',
                           html_, re.S)
        assert trouve, f"pas de sélecteur « {legende} »"
        return trouve.group(0)

    vise, corps = section({"solde": "-1", "cascade": "2050"})
    choix = selecteur(vise, "Solde visé")
    assert re.findall(r'(?:<a href="[^"]*">|<span class="actif" aria-current="true">)([^<]*)<',
                      choix) == ["-2\u202f%", "-1,5\u202f%", "-1\u202f%", "-0,5\u202f%",
                                 "équilibre", "+0,5\u202f%", "+1\u202f%"]
    assert '<span class="actif" aria-current="true">-1\u202f%</span>' in choix
    liens = re.findall(r'<a href="([^"]*)">', choix)
    assert [dict(parse_qsl(lien.split("#", 1)[1])) for lien in liens] == [
        {"cascade": "2050", "solde": solde} for solde in ("-2", "-1.5", "-0.5", "0", "0.5", "1")]
    for lien in re.findall(r'<a href="([^"]*)">', selecteur(corps, "Année décomposée")):
        assert dict(parse_qsl(lien.split("#", 1)[1]))["solde"] == "-1", lien
    tableau = re.search(r"<caption><span>Ce que chaque levier, seul, devrait faire pour que "
                        r"l&#x27;année finisse sur un déficit de 1\u202f% du PIB.*?</table>",
                        vise, re.S)
    assert tableau, "le tableau des leviers ne vise pas le solde choisi"
    lignes = re.findall(r'<tr><th class="" scope="row">(\d)\. .*?</th>(.*?)</tr>',
                        tableau.group(0), re.S)
    assert [numero for numero, _ in lignes] == ["1", "2", "3", "4"]
    for (scenario, _), (_, cellules) in zip(pages.SCENARIOS_COMPARES, lignes):
        attendues = [cellule for annee in pages.ANNEES_LEVIERS
                     for cellule in _cellules_des_leviers(
                         leviers.systemes[scenario].vises[rang_vise][str(annee)])]
        assert re.findall(r'<td class="nombre">(.*?)</td>', cellules) == attendues, scenario
    for regards in ({}, {"solde": "-0.7"}, {"solde": "un"}):
        equilibre, _ = section(regards)
        assert ('<span class="actif" aria-current="true">équilibre</span>'
                in selecteur(equilibre, "Solde visé")), regards
        assert re.search(r"<caption><span>Ce que chaque levier, seul, devrait faire pour que "
                         r"l&#x27;année tombe juste", equilibre), regards


def _cellules_des_leviers(ligne) -> list[str]:
    """Les trois cellules d'un système une année, comme la page les écrit :
    la pension en pour cent, le taux en points, l'âge en années, ou un tiret
    quand nul recul des bornes n'y suffit."""
    def unite(valeur: float, mot: str) -> str:
        return mot + ("s" if abs(valeur) >= 2 else "")

    points = 100 * ligne.prelevement
    return [
        f"{_ecart_signe(100 * ligne.pension, 0)}\u202f%",
        f"{_ecart_signe(points, 1)}\u202f{unite(points, 'point')}",
        "—" if ligne.age is None else f"{_ecart_signe(ligne.age, 1)}\u202f{unite(ligne.age, 'an')}",
    ]


def test_la_page_cout_dit_ce_que_chaque_ministere_verse_au_compte_pensions():
    """La figure 3B du jaune « Pensions » du PLF 2027, que le document trace
    sans en imprimer une valeur, se lit dans le dépliant des ressources :
    dix-sept ministères, du plus au moins versé, chacun tel que le fichier
    certifié le porte, et sous le dixième de point, ce que le tracé permet
    d'en dire (action 159, étape 8). Seul le portage calcule sur le paquet
    (note de décision 0005) : l'attendu se calcule ici, sur les parts que la
    fabrique y écrit, dans l'ordre d'addition du portage."""
    racine = Path(__file__).resolve().parents[1]
    paquet = json.loads((racine / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    parts: dict[str, dict[str, float]] = {}
    for cle, valeur in paquet["credits_ministeres"]["parts"].items():
        code, nom = cle.split("|")
        parts.setdefault(code, {})[nom] = valeur

    def contribution(code: str) -> float:
        """La contribution employeur : T2 et T3 CAS, depuis zéro."""
        return 0.0 + parts[code]["t2_cas"] + parts[code].get("t3_cas", 0.0)

    def au_compte_pensions(code: str) -> float:
        """La contribution, et la retenue des fonctionnaires."""
        return contribution(code) + parts[code]["cotisations_salariales"]

    ordre = sorted(parts, key=lambda code: (-au_compte_pensions(code), code))
    jumeau = module("credits-ministeres").CreditsMinisteres(
        {"credits_ministeres": paquet["credits_ministeres"]})
    assert list(jumeau.ministeres) == ordre
    for code in ordre:
        assert jumeau.au_compte_pensions(code) == au_compte_pensions(code), code

    corps = rendre("/cout", {})[1]
    tableau = re.search(r"<table><caption><span>Part des crédits de chaque ministère, "
                        r"projet de loi de finances pour 2027</span>.*?</table>", corps, re.S)
    assert tableau, "le dépliant des ressources n'a pas le tableau des ministères"
    lignes = re.findall(r'<tr><th class="" scope="row">(.*?)</th>(.*?)</tr>',
                        tableau.group(0), re.S)
    assert len(lignes) == 17
    assert [nom for nom, _ in lignes[:2]] == ["Éducation nationale", "Intérieur"]

    def part(valeur):
        return (f"&lt; {g.pourcentage(0.001, decimales=1)}" if valeur < 0.001
                else g.pourcentage(valeur, decimales=1))

    for code, (_, cellules) in zip(ordre, lignes):
        assert re.findall(r'<td class="nombre">(.*?)</td>', cellules) == [
            part(contribution(code)),
            part(parts[code]["cotisations_salariales"]),
            part(au_compte_pensions(code)),
            part(parts[code]["reste_personnel"]),
        ], code
    # Les deux derniers ministères ne versent pas un dixième de point : la note
    # de la figure dit « moins de 1 % ».
    assert all(cellules.count("&lt;") >= 2 for _, cellules in lignes[-2:])
    texte = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corps)))
    # L'espace fine du pourcentage est une espace pour ``\s`` : la phrase se
    # compare espaces confondues.
    t3 = " ".join(g.pourcentage(parts["enseignement_superieur"]["t3_cas"],
                                decimales=1).split())
    assert (f"La contribution de l'Enseignement supérieur compte les {t3} de ses crédits "
            "que ses opérateurs versent") in texte


def test_les_parts_de_l_impot_et_la_depense_du_cor_se_calculent(contexte):
    """Trois chiffres de la page Coût étaient écrits en dur, et deux avaient
    vieilli : « 38 % » des impôts affectés pour le fonds de solidarité
    vieillesse, lu pour 2024 dans les recettes du fonds, quand ses versements
    de 2025 en font moins du tiers ; « 27 % » des ressources de 2024 pour les
    trois postes que la proposition ne reconduit pas, quand le compte en donne
    28 ; « quelque 420 milliards » pour la dépense du COR. Ils se calculent sur
    le compte, et la page écrit ce qu'il dit. Elle ne dit plus que la
    compensation des allègements n'apparaît pas au compte de la retraite : le
    COR l'y range (rapport annuel de 2026, tableau 2.2).
    """
    from retraite_notionnelle.donnees.equilibre import POSTES_TRANSFERTS

    def plat(texte):
        return " ".join(html.unescape(texte).split())

    comptes, portage = contexte.comptes(), site().contexte.comptes()
    texte = plat(re.sub(r"<[^>]+>", " ", rendre("/cout", {})[1]))

    ventilee = comptes.derniere_annee_ventilee
    fin = min([ventilee] + [comptes.transferts[poste.code].derniere_annee
                            for poste in POSTES_TRANSFERTS
                            if poste.organisme == "solidarite"])
    part = (portage.transfert_part_ressources("solidarite", fin)
            / comptes.part("impots_et_taxes", fin))
    phrase = plat(f"En {fin}, ce que ce fonds verse aux régimes en vaut "
                  f"{g.pourcentage(part, decimales=0)}.")
    # Deux fois : sous le tableau des postes, et dans la carte « Qui paie ? ».
    assert texte.count(phrase) == 2, phrase

    trois = sum(comptes.part(code, ventilee) for code in (
        "contribution_equilibre_etat", "subventions_equilibre", "impots_et_taxes"))
    assert plat(f"Trois postes : {g.pourcentage(trois, decimales=0)} des "
                f"ressources en {ventilee}") in texte

    derniere = contexte.depenses().derniere_annee
    cor = comptes.depense(derniere) * comptes.pib(derniere)
    assert plat(f"publie le Conseil d'orientation des retraites, "
                f"{pages.milliards(cor, 1)} la même année") in texte

    for perime in ("38 % en financent", "plus du tiers finance",
                   "quelque 420 milliards", "n'apparaît pas au compte de la retraite"):
        assert perime not in texte, perime


def test_la_page_cout_tient_en_deux_graphiques_et_sans_tableau_ouvert():
    """Le temps du lecteur n'est pas gratuit, et cette page le dépensait.

    Elle portait sept graphiques et neuf tableaux dépliés, huit mille mots à
    traverser avant d'atteindre un résultat. Ce qu'elle doit pouvoir justifier
    est toujours là — rien n'a été retiré —, mais replié, et les trois tracés
    qui suivaient la même grandeur sur trois fenêtres n'en font plus qu'un.

    Les bornes sont larges à dessein : elles n'interdisent pas d'écrire, elles
    interdisent de revenir à une page qu'on ne lit pas.
    """
    corps = rendre("/cout", {})[1]
    visible = _hors_depliants(corps)

    traces = visible.count('<figure class="graphique"')
    assert traces <= 2, f"{traces} graphiques ouverts sur la page Coût"
    # Et les deux schémas de Sankey de la carte des flux : une seule année,
    # deux systèmes, et ce qu'aucune courbe ne montre — qui paie quoi.
    assert visible.count('<figure class="sankey"') == 2
    assert visible.count("<table") == 0, (
        "un tableau déplié sur la page Coût : les chiffres se rangent sous le "
        "graphique qu'ils décrivent, ou dans une section repliée"
    )
    # La même borne que `BUDGETS_DE_LECTURE` : la page en avait deux, 650 ici
    # et 700 là, et la note « Ce que personne n'a cotisé » de l'action 44 a
    # trouvé la page à 650 mots exactement. Une borne, celle du budget.
    mots = len(re.sub(r"<[^>]+>", " ", visible).split())
    assert mots <= BUDGETS_DE_LECTURE["/cout"][0], (
        f"{mots} mots à lire avant d'avoir rien déplié"
    )

    # Et tout le reste est bien là, rangé.
    assert len(re.findall(r'<details class="section"[ >]', corps)) >= 8
    assert corps.count('<figure class="graphique"') > traces


def test_la_page_cout_dit_que_l_equilibre_est_durable():
    """La courbe de la proposition montre un excédent isolé en 2029, que des
    déficits suivent jusqu'en 2051 : l'année dite sous elle est celle d'où le
    solde ne redevient plus négatif, et la phrase le dit, sans quoi le
    lecteur lirait une contradiction entre la courbe et le texte."""
    corps = rendre("/cout", {})[1]
    texte = re.sub(r"<[^>]+>", " ", corps)
    assert re.search(r"les comptes se rééquilibrent durablement en \d{4}", texte)


def test_chaque_carte_de_la_page_cout_porte_sa_question_et_sa_reponse():
    """Une carte sans réponse est un graphique nu : le lecteur doit le lire.

    L'ordre compte autant que la présence — question, réponse, tracé — parce
    que c'est lui qui permet de s'arrêter à la deuxième ligne.
    """
    corps = rendre("/cout", {})[1]
    cartes = re.findall(r'<section class="cle"[^>]*>(.*?)</section>', corps, re.S)
    assert len(cartes) == 3, f"{len(cartes)} cartes, trois attendues"
    for carte in cartes:
        titre = re.match(r"<h2>(.*?)</h2>", carte, re.S)
        assert titre, carte[:80]
        assert titre.group(1).endswith("?"), (
            f"une carte ne pose pas de question : {titre.group(1)}"
        )
        reponse = re.search(r'<p class="reponse">(.*?)</p>', carte, re.S)
        assert reponse and len(reponse.group(1).split()) >= 15, (
            "la réponse doit tenir seule, sans le graphique"
        )
        assert carte.index('class="reponse"') < carte.index("<figure"), (
            "la réponse vient avant le tracé : c'est ce qui permet de s'arrêter"
        )
        assert '<p class="source">' in carte, (
            "une carte qui se partage hors du site doit porter sa source"
        )
        assert '<button type="button" class="partager">' in carte, (
            "une carte doit pouvoir sortir du site en image"
        )


# -- le schéma de Sankey --------------------------------------------------------


def _caisses_d_essai() -> tuple[g.CaisseSankey, ...]:
    """Deux caisses dont le compte tombe juste : un déficit, puis un passage."""
    n = g.NoeudSankey
    return (
        g.CaisseSankey(
            "Caisse", 100.0, "100",
            (n("A", 60.0, "60", "var(--serie-5)"),
             n("B & <C>", 30.0, "30", "var(--serie-6)"),
             n("Manque", 10.0, "10", "var(--manque)")),
            (n("X", 90.0, "90", "var(--serie-2)"), n("Y", 10.0, "10", "var(--serie-4)")),
        ),
        g.CaisseSankey("Seconde", 20.0, "20", (n("D", 20.0, "20", "var(--serie-7)"),),
                       (n("Z", 20.0, "20", "var(--serie-3)"),)),
    )


def _rubans_sankey(html: str) -> list[tuple[float, float, float, float, float, float]]:
    """Chaque ruban d'un schéma : abscisse, haut et bas à son départ, puis à son arrivée.

    Le tracé est ``M x1 h1 C … x2 h2 L x2 b2 C … x1 b1 Z`` : ses bords se
    lisent aux positions fixes de ses nombres.
    """
    rubans = []
    for trace in re.findall(r'<path class="ruban" fill="[^"]+" d="([^"]+)"/>', html):
        v = [float(x) for x in re.findall(r"-?\d+\.\d", trace)]
        rubans.append((v[0], v[1], v[15], v[6], v[7], v[9]))
    return rubans


def test_un_schema_de_sankey_remplit_exactement_ses_caisses():
    """Le compte tombe juste, et le dessin le montre : les rubans qui entrent
    dans une caisse la couvrent de haut en bas, bord à bord, sans se chevaucher,
    et ceux qui en sortent aussi. Chaque ruban garde son épaisseur d'un bout à
    l'autre, et cette épaisseur est son montant à l'échelle."""
    echelle = 2.0
    html = g.sankey("Essai", "Un essai", _caisses_d_essai(), echelle)
    caisses = [(float(y), float(h)) for y, h in re.findall(
        r'<rect class="noeud caisse" x="[^"]+" y="([^"]+)" width="[^"]+" height="([^"]+)"/>',
        html)]
    assert len(caisses) == 2
    rubans = _rubans_sankey(html)
    assert len(rubans) == 3 + 2 + 1 + 1
    entree = g.X_CAISSE_SANKEY
    sortie = g.X_CAISSE_SANKEY + g.LARGEUR_NOEUD_SANKEY
    for (haut, hauteur), caisse in zip(caisses, _caisses_d_essai()):
        assert hauteur == pytest.approx(caisse.valeur * echelle)
        for bords in (
            # Le bord droit des rubans qui entrent, le bord gauche de ceux qui sortent.
            sorted((h2, b2) for x1, h1, b1, x2, h2, b2 in rubans
                   if x2 == entree and haut <= h2 < haut + hauteur),
            sorted((h1, b1) for x1, h1, b1, x2, h2, b2 in rubans
                   if x1 == sortie and haut <= h1 < haut + hauteur),
        ):
            assert bords[0][0] == pytest.approx(haut)
            for (_, bas), (suivant, _) in zip(bords, bords[1:]):
                assert suivant == pytest.approx(bas, abs=0.11)
            assert bords[-1][1] == pytest.approx(haut + hauteur, abs=0.11)
    epaisseurs = sorted(round(b1 - h1, 1) for _, h1, b1, _, h2, b2 in rubans)
    assert epaisseurs == sorted(round(b2 - h2, 1) for _, h1, b1, _, h2, b2 in rubans)
    attendues = [noeud.valeur * echelle for caisse in _caisses_d_essai()
                 for noeud in caisse.sources + caisse.usages]
    assert epaisseurs == sorted(attendues)


def test_un_schema_de_sankey_ne_superpose_aucune_etiquette():
    """Les nœuds minuscules sont ceux où deux étiquettes se chevaucheraient :
    l'écart entre deux nœuds d'une colonne est fait pour en loger deux, et le
    cadre descend assez bas pour loger la dernière."""
    n = g.NoeudSankey
    minuscules = tuple(n(f"N{rang}", 0.01, "0,0", "var(--serie-5)") for rang in range(4))
    caisse = g.CaisseSankey("Caisse", 0.04, "0,0", minuscules,
                            (n("U", 0.04, "0,0", "var(--serie-2)"),))
    html = g.sankey("Essai", "Un essai", (caisse,), 1.0)
    noms = [float(y) for y in re.findall(
        r'<text class="nom" x="[^"]+" y="([^"]+)" text-anchor="end">', html)]
    assert len(noms) == 4
    for haut, bas in zip(noms, noms[1:]):
        # Deux lignes de treize unités, plus de quoi respirer.
        assert bas - haut >= g.ECART_NOEUDS_SANKEY >= 30
    hauteur = float(re.search(r'viewBox="0 0 \d+ (\d+)"', html).group(1))
    montants = [float(y) for y in re.findall(r'<text class="montant" x="[^"]+" y="([^"]+)"', html)]
    assert max(montants) + 4 <= hauteur


def test_un_schema_de_sankey_se_lit_aussi_en_tableau():
    """Un schéma est une image : chacun de ses rubans est redit dans le tableau
    replié dessous, de qui à qui et combien, et le texte est échappé partout."""
    html = g.sankey("Essai", "Un essai", _caisses_d_essai(), 1.0,
                    ("D'où", "Où"))
    assert html.startswith('<figure class="sankey" aria-label="Essai">')
    assert "<figcaption>Un essai</figcaption>" in html
    tableau = html[html.index('<details class="donnees-sankey">'):]
    assert "(7 lignes)" in tableau
    lignes = re.findall(
        r'<tr><th class="" scope="row">(.*?)</th><td class="">(.*?)</td>'
        r'<td class="nombre">(.*?)</td></tr>', tableau)
    assert lignes == [
        ("A", "Caisse", "60"), ("B &amp; &lt;C&gt;", "Caisse", "30"),
        ("Manque", "Caisse", "10"), ("Caisse", "X", "90"), ("Caisse", "Y", "10"),
        ("D", "Seconde", "20"), ("Seconde", "Z", "20"),
    ]
    assert "B & <C>" not in html and html.count("B &amp; &lt;C&gt;") == 2
    # Les titres de colonne ne se posent qu'une fois, au-dessus de la première caisse.
    assert html.count('class="colonne"') == 2
    assert g.sankey("Rien", "Rien", (), 1.0) == ""


def test_deux_schemas_comparés_partagent_leur_echelle():
    """Le plus gros prend toute la hauteur prévue ; l'autre, la sienne à la
    même échelle — sans quoi un système deux fois plus petit paraîtrait aussi
    gros."""
    echelle = g.echelle_sankey(400.0, 200.0)
    assert echelle * 400.0 == pytest.approx(g.HAUTEUR_SANKEY)
    assert g.echelle_sankey() == 0.0 and g.echelle_sankey(0.0) == 0.0


def test_la_carte_des_flux_dessine_le_compte_de_la_bascule(contexte):
    """Qui paie quoi, dans les deux systèmes, sur le compte même du tableau
    poste par poste — et à la même échelle.

    Chaque caisse tombe juste : ses payeurs, déficit compris, somment à ce
    qu'elle brasse, et ses usages aussi. Le système actuel encaisse l'impôt ;
    le régime unique de la proposition ne l'encaisse pas, et l'impôt paie à
    part la garantie vieillesse, comme le pilier capitalisé est placé à part.
    Par défaut, l'année est celle de la bascule.
    """
    bilan = pages._compte_flux(site().contexte, contexte.base.annee_bascule)
    ligne = bilan.ligne
    caisses = {s: pages._caisse_flux(ligne, bilan.pib, s, s, "Cotisations")
               for s in ("actuel", "notionnel_liberal")}
    for systeme, caisse in caisses.items():
        # Au dix-millième : les parts que le COR publie, arrondies, ne somment
        # pas tout à fait à un — la tolérance de `test_cout.py`, pour la même
        # raison. Un millième de milliard, que le dessin ne peut pas montrer.
        assert sum(n.valeur for n in caisse.sources) == pytest.approx(
            caisse.valeur, rel=1e-4)
        assert sum(n.valeur for n in caisse.usages) == pytest.approx(caisse.valeur)
        assert caisse.valeur == pytest.approx(
            max(ligne.ressources_de(systeme), ligne.depense(systeme)))
    sources = {s: {n.libelle for n in c.sources} for s, c in caisses.items()}
    assert "Impôts" in sources["actuel"]
    assert "Impôts" not in sources["notionnel_liberal"]
    # Une TVA à taux unique entrerait au régime unique sous son nom, et elle
    # seule des impôts ; la proposition ne réforme plus la TVA depuis le
    # 24 septembre 2026. Une recette hors du travail y entre, sous son nom : son
    # point de taxe sur la valeur du terrain (décision 81). La part de TVA qui va
    # aujourd'hui à l'Agirc-Arrco est coupée dès la bascule (décision 155).
    assert ("TVA" in sources["notionnel_liberal"]) == (contexte.base.taux_tva_liberal > 0.0)
    assert "Taxe sur le terrain" in sources["notionnel_liberal"]
    assert "Taxe sur le terrain" not in sources["actuel"]
    assert {n.libelle for n in caisses["actuel"].usages} >= {"Pensions de réversion"}

    corps = rendre("/cout", {})[1]
    carte = re.search(r'<section class="cle" id="cout-flux".*?</section>', corps, re.S)
    assert carte, "la carte des flux a disparu de la page Coût"
    schemas = re.findall(r'<figure class="sankey".*?</figure>', carte.group(0), re.S)
    assert len(schemas) == 2
    assert "Budget de l&#x27;État" in schemas[1] and "Pilier capitalisé" in schemas[1]
    assert "Budget de l&#x27;État" not in schemas[0]
    # La même échelle : les deux caisses de répartition sont dans le rapport de
    # ce qu'elles brassent.
    hauteurs = [float(re.search(r'<rect class="noeud caisse"[^>]*height="([^"]+)"',
                                schema).group(1)) for schema in schemas]
    assert hauteurs[0] / hauteurs[1] == pytest.approx(
        caisses["actuel"].valeur / caisses["notionnel_liberal"].valeur, rel=2e-3)
    # Le solde n'est pas caché : un déficit est un payeur, un excédent un
    # usage, et la réponse chiffre l'un ou l'autre.
    solde = ligne.solde("notionnel_liberal") * bilan.pib
    verbe = "placerait" if solde >= 0 else "emprunterait"
    # Les blancs de la source sont repliés, mais pas les espaces fines des
    # montants : `\s` les attraperait aussi.
    assert f"{verbe} {_milliards_flux(abs(solde))}" in html.unescape(
        re.sub(r"[ \t\n]+", " ", carte.group(0)))


def test_le_pilier_ne_collecte_que_chez_ceux_dont_toutes_les_caisses_sont_au_compte(contexte):
    """Les 5 % épargnés commencent quand la cotisation passe à 18 % (décision
    156) : en 2026 pour les fonctionnaires et les agriculteurs, en 2030 pour les
    salariés du privé. Les schémas, le tableau poste par poste et la trajectoire
    du pilier en faisaient verser 80 Md€ dès 2026, comme si tous y étaient.

    À la main : la grille compte 14,7 % de cotisants hors du privé, des
    indépendants et des contractuels (fonctionnaires 5,1 et 6,6, militaires 1,0,
    exploitants 1,3, gaziers 0,4, cheminots 0,3) ; 5 % de leur part d'une
    assiette de 43 % du PIB, c'est au plus 0,31 point, 9,4 Md€. En 2030 les
    salariés du privé entrent, et seuls les artisans, les libéraux et les
    contractuels manquent, 17,7 % des cotisants : au moins 1,7 point."""
    taux = contexte.base.taux_capitalisation_obligatoire
    parts = {annee: pages._compte_flux(site().contexte, annee).capitalise
             for annee in (2026, 2030, 2050, 2060)}
    assert 0.0020 < parts[2026] < 0.147 * taux * 0.43
    assert 0.0165 < parts[2030] < 0.84 * taux * 0.44
    assert parts[2060] > parts[2050], "les contractuels y entrent avec l'Ircantec, en 2055"

    corps = html.unescape(rendre("/cout", {})[1])
    pib = pages._pib_de_conversion(site().contexte.comptes(), 2026)
    attendu = _milliards_flux(parts[2026] * pib)
    assert ["Capitalisation 5\u202f%", "Pilier capitalisé", attendu] in _cellules(corps)
    memoire = next(ligne for ligne in _cellules(corps)
                   if ligne and ligne[0].startswith("Pour mémoire, hors du système : pilier"))
    assert memoire[4] == pages.milliards(parts[2026] * pib, 1)
    # Et la trajectoire du pilier, à ses deux parts, obligatoire et volontaire.
    bloc = _bloc(corps, "Le pilier de tous les cotisants", "</table>")
    versements = {int(ligne[0]): float(ligne[1].split("\u202f")[0].replace(" ", ""))
                  for ligne in _cellules(bloc) if ligne and ligne[0].isdigit()}
    annuel = site().contexte.cout().avenir.annee(2026)
    assert versements[2026] == pytest.approx(
        2 * parts[2026] * annuel.pib * annuel.coefficient_constants / 1000, abs=0.6)
    assert versements[2030] > 5 * versements[2026]


def _milliards_flux(meur: float) -> str:
    return g.nombre(meur / 1000, 0 if meur >= 10_000 else 1) + "\u202fMd\u202f\u20ac"


def test_les_schemas_offrent_les_annees_de_la_cascade_a_compter_de_la_bascule(contexte):
    """Comme la cascade, mais jamais avant la bascule : la proposition n'y est
    pas encore appliquée, et son schéma serait celui du système actuel sous un
    autre nom. Une année qu'on ne propose pas retombe sur la première, sans
    erreur — une adresse partagée doit afficher les schémas."""
    solde = site().contexte.cout().solde
    obs, fin = solde.derniere_annee_observee, solde.derniere_annee
    bascule = contexte.base.annee_bascule
    assert bascule > obs, "le témoin suppose une bascule postérieure à l'année mesurée"
    offertes = pages._annees_flux(solde, bascule)
    assert offertes == [a for a in pages._annees_cascade(solde, bascule) if a >= bascule]
    assert offertes[0] == bascule and offertes[-1] == fin and obs not in offertes
    # Une bascule déjà passée : l'année mesurée ouvre la liste, comme celle de
    # la cascade ; une bascule à l'horizon : l'horizon seul.
    assert pages._annees_flux(solde, obs - 5)[0] == obs
    assert pages._annees_flux(solde, fin) == [fin]
    for demandee, attendue in (("", bascule), ("2070", 2070), (str(obs), bascule),
                               ("2035", bascule), ("deux mille", bascule),
                               ('"><script>', bascule)):
        assert pages._annee_flux(solde, bascule, {"flux": demandee}) == attendue, demandee
    assert pages._annee_flux(solde, bascule, None) == bascule


def test_chaque_annee_des_schemas_tombe_juste(contexte):
    """Pour toutes les années offertes, chaque caisse brasse ce qu'elle reçoit
    et ce qu'elle verse. La garantie de l'année est payée par l'impôt et, de
    plus en plus, par ce que les successions en rendent : les deux somment à
    la garantie, et la part des successions croît avec les années."""
    solde = site().contexte.cout().solde
    bascule = contexte.base.annee_bascule
    reprises = []
    for annee in pages._annees_flux(solde, bascule):
        compte = pages._compte_flux(site().contexte, annee)
        for systeme in ("actuel", "notionnel_liberal"):
            caisse = pages._caisse_flux(compte.ligne, compte.pib, systeme, systeme, "C")
            assert sum(n.valeur for n in caisse.sources) == pytest.approx(
                caisse.valeur, rel=1e-4), (annee, systeme)
            assert sum(n.valeur for n in caisse.usages) == pytest.approx(
                caisse.valeur), (annee, systeme)
        assert 0.0 <= compte.reprises < compte.garantie, annee
        assert compte.garantie == pytest.approx(
            compte.ligne.postes_depenses("notionnel_liberal")["garantie_vieillesse"])
        # Les milliards suivent la règle du site entier, et nulle autre.
        assert compte.pib == pages._pib_de_conversion(site().contexte.comptes(), annee)
        reprises.append(compte.reprises / compte.garantie)
    assert reprises[-1] > reprises[0], "les successions rendent plus à l'horizon"


def test_l_annee_des_schemas_se_choisit_et_garde_celle_de_la_cascade(contexte):
    """``flux`` pose l'année des schémas ; les deux sélecteurs de la page se
    gardent l'un l'autre ; le tableau poste par poste reste à la bascule."""
    bascule = contexte.base.annee_bascule
    corps = rendre("/cout", {"flux": "2070", "cascade": "2040"})[1]
    carte = re.search(r'<section class="cle" id="cout-flux".*?</section>', corps, re.S)
    assert carte
    carte = carte.group(0)
    choix = re.search(r'<div class="bascule" role="group" aria-label="Année des '
                      r'schémas">.*?</div>', carte).group(0)
    assert '<span class="actif" aria-current="true">2070</span>' in choix
    liens = re.findall(r'<a href="([^"]+)">(\d{4})</a>', choix)
    assert liens and all(adresse == f"./#cascade=2040&flux={annee}"
                         for adresse, annee in liens), liens
    cascade = re.search(r'<div class="bascule" role="group" aria-label="Année '
                        r'décomposée">.*?</div>', corps).group(0)
    assert '<span class="actif" aria-current="true">2040</span>' in cascade
    assert all(adresse.endswith("&flux=2070") for adresse, _ in
               re.findall(r'<a href="([^"]+)">(\d{4})</a>', cascade))
    texte = html.unescape(re.sub(r"[ \t\n]+", " ", carte))
    assert "Le système actuel, en 2070" in texte and "Notre proposition, en 2070" in texte
    assert "En 2070, le régime unique" in texte and "part du PIB de 2070" in texte
    # En 2070 les successions rendent une part de la garantie : un payeur de plus.
    assert ">Successions</text>" in carte
    # Le tableau poste par poste, lui, reste à l'année de la bascule.
    assert f"Ressources et dépenses du système de retraite en {bascule}," in corps
    # Une valeur qui n'est pas une année offerte ne voyage pas : elle est
    # ramenée, et c'est l'année ramenée que les liens de la cascade portent.
    corps = rendre("/cout", {"flux": '"><script>alert(1)</script>'})[1]
    assert "<script>alert" not in corps
    assert f'<a href="./#cascade=2030&flux={bascule}">2030</a>' in corps


#: La pension moyenne de 2024, toutes pensions comprises, en euros par mois,
#: brute et nette de la CSG, de la CRDS, de la CASA et de la cotisation maladie
#: des complémentaires : le panorama « Les retraités et les retraites » de la
#: DREES, édition 2026, fiche 5, feuille « F05_Tableau 1 compl_bis », cellules
#: O28 et R28, la dernière année publiée (actions 138, étape 3, et 178, étape
#: 2). Le reste, 128 € sur 1 855, est ce que ces prélèvements prennent
#: vraiment à la masse des pensions.
PENSION_MOYENNE_DREES_2024 = (1855, 1727)


def test_le_bilan_de_la_bascule_nomme_ce_qui_depasse_le_taux_unique_et_le_terrain(contexte):
    """Le tableau poste par poste porte, sous les cotisations, ce que versent
    au-delà de 18 % les assurés dont une caisse a encore des réserves (décision
    154), et, sous les impôts et taxes affectés, le point de taxe sur la valeur
    du terrain (décision 81), seul à ce poste : la TVA que l'État verse à
    l'Agirc-Arrco est coupée avec le reste (décision 155). Le système actuel
    n'a ni l'un ni l'autre, et la note qui suit le tableau le dit.

    À la main : sous le plafond, le salarié et son employeur versent 25,83 %
    sans la CEG ni la CET, 7,83 points de plus que 18 %, et un peu moins
    au-dessus ; sur les trois quarts environ d'une assiette de 43 % du PIB, 2
    points de PIB à peu près, moins les allègements."""
    bascule = contexte.base.annee_bascule
    ligne = site().contexte.cout().solde.annee(bascule)
    postes = ligne.postes_ressources("notionnel_liberal")
    assert postes["impots_lvt"] == pytest.approx(0.01305, abs=5e-5)
    assert postes["impots_tva_gardee"] == 0.0
    assert postes["impots_et_taxes"] == pytest.approx(postes["impots_lvt"])
    assert 0.015 < postes["cotisations_au_dela"] < 0.025
    pib = pages._pib_de_conversion(site().contexte.comptes(), bascule)
    corps = rendre("/cout", {})[1]
    section = corps[corps.index('id="cout-postes"'):]
    tableau = html.unescape(re.search(r"<table\b.*?</table>", section, re.S).group(0))
    rangs = {cellules[0]: cellules[1:] for cellules in _cellules(tableau)}
    libelles = list(rangs)
    au_dela = "Dont au-delà du taux unique, une caisse encore à part"
    for code, libelle, dessus, dessous in (
            ("cotisations_au_dela", au_dela, "Cotisations sociales",
             "Contribution d'équilibre de l'État"),
            ("impots_lvt", "Dont taxe sur la valeur du terrain", "Impôts et taxes affectés",
             "Dont branche famille")):
        assert libelle in rangs, f"le bilan de la bascule ne dit pas « {libelle} »"
        assert libelles.index(dessus) < libelles.index(libelle) < libelles.index(dessous)
        # Le système actuel ne les a pas ; la proposition, en milliards.
        assert rangs[libelle][0] == "—"
        assert rangs[libelle][3] == pages.milliards(postes[code] * pib, 1)
    assert "Dont part de TVA gardée aux retraites" not in rangs
    note = section[section.index("Ce que la proposition change, ligne à ligne"):]
    note = " ".join(html.unescape(note[:note.index("</div>")]).split())
    assert "la TVA que l'État verse à l'Agirc-Arrco comprise" in note
    assert "taxe sur la valeur du terrain" in note
    assert ("pour un salarié du privé, c'est en 2030, quand l'Agirc-Arrco n'a plus de réserves"
            in note)
    # Ce que la proposition n'encaisse plus est partagé, hors la CTA seule.
    assert "Elle en garde la part de TVA" not in corps


def test_le_bilan_de_la_bascule_montre_la_depense_nette_a_cote_de_la_brute(contexte):
    """Le tableau poste par poste, bilan de l'année de bascule, dit sous la
    dépense ce qu'il en reste une fois payés les prélèvements sociaux des
    retraités : la même dépense, au taux que la DREES mesure sur toutes les
    pensions en 2024, la dernière année publiée, que le bilan tient ensuite.
    Les deux systèmes paient le même taux, l'hypothèse du site pour la pension
    nette d'une personne (action 138, étape 3)."""
    brute, nette = PENSION_MOYENNE_DREES_2024
    bascule = contexte.base.annee_bascule
    ligne = site().contexte.cout().solde.annee(bascule)
    pib = pages._pib_de_conversion(site().contexte.comptes(), bascule)
    corps = rendre("/cout", {})[1]
    section = corps[corps.index('id="cout-postes"'):]
    tableau = re.search(r"<table\b.*?</table>", section, re.S).group(0)
    assert f"Ressources et dépenses du système de retraite en {bascule}," in tableau
    libelles = [cellules[0] for cellules in _cellules(tableau)]
    rangs = {cellules[0]: cellules[1:] for cellules in _cellules(tableau)}
    libelle = "Pour mémoire, dépenses nettes des prélèvements sociaux des retraités"
    assert libelle in rangs, "le bilan de la bascule ne dit pas la dépense nette"
    # À côté de la brute : sous le total et le solde, que la ligne ne change
    # pas, avant ce que le compte ne porte pas.
    assert libelles.index(libelle) > libelles.index("Total des dépenses")
    attendu = []
    for systeme in pages.SYSTEMES_BILAN:
        depense = ligne.depense(systeme) * nette / brute
        attendu += [pages.milliards(depense * pib, 1), g.pourcentage(depense, False, 2),
                    g.pourcentage(nette / brute, False, 1)]
    assert rangs[libelle] == attendu


def test_la_masse_nette_des_sources_est_au_taux_de_l_annee(contexte):
    """« Et en BRUT, des deux côtés » chiffrait la masse nette au taux plein,
    9,1 %, « au plus » : une borne, et dans le mauvais sens, le taux plein
    donnant la plus petite des nettes. La page dit celle du bilan, au taux que
    la DREES mesure, exonérations et taux réduits compris : 128 € de
    prélèvements sur 1 855 € de pension moyenne en 2024, la dernière année
    publiée, celle aussi de la masse (actions 138, étape 3, et 178, étape
    2)."""
    brute, nette = PENSION_MOYENNE_DREES_2024
    depenses = contexte.depenses()
    annee = min(depenses.pensions_droits["direct"].derniere_annee, depenses.derniere_annee)
    assert annee == 2024, "le témoin suppose la masse de l'année du dernier taux publié"
    masse = sum(depenses.pensions_droits[c](annee) for c in ("direct", "derive"))
    part = masse / depenses.pib(annee)
    corps = rendre("/cout", {})[1]
    paragraphe = re.search(r"Et en BRUT, des deux côtés\..*?</p>", corps, re.S).group(0)
    # Les blancs de la source sont repliés, mais pas les espaces fines des
    # montants.
    texte = html.unescape(re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", "", paragraphe)))
    assert f"{g.pourcentage(part * nette / brute, False, 2)} du PIB en {annee}" in texte
    assert f"{g.pourcentage(part, False, 2)} en brut" in texte
    assert f"{g.pourcentage(1 - nette / brute, False, 1)}" in texte
    assert f"ce que la DREES mesure en {annee}, et que" in texte
    assert "au plus" not in texte.lower()


def test_chaque_carte_a_publier_part_d_un_bouton_et_non_d_une_capture():
    """La page Partager demandait une capture d'écran ; elle n'en demande plus.

    Les cartes étaient rendues à leur taille réelle dans un cadre qui défilait,
    à charge pour le militant de faire défiler, de capturer et de recadrer une
    image que le site savait composer lui-même. Elles portent maintenant la
    MÊME barre que les graphiques — un seul jeu de classes, un seul code —, et
    chacune emporte le compte et l'adresse.
    """
    corps = rendre("/partager", {})[1]
    cartes = re.findall(r'<figure class="carte">(.*?)</figure>', corps, re.S)
    assert len(cartes) == 6, f"{len(cartes)} cartes, six attendues"
    for carte in cartes:
        assert carte.index("<figcaption>") < carte.index('class="cadre-carte"'), (
            "la légende nomme la carte, et se lit AVANT elle"
        )
        assert '<button type="button" class="partager">' in carte, (
            "une carte à publier doit partir d'un bouton, et non d'une capture"
        )
        assert '<button type="button" class="partager-x">' in carte
        assert g.SIGNATURE in carte and g.ADRESSE_SITE in carte, (
            "une image qui quitte le site doit dire qui l'a faite et où aller"
        )
    assert "captur" not in corps.lower(), (
        "la page invite encore à capturer l'écran : le bouton compose l'image"
    )


def test_partager_porte_deux_cartes_de_constat_lues_aux_donnees():
    """Deux cartes de constat, une information chacune, arrêtées par le
    propriétaire le 9 novembre 2026 (action 189, étape 2).

    La première dit ce que l'État paie en 2026 pour les retraites de la SNCF
    et de la RATP : 3 225,8 et 885,6 M€ de crédits au programme 198 du projet
    de loi de finances, soit 4,1 Md€. Elle ne dit pas que le privé paie pour
    eux : depuis 2025, la Cnav équilibre ces régimes fermés, et l'État la
    rembourse sur son budget (``docs/regimes.md``). La seconde dit l'excédent de
    la caisse des industries électriques et gazières, que la CTA remplit sur
    chaque facture d'électricité et de gaz : 2,2 Md€ estimés par la CRE à la
    fin de 2025 (délibération n° 2026-14). Chacune porte sa source, puisqu'une
    image qui quitte le site n'a plus rien autour d'elle."""
    corps = rendre("/partager", {})[1]
    cartes = {
        _en_clair(nom): _en_clair(carte)
        for nom, carte in re.findall(
            r'<figure class="carte"><figcaption>(.*?)</figcaption>(.*?)</figure>', corps, re.S)
    }
    assert list(cartes) == ["Le plancher", "Le taux", "Le déficit", "La SNCF et la RATP",
                            "Les factures d'énergie", "L'appel au simulateur"]
    regimes = cartes["La SNCF et la RATP"]
    for morceau in ("Les régimes spéciaux", "4,1 milliards d'euros",
                    "C'est ce que vos impôts paient en 2026 pour les retraites de la SNCF "
                    "et de la RATP.",
                    "Crédits de l'État, programme 198 du projet de loi de finances pour 2026."):
        assert morceau in regimes, morceau
    assert "privé" not in regimes
    energie = cartes["Les factures d'énergie"]
    for morceau in ("Sur vos factures d'énergie", "2,2 milliards d'euros",
                    "d'excédent dans une caisse de retraite que vos factures d'électricité "
                    "et de gaz continuent de remplir.",
                    "La caisse des industries électriques et gazières, fin 2025. Source : "
                    "Commission de régulation de l'énergie, délibération n° 2026-14."):
        assert morceau in energie, morceau
    assert "Six cartes, prêtes à publier." in _en_clair(corps)
    description = module("pages").DESCRIPTIONS["/partager"]
    assert "la SNCF et la RATP" in description and "les factures d'énergie" in description


def _en_clair(fragment: str) -> str:
    """Le texte d'un fragment de page, sans balises ni espaces typographiques."""
    texte = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    return " ".join(texte.replace(" ", " ").replace(" ", " ").split())


def test_la_barre_de_partage_n_est_ecrite_qu_une_fois():
    """Deux endroits partagent — la carte d'un graphique, la carte à publier —
    et ils ne doivent pas diverger. Le gabarit n'en écrit qu'une, et les deux
    pages la reprennent telle quelle."""
    barre = g.barre_partage()
    for chemin in ("/cout", "/partager"):
        corps = rendre(chemin, {})[1]
        assert barre in corps, f"{chemin} écrit sa propre barre de partage"
    # Deux gestes, et pas un de plus : le troisième bouton demandait de choisir
    # avant d'agir, et laissait chacun des trois incomplet.
    assert barre.count("<button") == 2, barre


@pytest.mark.parametrize("chemin", ["/cout", "/avantages"])
def test_une_carte_a_trace_porte_sa_barre_de_partage_a_toute_largeur(chemin):
    """Sur un téléphone, un graphique se dessine à la largeur de la colonne et sa
    figure porte la classe ``etroit`` : la carte qui le contient ne reconnaissait
    plus son tracé, et perdait sa barre de partage — deux sur trois, sur la page
    Coût, à 360 points (action 174). La barre ne dépend pas de la largeur."""
    barres = {largeur: rendre(chemin, {}, largeur)[1].count('class="partage"')
              for largeur in (None, 360, 920)}
    assert barres[None] > 0, f"{chemin} : aucune carte à tracé"
    assert barres[360] == barres[920] == barres[None], barres


# -- lire un graphique, et le faire sortir en image ----------------------------


def test_un_graphique_porte_de_quoi_se_lire_au_survol():
    """Ce qu'il faut pour retrouver une année depuis une position de pointeur.

    Deux abscisses, et rien d'autre : les VALEURS ne sont pas redites dans le
    SVG. Elles sont déjà dans le tableau de points que la même fonction pose
    juste dessous, mises en forme exactement comme la page les écrit. Les
    réécrire en attribut ferait deux vérités là où il en faut une — et les
    flottants de Python et de JavaScript ne s'écrivent pas pareil, si bien que
    les deux portages divergeraient sur un contenu qu'aucun œil ne lit.
    """
    series = (g.Serie("A", (1.0, 2.0, 3.0), "var(--serie-1)"),)
    html = g.graphique("Un essai", (2000, 2001, 2002), series)

    figure = re.search(r"<figure[^>]*>", html).group(0)
    assert f'data-gauche="{g.nombre_brut(g.MARGE_GAUCHE)}"' in figure
    assert f'data-droite="{g.nombre_brut(g.LARGEUR_TRACE - g.MARGE_DROITE)}"' in figure
    # Focusable : les flèches y parcourent les années, ce qu'une image ne
    # saurait pas faire. Sans rôle ajouté, puisque sa légende est un
    # `<figcaption>` : son rôle implicite, `figure`, est nommé.
    assert 'tabindex="0"' in figure and "role=" not in figure
    assert 'aria-label="Un essai"' in figure
    # La place où le script dessine, et celle où il écrit. Vides dans le HTML
    # servi : la page reste lisible sans une ligne de script.
    assert '<g class="survol"></g>' in html
    assert '<div class="lecture" role="status" aria-live="polite" hidden></div>' in html
    assert "Flèches gauche et droite" in html
    # Aucune valeur n'est recopiée hors du tableau de points.
    avant_details = html[:html.index('<details class="donnees-graphique">')]
    assert "data-valeurs" not in avant_details


def test_la_precision_des_chiffres_se_regle_a_part_de_celle_de_l_axe():
    """Un axe qui gradue de quatre en quatre ne doit pas arrondir les séries.

    C'est tout le sujet du graphique de tête de la page Coût : l'écart entre ce
    qui rentre et ce qui sort vaut un point et demi de PIB, et il disparaîtrait
    si la lecture au survol annonçait « 14 » contre « 13 ».
    """
    series = (g.Serie("A", (14.12, 13.95), "var(--serie-1)"),)
    grossier = g.graphique("Essai", (2024, 2025), series, decimales=0)
    fin = g.graphique("Essai", (2024, 2025), series, decimales=0, decimales_donnees=1)
    assert ">14<" in grossier and ">14,1<" not in grossier
    assert ">14,1<" in fin and ">13,9<" in fin
    # L'axe, lui, n'a pas bougé d'un caractère : seuls les chiffres changent.
    avant = grossier[:grossier.index('<details class="donnees-graphique">')]
    apres = fin[:fin.index('<details class="donnees-graphique">')]
    assert avant == apres


def test_le_script_du_site_sait_lire_et_exporter_un_graphique():
    """Le comportement vit dans ``index.html``, en écoute déléguée.

    Le gabarit écrit les prises — un bouton, deux abscisses, une zone vide — et
    la page les anime. Rien ne relie les deux que ces noms : ce test les tient
    ensemble, faute de quoi un bouton pourrait rester sans effet sans qu'aucun
    autre contrôle ne s'en aperçoive.
    """
    from pathlib import Path

    page = page_et_routeur()
    # La lecture au survol, au doigt et au clavier.
    assert '.closest("figure.graphique")' in page
    assert "dataset.gauche" in page and "dataset.droite" in page
    assert '"pointermove"' in page and "ArrowLeft" in page
    # Les chiffres viennent du tableau de points, et de nulle part ailleurs.
    assert 'nextElementSibling?.querySelector("table")' in page
    # La composition de l'image, et sa signature. Elle sait composer les deux
    # schémas de Sankey d'une carte, chacun à ses proportions.
    assert '.closest("button.partager")' in page
    assert '"figure.graphique, figure.sankey"' in page
    assert "svg.viewBox.baseVal" in page
    assert "toBlob" in page and "navigator.share" in page
    assert "SIGNATURE" in page and "SIGNATURE_SITE" in page
    # Les DEUX gestes de la barre, et le compte rendu qui les suit. Le libellé
    # du bouton ne sert plus d'accusé de réception : il change sous le doigt la
    # cible qu'on vient de toucher.
    assert '.closest("button.partager-x")' in page
    assert '.partage > .etat' in page
    # La signature n'est pas écrite deux fois : elle vient du gabarit.
    assert g.SIGNATURE not in page, (
        "la signature est écrite en dur dans index.html — elle doit venir de "
        "gabarit.SIGNATURE, qui la tient de l'édition du site"
    )


def test_la_signature_des_images_nomme_le_compte_et_le_site():
    """Une image qui circule n'a plus de barre d'adresse ni de pied de page.

    Sans ces trois lignes, elle sort du site sans dire d'où elle vient, ni où
    aller la vérifier, et le premier qui la republie en devient la source.
    """
    # Le compte est celui du parti sur X, tel que son site le donne
    # (partiliberalfrancais.fr, lien « Twitter » de l'en-tête : x.com/pliberalfr).
    # « @pliberal », signé de septembre au 28 octobre 2026, n'était pas ce
    # compte.
    assert g.SIGNATURE == "@pliberalfr"
    assert "libéral" in g.SIGNATURE_SITE.lower()
    # La description de la page Partager le nomme par la même constante.
    assert g.SIGNATURE in module("pages").DESCRIPTIONS["/partager"]
    # L'adresse est celle du site parent, et non celle de GitHub Pages : c'est
    # là que le lecteur d'un post doit atterrir.
    assert "partiliberalfrancais.fr" in g.ADRESSE_SITE
    assert "://" not in g.ADRESSE_SITE, "une adresse d'image se lit, pas se clique"
    # Elle ne s'écrit qu'à un endroit, l'édition du parti, que la page lit.
    from pathlib import Path

    js = Path(__file__).resolve().parents[1] / "moteur" / "js"
    for ligne in (g.SIGNATURE, g.SIGNATURE_SITE, g.ADRESSE_SITE):
        ecrite = f'"{ligne}"'
        assert [module_js.name for module_js in sorted(js.rglob("*.js"))
                if ecrite in module_js.read_text(encoding="utf-8")] == ["edition.js"], ligne


def _script_du_site() -> str:
    from pathlib import Path

    return page_et_routeur()


def test_le_filigrane_ne_paraît_qu_une_fois_et_traverse_l_image():
    """Une signature posée en pied part au premier recadrage.

    Et recadrer ne demande rien de plus qu'une capture d'écran : le pied d'une
    image republiée est ce qui disparaît le plus facilement, alors que c'est lui
    qui dit d'où elle vient. D'où un filigrane — mais UN SEUL.

    Il a d'abord été une grille, le compte répété soixante-dix fois en diagonale
    sur toute la surface. C'était la réponse littérale à « qu'il ne puisse pas
    être rogné », et c'était invivable : une image couverte de son propre
    filigrane ressemble à une planche de contact, et personne ne republie une
    planche de contact. « Je ne veux le voir apparaître qu'une fois. »

    Une seule marque, donc, et ce test tient les deux conditions qui lui
    permettent quand même de résister : elle est posée sur la DIAGONALE et
    occupe une large part de sa longueur — elle traverse le cadre, au lieu de se
    loger dans un coin qu'on découpe —, et elle reste assez pâle pour qu'on ne
    la voie qu'en la cherchant. Les deux composeurs d'image la posent EN
    DERNIER : posée avant, une aire pleine la recouvrirait.
    """
    page = _script_du_site()
    assert "function filigrane(dessin, largeur, hauteur, couleur)" in page
    corps = page[page.index("function filigrane(dessin"):]
    corps = corps[:corps.index("\n}\n")]

    # Une fois, et une seule. Ni boucle, ni second tracé.
    assert corps.count("fillText(SIGNATURE") == 1, (
        "le filigrane écrit le compte plus d'une fois : il doit paraître une "
        "fois, pas faire une trame"
    )
    assert "for (" not in corps, "une boucle dans le filigrane, c'est une grille"

    # Sur la diagonale, et à l'échelle de l'image : c'est ce qui la fait
    # traverser le cadre au lieu de se loger dans un coin.
    assert "Math.atan2(hauteur, largeur)" in corps, (
        "l'angle doit être celui de la diagonale, qui n'est pas le même pour "
        "une carte de 1200 × 675 et pour l'image d'un graphique"
    )
    part = float(re.search(r"const PART_FILIGRANE = ([\d.]+);", page).group(1))
    assert part >= 2 / 3, (
        f"{part} de la diagonale : trop court pour traverser le cadre, un "
        "recadrage l'emporterait en entier"
    )

    # Assez pâle pour ne se voir qu'en la cherchant : « il faut quelque chose de
    # subtil et discret ». Une lettre de 300 px se remarque plus qu'une de 14 à
    # opacité égale, d'où une borne plus basse que celle de la grille.
    opacite = float(re.search(r"const OPACITE_FILIGRANE = ([\d.]+);", page).group(1))
    assert 0.02 <= opacite <= 0.055, (
        f"{opacite} : sous 2 % le filigrane ne dit plus rien ; au-dessus de "
        "5,5 % une marque de cette taille se lit comme un tampon"
    )

    appels = [m.start() for m in re.finditer(r"^  filigrane\(dessin", page, re.M)]
    assert len(appels) == 2, (
        f"{len(appels)} images composées portent le filigrane, deux attendues — "
        "celle d'un graphique et celle d'une carte à publier"
    )
    for depart in appels:
        assert "toBlob" in page[depart:depart + 600], (
            "le filigrane doit être posé en dernier, juste avant l'export"
        )


# -- le cumul emploi-retraite ---------------------------------------------------

# Ce que le droit fait de chaque pension pendant l'activité exercée après le
# départ, dit par la page de résultats (`cumulEmploiRetraite`, `droitsDuCumul`).
# La retraite complémentaire d'un non-salarié — le RCI, le RCO et le NRCO de
# l'artisan et du commerçant, celle d'une section libérale — suit sa base sans
# toujours en partager le sort : la page la dit à part, avec ce qu'elle perd,
# au lieu de la compter dans la base (action 138, étape 12, notes du 23 et du
# 24 octobre 2026). Les carrières sont celles des témoins de simulation du même
# nom (`scripts/construire_temoins.py`), au profil de leur cas de base, que la
# saisie déduirait sinon du statut.
_CUMUL_ARTISAN_2024 = {
    "profil": "ascendant", "naissance": "1960", "statut": "artisan", "debut": "26",
    "liquidation": "62.25", "emploi_retraite": "2022-08", "emploi_retraite_fin": "2025-02",
    "emploi_retraite_salaire": "0.6",
}
_CUMUL_COMMERCANT_SUSPENDU_2013 = {
    "profil": "ascendant", "naissance": "1952", "statut": "commercant", "debut": "26",
    "liquidation": "61", "emploi_retraite": "2013-08", "emploi_retraite_fin": "2015-02",
}
_CUMUL_ARTISAN_CARRIERE_LONGUE_2028 = {
    "profil": "ascendant", "naissance": "1968", "statut": "artisan", "debut": "17",
    "liquidation": "60", "emploi_retraite": "2029-02", "emploi_retraite_fin": "2032-02",
    "emploi_retraite_salaire": "0.6",
}
_CUMUL_NOTAIRE_CPRN_2025 = {
    "profil": "ascendant", "naissance": "1962", "debut": "26", "metier2_debut": "30",
    "metier2_statut": "notaire", "liquidation": "62.5", "emploi_retraite": "2025-01",
    "emploi_retraite_fin": "2026-07", "emploi_retraite_statut": "notaire",
    "emploi_retraite_salaire": "0.3",
}
_CUMUL_CONTRACTUELLE_IRCANTEC_2020 = {
    "profil": "ascendant", "naissance": "1958", "statut": "contractuel_public", "debut": "26",
    "liquidation": "62.25", "emploi_retraite": "2020-08", "emploi_retraite_fin": "2022-02",
    "emploi_retraite_statut": "contractuel_public",
}
_SECONDE_PENSION_ARTISANE_AU_MINIMUM_2026 = {
    "profil": "ascendant", "naissance": "1960", "sexe": "F", "debut": "20",
    "liquidation": "62.25", "unite_revenu": "moyen", "salaire": "1",
    "emploi_retraite": "2024-01", "emploi_retraite_fin": "2026-01",
    "emploi_retraite_salaire": "0.1", "emploi_retraite_statut": "artisan",
}
_SECONDE_PENSION_COMMERCANT_2025 = {
    "profil": "ascendant", "naissance": "1960", "sexe": "F", "debut": "20",
    "liquidation": "62.25", "unite_revenu": "moyen", "salaire": "1", "emploi_retraite": "2023-02",
    "emploi_retraite_fin": "2025-08", "emploi_retraite_salaire": "0.5",
    "emploi_retraite_statut": "commercant",
}
#: Les complémentaires de l'artisan et du commerçant, une seule pension.
_RCI = {"rci", "rco_artisans", "nric"}


def _texte_du_cumul(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def _note_du_cumul(page, requete: dict) -> tuple[str, list[str]]:
    """Le texte de la note de l'activité après le départ, et celui de chacune
    des périodes qu'elle date, quand elle en date plusieurs."""
    corps = page("/simuler", **requete)
    note = re.search(r'<div class="note"><strong>Vous travaillez après votre départ.*?</div>',
                     corps, re.S)
    assert note, "la page ne dit plus l'activité exercée après le départ"
    return (_texte_du_cumul(note.group(0)),
            [_texte_du_cumul(item) for item in re.findall(r"<li>(.*?)</li>", note.group(0), re.S)])


def _euros_du_cumul(montant: float) -> str:
    """Un montant comme la page l'écrit, ses espaces fines lues comme les autres."""
    return re.sub(r"\s+", " ", g.euros(montant))


def _perte_par_mois(cumul, regimes: set[str], debut: tuple[int, int],
                    fin: tuple[int, int]) -> float:
    """Ce que perdent ces pensions par mois, en moyenne, de ``debut`` à ``fin``
    exclu, (année, mois), d'après les tranches du modèle Python."""
    perte = mois = 0.0
    for tranche in cumul.tranches:
        if debut <= (tranche.debut.annee, tranche.debut.mois) < fin:
            perte += sum(p.reduction for p in tranche.par_regime if p.regime in regimes) \
                * tranche.mois
            mois += tranche.mois
    return perte / mois


def test_la_complementaire_de_l_artisan_est_reduite_comme_sa_base_depuis_juillet_2024(
        page, saisies):
    """Le règlement du RCI ne suspend sa pension qu'avec la base, « pour la même
    durée » (article 27) : quand le dépassement ne fait que réduire la base
    (L. 634-6, depuis 2017), elle est servie entière. Depuis l'arrêté du 19 juin
    2024, en vigueur le 26, la section 3 lui est « applicable » : chacune perd le
    dépassement, 112,85 € par mois en 2024 (note du 23 octobre). La page dit les
    deux périodes et ce que perd chacune des deux pensions ; elle disait « votre
    pension est réduite du dépassement » de leur somme, sur toute l'activité. Le
    seuil, la moitié du plafond : 1 714 € en 2022, 1 932 € en 2024."""
    note, periodes = _note_du_cumul(page, _CUMUL_ARTISAN_2024)
    assert len(periodes) == 2, f"deux périodes attendues, avant et depuis juillet 2024 : {note}"
    avant, depuis = periodes
    cumul = saisies.simuler(_CUMUL_ARTISAN_2024).actuel.cumul
    base = _perte_par_mois(cumul, {"regime_general"}, (2022, 8), (2024, 7))
    assert avant == (
        "d'août 2022 à juin 2024, vos revenus dépassent le seuil de votre régime, "
        f"{_euros_du_cumul(3428 / 2)} par mois en 2022 : votre pension est réduite du "
        f"dépassement, {_euros_du_cumul(base)} par mois en moyenne ; votre retraite "
        "complémentaire vous est servie entière : elle n'est suspendue qu'avec votre "
        "pension de base, que le dépassement ne fait que réduire ;")
    base = _perte_par_mois(cumul, {"regime_general"}, (2024, 7), (2025, 2))
    complementaire = _perte_par_mois(cumul, _RCI, (2024, 7), (2025, 2))
    # Chacune perd le dépassement entier : autant l'une que l'autre.
    assert complementaire == pytest.approx(base)
    assert depuis == (
        "de juillet 2024 à janvier 2025, vos revenus dépassent le seuil de votre régime, "
        f"{_euros_du_cumul(3864 / 2)} par mois en 2024 : votre pension est réduite du "
        f"dépassement, {_euros_du_cumul(base)} par mois en moyenne ; votre retraite "
        f"complémentaire l'est aussi, {_euros_du_cumul(complementaire)} par mois en "
        "moyenne.")


def test_la_complementaire_du_commercant_est_suspendue_avec_sa_base(page):
    """« Lorsque l'assuré est soumis à une suspension dans le régime de base
    [...], le service de la pension de vieillesse complémentaire est suspendu
    pour la même durée » (règlements du RCO et du NRCO de 2009, puis du RCI,
    article 27) : le commerçant parti en 2013, au salaire moyen, perd la sienne
    avec sa base (note du 23 octobre). La page le dit, au lieu de la taire."""
    note, _ = _note_du_cumul(page, _CUMUL_COMMERCANT_SUSPENDU_2013)
    assert ("Le droit en vigueur : vos revenus dépassent le seuil de votre régime, "
            f"{_euros_du_cumul(3086 / 2)} par mois en 2013 : votre pension est suspendue ; "
            "votre retraite complémentaire l'est aussi, pour la même durée.") in note


def test_la_complementaire_d_une_premiere_pension_de_2027_perd_ce_que_la_base_n_absorbe_pas(
        page, saisies):
    """L. 161-22, III, A, de 2027 vise toute pension « de base ou
    complémentaire », la réduction « appliquée, par priorité, sur les pensions
    versées par les régimes de retraite de base » (arrêté du 21 septembre 2026,
    pour le RCI) : avant l'âge légal, l'artisan parti en carrière longue en 2028
    perd toute sa base, et sa complémentaire ce que sa base n'absorbe pas de son
    revenu (note du 23 octobre). La page disait la somme des deux, comme celle
    d'une seule pension."""
    _, periodes = _note_du_cumul(page, _CUMUL_ARTISAN_CARRIERE_LONGUE_2028)
    cumul = saisies.simuler(_CUMUL_ARTISAN_CARRIERE_LONGUE_2028).actuel.cumul
    base = _perte_par_mois(cumul, {"regime_general"}, (2029, 2), (2031, 11))
    complementaire = _perte_par_mois(cumul, _RCI, (2029, 2), (2031, 11))
    assert periodes[0] == (
        "de février 2029 à octobre 2031, avant l'âge légal, votre pension est réduite de "
        f"tout votre revenu d'activité, {_euros_du_cumul(base)} par mois en moyenne ; "
        "votre retraite complémentaire perd ce que votre pension de base n'en absorbe "
        f"pas, {_euros_du_cumul(complementaire)} par mois en moyenne ;")


def test_la_complementaire_est_servie_entiere_quand_la_base_absorbe_la_reduction(
        page, saisies):
    """Le même artisan, à 30 % du salaire moyen : sa base absorbe tout son
    revenu, et sa complémentaire, que la réduction ne touche qu'après la base,
    lui est servie entière (L. 161-22, III, A, de 2027)."""
    requete = {**_CUMUL_ARTISAN_CARRIERE_LONGUE_2028, "emploi_retraite_salaire": "0.3"}
    _, periodes = _note_du_cumul(page, requete)
    cumul = saisies.simuler(requete).actuel.cumul
    assert _perte_par_mois(cumul, _RCI, (2029, 2), (2031, 11)) == 0
    base = _perte_par_mois(cumul, {"regime_general"}, (2029, 2), (2031, 11))
    assert periodes[0] == (
        "de février 2029 à octobre 2031, avant l'âge légal, votre pension est réduite de "
        f"tout votre revenu d'activité, {_euros_du_cumul(base)} par mois en moyenne ; "
        "votre retraite complémentaire vous est servie entière : votre pension de base "
        "absorbe toute la réduction ;")


#: La sous-officière née en 1982, engagée à vingt ans et partie à quarante-cinq
#: ans, en février 2027, avec vingt-cinq ans de services, payée ensuite par un
#: employeur public.
_CUMUL_MILITAIRE_2027 = {
    "profil": "ascendant", "naissance": "1982", "statut": "militaire", "debut": "20",
    "liquidation": "45", "emploi_retraite": "2028-02", "emploi_retraite_fin": "2030-02",
    "emploi_retraite_statut": "contractuel_public",
}


def test_la_page_dit_le_plafond_de_la_pension_militaire_de_2027(page):
    """L. 86 du code des pensions, rédaction du 31 décembre 2025 : devant un
    employeur public, la pension militaire se cumule « dans la limite d'un
    plafond annuel égal à la somme [...] du tiers du montant brut de sa pension
    et de la moitié du minimum fixé au a de l'article L. 17 ». La page le dit
    de la première pension de 2027 comme de celle d'avant, et non plus le
    « seuil de votre régime »."""
    note, _ = _note_du_cumul(page, _CUMUL_MILITAIRE_2027)
    assert "dépassent le tiers de votre pension et la moitié du minimum garanti" in note
    assert "l'excédent est déduit de votre pension" in note
    assert "seuil de votre régime" not in note and "n'a pas encore lu" not in note


@pytest.mark.parametrize("requete", [
    {},
    {"naissance": "1968", "emploi_retraite": "2014-02", "emploi_retraite_fin": "2016-02",
     "emploi_retraite_statut": "salarie_prive_non_cadre"},
], ids=["premiere_pension_de_2027", "premiere_pension_de_2013"])
def test_la_page_dit_que_la_pension_militaire_n_eteint_pas_les_droits(page, requete):
    """L. 84 du code des pensions civiles et militaires de retraite retire au
    titulaire d'une pension militaire les articles qui éteignent les droits de
    l'activité, et L. 161-22-1-2 lui garde, pour une première pension de 2027,
    « la constitution de droits supplémentaires ». La page le lui dit quelle
    que soit la version qui vaut pour sa première pension, `lfss_2026` en 2027
    comme `sans_regle_generale` en 2013, et non la seule phrase générale."""
    note, _ = _note_du_cumul(page, {**_CUMUL_MILITAIRE_2027, **requete})
    assert "votre pension militaire n'éteint pas vos droits" in note


def test_la_page_dit_la_pension_que_le_plafond_du_salarie_ne_compte_pas(page):
    """Le plafond de L. 161-22 compare aux revenus les pensions du régime général, des régimes
    spéciaux et de leurs complémentaires, non celle de l'État (circulaire Cnav 2017/41, point
    2.4.2) : la page le dit à la fonctionnaire devenue salariée, et ne le dit pas à la salariée qui
    n'a que des pensions comptées."""
    requete = {
        "naissance": "1958", "sexe": "F", "statut": "fonctionnaire_etat", "debut": "30",
        "metier2_debut": "46", "metier2_statut": "salarie_prive_non_cadre", "liquidation": "62.25",
        "unite_revenu": "moyen", "salaire": "0.7", "emploi_retraite": "2020-08",
        "emploi_retraite_fin": "2021-01", "emploi_retraite_salaire": "0.9"}
    note, _ = _note_du_cumul(page, requete)
    assert ("vos revenus et vos pensions, hors celle de la fonction publique, dépassent le "
            "plafond") in note, note
    assert "chaque pension de base qui y compte est réduite du dépassement" in note
    note, _ = _note_du_cumul(page, {**requete, "statut": "salarie_prive_non_cadre"})
    assert "vos revenus et vos pensions dépassent le plafond" in note, note
    assert "chaque pension de base est réduite du dépassement" in note


def test_la_page_dit_le_sort_de_la_pension_publique_et_celui_des_autres(page):
    """La pension de l'État et celle du régime général ont chacune leur règle : la page dit les
    deux quand elles diffèrent, chacune avec ce qu'elle perd ; une seule fois le cumul intégral, qui
    vaut pour toutes ; et, de l'activité qui ne relève pas du régime général, qu'elle ne réduit pas
    sa pension."""
    requete = {
        "naissance": "1958", "sexe": "F", "statut": "fonctionnaire_etat", "debut": "30",
        "metier2_debut": "46", "metier2_statut": "salarie_prive_non_cadre", "liquidation": "62.25",
        "unite_revenu": "moyen", "salaire": "0.7", "emploi_retraite": "2020-08",
        "emploi_retraite_fin": "2021-01", "emploi_retraite_salaire": "0.9"}
    note, _ = _note_du_cumul(page, requete)
    assert re.search(
        r"pour votre pension de la fonction publique, vos revenus dépassent le tiers de votre "
        r"pension .* l'excédent est déduit de votre pension, [\d\s]+ € par mois en moyenne ; au "
        r"régime général, vos revenus et vos pensions", note), note
    note, _ = _note_du_cumul(page, {**requete, "emploi_retraite_statut": "fonctionnaire_etat"})
    assert "par mois en moyenne ; votre activité ne réduit pas vos autres pensions de base" in note
    note, _ = _note_du_cumul(page, {**requete, "debut": "20", "emploi_retraite_statut":
                                    "fonctionnaire_etat"})
    assert ("Le droit en vigueur : vous avez liquidé toutes vos pensions et atteint le taux plein : "
            "le cumul est intégral, votre pension est servie entière. ") in note, note


def test_la_page_dit_la_regle_du_marin_qui_travaille_apres_son_depart(page):
    """La pension du marin ne se réduit que d'un emploi public (L. 5552-38 du code des transports),
    et naviguer de nouveau la suspend jusqu'à cinquante-cinq ans (L. 5552-5) : la page le lui dit,
    et non la règle du fonctionnaire ni le plafond du salarié."""
    requete = {
        "naissance": "1962", "statut": "marin", "debut": "18", "liquidation": "52.5",
        "unite_revenu": "moyen", "salaire": "1", "emploi_retraite": "2015-02",
        "emploi_retraite_fin": "2016-01"}
    note, _ = _note_du_cumul(page, {**requete, "emploi_retraite_statut": "salarie_prive_non_cadre"})
    assert ("votre pension de marin ne se réduit que des revenus d'un employeur public : elle vous "
            "est servie entière") in note, note
    note, _ = _note_du_cumul(page, {**requete, "emploi_retraite_statut": "marin"})
    assert ("naviguer de nouveau suspend votre pension de marin jusqu'à cinquante-cinq ans") in note
    note, _ = _note_du_cumul(page, {**requete, "emploi_retraite_statut": "contractuel_public"})
    assert "vos revenus dépassent le tiers de votre pension et la moitié du minimum garanti" in note
    note, _ = _note_du_cumul(page, {
        **requete, "salaire": "0.8", "metier2_debut": "38", "liquidation": "55",
        "metier2_statut": "salarie_prive_non_cadre", "emploi_retraite": "2018-02",
        "emploi_retraite_fin": "2019-01", "emploi_retraite_statut": "contractuel_public"})
    assert ("votre pension de marin rémunère moins de vingt-cinq ans de services : elle se cumule "
            "entièrement, même avec les revenus d'un employeur public") in note, note


def test_la_page_dit_la_regle_du_marin_devenu_salarie_puis_contractuel(page):
    """Chacune de ses deux pensions a la sienne : le tiers pour celle du marin, le plafond du
    salarié pour celle du régime général, qui ne compte pas l'autre."""
    note, _ = _note_du_cumul(page, {
        "naissance": "1958", "statut": "marin", "debut": "30", "metier2_debut": "46",
        "metier2_statut": "salarie_prive_non_cadre", "liquidation": "62", "unite_revenu": "moyen",
        "salaire": "1", "emploi_retraite": "2020-08", "emploi_retraite_fin": "2021-01",
        "emploi_retraite_statut": "contractuel_public"})
    assert re.search(
        r"pour votre pension de marin, vos revenus dépassent le tiers de votre pension .* ; au "
        r"régime général, vos revenus et vos pensions, hors celle des marins,", note), note


def test_la_page_dit_la_nouvelle_pension_d_un_seul_trimestre(page):
    """« 1 trimestre », non « 1 trimestres » : l'activité d'un mois de 2023 en cumul intégral en
    valide un."""
    note, _ = _note_du_cumul(page, {
        "naissance": "1960", "statut": "salarie_prive_non_cadre", "debut": "18",
        "liquidation": "62.5", "unite_revenu": "moyen", "salaire": "0.7",
        "emploi_retraite": "2022-09", "emploi_retraite_fin": "2023-02",
        "emploi_retraite_salaire": "0.9"})
    assert "au régime général — 1 trimestre, au taux plein" in note, note


def test_la_page_dit_la_petite_pension_nouvelle_versee_en_une_fois(page):
    """Sous 157,48 € par an en 2017, la pension du régime des indépendants est « remplacée par un
    versement forfaitaire unique » (R. 351-26 du code de la sécurité sociale) à qui a pris sa
    première retraite avant 2016. Militaire vingt ans, salarié jusqu'en janvier 2017, puis artisan
    six mois, l'assuré ne touche pas une pension de 107 € par an, mais quinze fois ce montant, une
    seule fois, et de même les points de sa complémentaire."""
    note, _ = _note_du_cumul(page, {
        "naissance": "1955", "statut": "militaire", "debut": "20", "metier2_debut": "40",
        "metier2_statut": "salarie_prive_non_cadre", "liquidation": "62",
        "emploi_retraite": "2017-07", "emploi_retraite_fin": "2018-01",
        "emploi_retraite_statut": "artisan"})
    assert re.search(r"Ces droits vous servent, à partir du 1er janvier 2018, [\d\s]+ € en une seule "
                     r"fois au régime .* et [\d\s]+ € en une seule fois à la retraite "
                     r"complémentaire des indépendants, en euros de cette année-là", note), note


def test_la_page_dit_les_mois_de_2023_de_la_premiere_pension_d_avant_2015(page):
    """La salariée née en 1952, partie en 2014 au taux plein et reprise le mois
    suivant chez son dernier employeur, jusqu'en 2024. La loi de 2023 n'entre
    en vigueur que le 1er septembre 2023 (loi n° 2023-270, article 26, XII) :
    ses mois de janvier à août 2023 sont d'une règle à part, et la page n'en
    dit pas pour autant qu'ils ouvrent des droits. Avant 2023, son régime, qui
    la sert déjà, n'ouvre rien ; depuis, le cumul intégral ouvrirait une
    nouvelle pension, mais jamais chez le dernier employeur repris dans les
    six mois (L. 161-22-1, 2°)."""
    note, periodes = _note_du_cumul(page, {
        "naissance": "1952", "debut": "20", "liquidation": "62",
        "emploi_retraite": "2014-03", "emploi_retraite_fin": "2024-03",
        "emploi_retraite_employeur": "dernier"})
    assert "ouvre des droits dans les régimes qui ne vous servent pas encore" not in note
    assert ("De mars 2014 à décembre 2022, votre activité relève du régime qui vous sert "
            "déjà votre pension, définitive : elle n'y ouvre rien.") in note
    assert ("De janvier 2023 à février 2024, votre activité n'ouvre aucun droit : reprise "
            "chez votre dernier employeur moins de six mois après votre pension, elle n'en "
            "ouvre jamais.") in note


def test_la_page_dit_le_cumul_entier_du_non_officier_de_moins_de_vingt_cinq_ans(page):
    """L. 86, 1° : « Le titulaire d'une pension militaire non officier
    rémunérant moins de vingt-cinq années de services » cumule entièrement,
    même payé par un employeur public. Née en 1983 et partie à quarante-quatre
    ans, la sous-officière en a vingt-quatre : la page le lui dit, au lieu de
    la règle « pas encore lue »."""
    note, _ = _note_du_cumul(page, {**_CUMUL_MILITAIRE_2027, "naissance": "1983",
                                    "liquidation": "44"})
    assert ("votre pension militaire de non-officier rémunère moins de vingt-cinq ans de "
            "services : elle se cumule entièrement, même avec les revenus d'un employeur "
            "public") in note
    assert "n'a pas encore lu" not in note


def test_la_complementaire_du_notaire_liberal_ne_lui_est_pas_servie(page):
    """Les statuts de la CPRN, article 22 (arrêté du 31 mai 2017,
    JORFARTI000034975971), que l'arrêté du 29 novembre 2023 ne touche pas :
    « Le droit aux allocations est compatible avec l'exercice de la profession
    de notaire salarié [...] Il est incompatible avec l'exercice de la
    profession de notaire libéral. » Sous le seuil du libéral, « égal,
    annuellement, au plafond prévu à l'article L. 241-3 » (D. 643-10,
    LEGIARTI000030060076), « valeur mensuelle : 3 925 euros » en 2025 (arrêté
    du 19 décembre 2024, JORFARTI000050854396), la base du notaire lui est
    servie entière, sa complémentaire ne l'est pas (note du 24 octobre, « la
    classe du cumul »). La page disait, par sa phrase par défaut, sa pension
    « servie entière », la règle « pas encore lue ».

    Le notaire est né en 1962 et part à 62 ans et 6 mois, l'âge de L. 161-17-2
    (« 8° Soixante-deux ans et six mois pour les assurés nés en 1962 »,
    D. 161-2-1-9) : la CPRN s'ouvre avec la base, « L'âge de l'ouverture du
    droit à pension de retraite est celui mentionné à l'article L. 161-17-2 »
    (statuts, article 18, depuis le 1er janvier 2024). Né en 1960 et parti en
    2022, il ne l'aurait pas eue pendant son activité : l'âge de 2014 à 2023
    est celui de L. 161-17-2 « différé de vingt-quatre mois » (note
    ``130/2026-11-05-n-bis.md``)."""
    note, _ = _note_du_cumul(page, _CUMUL_NOTAIRE_CPRN_2025)
    assert "n'a pas encore lu la règle" not in note
    assert ("Le droit en vigueur : vos revenus restent sous le seuil de votre régime, "
            f"{_euros_du_cumul(3925)} par mois en 2025 : votre pension est servie entière ; "
            "votre retraite complémentaire ne vous est pas servie : les statuts de votre "
            "caisse la disent incompatible avec l'exercice libéral du notariat.") in note


def test_la_complementaire_du_dentiste_est_suspendue_des_la_reprise(page):
    """Les statuts de la CARCDSF de 2007 suspendent la complémentaire du
    chirurgien-dentiste et de la sage-femme dès la reprise de leur profession,
    quel que soit leur revenu, jusqu'à ceux de 2011 (note du 24 octobre). Le
    dentiste parti en 2008, sous le seuil du libéral — le plafond de l'année
    rapporté à ses cinq mois d'activité, 33 276 € en 2008 —, garde sa base."""
    requete = {"naissance": "1946", "statut": "chirurgien_dentiste_ou_sage_femme",
               "debut": "26", "liquidation": "62", "emploi_retraite": "2008-08",
               "emploi_retraite_fin": "2010-02", "emploi_retraite_salaire": "0.3"}
    note, _ = _note_du_cumul(page, requete)
    assert "n'a pas encore lu la règle" not in note
    assert ("Le droit en vigueur : vos revenus restent sous le seuil de votre régime, "
            f"{_euros_du_cumul(33276 / 5)} par mois en 2008 : votre pension est servie "
            "entière ; votre retraite complémentaire est suspendue : les statuts de votre "
            "section la suspendent dès la reprise de votre profession.") in note


def test_l_allocation_de_l_ircantec_est_reduite_comme_la_base_puis_servie_entiere(
        page, saisies):
    """Le règlement de l'Ircantec soumet le cumul aux conditions de L. 161-22
    (arrêté du 30 décembre 1970, article 14), dont le troisième alinéa réduit
    « chacune des pensions servies [...] à due concurrence du dépassement » : la
    contractuelle partie en 2020 perd son allocation d'août à décembre, comme sa
    base. Depuis le 19 décembre 2020, « à l'exception de son troisième alinéa » :
    l'Ircantec « continue de vous verser la totalité », que le modèle sert
    entière depuis janvier 2021 (note du 24 octobre, « la classe du cumul »).
    La page comptait l'allocation avec la base, « chaque pension de base est
    réduite du dépassement » de leur somme, et ne disait rien de l'allocation
    servie entière (note du 25 octobre, « Ce qui reste », 1). Le plafond est
    celui que le modèle tire des derniers salaires de la carrière."""
    note, periodes = _note_du_cumul(page, _CUMUL_CONTRACTUELLE_IRCANTEC_2020)
    assert len(periodes) == 2, f"deux périodes attendues, avant et depuis 2021 : {note}"
    avant, depuis = periodes
    cumul = saisies.simuler(_CUMUL_CONTRACTUELLE_IRCANTEC_2020).actuel.cumul

    def plafond(annee: int) -> str:
        return _euros_du_cumul(next(p.plafond for tranche in cumul.tranches
                                    if tranche.debut.annee == annee
                                    for p in tranche.par_regime if p.regime == "regime_general"))

    base = _perte_par_mois(cumul, {"regime_general"}, (2020, 8), (2021, 1))
    allocation = _perte_par_mois(cumul, {"ircantec"}, (2020, 8), (2021, 1))
    assert allocation > 0
    assert avant == (
        "d'août 2020 à décembre 2020, vos revenus et vos pensions dépassent le plafond, "
        f"{plafond(2020)} par mois en 2020 : chaque pension de base est réduite du "
        f"dépassement, {_euros_du_cumul(base)} par mois en moyenne ; votre retraite "
        f"complémentaire l'est aussi, {_euros_du_cumul(allocation)} par mois en moyenne ;")
    assert _perte_par_mois(cumul, {"ircantec"}, (2021, 1), (2022, 2)) == 0
    base = _perte_par_mois(cumul, {"regime_general"}, (2021, 1), (2022, 2))
    assert depuis == (
        "de janvier 2021 à janvier 2022, vos revenus et vos pensions dépassent le plafond, "
        f"{plafond(2021)} par mois en 2021 : chaque pension de base est réduite du "
        f"dépassement, {_euros_du_cumul(base)} par mois en moyenne ; votre retraite "
        "complémentaire vous est servie entière : le règlement de l'Ircantec ne lui "
        "applique plus l'alinéa de L. 161-22 qui réduit chaque pension du dépassement.")


def test_la_page_dit_les_mois_que_le_depassement_suspend(page):
    """D. 634-11-5 ne suspend la pension de l'artisan et du commerçant que
    « pour un nombre de mois égal au rapport entre le montant du dépassement
    constaté et le montant mensuel net de la pension, arrondi à l'entier
    inférieur, sans que ce nombre puisse être inférieur à un » : le commerçant
    de 2013 à 65 % du salaire moyen l'est un mois en 2013, trois en 2014, un en
    2015, sa complémentaire avec elle, et le modèle place ces mois en fin
    d'année (note du 24 octobre, « la suspension des non-salariés »). Les autres
    mois, sa pension lui est servie ; la page disait, par sa phrase par défaut,
    que le modèle n'en avait pas lu la règle."""
    requete = {**_CUMUL_COMMERCANT_SUSPENDU_2013, "emploi_retraite_salaire": "0.65"}
    note, periodes = _note_du_cumul(page, requete)
    assert "n'a pas encore lu la règle" not in note
    seuil_2013, seuil_2014 = _euros_du_cumul(3086 / 2), _euros_du_cumul(3129 / 2)
    assert periodes == [
        f"d'août 2013 à novembre 2013, vos revenus dépassent le seuil de votre régime, "
        f"{seuil_2013} par mois en 2013, mais le dépassement de l'année, rapporté à votre "
        "pension nette, ne la suspend qu'un mois, le dernier : jusque-là, elle vous est "
        "servie entière ;",
        f"en décembre 2013, vos revenus dépassent le seuil de votre régime, {seuil_2013} "
        "par mois en 2013 : votre pension est suspendue ; votre retraite complémentaire "
        "l'est aussi, pour la même durée ;",
        f"de janvier 2014 à septembre 2014, vos revenus dépassent le seuil de votre "
        f"régime, {seuil_2014} par mois en 2014, mais le dépassement de l'année, rapporté "
        "à votre pension nette, ne la suspend que 3 mois, les derniers : jusque-là, elle "
        "vous est servie entière ;",
        f"d'octobre 2014 à janvier 2015, vos revenus dépassent le seuil de votre régime, "
        f"{seuil_2014} par mois en 2014 : votre pension est suspendue ; votre retraite "
        "complémentaire l'est aussi, pour la même durée.",
    ]


def test_un_depassement_qui_n_epuise_pas_un_mois_ne_suspend_rien(page, saisies):
    """Le libéral, depuis le 17 janvier 2011, de même, mais sans minimum
    (D. 643-10-2) : le médecin parti en 2012 à 15 % au-delà du plafond ne voit
    sa base suspendue aucun mois, ni en 2012 ni en 2013. Sa complémentaire de la
    CARMF, que ses statuts suspendent « à concurrence du montant du dépassement »
    après les autres pensions, en perd chaque mois sa part ; la page la dit à
    part, comme toute complémentaire d'une section."""
    requete = {"naissance": "1950", "statut": "medecin_liberal", "debut": "28",
               "liquidation": "62", "emploi_retraite": "2012-08",
               "emploi_retraite_fin": "2013-08", "emploi_retraite_statut": "medecin_liberal",
               "emploi_retraite_salaire": "1.15"}
    _, periodes = _note_du_cumul(page, requete)
    cumul = saisies.simuler(requete).actuel.cumul
    assert _perte_par_mois(cumul, {"cnavpl"}, (2012, 8), (2013, 8)) == 0
    carmf = {"carmf_complementaire"}
    assert periodes == [
        f"d'août 2012 à décembre 2012, vos revenus dépassent le seuil de votre régime, "
        f"{_euros_du_cumul(3031)} par mois en 2012, mais le dépassement de l'année "
        "n'atteint pas un mois de votre pension nette : elle vous est servie entière ; "
        "votre retraite complémentaire est réduite, "
        f"{_euros_du_cumul(_perte_par_mois(cumul, carmf, (2012, 8), (2013, 1)))} par mois "
        "en moyenne ;",
        f"de janvier 2013 à juillet 2013, vos revenus dépassent le seuil de votre régime, "
        f"{_euros_du_cumul(3086)} par mois en 2013, mais le dépassement de l'année "
        "n'atteint pas un mois de votre pension nette : elle vous est servie entière ; "
        "votre retraite complémentaire est réduite, "
        f"{_euros_du_cumul(_perte_par_mois(cumul, carmf, (2013, 1), (2013, 8)))} par mois "
        "en moyenne.",
    ]


def test_la_seconde_retraite_du_rci_de_moins_de_quarante_points_est_versee_en_une_fois(
        page, saisies):
    """Sous quarante points, « le service de la pension est remplacé par un
    versement forfaitaire unique », ses points au revenu de référence de la date
    d'effet (règlement du RCI, article 39), la seconde pension comme la première
    (article 27) : l'artisane revenue au minimum en 2024 et 2025 acquiert 15,66
    points, 340,17 € en une fois au lieu de 21,09 € par an (note du 23 octobre).
    La page disait une pension annuelle, de « 0 trimestres, au taux plein »."""
    requete = _SECONDE_PENSION_ARTISANE_AU_MINIMUM_2026
    note, _ = _note_du_cumul(page, requete)
    simulateur = saisies.simulateur(requete)
    assert simulateur.scenario_actuel.fiches_datees.regle(
        "versement_unique_rci", "2026-01-01")["seuil_points"] == 40
    seconde = next(p for p in saisies.simuler(requete).actuel.droits_apres_depart.pensions
                   if p.regime == "rci")
    assert seconde.points < 40 and seconde.capital is not None
    assert "0 trimestres" not in note
    assert (f"et une seconde retraite complémentaire des indépendants de "
            f"{round(seconde.points)} points : moins de quarante, elle vous est versée en "
            f"une fois, {_euros_du_cumul(seconde.capital)}, en euros de cette année-là."
            ) in note


def test_la_seconde_retraite_du_rci_se_dit_en_points(page, saisies):
    """Une retraite complémentaire n'a ni trimestres ni taux plein : la seconde
    retraite du RCI du commerçant revenu en 2023 se dit, comme celle de
    l'Agirc-Arrco, par son montant et ses points (R. 634-1, D. 634-3 ; règlement
    du RCI, article 27)."""
    requete = _SECONDE_PENSION_COMMERCANT_2025
    note, _ = _note_du_cumul(page, requete)
    seconde = next(p for p in saisies.simuler(requete).actuel.droits_apres_depart.pensions
                   if p.regime == "rci")
    assert seconde.capital is None
    assert "0 trimestres" not in note
    assert (f"et une seconde retraite complémentaire des indépendants de "
            f"{_euros_du_cumul(seconde.montant)} par an, sur {round(seconde.points)} "
            "points, en euros de cette année-là.") in note


# -- la pension par étage, et le revenu autour du départ -----------------------
#
# Les tableaux 1 et 2 de Typfallsmodellen, le modèle des cas types de
# Pensionsmyndigheten (registre, `typfallsmodellen`, chantier « 138.9 ») : la
# pension du départ par étage, en part du dernier revenu, et le revenu de dix ans
# avant le départ à dix ans après. Le portage les calcule, seul exemplaire
# depuis l'action 161 (`pensionParEtage`, `revenusAutourDuDepart`,
# `cycle-de-vie.js`) ; la page des résultats les montre dans un dépliant (action
# 138, étape 9, note du 28 octobre 2026).

#: Le titre du dépliant.
_AUTOUR_DU_DEPART = "Votre revenu, avant et après le départ"
#: Le salarié né le 15 janvier 1980, parti en février 2044, comme celui des
#: tests du portage : il travaille encore en janvier.
_PARTI_EN_2044 = {"naissance": "1980-01-15", "debut": "2002-09", "liquidation": "2044-02"}
#: Les quatre systèmes de la page, dans l'ordre de ses colonnes.
_SYSTEMES_DE_LA_PAGE = ("actuel", "notionnel_retroactif", "notionnel_retroactif_employeur",
                        "notionnel_liberal")
#: Chaque étage, dans l'ordre des rangées, et son nom dans la page.
_ETAGES_DU_DEPART = {
    "integre": "Régime intégré, base et complémentaire à la fois", "base": "Retraite de base",
    "complementaire": "Retraite complémentaire", "additionnel": "Retraite additionnelle",
    "notionnel": "Compte notionnel", "capitalise": "Pilier capitalisé",
}
#: Les trois taux, sous les étages.
_TAUX_DU_DEPART = ("Taux de remplacement brut", "Taux de remplacement net",
                   "Taux de remplacement après impôt")


def _texte_lu(fragment: str) -> str:
    """Le texte d'un fragment, ses espaces — fines et insécables comprises —
    réduites à une."""
    return re.sub(r"[\s\u202f\xa0]+", " ",
                  html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _depliant_autour_du_depart(corps: str) -> tuple[str, list]:
    """Le dépliant, et chacun de ses tableaux : ses en-têtes de colonne, puis
    chaque rangée, son en-tête et ses cellules, en texte."""
    debut = corps.index(_AUTOUR_DU_DEPART)
    bloc = corps[debut:corps.index("</details>", debut)]
    tableaux = []
    for tableau in re.findall(r"<table.*?</table>", bloc, re.S):
        entetes = [_texte_lu(tete)
                   for tete in re.findall(r'<th[^>]*scope="col">(.*?)</th>', tableau, re.S)]
        rangees = [(_texte_lu(tete), [_texte_lu(cellule) for cellule in
                                      re.findall(r"<td[^>]*>(.*?)</td>", cellules, re.S)])
                   for tete, cellules in re.findall(
                       r'<tr><th[^>]*scope="row">(.*?)</th>(.*?)</tr>', tableau, re.S)]
        tableaux.append((entetes, rangees))
    return bloc, tableaux


def _autour_du_depart_du_portage(requete: dict):
    """La comparaison de la saisie, son simulateur, et les flux nets, sous
    l'impôt suivant les prix, que les deux tableaux lisent."""
    saisie = saisie_du_portage(requete)
    portage = site().contexte
    comparaison = portage.simuler(saisie)
    simulateur = portage.simulateur(saisie.parametres(portage.base))
    systemes = module("cycle-de-vie").flux_des_systemes(
        simulateur, comparaison, {"nets": True, "impot": "prix"})
    return comparaison, simulateur, systemes


def test_la_page_montre_la_pension_par_etage_en_part_du_dernier_revenu(page):
    """Le tableau 1 de Typfallsmodellen : chaque étage de la pension du départ
    en part du dernier revenu, sous les quatre systèmes, et, sous les étages,
    leur somme, le taux de remplacement brut que donne la carte de chaque
    système, puis le taux net et le taux après impôt (`pensionParEtage`).
    Chaque étage du système 1 est la pension des régimes que le catalogue y
    range, sur le dernier revenu annualisé : le régime général à la base,
    l'Arrco et l'Agirc-Arrco à la complémentaire. Les parts, arrondies au
    dixième de point, font leur total, comme les euros de la page font le
    leur. Rien pour qui saisit sa pension, dont la carrière n'est pas la
    sienne."""
    comparaison, simulateur, systemes = _autour_du_depart_du_portage(_PARTI_EN_2044)
    bloc, ((entetes, rangees), _) = _depliant_autour_du_depart(
        page("/simuler", **_PARTI_EN_2044))
    assert entetes == ["En part du dernier revenu", "Système 1", "Système 2", "Système 3",
                       "Système 4"]
    cycle = module("cycle-de-vie")
    pensions = [cycle.pension_par_etage(simulateur, comparaison, scenario, systemes)
                for scenario in _SYSTEMES_DE_LA_PAGE]
    servis = [nom for etage, nom in _ETAGES_DU_DEPART.items()
              if any(etage in pension.etages for pension in pensions)]
    assert servis == ["Retraite de base", "Retraite complémentaire", "Compte notionnel",
                      "Pilier capitalisé"]
    assert [tete for tete, _ in rangees] == servis + list(_TAUX_DU_DEPART)
    lignes = dict(rangees)

    def dixiemes(cellule: str) -> int:
        return round(10 * float(cellule.removesuffix(" %").replace(" ", "").replace(",", ".")))

    par_etage = {}
    for pension in comparaison.actuel.pensions_par_regime:
        etage = simulateur.catalogue.obtenir(pension.regime).etage
        par_etage[etage] = par_etage.get(etage, 0.0) + pension.montant
    for etage, nom in (("base", "Retraite de base"),
                       ("complementaire", "Retraite complémentaire")):
        part = 1000 * par_etage[etage] / comparaison.dernier_revenu_annualise
        assert abs(dixiemes(lignes[nom][0]) - part) < 1, nom
    taux_des_cartes = (comparaison.taux_remplacement_actuel,
                       comparaison.taux_remplacement_retroactif,
                       comparaison.taux_remplacement("notionnel_retroactif_employeur"),
                       comparaison.taux_remplacement_total("notionnel_liberal"))
    assert lignes["Taux de remplacement brut"] == [_texte_lu(g.pourcentage(taux))
                                                   for taux in taux_des_cartes]
    for colonne, pension in enumerate(pensions):
        parts, somme = pension.parts, 0
        for etage, nom in _ETAGES_DU_DEPART.items():
            if nom not in lignes:
                continue
            cellule = lignes[nom][colonne]
            if etage not in parts:
                assert cellule == "—", (nom, colonne)
                continue
            assert abs(dixiemes(cellule) - 1000 * parts[etage]) < 1, (nom, colonne)
            somme += dixiemes(cellule)
        assert somme == dixiemes(lignes["Taux de remplacement brut"][colonne]), colonne
        for nom, taux in (("Taux de remplacement net", pension.remplacement_net),
                          ("Taux de remplacement après impôt", pension.remplacement_apres_impot)):
            assert taux is not None and lignes[nom][colonne] == _texte_lu(g.pourcentage(taux))
    assert "une personne seule, sans enfant à charge" in bloc
    # Le revenu net retire la complémentaire santé obligatoire (L. 911-7) et la
    # CSG sur sa part patronale, que celui de l'OCDE ne retire pas.
    assert "complémentaire santé" in bloc and "que l'OCDE ne retire pas" in bloc
    assert _AUTOUR_DU_DEPART not in page("/simuler", situation="retraite", pension="1500")


def test_la_page_montre_le_revenu_de_dix_ans_avant_le_depart_a_dix_ans_apres(page):
    """Le tableau 2 de Typfallsmodellen : le revenu de chaque année, de dix ans
    avant celle du départ à dix ans après — le revenu d'activité, la pension
    des mois servis, leur net avant impôt, l'impôt et ce qu'il laisse —, au
    système 1, par an, en euros de la page, chaque année ramenée par les prix
    (`revenusAutourDuDepart`). Parti en février 2044, le salarié né le
    15 janvier 1980 travaille encore en janvier : l'année de son départ compte
    le douzième de son dernier revenu annualisé ; ensuite, il ne vit que de sa
    pension."""
    comparaison, simulateur, systemes = _autour_du_depart_du_portage(_PARTI_EN_2044)
    _, (_, (entetes, rangees)) = _depliant_autour_du_depart(page("/simuler", **_PARTI_EN_2044))
    assert entetes == ["Année", "Revenu d'activité brut", "Pension brute", "Net avant impôt",
                       "Impôt", "Après impôt"]
    assert [tete.split()[0] for tete, _ in rangees] == [str(annee) for annee in range(2034, 2055)]
    # Dit en toutes lettres, sans style : une aide collée à l'année se lisait
    # « 2044départ ».
    assert [tete for tete, _ in rangees if tete != tete.split()[0]] == ["2044 (départ)"]

    def euros(montant):
        if montant is None:
            return "—"
        return _texte_lu(g.euros(comparaison.en_euros_constants(montant, "actuel")))

    lignes = module("cycle-de-vie").revenus_autour_du_depart(
        simulateur, comparaison, "actuel", systemes)
    assert len(lignes) == len(rangees)
    for (tete, cellules), ligne in zip(rangees, lignes):
        assert cellules == [euros(ligne.revenu), euros(ligne.pension), euros(ligne.net),
                            euros(ligne.impot), euros(ligne.apres_impot)], tete
    depart = dict(rangees)["2044 (départ)"]
    assert depart[0] == euros(comparaison.dernier_revenu_annualise / 12)
    assert all(cellules[0] == "0 €" and cellules[1] != "0 €" for _, cellules in rangees[11:])
    assert all(cellules[1] == "0 €" for _, cellules in rangees[:10])


def test_sans_fiche_de_paie_le_depliant_ne_dit_ni_le_net_ni_l_impot(page):
    """L'exploitant agricole n'a pas de fiche de paie dans le modèle : ni revenu
    net ni revenu imposable (`revenusNets`, `avecLImpot`). Le dépliant donne ses
    étages et son taux brut, et un tiret pour le net, l'impôt et l'après-impôt :
    sans revenu imposable, l'impôt de ses années de travail s'écrirait nul."""
    requete = {"naissance": "1970-01-01", "statut": "exploitant_agricole", "debut": "1992-01"}
    _, ((_, etages), (_, annees)) = _depliant_autour_du_depart(page("/simuler", **requete))
    lignes = dict(etages)
    assert all(cellule.endswith("%") for cellule in lignes["Taux de remplacement brut"])
    assert lignes["Taux de remplacement net"] == ["—"] * 4
    assert lignes["Taux de remplacement après impôt"] == ["—"] * 4
    assert all(cellules[2:] == ["—"] * 3 and cellules[1].endswith("€") for _, cellules in annees)


def test_la_garantie_vieillesse_que_l_impot_finance_se_dit_sous_les_etages(page):
    """La pension par étage ne compte que ce que les cotisations financent,
    comme tout le cycle de vie (`pensionParEtage`) ; la carte du système 4
    compte aussi la garantie vieillesse, que l'impôt finance. À 1 100 € bruts
    par mois, elle porte son taux de remplacement bien au-dessus de ses deux
    étages : la page le dit sous le tableau, au taux de la carte, plutôt que de
    laisser deux taux de remplacement se contredire. Rien de tel quand les deux
    coïncident."""
    requete = {"naissance": "1985-01-01", "debut": "2010-01", "unite_revenu": "euros_mois",
               "salaire": "1100", "montants": "brut"}
    comparaison, simulateur, systemes = _autour_du_depart_du_portage(requete)
    bloc, ((_, rangees), _) = _depliant_autour_du_depart(page("/simuler", **requete))
    carte = comparaison.taux_remplacement_total("notionnel_liberal")
    etages = module("cycle-de-vie").pension_par_etage(
        simulateur, comparaison, "notionnel_liberal", systemes)
    assert carte > etages.remplacement_brut + 0.1
    assert dict(rangees)["Taux de remplacement brut"][3] == _texte_lu(
        g.pourcentage(etages.remplacement_brut))
    assert (f"la garantie vieillesse porte celui du système 4 à "
            f"{_texte_lu(g.pourcentage(carte))}") in _texte_lu(bloc)
    assert "porte celui du système" not in _texte_lu(
        _depliant_autour_du_depart(page("/simuler", **_PARTI_EN_2044))[0])


# -- les prestations temporaires (action 191) ---------------------------------

#: Né le 1er avril 1966, contrôleur aérien de 30 à 52 ans : l'allocation
#: temporaire complémentaire de la loi n° 89-1007, article 6-1, treize ans de sa
#: radiation (``tests/js/atc-icna-allocation.test.js``, le cas 5 du dossier :
#: 237 626,73 €). Le jour est déclaré, non présumé : la garde des présomptions
#: le change.
_ICNA_RADIE_A_52_ANS = {"profil": "ascendant", "naissance": "1966-04-01",
                        "statut": "icna", "debut": "30", "liquidation": "52"}
#: Née le 15 janvier 1949, maîtresse de l'enseignement privé sous contrat à 28 ans, partie
#: à 60 : l'avantage temporaire du RETREP jusqu'à la décote la plus proche,
#: mai 2013 (cas B de ``tests/test_retrep_moteur.py``, R. 914-127).
_MAITRESSE_DU_PRIVE_A_60_ANS = {"profil": "ascendant", "naissance": "1949-01-15", "sexe": "F",
                                "statut": "maitre_enseignement_prive", "debut": "28",
                                "liquidation": "60"}


def _note_temporaire(page, requete: dict) -> str:
    corps = page("/simuler", **requete)
    note = re.search(r'<div class="note"><strong>Un[e]? (?:allocation|avantage) temporaire.*?</div>',
                     corps, re.S)
    assert note, "la page ne dit pas la prestation temporaire que le moteur sert"
    return _texte_du_cumul(note.group(0))


def test_la_page_dit_l_allocation_temporaire_du_controleur_aerien(page):
    texte = _note_temporaire(page, _ICNA_RADIE_A_52_ANS)
    assert texte.startswith("Une allocation temporaire complémentaire, du 1er avril 2018 "
                            "au 1er avril 2031."), texte
    assert f"En tout, {_euros_du_cumul(237626.73)} bruts" in texte, texte
    # 150 % de l'indemnité d'un premier contrôleur, 1 185,54 € par mois en
    # 2018 ; 64 % des 1 976,11 € de 2025 à la fin (fiche
    # indemnite_speciale_qualification_icna).
    for taux, mensualite in [("150 %", 1185.54 * 1.5), ("118 %", None),
                             ("64 %", 1976.11 * 0.64)]:
        assert taux in texte, texte
        if mensualite is not None:
            assert _euros_du_cumul(round(mensualite, 2)) in texte, texte
    assert "en plus de votre pension civile" in texte, texte


def test_la_page_dit_l_avantage_temporaire_du_maitre_du_prive(page):
    texte = _note_temporaire(page, _MAITRESSE_DU_PRIVE_A_60_ANS)
    assert texte.startswith("Un avantage temporaire de retraite, du 1er février 2009 "
                            "au 1er mai 2013."), texte
    assert "régime général" in texte, texte


def test_la_page_ne_dit_aucune_prestation_temporaire_a_qui_n_en_a_pas(page):
    corps = page("/simuler", profil="ascendant", naissance="1966", statut="policier",
                 debut="30", liquidation="57")
    assert not re.search(r'<div class="note"><strong>Un[e]? (?:allocation|avantage) temporaire',
                         corps)


# ── Tout ce qu'on gagne sur une vie ──────────────────────────────────────────
#
# Le bilan d'une vie (`bilanDeVie`, `cycle-de-vie.js`), que ses propres tests
# confrontent au COR et à la loi (`test_cycle_de_vie_references.py`) ; ici, ce
# que la page en dit, et que sa phrase, son tableau et le reste de la page ne se
# contredisent pas.

#: Un salarié au salaire moyen, né en 1982, qui travaille de 22 à 64 ans.
_VIE_AU_SALAIRE_MOYEN = {
    "naissance": "1982", "sexe": "H", "statut": "salarie_prive_non_cadre", "debut": "22",
    "liquidation": "64", "unite_revenu": "moyen", "salaire": "1.0", "profil": "ascendant"}
#: Ce que le tableau dit de la génération partie avant la réforme de 1983, quand
#: elle aurait eu droit à soixante ans après elle.
_AVANT_SOIXANTE_ANS = " (avant la retraite à 60 ans)"
#: Les générations du tableau, hors celle du lecteur.
_GENERATIONS_DU_BILAN = [f"1915{_AVANT_SOIXANTE_ANS}", "1930", "1940", "1948 (baby-boom)",
                         "1955", "1965", "1975", "1990", "2005 (gén. Z)"]


#: La colonne de ce que rend un euro cotisé dans l'unité du reste de la page.
_EN_EUROS_CONSTANTS = "Pour 1 € cotisé, en euros constants"


def _depliant_du_bilan_de_vie(corps: str) -> str:
    """Le dépliant « Tout ce qu'on gagne sur une vie », jusqu'au suivant : les
    chiffres de son graphique sont eux-mêmes un dépliant."""
    return corps[corps.index('id="bilan-de-vie"'):].split('<details class="section"', 1)[0]


def _bilan_de_vie(corps: str) -> tuple[str, dict[str, dict[str, str]]]:
    """Les phrases du dépliant, sans son graphique, et les rangées de son
    tableau, chaque cellule sous son en-tête."""
    bloc = _depliant_du_bilan_de_vie(corps)
    phrases = " ".join(_texte_lu(phrase) for phrase in re.findall(r"<p[ >].*?</p>", bloc, re.S))
    tableau = next((t for t in re.findall(r"<table.*?</table>", bloc, re.S)
                    if "Total sur la vie" in t), "")
    entetes = [_texte_lu(tete)
               for tete in re.findall(r'<th[^>]*scope="col">(.*?)</th>', tableau, re.S)]
    rangees = {}
    for tete, cellules in re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>(.*?)</tr>', tableau, re.S):
        valeurs = [_texte_lu(cellule)
                   for cellule in re.findall(r"<td[^>]*>(.*?)</td>", cellules, re.S)]
        rangees[_texte_lu(tete)] = dict(zip(entetes[1:], valeurs, strict=True))
    return phrases, rangees


def _nombre_lu(cellule: str) -> float:
    """Le nombre qu'une cellule écrit à la française, son unité ôtée."""
    return float(re.sub(r"[^\d,]", "", cellule).replace(",", "."))


@pytest.mark.parametrize("nom,change,depart", [
    ("salarié du privé", {}, "64 ans"),
    ("militaire parti à 48 ans", {"naissance": "1980", "statut": "militaire", "debut": "20",
                                  "liquidation": "48"}, "48 ans"),
    ("né comme une génération du tableau", {"naissance": "1975", "liquidation": "67"}, "67 ans"),
])
def test_la_ligne_vous_du_bilan_de_vie_est_celle_de_la_phrase(page, nom, change, depart):
    """La ligne « vous » du tableau part à l'âge saisi, et dit les montants de la
    phrase, qui sont ceux de la même carrière ; les autres générations
    l'encadrent, chacune au taux plein de son droit. Les montants s'additionnent
    et se divisent comme les en-têtes le disent."""
    requete = {**_VIE_AU_SALAIRE_MOYEN, **change}
    for corps in (page("/simuler", **requete), site("neutre").rendre("/simuler", requete)[1]):
        texte, rangees = _bilan_de_vie(corps)
        vous = rangees[f"{requete['naissance']} (vous)"]
        assert vous["Départ"].startswith(f"{depart} moyenne 64,"), (nom, vous["Départ"])
        for colonne in ("Salaires nets", "Retraite nette", "Total sur la vie",
                        "Cotisations retraite", "Pour 1 € cotisé", _EN_EUROS_CONSTANTS):
            assert vous[colonne] in texte, (nom, colonne, vous[colonne], texte)
        assert sorted(tete.removesuffix(_AVANT_SOIXANTE_ANS) for tete in rangees) == sorted(
            [f"{requete['naissance']} (vous)",
             *(tete.removesuffix(_AVANT_SOIXANTE_ANS) for tete in _GENERATIONS_DU_BILAN)]), nom
        assert list(rangees) == sorted(rangees, key=lambda tete: (tete[:4], "vous" in tete)), nom
        for generation, rangee in rangees.items():
            salaires, retraite, total, cotisations = (
                _nombre_lu(rangee[colonne]) for colonne in
                ("Salaires nets", "Retraite nette", "Total sur la vie", "Cotisations retraite"))
            assert abs(salaires + retraite - total) <= 1, (nom, generation)
            assert abs(retraite / cotisations - _nombre_lu(
                rangee["Pour 1 € cotisé"].removesuffix("€"))) <= 0.0051, (nom, generation)


def test_le_bilan_de_vie_fait_commencer_chaque_generation_a_l_age_de_son_epoque(page):
    """Les hommes nés en 1982 ont eu leur première année complète à 22,3 ans, ceux
    nés en 1955 à 19,4 ans (DREES, « Les retraités et les retraites », édition
    2026, fiche 12) : qui est né en 1982 et commence à 22 ans aurait commencé à
    19 ans et 1 mois, né en 1955. Le tableau dit le début de chacun, et la bulle,
    d'où il vient et ce qu'elle suppose où la DREES ne mesure pas."""
    for corps in (page("/simuler", **_VIE_AU_SALAIRE_MOYEN),
                  site("neutre").rendre("/simuler", _VIE_AU_SALAIRE_MOYEN)[1]):
        texte, rangees = _bilan_de_vie(corps)
        assert {nom.removesuffix(_AVANT_SOIXANTE_ANS): rangee["Début"]
                for nom, rangee in rangees.items()} == {
            "1915": "19 ans 4 mois", "1930": "19 ans 4 mois", "1940": "19 ans 4 mois",
            "1948 (baby-boom)": "18 ans 8 mois", "1955": "19 ans 1 mois",
            "1965": "20 ans 4 mois", "1975": "21 ans 10 mois", "1982 (vous)": "22 ans",
            "1990": "22 ans 5 mois", "2005 (gén. Z)": "22 ans 5 mois"}
        assert "commencé à l'âge de son époque" in texte, texte
        assert ("19,6 ans pour les hommes nés en 1942, 22,7 ans pour ceux nés en 1990" in texte
                ), texte


@pytest.mark.parametrize("nom,change,avant", [
    ("salarié du privé", {}, "65 ans"),
    ("salariée du privé", {"sexe": "F"}, "63 ans"),
    ("fonctionnaire de l'État", {"statut": "fonctionnaire_etat"}, None),
    ("agent de conduite", {"statut": "agent_sncf_conduite", "liquidation": "57"}, None),
    ("médecin", {"statut": "medecin_liberal"}, None),
    ("chirurgien-dentiste", {"statut": "chirurgien_dentiste_ou_sage_femme"}, None),
    ("agent de la chambre de commerce de Paris", {"statut": "agent_cci_paris"}, None),
])
def test_le_bilan_de_vie_montre_la_retraite_a_soixante_ans(page, nom, change, avant):
    """Le 1er avril 1983 donne dès 60 ans la pension de base entière que le salarié
    n'avait qu'à 65 (décret n° 45-0179, article 70 ; ordonnance n° 82-270) ; la
    salariée de 37 ans et demi d'assurance l'avait à 63 ans en 1978, à 60 depuis 1979
    (article 70-2, c). La complémentaire, elle, attendait 65 ans : la phrase ne parle
    que de la base. La génération 1930 est la première du tableau à partir à 60 ans ;
    la ligne d'avant le montre, et la phrase dit ce que la suivante y gagne, aux
    années que le tableau compte. Le fonctionnaire partait déjà à 60 ans, l'agent de
    conduite à 50 ; le régime du médecin naît en 1949, et la génération 1915 n'y a pas
    de ligne. Le dentiste né en 1940, le premier du sien, part lui aussi après 60 ans,
    et le suivant à 60 : mais c'est en 2003. Et l'agent de la chambre de commerce de
    Paris a son propre régime depuis 1949 : la réforme de 1983 n'y est pour rien."""
    texte, rangees = _bilan_de_vie(page("/simuler", **{**_VIE_AU_SALAIRE_MOYEN, **change}))
    if avant is None:
        assert "avant la retraite à 60 ans" not in texte + " ".join(rangees), (nom, texte)
        return
    premiere, suivante = rangees[f"1915{_AVANT_SOIXANTE_ANS}"], rangees["1930"]
    assert premiere["Départ"].startswith(f"{avant} "), (nom, premiere["Départ"])
    assert suivante["Départ"].startswith("60 ans "), (nom, suivante["Départ"])
    (travail, retraite), (travail_apres, retraite_apres) = (
        [_nombre_lu(part) for part in rangee["Travail / retraite, en années"].split("/")]
        for rangee in (premiere, suivante))
    assert (f"La génération 1915 est partie avant la retraite à 60 ans : sa pension de base "
            f"n'était entière qu'à {avant}.") in texte, texte
    phrase = re.search(r"Elle a travaillé ([\d,]+) ans de plus que la génération 1930, "
                       r"pour ([\d,]+) ans de retraite en moins", texte)
    assert _nombre_lu(phrase.group(1)) == pytest.approx(travail - travail_apres, abs=0.11), texte
    assert _nombre_lu(phrase.group(2)) == pytest.approx(retraite_apres - retraite, abs=0.11), texte
    assert "25 % du salaire de référence à 60 ans et 50 % à 65 ans" in texte, texte
    assert ("les femmes de 37 ans et demi d'assurance, à 63 ans en 1978, à 60 ans ensuite : pour "
            "elles, la complémentaire restait réduite avant 65 ans") in texte, texte


def test_le_bilan_de_vie_met_en_regard_l_age_moyen_que_publie_le_cor(page):
    """Sous l'âge où part chaque génération, la moyenne de toute la génération, tous
    métiers et toutes carrières : le rapport annuel du COR de juin 2026, figure
    4.5, que son classeur chiffre et qui s'arrête à la génération 2000. La bulle dit
    d'où elle vient, et pourquoi les deux diffèrent."""
    temoins = Path(__file__).resolve().parent / "temoins"
    figure = json.loads((temoins / "cor_age_depart_generations_2026.json").read_text(
        encoding="utf-8"))["age_moyen_de_depart"]
    publies = figure["projete"] | figure["observe"]
    for corps in (page("/simuler", **_VIE_AU_SALAIRE_MOYEN),
                  site("neutre").rendre("/simuler", _VIE_AU_SALAIRE_MOYEN)[1]):
        texte, rangees = _bilan_de_vie(corps)
        for generation, rangee in rangees.items():
            publie = publies.get(generation[:4])
            lue = rangee["Départ"].partition(" moyenne ")[2]
            assert lue == ("" if publie is None else f"{publie:.1f} ans".replace(".", ",")), (
                generation, rangee["Départ"])
        assert rangees["1930"]["Départ"] == "60 ans moyenne 61,0 ans"
        assert rangees["2005 (gén. Z)"]["Départ"] == "64 ans 11 mois"
        assert "rapport annuel de juin 2026" in texte, texte
        assert "ceux dont la carrière est incomplète attendent" in texte, texte
        assert ("Les autres générations partent ici dès que leur pension de base est entière, "
                "et vous à l'âge que vous avez choisi.") in texte, texte


def test_le_bilan_de_vie_dit_son_unite_et_celle_du_reste_de_la_page(page):
    """Ses euros sont au niveau de vie de l'année de référence, quand la page est
    en euros constants : il le dit, et la même retraite, en euros constants et
    par mois, y est la pension nette que la page donne à cet âge."""
    corps = page("/simuler", **_VIE_AU_SALAIRE_MOYEN)
    texte, rangees = _bilan_de_vie(corps)
    assert "au niveau de vie de 2026" in texte
    assert "en euros constants" in texte.lower()
    debut = corps.index("Partir plus tôt ou plus tard")
    au_meme_age = re.search(r'<th[^>]*scope="row">64 ans<.*?</th><td[^>]*>(.*?)</td>',
                            corps[debut:], re.S)
    assert f"{_texte_lu(au_meme_age.group(1))} par mois" in texte
    assert _texte_lu(au_meme_age.group(1)) != rangees["1982 (vous)"]["Retraite nette"]


def test_le_bilan_de_vie_donne_les_deux_mesures_de_ce_que_rend_un_euro(page):
    """Au niveau de vie, l'unité du COR et de l'Insee, la hausse des salaires
    n'est pas un gain ; en euros constants, celle des graphiques qui circulent et
    du reste de la page, elle en est un. Le tableau donne les deux, et la phrase
    les deux bouts de chacune : un euro rend toujours plus en euros constants, et
    d'autant plus que sa génération a vu monter les salaires."""
    corps = page("/simuler", **_VIE_AU_SALAIRE_MOYEN)
    assert re.findall(r'scope="col">Pour 1(.)€', corps) == ["\u202f", "\u202f"], (
        "l'en-tête étroit coupe la ligne entre 1 et son unité")
    texte, rangees = _bilan_de_vie(corps)
    rapports = {}
    for generation, rangee in rangees.items():
        niveau, constants = (_nombre_lu(rangee[colonne].removesuffix("€"))
                             for colonne in ("Pour 1 € cotisé", _EN_EUROS_CONSTANTS))
        rapports[generation] = constants / niveau
        assert constants > niveau, generation
    assert rapports["1930"] > rapports["1948 (baby-boom)"] > rapports["1965"]
    premiere, derniere = (rangees[_GENERATIONS_DU_BILAN[rang]] for rang in (0, -1))
    for colonne in ("Pour 1 € cotisé", _EN_EUROS_CONSTANTS):
        assert f"{derniere[colonne]} au lieu de {premiere[colonne]}" in texte, (colonne, texte)


def test_le_bilan_de_vie_dit_ce_que_son_net_retire(page):
    """Le net du bilan est celui de la feuille de paie, non un brut moins les
    seules cotisations de retraite. Ce que l'employeur paie d'autre n'est ni
    dans les salaires ni dans les cotisations, et la part de la retraite d'avant
    octobre 1967 est une estimation : la page dit les trois."""
    texte, _ = _bilan_de_vie(page("/simuler", **_VIE_AU_SALAIRE_MOYEN))
    assert "de salaires nets, toutes cotisations et CSG déduites" in texte, texte
    assert "les autres charges de l'employeur" in texte, texte
    assert "Avant octobre 1967" in texte, texte


@pytest.mark.parametrize("change,prevenu", [
    ({}, False), ({"salaire": "0.5"}, True), ({"residence": "ES"}, True)])
def test_le_bilan_de_vie_previent_quand_sa_csg_n_est_pas_celle_du_haut(page, change, prevenu):
    """Le bilan prélève la CSG au taux plein, comme toutes les comparaisons du
    site ; une petite pension en paie moins (CSS, L. 136-8), un non-résident
    n'en paie pas (L. 136-1), et le haut de la page le compte. Là où les deux
    nets diffèrent, la phrase le dit."""
    texte, _ = _bilan_de_vie(page("/simuler", **{**_VIE_AU_SALAIRE_MOYEN, **change}))
    assert ("le haut de la page suit votre cas" in texte) is prevenu, texte


@pytest.mark.parametrize("statut,convention", [
    ("fonctionnaire_etat", True), ("militaire", True),
    ("fonctionnaire_territorial_hospitalier", False), ("salarie_prive_non_cadre", False)])
def test_le_bilan_de_vie_dit_ce_que_valent_les_cotisations_de_l_etat(page, statut, convention):
    """L'État ne cotise pas, il équilibre son régime : ce que le bilan compte pour
    lui est une convention, et sa hausse d'une génération à l'autre aussi. La
    page le dit de ses agents, et d'eux seuls."""
    texte, rangees = _bilan_de_vie(page("/simuler", **{**_VIE_AU_SALAIRE_MOYEN, "statut": statut}))
    assert rangees
    assert ("L'État employeur équilibre son régime" in texte) is convention, texte


def test_le_bilan_de_vie_ne_se_transpose_pas_avec_des_faits_dates(page):
    """Un fait que la saisie date — ici une année sans emploi du relevé
    d'interruptions — ne vaut que pour la génération qui l'a vécu : la phrase
    reste, la comparaison se tait et dit pourquoi."""
    texte, rangees = _bilan_de_vie(page(
        "/simuler", **_VIE_AU_SALAIRE_MOYEN, interruptions="2010:2011:education_enfant"))
    assert "de salaires nets" in texte
    assert rangees == {}
    assert "ne valent que pour votre génération" in texte


def test_le_graphique_du_bilan_de_vie_oppose_cotisations_et_retraite(page):
    """Deux courbes, ce que chaque génération cotise et ce qu'elle touche, et le
    repère de celle du lecteur ; la phrase qui le précède en dit les deux bouts."""
    corps = page("/simuler", **_VIE_AU_SALAIRE_MOYEN)
    figure = re.search(r"<figure.*?</figure>", _depliant_du_bilan_de_vie(corps), re.S)
    assert len(re.findall(r'<path class="courbe"', figure.group(0))) == 2
    assert 'class="bande"' not in figure.group(0)
    assert "Votre génération" in figure.group(0)
    texte, rangees = _bilan_de_vie(corps)
    premiere, derniere = (rangees[_GENERATIONS_DU_BILAN[rang]] for rang in (0, -1))
    for colonne in ("Cotisations retraite", "Retraite nette"):
        ecart = _nombre_lu(derniere[colonne]) / _nombre_lu(premiere[colonne]) - 1
        assert _texte_lu(g.pourcentage(ecart, True, 0)) in texte, colonne
    assert (f"{derniere['Pour 1 € cotisé']} au lieu de {premiere['Pour 1 € cotisé']}"
            in texte), texte
