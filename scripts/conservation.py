"""Rien de perdu : ce qui se déplace se retrouve dans le nouveau rangement.

    python scripts/conservation.py                  # contre la référence figée
    python scripts/conservation.py --paragraphes    # tous les récits qu'elle tient compris
    python scripts/conservation.py --depuis HEAD    # un déplacement, avant de le commiter
    python scripts/conservation.py --figer          # fige la référence

``docs/architecture.md`` (§ 12) : « Un script de conservation vérifie que
chaque paragraphe des documents et chaque entrée des registres se retrouvent
dans le nouveau rangement. » Né pour les phases 1 à 8, qui réorganisaient le
dépôt sans changer un résultat, il reste après elles (version 5.13) : les
domaines déplacent encore des fichiers, et une archive ne se réécrit pas,
quelle que soit la phase.

Il sert de deux façons.

**Un déplacement, avant de le commiter.** ``--depuis HEAD`` compare le dernier
commit au répertoire de travail : chaque paragraphe de chaque document, et
chaque entrée de chaque registre, doit se retrouver quelque part, à
l'identique. Un déplacement ne réécrit rien ; ce qui manque est perdu. Le
script le dit, fichier par fichier, et rend 1. ``--depuis`` prend n'importe
quelle révision : ``--depuis phase-0`` montre tout ce qui a changé depuis le
début de la réorganisation, réécritures légitimes comprises.

**Le filet, que le test joue à chaque envoi.** La référence figée,
``tests/temoins/conservation.json``, ne tient que ce qui ne doit plus bouger :
les paragraphes des RÉCITS (``data/reference/prose/zones.yaml``), des notes de
décision, des versions de l'architecture (``docs/architecture/versions/``,
gelées dès leur fichier écrit) et des archives — hors les actions de la
feuille de route encore en cours, qui vivent, comme leurs notes
(``docs/feuille_de_route/<action>/``, gelées avec l'action close sous
``docs/archives/``), et les tableaux que
``proposition/scripts/chiffrage_plf.py`` réécrit —, et l'identifiant de chaque
entrée des registres. Le test refuse qu'une entrée disparaisse, et qu'un
paragraphe des archives, des notes de décision ou des versions de
l'architecture (``GARDES``) manque : il a été perdu ou réécrit. Le récit qu'un
autre document porte encore se corrige depuis le 1er janvier 2027, par
décision du propriétaire, l'historique git en gardant le texte ;
``--paragraphes`` dit ce qui en a changé. Une section d'état, elle, change
avec le dépôt, et l'historique git garde ses versions. Un document ``tenu``
aussi, qui dit ce que le site affiche : le test que ``zones.yaml`` lui nomme
le tient, et ce filet ne le gèle pas — il gelait le parcours de présentation,
et chaque chiffre qui bougeait sur une page le disait perdu, quand son test
l'obligeait à suivre la page. La référence ne se fige pas par dessus une
perte : ``--figer`` refuse tant que le filet n'est pas vert. Elle se refige à
la fin de chaque domaine, pour tenir à leur tour les récits nés depuis : ce
qui n'est pas encore dans la référence n'est protégé que par ``--depuis``,
quand on le lance.

Deux paragraphes sont les mêmes s'ils ne diffèrent que par les blancs, les
dièses d'un titre, ou la valeur d'un chiffre ancré, que
``scripts/verifier_prose.py --corriger`` récrit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
REFERENCE = RACINE / "tests" / "temoins" / "conservation.json"
ZONES = "data/reference/prose/zones.yaml"
FEUILLE = "docs/feuille_de_route.md"

sys.path.insert(0, str(RACINE / "scripts"))
from verifier_prose import (  # noqa: E402
    _LECTEUR, Zonage, _blocs_de_code, consigne, consignes, decouper, lignes_produites,
    paragraphes_geles)
from reprise import CLOS  # noqa: E402

#: Les registres, et ce qui identifie une entrée dans chacun : une clé, ou
#: plusieurs jointes. Une section qui est un dictionnaire s'identifie par ses
#: clés.
REGISTRES = {
    "data/reference/legislation/veille.yaml": {
        "entrees": ("id",), "journal": ("date", "session"),
        "sources_a_consulter": ("nom",)},
    "data/sources_a_explorer.yaml": {"sources": ("id",)},
    "data/reference/legislation/reformes.yaml": {"reformes": ("code",)},
    "data/reference/regimes/inventaire.yaml": {"inventaire": ("code",)},
    "data/reference/regimes/pivots.yaml": {"pivots": None},
    "data/reference/legislation/frontiere_contributive.yaml": {
        "pivots": ("article",), "bascules": ("code",), "bascules_hors_legi": ("code",)},
    "data/reference/site/affirmations.yaml": {"affirmations": ("id",)},
    "data/sources.yaml": {"institutions": None, "institutions/*/jeux": ("id",)},
    "data/reference/referents.yaml": {"referents": ("id",)},
}

#: Où une entrée peut aller quand elle se déplace : les archives d'un
#: registre (docs/architecture.md, annexe B). Un registre qui n'en a pas
#: garde ses entrées. Le catalogue des affirmations a les siennes depuis le
#: 11 octobre 2026 (action 150) : une phrase que plus aucun témoin ne rend
#: n'y fait plus échouer son test, et son identifiant reste gardé.
ARCHIVES_DES_REGISTRES: dict[str, list[str]] = {
    "data/reference/site/affirmations.yaml": ["docs/archives/affirmations.yaml"],
}

#: Les registres dont les entrées sont passées dans la carte des règles
#: (docs/architecture.md, § 6.5), et la vue qui les y retrouve. Tant que le
#: registre porte la section, c'est elle qu'on lit.
VUES_DES_REGISTRES = {
    ("data/reference/legislation/veille.yaml", "entrees"): "veille_depuis_la_carte",
    ("data/reference/legislation/veille.yaml", "journal"): "journal_de_veille",
}

#: La carte : une fiche par dispositif.
CARTE = "data/reference/regles"

#: Le journal de veille, une entrée par fichier depuis l'action 148.
JOURNAL_DE_VEILLE = "data/reference/legislation/journal_de_veille"

#: Les versions de l'architecture, une par fichier depuis l'action 149
#: (docs/architecture.md, § 9.3) : des récits, gelés dès leur fichier écrit,
#: sans déclaration dans zones.yaml, que chaque version récrirait sinon au
#: même endroit.
VERSIONS = "docs/architecture/versions"

#: Les dossiers gelés en entier, que zones.yaml les déclare ou non.
TOUT_GELES = ("docs/decisions/", "docs/archives/", VERSIONS + "/")

#: Ce dont le filet ne laisse rien se perdre ni se réécrire : ces dossiers, et
#: la liste close des versions que le document d'architecture porte encore. Le
#: récit d'un autre document se corrige, l'historique git en gardant le texte.
GARDES = (*TOUT_GELES, "docs/architecture.md")

#: Les états d'une ligne de veille, sous le nom que le vocabulaire des fiches
#: leur a donné.
ETATS_DE_LA_VEILLE = {"conforme": "conforme", "transcrite": "transcrit",
                      "approchee": "approximation", "manquante": "manque",
                      "pas_encore_modelisee": "hors_modele", "a_verifier": "a_verifier"}

#: Les documents dont les tableaux sont écrits par un script : leurs tableaux
#: changent avec le modèle, leur prose non.
TABLEAUX_PRODUITS = {"proposition/docs/chiffrage_plf.md"}

ANCRE = re.compile(r"(<!--chiffre:[^>]*-->).*?(<!--/-->)", re.DOTALL)


#: Une puce de liste au premier niveau : un déplacement l'emporte seule.
PUCE = re.compile(r"(?:[-*+]|\d+[.)])\s+")


# --------------------------------------------------------------------------
# Lire un état du dépôt : le répertoire de travail, ou une révision.
# --------------------------------------------------------------------------


class Arbre:
    """Les fichiers du dépôt, tels que le répertoire de travail ou une
    révision git les porte."""

    def __init__(self, revision: str | None = None, racine: Path | None = None):
        self.revision, self.racine = revision, RACINE if racine is None else racine

    def documents(self) -> list[str]:
        """Les documents : ``CLAUDE.md``, ``README.md``, ``docs/``, ce que le
        dossier de la proposition en porte, et les consignes, celles des dossiers
        et les règles à portée de chemin (``verifier_prose.consignes``)."""
        if self.revision is None:
            chemins = [p.relative_to(self.racine).as_posix()
                       for motif in ("*.md", "docs/**/*.md", "proposition/**/*.md")
                       for p in self.racine.glob(motif)]
            chemins += consignes(self.racine)
        else:
            sortie = subprocess.run(
                ["git", "ls-tree", "-r", "--name-only", self.revision],
                cwd=self.racine, capture_output=True, text=True, check=True).stdout
            chemins = [c for c in sortie.splitlines() if c.endswith(".md")
                       and ("/" not in c or c.startswith(("docs/", "proposition/"))
                            or consigne(c))]
        return sorted(set(chemins))

    def fichiers(self, dossier: str) -> list[str]:
        """Les fichiers d'un dossier du dépôt, sans descendre plus bas."""
        if self.revision is None:
            base = self.racine / dossier
            if not base.is_dir():
                return []
            return sorted(p.relative_to(self.racine).as_posix()
                          for p in base.iterdir() if p.is_file())
        sortie = subprocess.run(
            ["git", "ls-tree", "--name-only", f"{self.revision}:{dossier}"],
            cwd=self.racine, capture_output=True, text=True).stdout
        return sorted(f"{dossier}/{nom}" for nom in sortie.splitlines())

    def lire(self, chemin: str) -> str | None:
        if self.revision is None:
            fichier = self.racine / chemin
            return fichier.read_text(encoding="utf-8") if fichier.is_file() else None
        lu = subprocess.run(["git", "show", f"{self.revision}:{chemin}"],
                            cwd=self.racine, capture_output=True)
        return lu.stdout.decode("utf-8") if lu.returncode == 0 else None


