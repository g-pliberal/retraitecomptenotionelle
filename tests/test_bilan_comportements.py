"""Calendrier, dénominateurs et âges comparés sur des profils synthétiques."""
import csv
from dataclasses import dataclass, replace
from io import StringIO
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def bilan():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import references_comportements

        yield references_comportements


@dataclass(frozen=True)
class Ligne:
    profil: str = "salarie"
    regime: str = "regime_general"
    generation: int = 1957
    date: int = 12 * 2024
    motif: str = "autre"
    part: float = 1.0
    poids_65: float = 0.6
    poids_2024: float = 0.3
    residents_2024: int = 1200
    version: str = "avant"


def test_les_ages_combinent_les_parts_des_variantes_et_les_poids_a_65_ans(bilan):
    premier = Ligne(generation=1974, date=12 * 2038 + 3, poids_65=0.75)
    second = Ligne(generation=1974, date=12 * 2040 + 3, poids_65=0.25, profil="autre")
    lignes = [premier, second, replace(second, version="apres"),
              replace(premier, version="apres", part=0.75),
              replace(premier, version="apres", part=0.25, date=premier.date + 24)]
    avant, apres, ref = bilan.ages(iter(lignes))[1974]
    assert (avant, apres, ref) == pytest.approx((64.75, 65.125, 64.41704381))
    sortie = StringIO()
    bilan.ecrire(iter(lignes), sortie)
    ligne, = csv.DictReader(StringIO(sortie.getvalue()))
    assert float(ligne["ecart_avant_mois"]) == pytest.approx(12 * (avant - ref))
    assert float(ligne["ecart_apres_mois"]) == pytest.approx(12 * (apres - ref))


def test_les_six_generations_absentes_du_cor_ne_sont_pas_interpolees(bilan):
    lignes = (Ligne(generation=g, date=12 * (g + 63), version=version)
              for g in range(1929, 2002) for version in ("avant", "apres"))
    sortie = StringIO()
    bilan.ecrire(lignes, sortie)
    ages = list(csv.DictReader(StringIO(sortie.getvalue())))
    assert [int(r["generation"]) for r in ages] == list(range(1930, 2001))
    vides = [r for r in ages if not r["cor_ans"]]
    assert [int(r["generation"]) for r in vides] == list(range(1931, 1942, 2))
    assert all(r["ecart_avant_mois"] == r["ecart_apres_mois"] == "" for r in vides)
    with pytest.raises(ValueError, match="Générations différentes"):
        bilan.ages([Ligne()])


def test_le_flux_etale_les_naissances_et_compte_les_autres_departs_au_denominateur(bilan):
    a = Ligne(date=12 * 2023 + 10, motif="carriere_longue", part=0.4)
    b = replace(a, date=12 * 2024 + 10, motif="autre", part=0.6)
    c = Ligne(profil="public", regime="cnracl", motif="decote", poids_65=0.4,
              poids_2024=0.7, residents_2024=1000)
    flux, generation = bilan.effectifs([a, b, c])
    # En novembre 2023, dix douzièmes des naissances passent en 2024.
    assert flux["avant", "regime_general", "carriere_longue"] == pytest.approx(1200 * 0.3 * 0.4 * 10 / 12)
    total = 1200 * 0.3 * (0.4 * 10 + 0.6 * 2) / 12
    assert flux["avant", "regime_general", "ensemble"] == pytest.approx(total)
    assert flux["avant", "tous_regimes", "ensemble"] == pytest.approx(total + 700)
    assert bilan.taux(flux, "avant", "regime_general", "carriere_longue") == pytest.approx(12000 / total)
    assert bilan.taux(flux, "avant", "regime_general", "decote") == 0
    assert bilan.taux(flux, "avant", "msa_salaries", "decote") is None
    assert bilan.taux(generation, "avant", "tous_regimes", "carriere_longue") == pytest.approx(24)
    assert bilan.taux(generation, "avant", "regime_general", "carriere_longue") == pytest.approx(40)


def test_une_cohorte_ne_redevient_pas_entrante_les_annees_suivantes(bilan):
    for mois in range(12):
        ligne = Ligne(date=12 * 2024 + mois)
        ancien = replace(ligne, date=ligne.date - 12)
        flux, _ = bilan.effectifs([ligne, ancien, replace(ligne, date=ligne.date + 12),
                                   replace(ligne, date=ligne.date - 24)])
        assert flux["avant", "regime_general", "ensemble"] == pytest.approx(360)


