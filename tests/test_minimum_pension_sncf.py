"""Le minimum de pension de l'agent de la SNCF (action 138, étape 9).

« Lorsqu'il est procédé à la liquidation de la pension d'ancienneté, le
montant de celle-ci ne peut être inférieur à un montant minimal défini au IV »
(décret n° 2008-639, article 15, I, du 1er juillet 2008) ; aux pensions prenant
effet depuis le 1er janvier 2017 (décret n° 2011-291, article 18, II),
seulement « si le nombre de trimestres de durée d'assurance [...] est égal au
nombre de trimestres nécessaire pour obtenir le pourcentage maximum » ou si
« l'intéressé a atteint l'âge auquel s'annule le coefficient de minoration »,
sauf à l'agent qui avait atteint avant cette date l'âge de liquidation de
l'article 1er de 2008, qui garde l'article 15 d'avant. Le minimum : 3 379,38 €
par trimestre au 1er décembre 2008, 1 215,64 € par mois au 1er octobre 2014
(IV), revalorisés comme les pensions de l'État (article 30).

La pension d'ancienneté est celle de l'agent qui compte vingt-cinq années de
services valables pour la retraite (article 1er, rédaction de 2008), vingt-sept
depuis 2017, abaissées à vingt-cinq ans et quatre mois de plus par année pour
qui les atteint de 2017 à 2021 (article 37-1, I, 3°) ; en deçà, la pension
proportionnelle (article 3), sans minimum.

L'agent, né le 15 janvier, part le 1er du mois qui suit son anniversaire. Il
conduit les trains, sauf quand le test dit autre chose : l'article 1er de 2008 lui
ouvre le droit à cinquante ans, aux autres agents à cinquante-cinq.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.calendrier import DateMois

import facade
from facade import Carriere, Simulateur, commun

RACINE = Path(__file__).resolve().parents[1]

#: Le minimum de l'article 15, IV, par an : 3 379,38 € par trimestre au
#: 1er décembre 2008, 1 215,64 € par mois au 1er octobre 2014.
MINIMUM_2008 = 3379.38 * 4
MINIMUM_2014 = 1215.64 * 12
#: Revalorisé « du taux et à la date prévus pour les fonctionnaires de l'Etat »
#: (article 30) : ceux de L. 161-23-1, 1 % au 1er avril 2009 ; 0,1 % au
#: 1er octobre 2015, 0,8 % au 1er octobre 2017, 0,3 % au 1er janvier 2019, 1 %
#: en 2020 (le taux des pensions de 2 000 € par mois au plus), 0,4 % en 2021,
#: 1,1 % et 4 % en 2022, 0,8 % en 2023, 5,3 % en 2024.
MINIMUM_FEVRIER_2010 = MINIMUM_2008 * 1.01
MINIMUM_FEVRIER_2017 = MINIMUM_2014 * 1.001
MINIMUM_FEVRIER_2019 = MINIMUM_FEVRIER_2017 * 1.008 * 1.003
MINIMUM_FEVRIER_2022 = MINIMUM_FEVRIER_2019 * 1.01 * 1.004 * 1.011
MINIMUM_FEVRIER_2023 = MINIMUM_FEVRIER_2022 * 1.04 * 1.008
MINIMUM_FEVRIER_2024 = MINIMUM_FEVRIER_2023 * 1.053
#: Le dernier paru : 2,2 % en 2025, 0,9 % en 2026.
MINIMUM_2026 = MINIMUM_FEVRIER_2024 * 1.022 * 1.009


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _liquider(simulateur: Simulateur, naissance: int, liquidation: float,
              metiers: list[Metier], enfants: int = 0, sexe: str = "H", **options):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe=sexe,
        metiers=metiers, age_liquidation=liquidation, macro=simulateur.macro,
        nombre_enfants=enfants, **options)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    minimum = next((a for a in resultat.avantages_appliques
                    if a.code == "minimum_pension_sncf"), None)
    return (carriere, resultat, {p.regime: p for p in resultat.pensions_par_regime},
            minimum)


def _agent(debut: float, salaire: float = 0.3,
           statut: str = "agent_sncf_conduite") -> list[Metier]:
    return [Metier(affiliation=statut, age_debut=debut, niveau_salaire=salaire)]


def test_la_pension_d_anciennete_est_portee_au_minimum(simulateur):
    """Trente-cinq ans de services au tiers du salaire moyen, liquidés à
    cinquante-cinq ans en février 2010 : la pension d'ancienneté est portée au
    minimum, 3 379,38 € par trimestre revalorisés de 1 % au 1er avril 2009."""
    carriere, _, pensions, minimum = _liquider(simulateur, 1955, 55.0, _agent(20.0))
    assert commun.date_d_effet(carriere) == "2010-02-01"
    pension = pensions["sncf"]
    assert pension.montant == pytest.approx(MINIMUM_FEVRIER_2010, abs=0.01)
    assert minimum is not None and minimum.libelle == "Minimum de pension de la SNCF"
    assert 0 < minimum.montant < MINIMUM_FEVRIER_2010
    assert pension.detail.endswith(f", porté au minimum de pension par + "
                                   f"{minimum.montant:,.2f} €")


def test_le_minimum_d_un_depart_a_venir_suit_les_prix(simulateur):
    """L'article 30 ne s'arrête pas en 2026 : né en 1978, l'agent à 30 % du salaire moyen
    part en février 2040 au minimum de 2026, mené par les prix des années 2026 à 2039,
    comme les pensions de l'État. Il était resté à son montant de 2026."""
    _, _, pensions, _ = _liquider(simulateur, 1978, 62.0, _agent(20.0))
    assert pensions["sncf"].montant == pytest.approx(
        MINIMUM_2026 * simulateur.macro.coefficient_prix(2025, 2039), rel=1e-6)


