"""Tests des revues du site du 15 septembre 2026 — l'expérience de
l'utilisateur, la clarté des arguments, l'architecture, la touche IA —, et
de ce qu'elles ont fait naître : l'entrée depuis le site du parti (action
29), la certification datée (action 13), les réglages des pages agrégées.

Détachés de ``test_web.py`` le 30 septembre 2026 ; ce qu'ils partagent avec
lui est dans ``outils_web.py``. La saisie est celle du portage, la seule
(action 161, étape 6) ; ce qui simule une saisie passe par le pont, le moteur
Python sur la carrière que le portage bâtit ; le coût reste au contexte.
"""

from __future__ import annotations

import dataclasses
import html
import itertools
import re
from pathlib import Path
from urllib.parse import parse_qsl

import pytest

from retraite_notionnelle import memoire
from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.cout import COMPOSANTE_GARANTIE
from retraite_notionnelle.donnees.bilan import EcartsFiges
from retraite_notionnelle.donnees.chargement import (
    DonneeInsuffisante,
    charger_periodes_non_travaillees,
)
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.web.site import disponible, module, rendre, site
from outils_pont import saisie_du_portage
from outils_web import (
    FEUILLE_DE_STYLE, PAGES_AGREGEES, SIMULATION_TEMOIN, TITRES, _hors_depliants,
    _prose, contexte, g, liens_internes, montants_du_portage, page, page_et_routeur, pages,
    saisies, vise,
)


#: Le site, en JavaScript : ses pages et ses modules se lisent par node
#: (``web/site.py``), le Python ne les rendant plus depuis la phase 8. Sans
#: node, rien du site ne se lit, et ses tests sont sautés.
pytestmark = pytest.mark.skipif(not disponible(),
                                reason="node absent : le site ne se lit pas sans lui")


# -- la revue du 15 septembre 2026 : le thème « expérience utilisateur » --------


def test_le_glossaire_ne_porte_aucun_chiffre_qui_bouge():
    """Une définition ne porte aucun montant qui dériverait.

    Un plafond, une durée requise, un taux de décote y vieilliraient sans que
    rien ne les recoupe. Les seuls nombres admis sont ceux d'un exemple ou
    d'une date. La table n'est écrite qu'une fois, dans le gabarit du site ;
    elle était recopiée dans le rendu Python, et un test comparait les deux
    copies, jusqu'à ce que la phase 8 retire la seconde.
    """
    for terme, definition in g.GLOSSAIRE.items():
        assert not re.search(r"\d[\d\u202f]{3,}\s*€", definition), (
            f"« {terme} » : un montant en euros dans une définition"
        )


def test_le_jargon_du_relecteur_porte_sa_definition():
    """Les mots que la revue extérieure relevait comme non définis.

    Chacun est un mot du glossaire là où il paraît : sur les résultats du
    simulateur pour le taux de remplacement, le coefficient de conversion, le
    capital notionnel et l'âge de référence ; dans le formulaire, sous un
    point d'interrogation, pour le statut d'affiliation, la table de
    conversion et l'âge de référence ; sur l'accueil pour les trimestres, la
    décote, la surcote et le salaire de référence.
    """
    def termes(corps: str) -> set[str]:
        return set(re.findall(
            r'<span class="terme" role="button" tabindex="0" aria-expanded="false">(.*?)</span>',
            corps,
        ))

    def bulles(corps: str) -> str:
        return " ".join(re.findall(r'<span class="bulle" role="note" popover>(.*?)</span>',
                                   corps))

    resultats = rendre("/simuler", SIMULATION_TEMOIN)[1]
    assert {"taux de remplacement", "coefficient de conversion",
            } <= termes(resultats)
    assert any(mot.startswith("capital notionnel") for mot in termes(resultats))
    # L'appel d'une bulle porte son texte tel quel — c'est du HTML de phrase —,
    # là où le mot du glossaire échappe le sien.
    for cle in ("statut d'affiliation", "table de conversion",
                "part patronale", "indexation"):
        assert g.GLOSSAIRE[cle] in bulles(resultats), cle

    accueil = rendre("/", {})[1]
    assert {"trimestres", "décote", "surcote", "taux plein", "répartition",
            "23 à 25 meilleures années"} <= termes(accueil)
    cout = rendre("/cout", {})[1]
    # Coût s'ouvre sans « répartition » ni « comptes notionnels » depuis le 16
    # novembre 2026 (action 189, étape 2) ; Cas types dit son réglage annuel
    # dans la bulle « Et le niveau général ? », en toutes lettres.
    assert {"part du PIB", "taux de remplacement"} <= termes(cout)
    cas_types = rendre("/cas-types", {})[1]
    assert "réglage annuel" in cas_types[cas_types.index("Et le niveau général ?"):]

# L'âge de référence ne se règle plus, et sa note n'existe plus : la
# conversion des droits acquis était propre aux deux variantes « dès la
# bascule », que le site ne compare plus depuis qu'il est passé à quatre
# systèmes. Le MODÈLE la calcule toujours — voir tests/test_simulateur.py —,
# mais aucune page ne la montre, et il n'y a donc plus rien à vérifier ici.


def test_le_menu_des_statuts_est_groupe_par_famille(page):
    """Soixante-deux options à la file ne se parcourent pas.

    Le menu du premier métier range les statuts sous un ``<optgroup>`` par
    famille, dans l'ordre de ``FAMILLES_STATUT`` ; celui des périodes
    suivantes y ajoute le groupe des périodes sans emploi, en dernier. Chaque
    option reste une option : le script qui grise les statuts fermés les
    parcourt par ``menu.options``, que les groupes ne cachent pas.
    """
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.affiliations import FAMILLES_STATUT, Affiliations

    texte = page("/simuler")
    premier = re.search(r'<select id="statut".*?</select>', texte, re.S).group(0)
    groupes = re.findall(r'<optgroup label="([^"]+)">', premier)
    assert groupes == list(FAMILLES_STATUT.values())
    # Une option par statut que le registre met au menu : le compte se lit
    # dans le registre, et la fiche qui ajoute un statut n'a rien à récrire ici.
    affiliations = Affiliations(RACINE_DONNEES)
    au_menu = [code for code in affiliations.codes if affiliations.au_menu(code)]
    assert premier.count("<option") == len(au_menu) >= 79
    sncf = re.search(r'<optgroup label="Régimes spéciaux">(.*?)</optgroup>', premier).group(1)
    assert 'value="agent_sncf"' in sncf
    prive = re.search(r'<optgroup label="Salariés du privé">(.*?)</optgroup>', premier).group(1)
    assert 'value="salarie_prive_non_cadre"' in prive

    second = re.search(r'<select id="metier2_statut".*?</select>', texte, re.S).group(0)
    assert re.findall(r'<optgroup label="([^"]+)">', second)[-1] == "Sans emploi"
    assert re.match('<select id="metier2_statut" name="metier2_statut"[^>]*>'
                    '<option value="" selected>— aucun —</option><optgroup', second)


def test_la_page_cas_types_ouvre_sur_la_proposition():
    """Le lecteur pressé s'arrêtait sur un contrefactuel.

    Les cinq grilles sont derrière des onglets — des boutons radio, un
    panneau par scénario —, et l'onglet coché à l'ouverture est le scénario
    6. Les quatre autres panneaux sont dans la page, ``hidden`` : là où
    ``:has()`` manque, la page montre le premier et cache les autres.
    """
    corps = rendre("/cas-types", {})[1]
    radios = re.findall(r'<input type="radio" name="grille" id="grille-([^"]+)"( checked)?>',
                        corps)
    assert [code for code, _ in radios] == [
        "notionnel_liberal", "notionnel_retroactif",
        "notionnel_retroactif_employeur",
    ]
    assert [bool(coche) for _, coche in radios] == [True, False, False]
    panneaux = re.findall(r'<div class="panneau" data-onglet="([^"]+)"( hidden)?>', corps)
    assert [code for code, _ in panneaux] == [code for code, _ in radios]
    assert [bool(cache) for _, cache in panneaux] == [False, True, True]
    # Chaque radio porte son libellé, et le premier dit ce qu'il est.
    assert '<label for="grille-notionnel_liberal">4. La proposition</label>' in corps
    # La feuille de style sait montrer chacun des trois panneaux.
    for code, _ in radios:
        assert f'.onglets:has(#grille-{code}:checked) ~ .panneaux > .panneau[data-onglet="{code}"]' in FEUILLE_DE_STYLE, code
    # Et les trois chiffres d'ouverture sont lus sur cette grille-là.
    assert "génération 2000, système 4" in corps


def decomptes_perimes(texte: str) -> list[str]:
    """Les passages du texte qui comptent plus de quatre systèmes, par TROIS
    FORMES : un numéro de système au-delà de quatre, seul ou au bout d'une
    suite (« 2 à 6 », « 3 et 5 ») ; un décompte en toutes lettres suivi d'un
    mot qui désigne les systèmes, « autres » entre les deux ou non ;
    « calculée N fois » ou « calculée de N façons », quel que soit N. Et le
    numéro d'un « scénario » : ce mot est celui du modèle, qui numérote
    autrement, et le site dit « système ». « N fois » seul n'en est pas
    une : c'est un multiplicateur (« cinq fois la cotisation de référence »,
    « près de cinq fois les prix »), sur lequel le contrôle a sonné à tort le
    2 décembre 2026 (geste 8 du diagnostic de la suite)."""
    motifs = (
        r"\b(?:systèmes?|scénarios?) (?:[1-4] (?:à|et) )?[5-9]\b",
        r"\bscénarios? [1-4]\b",
        r"\b(?:cinq|six|sept|huit|neuf) (?:autres )?"
        r"(?:systèmes?|scénarios?|calculs?|montants?|courbes?|barres?|façons?)\b",
        r"calculées? (?:de )?(?!quatre)\w+ (?:fois|façons)",
    )
    return [texte[max(0, t.start() - 50):t.end() + 50]
            for motif in motifs for t in re.finditer(motif, texte, re.I)]


@pytest.mark.parametrize("phrase, faute", [
    ("Votre carrière, calculée six fois", True),
    ("Six calculs pour votre carrière", True),
    ("les six systèmes comparés", True),
    ("le système 5", True),
    ("calculée de cinq façons", True),
    # Trois restes que les formes d'avant laissaient passer, lus sur les pages
    # le 31 décembre 2026 : « les cinq autres systèmes » de la page Coût, les
    # « systèmes 2 à 6 » du formulaire, les « scénarios 3 et 5 » du glossaire.
    ("Les cinq autres systèmes les encaissent tous", True),
    ("systèmes 2 à 6 seulement", True),
    ("dans les scénarios 3 et 5", True),
    ("La cascade du scénario 1", True),
    ("les systèmes 2 et 3", False),
    ("son scénario de référence", False),
    # Un multiplicateur ne compte pas les systèmes : le détecteur a sonné le
    # 2 décembre 2026 sur une citation de la CAVP (geste 8 du diagnostic).
    ("cinq fois la référence", False),
    ("près de cinq fois les prix", False),
    ("six fois le plafond de la sécurité sociale", False),
    ("calculée quatre fois", False),
])
def test_un_decompte_perime_se_reconnait_a_sa_forme(phrase, faute):
    assert bool(decomptes_perimes(phrase)) is faute, decomptes_perimes(phrase)


@pytest.mark.parametrize("chemin", list(TITRES))
def test_aucune_page_ne_compte_plus_de_quatre_systemes(chemin):
    """Le site en compare QUATRE, et doit le dire partout de la même façon.

    Passer de six à quatre a touché cinquante-deux phrases. Les tests de
    structure en ont rattrapé la plupart, et une première version de celui-ci a
    rattrapé « Six calculs pour votre carrière ». Il cherchait des mots — « six
    systèmes », « six montants » — et il a donc laissé passer exactement ce
    qu'il ne cherchait pas : le TITRE de la page Simuler, « Votre carrière,
    calculée six fois », que l'auteur du site a vu avant lui. Plus la carte à
    publier, qui portait la même phrase et qui voyage sans le site autour
    d'elle.

    Il ne cherche donc plus des tournures connues, mais trois formes
    (:func:`decomptes_perimes`).

    Le compte du MODÈLE n'est pas visé : il en calcule toujours six, et les
    commentaires du code le disent. Ce test ne lit que ce qui s'affiche, sur
    les huit routes — c'est là que vivaient les deux phrases fausses.
    """
    corps = rendre(chemin,
                   {"naissance": "1975-01-01"}
                   if chemin == "/simuler" else {})[1]
    texte = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", corps)))

    fautes = decomptes_perimes(texte)
    assert not fautes, f"{chemin} : plus de quatre systèmes comptés — {fautes}"



def test_une_classe_du_bloc_scenario_ne_reprend_pas_un_composant():
    """Une classe du bloc des scénarios ne doit pas être stylée SANS ANCÊTRE.

    La ligne qui décompose le montant de la proposition s'était appelée
    `partage`. Ce nom était déjà celui de la barre de boutons de partage, dont
    la règle — sans ancêtre, donc applicable partout — porte un filet or de
    3 px sur toute la largeur : le filet est venu se tirer en travers du bloc,
    entre le montant et sa barre, et rien dans le HTML ne l'expliquait. La
    règle était à six cents lignes de là, dans un composant sans rapport.

    Le discriminant est exactement celui-là : une classe stylée sous un ancêtre
    (`.engagements .chiffre`) ne peut pas descendre ici, une classe stylée nue
    (`.partage`) le peut. `barre` fait exception, et c'est voulu : c'est le
    composant que le bloc emploie, pas un nom qu'il lui reprend.
    """
    import re

    feuille = re.sub(r"/\*.*?\*/", "", FEUILLE_DE_STYLE, flags=re.S)
    selecteurs = [
        " ".join(morceau.split())
        for tete in re.findall(r"(?:^|\})\s*([^{}@][^{}]*?)\{", feuille, re.S)
        for morceau in tete.split(",")
    ]
    for classe in ("entete", "titre", "montant", "chiffre", "somme", "unite",
                   "annuel", "glose", "composition", "capitalise"):
        nues = [s for s in selecteurs if re.match(rf"^\.{classe}\b", s)]
        assert not nues, (
            f".{classe} est stylée sans ancêtre par {nues} : la règle "
            "s'appliquera aussi dans le bloc des scénarios, qui pose cette "
            "classe, sans que rien ne le montre à la lecture du HTML"
        )


def test_les_pages_longues_portent_leur_plan():
    """Un plan déduit des sections, et qui les ouvre sans toucher à l'adresse.

    Coût et Données listent, sous leurs trois chiffres, chaque carte et chaque
    section repliée qu'elles contiennent ; chaque lien porte l'adresse de la
    page et la section derrière le `#` (``./#cout-bilan``), et la section porte
    cet identifiant. Les autres pages, courtes, n'ont pas de plan.
    """
    for chemin, attendus in (
        ("/cout", ["cout-bilan", "cout-provenance", "cout-flux", "cout-depenses",
                   "cout-ressources",
                   "cout-transferts", "cout-scenarios", "cout-esperance-vie",
                   "cout-demographie",
                   "cout-cascade",
                   "cout-equilibre", "cout-postes",
                   "cout-dette", "cout-bilan-compte", "cout-fonds",
                   "cout-frise", "cout-garantie", "cout-capitalisation", "cout-poids", "cout-sources",
                   "cout-limites"]),
    ):
        corps = rendre(chemin, {})[1]
        plan = re.search(r'<nav class="plan" aria-label="Dans cette page">.*?</nav>', corps, re.S)
        assert plan, f"{chemin} : pas de plan"
        liens = re.findall(r'<a href="([^"]+)" data-vers="([^"]+)">', plan.group(0))
        assert [vers for _, vers in liens] == attendus
        assert [href for href, _ in liens] == [f"./#{vers}" for vers in attendus]
        for identifiant in attendus:
            assert f' id="{identifiant}"' in corps, identifiant
        # Le plan vient APRÈS les trois chiffres : le résultat d'abord, la
        # carte ensuite.
        assert corps.index('<div class="fiches reperes">') < corps.index('<nav class="plan"')
    for chemin in ("/", "/cas-types", "/methode", "/simuler"):
        assert '<nav class="plan"' not in rendre(chemin, {})[1], chemin

    from pathlib import Path

    page_html = page_et_routeur()
    assert 'closest("a[data-vers]")' in page_html and "noeud.open = true" in page_html


def test_l_inventaire_est_une_table_qui_se_filtre_et_se_trie(contexte):
    """Quatre-vingt-neuf régimes en cinq tableaux de prose ne se cherchaient
    qu'au Ctrl+F.

    Une seule table, chaque ligne portant sa famille et sa couverture en
    ``data-``, un champ de recherche et deux menus devant elle, des en-têtes
    qui sont des boutons de tri. Sans script, elle se lit entière. Elle est
    sur la page « Les régimes de retraite » depuis le 21 novembre 2026, et non plus sur
    Méthode : la liste de tous les régimes est la suite des caisses.
    """
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.regimes import charger_inventaire

    corps = rendre("/regimes", {})[1]
    lignes = charger_inventaire(RACINE_DONNEES)
    table = re.search(r'<table id="inventaire">.*?</table>', corps, re.S).group(0)
    rangs = re.findall(r'<tr data-famille="([^"]+)" data-couverture="([^"]+)" data-fiabilite="[^"]*" data-code="[^"]+">', table)
    assert len(rangs) == len(lignes)
    assert [famille for famille, _ in rangs] == [l.famille for l in lignes]
    assert table.count('<button type="button" class="tri"') == 8
    assert 'data-cible="inventaire"' in corps
    assert 'id="inventaire-recherche"' in corps and 'data-filtre="texte"' in corps
    assert 'id="inventaire-famille"' in corps and 'id="inventaire-couverture"' in corps
    assert (f'data-compte-de="inventaire" data-unite="lignes">{len(lignes)} lignes</p>'
            in corps)
    # Une couverture qu'aucune ligne ne porte n'est pas proposée au filtre, et
    # chacune de celles que l'inventaire porte l'est.
    selecteur = re.search(r'<select id="inventaire-couverture".*?</select>', corps, re.S).group(0)
    proposees = set(re.findall(r'<option value="([^"]+)"', selecteur))
    assert proposees == {ligne.couverture for ligne in lignes}
    # La fiabilité de chaque fiche calculée est dans la ligne du régime.
    catalogue = {r.code: str(r.fiabilite) for r in contexte.simulateur().catalogue}
    for ligne in lignes:
        if ligne.couverture in ("modelise", "partiel"):
            assert ligne.code in catalogue, ligne.code
    assert ">certifiee<" in table or ">haute<" in table
    # Et l'inventaire ne s'impose toujours pas : il reste replié.
    assert '<table id="inventaire">' not in _hors_depliants(corps)

    from pathlib import Path

    page_html = page_et_routeur()
    assert 'closest?.(".filtres[data-cible]")' in page_html
    assert 'closest("th > button.tri")' in page_html and 'setAttribute("aria-sort"' in page_html


def test_l_inventaire_nomme_le_gestionnaire_de_chaque_regime():
    """Le 7 novembre 2026, le propriétaire le demande (action 188, étape 3) :
    la table des régimes dit qui gère chacun — la caisse, le service ou le
    fonds —, d'après `data/reference/regimes/_gestionnaires.yaml`, et à qui il
    en confie la gestion quand il ne la fait pas lui-même ; la phrase qui
    l'ouvre compte les organismes des régimes qui ont une fiche."""
    import html

    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.caisses_du_site import regimes_des_fiches
    from retraite_notionnelle.donnees.regimes import charger_gestionnaires, charger_inventaire

    corps = rendre("/regimes", {})[1]
    table = re.search(r'<table id="inventaire">.*?</table>', corps, re.S).group(0)
    assert ">Géré par<" in table
    organismes = charger_gestionnaires(RACINE_DONNEES)
    lignes = charger_inventaire(RACINE_DONNEES)
    rangs = [html.unescape(r) for r in re.findall(r"<tr data-famille=.*?</tr>", table, re.S)]
    assert len(rangs) == len(lignes)
    par_code = {ligne.code: rang for ligne, rang in zip(lignes, rangs)}
    for ligne in lignes:
        for code in ligne.gestionnaires:
            assert organismes[code].nom in par_code[ligne.code], (ligne.code, code)
    # L'arrêté du 9 mai 1995 : l'APC liquide et paie les pensions de la SEITA.
    assert "Association pour la prévoyance collective (APC)" in par_code["seita"]
    # La CNRACL confie sa gestion à la Caisse des dépôts.
    assert "gestion confiée à : Caisse des dépôts et consignations" in par_code["cnracl"]
    assert "gestion confiée à" not in par_code["regime_general"]
    # Le même compte que le titre de la page : les lignes qui ont une fiche.
    vivantes = [l for l in lignes if l.code in regimes_des_fiches(RACINE_DONNEES)]
    actifs = {code for ligne in vivantes for code in ligne.gestionnaires}
    texte = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", corps)).split())
    assert (f"{len(actifs)} organismes gèrent les {len(vivantes)} lignes qui ont une fiche"
            in texte)
    assert "blob/main/data/reference/regimes/_gestionnaires.yaml" in corps


def test_aucun_chemin_de_fichier_n_est_cite_en_texte_brut():
    """« docs/limites.md » se lisait sans qu'on puisse l'ouvrir : chaque renvoi
    à un document du dépôt est un lien vers ce document."""
    for chemin in TITRES:
        corps = rendre(chemin, {})[1]
        for cite in re.findall(r"<code>(docs/[^<]+|scripts/[^<]+|data/[^<]+)</code>", corps):
            assert False, f"{chemin} : « {cite} » cité en texte brut"


# -- la revue du 15 septembre 2026 : le thème « clarté des arguments » ----------


def test_la_cle_de_lecture_des_cas_types_precede_les_chiffres():
    """Le scénario 6 affiche des écarts rouges : la clé dit contre quoi ils se lisent.

    La clé était sur la page Coût ; elle est en tête de Cas types, AVANT les
    trois chiffres d'ouverture et les grilles, et dit de quel côté de un se
    trouve le réglage annuel de la proposition. Elle renvoie à la section de
    Coût qui le chiffre.

    Elle a ouvert sur « ces pourcentages ne sont pas des baisses de pension »
    jusqu'au 23 septembre 2026, jour où l'accueil s'est mis à dire l'ordre de
    grandeur de la baisse, lu sur cette même grille. Elle dit désormais contre
    quoi ils se lisent — la promesse du système actuel —, et ne peut plus
    démentir, un clic plus loin, ce que l'accueil affirme.
    """
    corps = rendre("/cas-types", {})[1]
    cle = corps.index("Ces pourcentages comparent deux promesses")
    assert cle < corps.index('<div class="fiches reperes">')
    assert cle < corps.index('<div class="panneaux">')
    assert "Pour la proposition, ce facteur est " in corps
    assert 'data-vers="cout-equilibre"' in corps
    assert "Ces pourcentages comparent deux promesses" in _hors_depliants(corps)
    assert "ne sont pas des baisses" not in corps


def _reglage_proposition_attendu(contexte):
    """Le coefficient de la proposition, recalculé ici sans passer par la page."""
    solde = contexte.cout().solde
    debut, fin = solde.premiere_annee_projetee, solde.derniere_annee
    coefficients = {annee: solde.annee(annee).coefficient("notionnel_liberal")
                    for annee in range(debut, fin + 1)}
    annee_minimum = min(coefficients, key=coefficients.get)
    return debut, fin, coefficients, annee_minimum


def test_cas_types_dit_du_reglage_ce_que_le_solde_dit(contexte):
    """La phrase de Cas types se calcule ; elle ne s'écrit plus.

    Le 19 septembre 2026 au soir, la page affirmait en texte fixe que le
    coefficient d'équilibre de la proposition « est supérieur à un chaque
    année ». Le 20 au matin, quatre changements du modèle de coût l'avaient
    fait passer sous un sur les quarante-cinq années projetées, et la page
    Coût du même site le chiffrait à 0,92 en 2070 pendant que Cas types
    promettait une marge. Le parcours de présentation demandait de lire la
    phrase à voix haute. Ce test lit le solde, en déduit la phrase attendue,
    et exige que Cas types et Coût la portent toutes les deux.
    """
    debut, fin, coefficients, annee_minimum = _reglage_proposition_attendu(contexte)
    sous_un = sum(1 for c in coefficients.values() if c < 1.0)
    cas_types = rendre("/cas-types", {})[1]
    cout = rendre("/cout", {})[1]
    minimum = g.nombre(coefficients[annee_minimum], 2)
    # Assez de décimales pour qu'un coefficient autre que un ne s'écrive pas
    # 1,00 : le plus bas depuis la TVA à taux unique, 0,999 en 2044 ; le
    # dernier depuis qu'il frôle un, de part et d'autre (action 138, étape 7).
    precis = g.nombre(coefficients[annee_minimum],
                      pages.decimales_hors_de_un(coefficients[annee_minimum]))
    dernier = g.nombre(coefficients[fin], pages.decimales_hors_de_un(coefficients[fin]))

    if sous_un == 0:
        assert (f"supérieur à un sur chacune des années projetées, de {debut} à {fin}"
                in cas_types)
        assert "à prélèvement égal, le système a de la marge" in cas_types
        assert "inférieur à un" not in cas_types
        assert f"Les {dernier} de la proposition en {fin} disent une marge" in cout
    elif sous_un == len(coefficients):
        assert f"inférieur à un de {debut} à {fin}" in cas_types
        assert f"{precis} au plus bas en {annee_minimum}" in cas_types
        assert f"{dernier} en {fin}" in cas_types
        assert "le coût de la transition au taux unique" in cas_types
        assert "supérieur à un chaque année" not in cas_types
        assert f"Les {dernier} de la proposition en {fin} disent un manque" in cout
        assert f"son plus bas, {minimum} en {annee_minimum}" in cout
    else:
        assert f"inférieur à un {sous_un} années sur {len(coefficients)}" in cas_types
        assert f"{precis} en {annee_minimum}" in cas_types
        assert f"{dernier} en {fin}" in cas_types
        assert f"son plus bas, {precis} en {annee_minimum}" in cout
    # Un plus bas d'avant la fin des étapes se dit pour ce qu'il est : la recette
    # y a déjà baissé, celle de l'État en 2026 puis celle du privé en 2030, les
    # pensions servies pas encore.
    en_chemin = ("Ce plus bas est celui de la transition : les recettes y baissent d'un coup, "
                 "les pensions servies par étapes.")
    for page in (cas_types, cout):
        assert (en_chemin in " ".join(html.unescape(page).split())
                ) is (sous_un < len(coefficients) and annee_minimum < FIN_DES_ETAPES)
    # Et dans aucun cas la page ne lit plus un coefficient comme une économie.
    assert "comme\nune économie" not in cout
    assert "Le coefficient se lit dans les deux sens" in cout


@pytest.mark.parametrize("annees, attendu", [
    ([2026], "en 2026"),
    ([2026, 2027, 2028], "de 2026 à 2028"),
    ([2026, 2027, 2028, 2032], "de 2026 à 2028 et en 2032"),
    ([2026, 2028, 2030, 2031], "en 2026, en 2028 et de 2030 à 2031"),
])
def test_des_annees_s_ecrivent_en_plages_qui_se_suivent(annees, attendu):
    """Une plage ne réunit que des années qui se suivent : la page Coût disait
    « de 2026 à 2032 » quand 2029, 2030 et 2031 n'y étaient pas."""
    assert pages.plages_d_annees(annees) == attendu


def test_la_page_cout_nomme_les_annees_ou_la_seconde_lecture_allege(contexte):
    """La page nomme toutes les années de dérive sous un et les deux
    extrêmes du rapport, même lorsqu'ils précèdent la dernière année."""
    avenir = contexte.cout().avenir
    derives = {ligne.annee: ligne.derive for ligne in avenir.projetees()
               if ligne.annee > avenir.premiere_annee_projetee}
    sous = sorted(annee for annee, derive in derives.items() if derive < 1.0)
    assert sous, "la phrase a changé de forme : la relire"
    phrase = _lu(rendre("/cout", {})[1])
    for fonction in (min, max):
        annee = fonction(derives, key=derives.get)
        valeur = f"{derives[annee]:.3f}".replace(".", ",")
        assert f"{valeur} en {annee}" in phrase
    plages = re.search(r"La seconde lecture allège la dépense (.*?), de [0-9],", phrase)
    assert plages
    annees = [annee for de, a in re.findall(
        r"(?:de|en) (\d{4})(?: à (\d{4}))?", plages.group(1))
        for annee in range(int(de), int(a or de) + 1)]
    assert annees == sous


def test_la_page_cout_dit_l_annee_ou_la_dette_se_lit_le_moins_bien(contexte):
    """L'écart qui fait les deux lectures de la dette se dit l'année où il est le
    plus grand : à l'horizon il peut être nul, et la page écrivait « −0,00 % »."""
    cout = contexte.cout()
    derives = {ligne.annee: ligne.derive - 1 for ligne in cout.avenir.projetees()}
    annee = max(derives, key=lambda a: abs(derives[a]))
    signe = "+" if derives[annee] > 0 else "−"
    texte = _lu(rendre("/cout", {})[1])
    ecart = f"{signe}{abs(100 * derives[annee]):.1f} %".replace(".", ",")
    phrase = re.search(r"À même point de départ, .*? réserves\.", texte)
    assert phrase and f"{ecart} en {annee}" in phrase.group(0).replace("-", "−"), (ecart, annee)


@pytest.mark.parametrize("coefficient, manque, attendu", [
    (0.91, 220, "n'en paient que 91 %"),
    (0.9966, 6, "n'en paient que 99,7 %"),
    (1.04, 0, "couvrent ce montant 1,0 fois"),
])
def test_ce_qui_manque_ne_s_ecrit_jamais_cent_pour_cent(coefficient, manque, attendu):
    """« Les recettes du système n'en paient que 100 % », sous une ligne qui dit
    qu'il manque 6 € par mois : le coefficient, tout près de un, s'arrondissait
    contre sa phrase."""
    glose = _lu(pages.glose_financement({"coefficient": coefficient, "manque": manque}))
    assert glose.endswith(attendu), glose


def _reglage(dernier, sous_un, minimum=0.8315, annee_minimum=2048):
    """Un réglage de la proposition posé à la main, de 2026 à 2070, sous les
    noms que le portage lui donne (``reglageProposition``)."""
    return {"debut": 2026, "fin": 2070, "premier": 0.9128, "dernier": dernier,
            "minimum": minimum, "anneeMinimum": annee_minimum,
            "sousUn": sous_un, "total": 45}


