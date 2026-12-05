"""La Compagnie générale des eaux au texte : la rente du régime général.

Fiche préparée le 24 novembre 2026 hors du dépôt (dossier du projet
`architecture/compagnie-generale-des-eaux/`), complétée le 29, intégrée le
3 décembre. Chaque valeur attendue vient du texte ou du calcul posé à la main
de la fiche (`outils/rente_cge.py`, qui ne lit rien du moteur), jamais de ce
que rend le code :

- 64 650 F par an pour cent cinquante trimestres validés depuis le
  1er juillet 1930, « à autant de cent-cinquantièmes » au-dessous (décret
  n° 91-408, art. 10), soit « 129 300 F x 50 x n / 100 X 150 » (circulaire
  Cnav n° 49/91, § 21), quel que soit le salaire ; 64 650 F / 6,55957 =
  9 855,83 €.
- Revalorisée « dans les mêmes conditions que celles fixées pour les
  pensions de vieillesse du régime général » (art. 10, huitième alinéa),
  par leurs coefficients « parus postérieurement au 1er janvier 1991 »
  (83/91, § 125), non par les prix.
- Différée « quelle que soit la durée de leurs services » (83/91, § 121),
  elle entre en jouissance avec la pension du régime général (art. 12), à
  côté d'elle ; les trimestres de la compagnie comptent pour le taux plein
  (49/91, § 12).
- Le régime prend fin au 1er janvier 1991 (loi n° 91-73, art. 17) ; la
  retenue de l'agent est de 7 % en 1984, 8,9 % en 1989 (arrêtés des
  25 janvier 1984 et 29 décembre 1988, lus au fac-similé du JO).
"""

from __future__ import annotations

import csv
import datetime
from types import SimpleNamespace

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

from facade import Carriere, Simulateur

STATUT = "agent_compagnie_generale_eaux"
REGIME = "compagnie_generale_eaux"
PRIVE = "salarie_prive_non_cadre"


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def plafonds() -> dict[int, float]:
    with open(RACINE_DONNEES / "reference" / "macro" / "plafond_securite_sociale.csv", encoding="utf-8") as f:
        lignes = [l for l in csv.reader(x for x in f if x.strip() and not x.startswith("#"))]
    return {int(l[0]): float(l[1]) for l in lignes if l[0][:1].isdigit()}


def _pensions(s, naissance, lignes, age=60.0) -> dict:
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    carriere = Carriere.depuis_releve(
        annee_naissance=naissance, sexe="H", releve=releve, age_liquidation=age,
        macro=s.macro, mois_naissance=3, jour_naissance=15)
    return {p.regime: p for p in s.scenario_actuel.calculer(carriere).pensions_par_regime
            if p.montant}


def _annees(statut, debut, fin, plafonds, part=0.8):
    return [(a, statut, part * plafonds[a]) for a in range(debut, fin + 1)]


# -- le statut -------------------------------------------------------------------

def test_les_annees_de_la_compagnie_vont_au_seul_regime_special(s):
    assert set(s.affiliations.regimes(STATUT, 1980, 1950)) == {REGIME}


def test_depuis_1991_le_regime_general_et_l_arrco(s):
    """Loi n° 91-73, art. 17, I : le régime prend fin au 1er janvier 1991."""
    for annee in (1991, 2000, 2020):
        assert set(s.affiliations.regimes(STATUT, annee, 1950)) == set(
            s.affiliations.regimes(PRIVE, annee, 1950))


# -- la rente --------------------------------------------------------------------

def test_l_agent_en_poste_en_1990_rente_et_pension_de_droit_commun(s, plafonds):
    """Né en mars 1935, à la compagnie de 1955 à 1990 (144 trimestres), au
    régime général de 1991 à 1994 (16), parti à 60 ans en avril 1995 :
    62 064 F au 1er janvier 1991, 9 461,59 €, × 1,083727 = 10 253,78 € ; la
    pension du régime général sur ses seuls 16 trimestres, au taux plein."""
    lignes = _annees(STATUT, 1955, 1990, plafonds) + _annees(PRIVE, 1991, 1994, plafonds)
    pensions = _pensions(s, 1935, lignes)
    assert pensions[REGIME].montant == pytest.approx(10253.78, abs=0.01)
    assert "144/150" in pensions[REGIME].detail
    assert "taux 50.000% × 16/" in pensions["regime_general"].detail


