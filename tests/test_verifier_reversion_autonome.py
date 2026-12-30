"""Contrôles du service de réversion, du raccord de 2025 et des écarts au COR."""
import csv
import shutil
from fractions import Fraction
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_reversion_autonome
        yield verifier_reversion_autonome


catala = pytest.mark.skipif(not shutil.which("catala"), reason="Catala absent")
BASE = dict(masse_2023_meur=80, prix_2023_2024="3/2", masse_2024_meur=80, part_2024="1/4",
            service_2024=200, depense_2024_meur=100, minimum_2024_meur=10, variation_fsv_meur=1)
EXERCICE = dict(annee=2025, survivants=1000, entrees=500, masse_debut_meur=80,
                masse_survivante_meur=75, pension_entree_eur=10000,
                service=200, prix=1, pib_meur=1000, cor_pct_pib=10)


@catala
def test_du_stock_aux_pensions_en_points_de_pib(audit):
    resultat = audit.interpreter(BASE, [EXERCICE])
    s, = resultat["services"]
    c, = resultat["comparaisons"]
    assert Fraction(s["stock_fin"]) == 1500
    assert Fraction(s["masse_entrees_meur"]) == 5
    assert Fraction(s["masse_fin_meur"]) == 80
    assert Fraction(s["reversion_meur"]) == 80
    assert Fraction(resultat["reversion_2024_meur"]) == 100
    assert Fraction(s["part_reversion"]) == Fraction(4, 19)
    # La masse 2024 hors minimum vaut 90. Les droits évoluent de 1 à 19/20.
    # Dans les deux cas, le minimum est remplacé par 11 en 2025.
    assert Fraction(s["indice_autonome"]) == Fraction(19, 20)
    assert Fraction(c["ancien_pct_pib"]) == Fraction(101, 10)
    assert Fraction(c["modele_pct_pib"]) == Fraction(193, 20)
    assert Fraction(c["effet_pt"]) == Fraction(-9, 20)


@catala
def test_une_extinction_en_cours_d_annee_compte_pour_moitie(audit):
    ligne = dict(EXERCICE, survivants=0, masse_survivante_meur=0, entrees=0)
    s, = audit.interpreter(BASE, [ligne])["services"]
    assert Fraction(s["stock_fin"]) == Fraction(s["masse_fin_meur"]) == 0
    assert Fraction(s["reversion_meur"]) == 40


@catala
def test_indices_direct_et_derive_identiques(audit):
    # Le service des deux années vaut 100, d'où les mêmes dépenses.
    ligne = dict(EXERCICE, entrees=4500)
    resultat = audit.interpreter(BASE, [ligne])
    s, = resultat["services"]
    c, = resultat["comparaisons"]
    assert Fraction(s["reversion_meur"]) == 100
    assert Fraction(s["part_reversion"]) == Fraction(BASE["part_2024"])
    assert Fraction(c["effet_pt"]) == 0


@catala
def test_le_cor_ne_deplace_que_les_ecarts(audit):
    def calcul(cor):
        projection = [EXERCICE, dict(EXERCICE, annee=2026, cor_pct_pib=cor)]
        r = audit.interpreter(BASE, projection)
        return {k: Fraction(v) for k, v in r["comparaisons"][1].items()}

    a, b = calcul(10), calcul(15)
    for k in ("ecart_avant_pt", "ecart_apres_pt"):
        assert a.pop(k) - b.pop(k) == 5
    assert a == b


def test_preuves_z3(audit):
    pytest.importorskip("z3")
    audit.prouver()


@pytest.mark.parametrize("champ,valeur,erreur,motif", [
    ("stock_debut", 1501, AssertionError, "stock_debut"),
    ("masse_debut_meur", 81, AssertionError, "masse_debut_meur"),
    ("survivants", 1501, ValueError, "Survivants"),
    ("masse_survivante_meur", 81, ValueError, "Masse survivante"),
    ("entrees", -10, ValueError, "Attributions"),
    ("pension_entree_eur", -100, ValueError, "Attributions"),
])
def test_la_cloture_devient_le_stock_suivant(audit, champ, valeur, erreur, motif):
    ligne = dict(EXERCICE, stock_debut=1500)
    ligne[champ] = valeur
    with pytest.raises(erreur, match=motif):
        audit._verifier_stock(2026, ligne, 1500, 80)


@catala
def test_les_46_comptes_annuels(audit):
    assert audit.verifier_comptes() == 46


@catala
def test_un_ecart_de_service_est_detecte(audit, tmp_path):
    with audit.COMPTES.open(encoding="utf-8") as source:
        lignes = list(csv.DictReader(source))
    lignes[-1]["reversion_meur"] = str(float(lignes[-1]["reversion_meur"]) + 1)
    chemin = tmp_path / "comptes.csv"
    with chemin.open("w", encoding="utf-8", newline="") as sortie:
        table = csv.DictWriter(sortie, list(lignes[0]))
        table.writeheader()
        table.writerows(lignes)
    with pytest.raises(AssertionError, match="reversion_meur"):
        audit.verifier_comptes(chemin)
