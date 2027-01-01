"""La pension d'aujourd'hui d'un retraité, et les deux cas types qui la tiennent.

Le simulateur montrait à qui est déjà parti sa pension du premier mois, ramenée
en euros d'aujourd'hui par l'indice des prix. Il montre désormais celle qu'il
touche, revalorisée comme le droit l'a fait (``retraite_notionnelle.revalorisation``).
Ce module tient trois choses :

* la SÉRIE — les coefficients que la Cnav publie depuis 1949, et ceux des
  pensions civiles et militaires de 2004 à 2008 — lue telle qu'elle est écrite ;
* les RÈGLES de chaque régime, une à une ;
* deux CAS TYPES. Le premier se refait à la main : un salarié non cadre parti
  en janvier 2012, dont la pension de départ est prise au modèle et menée à
  2026 par les quatorze coefficients du barème, recopiés ici un à un. Le
  second est un calcul fait par d'autres : le COR publie, pour un non-cadre et
  un cadre de quatre générations, l'évolution du pouvoir d'achat de leur
  pension nette depuis leur départ (rapport annuel de juin 2026, figure 3.14).
  Le dépôt la retrouve avec ses propres séries.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import Parametres, RevalorisationStock
from retraite_notionnelle.donnees.chargement import Fiabilite
from retraite_notionnelle import pont
from retraite_notionnelle.revalorisation_servie import (
    REGLE_FONCTION_PUBLIQUE, REGLE_GENERALE, REGLE_POINT)
from retraite_notionnelle.donnees.revalorisations import RevalorisationsPensions
from retraite_notionnelle.config import RACINE_DONNEES

from facade import PensionServie, Simulateur, liquider

TEMOINS = Path(__file__).resolve().parent / "temoins"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur(Parametres())


@pytest.fixture(scope="module")
def revalorisations() -> RevalorisationsPensions:
    return RevalorisationsPensions(RACINE_DONNEES)


def _retraite(simulateur, **options):
    """Une comparaison pour une carrière paramétrique, et sa pension d'aujourd'hui."""
    carriere = simulateur.carriere_simple(**options)
    return simulateur.simuler(carriere)


# -- la série ------------------------------------------------------------------


def test_la_serie_remonte_a_1949_et_s_arrete_au_coefficient_de_2026(revalorisations):
    """Première et dernière lignes du barème de la Cnav : le 1er janvier 1949,
    et le 1er janvier 2026 à 1,009 — le chiffre de la circulaire 2025/29, que
    le registre de veille porte déjà."""
    generales = revalorisations.generales
    assert generales[0].date_effet == date(1949, 1, 1)
    assert generales[-1].date_effet == date(2026, 1, 1)
    assert generales[-1].coefficient == 1.009
    assert all(1.0 <= r.coefficient <= 1.25 for r in generales)
    assert all(r.fiabilite == Fiabilite.HAUTE for r in generales)


def test_une_annee_sans_ligne_est_une_annee_sans_revalorisation(revalorisations):
    """Le gel de 2014, le 1,000 de 2016 et le report de 2018 au 1er janvier
    2019 : trois années sans date d'effet, et c'est ce que le droit a servi."""
    annees = {r.date_effet.year for r in revalorisations.generales}
    assert not {2014, 2016, 2018} & annees
    assert {2013, 2015, 2017, 2019} <= annees


def test_2020_porte_cinq_tranches_selon_la_pension_de_decembre_2019(revalorisations):
    """Loi n° 2019-1446, art. 81 : 1 % jusqu'à 2 000 € par mois, puis 0,8, 0,6
    et 0,4 % par marches de quelques euros, et 0,3 % au-delà de 2 014 €."""
    def coefficient_2020(mensuel):
        return revalorisations.generale(
            date(2019, 12, 31), date(2020, 12, 31), False, mensuel)[0]

    assert coefficient_2020(1500.0) == 1.01
    assert coefficient_2020(2000.0) == 1.01
    assert coefficient_2020(2000.01) == 1.008
    assert coefficient_2020(2010.0) == 1.006
    assert coefficient_2020(2014.0) == 1.004
    assert coefficient_2020(2014.01) == 1.003
    assert coefficient_2020(9000.0) == 1.003
    with pytest.raises(ValueError):
        revalorisations.generale(date(2019, 12, 31), date(2020, 12, 31), False, None)


def test_la_serie_des_pensions_recoupe_celle_des_salaires_la_ou_le_droit_les_confond(
        simulateur, revalorisations):
    """Depuis 2021, la même instruction fixe le coefficient des pensions servies
    et celui des salaires portés au compte : les deux séries, lues dans deux
    publications différentes de la caisse, doivent donner le même nombre. En
    2019 et en 2020, les lois de financement n'ont limité que les PENSIONS — à
    0,3 % —, et les deux séries s'écartent, comme elles le doivent."""
    colonne = next(table for annee, mois, table
                   in simulateur.macro.revalorisation_portee_au_compte
                   if (annee, mois) == (2026, 1))
    pensions = {r.date_effet: r.coefficient for r in revalorisations.generales
                if not r.par_tranche}
    for annee in (2021, 2022, 2024, 2025, 2026):
        salaires = colonne[annee - 1] / colonne[annee] if annee < 2026 else colonne[2025]
        # La table des salaires est arrondie à trois décimales : un millième
        # et demi d'écart est l'arrondi, pas un désaccord.
        assert pensions[date(annee, 1, 1)] == pytest.approx(salaires, abs=1.5e-3), annee
    assert colonne[2018] / colonne[2019] > pensions[date(2019, 1, 1)] + 0.01


