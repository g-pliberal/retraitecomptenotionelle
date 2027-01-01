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

import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import pytest

from retraite_notionnelle.web.site import disponible, module, site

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