def _lu(fragment: str) -> str:
    """Ce qu'on lit d'un fragment de page : balises ôtées, espaces repliées,
    l'espace fine d'avant « % » comprise."""
    texte = html.unescape(re.sub(r"<[^>]+>", " ", fragment)).replace(" ", " ")
    return re.sub(r"\s+", " ", texte).strip()


@pytest.mark.parametrize("dernier, sous_un, cas_types, cout", [
    # Le coefficient de 2070 le 19 octobre 2026 (action 138, étape 7), à deux
    # moments du jour : les pages écrivaient « jusqu'à 1,00 » et « une marge de
    # 0 % ».
    (1.0013, 44, "jusqu'à 1,001 en 2070",
     "Les 1,001 de la proposition en 2070 disent une marge de 0,1 %"),
    (1.0026, 44, "jusqu'à 1,003 en 2070",
     "Les 1,003 de la proposition en 2070 disent une marge de 0,3 %"),
    # À plus d'un demi-centième de un, deux décimales suffisent.
    (1.0063, 44, "jusqu'à 1,01 en 2070",
     "Les 1,01 de la proposition en 2070 disent une marge de 1 %"),
    # Sous un, ce que les pages faisaient déjà : 0,998 le 16 octobre 2026.
    (0.9984, 45, "0,998 en 2070",
     "Les 0,998 de la proposition en 2070 disent un manque de 0,2 %"),
])
def test_un_coefficient_tout_juste_au_dessus_de_un_ne_s_ecrit_pas_1_00(
        dernier, sous_un, cas_types, cout):
    """Au-dessus de un comme au-dessous, assez de décimales pour qu'un
    coefficient qui n'est pas un ne s'écrive pas 1,00.

    Le 19 octobre 2026, l'ex-invalide de la Cnav a fait passer celui de la
    proposition en 2070 de 0,9955 à 1,0013 : Cas types écrivait « supérieur
    les autres, jusqu'à 1,00 en 2070 », Coût « Les 1,00 de la proposition en
    2070 disent une marge de 0 % », une marge chiffrée à rien. Sous un, les
    deux pages prenaient les décimales qu'il faut depuis la TVA à taux unique ;
    au-dessus, elles s'en tenaient à deux.
    """
    r = _reglage(dernier, sous_un)
    assert cas_types in _lu(pages._lecture_reglage_proposition(r))
    assert cout in _lu(pages._note_lecture_coefficient(r))


def test_la_phrase_du_reglage_tient_quel_que_soit_le_signe():
    """Le coefficient de 2070 change de côté de un au gré du modèle — dessous
    le 16 octobre 2026, dessus le 19, d'un millième —, et la phrase de Cas
    types change de branche avec lui. Ce jour-là, rien du site ne doit tomber :
    les trois branches finissent sur la même phrase, celle que cite l'entrée
    ``cas_types.coefficient_sous_un`` du catalogue des affirmations ; aucune
    ne met en gras ce que le catalogue devrait suivre ; et la page tient son
    budget de lecture sous la plus longue des trois.
    """
    import yaml

    from test_web import BUDGETS_DE_LECTURE, _mots

    catalogue = Path(__file__).resolve().parents[1] / "data/reference/site/affirmations.yaml"
    extrait = next(entree["extrait"] for entree in
                   yaml.safe_load(catalogue.read_text(encoding="utf-8"))["affirmations"]
                   if entree["id"] == "cas_types.coefficient_sous_un")
    phrases = {nom: pages._lecture_reglage_proposition(r) for nom, r in {
        "dessus partout": _reglage(1.05, 0, minimum=1.02, annee_minimum=2026),
        "dessous partout": _reglage(0.9984, 45),
        "dessous sauf en 2070": _reglage(1.0013, 44),
    }.items()}
    for nom, phrase in phrases.items():
        assert extrait in _lu(phrase), nom
        assert "<strong" not in phrase, nom
    # La page telle qu'elle est, sa branche remplacée par la plus longue.
    affichee = pages._lecture_reglage_proposition(
        pages._reglage_proposition(site().contexte.cout().solde, FIN_DES_ETAPES))
    # Depuis le 16 novembre 2026, elle est dans la bulle « Et le niveau
    # général ? » (action 189, étape 2) : sa longueur ne pèse plus sur le
    # budget de la page.
    corps = rendre("/cas-types", {})[1]
    visible = _hors_depliants(corps)
    assert affichee in corps and affichee not in visible
    prose = _mots(re.sub(r"<table\b.*?</table>", " ", visible, flags=re.S))
    assert prose <= BUDGETS_DE_LECTURE["/cas-types"][0]


def test_le_README_donne_le_solde_que_la_page_cout_calcule(contexte):
    """Le tableau du README (section « Un coût n'est pas un solde ») est celui
    de la page Coût, ligne par ligne.

    Il a été faux plusieurs jours de suite : −1,93 % et 0,89 pour la
    proposition quand le site affichait −1,52 % et 0,92, et 1,87 pour le
    scénario 3 deux paragraphes après un tableau qui disait 1,64. La section
    est devenue une zone `etat` de `zones.yaml`, et ses nombres portent une
    ancre que la sonde `mesure` recalcule ; ce test reste, parce qu'il
    confronte le README à la PAGE et non au modèle — deux chemins qui
    pourraient diverger. Il lit les nombres sous leurs ancres.
    """
    from pathlib import Path

    from retraite_notionnelle.cout import SCENARIOS

    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    solde = contexte.cout().solde
    # Le PIB par lequel la page convertit une part en milliards : celui des
    # comptes du site, que sa règle lit.
    comptes = site().contexte.comptes()
    observe = solde.annee(solde.derniere_annee_observee)
    horizon = solde.annee(solde.derniere_annee)

    # Les deux soldes se lisent en part du PIB ET en milliards, sur la page
    # (« −0,17 % · −5,1 Md € ») comme dans le README (« −0,17 % du PIB,
    # −5,1 Md€ ») : la normalisation efface la seule différence, la typographie.
    def normaliser(texte: str) -> str:
        texte = re.sub(r"<!--.*?-->", "", texte)
        return (texte.replace("**", "").replace("−", "-").replace(" du PIB", "")
                .replace("\u202f", " ").replace("\u00a0", " ")
                .replace(" \u00b7 ", ", ").replace("Md €", "Md€").strip())

    for numero, (scenario, _libelle) in enumerate(SCENARIOS, start=1):
        ligne = re.search(rf"^\| {numero}\. [^|]*\|([^|]*)\|([^|]*)\|([^|]*)\|$",
                          readme, re.M)
        assert ligne, f"le README n'a plus de ligne {numero} dans le tableau des soldes"
        moyen = solde.solde_moyen(scenario, solde.premiere_annee_projetee,
                                  solde.derniere_annee)
        attendu = [
            pages._part_et_milliards(
                observe.solde(scenario),
                observe.solde(scenario) * pages._pib_de_conversion(comptes, observe.annee),
                decimales=2, signe=True),
            pages._part_et_milliards(
                moyen, moyen * pages._pib_de_conversion(comptes, solde.derniere_annee),
                decimales=2, signe=True),
            g.nombre(horizon.coefficient(scenario), 2),
        ]
        assert [normaliser(c) for c in ligne.groups()] == [normaliser(a) for a in attendu], (
            f"ligne {numero} du README : {ligne.groups()} ; la page Coût dit {attendu}")

    coefficient_3 = g.nombre(horizon.coefficient("notionnel_prospectif"), 2)
    economie_3 = g.pourcentage(1 - 1 / horizon.coefficient("notionnel_prospectif"), decimales=0)
    assert normaliser(
        f"Lire les {coefficient_3} du\nscénario 3 en {solde.derniere_annee} comme "
        f"une économie de {economie_3}") in normaliser(readme), (
        "la phrase du README sur le scénario 3 ne dit plus ce que dit le tableau")


def test_les_comparaisons_rappellent_que_le_systeme_actuel_derive(contexte):
    """« Aujourd'hui » n'est pas un point fixe, et les tableaux le disent.

    Cas types sous ses grilles, Coût dans la section des six systèmes : le
    solde du système actuel, observé puis projeté par le COR, est écrit à côté
    de la comparaison, avec les deux années. Les nombres viennent des comptes,
    pas d'une constante.
    """
    comptes = contexte.comptes()
    obs = comptes.derniere_annee_observee
    horizon = comptes.derniere_annee
    attendu_obs = g.pourcentage(-comptes.solde(obs), decimales=2)
    attendu_horizon = g.pourcentage(-comptes.solde(horizon), decimales=2)
    assert horizon > obs + 20, "les comptes ne portent plus la projection"

    cas_types = rendre("/cas-types", {})[1]
    rappel = re.search(r"« Aujourd'hui » n'est pas un point fixe.*?</p>",
                       cas_types, re.S)
    assert rappel, "Cas types ne rappelle plus la trajectoire du système actuel"
    assert f"{attendu_obs} du PIB en {obs}" in rappel.group(0)
    assert f"{attendu_horizon} en {horizon}" in rappel.group(0)
    assert "système\nqui dérive" in rappel.group(0)
    assert rappel.start() > cas_types.index('<div class="panneaux">')

    cout = rendre("/cout", {})[1]
    assert "comparer un autre système à lui, c'est le\ncomparer à un système qui dérive" in cout
    assert f"{attendu_obs}\ndu PIB en {obs}" in cout


def test_chaque_tableau_de_scenarios_distingue_proposition_et_contrefactuel():
    """Un badge là où l'erreur de lecture se produit, non dans un préambule.

    Sur Cas types, chaque panneau porte le sien dans son titre ; sur Coût, les
    neuf tableaux qui alignent les systèmes le portent en tête de ligne.
    Le système actuel n'en a pas : c'est la référence.
    """
    cas_types = rendre("/cas-types", {})[1]
    titres = re.findall(r'<div class="panneau" data-onglet="([^"]+)"[^>]*><h2>.*?'
                        r'<span class="badge (\w+)">', cas_types)
    assert titres == [("notionnel_liberal", "proposition")] + [
        (code, "contrefactuel") for code in ("notionnel_retroactif",
                                             "notionnel_retroactif_employeur")]

    cout = rendre("/cout", {})[1]
    lignes = re.findall(r'<th class="" scope="row">(\d)\. [^<]*(?:<span class="badge (\w+)">)?',
                        cout)
    # Neuf tableaux à quatre lignes : le passé, l'avenir, l'espérance de vie,
    # la fécondité et les migrations (action 138, étape 7), l'équilibre et ses
    # leviers (action 138, étape 3), la dette, le bilan du compte (action 138,
    # étape 19).
    assert lignes.count(("1", "")) == 9, lignes
    assert lignes.count(("4", "proposition")) == 9
    for numero in "23":
        assert lignes.count((numero, "contrefactuel")) == 9, numero
    assert ".badge.proposition" in FEUILLE_DE_STYLE


def test_les_pages_techniques_s_ouvrent_en_langage_courant():
    """Trois ou quatre phrases simples avant le détail, sur Coût, Méthode et
    Données — et elles se lisent sans rien déplier."""
    for chemin, phrase in (
        ("/cout", "ont coûté un peu plus qu&#x27;elles n&#x27;ont rapporté"),
        ("/methode", "Votre pension sera votre\ncompte divisé par le nombre d&#x27;années"),
    ):
        corps = rendre(chemin, {})[1]
        resume = re.search(r'<div class="note resume"><strong>En clair\.</strong>(.*?)</div>',
                           corps, re.S)
        assert resume, f"{chemin} : pas de résumé en langage courant"
        assert phrase in resume.group(0).replace("'", "&#x27;"), chemin
        texte = re.sub(r"<[^>]+>", "", resume.group(1))
        phrases = [p for p in re.split(r"(?<=[.!?])\s", texte.strip()) if p]
        assert 3 <= len(phrases) <= 5, f"{chemin} : {len(phrases)} phrases"
        if '<div class="fiches reperes">' in corps:
            assert resume.start() < corps.index('<div class="fiches reperes">'), chemin
        assert "En clair." in _hors_depliants(corps)
    # La partie « D'où viennent les chiffres » de Méthode et sources, qui a été
    # la page Sources, garde sa phrase en langage courant : elle est devenue
    # l'introduction de la partie, une page ne portant qu'un « En clair ».
    methode = rendre("/methode", {})[1]
    sources = methode[methode.index('<h2 id="sources" tabindex="-1">'):]
    assert "viennent des\ninstitutions qui les produisent" in sources
    assert methode.count("<strong>En clair.</strong>") == 1


def test_l_autocritique_de_la_page_cout_est_un_encart_de_vigilance():
    """La comparaison à la projection du COR est un gage de sérieux : elle est
    marquée comme un point de vigilance, non noyée dans un paragraphe. Ses
    nombres sont ceux du calcul, et l'écart reste sous quatre dixièmes de
    point de PIB : 0,355 au plus, en 2039, le 31 décembre 2026."""
    comptes = ComptesRetraite(RACINE_DONNEES)
    avenir = memoire.cout(Parametres(), comparaison=True).avenir
    parts = avenir.parts_pib_champ_cor(comptes)
    tetes, pension = avenir.decomposition_service(2025)[2070]
    ecarts = {annee: 100 * abs(parts[annee] - comptes.depense(annee)) for annee in parts}
    pic = max(ecarts, key=ecarts.get)

    def pourcent(part: float, decimales: int = 2) -> str:
        return f"{100 * part:.{decimales}f} %".replace(".", ",")

    corps = rendre("/cout", {})[1]
    encart = re.search(r'<div class="note vigilance"><strong>Point de vigilance : le '
                       r"modèle et le COR\s+partent de dépenses différentes\.</strong>(.*?)</div>", corps, re.S)
    assert encart, "le point de vigilance a disparu"
    texte = _lu(encart.group(1))
    assert "naissances sur les douze mois" in texte
    assert "dès son mois d'ouverture" in texte
    assert "on estime la hausse du minimum vieillesse" in texte
    assert (f"à {pourcent(parts[2025])} du PIB, contre {pourcent(comptes.depense(2025))} "
            "au COR") in texte
    for annee in (2040, 2070):
        assert (f"En {annee}, elle donne {pourcent(parts[annee])} contre "
                f"{pourcent(comptes.depense(annee))} au COR") in texte
    assert "chez le COR" in texte and "dans le modèle" in texte
    assert f"{pourcent(tetes - 1, 1)} de retraités en plus" in texte
    assert f"recule de {pourcent(1 - pension, 1)}" in texte
    assert ecarts[pic] < 0.4
    assert f"{ecarts[pic]:.3f} point de PIB en {pic}".replace(".", ",") in texte
    assert "carrières longues et les départs avec décote ou surcote" in texte
    note = re.search(r"docs/feuille_de_route/197/[\w-]+\.md", encart.group(1))
    assert note and (RACINE_DONNEES.parent / note.group(0)).is_file(), note
    assert ".note.vigilance" in FEUILLE_DE_STYLE


# -- action 29 : l'entrée, pour qui arrive du site du parti --------------------


def test_l_accueil_ouvre_sur_ses_arguments_puis_sur_le_simulateur():
    """Un visiteur lit d'abord ce que le programme lui apporte, puis peut le
    calculer : le formulaire court du simulateur vient juste après les six
    arguments.

    Depuis la refonte en affiche, ce n'est plus un bloc qui dit « simulez » et
    renvoie ailleurs : c'est LE FORMULAIRE LUI-MÊME, court, en crème. Il était
    posé sous le titre, avant les engagements, la preuve à hauteur de la
    promesse. Le 9 novembre 2026, le propriétaire le fait passer après eux :
    « On est trop technique, trop long, trop nerd. Il faut quelque chose qui
    donne envie à tous les électeurs » ; le premier écran dit le principe et
    ce qu'il apporte, et le formulaire suit (action 189, étape 2).

    Il est hors de tout dépliant, il porte l'adresse du simulateur, et le
    rappel du bas de page reste. Dans le cadre que le site du parti ouvre sur
    cette page, le titre du simulateur est masqué par l'hôte : ce bloc est
    alors la seule chose qui dise « simulez »."""
    corps = rendre("/", {})[1]
    visible = _hors_depliants(corps)
    formulaire = visible.index('<form class="creme simulateur-court"')
    engagements = visible.index('<section class="engagements"')
    affiche = visible.index('<div class="affiche">')
    assert affiche < engagements < formulaire
    # Il soumet vers le simulateur, et ses champs sont ceux du grand
    # formulaire : c'est la même adresse qui les reçoit.
    entete = visible[formulaire:visible.index("</form>", formulaire)]
    assert f'action="{g.lien("/simuler")}"' in entete
    assert "Et vous, ça donne combien" in entete
    # Les champs se lisent sur le corps brut : `_hors_depliants` vide les
    # menus déroulants de leurs options, et emporte l'attribut du `<select>`.
    brut = corps[corps.index('<form class="creme simulateur-court"'):]
    brut = brut[:brut.index("</form>")]
    for champ in ("naissance", "debut", "statut", "liquidation"):
        assert f'name="{champ}"' in brut, f"le champ {champ} manque"
    bouton = f'<a class="bouton" href="{g.lien("/simuler")}">'
    # Le bouton du simulateur se lit deux fois depuis le 9 novembre 2026
    # (action 189, étape 5) : sous le chapeau de l'affiche, comme sur le site
    # du parti, et au rappel du bas de page, dans la carte d'appel.
    assert visible.count(bouton) == 2, "l'affiche ou le rappel du bas de page a perdu son bouton"
    assert visible.index(bouton) < engagements
    assert visible.rindex(bouton) > visible.index('<div class="carte-appel">') > formulaire
    assert ".simulateur-court .grille" in FEUILLE_DE_STYLE


def _en_clair(fragment: str) -> str:
    """Le texte d'un fragment de page, sans balises ni espaces typographiques."""
    texte = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    return " ".join(texte.replace(" ", " ").replace(" ", " ").split())


#: Les six arguments de l'accueil, mot pour mot, tels que le propriétaire les a
#: arrêtés le 9 novembre 2026 : le repère en or, la phrase, la précision. Les
#: montants sont ceux de la garantie (décision 65 : 1 050 € seul, 800 € chacun
#: en couple, à 65 ans) et de la part placée (5 %).
ARGUMENTS_DE_L_ACCUEIL = [
    ("1 compte", "à votre nom, en euros.",
     "Vous voyez votre solde comme sur un relevé bancaire."),
    ("5 %", "de votre salaire, placés à votre nom.",
     "Cette part vous appartient : si vous décédez avant votre retraite, elle "
     "revient à vos héritiers."),
    ("1 050 €", "par mois au minimum pour qui vit seul, 800 € chacun en couple.",
     "Dès 65 ans, pour chacun, sans regarder les revenus du conjoint. "
     "Comment il est financé"),
    ("Vos enfants", "et petits-enfants auront leur retraite.",
     "Leur cotisation ne montera pas, et la même règle fera leur pension."),
    ("1 règle", "fixée une fois pour toutes, plutôt que des réformes à répétition.", ""),
    ("1 €", "cotisé, les mêmes droits pour tous.",
     "Cheminot ou salarié du privé : dès 2026, le même compte, à la même règle."),
]


def test_l_accueil_dit_son_principe_puis_six_arguments_sans_jargon():
    """« On est trop technique, trop long, trop nerd. Il faut quelque chose qui
    donne envie à tous les électeurs » : le propriétaire, le 9 novembre 2026,
    qui arrête le même jour ce que l'accueil dit d'abord, une information à la
    fois (action 189, étape 2).

    Le titre est le principe (décision 90 du programme), et le chapeau le dit
    pour chacun ; la baisse n'y est pas, elle est un clic plus loin, à la
    question « Ma retraite va-t-elle baisser ? ». Viennent six arguments, chacun
    avec sa condition quand il en a une : la part placée ne revient aux
    héritiers qu'avant la retraite ; la même règle vaut dès 2026 pour le
    compte, la complémentaire du privé gardant la sienne jusqu'à son intégration
    (décisions 40, 43 et 48) ; le plancher est une avance reprise sur la
    succession, ce que dit la réponse à « Et les petites retraites ? », où mène
    son lien. Aucun mot de spécialiste : ni notionnel, ni répartition, ni
    scénario, ni valeur actuarielle."""
    corps = rendre("/", {})[1]
    affiche = re.search(r'<div class="affiche">(.*?)</div>', corps, re.S).group(1)
    assert _en_clair(re.search(r"<h1>(.*?)</h1>", affiche, re.S).group(1)) == \
        "Chaque pension vaut ce qui a été cotisé."
    assert _en_clair(re.search(r'<p class="chapeau">(.*?)</p>', affiche, re.S).group(1)) == \
        "Une égalité de traitement pour tous et une protection pour les plus fragiles."
    section = re.search(r'<section class="engagements"[^>]*>(.*?)</section>', corps, re.S)
    # Six cartes, la valeur d'abord, sans rang : le gabarit des chiffres clés
    # du site du parti, que le propriétaire a retenu le 9 novembre 2026 à la
    # place de la pile de six lignes numérotées (action 189, étape 5).
    lignes = re.findall(
        r'<div class="engagement"><div class="chiffre">(.*?)</div>'
        r'<div class="promesse">(.*?)</div>'
        r'(?:<div class="detail">(.*?)</div>)?</div>', section.group(1), re.S)
    assert [tuple(_en_clair(partie) for partie in ligne) for ligne in lignes] == \
        ARGUMENTS_DE_L_ACCUEIL
    assert 'class="rang"' not in section.group(1)
    # « Comment il est financé » ouvre la réponse sur le plancher, sur la page.
    assert 'data-vers="le-plancher"' in lignes[2][2]
    # L'affiche porte, sous son chapeau, les deux actions que l'appel final
    # porte aussi, dans les mêmes mots : le simulateur d'abord, puis le coût.
    assert [_en_clair(libelle) for libelle in re.findall(
        r'<a class="bouton[^"]*" href="[^"]*">(.*?)</a>', affiche, re.S)] == \
        ["Simuler ma retraite", "Ce que ça coûte, et qui paie"]
    assert 'id="le-plancher"' in corps
    premier_ecran = _en_clair(affiche + section.group(1)).lower()
    for jargon in ("notionnel", "répartition", "scénario", "actuariel"):
        assert jargon not in premier_ecran, jargon
    # L'image d'aperçu et son texte disent le même titre, et la description que
    # lisent les moteurs de recherche le principe, sans jargon ni le taux de
    # 18 % « pour tous », que le privé ne paiera qu'après l'intégration de sa
    # complémentaire (décision 48).
    assert module("edition").EDITION.apercu.texte.startswith(
        "« Chaque pension vaut ce qui a été cotisé. »")
    description = module("pages").DESCRIPTIONS["/"]
    assert "chaque pension vaut ce qui a été cotisé" in description
    for jargon in ("notionnel", "18 %", "répartition", "scénario", "actuariel"):
        assert jargon not in description, jargon


#: Ce que chaque page autre que l'accueil et Partager dit d'abord, mot pour
#: mot, tel que le propriétaire l'a approuvé le 16 novembre 2026 (action 189,
#: étape 2) : le titre, le chapeau, puis la note « En clair » quand la page en
#: a une. Les chiffres en sont retirés (``…``) : ils restent calculés. Deux
#: textes ont changé le 31 décembre, parce que les faits les contredisaient (« il
#: ne faut pas trop s'attacher à ce que je dis mais plutôt au réel ») : le
#: chapeau du simulateur prêtait au parti les deux comptes théoriques, et la note
#: du coût disait que la proposition ne dépenserait pas moins.
CHAPEAUX_DES_PAGES = {
    "/simuler": ("Votre retraite, calculée en quelques secondes.",
                 "Ce que les règles d'aujourd'hui vous donnent, ce que vos seules "
                 "cotisations vous donneraient, et ce que donnerait notre "
                 "proposition. Le calcul se fait sur votre appareil : rien n'est "
                 "envoyé.", None),
    "/cas-types": ("Treize carrières, sept générations.",
                   "Pour chaque métier et chaque année de naissance, la pension "
                   "avec notre proposition, comparée à celle d'aujourd'hui. "
                   "Rouge : moins. Vert : plus.", None),
    "/cout": ("Ce qui rentre, ce qui sort, ce qui manque.",
              "Vos cotisations ne sont pas mises de côté : elles paient tout de "
              "suite les pensions des retraités d'aujourd'hui.",
              "En clair. En …, les retraites ont coûté un peu plus qu'elles "
              "n'ont rapporté. L'argent vient surtout des cotisations, et de "
              "plus en plus de l'impôt. Sans rien changer, il manquerait … de "
              "la facture en …. Notre proposition prélèverait moins, et "
              "verserait moins : … de moins en …, garantie vieillesse comprise."),
    "/risque": ("Ce que la retraite vous prend, et ce qu'elle ne rendra pas.",
                "… par mois prélevés sur un salaire moyen, pour une promesse "
                "que la loi révise à la baisse depuis trente ans.",
                "En clair. La retraite ne met rien de côté : votre pension "
                "dépendra des cotisations de vos enfants, et ils seront moins "
                "nombreux. Le système ne cessera pas de payer : il paiera "
                "moins, comme il le fait depuis trente ans sans le dire, en "
                "augmentant les pensions moins vite que les salaires."),
    "/avantages": ("Ce que la retraite verse sans que personne l'ait cotisé.",
                   "Un compte à votre nom ne verse que ce qui a été cotisé. Le "
                   "système actuel verse bien davantage, sous des noms connus : "
                   "minimum contributif, trimestres gratuits, départ anticipé, "
                   "réversion.",
                   "En clair. Nous recensons … dispositifs en vigueur qui "
                   "ajoutent à une pension sans qu'aucune cotisation les ait "
                   "payés, et la liste n'est pas close. En …, il n'y en avait "
                   "qu'un. Nous en chiffrons …, "
                   "réversion comprise, et à part les pensions versées avant "
                   "l'âge légal. Ces montants sont des minimums : le coût réel "
                   "est plus élevé."),
    "/methode": ("Comment c'est calculé, en trois opérations.",
                 "Ce compte n'est pas une épargne : les cotisations de l'année "
                 "paient les pensions de l'année. Ce qui change, c'est la façon "
                 "de calculer votre pension.",
                 "En clair. Votre pension sera votre compte divisé par le nombre "
                 "d'années qu'il vous reste à vivre, en moyenne. Chaque euro "
                 "cotisé compte, et rien d'autre : ni trimestres, ni majoration. "
                 "Chaque année, le compte grossit comme l'ensemble des "
                 "salaires : le pays peut le tenir sans promettre plus qu'il "
                 "n'a."),
    "/saviez-vous": ("Douze règles du système actuel, textes à l'appui.",
                     "Chaque carte cite la loi qui la fonde, telle qu'elle "
                     "s'applique au 4 octobre 2026. Un bouton suffit pour la "
                     "partager.", None),
}

#: Les mots de spécialiste que le premier écran d'une page ne porte plus.
JARGON = ("notionnel", "répartition", "scénario", "contrefactuel", "actuariel",
          "solde")


@pytest.mark.parametrize("route", sorted(CHAPEAUX_DES_PAGES))
def test_chaque_page_s_ouvre_pour_l_electeur(route):
    """« On est trop technique, trop long, trop nerd » : le propriétaire, le 9
    novembre 2026. L'accueil récrit, il approuve le 16 novembre le texte des
    sept autres pages, Partager mise à part (action 189, étape 2) : le titre,
    le chapeau et la note « En clair » de chacune, dans leurs mots, et sans un
    mot de spécialiste, pas plus que la description que lisent les moteurs de
    recherche. Les chiffres, eux, restent calculés."""
    titre, chapeau, en_clair = CHAPEAUX_DES_PAGES[route]
    corps = rendre(route, {})[1]
    affiche = re.search(r'<div class="affiche">(.*?)</div>', corps, re.S).group(1)
    sans_chiffres = lambda texte: re.sub(r"\d+(?:[  ]\d{3})*(?:,\d+)?(?:[  ]?(?:%|€))?", "…", texte)
    assert _en_clair(re.search(r"<h1>(.*?)</h1>", affiche, re.S).group(1)) == titre
    lu = _en_clair(re.search(r'<p class="chapeau">(.*?)</p>', affiche, re.S).group(1))
    assert (lu if route == "/saviez-vous" else sans_chiffres(lu)) == chapeau
    premier_ecran = affiche
    if en_clair is not None:
        note = re.search(r'<div class="note resume">(.*?)</div>', corps, re.S).group(1)
        assert sans_chiffres(_en_clair(note)) == en_clair
        premier_ecran += note
    if route == "/simuler":
        premier_ecran += corps[:corps.index("</h2>")]
    for jargon in JARGON:
        assert jargon not in _en_clair(premier_ecran).lower(), jargon
    description = module("pages").DESCRIPTIONS[route].lower()
    for jargon in JARGON:
        assert jargon not in description, (route, jargon)


def test_les_trois_gestes_de_la_methode_sont_ceux_de_l_accueil():
    """La page Méthode dit les deux derniers gestes du calcul dans les mots de
    l'accueil, sans formule ni « solde » (action 189, étape 2)."""
    corps = rendre("/methode", {})[1]
    texte = _en_clair(corps)
    assert "Chaque année, le compte grossit au rythme des salaires du pays." in texte
    assert ("Au départ, le compte est divisé par les années qu'il reste à vivre, "
            "en moyenne, aux gens de votre génération. C'est votre pension.") in texte
    assert "espérance de vie restante" not in texte


def test_la_note_du_saviez_vous_dit_les_memes_droits_pour_tous():
    """« Les mêmes règles pour tous » ne vaut pas tant que la complémentaire du
    privé garde les siennes (décision 48) : la note dit, comme l'accueil,
    « 1 € cotisé, les mêmes droits pour tous » (action 189, étape 2)."""
    texte = _en_clair(rendre("/saviez-vous", {})[1])
    assert "1 € cotisé, les mêmes droits pour tous." in texte
    assert "mêmes règles pour tous" not in texte


def test_le_formulaire_dit_que_l_exemple_est_rempli(page):
    """Qui arrive sur le formulaire peut calculer tout de suite : une ligne
    visible le dit, avant le premier champ, et sans rien annoncer de plus."""
    texte = page("/simuler")
    assert "L'exemple est déjà rempli" in texte
    assert texte.index("L'exemple est déjà rempli") < texte.index("Date de naissance")
    assert "Résultats" not in texte


