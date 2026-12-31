"""Choix de date, conservation des profils et comparaison annuelle."""
import csv
from collections import defaultdict
from io import StringIO
from pathlib import Path
from statistics import mean

import pytest

from retraite_notionnelle import comportements as c, cout, memoire
from retraite_notionnelle.config import RACINE_DONNEES

from outils_releves import meme_forme

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs" / "mesures" / "197" / "2026-12-29-les-comportements"


@pytest.fixture(scope="module")
def diagnostic():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import diagnostic_comportements

        yield diagnostic_comportements


def test_les_frequences_retrouvent_les_sources_drees():
    frequences = c.frequences(RACINE_DONNEES)
    assert frequences[c.RG, "decote"][1957] == pytest.approx(0.131)
    assert frequences[c.RG, "surcote"][1957] == pytest.approx(0.161)
    assert c.part_immediate(RACINE_DONNEES) == pytest.approx(0.460019659)
    entrees = c.entrees(RACINE_DONNEES)
    assert entrees(1957, 19) == pytest.approx((78.4 + 79.1) / 2)
    assert entrees(2000, 19) == entrees(1994, 19)
    with NOTE.with_name(NOTE.name + "-drees.csv").open(encoding="utf-8") as f:
        publie = {v["regime"]: float(v["part_pct"]) / 100 for v in csv.DictReader(f)
                  if v["generation"] == "1957" and v["motif"] == "carriere_longue"}
    assert c.LONGUES_1957 == {r: publie[r] for r in (c.ETAT, c.TERRITORIALE)}


def test_une_date_impossible_ou_sans_changement_de_taux_ne_cree_pas_un_motif():
    cas = next(v for v in c.GRILLE_DU_COUT if v.code == "cadre")
    plein = c.Depart(2040, 2, (), 172, "age_legal", 0.50, 0)
    def choix(motif, taux, majoration):
        droits = {(cas.code, 1974, "plein"): plein,
                  (cas.code, 1974, "ouverture"): c.Depart(2038, 2, (), 164, motif, taux, 0),
                  (cas.code, 1974, "prolongation"): c.Depart(2042, 2, (), 180, "age_legal", 0.55, majoration)}
        return c.repartir([cas], 1974, {cas.code: 1.0}, droits, c.frequences(RACINE_DONNEES),
                          0.46, c.entrees(RACINE_DONNEES))
    assert not choix("non_ouverte", 0.45, 0)
    assert not choix("age_legal", 0.5, 0)
    issues = choix("age_legal", 0.45, 1)[cas.code]
    assert {d.motif: d.part for d in issues} == pytest.approx(
        {"age_legal": 0.708, "decote": 0.131, "surcote": 0.161})


def test_la_grille_ne_multiplie_ni_les_personnes_ni_leurs_caisses(diagnostic):
    grille, pop, revalo, poids, avenir, _ = diagnostic.grille_corrigee()
    assert len(grille) == len(memoire.grille_du_cout()[0])
    motifs = set()
    for p in grille:
        for i in range(-2, 3):
            options = p.options(i)
            if not options:
                continue
            assert not p.code.endswith(("~inapte", "~ex_invalide"))
            assert sum(o.part for o in options) == pytest.approx(1.0, abs=1e-14)
            plein = c.reference(p, i)
            for o in options:
                assert 0 < o.part <= 1
                assert (o.annee, o.mois) == min((d.annee, d.mois) for d in o.droits)
                assert o.motif != "non_ouverte"
                motifs.add(o.motif)
                if o.motif == "decote" and plein:
                    assert o.date < plein.date and o.taux < plein.taux
                if o.motif == "surcote":
                    assert o.majoration > 0
                    if plein:
                        assert o.date > plein.date
                if o.motif == "carriere_longue" and plein:
                    assert o.date <= plein.date
    assert {"carriere_longue", "decote", "surcote"} <= motifs
    for an in (2024, 2038, 2070):
        w = poids(an)
        alignees = cout._survies_alignees(grille, w, an)
        total = sum(v for _, _, _, _, v in cout._servies_par_cohorte(
            grille, pop, an, w, revalo, alignees, prorata=True))
        assert total == pytest.approx(avenir.service[an].masse, rel=1e-12)
        stock = sum(pop.effectif(an - p.generation - i, an) * w[p.code]
                    * alignees.get((p.code, p.generation, i), 1.0) * p.part_partie(i, an)
                    for p in grille for i in range(-2, 3))
        assert stock == pytest.approx(avenir.service[an].beneficiaires, abs=1e-5)


