"""L'outillage qui accélère un changement de résultats (feuille de route, action
135) : le script qui régénère tout, celui qui résume ce que les témoins ont
bougé, la mémoire des calculs lourds et le précalcul des chiffres ancrés.
Aucun de ces tests ne lance un calcul du modèle : le premier script se lit dans
sa table d'étapes et s'exerce sur des étapes simulées, le second sur des
témoins écrits pour l'occasion, la mémoire et le précalcul sur des calculs
factices qui se comptent."""

from __future__ import annotations

import functools
import gzip
import json
import multiprocessing
import os
import pickle
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import pytest

from retraite_notionnelle import memoire

#: La vraie, que ``memoire_isolee`` remplace pour les calculs factices.
_CODE_HORS_DU_MODELE = memoire._code_hors_du_modele

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "proposition" / "scripts"))
sys.path.insert(0, str(RACINE / "scripts"))

import notes_lighthouse as lighthouse  # noqa: E402
import mesures_prose  # noqa: E402
import regenerer  # noqa: E402
import resumer_temoins  # noqa: E402
import verifier_prose  # noqa: E402

# -- la régénération -----------------------------------------------------------


def test_chaque_fichier_fabrique_a_son_etape():
    """Les fichiers que ``.gitattributes`` déclare fabriqués — ceux qui ne se
    fusionnent pas et se relancent — ont chacun l'étape qui les écrit : la
    liste et le script ne peuvent pas diverger. Le verdict de la suite, que
    GitHub écrit après elle, a pour étape ``scripts/publier_fabrique.sh``."""
    fabriques = [ligne.split()[0]
                 for ligne in (RACINE / ".gitattributes").read_text(encoding="utf-8")
                 .splitlines()
                 if ligne.strip() and not ligne.startswith("#")
                 and ligne.split()[-1] == "-merge"]
    ecrits = " ".join(etape.ecrit for etape in regenerer.etapes())
    ecrits += (RACINE / "scripts" / "publier_fabrique.sh").read_text(encoding="utf-8")
    assert fabriques
    assert [f for f in fabriques if f not in ecrits] == []


@pytest.mark.parametrize("identifiant", ["suite", "garde"])
def test_une_suite_rouge_n_est_pas_publiee_verte(tmp_path, identifiant):
    """L'étape de la suite passe la sortie de pytest dans ``tee``. Sous le
    ``bash -e`` que GitHub prend quand l'étape ne nomme pas son shell, l'issue
    du tube est celle de ``tee`` : le 7 octobre 2026, onze courses rouges ont
    été publiées vertes. L'étape se joue ici sous le shell que GitHub lui
    donnerait, pytest remplacé par un échec, et doit échouer ; de même la
    garde des présomptions (action 135, levier 2). Chacune, dans son travail,
    laisse son issue et sa durée au travail qui publie (``issue.txt``), même
    en échec, et l'arbre qu'elle a joué."""
    import yaml

    flux = yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                          .read_text(encoding="utf-8"))
    etape = next(e for e in flux["jobs"][identifiant]["steps"] if e.get("id") == identifiant)
    # Les shells de GitHub : `shell: bash` est `bash --noprofile --norc -eo
    # pipefail {0}` ; sans `shell`, c'est `bash -e {0}`.
    shell = (["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c"]
             if etape.get("shell") == "bash" else ["bash", "-e", "-c"])
    script = etape["run"].replace("python -m pytest", "false")
    assert script != etape["run"], "l'étape ne lance plus `python -m pytest`"
    (tmp_path / "arbre").write_text("a1\n", encoding="utf-8")
    issue = subprocess.run([*shell, script], capture_output=True,
                           env={**os.environ, "RUNNER_TEMP": str(tmp_path),
                                "TRANCHE": "1", "TRANCHES": "2"})
    assert issue.returncode != 0
    dossier = tmp_path / ("tranche" if identifiant == "suite" else "garde")
    code, secondes = (dossier / "issue.txt").read_text(encoding="utf-8").split()
    assert code == "1" and int(secondes) >= 0
    assert (dossier / "arbre").read_text(encoding="utf-8") == "a1\n"
    reussie = subprocess.run([*shell, etape["run"].replace("python -m pytest", "true")],
                             capture_output=True,
                             env={**os.environ, "RUNNER_TEMP": str(tmp_path),
                                  "TRANCHE": "1", "TRANCHES": "2"})
    assert reussie.returncode == 0
    assert (dossier / "issue.txt").read_text(encoding="utf-8").split()[0] == "0"


def test_la_garde_rejoue_les_tests_rapides_sous_d_autres_presomptions():
    """La garde de l'action 135, levier 2 : à côté de la suite complète, sur
    des machines à elle, les tests rapides sous les présomptions décalées, et
    son issue passée au script qui écrit le verdict. Sur une seule machine,
    elle finissait la dernière, le 28 décembre 2026, dix minutes, et sur deux,
    encore, le 30 : elle se joue en trois tranches, comme la suite, partagées
    sur ce que chacune relève."""
    import yaml

    from conftest import PRESOMPTIONS_DECALEES

    flux = yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                          .read_text(encoding="utf-8"))
    travaux = flux["jobs"]
    garde = next(e for e in travaux["garde"]["steps"] if e.get("id") == "garde")
    assert (f'{PRESOMPTIONS_DECALEES}=1 python -m pytest -m rapide '
            '--tranche "$TRANCHE/$TRANCHES_DE_LA_GARDE"') in garde["run"]
    assert '--junitxml="$RUNNER_TEMP/garde/durees.xml"' in garde["run"]
    assert garde["env"] == {"TRANCHE": "${{ matrix.tranche }}"}
    assert travaux["garde_de_front"]["steps"] == travaux["garde"]["steps"]
    tranches = int(flux["env"]["TRANCHES_DE_LA_GARDE"])
    assert tranches >= 3
    assert travaux["garde"]["strategy"] == {
        "fail-fast": False, "matrix": {"tranche": list(range(1, tranches + 1))}}
    assert next(e for e in travaux["garde"]["steps"]
                if e.get("uses", "").startswith("actions/upload-artifact@")
                )["with"]["name"] == "${{ env.PREFIXE }}garde-${{ matrix.tranche }}"
    assert {"garde", "garde_de_front"} <= set(travaux["publier"]["needs"])
    publier = next(e for e in travaux["publier"]["steps"]
                   if "publier_fabrique.sh" in e.get("run", ""))
    assert publier["env"]["GARDE"] == "${{ steps.course.outputs.garde }}"


def _publier(tmp_path, garde: str, sortie: str, suite: str = "success",
             branche: str = "main", bouge: bool | str = False,
             durees: str | None = None, refait: bool = False,
             durees_suite: Path | None = None,
             releve: Path | None = None) -> tuple[dict, str]:
    """Joue ``publier_fabrique.sh`` dans un dépôt jetable qui pousse sur un
    dépôt nu : le verdict qu'il écrit, et le titre de son commit. Ce qu'il
    rend à GitHub (``GITHUB_OUTPUT``) s'écrit dans ``tmp_path / "sortie_github"`` ;
    ``bouge`` fait avancer la branche pendant la course, d'un fichier ``b``
    qu'une session envoie, ou, s'il vaut ``"verdict"``, du seul verdict d'une
    autre course. ``refait`` : la course a refait le fichier ``a`` ; ``durees``,
    ce que ses étapes ont duré (``DUREES``) ; ``durees_suite``, le tableau des
    durées de ses tests (``DUREES_SUITE``) ; ``releve``, ce que la fabrique
    a relevé des témoins qui bougent (``BOUGE``)."""
    import yaml

    nu, depot = tmp_path / "origine.git", tmp_path / "depot"
    tmp_path.mkdir(exist_ok=True)
    identite = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    env = {**os.environ, **identite}

    def git(*arguments, cwd=depot):
        subprocess.run(["git", *arguments], cwd=cwd, env=env, check=True,
                       capture_output=True)

    git("init", "-q", "--bare", "-b", "main", str(nu), cwd=tmp_path)
    git("clone", "-q", str(nu), str(depot), cwd=tmp_path)
    # Suivi comme dans le dépôt, `.github` survit au nettoyage d'une suite rouge.
    (depot / ".github").mkdir()
    (depot / ".github" / "flux.yml").write_text("", encoding="utf-8")
    (depot / "a").write_text("a", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "a")
    git("push", "-q", "origin", f"HEAD:{branche}")
    if bouge:
        autre = tmp_path / "autre"
        git("clone", "-q", "-b", branche, str(nu), str(autre), cwd=tmp_path)
        if bouge == "verdict":
            (autre / ".github" / "etat_suite.yaml").write_text("etat: vert\n", encoding="utf-8")
            (autre / ".github" / "verdicts.tsv").write_text(
                "2026-01-01T00:00:00Z\t0000000\tvert\tvert\n", encoding="utf-8")
        else:
            (autre / "b").write_text("b", encoding="utf-8")
        git("add", "-A", cwd=autre)
        git("commit", "-q", "-m", "b", cwd=autre)
        git("push", "-q", "origin", f"HEAD:{branche}", cwd=autre)
    if refait:
        (depot / "a").write_text("refait", encoding="utf-8")
    (tmp_path / "suite.txt").write_text("1 passed\n", encoding="utf-8")
    (tmp_path / "garde.txt").write_text(sortie, encoding="utf-8")
    (tmp_path / "sortie_github").write_text("", encoding="utf-8")
    subprocess.run(["bash", str(RACINE / "scripts" / "publier_fabrique.sh")], cwd=depot,
                   check=True, capture_output=True, env={
                       **env, "GITHUB_REF_NAME": branche, "FABRICATION": "success",
                       "SUITE": suite, "SORTIE_SUITE": str(tmp_path / "suite.txt"),
                       "GARDE": garde, "SORTIE_GARDE": str(tmp_path / "garde.txt"),
                       "GITHUB_OUTPUT": str(tmp_path / "sortie_github"),
                       **({"DUREES": durees} if durees else {}),
                       **({"DUREES_SUITE": str(durees_suite)} if durees_suite else {}),
                       **({"BOUGE": str(releve)} if releve else {})})
    verdict = yaml.safe_load((depot / ".github" / "etat_suite.yaml").read_text(encoding="utf-8"))
    titre = subprocess.run(["git", "log", "-1", "--format=%s", branche], cwd=nu,
                           capture_output=True, text=True, check=True).stdout.strip()
    return verdict, titre


def test_une_garde_rouge_s_ecrit_a_part_du_verdict_de_la_suite(tmp_path):
    """Une garde rouge laisse la suite verte, et ses fichiers publiés, mais
    s'écrit au verdict avec les tests qui ont échoué, que le hook de
    démarrage affiche."""
    verdict, titre = _publier(tmp_path, "failure",
                              "FAILED tests/test_x.py::test_y - assert 1\n")
    assert verdict["etat"] == "vert" and verdict["presomptions"] == "rouge"
    assert verdict["presomptions_echecs"] == ["FAILED tests/test_x.py::test_y - assert 1"]
    assert "garde des présomptions ROUGE" in titre
    verdict, titre = _publier(tmp_path / "verte", "success", "1 passed\n")
    assert verdict["presomptions"] == "vert" and "ROUGE" not in titre


def _publie(tmp_path, chemin: str, branche: str = "main") -> str:
    """Un fichier tel que la branche du dépôt nu le porte après la course."""
    return subprocess.run(["git", "show", f"{branche}:{chemin}"], cwd=tmp_path / "origine.git",
                          capture_output=True, text=True, check=True).stdout


@pytest.mark.parametrize("suite, etat", [("success", "vert"), ("failure", "rouge")])
def test_un_verdict_se_publie_meme_quand_main_a_bouge(tmp_path, suite, etat):
    """Le 14 novembre 2026, deux sessions envoyaient tous les quarts d'heure
    et la course durait de 33 à 47 minutes : ``main`` bougeait pendant chaque
    course, et de 12 h 12 à 16 h 40 aucun verdict n'a été publié, dont deux
    rouges (action 135). Un verdict tient à ses sources : il se publie seul,
    sur la tête qui l'a dépassé, sans les fichiers refaits, qui ne valent que
    pour l'arbre de la course, et sans rien retirer de ce que la session a
    envoyé."""
    import yaml

    _, titre = _publier(tmp_path, "success", "1 passed\n", suite=suite, bouge=True,
                        refait=True)
    verdict = yaml.safe_load(_publie(tmp_path, ".github/etat_suite.yaml"))
    sources = subprocess.run(["git", "rev-parse", "main~2"], cwd=tmp_path / "origine.git",
                             capture_output=True, text=True, check=True).stdout.strip()
    assert (verdict["etat"], verdict["sources"]) == (etat, sources)
    assert _publie(tmp_path, "a") == "a" and _publie(tmp_path, "b") == "b"
    assert sources[:7] in titre and "dépassée" in titre
    assert ("ROUGE" in titre) == (etat == "rouge")
    (ligne,) = _publie(tmp_path, ".github/verdicts.tsv").splitlines()
    assert ligne.split("\t")[1:3] == [sources[:7], etat]


def test_le_verdict_d_une_autre_course_ne_fait_pas_bouger_main(tmp_path):
    """Un verdict publié seul avance ``main`` sans en changer une source : la
    course qu'il dépasse publie quand même ses fichiers refaits et son site,
    sur ce verdict, et le journal garde les deux lignes. Sans quoi chaque
    verdict retiendrait les fichiers de la course suivante."""
    import yaml

    _, titre = _publier(tmp_path, "success", "1 passed\n", bouge="verdict", refait=True)
    assert _publie(tmp_path, "a") == "refait" and "1 fichier(s) refait(s)" in titre
    verdict = yaml.safe_load(_publie(tmp_path, ".github/etat_suite.yaml"))
    sources = subprocess.run(["git", "rev-parse", "main~2"], cwd=tmp_path / "origine.git",
                             capture_output=True, text=True, check=True).stdout.strip()
    assert (verdict["etat"], verdict["sources"]) == ("vert", sources)
    journal = _publie(tmp_path, ".github/verdicts.tsv").splitlines()
    assert [l.split("\t")[1] for l in journal] == ["0000000", sources[:7]]
    assert "en_ligne=oui" in (tmp_path / "sortie_github").read_text(encoding="utf-8").splitlines()


def test_le_verdict_dit_ce_que_chaque_etape_a_dure(tmp_path):
    """La course sans mémoire est passée de 30 à 47 minutes entre le 12 et le
    14 novembre 2026 sans que rien le montre (action 135) : le verdict porte
    la durée de chaque étape, en secondes, telle que la course la lui passe
    (``DUREES``). Sans elle, il n'en dit rien."""
    verdict, _ = _publier(tmp_path, "success", "1 passed\n",
                          durees="fabrique=470 suite=2162 garde=175")
    assert verdict["durees"] == {"fabrique": 470, "suite": 2162, "garde": 175}
    verdict, _ = _publier(tmp_path / "sans", "success", "1 passed\n")
    assert "durees" not in verdict


def test_le_verdict_porte_ce_que_la_fabrique_a_bouge(tmp_path):
    """Ce que la fabrique a relevé des témoins (``resumer_temoins.py
    --verdict``, passé par ``BOUGE``) s'écrit au verdict tel quel ; sans lui,
    le verdict n'en dit rien. La fabrique le relève après avoir passé la main,
    sans que son échec n'arrête la course."""
    bouge = tmp_path / "bouge.yaml"
    tmp_path.mkdir(exist_ok=True)
    bouge.write_text('bouge:\n  temoins: 2 sur 3\n  plus_grand_ecart: "b, scénario 6 : '
                     '800 € → 720 € par an (−10,00 %)"\n', encoding="utf-8")
    verdict, _ = _publier(tmp_path / "avec", "success", "1 passed\n", releve=bouge)
    assert verdict["bouge"] == {
        "temoins": "2 sur 3",
        "plus_grand_ecart": "b, scénario 6 : 800 € → 720 € par an (−10,00 %)"}
    verdict, _ = _publier(tmp_path / "sans", "success", "1 passed\n")
    assert "bouge" not in verdict
    flux = _flux_des_tests()["jobs"]
    etapes = flux["fabrique"]["steps"]
    rang = next(i for i, e in enumerate(etapes) if e.get("id") == "passer")
    releve = etapes[rang + 1]
    assert releve["if"] == "steps.fabriquer.outcome == 'success'"
    assert releve["continue-on-error"] is True
    # Depuis le dernier main que la course a publié, et non depuis l'envoi,
    # qui porte souvent ses propres témoins refaits : la course du 3 décembre
    # 2026 sur a1bd120 disait « 0 sur 966 » d'un envoi qui en bougeait.
    assert ('python scripts/resumer_temoins.py --verdict --depuis "$depuis" > '
            '"$RUNNER_TEMP/fabrique/bouge.yaml"') in releve["run"]
    assert ("--author='github-actions\\[bot\\]' --grep='^Fabriqué par GitHub'"
            in releve["run"])
    (depart,) = [e for e in etapes if e.get("uses", "").startswith("actions/checkout@")]
    assert depart["with"]["fetch-depth"] == 200
    publier = next(e for e in flux["publier"]["steps"]
                   if "publier_fabrique.sh" in e.get("run", ""))
    assert publier["env"]["BOUGE"] == "${{ runner.temp }}/fabrique/bouge.yaml"


def test_les_durees_de_la_suite_se_relevent_par_fichier(tmp_path):
    """Rien ne disait où passaient les trente-six minutes de la suite (action
    135). Chaque tranche de la course écrit ses durées, test par test
    (``--junitxml``) ; ``durees_suite.py`` les somme par fichier de tests, sur
    toutes les tranches, en secondes entières, le fichier d'une classe étant
    celui de son module. Posé à la main : 1,4 + 2,2 + 0,3 = 3,9 s pour
    ``test_a.py``, sur deux tranches ; 0,3 s pour ``test_c.py``, qui ne
    s'écrit pas, pesant moins d'une seconde."""
    import durees_suite

    (tmp_path / "1.xml").write_text(
        '<testsuites><testsuite name="pytest">'
        '<testcase classname="tests.test_a" name="test_x" time="1.4"/>'
        '<testcase classname="tests.test_a.TestB" name="test_y[1/2]" time="2.2">'
        '<failure message="m">t</failure></testcase>'
        '<testcase classname="tests.test_c" name="test_z" time="0.3"/>'
        '</testsuite></testsuites>', encoding="utf-8")
    (tmp_path / "2.xml").write_text(
        '<testsuites><testsuite name="pytest">'
        '<testcase classname="tests.test_a" name="test_w" time="0.3"/>'
        '<testcase classname="tests.sous.test_d.TestE.TestF" name="test_v" time="61.5"/>'
        '</testsuite></testsuites>', encoding="utf-8")
    durees = durees_suite.par_fichier([tmp_path / "1.xml", tmp_path / "2.xml"])
    assert durees == pytest.approx({"tests/test_a.py": 3.9, "tests/test_c.py": 0.3,
                                    "tests/sous/test_d.py": 61.5})
    texte = durees_suite.tableau(durees)
    assert [l for l in texte.splitlines() if not l.startswith("#")] == [
        "tests/sous/test_d.py\t62\t62", "tests/test_a.py\t4\t4"]
    # Le greffon qui découpe la suite en tranches relit ce qui s'écrit ici.
    from retraite_notionnelle import pytest_parallele

    assert pytest_parallele.lire_durees(texte) == {"tests/sous/test_d.py": (62.0, 62.0),
                                                   "tests/test_a.py": (4.0, 4.0)}
    # Une course ne mesure qu'une des deux colonnes : l'autre reste, et un
    # fichier que la suite ne joue plus s'en va.
    avant = texte + "tests/test_parti.py\t9\t9\n"
    apres = durees_suite.tableau({"tests/test_a.py": 1.2, "tests/sous/test_d.py": 0.2},
                                 avant, avec_memoire=True)
    assert [l for l in apres.splitlines() if not l.startswith("#")] == [
        "tests/sous/test_d.py\t62\t0", "tests/test_a.py\t4\t1"]
    # La garde des présomptions a sa mesure, la troisième ; une course qui ne
    # l'a pas prise la garde, et un fichier qu'elle ne joue plus la perd.
    mesuree = durees_suite.tableau({"tests/test_a.py": 1.2, "tests/sous/test_d.py": 0.2},
                                   avant, avec_memoire=True, garde={"tests/test_a.py": 2.6})
    assert [l for l in mesuree.splitlines() if not l.startswith("#")] == [
        "tests/sous/test_d.py\t62\t0", "tests/test_a.py\t4\t1\t3"]
    for garde, attendu in ((None, "tests/test_a.py\t5\t1\t3"), ({}, "tests/test_a.py\t5\t1")):
        assert durees_suite.tableau({"tests/test_a.py": 5.1}, mesuree,
                                    garde=garde).splitlines()[-1] == attendu


@pytest.mark.parametrize("bouge", [False, True, "verdict"])
def test_les_durees_de_la_suite_se_publient_avec_le_verdict(tmp_path, bouge):
    """Le tableau des durées (``DUREES_SUITE``) est une mesure de la course,
    comme son verdict : il se publie avec lui, que ``main`` ait bougé ou non,
    sans compter parmi les fichiers refaits ni faire bouger ``main`` pour la
    course suivante. Une course qui n'en passe pas — elle a repris la mémoire
    des calculs, et ses durées ne disent rien de la suite sans elle — laisse
    celui qui est là."""
    durees = tmp_path / "durees.tsv"
    tmp_path.mkdir(exist_ok=True)
    durees.write_text("tests/test_a.py\t4\n", encoding="utf-8")
    _, titre = _publier(tmp_path, "success", "1 passed\n", bouge=bouge, durees_suite=durees)
    assert _publie(tmp_path, ".github/durees_suite.tsv") == "tests/test_a.py\t4\n"
    assert "ROUGE" not in titre and ("0 fichier(s) refait(s)" in titre) == (bouge is not True)
    _publier(tmp_path / "sans", "success", "1 passed\n", bouge=bouge)
    assert subprocess.run(["git", "cat-file", "-e", "main:.github/durees_suite.tsv"],
                          cwd=tmp_path / "sans" / "origine.git",
                          capture_output=True).returncode != 0