def test_les_resultats_s_ouvrent_sur_le_resume_la_cle_puis_les_montants():
    """Sous « Résultats » : trois phrases qui répondent à la question de
    l'électeur, puis la clé qui dit ce qu'on regarde, puis les quatre montants,
    puis seulement les repères techniques. Dans l'ordre inverse, un téléphone
    montrait un coefficient de conversion et pas un euro ; sans le résumé, il
    montrait dix nombres et rien qui dise lesquels comparer.

    En net, demandé : la note de la CSG, que la page ne porte qu'en net, se lit
    sous les barres ; le net est le défaut depuis le 5 novembre 2026."""
    corps = rendre("/simuler", {**SIMULATION_TEMOIN, "montants": "net"})[1]
    visible = _hors_depliants(corps)
    resultats = visible.index('id="resultats"')
    bref = visible.index('<section class="en-bref"', resultats)
    lecture = visible.index("Quatre calculs pour votre carrière", resultats)
    premier = visible.index('<div class="scenario">', lecture)
    reperes = visible.index('<div class="fiches">', resultats)
    assert bref < lecture < premier < reperes
    cle = visible[lecture:premier]
    assert "C'est la référence." in cle
    # La clé nomme la proposition, et dit ce que sont les deux autres : sans
    # cela, l'électeur comparait le 1 au 2, que personne ne propose.
    assert "Le système 4 est notre proposition." in cle
    assert "Les systèmes 2 et 3 ne sont pas des\npropositions" in cle
    assert "votre <strong>salaire</strong> pendant" in cle
    assert "la <strong>pension</strong> que le système promet" in cle
    # Le troisième chiffre est annoncé lui aussi : il est apparu sans que la
    # clé change, et elle a promis « deux chiffres par ligne » au-dessus de
    # trois pendant le temps d'une session.
    assert "ce qu'elles en paient\n<strong>vraiment</strong>" in cle
    # Le mode se lit dans la clé, et il vaut pour les TROIS chiffres : c'est
    # précisément ce que la bascule garantit, et ce que le site ne faisait pas
    # quand il opposait un salaire net à une pension brute.
    # Le mot du mode et l'unité sont sur deux lignes du gabarit : on compare
    # donc sur le texte aplati, comme le lecteur le lit.
    aplati = " ".join(cle.split())
    assert "en net tous les trois, par mois, en euros d'aujourd'hui" in aplati
    # Ce que la clé disait APRÈS les chiffres qu'elle annonçait — que le
    # troisième n'est pas une prévision, et la CSG que le net suppose — se lit
    # sous les barres, une fois qu'on sait de quoi il parle. La clé en était
    # deux fois plus longue.
    carte = " ".join(visible[premier:reperes].split())
    assert "n'est pas une prévision" in carte
    # Le taux que le net retire, en clair ; ce qui le fixe, sous son point
    # d'interrogation, depuis que le net est le défaut (5 novembre 2026).
    assert "La pension est nette de" in carte
    assert "le revenu fiscal de référence de votre foyer" in corps
    paragraphe = cle[:cle.index("</p>")]
    assert len(re.sub(r"<[^>]+>", " ", paragraphe).split()) < 90, (
        "la clé de lecture s'allonge de nouveau")


def _somme_affichee(texte: str) -> float:
    return float(texte.replace("\u202f", "").replace(",", "."))


def test_la_vue_des_resultats_est_a_l_euro():
    """« 2 795 € » dans « En bref », « 2 795,42 » sur la barre juste dessous :
    deux écritures du même nombre, relevées le 23 septembre 2026. Ce qui se
    lit sans rien déplier — les quatre barres, la ligne qui compose le
    système 4, ce que le salaire devient — est à l'euro. Le centime, que la
    caisse verse, reste dans les dépliants, là où l'on refait le calcul.
    """
    corps = rendre("/simuler", SIMULATION_TEMOIN)[1]
    visible = _hors_depliants(corps)
    au_centime = re.findall(
        r'\d,\d\d\u202f€|<span class="somme">[\d\u202f]+,\d\d<', visible)
    assert not au_centime, f"montants au centime sur la vue : {au_centime[:3]}"
    assert re.search(r"\d,\d\d\u202f€", corps), "le détail a perdu ses centimes"


def test_le_resume_des_resultats_redit_les_chiffres_des_barres():
    """« En bref » ne calcule rien : il redit, arrondis à l'euro, les montants
    que les barres affichent juste dessous — le système actuel, la
    proposition sans rien ajouter puis avec les points rendus, le salaire net.

    ET IL LE FAIT SYMÉTRIQUEMENT. Le manque de financement est écrit pour les
    deux systèmes, dans les mêmes mots et au même euro que sous leurs barres :
    le taire pour l'un flatterait l'autre (action 62). Les systèmes 2 et 3,
    étalons et non choix, n'y figurent pas.

    En net, demandé : le salaire que les barres affichent est alors le salaire
    net dont le résumé parle. Le brut, défaut du 4 octobre au 5 novembre 2026,
    est tenu à la fin, sur les pensions.
    """
    corps = rendre("/simuler", {**SIMULATION_TEMOIN, "montants": "net"})[1]
    bref = re.search(r'<section class="en-bref".*?</section>', corps, re.S).group(0)
    # Les blancs ORDINAIRES seuls sont repliés : `split()` couperait aussi
    # l'espace fine insécable des milliers, que les montants portent.
    texte = re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", bref))
    blocs = corps.split('<div class="scenario">')[1:]
    actuel, liberal = blocs[0], blocs[3]

    def principal(bloc: str) -> float:
        return _somme_affichee(re.search(
            r'class="chiffre principal">.*?<span class="somme">([^<]+)</span>',
            bloc, re.S).group(1))

    def euro(montant: float) -> str:
        return g.euros(montant)

    assert euro(principal(actuel)) in texte
    assert euro(principal(liberal)) in texte
    plancher = _somme_affichee(re.search(
        r"soit\s+([\d\u202f]+)\u202f€ par\s+mois sans rien ajouter",
        liberal).group(1))
    assert f"serait de {euro(plancher)} nets par mois" in texte
    assert f"jusqu'à {euro(principal(liberal))}" in texte
    # Les manques, au même euro que sous les barres, et dans les mêmes mots :
    # « Elle n'est pas entièrement financée », « Elle non plus ». Un système
    # que ses comptes financent n'en a pas, et le résumé ne lui en prête pas :
    # c'est le cas de la proposition depuis la TVA à taux unique.
    manques = {}
    for nom, bloc in (("actuel", actuel), ("liberal", liberal)):
        trouve = re.search(r"il manque ([^<]+) par mois", bloc)
        manques[nom] = trouve.group(1) if trouve else None
        if trouve:
            assert f"il manque {trouve.group(1)} par mois" in texte
    assert manques["actuel"], "le système actuel du témoin n'est pas financé"
    assert "Elle n'est pas entièrement financée" in texte
    assert ("Elle non plus n'est pas entièrement financée" in texte) == bool(
        manques["liberal"])
    # Le salaire net, celui que « Et pendant que vous cotisez » chiffre au même
    # euro, l'année où le taux unique vient à ce salarié du privé.
    gain = _somme_affichee(re.search(
        r'<span class="ecart">\+([\d\u202f]+)\u202f€ par mois dès 2030</span>',
        liberal).group(1))
    assert f"augmente de {euro(gain)} par mois" in texte
    # Ni le 2 ni le 3 : leurs montants ne sont pas dans le résumé.
    for bloc in blocs[1:3]:
        assert euro(principal(bloc)) not in texte
    # Le renvoi vers « qui paiera » vise un dépliant qui existe, sans toucher
    # à la route.
    assert 'data-vers="resultats-financement"' in bref
    assert 'id="resultats-financement"' in corps
    # En brut, l'autre mode : les mêmes pensions que les barres, dites brutes.
    en_brut = rendre("/simuler", {**SIMULATION_TEMOIN, "montants": "brut"})[1]
    bref = re.search(r'<section class="en-bref".*?</section>', en_brut, re.S).group(0)
    texte = re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", bref))
    blocs = en_brut.split('<div class="scenario">')[1:]
    for bloc in (blocs[0], blocs[3]):
        assert euro(principal(bloc)) in texte
    assert "bruts par mois" in texte


