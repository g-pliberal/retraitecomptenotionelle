"""L'ancienne CCI de Roubaix au texte : la rente garantie du régime général.

Fiche préparée le 24 novembre 2026 hors du dépôt (dossier du projet
`architecture/cci-roubaix/`), intégrée le 3 décembre. Chaque valeur attendue
vient d'un texte ou des calculs posés à la main de la fiche (`calculs.py`,
`calculs-sortie.txt`), jamais de ce que rend le code :

- « une rente garantie égale à 50 % d'un salaire annuel de référence de
  124 300 F » (circulaire Cnav n° 34/98, § 211) : 62 150 F par an pour cent
  cinquante trimestres, « à autant de cent-cinquantième qu'elles justifient
  de trimestres » au-dessous (décret n° 98-183, art. 5 et 7), quel que soit
  le salaire ; 62 150 F / 6,55957 = 9 474,71 €.
- Revalorisée « par les coefficients applicables aux pensions du régime
  général parus postérieurement au 1er janvier 1998 » (circulaire, § 325),
  non par les prix.
- Sans décote ni surcote : le décret ne prend au régime général que la date
  d'entrée en jouissance (art. 7 ; circulaire, § 325).
- Servie à côté de la pension de droit commun des années au régime général,
  sans entrer dans son prorata (§ 31215), ses trimestres comptant pour le
  taux plein (§ 12).
- Le régime est fermé aux recrutés du 1er janvier 1967 (circulaire,
  préambule) ; il cotise à 25,75 % de 1992 à 1997 (décret n° 91-613,
  art. 16-1).
"""

from __future__ import annotations

import csv
import datetime

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

from facade import Carriere, Simulateur
from outils_pont import SCENARIO_ACTUEL_DU_PORTAGE

STATUT = "agent_cci_roubaix"
REGIME = "cci_roubaix"
PRIVE = "salarie_prive_non_cadre"
# 124 300 F du plafond de 1997 (164 638,65 F) : le salaire de référence.
PART_DU_PLAFOND = 0.755


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def plafonds() -> dict[int, float]:
    with open(RACINE_DONNEES / "reference" / "macro" / "plafond_securite_sociale.csv", encoding="utf-8") as f:
        lignes = [l for l in csv.reader(x for x in f if x.strip() and not x.startswith("#"))]
    return {int(l[0]): float(l[1]) for l in lignes if l[0][:1].isdigit()}


def _resultat(s, naissance, lignes, age=60.0):
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    carriere = Carriere.depuis_releve(
        annee_naissance=naissance, sexe="H", releve=releve, age_liquidation=age,
        macro=s.macro, mois_naissance=3, jour_naissance=15)
    return s.scenario_actuel.calculer(carriere)


def _pensions(s, naissance, lignes, age=60.0) -> dict:
    return {p.regime: p for p in _resultat(s, naissance, lignes, age).pensions_par_regime
            if p.montant}


def _annees(statut, debut, fin, plafonds, part=PART_DU_PLAFOND):
    return [(a, statut, part * plafonds[a]) for a in range(debut, fin + 1)]


# -- le statut -------------------------------------------------------------------

def test_les_annees_de_la_chambre_vont_au_seul_regime_special(s):
    assert set(s.affiliations.regimes(STATUT, 1980, 1960)) == {REGIME}


def test_le_recrute_de_1967_releve_du_droit_commun(s):
    """« Seuls les personnels de l'ancienne C.C.I. de Roubaix recrutés avant
    le 1er janvier 1967 sont restés affiliés à ce régime » (préambule)."""
    assert set(s.affiliations.regimes(STATUT, 1980, 1970)) == set(
        s.affiliations.regimes(PRIVE, 1980, 1970))


def test_depuis_1998_le_regime_general_et_l_arrco(s):
    """Loi n° 97-1164, art. 20 : le régime prend fin au 1er janvier 1998."""
    assert set(s.affiliations.regimes(STATUT, 2000, 1960)) == set(
        s.affiliations.regimes(PRIVE, 2000, 1960))


