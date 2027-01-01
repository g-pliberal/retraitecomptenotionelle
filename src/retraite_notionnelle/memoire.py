"""La mémoire des calculs lourds, sur le disque, sous l'empreinte des sources.

    from retraite_notionnelle import memoire

    cout = memoire.cout(Parametres())                  # le coût de la page Coût
    sans = memoire.cout(Parametres(), comptes=False, assiette=False)
    avantages = memoire.avantages(Parametres())

POURQUOI
--------
Le coût agrégé prend vingt secondes, et la suite des tests faisait cinquante-cinq
calculs du coût ou des avantages, dix-sept minutes en tout : vingt fois le même
coût, celui de la page Coût, dans neuf fichiers et quatre processus, huit fois
le même coût des avantages. Près des deux tiers de ces dix-sept minutes
refaisaient un calcul déjà fait (feuille de route, action 135). Chaque fichier
gardait le sien dans une fixture, et aucun ne pouvait prendre celui d'un autre.

CE QUI SE GARDE, ET SOUS QUOI
-----------------------------
Un calcul se garde sous sa CLÉ — ses paramètres, ses options, ce qu'il ne
tient pas des sources — et sous l'EMPREINTE du modèle : tout ce que git voit
sous ``src/`` et ``data/``, et du portage, par lequel le coût fait simuler sa
grille (:data:`SOURCES`), octet par octet, hors de ce qu'aucun calcul ne lit
(:data:`HORS_DU_MODELE`), des fiches de règles sans leur documentation
(:data:`CHAMPS_DOCUMENTAIRES`), et les versions de Python et de node. Qu'un
de ces fichiers bouge, et tout se refait ; un calcul pendant lequel l'un d'eux
a bougé ne se garde pas. Un calcul écrit hors du modèle, dans un script ou un
test, porte en plus dans sa clé son propre code et celui qu'il importe à côté
de lui (:func:`_code_hors_du_modele`) : une retouche de ``scripts/`` ne refait
que les calculs des scripts qu'elle touche. Un calcul qui lit un fichier hors
des sources — le paquet du dépôt, sur lequel le pont gardé ouvert
calcule — porte de même dans sa clé l'empreinte de son contenu
(``fichiers_lus``), et ne se garde pas si l'un d'eux a bougé pendant qu'il
se faisait. Il se relit d'abord du processus,
puis de ``.cache/calculs/<empreinte>/``, que git ignore, dans le dépôt
principal, que tous ses worktrees partagent (:func:`dossier_commun`) ; les
seize empreintes les plus récentes y restent. Un calcul ne se fait
qu'une fois à la fois : qui le demande pendant qu'un autre processus le fait
attend, puis le relit (:func:`_seul`). Chaque lecture rend un objet neuf, comme
``charger_yaml`` rend une copie : ce qu'un appelant en fait ne touche pas les
autres. ``CALCULS_SANS_MEMOIRE=1`` fait tout recalculer.

LA RÈGLE
--------
La mémoire ne connaît que le modèle INTACT. Un contexte qui en remplace une
fonction s'ouvre sous ``modele_modifie()``, et la mémoire se tait tant qu'il
est ouvert : rien ne s'y lit, rien ne s'y écrit. Un test qui prend
``monkeypatch`` en fait autant (``tests/conftest.py``). Une étude ne remplace
pas de fonction du moteur, que le portage ne verrait pas : sa variante s'écrit
en données, une couche ou un paramètre de la demande au pont (note de décision
0006), et ses contextes — la proposition prospective, le régime unique par
barème — ne remplacent que des fonctions du coût. Et ``cout()`` comme
``avantages()`` construisent elles-mêmes, depuis les paramètres, le simulateur
et les données de leur calcul : venus d'ailleurs, ils pourraient ne pas être
ceux que la clé décrit. Un script qui garde un calcul à lui
(``memoriser_pour``) fait de même.
"""

from __future__ import annotations

import ast
import functools
import hashlib
import multiprocessing
import os
import pickle
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import Executor, ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterable, TypeVar

from .config import RACINE_DONNEES, RACINE_PROJET, Parametres
from .donnees.chargement import instantane
from .pont import version_de_node

T = TypeVar("T")

def dossier_commun(racine: Path) -> Path:
    """``.cache/calculs`` du dépôt principal, que ses worktrees partagent.

    La clé et l'empreinte disent tout d'un calcul : une session neuve, dans
    son worktree, n'a pas à refaire ce qu'une autre a calculé sur les mêmes
    sources. Le 4 octobre 2026, une suite partie d'un worktree neuf refaisait,
    une heure durant, les trente calculs que le dépôt principal gardait déjà
    sous la même empreinte. Hors d'un worktree, c'est le dossier du dépôt.
    """
    propre = racine / ".cache" / "calculs"
    try:
        lien = (racine / ".git").read_text(encoding="utf-8")
    except OSError:              # un dépôt ordinaire : .git est un dossier
        return propre
    if not lien.startswith("gitdir:"):
        return propre
    prive = Path(lien[len("gitdir:"):].strip())
    if not prive.is_absolute():
        prive = racine / prive
    try:
        commun = (prive / (prive / "commondir").read_text(encoding="utf-8").strip()).resolve()
    except OSError:
        return propre
    if commun.name != ".git":    # un dépôt nu : pas de dépôt principal où garder
        return propre
    return commun.parent / ".cache" / "calculs"


