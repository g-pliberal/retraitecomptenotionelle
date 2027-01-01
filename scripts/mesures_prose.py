"""Ce que le modèle calcule, sous un nom que la prose peut citer.

    <!--chiffre:mesure(ecart?scenario=2&generation=1930)-->-83,9<!--/--> %

Les sondes de ``verifier_prose.py`` lisent le dépôt : un fichier, une table,
une cellule. Elles ne savaient pas lire le MODÈLE, et c'était le gros de ce
qui restait : les six résultats du README, le §5 de ``limites.md``, les
sections chiffrées de la méthodologie disent ce que le modèle calcule, un
écart en pourcentage, un coût en milliards, une part de PIB. Ces chiffres-là
ne sont dans aucune table ; ils étaient recopiés d'une exécution, et ils
vieillissaient à chaque changement du modèle sans que rien le dise. Le
18 septembre, le README donnait −81,5 % à la génération 1930 sous la règle
par défaut ; aucune carrière du dépôt ne rendait plus ce chiffre.

Chaque mesure est une fonction nommée, qui prend ses réglages en
``clé=valeur`` et rend UN nombre, dans l'unité où la prose l'écrit : un écart
en pour-cent, un coût en milliards d'euros. Les objets coûteux — un simulateur
par jeu de règles, une carrière simulée — ne se calculent qu'une fois par
processus, quel que soit le nombre de chiffres qui les citent. Les plus
lourds, le coût agrégé et ses variantes, vingt secondes chacun, se gardent en
plus sur le disque d'une exécution à l'autre, dans la mémoire que les tests
partagent (``retraite_notionnelle.memoire``), tant que ni le modèle ni ses
données ne bougent, et se font d'avance, ensemble, quand la prose se contrôle
(« Les calculs lourds », plus bas).

Ajouter une mesure, c'est ajouter une fonction à ``MESURES`` : son nom est ce
que la prose écrit, sa docstring ce que ``--sondes`` imprime.
"""

from __future__ import annotations

import hashlib
import html
import multiprocessing
import os
import re
import sys
from concurrent.futures import Executor, Future, ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from retraite_notionnelle.somme import somme_ordonnee  # noqa: E402

#: Les scénarios par leur numéro, celui que la prose emploie partout.
SCENARIOS = {
    "1": "actuel",
    "2": "notionnel_retroactif",
    "3": "notionnel_prospectif",
    "4": "notionnel_retroactif_employeur",
    "5": "notionnel_prospectif_employeur",
    "6": "notionnel_liberal",
    "garantie": "garantie_vieillesse_liberal",
}

#: La carrière de référence de la prose : celle du tableau des générations du
#: README, que ``construire_tableaux_md.py`` calcule — un salarié du privé non
#: cadre, entré à vingt ans et parti à soixante-deux. Une mesure qui en veut
#: une autre le dit dans ses réglages.
CARRIERE = {"affiliation": "salarie_prive_non_cadre", "sexe": "H",
            "debut": "20", "depart": "62"}


def _scenario(nom: str) -> str:
    if nom not in SCENARIOS:
        raise ValueError(f"scénario inconnu « {nom} » ; attendu : {', '.join(SCENARIOS)}")
    return SCENARIOS[nom]


@lru_cache(maxsize=None)
def _parametres(indexation: str = "", lissage: str = "", contribution_etat: str = ""):
    """Les paramètres par défaut, sous la règle et le lissage demandés.

    ``contribution_etat=entiere`` : le taux de l'État porté entier au compte,
    le défaut jusqu'au 24 septembre 2026 ; la prose le mesure pour dire ce que
    sa part « retraite seule », le défaut depuis, a déplacé.
    """
    from retraite_notionnelle import Parametres
    from retraite_notionnelle.config import ContributionEtat, ModeIndexation

    parametres = Parametres()
    if indexation:
        parametres = replace(parametres, mode_indexation=ModeIndexation(indexation))
    if lissage:
        parametres = replace(parametres, lissage_indexation=int(lissage))
    if contribution_etat:
        parametres = replace(parametres,
                             contribution_etat=ContributionEtat(contribution_etat))
    return parametres


@lru_cache(maxsize=None)
def _simulateur(parametres):
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    return SimulateurDeDonnees(parametres)


def _pont():
    """Le pont, par où le Python fait calculer le moteur JavaScript."""
    from retraite_notionnelle import pont

    return pont


def _regle(fonction: str, *arguments, parametres=None):
    """Une règle du moteur d'une carrière, appelée au portage par le pont
    (``pont.droit``), sous le nom de son jumeau Python et sous ``parametres``,
    ceux de référence sans eux : ce qu'elle rend. Le moteur n'a qu'un
    exemplaire, en JavaScript (action 161) ; une règle que le portage refuse
    d'appeler dit pourquoi."""
    lus, refus = _pont().droit({"regle": (fonction, *arguments)}, parametres)
    if refus:
        raise ValueError(refus["regle"])
    return lus["regle"]


#: L'exemple du §3 du README : une fonctionnaire d'État née en 1975, vingt pour
#: cent de primes, partie à soixante-quatre ans. ``exemple=fonctionnaire`` le
#: désigne d'un mot, et ``construire_tableaux_md.py`` en écrit la sortie.
EXEMPLES = {
    "fonctionnaire": {"generation": "1975", "sexe": "F",
                      "affiliation": "fonctionnaire_etat", "debut": "22",
                      "depart": "64", "primes": "0.2", "profil": "ascendant"},
    # L'agent de conduite de l'introduction du README, parti à cinquante ans
    # avant la bascule : ses scénarios 3 et 5 sont le système actuel.
    "sncf": {"generation": "1955", "sexe": "H", "affiliation": "agent_sncf_conduite",
             "debut": "20", "depart": "50", "niveau": "1.1", "profil": "ascendant"},
    # Deux salariés du privé non cadres, actifs à la bascule, pour la fiche
    # de paie : au salaire moyen, et au SMIC — le niveau et le profil plat du
    # cas type « smic_carriere_complete ».
    "salaire_moyen": {"generation": "1980", "sexe": "H",
                      "affiliation": "salarie_prive_non_cadre", "debut": "22",
                      "depart": "64", "niveau": "1.0", "profil": "plat"},
    # La carrière que `limites.md` §5 quater oppose à la littérature : une
    # carrière ascendante au salaire moyen, entrée à 22 ans, née en 1975,
    # liquidée à 64 ans — dans le privé et à l'État.
    "litterature_prive": {"generation": "1975", "sexe": "H",
                          "affiliation": "salarie_prive_non_cadre", "debut": "22",
                          "depart": "64", "niveau": "1.0", "profil": "ascendant"},
    "litterature_etat": {"generation": "1975", "sexe": "H",
                         "affiliation": "fonctionnaire_etat", "debut": "22",
                         "depart": "64", "niveau": "1.0", "profil": "ascendant"},
    "smic": {"generation": "1980", "sexe": "H",
             "affiliation": "salarie_prive_non_cadre", "debut": "22",
             "depart": "64", "niveau": "1.0", "profil": "smic"},
}


@lru_cache(maxsize=None)
def _simulation(parametres, options: tuple[tuple[str, object], ...]) -> dict:
    """La carrière d'un seul statut que le portage bâtit de ces options, celles
    de ``carriere_simple``, et simule sous ``parametres`` (``pont.droit``,
    ``"simulateur.simuler"``) : son résultat, tel que les témoins l'écrivent
    (``resultat``), le diviseur de chaque scénario (``diviseurs``) et la fiche
    de paie de l'année de référence (``remuneration``). Une fois par
    processus."""
    pont = _pont()
    return _regle("simulateur.simuler", pont.SIMULATEUR, pont.CarriereSimple(dict(options)),
                  parametres=parametres)


def _carriere_de(reglages: dict[str, str]):
    """Les paramètres et les options de ``carriere_simple`` que désignent les
    réglages d'une mesure : la carrière de référence, celle d'un exemple, ce
    que les réglages en changent."""
    exemple = reglages.get("exemple")
    if exemple is not None and exemple not in EXEMPLES:
        raise ValueError(f"exemple inconnu « {exemple} » ; il y a {', '.join(EXEMPLES)}")
    voulu = {**CARRIERE, **EXEMPLES.get(exemple, {}), **reglages}
    parametres = _parametres(voulu.get("indexation", ""), voulu.get("lissage", ""),
                             voulu.get("contribution_etat", ""))
    options = {"annee_naissance": int(voulu["generation"]), "sexe": voulu["sexe"],
               "affiliation": voulu["affiliation"], "age_debut": int(voulu["debut"]),
               "age_liquidation": int(voulu["depart"])}
    primes, niveau = float(voulu.get("primes", 0) or 0), float(voulu.get("niveau", 0) or 0)
    if primes:
        options["part_primes"] = primes
    if niveau:
        options["niveau_salaire"] = niveau
    if voulu.get("profil", ""):
        options["profil_carriere"] = voulu["profil"]
    return parametres, options


def _simulation_de(reglages: dict[str, str]) -> dict:
    parametres, options = _carriere_de(reglages)
    return _simulation(parametres, tuple(options.items()))


def _du_scenario(simulation: dict, scenario: str) -> dict:
    """Ce que le résultat d'une simulation porte d'un scénario."""
    scenarios = simulation["resultat"]["scenarios"]
    if scenario not in scenarios:
        raise ValueError(f"la simulation d'une carrière ne porte pas « {scenario} » ; "
                         f"il y a {', '.join(scenarios)}")
    return scenarios[scenario]


def _nombre(valeur) -> float:
    """Un nombre du résultat : le pont rend ``None`` pour un nombre non fini."""
    return float("nan") if valeur is None else valeur


def ecart(**reglages: str) -> float:
    """Écart d'un scénario au système actuel, en %, sur une carrière.

    ``scenario`` (2 à 6) et ``generation`` sont requis ; ``indexation``,
    ``lissage``, ``affiliation``, ``sexe``, ``debut``, ``depart``, ``primes``
    et ``profil`` changent la règle ou la carrière, qui est sinon celle du
    tableau des générations du README ; ``exemple=…`` en désigne une autre
    d'un mot.
    """
    lu = _du_scenario(_simulation_de(reglages), _scenario(reglages["scenario"]))
    return _nombre(lu["variation_vs_actuel"]) * 100


def pension(**reglages: str) -> float:
    """Pension annuelle d'un scénario, en euros courants, sur une carrière.

    Mêmes réglages que ``ecart`` ; ``exemple=fonctionnaire`` pour celle du
    §3 du README. ``part=totale`` y ajoute le pilier capitalisé,
    ``part=capitalisee`` n'en rend que la rente, ``part=obligatoire`` et
    ``part=volontaire`` chacun de ses deux morceaux.
    """
    lu = _du_scenario(_simulation_de(reglages), _scenario(reglages["scenario"]))
    part = reglages.get("part", "repartition")
    if part == "repartition":
        return lu["pension_annuelle"]
    if part == "totale":
        return lu["pension_totale"]
    if part == "capitalisee":
        return lu["rente_capitalisation_obligatoire"]
    if part == "obligatoire":
        return lu["rente_capitalisation_obligatoire"] - lu["rente_capitalisation_volontaire"]
    if part == "volontaire":
        return lu["rente_capitalisation_volontaire"]
    raise ValueError(f"part inconnue « {part} »")


def aujourd_hui(**reglages: str) -> float:
    """La pension d'aujourd'hui d'un retraité, en écart à sa pension de départ
    ramenée par l'indice des prix, en % — ce que la page lui affichait avant.

    Mêmes réglages de carrière que ``ecart`` : la carrière doit être déjà
    liquidée. ``quoi=coefficient&regime=…`` rend plutôt le coefficient nominal
    que le texte d'un régime a appliqué depuis le départ.
    """
    resultat = _simulation_de(reglages)["resultat"]
    servi = resultat["aujourd_hui"]
    if servi is None:
        raise ValueError("cette carrière n'est pas encore liquidée")
    actuel = servi["actuel"]
    quoi = reglages.get("quoi", "ecart_aux_prix")
    if quoi == "coefficient":
        return next(r["coefficient"] for r in actuel["par_regime"]
                    if r["regime"] == reglages["regime"])
    if quoi != "ecart_aux_prix":
        raise ValueError(f"quoi inconnu « {quoi} »")
    macro = _simulateur(_parametres(reglages.get("indexation", ""),
                                    reglages.get("lissage", ""))).macro
    par_les_prix = resultat["scenarios"]["actuel"]["pension_annuelle"] * macro.coefficient_prix(
        resultat["assure"]["annee_liquidation"], servi["annee"])
    return (actuel["pension_annuelle"] / par_les_prix - 1) * 100


def part_salariale_versee(**reglages: str) -> float:
    """Part de la cotisation totale versée par l'assuré lui-même, en %, sur une carrière."""
    return 100 - part_employeur(**reglages)


def part_employeur(**reglages: str) -> float:
    """Part de la cotisation totale versée par l'employeur, en %, sur une carrière."""
    return _simulation_de(reglages)["resultat"]["contribution_employeur"]["part"] * 100


