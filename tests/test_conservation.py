"""Rien de perdu (docs/architecture.md, § 12) : ce qui est gelé se retrouve.

Les phases 1 à 8 ont déplacé la documentation et les registres sans changer
un résultat, et les domaines en déplacent encore. Ce test joue le filet de
``scripts/conservation.py`` : les paragraphes des archives, des notes de
décision et des versions de l'architecture, et les entrées des registres, que
la référence figée tient, doivent se retrouver quelque part dans le dépôt. Une
archive réécrite y apparaît comme perdue : une archive est gelée.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))

import conservation  # noqa: E402


def test_rien_de_ce_qui_est_gele_ne_se_perd():
    pertes = conservation.verifier()
    assert not pertes, "\n".join(pertes)


def test_sur_le_depot_les_registres_restent_gardes_sans_geler_la_prose(tmp_path, monkeypatch):
    """En autonomie, aucune entrée de registre (sources, régimes, réformes,
    référents) ne peut disparaître sans bruit ; en revanche, corriger ou
    nettoyer un paragraphe de prose périmé ne bloque plus le dépôt."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "data" / "reference" / "prose").mkdir(parents=True)
    (tmp_path / conservation.ZONES).write_text(
        "fichiers:\n  docs/recit.md:\n    defaut: recit\n", encoding="utf-8")
    recit = tmp_path / "docs" / "recit.md"
    recit.write_text("# Récit\n\nUne ancienne phrase devenue fausse.\n", encoding="utf-8")
    registre = tmp_path / "data" / "sources.yaml"
    registre.write_text("institutions:\n  insee:\n    jeux:\n      - id: ipc\n", encoding="utf-8")
    arbre = conservation.Arbre(racine=tmp_path)
    ref_fichier = tmp_path / "conservation.json"
    ref_fichier.write_text(json.dumps(conservation.figer(arbre)), encoding="utf-8")
    monkeypatch.setattr(conservation, "REFERENCE", ref_fichier)
    monkeypatch.setattr(conservation, "RACINE", tmp_path)

    # Réécrire la prose ne bloque pas le contrôle par défaut du dépôt...
    recit.write_text("# Récit\n\nLa phrase corrigée et sourcée.\n", encoding="utf-8")
    assert conservation.verifier() == []

    # ... mais perdre une entrée de registre bloque toujours immédiatement.
    registre.write_text("institutions:\n  insee:\n    jeux: []\n", encoding="utf-8")
    pertes = conservation.verifier()
    assert any("ipc" in perte for perte in pertes), pertes


def test_sur_le_depot_les_archives_et_les_decisions_ne_s_effacent_pas(tmp_path, monkeypatch):
    """Une archive, une note de décision, une version de l'architecture ne se
    corrigent pas : elles disent ce qui a été, et leur effacement bloque l'envoi,
    à la demande du propriétaire (27 septembre 2026, version 5.13 de
    l'architecture). Le récit qu'un document vivant porte encore se corrige ; déplacé
    vers une archive, un paragraphe gardé se retrouve."""
    gardes = ["docs/archives/ancien.md", "docs/decisions/0001-un-choix.md",
              "docs/architecture/versions/2027-01-01-un-domaine.md", "docs/architecture.md"]
    (tmp_path / "data" / "reference" / "prose").mkdir(parents=True)
    (tmp_path / conservation.ZONES).write_text(
        "fichiers:\n  docs/recit.md:\n    defaut: recit\n"
        "  docs/architecture.md:\n    defaut: recit\n", encoding="utf-8")
    for chemin in [*gardes, "docs/recit.md"]:
        fichier = tmp_path / chemin
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(f"# {fichier.stem}\n\nCe que dit {chemin}.\n\nLa suite.\n",
                           encoding="utf-8")
    reference = tmp_path / "conservation.json"
    reference.write_text(json.dumps(conservation.figer(conservation.Arbre(racine=tmp_path))),
                         encoding="utf-8")
    monkeypatch.setattr(conservation, "REFERENCE", reference)
    monkeypatch.setattr(conservation, "RACINE", tmp_path)
    assert conservation.verifier() == []

    def sans(chemin: str) -> str:
        texte = (tmp_path / chemin).read_text(encoding="utf-8")
        (tmp_path / chemin).write_text(texte.replace(f"Ce que dit {chemin}.\n\n", ""),
                                       encoding="utf-8")
        return texte

    sans("docs/recit.md")
    assert conservation.verifier() == []
    for chemin in gardes:
        texte = sans(chemin)
        pertes = conservation.verifier()
        assert len(pertes) == 1 and pertes[0].startswith(chemin), (chemin, pertes)
        (tmp_path / "docs" / "archives" / "deplace.md").write_text(texte, encoding="utf-8")
        assert conservation.verifier() == [], chemin
        (tmp_path / "docs" / "archives" / "deplace.md").unlink()
        (tmp_path / chemin).write_text(texte, encoding="utf-8")