#: Où les calculs se gardent : un dossier par empreinte, commun aux worktrees.
DOSSIER = dossier_commun(RACINE_PROJET)
#: Posée, cette variable d'environnement fait tout recalculer, sans rien lire
#: ni écrire.
SANS_MEMOIRE = "CALCULS_SANS_MEMOIRE"
#: Les empreintes gardées, les plus récentes : de quoi aller et venir entre les
#: états du dépôt de plusieurs sessions sans tout refaire. Une quinzaine de
#: mégaoctets chacune, les grilles du coût comprises.
EMPREINTES_GARDEES = 16
#: L'attente la plus longue d'un calcul qu'un autre processus fait : au-delà,
#: on le refait soi-même. La recherche d'âges a pris un quart d'heure sous
#: Windows, la machine chargée de trois suites.
ATTENTE_MAX = 30 * 60
#: Ce dont un calcul du modèle dépend, tel que git le voit : le modèle et ses
#: données, et le portage, par lequel le coût fait simuler sa grille (action
#: 161, étape 5) — son moteur, et la fabrique du paquet du jour, qu'il lit
#: (``pont.paquet_des_donnees``). Les données de la proposition en sont, comme
#: celles du modèle. Ce que git ignore n'en est pas : ``data/brut``,
#: les téléchargements, ne se lit que par les scripts de récupération. Les
#: autres scripts n'en sont plus : un calcul qui y est écrit porte son code dans
#: sa clé (:func:`_code_hors_du_modele`).
SOURCES = ("src", "data", "proposition/data", "moteur/js", "scripts/construire_donnees.py")
#: Ce que git voit sous les sources et qu'aucun calcul gardé ne lit : la veille,
#: les registres, la prose, le catalogue du site, les textes, l'outillage du
#: site et des tests ; et, partout, les consignes de Claude Code
#: (``CLAUDE.md``). Relevé le 10 octobre 2026 sur ce qu'ouvrent les
#: simulations, le coût et les avantages (feuille de route, action 135), et
#: tenu par ``scripts/lectures_du_modele.py``, que ``tests/test_outillage.py``
#: relance : un calcul qui se mettrait à les lire ferait échouer la suite.
HORS_DU_MODELE = (
    "data/reference/legislation/journal_de_veille/",
    "data/reference/legislation/veille.yaml",
    # Le registre de la base de législation de la Cnav, où chaque objet a son
    # sort (action 175).
    "data/reference/legislation/cnav/",
    "data/reference/prose/", "data/reference/site/", "data/reference/textes/",
    "data/reference/referents.yaml", "data/sources.yaml", "data/sources_a_explorer.yaml",
    "src/retraite_notionnelle/web/", "src/retraite_notionnelle/fabrique.py",
    "src/retraite_notionnelle/pytest_parallele.py",
    # Ce que les pages qui agrègent lisent du modèle : fabriqué depuis ses
    # calculs, et qu'aucun ne relit (action 150).
    "data/derive/agregats.json", "src/retraite_notionnelle/donnees/agregats.py",
    # Une mesure publiée que les grilles confrontent, et qu'aucun calcul ne
    # lit (action 137) ; le montant, que l'effet retour lit, en est sorti
    # (action 138, étape 5).
    "data/reference/regimes/minimum_contributif_liquidants.csv",
    # Le patrimoine des personnes décédées, que la reprise sur succession
    # confronte à celui des ménages, et qu'aucun calcul ne lit (action 47).
    "data/reference/macro/patrimoine_defunts.csv",
    # Les espérances que l'INSEE publie sous ses hypothèses basse et haute,
    # contre lesquelles leurs tables se contrôlent, et qu'aucun calcul ne lit
    # (action 138, étape 7).
    "data/reference/mortalite/esperances_vie_variantes.csv",
    # Les pensions de la fonction publique en 2025, stock et flux, que les cas
    # types statutaires confrontent, et qu'aucun calcul ne lit (action 159,
    # étape 4).
    "data/reference/macro/caracteristiques_fonction_publique.csv",
    # Les nouveaux retraités du régime général par type de pension, dont la
    # grille tire la part de l'inapte, écrite en dur dans ``castypes.py``, et
    # qu'aucun calcul ne lit (action 138, étape 7).
    "data/reference/regimes/nouveaux_retraites_cnav.csv",
    # Ce que chaque ministère verse au compte « Pensions », que la page Coût
    # montre par le paquet, et qu'aucun calcul ne lit (action 159, étape 8).
    "data/reference/macro/credits_ministeres.csv",
    "src/retraite_notionnelle/donnees/credits_ministeres.py",
    # Le texte des pages, qu'aucun module du portage que le pont importe
    # n'importe (action 161, étape 5) : ``tests/test_outillage.py`` le tient.
    "moteur/js/pages.js",
    # Le routeur du site, sorti d'``index.html`` (action 174), et l'identité de
    # ses éditions (action 200) : le pont ne les importe pas davantage, et le même
    # fichier de tests le tient.
    "moteur/js/routeur.js", "moteur/js/edition.js",
)

