"""Les services se comptent au mois, l'année d'un changement de métier comprise.

Chaque métier y garde les siens (``AnneeCarriere.mois_des_statuts``) : le code
des pensions oppose des durées de services : dix-sept ans pour l'âge anticipé et pour la pension du
militaire non officier (L. 24, I, 1°, et II, 2°), quinze pour le droit à pension
de qui s'est engagé avant 2014 (L. 6). Une année donnée tout entière à l'un ou à
l'autre les faisait manquer, ou franchir.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee, Metier

import facade
from facade import Carriere, Simulateur

PRIVE = "salarie_prive_non_cadre"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, metiers: list[tuple[str, int, int]],
              naissance: int = 1980, liquidation: float = 64.0, **options) -> Carriere:
    """La carrière d'un assuré né le 15 janvier, parti à ``liquidation`` ;
    chaque métier dit son statut, et l'année et le mois où il commence."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier(statut, annee - naissance + (mois - 1) / 12)
                 for statut, annee, mois in metiers],
        age_liquidation=liquidation, macro=simulateur.macro, **options)


def _pensions(simulateur: Simulateur, carriere: Carriere) -> dict:
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {pension.regime: pension for pension in resultat.pensions_par_regime}


@pytest.mark.parametrize("avant", [[], [(PRIVE, 1998, 6)]], ids=["d_emblee", "apres_le_prive"])
def test_dix_sept_ans_justes_ouvrent_la_pension_militaire(simulateur, avant):
    """De juin 2000 à mai 2017, « dix-sept ans de services effectifs » : la
    pension du militaire non officier se liquide à sa radiation, le 1er juin
    2017 (L. 24, II, 2°)."""
    carriere = _carriere(simulateur, [*avant, ("militaire", 2000, 6), (PRIVE, 2017, 6)])
    assert facade.duree_de_service(carriere, ["militaire"]) == pytest.approx(17.0)
    assert facade.date_de_service(carriere, ["militaire"], 17.0) == DateMois(2017, 5)
    assert _pensions(simulateur, carriere)["fonction_publique_etat"].date_effet == "2017-06-01"


def test_la_pension_militaire_part_du_mois_ou_l_assure_quitte_l_armee(simulateur):
    """Engagé en juin 2000, le militaire a ses dix-sept ans depuis 2017 quand il
    quitte l'armée, à la fin de mai 2020 : sa pension « est due à compter du
    premier jour du mois suivant la cessation de l'activité » (L. 90)."""
    carriere = _carriere(simulateur, [("militaire", 2000, 6), (PRIVE, 2020, 6)])
    assert _pensions(simulateur, carriere)["fonction_publique_etat"].date_effet == "2020-06-01"


def test_seize_ans_et_sept_mois_n_en_font_pas_dix_sept(simulateur):
    """De mars 2000 à septembre 2016 : sans ses dix-sept ans, le militaire attend
    l'âge de L. 25, cinquante-quatre ans pour qui est né en 1980."""
    carriere = _carriere(simulateur, [
        (PRIVE, 1998, 6), ("militaire", 2000, 3), (PRIVE, 2016, 10)])
    assert facade.duree_de_service(carriere, ["militaire"]) == pytest.approx(16 + 7 / 12)
    assert _pensions(simulateur, carriere)["fonction_publique_etat"].date_effet == "2034-02-01"


def test_les_services_d_un_retour_a_l_armee_s_ajoutent_au_mois(simulateur):
    """Cinq ans depuis juin 2000, puis douze depuis juin 2012 : dix-sept."""
    carriere = _carriere(simulateur, [
        ("militaire", 2000, 6), (PRIVE, 2005, 6), ("militaire", 2012, 6), (PRIVE, 2024, 6)])
    assert facade.duree_de_service(carriere, ["militaire"]) == pytest.approx(17.0)
    assert _pensions(simulateur, carriere)["fonction_publique_etat"].date_effet == "2024-06-01"