def test_un_paragraphe_deplace_se_reconnait():
    """Aux blancs, aux dièses d'un titre et aux valeurs des chiffres ancrés près,
    que `verifier_prose.py --corriger` récrit ; au mot près, pas davantage."""
    empreinte = conservation.empreinte
    assert empreinte("### 26. Confronter   le scénario 1") == empreinte(
        "## 26. Confronter le\nscénario 1")
    assert empreinte("les <!--chiffre:tests()-->2513<!--/--> tests") == empreinte(
        "les <!--chiffre:tests()-->2514<!--/--> tests")
    assert empreinte("un mot") != empreinte("un autre mot")


def test_un_bloc_de_code_est_un_seul_paragraphe():
    texte = "# Titre\nAvant.\n\n```bash\nune ligne\n\n# pas un titre\n```\n\nAprès.\n"
    blocs = [bloc for _, _, bloc in conservation.paragraphes(texte)]
    assert blocs == ["# Titre", "Avant.", "```bash\nune ligne\n\n# pas un titre\n```",
                     "Après."]


def test_une_action_en_cours_n_est_pas_gelee():
    """Une action `en cours` de la feuille de route s'écrit encore ; une action
    close ne se réécrit plus."""
    texte = ("## Journal\n\n### 1. Une action faite — `fait`\n\nFigée.\n\n"
             "### 2. Une action ouverte — `en cours`\n\nVivante.\n\n"
             "```\n# un commentaire, pas un titre\n```\n\n"
             "### Une note sous l'action\n\nVivante aussi.\n\n"
             "### 3. Une action abandonnée — `abandonnée`\n\nFigée aussi.\n")
    lignes = texte.split("\n")
    vivantes = [lignes[n - 1] for n in sorted(conservation._vivantes(texte))]
    assert "Vivante." in vivantes and "Vivante aussi." in vivantes
    assert "Figée." not in vivantes and "Figée aussi." not in vivantes


