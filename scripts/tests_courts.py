"""Les tests courts, rejoués avant un envoi qui touche au calcul, aux données
ou au site.

    python scripts/tests_courts.py

`scripts/pousser.sh` le lance de front avec le filet des fichiers communs. Du
1er au 28 décembre 2026, 57 envois ont rougi `main` en touchant au calcul ou aux
données : la suite rapide, si leur session l'avait jouée, en aurait vu 34 ; les
tests courts, pages comprises (``-m court``, ``tests/conftest.py``), 43 avec le
filet, pour deux fois moins de calcul (feuille de route, action 135).

Un échec arrête l'envoi, sauf trois, que GitHub règle ou montre lui-même :

- le test compare un fichier que GitHub refait après l'envoi — une page toute
  faite, un témoin, le tableau de bord —, que la session n'est pas tenue de
  refaire : rejoué seul, il l'a ouvert (:func:`_ecouter`) ;
- le test est déjà rouge sur `main`, au dernier verdict de la suite ;
- rejoué seul, il passe.

Les tests courts répondent du changement de la session : passés une fois, ils ne
se rejouent pas quand `main` avance et que l'envoi se relance. Au-delà de
:data:`SECONDES`, ils s'arrêtent, et seul ce qu'ils ont déjà trouvé compte :
GitHub joue tout.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

#: Ce dont un changement déplace un résultat ou une page.
CALCUL_ET_PAGES = ("src", "data", "proposition/data", "moteur", ":(exclude)*.md")
#: Ce que GitHub refait, d'après ``.gitattributes`` : sans le paquet, dont la
#: session répond, ni ce que la suite lit pour se choisir.
FABRIQUES = (":(attr:-merge)", ":(attr:merge=cles)", ":(attr:merge=ensembles)",
             ":(exclude)moteur/donnees.json", ":(exclude).github")
#: Le hook de fin de tour a dix minutes pour tout l'envoi : six pour jouer, deux
#: pour trier les échecs, par paquets ; le premier où l'un compte arrête le tri.
SECONDES = float(os.environ.get("TESTS_COURTS_SECONDES", 360))
TRI = float(os.environ.get("TESTS_COURTS_TRI", 120))
PAQUET = 8
LU = "fichier que GitHub refait, ouvert : "


def _git(*arguments: str, entree: str | None = None) -> str:
    return subprocess.run(["git", *arguments], input=entree, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def _changement() -> str:
    """L'identité de ce que la session envoie, que son rebasage ne change pas."""
    return _git("patch-id", "--stable", entree=_git("diff", "origin/main..HEAD")).split(" ")[0]


def _deja_rouges() -> set[str]:
    """Les tests que le dernier verdict de la suite a trouvés rouges sur `main`."""
    return set(re.findall(r'"(?:FAILED|ERROR) (tests/[^\s"\[]+)',
                          _git("show", "origin/main:.github/etat_suite.yaml")))


def _arreter(seance: subprocess.Popen) -> None:
    """Arrête pytest comme au clavier, pour qu'il range les échecs déjà vus, puis
    ce qui reste de ses processus et de leurs node."""
    groupe = hasattr(os, "killpg")
    if groupe:
        seance.send_signal(signal.SIGINT)
        with contextlib.suppress(subprocess.TimeoutExpired):
            seance.communicate(timeout=20)
        with contextlib.suppress(ProcessLookupError):
            os.killpg(seance.pid, signal.SIGKILL)
    seance.kill()
    seance.communicate()


