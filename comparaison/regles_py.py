"""Les trois règles Catala, compilées en Python par clerk (regles/_build/python),
sous des fonctions simples : dates en (année, mois, jour), âges en mois."""
import os
import sys
from pathlib import Path

# Les règles compilées par `clerk run … -b python` dans regles/_build quand Catala
# est installé ; sinon la copie du 1er décembre 2026 gardée dans compile/, qui
# suffit à relancer les bancs tant que les règles ne changent pas.
BUILD = Path(__file__).resolve().parents[1] / "regles" / "_build"
if os.environ.get("REGLES_COMPILEES") == "copie" or not (BUILD / "python").is_dir():
    BUILD = Path(__file__).resolve().parent / "compile"
sys.path.insert(0, str(BUILD / "libcatala" / "python"))
sys.path.insert(0, str(BUILD / "python"))

from catala_runtime import Bool, Date, Integer  # noqa: E402
from travailleurs_manuels import travailleurs_manuels as _tm  # noqa: E402
from activite_accessoire import activite_accessoire as _aa  # noqa: E402
from prolongation_d_activite import prolongation_d_activite as _pa  # noqa: E402


def travailleurs_manuels(date, age_en_mois, trimestres, annees_de_travaux):
    """(exigence en années ou None, taux de soixante-cinq ans)."""
    r = _tm.travailleurs_manuels(_tm.TravailleursManuelsIn(
        date_effet_in=Date(*date), age_en_mois_in=Integer(age_en_mois),
        trimestres_d_assurance_in=Integer(trimestres),
        annees_de_travaux_penibles_in=Integer(annees_de_travaux)))
    e = r.exigence
    annees = None if e.code == _tm.Exigence.Code.AucuneRegle else int(e.payload)
    return annees, bool(r.taux_de_soixante_cinq_ans)


def activite_accessoire(date, organisation_speciale, regime_special, simultanee, accessoire,
                        fonctionnaire_public):
    """(situation, cotisation ouvrière de vieillesse due, droits au régime général)."""
    r = _aa.activite_accessoire(_aa.ActiviteAccessoireIn(
        date_de_la_paie_in=Date(*date), organisation_speciale_in=Bool(organisation_speciale),
        regime_special_d_assurances_sociales_in=Bool(regime_special),
        simultanee_in=Bool(simultanee), accessoire_in=Bool(accessoire),
        fonctionnaire_au_service_d_une_personne_publique_in=Bool(fonctionnaire_public)))
    return (r.situation.code.label, bool(r.cotisation_ouvriere_de_vieillesse_due),
            bool(r.droits_au_regime_general))


def prolongation_d_activite(date, limite_en_mois, recul_en_mois, categorie_b, demande=True,
                            aptitude=True, exclu=False):
    """(prolongation ouverte, prolongation en mois, âge maximal en mois)."""
    r = _pa.prolongation_d_activite(_pa.ProlongationDActiviteIn(
        date_de_la_limite_in=Date(*date), limite_de_l_emploi_en_mois_in=Integer(limite_en_mois),
        recul_en_mois_in=Integer(recul_en_mois), categorie_b_in=Bool(categorie_b),
        demande_avant_la_limite_in=Bool(demande), aptitude_in=Bool(aptitude),
        exclu_in=Bool(exclu)))
    return bool(r.prolongation_ouverte), int(r.prolongation_en_mois), int(r.age_maximal_en_mois)


if __name__ == "__main__":
    print(travailleurs_manuels((1978, 1, 1), 720, 164, 5))
    print(travailleurs_manuels((1977, 7, 1), 720, 164, 5))
    print(activite_accessoire((1972, 6, 30), True, True, True, True, False))
    print(activite_accessoire((2016, 6, 30), True, True, True, True, False))
    print(prolongation_d_activite((2005, 3, 1), 720, 0, True))
    print(prolongation_d_activite((2010, 3, 1), 720, 0, True))
