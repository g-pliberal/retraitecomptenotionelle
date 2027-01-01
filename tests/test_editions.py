"""Les deux éditions du site (action 200, étape 4).

Le même calcul et les mêmes pages servent deux maisons : celle du parti, qui
montre sa proposition à côté du système actuel, et l'outil neutre, que chacun
peut reprendre. La règle est du propriétaire, le 31 décembre 2026 :
« j'aimerais que tout ce qui est théorique puisse être repris par tout le monde
sans forcément être attaché à un parti ». Ce qui change de l'une à l'autre — le
nom, la marque, le menu, l'accueil, l'adresse, la signature des images — est
écrit une fois, dans ``moteur/js/edition.js`` ; ces tests tiennent la frontière.

L'édition se choisit au lancement : dans le navigateur, la page la nomme sur sa
balise ``<html>`` ; ici, un processus node par édition (``site("neutre")``).
"""

from __future__ import annotations

import html
import inspect
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import pytest
import yaml

import test_affirmations
import test_web
import test_web_revues
from retraite_notionnelle.web.site import disponible, module, rendre, site

RACINE = Path(__file__).resolve().parents[1]
JS = RACINE / "moteur" / "js"
sys.path.insert(0, str(RACINE / "scripts"))

import construire_pages  # noqa: E402

pytestmark = pytest.mark.skipif(not disponible(),
                                reason="node absent : le site ne se lit pas sans lui")

#: Ce qui nomme le parti, ses adresses ou sa proposition. L'adresse du dépôt
#: porte le nom du compte GitHub qui l'héberge ; elle n'est pas de l'édition.
DU_PARTI = re.compile(r"parti libéral|libéral français|partiliberal|@pliberal|logo-plf|"
                      r"\bprogramme\b|\bproposition\b", re.IGNORECASE)
DEPOT = "https://github.com/g-pliberal/retraitecomptenotionelle"


@pytest.fixture(scope="module")
def neutre():
    return site("neutre")


def test_sans_rien_dire_le_site_est_celui_du_parti():
    """L'édition du parti est celle des pages servies aujourd'hui : elles ne la
    nomment pas, et rien n'y change."""
    edition = module("edition").EDITION
    assert edition.cle == "parti" and edition.dossier == ""
    assert site().module("gabarit").ACCUEIL == "/"


def test_une_edition_inconnue_se_refuse():
    """Une page qui nommerait mal son édition ne doit pas s'ouvrir sur une autre."""
    with pytest.raises(Exception, match="édition inconnue"):
        site("d_un_tiers").module("edition").EDITION


def test_l_edition_neutre_a_huit_pages_et_s_ouvre_sur_le_simulateur(neutre):
    """Ni le programme, ni les cartes à publier, qui sont au parti ; les huit
    autres pages, sous les mêmes adresses."""
    g = neutre.module("gabarit")
    assert g.ACCUEIL == "/simuler" and g.PAGES[0] == "/simuler"
    assert set(g.PAGES) == set(module("gabarit").PAGES) - {"/", "/partager"}
    assert len(g.PAGES) == 8
    assert g.GROUPE_SECONDAIRE in dict(g.GROUPES_NAVIGATION)


@pytest.mark.parametrize("nom", ["parti", "neutre"])
@pytest.mark.parametrize("hote", ["https://exemple.org/", "https://exemple.org/retraite/"])
def test_tout_lien_d_une_edition_se_resout_sur_la_page_visee(nom, hote):
    """L'étalon est la résolution des adresses relatives (RFC 3986) : de toute
    page à toute page d'une édition, et de toute page au dossier ``moteur/``,
    que les deux éditions partagent."""
    g = site(nom).module("gabarit")
    racine = hote + site(nom).module("edition").EDITION.dossier
    assert g.dossierDe(g.ACCUEIL) == ""
    for depuis in g.PAGES:
        ici = racine + g.dossierDe(depuis)
        assert urljoin(ici, g.racineDe(depuis) + "moteur/js/routeur.js") \
            == hote + "moteur/js/routeur.js", depuis
        for vers in g.PAGES:
            assert urljoin(ici, g.versLaPage(depuis, vers)) == racine + g.dossierDe(vers), \
                (depuis, vers)