def test_un_bloc_produit_n_est_pas_gele(tmp_path):
    """Ce qu'un script écrit entre ses repères (`blocs_produits`) change avec le
    modèle, même dans un récit : le filet ne le gèle pas. Collé au repère, le
    tableau ne commence pas par une barre ; ceux de `docs/chiffrage_plf.md`
    étaient gelés, et la première correction qui déplaçait leurs chiffres les
    disait perdus. La prose autour reste gelée."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "data" / "reference" / "prose").mkdir(parents=True)
    (tmp_path / conservation.ZONES).write_text(
        "fichiers:\n  docs/avis.md:\n    defaut: recit\n    blocs_produits: [annuel]\n",
        encoding="utf-8")
    avis = tmp_path / "docs" / "avis.md"
    avis.write_text("# Avis\n\nLe coût est tenable.\n\n<!-- annuel:debut -->\n"
                    "| Année | Pensions |\n|---|---:|\n| 2026 | 8,50 |\n"
                    "<!-- annuel:fin -->\n", encoding="utf-8")
    arbre = conservation.Arbre(racine=tmp_path)
    reference = conservation.figer(arbre)
    assert reference["paragraphes"] == {"docs/avis.md": {"Avis": [
        conservation.empreinte("# Avis"), conservation.empreinte("Le coût est tenable.")]}}
    avis.write_text(avis.read_text(encoding="utf-8").replace("8,50", "8,49"),
                    encoding="utf-8")
    assert conservation.verifier(reference, arbre) == []
    avis.write_text(avis.read_text(encoding="utf-8").replace("tenable", "intenable"),
                    encoding="utf-8")
    assert conservation.verifier(reference, arbre)


def test_le_filet_voit_un_recit_perdu_et_le_retrouve_archive(tmp_path):
    """Sur un dépôt miniature : un paragraphe de récit supprimé est perdu ;
    déplacé dans une archive, il est retrouvé ; un paragraphe d'état peut
    changer sans rien perdre."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "data" / "reference" / "prose").mkdir(parents=True)
    (tmp_path / conservation.ZONES).write_text(
        "fichiers:\n  docs/journal.md:\n    defaut: recit\n"
        "    sections:\n      Aujourd'hui: etat\n", encoding="utf-8")
    journal = tmp_path / "docs" / "journal.md"
    journal.write_text("# Journal\n\nLe 3 mars, on a trouvé une erreur.\n\n"
                       "## Aujourd'hui\n\nTout va bien.\n", encoding="utf-8")
    arbre = conservation.Arbre(racine=tmp_path)
    reference = conservation.figer(arbre)
    assert conservation.verifier(reference, arbre) == []

    journal.write_text("# Journal\n\n## Aujourd'hui\n\nTout va mieux.\n", encoding="utf-8")
    (pertes,) = conservation.verifier(reference, arbre)
    assert "docs/journal.md" in pertes and "Journal" in pertes

    (tmp_path / "docs" / "archives").mkdir()
    (tmp_path / "docs" / "archives" / "journal.md").write_text(
        "# Journal, archivé\n\nLe 3 mars, on a trouvé une erreur.\n", encoding="utf-8")
    assert conservation.verifier(reference, arbre) == []


def test_un_document_tenu_par_son_test_n_est_pas_gele(tmp_path):
    """Le parcours de présentation suit les pages qu'il décrit, et
    `tests/test_parcours.py` l'y oblige : déclaré `recit`, il était gelé, et
    chaque chiffre qui bougeait sur une page le disait perdu, la suite ne
    reverdissant qu'en acceptant des pertes. `zones.yaml` le dit désormais
    `tenu`, par ce test, et le filet ne le gèle plus. Rien n'est relâché
    autour : un `tenu` dont le test manque, ou ne nomme pas le document, se
    gèle comme un récit ; le récit qu'il enclave, le récit voisin et une
    archive, même dite `tenu`, restent gelés."""
    (tmp_path / "data" / "reference" / "prose").mkdir(parents=True)
    (tmp_path / conservation.ZONES).write_text(
        "fichiers:\n"
        "  docs/parcours.md:\n    defaut: tenu\n    test: tests/test_parcours.py\n"
        "    paragraphes_recit: ['Le 3 mars']\n"
        "  docs/journal.md:\n    defaut: recit\n"
        "  docs/archives/parcours.md:\n    defaut: tenu\n    test: tests/test_parcours.py\n",
        encoding="utf-8")
    (tmp_path / "docs" / "archives").mkdir(parents=True)
    parcours = tmp_path / "docs" / "parcours.md"
    parcours.write_text("# Parcours\n\nLa page affiche 1 515 €.\n\n"
                        "Le 3 mars, on l'a présenté.\n", encoding="utf-8")
    journal = tmp_path / "docs" / "journal.md"
    journal.write_text("# Journal\n\nLa page affichait 1 569 €.\n", encoding="utf-8")
    archive = tmp_path / "docs" / "archives" / "parcours.md"
    archive.write_text("# Parcours, archivé\n\nLa page affichait 1 602 €.\n",
                       encoding="utf-8")
    arbre = conservation.Arbre(racine=tmp_path)
    (tmp_path / "tests").mkdir()
    test = tmp_path / "tests" / "test_parcours.py"
    for texte in (None, "ARBRE = 'docs/autre.md'\n"):
        if texte is not None:
            test.write_text(texte, encoding="utf-8")
        assert conservation.empreinte("La page affiche 1 515 €.") in conservation.figer(
            arbre)["paragraphes"]["docs/parcours.md"]["Parcours"]

    test.write_text("PARCOURS = 'docs/parcours.md'\n", encoding="utf-8")
    reference = conservation.figer(arbre)
    assert reference["paragraphes"]["docs/parcours.md"] == {
        "Parcours": [conservation.empreinte("Le 3 mars, on l'a présenté.")]}
    assert set(reference["paragraphes"]) == {
        "docs/parcours.md", "docs/journal.md", "docs/archives/parcours.md"}
    parcours.write_text(parcours.read_text(encoding="utf-8").replace("1 515", "1 498"),
                        encoding="utf-8")
    assert conservation.verifier(reference, arbre) == []
    for fichier, gele in ((parcours, "présenté"), (journal, "1 569"), (archive, "1 602")):
        texte = fichier.read_text(encoding="utf-8")
        fichier.write_text(texte.replace(gele, "récrit"), encoding="utf-8")
        assert conservation.verifier(reference, arbre), fichier.name
        fichier.write_text(texte, encoding="utf-8")


