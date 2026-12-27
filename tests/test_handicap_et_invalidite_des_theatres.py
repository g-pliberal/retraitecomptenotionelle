"""L'agent handicapé ou invalide de l'Opéra et de la Comédie-Française.

* La décote ne l'atteint pas : « Le coefficient de minoration n'est pas applicable : a) Aux assurés
  handicapés dont l'incapacité permanente est au moins égale à 50 % […] ni aux assurés mis en
  inactivité suite à une invalidité » (décret n° 68-960, article 12, II ; décret n° 68-382,
  article 14, II) ; 80 % jusqu'au 31 décembre 2014.
* L'agent handicapé part avant l'âge, dès cinquante-cinq ans, s'il a validé, depuis son incapacité,
  la durée requise moins quarante trimestres, et cotisé cette durée moins soixante ; dix de moins
  par année d'âge, jusqu'à cinquante-neuf ans (articles 6 bis, I). Sa pension est majorée du tiers
  du rapport de ses services depuis l'incapacité à ceux qu'elle rémunère, « arrondi, le cas échéant,
  au centième le plus proche », sans dépasser celle du pourcentage maximum (articles 6 bis, II).
  Parti plus tard, il l'a aussi : elle va « aux assurés handicapés mentionnés au I », que leurs
  seules durées désignent.

Les taux et les durées sont posés à la main, au texte. Toutes les personnes naissent un 1er janvier.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

COMEDIE = ("personnel_comedie_francaise", "comedie_francaise")
OPERA = ("personnel_opera", "opera_de_paris")


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _resultat(simulateur, caisse, naissance, entree, depart, titre, *, sortie=None, salaire=1.0,
              **options):
    metiers = [Metier(caisse[0], entree, salaire)]
    if sortie is not None:
        metiers.append(Metier("salarie_prive_non_cadre", sortie, salaire))
    return simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, jour_naissance=1,
        metiers=metiers, age_liquidation=depart, macro=simulateur.macro,
        invalidite=titre or None, **options))


def _pension(resultat, caisse):
    return next(p for p in resultat.pensions_par_regime if p.regime == caisse[1])


def _taux(resultat, caisse) -> float:
    """Le taux de la pension, en pour cent, décote comprise."""
    return float(re.search(r"taux ([\d.]+)%", _pension(resultat, caisse).detail)[1])


# -- la décote -----------------------------------------------------------------------

@pytest.mark.parametrize("caisse, naissance, entree, depart, titre, taux", [
    # Né en 1962, le droit ouvert en janvier 2024 : au plus 168 - 150 trimestres, à 1,25 %.
    (COMEDIE, 1962, 27.0, 62.0, {}, 75 * (1 - 18 * 0.0125)),
    (COMEDIE, 1962, 27.0, 62.0, {"pension": 55.0}, 75),
    (COMEDIE, 1962, 27.0, 62.0, {"handicap": 60.0}, 75),
    # Le danseur parti à quarante ans, deux ans avant l'âge où sa décote s'annule.
    (OPERA, 1980, 20.0, 40.0, {}, 75 * (1 - 8 * 0.0125)),
    (OPERA, 1980, 20.0, 40.0, {"pension": 38.0}, 75),
    (OPERA, 1980, 20.0, 40.0, {"handicap": 35.0}, 75),
])
def test_ni_l_invalide_ni_le_handicape_n_ont_de_decote(
        simulateur, caisse, naissance, entree, depart, titre, taux):
    resultat = _resultat(simulateur, caisse, naissance, entree, depart, titre)
    assert _taux(resultat, caisse) == pytest.approx(taux, abs=1e-3)


@pytest.mark.parametrize("depart, titre, taux", [
    # Né en 1954, le droit ouvert à soixante ans, en janvier 2014 : quatre dixièmes de 1,25 % par
    # trimestre, et l'âge d'annulation à soixante-cinq ans moins onze trimestres, dans seize mois.
    (60 + 11 / 12, {"handicap": 30.0}, 75 * (1 - 6 * 0.005)),
    (60 + 11 / 12, {"pension": 55.0}, 75),
    (61.0, {"handicap": 30.0}, 75),
])
def test_l_incapacite_de_la_moitie_n_exempte_que_depuis_2015(simulateur, depart, titre, taux):
    resultat = _resultat(simulateur, COMEDIE, 1954, 30.0, depart, titre)
    assert _taux(resultat, COMEDIE) == pytest.approx(taux, abs=1e-3)


@pytest.mark.parametrize("sortie, exempte", [(50.0, False), (54 + 11 / 12, False), (55.0, True)])
def test_l_invalide_etait_au_theatre_quand_l_invalidite_l_a_arrete(simulateur, sortie, exempte):
    """« Aux assurés mis en inactivité suite à une invalidité » : le salarié du privé que le régime
    général a déclaré invalide à cinquante-cinq ans ne l'a pas été par le théâtre."""
    resultat = _resultat(simulateur, COMEDIE, 1962, 27.0, 62.0, {"pension": 55.0}, sortie=sortie)
    assert (_taux(resultat, COMEDIE) == pytest.approx(75, abs=1e-3)) == exempte