# --------------------------------------------------------------------------
# Les paragraphes.
# --------------------------------------------------------------------------


def normaliser(bloc: str) -> str:
    """Un paragraphe aux blancs, aux dièses de titre et aux chiffres ancrés près."""
    texte = ANCRE.sub(r"\1\2", bloc)
    texte = re.sub(r"^#{1,6}\s+", "", texte.strip())
    return " ".join(texte.split())


def empreinte(bloc: str) -> str:
    return hashlib.sha1(normaliser(bloc).encode("utf-8")).hexdigest()[:16]


def paragraphes(texte: str) -> list[tuple[int, int, str]]:
    """Les paragraphes d'un document : première ligne, dernière, texte.

    Un titre est un paragraphe à lui seul. Un bloc de code clôturé en est un,
    blancs compris : couper un programme à ses lignes vides n'aurait pas de
    sens.
    """
    lignes = texte.split("\n")
    sortie, courant, debut, dans_code = [], [], 0, False

    def clore(fin: int):
        if courant and normaliser("\n".join(courant)).strip("-*_ "):
            sortie.append((debut, fin, "\n".join(courant)))
        courant.clear()

    for numero, ligne in enumerate(lignes, 1):
        cloture = ligne.lstrip().startswith("```")
        if not dans_code and (not ligne.strip() or re.match(r"#{1,6} ", ligne)):
            clore(numero - 1)
            if ligne.strip():
                debut = numero
                courant.append(ligne)
                clore(numero)
            continue
        if not courant:
            debut = numero
        courant.append(ligne)
        if cloture:
            dans_code = not dans_code
    clore(len(lignes))
    return sortie


