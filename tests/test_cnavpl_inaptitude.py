"""Le libéral reconnu inapte au travail a le taux plein, au régime de base des libéraux.

« Sont liquidées sans coefficient de réduction, même s'ils ne justifient pas
de la durée d'assurance prévue à l'article L. 643-3, les pensions de
retraite : [...] 2° Des assurés ayant atteint l'âge prévu au premier alinéa
du I de l'article L. 643-3 et relevant de l'une des catégories suivantes :
a) Reconnus inaptes au travail dans les conditions prévues à l'article
L. 643-5 » (L. 643-4, depuis le 1er janvier 2004, LEGIARTI000006743792 et
LEGIARTI000019959512). Pour les pensions prenant effet depuis le 1er
septembre 2023, l'âge est celui du IV de L. 643-3 (LEGIARTI000047453026),
« celui prévu à l'article D. 351-1-14 » (D. 643-14, LEGIARTI000047634694) :
soixante-deux ans.

Sans l'inaptitude, R. 643-7 minore de 1,25 % par trimestre le moindre de
ceux qui séparent de l'âge du taux plein et de ceux qui manquent à la durée,
vingt au plus.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _cnavpl(simulateur, naissance, debut, liquidation, inapte):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier("profession_liberale", debut, 1.0)],
        age_liquidation=liquidation, macro=simulateur.macro,
        invalidite={"inaptitude": True} if inapte else None)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pensions = [p.montant for p in resultat.pensions_par_regime if p.regime == "cnavpl"]
    return pensions[0] if pensions else None


def test_l_inapte_de_2020_n_a_pas_la_decote_de_vingt_cinq_pour_cent(simulateur):
    """Le cas du dossier de préparation : né en janvier 1958, installé en
    2006, parti à soixante-deux ans en 2020 avec quatorze ans d'exercice. Sans
    l'inaptitude, vingt trimestres jusqu'à soixante-sept ans, cent onze
    manquants : 25 % de décote. Inapte, le taux plein : la pension est celle
    du valide divisée par 0,75."""
    valide = _cnavpl(simulateur, 1958, 48.0, 62.0, inapte=False)
    inapte = _cnavpl(simulateur, 1958, 48.0, 62.0, inapte=True)
    assert valide is not None and inapte is not None
    assert inapte == pytest.approx(valide / 0.75, rel=1e-9)


def test_l_inapte_de_2024_n_a_pas_la_decote(simulateur):
    """Né en janvier 1962, installé en 2010, parti à soixante-trois ans, en
    février 2025 : l'âge de l'inapte est soixante-deux ans (D. 643-14, D.
    351-1-14). Sans l'inaptitude, seize trimestres jusqu'à soixante-sept ans,
    20 % de décote ; inapte, le taux plein."""
    valide = _cnavpl(simulateur, 1962, 48.0, 63.0 + 1 / 12, inapte=False)
    inapte = _cnavpl(simulateur, 1962, 48.0, 63.0 + 1 / 12, inapte=True)
    assert inapte == pytest.approx(valide / 0.8, rel=1e-9)


def test_avant_2004_l_allocation_des_liberaux_ne_change_pas(simulateur):
    """L. 643-4 dans sa rédaction de 2004 ne vaut que pour les pensions
    prenant effet depuis le 1er janvier 2004 ; l'allocation d'avant, dont
    l'âge de l'inapte est fixé par décret (L. 643-2 de 1985), n'est pas lue
    ici : l'inapte parti en 2003 reçoit ce que reçoit le valide."""
    valide = _cnavpl(simulateur, 1943, 47.0, 60.0, inapte=False)
    inapte = _cnavpl(simulateur, 1943, 47.0, 60.0, inapte=True)
    assert inapte == pytest.approx(valide, rel=1e-12)