def _course(dossier: Path, tranches: dict[int, tuple[str, str]], garde: dict[int, str]) -> Path:
    """Ce que les travaux d'une course laissent au dernier : par tranche, son
    issue et sa durée (``issue.txt``), sa sortie et ses durées, test par test ;
    de même chaque tranche de la garde ; et chacune, l'arbre qu'elle a joué,
    celui de la fabrique."""
    (dossier.parent / "fabrique").mkdir(exist_ok=True)
    (dossier.parent / "fabrique" / "arbre").write_text("a1\n", encoding="utf-8")
    for rang, (issue, sortie) in tranches.items():
        tranche = dossier / f"tranche-{rang}"
        tranche.mkdir(parents=True)
        (tranche / "arbre").write_text("a1\n", encoding="utf-8")
        (tranche / "issue.txt").write_text(issue + "\n", encoding="utf-8")
        (tranche / "suite.txt").write_text(sortie, encoding="utf-8")
        (tranche / "durees.xml").write_text(
            f'<testsuites><testsuite><testcase classname="tests.test_{rang}" name="t" '
            f'time="{rang}.4"/><testcase classname="tests.test_commun" name="t{rang}" '
            'time="1.5"/></testsuite></testsuites>', encoding="utf-8")
    for rang, issue in garde.items():
        tranche = dossier / f"garde-{rang}"
        tranche.mkdir(parents=True)
        (tranche / "arbre").write_text("a1\n", encoding="utf-8")
        (tranche / "issue.txt").write_text(issue + "\n", encoding="utf-8")
        (tranche / "garde.txt").write_text(f"{rang} passed\n", encoding="utf-8")
        (tranche / "durees.xml").write_text(
            f'<testsuites><testsuite><testcase classname="tests.test_{rang}" name="t" '
            f'time="{rang}0.4"/></testsuite></testsuites>', encoding="utf-8")
    return dossier


def test_la_course_se_rassemble_de_ses_tranches(tmp_path):
    """La course joue la suite en tranches, sur autant de machines, et la
    garde de même (action 135) : le dernier travail en tire ce que
    ``publier_fabrique.sh`` attend. Chacune n'est verte que si chaque tranche
    l'est ; sa sortie est celle de toutes, dans l'ordre ; elle a duré ce qu'a
    duré la plus longue. Posé à la main : 300 et 560 secondes, donc 560."""
    import rassembler_course

    dossier = _course(tmp_path / "rouge", {1: ("0 300", "1 passed\n"),
                                           2: ("1 560", "FAILED tests/x.py::y - z\n")},
                      {1: "0 100", 2: "0 80"})
    rendu = rassembler_course.rassembler(dossier, tranches=2, tranches_de_la_garde=2,
                                         fabrication="success", duree_fabrique="470", memoire="")
    assert rendu == {"suite": "failure", "garde": "success",
                     "durees": "fabrique=470 suite=560 tranche_1=300 tranche_2=560 garde=100",
                     "durees_suite": str(dossier / "durees.tsv")}
    assert (dossier / "suite.txt").read_text(encoding="utf-8") == (
        "1 passed\nFAILED tests/x.py::y - z\n")
    assert (dossier / "garde.txt").read_text(encoding="utf-8") == "1 passed\n2 passed\n"
    # 1,4 s et 2,4 s, et le fichier commun aux deux tranches, 1,5 + 1,5 s ; sous
    # les présomptions décalées, 10,4 et 20,4 s, si chaque tranche les a rendues.
    def lignes() -> list[str]:
        return [l for l in (dossier / "durees.tsv").read_text(encoding="utf-8").splitlines()
                if not l.startswith("#")]

    assert lignes() == ["tests/test_1.py\t1\t1\t10", "tests/test_2.py\t2\t2\t20",
                        "tests/test_commun.py\t3\t3"]
    (dossier / "garde-2" / "durees.xml").unlink()
    rassembler_course.rassembler(dossier, tranches=2, tranches_de_la_garde=2,
                                 fabrication="success", duree_fabrique="470", memoire="",
                                 avant="tests/test_1.py\t9\t9\t8\n")
    assert lignes() == ["tests/test_1.py\t1\t9\t8", "tests/test_2.py\t2\t2",
                        "tests/test_commun.py\t3\t3"]
    verte = _course(tmp_path / "verte", {1: ("0 300", "a\n"), 2: ("0 200", "b\n")},
                    {1: "0 80", 2: "1 90"})
    rendu = rassembler_course.rassembler(verte, tranches=2, tranches_de_la_garde=2,
                                         fabrication="success", duree_fabrique="80", memoire="")
    assert (rendu["suite"], rendu["garde"]) == ("success", "failure")


def test_une_tranche_qui_ne_rend_rien_rougit_la_suite(tmp_path):
    """Une machine perdue, un travail annulé : la tranche n'a pas laissé son
    issue, ses tests n'ont pas été joués, et la suite n'est pas verte ; le
    tableau des durées, incomplet, ne s'écrit pas. De même une tranche de la
    garde qui n'a rien rendu."""
    import rassembler_course

    dossier = _course(tmp_path / "course", {1: ("0 300", "1 passed\n")}, {2: "0 90"})
    rendu = rassembler_course.rassembler(dossier, tranches=2, tranches_de_la_garde=2,
                                         fabrication="success", duree_fabrique="470", memoire="")
    assert rendu == {"suite": "failure", "garde": "failure",
                     "durees": "fabrique=470 suite=300 tranche_1=300 garde=90",
                     "durees_suite": ""}
    assert "tranche 2 de la suite" in (dossier / "suite.txt").read_text(encoding="utf-8")
    assert "tranche 1 de la garde" in (dossier / "garde.txt").read_text(encoding="utf-8")
    assert not (dossier / "durees.tsv").exists()


def test_les_tests_longs_se_relevent_avec_les_durees(tmp_path):
    """Avant un envoi, une session joue tous les tests courts, ceux des pages
    compris (``-m court``, action 135) : la course dit lesquels sont longs, au
    bas du tableau des durées. Un test l'est dès qu'un de ses cas passe une
    seconde, et ne cesse de l'être que sous six dixièmes, d'une machine à
    l'autre les durées variant de moitié ; passé, il reste ce qu'il était.
    Une vague sans mémoire des calculs, où un test paie celui des autres, n'en
    dit rien."""
    import durees_suite
    from retraite_notionnelle import pytest_parallele

    (tmp_path / "1.xml").write_text(
        '<testsuites><testsuite name="pytest">'
        '<testcase classname="tests.test_a" name="test_court" time="0.9"/>'
        '<testcase classname="tests.test_a" name="test_entre[1/2]" time="0.1"/>'
        '<testcase classname="tests.test_a" name="test_entre[a::b]" time="1.1"/>'
        '<testcase classname="tests.test_a" name="test_reste" time="0.7"/>'
        '<testcase classname="tests.test_a" name="test_sort" time="0.5"/>'
        '<testcase classname="tests.test_a" name="test_passe" time="0.0"><skipped/></testcase>'
        '<testcase classname="tests.sous.test_d.TestE" name="test_v" time="61.5"/>'
        '</testsuite></testsuites>', encoding="utf-8")
    avant = "tests/test_a.py\t9\t9\n" + "".join(
        f"tests/test_a.py::{test}\n" for test in
        ("test_reste", "test_sort", "test_passe", "test_parti"))
    longs = durees_suite.tests_longs([tmp_path / "1.xml"], avant)
    assert longs == ["tests/sous/test_d.py::TestE::test_v", "tests/test_a.py::test_entre",
                     "tests/test_a.py::test_passe", "tests/test_a.py::test_reste"]
    durees = durees_suite.par_fichier([tmp_path / "1.xml"])
    texte = durees_suite.tableau(durees, avant, avec_memoire=True, longs=longs)
    assert pytest_parallele.lire_longs(texte) == set(longs)
    assert pytest_parallele.lire_durees(texte) == {"tests/sous/test_d.py": (62.0, 62.0),
                                                   "tests/test_a.py": (9.0, 3.0)}
    sans_memoire = durees_suite.tableau(durees, texte)
    assert pytest_parallele.lire_longs(sans_memoire) == set(longs)


def test_une_tranche_qui_n_a_pas_joue_l_arbre_publie_rougit_la_suite(tmp_path):
    """Chaque tranche partie de front refait les petits chiffres de son côté :
    l'arbre qu'elle a joué doit être, à l'octet, celui que la fabrique rend et
    qui se publie. Un script qui ne rendrait pas partout la même chose, un
    artefact de la fabrique perdu en route, et personne ne l'a vérifié."""
    import rassembler_course

    def rassembler() -> dict[str, str]:
        return rassembler_course.rassembler(
            dossier, tranches=2, tranches_de_la_garde=2, fabrication="success",
            duree_fabrique="80", memoire="")

    dossier = _course(tmp_path / "course", {1: ("0 30", "a\n"), 2: ("0 20", "b\n")},
                      {1: "0 9", 2: "0 8"})
    assert (rassembler()["suite"], rassembler()["garde"]) == ("success", "success")
    (dossier / "tranche-2" / "arbre").write_text("a2\n", encoding="utf-8")
    (dossier / "garde-1" / "arbre").unlink()
    rendu = rassembler()
    assert (rendu["suite"], rendu["garde"]) == ("failure", "failure")
    assert "tranche_2=20" in rendu["durees"]
    assert (dossier / "suite.txt").read_text(encoding="utf-8") == (
        "a\nERROR la tranche 2 de la suite n'a pas joué l'arbre que la fabrique rend\nb\n")
    assert "ERROR la tranche 1 de la garde" in (dossier / "garde.txt").read_text(encoding="utf-8")
    (tmp_path / "fabrique" / "arbre").unlink()
    assert rassembler()["suite"] == "failure"


def test_une_course_partie_avec_sa_memoire_garde_les_durees_sans_elle(tmp_path):
    """Les tranches se pèsent sur les deux mesures : une course qui a repris la
    mémoire d'une autre écrit la sienne, et garde celle d'une course sans
    mémoire. Une fabrique en échec, elle, ne mesure rien."""
    import rassembler_course

    dossier = _course(tmp_path / "a", {1: ("0 30", "a\n"), 2: ("0 20", "b\n")},
                      {1: "0 9", 2: "0 9"})
    rendu = rassembler_course.rassembler(dossier, tranches=2, tranches_de_la_garde=2,
                                         fabrication="success", duree_fabrique="80",
                                         memoire="calculs-e1-yaml6-12",
                                         avant="tests/test_1.py\t50\t9\n")
    assert rendu["suite"] == "success"
    assert [l for l in Path(rendu["durees_suite"]).read_text(encoding="utf-8").splitlines()
            if not l.startswith("#")] == [
        "tests/test_1.py\t50\t1\t10", "tests/test_2.py\t2\t2\t20",
        "tests/test_commun.py\t3\t3", "tests/test_1.py::t", "tests/test_2.py::t",
        "tests/test_commun.py::t1", "tests/test_commun.py::t2"]
    rendu = rassembler_course.rassembler(tmp_path / "b", tranches=2, tranches_de_la_garde=2,
                                         fabrication="failure", duree_fabrique="12", memoire="")
    assert rendu == {"suite": "skipped", "garde": "skipped", "durees": "fabrique=12",
                     "durees_suite": ""}


def test_seule_la_vague_partie_de_front_dit_ce_que_dure_la_suite_sans_calculs(tmp_path):
    """La suite qui rejoue reprend les calculs de la fabrique et ceux de la vague
    partie de front : ses durées sont celles d'une suite qui a sa mémoire. Le
    28 décembre 2026, écrites dans l'autre colonne, elles donnaient 142 secondes
    à ``test_cout.py``, qui en tient 1 290 sans aucun calcul, et une machine sur
    huit a joué quinze minutes quand les autres finissaient en trois à neuf. Elle
    seule aussi dit quels tests sont longs : partie sans calculs, une vague fait
    payer à un test ceux de tous. La nuit, la suite n'a que ceux de la fabrique, et
    ne mesure ni l'un ni l'autre cas : en deux nuits, écrites « avec », ses durées
    ont porté ``test_web.py`` de 288 secondes à 1 048, et les tests longs, qu'un
    envoi ne joue pas, de 568 à 746."""
    import rassembler_course

    course = _course(tmp_path / "course", {1: ("0 30", "a\n"), 2: ("0 20", "b\n")},
                     {1: "0 9", 2: "0 9"})
    for tranche in _course(tmp_path / "front", {1: ("0 90", "a\n"), 2: ("1 80", "b\n")},
                           {}).glob("tranche-*"):
        durees = tranche / "durees.xml"
        durees.write_text(durees.read_text(encoding="utf-8").replace('time="', 'time="10'),
                          encoding="utf-8")
        tranche.rename(tranche.with_name(f"front-{tranche.name}"))

    def rassembler(rejouee: bool, avant: str = "") -> str:
        return rassembler_course.rassembler(
            course, tranches=2, tranches_de_la_garde=2, fabrication="success",
            duree_fabrique="80", memoire="", avant=avant, rejouee=rejouee)["durees_suite"]

    def tableau(rejouee: bool, avant: str = "") -> list[str]:
        return [l for l in Path(rassembler(rejouee, avant)).read_text(encoding="utf-8").splitlines()
                if not l.startswith("#")]

    # 101,4 et 102,4 s de front, et le fichier commun, 101,5 + 101,5 s.
    longs = ["tests/test_1.py::t", "tests/test_2.py::t", "tests/test_commun.py::t1",
             "tests/test_commun.py::t2"]
    assert tableau(rejouee=True) == [
        "tests/test_1.py\t101\t1\t10", "tests/test_2.py\t102\t2\t20",
        "tests/test_commun.py\t203\t3", *longs]
    # La nuit, rien n'est parti de front : le tableau publié reste.
    shutil.rmtree(tmp_path / "front")
    assert rassembler(rejouee=True, avant="tests/test_1.py\t50\t9\n") == ""
    # Partie sans calculs et seule à jouer, elle garde les tests longs d'avant.
    assert tableau(rejouee=False, avant="tests/test_a.py::t\n")[-2:] == [
        "tests/test_commun.py\t3\t3", "tests/test_a.py::t"]


# -- l'inscription des rédactions, chaque lundi (action 184, étape 4) -------------


def _inscrire(tmp_path, nouvelles: int = 2, devancee: bool = False,
              course: bool = False) -> tuple[Path, subprocess.CompletedProcess]:
    """Joue ``publier_inscription.sh`` dans un dépôt jetable, celui de la
    course, qui pousse sur un dépôt nu. L'inscription y est une commande de
    poche, qui ajoute ``nouvelles`` lignes à la liste et le dit comme
    ``textes.py --inscrire``. ``devancee`` : une session a poussé depuis que
    la course a pris son arbre ; ``course`` : une session pousse pendant la
    première inscription. Rend le dépôt nu et l'issue du script ; ce qu'il dit
    à GitHub s'écrit dans ``tmp_path / "sortie_github"``."""
    nu, depot, autre = tmp_path / "origine.git", tmp_path / "depot", tmp_path / "autre"
    identite = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    env = {**os.environ, **identite}

    def git(*arguments, cwd=depot):
        subprocess.run(["git", *arguments], cwd=cwd, env=env, check=True, capture_output=True)

    git("init", "-q", "--bare", "-b", "main", str(nu), cwd=tmp_path)
    git("clone", "-q", str(nu), str(depot), cwd=tmp_path)
    liste = Path("data") / "reference" / "textes" / "redactions.csv"
    (depot / liste).parent.mkdir(parents=True)
    (depot / liste).write_text("id\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "la liste")
    git("push", "-q", "origin", "HEAD:main")
    git("clone", "-q", str(nu), str(autre), cwd=tmp_path)
    # L'identité de la session est dite au commit : jouée pendant la course,
    # elle n'a ni celle du test ni, sur le coureur de GitHub, de réglage global.
    pousser = (f"cd {autre} && echo s >> session && git add -A && "
               "git -c user.name=s -c user.email=s@example.invalid "
               "commit -q -m 'une session' && git push -q origin HEAD:main")
    if devancee:
        subprocess.run(["bash", "-c", pousser], env=env, check=True, capture_output=True)
    commande = tmp_path / "inscrire.sh"
    commande.write_text(
        "set -e\n"
        + (f"[ -e {tmp_path}/deja ] || ( {pousser} ) >/dev/null 2>&1\ntouch {tmp_path}/deja\n"
           if course else "")
        + "".join(f"echo LEGIARTI{n} >> {liste}\n" for n in range(nouvelles))
        + "echo ailleurs > hors_de_la_liste\n"
        + f"echo \"{nouvelles} rédactions nouvelles inscrites « à examiner », 0 dont les "
          "dates ont changé ; index lu : de poche\"\n", encoding="utf-8")
    (tmp_path / "sortie_github").write_text("", encoding="utf-8")
    issue = subprocess.run(
        ["bash", str(RACINE / "scripts" / "publier_inscription.sh"), "bash", str(commande)],
        cwd=depot, capture_output=True, text=True,
        # Sans l'identité du test : la course n'en a pas, le script pose celle du robot.
        env={**os.environ, "GITHUB_REF_NAME": "main", "COURSE": "https://example.invalid/course",
             "GITHUB_OUTPUT": str(tmp_path / "sortie_github")})
    return nu, issue


def _journal(nu: Path, format_: str, *arguments: str) -> list[str]:
    return subprocess.run(["git", "log", f"--format={format_}", *arguments, "main"], cwd=nu,
                          capture_output=True, text=True, check=True).stdout.split("\n")[:-1]


def test_github_inscrit_les_redactions_nouvelles_sur_le_dernier_main(tmp_path):
    """Chaque lundi, après la mise à jour de l'index, GitHub lance
    l'inscription et commite ce qu'elle écrit à la liste, et cela seul, sous
    l'identité noreply du robot, sur le dernier ``main`` : une session a pu
    pousser depuis que la course a pris son arbre. Le titre dit combien de
    rédactions entrent ; ``inscrit=oui`` fait lancer la suite complète."""
    nu, issue = _inscrire(tmp_path, nouvelles=2, devancee=True)
    assert issue.returncode == 0, issue.stderr
    assert _journal(nu, "%s") == [
        "Inscrit par GitHub : 2 rédaction(s) nouvelle(s) à la liste des textes",
        "une session", "la liste"]
    assert _journal(nu, "%an <%ae>", "-1") == [
        "github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com>"]
    assert _journal(nu, "", "-1", "--name-only") == ["data/reference/textes/redactions.csv"]
    assert "https://example.invalid/course" in "\n".join(_journal(nu, "%b", "-1"))
    assert (tmp_path / "sortie_github").read_text(encoding="utf-8") == "inscrit=oui\n"


def test_l_inscription_de_github_se_refait_quand_une_session_la_devance(tmp_path):
    """Une session pousse pendant l'inscription : la poussée de GitHub est
    refusée, jamais forcée. L'inscription, qui ne coûte que quelques secondes,
    se refait sur la nouvelle tête, et le commit de la session reste."""
    nu, issue = _inscrire(tmp_path, nouvelles=1, course=True)
    assert issue.returncode == 0, issue.stderr
    assert _journal(nu, "%s") == [
        "Inscrit par GitHub : 1 rédaction(s) nouvelle(s) à la liste des textes",
        "une session", "la liste"]
    liste = subprocess.run(["git", "show", "main:data/reference/textes/redactions.csv"],
                           cwd=nu, capture_output=True, text=True, check=True).stdout
    assert liste == "id\nLEGIARTI0\n", "inscrite une fois, sur la tête de la session"


def test_une_inscription_qui_n_ecrit_rien_ne_commite_rien(tmp_path):
    """Un lundi sans rédaction nouvelle ni date changée : aucun commit, et la
    suite complète n'est pas relancée."""
    nu, issue = _inscrire(tmp_path, nouvelles=0)
    assert issue.returncode == 0, issue.stderr
    assert _journal(nu, "%s") == ["la liste"]
    assert (tmp_path / "sortie_github").read_text(encoding="utf-8") == ""


def test_le_workflow_de_l_index_inscrit_puis_fait_juger_son_commit():
    """``index-dila.yml`` : pour LEGI seul, après la publication de l'index,
    le paquet s'installe, l'inscription se publie, et la suite complète est
    lancée sur ce commit — une poussée faite avec le jeton d'un workflow ne
    lance pas ``tests.yml``, un ``workflow_dispatch`` si, pourvu que le jeton
    ait ``actions: write``. ``tests.yml`` refait alors le tableau de bord et
    les chiffres ancrés, et juge."""
    import yaml

    flux = yaml.safe_load((RACINE / ".github" / "workflows" / "index-dila.yml")
                          .read_text(encoding="utf-8"))
    etapes = flux["jobs"]["index"]["steps"]
    rang = {nom: next(i for i, e in enumerate(etapes) if nom in e.get("run", ""))
            for nom in ("--publier", "pip install -e .", "publier_inscription.sh",
                        "gh workflow run tests.yml")}
    assert sorted(rang.values()) == list(rang.values()), rang
    installer, inscrire, juger = (etapes[rang[nom]] for nom in list(rang)[1:])
    assert installer["if"] == inscrire["if"] == "matrix.base == 'legi'"
    assert "bash scripts/publier_inscription.sh python scripts/textes.py --inscrire" \
        in inscrire["run"]
    assert inscrire["env"]["COURSE"].endswith("/actions/runs/${{ github.run_id }}")
    assert juger["if"] == f"steps.{inscrire['id']}.outputs.inscrit == 'oui'"
    assert '--ref "$GITHUB_REF_NAME"' in juger["run"] and juger["env"]["GH_TOKEN"]
    assert flux["permissions"] == {"contents": "write", "actions": "write"}
    tests = yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                           .read_text(encoding="utf-8"))
    # PyYAML lit la clé `on` comme le booléen vrai.
    assert "workflow_dispatch" in tests[True]



# -- la mémoire des calculs, d'une course à l'autre (action 135) -------------------


MODELE = "${{ steps.empreinte.outputs.modele }}"


