"""L'agent parti de la SNCF, de la RATP ou des IEG sans la durée qui ouvre une pension.

Quinze ans de services, un an depuis le 1er juillet 2008 : en deçà, le régime ne pensionne
pas. À la SNCF, « ces dispositions ne sont pas applicables aux agents ayant quitté la SNCF
avant le 1er juillet 2008 » (décret n° 2008-639, article 3) ; à la RATP, article 6 du décret
n° 2008-637 ; aux IEG, à toute pension qui prend effet depuis (annexe 3 du statut national,
article 1er). Le modèle leur servait, jusqu'au 27 décembre 2026, une pension du régime au
prorata.

Ce que l'agent reçoit à la place : « les avantages dont [il aurait] bénéficié sous le régime
général de sécurité sociale si ce régime [lui] avait été applicable » (code de la sécurité
sociale, D. 173-2), dont « chaque régime auquel l'assuré a été affilié supporte la charge »
pour « les seules périodes valables au regard dudit régime » (D. 173-3) : la PENSION DE
COORDINATION, que le régime spécial paie, et une retraite complémentaire — l'Arrco ou l'Agirc à
la SNCF (article 33) et à la RATP (article 44), l'Ircantec aux IEG (décret n° 70-1277,
article 9). Depuis le 1er juillet 2008, les IEG rétablissent leurs agents au régime général,
comme la fonction publique (annexe 3, article 43 ; D. 173-15 à D. 173-20).

Le calcul est celui de la circulaire Cnav n° 2007/3 du 8 janvier 2007 : le taux et le salaire
annuel moyen que le régime général retient pour sa propre pension, ou, « lorsque l'intéressé y
trouve avantage », celui des « salaires perçus durant la période d'affiliation au régime
spécial » (lettre ministérielle du 16 juin 1987) ; les trimestres du régime spécial, réduits
« afin que le total des trimestres retenus par le régime général et le régime spécial ne dépasse
pas la durée maximum » ; le minimum contributif de chaque part, au prorata de sa durée. La
pension du régime général n'en bouge pas : elle se calcule « sur la base des seules périodes
d'assurance valables au regard dudit régime », sauf le taux (R. 173-4).

Les salaires annuels moyens attendus sont ceux de carrières du seul régime général : jamais ce
que rend la coordination.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, LigneRelevee, Metier
from retraite_notionnelle.web.site import rendre

from facade import Carriere, Simulateur, coordonner

PRIVE = "salarie_prive_non_cadre"
STATUTS = {"sncf": "agent_sncf", "ratp": "agent_ratp", "ieg": "agent_ieg",
           "canssm_personnel": "agent_statutaire_canssm"}


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _carriere(s, naissance: int, age: float, *metiers, mois: int = 1, sexe: str = "H",
              **options) -> Carriere:
    """La carrière de ces métiers, (statut, première année, dernière année, salaire en part du
    plafond de la sécurité sociale)."""
    plafond = s.macro.plafond_securite_sociale
    return Carriere.depuis_lignes(naissance, sexe, [
        AnneeCarriere(annee=annee, revenu=part * plafond(annee), affiliation=statut)
        for statut, debut, fin, part in metiers for annee in range(debut, fin + 1)
    ], mois_naissance=mois, jour_naissance=15, age_liquidation=age, **options)


def _pensions(s, carriere) -> dict:
    return {p.regime: p for p in s.scenario_actuel.calculer(carriere).pensions_par_regime
            if p.montant}


def _nombre(motif: str, detail: str) -> float:
    return float(re.search(motif, detail).group(1).replace(",", ""))


def _salaire(pension) -> float:
    return _nombre(r"SR ([\d,]+\.\d\d) €", pension.detail)


def _taux(pension) -> float:
    return _nombre(r"taux ([\d.]+)%", pension.detail) / 100


def _salaire_moyen(s, naissance, age, debut, fin, part, mois=1) -> float:
    """Le salaire annuel moyen de ces seules années, au régime général."""
    return _salaire(_pensions(s, _carriere(
        s, naissance, age, (PRIVE, debut, fin, part), mois=mois))["regime_general"])


# -- qui n'a pas de pension du régime -------------------------------------------------------------

@pytest.mark.parametrize("regime", ["sncf", "ratp"])
def test_quinze_ans_pour_qui_est_parti_avant_juillet_2008(s, regime):
    """Parti fin 1994 après quinze ans : la pension du régime. Après quatorze : rien de lui."""
    quinze = _pensions(s, _carriere(
        s, 1960, 64, (STATUTS[regime], 1980, 1994, 0.6), (PRIVE, 1995, 2023, 0.9)))
    quatorze = _pensions(s, _carriere(
        s, 1960, 64, (STATUTS[regime], 1980, 1993, 0.6), (PRIVE, 1994, 2023, 0.9)))
    assert regime in quinze and "coordination" not in quinze["regime_general"].detail
    assert regime not in quatorze and "coordination" in quatorze["regime_general"].detail


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
@pytest.mark.parametrize("mois, pension", [(10, False), (12, True)])
def test_un_an_pour_qui_part_depuis_juillet_2008(s, regime, mois, pension):
    """Entré en 2010 pour dix mois, ou pour douze."""
    plafond = s.macro.plafond_securite_sociale
    autres = _carriere(s, 1965, 64, (PRIVE, 1995, 2009, 0.8), (PRIVE, 2011, 2028, 0.8)).lignes
    pensions = _pensions(s, Carriere.depuis_lignes(1965, "H", [*autres, AnneeCarriere(
        annee=2010, revenu=0.6 * plafond(2010) * mois / 12, affiliation=STATUTS[regime],
        fraction_annee=mois / 12, trimestres_valides=mois // 3)],
        jour_naissance=15, age_liquidation=64))
    assert (regime in pensions) is pension
    assert ("coordination" in pensions["regime_general"].detail) is not pension


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
@pytest.mark.parametrize("trimestres, pension", [(2, False), (4, True)])
def test_l_annee_d_un_releve_ne_compte_que_ses_trimestres(s, regime, trimestres, pension):
    """Entré en 1980, parti dans le privé fin 1994 : quinze ans de services, ou quatorze et demi si
    le relevé ne porte que deux trimestres à l'année d'entrée."""
    pensions = _pensions(s, Carriere.depuis_releve(
        annee_naissance=1960, mois_naissance=1, jour_naissance=15, sexe="H", macro=s.macro,
        age_liquidation=64.0, releve=[LigneRelevee(1980, STATUTS[regime], 10000.0, trimestres), *(
            LigneRelevee(annee, STATUTS[regime] if annee < 1995 else PRIVE, 20000.0, 4)
            for annee in range(1981, 2024))]))
    assert (regime in pensions) is pension


def _parcours(s, naissance, statut, debut, prive, depart, **interruptions) -> dict:
    """Les pensions de l'agent entré à l'âge `debut`, passé au privé à l'âge `prive`, et parti à
    `depart` ; `interruptions` : motif, puis ses années."""
    return _pensions(s, Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", jour_naissance=15, macro=s.macro,
        age_liquidation=depart, metiers=[Metier(statut, debut), Metier(PRIVE, prive)],
        interruptions={annee: motif for motif, annees in interruptions.items()
                       for annee in annees}))


@pytest.mark.parametrize("regime, naissance, depart", [
    ("sncf", 1960, 64), ("ratp", 1960, 64), ("ieg", 1946, 60), ("canssm_personnel", 1960, 64)])
@pytest.mark.parametrize("motif, pension", [
    ("maternite", True), ("maladie", True), ("accident_travail", True),
    ("chomage_indemnise", False)])
def test_les_conges_de_l_agent_en_fonctions_comptent(s, regime, naissance, depart, motif, pension):
    """« La durée de service à prendre en compte pour la détermination du droit […] est la durée de
    l'affiliation » (SNCF, article 7) ; les services « entre la date d'admission et le dernier jour
    du mois au cours duquel ils quittent la régie » (RATP, article 14) ; les « arrêts de travail »
    (IEG, annexe 3, article 1er). Quinze ans, dont un de congé, avant juillet 2008."""
    pensions = _parcours(s, naissance, STATUTS[regime], 20, 35, depart, **{motif: [naissance + 27]})
    assert (regime in pensions) is pension


@pytest.mark.parametrize("regime, naissance, depart", [
    ("sncf", 1960, 64), ("ratp", 1960, 64), ("ieg", 1946, 60), ("canssm_personnel", 1960, 64)])
def test_le_conge_d_apres_le_depart_ne_compte_pas(s, regime, naissance, depart):
    """Quatorze ans, trois sans activité, puis une année de maladie que la saisie laisse au dernier
    statut : l'agent avait quitté l'entreprise."""
    assert regime not in _parcours(
        s, naissance, STATUTS[regime], 20, 38, depart,
        sans_activite=range(naissance + 34, naissance + 37), maladie=[naissance + 37])


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
@pytest.mark.parametrize("interruptions, pension", [
    ({}, False), ({"maladie": [2008]}, True), ({"education_enfant": [2008]}, True)])
def test_le_conge_de_fin_de_carriere_retarde_le_depart(s, regime, interruptions, pension):
    """Entré en 2006, au travail deux ans, parti fin 2007, ou fin 2008 après un an de congé : les
    quinze ans sont à qui a « quitté le service » avant le 1er juillet 2008 (RATP, article 6)."""
    assert (regime in _pensions(s, Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", jour_naissance=15, macro=s.macro, age_liquidation=64,
        nombre_enfants=1, metiers=[Metier(PRIVE, 20), Metier(STATUTS[regime], 46),
                                   Metier(PRIVE, 49 if interruptions else 48)],
        interruptions={annee: motif for motif, annees in interruptions.items()
                       for annee in annees}))) is pension


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
@pytest.mark.parametrize("prive, interruptions, pension", [
    (32, {"invalidite": [1990, 1991]}, True),
    (32, {"maladie": [1990], "invalidite": [1991]}, True),
    (30, {"invalidite": [1992, 1993]}, False),
    (30, {"invalidite": [1983]}, False),
    (36, {"sans_activite": range(1990, 1995), "invalidite": [1995]}, False)])
def test_l_agent_reforme_est_pensionne_quelle_que_soit_sa_duree(s, regime, prive, interruptions,
                                                                pension):
    """« Il est procédé à la liquidation d'une pension de réforme quelle que soit la durée de services
    accomplis par l'agent au moment de la cessation des fonctions » (SNCF, article 2 ; RATP, article
    13) : invalide au bout de dix ans, aussitôt ou après un congé, l'agent est mis en réforme. Au
    privé quand l'invalidité commence, de retour ensuite à son poste, ou parti depuis cinq ans, il ne
    l'est pas."""
    pensions = _parcours(s, 1960, STATUTS[regime], 20, prive, 64, **interruptions)
    assert (regime in pensions) is pension


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
@pytest.mark.parametrize("mois", [1, 7])
def test_l_agent_invalide_jusqu_a_sa_retraite_est_reforme(s, regime, mois):
    """Dix ans dans l'entreprise, invalide de 1986 à 2005, pension à soixante ans, en 2006 : la saisie,
    par années, prend pour un emploi les mois de l'année où il part, qui n'en sont pas une reprise."""
    assert regime in _pensions(s, Carriere.depuis_parcours(
        annee_naissance=1946, mois_naissance=mois, sexe="H", jour_naissance=15, macro=s.macro,
        age_liquidation=60, metiers=[Metier(STATUTS[regime], 30)],
        interruptions={annee: "invalidite" for annee in range(1986, 2006)}))


