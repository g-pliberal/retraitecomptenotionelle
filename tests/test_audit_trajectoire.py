"""Confrontation des choix de date et des comptes annuels de l'audit."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import shutil

import pytest

from retraite_notionnelle import comportements as c, cout
from retraite_notionnelle.config import RACINE_DONNEES


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_audit_trajectoire as v
        yield v


def depart(an, motif, part, taux=0.5):
    droit = cout.DroitLiquide("cnav", an, 2, (an - 2000) * 1000)
    return c.Depart(an, 2, (droit,), 172, motif, taux, 0, part)


def test_le_sexe_ne_change_que_le_partage_des_decotes(audit):
    a = audit.audit
    f = a.parts_immediates(RACINE_DONNEES)
    assert f["ensemble"] == c.part_immediate(RACINE_DONNEES)
    assert f["H"] == pytest.approx(0.3674698795)
    assert f["F"] == pytest.approx(0.5146233225)
    plein = depart(2040, "age_legal", 0.6)
    debut, milieu = depart(2038, "decote", 0.2, 0.45), depart(2039, "decote", 0.2, 0.47)
    for code in ("cadre", "carriere_interrompue"):
        cas = a.CAS[code]
        result = a.transformer((debut, milieu, plein), "sexe", cas, plein, f)
        assert result[0] == plein
        assert result[1].part == pytest.approx(0.4 * f[cas.sexe])
        assert sum(o.part for o in result) == pytest.approx(1)


def test_public_conserve_la_carriere_precoce_et_le_prive(audit):
    a = audit.audit
    plein = depart(2040, "age_legal", 1)
    longue = depart(2036, "carriere_longue", 0.15)
    choix = (longue, depart(2038, "decote", 0.35, 0.45), depart(2042, "surcote", 0.5))
    for code in ("fonctionnaire_sedentaire", "fonctionnaire_actif"):
        assert a.transformer(choix, "public", a.CAS[code], plein, {}) == (
            replace(plein, part=0.85), longue)
    assert a.transformer(choix, "public", a.CAS["cadre"], plein, {}) == choix


def test_chaque_trimestre_garde_sa_pension_et_un_taux_minore(audit):
    a = audit.audit
    plein = depart(2040, "age_legal", 0.5)
    initial = depart(2036, "decote", 0.25, 0.4)
    ancien = depart(2038, "decote", 0.25, 0.45)
    autres = [depart(an, "decote", 1, 0.45) for an in (2037, 2038, 2039)]
    args = ((initial, ancien, plein), "trimestres", a.CAS["cadre"], plein, {"ensemble": 0.4})
    choix = a.transformer(*args, autres)
    assert [o.part for o in choix] == pytest.approx([0.5, 0.2, 0.1, 0.1, 0.1])
    assert [a.dc._ouverture(o) for o in choix[2:]] == [37000, 38000, 39000]
    with pytest.raises(ValueError):
        a.transformer(*args, [replace(ancien, taux=0.5)])
    with pytest.raises(ValueError):
        a.transformer(*args, [replace(ancien, annee=2041)])


def test_les_probabilites_conditionnelles_retrouvent_les_parts(audit):
    choix = [depart(2038, "decote", 0.25), depart(2040, "age_legal", 0.5),
             depart(2040, "age_legal", 0.25)]
    dates, moyenne = audit.calendrier(choix)
    assert [Fraction(d["probabilite"]) for d in dates] == [Fraction(1, 4), Fraction(2, 3), 1]
    assert moyenne[2] == 39500
    for invalide in ([], choix[:-1], [replace(choix[0], part=-0.1)]):
        with pytest.raises(ValueError):
            audit.calendrier(invalide)


def test_les_46_annees_sont_au_meme_perimetre(audit):
    donnees = list(audit.depenses())
    assert len(donnees) == 5 * 46
    for cor, modele, essai, avant, apres, variation in donnees:
        assert modele - cor == pytest.approx(avant, abs=2e-9)
        assert essai - cor == pytest.approx(apres, abs=2e-9)
        assert essai - modele == pytest.approx(variation, abs=2e-9)


@pytest.mark.skipif(not shutil.which("catala"), reason="Catala absent")
def test_catala_retrouve_le_cas_r_et_detecte_une_erreur(audit):
    assert audit.verifier_catala(audit.cas([]), [(14, 15, 16, 1, 2, 1)]) == 1
    with pytest.raises(AssertionError):
        audit.verifier_catala(audit.cas([]), [(14, 15, 16, 1, 2, 0)])


def test_z3_verifie_les_identites(audit):
    pytest.importorskip("z3")
    audit.prouver()