def test_quelques_mois_d_armee_ne_font_pas_une_pension_militaire(simulateur):
    """Quatre mois d'armée, puis l'État jusqu'à soixante-quatre ans : quatre mois
    n'ouvrent aucun droit, et la pension est celle du fonctionnaire (L. 77)."""
    carriere = _carriere(simulateur, [("militaire", 2000, 1), ("fonctionnaire_etat", 2000, 5)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.liquidation_ouverte
    assert resultat.age_ouverture_opposable == 64.0


@pytest.mark.parametrize("avant", [[], [("fonctionnaire_etat", 2010, 1), (PRIVE, 2010, 5)]],
                         ids=["seule", "apres_quatre_mois_civils"])
def test_le_premier_engagement_date_la_duree_exigee_du_militaire(simulateur, avant):
    """Engagé en janvier 2016, le militaire a huit ans de services : la durée de
    deux ans vaut pour ceux « dont le premier engagement a été conclu à compter du
    1er janvier 2014 » (loi n° 2014-40, article 42, II). Quatre mois de
    fonctionnaire en 2010 ne sont pas un engagement : ils n'en font pas exiger
    quinze."""
    carriere = _carriere(simulateur, [
        *avant, ("militaire", 2016, 1), (PRIVE, 2024, 1)], naissance=1990)
    assert "fonction_publique_etat" in _pensions(simulateur, carriere)


@pytest.mark.parametrize("statut", ["fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"])
def test_trois_mois_d_emploi_civil_laissent_la_pension_militaire(simulateur, statut):
    """Vingt ans d'armée, puis trois mois d'un emploi civil : à qui n'y renonce
    pas, L. 77 laisse la pension militaire, due depuis la sortie de l'armée
    (L. 24, II, et L. 90). Elle garde sa « bonification du cinquième du temps de
    service accompli » (L. 12, i) : quatre-vingts trimestres, et seize."""
    carriere = _carriere(simulateur, [
        ("militaire", 2002, 1), (statut, 2022, 1), (PRIVE, 2022, 4)], naissance=1982)
    pension = _pensions(simulateur, carriere)["fonction_publique_etat"]
    assert pension.date_effet == "2022-01-01"
    assert "× 96/" in pension.detail


@pytest.mark.parametrize("statut, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl")])
def test_neuf_mois_d_emploi_civil_ouvrent_la_pension_du_militaire_qui_n_en_a_pas(
        simulateur, statut, regime):
    """Sept ans d'armée depuis 2005, puis neuf mois d'un emploi civil en 2012 : sept ans n'ouvrent
    pas de pension militaire à qui s'est engagé avant 2014 (L. 6, 1° : quinze ans), mais le
    fonctionnaire radié depuis 2011 y a droit après « deux années de services civils et militaires
    effectifs » (R. 4-1). Sept ans et neuf mois font 31 trimestres."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 2005, 1), (statut, 2012, 1), (PRIVE, 2012, 10)], naissance=1980))
    assert "× 31/" in pensions[regime].detail
    assert "ircantec" not in pensions


def test_ces_mois_civils_ne_font_pas_les_quinze_ans_de_l_armee(simulateur):
    """Quatorze ans et demi d'armée depuis janvier 1997, puis huit mois à l'État : à sa sortie, le
    militaire n'a pas les quinze ans de L. 6, 1°, et le fonctionnaire radié en 2012 a plus que ses
    deux ans (R. 4-1). Quinze ans et deux mois font 61 trimestres (R. 26), dans une pension
    civile ; le modèle en servait une militaire de 58, et rétablissait les huit mois."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 1997, 1), ("fonctionnaire_etat", 2011, 7), (PRIVE, 2012, 3)],
        naissance=1970))
    assert "× 61/" in pensions["fonction_publique_etat"].detail
    assert "ircantec" not in pensions


