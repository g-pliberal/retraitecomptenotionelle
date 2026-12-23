"""La liste de contrôle des textes : chaque rédaction d'article, et son statut.

``docs/architecture.md``, § 6.6. La carte part des textes, pas de la mémoire :
les articles qui touchent les retraites sont listés depuis les index LEGI et
KALI du dépôt, rédaction par rédaction, dans ``data/reference/textes/redactions.csv``
(``scripts/textes.py`` la tient ; le périmètre est déclaré dans
``perimetre.yaml``). Chaque rédaction reçoit un statut, qu'on ne lui écrit
pas : il se lit dans les fiches.

``rattachee``
    une version de fiche la cite parmi ses textes ;
``sans_effet``
    une fiche la déclare sans effet sur elle, avec le mot à mot qui le montre
    (``textes_sans_effet``) ;
``a_rattacher``
    une fiche la cite sans l'avoir encore coupée en version : dans
    ``textes_a_rattacher``, ou dans une lecture de ses sources ;
``a_examiner``
    une fiche la range parmi ses textes à relire, ou le script l'a inscrite,
    datée, en l'apportant de l'index après la pose de la liste.

Une fiche cite une rédaction par son identifiant (``id``), ou le nomme dans
une référence : ``LEGIARTI`` suivi de ses douze chiffres suffit, ou
``KALIARTI`` pour l'article d'un accord Agirc-Arrco, que KALI porte. Une
déclaration « sans effet » ne vaut que pour la rédaction qu'elle déclare, non
pour celles que son motif nomme, et que pour la fiche qui la fait : une autre
fiche qui cite le même article garde la rédaction à lire, et le statut commun
est « à rattacher » si une autre fiche la tient pour telle. Le CLIQUET
compte les rédactions sans aucun statut. Il ne peut que décroître, et une loi
nouvelle ne le fait jamais monter : ses rédactions entrent « à examiner ».
"""

from __future__ import annotations

import csv
import re
from datetime import date, timedelta
from pathlib import Path

from ..config import RACINE_DONNEES
from ..donnees.chargement import charger_yaml
from . import carte, vocabulaire

TEXTES = RACINE_DONNEES / "reference" / "textes"
COLONNES = ("id", "texte", "article", "debut", "fin", "inscrite_le")
#: Un article de LEGI, ou de KALI, où sont les accords Agirc-Arrco.
LEGIARTI = re.compile(r"(?:LEGI|KALI)ARTI\d{12}")

#: Du plus établi au moins établi : une rédaction qu'une fiche nomme deux
#: fois y prend le statut le plus établi.
STATUTS = ("rattachee", "sans_effet", "a_rattacher", "a_examiner")

#: Le statut commun, quand deux fiches en donnent chacune un : « sans effet »
#: ne vaut que pour la fiche qui le déclare, et cède à « à rattacher », qu'une
#: autre fiche doit encore couper en version.
COMMUN = ("rattachee", "a_rattacher", "sans_effet", "a_examiner")


def perimetre(dossier: Path = TEXTES) -> dict:
    return charger_yaml(dossier / "perimetre.yaml")


def redactions(dossier: Path = TEXTES) -> list[dict]:
    """Les rédactions de la liste, telles que le CSV les porte."""
    with (dossier / "redactions.csv").open(encoding="utf-8", newline="") as flux:
        return list(csv.DictReader(flux))


def titres(dossier: Path = TEXTES) -> dict[str, str]:
    """Le titre de chaque texte de la liste, sous sa clé."""
    with (dossier / "textes.csv").open(encoding="utf-8", newline="") as flux:
        return {ligne["texte"]: ligne["titre"] for ligne in csv.DictReader(flux)}


def _identifiants(textes) -> set[str]:
    trouves: set[str] = set()
    for texte in textes or []:
        if isinstance(texte, dict):
            trouves |= set(LEGIARTI.findall(" ".join(str(v) for v in texte.values())))
        else:
            trouves |= set(LEGIARTI.findall(str(texte)))
    return trouves


def _declares(textes) -> set[str]:
    """Les rédactions qu'une liste « sans effet » déclare : l'``id`` de chaque
    entrée, ou, faute d'``id``, celles que nomme sa référence. Le motif n'est
    pas lu : il peut nommer une autre rédaction pour la comparer."""
    declares = []
    for texte in textes or []:
        if isinstance(texte, dict):
            texte = texte.get("id") or texte.get("reference") or ""
        declares.append(texte)
    return _identifiants(declares)