def test_le_resume_elide_le_mois_d_un_depart_a_venir():
    """« à partir de août 2039 », « celle de octobre 2026 », relevés le 28
    octobre 2026 : la phrase du système actuel et celle qui dit de quand sont
    les montants élident devant avril, août et octobre, comme la carte de la
    réversion, et gardent « de » devant les autres mois."""
    def bref(liquidation: str) -> str:
        corps = rendre("/simuler", {**SIMULATION_TEMOIN, "liquidation": liquidation})[1]
        section = re.search(r'<section class="en-bref".*?</section>', corps, re.S).group(0)
        return html.unescape(re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", section)))

    assert "nets par mois, à partir d'août 2039, à 64 ans et 7 mois." in bref("2039-08-01")
    assert "nets par mois, à partir d'octobre 2039, à 64 ans et 9 mois." in bref("2039-10-01")
    assert "nets par mois, à partir de janvier 2039, à 64 ans." in bref("2039-01-01")
    for liquidation, celle in (("2026-10-01", "celle d'octobre 2026."),
                               ("2026-03-01", "celle de mars 2026.")):
        corps = rendre("/simuler", {**SIMULATION_TEMOIN, "naissance": "1962-01-01",
                                    "liquidation": liquidation})[1]
        assert f"<strong>première pension</strong>, {celle}" in corps


def test_le_resume_dit_au_retraite_que_sa_pension_serait_recalculee():
    """La première question d'un retraité : « et la mienne ? ». L'étape 2 du
    programme y répond — les pensions liquidées avant la bascule sont
    recalculées sur ce qui a été cotisé —, et le résumé le dit dans ces mots,
    sans ligne de salaire.

    La pension qu'il y lit est celle qu'il touche AUJOURD'HUI, et c'est celle
    qu'il a saisie : 1 600 € nets en 2026, et non 1 600 € en avril 2017. Le
    résumé disait « votre retraite était de », et donnait la pension du
    départ ramenée par les prix — ce que personne n'a jamais touché."""
    corps = rendre("/simuler", {
        "situation": "retraite", "saisie": "pension", "unite_revenu": "euros_mois",
        "naissance": "1955-03-01", "liquidation": "2017-04-01",
        "debut": "1975-09-01", "statut": "salarie_prive_non_cadre",
        "pension": "1600"})[1]
    bref = re.search(r'<section class="en-bref".*?</section>', corps, re.S).group(0)
    texte = re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", bref))
    assert "votre retraite est aujourd'hui de 1\u202f600\u202f€ nets par mois" in texte
    assert "celle de votre départ, en avril 2017, revalorisée depuis" in texte
    assert re.search("elle serait recalculée sur ce qui a été cotisé : "
                     "[0-9\u202f]+€ nets par mois, aux salaires de 2026\\.", texte), texte
    assert "Pendant que vous travaillez" not in texte


def _lisible(fragment: str) -> str:
    """Le texte d'un fragment, les milliers de ses nombres collés : « 1613 € »."""
    return _sans_balises(re.sub(r"(?<=\d)\u202f(?=\d{3})", "", fragment))


def _resume(requete: dict) -> tuple[str, str]:
    """La page et son résumé, l'une et l'autre en texte."""
    corps = rendre("/simuler", requete)[1]
    bref = re.search(r'<section class="en-bref".*?</section>', corps, re.S).group(0)
    return corps, _lisible(bref)


#: Un retraité parti en 2017, et un salarié du privé qui part en 2028 à l'âge légal de
#: la proposition : tous deux vont au compte par étapes.
PARTI_EN_2017 = {
    "situation": "retraite", "saisie_par": "revenu", "unite_revenu": "moyen",
    "salaire": "1.2", "naissance": "1955-03-01", "liquidation": "2017-04-01",
    "debut": "1975-09-01", "montants": "brut"}
PART_EN_2028 = {
    "unite_revenu": "moyen", "salaire": "1", "statut": "salarie_prive_non_cadre",
    "naissance": "1963-01-01", "debut": "1984-01-01", "liquidation": "2028-01-01",
    "montants": "brut"}


def _indice_du_compte(contexte, depuis: int, jusqua: int) -> float:
    """Ce que le compte ajoute au pouvoir d'achat d'une pension servie."""
    from retraite_notionnelle.revalorisation_servie import RevalorisationServie

    servie = RevalorisationServie(contexte.simulateur(Parametres()), depuis, jusqua)
    return servie.coefficient(depuis, jusqua)


def test_le_resume_dit_ou_mene_la_pension_recalculee_et_par_ou_elle_passe(contexte):
    """La proposition ne baisse pas une pension en cours d'un coup : un cinquième
    de l'écart par an à compter de 2026, donc jusqu'en 2030 (décision 87), et
    jusqu'en 2034 pour qui touche l'Agirc-Arrco, qui n'entre au compte qu'en 2030
    (décision 154). Le montant de la barre est celui du compte, au niveau
    d'aujourd'hui : le résumé disait qu'un retraité le toucherait « en 2034 »,
    quand sa pension aura suivi d'ici là les salaires du pays (décision 153).

    L'ancien fonctionnaire n'a que des caisses entrées en 2026 : cette année-là,
    il touche quatre cinquièmes de sa pension d'aujourd'hui, moins le centième du
    fonds (décision 147), et un cinquième de celle du compte ; en 2030, celle du
    compte, menée par son indice."""
    for statut, fin in (("fonctionnaire_etat", 2030), ("salarie_prive_non_cadre", 2034)):
        corps, texte = _resume({**PARTI_EN_2017, "statut": statut})
        actuel = float(re.search(r"votre retraite est aujourd'hui de (\d+) €", texte)[1])
        compte, debut, bout = map(float, re.search(
            r"Avec notre proposition, elle serait recalculée sur ce qui a été cotisé : (\d+) € "
            r"bruts par mois, aux salaires de 2026\. "
            r"Vous y passeriez par étapes, en suivant les salaires du pays : "
            rf"(\d+) € en 2026, (\d+) € en {fin}\.", texte).groups())
        if statut == "fonctionnaire_etat":
            assert debut == pytest.approx(0.99 * 0.8 * actuel + 0.2 * compte, abs=1.0)
        assert bout == pytest.approx(compte * _indice_du_compte(contexte, 2026, fin), abs=1.0)
        assert ("Sauf celui du système 4 : c'est ce que vaudrait votre pension si toutes vos "
                "caisses étaient déjà au compte, et la proposition ne l'y mène que par étapes, "
                f"jusqu'en {fin}.") in _sans_balises(corps)


def test_le_resume_dit_ce_que_touche_qui_part_avant_que_sa_caisse_n_entre_au_compte(contexte):
    """Parti en 2028, un salarié du privé a sa base du compte et sa complémentaire de
    l'Agirc-Arrco, à ses règles, jusqu'en 2030 ; elle passe au compte en cinq ans
    (décision 154 : « on passe au fur et à mesure tout le monde dans ce système »).
    Le résumé ne donnait que le montant du compte, comme s'il le touchait dès son
    départ. Ce qui les sépare ce jour-là est l'écart entre les deux valeurs de sa
    complémentaire, que le tableau « régime par régime » donne : celle que la
    caisse sert, et celle du compte, moins le centième du fonds."""
    corps, texte = _resume(PART_EN_2028)
    compte, debut, bout = map(float, re.search(
        r"Avec notre proposition, elle serait de (\d+) € bruts par mois, aux salaires de 2028\. "
        r"Vous y passeriez par étapes, en suivant les salaires du pays : (\d+) € en 2028, "
        r"(\d+) € en 2034\.",
        texte).groups())
    tableau = corps[corps.index("Les quatre systèmes, régime par régime, en euros de"):]
    rangees = {ligne.split(" ")[0]: [float(montant.replace(",", "."))
                                     for montant in re.findall(r"(\d+,\d\d) €", ligne)]
               for ligne in map(_lisible, re.findall(
                   r"<tr>.*?</tr>", tableau[:tableau.index("</table>")], re.S))
               if "omplémentaire" in ligne or "Pension de" in ligne}
    servie, _, _, au_compte = rangees["Retraite"]
    total = rangees["Pension"][3]
    assert debut / compte == pytest.approx(1 + (servie - 0.99 * au_compte) / total, abs=1e-3)
    assert bout == pytest.approx(compte * _indice_du_compte(contexte, 2028, 2034), abs=1.0)
    assert "Celle de la proposition se lit à compter de 2034" in _sans_balises(corps)


#: La courbe de la page Simuler, par le texte que lit une synthèse vocale.
COURBE = "Votre pension, année après année, en euros par mois"


def _points(corps: str, titre: str) -> dict[int, list[float | None]]:
    """Les points d'un graphique, année par année, lus dans le tableau qui le suit."""
    tableau = corps[corps.index(f'aria-label="{titre}'):]
    tableau = tableau[tableau.index('<details class="donnees-graphique">'):]
    points = {}
    for rangee in re.findall(r"<tr>.*?</tr>", tableau[:tableau.index("</table>")], re.S):
        cases = [_lisible(case) for case in re.findall(
            r"<t[dh][^>]*>(.*?)</t[dh]>", rangee, re.S)]
        if cases[0].isdigit():
            points[int(cases[0])] = [
                None if case == "—" else float(case) for case in cases[1:]]
    return points


def test_la_courbe_passe_par_les_montants_du_resume():
    """Gilles, le 31 décembre 2026 : « plutôt facile à montrer sur une courbe mais dur
    à montrer quelque chose d'aussi compliqué dans le simulateur car les gens ne
    retiennent qu'un chiffre ». À qui la proposition change la pension par étapes, la
    page montre chaque année, juste sous le résumé : le système actuel, dont la pension
    suit les prix (L. 161-23-1) et garde donc son pouvoir d'achat, et la proposition.
    Les montants du résumé sont des points de la courbe, jusqu'à ses 95 ans."""
    for requete, premiere, naissance in ((PARTI_EN_2017, 2026, 1955), (PART_EN_2028, 2028, 1963)):
        corps, texte = _resume(requete)
        visible = _hors_depliants(corps)
        assert (visible.index('<section class="en-bref"')
                < visible.index(f'<figure class="graphique" tabindex="0" aria-label="{COURBE}')
                < visible.index("Quatre calculs pour votre carrière"))
        actuel = float(re.search(r"votre retraite (?:est aujourd'hui|serait) de (\d+) €", texte)[1])
        debut, fin, bout = map(float, re.search(
            rf"(\d+) € en {premiere}, (\d+) € en (\d+)\.", texte).group(1, 3, 2))
        points = _points(corps, COURBE)
        assert list(points) == list(range(premiere, naissance + 96))
        assert {annee: servi for annee, (servi, _) in points.items()} == dict.fromkeys(
            points, actuel)
        assert (points[premiere][1], points[fin][1]) == (debut, bout)


def test_la_page_dit_de_combien_l_ecart_se_referme():
    """Une pension qui suit les prix et une autre qui suit les salaires se rapprochent
    d'année en année : la phrase le dit par l'écart au bout des étapes, puis à 90 ans,
    lus sur la courbe."""
    for requete, naissance in ((PARTI_EN_2017, 1955), (PART_EN_2028, 1963)):
        corps, _ = _resume(requete)
        points = _points(corps, COURBE)
        fin, grand_age = 2034, naissance + 90
        au_bout, a_90_ans = (points[annee][0] - points[annee][1] for annee in (fin, grand_age))
        assert 0 < a_90_ans < au_bout
        dits = re.search(rf"L'écart avec le système actuel serait de (\d+) € par mois en {fin}, "
                         rf"au bout des étapes, et de (\d+) € à 90 ans, en {grand_age}\.",
                         _lisible(corps))
        assert [float(dit) for dit in dits.groups()] == pytest.approx([au_bout, a_90_ans], abs=1.0)


def test_sans_etapes_la_courbe_se_deplie():
    """Qui part quand toutes ses caisses sont au compte touche dès son départ le montant
    du résumé : la courbe attend dans un dépliant, avant celle du cumul. Rien n'y est
    versé par la proposition avant son âge légal de 65 ans, un an après le départ."""
    corps, texte = _resume({**SIMULATION_TEMOIN, "montants": "brut"})
    assert COURBE not in _hors_depliants(corps)
    assert corps.index('id="annee-par-annee"') < corps.index('id="cumul"')
    actuel = float(re.search(r"votre retraite serait de (\d+) €", texte)[1])
    propose = float(re.search(r"Avec notre proposition, elle serait de (\d+) €", texte)[1])
    points = _points(corps, COURBE)
    assert points[2039] == [actuel, None]
    assert points[2040] == [actuel, propose]


def test_la_page_dit_quand_la_proposition_verse_davantage():
    """Une petite pension est portée par l'ASPA dans le système actuel, 1 043,59 € par
    mois au 1er janvier 2026, et par la garantie vieillesse dans la proposition, 1 050 €
    pour qui vit seul (décision 100), l'une et l'autre à 65 ans. Partie à 63 ans, elle
    passe au-dessus l'année où elle les a ; qui les a déjà y est toutes les années."""
    petite = {"situation": "retraite", "saisie_par": "revenu", "unite_revenu": "moyen",
              "montants": "brut"}
    partie = {**petite, "salaire": "0.3", "naissance": "1962-01-01", "debut": "2000-01-01",
              "liquidation": "2025-02-01"}
    corps = _resume(partie)[0]
    points = _points(corps, COURBE)
    assert points[2026][1] < points[2026][0] < 400
    assert [points[annee] for annee in (2027, 2057)] == [[1044.0, 1050.0]] * 2
    assert ("Notre proposition verserait davantage que le système actuel à partir de 2027, "
            "l'année de vos 65 ans.") in _lisible(corps)
    agee = {**petite, "salaire": "0.2", "naissance": "1955-01-01", "debut": "1994-01-01",
            "liquidation": "2020-02-01"}
    corps = _resume(agee)[0]
    assert all(points == [1044.0, 1050.0] for points in _points(corps, COURBE).values())
    assert ("Notre proposition verserait davantage que le système actuel toutes ces années."
            in _lisible(corps))


def test_la_courbe_dit_ce_que_suit_la_complementaire_qu_une_caisse_garde():
    """La complémentaire de l'artisan n'entre pas au compte avant 2070 : sa caisse la
    sert à ses règles, et les prix la mènent, pas les salaires (décisions 153 et 154)."""
    artisan = _lisible(_resume({**SIMULATION_TEMOIN, "statut": "artisan"})[0])
    salarie = _lisible(_resume(SIMULATION_TEMOIN)[0])
    gardee = ("Notre proposition suit les salaires du pays, sauf votre complémentaire, qui "
              "garde les règles de sa caisse.")
    assert gardee in artisan and gardee not in salarie
    assert "Notre proposition suit les salaires du pays." in salarie


def test_ce_qui_reste_a_part_d_un_maitre_du_prive_est_sa_retraite_additionnelle():
    """Sa complémentaire, l'Agirc-Arrco, entre au compte en 2030 ; seule reste à part sa
    retraite additionnelle, un régime de plus (loi du 5 janvier 2005, article 3). La page
    disait de l'une ce qui ne vaut que pour l'autre."""
    page = _lisible(_resume({**SIMULATION_TEMOIN, "statut": "maitre_enseignement_prive"})[0])
    assert ("Notre proposition suit les salaires du pays, sauf votre retraite additionnelle, qui "
            "garde les règles de sa caisse.") in page
    assert "Votre retraite additionnelle garde des réserves : au système 4" in page
    assert not re.search(r"[Vv]otre complémentaire,? (?:qui )?(?:garde|a encore)", page)


def test_la_pension_d_une_caisse_qui_reste_a_part_ne_change_pas():
    """La Banque de France a ses réserves et reste à part (décision 69) : elle sert
    seule la pension de ses agents, à ses règles. La proposition n'y recalcule rien ; le
    résumé la disait « recalculée sur ce qui a été cotisé », « par étapes, en suivant les
    salaires du pays : 3 385 € en 2026, 3 385 € en 2030 »."""
    banque = {**PARTI_EN_2017, "statut": "agent_banque_de_france"}
    corps, texte = _resume(banque)
    page = _lisible(corps)
    actuel = float(re.search(r"votre retraite est aujourd'hui de (\d+) €", texte)[1])
    assert ("Avec notre proposition, elle ne changerait pas : votre caisse a ses réserves, et "
            "garde ses règles.") in texte
    assert "par étapes" not in texte and "recalculée" not in texte
    assert COURBE not in _hors_depliants(corps)
    assert set(map(tuple, _points(corps, COURBE).values())) == {(actuel, actuel)}
    assert ("Le système actuel suit les prix : la pension garde son pouvoir d'achat, sans plus. "
            "Notre proposition la laisse à votre caisse, qui garde ses règles.") in page
    assert "Les deux systèmes verseraient la même pension toutes ces années." in page
    # Qui y travaille encore : sa caisse la servira, à 65 ans au lieu de 64.
    actif = _lisible(_resume({**SIMULATION_TEMOIN, "statut": "agent_banque_de_france"})[0])
    assert "Notre proposition suit les salaires du pays" not in actif
    for lue in (page, actif):
        assert "Notre proposition la laisse à votre caisse, qui garde ses règles." in lue
        assert "Votre caisse garde des réserves : au système 4, elle n'entre pas au compte" in lue
        # Elle sert la base et la complémentaire à la fois.
        assert not re.search(r"[Vv]otre complémentaire,? (?:qui )?(?:garde|a encore)", lue)
        # Ses réserves la paient : ce qui manque au système ne lui manque pas.
        assert "n'est pas entièrement financée" not in lue
        assert "n'y mène la vôtre que par étapes" not in lue


def test_le_cumul_renvoie_a_la_courbe_pour_ce_que_la_pension_devient():
    """Le cumul additionne une pension au pouvoir d'achat constant, et disait que le
    moteur ne simule aucune revalorisation après le départ : il en fait la courbe, sur la
    même page. À qui va au compte par étapes, il dit qu'il ne les compte pas."""
    page = _lisible(_resume(SIMULATION_TEMOIN)[0])
    assert "le moteur ne simulant aucune revalorisation" not in page
    assert ("que la pension garde son pouvoir d'achat après le départ, sans les hausses à venir "
            "que montre « Votre pension, année après année ».") in page
    etapes = "Le système 4 y est compté à son montant d'arrivée, sans les étapes qui y mènent."
    assert etapes not in page
    assert etapes in _lisible(_resume(PART_EN_2028)[0])


def test_la_fiche_de_paie_dit_quand_vient_le_taux_unique_et_ce_qu_on_touche_d_ici_la():
    """Gilles, le 31 décembre 2026 : « on garde des cotisations élevées de
    l'agirc-arrco jusqu'en 2030 ». Le salarié du privé lisait son salaire sous les
    18 % comme s'ils venaient en 2026 ; la page donne celui de 2030, et ce qu'il
    touche d'ici là. Le fonctionnaire verse 18 % dès 2026 (décision 154) : rien à
    attendre. Qui part avant l'entrée de sa caisse ne les verse jamais, et n'a pas
    de points rendus à épargner (décision 156)."""
    corps, texte = _resume({**SIMULATION_TEMOIN, "montants": "net"})
    cible, attente, reste = re.search(
        r"votre salaire net augmente de (\d+) € par mois avec notre proposition à partir de 2030, "
        r"et de (\d+) € d'ici là ; si vous épargnez les 5 % rendus, il n'augmente plus que de "
        r"(\d+) €\.", texte).groups()
    assert int(reste) < int(attente) < int(cible)
    section = _lisible(_bloc_du_salaire(corps))
    assert (f"Soit +{cible} € de plus sur votre fiche de paie à partir de 2030 , et +{attente} € "
            "d'ici là, à coût du travail inchangé") in section
    assert ("Le taux unique vient en 2030 , quand votre complémentaire, ses réserves épuisées, "
            "entre au compte. D'ici là, vous gardez vos cotisations d'aujourd'hui, moins la "
            "contribution d'équilibre général (CEG), supprimée dès 2026.") in section
    assert "sous les quatre systèmes, le système 4 tel qu'il sera à partir de 2030" in section
    assert f'+{cible}\u202f€ par mois dès 2030</span>' in corps

    corps, texte = _resume({**SIMULATION_TEMOIN, "statut": "fonctionnaire_etat"})
    assert re.search(r"votre rémunération nette augmente de \d+ € par mois avec notre proposition ;",
                     texte)
    section = _sans_balises(_bloc_du_salaire(corps))
    assert "à partir de" not in section and "D'ici là" not in section

    corps, texte = _resume(PART_EN_2028)
    assert re.search(r"votre salaire net augmente de \d+ € par mois avec notre proposition\.", texte)
    section = _sans_balises(_bloc_du_salaire(corps))
    assert ("Vous gardez jusqu'à votre départ vos cotisations d'aujourd'hui , moins la contribution "
            "d'équilibre général (CEG), supprimée dès 2026 : votre complémentaire a encore des "
            "réserves, et le taux unique ne vient que quand elle n'en a plus.") in section
    assert "capitalisation volontaire" not in section and "vous portez 6,33 %" not in section


def test_qui_part_a_64_ans_en_2029_verse_le_taux_unique_a_la_fin():
    """L'âge légal de la proposition, 65 ans, le mène en 2030 : il y verse 18 % ses
    derniers mois, et son pilier les compte. La fiche de paie, qui s'arrête au
    départ d'aujourd'hui, disait qu'il gardait ses cotisations « jusqu'à [son]
    départ »."""
    corps, _ = _resume({**PART_EN_2028, "naissance": "1965-06-01", "liquidation": "2029-07-01"})
    assert "que la cotisation notionnelle, en 2030, EN PLUS d'elle" in _sans_balises(
        corps[corps.index("Le pilier capitalisé : 5"):])
    section = _sans_balises(_bloc_du_salaire(corps))
    assert "jusqu'à votre départ" not in section
    assert ("Le taux unique vient en 2030 , quand votre complémentaire, ses réserves épuisées, "
            "entre au compte. D'ici là, vous gardez vos cotisations d'aujourd'hui") in section


@pytest.mark.parametrize("statut, naissance, phrase", [
    ("salarie_prive_non_cadre", "1985-01-01", "pour cotiser 28 % en tout, comme aujourd'hui."),
    ("avocat", "1990-01-01", "pour cotiser 28 % en tout, contre 17 % aujourd'hui."),
    ("fonctionnaire_etat", "1985-01-01", "pour cotiser 28 % en tout. Il vous reste"),
])
def test_la_fiche_de_paie_compare_les_28_pour_cent_a_ce_que_chacun_verse(
        statut, naissance, phrase):
    """« Comme aujourd'hui » s'écrivait pour tous, et n'est vrai que du salarié du
    privé : l'avocat verse 637 € sur 3 732 €, 17 %, et l'employeur d'un fonctionnaire
    un taux d'équilibre, auquel rien ne se compare. L'avocat lisait encore qu'il
    verse « vingt-six points », ceux de l'artisan."""
    corps = rendre("/simuler", {**SIMULATION_TEMOIN, "statut": statut, "naissance": naissance,
                                "debut": "26", "liquidation": "64"})[1]
    section = _lisible(_bloc_du_salaire(corps))
    assert phrase in section
    assert "autant qu'aujourd'hui" not in _lisible(corps)
    assert ("comme vous l'êtes déjà des 17 % que vous versez aujourd'hui" in section
            ) == (statut == "avocat")


def _bloc_du_salaire(corps: str) -> str:
    debut = corps.index('<h2 id="salaire-net">')
    return corps[debut:corps.index("<h2", debut + 1)]


def test_les_points_capitalises_s_ouvrent_avec_le_taux_unique():
    """« Quand il passe à 18 %, en 2030 » (Gilles, le 1er janvier 2027, décision
    156) : la page ouvrait le pilier en 2026 pour tous, et disait de l'artisan, dont
    la complémentaire garde ses réserves, qu'il « ne perçoit aucun revenu
    d'activité »."""
    def pilier(requete: dict) -> str:
        corps = rendre("/simuler", requete)[1]
        debut = corps.index("Le pilier capitalisé : 5")
        return _sans_balises(corps[debut:corps.index("</details>", debut)])

    prive = pilier(SIMULATION_TEMOIN)
    assert prive.startswith("Le pilier capitalisé : 5 % obligatoires dès 2030, et 5 % de plus")
    assert "À compter de 2030, 10 % de la rémunération sont prélevés" in prive
    assert "prélevés sur la même assiette que la cotisation notionnelle, de 2030 à" in prive
    public = pilier({**SIMULATION_TEMOIN, "statut": "fonctionnaire_etat"})
    assert public.startswith("Le pilier capitalisé : 5 % obligatoires dès 2026")
    for requete in (PART_EN_2028, {**SIMULATION_TEMOIN, "statut": "artisan"}):
        sans = pilier(requete)
        assert sans.startswith("Le pilier capitalisé : 5 % obligatoires, et 5 % de plus")
        assert ("Cette carrière ne verse rien au pilier : il vient avec le taux unique de 18 %, "
                "quand la complémentaire de l'assuré, ses réserves épuisées, entre au compte") in sans
        assert "aucun revenu d'activité" not in sans
    chomeur = pilier({**SIMULATION_TEMOIN, "interruptions": "2026:2040:chomage_indemnise"})
    assert "aucun revenu d'activité" in chomeur


def test_le_detail_de_la_proposition_dit_les_annees_au_taux_unique_et_la_caisse_restee_a_part():
    """Le compte d'un salarié du privé porte 25,83 % jusqu'en 2029, et 18 % ensuite
    (décision 40) : la page disait « les années 2026 à 2039 sont cotisées à 18 % ».
    La complémentaire d'un artisan garde des réserves jusqu'après 2070 : elle sert
    elle-même sa pension, celle du système 1, sans fonds ni compte, et le détail du
    système 4 comme le tableau « régime par régime » la portent à part."""
    corps = _sans_balises(rendre("/simuler", SIMULATION_TEMOIN)[1])
    assert ("Ici, les années 2030 à 2039 sont cotisées à 18 % ; celles d'avant 2030 le sont aux "
            "taux réels") in corps
    assert "le système 3 jusqu'à 2030, puis 18 % en répartition" in corps
    assert ("Au système 4, un régime unique remplace les autres à partir de 2030, quand votre "
            "complémentaire y entre : ce qui lui est versé a sa ligne") in corps

    artisan = rendre("/simuler", {**SIMULATION_TEMOIN, "statut": "artisan",
                                  "liquidation": "2040-01-01"})[1]
    debut = artisan.index("La garantie vieillesse du système 4, étape par étape")
    etapes = map(_lisible, re.findall(
        r"<tr>(.*?)</tr>", artisan[debut:artisan.index("</table>", debut)], re.S))
    part = next(ligne for ligne in etapes if ligne.startswith("d″) + complémentaire restée à part"))
    montant = re.search(r"(\d+,\d\d) € par an$", part)[1]
    debut = artisan.index("Les quatre systèmes, régime par régime, en euros de")
    rangee = next(ligne for ligne in map(_lisible, re.findall(
        r"<tr>(.*?)</tr>", artisan[debut:artisan.index("</table>", debut)], re.S))
        if ligne.startswith("Retraite complémentaire"))
    colonnes = re.findall(r"(\d+,\d\d) €", rangee)
    assert colonnes[0] == colonnes[3] == montant
    texte = _sans_balises(artisan)
    assert "à cinq différences près" in texte
    assert "La cinquième : votre complémentaire, qui garde des réserves, reste à part" in texte


def test_ce_que_les_recettes_paient_de_la_pension_recalculee_se_lit_une_fois_les_etapes_faites():
    """Le montant de la proposition est celui de 2034 ; ce que les recettes en
    paient se lit donc de 2034 à la fin, non dès 2026, quand les pensions de
    tous n'ont pas fini de baisser et que le régime unique n'en couvre que les
    trois quarts. Un départ de 1995 pèse surtout sur ces premières années : la
    page lui disait que les recettes n'en paieraient que 84 %, quand aucune
    année d'après 2034 ne descend sous 92 %."""
    corps = rendre("/simuler", {
        "situation": "retraite", "saisie_par": "revenu", "unite_revenu": "moyen",
        "salaire": "1", "naissance": "1935-03-01", "liquidation": "1995-04-01",
        "debut": "1955-09-01", "statut": "salarie_prive_non_cadre"})[1]
    texte = " ".join(_sans_balises(corps).replace("\u202f", " ").split())
    coefficients = {ligne.annee: ligne.coefficient("notionnel_liberal")
                    for ligne in site().contexte.cout().solde.annees}
    apres = [valeur for annee, valeur in coefficients.items() if annee >= FIN_DES_ETAPES]
    ligne = re.search(r"La proposition libérale (\d+) % (\d+) % (\d,\d+) ", texte)
    assert int(ligne[1]) == round(100 * coefficients[2026])
    assert round(min(apres), 2) <= float(ligne[3].replace(",", ".")) <= max(apres)
    assert f"Celle de la proposition se lit à compter de {FIN_DES_ETAPES}" in texte


def test_le_retraite_lit_le_chemin_de_sa_pension_depuis_son_depart():
    """Le cas type de ``tests/test_revalorisation.py``, saisi sur le site : un
    non-cadre né en 1950, parti en janvier 2012. Sa pension de 2026 est
    1 934,56 € bruts par mois — celle de son départ, 1 591,28 €, menée par
    les treize revalorisations du régime général (×1,2215) et la valeur du
    point Agirc-Arrco de la fin de 2026 (×1,2021), depuis celle de son départ,
    fixée en avril 2011 (étape 138.20) ; ×1,1855 avant le relèvement du
    1er novembre 2026. Le dépliant refait ce chemin régime par régime, dit
    la tranche de 2020 — 1 666,09 € en décembre 2019, donc 1 % — et ce que la
    page affichait avant : la pension du départ ramenée par les prix,
    1 986,14 €, que ce retraité n'a jamais touchée. L'Arrco se refait à la main :
    le taux moyen des entreprises chaque année, sur le salaire de référence, et
    les trois quarts des points en 1970, à 20 ans, avant l'affiliation à 21 ans
    (fiche `services_passes_unirs`) ; 4 684,00 points à 1,2135 €."""
    corps = rendre("/simuler", {
        "situation": "retraite", "saisie_par": "revenu", "salaire": "0.8",
        "unite_revenu": "moyen", "naissance": "1950-01-01", "liquidation": "62",
        "debut": "20", "statut": "salarie_prive_non_cadre", "sexe": "H"})[1]
    debut = corps.index('id="resultats-aujourdhui"')
    bloc = corps[debut:corps.index("</details>", debut)]
    texte = re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", bloc)).replace("\u202f", " ")
    assert "Votre pension a pris effet en janvier 2012." in texte
    assert "473,67 € ×1,2021 569,38 €" in texte
    assert "1 117,61 € ×1,2215 1 365,18 €" in texte
    assert "Pension du système actuel 1 591,28 € ×1,2157 1 934,56 €" in texte
    assert "votre pension de départ vaudrait 1 986,14 € bruts par mois" in texte
    assert "Pour vous, 1 666,09 € en décembre 2019 : +1,0 %." in texte


def test_le_chemin_de_la_pension_dit_le_plancher_que_les_majorations_ne_relevent_pas():
    """Les majorations forfaitaires de 1972 à 1982 « s'appliquaient au montant de
    base, avant comparaison au minimum et au maximum » (exposé de la Cnav
    « Montant de la retraite personnelle ») ; elles ne jouent pas « sur le
    minimum des pensions » (circulaire Cnav n° 2/72, A), et les 6 % de 1982
    vont à « tous les ex-invalides » (n° 79/82, B, 1°). La revalorisation de
    la ligne les comprend : la cellule de la règle dit ce qu'elle retire.
    Le salarié parti en avril 1970, porté à la pension minimum : 20,96 € par
    mois au départ, ×11,5478 — sans les 11,9 % du 1er avril 1970, le jour même
    de son départ —, dont les 6 % de décembre 1982 que le plancher ne
    reçoit pas, 20,96 × 11,5478 × 6/106 = 13,70 €. L'ex-invalide d'avril 1969
    porté à la pension minimum entière, au montant de l'AVTS, son autre
    plancher — la cellule nomme le premier, comme le détail de la liquidation —,
    de même : 19,69 × 13,3097 × 6/106 = 14,84 €. Celui que sa pension
    d'invalidité relève, que les 6 % relèvent avec elle, n'a rien de moins."""
    def chemin(requete: dict) -> str:
        corps = rendre("/simuler", requete)[1]
        debut = corps.index('id="resultats-aujourdhui"')
        bloc = corps[debut:corps.index("</details>", debut)]
        return html.unescape(re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", bloc))
                             ).replace("\u202f", " ")

    retire = ("coefficients de l'article L. 161-23-1, date après date (moins {} : portée "
              "à la pension minimum, plancher que les majorations forfaitaires de 1972 à "
              "1982 comprises dans sa revalorisation ne relèvent pas)")
    minimum = chemin({"naissance": "1905-03-15", "debut": "1945-03",
                      "liquidation": "1970-04", "salaire": "0.18"})
    assert "20,96 € ×11,5478 228,36 € " + retire.format("13,70 €") in minimum
    ex_invalide = {"naissance": "1909-03-15", "debut": "1945-03", "liquidation": "1969-04",
                   "interruptions": "1960:1969:invalidite"}
    a_l_avts = chemin({**ex_invalide, "salaire": "0.12"})
    assert "19,69 € ×13,3097 247,26 € " + retire.format("14,84 €") in a_l_avts
    a_l_invalidite = chemin({**ex_invalide, "salaire": "0.3"})
    assert "33,01 € ×13,3097 439,31 € coefficients de l'article L. 161-23-1, date après " \
        "date Retraite complémentaire des salariés non cadres" in a_l_invalidite
    assert "(moins " not in a_l_invalidite


POINT_CALEDONIEN = "valeur du point d'indice de la Nouvelle-Calédonie, hausse après hausse"


@pytest.mark.parametrize("naissance, a_la_retraite, au_depart, taux_du_depart, change", [
    # Délibération n° 169 de 2006, article 12 : 5 % depuis le 1er avril 2010.
    ("1958-01-01", "janvier 2018", ", au lieu de 5 % à votre départ", 0.05, "la hausse"),
    # Avant le 1er avril 2006, rien : l'exemption a duré jusqu'en mars 2014.
    ("1945-01-01", "janvier 2005", ", et rien à votre départ", 0.0, "la hausse"),
    ("1943-01-01", "janvier 2003", ", et rien à votre départ", 0.0, "la hausse"),
    # Délibération n° 422 : 9 % d'août 2024 à décembre 2025.
    ("1965-01-01", "janvier 2025", ", au lieu de 9 % à votre départ", 0.09, "la baisse"),
])
def test_le_chemin_de_la_pension_caledonienne_dit_ce_que_la_caisse_retient(
        naissance, a_la_retraite, au_depart, taux_du_depart, change):
    """La caisse de Nouvelle-Calédonie retient de toutes ses pensions une part
    que l'échéance choisit (Lp. 232-5) : « 8% pour la période comprise entre le
    1er janvier 2026 et le 31 décembre 2027 » (délibération n° 534 du
    23 décembre 2025), puis de nouveau 6 % (R. 232-7). La revalorisation, celle
    du point d'indice calédonien, ne la dit pas : la règle de la ligne en écrit
    les taux, et la comparaison avec les prix donne l'écart de ce qui est versé,
    puis ce qu'il serait sans elle."""
    corps = rendre("/simuler", {"naissance": naissance, "debut": "22", "liquidation": "60",
                                "statut": "fonctionnaire_pacifique", "salaire": "1"})[1]
    debut = corps.index('id="resultats-aujourdhui"')
    bloc = corps[debut:corps.index("</details>", debut)]
    texte = html.unescape(re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", bloc))
                          ).replace("\u202f", " ")
    assert f"Votre pension a pris effet en {a_la_retraite}." in texte
    montant = r"([\d ]+,\d\d) €"
    lue = re.search(rf"{montant} ×([\d,]+) {montant} {POINT_CALEDONIEN} "
                    rf"\(la caisse retient 8 % de toutes ses pensions{au_depart} ; "
                    rf"6 % dès janvier 2028\)", texte)
    assert lue, texte[:900]
    parti, coefficient, servi = (float(n.replace(" ", "").replace(",", "."))
                                 for n in lue.groups())
    assert servi == pytest.approx(parti * coefficient * 0.92 / (1 - taux_du_depart), abs=0.2)
    comparee = re.search(rf"vaudrait {montant} bruts par mois .*? Celle que vous touchez est de "
                         rf"{montant}, soit ([+-][\d,]+) % ?\. Sans {change} de ce que la caisse "
                         rf"retient, ce serait ([+-][\d,]+) % ?\.", texte)
    assert comparee, texte[-1500:]
    aux_prix, touchee, ecart, sans_elle = (float(n.replace(" ", "").replace(",", "."))
                                           for n in comparee.groups())
    assert touchee == servi
    assert ecart == pytest.approx(100 * (servi / aux_prix - 1), abs=0.06)
    assert sans_elle == pytest.approx(100 * (parti * coefficient / aux_prix - 1), abs=0.06)
    # Les tranches de janvier 2020 sont celles du régime général, que cette pension ne suit pas.
    assert "En 2020, la revalorisation" not in texte
    assert ("lues comme celles du point de l'État" in texte) == (int(a_la_retraite[-4:]) < 2010)
    # L'indice minimum de l'échelle locale n'est connu que depuis juillet 2003.
    assert ("Le minimum de pension de la caisse n'est pas connu à la date de votre départ"
            in texte) == (a_la_retraite == "janvier 2003")


@pytest.mark.parametrize("salaire, dit", [
    # Sa pension entière, 1 602,89 € au point de 2018, passe le minimum, 1 491,66 €, de moins
    # de 8 % : la caisse ne peut lui en prendre que 6,9.
    ("0.6", "la caisse en retient 6,9 %, au lieu de 5 % à votre départ, et non 8 % comme des "
            "autres pensions : elle s'arrête à son minimum ; 6 % dès janvier 2028"),
    # Celle-ci n'y arrive pas : la caisse l'y porte, et n'en retient rien.
    ("0.4", "au minimum de la caisse, qui n'en retient rien"),
])
def test_la_retenue_de_la_caisse_caledonienne_s_arrete_au_minimum(salaire, dit):
    """« En aucun cas, le montant de la pension, minorée [...] ne peut être
    inférieur aux minima prévus à l'article Lp. 232-3 » (Lp. 232-6). La caisse en
    publie le montant pour une pension complète : 179 782 francs par mois,
    indemnité de résidence comprise (clr.nc), soit 1 506,57 €."""
    corps = rendre("/simuler", {"naissance": "1958-01-01", "debut": "22", "liquidation": "60",
                                "statut": "fonctionnaire_pacifique", "salaire": salaire})[1]
    debut = corps.index('id="resultats-aujourdhui"')
    texte = html.unescape(re.sub(r"[ \t\n]+", " ", re.sub(
        r"<[^>]+>", " ", corps[debut:corps.index("</details>", debut)]))).replace("\u202f", " ")
    assert f"×1,0100 1 506,57 € {POINT_CALEDONIEN} ({dit})" in texte, texte[:900]


@pytest.mark.parametrize("naissance, a_la_retraite, coefficient, lues", [
    # Fiches des paramètres de la caisse : 239,62 F le point depuis avril 2017, 256,09 en 2026.
    ("1958-01-01", "janvier 2018", 256.09 / 239.62, True),
    # 31 590 F par mois pour 1 995 points en septembre 2006, dit le conseil économique et social.
    ("1947-01-01", "janvier 2007", 256.09 / 190.02, False),
])
def test_le_chemin_de_la_pension_de_la_cafat_suit_son_point(
        naissance, a_la_retraite, coefficient, lues):
    """La pension servie de la CAFAT est « le produit du nombre total de points acquis […] par
    la valeur du point » (loi du pays n° 2001-016, Lp. 100-13), que la caisse fixe chaque
    1er avril ; l'Agirc-Arrco, sa complémentaire, a le sien. Aucune ne suit le régime général,
    dont la page donnait la tranche de janvier 2020. Elle dit les valeurs que personne ne
    publie, et ne disait pas comment elles sont estimées."""
    corps = rendre("/simuler", {"naissance": naissance, "debut": "22", "liquidation": "60",
                                "statut": "salarie_nouvelle_caledonie", "salaire": "1"})[1]
    debut = corps.index('id="resultats-aujourdhui"')
    texte = html.unescape(re.sub(r"[ \t\n]+", " ", re.sub(
        r"<[^>]+>", " ", corps[debut:corps.index("</details>", debut)]))).replace("\u202f", " ")
    assert f"Votre pension a pris effet en {a_la_retraite}." in texte
    lue = re.search(r"CAFAT\) [\d ]+,\d\d € ×([\d,]+) [\d ]+,\d\d € "
                    r"valeur de service du point, année après année", texte)
    assert lue, texte[:900]
    assert float(lue[1].replace(",", ".")) == pytest.approx(coefficient, abs=1e-4)
    assert "En 2020, la revalorisation" not in texte
    assert "prolongées par la règle du régime général" not in texte
    assert ("les valeurs de point que ce calcul n'a pas lues chez la caisse, déduites d'autres "
            "documents ou estimées" in texte) != lues


def test_un_depart_a_venir_annonce_le_taux_que_la_caisse_a_deja_vote():
    """Parti en janvier 2027 de la caisse de Nouvelle-Calédonie, à 8 %, il n'en
    perdra plus que 6 dès 2028 (délibération n° 534 : 8 % jusqu'au 31 décembre
    2027) ; parti en 2028, le taux ne change plus. Un départ passé lit la suite
    dans sa pension d'aujourd'hui, non dans le calcul de celle du départ. Les
    8 % portent une pension modeste sous son minimum, les 6 % non : le taux à
    venir se dit après le premier, et le minimum ensuite."""
    def calcul(naissance, salaire="1"):
        corps = rendre("/simuler", {"naissance": naissance, "debut": "22", "liquidation": "60",
                                    "statut": "fonctionnaire_pacifique", "salaire": salaire})[1]
        texte = html.unescape(re.sub(r"[ \t\n]+", " ", re.sub(r"<[^>]+>", " ", corps))
                              ).replace("\u202f", " ")
        return re.search(r"× \d+/160, (moins .*?) Pension du système actuel", texte)[1]
    retenue = "que la caisse retient de toutes ses pensions"
    assert calcul("1967-01-01") == f"moins 8 % {retenue}, 6 % dès janvier 2028"
    assert calcul("1968-01-01") == f"moins 6 % {retenue}"
    assert calcul("1958-01-01") == f"moins 5 % {retenue}"
    modeste = calcul("1967-01-01", "0.57")
    porte = re.match(
        rf"moins 8 % {retenue}, 6 % dès janvier 2028 = 18 [\d ,]+ €, porté au minimum de pension "
        r"par \+ ([\d,]+) € \(80 % de l'indice 230, indemnité de résidence comprise = 18 [\d ,]+ €\)",
        modeste)
    assert porte, modeste
    assert (f"+ Minimum de pension des fonctionnaires de Nouvelle-Calédonie {porte[1]} €"
            in modeste)


def test_aucun_lien_ne_remplace_le_lecteur_par_une_ancre():
    """Derrière le `#` vit le lecteur — sa carrière, ses réglages. Un lien
    « #resultats-financement » le remplaçait : le routeur relisait la page sans
    la simulation, et le lecteur qui cliquait dans la clé de lecture la
    perdait. Tout lien interne nomme sa page ; une section se rejoint par
    ``data-vers``, que le script de la page traite sans toucher à l'adresse, ou
    par une adresse qui nomme la page et la section
    (``../cout/#cout-equilibre``)."""
    pages = [("/simuler", SIMULATION_TEMOIN)] + [(chemin, {}) for chemin in TITRES]
    for chemin, parametres in pages:
        corps = rendre(chemin, parametres)[1]
        ancres = re.findall(r'href="(#[^/"][^"]*)"', corps)
        assert not ancres, f"{chemin} : {ancres}"


def test_tout_lien_interne_mene_a_une_page_qui_existe():
    """Un lien relatif mal compté ne mène nulle part. Depuis le dossier d'une
    page, « methode/ » descend dans un dossier qui n'existe pas : il faut
    remonter d'un cran (« ../methode/ »). Chaque lien du site, résolu depuis la
    page où il est posé comme le navigateur le suit, aboutit à l'une des neuf
    pages ; et un lien vers un site extérieur ne se prend pas pour l'un d'eux."""
    pages = [("/simuler", SIMULATION_TEMOIN)] + [(chemin, {}) for chemin in TITRES]
    for chemin, parametres in pages:
        corps = g.entete(chemin) + rendre(chemin, parametres)[1]
        for adresse, route, _ in liens_internes(chemin, corps):
            assert route in TITRES, (
                f"{chemin} : le lien {adresse!r} mène à {route!r}, qui n'est pas une page")


def test_chaque_renvoi_vise_une_section_qui_existe():
    """``data-vers`` ouvre une section sans toucher à la page : une cible
    absente laisse le lien agir en lien ordinaire, et le lecteur arrive en
    haut d'une page au lieu de la section promise. La cible est cherchée sur
    la page que le lien désigne — la même, le plus souvent ; celle de Coût
    quand Carrières types renvoie au coefficient d'équilibre.

    L'adresse du lien nomme la même section derrière son `#` : d'une page à
    l'autre c'est elle qui la porte, le routeur de la page d'arrivée l'ouvre
    (action 174), et le lien se copie sans rien perdre."""
    pages = [("/simuler", SIMULATION_TEMOIN)] + [(chemin, {}) for chemin in TITRES]
    rendues = {}
    for chemin, parametres in pages:
        corps = rendre(chemin, parametres)[1]
        rendues.setdefault(chemin, corps)
        for adresse, cible in re.findall(r'<a href="([^"]*)"[^>]* data-vers="([^"]+)"', corps):
            route, fragment = vise(chemin, adresse)
            assert route in TITRES, f"{chemin} : {adresse!r} ne mène à aucune page"
            destination = corps if route == chemin else rendues.setdefault(
                route, rendre(route, {})[1])
            assert f'id="{cible}"' in destination, (
                f"{chemin} : section {cible!r} absente de {route}")
            assert cible in fragment.split("&"), (
                f"{chemin} : {adresse!r} ne nomme pas la section {cible!r}")


def test_toute_section_visee_par_une_adresse_existe():
    """Une adresse qui nomme une section derrière le `#` (``../methode/#sources``)
    la trouve sur la page qu'elle vise : un mot sans « = » est une section, et
    une section absente laissait le lecteur en haut de la page sans rien lui
    dire (action 174)."""
    pages = [("/simuler", SIMULATION_TEMOIN)] + [(chemin, {}) for chemin in TITRES]
    rendues = {}
    for chemin, parametres in pages:
        corps = g.entete(chemin) + rendre(chemin, parametres)[1]
        rendues.setdefault(chemin, corps)
        for adresse, route, fragment in liens_internes(chemin, corps):
            for morceau in fragment.split("&"):
                if not morceau or "=" in morceau or morceau == "contenu":
                    continue
                destination = rendues.setdefault(route, rendre(route, {})[1])
                assert f'id="{morceau}"' in destination, (
                    f"{chemin} : {adresse!r} vise la section {morceau!r}, "
                    f"absente de {route}")


#: Les questions de l'accueil, dans l'ordre où elles s'y posent. La page les
#: compose à la française (`g.typographier`) : une espace insécable avant
#: « ? » et « : ».
QUESTIONS_DE_L_ELECTEUR = (
    "Ma retraite va-t-elle baisser ?",
    "Je suis déjà à la retraite : qu'est-ce qui change pour moi ?",
    "Pourquoi changer de système ?",
    "Que deviennent mes trimestres et mes points ?",
    "À quel âge pourrai-je partir ?",
    "Qu'est-ce qui change sur ma fiche de paie ?",
    "Et les petites retraites ?",
    "Et si je meurs ? Et mon conjoint ?",
    "Mon argent sera-t-il placé en Bourse ?",
    "Et les fonctionnaires, les régimes spéciaux ?",
    "Comment passe-t-on d'un système à l'autre ?",
    "Combien cela coûte-t-il, et qui paie ?",
    "Ces chiffres sont-ils fiables ?",
)


#: Ce que chaque question de l'accueil range derrière sa réponse courte : le
#: titre du développement qui la traitait, jusqu'au 23 septembre 2026, dans
#: un second empilement de dépliants, « Pour aller plus loin ».
DEVELOPPEMENTS_DES_QUESTIONS = {
    "Pourquoi changer de système ?": "En quoi ce serait plus juste",
    "Qu'est-ce qui change sur ma fiche de paie ?": "Les impôts que nous supprimons",
    "Et les petites retraites ?":
        "Le plancher, et ce qu'il change pour les petites pensions",
    "Mon argent sera-t-il placé en Bourse ?": "La part capitalisée :",
    "Combien cela coûte-t-il, et qui paie ?":
        "Ce qui pouvait nous arrêter, et ce que nous en avons fait",
    "Ces chiffres sont-ils fiables ?": "Pourquoi ce site.",
}


def test_l_accueil_range_chaque_sujet_sous_une_seule_question():
    """« Même moi je m'y perds » (23 septembre 2026).

    L'accueil alignait deux piles de dépliants : onze questions de l'électeur,
    puis neuf « Pour aller plus loin » qui reprenaient les mêmes sujets dans la
    voix du programme — le plancher, la part capitalisée, le coût —, et vers
    lesquels chaque réponse courte renvoyait : vingt titres en deux voix. Il
    n'y a plus qu'une liste de treize questions : chaque développement est
    rangé derrière la réponse courte de la question qu'il traite, et les deux
    dépliants qui ne faisaient que redire sont partis — le calcul, que les
    trois gestes disent en clair, et un plan du site que le bandeau porte.
    """
    corps = html.unescape(rendre("/", {})[1])
    assert "Pour aller plus loin" not in corps
    depliants = re.findall(
        r'<details class="section"(?: id="[^"]+")?><summary>.*?<span>(.*?)</span>'
        r"</summary>(.*?)</details>", corps, re.S)
    # Une seule liste, faite de questions.
    assert [titre for titre, _ in depliants] == [
        g.typographier(question) for question in QUESTIONS_DE_L_ELECTEUR]
    reponses = dict(depliants)
    for question, developpement in DEVELOPPEMENTS_DES_QUESTIONS.items():
        question, developpement = g.typographier(question), g.typographier(developpement)
        assert developpement in reponses[question], (question, developpement)
        # La réponse courte vient d'abord, le développement ensuite.
        assert reponses[question].index("<p>") < reponses[question].index(
            developpement), question
    # Les trois gestes ne se disent qu'une fois : en clair, sous leur titre.
    assert corps.count("On inscrit</strong>") == 1
    assert corps.count("On revalorise</strong>") == 1


def test_l_accueil_repond_aux_questions_de_l_electeur(contexte):
    """L'électeur arrive avec ses questions, pas avec le plan du programme.

    Elles sont posées dans ses mots, après le tableau qui oppose les deux
    systèmes, chacune repliée sur sa réponse : la liste se parcourt du regard
    et ne coûte rien au budget de lecture. La première est celle qui coûte, et
    sa réponse dit ce que le simulateur montrera.
    """
    corps = rendre("/", {})[1]
    texte = html.unescape(corps)
    questions = [g.typographier(question) for question in QUESTIONS_DE_L_ELECTEUR]
    rangs = [texte.index(f"<span>{question}</span></summary>") for question in questions]
    assert rangs == sorted(rangs), "les questions ne sont plus dans l'ordre"
    assert texte.index("Le système actuel et notre programme") < rangs[0]
    assert rangs[-1] < texte.index("Vérifiez plutôt que de nous croire")
    # Repliées : aucune réponse ne se lit sans avoir ouvert sa question.
    visible = html.unescape(_hors_depliants(corps))
    assert "<h2>Vos questions</h2>" in visible
    for question in questions:
        assert question not in visible
    # La réponse à la première question ne se dérobe pas.
    assert ("Le plus souvent, elle sera plus basse que ce que le système "
            "actuel\npromet, de l'ordre ") in texte
    # Les montants de la garantie sont ceux des paramètres.
    base = contexte.base
    assert g.euros(base.garantie_vieillesse_mensuelle
                   + base.allocation_isolement_mensuelle) in texte


def _replier(texte: str) -> str:
    """Les blancs du HTML repliés, SAUF les espaces fines et insécables.

    ``str.split()`` les compte pour des blancs : « 31 % » avec son espace fine
    en devenait un autre texte que celui que la page écrit.
    """
    return re.sub(r"[ \t\n]+", " ", texte)


def test_l_accueil_dit_de_combien_la_retraite_baisse(contexte):
    """« Pour que les gens aient une idée de la baisse » (23 septembre 2026).

    L'accueil disait que la retraite serait le plus souvent plus basse, sans
    dire de combien. Il le dit à deux endroits, et au même chiffre : dans le
    tableau qui oppose les deux systèmes, OUVERT — c'est ce que le lecteur
    pressé voit —, et dans la réponse à la première question, qui détaille les
    trois écarts médians. Les chiffres sont ceux du bilan figé, écrits sans
    signe parce que la phrase dit « baisse » ; l'ordre de grandeur en toutes
    lettres est tiré des deux écarts de ce qu'on touche sans rien ajouter.
    """
    corps = rendre("/", {})[1]
    texte = _replier(html.unescape(corps))
    ecarts = contexte.bilan().ecarts
    assert ecarts is not None, "le bilan figé ne porte pas les écarts médians"
    ordre = pages._ordre_de_grandeur(site().contexte.bilan().ecarts)

    # Le tableau, sans rien déplier.
    visible = _replier(html.unescape(_hors_depliants(corps)))
    assert (f'<th class="" scope="row">Votre retraite</th><td class="texte">ce que '
            f'votre régime promet</td><td class="texte">{ordre} de moins, en '
            "médiane</td>") in visible

    # La réponse : l'ordre de grandeur en gras, puis les trois médianes.
    assert (f"<strong>Le plus souvent, elle sera plus basse que ce que le "
            f"système actuel promet, {ordre}.</strong>") in texte
    for ecart in (ecarts.a_venir, ecarts.a_venir_volontaire, ecarts.deja_liquidees):
        assert ecart < 0.0
        assert f"{g.pourcentage(-ecart, decimales=0)}" in texte
    assert (f"la baisse médiane est de {g.pourcentage(-ecarts.a_venir, decimales=0)} "
            "pour qui n'est pas encore à la retraite") in texte
    assert (f"la pension d'aujourd'hui baisse ainsi de "
            f"{g.pourcentage(-ecarts.deja_liquidees, decimales=0)} en médiane") in texte
    # La preuve est à un clic : la grille des carrières types.
    assert '<a href="cas-types/">treize carrières types</a>' in texte


def test_l_accueil_dit_au_retraite_les_etapes_et_ce_que_sa_pension_suit_ensuite():
    """L'accueil disait que la pension recalculée « reste ensuite revalorisée sur
    les prix », et le tableau des points de blocage que « l'indexation sur les
    prix est conservée » : la règle d'avant la décision 153, qui lui fait suivre
    la masse salariale dès que sa caisse est entrée au compte. La baisse se fait
    par cinquièmes à compter de 2026 (décision 87), de 2030 pour la part de
    l'Agirc-Arrco (décision 154), et une caisse n'entre qu'une fois ses réserves
    épuisées (décision 37)."""
    texte = _replier(html.unescape(re.sub(r"<[^>]+>", "", rendre("/", {})[1]))
                     .replace("\u202f", " "))
    reponse = texte[texte.index("Votre pension serait recalculée sur ce qui"):]
    reponse = reponse[:reponse.index("Pour votre cas, choisissez")]
    assert ("Elle y passe par étapes, un cinquième de l'écart par an, à compter de 2026 pour la "
            "retraite de base et de 2030 pour l'Agirc-Arrco, puis suit les salaires du pays, "
            "moins 1 %") in reponse
    assert "sur les prix" not in reponse
    assert ("le compte remplace par cinquièmes la pension du droit en vigueur, et ce qui n'a "
            "pas été cotisé n'est plus servi") in texte
    assert ("Une caisse qui a des réserves garde ses cotisations et ses pensions jusqu'à ce "
            "qu'elles s'épuisent") in texte
    assert ("Elle entre alors au compte, et ses pensions y passent par cinquièmes à leur tour\xa0: "
            "l'Agirc-Arrco en 2030") in texte
    assert "l'indexation sur les prix est conservée" not in texte
    assert ("Nous ne retirons que ce qui n'a pas été cotisé, par cinquièmes et non d'un coup, "
            "et la garantie est dans le même texte.") in texte
    assert "les prix gardés aux pensions déjà servies" not in texte
    assert ("l'âge légal de 65 ans, la baisse par étapes des pensions déjà servies et l'attente "
            "des complémentaires compris.") in texte


def test_l_accueil_et_la_methode_disent_le_fonds_des_mauvaises_annees():
    """Un centième de chaque pension que le compte mène va à un fonds, qui la
    tient l'année où la masse salariale recule, avec ce qu'il a et rien d'autre
    (décisions 138 et 147). L'accueil n'en disait rien, et répondait à « Mon
    argent sera-t-il placé en Bourse ? » que, hors l'épargne de chacun, « rien
    n'est placé » : ce centième, lui, est mis de côté."""
    accueil, methode = (
        _replier(re.sub("[\u00a0\u202f]", " ", html.unescape(
            re.sub(r"<[^>]+>", "", rendre(chemin, {})[1]))))
        for chemin in ("/", "/methode"))
    assert ("puis suit les salaires du pays, moins 1 % qui va à un fonds : l'année où ces salaires "
            "reculent, il comble la baisse avec ce qu'il a.") in accueil
    assert "et rien n'est placé" not in accueil
    assert ("les cotisations de l'année paient les pensions de l'année. Deux choses seulement sont "
            "mises de côté : 1 % de chaque pension, dans un fonds pour les années où les salaires "
            "reculent, et l'épargne à votre nom (5 %, et ce que vous y ajoutez). Celle-ci est "
            "placée sur des titres d'État") in accueil
    assert ("Un fonds, que les retraités alimentent de 1 % de leur pension, la tient l'année où la "
            "masse salariale recule ; quand il est vide, la baisse s'applique.") in accueil
    assert ("Il met enfin de côté 1 % de chaque pension que la masse salariale revalorise, dans un "
            "fonds qui la tient l'année où elle recule.") in methode


@pytest.mark.parametrize(("part", "mots"), [
    (0.24, "un quart"), (0.31, "un tiers"), (0.26, "un quart"),
    (0.48, "la moitié"), (0.05, "un dixième"), (0.9, "trois quarts"),
])
def test_une_part_se_dit_par_la_fraction_la_plus_proche(part, mots):
    assert pages._fraction_en_mots(part) == mots


def test_l_ordre_de_grandeur_elide_ce_qu_il_faut():
    """« d'un quart », mais « de la moitié » et « de deux cinquièmes »."""
    def ecarts(a_venir, deja, volontaire=None):
        """Les écarts du bilan, tels que le site les lit dans son paquet."""
        return module("bilan").EcartsFiges(dataclasses.asdict(EcartsFiges(
            a_venir=a_venir, a_venir_volontaire=a_venir if volontaire is None else volontaire,
            deja_liquidees=deja, cases_a_venir=1, cases_deja_liquidees=1)))

    assert pages._ordre_de_grandeur(ecarts(-0.31, -0.26)) == "de l'ordre d'un quart à un tiers"
    assert pages._ordre_de_grandeur(ecarts(-0.33, -0.34)) == "de l'ordre d'un tiers"
    assert pages._ordre_de_grandeur(ecarts(-0.5, -0.4)) == (
        "de l'ordre de deux cinquièmes à la moitié")
    # Les cinq points volontaires n'entrent pas dans l'ordre de grandeur.
    assert pages._ordre_de_grandeur(ecarts(-0.31, -0.31, volontaire=-0.05)) == (
        "de l'ordre d'un tiers")


def test_un_scenario_n_affiche_que_les_euros_de_l_annee_de_reference():
    """UNE PENSION par scénario, et dans une seule unité.

    Chaque ligne portait deux nombres pour la même grandeur : le pouvoir
    d'achat d'aujourd'hui, et la somme nominale du mois du départ — « 3 190,21 €
    par mois, en euros de 2039 ». Des euros d'une année que personne n'a en
    poche, qu'il fallait une légende pour distinguer des autres, et qui
    doublaient les quatre lignes de la comparaison.

    Ce que ce test interdit est donc la SECONDE UNITÉ, pas le second chiffre.
    Le salaire net que le système laisse pendant la carrière a le droit de se
    tenir à côté de la pension : c'est une autre grandeur, elle porte son
    étiquette, et c'est même ce qui sépare les quatre systèmes avant la
    retraite. Ce que les comptes du système FINANCENT de cette pension y a
    rejoint le salaire, pour la même raison et sous la même règle : une
    étiquette, et l'unité des autres.

    Une seule chose reste exigée — un seul `chiffre principal`, celui de la
    pension, et lui seul dans les euros de l'année de référence.
    """
    corps = rendre("/simuler", SIMULATION_TEMOIN)[1]
    depart = SIMULATION_TEMOIN["liquidation"][:4]
    for bloc in corps.split('<div class="scenario">')[1:]:
        entete = bloc.split('<div class="barre')[0]
        assert entete.count('class="chiffre principal"') == 1
        assert f"en euros de {depart}" not in entete
        # L'unité longue a quitté les cartes — deux mots suffisent sous chaque
        # nombre — et la clé de lecture la porte une fois pour toutes. Ce que
        # la carte doit dire, c'est le MODE, et le même pour TOUS ses chiffres :
        # le test compte donc les unités plutôt qu'il n'en fixe le nombre, et
        # exige qu'aucune ne s'écarte des autres.
        unites = re.findall(r'<span class="unite">([^<]*)</span>', entete)
        assert unites
        assert set(unites) == {"€ net/mois"}
        # Le second chiffre, s'il est là, dit de quoi il parle : sans son
        # étiquette, deux nombres se toucheraient sans que rien ne les sépare.
        if 'class="chiffre salaire"' in entete:
            assert ">salaire</span>" in entete
            assert "€ net/mois" in entete
        # Le troisième, de même : il dit ce que les comptes financent de la
        # pension promise, et il ne paraît que là où ils en financent moins
        # qu'elle. Sans son étiquette, il se lirait comme un montant de plus.
        if 'class="chiffre finance"' in entete:
            assert ">vraiment payé</span>" in entete
    assert "Deux fois le même montant" not in corps
    assert "grand chiffre" not in corps
    assert f"en euros de {depart}" not in corps.split('<div class="carte">')[0]
    assert ("en net tous les trois, par mois, en euros d'aujourd'hui"
            in " ".join(corps.split()))


def test_le_salaire_net_se_lit_a_cote_de_chaque_pension():
    """Les quatre systèmes portent leur salaire net, et trois portent le même.

    C'est le propos : les systèmes 1, 2 et 3 ne changent pas ce qui est
    PRÉLEVÉ, seulement ce qui est porté au compte. Voir le même nombre trois
    fois puis un quatrième différent est ce qui le montre sans une phrase.
    L'écart n'est donc écrit que sur la ligne qui en a un.
    """
    corps = rendre("/simuler", SIMULATION_TEMOIN)[1]
    entetes = [bloc.split('<div class="barre')[0]
               for bloc in corps.split('<div class="scenario">')[1:]]
    assert len(entetes) == 4
    salaires = [re.search(r'class="chiffre salaire">\s*'
                          r'<span class="categorie">salaire</span>\s*'
                          r'<span class="somme">([^<]+)</span>', entete)
                for entete in entetes]
    assert all(salaires), "un scénario n'affiche pas son salaire net"
    montants = [s.group(1) for s in salaires]
    assert montants[0] == montants[1] == montants[2], (
        "les systèmes 1 à 3 prélèvent la même chose : leur salaire net doit "
        f"être le même, et vaut {montants[:3]}"
    )
    assert montants[3] != montants[0], (
        "le système 4 change le prélèvement : son salaire net doit différer"
    )
    # L'écart de SALAIRE, et lui seul : le troisième chiffre de chaque ligne
    # porte le sien — « il manque tant par mois » —, dans le même idiome et
    # sous la même classe. Les distinguer par le texte plutôt que par le
    # compte évite de faire échouer ce test-ci pour un manque de financement,
    # qui n'est pas son sujet.
    def _ecarts_de_salaire(entete: str) -> list[str]:
        return [texte for texte in re.findall(r'<span class="ecart">(.*?)</span>',
                                              entete, re.S)
                if "il manque" not in texte]

    assert len(_ecarts_de_salaire(entetes[3])) == 1
    assert sum(len(_ecarts_de_salaire(entete)) for entete in entetes[:3]) == 0


def test_le_tableau_du_plancher_est_en_haut_de_l_accueil():
    """L'argument le plus parlant du site — « 300 € et 1 500 € : 0 € aujourd'hui,
    500 € avec la garantie » — se lit sans rien déplier, avant le tableau qui
    oppose les deux systèmes, et n'est plus répété dans le dépliant."""
    corps = rendre("/", {})[1]
    visible = _hors_depliants(corps)
    assert "Ce que le plancher individualisé change, par mois" in visible
    # Des espaces insécables : « 1 500 / € » se coupait en deux sur un téléphone.
    # Les montants sont ceux du site, à espace fine insécable, depuis que les
    # deux colonnes sont calculées (23 septembre 2026).
    assert "\u202f€ et 1\u202f500\u202f€" in visible
    assert visible.index("300\u202f€ et 1\u202f500\u202f€") < visible.index("Le système actuel et notre programme")
    assert corps.count("<caption><span>Ce que le plancher individualisé change, par mois</span></caption>") == 1
    assert "Le tableau du haut de page le montre" in corps


# -- la revue du 15 septembre 2026 : le thème « architecture » -----------------


def test_la_navigation_met_l_electeur_d_abord():
    """Deux voix dans le bandeau : ce que l'électeur vient chercher, puis ce
    qui permet de le vérifier.

    Dix onglets de même poids ne disaient pas par où commencer, et six d'entre
    eux ne répondent qu'à qui veut vérifier. Les pages qui répondent aux
    questions de l'électeur — le programme, sa retraite, le coût, pourquoi
    changer — restent des onglets ; celles qui les prouvent passent derrière
    une étiquette qui SE VOIT, « Pour vérifier ». Les autres étiquettes restent
    dites aux synthèses vocales et sorties de l'écran, par `clip-path` et non
    par `display: none`.

    Les libellés disent ce qu'on trouve : « Avantages » se lisait comme les
    avantages de la réforme, « Risque » ne disait pas de quoi, « Trajectoire »
    et « Cas types » étaient des mots du modèle.
    """
    entete = g.entete("/cout")
    groupes = re.findall(r'<span class="(groupe(?: secondaire)?)"><span class="etiquette">(.*?)</span>'
                         r'(?:<button type="button" class="deplier"[^>]*>.*?</button>)?'
                         r'<span class="liens"(?: id="[^"]+")?>(.*?)</span></span>', entete)
    assert [(classe, etiquette) for classe, etiquette, _ in groupes] == [
        ("groupe", "L&#x27;essentiel"), ("groupe", "Faire connaître"),
        ("groupe secondaire", "Pour vérifier")]
    pages = [re.findall(r'href="([^"]+)"', liens) for _, _, liens in groupes]
    # « Le saviez-vous ? » rejoint Partager le 4 octobre 2026 : des cartes à
    # publier, ce qu'on fait APRÈS avoir lu, et non un cinquième onglet en tête.
    assert pages == [["../", "../simuler/", "./", "../risque/"],
                     ["../partager/", "../saviez-vous/"],
                     ["../regimes/", "../cas-types/", "../avantages/", "../methode/"]]
    libelles = [re.findall(r">([^<]+)</a>", liens) for _, _, liens in groupes]
    assert libelles == [["Programme", "Simuler", "Coût", "Pourquoi changer"],
                        ["Partager", "Le saviez-vous ?"],
                        ["Les régimes de retraite", "Carrières types", "Droits non cotisés",
                         "Méthode et sources"]]
    assert 'href="./" aria-current="page"' in entete
    assert [chemin for chemin, _ in g.LIENS] == [
        "/", "/simuler", "/cout", "/risque", "/partager", "/saviez-vous",
        "/regimes", "/cas-types", "/avantages", "/methode"]
    # Le titre de chaque page est le libellé de son onglet : c'est lui que
    # l'onglet du navigateur affiche.
    assert dict(g.LIENS) == TITRES
    assert list(TITRES) == [chemin for chemin, _ in g.LIENS]
    # L'étiquette est masquée à l'œil, pas à l'oreille ; celle du groupe
    # secondaire, elle, se voit.
    assert "nav .etiquette" in FEUILLE_DE_STYLE
    etiquette = FEUILLE_DE_STYLE.split("nav .etiquette {")[1].split("}")[0]
    assert "clip-path" in etiquette and "display: none" not in etiquette, (
        "une étiquette en display:none quitte aussi l'arbre d'accessibilité"
    )
    visible = FEUILLE_DE_STYLE.split("nav .groupe.secondaire .etiquette {")[1].split("}")[0]
    assert "clip-path: none" in visible
    # L'onglet courant ne se signale pas QUE par la couleur : un soulignement
    # épais le marque, et `aria-current` l'annonce.
    actif = FEUILLE_DE_STYLE.split('nav a[aria-current="page"] {')[1].split("}")[0]
    assert "border-bottom-color" in actif


def test_les_adresses_des_pages_parties_menent_a_leur_contenu():
    """Huit pages au lieu de dix (23 septembre 2026) : « Cumul versé » redisait
    un dépliant des résultats, « Sources » est devenue la fin de Méthode.

    Leurs adresses restent valides — le site parent et des partages les
    portent — et rendent la page qui les a remplacées ; la section qui porte
    leur contenu existe sur cette page, et le routeur l'ouvre. Elles vivent avec
    les adresses (``adresses.js``, action 174).
    """
    from pathlib import Path

    assert set(pages.ANCIENNES_ROUTES) == {"/trajectoire", "/donnees"}
    for ancienne, (page, section) in pages.ANCIENNES_ROUTES.items():
        assert ancienne not in TITRES and page in TITRES
        parametres = SIMULATION_TEMOIN if page == "/simuler" else {}
        titre, corps = rendre(ancienne, parametres)
        assert (titre, corps) == rendre(page, parametres), ancienne
        assert f'id="{section}"' in corps, (ancienne, section)

    racine = Path(__file__).resolve().parents[1]
    adresses = (racine / "moteur" / "js" / "adresses.js").read_text(encoding="utf-8")
    assert '"/trajectoire": ["/simuler", "cumul"],' in adresses
    assert '"/donnees": ["/methode", "sources"],' in adresses
    assert "ANCIENNES_ROUTES[route]" in adresses
    assert "if (cible.section) { ouvrirSection(cible.section); }" in page_et_routeur()


def test_sur_un_telephone_le_groupe_pour_verifier_se_replie():
    """« Le menu sur téléphone occupe quatre lignes avant même le titre »
    (23 septembre 2026). Le groupe « Pour vérifier » en prenait deux à lui
    seul : il se replie derrière un bouton qui porte son nom et son état, à la
    suite des onglets, et la barre tient en deux rangées à 390 points.

    Le bouton n'existe qu'à l'écran étroit : au-delà, l'étiquette reste un
    texte et les liens restent sous les yeux. Il s'ouvre de lui-même quand la
    page courante est dans le groupe, pour que l'onglet courant se voie. Le
    basculement vit dans ``index.html``, en écoute déléguée : le bandeau est
    réécrit à chaque page, un gestionnaire posé sur le bouton partirait avec.
    """
    def bouton(chemin: str) -> str:
        entete = g.entete(chemin)
        trouves = re.findall(r'<button type="button" class="deplier"[^>]*>', entete)
        assert len(trouves) == 1, f"{chemin} : {len(trouves)} boutons de repli"
        cible = re.search(r'aria-controls="([^"]+)"', trouves[0]).group(1)
        assert f'<span class="liens" id="{cible}">' in entete
        return trouves[0]

    assert 'aria-expanded="false"' in bouton("/")
    assert 'aria-expanded="false"' in bouton("/cout")
    secondaires = dict(g.GROUPES_NAVIGATION)[g.GROUPE_SECONDAIRE]
    for chemin, _ in secondaires:
        assert 'aria-expanded="true"' in bouton(chemin), chemin

    style = FEUILLE_DE_STYLE
    assert "nav .deplier { display: none; }" in style
    etroit = style.split("@media (max-width: 48rem) {\n  nav .groupe.secondaire { display: contents; }")
    assert len(etroit) == 2, "le repli n'est plus réservé à l'écran étroit"
    assert 'nav .deplier[aria-expanded="false"] + .liens { display: none; }' in etroit[1]

    from pathlib import Path
    script = page_et_routeur()
    assert 'closest?.("nav button.deplier")' in script
    assert 'bouton.setAttribute("aria-expanded", String(ouvrir));' in script


def test_l_accueil_suit_la_typographie_francaise():
    """Une espace insécable avant les deux-points, le point-virgule, les
    points d'interrogation et d'exclamation, le signe pour cent, et à
    l'intérieur des guillemets : sans elle, « ? » ou « : » partait seul au
    début de la ligne suivante. Le 5 novembre 2026, l'accueil en portait une
    centaine d'ordinaires, des questions aux réponses. Le texte se compose
    au rendu (`g.typographier`), et le code, le JSON et les scripts n'en sont
    pas touchés.
    """
    _, corps = rendre("/", {})
    assert "<h2" in corps
    texte = re.sub(r"<(script|style|pre|code|textarea)\b.*?</\1>", "", corps, flags=re.S)
    texte = html.unescape(re.sub(r"<[^>]+>", "", texte))
    fautes = re.findall(r".{0,30}(?:[ \t\n][?!;:]|\d[ \t\n]%|«[ \t\n]|[ \t\n]»).{0,10}", texte)
    assert not fautes, f"{len(fautes)} espaces ordinaires : {fautes[:20]}"
    assert g.typographier('<p>Et si je meurs ? 18 % : « oui »</p><code>a :b</code>') == (
        "<p>Et si je meurs ? 18 % : « oui »</p><code>a :b</code>")


def test_sur_un_telephone_le_bandeau_se_replie_derriere_un_seul_bouton():
    """Même replié, le groupe « Pour vérifier » laissait au bandeau collé trois
    rangées sur un téléphone, 170 points avant le titre (5 novembre 2026).
    Sous 48 rem, la navigation entière se replie derrière un bouton « Menu »,
    à droite du nom du site : le bandeau tient en une rangée. Le bouton porte
    son état et désigne ce qu'il ouvre ; il est fermé sur chaque page, et
    n'existe pas au-delà, où les onglets restent sous les yeux.
    """
    for chemin in ("/", "/cout", "/methode"):
        entete = g.entete(chemin)
        boutons = re.findall(r'<button type="button" class="menu"[^>]*>', entete)
        assert len(boutons) == 1, f"{chemin} : {len(boutons)} boutons de menu"
        assert 'aria-expanded="false"' in boutons[0], chemin
        cible = re.search(r'aria-controls="([^"]+)"', boutons[0]).group(1)
        assert re.search(rf'</button>\s*<nav id="{cible}" aria-label="Navigation principale">',
                         entete), chemin

    style = FEUILLE_DE_STYLE
    assert "header.bandeau .menu { display: none; }" in style
    etroit = style.split("@media (max-width: 48rem) {\n  header.bandeau .menu {")
    assert len(etroit) == 2, "le menu n'est plus réservé à l'écran étroit"
    assert 'header.bandeau .menu[aria-expanded="false"] + nav { display: none; }' in etroit[1]

    script = page_et_routeur()
    assert 'closest?.("header.bandeau button.menu")' in script
    assert 'menu.setAttribute("aria-expanded", String(ouvrir));' in script


def test_les_pages_complementaires_se_renvoient_l_une_a_l_autre():
    """Programme, Méthode et Cas types se renvoient dans les deux sens.

    Programme renvoyait à Méthode et à Cas types ; rien ne revenait. Méthode
    renvoie désormais au programme et aux treize carrières, Cas types à la
    proposition. Le contrôle porte sur les six sens.
    """
    pages = {chemin: rendre(chemin, {})[1]
             for chemin in ("/", "/methode", "/cas-types")}
    for depuis, vers in (("/", "/methode"), ("/", "/cas-types"),
                         ("/methode", "/"), ("/methode", "/cas-types"),
                         ("/cas-types", "/methode"), ("/cas-types", "/")):
        assert f'href="{g.versLaPage(depuis, vers)}"' in pages[depuis], (
            f"{depuis} ne renvoie pas vers {vers}")
    assert "treize carrières types</a> montrent ce\nqu'elle déplace" in pages["/methode"]
    assert '<a href="../">la proposition</a>' in pages["/cas-types"]


def test_la_methode_dit_comment_le_site_est_construit():
    """L'argument de confiance d'un public technique, sur la page Méthode.

    Un dépliant dit le moteur d'une carrière, écrit en JavaScript sans
    bibliothèque, qui tourne dans le navigateur et fait foi (note de décision
    0005) ; ce qu'il rend, conservé au bit près sur les témoins ; le coût, calculé en Python et livré tout fait ; les pages
    figées ; le paquet de données — sans un nombre de tests ni de témoins, qui
    dériveraient : le README les porte, et un test les recalcule.

    Il ne parle plus du jumeau Python : plus aucun test ne lui fait refaire
    les témoins (action 161), et il se retire. Le Python « de référence », dont le JavaScript était le « portage », n'y
    revient pas : c'était vrai jusqu'au 31 octobre 2026.
    """
    corps = rendre("/methode", {})[1]
    section = re.search(r'<details class="section"><summary>.*?<span>Comment ce site est '
                        r'construit, et comment on le vérifie</span></summary>(.*?)</details>',
                        corps, re.S)
    assert section, "le dépliant de construction manque"
    dedans = section.group(1)
    for attendu in (f'href="{g.DEPOT}/tree/main/moteur/js"',
                    f'href="{g.DEPOT}/tree/main/tests"',
                    'href="./#sources" data-vers="sources"'):
        assert attendu in dedans, attendu
    texte = " ".join(re.sub(r"<[^>]+>", " ", dedans).split())
    for attendu in ("écrit en JavaScript, sans aucune bibliothèque",
                    "tourne entièrement dans votre navigateur", "C'est lui qui fait foi.",
                    "est conservé dans le dépôt", "confronté aux sources",
                    "Le coût pour toute la population", "se calcule en Python, une fois",
                    "chaque page est figée en témoin"):
        assert attendu in texte, attendu
    for perime in ("modèle de référence", "portage", "jumeau"):
        assert perime not in texte, (
            f"« {perime} » : le JavaScript fait foi depuis le 31 octobre 2026, et "
            "son jumeau Python se retire")
    assert not re.search(r"\b\d{3,} (?:tests|témoins|carrières)", dedans), (
        "un nombre de tests ou de témoins écrit à la main dériverait"
    )


def test_la_page_risque_chiffre_le_prelevement_depuis_le_modele(contexte, saisies):
    """Ce que la retraite prélève, recalculé ici plutôt que recopié.

    La page tient trois chiffres qui ne viennent d'aucune source extérieure :
    ce qu'un salarié du privé verse chaque mois pour sa retraite à trois
    niveaux de salaire, la part de la pension promise que ses propres
    cotisations ne financent pas, et le solde du système. Ce test les refait
    depuis le modèle et les cherche dans la page : un taux de cotisation qui
    change, un compte du COR mis à jour, et c'est ici que la phrase périmée
    apparaît.
    """
    from retraite_notionnelle import pont
    from retraite_notionnelle.calendrier import MOIS_PAR_AN

    corps = rendre("/risque", {})[1]
    # Les trois lignes du tableau des salaires, au centime : les saisies de la
    # page, que le portage simule. Celle du SMIC n'a pas d'adresse, le
    # formulaire n'offrant pas son profil.
    lus, refus = pont.saisies(
        [{"cle": libelle, "saisie": dict(pages.saisie_risque(niveau, profil))}
         for libelle, niveau, profil in pages.NIVEAUX_RISQUE], [])
    assert not refus
    fiches = [lus[libelle]["fiche"] for libelle, *_ in pages.NIVEAUX_RISQUE]
    for fiche in fiches:
        assert g.euros(fiche["retraite_totale"] / MOIS_PAR_AN) in corps
        assert g.euros(fiche["brut"] / MOIS_PAR_AN) in corps
    # Celle du salaire moyen, simulée par le modèle sur la carrière que le
    # portage bâtit de l'adresse : la requête date la naissance au 1er janvier,
    # le jour de la saisie en champs de la page (``saisieRisque``), que
    # l'adresse présumerait sinon.
    _, niveau, profil = pages.NIVEAUX_RISQUE[1]
    moyen = saisies.simuler({
        "naissance": f"{pages.NAISSANCE_RISQUE}-01-01", "statut": "salarie_prive_non_cadre",
        "debut": str(pages.DEBUT_RISQUE), "liquidation": str(pages.LIQUIDATION_RISQUE),
        "salaire": str(niveau), "unite_revenu": "moyen", "profil": profil,
    })
    fiche_moyen = moyen.remuneration.reference.droit_en_vigueur
    verse = g.euros(fiche_moyen.retraite_totale / MOIS_PAR_AN)
    # Le chiffre de tête est celui du salaire moyen, et il est aussi dans le
    # chapeau de l'affiche : les deux doivent bouger ensemble.
    assert corps.count(verse) >= 3, verse
    # Au SMIC, la part du brut est plus faible qu'au salaire moyen : ce sont
    # les allègements généraux, et la page l'explique.
    parts = [fiche["retraite_totale"] / fiche["brut"] for fiche in fiches]
    assert parts[0] < parts[1] < parts[2]
    assert "allègements généraux compris" in corps

    # L'écart entre la promesse et ce que les cotisations financent.
    constants = moyen.coefficient_euros_constants
    promis = moyen.actuel.pension_annuelle * constants
    finance = moyen.notionnel_retroactif_employeur.pension_annuelle * constants
    assert finance < promis, "l'exemple ne montre plus d'écart à financer"
    assert g.pourcentage(1 - finance / promis, decimales=0) in corps
    assert g.pourcentage(finance / promis, decimales=0) in corps

    # Le solde, lu dans les mêmes comptes que la page Coût.
    solde = contexte.cout().solde
    horizon = solde.annee(solde.derniere_annee)
    assert g.pourcentage(
        -horizon.solde("actuel") / horizon.depense("actuel"), decimales=0) in corps
    assert f'scope="row">{solde.derniere_annee_observee} (observé)</th>' in corps


def test_la_page_risque_cite_le_COR_mot_pour_mot():
    """Les phrases du COR sont citées, pas résumées.

    Elles portent l'essentiel de l'argumentaire, et elles valent parce
    qu'elles viennent de l'institution qui projette : les paraphraser les
    affaiblirait, et les déformer serait pire. Ce test tient les citations à
    la lettre. Elles ont été relevées dans le rapport annuel de juin 2026.
    """
    corps = rendre("/risque", {})[1]
    # Sur la prose remise à plat : le gabarit coupe les lignes où il veut, et
    # une citation ne doit pas dépendre de l'endroit où elle est coupée.
    texte = _prose(corps)
    for citation in (
        "trois des quatre leviers étudiés",
        "présentent un caractère récessif",
        "renforcent les difficultés à financer les dépenses publiques autres "
        "que les retraites, à l'instar de l'école, la santé ou la sécurité",
        "54,6 % en 2025 à 45,3 % en 2070",
        "demeurerait durablement en besoin de financement",
        "qui conduit à abaisser le PIB par habitant",
    ):
        assert citation in texte, citation
    # Les deux blocs de citation sont des citations, et le HTML le dit.
    assert corps.count("<blockquote>") == 2


def test_la_page_risque_range_ses_sections_et_se_relie():
    """Le plan, l'ordre des sections, et les liens qui font le tour du site."""
    corps = rendre("/risque", {})[1]
    plan = re.search(r'<nav class="plan".*?</nav>', corps, re.S).group(0)
    assert re.findall(r'data-vers="([^"]+)"', plan) == [
        "risque-prelevement", "risque-promesse", "risque-salaire",
        "risque-croissance", "risque-pauvres", "risque-jeunes",
        "risque-evince", "risque-deja", "risque-objections",
        "risque-ailleurs", "risque-droit", "risque-sources",
    ]
    for adresse in ("../simuler/", "../cout/", "../"):
        assert f'href="{adresse}"' in corps, adresse
    assert 'href="risque/"' in rendre("/", {})[1]
    # Le dépliant des objections dit dans son titre combien il en range, une
    # par intertitre (action 173, étape 6) : une objection de plus le change.
    objections = re.search(r'<details class="section" id="risque-objections">.*?</details>',
                           corps, re.S).group(0)
    assert objections.count("<h3>") == 8
    assert "huit objections, huit réponses" in objections

    # La bibliographie est dans le dépôt, à l'adresse annoncée.
    from pathlib import Path
    assert f'href="{g.DEPOT}/blob/main/docs/risque_de_defaut.md"' in corps
    assert (Path(__file__).resolve().parents[1] / "docs" / "risque_de_defaut.md").exists()

    # La page reste un réquisitoire honnête : elle cite le travail qui
    # contredit sa propre thèse générationnelle, et elle refuse d'affirmer une
    # éviction que personne n'a démontrée.
    texte = _prose(corps)
    assert "cité contre notre propre thèse" in texte
    assert "il ne démontre pas un mécanisme" in texte
    # Aucune probabilité de défaut n'est inventée.
    assert not re.search(r"probabilité de \d", _prose(corps))


def test_la_page_donnees_se_lit_comme_une_base():
    """Deux tables filtrables et triables : l'inventaire, croisé par famille,
    couverture et fiabilité, et les séries certifiées, par niveau. L'inventaire
    est sur la page « Les régimes de retraite » depuis le 21 novembre 2026."""
    caisses = rendre("/regimes", {})[1]
    corps = rendre("/methode", {})[1]
    inventaire = re.search(r'<table id="inventaire">.*?</table>', caisses, re.S).group(0)
    assert 'id="inventaire-fiabilite"' in caisses and 'data-filtre="fiabilite"' in caisses
    fiabilites = re.findall(r'data-fiabilite="([^"]*)"', inventaire)
    assert len(fiabilites) == inventaire.count("<tr ")
    assert {f for f in fiabilites if f} <= {"certifiee", "haute", "moyenne", "estimee"}
    assert any(fiabilites), "aucune fiche calculée ne porte sa fiabilité"

    series = re.search(r'<table id="series">.*?</table>', corps, re.S)
    assert series, "la table des séries n'est plus filtrable"
    assert 'data-cible="series"' in corps and 'id="series-recherche"' in corps
    assert 'data-filtre="niveau"' in corps
    assert series.group(0).count('<button type="button" class="tri"') == 5
    assert len(re.findall(r'<tr data-niveau="', series.group(0))) == series.group(0).count("<tr ")
    assert 'data-compte-de="series" data-unite="séries">' in corps

    from pathlib import Path

    page_html = page_et_routeur()
    assert 'compte.dataset.unite' in page_html


def test_chaque_route_porte_sa_description():
    """Une méta-description par page, écrite dans le HTML de la page : chaque
    page est son fichier (action 174), et le routeur n'a plus à la poser."""
    from pathlib import Path

    DESCRIPTIONS = pages.DESCRIPTIONS
    assert set(DESCRIPTIONS) == set(TITRES)
    racine = Path(__file__).resolve().parents[1]
    for chemin, description in DESCRIPTIONS.items():
        assert 60 <= len(description) <= 250, f"{chemin} : {len(description)} caractères"
        assert description.endswith("."), chemin
        texte = (racine / g.dossierDe(chemin) / "index.html").read_text(encoding="utf-8")
        assert f'<meta name="description" content="{description}">' in texte, chemin


# -- la revue du 15 septembre 2026 : le thème « gommer la touche IA » ----------


#: Le nombre de phrases portant une incise en tiret cadratin que chaque page
#: peut encore compter, hors tableaux. Les bornes sont celles de la relecture
#: de septembre 2026, où le site en comptait de deux à quatre fois plus : elles
#: n'interdisent pas l'incise, qui est une ponctuation française, elles
#: interdisent d'y revenir comme à un tic.
INCISES_MAXIMUM = {
    "/": 3, "/simuler": 14, "/cas-types": 9, "/cout": 22,
    # Méthode et Sources ont fait une page le 23 septembre 2026 : ses bornes
    # s'additionnent, 9 et 6.
    "/methode": 15, "/partager": 4, "/risque": 4,
    # Écrite le 4 octobre 2026 sans aucune : une règle, sa source, et rien
    # entre deux tirets.
    "/saviez-vous": 0,
    # Celles qui restent sur Avantages sont citées et non rédigées : le
    # message de refus du garde-fou, et une énumération de choix que le dépôt
    # refuse de trancher à la place du lecteur.
    "/avantages": 3,
    # Écrite le 17 novembre 2026 sans aucune (action 193).
    "/regimes": 0,
}


@pytest.mark.parametrize("chemin", list(TITRES))
def test_les_incises_en_tiret_restent_rares(chemin):
    """Le tiret cadratin en incise — « — c'est-à-dire […] — » — est le tic de
    ponctuation le plus reconnaissable d'un texte généré, et le site en
    faisait un usage dense : quatorze phrases sur l'accueil, une quarantaine
    sur Coût. La plupart sont devenues des parenthèses, des deux-points ou des
    phrases séparées ; ce test tient le compte."""
    prose = _prose(rendre(chemin, {})[1])
    phrases = [p for p in re.split(r"(?<=[.!?])\s+", prose) if " — " in p]
    assert len(phrases) <= INCISES_MAXIMUM[chemin], (
        f"{chemin} : {len(phrases)} phrases avec une incise en tiret, "
        f"{INCISES_MAXIMUM[chemin]} au plus — " + " | ".join(p[:80] for p in phrases)
    )


@pytest.mark.parametrize("chemin", list(TITRES))
def test_le_procede_ce_n_est_pas_x_c_est_y_a_disparu(chemin):
    """« Ce n'est pas une économie, c'est une marge » : efficace une fois,
    reconnaissable comme procédé à la dixième. Le site le répétait sur chaque
    page ; il n'en reste aucun, et les contrastes se disent autrement — une
    comparaison, un exemple, une question."""
    prose = _prose(rendre(chemin, {})[1])
    procede = re.compile(r"(?:n'est pas|ne sont pas)[^.;]{0,80}?(?:, c'est|: c'est)|, et non |\bnon pas ")
    trouves = procede.findall(prose)
    assert not trouves, f"{chemin} : {trouves}"


def test_le_programme_casse_ses_triades_et_porte_une_voix():
    """« Il est illisible. Il est inégal. Il n'est pas piloté. » est devenu une
    liste asymétrique, et l'accueil porte une note signée : qui publie ce
    site, pourquoi, et avec quelles réserves.

    La note a changé de place à la refonte en affiche. Elle était le quatrième
    bloc de texte du premier écran ; elle est allée dans le dépliant qui disait
    comment vérifier, parce que c'est le même geste — et parce que le premier
    écran doit tenir son budget de lecture. Ce dépliant, un plan du site que le
    bandeau porte déjà, est parti le 23 septembre 2026 : la note répond
    désormais à « Ces chiffres sont-ils fiables ? », qui est la même question.
    Ce qui reste visible est l'engagement, en une phrase sur le panneau
    crème : tout est chiffré, sur des données publiques et un modèle ouvert."""
    corps = rendre("/", {})[1]
    assert "Il est illisible." not in corps and "Il n'est pas piloté." not in corps
    assert "Illisible, d'abord." in corps and "Et personne ne le pilote." in corps
    note = re.search(r'<div class="note signee">(.*?)</div>', corps, re.S)
    assert note, "la note signée manque"
    assert "Nous avons choisi" in note.group(1)
    assert "Nos réserves sont écrites" in note.group(1)
    assert "Le Parti libéral français, septembre 2026." in note.group(1)
    # Elle est rangée, pas supprimée : sous la question de la fiabilité.
    assert "Pourquoi ce site." not in _hors_depliants(corps)
    fiables = re.search(
        r'<details class="section" id="tout-verifier"><summary>.*?'
        r"Ces chiffres sont-ils fiables\u202f\?.*?</details>", corps, re.S)
    assert fiables and "Pourquoi ce site." in fiables.group(0)
    # Et l'engagement, lui, reste sous les yeux.
    visible = _hors_depliants(corps)
    assert "Vérifiez plutôt que de nous croire" in visible
    assert "sur des données publiques" in visible


#: Réserves au plus sur la page Coût. Il y en a cinq ; à quatorze, la liste
#: disait surtout que personne n'y avait fait le tri.
RESERVES_MAXIMUM = 8


def test_la_rubrique_des_reserves_de_la_page_cout_ne_suit_plus_le_patron():
    """« Ce que cette page ne dit pas » était un titre de gabarit, le même
    d'une page à l'autre ; celui de Coût dit ce qu'il contient, et une phrase
    d'entrée dit pourquoi il est là."""
    for chemin in TITRES:
        corps = rendre(chemin, {})[1]
        assert "<span>Ce que cette page ne dit pas</span>" not in corps, chemin
        assert "ne dit pas</span>" not in corps, chemin
    cout = rendre("/cout", {})[1]
    # Le titre ne compte plus. Il disait « Dix » le 17 septembre et « Quatorze »
    # le 20 : chaque chantier de la page y ajoutait sa ligne, et le compteur
    # était devenu un aveu. Ce qui se règle est dit sous son réglage, ce qui
    # décrit un système dans le dépliant de ce système, et la liste ne garde
    # que ce que le lecteur ne peut ni changer ni lire ailleurs. Le plafond
    # oblige la prochaine réserve à en fusionner une plutôt que de s'ajouter.
    assert "<span>À lire avant de citer ces chiffres</span>" in cout
    assert "réserves à lire avant de citer" not in cout
    assert "Une page de chiffres vaut par ce qu'elle laisse de côté" in cout
    debut = cout.index("Une page de chiffres vaut par ce qu'elle laisse de côté")
    liste = cout[debut:cout.index("</ul>", debut)]
    assert 3 <= liste.count("<li><strong>") <= RESERVES_MAXIMUM, liste.count("<li><strong>")
    # Les réserves déplacées sont lues là où elles se règlent ou se décrivent.
    assert "La recette réagit sur quatre points" in cout[cout.index('id="cout-postes"'):]
    assert "garde les réversions déjà versées" in cout[cout.index('id="cout-postes"'):]
    assert "sans toucher aux écarts entre carrières" in cout[cout.index('id="cout-equilibre"'):]
    # Les pensions en cours ne se règlent plus : la proposition a sa transition,
    # et le site ne montre pas les réformes que ce réglage gouverne encore. Une
    # adresse qui le porte le garde (`test_formulaire`).
    formulaire = rendre("/simuler", {})[1]
    assert '<select id="stock"' not in formulaire
    # La page Coût n'a plus de réglage depuis le 11 octobre 2026 : elle n'en
    # promet plus. La part reprise sur la succession ne jouait que là, et le
    # champ que le simulateur lui gardait ne changeait donc plus rien.
    assert 'id="reprise"' not in formulaire
    en_clair = " ".join(_sans_balises(cout).replace("\u202f", " ").split())
    for promesse in ("Ce qui se règle est dit sous son réglage", "Le réglage « Part de l'avance",
                     "capitalisé » de cette page", "Changer le réglage change ce tableau"):
        assert promesse not in en_clair, promesse
    en_clair = " ".join(_sans_balises(formulaire).split())
    assert "les recalcule sous les réglages" not in en_clair

# -- action 13 : la certification datée série par série -------------------------


def test_la_page_donnees_ne_promet_que_la_plus_ancienne_verification():
    """« Recontrôlé le 16 septembre » était la date du dernier passage, fût-il
    partiel. La page dit désormais le MINIMUM des dates de fiche — la seule
    affirmation que le journal soutient —, et la table date chaque série."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.chargement import journal_certification

    journal = journal_certification(RACINE_DONNEES)
    dates = sorted(trace["verifiee_le"] for trace in journal["series"].values())
    corps = rendre("/methode", {})[1]
    ancienne = pages._date_en_clair(dates[0])
    recente = pages._date_en_clair(dates[-1])
    # La fiche du haut porte les deux dates ; la note qui la suit les redisait
    # (action 173, étape 10).
    assert f"vérifiées entre le {ancienne} et le {recente}" in re.sub(
        r"\s+", " ", corps)
    assert "la plus récente au" not in re.sub(r"\s+", " ", corps)
    assert journal["dernier_passage_le"] not in corps.split("<table")[0], (
        "la date du dernier passage ne doit plus être présentée comme celle de tout"
    )
    table = re.search(r'<table id="series">.*?</table>', corps, re.S).group(0)
    assert '<th class="texte date" scope="col"><button type="button" class="tri" data-colonne="3">Vérifiée le</button></th>' in table
    assert table.count(f">{dates[0]}<") >= 1


# -- les trois pages agrégées montrent la référence, et elle seule ------------
#
# Elles ne calculent aucune carrière saisie — elles croisent des carrières
# types avec des générations. Du 19 septembre au 11 octobre 2026, elles se
# calculaient sous les règles de l'adresse, celles du simulateur, et portaient
# un bloc pour les changer ; le propriétaire les a retirées (action 150). Elles
# montrent la référence, une adresse réglée ne les déplace pas, et un encadré
# le dit à qui y arrive avec d'autres règles.

ENCADRE_REFERENCE = "Ces chiffres sont ceux des réglages par défaut, pas des vôtres."


@pytest.mark.parametrize("chemin", list(PAGES_AGREGEES))
def test_une_page_agregee_n_a_plus_de_reglages(page, chemin):
    corps = page(chemin)
    assert "Les règles du calcul" not in corps
    assert "<form" not in corps
    assert 'name="indexation"' not in corps


@pytest.mark.parametrize("chemin", list(PAGES_AGREGEES))
def test_une_page_agregee_au_defaut_ne_dit_rien_des_reglages(page, chemin):
    """Tant que rien n'est changé, l'encadré ne paraît pas.

    CE QUE CE TEST GARDE AUSSI, c'est qu'aucun RÉGLAGE ne voyage dans un lien
    que le lecteur n'a pas demandé : une adresse partagée ne doit porter que ce
    que son auteur a effectivement changé. Les VUES sont l'autre chose — l'année
    que la cascade de Coût décompose —, et celles-là voyagent par construction,
    puisqu'un sélecteur n'a pas d'autre façon de dire où il mène. La
    distinction est dans ``_VUES_DE_PAGE`` ; ici on vérifie qu'un lien ne porte
    rien D'AUTRE qu'une vue.
    """
    corps = page(chemin)
    assert ENCADRE_REFERENCE not in corps
    assert any(route in ("/cout", "/simuler") for _, route, _ in liens_internes(chemin, corps))
    vues = {cle for cles in pages._VUES_DE_PAGE.values() for cle in cles}
    for requete in re.findall(r'<a href="[^"#]*#([^"]*=[^"]*)"', corps):
        portees = {couple.split("=")[0] for couple in requete.split("&") if "=" in couple}
        assert portees <= vues, (
            f"{chemin} : un lien porte {portees - vues}, qui n'est pas une vue"
        )


@pytest.mark.parametrize("chemin", list(PAGES_AGREGEES))
def test_un_reglage_explicite_au_defaut_rend_la_page_du_defaut(page, chemin):
    """« indexation=masse_salariale » est le défaut : la page ne doit pas bouger."""
    assert page(chemin, indexation="masse_salariale") == page(chemin)


@pytest.mark.parametrize("chemin", list(PAGES_AGREGEES))
def test_une_page_agregee_ignore_la_carriere_de_l_adresse(page, chemin):
    """Une adresse de simulateur collée sur la page Coût n'y décrit que des règles.

    La naissance, le statut et le revenu qu'elle porte n'ont aucun sens dans un
    agrégat : ils sont ignorés, et une faute dans l'un d'eux ne peut pas faire
    échouer la page.
    """
    assert page(chemin, naissance="1962", statut="fonctionnaire_civil",
                salaire="3000", unite_revenu="euros_mois") == page(chemin)


def _messages_d_attente() -> dict[str, str]:
    """Les messages de l'écran d'attente, tels que le routeur les tient
    (``MESSAGES_ATTENTE``, ``moteur/js/routeur.js``) : l'objet lu par node,
    commentaires et concaténations compris, comme le navigateur le lira."""
    import json
    import subprocess

    routeur = (Path(__file__).resolve().parents[1] / "moteur" / "js" / "routeur.js").read_text(
        encoding="utf-8")
    objet = re.search(r"^const MESSAGES_ATTENTE = (\{.*?^\});$", routeur, re.M | re.S)
    assert objet, "le routeur ne tient plus ses messages d'attente dans MESSAGES_ATTENTE"
    lu = subprocess.run(["node", "-"],
                        input=f"process.stdout.write(JSON.stringify({objet.group(1)}));",
                        capture_output=True, text=True, encoding="utf-8")
    assert lu.returncode == 0, lu.stderr
    return json.loads(lu.stdout)


@pytest.mark.parametrize("chemin", list(PAGES_AGREGEES))
def test_l_attente_d_une_page_agregee_annonce_le_chargement_des_chiffres(chemin):
    """Une page qui agrège ne calcule rien chez le lecteur : son écran
    d'attente dit qu'elle charge ses chiffres, faits à l'avance.

    Depuis le 11 octobre 2026 (action 150), Coût, Carrières types et Droits non
    cotisés lisent la table que la fabrique a figée (``agregats.js``) ; leur
    attente annonçait encore les calculs d'avant, « Calcul des 12 cas types sur
    28 générations… » pour Coût. Le « Calcul en cours… » que le routeur affiche
    à défaut d'un message serait aussi faux. Le message est celui que le
    propriétaire a choisi, le 2 novembre 2026.
    """
    messages = _messages_d_attente()
    assert chemin in messages, (
        f"{chemin} : sans message, le routeur annoncerait « Calcul en cours… »")
    assert messages[chemin] == "Chargement des chiffres…", (
        f"{chemin} annonce « {messages[chemin]} »")


@pytest.mark.parametrize("chemin", list(PAGES_AGREGEES))
def test_une_adresse_reglee_rend_la_reference_sous_un_encadre(chemin):
    """Les réglages ne déplacent aucun chiffre : la page est celle du défaut.

    L'encadré dit lesquels l'adresse porte, et renvoie au simulateur, où ils
    valent ; hors de lui et des liens, qui les emportent, la page est celle de
    tout le monde, au caractère près.
    """
    corps = rendre(chemin, {"indexation": "prix", "bascule": "2030"})[1]
    encadre, reste = corps.split("</div>", 1)
    assert ENCADRE_REFERENCE in encadre
    # L'apostrophe est échappée dans la page : on compare sur le texte lu.
    assert "règle d'indexation : Prix" in html.unescape(encadre)
    assert "année de bascule : 2030" in encadre
    requete = re.search(r'<a href="\.\./simuler/#([^"]+)">simulateur</a>', encadre).group(1)
    assert sorted(requete.split("&")) == ["bascule=2030", "indexation=prix"]
    # Les réglages sont derrière le `#`, après la section quand le lien en nomme
    # une, avant les vues quand il en porte : sans eux, on retrouve l'adresse
    # de la page par défaut.
    reste = (reste.replace(f"#{requete}&", "#").replace(f"#{requete}\"", '"')
             .replace(f"&{requete}\"", '"'))
    assert reste == rendre(chemin, {})[1]


@pytest.mark.parametrize("chemin", list(PAGES_AGREGEES))
def test_les_reglages_suivent_le_lecteur_d_une_page_a_l_autre(page, chemin):
    """Une page qui ne les applique pas les garde pour le simulateur."""
    corps = page(chemin, indexation="prix")
    liens = {(route, fragment) for _, route, fragment in liens_internes(chemin, corps)}
    assert ("/simuler", "indexation=prix") in liens
    assert ("/methode", "indexation=prix") in liens
    # Le bandeau de navigation les porte aussi : c'est lui qu'on clique.
    assert ("/cout", "indexation=prix") in {
        (route, fragment) for _, route, fragment in liens_internes(chemin, g.entete(chemin))}


def test_un_reglage_deplace_le_cout_du_modele(contexte, saisies):
    """Le Python garde tous ses réglages, et ce sont les CHIFFRES qui bougent.

    La page Coût ne montre plus que la référence ; le modèle, lui, se calcule
    sous toute règle qu'on lui donne. L'indexation sur les prix, au lieu de la
    croissance de la masse salariale, écrase la valeur réelle des comptes
    notionnels : la masse de pensions que chaque système notionnel servirait
    s'en trouve nettement réduite.
    """
    defaut = contexte.cout()
    prix = contexte.pour(saisies.parametres({"indexation": "prix"})).cout()
    annee = defaut.derniere_annee
    for scenario in ("notionnel_retroactif", "notionnel_liberal"):
        assert prix.annee(annee).rapports[scenario] < defaut.annee(annee).rapports[scenario]
    # Et le contexte d'origine n'a pas bougé : deux jeux de règles cohabitent.
    assert contexte.cout().annee(annee).rapports == defaut.annee(annee).rapports


def test_un_reglage_hors_bornes_ne_fait_pas_tomber_la_page(page):
    """Une adresse mal formée doit afficher une phrase, pas une trace d'exécution."""
    corps = page("/cout", bascule="1800")
    assert "Saisie refusée" in corps
    # Et la page est rendue derrière, celle de la référence, sans encadré :
    # aucun réglage lu, aucun à emporter.
    assert ENCADRE_REFERENCE not in corps
    assert rendre("/cout", {"bascule": "1800"})[1].endswith(rendre("/cout", {})[1])


def test_une_adresse_qui_ne_porte_que_des_reglages_ne_demande_pas_de_calcul(page):
    """Cliquer « Simuler » dans le bandeau ne doit pas calculer une carrière.

    Les liens du site portent les réglages partout, y compris vers le
    simulateur. Sans cette règle, le seul fait d'avoir changé l'indexation
    aurait fait calculer d'office, à chaque passage par le bandeau, la carrière
    d'exemple que personne n'a saisie.
    """
    assert "Saisie refusée" not in page("/simuler", indexation="prix")
    assert not saisie_du_portage({"indexation": "prix"}).demandee
    assert saisie_du_portage({"naissance": "1975"}).demandee


def test_un_contexte_derive_partage_ce_qui_ne_depend_pas_des_regles(contexte, saisies):
    """Dériver ne doit rien recharger : les séries observées sont les mêmes."""
    derive = contexte.pour(saisies.parametres({"bascule": "2030"}))
    assert derive is not contexte
    assert derive.depenses() is contexte.depenses()
    assert derive.comptes() is contexte.comptes()
    assert derive.population() is contexte.population()
    # Un jeu de règles identique ne dérive rien du tout.
    assert contexte.pour(contexte.base) is contexte


def test_les_champs_de_modelisation_sont_ceux_du_simulateur():
    """Les règles ne se changent plus qu'au simulateur, depuis le 11 octobre 2026.

    Les pages agrégées en portaient le même jeu de champs, écrit par la même
    fonction ; elles n'en ont plus aucun.
    """
    champs = pages._champs_modelisation(module("saisie").Saisie())
    assert champs in rendre("/simuler", {})[1]
    for chemin in PAGES_AGREGEES:
        assert champs not in rendre(chemin, {})[1]


def test_le_routeur_ne_prend_pas_une_adresse_reglee_pour_une_simulation():
    """« #/?indexation=prix » est l'accueil réglé, et non une vieille adresse.

    Le routeur renvoie sur le simulateur toute ancienne adresse qui porte
    « #/ » suivi d'une requête : ce sont les liens partagés d'avant que
    l'accueil ne devienne le programme. Depuis que les réglages suivent le
    lecteur, le lien de l'accueil en porte une lui aussi — et cliquer
    « Programme » après avoir changé l'indexation envoyait sur le simulateur.
    """
    from pathlib import Path

    page = page_et_routeur()
    assert "CLES_MODELISATION" in page, (
        "le routeur doit savoir distinguer une règle d'un champ de carrière"
    )
    assert "!CLES_MODELISATION.includes(cle)" in page


def test_la_bascule_net_brut_decrit_la_meme_carriere():
    """Le piège que ce lien existe pour éviter, et c'est le même qu'à l'unité.

    En mode net, le nombre du formulaire est un NET. Le recopier tel quel dans
    l'autre mode le ferait relire comme un brut, et la page reviendrait en
    décrivant une autre carrière — mieux payée d'un quart. Le lien porte donc
    le montant traduit, et l'aller-retour doit retomber sur le nombre de
    départ.
    """
    depart = {"naissance": "1975", "unite_revenu": "euros_mois",
              "salaire": "2500", "montants": "net"}
    # La bascule écrit ses DEUX états ; celui qui s'applique n'est pas un lien.
    # On cherche donc la branche « brut » sous sa forme de lien, et on vérifie
    # au passage que « net » est bien marqué comme l'état courant.
    corps = rendre("/simuler", depart)[1]
    assert '<span class="actif" aria-current="true">net avant impôt</span>' in corps
    lien = re.search(r'<a href="\./#([^"]*)">brut</a>', corps)
    assert lien, "la page ne porte pas de branche « brut »"
    vers_brut = dict(parse_qsl(html.unescape(lien.group(1))))
    assert vers_brut["montants"] == "brut"
    # Un net de 2 500 € vaut un brut d'environ 3 190 € pour un salarié du privé.
    assert 3000 < float(vers_brut["salaire"]) < 3300

    retour = rendre("/simuler", vers_brut)[1]
    assert '<span class="actif" aria-current="true">brut</span>' in retour
    lien = re.search(r'<a href="\./#([^"]*)">net avant impôt</a>', retour)
    assert lien, "la page ne porte pas de branche « net »"
    vers_net = dict(parse_qsl(html.unescape(lien.group(1))))
    assert float(vers_net["salaire"]) == pytest.approx(2500, abs=2)


def test_les_deux_modes_decrivent_la_meme_pension_a_neuf_points_pres():
    """Même carrière, deux modes : le rapport des pensions est celui du barème.

    C'est le seul test qui relie les deux moitiés de la bascule — la saisie,
    qui convertit un net en brut, et l'affichage, qui retire de la pension
    9,1 % et la cotisation maladie de sa part complémentaire. S'il tombe,
    l'une des deux a bougé sans l'autre.
    """
    def pension(parametres):
        corps = rendre("/simuler", parametres)[1]
        entete = corps.split('<div class="scenario">')[1].split('<div class="barre')[0]
        brut = re.search(r'class="chiffre principal">\s*'
                         r'<span class="categorie">retraite</span>\s*'
                         r'<span class="somme">([^<]+)</span>', entete)
        assert brut, entete[:200]
        return float(brut.group(1).replace(" ", "").replace(",", "."))

    commun = {"naissance": "1985-03-01", "sexe": "F",
              "statut": "salarie_prive_non_cadre", "debut": "2007-09-01",
              "liquidation": "2049-03-01", "unite_revenu": "euros_mois"}
    # Le même salaire, dit une fois en brut et une fois en net : la bascule
    # donne la correspondance, et on la reprend ici pour ne pas la deviner.
    en_brut = pension({**commun, "salaire": "3186", "montants": "brut"})
    en_net = pension({**commun, "salaire": "2500", "montants": "net"})
    # Le taux de la personne, que le modèle tire de sa pension du scénario 1 :
    # 9,1 %, et 1 % de sa part complémentaire (action 138, étape 2) ; les
    # montants du portage, que la page applique.
    taux = montants_du_portage({**commun, "salaire": "3186", "montants": "brut"}).taux_pension
    assert 0.0 < taux <= 0.101
    assert en_net == pytest.approx(en_brut * (1 - taux), rel=2e-3)


def test_la_complementaire_paie_sa_cotisation_maladie_sur_la_page():
    """En net, l'étage complémentaire du système 1 paie un point de plus que la
    base, celui de la cotisation maladie : la composition sous le montant le
    montre, et la note du mode dit le taux de la personne, le revenu fiscal
    présumé et le taux des autres systèmes (action 138, étape 2 ; 199). Un
    revenu en multiple du salaire moyen ne dépend pas du mode : la carrière est
    la même des deux côtés."""
    commun = {"naissance": "1985-03-01", "sexe": "F",
              "statut": "salarie_prive_non_cadre", "debut": "2007-09-01",
              "liquidation": "2049-03-01", "unite_revenu": "moyen", "salaire": "1"}

    def etages(corps):
        bloc = re.search(r'<span class="composition">(.*?)</span>', corps, re.S)
        assert bloc, "la composition du système 1 a disparu"
        texte = re.sub(r"<[^>]+>", "", html.unescape(bloc.group(1)))
        return {libelle.strip(): float(re.sub(r"\D", "", montant))
                for montant, libelle in re.findall(r"([\d\s]+)\s*€\s*de ([^+]+)", texte)}

    en_brut = etages(rendre("/simuler", {**commun, "montants": "brut"})[1])
    corps = rendre("/simuler", {**commun, "montants": "net"})[1]
    en_net = etages(corps)
    montants = montants_du_portage({**commun, "montants": "net"})
    taux, base_seule = montants.taux_pension, montants.taux_sans_maladie
    assert montants.taux_maladie == pytest.approx(0.01)
    base, complementaire = "retraite de base", "retraite complémentaire"
    assert en_net[base] == pytest.approx(en_brut[base] * (1 - base_seule), abs=2.5)
    assert en_net[complementaire] == pytest.approx(
        en_brut[complementaire] * (1 - base_seule - 0.01), abs=2.5)
    note = re.search(r"La pension est nette de ([\d,]+)", html.unescape(corps))
    assert note, "la note du mode a disparu"
    assert note.group(1) == f"{taux * 100:.1f}".replace(".", ",")
    assert "1 % de cotisation maladie" in corps
    assert "présumé fait de vos seules pensions" in corps
    assert "Chaque autre système a le sien" in corps
    # Le taux se lit d'un coup d'œil ; ce qui le fixe s'ouvre sous un point
    # d'interrogation : le net est le défaut depuis le 5 novembre 2026, et sa
    # note entière dépassait le budget de mots des résultats.
    detail = re.search(r'La pension est nette de [^<]*<span class="mot">.*?'
                       r'<span class="bulle"[^>]*popover>(.*?)</span></span>', corps, re.S)
    assert detail, "le détail du net n'est plus sous un point d'interrogation"
    for morceau in ("1 % de cotisation maladie", "présumé fait de vos seules pensions",
                    "Chaque autre système a le sien"):
        assert morceau in detail.group(1), morceau


def test_le_mode_des_montants_voyage_dans_l_adresse():
    """Une adresse partagée décrit la carrière qu'on a calculée, mode compris.

    Le mode gouverne l'interprétation du nombre « salaire » : une adresse qui
    l'omettrait retomberait sur le défaut et décrirait une autre carrière.
    C'est pourquoi `requete` l'écrit toujours, comme l'unité.
    """
    saisie = saisie_du_portage({"naissance": "1975", "montants": "net"})
    assert "montants=net" in saisie.requete()
    assert "montants=net" in saisie_du_portage({"naissance": "1975"}).requete()
    # Et le formulaire le renvoie quand on le soumet, par un champ caché.
    corps = rendre("/simuler", {"naissance": "1975", "montants": "net"})[1]
    assert '<input type="hidden" name="montants" value="net">' in corps


def test_le_taux_de_remplacement_parle_la_langue_du_mode():
    """Le défaut que la question « obtient-on les mêmes chiffres ? » a révélé.

    Le modèle calcule le taux de remplacement BRUT sur BRUT. Affiché tel quel à
    côté de montants nets, il serait le seul chiffre de la page à parler
    l'autre langue — et il mentirait dans un sens précis : une pension est
    moins prélevée qu'un salaire, 9,1 % contre une vingtaine de points, si bien
    que le taux NET dépasse le taux brut de plusieurs points. C'est un fait
    connu du système français, et rarement montré.
    """
    commun = {"naissance": "1985-03-01", "sexe": "F",
              "statut": "salarie_prive_non_cadre", "debut": "2007-09-01",
              "liquidation": "2049-03-01", "unite_revenu": "euros_mois"}

    def taux(parametres):
        corps = rendre("/simuler", parametres)[1]
        lus = []
        for bloc in corps.split('<div class="scenario">')[1:]:
            glose = bloc.split('class="glose"')[1].split("</div>")[0]
            plat = " ".join(re.sub(r"<[^>]+>", "", html.unescape(glose)).split())
            trouve = re.search(r"(\d+,\d+) % · écart", plat)
            assert trouve, plat[:120]
            lus.append(float(trouve.group(1).replace(",", ".")))
        return lus

    en_brut = taux({**commun, "salaire": "3186", "montants": "brut"})
    en_net = taux({**commun, "salaire": "2500", "montants": "net"})
    assert len(en_brut) == 4
    for rang, (brut, net) in enumerate(zip(en_brut, en_net)):
        assert net > brut, "le taux net doit dépasser le taux brut"
        # Le rapport des deux prélèvements : 0,909 de pension contre environ
        # 0,79 de salaire. Une fourchette large suffit — elle n'est pas là pour
        # valider un dixième de point, mais pour attraper un taux resté brut.
        # La proposition, quatrième ligne, se rapporte à SA fiche de paie, qui
        # prélève moins sur le même brut : son rapport est plus bas.
        # Le système 2 sert ici une pension que la CSG épargne : 1 contre 0,79.
        bornes = {1: (1.20, 1.30), 3: (1.03, 1.14)}.get(rang, (1.10, 1.20))
        assert bornes[0] < net / brut < bornes[1], f"{net} / {brut}"


def test_la_bascule_ecrit_ses_deux_etats_et_dit_lequel_s_applique():
    """Ce qui sépare une bascule d'un lien, et pourquoi elle l'a remplacé.

    Un lien seul — « Voir les montants en brut » — demande au lecteur de
    déduire l'état courant de la phrase qui propose d'en changer, ce que
    personne ne fait, et il ne se voit pas parce qu'il ressemble au texte. Les
    deux états côte à côte disent à la fois où l'on est et où l'on peut aller.

    Trois propriétés, et chacune a coûté un aller-retour : les deux libellés
    sont là, un seul est un lien, et l'état courant porte `aria-current` — sans
    quoi une synthèse vocale lirait deux mots sans savoir lequel s'applique.
    """
    libelles = {"net": "net avant impôt", "brut": "brut"}
    for code, autre_code in (("net", "brut"), ("brut", "net")):
        mode, autre = libelles[code], libelles[autre_code]
        corps = rendre("/simuler",
                       {"naissance": "1975", "montants": code})[1]
        bascules = re.findall(
            r'<div class="bascule" role="group" aria-label="Montants">.*?</div>',
            corps, re.S)
        assert bascules, "la page ne porte aucune bascule de montants"
        for bloc in bascules:
            assert f'<span class="actif" aria-current="true">{mode}</span>' in bloc
            assert f">{autre}</a>" in bloc
            # Un seul lien : l'état courant n'a pas d'adresse, c'est celle où
            # l'on est déjà.
            assert bloc.count("<a href=") == 1
            assert 'role="group"' in bloc and 'aria-label="Montants"' in bloc
            # Le net d'abord, comme le défaut.
            assert bloc.index(libelles["net"]) < bloc.index(">brut<")


def test_l_aide_du_champ_ne_promet_pas_une_conversion_qui_n_aura_pas_lieu():
    """Deux phrases contradictoires à deux lignes d'écart, et rien pour trancher.

    Sous un statut dont le dépôt n'a pas les prélèvements hors retraite — la
    MSA, l'élu, l'ultramarin, qui n'a pas d'emploi —, le nombre saisi est lu
    TEL QUEL. Un avertissement le disait ; l'aide du champ, juste au-dessus,
    continuait de promettre que « le modèle remonte au brut par les
    prélèvements de votre statut ». Le lecteur voyait donc deux phrases se
    contredire sans savoir laquelle le concernait.
    """
    base = {"naissance": "1985-03-01", "sexe": "F", "debut": "2007-09-01",
            "liquidation": "2049-03-01", "unite_revenu": "euros_mois",
            "salaire": "1800", "montants": "net"}
    promesse = "remonte au brut par les prélèvements de votre statut"
    # Là où la conversion a lieu, l'aide la décrit.
    corps = rendre("/simuler",
                   {**base, "statut": "salarie_prive_non_cadre"})[1]
    assert promesse in corps
    assert "il ne peut pas remonter au brut" not in corps
    # Là où elle n'a pas lieu, l'aide le dit, et l'avertissement la double.
    for statut in ("salarie_agricole", "elu_local", "salarie_mayotte",
                   "sans_activite"):
        corps = rendre("/simuler", {**base, "statut": statut})[1]
        assert promesse not in corps, f"{statut} : l'aide promet une conversion"
        assert "il ne peut pas remonter au brut" in corps, statut
        assert "lu <strong>tel quel</strong>" in corps, statut


def test_la_cle_de_lecture_ne_dement_jamais_les_chiffres_qu_elle_explique():
    """Une clé de lecture fausse est pire qu'absente : elle enseigne l'erreur.

    Elle a dit « Montants BRUTS et au centime, comme la caisse les verse :
    avant CSG, CRDS et impôt » au-dessus de quatre montants nets, et « un brut
    sur un brut, donc plus bas qu'un taux calculé sur des nets » au-dessus d'un
    taux de remplacement calculé, précisément, sur des nets — en disant donc au
    lecteur de corriger mentalement dans le mauvais sens le seul chiffre de la
    page qu'il ne peut pas vérifier.
    """
    saisie = {"naissance": "1985-03-01", "sexe": "F",
              "statut": "salarie_prive_non_cadre", "debut": "2007-09-01",
              "liquidation": "2049-03-01", "unite_revenu": "euros_mois",
              "salaire": "2500"}
    attendu = {
        "net": ("Montants <strong>nets</strong> avant impôt", "un net sur un net"),
        "brut": ("Montants <strong>bruts</strong>", "un brut sur un brut"),
    }
    for mode, (montants, rapport) in attendu.items():
        corps = rendre("/simuler", {**saisie, "montants": mode})[1]
        assert montants in corps, f"{mode} : la clé de lecture ne dit pas l'unité"
        assert rapport in corps, f"{mode} : le taux de remplacement est mal décrit"
        # Et surtout : elle ne dit pas l'autre.
        autre_montants, autre_rapport = attendu["brut" if mode == "net" else "net"]
        assert autre_montants not in corps, f"{mode} : la clé annonce l'autre unité"
        assert autre_rapport not in corps, f"{mode} : le taux annonce l'autre unité"
    # Le glossaire, lui, sert les deux modes ET les pages qui n'ont pas de
    # bascule : il ne peut donc nommer ni l'un ni l'autre.
    assert "Ici, un brut sur un brut" not in g.GLOSSAIRE["taux de remplacement"]


def test_aucune_adresse_du_site_ne_porte_deux_croisillons():
    """Le bogue qui a cassé la bascule, et que rien ne voyait venir.

    Le fragment porte le lecteur : `simuler/#naissance=...`. Ajouter une ancre
    de section au bout — `#resultats`, pour revenir sur les chiffres — ne
    fabrique donc pas une ancre, mais allonge la DERNIÈRE VALEUR de la requête.
    La
    bascule des résultats écrivait `montants=brut#resultats`, qui n'est pas un
    mode connu : le modèle retombait sur son défaut, la page revenait en net,
    et le salaire déjà converti en brut y était relu comme un net — une
    carrière mieux payée d'un quart, sans un mot.

    Le test vaut pour tout le site, et pas pour la seule bascule : c'est un
    piège de la forme des adresses, que n'importe quel lien peut retrouver.
    Pour aller à une section, le site a `data-vers`, que le routeur traite
    sans toucher à l'adresse.
    """
    routes = [("/simuler", {"naissance": "1975", "montants": "net"}),
              ("/simuler", {"naissance": "1975", "montants": "brut"}),
              ("/", {}), ("/cout", {}), ("/methode", {}), ("/programme", {})]
    for route, parametres in routes:
        corps = rendre(route, parametres)[1]
        for adresse in re.findall(r'href="([^"]*)"', corps):
            fragment = html.unescape(adresse)
            assert fragment.count("#") <= 1, (
                f"{route} : l'adresse {fragment!r} porte deux croisillons ; "
                "le fragment est déjà celui du lecteur, un second `#` entre "
                "dans la requête")


def test_les_deux_branches_d_une_bascule_ne_se_separent_jamais():
    """Sur un téléphone, c'est la légende qui passe à la ligne, pas le contrôle.

    La première version mettait la légende et les deux branches à plat dans un
    conteneur qui se replie : à 390 px, « UNITÉ » gardait « € par mois » et
    renvoyait « × salaire moyen » à la ligne suivante. Deux touches décalées
    d'une ligne ne se lisent plus comme un choix entre deux états — elles se
    lisent comme deux boutons. Les branches vivent donc dans une enveloppe
    commune, que la feuille de style déclare insécable.
    """
    corps = rendre("/simuler", {"naissance": "1975"})[1]
    bascules = re.findall(
        r'<div class="bascule" role="group" aria-label="[^"]+">(.*?)</div>',
        corps, re.S)
    assert bascules, "la page ne porte aucune bascule"
    for dedans in bascules:
        # L'enveloppe est le DERNIER enfant de la bascule : ce qu'elle
        # contient court jusqu'à son `</span>` final.
        choix = re.search(r'<span class="choix">(.*)</span>\s*$', dedans, re.S)
        assert choix, f"les branches ne sont pas enveloppées : {dedans}"
        # Les deux états sont DANS l'enveloppe, et la légende en dehors.
        assert choix.group(1).count("<a href=") == 1
        assert 'class="actif"' in choix.group(1)
        assert 'class="legende"' not in choix.group(1)
    assert ".bascule > .choix" in FEUILLE_DE_STYLE
    assert "flex-wrap: nowrap" in FEUILLE_DE_STYLE


def test_la_bascule_des_resultats_precede_les_montants():
    """Un réglage qu'on découvre après avoir lu les chiffres arrive trop tard.

    Elle était sous les quatre systèmes, entre eux et la fiabilité : on lisait
    quatre nombres, puis on apprenait qu'on aurait pu les lire autrement. Elle
    ouvre maintenant la carte.
    """
    corps = rendre("/simuler", SIMULATION_TEMOIN)[1]
    carte = corps.split('<h2 id="resultats"')[1]
    assert carte.index('class="bascule"') < carte.index('<div class="scenario">')


def test_le_script_de_la_page_s_analyse():
    """Une déclaration en double dans le script de la page l'a rendue blanche le
    19 septembre 2026 sans qu'aucun test ne le dise. ``node --check`` le lit
    comme le navigateur le lira, et refuse ce qui ne s'analyse pas : le
    routeur, sorti d'``index.html`` dans son module (action 174), qui ne garde
    plus de script en ligne."""
    import subprocess
    from pathlib import Path
    racine = Path(__file__).resolve().parents[1]
    assert '<script type="module">' not in (racine / "index.html").read_text(encoding="utf-8")
    resultat = subprocess.run(["node", "--check", str(racine / "moteur" / "js" / "routeur.js")],
                              capture_output=True, text=True, encoding="utf-8")
    assert resultat.returncode == 0, resultat.stderr


def test_le_reglage_des_frais_du_pilier_voyage_avec_les_autres(saisies):
    """« frais=detail » se lit, s'applique aux paramètres — ceux que le pont
    rapporte au modèle — et se réécrit dans l'adresse ; le défaut ne s'écrit
    pas."""
    assert "frais" in module("saisie").CLES_MODELISATION
    defaut = saisie_du_portage({})
    assert defaut.frais == "paliers" and defaut.requete_modelisation() == ""
    saisie = module("saisie").Saisie.modelisation({"frais": "detail", "naissance": "1980-01"})
    assert saisie.frais == "detail" and not saisie.demandee
    parametres = saisies.parametres({"frais": "detail"})
    assert parametres.frais_arrerages_capitalisation == 0.0220
    assert parametres.frais_gestion_paliers == ()
    assert saisie.requete_modelisation() == "frais=detail"
    # Une valeur inconnue retombe sur le défaut, sans erreur.
    assert saisie_du_portage({"frais": "gratuit"}).frais == "paliers"


def test_la_colonne_aspa_de_l_accueil_sert_le_bareme_de_l_aspa():
    """« Aujourd'hui (ASPA) » : ce que l'ASPA sert vraiment, sur ses deux barèmes
    lus — personne seule, couple d'allocataires —, et non les montants de la
    garantie appliqués au foyer, que la colonne recopiait jusqu'au
    23 septembre 2026. Le couple à 300 € et 300 € reçoit aujourd'hui 1 020 € et
    en recevrait 1 000 ; la personne seule à 300 €, 744 € contre 750."""
    from retraite_notionnelle.contexte import Contexte

    from retraite_notionnelle.donnees.minimum_vieillesse import MinimumVieillesse

    contexte = Contexte()
    annee = contexte.base.annee_euros_garantie_vieillesse
    simulateur = contexte.simulateur()
    minimum = MinimumVieillesse(simulateur.parametres.racine_donnees, simulateur.macro)
    seul = minimum.plafond(annee)[0] / 12
    couple = minimum.plafond_couple(annee)[0] / 12
    # Au centime : le couple porte l'annuel du texte, 19 442,21 €, dont le
    # mensuel publié, 1 620,18 €, est l'arrondi.
    assert seul == pytest.approx(1043.59, abs=0.005)
    assert couple == pytest.approx(1620.18, abs=0.005)
    rendu = pages.tableau_garantie(site().contexte)
    for foyer in pages.FOYERS_GARANTIE:
        plafond = seul if len(foyer) == 1 else couple
        assert g.euros(max(0.0, plafond - sum(foyer))) in rendu, foyer
    assert g.euros(1020.18) in rendu and g.euros(743.59) in rendu


def test_la_forme_longue_donne_au_minimum_vieillesse_sa_seule_part(page):
    """« Le minimum vieillesse faisait … de la dépense » la première année de la
    décomposition : sa part à lui, et non celle de tout ce que le modèle
    reconstitue, où entre aussi la pension minimum d'avant 1983, la ligne du
    minimum contributif, depuis que les années d'avant 1946 se lisent sur la
    retenue (action 138, étape 6)."""
    import json

    texte = html.unescape(re.sub(r"<[^>]+>", " ", page("/avantages")))
    trouve = re.search(r"Le minimum vieillesse faisait\s+(\d+)\s*%\s+de la dépense en\s+(\d{4})",
                       texte)
    assert trouve, "la phrase de la forme longue a disparu"
    paquet = json.loads((Path(__file__).resolve().parents[1] / "moteur" / "donnees.json")
                        .read_text(encoding="utf-8"))
    premiere = paquet["agregats"]["avantages"]["annees"][0]
    assert int(trouve.group(2)) == premiere["annee"]
    assert int(trouve.group(1)) == round(
        100 * premiere["modele"]["minimum_vieillesse"] / premiere["observee"])


#: Les petits nombres que la page écrit en lettres.
EN_LETTRES = {"un": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6,
              "sept": 7, "huit": 8, "neuf": 9}


def test_droits_non_cotises_comptent_ce_que_leurs_phrases_disent(page, contexte):
    """Deux nombres de la page s'écrivaient à la main, et avaient vieilli. La
    réversion, que « 756 périodes du catalogue » annonçaient, l'est par 945,
    que la page comptait sans écrire son compte ; depuis que le paquet porte les
    blocs d'un régime et non plus ses périodes, elle compte des régimes (« 78
    régimes sur 80 », décision du propriétaire du 23 novembre 2026). Depuis le 25
    décembre 2026, elle ne compte que les régimes en cours, comme le reste du
    site : « 86 régimes sur 89 » y mêlait les disparus. La courbe des dispositifs « ne
    redescend que trois fois », quand elle baisse deux fois : trois dispositifs
    se sont éteints, l'un l'année où un autre naissait (action 173, étape 9)."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.caisses_du_site import bulles

    texte = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page("/avantages"))))
    en_cours = {bulle["regime"] for bulle in bulles(RACINE_DONNEES).values()
                if not bulle.get("role")}
    catalogue = [regime for regime in contexte.simulateur().catalogue
                 if regime.code in en_cours]
    regimes = sum(
        1 for regime in catalogue
        if any("reversion" in (ligne.get("avantages_non_contributifs") or ())
               for ligne in regime.liquidation))
    assert (f"La réversion est de ceux-là : {regimes} des {len(catalogue)} régimes en cours "
            "que le simulateur calcule l'annoncent") in texte

    eteints = [avantage for avantage in contexte.inventaire_avantages().avantages
               if avantage.famille != "ecarts_structurels" and avantage.fin is not None]
    trouve = re.search(r"Presque aucun n'a jamais été supprimé : (\w+)", texte)
    assert trouve, "la frise ne dit plus combien de dispositifs se sont éteints"
    compte = trouve.group(1)
    assert (int(compte) if compte.isdigit() else EN_LETTRES.get(compte)) == len(eteints)
    assert "redescend" not in texte


def test_droits_non_cotises_disent_ce_que_le_moteur_sert(page, contexte):
    """La page disait la réversion « déclarée, non servie » et sa majoration
    « absente », quand le moteur les sert au conjoint déclaré ; et elle taisait
    quatre dispositifs que le moteur sert sans qu'aucun retrait les mesure
    encore (lecture du 21 novembre 2026)."""
    texte = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page("/avantages"))))
    for libelle in ("Pension de réversion", "Majoration de la pension de réversion",
                    "Majoration forfaitaire de réversion pour enfant à charge"):
        assert re.search(re.escape(libelle) + r" [^|]{0,120}? en vigueur calculé en partie",
                         texte), f"{libelle} : la page ne dit pas qu'il est calculé en partie"
    assert re.search(r"Coefficient de solidarité de l'Agirc-Arrco .{0,160}? déclaré, pas encore calculé",
                     texte)
    non_mesures = [a for a in contexte.inventaire_avantages().avantages
                   if a.etat_modele == "integre" and a.mesurable_par == "aucune"]
    # Le cinquième, le talon des navigants, intégré le 4 décembre 2026 ; le
    # sixième, le minimum des chemins de fer secondaires, le 5 décembre 2026 ; les trois derniers,
    # le départ anticipé des parents de l'électricité et du gaz, de la SNCF et de la RATP, le 27
    # décembre 2026.
    assert len(non_mesures) == 9
    assert "ne sont pas encore mesurés" in texte
    for avantage in non_mesures:
        assert avantage.libelle in texte


def test_droits_non_cotises_disent_ce_que_la_complementaire_preleve(page):
    """Ce que la page dit de l'Agirc-Arrco, de l'accord du 17 novembre 2017.
    Son tableau oubliait sur la tranche 2 la contribution d'équilibre technique
    (24,29 % versés, dont 30,0 % sans droits), que paie dès le premier euro
    quiconque dépasse le plafond ; et sa phrase datait de 1992 et de 1995, les
    années des 125 %, un taux d'appel qui prélève sans contrepartie depuis
    qu'il passe 100 % (lecture du 26 décembre 2026)."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.regimes import charger_taux_appel

    texte = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page("/avantages"))))
    for rangee in ("Tranche 1, salaire sous le plafond 6,20 % 10,02 % 38,1 %",
                   "Tranche 1, salaire au-dessus 6,20 % 10,37 % 40,2 %",
                   "Tranche 2 17,00 % 24,64 % 31,0 %"):
        assert rangee in texte, rangee

    arrco, agirc = (
        min(annee for annee, taux in charger_taux_appel(RACINE_DONNEES)[regime].items()
            if taux > 1.0) for regime in ("arrco", "agirc"))
    assert (f"En passant 100 %, en {arrco} à l'Arrco et en {agirc} à l'Agirc, "
            "il est devenu un prélèvement sans contrepartie.") in texte


