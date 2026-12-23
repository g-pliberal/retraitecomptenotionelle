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

from facade import Simulateur, liquider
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
    # cotisation pour les pensions entrées en jouissance après sa publication.
    ("2012-11-17", dict(age_ouverture_services=52.0, services_ouverture_annees=20.0,
                        decote_par_trimestre=0.0075)),
    ("2014-05-31", dict(age_ouverture_services=53.0, decote_par_trimestre=0.0075)),
    # Arrêté n° 558 CM du 2 avril 2014 : 2 % par trimestre depuis le 1er juin.
    ("2014-06-01", dict(age_ouverture_services=53.0, decote_par_trimestre=0.02)),
    ("2018-06-01", dict(age_ouverture_services=55.0, decote_par_trimestre=0.02)),
    ("2019-06-30", dict(age_ouverture=60.0, age_taux_plein=60.0,
                        decote_par_trimestre=0.02)),
    # Loi du pays n° 2019-6, art. LP 4 ; arrêté n° 993 CM, art. 5 et 36 : l'âge
    # légal, 0,5 % par trimestre manquant à la durée suffisante, levé à 65 ans.
    ("2019-07-01", dict(age_ouverture=60.0, age_ouverture_services=None, age_taux_plein=65.0,
                        duree_requise_trimestres=140, decote_par_trimestre=0.005,
                        decote_par_la_duree_seule=True, decote_trimestres_maximum=None)),
    ("2020-06-01", dict(age_ouverture=60.5, duree_requise_trimestres=143)),
    ("2021-06-01", dict(age_ouverture=61.0, duree_requise_trimestres=146)),
    ("2022-06-01", dict(age_ouverture=61.5, duree_requise_trimestres=149)),
    ("2024-07-01", dict(age_ouverture=62.0, age_taux_plein=65.0,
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
    for jour, age, decote in (("2005-06-01", 50.0, 0.0025), ("2014-06-01", 53.0, 0.0025),
                              ("2016-06-01", 54.0, 0.02), ("2019-06-30", 55.0, 0.02)):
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
    """Le départ anticipé sans les 35 années : en 2016, à 54 ans avec 25 années,
    vingt-quatre trimestres manquent pour 60 ans, à 2 % (arrêté n° 558 CM), 48 % ;
    en 2005, à 57 ans avec trente années, douze à 0,25 % (délibération n° 96-11),
    3 % ; en 1990, à 55 ans avec vingt années, les 10 % forfaitaires de la
    délibération n° 87-11 AT, art. 5, un seul trimestre à 10 %."""
    scenario = simulateur.scenario_actuel
    cas = (("2016-07-01", 1962, 54, 100, 24.0, 0.48), ("2005-07-01", 1948, 57, 120, 12.0, 0.03),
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


@pytest.mark.parametrize("annee", [2027, 2040])
def test_apres_2026_le_plafond_du_salaire_de_reference_reste_le_plancher_de_la_tranche_b(
        simulateur, annee):
    """Délibération n° 95-180, art. 5 : la tranche B cotise « la part de
    rémunération supérieure au plafond » de la tranche A. Au-delà du dernier
    arrêté lu, les fichiers de régime gèlent les plafonds de 2026 : le salaire
    de référence de la tranche A s'arrête au même plafond gelé, sans quoi la
    bande au-dessus compterait deux fois."""
    pss = simulateur.macro.plafond_securite_sociale(annee)
    plancher_b, _ = _bornes(TRANCHE_B, annee, pss)
    assert plancher_b == pytest.approx(_en_euros(269_000))
    assert simulateur.macro.plafond_de_cotisations(annee, polynesie=True) == pytest.approx(plancher_b)