def test_une_adresse_inconnue_mene_a_l_accueil_de_son_edition(neutre):
    """Le simulateur est la racine de l'édition neutre ; une adresse sans page,
    celle du programme comprise, y mène."""
    adresses = neutre.module("adresses")
    assert adresses.lireAdresse("", "")["chemin"] == "/simuler"
    assert adresses.lireAdresse("cout/", "#indexation=prix")["chemin"] == "/cout"
    for chemin in ("/", "/partager", "/nulle-part"):
        lue = {"chemin": chemin, "requete": "naissance=1975", "section": ""}
        assert adresses.ecrireAdresse(lue) == "#naissance=1975", chemin


def test_la_coquille_de_l_edition_neutre_ne_nomme_aucun_parti(neutre):
    """Le bandeau, le pied et le panneau d'affichage de chacune de ses pages ;
    celui du parti, lui, porte son logo et son lien."""
    g = neutre.module("gabarit")
    for route in g.PAGES:
        coquille = g.entete(route) + g.pied() + g.panneauAffichage()
        assert not DU_PARTI.findall(coquille.replace(DEPOT, "")), route
        assert neutre.module("edition").EDITION.nom in coquille
    assert DU_PARTI.search(module("gabarit").entete("/"))
    assert DU_PARTI.search(module("gabarit").pied())


def test_une_image_de_l_edition_neutre_ne_se_signe_d_aucun_parti(neutre):
    """Une image qui circule dit d'où elle vient : le nom du site, et l'adresse
    où la page est servie, que le navigateur donne."""
    g = neutre.module("gabarit")
    assert g.SIGNATURE == neutre.module("edition").EDITION.nom
    assert not DU_PARTI.findall(f"{g.SIGNATURE} {g.SIGNATURE_SITE}")
    assert g.ADRESSE_SITE is None


def test_l_en_tete_d_une_page_neutre_ne_mene_a_aucun_site_du_parti():
    """Ni adresse canonique, ni aperçu de partage : l'édition neutre n'a pas
    encore d'adresse à elle. Elle se nomme sur ``<html>``, pour le routeur, et
    demande aux moteurs de recherche de l'attendre."""
    page = construire_pages.coquille("/cout", "<p>corps</p>", "Une description.", edition="neutre")
    assert '<html lang="fr" data-edition="neutre">' in page
    assert not DU_PARTI.findall(page.replace(DEPOT, ""))
    assert "canonical" not in page and "og:url" not in page and "og:image" not in page
    assert '<meta name="robots" content="noindex">' in page
    assert '<meta name="description" content="Une description.">' in page
    assert "{{" not in page
    for chemin in re.findall(r'(?:href|src)="((?:\.\./)*moteur/[^"]+)"', page):
        assert chemin.startswith("../../moteur/"), chemin
        assert (RACINE / chemin.removeprefix("../../")).is_file(), chemin


def test_les_deux_editions_ont_les_memes_champs():
    """Une édition de plus remplit les champs d'une autre, et n'en oublie aucun :
    un champ absent se lirait ``undefined`` au milieu d'une page."""
    editions = module("edition").EDITIONS
    assert set(editions) == {"parti", "neutre"}
    assert set(editions["parti"]) == set(editions["neutre"])
    for cle, edition in editions.items():
        assert edition["cle"] == cle


def test_le_gabarit_et_le_routeur_ne_nomment_aucun_parti():
    """Ce qui est au parti est dans son édition : le gabarit, le routeur et les
    adresses servent les deux sans savoir laquelle ils montrent."""
    for nom in ("gabarit.js", "routeur.js", "adresses.js"):
        texte = (JS / nom).read_text(encoding="utf-8").replace(DEPOT, "")
        code = re.sub(r"/\*.*?\*/", "", texte, flags=re.S)
        code = re.sub(r"(?m)^\s*//.*$", "", code)
        assert not re.findall(r"parti libéral|partiliberal|@pliberal|logo-plf", code,
                              re.IGNORECASE), nom


# -- les pages de l'édition neutre -------------------------------------------------

#: Ce dont seule l'édition du parti parle : lui, sa proposition et ce qu'elle
#: apporte. « Programme » et « proposition » ont d'autres sens dans les fiches des
#: régimes — un programme du budget de l'État, une proposition de loi.
DE_LA_PROPOSITION = re.compile(
    r"parti libéral|libéral français|partiliberal|@pliberal|logo-plf|notionnel_liberal"
    r"|\bnotre (?:programme|proposition|réforme)|\bnos propositions|\ble programme\b(?! \d)"
    r"|\bla proposition\b(?! de (?:loi|résolution))|quatre systèmes|de quatre façons"
    r"|\bsystèmes? (?:[1-3](?:,| à| et) )*4\b|quatre façons de (?:calculer|la reval)"
    r"|\b(?:les|des|aux) trois autres\b|\bque la réforme ne change|règle demandée"
    r"|\btaux unique|garantie vieillesse|pilier capitalisé|mauvaises années"
    r"|régime unique(?! de l'Arrco)",
    re.IGNORECASE)