def retraite_seule(**reglages: str) -> float:
    """Sous ``contribution_etat=retraite_seule``, le défaut, ce que l'État porte au compte, en %.

    Sans ``annee`` : la proportion du taux versé, la même chaque année. Avec :
    le taux porté au compte cette année-là. ``militaire=1`` pour un militaire,
    dont la proportion se prend sur son propre taux à partir de 2006.
    """
    parametres = _parametres(contribution_etat="retraite_seule")
    civil, du_militaire, du_militaire_sur_taux_civil = _regle(
        "compte.parts_retraite_seule", _pont().SIMULATEUR, parametres=parametres)
    militaire = reglages.get("militaire") == "1"
    if "annee" not in reglages:
        return (du_militaire if militaire else civil) * 100
    from retraite_notionnelle.donnees.regimes import ContributionsEmployeurPubliques

    verse = ContributionsEmployeurPubliques(parametres.racine_donnees).taux(
        "fonction_publique_etat", int(reglages["annee"]), militaire)
    if not militaire:
        return verse.taux * civil * 100
    return verse.taux * (du_militaire if verse.militaire else du_militaire_sur_taux_civil) * 100


def cumul_indexation(**reglages: str) -> float:
    """Ce qu'une règle d'indexation fait d'un euro, de ``de`` à ``a``.

    ``regle`` est un mode d'indexation (``pib_nominal``, ``prix``…) ;
    ``lissage`` au besoin. Rend le coefficient, « ×5,44 ».
    """
    parametres = _parametres(reglages.get("regle", ""), reglages.get("lissage", ""))
    return _regle("indexation.coefficient", _pont().SIMULATEUR,
                  int(reglages["de"]), int(reglages["a"]), parametres=parametres)


def conserve(**reglages: str) -> float:
    """Pouvoir d'achat qu'une règle conserve de 1940 à 2025, en %.

    La colonne du tableau des règles d'indexation, celle que le site affiche.
    ``de`` et ``a`` en changent les bornes.
    """
    from retraite_notionnelle.web.site import module

    # Les bornes que le site compare : son texte les écrit, en JavaScript.
    site = module("pages")
    bornes = {"de": reglages.get("de", str(site.ANNEE_VERSEMENT_COMPARE)),
              "a": reglages.get("a", str(site.ANNEE_ARRIVEE_COMPAREE))}
    regle = cumul_indexation(**{**reglages, **bornes})
    prix = cumul_indexation(regle="prix", **bornes)
    return regle / prix * 100


def fois_prix(**reglages: str) -> float:
    """Combien de fois les prix une règle rend de 1940 à 2025 — « onze fois »."""
    return conserve(**reglages) / 100


#: Une ligne de résultat de la page Simuler, puis sa glose : ce que
#: ``tests/test_parcours.py`` en lit pour confronter le parcours.
_LIGNE_SIMULEE = re.compile(r'<div class="scenario">(.*?)<div class="glose">(.*?)</div>', re.S)
#: Les chiffres d'une ligne — salaire, pension, ce que les recettes paient —,
#: chacun jusqu'au suivant.
_CHIFFRE_SIMULE = re.compile(r'<span class="chiffre (\w+)">(.*?)(?=<span class="chiffre |\Z)', re.S)
#: Un nombre tel que la page l'écrit, l'espace fine entre les milliers :
#: « 2 754 », « -20,4 », « +48 886 ».
_AFFICHE = r"[+−-]?\d{1,3}(?:\s\d{3})+(?:,\d+)?|[+−-]?\d+(?:,\d+)?"


@lru_cache(maxsize=None)
def _page_simulee(saisie: tuple[tuple[str, str], ...]) -> str:
    """La page Simuler de cette saisie, rendue par le portage, une fois."""
    from retraite_notionnelle.web.site import rendre

    return rendre("/simuler", dict(saisie))[1]


def _affiche(ecrit: str) -> float:
    return float(re.sub(r"\s", "", ecrit).replace("−", "-").replace(",", "."))


def _texte(corps: str) -> str:
    """Ce qu'on lit d'un morceau de page : balises ôtées, blancs repliés."""
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corps)))


