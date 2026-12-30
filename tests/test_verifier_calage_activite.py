"""Rejeu indépendant des transitions et du contrôle au COR."""
from fractions import Fraction
from pathlib import Path
import shutil

import pytest


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_calage_activite
        yield verifier_calage_activite


catala = pytest.mark.skipif(not shutil.which("catala"), reason="Catala absent")


@catala
def test_le_chomage_a_pour_denominateur_les_actifs(audit):
    marge = dict(emploi=90, taux_chomage="1/10", affiliations=[60, 60, 0])
    resultat, = audit.interpreter([], [], [marge])["populations"]
    assert Fraction(resultat["actifs"]) == 100
    assert Fraction(resultat["chomeurs"]) == 10
    assert list(map(Fraction, resultat["cotisants"])) == [45, 45, 0]


@catala
def test_catala_retrouve_le_cas_du_solveur_r(audit):
    # resoudreCalageMultiplicatif, TRAJECTOiRE 3.3.2, R/fonctionsImputations.R.
    # Les deux premières colonnes sont contraintes. La troisième est le complément.
    lignes = [
        dict(effectif=effectif, destinations=[
            dict(probabilite=p, multiplicateur=m)
            for p, m in zip(base, (2, 3, 1), strict=True)])
        for effectif, base in ((80, ("1/2", "1/4", "1/4")), (20, ("1/2", "1/2", "0")))]
    resultat = audit.interpreter(lignes, [])["lignes"]
    flux = [[Fraction(d["effectif"]) for d in l["transitions"]] for l in resultat]
    assert flux == [[40, 30, 10], [8, 12, 0]]
    assert list(map(sum, zip(*flux, strict=True))) == [48, 42, 10]
    # Sorties obtenues en R 4.5.0 dans la révision ce13fe74.
    r = [0.4999999999883988, 0.3749999999906518, 0.1250000000209494,
         0.4000000000004142, 0.5999999999995856, 0.0]
    q = [float(Fraction(d["probabilite"])) for l in resultat for d in l["transitions"]]
    assert q == pytest.approx(r, rel=0, abs=1e-10)
    assert q[-1] == 0


@catala
def test_une_autre_depense_cor_change_seulement_les_ecarts(audit):
    comptes = [dict(service=8, service_2024=5, prix="5/4", ancrage_meur=14, reversion_fixe_pct_pib=13,
                    sans_cible_rci_pct_pib=11, sans_groupes_pct_pib="27/2",
                    profils_fixes_pct_pib=12, chomage_fixe_pct_pib="29/2",
                    pib_meur=200, ancien_pct_pib="27/2", cor_pct_pib=c) for c in (15, 17)]
    a, b = [{k: Fraction(v) for k, v in d.items()}
            for d in audit.interpreter([], comptes)["comparaisons"]]
    assert a["modele_pct_pib"] == b["modele_pct_pib"] == 14
    assert a["effet_pt"] == b["effet_pt"] == Fraction(1, 2)
    assert a["effet_cotisants_pt"] == Fraction(5, 2)
    assert a["effet_chomage_pt"] == Fraction(-1, 2)
    assert a["effet_activite_pt"] == 2
    assert a["effet_retrait_cible_rci_pt"] == -2
    assert a["effet_retrait_groupes_pt"] == Fraction(5, 2)
    assert a["effet_gel_effectifs_pt"] == Fraction(-3, 2)
    assert a["effet_poids_retraites_pt"] == -1
    assert a["effet_reversion_pt"] + a["effet_poids_retraites_pt"] + a["effet_activite_pt"] == a["effet_pt"]
    assert a["ecart_apres_pt"] == -1 and b["ecart_apres_pt"] == -3
    assert a["ecart_avant_pt"] - b["ecart_avant_pt"] == 2


def test_z3_verifie_les_identites(audit):
    pytest.importorskip("z3")
    audit.prouver()


@catala
def test_les_comptes_annuels_et_la_decomposition_des_ecarts(audit):
    chemin = audit.NOTE / "2026-12-30-calage-activite.csv"
    assert audit.verifier_comptes(chemin, audit.Parametres()) == 46


@catala
def test_detecter_une_marge_ou_un_zero_structurel_modifie(audit):
    base = [[0.50, 0.25, 0.25], [0.50, 0.50, 0.0]]
    finale = [[0.5, 0.375, 0.125], [0.4, 0.6, 0.0]]
    donnees = ([80, 20], base, [2, 3, 1])
    assert audit.verifier_transitions(*donnees, finale, [48, 42, 10]) == 2
    with pytest.raises(AssertionError, match="Marge"):
        audit.verifier_transitions(*donnees, finale, [49, 41, 10])
    finale[1][2] = 1e-16
    with pytest.raises(AssertionError, match="Probabilité"):
        audit.verifier_transitions(*donnees, finale, [48, 42, 10])


def test_une_ligne_sans_soutien_est_refusee_avant_division(audit):
    with pytest.raises(ValueError, match="sans destination"):
        audit.verifier_transitions([80], [[1, 0]], [0, 1], [[0, 1]], [0, 80])


def test_chaque_annee_doit_etre_presente_une_fois(audit, tmp_path):
    chemin = tmp_path / "comptes.csv"

    def lire(contenu):
        chemin.write_text("annee,prix\n" + contenu, encoding="utf-8")
        return audit._lire_csv(chemin, ("annee",), ("prix",), {("2025",), ("2026",)})

    assert lire("2026,1.05\n2025,1.01\n")[("2025",)]["prix"] == Fraction(101, 100)
    with pytest.raises(ValueError, match="double"):
        lire("2025,1.01\n2025,1.02\n")
    with pytest.raises(ValueError, match="incomplète"):
        lire("2026,1.05\n")


def test_le_multiplicateur_doit_etre_commun_a_tous_les_ages(audit, tmp_path, monkeypatch):
    monkeypatch.setattr(audit, "ANNEES", (2024,))
    monkeypatch.setattr(audit, "AGES", (22, 23))
    monkeypatch.setattr(audit, "DESTINATIONS", ("cnav", "chomage"))
    chemin = tmp_path / "transitions.csv"
    chemin.write_text("annee,origine,destination," + ",".join(audit.TRANSITIONS) + "\n"
                      "2024,22,cnav,50,0.5,2,0.5,50\n"
                      "2024,22,chomage,50,0.5,2,0.5,50\n"
                      "2024,23,cnav,50,0.5,1,0.5,50\n"
                      "2024,23,chomage,50,0.5,1,0.5,50\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Multiplicateur"):
        audit.verifier_fichier_transitions(chemin, {})