#: Des carrières que les résultats montrent chacun à sa façon : un salarié, une
#: mère de trois enfants, un agent de l'État, une caisse qui paie seule, un
#: retraité, un départ que le droit n'ouvre pas.
CARRIERES = {
    "salarié": {"naissance": "1975-01-01", "debut": "1996-01-01", "liquidation": "2039-01-01",
                "statut": "salarie_prive_non_cadre", "salaire": "2800"},
    "mère de trois enfants": {
        "naissance": "1972-02-01", "debut": "1994-01-01", "liquidation": "2036-03-01",
        "statut": "salarie_prive_non_cadre", "salaire": "1500", "sexe": "F", "enfants": "3"},
    "agent de l'État": {
        "naissance": "1970-06-01", "debut": "1994-09-01", "liquidation": "2034-09-01",
        "statut": "fonctionnaire_etat", "salaire": "2900"},
    "avocat": {"naissance": "1971-06-01", "debut": "1997-09-01", "liquidation": "2037-09-01",
               "statut": "avocat", "salaire": "5200"},
    "retraité": {"naissance": "1955-03-01", "debut": "1976-01-01", "liquidation": "2017-04-01",
                 "statut": "salarie_prive_non_cadre", "salaire": "2800"},
    "départ refusé": {
        "naissance": "1985-01-01", "debut": "2006-01-01", "liquidation": "2040-01-01",
        "statut": "salarie_prive_non_cadre", "salaire": "2100"},
}


def _resultats(edition, nom: str) -> str:
    return edition.rendre("/simuler", {"unite_revenu": "euros_mois", **CARRIERES[nom]})[1]