def test_cent_cinquante_trimestres_au_plus(s, plafonds):
    """À la compagnie de 1950 à 1990 (164 trimestres) : 64 650 F, la rente
    entière, 10 681,03 € en avril 1995 (décret, art. 10, sixième alinéa)."""
    pensions = _pensions(s, 1935, _annees(STATUT, 1950, 1990, plafonds))
    assert pensions[REGIME].montant == pytest.approx(10681.03, abs=0.01)


def test_la_rente_ne_depend_pas_du_salaire(s, plafonds):
    """Forfaitaire : à 50 % comme à 100 % du plafond, la même rente."""
    basse = _pensions(s, 1935, _annees(STATUT, 1955, 1990, plafonds, 0.5))[REGIME]
    haute = _pensions(s, 1935, _annees(STATUT, 1955, 1990, plafonds, 1.0))[REGIME]
    assert basse.montant == pytest.approx(haute.montant)
    assert basse.montant == pytest.approx(10253.78, abs=0.01)


def test_le_partant_de_1970_a_sa_rente_differee_et_le_taux_plein(s, plafonds):
    """Né en mars 1940, à la compagnie de 1960 à 1969 (40 trimestres), puis
    salarié du privé de 1970 à 1999 (120), pension en avril 2000 : 17 240 F
    au 1er janvier 1991, × 1,156017 = 3 038,27 € (83/91, § 121, « quelle que
    soit la durée de leurs services ») ; 160 trimestres tous régimes, le taux
    plein, que les trimestres de la compagnie lui ouvrent (49/91, § 12)."""
    lignes = _annees(STATUT, 1960, 1969, plafonds) + _annees(PRIVE, 1970, 1999, plafonds)
    pensions = _pensions(s, 1940, lignes)
    assert pensions[REGIME].montant == pytest.approx(3038.27, abs=0.01)
    assert "taux 50.000% × 120/" in pensions["regime_general"].detail


# -- la cotisation ---------------------------------------------------------------

@pytest.mark.parametrize("annee, retenue", [(1985, 0.07), (1989, 0.089)])
def test_la_retenue_de_l_agent(s, annee, retenue):
    """« 7 p. 100 » sur les traitements dus depuis le 1er janvier 1984
    (arrêté du 25 janvier 1984) ; 8,9 % depuis le 1er janvier 1989 (arrêté du
    29 décembre 1988) ; l'allocation de la compagnie n'est pas publiée."""
    carriere = Carriere.depuis_releve(
        annee_naissance=1935, sexe="H",
        releve=[LigneRelevee(a, STATUT, 20000.0, 4) for a in range(1955, 1991)],
        age_liquidation=60, macro=s.macro, mois_naissance=3, jour_naissance=15)
    detail = s.constructeur.cotisation_annuelle(carriere, annee)
    assert dict(detail.par_regime)[REGIME] == pytest.approx(
        detail.assiette_retenue * retenue, rel=1e-5)


# -- la rente servie -------------------------------------------------------------

@pytest.mark.parametrize("regime, depart, fin, attendu", [
    # Effet au 1er janvier 1991 : la rente « liquidée au 1er janvier 1991 »
    # (art. 12) ne prend que le 1,008 du 1er juillet (loi n° 91-738).
    (REGIME, datetime.date(1991, 1, 1), datetime.date(1991, 12, 31), 1.008),
    # Effet au 1er juillet 1995 : le 1,005 de ce jour est déjà au forfait,
    # porté « jusqu'à la date d'entrée en jouissance » (83/91, § 125).
    (REGIME, datetime.date(1995, 7, 1), datetime.date(1995, 12, 31), 1.0),
    # À Roubaix, la rente « au 1er janvier 1998 » (décret n° 98-183, art. 5)
    # ne prend pas le 1,011 de ce jour, mais le 1,012 du 1er janvier 1999.
    ("cci_roubaix", datetime.date(1998, 1, 1), datetime.date(1999, 12, 31), 1.012),
    # Effet au 1er janvier 1999 : le 1,012 de ce jour est déjà au forfait.
    ("cci_roubaix", datetime.date(1999, 1, 1), datetime.date(1999, 12, 31), 1.0),
])
def test_le_coefficient_du_jour_d_effet_n_est_pas_servi_deux_fois(
        s, regime, depart, fin, attendu):
    """Le forfait est porté à la liquidation par les coefficients des pensions
    jusqu'au mois d'effet compris (`forfaitALaLiquidation`) ; servi, il suit
    ceux d'après, comme une pension du régime général, sans recompter celui
    du jour d'effet."""
    from facade import PensionServie
    pension = SimpleNamespace(regime=regime, type_calcul="forfaitaire")
    coefficient, regle, _ = PensionServie(s).coefficient(
        pension, depart.year, depart, fin, None)
    assert coefficient == pytest.approx(attendu, rel=1e-12)
    assert regle == "regime_general"


