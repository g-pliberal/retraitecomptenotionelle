"""L'euro à la date d'effet et la somme des mensualités Agirc-Arrco."""

import pytest

from retraite_notionnelle import cout
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees


@pytest.fixture(scope="module")
def calendrier():
    s = SimulateurDeDonnees(Parametres()).pour_la_projection()
    return s.macro, cout.RevalorisationServie(s, 1998, 2046)


def test_le_point_de_novembre_ne_vaut_que_pour_les_mois_dus(calendrier):
    # Valeurs publiées au 1er novembre 2023 et au 1er novembre 2024.
    _, revalo = calendrier
    service = cout._coefficients_verses(revalo, 2024)
    for mois in range(1, 13):
        au_depart = 1.4159 if mois < 11 else 1.4386
        droit = cout.DroitLiquide("agirc_arrco", 2024, mois, 12 * au_depart)
        attendu = max(0, 11 - mois) * 1.4159 + min(2, 13 - mois) * 1.4386
        assert droit.versement(2024, False, service) == pytest.approx(attendu)
        assert droit.versement(2023, False, service) == 0


@pytest.mark.parametrize("regime,an,point,conversion", [
    ("arrco", 1998, 0.382876, 0.387464),
    ("arrco_tranche_2", 1998, 0.382876, 0.387464),
    ("agirc", 2018, 0.4352, 0.347791548),
    ("arrco", 2018, 1.2513, 1.0),
    ("agirc_arrco", 2024, 1.4159, 1.0),
])
def test_un_point_unifie_recoit_la_meme_pension_apres_les_fusions(
        calendrier, regime, an, point, conversion):
    macro, revalo = calendrier
    droit = cout.DroitLiquide(regime, an, 2, point / conversion)
    servi = droit.versement(2025, False, cout._coefficients_verses(revalo, 2025))
    assert servi == pytest.approx(1.4386 * macro.coefficient_prix(2025, an), rel=1e-12)


def test_les_naissances_etalees_exposent_chaque_mois_a_son_tarif(calendrier):
    macro, revalo = calendrier
    for an in (2024, 2025, 2026):
        coefficient = cout._coefficients_verses(revalo, an)
        for debut in (1, 2, 10, 11, 12):
            droit = cout.DroitLiquide("agirc_arrco", 2024, debut, 1.4159 if debut < 11 else 1.4386)
            total = 0.0
            for naissance in range(12):
                for mois in range(1, 13):
                    if 12 * (an - 2024) + mois >= debut + naissance:
                        total += (1.4159 if (an, mois) < (2024, 11) else
                                  1.4386 if (an, mois) < (2026, 11) else 1.4587)
            attendu = total / 144 * macro.coefficient_prix(an, 2024)
            assert droit.versement(an, True, coefficient) == pytest.approx(attendu, rel=1e-12)