def test_la_pension_proportionnelle_n_a_pas_de_minimum(simulateur):
    """Vingt-trois ans de services hors de la conduite, sous les vingt-cinq de la
    pension d'ancienneté : la pension proportionnelle de l'article 3 reste ce
    qu'elle est."""
    carriere, _, pensions, minimum = _liquider(
        simulateur, 1955, 55.0, _agent(32.0, statut="agent_sncf"))
    assert facade.duree_de_service(carriere, ["agent_sncf"]) < 25
    assert minimum is None
    assert 0 < pensions["sncf"].montant < MINIMUM_FEVRIER_2010


@pytest.mark.parametrize("debut, porte", [
    # Vingt et un ans et un mois de conduite, et dix-huit trimestres : vingt-cinq ans et demi.
    (34.0, True),
    # Vingt ans et un mois, et dix-sept trimestres : vingt-quatre ans et un trimestre.
    (35.0, False),
])
def test_les_annees_ajoutees_a_la_conduite_font_la_pension_d_anciennete(simulateur, debut, porte):
    """La bonification du conducteur « s'ajoute aux services définis à l'article 7 » (article 9), ceux
    « pour la détermination du droit » : la caisse demande « au moins 25 ans de services valables pour
    la retraite (y compris bonifications de traction) » (note au Conseil d'orientation des retraites,
    mai 2016, p. 14)."""
    carriere, _, pensions, minimum = _liquider(simulateur, 1955, 55.0, _agent(debut))
    assert facade.duree_de_service(carriere, ["agent_sncf_conduite"]) == pytest.approx(
        55.0 - debut + 1 / 12)
    assert (minimum is not None) == porte
    assert (pensions["sncf"].montant >= MINIMUM_FEVRIER_2010 - 0.01) == porte