def simulateur(**reglages: str) -> float:
    """Ce que la page Simuler affiche pour une saisie, à l'arrondi de l'écran.

    Les réglages sont la saisie, ceux de l'adresse que la prose donne —
    ``naissance=1975-01-01&statut=…&montants=net`` ; ``montants=net`` seul
    pour l'exemple que la page ouvre déjà rempli. La page se rend par le
    portage, une fois par saisie, comme ``tests/test_parcours.py`` la rend
    pour confronter les carrières du parcours (action 163). ``systeme`` (1 à
    4) choisit une ligne et ``quoi`` ce qu'on en lit : ``pension``, le défaut,
    ``salaire``, ``finance`` — ce que les recettes en paient vraiment — et
    ``gain``, ce que le salaire y gagne, en euros par mois ; ``ecart`` au
    système actuel et ``financee``, la part que les recettes paient, en %.
    Sous « Et pendant que vous cotisez », sans ``systeme`` : ``gain_cumule``
    jusqu'au départ, les ``annees`` qui l'en séparent, et ``gain_avant``, ce que
    le salaire gagne tant qu'une caisse de l'assuré n'est pas au compte.
    ``quoi=courbe`` lit la pension de l'``annee``, sous le ``systeme`` 1 ou 4, sur la
    courbe « Votre pension, année après année ».
    """
    quoi = reglages.pop("quoi", "pension")
    systeme = reglages.pop("systeme", None)
    annee = reglages.pop("annee", None)
    page = _page_simulee(tuple(sorted(reglages.items())))
    if quoi == "courbe":
        tableau = page.partition('aria-label="Votre pension, année après année')[2]
        tableau = tableau.partition('<table>')[2].partition("</table>")[0]
        lignes = [[_texte(case).strip() for case in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", ligne)]
                  for ligne in tableau.split("<tr>")[1:]]
        points = {(titre[0], ligne[0]): case for ligne in lignes[1:]
                  for titre, case in zip(lignes[0][1:], ligne[1:])}
        if not re.fullmatch(_AFFICHE, points.get((systeme, annee), "")):
            raise ValueError(f"la courbe ne porte pas de système {systeme} en {annee}")
        return _affiche(points[systeme, annee])
    if quoi == "gain_avant":
        avant = re.search(rf"à partir de \d{{4}} ?, et ({_AFFICHE}) € d'ici là",
                          _texte(page.partition('id="salaire-net"')[2]))
        if not avant:
            raise ValueError("la page ne donne qu'une fiche de paie pour cette saisie")
        return _affiche(avant.group(1))
    if quoi in ("gain_cumule", "annees"):
        reste = re.search(rf"Sur les (\d+) années qui vous séparent de la retraite : "
                          rf"({_AFFICHE}) €", _texte(page.partition('id="salaire-net"')[2]))
        if not reste:
            raise ValueError("la page ne dit pas ce que le salaire gagne jusqu'au départ")
        return float(reste.group(1)) if quoi == "annees" else _affiche(reste.group(2))
    ligne = next(((bloc, glose) for bloc, glose in _LIGNE_SIMULEE.findall(page)
                  if re.search(rf'<span class="titre">{systeme}\.', bloc)), None)
    if ligne is None:
        raise ValueError(f"la page ne rend pas de ligne « {systeme} » pour cette saisie")
    chiffres = dict(_CHIFFRE_SIMULE.findall(ligne[0]))
    somme, ecart = r'<span class="somme">([^<]+)</span>', r'<span class="ecart">([^<€]+)€'
    lus = {"pension": (chiffres.get("principal", ""), somme),
           "salaire": (chiffres.get("salaire", ""), somme),
           "finance": (chiffres.get("finance", ""), somme),
           "gain": (chiffres.get("salaire", ""), ecart),
           "ecart": (_texte(ligne[1]), rf"écart au système actuel : ({_AFFICHE}) %"),
           "financee": (_texte(ligne[1]), rf"n'en paient que ({_AFFICHE}) %")}
    if quoi not in lus:
        raise ValueError(f"quoi inconnu « {quoi} » ; il y a {', '.join(lus)}, "
                         "gain_avant, gain_cumule, annees, courbe")
    trouve = re.search(lus[quoi][1], lus[quoi][0])
    if not trouve:
        raise ValueError(f"la ligne {systeme} de la page n'affiche pas de « {quoi} »")
    return _affiche(trouve.group(1))


#: Une fiche de tête (``fiche``, dans ``gabarit.js``) : sa valeur, son
#: étiquette, puis sa précision quand elle en a une.
_FICHE = re.compile(r'<div class="fiche"><div class="valeur">(?P<valeur>.*?)</div>'
                    r'<div class="etiquette">(?P<etiquette>.*?)</div>'
                    r'(?:<div class="precision">(?P<precision>.*?)</div>)?</div>', re.S)


@lru_cache(maxsize=None)
def _page(chemin: str) -> str:
    """Une page du site, sans saisie, rendue par le portage, une fois."""
    from retraite_notionnelle.web.site import rendre

    return rendre(chemin, {})[1]


def reperes(chemin: str) -> list[dict[str, str]]:
    """Les fiches qui ouvrent une page, dans l'ordre : leur valeur, leur
    étiquette et leur précision, telles qu'on les lit."""
    _, ouverture, reste = _page(chemin).partition('<div class="fiches reperes">')
    if not ouverture:
        raise ValueError(f"la page {chemin} n'a pas de repères")
    lues = []
    while fiche := _FICHE.match(reste):
        lues.append({quoi: _texte(lu or "").strip() for quoi, lu in fiche.groupdict().items()})
        reste = reste[fiche.end():]
    return lues


def repere(**reglages: str) -> float:
    """Ce qu'une page affiche dans ses repères, les fiches qui l'ouvrent.

    ``chemin=/cout`` désigne la page, ``rang`` la fiche, à partir de 1, et
    ``quoi`` ce qu'on en lit : ``valeur``, le défaut, son grand chiffre,
    ``precision``, le premier nombre de la ligne qui le précise, ou
    ``etiquette``, celui de son étiquette — l'année que la page récrit avec
    ses données, « Versé aux retraités en 2025 ». Le parcours
    fait lire les trois chiffres en tête des pages Coût et Pourquoi changer
    dans l'ordre où elles les donnent (action 163) : le rang les désigne, et
    non l'étiquette, que les pages retouchent sans que le chiffre change —
    « VOS cotisations », le 17 octobre 2026.
    """
    quoi = reglages.get("quoi", "valeur")
    if quoi not in ("valeur", "precision", "etiquette"):
        raise ValueError(f"quoi inconnu « {quoi} » ; il y a valeur, precision, etiquette")
    chemin = reglages["chemin"]
    lues = reperes(chemin)
    rang = int(reglages["rang"])
    if not 1 <= rang <= len(lues):
        raise ValueError(f"la page {chemin} a {len(lues)} repères, pas de rang {rang}")
    trouve = re.search(_AFFICHE, lues[rang - 1][quoi])
    if not trouve:
        raise ValueError(f"le repère {rang} de la page {chemin} n'a pas de {quoi} chiffrée")
    return _affiche(trouve.group(0))


def _cout(ponderation: str = "effectifs", age_legal: str = "", emploi_reportes: str = "",
          contribution_etat: str = "", champ: str = ""):
    """Le coût agrégé, sous les règles par défaut — celui de la page Coût.

    ``age_legal=aucun`` retire l'âge légal de la proposition : elle part alors
    aux âges du scénario 4, et la prose peut dire ce que la mesure déplace.
    ``emploi_reportes=1`` règle la part des reportés en emploi
    (``Parametres.part_reportes_en_emploi``), la moitié par défaut.
    ``contribution_etat=entiere`` porte au compte le taux de l'État entier, et
    non sa seule part « retraite ». ``champ=cor`` compare la trajectoire à celle
    du COR (``cout.comparer_au_cor``).

    Vingt secondes chacun : c'est un calcul lourd (``_lourd``), gardé sur le
    disque et fait d'avance, en parallèle, quand la prose se contrôle. Les
    réglages se vérifient ici, pour qu'une faute se dise sans attendre.
    """
    if age_legal not in ("", "aucun"):
        raise ValueError(f"age_legal attend « aucun », reçu « {age_legal} »")
    if emploi_reportes and not 0.0 <= float(emploi_reportes) <= 1.0:
        raise ValueError(f"emploi_reportes attend une part entre 0 et 1, reçu « {emploi_reportes} »")
    _parametres(contribution_etat=contribution_etat)
    return _lourd("_calculer_cout", ponderation, age_legal, emploi_reportes,
                  contribution_etat, champ == "cor")


def _calculer_cout(ponderation: str, age_legal: str, emploi_reportes: str,
                   contribution_etat: str, comparaison: bool):
    from retraite_notionnelle import memoire

    parametres = _parametres(contribution_etat=contribution_etat)
    if age_legal == "aucun":
        parametres = replace(parametres, age_legal_liberal=None)
    if emploi_reportes:
        parametres = replace(parametres, part_reportes_en_emploi=float(emploi_reportes))
    return memoire.cout(parametres, ponderation=ponderation, comparaison=comparaison)


def _cout_de(reglages: dict[str, str]):
    return _cout(reglages.get("ponderation", "effectifs"), reglages.get("age_legal", ""),
                 reglages.get("emploi_reportes", ""), reglages.get("contribution_etat", ""),
                 reglages.get("champ", ""))


def cumul_passe(**reglages: str) -> float:
    """Cumul du coût d'un système sur les années observées, en Md€ constants.

    ``scenario`` : 1 à 6. ``ponderation=egale`` pour l'ancienne convention.
    """
    return _cout_de(reglages).cumul(_scenario(reglages["scenario"])) / 1000


def ecart_passe(**reglages: str) -> float:
    """Écart du cumul observé d'un système à celui du système actuel, en %."""
    cout = _cout_de(reglages)
    return (cout.cumul(_scenario(reglages["scenario"])) / cout.cumul("actuel") - 1) * 100


def _avenir(reglages: dict[str, str]):
    ligne = _cout_de(reglages).avenir.annee(int(reglages["annee"]))
    if ligne is None:
        raise ValueError(f"l'année {reglages['annee']} n'est pas dans la trajectoire")
    return ligne


def cout_annee(**reglages: str) -> float:
    """Coût d'un système une année de la trajectoire, en Md€ constants."""
    return _avenir(reglages).cout_constants(_scenario(reglages["scenario"])) / 1000


def part_pib(**reglages: str) -> float:
    """Coût d'un système une année, en % du PIB de cette année ; ``borne=haute``
    pour la seconde lecture de la fourchette."""
    ligne = _avenir(reglages)
    scenario = _scenario(reglages["scenario"])
    if _borne_haute(reglages):
        return ligne.part_pib_derive(scenario) * 100
    return ligne.part_pib(scenario) * 100


def derive_cor(**reglages: str) -> float:
    """La dérive d'une année projetée, en % : de combien le rapport de chaque
    système notionnel grandirait si l'écart de la masse du modèle à la dépense
    du COR tenait tout entier au système actuel (``AvenirAnnuel.derive``)."""
    return (_avenir(reglages).derive - 1) * 100


def trajectoire_propre(**reglages: str) -> float:
    """Ce que le modèle donne LUI-MÊME au système actuel une année, sa masse à
    l'échelle de la dernière année publiée (``AvenirAnnuel.base_modele``) :
    en % du PIB, ou en Md€ constants avec ``en=milliards``. Ce n'est plus la
    trajectoire affichée, qui est celle du COR depuis le 5 octobre 2026 ; c'est
    le contrôle que le COR lui oppose. Avec champ=cor, le rapprochement utilise
    l'ancrage commun, les effectifs moyens de chaque génération, les mois dus
    et le minimum vieillesse estimé."""
    ligne = _avenir(reglages)
    if reglages.get("champ") == "cor":
        from retraite_notionnelle.donnees.equilibre import ComptesRetraite

        avenir = _cout_de(reglages).avenir
        comptes = ComptesRetraite(_parametres().racine_donnees)
        part = avenir.parts_pib_champ_cor(comptes)[ligne.annee]
        if reglages.get("en") == "milliards":
            return part * ligne.coefficient_constants * ligne.pib / 1000
        return part * 100
    if reglages.get("en") == "milliards":
        return ligne.base_modele / 1000
    return ligne.base_modele / ligne.coefficient_constants / ligne.pib * 100


def cumul_avenir(**reglages: str) -> float:
    """Cumul d'un système sur les années projetées, en Md€ constants."""
    return _cout_de(reglages).avenir.cumul(_scenario(reglages["scenario"])) / 1000


def ecart_avenir(**reglages: str) -> float:
    """Écart du cumul projeté d'un système à celui du système actuel, en %."""
    avenir = _cout_de(reglages).avenir
    return (avenir.cumul(_scenario(reglages["scenario"])) / avenir.cumul("actuel") - 1) * 100


def economie_pib(**reglages: str) -> float:
    """Ce qu'un système fait économiser une année, en points de PIB.

    La différence des parts de PIB du système actuel et du système désigné ;
    ``moins=5`` retranche l'économie d'un second système, pour dire de combien
    l'un économise plus que l'autre. ``en=milliards`` : la même économie en
    Md€ constants, ceux de la trajectoire dont les parts sont tirées.
    """
    ligne = _avenir(reglages)
    mesure = (ligne.cout_constants if reglages.get("en") == "milliards"
              else ligne.part_pib)
    economie = mesure("actuel") - mesure(_scenario(reglages["scenario"]))
    if "moins" in reglages:
        economie -= mesure("actuel") - mesure(_scenario(reglages["moins"]))
    return economie / 1000 if reglages.get("en") == "milliards" else economie * 100


def emploi_projete(**_: str) -> float:
    """Ce que l'emploi projeté par le COR fait de 2026 à l'horizon, en %.

    La croissance de l'emploi composée année par année, sur la série que lisent
    la masse salariale et le PIB projetés.
    """
    cumul = 1.0
    for ligne in _csv("emploi_projete.csv"):
        cumul *= 1 + float(ligne["croissance_emploi"])
    return (cumul - 1) * 100


def _salaire_moyen_annuel(annee: int) -> float:
    """Le salaire moyen par tête d'une année, tel que le moteur le prête aux
    multiples du salaire moyen (``salaireMoyenAnnuel`` du portage)."""
    return _regle("carriere.salaire_moyen_annuel", _pont().SIMULATEUR, annee)


def salaire_moyen(**reglages: str) -> float:
    """Le salaire moyen par tête d'une année, en euros bruts : ``annee=2024``.

    Celui que le modèle prête aux multiples du salaire moyen : les croissances
    de la série cumulées depuis son niveau certifié de l'année d'ancrage
    (``carriere.ancrage_salaire_moyen``).
    """
    return _salaire_moyen_annuel(int(reglages["annee"]))


def smic_annuel(**reglages: str) -> float:
    """Le salaire minimum d'une année entière à temps complet : ``annee=1970``.

    En euros bruts, ou, sous ``en=multiple``, en multiple du salaire moyen de
    la même année — ce que le cas type au SMIC gagne, rapporté à l'unité des
    autres cas types.
    """
    macro = _simulateur(_parametres()).macro
    annee = int(reglages["annee"])
    if reglages.get("en") == "multiple":
        return macro.smic_annuel(annee) / _salaire_moyen_annuel(annee)
    return macro.smic_annuel(annee)


def dependance(**reglages: str) -> float:
    """Rapport de dépendance démographique d'une année : 65 ans et plus sur 20-64 ans."""
    return _avenir(reglages).dependance


#: Les facteurs de la reconstitution que la sonde sait rendre, dans l'ordre
#: de ``Avenir.reconstitution_decomposee``.
FACTEURS_RECONSTITUTION = ("retraites", "pension", "reversion")


def reconstitution(**reglages: str) -> float:
    """Écart, en %, de la base que l'ancrage prête au modèle à la dépense
    observée, une année publiée : la projection du système actuel refaite à
    rebours (``Avenir.reconstitution``). Avec ``facteur=retraites``,
    ``pension`` ou ``reversion``, l'écart d'un de ses trois facteurs, contre
    l'enquête annuelle auprès des caisses : les personnes qui touchent un
    droit direct, leur pension moyenne, la réversion
    (``Avenir.reconstitution_decomposee``, action 147, étape 18)."""
    annee = int(reglages["annee"])
    facteur = reglages.get("facteur")
    if facteur is not None:
        from retraite_notionnelle.donnees.effectifs import EffectifsRetraites

        if facteur not in FACTEURS_RECONSTITUTION:
            raise ValueError(f"facteur attend {', '.join(FACTEURS_RECONSTITUTION)}, "
                             f"reçu « {facteur} »")
        effectifs = EffectifsRetraites(_parametres().racine_donnees)
        decompose = _cout_de(reglages).avenir.reconstitution_decomposee(
            effectifs.serie(EffectifsRetraites.TOUS_REGIMES), _depenses().droits_derives)
        if annee not in decompose:
            raise ValueError(f"l'année {annee} n'est pas dans la fenêtre de l'enquête : "
                             f"{min(decompose)}-{max(decompose)}")
        return (decompose[annee][FACTEURS_RECONSTITUTION.index(facteur)] - 1) * 100
    rapports = _cout_de(reglages).avenir.reconstitution()
    if annee not in rapports:
        raise ValueError(f"l'année {annee} n'est pas publiée : {min(rapports)}-{max(rapports)}")
    return (rapports[annee] - 1) * 100


#: Les caisses du classeur par régime du COR de juin 2024
#: (``regimes/retraites_projetes.csv``) que réunit chaque régime de sa figure
#: 2.7 : le classeur partage la FPE entre civils et militaires.
CAISSES_DES_REGIMES_COR = {
    "cnav": ("cnav",),
    "fpe": ("fonction_publique_etat_civile", "fonction_publique_etat_militaire"),
    "cnracl": ("cnracl",),
    "agirc_arrco": ("agirc_arrco",),
}


def decomposition(**reglages: str) -> float:
    """Variation, en %, d'un facteur de la dépense du système actuel, de
    ``de`` à ``a`` : ``facteur=retraites`` ou ``facteur=pension_relative``,
    chez le modèle (``Avenir.decomposition``) ou, avec ``source=cor``, chez le
    COR (``decomposition_depense_retraite.csv`` et
    ``croissance_depense_retraite.csv``) — d'un régime avec ``groupe=cnav``,
    ``fpe``, ``cnracl`` ou ``agirc_arrco``, chez l'un comme chez l'autre
    (``Avenir.decomposition_groupes``). Les retraités d'un régime sont ses
    têtes dans le modèle, et, chez le COR, ceux de son classeur par régime de
    juin 2024 (``CAISSES_DES_REGIMES_COR``), que le rapport de juin 2026 ne
    publie pas : un polypensionné compte dans chacun des siens, chez l'un
    comme chez l'autre (action 147, étape 17). Pour l'ensemble du modèle,
    ``champ=cor`` suit les bénéficiaires et les mois de pension de la
    trajectoire comparable (``Avenir.decomposition_service``)."""
    from retraite_notionnelle.donnees.effectifs import _lire_projetes
    from retraite_notionnelle.donnees.equilibre import REGIMES_DU_MODELE, ComptesRetraite

    facteur = reglages["facteur"]
    if facteur not in ("retraites", "pension_relative"):
        raise ValueError(f"facteur attend retraites ou pension_relative, reçu « {facteur} »")
    de, a = int(reglages["de"]), int(reglages["a"])
    groupe = reglages.get("groupe", "ensemble")
    if groupe != "ensemble" and groupe not in REGIMES_DU_MODELE:
        raise ValueError(f"groupe {groupe!r} : {sorted(REGIMES_DU_MODELE)} seulement")
    if reglages.get("source", "modele") == "cor":
        racine = _parametres().racine_donnees
        if facteur == "retraites" and groupe != "ensemble":
            projetes = _lire_projetes(racine / "reference" / "regimes" / "retraites_projetes.csv")
            caisses = CAISSES_DES_REGIMES_COR[groupe]
            if any(annee not in projetes.get(caisse, {})
                   for caisse in caisses for annee in (de, a)):
                raise ValueError(f"le classeur du COR ne compte pas les retraités "
                                 f"de {groupe} en {de} et en {a}")
            indice = (somme_ordonnee(projetes[caisse][a] for caisse in caisses)
                      / somme_ordonnee(projetes[caisse][de] for caisse in caisses))
        else:
            cor = ComptesRetraite(racine).decomposition
            indice = (cor.indice_croissance("retraites", de, a) if facteur == "retraites"
                      else cor.indice("pension_relative", groupe, de, a))
        if indice is None:
            raise ValueError(f"le COR ne publie pas {facteur} de {de} à {a}")
        return (indice - 1) * 100
    if a == de:
        return 0.0
    if groupe != "ensemble":
        par_groupe = _cout_de(reglages).avenir.decomposition_groupes(
            de, {groupe: REGIMES_DU_MODELE[groupe]})[groupe]
        if a not in par_groupe:
            raise ValueError(f"l'année {a} n'est pas dans la trajectoire")
        return (par_groupe[a][0 if facteur == "retraites" else 1] - 1) * 100
    avenir = _cout_de(reglages).avenir
    decompose = (avenir.decomposition_service(de) if reglages.get("champ") == "cor"
                 else avenir.decomposition(de))
    if a not in decompose:
        raise ValueError(f"l'année {a} n'est pas dans la trajectoire")
    return (decompose[a][0 if facteur == "retraites" else 1] - 1) * 100


def fusion(**reglages: str) -> float:
    """Un champ du régime unique qui naît à la bascule — ``champ=…``.

    Un taux (``taux_cotisation_retraite``, ``taux_cotisation_salarie``) se lit
    en %, le reste dans son unité : ``duree_requise`` en trimestres,
    ``age_ouverture`` en années.

    ``critere=le_plus_eleve`` (ou toute autre valeur de ``CritereTaux``)
    refait la fusion sous une autre règle de taux — la méthodologie dit
    pourquoi elle écarte le maximum, et il faut pouvoir dire ce qu'il vaut.
    ``pivot=regime_general`` rend plutôt, en %, ce que ce régime pivot apporte
    à la somme : la tranche 1, cotisation déplafonnée comprise, comme la
    fusion la compte.
    """
    bascule = _parametres().annee_bascule
    if "pivot" in reglages:
        return _regle("fusion.taux_total.tranche_1", _pont().SIMULATEUR,
                      reglages["pivot"], bascule) * 100
    fusionne = _regle("fusion.fusionner", _pont().SIMULATEUR, bascule, reglages.get("critere"))
    champ = reglages["champ"]
    if not isinstance(fusionne.get(champ), (int, float)):
        raise ValueError(f"le régime unique n'a pas de champ « {champ} »")
    valeur = float(fusionne[champ])
    return valeur * 100 if champ.startswith("taux") else valeur


def parametre(**reglages: str) -> float:
    """Un paramètre par défaut du modèle : ``nom=taux_cotisation_liberal``.

    Un taux, une part, un frais ou une prime se lit en %, le reste dans son
    unité — ``annee_bascule``, ``age_reference`` ; un rang désigne l'élément
    d'un tuple, ``frais_gestion_paliers.3.1`` le taux du quatrième palier et
    ``.3.0`` son année. C'est le réglage que le site prend quand on ne lui dit
    rien, et celui que la prose décrit. Plusieurs noms joints par ``+``
    s'additionnent : « 18 + 5 = 23 % » est une somme de deux paramètres, et
    la prose l'écrit.
    """
    if "+" in reglages["nom"]:
        return somme_ordonnee(parametre(**{**reglages, "nom": nom})
                   for nom in reglages["nom"].split("+"))
    parametres = _parametres()
    nom, *rangs = reglages["nom"].split(".")
    if not hasattr(parametres, nom):
        raise ValueError(f"les paramètres n'ont pas de champ « {nom} »")
    objet = getattr(parametres, nom)
    # Un rang désigne l'élément d'un tuple : les paliers de frais sont des
    # couples (année, taux), et ``frais_gestion_paliers.3.1`` est le taux du
    # quatrième.
    for rang in rangs:
        objet = objet[int(rang)]
    valeur = float(objet)
    en_pour_cent = (nom.startswith(("taux", "part", "frais", "prime"))
                    and not (rangs and rangs[-1] == "0"))
    return (valeur * 100 if en_pour_cent else valeur) * float(reglages.get("echelle", 1))


def constante(**reglages: str) -> float:
    """Une constante du modèle : ``de=module&nom=CONSTANTE``, ``echelle=100`` au besoin.

    Pour les bornes que le code fixe et que la prose annonce — la fenêtre de
    lissage la plus longue, l'âge d'entrée de la carrière de référence. Le
    module se nomme depuis ``src/`` (``retraite_notionnelle.config``), depuis
    ``scripts/`` (``construire_tableaux_md``), ou dans le portage
    (``moteur/js/saisie.js``, ``moteur/js/droit/liquider.js``) pour une
    constante qui ne s'écrit qu'en JavaScript — celles de la saisie, du texte
    du site, et du moteur d'une carrière, qui y fait foi (action 161) —, et se
    lit par node.
    """
    import importlib

    if reglages["de"].startswith("moteur/js/") and reglages["de"].endswith(".js"):
        from retraite_notionnelle.web.site import module

        objet = module(reglages["de"][len("moteur/js/"):-len(".js")])
    else:
        sys.path.insert(0, str(RACINE / "scripts"))
        objet = importlib.import_module(reglages["de"])
    # Une constante de classe se nomme par son chemin : l'âge d'ouverture de
    # l'ASPA est ``MinimumVieillesse.AGE_OUVERTURE``.
    # un rang désigne l'élément d'un couple — ``NOM.1`` le second —, et une
    # clé l'entrée d'une table : ``TRANCHES_CATEGORIE.Y_LT30``.
    for morceau in reglages["nom"].split("."):
        if morceau.isdigit() and isinstance(objet, (tuple, list)) and int(morceau) < len(objet):
            objet = objet[int(morceau)]
        elif isinstance(objet, dict) and morceau in objet:
            objet = objet[morceau]
        elif isinstance(objet, dict) and morceau in objet:
            # Une entrée de dictionnaire, comme l'âge de départ d'un exemple :
            # ``EXEMPLES.sncf.depart``.
            objet = objet[morceau]
        elif hasattr(objet, morceau):
            objet = getattr(objet, morceau)
        else:
            raise ValueError(f"{reglages['de']} n'a pas de « {reglages['nom']} »")
    return float(objet) * float(reglages.get("echelle", 1))


def poids_trimestre(**reglages: str) -> float:
    """Ce qu'un trimestre pèse dans une pension proratisée, en % : ``generation=1965``.

    L'inverse de la durée requise de la génération, lue dans sa table.
    """
    import csv

    chemin = RACINE / "data/reference/legislation/duree_assurance_requise.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(r for r in flux if not r.startswith("#"))
                  if l["generation"] == reglages["generation"]]
    if len(lignes) != 1:
        raise ValueError(f"la génération {reglages['generation']} a {len(lignes)} lignes")
    return 100 / float(lignes[0]["trimestres"])