def citations(fiches: dict[str, dict] | None = None) -> dict[str, dict[str, str]]:
    """Pour chaque rédaction qu'une fiche cite, le statut qu'elle en reçoit,
    fiche par fiche."""
    if fiches is None:
        fiches = carte.fiches()
    sortie: dict[str, dict[str, str]] = {}

    def noter(identifiants, statut, nom):
        for ident in identifiants:
            actuel = sortie.setdefault(ident, {}).get(nom)
            if actuel is None or STATUTS.index(statut) < STATUTS.index(actuel):
                sortie[ident][nom] = statut

    for nom, fiche in fiches.items():
        for version in fiche.get("versions") or []:
            if isinstance(version, dict):
                noter(_identifiants(version.get("textes")), "rattachee", nom)
        noter(_declares(fiche.get("textes_sans_effet")), "sans_effet", nom)
        noter(_identifiants(fiche.get("textes_a_rattacher")), "a_rattacher", nom)
        lectures = (fiche.get("sources") or {}).get("lectures") if isinstance(
            fiche.get("sources"), dict) else None
        noter(_identifiants(lectures), "a_rattacher", nom)
        noter(_identifiants(fiche.get("textes_a_relire")), "a_examiner", nom)
    return sortie


def statuts(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None) -> dict[str, str | None]:
    """Le statut de chaque rédaction de la liste, ou ``None`` : le premier,
    dans l'ordre de ``COMMUN``, que les fiches lui donnent, sinon « à
    examiner » si le script l'a inscrite."""
    cite = citations(fiches)
    sortie = {}
    for redaction in redactions(dossier):
        donnes = cite.get(redaction["id"], {}).values()
        if donnes:
            sortie[redaction["id"]] = min(donnes, key=COMMUN.index)
        elif redaction["inscrite_le"]:
            sortie[redaction["id"]] = "a_examiner"
        else:
            sortie[redaction["id"]] = None
    return sortie


def sans_statut(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None) -> list[str]:
    return [ident for ident, statut in statuts(dossier, fiches).items() if statut is None]


def _vit(redaction: dict) -> bool:
    """Elle a été en vigueur au moins un jour : LEGI garde aussi des versions
    modifiées avant d'avoir pris effet (fin au plus tard le jour du début)."""
    return not redaction["fin"] or redaction["fin"] > redaction["debut"]


def _ensemble(une: dict, autre: dict) -> bool:
    """En vigueur ensemble, un jour au moins : [début, fin[ se recouvrent."""
    return (_vit(une) and _vit(autre)
            and une["debut"] < (autre["fin"] or "9999") and autre["debut"] < (une["fin"] or "9999"))


def non_lues(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None,
             jour: date | None = None) -> dict[str, list[dict]]:
    """Pour chaque fiche, les rédactions qu'elle n'a pas lues des articles
    qu'elle cite (action 184, étape 2) : celles du même article — même texte,
    même numéro — qu'aucune fiche ne rattache et qu'elle ne nomme pas. Une
    rédaction qu'une autre fiche déclare sans effet sur elle y reste : cette
    déclaration ne vaut que pour la fiche qui la fait (étape 7). En vigueur au ``jour`` dit ou à venir (``vivante``) d'abord,
    puis de la plus récente à la plus ancienne. Un article sans numéro ne se
    suit pas ; deux rédactions du même numéro en vigueur ensemble sont deux
    articles, que rien ne départage dans la liste (``homonyme``)."""
    if fiches is None:
        fiches = carte.fiches()
    jour_dit = (jour or date.today()).isoformat()
    cite = citations(fiches)
    statut = statuts(dossier, fiches)
    par_article: dict[tuple[str, str], list[dict]] = {}
    for redaction in redactions(dossier):
        if redaction["article"].strip():
            par_article.setdefault((redaction["texte"], redaction["article"]), []).append(redaction)
    sortie: dict[str, list[dict]] = {}
    for groupe in par_article.values():
        lectrices = {nom for r in groupe for nom in cite.get(r["id"], {})}
        for nom in sorted(lectrices):
            vue = [{**r, "statut": statut[r["id"]],
                    "vivante": not r["fin"] or r["fin"] > jour_dit,
                    "homonyme": any(_ensemble(r, autre) for autre in groupe if autre is not r)}
                   for r in groupe
                   if statut[r["id"]] != "rattachee"
                   and nom not in cite.get(r["id"], {})]
            sortie.setdefault(nom, []).extend(vue)
    for nom, vue in sortie.items():
        vue.sort(key=lambda r: r["id"], reverse=True)
        vue.sort(key=lambda r: (r["vivante"], r["debut"]), reverse=True)
    return {nom: sortie[nom] for nom in sorted(sortie) if sortie[nom]}