def test_l_invalide_des_ieg_reste_en_service(s):
    """« L'agent en prestation pension d'invalidité […] continuera à être considéré comme en service
    pour l'obtention des prestations pension d'ancienneté » (annexe 3 de 1946, article 4) : dix ans
    d'emploi et vingt d'invalidité, pension en 2006."""
    assert "ieg" in _pensions(s, Carriere.depuis_parcours(
        annee_naissance=1946, sexe="H", jour_naissance=15, macro=s.macro, age_liquidation=60,
        metiers=[Metier("agent_ieg", 30)],
        interruptions={annee: "invalidite" for annee in range(1986, 2006)}))


# -- le salaire annuel moyen (circulaire, point 1) ------------------------------------------------

@pytest.mark.parametrize("regime", ["sncf", "ratp"])
def test_le_salaire_moyen_du_regime_general(s, regime):
    """« Le salaire annuel moyen retenu pour calculer la pension de coordination est celui
    déterminé par le régime général pour le calcul de sa propre pension » (point 11). Dix ans au
    régime spécial à 60 % du plafond, trente-quatre dans le privé à 90 % : 136 trimestres au
    régime général, et les 31 que la durée maximum, 167, laisse au régime spécial."""
    pensions = _pensions(s, _carriere(
        s, 1960, 64, (STATUTS[regime], 1980, 1989, 0.6), (PRIVE, 1990, 2023, 0.9)))
    assert regime not in pensions
    generale = pensions["regime_general"]
    moyen = _salaire_moyen(s, 1960, 64, 1990, 2023, 0.9)
    assert "× 167/167" in generale.detail
    assert "31 trimestres" in generale.detail
    assert generale.montant == pytest.approx(moyen * _taux(generale), abs=0.05)


