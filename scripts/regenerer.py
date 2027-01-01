#!/usr/bin/env python3
"""Régénère tout ce qu'un script fabrique, dans l'ordre où les fichiers se lisent.

    python scripts/regenerer.py              # réécrit tout, et dit ce que chaque étape a pris
    python scripts/regenerer.py --verifier   # n'écrit rien : dit tout ce qui est périmé
    python scripts/regenerer.py --prose      # le tableau de bord et les chiffres ancrés seuls
    python scripts/regenerer.py --legers     # ce qui se refait en quelques secondes, sans calcul
    python scripts/regenerer.py --etapes     # les étapes, sans rien lancer

POURQUOI
--------
Un changement du modèle déplace une dizaine de fichiers fabriqués : l'inventaire,
le paquet du site, les témoins, le chiffrage, les tableaux du README, le tableau
de bord, les chiffres ancrés de la prose. Chacun a son script, et ils se lisent
les uns les autres : les témoins de pages rendent le site avec le paquet, le
tableau de bord compte les témoins, les chiffres ancrés sondent tout le reste.
C'étaient sept ou huit commandes dans un ordre à retenir, et en oublier une
coûtait un passage de la suite complète, qui la trouvait périmée huit minutes
plus tard (action 132). Ce script les lance toutes, dans l'ordre, et
``--verifier`` les passe TOUTES en revue au lieu de s'arrêter à la première.

L'ORDRE
-------
Trois temps. L'inventaire d'abord, que tout lit, et le document des régimes qui
en sort. Puis, en même temps, trois branches qui ne se lisent pas : le paquet
suivi des tableaux du README, que le pont calcule sur lui, et des témoins, qui
rendent le site avec lui ; le chiffrage ; les cliquets. Enfin le tableau de
bord, qui compte les témoins et les tests, et les chiffres ancrés, qui sondent
tout. Les trois branches du milieu prennent ensemble le temps de la plus longue,
le paquet et les témoins, une minute et demie, au lieu de deux et quart ;
``--sequentiel`` les enchaîne. Les chiffres ancrés, qui prenaient trois minutes,
en prennent moins d'une quand le modèle a bougé, et un quart sinon : leurs
calculs lourds se font en parallèle et se gardent sur le disque
(``mesures_prose.py`` ; feuille de route, action 135).

LES CALCULS LOURDS N'ATTENDENT PAS LEUR ÉTAPE. Un changement du modèle vide la
mémoire des calculs (``retraite_notionnelle/memoire.py``), et une vingtaine de
coûts et d'études se refont, sept minutes d'un cœur, dont aucun ne lit ce que
les étapes écrivent. Le paquet et l'accueil font les leurs ensemble
(``memoire.d_avance``) ; dès le début, à basse priorité, sur les cœurs que les
étapes laissent, l'accueil se joue à blanc, et la prose fait ses seuls calculs
(:func:`calculs_d_avance`) : chacun, à son tour, relit ce qui est fait.

UNE ÉTAPE INCHANGÉE NE SE RELANCE PAS. Le paquet, les témoins, le chiffrage
et les chiffres ancrés gardent, à la fin d'une régénération, l'empreinte de ce
qu'ils lisent et écrivent (``retraite_notionnelle/fabrique.py``) : une
retouche du site ne refait ni le paquet ni le chiffrage, et ``--verifier``,
juste après une régénération, ne refait rien. ``FABRIQUE_SANS_MEMOIRE=1``
relance tout.

LES PETITS CHIFFRES D'ABORD. Un poids de fichier, un décompte, le tableau de
bord et les pages toutes faites se refont en quelques secondes, sans le modèle
(``--legers``). GitHub les refait avant de jouer la suite : s'ils étaient seuls
périmés — quatre fois sur dix quand la fabrique refaisait un fichier, en
décembre 2026 —, la suite a joué l'arbre qui se publie, et n'a pas à rejouer.

Le contrôle de conservation (``conservation.py``) vient à la fin, et ne fait
que contrôler : refiger sa référence est un geste délibéré, qui se dit dans le
commit (``--figer``, et ``--accepter-les-pertes`` pour un récit réécrit exprès).
Ce que les témoins ont bougé se lit ensuite par ``scripts/resumer_temoins.py``.
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from retraite_notionnelle import fabrique, memoire

RACINE = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Etape:
    """Un script de fabrication, et ce qu'il écrit."""

    nom: str
    #: Son chemin, de la racine du dépôt.
    script: str
    #: Ses arguments pour écrire, et pour vérifier sans rien écrire.
    ecrire: tuple[str, ...]
    verifier: tuple[str, ...]
    ecrit: str


