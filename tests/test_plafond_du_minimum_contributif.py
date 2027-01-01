"""Le plafond du minimum contributif : quelles pensions il additionne, et comment.

Depuis 2012, le minimum contributif « est versé sous réserve que le montant mensuel total [des]
pensions personnelles de retraite […] de base et complémentaires […] portées le cas échéant au
minimum de pension, n'excède pas un montant fixé par décret. En cas de dépassement de ce montant,
la majoration […] est réduite à due concurrence » (code de la sécurité sociale, L. 173-2).

Ce total compte la majoration pour enfants : « il y a lieu de prendre en considération la
majoration pour enfants » (Cour de cassation, 2e chambre civile, 30 novembre 2023, n° 21-20.287).
Il ne compte pas la surcote, les majorations « attribuées au titre des périodes d'assurance
validées […] après l'âge mentionné au premier alinéa de l'article L. 351-1 et au-delà de la durée
d'assurance maximale » (R. 173-7, LEGIARTI000023719554).

Le modèle additionnait les pensions d'avant leur minimum garanti, sans leur majoration pour
enfants, et avec leur surcote.

Les plafonds sont ceux que la Cnav publie : 1 028,17 € par mois en janvier 2013, 1 120 € en
février 2014, 1 145,95 € en 2017, 1 160,04 € en 2018, 1 177,44 € en 2019, 1 191,56 € en 2020,
1 240,88 € en janvier 2022.
"""

from __future__ import annotations

from math import prod
from types import SimpleNamespace

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur
from outils_pont import Saisies

pytestmark = pytest.mark.rapide

