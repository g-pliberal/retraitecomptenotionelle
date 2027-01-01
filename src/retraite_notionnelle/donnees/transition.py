"""La transition de la proposition, telle que sa fiche l'écrit : en combien
d'années une pension passe au compte, et l'année où chaque caisse que la
bascule n'absorbe pas y entre.

La règle ne s'applique qu'en JavaScript (``Transition`` de
``moteur/js/transition.js``) ; ce module ne fait que lire sa table, pour le
paquet du site et pour les tests qui la confrontent à la projection des
réserves (:mod:`~retraite_notionnelle.integration_complementaires`).
"""

from __future__ import annotations

from pathlib import Path

from ..config import RACINE_PROPOSITION
from .chargement import charger_yaml

FICHE = (RACINE_PROPOSITION / "data" / "reference" / "regles" / "proposition"
         / "transition_des_pensions_en_cours.yaml")


def transition_des_pensions_en_cours(fiche: Path = FICHE) -> dict:
    """``annees_de_baisse``, et ``caisses_a_part`` : de chaque régime qui
    n'entre pas au compte à la bascule, l'année de son entrée, ``None`` s'il
    tient au-delà de la projection."""
    (version,) = charger_yaml(fiche)["versions"]
    parametres = version["contenu"]["parametres"]
    caisses: dict[str, int | None] = {}
    for ligne in parametres["caisses_a_part"]:
        for regime in ligne["regimes"]:
            if regime in caisses:
                raise ValueError(f"{fiche.name} : {regime} y est deux fois")
            caisses[regime] = ligne["entree"]
    return {"annees_de_baisse": int(parametres["annees_de_baisse"]), "caisses_a_part": caisses}