def _etapes_de_la_course(travail: str = "fabrique") -> list[dict]:
    import yaml

    return yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                          .read_text(encoding="utf-8"))["jobs"][travail]["steps"]


def _memoire_de_la_course() -> dict:
    (etape,) = [e for e in _etapes_de_la_course()
                if e.get("uses", "").startswith("actions/cache")]
    return etape


def _reprise(gardees: list[str], etape: dict, modele: str, course: int) -> str | None:
    """La mémoire que GitHub rend à l'étape (``actions/cache``) : celle de sa
    clé, sinon la plus récente de celles dont la clé commence par l'une de ses
    ``restore-keys`` ; ``gardees`` va de la plus ancienne à la plus récente."""
    def rendre(texte: str) -> str:
        rendu = texte.replace(MODELE, modele).replace("${{ github.run_id }}", str(course))
        assert "${{" not in rendu, rendu
        return rendu

    cle = rendre(etape["with"]["key"])
    if cle in gardees:
        return cle
    for prefixe in rendre(etape["with"].get("restore-keys", "")).splitlines():
        for gardee in reversed(gardees):
            if gardee.startswith(prefixe):
                return gardee
    return None


def test_la_course_ne_reprend_que_la_memoire_de_son_modele():
    """La course de GitHub est le verdict du dépôt : la mémoire des calculs
    qu'elle reprend d'une course précédente (``actions/cache``) est celle du
    même modèle, à l'octet près, et d'aucun autre. Une source du modèle bouge,
    et la course part sans mémoire, comme avant. Elle ne reprend que les
    calculs gardés (``.cache/calculs``), jamais la mémoire de la fabrique
    (``.cache/fabrique.json``), qui lui ferait sauter des étapes."""
    etape = _memoire_de_la_course()
    assert etape["with"]["path"] == ".cache/calculs"
    cle = etape["with"]["key"]
    assert cle.startswith(f"calculs-{MODELE}-")
    assert all(prefixe.startswith(f"calculs-{MODELE}-")
               for prefixe in etape["with"]["restore-keys"].splitlines())
    # Deux courses sur le même modèle, puis une source bouge.
    gardees = [cle.replace(MODELE, "e1-yaml6").replace("${{ github.run_id }}", n)
               for n in ("1", "2")]
    assert _reprise(gardees, etape, "e1-yaml6", 3) == gardees[1]
    assert _reprise(gardees, etape, "e2-yaml6", 3) is None
    # La bibliothèque qui lit les données change de version : de même.
    assert _reprise(gardees, etape, "e1-yaml7", 3) is None
    # La fabrique la reprend ; le travail qui publie la garde, sous la même
    # clé, celle que la fabrique lui passe, et de toutes les machines.
    (garder,) = [e for e in _etapes_de_la_course("publier")
                 if e.get("uses", "").startswith("actions/cache")]
    assert etape["uses"].startswith("actions/cache/restore@")
    assert garder["uses"].startswith("actions/cache/save@")
    assert garder["with"] == {
        "path": ".cache/calculs",
        "key": cle.replace(MODELE, "${{ needs.fabrique.outputs.modele }}")}


def test_la_cle_de_la_memoire_de_la_course_est_l_empreinte_du_modele(tmp_path):
    """La clé tient à l'empreinte sous laquelle la mémoire garde elle-même ses
    calculs (``memoire.empreinte``, que les tests plus bas font suivre chaque
    source, Python et node), et à la version de PyYAML, seule dépendance des
    calculs. L'étape qui la calcule se joue ici sous le shell que GitHub lui
    donne : elle vient après l'installation du paquet, qu'elle importe, et
    avant la reprise ; si le calcul échoue, elle échoue, plutôt que de rendre
    une clé vide que toutes les courses partageraient."""
    import yaml

    from retraite_notionnelle import memoire

    etapes = _etapes_de_la_course()
    rang = {nom: next(i for i, e in enumerate(etapes) if critere(e)) for nom, critere in {
        "installer": lambda e: "pip install -e" in e.get("run", ""),
        "empreinte": lambda e: e.get("id") == "empreinte",
        "reprise": lambda e: e.get("uses", "").startswith("actions/cache"),
        "fabriquer": lambda e: e.get("id") == "fabriquer",
    }.items()}
    assert sorted(rang.values()) == list(rang.values()), rang
    etape = etapes[rang["empreinte"]]
    shell = (["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c"]
             if etape.get("shell") == "bash" else ["bash", "-e", "-c"])
    sortie = tmp_path / "sortie_github"
    sortie.write_text("", encoding="utf-8")
    environnement = {**os.environ, "GITHUB_OUTPUT": str(sortie)}
    subprocess.run([*shell, etape["run"]], check=True, capture_output=True,
                   cwd=RACINE, env=environnement)
    assert sortie.read_text(encoding="utf-8").splitlines() == [
        f"modele={memoire.empreinte()}-yaml{yaml.__version__}"]
    en_panne = etape["run"].replace("python ", "false ")
    assert en_panne != etape["run"]
    sortie.write_text("", encoding="utf-8")
    issue = subprocess.run([*shell, en_panne], capture_output=True, cwd=RACINE,
                           env=environnement)
    assert issue.returncode != 0 and sortie.read_text(encoding="utf-8") == ""


def test_une_course_lancee_a_la_main_part_sans_memoire():
    """Le passage sans mémoire reste à portée : une course lancée à la main
    (onglet Actions, « Run workflow »), ou par l'index de la DILA, chaque
    semaine, ne reprend ni ne garde rien. Seul un envoi sur ``main`` écrit
    donc la mémoire que les courses de ``main`` relisent."""
    import yaml

    flux = yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                          .read_text(encoding="utf-8"))
    # PyYAML lit la clé `on` comme le booléen vrai.
    assert flux[True]["push"] == {"branches": ["main"]}
    assert _memoire_de_la_course()["if"] == "github.event_name == 'push'"
    # De front, la suite et la garde la reprennent aussi : un envoi seul en lance.
    for nom in ("suite_de_front", "garde_de_front"):
        assert flux["jobs"][nom]["if"].startswith("github.event_name == 'push' && ")
        (reprise,) = [e for e in _etapes_de_la_course(nom)
                      if e.get("uses", "").startswith("actions/cache")
                      and e["with"]["path"] == ".cache/calculs"]
        assert reprise["if"] == "env.PREFIXE != ''"
        assert reprise["with"] == _memoire_de_la_course()["with"]


def test_une_course_rouge_garde_ses_calculs():
    """Le 28 décembre 2026, un envoi qui ne réparait qu'un test, sur le même
    modèle que la course rouge d'avant, refaisait tous ses calculs : dix-sept
    minutes au lieu de huit. Chaque calcul est rangé sous l'empreinte du modèle
    qui l'a fait, et ne dépend d'aucun test : la course d'un envoi les garde
    tous, verte ou rouge, dès que la fabrique a dit cette empreinte. Celle de
    la nuit, sans mémoire, refait et revérifie tout."""
    (garder,) = [e for e in _etapes_de_la_course("publier")
                 if e.get("uses", "").startswith("actions/cache")]
    assert garder["if"] == "github.event_name == 'push' && needs.fabrique.outputs.modele != ''"


# -- la course en travaux parallèles (action 135) ---------------------------------


def _flux_des_tests() -> dict:
    import yaml

    return yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                          .read_text(encoding="utf-8"))


def _shell(etape: dict) -> list[str]:
    """Le shell que GitHub donne à une étape."""
    return (["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c"]
            if etape.get("shell") == "bash" else ["bash", "-e", "-c"])


def test_la_suite_va_de_front_avec_la_fabrique_et_ne_compte_que_si_rien_n_est_refait():
    """Le 23 décembre 2026, la suite attendait près de cinq minutes que la
    fabrique finisse, qui n'avait rien refait dans 17 envois sur 21 (action
    135). Elle part maintenant avec elle, sur l'arbre envoyé. La fabrique
    refait un fichier : ce verdict-là ne compte pas, et la suite rejoue sur ses
    fichiers. La fabrique ne dit rien, faute d'avoir fini : aucun ne compte,
    et la course est rouge."""
    travaux = _flux_des_tests()["jobs"]
    for nom in ("suite", "garde"):
        front, apres = travaux[f"{nom}_de_front"], travaux[nom]
        assert front["needs"] == "depart"
        assert front["if"] == ("github.event_name == 'push' "
                               "&& needs.depart.outputs.relevee != 'oui'")
        assert front["steps"] == apres["steps"]
        assert front.get("strategy") == apres.get("strategy")
        assert front["env"] == {"PREFIXE": "front-", "FABRIQUE_DE_FRONT": "1"}
        assert apres["env"] == {"PREFIXE": ""}
        # Un rouge de front ne rougit pas la course : `publier` en décide.
        assert front["continue-on-error"] is True and "continue-on-error" not in apres
        assert " ".join(apres["if"].split()) == (
            "${{ !cancelled() && needs.fabrique.outputs.issue == 'success' "
            "&& (github.event_name != 'push' || needs.fabrique.outputs.refait == 'oui') }}")
        reprises = [e for e in front["steps"]
                    if e.get("uses", "").startswith("actions/download-artifact@")]
        assert {e["if"] for e in reprises} == {"env.PREFIXE == ''"}
        assert reprises[0]["with"]["name"] == "fabrique"
    assert travaux["fabrique"]["outputs"]["refait"] == "${{ steps.passer.outputs.refait }}"
    publier = travaux["publier"]
    assert publier["env"]["PREFIXE"] == (
        "${{ github.event_name == 'push' && needs.fabrique.outputs.refait == 'non' "
        "&& 'front-' || '' }}")
    noms = [e["with"].get("pattern") or e["with"]["name"] for e in publier["steps"]
            if e.get("uses", "").startswith("actions/download-artifact@")]
    assert noms == ["fabrique", "front-tranche-*", "${{ env.PREFIXE }}tranche-*",
                    "${{ env.PREFIXE }}garde-*"]


def test_les_petits_chiffres_se_refont_avant_de_jouer_la_suite():
    """En décembre 2026, quatre secondes vagues de tests sur dix ne suivaient que
    des poids de fichiers, des décomptes et le tableau de bord, que la fabrique
    corrigeait : la suite rejouait tout, six minutes. La fabrique et chaque
    tranche partie de front les refont maintenant d'abord, en quelques secondes ;
    seul ce que la fabrique refait de plus fait rejouer. Avant l'empreinte du
    modèle, que l'inventaire refait peut changer ; pour la suite, pendant que les
    textes officiels se récupèrent. Un échec ne retient rien : la fabrique, qui
    les refait à son tour, dira pourquoi."""
    commande = "python scripts/regenerer.py --legers || echo \"::warning::"
    travaux = _flux_des_tests()["jobs"]
    for nom in ("fabrique", "suite", "garde"):
        etapes = travaux[nom]["steps"]
        (rang,) = [i for i, e in enumerate(etapes) if commande in e.get("run", "")]
        installer = next(i for i, e in enumerate(etapes) if "pip install" in e.get("run", ""))
        assert installer < rang < next(
            i for i, e in enumerate(etapes) if e.get("id") == "empreinte"), nom
        if nom == "suite":
            assert "--recuperer" in etapes[rang]["run"]
            assert 'if [ -n "$PREFIXE" ]; then\n  ' + commande in etapes[rang]["run"]
        elif nom == "garde":
            assert etapes[rang]["if"] == "env.PREFIXE != ''"


def test_la_suite_reprend_les_calculs_des_tranches_parties_de_front():
    """Le 28 décembre 2026, un envoi qui changeait le calcul faisait deux fois
    les mêmes : la suite partie de front, puis celle qui rejoue sur les fichiers
    refaits, de cinq à douze minutes. La seconde attend maintenant la première
    et reprend ce qu'elle a calculé, comme le travail qui publie, qui les garde
    pour la course suivante. La nuit, rien n'est parti de front, et ce qui manque
    ne fait rien tomber : la suite le recalcule."""
    travaux = _flux_des_tests()["jobs"]
    assert travaux["suite"]["needs"] == ["depart", "fabrique", "suite_de_front"]
    assert travaux["garde"]["needs"] == ["depart", "fabrique"]
    for nom in ("suite", "publier"):
        etapes = travaux[nom]["steps"]
        rang = next(i for i, e in enumerate(etapes)
                    if e.get("with", {}).get("pattern") == "front-tranche-*")
        assert etapes[rang]["if"] == "env.PREFIXE == ''"
        assert etapes[rang]["continue-on-error"] is True
        assert etapes[rang]["with"]["path"] == "${{ runner.temp }}/front"
        assert rang < next(i for i, e in enumerate(etapes) if e.get("id") == "reprendre")


def test_les_tranches_de_front_se_rangent_sous_leur_nom(tmp_path):
    etape = next(e for e in _etapes_de_la_course("publier") if e.get("id") == "nommer")
    assert etape["if"] == "env.PREFIXE != ''"
    for nom in ("front-tranche-1", "front-tranche-2", "front-garde-1", "front-garde-2"):
        (tmp_path / "course" / nom).mkdir(parents=True)
        (tmp_path / "course" / nom / "issue.txt").write_text(nom, encoding="utf-8")
    for _ in range(2):
        subprocess.run([*_shell(etape), etape["run"]], check=True, capture_output=True,
                       env={**os.environ, "RUNNER_TEMP": str(tmp_path), "PREFIXE": "front-"})
    assert sorted(c.name for c in (tmp_path / "course").iterdir()) == [
        "garde-1", "garde-2", "tranche-1", "tranche-2"]
    assert (tmp_path / "course" / "tranche-2" / "issue.txt").read_text() == "front-tranche-2"


def test_chaque_travail_de_la_course_joue_l_arbre_de_la_fabrique():
    """Le 14 novembre 2026, la course tenait 47 minutes sans mémoire sur une
    seule machine, dont 36 pour la suite et 3 pour la garde (action 135). Elle
    se partage : la fabrique ; la suite, en tranches, et la garde, chacune sur
    sa machine ; puis le travail qui publie. ``main`` peut avancer entre deux
    travaux : chacun reprend le commit de l'envoi, et non la tête du moment. Une tranche rouge
    n'arrête pas les autres, dont le verdict nomme aussi les échecs."""
    flux = _flux_des_tests()
    travaux = flux["jobs"]
    assert list(travaux) == [
        "depart", "fabrique", "suite_de_front", "suite", "garde_de_front", "garde",
        "publier", "en_ligne"]

    def depart(nom: str) -> dict:
        (etape,) = [e for e in travaux[nom]["steps"]
                    if e.get("uses", "").startswith("actions/checkout@")]
        return etape["with"]

    assert depart("fabrique") == {
        "ref": "${{ needs.depart.outputs.sources }}", "fetch-depth": 200}
    assert depart("depart") == {"ref": "${{ github.sha }}"}
    assert travaux["depart"]["outputs"]["sources"] == "${{ steps.sources.outputs.sha }}"
    for nom in ("suite", "suite_de_front", "garde", "garde_de_front"):
        assert depart(nom) == {"ref": "${{ needs.depart.outputs.sources }}"}
    # Le travail qui publie tourne même après un échec : il en écrit le verdict.
    assert travaux["publier"]["needs"] == [
        "depart", "fabrique", "suite_de_front", "garde_de_front", "suite", "garde"]
    # Sauf si la course a laissé la place à celle d'un envoi plus récent.
    assert travaux["publier"]["if"] == (
        "${{ !cancelled() && needs.depart.outputs.relevee != 'oui' }}")
    assert depart("publier") == {
        "ref": "${{ needs.depart.outputs.sources || github.ref_name }}"}
    tranches = int(flux["env"]["TRANCHES"])
    assert tranches >= 2
    assert travaux["suite"]["strategy"] == {
        "fail-fast": False, "matrix": {"tranche": list(range(1, tranches + 1))}}
    suite = next(e for e in travaux["suite"]["steps"] if e.get("id") == "suite")
    assert suite["env"] == {
        "TRANCHE": "${{ matrix.tranche }}",
        "FABRIQUE_SANS_MEMOIRE": "${{ github.event_name != 'push' && '1' || '' }}"}
    assert 'python -m pytest --tranche "$TRANCHE/$TRANCHES"' in suite["run"]
    assert '--junitxml="$RUNNER_TEMP/tranche/durees.xml"' in suite["run"]
    # Un travail rouge se voit rouge, son issue rendue.
    for nom in ("suite", "garde"):
        etapes = travaux[nom]["steps"]
        rendre = next(e for e in etapes if e.get("uses", "").startswith("actions/upload-artifact@"))
        assert rendre["if"] == "always()"
        assert etapes[-1] == {"name": etapes[-1]["name"],
                              "if": f"steps.{nom}.outcome != 'success'", "run": "exit 1"}
    assert next(e for e in travaux["suite"]["steps"]
                if e.get("uses", "").startswith("actions/upload-artifact@")
                )["with"]["name"] == "${{ env.PREFIXE }}tranche-${{ matrix.tranche }}"
    course = next(e for e in travaux["publier"]["steps"] if e.get("id") == "course")
    assert course["env"] == {
        "FABRICATION": "${{ needs.fabrique.outputs.issue }}",
        "DUREE_FABRIQUE": "${{ needs.fabrique.outputs.duree }}",
        "MEMOIRE": "${{ needs.fabrique.outputs.memoire }}"}
    assert ('python scripts/rassembler_course.py "$RUNNER_TEMP/course" >> "$GITHUB_OUTPUT"'
            in course["run"])
    publier = next(e for e in travaux["publier"]["steps"]
                   if "publier_fabrique.sh" in e.get("run", ""))
    assert publier["env"] == {
        "FABRICATION": "${{ needs.fabrique.outputs.issue }}",
        "SUITE": "${{ steps.course.outputs.suite }}",
        "SORTIE_SUITE": "${{ runner.temp }}/course/suite.txt",
        "GARDE": "${{ steps.course.outputs.garde }}",
        "SORTIE_GARDE": "${{ runner.temp }}/course/garde.txt",
        "DUREES": "${{ steps.course.outputs.durees }}",
        "DUREES_SUITE": "${{ steps.course.outputs.durees_suite }}",
        "BOUGE": "${{ runner.temp }}/fabrique/bouge.yaml",
        "COURSE": "${{ github.server_url }}/${{ github.repository }}/actions/runs/"
                  "${{ github.run_id }}"}
    verdict = travaux["publier"]["steps"][-1]
    assert verdict["run"].rstrip().endswith("exit 1")
    assert verdict["if"] == ("needs.fabrique.outputs.issue != 'success' || "
                             "steps.course.outputs.suite != 'success' || "
                             "steps.course.outputs.garde != 'success'")


def test_la_suite_ne_refait_ce_que_la_fabrique_vient_de_faire_qu_apres_un_envoi():
    """Après un envoi, la tranche reprend la mémoire de la fabrique de SA course
    (``.cache/fabrique.json``, passée avec ses fichiers) : les tests qui
    refabriquent un fichier pour le comparer à ce que la fabrique vient
    d'écrire se sautent, huit minutes de calcul (geste 4 du diagnostic du 2
    décembre). Chaque nuit, et à la main, la course vérifie tout :
    ``FABRIQUE_SANS_MEMOIRE`` y fait refabriquer, et deux constructions
    successives doivent encore rendre les mêmes octets."""
    flux = _flux_des_tests()
    assert [c["cron"] for c in flux[True]["schedule"]] == ["0 2 * * *"]
    (suite,) = [e for e in flux["jobs"]["suite"]["steps"] if e.get("id") == "suite"]
    assert suite["env"]["FABRIQUE_SANS_MEMOIRE"] == (
        "${{ github.event_name != 'push' && '1' || '' }}")


def test_chaque_tranche_recupere_les_textes_et_les_fichiers_de_la_drees():
    """Soixante-dix tests relisent nos valeurs dans les textes officiels, par
    l'index LEGI et JORF de la DILA, ou dans les fichiers de la DREES, que
    ``pdftotext`` lit, et se sautaient ici faute d'eux : seules les sessions
    qui les avaient récupérés les jouaient (tri des tests du 21 novembre 2026,
    accord du propriétaire). Chaque tranche les récupère avant la suite, des
    releases publiques du dépôt. Ce qui manque ne fait pas tomber la course :
    ses tests se sautent alors comme avant, et un avertissement le dit. L'index
    ne se garde pas : ses quatre gigaoctets chasseraient la mémoire des calculs."""
    etapes = _flux_des_tests()["jobs"]["suite"]["steps"]
    rang = next(i for i, e in enumerate(etapes) if e.get("id") == "suite")
    (recuperer,) = [e for e in etapes[:rang] if "--recuperer" in e.get("run", "")]
    for commande in ("apt-get install -y -q --no-install-recommends poppler-utils",
                     "scripts/fetch/dila_index.py legi --recuperer",
                     "scripts/fetch/dila_index.py jorf --recuperer",
                     "scripts/fetch/source_locale.py --recuperer"):
        assert commande in recuperer["run"], commande
    assert recuperer["run"].count("|| echo \"::warning::") == 4 + 1  # les petits chiffres


def test_les_documents_se_gardent_d_une_course_a_l_autre():
    """Le 29 décembre 2026, un miroir lent a fait attendre jusqu'à deux minutes
    quatre tranches sur huit, dont la plus longue, que la mise en ligne attend.
    Un envoi reprend les documents des courses précédentes, quarante
    mégaoctets : ``source_locale.py`` contrôle l'empreinte de chacun, et ne
    télécharge que ce qui manque. Une seule tranche les garde, quand elle en a
    téléchargé un, sous un nom à sa course : gardé, un cache ne se réécrit pas.
    La nuit, tout se télécharge : un miroir qui ne répond plus s'y voit."""
    etapes = _flux_des_tests()["jobs"]["suite_de_front"]["steps"]
    reprendre, garder = [e for e in etapes if e.get("uses", "").startswith("actions/cache/")
                         and "data/brut" in e["with"]["path"]]
    (recuperer,) = [e for e in etapes if "source_locale.py --recuperer" in e.get("run", "")]
    assert etapes.index(reprendre) < etapes.index(recuperer) < etapes.index(garder)
    # Les fichiers de data/brut, et non son dossier `dila`, l'index.
    assert reprendre["with"]["path"] == garder["with"]["path"] == "data/brut/*.*"
    assert reprendre["with"]["key"] == garder["with"]["key"]
    assert reprendre["with"]["key"].endswith("-${{ github.run_id }}")
    # À ces sources d'abord, puis à d'autres : le manifeste contrôle chacun.
    manifeste, autres = reprendre["with"]["restore-keys"].splitlines()
    assert reprendre["with"]["key"].startswith(manifeste)
    assert "hashFiles('data/sources.yaml')" in manifeste and manifeste.startswith(autres)
    assert reprendre["if"] == "github.event_name == 'push'"
    assert set(garder["if"].split(" && ")) == {
        "github.event_name == 'push'", "matrix.tranche == 1",
        f"steps.{recuperer['id']}.outputs.documents == 'nouveaux'"}