def _depliant(corps: str, titre: str) -> str:
    """La prose du dépliant dont le titre commence par ``titre``."""
    debut = corps.index(f"<span>{titre}")
    return _prose(corps[debut:corps.index("</details>", debut)])


def test_la_methode_dit_ce_que_le_modele_compte(page):
    """Trois phrases de Méthode et sources ne disaient plus ce que fait le
    modèle (action 173, étape 10). Le dépliant des sources recensait « trente
    institutions », et en nommait trente, quand le manifeste en cite 42, que la
    fiche du haut compte.
    Celui du pilier finissait sur une garantie vieillesse qui « ne regarde pas
    cette rente », quand il venait de dire, comme le modèle, qu'elle la reprend
    euro pour euro (`garantie_compte_la_rente_volontaire`). Et la proposition
    était « le système 3, à deux différences près », le taux et la garantie :
    le pilier capitalisé, que seule elle construit, en est une troisième."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.chargement import compter_institutions

    corps = page("/methode")
    sources = _depliant(corps, "D&#x27;où viennent les chiffres, et comment on arbitre")
    assert re.findall(r"(\w+) institutions (?:sont recensées|citées)", sources) == [
        str(compter_institutions(RACINE_DONNEES))]

    pilier = _depliant(corps, "Le pilier capitalisé")
    assert "la garantie les reprend euro pour euro" in pilier
    assert "ne regarde pas cette rente" not in pilier

    suppressions = _depliant(corps, "Ce que les comptes notionnels suppriment")
    assert "pilier capitalisé" in suppressions
    assert "deux différences" not in suppressions


# -- action 47 : la phrase du programme ----------------------------------------


#: Le texte que l'Assemblée nationale a adopté le 11 juin 2026, et que la page
#: cite : la proposition de loi visant à renforcer la solidarité envers les
#: retraités pauvres, T.A. n° 308.
TEXTE_ADOPTE_ASPA = "https://www.assemblee-nationale.fr/dyn/17/textes/l17t0308_texte-adopte-seance"


def test_le_programme_dit_pourquoi_il_reprend_la_ou_l_assemblee_renonce():
    """Le 11 juin 2026, l'Assemblée nationale a voté sans une voix contre
    (165 pour, 3 abstentions) la fin de la récupération de l'ASPA sur
    succession, remplacée par une baisse forfaitaire de l'allocation pour qui
    est propriétaire de son logement ou logé gratuitement, contre le
    non-recours ; le texte est au Sénat. La garantie est reprise dès le premier
    euro : le dépliant du plancher le dit, cite le texte voté, et dit en une
    phrase pourquoi le programme reprend là où l'Assemblée renonce. Il n'y
    chiffre aucune couverture : reprendre sur le patrimoine des défunts plutôt
    que sur celui des ménages est un choix réservé au propriétaire."""
    corps = rendre("/", {})[1]
    debut = corps.index('<details class="section" id="le-plancher">')
    plancher = corps[debut:corps.index('<details class="section"', debut + 1)]
    texte = _prose(plancher)
    vote = texte.find("Le 11 juin 2026, l'Assemblée nationale a voté, sans une voix contre,")
    assert vote > texte.index("reprise sur la succession dès le premier euro"), (
        "le vote de l'Assemblée manque, ou précède la règle de la reprise")
    femmes = texte.index("Le minimum vieillesse est d'abord une affaire de femmes")
    assert vote < femmes
    paragraphe = texte[vote:femmes]
    assert "la fin de la récupération de l'ASPA sur succession" in paragraphe
    assert "propriétaire de son logement ou logé gratuitement" in paragraphe
    assert ("la collectivité doit à chacun un minimum de son vivant, et rien à ses "
            "héritiers.") in paragraphe
    assert f'href="{TEXTE_ADOPTE_ASPA}"' in plancher
    assert "%" not in paragraphe and "patrimoine" not in paragraphe


# -- la garantie dégressive, que les pages disent (action 186, chantier 3) ----


def _sans_balises(texte: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", texte)).split())


def test_la_colonne_garantie_de_l_accueil_suit_le_bareme_degressif():
    """« Avec la garantie », au tableau de l'accueil : décision 100 du
    programme, la pension retirée en entier jusqu'à la moitié du plancher, de
    moitié au-delà. À 900 € et 900 €, chacun reçoit 400 − 0,5 × (900 − 400) =
    150 €, soit 300 € à deux, et non plus rien ; les quatre autres foyers,
    sous le pivot ou au-delà de la sortie, ne bougent pas."""
    rendu = html.unescape(pages.tableau_garantie(site().contexte))
    rangees = [_sans_balises("<tr" + rangee) for rangee in rendu.split("<tr")[1:]]
    attendus = {
        f"{g.euros(300)} et {g.euros(300)}": 1000,
        f"{g.euros(300)} et {g.euros(1500)}": 500,
        f"{g.euros(900)} et {g.euros(900)}": 300,
        f"{g.euros(300)} et {g.euros(5000)}": 500,
        f"Personne seule, {g.euros(300)}": 750,
    }
    for libelle, garantie in attendus.items():
        rangee = next(r for r in rangees if r.startswith(_sans_balises(libelle)))
        assert rangee.endswith(_sans_balises(g.euros(garantie))), rangee


def test_le_simulateur_dit_la_garantie_degressive(page, saisies):
    """Le détail de la garantie au simulateur suit le moteur : le tableau d'un
    foyer (900 € et 900 € : 150 € + 150 €), la règle écrite sous sa forme
    dégressive, et une lecture qui ne dit pas « sous le plancher » d'une
    pension qui le dépasse."""
    texte = _sans_balises(page("/simuler", naissance=1958, liquidation=65, salaire=1300,
                               unite_revenu="euros_mois"))
    assert _sans_balises(f"{g.euros(150)} + {g.euros(150)}") in texte
    assert "max(0, c" not in texte
    assert "allocation différentielle" not in texte
    assert "dégressive" in texte
    # Une carrière au salaire moyen des deux tiers, partie à 65 ans : sa
    # pension dépasse le plancher sans atteindre la sortie, et la garantie lui
    # sert encore quelque chose.
    requete = dict(naissance=1958, liquidation=65, salaire=2100, unite_revenu="euros_mois")
    garantie = saisies.simuler({k: str(v) for k, v in requete.items()}
                               ).notionnel_liberal.garantie_vieillesse
    assert garantie.plancher_annuel < garantie.ressources < 1.5 * garantie.plancher_annuel
    assert garantie.complement > 0
    texte = _sans_balises(page("/simuler", **requete))
    assert "reste sous le plancher" not in texte
    assert "où la garantie s'éteint" in texte and "l'impôt en finance" in texte


def test_la_page_cout_dit_la_garantie_degressive(page):
    """Le dépliant « Ce que coûte la garantie vieillesse » ne la dit plus
    différentielle, et ses tableaux comptent les ayants droit du barème que le
    modèle applique : ceux de sa trajectoire, à l'année de l'enquête."""
    texte = _sans_balises(page("/cout"))
    assert "La garantie du système 4 est dégressive" in texte
    assert "La garantie du système 4 est différentielle" not in texte
    assert "Sous le plancher" not in texte and "Ayants droit" in texte


# -- une même chose dite à deux endroits (action 189, 31 décembre 2026) -------
#
# Chaque page avait ses tests, qui la confrontent au modèle ; aucun ne
# confrontait deux pages, ni une phrase au tableau qu'elle commente.


def _rangee(corps: str, entete: str) -> list[str]:
    """Les cellules d'une ligne de tableau, telles qu'on les lit."""
    trouvee = re.search(rf'scope="row">{re.escape(entete)}</th>(.*?)</tr>', corps, re.S)
    assert trouvee, entete
    return [_sans_balises(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", trouvee.group(1), re.S)]


def test_le_smic_et_le_salaire_moyen_sont_les_memes_au_simulateur_et_a_la_page_risque():
    """« Au SMIC » : 2 052 € bruts par mois, disait la page « Pourquoi
    changer », quand le salaire minimum de 2026 en vaut 1 851 — 12,02 € de
    l'heure cinq mois, 12,31 six mois (décret du 1er juin) et 12,51 en
    décembre, 1 820 heures par an. Elle prenait 0,55 fois le salaire moyen,
    que le cas type au SMIC a quitté (action 147, étape 16), et le poussait
    encore du profil d'âge, comme son « salaire moyen », de 5 % au-dessus de
    celui que le simulateur donne pour repère."""
    corps = rendre("/risque", {})[1]
    smic = (5 * 12.02 + 6 * 12.31 + 12.51) / 12 * 1820 / 12
    au_smic, au_moyen, au_double = (_rangee(corps, n) for n in (
        "Au SMIC", "Au salaire moyen", "À deux fois le salaire moyen"))
    assert au_smic[0] == _sans_balises(g.euros(smic)) == "1 851 €"
    # Le double du salaire moyen est le double du salaire moyen, à l'euro.
    bruts = [int(re.sub(r"\D", "", ligne[0])) for ligne in (au_moyen, au_double)]
    assert abs(bruts[1] - 2 * bruts[0]) <= 1, bruts
    # Et les deux repères du formulaire, en net, sont le net des deux lignes.
    reperes = re.search(r"Repères : SMIC ([\d ]+ €), salaire moyen ([\d ]+ €)",
                        _sans_balises(rendre("/simuler", {})[1]))
    assert reperes and list(reperes.groups()) == [au_smic[-1], au_moyen[-1]]


@pytest.mark.parametrize("proposition, actuel, phrase", [
    (0.1, -1.1, "son compte dégage en moyenne un excédent de 0,1 point de PIB par an, quand "
                "le système actuel accuse un déficit de 1,1 point"),
    (-0.9, -1.1, "son compte garde en moyenne un déficit de 0,9 point de PIB par an, moins que "
                 "le système actuel, qui en accuse un de 1,1 point"),
    (-1.1, -1.1, "son compte garde en moyenne un déficit de 1,1 point de PIB par an, autant que "
                 "le système actuel, qui en accuse un de 1,1 point"),
    (-2.3, -1.1, "son compte garde en moyenne un déficit de 2,3 points de PIB par an, plus que "
                 "le système actuel, qui en accuse un de 1,1 point"),
])
def test_le_solde_de_la_proposition_se_dit_selon_son_signe(proposition, actuel, phrase):
    assert _sans_balises(pages.solde_moyen_compare(proposition, actuel)) == phrase


def test_l_accueil_dit_du_solde_ce_que_ses_points_de_blocage_en_disent():
    """« Son déficit moyen reste inférieur à celui du système actuel », disait
    la réponse, au-dessus d'un tableau qui donnait un excédent de 0,1 point :
    les deux lisent la même mesure. Elle est un déficit depuis que les pensions
    déjà servies baissent par étapes et suivent la masse salariale. La réponse
    disait aussi le compte « garantie vieillesse comprise », quand la garantie,
    payée par l'impôt, est hors de ce compte."""
    accueil = _sans_balises(rendre("/", {})[1])
    reponse = accueil[accueil.index("Combien cela coûte-t-il, et qui paie"):]
    mesures = pages.MESURES_BLOCAGES
    assert mesures["solde_moyen_actuel"] < mesures["solde_moyen_proposition"] < 0
    deficit = _sans_balises(g.nombre(-mesures["solde_moyen_proposition"], 1))
    assert reponse.count(f"un déficit de {deficit} point") == 2, reponse[:900]
    assert "un excédent de" not in reponse
    assert "La garantie vieillesse, payée par l'impôt, est hors de ce compte" in reponse


