#!/usr/bin/env python3
"""Confronte au dépôt les chiffres que la prose affirme.

    python scripts/verifier_prose.py              # confronte, sans rien écrire
    python scripts/verifier_prose.py --corriger   # réécrit les chiffres ancrés qui ont dérivé
    python scripts/verifier_prose.py --inventaire # ce qui n'est pas encore déclaré
    python scripts/verifier_prose.py --sondes     # le vocabulaire des sondes

Le problème qu'il traite
------------------------

Le dépôt affirme deux mille cinq cents chiffres en prose, et une vingtaine
seulement étaient tenus par un test. Les autres étaient des souvenirs : la
feuille de route donnait « plus de trois mille lignes » à ``actuel.py``, qui en
faisait 4 251, et « douze mille lignes » au portage, qui en faisait 22 776 ;
le README annonçait un paquet de 2874 Ko quand il en pesait 2944.

Mais le mal n'est pas le chiffre faux, c'est qu'on ne puisse pas savoir. Le
dépôt écrit son ÉTAT et son HISTOIRE dans les mêmes fichiers, dans la même
typographie, sans frontière : « 263 Ko de modèle » est faux aujourd'hui et
était vrai du temps de Pyodide, une ligne plus haut. Un lecteur ne tranche pas,
et un test qui corrigerait ce chiffre abîmerait le récit.

D'où la distinction que ce script rend mécanique, et qui est tout son objet :

``etat``
    La zone décrit ce qui est VRAI AUJOURD'HUI. Tout chiffre y est ancré sur
    une sonde qui le recalcule, et un chiffre nu y est refusé.
``recit``
    La zone raconte ce qui s'est passé un jour : un procès-verbal, juste à sa
    date. Ses chiffres sont gelés, et il ne faut surtout pas les mettre à jour.
``produit``
    La zone est écrite par un script, qui a déjà son test de péremption.
``tenu``
    La zone dit ce qui est vrai aujourd'hui, mais aucune sonde ne sait le
    recalculer — ce qu'une page du site affiche : le test que ``test`` nomme
    la confronte à ce qu'elle décrit, et lui seul la tient. Ni ancrée, ni
    gelée (``controler_tenus``).
``a_declarer``
    Personne n'a encore tranché. Le cliquet de ``zones.yaml`` compte ces
    sections, et ce compte ne peut que décroître.

Chaque document a UN régime, son défaut dans ``zones.yaml`` ; ce qui s'en
écarte — une section, un paragraphe qui raconte au milieu d'un état, un bloc
qu'un script écrit — s'y déclare un à un. La règle est dans
``docs/fraicheur.md``, la décision qui l'a fait naître dans
``docs/decisions/0002-fraicheur-de-la-prose.md``.

L'ancre
-------

Un chiffre ancré porte, autour de lui, la sonde qui le recalcule ::

    `pont.py` fait <!--chiffre:lignes(src/retraite_notionnelle/pont.py)-->4 251<!--/--> lignes

C'est le geste de ``construire_regimes_md.py``, qui écrit ``docs/regimes.md``
entre deux repères — en plus fin : le repère tient dans une phrase au lieu
d'encadrer un tableau, et le commentaire HTML ne se voit ni sur GitHub ni
sur le site.

Une sonde qui arrondit se déclare ::

    <!--chiffre:poids_comprime(moteur/donnees.json)~5%-->310<!--/-->

Un chiffre en toutes lettres s'ancre de même, entier ou demi, et se récrit en
lettres (action 163) ; ``difference`` ancre celui que la prose déduit de deux
autres ::

    servie <!--chiffre:difference(mesure:parametre?nom=age_legal_liberal;valeur:…)-->seize ans et demi<!--/--> plus tard

Ce que le script NE fait pas
----------------------------

Il ne juge pas une phrase, seulement un nombre : « la bascule ne reprend aucun
droit acquis » lui échappe entièrement. C'est l'objet de l'action 34 de la
feuille de route, et les deux se complètent.

Il ne tient un chiffre écrit en toutes lettres que dans une ancre. Hors
d'elle, il le signale dans les zones ``etat`` — « douze mille lignes » est un
chiffre comme un autre, et il avait vieilli de dix mille.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import subprocess
import sys
import unicodedata
from contextlib import nullcontext, suppress
from dataclasses import dataclass
from pathlib import Path

import yaml
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
ZONES = RACINE / "data" / "reference" / "prose" / "zones.yaml"

#: Les consignes d'un dossier, que Claude Code ne charge qu'à la première
#: lecture d'un de ses fichiers (feuille de route, action 135, étape 3 du
#: contexte) : un ``CLAUDE.md`` à un ou deux niveaux sous la racine, hors des
#: dossiers cachés, qui sont à l'outillage et non au dépôt. Plus bas, la
#: recherche descendrait dans les téléchargements de ``data/brut/`` et dans
#: les copies du dépôt que ``.claude/worktrees/`` loge sur un poste.
CONSIGNES = ("*/CLAUDE.md", "*/*/CLAUDE.md")
#: Les règles à portée de chemin, qu'il ne charge qu'à la lecture ou à
#: l'écriture d'un fichier qui leur répond (action 135, « ``CLAUDE.md`` sous
#: 200 lignes ») : les ``.md`` de ce seul dossier caché, à toute profondeur.
#: Des consignes comme celles d'un dossier ; le reste de ``.claude/``, les
#: skills et les agents, reste à l'outillage.
REGLES = ".claude/rules"


def consigne(chemin: str) -> bool:
    """Le ``CLAUDE.md`` d'un dossier, au sens de ``CONSIGNES``, ou une règle à
    portée de chemin, sous ``REGLES``."""
    *dossiers, nom = chemin.split("/")
    if chemin.startswith(f"{REGLES}/"):
        return nom.endswith(".md")
    return (nom == "CLAUDE.md" and 1 <= len(dossiers) <= 2
            and not any(d.startswith(".") for d in dossiers))


def consignes(racine: Path = RACINE) -> list[str]:
    """Les consignes du dépôt hors de sa racine : celles des dossiers, au sens
    de ``CONSIGNES``, et les règles à portée de chemin."""
    return sorted({chemin for motif in (*CONSIGNES, f"{REGLES}/**/*.md")
                   for p in racine.glob(motif)
                   if consigne(chemin := p.relative_to(racine).as_posix())})

# --------------------------------------------------------------------------
# Les sondes : le vocabulaire fermé de ce qu'un chiffre peut affirmer.
# --------------------------------------------------------------------------


def _fichiers(motif: str) -> list[Path]:
    """Les fichiers d'un chemin, d'un motif, ou de plusieurs joints par « + ».

    Un terme précédé de « - » est RETIRÉ de ce que les précédents ont réuni.
    C'est ce qui permet de dire le poids du premier chargement sans y compter
    les modules chargés à la demande : ``moteur/js/*.js - moteur/js/lecture-pdf.js``
    désigne le moteur moins son lecteur de PDF, que le navigateur ne télécharge
    que si quelqu'un dépose un relevé. Sans ce retrait, la phrase du README
    annonçait un poids que le lecteur ne transfère pas.
    """
    reels: list[Path] = []
    retires: list[Path] = []
    # Le séparateur est le signe ENTOURÉ D'ESPACES, et rien d'autre : un nom de
    # fichier porte des traits d'union — « lecture-pdf.js » — et découper sur le
    # signe seul cherchait un fichier nommé « moteur/js/lecture ».
    for terme in re.split(r"\s+(?=[+-]\s)", motif):
        part = terme.strip()
        enlever = part.startswith("-")
        part = part.lstrip("+-").strip()
        if not part:
            continue
        trouves = sorted(RACINE.glob(part)) if any(c in part for c in "*?[") \
            else [RACINE / part]
        morceau = [f for f in trouves if f.is_file()]
        if not morceau:
            raise ValueError(f"aucun fichier pour « {part} »")
        (retires if enlever else reels).extend(morceau)
    return [f for f in reels if f not in retires]


def sonde_lignes(motif: str) -> float:
    """Nombre de lignes du fichier, ou somme sur les fichiers du motif."""
    return somme_ordonnee(len(f.read_text(encoding="utf-8").splitlines()) for f in _fichiers(motif))


def sonde_fichiers(motif: str) -> float:
    """Nombre de fichiers que le motif désigne."""
    return len(_fichiers(motif))


def sonde_poids(motif: str) -> float:
    """Poids en kilo-octets (1024), somme sur les fichiers du motif."""
    return somme_ordonnee(f.stat().st_size for f in _fichiers(motif)) / 1024


def sonde_poids_comprime(motif: str) -> float:
    """Poids en kilo-octets une fois compressé, comme le sert un hébergeur.

    Chaque fichier est compressé pour lui-même, et les tailles s'ajoutent :
    c'est ce que le navigateur télécharge. Compresser leur concaténation
    donnerait un chiffre plus flatteur que la réalité.
    """
    return somme_ordonnee(len(gzip.compress(f.read_bytes())) for f in _fichiers(motif)) / 1024


def _lignes_csv(chemin: str) -> list[dict]:
    """Les lignes de données d'un CSV du dépôt, commentaires écartés.

    Les tables de `data/reference/` portent leur source et leur mode d'emploi
    en tête, derrière des `#` : c'est ainsi que le modèle les lit
    (`charger_serie_annuelle`), et les compter pour des données donnerait,
    sur `duree_assurance_requise.csv`, une dizaine de lignes qui n'existent
    pas.
    """
    with (RACINE / chemin).open(encoding="utf-8") as flux:
        lignes = (ligne for ligne in flux if not ligne.lstrip().startswith("#"))
        return list(csv.DictReader(lignes))


def sonde_lignes_csv(argument: str) -> float:
    """Nombre de lignes de données d'un CSV — ni en-tête ni commentaires.

    ``fichier.csv?regime=agirc|arrco&fiabilite=certifiee`` ne compte que les
    lignes qui passent tous les critères ; ``|`` y sépare les valeurs admises.
    C'est ce que dit une prose qui compte « les valeurs lues chez la caisse ».
    """
    chemin, _, condition = argument.partition("?")
    lignes = _lignes_csv(chemin)
    for critere in filter(None, condition.split("&")):
        champ, _, valeurs = critere.partition("=")
        if lignes and champ not in lignes[0]:
            raise ValueError(f"« {champ} » n'est pas une colonne de {chemin}")
        admises = set(valeurs.split("|"))
        lignes = [l for l in lignes if l[champ] in admises]
    return len(lignes)


def _colonne_csv(argument: str) -> tuple[list[dict], str, float, str]:
    """``fichier.csv:colonne[*facteur][?clé=valeur&…]``, décomposé.

    Le facteur est là pour deux raisons, et elles reviennent partout : le
    dépôt stocke les taux en fraction — `coefficient_minoration.csv` porte
    0,01250 — quand la prose les écrit en pour-cent, et il stocke en montant
    annuel ce que la prose donne au mois. `coefficient*100` et `valeur/12`
    disent ce passage au lieu de le taire.
    """
    if ":" not in argument:
        raise ValueError("il faut « fichier.csv:colonne?clé=valeur »")
    chemin, reste = argument.split(":", 1)
    specification, _, condition = reste.partition("?")
    if "/" in specification:
        colonne, _, diviseur = specification.partition("/")
        facteur = str(1 / float(diviseur))
    else:
        colonne, _, facteur = specification.partition("*")
    lignes = _lignes_csv(chemin)
    if lignes and colonne not in lignes[0]:
        raise ValueError(f"« {colonne} » n'est pas une colonne de {chemin} ; "
                         f"il y a {', '.join(lignes[0])}")
    for critere in filter(None, condition.split("&")):
        champ, _, valeur = critere.partition("=")
        if lignes and champ not in lignes[0]:
            raise ValueError(f"« {champ} » n'est pas une colonne de {chemin}")
        lignes = [l for l in lignes if l[champ] == valeur]
    return lignes, colonne, float(facteur) if facteur else 1.0, chemin


def sonde_cellule(argument: str) -> float:
    """Une cellule d'un CSV : ``fichier.csv:colonne?clé=valeur``.

    C'est ce qui manquait pour ancrer un paramètre de DROIT : la durée requise
    d'une génération, l'âge légal d'une autre, le taux de décote d'un
    trimestre. Ils vivent dans les tables certifiées de
    `data/reference/legislation/`, une ligne par génération ou par année, et
    aucune sonde ne savait y descendre — `limites.md` les recopiait donc à la
    main. Plusieurs critères se joignent par `&`, et la désignation doit
    tomber sur une ligne et une seule : deux lignes, c'est une désignation qui
    ne dit pas ce qu'elle croit dire.
    """
    lignes, colonne, facteur, chemin = _colonne_csv(argument)
    if len(lignes) != 1:
        raise ValueError(f"« {argument} » désigne {len(lignes)} lignes de "
                         f"{chemin}, il en faut une")
    return float(lignes[0][colonne].replace(",", ".")) * facteur


def _bornes_csv(argument: str) -> list[float]:
    lignes, colonne, facteur, chemin = _colonne_csv(argument)
    valeurs = [float(l[colonne].replace(",", ".")) * facteur
               for l in lignes if l[colonne] not in ("", None)]
    if not valeurs:
        raise ValueError(f"« {argument} » ne rend aucune valeur de {chemin}")
    return valeurs


def sonde_minimum(argument: str) -> float:
    """La plus petite valeur d'une colonne : ``fichier.csv:colonne?clé=valeur``.

    Une table de droit se décrit par ses bornes — « 151 → 172 trimestres »,
    « 60 → 64 ans » —, et ce sont elles qui bougent quand une réforme entre.
    """
    return min(_bornes_csv(argument))


def sonde_maximum(argument: str) -> float:
    """La plus grande valeur d'une colonne, mêmes règles que `minimum`."""
    return max(_bornes_csv(argument))


def sonde_distinctes(argument: str) -> float:
    """Combien de valeurs différentes une colonne porte.

    Une table peut ranger en lignes ce que la prose compte en colonnes : les
    coefficients de revalorisation des salaires portés au compte tiennent une
    ligne par couple (circulaire, année de perception), et ce que le lecteur
    veut savoir est le nombre de CIRCULAIRES.
    """
    lignes, colonne, facteur, _ = _colonne_csv(argument)
    return len({l[colonne] for l in lignes})


def sonde_partout(argument: str) -> float:
    """La valeur qu'un champ porte dans toutes les entrées qu'on désigne.

    ``regimes/agirc_arrco.yaml:servi.*.plafond_majoration_enfants`` : le
    plafond de la majoration familiale de l'Agirc-Arrco est écrit dans chaque
    ligne servie de chaque fiche, et la prose l'annonce une fois. La sonde refuse dès que deux
    entrées ne portent pas la même valeur — c'est tout son intérêt : une prose
    qui annonce un nombre unique ment dès qu'il cesse de l'être.
    """
    argument, facteur = _facteur(argument)
    valeurs = _charge(argument)
    valeurs = valeurs if isinstance(valeurs, list) else [valeurs]
    distinctes = {float(v) * facteur for v in valeurs if isinstance(v, (int, float))}
    if not distinctes:
        raise ValueError(f"« {argument} » ne rend aucun nombre")
    if len(distinctes) > 1:
        raise ValueError(f"« {argument} » rend {len(distinctes)} valeurs "
                         f"différentes ({sorted(distinctes)}), pas une")
    return distinctes.pop()


def _descendre(donnees, chemin: str, origine: str):
    """``clé.sous_clé``, et ``*`` pour traverser toutes les entrées d'un cran.

    ``institutions.*.jeux`` rend la réunion des jeux de toutes les
    institutions : le manifeste des sources range ses jeux par institution, et
    leur nombre — le seul qui intéresse le lecteur — ne se lit nulle part sans
    ce passage. Il était écrit en toutes lettres, « cent vingt jeux », pour
    161.
    """
    for rang, cle in enumerate(chemin.split(".")):
        if cle == "*":
            reste = ".".join(chemin.split(".")[rang + 1:])
            suite = donnees.values() if isinstance(donnees, dict) else donnees
            reuni = []
            for branche in suite:
                if not reste:
                    reuni.append(branche)
                    continue
                try:
                    feuille = _descendre(branche, reste, origine)
                except ValueError:
                    continue      # une entrée qui ne porte pas le champ
                reuni += list(feuille) if isinstance(feuille, (list, dict)) \
                    else [feuille]
            if not reuni:
                raise ValueError(f"« {chemin} » ne rend rien dans {origine}")
            return reuni
        if isinstance(donnees, list) and "=" in cle:
            # « code=regime_general » : l'entrée d'une liste qui porte ce champ.
            # Les fiches de régime sont des listes, et leur rang n'y dit rien.
            # Plusieurs critères se joignent par « ; » : une fiche range ses
            # tranches en périodes qui partagent leur année de début, et
            # ``debut=2015;assiette=plafonnee`` désigne celle de la première.
            criteres = [c.partition("=")[::2] for c in cle.split(";")]
            trouves = [e for e in donnees if isinstance(e, dict)
                       and all(str(e.get(champ)) == voulu for champ, voulu in criteres)]
            if len(trouves) != 1:
                raise ValueError(f"« {cle} » désigne {len(trouves)} entrées "
                                 f"dans {origine}, il en faut une")
            donnees = trouves[0]
        elif isinstance(donnees, list):
            donnees = donnees[int(cle)]
        elif cle in donnees:
            donnees = donnees[cle]
        else:
            raise ValueError(f"« {cle} » introuvable dans {origine}")
    return donnees


def _facteur(argument: str) -> tuple[str, float]:
    """``…*100`` ou ``…/12`` en fin d'argument : le changement d'unité.

    Le même que celui des sondes de CSV : une fiche stocke 0,4466 quand la
    prose écrit 44,66 %. Négatif, ``…*-100``, il dit sans signe une baisse
    que le paquet range en écart négatif, comme l'accueil la dit (action 163).
    """
    trouve = re.search(r"([*/])(-?[\d.]+)$", argument)
    if not trouve:
        return argument, 1.0
    nombre = float(trouve.group(2))
    return argument[: trouve.start()], nombre if trouve.group(1) == "*" else 1 / nombre


