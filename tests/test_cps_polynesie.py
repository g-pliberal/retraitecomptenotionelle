"""La Caisse de prévoyance sociale de Polynésie française : ses deux tranches,
au jour de l'entrée en jouissance, et ses cotisations, à l'année de revenu.

Chaque valeur attendue vient du texte — les délibérations n° 67-110, 87-11 et
95-180, les lois du pays n° 2012-22 et 2019-6, les arrêtés de taux et de
plafond, lus sur LexPol le 24 novembre 2026 (fiches cps_polynesie_*) —, ou d'un
calcul posé à la main sur lui, jamais de ce que rend le moteur. Un franc CFP
vaut 8,38 euros les mille, parité fixe depuis 1949 ; un plafond annuel est la
somme des plafonds mensuels de l'année.
"""

from __future__ import annotations

import pytest

from facade import Simulateur, liquider, ouvrir
from outils_pont import catalogue_du_portage

TRANCHE_A = "cps_polynesie"
TRANCHE_B = "cps_polynesie_tranche_b"
PARITE = 8.38 / 1000


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _periode(simulateur, code, jour):
    return simulateur.catalogue[code].a_la_date(jour)


def _bornes(code, annee, pss):
    """Les bornes de l'assiette, en euros, telles que le site les lit au 1er juillet."""
    periode = catalogue_du_portage().obtenir(code).a_la_date(f"{annee}-07-01")
    return tuple(periode.bornes_assiette_en_euros(pss, annee))


def _en_euros(francs_par_mois, mois=12):
    return round(francs_par_mois * mois * PARITE, 2)


# -- la tranche A, au jour de l'entrée en jouissance ------------------------------

@pytest.mark.parametrize("jour, attendu", [
    # Délibération n° 67-110, art. 2 : 60 ans, dès 55 ans abattu de 1,25 % par
    # trimestre ; 1,7 % par année, soit 70 % pour 165 trimestres.
    ("1980-06-01", dict(age_ouverture=55.0, age_taux_plein=60.0,
                        duree_requise_trimestres=165, decote_par_trimestre=0.0125)),
    # Délibération n° 87-11 AT, art. 5 : dès 50 ans avec quinze ans, 10 %
    # forfaitaires, un seul trimestre de décote à 10 %.
    ("1990-06-01", dict(age_ouverture=60.0, age_ouverture_services=50.0,
                        services_ouverture_annees=15.0, duree_requise_trimestres=140,
                        decote_par_trimestre=0.10, decote_trimestres_maximum=1)),
    # Délibération n° 96-11 du 18 janvier 1996 : 0,25 % par trimestre manquant
    # pour 60 ans, quarante trimestres au plus de 50 à 60 ans.
    ("2005-06-01", dict(age_ouverture_services=50.0, services_ouverture_annees=15.0,
                        decote_par_trimestre=0.0025, decote_trimestres_maximum=None)),
    # Arrêté n° 1434 CM du 24 septembre 2012 : 0,75 % depuis le 1er octobre.
    ("2012-11-16", dict(age_ouverture_services=50.0, services_ouverture_annees=15.0,
                        decote_par_trimestre=0.0075)),
    # Loi du pays n° 2012-22, art. LP 1er, 3 et 6 : 52 ans et vingt ans de
    # cotisation pour les pensions entrées en jouissance après sa publication,
    # un semestre de plus chaque année « à compter du 1er janvier 2012 » ; la
    # caisse compte ce premier semestre : 52 ans et demi au 1er décembre 2012,
    # 53 ans en 2013, 55 ans en 2017 (COSR, rapport de 2020, p. 33).
    ("2012-11-17", dict(age_ouverture_services=52.5, services_ouverture_annees=20.0,
                        decote_par_trimestre=0.0075)),
    ("2013-01-01", dict(age_ouverture_services=53.0, decote_par_trimestre=0.0075)),
    ("2014-05-31", dict(age_ouverture_services=53.5, decote_par_trimestre=0.0075)),
    # Arrêté n° 558 CM du 2 avril 2014 : 2 % par trimestre depuis le 1er juin.
    ("2014-06-01", dict(age_ouverture_services=53.5, decote_par_trimestre=0.02)),
    ("2015-01-01", dict(age_ouverture_services=54.0, decote_par_trimestre=0.02)),
    ("2016-01-01", dict(age_ouverture_services=54.5, decote_par_trimestre=0.02)),
    ("2017-01-01", dict(age_ouverture_services=55.0, decote_par_trimestre=0.02)),
    ("2019-06-30", dict(age_ouverture=60.0, age_taux_plein=60.0,
                        decote_par_trimestre=0.02)),
    # Loi du pays n° 2019-6, art. LP 4 ; arrêté n° 993 CM, art. 5 et 36 : l'âge
    # légal, 0,5 % par trimestre manquant à la durée suffisante, levé à 65 ans ;
    # par anticipation (LP 4-4 et LP 4-5, arrêté, art. 2), dès 57 ans avec 25
    # années, 30 en 2020, 33 depuis 2023.
    ("2019-07-01", dict(age_ouverture=60.0, age_ouverture_services=57.0,
                        services_ouverture_annees=25.0, age_taux_plein=65.0,
                        duree_requise_trimestres=140, decote_par_trimestre=0.005,
                        decote_par_la_duree_seule=True, decote_trimestres_maximum=None)),
    ("2020-06-01", dict(age_ouverture=60.5, duree_requise_trimestres=143,
                        services_ouverture_annees=30.0)),
    ("2021-06-01", dict(age_ouverture=61.0, duree_requise_trimestres=146,
                        services_ouverture_annees=31.0)),
    ("2022-06-01", dict(age_ouverture=61.5, duree_requise_trimestres=149,
                        services_ouverture_annees=32.0)),
    ("2024-07-01", dict(age_ouverture=62.0, age_ouverture_services=57.0,
                        services_ouverture_annees=33.0, age_taux_plein=65.0,
                        duree_requise_trimestres=152, decote_par_la_duree_seule=True)),
])
def test_la_tranche_a_suit_le_texte_du_jour_de_l_entree_en_jouissance(simulateur, jour, attendu):
    periode = _periode(simulateur, TRANCHE_A, jour)
    for champ, valeur in attendu.items():
        assert getattr(periode, champ) == pytest.approx(valeur), (jour, champ)
    assert periode.taux_plein == pytest.approx(0.70)


