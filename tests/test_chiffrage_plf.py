"""Le chiffrage budgétaire : ce que ses tableaux additionnent, et sur quelle base.

``tests/test_prose.py`` tient le document à jour du modèle ; ces tests tiennent
ce que ses lignes veulent dire. Les trois ont une histoire : jusqu'au
23 septembre 2026, le document appelait « solde public » le solde de la seule
retraite, comptait des dépenses de l'État parmi les prélèvements obligatoires,
et cumulait son tableau F sur une autre base de dépense que ses tableaux
annuels.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "proposition" / "scripts"))

import chiffrage_plf  # noqa: E402

LIBERAL = chiffrage_plf.LIBERAL


@pytest.fixture(scope="module")
def retro() -> chiffrage_plf.Chiffrage:
    return chiffrage_plf.Chiffrage(False)


def test_les_recettes_retirees_se_decomposent_sans_reste(retro):
    """Cotisations, impôts affectés, versements de l'État et de la branche
    famille, et ce que l'assurance chômage et l'assurance maladie cotisent à la
    place du fonds de solidarité : les quatre « dont » du fait central font le
    tout, chaque année.
    Un poste qu'on cesserait de reconduire sans l'y ranger ferait un reste, et
    le tableau cesserait de dire d'où vient l'écart."""
    for annee in retro.annees:
        # La TVA à taux unique n'est pas une recette retirée mais ajoutée : le
        # fait central la met sur sa ligne, hors des quatre « dont ».
        total = (retro.recettes(annee) - retro.tva(annee)
                 - retro.solde[annee].ressources_de("actuel"))
        dont = (retro.retire(annee, "cotisations")
                + retro.retire(annee, "impots_et_taxes")
                - retro.retire(annee, "impots_tva")
                + retro.versements_publics_retires(annee)
                + retro.cotisations_des_assurances(annee))
        assert dont == pytest.approx(total, abs=1e-12), annee
        # Ce que l'État et la branche famille cessent de verser est un retrait,
        # et il est de l'ordre de deux points de PIB.
        assert -0.03 < retro.versements_publics_retires(annee) < -0.015, annee
        # Le fonds de solidarité versait 15,2 Md€ en 2024, un demi-point de PIB.
        assert 0.004 < retro.cotisations_des_assurances(annee) < 0.006, annee


def test_les_prelevements_ne_comptent_pas_les_depenses_de_l_etat(retro):
    """La contribution d'équilibre de l'État employeur et ses subventions sont
    des dépenses de son budget : le tableau E les montre à part, hors des
    prélèvements, et tout ce que la retraite reçoit se retrouve dans l'une des
    trois colonnes — prélèvements, versements de l'État, et le reste
    (transferts d'autres organismes, produits divers)."""
    for annee in chiffrage_plf.ANNEES_PRELEVEMENTS:
        postes = retro.solde[annee].postes_ressources("actuel")
        assert retro.prelevements_actuels(annee) == pytest.approx(
            postes["cotisations"] + postes["impots_et_taxes"])
        reste = postes["transferts"] + postes["autres_produits"]
        # Au millième de point de PIB : le COR publie ses postes arrondis, et
        # leur somme ne redonne son total qu'à cet arrondi près.
        assert (retro.prelevements_actuels(annee) + retro.versements_etat(annee)
                + reste) == pytest.approx(retro.solde[annee].ressources_de("actuel"),
                                          abs=1e-5)


def test_le_pilier_obligatoire_ne_se_prend_que_sur_qui_verse_le_taux_unique(retro):
    """Les 5 % viennent avec les 18 % (décision 156 du programme) : en 2026, chez les
    seuls fonctionnaires, agriculteurs et agents des régimes spéciaux, un huitième
    des revenus d'activité ; en 2030 chez les salariés du privé, quatre cinquièmes
    avec eux. Le chiffrage les prenait sur toute l'assiette dès 2026, 80 Md € au
    lieu de 8, et comptait avec eux les cotisations qu'une caisse encore à part
    garde au-delà du taux unique. Les libéraux, dont les caisses restent à part,
    pèsent un point de plus depuis que leur cas type gagne 1,9 salaire moyen : les
    parts de 2030 et de 2070 étaient de 0,82 et de 0,93."""
    for annee, part in ((2026, 0.12), (2029, 0.11), (2030, 0.81), (2070, 0.92)):
        solde = retro.solde[annee]
        assiette = solde.ressources / solde.taux_prelevement * solde.facteur_assiette
        assert retro.pilier_obligatoire(annee) / (0.05 * assiette) == pytest.approx(
            part, abs=0.01), annee
    lignes = chiffrage_plf.tableau_prelevements(retro).split("\n")
    assert "| Cotisations (sc. 6) | Pilier obligatoire 5 % (sc. 6) | LVT (sc. 6) |" in lignes[0]


def test_le_tableau_f_cumule_les_ecarts_des_tableaux_annuels(retro):
    """L'économie cumulée est la somme des écarts annuels que les tableaux A et
    B affichent, en part de PIB, ramenés aux euros constants — la base du COR,
    et non la dépense que le modèle projette lui-même, plus haute de trois
    points de PIB en 2070, qui la surestimait d'environ neuf pour cent.

    *Le 5 octobre 2026*, la trajectoire de la page Coût a pris elle aussi la
    dépense du COR (action 147) : les deux calculs coïncident désormais, et le
    test tient cette coïncidence plutôt que leur écart."""
    attendu = sum(
        (retro.pensions(annee) - retro.solde[annee].depense("actuel"))
        * retro.avenir[annee].pib * retro.avenir[annee].coefficient_constants
        for annee in retro.annees)
    assert retro.cumul_depense - retro.cumul_depense_actuel == pytest.approx(attendu)
    projetee = sum(retro.avenir[annee].cout_constants(LIBERAL)
                   - retro.avenir[annee].cout_constants("actuel")
                   for annee in retro.annees)
    assert projetee == pytest.approx(attendu, rel=1e-9)
