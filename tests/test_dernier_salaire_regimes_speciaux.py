"""Le dernier salaire des régimes spéciaux, le jour du départ (action 193).

L'électricien, le cheminot ou l'agent de la RATP part sur le salaire de ses six derniers mois. Son règlement
ne le revalorise que « lorsque la liquidation de la pension n'est pas concomitante à la cessation définitive
de l'activité » : « pendant la période comprise entre la date de cette cessation et la date d'effet de la
pension », comme les pensions (annexe 3 au statut national du personnel des industries électriques et
gazières, article 18, LEGIARTI000019226006 ; décrets n° 2008-639, SNCF, article 14, et n° 2008-637, RATP,
article 22). Parti un 1er janvier, au lendemain de son dernier jour, il a donc le salaire de décembre.

L'Opéra et la Comédie-Française ont une autre règle : la moyenne des six derniers mois, dont les rémunérations sont
« revalorisées […] pour la période séparant la date de leur échéance de celle de la liquidation de la pension »
(décret n° 68-382, article 15, LEGIARTI000019138606 ; décret n° 68-960, article 13, LEGIARTI000019122587).

La pension qui commence le jour d'une hausse ne la reçoit pas : l'instruction que le ministère adresse chaque
année aux caisses, dont celles de la SNCF, de la RATP, des industries électriques et gazières, de l'Opéra, de
la Comédie-Française, de la Banque de France et des marins, ne revalorise que les pensions « liquidées avec
entrée en jouissance antérieure au 1er janvier 2023 » (n° DSS/SD3A/2022/280 du 23 décembre 2022). Une
exception : le 1er juillet 2022, la loi revalorise « les montants des prestations » sans rien demander de tel
(n° 2022-1158, article 9).

L'agent, né un 15, part le 1er du mois qui suit son anniversaire. Son salaire de l'année est celui que sa
carrière porte ; les hausses sont celles des circulaires de la Cnav.
"""

from __future__ import annotations

import csv
import re
from math import prod
from typing import Any, NamedTuple

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import Metier

import facade
from facade import Carriere, Simulateur

#: L'emploi de chaque régime spécial à dernier salaire, et son régime.
EMPLOIS = {
    "agent_ieg": "ieg", "agent_sncf": "sncf", "agent_ratp_sedentaire": "ratp",
    "agent_banque_de_france": "banque_de_france", "agent_seita": "seita",
    "agent_port_strasbourg": "port_strasbourg",
}
#: Les deux qui revalorisent chacun des six derniers salaires jusqu'à la pension.
THEATRES = {"personnel_opera": "opera_de_paris", "personnel_comedie_francaise": "comedie_francaise"}
#: Les hausses des pensions depuis 2007 : la date, et le coefficient d'une pension de 2 000 euros au plus. Celle
#: d'avril 2009, qui dépend du régime, est à part.
HAUSSES = {
    "2007-01": 1.018, "2008-01": 1.011, "2008-09": 1.008, "2010-04": 1.009, "2011-04": 1.021, "2012-04": 1.021,
    "2013-04": 1.013, "2015-10": 1.001, "2017-10": 1.008, "2019-01": 1.003, "2020-01": 1.01, "2021-01": 1.004,
    "2022-01": 1.011, "2022-07": 1.04, "2023-01": 1.008, "2024-01": 1.053, "2025-01": 1.022, "2026-01": 1.009,
}
#: Le détail d'une pension arrondit son salaire au centime.
AU_CENTIME = 0.006


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


class Depart(NamedTuple):
    """La carrière, son résultat, la pension du régime, le salaire annuel dont elle se calcule, et le dernier que
    l'agent a touché, à l'année pleine."""

    carriere: Carriere
    resultat: Any
    pension: Any
    salaire: float
    dernier: float


def _hausses(apres: str, jusqua: str) -> float:
    """Le produit des hausses venues après le mois ``apres``, jusqu'au mois ``jusqua`` compris."""
    return prod(taux for mois, taux in HAUSSES.items() if apres < mois <= jusqua)


def _du_jour(effet: str) -> float:
    """La hausse du jour ``effet`` que la pension servie prend elle-même : avant 2009, et le 1er juillet 2022."""
    return HAUSSES.get(effet, 1.0) if effet < "2009" or effet == "2022-07" else 1.0