def test_la_majoration_de_dix_pour_cent_pour_trois_enfants(s, plafonds):
    """La rente « est assortie, le cas échéant, des majorations visées aux
    articles L. 351-10 (premier alinéa), L. 351-12 » (décret n° 91-408,
    art. 10, septième alinéa) : « la majoration de 10% pour enfants peut être
    attribuée dans les conditions du régime général » (83/91, § 1121 D).
    Le cas du premier test, père de trois enfants : 10 % de 10 253,78 €,
    1 025,38 €, servis à côté de la rente."""
    lignes = _annees(STATUT, 1955, 1990, plafonds) + _annees(PRIVE, 1991, 1994, plafonds)
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    carriere = Carriere.depuis_releve(
        annee_naissance=1935, sexe="H", releve=releve, age_liquidation=60.0,
        macro=s.macro, mois_naissance=3, jour_naissance=15, nombre_enfants=3,
        naissances_enfants=["1960-01", "1962-01", "1964-01"])
    resultat = s.scenario_actuel.calculer(carriere)
    majoration = next(a for a in resultat.avantages_appliques if a.code == "majoration_enfants")
    assert dict(majoration.par_regime)[REGIME] == pytest.approx(1025.38, abs=0.01)


# -- la majoration de durée pour enfants (art. 10, 4°) -----------------------------

def _rente_d_une_mere(s, plafonds, lignes, enfants) -> dict:
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    naissances = ["1958-01", "1960-01", "1962-01"][:enfants]
    carriere = Carriere.depuis_releve(
        annee_naissance=1935, sexe="F", releve=releve, age_liquidation=60.0,
        macro=s.macro, mois_naissance=3, jour_naissance=15, nombre_enfants=enfants,
        naissances_enfants=naissances)
    return {p.regime: p.montant for p in s.scenario_actuel.calculer(carriere).pensions_par_regime
            if p.montant}


def test_la_rente_d_une_mere_sans_regime_general_compte_la_majoration_de_duree(s, plafonds):
    """La durée de la rente compte les « majorations de durée d'assurance
    visées aux articles L. 351-4 et L. 351-5 [...] telles qu'elles seraient
    accordées par l'assurance vieillesse du régime général » (décret
    n° 91-408, art. 10, 4°), imputées « sur la rente garantie [...] si
    l'intéressée n'a jamais cotisé au régime général » (49/91, § 21) :
    8 trimestres par enfant. Mère de deux enfants (la majoration de 10 % en
    veut trois), à la compagnie de 1955 à 1980, rien ensuite : 104 + 16 =
    120 trimestres, au lieu de 104, sur 150."""
    lignes = _annees(STATUT, 1955, 1980, plafonds)
    sans = _rente_d_une_mere(s, plafonds, lignes, 0)[REGIME]
    avec = _rente_d_une_mere(s, plafonds, lignes, 2)[REGIME]
    assert avec / sans == pytest.approx(120 / 104, rel=1e-9)


