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
    from retraite_notionnelle.cout import (
        ANNEES_SERVIES, TETES_TOUTES, Pensionne, _masses, _servies_par_regime, _tetes_par_poids)

    stocks = {(63, 2069): 100, (64, 2070): 80}
    population = SimpleNamespace(derniere_annee=2070, age_maximal=104,
                                 effectif=lambda age, annee: stocks.get((age, annee), 0))
    c = CohortesServies(population, None)
    pensionne = Pensionne(
        code="x", generation=2005, annee_liquidation=2069, pensions={"actuel": 1200.0},
        propre=None, parts_regimes={"regime_general": 1.0},
        departs=(2069,) * 5, calendrier=(11,) * 5)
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


def test_une_pension_moyenne_se_lit_sur_les_presents_au_31_decembre():
    """Cent personnes au 1er janvier, quatre-vingts au 31 décembre, et mille
    deux cents euros par an à chacune. La DREES publie la pension moyenne des
    présents au 31 décembre : cent euros par mois, quels que soient les décès.
    La masse de l'année paie aussi les mois de ceux qui sont morts : rapportée
    à ces seuls présents, elle en dirait 112,50."""
    from retraite_notionnelle.cout import Pensionne, _masses_regimes

    stocks = {(69, 2069): 100, (70, 2070): 80}
    population = SimpleNamespace(derniere_annee=2070, age_maximal=104,
                                 effectif=lambda age, annee: stocks.get((age, annee), 0))
    c = CohortesServies(population, None)
    pensionne = Pensionne(
        code="x", generation=1999, annee_liquidation=2063, pensions={"actuel": 1200.0},
        propre=None, parts_regimes={"regime_general": 1.0})
    revalo = SimpleNamespace(regime_de_tete=lambda regime: regime,
                             regime_convenu=lambda regime: None,
                             coefficient_historique=lambda *args: 1.0)

    def mensuelle(lecture):
        masses, tetes = _masses_regimes(
            [pensionne], lecture, 2069, {"x": 1.0}, revalo)
        assert tetes == {"regime_general": 80}
        return masses["regime_general"] / tetes["regime_general"] / 12

    assert mensuelle(c.au_31_decembre) == pytest.approx(100)
    assert mensuelle(c) == pytest.approx(112.5)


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


# -- le bilan des six systèmes, sur trois carrières posées ---------------------


@pytest.fixture(scope="module")
def bilan():
    """Le bilan de trois couples posés à la main, tous du même cas type : un
    retraité de 1945, parti en 2007 ; un cotisant de 1965, dont la proposition
    double les revenus et porte un pilier ; un cotisant de 1970 qu'elle ne
    change pas. Tout y vaut un euro par an : il n'y reste que les effectifs."""
    from retraite_notionnelle import Parametres, cout
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.donnees.depenses import DepensesRetraite
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    un_euro = {annee: 1.0 for annee in range(1985, 2045)}

    def couple(generation, depart, assiette=0.0, pilier=0.0):
        actif = un_euro if assiette else {}
        volet = cout.VoletLiberal(
            annee_liquidation=depart, annee_ouverture_garantie=generation + 65,
            pension=1.0, ressources_garantie=1.0, cotisations=actif,
            assiette={annee: assiette for annee in actif},
            pilier={annee: (1.0, 0.0, 0.0, pilier) for annee in un_euro} if pilier else {})
        return cout.Pensionne(
            code="salaire_moyen", generation=generation, annee_liquidation=depart,
            pensions={cle: 1.0 for cle in cout.CLES_CAS_TYPES}, propre=volet,
            parts_regimes={"regime_general": 1.0},
            cotisations={cle: actif for cle in (cout.TAUX_REELS, cout.ASSIETTE_ACTUELLE)})

    cas = tuple(c for c in GRILLE_DU_COUT if c.code == "salaire_moyen")
    grille = [couple(1945, 2007), couple(1965, 2040, 2.0, pilier=10.0), couple(1970, 2042, 1.0)]
    population = Population(RACINE_DONNEES)
    donnees = SimulateurDeDonnees(Parametres()), DepensesRetraite(RACINE_DONNEES), population
    options = dict(cas_types=cas, ponderation="egale", grille_simulee=(grille, {}))
    return SimpleNamespace(
        cout=cout.calculer_cout(*donnees, **options).avenir,
        engagement=lambda annee: cout.calculer_engagements(
            *donnees, annee, ["actuel"], **options | dict(grille_simulee=(grille[:1], {}))),
        effectif=population.effectif)


def _moyenne(effectif, generation, annee):
    """Les personnes nées de ``generation - 2`` à ``generation + 2``, en
    moyenne sur l'année : nées en 1946, elles ont 78 ans révolus le 1er janvier
    2025 et 79 ans le 1er janvier 2026."""
    return sum(effectif(annee - nee - 1, annee) + effectif(annee - nee, annee + 1)
               for nee in range(generation - 2, generation + 3)) / 2


def test_le_bilan_compte_les_personnes_nees_l_annee_de_la_grille(bilan):
    """La grille de 1945 représente les personnes nées de 1943 à 1947. Lire la
    pyramide du 1er janvier 2025 à l'âge atteint dans l'année rendait celles
    nées de 1942 à 1946 : une génération de la guerre pour une du baby-boom."""
    attendu = _moyenne(bilan.effectif, 1945, 2025)
    voisines = sum(bilan.effectif(2025 - nee, 2025) for nee in range(1943, 1948))
    assert attendu > 1.09 * voisines
    assert bilan.cout.annee(2025).tetes == pytest.approx(attendu, rel=1e-12)


def test_la_recette_et_le_pilier_comptent_les_memes_generations(bilan):
    """Les cotisants se comptent comme les retraités : la proposition double
    les revenus de la grille de 1965 et laisse ceux de 1970. Le pilier encaisse
    sur l'année, et détient au 31 décembre."""
    ligne = bilan.cout.annee(2030)
    double, simple = (_moyenne(bilan.effectif, nee, 2030) for nee in (1965, 1970))
    assert ligne.facteur_assiette_liberal == pytest.approx(
        (2 * double + simple) / (double + simple), rel=1e-12)
    au_31_decembre = sum(bilan.effectif(2030 - nee, 2031) for nee in range(1963, 1968))
    assert ligne.pilier.encours == pytest.approx(10 * au_31_decembre / double, rel=1e-12)


def test_l_engagement_somme_les_depenses_des_memes_generations(bilan):
    """D'une année à la suivante, l'engagement acquis envers des retraités perd
    ce que le bilan leur a servi dans l'année, aux mêmes personnes."""
    ligne = bilan.cout.annee(2021)
    servie = ligne.base_modele / ligne.coefficient_constants / ligne.pib
    assert (bilan.engagement(2021).part_pib() - bilan.engagement(2022).part_pib()
            == pytest.approx(servie, rel=1e-9))