@pytest.mark.parametrize("regime", ["sncf", "ratp"])
def test_les_salaires_du_regime_special_quand_ils_sont_meilleurs(s, regime):
    """La lettre ministérielle du 16 juin 1987 : la part du régime spécial, et elle seule, au
    salaire annuel moyen de ses propres années, « dans la limite du plafond de la sécurité
    sociale » (réponse à la question n° 44684, 23 octobre 2000). « Il n'est pas envisagé de faire
    masse des meilleurs salaires perçus dans le cadre de chacun des deux régimes » (réponse à la
    question n° 1394, 28 juin 1993)."""
    generale = _pensions(s, _carriere(
        s, 1960, 64, (STATUTS[regime], 1980, 1989, 1.4), (PRIVE, 1990, 2023, 0.5),
    ))["regime_general"]
    prive = _salaire_moyen(s, 1960, 64, 1990, 2023, 0.5)
    special = _salaire_moyen(s, 1960, 64, 1980, 1989, 1.0)
    assert special > prive
    assert generale.montant == pytest.approx(
        _taux(generale) * (prive * 136 + special * 31) / 167, abs=0.05)
    assert f"{prive:,.2f} €" in generale.detail and f"{special:,.2f} €" in generale.detail


def test_avant_la_lettre_de_1987_le_seul_salaire_moyen_du_regime_general(s):
    """Né en janvier ou en juin 1922, parti à soixante-cinq ans : le 1er février ou le 1er juillet
    1987. Dix ans à la SNCF au plafond, trente et un dans le privé à 40 %."""
    metiers = ("agent_sncf", 1946, 1955, 1.0), (PRIVE, 1956, 1986, 0.4)
    avant = _pensions(s, _carriere(s, 1922, 65, *metiers))["regime_general"]
    depuis = _pensions(s, _carriere(s, 1922, 65, *metiers, mois=6))["regime_general"]
    assert _salaire(avant) == pytest.approx(
        _salaire_moyen(s, 1922, 65, 1956, 1986, 0.4), abs=0.01)
    prive = _salaire_moyen(s, 1922, 65, 1956, 1986, 0.4, mois=6)
    special = _salaire_moyen(s, 1922, 65, 1946, 1955, 1.0, mois=6)
    assert _salaire(depuis) == pytest.approx((prive * 124 + special * 26) / 150, abs=0.01)