# -- la rente --------------------------------------------------------------------

def test_cas_c_rente_differee_sans_decote(s, plafonds):
    """Né en mars 1940, à la chambre de 1960 à 1989 (120 trimestres), sans
    autre activité, pension à 60 ans en avril 2000 : 49 720 F au 1er janvier
    1998, revalorisés de 1,2 % en 1999 et 0,5 % en 2000, 7 709,08 €, sans
    décote ; le moteur, faute de statut, servait 3 074,67 € au taux de 25 %."""
    pensions = _pensions(s, 1940, _annees(STATUT, 1960, 1989, plafonds))
    assert set(pensions) == {REGIME}
    assert pensions[REGIME].montant == pytest.approx(7709.08, abs=0.01)
    assert "120/150" in pensions[REGIME].detail


def test_la_rente_ne_depend_pas_du_salaire(s, plafonds):
    """Forfaitaire : à 50 % comme à 100 % du plafond, la même rente."""
    basse = _pensions(s, 1940, _annees(STATUT, 1960, 1989, plafonds, 0.5))[REGIME]
    haute = _pensions(s, 1940, _annees(STATUT, 1960, 1989, plafonds, 1.0))[REGIME]
    assert basse.montant == pytest.approx(haute.montant)
    assert basse.montant == pytest.approx(7709.08, abs=0.01)


def test_cent_cinquante_trimestres_au_plus(s, plafonds):
    """Né en mars 1940, à la chambre de 1958 à 1997 (160 trimestres) : 62 150 F
    pour 150 trimestres, 9 474,71 € en 1998, 9 636,34 € en avril 2000."""
    pensions = _pensions(s, 1940, _annees(STATUT, 1958, 1997, plafonds))
    assert pensions[REGIME].montant == pytest.approx(9636.34, abs=0.01)


def test_cas_b_la_rente_a_cote_de_la_pension_de_droit_commun(s, plafonds):
    """Né en mars 1945, à la chambre de 1965 à 1997 (132 trimestres), au
    régime général de 1998 à 2004 (28 trimestres), parti à 60 ans en avril
    2005 : rente de 54 692 F revalorisée, 9 325,75 € ; la pension de droit
    commun sur ses seuls 28 trimestres, au taux plein, que les années de la
    chambre lui ouvrent (§ 12)."""
    lignes = _annees(STATUT, 1965, 2004, plafonds)
    pensions = _pensions(s, 1945, lignes)
    assert pensions[REGIME].montant == pytest.approx(9325.75, abs=0.01)
    assert "taux 50.000% × 28/" in pensions["regime_general"].detail


def test_le_recrute_de_1970_n_a_pas_de_rente(s, plafonds):
    pensions = _pensions(s, 1950, _annees(STATUT, 1970, 2009, plafonds), age=60.5)
    assert REGIME not in pensions
    assert "regime_general" in pensions


# -- la cotisation ---------------------------------------------------------------

def test_la_retenue_de_1995_est_de_7_35_sur_25_75(s):
    """« fixé à 25,75 p. 100, soit 18,40 p. 100 à la charge de l'employeur
    et 7,35 p. 100 à la charge de l'agent » (décret n° 91-613, art. 16-1)."""
    carriere = Carriere.depuis_releve(
        annee_naissance=1940, sexe="H",
        releve=[LigneRelevee(a, STATUT, 20000.0, 4) for a in range(1960, 1998)],
        age_liquidation=60, macro=s.macro, mois_naissance=3, jour_naissance=15)
    detail = s.constructeur.cotisation_annuelle(carriere, 1995)
    # Le compte, sous les réglages par défaut, ne porte que la part de l'agent, moins
    # la remise de 42 F par mois, jusqu'en août (article 17 du même décret).
    assert dict(detail.par_regime)[REGIME] == pytest.approx(
        detail.assiette_retenue * 0.0735 - 8 * 42 / 6.55957, rel=1e-5)


# -- les enfants (décret n° 98-183, art. 5, 4° et septième alinéa) ---------------

