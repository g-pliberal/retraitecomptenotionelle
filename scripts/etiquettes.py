#!/usr/bin/env python3
"""Ce que prouvent les tests : leurs étiquettes, lues et comptées.

    python scripts/etiquettes.py             # le compte, et les pensions entières
    python scripts/etiquettes.py exterieure  # les tests d'une étiquette, et leur source
    python -m pytest -m exterieure           # ne jouer que les preuves extérieures

Un test vert dit que le calcul rend ce que nous attendions, non que nous
attendions juste : quand une même lecture écrit la règle et la valeur attendue,
une loi mal lue entre dans les deux. Au 31 décembre 2026, trois tests du
système actuel sur quatre étaient de ceux-là, et quatre erreurs étaient tenues
par des tests verts. Chaque test dit donc ce qu'il prouve (action 194, choix du
propriétaire du 1er janvier 2027), par une marque de pytest posée sur lui, ou
sur tout son fichier (``pytestmark``) ; la plus proche du test l'emporte :

    exterieure    la valeur attendue est celle que quelqu'un d'autre publie ou
                  calcule pour le même cas : une caisse, une administration,
                  une statistique. Elle nomme sa source, et, quand c'est la
                  pension entière d'un régime qui s'y compare, ce régime :
                  ``@pytest.mark.exterieure("CNBF, barème de 2015",
                  pension="cnbf")``. Un article de loi n'en est pas une, ni un
                  exemple que nous avons transposé, ni une table comparée à la
                  publication dont elle est tirée ;
    autre_modele  la valeur attendue est celle d'un autre modèle, qu'elle
                  nomme. Un accord rassure, un désaccord dit où relire ; aucun
                  des deux ne prouve : en 2026, OpenFisca et nous réduisions
                  ensemble, à tort, la majoration Arrco pour enfants ;
    photo         la valeur attendue est sortie du modèle, par un script ou
                  recopiée : ce test dit que quelque chose a bougé, jamais que
                  c'est juste ;
    lecture       notre lecture du texte, ou la mécanique du calcul. C'est
                  l'étiquette de tout test qui n'en porte aucune ; elle ne
                  s'écrit que pour en lever une autre, posée sur le fichier.

Les exemples officiels (``tests/temoins/exemples_officiels.yaml``) se rejouent
par un seul test : leurs pensions entières se comptent ici une à une, avec
celles des tests. ``scripts/tableau_de_bord.py`` en fait le premier chiffre de
la justesse, à la place du nombre de tests verts.
"""

from __future__ import annotations

import ast
import collections
import sys
from dataclasses import dataclass
from pathlib import Path

from retraite_notionnelle.donnees.chargement import charger_yaml

RACINE = Path(__file__).resolve().parents[1]
TESTS = RACINE / "tests"
EXEMPLES = TESTS / "temoins" / "exemples_officiels.yaml"
INVENTAIRE = RACINE / "data" / "reference" / "regimes" / "inventaire.yaml"

#: Les quatre étiquettes, de celle qui prouve à celles qui ne prouvent pas.
ETIQUETTES = {
    "exterieure": "preuve extérieure : la valeur d'une caisse, d'une administration",
    "autre_modele": "autre modèle : un accord rassure, un désaccord dit où relire",
    "photo": "photo du modèle : elle dit que quelque chose a bougé, jamais que c'est juste",
    "lecture": "notre lecture du texte, ou la mécanique du calcul",
}
#: Celles qui nomment leur source, et la longueur sous laquelle elles ne
#: nomment rien (« la caisse »).
SOURCEES = ("exterieure", "autre_modele")
SOURCE_LA_PLUS_COURTE = 12

#: Les grandeurs d'un exemple officiel qui sont la pension entière d'un régime.
D_UN_REGIME = {
    "pension_base_sur_sam": "regime_general",
    "pension_base_sur_plafond": "regime_general",
    "pension_regime_general_mensuelle": "regime_general",
    "pension_agirc_arrco_mensuelle": "agirc_arrco",
    "pension_et_rente_d_invalidite_sur_traitement": "fonction_publique_etat",
}
#: Celles qui nomment leurs régimes ; un régime qui ne sert rien n'y compte pas.
PAR_REGIME = ("pensions_annuelles_des_regimes", "pensions_sur_traitement")
#: Celles qui ne sont qu'une part du salaire de base : elles éprouvent le taux
#: et la durée, non le salaire de référence.
EN_PART = {"pension_base_sur_sam", "pension_base_sur_plafond", "pensions_sur_traitement",
           "pension_et_rente_d_invalidite_sur_traitement"}
#: Ce qu'une prestation du RAFP compare quand elle est ouverte.
MONTANTS_DU_RAFP = {"rente_annuelle", "rente_mensuelle", "capital"}


@dataclass(frozen=True)
class Etiquette:
    """Ce qu'un test dit prouver ; ``inconnus``, les arguments qu'aucune
    étiquette ne prend."""

    fichier: str
    test: str
    etiquette: str = "lecture"
    source: str | None = None
    pension: str | None = None
    inconnus: tuple[str, ...] = ()


def _marque(noeud: ast.expr) -> tuple[str, dict, tuple[str, ...]] | None:
    """Le nom d'une étiquette et ses champs, si ce nœud en est une."""
    appel = noeud if isinstance(noeud, ast.Call) else None
    cible = appel.func if appel else noeud
    if not (isinstance(cible, ast.Attribute) and cible.attr in ETIQUETTES
            and isinstance(cible.value, ast.Attribute) and cible.value.attr == "mark"):
        return None
    champs, inconnus = {}, []
    if appel:
        if appel.args:
            champs["source"] = ast.literal_eval(appel.args[0])
        for argument in appel.keywords:
            if argument.arg in ("source", "pension"):
                champs[argument.arg] = ast.literal_eval(argument.value)
            else:
                inconnus.append(argument.arg)
    return cible.attr, champs, tuple(inconnus)


