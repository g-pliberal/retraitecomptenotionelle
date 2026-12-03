#!/usr/bin/env python3
"""Abaisse les cliquets du droit daté à leur compte du jour.

    python scripts/abaisser_cliquets.py              # récrit les bornes qui baissent
    python scripts/abaisser_cliquets.py --verifier   # dit celles qui pourraient baisser

Chaque borne de ``tests/test_cliquets_du_droit_date.py`` ne peut que baisser :
le test échoue quand son compte monte. Il échouait aussi quand il baissait,
pour qu'on l'abaisse à la main, et chaque progrès écrivait dans ce fichier
commun, où deux chantiers se croisaient (diagnostic de la suite du 2 décembre
2026, geste 7). La fabrique de GitHub (``regenerer.py``) l'abaisse désormais :
une borne se récrit à son compte quand il est plus bas, jamais plus haut. Une
hausse reste à écrire à la main, avec sa raison.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
FICHIER = RACINE / "tests" / "test_cliquets_du_droit_date.py"
#: Les bornes posées régime par régime, une ligne chacun : deux chantiers sur
#: deux régimes n'y récrivent pas la même ligne.
PAR_REGIME = RACINE / "tests" / "cliquets_du_droit_date" / "par_regime.yaml"


def abaisser(texte: str, comptes: dict[str, int]) -> str:
    """Le fichier, chaque borne ``NOM = n`` récrite à son compte s'il est plus bas."""
    def borne(trouve: re.Match) -> str:
        nom, pose = trouve.group(1), int(trouve.group(2))
        compte = comptes.get(nom)
        return f"{nom} = {compte}" if compte is not None and compte < pose else trouve.group(0)

    return re.sub(r"^([A-Z_]+) = (\d+)$", borne, texte, flags=re.MULTILINE)


def abaisser_par_regime(texte: str, comptes: dict[str, dict[str, int]]) -> str:
    """Le fichier des bornes par régime, chaque ligne ``  regime: n`` de chaque
    section récrite à son compte s'il est plus bas ; zéro quand le régime n'en
    compte plus. Une ligne n'est jamais ôtée, ni relevée."""
    sortie, section = [], None
    for ligne in texte.splitlines(keepends=True):
        tete = re.fullmatch(r"([a-z_]+):\n?", ligne)
        borne = re.fullmatch(r"  ([a-z0-9_]+): (\d+)(\n?)", ligne)
        if tete:
            section = tete.group(1)
        elif borne and section in comptes:
            regime, pose = borne.group(1), int(borne.group(2))
            compte = comptes[section].get(regime, 0)
            if compte < pose:
                ligne = f"  {regime}: {compte}{borne.group(3)}"
        sortie.append(ligne)
    return "".join(sortie)


def comptes_par_regime() -> dict[str, dict[str, int]]:
    """Le compte du jour de chaque section, régime par régime."""
    sys.path.insert(0, str(RACINE / "tests"))
    import test_cliquets_du_droit_date as cliquets

    return {section: compter() for section, compter in cliquets.COMPTES_PAR_REGIME.items()}


def comptes() -> dict[str, int]:
    """Le compte du jour de chaque borne, par ``COMPTES`` du fichier de tests."""
    sys.path.insert(0, str(RACINE / "tests"))
    import test_cliquets_du_droit_date as cliquets

    return {nom: compter() for nom, compter in cliquets.COMPTES.items()}


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    analyseur.add_argument("--verifier", action="store_true",
                           help="ne rien écrire ; échouer si une borne peut baisser")
    arguments = analyseur.parse_args(argv)
    a_recrire = [(FICHIER, abaisser, comptes()),
                 (PAR_REGIME, abaisser_par_regime, comptes_par_regime())]
    perimes = []
    for chemin, recrire, du_jour in a_recrire:
        texte = chemin.read_text(encoding="utf-8")
        neuf = recrire(texte, du_jour)
        if neuf == texte:
            continue
        perimes.append(chemin)
        if not arguments.verifier:
            chemin.write_text(neuf, encoding="utf-8")
            print(f"{chemin.relative_to(RACINE)} : bornes abaissées")
    if arguments.verifier:
        for chemin in perimes:
            print(f"{chemin.relative_to(RACINE)} : une borne peut baisser — lancer "
                  "python scripts/abaisser_cliquets.py", file=sys.stderr)
        if perimes:
            return 1
        print("cliquets à leur compte")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
