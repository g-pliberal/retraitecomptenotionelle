#!/usr/bin/env python3
"""Fabrique les pages du site, toutes faites (action 174), dans ses deux éditions.

    python scripts/construire_pages.py             # écrit les pages
    python scripts/construire_pages.py --verifier  # n'écrit rien : échoue si l'une est périmée

Le problème qu'il traite
------------------------

Le serveur ne voit pas ce qui suit un ``#`` : les neuf pages du site n'étaient
qu'une, ``index.html``, qui choisissait la sienne une fois ses scripts chargés,
le paquet de données reçu et le moteur prêt — huit secondes sur un téléphone, à
Lighthouse, avant que rien ne s'affiche. Chaque page a désormais son adresse
(``cout/``, ``simuler/``…) et, dans son dossier, un ``index.html`` qui porte
déjà son contenu : le serveur l'envoie tel quel, il s'affiche avec la feuille
de style et les polices, et se lit sans un octet de script. Tout serveur
statique le sert à ``…/cout/`` sans réglage, ce que la copie du site du parti
exige (``proposition/docs/integration-partiliberalfrancais.md``).

Ce qu'il écrit
--------------

* **Deux éditions** d'un même site (``moteur/js/edition.js``, action 200) :
  celle du parti, à la racine, dix pages et leur plan ; la neutre, dans
  ``neutre/``, huit pages qui s'ouvrent sur le simulateur, comparent trois
  systèmes et ne montrent aucune proposition. Le nom, la marque, les couleurs,
  les pages et l'adresse sont ceux de l'édition : ce script n'en nomme aucun, et
  une ligne du gabarit dont l'édition n'a pas la matière — une adresse
  canonique, un aperçu de partage — ne s'écrit pas.
* **Chaque page** dans son dossier, celle d'accueil à la racine de l'édition.
  Elle est le gabarit ``moteur/page.html`` — le titre de l'onglet, la
  description, l'adresse canonique de la copie du parti, l'aperçu de partage
  (``og:``), le bandeau, le pied, le routeur — autour du rendu de la page pour
  ses réglages par défaut, celui que ``rendre`` de ``moteur/js/pages.js``
  écrirait. Le rendu vient de node, par ``retraite_notionnelle.web.site`` : rien
  n'est écrit ici qu'ailleurs on lirait autrement.
* **Les tracés, deux fois.** Coût et Droits non cotisés dessinent leurs
  graphiques à la largeur de la colonne, que le serveur ne connaît pas, et les
  deux schémas de Sankey d'une carte vont de front au large. La page est donc
  rendue pour une colonne de téléphone et pour une colonne de portable, le gabarit marquant
  chaque tracé pour qu'on le retrouve (``marquerLesTraces``), et les deux
  rendus sont fusionnés : tout ce qui n'est pas un tracé doit être identique, et
  chaque tracé est écrit pour les deux écrans, ``variante-etroite`` et
  ``variante-large``, dont la feuille de style montre un seul.
* **Le style de la page**, en tête : les règles de ``moteur/style.css`` qui
  peuvent la toucher (``scripts/feuille_de_page.py``). La page se peint sans
  attendre la feuille entière, qui suit sans retenir l'affichage.
* **Le plan du site**, ``sitemap.xml``, qui liste les adresses de la copie du
  parti : celles que les moteurs de recherche retiennent. L'édition neutre n'a
  pas d'adresse à elle, donc pas de plan, et demande à ne pas être référencée.

Ce qui les rafraîchit
---------------------

``regenerer.py`` les refait après le paquet et les mesures de l'accueil, dont
le rendu lit les chiffres ; ``tests/test_pages_en_dossier.py`` refuse celles
qui sont périmées, et ``.gitattributes`` les déclare fabriquées. On retouche le
gabarit, jamais une page.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.web.site import Donnee, site  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feuille_de_page import feuille_de_la_page, jetons  # noqa: E402

GABARIT = RACINE / "moteur" / "page.html"
#: La feuille de style, dont chaque page porte en tête ce qui peut la toucher.
FEUILLE = RACINE / "moteur" / "style.css"
#: Le routeur, qui pose des classes à l'ouverture : leurs règles sont du style de
#: la page.
ROUTEUR = RACINE / "moteur" / "js" / "routeur.js"

#: Ce que la page porte en tête, pour qui voudrait la retoucher à la main.
MENTION = ("<!-- Page fabriquée par scripts/construire_pages.py, depuis moteur/page.html : "
           "ne la retouchez pas, refaites-la. -->")

SITEMAP = "sitemap.xml"

#: Les éditions que ce script fabrique (``moteur/js/edition.js``, action 200,
#: étape 4) : celle du parti, à la racine du site, et la neutre, dans son dossier.
EDITIONS = ("parti", "neutre")
#: Celle que lit une fonction à qui l'on n'en nomme aucune.
EDITION = EDITIONS[0]


def edition_du_site(edition: str = EDITION) -> Donnee:
    """Ce que le site dit de lui-même dans cette édition."""
    return site(edition).module("edition").EDITION


def _echapper(texte: str) -> str:
    """Un texte pour un attribut entre guillemets ou pour le corps d'une balise."""
    return html.escape(texte, quote=False).replace('"', "&quot;")