def test_la_fonction_publique_ne_s_ecarte_du_regime_general_qu_en_2004(revalorisations):
    """1,5 % par décret au 1er janvier 2004, là où le régime général recevait
    1,7 % ; les quatre années suivantes, les décrets et l'arrêté disent le même
    nombre, et c'est ce qui autorise à ne tenir qu'une série après 2008."""
    generales = {r.date_effet: r.coefficient for r in revalorisations.generales
                 if not r.par_tranche}
    publiques = {r.date_effet: r.coefficient for r in revalorisations.fonction_publique}
    assert publiques[date(2004, 1, 1)] == 1.015
    assert generales[date(2004, 1, 1)] == 1.017
    for effet, coefficient in publiques.items():
        if effet.year > 2004:
            assert generales[effet] == coefficient, effet
    assert all(r.fiabilite == Fiabilite.CERTIFIEE for r in revalorisations.fonction_publique)


# -- les règles ------------------------------------------------------------------


def test_qui_part_cette_annee_ou_plus_tard_n_a_pas_de_pension_d_aujourd_hui(simulateur):
    """La pension du départ est alors la seule qu'il y ait à dire."""
    for age in (64, 67):
        comparaison = _retraite(simulateur, annee_naissance=1962, sexe="H",
                                affiliation="salarie_prive_non_cadre",
                                age_debut=20, age_liquidation=age)
        assert comparaison.carriere.annee_liquidation >= 2026
        assert comparaison.aujourd_hui is None


def test_la_revalorisation_du_jour_du_depart_n_est_pas_servie_au_regime_general(
        simulateur):
    """Une pension du régime général prenant effet le 1er janvier 2019 est
    calculée sur des salaires déjà revalorisés ce jour-là : elle ne reçoit pas
    en plus les 0,3 % du 1er janvier 2019. Sa première revalorisation est celle
    de 2020, 1 % : aux neuf dixièmes du salaire moyen, ses pensions de décembre
    2019 font moins de 2 000 € par mois (loi n° 2019-1446, article 81). L'assuré
    est né le 1er janvier 1957 : il a 62 ans ce jour-là."""
    comparaison = _retraite(simulateur, annee_naissance=1957, sexe="H",
                            affiliation="salarie_prive_non_cadre", niveau_salaire=0.9,
                            age_debut=20, age_liquidation=62, jour_naissance=1)
    assert str(comparaison.carriere.date_liquidation) == "janvier 2019"
    base = next(r for r in comparaison.aujourd_hui.actuel.regimes
                if r.regime == "regime_general")
    attendu = 1.01 * 1.004 * 1.011 * 1.04 * 1.008 * 1.053 * 1.022 * 1.009
    assert base.regle == REGLE_GENERALE
    assert base.coefficient == pytest.approx(attendu, rel=1e-12)


def test_la_fonction_publique_suit_le_point_d_indice_jusqu_en_2003(simulateur):
    """Un fonctionnaire parti le 1er janvier 1998 a vu sa pension suivre le
    traitement de son indice jusqu'au 31 décembre 2003, puis 1,5 % au 1er
    janvier 2004, puis les décrets et l'article L. 161-23-1. Les tableaux
    d'assimilation ne sont pas suivis, et la fiabilité le dit."""
    comparaison = _retraite(simulateur, annee_naissance=1938, sexe="H",
                            affiliation="fonctionnaire_etat",
                            age_debut=22, age_liquidation=60, jour_naissance=1)
    assert str(comparaison.carriere.date_liquidation) == "janvier 1998"
    etat = next(r for r in comparaison.aujourd_hui.actuel.regimes
                if r.regime == "fonction_publique_etat")
    revalorisations = simulateur.revalorisations
    perequation = 5249.33 * 6.55957 / 32567  # point du 31 décembre 2003 / du 1er janvier 1998
    decrets = 1.015 * 1.02 * 1.018 * 1.018 * 1.011 * 1.008
    generale = revalorisations.generale(date(2009, 1, 1), date(2026, 12, 31), True,
                                        comparaison.aujourd_hui.actuel.mensuel_decembre_2019)[0]
    assert etat.regle == REGLE_FONCTION_PUBLIQUE
    assert etat.coefficient == pytest.approx(perequation * decrets * generale, rel=2e-6)
    assert etat.fiabilite == Fiabilite.MOYENNE


def test_la_pension_militaire_d_avant_1960_suit_le_salaire_moyen_puis_le_point(simulateur):
    """La série du point commence en 1960. La pension servie depuis 1955 suit jusque-là le salaire
    moyen par tête, qui gagne 9,519 %, 9,545 %, 13,343 %, 9,453 % et 7,992 % de 1956 à 1960, puis
    le point, de 2 336 F le 1er janvier 1960 à 8 274 F le 1er avril 1974. Le modèle la servait en
    1974 à son montant de 1955."""
    pension = SimpleNamespace(regime="fonction_publique_etat", type_calcul="annuites")
    salaires = 1.09519 * 1.09545 * 1.13343 * 1.09453 * 1.07992
    servie = PensionServie(simulateur).coefficient(
        pension, 1955, date(1955, 4, 1), date(1974, 4, 1), None)[0]
    assert servie == pytest.approx(salaires * 8274 / 2336, rel=2e-6)


