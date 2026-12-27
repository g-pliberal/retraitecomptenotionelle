"""La durée du cumul intégral est celle de L. 351-1, même au retraité d'un régime spécial
qui demande moins, et la durée affichée est la plus longue qu'une pension oppose.

L. 161-22 du code de la sécurité sociale (et L. 84 du code des pensions, dans les mêmes
termes) sert la pension entière, dès l'âge légal, à qui justifie d'une durée « au moins
égale à la limite mentionnée au deuxième alinéa » de L. 351-1 : 167 trimestres pour la
personne née en 1960 (L. 161-17-3), non les 154 du régime de la SNCF.
"""
import pytest

from facade import Simulateur, seconde
from retraite_notionnelle.types_du_pont.carriere import Metier
from test_emploi_retraite import _droits, _emploi


@pytest.fixture(scope="module")
def simulateur():
    return Simulateur()


# Née le 15 janvier 1960, partie à 62 ans et trois mois, elle reprend un emploi de salariée
# de 63 à 65 ans, à la moitié du salaire moyen.
def _reprise(simulateur, *metiers, naissance=1960, depart=62.25):
    droits, echeancier = _droits(simulateur, naissance, depart, _emploi(63, 65, niveau=0.5),
                                 [Metier(*metier) for metier in metiers])
    return droits, echeancier.au_depart


@pytest.mark.parametrize("metiers", [
    [("agent_sncf", 23.0)],
    [("agent_ratp_sedentaire", 23.0)],
    [("marin", 23.0)],
    [("agent_sncf", 22.0), ("avocat", 40.0)],
])
def test_la_duree_du_regime_special_n_ouvre_pas_le_cumul_integral(simulateur, metiers):
    droits, depart = _reprise(simulateur, *metiers)
    assert depart.trimestres_valides < 167
    assert depart.cumul.integral_depuis is None
    assert [p.motif for p in droits.periodes] == [seconde.ETEINTS]
    assert not droits.pensions


def test_l_agent_de_la_sncf_qui_a_les_167_trimestres_cumule_entierement(simulateur):
    _, depart = _reprise(simulateur, ("agent_sncf", 20.0))
    assert depart.trimestres_valides >= 167
    assert depart.cumul.integral_depuis == depart.cumul.debut


@pytest.mark.parametrize("metier, debut", [("agent_sncf", 20.0), ("profession_liberale", 20.0)])
def test_la_nouvelle_pension_se_proratise_sur_la_duree_du_regime_qui_la_sert(
        simulateur, metier, debut):
    # L. 351-1, troisième alinéa, et R. 351-6 : la pension du régime général se sert en
    # 167es à la personne née en 1960, ici au taux plein de 50 % (L. 161-22-1-1). Le libéral, dont la carrière est toute en points, l'a aussi.
    droits, _ = _reprise(simulateur, (metier, debut))
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    assert base.trimestres == 8
    assert base.brute == pytest.approx(base.salaire_mensuel * 12 * 0.5 * 8 / 167)


def test_la_duree_affichee_est_la_plus_longue_qu_une_pension_oppose(simulateur):
    # La pension de la SNCF oppose 154 trimestres, celle de la CNBF 167 (L. 653-3) : 161
    # trimestres ne donnent pas toutes les pensions entières.
    _, depart = _reprise(simulateur, ("agent_sncf", 22.0), ("avocat", 40.0))
    assert depart.trimestres_valides == 161
    assert depart.trimestres_requis == 167


def test_le_depart_echelonne_lit_la_duree_au_mois_de_la_pension_de_base(simulateur):
    # Née en 1964 : 171 trimestres, mais 170 aux pensions prenant effet depuis le
    # 1er septembre 2026 (L. 161-17-3). L'Agirc-Arrco part en août 2024, le régime général le
    # 1er septembre 2026, au taux plein avec 170 trimestres : le cumul est intégral.
    _, depart = _reprise(simulateur, ("salarie_prive_non_cadre", 18.0),
                         naissance=1964, depart=60.5)
    general = next(p for p in depart.pensions_par_regime if p.regime == "regime_general")
    assert str(general.date_effet) == "2026-09-01"
    assert depart.trimestres_valides == 170
    assert depart.cumul.integral_depuis == depart.cumul.debut


