"""Le départ des cas types nés avant 1924 : l'âge le date, et non la durée.

Un cas type part au premier âge où sa pension est servie entière (règle
``taux_plein``, ``castypes.py``). Au régime général, la durée d'assurance ne la
donne entière que depuis le 1er avril 1983 (ordonnance n° 82-270, article 9).
Avant, « la pension liquidée à l'âge de soixante ans est égale à 25 p. 100 du
salaire annuel moyen de base », « majorée de 5 p. 100 […] par année postérieure
à cet âge », même à trente-sept ans et demi d'assurance (décret n° 45-0179,
article 70) : la moitié de la pension de soixante-cinq ans. La page Coût faisait
partir à soixante ans, à demi-pension, les salariés nés de 1905 à 1920 (action
138, étape 9).

Les dates attendues sont posées depuis les textes. La grille fait naître ses
carrières en janvier, sans dire le jour, que le modèle présume être le 15 : l'âge
y compte du 1er février, et le salarié né en 1920 a soixante-trois ans et deux mois
le 1er avril 1983.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from retraite_notionnelle.castypes import GRILLE_DU_COUT, departs_au_portage
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.noyau import vocabulaire

from facade import Simulateur

CAS = {cas.code: cas for cas in GRILLE_DU_COUT}


@pytest.fixture(scope="module")
def simulateur():
    return Simulateur(Parametres())


def _departs(simulateur, cas, generations) -> dict[int, tuple[int, int]]:
    """Le mois où part ``cas``, ``(année, mois)``, pour chaque génération."""
    departs, refus = departs_au_portage(
        simulateur, {str(generation): (cas, generation) for generation in generations})
    assert not refus, refus
    return {generation: departs[str(generation)][1:] for generation in generations}


def _a_l_age(age: float, *generations: int) -> dict[int, tuple[int, int]]:
    """Le mois où chaque génération, née en janvier, atteint ``age`` : il compte du
    1er janvier pour qui est né ce jour-là, du 1er février pour tout autre."""
    le_premier = vocabulaire.presomptions()["jour_de_naissance"]["valeur"] == 1
    mois = round(12 * age) + (0 if le_premier else 1)
    return {generation: (generation + mois // 12, mois % 12 + 1) for generation in generations}


@pytest.mark.parametrize("code", ["salaire_moyen", "cadre", "contractuel_public"])
def test_avant_avril_1983_le_salarie_part_a_soixante_cinq_ans(simulateur, code):
    """Le taux de 50 % n'est qu'à soixante-cinq ans, quelle que soit la durée
    (décret n° 45-0179, article 70 ; 40 % jusqu'en 1971, sur la même règle)."""
    attendus = _a_l_age(65, 1900, 1905, 1910, 1915, 1917)
    assert _departs(simulateur, CAS[code], attendus) == attendus


def test_l_agent_non_titulaire_part_des_soixante_trois_ans_en_juillet_1982(simulateur):
    """« âgés d'au moins soixante-trois ans et justifiant d'une durée d'assurance de
    150 trimestres, [ils] bénéficient, dès le 1er juillet 1982, du taux plein »
    (ordonnance n° 82-270, article 9). Entré à vingt-quatre ans, l'agent de la grille a
    sa durée à soixante et un ans et demi. Né en 1918 ou 1919, il a passé soixante-trois
    ans le 1er juillet 1982 ; né en 1920, il les a en janvier 1983 ; né en 1921,
    l'ordonnance vaut pour tous avant lui."""
    agent = CAS["contractuel_public"]
    attendus = {1918: (1982, 7), 1919: (1982, 7), **_a_l_age(63, 1920), 1921: (1983, 4)}
    assert _departs(simulateur, agent, attendus) == attendus


def test_le_1er_avril_1983_ouvre_la_pension_entiere_a_qui_a_sa_duree(simulateur):
    """Cent cinquante trimestres et soixante ans passés : 50 % pour une pension
    qui prend effet le 1er avril 1983 (décret n° 45-0179, article 70, rédaction du
    21 juillet 1982 ; ordonnance n° 82-270, article 9), chez les salariés agricoles
    aussi (article 8). Né en 1918, le salarié a eu soixante-cinq ans avant ; né en
    1924, il a soixante ans en 1984. Le cadre né en 1919, que son salaire sort des
    assurances sociales en 1943, 1944 et 1946, a sa durée à soixante-trois ans et demi,
    avant cette date."""
    attendus = {**_a_l_age(65, 1918), **dict.fromkeys((1919, 1920, 1921, 1922, 1923), (1983, 4)),
                **_a_l_age(60, 1924, 1930)}
    salarie = CAS["salaire_moyen"]
    assert _departs(simulateur, salarie, attendus) == attendus
    assert _departs(simulateur, replace(salarie, affiliation="salarie_agricole"),
                    (1918, 1920)) == {**_a_l_age(65, 1918), 1920: (1983, 4)}
    assert _departs(simulateur, CAS["cadre"], (1919, )) == {1919: (1983, 4)}


def test_la_salariee_de_cent_cinquante_trimestres_part_plus_tot_des_1978(simulateur):
    """Le taux de soixante-cinq ans dès soixante-trois ans à la pension qui prend
    effet en 1978, dès soixante ans ensuite, pour trente-sept ans et demi
    d'assurance au régime général (loi n° 77-774 ; décret n° 45-0179, article
    70-2). Sans cette durée, soixante-cinq ans."""
    salariee = CAS["carriere_interrompue"]
    attendus = {**_a_l_age(65, 1905, 1910, 1912),
                1913: (1978, 1), 1914: (1978, 1), **_a_l_age(63, 1915),
                1916: (1979, 1), 1917: (1979, 1), 1918: (1979, 1), **_a_l_age(60, 1919, 1920)}
    assert _departs(simulateur, salariee, attendus) == attendus
    tardive = replace(salariee, age_debut=40, interruptions_relatives=(), nombre_enfants=0)
    assert _departs(simulateur, tardive, (1915,)) == _a_l_age(65, 1915)


@pytest.mark.parametrize("code", ["smic_carriere_complete~inapte",
                                  "smic_carriere_complete~ex_invalide"])
def test_l_inapte_part_toujours_a_soixante_ans(simulateur, code):
    """L'inaptitude au travail donne le taux de soixante-cinq ans dès soixante
    ans, avant 1983 aussi (décret n° 45-0179, article 70-1)."""
    attendus = _a_l_age(60, 1905, 1915, 1920)
    assert _departs(simulateur, CAS[code], attendus) == attendus


@pytest.mark.parametrize("statut", ["artisan", "commercant"])
def test_l_independant_attend_l_ouverture_de_ses_droits_d_avant_1973(simulateur, statut):
    """Ses droits d'après 1972 suivent le régime général, mais ceux d'avant, les
    deux tiers de la pension de l'artisan né en 1920, ne s'ouvrent qu'à
    soixante-cinq ans jusqu'au 30 juin 1984, puis à soixante ans, entiers pour
    cent cinquante trimestres (décret n° 73-937, article 12-2). Entré à
    vingt-quatre ans, il les a à soixante et un ans et demi."""
    attendus = {**_a_l_age(65, 1905, 1910, 1915, 1919),
                1920: (1984, 7), 1921: (1984, 7), 1922: (1984, 7), **_a_l_age(61.5, 1923, 1925)}
    assert _departs(simulateur, replace(CAS["artisan"], affiliation=statut),
                    attendus) == attendus


def test_le_liberal_part_a_soixante_cinq_ans_jusqu_en_2003(simulateur):
    """Ses coefficients d'anticipation, 0,75 à soixante ans et 0,95 à
    soixante-quatre, ne cèdent à aucune durée (décret n° 84-1112, article 2)
    avant le 1er janvier 2004, date où la durée requise l'en dispense (code de
    la sécurité sociale, L. 643-3)."""
    liberal = replace(CAS["profession_liberale"], age_debut=20)
    attendus = {**_a_l_age(65, 1925, 1930, 1938), 1940: (2004, 1)}
    assert _departs(simulateur, liberal, attendus) == attendus


@pytest.mark.parametrize("code", ["fonctionnaire_actif", "fonctionnaire_actif~sedentaire",
                                  "fonctionnaire_actif~au_minimum"])
def test_l_agent_des_collectivites_part_a_soixante_ans_avec_la_pension_de_sa_caisse(
        simulateur, code):
    """Soixante ans atteints en fonctions lui ouvrent sa pension « sans condition
    de durée de services » (décret n° 49-1416, article 8, 2°). Le modèle ne lit ses
    services que depuis 1945 : sans cette règle, il n'en avait pas quinze ans avant
    1960, passait au régime général, et y attendait soixante-cinq ans."""
    attendus = _a_l_age(60, 1890, 1895, 1899)
    assert _departs(simulateur, CAS[code], attendus) == attendus