def test_la_tranche_b_nait_en_1996_et_suit_la_tranche_a_depuis_juillet_2019(simulateur):
    """Délibération n° 95-180 AT, art. 1er : le régime est institué « à compter du
    1er janvier 1996 » ; depuis la loi du pays n° 2019-6, les conditions de la
    tranche A, et un abattement plafonné à 30 % (arrêté n° 993 CM, art. 20),
    soixante trimestres à 0,5 %."""
    assert simulateur.catalogue[TRANCHE_B].creation == 1996
    # Art. 2 : par anticipation, « avec la pension de base » et cinq années de
    # cotisation, 0,25 % par trimestre manquant pour 60 ans ; 2 % depuis
    # l'arrêté n° 2048 CM, au 1er janvier 2015.
    for jour, age, decote in (("2005-06-01", 50.0, 0.0025), ("2014-06-01", 53.5, 0.0025),
                              ("2016-06-01", 54.5, 0.02), ("2019-06-30", 55.0, 0.02)):
        avant = _periode(simulateur, TRANCHE_B, jour)
        assert avant.age_ouverture == pytest.approx(60.0)
        assert avant.age_ouverture_services == pytest.approx(age), jour
        assert avant.services_ouverture_annees == pytest.approx(5.0)
        assert avant.decote_par_trimestre == pytest.approx(decote), jour
        assert not avant.decote_par_la_duree_seule
    for jour, age, duree in (("2019-07-01", 60.0, 140), ("2024-07-01", 62.0, 152)):
        periode = _periode(simulateur, TRANCHE_B, jour)
        assert periode.age_ouverture == pytest.approx(age)
        assert periode.age_taux_plein == pytest.approx(65.0)
        assert periode.duree_requise_trimestres == duree
        assert periode.decote_par_trimestre == pytest.approx(0.005)
        assert periode.decote_par_la_duree_seule
        assert periode.decote_trimestres_maximum == 60


# -- l'abattement, compté par le moteur ------------------------------------------

def _carriere(simulateur, naissance, age_debut, age_liquidation):
    return simulateur.carriere_simple(annee_naissance=naissance, sexe="H",
                                      affiliation="salarie_polynesie",
                                      age_debut=age_debut, age_liquidation=age_liquidation)


def test_depuis_2019_l_abattement_se_compte_sur_la_seule_duree(simulateur):
    """Arrêté n° 993 CM, art. 5 et 36 : en 2024, à 62 ans avec trente années, 32
    trimestres manquent aux 152 de la durée suffisante, soit 16 % — et 70 % ×
    120 / 152 × 0,84 = 46,42 % du salaire de référence, 92 842 F pour un
    salaire de référence de 200 000 F. À 65 ans, plus rien. Avec dix années, 112
    trimestres en tranche A, sans plafond écrit, et 60 en tranche B (30 %)."""
    scenario = simulateur.scenario_actuel
    carriere = _carriere(simulateur, 1962, 32, 62)
    for code, court in ((TRANCHE_A, 112.0), (TRANCHE_B, 60.0)):
        periode = _periode(simulateur, code, "2024-07-01")
        assert liquider.trimestres_de_decote(
            scenario, periode, carriere, 120, 152, 62.0, 65.0) == pytest.approx(32.0)
        assert liquider.trimestres_de_decote(
            scenario, periode, carriere, 40, 152, 62.0, 65.0) == pytest.approx(court)
        assert liquider.trimestres_de_decote(
            scenario, periode, carriere, 120, 152, 65.0, 65.0) == 0.0
    assert round(200_000 * 0.70 * 120 / 152 * (1 - 32 * 0.005)) == 92_842