def test_l_invalide_revenu_au_theatre_y_etait(simulateur):
    metiers = [Metier(COMEDIE[0], 25.0), Metier("salarie_prive_non_cadre", 35.0),
               Metier(COMEDIE[0], 45.0)]
    resultat = simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H", mois_naissance=1, jour_naissance=1, metiers=metiers,
        age_liquidation=62.0, macro=simulateur.macro, invalidite={"pension": 55.0}))
    assert _taux(resultat, COMEDIE) == pytest.approx(75, abs=1e-3)


@pytest.mark.parametrize("sans_activite, exempte", [(None, True), (2016, False)])
def test_les_annees_d_invalidite_de_la_carriere_le_disent_aussi(simulateur, sans_activite, exempte):
    """Invalide de 2017 à son départ, en quittant le théâtre ou un an après."""
    annees = dict.fromkeys(range(2017, 2024), "invalidite")
    if sans_activite is not None:
        annees[sans_activite] = "sans_activite"
    resultat = _resultat(simulateur, COMEDIE, 1962, 27.0, 62.0, {}, interruptions=annees)
    assert (_taux(resultat, COMEDIE) == pytest.approx(75, abs=1e-3)) == exempte


def test_le_minimum_garanti_n_est_pas_du_au_handicape_parti_a_son_age(simulateur):
    """Depuis 2017 il faut la durée, l'âge où la décote s'annule, ou un départ « pour les motifs
    prévus aux articles 6 bis, 17 et 18 » : le handicap ou l'invalidité qui l'ouvre (article 14)."""
    def detail(titre):
        return _pension(_resultat(
            simulateur, COMEDIE, 1962, 42.0, 62.0, titre, salaire=0.4), COMEDIE).detail
    assert "minimum garanti" not in detail({})
    assert "minimum garanti" not in detail({"handicap": 58.0})
    assert "minimum garanti" in detail({"pension": 60.0})


@pytest.mark.parametrize("depart, part", [
    # Vingt-cinq ans de services à 59 ans, vingt-huit à 62 : 57,5 % à quinze ans, puis 2,5 points par an.
    (59.0, 57.5 + 2.5 * 10), (62.0, 57.5 + 2.5 * 13)])
def test_le_minimum_garanti_de_qui_remplit_l_article_6_bis(simulateur, depart, part):
    """Né en 1966, au théâtre dès 34 ans, handicapé à 36 : l'article 6 bis ouvre son droit à 59 ans, et
    « les motifs prévus aux articles 6 bis, 17 et 18 » ce minimum. L'invalide de vingt ans de services en
    a 70 %."""
    pension = _pension(_resultat(
        simulateur, COMEDIE, 1966, 34.0, depart, {"handicap": 36.0}, salaire=0.4), COMEDIE)
    invalide = _pension(_resultat(
        simulateur, COMEDIE, 1966, depart - 20, depart, {"pension": depart - 2}, salaire=0.4), COMEDIE)
    assert pension.montant / invalide.montant == pytest.approx(part / 70, abs=1e-5)