def test_un_regime_special_parti_avant_2009_est_estime(simulateur):
    """Avant les décrets de 2008, la pension d'un cheminot suivait les
    salaires de ses collègues en activité, qu'aucune série ne donne."""
    comparaison = _retraite(simulateur, annee_naissance=1955, sexe="H",
                            affiliation="agent_sncf", age_debut=20, age_liquidation=52)
    sncf = next(r for r in comparaison.aujourd_hui.actuel.regimes if r.regime == "sncf")
    assert sncf.regle == pont.constante_du_droit("revalorisation", "REGLE_REGIME_SPECIAL")
    assert sncf.fiabilite == Fiabilite.ESTIMEE


@pytest.mark.parametrize("regime, coefficient", [
    ("ieg", 1.004), ("sncf", 1.004), ("ratp", 1.004), ("opera_de_paris", 1.004),
    ("comedie_francaise", 1.004), ("crpcen", 1.01), ("regime_general", 1.01),
])
def test_cinq_regimes_speciaux_ont_leur_coefficient_d_avril_2009(simulateur, regime, coefficient):
    """« Le coefficient de revalorisation applicable au 1er avril 2009, mentionné au III de l'article
    45 de l'annexe 3 au statut national du personnel des industries électriques et gazières [...], à
    l'article 17 du décret du 5 avril 1968 [...], à l'article 15 du décret du 11 octobre 1968 [...], au
    III de l'article 51 du décret n° 2008-637 [...] et au III de l'article 35 du décret n° 2008-639
    [...], est égal à 1,004 » (arrêté du 30 avril 2009, article 1er), quand celui du régime général est
    1,01 (circulaire Cnav n° 2009/31). Un an plus tard, 1,009 pour tous."""
    servie = PensionServie(simulateur)
    pension = SimpleNamespace(regime=regime, type_calcul="annuites")
    un_an = [servie.coefficient(pension, 2009, date(2009, 2, 1), jusqu_a, None)[0]
             for jusqu_a in (date(2009, 3, 31), date(2009, 4, 1), date(2010, 4, 1))]
    assert un_an == pytest.approx([1.0, coefficient, coefficient * 1.009], rel=1e-12)


def test_les_points_d_avant_1999_changent_d_echelle_avec_l_arrco(simulateur):
    """Un point Arrco servi en 1990 est un point de l'ancienne unité : au
    1er janvier 1999 il en est devenu 0,387464 de la nouvelle. Sa pension de
    2026 est ce nombre de points nouveaux à la valeur de 2026."""
    comparaison = _retraite(simulateur, annee_naissance=1925, sexe="H",
                            affiliation="salarie_prive_cadre",
                            age_debut=20, age_liquidation=65, niveau_salaire=2.0)
    arrco = next(r for r in comparaison.aujourd_hui.actuel.regimes if r.regime == "arrco")
    depart = comparaison.carriere.date_liquidation
    assert depart.annee == 1990
    valeur_1990 = liquider.valeur_du_point(simulateur.scenario_actuel, "arrco", depart)[0]
    assert arrco.regle == REGLE_POINT
    assert arrco.coefficient == pytest.approx(0.387464 * POINT_AGIRC_ARRCO_2026 / valeur_1990,
                                             rel=1e-12)


def test_la_liquidation_sert_la_valeur_du_point_du_jour(simulateur):
    """Une pension se liquide « par la valeur de service du point de retraite
    du régime à cette même date » (circulaire Agirc-Arrco 2020-02-DRJ, sur
    l'article 92 de l'accord du 17 novembre 2017) : celle de son jour, non
    celle du 31 décembre. Un départ de janvier 2022 a 1,2841 €, un départ de
    novembre 1,3498 €, après le relèvement de 5,12 %. L'Agirc et l'Arrco se
    relevaient au 1er avril, au 1er novembre depuis 2016 ; le régime unifié
    naît le 1er janvier 2019 à la valeur de l'Arrco, que le point Agirc
    converti retrouve. Au-delà de la dernière valeur publiée, un départ
    antérieur au 1er novembre prend la valeur prolongée de l'année d'avant.
    Un régime que la table ne date pas garde la valeur de l'année."""
    actuel = simulateur.scenario_actuel

    def au(code, annee, mois):
        return liquider.valeur_du_point(actuel, code, DateMois(annee, mois))[0]

    def de_l_annee(code, annee):
        return liquider.valeur_du_point(actuel, code, annee)[0]

    assert au("agirc_arrco", 2022, 1) == au("agirc_arrco", 2022, 10) == 1.2841
    assert au("agirc_arrco", 2022, 11) == de_l_annee("agirc_arrco", 2022) == 1.3498
    assert au("agirc_arrco", 2023, 10) == 1.3498
    assert au("agirc_arrco", 2019, 3) == 1.2588
    assert au("agirc", 2019, 3) == pytest.approx(0.4378, abs=1e-9)
    assert au("arrco", 2018, 2) == 1.2513
    assert (au("agirc", 2012, 3), au("agirc", 2012, 4)) == (0.4233, 0.4330)
    assert au("arrco", 1999, 3) == pytest.approx(6.5596 / 6.55957, abs=1e-6)
    for annee in (2027, 2030, 2040):
        assert au("agirc_arrco", annee, 10) == de_l_annee("agirc_arrco", annee - 1)
        assert au("agirc_arrco", annee, 11) == de_l_annee("agirc_arrco", annee)
    assert au("ircantec", 2022, 3) == de_l_annee("ircantec", 2022)