def test_qui_revient_a_l_armee_a_une_pension_unique(simulateur):
    """Huit ans d'armée, dix dans une commune, puis trois d'armée jusqu'en 2005 : onze ans n'ouvrent
    pas de pension à l'armée seule, mais L. 6, 1°, la donne à « quinze ans de services civils et
    militaires effectifs », et L. 11, 2°, y compte « les services énumérés aux articles L. 5 et
    L. 8 ». Vingt et un ans font 84 trimestres. Le modèle les rétablissait au régime général."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 1985, 1), ("fonctionnaire_territorial_hospitalier", 1993, 1),
        ("militaire", 2003, 1), (PRIVE, 2006, 1)], naissance=1962))
    assert "× 84/" in pensions["fonction_publique_etat"].detail
    assert not {"cnracl", "ircantec"} & set(pensions)


@pytest.mark.parametrize("engagement, pension", [(2010, False), (2014, True)])
@pytest.mark.parametrize("civil", ["fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"])
def test_qui_finit_a_l_armee_a_la_duree_du_militaire(simulateur, civil, engagement, pension):
    """Cinq ans d'un emploi civil, puis cinq d'armée : deux ans de services n'ouvrent une pension
    qu'au militaire « dont le premier engagement a été conclu à compter du 1er janvier 2014 » (loi
    n° 2014-40, article 42, II) ; l'autre en doit quinze, et les dix sont rétablis."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        (civil, engagement - 5, 1), ("militaire", engagement, 1), (PRIVE, engagement + 5, 1)]))
    assert ("fonction_publique_etat" in pensions) is pension
    assert ("ircantec" in pensions) is not pension


def test_la_pension_unique_de_qui_finit_a_l_armee_est_militaire(simulateur):
    """Cinq ans dans une commune, onze sous l'uniforme, puis le privé jusqu'à soixante-quatre ans :
    seize ans de « services effectifs » font la pension différée du militaire (L. 25), sans la
    surcote, que L. 14, III, réserve au « fonctionnaire civil »."""
    pension = _pensions(simulateur, _carriere(simulateur, [
        ("fonctionnaire_territorial_hospitalier", 1982, 1), ("militaire", 1987, 1),
        (PRIVE, 1998, 1)], naissance=1962))["fonction_publique_etat"]
    assert "taux 75.000% × 64/" in pension.detail