def _charge(argument: str):
    """``fichier:clé.sous_clé`` ; le fichier peut être un YAML ou un JSON.

    Un cran ``champ=valeur`` choisit, dans une liste, l'entrée qui le porte :
    ``regimes/regime_general.yaml:cotisation.du=2023-01-01.part_salariale``.

    Le fichier peut aussi être un motif, ou plusieurs joints par « + »
    (:func:`_fichiers`) : la clé se lit alors dans chacun, et la sonde réunit
    ce qu'ils rendent, en passant ceux qui ne la portent pas. Depuis que chaque
    régime a son fichier (docs/architecture.md, phase 6), c'est ainsi qu'une
    phrase parle de plusieurs : ``data/reference/regimes/agirc*.yaml``.
    """
    if ":" not in argument:
        raise ValueError("il faut « fichier:clé.sous_clé »")
    chemin, cle = argument.split(":", 1)
    if any(signe in chemin for signe in "*?[") or re.search(r"\s[+-]\s", chemin):
        reuni = []
        for fichier in _fichiers(chemin):
            try:
                valeur = _charge(f"{fichier.relative_to(RACINE)}:{cle}")
            except ValueError:
                continue      # un fichier qui ne porte pas la clé
            reuni += valeur if isinstance(valeur, list) else [valeur]
        if not reuni:
            raise ValueError(f"« {cle} » ne rend rien dans {chemin}")
        return reuni
    donnees = _analyse(chemin)
    return _descendre(donnees, cle, chemin) if cle else donnees