def test_la_pension_menee_recoit_le_relevement_de_novembre(simulateur):
    """La pension liquidée en février 2022, à 1,2841 € le point, n'a rien reçu
    en juin ; en décembre, le relèvement du 1er novembre, 5,12 %. Lue à la
    valeur de l'année, elle l'avait dès son départ et ne le recevait plus."""
    servie = PensionServie(simulateur)
    pension = SimpleNamespace(regime="agirc_arrco", type_calcul="points")
    depart = date(2022, 2, 1)
    assert servie.coefficient(pension, 2022, depart, date(2022, 6, 1), None)[0] == 1.0
    assert servie.coefficient(pension, 2022, depart, date(2022, 12, 31), None)[0] == (
        pytest.approx(1.3498 / 1.2841, rel=1e-12))


@pytest.mark.exterieure("Agirc-Arrco, circulaire 2020-02-DRJ, fiche 1, I.2")
def test_les_pensions_de_2018_passent_au_point_unifie_sans_changer(simulateur):
    """L'exemple de la circulaire Agirc-Arrco 2020-02-DRJ (fiche 1, I.2) : 6 000 €
    de pensions au 31 décembre 2018, 2 400 € de l'Agirc et 3 600 € de l'Arrco,
    font au 1er janvier 2019 1 906,58 et 2 859,87 points du régime unifié,
    « en divisant son montant par la valeur de service du point du régime au
    1er janvier 2019 », 1,2588 € : 6 000 € encore en janvier, puis le 1 % du
    1er novembre. À la valeur de l'année, le scénario 1 servait ce relèvement
    dès janvier."""
    servie = PensionServie(simulateur)
    decembre_2018 = date(2018, 12, 1)
    for code, montant, points in (("agirc", 2400.0, 1906.58), ("arrco", 3600.0, 2859.87)):
        pension = SimpleNamespace(regime=code, type_calcul="points")
        assert montant / 1.2588 == pytest.approx(points, abs=0.005)
        janvier = servie.coefficient(pension, 2018, decembre_2018, date(2019, 1, 1), None)[0]
        assert montant * janvier == pytest.approx(montant, abs=0.005), code
        decembre = servie.coefficient(pension, 2018, decembre_2018, date(2019, 12, 1),
                                      None)[0]
        assert montant * decembre == pytest.approx(points * 1.2714, abs=0.01), code


def test_la_tranche_de_2020_suit_la_retraite_de_decembre_2019(simulateur):
    """Une petite retraite reçoit 1 % en 2020, une grosse 0,3 % : le même
    salarié non cadre, à deux niveaux de salaire, n'a pas le même coefficient."""
    petite, grosse = (
        _retraite(simulateur, annee_naissance=1950, sexe="H",
                  affiliation="salarie_prive_cadre", age_debut=22,
                  age_liquidation=62, niveau_salaire=niveau)
        for niveau in (0.6, 3.0)
    )
    assert petite.aujourd_hui.actuel.mensuel_decembre_2019 <= 2000.0
    assert grosse.aujourd_hui.actuel.mensuel_decembre_2019 > 2014.0

    def base(comparaison):
        return next(r.coefficient for r in comparaison.aujourd_hui.actuel.regimes
                    if r.regime == "regime_general")

    assert base(petite) / base(grosse) == pytest.approx(1.01 / 1.003, rel=1e-12)


def test_la_majoration_pour_enfants_suit_le_regime_qui_la_porte(simulateur):
    """Un cadre de quatre enfants : sa majoration a trois parts, du régime
    général, de l'Agirc et de l'Arrco, et chacune suit son régime — la base
    ses coefficients, la complémentaire la valeur de son point, comme son
    plafond. Ce n'est pas le coefficient moyen de toutes ses pensions, que le
    modèle lui appliquait avant d'avoir les parts."""
    comparaison = _retraite(simulateur, annee_naissance=1953, sexe="H",
                            affiliation="salarie_prive_cadre", age_debut=22,
                            age_liquidation=62, niveau_salaire=2.5, nombre_enfants=4)
    majoration = next(a for a in comparaison.actuel.avantages_appliques
                      if a.code == "majoration_enfants")
    assert {code for code, _ in majoration.par_regime} == {"agirc", "arrco", "regime_general"}
    actuel = comparaison.aujourd_hui.actuel
    coefficients = {r.regime: r.coefficient for r in actuel.regimes}
    parts = sum(part for _, part in majoration.par_regime)
    assert parts == pytest.approx(majoration.montant, rel=1e-12)
    assert actuel.coefficient_majoration == pytest.approx(
        sum(part * coefficients[code] for code, part in majoration.par_regime) / parts,
        rel=1e-12)
    moyen = (sum(r.au_depart * r.coefficient for r in actuel.regimes)
             / sum(r.au_depart for r in actuel.regimes))
    assert actuel.coefficient_majoration != pytest.approx(moyen, rel=1e-6)