#: Le délai, en jours, qu'une fiche a pour répondre à une rédaction que
#: l'index apporte après la pose du cliquet (note de décision 0009,
#: amendement du 19 novembre 2026) : l'inscription du lundi est commitée par
#: GitHub, et sans lui ``main`` rougirait sans qu'aucune session y soit pour rien.
DELAI_DE_REPONSE = 14

#: Ce qui répond à une rédaction, pour la fiche qui la donne.
REPONSES = ("rattachee", "sans_effet")


def sans_reponse(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None,
                 jour: date | None = None) -> dict[str, list[dict]]:
    """Pour chaque fiche, les rédactions en vigueur au ``jour`` dit ou à venir
    des articles qu'elle cite, auxquelles elle n'a pas répondu (note de
    décision 0009, sixième cliquet) : ni comptées parmi les textes d'une de
    ses versions, ni déclarées par elle sans effet. La réponse d'une fiche ne
    vaut que pour elle : qu'une autre la rattache n'y change rien. Comme dans
    ``non_lues``, un article sans numéro ne se suit pas, deux rédactions du
    même numéro en vigueur ensemble s'écartent, et une rédaction jamais
    entrée en vigueur aussi.

    Chaque rédaction porte ``dit``, ce que la fiche en dit sans répondre (« à
    rattacher », « à examiner », ou ``None`` si elle n'en dit rien), et
    ``echeance``, pour une rédaction inscrite après la pose du cliquet
    (``cliquet.pose_le`` de ``perimetre.yaml``), le dernier jour avant que la
    suite avertisse ; ``None`` pour une rédaction d'avant la pose, qui est de la
    dette."""
    if fiches is None:
        fiches = carte.fiches()
    jour_dit = (jour or date.today()).isoformat()
    pose = (perimetre(dossier).get("cliquet") or {}).get("pose_le")
    pose = str(pose) if pose else None
    cite = citations(fiches)
    par_article: dict[tuple[str, str], list[dict]] = {}
    for redaction in redactions(dossier):
        if redaction["article"].strip():
            par_article.setdefault((redaction["texte"], redaction["article"]), []).append(redaction)
    sortie: dict[str, list[dict]] = {}
    for groupe in par_article.values():
        lectrices = {nom for r in groupe for nom in cite.get(r["id"], {})}
        for r in groupe:
            if not _vit(r) or (r["fin"] and r["fin"] <= jour_dit):
                continue
            if any(_ensemble(r, autre) for autre in groupe if autre is not r):
                continue
            apres = bool(pose and r["inscrite_le"] and r["inscrite_le"] > pose)
            echeance = (date.fromisoformat(r["inscrite_le"]) + timedelta(DELAI_DE_REPONSE)
                        if apres else None)
            for nom in lectrices:
                dit = cite.get(r["id"], {}).get(nom)
                if dit not in REPONSES:
                    sortie.setdefault(nom, []).append({**r, "dit": dit, "echeance": echeance})
    for vue in sortie.values():
        vue.sort(key=lambda r: (r["debut"], r["id"]), reverse=True)
    return {nom: sortie[nom] for nom in sorted(sortie)}


def alarme(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None,
           jour: date | None = None) -> list[str]:
    """L'alarme « loi modifiée » : les :func:`retards`, dont la suite avertit,
    et la :func:`dette`, qui la fait échouer."""
    if fiches is None:
        fiches = carte.fiches()
    return retards(dossier, fiches, jour) + dette(dossier, fiches)


def retards(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None,
            jour: date | None = None) -> list[str]:
    """Les rédactions inscrites après la pose qu'une fiche qui cite leur
    article laisse sans réponse plus de ``DELAI_DE_REPONSE`` jours. La suite
    en avertit sans échouer (décision du propriétaire du 23 décembre 2026)."""
    if fiches is None:
        fiches = carte.fiches()
    jour = jour or date.today()
    erreurs = []
    titre = titres(dossier)
    for nom, vue in sans_reponse(dossier, fiches, jour).items():
        for r in vue:
            if r["echeance"] is not None and jour > r["echeance"]:
                erreurs.append(
                    f"{nom} : l'article {r['texte']} {r['article']} "
                    f"({titre.get(r['texte'], r['texte'])}) a une rédaction {r['id']}, du "
                    f"{r['debut']}, inscrite le {r['inscrite_le']}, sans réponse depuis plus "
                    f"de {DELAI_DE_REPONSE} jours. Deux réponses possibles : une des "
                    "versions de la fiche la compte parmi ses textes (versions[].textes), "
                    "ou la fiche la déclare sans effet sur elle, avec le mot à mot qui le "
                    "montre (textes_sans_effet).")
    return erreurs