def test_la_pension_unique_du_militaire_s_ouvre_au_plus_tot_sous_l_uniforme(simulateur):
    """Vingt-cinq ans à l'État, puis sous l'uniforme en janvier 2005 : il a déjà les « dix-sept ans
    de services effectifs » de L. 24, II, 2°, mais n'est militaire que ce mois-là. Sa pension
    s'ouvre en février 2005, à quarante-cinq ans."""
    carriere = _carriere(simulateur, [
        ("fonctionnaire_etat", 1980, 1), ("militaire", 2005, 1)], naissance=1960, liquidation=55.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == pytest.approx(45.0, abs=0.09)


def test_six_mois_civils_l_annee_de_la_sortie_font_une_pension_civile(simulateur):
    """Quatorze ans et demi d'armée jusqu'en juin 2011, puis six mois à l'État la même année : le
    dernier emploi est civil, et la pension a la surcote du « fonctionnaire civil » (L. 14, III)."""
    pension = _pensions(simulateur, _carriere(simulateur, [
        (PRIVE, 1980, 1), ("militaire", 1997, 1), ("fonctionnaire_etat", 2011, 7),
        (PRIVE, 2012, 1)], naissance=1960, liquidation=65.0))["fonction_publique_etat"]
    taux = float(pension.detail.split("taux ")[1].split("%")[0])
    assert taux > 75.0, pension.detail


def test_l_ancien_militaire_ouvrier_de_l_etat_part_a_l_age_du_civil(simulateur):
    """Salarié, quatre mois militaire, puis ouvrier de l'État : sa pension unique est celle d'un
    civil, due à soixante-quatre ans, quand il part à soixante."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        (PRIVE, 2001, 1), ("militaire", 2003, 11), ("ouvrier_etat", 2004, 3)], liquidation=60.0))
    assert pensions["fspoeie"].date_effet == "2044-02-01"


@pytest.mark.parametrize("avant, regime", [
    pytest.param([("fonctionnaire_territorial_hospitalier", 2000, 1)], "cnracl", id="commune"),
    pytest.param([("militaire", 2000, 1), ("fonctionnaire_territorial_hospitalier", 2003, 1)],
                 "cnracl", id="armee_puis_commune"),
    pytest.param([("fonctionnaire_etat", 2000, 1)], "fonction_publique_etat", id="etat"),
])
def test_deux_mois_d_armee_ne_retirent_pas_la_pension_civile_acquise(simulateur, avant, regime):
    """Treize ans de services jusqu'en décembre 2012, le dernier emploi civil : radié depuis 2011,
    le fonctionnaire a sa pension au bout de deux ans (décret n° 2003-1306, article 7 ; R. 4-1).
    Deux mois d'armée ensuite n'en ouvrent pas d'autre à qui s'engage avant 2014 : rétablis seuls
    (L. 65, dernier alinéa ; article 64, I), ils laissent la première, sur 52 trimestres."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        *avant, ("militaire", 2013, 1), (PRIVE, 2013, 3)]))
    assert "× 52/" in pensions[regime].detail
    assert "ircantec" in pensions


def test_la_pension_gardee_de_l_emploi_civil_reste_celle_d_un_civil(simulateur):
    """Sept ans à l'État, puis six sous l'uniforme jusqu'à la limite d'âge de cinquante-huit ans :
    treize ans ne font pas la pension du militaire (L. 6), et celle du fonctionnaire s'ouvre à son
    âge (L. 24, I), non à la limite d'âge du grade. La même carrière dans une commune donne la
    même durée et le même taux."""
    def civile(statut, regime):
        pension = _pensions(simulateur, _carriere(simulateur, [
            (PRIVE, 1980, 1), (statut, 2005, 1), ("militaire", 2012, 1)], naissance=1960))[regime]
        return pension.detail.split("taux ")[1].split(",")[0], pension.date_effet

    assert civile("fonctionnaire_etat", "fonction_publique_etat") == civile(
        "fonctionnaire_territorial_hospitalier", "cnracl")


def test_le_civil_devenu_militaire_puis_radie_pour_invalidite_a_sa_pension(simulateur):
    """Cinq ans à l'État, cinq sous l'uniforme, puis la radiation pour invalidité à trente-cinq
    ans : la pension est acquise « sans condition de durée de service » (L. 6, 2°) et servie dès
    la radiation (L. 24, II, 2°), sur les dix ans, qu'il ait commencé à l'État ou à la commune."""
    for statut in ("fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"):
        pension = _pensions(simulateur, _carriere(simulateur, [
            (statut, 2000, 1), ("militaire", 2005, 1), (PRIVE, 2010, 1)], naissance=1975,
            invalidite={"radiation": {"age": 35.0, "imputable": False, "taux": 70}}),
            )["fonction_publique_etat"]
        assert "× 40/" in pension.detail
        assert pension.date_effet == "2010-01-01"


def test_la_decote_du_militaire_ne_lit_que_ses_services_militaires(simulateur):
    """Dix ans à l'État, puis dix sous l'uniforme et le départ à quarante-deux ans : vingt ans de
    « services effectifs » ouvrent la pension (L. 24, II, 2°), mais « la durée de services
    militaires effectifs », quarante trimestres sur soixante-dix-huit, porte la décote à ses dix
    trimestres (L. 14, II) : 75 % moins 12,5 %, sur 80 trimestres."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("fonctionnaire_etat", 2002, 1), ("militaire", 2012, 1)], liquidation=42.0))
    assert "taux 65.625% × 80/" in pensions["fonction_publique_etat"].detail


def test_l_annee_ou_le_militaire_reunit_ses_conditions_est_sous_l_uniforme(simulateur):
    """Seize ans d'armée de 1982 à 1997, neuf dans la police, puis l'armée : il a réuni en 1996,
    sous l'uniforme, les quinze ans de L. 24, II, et sa durée requise est celle de cette année-là,
    150 trimestres (loi n° 2003-775, article 66, II), non celle de son retour en 2007."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 1982, 1), ("policier", 1998, 1), ("militaire", 2007, 1), (PRIVE, 2010, 1)],
        naissance=1962))
    assert "/150" in pensions["fonction_publique_etat"].detail


@pytest.mark.parametrize("emploi", ["policier", "icna"])
def test_ces_mois_civils_n_ajoutent_rien_a_la_pension_militaire(simulateur, emploi):
    """Militaire de décembre 1983 à avril 2002, puis onze mois policier ou contrôleur aérien : la
    pension militaire, liquidée à part (L. 77), n'a ni la prime de sujétions des « personnels des
    services actifs de police » (loi n° 57-444, article 6 bis), ni le cinquième de ces onze mois.
    Elle est celle du militaire qui les a passés sous contrat."""
    def pension(statut) -> float:
        return _pensions(simulateur, _carriere(simulateur, [
            ("militaire", 1983, 12), (statut, 2002, 5), ("artisan", 2003, 4)],
            naissance=1960, liquidation=66.0))["fonction_publique_etat"].montant

    assert pension(emploi) == pytest.approx(pension("contractuel_public"))