def test_la_phrase_sur_les_femmes_dit_ce_que_son_tableau_montre():
    """« Deux femmes sur cinq » sous un tableau qui en compte 45 %, « moins d'un
    homme sur cinq » quand ils sont 12 %, et l'homme sous le plancher « en
    général plus bas » quand il lui manque 365 €, contre 456 € à une femme."""
    corps = rendre("/", {})[1]
    (part_f, manque_f), (part_h, manque_h) = (_rangee(corps, n) for n in ("Femmes", "Hommes"))
    texte = _sans_balises(corps)
    assert (f"{part_f} des femmes retraitées touchent aujourd'hui, de leur propre carrière, "
            f"moins que ce plancher, contre {part_h} des hommes") in texte
    euros = [int(re.sub(r"\D", "", m)) for m in (manque_f, manque_h)]
    assert euros[0] > euros[1], euros
    assert (f"Et celles qui sont dessous tombent plus bas : il leur manque {manque_f}, "
            f"contre {manque_h} aux hommes") in texte
    assert "tombe en général plus bas" not in texte


def test_la_methode_dit_que_seule_la_proposition_a_un_regime_unique(contexte):
    """Le régime unique est une mesure du programme : les comptes théoriques, qui
    disent ce que rend ce que chacun verse, gardent à chaque régime ses
    cotisations après la bascule. Et aucun compte notionnel ne lit de trimestres
    requis ni d'âge du taux plein."""
    texte = _sans_balises(rendre("/methode", {})[1])
    debut = texte.index("Un régime unique, dans la proposition seule")
    fusion = " ".join(
        texte[debut:texte.index("Une carrière, plusieurs métiers", debut)].split())
    liberal = _sans_balises(g.pourcentage(contexte.base.taux_cotisation_liberal, False, 0))
    assert liberal == "18 %"
    assert "Aux systèmes 2 et 3, chaque régime garde ses taux après 2026" in fusion
    assert f"les remplace par un régime unique : {liberal} du salaire entier" in fusion
    assert "plus défavorable" not in fusion
    assert "Aucun de ces comptes n'a de trimestres requis ni d'âge du taux plein" in fusion