INVENTAIRE = Etape("inventaire", "scripts/construire_inventaire.py", (), ("--verifier",),
                   "data/reference/regimes/inventaire.yaml")
REGIMES = Etape("régimes", "scripts/construire_regimes_md.py", (), ("--verifier",),
                "docs/regimes.md")
PAQUET = Etape("paquet", "scripts/construire_donnees.py", (), ("--verifier",),
               "moteur/donnees.json, data/derive/equilibre.json, "
               "data/derive/agregats.json, data/derive/calibrations_mortalite.json")
#: Ce que l'accueil cite, que le modèle refait (action 163) : avant les
#: témoins, qui rendent l'accueil.
ACCUEIL = Etape("accueil", "proposition/scripts/mesures_accueil.py", (), ("--verifier",),
                "moteur/js/pages.js (MESURES_BLOCAGES)")
TEMOINS = Etape("témoins", "scripts/construire_temoins.py", (), ("--verifier",),
                "tests/temoins/simulations.json, tests/temoins/pages.json, "
                "tests/temoins/servis.json, tests/temoins/sorties.json, "
                "tests/temoins/valeurs.json, tests/temoins/droit.json")
#: Les neuf pages du site, toutes faites (action 174) : le gabarit
#: ``moteur/page.html`` autour du rendu de chacune pour ses réglages par défaut,
#: et le plan du site. Elles lisent le paquet et les mesures de l'accueil, comme
#: les témoins : après eux.
PAGES = Etape("pages", "scripts/construire_pages.py", (), ("--verifier",),
              "index.html, simuler/index.html, cout/index.html, risque/index.html, "
              "partager/index.html, saviez-vous/index.html, regimes/index.html, "
              "cas-types/index.html, "
              "avantages/index.html, methode/index.html, sitemap.xml, "
              "neutre/index.html, neutre/cout/index.html, neutre/risque/index.html, "
              "neutre/saviez-vous/index.html, neutre/regimes/index.html, "
              "neutre/cas-types/index.html, neutre/avantages/index.html, "
              "neutre/methode/index.html")
CHIFFRAGE = Etape("chiffrage", "proposition/scripts/chiffrage_plf.py", (), ("--verifier",),
                  "proposition/docs/chiffrage_plf.md, proposition/docs/chiffrage_plf.csv")
TABLEAUX = Etape("tableaux", "scripts/construire_tableaux_md.py", (), ("--verifier",),
                 "les blocs produits du README")
TABLEAU_DE_BORD = Etape("tableau de bord", "scripts/tableau_de_bord.py", (), ("--verifier",),
                        "docs/etat.md")
PROSE = Etape("prose", "scripts/verifier_prose.py", ("--corriger",), (),
              "les chiffres ancrés des documents")
#: Les bornes des cliquets du droit daté, abaissées à leur compte du jour
#: (geste 7 du diagnostic de la suite du 2 décembre 2026).
CLIQUETS = Etape("cliquets", "scripts/abaisser_cliquets.py", (), ("--verifier",),
                 "tests/test_cliquets_du_droit_date.py et "
                 "tests/cliquets_du_droit_date/par_regime.yaml (les bornes qui baissent)")
CONSERVATION = Etape("conservation", "scripts/conservation.py", (), (),
                     "rien : un contrôle")