@pytest.mark.parametrize("debut, statut, options, porte", [
    # Vingt et un ans et un mois de conduite, dont une année de maladie, qui n'est pas bonifiée :
    # dix-sept trimestres de plus, vingt-cinq ans et quatre mois.
    (34.0, "agent_sncf_conduite", {"interruptions": {2000: "maladie"}}, True),
    # Hors de la conduite, vingt-cinq ans et un mois, congé de maternité ou mi-temps compris.
    (30.0, "agent_sncf", {"interruptions": {2000: "maternite"}, "enfants": 1, "sexe": "F",
                          "naissances_enfants": ("2000-03-05",)}, True),
    (30.0, "agent_sncf", {"temps_partiel": dict.fromkeys(range(1990, 2000), 0.5)}, True),
    # Vingt-quatre ans et un mois, et l'année d'appel d'avant l'entrée ; un an de moins ne suffit pas.
    (31.0, "agent_sncf", {"interruptions": {1976: "service_militaire"}}, True),
    (32.0, "agent_sncf", {"interruptions": {1976: "service_militaire"}}, False),
    # Le congé parental, un an par enfant né avant juillet 2008 : deux ans de congé en retirent un.
    (30.0, "agent_sncf", {"interruptions": {2000: "education_enfant"}, "enfants": 1, "sexe": "F",
                          "naissances_enfants": ("1999-12-05",)}, True),
    (30.0, "agent_sncf", {"interruptions": {2000: "education_enfant", 2001: "education_enfant"},
                          "enfants": 1, "sexe": "F", "naissances_enfants": ("1999-12-05",)}, False),
])
def test_la_pension_d_anciennete_compte_les_conges_et_le_service_national(
        simulateur, debut, statut, options, porte):
    """« La durée de service à prendre en compte pour la détermination du droit […] est la durée de
    l'affiliation », « augmentée » du service national ; le temps partiel, « à raison de la totalité de
    [sa] durée » ; le congé parental, « un an par enfant » né avant juillet 2008 (article 7, I, II, IV
    et V). Né en 1955, l'agent part en février 2010 ; il était salarié avant."""
    metiers = [Metier(affiliation="salarie_prive_non_cadre", age_debut=20.0, niveau_salaire=0.3),
               *_agent(debut, statut=statut)]
    _, _, pensions, minimum = _liquider(simulateur, 1955, 55.0, metiers, **options)
    assert (minimum is not None) == porte
    assert (pensions["sncf"].montant >= MINIMUM_FEVRIER_2010 - 0.01) == porte


@pytest.mark.parametrize("debut, porte", [(34.0, True), (34.25, False)])
def test_les_vingt_cinq_ans_atteints_en_2021_comptent_ces_annees(simulateur, debut, porte):
    """Né en 1967, le conducteur part en février 2023, à cinquante-six ans. Entré en janvier 2001, il
    compte vingt-cinq ans avec sa bonification en 2021 : la pension d'ancienneté lui demande vingt-six
    ans et huit mois, et il a vingt-deux ans et un mois, et quatre ans et neuf mois de plus. Entré en
    avril, il a vingt et un ans et dix mois, et quatre ans et huit mois."""
    carriere, _, pensions, minimum = _liquider(simulateur, 1967, 56.0, _agent(debut))
    assert facade.duree_de_service(carriere, ["agent_sncf_conduite"]) == pytest.approx(
        56.0 - debut + 1 / 12)
    assert (minimum is not None) == porte
    assert (pensions["sncf"].montant >= MINIMUM_FEVRIER_2023 - 0.01) == porte


def test_avant_le_1er_juillet_2008_aucun_minimum_n_est_lu(simulateur):
    """Le règlement de retraites d'avant le décret de 2008, que l'index ne porte
    pas : aucun montant du minimum n'est lu, et le modèle n'en sert pas."""
    carriere, _, pensions, minimum = _liquider(simulateur, 1952, 55.0, _agent(20.0))
    assert commun.date_d_effet(carriere) == "2007-02-01"
    assert minimum is None
    assert pensions["sncf"].montant < MINIMUM_2008


def test_depuis_2017_la_pension_decotee_n_a_pas_de_minimum(simulateur):
    """Né en 1968, l'agent n'a ses cinquante ans qu'en 2018 : parti à cinquante
    et un ans en février 2019, avec trente et un ans de services, sous la durée
    requise et sous l'âge d'annulation de la décote, il n'a pas de minimum."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1968, 51.0, _agent(20.0))
    assert commun.date_d_effet(carriere) == "2019-02-01"
    assert resultat.taux_liquidation < 0.75
    assert minimum is None
    assert pensions["sncf"].montant < MINIMUM_FEVRIER_2019


def test_depuis_2017_l_age_d_annulation_de_la_decote_ouvre_le_minimum(simulateur):
    """Le même agent parti à cinquante-six ans, en février 2024, au-delà de l'âge
    d'annulation de la décote : sa pension est portée au minimum."""
    carriere, _, pensions, minimum = _liquider(simulateur, 1968, 56.0, _agent(20.0))
    assert commun.date_d_effet(carriere) == "2024-02-01"
    assert minimum is not None
    assert pensions["sncf"].montant == pytest.approx(MINIMUM_FEVRIER_2024, abs=0.01)