def test_les_systemes_prospectifs_sont_le_systeme_1_pour_qui_etait_deja_parti(simulateur):
    """Qui a liquidé avant la bascule garde sa pension : elle a reçu les
    mêmes revalorisations que celle du système 1, au centime."""
    comparaison = _retraite(simulateur, annee_naissance=1950, sexe="H",
                            affiliation="salarie_prive_non_cadre",
                            age_debut=20, age_liquidation=62, niveau_salaire=0.8)
    aujourd_hui = comparaison.aujourd_hui
    for cle in ("notionnel_prospectif", "notionnel_prospectif_employeur"):
        assert aujourd_hui.notionnels[cle] == aujourd_hui.actuel.pension_annuelle


def test_les_systemes_retroactifs_suivent_la_regle_de_la_page_cout(simulateur):
    """La pension notionnelle servie suit la règle que la page Coût lui prête :
    l'indice du compte, de la liquidation à l'année courante. Après la bascule,
    ``tests/js/scenarios-purs.test.js`` la tient."""
    comparaison = _retraite(simulateur, annee_naissance=1950, sexe="H",
                            affiliation="salarie_prive_non_cadre",
                            age_debut=20, age_liquidation=62, niveau_salaire=0.8)
    reel = simulateur.revalorisation_servie.coefficient(2012, 2026)
    prix = simulateur.macro.coefficient_prix(2012, 2026)
    retro = comparaison.notionnel_retroactif.pension_annuelle
    assert comparaison.aujourd_hui.notionnels["notionnel_retroactif"] == pytest.approx(
        retro * prix * reel, rel=1e-12)
    assert comparaison.aujourd_hui.coefficients_notionnels["notionnel_retroactif"] == reel


def test_la_garantie_vieillesse_se_calcule_aujourd_hui(simulateur):
    """Une retraitée partie à 62 ans en 2020 a 68 ans : la garantie lui est
    ouverte, et elle regarde sa pension d'aujourd'hui, pas celle de ses 65 ans."""
    comparaison = _retraite(simulateur, annee_naissance=1958, sexe="F",
                            affiliation="salarie_prive_non_cadre", age_debut=20,
                            age_liquidation=62, niveau_salaire=0.3, nombre_enfants=3)
    aujourd_hui = comparaison.aujourd_hui
    plancher = (800.0 + 250.0) * 12.0
    assert aujourd_hui.garantie_vieillesse > 0
    assert aujourd_hui.plancher_garantie == pytest.approx(plancher, rel=1e-12)
    # La garantie est dégressive (décision 100 du programme, 9 novembre 2026) :
    # ses ressources d'aujourd'hui dépassent la moitié du plancher, et elle
    # n'en retire que la moitié au-delà. Le total passe donc le plancher.
    ressources = aujourd_hui.ressources_garantie
    pivot = 0.5 * plancher
    assert pivot < ressources < plancher
    assert aujourd_hui.garantie_vieillesse == pytest.approx(
        pivot - 0.5 * (ressources - pivot), rel=1e-12)
    assert aujourd_hui.notionnels["notionnel_liberal"] + aujourd_hui.rente_capitalisee == (
        pytest.approx(ressources + pivot - 0.5 * (ressources - pivot), rel=1e-12))


def test_la_rente_du_pilier_d_aujourd_hui_est_celle_de_la_liquidation():
    """La rente du pilier est nominale et constante : aujourd'hui, en euros
    d'aujourd'hui, elle vaut ce qu'elle valait au départ. Ce calcul la portait
    sur les prix jusqu'au 23 septembre 2026, une indexation que le contrat ne
    prévoit pas. Il faut une bascule passée pour qu'un retraité d'aujourd'hui
    ait un pilier : 2018, et un départ en 2022, d'une fonctionnaire, qui le verse
    dès la bascule."""
    simulateur = Simulateur(Parametres(annee_bascule=2018))
    comparaison = _retraite(simulateur, annee_naissance=1958, sexe="F",
                            affiliation="fonctionnaire_etat", age_debut=20,
                            age_liquidation=64, niveau_salaire=0.8)
    assert comparaison.carriere.annee_liquidation < comparaison.aujourd_hui.annee
    liberal = comparaison.notionnel_liberal
    assert liberal.rente_capitalisation_obligatoire > 0.0
    assert comparaison.aujourd_hui.rente_capitalisee == liberal.rente_capitalisation_obligatoire
    assert (comparaison.aujourd_hui.rente_capitalisee_volontaire
            == liberal.rente_capitalisation_volontaire)


def test_une_rente_nominale_ne_perd_que_les_prix(simulateur):
    """Le coefficient de la rente du pilier, pour les masses de la page Coût :
    un l'année de la liquidation, le rapport des prix ensuite."""
    revalorisation = simulateur.revalorisation_servie
    assert revalorisation.coefficient_nominal(2030, 2030) == 1.0
    assert revalorisation.coefficient_nominal(2030, 2025) == 1.0
    assert revalorisation.coefficient_nominal(2030, 2040) == pytest.approx(
        simulateur.macro.coefficient_prix(2040, 2030))
    assert revalorisation.coefficient_nominal(2030, 2040) < 1.0


