#!/usr/bin/env python3
"""Les indicateurs de cycle de vie de la grille des cas types, sous les six systèmes.

    python scripts/cycle_de_vie.py                    # conventions du dépôt (celles de l'OCDE)
    python scripts/cycle_de_vie.py --cor              # conventions du COR
    python scripts/cycle_de_vie.py --impot            # après impôt, barème projeté sur les prix
    python scripts/cycle_de_vie.py --impot salaire_moyen --cor
    python scripts/cycle_de_vie.py --indicateurs rendement_reel,patrimoine --scenarios actuel
    python scripts/cycle_de_vie.py --json grille.json # tout, case par case
    python scripts/cycle_de_vie.py --ages salaire_moyen --generations 1970,2000
    python scripts/cycle_de_vie.py --ages cadre --productivites cor_reference \
        --scenarios actuel,notionnel_liberal --cor
    python scripts/cycle_de_vie.py --equilibre        # les âges d'équilibre
    python scripts/cycle_de_vie.py --equilibre --generations 1962,1970 --json equilibre.json
    python scripts/cycle_de_vie.py --etages --impot   # la pension par étage, après impôt
    python scripts/cycle_de_vie.py --bilan-vie        # ce qu'une vie gagne et cotise

Ce qu'il imprime : pour chaque indicateur et chaque système, un tableau des
treize cas types sur les sept générations de la grille
(``castypes.cases_de_la_grille``). Les définitions, les deux conventions et
ce qu'elles laissent de côté sont dans ``moteur/js/cycle-de-vie.js``, le seul
exemplaire du cycle de vie depuis l'action 161 ;
la confrontation au COR, à TRAJECTOiRE et à l'OCDE, dans
``tests/test_cycle_de_vie_references.py``.

LE PONT (action 161, étape 5). Les cas types ne s'écrivent qu'en Python
(``castypes.py``, que le coût lit) ; tout se calcule par le portage, comme
le site le calcule d'une saisie : le script écrit chaque case — les options de
sa carrière (``CasType.options``) —, le pilote du portage fixe l'âge où elle
part (``castypes.cases_de_la_grille``, ``castypes.ages_de_la_grille`` ; lot B),
sur le paquet des données du jour, et ``scripts/cycle_de_vie.mjs``, que node
fait tourner, en rend les indicateurs, les âges de départ et les âges
d'équilibre. Sans node, le script s'arrête.

LES DEUX CONVENTIONS. Par défaut, celle de l'OCDE, sur les tables du dépôt :
la survie de génération du sexe du cas type, le patrimoine actualisé à 1,5 %
réel, la pension brute. Sous ``--cor``, celle des cas types du COR : les deux
sexes réunis, le décès à 60 ans plus l'espérance de vie à 60 ans de la
génération, la pension nette des prélèvements de chaque année (IPP).

APRÈS IMPÔT (``--impot``, action 138, étape 5) : la pension et les revenus de
chaque année, nets de leurs prélèvements, perdent aussi l'impôt sur le revenu
d'une personne seule sans enfant (``conventionApresImpot``),
sous les conventions du dépôt ou, avec ``--cor``, sous celles du COR. Le
barème se projette au-delà de la dernière loi de finances lue sur les prix
(``--impot`` ou ``--impot prix``) ou, comme l'OCDE, sur le salaire moyen
(``--impot salaire_moyen``). Avec ``--ages``, une colonne de plus : le taux de
remplacement après impôt au départ, le taux net de l'OCDE.

À CHAQUE ÂGE DE DÉPART (``--ages``, action 138, étape 9) : pour chaque cas type
nommé, chaque génération et chaque hypothèse de productivité du COR, un
tableau des âges de départ, de l'âge d'ouverture à l'âge d'annulation de la
décote, de trimestre en trimestre (``balayageDUneCarriere``), en net — la
pension nette rapportée au minimum vieillesse, le taux de remplacement net en
euros courants, constants et en salaire moyen, et les indicateurs de cycle de
vie. Le scénario 1 seul, sauf ``--scenarios``.

PAR ÉTAGE (``--etages``, action 138, étape 9) : pour chaque système, la pension
du départ de chaque case, étage par étage — la base, la complémentaire,
l'intégré ; le compte notionnel, le pilier du scénario 6 —, en part du dernier
revenu, puis ses taux de remplacement brut, net et, avec ``--impot``, après
impôt (``pensionParEtage``) : le tableau 1 de Typfallsmodellen, le modèle des
cas types de Pensionsmyndigheten. Sous ``--json``, tout, case par case.

L'ÂGE D'ÉQUILIBRE (``--equilibre``, action 138, étape 9) : pour chaque
génération, sur la table commune, puis pour chaque cas type de la grille, sur
la mortalité de sa population, l'âge où le diviseur du compte rejoint celui de
la génération de référence à l'âge de référence — exact, et au premier mois,
comme l'ETK compte son âge cible —, et l'âge qui tient la part de la vie
passée en retraite de la référence, sous la convention du COR et sous celle du
dépôt (``ageDEquilibre``, ``ageDePartDeVieConstante``).

LE BILAN D'UNE VIE (``--bilan-vie``, action 138, étape 9) : pour chaque cas type,
aux générations que la page des résultats compare ou à celles de
``--generations``, ce que le système actuel laisse de salaires nets et de
retraite nette, et ce que la carrière cotise, au niveau de vie de l'année de
référence (``bilanDeVie``). Chaque case est la carrière de la génération, à l'âge
où son droit la fait partir, ses interruptions dans sa propre vie.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle import pont  # noqa: E402
from retraite_notionnelle.calendrier import decomposer, formater_age  # noqa: E402
from retraite_notionnelle.castypes import (  # noqa: E402
    CAS_TYPES, GENERATIONS, ages_de_la_grille, cases_de_la_grille)
from retraite_notionnelle.config import Parametres  # noqa: E402
from retraite_notionnelle.donnees.chargement import charger_yaml  # noqa: E402
from retraite_notionnelle.donnees.impot_revenu import INDEXATIONS  # noqa: E402
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees  # noqa: E402

#: Les indicateurs imprimés, leur titre et leur unité : ``%`` pour un taux
#: affiché en pour cent, ``x`` pour un rapport, ``ans`` pour une durée.
INDICATEURS = {
    "rendement_reel": ("Rendement interne réel (flux déflatés des prix)", "%"),
    "rendement_smpt": ("Rendement interne relatif (flux rapportés au salaire moyen)", "%"),
    "taux_recuperation": ("Taux de récupération (pensions sur cotisations, en salaire moyen)", "x"),
    "taux_annuite": ("Taux d'annuité (pensions sur revenus d'activité, en salaire moyen)", "%"),
    "taux_remplacement_cycle": ("Taux de remplacement sur le cycle de vie", "%"),
    "patrimoine": ("Patrimoine retraite (années de dernier revenu)", "x"),
    "valeur_nette": ("Valeur actuelle nette (années de dernier revenu)", "x"),
    "remplacement_au_deces": ("Taux de remplacement au décès, contre le salaire d'alors", "%"),
    "duree_retraite": ("Durée de retraite (années)", "ans"),
    "part_de_vie": ("Part de la vie passée en retraite", "%"),
}

LIBELLES = {
    "actuel": "1. Système actuel",
    "notionnel_retroactif": "2. Notionnel rétroactif, part salariale",
    "notionnel_prospectif": "3. Notionnel dès la bascule, part salariale",
    "notionnel_retroactif_employeur": "4. Notionnel rétroactif, part patronale comprise",
    "notionnel_prospectif_employeur": "5. Notionnel dès la bascule, part patronale comprise",
    "notionnel_liberal": "6. Proposition libérale",
}

#: Les six systèmes, dans l'ordre du portage (``systemesDe``, cycle-de-vie.js).
SCENARIOS = tuple(LIBELLES)

#: Le programme qui calcule ce que le script imprime.
PROGRAMME = RACINE / "scripts" / "cycle_de_vie.mjs"

#: Le pas des âges de départ, un trimestre (``PAS_DES_AGES``, cycle-de-vie.js).
PAS_DES_AGES = 0.25


def portage(demande: dict) -> dict:
    """Ce que le portage rend d'une demande (``scripts/cycle_de_vie.mjs``).
    Sans node, rien : aucun moteur périmé ne prend le relais."""
    if shutil.which("node") is None:
        raise SystemExit("node absent : le cycle de vie se calcule par le portage "
                         "JavaScript (scripts/cycle_de_vie.mjs)")
    execution = subprocess.run(
        ["node", str(PROGRAMME)], input=json.dumps(demande), cwd=RACINE,
        capture_output=True, text=True, encoding="utf-8", check=False)
    if execution.returncode != 0:
        raise RuntimeError(f"{PROGRAMME.name} : {execution.stderr.strip()}")
    return json.loads(execution.stdout)


def _sans_echec(reponse: dict) -> None:
    """Un cas type nommé que le portage refuse arrête le script : seule la
    grille en écarte, comme le droit les écarte."""
    echecs = reponse.pop("echecs")
    if echecs:
        raise RuntimeError("; ".join(f"{cle} : {motif}" for cle, motif in echecs.items()))


def options(simulateur: SimulateurDeDonnees, cas, generation: int, age: float) -> dict:
    """Les options de la carrière du cas type ``cas`` né en ``generation``,
    liquidée à ``age``, celles que le portage reçoit. Sous
    ``Parametres.conventions_cor``, que le script n'allume jamais, la carrière
    d'un cas type se déforme en Python (``primes_projetees``) : rien ne passe."""
    if simulateur.parametres.conventions_cor:
        raise ValueError("les conventions de projection du COR ne passent pas au portage")
    return cas.options(generation, age)