#: Les calculs de ce processus, par leur nom : l'objet picklé, dont chaque
#: lecture tire un objet neuf.
_EN_MEMOIRE: dict[str, bytes] = {}
#: Les remplacements du modèle ouverts : ils valent pour tout le processus.
_MODIFICATIONS = 0
#: La lecture seule, elle, ne vaut que pour le fil qui la demande.
_FIL = threading.local()


def _en_lecture_seule() -> bool:
    return getattr(_FIL, "lecture_seule", 0) > 0


class Absent(Exception):
    """En lecture seule : le calcul n'est pas gardé, et ne se fait pas ici."""


def du_modele(chemin: str) -> bool:
    """Un chemin du dépôt, en barres obliques, est-il de ce que l'empreinte lit ?"""
    return (any(chemin == source or chemin.startswith(f"{source}/") for source in SOURCES)
            and not chemin.startswith(HORS_DU_MODELE)
            and chemin.rsplit("/", 1)[-1] != "CLAUDE.md")


#: Les champs d'une fiche de règles qui la documentent et qu'aucun calcul gardé
#: ne lit : ce qu'elle dit, son état, ses lectures et ses textes à suivre, ses
#: écarts, ses exemples, son histoire. Une fiche ne changeait souvent que là —
#: la date de lecture, l'état — et refaisait toute la mémoire ; l'empreinte les
#: ignore (:func:`_sans_documentation`), et ``scripts/lectures_du_modele.py``,
#: que ``tests/test_outillage.py`` relance, note les champs que les calculs
#: lisent de chaque fiche : un calcul qui en lirait un ferait échouer la suite
#: (feuille de route, action 135).
CHAMPS_DOCUMENTAIRES = (
    "intitule", "etat", "effet", "sources", "approximations", "exemples",
    "referents", "historique", "textes_a_rattacher", "textes_sans_effet",
    "textes_a_relire",
)
_CHAMPS_DOCUMENTAIRES = frozenset(champ.encode() for champ in CHAMPS_DOCUMENTAIRES)


def est_une_fiche(chemin: str) -> bool:
    """Une fiche de la carte des règles, dont l'empreinte ne lit pas la
    documentation (:data:`CHAMPS_DOCUMENTAIRES`)."""
    return (chemin.removeprefix("proposition/").startswith("data/reference/regles/")
            and chemin.endswith(".yaml"))


def _sources() -> list[bytes] | None:
    try:
        listes = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
             "--", *SOURCES], cwd=RACINE_PROJET, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return sorted(chemin for chemin in set(filter(None, listes.split(b"\0")))
                  if du_modele(os.fsdecode(chemin)))


def _sans_documentation(contenu: bytes) -> bytes:
    """Une fiche de règles sans ses champs documentaires, ligne à ligne : une
    clé de premier niveau commence en première colonne, et son bloc court
    jusqu'à la clé suivante (une liste peut s'y écrire en première colonne).
    ``tests/test_outillage.py`` vérifie, fiche par fiche, que le texte qui
    reste se lit comme la fiche privée de ces champs."""
    gardees, sauter = [], False
    for ligne in contenu.splitlines(keepends=True):
        if ligne[:1] not in b" \t\r\n#-":
            cle, deux_points, _ = ligne.partition(b":")
            sauter = bool(deux_points) and cle in _CHAMPS_DOCUMENTAIRES
        if not sauter:
            gardees.append(ligne)
    return b"".join(gardees)


def empreinte() -> str | None:
    """L'empreinte des sources, en un vingtième de seconde ; ``None`` hors d'un
    dépôt git, et rien ne se garde."""
    chemins = _sources()
    if chemins is None:
        return None
    somme = hashlib.sha256(sys.version.encode() + version_de_node())
    for chemin in chemins:
        somme.update(chemin + b"\0")
        try:
            contenu = (RACINE_PROJET / os.fsdecode(chemin)).read_bytes()
        except OSError:          # au registre de git, mais effacé du répertoire
            somme.update(b"-")
            continue
        if est_une_fiche(os.fsdecode(chemin)):
            contenu = _sans_documentation(contenu)
        somme.update(b"+" + len(contenu).to_bytes(8, "little") + contenu)
    return somme.hexdigest()[:24]


