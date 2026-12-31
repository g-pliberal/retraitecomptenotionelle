"""Représentativité des durées et des interruptions dans la comparaison au COR."""
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
import shutil
from statistics import mean

import pytest

from retraite_notionnelle import cout, memoire
from retraite_notionnelle.castypes import GRILLE_DU_COUT


@pytest.fixture(scope="module")
def diagnostic():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import diagnostic_carrieres

        yield diagnostic_carrieres


@pytest.fixture(scope="module")
def lignes(diagnostic):
    return list(diagnostic.calculer_lignes())


def test_les_durees_de_la_grille_retrouvent_les_cibles_par_generation(lignes):
    groupes = defaultdict(list)
    for ligne in lignes:
        groupes[ligne.generation].append(ligne)
    assert len(lignes) == 1159
    assert set(groupes) == set(range(1940, 2001))
    for g, profils in groupes.items():
        assert {l.profil for l in profils} == {p.code for p in GRILLE_DU_COUT}
        assert sum(l.poids for l in profils) == pytest.approx(1.0, abs=1e-12)
        moyenne = sum(l.poids * l.valides for l in profils)
        assert sum(l.contribution for l in profils) == pytest.approx(moyenne - profils[0].requis)
        for l in profils:
            assert l.moyenne == pytest.approx(moyenne, rel=1e-12)
            assert l.ancien * l.requis == pytest.approx(l.cible, rel=1e-12)
            assert l.corrige * moyenne == pytest.approx(l.cible, rel=1e-12)
    assert groupes[1953][0].cible == pytest.approx(160.5)
    assert groupes[1940][0].corrige < groupes[1940][0].ancien
    assert groupes[1974][0].corrige > groupes[1974][0].ancien


def test_cinq_ans_sans_emploi_peuvent_etre_valides(lignes):
    groupe = {l.profil: l for l in lignes if l.generation == 1974}
    assert {k: v.valides for k, v in groupe.items() if v.interruptions} == {
        "carriere_interrompue": 188,
        "smic_carriere_complete~inapte": 116,
        "smic_carriere_complete~ex_invalide": 176,
    }
    cas = groupe["carriere_interrompue"]
    assert cas.requis == 172
    assert cas.moyenne == pytest.approx(170.861349)
    assert cas.cible == pytest.approx(159.1932)
    assert cas.corrige == pytest.approx(0.93170984)
    assert sum(l.contribution for l in groupe.values() if l.interruptions) == pytest.approx(-0.54514364)


def test_l_eic_compare_des_trimestres_utiles_et_non_des_annees_sans_emploi(diagnostic, lignes):
    eic = {g: (total, chomage, plafond) for g, total, chomage, plafond in diagnostic.confronter_eic(lignes)}
    assert eic[1974] == pytest.approx((32.1, 3.5, 9 * 4 * 0.05160181965866))
    assert 1978 not in eic


def test_le_redressement_conserve_droits_effectifs_et_ecart_de_migration(diagnostic):
    _, grille, _, _, durees = diagnostic._donnees()
    p = next(p for p in grille if p.generation == 1975)
    variante = replace(p, completudes=tuple(c * 0.97 for c in p.completudes))
    normal, autre = cout._ajuster_durees([p, variante], durees)
    assert replace(normal, completudes=p.completudes) == p
    assert autre.completudes == pytest.approx([0.97 * c for c in normal.completudes])
    # La correction ne se cumule pas lors d'une seconde consultation du cache.
    assert p in memoire.grille_du_cout()[0]
    assert p.completude(0) == pytest.approx(158.8931 / 172)


def test_la_ventilation_des_profils_retrouve_le_pic(diagnostic):
    courbes = diagnostic.profil_du_pic()
    c = diagnostic.courbure
    assert len(courbes) == 19
    assert sum(c(serie) for serie in courbes.values()) == pytest.approx(0.129, abs=0.02)
    assert c(courbes["cadre"]) == pytest.approx(0.043, abs=0.01)
    assert c(courbes["smic_carriere_complete~inapte"]) < 0
    fixes = diagnostic.profil_du_pic(poids_fixes=2035)
    assert sum(c(serie) for serie in fixes.values()) == pytest.approx(0.120, abs=0.02)


def test_la_ventilation_de_la_revision_retrouve_chaque_annee(diagnostic):
    ecarts = list(diagnostic.comparer_cor())
    assert len(ecarts) == 46
    assert max(ecarts, key=lambda e: abs(e.apres)).annee == 2039
    for e in ecarts:
        assert e.avant + e.interruptions + e.autres == pytest.approx(e.apres, abs=1e-12)
    # L'écart moyen au COR, en points de PIB : les durées par génération l'ont
    # réduit de 0,101 à 0,089 le 29 décembre 2026. Elles l'augmentent depuis le
    # 31, les effectifs lus par génération et le calage du RCI corrigé.
    assert mean(abs(e.avant) for e in ecarts) == pytest.approx(0.076, abs=0.03)
    assert mean(abs(e.apres) for e in ecarts) == pytest.approx(0.133, abs=0.03)
    pic = diagnostic.courbure({e.annee: e.interruptions for e in ecarts})
    assert pic == pytest.approx(0.00097, abs=3e-4)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_durees_et_detecte_une_interruption_deduite_deux_fois(lignes):
    from verifier_carrieres import verifier_catala

    verifier_catala(lignes)
    groupe = [l for l in lignes if l.generation == 1974]
    i = next(i for i, l in enumerate(groupe) if l.profil == "carriere_interrompue")
    groupe[i] = replace(groupe[i], valides=groupe[i].valides - 20)
    with pytest.raises(AssertionError, match="1974"):
        verifier_catala(groupe)


def test_z3_verifie_la_prise_en_compte_unique_des_trimestres(diagnostic):
    pytest.importorskip("z3")
    from verifier_carrieres import prouver_carrieres

    prouver_carrieres()
