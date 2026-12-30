"""Contrôles de l'agrégation sans recalculer les carrières."""
import csv
from fractions import Fraction
from io import StringIO
from pathlib import Path
import shutil

import pytest


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_agregation_constante

        yield verifier_agregation_constante


catala = pytest.mark.skipif(not shutil.which("catala"), reason="Catala absent")


def exemple():
    return dict(pib=200, depense_nationale=25, depense_avant=24, depense_apres=25,
                solde_national="1/100", solde_avant="-1/200", solde_apres="1/100",
                cor_pct_pib=13, modele_national_pct_pib="51/4",
                modele_avant_pct_pib="27/2", modele_apres_pct_pib="51/4")


def tableau(lignes):
    f = StringIO()
    table = csv.DictWriter(f, fieldnames=["annee", "scenario", *exemple()])
    table.writeheader()
    table.writerows(lignes)
    f.seek(0)
    return f


def test_chaque_systeme_et_chaque_annee_une_seule_fois(audit):
    lignes = [dict(annee=a, scenario=s, **exemple()) for a in range(2025, 2071) for s, _ in audit.SCENARIOS]
    assert len(audit.lire(tableau(lignes))) == 276
    with pytest.raises(ValueError, match="double"):
        audit.lire(tableau(lignes + [lignes[0]]))
    with pytest.raises(ValueError, match="manquants"):
        audit.lire(tableau(lignes[:-1]))


@pytest.mark.parametrize("champ,valeur", [("pib", 0), ("depense_apres", -1), ("solde_avant", "nan")])
def test_un_montant_hors_domaine_est_refuse(audit, champ, valeur):
    ligne = dict(annee=2038, scenario="actuel", **exemple())
    ligne[champ] = valeur
    with pytest.raises(ValueError):
        audit.lire(tableau([ligne]))


@catala
def test_catala_distingue_montants_soldes_et_champ_cor(audit):
    # La part affichée vaut 12,5 %. Le calcul propre vaut 12,75 % face à 13 %.
    caisses = [dict(part="1/3", retraites=300, cotisants=600),
               dict(part="1/2", retraites=80, cotisants=0)]
    r = audit.interpreter([dict(caisses=caisses)], [exemple()])
    assert {k: Fraction(v) for k, v in r["effectifs"][0].items()} == dict(retraites=140, cotisants=200)
    assert {k: Fraction(v) for k, v in r["comparaisons"][0].items()} == dict(
        depense_pct=12.5, depense_avant_pt=-0.5, depense_apres_pt=0,
        solde_pct=1, solde_avant_pt=-1.5, solde_apres_pt=0,
        cor_national_pt=-0.25, cor_avant_pt=0.5, cor_apres_pt=-0.25)


@catala
def test_catala_verifie_les_parts_par_profil_et_les_deux_effectifs(audit, monkeypatch):
    grille = audit.grille
    simulateur = grille.SimulateurDeDonnees(grille.Parametres())
    monkeypatch.setattr(audit, "ANNEES", (2025, 2070))
    assert audit.verifier_effectifs(simulateur) == 2 * len(audit.GRILLE_DU_COUT)
    effet = grille.EffectifsRepartis.effectif
    monkeypatch.setattr(grille.EffectifsRepartis, "effectif",
                        lambda self, c, an: effet(self, c, an) + int(an == 2070 and c == "@cadre"))
    with pytest.raises(AssertionError, match="2070, cadre"):
        audit.verifier_effectifs(simulateur)


def test_z3_verifie_les_invariants(audit):
    pytest.importorskip("z3")
    audit.prouver()


@catala
def test_catala_rejoue_les_six_systemes_et_detecte_un_seul_solde_modifie(audit):
    with audit.CSV.open(encoding="utf-8", newline="") as flux:
        lignes = audit.lire(flux)
    cor = audit.ComptesRetraite(audit.grille.Parametres().racine_donnees)
    assert audit.verifier_comptes(lignes, cor) == 276
    cle = (2042, "notionnel_prospectif_employeur")
    ligne = lignes[cle]
    ligne["solde_apres"] += Fraction(1, 10**14)
    with pytest.raises(AssertionError, match="solde_apres_pt"):
        audit.verifier_comptes({cle: ligne}, cor)