#: Les trois temps : chacun est une liste de branches, et une branche une suite
#: d'étapes. Les branches d'un même temps ne se lisent pas l'une l'autre : les
#: tableaux, que le pont calcule sur ``moteur/donnees.json``, suivent le paquet
#: (action 194), quand le chiffrage calcule sur les sources.
TEMPS: tuple[tuple[tuple[Etape, ...], ...], ...] = (
    ((INVENTAIRE, REGIMES),),
    ((PAQUET, TABLEAUX, ACCUEIL, TEMOINS), (CHIFFRAGE,), (CLIQUETS,)),
    ((PAGES, TABLEAU_DE_BORD, PROSE, CONSERVATION),),
)
#: Les chiffres ancrés qui se lisent, un poids, un décompte. Sous un nom à eux :
#: le contrôle entier de la prose reste à passer.
PETITS_CHIFFRES = Etape("petits chiffres", "scripts/verifier_prose.py", ("--legers",), (),
                        "les chiffres ancrés qui se lisent sans rien calculer")
#: Ce que ``--legers`` relance : ce qui se refait en quelques secondes.
TEMPS_LEGERS: tuple[tuple[tuple[Etape, ...], ...], ...] = (
    ((INVENTAIRE, REGIMES),),
    ((TABLEAUX,), (CLIQUETS,), (PAGES,)),
    ((TABLEAU_DE_BORD, PETITS_CHIFFRES),),
)
#: Ce que ``--prose`` relance : ce qui ne lit que les documents et les registres.
TEMPS_PROSE: tuple[tuple[tuple[Etape, ...], ...], ...] = (
    ((TABLEAU_DE_BORD, PROSE, CONSERVATION),),
)


#: Les étapes qui se jouent à blanc dès le début quand la mémoire des calculs
#: est vide, leur priorité (``nice``) et leurs arguments : l'accueil, que les
#: témoins attendent, avant la prose, qui vient la dernière, et n'y fait que ses
#: calculs lourds.
A_BLANC = ((ACCUEIL, 5, ACCUEIL.verifier), (PROSE, 10, ("--calculs",)))


def etapes(temps=TEMPS) -> list[Etape]:
    """Les étapes, dans l'ordre où une exécution sans parallélisme les lance."""
    return [etape for branches in temps for branche in branches for etape in branche]


@dataclass
class Issue:
    etape: Etape
    code: int
    duree: float
    sortie: str
    #: Vraie quand le script a réellement tourné, ou que la mémoire l'a
    #: dispensé : seule une telle issue se retient (``fabrique.py``).
    reelle: bool = False


def lancer(etape: Etape, verifier: bool) -> Issue:
    if etape.nom in fabrique.ETAPES and fabrique.a_jour(etape.nom):
        return Issue(etape, 0, 0.0, "inchangé depuis la dernière fabrication", True)
    arguments = etape.verifier if verifier else etape.ecrire
    debut = time.perf_counter()
    fini = subprocess.run([sys.executable, str(RACINE / etape.script),
                           *arguments], cwd=RACINE, capture_output=True, text=True)
    return Issue(etape, fini.returncode, time.perf_counter() - debut,
                 (fini.stdout + fini.stderr).strip(), True)


def branche(suite: tuple[Etape, ...], verifier: bool) -> list[Issue]:
    """Une suite d'étapes, dont chacune lit ce que la précédente écrit : en
    écriture, un échec arrête la branche ; en vérification, chaque étape est
    passée en revue."""
    issues = []
    for etape in suite:
        issue = lancer(etape, verifier)
        issues.append(issue)
        if issue.code and not verifier:
            break
    return issues


def dire(issue: Issue, verifier: bool) -> str:
    etat = ("à jour" if verifier else "fait") if not issue.code else (
        "PÉRIMÉ" if verifier else "ÉCHEC")
    ligne = f"{issue.etape.nom:<16} {issue.duree:6.1f} s  {etat}"
    if issue.code or not verifier:
        detail = issue.sortie.splitlines()
        if detail:
            montrees = detail if issue.code else detail[-3:]
            ligne += "\n" + "\n".join(f"    {l}" for l in montrees)
    return ligne


