"""Comparer la grille au COR sans caler la dépense totale sur celle du COR de 2025."""

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from retraite_notionnelle import memoire
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.cout import Avenir
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite


@pytest.fixture(scope="module")
def avenir():
    return memoire.cout().avenir


@pytest.fixture(scope="module")
def cor():
    return ComptesRetraite(RACINE_DONNEES)


def test_le_premier_mois_de_pension_est_inclus():
    from retraite_notionnelle.cout import _prorata_liquidation

    for mois in range(1, 13):
        assert _prorata_liquidation(2023, 2024, mois) == 0
        assert _prorata_liquidation(2024, 2024, mois) == len(range(mois, 13)) / 12
        assert _prorata_liquidation(2025, 2024, mois) == 1
    for mois in (0, 13):
        with pytest.raises(ValueError):
            _prorata_liquidation(2024, 2024, mois)


def test_le_raccord_se_fait_sur_la_derniere_annee_commune(avenir, cor):
    cps = DepensesRetraite(RACINE_DONNEES)
    assert cps.derniere_annee == 2024 < cor.derniere_annee_observee
    assert cps.repartition(2024) == pytest.approx(398759.7)
    depense = cor.depense(2024) * cps.pib(2024)
    facteur = depense / cps.repartition(2024)
    assert avenir.facteur_perimetre_cor(cor) == pytest.approx(facteur, rel=1e-12)

    def courants(a):
        l = avenir.annee(a)
        return l.base_modele / l.coefficient_constants * avenir.rapport_service[a]

    # Reconstituer la dépense en euros, indépendamment du calcul des parts.
    parts = avenir.parts_pib_champ_cor(cor)
    assert set(parts) == set(range(2025, 2071))
    # Le rapport combine le changement de génération et les mois de naissance.
    assert avenir.rapport_service[2024] == pytest.approx(0.9815913743)
    assert avenir.rapport_service[2025] == pytest.approx(0.9869864935)
    for a, part in parts.items():
        ligne = avenir.annee(a)
        hors_minimum = (depense - 4941.15) * courants(a) / courants(2024)
        minimum = (4941.15 + 4625 - 4325) * courants(a) / courants(2025)
        assert part * ligne.pib == pytest.approx(hors_minimum + minimum, rel=1e-12)
        assert ligne.part_pib("actuel") == pytest.approx(cor.depense(a), rel=1e-12)
    assert 100 * (parts[2025] - cor.depense(2025)) == pytest.approx(-0.0030450, abs=1e-7)
    assert 100 * (parts[2040] - cor.depense(2040)) == pytest.approx(0.2765908, abs=1e-7)
    assert 100 * (parts[2070] - cor.depense(2070)) == pytest.approx(0.1313998, abs=1e-7)


def test_sans_minimum_ou_transfert_on_garde_le_rapport_global(avenir, cor, monkeypatch):
    ancien = replace(avenir, minimum_ancrage=None, rapport_service={})
    facteur = ancien.facteur_perimetre_cor(cor)
    parts = ancien.parts_pib_champ_cor(cor)
    for ligne in ancien.projetees():
        assert parts[ligne.annee] == pytest.approx(
            facteur * ligne.base_modele / (ligne.pib * ligne.coefficient_constants))
    monkeypatch.delitem(cor.transferts, "fsv_prestations")
    assert replace(avenir, rapport_service={}).parts_pib_champ_cor(cor) == parts


def test_le_raccord_ne_lit_aucune_depense_ulterieure(avenir, cor, monkeypatch):
    parts = avenir.parts_pib_champ_cor(cor)
    observation = cor.depense(2024)

    def lire(annee):
        assert annee == 2024
        return observation

    monkeypatch.setattr(cor, "depense", lire)
    autre = replace(avenir, annees=[replace(l, base=0.0) if l.projete else l
                                    for l in avenir.annees])
    assert autre.parts_pib_champ_cor(cor) == parts