@pytest.mark.parametrize("arrive, issue, attendu", [
    ("neuf.pdf", 1, "documents=nouveaux\n"), ("neuf.pdf", 0, "documents=nouveaux\n"),
    ("", 1, ""), ("", 0, "")])
def test_un_document_que_son_site_refuse_n_empeche_pas_de_garder_les_autres(
        tmp_path, arrive, issue, attendu):
    """Le 30 décembre 2026, le site de l'Assemblée, en maintenance, refusait
    trois documents sur treize : gardés seulement tous ensemble, les dix autres
    se retéléchargeaient sur huit machines, à chaque envoi. L'étape se joue ici
    sous des commandes de poche : un document repris d'une course précédente,
    et un autre qui arrive, ou non, un troisième manquant (``issue`` 1) ou non.
    L'index de la DILA, que chaque course télécharge, ne compte pas."""
    brut, outils = tmp_path / "data" / "brut", tmp_path / "outils"
    brut.mkdir(parents=True)
    outils.mkdir()
    (brut / "repris.pdf").write_text("a", encoding="utf-8")
    os.utime(brut / "repris.pdf", (1, 1))
    (outils / "sudo").write_text("#!/bin/sh\n", encoding="utf-8")
    (outils / "python").write_text(
        "#!/bin/sh\ncase \"$*\" in\n"
        "*dila_index.py*) mkdir -p data/brut/dila; echo i > data/brut/dila/index;;\n"
        "*source_locale.py*)\n"
        + (f"  echo b > data/brut/{arrive}\n" if arrive else "")
        + f"  exit {issue};;\nesac\n", encoding="utf-8")
    for outil in outils.iterdir():
        outil.chmod(0o755)
    (etape,) = [e for e in _flux_des_tests()["jobs"]["suite_de_front"]["steps"]
                if "source_locale.py --recuperer" in e.get("run", "")]
    (tmp_path / "sortie").touch()
    rendu = subprocess.run(
        [*_shell(etape), etape["run"]], cwd=tmp_path, check=True, capture_output=True, text=True,
        env={**os.environ, "PATH": f"{outils}:{os.environ['PATH']}", "PREFIXE": "",
             "RUNNER_TEMP": str(tmp_path), "GITHUB_OUTPUT": str(tmp_path / "sortie")}).stdout
    assert (tmp_path / "sortie").read_text(encoding="utf-8") == attendu
    assert ("des fichiers de data/brut manquent" in rendu) == bool(issue)


def test_la_fabrique_passe_son_arbre_et_ses_calculs_aux_travaux_suivants(tmp_path):
    """Les étapes qui passent la main se jouent ici sous le shell que GitHub
    leur donne. La fabrique laisse ce qu'elle a refait — un fichier changé, un
    autre né, un troisième parti — et la mémoire de ses calculs ; chaque
    travail les reprend sur le même commit, et retrouve le même arbre ; une
    tranche rend les calculs qu'elle a faits de plus, et eux seuls ; le
    travail qui publie les réunit tous, pour la mémoire de la course suivante.
    Une fabrique qui n'a rien refait que les petits chiffres passe quand même la
    main, et ne fait rien rejouer : partie de front, la suite les a refaits
    aussi, et a joué l'arbre même qui se publie."""
    travaux = _flux_des_tests()["jobs"]
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}

    def git(*arguments, cwd):
        return subprocess.run(["git", *arguments], cwd=cwd, env=env, check=True,
                              capture_output=True, text=True).stdout

    def jouer(travail: str, identifiant: str, cwd: Path, temp: Path) -> None:
        etape = next(e for e in travaux[travail]["steps"] if e.get("id") == identifiant)
        temp.mkdir(exist_ok=True)
        subprocess.run([*_shell(etape), etape["run"]], cwd=cwd, check=True,
                       capture_output=True, env={**env, "RUNNER_TEMP": str(temp),
                                                 "GITHUB_OUTPUT": str(temp / "sortie")})

    def arbre(depot: Path) -> dict[str, bytes]:
        return {str(c.relative_to(depot)): c.read_bytes() for c in sorted(depot.rglob("*"))
                if c.is_file() and ".git" not in c.relative_to(depot).parts}

    origine = tmp_path / "origine"
    origine.mkdir()
    git("init", "-q", "-b", "main", cwd=origine)
    (origine / "scripts").mkdir()
    for nom, contenu in {
            "change": b"avant\n", "part": b"x\n", "reste": b"y\n", "poids": b"12 Ko\n",
            "binaire": bytes(range(256)), ".gitignore": b".cache/\n",
            "scripts/regenerer.py": b"open('poids', 'w').write('13 Ko\\n')\n"}.items():
        (origine / nom).write_bytes(contenu)
    git("add", "-A", cwd=origine)
    git("commit", "-q", "-m", "a", cwd=origine)

    def cloner(nom: str) -> Path:
        git("clone", "-q", str(origine), str(tmp_path / nom), cwd=tmp_path)
        return tmp_path / nom

    # La fabrique : rien de refait d'abord, puis trois fichiers et un calcul.
    fabrique = cloner("fabrique")
    jouer("fabrique", "petits_chiffres", fabrique, tmp_path / "t0")
    jouer("fabrique", "passer", fabrique, tmp_path / "t0")
    assert (tmp_path / "t0" / "sortie").read_text() == "refait=non\n"
    rendu = (tmp_path / "t0" / "fabrique" / "arbre").read_text()
    assert rendu == git("write-tree", cwd=fabrique)
    # Partie de front, une tranche les refait de même, sans rien de la fabrique :
    # c'est le même arbre. Le travail qui publie le reprend de la fabrique.
    de_front, vide = cloner("de-front"), cloner("vide")
    jouer("garde", "petits_chiffres", de_front, tmp_path / "t-front")
    jouer("suite", "reprendre", de_front, tmp_path / "t-front")
    jouer("publier", "reprendre", vide, tmp_path / "t0")
    assert arbre(vide) == arbre(de_front) != arbre(origine)
    for temp in ("t-front", "t0"):
        assert (tmp_path / temp / "arbre").read_text() == rendu
    (fabrique / "change").write_bytes(b"apr\xc3\xa8s\n")
    (fabrique / "binaire").write_bytes(bytes(reversed(range(256))))
    (fabrique / "part").unlink()
    (fabrique / "sous").mkdir()
    (fabrique / "sous" / "né").write_bytes(b"z\n")
    (fabrique / ".cache" / "calculs" / "e1").mkdir(parents=True)
    (fabrique / ".cache" / "calculs" / "e1" / "fabrique").write_bytes(b"f")
    (fabrique / ".cache" / "fabrique.json").write_bytes(b'{"t\xc3\xa9moins": "e1"}\n')
    jouer("fabrique", "passer", fabrique, tmp_path / "t0")
    assert (tmp_path / "t0" / "sortie").read_text() == "refait=non\nrefait=oui\n"
    artefact = tmp_path / "t0" / "fabrique"
    assert sorted(c.name for c in artefact.iterdir()) == [
        "arbre", "calculs.tar", "fabrique.json", "fabrique.patch"]

    # Chaque travail la reprend, par la même étape.
    reprises = {nom: next(e for e in travaux[nom]["steps"] if e.get("id") == "reprendre")["run"]
                for nom in ("suite", "garde", "publier")}
    assert reprises["suite"] == reprises["garde"] == reprises["publier"]
    # Deux tranches parties de front ont fait chacune un calcul, à l'heure de la
    # fabrique : la suite les reprend, et ne les rend pas pour siens.
    front, de_front = tmp_path / "front", {}
    for rang in (1, 2):
        calcul = Path(".cache") / "calculs" / "e1" / f"front-{rang}"
        source = tmp_path / f"de-front-{rang}"
        (source / calcul).parent.mkdir(parents=True)
        (source / calcul).write_bytes(b"d")
        de_front[str(calcul)] = b"d"
        (front / f"front-tranche-{rang}").mkdir(parents=True)
        subprocess.run(["tar", "-cf", str(front / f"front-tranche-{rang}" / "calculs.tar"),
                        str(calcul)], cwd=source, check=True)
    rendus = tmp_path / "course"
    rendus.mkdir()
    for rang in (1, 2):
        tranche = cloner(f"tranche-{rang}")
        temp = tmp_path / f"t-tranche-{rang}"
        temp.mkdir()
        (temp / "fabrique").symlink_to(artefact, target_is_directory=True)
        (temp / "front").symlink_to(front, target_is_directory=True)
        jouer("suite", "reprendre", tranche, temp)
        assert {n: c for n, c in arbre(tranche).items() if n not in de_front} == arbre(fabrique)
        assert {n: c for n, c in arbre(tranche).items() if n in de_front} == de_front
        # Ce que la fabrique vient de faire, la tranche le sait : les tests
        # qui le referaient se sautent (geste 4 du diagnostic du 2 décembre).
        assert (tranche / ".cache" / "fabrique.json").read_bytes() == (
            fabrique / ".cache" / "fabrique.json").read_bytes()
        assert git("status", "--porcelain", cwd=tranche).split() == git(
            "status", "--porcelain", cwd=fabrique).split()
        assert (temp / "arbre").read_text() == (artefact / "arbre").read_text()
        # La tranche fait un calcul de plus, et le rend seul.
        calcul = tranche / ".cache" / "calculs" / "e1" / f"tranche-{rang}"
        calcul.write_bytes(b"t")
        plus_tard = (temp / "reprise").stat().st_mtime + 10
        os.utime(calcul, (plus_tard, plus_tard))
        jouer("suite", "calculs", tranche, temp)
        noms = subprocess.run(["tar", "-tf", str(temp / "tranche" / "calculs.tar")],
                              capture_output=True, text=True, check=True).stdout.split()
        assert noms == [f".cache/calculs/e1/tranche-{rang}"]
        (temp / "tranche").rename(rendus / f"tranche-{rang}")
    # Le travail qui publie : l'arbre de la fabrique, et les calculs de tous.
    publier = cloner("publier")
    temp = tmp_path / "t-publier"
    temp.mkdir()
    rendus.rename(temp / "course")
    (temp / "course" / "fabrique").symlink_to(artefact, target_is_directory=True)
    (temp / "fabrique").symlink_to(artefact, target_is_directory=True)
    (temp / "front").symlink_to(front, target_is_directory=True)
    jouer("publier", "reprendre", publier, temp)
    jouer("publier", "calculs", publier, temp)
    assert sorted(c.name for c in (publier / ".cache" / "calculs" / "e1").iterdir()) == [
        "fabrique", "front-1", "front-2", "tranche-1", "tranche-2"]
    assert {n: c for n, c in arbre(publier).items() if not n.startswith(".cache")} == {
        n: c for n, c in arbre(fabrique).items() if not n.startswith(".cache")}


# -- les mesures de l'accueil (action 163) ----------------------------------------


def test_chaque_mesure_de_l_accueil_s_ecrit_par_le_modele():
    """``MESURES_BLOCAGES``, ce que les points de blocage de l'accueil citent,
    ne porte que des mesures que ``mesures_accueil.py`` refait : écrites à la
    main, elles ont rougi la suite trois fois du 6 au 17 octobre 2026, chaque
    fois que le modèle les déplaçait (action 163, étape 2)."""
    import mesures_accueil

    texte = (RACINE / "moteur" / "js" / "pages.js").read_text(encoding="utf-8")
    debut = texte.index(mesures_accueil.DEBUT)
    bloc = texte[debut:texte.index("\n};", debut)]
    assert sorted(re.findall(r"^\s+([a-z_0-9]+): -?\d", bloc, re.M)) \
        == sorted(mesures_accueil.PRECISIONS)


def test_la_reecriture_de_l_accueil_ne_change_que_les_valeurs():
    """Chaque valeur à la précision où l'accueil l'écrit, sans zéro négatif ;
    les commentaires restent ; une mesure absente d'un côté ou de l'autre
    arrête tout."""
    import mesures_accueil

    texte = ("avant\nexport const MESURES_BLOCAGES = {\n  // un commentaire : 12,\n"
             "  solde: -1.1,\n  dette: 73,\n  coefficient: 1.00,\n  tva: 0.0,\n};\naprès\n")
    precisions = {"solde": 1, "dette": 0, "coefficient": 2, "tva": 1}
    assert mesures_accueil.reecrire(
        texte, {"solde": -1.2549, "dette": 76.4, "coefficient": 0.9949, "tva": -0.04},
        precisions) == (
        "avant\nexport const MESURES_BLOCAGES = {\n  // un commentaire : 12,\n"
        "  solde: -1.3,\n  dette: 76,\n  coefficient: 0.99,\n  tva: 0.0,\n};\naprès\n")
    with pytest.raises(ValueError):
        mesures_accueil.reecrire(texte, {"solde": 1.0, "dette": 1.0, "coefficient": 1.0},
                                 precisions)
    with pytest.raises(ValueError):
        mesures_accueil.reecrire(texte, {"solde": 1.0, "dette": 1.0, "coefficient": 1.0,
                                         "tva": 0.0, "autre": 1.0},
                                 {**precisions, "autre": 1})


# -- le site en ligne au vert (action 163) ---------------------------------------


@pytest.mark.parametrize("suite, branche, bouge, en_ligne", [
    ("success", "main", False, True),
    ("failure", "main", False, False),
    ("success", "essai", False, False),
    ("success", "main", True, True),
    ("failure", "main", True, False),
])
def test_le_site_ne_part_en_ligne_que_d_une_suite_verte_sur_main(
        tmp_path, suite, branche, bouge, en_ligne):
    """``tests.yml`` ne déploie le site que quand ce script le dit : une suite
    verte sur main, son verdict poussé, même quand main l'a dépassée. Ni une
    suite rouge, ni une course lancée à la main sur une autre branche ne le
    mettent en ligne."""
    _publier(tmp_path, "success", "1 passed\n", suite=suite, branche=branche, bouge=bouge)
    lignes = (tmp_path / "sortie_github").read_text(encoding="utf-8").splitlines()
    assert ("en_ligne=oui" in lignes) == en_ligne


@pytest.mark.parametrize("bouge", [False, True])
def test_le_site_porte_ce_que_la_suite_a_joue(tmp_path, bouge):
    """Le 23 décembre 2026, l'envoi de 6 h 32, vérifié à 6 h 58, n'a paru
    qu'à 7 h 22 : un autre l'avait suivi (action 135). Dépassée, la course met
    en ligne l'arbre qu'elle a joué, ses fichiers refaits (``a``) compris, et
    rien de ce que l'envoi suivant (``b``) apporte, que nul n'a vérifié."""
    _publier(tmp_path, "success", "1 passed\n", bouge=bouge, refait=True)
    sorties = dict(ligne.split("=", 1) for ligne in
                   (tmp_path / "sortie_github").read_text(encoding="utf-8").splitlines())

    def git(*args):
        return subprocess.run(["git", *args], cwd=tmp_path / "depot", check=True,
                              capture_output=True, text=True).stdout

    assert git("show", f"{sorties['arbre']}:a") == "refait"
    assert "b" not in git("ls-tree", "--name-only", sorties["arbre"]).split()


# -- les courses de front (action 135) --------------------------------------------


@pytest.fixture
def courses_de_front(tmp_path):
    """Un ``main`` nu, deux envois de session, et le clone d'une course partie
    du premier, sans l'histoire d'avant, comme ``actions/checkout`` le fait."""
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}

    class Depot:
        nu, session, course = (tmp_path / nom for nom in ("nu.git", "session", "course"))

        @staticmethod
        def git(*arguments, cwd):
            return subprocess.run(["git", *arguments], cwd=cwd, env=env, check=True,
                                  capture_output=True, text=True).stdout.strip()

        def envoyer(self, auteur="t", **fichiers):
            for nom, contenu in fichiers.items():
                chemin = self.session / {"verdict": ".github/etat_suite.yaml",
                                         "journal": ".github/verdicts.tsv"}.get(nom, nom)
                chemin.parent.mkdir(exist_ok=True)
                chemin.write_text(contenu, encoding="utf-8")
            self.git("add", "-A", cwd=self.session)
            self.git("commit", "-q", "-m", "x", f"--author={auteur} <t@example.invalid>",
                     cwd=self.session)
            self.git("push", "-q", "origin", "HEAD:main", cwd=self.session)
            return self.git("rev-parse", "HEAD", cwd=self.session)

        def partir(self):
            self.git("clone", "-q", "--depth=1", f"file://{self.nu}", str(self.course),
                     cwd=tmp_path)

        def jouer(self, *commande, **variables):
            sortie = tmp_path / "sortie"
            sortie.write_text("", encoding="utf-8")
            subprocess.run(commande, cwd=self.course, check=True, capture_output=True,
                           env={**env, "GITHUB_OUTPUT": str(sortie),
                                "GITHUB_REF_NAME": "main", **variables})
            return sortie.read_text(encoding="utf-8").splitlines()

    depot = Depot()
    depot.git("init", "-q", "--bare", "-b", "main", str(depot.nu), cwd=tmp_path)
    depot.git("clone", "-q", str(depot.nu), str(depot.session), cwd=tmp_path)
    depot.envoyer(avant="avant")
    return depot


def test_deux_envois_se_verifient_de_front():
    """Le 23 décembre 2026, une course de 13 minutes en a d'abord attendu 13
    autres : chaque envoi attendait la fin du précédent. Chacun part aussitôt."""
    flux = _flux_des_tests()
    assert "concurrency" not in flux
    assert all("concurrency" not in travail for nom, travail in flux["jobs"].items()
               if nom != "en_ligne")


@pytest.mark.parametrize("etat, depasse", [("vert", True), ("rouge", False)])
def test_une_version_ancienne_ne_recouvre_pas_une_plus_neuve(courses_de_front, etat, depasse):
    """Deux courses de front, la plus ancienne finit la dernière : elle ne
    remet pas en ligne sa version si la suivante est verte, et la met si la
    suivante est rouge."""
    depot = courses_de_front
    ancienne = depot.envoyer(a="1")
    depot.partir()
    neuve = depot.envoyer(b="2")
    depot.envoyer(journal=f"2026-01-01T00:00:00Z\t{ancienne[:7]}\tvert\tvert\n"
                          f"2026-01-01T00:01:00Z\t{neuve[:7]}\t{etat}\tvert\n")
    lignes = depot.jouer("bash", str(RACINE / "scripts" / "site_depasse.sh"))
    assert ("depasse=oui" in lignes) == depasse


def test_la_version_la_plus_neuve_part_en_ligne(courses_de_front):
    """Les courses d'avant, au journal, ne la retiennent pas ; ni sa propre ligne."""
    depot = courses_de_front
    ancienne = depot.envoyer(a="1")
    neuve = depot.envoyer(b="2")
    depot.partir()
    depot.envoyer(journal=f"2026-01-01T00:00:00Z\t{neuve[:7]}\tvert\tvert\n"
                          f"2026-01-01T00:01:00Z\t{ancienne[:7]}\tvert\tvert\n")
    assert depot.jouer("bash", str(RACINE / "scripts" / "site_depasse.sh")) == []


def test_un_verdict_ancien_ne_recouvre_pas_le_plus_neuf(courses_de_front):
    """Le hook de démarrage lit le verdict de la version la plus neuve ; celui
    d'une course plus ancienne, finie après, ne s'inscrit qu'au journal."""
    depot = courses_de_front
    ancienne = depot.envoyer(a="1")
    depot.partir()
    neuve = depot.envoyer(b="2")
    verdict = f"etat: rouge\nsources: {neuve}\n"
    depot.envoyer(verdict=verdict, journal=f"2026-01-01T00:01:00Z\t{neuve[:7]}\trouge\tvert\n")
    lignes = depot.jouer("bash", str(RACINE / "scripts" / "publier_fabrique.sh"),
                         FABRICATION="success", SUITE="success")
    assert "en_ligne=oui" in lignes
    def publie(chemin):
        return depot.git("show", f"main:{chemin}", cwd=depot.nu)
    assert publie(".github/etat_suite.yaml") == verdict.strip()
    assert [l.split("\t")[1] for l in publie(".github/verdicts.tsv").splitlines()] == [
        neuve[:7], ancienne[:7]]


@pytest.mark.parametrize("auteur, relevee", [("t", True), ("github-actions[bot]", False)])
def test_une_course_partie_en_retard_laisse_la_place(courses_de_front, auteur, relevee):
    """Faute de machine libre, une course peut partir après l'envoi suivant,
    dont la course vérifiera tout : elle s'arrête là, sans verdict. Un commit
    du robot, lui, n'a pas de course à lui, et ne l'arrête pas."""
    depot = courses_de_front
    depot.envoyer(a="1")
    depot.partir()
    depot.envoyer(auteur, b="2")
    travaux = _flux_des_tests()["jobs"]
    etape = next(e for e in travaux["depart"]["steps"] if e.get("id") == "sources")
    lignes = depot.jouer(*_shell(etape), etape["run"], EVENEMENT="push")
    assert ("relevee=oui" in lignes) == relevee
    assert "relevee=oui" not in depot.jouer(*_shell(etape), etape["run"], EVENEMENT="schedule")
    assert travaux["depart"]["outputs"]["relevee"] == "${{ steps.sources.outputs.relevee }}"
    for nom in ("fabrique", "suite_de_front", "garde_de_front", "publier"):
        assert "needs.depart.outputs.relevee != 'oui'" in travaux[nom]["if"]