def test_avant_juillet_1974_une_seule_pension_de_tous_les_salaires(s):
    """« Les avantages dont ils auraient bénéficié sous le régime général des assurances sociales si
    ce régime leur avait été applicable » (décret n° 50-132, article 2), liquidés en une fois, « la
    charge » s'en répartissant « proportionnellement aux périodes d'affiliation » (article 3) : la
    pension du même salarié resté dans le privé. Né en 1907, soixante-cinq ans en 1972, dix ans à
    la SNCF au plafond, seize dans le privé à 40 %."""
    metier = (1946, 1955, 1.0)
    agent = _pensions(s, _carriere(
        s, 1907, 65, ("agent_sncf", *metier), (PRIVE, 1956, 1971, 0.4)))["regime_general"]
    salarie = _pensions(s, _carriere(
        s, 1907, 65, (PRIVE, *metier), (PRIVE, 1956, 1971, 0.4)))["regime_general"]
    assert agent.montant == pytest.approx(salarie.montant)
    assert "40 trimestres" in agent.detail and "décret n° 50-132" in agent.detail


def test_sans_salaire_au_regime_general_les_siens(s):
    """D. 173-1, 3° : qui n'a relevé d'aucun autre régime a la même garantie. Dix ans à la SNCF,
    et rien d'autre : la pension que le régime général servirait à ces dix ans."""
    seule = _pensions(s, _carriere(s, 1955, 67, ("agent_sncf", 1978, 1987, 0.7)))
    prive = _pensions(s, _carriere(s, 1955, 67, (PRIVE, 1978, 1987, 0.7)))
    assert "sncf" not in seule
    assert seule["regime_general"].montant == pytest.approx(prive["regime_general"].montant)


# -- la durée (circulaire, point 3) ---------------------------------------------------------------

@pytest.mark.exterieure("Cnav, circulaire n° 2007/3, point 3, exemples 1 à 3")
@pytest.mark.parametrize("prive, special, retenus", [
    ((1981, 2005), (1976, 1980), 20),  # exemple 1 : 100 et 20 trimestres, 20/156
    ((1970, 2005), (1961, 1969), 12),  # exemple 2 : 144 et 36, « 156 - 144 = 12 trimestres »
    ((1965, 2005), (1960, 1964), 0),   # exemple 3, à un trimestre près : 164 et 20, rien
])
def test_les_exemples_de_la_circulaire(s, prive, special, retenus):
    """« Date d'effet : 1/01/2006, assuré né en 1946 » : sa durée de proratisation est de 156
    trimestres. Ici le 1er février, à soixante ans."""
    generale = _pensions(s, _carriere(
        s, 1946, 60, ("agent_ratp", *special, 0.5), (PRIVE, *prive, 0.8)))["regime_general"]
    propres = 4 * (prive[1] - prive[0] + 1)
    assert f"× {min(156, propres + retenus)}/156" in generale.detail
    if retenus:
        assert f"{retenus} trimestres" in generale.detail
    else:
        assert "coordination" not in generale.detail