def test_la_majoration_de_duree_d_une_mere_passee_au_regime_general_va_a_sa_pension(s, plafonds):
    """« [L]a majoration est imputée : - soit sur la pension du régime général
    si l'intéressée a cotisé à ce régime avant ou après le 1er janvier 1991 »
    (49/91, § 21) : la rente ne bouge pas, la pension du régime général
    prend les seize trimestres."""
    lignes = _annees(STATUT, 1955, 1980, plafonds) + _annees(PRIVE, 1991, 1994, plafonds)
    sans = _rente_d_une_mere(s, plafonds, lignes, 0)
    avec = _rente_d_une_mere(s, plafonds, lignes, 2)
    assert avec[REGIME] == pytest.approx(sans[REGIME], rel=1e-12)
    assert avec["regime_general"] > sans["regime_general"]


def test_un_autre_regime_aligne_porte_la_majoration_avant_la_rente(s, plafonds):
    """La majoration n'entre à la rente que « sous réserve de ne pouvoir être
    prise[s] en compte au titre [...] d'un autre régime de sécurité sociale
    par application des règles de coordination » (art. 10, après le 4°) ;
    « à la condition qu'elles ne soient pas susceptibles d'être validées par
    le régime général ou un autre régime de retraite » (49/91, § 19).
    Salariée agricole de 1950 à 1954, puis à la compagnie : la rente reste à
    104/150, quelle que soit la dernière affiliation."""
    lignes = (_annees("salarie_agricole", 1950, 1954, plafonds)
              + _annees(STATUT, 1955, 1980, plafonds))
    sans = _rente_d_une_mere(s, plafonds, lignes, 0)
    avec = _rente_d_une_mere(s, plafonds, lignes, 2)
    assert avec[REGIME] == pytest.approx(sans[REGIME], rel=1e-12)
    assert avec["msa_salaries"] > sans["msa_salaries"]


# -- la pension d'avant 1991 : la rente qui la remplace, avec ses enfants --------

def _pensions_d_avant_1991(s, plafonds, sexe, enfants) -> dict:
    """Née ou né en mars 1925, à la compagnie de 1955 à 1984 (120 trimestres),
    rien ensuite, parti à 60 ans en avril 1985 : la ligne d'avant 1991."""
    lignes = _annees(STATUT, 1955, 1984, plafonds)
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    naissances = ["1950-01", "1952-01", "1954-01"][:enfants]
    carriere = Carriere.depuis_releve(
        annee_naissance=1925, sexe=sexe, releve=releve, age_liquidation=60.0,
        macro=s.macro, mois_naissance=3, jour_naissance=15, nombre_enfants=enfants,
        naissances_enfants=naissances)
    return s.scenario_actuel.calculer(carriere)


def test_avant_1991_la_pension_d_une_mere_compte_la_majoration_de_duree(s, plafonds):
    """La ligne d'avant 1991 suppose à la pension la valeur de la rente qui la
    remplace (version `regime_special`, supposée). Cette rente, la Cnav y
    « impute [...] la majoration de durée d'assurance (8 trimestres par enfant
    élevé pendant 9 ans avant l'âge de 16 ans) [...] lorsqu'il s'agit d'un
    agent féminin déjà retraitée au titre du régime spécial de la CGE avant le
    1er janvier 1991 » (49/91, § 21, 1). Mère de deux enfants, sans régime
    général : 120 + 16 = 136 trimestres, au lieu de 120, sur 150."""
    def rente(enfants):
        resultat = _pensions_d_avant_1991(s, plafonds, "F", enfants)
        return next(p.montant for p in resultat.pensions_par_regime if p.regime == REGIME)
    assert rente(2) / rente(0) == pytest.approx(136 / 120, rel=1e-9)


def test_avant_1991_la_majoration_de_dix_pour_cent_pour_trois_enfants(s, plafonds):
    """La rente des titulaires d'une pension au 31 décembre 1990 « est
    assortie, le cas échéant, des majorations visées aux articles L. 351-10
    (premier alinéa), L. 351-12 » (décret n° 91-408, art. 10, septième
    alinéa) : la pension qu'elle remplace aussi. Père de trois enfants : 10 %
    de sa pension, servis à côté."""
    resultat = _pensions_d_avant_1991(s, plafonds, "H", 3)
    pension = next(p.montant for p in resultat.pensions_par_regime if p.regime == REGIME)
    majoration = next(a for a in resultat.avantages_appliques if a.code == "majoration_enfants")
    assert dict(majoration.par_regime)[REGIME] == pytest.approx(0.10 * pension, rel=1e-9)


