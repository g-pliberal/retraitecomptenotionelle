"""Les registres écrits à la main où chaque fiche de régime ajoute son bloc.

Deux intégrations de régimes différents ajoutaient leur bloc au même endroit
— à la fin de leur famille — et git y voyait un conflit (étude du 3 décembre
2026, « Faire avancer trois fiches de front » : la CANSSM et la CCI de Roubaix
dans les articles pivots). Rangés par ordre alphabétique dans chaque famille,
les blocs de deux régimes tombent à deux endroits différents.
"""
from __future__ import annotations

import re

from retraite_notionnelle.config import RACINE_DONNEES

PIVOTS = RACINE_DONNEES / "reference" / "regimes" / "pivots.yaml"


def _familles(texte: str) -> list[list[str]]:
    """Les régimes de chaque famille (``  # --- …``), dans l'ordre du fichier."""
    familles: list[list[str]] = [[]]
    for ligne in texte.splitlines():
        if ligne.startswith("  # ---"):
            familles.append([])
        elif trouve := re.match(r"  ([a-z0-9_]+):$", ligne):
            familles[-1].append(trouve.group(1))
    return [f for f in familles if f]


def test_les_articles_pivots_sont_ranges_par_ordre_alphabetique_dans_chaque_famille():
    familles = _familles(PIVOTS.read_text(encoding="utf-8"))
    assert len(familles) > 3
    for regimes in familles:
        assert regimes == sorted(regimes), (
            f"{PIVOTS.name} : un régime se range à sa place alphabétique dans sa "
            f"famille, non à la fin ({regimes})")


def test_les_registres_que_chaque_fiche_ecrit_se_verifient_avant_l_envoi():
    """Le 3 décembre 2026, main a rougi d'une fiche oubliée dans le routage
    des statuts et dans les articles pivots (``test_donnees.py``), que la
    suite rapide ne joue pas. Avec plusieurs chantiers de front, un rouge en
    arrête plusieurs : la cohérence des registres se joue au filet d'avant
    envoi (``scripts/pousser.sh``), sur le travail de tous réuni."""
    from retraite_notionnelle.config import RACINE_DONNEES

    filet = (RACINE_DONNEES.parent / "tests" / "filet_avant_envoi.txt").read_text(
        encoding="utf-8")
    lots = [ligne.split() for ligne in filet.splitlines()
            if ligne.strip() and not ligne.startswith("#")]
    au_filet = {test for lot in lots for test in lot}
    assert {"tests/test_donnees.py", "tests/test_registres_ranges.py"} <= au_filet