def _clair(corps: str) -> str:
    """Ce qu'on lit d'une page : ni ses balises, ni le bloc de données brutes."""
    sans = re.sub(r'<pre class="json">.*?</pre>', " ", corps, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", sans)))


def _propos_du_parti(corps: str) -> list[str]:
    texte = _clair(corps)
    return [texte[max(0, m.start() - 50):m.end() + 30] for m in DE_LA_PROPOSITION.finditer(texte)]


def test_l_edition_neutre_compare_trois_systemes_et_celle_du_parti_quatre(neutre):
    """Le système actuel, puis les deux comptes théoriques ; la proposition ne se
    montre que chez qui la porte."""
    du_parti = list(module("pages").SCENARIOS_MONTRES)
    assert list(neutre.module("pages").SCENARIOS_MONTRES) == [
        "actuel", "notionnel_retroactif", "notionnel_retroactif_employeur"]
    assert du_parti == [*neutre.module("pages").SCENARIOS_MONTRES, "notionnel_liberal"]


def test_le_formulaire_neutre_ne_regle_que_ses_trois_systemes(neutre):
    """Les frais et les taux du pilier capitalisé, le foyer que sa garantie
    vieillesse regarde et l'année où elle commence ne règlent que la proposition :
    les deux comptes théoriques valent depuis toujours, et chaque régime y garde
    ses taux."""
    def champs(edition) -> set[str]:
        return set(re.findall(r'name="(\w+)"', edition.rendre("/simuler", {})[1]))
    assert champs(site()) - champs(neutre) == {"bascule", "foyer", "frais", "taux"}
    assert champs(neutre) <= champs(site())


def test_l_edition_neutre_calcule_sans_la_proposition(neutre):
    """Le paquet qu'elle lit ne la porte pas : son moteur ne peut pas la montrer
    par mégarde."""
    assert neutre.contexte.simulateur().cleProposition is None
    assert site().contexte.simulateur().cleProposition == "notionnel_liberal"


def test_aucune_page_neutre_ne_parle_d_un_parti_ni_de_sa_proposition(neutre):
    """Le contrôle promis au propriétaire : aucun mot du parti dans l'édition
    neutre, ses huit pages et ses résultats. Celles du parti, elles, en parlent."""
    pages = {route: neutre.rendre(route, {})[1] for route in neutre.module("gabarit").PAGES}
    pages |= {f"résultats, {nom}": _resultats(neutre, nom) for nom in CARRIERES}
    trouves = {nom: _propos_du_parti(corps) for nom, corps in pages.items()}
    assert not any(trouves.values()), {nom: mots[:3] for nom, mots in trouves.items() if mots}
    for route in ("/simuler", "/cout", "/methode"):
        assert _propos_du_parti(rendre(route, {})[1]), route


@pytest.mark.parametrize("nom", list(CARRIERES))
def test_les_montants_des_deux_editions_sont_les_memes(neutre, nom):
    """L'autre contrôle promis : les scénarios 1 à 5 identiques au centime dans les
    deux éditions. Le bloc de données brutes des résultats les porte tous, tels
    que le moteur les rend ; ``tests/js/proposition-branchee.test.js`` le
    vérifie sur les carrières témoins."""
    def montants(corps: str) -> dict:
        brut = re.search(r'<pre class="json">(.*?)</pre>', corps, re.S).group(1)
        return json.loads(html.unescape(re.sub(r"<[^>]+>", "", brut)))["scenarios"]
    neutres, du_parti = montants(_resultats(neutre, nom)), montants(_resultats(site(), nom))
    assert len(neutres) == 5 and set(du_parti) - set(neutres) == {"notionnel_liberal"}
    assert neutres == {cle: du_parti[cle] for cle in neutres}


def test_toute_phrase_forte_des_resultats_neutres_est_au_catalogue(neutre):
    """Les pages neutres toutes faites se lisent dans ``test_affirmations`` ; les
    résultats, qui ne sont écrits nulle part, se rendent ici."""
    lire = test_affirmations.normaliser
    extraits = [lire(entree["extrait"]) for entree in test_affirmations.AFFIRMATIONS]
    fortes = {lire(brut) for nom in CARRIERES
              for brut in test_affirmations._FORT.findall(_resultats(neutre, nom))}
    echappees = sorted(forte for forte in fortes if test_affirmations.phrase_forte(forte)
                       and not any(e in forte or forte in e for e in extraits))
    assert not echappees, echappees


#: Les contrôles que passe toute page du site, écrits pour celles du parti : ce
#: qu'une synthèse vocale en lit, ce qui s'y affiche, la façon d'y écrire.
CONTROLES_DE_PAGE = (
    (test_web, "test_chaque_tableau_porte_un_titre_et_des_en_tetes_de_ligne"),
    (test_web, "test_toute_zone_defilante_est_atteignable_au_clavier"),
    (test_web, "test_aucun_titre_ne_saute_un_niveau"),
    (test_web, "test_une_section_repliee_s_ouvre_sur_le_niveau_sous_son_titre"),
    (test_web, "test_une_figure_legendee_ne_porte_pas_de_role"),
    (test_web, "test_aucune_information_ne_vit_dans_une_infobulle"),
    (test_web, "test_aucun_graphique_n_est_livre_sans_ses_chiffres"),
    (test_web, "test_aucun_depliant_ne_coupe_un_paragraphe"),
    (test_web, "test_chaque_mot_du_glossaire_porte_sa_definition"),
    (test_web, "test_aucune_page_ne_montre_de_balise_echappee"),
    (test_web_revues, "test_les_incises_en_tiret_restent_rares"),
    (test_web_revues, "test_le_procede_ce_n_est_pas_x_c_est_y_a_disparu"),
)


@pytest.mark.parametrize("fichier, nom", CONTROLES_DE_PAGE, ids=[nom for _, nom in CONTROLES_DE_PAGE])
def test_une_page_neutre_passe_les_controles_des_autres_pages(monkeypatch, neutre, fichier, nom):
    """Une page écrite pour l'édition neutre n'a pas droit à moins de soin."""
    monkeypatch.setattr(fichier, "rendre", neutre.rendre)
    controle = getattr(fichier, nom)
    avec_page = {"page": lambda chemin="/simuler", **requete: neutre.page(chemin, requete)}
    fixtures = {cle: avec_page[cle] for cle in inspect.signature(controle).parameters
                if cle in avec_page}
    for route in neutre.module("gabarit").PAGES:
        controle(**fixtures, chemin=route)


def test_les_pays_de_la_page_methode_ont_les_regles_de_leur_loi(neutre):
    """Les taux, les lois et le nombre des pays que la page cite sont ceux de la
    fiche qui recopie chaque article (``comptes_notionnels_etrangers.yaml``)."""
    fiche = yaml.safe_load((RACINE / "data" / "reference" / "comptes_notionnels_etrangers.yaml")
                           .read_text(encoding="utf-8"))["pays"]
    cites = {nom: (loi, taux, avance) for nom, loi, taux, _, _, avance, _
             in neutre.module("pages").PAYS_A_COMPTES}
    assert cites == {
        pays["nom"]: (pays["url"], pays["regles"]["cotisation"].get("taux"),
                      pays["regles"]["diviseur"]["taux_anticipe"])
        for pays in fiche.values()}
    page = _clair(neutre.rendre("/methode", {})[1])
    for nom in cites:
        assert nom in page


# -- son habillage ------------------------------------------------------------------

THEME = RACINE / "moteur" / "theme-neutre.css"


def _couleurs(bloc: str) -> dict[str, str]:
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-f]{6})\s*;", bloc))


