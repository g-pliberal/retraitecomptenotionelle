#!/usr/bin/env python3
"""Relire les phrases d'une fiche de régime contre sa règle, et l'inscrire.

    python scripts/relire_fiche.py                 # les fiches à relire
    python scripts/relire_fiche.py ratp            # la règle et les phrases
    python scripts/relire_fiche.py ratp --relue    # relues ce jour, elles tiennent

Quand la règle d'un régime change, ce que sa fiche en raconte doit être relu
(lot 8 de l'évaluation du dossier GPT, 23 décembre 2026) : la fiche des
agriculteurs disait encore, fin 2026, le calcul d'avant leur réforme.
``--relue`` ne s'écrit qu'après avoir lu les deux, et corrigé la phrase au besoin.

Deux limites. L'empreinte ne porte que sur le fichier du régime : une règle
commune (``data/reference/regles``) ou une table annuelle (``valeurs_point.csv``)
qui change ne la périme pas. Et une ligne écrite d'avance n'y change rien le jour
où elle entre en vigueur : sans argument, le script nomme les fiches dont un
nombre a changé ainsi, sans que la suite rougisse.
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from retraite_notionnelle.donnees.caisses_du_site import (  # noqa: E402
    empreinte_de_la_regle,
    phrase_ecrite,
    regle_en_vigueur,
)
from retraite_notionnelle.donnees.regimes import fichiers_de_regimes  # noqa: E402

#: Ce que la fiche raconte de la règle, dans l'ordre de la page.
PHRASES = ("droits", "calcul", "argent", "simulateur")


def a_jour(fiche: dict) -> bool:
    relue = fiche["caisse"].get("relue") or {}
    return relue.get("regle") == empreinte_de_la_regle(fiche, str(relue.get("le", "")))


def nombres_depasses(fiche: dict, le: str) -> list[str]:
    """Les phrases dont un nombre, lu au jour ``le``, n'est plus celui de la page."""
    ce_jour = {**fiche, "caisse": {**fiche["caisse"], "relue": {"le": le}}}
    return [cle for cle in PHRASES if cle in fiche["caisse"]
            and phrase_ecrite(fiche["caisse"][cle], fiche)
            != phrase_ecrite(fiche["caisse"][cle], ce_jour)]


def montrer(fiche: dict, le: str) -> str:
    regle = yaml.safe_dump(regle_en_vigueur(fiche, le), allow_unicode=True, sort_keys=False)
    phrases = f"  pour : {' '.join(str(fiche.get('population', '')).split())}\n"
    phrases += "\n".join(f"  {cle} : {phrase_ecrite(fiche['caisse'][cle], fiche)}"
                        for cle in PHRASES if cle in fiche["caisse"])
    etat = "à jour" if a_jour(fiche) else "À RELIRE"
    return f"{fiche['code']} — {etat}\n\nLa règle :\n{regle}\nLes phrases :\n{phrases}"


def inscrire(chemin: Path, fiche: dict, le: str) -> None:
    """Écrit ``relue`` en tête du bloc ``caisse``, à la place de l'ancienne."""
    texte = chemin.read_text(encoding="utf-8")
    texte = re.sub(r"^  relue: \{.*\}\n", "", texte, flags=re.M)
    ligne = f'  relue: {{le: {le}, regle: "{empreinte_de_la_regle(fiche, le)}"}}\n'
    texte = re.sub(r"^caisse:\n", lambda _: "caisse:\n" + ligne, texte, count=1, flags=re.M)
    chemin.write_text(texte, encoding="utf-8")


def main() -> None:
    analyse = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyse.add_argument("regimes", nargs="*", help="codes de régimes, ou chemins de fiches")
    analyse.add_argument("--relue", action="store_true", help="inscrire la relecture")
    analyse.add_argument("--le", default=datetime.date.today().isoformat(), help="son jour")
    options = analyse.parse_args()

    fiches = {fiche["code"]: (chemin, fiche)
              for chemin, fiche in fichiers_de_regimes(RACINE / "data") if "caisse" in fiche}
    if not options.regimes:
        restent = [code for code, (_, fiche) in fiches.items() if not a_jour(fiche)]
        print("\n".join(restent) or "Toutes les fiches ont été relues depuis leur règle.")
        for code, (_, fiche) in fiches.items():
            if cles := nombres_depasses(fiche, options.le):
                print(f"{code} : un nombre a changé depuis la relecture ({', '.join(cles)})")
        return
    for demande in options.regimes:
        if demande in fiches:
            chemin, fiche = fiches[demande]
        elif Path(demande).is_file():
            chemin = Path(demande)
            fiche = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        else:
            sys.exit(f"{demande} : ni un régime qui a une fiche, ni un fichier")
        if options.relue:
            inscrire(chemin, fiche, options.le)
            print(f"{fiche['code']} : relue le {options.le}")
        else:
            print(montrer(fiche, options.le))


if __name__ == "__main__":
    main()