def test_deux_regimes_speciaux_se_partagent_la_duree_qui_reste(s):
    """L'exemple 4 : « 134 x 19 / (132 + 19) = 17 trimestres » à la SNCF, 117 à la RATP. Ici, né
    en 1941 (150 trimestres), 100 trimestres au régime général, 40 à la SNCF et 48 à la RATP : des
    50 qui restent, 50 × 40/88 = 23 à la première et 50 × 48/88 = 27 à la seconde."""
    detail = _pensions(s, _carriere(
        s, 1941, 65, ("agent_sncf", 1959, 1968, 0.5), ("agent_ratp", 1969, 1980, 0.5),
        (PRIVE, 1981, 2005, 0.8)))["regime_general"].detail
    assert "× 150/150" in detail
    assert re.search(r"\b23 [^,]*SNCF", detail) and re.search(r"\b27 [^,]*RATP", detail)


def test_le_chomage_d_apres_le_regime_special_reste_a_sa_duree(s):
    """« S'ajoutent aux trimestres ci-dessus les trimestres validés dans les conditions du régime
    général au titre des périodes assimilées » (point 32) : dix ans à la SNCF, deux ans de
    chômage, dix-huit ans dans le privé, 120 trimestres au régime général."""
    pensions = _pensions(s, Carriere.depuis_parcours(
        annee_naissance=1960, sexe="H", jour_naissance=15, macro=s.macro, age_liquidation=67,
        metiers=[Metier(affiliation="agent_sncf", age_debut=20), Metier(PRIVE, 32)],
        interruptions={1990: "chomage_indemnise", 1991: "chomage_indemnise",
                       **{annee: "sans_activite" for annee in range(2010, 2028)}}))
    assert "sncf" not in pensions
    assert "× 120/167" in pensions["regime_general"].detail


def test_les_enfants_reviennent_au_regime_general(s):
    """R. 173-15 : le régime spécial ne passe avant le régime général que « s'il est susceptible
    d'accorder […] une pension ». Mère de deux enfants, dix ans à la RATP, quinze dans le privé :
    100 trimestres, et seize de majoration de durée."""
    detail = _pensions(s, _carriere(
        s, 1958, 67, ("agent_ratp", 1980, 1989, 0.6), (PRIVE, 1990, 2004, 0.6), sexe="F",
        nombre_enfants=2, naissances_enfants=("1983-05-10", "1986-05-10"),
    ))["regime_general"].detail
    assert "× 116/167" in detail


@pytest.mark.parametrize("regime, enfants", [("sncf", 10), ("ratp", 10), ("ieg", 6)])
def test_un_second_emploi_n_ajoute_rien_a_la_duree_deja_complete(s, regime, enfants):
    """Salariée du privé de 1961 à 1990, et agente à la fois depuis 1984 : ses enfants lui font les
    150 trimestres au régime général, et le régime spécial n'en a plus un à partager. La pension
    est celle de la même femme sans ce second emploi."""
    prive = (PRIVE, 1961, 1990, 0.5)
    seul, deux = (_pensions(s, _carriere(
        s, 1932, 60, *emplois, sexe="F", nombre_enfants=enfants))["regime_general"].montant
        for emplois in ([prive], [prive, (STATUTS[regime], 1984, 1990, 0.3)]))
    assert deux == pytest.approx(seul)


@pytest.mark.parametrize("naissance, age, premiere, prive, artisan, derniere", [
    (1946, 60, 1966, 1976, 1991, 2005), (1926, 78, 1941, 1951, 1961, 1990)])
def test_les_regimes_alignes_se_partagent_les_annees_sans_celles_du_regime_special(
        s, naissance, age, premiere, prive, artisan, derniere):
    """Le nombre d'années au salaire annuel moyen suit « le rapport entre la durée d'assurance
    accomplie au sein de ce régime et le total des durées d'assurance accomplies dans les régimes
    susvisés » (R. 173-4-3), les régimes alignés : dans le privé puis artisan, avec dix ans de SNCF
    avant ou sans, et même quand la SNCF en a d'avant 1945, sous les assurances sociales."""
    metiers = [(PRIVE, prive, artisan - 1, 0.5), ("artisan", artisan, derniere, 0.5)]
    seules, avec_sncf = (
        {code: re.search(r"([0-9]+) années au plus", pension.detail)[1]
         for code, pension in _pensions(s, _carriere(s, naissance, age, *avant, *metiers)).items()
         if "années au plus" in pension.detail}
        for avant in ([], [("agent_sncf", premiere, prive - 1, 0.5)]))
    assert len(seules) == 2 and avec_sncf == seules


# -- le minimum contributif (circulaire, point 4) -------------------------------------------------