PRIVE = "salarie_prive_non_cadre"
TERRITORIALE = "fonctionnaire_territorial_hospitalier"
ETAT = "fonctionnaire_etat"
PLAFOND_2013 = 1028.17 * 12
PLAFOND_2014 = 1120.00 * 12
PLAFOND_2017 = 1145.95 * 12
PLAFOND_2018 = 1160.04 * 12
PLAFOND_2019 = 1177.44 * 12
PLAFOND_2020 = 1191.56 * 12
PLAFOND_2022 = 1240.88 * 12


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _liquide(simulateur, naissance: int, depart: float, *metiers, enfants=(), primes=0.0,
             mois=1, jour=1, etats=None, progressive=None, **demandes) -> SimpleNamespace:
    """Les pensions d'une femme née un 1er janvier, sauf mention, par régime, et leur majoration
    pour enfants. ``etats`` : ce qu'elle est chaque année au lieu de travailler."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", mois_naissance=mois, jour_naissance=jour,
        metiers=[Metier(*metier) for metier in metiers], age_liquidation=depart,
        macro=simulateur.macro, part_primes=primes, nombre_enfants=len(enfants),
        naissances_enfants=tuple(enfants), demandes_de_pension=demandes or None,
        interruptions=etats, retraite_progressive=progressive)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return SimpleNamespace(
        pensions={p.regime: p.montant for p in resultat.pensions_par_regime if p.montant},
        a_l_effet={p.regime: p.montant_a_l_effet for p in resultat.pensions_par_regime},
        enfants={code: part for a in resultat.avantages_appliques
                 if a.code == "majoration_enfants" for code, part in a.par_regime},
        total=resultat.pension_annuelle, ecrete=resultat.minimum_ecrete)


@pytest.mark.parametrize("statut, regime", [
    (TERRITORIALE, "cnracl"), (ETAT, "fonction_publique_etat")])
def test_la_pension_d_un_fonctionnaire_y_compte_portee_au_minimum_garanti(
        simulateur, statut, regime):
    """Vingt-six ans dans le privé et seize dans la fonction publique, à 30 % du salaire moyen :
    en janvier 2019, le minimum contributif ajouterait 2 677 € à 2 490 €. Avec la pension du
    fonctionnaire, que le minimum garanti porte de 3 320 € à 8 430 €, il n'en reste que de quoi
    atteindre le plafond."""
    servi = _liquide(simulateur, 1957, 62.0, (PRIVE, 20.0, 0.3), (statut, 46.0, 0.3))
    assert servi.pensions[regime] == pytest.approx(8429.93, abs=0.01)
    assert servi.total == pytest.approx(PLAFOND_2019, abs=0.01)


def test_la_majoration_pour_enfants_y_compte(simulateur):
    """La même, mère de trois enfants : 10 % de plus sur ses deux pensions de base, et le même
    plafond pour le tout. Celle du régime général reste le dixième de la pension servie."""
    servi = _liquide(simulateur, 1957, 62.0, (PRIVE, 20.0, 0.3), (TERRITORIALE, 46.0, 0.3),
                     enfants=(1980, 1982, 1984))
    assert servi.enfants["cnracl"] == pytest.approx(842.99, abs=0.01)
    assert servi.enfants["regime_general"] == pytest.approx(
        servi.pensions["regime_general"] / 10, abs=0.01)
    assert servi.total == pytest.approx(PLAFOND_2019, abs=0.01)


def test_la_surcote_n_y_compte_pas(simulateur):
    """Vingt-cinq ans dans le privé à 30 % du salaire moyen, vingt à l'État à 60 %, départ à
    soixante-cinq ans en janvier 2018, quinze trimestres de surcote : 18,75 % de chaque pension.
    Sans elle, les trois font 9 632,37 €, 2 275,88 € et 879,69 € ; il reste 1 132,54 € sous le
    plafond, que le minimum contributif prend. Avec elle, elles le dépassaient."""
    servi = _liquide(simulateur, 1953, 65.0, (PRIVE, 20.0, 0.3), (ETAT, 45.0, 0.6))
    sans_surcote = 26489.02 * 0.75 * 80 / 165 + 7510.39 * 0.50 * 100 / 165 + 879.69
    avec_surcote = 11438.44 + 7510.39 * 0.59375 * 100 / 165 + 879.69
    assert servi.total == pytest.approx(avec_surcote + PLAFOND_2018 - sans_surcote, abs=0.02)


@pytest.mark.parametrize("metier, surcote", [
    (("avocat", 45.0, 0.4),
     7510.39 * 0.50 * 0.1875 * 100 / 165 + 16831.00 * 0.1875 * 80 / 165),
    (("medecin_liberal", 52.0, 0.4),
     8541.28 * 0.50 * 0.1875 * 128 / 165 + 3160.47 * 0.5672 * 0.1125)])
def test_celle_d_une_profession_liberale_non_plus(simulateur, metier, surcote):
    """Le privé jusqu'à quarante-cinq ans puis le barreau, ou jusqu'à cinquante-deux ans puis la
    médecine : le plafond ne compte ni la surcote du régime général, ni celle de la pension de base
    des libéraux (1,25 % par trimestre au barreau, 0,75 % sur les points de la CNAVPL). Il compte
    les 13,75 % que l'ajournement ajoute aux deux complémentaires du médecin, qui ne paient pas des
    trimestres au-delà de la durée d'assurance maximale."""
    servi = _liquide(simulateur, 1953, 65.0, (PRIVE, 20.0, 0.3), metier)
    assert servi.total - surcote == pytest.approx(PLAFOND_2018, abs=0.02)


def test_celle_d_un_regime_special_y_compte_pour_ses_trimestres_d_avant_l_age_legal(simulateur):
    """R. 173-7 n'écarte que les trimestres cotisés « après l'âge mentionné au premier alinéa de
    l'article L. 351-1 », soixante-deux ans pour qui est né en 1957. Dix-huit ans à l'Opéra puis
    dans le privé, départ à soixante-cinq ans : dix-huit trimestres de surcote à l'Opéra, dont six
    d'avant ses soixante-deux ans, qui comptent.

    Ses 16 338,47 € de 1994 suivent les hausses des pensions jusqu'en janvier 2022 (décret
    n° 68-382, article 15) : celles du régime général, sauf en avril 2009, 1,004 et non 1,01."""
    servi = _liquide(simulateur, 1957, 65.0, ("personnel_opera", 20.0, 0.75), (PRIVE, 38.0, 0.3))
    de_1995_a_2008 = prod((1.012, 1.005, 1.02, 1.012, 1.011, 1.012, 1.005, 1.022, 1.022, 1.015,
                           1.017, 1.02, 1.018, 1.018, 1.011, 1.008))
    de_2009_a_2022 = prod((1.004, 1.009, 1.021, 1.021, 1.013, 1.001, 1.008, 1.003, 1.01, 1.004,
                           1.011))
    opera = 16338.47 * de_1995_a_2008 * de_2009_a_2022 * 0.75 * 72 / 150
    general = 11193.22 * 0.50 * 108 / 166
    assert servi.pensions["opera_de_paris"] == pytest.approx(opera * 1.225, abs=0.02)
    assert servi.total == pytest.approx(PLAFOND_2022 + opera * 0.15 + general * 0.1375, abs=0.03)