def _d_un_parent(s, plafonds, naissance, lignes, sexe, enfants, age=60.0):
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    naissances = [f"{naissance + 22 + 2 * k}-01" for k in range(enfants)]
    carriere = Carriere.depuis_releve(
        annee_naissance=naissance, sexe=sexe, releve=releve, age_liquidation=age,
        macro=s.macro, mois_naissance=3, jour_naissance=15, nombre_enfants=enfants,
        naissances_enfants=naissances)
    return s.scenario_actuel.calculer(carriere)


def _montants(resultat) -> dict:
    return {p.regime: p.montant for p in resultat.pensions_par_regime if p.montant}


@pytest.mark.parametrize("naissance, age", [(1940, 60.0), (1925, 60.0), (1950, 62.0)])
def test_la_rente_d_une_mere_sans_regime_general_compte_la_majoration_de_duree(
        s, plafonds, naissance, age):
    """La durée de la rente compte les « majorations de durée d'assurance
    prévues aux articles L. 351-4 et L. 351-5 [...] telles qu'elles seraient
    accordées par l'assurance vieillesse du régime général » (décret
    n° 98-183, art. 5, 4°, que l'article 7 étend à la rente différée), que la
    Cnav « impute sur la rente garantie » de l'agent féminin « déjà
    retraitée au titre du régime spécial » (34/98, § 2121), ou « si
    l'intéressée n'a jamais cotisé au régime général » (§ 2122) : 8 trimestres
    par enfant. Mère de deux enfants, trente ans à la chambre (120
    trimestres), rien ensuite, partie à 60 ans en 2000, ou en 1985 sous la
    pension supposée égale à la rente, ou à 62 ans en 2012, sous l'âge légal
    de la loi n° 2010-1330 : 120 + 16 = 136 trimestres sur 150."""
    debut = min(naissance + 20, 1966)
    lignes = _annees(STATUT, debut, debut + 29, plafonds)
    sans = _montants(_d_un_parent(s, plafonds, naissance, lignes, "F", 0, age))[REGIME]
    avec = _montants(_d_un_parent(s, plafonds, naissance, lignes, "F", 2, age))[REGIME]
    assert avec / sans == pytest.approx(136 / 120, rel=1e-9)


def test_la_majoration_de_duree_d_une_mere_passee_au_regime_general_va_a_sa_pension(s, plafonds):
    """« [S]oit sur la pension du régime général si l'intéressée a cotisé à ce
    régime avant ou après le 1er janvier 1998 » (34/98, § 2122) : la rente ne
    bouge pas, la pension du régime général prend les seize trimestres."""
    lignes = _annees(STATUT, 1965, 1997, plafonds) + _annees(PRIVE, 1998, 2004, plafonds)
    sans = _montants(_d_un_parent(s, plafonds, 1945, lignes, "F", 0))
    avec = _montants(_d_un_parent(s, plafonds, 1945, lignes, "F", 2))
    assert avec[REGIME] == pytest.approx(sans[REGIME], rel=1e-12)
    assert avec["regime_general"] > sans["regime_general"]


def test_la_majoration_de_dix_pour_cent_pour_trois_enfants(s, plafonds):
    """« La rente [...] peut être majorée en application [...] des articles
    L. 351-12 » (décret n° 98-183, art. 5, septième alinéa ; art. 7) ; « La
    majoration de 10 % pour enfants peut être attribuée dans les conditions du
    régime général » (34/98). Père de trois enfants, trente ans à la chambre :
    10 % de sa rente, servis à côté."""
    lignes = _annees(STATUT, 1960, 1989, plafonds)
    resultat = _d_un_parent(s, plafonds, 1940, lignes, "H", 3)
    rente = _montants(resultat)[REGIME]
    majoration = next(a for a in resultat.avantages_appliques if a.code == "majoration_enfants")
    assert dict(majoration.par_regime)[REGIME] == pytest.approx(0.10 * rente, rel=1e-9)


# -- la règle des enfants du 1er janvier 1998 (34/98, § 212) ---------------------