# -- la fusion des deux rendus ----------------------------------------------------

_MARQUE = re.compile(r"<!--(/?)trace-->")


def decouper(texte: str) -> list[tuple[str, str]]:
    """Un rendu marqué, coupé en morceaux qui alternent : du texte, un tracé, du
    texte… Les marques d'un tracé imbriqué dans un autre — le couple de schémas
    de front et ses deux Sankey — sont ôtées : seul compte le niveau de la page."""
    morceaux: list[tuple[str, str]] = []
    fragments: list[str] = []
    profondeur = 0
    dernier = 0
    for marque in _MARQUE.finditer(texte):
        fragments.append(texte[dernier:marque.start()])
        dernier = marque.end()
        ouvre = marque.group(1) == ""
        if profondeur == 0:
            if not ouvre:
                raise ValueError("une marque de fin de tracé sans début")
            morceaux.append(("texte", "".join(fragments)))
            fragments, profondeur = [], 1
        elif ouvre:
            profondeur += 1
        else:
            profondeur -= 1
            if profondeur == 0:
                morceaux.append(("trace", "".join(fragments)))
                fragments = []
    if profondeur:
        raise ValueError("une marque de début de tracé jamais fermée")
    morceaux.append(("texte", "".join(fragments) + texte[dernier:]))
    return morceaux


def _extrait(texte: str, autre: str) -> str:
    """Où deux textes cessent de se ressembler, pour le message d'une erreur."""
    i = 0
    while i < min(len(texte), len(autre)) and texte[i] == autre[i]:
        i += 1
    return f"…{texte[max(0, i - 40):i + 60]!r} ≠ …{autre[max(0, i - 40):i + 60]!r}"


def fusionner(etroit: str, large: str) -> str:
    """Les deux rendus d'une page, un pour une colonne de téléphone et un pour une
    colonne de portable, en un seul HTML : tout ce qui n'est pas un tracé est le même aux
    deux écrans, et chaque tracé est écrit deux fois, que la feuille de style
    départage. Un tracé que les deux écrans dessinent pareil n'est écrit qu'une
    fois. Une page dont les deux rendus ne s'accordent pas hors des tracés
    mentirait à l'un des écrans : la fusion le refuse."""
    a, b = decouper(etroit), decouper(large)
    if len(a) != len(b):
        raise ValueError(f"les deux rendus n'ont pas les mêmes tracés ({len(a) // 2} contre "
                         f"{len(b) // 2})")
    sortie = []
    for (genre, dedans), (_, ailleurs) in zip(a, b):
        if genre == "texte":
            if dedans != ailleurs:
                raise ValueError("hors des tracés, les deux rendus diffèrent : "
                                 + _extrait(dedans, ailleurs))
            sortie.append(dedans)
        elif dedans == ailleurs:
            sortie.append(dedans)
        else:
            sortie.append(f'<div class="variante-etroite">{dedans}</div>'
                          f'<div class="variante-large">{ailleurs}</div>')
    return "".join(sortie)


def _fin_du_bloc(texte: str, debut: int) -> int:
    """L'indice qui suit le ``</div>`` fermant le ``<div>`` ouvert à ``debut``."""
    profondeur = 0
    for balise in re.finditer(r"<div[\s>]|</div>", texte[debut:]):
        profondeur += 1 if balise.group(0).startswith("<div") else -1
        if profondeur == 0:
            return debut + balise.end()
    raise ValueError("un <div> jamais fermé")


