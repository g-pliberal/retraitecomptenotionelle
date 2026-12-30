"""Vérification indépendante des effets de masse et de poids autour de 2038."""
from pathlib import Path
import shutil
from types import SimpleNamespace

import pytest


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_ponderation

        yield verifier_ponderation


@pytest.fixture
def lignes():
    # Une cohorte s'éteint, une autre commence à toucher sa pension en 2038.
    # Un poids peut rester positif en l'absence de tout versement.
    def ligne(g, an, poids, masse, renouvellement, ponderation, interaction, total):
        return SimpleNamespace(
            profil="salarié", generation=g, depart=g + 64, annee=an,
            poids_initial=0.25 if g == 1965 else 0.75, poids=poids,
            masse_initiale=8 if g == 1965 else 0, masse=masse,
            renouvellement=renouvellement, ponderation=ponderation,
            interaction=interaction, total=total)

    return [
        ligne(1965, 2035, 0.25, 8, 0, 0, 0, 2),
        ligne(1974, 2035, 0.75, 0, 0, 0, 0, 0),
        ligne(1965, 2038, 0.5, 12, 1, 2, 1, 6),
        ligne(1974, 2038, 0.5, 6, 4.5, 0, -1.5, 3),
        ligne(1965, 2045, 0.5, 0, -2, 2, -2, 0),
        ligne(1974, 2045, 0.25, 8, 6, 0, -4, 2),
    ]


def test_trois_dates_distinctes_et_une_origine_commune(audit, lignes):
    with pytest.raises(AssertionError, match="deux fois"):
        audit.verifier_catala(lignes + [lignes[0]])
    with pytest.raises(AssertionError, match="dates attendues"):
        audit.verifier_catala(lignes[1:])
    lignes[-1].poids_initial = 0.5
    with pytest.raises(AssertionError, match="référence de 2035"):
        audit.verifier_catala(lignes)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_les_cohortes_du_diagnostic_restituent_la_courbure_du_total(audit):
    from diagnostic_ponderation import bilan, calculer_lignes
    from retraite_notionnelle.castypes import GRILLE_DU_COUT

    observations = calculer_lignes()
    assert {l.profil for l in observations} == {p.code for p in GRILLE_DU_COUT}
    audit.verifier_catala(observations)
    effets = bilan(observations)
    assert sum(effets[nom] for nom in audit.EFFETS) == pytest.approx(effets["total"], abs=1e-12)
    # Une cohorte entrante a une masse initiale nulle. Un changement de
    # poids sur cette cohorte passe intégralement dans l'interaction.
    entrants = [l for l in observations if l.depart > 2035]
    assert entrants and all(l.ponderation == 0 for l in entrants)
    assert any(l.interaction != 0 for l in entrants)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_entrees_et_extinctions_et_repere_une_permutation(audit, lignes):
    audit.verifier_catala(reversed(lignes))
    # Même total et même interaction, attribution différente.
    lignes[2].renouvellement, lignes[2].ponderation = 2, 1
    with pytest.raises(AssertionError, match="2038, renouvellement"):
        audit.verifier_catala(lignes)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_un_effectif_positif_ne_permet_pas_de_servir_avant_le_depart(audit, lignes):
    for ligne in lignes:
        if ligne.generation == 1974:
            ligne.depart = 2039
    with pytest.raises(AssertionError, match="avant le départ"):
        audit.verifier_catala(lignes)


def test_z3_verifie_la_ventilation_et_la_courbure(audit):
    pytest.importorskip("z3")
    audit.prouver_ponderation()