def test_une_version_de_l_architecture_est_gelee_des_son_fichier_ecrit(tmp_path):
    """Depuis l'action 149, une version de l'architecture a son fichier : un
    récit, que le filet gèle sans que `zones.yaml` le déclare — chaque
    version l'y déclarerait, et deux sessions y écriraient de nouveau au même
    endroit. Une note de la feuille de route, elle, vit tant que son action
    est ouverte."""
    (tmp_path / "data" / "reference" / "prose").mkdir(parents=True)
    (tmp_path / conservation.ZONES).write_text("fichiers: {}\n", encoding="utf-8")
    version = tmp_path / conservation.VERSIONS / "2026-10-06-un-sujet.md"
    version.parent.mkdir(parents=True)
    version.write_text("# Version du 6 octobre 2026 : un sujet\n\nCe qui change.\n",
                       encoding="utf-8")
    note = tmp_path / "docs" / "feuille_de_route" / "149" / "2026-10-06-etape.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Action 149 : une étape\n\nVivante.\n", encoding="utf-8")
    arbre = conservation.Arbre(racine=tmp_path)
    reference = conservation.figer(arbre)
    assert reference["paragraphes"] == {
        f"{conservation.VERSIONS}/2026-10-06-un-sujet.md": {
            "Version du 6 octobre 2026 : un sujet": [
                conservation.empreinte("# Version du 6 octobre 2026 : un sujet"),
                conservation.empreinte("Ce qui change.")]}}
    version.write_text(version.read_text(encoding="utf-8").replace("change", "changeait"),
                       encoding="utf-8")
    assert conservation.verifier(reference, arbre)


def test_une_regle_de_claude_md_se_retrouve_puce_par_puce(tmp_path):
    """Action 135, étape 3 du contexte : les règles de `CLAUDE.md` partent une
    à une vers les consignes des dossiers, que Claude Code ne charge qu'à la
    première lecture d'un de leurs fichiers. Une liste n'est qu'un paragraphe :
    `--depuis` la retrouve puce par puce, en puce d'une autre liste ou en
    paragraphe, et dit laquelle manque. Un dossier caché, qui est à
    l'outillage, ne compte pas."""
    avant, apres = tmp_path / "avant", tmp_path / "apres"
    for racine in (avant, apres):
        (racine / "data" / "reference" / "prose").mkdir(parents=True)
        (racine / conservation.ZONES).write_text("fichiers: {}\n", encoding="utf-8")
    (avant / "CLAUDE.md").write_text(
        "# Règles\n\n- **Une.** Pour tous.\n- **Deux.** Pour le modèle,\n"
        "  sur deux lignes.\n- **Trois.** Pour les données.\n", encoding="utf-8")
    (apres / "CLAUDE.md").write_text("# Règles\n\n- **Une.** Pour tous.\n",
                                     encoding="utf-8")
    for dossier, texte in (("src", "1. **Deux.** Pour le modèle, sur deux lignes.\n"),
                           ("data", "**Trois.** Pour les données.\n")):
        (apres / dossier).mkdir(exist_ok=True)
        (apres / dossier / "CLAUDE.md").write_text(f"# {dossier}\n\n{texte}",
                                                   encoding="utf-8")
    assert conservation.Arbre(racine=apres).documents() == [
        "CLAUDE.md", "data/CLAUDE.md", "src/CLAUDE.md"]
    assert conservation.pertes_entre(conservation.Arbre(racine=avant),
                                     conservation.Arbre(racine=apres)) == []

    (apres / ".claude").mkdir()
    (apres / ".claude" / "CLAUDE.md").write_text("**Trois.** Pour les données.\n", encoding="utf-8")
    (apres / "data" / "CLAUDE.md").write_text("# data\n\n**Trois.** Pour la donnée.\n",
                                              encoding="utf-8")
    assert conservation.pertes_entre(conservation.Arbre(racine=avant),
                                     conservation.Arbre(racine=apres)) == [
        "CLAUDE.md:6 : **Trois.** Pour les données."]