def test_le_stock_reindexe_suit_la_regle_du_compte_au_dela_de_la_bascule():
    """Sous la variante ``reindexe``, une bascule passée — 2020 — fait suivre
    au stock la règle du compte de 2021 à aujourd'hui, prospectif compris."""
    simulateur = Simulateur(Parametres(annee_bascule=2020,
                                       revalorisation_stock=RevalorisationStock.REINDEXE))
    comparaison = _retraite(simulateur, annee_naissance=1950, sexe="H",
                            affiliation="salarie_prive_non_cadre",
                            age_debut=20, age_liquidation=62, niveau_salaire=0.8)
    reel = simulateur.revalorisation_servie.coefficient(2020, 2026)
    assert reel != 1.0
    jusqu_bascule = comparaison.aujourd_hui.notionnels["notionnel_prospectif"] / (
        simulateur.macro.coefficient_prix(2020, 2026) * reel)
    assert jusqu_bascule < comparaison.aujourd_hui.actuel.pension_annuelle


# -- le cas type refait à la main ----------------------------------------------

#: Les revalorisations du régime général reçues par une pension prenant effet
#: le 1er janvier 2012, recopiées du barème « Coefficients de revalorisation
#: des retraites » de la Cnav. Celle de 2020 est celle des retraites qui ne
#: dépassaient pas 2 000 € par mois en décembre 2019.
REVALORISATIONS_DEPUIS_2012 = (
    ("2012-04-01", 1.021), ("2013-04-01", 1.013), ("2015-10-01", 1.001),
    ("2017-10-01", 1.008), ("2019-01-01", 1.003), ("2020-01-01", 1.010),
    ("2021-01-01", 1.004), ("2022-01-01", 1.011), ("2022-07-01", 1.040),
    ("2023-01-01", 1.008), ("2024-01-01", 1.053), ("2025-01-01", 1.022),
    ("2026-01-01", 1.009),
)

#: Valeur de service du point Arrco au jour du départ, en janvier 2012 — celle
#: du 1er avril 2011, la hausse de 2012 ne venant qu'au 1er avril, à 1,2414 € —,
#: et du point Agirc-Arrco en vigueur à la fin de 2026 : gelé du 1er novembre
#: 2024 au 31 octobre 2026, relevé de 1,4 % au 1er novembre 2026 (décision du
#: conseil d'administration du 14 octobre 2026).
POINT_ARRCO_JANVIER_2012 = 1.2135
POINT_AGIRC_ARRCO_2026 = 1.4587


def test_le_cas_type_d_un_retraite_se_refait_a_la_main(simulateur):
    """Un salarié non cadre né le 1er janvier 1950, au travail de 20 à 62 ans,
    parti en janvier 2012 — et sa pension de 2026, refaite sans le moteur.

    La pension de DÉPART est celle du modèle, que d'autres tests confrontent
    à OpenFisca et aux exemples des caisses. Tout ce qui suit se refait ici :
    la base multipliée par les treize revalorisations du barème, la
    complémentaire convertie en points et servie à la valeur de 2026. Et la
    différence avec ce que la page affichait avant — la pension de départ
    ramenée en euros de 2026 par l'indice des prix — est ce que le retraité
    a perdu.
    """
    comparaison = _retraite(simulateur, annee_naissance=1950, sexe="H",
                            affiliation="salarie_prive_non_cadre", age_debut=20,
                            age_liquidation=62, niveau_salaire=0.8,
                            jour_naissance=1)
    depart = {p.regime: p.montant for p in comparaison.actuel.pensions_par_regime}
    assert str(comparaison.carriere.date_liquidation) == "janvier 2012"
    assert set(depart) == {"regime_general", "arrco", "arrco_tranche_2"}
    assert depart["arrco_tranche_2"] == 0.0

    # Décembre 2019 choisit la tranche de 2020 : la base menée à fin 2019, la
    # complémentaire à la valeur du point de fin 2019.
    base_2019 = depart["regime_general"]
    for effet, coefficient in REVALORISATIONS_DEPUIS_2012:
        if effet < "2020":
            base_2019 *= coefficient
    arrco_2019 = depart["arrco"] / POINT_ARRCO_JANVIER_2012 * 1.2714
    assert (base_2019 + arrco_2019) / 12 <= 2000.0

    base = depart["regime_general"]
    for _, coefficient in REVALORISATIONS_DEPUIS_2012:
        base *= coefficient
    points = depart["arrco"] / POINT_ARRCO_JANVIER_2012
    complementaire = points * POINT_AGIRC_ARRCO_2026
    aujourd_hui = comparaison.aujourd_hui.actuel
    assert aujourd_hui.pension_annuelle == pytest.approx(base + complementaire, rel=1e-12)
    assert aujourd_hui.mensuel_decembre_2019 == pytest.approx(
        (base_2019 + arrco_2019) / 12, rel=1e-12)

    # Ce que la page affichait : la pension de départ ramenée en euros de 2026.
    # La vraie est plus petite, parce que ni la base ni la complémentaire n'ont
    # suivi les prix.
    affichee_avant = comparaison.en_euros_constants(comparaison.actuel.pension_annuelle)
    assert aujourd_hui.pension_annuelle < affichee_avant
    assert base < depart["regime_general"] * simulateur.macro.coefficient_prix(2012, 2026)
    assert complementaire < depart["arrco"] * simulateur.macro.coefficient_prix(2012, 2026)