def test_ces_mois_civils_comptent_au_regime_public_qui_les_suit(simulateur):
    """Quinze ans et huit mois d'armée, neuf mois à l'État, puis une commune de juin 2001 à
    janvier 2026 : les droits « à pension civile au titre de leur nouvel emploi » que L. 77 donne
    au militaire retraité comptent les services de l'État (L. 5, 1° ; décret n° 2003-1306,
    article 8). Depuis septembre 2000, 101 trimestres et soixante jours, comptés pour 102
    (R. 26)."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 1985, 1), ("fonctionnaire_etat", 2000, 9),
        ("fonctionnaire_territorial_hospitalier", 2001, 6)], naissance=1962))
    assert "× 102/" in pensions["cnracl"].detail
    assert pensions["fonction_publique_etat"].date_effet == "2000-09-01"


@pytest.mark.parametrize("etat, depart", [
    ("fonctionnaire_etat", "2023-02-01"), ("fonctionnaire_etat_actif", "2018-03-01")])
def test_ces_mois_civils_gardent_leur_classement(simulateur, etat, depart):
    """Neuf mois à l'État, puis dans une commune un emploi de la catégorie active de juin 2001 à
    février 2018, seize ans et neuf mois : il faut « dix-sept ans de services » dans des emplois
    ainsi classés pour liquider à cinquante-sept ans (L. 24, I, 1°). Les neuf mois en sont à qui
    les a faits dans un tel emploi ; sinon la pension attend soixante-deux ans."""
    pension = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 1985, 1), (etat, 2000, 9),
        ("fonctionnaire_territorial_hospitalier_actif", 2001, 6)],
        naissance=1961, liquidation=57 + 1 / 12))["cnracl"]
    assert pension.date_effet == depart


@pytest.mark.parametrize("emplois, trimestres", [
    pytest.param([("fonctionnaire_etat", 2000, 9),
                  ("fonctionnaire_territorial_hospitalier", 2001, 6)], 37, id="etat_puis_commune"),
    pytest.param([("fonctionnaire_territorial_hospitalier", 2000, 9)], 37, id="commune"),
    pytest.param([(PRIVE, 2000, 9), ("fonctionnaire_territorial_hospitalier", 2009, 2)], 4,
                 id="onze_mois"),
])
def test_les_services_militaires_pensionnes_ouvrent_la_pension_civile(
        simulateur, emplois, trimestres):
    """Le même, qui quitte la commune en décembre 2009. « Le droit à pension est acquis [...] après
    quinze années accomplies de services civils et militaires effectifs » (décret n° 2003-1306,
    article 7), et ses quinze ans et huit mois d'armée en sont (article 8 ; L. 5, 2°) ; la
    liquidation seule excepte ceux que rémunère déjà une pension (article 13 ; L. 11, 1°). Neuf ans
    et quatre mois civils font 37 trimestres, onze mois en font quatre (R. 26). Le modèle les
    rétablissait au régime général."""
    pensions = _pensions(simulateur, _carriere(simulateur, [
        ("militaire", 1985, 1), *emplois, (PRIVE, 2010, 1)], naissance=1962))
    assert f"× {trimestres}/" in pensions["cnracl"].detail
    assert pensions["fonction_publique_etat"].date_effet == "2000-09-01"
    assert "ircantec" not in pensions


def test_ces_mois_civils_a_l_etat_seul_vont_au_regime_general(simulateur):
    """Vingt ans et un mois d'armée, onze mois à l'État, puis le privé dès janvier 2006. L'État
    devrait à ces onze mois une pension civile, à côté de la militaire (L. 5, 2° ; L. 11, 1°) ;
    le modèle, qui ne scinde pas la sienne, les range au régime général et à l'Ircantec, comme
    ceux de qui n'a pas de pension (L. 65) : trois trimestres de plus, la période y entrant en
    compte « quel qu'ait été le montant de sa rémunération » (code de la sécurité sociale,
    D. 173-16)."""
    def trimestres(*civil) -> int:
        pensions = _pensions(simulateur, _carriere(simulateur, [
            ("militaire", 1985, 1), *civil, (PRIVE, 2006, 1)], naissance=1962))
        assert ("ircantec" in pensions) == bool(civil)
        return int(pensions["regime_general"].detail.split("/")[0].split("× ")[-1])

    assert trimestres(("fonctionnaire_etat", 2005, 2)) == trimestres() + 3


def test_un_retour_la_meme_annee_date_la_fin_des_services_de_la_derniere_tranche(simulateur):
    """Le militaire engagé en septembre 2001 passe mars et avril 2018 dans le
    privé, revient en mai et part à la fin de l'année, après dix-sept ans et deux
    mois de services : sa pension est due du 1er janvier 2019, « premier jour du
    mois suivant la cessation de l'activité » (L. 90)."""
    carriere = _carriere(simulateur, [
        ("militaire", 2001, 9), (PRIVE, 2018, 3), ("militaire", 2018, 5), (PRIVE, 2019, 1)],
        naissance=1982)
    assert facade.duree_de_service(carriere, ["militaire"]) == pytest.approx(17 + 2 / 12)
    assert _pensions(simulateur, carriere)["fonction_publique_etat"].date_effet == "2019-01-01"