def test_ni_celle_que_l_ircantec_donne_a_la_duree(simulateur):
    """Les 0,625 % par trimestre du 2° de l'article 16, IV, de l'arrêté du 30 décembre 1970 paient
    « la durée d'assurance ayant donné lieu à cotisations […] accomplie après l'âge » légal et
    au-delà de la durée requise, les mots de R. 173-7 : quinze trimestres pour qui est né en 1953
    et part à soixante-cinq ans. Les trois surcotes restent hors du total."""
    servi = _liquide(simulateur, 1953, 65.0, (PRIVE, 20.0, 0.3), ("contractuel_public", 30.0, 0.4),
                     (ETAT, 45.0, 0.6))
    ircantec = 2114.52 * 0.47887 * 15 * 0.00625
    autres = (26489.02 * 0.75 * 80 / 165 + 8684.05 * 0.50 * 100 / 165) * 0.1875
    assert servi.total == pytest.approx(PLAFOND_2018 + ircantec + autres, abs=0.03)


def test_celle_d_une_pension_prise_plus_tot_non_plus(simulateur):
    """La même, qui ne demande la pension du privé qu'à soixante-sept ans, en janvier 2020 : celle
    de l'État, revalorisée de 1,9 % depuis 2018, y compte sans ses 18,75 % de surcote."""
    servi = _liquide(simulateur, 1953, 65.0, (PRIVE, 20.0, 0.3), (ETAT, 45.0, 0.6),
                     regime_general=67)
    general, arrco = servi.a_l_effet["regime_general"], servi.a_l_effet["arrco"]
    # Ce que la surcote du privé ajoute : 18,75 points de la pension au taux de 50 %.
    surcote = 7695.40 * 0.50 * 0.1875 * 100 / 165
    etat = PLAFOND_2020 - arrco - (general - surcote)
    assert etat == pytest.approx(11438.44 / 1.1875 * 1.003 * 1.01, abs=0.02)


def test_la_majoration_pour_enfants_d_une_pension_prise_plus_tot_y_compte(simulateur):
    """Mère de trois enfants, trente ans dans le privé et quinze à l'État, partie de l'État à
    soixante-cinq ans : au plafond de janvier 2020, où commence sa pension du privé, comptent les
    8 054,52 € de la première, revalorisés de 1,3 %, et leurs 10 %."""
    servi = _liquide(simulateur, 1953, 65.0, (PRIVE, 20.0, 0.3), (ETAT, 50.0, 0.4),
                     enfants=(1975, 1977, 1979), regime_general=67)
    # Leur majoration est en euros du départ déclaré, comme `pensions`.
    general, arrco = (servi.a_l_effet[code] * (1 + servi.enfants[code] / servi.pensions[code])
                      for code in ("regime_general", "arrco"))
    surcote = 8441.09 * 0.50 * 0.1875 * 120 / 165
    assert PLAFOND_2020 - arrco - (general - surcote) == pytest.approx(
        8054.52 * 1.10 * 1.003 * 1.01, abs=0.02)


@pytest.mark.parametrize("metiers, primes, en_capital, points_et_valeur", [
    (((ETAT, 46.0, 0.3),), 0.2, "rafp", 2233 * 0.04605),
    ((("contractuel_public", 44.0, 0.3), (TERRITORIALE, 46.0, 0.3)), 0.0,
     "ircantec", 270.12 * 0.48031)])
