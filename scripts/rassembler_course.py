"""Rassemble ce que les travaux d'une course de GitHub ont laissé.

La course (`.github/workflows/tests.yml`) joue la suite en tranches, chacune
sur sa machine, et la garde des présomptions de même (action 135). Le
dernier travail reçoit de chacun un dossier — `tranche-1`, `tranche-2`…,
`garde-1`… — où il a écrit son issue et sa durée (`issue.txt` : le code de
sortie de pytest, puis les secondes), sa sortie (`suite.txt`, `garde.txt`)
et ses durées, test par test (`durees.xml`). Ce script en tire ce que
`scripts/publier_fabrique.sh` attend :

    python3 scripts/rassembler_course.py <dossier> >> "$GITHUB_OUTPUT"

- `suite` : `success` si chaque tranche a rendu une issue nulle, `failure`
  sinon — une tranche qui n'a rien rendu n'a pas joué ses tests —, `skipped`
  si la fabrique a échoué ; `garde`, de même ;
- `durees` : ce que la fabrique, la suite — sa tranche la plus longue —,
  chacune de ses tranches et la garde — sa plus longue — ont duré, en
  secondes ;
- `durees_suite` : le tableau des durées par fichier de tests
  (`scripts/durees_suite.py`), écrit quand chaque tranche a rendu les siennes.
  La vague partie de front dit ce que la suite dure sans mémoire des calculs,
  ou avec, si la course en a repris une ; la suite qui rejoue après elle et la
  fabrique, dont elle a les calculs, avec ; une vague qui en avait une dit aussi
  quels tests sont longs. La nuit, la suite n'a que les calculs de la fabrique :
  elle n'en mesure aucune. La garde y a sa colonne, quand chacune de ses
  tranches a rendu ses durées ;
- `<dossier>/suite.txt` et `<dossier>/garde.txt` : les sorties, bout à bout.

Entrées, par l'environnement : TRANCHES et TRANCHES_DE_LA_GARDE, les nombres de
tranches ; FABRICATION, l'issue de la fabrique ; DUREE_FABRIQUE, ses secondes ; MEMOIRE, la clé de la
mémoire des calculs reprise, vide si la course est partie sans ; PREFIXE, vide
quand la suite rassemblée a joué après la fabrique. Les tranches parties de
front sont alors à côté du dossier, dans `front/front-tranche-1`….

Il tourne sous le Python de la machine, sans le paquet ni PyYAML.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import durees_suite


#: Le tableau des durées que la course précédente a publié.
TABLEAU = Path(".github") / "durees_suite.tsv"


def _issue(dossier: Path) -> tuple[bool, str] | None:
    """L'issue d'un travail — nulle ou non — et sa durée ; rien s'il n'a rien
    rendu."""
    try:
        code, secondes = (dossier / "issue.txt").read_text(encoding="utf-8").split()
    except (OSError, ValueError):
        return None
    return code == "0", secondes


def _arbre(dossier: Path) -> str | None:
    """L'arbre de git qu'une tranche a joué, ou que la fabrique rend."""
    try:
        return (dossier / "arbre").read_text(encoding="utf-8")
    except OSError:
        return None


def _reunir(dossier: Path, prefixe: str, nom: str, tranches: int) -> tuple[bool, dict[int, str]]:
    """Les tranches de la suite (``tranche``), ou de la garde : vertes, toutes,
    et ce que chacune a duré ; leurs sorties, bout à bout, dans ``<nom>.txt``.
    Une tranche verte sur un autre arbre que celui de la fabrique ne l'est pas."""
    sortie, issues = [], {}
    publie = _arbre(dossier.parent / "fabrique")
    for rang in range(1, tranches + 1):
        tranche = dossier / f"{prefixe}-{rang}"
        issue = _issue(tranche)
        if issue is None:
            sortie.append(f"ERROR la tranche {rang} de la {nom} n'a rien rendu\n")
            continue
        if publie is None or _arbre(tranche) != publie:
            sortie.append(f"ERROR la tranche {rang} de la {nom} n'a pas joué l'arbre "
                          "que la fabrique rend\n")
            issue = (False, issue[1])
        issues[rang] = issue
        if (tranche / f"{nom}.txt").is_file():
            sortie.append((tranche / f"{nom}.txt").read_text(encoding="utf-8"))
    (dossier / f"{nom}.txt").write_text("".join(sortie), encoding="utf-8")
    vertes = len(issues) == tranches and all(verte for verte, _ in issues.values())
    return vertes, {rang: secondes for rang, (_, secondes) in issues.items()}


def _releves(dossier: Path, prefixe: str, tranches: int) -> list[Path]:
    """Les durées, test par test, de chaque tranche ; rien s'il en manque une."""
    releves = [dossier / f"{prefixe}-{rang}" / "durees.xml" for rang in range(1, tranches + 1)]
    return releves if all(releve.is_file() for releve in releves) else []


def rassembler(dossier: Path, tranches: int, tranches_de_la_garde: int, fabrication: str,
               duree_fabrique: str, memoire: str, avant: str = "",
               rejouee: bool = False) -> dict[str, str]:
    durees = [f"fabrique={duree_fabrique}"] if duree_fabrique else []
    if fabrication != "success":
        return {"suite": "skipped", "garde": "skipped", "durees": " ".join(durees),
                "durees_suite": ""}
    dossier.mkdir(parents=True, exist_ok=True)
    suite, de_la_suite = _reunir(dossier, "tranche", "suite", tranches)
    garde, de_la_garde = _reunir(dossier, "garde", "garde", tranches_de_la_garde)
    if de_la_suite:
        durees.append(f"suite={max(map(int, de_la_suite.values()))}")
    durees += [f"tranche_{rang}={secondes}" for rang, secondes in de_la_suite.items()]
    if de_la_garde:
        durees.append(f"garde={max(map(int, de_la_garde.values()))}")
    tableau = ""
    releves = _releves(dossier, "tranche", tranches)
    de_front = _releves(dossier.parent / "front", "front-tranche", tranches)
    if releves and (de_front or not rejouee):
        tableau = str(dossier / "durees.tsv")
        if de_front:
            avant = durees_suite.tableau(durees_suite.par_fichier(de_front), avant,
                                         avec_memoire=bool(memoire))
        avec_memoire = bool(memoire) or rejouee
        presomptions = _releves(dossier, "garde", tranches_de_la_garde)
        Path(tableau).write_text(
            durees_suite.tableau(
                durees_suite.par_fichier(releves), avant, avec_memoire,
                durees_suite.tests_longs(releves, avant) if avec_memoire else None,
                durees_suite.par_fichier(presomptions) if presomptions else None),
            encoding="utf-8")
    return {
        "suite": "success" if suite else "failure",
        "garde": "success" if garde else "failure",
        "durees": " ".join(durees),
        "durees_suite": tableau,
    }


if __name__ == "__main__":
    rendu = rassembler(Path(sys.argv[1]), int(os.environ["TRANCHES"]),
                       int(os.environ["TRANCHES_DE_LA_GARDE"]),
                       os.environ.get("FABRICATION", ""),
                       os.environ.get("DUREE_FABRIQUE", ""), os.environ.get("MEMOIRE", ""),
                       TABLEAU.read_text(encoding="utf-8") if TABLEAU.is_file() else "",
                       rejouee=not os.environ.get("PREFIXE"))
    for nom, valeur in rendu.items():
        print(f"{nom}={valeur}")