def test_le_site_sert_le_cas_type_refait_a_la_main(simulateur):
    """Le même retraité, saisi sur le site : le témoin ``retraite_cas_type_2012``
    en porte la pension d'aujourd'hui, et le portage JavaScript y est tenu au
    milliardième (``tests/js/comparer.mjs``). Ce que la page affiche à ce
    retraité est donc le chiffre refait à la main ci-dessus."""
    temoin = json.loads((TEMOINS / "simulations.json").read_text(encoding="utf-8"))[
        "retraite_cas_type_2012"]["resultat"]["aujourd_hui"]["actuel"]
    comparaison = _retraite(simulateur, annee_naissance=1950, sexe="H",
                            affiliation="salarie_prive_non_cadre", age_debut=20,
                            age_liquidation=62, niveau_salaire=0.8)
    assert temoin["pension_annuelle"] == pytest.approx(
        comparaison.aujourd_hui.actuel.pension_annuelle, rel=1e-12)
    assert {r["regime"]: r["coefficient"] for r in temoin["par_regime"]} == pytest.approx(
        {r.regime: r.coefficient for r in comparaison.aujourd_hui.actuel.regimes}, rel=1e-12)


# -- le cas type du COR ---------------------------------------------------------


@pytest.fixture(scope="module")
def cor() -> dict:
    return json.loads((TEMOINS / "cor_pouvoir_achat_retraite.json").read_text(encoding="utf-8"))


#: Le mois où les complémentaires revalorisent leur point : le 1er avril
#: jusqu'en 2015, le 1er novembre depuis 2016. La série du dépôt porte la
#: valeur du 31 décembre ; le COR raisonne sur la pension de l'année.
def _mois_du_point(annee: int) -> int:
    return 4 if annee <= 2015 else 11


def _prelevements(cas_type: str, annee: int, part: str) -> float:
    """Les prélèvements sur la pension, sous les conventions du COR (annexe
    méthodologique, § 3.3) : CSG à 6,2 % puis 6,6 % depuis 2005 ; 8,3 %
    depuis 2018 pour le cadre, en 2018 seulement pour le non-cadre, qui
    retrouve le taux médian en 2019 ; CRDS ; Casa depuis 2013 ; cotisation
    maladie de 1 % sur les complémentaires."""
    if cas_type == "cadre":
        csg = 0.083 if annee >= 2018 else 0.066 if annee >= 2005 else 0.062
    else:
        csg = 0.083 if annee == 2018 else 0.066 if annee >= 2005 else 0.062
    casa = 0.003 if annee >= 2013 else 0.0
    maladie = 0.0 if part == "cnav" else 0.01
    return csg + 0.005 + casa + maladie


def _pouvoir_d_achat(simulateur, cas_type: str, composition: dict, generation: int,
                     annee: int, inflation_2026: float) -> float:
    """L'indicateur du COR, refait avec les séries du dépôt."""
    depart = generation + 60
    revalorisations = simulateur.revalorisations
    actuel = simulateur.scenario_actuel
    # Le non-cadre ne dépasse pas 2 000 € par mois en 2019, le cadre si : le
    # COR le dit (1 % et 0,3 % en 2020).
    mensuel_2019 = 1500.0 if cas_type == "non_cadre" else 5000.0

    def mensuel(part: str, an: int, mois: int) -> float:
        if part == "cnav":
            return revalorisations.generale(date(depart, 1, 1), date(an, mois, 1),
                                            False, mensuel_2019)[0]
        valeur = liquider.valeur_du_point(actuel, part, an if mois >= _mois_du_point(an) else an - 1)[0]
        echelle = actuel.conversions_points.echelle(part, depart, an)[0]
        return echelle * valeur / liquider.valeur_du_point(actuel, part, depart - 1)[0]

    def net(an: int) -> float:
        return sum(
            poids * sum(mensuel(part, an, mois) for mois in range(1, 13)) / 12
            * (1 - _prelevements(cas_type, an, part))
            for part, poids in composition.items()
        )

    prix = simulateur.macro.coefficient_prix(depart, annee)
    if annee == 2026:
        prix *= (1 + inflation_2026) / (1 + simulateur.macro.inflation(2026))
    return net(annee) / net(depart) / prix - 1


@pytest.mark.exterieure("COR, rapport annuel de juin 2026, figure 3.14")
def test_le_pouvoir_d_achat_du_non_cadre_du_cor_est_retrouve(simulateur, cor):
    """Figure 3.14 du rapport de juin 2026 : entre son départ et 2026, le
    non-cadre a perdu 6,2 % de pouvoir d'achat s'il est né en 1937 (parti en
    1997) et 5,0 % s'il est né en 1952 (parti en 2012). Le dépôt retrouve les
    quatre générations à un dixième de point, 2026 compris — l'inflation de
    cette année-là est celle que le COR prévoit, 1,9 %.

    C'est le chemin exact de la pension d'un retraité : les coefficients du
    régime général, date d'effet par date d'effet, la valeur du point Arrco,
    ses changements d'échelle et sa fusion dans l'Agirc-Arrco. Une ligne
    manquante ou lue de travers dans le barème se verrait ici.
    """
    composition = cor["conventions"]["composition"]["non_cadre"]
    for generation, serie in cor["series"]["non_cadre"].items():
        publie = serie[-1]
        refait = _pouvoir_d_achat(simulateur, "non_cadre", composition, int(generation),
                                  2026, 0.019)
        assert refait == pytest.approx(publie, abs=1e-3), generation


