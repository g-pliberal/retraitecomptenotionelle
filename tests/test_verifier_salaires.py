"""Le salaire annuel moyen des salariés privés au voisinage du pic de 2038."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import shutil

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.macro import DonneesMacro


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_salaires

        yield verifier_salaires


@pytest.fixture(scope="module")
def carrieres(audit):
    return audit.calculer_carrieres()


def test_les_colonnes_cnav_distinguent_la_troncature_de_l_arrondi(audit):
    assert audit.verifier_historique() == 769
    passages = list(audit._passages())
    assert len({date for date, *_ in passages}) == 9
    # L'arrondi au plus proche, demi-millième vers le haut, changerait ces cas.
    assert sum(ancien * hausse - publie >= Fraction(1, 2000)
               for _, _, ancien, hausse, publie in passages) == 369


def test_une_colonne_parue_en_cours_d_annee_porte_deja_sa_propre_hausse():
    """La colonne de juillet 2022 relève de 4 % jusqu'au salaire de 2022.
    Tenue pour la dernière, avec les 0,8 % de janvier 2023, elle rend celle
    que la Cnav a publiée : 1,048 pour 2022, 1,059 pour 2021."""
    macro = DonneesMacro(RACINE_DONNEES)
    colonnes = [c for c in macro.revalorisation_portee_au_compte if c[0] <= 2022]
    assert colonnes[-1][:2] == (2022, 7)
    macro.__dict__["revalorisation_portee_au_compte"] = colonnes
    macro.__dict__["derniere_liquidation_revalorisee"] = 2022
    macro.__dict__["inflation"] = lambda annee: 0.008
    lu = macro.coefficient_revalorisation_portee_au_compte
    assert [lu(annee, 2023) for annee in (2020, 2021, 2022)] == [1.063, 1.059, 1.048]
    assert lu(2023, 2024) == 1.008


def test_les_33_pensions_retrouvent_le_demi_sam_hors_surcote(audit, carrieres):
    assert len(carrieres) == 33
    audit.verifier_moteur(carrieres)
    macro = DonneesMacro(RACINE_DONNEES)
    for (code, g), c in carrieres.items():
        mere = code == "carriere_interrompue"
        assert c.annee == g + (66 if code == "cadre" else 64)
        assert c.mois == 2
        assert len(c.retenues_avant) == len(c.retenues_apres) == (23 if mere else 25)
        assert c.salaires[-1].annee == c.annee
        assert c.salaires[-1].fraction_annee == pytest.approx(1 / 12)
        assert max(c.retenues_apres) < c.annee
        assert 0 < c.sam_apres < c.sam_avant
        foyer = {s.annee for s in c.salaires if s.avpf > 0}
        assert foyer == (set(range(g + 29, g + 34)) if mere else set())
        assert foyer.isdisjoint(c.retenues_apres)
        for s in c.salaires:
            assert s.coefficient_apres == macro.coefficient_revalorisation_portee_au_compte(
                s.annee, c.annee, c.mois)
            if s.annee < c.annee:
                assert s.apres == pytest.approx(min(s.revenu + s.avpf, s.plafond) * s.coefficient_apres)
            if s.annee == c.annee - 2:
                # Deux troncatures successives donnent 1,034 et une seule 1,035.
                assert s.coefficient_apres == 1.034
                assert s.coefficient_avant == pytest.approx(1.0175 ** 2)


@pytest.mark.parametrize("code,generation,avant,apres,ecretes", [
    ("cadre", 1972, 59174.50, 58955.52, 25),
    ("salaire_moyen", 1974, 57695.90, 57483.66, 7),
    ("carriere_interrompue", 1974, 52595.25, 52405.66, 0),
])
def test_sam_et_plafond_du_depart_de_2038(carrieres, code, generation, avant, apres, ecretes):
    c = carrieres[code, generation]
    assert (c.sam_avant, c.sam_apres) == pytest.approx((avant, apres), abs=0.005)
    assert sum(s.revenu > s.plafond for s in c.salaires if s.annee in c.retenues_apres) == ecretes


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_recalcule_classement_et_sam_et_detecte_une_annee_en_trop(audit, carrieres):
    audit.verifier_catala(carrieres)
    cle = "carriere_interrompue", 1974
    c = carrieres[cle]
    with pytest.raises(AssertionError, match="retenues_apres"):
        audit.verifier_catala({cle: replace(c, retenues_apres=c.retenues_apres + (c.annee,))})
    with pytest.raises(AssertionError, match="sam_apres"):
        audit.verifier_catala({cle: replace(c, sam_apres=c.sam_avant)})


def test_z3_verifie_la_troncature_et_la_selection(audit):
    pytest.importorskip("z3")
    audit.prouver_sam()