def test_la_pension_versee_en_capital_n_y_compte_pas(
        simulateur, metiers, primes, en_capital, points_et_valeur):
    """La fonctionnaire de l'État dont 20 % du traitement est en primes a trop peu de points au
    régime additionnel pour une rente, et la contractuelle de deux ans, trop peu à l'Ircantec : le
    capital qui la remplace n'est pas un « montant mensuel ». Les trois autres pensions
    atteignent le plafond."""
    servi = _liquide(simulateur, 1957, 62.0, (PRIVE, 20.0, 0.3), *metiers, primes=primes)
    assert servi.pensions[en_capital] == pytest.approx(points_et_valeur, abs=0.01)
    assert sum(servi.pensions.values()) - servi.pensions[en_capital] == pytest.approx(
        PLAFOND_2019, abs=0.01)


def test_le_supplement_de_l_aide_soignante_y_compte(simulateur):
    """Il fait partie de sa pension, après le minimum garanti qui ne le lit pas : 10 % du
    traitement (décret n° 2003-1306, article 18-1)."""
    servi = _liquide(simulateur, 1957, 62.0, (PRIVE, 20.0, 0.25), ("aide_soignant", 44.0, 0.4))
    assert servi.pensions["cnracl"] == pytest.approx(5507.83 + 3624.59 + 1693.15, abs=0.02)
    assert servi.total == pytest.approx(PLAFOND_2019, abs=0.01)


def test_la_surcote_parentale_y_compte(simulateur):
    """Elle paie l'année d'avant l'âge légal, que R. 173-7 n'écarte pas : la mère de deux enfants
    née en 1969 et la femme sans enfant qui a la même carrière atteignent le même plafond."""
    metiers = ((PRIVE, 20.0, 0.3), (ETAT, 45.0, 0.6))
    mere = _liquide(simulateur, 1969, 64.0, *metiers, enfants=(1995, 1997))
    sans_enfant = _liquide(simulateur, 1969, 64.0, *metiers)
    assert mere.pensions["fonction_publique_etat"] > 1.04 * 13446.06
    assert mere.total == pytest.approx(sans_enfant.total, abs=0.01)


@pytest.mark.photo
def test_sous_le_plafond_le_minimum_est_entier(simulateur):
    """Trente ans dans le privé, douze à la territoriale : le minimum garanti n'y fait que
    4 063 €, et le minimum contributif s'ajoute en entier."""
    servi = _liquide(simulateur, 1957, 62.0, (PRIVE, 20.0, 0.3), (TERRITORIALE, 50.0, 0.3))
    assert servi.pensions["regime_general"] == pytest.approx(5962.21, abs=0.02)
    assert servi.total < PLAFOND_2019


def test_la_majoration_des_assures_handicapes_y_compte(simulateur):
    """R. 173-7 n'écarte que la surcote : le tiers de plus de la retraite anticipée des assurés
    handicapés (D. 351-1-5, II) y compte. Handicapée depuis ses quinze ans, dix-huit ans dans le
    privé, dix-neuf à l'État, partie à cinquante-sept ans en janvier 2019 : ses pensions
    atteignent le plafond."""
    _, carriere = Saisies().lire({
        "naissance": "1962-01-01", "sexe": "F", "handicap": "1977-01", "liquidation": "2019-01",
        "unite_revenu": "moyen", "debut": "1982-01", "salaire": "0.3", "metier2_debut": "2000-01",
        "metier2_statut": ETAT, "metier2_salaire": "0.4"})
    resultat = simulateur.scenario_actuel.calculer(carriere)
    general = next(p for p in resultat.pensions_par_regime if p.regime == "regime_general")
    assert "majoration des assurés handicapés 0.33" in general.detail
    assert resultat.pension_annuelle == pytest.approx(PLAFOND_2019, abs=0.01)


def test_la_fraction_d_avant_1998_des_cultes_y_compte_sans_sa_surcote(simulateur):
    """Vingt-huit ans ministre d'un culte, dix-sept à l'État, départ à soixante-sept ans en janvier
    2017, dix-huit trimestres de surcote : 22,5 %. Au plafond comptent les trois morceaux de la
    fraction d'avant 1998, son maximum et ses deux majorations, celle d'après 1997 et la pension de
    l'État au minimum garanti, sans les 22,5 %."""
    servi = _liquide(simulateur, 1950, 67.0, ("ministre_du_culte", 22.0, 1.0), (ETAT, 50.0, 0.4))
    avant_1998 = 4598.86 * 104 / 162 + 1715.74 + (7555.53 - 4598.86) * 28 / 162
    apres_1997 = 15601.52 * 0.50 * 8 / 162
    assert servi.pensions["cavimac"] == pytest.approx(
        avant_1998 + apres_1997 + 0.225 * (4598.86 * 104 / 162 + apres_1997), abs=0.05)
    assert servi.ecrete.marge == pytest.approx(
        PLAFOND_2017 - avant_1998 - apres_1997 - servi.pensions["fonction_publique_etat"],
        abs=0.05)