@pytest.mark.exterieure("COR, rapport annuel de juin 2026, figure 3.14")
def test_le_non_cadre_de_1952_se_suit_annee_apres_annee(simulateur, cor):
    """Les quinze années de la génération 1952, à trois dixièmes de point.

    Trois écarts restent, et ils ont leur cause : la Casa n'est due que
    depuis avril 2013, quand la convention ci-dessus la compte toute l'année ;
    la prime de 40 € versée en 2015 aux retraites de moins de 1 200 € n'est
    pas une revalorisation, et le dépôt ne la sert pas ; 2019 et 2020 gardent
    un quart de point, que les conventions publiées n'expliquent pas.
    """
    composition = cor["conventions"]["composition"]["non_cadre"]
    for rang, publie in enumerate(cor["series"]["non_cadre"]["1952"]):
        annee = 2012 + rang
        refait = _pouvoir_d_achat(simulateur, "non_cadre", composition, 1952, annee, 0.019)
        assert refait == pytest.approx(publie, abs=3e-3), annee


def test_le_cadre_du_cor_est_retrouve_a_un_tiers_de_point(simulateur, cor):
    """Le cadre perd davantage — 10,8 % né en 1937, 7,8 % né en 1952 —, parce
    que 64 % de sa pension est complémentaire et que sa CSG est au taux
    normal. Le dépôt le retrouve à 0,4 point en 2026 et à 0,2 point en 2025 :
    l'écart de 2026 est propre au cadre et à l'année prévisionnelle, aucune
    hypothèse d'inflation ou de revalorisation de novembre ne le résorbe sans
    ouvrir celui du non-cadre, et il est déclaré comme tel dans limites.md."""
    composition = cor["conventions"]["composition"]["cadre"]
    for generation, serie in cor["series"]["cadre"].items():
        depart = int(generation) + 60
        for annee, tolerance in ((2025, 2e-3), (2026, 4e-3)):
            publie = serie[annee - depart]
            refait = _pouvoir_d_achat(simulateur, "cadre", composition, int(generation),
                                      annee, 0.019)
            assert refait == pytest.approx(publie, abs=tolerance), (generation, annee)


def test_la_pension_de_points_servie_apres_le_dernier_bareme_ne_baisse_pas(simulateur):
    """L'Ircantec ne relève son point qu'au 1er janvier (arrêté annuel de la
    valeur de service) : une pension servie en février vaut autant en mai de
    la même année, y compris après la dernière valeur publiée (2026), où le
    moteur la menait du point projeté du départ au point publié de 2026 :
    −1,7 % en 2027, −45 % en 2060 (action 194, pistes du balayage). D'une
    année à l'autre, au-delà du dernier barème, elle ne baisse pas non plus."""
    servie = PensionServie(simulateur)
    pension = SimpleNamespace(regime="ircantec", type_calcul="points")
    for annee in (2027, 2040, 2060):
        assert servie.coefficient(pension, annee, date(annee, 2, 1), date(annee, 5, 1),
                                  None)[0] == pytest.approx(1.0, rel=1e-12), annee
    assert servie.coefficient(pension, 2030, date(2030, 2, 1), date(2035, 2, 1),
                              None)[0] >= 1.0
    # L'Agirc-Arrco relève son point au 1er novembre : servie en décembre 2027,
    # la pension vaut autant en juin 2028.
    agirc_arrco = SimpleNamespace(regime="agirc_arrco", type_calcul="points")
    assert servie.coefficient(agirc_arrco, 2027, date(2027, 12, 1), date(2028, 6, 1),
                              None)[0] == pytest.approx(1.0, rel=1e-12)


@pytest.mark.parametrize("regime, type_calcul", [
    ("regime_general", "annuites"), ("cssm_mayotte", "annuites"),
    ("fonction_publique_etat", "annuites"), ("cnracl", "annuites"), ("sncf", "annuites"),
    ("chemins_fer_secondaires", "annuites"), ("cnavpl", "points"), ("ircantec", "points"),
])
def test_une_pension_servie_suit_les_prix_apres_la_derniere_revalorisation_parue(
        simulateur, regime, type_calcul):
    """« Les pensions de vieillesse [...] sont revalorisées, au 1er janvier de
    chaque année, par application du coefficient mentionné à l'article
    L. 161-25 » (L. 161-23-1), l'évolution des prix de l'année écoulée, que
    L. 16 du code des pensions reprend. Après la dernière parue, celle du
    1er janvier 2026 (+0,9 %), les prix projetés la donnent, comme ils
    projettent la valeur d'un point : une pension servie en juin 2030 a reçu
    dix revalorisations en juin 2040, aucune en décembre 2030 ; servie en juin
    2025, elle a reçu en juin 2028 celle de 2026, puis les prix de 2026 et de
    2027. Le modèle s'arrêtait à 2026 : une pension militaire servie dès 2020
    perdait 27 % en euros constants avant un départ en 2044."""
    servie = PensionServie(simulateur)
    pension = SimpleNamespace(regime=regime, type_calcul=type_calcul)
    prix = simulateur.macro.coefficient_prix

    def mene(debut: date, fin: date) -> float:
        return servie.coefficient(pension, debut.year, debut, fin, None)[0]

    assert mene(date(2030, 6, 1), date(2030, 12, 1)) == pytest.approx(1.0, rel=1e-12)
    assert mene(date(2030, 6, 1), date(2040, 6, 1)) == pytest.approx(prix(2029, 2039), rel=1e-12)
    assert mene(date(2025, 6, 1), date(2028, 6, 1)) == pytest.approx(
        1.009 * prix(2025, 2027), rel=1e-3)