def _une_mere(s, naissance, lignes, naissances, age=60.0):
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    carriere = Carriere.depuis_releve(
        annee_naissance=naissance, sexe="F", releve=releve, age_liquidation=age,
        macro=s.macro, mois_naissance=3, jour_naissance=15,
        nombre_enfants=len(naissances), naissances_enfants=naissances)
    return _montants(s.scenario_actuel.calculer(carriere))


def test_avant_1972_la_pension_compte_deja_la_majoration_de_1998(s, plafonds):
    """La Cnav impute sur la rente de l'agent féminin « déjà retraitée au titre
    du régime spécial de l'ex-C.C.I. de Roubaix le 1er janvier 1998 » la
    majoration « (8 trimestres par enfant élevé pendant 9 ans avant l'âge de
    16 ans) » (34/98, § 2121) : la règle de 1998, et non celle de la date
    d'effet, qui ne donne rien avant 1972. Née en mars 1905, à la chambre de
    1935 à 1964, partie à 60 ans en 1965, deux enfants : 136 trimestres sur
    150 au lieu de 120."""
    lignes = _annees(STATUT, 1935, 1964, plafonds)
    sans = _une_mere(s, 1905, lignes, [])[REGIME]
    avec = _une_mere(s, 1905, lignes, ["1930-01", "1932-01"])[REGIME]
    assert avec / sans == pytest.approx(136 / 120, rel=1e-9)


def test_apres_2004_la_rente_ne_compte_pas_l_enfant_de_moins_de_neuf_ans(s, plafonds):
    """La mère qui « n'a jamais cotisé au régime général » a sa majoration sur
    la rente « selon la réglementation en vigueur au 1er janvier 1998 »
    (34/98, § 2122) : rien pour l'enfant de moins de neuf ans. Née en mars
    1945, à la chambre de 1966 à 1995, rien ensuite, partie à 60 ans en 2005,
    enfants nés en 1970 et en 2000 : 128 trimestres sur 150, et non 134."""
    lignes = _annees(STATUT, 1966, 1995, plafonds)
    sans = _une_mere(s, 1945, lignes, [])[REGIME]
    avec = _une_mere(s, 1945, lignes, ["1970-01", "2000-01"])[REGIME]
    assert avec / sans == pytest.approx(128 / 120, rel=1e-9)


def test_avant_1998_la_rente_prend_la_majoration_avant_le_regime_general(s, plafonds):
    """Pour la retraitée d'avant 1998 déjà pensionnée du régime général, la
    majoration « avait été laissée à la charge de l'ex-régime spécial en
    application de l'article R.173-15 », et la Cnav l'impute sur la rente
    (34/98, § 2121). Née en mars 1930, au régime général de 1950 à 1959, à la
    chambre de 1960 à 1989, partie à 60 ans en 1990, deux enfants : la rente
    passe de 120 à 136 trimestres, la pension du régime général ne bouge
    pas."""
    lignes = _annees(PRIVE, 1950, 1959, plafonds) + _annees(STATUT, 1960, 1989, plafonds)
    sans = _une_mere(s, 1930, lignes, [])
    avec = _une_mere(s, 1930, lignes, ["1955-01", "1957-01"])
    assert avec[REGIME] / sans[REGIME] == pytest.approx(136 / 120, rel=1e-9)
    assert avec["regime_general"] == pytest.approx(sans["regime_general"], rel=1e-12)


# -- la pension d'avant 1998 convertie en rente au 1er janvier 1998 ----------------

def _pension_d_avant_1998(s, plafonds, sexe, naissances):
    """Née ou né en mars 1930, à la chambre de 1960 à 1989 (120 trimestres),
    rien ensuite, parti à 60 ans en avril 1990 : la ligne d'avant 1998."""
    lignes = _annees(STATUT, 1960, 1989, plafonds)
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    carriere = Carriere.depuis_releve(
        annee_naissance=1930, sexe=sexe, releve=releve, age_liquidation=60.0,
        macro=s.macro, mois_naissance=3, jour_naissance=15,
        nombre_enfants=len(naissances), naissances_enfants=naissances)
    resultat = s.scenario_actuel.calculer(carriere)
    return next(p for p in resultat.pensions_par_regime if p.regime == REGIME)


