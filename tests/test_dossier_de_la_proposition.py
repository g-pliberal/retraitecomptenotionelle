"""Ce qui est au parti tient dans un dossier, ``proposition/``.

Action 200, étape 2. Le dépôt porte deux choses : un outil que chacun peut
reprendre, le droit en vigueur et la théorie des comptes notionnels, et la
proposition d'un parti, posée dessus. Ce qui n'est qu'à elle est sous
``proposition/``, au chemin qu'il aurait à la racine du dépôt : son univers, ses
couches, ses fiches, ses documents, ses études. Ce fichier tient la frontière
des deux côtés : rien de ce qui calcule les scénarios 1 à 5 n'est dans ce
dossier, et rien qui n'est qu'au parti ne reste dehors.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.droits_contrefactuels import DROITS
from retraite_notionnelle.noyau import carte, univers

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "proposition"
DONNEES_DU_MODELE = RACINE_DONNEES / "reference"
DONNEES_DU_DOSSIER = DOSSIER / "data" / "reference"
#: Ce que le dossier a en propre : son mode d'emploi, et les consignes d'une session.
PROPRES = {"LISEZ-MOI.md", "CLAUDE.md"}


def _noms(dossier: Path) -> set[str]:
    return {chemin.stem for chemin in dossier.glob("*.yaml")}


def _suivis(*chemins: str) -> list[str]:
    """Les fichiers que git suit sous ces chemins, ou qu'il verrait."""
    return subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *chemins],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout.split("\0")[:-1]


def test_sans_le_dossier_restent_le_droit_reel_et_les_quatre_comptes_purs(tmp_path):
    """Les univers, les couches et les fiches du modèle se lisent seuls, et le
    contrôle n'y trouve rien à redire, le texte de la proposition absent : leurs
    motifs ne citent que celui de la théorie. Qui reprend l'outil n'a pas besoin
    de la proposition, et peut poser la sienne."""
    seules = {"dossier": DONNEES_DU_MODELE / "univers",
              "dossier_couches": DONNEES_DU_MODELE / "couches",
              "fiches_proposees": tmp_path / "aucune"}
    lus = univers.charger(**seules)
    assert [(u.numero, cle) for cle, u in lus.items()] == [
        (1, "actuel"), (2, "notionnel_retroactif"), (3, "notionnel_prospectif"),
        (4, "notionnel_retroactif_employeur"), (5, "notionnel_prospectif_employeur")]
    aucun_texte = tmp_path / "aucun_texte.md"
    aucun_texte.write_text("", encoding="utf-8")
    assert univers.controler(**seules, proposition=aucun_texte) == []
    assert carte.controler(fiches_proposees=tmp_path / "aucune") == []


def test_rien_de_la_proposition_ne_reste_dans_les_donnees_du_modele():
    """Chaque couche du modèle sert un scénario théorique ou un droit
    contrefactuel, et chaque fiche ajoutée au droit réel y est de la théorie."""
    theoriques = {c for cle, u in univers.charger().items() if u.numero <= 5
                  for c in u.couches} - {univers.DROIT_REEL}
    contrefactuelles = {c for pile in DROITS.values() for c in pile}
    assert _noms(DONNEES_DU_MODELE / "couches") == theoriques | contrefactuelles
    assert {c.parent for c in carte.REGLES.rglob("*.yaml")} == {carte.REGLES, carte.THEORIE}
    assert not list(DONNEES_DU_MODELE.glob("variantes/*"))


def test_le_dossier_ne_porte_que_la_proposition():
    """Aucun scénario théorique n'a besoin d'un fichier du dossier, et chaque
    couche, chaque fiche du dossier sert la proposition ou une de ses études."""
    tous = univers.charger()
    a_elle = [u for u in (*tous.values(), *univers.charger(univers.VARIANTES).values())
              if u.numero == 6 or "regime_unique" in u.couches]
    couches, fiches = _noms(DONNEES_DU_DOSSIER / "couches"), set(carte.fiches_de_la_proposition())
    assert _noms(DONNEES_DU_DOSSIER / "univers") == {"notionnel_liberal"}
    assert couches == {c for u in a_elle for c in u.couches} - {
        c for cle, u in tous.items() if u.numero <= 5 for c in u.couches}
    assert fiches == {f for u in a_elle for f in u.ajoutees} - set(carte.fiches_de_la_theorie())


def test_un_ancien_chemin_se_retrouve_sous_le_dossier():
    """Les notes et les archives citent les fichiers là où ils étaient, et ne se
    réécrivent pas : ``docs/chiffrage_plf.md`` y est devenu
    ``proposition/docs/chiffrage_plf.md``. Aucun fichier n'est donc aux deux
    endroits, et aucun ne tient à un autre chemin."""
    relatifs = [Path(nom).relative_to("proposition") for nom in _suivis("proposition")
                if (RACINE / nom).is_file()]
    assert len(relatifs) > 30
    for relatif in relatifs:
        if relatif.as_posix() in PROPRES:
            continue
        assert relatif.parts[0] in ("data", "docs", "scripts"), relatif
        assert not (RACINE / relatif).exists(), f"{relatif} est aux deux endroits"


def test_aucun_document_ni_script_du_parti_ne_reste_dehors():
    """Les présentations aux adhérents, le programme, son chiffrage, son
    intégration au site du parti, et les études de son scénario."""
    a_lui = re.compile(r"adherent|partiliberal|_plf\.|programme|scenario_6|taux_unique"
                       r"|proposition|\.pptx$")
    dehors = [nom for nom in _suivis("docs", "scripts")
              if Path(nom).parent.as_posix() in ("docs", "scripts") and a_lui.search(nom)
              and (RACINE / nom).is_file()]
    assert dehors == []


def test_le_mode_d_emploi_du_dossier_ne_cite_que_ce_qui_existe():
    """Ce que c'est, comment il se branche, et ce qui est au parti et reste
    ailleurs : chaque chemin cité mène quelque part."""
    texte = (DOSSIER / "LISEZ-MOI.md").read_text(encoding="utf-8")
    cites = set(re.findall(r"`([\w.-]+/[\w./-]*)`", texte))
    assert len(cites) > 15
    absents = sorted(c for c in cites if not ((DOSSIER / c).exists() or (RACINE / c).exists()))
    assert absents == []
