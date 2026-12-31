"""Le bilan du compte notionnel, à la manière suédoise (action 138, étape 19)."""

from __future__ import annotations

import pytest

from retraite_notionnelle.bilan_compte import (
    BilanCompte,
    ProfilParAge,
    Reserves,
    age_moyen,
    calculer_bilans,
    effectif_cotisant,
)
from retraite_notionnelle.castypes import CAS_TYPES
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.population import CohortesServies, Population
from retraite_notionnelle.web.site import disponible, site


def test_la_duree_de_rotation_d_un_systeme_stationnaire():
    """Des cotisations égales de 20 à 64 ans, des pensions égales de 65 à 84 :
    l'euro cotisé à 42,5 ans en moyenne est servi à 75, trente-deux ans et
    demi plus tard."""
    profil = ProfilParAge(
        2025,
        cotisations={age: 1.0 for age in range(20, 65)},
        pensions={age: 3.0 for age in range(65, 85)},
    )
    assert profil.age_cotisations == pytest.approx(42.5)
    assert profil.age_pensions == pytest.approx(75.0)
    assert profil.duree_rotation == pytest.approx(32.5)
    assert age_moyen({}) == 0.0


def test_le_bilan_tient_ses_identites():
    """L'actif est la cotisation fois la durée, plus les réserves ; le taux de
    cotisation d'équilibre ajoute au taux d'aujourd'hui le manque sur
    l'assiette."""
    bilan = BilanCompte(annee=2025, scenario="actuel", cotisations=0.10,
                        age_cotisations=45.0, age_pensions=75.0, reserves=0.08,
                        dette=4.0, depense=0.14, ressources=0.137, assiette=0.42)
    assert bilan.duree_rotation == pytest.approx(30.0)
    assert bilan.actif_cotisation == pytest.approx(3.0)
    assert bilan.ratio_equilibre == pytest.approx(3.08 / 4.0)
    assert bilan.taux_equilibre == pytest.approx(0.14 / 0.42)
    assert bilan.taux_cotisation_equilibre == pytest.approx(
        bilan.taux_cotisation + (0.14 - 0.137) / 0.42)


def test_le_bilan_refait_l_indice_d_equilibre_suedois_de_2025():
    """Le rapport orange 2025 de Pensionsmyndigheten, lu le 18 octobre 2026
    (action 89), en millions de couronnes : la recette de cotisation de 2025,
    366 783 (tableau 6.6), fois la durée de rotation de 2024, 76,31936 −
    45,31928 = 31,00008 ans (tableau 6.8), donne l'actif de cotisation, 11 370
    301 ; avec le fonds tampon, 2 233 988, sur la dette, 11 858 539 (tableau
    2.2), l'indice d'équilibre de 2027, 1,1472 (ordonnance 2002:780, formules
    B.1.1, B.1.2 et B.3.1 de son annexe B). La loi multiplie la recette de
    l'année par la durée de l'année d'avant ; l'actif se lit à deux millions
    près, la recette étant arrondie."""
    bilan = BilanCompte(annee=2025, scenario="suede", cotisations=366_783.0,
                        age_cotisations=45.31928, age_pensions=76.31936,
                        reserves=2_233_988.0, dette=11_858_539.0,
                        depense=0.0, ressources=0.0, assiette=0.0)
    assert bilan.duree_rotation == pytest.approx(31.00008, abs=1e-9)
    assert bilan.actif_cotisation == pytest.approx(11_370_301.0, abs=2.0)
    assert bilan.actif - bilan.dette == pytest.approx(1_745_750.0, abs=2.0)
    assert round(bilan.ratio_equilibre, 4) == 1.1472


def test_les_reserves_du_cor_se_somment_et_rapportent():
    """Le tableau 2.3 du COR : les réserves des régimes et le FRR font le
    total qu'il écrit ; les produits financiers nets de 2025 sur le stock de
    fin 2024 donnent un rendement comptable de l'ordre de 1,6 %."""
    reserves = Reserves.charger(RACINE_DONNEES)
    for annee in reserves.annees():
        total = reserves.montant(annee, "reserves_regimes") + reserves.montant(annee, "frr")
        assert total == pytest.approx(reserves.montant(annee), abs=0.05), annee
    assert reserves.part_pib(2025) == pytest.approx(0.082)
    assert reserves.rendement(2025) == pytest.approx(3.8 / 234.2)
    assert reserves.rendement(2024) is None


def test_les_reserves_du_bilan_sont_celles_de_la_derniere_annee_publiee():
    """La dernière année dont le COR donne le stock des réserves, FRR compris :
    une ligne de l'année d'après qui n'en porterait que les produits ne la
    déplace pas."""
    reserves = Reserves({(2024, "reserves_totales"): (234.2, None),
                         (2025, "reserves_totales"): (244.6, 0.082),
                         (2026, "produits_financiers_nets"): (4.0, None)})
    assert reserves.derniere_annee() == 2025