def test_le_minimum_garanti_de_l_invalide_sous_quinze_ans_de_services(simulateur):
    """L'article 14 renvoie au c de L. 17 : « lorsque la pension liquidée au motif d'invalidité
    rémunère moins de quinze années de services effectifs », un quinzième, par année, des 57,5 % de
    la quinzième. Dix ans en donnent les deux tiers, quand vingt ans donnent 70 %."""
    dix, vingt = (_pension(_resultat(
        simulateur, COMEDIE, 1962, entree, 62.0, {"pension": 60.0}, salaire=0.4), COMEDIE).montant
        for entree in (52.0, 42.0))
    assert dix / vingt == pytest.approx(57.5 * 10 / 15 / 70, abs=1e-5)


# -- le départ anticipé de l'agent handicapé -----------------------------------------------

def test_l_agent_handicape_part_a_cinquante_cinq_ans(simulateur):
    """Né en 1970, au théâtre de 22 à 55 ans : 132 trimestres. En 2025, on lui oppose la durée de
    qui a soixante ans cette année-là (article 12, VI), 169 trimestres : il en faut 129 validés et
    109 cotisés. Le tiers de 132/132, 0,33, porterait la pension au-dessus de 75 %."""
    resultat = _resultat(simulateur, COMEDIE, 1970, 22.0, 55.0, {"handicap": 20.0})
    assert resultat.liquidation_ouverte and resultat.motif_ouverture == "handicap"
    assert resultat.age_ouverture_opposable == 55.0
    pension = _pension(resultat, COMEDIE)
    assert ("taux 75.000% × 132/169, majoration des assurés handicapés 0.33 écrêtée à la "
            "pension entière") in pension.detail
    assert not _resultat(simulateur, COMEDIE, 1970, 22.0, 55.0, {}).liquidation_ouverte


def test_la_majoration_suit_les_services_accomplis_depuis_l_incapacite(simulateur):
    """Né en 1966, au théâtre de 34 à 59 ans, handicapé depuis ses 36 ans : 92 des 89 trimestres
    qu'il faut, et le tiers de 92/100, 0,31."""
    resultat = _resultat(simulateur, COMEDIE, 1966, 34.0, 59.0, {"handicap": 36.0})
    assert resultat.liquidation_ouverte and resultat.age_ouverture_opposable == 59.0
    pension = _pension(resultat, COMEDIE)
    assert "taux 75.000% × 100/169, majoration des assurés handicapés 0.31" in pension.detail
    salaire = float(re.search(r"SR ([\d,.]+) €", pension.detail)[1].replace(",", ""))
    assert pension.montant == pytest.approx(
        salaire * 0.75 * 100 / 169 * 1.31, abs=0.02)


def test_la_majoration_ne_demande_pas_de_partir_avant_les_autres(simulateur):
    """Le même, parti à 62 ans, l'âge de tous : 104 des 89 trimestres validés qu'il faut à 59 ans, et le
    tiers de 104/112, 0,31. Handicapé à 45 ans, il n'en a que 68, et sa seule dispense de décote."""
    resultat = _resultat(simulateur, COMEDIE, 1966, 34.0, 62.0, {"handicap": 36.0})
    pension = _pension(resultat, COMEDIE)
    assert "taux 75.000% × 112/169, majoration des assurés handicapés 0.31" in pension.detail
    plus_tard = _pension(
        _resultat(simulateur, COMEDIE, 1966, 34.0, 62.0, {"handicap": 45.0}), COMEDIE)
    assert "taux 75.000% × 112/169" in plus_tard.detail and "majoration" not in plus_tard.detail
    assert pension.montant / plus_tard.montant == pytest.approx(1.31, abs=1e-5)