def _partir(simulateur: Simulateur, emploi: str, effet: str, *, sorti: str | None = None, debut: float = 18.0,
            niveau: float = 1.0, apres: str = "sans_activite", revenu: str | None = None,
            sans_travail: dict[int, str] | None = None, enfants: tuple[int, ...] = ()) -> Depart:
    """L'agent part au 1er du mois ``effet`` (AAAA-MM), à soixante-deux ans, cinquante-cinq avant 2017 ; il a
    quitté son emploi à la fin du mois ``sorti``, ou la veille du départ, et y est ``revenu`` à la fin d'un autre.
    ``sans_travail`` : ce qu'il est, chaque année qu'il ne travaille pas."""
    annee, mois = (int(partie) for partie in effet.split("-"))
    age = 62 if annee >= 2017 else 55
    ne_en = 12 * (annee - age) + mois - 2
    metiers = [Metier(affiliation=emploi, age_debut=debut, niveau_salaire=niveau)]
    for affiliation, quand in ((apres, sorti), (emploi, revenu)):
        if quand is not None:
            fin_annee, fin_mois = (int(partie) for partie in quand.split("-"))
            metiers.append(Metier(affiliation, (12 * fin_annee + fin_mois - ne_en) / 12,
                                  niveau_salaire=0.0 if affiliation == "sans_activite" else niveau))
    carriere = Carriere.depuis_parcours(
        annee_naissance=ne_en // 12, mois_naissance=ne_en % 12 + 1, jour_naissance=15, sexe="H",
        metiers=metiers, age_liquidation=float(age), macro=simulateur.macro, interruptions=sans_travail,
        nombre_enfants=len(enfants), naissances_enfants=enfants)
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == (annee, mois)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == {
        **EMPLOIS, **THEATRES, "marin": "marins", "agent_cci_paris": "cci_paris",
        "salarie_regime_professionnel_integre": "regimes_professionnels_integres"}[emploi])
    assert pension.date_effet in (None, f"{effet}-01")
    lue = re.match(r"SR ([\d,]+\.\d\d) €", pension.detail)
    ligne = [ligne for ligne in carriere.lignes if ligne.cotise and ligne.affiliation == emploi][-1]
    return Depart(carriere, resultat, pension, float(lue[1].replace(",", "")) if lue else 0.0,
                  ligne.revenu / ligne.fraction_annee)


def _servie(simulateur: Simulateur, depart: Depart, annee: int) -> Any:
    """La pension du régime en décembre de ``annee`` : ce qu'elle vaut, et ce qu'elle a pris depuis le départ."""
    vivante = facade.faire_vivre(simulateur, depart.carriere, depart.resultat, annee)
    return next(r for r in vivante.regimes if r.regime == depart.pension.regime)


# -- le départ au lendemain du dernier jour ---------------------------------------------------------------------


@pytest.mark.parametrize("annee", [2012, 2019, 2022, 2023])
@pytest.mark.parametrize("emploi", EMPLOIS)
def test_partir_un_1er_janvier_garde_le_salaire_de_decembre(simulateur, emploi, annee):
    """Le 1er janvier 2022, un an de prix en plus du salaire de décembre 2021 faisait 5,2 %."""
    depart = _partir(simulateur, emploi, f"{annee}-01")
    assert depart.salaire == pytest.approx(depart.dernier, abs=AU_CENTIME)
    decembre = _partir(simulateur, emploi, f"{annee - 1}-12")
    assert depart.salaire == pytest.approx(decembre.salaire, abs=AU_CENTIME)


@pytest.mark.parametrize("effet", ["2012-04", "2017-10", "2019-01", "2022-01", "2023-01", "2024-01"])
@pytest.mark.parametrize("emploi", [*EMPLOIS, *THEATRES])
def test_la_pension_qui_commence_le_jour_d_une_hausse_ne_la_recoit_pas(simulateur, emploi, effet):
    """Seules la reçoivent les pensions « liquidées avec entrée en jouissance antérieure » à ce jour ; les
    hausses d'après viennent ensuite."""
    depart = _partir(simulateur, emploi, effet)
    annee = int(effet[:4])
    assert _servie(simulateur, depart, annee).coefficient == pytest.approx(
        _hausses(effet, f"{annee}-12"), rel=1e-12)