def test_les_dates_de_1974_portent_leurs_propres_trimestres_et_pensions(diagnostic):
    grille = diagnostic.grille_corrigee()[0]

    def dates(code):
        profil = next(p for p in grille if p.generation == 1975 and p.code == code)
        return sorted(profil.options(-1), key=lambda o: o.date)

    smic = dates(c.SMIC)
    assert [(o.annee, o.valides, o.motif) for o in smic] == [
        (2034, 172, "carriere_longue"), (2036, 176, "carriere_longue")]
    assert smic[0].part == pytest.approx(14.6 / 32.4)
    assert diagnostic._ouverture(smic[0]) < diagnostic._ouverture(smic[1])

    cadre = dates("cadre")
    assert [(o.annee, o.valides, o.motif) for o in cadre] == [
        (2038, 164, "decote"), (2039, 168, "decote"),
        (2040, 172, "age_legal"), (2042, 180, "surcote")]
    assert [round(diagnostic._ouverture(o)) for o in cadre] == [47592, 51596, 55773, 60677]
    assert cadre[0].part / (cadre[0].part + cadre[1].part) == pytest.approx(
        c.part_immediate(RACINE_DONNEES))


def test_l_horizon_ne_censure_pas_les_departs_tardifs(diagnostic):
    grille = diagnostic.grille_corrigee()[0]
    cadre = next(p for p in grille if p.generation == 2005 and p.code == "cadre")
    choix = cadre.options(0)
    assert any(o.motif == "decote" and o.annee <= 2070 for o in choix)
    assert any(o.motif == "surcote" and o.annee > 2070 for o in choix)
    assert 0 < cadre.part_partie(0, 2070) < 1


def test_les_releves_conservent_chaque_profil_et_les_46_annees(diagnostic):
    import references_comportements as ref
    lignes = list(diagnostic.lignes())
    parts = defaultdict(float)
    for l in lignes:
        parts[l.version, l.generation, l.profil] += l.part
    assert len(parts) == 2 * 71 * 19
    assert all(abs(n - 1) < 1e-12 for n in parts.values())
    flux, _ = ref.effectifs(lignes)
    cibles, _, _ = ref.references_drees()
    for motif in ref.MOTIFS:
        cible = cibles[c.RG, motif]
        assert abs(ref.taux(flux, "apres", c.RG, motif) - cible) < abs(
            ref.taux(flux, "avant", c.RG, motif) - cible)
    ages = StringIO()
    ref.ecrire(lignes, ages)
    meme_forme(ages.getvalue(), NOTE.with_name(NOTE.name + "-generations.csv"), 1)
    # « Environ deux mois et demi plus tôt que dans la projection du COR »
    # (docs/limites/5-ter-trajectoire.md) ; quatre et demi au relevé du 29
    # décembre 2026, avant que chaque génération pèse son propre effectif.
    ecarts = [float(l["ecart_apres_mois"]) for l in csv.DictReader(StringIO(ages.getvalue()))
              if 1971 <= int(l["generation"]) <= 1976]
    assert len(ecarts) == 6 and mean(ecarts) == pytest.approx(-2.6, abs=0.4)
    releve = list(diagnostic.ecarts())
    assert [l[0] for l in releve] == list(range(2025, 2071))
    # L'écart moyen au COR, en points de PIB, avant puis après les choix de
    # liquidation : 0,134 et 0,159 le 31 décembre 2026.
    assert mean(abs(l[2]) for l in releve) == pytest.approx(0.134, abs=0.03)
    assert mean(abs(l[-1]) for l in releve) == pytest.approx(0.159, abs=0.03)
    sortie = StringIO()
    diagnostic.ecrire_cor(sortie, releve)
    meme_forme(sortie.getvalue(), NOTE.with_name(NOTE.name + "-cor.csv"), 1)
