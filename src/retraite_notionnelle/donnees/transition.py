"""La transition des pensions en cours de la proposition, telle que sa fiche
l'écrit : en combien d'années la baisse se fait, et le sort de chaque caisse
que la bascule n'absorbe pas.

La règle ne s'applique qu'en JavaScript (``RevalorisationServie`` de
``moteur/js/revalorisation.js``) ; ce module ne fait que lire sa table, pour le
paquet du site et pour les tests qui la confrontent à la projection des
réserves (:mod:`~retraite_notionnelle.integration_complementaires`).
"""

from __future__ import annotations

from pathlib import Path

from .chargement import charger_yaml

#: La fiche, sous ``data/``.
FICHE = (Path("reference") / "regles" / "proposition"
         / "transition_des_pensions_en_cours.yaml")
#: Quand la baisse des pensions d'une caisse commence : à la bascule, pour
#: celles que l'État fixe ; à son entrée au compte, pour l'Agirc-Arrco.
DEBUTS = ("a_la_bascule", "a_l_entree")


def transition_des_pensions_en_cours(racine_donnees: Path) -> dict:
    """``annees_de_baisse``, et ``caisses_a_part`` : de chaque régime qui ne
    rejoint pas le compte à la bascule, l'année de son entrée — ``None`` s'il
    tient au-delà de la projection — et si sa baisse l'attend."""
    (version,) = charger_yaml(racine_donnees / FICHE)["versions"]
    parametres = version["contenu"]["parametres"]
    caisses: dict[str, dict] = {}
    for ligne in parametres["caisses_a_part"]:
        entree, baisse = ligne["entree"], ligne["baisse"]
        if baisse not in DEBUTS:
            raise ValueError(f"{FICHE.name} : début de baisse inconnu : {baisse!r}")
        if baisse == "a_l_entree" and entree is None:
            raise ValueError(f"{FICHE.name} : une baisse qui attend l'entrée veut une année")
        for regime in ligne["regimes"]:
            if regime in caisses:
                raise ValueError(f"{FICHE.name} : {regime} y est deux fois")
            caisses[regime] = {"entree": entree, "baisse_a_l_entree": baisse == "a_l_entree"}
    return {"annees_de_baisse": int(parametres["annees_de_baisse"]), "caisses_a_part": caisses}