@pytest.mark.parametrize("metiers, enfants", [
    (((ETAT, 20.0, 0.8), (PRIVE, 40.0, 0.25)), ()),
    (((PRIVE, 20.0, 0.24), (ETAT, 24.0, 0.4), (PRIVE, 40.0, 0.24)), (1985, 1987, 1989))])
def test_la_pension_de_l_ex_invalide_atteint_le_plafond(simulateur, metiers, enfants):
    """Invalide de 2009 à ses soixante-deux ans, en avril 2022 : sa pension du régime général ne
    descend pas sous les 3 566,43 € de l'AVTS (L. 341-15), et le minimum contributif la porte
    au-dessus, jusqu'au plafond. Avec trois enfants, les 10 % se prennent sur la plus haute des
    deux : le total ne croît pas en proportion du minimum."""
    servi = _liquide(simulateur, 1960, 62.0, *metiers, enfants=enfants, mois=3, jour=15,
                     etats={annee: "invalidite" for annee in range(2009, 2023)})
    assert servi.pensions["regime_general"] > 3566.43
    assert servi.total == pytest.approx(PLAFOND_2022, abs=0.01)


def test_la_pension_complete_d_une_retraite_progressive_l_atteint(simulateur):
    """Quinze ans à l'État puis dans le privé, retraite progressive à soixante-trois ans, départ à
    soixante-six en janvier 2019. Sans le minimum contributif, la pension complète serait portée à
    la pension provisoire : le total ne croît pas en proportion du minimum, qui l'amène quand même
    au plafond."""
    servi = _liquide(simulateur, 1953, 66.0, (ETAT, 18.0, 1.4), (PRIVE, 33.0, 0.3),
                     progressive={"age": 63.0, "quotite": 0.6})
    surcote = (25873.37 * 0.75 * 60 / 165 + 10322.38 * 0.50 * 132 / 165) * 0.2375
    assert servi.total == pytest.approx(PLAFOND_2019 + surcote, abs=0.02)


@pytest.mark.parametrize("naissance, depart, metiers, options, agricole", [
    (1947, 66.0, ((PRIVE, 20.0, 0.18), ("personnel_opera", 36.0, 1.05),
                  ("salarie_agricole", 44.0, 0.35)),
     {"mois": 4, "progressive": {"age": 63.0, "quotite": 0.8}}, 11916.41 * 0.63125 * 89 / 158),
    (1955, 62.0, (("salarie_agricole", 20.0, 0.26), ("commercant", 25.0, 1.03),
                  (PRIVE, 54.0, 0.19)),
     {"etats": {annee: "invalidite" for annee in range(2011, 2018)}}, 5363.65 * 0.50 * 20 / 166)])
def test_la_pension_servie_a_son_plancher_y_compte_a_ce_plancher(
        simulateur, naissance, depart, metiers, options, agricole):
    """Deux régimes au minimum contributif, avant la liquidation unique de juillet 2017. Le régime
    général sert davantage, la pension provisoire d'une retraite progressive ou l'AVTS d'un ancien
    invalide : avec elle, les pensions passent le plafond, et les salariés agricoles ne servent
    aucun minimum."""
    servi = _liquide(simulateur, naissance, depart, *metiers, **options)
    assert servi.pensions["msa_salaries"] == pytest.approx(agricole, abs=0.02)