def test_sans_observation_commune_pas_de_conversion(avenir, cor):
    assert Avenir().facteur_perimetre_cor(cor) is None
    assert replace(avenir, annees=avenir.projetees()).parts_pib_champ_cor(cor) == {}
    assert avenir.parts_pib_champ_cor(None) == {}


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_le_raccord_de_chaque_annee(avenir, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_perimetre import verifier_grille

    verifier_grille(avenir)


def test_z3_verifie_le_changement_de_perimetre(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_perimetre import prouver_perimetre

    prouver_perimetre()


def test_la_masse_et_le_calage_comptent_les_memes_mois_et_les_tetes_entieres():
    from types import SimpleNamespace

    from retraite_notionnelle.cout import _masses, _servies_par_regime

    # Les deux premiers départs donnent douze et deux mensualités. Trois
    # départs ultérieurs ne produisent ni versement ni tête cette année.
    grille, _ = memoire.grille_du_cout()
    pensionne = replace(
        grille[0], liquidations=(), pensions={"actuel": 1200}, parts_regimes={"regime_general": 1.0},
        departs=(2025, 2025, 2026, 2026, 2027), calendrier=(1, 11, 8, 8, 2),
        completudes=(), survies=())
    population = SimpleNamespace(effectif=lambda age, annee: 1)
    revalo = SimpleNamespace(proposition=None, regime_de_tete=lambda regime: regime)
    args = [pensionne], population, 2025, {pensionne.code: 1.0}, revalo
    masses, _, _ = _masses(*args, alignees={}, actuel_seul_au_prorata=True)
    assert masses["actuel"] == pytest.approx(1400)
    servis = list(_servies_par_regime(*args, {}, prorata=True))
    assert [(tetes, masse) for _, _, tetes, masse in servis] == [(1, 1200), (1, 200)]
    entiers = list(_servies_par_regime(*args, {}))
    assert [(tetes, masse) for _, _, tetes, masse in entiers] == [(1, 1200), (1, 1200)]


def test_reconstitution_des_dix_secteurs_sans_cible_de_projection(avenir, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_perimetre import reconstitution_cps

    essais = reconstitution_cps(avenir)
    assert set(essais) == set(range(1990, 2025))
    assert essais[2024] == pytest.approx((0, 0), abs=1e-10)
    avant, apres = zip(*essais.values())
    assert sum(map(abs, avant)) / len(avant) == pytest.approx(0.297603806)
    assert sum(map(abs, apres)) / len(apres) == pytest.approx(0.322853498)


def test_seule_la_variation_observee_du_fsv_remplace_le_minimum(avenir, cor, monkeypatch):
    from retraite_notionnelle.donnees.chargement import Fiabilite, SerieAnnuelle, ValeurAnnuelle

    def simuler(montants):
        valeurs = {a: ValeurAnnuelle(a, m, Fiabilite.HAUTE) for a, m in montants.items()}
        monkeypatch.setitem(cor.transferts, "fsv_prestations", SerieAnnuelle(valeurs, "fsv"))
        return avenir.parts_pib_champ_cor(cor)

    initial = avenir.parts_pib_champ_cor(cor)
    assert simuler({2024: 5325, 2025: 5625}) == initial
    changement = simuler({2024: 4325, 2025: 4725})
    assert (changement[2025] - initial[2025]) * avenir.annee(2025).pib == pytest.approx(100)
    sans_minimum = replace(avenir, minimum_ancrage=None).parts_pib_champ_cor(cor)
    # La série interpole, mais l'année interpolée ne constitue pas un transfert observé.
    assert simuler({2024: 4325, 2026: 5025}) == sans_minimum


def test_la_variante_avec_naissances_etalees_ne_cumule_pas_les_proratas(cor):
    avenir = memoire.cout(naissances="toute_l_annee").avenir
    # La variante du bilan change le dénominateur mais les dates de la
    # comparaison sont communes aux deux calculs, sans second étalement.
    central = memoire.cout().avenir
    assert avenir.service == central.service
    assert avenir.parts_pib_champ_cor(cor) == pytest.approx(
        central.parts_pib_champ_cor(cor), abs=1e-12)
    # Le dénominateur est la grille de cette variante, qui tient déjà
    # compte des mois dus. La durée validée est mesurée sur les effectifs de cette variante.
    assert avenir.rapport_service[2025] == pytest.approx(1.02941523)
    parts = avenir.parts_pib_champ_cor(cor)
    assert 100 * (parts[2025] - cor.depense(2025)) == pytest.approx(-0.003045, abs=1e-6)
    assert 100 * (parts[2040] - cor.depense(2040)) == pytest.approx(0.276591, abs=1e-6)
    assert 100 * (parts[2070] - cor.depense(2070)) == pytest.approx(0.131400, abs=1e-6)


def test_la_croissance_et_les_ecarts_portent_sur_toute_la_projection(avenir, cor):
    from statistics import mean

    parts = avenir.parts_pib_champ_cor(cor)
    erreurs = {a: 100 * (parts[a] - cor.depense(a)) for a in range(2025, 2071)}
    assert mean(map(abs, erreurs.values())) == pytest.approx(0.08606969)
    assert mean(erreurs.values()) == pytest.approx(0.04485756)

    def courbe_reelle(annee):
        ligne = avenir.annee(annee)
        return parts[annee] * ligne.pib * ligne.coefficient_constants

    for annee, hausse in ((2040, 0.18949299), (2070, 0.42232158)):
        assert courbe_reelle(annee) / courbe_reelle(2025) - 1 == pytest.approx(hausse)
