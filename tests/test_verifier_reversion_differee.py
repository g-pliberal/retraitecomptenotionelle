"""Rejeu des droits partagés, des délais et des deux raccords au PIB."""
import csv
import shutil
from fractions import Fraction
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_reversion_differee
        yield verifier_reversion_differee


catala = pytest.mark.skipif(not shutil.which("catala"), reason="Catala absent")
FLUX = dict(immediates_conjoints=50, immediates_ex=20, differees_conjoints=15, differees_ex=5,
            attente_debut=60, deces_attente=4, mises_en_attente=12,
            pension_conjoints_eur=10000, pension_ex_eur=4000)
BILAN = dict(attente_fin=48, entrees=90, masse_conjoints_meur=Fraction(65, 100),
             masse_ex_meur=Fraction(1, 10), masse_entrees_meur=Fraction(3, 4),
             pension_entree_eur=Fraction(750000, 90))


@catala
def test_les_cinq_partages(audit):
    assert audit.verifier_partages() == 5


@catala
def test_aucun_double_compte_entre_flux_et_entre_conjoints(audit):
    b, = audit.interpreter(flux=[FLUX])["bilans"]
    assert {k: Fraction(v) for k, v in b.items()} == BILAN


@catala
def test_les_droits_encore_en_attente_ne_sont_pas_payes(audit):
    flux = dict(FLUX, immediates_conjoints=0, immediates_ex=0, differees_conjoints=0, differees_ex=0)
    b, = audit.interpreter(flux=[flux])["bilans"]
    assert Fraction(b.pop("attente_fin")) == 68
    assert all(Fraction(v) == 0 for v in b.values())


@catala
def test_les_deux_ancrages_sont_distincts_et_le_cor_reste_externe(audit):
    # La part directe vaut 4 % du PIB avant conversion par la part de
    # réversion. La première version a une réversion de 20 %, l'autre
    # un montant de référence de 110 et une réversion de 12 %.
    compte = dict(service=10, service_2024=20, prix=1, pib_meur=1000, part_2024="1/5",
                  ancrage_precedent_meur=100, part_precedente="1/5", ancrage_meur=110,
                  part_reversion="3/25")
    donnees = [dict(compte, cor_pct_pib=valeur) for valeur in (4, 7)]
    a, b = audit.interpreter(comptes=donnees)["comparaisons"]
    assert Fraction(a["ancien_pct_pib"]) == Fraction(a["modele_pct_pib"]) == 5
    assert Fraction(a["effet_pt"]) == Fraction(b["effet_pt"]) == 0
    assert Fraction(a["ecart_apres_pt"]) == 1
    assert Fraction(b["ecart_apres_pt"]) == -2


def test_la_file_initiale_porte_des_droits_anterieurs(audit):
    ligne = dict(**FLUX, **BILAN)
    audit._verifier_attente(2025, ligne, None)
    audit._verifier_attente(2026, ligne, 60)
    with pytest.raises(AssertionError, match="attente_debut"):
        audit._verifier_attente(2026, ligne, 61)


def test_les_nouvelles_attentes_ne_peuvent_pas_sortir_la_meme_annee(audit):
    ligne = dict(**FLUX, **BILAN)
    # La clôture est positive mais les 24 sorties dépassent les 20
    # personnes en attente au début de l'année.
    ligne.update(attente_debut=20, attente_fin=8)
    with pytest.raises(ValueError, match="file initiale"):
        audit._verifier_attente(2026, ligne, 20)


@pytest.mark.parametrize("champ", ["deces_attente", "mises_en_attente", "pension_ex_eur", "immediates_ex"])
def test_un_flux_negatif_est_refuse(audit, champ):
    ligne = dict(**FLUX, **BILAN)
    ligne[champ] = -1
    with pytest.raises(ValueError, match="négatif"):
        audit._verifier_attente(2025, ligne, None)


def test_proprietes_z3(audit):
    pytest.importorskip("z3")
    audit.prouver()


@catala
def test_rejeu_complet(audit):
    assert audit.verifier_comptes() == 46
    assert audit.verifier_retrospective() == 4


@catala
def test_mauvais_partage_a_masse_totale_constante(audit, tmp_path):
    with audit.COMPTES.open(encoding="utf-8") as source:
        lignes = list(csv.DictReader(source))
    ligne = lignes[-1]
    ligne["masse_conjoints_meur"] = str(float(ligne["masse_conjoints_meur"]) - 1)
    ligne["masse_ex_meur"] = str(float(ligne["masse_ex_meur"]) + 1)
    chemin = tmp_path / "comptes.csv"
    with chemin.open("w", encoding="utf-8", newline="") as sortie:
        table = csv.DictWriter(sortie, list(ligne))
        table.writeheader()
        table.writerows(lignes)
    with pytest.raises(AssertionError, match="masse_conjoints_meur"):
        audit.verifier_comptes(chemin)