@pytest.mark.parametrize("emploi", [*EMPLOIS, *THEATRES])
def test_la_pension_du_mois_d_avant_la_recoit(simulateur, emploi):
    depart = _partir(simulateur, emploi, "2023-12")
    assert _servie(simulateur, depart, 2023).coefficient == pytest.approx(1.0, rel=1e-12)
    assert _servie(simulateur, depart, 2024).coefficient == pytest.approx(1.053, rel=1e-12)


@pytest.mark.parametrize("effet, en_2022", [("2022-06", 1.04), ("2022-07", 1.04), ("2022-08", 1.0)])
@pytest.mark.parametrize("emploi", ["agent_ieg", "agent_sncf", "agent_banque_de_france"])
def test_la_hausse_du_1er_juillet_2022_porte_les_pensions_de_ce_jour(simulateur, emploi, effet, en_2022):
    """« Les montants des prestations […] sont revalorisés, le 1er juillet 2022, par application d'un coefficient
    égal à 1,04 » (loi n° 2022-1158, article 9) ; les départs d'après n'ont rien."""
    depart = _partir(simulateur, emploi, effet)
    assert _servie(simulateur, depart, 2022).coefficient == pytest.approx(en_2022, rel=1e-12)
    assert depart.salaire == pytest.approx(depart.dernier, abs=AU_CENTIME)


@pytest.mark.parametrize("effet, dans_l_annee", [("2008-01", 1.011 * 1.008), ("2008-09", 1.008), ("2007-01", 1.018)])
@pytest.mark.parametrize("emploi", ["agent_ieg", "agent_sncf", "agent_ratp_sedentaire"])
def test_avant_2009_la_pension_suit_les_salaires_et_prend_la_hausse_du_jour(
        simulateur, emploi, effet, dans_l_annee):
    """Avant 2009, chaque règlement fait suivre à la pension les salaires des agents en activité, que le modèle
    remplace par la série du régime général : la hausse du jour du départ est celle du salaire de ce jour."""
    depart = _partir(simulateur, emploi, effet)
    assert depart.salaire == pytest.approx(depart.dernier, abs=AU_CENTIME)
    assert _servie(simulateur, depart, int(effet[:4])).coefficient == pytest.approx(dans_l_annee, rel=1e-12)


# -- la pension différée ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("sorti, effet", [
    ("2012-12", "2024-01"), ("2012-12", "2023-12"), ("2013-03", "2022-07"), ("2016-12", "2024-02"),
    ("2023-12", "2024-02"), ("2022-05", "2022-09"), ("2021-11", "2022-01"), ("2021-12", "2022-02"),
    ("2022-05", "2022-07"),
])
@pytest.mark.parametrize("emploi", EMPLOIS)
def test_la_pension_differee_se_calcule_sur_un_salaire_qui_a_suivi_les_pensions(
        simulateur, emploi, sorti, effet):
    """« Pendant la période comprise entre la date de cette cessation et la date d'effet de la pension », le
    1er janvier du départ compris, puisque la pension servie ne l'ajoute pas ; le 1er juillet 2022, elle
    l'ajoute."""
    depart = _partir(simulateur, emploi, effet, sorti=sorti)
    hausses = _hausses(sorti, effet) / _du_jour(effet)
    assert depart.salaire == pytest.approx(depart.dernier * hausses, abs=AU_CENTIME)


@pytest.mark.parametrize("apres", ["sans_activite", "salarie_prive_non_cadre"])
def test_ce_que_l_agent_fait_apres_sa_sortie_ne_change_pas_ce_salaire(simulateur, apres):
    depart = _partir(simulateur, "agent_sncf", "2024-01", sorti="2012-12", apres=apres)
    assert depart.salaire == pytest.approx(depart.dernier * _hausses("2012-12", "2024-01"), abs=AU_CENTIME)


@pytest.mark.parametrize("emploi, avril_2009", [
    ("agent_ieg", 1.004), ("agent_sncf", 1.004), ("agent_ratp_sedentaire", 1.004),
    ("agent_banque_de_france", 1.01), ("agent_seita", 1.01),
])
def test_le_1er_avril_2009_le_salaire_differe_prend_la_hausse_de_son_regime(simulateur, emploi, avril_2009):
    """« Est égal à 1,004 » pour cinq régimes, dont ces trois (arrêté du 30 avril 2009), 1,01 pour les autres."""
    depart = _partir(simulateur, emploi, "2010-03", sorti="2009-02")
    assert depart.salaire == pytest.approx(depart.dernier * avril_2009, abs=AU_CENTIME)


