"""Vérifier l'isolement des cibles COR sans reconstruire la grille nationale."""
import csv
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

import pytest


RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import audit_ancrage_trajectoire

        yield audit_ancrage_trajectoire


def test_le_gel_ne_touche_que_les_six_cibles_futures(audit):
    cible = audit.PartsFixes(SimpleNamespace(valeur=lambda *cle: cle))
    depense = "depense_part_pib"
    for groupe in audit.cout.GROUPES_DU_MODELE:
        for an in (2024, 2025, 2026, 2070):
            assert cible.valeur(depense, groupe, an) == (depense, groupe, min(an, 2025))
            assert cible.valeur("pension_relative", groupe, an)[2] == an
    assert cible.valeur(depense, "ensemble", 2070)[2] == 2070


def test_le_raccord_ignore_les_masses_et_les_rapports_futurs_du_temoin(audit):
    cout = audit.cout
    inconnu = float("nan")
    annees = [cout.AvenirAnnuel(
        annee=an, projete=an > 2024, base=100 if an == 2024 else inconnu,
        coefficient_constants=1, pib=1000, rapports={}, dependance=0,
        base_modele=inconnu, facteur_reversion=1.1 if an == 2026 else 1,
    ) for an in (2024, 2025, 2026)]
    avenir = cout.Avenir(annees=annees, premiere_annee_projetee=2025,
                         rapport_service={an: inconnu for an in range(2024, 2027)})
    cor = SimpleNamespace(derniere_annee_observee=2025, premiere_annee=2024,
                          transferts={}, depense={2024: 0.14}.__getitem__)
    service = {an: cout.ServiceAnnuel(15 * (an - 2023), 1, 1) for an in range(2024, 2027)}
    assert audit.raccorder(avenir, service, cor) == pytest.approx({2025: .28, 2026: .42 * 1.1})


def test_le_controle_detecte_les_derives_de_parts_et_de_tetes(audit, monkeypatch):
    cout = audit.cout
    monkeypatch.setattr(cout, "GROUPES_DU_MODELE", {"a": ["rci"], "b": ["x"]})
    monkeypatch.setattr(cout, "_survies_alignees", lambda *args: {})
    monkeypatch.setattr(cout, "_servies_par_regime", lambda *args, **kw: [
        (None, "rci", 20, 200), (None, "x", 15, 100)])

    def controler(rci=20, a=2, poids=1):
        effectifs = SimpleNamespace(beneficiaires_rci=lambda an: rci)
        cibles = SimpleNamespace(valeur=lambda gr, g, an: a if g == "a" else 1)
        audit._verifier_cibles(None, None, None, effectifs, cibles, 2050, {"p": poids})

    controler()
    with pytest.raises(AssertionError, match="RCI"):
        controler(rci=21)
    with pytest.raises(AssertionError, match="parts de dépenses"):
        controler(a=3)
    with pytest.raises(AssertionError, match="Poids invalides"):
        controler(poids=0.9)


def test_le_temoin_archive_reproduit_le_bilan_des_comportements_sur_46_ans(audit):
    dossier = RACINE / "docs" / "mesures" / "197"

    def relire(fichier):
        with (dossier / fichier).open(encoding="utf-8") as source:
            return [{k: float(v) for k, v in ligne.items()} for ligne in csv.DictReader(source)]

    bilan = relire("2026-12-29-les-comportements-cor.csv")
    resultats = relire("2026-12-30-trajectoire-ancrage.csv")
    for an, modele, ligne in zip(range(2025, 2071), bilan, resultats, strict=True):
        assert an == modele["annee"] == ligne["annee"]
        assert ligne["cor_pct_pib"] == modele["cor_pct_pib"]
        assert ligne["modele_pct_pib"] == modele["modele_apres_pct_pib"]
        assert ligne["ecart_modele_pt"] == modele["ecart_apres_pt"]
        assert ligne["ecart_gel_pt"] == pytest.approx(
            ligne["gel_pct_pib"] - ligne["cor_pct_pib"], abs=1.1e-9)
        assert ligne["gel_moins_modele_pt"] == pytest.approx(
            ligne["gel_pct_pib"] - ligne["modele_pct_pib"], abs=1.1e-9)
        stock, montant = audit.decomposer(audit.Annee(**ligne))
        assert stock + montant == pytest.approx(ligne["gel_moins_modele_pt"], abs=1.1e-9)
        if an == 2038:
            assert (stock, montant) == pytest.approx((.047672, .370573), abs=5e-7)
    assert resultats[0]["gel_moins_modele_pt"] == resultats[0]["poids_reaffecte_pct"] == 0
    assert resultats[0]["beneficiaires_gel"] == resultats[0]["beneficiaires_modele"]
    assert mean(abs(l["ecart_gel_pt"]) for l in resultats) == pytest.approx(.64781588)