def _du_fichier(arbre: ast.Module):
    """L'étiquette que ``pytestmark`` pose sur tous les tests d'un fichier."""
    for noeud in arbre.body:
        if isinstance(noeud, ast.Assign) and any(
                isinstance(c, ast.Name) and c.id == "pytestmark" for c in noeud.targets):
            marques = noeud.value.elts if isinstance(noeud.value, ast.List) else [noeud.value]
            for marque in filter(None, map(_marque, marques)):
                return marque
    return None


def lire(dossier: Path = TESTS) -> list[Etiquette]:
    """L'étiquette de chaque test du dossier, lue dans le source : rien ne se
    joue, rien ne s'importe."""
    lues = []
    for chemin in sorted(dossier.glob("test_*.py")):
        arbre = ast.parse(chemin.read_text(encoding="utf-8"))
        du_fichier = _du_fichier(arbre)
        for noeud in ast.walk(arbre):
            if not (isinstance(noeud, ast.FunctionDef) and noeud.name.startswith("test_")):
                continue
            siennes = [m for m in map(_marque, noeud.decorator_list) if m]
            nom, champs, inconnus = (siennes or [du_fichier or ("lecture", {}, ())])[0]
            lues.append(Etiquette(chemin.name, noeud.name, nom, inconnus=inconnus, **champs))
    return lues


def regimes() -> set[str]:
    """Les régimes que l'inventaire connaît, par leur code."""
    return {r["code"] for r in charger_yaml(INVENTAIRE)["inventaire"]}


def controler(etiquettes: list[Etiquette], connus: set[str]) -> list[str]:
    """Ce qui ne va pas dans ces étiquettes : rien, si chacune est bien dite."""
    fautes = []
    for e in etiquettes:
        def faute(quoi: str, e=e) -> None:
            fautes.append(f"{e.fichier}::{e.test} : {quoi}")

        if e.inconnus:
            faute(f"argument inconnu : {', '.join(e.inconnus)}")
        elif e.etiquette in SOURCEES and len(e.source or "") < SOURCE_LA_PLUS_COURTE:
            faute(f"« {e.etiquette} » nomme sa source : qui l'a publiée, où, quand")
        elif e.etiquette not in SOURCEES and (e.source or e.pension):
            faute(f"« {e.etiquette} » ne prend pas de source")
        elif e.pension and e.pension not in connus:
            faute(f"régime inconnu de l'inventaire : {e.pension}")
    return fautes


def _regimes_compares(attendu: dict) -> dict[str, str]:
    """Les régimes dont cet exemple donne la pension entière, et la grandeur
    qui la porte ; en euros plutôt qu'en part du salaire, s'il donne les deux."""
    compares = {}
    for cle, regime in sorted(D_UN_REGIME.items(), key=lambda x: x[0] not in EN_PART):
        if cle in attendu:
            compares[regime] = cle
    for cle in sorted(PAR_REGIME, key=lambda x: x not in EN_PART):
        compares |= {regime: cle for regime, montant in (attendu.get(cle) or {}).items()
                     if montant}
    if MONTANTS_DU_RAFP & set(attendu.get("prestation_rafp") or {}):
        compares["rafp"] = "prestation_rafp"
    return compares


def pensions_entieres(exemples: list[dict], etiquettes: list[Etiquette]) -> dict[str, list[int]]:
    """Par régime, les pensions entières comparées à celles que quelqu'un
    d'autre publie — en euros, en part du salaire de base —, et celles que le
    modèle retrouve. Un exemple en écart connu est comparé sans être retrouvé ;
    un test, vert, l'est toujours."""
    compte: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0, 0])
    for exemple in exemples:
        en_ecart = (exemple.get("ecart_connu") or {}).get("modele") or {}
        for regime, cle in _regimes_compares(exemple.get("attendu") or {}).items():
            compte[regime][cle in EN_PART] += 1
            compte[regime][2] += cle not in en_ecart
    for e in etiquettes:
        if e.etiquette == "exterieure" and e.pension:
            compte[e.pension][0] += 1
            compte[e.pension][2] += 1
    return dict(compte)


def main() -> int:
    etiquettes = lire()
    fautes = controler(etiquettes, regimes())
    for faute in fautes:
        print(faute, file=sys.stderr)
    if len(sys.argv) > 1:
        for e in etiquettes:
            if e.etiquette == sys.argv[1]:
                print(f"{e.fichier}::{e.test}" + (f" — {e.source}" if e.source else ""))
        return bool(fautes)
    compte = collections.Counter(e.etiquette for e in etiquettes)
    for nom, sens in ETIQUETTES.items():
        print(f"{compte[nom]:6d}  {nom:13s} {sens}")
    print("\nPensions entières comparées en euros, en part du salaire, et retrouvées :")
    comparees = pensions_entieres(charger_yaml(EXEMPLES)["exemples"], etiquettes)
    for regime, (euros, parts, retrouvees) in sorted(comparees.items(), key=lambda x: -x[1][0]):
        print(f"{euros:6d} {parts:5d} {retrouvees:5d}  {regime}")
    return bool(fautes)


if __name__ == "__main__":
    sys.exit(main())
