"""L'écart au COR s'explique sur les personnes et les pensions de la même grille."""
from dataclasses import replace
from io import StringIO
from pathlib import Path
import csv
import shutil

import pytest

from retraite_notionnelle import memoire
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.equilibre import ComptesRetraite


@pytest.fixture(scope="module")
def diagnostic():
    # Seul le chemin des scripts change. La grille de référence reste commune.
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import diagnostic_ecart

        yield diagnostic_ecart


@pytest.fixture(scope="module")
def avenir():
    return memoire.cout(comparaison=True).avenir


@pytest.fixture(scope="module")
def cor():
    return ComptesRetraite(RACINE_DONNEES)


@pytest.fixture
def lignes(diagnostic, avenir, cor):
    return diagnostic.calculer_ecarts(avenir=avenir, comptes=cor)


def test_les_effectifs_retrouvent_les_trois_periodes_sans_lire_la_depense(
        diagnostic, cor, monkeypatch):
    from retraite_notionnelle.donnees.macro import DonneesMacro

    def interdit(an):
        raise AssertionError(f"Lecture de la dépense de {an}")

    monkeypatch.setattr(cor, "depense", interdit)
    d = cor.decomposition
    annuel = diagnostic.retraites_cor(d, DonneesMacro(RACINE_DONNEES).emploi)
    lisse = diagnostic.retraites_cor(d, interdit, profil_annuel=False)
    for borne in (2025, 2030, 2045, 2070):
        assert annuel[borne] == lisse[borne] == d.indice_croissance("retraites", 2025, borne)
    assert annuel[2038] == pytest.approx(1.116523283)
    assert annuel[2038] > lisse[2038]
    monkeypatch.delitem(d.series, ("cotisants_par_retraite", "ensemble"))
    with pytest.raises(ValueError, match="Ratio"):
        diagnostic.retraites_cor(d, DonneesMacro(RACINE_DONNEES).emploi)


def test_les_deux_denombrements_expliquent_la_meme_masse(avenir):
    stock = avenir.decomposition_service(2025)
    duree = avenir.decomposition_service(2025, par_annee_servie=True)
    assert stock[2025] == duree[2025] == (1, 1)
    assert stock[2038] == pytest.approx((1.128, 0.959), abs=0.01)
    assert duree[2038] == pytest.approx((1.130, 0.958), abs=0.01)
    assert stock[2038] != avenir.decomposition(2025)[2038]
    assert stock[2038][0] < duree[2038][0]
    assert avenir.decomposition_service(2071) == {}
    for an in range(2025, 2071):
        nb, pension = stock[an]
        assert nb * pension == pytest.approx(duree[an][0] * duree[an][1], rel=1e-12)
        ligne = avenir.annee(an)
        assert avenir.service[an].masse * avenir.ancrage * ligne.facteur_reversion == pytest.approx(
            ligne.base_modele * avenir.rapport_service[an], rel=1e-12)


def test_le_residu_et_la_hausse_locale_sont_distincts(diagnostic, lignes):
    assert set(lignes) == set(range(2025, 2071))
    assert max(lignes, key=lambda a: abs(lignes[a].total)) == 2039
    assert lignes[2039].total == pytest.approx(0.0036, abs=0.0005)
    for e in lignes.values():
        assert e.initial + e.effectifs + e.pension + e.reste == pytest.approx(e.total, abs=1e-15)
    assert lignes[2025].effectifs == lignes[2025].pension == lignes[2025].reste == 0
    e = lignes[2038]
    assert (e.initial, e.effectifs, e.pension, e.reste, e.total) == pytest.approx(
        (-0.00017, 0.00145, 0.00111, 0.00102, 0.00342), abs=0.0005)
    pic = diagnostic.au_dessus_de_la_tendance(lignes, 2038)
    assert pic["total"] == pytest.approx(0.0014, abs=0.0003)
    assert pic["pension"] / pic["total"] == pytest.approx(0.9, abs=0.1)
    assert pic["total"] == pytest.approx(sum(pic[k] for k in diagnostic.COLONNES[:-1]), abs=1e-15)


def test_le_diagnostic_ne_modifie_pas_le_total_avec_les_autres_conventions(
        diagnostic, lignes, avenir, cor):
    for options in (dict(par_annee_servie=True), dict(profil_annuel=False)):
        autre = diagnostic.calculer_ecarts(avenir=avenir, comptes=cor, **options)
        assert all(autre[a].total == e.total for a, e in lignes.items())
        assert autre[2038].effectifs > lignes[2038].effectifs
        assert diagnostic.au_dessus_de_la_tendance(autre, 2038)["pension"] > 0.001