def test_l_agent_qui_avait_l_age_avant_2017_garde_le_minimum_sans_le_taux_plein(
        simulateur):
    """Né en 1966, l'agent a eu cinquante ans en janvier 2016, avant le
    1er janvier 2017 : parti décoté à cinquante et un ans en février 2017, il
    garde l'article 15 d'avant 2011, et le minimum sans le taux plein (décret
    n° 2011-291, article 18, II)."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1966, 51.0, _agent(20.0))
    assert commun.date_d_effet(carriere) == "2017-02-01"
    assert resultat.taux_liquidation < 0.75
    assert minimum is not None
    assert pensions["sncf"].montant == pytest.approx(MINIMUM_FEVRIER_2017, abs=0.01)


@pytest.mark.parametrize("naissance, liquidation, metiers, garde", [
    # Cinquante-cinq ans en janvier 2016, et parti à cinquante-six ans : l'article 15 d'avant 2011.
    (1961, 56.0, [(20.0, "agent_sncf")], True),
    # Cinquante-cinq ans en janvier 2019 : les cinquante ans qu'il a eus en 2014 n'étaient pas son âge.
    (1964, 56.0, [(20.0, "agent_sncf")], False),
    # Seize années de conduite, puis les bureaux : l'âge de la conduite, cinquante ans en janvier 2016.
    (1966, 51.0, [(20.0, "agent_sncf_conduite"), (36.0, "agent_sncf")], True),
    # Quatorze années de conduite : l'âge des autres agents, cinquante-cinq ans.
    (1964, 56.0, [(20.0, "agent_sncf_conduite"), (34.0, "agent_sncf")], False),
])
def test_l_age_d_avant_2011_est_celui_de_l_emploi(simulateur, naissance, liquidation, metiers,
                                                  garde):
    """« Les agents qui ont atteint, avant cette date, l'âge de liquidation qui leur était applicable en
    vertu du I de l'article 1er du décret du 30 juin 2008 [...], dans sa rédaction antérieure » (décret
    n° 2011-291, article 18, II) : cinquante ans à qui conduit ou a conduit quinze ans, cinquante-cinq
    « dans tous les autres cas ». Celui qui les a eus depuis 2017, et part décoté, n'a pas de minimum."""
    _, resultat, pensions, minimum = _liquider(simulateur, naissance, liquidation, [
        Metier(affiliation=statut, age_debut=debut, niveau_salaire=0.3) for debut, statut in metiers])
    assert resultat.taux_liquidation < 0.75
    assert (minimum is not None) == garde
    assert (pensions["sncf"].montant < MINIMUM_FEVRIER_2017) == (not garde)


@pytest.mark.parametrize("prive_depuis, porte", [
    # La SNCF jusqu'en 2020 : vingt-six ans et six mois de services.
    (58.0 + 7 / 12, True),
    # La SNCF jusqu'en 2019 : vingt-cinq ans et six mois.
    (58.0 + 5 / 12, False),
])
def test_vingt_cinq_ans_atteints_en_2019_demandent_vingt_six_ans(simulateur, prive_depuis,
                                                                 porte):
    """Entré en juillet 1994, l'agent, qui ne conduit pas, a vingt-cinq ans de
    services en juin 2019 : la durée de vingt-sept ans de la pension d'ancienneté
    est « abaissée [...] à vingt-six ans pour les agents qui atteignent la durée de
    services de vingt-cinq ans [...] en 2019 » (article 37-1, I, 3°). Il quitte la
    SNCF pour le privé, et liquide à soixante et un ans, en février 2023, au-delà
    de l'âge d'annulation de la décote : vingt-six ans et un mois de services
    ouvrent le minimum, vingt-cinq ans et onze mois non."""
    metiers = [Metier(affiliation="agent_sncf", age_debut=32.5, niveau_salaire=0.3),
               Metier(affiliation="salarie_prive_non_cadre", age_debut=prive_depuis,
                      niveau_salaire=0.3)]
    carriere, _, pensions, minimum = _liquider(simulateur, 1962, 61.0, metiers)
    assert commun.date_d_effet(carriere) == "2023-02-01"
    assert facade.date_de_service(carriere, ["agent_sncf"], 25.0) == DateMois(2019, 6)
    assert facade.duree_de_service(carriere, ["agent_sncf"]) == pytest.approx(
        26 + 1 / 12 if porte else 25 + 11 / 12)
    assert (minimum is not None) == porte
    if porte:
        assert pensions["sncf"].montant == pytest.approx(MINIMUM_FEVRIER_2023, abs=0.01)
    else:
        assert pensions["sncf"].montant < MINIMUM_FEVRIER_2023


INVALIDE = {"naissances_enfants": ("2012-03-05",),
            "enfants_invalides": [{"enfant": 1, "depuis": None}]}