#: Le chargeur C de libyaml quand il est là, comme pour le modèle
#: (``donnees/chargement.py``) : à contenu égal, rien d'autre ne change.
_LECTEUR = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
#: Les fichiers analysés, par leur état sur le disque. Cent ancres en lisent une
#: trentaine, et les analyser à chaque ancre prenait le cinquième du contrôle,
#: une fois les mesures gardées sur le disque. L'arbre est partagé : les sondes
#: le lisent, et aucune ne le modifie.
_ANALYSES: dict[tuple[str, int, int], object] = {}


def _analyse(chemin: str):
    """Le contenu d'un YAML ou d'un JSON du dépôt, analysé une fois tant que le
    fichier ne bouge pas."""
    fichier = RACINE / chemin
    etat = fichier.stat()
    cle = (str(fichier), etat.st_mtime_ns, etat.st_size)
    if cle not in _ANALYSES:
        texte = fichier.read_text(encoding="utf-8")
        _ANALYSES[cle] = json.loads(texte) if chemin.endswith(".json") \
            else yaml.load(texte, Loader=_LECTEUR)
    return _ANALYSES[cle]


def sonde_entrees(argument: str) -> float:
    """Longueur d'une liste ou d'un dictionnaire, filtre optionnel.

    ``fichier:clé`` compte tout ; ``fichier:clé?champ=a|b`` ne compte que les
    entrées dont ``champ`` vaut l'une des valeurs données. C'est ce qui sépare,
    dans l'inventaire, les 89 lignes des 72 régimes calculés. Les conditions se
    croisent par ``&``, et ``champ!=a`` écarte : les dispositifs en vigueur de
    la page Avantages sont ceux d'aucun écart structurel et sans date de fin
    (action 163).
    """
    filtres = []
    if "?" in argument:
        argument, conditions = argument.split("?", 1)
        for condition in conditions.split("&"):
            champ, _, valeurs = condition.partition("=")
            filtres.append((champ.rstrip("!"), champ.endswith("!"), set(valeurs.split("|"))))
    entrees = _charge(argument)
    if not filtres:
        return len(entrees)
    suite = entrees.values() if isinstance(entrees, dict) else entrees
    return somme_ordonnee(1 for e in suite
                          if all((str(e.get(champ)) in valeurs) != ecarte
                                 for champ, ecarte, valeurs in filtres))


def sonde_somme(argument: str) -> float:
    """La somme des nombres qu'un chemin désigne : ``fichier:clé.*.champ``.

    La page Données additionne les valeurs recontrôlées de chaque série du
    paquet, et le parcours cite la somme (action 163) : ``*`` traverse les
    séries, comme pour ``partout``.
    """
    argument, facteur = _facteur(argument)
    valeurs = _charge(argument)
    valeurs = valeurs if isinstance(valeurs, list) else [valeurs]
    nombres = [float(v) for v in valeurs
               if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if not nombres:
        raise ValueError(f"« {argument} » ne rend aucun nombre")
    return somme_ordonnee(nombres) * facteur


def sonde_valeur(argument: str) -> float:
    """Valeur scalaire d'un YAML : ``fichier.yaml:clé.sous_clé``, ``*100`` au besoin."""
    argument, facteur = _facteur(argument)
    valeur = _charge(argument)
    if not isinstance(valeur, (int, float)):
        raise ValueError(f"« {argument} » ne rend pas un nombre mais {type(valeur).__name__}")
    return float(valeur) * facteur


_COMPTE_TESTS: list[float] = []


def sonde_tests(_: str = "") -> float:
    """Nombre de tests que pytest collecte, compté dans un autre processus.

    Dans celui-ci, le compte serait faux dès qu'on lance un sous-ensemble.
    C'était la leçon du test qui tenait le compte du README, que cette sonde a
    rendue disponible à toute la prose. Le compte des tests en est depuis
    sorti (``docs/architecture.md``, § 9.3) : ``tableau_de_bord.py --cout``
    appelle cette sonde pour l'afficher à la demande.
    """
    if not _COMPTE_TESTS:
        collecte = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "pytest", "--collect-only", "-q",
             "-p", "no:cacheprovider", str(RACINE / "tests")],
            capture_output=True, text=True, encoding="utf-8", cwd=RACINE,
        )
        trouve = re.search(r"(\d+) tests? collected", collecte.stdout)
        if not trouve:
            raise ValueError(f"collecte illisible : {collecte.stdout[-300:]}")
        _COMPTE_TESTS.append(float(trouve.group(1)))
    return _COMPTE_TESTS[0]


_PORTAGE: dict[str, float] = {}
#: Le compte parti d'avance (:func:`controler`), que la sonde n'a pas encore lu.
_COMPTE: subprocess.Popen | None = None


