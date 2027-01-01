"""La carte des règles : une fiche par dispositif, dans ``data/reference/regles/``.

``docs/architecture.md``, § 6. Chaque fiche suit le contrat C.2
(``data/reference/contrats/fiche.yaml``) ; une relation est une fiche qui porte
en plus sa sorte, les fiches qu'elle relie et son rang (§ 6.2). Ce module lit
la carte et la contrôle. Les registres d'hier en sont des vues : ce qu'il faut
relire (``scripts/veille_droit.py``), ce qui ne va pas encore et ce qui reste à
faire (``scripts/tableau_de_bord.py``).

Les fiches de la phase 2 sont tirées du registre de veille, dont elles ont
repris les entrées le 26 septembre 2026, sous le même identifiant : elles
savent ce que le registre savait — l'intitulé, l'état, l'effet, les lectures,
les textes, les exemples, les réformes —, et pas encore le reste. Ce qui leur
manque est un MANQUE, que ``manques()`` rend fiche par fiche et que le tableau
de bord compte : une fiche mûrit à mesure qu'on la complète, sans que rien
bloque (§ 9.2).

Les fiches que les couches des univers ajoutent (§ 4.8) sont des fiches comme les
autres, à part : dans le sous-dossier ``theorie/``, les règles du compte
notionnel, qui ne sont la proposition de personne (action 200) ; dans le dossier
du parti, ``proposition/``, celles de sa proposition. Même contrat, même partage,
et aucun nom qu'une autre fiche porte déjà. :func:`fiches` ne rend que celles du
droit réel, que la veille relit.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from ..config import RACINE_DONNEES, RACINE_PROPOSITION
from ..donnees.chargement import charger_yaml
from . import contrats, partage, renvois, vocabulaire

REGLES = RACINE_DONNEES / "reference" / "regles"
#: Les fiches que les couches ajoutent au droit réel : la théorie des comptes
#: notionnels, et la proposition, qui s'appuie sur elle, dans son dossier.
THEORIE = REGLES / "theorie"
PROPOSITION = RACINE_PROPOSITION / "data" / "reference" / "regles" / "proposition"


def fiches(dossier: Path = REGLES) -> dict[str, dict]:
    """Chaque fiche sous le nom de son fichier, dans l'ordre alphabétique ;
    celles du dossier seul, sans ses sous-dossiers."""
    return {chemin.stem: charger_yaml(chemin) for chemin in sorted(dossier.glob("*.yaml"))}


def fiches_de_la_theorie(dossier: Path = THEORIE) -> dict[str, dict]:
    """Les règles du compte notionnel, que les couches des scénarios 2 à 5
    ajoutent au droit réel (§ 4.8)."""
    return fiches(dossier)


def fiches_de_la_proposition(dossier: Path = PROPOSITION) -> dict[str, dict]:
    """Les fiches que les couches de la proposition ajoutent (§ 4.8)."""
    return fiches(dossier)


def fiches_ajoutees(regles: Path = REGLES, fiches_proposees: Path = PROPOSITION
                    ) -> dict[str, dict]:
    """Toutes les fiches qu'une couche peut ajouter au droit réel : la théorie,
    puis la proposition."""
    return {**fiches(regles / THEORIE.name), **fiches(fiches_proposees)}


def est_relation(fiche: dict) -> bool:
    """Une relation se reconnaît à sa sorte (§ 6.2)."""
    return "sorte" in fiche


def exemples_de(fiche: dict) -> list[str]:
    """Les exemples officiels d'une fiche : ceux de ses versions, et ceux
    qu'elle porte encore elle-même tant qu'elle n'est pas découpée (C.2,
    champ ``exemples``). Chacun une fois, dans l'ordre où la fiche les cite."""
    cites = list(fiche.get("exemples") or [])
    for version in fiche.get("versions") or []:
        exemples = version.get("exemples")
        cites += exemples if isinstance(exemples, list) else []
    return list(dict.fromkeys(cites))


def etats() -> list[str]:
    """Les états d'une fiche, dans l'ordre du vocabulaire : du plus sûr au
    moins sûr."""
    return list(vocabulaire.valeurs()["listes"]["etats_de_fiche"]["valeurs"])