def _au_minimum(s, *metiers) -> float:
    """Né en 1941, à soixante-cinq ans, le 1er février 2006 : le taux plein de l'âge."""
    return _pensions(s, _carriere(s, 1941, 65, *metiers))["regime_general"].montant


def test_le_minimum_releve_chaque_part_au_prorata_de_sa_duree(s):
    """« Le montant calculé de la fraction de pension due par le régime spécial […] peut être porté
    au montant minimum », « proportionnel à la durée d'assurance validée au titre dudit régime sur
    la durée de proratisation » ; et la pension du régime général ne change pas (R. 173-4). Vingt-
    cinq ans dans le privé à 20 % du plafond, portés au minimum ; cinq à la SNCF au plafond, dont
    la part le passe : les deux s'ajoutent."""
    seul = _au_minimum(s, (PRIVE, 1981, 2005, 0.2))
    assert seul == pytest.approx(7172.54 * 100 / 150, abs=1.0)
    special = _salaire_moyen(s, 1941, 65, 1976, 1980, 1.0)
    assert _au_minimum(s, ("agent_sncf", 1976, 1980, 1.0), (PRIVE, 1981, 2005, 0.2)) \
        == pytest.approx(seul + special * 0.5 * 20 / 150, abs=0.05)


def test_les_deux_parts_au_minimum(s):
    """L'une et l'autre sous le minimum : 120 trimestres du même, entier."""
    assert _au_minimum(s, ("agent_sncf", 1976, 1980, 0.2), (PRIVE, 1981, 2005, 0.2)) \
        == pytest.approx(7172.54 * 120 / 150, abs=1.0)


def test_le_minimum_se_repartit_entre_tous_les_regimes(s):
    """Les exemples 6 et 8 : passé la « limite de déclenchement », ici 158 trimestres, la part du
    régime spécial est au prorata de la « durée d'assurance totale », lui-même compté pour sa durée
    réduite ; le régime général le compte pour ses trimestres entiers, « celles du formulaire de
    liaison ». Trente ans dans le privé, dix à la SNCF, réduits à 150 - 120 = 30 trimestres, quatre
    d'artisan : 30/166 du minimum, et 120/176."""
    assert _au_minimum(s, ("agent_sncf", 1962, 1971, 0.2), (PRIVE, 1972, 2001, 0.2),
                       ("artisan", 2002, 2005, 0.2)) \
        == pytest.approx(7172.54 * (30 / 166 + 120 / 176), abs=1.0)


# -- la retraite complémentaire -------------------------------------------------------------------

@pytest.mark.parametrize("regime", ["sncf", "ratp"])
def test_la_complementaire_du_prive(s, regime):
    """« Un avantage de retraite complémentaire déterminé […] en fonction des règles d'attribution
    et de calcul » de l'Arrco (décret n° 2008-639, article 33 ; n° 2008-637, article 44, 2°) :
    les points d'un salarié au même salaire, au taux obligatoire, celui de l'agriculture : le taux
    plus élevé qu'une entreprise du privé choisissait n'est pas celui de la SNCF ni de la RATP."""
    metier = (1980, 1989, 0.6)
    agent = _pensions(s, _carriere(s, 1960, 64, (STATUTS[regime], *metier),
                                   (PRIVE, 1990, 2023, 0.9)))
    salarie = _pensions(s, _carriere(s, 1960, 64, ("salarie_agricole", *metier),
                                     (PRIVE, 1990, 2023, 0.9)))
    assert agent["arrco"].montant == pytest.approx(salarie["arrco"].montant)
    assert "ircantec" not in agent


# -- les industries électriques et gazières -------------------------------------------------------

def test_les_ieg_avant_juillet_2008(s):
    """Dix ans aux IEG, quinze ans exigés, pension au 1er février 2006 : la coordination, et la
    validation de l'Ircantec, « comme si » son régime avait été applicable (décret n° 70-1277,
    article 9, que le décret n° 46-1541 des IEG y porte)."""
    metier = (1976, 1985, 1.4)
    agent = _pensions(s, _carriere(s, 1946, 60, ("agent_ieg", *metier),
                                   (PRIVE, 1986, 2005, 0.5)))
    contractuel = _pensions(s, _carriere(s, 1946, 60, ("contractuel_public", *metier),
                                         (PRIVE, 1986, 2005, 0.5)))
    assert "ieg" not in agent
    prive = _salaire_moyen(s, 1946, 60, 1986, 2005, 0.5)
    special = _salaire_moyen(s, 1946, 60, 1976, 1985, 1.0)
    assert _salaire(agent["regime_general"]) == pytest.approx(
        (prive * 80 + special * 40) / 120, abs=0.01)
    assert agent["ircantec"].montant == pytest.approx(contractuel["ircantec"].montant)


