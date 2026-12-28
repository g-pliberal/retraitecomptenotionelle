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
              naissance: int = 1980, liquidation: float = 64.0) -> Carriere:
    """La carrière d'un assuré né le 15 janvier, parti à ``liquidation`` ;
    chaque métier dit son statut, et l'année et le mois où il commence."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier(statut, annee - naissance + (mois - 1) / 12)
                 for statut, annee, mois in metiers],
        age_liquidation=liquidation, macro=simulateur.macro)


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
    (L. 24, II, et L. 90), et trois mois n'ouvrent aucun droit à une autre. Elle
    garde sa « bonification du cinquième du temps de service accompli »
    (L. 12, i) : quatre-vingts trimestres, et seize."""
    carriere = _carriere(simulateur, [
        ("militaire", 2002, 1), (statut, 2022, 1), (PRIVE, 2022, 4)], naissance=1982)
    pension = _pensions(simulateur, carriere)["fonction_publique_etat"]
    assert pension.date_effet == "2022-01-01"
    assert "× 96/" in pension.detail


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


def test_ces_mois_civils_et_ceux_qui_les_suivent_font_les_trimestres_de_l_annee(simulateur):
    """Le même, qui quitte la commune en décembre 2009, sans les quinze ans d'une pension civile :
    cinq mois de 2001 à l'État et sept à la commune font une année, quatre trimestres rétablis au
    régime général, et non un et deux. Il en a autant que s'il avait servi la commune dès
    septembre 2000."""
    def trimestres(*emplois) -> int:
        pensions = _pensions(simulateur, _carriere(simulateur, [
            ("militaire", 1985, 1), *emplois, (PRIVE, 2010, 1)], naissance=1962))
        return int(pensions["regime_general"].detail.split("/")[0].split("× ")[-1])

    commune = "fonctionnaire_territorial_hospitalier"
    assert (trimestres(("fonctionnaire_etat", 2000, 9), (commune, 2001, 6))
            == trimestres((commune, 2000, 9)))


def test_sans_pension_civile_ces_mois_vont_au_regime_general(simulateur):
    """Vingt ans et un mois d'armée, onze mois à l'État, puis le privé dès janvier 2006 : repris
    « après avoir quitté le service », sans « pension [...] au titre dudit emploi », ces onze
    mois sont rétablis au régime général et à l'Ircantec (L. 65) : trois trimestres de plus, la
    période y entrant en compte « quel qu'ait été le montant de sa rémunération » (code de la
    sécurité sociale, D. 173-16)."""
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