def signature() -> str | None:
    """Les sources de l'empreinte telles que le disque les décrit — le chemin,
    la taille et la date de chacune —, sans les lire : de quoi voir, en
    quelques millièmes de seconde, qu'une a bougé (``pont.paquet_des_donnees``),
    sans que le relevé de ce que lisent les calculs gardés
    (``scripts/lectures_du_modele.py``) la compte pour lue. ``None`` hors d'un
    dépôt git."""
    chemins = _sources()
    if chemins is None:
        return None
    somme = hashlib.sha256()
    for chemin in chemins:
        try:
            etat = (RACINE_PROJET / os.fsdecode(chemin)).stat()
        except OSError:          # au registre de git, mais effacé du répertoire
            somme.update(chemin + b"\0-\0")
            continue
        somme.update(chemin + b"\0" + f"{etat.st_size}:{etat.st_mtime_ns}".encode() + b"\0")
    return somme.hexdigest()


def _code_retouche() -> bool:
    """Un fichier Python des sources a-t-il changé depuis que ce processus a
    chargé le modèle ? Son calcul s'est peut-être fait avec l'ancien code, et
    l'empreinte, qui lit le nouveau, le garderait sous un nom qui n'est pas le
    sien."""
    from . import CHARGE_A

    for chemin in _sources() or ():
        if chemin.endswith(b".py"):
            try:
                if (RACINE_PROJET / os.fsdecode(chemin)).stat().st_mtime > CHARGE_A:
                    return True
            except OSError:
                continue
    return False


#: Les modules qu'un fichier importe et les fichiers ``.py`` qu'il nomme, par
#: chemin et signature : un fichier ne s'analyse qu'une fois par processus.
_NOMS: dict[tuple, frozenset[str]] = {}


def _noms_cites(fichier: Path) -> frozenset[str]:
    etat = fichier.stat()
    signature = (fichier, etat.st_mtime_ns, etat.st_size)
    if signature not in _NOMS:
        noms = set()
        for noeud in ast.walk(ast.parse(fichier.read_bytes())):
            if isinstance(noeud, ast.Import):
                noms.update(alias.name.split(".")[0] for alias in noeud.names)
            elif isinstance(noeud, ast.ImportFrom) and not noeud.level and noeud.module:
                noms.add(noeud.module.split(".")[0])
            elif (isinstance(noeud, ast.Constant) and isinstance(noeud.value, str)
                  and noeud.value.endswith(".py")):
                noms.add(Path(noeud.value).stem)
        _NOMS[signature] = frozenset(noms)
    return _NOMS[signature]


def _relatif(fichier: Path) -> str:
    try:
        return fichier.relative_to(RACINE_PROJET.resolve()).as_posix()
    except ValueError:
        return fichier.as_posix()


def _code_hors_du_modele(calcul) -> tuple | None:
    """Le code d'un calcul écrit hors du modèle, que l'empreinte ne lit pas.

    Écrit dans ``src/`` : rien, l'empreinte le couvre. Écrit dans un script ou
    un test : son fichier et, de proche en proche, ceux qu'il importe ou nomme
    (« x.py ») à côté de lui, dans ``scripts/`` ou dans
    ``proposition/scripts/``, chacun avec l'empreinte de son texte. ``None``, et
    le calcul se fait sans mémoire, si ce code ne se lit pas, ou si l'un de ces
    fichiers a changé depuis le chargement du modèle : le code qui tourne n'est
    peut-être plus celui que son texte dit.
    """
    from . import CHARGE_A

    fonction = calcul
    while isinstance(fonction, functools.partial):
        fonction = fonction.func
    fonction = getattr(fonction, "__func__", fonction)
    code = getattr(fonction, "__code__", None) or getattr(
        getattr(type(fonction), "__call__", None), "__code__", None)
    if code is None:
        return None
    fichier = Path(code.co_filename).resolve()
    if fichier.is_relative_to((RACINE_PROJET / "src").resolve()):
        return ()
    scripts = (RACINE_PROJET / "scripts", RACINE_PROJET / "proposition" / "scripts")
    vus: dict[Path, str] = {}
    a_voir = [fichier]
    try:
        while a_voir:
            courant = a_voir.pop()
            if courant in vus:
                continue
            if courant.stat().st_mtime > CHARGE_A:
                return None
            vus[courant] = hashlib.sha256(courant.read_bytes()).hexdigest()[:16]
            for cite in _noms_cites(courant):
                for dossier in (courant.parent, *scripts):
                    voisin = dossier / f"{cite}.py"
                    if voisin.is_file():
                        a_voir.append(voisin.resolve())
    except (OSError, SyntaxError, ValueError):
        return None
    return tuple(sorted((_relatif(f), somme) for f, somme in vus.items()))


