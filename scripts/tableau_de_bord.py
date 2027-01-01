#!/usr/bin/env python3
"""Le tableau de bord : où en est le dépôt, ce qui ne va pas encore, ce qui reste à faire.

    python scripts/tableau_de_bord.py             # réécrit docs/etat.md
    python scripts/tableau_de_bord.py --verifier  # échoue si docs/etat.md est périmé
    python scripts/tableau_de_bord.py --cout      # le coût du travail, relevé sur git

Ce qu'il fait
-------------

``docs/etat.md`` répond à trois questions, et à elles seules : où en est-on, ce
qui ne va pas encore, ce qui reste à faire (``docs/architecture.md``, § 9.1).
Personne ne l'écrit à la main : ce script le fabrique, et chaque nombre de la
page est calculé ici. Depuis la phase 2, il lit la carte des règles
(``data/reference/regles/``) et la liste de contrôle des textes
(``data/reference/textes/``) ; les registres qui ne sont pas encore des vues le
complètent — l'inventaire des régimes et leurs effectifs, les exemples
officiels, les réformes, les sources à explorer, les autres modèles, la
feuille de route. Une correction ne demande donc qu'un geste : corriger la
fiche ou le registre, puis relancer le script. ``tests/test_prose.py`` refuse
une copie périmée.

Il part de la maquette qui a éprouvé l'architecture
(``docs/decisions/0001/tableau_de_bord.py``, § 14.7 de la note 0001), et n'a
pas changé de questions en passant à la carte.

Ce qu'il n'écrit pas
--------------------

Le coût du travail se relève sur l'historique git : ses chiffres changent à
chaque commit, et une page qui les porterait serait périmée dès le suivant. Il
s'affiche à la demande, par ``--cout``, et n'entre pas dans ``docs/etat.md``.
Les rouges de la suite complète sur ``main`` non plus : leur journal,
``.github/verdicts.tsv``, s'allonge à chaque course, et ``--cout`` les relève
(action 163). La page ne porte pas non plus sa date de fabrication : son
histoire est celle que git garde.
"""

from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import re
import statistics
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from retraite_notionnelle.somme import somme_ordonnee
from retraite_notionnelle.donnees.chargement import charger_yaml
from retraite_notionnelle.donnees.regimes import INTERRUPTEURS, fiches_de_regimes
from retraite_notionnelle.noyau import carte, justesse, textes, vocabulaire
from retraite_notionnelle.noyau import univers as univers_de_droit

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))
import etiquettes  # noqa: E402
from reprise import EN_COURS, TITRE_D_ACTION  # noqa: E402

PAGE = RACINE / "docs" / "etat.md"
#: Une ligne par course publiée de ``tests.yml`` : date, sources, état de la
#: suite, état de la garde (``scripts/publier_fabrique.sh``, action 163).
JOURNAL_DES_VERDICTS = RACINE / ".github" / "verdicts.tsv"

#: Les caisses de l'enquête EACR de la DREES, rattachées aux régimes de
#: l'inventaire : c'est ce qui pèse la couverture par les retraités.
CAISSES = {
    "regime_general": ["cnav"], "msa_salaries": ["msa_salaries"],
    "agirc_arrco": ["agirc_arrco"], "ircantec": ["ircantec"], "cnracl": ["cnracl"],
    "fspoeie": ["fspoeie"], "rafp": ["erafp"],
    "fonction_publique_etat": ["fonction_publique_etat_civile",
                               "fonction_publique_etat_militaire"],
    "sncf": ["sncf", "sncf_coordination"], "ratp": ["ratp", "ratp_coordination"],
    "ieg": ["cnieg"], "marins": ["enim"], "mines": ["canssm"], "crpcen": ["crpcen"],
    "banque_de_france": ["banque_de_france"], "cavimac": ["cavimac"],
    "rci": ["rci_complementaire"], "cnavpl": ["cnavpl"], "cnbf": ["cnbf"],
    "cnbf_complementaire": ["cnbf_complementaire"],
    "msa_non_salaries": ["msa_exploitants"],
    "msa_rco": ["msa_exploitants_complementaire"],
}
#: Les sections complémentaires des libéraux sont de couverture mêlée : comptées à part.
MELEES = {"cnavpl_complementaire"}

#: Les limites que la carte déclare, de la plus grave à la moins grave.
ORDRE_DES_LIMITES = {"manquante": 0, "pas_encore_modelisee": 1, "a_verifier": 2, "approchee": 3}

#: Les registres que le coût du travail compte comme écrits à la main.
REGISTRES = {
    "data/reference/legislation/veille.yaml",
    "data/reference/legislation/frontiere_contributive.yaml",
    "data/reference/prose/zones.yaml", "data/reference/site/affirmations.yaml",
    "data/reference/legislation/reformes.yaml",
    "data/reference/regimes/pivots.yaml",
}
#: Les étapes qui construisent le relevé des droits (docs/architecture.md, § 7.2) :
#: leur module dans moteur/js/droit/, et ce qu'elles écrivent.
ETAPES_ACQUISITION = [
    ("preparer_la_chronologie", "preparer", "la chronologie, présomptions posées (contrat C.1)"),
    ("coordonner_les_affiliations", "coordonner",
     "les régimes qui reçoivent chaque ligne, les rétablissements, les groupes"),
    ("compter_les_durees", "compter",
     "les trimestres de chaque compte, par régime et par année ; ceux des enfants"),
    ("acquerir_les_droits", "acquerir",
     "les points et les cotisations, la durée plafonnée, les points gratuits"),
]

#: Les étapes de la liquidation, et les deux que l'échéancier applique sans
#: liquider (docs/architecture.md, § 7.3 et 7.4) : chacune, son module et ce
#: qu'elle écrit.
ETAPES_LIQUIDATION = [
    ("ouvrir_le_droit", "droit/ouvrir.js",
     "l'âge d'ouverture et son motif, la durée requise, les trimestres cotisés"),
    ("liquider_chaque_regime", "droit/liquider.js",
     "la pension de chaque régime et sa formule, les régimes qui portent les minima"),
    ("completer_tous_regimes", "droit/completer.js",
     "les minima, la surcote parentale, la majoration pour enfants"),
    ("faire_vivre", "revalorisation.js",
     "le coefficient de chaque pension, du départ à l'échéance"),
    ("foyer_et_net", "droit/foyer.js",
     "l'ASPA, ou le minimum de la collectivité d'outre-mer, au départ puis à chaque échéance"),
]

#: Les familles de régimes de l'inventaire, comme la carte de justesse les nomme.
FAMILLES = {
    "base_prive": "salariés du privé, régimes de base",
    "complementaire_prive": "salariés du privé, complémentaires",
    "fonction_publique": "fonction publique",
    "non_salarie": "artisans, commerçants et autres non-salariés",
    "agricole": "régimes agricoles",
    "liberal": "libéraux et avocats",
    "special": "régimes spéciaux",
    "additionnel_capitalise": "retraite additionnelle, en capitalisation",
}

#: Les fichiers que presque tout changement du moteur touche. Le registre de
#: veille n'en est plus depuis que son journal tient un fichier par entrée
#: (action 148), ni ``docs/limites.md`` depuis qu'il tient une partie par
#: fichier, sous ``docs/limites/`` (action 135, étape 5 du contexte).
LOURDS = ["docs/feuille_de_route.md", "README.md"]

#: Les dossiers du moteur Python des règles, que les commits relevés par le
#: coût du travail ont pu toucher avant son retrait (action 161).
MOTEUR_PYTHON = ("src/retraite_notionnelle/droit/", "src/retraite_notionnelle/scenarios/")


# --------------------------------------------------------------------------
# Lire.
# --------------------------------------------------------------------------


def lire_yaml(chemin: str):
    return charger_yaml(RACINE / chemin)


def lire_csv(chemin: str) -> list[dict]:
    """Les lignes d'un CSV du dépôt, sans les commentaires de son en-tête."""
    texte = (RACINE / chemin).read_text(encoding="utf-8")
    lignes = "".join(l for l in texte.splitlines(keepends=True) if not l.startswith("#"))
    return list(csv.DictReader(io.StringIO(lignes)))


