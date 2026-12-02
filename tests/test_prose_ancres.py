"""Chaque ancre de la prose qui lit le dépôt y trouve ce qu'elle cite.

Le 2 décembre 2026, un envoi CNBF retire de ``cnbf.yaml`` la ligne de
cotisation de 2004 ; ``docs/limites/4-regimes-incomplets.md`` l'ancrait
encore (« ``du=2004-01-01`` désigne 0 entrées »). La suite rapide était
verte : le contrôle de la prose (``test_prose.py``, la fabrique) recalcule
aussi les mesures du modèle, deux minutes, et ne se joue que sur GitHub, où
main est tombé rouge. Ce fichier-ci ne recalcule rien du modèle : il demande
seulement aux sondes qui lisent un fichier du dépôt si elles répondent, en
quelques secondes, dans la suite rapide et dans le filet d'avant l'envoi
(``tests/filet_avant_envoi.txt``). Que la valeur ait bougé, la fabrique le
corrige ; qu'elle ne réponde plus, personne ne le corrige à sa place.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def _charger():
    if "verifier_prose" in sys.modules:
        return sys.modules["verifier_prose"]
    chemin = RACINE / "scripts" / "verifier_prose.py"
    specification = importlib.util.spec_from_file_location("verifier_prose", chemin)
    module = importlib.util.module_from_spec(specification)
    sys.modules["verifier_prose"] = module
    specification.loader.exec_module(module)
    return module


verifier_prose = _charger()


def test_une_ancre_qui_designe_une_entree_absente_ne_repond_pas(tmp_path, monkeypatch):
    donnees = tmp_path / "regime.yaml"
    donnees.write_text("cotisation:\n  taux: 10\n", encoding="utf-8")
    texte = (f"Le taux, <!--chiffre:valeur({donnees}:cotisation.taux)-->10 %<!--/-->, "
             f"et l'autre, <!--chiffre:valeur({donnees}:cotisation.forfait)-->17 €<!--/-->.\n")
    muettes = verifier_prose.ancres_muettes("doc.md", texte)
    assert [(a.ligne, a.genre) for a in muettes] == [(1, "sonde")]
    assert "cotisation.forfait" in muettes[0].message


def test_les_sondes_du_modele_ne_sont_pas_interrogees(monkeypatch):
    def interdite(argument):
        raise AssertionError(f"sonde du modèle interrogée : {argument}")

    for nom in ("mesure", "portage", "tests", "difference"):
        monkeypatch.setitem(verifier_prose.SONDES, nom, interdite)
    texte = ("<!--chiffre:mesure(cout?annee=2070)-->3 %<!--/--> "
             "<!--chiffre:portage(valeurs)-->12 valeurs<!--/--> "
             "<!--chiffre:tests()-->9 tests<!--/--> "
             "<!--chiffre:difference(mesure:a;mesure:b)-->2 ans<!--/-->\n")
    assert verifier_prose.ancres_muettes("doc.md", texte) == []


def test_une_sonde_inconnue_se_signale():
    muettes = verifier_prose.ancres_muettes("doc.md", "<!--chiffre:valuer(x)-->3 %<!--/-->\n")
    assert [a.genre for a in muettes] == ["sonde"]


def test_chaque_ancre_qui_lit_le_depot_y_trouve_ce_qu_elle_cite():
    zonage = verifier_prose.charger_zonage()
    muettes = []
    for fichier in verifier_prose.documents(zonage):
        chemin = RACINE / fichier
        if chemin.exists():
            muettes += verifier_prose.ancres_muettes(fichier, chemin.read_text(encoding="utf-8"))
    assert not muettes, "\n".join(f"{a.fichier}:{a.ligne}: {a.message}" for a in muettes)