def _compter_le_portage() -> subprocess.Popen:
    """``comparer.mjs`` sur le témoin des simulations, dans son processus."""
    return subprocess.Popen(
        ["node", str(RACINE / "tests" / "js" / "comparer.mjs"),
         str(RACINE / "tests" / "temoins" / "simulations.json")],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", cwd=RACINE)


def sonde_portage(quoi: str) -> float:
    """Ce que le JavaScript retrouve des témoins Python, compté par ``node``.

    ``valeurs`` : les nombres que la comparaison confronte ; ``identiques`` :
    la part qui l'est au bit près, en % ; ``pire`` : l'écart relatif maximal,
    en unités de 10⁻¹⁵. C'est le compte rendu de ``tests/js/comparer.mjs`` sur
    ``tests/temoins/simulations.json``, dans un processus à part et une fois
    par exécution, comme ``tests``. Le README en portait deux chiffres qu'il
    avouait ne pas tenir, faute de savoir lancer ``node`` ; le premier était
    devenu sept fois trop petit. ``identiques`` et ``pire`` dépendent de la
    plateforme où ``node`` calcule : seule la CI, sous Linux, les tient
    (``test_aucun_chiffre_ancre_n_a_derive``).
    """
    global _COMPTE
    if not _PORTAGE:
        compte, _COMPTE = _COMPTE or _compter_le_portage(), None
        sortie, erreurs = compte.communicate()
        valeurs = re.search(r"(\d+) valeurs numériques, (\d+) identiques", sortie)
        pire = re.search(r"écart relatif maximal : ([\d.]+e[+-]\d+)", sortie)
        if not (valeurs and pire):
            raise ValueError(f"compte rendu illisible : {sortie[-300:]}{erreurs[-300:]}")
        total, exactes = int(valeurs.group(1)), int(valeurs.group(2))
        _PORTAGE.update(valeurs=float(total), identiques=100 * exactes / total,
                        pire=float(pire.group(1)) * 1e15)
    if quoi not in _PORTAGE:
        raise ValueError(f"« {quoi} » n'est pas compté ; il y a {', '.join(_PORTAGE)}")
    return _PORTAGE[quoi]


def sonde_tenu(nom: str) -> None:
    """Le chiffre est tenu ailleurs, par un test qu'on nomme.

    Rend ``None`` : rien n'est recalculé ici. Mais le test nommé doit exister,
    de sorte qu'on ne puisse pas le supprimer ou le renommer en laissant
    derrière soi un chiffre que plus personne ne tient.
    """
    for fichier in (RACINE / "tests").rglob("*.py"):
        if re.search(rf"^def {re.escape(nom)}\(", fichier.read_text(encoding="utf-8"),
                     re.MULTILINE):
            return None
    raise ValueError(f"aucun test ne s'appelle « {nom} » dans tests/")


def sonde_illustration(_: str = "") -> None:
    """Le nombre est un exemple, pas une affirmation sur le dépôt.

    « un « −12,5 % » deviendrait « −13 % » d'un côté et « −12 % » de l'autre »
    illustre un arrondi ; aucun de ces trois nombres ne prétend décrire quoi
    que ce soit. La limite est celle que l'action 34 de la feuille de route
    pose pour les affirmations du site, et elle se tient en relecture : est une
    illustration ce qui ne peut pas devenir faux.
    """
    return None


def sonde_a_verifier(raison: str) -> None:
    """Personne ne tient ce chiffre, et voici pourquoi — une dette, comptée.

    C'est l'aveu, pas l'échappatoire : le cliquet de ``zones.yaml`` compte ces
    ancres et ne les laisse que décroître. Une zone d'état peut donc être
    déclarée avant que tous ses chiffres soient calculables, sans que le dépôt
    oublie lesquels ne le sont pas.
    """
    if len(raison) < 15:
        raise ValueError("un « à vérifier » sans raison lisible n'en est pas un")
    return None


def sonde_mesure(argument: str) -> float:
    """Ce que le modèle calcule : ``nom?clé=valeur``, voir `mesures_prose.py`.

    Les autres sondes lisent le dépôt ; celle-ci lit le MODÈLE — un écart de
    pension, un coût en milliards, une part de PIB. C'est la matière des six
    résultats du README et du §5 de `limites.md`, qu'aucune table ne porte et
    que la prose recopiait d'une exécution.
    """
    return _mesures().mesurer(argument)


def sonde_difference(argument: str) -> float:
    """Deux sondes, la seconde ôtée de la première : ``mesure:…;valeur:…``.

    Pour un chiffre que la prose déduit de deux autres qu'elle ancre déjà :
    la pension du militaire, « servie seize ans et demi plus tard », 65 − 48,5
    (action 163). Ancré sur les deux, il les suit, quand une soustraction
    faite à la main ne suivait rien.
    """
    premier, second = (_lire_sonde(partie) for partie in argument.split(";"))
    return premier - second


def _lire_sonde(citee: str) -> float:
    """``nom:argument`` : ce que rend la sonde ``nom``, qui doit recalculer."""
    nom, _, argument = citee.partition(":")
    valeur = SONDES[nom](argument)
    if valeur is None:
        raise ValueError(f"{nom}({argument}) ne recalcule rien")
    return valeur


def _mesures():
    """Le module des mesures, que ``scripts/`` porte."""
    dossier = str(RACINE / "scripts")
    if dossier not in sys.path:
        sys.path.insert(0, dossier)
    import mesures_prose

    return mesures_prose


SONDES = {
    "tenu": sonde_tenu,
    "illustration": sonde_illustration,
    "a_verifier": sonde_a_verifier,
    "lignes": sonde_lignes,
    "fichiers": sonde_fichiers,
    "poids": sonde_poids,
    "poids_comprime": sonde_poids_comprime,
    "lignes_csv": sonde_lignes_csv,
    "cellule": sonde_cellule,
    "minimum": sonde_minimum,
    "maximum": sonde_maximum,
    "distinctes": sonde_distinctes,
    "partout": sonde_partout,
    "entrees": sonde_entrees,
    "somme": sonde_somme,
    "valeur": sonde_valeur,
    "tests": sonde_tests,
    "portage": sonde_portage,
    "mesure": sonde_mesure,
    "difference": sonde_difference,
}

# --------------------------------------------------------------------------
# Lire les chiffres de la prose.
# --------------------------------------------------------------------------

#: Ce qui fait d'un nombre une affirmation, et non une date ou une référence.
UNITES = (
    "%", "€", "Ko", "Mo", "Go",
    "lignes?", "tests?", "régimes?", "statuts?", "fiches?", "valeurs?",
    "fichiers?", "sections?", "colonnes?", "cellules?", "pages?", "caractères?",
    "entrées?", "sources?", "séries?", "cas types?", "scénarios?",
    "millions?", "milliards?", "points?", "ans", "trimestres?",
    "secondes?", "minutes?", "heures?",
)
_UNITE = "|".join(UNITES)

#: Un nombre : « 4 251 », « 79,5 », « −28 », « 2874 », « 11 975,57 ». Le
#: séparateur de milliers du dépôt est l'espace ordinaire. La décimale
#: manquait au premier motif, et « 7 603,41 » se lisait donc comme DEUX
#: nombres — l'ancre le refusait, et une correction en aurait fait « 7 603 ».
#: L'espace insécable et l'espace fine, que la prose emploie aussi — « 1 569 € »
#: —, devaient être dans la classe ; ils y étaient devenus deux espaces
#: ordinaires, et « 1 569 » se lisait lui aussi comme deux nombres.
_NOMBRE = r"[−+-]?\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:,\d+)?|[−+-]?\d+(?:,\d+)?"

_ESPACE = r"[ \t]*\n?[ \t]*"   # la coupe de ligne, jamais le blanc de paragraphe
CHIFFRE = re.compile(rf"(?<![\w.-])({_NOMBRE}){_ESPACE}({_UNITE})(?![\w'’])")

#: Les mêmes, en toutes lettres, hors d'une ancre : rien ne les tient.
_LETTRES = (r"(?:un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|"
            r"treize|quatorze|quinze|seize|vingt|trente|quarante|cinquante|"
            r"soixante|cent|cents|mille|million|millions|milliard|milliards)")
CHIFFRE_LETTRES = re.compile(
    rf"\b((?:{_LETTRES}[- ]){{0,3}}(?:mille|million|millions|milliard|milliards|cents?))"
    rf"{_ESPACE}(?:de{_ESPACE})?({_UNITE})(?![\w'’])", re.IGNORECASE)

ANCRE = re.compile(r"<!--chiffre:(\w+)\(([^)]*)\)(?:~([\d,.]+)%)?-->(.*?)<!--/-->", re.DOTALL)

#: Les mots d'un nombre en lettres, et ce que chacun vaut. « cent » et
#: « mille » multiplient ; « vingt » derrière « quatre » fait quatre-vingts.
_VALEURS_LETTRES = {
    "zéro": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5,
    "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12,
    "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16, "vingt": 20,
    "vingts": 20, "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60,
    "cent": 100, "cents": 100, "mille": 1000,
}
#: Les mêmes, les plus longs d'abord, tels que ``fusionner.py`` les recopie.
_MOTS_NOMBRE = ("cinquante|quarante|quatorze|soixante|quatre|quinze|treize|trente|"
                "vingts|douze|seize|trois|vingt|cents|mille|zéro|deux|cinq|sept|huit|"
                "neuf|onze|cent|une|six|dix|un")
#: Le nombre en lettres que tient une ancre (action 163) : des mots de nombre
#: liés par des espaces, des traits d'union ou « et », puis, plus loin dans
#: l'ancre, « et demi » quand il le dit — « seize ans et demi ».
LETTRES_ANCREES = re.compile(
    rf"\b(?:{_MOTS_NOMBRE})(?:(?:[- ]et)?[- ](?:{_MOTS_NOMBRE}))*\b", re.IGNORECASE)
DEMI = re.compile(r"\s+et\s+demie?\b", re.IGNORECASE)


def _blocs_de_code(texte: str) -> set[int]:
    """Les lignes d'un bloc clôturé. Une ancre y est une citation de syntaxe,
    pas une ancre : `docs/fraicheur.md` montre la forme de l'ancre, et il ne
    faut pas que le contrôle aille chercher le fichier qu'elle nomme."""
    dedans, lignes = False, set()
    for numero, ligne in enumerate(texte.split("\n"), 1):
        if ligne.lstrip().startswith("```"):
            dedans = not dedans
            lignes.add(numero)
        elif dedans:
            lignes.add(numero)
    return lignes


def _nettoyer(texte: str) -> str:
    """Masque ce qui n'est pas de la prose, sans déplacer un seul caractère.

    Les blocs et les incises de code portent des numéros d'article, des
    options et des extraits de sortie ; les adresses portent des ancres. Rien
    de tout cela n'est une affirmation, et tout y ressemble.
    """
    lignes = texte.split("\n")
    dans_bloc = False
    for i, ligne in enumerate(lignes):
        if ligne.lstrip().startswith("```"):
            dans_bloc = not dans_bloc
            lignes[i] = " " * len(ligne)
            continue
        if dans_bloc or ligne.startswith("    ") or ligne.startswith("\t"):
            lignes[i] = " " * len(ligne)
    texte = "\n".join(lignes)
    for motif in (r"`[^`\n]*`", r"<!--.*?-->", r"\]\([^)\s]*\)", r"https?://\S+"):
        texte = re.sub(motif, lambda m: " " * len(m.group(0)), texte, flags=re.DOTALL)
    return texte


# --------------------------------------------------------------------------
# Découper un document en sections, et savoir de quelle zone chacune relève.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Section:
    titre: str          # le titre sans ses dièses, « (préambule) » avant le premier
    debut: int          # numéro de la première ligne, à partir de 1
    fin: int            # numéro de la dernière ligne, incluse


def decouper(texte: str) -> list[Section]:
    """Les sections du document, titre par titre.

    Un ``#`` dans un bloc de code clôturé est un commentaire de programme, pas
    un titre : le README en porte neuf, qui ouvraient autant de sections
    fantômes — « Le cas général : grille cas type × génération » est une ligne
    de Python. Elles gonflaient le cliquet et, plus grave, coupaient la
    section réelle qui les contient : un régime déclaré sur elle ne valait
    alors que jusqu'au premier commentaire.
    """
    lignes = texte.split("\n")
    citations = _blocs_de_code(texte)
    marques = [(i, re.match(r"(#{1,6}) (.+)", l)) for i, l in enumerate(lignes, 1)
               if i not in citations]
    titres = [(i, m.group(2).strip()) for i, m in marques if m]
    sections, debut_corps = [], titres[0][0] if titres else len(lignes) + 1
    if debut_corps > 1:
        sections.append(Section("(préambule)", 1, debut_corps - 1))
    for rang, (ligne, titre) in enumerate(titres):
        fin = titres[rang + 1][0] - 1 if rang + 1 < len(titres) else len(lignes)
        sections.append(Section(titre, ligne, fin))
    return sections


class Zonage:
    """La déclaration de ``zones.yaml``, interrogeable ligne par ligne."""

    def __init__(self, declaration: dict):
        self.fichiers = declaration.get("fichiers", {}) or {}
        self.cliquet = declaration.get("cliquet", {}) or {}

    def regime(self, fichier: str, section: Section) -> str:
        regle = self.fichiers.get(fichier)
        if regle is None:
            return "a_declarer"
        return (regle.get("sections", {}) or {}).get(
            section.titre, regle.get("defaut", "a_declarer"))

    def prefixes_recit(self, fichier: str) -> list[str]:
        regle = self.fichiers.get(fichier) or {}
        return regle.get("paragraphes_recit", []) or []

    def blocs_produits(self, fichier: str) -> list[str]:
        """Les repères dont un script écrit le contenu.

        Un tableau que `construire_tableaux_md.py` réécrit depuis le modèle
        n'a pas à porter une ancre par cellule : il est tenu par son script et
        par le test qui refuse une prose périmée — c'est le régime `produit`,
        mais sur un BLOC au lieu d'une section entière, parce qu'un document
        mêle la prose et ce qui se calcule.
        """
        regle = self.fichiers.get(fichier) or {}
        return regle.get("blocs_produits", []) or []

    def faute_de_tenu(self, fichier: str, lire) -> str | None:
        """Ce qui empêche le test nommé (``test``) de tenir ce que le document
        a de `tenu`, ou rien s'il le tient.

        Le test est un fichier ``tests/test_*.py``, que la suite joue, et il
        nomme le document. ``lire`` rend le texte d'un fichier du dépôt, ou
        ``None`` : le répertoire de travail ici, une révision aussi pour
        ``conservation.py``, qui gèle comme un récit ce qu'un test ne tient pas.
        """
        regle = self.fichiers.get(fichier) or {}
        test = regle.get("test")
        if "tenu" not in {regle.get("defaut"), *(regle.get("sections") or {}).values()}:
            return (None if test is None else
                    f"zones.yaml lui nomme le test {test}, et rien n'y est `tenu`")
        if test is None:
            return "`tenu`, sans test nommé : ajouter test: tests/test_….py"
        joue = (test.startswith("tests/") and Path(test).name.startswith("test_")
                and test.endswith(".py"))
        texte = lire(test) if joue else None
        if texte is None:
            return f"`tenu` par {test}, qui n'est pas un fichier de tests que la suite joue"
        if Path(fichier).name not in texte:
            return f"`tenu` par {test}, qui ne nomme pas {Path(fichier).name}"
        return None


def lignes_produites(lignes: list[str], reperes: list[str]) -> set[int]:
    """Les lignes qu'un script écrit, repère par repère.

    Les deux lignes de repère comprises : elles ne portent pas de chiffre, et
    les inclure évite d'avoir à dire de quel côté elles tombent.
    """
    produites: set[int] = set()
    for repere in reperes:
        debut, fin = f"<!-- {repere}:debut -->", f"<!-- {repere}:fin -->"
        dedans = False
        for numero, ligne in enumerate(lignes, 1):
            if ligne.strip() == debut:
                dedans = True
            if dedans:
                produites.add(numero)
            if ligne.strip() == fin:
                dedans = False
    return produites


def paragraphes_geles(lignes: list[str], prefixes: list[str]) -> set[int]:
    """Les lignes d'un procès-verbal enclavé dans une section d'état.

    « **Ce que ça a déplacé.** » ouvre, dans une action de la feuille de route,
    un paragraphe qui date : ses chiffres sont ceux du jour où l'action a été
    faite, et les rafraîchir serait réécrire l'histoire.
    """
    if not prefixes:
        return set()
    geles, gele = set(), False
    for numero, ligne in enumerate(lignes, 1):
        # Un paragraphe peut être la suite d'un point de liste, en retrait :
        # le préfixe se cherche après l'indentation.
        if any(ligne.lstrip().startswith(prefixe) for prefixe in prefixes):
            gele = True
        elif not ligne.strip():
            gele = False
        elif ligne.startswith("#"):
            gele = False
        if gele:
            geles.add(numero)
    return geles


# --------------------------------------------------------------------------
# Confronter.
# --------------------------------------------------------------------------


@dataclass
class Anomalie:
    fichier: str
    ligne: int
    genre: str      # « derive », « sonde », « nu », « lettres », « section »,
                    # « cliquet », « tenu »
    message: str
    mesure: str = ""  # celle dont la valeur a dérivé : « portage(identiques) »


def _en_nombre(texte: str) -> float:
    return float(unicodedata.normalize("NFKC", texte)
                 .replace("−", "-").replace(" ", "").replace(" ", "")
                 .replace(",", "."))


def _ecrire_comme(valeur: float, modele: str) -> str:
    """Réécrit une valeur dans la typographie du chiffre qu'elle remplace."""
    decimales = len(modele.split(",")[1]) if "," in modele else 0
    rendu = f"{valeur:.{decimales}f}"
    signe, chiffres = ("-", rendu[1:]) if rendu.startswith("-") else ("", rendu)
    entier, _, fraction = chiffres.partition(".")
    separateur = next((e for e in (" ", "\u00a0", "\u202f") if e in modele), "")
    if separateur:
        entier = separateur.join(
            [entier[: len(entier) % 3 or 3]]
            + [entier[i:i + 3] for i in range(len(entier) % 3 or 3, len(entier), 3)]
        )
    # Un chiffre écrit avec un signe typographique — « −1,13 », « +7,96 » —
    # est un chiffre SIGNÉ : il garde un signe, quel que soit celui que la
    # valeur prend. Le trait d'union, lui, ne sert qu'aux négatifs.
    if modele[:1] in ("−", "+"):
        signe = "−" if signe else "+"
    return f"{signe}{entier}" + (f",{fraction}" if fraction else "")


_UNITES_LETTRES = ("zéro un deux trois quatre cinq six sept huit neuf dix onze douze "
                   "treize quatorze quinze seize dix-sept dix-huit dix-neuf").split()
_DIZAINES_LETTRES = ("", "", "vingt", "trente", "quarante", "cinquante", "soixante",
                     "soixante", "quatre-vingt", "quatre-vingt")


def en_lettres(nombre: int, final: bool = True) -> str:
    """Un entier de zéro à 999 999, en lettres, dans l'orthographe d'avant 1990
    que le dépôt écrit : « vingt et un », « quatre-vingts », « deux cent mille ».
    ``final=False`` pour ce que « mille » suit, qui ne prend pas d'« s »."""
    if not 0 <= nombre < 1_000_000:
        raise ValueError(f"{nombre} ne s'écrit pas en lettres ici")
    if nombre >= 1000:
        milliers, reste = divmod(nombre, 1000)
        tete = "mille" if milliers == 1 else f"{en_lettres(milliers, final=False)} mille"
        return tete + (f" {en_lettres(reste)}" if reste else "")
    if nombre >= 100:
        centaines, reste = divmod(nombre, 100)
        tete = "cent" if centaines == 1 else f"{_UNITES_LETTRES[centaines]} cent"
        if reste:
            return f"{tete} {en_lettres(reste, final)}"
        return tete + ("s" if centaines > 1 and final else "")
    if nombre < 20:
        return _UNITES_LETTRES[nombre]
    dizaine, unite = divmod(nombre, 10)
    if dizaine in (7, 9):           # soixante-dix, quatre-vingt-dix : la dizaine porte dix
        unite += 10
    tete = _DIZAINES_LETTRES[dizaine]
    if unite == 0:
        return tete + ("s" if dizaine == 8 and final else "")
    if unite in (1, 11) and dizaine < 8:
        return f"{tete} et {_UNITES_LETTRES[unite]}"
    return f"{tete}-{_UNITES_LETTRES[unite]}"


def lettres_en_nombre(texte: str) -> int:
    """Le nombre que disent des mots en lettres, traits d'union ou non."""
    total = groupe = 0
    for mot in re.split(r"[- ]+", texte.strip().lower()):
        if mot == "et":
            continue
        valeur = _VALEURS_LETTRES[mot]
        if valeur == 100:
            groupe = (groupe or 1) * 100
        elif valeur == 1000:
            total, groupe = total + (groupe or 1) * 1000, 0
        elif valeur == 20 and groupe % 100 == 4:     # quatre-vingt(s)
            groupe += 76
        else:
            groupe += valeur
    return total + groupe


def _lire_lettres(ecrit: str) -> tuple[re.Match, float, bool] | None:
    """Le nombre en lettres d'une ancre, sa valeur, et s'il dit la demie."""
    mots = LETTRES_ANCREES.search(ecrit)
    if mots is None:
        return None
    demie = DEMI.search(ecrit, mots.end()) is not None
    return mots, lettres_en_nombre(mots.group(0)) + (0.5 if demie else 0), demie


def _ecrire_en_lettres(valeur: float, ecrit: str, mots: re.Match) -> str:
    """Récrit en lettres le contenu d'une ancre : les mots du nombre changent,
    l'unité reste, et « et demi » s'en va quand la valeur tombe juste."""
    entier = int(valeur)
    lettres = en_lettres(entier)
    if mots.group(0)[:1].isupper():
        lettres = lettres[:1].upper() + lettres[1:]
    reste = ecrit[mots.end():]
    if valeur == entier:
        reste = DEMI.sub("", reste, count=1)
    return ecrit[:mots.start()] + lettres + reste


def verifier_ancres(fichier: str, texte: str, sondes: dict | None = None
                    ) -> tuple[str, list[Anomalie]]:
    """Recalcule chaque chiffre ancré, par ``sondes`` ou par toutes ; rend le
    texte corrigé et les écarts."""
    sondes = sondes or SONDES
    anomalies: list[Anomalie] = []
    citations = _blocs_de_code(texte)

    def remplacer(trouve: re.Match) -> str:
        nom, argument, tolerance, ecrit = trouve.groups()
        ligne = texte[: trouve.start()].count("\n") + 1
        if ligne in citations:
            return trouve.group(0)
        if nom not in sondes:
            anomalies.append(Anomalie(fichier, ligne, "sonde",
                                      f"sonde inconnue « {nom} » ; "
                                      f"vocabulaire : {', '.join(sorted(SONDES))}"))
            return trouve.group(0)
        try:
            attendu = sondes[nom](argument)
        except Exception as souci:                      # noqa: BLE001
            anomalies.append(Anomalie(fichier, ligne, "sonde",
                                      f"{nom}({argument}) ne répond pas : {souci}"))
            return trouve.group(0)
        if attendu is None:      # tenu ailleurs, illustration, ou dette avouée
            return trouve.group(0)

        def poser(contenu: str) -> str:
            # Le remplacement porte sur le CONTENU de l'ancre, jamais sur sa
            # sonde : « 0 » provisoire autour de ``annee=2070`` réécrivait
            # l'argument en « annee=251170 », premier « 0 » venu.
            debut, fin = trouve.span(4)
            return (trouve.group(0)[: debut - trouve.start()] + contenu
                    + trouve.group(0)[fin - trouve.start():])

        marge = float(tolerance.replace(",", ".")) / 100 if tolerance else 0.0
        nombres = re.findall(_NOMBRE, ecrit)
        lettres = None if nombres else _lire_lettres(ecrit)
        if lettres is not None:
            mots, dit, demie = lettres
            # Les lettres disent l'entier, ou la demie quand elles l'écrivent.
            attendu = round(attendu * 2) / 2 if demie else round(attendu)
            if abs(dit - attendu) <= max(marge * abs(attendu), 10 ** -9):
                return trouve.group(0)
            if not 0 <= attendu < 1_000_000:
                anomalies.append(Anomalie(
                    fichier, ligne, "derive",
                    f"la prose dit « {ecrit} », {nom}({argument}) en donne "
                    f"{attendu:g}, qui ne s'écrit pas en lettres", mesure=f"{nom}({argument})"))
                return trouve.group(0)
            contenu = _ecrire_en_lettres(attendu, ecrit, mots)
            anomalies.append(Anomalie(
                fichier, ligne, "derive",
                f"la prose dit « {ecrit} », {nom}({argument}) en donne « {contenu} »",
                mesure=f"{nom}({argument})"))
            return poser(contenu)
        if len(nombres) != 1:
            anomalies.append(Anomalie(fichier, ligne, "derive",
                                      f"l'ancre {nom}({argument}) entoure "
                                      f"{len(nombres)} nombres, il en faut un"))
            return trouve.group(0)
        dit = _en_nombre(nombres[0])
        # La prose arrondit : « 670 Ko » est juste pour 670,42. On compare donc
        # à la précision qu'elle s'est donnée, et pas au-delà.
        decimales = len(nombres[0].split(",")[1]) if "," in nombres[0] else 0
        attendu = round(attendu, decimales)
        if abs(dit - attendu) <= max(marge * abs(attendu), 10 ** -9):
            return trouve.group(0)
        juste = _ecrire_comme(attendu, nombres[0])
        anomalies.append(Anomalie(
            fichier, ligne, "derive",
            f"la prose dit {nombres[0]}, {nom}({argument}) en donne {juste}",
            mesure=f"{nom}({argument})"))
        return poser(ecrit.replace(nombres[0], juste, 1))

    return ANCRE.sub(remplacer, texte), anomalies


#: Les sondes qui recalculent par le modèle, node ou pytest : ``ancres_muettes``
#: ne les interroge pas, la fabrique le fait.
SONDES_DU_MODELE = frozenset({"mesure", "portage", "tests", "difference"})


def _valeurs_du_temoin(quoi: str) -> float | None:
    """``portage(valeurs)`` sans rien simuler : les nombres que ``comparer.mjs``
    confronte sont ceux du témoin qu'il relit. Le reste attend ``node``."""
    if quoi != "valeurs":
        return None

    def nombres(valeur) -> int:
        if isinstance(valeur, dict):
            valeur = list(valeur.values())
        if isinstance(valeur, list):
            return somme_ordonnee(nombres(v) for v in valeur)
        return int(isinstance(valeur, (int, float)) and not isinstance(valeur, bool))

    temoins = json.loads((RACINE / "tests" / "temoins" / "simulations.json")
                         .read_text(encoding="utf-8"))
    return float(nombres([t["resultat"] for t in temoins.values() if "erreur" not in t]))


#: Les mêmes sondes, dont se taisent, comme une illustration, celles qui
#: calculent ou ne corrigent rien : ce que ``--legers`` recalcule.
SONDES_LEGERES = {nom: (lambda _: None) if nom in SONDES_DU_MODELE | {"tenu"} else sonde
                  for nom, sonde in SONDES.items()} | {"portage": _valeurs_du_temoin}


def corriger_les_legers(zonage: Zonage) -> list[str]:
    """Corrige les chiffres ancrés qui se lisent — un poids, un décompte, une
    cellule —, et rend les documents réécrits. Elle ne refuse rien : le contrôle
    entier, que la fabrique passe après elle, a le dernier mot."""
    reecrits = []
    for fichier in documents(zonage):
        chemin = RACINE / fichier
        if not chemin.exists():
            continue
        texte = chemin.read_text(encoding="utf-8")
        corrige, _ = verifier_ancres(fichier, texte, SONDES_LEGERES)
        if corrige != texte:
            chemin.write_text(corrige, encoding="utf-8", newline="\n")
            reecrits.append(fichier)
    return reecrits


def ancres_muettes(fichier: str, texte: str) -> list[Anomalie]:
    """Les ancres dont la sonde est inconnue ou ne répond pas, parmi celles qui
    lisent le dépôt : quelques secondes, sans rien recalculer du modèle, ni
    comparer la valeur à la prose (``tests/test_prose_ancres.py``)."""
    anomalies: list[Anomalie] = []
    citations = _blocs_de_code(texte)
    for trouve in ANCRE.finditer(texte):
        nom, argument = trouve.group(1), trouve.group(2)
        ligne = texte.count("\n", 0, trouve.start()) + 1
        if ligne in citations or nom in SONDES_DU_MODELE:
            continue
        if nom not in SONDES:
            anomalies.append(Anomalie(fichier, ligne, "sonde", f"sonde inconnue « {nom} »"))
            continue
        try:
            SONDES[nom](argument)
        except Exception as souci:                      # noqa: BLE001
            anomalies.append(Anomalie(fichier, ligne, "sonde",
                                      f"{nom}({argument}) ne répond pas : {souci}"))
    return anomalies


def verifier_zones(fichier: str, texte: str, zonage: Zonage) -> list[Anomalie]:
    """Dans une zone d'état, un chiffre nu est une promesse que rien ne tient."""
    anomalies: list[Anomalie] = []
    lignes = texte.split("\n")
    # Un chiffre ancré est déjà tenu : on efface l'ancre AVEC son contenu, et
    # sans bouger un caractère, pour que le reste du texte reste contrôlé.
    masque = _nettoyer(ANCRE.sub(lambda m: " " * len(m.group(0)), texte))
    geles = paragraphes_geles(lignes, zonage.prefixes_recit(fichier))
    geles |= lignes_produites(lignes, zonage.blocs_produits(fichier))
    regle = zonage.fichiers.get(fichier)
    declarees = set((regle or {}).get("sections", {}) or {})
    etat = set()
    for section in decouper(texte):
        if regle is not None and section.titre in declarees:
            declarees.discard(section.titre)
        if zonage.regime(fichier, section) == "etat":
            etat.update(range(section.debut, section.fin + 1))
    a_tenir = etat - geles
    for motif, genre, dire in (
        (CHIFFRE, "nu", "n'est ancré sur rien"),
        (CHIFFRE_LETTRES, "lettres",
         ": un chiffre en toutes lettres s'ancre comme un autre"),
    ):
        for trouve in motif.finditer(masque):
            numero = masque[: trouve.start()].count("\n") + 1
            if numero not in a_tenir:
                continue
            ecrit = " ".join(trouve.group(0).split())
            anomalies.append(Anomalie(fichier, numero, genre, f"« {ecrit} » {dire}"))
    for orpheline in sorted(declarees):
        anomalies.append(Anomalie(fichier, 0, "section",
                                  f"zones.yaml déclare « {orpheline} », "
                                  "qui n'est plus dans le document"))
    return anomalies


def documents(zonage: Zonage) -> list[str]:
    """Les documents soumis au contrôle : ceux que zones.yaml énumère."""
    return sorted(zonage.fichiers)


def inventorier(zonage: Zonage) -> dict[str, list[str]]:
    """Les sections dont personne n'a encore dit ce qu'elles affirment."""
    reste: dict[str, list[str]] = {}
    for fichier in documents(zonage):
        chemin = RACINE / fichier
        if not chemin.exists():
            continue
        texte = chemin.read_text(encoding="utf-8")
        titres = [s.titre for s in decouper(texte)
                  if zonage.regime(fichier, s) == "a_declarer"]
        if titres:
            reste[fichier] = titres
    return reste


def mesures_citees(texte: str) -> list[str]:
    """Les arguments des ancres ``mesure`` du texte, hors des blocs de code, et
    des mesures qu'une ``difference`` cite."""
    citations = _blocs_de_code(texte)
    citees = []
    for trouve in ANCRE.finditer(texte):
        if texte.count("\n", 0, trouve.start()) + 1 in citations:
            continue
        if trouve.group(1) == "mesure":
            citees.append(trouve.group(2))
        elif trouve.group(1) == "difference":
            citees += [partie.partition(":")[2] for partie in trouve.group(2).split(";")
                       if partie.partition(":")[0] == "mesure"]
    return citees


def controler(zonage: Zonage, corriger: bool) -> tuple[list[Anomalie], list[str]]:
    """Confronte chaque document déclaré ; rend les anomalies, et les documents
    réécrits si ``corriger``.

    Les mesures que les documents citent se calculent dans une même campagne
    (``mesures_prose.campagne``) : leurs calculs lourds, le coût agrégé et ses
    variantes, se font d'avance et ensemble, ou se relisent de la mémoire du
    disque quand ni le modèle ni ses données n'ont bougé. Le compte que
    ``portage(…)`` cite tourne pendant ce temps, dans son processus.
    """
    global _COMPTE
    anomalies: list[Anomalie] = []
    reecrits: list[str] = []
    textes: dict[str, str] = {}
    for fichier in documents(zonage):
        chemin = RACINE / fichier
        if not chemin.exists():
            anomalies.append(Anomalie(fichier, 0, "section",
                                      "zones.yaml déclare un fichier absent"))
            continue
        textes[fichier] = chemin.read_text(encoding="utf-8")
    mesures = [argument for texte in textes.values() for argument in mesures_citees(texte)]
    du_portage = [fichier for fichier, texte in textes.items() if "chiffre:portage(" in texte]
    if du_portage and not _PORTAGE:
        with suppress(OSError):          # sans node, la sonde le dira
            _COMPTE = _compter_le_portage()
    try:
        with _mesures().campagne(mesures) if mesures else nullcontext():
            # Ceux qui lisent le compte en dernier : ils l'attendent moins.
            for fichier in sorted(textes, key=du_portage.__contains__):
                texte = textes[fichier]
                corrige, ecarts = verifier_ancres(fichier, texte)
                anomalies += ecarts
                anomalies += verifier_zones(fichier, texte, zonage)
                if corriger and corrige != texte:
                    (RACINE / fichier).write_text(corrige, encoding="utf-8", newline="\n")
                    reecrits.append(fichier)
    finally:
        if _COMPTE is not None:          # que rien n'a lu : il s'arrête avec le contrôle
            _COMPTE.kill()
            _COMPTE.communicate()
            _COMPTE = None
    return anomalies, reecrits


def faire_les_calculs(zonage: Zonage) -> None:
    """Les calculs lourds que les mesures des documents attendent, que la mémoire
    garde, sans rien confronter : la fabrique les joue dès son début."""
    textes = [(RACINE / fichier).read_text(encoding="utf-8")
              for fichier in documents(zonage) if (RACINE / fichier).exists()]
    with _mesures().campagne([m for texte in textes for m in mesures_citees(texte)]):
        pass


def compter_dettes() -> int:
    """Les ancres ``a_verifier`` du dépôt : ce qu'on s'est avoué devoir."""
    total = 0
    for fichier in (sorted(RACINE.glob("*.md")) + sorted((RACINE / "docs").glob("*.md"))
                    + sorted((RACINE / "docs" / "limites").glob("*.md"))
                    + sorted((RACINE / "proposition").rglob("*.md"))
                    + [RACINE / chemin for chemin in consignes()]):
        texte = fichier.read_text(encoding="utf-8")
        citations = _blocs_de_code(texte)
        for trouve in ANCRE.finditer(texte):
            if texte[: trouve.start()].count("\n") + 1 in citations:
                continue
            total += trouve.group(1) == "a_verifier"
    return total


def _cliquet(nom: str, reel: int, inscrit, quoi: str, remede: str) -> list[Anomalie]:
    if inscrit is None:
        return [Anomalie("zones.yaml", 0, "cliquet",
                         f"le cliquet n'est pas posé : ajouter cliquet.{nom}: {reel}")]
    if reel > inscrit:
        return [Anomalie("zones.yaml", 0, "cliquet",
                         f"{reel} {quoi}, le cliquet en admet {inscrit} : {remede}")]
    if reel < inscrit:
        return [Anomalie("zones.yaml", 0, "cliquet",
                         f"{reel} {quoi} et le cliquet en admet encore "
                         f"{inscrit} : l'abaisser à {reel}")]
    return []


def controler_cliquet(zonage: Zonage) -> list[Anomalie]:
    """Le compte des sections non déclarées ne peut que décroître.

    C'est la seule clause qui fasse avancer le dépôt sans qu'on y pense : une
    session qui ajoute une section la déclare, et celle qui en déclare une
    vieille abaisse le cliquet. Le jour où il tombe à zéro, plus un chiffre du
    dépôt n'est un souvenir.
    """
    return (
        _cliquet("sections_a_declarer",
                 somme_ordonnee(len(t) for t in inventorier(zonage).values()),
                 zonage.cliquet.get("sections_a_declarer"),
                 "sections ne sont pas déclarées",
                 "les déclarer dans zones.yaml (--inventaire les liste)")
        + _cliquet("chiffres_a_verifier", compter_dettes(),
                   zonage.cliquet.get("chiffres_a_verifier"),
                   "chiffres portent une ancre « a_verifier »",
                   "leur donner une sonde qui les recalcule")
    )


def controler_tenus(zonage: Zonage) -> list[Anomalie]:
    """Ce qui est `tenu` nomme le test qui le tient, et ce test le lit.

    Ni ancrée ni gelée, une zone `tenu` n'a que son test : sans test nommé,
    ou nommé sans qu'il lise le document, plus rien ne la tiendrait.
    ``scripts/conservation.py`` la gèle alors comme un récit, pour que le
    régime ne soit pas la porte par où un récit sortirait du gel, et ce
    contrôle le dit. Un test que ``zones.yaml`` nomme pour un document où
    rien n'est `tenu` est un divorce, comme une section déclarée qui n'existe
    plus.
    """
    def lire(chemin: str) -> str | None:
        fichier = RACINE / chemin
        return fichier.read_text(encoding="utf-8") if fichier.is_file() else None

    anomalies: list[Anomalie] = []
    for fichier in sorted(zonage.fichiers):
        faute = zonage.faute_de_tenu(fichier, lire)
        if faute:
            anomalies.append(Anomalie(fichier, 0, "tenu", faute))
    return anomalies


# --------------------------------------------------------------------------


def charger_zonage() -> Zonage:
    return Zonage(yaml.safe_load(ZONES.read_text(encoding="utf-8")))


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    analyseur.add_argument("--corriger", action="store_true",
                           help="réécrire les chiffres ancrés qui ont dérivé")
    analyseur.add_argument("--legers", action="store_true",
                           help="ne réécrire que les chiffres ancrés qui se lisent, "
                                "sans rien calculer, ni rien contrôler d'autre")
    analyseur.add_argument("--calculs", action="store_true",
                           help="ne faire que les calculs lourds que les mesures attendent, "
                                "que la mémoire garde, sans rien contrôler")
    analyseur.add_argument("--inventaire", action="store_true",
                           help="lister les sections qui ne sont pas déclarées")
    analyseur.add_argument("--sondes", action="store_true",
                           help="lister le vocabulaire des sondes")
    arguments = analyseur.parse_args()

    if arguments.sondes:
        for nom, sonde in sorted(SONDES.items()):
            premiere = (sonde.__doc__ or "").strip().split("\n")[0]
            print(f"  {nom:16} {premiere}")
        return 0

    zonage = charger_zonage()

    if arguments.legers:
        for fichier in corriger_les_legers(zonage):
            print(f"{fichier} réécrit")
        return 0

    if arguments.calculs:
        faire_les_calculs(zonage)
        return 0

    if arguments.inventaire:
        reste = inventorier(zonage)
        for fichier, titres in reste.items():
            print(f"\n{fichier} — {len(titres)} sections à déclarer")
            for titre in titres:
                print(f"    {titre}")
        total = somme_ordonnee(len(t) for t in reste.values())
        print(f"\n{total} sections au total ; cliquet posé à "
              f"{zonage.cliquet.get('sections_a_declarer', '—')}")
        return 0

    anomalies, reecrits = controler(zonage, arguments.corriger)
    anomalies += controler_cliquet(zonage) + controler_tenus(zonage)

    for fichier in reecrits:
        print(f"{fichier} réécrit")
    if arguments.corriger:
        anomalies = [a for a in anomalies if a.genre != "derive"]

    for anomalie in sorted(anomalies, key=lambda a: (a.fichier, a.ligne)):
        localisation = f"{anomalie.fichier}:{anomalie.ligne}" if anomalie.ligne \
            else anomalie.fichier
        print(f"{localisation}: {anomalie.message}", file=sys.stderr)
    if anomalies:
        print(f"\n{len(anomalies)} anomalies", file=sys.stderr)
        return 1
    print("la prose déclarée dit le vrai")
    return 0


if __name__ == "__main__":
    sys.exit(main())