def phrase(texte, n: int = 170) -> str:
    """La première phrase d'un texte de registre, coupée à n signes."""
    t = " ".join(str(texte or "").split())
    t = re.split(r"(?<=[.;])\s", t, maxsplit=1)[0].rstrip(" ;")
    if t.endswith(":"):
        t = t[:-1].rstrip() + " …"
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def premiere(texte) -> str:
    """La première proposition d'un texte, jusqu'au premier point, point-virgule ou deux-points."""
    return re.split(r"(?<=[.;:])\s", " ".join(str(texte or "").split()), maxsplit=1)[0]


def grandeur(v) -> str:
    """Une grandeur d'exemple officiel, telle qu'une cellule la montre."""
    if isinstance(v, dict):
        return ", ".join(f"{k} {grandeur(x)}" for k, x in v.items())
    if isinstance(v, bool):
        return "oui" if v else "non"
    if isinstance(v, float):
        return f"{v:g}".replace(".", ",")
    return str(v)


def pct(a: float, b: float) -> str:
    return f"{100 * a / b:.0f} %" if b else "—"


def milliers(n: float) -> str:
    """Un effectif, les milliers séparés par l'espace fine insécable, comme la maquette."""
    return f"{n:,.0f}".replace(",", "\u202f")


def virgule(x: float, decimales: int = 1) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


# --------------------------------------------------------------------------
# La page.
# --------------------------------------------------------------------------


def releves_des_cas_types() -> tuple[int, int, int, int, int]:
    """Les relevés des droits des cas types, à chaque génération : les cas
    types, les relevés, leurs lignes, celles qui citent leur fiche, celles qui
    citent sa version. Le portage date et bâtit chaque carrière, écarte celles
    que le droit écarte (``pont.carrieres_de_la_grille``), puis construit son
    relevé (``pont.droit``) : le simulateur Python ne prête ici que ses
    données (action 161, lot A)."""
    from retraite_notionnelle import pont
    from retraite_notionnelle.castypes import (CAS_TYPES, GENERATIONS,
                                               primes_projetees_en_donnees)
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    simulateur = SimulateurDeDonnees()
    baties, _ = pont.carrieres_de_la_grille(
        [{"cle": f"{cas.code}|{generation}", **cas.pour_le_portage(simulateur, generation),
          "rendre": "carriere"} for cas in CAS_TYPES for generation in GENERATIONS],
        simulateur.parametres, primes_projetees_en_donnees(simulateur))
    releves, _ = pont.droit(
        {cle: ("releve.construire.lignes.citations", pont.MOTEUR, batie["carriere"])
         for cle, batie in baties.items()}, simulateur.parametres)
    citations = [citation for contenu in releves.values() for citation in contenu]
    return (len(CAS_TYPES), len(releves), len(citations),
            somme_ordonnee(1 for _, fiche, _ in citations if fiche),
            somme_ordonnee(1 for _, _, version in citations if version))


def loi_modifiee(sans_reponse: dict[str, list[dict]], cliquet: dict) -> str:
    """La ligne de l'alarme « loi modifiée » (note de décision 0009, sixième
    cliquet) : les rédactions inscrites après la pose qui attendent une
    réponse, et la dette d'avant la pose."""
    tout = [r for vue in sans_reponse.values() for r in vue]
    nouvelles = [r for r in tout if r["echeance"] is not None]
    muettes = len([r for r in tout if r["echeance"] is None and r["dit"] is None])
    citees = len([r for r in tout if r["echeance"] is None and r["dit"] is not None])
    if nouvelles:
        tete = (f"{len(nouvelles)} rédaction{'s' * (len(nouvelles) > 1)} inscrite"
                f"{'s' * (len(nouvelles) > 1)} depuis la pose attend"
                f"{'ent' if len(nouvelles) > 1 else ''} la réponse d'une fiche, la suite avertit "
                f"après le {min(r['echeance'] for r in nouvelles)}")
    else:
        tete = "aucune rédaction inscrite depuis la pose n'attend la réponse d'une fiche"
    return (f"- **La loi modifiée** (note de décision 0009, sixième cliquet) : {tete} ; et, "
            f"d'avant la pose, {milliers(muettes)} dont la fiche ne dit rien et "
            f"{milliers(citees)} qu'elle cite sans y répondre, que le cliquet tient à "
            f"{milliers(cliquet.get('sans_un_mot') or 0)} et "
            f"{milliers(cliquet.get('citees_sans_reponse') or 0)} au plus "
            "(`python scripts/textes.py --sans-reponse`).")


def chez_le_repreneur(pensions: dict[str, list[int]], integre_dans: dict[str, str | None],
                      caisses: set[str]) -> dict[str, list[int]]:
    """Les pensions d'un régime fondu dans un autre, comptées à celui de
    ``caisses`` qui l'a repris (``integre_dans``, de l'inventaire) ; un régime
    qu'aucun n'a repris garde les siennes."""
    sortie: dict[str, list[int]] = {}
    for code, vus in pensions.items():
        repreneur = code
        while repreneur and repreneur not in caisses:
            repreneur = integre_dans.get(repreneur)
        compte = sortie.setdefault(repreneur or code, [0, 0, 0])
        compte[:] = [a + b for a, b in zip(compte, vus)]
    return sortie


def preuves_exterieures(pensions: dict[str, list[int]], tests: dict[str, int],
                        noms: dict[str, tuple[str, str]], retraites: dict[str, float],
                        caisses: dict[str, list[str]] = CAISSES) -> list[str]:
    """Ce que l'extérieur prouve (action 194) : les pensions entières comparées
    à un montant publié, régime par régime et pesées par les pensions servies,
    puis les tests qui s'appuient sur un tel chiffre. Le nombre de tests verts
    n'y est pas : il ne dit pas si le calcul est vrai."""
    groupes = {"liberal": [0, 0, 0], "hors": [0, 0, 0]}
    for code, vus in pensions.items():
        if code not in caisses:
            groupe = groupes["liberal" if noms[code][1] == "liberal" else "hors"]
            groupe[:] = [a + b for a, b in zip(groupe, vus)]
    lignes = [(somme_ordonnee(retraites.get(c, 0) for c in cs), noms[code][0],
               pensions.get(code, [0, 0, 0])) for code, cs in caisses.items()]
    lignes.append((somme_ordonnee(retraites.get(c, 0) for c in MELEES),
                   "complémentaires des libéraux", groupes["liberal"]))
    lignes.sort(key=lambda x: -x[0])
    euros, parts, retrouvees = (
        somme_ordonnee(x[2][i] for x in lignes) + groupes["hors"][i] for i in range(3))
    atteintes = somme_ordonnee(x[0] for x in lignes if x[2][0])

    def rangee(nom: str, poids: str, vus: list[int]) -> str:
        en_euros, en_part, retrouvee = vus
        return (f"| {nom} | {poids} | {en_euros or '**aucune**'} | {en_part or ''} "
                f"| {retrouvee if en_euros or en_part else ''} |")

    L = [
        "**Ce que l'extérieur prouve** (`scripts/etiquettes.py`, action 194). Un test vert dit "
        "que le calcul rend ce que nous attendions, non que nous attendions juste. Ne compte "
        "ici que ce que quelqu'un d'autre a publié pour le même cas : une caisse, une "
        "administration, une statistique.",
        "",
        f"**{euros + parts} pensions entières** comparées à celles que quelqu'un d'autre publie, "
        f"{retrouvees} retrouvées ; {euros} en euros, dans des régimes qui servent "
        f"{pct(atteintes, somme_ordonnee(x[0] for x in lignes))} des pensions que la DREES "
        f"recense, et {parts} en part du salaire de base : celles-là éprouvent le taux et la "
        "durée, non le salaire de référence.",
        "",
        "| Régime | Pensions servies | Comparées en euros | En part du salaire | Retrouvées |",
        "|---|---|---|---|---|",
    ]
    L += [rangee(nom, milliers(poids), vus) for poids, nom, vus in lignes]
    if any(groupes["hors"]):
        L.append(rangee("hors de l'enquête de la DREES", "", groupes["hors"]))
    L += [
        "",
        f"**{tests.get('exterieure', 0)} tests** sur {milliers(somme_ordonnee(tests.values()))} "
        "comparent au moins un morceau d'une pension à un tel chiffre ; "
        f"{tests.get('autre_modele', 0)} l'opposent à un autre modèle, qui peut se tromper avec "
        f"nous, et {tests.get('photo', 0)} à une photo de ses propres résultats. Les autres "
        "tiennent notre lecture des textes, les données, la page Coût ou le programme : ils "
        "empêchent de casser une pension, ils ne la prouvent pas.",
        "",
    ]
    return L