def _empreintes_des_fichiers(fichiers) -> tuple[tuple[str, str], ...]:
    """Chacun de ces fichiers, lus hors des sources, et l'empreinte de son
    contenu, « - » s'il ne se lit pas : deux centièmes de seconde pour les six
    mégaoctets du paquet du dépôt."""
    empreintes = []
    for fichier in fichiers:
        fichier = Path(fichier).resolve()
        try:
            somme = hashlib.sha256(fichier.read_bytes()).hexdigest()[:16]
        except OSError:
            somme = "-"
        empreintes.append((_relatif(fichier), somme))
    return tuple(empreintes)


def nom(cle: tuple) -> str:
    """Le nom de fichier d'une clé : son genre, lisible, et l'empreinte de sa
    représentation, qui doit être complète — des valeurs simples, des
    dataclasses comme ``Parametres``, jamais un objet qui s'écrit par son
    adresse."""
    return f"{cle[0]}-{hashlib.sha256(repr(cle).encode()).hexdigest()[:16]}"


def _active() -> bool:
    return not _MODIFICATIONS and not os.environ.get(SANS_MEMOIRE)


def modele_intact() -> bool:
    """Aucun remplacement d'une fonction du modèle n'est ouvert
    (:func:`modele_modifie`, que ``monkeypatch`` ouvre dans les tests) : la
    façade des tests, qui ne sait pas le transmettre au portage, refuse de
    servir sinon (``tests/facade.py``)."""
    return not _MODIFICATIONS


def vide() -> bool:
    """La mémoire sert, et ne garde rien sous l'empreinte du jour : le modèle
    vient de changer, et tout se recalcule."""
    empreinte_ = empreinte() if _active() else None
    return empreinte_ is not None and not any((DOSSIER / empreinte_).glob("*.pickle"))


def _relire(empreinte_: str | None, nom_: str) -> bytes | None:
    if empreinte_ is None:
        return None
    try:
        return (DOSSIER / empreinte_ / f"{nom_}.pickle").read_bytes()
    except OSError:
        return None


def _garder(empreinte_: str | None, nom_: str, donnees: bytes) -> None:
    """Garde un calcul sous l'empreinte d'avant lui, si c'est encore celle des
    sources et que le code chargé est le leur ; efface les empreintes les plus
    anciennes."""
    if empreinte_ is None or empreinte() != empreinte_ or _code_retouche():
        return
    dossier = DOSSIER / empreinte_
    try:
        dossier.mkdir(parents=True, exist_ok=True)
        provisoire = dossier / f".{nom_}.{os.getpid()}"
        provisoire.write_bytes(donnees)
        os.replace(provisoire, dossier / f"{nom_}.pickle")
        anciens = sorted((d for d in DOSSIER.iterdir() if d.is_dir() and d != dossier),
                         key=lambda d: d.stat().st_mtime, reverse=True)
        for ancien in anciens[EMPREINTES_GARDEES - 1:]:
            shutil.rmtree(ancien, ignore_errors=True)
    except OSError as souci:     # la mémoire n'est qu'un raccourci
        print(f"memoire : {nom_} non gardé ({souci})", file=sys.stderr)


def memoriser(cle: tuple, calcul: Callable[[], T], fichiers_lus: tuple = ()) -> T:
    """``calcul()``, fait une fois : relu du processus, puis du disque, tant que
    les sources ne bougent pas.

    ``cle`` dit tout ce dont le calcul dépend hors des sources, en commençant
    par son genre (``("cout", parametres, …)``) ; deux calculs qui ne font pas
    la même chose ne partagent jamais une clé. Un calcul écrit hors du modèle y
    ajoute son code (:func:`_code_hors_du_modele`), et l'empreinte des
    ``fichiers_lus`` hors des sources (:func:`_empreintes_des_fichiers`) : si
    l'un d'eux bouge pendant le calcul, celui-ci se rend sans se garder. Un
    objet que pickle ne sait pas écrire se rend de même.
    """
    code = _code_hors_du_modele(calcul) if _active() else None
    if code is None:
        if _en_lecture_seule():
            raise Absent(cle[0])
        return calcul()
    if code:
        cle = (*cle, ("code", code))
    lus = _empreintes_des_fichiers(fichiers_lus)
    if lus:
        cle = (*cle, ("fichiers_lus", lus))
    nom_ = nom(cle)
    if nom_ in _EN_MEMOIRE:
        return pickle.loads(_EN_MEMOIRE[nom_])
    empreinte_ = empreinte()
    trouve, objet = _lire(empreinte_, nom_)
    if trouve:
        return objet
    if _en_lecture_seule():
        raise Absent(nom_)
    with _seul(empreinte_, nom_):
        # Un autre l'a peut-être fait pendant qu'on attendait.
        trouve, objet = _lire(empreinte_, nom_)
        if trouve:
            return objet
        with instantane():
            objet = calcul()
        if _empreintes_des_fichiers(fichiers_lus) != lus:
            return objet         # un fichier lu a bougé pendant le calcul
        try:
            donnees = pickle.dumps(objet, protocol=pickle.HIGHEST_PROTOCOL)
        except Exception:        # noqa: BLE001 — un objet qui ne s'écrit pas
            return objet
        _EN_MEMOIRE[nom_] = donnees
        _garder(empreinte_, nom_, donnees)
    return objet