def test_le_site_se_deploie_de_l_arbre_publie_et_de_lui_seul():
    """Un envoi de session n'a pas passé la suite, et une poussée du jeton du
    workflow ne déclenche pas de construction de Pages (la documentation de
    GitHub). Le site se déploie donc de ``tests.yml``, par GitHub Actions,
    quand ``publier_fabrique.sh`` dit ``en_ligne=oui`` et que Pages publie
    par Actions ; ce qui part est l'arbre que la suite a joué (``git
    archive``), non le répertoire de travail de la course et ses caches."""
    import yaml

    flux = yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                          .read_text(encoding="utf-8"))
    etapes = flux["jobs"]["publier"]["steps"]
    publier = next(e for e in etapes if "publier_fabrique.sh" in e.get("run", ""))
    source = next(e for e in etapes if e.get("id") == "pages")
    archive = next(e for e in etapes if 'git archive "$ARBRE"' in e.get("run", ""))
    assert archive["env"] == {"ARBRE": f"${{{{ steps.{publier['id']}.outputs.arbre }}}}"}
    televerser = next(e for e in etapes
                      if str(e.get("uses", "")).startswith("actions/upload-pages-artifact@"))
    assert source["if"] == f"steps.{publier['id']}.outputs.en_ligne == 'oui'"
    assert archive["if"] == televerser["if"] == "steps.pages.outputs.actions == 'oui'"
    assert '"$RUNNER_TEMP/site"' in archive["run"]
    assert televerser["with"]["path"] == "${{ runner.temp }}/site"
    assert (etapes.index(publier) < etapes.index(source) < etapes.index(archive)
            < etapes.index(televerser))
    assert flux["jobs"]["publier"]["outputs"]["en_ligne"] == "${{ steps.pages.outputs.actions }}"
    deploiement = flux["jobs"]["en_ligne"]
    # Un déploiement à la fois, chacun à son tour, aucun perdu.
    assert deploiement["concurrency"] == {
        "group": "site-en-ligne", "queue": "max", "cancel-in-progress": False}
    ordre, deployer = (next(e for e in deploiement["steps"] if e.get("id") == quoi)
                       for quoi in ("ordre", "deploiement"))
    assert "scripts/site_depasse.sh" in ordre["run"]
    assert deployer["if"] == "steps.ordre.outputs.depasse != 'oui'"
    assert deploiement["needs"] == ["depart", "publier"]
    assert "needs.publier.outputs.en_ligne == 'oui'" in deploiement["if"]
    assert deploiement["permissions"] == {
        "contents": "read", "pages": "write", "id-token": "write"}
    assert deploiement["environment"]["name"] == "github-pages"
    assert any(str(e.get("uses", "")).startswith("actions/deploy-pages@")
               for e in deploiement["steps"])


def test_chaque_verdict_publie_s_inscrit_au_journal(tmp_path):
    """Le journal des verdicts : une ligne par course publiée — sa date, ses
    sources, l'état de la suite, celui de la garde —, que
    ``tableau_de_bord.py --cout`` compte. Il ne compte pas parmi les fichiers
    refaits."""
    _, titre = _publier(tmp_path, "success", "1 passed\n", suite="failure")
    depot = tmp_path / "depot" / ".github"
    ecrit = dict(l.split(": ", 1) for l in (depot / "etat_suite.yaml")
                 .read_text(encoding="utf-8").splitlines()
                 if ": " in l and not l.startswith(("#", " ")))
    lignes = (depot / "verdicts.tsv").read_text(encoding="utf-8").splitlines()
    assert lignes[-1].split("\t") == [ecrit["date"], ecrit["sources"][:7], "rouge", "vert"]
    assert "ROUGE" in titre
    _, titre = _publier(tmp_path / "verte", "success", "1 passed\n")
    assert "0 fichier(s) refait(s)" in titre


def test_le_tableau_de_bord_compte_les_rouges_et_le_temps_passe_au_rouge(tmp_path):
    """``tableau_de_bord.py --cout`` relève au journal les courses rouges, les
    incidents — un rouge après un vert — et le temps que main est restée
    rouge, du premier rouge au vert suivant ; puis de même sur les sept jours
    qui finissent au dernier verdict. Les valeurs sont comptées à la main sur
    ce journal : 2 h 30 puis 1 h au rouge, le second incident seul dans la
    semaine ; un incident sans vert après lui est en cours."""
    import tableau_de_bord

    journal = tmp_path / "verdicts.tsv"
    journal.write_text(
        "2026-09-29T10:00:00Z\taaaaaaa\tvert\t\n"
        "2026-09-29T12:00:00Z\tbbbbbbb\trouge\tvert\n"
        "2026-09-29T13:00:00Z\tccccccc\trouge\trouge\n"
        "2026-09-29T14:30:00Z\tddddddd\tvert\tvert\n"
        "2026-10-07T09:00:00Z\teeeeeee\trouge\tvert\n"
        "2026-10-07T10:00:00Z\tfffffff\tvert\tvert\n", encoding="utf-8")
    texte = tableau_de_bord.suite(journal)
    assert ("6 courses, dont 3 rouges (50 %), en 2 incidents ; `main` est restée "
            "rouge 3,5 h en tout, 2,5 h au plus ; la garde des présomptions "
            "rouge 1 fois") in texte
    assert ("sur les sept jours qui finissent au dernier verdict : 2 courses, "
            "dont 1 rouge (50 %), en 1 incident, 1,0 h au rouge") in texte
    with journal.open("a", encoding="utf-8") as fichier:
        fichier.write("2026-10-07T12:00:00Z\tggggggg\trouge\tvert\n"
                      "2026-10-07T15:00:00Z\thhhhhhh\trouge\tvert\n")
    assert "un incident en cours, depuis 3,0 h" in tableau_de_bord.suite(journal)
    assert "Aucun verdict" in tableau_de_bord.suite(tmp_path / "absent.tsv")


@pytest.mark.parametrize("source, deploie", [
    ("workflow", True), ("legacy", False), (None, False)])
def test_rien_ne_se_deploie_tant_que_pages_publie_depuis_une_branche(
        tmp_path, source, deploie):
    """La source de Pages se règle à la main (Settings → Pages), et cet
    envoi peut la précéder : tant que Pages publie depuis une branche
    (``legacy``), ou si son API ne répond pas, la course ne déploie rien, et
    n'en rougit pas. L'étape se joue sous le shell que GitHub lui donne, ``gh``
    remplacé par sa réponse."""
    import yaml

    etapes = yaml.safe_load((RACINE / ".github" / "workflows" / "tests.yml")
                            .read_text(encoding="utf-8"))["jobs"]["publier"]["steps"]
    etape = next(e for e in etapes if e.get("id") == "pages")
    assert "shell" not in etape
    outils = tmp_path / "outils"
    outils.mkdir()
    gh = outils / "gh"
    gh.write_text("#!/bin/sh\n" + (f"echo {source}\n" if source
                                   else "echo 'HTTP 404' >&2\nexit 1\n"), encoding="utf-8")
    gh.chmod(0o755)
    sortie = tmp_path / "sortie_github"
    sortie.write_text("", encoding="utf-8")
    subprocess.run(["bash", "-e", "-c", etape["run"]], check=True, capture_output=True,
                   env={**os.environ, "PATH": f"{outils}{os.pathsep}{os.environ['PATH']}",
                        "GITHUB_OUTPUT": str(sortie), "GITHUB_REPOSITORY": "o/r"})
    assert ("actions=oui" in sortie.read_text(encoding="utf-8").splitlines()) == deploie


@pytest.mark.parametrize("etat, depasse, attendu", [
    ("vert", False, "sur la tête de main"),
    ("vert", True, "2 commit(s) depuis"),
    ("rouge", True, "2 commit(s) depuis"),
])
def test_le_hook_de_demarrage_compte_depuis_les_sources_du_verdict(
        tmp_path, etat, depasse, attendu):
    """Un verdict publié sur une tête qui a dépassé ses sources ne dit pas
    cette tête vérifiée : le hook compte les commits de sessions venus depuis
    les sources, non depuis le commit du verdict ; un rouge le dit aussi, que
    l'un d'eux a pu réparer."""
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}

    def git(*arguments) -> str:
        return subprocess.run(["git", *arguments], cwd=tmp_path, env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commiter(nom: str, contenu: str, *auteur: str) -> str:
        (tmp_path / nom).parent.mkdir(exist_ok=True)
        (tmp_path / nom).write_text(contenu, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", nom, *auteur)
        return git("rev-parse", "HEAD")

    git("init", "-q", "-b", "main")
    sources = commiter("a", "a")
    if depasse:
        commiter("b", "b")
        commiter("c", "c")
    commiter(".github/etat_suite.yaml", f"etat: {etat}\nsources: {sources}\ncourse: x\n",
             "--author=github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com>")
    sortie = subprocess.run(["bash", str(RACINE / ".claude" / "hooks" / "etat-suite.sh")],
                            capture_output=True, text=True, check=True,
                            env={**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path)}).stdout
    assert attendu in sortie.splitlines()[0]
    assert ("ROUGE" in sortie) == (etat == "rouge")


def test_le_hook_de_demarrage_affiche_la_garde_rouge(tmp_path):
    (tmp_path / ".github").mkdir()
    (tmp_path / ".github" / "etat_suite.yaml").write_text(
        "etat: rouge\nsources: abc\ncourse: x\nechecs:\n"
        + '  - "FAILED tests/a.py::b"\npresomptions: rouge\npresomptions_echecs:\n'
        + '  - "FAILED tests/c.py::d"\n', encoding="utf-8")
    sortie = subprocess.run(["bash", str(RACINE / ".claude" / "hooks" / "etat-suite.sh")],
                            capture_output=True, text=True, check=True,
                            env={**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path)}).stdout
    suite, garde = sortie.split("GARDE DES PRÉSOMPTIONS ROUGE")
    assert "tests/a.py::b" in suite and "tests/c.py::d" not in suite
    assert "tests/c.py::d" in garde


def test_chaque_etape_a_son_script_et_sait_verifier():
    for etape in regenerer.etapes():
        script = RACINE / etape.script
        assert script.is_file(), etape.script
        for argument in etape.verifier:
            assert argument in script.read_text(encoding="utf-8"), (etape.script, argument)


def test_l_ordre_suit_ce_que_chaque_etape_lit():
    """L'inventaire avant tout ; les tableaux du README après le paquet, sur
    lequel le pont les calcule (action 194 : lancés de front, ils gardaient les
    chiffres du paquet d'avant) ; les témoins après le paquet aussi, dont ils
    rendent les pages, et après les mesures de l'accueil, qu'ils rendent aussi
    (action 163) ; les pages toutes faites, qui rendent le site avec le même
    paquet et les mêmes mesures (action 174) ; le tableau de bord, qui compte
    les témoins, puis les chiffres ancrés, qui sondent tout, à la fin, et le
    contrôle de conservation en dernier."""
    premier, milieu, dernier = regenerer.TEMPS
    assert regenerer.INVENTAIRE in premier[0]
    assert (regenerer.PAQUET, regenerer.TABLEAUX, regenerer.ACCUEIL,
            regenerer.TEMOINS) in milieu
    # Les cliquets s'abaissent après l'inventaire et avant les chiffres ancrés,
    # qui peuvent les citer (geste 7 du diagnostic du 2 décembre 2026).
    assert (regenerer.CLIQUETS,) in milieu
    assert regenerer.CLIQUETS.script == "scripts/abaisser_cliquets.py"
    assert dernier == ((regenerer.PAGES, regenerer.TABLEAU_DE_BORD, regenerer.PROSE,
                        regenerer.CONSERVATION),)
    assert regenerer.etapes(regenerer.TEMPS_PROSE) == [
        regenerer.TABLEAU_DE_BORD, regenerer.PROSE, regenerer.CONSERVATION]


def test_les_petits_chiffres_viennent_des_seules_etapes_qui_ne_calculent_rien(
        monkeypatch, capsys):
    """``--legers`` relance ce qui se refait en quelques secondes, dans l'ordre de
    la régénération, sans rien calculer d'avance. Les chiffres ancrés qui se
    lisent y ont leur étape à elle : la mémoire des fabrications ne doit pas
    croire le contrôle entier de la prose passé."""
    legers = regenerer.etapes(regenerer.TEMPS_LEGERS)
    calculent = {regenerer.PAQUET, regenerer.ACCUEIL, regenerer.TEMOINS, regenerer.CHIFFRAGE}
    entieres = [e for e in regenerer.etapes() if e not in calculent | {regenerer.CONSERVATION}]
    assert [e.script for e in legers] == [e.script for e in entieres]
    assert legers[-1].ecrire == ("--legers",) and entieres[-1] is regenerer.PROSE
    assert legers[-1].nom not in regenerer.fabrique.ETAPES
    lancees = _simuler(monkeypatch, set())
    monkeypatch.setattr(regenerer, "calculs_d_avance", lambda: pytest.fail("un calcul"))
    assert regenerer.main(["--legers"]) == 0
    assert sorted(nom for nom, _ in lancees) == sorted(e.nom for e in legers)


def _simuler(monkeypatch, echecs: set[str]) -> list[tuple[str, bool]]:
    """Remplace le lancement des scripts : chaque étape « réussit », sauf celles
    d'``echecs`` ; rend la liste des étapes lancées, et en quel mode."""
    lancees = []

    def lancer(etape, verifier):
        lancees.append((etape.nom, verifier))
        return regenerer.Issue(etape, 1 if etape.nom in echecs else 0, 0.0, "")

    monkeypatch.setattr(regenerer, "lancer", lancer)
    return lancees


def test_une_ecriture_qui_echoue_arrete_ce_qui_la_lit(monkeypatch, capsys):
    """Le paquet échoue : les tableaux et les témoins, qui le lisent, ne se
    lancent pas, ni le dernier temps ; le chiffrage, qui ne le lit pas, oui."""
    lancees = _simuler(monkeypatch, {"paquet"})
    assert regenerer.regenerer(sequentiel=True) == 1
    noms = [nom for nom, _ in lancees]
    assert "paquet" in noms and "chiffrage" in noms
    assert "tableaux" not in noms and "témoins" not in noms and "prose" not in noms
    assert "paquet : en échec" in capsys.readouterr().err


def test_une_verification_passe_tout_en_revue(monkeypatch, capsys):
    """Deux fichiers périmés : la vérification les dit tous les deux, et passe
    chaque étape en revue, sans rien écrire."""
    lancees = _simuler(monkeypatch, {"paquet", "prose"})
    assert regenerer.regenerer(verifier=True) == 1
    assert sorted(nom for nom, _ in lancees) == sorted(e.nom for e in regenerer.etapes())
    assert all(verifier for _, verifier in lancees)
    assert "paquet, prose : périmé" in capsys.readouterr().err


def test_tout_va_bien(monkeypatch, capsys):
    """Et une étape simulée ne se retient pas : la mémoire des fabrications
    (``fabrique.py``) dispenserait sinon la suite de vérifier ce que personne
    n'a fabriqué."""
    _simuler(monkeypatch, set())
    retenues = []
    monkeypatch.setattr(regenerer.fabrique, "retenir", retenues.append)
    assert regenerer.regenerer() == 0
    assert "tout est régénéré" in capsys.readouterr().out
    assert retenues == []


@pytest.mark.parametrize("arguments, vide, lancees", [
    ([], True, ["mesures_accueil.py --verifier", "verifier_prose.py --calculs"]),
    (["--verifier"], True, ["mesures_accueil.py --verifier", "verifier_prose.py --calculs"]),
    ([], False, []), (["--sequentiel"], True, []), (["--prose"], True, []),
    (["--etapes"], True, [])])
def test_a_memoire_vide_les_calculs_des_dernieres_etapes_partent_au_debut(
        monkeypatch, capsys, arguments, vide, lancees):
    """Le modèle a changé, et tout se recalcule : l'accueil et la prose, qui
    attendaient leur tour pour faire lancer cinq minutes de calculs, se jouent à
    blanc dès le début, sans rien écrire, et rien n'en reste à la fin."""
    en_cours, passes = [], []

    class Processus:
        def __init__(self, commande, **options):
            # Un groupe à lui, que l'on arrête avec ses calculs ; une session à
            # lui ferait oublier sa priorité (le partage des cœurs de Linux).
            assert options["preexec_fn"] is os.setpgrp
            assert not options.get("start_new_session")
            self.pid = 100 + len(passes)
            passes.append(" ".join(Path(mot).name for mot in commande[4:]))
            assert commande[:2] == ["nice", "-n"] and commande[3] == sys.executable
            en_cours.append(self.pid)

        def poll(self):
            return None

        def wait(self):
            assert self.pid not in en_cours

    def regenere(*_, **__):
        assert len(en_cours) == len(lancees), "partis avant la première étape"
        return 0

    monkeypatch.setattr(regenerer.memoire, "vide", lambda: vide)
    monkeypatch.setattr(regenerer.subprocess, "Popen", Processus)
    monkeypatch.setattr(regenerer.os, "killpg", lambda groupe, _: en_cours.remove(groupe))
    monkeypatch.setattr(regenerer, "regenerer", regenere)
    assert regenerer.main(arguments) == 0
    assert passes == lancees and en_cours == []


# -- le résumé des témoins -----------------------------------------------------


def _temoin(**pensions: float) -> dict:
    return {"resultat": {"scenarios": {
        scenario: {"pension_annuelle": montant} for scenario, montant in pensions.items()}}}


def test_le_resume_dit_combien_bougent_de_combien_et_lesquels():
    avant = {
        "a": _temoin(actuel=1000.0, notionnel_liberal=500.0),
        "b": _temoin(actuel=2000.0, notionnel_liberal=800.0),
        "c": _temoin(actuel=3000.0, notionnel_liberal=900.0),
        "parti": _temoin(actuel=1.0),
    }
    apres = {
        "a": _temoin(actuel=1050.0, notionnel_liberal=500.0),
        "b": _temoin(actuel=1800.0, notionnel_liberal=800.0),
        # Un milliardième de moins que le seuil : le bruit d'un arrondi.
        "c": _temoin(actuel=3000.0 * (1 + 1e-12), notionnel_liberal=900.0),
        "venu": _temoin(actuel=1.0),
    }
    resume = resumer_temoins.resumer(avant, apres)
    assert (resume.temoins, resume.bougent) == (4, 3)
    assert (resume.nouveaux, resume.disparus) == (["venu"], ["parti"])
    actuel = next(m for m in resume.mouvements if m.scenario == "actuel")
    assert (actuel.numero, actuel.compares, actuel.bougent) == (1, 3, 2)
    assert actuel.hausses == 1 and actuel.fortes_baisses == 1
    texte = resumer_temoins.ecrire(resume, "HEAD")
    assert texte.splitlines()[0] == (
        "4 témoins de simulation, dont 3 bougent depuis HEAD ; 1 nouveau, 1 disparu.")
    assert ("- scénario 1 : 2 sur 3 bougent, −2,50 % en médiane ; de −10,00 % (b) "
            "à +5,00 % (a) ; 1 hausse, 1 baisse de plus de 1 %.") in texte
    assert "- scénario 6 : aucune pension ne bouge, sur 3." in texte


def test_le_verdict_de_la_course_dit_ce_qui_a_bouge_avec_un_exemple_chiffre():
    """Sur GitHub, une pension qui change entrait sur main sans que personne
    ne voie de combien (diagnostic du 2 décembre, geste 6) : le verdict dit
    combien de témoins bougent, et le plus grand écart de pension, chiffré en
    euros, avant et après."""
    avant = {"a": _temoin(actuel=21345.0), "b": _temoin(actuel=2000.0, notionnel_liberal=800.0),
             "c": _temoin(actuel=3000.0)}
    apres = {"a": _temoin(actuel=21012.4), "b": _temoin(actuel=2000.0, notionnel_liberal=720.0),
             "c": _temoin(actuel=3000.0)}
    assert resumer_temoins.verdict(avant, apres) == (
        "bouge:\n"
        "  temoins: 2 sur 3\n"
        '  plus_grand_ecart: "b, scénario 6 : 800 € → 720 € par an (−10,00 %)"\n')
    assert resumer_temoins.verdict(avant, dict(avant)) == (
        "bouge:\n"
        "  temoins: 0 sur 3\n")


def test_rien_ne_bouge_se_dit_en_une_ligne():
    temoins = {"a": _temoin(actuel=1000.0), "b": _temoin(actuel=2000.0)}
    pages = {"accueil": {"corps": "<p>un</p>"}, "cout": {"corps": "<p>deux</p>"}}
    resume = resumer_temoins.resumer(temoins, dict(temoins), pages, dict(pages))
    assert resumer_temoins.ecrire(resume, "origin/main") == (
        "2 témoins de simulation, aucun ne bouge depuis origin/main.\n"
        "2 rendus de page, aucun ne change.")


def test_les_pages_qui_changent_sont_nommees():
    avant = {nom: {"corps": "avant"} for nom in "abcdefghij"}
    apres = {nom: {"corps": "après"} for nom in "abcdefghij"}
    resume = resumer_temoins.resumer({}, {}, avant, apres)
    ligne = resumer_temoins.ecrire(resume, "HEAD").splitlines()[-1]
    assert ligne == ("10 rendus de page, dont 10 changent : a, b, c, d, e, f, g, h, "
                     "et 2 autres.")


def test_une_page_mise_en_morceaux_n_a_pas_change():
    """Le témoin garde le HTML en morceaux depuis le 7 octobre 2026, une
    révision antérieure en une chaîne : la même page sous les deux formes ne
    change pas ; un mot de plus, si, comme une page nouvelle."""
    avant = {"accueil": {"corps": "<p>un</p>\n<p>deux</p>"}, "cout": {"corps": "<p>trois</p>"}}
    apres = {"accueil": {"corps": ["<p>un</p>\n", "<p>deux</p>"]},
             "cout": {"corps": ["<p>trois mots</p>"]}, "methode": {"corps": ["<p>neuf</p>"]}}
    resume = resumer_temoins.resumer({}, {}, avant, apres)
    assert resume.pages_changees == ["cout", "methode"]