def _palettes() -> tuple[dict, dict, dict]:
    """Les couleurs d'une page neutre : sur la page, dans les zones sombres, au
    pied — la feuille du site, puis le thème par-dessus, comme l'écran les lit."""
    feuille = (RACINE / "moteur" / "style.css").read_text(encoding="utf-8")
    theme = re.sub(r"/\*.*?\*/", "", THEME.read_text(encoding="utf-8"), flags=re.S).split("}")
    page = (_couleurs(feuille[feuille.index(":root {"):feuille.index(":root[data-taille]")])
            | _couleurs(theme[0]))
    zone = page | _couleurs(
        feuille[feuille.index("header.bandeau, .affiche, .carte-partage"):].split("}")[0]
    ) | _couleurs(theme[1])
    pied = (page | _couleurs(re.search(r"\nfooter \{.*?\}", feuille, re.S).group(0))
            | _couleurs(theme[2]))
    return page, zone, pied


def test_le_theme_neutre_ne_garde_aucune_couleur_du_parti():
    """Le pétrole, le turquoise et le safran sont au parti : le thème redéfinit
    chaque variable qui les porte, et rien qui n'existe pas dans la feuille."""
    feuille = (RACINE / "moteur" / "style.css").read_text(encoding="utf-8")
    du_parti = {"#003340", "#00242e", "#0a5a62", "#05c1ad", "#e9c53d", "#00695f", "#0f6f72",
                "#0a3f4c", "#1d5664", "#0a4a57"}
    for nom, palette in zip(("page", "zone", "pied"), _palettes()):
        gardees = {cle: couleur for cle, couleur in palette.items() if couleur in du_parti}
        assert not gardees, (nom, gardees)
    for variable in re.findall(r"--([\w-]+):", THEME.read_text(encoding="utf-8")):
        assert f"--{variable}:" in feuille, variable
    assert module("edition").EDITIONS["neutre"]["theme"]["barre"] in _palettes()[0].values()


def test_le_theme_neutre_se_lit():
    """Les planchers de contraste des pages du parti (WCAG 1.4.3 et 1.4.11)."""
    page, zone, pied = _palettes()
    texte, composant = test_web.CONTRASTE_TEXTE, test_web.CONTRASTE_COMPOSANT
    for palette, fonds, ecrits, plancher in (
            (page, ("fond", "fond-carte", "fond-appui", "surlignage", "info-fond", "alerte-fond"),
             ("texte", "texte-doux", "lien", "accent", "alerte"), texte),
            (page, ("fond", "fond-carte", "fond-appui"), ("texte-tres-doux", "or-texte"), texte),
            (page, ("or",), ("sur-or",), texte),
            (page, ("safran", "turquoise"), ("petrole", "petrole-fonce"), texte),
            (page, ("fond", "fond-carte"), ("trait-champ", "focus"), composant),
            (zone, ("fond", "fond-carte", "fond-appui", "lueur"),
             ("texte", "texte-doux", "lien", "accent", "or-texte"), texte),
            (zone, ("or",), ("sur-or",), texte),
            (zone, ("fond", "fond-carte"), ("trait-champ", "focus"), composant),
            (pied, ("petrole-fonce",), ("texte", "lien", "safran"), texte)):
        for fond in fonds:
            for ecrit in ecrits:
                mesure = test_web._contraste(palette[ecrit], palette[fond])
                assert mesure >= plancher, f"--{ecrit} sur --{fond} : {mesure:.2f}:1"


def test_une_page_du_parti_ne_porte_rien_du_theme_neutre():
    """Le thème est dans l'en-tête des seules pages neutres."""
    neutres = construire_pages.coquille("/cout", "<p>corps</p>", "D.", edition="neutre")
    du_parti = construire_pages.coquille("/cout", "<p>corps</p>", "D.")
    assert ':root[data-edition="neutre"]' in neutres and "#26323f" in neutres
    assert "data-edition" not in du_parti and "#26323f" not in du_parti
    assert "jost-latin.woff2\" as=" in du_parti and "jost-latin.woff2\" as=" not in neutres