def carte_de_justesse(calcules: dict, lignes: list[dict]) -> list[str]:
    """La carte de justesse (action 194) : ce que les preuves établissent,
    famille de régimes par famille, avec ses dénominateurs."""
    total = lignes[-1]
    avec, seul = total["prouvee_avec_temoin"], total["prouvee_au_texte_seul"]
    prouvees = avec + seul
    L = [
        "**La carte de justesse** (`src/retraite_notionnelle/noyau/justesse.py`, action 194). "
        "L'état de la carte des règles, ci-dessus, est un mot que la fiche déclare ; celui-ci "
        "se calcule depuis les preuves, et personne ne l'écrit. Une partie est une règle sur "
        "une période : une version de fiche, ou la fiche entière tant qu'elle n'est pas "
        "découpée. Elle est prouvée quand son texte est lu avec sa trace et qu'une grille "
        "indépendante — des valeurs attendues posées depuis le seul texte, sans lire le code, "
        "sur chaque seuil de la règle — est verte ; un exemple officiel, un autre moteur ou "
        "le simulateur d'une caisse en sont des témoins, qui ne prouvent pas seuls.",
        "",
        (f"**{prouvees} partie{'s' * (prouvees > 1)} prouvée{'s' * (prouvees > 1)} sur "
         f"{total['parties']}**, dont {avec} avec témoin et {seul} au texte seul."
         if prouvees else
         f"**Aucune partie prouvée sur {total['parties']}** : aucune grille indépendante "
         "n'existe encore.")
        + f" {total['fausse']} fausse{'s' * (total['fausse'] > 1)} (section 2), "
        f"{total['approchee']} approchée{'s' * (total['approchee'] > 1)}, "
        f"{total['non_verifiee']} non vérifiée{'s' * (total['non_verifiee'] > 1)}, "
        f"{total['hors_champ']} hors champ. Un cliquet tient les parties prouvées "
        "(`tests/cliquets_de_justesse/prouvees.yaml`) : aucune ne recule sans le dire.",
        "",
        "| Famille de régimes | Parties | Prouvées | Fausses | Approchées | Non vérifiées "
        "| Hors champ | Texte tracé | Témoignées par un exemple officiel |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    ordre = {nom: i for i, nom in enumerate(FAMILLES)}
    for ligne in sorted(lignes[:-1], key=lambda x: ordre.get(x["famille"], len(ordre))) + [total]:
        L.append(
            f"| {FAMILLES.get(ligne['famille'], ligne['famille'])} | {ligne['parties']} "
            f"| {ligne['prouvee_avec_temoin'] + ligne['prouvee_au_texte_seul']} "
            f"| {ligne['fausse']} | {ligne['approchee']} | {ligne['non_verifiee']} "
            f"| {ligne['hors_champ']} | {ligne['tracees']} | {ligne['temoignees']} |")
    a_situer = somme_ordonnee(1 for p in calcules.values() if p["temoins_a_situer"])
    L += [
        "",
        "Une partie compte dans chaque famille de ses régimes, et une fois dans le total. "
        f"Parmi les {total['parties']} parties, {total['supposees']} sont des versions "
        "supposées, qu'aucune grille ne peut prouver tant que leur texte n'est pas retrouvé"
        + (f" ; {a_situer} ont un exemple officiel que leur fiche cite sans dire pour quelle "
           "version, et qui ne témoigne donc pour aucune" if a_situer else "")
        + f". Les confrontations aux autres moteurs que {total['moteurs']} fiches racontent "
        "en prose ne valent pas témoin : rien n'y dit, cas par cas, ce qui concorde. La carte "
        "ne connaît encore que les règles : les barèmes, les régimes de bout en bout, les cas "
        "types et les totaux n'y ont pas leurs preuves (section 4).",
        "",
    ]
    moteur = justesse.moteur_exterieur()
    if moteur:
        L += [
            f"**Un autre moteur, quantité par quantité.** {moteur['modele']} "
            f"({moteur['version'].split(' ')[0]}) rejoue {moteur['cas']} carrières "
            "(`tests/temoins/trajectoire_3/ecarts.json`, "
            f"`scripts/confronter_trajectoire.py`) : **{moteur['concordent']} quantités sur "
            f"{moteur['confrontees']}** concordent. Un écart n'est pas une erreur du dépôt, "
            "seul le texte tranche ; il dit où relire. Chaque cas est une carrière entière, "
            "que rien ne rattache encore à une règle : ce tableau ne change l'état d'aucune "
            "partie.",
            "",
            "| Quantité | Cas | Concordent | En écart |",
            "|---|---|---|---|",
        ]
        L += [f"| {nom} | {vus} | {d_accord} | {vus - d_accord} |"
              for nom, (vus, d_accord) in sorted(
                  moteur["quantites"].items(), key=lambda x: (x[1][1] - x[1][0], x[0]))]
        L.append("")
    return L


def filets_de_la_carte(rapport: dict | None = None) -> list[str]:
    """Les deux filets de la carte (action 194, étape B), à part d'elle : le
    balayage de cohérence et la neutralisation, lus au dernier rapport de
    ``scripts/filets.py``."""
    from retraite_notionnelle.noyau import filets

    if rapport is None:
        if not filets.RAPPORT.exists():
            return []
        rapport = lire_yaml(str(filets.RAPPORT.relative_to(RACINE)))
    L = ["**Les filets de la carte** (`src/retraite_notionnelle/noyau/filets.py`, "
         "`scripts/filets.py`, action 194, étape B). Ils ne prouvent rien, et leur section "
         "ne change l'état d'aucune partie : ils disent où regarder d'abord.", ""]
    balayage = rapport.get("balayage")
    if balayage:
        c = balayage["comptes"]
        b = c["baisses"]
        n = c["a_expliquer"]
        L += [
            f"*Le balayage de cohérence* ({balayage['le']}) : {milliers(c['calculs'])} "
            "calculs des treize cas types, écrits en part du salaire moyen de chaque année, "
            "générations 1940 à 1990, départs par trimestre jusqu'à 70 ans. Cotiser plus ne "
            "baisse jamais la pension, sauf baisse qu'une liste rattache à un texte "
            "(`tests/cliquets_de_justesse/baisses_legales.yaml`) ; et aucun saut du taux de "
            "remplacement entre deux générations voisines au-delà de "
            f"{virgule(100 * balayage['seuil_de_saut'], 0)} %, hors des bornes que les tables "
            "et les versions du paquet posent, ou d'un trimestre validé de plus. "
            f"**{n} anomalie{'s' * (n > 1)} à expliquer** : {c['sauts']['a_expliquer']} "
            f"sauts ; baisses, {b['a']['a_expliquer']} sous un salaire plus haut une année, "
            f"{b['b']['a_expliquer']} sous une année d'activité de plus, "
            f"{b['c']['a_expliquer']} sous un départ plus tard. Chacune est une piste, non "
            "une erreur établie ; le cliquet (`tests/cliquets_de_justesse/filets.yaml`) "
            "n'en laisse pas monter le nombre.",
            "",
            "| Sorte | Cas type | Génération | Pensions | Âges | Écart le plus fort |",
            "|---|---|---|---|---|---|",
        ]
        L += [f"| {g['sorte']} | {g['cas']} | {g['point']} | {g['pensions']} "
              f"| {virgule(g['ages'][0], 2)} à {virgule(g['ages'][1], 2)} "
              f"| {virgule(100 * g['ecart_max'], 2)} % |"
              for g in balayage["a_expliquer"][:15]]
        L.append("")
    neutralisation = rapport.get("neutralisation")
    if neutralisation:
        c = neutralisation["comptes"]
        L += [
            f"*La neutralisation* ({neutralisation['le']}) : chaque partie mutée — ses "
            "paramètres, la source que sa fiche nomme, ses interrupteurs —, les "
            f"{neutralisation['temoins']} témoins de simulation rejoués. Sur "
            f"{c['parties']} parties, **{c['gardee']} gardées**, {c['non_gardee']} non "
            f"gardées (le paquet change, aucun témoin), {c['hors_d_atteinte']} hors "
            "d'atteinte (aucune mutation ne change le paquet). Une partie non gardée n'est "
            "pas fausse : elle n'est pas surveillée. Les exemples officiels ne sont pas "
            "rejoués : la garde est une borne basse.",
            "",
            "| Famille de régimes | Gardées | Non gardées | Hors d'atteinte |",
            "|---|---|---|---|",
        ]
        for famille, n in neutralisation["par_famille"].items():
            L.append(f"| {FAMILLES.get(famille, famille)} | {n['gardee']} | {n['non_gardee']} "
                     f"| {n['hors_d_atteinte']} |")
        non_gardees = [p for p in neutralisation["parties"] if p["etat"] == "non_gardee"]
        if non_gardees:
            L += ["", "Non gardées : " + ", ".join(
                f"`{justesse.nom_de_partie(p['fiche'], p['version'])}`" for p in non_gardees)
                + "."]
        L.append("")
    return L


def parties_fausses(calcules: dict) -> list[str]:
    """Les parties que la carte de justesse calcule fausses, fiche par fiche,
    avec l'écart qui l'établit et l'action qui la corrige, si une preuve la
    nomme."""
    par_fiche: dict[str, list[dict]] = {}
    for partie in calcules.values():
        if partie["etat"] == "fausse":
            par_fiche.setdefault(partie["fiche"], []).append(partie)
    L = []
    for fiche, parties in sorted(par_fiche.items()):
        noms = ", ".join(f"`{justesse.nom_de_partie(fiche, p['version'])}`" for p in parties)
        ecarts = sorted({e for p in parties for e in p["ecarts"]})
        actions = sorted({a for p in parties for a in p["actions"]})
        L.append(
            f"- {noms} : "
            + (f"en écart avec {', '.join(f'`{e}`' for e in ecarts)}" if ecarts
               else "règle connue, absente du modèle")
            + (f" ; action{'s' * (len(actions) > 1)} {', '.join(map(str, actions))}."
               if actions else " ; aucune action nommée par une preuve.")
        )
    return L


def page() -> str:
    """``docs/etat.md``, tel que les registres le disent aujourd'hui."""
    # Les règles suivies en veille sont les fiches de la carte (§ 6).
    veille = list(carte.fiches().values())
    manques = carte.manques()
    redactions = textes.redactions()
    statuts_textes = textes.statuts()
    veille_brute = lire_yaml("data/reference/legislation/veille.yaml")
    frontiere = lire_yaml("data/reference/legislation/frontiere_contributive.yaml")
    inscription = lire_yaml("data/reference/textes/inscription.yaml")
    inventaire = lire_yaml("data/reference/regimes/inventaire.yaml")["inventaire"]
    exemples = lire_yaml("tests/temoins/exemples_officiels.yaml")["exemples"]
    reformes = lire_yaml("data/reference/legislation/reformes.yaml")["reformes"]
    sources = lire_yaml("data/sources_a_explorer.yaml")["sources"]
    referents = lire_yaml("data/reference/referents.yaml")["referents"]
    effectifs = lire_csv("data/reference/regimes/effectifs_retraites.csv")
    parts_derives = lire_csv("data/reference/macro/part_droits_derives.csv")
    feuille = (RACINE / "docs" / "feuille_de_route.md").read_text(encoding="utf-8")
    # Les actions closes sont dans l'archive de la feuille de route (§ 9.3).
    archive = RACINE / "docs" / "archives" / "feuille_de_route.md"
    closes = archive.read_text(encoding="utf-8") if archive.is_file() else ""

    # Les effectifs de la dernière année, par caisse (DREES, EACR).
    annee_eff = max(r["annee"] for r in effectifs)
    eff = {r["caisse"]: float(r["effectifs"]) for r in effectifs if r["annee"] == annee_eff}
    par_code = {r["code"]: r for r in inventaire}
    # Un code renommé dans l'inventaire ne fait pas tomber la page : il y est dit.
    caisses = {code: cs for code, cs in CAISSES.items() if code in par_code}
    codes_perdus = sorted(set(CAISSES) - set(caisses))
    rattachees = {c for cs in caisses.values() for c in cs}

    # ---- 1. l'avancement
    couv = collections.Counter(r["couverture"] for r in inventaire)
    poids = collections.Counter()
    for code, cs in caisses.items():
        for c in cs:
            poids[par_code[code]["couverture"]] += eff.get(c, 0)
    for c in MELEES:
        poids["mêlée"] += eff.get(c, 0)
    non_rattachees = sorted(set(eff) - rattachees - MELEES - {"tous_regimes"})
    total_caisses = somme_ordonnee(poids.values())

    etat = collections.Counter(r["etat"] for r in veille)
    avec_exemple = somme_ordonnee(1 for r in veille if carte.exemples_de(r))
    # Un exemple que le modèle ne reproduit pas entre quand même, en écart
    # connu (docs/architecture.md, § 9.2).
    ecarts_connus = [e for e in exemples if e.get("ecart_connu")]
    code_source = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for motif in ("src/**/*.py", "moteur/js/**/*.js") for p in sorted(RACINE.glob(motif)))
    citees = somme_ordonnee(1 for r in veille if r["id"] in code_source)
    # Les fiches que désignent les interrupteurs des lignes des fichiers de
    # régime (phase 6, note 0009) : chacune déclare la valeur que le moteur lit.
    renvois = collections.Counter(
        ligne[champ] for _, fiche in fiches_de_regimes(RACINE / "data")
        for bloc in ("liquidation", "cotisation", "servi") for ligne in fiche.get(bloc) or ()
        for champ in INTERRUPTEURS if ligne.get(champ) is not None)
    relations = [r for r in veille if carte.est_relation(r)]
    mures = [r for r in veille if r["id"] not in manques]
    decoupees = [r for r in veille if r.get("versions")]
    versions = [v for r in decoupees for v in r["versions"]]
    supposees = [v for v in versions if v.get("statut") == "supposee"]
    statut_textes = collections.Counter(s or "sans_statut" for s in statuts_textes.values())
    textes_par_cle = collections.Counter(r["texte"] for r in redactions)
    sans_statut_par_cle = collections.Counter(
        r["texte"] for r in redactions if statuts_textes[r["id"]] is None)
    cliquet_textes = (lire_yaml("data/reference/textes/perimetre.yaml").get("cliquet") or {}
                      ).get("redactions_sans_statut")
    # Les registres que la carte doit remplacer (§ 6.5), et ceux qui le sont.
    registres_en_vues = [
        ("la veille", "entrees" not in veille_brute),
        ("la frontière contributive", "bascules" not in frontiere),
        ("l'inventaire des régimes", False),
    ]

    justes = justesse.etats(carte.fiches(), exemples)
    familles_justes = justesse.par_famille(justes)
    fausses = parties_fausses(justes)

    actions = TITRE_D_ACTION.findall(closes + "\n" + feuille)
    statuts_actions = collections.Counter(s for _, _, s in actions)

    # La part de la réversion la même année que les effectifs.
    derniere_part = next(r for r in parts_derives if r["annee"] == annee_eff)

    # ---- 2. les limites
    partiels = sorted(
        ((somme_ordonnee(eff.get(c, 0) for c in cs), par_code[code])
         for code, cs in caisses.items() if par_code[code]["couverture"] == "partiel"),
        key=lambda x: -x[0])
    partiels_sans_effectif = [r for r in inventaire
                              if r["couverture"] == "partiel" and r["code"] not in caisses]
    limites_veille = sorted((r for r in veille if r["etat"] in ORDRE_DES_LIMITES),
                            key=lambda r: (ORDRE_DES_LIMITES[r["etat"]], r["id"]))
    non_appliquees = [r for r in reformes if r.get("non_appliquee")]
    approchees = [r for r in veille if r["etat"] == "approchee"]
    sans_approximation = [r for r in approchees if not r.get("approximations")]
    manques_par_champ = collections.Counter(
        re.split(r"[.\[]", champ)[0] for absents in manques.values() for champ in absents)
    prochaines = sorted((str((r.get("sources") or {}).get("prochaine_relecture")), r["id"])
                        for r in veille)
    # Un effet écrit à l'imparfait raconte l'erreur corrigée, pas ce qui reste.
    a_l_imparfait = [r["id"] for r in approchees
                     if re.search(r"\b\w+(ait|aient)\b", premiere(r.get("effet")))]

    # ---- 3. ce qui reste à faire
    statut_sources = collections.Counter(s["statut"] for s in sources)
    a_explorer = [s for s in sources if s["statut"] == "a_explorer"]
    couverture_de = {r["code"]: r["couverture"] for r in inventaire}
    utiles = collections.defaultdict(list)       # sources qui touchent un régime partiel
    for s in a_explorer:
        for reg in s.get("regimes") or []:
            if couverture_de.get(reg) == "partiel":
                utiles[reg].append(s["id"])
    sans_regime = somme_ordonnee(1 for s in a_explorer if not s.get("regimes"))
    n_utiles = len({i for ids in utiles.values() for i in ids})
    # Les autres modèles (§ 3.4) : ceux que le dépôt a déjà confrontés ou dont
    # il tire des valeurs, et par quoi commencer — un code ouvert, jamais
    # confronté, qui ne dépend d'aucune autre source du registre et compte
    # donc pour une confirmation à lui seul.
    publications = collections.Counter(r["publication"] for r in referents)
    tires = [r for r in referents if r.get("manifeste") or r.get("version")]
    premiers = [r for r in referents
                if r["publication"] == "ouvert" and not r.get("depend_de")
                and r not in tires and "scenario_1" in r["confronte"]]
    n_ecarts = somme_ordonnee(len(r.get("ecarts", [])) for r in referents)
    n_ecarts_tires = somme_ordonnee(len(r.get("ecarts", [])) for r in tires)
    # Ce que les autres modèles font mieux (action 138) : le propriétaire veut
    # le dépôt « meilleur en tous points », et ces points sont ce qui reste.
    mieux = [p for r in referents for p in r.get("fait_mieux", [])]
    etats_mieux = collections.Counter(p["etat"] for p in mieux)
    modeles_mieux = somme_ordonnee(1 for r in referents if r.get("fait_mieux"))
    chantiers = collections.Counter(p["chantier"] for p in mieux
                                    if p["etat"] == "a_reprendre")
    en_cours = [(n, t) for n, t, s in actions if s == EN_COURS]
    hors_champ = [r for r in inventaire if r["couverture"] == "hors_champ"]

    L: list[str] = []
    w = L.append
    w("# État du dépôt")
    w("")
    w("*Le tableau de bord (`docs/architecture.md`, § 9.1). Fabriqué par "
      "`scripts/tableau_de_bord.py` depuis la carte des règles, la liste de contrôle des "
      "textes et les registres qui ne sont pas encore des vues : aucun nombre n'y est écrit "
      "à la main. Pour le corriger, on corrige la fiche ou le registre, puis on relance le "
      "script ; un test refuse une copie périmée.*")
    w("")
    w("## 1. Où en est-on")
    w("")
    w("**Les régimes.** L'inventaire en compte "
      f"{len(inventaire)} : {couv['modelise']} modélisés, {couv['partiel']} partiels, "
      f"{couv['prestation']} prestations servies à côté de la pension, "
      f"{couv['hors_champ']} hors champ, {couv['routage']} routages.")
    w("")
    w(f"Pesés par leurs retraités de droit direct ({annee_eff}, enquête EACR de la DREES, "
      "où un polypensionné compte dans chacune de ses caisses) :")
    w("")
    w("| Couverture | Retraités-caisses | Part |")
    w("|---|---|---|")
    for cle, nom in (("modelise", "régime modélisé"), ("partiel", "régime partiel"),
                     ("mêlée", "sections libérales, couverture mêlée")):
        w(f"| {nom} | {milliers(poids[cle])} | {pct(poids[cle], total_caisses)} |")
    w("")
    w(f"*Modélisé ne veut pas dire exact* : les {etat.get('approchee', 0)} règles "
      "approchées de la carte touchent aussi des régimes modélisés (section 2).")
    w("")
    if non_rattachees:
        w(f"Caisses de l'enquête non rattachées à l'inventaire : {', '.join(non_rattachees)}.")
        w("")
    if codes_perdus:
        w("Régimes rattachés à l'enquête que l'inventaire ne porte plus : "
          f"{', '.join(codes_perdus)}.")
        w("")
    w(f"**La carte des règles** (`data/reference/regles/`) : {len(veille)} fiches, dont "
      f"{len(relations)} relation{'s' if len(relations) > 1 else ''}. La veille en est une "
      "vue (`python scripts/veille_droit.py`).")
    w("")
    w("| État | Fiches |")
    w("|---|---|")
    for cle, nom in (("conforme", "conformes"), ("transcrite", "transcrites"),
                     ("approchee", "approchées"),
                     ("pas_encore_modelisee", "pas encore modélisées"),
                     ("manquante", "manquantes"), ("a_verifier", "à vérifier")):
        w(f"| {nom} | {etat.get(cle, 0)} |")
    w("")
    w(f"- Confrontées à au moins un exemple officiel : **{avec_exemple} sur {len(veille)}** "
      f"({len(exemples)} exemples : {len(exemples) - len(ecarts_connus)} reproduits, "
      + (f"{len(ecarts_connus)} en écart connu, section 2)." if ecarts_connus
         else "aucun en écart connu)."))
    w(f"- Citées dans le code par leur identifiant : **{citees} sur {len(veille)}**. "
      "Le lien entre une règle et le code qui l'applique n'existe pas encore pour les autres.")
    w(f"- Désignées par les interrupteurs des fichiers de régime : **{len(renvois)} sur "
      f"{len(veille)}**, par {milliers(somme_ordonnee(renvois.values()))} renvois ; chacune déclare la "
      "valeur que le moteur lit (`code.interrupteurs`) et dit ce qu'il en fait.")
    w(f"- Mûres, sans rien qui manque à leur contrat : **{len(mures)} sur {len(veille)}**. "
      "Une fiche tirée d'un registre ne sait pas encore son domaine, ses régimes, son étape "
      "ni ses versions : ce qui lui manque est à faire (section 3).")
    if decoupees:
        w(f"- Découpées en versions : **{len(decoupees)} sur {len(veille)}**, soit "
          f"{len(versions)} versions, dont {len(supposees)} supposées ; le partage des "
          "versions se contrôle sur chacune.")
    else:
        w(f"- Découpées en versions : **aucune sur {len(veille)}** ; le partage des versions, "
          "qui se contrôle sur chaque fiche, n'a encore rien à contrôler.")
    w(f"- Réformes du calendrier : {len(reformes)}, dont {len(non_appliquees)} déclarées "
      "non appliquées.")
    w("")
    marques = etiquettes.lire()
    L.extend(preuves_exterieures(
        chez_le_repreneur(etiquettes.pensions_entieres(exemples, marques),
                          {r["code"]: r["integre_dans"] for r in inventaire},
                          set(caisses)),
        collections.Counter(e.etiquette for e in marques),
        {r["code"]: (r["nom"], r["famille"]) for r in inventaire}, eff, caisses))
    L.extend(carte_de_justesse(justes, familles_justes))
    L.extend(filets_de_la_carte())
    w(f"**La loi, rédaction par rédaction** (`data/reference/textes/`, § 6.6) : "
      f"{milliers(len(redactions))} rédactions d'articles, de {len(textes_par_cle)} textes, "
      f"lues le {inscription['lu_le']} ({inscription['index']}). C'est le dénominateur de "
      "l'avancement : ce que les fiches ont lu, contre ce que la loi a écrit.")
    w("")
    w("| Statut | Rédactions |")
    w("|---|---|")
    for cle, nom in (("rattachee", "rattachées à une version"), ("sans_effet", "sans effet"),
                     ("a_rattacher", "à rattacher"), ("a_examiner", "à examiner"),
                     ("sans_statut", "sans statut")):
        w(f"| {nom} | {milliers(statut_textes[cle])} |")
    w("")
    presomptions = vocabulaire.presomptions()
    posees = [nom for nom, p in presomptions.items() if p.get("pose")]
    w(f"**La personne** (§ 5) : une chronologie de faits datés, dans un réseau de "
      "personnes — aujourd'hui l'assuré, ses enfants et son conjoint —, que le relevé et "
      "le parcours déclarent (`src/retraite_notionnelle/chronologie.py`, et son jumeau). "
      "La carrière que le moteur liquide en est la vue. Ce que la saisie ne dit pas est "
      f"présumé : {len(presomptions)} présomptions au vocabulaire, dont {len(posees)} "
      f"pose{'nt leur' if len(posees) > 1 else ' son'} fait dans la chronologie ; les "
      "autres s'appliquent dans le code, jusqu'à l'étape qui posera le leur.")
    w("")
    lecteurs = carte.lecteurs_des_presomptions()
    w("| Présomption | Valeur | Fiches qui la lisent | Où elle s'applique |")
    w("|---|---|---|---|")
    for nom, p in presomptions.items():
        ou = ("posée par la chronologie" if p.get("pose")
              else f"{p['appliquee_par']} ; son fait entrera à l'étape "
                   f"`{p['entrera_a']}`")
        lues = ", ".join(f"`{f}`" for f in lecteurs.get(nom, [])) or "aucune"
        w(f"| `{nom}` | {p['valeur']}{' ' + p['unite'] if p.get('unite') else ''} "
          f"| {lues} | {ou} |")
    w("")
    cas, releves, lignes, citant, versionnees = releves_des_cas_types()
    par_etape = carte.fiches_par_etape()
    w("**Le relevé des droits** (§ 7.2 et 7.6) : pour chaque demande, quatre étapes le "
      "construisent, une par module dans `moteur/js/droit/`, chacune écrivant la donnée que son schéma décrit "
      "(`data/reference/etapes/`) ; la liquidation du scénario 1 ne lit que lui. "
      f"Les relevés des {cas} cas types, à chacune de leurs générations — {releves} "
      f"relevés —, comptent {milliers(lignes)} lignes, dont "
      f"{milliers(citant)} citent la fiche qui les écrit ({pct(citant, lignes)}) et "
      + (f"{milliers(versionnees)} sa version." if versionnees else
         "aucune sa version : les fiches ne sont pas encore découpées en versions."))
    w("")
    w("| Étape | Module | Ce qu'elle écrit | Fiches qui disent l'appliquer |")
    w("|---|---|---|---|")
    for etape, module, ecrit in ETAPES_ACQUISITION:
        fiches = ", ".join(f"`{f}`" for f in par_etape.get(etape, [])) or "aucune encore"
        w(f"| `{etape}` | `droit/{module}.js` | {ecrit} | {fiches} |")
    w("")
    from retraite_notionnelle.noyau import budget

    temoins = json.loads((RACINE / "tests" / "temoins" / "simulations.json")
                         .read_text(encoding="utf-8"))
    appels = [t["appels_liquider"] for t in temoins.values()]
    # Le nombre déclaré vaut par départ, quand les régimes liquident à des
    # dates différentes (droit/departs.js).
    par_depart = [t["appels_liquider"] / (len(t["resultat"]["scenarios"]["actuel"]
                                              .get("departs", ())) or 1)
                  for t in temoins.values()]
    w("**La liquidation** (§ 7.3, 7.4 et 7.7) : `liquider(demande, état, contexte)`, une "
      "fonction pure (`moteur/js/droit/liquidation.js`), "
      "enchaîne l'acquisition et trois étapes, et mesure par des liquidations d'essai "
      "ce qu'apporte chaque avantage. L'échéancier (`moteur/js/echeancier.js`) l'appelle au départ, "
      "applique à l'échéance les deux étapes qui ne liquident rien, et inscrit tout à son "
      "journal (`journal.js`) ; le pilote (`pilote.js`) date les départs des cas types "
      f"sans rien liquider. Les {len(appels)} témoins font chacun de {min(appels)} à "
      f"{max(appels)} appels de `liquider`, liquidations d'essai comprises, et au plus "
      f"{max(par_depart):g} par départ ; aucun ne dépasse les "
      f"{budget.APPELS_DECLARES} par départ que le nombre déclaré accorde (§ 7.8).")
    w("")
    w("| Étape | Module | Ce qu'elle écrit | Fiches qui disent l'appliquer |")
    w("|---|---|---|---|")
    for etape, module, ecrit in ETAPES_LIQUIDATION:
        fiches = ", ".join(f"`{f}`" for f in par_etape.get(etape, [])) or "aucune encore"
        w(f"| `{etape}` | `{module}` | {ecrit} | {fiches} |")
    w("")
    tous_les_univers = univers_de_droit.charger()
    fiches_du_droit_reel = carte.fiches()
    fiches_de_la_theorie = carte.fiches_de_la_theorie()
    fiches_de_la_proposition = carte.fiches_de_la_proposition()
    sans_decision = {u.id: univers_de_droit.sans_decision(u, fiches_du_droit_reel)
                     for u in tous_les_univers.values() if not u.est_le_droit_reel}
    w("**La théorie et la proposition, en univers de droit** (§ 4.8 et 8) : chaque scénario est une "
      "pile de couches posée sur le droit réel, que l'univers déclare "
      "(`data/reference/univers/`, `data/reference/couches/`, et le dossier de la proposition, "
      "`proposition/`) ; le simulateur en tire ses scénarios, et le paquet du site les porte "
      "résolus. "
      f"{len(fiches_de_la_theorie)} fiches de la théorie "
      "(`data/reference/regles/theorie/`) et "
      f"{len(fiches_de_la_proposition)} de la proposition "
      "(`proposition/data/reference/regles/proposition/`) décrivent ce que les couches ajoutent, "
      "chacune en citant son texte. Les fiches du droit réel qu'aucune couche d'un univers ne garde, "
      "ne remplace ni ne neutralise sont ses domaines sans décision (section 3).")
    w("")
    w("| Scénario | Univers | Couches posées sur le droit réel | Fiches ajoutées "
      "| Fiches du droit réel sans décision |")
    w("|---|---|---|---|---|")
    for u in tous_les_univers.values():
        couches = ", ".join(f"`{c}`" for c in u.couches[1:]) or "aucune : c'est l'étalon"
        reste = "—" if u.est_le_droit_reel else f"{len(sans_decision[u.id])} sur {len(fiches_du_droit_reel)}"
        w(f"| {u.numero} | `{u.id}` | {couches} | {len(u.ajoutees)} | {reste} |")
    w("")
    vues = [nom for nom, vue in registres_en_vues if vue]
    restent = [nom for nom, vue in registres_en_vues if not vue]
    w("**La réorganisation** (§ 6.5, § 11). Les registres devenus des vues de la carte : "
      + (", ".join(vues) if vues else "aucun") + ". Restent des registres : "
      + (", ".join(restent) if restent else "aucun") + ".")
    w("")
    w("**Ce qui est hors de la page Coût.** La réversion, par exemple, pèse "
      f"{virgule(100 * float(derniere_part['part']))} % de la masse des prestations en "
      f"{derniere_part['annee']} (COR) : le modèle en calcule une pour une personne "
      "(scénario 1), mais la page Coût n'en connaît que cette part publiée, qu'elle "
      "ne calcule pas.")
    w("")
    w(f"**La feuille de route** compte {len(actions)} actions : "
      + ", ".join(f"{n} {s}" for s, n in statuts_actions.most_common()) + ". "
      "Les closes sont dans son archive, `docs/archives/feuille_de_route.md` ; ce qui "
      "reste à faire est ailleurs, dispersé.")
    w("")
    w("## 2. Ce qui ne va pas encore")
    w("")
    w("**Les régimes partiels, du plus peuplé au moins peuplé**")
    w("")
    w("| Régime | Retraités | Ce qui manque |")
    w("|---|---|---|")
    for n, r in partiels:
        w(f"| {r['nom']} | {milliers(n)} | {phrase(r.get('manque'))} |")
    w("")
    w(f"Et {len(partiels_sans_effectif)} régimes partiels sans effectif dans l'enquête "
      "(outre-mer, sections libérales, régimes fermés…).")
    w("")
    w("**Les règles approchées, absentes ou à vérifier**, avec ce que leur fiche dit "
      "de leur effet :")
    w("")
    w("| Règle | État | Qui est touché |")
    w("|---|---|---|")
    for r in limites_veille:
        w(f"| `{r['id']}` | {r['etat']} | {phrase(r.get('effet'), 140)} |")
    w("")
    w(f"**Un état peut-être périmé.** Pour {len(a_l_imparfait)} des {len(approchees)} "
      "règles approchées, l'effet raconte à l'imparfait l'erreur qui a été corrigée, sans "
      "dire ce qui reste. Le tableau ne peut pas savoir si elles sont encore approchées : "
      "leur fiche le dira quand elle mûrira, l'écart actuel dans ses approximations, le "
      "récit dans son historique.")
    w("")
    if sans_approximation:
        combien = (f"Aucune des {len(approchees)} fiches approchées ne déclare"
                   if len(sans_approximation) == len(approchees)
                   else f"{len(sans_approximation)} des {len(approchees)} fiches approchées "
                        "ne déclarent")
        w(f"**Des approximations non déclarées.** {combien} encore ses approximations, "
          "chacune avec son effet ou « non mesuré » : l'effet n'en est dit qu'en mots.")
    w("")
    if ecarts_connus:
        w("**Les exemples officiels que le modèle ne reproduit pas**, entrés en écart "
          "connu, avec la règle qui le déclare :")
        w("")
        w("| Exemple | Grandeur | Publié | Modèle | Règle |")
        w("|---|---|---|---|---|")
        for e in ecarts_connus:
            ecart = e["ecart_connu"]
            for cle, valeur in ecart["modele"].items():
                w(f"| `{e['id']}` | {cle} | {grandeur(e['attendu'][cle])} | "
                  f"{grandeur(valeur)} | `{ecart['fiche']}` |")
    else:
        w("**Aucun exemple officiel en écart connu** : le modèle reproduit tous ceux que "
          "le dépôt a transcrits. Un exemple qu'il ne reproduirait pas entrerait quand même, "
          "et se lirait ici.")
    w("")
    if fausses:
        w(f"**Les parties que la carte de justesse calcule fausses** (section 1) : un écart "
          "y est établi. Chacune attend le numéro de l'action qui la corrige, qu'une preuve "
          "nomme (`data/reference/preuves/`) ; un écart né d'un exemple officiel n'en porte "
          "pas encore.")
        w("")
        L.extend(fausses)
        w("")
    w("## 3. Ce qui reste à faire, et par quoi commencer")
    w("")
    w(f"- **Les {len(en_cours)} actions en cours** de la feuille de route :")
    for n, t in en_cours:
        w(f"  - {n}. {t if len(t) <= 150 else t[:149].rstrip() + '…'}")
    w(f"- **Les sources à exploiter** : {statut_sources['a_explorer']} à explorer sur "
      f"{len(sources)} ({statut_sources['explore']} explorées, "
      f"{statut_sources['epuise']} épuisées). {n_utiles} d'entre elles visent un régime "
      "partiel, et pourraient le compléter :")
    for reg, ids in sorted(utiles.items(), key=lambda x: (-len(x[1]), x[0])):
        w(f"  - {par_code[reg]['nom']} : {len(ids)} source(s) "
          f"({', '.join(ids[:3])}{'…' if len(ids) > 3 else ''})")
    w(f"  - et {sans_regime} sources sans régime désigné.")
    w(f"- **Les autres modèles** (§ 3.4) : {len(referents)} au registre "
      f"(`data/reference/referents.yaml`) : {publications['ouvert']} au code ouvert, "
      f"{publications['sur_demande']} sur demande, {publications['documente']} "
      f"documenté(s) sans leur code, {publications['non_public']} non public(s). "
      f"{len(tires)} ont déjà été confrontés au dépôt ou lui donnent des valeurs ("
      + ", ".join(r["nom"] for r in tires) + f") ; le registre compte {n_ecarts} "
      f"écarts, dont {n_ecarts_tires} chez eux. "
      + (f"{len(premiers)} sont à confronter au scénario 1 en premier, parce que "
         "leur code est ouvert, qu'ils ne l'ont jamais été et qu'ils ne dépendent d'aucune "
         "autre source du registre ; dans l'ordre du registre, qui range les "
         "administrations d'abord : " + ", ".join(f"`{r['id']}`" for r in premiers[:6])
         + (f", et {len(premiers) - 6} autres." if len(premiers) > 6 else ".")
         if premiers else
         "Aucun n'est plus à confronter au scénario 1 en premier : tous ceux dont le "
         "code est ouvert et qui ne dépendent d'aucune autre source du registre l'ont "
         "été."))
    if mieux:
        ordre = sorted(chantiers, key=lambda c: tuple(int(n) for n in c.split(".")))
        w(f"- **Ce que les autres modèles font mieux** (action 138) : {len(mieux)} points, "
          f"lus chez {modeles_mieux} modèles : {etats_mieux['a_reprendre']} à reprendre, "
          f"{etats_mieux['a_trancher']} à trancher par le propriétaire (des choix du "
          f"programme), {etats_mieux['repris']} repris, {etats_mieux['ecarte']} "
          f"écarté{'s' if etats_mieux['ecarte'] > 1 else ''}, {etats_mieux['coupe']} "
          f"coupé{'s' if etats_mieux['coupe'] > 1 else ''} (léger ou nul, déclaré sans "
          "être fait). "
          "Les points à reprendre, par chantier de la feuille de route : "
          + ", ".join(f"{c} ({chantiers[c]})" for c in ordre) + ".")
    w(f"- **Les fiches sans exemple officiel** : {len(veille) - avec_exemple}.")
    communes = sorted(set.intersection(*map(set, sans_decision.values())))
    avec_etape = [f for f in communes if fiches_du_droit_reel[f].get("etape")]
    w(f"- **Les domaines sans décision** (§ 8) : {len(communes)} fiches du droit réel "
      f"qu'aucun des {len(sans_decision)} univers notionnels ne décide. "
      + (f"{len(avec_etape)} disent leur étape, et c'est une décision qui manque : "
         + ", ".join(f"`{f}`" for f in avec_etape) + ". " if avec_etape else "")
      + f"Les {len(communes) - len(avec_etape)} autres ne disent pas encore leur étape, "
      "et une couche ne les atteint que par leur nom : la plupart sont des règles de la "
      "liquidation, que le compte notionnel remplace, et leur étape les rangera.")
    for cle, reste in sans_decision.items():
        propres = sorted(set(reste) - set(communes))
        if propres:
            w(f"  - `{cle}` n'en décide pas non plus : "
              + ", ".join(f"`{f}`" for f in propres) + ".")
    w(f"- **Faire mûrir la carte** : {somme_ordonnee(len(m) for m in manques.values())} champs "
      f"obligatoires manquent, à {len(manques)} fiches. Par champ :")
    w("")
    w("  | Champ | Fiches à qui il manque |")
    w("  |---|---|")
    for champ, n in sorted(manques_par_champ.items(), key=lambda x: (-x[1], x[0])):
        w(f"  | `{champ}` | {n} |")
    w("")
    w(f"- **Les textes** : {milliers(statut_textes['a_rattacher'])} rédactions à rattacher "
      f"à une version de la fiche qui les cite, {milliers(statut_textes['a_examiner'])} à "
      f"examiner, et {milliers(statut_textes['sans_statut'])} sans statut, que le cliquet "
      f"tient à {milliers(cliquet_textes or 0)} au plus. Les textes qui en ont le plus : "
      + ", ".join(f"`{cle}` {milliers(n)}" for cle, n in
                  sorted(sans_statut_par_cle.items(), key=lambda x: (-x[1], x[0]))[:5])
      + " (`python scripts/textes.py`).")
    w(loi_modifiee(textes.sans_reponse(), lire_yaml("data/reference/textes/perimetre.yaml")
                   .get("cliquet") or {}))
    w("- **Les relectures prévues les plus proches** : "
      + " ; ".join(f"{quand} (`{nom}`)" for quand, nom in prochaines[:5]) + ".")
    w(f"- **Les régimes hors champ** : {len(hors_champ)}, chacun avec sa raison dans "
      "l'inventaire.")
    w("")
    w("## 4. Ce que ce tableau ne sait pas encore dire")
    w("")
    w("- **L'effet chiffré de chaque limite.** Les fiches le disent en mots. Le pilote "
      "le mesurera, en neutralisant la règle sur les cas types pondérés.")
    w("- **La part des pensions qui ne passent que par des règles conformes.** Il faut "
      "pour cela que chaque ligne du relevé cite sa fiche, ce que l'architecture prévoit "
      "aux phases 4 et 5.")
    w("- **Ce que personne n'a encore noté, hors des articles.** Pour les articles, le "
      "dénominateur est la loi (section 1). Les situations des fiches service-public et des "
      "circulaires, les accords Agirc-Arrco et les statuts des caisses n'ont pas encore de "
      "liste.")
    w("- **Les règles du code qui ont leur fiche.** Une fiche dira son code. Celles que "
      "les interrupteurs des régimes désignent disent la valeur qu'elles y posent ; aucune "
      "ne nomme encore sa fonction, et le tableau compte en attendant les identifiants que "
      "le code cite.")
    w("- **Les limites propres à une simulation.** Le site les montrera avec chaque "
      "résultat, et les présomptions qu'elle emploie : la chronologie les liste, le site "
      "ne les affiche pas encore.")
    w("- **La justesse au-delà des règles.** La carte de justesse (section 1) ne calcule "
      "l'état que des règles. Les barèmes (chaque valeur lue à deux sources), les régimes "
      "de bout en bout (une carrière complète retrouvée, par époque), les cas types et les "
      "totaux (contre les statistiques) n'y ont pas encore leurs preuves ; une erreur "
      "connue que sa fiche déclare en approximation y reste « approchée », non « fausse ».")
    w("- **Le coût du travail** se relève sur l'historique git, et change à chaque "
      "commit : il s'affiche à la demande, par `python scripts/tableau_de_bord.py --cout`, "
      "avec les rouges de la suite sur `main` et la taille du dépôt — ses lignes, ses "
      "tests —, que la prose ne porte plus.")
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------
# Le coût du travail, à la demande.
# --------------------------------------------------------------------------


