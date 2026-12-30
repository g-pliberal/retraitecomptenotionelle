"""Poids, effectifs des cohortes et résidus une fois les survies réalignées."""
import csv
from dataclasses import replace
from io import StringIO
from pathlib import Path
from statistics import mean

import pytest

from retraite_notionnelle import calage_cohortes as calage


@pytest.fixture(scope="module")
def diagnostic():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import diagnostic_ponderation
        yield diagnostic_ponderation


def test_la_derivee_tient_compte_des_survies_des_autres_profils():
    # Le troisième profil ne touche pas encore de pension, mais il compte
    # déjà dans le dénominateur de survie de la première génération.
    cohortes = [
        calage.Cohorte([(0, 0.6), (1, 0.9), (2, 1.0)], [(0, 0, 100), (0, 1, 40)]),
        calage.Cohorte([(0, 1.0), (1, 1.0)], [(0, 0, 20), (1, 1, 60)]),
    ]
    poids = [0.2, 0.3, 0.5]
    niveaux, derivees = calage._mesurer(cohortes, poids, 2)
    assert niveaux == pytest.approx([(12 + 10.8) / 0.89 + 4, 18])
    assert derivees[0][2] != 0
    assert derivees[1] == pytest.approx([0, 60, 0])
    for i in range(len(poids)):
        def modifier(epsilon):
            variante = poids.copy()
            variante[i] += epsilon
            return calage._mesurer(cohortes, variante, 2)[0]
        avant, apres = modifier(-1e-6), modifier(1e-6)
        for j in range(len(niveaux)):
            assert derivees[j][i] == pytest.approx((apres[j] - avant[j]) / 2e-6, abs=1e-7)


def test_le_pas_respecte_les_equations_redondantes_et_refuse_les_incompatibles():
    # Une contrainte de somme nulle et deux écritures de la même différence.
    contraintes = [([1., 1.], 0.), ([1., -1.], 0.2), ([2., -2.], 0.4)]
    assert calage._pas(contraintes, [0.4, 0.8]) == pytest.approx([0.1, -0.1])
    with pytest.raises(ValueError, match="incompatibles"):
        calage._pas(contraintes + [([1., -1.], 0.3)], [0.4, 0.8])


def _verifier_contraintes(controles):
    assert [l.annee for l in controles] == list(range(2013, 2071))
    for l in controles:
        assert max(abs(l.personnes), abs(l.cnav), abs(l.rci)) < 0.001, l
        assert l.ecart_groupes < 1e-7, l


def test_le_calage_des_58_annees_tient_apres_la_redistribution_des_survivants(diagnostic):
    _verifier_contraintes(list(diagnostic.controler_calage()))


def test_le_calage_tient_avec_les_departs_anterieurs_au_taux_plein(diagnostic):
    grille, _, _, _, _, _ = diagnostic.grille_corrigee()
    demi = diagnostic.cout._DEMI_TRANCHE
    assert any(p.part_partie(i, 2038) > 0 and p.liquidation(i) > 2038
               for p in grille for i in range(-demi, demi + 1))
    _verifier_contraintes(list(diagnostic.controler_calage(comportements=True)))


def test_poids_et_survies_sont_separes_avant_de_les_croiser(diagnostic):
    v = diagnostic.croiser_poids_survies()
    # La ventilation par génération, avec le mois propre à chaque droit,
    # doit retrouver la courbure du service étalé des trois exercices.
    effets = diagnostic.bilan(diagnostic.calculer_lignes())
    assert effets["total"] == pytest.approx(v[True, True], abs=1e-12)
    assert effets["renouvellement"] == pytest.approx(v[False, False], abs=1e-12)
    assert v[False, False] == pytest.approx(0.09340147, abs=1e-8)
    assert v[False, True] == pytest.approx(0.11568092, abs=1e-8)
    assert v[True, False] == pytest.approx(0.11489394, abs=1e-8)
    assert v[True, True] == pytest.approx(0.13735801, abs=1e-8)