def _jouer() -> tuple[int | None, list[str], str]:
    """Les tests courts, hors de ceux que le filet joue au même moment : l'issue
    de pytest, ou rien s'ils n'ont pas fini à temps, les échecs, la sortie."""
    filet = Path("tests/filet_avant_envoi.txt")
    lots = re.sub(r"#.*", "", filet.read_text(encoding="utf-8")).split() if filet.exists() else []
    with tempfile.TemporaryDirectory() as cache:
        seance = subprocess.Popen(
            [sys.executable, "-m", "pytest", "-q", "-m", "court", "-o", f"cache_dir={cache}",
             *(f"--deselect={test}" for test in lots)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            errors="replace", start_new_session=True)
        try:
            sortie = seance.communicate(timeout=SECONDES)[0]
            issue = seance.returncode
        except subprocess.TimeoutExpired:
            _arreter(seance)
            issue, sortie = None, ""
        try:
            echecs = json.loads((Path(cache) / "v/cache/lastfailed").read_text(encoding="utf-8"))
        except OSError:
            echecs = {}
    return issue, list(echecs), sortie


def _ecouter(tests: list[str]) -> int:
    """Joue ces tests ici, et dit quels fichiers que GitHub refait ils ouvrent."""
    refaits = {os.path.abspath(nom): nom
               for nom in _git("ls-files", "-z", "--", *FABRIQUES).split("\0") if nom}
    ouverts = set()

    def noter(evenement, arguments):
        if evenement == "open" and isinstance(arguments[0], str):
            ouverts.add(refaits.get(os.path.abspath(arguments[0])))

    sys.addaudithook(noter)
    sys.path[0] = os.getcwd()            # comme `python -m pytest`
    import pytest

    issue = pytest.main(["-q", "-m", "court", "-p", "no:cacheprovider", *tests])
    for nom in sorted(ouverts - {None}):
        print(LU + nom)
    return issue


def _rejouer(tests: list[str]) -> tuple[int, str, list[str]]:
    """Un test et ses cas en échec, rejoués seuls : l'issue, la première raison,
    les fichiers que GitHub refait et qu'il a ouverts."""
    issue = subprocess.run(
        [sys.executable, __file__, "--seuls", *tests], capture_output=True, text=True,
        encoding="utf-8", errors="replace", env={**os.environ, "PYTEST_SANS_XDIST": "1"})
    lignes = issue.stdout.splitlines()
    raison = next((l[1:].strip() for l in lignes if l.startswith("E  ")), "")
    return issue.returncode, raison, [l.removeprefix(LU) for l in lignes if l.startswith(LU)]


def _trier(echecs: list[str]) -> bool:
    """Dit chaque échec, et s'il en est un qui arrête l'envoi."""
    par_test: dict[str, list[str]] = {}
    for cas in echecs:
        par_test.setdefault(cas.split("[")[0], []).append(cas)
    rouges = _deja_rouges()
    for test in sorted(par_test.keys() & rouges):
        print(f"déjà rouge sur main : {test}")
    reste = sorted(par_test.keys() - rouges)
    fin = time.monotonic() + TRI
    while reste:
        if time.monotonic() >= fin:
            print(f"{len(reste)} tests courts en échec, non triés : GitHub joue tout")
            return False
        paquet, reste = reste[:PAQUET], reste[PAQUET:]
        with ThreadPoolExecutor(os.cpu_count()) as fils:
            issues = list(fils.map(lambda test: _rejouer(par_test[test][:3]), paquet))
        arrete = False
        for test, (issue, raison, refaits) in zip(paquet, issues):
            if issue == 0:
                print(f"passe, rejoué seul : {test}")
            elif refaits:
                print(f"compare ce que GitHub refait ({', '.join(refaits)}) : {test}")
            else:
                print(f"FAILED {par_test[test][0]} - {raison}")
                arrete = True
        if arrete:
            if reste:
                print(f"ERROR et {len(reste)} autres tests courts en échec, non triés")
            return True
    return False


def main() -> int:
    if not _git("diff", "--name-only", "origin/main..HEAD", "--", *CALCUL_ET_PAGES):
        return 0
    passes = Path(_git("rev-parse", "--git-common-dir").strip()) / "tests_courts"
    deja = passes.read_text(encoding="utf-8").split() if passes.exists() else []
    changement = _changement()
    if changement in deja:
        return 0
    issue, echecs, sortie = _jouer()
    if issue is None:
        print(f"les tests courts n'ont pas fini en {SECONDES:.0f} secondes : "
              "GitHub joue les autres")
    if echecs and _trier(echecs):
        return 1
    if not echecs and issue not in (None, 0, 5):    # 5 : aucun test à jouer
        print("ERROR les tests courts n'ont pas tourné : "
              + " ".join(sortie.split("\n")[-6:]))
        return 1
    if issue is not None:
        passes.write_text("\n".join([*deja[-19:], changement]) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(_ecouter(sys.argv[2:]) if sys.argv[1:2] == ["--seuls"] else main())