def test_chaque_caisse_etale_ses_propres_mois_et_seule_la_pension_totale_est_revalorisee(
        diagnostic):
    from retraite_notionnelle.cout import DroitLiquide

    droits = (DroitLiquide("cnracl", 2037, 11, 144),
              DroitLiquide("ircantec", 2037, 12, 288),
              DroitLiquide("regime_general", 2038, 4, 144))

    def versements(annee):
        def double(regime, depart, mois, etale):
            assert etale
            # Compter les mois servis pour les douze dates de naissance.
            debut = (depart - annee) * 12 + mois
            mois_dus = sum(min(12, max(0, 13 - debut - i)) for i in range(12))
            return 2 * mois_dus / 144

        return diagnostic._versements(droits, annee, 2037, 11, double)

    # Sur 144 mois possibles, le premier droit paie 3 puis 99 mois,
    # le deuxième 1 puis 89, le troisième 45 puis 141 un an plus tard.
    assert versements(2037) == pytest.approx((2 * (3 + 2), 2))
    assert versements(2038) == pytest.approx((2 * (99 + 2 * 89 + 45), 2 * 89 + 45))
    assert versements(2039) == pytest.approx((2 * (144 + 288 + 141), 288 + 141))
    assert versements(2040) == pytest.approx((2 * (144 + 288 + 144), 288 + 144))


def test_une_option_anticipee_reste_identifiable_quand_les_autres_partent(diagnostic):
    from retraite_notionnelle.comportements import Depart
    from retraite_notionnelle.cout import DroitLiquide, Pensionne, _servie

    # Deux liquidations anticipées au même mois, avec des droits distincts.
    # Le choix du taux plein arrive en tête de liste mais ne part qu'en 2040.
    plein = Depart(2040, 1, (DroitLiquide("regime_general", 2040, 1, 15000),),
                   172, "plein", 0.5, 0, 0.5)
    decote = Depart(2038, 12, (DroitLiquide("regime_general", 2038, 12, 10000),
                               DroitLiquide("ircantec", 2040, 1, 2000)),
                    168, "decote", 0.475, 0, 0.3)
    longue = Depart(2038, 12, (DroitLiquide("regime_general", 2038, 12, 13000),),
                    172, "carriere_longue", 0.5, 0, 0.2)
    p = Pensionne("test", 1975, 2040, {}, None, choix=((), (), (plein, decote, longue), (), ()))
    avant = list(diagnostic._branches_servies(p, 0, 2038, None, None))
    assert [r for r, *_ in avant] == [1, 2]
    assert avant[0][1:] == pytest.approx((0.3 / 144, 10000, 0))
    assert avant[1][1:] == pytest.approx((0.2 / 144, 13000, 0))
    apres = list(diagnostic._branches_servies(p, 0, 2040, None, None))
    assert [r for r, *_ in apres] == [0, 1, 2]
    prorata = _servie(2040, 2040, 1)
    assert apres[0][1:] == pytest.approx((0.5 * prorata, 15000, 0))
    assert apres[1][1:] == pytest.approx((0.3, 10000 + 2000 * prorata, 2000 * prorata))
    assert apres[2][1:] == pytest.approx((0.2, 13000, 0))


def test_la_moyenne_retrouve_les_mouvements_des_cohortes(diagnostic, avenir):
    mouvements = diagnostic.mouvements(avenir)
    # Les ouvertures différées des groupes communs sont au tarif d'origine.
    # L'indexation de ces droits reste dans la revalorisation.
    assert mouvements[2035, 2038]["ouvertures"] == pytest.approx(0.0003, abs=1e-4)
    assert mouvements[2038, 2045]["ouvertures"] == pytest.approx(0.0004, abs=1e-4)
    for (a, b), causes in mouvements.items():
        def moyenne(t):
            return avenir.service[t].masse / avenir.service[t].annees_servies

        assert sum(causes.values()) == pytest.approx(moyenne(b) / moyenne(a) - 1, abs=1e-12)
        assert causes["entrees"] > 0 > causes["revalorisation"]


def test_csv_en_points_de_pib_et_indices_base_cent(diagnostic, lignes):
    flux = StringIO()
    diagnostic.ecrire_csv(lignes, flux)
    essais = list(csv.DictReader(StringIO(flux.getvalue())))
    assert len(essais) == 46
    assert float(essais[0]["retraites_modele_base100"]) == 100
    assert float(essais[13]["total_pt_pib"]) == pytest.approx(100 * lignes[2038].total, abs=1e-8)


def test_les_effets_s_annulent_pour_des_profils_identiques(diagnostic):
    e = diagnostic.decomposer(0.12, 0.15, 0.24, 0.30, 2, 2, 1, 1)
    assert e.initial == pytest.approx(-0.06)
    assert e.effectifs == e.pension == e.reste == 0
    with pytest.raises(ValueError):
        diagnostic.decomposer(0.12, 0.15, 0.24, 0.30, 0, 2, 1, 1)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_effets_et_detecte_une_permutation(diagnostic, lignes):
    from verifier_ecart import verifier_catala

    verifier_catala(lignes)
    e = lignes[2038]
    lignes[2038] = replace(e, effectifs=e.pension, pension=e.effectifs)
    with pytest.raises(AssertionError, match="2038"):
        verifier_catala(lignes)


def test_z3_verifie_la_ventilation(diagnostic):
    pytest.importorskip("z3")
    from verifier_ecart import prouver_ecart, prouver_mouvements

    prouver_ecart()
    prouver_mouvements()
