"""Ce que chaque fichier de tests a duré dans une course de la suite.

La course de GitHub (`.github/workflows/tests.yml`) joue la suite en tranches,
et chaque tranche écrit ses durées, test par test (`pytest --junitxml`). Ce
script les somme par fichier de tests, sur toutes les tranches, et en écrit le
tableau : `python scripts/durees_suite.py tranche-1.xml tranche-2.xml`.
`scripts/publier_fabrique.sh` le publie avec le verdict, dans
`.github/durees_suite.tsv`, en trois colonnes : la dernière vague partie sans
mémoire des calculs, la dernière qui en avait une, reprise d'une autre course
ou de la fabrique, et la garde des présomptions, qui ne joue que les tests
rapides ; le greffon `pytest_parallele` s'y pèse pour partager les fichiers
entre les tranches de la course suivante, et une session y lit, sans API
GitHub, où passe le temps de la suite (action 135).

Les secondes sont celles des processus : la préparation, le test et son
rangement, sommés sur tous les processus de toutes les machines. Un calcul
lourd que plusieurs tests partagent pèse sur le premier qui le demande.

Au bas du tableau, les tests longs, un par ligne (:func:`tests_longs`) :
``-m court`` passe ceux-là, et joue tous les autres (``tests/conftest.py``).
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path


#: Un test est long dès qu'un de ses cas passe LONG secondes, et ne cesse de
#: l'être que si aucun ne passe COURT : une machine de GitHub va jusqu'à une
#: fois et demie plus vite qu'une autre, et la liste ne doit pas clignoter.
LONG, COURT = 1.0, 0.6


def fichier_de(classe: str) -> str:
    """Le fichier de tests d'un cas, depuis le nom que pytest lui donne
    (`tests.test_a.TestB` : le module, puis ses classes) : le chemin s'arrête
    au premier composant qui nomme un module de tests."""
    composants = classe.split(".")
    for rang, composant in enumerate(composants):
        if composant.startswith("test_") or composant.endswith("_test"):
            composants = composants[:rang + 1]
            break
    return "/".join(composants) + ".py"


def par_fichier(sorties: list[Path]) -> dict[str, float]:
    """Les secondes de chaque fichier de tests, sommées sur les sorties."""
    durees: dict[str, float] = {}
    for sortie in sorties:
        for cas in ET.parse(sortie).getroot().iter("testcase"):
            fichier = fichier_de(cas.get("classname", ""))
            durees[fichier] = durees.get(fichier, 0.0) + float(cas.get("time", 0))
    return durees


def _longs(texte: str) -> list[str]:
    """Les tests longs d'un tableau : ses lignes ``fichier::test``."""
    return [ligne for ligne in texte.splitlines()
            if "::" in ligne and not ligne.startswith("#")]


def tests_longs(sorties: list[Path], avant: str = "") -> list[str]:
    """Les tests, sans leurs paramètres, dont un cas a été long ; un test que la
    course a passé reste ce qu'il était au tableau d'``avant``. Une vague partie
    sans mémoire des calculs ne le dit pas : un test y paie celui des autres."""
    pires: dict[str, float | None] = {}
    for sortie in sorties:
        for cas in ET.parse(sortie).getroot().iter("testcase"):
            classe = cas.get("classname", "")
            fichier = fichier_de(classe)
            classes = classe.split(".")[fichier.count("/") + 1:]
            test = "::".join([fichier, *classes, cas.get("name", "").split("[")[0]])
            pire = pires.setdefault(test, None)
            if cas.find("skipped") is None:
                pires[test] = max(pire or 0.0, float(cas.get("time", 0)))
    deja = set(_longs(avant))
    return sorted(test for test, pire in pires.items()
                  if (pire or 0.0) > LONG or test in deja and (pire is None or pire > COURT))


def tableau(durees: dict[str, float], avant: str = "", avec_memoire: bool = False,
            longs: list[str] | None = None, garde: dict[str, float] | None = None) -> str:
    """Un fichier par ligne, dans l'ordre des noms, et ses secondes entières,
    sans mémoire des calculs puis avec. La course n'a mesuré que l'une : l'autre
    se reprend du tableau d'``avant``, et, faute d'y être, vaut la nouvelle. En
    troisième, pour un fichier qu'elle joue, ce que la ``garde`` des
    présomptions en a tenu ; sans elle, ce qu'``avant`` en dit. Ce qui pèse
    moins d'une seconde partout ne s'écrit pas. Puis les tests ``longs`` : sans
    eux, ceux d'``avant``."""
    longs = _longs(avant) if longs is None else longs
    anciennes = {}
    for ligne in avant.splitlines():
        if ligne.strip() and not ligne.startswith("#") and "::" not in ligne:
            fichier, sans, *autres = ligne.split("\t")
            anciennes[fichier] = [int(sans), *map(int, autres or [sans])]
    lignes = ["# Ce que chaque fichier de tests a duré, en secondes de processus, à la",
              "# dernière vague de tests.yml partie sans mémoire des calculs, puis à la",
              "# dernière qui en avait une, et sous la garde des présomptions, ses tests",
              "# rapides seuls : écrit par GitHub (scripts/durees_suite.py), jamais à la",
              "# main. Action 135."]
    for fichier, secondes in sorted(durees.items()):
        mesures = anciennes.get(fichier, [round(secondes)] * 2)
        mesures[avec_memoire] = round(secondes)
        if garde is not None:
            mesures[2:] = [round(garde[fichier])] if fichier in garde else []
        if max(mesures) >= 1:
            lignes.append("\t".join([fichier, *map(str, mesures)]))
    if longs:
        lignes += ["# Les tests dont un cas passe la seconde : `-m court` joue tous les autres",
                   "# (tests/conftest.py).", *longs]
    return "\n".join(lignes) + "\n"


if __name__ == "__main__":
    sys.stdout.write(tableau(par_fichier([Path(chemin) for chemin in sys.argv[1:]])))