def taux_indexation(**reglages: str) -> float:
    """Ce qu'une règle accorde une seule année, en % : ``regle=prix&annee=1981``.

    La méthodologie oppose, année par année, ce que le compte reçoit et ce que
    les prix prennent ; ``cumul_indexation`` ne disait que le produit.
    """
    annee = int(reglages["annee"])
    return (cumul_indexation(**{**reglages, "de": str(annee - 1), "a": str(annee)}) - 1) * 100


def anticipation(**reglages: str) -> float:
    """Ce que coûte un départ anticipé à capital donné, en % de la pension.

    ``avance`` (les années d'anticipation), ``annee``, et au besoin
    ``reference`` — l'âge dont on s'écarte, l'âge de référence par défaut, si
    bien que la prose suit ce paramètre quand il bouge : le seul allongement
    du diviseur. Avec
    ``carriere=42``, les années non cotisées s'y ajoutent au prorata — l'ordre
    de grandeur que la méthodologie donne, qui ignore que les dernières
    cotisations pèsent plus que les premières. ``quoi=esperance`` rend plutôt
    les années d'espérance de vie que l'anticipation ajoute au diviseur.
    """
    simulateur = _pont().SIMULATEUR
    reference = float(reglages.get("reference", _parametres().age_reference_fixe))
    age = reference - float(reglages["avance"])
    annee = int(reglages["annee"])
    if reglages.get("quoi") == "esperance":
        esperance = "conversion.coefficient.esperance_residuelle"
        return (_regle(esperance, simulateur, age, annee)
                - _regle(esperance, simulateur, reference, annee))
    garde = _regle("conversion.effet_anticipation", simulateur, age, reference, annee)
    if "carriere" in reglages:
        duree = float(reglages["carriere"])
        garde *= (duree - (reference - age)) / duree
    return (1 - garde) * 100


def age_reference(**reglages: str) -> float:
    """L'âge de référence d'une liquidation de l'année ``annee``, en années.

    Avec ``depart=60``, l'anticipation qu'un départ à cet âge représente —
    la grandeur que la méthodologie illustre sur trois métiers.
    """
    age = _regle("age_reference.age", _pont().SIMULATEUR, int(reglages["annee"]))
    return age - float(reglages["depart"]) if "depart" in reglages else age


@lru_cache(maxsize=None)
def _prospectif(conversion: str, generation: int, debut: int, depart: int):
    """Le scénario 3 d'un salarié du privé, sous une convention de conversion :
    ce que son résultat en porte, et le diviseur auquel il sert sa pension."""
    from retraite_notionnelle.config import AgeConversionDroitsAcquis

    parametres = _parametres()
    if conversion:
        parametres = replace(parametres,
                             age_conversion_droits_acquis=AgeConversionDroitsAcquis(conversion))
    simulation = _simulation(parametres, (
        ("annee_naissance", generation), ("sexe", "H"),
        ("affiliation", "salarie_prive_non_cadre"), ("age_debut", debut),
        ("age_liquidation", depart)))
    return (_du_scenario(simulation, "notionnel_prospectif"),
            simulation["diviseurs"]["notionnel_prospectif"])


def droits_acquis(**reglages: str) -> float:
    """Ce que deviennent les droits d'avant la bascule, dans le scénario 3.

    ``generation``, ``debut``, ``depart`` ; ``conversion=liquidation`` pour la
    variante. ``quoi`` : ``pot`` (le capital constitué à la bascule, en €),
    ``figee`` (la pension figée qu'il convertit, en € par an), ``pension`` (la
    pension du scénario, en € par an), ``capital`` (le capital total à la
    liquidation, en €), ``diviseur_conversion`` et ``diviseur_service`` (les
    deux diviseurs, en années), ``age_conversion``.
    """
    resultat, diviseur = _prospectif(
        reglages.get("conversion", ""), int(reglages["generation"]),
        int(reglages["debut"]), int(reglages["depart"]))
    acquis = resultat["droits_acquis"]
    valeurs = {
        "pot": lambda: acquis["capital_a_la_bascule"],
        "figee": lambda: acquis["pension_figee"],
        "pension": lambda: resultat["pension_annuelle"],
        "capital": lambda: resultat["capital_notionnel"],
        "diviseur_conversion": lambda: acquis["diviseur"],
        "diviseur_service": lambda: diviseur,
        "age_conversion": lambda: acquis["age_conversion"],
        # Ce que la conversion à l'âge de référence retire d'un droit ouvert
        # quand on part avant : le rapport des deux diviseurs, en %.
        "ecart_diviseurs": lambda: (diviseur / acquis["diviseur"] - 1) * 100,
    }
    quoi = reglages["quoi"]
    if quoi not in valeurs:
        raise ValueError(f"« {quoi} » n'est pas mesuré ; il y a {', '.join(valeurs)}")
    return valeurs[quoi]()


def droits_acquis_variation(**reglages: str) -> float:
    """Ce qu'une grandeur de ``droits_acquis`` gagne d'un âge de départ à l'autre, en %.

    Mêmes réglages, sauf ``depart`` : ``de=60&a=67``. C'est le « 28 %
    d'écart pour un passé identique » et le gain en capital de sept années de
    travail, que la méthodologie oppose d'une convention à l'autre.
    """
    communs = {c: v for c, v in reglages.items() if c not in ("de", "a")}
    depart = droits_acquis(**communs, depart=reglages["de"])
    arrivee = droits_acquis(**communs, depart=reglages["a"])
    return (arrivee / depart - 1) * 100


def approximation_revalorisation(**reglages: str) -> float:
    """Ce que l'ancienne approximation — « les salaires jusqu'en 1986, les prix
    depuis » — ajoute aux coefficients des arrêtés, de ``de`` à ``a``, en %.

    Elle reste le repli du moteur hors des colonnes publiées : ce qu'elle
    coûte n'est donc pas de l'histoire.
    """
    macro = _simulateur(_parametres()).macro
    de, a = int(reglages["de"]), int(reglages["a"])
    return (macro.coefficient_revalorisation_salaires(de, a)
            / macro.coefficient_revalorisation_portee_au_compte(de, a) - 1) * 100


def ecart_colonnes(**reglages: str) -> float:
    """Le plus petit écart entre deux colonnes publiées de revalorisation, en %.

    ``de=2022-01-01&a=2022-07-01`` : deux circulaires de la même année, sur
    toutes les années de perception qu'elles portent l'une et l'autre.
    """
    import csv

    chemin = RACINE / "data/reference/legislation/revalorisation_salaires.csv"
    colonnes: dict[str, dict[str, float]] = {}
    with chemin.open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(r for r in flux if not r.startswith("#")):
            colonnes.setdefault(ligne["date_effet"], {})[ligne["annee_perception"]] = float(
                ligne["coefficient"])
    de, a = colonnes[reglages["de"]], colonnes[reglages["a"]]
    return (min(a[annee] / de[annee] for annee in de if annee in a) - 1) * 100


def derive_revalorisation(**reglages: str) -> float:
    """Ce que coûte de reconstruire une colonne de revalorisation depuis une autre, en %.

    L'écart relatif entre la colonne publiée de l'année ``annee`` et celle
    qu'on en reconstruit, par rapport de deux valeurs, depuis ``ancre`` : une
    année, ``recente`` (la dernière colonne publiée) ou ``voisine`` (la
    suivante, la seule qui porte l'année reconstruite parmi ses perceptions).
    ``stat=mediane`` (défaut), ``moyenne`` ou ``max`` sur les années de
    perception — la médiane et le maximum sont ce que le récupérateur des
    circulaires tabule ; sans ``annee``, le pire de toutes les colonnes. Ce
    sont les colonnes de janvier, comme dans
    ``test_la_reconstruction_entre_colonnes_reste_dans_sa_derive``.
    """
    import csv
    from statistics import median

    chemin = RACINE / "data/reference/legislation/revalorisation_salaires.csv"
    tables: dict[int, dict[int, float]] = {}
    with chemin.open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(r for r in flux if not r.startswith("#")):
            if ligne["date_effet"].endswith("-01-01"):
                tables.setdefault(int(ligne["date_effet"][:4]), {})[
                    int(ligne["annee_perception"])] = float(ligne["coefficient"])

    def derive(annee: int) -> float:
        ancre = reglages.get("ancre", "voisine")
        if ancre == "voisine":
            suivantes = [a for a in tables if a > annee and annee in tables[a]]
            if not suivantes:
                raise ValueError(f"aucune colonne après {annee} ne porte cette année")
            ancre = min(suivantes)
        else:
            ancre = max(tables) if ancre == "recente" else int(ancre)
        if ancre == annee or annee not in tables.get(ancre, {}):
            raise ValueError(f"la colonne {ancre} ne reconstruit pas {annee}")
        diviseur = tables[ancre][annee]
        ecarts = [abs(tables[ancre][perception] / diviseur - publie) / publie
                  for perception, publie in tables[annee].items()
                  if perception < annee and perception in tables[ancre]]
        stat = reglages.get("stat", "mediane")
        if stat == "max":
            return max(ecarts) * 100
        if stat == "moyenne":
            return somme_ordonnee(ecarts) / len(ecarts) * 100
        if stat == "mediane":
            return median(ecarts) * 100
        raise ValueError(f"stat inconnue « {stat} »")

    if "annee" in reglages:
        return derive(int(reglages["annee"]))
    return max(derive(annee) for annee in tables if annee < max(tables))