def productivites(racine_donnees) -> tuple[str, ...]:
    """Les scénarios de projection du COR, de la productivité la plus basse à
    la plus haute : 0,4, 0,7 et 1,0 % par an depuis son rapport de juin 2025,
    qui a retiré le 1,3 % que TRAJECTOiRE balaie encore. Les jeux de
    référence d'une autre institution, l'OCDE, n'en sont pas."""
    scenarios = charger_yaml(Path(racine_donnees) / "reference" / "macro"
                             / "hypotheses_projection.yaml").get("scenarios", {})
    return tuple(sorted(scenarios, key=lambda nom: float(scenarios[nom]["productivite_reelle"])))


def _paquet(simulateur: SimulateurDeDonnees) -> bytes:
    """Le paquet sur lequel le portage date les cases : celui des données du
    jour (``pont.paquet_des_donnees``), que le pilote Python lisait."""
    return pont.paquet_des_donnees(simulateur.parametres.racine_donnees)


def _ages(simulateur: SimulateurDeDonnees, cas_types, generations) -> dict[tuple[str, int], float]:
    """L'âge où le pilote du portage fait partir chaque cas type né en chaque
    génération, sous ``(code, génération)`` (``castypes.ages_de_la_grille``)."""
    return ages_de_la_grille(simulateur, tuple(cas_types), tuple(generations),
                             paquet=_paquet(simulateur))


