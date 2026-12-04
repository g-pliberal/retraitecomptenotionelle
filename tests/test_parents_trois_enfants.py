"""Le départ anticipé du fonctionnaire parent de trois enfants.

Action 138, étape 17 : Destinie 2 ouvre la liquidation anticipée de la mère
fonctionnaire de trois enfants qui a quinze ans de services avant 2012, avec la
durée et la décote de l'année des conditions si elle était à moins de cinq ans
de son âge d'ouverture en 2011, celles de sa génération sinon ; le dépôt ne
servait ce départ à personne (registre, 138.17). Fiche
``depart_anticipe_parents_trois_enfants``.

Le code des pensions sert la pension, à tout âge, au fonctionnaire parent de
trois enfants qui a quinze ans de services (L. 24, I, 3°), à la durée et au
barème de décote de l'« Année au cours de laquelle sont réunies les conditions »
(loi n° 2003-775, article 66, II et III). La loi du 9 novembre 2010 n'en garde
le bénéfice qu'à qui les réunit avant 2012, et retient alors l'année de ses
soixante ans, ou de l'âge de sa catégorie active (article 44, III et IV) — sauf
à qui l'avait demandé avant 2011 pour partir au plus tard le 1er juillet 2011,
et à qui était à moins de cinq ans de son âge d'ouverture au 1er janvier 2011,
qui gardent l'ancien calcul et l'ancien minimum garanti.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, ouvrir

ETAT = "fonctionnaire_etat"
HOSPITALIERE_ACTIVE = "fonctionnaire_hospitalier_actif"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, naissance: int, debut: float, liquidation: float,
              naissances: tuple[str, ...], sexe: str = "F", statut: str = ETAT,
              salaire: float = 1.0) -> Carriere:
    """La carrière d'un assuré né le 15 janvier : le jour se déclare, puisque
    l'âge des conditions et la date du départ se comptent depuis lui ; celui
    que la présomption pose a son test (``test_chronologie.py`` ; feuille de
    route, action 135, levier 2)."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, metiers=[Metier(statut, debut, salaire)],
        age_liquidation=liquidation, macro=simulateur.macro, mois_naissance=1,
        jour_naissance=15, part_primes=0.15, nombre_enfants=len(naissances),
        naissances_enfants=naissances)


def _depart(simulateur: Simulateur, carriere: Carriere, regime: str = "fonction_publique_etat"):
    actuel = simulateur.scenario_actuel
    periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
    return ouvrir.depart_parent_trois_enfants(actuel, periode, carriere)


def _pension(simulateur: Simulateur, carriere: Carriere, regime: str = "fonction_publique_etat"):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return resultat, {p.regime: p for p in resultat.pensions_par_regime}[regime]


def test_la_mere_partie_a_cinquante_ans_en_2000_a_150_trimestres_sans_decote(simulateur):
    """Née le 15 janvier 1950, fonctionnaire de l'État depuis 1975, trois
    enfants de 1976 à 1981 : ses quinze ans de services, en décembre 1989,
    réunissent les conditions. Partie à cinquante ans, en 2000, son droit est
    ouvert ; la durée est celle d'avant 2004, 150 trimestres, sans décote. Le
    premier cas de Destinie 2 : l'ouverture à la date des conditions."""
    carriere = _carriere(simulateur, 1950, 25.0, 50.0, ("1976", "1978", "1981"))
    depart = _depart(simulateur, carriere)
    assert depart is not None
    assert (depart.annee_des_parametres, depart.ancien_calcul, depart.version) == (
        1989, True, "code_de_1982")
    assert depart.age_ouverture == pytest.approx(39 + 10 / 12)
    resultat, pension = _pension(simulateur, carriere)
    assert (resultat.motif_ouverture, resultat.liquidation_ouverte) == ("age_legal", True)
    assert resultat.trimestres_requis == 150
    assert "× taux 75.000% × 112/150" in pension.detail


def test_le_pere_n_y_a_rien(simulateur):
    """La même carrière, au père : l'interruption d'activité pour chaque enfant
    est présumée de la mère seule, et le départ à cinquante ans n'est pas
    ouvert."""
    carriere = _carriere(simulateur, 1950, 25.0, 50.0, ("1976", "1978", "1981"), sexe="H")
    assert _depart(simulateur, carriere) is None
    resultat, _ = _pension(simulateur, carriere)
    assert (resultat.motif_ouverture, resultat.liquidation_ouverte) == ("non_ouverte", False)