def test_les_taux_de_caisses_de_2024_restent_distincts_des_taux_par_generation(bilan):
    flux, generation, total = bilan.references_drees()
    assert total == 648346
    for motif, n in (("carriere_longue", 113096), ("decote", 86776), ("surcote", 122368)):
        assert flux["regime_general", motif] / 100 * total == pytest.approx(n)
    assert generation["regime_general", "decote"] == 13.1
    assert generation["regime_general", "surcote"] == 16.1
    assert generation["tous_regimes", "carriere_longue"] == 24.5
    assert ("regime_general", "carriere_longue") not in generation


def test_le_bilan_accepte_un_iterateur_de_profils(bilan, capsys):
    bilan.afficher(Ligne(generation=g, version=v, date=12 * (g + 67))
                   for g in (1957, 1971, 1975, 2000) for v in ("avant", "apres"))
    affiche = capsys.readouterr().out
    for attendu in ("1971–1976", "1975–2000", "648346", "113096", "1957", "24.500"):
        assert attendu in affiche


def test_flux_annuels_avec_choix_ecartes_et_bornes_age(bilan, monkeypatch):
    from types import SimpleNamespace

    import diagnostic_departs
    from retraite_notionnelle import cout
    from retraite_notionnelle.comportements import Depart

    # À la date nominale de 2026 se substituent deux départs dont une partie
    # tombe en 2024. Le seul poids à appliquer est celui de l'année du flux.
    p = cout.Pensionne("salarie", 1960, 2026, {}, None, departs=(2100, 2100, 2026, 2100, 2100))
    choix = (Depart(2023, 11, (), 160, "decote", 0.4, 0, 0.6),
             Depart(2024, 11, (), 164, "autre", 0.5, 0, 0.4))
    q = replace(p, choix=((), (), choix, (), ()))
    militaire = replace(p, code="militaire", generation=1976, departs=(2100, 2100, 2024, 2100, 2100))
    futur = replace(militaire, generation=1990, departs=(2100, 2100, 2038, 2100, 2100))
    pop = SimpleNamespace(effectif=lambda age, an: 1200)

    def grille(profil):
        def poids(an):
            return {"salarie": 0.2 if an == 2024 else 0.8, "militaire": 0.1}

        return [profil, militaire, futur], pop, None, poids, None, None

    monkeypatch.setattr(cout, "_survies_alignees", lambda g, w, an: {("salarie", 1960, 0): 0.5})
    monkeypatch.setattr(diagnostic_departs, "taux_drees",
                        lambda: {(an, age): 1 for an in range(2004, 2025) for age in range(50, 71)})
    sortie = StringIO()
    bilan.ecrire_flux(grille(p), grille(q), sortie)
    annees = {int(l["annee"]): l for l in csv.DictReader(StringIO(sortie.getvalue()))}
    assert list(annees) == [*range(2004, 2025), *range(2035, 2046)]
    l = annees[2024]
    taux = 100 * 0.2 * 0.5 * (0.6 * 10 / 12 + 0.4 * 2 / 12)
    assert float(l["departs_avant"]) == 0
    assert float(l["departs_apres"]) == pytest.approx(1200 * taux / 100)
    assert float(l["drees_sur_pyramide"]) == 21 * 1200 / 100
    assert float(l["erreur_taux_avant_pt"]) == 1
    assert float(l["erreur_taux_apres_pt"]) == pytest.approx((20 + abs(taux - 1)) / 21)
    assert float(annees[2038]["departs_apres"]) == 120
    for cle in ("drees_sur_pyramide", "erreur_taux_avant_pt", "erreur_taux_apres_pt"):
        assert annees[2038][cle] == ""


def test_le_releve_des_flux_reprend_le_calendrier_publie_avant_les_choix(bilan):
    dossier = bilan.DREES.parent
    with (dossier / "2026-12-29-les-premiers-departs-flux.csv").open(encoding="utf-8") as f:
        precedent = list(csv.DictReader(f))
    with (dossier / "2026-12-29-les-comportements-flux.csv").open(encoding="utf-8") as f:
        releve = list(csv.DictReader(f))
    assert len(releve) == 32
    for ligne in releve:
        an = int(ligne["annee"])
        cases = [c for c in precedent if int(c["annee"]) == an and (an >= 2035 or c["taux_drees_pct"])]
        assert float(ligne["departs_avant"]) == pytest.approx(
            sum(float(c["departs_apres"]) for c in cases), abs=1e-5)
        if an <= 2024:
            assert len(cases) == 21
            assert float(ligne["drees_sur_pyramide"]) == pytest.approx(
                sum(float(c["drees_sur_pyramide"]) for c in cases), abs=1e-5)