def _cases(simulateur: SimulateurDeDonnees) -> list[dict]:
    """Les cases de la grille, ``"<code>|<génération>"`` et les options de leur
    carrière, que le portage date ; une case que le droit écarte
    (``castypes.cases_de_la_grille``) n'y est pas."""
    datees, _ecartees = cases_de_la_grille(simulateur, paquet=_paquet(simulateur))
    return [{"cle": f"{code}|{generation}", "options": datees[(code, generation)]}
            for code, generation in sorted(datees)]


def _cases_des_generations(simulateur: SimulateurDeDonnees, generations) -> list[dict]:
    """Chaque cas type né en chacune des ``generations``, sous
    ``"<code>|<génération>"`` : les options de sa carrière à l'âge où le pilote du
    portage le fait partir (:func:`_ages`)."""
    ages = _ages(simulateur, CAS_TYPES, generations)
    return [{"cle": f"{cas.code}|{generation}",
             "options": options(simulateur, cas, generation, ages[(cas.code, generation)])}
            for cas in CAS_TYPES for generation in generations]


def calculer(simulateur: SimulateurDeDonnees, cor: bool = False, impot: str | None = None) -> dict:
    """Les indicateurs de chaque case de la grille, système par système, sous
    ``"<code>|<génération>"`` ; après impôt avec ``impot``, l'indexation du
    barème. Une case que le droit écarte (``castypes.cases_de_la_grille``) ou
    que le portage refuse en est absente."""
    return portage({"grille": {"cas": _cases(simulateur), "cor": cor,
                               "impot": impot}})["resultats"]


def etages(simulateur: SimulateurDeDonnees, impot: str | None = None) -> dict:
    """La pension du départ de chaque case de la grille, système par système,
    étage par étage, et ses taux de remplacement (``pensionParEtage``), sous
    ``"<code>|<génération>"`` ; après impôt avec ``impot``. Les cases comme
    pour :func:`calculer`."""
    return portage({"etages": {"cas": _cases(simulateur), "impot": impot}})["resultats"]