def _servie(s, pension, jusqu_a):
    """Le montant servi à ``jusqu_a`` d'une pension prenant effet en avril 1990."""
    from facade import PensionServie
    coefficient, _, _ = PensionServie(s).coefficient(
        pension, 1990, datetime.date(1990, 4, 1), jusqu_a, None)
    return pension.montant * coefficient


@pytest.mark.parametrize("sexe, naissances, trimestres", [
    ("H", [], 120), ("F", ["1955-01", "1957-01"], 136)])
def test_la_pension_d_avant_1998_est_servie_en_rente_au_1er_janvier_1998(
        s, plafonds, sexe, naissances, trimestres):
    """Les titulaires au 31 décembre 1997 d'une pension de retraite du régime
    spécial « ont droit, au 1er janvier 1998, à une rente à jouissance
    immédiate [...] s'ils sont âgés d'au moins soixante ans à cette dernière
    date », de « 62 150 F » pour cent cinquante trimestres, en
    cent-cinquantièmes au-dessous (décret n° 98-183, art. 5), soit 9 474,71 €,
    revalorisée « par les coefficients applicables aux pensions du régime
    général parus postérieurement au 1er janvier 1998 » (circulaire Cnav
    n° 34/98, § 325) : non le 1,011 du 1er janvier 1998, mais le 1,012 du
    1er janvier 1999 (arrêté du 29 décembre 1998). Parti en avril 1990 après
    120 trimestres ; la mère de deux enfants en compte 136 (§ 2121)."""
    pension = _pension_d_avant_1998(s, plafonds, sexe, naissances)
    rente = 9474.71 * trimestres / 150
    assert _servie(s, pension, datetime.date(1998, 1, 1)) == pytest.approx(rente, rel=1e-9)
    assert _servie(s, pension, datetime.date(1998, 12, 31)) == pytest.approx(rente, rel=1e-9)
    assert _servie(s, pension, datetime.date(1999, 1, 1)) == pytest.approx(
        rente * 1.012, rel=1e-9)


@pytest.mark.parametrize("statut", [STATUT, "agent_compagnie_generale_eaux"])
def test_l_agent_ne_demande_sa_pension_qu_a_soixante_ans(statut):
    """[HYPOTHÈSE] La pension d'avant le transfert s'ouvre à l'âge de la rente qui la
    remplace, soixante ans (décret n° 98-183, art. 5 ; décret n° 91-408, art. 10, à la
    Compagnie générale des eaux). Né en mars 1920, il n'a rien à demander en 1975."""
    demande = {"age_reference": "fixe_apres_bascule", "bascule": "2026", "conversion_acquis": "reference",
               "emploi": "cor_2026", "enfants": "0", "euros": "2026",
               "indexation": "triple_lock_inverse", "primes": "0", "profil": "plat",
               "projection": "cor_reference", "salaire": "1", "sexe": "H", "stock": "prix",
               "table": "unisexe", "statut": statut, "naissance": "1920-03-15", "debut": "25"}
    servis, refus = SCENARIO_ACTUEL_DU_PORTAGE(
        [{"cle": age, "requete": {**demande, "liquidation": age}} for age in ("55", "60")], None)
    assert refus == {}
    assert not servis["55"]["actuel"]["liquidation_ouverte"]
    assert servis["60"]["actuel"]["liquidation_ouverte"]


def test_avant_1998_la_pension_du_regime_special_suit_les_prix(s, plafonds):
    """[HYPOTHÈSE] Le règlement de 1911 n'est pas lu : la pension, supposée
    égale à la rente ramenée par les prix à sa date d'effet, suit les prix
    jusqu'au transfert, où elle devient la rente."""
    pension = _pension_d_avant_1998(s, plafonds, "H", [])
    assert _servie(s, pension, datetime.date(1995, 12, 31)) == pytest.approx(
        pension.montant * s.macro.coefficient_prix(1990, 1995), rel=1e-9)