@pytest.mark.parametrize("annee, mois, comme", [
    (2012, 8, "contractuel_public"), (2018, 2, "contractuel_public"),
    (2018, 8, PRIVE), (2022, 8, PRIVE)])
def test_les_ieg_depuis_juillet_2008_retablissent(s, annee, mois, comme):
    """« L'agent qui cesse d'être affilié au régime […] sans avoir atteint la durée minimale
    d'affiliation […] est rétabli […] selon les dispositions des articles D. 173-15 à D. 173-20 »
    (annexe 3, article 43) : un seul salaire annuel moyen, le régime général recevant les
    cotisations. La complémentaire est l'Ircantec, puis, à qui part depuis le 31 mars 2018, celle
    des salariés du privé (décret n° 2018-214, articles 2 et 3), au taux obligatoire en 2018,
    dernière année où l'entreprise choisissait le sien. Quelques mois aux IEG, au milieu d'une
    carrière du privé."""
    plafond = s.macro.plafond_securite_sociale
    autres = _carriere(s, 1965, 64, (PRIVE, 1985, annee - 1, 0.6),
                       (PRIVE, annee + 1, 2028, 0.6)).lignes
    aux_ieg = dict(annee=annee, revenu=0.9 * plafond(annee) * mois / 12, fraction_annee=mois / 12,
                   trimestres_valides=min(4, mois))
    agent, autre, obligatoire = (_pensions(s, Carriere.depuis_lignes(
        1965, "H", [*autres, AnneeCarriere(affiliation=statut, **aux_ieg)], jour_naissance=15,
        age_liquidation=64)) for statut in ("agent_ieg", comme, "salarie_agricole"))
    assert "coordination" not in agent["regime_general"].detail
    attendu = {regime: pension.montant for regime, pension in autre.items()}
    if comme == PRIVE:
        attendu["arrco"] = obligatoire["arrco"].montant
    assert {regime: pension.montant for regime, pension in agent.items()} == pytest.approx(attendu)


@pytest.mark.parametrize("depart", [55, 57])
def test_le_regime_general_servi_apres_juillet_2008_laisse_leur_pension_aux_ieg(s, depart):
    """Né en 1950, vingt ans à la SNCF, dix aux IEG, puis le privé jusqu'à l'âge `depart` : la SNCF le
    pensionne à cet âge, et le régime général à soixante ans, en 2010, quand un an de services ouvre
    la pension des IEG à l'agent « dont les droits n'ont pas encore été liquidés » (annexe 3,
    article 43). Il a les trois."""
    pensions = _pensions(s, _carriere(
        s, 1950, depart, ("agent_sncf", 1970, 1989, 0.6), ("agent_ieg", 1990, 1999, 0.6),
        (PRIVE, 2000, 1949 + depart, 0.6)))
    assert "servie à partir du 1er février 2010" in pensions["ieg"].detail
    assert "coordination" not in pensions["regime_general"].detail
    assert "sncf" in pensions and "ircantec" not in pensions


def test_le_regime_general_servi_avant_juillet_2008_prend_les_annees_des_ieg(s):
    """Née en 1945, dix ans aux IEG puis vingt dans le privé, invalide à cinquante-cinq ans : le régime
    général remplace sa pension d'invalidité à soixante ans, en 2005, et les IEG lui doivent alors la
    pension de coordination. Partie en 2010, elle n'a pas en plus la leur, qui compterait ces dix ans
    deux fois : ses droits sont liquidés."""
    pensions = _pensions(s, Carriere.depuis_parcours(
        annee_naissance=1945, sexe="F", jour_naissance=15, macro=s.macro, age_liquidation=65,
        metiers=[Metier("agent_ieg", 25), Metier(PRIVE, 35)], invalidite={"pension": 55.0},
        interruptions={annee: "invalidite" for annee in range(2000, 2010)}))
    assert "dont 40 trimestres en pension de coordination" in pensions["regime_general"].detail
    assert "ircantec" in pensions and "ieg" not in pensions


# -- le personnel de la caisse des mines ----------------------------------------------------------

def test_la_caisse_des_mines_coordonne_de_meme(s):
    """Son statut soumet l'agent de moins de quinze ans « aux dispositions des articles D. 173-1 et
    suivants » (titre II, article 40) : le même calcul, avec l'Ircantec."""
    pensions = _pensions(s, _carriere(
        s, 1960, 64, ("agent_statutaire_canssm", 1980, 1989, 1.4), (PRIVE, 1990, 2023, 0.5)))
    prive = _salaire_moyen(s, 1960, 64, 1990, 2023, 0.5)
    special = _salaire_moyen(s, 1960, 64, 1980, 1989, 1.0)
    assert _salaire(pensions["regime_general"]) == pytest.approx(
        (prive * 136 + special * 31) / 167, abs=0.01)
    assert "ircantec" in pensions