def _lire(empreinte_: str | None, nom_: str) -> tuple[bool, object]:
    """Le calcul gardé sur le disque, s'il s'y trouve et se relit."""
    donnees = _relire(empreinte_, nom_)
    if donnees is None:
        return False, None
    try:
        objet = pickle.loads(donnees)
    except Exception:            # noqa: BLE001 — tronqué, illisible : à refaire
        return False, None
    _EN_MEMOIRE[nom_] = donnees
    try:                         # l'empreinte sert : elle passe devant les autres
        os.utime(DOSSIER / empreinte_)
    except OSError:
        pass
    return True, objet


def _verrouiller(descripteur: int) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(descripteur, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(descripteur, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _deverrouiller(descripteur: int) -> None:
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(descripteur, 0, os.SEEK_SET)
            msvcrt.locking(descripteur, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(descripteur, fcntl.LOCK_UN)
    except OSError:
        pass


@contextmanager
def _seul(empreinte_: str | None, nom_: str):
    """Un calcul ne se fait qu'une fois à la fois. Le processus qui le demande
    pendant qu'un autre le fait — un autre worker de la suite, une autre
    session — attend qu'il finisse, puis le relit, au lieu de le refaire à
    côté : la suite froide du 4 octobre 2026 faisait trois fois ensemble la
    même recherche d'âges, un quart d'heure chacune. Le verrou est celui du
    système, que la mort de son processus lève ; au-delà d'``ATTENTE_MAX``,
    ou faute de pouvoir verrouiller, chacun calcule pour soi, comme avant."""
    if empreinte_ is None:
        yield
        return
    try:
        dossier = DOSSIER / empreinte_
        dossier.mkdir(parents=True, exist_ok=True)
        descripteur = os.open(dossier / f".{nom_}.verrou", os.O_RDWR | os.O_CREAT)
    except OSError:
        yield
        return
    try:
        limite = time.monotonic() + ATTENTE_MAX
        tenu = _verrouiller(descripteur)
        while not tenu and time.monotonic() < limite:
            time.sleep(0.2)
            tenu = _verrouiller(descripteur)
        try:
            yield
        finally:
            if tenu:
                _deverrouiller(descripteur)
    finally:
        os.close(descripteur)


@contextmanager
def modele_modifie():
    """Le temps d'un remplacement d'une fonction du modèle : la mémoire se tait.
    Le portage, lui, calcule toujours : ce que le contexte remplace du coût ou
    d'une étude, le Python le lit. Une fonction du moteur, que le portage ne
    verrait pas, ne se remplace pas ainsi : sa variante s'écrit en données."""
    global _MODIFICATIONS
    _MODIFICATIONS += 1
    try:
        yield
    finally:
        _MODIFICATIONS -= 1


@contextmanager
def lecture_seule():
    """Ne rend que ce qui est gardé ; le reste lève ``Absent`` au lieu de se
    calculer. Le précalcul des chiffres ancrés s'en sert pour savoir ce qu'il
    doit confier à ses processus (``scripts/mesures_prose.py``)."""
    _FIL.lecture_seule = getattr(_FIL, "lecture_seule", 0) + 1
    try:
        yield
    finally:
        _FIL.lecture_seule -= 1


def processus_d_avance() -> int:
    """Combien de processus des calculs d'avance lancent ici : un par cœur.
    Aucun à un seul cœur, où rien ne se ferait ensemble ; ni dans un processus
    qu'un pool a lancé, qui n'en lance pas à son tour ; ni depuis un script lu
    sur l'entrée standard (``python -``), qu'un processus neuf ne relit pas."""
    principal = getattr(sys.modules.get("__main__"), "__file__", None)
    if multiprocessing.parent_process() or (principal and not os.path.exists(principal)):
        return 0
    try:
        coeurs = len(os.sched_getaffinity(0))
    except AttributeError:       # hors de Linux
        coeurs = os.cpu_count() or 1
    return coeurs if coeurs > 1 else 0


def _faire(calcul: Callable[[], object]) -> None:
    """Un calcul d'avance, dans son processus : la mémoire le garde, et rien
    n'en revient."""
    calcul()


def _manque(calcul: Callable[[], object]) -> bool:
    """La mémoire n'a pas ce calcul. Une faute avant même de le demander se dira
    là où il se demande."""
    try:
        with lecture_seule():
            calcul()
    except Absent:
        return True
    except Exception:            # noqa: BLE001
        pass
    return False


@contextmanager
def d_avance(calculs: Iterable[Callable[[], object]], executeur: Executor | None = None):
    """Le temps de ce bloc, ceux de ces calculs que la mémoire n'a pas se font
    ensemble, un processus par cœur, dans leur ordre : le bloc relit ceux qui
    sont faits, attend celui qui se fait, et prend le suivant s'il y vient
    avant eux (:func:`_seul`).

    Chacun est une fonction d'un module et ses arguments
    (``functools.partial``), que la mémoire garde sous la même clé que le bloc :
    les processus se lancent à neuf (``spawn``). Un raccourci, et rien d'autre :
    sans mémoire, rien ne part, et un calcul qui échoue se refait, et dit son
    erreur, là où il se demande."""
    processus = processus_d_avance()
    manquants = ([calcul for calcul in calculs if _manque(calcul)]
                 if _active() and (executeur or processus) else [])
    pool = None
    if manquants and executeur is None:
        pool = executeur = ProcessPoolExecutor(
            max_workers=min(processus, len(manquants)),
            mp_context=multiprocessing.get_context("spawn"))
    try:
        for calcul in manquants:
            executeur.submit(_faire, calcul)
        yield
    finally:
        if pool is not None:
            pool.shutdown(wait=False, cancel_futures=True)


# -- les calculs gardés --------------------------------------------------------

#: Les options de ``calculer_cout`` que la clé porte, avec leur défaut.
OPTIONS_DU_COUT = ("ponderation", "liquidation", "convention_recette",
                   "convention_reversion", "naissances")


def memoriser_pour(parametres: Parametres, cle: tuple, calcul: Callable[[], T]) -> T:
    """``memoriser``, si ces paramètres lisent les données du dépôt : la clé ne
    décrit qu'elles, et une copie ailleurs, que l'on aurait modifiée, se
    calcule sans mémoire. La clé doit porter ``parametres``."""
    try:
        du_depot = Path(parametres.racine_donnees).resolve() == RACINE_DONNEES.resolve()
    except OSError:
        du_depot = False
    if du_depot:
        return memoriser(cle, calcul)
    if _en_lecture_seule():
        raise Absent(cle[0])
    return calcul()


def _reglages(fonction, noms: tuple[str, ...], options: dict) -> dict:
    """Les options, défaut compris : écrite ou non, une option par défaut est
    le même calcul, et la même clé."""
    import inspect

    inconnues = set(options) - set(noms)
    if inconnues:
        raise TypeError(f"{fonction.__name__} : options inconnues {sorted(inconnues)}")
    signature = inspect.signature(fonction).parameters
    return {nom_: options.get(nom_, signature[nom_].default) for nom_ in noms}


def grille_du_cout(parametres: Parametres | None = None, cas_types: tuple | None = None,
                   liquidation: str = "droit", simulateur=None):
    """La grille du coût simulée sous ces paramètres (``cout._pensionnes``),
    sur les données du dépôt : vingt secondes, et ce que le coût, l'engagement
    acquis et le bilan du compte lisent tous trois.

    Elle ne dépend que des paramètres, des cas types — par défaut la grille du
    dépôt, ``GRILLE_DU_COUT`` — et de la liquidation : :func:`cout` la prend
    ici, et qui la demande seule prend celle que le coût a simulée. Le
    ``simulateur`` est celui de ces paramètres, bâti ici quand il manque.
    """
    from . import cout as module
    from .castypes import GRILLE_DU_COUT

    parametres = parametres if parametres is not None else Parametres()
    grille = tuple(cas_types) if cas_types is not None else GRILLE_DU_COUT

    def calcul():
        from .donnees.simulateur import SimulateurDeDonnees

        # Lue à l'appel dans le module, comme ``calculer_cout`` la lit : un
        # contexte qui la remplace fait taire la mémoire, et c'est la sienne
        # qui sert.
        return module._pensionnes(
            simulateur if simulateur is not None else SimulateurDeDonnees(parametres),
            grille, liquidation)

    return memoriser_pour(parametres, ("grille_du_cout", parametres, grille, liquidation),
                          calcul)


def cout(parametres: Parametres | None = None, *, comptes: bool = True,
         assiette: bool = True, cas_types: tuple | None = None,
         demographie: str = "centrale", indexation_liberale=None,
         comparaison: bool = False, **options):
    """``calculer_cout`` sous ces paramètres, sur les données du dépôt.

    ``comptes`` et ``assiette`` : avec les comptes du COR et l'assiette des
    prélèvements, comme la page Coût, ou sans ; les comptes sont ceux du
    scénario de projection des paramètres, comme sur la page. ``cas_types`` :
    une autre grille que celle du dépôt. ``demographie`` : une variante de
    fécondité ou de migrations de la pyramide (``Population``), que le
    simulateur ne lit pas — la grille simulée est celle du central.
    ``indexation_liberale`` : une voie de l'indexation du programme pour le
    scénario 6 (:mod:`.indexation_programme`), sous sa trajectoire, dont la
    crise de l'emploi, s'il y en a une, fait la population.
    ``comparaison`` : le même coût, sa trajectoire comparée au COR au mois de
    service (``cout.comparer_au_cor``), un calcul de plus, gardé à part. Les
    autres options sont celles de
    ``calculer_cout``, et la clé les porte toutes, défaut compris :
    ``convention_recette`` écrite ou non, c'est le même calcul.
    """
    from .castypes import GRILLE_DU_COUT
    from .cout import calculer_cout, comparer_au_cor

    choc = (indexation_liberale.trajectoire
            if indexation_liberale is not None
            and indexation_liberale.trajectoire.emploi is not None else None)
    if choc is not None and demographie != "centrale":
        raise ValueError(f"variante {demographie!r} et crise de l'emploi {choc.id!r} : "
                         "la page Coût ne les croise pas")
    parametres = parametres if parametres is not None else Parametres()
    reglages = _reglages(calculer_cout, OPTIONS_DU_COUT, options)
    grille = tuple(cas_types) if cas_types is not None else GRILLE_DU_COUT

    def lectures():
        """Les données de ces paramètres, dans l'ordre où le coût les reçoit,
        et la grille simulée."""
        from .donnees.depenses import DepensesRetraite
        from .donnees.equilibre import ComptesRetraite, variante_du_scenario
        from .donnees.population import Population
        from .donnees.simulateur import SimulateurDeDonnees

        racine = parametres.racine_donnees
        variante = variante_du_scenario(parametres.scenario_projection,
                                        racine / "reference" / "macro")
        simulateur = SimulateurDeDonnees(parametres)
        # La grille simulée ne dépend que des paramètres, des cas types et de
        # la liquidation : les variantes qui ne diffèrent que par la pondération,
        # les conventions, les comptes ou l'assiette la partagent.
        simulee = grille_du_cout(parametres, grille, reglages["liquidation"], simulateur)
        if choc is not None:
            from .indexation_programme import PopulationSousChoc

            population = PopulationSousChoc(racine, choc, parametres.hypothese_esperance_vie)
        else:
            population = Population(racine, parametres.hypothese_esperance_vie, demographie)
        return (simulateur, DepensesRetraite(racine), population,
                ComptesRetraite(racine, variante=variante) if comptes else None), simulee

    def calcul():
        from .donnees.assiette import AssietteActivite

        donnees, simulee = lectures()
        return calculer_cout(
            *donnees, cas_types=grille,
            assiette=AssietteActivite(parametres.racine_donnees) if assiette else None,
            grille_simulee=simulee, indexation_liberale=indexation_liberale, **reglages)

    def comparer():
        from .comportements import dossiers

        donnees, simulee = lectures()
        # Les départs que la comparaison ajoute n'attendent que la grille :
        # demandés d'abord, ils se font pendant qu'un autre processus fait le
        # coût (:func:`d_avance`).
        if (grille == GRILLE_DU_COUT and reglages["ponderation"] == "effectifs"
                and reglages["liquidation"] == "droit"):
            dossiers(donnees[0], simulee[0])
        return comparer_au_cor(
            cout(parametres, comptes=comptes, assiette=assiette, cas_types=cas_types,
                 demographie=demographie, indexation_liberale=indexation_liberale, **options),
            *donnees, cas_types=grille, grille_simulee=simulee,
            indexation_liberale=indexation_liberale)

    # La clé du central reste celle d'avant la variante : ses calculs gardés
    # servent encore.
    cle = ("cout", parametres, comptes, assiette, grille, tuple(sorted(reglages.items())))
    if demographie != "centrale":
        cle += (("demographie", demographie),)
    if indexation_liberale is not None:
        cle += (("indexation_liberale", indexation_liberale),)
    if comparaison:
        return memoriser_pour(parametres, (*cle, ("comparaison", True)), comparer)
    return memoriser_pour(parametres, cle, calcul)


def avantages(parametres: Parametres | None = None, **options):
    """``calculer_avantages`` sous ces paramètres, sur les données du dépôt."""
    from .avantages import calculer_avantages

    parametres = parametres if parametres is not None else Parametres()
    reglages = _reglages(calculer_avantages, ("ponderation", "liquidation"), options)

    def calcul():
        from .donnees.depenses import DepensesRetraite
        from .donnees.population import Population
        from .donnees.simulateur import SimulateurDeDonnees

        racine = parametres.racine_donnees
        return calculer_avantages(SimulateurDeDonnees(parametres), DepensesRetraite(racine),
                                  Population(racine, parametres.hypothese_esperance_vie), **reglages)

    return memoriser_pour(parametres, ("avantages", parametres, tuple(sorted(reglages.items()))),
                     calcul)