def test_l_autre_regime_sert_alors_ce_qui_reste_sous_le_plafond(simulateur):
    """Dix-sept ans à l'État, six dans le privé depuis janvier 1985 puis salariée agricole, retraite
    progressive à soixante-trois ans, départ à soixante-cinq en mai 2014. Le minimum réduit
    laisserait au régime général moins que la pension provisoire de mai 2012, dont les salaires
    ont déjà les 2,1 % d'avril : il sert celle-ci, revalorisée de 1,3 % en 2013, avec ses 13,75 %
    de surcote, et le minimum des salariés agricoles amène le total au plafond."""
    servi = _liquide(simulateur, 1949, 65.0, (ETAT, 19.0, 1.24), (PRIVE, 35 + 8 / 12, 0.2),
                     ("salarie_agricole", 41 + 8 / 12, 0.2), mois=5,
                     progressive={"age": 63.0, "quotite": 0.8})
    surcote = (0.2125 * (24053.55 * 0.75 * 67 + 6732.77 * 0.50 * 88)
               + 1.013 * 0.1375 * 5383.02 * 0.50 * 24) / 161
    assert servi.total == pytest.approx(PLAFOND_2014 + surcote, abs=0.02)


def test_la_pension_provisoire_y_compte_sans_sa_propre_surcote(simulateur):
    """Seize ans dans le privé, huit à l'Opéra puis salariée agricole, retraite progressive à
    soixante-trois ans, départ à soixante-six en avril 2013. Le régime général sert la pension
    provisoire d'avril 2010, revalorisée : 3 006,78 €, dont 11,25 % de surcote sur 791,57 €. C'est
    elle que le plafond ne compte pas, et non les 26,25 % de la pension complète, qui n'est pas
    servie."""
    servi = _liquide(simulateur, 1947, 66.0, (PRIVE, 20.0, 0.18), ("personnel_opera", 36.0, 0.5),
                     ("salarie_agricole", 44.0, 0.3), mois=4,
                     progressive={"age": 63.0, "quotite": 0.8})
    provisoire = 0.1125 * 3848.24 * 0.50 * 65 / 158 / 3006.78
    surcote = (servi.pensions["regime_general"] * provisoire
               + 0.2625 * 10214.07 * 0.50 * 89 / 158)
    assert servi.total == pytest.approx(PLAFOND_2013 + surcote, abs=0.02)


def test_la_revision_ne_retire_rien_a_la_pension_servie_a_son_plancher():
    """La même carrière, et une pension sénégalaise de 150 € par mois qui commence en janvier 2015 :
    le total passe le plafond de plus que le minimum des salariés agricoles, qui se retire en entier
    (R. 173-8). Le régime général sert la pension provisoire, sans minimum à retirer."""
    assure = {
        "naissance": "1947-04-01", "sexe": "F", "liquidation": "2013-04", "unite_revenu": "moyen",
        "debut": "1967-04", "statut": PRIVE, "salaire": "0.18", "metier2_debut": "1983-04",
        "metier2_statut": "personnel_opera", "metier2_salaire": "0.5", "metier3_debut": "1991-04",
        "metier3_statut": "salarie_agricole", "metier3_salaire": "0.3", "progressive": "2010-04",
        "quotite": "80"}
    revisee = Saisies().simuler({
        **assure, "pension_etrangere1_pays": "SN", "pension_etrangere1": "150",
        "pension_etrangere1_debut": "2015-01"})
    agricole = next(
        p for p in revisee.actuel.pensions_par_regime if p.regime == "msa_salaries").montant
    minimum = agricole - 1.2625 * 10214.07 * 0.50 * 89 / 158
    servies = {r.regime: r for r in revisee.aujourd_hui.actuel.regimes}
    assert minimum > 40
    assert servies["msa_salaries"].revision == pytest.approx(
        minimum * servies["msa_salaries"].coefficient, abs=0.02)
    assert servies["regime_general"].revision == 0.0


def test_le_complement_differentiel_des_exploitants_y_compte(simulateur):
    """Neuf ans dans le privé, quinze à l'État, puis à la ferme : jusqu'en octobre 2021, ce
    complément de la retraite complémentaire agricole, ici 1 070 points à 0,3392 €, se donnait sans
    regarder les autres pensions (fiche ``complement_differentiel_rco``)."""
    servi = _liquide(simulateur, 1957, 62.0, (PRIVE, 17.0, 0.3), (ETAT, 26.0, 0.3),
                     ("exploitant_agricole", 41.0, 0.2))
    assert servi.pensions["msa_rco"] == pytest.approx((2150 + 1070) * 0.3392, abs=0.2)
    assert servi.total == pytest.approx(PLAFOND_2019, abs=0.01)