def _vivantes(texte: str) -> set[int]:
    """Les lignes des actions de la feuille de route qui ne sont pas closes :
    une action `en cours` s'écrit encore."""
    vivantes, dedans, code = set(), False, _blocs_de_code(texte)
    for numero, ligne in enumerate(texte.split("\n"), 1):
        titre = None if numero in code else re.match(r"(#{1,3}) ", ligne)
        if titre:
            action = re.match(r"### \d+\..* — `([^`]*)`\s*$", ligne)
            if action or len(titre.group(1)) < 3:
                dedans = bool(action) and action.group(1) not in CLOS
        if dedans:
            vivantes.add(numero)
    return vivantes


def _yaml(texte: str | None) -> dict:
    """Un registre, par le lecteur de libyaml : dix-huit cents fichiers y passent."""
    return yaml.load(texte or "", Loader=_LECTEUR) or {}


def geles(arbre: Arbre) -> dict[str, dict[str, list[str]]]:
    """Les paragraphes qui ne doivent plus bouger, par document et par section.

    Ceux des récits, des notes de décision (``docs/decisions/``), des
    versions de l'architecture (``VERSIONS``) et des archives
    (``docs/archives/``), hors les actions vivantes de la feuille de
    route et ce qu'un script écrit : les tableaux, et tout bloc que
    ``zones.yaml`` déclare produit (``blocs_produits``), repères compris. Un
    tableau collé à son repère ``<!-- nom:debut -->`` ne commence pas par une
    barre : ceux de ``proposition/docs/chiffrage_plf.md`` étaient gelés, et la première
    correction du modèle qui déplaçait leurs chiffres les disait perdus.
    Une zone ``tenu`` n'est pas un récit, et ne se gèle pas : son test la
    tient. Mais seulement si ce test existe et nomme le document
    (``Zonage.faute_de_tenu``) ; sinon, elle se gèle comme un récit. Ce
    qu'elle enclave de récit (``paragraphes_recit``) reste gelé, et un
    dossier gelé en entier le reste, quoi que ``zones.yaml`` en dise.
    """
    zonage = Zonage(_yaml(arbre.lire(ZONES)))
    sortie: dict[str, dict[str, list[str]]] = {}
    for chemin in arbre.documents():
        texte = arbre.lire(chemin)
        if texte is None:
            continue
        tout_gele = chemin.startswith(TOUT_GELES)
        if not tout_gele and chemin not in zonage.fichiers:
            continue
        lignes = texte.split("\n")
        sections = decouper(texte)
        recits = paragraphes_geles(lignes, zonage.prefixes_recit(chemin))
        produites = lignes_produites(lignes, zonage.blocs_produits(chemin))
        vivantes = _vivantes(texte) if chemin == FEUILLE else set()
        sans_test = zonage.faute_de_tenu(chemin, arbre.lire) is not None
        for debut, fin, bloc in paragraphes(texte):
            section = next(s for s in sections if s.debut <= debut <= s.fin)
            regime = "recit" if tout_gele else zonage.regime(chemin, section)
            if regime == "tenu" and sans_test:
                regime = "recit"
            if regime != "recit" and debut not in recits:
                continue
            if debut in vivantes or debut in produites:
                continue
            if chemin in TABLEAUX_PRODUITS and bloc.lstrip().startswith("|"):
                continue
            sortie.setdefault(chemin, {}).setdefault(section.titre, []).append(
                empreinte(bloc))
    return sortie