def _titre_des_conventions(cor: bool, nettes: bool, impot: str | None) -> str:
    """Ce que les tableaux supposent."""
    if cor:
        titre = "Conventions du COR, nettes" if nettes else "Conventions du COR"
    elif nettes:
        titre = "Conventions du dépôt, nettes : survie de génération, patrimoine à 1,5 % réel"
    else:
        titre = "Conventions du dépôt : survie de génération, patrimoine à 1,5 % réel, brut"
    if impot is None:
        return titre
    indexation = "les prix" if impot == "prix" else "le salaire moyen"
    return (f"{titre} ; après impôt sur le revenu d'une personne seule, barème projeté sur "
            f"{indexation}")


def _cellule(valeur: float | None, unite: str) -> str:
    if valeur is None:
        return f"{'—':>6}"
    if unite == "%":
        return f"{valeur * 100:>6.1f}"
    if unite == "%2":
        return f"{valeur * 100:>6.2f}"
    if unite == "x":
        return f"{valeur:>6.2f}"
    return f"{valeur:>6.1f}"


def _grille(titre: str, resultats: dict, lire, unite: str) -> str:
    """Un tableau des cas types sur les générations : ce que ``lire`` tire de
    chaque case, un tiret pour une case absente."""
    lignes = [titre, f"{'':<46}" + " ".join(f"{generation:>6}" for generation in GENERATIONS)]
    for cas in CAS_TYPES:
        cellules = []
        for generation in GENERATIONS:
            case = resultats.get(f"{cas.code}|{generation}")
            cellules.append(_cellule(lire(case), unite) if case else f"{'—':>6}")
        lignes.append(f"{cas.libelle[:45]:<46}" + " ".join(cellules))
    return "\n".join(lignes)


def tableau(resultats: dict, indicateur: str, scenario: str) -> str:
    titre, unite = INDICATEURS[indicateur]
    return _grille(f"{titre} — {LIBELLES[scenario]}", resultats,
                   lambda case: case[scenario][indicateur], unite)


#: Les étages de la pension par étage (``--etages``), dans l'ordre où ils
#: s'impriment : ceux du catalogue, puis ceux d'un système notionnel.
ETAGES = {
    "base": "Étage de base",
    "complementaire": "Étage complémentaire",
    "integre": "Régime intégré",
    "additionnel": "Étage additionnel",
    "notionnel": "Compte notionnel",
    "capitalise": "Pilier capitalisé",
}

#: Les trois taux de remplacement de la pension par étage, et leur titre.
REMPLACEMENTS = {
    "remplacement_brut": "Taux de remplacement brut, tous étages",
    "remplacement_net": "Taux de remplacement net des prélèvements de l'année du départ",
    "remplacement_apres_impot": "Taux de remplacement après impôt, le taux net de l'OCDE",
}

LEGENDE_ETAGES = (
    "La pension du premier mois servi, annualisée, étage par étage, en pour cent du "
    "dernier revenu d'activité annualisé : chaque régime à son étage du catalogue, sa "
    "part de la majoration pour enfants comprise ; un système notionnel, son compte, "
    "le scénario 6 son pilier ; ni l'ASPA ni la garantie vieillesse (Typfallsmodellen, "
    "son tableau 1). La pension nette se rapporte au dernier revenu net, après impôt "
    "au dernier revenu après impôt.")


def tableaux_des_etages(resultats: dict, scenario: str) -> list[str]:
    """Les tableaux de la pension par étage d'un système : un par étage qu'un
    cas type sert, puis les taux de remplacement qu'une case porte."""
    servis = {etage for case in resultats.values() for etage in case[scenario]["etages"]}
    tableaux = [_grille(f"{titre}, en part du dernier revenu — {LIBELLES[scenario]}",
                        resultats, lambda case, etage=etage: case[scenario]["parts"].get(etage),
                        "%")
                for etage, titre in ETAGES.items() if etage in servis]
    for cle, titre in REMPLACEMENTS.items():
        if any(case[scenario][cle] is not None for case in resultats.values()):
            tableaux.append(_grille(f"{titre} — {LIBELLES[scenario]}", resultats,
                                    lambda case, cle=cle: case[scenario][cle], "%"))
    return tableaux