def taux_statut(**reglages: str) -> float:
    """Ce que prélèvent ensemble des régimes une année, en % : ``regimes=a|b&annee=2023``.

    Tranche 1 de chacun, cotisation déplafonnée comprise — la grandeur que la
    fusion additionne pour son statut pivot, mais à l'année qu'on désigne.
    """
    annee, total = int(reglages["annee"]), 0.0
    for code in reglages["regimes"].split("|"):
        total += _regle("fusion.taux_total.tranche_1", _pont().SIMULATEUR, code, annee)
    return total * 100


@lru_cache(maxsize=None)
def _mortalite_population(population: str, cas: str, generation: int):
    import mortalite_population
    from retraite_notionnelle.castypes import CAS_TYPES

    cas_type = next((c for c in CAS_TYPES if c.code == cas), None)
    if cas_type is None:
        raise ValueError(f"cas type inconnu « {cas} »")
    if population == "vingtile":
        simulateur = mortalite_population._simulateur(None)
        population = simulateur.mortalite.population_niveau_de_vie(
            mortalite_population.niveau_relatif(cas_type, generation))
    resultat = mortalite_population.mesurer(population, cas_type, generation)
    if resultat is None or "erreur" in resultat:
        raise ValueError(f"{cas} ne se mesure pas : {resultat}")
    return resultat


def mortalite_population(**reglages: str) -> float:
    """Ce que change une table de mortalité propre à une population, à capital égal.

    ``population`` (``fonctionnaires_civils_etat``, ou ``vingtile`` pour celui
    où le salaire du cas type le place), ``cas`` (code d'un cas type),
    ``generation``. ``quoi`` : ``annees`` (années de rente en plus, en moins
    si négatif), ``ecart`` (écart de pension du scénario ``scenario``, 4 par
    défaut, en %), ``transfert`` (sur la vie, en euros constants, scénario 1
    par défaut). ``abs=1`` rend la valeur sans son signe. C'est
    ``scripts/mortalite_population.py``, cellule par cellule.
    """
    resultat = _mortalite_population(reglages["population"], reglages["cas"],
                                     int(reglages["generation"]))
    quoi = reglages["quoi"]
    defaut = "4" if quoi == "ecart" else "1"
    ligne = next(l for l in resultat["scenarios"]
                 if l["numero"] == int(reglages.get("scenario", defaut)))
    valeurs = {
        "annees": lambda: resultat["esperance_population"] - resultat["esperance_commune"],
        "ecart": lambda: ligne["ecart"] * 100,
        "transfert": lambda: ligne["transfert_vie"],
    }
    if quoi not in valeurs:
        raise ValueError(f"« {quoi} » n'est pas mesuré ; il y a {', '.join(valeurs)}")
    # La prose dit le sens en mots — « 3,0 ans de MOINS », « retirés » — et
    # le nombre sans signe : ``abs=1`` le lui rend ainsi.
    valeur = valeurs[quoi]()
    return abs(valeur) if reglages.get("abs") else valeur


def table_mortalite(**reglages: str) -> float:
    """Ce que change le choix de la table, à ``age`` et à la date ``annee``.

    ``quoi=moment`` : les années d'espérance de vie qu'une table du moment
    retire à la table de génération ; ``quoi=sexe`` : ce qu'une table sexuée
    retirerait à la pension d'une femme face à la table unisexe, en %.
    Population générale dans les deux cas.
    """
    mortalite = _simulateur(_parametres()).mortalite
    age, annee = float(reglages["age"]), float(reglages["annee"])
    generation = mortalite.esperance_residuelle(age, annee, None, True)
    if reglages["quoi"] == "moment":
        return generation - mortalite.esperance_residuelle(age, annee, None, False)
    if reglages["quoi"] == "sexe":
        return (1 - generation / mortalite.esperance_residuelle(age, annee, "F", True)) * 100
    raise ValueError(f"« {reglages['quoi']} » n'est pas mesuré ; il y a moment, sexe")


def part_pensions_sous(**reglages: str) -> float:
    """La part des retraités dont la pension brute mensuelle est sous ``borne``, en %.

    ``annee`` : le millésime de la distribution de la DREES
    (``macro/distribution_pensions.csv``), tous sexes.
    """
    import csv

    chemin = RACINE / "data/reference/macro/distribution_pensions.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(r for r in flux if not r.startswith("#"))
                  if l["annee"] == reglages["annee"] and l["sexe"] == "ensemble"]
    if not lignes:
        raise ValueError(f"pas de distribution pour {reglages['annee']}")
    return somme_ordonnee(float(l["part_pct"]) for l in lignes
               if float(l["borne_mensuelle"]) < float(reglages["borne"]))


def fiche_regime(**reglages: str) -> float:
    """Un champ des lignes d'une fiche de régime, telle qu'elle est écrite, dans
    le bloc qui le porte (note de décision 0009).

    ``regime=regime_general&champ=part_salariale`` ;
    ``de`` et ``a`` bornent l'année de DÉBUT des lignes retenues (``a``
    vaut ``de`` si on l'omet), tout autre réglage filtre sur un champ de la
    ligne (``assiette=tranche_b``). ``stat=min`` ou ``stat=max`` quand
    plusieurs lignes répondent, sinon elles doivent toutes s'accorder.
    Un champ dont le nom commence par ``part`` ou ``taux`` se lit en %.

    La fiche ÉCRITE, et non le catalogue chargé : le régime général y reçoit
    ses taux année par année, et la méthodologie dit précisément ce que les
    fiches portent avant ce découpage. Un fichier par régime, nommé de son
    code ; avant la phase 6, la sonde demandait aussi le fichier (``fichier=``)
    où le régime était rangé.
    """
    from retraite_notionnelle.donnees.axes import famille
    from retraite_notionnelle.donnees.regimes import fiche_de_regime

    speciaux = {"regime", "champ", "de", "a", "stat"}
    try:
        regime = fiche_de_regime(RACINE / "data", reglages["regime"])
    except KeyError:
        raise ValueError(f"aucun régime « {reglages['regime']} »") from None
    de = int(reglages.get("de", 0))
    a = int(reglages.get("a", reglages.get("de", 9999)))
    filtres = {c: v for c, v in reglages.items() if c not in speciaux}
    champ = reglages["champ"]
    valeurs = [float(l[champ]) for l in regime.get(famille(champ)) or []
               if de <= l["du"].year <= a and l.get(champ) is not None
               and all(str(l.get(c)) == v for c, v in filtres.items())]
    if not valeurs:
        raise ValueError(f"aucune ligne de {reglages['regime']} ne répond")
    stat = reglages.get("stat")
    if stat == "min":
        valeur = min(valeurs)
    elif stat == "max":
        valeur = max(valeurs)
    elif len(set(valeurs)) == 1:
        valeur = valeurs[0]
    else:
        raise ValueError(f"{len(set(valeurs))} valeurs différentes ; préciser stat=min ou max")
    return valeur * 100 if champ.startswith(("part", "taux")) else valeur


@lru_cache(maxsize=None)
def _sous_projection(projection: str, generation: int, debut: int, depart: int):
    """La carrière de référence, sous un scénario de projection du COR : le
    résultat de sa simulation, et la première année qu'elle cotise, celle de
    son départ sans aucune."""
    pont = _pont()
    parametres = replace(_parametres(), scenario_projection=projection)
    options = {"annee_naissance": generation, "sexe": CARRIERE["sexe"],
               "affiliation": CARRIERE["affiliation"], "age_debut": debut,
               "age_liquidation": depart}
    resultat = _simulation(parametres, tuple(options.items()))["resultat"]
    carriere = pont.carriere_des_donnees(_regle(
        "simulateur.carriere_simple", pont.SIMULATEUR, options, parametres=parametres))
    return resultat, min(carriere.annees_cotisees, default=carriere.annee_liquidation)


def fourchette(**reglages: str) -> float:
    """Le bloc « Ce que l'hypothèse pèse » du site, sur la carrière de référence.

    ``generation``, ``depart`` et au besoin ``debut``. ``quoi`` : ``basse`` et ``haute`` (la
    pension mensuelle du scénario 2 sous les deux variantes de productivité,
    en euros constants), ``amplitude`` (leur écart, en %), ``projetees`` et
    ``annees`` (les années du compte après la dernière observation, et en
    tout), ``part`` (la part projetée du calcul, en %).
    """
    generation, depart = int(reglages["generation"]), int(reglages["depart"])
    debut = int(reglages.get("debut", CARRIERE["debut"]))
    quoi = reglages["quoi"]

    def mensuelle(projection: str) -> float:
        resultat, _ = _sous_projection(projection, generation, debut, depart)
        return resultat["scenarios"]["notionnel_retroactif"][
            "pension_annuelle_euros_constants"] / 12

    if quoi in ("basse", "haute"):
        return mensuelle(f"cor_productivite_{quoi}")
    if quoi == "amplitude":
        return (mensuelle("cor_productivite_haute") / mensuelle("cor_productivite_basse") - 1) * 100
    resultat, premiere = _sous_projection("cor_reference", generation, debut, depart)
    liquidation = resultat["assure"]["annee_liquidation"]
    derniere = _simulateur(_parametres()).macro.derniere_annee_observee
    annees = liquidation - premiere + 1
    projetees = max(0, liquidation - max(premiere - 1, derniere))
    valeurs = {"annees": annees, "projetees": projetees, "part": projetees / annees * 100}
    if quoi not in valeurs:
        raise ValueError(f"« {quoi} » n'est pas mesuré")
    return valeurs[quoi]


def composition_revalorisation(**reglages: str) -> float:
    """Ce que composer année par année les coefficients des arrêtés fait
    perdre, en % et en valeur absolue, face au coefficient lu d'un bloc.

    ``de`` et ``a`` : 1940 et 2025 pour la méthodologie. La caisse arrondit
    ses colonnes au millième ; le moteur, qui compose tous ses modes de la
    même façon, en hérite un écart que la prose chiffre.
    """
    de, a = reglages["de"], reglages["a"]
    compose = cumul_indexation(regle="revalorisation_portee_au_compte", de=de, a=a)
    lu = _simulateur(_parametres()).macro.coefficient_revalorisation_portee_au_compte(
        int(de), int(a))
    return abs(compose / lu - 1) * 100


def millieme_salaire(**_: str) -> float:
    """Un millième du salaire moyen, en euros par mois, l'année du modèle.

    Le pas auquel le site écrit un multiple : c'est lui qui borne ce qu'un
    aller-retour entre euros et multiple peut déplacer.
    """
    return _salaire_moyen_annuel(_parametres().annee_courante) / 12 / 1000


@lru_cache(maxsize=None)
def _depenses():
    from retraite_notionnelle.donnees.depenses import DepensesRetraite

    return DepensesRetraite(_parametres().racine_donnees)


def depense(**reglages: str) -> float:
    """La dépense OBSERVÉE d'une année, en Md€ courants — la DREES, pas le modèle.

    ``quoi=totale`` (défaut), ``repartition`` pour la seule répartition
    obligatoire, ``hors_repartition`` pour le reste — capitalisation,
    dépendance, minimum vieillesse —, ``part_pib`` pour la totale en % du PIB,
    ``part_pib_repartition`` pour la seule répartition, et ``ecart_cor`` pour
    ce qui sépare de celle-ci le compte du COR, en points de PIB.
    ``quoi=cor`` rend la dépense du compte du COR en Md€ de l'année, et
    ``ecart_cor_milliards`` l'écart en Md€.
    """
    from retraite_notionnelle.donnees.depenses import SYSTEMES

    depenses, annee = _depenses(), int(reglages["annee"])
    quoi = reglages.get("quoi", "totale")
    if quoi == "totale":
        return depenses.depense(annee) / 1000
    if quoi == "part_pib":
        return depenses.part_pib(annee) * 100
    if quoi in ("part_pib_repartition", "ecart_cor", "cor", "ecart_cor_milliards"):
        repartition = somme_ordonnee(depenses.depense_systeme(s.code, annee) for s in SYSTEMES
                          if s.repartition) / depenses.pib(annee) * 100
        if quoi == "part_pib_repartition":
            return repartition
        cor = next(float(l["part_pib"]) for l in _csv("comptes_retraite.csv")
                   if l["annee"] == str(annee) and l["poste"] == "depenses")
        if quoi == "cor":
            return _milliards_de_part(cor, annee)
        if quoi == "ecart_cor_milliards":
            return _milliards_de_part(cor - repartition / 100, annee)
        return cor * 100 - repartition
    if quoi in ("repartition", "hors_repartition"):
        voulu = quoi == "repartition"
        return somme_ordonnee(depenses.depense_systeme(s.code, annee) for s in SYSTEMES
                   if s.repartition == voulu) / 1000
    raise ValueError(f"quoi inconnu « {quoi} »")


def rapport_depenses(**reglages: str) -> float:
    """La dépense observée d'une année rapportée à celle d'une autre, en euros courants, en %."""
    depenses = _depenses()
    return depenses.depense(int(reglages["de"])) / depenses.depense(int(reglages["a"])) * 100


def prelevement_pension(**_: str) -> float:
    """CSG au taux plein, CRDS et CASA sur une pension, en % : ce que le site retient."""
    import yaml

    chemin = RACINE / "data" / "reference" / "legislation" / "prelevements_remuneration.yaml"
    pensions = yaml.safe_load(chemin.read_text(encoding="utf-8"))["pensions"]
    return (pensions["csg_taux_plein"] + pensions["crds"] + pensions["casa"]) * 100