def test_le_tableau_de_l_accueil_dit_ce_que_devient_l_argent_d_un_mort():
    """« Vos cotisations restent au système », quand il peut en servir une
    réversion au conjoint ; « votre capital revient à vos héritiers », quand
    seule l'épargne leur revient, et que le compte par répartition s'éteint,
    comme la réponse « Et si je meurs ? » le dit plus bas."""
    actuel, proposition = _rangee(rendre("/", {})[1], "Décès avant la retraite")
    assert "réversion" in actuel
    assert "votre épargne retraite revient à vos héritiers" in proposition
    assert "le reste s'éteint" in proposition


def test_le_tableau_des_droits_lit_au_modele_l_ecart_des_deux_regles(contexte):
    """« Que le scénario 2 mesure tout entier : 307,5 milliards en part
    salariale », tapé à la main dans l'inventaire : le modèle a bougé, la
    phrase non, et le site appelle ce scénario « système 2 »."""
    annee = contexte.cout().annees[-1]
    ecart = (annee.cout("actuel") - annee.cout("notionnel_retroactif")) / 1000
    texte = _sans_balises(rendre("/avantages", {})[1])
    assert f"Coût en {annee.annee}" in texte
    assert ("le système 2, qui ne rend que la part salariale des cotisations, coûterait "
            f"{_sans_balises(g.nombre(ecart, 1))} Md € de moins") in texte
    assert "307,5" not in texte and "ecart_systeme_2" not in texte
    assert "du document le chiffre" not in texte