def regenerer(temps=TEMPS, verifier: bool = False, sequentiel: bool = False) -> int:
    debut = time.perf_counter()
    echecs = []
    reussies = []
    for branches in temps:
        if sequentiel or len(branches) == 1:
            resultats = [branche(b, verifier) for b in branches]
        else:
            with ThreadPoolExecutor(max_workers=len(branches)) as pool:
                resultats = list(pool.map(lambda b: branche(b, verifier), branches))
        for issues in resultats:
            for issue in issues:
                print(dire(issue, verifier), flush=True)
                if issue.code:
                    echecs.append(issue.etape.nom)
                elif issue.reelle:
                    reussies.append(issue.etape.nom)
        if echecs and not verifier:
            break
    # À la fin seulement : une étape suivante peut encore écrire ce qu'une
    # étape réussie lit, et l'empreinte doit être celle de l'état final.
    for nom in reussies:
        if nom in fabrique.ETAPES:
            fabrique.retenir(nom)
    total = time.perf_counter() - debut
    if echecs:
        quoi = "périmé" if verifier else "en échec"
        print(f"{', '.join(echecs)} : {quoi} ({total:.0f} s)", file=sys.stderr)
        return 1
    print(f"tout est à jour ({total:.0f} s)" if verifier
          else f"tout est régénéré ({total:.0f} s)")
    return 0


@contextmanager
def calculs_d_avance():
    """Le temps d'une régénération à mémoire vide, les étapes d':data:`A_BLANC`
    se jouent sans rien écrire, pour les seuls calculs lourds qu'elles font et
    que la mémoire garde : un calcul ne se fait qu'une fois à la fois, et
    l'étape, à son tour, le relit ou l'attend. Ce qu'elles rendent ne compte
    pas, les fichiers qu'elles lisent se refaisant sous elles, et ce qu'il en
    reste à la fin s'arrête."""
    lancees = []
    if os.name == "posix" and memoire.vide():
        for etape, priorite, arguments in A_BLANC:
            lancees.append(subprocess.Popen(
                ["nice", "-n", str(priorite), sys.executable,
                 str(RACINE / etape.script), *arguments],
                cwd=RACINE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                # Un groupe à lui, que l'on arrête avec ses calculs, et non une
                # session : Linux partage les cœurs entre sessions sans lire
                # la priorité, et celles-ci en prenaient les deux tiers.
                preexec_fn=os.setpgrp))
    try:
        yield
    finally:
        for lancee in lancees:
            if lancee.poll() is None:
                os.killpg(lancee.pid, signal.SIGTERM)
            lancee.wait()


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    analyseur.add_argument("--verifier", action="store_true",
                           help="n'écrit rien ; dit chaque fichier fabriqué périmé")
    analyseur.add_argument("--prose", action="store_true",
                           help="le tableau de bord et les chiffres ancrés seuls, "
                                "quand seuls les documents ou les registres ont changé")
    analyseur.add_argument("--legers", action="store_true",
                           help="ce qui se refait en quelques secondes, sans rien calculer : "
                                "GitHub le passe avant de jouer la suite")
    analyseur.add_argument("--sequentiel", action="store_true",
                           help="enchaîne les branches au lieu de les lancer ensemble")
    analyseur.add_argument("--etapes", action="store_true",
                           help="les étapes et ce qu'elles écrivent, sans rien lancer")
    arguments = analyseur.parse_args(argv)
    temps = (TEMPS_LEGERS if arguments.legers else TEMPS_PROSE if arguments.prose
             else TEMPS)
    if arguments.etapes:
        for rang, branches in enumerate(temps, 1):
            for suite in branches:
                print(f"{rang}. " + " → ".join(
                    f"{e.nom} ({e.script} : {e.ecrit})" for e in suite))
        return 0
    if arguments.prose or arguments.legers or arguments.sequentiel:
        return regenerer(temps, verifier=arguments.verifier, sequentiel=arguments.sequentiel)
    with calculs_d_avance():
        return regenerer(temps, verifier=arguments.verifier)


if __name__ == "__main__":
    raise SystemExit(main())