def test_un_pourcentage_s_ecrit_comme_la_prose():
    assert resumer_temoins.pourcent(0.0024) == "+0,24 %"
    assert resumer_temoins.pourcent(-0.0265) == "−2,65 %"


# -- la mémoire des calculs ----------------------------------------------------


def _compteur(faits: list, genre: str, valeur: float):
    """Un calcul factice qui se compte, et se garde comme les vrais."""
    def calcul():
        faits.append(genre)
        return valeur
    return calcul


def test_un_calcul_se_garde_tant_que_l_empreinte_est_la_meme(monkeypatch, memoire_isolee):
    faits = []
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    assert memoire_isolee.memoriser(("essai", 3), _compteur(faits, "a", 30.0)) == 30.0
    monkeypatch.setattr(memoire_isolee, "_EN_MEMOIRE", {})     # un autre processus
    assert memoire_isolee.memoriser(("essai", 3), _compteur(faits, "a", 30.0)) == 30.0
    assert faits == ["a"]
    # Une source a bougé : tout se refait, sous la nouvelle empreinte.
    monkeypatch.setattr(memoire_isolee, "_EN_MEMOIRE", {})
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e2")
    memoire_isolee.memoriser(("essai", 3), _compteur(faits, "a", 30.0))
    assert faits == ["a", "a"]
    assert sorted(d.name for d in memoire_isolee.DOSSIER.iterdir()) == ["e1", "e2"]


def test_la_grille_du_cout_se_garde_sous_une_seule_cle(monkeypatch, memoire_isolee):
    """La grille du coût simulée se garde sous une clé, celle que ``cout()``
    lui donne : qui la demande seule (``grille_du_cout`` : l'engagement acquis
    de la fabrique du paquet, le bilan du compte) prend celle que le coût a
    simulée, ou la lui laisse, sans la simuler une seconde fois (action 135)."""
    import functools

    from retraite_notionnelle import Parametres, cout
    from retraite_notionnelle.castypes import CAS_TYPES, GRILLE_DU_COUT

    faites = []

    def pensionnes(simulateur, cas_types, liquidation="droit"):
        faites.append((simulateur.parametres, cas_types, liquidation))
        return [], {"refus": len(faites)}

    @functools.wraps(cout.calculer_cout)
    def sans_calcul(*arguments, grille_simulee=None, **options):
        return grille_simulee

    monkeypatch.setattr(cout, "_pensionnes", pensionnes)
    monkeypatch.setattr(cout, "calculer_cout", sans_calcul)
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    parametres, cas = Parametres(), CAS_TYPES[:1]
    assert memoire_isolee.grille_du_cout(parametres, cas) == ([], {"refus": 1})
    assert memoire_isolee.grille_du_cout(parametres, cas) == ([], {"refus": 1})
    # Le coût reçoit la grille gardée, et ne la simule pas.
    assert memoire_isolee.cout(parametres, cas_types=cas) == ([], {"refus": 1})
    assert faites == [(parametres, cas, "droit")]
    # Sans grille nommée, celle du dépôt ; une autre liquidation, une autre clé.
    assert memoire_isolee.grille_du_cout(parametres) == ([], {"refus": 2})
    assert memoire_isolee.grille_du_cout(parametres, cas, "age_legal") == ([], {"refus": 3})
    assert faites[1:] == [(parametres, GRILLE_DU_COUT, "droit"), (parametres, cas, "age_legal")]


def test_chaque_lecture_rend_un_objet_neuf(monkeypatch, memoire_isolee):
    """Comme ``charger_yaml`` rend une copie : ce qu'un appelant fait de son
    objet ne touche pas le suivant."""
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    premier = memoire_isolee.memoriser(("liste",), lambda: [1, 2])
    premier.append(3)
    assert memoire_isolee.memoriser(("liste",), lambda: [9]) == [1, 2]


def test_un_calcul_pendant_lequel_une_source_bouge_ne_se_garde_pas(monkeypatch,
                                                                   memoire_isolee):
    empreintes = iter(["avant", "après"])
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: next(empreintes))
    memoire_isolee.memoriser(("essai",), lambda: 1.0)
    assert not list(memoire_isolee.DOSSIER.rglob("*.pickle"))


def test_un_calcul_fait_apres_une_retouche_du_code_ne_se_garde_pas(monkeypatch,
                                                                   memoire_isolee):
    """Le processus a peut-être calculé avec l'ancien code, que l'empreinte ne
    lit plus."""
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    monkeypatch.setattr(memoire_isolee, "_code_retouche", lambda: True)
    memoire_isolee.memoriser(("essai",), lambda: 1.0)
    assert not list(memoire_isolee.DOSSIER.rglob("*.pickle"))


def test_une_memoire_illisible_se_refait_et_l_on_peut_s_en_passer(monkeypatch,
                                                                  memoire_isolee):
    faits = []
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    dossier = memoire_isolee.DOSSIER / "e1"
    dossier.mkdir(parents=True)
    garde = dossier / f"{memoire_isolee.nom(('essai', 1))}.pickle"
    garde.write_bytes(b"tronqu")
    assert memoire_isolee.memoriser(("essai", 1), _compteur(faits, "a", 10.0)) == 10.0
    assert pickle.loads(garde.read_bytes()) == 10.0          # refait, et gardé
    monkeypatch.setattr(memoire_isolee, "_EN_MEMOIRE", {})
    monkeypatch.setenv(memoire_isolee.SANS_MEMOIRE, "1")
    memoire_isolee.memoriser(("essai", 1), _compteur(faits, "a", 10.0))
    memoire_isolee.memoriser(("essai", 2), _compteur(faits, "b", 20.0))
    assert faits == ["a", "a", "b"]                         # rien de relu…
    assert list(dossier.glob("*.pickle")) == [garde]         # …ni d'écrit


def test_sous_un_modele_modifie_la_memoire_se_tait(monkeypatch, memoire_isolee):
    """Un contexte qui remplace une fonction du modèle ne lit pas le coût du
    modèle intact, et n'y écrit pas le sien."""
    faits = []
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    memoire_isolee.memoriser(("essai",), _compteur(faits, "intact", 1.0))
    with memoire_isolee.modele_modifie():
        assert memoire_isolee.memoriser(("essai",), _compteur(faits, "remplacé", 2.0)) == 2.0
        with pytest.raises(memoire_isolee.Absent), memoire_isolee.lecture_seule():
            memoire_isolee.memoriser(("essai",), _compteur(faits, "remplacé", 2.0))
    assert memoire_isolee.memoriser(("essai",), _compteur(faits, "intact", 1.0)) == 1.0
    assert faits == ["intact", "remplacé"]


def test_les_contextes_qui_remplacent_le_modele_font_taire_la_memoire():
    """Les études qui remplacent une fonction du coût le temps d'une variante
    (note de décision 0006) font taire la mémoire des calculs, et le portage
    calcule : ce qu'elles remplaçaient du moteur s'est écrit en données
    (action 161). La proposition prospective, un univers que le portage
    calcule, ne remplace plus qu'une liste du coût ; le régime unique par
    barème, une règle du moteur sous un paramètre de la demande, que des
    fonctions du coût ; le stock à l'âge légal, une règle du moteur aussi, n'a
    plus de contexte (``tests/test_stock_age_legal.py``)."""
    import proposition_prospective
    import solde_fusion

    contextes = (
        (proposition_prospective.PropositionProspective(), True),
        (solde_fusion.RegimeUniqueVariante(solde_fusion.Hypothese("A", "le modèle", None)),
         True),
    )
    for contexte, _ in contextes:
        assert memoire._active()
        with contexte:
            assert not memoire._active(), contexte
        assert memoire._active()


def test_un_test_qui_remplace_quelque_chose_n_a_pas_de_memoire(monkeypatch):
    """``tests/conftest.py`` fait taire la mémoire sous ``monkeypatch``."""
    assert not memoire._active()


def test_la_memoire_ne_garde_que_les_empreintes_recentes(monkeypatch, memoire_isolee):
    for rang in range(memoire_isolee.EMPREINTES_GARDEES + 2):
        monkeypatch.setattr(memoire_isolee, "_EN_MEMOIRE", {})
        monkeypatch.setattr(memoire_isolee, "empreinte", lambda rang=rang: f"e{rang}")
        memoire_isolee.memoriser(("essai",), lambda: 1.0)
        os.utime(memoire_isolee.DOSSIER / f"e{rang}", (1000 + rang, 1000 + rang))
    restent = sorted(d.name for d in memoire_isolee.DOSSIER.iterdir())
    assert restent == sorted(f"e{rang}"
                             for rang in range(2, memoire_isolee.EMPREINTES_GARDEES + 2))


def test_un_calcul_ne_se_fait_qu_une_fois_a_la_fois(monkeypatch, memoire_isolee):
    """Deux demandeurs du même calcul en même temps — deux workers, deux
    sessions : le second attend le premier, puis relit son calcul."""
    import threading
    import time

    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    faits, rendus = [], []
    commence = threading.Event()

    def calcul():
        faits.append("lent")
        commence.set()
        time.sleep(0.5)
        return 42.0

    def demander():
        rendus.append(memoire_isolee.memoriser(("essai", 7), calcul))

    premier = threading.Thread(target=demander)
    premier.start()
    commence.wait(10)
    monkeypatch.setattr(memoire_isolee, "_EN_MEMOIRE", {})     # un autre processus
    demander()
    premier.join()
    assert faits == ["lent"]
    assert rendus == [42.0, 42.0]


def test_la_memoire_est_vide_tant_que_rien_ne_se_garde_sous_l_empreinte_du_jour(
        monkeypatch, memoire_isolee):
    """Et jamais vide quand rien ne s'y garde : il n'y a rien à faire d'avance."""
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    assert memoire_isolee.vide()
    memoire_isolee.memoriser(("essai", 1), lambda: 1.0)
    assert not memoire_isolee.vide()
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e2")
    assert memoire_isolee.vide()
    monkeypatch.setenv(memoire_isolee.SANS_MEMOIRE, "1")
    assert not memoire_isolee.vide()
    monkeypatch.delenv(memoire_isolee.SANS_MEMOIRE)
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: None)
    assert not memoire_isolee.vide()


def test_un_verrou_qui_ne_se_leve_pas_n_empeche_pas_de_calculer(monkeypatch, memoire_isolee):
    """Au-delà de l'attente permise, chacun calcule pour soi, comme avant."""
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    monkeypatch.setattr(memoire_isolee, "ATTENTE_MAX", 0.3)
    nom_ = memoire_isolee.nom(("essai", 8))
    dossier = memoire_isolee.DOSSIER / "e1"
    dossier.mkdir(parents=True)
    tenu = os.open(dossier / f".{nom_}.verrou", os.O_RDWR | os.O_CREAT)
    try:
        assert memoire_isolee._verrouiller(tenu)
        assert memoire_isolee.memoriser(("essai", 8), lambda: 8.0) == 8.0
    finally:
        memoire_isolee._deverrouiller(tenu)
        os.close(tenu)


class _Executeur(ThreadPoolExecutor):
    """Des fils au lieu de processus, qui disent les calculs qu'on leur confie."""

    def __init__(self, nombre: int):
        super().__init__(nombre)
        self.soumis = []

    def submit(self, fonction, *arguments):
        self.soumis.append(arguments)
        return super().submit(fonction, *arguments)


def test_des_calculs_se_font_d_avance_et_ensemble(monkeypatch, memoire_isolee):
    """La fabrique froide faisait l'un après l'autre, sur un seul cœur, des
    coûts qui ne se lisent pas : sept minutes (mesure du 28 décembre 2026).
    Sous ``d_avance``, ceux que la mémoire n'a pas partent ensemble, et le bloc
    relit chacun, ou attend celui qui se fait. Ces deux-ci s'attendent l'un
    l'autre : l'un après l'autre, ils n'aboutiraient pas."""
    import threading

    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    faits, rendez_vous = [], threading.Barrier(2, timeout=20)

    def demander(lettre, attendre=True):
        def calcul():
            faits.append(lettre)
            if attendre:
                rendez_vous.wait()
            return lettre.upper()
        return memoire_isolee.memoriser(("essai", lettre), calcul)

    demander("a", attendre=False)
    calculs = [functools.partial(demander, lettre) for lettre in "abc"]
    with _Executeur(2) as pool, memoire_isolee.d_avance(calculs, pool):
        assert [calcul() for calcul in calculs] == ["A", "B", "C"]
    assert sorted(faits) == ["a", "b", "c"]
    assert [calcul for calcul, in pool.soumis] == calculs[1:]


def test_un_calcul_d_avance_qui_echoue_se_dit_a_la_demande(monkeypatch, memoire_isolee):
    """Un raccourci n'échoue pas : l'erreur se dit là où le calcul se demande."""
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")

    def casse():
        raise ValueError("modèle cassé")

    calcul = functools.partial(memoire_isolee.memoriser, ("essai", 1), casse)
    with _Executeur(1) as pool, memoire_isolee.d_avance([calcul], pool):
        assert memoire_isolee.memoriser(("essai", 2), lambda: 2.0) == 2.0
        with pytest.raises(ValueError, match="modèle cassé"):
            calcul()
    assert len(pool.soumis) == 1


def test_sans_memoire_rien_ne_se_fait_d_avance(monkeypatch, memoire_isolee):
    """Ce qu'un autre processus calculerait, celui-ci ne saurait pas le relire :
    il le referait."""
    monkeypatch.setenv(memoire_isolee.SANS_MEMOIRE, "1")
    calcul = functools.partial(memoire_isolee.memoriser, ("essai", 1), lambda: 1.0)
    with _Executeur(1) as pool, memoire_isolee.d_avance([calcul], pool):
        assert calcul() == 1.0
    assert pool.soumis == []


def test_un_processus_neuf_sait_faire_un_calcul_d_avance():
    """Les processus se lancent à neuf (``spawn``) : le calcul leur vient par
    son nom, et ils n'en rendent rien, la mémoire le garde."""
    with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
        assert pool.submit(memoire._faire, functools.partial(memoire.nom, ("essai",))).result(
            timeout=300) is None
        # Un processus qu'un pool a lancé n'en lance pas à son tour.
        assert pool.submit(memoire.processus_d_avance).result(timeout=300) == 0


@pytest.fixture
def calculs_lances(monkeypatch):
    """Ce qu'un script demande à ``memoire.d_avance``, qui ne lance rien."""
    lances = []

    @contextmanager
    def d_avance(calculs, executeur=None):
        lances.extend(calculs)
        yield

    monkeypatch.setattr(memoire, "d_avance", d_avance)
    return lances


def test_le_portage_calcule_sur_le_paquet_des_sources_du_jour(
        monkeypatch, tmp_path, calculs_lances):
    """Le coût demande ses séries au portage, qui lit le paquet du dépôt : la
    fabrique les demandait sur celui d'avant. Une clé neuve l'arrêtait, et
    l'envoi avec elle (31 décembre 2026) ; une série changée ne se lisait qu'à
    la fabrication suivante. Le paquet des sources du jour s'écrit donc
    d'abord ; ``--verifier``, lui, n'écrit rien."""
    import construire_donnees

    paquet = tmp_path / "donnees.json"
    paquet.write_bytes(b"d'avant")
    monkeypatch.setattr(construire_donnees, "PAQUET", paquet)
    monkeypatch.setattr(construire_donnees, "construire", lambda bilan, agregats: b"du jour")
    lus = []
    monkeypatch.setattr(construire_donnees, "sorties", lambda: lus.append(paquet.read_bytes()) or {})
    assert construire_donnees.main(["--verifier"]) == 0
    assert construire_donnees.main([]) == 0
    assert lus == [b"d'avant", b"du jour"]


def test_le_paquet_fait_d_avance_les_couts_qu_il_compare(monkeypatch, calculs_lances):
    """Le coût central, les avantages, la comparaison du coût au COR, puis les
    deux variantes d'espérance de vie, celles de fécondité et de migrations :
    neuf calculs que le bilan et les agrégats lisent. Seule la comparaison en
    lit un autre, le coût, une fois ses propres départs simulés."""
    import construire_donnees

    monkeypatch.setattr(construire_donnees, "sorties", lambda: {})
    assert construire_donnees.main(["--verifier"]) == 0
    assert [(calcul.func, calcul.args[0].hypothese_esperance_vie, calcul.keywords)
            for calcul in calculs_lances] == [
        (memoire.cout, "centrale", {}), (memoire.avantages, "centrale", {}),
        (memoire.cout, "centrale", {"comparaison": True}),
        (memoire.cout, "basse", {}), (memoire.cout, "haute", {}),
        *((memoire.cout, "centrale", {"demographie": variante}) for variante in (
            "fecondite_basse", "fecondite_haute", "migrations_basse", "migrations_haute"))]


def test_les_mesures_de_l_accueil_se_font_d_avance(monkeypatch, calculs_lances):
    """Le coût central, la fusion, la variante prospective et les deux lectures
    du stock : cinq études, chacune gardée, et qui ne se lisent pas."""
    import mesures_accueil

    from retraite_notionnelle.config import Parametres

    etudes = mesures_accueil.etudes(Parametres())
    monkeypatch.setattr(mesures_accueil, "etudes", lambda parametres: {
        nom: (lambda nom=nom: nom) for nom in etudes})
    monkeypatch.setattr(mesures_accueil, "lire", lambda parametres, lues: lues)
    assert mesures_accueil.mesures() == {nom: nom for nom in etudes}
    assert len(calculs_lances) == len(etudes) == 5
    pickle.dumps(list(etudes.values()))      # un processus neuf les reçoit


def _garder(memoire_, calcul, argument, fichiers_lus=()):
    """``calcul(argument)`` par la mémoire des calculs, sous une clé qui porte
    le module, le nom et l'argument du calcul, comme le faisait
    ``moitie_python``, retirée avec ``tests/outils_portage.py`` (action 161,
    étape 8o)."""
    import functools

    return memoire_.memoriser(
        ("calcul_factice", calcul.__module__, calcul.__qualname__, (argument,)),
        functools.partial(calcul, argument), fichiers_lus=fichiers_lus)


def test_un_calcul_ecrit_hors_du_modele_se_garde_sous_son_code(
        monkeypatch, memoire_isolee, tmp_path):
    """Un calcul écrit dans un test ou un script porte son code dans sa clé : un même
    calcul ne se refait pas ; un autre argument, son fichier récrit ou un
    fichier qu'il importe à côté de lui le refont ; retouché depuis le
    chargement du modèle, il se fait sans mémoire. Un calcul du modèle n'en
    porte pas : l'empreinte le couvre."""
    import time

    import retraite_notionnelle

    monkeypatch.setattr(memoire_isolee, "_code_hors_du_modele", _CODE_HORS_DU_MODELE)
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    monkeypatch.setattr(retraite_notionnelle, "CHARGE_A", time.time() + 3600)
    fichier, voisin = tmp_path / "test_factice.py", tmp_path / "outils_factices.py"
    voisin.write_text("TAUX = 2\n", encoding="utf-8")
    faits = []

    def charger(texte: str):
        fichier.write_text(texte, encoding="utf-8")
        espace = {"__name__": "test_factice", "FAITS": faits}
        exec(compile(texte, str(fichier), "exec"), espace)
        return espace["calcul"]

    texte = ("def calcul(x):\n    if False:\n        import outils_factices\n"
             "    FAITS.append(x)\n    return [x]\n")
    calcul = charger(texte)
    assert _garder(memoire_isolee, calcul, 1) == [1]
    monkeypatch.setattr(memoire_isolee, "_EN_MEMOIRE", {})     # un autre processus
    assert _garder(memoire_isolee, calcul, 1) == [1]
    assert faits == [1]
    _garder(memoire_isolee, calcul, 2)
    assert faits == [1, 2]
    voisin.write_text("TAUX = 3\n", encoding="utf-8")            # ce qu'il importe
    _garder(memoire_isolee, calcul, 1)
    assert faits == [1, 2, 1]
    calcul = charger(texte + "# retouché\n")                     # son propre texte
    _garder(memoire_isolee, calcul, 1)
    assert faits == [1, 2, 1, 1]
    monkeypatch.setattr(retraite_notionnelle, "CHARGE_A", 0.0)  # retouché depuis le chargement
    _garder(memoire_isolee, calcul, 3)
    _garder(memoire_isolee, calcul, 3)
    assert faits == [1, 2, 1, 1, 3, 3]
    assert memoire_isolee._code_hors_du_modele(memoire_isolee.nom) == ()


def test_un_calcul_porte_le_code_des_scripts_qu_il_importe(monkeypatch, tmp_path):
    """Le code d'un calcul écrit dans un test comprend celui des scripts qu'il
    importe, où qu'ils soient : ceux du modèle dans ``scripts/``, ceux du parti
    dans ``proposition/scripts/``. Sans quoi une étude retouchée servirait son
    ancien résultat."""
    import time

    import retraite_notionnelle

    monkeypatch.setattr(retraite_notionnelle, "CHARGE_A", time.time() + 3600)
    fichier = tmp_path / "test_factice.py"
    texte = "import bilan_compte\nimport solde_fusion\n\n\ndef calcul():\n    return 1\n"
    fichier.write_text(texte, encoding="utf-8")
    espace = {"__name__": "test_factice"}
    exec(compile(texte.replace("import", "#import"), str(fichier), "exec"), espace)
    lus = {nom for nom, _ in _CODE_HORS_DU_MODELE(espace["calcul"])}
    assert {"scripts/bilan_compte.py", "proposition/scripts/solde_fusion.py"} <= lus