def test_avant_2019_l_abattement_se_compte_jusqu_a_60_ans(simulateur):
    """Le départ anticipé sans les 35 années : en 2016, à 55 ans avec 25 années,
    vingt trimestres manquent pour 60 ans, à 2 % (arrêté n° 558 CM), 40 % ;
    en 2005, à 57 ans avec trente années, douze à 0,25 % (délibération n° 96-11),
    3 % ; en 1990, à 55 ans avec vingt années, les 10 % forfaitaires de la
    délibération n° 87-11 AT, art. 5, un seul trimestre à 10 %."""
    scenario = simulateur.scenario_actuel
    cas = (("2016-07-01", 1961, 55, 100, 20.0, 0.40), ("2005-07-01", 1948, 57, 120, 12.0, 0.03),
           ("1990-07-01", 1935, 55, 80, 1.0, 0.10))
    for jour, naissance, age, trimestres, attendu, abattement in cas:
        periode = _periode(simulateur, TRANCHE_A, jour)
        carriere = _carriere(simulateur, naissance, age - trimestres // 4, age)
        compte = liquider.trimestres_de_decote(
            scenario, periode, carriere, trimestres, 140, float(age), 60.0)
        assert compte == pytest.approx(attendu), jour
        assert compte * periode.decote_par_trimestre == pytest.approx(abattement), jour


# -- les cotisations, au plafond du territoire ------------------------------------

@pytest.mark.parametrize("annee, haute_a, b", [
    # Délibération n° 67-110, art. 2 et 37 : 30 000 F par mois, d'avril 1968.
    (1968, _en_euros(30_000, 9), None),
    # Arrêté n° 1523 TLS du 18 mars 1976 : 50 000 F depuis le 1er avril.
    (1976, _en_euros(30_000, 3) + _en_euros(50_000, 9), None),
    # Arrêté n° 1388 CM du 22 décembre 1995 ; délibération n° 95-180 AT : la
    # tranche B, du plafond de la tranche A à son double.
    (1996, _en_euros(218_000), (_en_euros(218_000), _en_euros(436_000))),
    # Arrêté n° 2554 CM du 19 décembre 2025 : 269 000 et 525 000 F par mois.
    (2026, _en_euros(269_000), (_en_euros(269_000), _en_euros(525_000))),
    # Arrêté n° 2502 CM du 23 décembre 2026 : les mêmes en 2027.
    (2027, _en_euros(269_000), (_en_euros(269_000), _en_euros(525_000))),
])
def test_le_plafond_du_territoire_borne_les_cotisations(simulateur, annee, haute_a, b):
    pss = simulateur.macro.plafond_securite_sociale(annee)
    assert _bornes(TRANCHE_A, annee, pss) == pytest.approx((0.0, haute_a))
    if b is not None:
        assert _bornes(TRANCHE_B, annee, pss) == pytest.approx(b)


@pytest.mark.parametrize("annee, taux, part", [
    (1968, 0.045, 1 / 3),   # délibération n° 67-110, art. 28 : 3 % et 1,5 %
    (1987, 0.0525, 1 / 3),  # arrêté n° 54 CM du 17 janvier 1986, depuis le 1er février 1986
    (1990, 0.06, 1 / 3),    # arrêté n° 89 CM du 17 janvier 1989 ; 6,75 % le 1er février 1990 seulement
    (2011, 0.15, 1 / 3),    # arrêté n° 2417 CM du 24 décembre 2010
    (2013, 0.1677, 1 / 3),  # loi du pays n° 2012-22, art. LP 4 ; arrêté n° 1982 CM
    (2026, 0.2353, 7.84 / 23.53),  # arrêté n° 2554 CM du 19 décembre 2025
])
def test_le_taux_de_l_annee_est_celui_du_1er_janvier(simulateur, annee, taux, part):
    periode = _periode(simulateur, TRANCHE_A, f"{annee}-07-01")
    assert periode.taux_cotisation_retraite == pytest.approx(taux, abs=1e-4)
    assert periode.part_salariale == pytest.approx(part, abs=1e-4)


def test_un_salaire_de_4000_euros_par_mois_en_2026(simulateur):
    """48 000 euros en 2026 : 23,53 % de 27 050,64 euros en tranche A, 6 365,02
    euros, au lieu de 11 294,40 sous le plafond national ; 17,43 % des 20 949,36
    euros de la tranche B, 3 651,47 euros, qui valent 2 % de rente par année, 418,99
    euros par an."""
    pss = simulateur.macro.plafond_securite_sociale(2026)
    a = _periode(simulateur, TRANCHE_A, "2026-07-01")
    _, plafond = _bornes(TRANCHE_A, 2026, pss)
    assert round(min(48_000, plafond) * a.taux_cotisation_retraite, 2) == pytest.approx(6365.02)
    b = _periode(simulateur, TRANCHE_B, "2026-07-01")
    basse, haute = _bornes(TRANCHE_B, 2026, pss)
    tranche = min(48_000, haute) - basse
    assert tranche == pytest.approx(20_949.36)
    assert round(tranche * b.taux_cotisation_retraite, 2) == pytest.approx(3651.47)
    assert round(tranche * 0.02, 2) == pytest.approx(418.99)


# -- le salaire de référence de la tranche A, au plafond du territoire -----------

def _plafonds_du_territoire() -> dict[int, float]:
    """La colonne `plafond_a_annuel` de `cps_polynesie_plafonds.csv` : la somme
    des plafonds mensuels de l'année, chacun à son arrêté."""
    import csv

    from retraite_notionnelle.config import RACINE_DONNEES
    chemin = RACINE_DONNEES / "reference" / "legislation" / "cps_polynesie_plafonds.csv"
    with open(chemin, encoding="utf-8") as f:
        lignes = csv.DictReader(l for l in f if l.strip() and not l.startswith("#"))
        return {int(l["annee"]): float(l["plafond_a_annuel"]) for l in lignes}


def test_le_plafond_du_territoire_est_celui_des_cotisations(simulateur):
    """Arrêté n° 2554 CM du 19 décembre 2025 : 269 000 F par mois en 2026 ; le
    plafond national n'est plus celui du salarié polynésien."""
    macro = simulateur.macro
    assert macro.plafond_de_cotisations(2026, polynesie=True) == pytest.approx(_en_euros(269_000))
    assert macro.plafond_de_cotisations(1996, polynesie=True) == pytest.approx(_en_euros(218_000))
    assert macro.plafond_de_cotisations(2026) == pytest.approx(macro.plafond_securite_sociale(2026))


def _salaire_de_reference(simulateur, salaires):
    import re

    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

    from facade import Carriere
    releve = [LigneRelevee(annee, "salarie_polynesie", salaire, 4)
              for annee, salaire in salaires.items()]
    carriere = Carriere.depuis_releve(
        annee_naissance=1961, sexe="H", releve=releve, age_liquidation=65.0,
        macro=simulateur.macro, mois_naissance=1, jour_naissance=15)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension, = [p for p in resultat.pensions_par_regime if p.regime == TRANCHE_A]
    trouve = re.search(r"SR ([\d,]+\.\d+) €", pension.detail)
    assert trouve, pension.detail
    return float(trouve.group(1).replace(",", ""))


def test_le_salaire_de_reference_de_la_tranche_a_s_arrete_au_plafond_du_territoire(simulateur):
    """Depuis 1987, « 70 % de la moyenne des […] meilleurs mois […], plafonnés »
    (fiche cps_polynesie_pension_des_salaries) : au plafond de la tranche A,
    celui du territoire, 269 000 F par mois en 2026. Au-dessus, la bande de
    salaire relève de la tranche B : la retenir aussi en tranche A la
    compterait deux fois. Une carrière à deux plafonds nationaux de 1981 à 2025
    a donc le salaire de référence d'une carrière au plafond du territoire,
    chaque année."""
    plafonds = _plafonds_du_territoire()
    pss = simulateur.macro.plafond_securite_sociale
    annees = range(1981, 2026)
    haut = _salaire_de_reference(simulateur, {a: 2 * pss(a) for a in annees})
    au_plafond = _salaire_de_reference(simulateur, {a: plafonds[a] for a in annees})
    assert haut == pytest.approx(au_plafond, rel=1e-6)
    # Sous le plafond, rien n'est borné : neuf dixièmes du plafond chaque année
    # donnent neuf dixièmes du salaire de référence.
    bas = _salaire_de_reference(simulateur, {a: 0.9 * plafonds[a] for a in annees})
    assert bas == pytest.approx(0.9 * au_plafond, rel=1e-6)


#: Le plafond mensuel de la tranche A, en francs CFP, à chaque mois de ces
#: années : un seul par an (arrêtés annuels, `cps_polynesie_cotisations.csv`).
PLAFONDS_MENSUELS = {
    1976: 45_000, 1977: 53_750, 1978: 70_000, 1979: 75_000, 1980: 80_000, 1981: 85_000,
    1982: 85_000, 1983: 130_000, 1984: 160_000, 1985: 184_583, 1986: 187_500,
    1987: 187_500, 1988: 188_908, 1989: 195_929, 1990: 200_248, 1991: 200_583, 1992: 204_730,
    1993: 209_275, 1994: 209_275, 1995: 213_622, 1996: 218_000, 1997: 220_000, 1998: 221_000,
    1999: 225_000, 2000: 227_000, 2001: 229_000, 2002: 229_000, 2003: 233_000, 2004: 237_000,
    2005: 237_000, 2006: 240_000, 2007: 240_000, 2008: 243_000, 2009: 246_000, 2010: 246_000,
    2011: 246_000, 2012: 246_000, 2013: 246_000, 2014: 254_000, 2015: 255_000, 2016: 256_000,
    2017: 257_000, 2018: 258_000, 2019: 259_000, 2020: 264_000, 2021: 264_000, 2022: 264_000,
    2023: 264_000, 2024: 264_000, 2025: 264_000, 2026: 269_000}


def _carriere_au_franc(simulateur, depart, francs_par_mois, age):
    """La carrière d'un salarié de Polynésie parti au premier jour du mois
    ``depart``, à l'âge ``age`` : ``francs_par_mois`` donne le salaire mensuel, en
    francs CFP, de chaque année ; celle du départ n'a que les mois d'avant lui."""
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

    from facade import Carriere
    annee, mois = depart
    naissance = (annee - age, mois - 1) if mois > 1 else (annee - age - 1, 12)
    releve = [LigneRelevee(a, "salarie_polynesie", _en_euros(f), 4)
              for a, f in francs_par_mois.items() if a < annee]
    if mois > 1:
        releve.append(LigneRelevee(annee, "salarie_polynesie",
                                   _en_euros(francs_par_mois[annee], mois - 1),
                                   (mois - 1) // 3))
    return Carriere.depuis_releve(
        annee_naissance=naissance[0], sexe="H", releve=releve, age_liquidation=float(age),
        macro=simulateur.macro, mois_naissance=naissance[1], jour_naissance=15)


def _pension(simulateur, carriere, regime=TRANCHE_A):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension, = [p for p in resultat.pensions_par_regime if p.regime == regime]
    return pension


def _reference_mensuelle(simulateur, depart, francs_par_mois, age=62):
    """Le salaire de référence de la tranche A, en francs CFP par mois."""
    import re
    detail = _pension(
        simulateur, _carriere_au_franc(simulateur, depart, francs_par_mois, age)).detail
    trouve = re.search(r"SR ([\d,]+\.\d+) €", detail)
    assert trouve, detail
    return float(trouve.group(1).replace(",", "")) / 12 / PARITE


@pytest.mark.exterieure("Caisse de prévoyance sociale de Polynésie, pension au plafond")
@pytest.mark.parametrize("depart, pension", [
    # Conseil d'orientation et de suivi des retraites (COSR), rapports de 2020
    # et de 2021, « Montant plafond retraite TA (35 ans) », source CPS : 70 % de
    # la moyenne des 60 meilleurs mois des 120 derniers,
    ((2011, 1), 170_100), ((2012, 1), 170_940), ((2013, 1), 171_780), ((2014, 1), 172_200),
    # puis des 120 des 180 derniers, les cinq mois de 2014 compris en juin,
    ((2014, 6), 170_386), ((2015, 1), 171_080), ((2016, 1), 172_340), ((2017, 1), 173_460),
    ((2018, 1), 174_650), ((2019, 1), 175_700),
    # puis des 180 des 240 derniers.
    ((2020, 1), 174_020),
])
def test_la_pension_au_plafond_est_celle_que_la_caisse_publie(simulateur, depart, pension):
    """Le salarié au plafond de la tranche A toute sa carrière : la caisse
    publie sa pension de trente-cinq années, 70 % du salaire de référence, au
    franc près. Les salaires y comptent en francs de leur année, sans
    revalorisation, et les mois de l'année du départ y entrent."""
    reference = _reference_mensuelle(simulateur, depart, PLAFONDS_MENSUELS)
    assert 0.70 * reference == pytest.approx(pension, abs=0.6)


def test_de_1987_a_1996_le_salaire_de_reference_est_celui_des_cinq_dernieres_annees(simulateur):
    """Délibération n° 87-11 AT, art. 4 : « 70 % de la moyenne des
    rémunérations soumises à cotisations perçues au cours des 5 dernières années
    d'activité ». Au 1er janvier 1990, la moyenne de 1985 à 1989, et non des
    meilleures : 100 000 F par mois en 1985 et 1986, 90 000 en 1987, 80 000 en
    1988 et 1989, 90 000 F de moyenne ; au 1er juillet 1990, six mois de 1985
    laissent la place aux six mois de 1990, à 80 000 F, 88 000 F de moyenne.
    Depuis le 19 décembre 1996, les 60 meilleurs mois des 120 derniers : au
    1er janvier 1997, 100 000 F de 1987 à 1991, qui comptent encore tous."""
    salaires = {annee: 120_000 for annee in range(1970, 1985)}
    salaires |= {1985: 100_000, 1986: 100_000, 1987: 90_000, 1988: 80_000, 1989: 80_000,
                 1990: 80_000}
    assert _reference_mensuelle(simulateur, (1990, 1), salaires) == pytest.approx(90_000, abs=1)
    assert _reference_mensuelle(simulateur, (1990, 7), salaires) == pytest.approx(88_000, abs=1)
    baisse = {annee: 120_000 for annee in range(1970, 1987)}
    baisse |= {annee: 100_000 for annee in range(1987, 1992)}
    baisse |= {annee: 80_000 for annee in range(1992, 1997)}
    assert _reference_mensuelle(simulateur, (1997, 1), baisse) == pytest.approx(100_000, abs=1)


@pytest.mark.parametrize("depart, premiere, attendu", [
    # Cinq années au plafond, de 2015 à 2019 : 257 000 F de moyenne, que bornent
    # les 180 derniers plafonds, ceux de 2005 à 2019, 248 600 F.
    ((2020, 1), 2015, 248_600),
    # Dix années, 120 mois, sont encore une carrière de moins de 180.
    ((2020, 1), 2010, 248_600),
    ((2024, 1), 2019, 255_000),
    # En octobre 2019, 120 mois : ceux d'octobre 2009 à septembre 2019.
    ((2019, 10), 2014, 251_975),
    # Quinze années ne sont plus une carrière courte, et rien ne borne avant 2019.
    ((2020, 1), 2005, 248_600), ((2019, 1), 2014, 256_000),
])
def test_une_carriere_courte_ne_passe_pas_la_moyenne_des_derniers_plafonds(
        simulateur, depart, premiere, attendu):
    """Arrêté n° 993 CM du 20 juin 2019, art. 1er et 36 : « Lorsque la carrière
    professionnelle de l'assuré est inférieure à cent vingt mois » — cent
    quatre-vingts depuis 2020 —, « la moyenne des rémunérations calculée ne peut
    excéder la moyenne des cent vingt derniers plafonds des rémunérations servant
    au calcul des cotisations du régime précédant l'entrée en jouissance »."""
    salaires = {a: f for a, f in PLAFONDS_MENSUELS.items() if a >= premiere}
    assert _reference_mensuelle(simulateur, depart, salaires) == pytest.approx(attendu, abs=1)


# -- le départ anticipé, l'abattement et la bonification de la tranche A ----------

@pytest.mark.parametrize("depart, age, annees, attendu", [
    # Délibération n° 87-11 AT, art. 5 (1987) : avant 60 ans sans les 35 années,
    # dès 50 ans avec quinze ans, 10 % d'abattement quel que soit l'âge.
    ((1990, 1), 55, 20, 0.70 * 20 / 35 * 0.90),
    # Délibération n° 96-11 : 0,25 % par trimestre manquant pour 60 ans, les
    # vingt de 55 ans, et non les quatre qui manquent aux 35 années.
    ((2005, 1), 55, 34, 0.70 * 34 / 35 * 0.95),
    # Arrêté n° 558 CM du 2 avril 2014 : 2 %, quarante pour cent à 55 ans.
    ((2016, 1), 55, 32, 0.70 * 32 / 35 * 0.60),
    # Art. 5 : « l'assuré peut décider de faire valoir ses droits à la retraite
    # avant l'âge de 60 ans s'il a cotisé au présent régime pendant 35 années
    # pleines » — à tout âge, sans abattement.
    ((2016, 1), 52, 35, 0.70),
    # « une bonification annuelle de 2 % du salaire ayant servi à déterminer la
    # pension dans la limite maximum de 10 % », avant comme après 60 ans.
    ((2016, 1), 58, 37, 0.74), ((2016, 1), 60, 40, 0.80), ((2016, 1), 62, 43, 0.80),
    # Arrêté n° 993 CM, art. 5 : 1 % par trimestre manquant pour l'âge légal et
    # 0,5 % par trimestre manquant pour la durée suffisante, dès 57 ans.
    ((2019, 10), 58, 35, 0.70 * 0.92), ((2019, 10), 58, 30, 0.70 * 30 / 35 * 0.82),
    # Art. 36, depuis 2020 : 1,5 % pour l'âge légal, 10 % au plus avec la durée
    # suffisante, moins 0,25 point par trimestre depuis 57 ans.
    ((2024, 1), 57, 38, 0.70 * 0.90), ((2024, 1), 58, 38, 0.70 * 0.91),
    ((2024, 1), 60, 38, 0.70 * 0.93), ((2024, 1), 61, 38, 0.70 * 0.94),
    ((2024, 1), 57, 33, 0.70 * 33 / 38 * (1 - 0.30 - 0.10)),
    # Art. 6 : 1,88 % du salaire de référence par année au-delà de la durée
    # suffisante en 2022, 1,84 % depuis 2023, cinq années au plus.
    ((2022, 1), 62, 39, 0.70 + 7 * 0.0188 / 4),
    ((2024, 1), 62, 42, 0.70 + 4 * 0.0184), ((2024, 1), 62, 44, 0.70 + 5 * 0.0184),
])
def test_la_pension_d_un_salaire_constant(simulateur, depart, age, annees, attendu):
    """Cent cinquante mille francs par mois chaque année : le salaire de
    référence est ce salaire, et la pension, la part que le texte en donne à cet
    âge et à cette durée."""
    annee, mois = depart
    premiere = annee - annees + (1 if mois > 1 else 0)
    francs = {a: 150_000 for a in range(premiere, annee + 1)}
    if mois > 1:
        # Octobre : neuf mois de l'année du départ, et trois de la première.
        from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

        from facade import Carriere
        releve = [LigneRelevee(premiere - 1, "salarie_polynesie", _en_euros(150_000, 3), 1)]
        releve += [LigneRelevee(a, "salarie_polynesie", _en_euros(150_000), 4)
                   for a in range(premiere, annee)]
        releve += [LigneRelevee(annee, "salarie_polynesie", _en_euros(150_000, 9), 3)]
        carriere = Carriere.depuis_releve(
            annee_naissance=annee - age, sexe="H", releve=releve, age_liquidation=float(age),
            macro=simulateur.macro, mois_naissance=mois - 1, jour_naissance=15)
    else:
        carriere = _carriere_au_franc(simulateur, depart, francs, age)
    pension = _pension(simulateur, carriere)
    assert pension.montant / 12 / PARITE == pytest.approx(150_000 * attendu, abs=1), pension.detail


def _carriere_au_mois(simulateur, naissance, metiers, depart, francs=150_000):
    """Un assuré né le 15 du mois ``naissance``, parti à ``depart`` ans au premier
    jour du mois d'après, qui gagne ``francs`` F CFP par mois dans chacun de ses
    métiers : leur statut, et l'âge, en années et en mois, où il y entre, au mois
    même de cet âge."""
    from dataclasses import replace

    from retraite_notionnelle.types_du_pont.carriere import Metier
    carriere = simulateur.carriere_parcours(
        annee_naissance=naissance[0], mois_naissance=naissance[1], jour_naissance=15, sexe="H",
        metiers=[Metier(statut, annees + mois / 12, 0.5) for statut, annees, mois in metiers],
        age_liquidation=float(depart), part_primes=0.0)
    return replace(carriere, lignes=[
        replace(ligne, revenu=_en_euros(francs) * ligne.fraction_annee)
        for ligne in carriere.lignes])


@pytest.mark.parametrize("naissance, entree, depart, attendu", [
    # De novembre 1983 à octobre 2018, 420 mois : « 35 années pleines », à tout âge.
    ((1963, 10), (20, 1), 55, 0.70),
    # Un mois de moins : vingt trimestres manquent pour soixante ans, à 2 %.
    ((1963, 10), (20, 2), 55, 0.70 * 419 / 420 * 0.60),
    # De novembre 1986 à octobre 2024, 456 mois : les « trente-huit années pleines »
    # de 2023, 10 % au plus pour l'âge à 57 ans.
    ((1967, 10), (19, 1), 57, 0.70 * 0.90),
    # À l'âge légal, en janvier 2024 : un mois manque, « les fractions de trimestre
    # comme un trimestre entier manquant » ; deux mois de trop ne font aucune
    # bonification, trois en font un quart.
    ((1961, 12), (24, 2), 62, 0.70 * 455 / 456 * 0.995),
    ((1961, 12), (23, 11), 62, 0.70), ((1961, 12), (23, 10), 62, 0.70 + 0.0184 / 4),
    # Le régime naît le 1er janvier 1968 : de quarante années de travail, de janvier
    # 1952 à décembre 1991, il en compte vingt-quatre.
    ((1931, 12), (20, 1), 60, 0.70 * 288 / 420),
])
def test_la_duree_se_compte_au_mois(simulateur, naissance, entree, depart, attendu):
    """Délibération n° 87-11 AT, art. 5 puis LP 4-2 : « trente-cinq années pleines
    de cotisation », « augmentée de neuf mois au 1er janvier de chaque année » ;
    arrêté n° 993 CM, art. 5 et 6, sur les fractions de trimestre. Des années qui
    commencent en novembre en sont, et non des trimestres civils perdus aux deux
    bouts ; la pension est réduite « compte tenu de la durée réelle d'assurance »,
    les mois cotisés sur 456 (CLEISS)."""
    carriere = _carriere_au_mois(
        simulateur, naissance, [("salarie_polynesie", *entree)], depart)
    pension = _pension(simulateur, carriere)
    assert pension.montant / 12 / PARITE == pytest.approx(150_000 * attendu, abs=1), pension.detail


def test_la_tranche_b_compte_ses_mois(simulateur):
    """De novembre 1986 à octobre 2024, 456 mois au-dessus du plafond de la
    tranche A : la durée suffisante y est, et il ne reste à 57 ans que les vingt
    trimestres qui manquent pour l'âge légal, à 1,5 % (arrêté n° 993 CM, art. 20
    et 36)."""
    import re
    carriere = _carriere_au_mois(
        simulateur, (1967, 10), [("salarie_polynesie", 19, 1)], 57, francs=400_000)
    detail = _pension(simulateur, carriere, TRANCHE_B).detail
    assert float(re.search(r"coefficient d'anticipation ([\d.]+)", detail).group(1)) == (
        pytest.approx(0.70, abs=1e-4)), detail


METROPOLE, ETAT, CPS = "salarie_prive_non_cadre", "fonctionnaire_etat", "salarie_polynesie"


@pytest.mark.parametrize("naissance, metiers, depart, attendu, ouverture", [
    # Arrêté n° 993 CM, art. 1er : le taux plein de 70 % à qui justifie, « dans le
    # régime des travailleurs salariés ou dans ce régime et un ou plusieurs autres
    # régimes de base obligatoires », de la durée suffisante ; la pension est
    # « réduite compte tenu de la durée réelle d'assurance » (LP 4). En janvier 2024,
    # vingt années à l'État, « de base obligatoire », et vingt à la caisse : 38 années
    # dès janvier 2022, à 60 ans, mais pas les 33 du départ à 57 ans (LP 4-5) ;
    ((1961, 12), [(ETAT, 22, 1), (CPS, 42, 1)], 62, 0.70 * 80 / 152, 60),
    # vingt années en métropole : 160 trimestres pour 152, dont les huit de trop
    # bonifient « la prestation à laquelle l'assuré pourrait prétendre si toutes les
    # périodes […] avaient été accomplies exclusivement sur son propre territoire »,
    # réduite au prorata des siennes (décret n° 94-1146, art. 7, 2, b) ;
    ((1961, 12), [(METROPOLE, 22, 1), (CPS, 42, 1)], 62, (0.70 + 8 * 0.0046) * 80 / 152, 57),
    # dix années en métropole : 32 trimestres manquent, à 0,5 %.
    ((1961, 12), [(METROPOLE, 32, 1), (CPS, 42, 1)], 62, 0.70 * 80 / 152 * 0.84, 62),
    # LP 4-4 : par anticipation dès 57 ans avec la durée suffisante, 18 et 20 années,
    # et l'abattement de l'âge plafonné à 10 % (art. 36).
    ((1966, 12), [(METROPOLE, 19, 1), (CPS, 37, 1)], 57, 0.70 * 80 / 152 * 0.90, 57),
    # Décret n° 94-1146 du 26 décembre 1994, art. 7 : depuis le 1er janvier 1995, les
    # périodes des deux territoires « sont totalisées », et les 35 années avec elles :
    # en 2016, à 58 ans, aucun abattement, et les 10 % des cinq années au-delà ;
    ((1957, 12), [(METROPOLE, 18, 1), (CPS, 38, 1)], 58, 0.80 * 80 / 140, 53),
    # art. 2 : « à l'exclusion » des régimes des fonctionnaires, huit trimestres à 2 %.
    ((1957, 12), [(ETAT, 18, 1), (CPS, 38, 1)], 58, 0.70 * 80 / 140 * 0.84, 58),
    # Avant lui, la caisse ne compte que les siennes : 10 % forfaitaires en 1994.
    ((1935, 12), [(METROPOLE, 18, 1), (CPS, 38, 1)], 58, 0.70 * 80 / 140 * 0.90, 53),
])
def test_les_annees_des_autres_regimes_comptent_pour_le_taux_plein(
        simulateur, naissance, metiers, depart, attendu, ouverture):
    """Les années travaillées en métropole ou à l'État avant les vingt dernières,
    en Polynésie : elles comptent à la durée que la tranche A oppose, et non à celle
    qu'elle paie."""
    carriere = _carriere_au_mois(simulateur, naissance, metiers, depart)
    pension = _pension(simulateur, carriere)
    assert pension.montant / 12 / PARITE == pytest.approx(150_000 * attendu, abs=1), pension.detail
    periode = _periode(simulateur, TRANCHE_A, f"{naissance[0] + 1 + depart}-01-01")
    assert ouvrir.age_ouverture(
        simulateur.scenario_actuel, periode, carriere) == pytest.approx(ouverture, abs=0.1)


@pytest.mark.parametrize("deces, attendu, en_tranche_b", [
    # Délibération n° 87-11 AT, art. 10 : à un décès après cinquante ans, « sur la
    # base des droits qu'aurait acquis le défunt en cas d'inaptitude », sans
    # abattement (art. 7).
    ((2016, 1), 0.70 * 88 / 140, 1.0),
    # Arrêté n° 993 CM, art. 8 : la pension « qu'aurait pu percevoir l'assuré
    # décédé » ; « après l'âge « légal », la pension de réversion est liquidée sans
    # abattement » (LP 10-1), donc avec lui avant. En janvier 2022, à 60 ans, 37
    # trimestres manquent aux 149 de la durée et six à l'âge légal de 61 ans et demi ;
    ((2022, 1), 0.70 * 112 / 149 * (1 - 37 * 0.005 - 6 * 0.015), 1 - 37 * 0.005 - 6 * 0.015),
    # en janvier 2024, à 62 ans, aucun abattement.
    ((2024, 1), 0.70 * 120 / 152, 1.0),
])
def test_la_pension_du_mort_avant_l_age_legal_garde_l_abattement(
        simulateur, deces, attendu, en_tranche_b):
    """Un salarié de Polynésie né en décembre 1961, entré en janvier 1994, mort avant
    son départ : la pension que lit la réversion."""
    import re

    from facade import arretee_au_deces
    from retraite_notionnelle.calendrier import DateMois
    for francs, regime in ((150_000, TRANCHE_A), (400_000, TRANCHE_B)):
        vivant = _carriere_au_mois(
            simulateur, (1961, 12), [("salarie_polynesie", 32, 1)], 66, francs=francs)
        pension = _pension(simulateur, arretee_au_deces(vivant, DateMois(*deces)), regime)
        if regime == TRANCHE_A:
            assert pension.montant / 12 / PARITE == pytest.approx(
                150_000 * attendu, abs=1), pension.detail
        else:
            lu = re.search(r"coefficient d'anticipation ([\d.]+)", pension.detail)
            assert (1.0 if lu is None else float(lu.group(1))) == pytest.approx(
                en_tranche_b, abs=1e-4), pension.detail


def test_l_abattement_du_mort_avant_57_ans_ne_passe_pas_dix_pour_cent(simulateur):
    """Arrêté n° 993 CM, art. 36 : la part de l'âge « ne peut excéder 10 %, dans la
    mesure où la durée d'assurance suffisante est atteinte » ; le plafond baisse avec
    l'âge au-delà de 57 ans, il ne monte pas en deçà. Mort à 55 ans en janvier 2024,
    avec ses 38 années."""
    from facade import arretee_au_deces
    from retraite_notionnelle.calendrier import DateMois
    vivant = _carriere_au_mois(simulateur, (1968, 12), [(CPS, 17, 1)], 62)
    pension = _pension(simulateur, arretee_au_deces(vivant, DateMois(2024, 1)))
    assert pension.montant / 12 / PARITE == pytest.approx(
        150_000 * 0.70 * 0.90, abs=1), pension.detail


@pytest.mark.parametrize("metiers, montant, rembourse", [
    # Quatre années, de 2020 à 2023, à 22, 22, 22 et 23,53 % de 150 000 F par mois :
    # « un versement égal aux cotisations patronales et salariales ».
    ([(CPS, 58, 1)], 0.0, 150_000 * 12 * (3 * 0.22 + 0.2353)),
    # Deux années, 2022 et 2023 : « un remboursement des seules cotisations
    # personnelles », 7,33 et 7,84 %.
    ([(CPS, 60, 1)], 0.0, 150_000 * 12 * (0.0733 + 0.0784)),
    # Avec trente années de métropole, totalisées (décret n° 94-1146, art. 7), une
    # pension : 16 trimestres à elle sur 152, seize autres manquant à la durée.
    ([(METROPOLE, 28, 1), (CPS, 58, 1)], 0.70 * 16 / 152 * 0.92, None),
])
def test_sous_cinq_annees_la_caisse_rembourse_les_cotisations(
        simulateur, metiers, montant, rembourse):
    """Loi du pays n° 2019-6, LP 4 et LP 4-1 : « La durée d'assurance minimale est
    fixée à cinq années pleines », sous laquelle l'assuré n'a que « le remboursement
    des cotisations versées » ; arrêté n° 993 CM, art. 14 : les siennes avant trois
    années d'activité, celles de l'employeur aussi de trois à cinq. En janvier 2024,
    à 62 ans."""
    carriere = _carriere_au_mois(simulateur, (1961, 12), metiers, 62)
    pension = _pension(simulateur, carriere)
    assert pension.montant / 12 / PARITE == pytest.approx(150_000 * montant, abs=1), pension.detail
    if rembourse is None:
        assert pension.capital is None
    else:
        assert pension.capital / PARITE == pytest.approx(rembourse, rel=1e-3), pension.detail


def test_la_tranche_b_rembourse_aussi_sous_cinq_annees(simulateur):
    """Arrêté n° 993 CM, art. 29 : « l'assuré qui ne justifie pas de la durée
    d'assurance minimale » de la tranche B a le même remboursement ; en 2024, quatre
    années à 136 000 F au-dessus du plafond de 264 000, à 17,43 %. Jusqu'en juin 2019,
    le droit y tenait à « cinq ans d'activité salariée dans une ou plusieurs
    entreprises du territoire » (délibération n° 95-180 AT, art. 2) : une pension."""
    def en_tranche_b(depart):
        salaires = {annee: 400_000 if annee >= depart - 4 else 150_000
                    for annee in range(depart - 30, depart)}
        return _pension(simulateur, _carriere_au_franc(simulateur, (depart, 1), salaires, 62),
                        TRANCHE_B)
    refus = en_tranche_b(2024)
    assert refus.montant == 0.0
    assert refus.capital / PARITE == pytest.approx(136_000 * 48 * 0.1743, rel=1e-3), refus.detail
    assert en_tranche_b(2016).montant > 0.0


# -- la durée de la tranche B, distincte de celle de la tranche A ------------------

@pytest.mark.parametrize("depart, age, annees, en_tranche_b, attendu_a, attendu_b", [
    # COSR, rapport de 2021, annexe 5, cas n° 1 : en 2022, à l'âge légal, 420 mois
    # en tranche A, 360 en tranche B, 4,5 et 14,5 % d'abattement.
    ((2022, 1), 62, 35, 30, 0.955, 0.855),
    # Cas n° 3 : à 57 ans en 2023, 30 % pour l'âge, et 30 % au plus pour la durée,
    # 60 % en tranche B ; en tranche A, 10 % au plus avec les 38 années.
    ((2023, 1), 57, 38, 21, 0.90, 0.40),
    # Arrêté n° 993 CM, art. 20 : à 62 ans en 2024, la durée suffisante atteinte à la
    # base, 72 trimestres manquent à la tranche B, soit 30 % ; plus rien à 65 ans.
    ((2024, 1), 62, 38, 20, 1.0, 0.70), ((2024, 1), 65, 38, 20, 1.0, 1.0),
    # Délibération n° 95-180 AT, art. 2 : « ou ayant cotisé au moins 35 ans », les
    # années validées d'avant 1996 comprises (art. 7) ; sinon, avec la pension de
    # base, qui s'ouvre à tout âge avec ses 35 années, 0,25 % puis 2 % par
    # trimestre manquant pour soixante ans.
    ((2010, 1), 55, 35, 35, 1.0, 1.0), ((2010, 1), 55, 35, 20, 1.0, 0.95),
    ((2018, 1), 55, 35, 10, 1.0, 0.60), ((2018, 1), 53, 35, 10, 1.0, 0.44),
])
def test_la_tranche_b_compte_sa_propre_duree(
        simulateur, depart, age, annees, en_tranche_b, attendu_a, attendu_b):
    """« La liquidation de la pension de retraite TA et TB nécessite de remplir
    les conditions du départ distinctement dans chacun des régimes, notamment
    pour la durée d'assurance » (COSR, rapport de 2020, p. 44) : les dernières
    années à 400 000 F par mois, au-dessus du plafond de la tranche A, comptent
    en tranche B ; celles d'avant, à 150 000 F, non."""
    import re
    annee, _ = depart
    francs = {a: 400_000 if a >= annee - en_tranche_b else 150_000
              for a in range(annee - annees, annee)}
    carriere = _carriere_au_franc(simulateur, depart, francs, age)
    detail = _pension(simulateur, carriere).detail
    taux = float(re.search(r"taux ([\d.]+)%", detail).group(1)) / 100
    assert taux / 0.70 == pytest.approx(attendu_a, abs=1e-4), detail
    detail = _pension(simulateur, carriere, TRANCHE_B).detail
    lu = re.search(r"coefficient d'anticipation ([\d.]+)", detail)
    assert (1.0 if lu is None else float(lu.group(1))) == pytest.approx(attendu_b, abs=1e-4), detail


@pytest.mark.parametrize("depart, age, annees, en_tranche_b, ouverture", [
    # Délibération n° 95-180 AT, art. 2 : « les bénéficiaires qui ont cotisé au
    # moins 5 ans peuvent demander l'anticipation […] en même temps que celle de
    # leur pension de retraite de base » ; avec trois années, soixante ans.
    ((2018, 1), 55, 35, 10, 55.0), ((2018, 1), 55, 35, 3, 60.0),
    # Depuis la loi du pays n° 2019-6, dès 57 ans avec la durée suffisante du
    # régime de base (art. LP 2-4) ou, en 2023, 33 années en tranche B (art. LP 2-5) ;
    # sinon, l'âge légal.
    ((2023, 1), 57, 38, 21, 57.0), ((2023, 1), 57, 35, 33, 57.0), ((2023, 1), 57, 35, 21, 62.0),
])
def test_la_tranche_b_s_ouvre_sur_sa_propre_duree(
        simulateur, depart, age, annees, en_tranche_b, ouverture):
    annee, _ = depart
    francs = {a: 400_000 if a >= annee - en_tranche_b else 150_000
              for a in range(annee - annees, annee)}
    carriere = _carriere_au_franc(simulateur, depart, francs, age)
    periode = _periode(simulateur, TRANCHE_B, f"{annee}-01-01")
    assert ouvrir.age_ouverture(
        simulateur.scenario_actuel, periode, carriere) == pytest.approx(ouverture, abs=0.1)


@pytest.mark.parametrize("annee", [2028, 2040])
def test_apres_le_dernier_arrete_les_plafonds_suivent_celui_de_la_securite_sociale(
        simulateur, annee):
    """Arrêté n° 2502 CM du 23 décembre 2026 : 269 000 et 525 000 F CFP par mois
    en 2027. Au-delà, aucun arrêté : les deux tranches gardent la part qu'elles
    font cette année-là du plafond de la Sécurité sociale, 48 900 euros, qui suit
    les salaires projetés — gelées, elles finiraient sous les salaires, et la
    pension avec elles. Et le salaire de référence de la tranche A s'arrête au
    plancher de la tranche B (délibération n° 95-180, art. 5 : « la part de
    rémunération supérieure au plafond »), sans quoi la bande entre les deux
    compterait deux fois."""
    pss = simulateur.macro.plafond_securite_sociale(annee)
    assert pss > 48_900
    plancher_b, plafond_b = _bornes(TRANCHE_B, annee, pss)
    assert plancher_b == pytest.approx(_en_euros(269_000) * pss / 48_900, abs=0.05)
    assert plafond_b == pytest.approx(_en_euros(525_000) * pss / 48_900, abs=0.05)
    assert _bornes(TRANCHE_A, annee, pss) == pytest.approx((0.0, plancher_b), abs=0.05)
    assert simulateur.macro.plafond_de_cotisations(annee, polynesie=True) == pytest.approx(
        plancher_b, abs=0.05)