@pytest.mark.parametrize("effet", ["2023-12", "2024-01", "2024-02"])
def test_un_mois_de_plus_ne_change_pas_ce_que_touche_l_ancien_agent(simulateur, effet):
    """Sorti de la SNCF fin 2015, il touche en décembre 2024 le même taux du même salaire, qu'il parte avant ou
    après la hausse du 1er janvier."""
    depart = _partir(simulateur, "agent_sncf", effet, sorti="2015-12")
    depuis = _servie(simulateur, depart, 2024).coefficient
    assert depart.salaire * depuis == pytest.approx(depart.dernier * _hausses("2015-12", "2024-12"), abs=0.02)


# -- le congé qui finit la carrière -----------------------------------------------------------------------------


@pytest.mark.parametrize("effet, sorti, sans_travail", [
    ("2024-01", None, {2023: "maladie"}), ("2024-01", None, {2022: "maladie", 2023: "maternite"}),
    ("2024-06", None, {2023: "accident_travail", 2024: "maladie"}), ("2024-01", None, {2023: "education_enfant"}),
    # Il quitte l'entreprise au bout de son congé, et sa pension attend.
    ("2024-01", "2016-12", {2015: "maladie", 2016: "maladie"}),
])
@pytest.mark.parametrize("emploi", ["agent_ieg", "agent_sncf", "agent_ratp_sedentaire", *THEATRES])
def test_l_agent_en_conge_garde_son_poste(simulateur, emploi, effet, sorti, sans_travail):
    """La pension peut commencer « pendant un arrêt de travail consécutif à une longue maladie » (électriciens et
    gaziers, article 18) : l'agent en congé n'a pas cessé son activité, et sa pension n'attend pas. Son salaire est
    celui de son poste « au moment de la cessation », qui suit le salaire moyen. Malade toute l'année 2023, il avait
    les 5,3 % du 1er janvier 2024."""
    depart = _partir(simulateur, emploi, effet, sorti=sorti, sans_travail=sans_travail, enfants=(2022,))
    moyen = {annee: facade.salaire_moyen_annuel(simulateur.macro, annee) for annee in range(2014, 2025)}
    payee = min(sans_travail) - 1
    annee, mois = (int(partie) for partie in (sorti or effet).split("-"))
    dernier = 12 * annee + mois - (1 if sorti else 2)
    retenus = range(dernier - 5, dernier + 1) if emploi in THEATRES else [dernier]
    attendu = sum(
        depart.dernier * moyen[rang // 12] / moyen[payee]
        * (_hausses(f"{rang // 12}-{rang % 12 + 1:02}", effet) if sorti or emploi in THEATRES else 1.0)
        for rang in retenus) / len(retenus)
    assert depart.salaire == pytest.approx(attendu, abs=AU_CENTIME)


def test_l_invalide_a_cesse_son_activite(simulateur):
    """Mis en invalidité, l'électricien a cessé son activité : son salaire de 2015 suit les pensions."""
    depart = _partir(simulateur, "agent_ieg", "2024-01", sans_travail=dict.fromkeys(range(2016, 2024), "invalidite"))
    assert depart.salaire == pytest.approx(depart.dernier * _hausses("2015-12", "2024-01"), abs=AU_CENTIME)


# -- l'agent mort avant sa pension ------------------------------------------------------------------------------


def _mort(simulateur: Simulateur, emploi: str, deces: str, sortie: float | None,
          sans_travail: dict[int, str] | None = None, retour: float | None = None,
          naissance: int = 1970, debut: float = 20.0, niveau: float = 1.0) -> tuple[Carriere, float]:
    """L'agent, né un 15 janvier, meurt le jour ``deces`` avant sa pension ; il est passé dans le privé à l'âge
    ``sortie`` et a repris son emploi à l'âge ``retour``, ou travaillait encore. Sa carrière, et le salaire dont se
    calcule la pension que sa réversion lit."""
    apres = [] if sortie is None else [Metier("salarie_prive_non_cadre", sortie, 1.0)]
    apres += [] if retour is None else [Metier(emploi, retour, 1.0)]
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        metiers=[Metier(emploi, debut, niveau), *apres], age_liquidation=64.0, macro=simulateur.macro, deces=deces,
        interruptions=sans_travail,
        conjoint={"naissance": "1972-06-15", "sexe": "F", "mariage": "1995-06-14"})
    journal = facade.Echeancier(simulateur).parcourir(carriere)
    detail = next(composante["detail"] for entree in journal if entree.id.startswith("liquidation_deces")
                  for composante in entree.contenu.donnees()["composantes"]
                  if composante["regime"] == {**EMPLOIS, **THEATRES, "marin": "marins"}[emploi])
    return carriere, float(re.match(r"SR ([\d,]+\.\d\d) €", detail)[1].replace(",", ""))