def test_un_calcul_se_garde_sous_les_fichiers_qu_il_lit(
        monkeypatch, memoire_isolee, tmp_path):
    """Un calcul qui lit un fichier hors des sources, que l'empreinte de la
    mémoire ne lit pas — le paquet du dépôt, ``moteur/donnees.json``, sur
    lequel le pont ouvert calcule —, en porte l'empreinte dans sa clé
    (``fichiers_lus``). Le fichier refait, il se refait ; rendu tel qu'il
    était, il se relit ; récrit pendant le calcul, il ne se garde pas
    (feuille de route, action 135)."""

    paquet = tmp_path / "donnees.json"
    paquet.write_bytes(b'{"version": 1}')
    monkeypatch.setattr(memoire_isolee, "empreinte", lambda: "e1")
    faits = []

    def calcul(x):
        faits.append(x)
        return [x]

    assert _garder(memoire_isolee, calcul, 1, (paquet,)) == [1]
    monkeypatch.setattr(memoire_isolee, "_EN_MEMOIRE", {})     # un autre processus
    assert _garder(memoire_isolee, calcul, 1, (paquet,)) == [1]
    assert faits == [1]
    paquet.write_bytes(b'{"version": 2}')                      # la fabrique le refait
    _garder(memoire_isolee, calcul, 1, (paquet,))
    assert faits == [1, 1]
    paquet.write_bytes(b'{"version": 1}')                      # rendu tel qu'il était
    _garder(memoire_isolee, calcul, 1, (paquet,))
    assert faits == [1, 1]

    def recrit(x):
        paquet.write_bytes(b'{"version": 3}')                  # récrit pendant le calcul
        faits.append(x)
        return [x]

    paquet.write_bytes(b'{"version": 1}')
    assert _garder(memoire_isolee, recrit, 2, (paquet,)) == [2]
    paquet.write_bytes(b'{"version": 1}')
    _garder(memoire_isolee, recrit, 2, (paquet,))
    assert faits == [1, 1, 2, 2]


def test_aucun_calcul_garde_ne_lit_ce_que_l_empreinte_ignore():
    """L'empreinte de la mémoire ignore ce qu'aucun calcul gardé ne lit
    (``memoire.HORS_DU_MODELE``) : deux simulations par statut, le coût agrégé
    et les avantages, relevés dans un processus neuf, n'en ouvrent, n'en
    listent ni n'en chargent rien. Le relevé prend une minute ; il se garde
    sous l'empreinte du modèle et ne se refait que quand celui-ci bouge."""
    import lectures_du_modele

    releve = memoire.memoriser(("lectures_du_modele",), lectures_du_modele.relever)
    assert len(releve["lus"]) > 100
    assert any(c.startswith("data/reference/regimes/") for c in releve["lus"])
    hors = [c for cle in ("lus", "listes", "modules") for c in releve[cle]
            if lectures_du_modele.hors_du_modele(c)]
    assert not hors, f"lu par un calcul gardé, et pourtant hors de l'empreinte : {hors}"
    assert len(releve["champs"]) > 50
    documentaires = lectures_du_modele.champs_documentaires_lus(releve)
    assert not documentaires, (
        f"champs documentaires lus par un calcul gardé, que l'empreinte ignore : {documentaires}")


def test_le_releve_des_lectures_se_passe_de_la_saisie_python():
    """La saisie n'a qu'un exemplaire, celui du portage (action 161,
    étape 6) : le relevé fait simuler au portage les carrières qu'il bâtit, et
    ne charge pas le contexte, réduit au centre du coût."""
    import lectures_du_modele

    releve = memoire.memoriser(("lectures_du_modele",), lectures_du_modele.relever)
    assert "src/retraite_notionnelle/contexte.py" not in releve["modules"]


def test_le_releve_des_lectures_observe_le_moteur_javascript():
    """Le relevé observe le moteur qui calcule, le JavaScript (action 161) :
    il ne bâtit plus le simulateur Python (``tests/test_chargeurs_a_part.py``),
    et fait simuler ses carrières au portage ; il note ce que la fabrique lit
    pour bâtir chaque clé du paquet, et ne retient que les clés que le moteur
    lit, les tables des carrières, non les crédits des ministères, que la seule
    page Coût montre (``RELEVE_DU_PAQUET`` de ``pont.mjs``)."""
    import lectures_du_modele

    releve = memoire.memoriser(("lectures_du_modele",), lectures_du_modele.relever)
    assert {"series", "regimes"} <= set(releve["paquet"]["lues"])
    assert "credits_ministeres" in releve["paquet"]["non_lues"]
    assert "data/reference/macro/credits_ministeres.csv" not in releve["lus"]


def test_le_pont_releve_les_cles_du_paquet_que_le_moteur_lit(tmp_path, monkeypatch):
    """Sous ``RELEVE_DU_PAQUET``, le portage écrit, une par ligne, chaque clé
    du paquet que son moteur lit (``pont.mjs``) : le relevé des lectures du
    modèle (``scripts/lectures_du_modele.py``) s'en sert pour ne retenir de la
    fabrique que ce que le moteur JavaScript lit (action 161)."""
    import shutil

    if shutil.which("node") is None:
        pytest.skip("node absent : le pont ne se vérifie pas ici")
    from retraite_notionnelle import pont
    from retraite_notionnelle.config import Parametres

    fichier = tmp_path / "cles"
    paquet = (RACINE / "moteur" / "donnees.json").read_bytes()
    monkeypatch.setenv("RELEVE_DU_PAQUET", str(fichier))
    pont.salaires_moyens([2000, 2020], Parametres(), paquet)
    lues = fichier.read_text(encoding="utf-8").split()
    assert lues and len(lues) == len(set(lues))
    assert set(lues) <= set(json.loads(paquet))
    assert "credits_ministeres" not in lues


def test_le_budget_de_calcul_ne_mesure_que_le_portage(monkeypatch, capsys):
    """Le budget de calcul (``docs/architecture.md``, § 7.8) se mesure dans le
    seul moteur qui reste, le JavaScript (``scripts/budget_calcul.mjs``) : le
    moteur Python s'est retiré (action 161)."""
    import subprocess
    import types

    import budget_calcul

    lances = []

    def lancer(commande, **options):
        lances.append(commande)
        return types.SimpleNamespace(stdout="JavaScript, 2 carrières : 4,5 ms\n")

    monkeypatch.setattr(subprocess, "run", lancer)
    monkeypatch.setattr(sys, "argv", ["budget_calcul.py"])
    budget_calcul.main()
    assert [Path(commande[1]).name for commande in lances] == ["budget_calcul.mjs"]
    assert capsys.readouterr().out == "JavaScript, 2 carrières : 4,5 ms\n"


def test_le_routeur_du_site_est_hors_de_l_empreinte():
    """Le routeur du site, sorti d'``index.html`` dans son module (action 174),
    n'est lu d'aucun calcul : le pont ne l'importe pas. Hors de l'empreinte,
    comme le texte des pages, une retouche du site ne refait pas le coût."""
    import jumeaux

    importes = jumeaux.JavaScript(RACINE, jumeaux.fichiers_suivis()).fermeture(
        ["src/retraite_notionnelle/pont.mjs"])
    for du_site in ("moteur/js/routeur.js", "moteur/js/edition.js"):
        assert du_site not in importes
        assert not memoire.du_modele(du_site)


def test_le_portage_que_le_pont_fait_tourner_est_dans_l_empreinte():
    """La grille du coût se simule par le portage (action 161, étape 5) :
    l'empreinte lit chaque module que le pont importe — le moteur du portage,
    hors du texte des pages, qu'aucun n'importe —, et aucun ne lit, du paquet
    du jour, ce qu'il tient des seuls fichiers qu'elle ignore : les crédits
    des ministères et le compte des institutions du manifeste des sources,
    que le site seul montre (``pont.paquet_des_donnees``)."""
    import jumeaux

    importes = jumeaux.JavaScript(RACINE, jumeaux.fichiers_suivis()).fermeture(
        ["src/retraite_notionnelle/pont.mjs"])
    assert len(importes) > 50 and "moteur/js/simulateur.js" in importes
    assert [chemin for chemin in sorted(importes) if not memoire.du_modele(chemin)] == []
    for chemin in importes:
        texte = (RACINE / chemin).read_text(encoding="utf-8")
        assert not re.search(r"\b(?:credits_ministeres|institutions_citees)\b", texte), chemin


def test_l_empreinte_d_une_fiche_ignore_sa_seule_documentation():
    """Chaque fiche de règles, privée par le texte de ses champs documentaires
    (``memoire._sans_documentation``), se lit comme la fiche privée de ces
    champs : l'empreinte voit tout ce que les calculs en lisent, et rien
    d'autre."""
    import yaml

    fiches = [fiche for racine in (RACINE, RACINE / "proposition")
              for fiche in sorted((racine / "data" / "reference" / "regles").rglob("*.yaml"))]
    assert len(fiches) > 100
    for fiche in fiches:
        contenu = fiche.read_bytes()
        attendu = {cle: valeur for cle, valeur in yaml.safe_load(contenu).items()
                   if cle not in memoire.CHAMPS_DOCUMENTAIRES}
        assert yaml.safe_load(memoire._sans_documentation(contenu)) == attendu, fiche.name


def test_les_worktrees_partagent_la_memoire_du_depot_principal(tmp_path):
    """La clé et l'empreinte disent tout d'un calcul : un worktree neuf relit
    ce que le dépôt principal, ou un autre worktree, a déjà calculé."""
    depot = tmp_path / "depot"
    subprocess.run(["git", "init", "-q", str(depot)], check=True)
    subprocess.run(["git", "-C", str(depot), "-c", "user.name=Essai",
                    "-c", "user.email=essai@exemple.fr", "commit", "-q",
                    "--allow-empty", "-m", "amorce"], check=True)
    branche = tmp_path / "ailleurs" / "branche"
    subprocess.run(["git", "-C", str(depot), "worktree", "add", "-q", "--detach",
                    str(branche)], check=True)
    attendu = (depot / ".cache" / "calculs").resolve()
    assert memoire.dossier_commun(depot).resolve() == attendu
    assert memoire.dossier_commun(branche).resolve() == attendu
    seul = tmp_path / "seul"
    seul.mkdir()
    assert memoire.dossier_commun(seul) == seul / ".cache" / "calculs"


def test_l_empreinte_suit_les_sources_que_git_voit(monkeypatch, memoire_isolee, tmp_path):
    """Un fichier suivi, ou nouveau, change l'empreinte ; ce que git ignore, ou
    ce qu'aucun calcul ne lit, ne la change pas. Hors d'un dépôt, pas
    d'empreinte, et rien ne se garde."""
    depot = tmp_path / "depot"
    (depot / "src").mkdir(parents=True)
    (depot / "data" / "brut").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(depot)], check=True)
    (depot / ".gitignore").write_text("data/brut/*\n", encoding="utf-8")
    (depot / "src" / "modele.py").write_text("TAUX = 1\n", encoding="utf-8")
    monkeypatch.setattr(memoire_isolee, "RACINE_PROJET", depot)
    premiere = memoire_isolee.empreinte()
    assert premiere
    (depot / "data" / "brut" / "gros.csv").write_text("ignoré", encoding="utf-8")
    assert memoire_isolee.empreinte() == premiere
    for chemin in ("scripts/outil.py", "data/reference/legislation/journal_de_veille/e.yaml",
                   "data/sources.yaml", "data/CLAUDE.md"):
        (depot / chemin).parent.mkdir(parents=True, exist_ok=True)
        (depot / chemin).write_text("hors du modèle", encoding="utf-8")
    assert memoire_isolee.empreinte() == premiere
    (depot / "data" / "reference" / "regimes").mkdir(parents=True)
    (depot / "data" / "reference" / "regimes" / "r.yaml").write_text("taux: 1\n", encoding="utf-8")
    assert memoire_isolee.empreinte() != premiere
    (depot / "src" / "modele.py").write_text("TAUX = 2\n", encoding="utf-8")
    assert memoire_isolee.empreinte() != premiere
    fiche = depot / "data" / "reference" / "regles" / "f.yaml"
    fiche.parent.mkdir(parents=True)
    fiche.write_text("id: f\netat: approchee\nsources:\n  lu_le: 2026-10-01\n"
                     "versions:\n- id: v\n", encoding="utf-8")
    avec_fiche = memoire_isolee.empreinte()
    fiche.write_text("id: f\netat: fidele\nsources:\n  lu_le: 2026-10-14\n"
                     "versions:\n- id: v\n", encoding="utf-8")
    assert memoire_isolee.empreinte() == avec_fiche
    fiche.write_text("id: f\netat: fidele\nsources:\n  lu_le: 2026-10-14\n"
                     "versions:\n- id: w\n", encoding="utf-8")
    assert memoire_isolee.empreinte() != avec_fiche
    ailleurs = tmp_path / "ailleurs"
    ailleurs.mkdir()
    monkeypatch.setattr(memoire_isolee, "RACINE_PROJET", ailleurs)
    assert memoire_isolee.empreinte() is None


def test_l_empreinte_suit_le_portage(monkeypatch, memoire_isolee, tmp_path):
    """La grille du coût se simule par le portage (action 161, étape 5) :
    l'empreinte suit son moteur, hors du texte des pages, la fabrique du
    paquet du jour qu'il lit, et la version de node qui le fait tourner. Le
    reste du site, et les autres scripts, ne la changent pas."""
    depot = tmp_path / "depot"
    (depot / "src").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(depot)], check=True)
    (depot / "src" / "modele.py").write_text("TAUX = 1\n", encoding="utf-8")
    monkeypatch.setattr(memoire_isolee, "RACINE_PROJET", depot)
    premiere = memoire_isolee.empreinte()
    for chemin in ("moteur/js/pages.js", "moteur/style.css", "index.html",
                   "scripts/regenerer.py"):
        (depot / chemin).parent.mkdir(parents=True, exist_ok=True)
        (depot / chemin).write_text("hors du modèle", encoding="utf-8")
    assert memoire_isolee.empreinte() == premiere
    (depot / "moteur" / "js" / "regimes.js").write_text("export const TAUX = 1;\n",
                                                        encoding="utf-8")
    avec_le_moteur = memoire_isolee.empreinte()
    assert avec_le_moteur != premiere
    (depot / "scripts" / "construire_donnees.py").write_text("VERSION = 1\n", encoding="utf-8")
    avec_la_fabrique = memoire_isolee.empreinte()
    assert avec_la_fabrique != avec_le_moteur
    reel = subprocess.run

    def un_autre_node(commande, *arguments, **options):
        if commande[0] == "node":
            return subprocess.CompletedProcess(commande, 0, b"v0.0.0\n", b"")
        return reel(commande, *arguments, **options)

    monkeypatch.setattr(subprocess, "run", un_autre_node)
    assert memoire_isolee.empreinte() not in (premiere, avec_le_moteur, avec_la_fabrique)


def test_une_option_par_defaut_ecrite_ou_non_est_le_meme_cout(monkeypatch, memoire_isolee):
    """La clé du coût porte chaque option avec son défaut : « convention_recette »
    écrite ou non, c'est le même calcul ; une option inconnue est refusée."""
    from retraite_notionnelle.config import Parametres
    from retraite_notionnelle.cout import CONVENTION_ASSIETTE

    cles = []
    monkeypatch.setattr(memoire_isolee, "memoriser",
                        lambda cle, calcul: cles.append(memoire_isolee.nom(cle)))
    memoire_isolee.cout(Parametres())
    memoire_isolee.cout(Parametres(), convention_recette=CONVENTION_ASSIETTE)
    memoire_isolee.cout(Parametres(), comptes=False)
    assert cles[0] == cles[1] != cles[2]
    with pytest.raises(TypeError, match="options inconnues"):
        memoire_isolee.cout(Parametres(), assiete=False)


def test_le_contexte_du_site_lit_ses_couts_dans_la_memoire(monkeypatch, memoire_isolee):
    """La page Coût, les affirmations et le paquet lisent le coût du contexte :
    c'est celui que la mémoire garde, sous les règles du contexte, dérivé ou non."""
    from retraite_notionnelle.config import Parametres
    from retraite_notionnelle.contexte import Contexte

    demandes = []
    monkeypatch.setattr(memoire_isolee, "cout", lambda p: demandes.append(("cout", p)) or "c")
    monkeypatch.setattr(memoire_isolee, "avantages",
                        lambda p: demandes.append(("avantages", p)) or "a")
    contexte = Contexte()
    assert (contexte.cout(), contexte.avantages(), contexte.cout()) == ("c", "a", "c")
    derive = Parametres(taux_cotisation_liberal=0.2)
    assert contexte.pour(derive).cout() == "c"
    assert demandes == [("cout", contexte.base), ("avantages", contexte.base),
                        ("cout", derive)]


# -- l'instantané des données ---------------------------------------------------


def _table(chemin: Path, valeur: str) -> None:
    chemin.write_text(f"cle,annee,valeur,fiabilite\nx,2000,{valeur},haute\n",
                      encoding="utf-8")


def test_un_instantane_voit_les_donnees_de_son_debut(tmp_path):
    """Dans un instantané, un chargeur ne regarde le disque qu'une fois ; le
    calcul suivant relit ce qui a changé."""
    from retraite_notionnelle.donnees import chargement

    chemin = tmp_path / "table.csv"
    _table(chemin, "1.0")

    def lire():
        return chargement.charger_table_csv(chemin, ("cle", "annee"), "valeur")[0][("x", "2000")]

    with chargement.instantane():
        assert lire() == 1.0
        _table(chemin, "2.50")
        assert lire() == 1.0
        with chargement.instantane():            # imbriqué : celui du dehors
            assert lire() == 1.0
    assert lire() == 2.5


def test_un_instantane_ne_vaut_que_pour_son_fil(tmp_path):
    from concurrent.futures import ThreadPoolExecutor as Fils
    from retraite_notionnelle.donnees import chargement

    chemin = tmp_path / "table.csv"
    _table(chemin, "1.0")

    def lire():
        return chargement.charger_table_csv(chemin, ("cle", "annee"), "valeur")[0][("x", "2000")]

    with chargement.instantane():
        assert lire() == 1.0
        _table(chemin, "2.50")
        with Fils(1) as fil:
            assert fil.submit(lire).result() == 2.5
        assert lire() == 1.0


def test_un_chargeur_garde_sous_instantane_s_appelle_comme_avant_hors_de_lui():
    """Des arguments qui ne se hachent pas, ou nommés : l'appel passe tel quel."""
    from retraite_notionnelle.donnees import chargement

    appels = []

    @chargement.une_fois_par_instantane
    def chargeur(*args, **kwargs):
        appels.append((args, kwargs))
        return len(appels)

    assert chargeur(1) == 1 and chargeur(1) == 2            # hors d'un instantané
    with chargement.instantane():
        assert chargeur(1) == 3 and chargeur(1) == 3
        assert chargeur([1]) == 4 and chargeur([1]) == 5    # ne se hache pas
        assert chargeur(1, nom=2) == 6 and chargeur(1, nom=2) == 7
    assert chargeur(1) == 8


# -- le précalcul des chiffres ancrés -------------------------------------------


def _factices(monkeypatch) -> list[tuple]:
    """Deux calculs « lourds » qui se comptent et se gardent comme les vrais,
    et des mesures qui les lisent. Rend la liste des calculs faits."""
    faits = []

    def lourd_a(x):
        return memoire.memoriser(("factice_a", x),
                                 lambda: (faits.append(("a", x)), float(x) * 10)[1])

    def lourd_b():
        return memoire.memoriser(("factice_b",), lambda: (faits.append(("b",)), 10.0)[1])

    def qui_rattrape(**_):
        # Une mesure qui rattrape ses erreurs ne prend pas l'attente du
        # précalcul pour une réponse.
        try:
            return mesures_prose._lourd("_lourd_b")
        except Exception:        # noqa: BLE001
            return -1.0

    monkeypatch.setattr(mesures_prose, "_lourd_a", lourd_a, raising=False)
    monkeypatch.setattr(mesures_prose, "_lourd_b", lourd_b, raising=False)
    monkeypatch.setattr(mesures_prose, "MESURES", {
        "simple": lambda **r: float(r["n"]),
        "avec_a": lambda **r: mesures_prose._lourd("_lourd_a", r["x"]) * 2,
        "avec_deux": lambda **_: (mesures_prose._lourd("_lourd_a", "1")
                                  + mesures_prose._lourd("_lourd_b")),
        "qui_rattrape": qui_rattrape,
    })
    monkeypatch.setattr(mesures_prose, "_FAITS", {})
    monkeypatch.setattr(memoire, "empreinte", lambda: "e1")
    return faits


def test_une_campagne_fait_chaque_calcul_lourd_une_fois_et_d_avance(monkeypatch,
                                                                    memoire_isolee):
    """Les calculs lourds se découvrent et se font avant que le contrôle ne
    demande la première mesure ; une mesure qui en attend deux les a tous les
    deux, et aucune ne se calcule deux fois."""
    faits = _factices(monkeypatch)
    arguments = ["simple?n=4", "avec_a?x=1", "avec_a?x=2", "avec_deux", "qui_rattrape",
                 "avec_a?x=1"]
    with ThreadPoolExecutor(2) as pool, mesures_prose.campagne(arguments, pool):
        assert sorted(faits) == [("a", "1"), ("a", "2"), ("b",)]
        valeurs = [mesures_prose.mesurer(a) for a in arguments]
    assert valeurs == [4.0, 20.0, 40.0, 20.0, 10.0, 20.0]
    assert len(faits) == 3
    assert mesures_prose._VALEURS is None
    assert len(list((memoire_isolee.DOSSIER / "e1").glob("*.pickle"))) == 3


def test_ce_que_la_memoire_garde_ne_passe_pas_par_le_precalcul(monkeypatch, memoire_isolee):
    """Un calcul gardé se relit ici : le précalcul ne lance un processus que
    pour ce qui manque."""
    faits = _factices(monkeypatch)
    memoire.memoriser(("factice_b",), lambda: 10.0)
    soumis = []

    class Executeur(ThreadPoolExecutor):
        def submit(self, fonction, *arguments):
            soumis.append(arguments)
            return super().submit(fonction, *arguments)

    with Executeur(2) as pool, mesures_prose.campagne(["avec_deux"], pool):
        assert mesures_prose.mesurer("avec_deux") == 20.0
    assert soumis == [("_lourd_a", ("1",))]
    assert faits == [("a", "1")]