def test_une_regle_a_portee_de_chemin_est_une_consigne(tmp_path):
    """Action 135, « `CLAUDE.md` sous 200 lignes » : ce qui ne vaut que pour
    des fichiers épars — la prose, la documentation, la suite — quitte la
    racine pour une règle à portée de chemin, `.claude/rules/<sujet>.md`, que
    Claude Code ne charge qu'à la lecture ou à l'écriture d'un fichier qui lui
    répond (sa documentation, `memory.md`, « Organize rules with
    `.claude/rules/` » : « All `.md` files are discovered recursively »).
    C'est une consigne comme celle d'un dossier, et `--depuis` y retrouve la
    règle partie de la racine. Le reste de `.claude/` — un skill, un agent,
    la copie du dépôt qu'un poste loge sous `worktrees/` — reste à
    l'outillage."""
    for chemin, attendu in ((".claude/rules/prose.md", True),
                            (".claude/rules/site/tests.md", True),
                            ("src/CLAUDE.md", True),
                            (".claude/rules/prose.txt", False),
                            (".claude/CLAUDE.md", False),
                            (".claude/skills/orchestration/SKILL.md", False),
                            (".claude/worktrees/copie/.claude/rules/prose.md", False),
                            ("docs/.claude/rules/prose.md", False)):
        assert conservation.consigne(chemin) is attendu, chemin

    avant, apres = tmp_path / "avant", tmp_path / "apres"
    for racine in (avant, apres):
        (racine / "data" / "reference" / "prose").mkdir(parents=True)
        (racine / conservation.ZONES).write_text("fichiers: {}\n", encoding="utf-8")
    (avant / "CLAUDE.md").write_text(
        "# Règles\n\n- **Une.** Pour tous.\n- **Deux.** Pour la prose.\n"
        "- **Trois.** Pour la suite.\n- **Quatre.** Pour l'orchestration.\n",
        encoding="utf-8")
    (apres / "CLAUDE.md").write_text("# Règles\n\n- **Une.** Pour tous.\n",
                                     encoding="utf-8")
    regles = apres / ".claude" / "rules"
    (regles / "site").mkdir(parents=True)
    (regles / "prose.md").write_text(
        '---\npaths:\n  - "docs/**"\n---\n\n# La prose\n\n- **Deux.** Pour la prose.\n',
        encoding="utf-8")
    (regles / "site" / "tests.md").write_text("**Trois.** Pour la suite.\n",
                                              encoding="utf-8")
    skill = apres / ".claude" / "skills" / "orchestration"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("**Quatre.** Pour l'orchestration.\n",
                                    encoding="utf-8")
    assert conservation.Arbre(racine=apres).documents() == [
        ".claude/rules/prose.md", ".claude/rules/site/tests.md", "CLAUDE.md"]
    assert conservation.pertes_entre(conservation.Arbre(racine=avant),
                                     conservation.Arbre(racine=apres)) == [
        "CLAUDE.md:6 : **Quatre.** Pour l'orchestration."]
