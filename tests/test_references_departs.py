"""Premières liquidations de profils synthétiques, sans lancer la grille du coût."""
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture(scope="module")
def references():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import references_departs

        yield references_departs


def _ligne(generation, age, mois=1, poids_65=1.0, poids_67=1.0):
    return SimpleNamespace(generation=generation, annee=generation + age, mois=mois,
                           age_mois=12 * age + mois - 1, poids_65=poids_65, poids_67=poids_67)


def test_le_cor_pese_les_mois_par_les_profils_a_65_ans(references):
    lignes = [_ligne(1974, 62, 7, poids_65=1, poids_67=5),
              _ligne(1974, 65, 1, poids_65=3, poids_67=0)]
    # Un quart part à 62 ans et demi, les autres à 65 ans.
    assert references.ages_cor(lignes)[1974] == pytest.approx((64.375, 64.41704), abs=1e-5)


def test_le_cor_ne_comble_pas_les_generations_absentes(references):
    ages = references.ages_cor(_ligne(g, 63) for g in range(1928, 2002))
    assert list(ages) == [*range(1930, 1942, 2), *range(1942, 2001)]
    assert ages[1954] == pytest.approx((63, 61.7647))
    assert references.ages_cor([_ligne(1974, 63, poids_65=0)]) == {}


def test_la_premiere_liquidation_se_lit_en_age_revolu_chez_les_survivants(references):
    lignes = [_ligne(1953, 54, 12, poids_67=1), _ligne(1953, 55, 1, poids_67=2),
              _ligne(1953, 59, 12, poids_67=3), _ligne(1953, 61, 1, poids_67=4)]
    classes = references.classes_drees(lignes)
    assert classes[1953, "moins_55"] == (10, 3)
    assert classes[1953, "55"] == (20, 4)
    assert classes[1953, "56_59"] == (30, 10)
    assert classes[1953, "60"] == (0, 16)
    assert classes[1953, "61"] == (40, 38)
    # Les arrondis du tableau 1 de la fiche 16 sont conservés.
    assert sum(drees for _, drees in classes.values()) == 102


def test_les_classes_de_fin_changent_entre_le_graphique_et_le_tableau(references):
    lignes = [_ligne(g, age, mois) for g in range(1930, 1955)
              for age, mois in ((64, 12), (65, 1), (66, 12), (67, 1))]
    classes = references.classes_drees(lignes)
    assert {g for g, _ in classes} == {*range(1930, 1953, 2), 1953}
    assert classes[1952, "63_64"] == (25, 6)
    assert classes[1952, "65"] == (25, 12)
    assert classes[1952, "66_plus"] == (50, 4)
    assert classes[1953, "63_65"] == (50, 13)
    assert classes[1953, "66"] == (25, 11)
    assert classes[1953, "67_plus"] == (25, 1)


def test_le_flux_de_2024_compte_les_naissances_tardives_de_la_meme_generation(references):
    # Pour les natifs de janvier, les départs ont lieu en novembre 2024,
    # novembre 2023, janvier 2023 et janvier 2025. Avec douze mois de naissance,
    # 2/12 du premier profil et 10/12 du second partent en 2024.
    lignes = [_ligne(1962, 62, 11), _ligne(1962, 61, 11, poids_65=2, poids_67=0),
              _ligne(1962, 61), _ligne(1962, 63)]
    flux, drees, stock, cor = references.taux_2024(lignes)[62]
    assert flux == pytest.approx(100 * 22 / 60)
    assert stock == pytest.approx(100 * 38 / 60)
    assert drees == 24.52
    assert cor == pytest.approx(48.12)


def test_les_taux_sont_rapportes_aux_personnes_de_chaque_age(references):
    taux = references.taux_2024(_ligne(2024 - age, age, 12) for age in range(49, 72))
    assert list(taux) == list(range(50, 71))
    assert taux[50] == pytest.approx((100 / 12, 0.03, 100 / 12, 0.88))
    assert taux[70] == pytest.approx((100 / 12, 0.34, 100 / 12, 99.07))
    assert sum(flux for _, flux, _, _ in taux.values()) == pytest.approx(81.31)


def test_la_figure_4_7_compare_des_cumuls_aux_seuls_ages_publies(references):
    lignes = [_ligne(g, 61, 7) for g in range(1940, 1963)]
    avant = references.avant_age_legal(lignes, etaler_naissances=False)
    apres = references.avant_age_legal(lignes)
    assert len(apres) == 5 * 19 + 8 + 6
    assert (1954, 61) not in apres and (1960, 62) not in apres
    assert avant[1960, 61] == pytest.approx((100, 26.07))
    assert apres[1960, 61] == pytest.approx((50, 26.07))
    assert apres[1960, 60] == pytest.approx((0, 18.9))