def surcout_passe(**reglages: str) -> float:
    """De combien le cumul observé d'un système dépasse celui d'un autre, en %.

    ``scenario`` et ``base`` : « le scénario 4 coûte 132 % de plus que le 2 ».
    """
    cout = _cout_de(reglages)
    return (cout.cumul(_scenario(reglages["scenario"]))
            / cout.cumul(_scenario(reglages["base"])) - 1) * 100


def poids(**reglages: str) -> float:
    """Ce que pèsent un ou plusieurs cas types dans les masses, en %.

    ``cas=cadre|artisan`` additionne ; la dernière année observée, celle que
    la page Coût affiche. ``ponderation=egale`` rend l'ancienne convention.
    """
    cout = _cout_de(reglages)
    codes = reglages["cas"].split("|")
    inconnus = [c for c in codes if c not in cout.poids]
    if inconnus:
        raise ValueError(f"cas types inconnus : {', '.join(inconnus)}")
    return somme_ordonnee(cout.poids[c] for c in codes) * 100


def grille(**reglages: str) -> float:
    """La taille des grilles : ``quoi=cas_types``, ``generations`` (celles de la
    page Coût) ou ``generations_cas_types`` (celles de la page Cas types)."""
    from retraite_notionnelle import cout as C
    from retraite_notionnelle.castypes import CAS_TYPES

    quoi = reglages["quoi"]
    if quoi == "cas_types":
        return len(CAS_TYPES)
    if quoi == "generations_cas_types":
        from retraite_notionnelle.castypes import GENERATIONS

        return len(GENERATIONS)
    if quoi == "generations":
        return len(C.generations())
    raise ValueError(f"quoi inconnu « {quoi} »")


def garantie(**reglages: str) -> float:
    """La garantie vieillesse d'une année de la trajectoire : ``quoi=facteur``.

    Le facteur par lequel la distribution des pensions est déplacée ; ou
    ``beneficiaires`` et ``ayants_droit``, en millions.
    """
    ligne = _avenir(reglages)
    if ligne.garantie is None:
        raise ValueError(f"pas de garantie en {reglages['annee']}")
    quoi = reglages["quoi"]
    if quoi == "facteur":
        return ligne.garantie.facteur
    if quoi in ("beneficiaires", "ayants_droit"):
        return getattr(ligne.garantie, quoi) / 1e6
    raise ValueError(f"quoi inconnu « {quoi} »")


def _avantages():
    """Ce que les avantages non contributifs coûtent — celui de la page Avantages.

    Dix-sept secondes : un calcul lourd, comme le coût agrégé."""
    return _lourd("_calculer_avantages")


def _calculer_avantages():
    from retraite_notionnelle import memoire

    return memoire.avantages(_parametres())


def avantages(**reglages: str) -> float:
    """Le coût des avantages non contributifs d'une année, en Md€ courants.

    ``quoi=total`` (défaut), ``lues`` pour les lignes qu'un producteur publie,
    ``calculees`` pour les autres, ``part_lue`` pour la part des premières
    dans le total, en %, ``part_depense`` pour le total en % de la dépense
    observée ; ``quoi=ligne&cle=…`` une ligne, ``quoi=anticipees`` les
    pensions servies avant l'âge légal, ``&motif=…`` pour l'un des trois. ``annee`` : la dernière année de la série si on l'omet.
    """
    from retraite_notionnelle.avantages import LIGNES_LUES

    cout = _avantages()
    if "annee" in reglages:
        ligne = next((l for l in cout.annees if l.annee == int(reglages["annee"])), None)
        if ligne is None:
            raise ValueError(f"l'année {reglages['annee']} n'est pas dans la série")
    else:
        ligne = cout.derniere
    lues = somme_ordonnee(v for k, v in ligne.lignes.items() if k in LIGNES_LUES)
    quoi = reglages.get("quoi", "total")
    if quoi == "ligne":
        if reglages["cle"] not in ligne.lignes:
            raise ValueError(f"« {reglages['cle']} » n'est pas une ligne chiffrée")
        return ligne.lignes[reglages["cle"]] / 1000
    if quoi == "anticipees":
        motif = reglages.get("motif")
        return (ligne.anticipees[motif] if motif else ligne.anticipee) / 1000
    valeurs = {"total": ligne.gratuit / 1000, "lues": lues / 1000,
               "calculees": (ligne.gratuit - lues) / 1000,
               "part_lue": lues / ligne.gratuit * 100,
               "part_depense": ligne.gratuit / ligne.observee * 100}
    if quoi not in valeurs:
        raise ValueError(f"quoi inconnu « {quoi} »")
    return valeurs[quoi]


def _solde_annee(reglages: dict[str, str]):
    solde = _solde_de(reglages)
    annee = int(reglages["annee"]) if "annee" in reglages else solde.derniere_annee
    ligne = solde.annee(annee)
    if ligne is None:
        raise ValueError(f"l'année {annee} n'est pas dans le bilan")
    return ligne


def _milliards_de_part(part: float, annee: int) -> float:
    """Une part du PIB de ``annee`` (en fraction), en milliards d'euros.

    La règle du site, ``pibDeConversion`` dans ``moteur/js/pages.js`` : le PIB de
    l'année quand l'INSEE le publie, celui de la dernière année publiée pour
    une année projetée — la même part de l'économie d'aujourd'hui. C'est ce qui
    fait qu'un milliard de la prose est celui que la page Coût affiche au même
    endroit, et qu'aucun n'emporte d'hypothèse de croissance.
    """
    pib = _depenses().pib
    return part * pib(min(annee, pib.derniere_annee)) / 1000


def solde(**reglages: str) -> float:
    """Solde d'un système une année, en % du PIB ; ``en=milliards`` en Md€.

    Les milliards suivent ``_milliards_de_part`` : ceux de l'année jusqu'à la
    dernière publiée, la même part du PIB de celle-ci au-delà.
    """
    ligne = _solde_annee(reglages)
    scenario = _scenario(reglages["scenario"])
    if reglages.get("en") == "milliards":
        return _milliards_de_part(ligne.solde(scenario), ligne.annee)
    return ligne.solde(scenario) * 100


def _borne_haute(reglages: dict[str, str]) -> bool:
    """``borne=haute`` : la seconde lecture de la fourchette, si l'écart de la masse
    du modèle à la dépense du COR tenait tout entier au système actuel."""
    borne = reglages.get("borne", "")
    if borne not in ("", "haute"):
        raise ValueError(f"borne attend « haute », reçu « {borne} »")
    return borne == "haute"


def _solde_de(reglages: dict[str, str]):
    cout = _cout_de(reglages)
    return cout.solde_derive if _borne_haute(reglages) else cout.solde


def solde_moyen(**reglages: str) -> float:
    """Solde moyen d'un système sur les années projetées, en % du PIB.

    La fenêtre de la page Coût : de la première année projetée à l'horizon.
    ``en=milliards`` : la même moyenne, au PIB de la dernière année publiée.
    ``borne=haute`` : la seconde lecture de la fourchette.
    """
    solde = _solde_de(reglages)
    moyen = solde.solde_moyen(_scenario(reglages["scenario"]),
                              solde.premiere_annee_projetee, solde.derniere_annee)
    if reglages.get("en") == "milliards":
        return _milliards_de_part(moyen, solde.derniere_annee)
    return moyen * 100


def coefficient(**reglages: str) -> float:
    """Coefficient d'équilibre d'un système une année — l'horizon si on l'omet.

    ``quoi=minimum`` rend le plus bas des années projetées, ``quoi=annee_minimum``
    l'année où il est atteint, ``quoi=annee`` celle où il se lit — « en 2070 »,
    que la prose écrit avec lui —, ``quoi=economie`` ce qu'on lirait à tort comme
    une économie, ``1 − 1/c``, en %. ``en=manque`` dit le coefficient, ou son
    plus bas, par ce qu'il laisse sans recette, ``1 − c``, en % : pour le
    système actuel, la part de sa dépense que ses recettes ne couvrent pas,
    que les pages Coût et Pourquoi changer écrivent ; pour la proposition, de
    combien il abaisserait les cases de la page Cas types (action 163).
    """
    scenario = _scenario(reglages["scenario"])
    quoi = reglages.get("quoi", "valeur")
    en = reglages.get("en", "")
    if en not in ("", "manque") or (en and quoi not in ("valeur", "minimum")):
        raise ValueError(f"en=manque ne dit que le coefficient ou son plus bas, "
                         f"reçu quoi={quoi}, en={en}")
    if quoi in ("minimum", "annee_minimum"):
        lignes = _cout_de(reglages).solde.projetees()
        plus_bas = min(lignes, key=lambda l: l.coefficient(scenario))
        if quoi == "annee_minimum":
            return plus_bas.annee
        valeur = plus_bas.coefficient(scenario)
    else:
        ligne = _solde_annee(reglages)
        if quoi == "annee":
            return ligne.annee
        valeur = ligne.coefficient(scenario)
        if quoi == "economie":
            return (1 - 1 / valeur) * 100
    return (1 - valeur) * 100 if en == "manque" else valeur


def annees_equilibrees(**reglages: str) -> float:
    """Combien d'années projetées un système finit à l'équilibre ou en excédent."""
    scenario = _scenario(reglages["scenario"])
    return somme_ordonnee(1 for l in _cout_de(reglages).solde.projetees() if l.solde(scenario) >= 0)


def tva_requise(**reglages: str) -> float:
    """Le taux unique de TVA qui couvrirait juste chaque année, en %, non arrondi.

    L'indicateur de ``cout.taux_tva_requis`` : la règle qui a fixé le taux
    jusqu'au 24 septembre 2026, avant qu'il ne soit figé à 20 %, puis que la
    TVA ne soit retirée de la proposition. Il vaut zéro sous les réglages par
    défaut, qui ne réforment pas la TVA, et la prose ne le cite plus ; il
    reste pour la variante. Les réglages sont ceux du coût : ``emploi_reportes=1``
    le donne quand tous les reportés travaillent, ``age_legal=aucun`` sans âge
    légal ; ``quoi=annee`` rend l'année la plus exigeante.
    """
    from retraite_notionnelle.cout import taux_tva_requis
    from retraite_notionnelle.donnees.tva import AssietteTva

    parametres = _parametres()
    requis, annee = taux_tva_requis(_cout_de(reglages).solde, parametres,
                                    AssietteTva(parametres.racine_donnees))
    return annee if reglages.get("quoi") == "annee" else requis * 100


def dette(**reglages: str) -> float:
    """Le stock que les soldes accumulent, en % du PIB, une année — l'horizon si on l'omet.

    ``en=milliards`` : le même stock en Md€, à la règle de ``_milliards_de_part``.
    ``borne=haute`` : la seconde lecture de la fourchette.
    """
    cout = _cout_de(reglages)
    dette = cout.dette_derive if _borne_haute(reglages) else cout.dette
    annee = int(reglages.get("annee", dette.derniere_annee))
    stock = dette.stock(_scenario(reglages["scenario"]), annee)
    if reglages.get("en") == "milliards":
        return _milliards_de_part(stock, annee)
    return stock * 100


def recette(**reglages: str) -> float:
    """Ce qui entre dans le compte du système actuel une année, en % du PIB.

    ``quoi=retrait`` : ce que les scénarios notionnels ne peuvent pas compter
    — les versements de la CNAF et du FSV ; ``quoi=versement`` : ce que les
    payeurs versent, qu'un scénario notionnel le garde ou non — l'Unédic
    comprise. ``payeurs=famille|chomage`` n'en garde que ceux-là, et
    ``sur=ressources`` le rapporte aux ressources de l'année plutôt qu'au PIB.
    ``quoi=impots`` : les impôts et taxes affectés ; ``quoi=taux_prelevement``
    : ce que le système prélève sur l'assiette des revenus d'activité, en % ;
    ``quoi=tva`` : la TVA à taux unique que le scénario 6 reçoit, garantie
    comprise ; ``quoi=majorations_stock`` : ce que la branche famille
    rembourse encore aux scénarios 3 et 5 après leur bascule, les majorations
    des pensions liquidées avant elle. ``en=milliards`` dit le retrait, le
    versement, la TVA, ce remboursement ou les impôts en Md€, à la règle de
    ``_milliards_de_part``.
    """
    from retraite_notionnelle.donnees.equilibre import ORGANISMES

    ligne = _solde_annee(reglages)
    quoi = reglages["quoi"]
    en_milliards = reglages.get("en") == "milliards"
    if quoi in ("retrait", "versement"):
        retires = {o.code for o in ORGANISMES if o.droit_supprime}
        retrait = ligne.retrait if quoi == "retrait" else somme_ordonnee(ligne.versements.values())
        if "payeurs" in reglages:
            payeurs = reglages["payeurs"].split("|")
            inconnus = [p for p in payeurs if p not in ligne.versements]
            if inconnus:
                raise ValueError(f"payeurs inconnus : {', '.join(inconnus)} ; "
                                 f"il y a {', '.join(ligne.versements)}")
            if quoi == "retrait":
                ignores = [p for p in payeurs if p not in retires]
                if ignores:
                    raise ValueError(f"rien n'est retiré de {', '.join(ignores)} : "
                                     "écrire quoi=versement")
            retrait = somme_ordonnee(ligne.versements[p] for p in payeurs)
        if reglages.get("sur") == "ressources":
            return retrait / ligne.ressources * 100
        if en_milliards:
            return _milliards_de_part(retrait, ligne.annee)
        return retrait * 100
    if quoi == "impots":
        if en_milliards:
            return _milliards_de_part(ligne.ressources * ligne.part_impots, ligne.annee)
        return ligne.ressources * ligne.part_impots * 100
    if quoi == "impots_milliards":
        # Au PIB PROJETÉ de la trajectoire jusqu'au 23 septembre 2026, quand la
        # page Coût, elle, disait la même part au PIB de la dernière année
        # publiée : 66 milliards ici, 64 là-bas. La règle du site l'emporte.
        return _milliards_de_part(ligne.ressources * ligne.part_impots, ligne.annee)
    if quoi == "taux_prelevement":
        return ligne.taux_prelevement * 100
    if quoi == "tva":
        # La TVA à taux unique que la proposition affecte à sa retraite, toute
        # entière : la part qui paie la garantie et celle qui entre au régime.
        tva = (ligne.tva_garantie("notionnel_liberal")
               + ligne.tva_de("notionnel_liberal"))
        if en_milliards:
            return _milliards_de_part(tva, ligne.annee)
        return tva * 100
    if quoi == "majorations_stock":
        if en_milliards:
            return _milliards_de_part(ligne.majorations_stock, ligne.annee)
        return ligne.majorations_stock * 100
    raise ValueError(f"quoi inconnu « {quoi} »")