def constats(dossier: Path = REGLES) -> list[contrats.Constat]:
    """Ce que le contrat dit de chaque fiche ; le chemin commence par son nom."""
    validateur = contrats.Validateur("fiche")
    sortie: list[contrats.Constat] = []
    for nom, fiche in fiches(dossier).items():
        objet = "relation" if est_relation(fiche) else "fiche"
        sortie += validateur.valider(fiche, objet, chemin=nom)
    return sortie


def manques(dossier: Path = REGLES) -> dict[str, list[str]]:
    """Ce qui manque à chaque fiche pour être mûre : ses champs obligatoires
    absents, conditions comprises. Une fiche mûre n'y figure pas."""
    par_fiche: dict[str, list[str]] = {}
    for constat in constats(dossier):
        if constat.genre == "manque":
            nom, _, champ = constat.chemin.partition(".")
            par_fiche.setdefault(nom, []).append(champ)
    return par_fiche


def controler(dossier: Path = REGLES, fiches_proposees: Path = PROPOSITION) -> list[str]:
    """Ce qui ne va pas dans la carte : rien, si elle tient.

    Chaque fiche porte le nom de son fichier et suit son contrat sans erreur ;
    ses versions forment un partage à chaque date d'observation ; une relation
    relie des fiches qui existent, autres qu'elle-même (§ 6.7) ; une fiche
    dépréciée renvoie à une fiche qui existe ; une fiche ne lit que des
    présomptions que le vocabulaire nomme (§ 5.6). Les fiches de la théorie et
    celles de la proposition suivent les mêmes règles, et ne reprennent aucun
    nom déjà pris : une couche les vise par leur nom. La théorie ne s'appuie
    que sur le droit réel ; la proposition, sur les deux, et le reste tient
    sans elle.
    """
    connues = fiches(dossier)
    erreurs = _controler(dossier, connues, connues)
    porteurs = dict.fromkeys(connues, "une fiche du droit réel")
    for a_part, possesseur in ((dossier / THEORIE.name, "une fiche de la théorie"),
                               (fiches_proposees, "une fiche de la proposition")):
        ajoutees = fiches(a_part)
        erreurs += [f"{a_part.name}/{nom} : porte le nom d'{porteurs[nom]}"
                    for nom in sorted(set(ajoutees) & set(porteurs))]
        connues = {**connues, **ajoutees}
        erreurs += [f"{a_part.name}/{e}" for e in _controler(a_part, ajoutees, connues)]
        porteurs.update(dict.fromkeys(ajoutees, possesseur))
    return erreurs


def _controler(dossier: Path, toutes: dict[str, dict], reliables: dict[str, dict]) -> list[str]:
    """Les règles de :func:`controler`, sur les fiches d'un dossier ; une
    relation peut relier les fiches de ``reliables``."""
    connues = set(vocabulaire.presomptions())
    fautives = [c for c in constats(dossier) if c.genre == "erreur"]
    erreurs = [str(c) for c in fautives]
    # Le partage ne se joue que sur une fiche que son contrat accepte.
    a_partager = set(toutes) - {c.chemin.split(".")[0].split("[")[0] for c in fautives}
    for nom, fiche in toutes.items():
        if fiche.get("id") != nom:
            erreurs.append(f"{nom} : la fiche s'appelle « {fiche.get('id')} », "
                           f"son fichier {nom}.yaml")
        if est_relation(fiche):
            for relie in fiche.get("fiches") or []:
                cible = relie.get("fiche") if isinstance(relie, dict) else None
                if cible == nom or cible not in reliables:
                    erreurs.append(f"{nom} : la relation relie « {cible} », "
                                   "qui n'est pas une autre fiche de la carte")
        remplacante = fiche.get("remplacee_par")
        if remplacante is not None and remplacante not in reliables:
            erreurs.append(f"{nom} : remplacée par « {remplacante} », "
                           "qui n'est pas une fiche de la carte")
        presomptions = fiche.get("presomptions") or {}
        for presomption in presomptions if isinstance(presomptions, dict) else []:
            if presomption not in connues:
                erreurs.append(f"{nom} : lit la présomption « {presomption} », que le "
                               "vocabulaire ne nomme pas")
        if nom in a_partager:
            erreurs += partage.controler(fiche)
    # Les renvois, d'une fiche à l'autre (note de décision 0009) : une fiche
    # du dossier peut lire toute fiche qu'elle peut relier.
    lisibles = {nom: fiche for nom, fiche in reliables.items()
                if nom not in toutes or nom in a_partager}
    erreurs += [e for e in renvois.controler(lisibles)
                if e.split(".")[0] in toutes or e.startswith("les renvois bouclent")]
    return erreurs