@pytest.mark.parametrize("naissance, debut, liquidation, enfants, options, porte", [
    # Vingt-cinq ans de services en 2019 : vingt-six ans demandés, et vingt-sept faits en 2022.
    (1975, 19.0, 47.0, 1, INVALIDE, True),
    # Vingt-cinq ans et un mois, sur les vingt-six ans et huit mois de qui les a en 2021 : une pension
    # proportionnelle.
    (1975, 22.0, 47.0, 1, INVALIDE, False),
    # La mère de trois enfants : l'article 3, II, ne la nomme plus depuis 2011.
    (1975, 19.0, 47.0, 3, {"naissances_enfants": ("1999-03-05", "2001-03-05", "2005-03-05")}, False),
    # Avant 2017, la pension que l'article 3, II, ouvre est « proportionnelle », sans minimum.
    (1968, 19.0, 47.0, 1, INVALIDE, False),
    (1963, 19.0, 47.0, 3, {"naissances_enfants": ("1989-03-05", "1991-03-05", "1995-03-05")}, False),
])
def test_le_parent_d_un_enfant_invalide_a_le_minimum_avant_l_age_et_sans_le_taux_plein(
        simulateur, naissance, debut, liquidation, enfants, options, porte):
    """« Ou si la liquidation intervient pour les motifs prévus au II de l'article 3 » (article 15, I,
    des pensions prenant effet depuis 2017) : l'enfant invalide à 80 %. Le minimum reste celui de « la
    pension d'ancienneté », qui veut ses années de services ; la mère ne conduit pas, et rien ne
    s'ajoute aux siennes."""
    carriere, resultat, pensions, minimum = _liquider(
        simulateur, naissance, liquidation, _agent(debut, statut="agent_sncf"), enfants, sexe="F",
        **options)
    assert commun.date_d_effet(carriere) == f"{naissance + 47}-02-01"
    assert (minimum is not None) == porte
    if porte:
        assert resultat.taux_liquidation < 0.75
        assert pensions["sncf"].montant == pytest.approx(MINIMUM_FEVRIER_2022, abs=0.01)


@pytest.mark.parametrize("naissance, debut, liquidation, enfant, decote", [
    # Cinquante et un ans et huit mois en septembre 2022. Le droit de l'enfant, de mars 2013, compte sa
    # décote jusqu'à cinquante-trois ans et huit mois : trois trimestres.
    (1971, 19.0, 53.0, "2012-03-05", True),
    # Cinquante-deux ans en janvier 2024. Le droit de l'enfant, de janvier 2007, n'a pas de décote.
    (1972, 20.0, 52.0, "2002-03-05", False),
])
def test_ce_minimum_ne_se_perd_pas_a_l_age_de_la_conduite(
        simulateur, naissance, debut, liquidation, enfant, decote):
    """L'article 3, II, n'écrit aucun âge au-delà duquel l'enfant invalide cesserait d'ouvrir le droit :
    sa mère « [est admise] au bénéfice immédiat d'une pension » à tout âge, et l'article 15, I, porte au
    minimum celle qu'elle liquide « pour [ce] motif », même après l'âge de l'article 1er."""
    carriere, resultat, pensions, minimum = _liquider(
        simulateur, naissance, liquidation, _agent(debut), 1, sexe="F",
        naissances_enfants=(enfant,), enfants_invalides=[{"enfant": 1, "depuis": None}])
    assert commun.date_d_effet(carriere) == "2024-02-01"
    assert (resultat.taux_liquidation < 0.75) == decote
    assert minimum is not None
    assert pensions["sncf"].montant == pytest.approx(MINIMUM_FEVRIER_2024, abs=0.01)


def test_la_majoration_pour_enfants_se_calcule_sur_le_minimum(simulateur):
    """« Les pensionnés ayant élevé trois enfants [...] bénéficient d'une
    majoration de 10 % de leur pension » (article 16) : de la pension portée au
    minimum, tant que le salaire de l'agent la dépasse d'un dixième."""
    _, resultat, _, minimum = _liquider(
        simulateur, 1955, 55.0, _agent(20.0, salaire=0.45), enfants=3)
    assert minimum is not None
    majoration = next(a for a in resultat.avantages_appliques
                      if a.code == "majoration_enfants")
    assert dict(majoration.par_regime)["sncf"] == pytest.approx(
        0.10 * MINIMUM_FEVRIER_2010, abs=0.01)