def tous_les_paragraphes(arbre: Arbre) -> dict[str, list[tuple[str, int, str]]]:
    """Chaque paragraphe de chaque document, par empreinte : où il est."""
    index: dict[str, list[tuple[str, int, str]]] = {}
    for chemin in arbre.documents():
        texte = arbre.lire(chemin)
        if texte is None:
            continue
        for debut, _, bloc in paragraphes(texte):
            index.setdefault(empreinte(bloc), []).append((chemin, debut, bloc))
    return index


def puces(bloc: str) -> list[tuple[int, str]]:
    """Les puces de premier niveau d'un paragraphe qui est une liste, chacune
    avec ses lignes de suite et son rang de ligne dans le paragraphe, sans sa
    marque : une puce déplacée se retrouve en puce d'une autre liste, numérotée
    autrement, ou en paragraphe. Rien si le paragraphe n'est pas une liste."""
    lignes = bloc.split("\n")
    if not PUCE.match(lignes[0]):
        return []
    sortie: list[tuple[int, list[str]]] = []
    for rang, ligne in enumerate(lignes):
        if PUCE.match(ligne):
            sortie.append((rang, [PUCE.sub("", ligne, count=1)]))
        else:
            sortie[-1][1].append(ligne)
    return [(rang, "\n".join(texte)) for rang, texte in sortie]


# --------------------------------------------------------------------------
# Les entrées des registres.
# --------------------------------------------------------------------------


def _cle(entree, champs: tuple[str, ...]) -> str:
    return " | ".join(str(entree.get(c)) for c in champs)


def _descendre(donnees: dict, section: str):
    """Une section d'un registre ; ``*`` parcourt les valeurs d'un
    dictionnaire et met bout à bout les listes qu'elles portent."""
    niveaux = [donnees]
    for pas in section.split("/"):
        suivants = []
        for n in niveaux:
            if not isinstance(n, dict):
                continue
            suivants.extend(n.values() if pas == "*" else [n.get(pas)])
        niveaux = [n for n in suivants if n is not None]
    if not niveaux:
        return None
    if "*" not in section:
        return niveaux[0]
    return [e for n in niveaux for e in n]


