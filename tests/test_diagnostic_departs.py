"""Calendrier des primo-liquidants et comparaisons à périmètre commun."""
from dataclasses import replace
from io import StringIO
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

import pytest

from retraite_notionnelle import cout, memoire
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.equilibre import ComptesRetraite

from outils_releves import meme_forme


@pytest.fixture(scope="module")
def diagnostic():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import diagnostic_departs

        yield diagnostic_departs


def test_seule_la_grille_comparable_change_et_une_seule_fois():
    grille, _ = memoire.grille_du_cout()
    service = cout._grille_de_service(grille)
    assert len(service) == len(grille)
    for initial, etale in zip(grille, service, strict=True):
        assert not initial.mois
        assert etale.mois == initial.calendrier
        assert replace(etale, mois=()) == initial
    assert cout._grille_de_service(service) == service


def test_le_flux_ne_compte_pas_le_changement_des_poids_ni_les_ouvertures_differees(diagnostic):
    grille, _ = memoire.grille_du_cout()
    # Une cohorte de 1975. Deux pensions ouvertes en novembre 2037, la
    # troisième en 2039. Deux mois de naissances en 2037 et dix en 2038.
    droits = (cout.DroitLiquide("cnracl", 2037, 11, 1200),
              cout.DroitLiquide("ircantec", 2037, 11, 300),
              cout.DroitLiquide("regime_general", 2039, 2, 600))
    p = replace(grille[0], generation=1975, departs=(2100, 2100, 2037, 2100, 2100),
                calendrier=(1, 1, 11, 1, 1), liquidations=((), (), droits, (), ()), survies=())
    pop = SimpleNamespace(effectif=lambda age, an: 1200 if an - age == 1975 else 0)
    donnees = (cout._grille_de_service([p]), pop, None,
               lambda an: {p.code: 0.6 if an == 2037 else 0.3}, None, None)
    cas = {(an, age): n * t / 100 for an, age, n, t in
           diagnostic.premiers_departs(donnees, range(2037, 2040))}
    assert cas[2037, 62] == pytest.approx(1200 * 0.6 * 2 / 12)
    assert cas[2038, 63] == pytest.approx(1200 * 0.3 * 10 / 12)
    assert cas[2039, 64] == 0


@pytest.fixture(scope="module")
def grilles(diagnostic):
    return diagnostic.grille_du_pic(etaler_naissances=False), diagnostic.grille_du_pic()


@pytest.fixture(scope="module")
def lecture(diagnostic, grilles):
    avant, apres = grilles
    lignes = diagnostic.calculer_lignes(avant), diagnostic.calculer_lignes(apres)
    return lignes, list(diagnostic.comparer_flux(avant, apres))


def test_les_flux_retrouvent_les_441_taux_et_ne_fabriquent_pas_de_projection_drees(diagnostic, lecture):
    _, flux = lecture
    observes = [l for l in flux if l.drees is not None]
    assert len(observes) == 21 * 21
    assert {(l.annee, l.age) for l in observes} == {
        (y, age) for y in range(2004, 2025) for age in range(50, 71)}
    assert all(0 <= z <= 100 for f in flux for z in (f.avant, f.apres))
    assert next(f.drees for f in observes if f.annee == 2024 and f.age == 62) == 24.52
    annualise = list(diagnostic.bilan_flux(flux))
    assert len(annualise) == 21 + 11
    for an, _, _, ref in annualise:
        assert (ref is None) == (an >= 2035)
    # Les départs de 2024, naissances de janvier puis de toute l'année, contre
    # ceux de la DREES. L'étalement des naissances en rapproche la grille.
    assert annualise[20][1:3] == pytest.approx((667_000, 657_000), rel=0.03)
    assert annualise[20][3] == pytest.approx(683_862, abs=0.5)
    avant, apres = (mean(abs(t[j] - t[3]) for t in annualise if t[3] is not None)
                    for j in (1, 2))
    assert apres < 0.8 * avant and avant == pytest.approx(92_000, rel=0.1)
    avant, apres = (mean(abs(getattr(f, champ) - f.drees) for f in observes)
                    for champ in ("avant", "apres"))
    assert apres < avant < 3.2
    # Inclure les militaires dans le total projeté, sans les comparer aux 50–70 ans.
    pic = next(t for t in annualise if t[0] == 2038)
    assert pic[1:3] == pytest.approx((845_000, 845_000), rel=0.03)
    assert any(f.age == 48 and f.apres > 0 for f in flux)


def test_les_cinq_releves_publies_se_refont(diagnostic, lecture):
    for mode, cles in (("generations", 1), ("anticipes", 2), ("classes", 2), ("2024", 2), ("flux", 3)):
        sortie = StringIO()
        diagnostic.ecrire(sortie, mode, *lecture)
        note = diagnostic.NOTE
        meme_forme(sortie.getvalue(), note.with_name(note.name + "-" + mode + ".csv"), cles)


def test_la_variante_eic_isole_le_calendrier_a_poids_de_generation_fixes(diagnostic, lecture, grilles):
    ages, flux = diagnostic.sensibilite_entree(grilles[1])
    grille = diagnostic.ages_cor(lecture[0][1])
    for g in range(1968, 1981):
        assert ages[g][0] == pytest.approx(grille[g][0])
    assert ages[1974][0] < grille[1974][1] < ages[1974][1]
    assert ages[1974][1] == pytest.approx(64.87, abs=0.2)
    # L'entrée dans l'emploi selon la génération avance des départs à 2038 et
    # vide 2039.
    assert flux[2038] == pytest.approx([839_000, 848_000], rel=0.03)
    assert flux[2039] == pytest.approx([830_000, 724_000], rel=0.03)
    assert flux[2038][0] < flux[2038][1] and flux[2039][0] > flux[2039][1]


def test_le_calendrier_seul_et_le_recalage_ont_des_effets_opposes_en_2038(diagnostic, lecture, grilles):
    avant, apres = grilles
    cor = ComptesRetraite(RACINE_DONNEES)
    bilans = list(diagnostic.effet_calendrier(avant, apres))
    grille = {an: (a, b) for an, a, b, _ in diagnostic.bilan_flux(lecture[1])}
    for an, flux, ecarts in bilans:
        assert (flux[0], flux[2]) == pytest.approx(grille[an])
        assert ecarts[2] == pytest.approx(100 * (apres[5][an] - cor.depense(an)), abs=1e-9)
    assert [an for an, _, _ in bilans] == list(range(2035, 2046))
    _, flux, ecarts = bilans[3]
    # Étaler les naissances ajoute des départs et de la dépense ; recaler les
    # poids en retire.
    assert flux[0] < flux[2] < flux[1] < 1.002 * flux[0]
    assert ecarts[2] < ecarts[0] < ecarts[1]
    assert ecarts == pytest.approx((0.342, 0.342, 0.328), abs=0.05)