# -- la règle des enfants du 1er janvier 1991 (49/91, § 21) ----------------------

def _une_mere(s, naissance, lignes, naissances, age=60.0):
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    carriere = Carriere.depuis_releve(
        annee_naissance=naissance, sexe="F", releve=releve, age_liquidation=age,
        macro=s.macro, mois_naissance=3, jour_naissance=15,
        nombre_enfants=len(naissances), naissances_enfants=naissances)
    return {p.regime: p.montant for p in s.scenario_actuel.calculer(carriere).pensions_par_regime
            if p.montant}


def test_avant_1972_la_pension_compte_deja_la_majoration_de_1991(s, plafonds):
    """La Cnav impute sur la rente de l'agent féminin « déjà retraitée au titre
    du régime spécial de la CGE avant le 1er janvier 1991 » la majoration
    « (8 trimestres par enfant élevé pendant 9 ans avant l'âge de 16 ans) »
    (49/91, § 21, 1) : la règle de 1991, quelle que soit la date de départ, et
    non celle de la date d'effet, qui ne donne rien avant 1972 (loi
    n° 71-1132). Née en mars 1905, à la compagnie de 1935 à 1964, partie à
    60 ans en 1965, deux enfants nés en 1930 et 1932 : 136 trimestres sur
    150 au lieu de 120."""
    lignes = _annees(STATUT, 1935, 1964, plafonds)
    sans = _une_mere(s, 1905, lignes, [])[REGIME]
    avec = _une_mere(s, 1905, lignes, ["1930-01", "1932-01"])[REGIME]
    assert avec / sans == pytest.approx(136 / 120, rel=1e-9)


def test_apres_2004_la_rente_ne_compte_pas_l_enfant_de_moins_de_neuf_ans(s, plafonds):
    """La mère qui « n'a jamais cotisé au régime général » a sa majoration sur
    la rente « selon la réglementation en vigueur au 1er janvier 1991 »
    (49/91, § 21, 2) : 8 trimestres par enfant élevé neuf ans avant ses seize
    ans, rien pour l'enfant plus jeune, quand la règle de 2004 lui en
    donnerait un par année d'éducation. Née en mars 1945, à la compagnie de
    1961 à 1990, rien ensuite, partie à 60 ans en 2005, enfants nés en 1970
    et en 2000 : 128 trimestres sur 150, et non 134."""
    lignes = _annees(STATUT, 1961, 1990, plafonds)
    sans = _une_mere(s, 1945, lignes, [])[REGIME]
    avec = _une_mere(s, 1945, lignes, ["1970-01", "2000-01"])[REGIME]
    assert avec / sans == pytest.approx(128 / 120, rel=1e-9)


def test_avant_1991_la_rente_prend_la_majoration_avant_le_regime_general(s, plafonds):
    """Pour la retraitée d'avant 1991 déjà pensionnée du régime général, « la
    majoration de durée d'assurance avait été laissée à la charge de
    l'ex-régime spécial en application de l'art. R. 173-15 », et la Cnav
    l'impute sur la rente (49/91, § 21, 1). Née en mars 1925, au régime
    général de 1946 à 1954, à la compagnie de 1955 à 1984, partie à 60 ans en
    1985, deux enfants : la rente passe de 120 à 136 trimestres, la pension
    du régime général ne bouge pas."""
    lignes = _annees(PRIVE, 1946, 1954, plafonds) + _annees(STATUT, 1955, 1984, plafonds)
    sans = _une_mere(s, 1925, lignes, [])
    avec = _une_mere(s, 1925, lignes, ["1950-01", "1952-01"])
    assert avec[REGIME] / sans[REGIME] == pytest.approx(136 / 120, rel=1e-9)
    assert avec["regime_general"] == pytest.approx(sans["regime_general"], rel=1e-12)