def veille_depuis_la_carte(arbre: Arbre) -> list[dict]:
    """Les lignes de ``veille.yaml``, refaites depuis les fiches qui les ont
    reprises le 26 septembre 2026, sous le même identifiant : le chemin
    inverse de la reprise, champ pour champ. Une ligne conservée s'y retrouve
    à l'identique ; une fiche qu'on a fait mûrir depuis s'en écarte, ce que
    ``--depuis`` dit, et que la référence figée, qui ne tient que les
    identifiants, admet."""
    lignes = []
    for chemin in arbre.fichiers(CARTE):
        if not chemin.endswith(".yaml"):
            continue
        fiche = _yaml(arbre.lire(chemin))
        sources = fiche.get("sources") or {}
        a_relire = sources.get("a_relire") or []
        lignes.append({
            "id": fiche.get("id"),
            "regle": fiche.get("intitule"),
            "textes": [t.get("reference") for t in fiche.get("textes_a_rattacher") or []],
            "sources": sources.get("lectures") or [],
            "verifie_le": str(sources.get("lu_le")),
            "temoins": fiche.get("exemples") or [],
            "reformes": fiche.get("reformes") or [],
            "etat": ETATS_DE_LA_VEILLE.get(fiche.get("etat"), fiche.get("etat")),
            "effet": fiche.get("effet"),
            "a_faire": " ".join(a_relire) if a_relire else None,
            "prochaine_veille": str(sources.get("prochaine_relecture")),
        })
    return lignes


def journal_de_veille(arbre: Arbre) -> list[dict]:
    """Les entrées du journal de veille, sorties de ``veille.yaml`` le
    6 octobre 2026 (action 148) : une par fichier, chacune à l'identique,
    sous la même clé, la date et la session."""
    return [_yaml(arbre.lire(chemin))
            for chemin in arbre.fichiers(JOURNAL_DE_VEILLE) if chemin.endswith(".yaml")]


def _empreinte_d_entree(valeur) -> str:
    return hashlib.sha1(json.dumps(
        valeur, sort_keys=True, ensure_ascii=False, default=str
    ).encode("utf-8")).hexdigest()[:16]


def entrees(arbre: Arbre) -> dict[str, dict[str, str]]:
    """Les entrées de chaque registre, par identifiant : l'empreinte de leur
    contenu. La clé de premier niveau est ``fichier:section``. Une section
    passée dans la carte se lit dans sa vue."""
    sortie: dict[str, dict[str, str]] = {}
    for fichier, sections in REGISTRES.items():
        lieux = [fichier] + ARCHIVES_DES_REGISTRES.get(fichier, [])
        for lieu in lieux:
            texte = arbre.lire(lieu)
            if texte is None:
                continue
            donnees = _yaml(texte)
            for section, champs in sections.items():
                contenu = _descendre(donnees, section)
                if contenu is None:
                    continue
                elements = (contenu.items() if champs is None else
                            ((_cle(e, champs), e) for e in contenu))
                cible = sortie.setdefault(f"{fichier}:{section}", {})
                for cle, valeur in elements:
                    cible[str(cle)] = _empreinte_d_entree(valeur)
    for (fichier, section), vue in VUES_DES_REGISTRES.items():
        cle_du_registre = f"{fichier}:{section}"
        if cle_du_registre in sortie:
            continue
        champs = REGISTRES[fichier][section]
        lignes = globals()[vue](arbre)
        if lignes:
            sortie[cle_du_registre] = {_cle(ligne, champs): _empreinte_d_entree(ligne)
                                       for ligne in lignes}
    return sortie


# --------------------------------------------------------------------------
# Comparer.
# --------------------------------------------------------------------------


def depuis(revision: str) -> list[str]:
    """Ce qu'une révision portait et que le répertoire de travail n'a plus."""
    return pertes_entre(Arbre(revision), Arbre())


def pertes_entre(avant: Arbre, apres: Arbre) -> list[str]:
    """Ce que l'arbre ``avant`` portait et que l'arbre ``apres`` n'a plus.

    Un paragraphe se retrouve entier ou, s'il est une liste, puce par puce :
    les règles de ``CLAUDE.md`` se déplacent une à une vers les consignes des
    dossiers. Une puce, ou un paragraphe, se retrouve aussi en puce d'une
    autre liste.
    """
    ici = tous_les_paragraphes(apres)
    connus = set(ici)
    for lieux in ici.values():
        connus.update(empreinte(puce) for _, puce in puces(lieux[0][2]))
    pertes = []
    for chemin in avant.documents():
        texte = avant.lire(chemin)
        for debut, _, bloc in paragraphes(texte or ""):
            if empreinte(bloc) in connus:
                continue
            for rang, morceau in puces(bloc) or [(0, bloc)]:
                if empreinte(morceau) not in connus:
                    apercu = " ".join(morceau.split())
                    pertes.append(f"{chemin}:{debut + rang} : {apercu[:110]}")
    registres_apres = entrees(apres)
    for registre, cles in entrees(avant).items():
        present = registres_apres.get(registre, {})
        for cle, contenu in cles.items():
            if cle not in present:
                pertes.append(f"{registre} : l'entrée « {cle} » a disparu")
            elif present[cle] != contenu:
                pertes.append(f"{registre} : l'entrée « {cle} » a changé")
    return pertes