@pytest.mark.parametrize("deces, jusqua", [
    ("2022-07-10", "2022-07"), ("2023-12-10", "2023-12"), ("2024-01-10", "2024-01")])
@pytest.mark.parametrize("emploi", ["agent_ieg", "agent_sncf", "agent_ratp_sedentaire"])
def test_l_ancien_agent_mort_avant_son_depart_a_le_meme_salaire(simulateur, emploi, deces, jusqua):
    """Sorti fin 2015, mort avant sa pension : celle qu'il « aurait » eue le jour de son décès, que sa réversion
    lit, se calcule sur un salaire que les pensions ont mené à ce jour, le 1er juillet 2022 compris : rien d'autre
    ne lui donnerait cette hausse."""
    carriere, salaire = _mort(simulateur, emploi, deces, 46.0)
    [dernier] = [ligne.revenu for ligne in carriere.lignes if ligne.annee == 2015]
    assert salaire == pytest.approx(dernier * _hausses("2015-12", jusqua), abs=AU_CENTIME)


@pytest.mark.parametrize("deces", ["2023-12-10", "2024-01-10", "2024-02-10"])
@pytest.mark.parametrize("emploi", ["agent_ieg", "agent_sncf", "agent_ratp_sedentaire"])
def test_l_agent_mort_en_service_n_attendait_rien(simulateur, emploi, deces):
    """Son dernier salaire, tel quel, même en janvier."""
    carriere, salaire = _mort(simulateur, emploi, deces, None)
    dernier = [ligne for ligne in carriere.lignes if ligne.cotise and ligne.annee <= int(deces[:4])][-1]
    assert salaire == pytest.approx(dernier.revenu / dernier.fraction_annee, abs=AU_CENTIME)


@pytest.mark.parametrize("deces", ["2023-12-10", "2024-01-01", "2024-01-10", "2024-02-10"])
@pytest.mark.parametrize("emploi", ["agent_ieg", "agent_sncf", "agent_ratp_sedentaire"])
def test_l_agent_mort_pendant_son_conge_non_plus(simulateur, emploi, deces):
    """Le salaire de son poste quand il meurt, comme à son collègue qui travaillait."""
    annee = int(deces[:4])
    carriere, salaire = _mort(simulateur, emploi, deces, None, dict.fromkeys((2022, 2023, 2024), "maladie"))
    [paye] = [ligne.revenu for ligne in carriere.lignes if ligne.annee == 2021]
    moyen = {an: facade.salaire_moyen_annuel(simulateur.macro, an) for an in (2021, annee)}
    assert salaire == pytest.approx(paye * moyen[annee] / moyen[2021], abs=AU_CENTIME)


# -- l'Opéra et la Comédie-Française -----------------------------------------------------------------------------


