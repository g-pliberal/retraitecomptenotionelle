"""Les fiches de régime confrontées, ligne à ligne, aux listes officielles.

Le propriétaire, le 25 décembre 2026 : « Est-ce qu'on a les bons régimes de retraite ? On
avait déjà des erreurs en fusionnant ou en séparant des régimes. » Les
vérifications d'avant partaient de nos fiches, et ne voyaient donc ni un régime
absent, ni deux régimes que nous seuls réunissions. Celle-ci part des listes que
l'État publie : ``data/reference/regimes/_listes_officielles.yaml`` en recopie
chaque ligne, avec la fiche qui la porte ou la raison pour laquelle ce n'est pas
un régime de retraite.

Trois fautes la font rougir : une ligne sans réponse, c'est un régime oublié ;
deux lignes d'une même liste sur une seule fiche, ou une ligne sur une fiche qui
en réunit d'autres, c'est une fusion que la source ne fait pas ; un régime
qu'aucune liste ne nomme et dont rien ne dit d'où il vient, c'est peut-être une
séparation de trop.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.caisses_du_site import bulles
from retraite_notionnelle.donnees.chargement import charger_yaml
from retraite_notionnelle.donnees.regimes import charger_inventaire

FICHIER = RACINE_DONNEES / "reference" / "regimes" / "_listes_officielles.yaml"

#: Les listes qu'on relit, et le nombre de leurs lignes, compté dans la source.
LISTES = {
    # Annexe 1 du PLFSS 2027, tableau 2, p. 23 : trente et une lignes.
    "plfss_2027_annexe_1": 31,
    # L. 134-3 : le 1°, le 2°, et les douze lettres du 3°, de a à l.
    "css_l_134_3": 14,
    # Convention du GIP, 3° : trente-cinq membres.
    "gip_union_retraite": 35,
    # PAP 2023, programme 198, p. 35 : les trois lignes de la colonne « Régime ».
    "budget_2023_programme_198": 3,
    # PAP 2027, programme 195 : ses neuf actions.
    "budget_2027_programme_195": 9,
    # R. 711-1 : du 1° au 10°.
    "css_r_711_1": 10,
}


@pytest.fixture(scope="module")
def listes() -> dict:
    return {liste["code"]: liste for liste in charger_yaml(FICHIER)["listes"]}


@pytest.fixture(scope="module")
def fiches() -> dict:
    """Le bloc de chaque fiche de la page, par code de régime."""
    return {bulle["regime"]: bulle for bulle in bulles(RACINE_DONNEES).values()}


def test_chaque_liste_est_recopiee_en_entier(listes):
    assert set(LISTES) <= set(listes)
    for code, nombre in LISTES.items():
        assert len(listes[code]["lignes"]) == nombre, code
    for code, liste in listes.items():
        assert liste["titre"] and liste["source"], code
        noms = [ligne["nom"] for ligne in liste["lignes"]]
        assert len(set(noms)) == len(noms), code


def test_chaque_ligne_a_sa_fiche_ou_dit_pourquoi_elle_n_est_pas_un_regime(listes):
    connus = {ligne.code for ligne in charger_inventaire(RACINE_DONNEES)}
    for code, liste in listes.items():
        for ligne in liste["lignes"]:
            assert ("regimes" in ligne) != ("hors" in ligne), (code, ligne["nom"])
            assert set(ligne.get("regimes") or ()) <= connus, (code, ligne["nom"])
            assert ligne.get("regimes") or len(ligne["hors"].split()) >= 4, (code, ligne["nom"])


def test_deux_lignes_d_une_liste_ne_tombent_pas_sur_la_meme_fiche(listes):
    """La source les compte à part : la fiche qui les réunirait les fusionne à
    tort. C'est ce qui était arrivé aux chemins de fer d'Afrique du Nord et aux
    régies d'outre-mer, i et j de l'article L. 134-3."""
    for code, liste in listes.items():
        portees: dict[str, str] = {}
        for ligne in liste["lignes"]:
            for regime in ligne.get("regimes") or ():
                if "ensemble" in ligne:
                    continue
                assert regime not in portees, (code, portees.get(regime), ligne["nom"])
                portees[regime] = ligne["nom"]


def test_une_ligne_ne_tombe_pas_sur_une_fiche_qui_en_reunit_d_autres(listes, fiches):
    """La préfecture du Haut-Rhin a sa ligne aux Comptes de la Sécurité sociale :
    la ranger parmi les collectivités d'Alsace-Moselle, que personne ne compte,
    effaçait un régime que l'État compte."""
    for code, liste in listes.items():
        for ligne in liste["lignes"]:
            for regime in ligne.get("regimes") or ():
                if fiches.get(regime, {}).get("reunit"):
                    assert "ensemble" in ligne, (code, ligne["nom"], regime)


def test_chaque_regime_est_nomme_par_une_liste_ou_dit_d_ou_il_vient(listes, fiches):
    """Un régime que rien d'officiel ne nomme serait une séparation de trop, ou
    une invention : ceux que ces listes ne portent pas disent leur texte."""
    nommes = {regime for liste in listes.values() for ligne in liste["lignes"]
              for regime in ligne.get("regimes") or ()}
    ailleurs = charger_yaml(FICHIER)["nommes_ailleurs"]
    regimes = {code for code, bulle in fiches.items() if bulle.get("role") in (None, "ferme")}
    assert regimes - nommes == set(ailleurs), (
        "sans liste ni texte : " + ", ".join(sorted(regimes - nommes - set(ailleurs)))
        + " ; à retirer : " + ", ".join(sorted(set(ailleurs) & nommes)))
    for code, texte in ailleurs.items():
        assert len(texte.split()) >= 4, code