def test_l_ancien_calcul_garde_la_duree_et_la_decote_de_l_annee_des_conditions(simulateur):
    """Née en 1955, entrée à trente-huit ans, ses quinze ans en décembre 2007 :
    au 1er janvier 2011, elle était à moins de cinq ans de soixante ans, et
    garde la durée et la décote de 2007 — 158 trimestres, 0,25 % par
    trimestre, l'âge d'annulation à la limite d'âge moins quatorze trimestres
    —, partie à cinquante-six ans en 2011. Le deuxième cas de Destinie 2, qui
    ne lui sert pourtant aucune décote."""
    carriere = _carriere(simulateur, 1955, 38.0, 56.0, ("1980", "1982", "1985"))
    depart = _depart(simulateur, carriere)
    assert (depart.annee_des_parametres, depart.ancien_calcul) == (2007, True)
    resultat, pension = _pension(simulateur, carriere)
    assert resultat.liquidation_ouverte
    assert resultat.trimestres_requis == 158
    assert "× taux 71.250% ×" in pension.detail


def test_le_nouveau_calcul_prend_l_annee_des_soixante_ans(simulateur):
    """Née en 1965, ses conditions réunies en 2002, partie à cinquante ans en
    2015 : ni à moins de cinq ans de soixante ans en 2011, ni partie avant
    juillet 2011, elle a la durée et la décote de 2025, l'année de ses soixante
    ans — 169 trimestres, ceux de la génération 1965 avant la loi du 14 avril
    2023, et vingt trimestres de décote à 1,25 %. Le troisième cas de Destinie
    2 : la durée de la génération."""
    carriere = _carriere(simulateur, 1965, 23.0, 50.0, ("1990", "1992", "1995"))
    depart = _depart(simulateur, carriere)
    assert (depart.annee_des_parametres, depart.ancien_calcul) == (2025, False)
    resultat, pension = _pension(simulateur, carriere)
    assert (resultat.motif_ouverture, resultat.liquidation_ouverte) == ("age_legal", True)
    assert resultat.trimestres_requis == 169
    assert "× taux 56.250% ×" in pension.detail


@pytest.mark.parametrize(("liquidation", "ancien"), [(50 + 5 / 12, True), (50.5, False)])
def test_la_pension_de_juillet_2011_garde_l_ancien_calcul_celle_d_aout_non(
        simulateur, liquidation, ancien):
    """Née le 15 janvier 1961, sédentaire : à plus de cinq ans de soixante ans
    au 1er janvier 2011. Partie en juillet 2011, sa demande est présumée faite
    avant 2011 (IV, 1°) et l'ancien calcul demeure ; partie en août, non."""
    carriere = _carriere(simulateur, 1961, 22.0, liquidation, ("1984", "1986", "1988"))
    assert carriere.date_liquidation.mois == (7 if ancien else 8)
    depart = _depart(simulateur, carriere)
    assert depart.ancien_calcul is ancien
    assert depart.annee_des_parametres == (1997 if ancien else 2021)


def test_l_active_garde_l_ancien_calcul_jusqu_a_1960_et_l_age_de_57_ans_ensuite(simulateur):
    """L'hospitalière active née en 1966 n'était pas à moins de cinq ans de
    cinquante-cinq ans en 2011 : partie à cinquante ans en 2016, elle a la
    durée de l'année de ses cinquante-sept ans (article 22 de la loi), 2023,
    168 trimestres. Née en 1960, elle y était, et garde l'année de ses
    conditions."""
    jeune = _carriere(simulateur, 1966, 22.0, 50.0, ("1989", "1991", "1994"),
                      statut=HOSPITALIERE_ACTIVE)
    depart = _depart(simulateur, jeune, "cnracl")
    assert (depart.annee_des_parametres, depart.ancien_calcul) == (2023, False)
    resultat, _ = _pension(simulateur, jeune, "cnracl")
    assert resultat.trimestres_requis == 168
    ainee = _carriere(simulateur, 1960, 22.0, 52.0, ("1983", "1985", "1987"),
                      statut=HOSPITALIERE_ACTIVE)
    depart = _depart(simulateur, ainee, "cnracl")
    assert (depart.annee_des_parametres, depart.ancien_calcul) == (1996, True)


