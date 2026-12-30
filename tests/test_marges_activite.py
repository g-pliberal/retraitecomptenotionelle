"""Origine, unités, périmètre et conservation des marges d'activité."""

from pathlib import Path
from shutil import copyfile
from types import SimpleNamespace

import pytest

from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.donnees.cotisants import EffectifsCotisants
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data"
CAISSES = "regimes/cotisants.csv"
EMPLOI = "macro/emploi_projete.csv"
OBSERVATIONS = "macro/rapport_emploi_retraites.csv"


@pytest.fixture(scope="module")
def activite():
    with pytest.MonkeyPatch.context() as paths:
        paths.syspath_prepend(str(RACINE / "scripts"))
        import marges_activite

        yield marges_activite


@pytest.fixture
def donnees_minimales(tmp_path):
    """Le lecteur doit fonctionner même en l'absence de tout compte de retraite."""
    for nom in (CAISSES, EMPLOI, OBSERVATIONS):
        chemin = tmp_path / "reference" / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        source = DONNEES / "reference" / nom
        if nom == OBSERVATIONS:
            lignes = source.read_text(encoding="utf-8").splitlines(keepends=True)
            chemin.write_text("".join(ligne for ligne in lignes if ligne.startswith(
                ("annee,", "2024,emploi_interieur_milliers,"))), encoding="utf-8")
        else:
            copyfile(source, chemin)
    return tmp_path


def test_un_seul_secteur_par_cas(activite):
    assert len(GRILLE_DU_COUT) == 19
    assert {activite.secteur(cas) for cas in GRILLE_DU_COUT} == set(activite.SECTEURS)
    assert len(set(activite.SECTEURS)) == len(activite.SECTEURS) == 10
    for caisses in ((), ("inconnue",), ("cnav", "ircantec")):
        with pytest.raises(ValueError, match="absent ou ambigu"):
            activite.secteur(SimpleNamespace(caisses=caisses))


def test_toutes_les_annees_sans_depenses_ni_effectifs_de_retraites(activite, donnees_minimales):
    marges = activite.lire_marges(donnees_minimales)
    assert marges == activite.lire_marges(DONNEES)
    assert list(marges) == list(range(2024, 2071))
    for an, marge in marges.items():
        assert marge.annee == an
        assert tuple(marge.cotisants) == tuple(marge.affiliations) == activite.SECTEURS
        assert min(marge.cotisants.values()) >= 0
        assert somme_ordonnee(marge.cotisants.values()) == pytest.approx(
            marge.emploi, rel=0, abs=1e-7)
        assert marge.emploi + marge.chomeurs == pytest.approx(marge.actifs, rel=0, abs=1e-7)
        assert marge.chomeurs / marge.actifs == pytest.approx(marge.taux_chomage)
        total = somme_ordonnee(marge.affiliations.values())
        for cle in activite.SECTEURS:
            assert marge.cotisants[cle] / marge.emploi == pytest.approx(
                marge.affiliations[cle] / total)


def test_seuls_les_effectifs_de_cotisants_pertinents_entrent_dans_les_poids(activite):
    cotisants = EffectifsCotisants(DONNEES)
    for an, marge in activite.lire_marges(DONNEES).items():
        def effectif(caisse):
            return cotisants.effectif(caisse, an)

        brut = marge.affiliations
        assert brut["cnav"] + brut["ircantec"] == effectif("cnav") + effectif("msa_salaries")
        assert brut["cnavpl"] == effectif("cnavpl") + effectif("cnbf")
        assert brut["fonction_publique_etat_civile"] + brut[
            "fonction_publique_etat_militaire"
        ] == pytest.approx(effectif("fonction_publique_etat") + effectif("fspoeie"))
        for caisse in ("ircantec", "cnracl", "sncf", "cnieg", "rci_complementaire",
                       "msa_exploitants", "fonction_publique_etat_militaire"):
            assert brut[caisse] == pytest.approx(effectif(caisse))


def test_unites_et_extinction_des_regimes(activite):
    marges = activite.lire_marges(DONNEES)
    assert marges[2024].emploi == 30_623_300
    assert marges[2024].taux_chomage == 0.074
    assert marges[2025].emploi == 30_600_000
    assert marges[2025].taux_chomage == 0.077
    assert marges[2026].emploi == pytest.approx(30_600_000 * 1.00037)
    assert marges[2026].chomeurs == pytest.approx(30_611_322 * 0.0807 / (1 - 0.0807))
    assert marges[2038].taux_chomage == 0.0709
    assert all(marges[an].taux_chomage == 0.07 for an in range(2040, 2071))
    assert marges[2070].emploi == pytest.approx(28_750_724.51, rel=0, abs=0.01)
    assert marges[2070].cotisants["sncf"] == 0
    assert marges[2070].affiliations["cnieg"] == 51


@pytest.mark.parametrize(("nom", "prefixe", "modification", "erreur"), [
    (CAISSES, "2038,ircantec,", "supprimer", "manquantes en 2038"),
    (CAISSES, "2024,cnav,", "doubler", "Doublon"),
    (CAISSES, "2024,cnav,", "2024,cnav,1,haute", "Ircantec supérieure"),
    (CAISSES, "2070,sncf,", "2070,sncf,nan,haute", "invalides"),
    (CAISSES, "2025,cnieg,", "2025,cnieg,-1,haute", "invalides"),
    (EMPLOI, "2040,", "supprimer", "manquante en 2040"),
    (EMPLOI, "2026,", "doubler", "Doublon"),
    (EMPLOI, "2026,", "2026,0,8.07,0.68,0,estimee", "invalide"),
    (EMPLOI, "2026,", "2026,0,0.000807,0.68,0,estimee", "invalide"),
    (EMPLOI, "2026,", "2026,0,0.07,0.68,-1,estimee", "invalide"),
    (OBSERVATIONS, "2024,emploi_interieur_milliers,", "doubler", "dupliqué"),
])
def test_refuse_les_donnees_ambigues_ou_hors_domaine(
        activite, donnees_minimales, nom, prefixe, modification, erreur):
    chemin = donnees_minimales / "reference" / nom
    texte = chemin.read_text(encoding="utf-8")
    ligne, = (l for l in texte.splitlines() if l.startswith(prefixe))
    remplacement = {"supprimer": "", "doubler": ligne + "\n" + ligne}.get(modification, modification)
    chemin.write_text(texte.replace(ligne, remplacement), encoding="utf-8")
    with pytest.raises(ValueError, match=erreur):
        activite.lire_marges(donnees_minimales)