@pytest.mark.parametrize("reprise", [(2033, 1), (2033, 4)], ids=["janvier", "avril"])
def test_les_mois_servis_apres_la_limite_d_age_ne_comptent_pas(simulateur, reprise):
    """Engagé en avril 2014, le militaire né en janvier 1972 atteint sa limite de
    cinquante-huit ans en janvier 2030 : radié là, sans dix-sept ans de services,
    il a sa pension du mois qui suit (L. 24, II, et L. 90), que sa carrière saisie
    le montre à l'armée jusqu'en janvier ou en avril 2033."""
    carriere = _carriere(simulateur, [
        (PRIVE, 1995, 1), ("militaire", 2014, 4), (PRIVE, *reprise)], naissance=1972)
    pension = _pensions(simulateur, carriere)["fonction_publique_etat"]
    assert pension.date_effet == "2030-02-01"
    assert "taux 75.000%" in pension.detail


def test_sans_droit_a_la_limite_d_age_les_services_vont_au_regime_general(simulateur):
    """Engagé en avril 2013, avant le 1er janvier 2014, le militaire né en
    janvier 1969 est radié à cinquante-huit ans avec treize ans et neuf mois de
    services : sans les quinze ans de L. 6, il est rétabli au régime général et à
    l'Ircantec (L. 65), que l'emploi privé d'après commence en janvier ou en
    avril 2030."""
    def regimes(mois: int) -> dict[str, float]:
        carriere = _carriere(simulateur, [
            (PRIVE, 1995, 1), ("militaire", 2013, 4), (PRIVE, 2030, mois)], naissance=1969)
        return _pensions(simulateur, carriere)

    for mois in (1, 4):
        assert "fonction_publique_etat" not in regimes(mois)
        assert regimes(mois)["ircantec"].montant > 0


def test_la_radiation_d_avant_2011_se_date_au_mois(simulateur):
    """Les fonctionnaires radiés à compter du 1er janvier 2011 ont une pension dès
    deux ans de services (loi n° 2010-1330, article 53) ; il en fallait quinze.
    Celui qui prend un emploi privé en novembre 2010, après neuf ans et dix mois,
    n'en a pas ; en janvier 2011, il en a une."""
    def etat(annee: int, mois: int) -> bool:
        carriere = _carriere(simulateur, [
            ("fonctionnaire_etat", 2001, 1), (PRIVE, annee, mois)], naissance=1975)
        return "fonction_publique_etat" in _pensions(simulateur, carriere)

    assert not etat(2010, 11)
    assert etat(2011, 1)