def _rente_a_64_ans(s, plafonds, annee_naissance):
    """La rente d'un agent de 1988 à 1990, puis salarié du privé, parti à
    64 ans en avril de l'année de ses 64 ans."""
    lignes = _annees(STATUT, 1988, 1990, plafonds) + [
        (a, PRIVE, 30000.0) for a in range(1991, annee_naissance + 64)]
    return _pensions(s, annee_naissance, lignes, age=64.0)[REGIME].montant


@pytest.mark.parametrize("naissance", [1963, 1970])
def test_au_dela_de_la_derniere_revalorisation_parue_la_rente_suit_les_prix(
        s, plafonds, naissance):
    """Au-delà de la dernière revalorisation parue (1er janvier 2026), le
    modèle projette les pensions par les prix (`commeLesPensions`) : la rente
    d'un agent parti à 64 ans en avril vaut celle d'un agent né un an plus
    tôt, portée par les prix de l'année. Avril 2027 contre avril 2026 tient
    l'ancre de la prolongation ; avant la correction, la rente restait figée
    à son niveau de 2026."""
    plus_tot = _rente_a_64_ans(s, plafonds, naissance - 1)
    prix = s.macro.coefficient_prix(naissance + 63, naissance + 64)
    assert prix > 1.0
    assert _rente_a_64_ans(s, plafonds, naissance) == pytest.approx(plus_tot * prix, rel=1e-9)


def test_la_rente_liquidee_en_2020_prend_la_tranche_basse_de_2020(s, plafonds):
    """La rente, moins de 2 000 € par mois, prend 1 % au 1er janvier 2020, non
    0,3 % (loi n° 2019-1446, art. 81) : avril 2020 contre avril 2019."""
    assert _rente_a_64_ans(s, plafonds, 1956) == pytest.approx(
        _rente_a_64_ans(s, plafonds, 1955) * 1.01, rel=1e-9)


# -- la pension d'avant 1991 convertie en rente au 1er janvier 1991 ----------------

def _servie(s, pension, jusqu_a):
    """Le montant servi à ``jusqu_a`` d'une pension prenant effet en avril 1985."""
    from facade import PensionServie
    coefficient, _, _ = PensionServie(s).coefficient(
        pension, 1985, datetime.date(1985, 4, 1), jusqu_a, None)
    return pension.montant * coefficient


@pytest.mark.parametrize("sexe, enfants, trimestres", [("H", 0, 120), ("F", 2, 136)])
def test_la_pension_d_avant_1991_est_servie_en_rente_au_1er_janvier_1991(
        s, plafonds, sexe, enfants, trimestres):
    """« Les agents de la CGE, titulaires au 31 décembre 1990 d'une pension de
    retraite servie par le régime spécial qui sont âgés de 60 ans au moins au
    1er janvier 1991 ont droit à une rente garantie », point de départ « 1er
    janvier 1991 », d'un montant « 129 300 F x 50 x n / 100 X 150 » (83/91,
    § 111 ; 49/91, § 21), 9 855,83 € pour cent cinquante trimestres,
    revalorisé par les coefficients « parus postérieurement au 1er janvier
    1991 » (83/91, § 125) : le 1,008 du 1er juillet 1991 (loi n° 91-738).
    Parti en avril 1985 après 120 trimestres ; la mère de deux enfants en
    compte 136 (49/91, § 21, 1)."""
    resultat = _pensions_d_avant_1991(s, plafonds, sexe, enfants)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == REGIME)
    rente = 9855.83 * trimestres / 150
    assert _servie(s, pension, datetime.date(1991, 1, 1)) == pytest.approx(rente, rel=1e-9)
    assert _servie(s, pension, datetime.date(1991, 12, 31)) == pytest.approx(
        rente * 1.008, rel=1e-9)


def test_avant_1991_la_pension_du_regime_special_suit_les_prix(s, plafonds):
    """[HYPOTHÈSE] Le règlement des retraites n'est pas lu : la pension,
    supposée égale à la rente ramenée par les prix à sa date d'effet, suit
    les prix jusqu'au transfert, où elle devient la rente."""
    resultat = _pensions_d_avant_1991(s, plafonds, "H", 0)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == REGIME)
    assert _servie(s, pension, datetime.date(1988, 12, 31)) == pytest.approx(
        pension.montant * s.macro.coefficient_prix(1985, 1988), rel=1e-9)