def _csv(nom: str) -> list[dict]:
    import csv

    chemin = RACINE / "data" / "reference" / "macro" / nom
    with chemin.open(encoding="utf-8") as fichier:
        return list(csv.DictReader(l for l in fichier if not l.startswith("#")))


def somme_postes(**reglages: str) -> float:
    """La somme de postes d'une série macro une année : ``serie=…&postes=a|b``.

    ``structure_ressources_retraite.csv`` rend une part des ressources, en % ;
    ``transferts_retraite.csv``, ``assiette_activite.csv`` et
    ``impots_retraite_remuneration.csv`` un montant, en Md€.
    """
    serie, annee = reglages["serie"], reglages["annee"]
    postes = set(reglages["postes"].split("|"))
    lignes = [l for l in _csv(serie) if l["annee"] == annee and l["poste"] in postes]
    trouves = {l["poste"] for l in lignes}
    if trouves != postes:
        raise ValueError(f"{serie} n'a pas {', '.join(sorted(postes - trouves))} en {annee}")
    if "part" in lignes[0]:
        return somme_ordonnee(float(l["part"]) for l in lignes) * 100
    return somme_ordonnee(float(l["montant_meur"]) for l in lignes) / 1000


def restitution(**reglages: str) -> float:
    """Le partage de ce que la proposition n'encaisse plus, une année.

    ``quoi=part_du_poste`` : la part des impôts affectés qui est assise sur une
    rémunération, en % ; ``quoi=points_csg`` : les points de CSG d'activité
    rendus.
    """
    annee = int(reglages["annee"])
    quoi = reglages["quoi"]
    if quoi == "part_du_poste":
        return _regle("restitution.part_du_poste", _pont().SIMULATEUR, annee) * 100
    if quoi == "points_csg":
        return _regle("restitution.annuelle.points_csg", _pont().SIMULATEUR, annee) * 100
    raise ValueError(f"quoi inconnu « {quoi} »")


def _fiche_de_reference(reglages: dict[str, str]) -> dict:
    """La fiche de paie de l'année de référence d'une carrière simulée : le
    gain net, la fiche sous le droit en vigueur et sous la proposition,
    l'indemnité compensatrice de la CSG."""
    remuneration = _simulation_de(reglages)["remuneration"]
    if remuneration is None:
        raise ValueError("cette carrière ne porte pas de fiche de paie : elle ne cotise plus "
                         "après la bascule, ou son statut n'en a pas")
    return remuneration


def gain_net(**reglages: str) -> float:
    """Ce que la proposition ajoute au revenu net d'un actif, en %, sur une carrière.

    L'année de référence de la fiche de paie — la première année pleine sous
    le nouveau système. Mêmes réglages que ``ecart`` ; ``en=mensuel`` rend le
    gain en euros par mois plutôt qu'en pour-cent du net.
    """
    reference = _fiche_de_reference(reglages)
    if reglages.get("en") == "mensuel":
        return reference["gain_net"] / 12
    return reference["gain_net"] / reference["droit_en_vigueur"]["net"] * 100


def fiche(**reglages: str) -> float:
    """Les cotisations retraite de la fiche de paie, en points du brut.

    L'année de référence ; ``quoi=salarie``, ``employeur`` ou ``total``,
    ``systeme=actuel`` (défaut), ``proposition``, au taux unique, ou
    ``avant_l_entree``, ce qu'elle prélève tant qu'une caisse de l'assuré reste à
    part. Mêmes réglages que ``ecart``.
    """
    fiches = {"actuel": "droit_en_vigueur", "proposition": "proposition",
              "avant_l_entree": "avant_l_entree"}
    fiche = _fiche_de_reference(reglages)[fiches[reglages.get("systeme", "actuel")]]
    quoi = reglages["quoi"]
    montants = {"salarie": fiche["retraite_salarie"], "employeur": fiche["retraite_employeur"],
                "total": fiche["retraite_salarie"] + fiche["retraite_employeur"]}
    if quoi not in montants:
        raise ValueError(f"quoi inconnu « {quoi} »")
    return montants[quoi] / fiche["brut"] * 100


def indemnite_csg(**reglages: str) -> float:
    """L'indemnité compensatrice de la hausse de la CSG que la fiche de paie
    ajoute au brut d'un agent public, en euros par mois, l'année de
    référence. Mêmes réglages que ``ecart``."""
    return _fiche_de_reference(reglages)["indemnite_csg_mensuelle"]


def avance(**reglages: str) -> float:
    """Les années d'anticipation d'un départ sur l'âge de référence, sur une carrière."""
    return _simulation_de(reglages)["resultat"]["age_reference"]["ecart_annees"]


def profils_oracle(**_: str) -> float:
    """Le nombre de profils rejoués par OpenFisca-France-Pension, toutes familles."""
    import json

    return somme_ordonnee(len(json.loads(chemin.read_text(encoding="utf-8"))["profils"])
               for chemin in (RACINE / "tests" / "temoins").glob("openfisca_*.json"))


def ecart_openfisca(**reglages: str) -> float:
    """L'écart du salaire annuel moyen au régime général d'OpenFisca, en %.

    Les dix profils de ``tests/temoins/openfisca_regime_general.json``, rejoués
    comme ``tests/test_oracle.py`` les rejoue ; ``stat=max`` (défaut) ou
    ``min`` de l'écart relatif, OpenFisca au-dessus.
    """
    import json

    from retraite_notionnelle import chronologie as chrono
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Carriere

    pont = _pont()
    temoin = json.loads((RACINE / "tests" / "temoins" / "openfisca_regime_general.json")
                        .read_text(encoding="utf-8"))
    ecarts = []
    for entree in temoin["profils"].values():
        profil = entree["profil"]
        age = float(profil["liquidation"] - profil["naissance"])
        carriere = Carriere(
            annee_naissance=profil["naissance"], sexe="H",
            # La chronologie que la carrière nue ne bâtit pas : son résumé,
            # complété par les présomptions du vocabulaire.
            chronologie=chrono.completer(chrono.du_resume(profil["naissance"], "H", 1, age)),
            lignes=[AnneeCarriere(annee=annee, revenu=profil["salaire"],
                                  affiliation="salarie_prive_non_cadre",
                                  trimestres_valides=4)
                    for annee in range(profil["debut"], profil["liquidation"])],
            age_liquidation=age, identifiant=profil["code"])
        nous = _regle("liquider.salaire_de_reference", pont.MOTEUR,
                      "regime_general", carriere,
                      pont.Periode("regime_general", profil["liquidation"]),
                      profil["liquidation"], True, profil["naissance"], True)
        ecarts.append(entree["openfisca"]["salaire_de_reference"] / nous - 1)
    return (min(ecarts) if reglages.get("stat") == "min" else max(ecarts)) * 100


def garantie_complement(**reglages: str) -> float:
    """Ce que la garantie vieillesse sert, par mois, à qui a ``pension=…`` euros
    et vit en couple : le plancher de base, sous le barème du moteur."""
    return _garantie_mensuelle(float(reglages["pension"]), "couple")["complement"] / 12


@lru_cache(maxsize=None)
def _garantie_mensuelle(pension: float, situation: str):
    """La garantie que le moteur sert à une pension mensuelle, dans une
    situation : son plancher et son complément, par an.

    Sur une liquidation de l'année des euros de la garantie, à soixante-six
    ans : ni prix à déflater, ni ouverture à attendre — la carrière de
    ``test_la_garantie_reproduit_le_tableau_de_la_proposition``.
    """
    from retraite_notionnelle.config import SituationFoyer

    pont = _pont()
    parametres = replace(_parametres(), situation_foyer=SituationFoyer(situation))
    carriere = pont.CarriereSimple({
        "annee_naissance": parametres.annee_euros_garantie_vieillesse - 66, "sexe": "H",
        "affiliation": "salarie_prive_non_cadre", "age_debut": 20, "age_liquidation": 66})
    return _regle("notionnel.garantie_vieillesse", pont.SIMULATEUR, carriere, pension * 12.0,
                  parametres=parametres)


def garantie_foyer(**reglages: str) -> float:
    """Ce que la garantie sert à un foyer, par mois, en euros : ``pension=300&conjoint=1500``.

    Sans ``conjoint``, une personne seule ; avec, un couple, où chacun est
    comparé à son propre plancher — la règle du moteur, ``_garantie_vieillesse``.
    ``base=foyer`` compare plutôt les ressources du couple à la somme des deux
    planchers : la même garantie si elle regardait le ménage comme l'ASPA,
    c'est-à-dire ce que l'individualisation change à montants égaux.
    ``quoi=plancher`` rend le plancher du foyer, ``personnes=1`` ou ``2``
    tenant lieu de pensions. Pas de liste « a|b » : ces ancres vivent dans
    des tableaux, où le trait vertical couperait la cellule.
    """
    if "pension" in reglages:
        pensions = [float(reglages["pension"])]
        if "conjoint" in reglages:
            pensions.append(float(reglages["conjoint"]))
    else:
        pensions = [0.0] * int(reglages["personnes"])
    if len(pensions) not in (1, 2):
        raise ValueError("un foyer compte une ou deux personnes")
    situation = "seul" if len(pensions) == 1 else "couple"
    garanties = [_garantie_mensuelle(p, situation) for p in pensions]
    plancher = somme_ordonnee(g["plancher_annuel"] for g in garanties) / 12
    if reglages.get("quoi") == "plancher":
        return plancher
    if reglages.get("base") == "foyer":
        return max(0.0, plancher - somme_ordonnee(pensions))
    return somme_ordonnee(g["complement"] for g in garanties) / 12


def frais_reserve(**reglages: str) -> float:
    """Ce qu'un frais annuel sur la réserve de la rente lui retire, en % de rente.

    ``age`` et ``annee`` de la liquidation ; ``frais``, en fraction, vaut par
    défaut celui des paramètres, le marché de 2025. Sur la courbe de survie
    du modèle, population générale : ``_facteur_encours_rente``.
    """
    parametres = _parametres()
    frais = float(reglages.get("frais", parametres.frais_encours_rente_capitalisation))
    facteur = _regle("capitalisation.facteur_encours_rente", _pont().SIMULATEUR,
                     frais, float(reglages["age"]), int(reglages["annee"]))
    return (1 - facteur) * 100


def _echelle_glissante(horizon: int) -> tuple[tuple[int, float], ...]:
    """L'échelle 2/10/30 que le pilier pratiquait jusqu'en septembre 2026.

    Reconstituée comme les deux tests de ``test_capitalisation.py`` la
    reconstituent, pour ne pas avoir à la garder dans le moteur.
    """
    if horizon <= 0:
        return ()
    borner = lambda v: min(1.0, max(0.0, v))  # noqa: E731
    longue = 0.75 * borner((horizon - 10) / 20)
    courte = 0.75 * borner((10 - horizon) / 8)
    cumul: dict[int, float] = {}
    for maturite, part in zip((2, 10, 30), (courte, 1.0 - courte - longue, longue)):
        if part > 0:
            effective = min(maturite, horizon)
            cumul[effective] = cumul.get(effective, 0.0) + part
    return tuple(sorted(cumul.items()))


def _roulement(horizon: int) -> tuple[tuple[int, float], ...]:
    """Un placement à un an, renouvelé jusqu'au départ."""
    return ((1, 1.0),) if horizon > 0 else ()


@lru_cache(maxsize=None)
def _pilier_alloue(regle: str, prime: float):
    """Le pilier de la carrière témoin, sous une règle d'allocation et une prime.

    La carrière de ``tests/js/capitalisation.test.js`` (la prime de terme) : une
    assiette de 30 000 € par an à partir de 2030, née en 1996, partie à
    64 ans en 2060. Le moteur ne porte qu'une règle, l'adossement ; une autre
    se décrit en données, par horizon, au pilier que le portage bâtit
    (``"capitalisation.construire"`` du pont) : son capital, sa rente
    mensuelle, ses années de versement.
    """
    regles = {"adosse": None, "echelle": _echelle_glissante, "roule": _roulement}
    if regle not in regles:
        raise ValueError(f"règle inconnue « {regle} » ; il y a {', '.join(regles)}")
    liquidation = 2060
    assiettes = {annee: 30_000.0 for annee in range(2030, 2066)}
    autre = regles[regle]
    repartitions = None if autre is None else {
        horizon: [list(ligne) for ligne in autre(horizon)]
        for horizon in range(1, liquidation - min(assiettes) + 1)}
    return _regle("capitalisation.construire", _pont().SIMULATEUR, assiettes, 1996, 64.0,
                  liquidation, repartitions,
                  parametres=replace(_parametres(), prime_terme_trente_ans=prime))