# -- ce que l'étape écrit -------------------------------------------------------------------------

def test_la_coordination_dit_qui_doit_la_pension(s):
    """Chaque année du régime spécial va au régime général, au salaire de l'année (D. 173-2), et
    porte le régime qui en supporte la charge (D. 173-3)."""
    carriere = _carriere(s, 1960, 64, ("agent_sncf", 1980, 1989, 0.6), (PRIVE, 1990, 2023, 0.9))
    lues = coordonner.coordonner(s.scenario_actuel, carriere).donnees()["lignes"]
    siennes = [ligne for ligne in lues if ligne["affiliation"] == "agent_sncf"]
    assert {ligne["coordonne_par"] for ligne in siennes} == {"sncf"}
    assert all("regime_general" in ligne["regimes"] and "sncf" not in ligne["regimes"]
               for ligne in siennes)
    assert [ligne["revenu_retabli"] for ligne in siennes] == pytest.approx(
        [ligne.revenu for ligne in carriere.lignes[:10]])
    assert not any(ligne.get("coordonne_par") for ligne in lues[10:])


# -- la page de résultats -------------------------------------------------------------------------

def _note(**saisie) -> str | None:
    """La note de qui n'a pas de pension de son régime, sous les résultats ; rien sans elle."""
    corps = rendre("/simuler", {"metier2_statut": PRIVE, **saisie})[1]
    trouvee = re.search(r'<div class="note"><strong>([^<]*trop courts[^<]*)</strong>(.*?)</div>', corps)
    return trouvee and " ".join(trouvee.groups())


@pytest.mark.parametrize("statut, dates, dits", [
    ("agent_sncf", ("1960", "20", "30", "64"), [
        "SNCF :", "quinze ans", "la caisse de la SNCF vous en paie la part", "non cadre", "réforme"]),
    ("agent_ratp", ("1960", "20", "30", "64"), ["RATP :", "la caisse de la RATP", "réforme"]),
    ("agent_ieg", ("1946", "30", "40", "60"), [
        "Électricité et gaz :", "la caisse des industries électriques et gazières", "Ircantec"]),
    ("agent_statutaire_canssm", ("1960", "20", "30", "64"), [
        "Caisse des mines :", "la Caisse des dépôts", "Ircantec"]),
])
def test_les_resultats_disent_pourquoi_le_regime_ne_pensionne_pas(statut, dates, dits):
    """Dix ans dans l'entreprise, puis le privé : qui paie, et ce que le calcul suppose."""
    naissance, debut, metier2_debut, liquidation = dates
    note = _note(naissance=naissance, statut=statut, debut=debut, metier2_debut=metier2_debut,
                 liquidation=liquidation)
    assert note is not None
    assert [dit for dit in dits if dit not in note] == []


def test_les_resultats_disent_quand_la_caisse_n_a_rien_a_payer():
    """Né en 1946, à la SNCF de dix-huit à vingt-deux ans, puis quarante ans dans le privé : ses
    années au régime général font à elles seules la durée maximum."""
    note = _note(naissance="1946", statut="agent_sncf", debut="18", metier2_debut="22",
                 liquidation="62")
    assert "vous en paie la part" not in note and "complémentaire" in note


@pytest.mark.parametrize("debut, fin, complementaire", [
    ("45", "45.5", "l'Ircantec"), ("54", "54.5", "l'Agirc-Arrco")])
def test_les_resultats_disent_ou_les_ieg_retablissent(debut, fin, complementaire):
    """Six mois aux IEG, en 2010 puis en 2019, entre deux emplois du privé."""
    note = _note(naissance="1965", statut=PRIVE, debut="20", metier2_statut="agent_ieg",
                 metier2_debut=debut, metier3_statut=PRIVE, metier3_debut=fin, liquidation="64")
    assert f"Ce temps compte au régime général et à {complementaire}." in note


@pytest.mark.parametrize("statut", ["agent_sncf", "agent_ratp"])
def test_la_reforme_se_dit_comme_la_note_l_indique(statut):
    """Réformé la dernière de ses dix années : la pension de son régime, et plus de note."""
    dates = {"naissance": "1960", "statut": statut, "debut": "20", "metier2_debut": "30",
             "liquidation": "64"}
    dite = re.search(r"« (1989:1989:invalidite) »", _note(**dates))
    assert dite and _note(**dates, interruptions=dite[1]) is None


def test_qui_a_la_pension_de_son_regime_n_a_pas_la_note():
    assert _note(naissance="1960", statut="agent_sncf", debut="20", metier2_debut="40",
                 liquidation="64") is None
