"""Première ouverture des droits, décompte des personnes et âge en mois."""
from pathlib import Path
import shutil
from types import SimpleNamespace

import pytest


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_departs

        yield verifier_departs


@pytest.fixture
def departs():
    # Deux caisses en février 2037, une autre deux ans plus tard. Le profil
    # ne représente que 300 départs, comme celui de décembre 2040.
    return [
        SimpleNamespace(profil="public", generation=1975, annee=2037, mois=2,
                        age_mois=745, age_atteint=62, population=1000, poids=0.25,
                        survie=1.2, effectif=300, dates=((2039, 2), (2037, 2), (2037, 2))),
        SimpleNamespace(profil="privé", generation=1974, annee=2038, mois=1,
                        age_mois=768, age_atteint=64, population=800, poids=0.5,
                        survie=1, effectif=400, dates=((2038, 1),)),
        SimpleNamespace(profil="privé", generation=1975, annee=2040, mois=12,
                        age_mois=791, age_atteint=65, population=800, poids=0.5,
                        survie=0.75, effectif=300, dates=((2040, 12),)),
    ]


def test_les_dates_et_les_effectifs_doivent_permettre_une_moyenne(audit, departs):
    with pytest.raises(AssertionError, match="deux fois"):
        audit.verifier_catala(departs + departs[:1])
    departs[1].poids = 0
    with pytest.raises(ValueError, match="1974 sans effectif"):
        audit.verifier_catala(departs)
    departs[0].dates = ((2037, 0),)
    with pytest.raises(ValueError, match="dates"):
        audit.verifier_catala(departs)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_compte_une_personne_et_conserve_les_mois_dans_la_moyenne(audit, departs):
    moyennes = {1974: (400, 64), 1975: (600, 64)}
    audit.verifier_catala(departs, moyennes)
    # La moyenne des âges atteints, 63,5, perd les mois des deux départs.
    with pytest.raises(AssertionError, match="âge moyen"):
        audit.verifier_catala(departs, {**moyennes, 1975: (600, 63.5)})
    with pytest.raises(AssertionError, match="total des effectifs"):
        audit.verifier_catala(departs, {**moyennes, 1975: (1200, 64)})
    departs[0].annee = 2039
    with pytest.raises(AssertionError, match="première ouverture"):
        audit.verifier_catala(departs, moyennes)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
@pytest.mark.parametrize("champ,erreur,motif", [
    ("effectif", 600, "effectif"),
    ("age_mois", 744, "âge au départ"),
    ("age_atteint", 63, "âge au départ"),
])
def test_catala_detecte_une_erreur_individuelle_meme_si_la_moyenne_est_correcte(
        audit, departs, champ, erreur, motif):
    setattr(departs[0], champ, erreur)
    with pytest.raises(AssertionError, match=motif):
        audit.verifier_catala(departs, {1974: (400, 64), 1975: (600, 64)})


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_distingue_les_ponderations_aux_deux_ages_de_reference(audit, departs):
    import references_departs as references

    # Même âge relatif à la génération 1953. La dernière personne a 65 ans
    # révolus, dans la classe 63–65 de cette génération.
    groupe = [departs[0], departs[2]]
    for l, poids in zip(groupe, (1, 3)):
        l.generation = 1953
        l.annee -= 22
        l.dates = tuple((an - 22, mois) for an, mois in l.dates)
        l.poids_65 = poids
        l.poids_67 = 4 - poids
    audit.verifier_catala(groupe)
    with pytest.MonkeyPatch.context() as controle:
        controle.setattr(references, "ages_cor", lambda _: {1953: (64, 61.472)})
        with pytest.raises(AssertionError, match="poids de 65 ans"):
            audit.verifier_catala(groupe)
    classes = references.classes_drees(groupe)
    classes[1953, "63_65"] = (75, 13)
    with pytest.MonkeyPatch.context() as controle:
        controle.setattr(references, "classes_drees", lambda _: classes)
        with pytest.raises(AssertionError, match="classe 63_65"):
            audit.verifier_catala(groupe)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_distingue_un_depart_et_les_mensualites_de_la_premiere_annee(audit):
    from retraite_notionnelle import cout

    audit.verifier_etalement()
    # Confondre le stock à la clôture et la pension servie ferait compter
    # douze mensualités à tous les nouveaux retraités de l'année.
    with pytest.MonkeyPatch.context() as controle:
        controle.setattr(cout, "_servie", cout._partie)
        with pytest.raises(AssertionError, match="Mois 1, exercice 2038"):
            audit.verifier_etalement()


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_reproduit_les_moyennes_du_diagnostic(audit):
    from diagnostic_departs import calculer_lignes
    from references_departs import ages_cor, classes_drees
    from retraite_notionnelle.castypes import GRILLE_DU_COUT

    lignes = list(calculer_lignes())
    audit.verifier_catala(lignes)
    assert {(l.generation, l.profil) for l in lignes} == {
        (g, p.code) for g in range(1930, 2001) for p in GRILLE_DU_COUT}
    assert len(ages_cor(lignes)) == 65
    assert len(classes_drees(lignes)) == 13 * 9
    assert any(len(set(l.dates)) > 1 for l in lignes)
    departs = [l for l in lignes if l.annee == 2038]
    assert len({l.generation for l in departs}) > 1
    assert all(l.generation + l.age_atteint == 2038 for l in departs)


def test_z3_verifie_un_seul_depart_et_les_moyennes(audit):
    pytest.importorskip("z3")
    audit.prouver_departs()