def test_le_danseur_handicape_a_la_majoration_des_cinquante_cinq_ans(simulateur):
    """Son droit s'ouvre à quarante ans, sans l'article 6 bis, en 2020 : 167 trimestres, la durée de qui a
    soixante ans cette année-là. Né en 1980, à l'Opéra dès vingt ans, handicapé à 21 : 136 des 127 validés
    qu'il faut à 55 ans, et le tiers de 136/140, 0,32, que borne la pension de 75 % ; à 54 ans, rien."""
    a_cinquante_cinq, un_an_plus_tot = (_pension(_resultat(
        simulateur, OPERA, 1980, 20.0, depart, {"handicap": 21.0}), OPERA).detail
        for depart in (55.0, 54.0))
    assert "majoration des assurés handicapés 0.32 écrêtée à la pension entière" in a_cinquante_cinq
    assert "majoration" not in un_an_plus_tot


def test_le_theatre_compte_aussi_la_duree_validee(simulateur):
    """Né en 1970, handicapé et au travail depuis ses 25 ans : à 55 ans, 120 trimestres, assez pour
    la durée cotisée (109), la seule que le régime général demande depuis septembre 2023
    (D. 351-1-5), mais non pour la durée validée du théâtre (129) ; à 56, 124 pour 119."""
    prive = ("salarie_prive_non_cadre", "regime_general")
    ouvert = {(caisse[1], depart): _resultat(
        simulateur, caisse, 1970, 25.0, depart, {"handicap": 25.0}).liquidation_ouverte
        for caisse in (COMEDIE, prive) for depart in (55.0, 56.0)}
    assert ouvert == {("comedie_francaise", 55.0): False, ("comedie_francaise", 56.0): True,
                      ("regime_general", 55.0): True, ("regime_general", 56.0): True}


@pytest.mark.parametrize("premier, second, change, depart, regime, effet", [
    # Au théâtre jusqu'à 45 ans, puis dans le privé jusqu'à 55 : 120 trimestres depuis l'incapacité.
    # Le théâtre en veut 129 validés à 55 ans, 119 à 56 ; le régime général s'ouvre dès 55 ans.
    (COMEDIE[0], "salarie_prive_non_cadre", 45.0, 55.0, "comedie_francaise", "2026-01-01"),
    # Le conducteur de la SNCF parti à 54 ans : le régime général, à 55, pour 111 cotisés.
    ("salarie_prive_non_cadre", "agent_sncf_conduite", 38.0, 54.0, "regime_general", "2025-01-01"),
])
def test_la_pension_attend_l_age_que_le_handicap_lui_ouvre(
        simulateur, premier, second, change, depart, regime, effet):
    """Né en 1970, handicapé et au travail depuis ses 25 ans : le régime que le handicap n'ouvre pas
    encore au départ de l'autre sert sa pension le mois où il l'ouvre."""
    resultat = simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=1970, sexe="H", mois_naissance=1, jour_naissance=1,
        metiers=[Metier(premier, 25.0), Metier(second, change)], age_liquidation=depart,
        macro=simulateur.macro, invalidite={"handicap": 25.0}))
    assert _pension(resultat, (None, regime)).date_effet == effet


@pytest.mark.parametrize("premier, change, regime", [
    (COMEDIE[0], 45.0, "comedie_francaise"),
    ("salarie_prive_non_cadre", 30.0, "regime_general"),
])
def test_l_age_se_lit_dans_les_regles_de_son_mois(simulateur, premier, change, regime):
    """Né en 1960, handicapé et au travail depuis ses vingt ans, conducteur parti en décembre 2014 : le
    mois suivant, il a cinquante-cinq ans, et l'incapacité exigée passe de 80 à 50 %."""
    resultat = simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=1960, sexe="H", mois_naissance=1, jour_naissance=1,
        metiers=[Metier(premier, 20.0), Metier("agent_sncf_conduite", change)],
        age_liquidation=54 + 11 / 12, macro=simulateur.macro, invalidite={"handicap": 20.0}))
    pension = _pension(resultat, (None, regime))
    assert pension.date_effet == "2015-01-01"
    assert "majoration des assurés handicapés 0.33" in pension.detail