def test_le_releve_des_naissances_en_janvier_a_poids_fixes_garde_les_seuls_droits_ouverts(diagnostic):
    entrees = list(diagnostic.entrees())
    assert len(entrees) == len({(an, code) for an, code, *_ in entrees}) == 19 * 11
    dossier = Path(__file__).resolve().parents[1] / "docs" / "mesures" / "197"
    with (dossier / "2026-12-29-les-poids-et-les-generations-entrees.csv").open(encoding="utf-8") as f:
        for ligne, releve in zip(sorted(entrees), csv.DictReader(f), strict=True):
            assert ligne[:3] == (int(releve["annee"]), releve["profil"], int(releve["generation"]))
            assert ligne[3:] == pytest.approx((float(releve["effectif_moyen"]),
                                               float(releve["mensuel_eur_2026"]),
                                               float(releve["premier_exercice_pt_pib"])), rel=1e-10)
    for an, code, generation, effectif, mensuel, masse in entrees:
        assert 2035 <= an <= 2045 and generation < an
        assert effectif > 0 and mensuel > 0 and masse > 0
    assert sum(e[3] for e in entrees if e[0] == 2038) == pytest.approx(842864, abs=0.5)
    effets = list(diagnostic.demographie())
    assert len(effets) == 19
    for code, age, volume, survie, ecart in effets:
        flux = {an: n for an, profil, g, n, *_ in entrees if profil == code and an - g == age}
        assert len(flux) == 11
        difference = mean(flux[a] for a in range(2036, 2039)) - mean(flux[a] for a in range(2039, 2046))
        assert volume + survie == pytest.approx(difference, abs=1e-8)
        assert ecart == pytest.approx(difference, abs=1e-8)
    assert sum(e[2] for e in effets) == pytest.approx(27640.09, abs=0.01)
    assert sum(e[3] for e in effets) == pytest.approx(778.50, abs=0.01)


def test_les_ecarts_au_cor_sont_ceux_du_releve_publie(diagnostic):
    dossier = Path(__file__).resolve().parents[1] / "docs" / "mesures" / "197"
    attendu = dossier / "2026-12-29-les-premiers-departs-cor.csv"
    sortie = StringIO()
    diagnostic.ecrire_ecarts(sortie)
    assert sortie.getvalue() == attendu.read_text(encoding="utf-8")


def test_sensibilite_au_point_de_depart_du_calage(diagnostic, monkeypatch):
    """Deux projections satisfont les contraintes mais répartissent différemment les profils."""
    from diagnostic_carrieres import _donnees
    from diagnostic_comportements import sans_comportements
    from retraite_notionnelle import cout

    s, grille, population, _, _ = _donnees(etaler_naissances=True)
    racine = s.parametres.racine_donnees
    comptes = diagnostic.ComptesRetraite(racine)
    avenir = sans_comportements()
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE,
                                       cout.HORIZON)
    ajuster = calage.ajuster

    def depuis_les_poids_avant_rci(cohortes, initial, premier, cible, parts):
        return ajuster(cohortes, initial, initial, cible, parts)

    monkeypatch.setattr(calage, "ajuster", depuis_les_poids_avant_rci)
    servir = cout._service_comparable(
        s, grille, population, revalo, comptes.decomposition, diagnostic.DepensesRetraite(racine),
        cas_types=diagnostic.GRILLE_DU_COUT, ponderation="effectifs", effectifs=s.effectifs,
        comportements=False)
    service = {an: servir(an) for an in avenir.service}
    rapport = {an: r * service[an].masse / avenir.service[an].masse
               for an, r in avenir.rapport_service.items()}
    variante = replace(avenir, service=service, rapport_service=rapport)
    ecarts = {an: 100 * (part - comptes.depense(an))
              for an, part in variante.parts_pib_champ_cor(comptes).items()}
    assert ecarts[2038] == pytest.approx(0.2408914, abs=1e-6)
    assert mean(map(abs, ecarts.values())) == pytest.approx(0.11292703)
    for an in range(2013, 2071):
        assert service[an].beneficiaires == pytest.approx(avenir.service[an].beneficiaires, abs=0.001)