@pytest.mark.parametrize("effet, sorti", [
    # Le départ au lendemain du dernier jour : les six salaires sont d'avant la hausse, ou quelques-uns seulement.
    ("2022-01", None), ("2024-01", None), ("2024-02", None), ("2024-06", None), ("2024-07", None),
    ("2012-04", None), ("2022-07", None), ("2022-08", None), ("2022-12", None),
    ("2008-01", None), ("2008-03", None), ("2008-09", None), ("2008-12", None),
    # La pension différée.
    ("2024-01", "2012-12"), ("2022-07", "2013-03"),
])
@pytest.mark.parametrize("emploi", THEATRES)
def test_l_opera_et_la_comedie_francaise_revalorisent_chacun_des_six_derniers_salaires(
        simulateur, emploi, effet, sorti):
    """Le salaire de chaque mois prend les hausses venues de son échéance, à la fin du mois, au jour de la pension.
    Parti le 1er janvier 2024, l'agent a donc les 5,3 % de ce jour sur ses six salaires ; le 1er février, sur
    cinq."""
    depart = _partir(simulateur, emploi, effet, sorti=sorti)
    paies = {ligne.annee: ligne.revenu / ligne.fraction_annee for ligne in depart.carriere.lignes
             if ligne.cotise and ligne.affiliation == emploi}
    annee, mois = (int(partie) for partie in (sorti or effet).split("-"))
    dernier = 12 * annee + mois - (1 if sorti else 2)
    six = [(rang // 12, f"{rang // 12}-{rang % 12 + 1:02}") for rang in range(dernier - 5, dernier + 1)]
    attendu = sum(paies[an] * _hausses(echeance, effet) for an, echeance in six) / 6
    assert depart.salaire == pytest.approx(attendu / _du_jour(effet), abs=AU_CENTIME)


@pytest.mark.parametrize("emploi", THEATRES)
def test_la_moyenne_ne_compte_que_les_mois_passes_au_theatre(simulateur, emploi):
    """Revenu au théâtre en janvier 2024 et parti le 1er avril, il a la moyenne de ces trois mois."""
    depart = _partir(simulateur, emploi, "2024-04", sorti="2010-12", revenu="2023-12",
                     apres="salarie_prive_non_cadre")
    assert depart.carriere.lignes[-1].annee == 2024
    assert depart.salaire == pytest.approx(depart.dernier, abs=AU_CENTIME)


@pytest.mark.parametrize("emploi", THEATRES)
def test_mort_le_mois_de_son_retour_il_a_le_salaire_de_ce_mois(simulateur, emploi):
    """Aucun de ses six derniers mois n'est payé par le théâtre."""
    carriere, salaire = _mort(simulateur, emploi, "2024-01-20", 40.0, retour=54.0)
    [reprise] = [ligne for ligne in carriere.lignes if ligne.cotise and ligne.annee == 2024]
    assert salaire == pytest.approx(reprise.revenu / reprise.fraction_annee, abs=AU_CENTIME)


@pytest.mark.parametrize("deces, six", [
    # Le mois du décès ne compte pas : il n'est pas échu.
    ("2023-12-10", [(2023, f"2023-{mois:02}") for mois in range(6, 12)]),
    ("2024-01-10", [(2023, f"2023-{mois:02}") for mois in range(7, 13)]),
    ("2024-03-10", [(2023, f"2023-{mois:02}") for mois in range(9, 13)] + [(2024, "2024-01"), (2024, "2024-02")]),
])
@pytest.mark.parametrize("emploi", THEATRES)
def test_les_six_derniers_salaires_de_l_agent_mort_en_service_vont_jusqu_a_son_deces(
        simulateur, emploi, deces, six):
    carriere, salaire = _mort(simulateur, emploi, deces, None)
    paies = {ligne.annee: ligne.revenu / ligne.fraction_annee for ligne in carriere.lignes if ligne.cotise}
    attendu = sum(paies[annee] * _hausses(echeance, deces[:7]) for annee, echeance in six) / 6
    assert salaire == pytest.approx(attendu, abs=AU_CENTIME)


# -- le minimum de pension --------------------------------------------------------------------------------------


#: Le minimum de pension de la SNCF (décret n° 2008-639, article 15, IV) : 1 215,64 euros par mois au 1er octobre
#: 2014, revalorisés comme les pensions (article 30).
MINIMUM_SNCF = 12 * 1215.64


@pytest.mark.parametrize("effet", ["2022-06", "2022-07", "2022-08", "2023-12", "2024-01", "2024-02"])
def test_le_minimum_de_pension_n_a_la_hausse_du_jour_qu_une_fois(simulateur, effet):
    """Un cheminot au petit salaire, au minimum : en décembre 2024, 1 392,29 euros par mois, quel que soit son mois
    de départ. Parti en janvier 2024, il en touchait 1 466,08 : la hausse du 1er janvier était au minimum de ce
    jour, et s'y ajoutait encore."""
    depart = _partir(simulateur, "agent_sncf", effet, debut=25.0, niveau=0.3)
    assert any(a.code == "minimum_pension_sncf" for a in depart.resultat.avantages_appliques)
    assert _servie(simulateur, depart, 2024).aujourd_hui == pytest.approx(
        MINIMUM_SNCF * _hausses("2014-12", "2024-12"), abs=0.05)


@pytest.mark.parametrize("effet", ["2008-07", "2008-08", "2008-09", "2008-10", "2008-12"])
def test_le_minimum_de_2008_est_celui_du_decret_des_decembre(simulateur, effet):
    """« 3 379,38 € par trimestre à compter du 1er décembre 2008 » (même article) : parti en juillet, le cheminot au
    minimum ne touche pas en plus la hausse de septembre, que ce montant contient."""
    depart = _partir(simulateur, "agent_sncf", effet, debut=25.0, niveau=0.3)
    assert any(a.code == "minimum_pension_sncf" for a in depart.resultat.avantages_appliques)
    assert _servie(simulateur, depart, 2008).aujourd_hui == pytest.approx(4 * 3379.38, abs=0.05)


@pytest.mark.parametrize("deces", ["2022-06-10", "2022-08-10", "2022-12-10", "2024-01-10"])
def test_la_reversion_lit_le_minimum_entier_de_l_agent_mort_avant_son_depart(simulateur, deces):
    """Mort en août 2022, le cheminot n'a pas de pension servie, qui prendrait les 4 % du 1er juillet : le minimum
    de la pension qu'il aurait eue les contient. Sa veuve en a 54 % (même décret, article 18)."""
    carriere, _ = _mort(simulateur, "agent_sncf", deces, None, naissance=1963, debut=25.0, niveau=0.5)
    [ligne] = [ligne for ligne in simulateur.echeancier(carriere).reversion.regimes if ligne.regime == "sncf"]
    minimum = MINIMUM_SNCF * _hausses("2014-12", f"{deces[:4]}-12")
    assert ligne.base == pytest.approx(MINIMUM_SNCF * _hausses("2014-12", deces[:7]), abs=AU_CENTIME)
    assert ligne.montant == pytest.approx(0.54 * minimum, abs=AU_CENTIME)


# -- les marins -------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def grille() -> dict[tuple[int, int], float]:
    """Le salaire forfaitaire de chaque catégorie de marins, par année."""
    chemin = RACINE_DONNEES / "reference" / "regimes" / "salaires_forfaitaires.csv"
    lignes = [ligne for ligne in chemin.read_text(encoding="utf-8").splitlines() if not ligne.startswith("#")]
    return {(int(ligne["annee"]), int(ligne["categorie"])): float(ligne["montant_annuel"])
            for ligne in csv.DictReader(lignes) if ligne["regime"] == "marins"}


@pytest.mark.parametrize("effet, sorti, derniere, en_vigueur", [
    # La grille de l'année commence le 1er avril depuis 2009.
    ("2022-01", None, 2021, 2021), ("2022-03", None, 2022, 2021), ("2022-04", None, 2022, 2022),
    ("2023-01", None, 2022, 2022), ("2023-02", None, 2023, 2022), ("2023-12", None, 2023, 2023),
    # Le 1er janvier, de 1993 à 2008.
    ("1995-02", None, 1995, 1995), ("2005-01", None, 2004, 2005), ("2008-01", None, 2007, 2008),
    # L'ancien marin a le salaire de sa catégorie le jour où sa pension commence.
    ("2022-05", "2010-12", 2010, 2022), ("2024-03", "2015-12", 2015, 2023),
])
def test_le_marin_a_le_salaire_forfaitaire_en_vigueur_a_son_depart(
        simulateur, grille, effet, sorti, derniere, en_vigueur):
    """« La pension […] est calculée d'après le salaire forfaitaire correspondant […] à la catégorie dans
    laquelle l'intéressé s'est trouvé classé » (code des pensions de retraite des marins, R. 11) : celui que
    les arrêtés fixent le jour du départ. Le modèle range le marin dans la catégorie la plus proche de sa
    paie."""
    depart = _partir(simulateur, "marin", effet, sorti=sorti)
    categorie = min(range(1, 21), key=lambda rang: abs(grille[derniere, rang] - depart.dernier))
    assert depart.salaire == pytest.approx(grille[en_vigueur, categorie], abs=AU_CENTIME)


def test_apres_la_derniere_grille_le_salaire_du_marin_suit_les_pensions(simulateur, grille):
    """« Le montant des salaires forfaitaires est révisé au 1er avril de chaque année en application du coefficient
    mentionné à l'article L. 161-25 » (code des transports, L. 5553-5). La grille d'avril 2026 sert jusqu'au 31 mars
    2027 ; celle de 2030 a pris les hausses que le marin parti en mai 2026 a reçues."""
    en_2026 = _partir(simulateur, "marin", "2026-05")
    assert en_2026.salaire == pytest.approx(
        min((grille[2026, rang] for rang in range(1, 21)), key=lambda forfait: abs(forfait - en_2026.dernier)),
        abs=AU_CENTIME)
    for effet in ("2027-01", "2027-02", "2027-03"):
        assert _partir(simulateur, "marin", effet).salaire == pytest.approx(en_2026.salaire, abs=AU_CENTIME)
    assert _partir(simulateur, "marin", "2030-06").salaire == pytest.approx(
        en_2026.salaire * _servie(simulateur, en_2026, 2030).coefficient, abs=AU_CENTIME)


def test_le_marin_malade_a_celui_de_sa_categorie(simulateur, grille):
    """Malade toute l'année 2023, il part le 1er janvier 2024 sur la grille d'avril 2023, à la catégorie de 2022."""
    depart = _partir(simulateur, "marin", "2024-01", sans_travail={2023: "maladie"})
    categorie = min(range(1, 21), key=lambda rang: abs(grille[2022, rang] - depart.dernier))
    assert depart.salaire == pytest.approx(grille[2023, categorie], abs=AU_CENTIME)


@pytest.mark.parametrize("effet, dans_l_annee", [
    ("1995-02", 1.0), ("2005-01", 1.0), ("2008-01", 1.008), ("2012-04", 1.0), ("2022-07", 1.04), ("2024-01", 1.0)])
def test_la_pension_du_marin_n_ajoute_pas_la_hausse_de_son_salaire_forfaitaire(simulateur, effet, dans_l_annee):
    """Le salaire forfaitaire du 1er janvier 2005 a pris les 2 % que les pensions ont reçus ce jour-là ; celui de
    1995, à la grille du 1er juillet, la hausse de ce jour."""
    depart = _partir(simulateur, "marin", effet)
    assert _servie(simulateur, depart, int(effet[:4])).coefficient == pytest.approx(dans_l_annee, rel=1e-12)


@pytest.mark.parametrize("deces, sortie, derniere, en_vigueur", [
    ("2024-02-10", None, 2024, 2023), ("2024-05-10", None, 2024, 2024), ("2024-02-10", 46.0, 2015, 2023)])
def test_le_marin_mort_avant_sa_pension_a_le_salaire_forfaitaire_du_jour_de_son_deces(
        simulateur, grille, deces, sortie, derniere, en_vigueur):
    carriere, salaire = _mort(simulateur, "marin", deces, sortie)
    [paie] = [ligne.revenu / ligne.fraction_annee for ligne in carriere.lignes if ligne.annee == derniere]
    categorie = min(range(1, 21), key=lambda rang: abs(grille[derniere, rang] - paie))
    assert salaire == pytest.approx(grille[en_vigueur, categorie], abs=AU_CENTIME)


@pytest.mark.parametrize("effet", ["1990-01", "1990-02", "1990-06", "1990-07", "1990-08"])
def test_avant_1993_la_pension_du_marin_n_ajoute_pas_une_hausse_que_sa_grille_a_prise(simulateur, grille, effet):
    """La grille d'une année d'avant 1993 est celle du 1er juillet : la pension de 1990 qui s'en tire n'ajoute pas
    la hausse de ce jour. Le 1er janvier, le marin a la grille de 1989, et les hausses du 1er janvier et du
    1er juillet 1990 viennent ensuite."""
    depart = _partir(simulateur, "marin", effet)
    en_vigueur, hausses = (1989, 1.0215 * 1.013) if effet == "1990-01" else (1990, 1.0)
    categorie = min(range(1, 21), key=lambda rang: abs(grille[en_vigueur, rang] - depart.dernier))
    assert depart.salaire == pytest.approx(grille[en_vigueur, categorie], abs=AU_CENTIME)
    assert _servie(simulateur, depart, 1990).coefficient == pytest.approx(hausses, rel=1e-12)


# -- les banques et la chambre de commerce de Paris --------------------------------------------------------------


@pytest.mark.parametrize("emploi, effet", [
    ("salarie_regime_professionnel_integre", "1993-01"), ("agent_cci_paris", "1997-01")])
def test_les_regimes_fermes_a_dernier_salaire_n_ajoutent_pas_un_an_de_prix(simulateur, emploi, effet):
    depart = _partir(simulateur, emploi, effet)
    assert depart.salaire == pytest.approx(depart.dernier, abs=AU_CENTIME)