def test_le_minimum_au_dela_du_salaire_n_est_pas_majore(simulateur):
    """La majoration « ne peut, en s'ajoutant à la pension, porter le montant de
    celle-ci au-delà de la rémunération servant de base au calcul de la pension »
    (article 16) : le minimum passe déjà le salaire de l'agent payé au tiers du
    salaire moyen, et ses trois enfants n'y ajoutent rien."""
    _, resultat, pensions, minimum = _liquider(
        simulateur, 1955, 55.0, _agent(20.0), enfants=3)
    assert minimum is not None
    assert pensions["sncf"].montant == pytest.approx(MINIMUM_FEVRIER_2010, abs=0.01)
    assert not [a for a in resultat.avantages_appliques if a.code == "majoration_enfants"]


#: Les mêmes carrières, au formulaire : l'agent présumé né le 15 du mois.
REQUETE = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "debut": "20", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "interruptions": "", "liquidation": "55", "naissance": "1955", "naissance_mois": "1",
    "primes": "0", "profil": "plat", "projection": "cor_reference", "salaire": "0.3",
    "sexe": "H", "statut": "agent_sncf_conduite", "stock": "prix", "table": "unisexe",
}
CAS = [
    {},
    # Vingt ans de conduite, qui en ajoutent quatre et un trimestre : sous vingt-cinq.
    {"debut": "35"},
    {"naissance": "1952"},
    {"naissance": "1968", "liquidation": "51"},
    {"naissance": "1968", "liquidation": "56"},
    {"naissance": "1966", "liquidation": "51"},
    {"enfants": "3"},
    # Vingt-cinq ans de services atteints en 2019, les années ajoutées comprises, puis le
    # privé après vingt et un ans et demi de conduite, qui en font vingt-six et un mois et demi ;
    # après vingt et un ans et trois mois, qui n'en font pas vingt-six.
    {"naissance": "1967", "liquidation": "56", "debut": "32",
     "metier2_debut": "53", "metier2_debut_mois": "6",
     "metier2_statut": "salarie_prive_non_cadre", "metier2_salaire": "0.3"},
    {"naissance": "1967", "liquidation": "56", "debut": "32",
     "metier2_debut": "53", "metier2_debut_mois": "3",
     "metier2_statut": "salarie_prive_non_cadre", "metier2_salaire": "0.3"},
    # La réversion de la pension portée au minimum, au journal du décès.
    {"conjoint": "1957", "mariage": "1980-06", "deces": "2023-05"},
]


def test_la_reversion_d_une_pension_portee_au_minimum_en_garde_54_pour_cent():
    """« Lorsque la pension de l'agent a été portée au montant du minimum de
    pension prévu à l'article 15, la pension de réversion est portée à [...]
    54 % de ce montant » (article 18). L'agent parti en février 2010 meurt en
    mai 2023 : sa réversion est 54 % du minimum de 2023, quand même sa pension,
    revalorisée comme les pensions depuis 2010, reste 0,3 % sous le minimum que
    le décret de 2015 écrit au 1er octobre 2014."""
    from outils_pont import Saisies

    sortie = Saisies(Simulateur).simuler({
        **REQUETE, "conjoint": "1957", "mariage": "1980-06", "deces": "2023-05",
    }).dictionnaire()["reversion"]
    ligne, = [ligne for ligne in sortie["regimes"] if ligne["regime"] == "sncf"]
    assert ligne["base"] < MINIMUM_FEVRIER_2023
    assert (ligne["motif"], ligne["montant"]) == (
        "minimum", pytest.approx(0.54 * MINIMUM_FEVRIER_2023, abs=0.01))


def test_les_deux_moteurs_servent_le_meme_minimum_de_pension():
    """Chaque étape de la liquidation écrit la même donnée en Python et en
    JavaScript, le minimum de pension de la SNCF compris."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    from outils_sorties import sortie_figee

    requetes = [{**REQUETE, **cas} for cas in CAS]
    obtenus = sortie_figee("comparer-liquidation.mjs", requetes)
    assert not any("erreur" in obtenu for obtenu in obtenus), obtenus
    portees = [rang for rang, obtenu in enumerate(obtenus)
               if "porté au minimum de pension" in json.dumps(obtenu, ensure_ascii=False)]
    assert portees == [0, 4, 5, 6, 7, 9], portees
    reversion = json.dumps(obtenus[9], ensure_ascii=False)
    assert '"motif": "minimum"' in reversion, "la réversion n'est pas portée au minimum"