def sans_variantes(page: str, variante: str) -> str:
    """Ce que la page serait pour un seul écran, ``etroite`` ou ``large`` : la
    variante gardée sans son enveloppe, l'autre ôtée. C'est le rendu de cet écran."""
    sortie, position = [], 0
    ouverture = re.compile(r'<div class="variante-(etroite|large)">')
    while (trouve := ouverture.search(page, position)):
        sortie.append(page[position:trouve.start()])
        fin = _fin_du_bloc(page, trouve.start())
        if trouve.group(1) == variante:
            sortie.append(page[trouve.end():fin - len("</div>")])
        position = fin
    sortie.append(page[position:])
    return "".join(sortie)


# -- les pages --------------------------------------------------------------------


def rendu_des_deux_ecrans(route: str, edition: str = EDITION) -> str:
    """Le corps d'une page pour ses réglages par défaut, tracés écrits pour les
    deux écrans."""
    g, rendre = site(edition).module("gabarit"), site(edition).rendre
    g.marquerLesTraces(True)
    try:
        etroit = rendre(route, {}, g.ECRAN_ETROIT_PRERENDU)[1]
        large = rendre(route, {}, g.COLONNE_LARGE_PRERENDUE)[1]
    finally:
        g.marquerLesTraces(False)
    try:
        return fusionner(etroit, large)
    except ValueError as erreur:
        raise ValueError(f"{route} : {erreur}") from None


def _sans_commentaires(texte: str) -> str:
    """Le gabarit documente ses choix en commentaires ; la page servie n'en porte
    pas, que sa mention."""
    sans = re.sub(r"<!--.*?-->\n?", "", texte, flags=re.S)
    return sans.replace("<!doctype html>\n", f"<!doctype html>\n{MENTION}\n", 1)


_CHAMP = re.compile(r"\{\{(\w+)\}\}")


def _remplir(gabarit: str, valeurs: dict[str, str | None]) -> str:
    """Le gabarit, chaque champ à sa valeur. Un champ que le générateur ne remplit
    pas est une erreur (KeyError) ; une ligne dont un champ est ``None`` ne
    s'écrit pas : l'édition n'a pas ce qu'elle dirait. Ce qu'on insère n'est pas
    relu."""
    lignes = [ligne for ligne in gabarit.splitlines(keepends=True)
              if all(valeurs[champ] is not None for champ in _CHAMP.findall(ligne))]
    return _CHAMP.sub(lambda m: valeurs[m.group(1)], "".join(lignes))


def coquille(route: str, contenu: str, description: str, gabarit: str | None = None,
             edition: str = EDITION) -> str:
    """Le gabarit d'une page autour de son contenu, à l'identité de l'édition."""
    g = site(edition).module("gabarit")
    identite = edition_du_site(edition)
    gabarit = GABARIT.read_text(encoding="utf-8") if gabarit is None else gabarit
    titre = (identite.titreDeLAccueil if route == g.ACCUEIL
             else f"{site(edition).module('pages').TITRES[route]} — {identite.suffixeDuTitre}")
    adresse, apercu = identite.adresse, identite.apercu
    valeurs = {
        # Les pages à la racine ne nomment pas leur édition : c'est celle que le
        # site sert sans rien dire (`edition.js`).
        "edition": f' data-edition="{identite.cle}"' if identite.dossier else "",
        "titre": _echapper(titre),
        "description": _echapper(description),
        "robots": None if identite.indexable else "noindex",
        "canonique": adresse and f"{adresse}{g.dossierDe(route)}",
        "nom_du_site": _echapper(identite.nom),
        "image_apercu": apercu and f"{adresse}{apercu.image}",
        "largeur_apercu": apercu and str(apercu.largeur),
        "hauteur_apercu": apercu and str(apercu.hauteur),
        "texte_apercu": apercu and _echapper(apercu.texte),
        "carte": "summary_large_image" if apercu else "summary",
        "couleur_barre": identite.theme.barre,
        "police_titres": (identite.theme.policeDesTitres
                          and g.racineDe(route) + identite.theme.policeDesTitres),
        "racine": g.racineDe(route),
        "route": route,
        "entete": g.entete(route),
        "contenu": contenu,
        "pied": g.pied(),
        "affichage": g.panneauAffichage(),
        # Le style vient en dernier : il se choisit sur la page écrite.
        "style": "{{style}}",
    }
    ecrite = _remplir(_sans_commentaires(gabarit), valeurs)
    presents = jetons(ecrite, ROUTEUR.read_text(encoding="utf-8"))
    style = feuille_de_la_page(FEUILLE.read_text(encoding="utf-8"), presents, valeurs["racine"])
    if identite.theme.feuille:
        # Ses variables l'emportent par leur sélecteur, qui nomme l'édition : la
        # feuille entière, qui arrive ensuite, ne les défait pas.
        style += feuille_de_la_page((RACINE / identite.theme.feuille).read_text(encoding="utf-8"),
                                    presents, valeurs["racine"])
    return ecrite.replace("<style>{{style}}</style>", f"<style>\n{style}</style>", 1)


