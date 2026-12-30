"""Contrôles du mélange des départs, sans construire la grille de carrières."""
from fractions import Fraction
from pathlib import Path
import shutil

import pytest

from retraite_notionnelle import cout


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_comportements

        yield verifier_comportements


JANVIER = 12 * 2038
CHOIX = (2038, JANVIER, JANVIER + 12, 0.25, 12000, 24000)
catala = pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")


@pytest.mark.parametrize("lignes,motif", [
    ([], "Aucun"),
    ([(2038, -1, JANVIER, 0.3, 5, 6)], "dates"),
    ([(2038, JANVIER, JANVIER + 0.5, 0.3, 5, 6)], "dates"),
    ([(2038, JANVIER, JANVIER, -0.01, 5, 6)], "part"),
    ([(2038, JANVIER, JANVIER, 1.01, 5, 6)], "part"),
    ([(2038, JANVIER, JANVIER, 0.5, -1, 6)], "montant"),
    ([(2038, JANVIER, JANVIER, 0.5, 1, float("nan"))], "montant"),
])
def test_un_choix_incoherent_est_refuse_avant_catala(audit, lignes, motif):
    with pytest.raises(ValueError, match=motif):
        audit.verifier_catala(lignes)


@catala
def test_catala_calcule_les_mois_de_chaque_branche_avant_de_ponderer_les_montants(audit):
    # Les trois quarts partent en 2038, chacun touchant 6,5 mois en moyenne.
    # Les autres ont une pension double et ne partent qu'en 2039.
    bilan, = audit._interpreter([audit._choix(CHOIX)])
    assert {nom: Fraction(v) for nom, v in bilan.items()} == {
        "date_moyenne": JANVIER + 3, "stock": Fraction(3, 4), "flux": Fraction(3, 4),
        "mois_servis": Fraction(39, 8), "droits_annuels": 15000, "versements": 4875}
    assert audit.verifier_catala([CHOIX]) == 1


@catala
def test_catala_avance_et_retarde_les_douze_dates_y_compris_aux_bornes(audit):
    cas = ((an, JANVIER + m, JANVIER + 11 - m + deplacement, p, 19500.15, 32001.55)
           for an in range(2036, 2042) for m in range(12)
           for deplacement in (-12, 12) for p in (0, 0.13, 0.75, 1))
    assert audit.verifier_catala(cas) == 6 * 12 * 2 * 4


@catala
def test_catala_detecte_une_mensualite_qui_compterait_comme_une_annee(audit, monkeypatch):
    monkeypatch.setattr(cout, "_servie", cout._partie)
    with pytest.raises(AssertionError, match="mois_servis"):
        audit.verifier_catala([CHOIX])


@catala
def test_catala_detecte_un_flux_qui_recompterait_les_assures_deja_partis(audit, monkeypatch):
    partie = cout._partie
    monkeypatch.setattr(cout, "_partie", lambda an, d, m: 0 if an == 2038 else partie(an, d, m))
    with pytest.raises(AssertionError, match="flux"):
        audit.verifier_catala([(2039, *CHOIX[1:])])


def test_z3_conserve_les_personnes_et_distingue_mois_et_montants(audit):
    pytest.importorskip("z3")
    audit.prouver_comportements()