@pytest.mark.parametrize("naissances", [("1988", "1990", "2012-02"), ("2001", "2003", "2005")])
def test_les_conditions_se_reunissent_avant_2012(simulateur, naissances):
    """Le troisième enfant né en février 2012, ou les quinze ans de services
    atteints en décembre 2014 (entrée à vingt-cinq ans en 2000) : rien."""
    naissance, debut = (1962, 25.0) if naissances[-1] == "2012-02" else (1975, 25.0)
    carriere = _carriere(simulateur, naissance, debut, 50.0, naissances)
    assert _depart(simulateur, carriere) is None
    resultat, _ = _pension(simulateur, carriere)
    assert not resultat.liquidation_ouverte


def test_l_ancien_calcul_garde_le_minimum_garanti_sans_condition(simulateur):
    """L'ancien calcul garde l'article L. 17 d'avant la loi de 2010 : la mère
    née en 1955, décotée, a le minimum garanti ; celle née en 1965, décotée
    sans avoir sa durée ni l'âge d'annulation, ne l'a pas."""
    ancien = _carriere(simulateur, 1955, 38.0, 56.0, ("1980", "1982", "1985"), salaire=0.4)
    _, pension = _pension(simulateur, ancien)
    assert "porté au minimum garanti" in pension.detail
    nouveau = _carriere(simulateur, 1965, 23.0, 50.0, ("1990", "1992", "1995"), salaire=0.4)
    _, pension = _pension(simulateur, nouveau)
    assert "porté au minimum garanti" not in pension.detail


def test_un_militaire_n_y_a_rien(simulateur):
    """La pension militaire s'ouvre à sa durée de services : le départ du
    parent de trois enfants n'est pas servi au militaire (approximation de la
    fiche)."""
    carriere = _carriere(simulateur, 1960, 20.0, 45.0, ("1984", "1986", "1988"),
                         statut="militaire")
    assert _depart(simulateur, carriere) is None


# Le parent d'un enfant invalide à 80 %. Le 3° du I de L. 24 ouvre la pension
# à tout âge à la mère « d'un enfant vivant âgé de plus d'un an et atteint
# d'une invalidité égale ou supérieure à 80 % » dès la rédaction de 1982, au
# parent depuis le 31 décembre 2004, et ne porte plus que lui depuis le
# 1er juillet 2011, « à condition qu'il ait, pour cet enfant, interrompu ou
# réduit son activité » et « accompli quinze années de services effectifs » ;
# « Les conditions d'ouverture du droit liées à l'enfant doivent être remplies
# à la date de la demande de pension », sans la limite de 2012 que l'article 44
# de la loi n° 2010-1330 met aux parents de trois enfants. La durée et la
# décote sont celles de l'« Année au cours de laquelle sont réunies les
# conditions mentionnées au I et au II de l'article L. 24 » (loi n° 2003-775,
# article 66, II et III) ; depuis la loi du 9 novembre 2010, la durée est
# « celle exigée des fonctionnaires atteignant l'âge mentionné au même
# troisième alinéa l'année à compter de laquelle la liquidation peut
# intervenir » (article 5, VI, deuxième alinéa, que l'article 17 de la loi
# ajoute). Le minimum garanti est dû sans condition à la pension liquidée
# « pour les motifs prévus aux 2° à 5° du I de l'article L. 24 » (L. 17).


def _invalide(simulateur, naissance: int, debut: float, liquidation: float, enfant: str,
              depuis: str | None, sexe: str = "F", salaire: float = 1.0) -> Carriere:
    """La carrière d'une fonctionnaire de l'État née le 15 janvier, mère d'un
    enfant invalide à 80 % depuis `depuis`, ou depuis sa naissance."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, metiers=[Metier(ETAT, debut, salaire)],
        age_liquidation=liquidation, macro=simulateur.macro, mois_naissance=1,
        jour_naissance=15, part_primes=0.15, nombre_enfants=1, naissances_enfants=(enfant,),
        enfants_invalides=[{"enfant": 1, "depuis": depuis}])


def test_la_mere_d_un_enfant_invalide_part_a_cinquante_ans_en_2000(simulateur):
    """Le premier cas, la mère d'un seul enfant, né en 1976, invalide depuis sa
    naissance : il a plus d'un an en février 1977, ses quinze ans de services
    sont de décembre 1989, qui réunit les conditions (rédaction de 1982).
    Partie à cinquante ans, en 2000 : 150 trimestres, sans décote. Sans
    l'invalidité, rien."""
    carriere = _invalide(simulateur, 1950, 25.0, 50.0, "1976", None)
    depart = _depart(simulateur, carriere)
    assert (depart.annee_des_parametres, depart.ancien_calcul, depart.version,
            depart.motif) == (1989, True, "code_de_1982", "enfant_invalide")
    assert depart.age_ouverture == pytest.approx(39 + 10 / 12)
    resultat, pension = _pension(simulateur, carriere)
    assert (resultat.motif_ouverture, resultat.liquidation_ouverte) == ("age_legal", True)
    assert resultat.trimestres_requis == 150
    sans = _carriere(simulateur, 1950, 25.0, 50.0, ("1976",))
    assert _depart(simulateur, sans) is None