def dette(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None) -> list[str]:
    """La dette d'avant la pose, comptée au jour de la pose, en deux nombres qui
    ne peuvent que baisser : les rédactions que la fiche cite sans y répondre
    (``citees_sans_reponse``) et celles dont elle ne dit rien
    (``sans_un_mot``). Elle fait échouer la suite."""
    if fiches is None:
        fiches = carte.fiches()
    cliquet = perimetre(dossier).get("cliquet") or {}
    if not cliquet.get("pose_le"):
        return ["perimetre.yaml : le sixième cliquet n'est pas posé (cliquet.pose_le)"]
    erreurs = []
    dues = [r for vue in sans_reponse(dossier, fiches, date.fromisoformat(
        str(cliquet["pose_le"]))).values() for r in vue if r["echeance"] is None]
    for cle, quoi, reel in (
            ("citees_sans_reponse", ("rédaction citée sans réponse",
                                     "rédactions citées sans réponse"),
             len([r for r in dues if r["dit"] is not None])),
            ("sans_un_mot", ("rédaction dont la fiche ne dit rien",
                             "rédactions dont la fiche ne dit rien"),
             len([r for r in dues if r["dit"] is None]))):
        quoi = quoi[reel > 1]
        inscrit = cliquet.get(cle)
        if inscrit is None:
            erreurs.append(f"perimetre.yaml : le cliquet {cle} n'est pas posé ({cle}: {reel})")
        elif reel > inscrit:
            erreurs.append(f"{reel} {quoi} d'avant la pose (couples d'une fiche et d'une "
                           f"rédaction), le cliquet {cle} en admet {inscrit} : il ne peut "
                           "que baisser")
        elif reel < inscrit:
            erreurs.append(f"{reel} {quoi} d'avant la pose, et le cliquet {cle} en admet "
                           f"encore {inscrit} : l'abaisser à {reel} dans perimetre.yaml")
    return erreurs


def controler(dossier: Path = TEXTES, fiches: dict[str, dict] | None = None) -> list[str]:
    """Ce qui ne va pas dans la liste : rien, si elle tient et si le cliquet
    est juste. Les statuts sont ceux du vocabulaire, liste fermée."""
    erreurs = []
    if set(STATUTS) != vocabulaire.liste("statuts_de_texte"):
        erreurs.append(f"les statuts {STATUTS} ne sont plus ceux du vocabulaire")
    with (dossier / "redactions.csv").open(encoding="utf-8", newline="") as flux:
        entete = next(csv.reader(flux), [])
    if tuple(entete) != COLONNES:
        return erreurs + [f"redactions.csv : les colonnes sont {COLONNES}, pas {tuple(entete)}"]
    lignes = redactions(dossier)
    connus = titres(dossier)
    vus: set[str] = set()
    for rang, ligne in enumerate(lignes, 2):
        ou = f"redactions.csv:{rang}"
        if not LEGIARTI.fullmatch(ligne["id"]):
            erreurs.append(f"{ou} : « {ligne['id']} » n'est pas un identifiant de rédaction")
        if ligne["id"] in vus:
            erreurs.append(f"{ou} : {ligne['id']} deux fois")
        vus.add(ligne["id"])
        if ligne["texte"] not in connus:
            erreurs.append(f"{ou} : texte « {ligne['texte']} » absent de textes.csv")
        for champ in ("debut", "fin", "inscrite_le"):
            if ligne[champ] and not _est_date(ligne[champ]):
                erreurs.append(f"{ou} : {champ} « {ligne[champ]} » n'est pas une date")
        if not ligne["debut"]:
            erreurs.append(f"{ou} : une rédaction a un début")
    reel = len(sans_statut(dossier, fiches))
    inscrit = (perimetre(dossier).get("cliquet") or {}).get("redactions_sans_statut")
    if inscrit is None:
        erreurs.append(f"perimetre.yaml : le cliquet n'est pas posé (redactions_sans_statut: {reel})")
    elif reel > inscrit:
        erreurs.append(f"{reel} rédactions sans statut, le cliquet en admet {inscrit} : une "
                       "rédaction nouvelle s'inscrit « à examiner » "
                       "(python scripts/textes.py --inscrire), et une fiche ne rend pas "
                       "le statut qu'elle donnait")
    elif reel < inscrit:
        erreurs.append(f"{reel} rédactions sans statut, et le cliquet en admet encore "
                       f"{inscrit} : l'abaisser à {reel} dans perimetre.yaml")
    return erreurs


def _est_date(texte: str) -> bool:
    try:
        date.fromisoformat(texte)
    except ValueError:
        return False
    return True