def a_la_main(fichier: str) -> bool:
    """De la prose, un registre, une fiche de la carte ou une entrée du journal
    de veille, écrits à la main."""
    return (fichier.endswith(".md") and fichier != "proposition/docs/chiffrage_plf.md"
            or fichier in REGISTRES
            or fichier.startswith(("data/reference/regles/",
                                   "proposition/data/reference/regles/",
                                   "data/reference/legislation/journal_de_veille/")))


def cout(n: int = 400) -> str:
    """Ce que coûte un changement, relevé sur les ``n`` derniers commits."""
    journal = subprocess.run(
        ["git", "-C", str(RACINE), "log", "--format=@@%H", "--name-only", "-n", str(n)],
        capture_output=True, text=True, encoding="utf-8", check=True).stdout
    changes = [[l for l in b.strip().split("\n")[1:] if l] for b in journal.split("@@")[1:]]
    changes = [c for c in changes if c]
    L: list[str] = []
    w = L.append
    w("## Le coût du travail")
    w("")
    if not changes:
        w("Aucun commit à relever.")
        return "\n".join(L) + "\n"
    # Le moteur du scénario 1 : son module et ses étapes (docs/architecture.md,
    # § 7), dans le portage, qui fait foi ; les commits plus anciens touchaient
    # son jumeau Python, que le retrait des règles supprime (action 161).
    moteur = [c for c in changes
              if any(f == "moteur/js/scenario-actuel.js" or f.startswith("moteur/js/droit/")
                     or f.startswith(MOTEUR_PYTHON) for f in c)]
    w(f"Relevé sur les {len(changes)} derniers commits :")
    w("")
    w(f"- un commit touche en médiane {statistics.median(len(c) for c in changes):.0f} "
      "fichiers ;")
    if moteur:
        med = statistics.median(len(c) for c in moteur)
        main = virgule(statistics.mean(somme_ordonnee(1 for f in c if a_la_main(f)) for c in moteur))
        w(f"- un commit qui change le moteur du scénario 1 en touche {med:.0f} en médiane, "
          f"dont {main} de prose ou de registres écrits à la main (moyenne, sur "
          f"{len(moteur)} commits) ;")
    for f in LOURDS[:2]:
        touches = somme_ordonnee(1 for c in changes if f in c)
        w(f"- `{f}` est modifié dans {pct(touches, len(changes))} des commits ;")
    presents = [f for f in LOURDS if (RACINE / f).exists()]
    poids = somme_ordonnee((RACINE / f).stat().st_size for f in presents)
    w(f"- les {len(presents)} fichiers que presque tout changement du moteur touche "
      f"({', '.join('`' + f + '`' for f in presents)}) pèsent ensemble "
      f"{virgule(poids / 1e6)} Mo : aucune session ne peut les lire en entier.")
    return "\n".join(L) + "\n"