def test_en_2008_la_duree_de_l_annee_ou_l_invalidite_est_reconnue(simulateur):
    """Née en 1958, entrée à vingt-cinq ans, son enfant né en juin 1990
    reconnu invalide en avril 2006, après ses quinze ans : les conditions sont
    réunies en 2006, dont elle a la durée, 156 trimestres (article 66, II),
    partie à cinquante ans en février 2008."""
    carriere = _invalide(simulateur, 1958, 25.0, 50.0, "1990-06", "2006-04")
    depart = _depart(simulateur, carriere)
    assert (depart.annee_des_parametres, depart.ancien_calcul, depart.version,
            depart.motif) == (2006, True, "loi_du_30_decembre_2004", "enfant_invalide")
    # Née le 15 janvier 1958 : au 1er avril 2006, 48 ans, 2 mois et 17 jours.
    assert depart.age_ouverture == pytest.approx(48 + 2 / 12)
    resultat, pension = _pension(simulateur, carriere)
    assert resultat.liquidation_ouverte
    assert resultat.trimestres_requis == 156
    # La décote de 2006 : 0,125 % par trimestre, vingt trimestres au plus
    # (article 66, III), 75 % × (1 − 2,5 %).
    assert "× taux 73.125% ×" in pension.detail


def test_depuis_2011_l_enfant_invalide_n_a_pas_la_limite_de_2012(simulateur):
    """Née en 1965, entrée à vingt-cinq ans, son enfant né en mars 1995
    reconnu invalide en juin 2013 : les conditions, réunies après 2012, lui
    ouvrent la pension à cinquante ans, en février 2015, quand trois enfants
    nés tard ne l'ouvrent plus. Sa durée est celle des fonctionnaires qui
    atteignent en 2013 l'âge du troisième alinéa du I de l'article 5 de la loi
    n° 2003-775, soixante ans, nés en 1953 : 165 trimestres (décret
    n° 2010-1734). Son minimum garanti ne demande ni le taux plein ni l'âge."""
    carriere = _invalide(simulateur, 1965, 25.0, 50.0, "1995-03", "2013-06")
    depart = _depart(simulateur, carriere)
    assert (depart.annee_des_parametres, depart.ancien_calcul, depart.version,
            depart.motif) == (2013, False, "loi_du_9_novembre_2010", "enfant_invalide")
    resultat, pension = _pension(simulateur, carriere)
    assert (resultat.motif_ouverture, resultat.liquidation_ouverte) == ("age_legal", True)
    assert resultat.trimestres_requis == 165
    # La décote de 2013 : 1 % par trimestre, vingt trimestres (article 66, III).
    assert "× taux 60.000% ×" in pension.detail
    modeste = _invalide(simulateur, 1965, 25.0, 50.0, "1995-03", "2013-06", salaire=0.4)
    _, pension = _pension(simulateur, modeste)
    assert "porté au minimum garanti" in pension.detail


@pytest.mark.parametrize(("depuis", "sexe"), [("2016-01", "F"), ("2013-06", "H")])
def test_l_invalidite_reconnue_apres_le_depart_ou_le_pere_n_y_ont_rien(
        simulateur, depuis, sexe):
    """L'invalidité reconnue en 2016, après le départ de février 2015, n'ouvre
    rien ; le père non plus, l'interruption d'activité étant présumée de la
    mère seule."""
    carriere = _invalide(simulateur, 1965, 25.0, 50.0, "1995-03", depuis, sexe=sexe)
    assert _depart(simulateur, carriere) is None
    resultat, _ = _pension(simulateur, carriere)
    assert not resultat.liquidation_ouverte


