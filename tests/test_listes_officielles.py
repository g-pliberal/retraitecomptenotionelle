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

Les cinq dernières listes ont d'abord été comparées à l'œil : un sigle, au bas de
celle des impôts, a échappé à la lecture (UCREPPSA, les salariés des assurances).
Une liste se recopie donc ici avant qu'on dise ce qu'elle apprend.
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
    # Site de l'Assurance retraite, « Régimes spéciaux de retraite » : ses puces.
    "assurance_retraite": 19,
    # BOI-ANNX-000341 : du « I » au « IV - Divers », une ligne par catégorie.
    "impots_france_italie": 42,
    # Budget de 2026, tableau 6 : sept subventions et sept compensations.
    "budget_2026_protection_sociale": 14,
    # Décret n° 93-426, article 2 : trente-sept organismes, puis les communes et
    # les établissements publics des trois départements d'Alsace-Moselle.
    "fonds_special_1993": 43,
    # Décret n° 84-104, article 2 : ce que la liste de 1993 ne nomme plus.
    "fonds_special_1984": 4,
}

#: Ce qu'une ligne nomme et qui n'a pas de fiche (``sans_fiche``). Un trou de plus
#: se déclare ici : il ne s'ouvre pas sans qu'on le voie.
SANS_FICHE = {
    "assurance_retraite": ["Chambres de commerce et d'industrie de Colmar, de Strasbourg, "
                           "de Toulon, de la Moselle"],
}

#: Ce que chaque caisse versait en 1993 au fonds spécial d'allocation vieillesse,
#: en francs, « pour chacun des avantages de vieillesse » qu'elle servait (décret
#: n° 93-426, article 1er ; code de la sécurité sociale, D. 814-23).
FRANCS_PAR_PENSION = 219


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


def test_ce_qui_n_a_pas_de_fiche_se_declare(listes):
    sans = {}
    for code, liste in listes.items():
        for ligne in liste["lignes"]:
            if "sans_fiche" in ligne:
                sans.setdefault(code, []).append(ligne["nom"])
                assert len(ligne["sans_fiche"].split()) >= 4, (code, ligne["nom"])
    assert sans == SANS_FICHE


def test_le_decret_de_1993_compte_les_pensions_de_chaque_caisse(listes, fiches):
    """Une caisse versait 219 F par pension servie : chaque montant en est un
    multiple, ce qui prouve la recopie, et dit combien de retraités avaient deux
    fiches dont personne ne publie l'effectif."""
    pensions: dict[str, int] = {}
    caisses = 0
    for ligne in listes["fonds_special_1993"]["lignes"]:
        francs = ligne["francs"]
        montants = francs if isinstance(francs, dict) else {ligne["nom"]: francs}
        for nom, montant in montants.items():
            assert montant % FRANCS_PAR_PENSION == 0, nom
        caisses += len(montants)
        regime, = ligne["regimes"]
        pensions[regime] = pensions.get(regime, 0) + sum(montants.values()) // FRANCS_PAR_PENSION
    assert caisses == 115
    assert pensions["regime_general"] == 7_939_526
    for regime in ("caisses_locales_alsace_moselle", "cantonniers_etat"):
        compte = f"{pensions[regime]:,}".replace(",", " ")
        assert f"{compte} pensions" in fiches[regime]["effectifsManquent"], (regime, compte)


def test_les_assurances_sont_a_la_fiche_des_regimes_integres(fiches):
    """« IV - Divers : UCREPPSA », dit la liste des impôts : l'union des caisses
    du personnel des sociétés d'assurances. Son régime, fermé au 31 décembre 1995,
    paie encore ; la société qui en garde les provisions compte ses retraités."""
    fiche = fiches["regimes_professionnels_integres"]
    assert "des assurances" in fiche["pour"]
    # www.sacra.fr, « Bénéficiaires au 31 décembre 2025 » : 56 236 retraités,
    # une rente mensuelle moyenne de 190 €.
    assert "56 236 retraités" in fiche["effectifsManquent"]
    assert "190 € par mois" in fiche["effectifsManquent"]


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