def page(route: str, gabarit: str | None = None, edition: str = EDITION) -> str:
    """La page toute faite d'une route : le gabarit autour de son rendu."""
    contenu = rendu_des_deux_ecrans(route, edition)
    site(edition).module("gabarit").poserOptions("")
    description = site(edition).module("pages").DESCRIPTIONS[route]
    return coquille(route, contenu, description, gabarit, edition)


def plan_du_site(edition: str = EDITION) -> str:
    """``sitemap.xml`` : les adresses d'une édition, sous celle qui fait foi."""
    g, adresse = site(edition).module("gabarit"), edition_du_site(edition).adresse
    adresses = [f"{adresse}{g.dossierDe(route)}" for route in g.PAGES]
    lignes = "".join(f"  <url><loc>{adresse}</loc></url>\n" for adresse in adresses)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{lignes}</urlset>\n")


def chemins(edition: str = EDITION) -> list[str]:
    """Les fichiers d'une édition, depuis la racine du site servi : son accueil
    d'abord, ses pages dans l'ordre du bandeau, puis son plan si elle a une adresse."""
    g, identite = site(edition).module("gabarit"), edition_du_site(edition)
    fichiers = [f"{g.dossierDe(route)}index.html" for route in g.PAGES]
    return [identite.dossier + fichier
            for fichier in (*fichiers, *([SITEMAP] if identite.adresse else []))]


def attendues_de(edition: str) -> dict[str, str]:
    """Les fichiers d'une édition : chemin relatif à la racine, puis contenu."""
    gabarit = GABARIT.read_text(encoding="utf-8")
    contenus = [page(route, gabarit, edition) for route in site(edition).module("gabarit").PAGES]
    if edition_du_site(edition).adresse:
        contenus.append(plan_du_site(edition))
    return dict(zip(chemins(edition), contenus, strict=True))


def attendues() -> dict[str, str]:
    """Les fichiers que le dépôt doit porter, ceux des deux éditions : chacune
    dans son processus node, les deux de front."""
    with ThreadPoolExecutor(max_workers=len(EDITIONS)) as fils:
        faites = list(fils.map(attendues_de, EDITIONS))
    return {chemin: contenu for fichiers in faites for chemin, contenu in fichiers.items()}


def perimees(voulues: dict[str, str] | None = None) -> list[str]:
    """Les fichiers dont le contenu manque ou n'est pas celui que le script écrirait."""
    voulues = attendues() if voulues is None else voulues
    perimees = []
    for chemin, contenu in voulues.items():
        fichier = RACINE / chemin
        if not fichier.is_file() or fichier.read_text(encoding="utf-8") != contenu:
            perimees.append(chemin)
    return perimees


def ecrire() -> list[str]:
    """Écrit les fichiers périmés ; rend leurs chemins."""
    voulues = attendues()
    faites = []
    for chemin in perimees(voulues):
        fichier = RACINE / chemin
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(voulues[chemin], encoding="utf-8", newline="\n")
        faites.append(chemin)
    return faites


def main() -> int:
    analyse = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyse.add_argument("--verifier", action="store_true",
                         help="n'écrit rien : échoue si une page est périmée")
    arguments = analyse.parse_args()
    if arguments.verifier:
        peri = perimees()
        for chemin in peri:
            print(f"périmée : {chemin} — python scripts/construire_pages.py", file=sys.stderr)
        return 1 if peri else 0
    faites = ecrire()
    print(f"{len(faites)} fichier(s) écrit(s)" + (f" : {', '.join(faites)}" if faites else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