def figer(arbre: Arbre | None = None) -> dict:
    """La référence : les paragraphes gelés et les identifiants des registres."""
    arbre = arbre or Arbre()
    return {
        "paragraphes": geles(arbre),
        "entrees": {registre: sorted(cles) for registre, cles in entrees(arbre).items()},
    }


def verifier(reference: dict | None = None, arbre: Arbre | None = None, *,
             tous_les_recits: bool | None = None) -> list[str]:
    """Ce que la référence figée tient et que le dépôt n'a plus.

    Par défaut sur le dépôt (`reference is None`), les entrées des registres et
    les paragraphes que :data:`GARDES` nomme ; avec ``tous_les_recits``, ceux des
    récits que les autres documents portent aussi.
    """
    if tous_les_recits is None:
        tous_les_recits = reference is not None
    if reference is None:
        reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    arbre = arbre or Arbre()
    ici = tous_les_paragraphes(arbre)
    pertes = []
    for chemin, sections in reference.get("paragraphes", {}).items():
        if not (tous_les_recits or chemin.startswith(GARDES)):
            continue
        for section, empreintes in sections.items():
            perdus = [e for e in empreintes if e not in ici]
            if perdus:
                pertes.append(f"{chemin}, « {section} » : {len(perdus)} paragraphe(s) "
                              "gelé(s) introuvable(s) — perdu(s) ou réécrit(s)")
    registres = entrees(arbre)
    for registre, cles in reference.get("entrees", {}).items():
        disparues = sorted(set(cles) - set(registres.get(registre, {})))
        for cle in disparues:
            pertes.append(f"{registre} : l'entrée « {cle} » a disparu")
    return pertes


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    analyseur.add_argument("--depuis", metavar="REVISION",
                           help="compare cette révision au répertoire de travail")
    analyseur.add_argument("--paragraphes", action="store_true",
                           help="vérifie aussi les récits que les autres documents portent")
    analyseur.add_argument("--figer", action="store_true",
                           help="écrit la référence figée, si rien n'est perdu")
    analyseur.add_argument("--accepter-les-pertes", action="store_true",
                           help="avec --figer : fige quand même, en listant ce qu'on "
                                "abandonne, pour le dire dans le commit")
    arguments = analyseur.parse_args()

    if arguments.depuis:
        pertes = depuis(arguments.depuis)
        for perte in pertes:
            print(perte)
        print(f"{len(pertes)} perte(s) depuis {arguments.depuis}" if pertes else
              f"rien de perdu depuis {arguments.depuis}")
        return 1 if pertes else 0

    if arguments.figer:
        pertes = (verifier(tous_les_recits=arguments.paragraphes)
                  if REFERENCE.is_file() else [])
        for perte in pertes:
            print(perte)
        if pertes and not arguments.accepter_les_pertes:
            print("la référence ne se fige pas par-dessus une perte : retrouver ce qui "
                  "manque, ou, s'il a été retiré ou réécrit exprès, refiger avec "
                  "--accepter-les-pertes et dire pourquoi dans le commit")
            return 1
        reference = figer()
        # En LF, même sous Windows, où write_text écrirait des CRLF.
        REFERENCE.write_text(json.dumps(reference, ensure_ascii=False, indent=1,
                                        sort_keys=True) + "\n", encoding="utf-8",
                             newline="\n")
        n = somme_ordonnee(len(e) for s in reference["paragraphes"].values() for e in s.values())
        m = somme_ordonnee(len(c) for c in reference["entrees"].values())
        print(f"référence figée : {n} paragraphes gelés, {m} entrées de registres")
        return 0

    pertes = verifier(tous_les_recits=arguments.paragraphes)
    for perte in pertes:
        print(perte)
    print(f"{len(pertes)} perte(s)" if pertes else "rien de perdu")
    return 1 if pertes else 0


if __name__ == "__main__":
    sys.exit(main())