def suite(journal: Path = JOURNAL_DES_VERDICTS) -> str:
    """Les rouges de la suite complète sur ``main``, relevés au journal des
    verdicts (action 163). Un incident commence au premier rouge après un
    vert, et dure jusqu'au vert suivant ; la semaine finit au dernier verdict,
    non à l'heure où l'on regarde, pour que le relevé ne dépende que du
    journal."""
    L = ["## La suite sur `main`", ""]
    verdicts = []
    if journal.exists():
        for ligne in journal.read_text(encoding="utf-8").splitlines():
            champs = ligne.split("\t")
            if len(champs) == 4:
                quand = datetime.fromisoformat(champs[0].replace("Z", "+00:00"))
                verdicts.append((quand, champs[2], champs[3]))
    if not verdicts:
        L.append("Aucun verdict au journal.")
        return "\n".join(L) + "\n"
    verdicts.sort()
    incidents, debut = [], None
    for quand, etat, _ in verdicts:
        if etat == "rouge" and debut is None:
            debut = quand
        elif etat != "rouge" and debut is not None:
            incidents.append((debut, quand))
            debut = None
    dernier = verdicts[-1][0]

    def compte(n: int, mot: str) -> str:
        return f"{n} {mot}{'s' if n > 1 else ''}"

    def heures(a: datetime, b: datetime) -> float:
        return (b - a).total_seconds() / 3600

    def releve(depuis: datetime) -> tuple[str, list[float]]:
        courses = [v for v in verdicts if v[0] >= depuis]
        rouges = somme_ordonnee(1 for v in courses if v[1] == "rouge")
        clos = [heures(a, b) for a, b in incidents if a >= depuis]
        nombre = len(clos) + (debut is not None and debut >= depuis)
        return (f"{compte(len(courses), 'course')}, dont {compte(rouges, 'rouge')} "
                f"({pct(rouges, len(courses))}), en {compte(nombre, 'incident')}"), clos

    tout, durees = releve(verdicts[0][0])
    phrase_tout = (f"- {tout} ; `main` est restée rouge {virgule(somme_ordonnee(durees))} h "
                   f"en tout, {virgule(max(durees, default=0))} h au plus")
    gardes = somme_ordonnee(1 for v in verdicts if v[2] == "rouge")
    if gardes:
        phrase_tout += f" ; la garde des présomptions rouge {gardes} fois"
    if debut is not None:
        phrase_tout += f" ; un incident en cours, depuis {virgule(heures(debut, dernier))} h"
    semaine, durees = releve(dernier - timedelta(days=7))
    L += [f"Relevé au journal des verdicts (`.github/verdicts.tsv`), du "
          f"{verdicts[0][0]:%Y-%m-%d} au {dernier:%Y-%m-%d} :", "",
          phrase_tout + " ;",
          f"- sur les sept jours qui finissent au dernier verdict : {semaine}, "
          f"{virgule(somme_ordonnee(durees))} h au rouge."]
    return "\n".join(L) + "\n"