@pytest.mark.parametrize("statut", [
    # Saint-Pierre-et-Miquelon : la limite de L. 351-1 « correspond à la durée d'assurance
    # définie au c », 160 trimestres pour 1960 (loi n° 87-563, article 5, 1°, e, et 3°, b).
    "salarie_saint_pierre_et_miquelon",
    # Mayotte : celle « de l'article 12 de la même ordonnance » (ordonnance n° 2002-411,
    # article 14-1, 1°, c).
    "salarie_mayotte",
])
def test_deux_regimes_d_outre_mer_gardent_leur_limite(simulateur, statut):
    droits, depart = _reprise(simulateur, (statut, 22.0))
    assert depart.trimestres_valides == 161
    assert depart.cumul.integral_depuis == depart.cumul.debut
    # La nouvelle pension, du régime général, reste en 167es.
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    assert base.brute == pytest.approx(
        base.salaire_mensuel * 12 * 0.5 * base.trimestres / 167)


def test_la_nouvelle_pension_lit_la_duree_a_son_propre_effet(simulateur):
    # Née en 1964, partie en carrière longue en 2025 sur 171 trimestres ; la nouvelle
    # pension prend effet en 2029, après le 1er septembre 2026 : 170 (L. 161-17-3).
    droits, _ = _reprise(simulateur, ("salarie_prive_non_cadre", 17.5),
                         naissance=1964, depart=61.0)
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    assert base.date_effet.annee == 2029
    assert base.brute == pytest.approx(
        base.salaire_mensuel * 12 * 0.5 * base.trimestres / 170)


@pytest.mark.parametrize("metiers", [
    # L. 84 du code des pensions, L. 643-6 et L. 653-7 du code de la sécurité sociale,
    # L. 732-39 du code rural : la limite de L. 351-1, que les textes de Mayotte et de
    # Saint-Pierre-et-Miquelon n'adaptent que pour leur propre régime.
    [("fonctionnaire_etat", 22.0), ("salarie_mayotte", 40.0)],
    [("profession_liberale", 22.0), ("salarie_mayotte", 40.0)],
    [("salarie_saint_pierre_et_miquelon", 22.0), ("exploitant_agricole", 40.0)],
    [("agent_sncf", 22.0), ("salarie_saint_pierre_et_miquelon", 40.0)],
])
def test_une_autre_pension_de_base_garde_la_limite_generale(simulateur, metiers):
    _, depart = _reprise(simulateur, *metiers)
    assert 160 <= depart.trimestres_valides < 167
    assert depart.cumul.integral_depuis is None


def test_le_liberal_parti_plus_tard_lit_la_duree_au_mois_de_sa_pension(simulateur):
    # Né en 1964, SNCF puis libéral, départ déclaré en août 2023 ; la CNAVPL sert sa
    # pension en novembre 2026, où L. 161-17-3 demande 170 trimestres : 169 n'y suffisent pas.
    droits, echeancier = _droits(
        simulateur, 1964, 59.5, _emploi(64.5, 66, niveau=0.5),
        [Metier("agent_sncf", 17 + 10 / 12), Metier("profession_liberale", 40.0)])
    depart = echeancier.au_depart
    assert depart.trimestres_valides == 169
    assert depart.cumul.integral_depuis is None


@pytest.mark.parametrize("naissance, duree", [(1942, 150), (1944, 152), (1946, 156)])
def test_la_nouvelle_pension_garde_la_duree_maximale_des_generations_d_avant_1948(
        simulateur, naissance, duree):
    # R. 351-6, II : la proratisation a sa durée, plus courte que les 160 trimestres du
    # taux plein.
    age = 2023 - naissance
    droits, _ = _droits(simulateur, naissance, 65.0, _emploi(age, age + 2, niveau=0.5),
                        [Metier("salarie_prive_non_cadre", 20.0)])
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    assert base.trimestres > 0
    assert base.brute == pytest.approx(
        base.salaire_mensuel * 12 * 0.5 * base.trimestres / duree)