def test_la_mere_de_trois_enfants_dont_un_invalide_garde_l_annee_de_l_invalidite(simulateur):
    """Relecture sur Fable 5.2. Née en 1965, trois enfants de 1990 à 1995,
    l'aîné reconnu invalide en 2008, partie à cinquante ans en 2015 : hors de
    l'ancien calcul, le III de l'article 44 n'est qu'une possibilité conservée
    « par dérogation » et son IV ne vise que les fonctionnaires « mentionnés au
    III » ; elle remplit le 3° permanent, à l'année de ses conditions, 2008 :
    160 trimestres (article 66, II) et 0,375 % par trimestre, vingt trimestres,
    75 % × (1 − 7,5 %) = 69,375 %."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1965, sexe="F", metiers=[Metier(ETAT, 23.0, 1.0)],
        age_liquidation=50.0, macro=simulateur.macro, mois_naissance=1, jour_naissance=15,
        part_primes=0.15, nombre_enfants=3, naissances_enfants=("1990", "1992", "1995"),
        enfants_invalides=[{"enfant": 1, "depuis": "2008"}])
    depart = _depart(simulateur, carriere)
    assert (depart.annee_des_parametres, depart.motif) == (2008, "enfant_invalide")
    resultat, pension = _pension(simulateur, carriere)
    assert resultat.trimestres_requis == 160
    assert "× taux 69.375% ×" in pension.detail


def test_depuis_septembre_2023_la_duree_du_xxiv_au_mois_des_conditions(simulateur):
    """Relecture sur Fable 5.2. Née en 1980, entrée à vingt-cinq ans, son enfant
    né en 2000 reconnu invalide en mars 2026, partie à quarante-sept ans en
    février 2027 : ses conditions réunies depuis le 1er septembre 2023, la durée
    est celle du C, 2°, du XXIV de l'article 10 de la loi n° 2023-270, « 169
    trimestres. Cette durée augmente d'un trimestre au 1er janvier 2025 puis au
    1er janvier 2027 » : 170 en mars 2026."""
    carriere = _invalide(simulateur, 1980, 25.0, 47.0, "2000", "2026-03")
    assert _depart(simulateur, carriere).motif == "enfant_invalide"
    resultat, _ = _pension(simulateur, carriere)
    assert resultat.liquidation_ouverte
    assert resultat.trimestres_requis == 170


def test_reunies_apres_soixante_ans_la_duree_de_la_generation(simulateur):
    """Relecture sur Fable 5.2. Le deuxième alinéa du VI de l'article 5 ne vise
    que qui remplit les conditions « avant l'âge mentionné au troisième alinéa
    du I », soixante ans : née en 1960, son enfant reconnu invalide en mars
    2021, à soixante et un ans, partie avant ses soixante-deux ans, elle a la
    durée de sa génération, 167 trimestres (L. 161-17-3)."""
    carriere = _invalide(simulateur, 1960, 25.0, 61.5, "1990", "2021-03")
    assert _depart(simulateur, carriere).motif == "enfant_invalide"
    resultat, _ = _pension(simulateur, carriere)
    assert resultat.liquidation_ouverte
    assert resultat.trimestres_requis == 167


def test_partie_apres_son_age_la_mere_n_a_pas_le_minimum_sans_condition(simulateur):
    """Relecture sur Fable 5.2. Le minimum garanti est dû sans condition « si la
    liquidation intervient [...] pour les motifs prévus aux 2° à 5° du I de
    l'article L. 24 » (L. 17) : partie à soixante-deux ans et demi, après son
    âge légal, la mère d'un enfant invalide liquide au 1° et le minimum garde
    sa condition de taux plein ; partie à cinquante-cinq ans, au 3°, elle l'a."""
    apres = _invalide(simulateur, 1958, 25.0, 62.5, "1990", "2012-01", salaire=0.4)
    _, pension = _pension(simulateur, apres)
    assert "porté au minimum garanti" not in pension.detail
    avant = _invalide(simulateur, 1958, 25.0, 55.0, "1990", "2012-01", salaire=0.4)
    _, pension = _pension(simulateur, avant)
    assert "porté au minimum garanti" in pension.detail