def _imprimer_les_etages(arguments, scenarios: list[str]) -> None:
    resultats = etages(SimulateurDeDonnees(Parametres()), impot=arguments.impot)
    titre = "La pension du départ par étage"
    if arguments.impot is not None:
        titre = _titre_des_conventions(False, True, arguments.impot).split(" ; ")[1]
        titre = f"La pension du départ par étage, et {titre}"
    print(titre)
    print(LEGENDE_ETAGES)
    for scenario in scenarios:
        for texte in tableaux_des_etages(resultats, scenario):
            print()
            print(texte)
    if arguments.json:
        Path(arguments.json).write_text(json.dumps(resultats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")


#: Les colonnes du balayage des âges : l'en-tête, l'unité, et ce qu'elle lit
#: d'un départ pour un système.
COLONNES_AGES = (
    ("ASPA", "x", lambda depart, s: depart[s]["pension_aspa"]),
    ("Rnet €", "%", lambda depart, s: _remplacement(depart, s, "courants")),
    ("Rnet K", "%", lambda depart, s: _remplacement(depart, s, "constants")),
    ("Rnet S", "%", lambda depart, s: _remplacement(depart, s, "salaire_moyen")),
    ("Durée", "ans", lambda depart, s: depart[s]["duree_retraite"]),
    ("D/carr", "x", lambda depart, s: depart[s]["duree_relative"]),
    ("Récup", "x", lambda depart, s: depart[s]["taux_recuperation"]),
    ("Annuit", "%", lambda depart, s: depart[s]["taux_annuite"]),
    ("Rcycle", "%", lambda depart, s: depart[s]["taux_remplacement_cycle"]),
    ("TRIrée", "%2", lambda depart, s: depart[s]["rendement_reel"]),
    ("TRIsal", "%2", lambda depart, s: depart[s]["rendement_smpt"]),
    ("Patrim", "x", lambda depart, s: depart[s]["patrimoine"]),
)

LEGENDE_AGES = (
    "ASPA : pension nette sur le minimum vieillesse de l'année ; Rnet €, K, S : "
    "taux de remplacement net en euros courants, constants, en salaire moyen ; "
    "Durée : retraite (années) ; D/carr : durée de retraite sur durée de carrière ; "
    "Récup : taux de récupération ; Annuit, Rcycle : taux d'annuité et de "
    "remplacement sur le cycle de vie, nets sur nets ; TRIrée, TRIsal : rendement "
    "interne réel et relatif au salaire moyen ; Patrim : patrimoine retraite net, "
    "en années de dernier revenu brut.")

#: Après impôt, la colonne de plus : le taux de remplacement après impôt au
#: départ, le taux net de l'OCDE.
COLONNE_APRES_IMPOT = ("Rimp", "%", lambda depart, s: depart[s]["remplacement_apres_impot"])

LEGENDE_APRES_IMPOT = (
    "Après impôt : la pension et les revenus perdent aussi l'impôt sur le revenu de "
    "chaque année ; Rimp : taux de remplacement après impôt au départ, une année "
    "entière de pension sur une année entière du dernier revenu, chacune nette de "
    "ses prélèvements et de son impôt.")


def _remplacement(depart, scenario: str, unite: str) -> float | None:
    remplacement = depart[scenario]["remplacement_net"]
    return None if remplacement is None else remplacement[unite]


def tableau_des_ages(departs, scenario: str, titre: str, colonnes=COLONNES_AGES) -> str:
    """Un balayage, un système : une ligne par âge de départ."""
    lignes = [titre, f"{'âge':>6} {'année':>6} "
              + " ".join(f"{entete:>6}" for entete, _, _ in colonnes)]
    for depart in departs:
        lignes.append(f"{depart['age']:>6.2f} {depart['annee']:>6} " + " ".join(
            _cellule(lire(depart, scenario), unite) for _, unite, lire in colonnes))
    return "\n".join(lignes)


def balayer(cas_types: list, generations: list[int], productivites: list[str],
            cor: bool, impot: str | None = None, pas: float = PAS_DES_AGES
            ) -> tuple[dict[str, list[dict]], dict[str, str]]:
    """Les balayages des cas types nommés, génération par génération, sous
    chaque hypothèse de productivité, sous ``"<code>|<génération>|<hypothèse>"``,
    et le libellé de chaque hypothèse ; après impôt avec ``impot``,
    l'indexation du barème. Chaque cas type part de l'âge où le pilote du
    portage le fait partir (:func:`_ages`) ; le portage balaie les autres
    (``balayageDUneCarriere``)."""
    cas, libelles = [], {}
    for productivite in productivites:
        simulateur = SimulateurDeDonnees(Parametres(scenario_projection=productivite))
        libelles[productivite] = simulateur.macro.projection["libelle"]
        ages = _ages(simulateur, cas_types, generations)
        for type_ in cas_types:
            for generation in generations:
                age = ages[(type_.code, generation)]
                cas.append({"cle": f"{type_.code}|{generation}|{productivite}",
                            "productivite": productivite, "age": age,
                            "options": options(simulateur, type_, generation, age)})
    reponse = portage({"ages": {"cas": cas, "cor": cor, "impot": impot, "pas": pas}})
    _sans_echec(reponse)
    return reponse["resultats"], libelles


def _imprimer_les_ages(arguments, analyseur, scenarios: list[str]) -> None:
    par_code = {cas.code: cas for cas in CAS_TYPES}
    cas_types = []
    for code in (nom for nom in arguments.ages.split(",") if nom):
        if code not in par_code:
            analyseur.error(f"cas type inconnu : {code} ({', '.join(par_code)})")
        cas_types.append(par_code[code])
    generations = ([int(g) for g in arguments.generations.split(",") if g]
                   if arguments.generations else list(GENERATIONS))
    connues = productivites(Parametres().racine_donnees)
    choisies = ([nom for nom in arguments.productivites.split(",") if nom]
                if arguments.productivites else list(connues))
    for nom in choisies:
        if nom not in connues:
            analyseur.error(f"productivité inconnue : {nom} ({', '.join(connues)})")
    resultats, hypotheses = balayer(cas_types, generations, choisies, arguments.cor,
                                    arguments.impot)
    print(_titre_des_conventions(arguments.cor, True, arguments.impot))
    print(LEGENDE_AGES)
    colonnes = COLONNES_AGES
    if arguments.impot is not None:
        print(LEGENDE_APRES_IMPOT)
        colonnes = COLONNES_AGES + (COLONNE_APRES_IMPOT,)
    for cle, departs in resultats.items():
        code, generation, productivite = cle.split("|")
        for scenario in scenarios if departs else ():
            print()
            print(tableau_des_ages(departs, scenario, (
                f"{par_code[code].libelle}, génération {generation} — {LIBELLES[scenario]} — "
                f"{hypotheses[productivite]}"), colonnes))
    if arguments.json:
        Path(arguments.json).write_text(json.dumps(resultats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")


#: Les générations de la table commune, sauf ``--generations``.
GENERATIONS_EQUILIBRE = tuple(range(1940, 2001, 5))

LEGENDE_EQUILIBRE = (
    "Div : diviseur à l'âge de référence ; Coef : celui de la référence sur lui, "
    "le coefficient de l'ETK ; Équil. : âge où le diviseur rejoint celui de la "
    "référence, et premier mois où il le rejoint ; P COR, P 2 sx, P H, P F : âge qui "
    "tient la part de vie de la référence, sous la convention du COR, puis sous la "
    "survie de génération des deux sexes, des hommes, des femmes.")

#: Les tableaux des cas types : le titre, et ce qu'il lit de leurs âges.
TABLEAUX_EQUILIBRE = (
    ("Vingtile de niveau de vie de la mortalité de son diviseur",
     lambda ages: (ages["population"] or "commune").replace("niveau_de_vie_", "")),
    ("Âge de départ du droit de sa génération", lambda ages: ages["age_de_depart"]),
    ("Âge d'équilibre du diviseur, sur la mortalité de sa population",
     lambda ages: ages["diviseur"]["age"]),
    ("Âge de part de vie constante, survie de génération de son sexe et de sa population",
     lambda ages: ages["part_de_vie"]),
)


def equilibres(simulateur: SimulateurDeDonnees, generations, generations_des_cas) -> dict:
    """La référence du compte ; les âges d'équilibre de chaque génération de
    ``generations``, sur la table commune ; ceux de chaque cas type né en une
    génération de ``generations_des_cas``, sur la mortalité de la population
    où son salaire le range, à l'âge où le pilote du portage le fait partir
    (:func:`_ages`)."""
    reponse = portage({"equilibre": {
        "generations": list(generations),
        "cas": _cases_des_generations(simulateur, generations_des_cas)}})
    _sans_echec(reponse)
    return reponse


def _valeur(valeur) -> str:
    return f"{valeur:>6}" if isinstance(valeur, str) else f"{valeur:>6.2f}"


def _mois(age: float) -> str:
    annees, mois = decomposer(age)
    return f"{annees}a{mois:02d}m"


def _imprimer_l_equilibre(arguments) -> None:
    choisies = ([int(g) for g in arguments.generations.split(",") if g]
                if arguments.generations else None)
    resultats = equilibres(SimulateurDeDonnees(Parametres()), choisies or GENERATIONS_EQUILIBRE,
                           choisies or GENERATIONS)
    reference, communs = resultats["reference"], resultats["table_commune"]
    cas_types = resultats["cas_types"]
    print(f"Référence du compte : la génération {reference['naissance']:.0f}, "
          f"{formater_age(reference['age'])} au 1er janvier {reference['annee']}.")
    print(LEGENDE_EQUILIBRE)
    print()
    print("Table commune")
    print(f"{'génér.':>6} {'Div':>6} {'Coef':>7} {'Équil.':>6} {'au mois':>8} "
          + " ".join(f"{entete:>6}" for entete in ("P COR", "P 2 sx", "P H", "P F")))
    for generation, ages in communs.items():
        diviseur = ages["diviseur"]
        print(f"{generation:>6} {diviseur['diviseur_a_l_age_de_reference']:>6.2f} "
              f"{diviseur['coefficient']:>7.4f} {diviseur['age']:>6.2f} "
              f"{_mois(diviseur['au_mois']):>8} "
              + " ".join(f"{ages[cle]:>6.2f}" for cle in (
                  "part_de_vie_cor", "part_de_vie_unisexe", "part_de_vie_hommes",
                  "part_de_vie_femmes")))
    colonnes = sorted({int(cle.split("|")[1]) for cle in cas_types})
    for titre, lire in TABLEAUX_EQUILIBRE:
        print()
        print(titre)
        print(f"{'':<46}" + " ".join(f"{generation:>6}" for generation in colonnes))
        for cas in CAS_TYPES:
            print(f"{cas.libelle[:45]:<46}" + " ".join(
                _valeur(lire(cas_types[f"{cas.code}|{generation}"])) for generation in colonnes))
    if arguments.json:
        Path(arguments.json).write_text(json.dumps(resultats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")


#: Les générations du bilan d'une vie, celles que la page des résultats compare
#: (``GENERATIONS_BILAN_DE_VIE``, cycle-de-vie.js).
GENERATIONS_BILAN = (1915, 1930, 1940, 1948, 1955, 1965, 1975, 1990, 2005)

#: Les colonnes du bilan d'une vie, après la génération et son départ :
#: l'en-tête, sa largeur, et ce qu'elle lit d'un bilan, en clair.
COLONNES_BILAN = (
    ("Trav.", 6, lambda bilan: f"{bilan['annees_travaillees']:.1f}"),
    ("Retr.", 6, lambda bilan: f"{bilan['duree_retraite']:.1f}"),
    ("Sal. nets", 11, lambda bilan: _milliers(bilan["euros"]["salaires_nets"])),
    ("Retr. nette", 11, lambda bilan: _milliers(bilan["euros"]["retraite_nette"])),
    ("Total vie", 11, lambda bilan: _milliers(bilan["euros"]["total_vie_net"])),
    ("/an trav.", 10, lambda bilan: _milliers(bilan["euros"]["gain_par_annee_travaillee"])),
    ("Cotis.", 11, lambda bilan: _milliers(bilan["euros"]["cotisations_retraite"])),
    ("Pour 1 €", 9, lambda bilan: f"{bilan['taux_recuperation']:.2f}"),
    ("€ const.", 9, lambda bilan: f"{bilan['taux_recuperation_constant']:.2f}"),
)


def _milliers(euros: float) -> str:
    return f"{euros:,.0f}".replace(",", " ")


def bilans(simulateur: SimulateurDeDonnees, generations) -> tuple[dict, dict]:
    """Le bilan d'une vie sous le système 1 de chaque cas type né en chacune des
    ``generations`` (``bilanDeVie``), sous ``"<code>|<génération>"`` ; ses montants
    en années de salaire moyen, et sous ``euros``, au niveau de vie de l'année de
    référence. Puis les cases qui n'en ont pas, et pourquoi."""
    reponse = portage({"bilan_vie": {
        "cas": _cases_des_generations(simulateur, generations),
        "annee_reference": simulateur.parametres.annee_euros_constants,
    }})
    return reponse["resultats"], reponse["echecs"]


def _imprimer_le_bilan_de_vie(arguments) -> None:
    generations = ([int(g) for g in arguments.generations.split(",") if g]
                   if arguments.generations else GENERATIONS_BILAN)
    simulateur = SimulateurDeDonnees(Parametres())
    resultats, echecs = bilans(simulateur, generations)
    print("Le bilan d'une vie sous le système actuel, en euros au niveau de vie de "
          f"{simulateur.parametres.annee_euros_constants}")
    for cas in CAS_TYPES:
        cles = [f"{cas.code}|{generation}" for generation in generations]
        siens = [resultats[cle] for cle in cles if cle in resultats]
        print()
        print(cas.libelle)
        for motif in sorted({echecs[cle] for cle in cles if cle in echecs}):
            print(f"  sans bilan : {motif}")
        if not siens:
            continue
        print(f"{'génér.':>6} {'départ':>7}"
              + "".join(f" {entete:>{largeur}}" for entete, largeur, _ in COLONNES_BILAN))
        for bilan in siens:
            print(f"{bilan['generation']:>6} {_mois(bilan['age_depart']):>7}"
                  + "".join(f" {lire(bilan):>{largeur}}" for _, largeur, lire in COLONNES_BILAN))
    if arguments.json:
        Path(arguments.json).write_text(json.dumps(resultats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    analyseur.add_argument("--cor", action="store_true",
                           help="les conventions des cas types du COR")
    analyseur.add_argument("--indicateurs", default=",".join(INDICATEURS),
                           help="les indicateurs à imprimer, séparés par des virgules")
    analyseur.add_argument("--scenarios", default=None,
                           help="les systèmes à imprimer, séparés par des virgules "
                                "(tous pour la grille, le scénario 1 pour --ages)")
    analyseur.add_argument("--json", help="écrit toute la grille dans ce fichier")
    analyseur.add_argument("--ages", help="les cas types à balayer âge par âge, "
                                          "séparés par des virgules")
    analyseur.add_argument("--generations", help="avec --ages, --equilibre ou --bilan-vie : "
                                                 "les générations, séparées par des virgules")
    analyseur.add_argument("--productivites", help="avec --ages : les hypothèses de "
                                                   "productivité, séparées par des virgules")
    analyseur.add_argument("--equilibre", action="store_true",
                           help="les âges d'équilibre de chaque génération et des cas types")
    analyseur.add_argument("--etages", action="store_true",
                           help="la pension du départ par étage, en part du dernier revenu")
    analyseur.add_argument("--bilan-vie", action="store_true",
                           help="ce que chaque cas type gagne et cotise sur toute une vie, "
                                "d'une génération à l'autre")
    analyseur.add_argument("--impot", nargs="?", const="prix", choices=INDEXATIONS,
                           help="après impôt sur le revenu, le barème projeté sur les prix "
                                "(par défaut) ou sur le salaire moyen")
    arguments = analyseur.parse_args(argv)
    if arguments.bilan_vie:
        _imprimer_le_bilan_de_vie(arguments)
        return 0
    if arguments.equilibre:
        _imprimer_l_equilibre(arguments)
        return 0

    indicateurs = [nom for nom in arguments.indicateurs.split(",") if nom]
    defaut = "actuel" if arguments.ages else ",".join(SCENARIOS)
    scenarios = [nom for nom in (arguments.scenarios or defaut).split(",") if nom]
    for nom in indicateurs:
        if nom not in INDICATEURS:
            analyseur.error(f"indicateur inconnu : {nom} ({', '.join(INDICATEURS)})")
    for nom in scenarios:
        if nom not in SCENARIOS:
            analyseur.error(f"système inconnu : {nom} ({', '.join(SCENARIOS)})")
    if arguments.ages:
        _imprimer_les_ages(arguments, analyseur, scenarios)
        return 0
    if arguments.etages:
        _imprimer_les_etages(arguments, scenarios)
        return 0

    resultats = calculer(SimulateurDeDonnees(Parametres()), cor=arguments.cor,
                         impot=arguments.impot)
    print(_titre_des_conventions(arguments.cor, arguments.impot is not None, arguments.impot))
    for indicateur in indicateurs:
        for scenario in scenarios:
            print()
            print(tableau(resultats, indicateur, scenario))
    if arguments.json:
        Path(arguments.json).write_text(json.dumps(resultats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
