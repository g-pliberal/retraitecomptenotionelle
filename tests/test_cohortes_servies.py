"""Une même génération pour la pension de l'année et le stock au 31 décembre."""

from types import SimpleNamespace

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.population import CohortesServies, Population


@pytest.fixture
def cohortes():
    def effectif(age, annee):
        # Ni l'âge voisin ni la dernière pyramide recopiée ne sont disponibles.
        return {(63, 2069): 100, (64, 2070): 90, (48, 2070): 42}.get((age, annee), 0)

    def courbe(age, annee, sexe):
        assert (age, annee, sexe) == (64, 2070, None)
        return (1, 0.8)

    return CohortesServies(
        SimpleNamespace(derniere_annee=2070, age_maximal=104, effectif=effectif),
        SimpleNamespace(courbe=courbe))


def test_la_meme_generation_pese_ses_mois_et_ses_tetes(cohortes):
    assert cohortes.effectif(64, 2069) == 90
    assert cohortes.moyen(64, 2069) == 95
    assert cohortes.effectif(65, 2070) == 72
    assert cohortes.moyen(65, 2070) == 81


def test_la_limite_des_ages_et_des_annees_est_explicite(cohortes):
    for lire in (cohortes.effectif, cohortes.moyen):
        assert lire(48, 2069) == lire(48, 2070) == 42
        assert lire(47, 2069) == lire(105, 2070) == 0
        with pytest.raises(ValueError, match="2071"):
            lire(65, 2071)


def test_la_generation_1946_est_du_bon_cote_du_baby_boom():
    population = Population(RACINE_DONNEES)
    c = CohortesServies(population, None)
    assert c.moyen(79, 2025) == (622803 + 605982) / 2
    assert c.effectif(79, 2025) == 605982
    assert population.effectif(79, 2025) == 461740


def test_un_depart_en_novembre_compte_le_stock_final_et_deux_mois_de_la_moyenne():
    from dataclasses import replace

    from retraite_notionnelle import memoire
    from retraite_notionnelle.cout import (
        ANNEES_SERVIES, TETES_TOUTES, _masses, _servies_par_regime, _tetes_par_poids)

    stocks = {(63, 2069): 100, (64, 2070): 80}
    population = SimpleNamespace(derniere_annee=2070, age_maximal=104,
                                 effectif=lambda age, annee: stocks.get((age, annee), 0))
    c = CohortesServies(population, None)
    grille, _ = memoire.grille_du_cout()
    pensionne = replace(
        grille[0], liquidations=(), generation=2005,
        pensions={"actuel": 1200}, parts_regimes={"regime_general": 1.0},
        departs=(2069,) * 5, calendrier=(11,) * 5, completudes=(), survies=())
    revalo = SimpleNamespace(proposition=None, regime_de_tete=lambda regime: regime)
    args = [pensionne], c, 2069, {pensionne.code: 1.0}, revalo
    assert _tetes_par_poids([pensionne], c)(2069)[pensionne.code] == 80
    masses, _, nombres = _masses(*args, alignees={}, actuel_seul_au_prorata=True)
    assert nombres[TETES_TOUTES] == 80
    assert nombres[ANNEES_SERVIES] == pytest.approx(90 * 2 / 12)
    assert masses["actuel"] == pytest.approx(90 * 200)
    par_caisse = list(_servies_par_regime(*args, {}, prorata=True))
    assert sum(t for _, _, t, _ in par_caisse) == 80
    assert sum(m for _, _, _, m in par_caisse) == pytest.approx(masses["actuel"])


def test_la_derniere_cloture_prolonge_les_taux_et_non_le_stock_des_voisins():
    # Deux passages de 80 % puis 90 %. La nouvelle génération est plus
    # petite que ses voisines. Un taux de 100 % lui laisse ses 75 membres.
    stocks = {(63, 2068): 200, (64, 2069): 160, (63, 2069): 100,
              (64, 2070): 90, (63, 2070): 75}
    population = SimpleNamespace(derniere_annee=2070, age_maximal=104,
                                 effectif=lambda age, annee: stocks[age, annee])
    c = CohortesServies(population, None)
    assert c.effectif(64, 2070) == c.moyen(64, 2070) == 75


@pytest.mark.parametrize("ancien, recent, attendu", [(100, 110, 120), (100, 50, 80), (100, 45, 80)])
def test_les_migrations_peuvent_accroitre_le_stock_et_une_tendance_non_positive_est_ecartee(
        ancien, recent, attendu):
    stocks = {(63, 2068): 100, (64, 2069): ancien, (63, 2069): 100,
              (64, 2070): recent, (63, 2070): 100}
    population = SimpleNamespace(derniere_annee=2070, age_maximal=104,
                                 effectif=lambda age, annee: stocks[age, annee])
    c = CohortesServies(population, SimpleNamespace(courbe=lambda *args: (1, 0.8)))
    assert c.effectif(64, 2070) == pytest.approx(attendu)
