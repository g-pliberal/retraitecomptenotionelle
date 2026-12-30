"""Conservation par âge, affiliation et bénéficiaire de réversion."""
import shutil
from fractions import Fraction
from pathlib import Path

import pytest

from retraite_notionnelle.somme import somme_ordonnee


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_flux_reversion
        yield verifier_flux_reversion


catala = pytest.mark.skipif(not shutil.which("catala"), reason="Catala absent")


@pytest.fixture
def tranches(audit):
    lignes = [dict.fromkeys(audit.EFFECTIFS + audit.MASSES, 0) for _ in audit.AGES]
    lignes[0].update(stock_debut=100, sorties=3, age_sortant=8, entrees=5, stock_fin=94,
                     masse_debut_meur=60, masse_sorties_meur=2, masse_age_sortant_meur=6,
                     masse_entrees_meur=3, masse_fin_meur=55)
    lignes[1].update(stock_debut=60, sorties=2, age_entrant=8, entrees=2, stock_fin=68,
                     masse_debut_meur=35, masse_sorties_meur=1, masse_age_entrant_meur=6,
                     masse_entrees_meur=1, masse_fin_meur=41)
    return lignes


@catala
def test_catala_ne_compte_pas_les_changements_d_age_comme_des_entrees(audit, tranches):
    calculs = audit.interpreter([tranches])
    fin, = calculs["clotures"]
    assert [Fraction(l["stock_fin"]) for l in fin[:2]] == [94, 68]
    assert [Fraction(l["masse_fin_meur"]) for l in fin[:2]] == [55, 41]
    bilan, = calculs["bilans"]
    assert {k: Fraction(v) for k, v in bilan.items()} == dict(
        stock_debut=160, survivants=155, entrees=7, stock_fin=162,
        masse_debut_meur=95, masse_survivante_meur=92, masse_entrees_meur=4,
        masse_fin_meur=96, reversion_meur=Fraction(191, 2))


@pytest.mark.parametrize("i,champ", [
    (0, "age_entrant"), (1, "age_entrant"), (-1, "age_sortant"),
    (0, "masse_age_entrant_meur"), (1, "masse_age_entrant_meur"), (-1, "masse_age_sortant_meur"),
    (0, "stock_fin"), (1, "masse_fin_meur"),
])
def test_une_rupture_de_transfert_ou_de_cloture_est_detectee(audit, tranches, i, champ):
    audit._verifier_tranches((2025, "cnav"), tranches, None)
    tranches[i][champ] += 1
    with pytest.raises(AssertionError, match=champ):
        audit._verifier_tranches((2025, "cnav"), tranches, None)


def test_seuls_les_survivants_vieillissent(audit, tranches):
    # La présence d'entrants permet une clôture positive malgré la double sortie.
    tranches[0].update(age_sortant=98, stock_fin=4)
    tranches[1].update(age_entrant=98, stock_fin=158)
    with pytest.raises(ValueError, match="supérieurs au stock"):
        audit._verifier_tranches((2025, "cnav"), tranches, None)


def test_un_flux_negatif_est_refuse(audit, tranches):
    tranches[0].update(entrees=-1, stock_fin=88)
    with pytest.raises(ValueError, match="négatif"):
        audit._verifier_tranches((2025, "cnav"), tranches, None)


@pytest.mark.parametrize("champ", ["stock_debut", "masse_debut_meur"])
def test_la_cloture_devient_le_stock_de_la_meme_tranche(audit, tranches, champ):
    avant = [dict(stock_fin=l["stock_debut"], masse_fin_meur=l["masse_debut_meur"]) for l in tranches]
    audit._verifier_tranches((2026, "cnav"), tranches, avant)
    tranches[1][champ] += 1
    with pytest.raises(AssertionError, match=champ):
        audit._verifier_tranches((2026, "cnav"), tranches, avant)


def test_les_affiliations_ne_donnent_pas_le_nombre_de_personnes(audit):
    def ligne(n, m):
        v = dict.fromkeys(audit.EFFECTIFS + audit.MASSES, 0)
        v.update(stock_debut=n, stock_fin=n, masse_debut_meur=m, masse_fin_meur=m)
        return v

    # Trois personnes perçoivent des deux caisses. Les onze paiements
    # correspondent à huit bénéficiaires distincts.
    caisses = [ligne(6, 40), ligne(5, 30)]
    audit._verifier_union((2025, 65), ligne(8, 70), caisses)
    for n in (5, 12):
        with pytest.raises(AssertionError, match="bornes"):
            audit._verifier_union((2025, 65), ligne(n, 70), caisses)
    with pytest.raises(AssertionError, match="masse_debut_meur"):
        audit._verifier_union((2025, 65), ligne(8, 60), caisses)


def test_reference_drees_et_ventilation_eacr(audit):
    postes = audit._ancrage(audit.Parametres().racine_donnees)
    national = postes.pop(audit.TOUS)
    assert len(postes) == 19
    assert national == dict(stock_debut=4_406_640, masse_debut_meur=38_343)
    assert postes["agirc_arrco"]["stock_debut"] == 2_997_480
    assert somme_ordonnee(p["stock_debut"] for p in postes.values()) > national["stock_debut"]
    assert somme_ordonnee(p["masse_debut_meur"] for p in postes.values()) == national["masse_debut_meur"]
    assert postes["cnav"]["masse_debut_meur"] == 38_343 * Fraction(128445, 375364)


def test_preuves_z3(audit):
    pytest.importorskip("z3")
    audit.prouver()


def test_flux_exportes(audit):
    assert audit.verifier_flux(catala=bool(shutil.which("catala"))) == 46*20*10


@catala
def test_deux_projections_et_leurs_ancrages(audit):
    assert audit.verifier_comptes() == 46


def test_retroprojection_sur_quatre_clotures(audit):
    assert audit.verifier_retrospective(catala=bool(shutil.which("catala"))) == 4*10
