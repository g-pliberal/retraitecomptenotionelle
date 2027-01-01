"""Contrôles des liquidations de la grille de janvier, par caisse et par profil."""
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
import shutil
from statistics import mean
from types import SimpleNamespace

import pytest

from retraite_notionnelle import cout, memoire


@pytest.fixture(scope="module")
def lignes():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        from diagnostic_liquidations import calculer_lignes

        yield list(calculer_lignes())


def test_tous_les_departs_de_2035_a_2045_et_les_deux_sens_de_correction(lignes):
    from diagnostic_liquidations import pensions_moyennes
    from retraite_notionnelle.castypes import GRILLE_DU_COUT

    assert len(lignes) == len({(l.profil, l.generation, l.regime) for l in lignes}) == 462
    assert {l.regime for l in lignes}.isdisjoint({"rafp"})
    assert {(l.profil, l.annee) for l in lignes} == {
        (p.code, an) for p in GRILLE_DU_COUT for an in range(2035, 2046)}
    ecarts = defaultdict(float)
    for l in lignes:
        ecarts[l.profil, l.generation] += (l.ancien - l.ouverte) / 12
    assert len(ecarts) == 209
    assert pensions_moyennes(lignes) == pytest.approx((2260, 2250), rel=0.02)
    # Le libéral type, à 1,9 salaire moyen depuis le 1er janvier 2027, a fait
    # passer deux générations d'un sens à l'autre (1968 et 1969) : 102, 72 et 36.
    assert sum(v > 1e-6 for v in ecarts.values()) == 104
    assert sum(v < -1e-6 for v in ecarts.values()) == 70
    assert mean(ecarts.values()) == pytest.approx(37, rel=0.02)
    assert sum(l.effet for l in lignes) / 1e6 == pytest.approx(-960, rel=0.1)


def test_les_deux_effets_retrouvent_les_parts_de_pib_de_toute_la_projection(lignes):
    from diagnostic_comportements import sans_comportements
    from diagnostic_liquidations import comparer_cor

    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.equilibre import ComptesRetraite

    parts = sans_comportements().parts_pib_champ_cor(ComptesRetraite(RACINE_DONNEES))
    variations = list(comparer_cor())
    assert len(variations) == 46
    for an, cor, avant, generation, calendrier, apres in variations:
        assert cor + apres == pytest.approx(100 * parts[an], abs=1e-10)
        assert avant + generation + calendrier == pytest.approx(apres, abs=1e-10)
    assert mean(abs(l[-1]) for l in variations if 2035 <= l[0] <= 2045) == pytest.approx(
        0.261, abs=0.04)
    fenetre = [l for l in comparer_cor(durees=False) if 2035 <= l[0] <= 2045]
    assert mean(abs(l[2]) for l in fenetre) == pytest.approx(0.183, abs=0.04)
    assert mean(abs(l[-1]) for l in fenetre) == pytest.approx(0.184, abs=0.04)


def test_seule_la_part_cnav_des_agents_actifs_est_differee(lignes):
    differees = [l for l in lignes if (l.annee_effet, l.mois_effet) != (l.annee, l.mois)]
    assert all(l.regime == "regime_general" and l.ouverte == 0 < l.annuel for l in differees)
    assert Counter((l.profil, 12 * (l.annee_effet - l.annee) + l.mois_effet - l.mois)
                   for l in differees) == {
        ("fonctionnaire_actif", 24): 11,
        ("fonctionnaire_sedentaire~actif", 24): 11,
        ("fonctionnaire_sedentaire~super_actif", 84): 11,
    }
    cas = {l.regime: l for l in lignes if l.profil == "fonctionnaire_actif" and l.generation == 1975}
    assert (cas["cnracl"].annee_effet, cas["ircantec"].annee_effet) == (2037, 2037)
    cnav = cas["regime_general"]
    assert (cnav.annee_effet, cnav.mois_effet) == (2039, 2)
    assert cnav.annuel / 12 == pytest.approx(132.28, abs=0.005)


def test_la_bonification_de_conduite_du_recrute_en_2008_ne_disparait_pas(lignes):
    # Décret 2008-639, art. 9. Le recrutement de 2009 ferme le droit.
    sncf = {l.generation: l for l in lignes if l.regime == "sncf"}
    assert sncf[1988].centre == sncf[1989].centre == 1990
    assert sncf[1988].ancien == sncf[1989].ancien
    assert sncf[1988].ouverte == pytest.approx(36041.80, abs=0.005)
    assert sncf[1989].ouverte == pytest.approx(29072.04, abs=0.005)


def test_un_seul_retraite_deux_dates_et_deux_debuts_d_indexation():
    grille, _ = memoire.grille_du_cout()
    droits = (cout.DroitLiquide("cnracl", 2037, 2, 1200),
              cout.DroitLiquide("regime_general", 2039, 11, 600))
    p = replace(grille[0], generation=1975, pensions={"actuel": 1800}, parts_regimes={"cnracl": 1},
                departs=(2037,) * 5, calendrier=(2,) * 5, completudes=(), survies=(),
                liquidations=((), (), droits, (), ()))
    population = SimpleNamespace(effectif=lambda age, an: float(an - age == 1975))
    revalo = SimpleNamespace(proposition=None, regime_de_tete=lambda r: r, regime_convenu=lambda r: None,
                             coefficient_historique=lambda r, debut, an: 1 + (an - debut) / 10)
    for an, attendu in [(2037, 1100), (2038, 1320), (2039, 1440 + 100), (2040, 1560 + 660)]:
        args = [p], population, an, {p.code: 1.0}, revalo
        masses, _, tetes = cout._masses(*args, alignees={}, actuel_seul_au_prorata=True)
        par_caisse = list(cout._servies_par_regime(*args, {}, prorata=True))
        assert tetes[cout.TETES_TOUTES] == 1
        assert masses["actuel"] == pytest.approx(attendu)
        assert sum(t for _, _, t, _ in par_caisse) == (2 if an >= 2039 else 1)
        assert sum(m for _, _, _, m in par_caisse) == pytest.approx(attendu)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_detecte_une_pension_payee_trop_tot(lignes):
    from verifier_liquidations import verifier_catala

    verifier_catala(lignes)
    l = next(l for l in lignes if l.annee_effet > l.annee)
    with pytest.raises(AssertionError, match="ouverte"):
        verifier_catala([replace(l, ouverte=l.annuel)])


def test_z3_verifie_cohortes_proratas_et_conservation(lignes):
    pytest.importorskip("z3")
    from verifier_liquidations import prouver_liquidations

    prouver_liquidations()