def taille() -> str:
    """Les chiffres qui décrivent le dépôt lui-même : la prose ne les porte
    plus, puisqu'ils changent à chaque session (docs/architecture.md, § 9.3)."""
    sys.path.insert(0, str(RACINE / "scripts"))
    from verifier_prose import sonde_lignes, sonde_tests

    portage = sonde_lignes("moteur/js/*.js + moteur/js/droit/*.js")
    return "\n".join([
        "## La taille du dépôt",
        "",
        f"- le moteur : {milliers(portage)} lignes dans le portage `moteur/js/` ; "
        "chaque changement du modèle s'y paie, puis dans les témoins ;",
        f"- la suite : {milliers(sonde_tests())} tests (`python -m pytest`).",
    ]) + "\n"


# --------------------------------------------------------------------------


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    analyseur.add_argument("--verifier", action="store_true",
                           help="échoue si docs/etat.md est périmé, sans rien écrire")
    analyseur.add_argument("--cout", action="store_true",
                           help="imprime le coût du travail, relevé sur l'historique git, "
                                "et la taille du dépôt")
    arguments = analyseur.parse_args()

    if arguments.cout:
        print(cout() + "\n" + suite() + "\n" + taille(), end="")
        return 0
    voulu = page()
    actuel = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
    if arguments.verifier:
        if voulu != actuel:
            print("docs/etat.md est périmé : lancer python scripts/tableau_de_bord.py",
                  file=sys.stderr)
            return 1
        print("le tableau de bord est à jour")
        return 0
    if voulu != actuel:
        PAGE.write_text(voulu, encoding="utf-8", newline="\n")
        print("docs/etat.md réécrit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
