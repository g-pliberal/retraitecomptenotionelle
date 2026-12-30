"""Conservation des contributions et contrôle de la comparaison publiée."""
import csv
from io import StringIO
from pathlib import Path
import shutil
from statistics import mean

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.equilibre import ComptesRetraite

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs/mesures/197/2026-12-29-les-salaires-et-les-points"


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_les_33_liquidations_et_leur_effet_direct():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import diagnostic_salaires as diagnostic

    carrieres, droits = diagnostic.verifier()
    assert len(carrieres) == len(droits) == 33
    assert all(c.retenues_avant == c.retenues_apres for c in carrieres.values())
    sortie = StringIO()
    diagnostic.ecrire(sortie, carrieres, droits)
    assert sortie.getvalue() == NOTE.with_suffix(".csv").read_text(encoding="utf-8")
    lignes = list(diagnostic.impact(carrieres))
    assert len(lignes) == 3 + 12 + 33
    assert all(an >= carrieres[code, g].annee and sam < 0 for an, code, g, sam, _ in lignes)
    pic = [l for l in lignes if l[0] == 2038]
    assert sum(l[3] for l in pic) == pytest.approx(-0.00204921, abs=1e-8)
    assert sum(l[4] for l in pic) == pytest.approx(0.00016851, abs=1e-8)


def test_les_etapes_retrouvent_les_46_ecarts_au_cor(monkeypatch):
    monkeypatch.syspath_prepend(str(RACINE / "scripts"))
    from diagnostic_comportements import sans_comportements

    cor = ComptesRetraite(RACINE_DONNEES)
    estime = sans_comportements().parts_pib_champ_cor(cor)
    # Deux changements de pondération et de calendrier ont suivi ce
    # relevé. Les salaires individuels restent ceux de son millésime.
    departs = NOTE.with_name("2026-12-29-les-premiers-departs-cor.csv")
    with departs.open(encoding="utf-8") as flux:
        dates = {int(r["annee"]): r for r in csv.DictReader(flux)}
    suivant = NOTE.with_name("2026-12-29-les-poids-et-les-generations-cor.csv")
    with suivant.open(encoding="utf-8") as flux:
        poids = {int(r["annee"]): r for r in csv.DictReader(flux)}
    with NOTE.with_name(NOTE.name + "-cor.csv").open(encoding="utf-8") as flux:
        lignes = list(csv.DictReader(flux))
    assert [int(r["annee"]) for r in lignes] == list(range(2025, 2071))
    for r in lignes:
        an = int(r["annee"])
        cible = 100 * cor.depense(an)
        assert float(r["cor_pct_pib"]) == pytest.approx(cible, abs=1e-9)
        assert r["modele_apres_pct_pib"] == poids[an]["modele_avant_pct_pib"]
        assert poids[an]["modele_apres_pct_pib"] == dates[an]["modele_avant_pct_pib"]
        assert float(dates[an]["modele_apres_pct_pib"]) == pytest.approx(100 * estime[an], abs=1e-9)
        avant = float(r["ecart_avant_pt"])
        assert float(r["modele_avant_pct_pib"]) - cible == pytest.approx(avant, abs=1e-9)
        ecart = float(r["ecart_apres_pt"])
        assert ecart == pytest.approx(float(r["modele_apres_pct_pib"]) - cible, abs=1e-9)
        assert ecart + float(poids[an]["variation_pt"]) + float(dates[an]["variation_pt"]) == pytest.approx(
            100 * estime[an] - cible, abs=2e-9)
        assert avant + sum(float(r[k]) for k in (
            "calendrier_agirc_arrco_pt", "sam_33_departs_pt", "sam_autres_generations_des_trois_profils_pt",
            "sam_autres_profils_pt")) == pytest.approx(ecart, abs=3e-9)

    def gain(annees):
        return mean(abs(float(r["ecart_avant_pt"])) - abs(float(r["ecart_apres_pt"])) for r in annees)

    assert gain([r for r in lignes if 2035 <= int(r["annee"]) <= 2045]) > 0
    assert gain(lignes) < 0