def test_un_calcul_qui_echoue_se_dit_a_la_demande(monkeypatch, memoire_isolee):
    """Le précalcul n'échoue jamais : la mesure en faute le dit quand le
    contrôle la demande, avec l'erreur du modèle, et les autres répondent."""
    _factices(monkeypatch)

    def casse():
        raise ValueError("modèle cassé")

    monkeypatch.setattr(mesures_prose, "_lourd_b",
                        lambda: memoire.memoriser(("factice_b",), casse))
    with ThreadPoolExecutor(2) as pool, \
            mesures_prose.campagne(["avec_deux", "simple?n=1"], pool):
        with pytest.raises(ValueError, match="modèle cassé"):
            mesures_prose.mesurer("avec_deux")
        assert mesures_prose.mesurer("simple?n=1") == 1.0


def test_un_processus_du_precalcul_retrouve_les_mesures():
    """Le précalcul lance ses processus à neuf (``spawn``) : ils retrouvent ce
    module, y calculent par son nom, et rendent ce qu'ils ont calculé."""
    with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
        rendu = pool.submit(mesures_prose._executer, "_parametres", ("", "", "")).result(
            timeout=300)
    assert rendu == mesures_prose._parametres("", "", "")


def test_le_controle_de_la_prose_ouvre_une_campagne_de_ses_mesures(monkeypatch, tmp_path):
    """Le contrôle passe à la campagne les mesures que les documents citent,
    hors des blocs de code, puis corrige ce qui a dérivé."""

    class Mesures:
        campagnes: list[list[str]] = []

        @contextmanager
        def campagne(self, arguments):
            self.campagnes.append(list(arguments))
            yield

        def mesurer(self, argument):
            return 12.0

    mesures = Mesures()
    monkeypatch.setattr(verifier_prose, "_mesures", lambda: mesures)
    monkeypatch.setattr(verifier_prose, "RACINE", tmp_path)
    (tmp_path / "doc.md").write_text(
        "# Doc\n\nIl en reste <!--chiffre:mesure(reste?n=1)-->11<!--/--> %.\n\n"
        "```\n<!--chiffre:mesure(cite)-->3<!--/-->\n```\n", encoding="utf-8")
    zonage = verifier_prose.Zonage({"fichiers": {"doc.md": {"defaut": "recit"}}})
    anomalies, reecrits = verifier_prose.controler(zonage, corriger=True)
    assert mesures.campagnes == [["reste?n=1"]]
    assert reecrits == ["doc.md"]
    assert "-->12<!--/--> %" in (tmp_path / "doc.md").read_text(encoding="utf-8")
    assert [a.genre for a in anomalies] == ["derive"]


class _Campagne:
    """Un double de ``mesures_prose``, qui note quand sa campagne s'ouvre."""

    def __init__(self, notes: list) -> None:
        self.notes = notes

    @contextmanager
    def campagne(self, arguments):
        self.notes.append(list(arguments))
        yield

    def mesurer(self, argument):
        return 12.0


@pytest.mark.parametrize("ancre, comptes", [
    ("portage(valeurs)-->3", 1), ("lignes(doc.md)-->4", 0)])
def test_le_compte_du_portage_part_avant_les_autres_calculs(
        monkeypatch, tmp_path, ancre, comptes):
    """``portage(…)`` fait simuler de nouveau chaque témoin à un processus node :
    dix-neuf secondes, que le contrôle attendait, tout le reste calculé (mesuré
    le 30 décembre 2026, action 135). Il part maintenant avant les mesures du
    modèle, qui se font pendant ce temps, et la sonde le relit. Un contrôle
    qu'aucun document n'y mène ne lance rien, et rien n'en reste à la fin."""
    notes, lances = [], []

    class Compte:
        def __init__(self, commande, **_):
            assert commande[0] == "node" and commande[1].endswith("comparer.mjs")
            notes.append("le compte part")
            lances.append(self)
            self.lu = False

        def communicate(self):
            self.lu = True
            return ("3 valeurs numériques, 3 identiques\n"
                    "écart relatif maximal : 0.0e+0\n", "")

        def poll(self):
            return 0 if self.lu else None

        def kill(self):
            pytest.fail("un compte lu n'a pas à s'arrêter")

    monkeypatch.setattr(verifier_prose, "_mesures", lambda: _Campagne(notes))
    monkeypatch.setattr(verifier_prose, "RACINE", tmp_path)
    monkeypatch.setattr(verifier_prose, "_PORTAGE", {})
    monkeypatch.setattr(verifier_prose.subprocess, "Popen", Compte)
    (tmp_path / "doc.md").write_text(
        "# Doc\n\nIl en reste <!--chiffre:mesure(reste?n=1)-->12<!--/--> %, et\n"
        f"<!--chiffre:{ancre}<!--/--> nombres.\n", encoding="utf-8")
    (tmp_path / "suite.md").write_text("# Suite\n", encoding="utf-8")
    zones = verifier_prose.verifier_zones
    monkeypatch.setattr(verifier_prose, "verifier_zones", lambda fichier, *reste: (
        notes.append(fichier), zones(fichier, *reste))[1])
    zonage = verifier_prose.Zonage({"fichiers": {
        "doc.md": {"defaut": "recit"}, "suite.md": {"defaut": "recit"}}})
    assert verifier_prose.controler(zonage, corriger=False) == ([], [])
    # Le document qui lit le compte passe le dernier : il l'attend moins.
    ordre = ["suite.md", "doc.md"] if comptes else ["doc.md", "suite.md"]
    assert notes == ["le compte part"] * comptes + [["reste?n=1"], *ordre]
    assert [compte.lu for compte in lances] == [True] * comptes


def test_un_compte_du_portage_que_rien_n_a_lu_s_arrete_avec_le_controle(monkeypatch, tmp_path):
    """Le contrôle qui s'interrompt n'en laisse pas un processus derrière lui."""
    arretes = []

    class Compte:
        def __init__(self, *_, **__):
            pass

        def kill(self):
            arretes.append("arrêté")

        def communicate(self):
            assert arretes, "lu sans avoir été arrêté"
            return "", ""

    @contextmanager
    def campagne(arguments):
        raise RuntimeError("le modèle casse")
        yield

    monkeypatch.setattr(verifier_prose, "_mesures",
                        lambda: type("Mesures", (), {"campagne": staticmethod(campagne)}))
    monkeypatch.setattr(verifier_prose, "RACINE", tmp_path)
    monkeypatch.setattr(verifier_prose, "_PORTAGE", {})
    monkeypatch.setattr(verifier_prose.subprocess, "Popen", Compte)
    (tmp_path / "doc.md").write_text(
        "# Doc\n\n<!--chiffre:mesure(reste)-->12<!--/--> % et "
        "<!--chiffre:portage(valeurs)-->3<!--/-->.\n", encoding="utf-8")
    zonage = verifier_prose.Zonage({"fichiers": {"doc.md": {"defaut": "recit"}}})
    with pytest.raises(RuntimeError, match="le modèle casse"):
        verifier_prose.controler(zonage, corriger=False)
    assert arretes == ["arrêté"]


def test_les_calculs_lourds_de_la_prose_se_font_seuls(monkeypatch, tmp_path):
    """``--calculs`` : les calculs que les mesures attendent, et que la mémoire
    garde, sans rien confronter ni écrire. C'est ce que la fabrique joue à
    blanc dès son début ; le contrôle entier y simulait pour rien, sur des
    témoins à refaire, ceux que ``portage(…)`` compte."""
    notes = []
    monkeypatch.setattr(verifier_prose, "_mesures", lambda: _Campagne(notes))
    monkeypatch.setattr(verifier_prose, "RACINE", tmp_path)
    monkeypatch.setattr(verifier_prose, "controler", lambda *_: pytest.fail("un contrôle"))
    monkeypatch.setattr(verifier_prose.subprocess, "Popen", lambda *_, **__: pytest.fail("node"))
    texte = ("# Doc\n\n<!--chiffre:mesure(reste?n=1)-->11<!--/--> % et "
             "<!--chiffre:portage(valeurs)-->7<!--/-->.\n")
    (tmp_path / "doc.md").write_text(texte, encoding="utf-8")
    monkeypatch.setattr(verifier_prose, "charger_zonage", lambda: verifier_prose.Zonage(
        {"fichiers": {"doc.md": {"defaut": "etat"}, "absent.md": {"defaut": "etat"}}}))
    monkeypatch.setattr(sys, "argv", ["verifier_prose.py", "--calculs"])
    assert verifier_prose.main() == 0
    assert notes == [["reste?n=1"]]
    assert (tmp_path / "doc.md").read_text(encoding="utf-8") == texte


def test_les_petits_chiffres_se_corrigent_sans_rien_calculer(monkeypatch, tmp_path):
    """``--legers`` corrige ce qui se lit — un décompte, un poids, les nombres que
    le portage confronte, comptés dans son témoin — et laisse à la fabrique ce
    que le modèle mesure et ce qu'une zone refuse. En décembre 2026, quatre
    secondes vagues de tests sur dix ne suivaient que de tels chiffres."""
    monkeypatch.setattr(verifier_prose, "RACINE", tmp_path)
    monkeypatch.setattr(verifier_prose, "_mesures", lambda: pytest.fail("le modèle"))
    monkeypatch.setattr(verifier_prose.subprocess, "run", lambda *_, **__: pytest.fail("node"))
    temoins = tmp_path / "tests" / "temoins"
    temoins.mkdir(parents=True)
    (temoins / "simulations.json").write_text(
        '{"a": {"resultat": {"x": [1, 2.5, null, true, "3"], "y": -4}}, "b": {"erreur": "non"}}',
        encoding="utf-8")
    avant = ("# Doc\n\n<!--chiffre:lignes(doc.md)-->99<!--/--> lignes et "
             "<!--chiffre:portage(valeurs)-->7<!--/--> nombres, dont "
             "<!--chiffre:portage(identiques)-->98<!--/--> % au bit près,\n"
             "<!--chiffre:mesure(reste)-->11<!--/--> % et 12 €.\n")
    (tmp_path / "doc.md").write_text(avant, encoding="utf-8")
    monkeypatch.setattr(verifier_prose, "charger_zonage", lambda: verifier_prose.Zonage(
        {"fichiers": {"doc.md": {"defaut": "etat"}, "absent.md": {"defaut": "etat"}}}))
    monkeypatch.setattr(sys, "argv", ["verifier_prose.py", "--legers"])
    assert verifier_prose.main() == 0
    assert (tmp_path / "doc.md").read_text(encoding="utf-8") == avant.replace(
        "-->99<", "-->4<").replace("-->7<", "-->3<")


# -- la mesure Lighthouse (action 174) ------------------------------------------


def test_lighthouse_audite_les_routes_que_visitent_les_ecrans():
    """Les dix routes de ``tests/test_ecrans.py``, dans leur ordre : les neuf
    pages, et les résultats du formulaire calculé tel qu'il s'ouvre. Ce que
    Lighthouse note est ce que le navigateur des tests mesure."""
    import test_ecrans

    assert lighthouse.ROUTES == test_ecrans.ROUTES
    assert [lighthouse.nom_de_route(route) for route in lighthouse.ROUTES] == [
        "accueil", "simuler", "resultats", "cout", "risque", "partager",
        "saviez-vous", "regimes", "cas-types", "avantages", "methode"]


def test_lighthouse_se_lance_a_sa_version_figee():
    """Lighthouse n'est pas une dépendance du dépôt : ``npx`` le tire à la
    version que le script fige. Le bureau est son préréglage ``desktop`` ; le
    mobile, son profil par défaut."""
    mobile = lighthouse.commande("https://exemple.org/", "cout/", "mobile", Path("m.json"))
    bureau = lighthouse.commande("https://exemple.org/", "cout/", "bureau", Path("b.json"))
    assert mobile[:3] == ["npx", "--yes", f"lighthouse@{lighthouse.VERSION}"]
    assert "https://exemple.org/cout/" in mobile
    assert "--output=json" in mobile and "--output-path=m.json" in mobile
    assert any(argument.startswith("--chrome-flags=--headless=new") for argument in mobile)
    assert "--preset=desktop" in bureau and "--preset=desktop" not in mobile


def test_lighthouse_ouvre_chaque_page_a_son_adresse():
    """Chaque page a son dossier (action 174) : une route est son adresse, relative
    à la racine du site. L'accueil est la racine ; le lecteur — sa carrière — va
    derrière le `#`, que le navigateur ne transmet pas."""
    racine = "https://g-pliberal.github.io/retraitecomptenotionelle/"
    adresses = [next(a for a in lighthouse.commande(racine, route, "mobile", Path("m.json"))
                     if a.startswith("https://"))
                for route in ("./", "simuler/", "cout/", "simuler/#naissance=1970-01-01")]
    assert adresses == [racine, f"{racine}simuler/", f"{racine}cout/",
                        f"{racine}simuler/#naissance=1970-01-01"]


def _rapport(notes: dict, audits: dict, references: dict) -> dict:
    """Un rapport Lighthouse réduit à ce que le relevé en lit."""
    return {
        "categories": {categorie: {"score": note, "auditRefs": references.get(categorie, [])}
                       for categorie, note in notes.items()},
        "audits": audits,
    }


def test_le_releve_lighthouse_dit_les_notes_et_les_audits_qui_les_baissent():
    """Une note sur cent par catégorie, les cinq métriques, et les audits qui
    pèsent dans une note et y échouent, chacun avec son premier élément
    fautif ou sa valeur. Un audit sans poids, ou sans objet, ne baisse
    aucune note : le relevé le tait."""
    rapport = _rapport(
        {"performance": 0.59, "accessibility": 0.97, "best-practices": 1, "seo": 1,
         "agentic-browsing": 1},
        {
            "first-contentful-paint": {"score": 0.03, "displayValue": "6.3\u00a0s"},
            "largest-contentful-paint": {"score": 0, "displayValue": "10.5\u00a0s"},
            "cumulative-layout-shift": {"score": 1, "displayValue": "0"},
            "color-contrast": {"score": 0, "details": {"items": [
                {"node": {"selector": "span.ecart"}}, {"node": {"selector": "span.autre"}}]}},
            "aria-allowed-role": {"score": 0},
            "llms-txt": {"score": None},
        },
        {"performance": [{"id": "first-contentful-paint", "weight": 10},
                         {"id": "largest-contentful-paint", "weight": 25},
                         {"id": "cumulative-layout-shift", "weight": 25}],
         "accessibility": [{"id": "color-contrast", "weight": 7},
                           {"id": "aria-allowed-role", "weight": 0}],
         "agentic-browsing": [{"id": "llms-txt", "weight": 0}]},
    )
    releve = lighthouse.relever(rapport, "mobile", "/simuler?x=1")
    assert releve.notes == {"performance": 59, "accessibility": 97, "best-practices": 100,
                            "seo": 100, "agentic-browsing": 100}
    assert releve.metriques == {"FCP": "6.3 s", "LCP": "10.5 s", "TBT": "—", "CLS": "0",
                                "SI": "—"}
    assert releve.defauts == [
        ("performance", "first-contentful-paint", "6.3 s"),
        ("performance", "largest-contentful-paint", "10.5 s"),
        ("accessibility", "color-contrast", "span.ecart"),
    ]


def test_le_resume_lighthouse_tient_une_ligne_par_route_et_profil():
    """Le tableau des notes, une ligne par profil et par route, puis les
    audits en défaut ; une route dont le rapport manque le dit."""
    pleine = dict.fromkeys(lighthouse.CATEGORIES, 100)
    releves = [
        lighthouse.Releve("mobile", "./", {**pleine, "performance": 35},
                          dict.fromkeys(lighthouse.METRIQUES.values(), "1 s"),
                          [("performance", "largest-contentful-paint", "10.5 s")]),
        lighthouse.Releve("bureau", "cout/", None, {}, []),
    ]
    texte = lighthouse.resumer(releves)
    assert "| mobile | accueil | 35 | 100 | 100 | 100 | 100 | 1 s | 1 s | 1 s | 1 s | 1 s |" in texte
    assert "| bureau | cout | pas de rapport |" in texte
    assert "mobile accueil, performance : largest-contentful-paint (10.5 s)" in texte


def test_lighthouse_ne_se_dit_satisfait_que_de_notes_pleines():
    """``--verifier`` sort en erreur dès qu'une note manque ou n'est pas pleine."""
    pleine = dict.fromkeys(lighthouse.CATEGORIES, 100)
    assert lighthouse.code_de_sortie([lighthouse.Releve("mobile", "./", pleine, {}, [])]) == 0
    assert lighthouse.code_de_sortie([
        lighthouse.Releve("mobile", "./", pleine, {}, []),
        lighthouse.Releve("bureau", "./", {**pleine, "performance": 99}, {}, []),
    ]) == 1
    assert lighthouse.code_de_sortie([lighthouse.Releve("bureau", "./", None, {}, [])]) == 1


def test_lighthouse_lance_les_audits_un_a_un_et_relit_leurs_rapports(tmp_path):
    """Un audit après l'autre : en parallèle, leurs mesures de performance se
    gêneraient. Chaque rapport se range sous son profil et le nom de sa
    route ; un audit qui n'écrit rien laisse sa route sans notes."""
    lancees = []

    def executer(commande, **options):
        lancees.append(commande)
        sortie = Path(next(a for a in commande if a.startswith("--output-path="))
                      .split("=", 1)[1])
        if "https://exemple.org/cout/" not in commande:
            sortie.write_text(json.dumps(_rapport(
                dict.fromkeys(lighthouse.CATEGORIES, 1), {}, {})), encoding="utf-8")
        return subprocess.CompletedProcess(commande, 0)

    releves = lighthouse.auditer("https://exemple.org/", ["mobile", "bureau"],
                                 ["./", "cout/"], tmp_path, executer=executer)
    assert [(r.profil, r.route) for r in releves] == [
        ("mobile", "./"), ("mobile", "cout/"), ("bureau", "./"), ("bureau", "cout/")]
    assert len(lancees) == 4
    assert (tmp_path / "bureau" / "accueil.json").exists()
    assert releves[0].notes["seo"] == 100 and releves[1].notes is None


def test_le_serveur_local_compresse_comme_github_pages(tmp_path):
    """Servi d'ici, l'arbre se transfère compressé, comme GitHub Pages le
    sert : sans quoi la performance se mesurerait sur cinq fois plus d'octets.
    Un navigateur qui ne demande pas la compression reçoit le fichier tel
    quel."""
    feuille = tmp_path / "style.css"
    feuille.write_text("body { color: red; }\n" * 200, encoding="utf-8")
    ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with lighthouse.servir(tmp_path) as adresse:
        demande = urllib.request.Request(adresse + "style.css",
                                         headers={"Accept-Encoding": "gzip"})
        with ouvreur.open(demande) as reponse:
            assert reponse.headers["Content-Encoding"] == "gzip"
            assert gzip.decompress(reponse.read()) == feuille.read_bytes()
        with ouvreur.open(adresse + "style.css") as reponse:
            assert reponse.headers.get("Content-Encoding") is None
            assert reponse.read() == feuille.read_bytes()


def test_lighthouse_trouve_le_chromium_des_sessions(tmp_path, monkeypatch):
    """Celui que désigne ``CHROME_PATH``, la variable de Lighthouse, puis
    ``NAVIGATEUR``, celle des tests, puis le Chromium de Playwright que les
    sessions Claude Code préinstallent."""
    for variable in ("CHROME_PATH", "NAVIGATEUR"):
        monkeypatch.delenv(variable, raising=False)
    chrome = tmp_path / "chromium-1243" / "chrome-linux64" / "chrome"
    chrome.parent.mkdir(parents=True)
    chrome.write_text("", encoding="utf-8")
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path))
    assert lighthouse.navigateur() == str(chrome)
    monkeypatch.setenv("NAVIGATEUR", "/le/navigateur/des/tests")
    assert lighthouse.navigateur() == "/le/navigateur/des/tests"
    monkeypatch.setenv("CHROME_PATH", "/celui/de/lighthouse")
    assert lighthouse.navigateur() == "/celui/de/lighthouse"



def test_le_tableau_de_bord_compte_les_reponses_dues_aux_lois_modifiees():
    """Sixième cliquet de la note de décision 0009 : le tableau de bord donne
    le compte des rédactions sans réponse — celles inscrites après la pose,
    avec la première échéance, et la dette d'avant la pose, que le cliquet
    tient en deux nombres."""
    from datetime import date

    import tableau_de_bord

    muette = {"dit": None, "echeance": None}
    citee = {"dit": "a_rattacher", "echeance": None}
    nouvelle = {"dit": None, "echeance": date(2026, 12, 7)}
    sans_reponse = {"a": [muette, citee, nouvelle], "b": [citee, {**nouvelle,
                                                                   "echeance": date(2026, 12, 14)}]}
    cliquet = {"citees_sans_reponse": 435, "sans_un_mot": 83}
    assert tableau_de_bord.loi_modifiee(sans_reponse, cliquet) == (
        "- **La loi modifiée** (note de décision 0009, sixième cliquet) : 2 rédactions "
        "inscrites depuis la pose attendent la réponse d'une fiche, la suite avertit après "
        "le 2026-12-07 ; et, d'avant la pose, 1 dont la fiche ne dit rien et 2 qu'elle "
        "cite sans y répondre, que le cliquet tient à 83 et 435 au plus "
        "(`python scripts/textes.py --sans-reponse`).")


def test_le_hook_de_fin_de_tour_laisse_le_temps_de_refaire_le_paquet():
    """Le paquet refait sans mémoire des calculs tenait 2 min 48 s le
    21 novembre 2026, avant le filet, qui joue sous la minute : les deux
    minutes d'avant interrompaient le hook à chaque tour, et le paquet ne se
    refaisait jamais. Dix minutes laissent la marge."""
    reglages = json.loads((RACINE / ".claude" / "settings.json").read_text(encoding="utf-8"))
    for evenement in ("Stop", "StopFailure"):
        (hook,) = [h for bloc in reglages["hooks"][evenement] for h in bloc["hooks"]
                   if "pousser.sh" in h["command"]]
        assert hook["timeout"] >= 600, evenement