def test_le_mois_d_entree_que_le_releve_dit_borne_les_services(simulateur):
    """Un relevé ne dit que des années, et l'assuré peut dire le mois de son
    entrée : militaire de septembre 2000 à la fin de 2016, seize ans et quatre
    mois, il n'a pas ses dix-sept ans, et attend l'âge de L. 25."""
    def pension(entrees: dict | None):
        carriere = Carriere.depuis_releve(
            annee_naissance=1980, sexe="H", mois_naissance=1, jour_naissance=15,
            age_liquidation=64.0, macro=simulateur.macro, entrees=entrees,
            releve=[LigneRelevee(annee=annee, affiliation=statut, revenu=30000.0, trimestres=4)
                    for statut, annees in (("militaire", range(2000, 2017)),
                                           (PRIVE, range(2017, 2044))) for annee in annees])
        return _pensions(simulateur, carriere)["fonction_publique_etat"]

    assert pension(None).date_effet == "2017-01-01"
    assert pension({"militaire": "2000-09"}).date_effet == "2034-02-01"


def test_la_carriere_prolongee_garde_les_mois_de_chaque_metier(simulateur):
    """Le départ d'octobre 2017 reporté en décembre : les deux mois de plus vont au
    dernier métier, pris en juin, et le militaire garde ses dix-sept ans."""
    carriere = _carriere(simulateur, [("militaire", 2000, 6), (PRIVE, 2017, 6)],
                         liquidation=37 + 8 / 12)
    prolongee = facade.prolongee(carriere, 37 + 10 / 12, simulateur.macro)
    assert facade.duree_de_service(prolongee, ["militaire"]) == pytest.approx(17.0)
    assert facade.duree_de_service(carriere, [PRIVE]) == pytest.approx(4 / 12)
    assert facade.duree_de_service(prolongee, [PRIVE]) == pytest.approx(6 / 12)


def test_deux_statuts_actifs_de_la_meme_annee_comptent_ensemble(simulateur):
    """Aide-soignant depuis janvier 2000, agent hospitalier actif depuis juin,
    parti au privé en janvier 2017 : dix-sept ans de services actifs « accomplis
    indifféremment dans de tels emplois » (L. 24, I, 1°)."""
    carriere = _carriere(simulateur, [
        ("aide_soignant", 2000, 1), ("fonctionnaire_hospitalier_actif", 2000, 6),
        (PRIVE, 2017, 1)])
    assert facade.duree_de_service(
        carriere, ["aide_soignant", "fonctionnaire_hospitalier_actif"]) == pytest.approx(17.0)


def test_dix_sept_ans_justes_de_services_actifs_ouvrent_l_age_anticipe(simulateur):
    """De juin 1998 à mai 2015, l'agent né en janvier 1972 a ses dix-sept ans :
    sa pension s'ouvre à cinquante-huit ans et demi (loi n° 2023-270, article 10,
    XXIV, F, 1°, g), et non à l'âge légal."""
    resultat = simulateur.scenario_actuel.calculer(_carriere(
        simulateur, [("aide_soignant", 1998, 6), (PRIVE, 2015, 6)], 1972, 58.5))
    assert resultat.liquidation_ouverte
    assert resultat.age_ouverture_opposable == 58.5


def test_quatorze_ans_et_onze_mois_ne_donnent_pas_de_pension(simulateur):
    """Engagé avant 2014, le militaire n'acquiert de droit qu'« après quinze ans
    accomplis de services » (L. 6) : de février 2000 à décembre 2014, il ne les a
    pas, et ses années passent au régime général (L. 65)."""
    carriere = _carriere(simulateur, [
        (PRIVE, 1998, 6), ("militaire", 2000, 2), (PRIVE, 2015, 1)])
    assert facade.duree_de_service(carriere, ["militaire"]) == pytest.approx(14 + 11 / 12)
    assert "fonction_publique_etat" not in _pensions(simulateur, carriere)


def test_quinze_ans_justes_donnent_une_pension_militaire_differee(simulateur):
    """De juin 2000 à mai 2015 : le droit est acquis (L. 6), et la pension
    attend l'âge de L. 25."""
    carriere = _carriere(simulateur, [
        (PRIVE, 1998, 6), ("militaire", 2000, 6), (PRIVE, 2015, 6)])
    assert _pensions(simulateur, carriere)["fonction_publique_etat"].date_effet == "2034-02-01"