def fiches_par_etape(dossier: Path = REGLES) -> dict[str, list[str]]:
    """Pour chaque étape du moteur, les fiches qui disent l'appliquer (C.2,
    champ ``etape``) ; celles qui ne le disent pas encore n'y sont pas."""
    par_etape: dict[str, list[str]] = {}
    for nom, fiche in sorted(fiches(dossier).items()):
        if fiche.get("etape"):
            par_etape.setdefault(fiche["etape"], []).append(nom)
    return par_etape


def lecteurs_des_presomptions(dossier: Path = REGLES) -> dict[str, list[str]]:
    """Pour chaque présomption, les fiches qui la lisent."""
    lecteurs: dict[str, list[str]] = {}
    for nom, fiche in sorted(fiches(dossier).items()):
        presomptions = fiche.get("presomptions") or {}
        for presomption in presomptions if isinstance(presomptions, dict) else []:
            lecteurs.setdefault(presomption, []).append(nom)
    return lecteurs


def _date(valeur) -> date | None:
    if valeur is None or isinstance(valeur, date) and not isinstance(valeur, datetime):
        return valeur
    if isinstance(valeur, datetime):
        return valeur.date()
    return date.fromisoformat(str(valeur))


def a_relire(aujourd_hui: date, jours: int = 120, dossier: Path = REGLES,
             non_lues: dict[str, list[dict]] | None = None,
             sans_reponse: dict[str, list[dict]] | None = None) -> list[tuple[dict, list[str]]]:
    """La veille, vue de la carte : les fiches à relire, et pourquoi.

    Une fiche à vérifier, ou dont la règle manque au modèle ; une fiche lue il
    y a plus de ``jours`` jours, ou jamais ; une fiche dont la date de
    relecture est passée ; une fiche dont un article cité a une rédaction en
    vigueur ou à venir qu'elle n'a pas lue, quand ``non_lues`` les donne
    (``textes.non_lues``, action 184) ; une fiche qui doit sa réponse à une
    rédaction inscrite après la pose du sixième cliquet, avec le jour où la
    suite avertira, ou ne dit rien d'une rédaction en vigueur ou à venir d'un
    article qu'elle cite, quand ``sans_reponse`` les donne
    (``textes.sans_reponse``, note de décision 0009). Dans l'ordre des états,
    puis des noms.
    """
    rang = {etat: i for i, etat in enumerate(etats())}
    sortie = []
    for fiche in fiches(dossier).values():
        raisons = []
        if fiche.get("etat") in ("a_verifier", "manquante"):
            raisons.append(fiche["etat"])
        sources = fiche.get("sources") or {}
        lue = _date(sources.get("lu_le"))
        if lue is None:
            raisons.append("jamais lue")
        elif (aujourd_hui - lue).days > jours:
            raisons.append(f"lue il y a {(aujourd_hui - lue).days} jours")
        prochaine = _date(sources.get("prochaine_relecture"))
        if prochaine is not None and prochaine <= aujourd_hui:
            raisons.append(f"relecture prévue le {prochaine}")
        vivantes = len([r for r in (non_lues or {}).get(fiche["id"], [])
                        if r["vivante"] and not r["homonyme"]])
        if vivantes:
            raisons.append(f"{vivantes} rédaction{'s' * (vivantes > 1)} en vigueur ou à venir "
                           f"non lue{'s' * (vivantes > 1)} "
                           f"(python scripts/textes.py --non-lues {fiche['id']})")
        dues = [r for r in (sans_reponse or {}).get(fiche["id"], [])
                if r["echeance"] is not None or r["dit"] is None]
        if dues:
            echeances = [r["echeance"] for r in dues if r["echeance"] is not None]
            raisons.append(f"{len(dues)} rédaction{'s' * (len(dues) > 1)} en vigueur ou à "
                           f"venir sans réponse"
                           + (f", la suite avertit après le {min(echeances)}" if echeances else "")
                           + f" (python scripts/textes.py --sans-reponse {fiche['id']})")
        if raisons:
            sortie.append((fiche, raisons))
    return sorted(sortie, key=lambda x: (rang.get(x[0].get("etat"), len(rang)), x[0]["id"]))
