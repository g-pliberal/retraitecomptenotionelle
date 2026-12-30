"""Conservation et unités du diagnostic de la grille de population."""
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as paths:
        paths.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import audit_population_trajectoire

        yield audit_population_trajectoire


def _variante(facteur):
    return SimpleNamespace(part_de_la_generation=lambda g: facteur if g == 1974 else 1.0)


def test_le_poids_redistribue_ne_compte_qu_une_fois_chaque_transfert(audit):
    variantes = [_variante(0.0), _variante(1.25)]
    assert audit.redistribution(variantes, [20, 80], 1974) == {
        "variantes_positives": 1, "poids_redistribue_pct": 20}
    assert audit.redistribution(variantes, [20, 80], 1970) == {
        "variantes_positives": 2, "poids_redistribue_pct": 0}
    with pytest.raises(ValueError, match="non conservée"):
        audit.redistribution(variantes, [20, 70], 1974)
    for x in (-1, float("nan")):
        with pytest.raises(ValueError, match="non fini ou négatif"):
            audit.redistribution([_variante(x)], [10], 1974)


def test_ecarts_en_points_de_pib_et_sur_toute_la_projection(audit):
    cor = SimpleNamespace(depense=lambda an: 0.14)
    parts = {an: 0.14 + (1 if an % 2 else -1) * 0.002 for an in range(2025, 2071)}
    resultat = audit.ecarts(parts, cor)
    assert resultat["erreur_absolue_moyenne_pt"] == pytest.approx(0.2)
    assert resultat["ecarts_pt"][2038] == pytest.approx(-0.2)
    del parts[2038]
    with pytest.raises(ValueError, match="46 exercices"):
        audit.ecarts(parts, cor)


def test_les_pseudo_caisses_conservent_les_cas_hors_affectation(audit):
    from dataclasses import replace
    g = audit.grille
    cas, _, _ = g.pseudo(g.reference())
    assert tuple(replace(p, caisses=c.caisses) for p, c in zip(
        cas, g.GRILLE_DU_COUT, strict=True)) == g.GRILLE_DU_COUT
