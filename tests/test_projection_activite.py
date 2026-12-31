"""Le calage des actifs précède la liquidation et la lecture du COR."""
import csv
import io
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle.config import Parametres
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs/mesures/197"


@pytest.fixture(scope="module")
def activite():
    with pytest.MonkeyPatch.context() as paths:
        paths.syspath_prepend(str(RACINE / "scripts"))
        import calage_activite
        import projection_activite
        yield calage_activite, projection_activite


@pytest.fixture(scope="module")
def matrices(activite):
    c, p = activite
    racine = Parametres().racine_donnees
    return c.transitions(racine, p.lire_marges(racine))


def test_solution_de_reference_de_trajectoire(activite):
    c, _ = activite
    t = c.caler([80, 20], [[0.5, 0.25, 0.25], [0.5, 0.5, 0]], [48, 42, 10])
    assert t.finales[0] == pytest.approx((0.5, 0.375, 0.125), rel=0, abs=1e-10)
    assert t.finales[1] == pytest.approx((0.4, 0.6, 0), rel=0, abs=1e-10)
    assert t.finales[1][2] == 0
    assert t.deplacement() == pytest.approx(12)


@pytest.mark.parametrize("effectifs, bases, cibles, erreur", [
    ([1, 2], [[1]], [3], "Dimensions"),
    ([1], [[0.8, 0.3]], [1, 0], "Probabilités"),
    ([1], [[0.8, 0.2]], [1, 1], "Totaux"),
    ([1], [[0.8, 0.2]], [float("nan"), 1], "Totaux"),
    ([1], [[1, 0]], [0.5, 0.5], "hors support"),
    # Chacune des quatre colonnes peut porter seule sa marge, mais les
    # deux premières ne peuvent atteindre ensemble 1,2 à partir d'une tête.
    ([1, 1], [[0.5, 0.5, 0, 0], [0, 0, 0.5, 0.5]], [0.6, 0.6, 0.4, 0.4], "non convergent"),
])
def test_refus_sans_abandon_silencieux_de_marge(activite, effectifs, bases, cibles, erreur):
    c, _ = activite
    with pytest.raises(ValueError, match=erreur):
        c.caler(effectifs, bases, cibles)


def test_toutes_les_marges_et_les_fermetures(activite, matrices):
    c, p = activite
    marges = p.lire_marges(Parametres().racine_donnees)
    assert list(matrices) == list(range(2024, 2071))
    for an, t in matrices.items():
        assert t.residu <= 1e-6
        for age, ligne in zip(c.AGES, t.finales, strict=True):
            assert somme_ordonnee(ligne) == pytest.approx(1, abs=1e-12)
            for s, an_fin in c.FERMETURE.items():
                if age < 62 and an - age + c.ENTREE[s] > an_fin:
                    assert ligne[c.SECTEURS.index(s)] == 0
        totaux = dict(zip(c.DESTINATIONS, c._totaux(t.effectifs, t.finales), strict=True))
        assert totaux.pop("chomage") == pytest.approx(marges[an].chomeurs, abs=1e-6)
        assert totaux == pytest.approx(marges[an].cotisants, abs=1e-6)
    sortie = io.StringIO()
    c.ecrire_transitions(matrices, sortie)
    assert sortie.getvalue() == (NOTE / "2026-12-30-transitions-activite.csv").read_text()


def _profil(code, age):
    return SimpleNamespace(code=code, generation=1980, liquidation=lambda i: 1980 + i + age,
                           options=lambda i: (), droits=lambda i: (),
                           survie=lambda i, an: 0.9 if code == "militaire" else 0.8)


def test_cohortes_sans_anticipation_et_profils_sortis(activite, matrices):
    c, p = activite
    grille = [_profil("militaire", 48), _profil("artisan", 67), _profil("cadre", 64)]
    poids = dict(militaire=0.1, artisan=0.2, cadre=0.7)
    w = dict(p.poids_cohortes(grille, poids, matrices))
    assert not w[2025]
    assert w[2026][1980]["artisan"] != poids["artisan"]
    assert w[2028][1980]["militaire"] == w[2070][1980]["militaire"]
    assert w[2028][1980]["cadre"] != w[2070][1980]["cadre"]
    assert w[2035][1980] == w[2070][1980]
    for an, cohortes in w.items():
        survies = p._survies(grille, poids, cohortes, an)
        for g, profils in cohortes.items():
            assert min(profils.values()) >= 0
            assert somme_ordonnee(profils.values()) == pytest.approx(1, abs=1e-12)
            assert somme_ordonnee(poids[k] * survies[k, 1980, g - 1980]
                                  for k in profils) == pytest.approx(1, abs=1e-12)
    # Modifier le chômage en 2030 n'influence pas les années de service déjà dues.
    racine = Parametres().racine_donnees
    marges = p.lire_marges(racine)
    m = marges[2030]
    actifs = m.emploi / 0.90
    marges[2030] = replace(m, taux_chomage=0.1, actifs=actifs, chomeurs=actifs * 0.1)
    choc = c.transitions(racine, marges)
    v = dict(p.poids_cohortes(grille, poids, choc))
    assert all(v[an] == w[an] for an in range(2024, 2031))
    assert v[2031][1980] != w[2031][1980]


def test_raccord_avec_une_observation_unique(activite, tmp_path):
    _, p = activite
    chemin = tmp_path / "comptes_retraite.csv"
    donnees = ("annee,poste,part_pib\n2024,ressources,0.12\n"
               "2024,depenses,0.13\n2025,depenses,inutilisable\n")
    chemin.write_text(donnees)
    assert p._observation(tmp_path, "comptes_retraite", 2024, "part_pib", "depenses") == 0.13
    chemin.write_text(donnees + "2024,depenses,0.14\n")
    with pytest.raises(ValueError):
        p._observation(tmp_path, "comptes_retraite", 2024, "part_pib", "depenses")


def test_projection_autonome_reproduit_le_csv(activite):
    # Le rejeu complet sans cache, sur les fichiers expurgés de leurs données
    # futures, est séparé dans scripts/tester_independance_activite.py.
    _, p = activite
    projection = p.projeter(Parametres(), part_fixe=True)
    assert list(projection) == list(range(2025, 2071))
    # Le relevé garde les chiffres de sa date. Les corrections du modèle les
    # déplacent un peu ; un centième dirait que la projection a changé.
    with (NOTE / "2026-12-30-calage-activite.csv").open() as fichier:
        for ligne, resultat in zip(csv.DictReader(fichier), projection.values(), strict=True):
            assert int(ligne["annee"]) == resultat.annee
            assert float(ligne["modele_pct_pib"]) == pytest.approx(
                resultat.modele_pct_pib, rel=0.01)


def test_un_profil_sans_poids_ne_recoit_aucun_survivant(activite, matrices):
    _, p = activite
    grille = [_profil("militaire", 48), _profil("artisan", 67), _profil("cadre", 64)]
    poids = dict(militaire=0.0, artisan=0.2, cadre=0.8)
    parts = dict(p.poids_cohortes(grille, poids, matrices))[2040]
    assert parts[1980]["militaire"] == 0
    survivants = p._survies(grille, poids, parts, 2040)
    assert ("militaire", 1980, 0) not in survivants
