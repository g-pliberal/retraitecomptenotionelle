"""Poids, effectifs des cohortes et résidus une fois les survies réalignées."""
import csv
from dataclasses import replace
from io import StringIO
from pathlib import Path
from statistics import mean

import pytest

from retraite_notionnelle import calage_cohortes as calage
from retraite_notionnelle import cout, memoire

from outils_releves import meme_forme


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


def test_un_groupe_sans_independant_garde_ses_proportions():
    """L'artisan passe de 0,1 à 0,2 ; la somme des poids et le partage de la
    dépense entre le privé et l'État ne bougent pas. L'État garde ses trois
    administratifs pour un policier, soit 0,3 k et 0,1 k. La somme donne
    s + 0,2 + 0,4 k = 1 pour le salarié s, le partage s + 0,1 = 1,1 × 0,5 k.
    D'où k = 18/19 et s = 8/19. Au premier réglage, une unité d'artisan de
    plus retire donc 15/19 au salarié et 4/19 à l'État."""
    avant = {"salarié": 0.5, "artisan": 0.1, "administratif": 0.3, "policier": 0.1}
    pensions = {"salarié": 1.0, "artisan": 0.5, "administratif": 1.0, "policier": 2.0}
    etat = {"administratif", "policier"}
    masses = {c: {"privé": (c not in etat) * part * pensions[c],
                  "État": (c in etat) * part * pensions[c]} for c, part in avant.items()}
    assert cout._direction_rci(avant, avant, masses) == pytest.approx(
        {"salarié": -15 / 19, "artisan": 1, "administratif": -3 / 19, "policier": -1 / 19})

    droits = [(calage.GROUPES + (c in etat), i, pensions[c]) for i, c in enumerate(avant)]
    cohorte = calage.Cohorte([(i, 1.0) for i in range(4)], [(calage.RCI, 1, 1000.0), *droits])
    initial = list(avant.values())
    assert cout._profils_figes(masses) == [["administratif", "policier"]]
    assert calage.ajuster([cohorte], initial, initial, 200.0, [0.55, 0.5], [[2, 3]]) == (
        pytest.approx([8 / 19, 1 / 5, 27 / 95, 9 / 95]))


def test_les_complementaires_ne_figent_pas_les_salaries():
    """En 2013, aucun artisan parti n'a encore droit à l'Arrco de ses débuts.
    Les complémentaires, que les salariés touchent en second, ne sont pas pour
    autant une caisse à part : y figer le partage entre le salarié s et le
    cadre c ne laisserait plus aucune place à l'artisan. Il passe de 0,1 à
    0,2, l'État garde 0,3 k et 0,1 k. La somme s + c + 0,2 + 0,4 k = 1 et le
    partage s + c + 0,1 = 0,55 k donnent encore k = 18/19 ; les
    complémentaires, s / 2 + 2 c = 0,4 k, d'où c = 32/285 et s = 88/285."""
    avant = {"salarié": 0.4, "cadre": 0.1, "artisan": 0.1, "administratif": 0.3, "policier": 0.1}
    pensions = {"salarié": (1, 0.5, 0), "cadre": (1, 2, 0), "artisan": (0.5, 0, 0),
                "administratif": (0, 0, 1), "policier": (0, 0, 2)}
    groupes = "prive", "complementaires", "fonction_publique_etat"
    masses = {c: {g: part * p for g, p in zip(groupes, pensions[c])} for c, part in avant.items()}
    assert cout._profils_figes(masses) == [["administratif", "policier"]]
    direction = cout._direction_rci(avant, avant, masses)
    assert direction == pytest.approx({"salarié": -52 / 57, "cadre": 7 / 57, "artisan": 1,
                                       "administratif": -3 / 19, "policier": -1 / 19})
    assert avant["cadre"] + 0.1 * direction["cadre"] == pytest.approx(32 / 285)
    assert avant["salarié"] + 0.1 * direction["salarié"] == pytest.approx(88 / 285)


def _verifier_contraintes(controles):
    assert [l.annee for l in controles] == list(range(2013, 2071))
    for l in controles:
        assert abs(l.rci) < 0.001, l
        assert max(l.ecart_groupes, l.ecart_profils) < 1e-7, l
        # L'artisan part tard : les retraités d'une année reculent un peu.
        assert -1.5 < l.retraites < 0 and -1.5 < l.cnav < 0, l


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
    # Le poids des profils et leur survie creusent chacun la courbure, et
    # davantage ensemble.
    assert v[False, False] < min(v[False, True], v[True, False])
    assert max(v[False, True], v[True, False]) < v[True, True]
    assert v[False, False] == pytest.approx(0.10, abs=0.01)
    assert v[True, True] == pytest.approx(0.13, abs=0.01)