def test_la_grille_dit_qu_elle_compte_aussi_l_epargne_volontaire():
    """La grille et l'accueil chiffrent la même baisse à deux hauteurs : la
    grille suppose placés les 5 % que la proposition rend sur le salaire, et
    l'accueil donne la médiane sans eux d'abord. Rien ne le disait."""
    ecarts = site().contexte.bilan().ecarts
    sans, avec = (_sans_balises(g.pourcentage(-v, False, 0))
                  for v in (ecarts.a_venir, ecarts.a_venir_volontaire))
    legende = _sans_balises(rendre("/cas-types", {})[1])
    assert "une cotisation obligatoire de 5 % capitalisée par-dessus" in legende
    assert ("Un fonds des mauvaises années retient 1 % de la pension que le compte sert."
            ) in legende
    assert ("La grille suppose placés aussi les 5 % que la proposition rend sur le salaire : "
            f"la baisse médiane d'une pension à venir est de {avec} avec eux, de {sans} "
            "sans.") in legende
    accueil = _sans_balises(rendre("/", {})[1])
    assert f"la baisse médiane est de {sans} pour qui n'est pas encore à la retraite" in accueil
    assert f"de {avec} s'il place aussi" in accueil


def test_le_taux_d_aujourd_hui_des_points_de_blocage_dit_de_qui_il_est():
    """Trois « taux d'aujourd'hui » sur la même page : 28 % du salaire d'un
    salarié du privé, 26,4 % du régime unique que les points de blocage
    étudient. Le second dit qu'il est celui d'un régime unique sans plafond."""
    texte = _sans_balises(rendre("/", {})[1])
    taux = _sans_balises(g.nombre(pages.MESURES_BLOCAGES["taux_regime_unique"], 1))
    assert f"Face au taux d'aujourd'hui, {taux} %" not in texte
    assert (f"Face à un régime unique au taux des salariés du privé, {taux} % du salaire entier"
            in texte)


def test_une_projection_du_cor_dit_de_quel_rapport_elle_vient():
    """Les courbes de chaque caisse suivent le rapport de juin 2024, le seul qui
    donne les comptes par régime, la page Coût celui de juin 2026. Les deux
    écrivaient « projection du COR », et l'année ne se lisait que dans une note
    repliée au bas de la première."""
    caisses = _sans_balises(rendre("/regimes", {})[1])
    assert "projection du COR de juin 2024" in caisses
    assert re.findall(r"projection du COR(?! de juin 2024).{0,40}", caisses) == []
    assert "la page Coût suit celui de juin 2026" in caisses
    cout = _sans_balises(rendre("/cout", {})[1])
    assert ("Ces chiffres suivent les hypothèses du Conseil d'orientation des retraites pour "
            "l'avenir, dans son rapport de juin 2026") in cout


def test_la_page_cout_n_appelle_systeme_que_les_quatre_qu_elle_compare():
    """« Système par système » coiffait la Cnav, l'Agirc-Arrco et les régimes
    spéciaux, sur la page où « système 1 » à « système 4 » sont les quatre
    règles comparées. Et 10,6 Md€ pour les exploitants agricoles, quand la
    courbe de leur caisse en montre 6,8 : la DREES range par groupe de régimes,
    le COR compte caisse par caisse, et aucune des deux pages ne le disait."""
    cout = _sans_balises(rendre("/cout", {})[1])
    assert "Système par système" not in cout
    assert "vieillesse-survie par système" not in cout
    assert "Dépense de vieillesse-survie par groupe de régimes en" in cout
    assert ("Ces montants ne se comparent pas à ceux de la page Les régimes de retraite : la DREES range "
            "ici la dépense par groupe de régimes, le COR y compte caisse par caisse") in cout


def test_chaque_mot_du_glossaire_sert_a_une_page():
    """Trois définitions n'étaient plus appelées par aucune page, et l'une
    parlait encore des « scénarios 3 et 5 » que le site ne montre plus."""
    dossier = Path(__file__).resolve().parents[1] / "moteur" / "js"
    gabarit = (dossier / "gabarit.js").read_text(encoding="utf-8")
    glossaire = gabarit.split("export const GLOSSAIRE", 1)[1].split("\n});", 1)[0]
    mots = re.findall(r'^  "([^"]+)":', glossaire, re.M)
    assert len(mots) > 15
    texte = (dossier / "pages.js").read_text(encoding="utf-8")
    appels = set(re.findall(r'terme\("([^"]+)"\)|terme\("[^"]+", "([^"]+)"\)'
                            r'|GLOSSAIRE\["([^"]+)"\]', texte))
    appeles = {mot for appel in appels for mot in appel if mot}
    assert sorted(set(mots) - appeles) == []


# -- le réel, la théorie, la proposition (action 189, 31 décembre 2026) --------
#
# « Il faut bien différencier les différents scénarios. Il ne faut jamais les
# mélanger » (le propriétaire) : le système 1 décrit le droit, les systèmes 2
# et 3 sont des calculs purs, le 4 est la proposition du parti. Une page qui
# prête à l'un ce qui est à l'autre est fausse, même quand la phrase est belle.


def _resultats_d_un_salarie_du_prive() -> str:
    return _sans_balises(rendre("/simuler", {
        "naissance": "1990", "liquidation": "64", "salaire": "3553",
        "unite_revenu": "euros_mois", "montants": "brut", "debut": "22"})[1])


def test_le_simulateur_ne_dit_pas_notres_les_deux_comptes_theoriques():
    """Le formulaire annonçait « notre compte depuis 1941 ou à partir de 2026 » :
    ce sont les systèmes 2 et 3, que personne ne propose, et la variante « à
    partir de 2026 » n'est plus montrée."""
    page = _sans_balises(rendre("/simuler", {})[1])
    assert "notre compte" not in page
    assert ("calculée de quatre façons : les règles d'aujourd'hui, deux comptes théoriques, et "
            "notre proposition") in page
    partage = _sans_balises(rendre("/partager", {})[1])
    assert "et les nôtres" not in partage
    assert ("calculée quatre fois : le droit actuel, la théorie et notre "
            "proposition") in partage


def test_les_comptes_theoriques_disent_les_taux_qu_ils_portent():
    """Leurs étiquettes disaient 11,3 % et 28 % du brut : ce que la paie
    supporte, contribution d'équilibre générale comprise. Le compte ne porte que
    les cotisations (décision du 2 octobre 2026), et la page Méthode le disait :
    25,83 %. Les taux de 2026 d'un salarié du privé sous le plafond : 6,90 et
    0,40 à la base plus 3,15 à l'Agirc-Arrco pour lui, 8,55, 2,11 et 4,72 pour
    son employeur."""
    salarie, employeur = 6.90 + 0.40 + 3.15, 8.55 + 2.11 + 4.72
    resultats = _resultats_d_un_salarie_du_prive()
    assert f"{g.nombre(salarie, 2)} % du brut pour un salarié du privé en 2026" in (
        resultats.replace("\u202f", " ").replace("\u00a0", " "))
    assert f"{g.nombre(salarie + employeur, 2)} % du brut" in (
        resultats.replace("\u202f", " ").replace("\u00a0", " "))
    assert "les 28 % prélevés aujourd'hui" not in resultats


#: L'année où la dernière pension servie devient celle du compte : l'Agirc-Arrco
#: y entre en 2030, ses réserves épuisées (``projeter_les_caisses``), et baisse
#: les siennes en cinq ans, 2030 comprise (décisions 43 et 87).
FIN_DES_ETAPES = 2034


def test_la_page_cout_ne_prete_pas_la_theorie_a_la_proposition():
    """La note d'ouverture disait que « notre compte ne dépenserait pas moins »,
    sur la page où la proposition verse un septième de moins : c'est la théorie
    d'un compte notionnel qui se règle seul, que ni la proposition ni aucune
    courbe n'applique. La mesure est celle de 2034, la première année où la
    baisse des pensions servies est entière : l'Agirc-Arrco entre en 2030, et
    baisse les siennes en cinq ans (décisions 43 et 87). L'équilibre de 2063
    est celui de la proposition : les comptes théoriques sont excédentaires dès
    2026."""
    page = _sans_balises(rendre("/cout", {})[1])
    for faux in ("ne dépenserait pas moins", "Dépenser moins n'est pas économiser",
                 "En comptes notionnels dès"):
        assert faux not in page, faux
    cout = site().contexte.cout()
    an = FIN_DES_ETAPES
    actuel = cout.solde.annee(an).depense("actuel")
    proposition = (cout.solde.annee(an).depense("notionnel_liberal")
                   + cout.avenir.annee(an).part_pib(COMPOSANTE_GARANTIE))
    assert 0.12 < 1 - proposition / actuel < 0.20
    en_clair = lambda texte: " ".join(texte.replace("\u202f", " ").split())
    assert en_clair(
        "Notre proposition prélèverait moins, et verserait moins : "
        f"{g.pourcentage(1 - proposition / actuel, False, 0)} de moins en {an}, garantie "
        "vieillesse comprise."
    ) in en_clair(page)
    assert re.search(r"Avec notre proposition dès \d{4}, les comptes se rééquilibrent", page)


def test_la_page_cout_dit_ce_que_le_fonds_des_mauvaises_annees_recoit_et_contient():
    """Un centième de chaque pension que la masse salariale mène va à un fonds,
    qui tient les pensions l'année où elle recule (décisions 73, 107, 138, 147
    et 158). La page dit ce qu'il reçoit, ce qu'il contient tant qu'il ne sert pas,
    la baisse qu'il couvrirait, que ni le solde ni la dette ne le comptent, et
    que la retenue ne s'arrête pas, même s'il ne sert jamais (décision 158).

    À la main : en 2040 toutes les grandes caisses sont au compte, et seules les
    réversions gardées et les petites caisses à réserves n'y versent pas ; il
    reçoit donc un peu moins d'un centième de ce que la proposition verse. En
    2026, l'Agirc-Arrco, un quart des pensions, n'y est pas encore."""
    en_clair = lambda corps: " ".join(_sans_balises(corps).replace("\u202f", " ").split())
    corps = rendre("/cout", {})[1]
    carte = en_clair(re.search(
        r'<details class="section" id="cout-fonds".*?</table>.*?</details>', corps, re.S).group(0))
    assert carte.startswith("Le fonds des mauvaises années")
    assert ("En 2020, elle a reculé de 4,0 %, la seule fois depuis 1941, avant de remonter de "
            "7,9 % en 2021.") in carte
    assert ("dès 2026, 1 % de chaque pension que la masse salariale revalorise va à un fonds"
            ) in carte
    assert "celles de l'Agirc-Arrco jusqu'en 2030" in carte
    assert "le fonds ne sert pas, et grossit. La retenue ne s'arrête pas pour autant." in carte
    assert "ni les dépenses, ni le solde, ni la dette de cette page ne le comptent" in carte
    assert "en part du PIB et en milliards d'euros au PIB de 2025" in carte

    nombre = lambda lu: float(lu.replace(" ", "").replace(",", "."))
    lignes = {int(an): [nombre(valeur) for valeur in valeurs] for an, *valeurs in re.findall(
        r"\b(20\d\d) ([\d,]+) % · ([\d, ]+) Md € ([\d,]+) % · ([\d, ]+) Md € ([\d,]+) %", carte)}
    assert list(lignes) == [2026, 2030, 2040, 2050, 2060, 2070]
    solde = site().contexte.cout().solde
    verse = {annee: 100 * solde.annee(annee).depense("notionnel_liberal") for annee in lignes}
    assert 0.0060 * verse[2026] < lignes[2026][0] < 0.0070 * verse[2026]
    for annee in (2040, 2050, 2060, 2070):
        # La page écrit deux décimales : les bornes valent à cet arrondi près.
        assert (0.0090 * verse[annee] - 0.005 < lignes[annee][0]
                < 0.0100 * verse[annee] + 0.005), annee
    # La première année il ne contient que ce qu'il a reçu : il couvrirait alors
    # (1 % + 1 %) / (1 + 1 %) = 2,0 % de baisse. En 2030, plus que celle de 2020.
    assert lignes[2026][0] == lignes[2026][2]
    assert lignes[2026][4] == 2.0
    assert lignes[2030][4] > 4.0
    contenus = [ligne[2] for ligne in lignes.values()]
    assert contenus == sorted(contenus)


def test_la_page_cout_dit_que_les_pensions_servies_baissent_par_etapes():
    """Le programme baisse les pensions servies par cinquièmes à compter de 2026
    (décision 87) ; l'Agirc-Arrco, qui fixe les siennes, garde sa règle jusqu'à
    son entrée au compte en 2030, puis les baisse de même (décision 43). Le
    calcul le suit, et la page ne dit plus qu'il fait la baisse d'un coup. Elle
    dit pourquoi le régime unique emprunte tant les premières années, et ce
    n'est pas deux fois la même raison (décision 154) : en 2026 l'État cesse de
    combler les caisses, en 2030 les cotisations du privé passent à 18 %, et les
    pensions n'arrivent à celles du compte qu'au bout des étapes."""
    en_clair = lambda corps: " ".join(_sans_balises(corps).replace("\u202f", " ").split())
    page = en_clair(rendre("/cout", {})[1])
    assert "comptée d'un coup" not in page
    assert ("elle recalcule aussi les pensions déjà servies, par cinquièmes : de 2026 à 2030, "
            f"et de 2030 à {FIN_DES_ETAPES} pour celles de l'Agirc-Arrco") in page
    assert "Une caisse qui entre plus tard n'est à part que" not in page
    assert "les cotisations y sont déjà au taux unique" not in page
    assert ("Ce plus bas est celui de la transition : les recettes y baissent d'un coup, les "
            "pensions servies par étapes.") in page
    raisons = {2026: ": l'État cesse d'un coup de combler les caisses, les pensions baissent "
                     "par étapes.",
               2030: ": les cotisations du privé passent d'un coup à 18 %, les pensions de "
                     "l'Agirc-Arrco baissent par étapes."}
    for annee in (2026, 2030, 2040):
        corps = rendre("/cout", {"flux": str(annee)})[1]
        carte = en_clair(re.search(r'<section class="cle" id="cout-flux".*?</section>',
                                   corps, re.S).group(0))
        assert f"En {annee}, le régime unique" in carte
        assert [an for an, raison in raisons.items() if raison in carte] == (
            [annee] if annee in raisons else []), annee
        assert "Le régime unique y compte les complémentaires encore à part." in carte
        assert "et, une fois à 18 %, 5 % des salaires sont placés à votre nom" in carte
    dette = site().contexte.cout().dette
    plus_haute = [ligne.annee for ligne in dette.annees
                  if dette.stock("notionnel_liberal", ligne.annee)
                  > dette.stock("actuel", ligne.annee)]
    assert plus_haute[0] == 2026
    plages = re.search(r"Elle dépasse celle du système actuel ([^:]+) : l'État cesse de combler "
                       "les caisses dès 2026, les cotisations du privé baissent en 2030, les "
                       "pensions servies par étapes", page).group(1)
    assert [annee for debut, fin in re.findall(r"(?:de|en) (\d{4})(?: à (\d{4}))?", plages)
            for annee in range(int(debut), int(fin or debut) + 1)] == plus_haute
    # Ce que la garantie regarde repart de haut à la bascule, où les pensions
    # servies n'ont fait qu'un cinquième du chemin, retombe avec elles, puis
    # suit les salaires : la page disait qu'il ne faisait que monter.
    avenir = site().contexte.cout().avenir
    facteurs = {annee: avenir.annee(annee).garantie.facteur
                for annee in (2024, 2026, 2030, 2050)}
    assert facteurs[2024] < facteurs[2030] < facteurs[2026]
    assert facteurs[2030] < facteurs[2050]
    assert (f"Il repart de {facteurs[2026]:.2f}".replace(".", ",") + " en 2026, où les pensions "
            "déjà servies n'ont fait qu'un cinquième du chemin, retombe jusqu'en 2030, puis "
            "monte avec les salaires, face à un plancher indexé sur les prix.") in page
    tableau = page[page.index("La garantie vieillesse dans la trajectoire"):][:900]
    assert re.search(rf" 2026 {facteurs[2026]:.2f}".replace(".", ","), tableau)
    # Et la page Méthode, qui dit ce que la proposition ne fait pas comme la
    # théorie : le recalcul d'une pension déjà servie y est entier d'emblée.
    assert ("Et il ne mène les pensions déjà servies au montant du compte que par cinquièmes : "
            f"de 2026 à 2030, et de 2030 à {FIN_DES_ETAPES} pour celles de l'Agirc-Arrco."
            ) in en_clair(rendre("/methode", {})[1])


def test_la_methode_et_les_carrieres_types_disent_quand_vient_le_taux_unique():
    """La page Méthode posait les 18 % « pour tous à compter de la bascule » et
    les 5 % épargnés « à compter de 2026 » ; la page des carrières types, « le
    même compte que le système 3 jusqu'à la bascule ». Une caisse qui a des
    réserves garde ses cotisations jusqu'à les avoir dépensées (décision 154), et
    les 5 % commencent avec les 18 % (décision 156) : 2026 pour un fonctionnaire,
    2030 pour un salarié du privé, l'Agirc-Arrco entrant au compte cette année-là."""
    en_clair = lambda chemin: " ".join(
        _sans_balises(rendre(chemin, {})[1]).replace("\u202f", " ").split())
    methode = en_clair("/methode")
    assert "pour tous à compter de la bascule" not in methode
    assert "La proposition ajoute, à compter de 2026" not in methode
    assert ("La proposition ajoute, dès que la cotisation passe à 18 %, en 2026 pour un "
            "fonctionnaire, en 2030 pour un salarié du privé, une cotisation de 5 %") in methode
    assert ("Une complémentaire qui a des réserves n'y entre qu'une fois celles-ci épuisées : "
            "l'Agirc-Arrco en 2030, la caisse des avocats en 2042, l'Ircantec des contractuels "
            "publics en 2055, les caisses des indépendants, des libéraux et des navigants après "
            "2070") in methode
    types = en_clair("/cas-types")
    assert "que le système 3 jusqu'à la bascule" not in types
    assert ("Le même compte rétroactif que le système 3 jusqu'à ce que toutes les caisses de "
            "l'assuré y soient entrées, puis un taux unique de 18 %") in types
    assert "Chaque case est la pension une fois les étapes faites." in types


def test_la_page_cout_dit_ce_qui_separe_les_systemes_3_et_4_sur_le_passe():
    """« Les systèmes 3 et 4 affichent le même montant sur ce passé […] seule la
    garantie les sépare », sous un tableau qui en montre deux, 6 120 et 7 766
    Md€ : la proposition garde les réversions, les comptes théoriques non."""
    cout = site().contexte.cout()
    ecart = cout.cumul("notionnel_liberal") / cout.cumul("notionnel_retroactif_employeur")
    assert ecart > 1.1
    page = _sans_balises(rendre("/cout", {})[1])
    assert "affichent le même montant sur ce passé" not in page
    assert ("Ce qui sépare les systèmes 3 et 4 sur ce passé est la réversion : la proposition "
            "garde celles d'un décès d'avant la bascule") in page


def test_les_systemes_2_et_3_sont_dits_theoriques_et_non_le_quatrieme():
    """Une note rangeait la proposition parmi « des contrefactuels […] qu'aucun
    droit ne permettrait », puis disait que la proposition du parti est
    rétroactive. Et la page des carrières types définissait les deux comptes
    purs par le programme : « ce que déplace chaque ingrédient de la
    proposition »."""
    cout = _sans_balises(rendre("/cout", {})[1])
    assert "Les trois systèmes notionnels comparés ici sont des contrefactuels" not in cout
    assert "Les systèmes 2 et 3 sont théoriques" in cout
    assert "Le système 4 est une proposition" in cout
    types = _sans_balises(rendre("/cas-types", {})[1])
    assert "chaque ingrédient de" not in types
    assert "le système stable, lui, n'existe pas" not in types
    assert ("Les systèmes 2 et 3 sont des calculs théoriques, qu'aucun programme ne propose : "
            "un compte notionnel pur") in types


def test_aucune_page_ne_promet_un_reglage_annuel_que_rien_n_applique():
    """Le coefficient d'équilibre est la théorie des comptes notionnels et la loi
    suédoise. Aucune décision du programme ne le retient, et le modèle le
    calcule sans l'appliquer : le site l'annonçait pourtant « appliqué chaque
    année »."""
    accueil = _sans_balises(rendre("/", {})[1])
    for faux in ("publié et appliqué chaque année", "L'écart se solde chaque année"):
        assert faux not in accueil, faux
    risque = _sans_balises(rendre("/risque", {})[1])
    assert "règle l'écart chaque année" not in risque
    cout = _sans_balises(rendre("/cout", {})[1])
    assert "En théorie, un système notionnel n'accumule ni cette dette ni cette réserve" in cout


def test_l_accueil_compare_la_garantie_a_l_aspa_sans_l_arrondir_en_mieux():
    """« La garantie est relevée par rapport à l'ASPA », sous un tableau où un
    couple à 300 et 300 euros en reçoit 1 000 au lieu de 1 020."""
    contexte_du_site = site().contexte
    base = contexte_du_site.base
    accueil = _sans_balises(rendre("/", {})[1]).replace("\u202f", " ").replace("\u00a0", " ")
    assert "relevée par rapport à l'ASPA" not in accueil
    assert "la garantie est relevée dans le même texte" not in accueil
    seul = base.garantie_vieillesse_mensuelle + base.allocation_isolement_mensuelle
    couple = 2 * base.garantie_vieillesse_mensuelle
    # L'ASPA de 2026 : 1 043,59 € par mois pour une personne seule, 1 620,18 €
    # pour un couple (service-public.gouv.fr, F16871).
    attendu = (f"La garantie donne {g.euros(seul)} à qui vit seul, contre {g.euros(1043.59)} à "
               f"l'ASPA, et {g.euros(couple)} à un couple, contre {g.euros(1620.18)}")
    assert attendu.replace("\u202f", " ").replace("\u00a0", " ") in accueil


def test_l_accueil_ne_dit_plus_que_les_reformes_ont_epargne_tous_les_retraites():
    """L'accueil disait que les réformes « déplacent chaque fois l'effort sur
    ceux qui n'ont pas encore pris leur retraite ». L'Insee attribue la plus
    grosse économie à l'indexation sur les prix, qui vaut aussi pour les
    pensions servies : 3,6 à 6 points de PIB, contre 2,5 aux autres mesures
    (Insee Analyses n° 17, 2014). Ce que les cinq réformes ont en commun est de
    changer les règles pour des carrières commencées."""
    accueil = _sans_balises(rendre("/", {})[1])
    assert "qui déplacent chaque fois l'effort" not in accueil
    assert "qui changent les règles en cours de carrière" in accueil


def test_l_accueil_nomme_les_cinq_pays_a_comptes_notionnels():
    """L'OCDE en compte cinq (Pensions at a Glance 2025) ; l'accueil en nommait
    quatre, et la présentation de novembre cinq."""
    accueil = _sans_balises(rendre("/", {})[1])
    assert ("Des comptes notionnels existent déjà en Suède, en Italie, en Pologne, en Lettonie "
            "et en Norvège") in accueil


def test_une_pension_servie_suit_son_compte_et_la_proposition_y_mene_par_etapes():
    """La page prêtait aux systèmes 2 à 4 une même règle, l'indice du compte
    jusqu'à la bascule, puis les prix. Un compte qui a toujours existé (2 et 3)
    n'a pas de stock : sa pension suit son indice toute la retraite, la seule
    règle sous laquelle le capital se divise par l'espérance de vie (COR,
    septième rapport, 2010, annexe 8). La proposition y mène les pensions en
    cours par étapes (décision 87), et ne leur garde pas les prix une fois leur
    caisse entrée au compte (décision 153)."""
    page = " ".join(_sans_balises(rendre("/simuler", {
        "naissance": "1950-01", "sexe": "H", "statut": "salarie_prive_non_cadre",
        "debut": "20", "liquidation": "2012-02", "salaire": "0.8"})[1])
        .replace("\u202f", " ").replace("\u00a0", " ").split())
    assert "réglée plus haut jusqu'à la bascule de 2026, puis les prix, comme" not in page
    assert ("Les systèmes 2 à 4 ne sont pas le droit : leur pension servie suit la règle que le "
            "modèle prête aux comptes notionnels, la règle d'indexation réglée plus haut, de "
            "votre départ à aujourd'hui, comme sur la page Coût.") in page
    assert "la quitte pour les prix" not in page
    assert "La proposition, le système 4, n'y mène la vôtre que par étapes, de 2026 à 2034." in page
    # Le fonds des mauvaises années en retient 1 % (décision 147) : de ce qui
    # reste, les 99 centièmes, la page dit ailleurs le montant.
    retenu = re.search(r"de 2026 à 2034\. Elle en retient 1 % pour le fonds des mauvaises "
                       r"années, soit ([\d ]+,\d\d) € bruts par mois, et le montant plus haut est "
                       r"celui qui reste\.", page)
    reste = re.search(r"La pension obligatoire, ([\d ]+,\d\d) € par mois,", page)
    retenu, reste = (float(lu[1].replace(" ", "").replace(",", ".")) for lu in (retenu, reste))
    assert 99 * retenu == pytest.approx(reste, abs=0.5)