def test_un_cotisant_plus_jeune_que_la_pyramide_est_compte_a_son_plancher():
    """La pyramide commence à 48 ans, où part le militaire : un cotisant de 30
    ans en 2025 est compté par l'effectif de sa génération à 48 ans, en 2043."""
    population = Population(RACINE_DONNEES)
    assert effectif_cotisant(population, 60, 2025) == population.effectif(60, 2025)
    assert effectif_cotisant(population, 49, 2025) == population.effectif(49, 2025) > 0.0
    assert population.effectif(30, 2025) == 0.0
    assert effectif_cotisant(population, 30, 2025) == population.effectif(48, 2043)
    assert effectif_cotisant(population, -1, 2025) == 0.0


def test_chaque_generation_du_bilan_garde_ses_propres_effectifs():
    """Lue par génération, comme par la page Coût, la pyramide donne aux
    personnes nées en 1946 leur moyenne de 2025, 622 803 au 1er janvier et
    605 982 un an après. Le cotisant de 30 ans, né en 1995, a 48 ans révolus
    le 1er janvier 2044."""
    population = Population(RACINE_DONNEES)
    cohortes = CohortesServies(population, None)
    assert effectif_cotisant(cohortes, 79, 2025) == (622_803 + 605_982) / 2
    assert effectif_cotisant(cohortes, 30, 2025) == population.effectif(48, 2044)


def test_la_grille_donne_une_duree_de_rotation_a_la_suedoise():
    """Sur la grille, la durée de rotation du système actuel est celle d'un
    système mûr : une trentaine d'années, comme les 31 ans que publie
    Pensionsmyndigheten, des cotisations versées vers 45 ans, des pensions
    servies vers 75."""
    from retraite_notionnelle.contexte import Contexte

    bilans = calculer_bilans(Contexte(), 2025, ["actuel", "notionnel_liberal"],
                             cas_types=CAS_TYPES, engagement=lambda cle: 4.0)
    actuel = bilans["actuel"]
    assert 40.0 < actuel.age_cotisations < 50.0
    assert 70.0 < actuel.age_pensions < 80.0
    assert 25.0 < actuel.duree_rotation < 35.0
    assert actuel.reserves == pytest.approx(0.082)
    assert 0.05 < actuel.cotisations < 0.15
    assert actuel.ratio_equilibre == pytest.approx(
        (actuel.actif_cotisation + actuel.reserves) / 4.0)


@pytest.mark.skipif(not disponible(), reason="node absent : le portage ne se lit pas")
def test_le_bilan_se_pese_sur_la_grille_du_cout(monkeypatch):
    """Le bilan lit le coût de la page Coût : ses cotisations, sa dépense, et
    l'engagement acquis qui fait sa dette, tous pesés sur la grille du coût
    (``GRILLE_DU_COUT``), où les agents actifs de l'État et de la CNRACL
    pèsent leurs départs depuis le 16 octobre 2026 (étape 3). Ses profils par
    âge se pèsent donc sur elle aussi, et non sur les treize carrières de la
    page Carrières types. La grille simulée est remplacée par une grille vide,
    le coût par sa table figée, que lit le portage (note de décision 0005) :
    le test ne regarde que la grille demandée."""
    from retraite_notionnelle import cout
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.contexte import Contexte

    demandees = []

    def pensionnes(simulateur, cas_types, liquidation="droit"):
        demandees.append(cas_types)
        return [], {}

    class SurLaTable(Contexte):
        def cout(self):
            return site().contexte.cout()

    monkeypatch.setattr(cout, "_pensionnes", pensionnes)
    bilans = calculer_bilans(SurLaTable(), 2025, ["actuel"], engagement=lambda cle: 4.0)
    assert demandees == [GRILLE_DU_COUT]
    assert bilans["actuel"].dette == 4.0


@pytest.mark.skipif(not disponible(), reason="node absent : le portage ne se lit pas")
def test_le_bilan_ne_simule_la_grille_qu_une_fois(monkeypatch):
    """Le bilan lit la grille deux fois, pour l'engagement acquis qui fait sa
    dette et pour ses profils par âge : c'est la même, sous les mêmes règles,
    et elle ne se simule qu'une fois (action 135). Jusqu'au 14 novembre 2026,
    chacun la simulait pour soi, vingt secondes chacun sur la grille du coût."""
    from retraite_notionnelle import cout
    from retraite_notionnelle.contexte import Contexte

    simuler = cout._pensionnes
    demandees = []

    def pensionnes(simulateur, cas_types, liquidation="droit"):
        demandees.append(cas_types)
        return simuler(simulateur, cas_types, liquidation)

    class SurLaTable(Contexte):
        def cout(self):
            return site().contexte.cout()

    cas = CAS_TYPES[:2]
    monkeypatch.setattr(cout, "_pensionnes", pensionnes)
    bilans = calculer_bilans(SurLaTable(), 2025, ["actuel"], cas_types=cas)
    assert demandees == [cas]
    assert bilans["actuel"].dette > 0.0