def test_le_releve_des_naissances_en_janvier_a_poids_fixes_garde_les_seuls_droits_ouverts(diagnostic):
    entrees = list(diagnostic.entrees())
    assert len(entrees) == len({(an, code) for an, code, *_ in entrees}) == 19 * 11
    # Les mêmes générations partent les mêmes années qu'au relevé du 29
    # décembre 2026, dont les effectifs et les montants gardent leur date.
    dossier = Path(__file__).resolve().parents[1] / "docs" / "mesures" / "197"
    with (dossier / "2026-12-29-les-poids-et-les-generations-entrees.csv").open(encoding="utf-8") as f:
        for ligne, releve in zip(sorted(entrees), csv.DictReader(f), strict=True):
            assert ligne[:3] == (int(releve["annee"]), releve["profil"], int(releve["generation"]))
    for an, code, generation, effectif, mensuel, masse in entrees:
        assert 2035 <= an <= 2045 and generation < an
        assert effectif > 0 and mensuel > 0 and masse > 0
    assert sum(e[3] for e in entrees if e[0] == 2038) == pytest.approx(845_600, rel=0.01)
    effets = list(diagnostic.demographie())
    assert len(effets) == 19
    for code, age, volume, survie, ecart in effets:
        flux = {an: n for an, profil, g, n, *_ in entrees if profil == code and an - g == age}
        assert len(flux) == 11
        difference = mean(flux[a] for a in range(2036, 2039)) - mean(flux[a] for a in range(2039, 2046))
        assert volume + survie == pytest.approx(difference, abs=1e-8)
        assert ecart == pytest.approx(difference, abs=1e-8)
    # Le recul des entrées tient aux naissances, presque pas à la survie.
    assert sum(e[2] for e in effets) == pytest.approx(30_000, rel=0.1)
    assert 0 < sum(e[3] for e in effets) < 0.05 * sum(e[2] for e in effets)


def test_les_ecarts_au_cor_se_relevent_comme_le_releve_publie(diagnostic):
    dossier = Path(__file__).resolve().parents[1] / "docs" / "mesures" / "197"
    sortie = StringIO()
    diagnostic.ecrire_ecarts(sortie)
    meme_forme(sortie.getvalue(), dossier / "2026-12-29-les-premiers-departs-cor.csv", 2)
    for l in csv.DictReader(StringIO(sortie.getvalue())):
        l = {cle: float(valeur) for cle, valeur in l.items()}
        for quand in ("avant", "apres"):
            assert l[f"ecart_{quand}_pt"] == pytest.approx(
                l[f"modele_{quand}_pct_pib"] - l["cor_pct_pib"], abs=2e-9)
        assert l["variation_pt"] == pytest.approx(l["ecart_apres_pt"] - l["ecart_avant_pt"], abs=2e-9)


def test_sensibilite_au_point_de_depart_du_calage(diagnostic):
    """Deux projections satisfont les contraintes mais répartissent
    différemment les profils. Partir des poids d'avant le réglage des
    indépendants, et non de son premier résultat, déplace la dépense de moins
    de deux centièmes de point de PIB."""
    from diagnostic_carrieres import _donnees
    from diagnostic_comportements import sans_comportements

    s, grille, population, _, _ = _donnees(etaler_naissances=True)
    racine = s.parametres.racine_donnees
    comptes = diagnostic.ComptesRetraite(racine)
    avenir = sans_comportements()
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE,
                                       cout.HORIZON)
    ajuster = calage.ajuster

    def depuis_les_poids_avant_rci(cohortes, initial, premier, *reste):
        return ajuster(cohortes, initial, initial, *reste)

    # La grille et la projection de référence viennent de la mémoire des
    # calculs ; elle ne se tait que pour le second calage.
    with pytest.MonkeyPatch.context() as remplacement, memoire.modele_modifie():
        remplacement.setattr(calage, "ajuster", depuis_les_poids_avant_rci)
        servir = cout._service_comparable(
            s, grille, population, revalo, comptes.decomposition, diagnostic.DepensesRetraite(racine),
            cas_types=diagnostic.GRILLE_DU_COUT, ponderation="effectifs", effectifs=s.effectifs,
            comportements=False)
        service = {an: servir(an) for an in avenir.service}
    rapport = {an: r * service[an].masse / avenir.service[an].masse
               for an, r in avenir.rapport_service.items()}
    variante = replace(avenir, service=service, rapport_service=rapport)
    reference = avenir.parts_pib_champ_cor(comptes)
    ecarts = [100 * abs(part - reference[an])
              for an, part in variante.parts_pib_champ_cor(comptes).items()]
    assert 0 < max(ecarts) < 0.02
    for an in range(2013, 2071):
        assert service[an].beneficiaires == pytest.approx(avenir.service[an].beneficiaires, rel=1e-3)