def allocation(**reglages: str) -> float:
    """Ce que l'adossement rapporte face à une autre allocation, sous une prime de terme.

    ``contre=echelle`` (l'échelle glissante d'avant septembre 2026) ou
    ``contre=roule`` (un roulement à un an) ; ``prime``, en fraction, vaut par
    défaut le milieu de la fourchette. ``quoi=capital`` : l'écart de capital,
    en % ; ``quoi=rente`` : l'écart de rente mensuelle, en euros ;
    ``quoi=annees`` : les années de versement de la carrière témoin.
    """
    from retraite_notionnelle.config import PRIME_TERME_MILIEU

    prime = float(reglages.get("prime", PRIME_TERME_MILIEU))
    adosse = _pilier_alloue("adosse", prime)
    quoi = reglages.get("quoi", "capital")
    if quoi == "annees":
        return adosse["annees_cotisees"]
    autre = _pilier_alloue(reglages["contre"], prime)
    if quoi == "capital":
        return (adosse["capital"] / autre["capital"] - 1) * 100
    if quoi == "rente":
        return adosse["rente_mensuelle"] - autre["rente_mensuelle"]
    raise ValueError(f"quoi inconnu « {quoi} »")



def engagement(**reglages: str) -> float:
    """L'engagement acquis de la table figée, en % du PIB de son année.

    Celui d'un système (``scenario``, le 1 si on l'omet) ; ``quoi=retraites``
    ou ``quoi=actifs``, l'une des deux moitiés de celui du système actuel ;
    ``quoi=hors_projection``, ce que la table de mortalité y porte après la
    pyramide de l'INSEE ; ``quoi=publie``, le chiffre d'Eurostat ; et
    ``quoi=ecart``, en points, l'écart de taux qui ramène le premier au
    dernier. C'est ce que la page Coût écrit, lu dans la même table.
    """
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.bilan import charger_bilan

    acquis = charger_bilan(RACINE_DONNEES).engagements
    if acquis is None:
        raise ValueError("la table figée ne porte pas l'engagement acquis")
    quoi = reglages.get("quoi", "total")
    if quoi == "total":
        return acquis.part_pib(_scenario(reglages.get("scenario", "1"))) * 100
    if quoi == "ecart":
        ecart = acquis.ecart_pour(acquis.publie)
        if ecart is None:
            raise ValueError("la sensibilité ne couvre pas le chiffre publié")
        return ecart * 100
    if quoi in ("retraites", "actifs", "hors_projection", "publie"):
        return getattr(acquis, quoi) * 100
    raise ValueError(f"« {quoi} » : attendu total, retraites, actifs, "
                     "hors_projection, publie ou ecart")


MESURES = {
    "solde": solde,
    "solde_moyen": solde_moyen,
    "coefficient": coefficient,
    "annees_equilibrees": annees_equilibrees,
    "tva_requise": tva_requise,
    "dette": dette,
    "recette": recette,
    "somme_postes": somme_postes,
    "restitution": restitution,
    "gain_net": gain_net,
    "fiche": fiche,
    "indemnite_csg": indemnite_csg,
    "garantie_complement": garantie_complement,
    "garantie_foyer": garantie_foyer,
    "frais_reserve": frais_reserve,
    "allocation": allocation,
    "avance": avance,
    "profils_oracle": profils_oracle,
    "ecart_openfisca": ecart_openfisca,
    "avantages": avantages,
    "depense": depense,
    "surcout_passe": surcout_passe,
    "rapport_depenses": rapport_depenses,
    "prelevement_pension": prelevement_pension,
    "poids": poids,
    "grille": grille,
    "garantie": garantie,
    "fusion": fusion,
    "constante": constante,
    "parametre": parametre,
    "ecart": ecart,
    "pension": pension,
    "aujourd_hui": aujourd_hui,
    "part_employeur": part_employeur,
    "retraite_seule": retraite_seule,
    "part_salariale_versee": part_salariale_versee,
    "cumul_indexation": cumul_indexation,
    "conserve": conserve,
    "fois_prix": fois_prix,
    "simulateur": simulateur,
    "repere": repere,
    "cumul_passe": cumul_passe,
    "ecart_passe": ecart_passe,
    "cout_annee": cout_annee,
    "part_pib": part_pib,
    "cumul_avenir": cumul_avenir,
    "ecart_avenir": ecart_avenir,
    "economie_pib": economie_pib,
    "taux_indexation": taux_indexation,
    "anticipation": anticipation,
    "millieme_salaire": millieme_salaire,
    "poids_trimestre": poids_trimestre,
    "dependance": dependance,
    "reconstitution": reconstitution,
    "decomposition": decomposition,
    "trajectoire_propre": trajectoire_propre,
    "derive_cor": derive_cor,
    "emploi_projete": emploi_projete,
    "salaire_moyen": salaire_moyen,
    "smic_annuel": smic_annuel,
    "composition_revalorisation": composition_revalorisation,
    "age_reference": age_reference,
    "droits_acquis": droits_acquis,
    "droits_acquis_variation": droits_acquis_variation,
    "approximation_revalorisation": approximation_revalorisation,
    "ecart_colonnes": ecart_colonnes,
    "derive_revalorisation": derive_revalorisation,
    "taux_statut": taux_statut,
    "mortalite_population": mortalite_population,
    "table_mortalite": table_mortalite,
    "part_pensions_sous": part_pensions_sous,
    "fiche_regime": fiche_regime,
    "fourchette": fourchette,
    "engagement": engagement,
}


# --------------------------------------------------------------------------
# Les calculs lourds : gardés d'une exécution à l'autre, faits d'avance ensemble.
# --------------------------------------------------------------------------
#
# Sept variantes du coût agrégé et le coût des avantages, vingt secondes chacun :
# c'étaient les cinq sixièmes du contrôle de la prose, trois minutes, refaites à
# chaque passage même quand rien n'avait bougé (feuille de route, action 135).
# Deux mécanismes, dont aucun ne change un chiffre :
#
# - la MÉMOIRE commune des calculs lourds (``retraite_notionnelle.memoire``),
#   que les tests et le chiffrage partagent : un calcul se garde sur le disque
#   sous l'empreinte des sources, et tout se refait quand l'une d'elles bouge ;
# - un PRÉCALCUL, le temps d'un contrôle (``campagne``) : les mesures se lancent
#   une première fois pour dire les calculs lourds qu'elles attendent et que la
#   mémoire n'a pas, qui se font ensemble, un processus par cœur, pendant que
#   les mesures légères se calculent ici.

#: Le nombre de processus du précalcul, un par cœur si elle n'est pas posée ;
#: à 1, tout se calcule ici, à la demande, comme avant le précalcul.
PROCESSUS = "MESURES_PROCESSUS"

#: Les calculs lourds de ce processus, par leur clé.
_FAITS: dict[str, object] = {}
#: Pendant un précalcul : ce qui reçoit un calcul lourd qui manque.
_DECOUVERTE = None
#: Pendant une campagne : la valeur de chaque mesure.
_VALEURS: dict[str, float] | None = None


class _ACalculer(BaseException):
    """Un calcul lourd manque, et le précalcul s'en charge : la mesure attendra.

    ``BaseException`` et non ``Exception`` : une mesure qui rattrape ses propres
    erreurs ne doit pas la prendre pour une réponse.
    """

    def __init__(self, cle: str):
        super().__init__(cle)
        self.cle = cle


def _cle(fonction: str, arguments: tuple) -> str:
    nom = fonction.lstrip("_")
    if not arguments:
        return nom
    return f"{nom}-{hashlib.sha256(repr(arguments).encode()).hexdigest()[:12]}"


def _executer(fonction: str, arguments: tuple):
    """Le calcul lui-même, ici ou dans un processus du précalcul."""
    return globals()[fonction](*arguments)


def _lourd(fonction: str, *arguments):
    """``fonction(*arguments)``, un calcul lourd : fait une fois par processus,
    relu de la mémoire commune s'il y est, et confié au précalcul pendant qu'il
    découvre ce que les mesures attendent."""
    from retraite_notionnelle import memoire

    cle = _cle(fonction, arguments)
    if cle in _FAITS:
        return _FAITS[cle]
    try:
        with memoire.lecture_seule():
            objet = _executer(fonction, arguments)
    except memoire.Absent:
        if _DECOUVERTE is not None:
            _DECOUVERTE(cle, fonction, arguments)
            raise _ACalculer(cle) from None
        objet = _executer(fonction, arguments)
    _FAITS[cle] = objet
    return objet


def _processus() -> int:
    """Un par cœur, et aucun là où un précalcul n'en lance pas
    (``memoire.processus_d_avance``) ; :data:`PROCESSUS` en dit un autre nombre."""
    from retraite_notionnelle import memoire

    possibles = memoire.processus_d_avance()
    return int(os.environ[PROCESSUS]) if possibles and os.environ.get(PROCESSUS) else possibles


def _prechauffer(arguments: list[str], executeur: Executor | None = None) -> None:
    """Fait d'avance, et ensemble, les calculs lourds que ces mesures attendent.

    Chaque mesure se lance une première fois : celles qui n'attendent rien de
    lourd rendent leur valeur, les autres disent le calcul qui leur manque, que
    ``executeur`` fait — par défaut un processus par cœur, lancé à neuf
    (``spawn``) — pendant que les suivantes se calculent ici. Une mesure qui
    attendait se relance quand son calcul est là, et une deuxième fois si elle
    en attend un deuxième. Rien n'échoue ici : une mesure en faute, ou un
    calcul qui n'aboutit pas, se refait à la demande, là où le contrôle dit
    son erreur.
    """
    global _DECOUVERTE
    if executeur is None and _processus() <= 1:
        return                   # rien à faire ensemble : tout se calcule à la demande
    soumis: dict[str, Future] = {}
    recus: set[str] = set()
    pool = None

    def decouvrir(cle: str, fonction: str, arguments_: tuple) -> None:
        nonlocal pool
        if cle in soumis:
            return
        if executeur is None and pool is None:
            pool = ProcessPoolExecutor(max_workers=_processus(),
                                       mp_context=multiprocessing.get_context("spawn"))
        soumis[cle] = (executeur or pool).submit(_executer, fonction, arguments_)

    a_lancer = list(dict.fromkeys(arguments))
    try:
        while a_lancer:
            attente: dict[str, str] = {}
            _DECOUVERTE = decouvrir
            try:
                for argument in a_lancer:
                    try:
                        mesurer(argument)
                    except _ACalculer as manque:
                        attente[argument] = manque.cle
                    except Exception:    # noqa: BLE001 — le contrôle la dira
                        pass
            finally:
                _DECOUVERTE = None
            for cle, futur in soumis.items():
                if cle in recus:
                    continue
                recus.add(cle)
                try:
                    _FAITS[cle] = futur.result()
                except Exception:        # noqa: BLE001 — refait, et dit, à la demande
                    pass
            a_lancer = [argument for argument, cle in attente.items() if cle in _FAITS]
    finally:
        if pool is not None:
            pool.shutdown(wait=False, cancel_futures=True)


@contextmanager
def campagne(arguments: list[str], executeur: Executor | None = None):
    """Le temps d'un contrôle de la prose : les calculs lourds que ces mesures
    attendent, faits d'avance et ensemble, et chaque mesure calculée une fois.

    ``verifier_prose.controler`` s'y place ; hors d'une campagne, une mesure se
    calcule à la demande, et seuls ses calculs lourds se gardent. Les
    processus du précalcul se lancent à neuf et relisent le script principal :
    celui qui ouvre une campagne garde son travail sous
    ``if __name__ == "__main__":``, comme tout script qui lance des processus,
    sans quoi chacun le referait en entier.
    """
    global _VALEURS
    if _VALEURS is not None:     # déjà dans une campagne
        yield
        return
    _VALEURS = {}
    try:
        try:
            _prechauffer(arguments, executeur)
        except Exception as souci:   # noqa: BLE001 — sans précalcul, tout se fait à la demande
            print(f"mesures_prose : précalcul abandonné ({souci})", file=sys.stderr)
        yield
    finally:
        _VALEURS = None


def mesurer(argument: str) -> float:
    """``nom?clé=valeur&clé=valeur`` : la mesure, sous ces réglages."""
    if _VALEURS is not None and argument in _VALEURS:
        return _VALEURS[argument]
    nom, _, condition = argument.partition("?")
    if nom not in MESURES:
        raise ValueError(f"mesure inconnue « {nom} » ; il y a {', '.join(sorted(MESURES))}")
    reglages = {}
    for critere in filter(None, condition.split("&")):
        cle, egal, valeur = critere.partition("=")
        if not egal:
            raise ValueError(f"« {critere} » n'est pas un réglage « clé=valeur »")
        reglages[cle] = valeur
    try:
        valeur = float(MESURES[nom](**reglages))
    except KeyError as manque:
        raise ValueError(f"la mesure « {nom} » demande le réglage {manque}") from None
    if _VALEURS is not None:
        _VALEURS[argument] = valeur
    return valeur
