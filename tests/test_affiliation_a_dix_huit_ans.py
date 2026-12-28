"""L'agent admis à la SNCF ou à la RATP avant dix-huit ans, avant juillet 2008 : ses années
d'avant sont au régime général.

Le modèle les donnait au régime spécial. « Pour les agents admis au cadre permanent avant le
1er juillet 2008, le point de départ de l'affiliation ne peut être antérieur à leur
dix-huitième anniversaire » (SNCF, décret n° 2008-639, article 37, LEGIARTI000019108288). Le
règlement de la RATP ne s'appliquait à l'agent qu'« au plus tôt de l'âge de 18 ans », mots que
le décret n° 2008-48 supprime au 1er juillet 2008 (article 1er, 1° et 7°, JORFARTI000017881442),
et des périodes sans cotisation au régime ne comptent pas (décret n° 2008-637, article 3,
LEGIARTI000019104801). Les agents recrutés plus jeunes ont « cotisé pour l'assurance vieillesse
au régime général, puis à 18 ans seulement à la caisse de retraite de la SNCF » (Assemblée
nationale, question n° 20561, Journal officiel du 12 mai 2009, p. 4701). Depuis le 1er juillet
2008, la SNCF et la RATP affilient dès l'admission.

Chaque cas est posé à la main : l'agent né le 1er du mois, ses services courent de mois à mois,
à trente jours le mois, et la fraction de trimestre d'au moins quarante-cinq jours en fait un.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import rendre

from facade import Carriere, Simulateur, date_entree, duree_de_service

pytestmark = pytest.mark.rapide

CHEMINOT, CONDUCTEUR = "agent_sncf", "agent_sncf_conduite"
ATELIERS, BUREAUX = "agent_ratp_tableau_a", "agent_ratp_sedentaire"
PRIVE = "salarie_prive_non_cadre"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur, naissance, *emplois, depart, niveau=1.0):
    """Celle de qui prend ces emplois et sa retraite au 1er de ces mois."""
    ne = DateMois(*naissance)

    def age(date):
        return (DateMois(*date).rang - ne.rang) / 12

    return Carriere.depuis_parcours(
        annee_naissance=ne.annee, mois_naissance=ne.mois, jour_naissance=1, sexe="H",
        age_liquidation=age(depart), macro=simulateur.macro,
        metiers=[Metier(statut, age(debut), niveau) for statut, debut in emplois])


def _pensions(simulateur, *situation, **options) -> dict:
    """Les pensions de cette carrière, régime par régime."""
    resultat = simulateur.scenario_actuel.calculer(_carriere(simulateur, *situation, **options))
    return {pension.regime: pension for pension in resultat.pensions_par_regime}


def _trimestres(pension) -> int:
    return int(re.search(r"× (\d+)/\d", pension.detail).group(1))


@pytest.mark.parametrize("statut, regime", [(CHEMINOT, "sncf"), (ATELIERS, "ratp"),
                                            (BUREAUX, "ratp")])
def test_ses_annees_d_avant_dix_huit_ans_sont_au_regime_general(simulateur, statut, regime):
    """Né en janvier 1955, admis à seize ans, salarié du privé depuis 1997, parti à
    soixante-deux ans : vingt-quatre ans au régime spécial, de 1973 à 1996 ; au régime général,
    1971, 1972, et vingt ans."""
    pensions = _pensions(simulateur, (1955, 1), (statut, (1971, 1)), (PRIVE, (1997, 1)),
                         depart=(2017, 1))
    assert _trimestres(pensions[regime]) == 96
    assert _trimestres(pensions["regime_general"]) == 88


@pytest.mark.parametrize("statut, naissance, admission, mois", [
    # Dix-huit ans en juillet 1973 : de là à la fin de 1996, vingt-trois ans et demi.
    pytest.param(CHEMINOT, (1955, 7), (1972, 7), 23 * 12 + 6, id="sncf_a_dix_sept_ans"),
    pytest.param(CHEMINOT, (1955, 7), (1973, 7), 23 * 12 + 6, id="sncf_a_dix_huit_ans"),
    pytest.param(BUREAUX, (1955, 7), (1972, 7), 23 * 12 + 6, id="ratp_a_dix_sept_ans"),
    # Admis à dix-sept ans en février 2008. La SNCF attend ses dix-huit ans, en février 2009.
    pytest.param(CHEMINOT, (1991, 2), (2008, 2), 10 * 12 + 11, id="sncf_fevrier_2008"),
    # Le règlement de la RATP perd sa condition d'âge le 1er juillet 2008.
    pytest.param(BUREAUX, (1991, 2), (2008, 2), 11 * 12 + 6, id="ratp_fevrier_2008"),
    # Admis à dix-sept ans depuis le 1er juillet 2008 : affilié ce jour-là.
    pytest.param(CHEMINOT, (1991, 9), (2008, 9), 11 * 12 + 4, id="sncf_septembre_2008"),
    pytest.param(BUREAUX, (1991, 9), (2008, 9), 11 * 12 + 4, id="ratp_septembre_2008"),
])
def test_ses_services_partent_du_mois_de_l_affiliation(simulateur, statut, naissance, admission,
                                                       mois):
    """Salarié du privé depuis janvier 1997, ou depuis janvier 2020 pour les plus jeunes."""
    ne_en_1955 = naissance[0] == 1955
    carriere = _carriere(simulateur, naissance, (statut, admission),
                         (PRIVE, (1997, 1) if ne_en_1955 else (2020, 1)),
                         depart=(2017, 7) if ne_en_1955 else (2056, 1))
    assert duree_de_service(carriere, [statut]) * 12 == pytest.approx(mois)
    assert date_entree(carriere, statut) == DateMois(*admission)


def test_l_annee_de_ses_dix_huit_ans_se_partage_au_mois(simulateur):
    """Né en juillet 1955, admis à dix-sept ans, parti à cinquante-cinq en juillet 2010 : à la
    SNCF, trente-sept ans, 148 trimestres ; au régime général, ses six mois de 1972 et ses six
    mois de 1973, au salaire moyen, en valident quatre chaque année (R. 351-9)."""
    pensions = _pensions(simulateur, (1955, 7), (CHEMINOT, (1972, 7)), depart=(2010, 7))
    assert _trimestres(pensions["sncf"]) == 37 * 4
    assert _trimestres(pensions["regime_general"]) == 2 * 4


def test_la_date_d_admission_reste_la_sienne(simulateur):
    """Admis en juin 2008, à dix-sept ans, affilié à dix-huit, en février 2009 : son admission,
    « prononcée avant le 1er janvier 2009 », lui garde la bonification de conduite (décret
    n° 2008-47, article 1er, 7°). Conducteur de février 2012 à janvier 2032 : vingt-trois ans
    de services, quatre-vingt-douze trimestres, et un pour chacune des dix-sept années de
    conduite au-delà de la troisième."""
    pensions = _pensions(simulateur, (1991, 2), (CHEMINOT, (2008, 6)), (CONDUCTEUR, (2012, 2)),
                         (PRIVE, (2032, 2)), depart=(2056, 1))
    assert _trimestres(pensions["sncf"]) == 92 + 17


def test_le_minimum_de_la_sncf_compte_ses_annees_depuis_dix_huit_ans(simulateur):
    """Né en janvier 1955, admis à seize ans, à 30 % du salaire moyen, salarié du privé depuis
    1997, parti en février 2010 : de 1973 à 1996, vingt-quatre ans de services, quand le
    minimum de pension en demande vingt-cinq."""
    pension = _pensions(simulateur, (1955, 1), (CHEMINOT, (1971, 1)), (PRIVE, (1997, 1)),
                        depart=(2010, 2), niveau=0.3)["sncf"]
    assert _trimestres(pension) == 96
    assert "minimum de pension" not in pension.detail


@pytest.mark.parametrize("statut, naissance, debut, dite, raison", [
    pytest.param(CHEMINOT, "1955", "16", "SNCF : de janvier 1971 à décembre 1972",
                 "au régime de la SNCF qu'à 18 ans.", id="sncf"),
    pytest.param(BUREAUX, "1955", "17", "RATP : de janvier 1972 à décembre 1972",
                 "au régime de la RATP qu'à 18 ans, au plus tard en juillet 2008.", id="ratp"),
    # Dix-huit ans en février 2009 : affilié avant, le 1er juillet 2008.
    pytest.param(BUREAUX, "1991-02-01", "2008-02", "RATP : de février 2008 à juin 2008",
                 "au régime de la RATP qu'à 18 ans, au plus tard en juillet 2008.",
                 id="ratp_fevrier_2008"),
    pytest.param(CHEMINOT, "1955", "18", None, None, id="sncf_a_dix_huit_ans"),
])
def test_les_resultats_disent_ou_vont_ses_premieres_annees(statut, naissance, debut, dite,
                                                           raison):
    corps = rendre("/simuler", {"naissance": naissance, "statut": statut, "debut": debut,
                                "metier2_statut": PRIVE, "metier2_debut": "42",
                                "liquidation": "62"})[1]
    notes = [re.sub(r"<[^>]+>", "", note)
             for note in re.findall(r'<div class="note">(.*?)</div>', corps, re.S)]
    trouvees = [note for note in notes if "vous cotisiez au régime général" in note]
    assert [note.startswith(dite) and raison in note for note in trouvees] == (
        [True] if dite else [])
