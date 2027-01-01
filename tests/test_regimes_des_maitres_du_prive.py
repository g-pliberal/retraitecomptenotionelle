"""Les régimes des maîtres de l'enseignement privé sous contrat : l'Ircantec pour
qui est recruté depuis le 1er janvier 2017, et avant, l'Agirc des cadres, sauf sur
l'échelle des instituteurs.

**L'Ircantec.** « Les agents contractuels de droit public [...] sont affiliés à un
régime de retraite complémentaire obligatoire [...] dénommé "Institution de retraite
complémentaire des agents non titulaires de l'Etat et des collectivités
publiques" » (code de la sécurité sociale, L. 921-2-1, LEGIARTI000048701019), et
l'employeur qui adhérait pour tous ses salariés à une autre complémentaire l'a
gardée « à titre transitoire, jusqu'au 31 décembre 2016 » (loi n° 2014-40,
article 51, III, LEGIARTI000028494668). Le ministre l'a dit des maîtres du privé :
« les personnes recrutées à compter du 1er janvier 2017 sur un contrat de droit
public sont affiliées à l'IRCANTEC, les personnes ayant été recrutées avant le
1er janvier 2017 restant affiliées à l'AGIRC-ARRCO » ; « quel que soit leur régime
futur d'affiliation », ils gardent l'avantage temporaire et le régime additionnel
(réponse à la question écrite n° 00946, JO du Sénat du 12 octobre 2017). Les
affiliations d'avant ne sont « maintenues » que « jusqu'à la rupture du contrat de
travail des salariés concernés » (même article 51, IV). Le modèle les mettait tous à
l'Agirc-Arrco.

**L'Agirc.** « Les maîtres du privé relèvent du régime général de la sécurité
sociale et des régimes de retraite complémentaires ARRCO et AGIRC » (réponse à la
question écrite n° 8310, Assemblée nationale, XIIe législature, 2003). Le décret
n° 80-6 partage entre l'État et eux les cotisations dues aux « institutions
relevant de la convention collective nationale de retraite et de prévoyance des
cadres du 14 mars 1947 », pour chacune de leurs échelles, du professeur agrégé au
maître auxiliaire (article 3, LEGIARTI000006455616 à LEGIARTI000006455619). Les
« maîtres ne relevant pas de la convention collective nationale de retraite et de
prévoyance du 14 mars 1947 » sont ceux de « l'échelle des instituteurs titulaires
de l'enseignement public » (arrêté du 19 septembre 2003, article 1er,
JORFARTI000002497604). Le modèle comptait tous les maîtres comme des non-cadres, à
l'Arrco au-dessus du plafond, sans la garantie minimale de points.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.affiliations import Affiliations
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

from facade import Carriere, Simulateur, coordonner, trimestres_actuels

MAITRE = "maitre_enseignement_prive"
INSTITUTEUR = "maitre_enseignement_prive_instituteur"
MAITRES = (MAITRE, INSTITUTEUR)
ADDITIONNEL = "enseignants_prive_additionnel"


@pytest.fixture(scope="module")
def affiliations() -> Affiliations:
    return Affiliations(RACINE_DONNEES)


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _carriere(s, metiers, naissance: int, depart: float):
    """Née le 15 janvier : le jour est déclaré, non présumé."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=metiers, age_liquidation=depart,
        macro=s.macro, mois_naissance=1, jour_naissance=15, profil_carriere="plat")


def _annee_par_annee(*segments) -> Carriere:
    """La carrière d'une ligne par année, de segments (première année, dernière année,
    statut, nature de la période)."""
    lignes = [AnneeCarriere(
                  annee=annee, affiliation=statut, trimestres_valides=4,
                  revenu=30_000.0 if nature == "emploi" else 0.0, type_periode=nature,
                  cotisations_versees=nature == "emploi")
              for premiere, derniere, statut, nature in segments
              for annee in range(premiere, derniere + 1)]
    return Carriere(annee_naissance=lignes[0].annee - 24, sexe="F", lignes=lignes,
                    age_liquidation=67)


def _regimes_de_l_annee(s, carriere, annee: int) -> tuple[set[str], set[str]]:
    """Les régimes que le compte reçoit cette année-là, et ceux où le scénario 1 la range."""
    recus = s.constructeur.cotisation_annuelle(carriere, annee).par_regime
    coordination = coordonner.coordonner(s.scenario_actuel, carriere)
    ranges = {code for ligne, regimes in zip(coordination.carriere.lignes, coordination.regimes)
              if ligne.annee == annee for code in regimes}
    return {code for code, _ in recus}, ranges


def _pensions(s, carriere) -> dict[str, float]:
    resultat = s.scenario_actuel.calculer(carriere)
    return {p.regime: p.montant for p in resultat.pensions_par_regime if p.montant > 0}


# -- les régimes, année par année -------------------------------------------


@pytest.mark.parametrize("statut", MAITRES)
def test_le_maitre_recrute_depuis_2017_est_a_l_ircantec(affiliations, statut):
    for entree in (2017, 2020, 2026):
        for annee in range(entree, 2027):
            assert set(affiliations.regimes(statut, annee, entree)) == {
                "regime_general", "ircantec", ADDITIONNEL}, (entree, annee)


@pytest.mark.parametrize("statut", MAITRES)
def test_le_maitre_recrute_avant_2017_reste_a_l_agirc_arrco(affiliations, statut):
    for entree in (1990, 2016):
        for annee in (2019, 2026):
            assert set(affiliations.regimes(statut, annee, entree)) == {
                "regime_general", "agirc_arrco", ADDITIONNEL}, (entree, annee)


@pytest.mark.parametrize("statut, tranche_b", [(MAITRE, "agirc"), (INSTITUTEUR, "arrco_tranche_2")])
def test_avant_2019_les_maitres_sont_cadres_sauf_les_instituteurs(
        affiliations, statut, tranche_b):
    """Le régime additionnel naît le 1er septembre 2005 (loi n° 2005-5, article 3)."""
    for annee in range(1980, 2019):
        attendus = {"regime_general", "arrco", tranche_b} | (
            {ADDITIONNEL} if annee >= 2005 else set())
        assert set(affiliations.regimes(statut, annee, 1980)) == attendus, annee


def test_l_arrco_du_maitre_est_cotisee_des_1961(affiliations):
    """L'État prend en charge, depuis le décret n° 61-544 du 31 mai 1961, « les
    cotisations patronales à une institution de retraite » complémentaire (article 1er,
    2°, LEGIARTI000006455605), que l'arrêté désigné par l'article 2 charge « de percevoir
    les cotisations patronales et ouvrières » : ses années de 1961 à 1973 ne sont pas les
    services passés du cadre du privé, validés sans cotisation et servis depuis 1974."""
    for annee in range(1961, 1980):
        assert set(affiliations.regimes(MAITRE, annee, 1950)) == {
            "regime_general", "arrco", "agirc"}, annee
        assert affiliations.services_passes(MAITRE, annee, 1950)[0] == frozenset(), annee


# -- « maintenues jusqu'à la rupture du contrat de travail » ------------------

EMPLOI = "emploi"
PRIVE = "salarie_prive_non_cadre"
PUBLIC = "contractuel_public"


@pytest.mark.parametrize("segments, complementaire", [
    # « Les maîtres bénéficiant de l'échelle de rémunération des instituteurs peuvent
    # accéder à celle des professeurs des écoles » (R. 914-61 du code de l'éducation,
    # LEGIARTI000030974435) : l'échelle change, non le contrat.
    ([(1994, 2017, INSTITUTEUR, EMPLOI), (2018, 2026, MAITRE, EMPLOI)], "agirc_arrco"),
    # Rompu fin 2013, le contrat de 2020 est un nouveau recrutement, d'après 2017.
    ([(2000, 2013, MAITRE, EMPLOI), (2014, 2019, PUBLIC, EMPLOI),
      (2020, 2026, MAITRE, EMPLOI)], "ircantec"),
    ([(1994, 2013, INSTITUTEUR, EMPLOI), (2014, 2018, PRIVE, EMPLOI),
      (2019, 2026, MAITRE, EMPLOI)], "ircantec"),
    # Rompu fin 2018, repris en 2020 : l'affiliation maintenue en 2017 a cessé.
    ([(2000, 2018, MAITRE, EMPLOI), (2019, 2019, PRIVE, EMPLOI),
      (2020, 2026, MAITRE, EMPLOI)], "ircantec"),
    # Repris en 2014, il est recruté avant 2017.
    ([(2000, 2009, MAITRE, EMPLOI), (2010, 2013, PRIVE, EMPLOI),
      (2014, 2026, MAITRE, EMPLOI)], "agirc_arrco"),
    # Le congé parental suspend le contrat, sans le rompre.
    ([(2000, 2014, MAITRE, EMPLOI), (2015, 2018, MAITRE, "education_enfant"),
      (2019, 2026, MAITRE, EMPLOI)], "agirc_arrco"),
], ids=["change-d-echelle", "contractuel-entre-deux", "instituteur-revenu-professeur",
        "rompu-apres-2017", "revenu-avant-2017", "conge-parental"])
def test_le_maitre_garde_l_agirc_arrco_tant_que_son_contrat_dure(s, segments, complementaire):
    """« Les affiliations à des régimes de retraite complémentaire déjà réalisées à la
    date du 1er janvier 2017 sont maintenues jusqu'à la rupture du contrat de travail des
    salariés concernés » (loi n° 2014-40, article 51, IV, LEGIARTI000028494668)."""
    attendus = {"regime_general", complementaire, ADDITIONNEL}
    assert _regimes_de_l_annee(s, _annee_par_annee(*segments), 2021) == (attendus, attendus)


@pytest.mark.parametrize("metiers, complementaire", [
    ([(MAITRE, "2000-09"), (PRIVE, "2018-08"), (MAITRE, "2019-06")], "ircantec"),
    ([(MAITRE, "2000-09"), (PRIVE, "2019-04"), (MAITRE, "2019-07")], "ircantec"),
    # Revenu en septembre 2016, il est recruté avant 2017.
    ([(MAITRE, "2000-09"), (PRIVE, "2016-03"), (MAITRE, "2016-09")], "agirc_arrco"),
    ([(INSTITUTEUR, "2000-09"), (MAITRE, "2018-09")], "agirc_arrco"),
], ids=["prive-d-une-annee-a-l-autre", "prive-dans-l-annee", "revenu-avant-2017",
        "change-d-echelle"])
def test_quelques_mois_dans_un_autre_emploi_rompent_le_contrat(s, metiers, complementaire):
    """Le contrat rompu puis repris est un nouveau contrat, si court que soit l'emploi
    d'entre eux : l'année où un métier succède à un autre porte les mois de chacun. Née en
    janvier 1975 : l'âge y dit le mois."""
    ages = [int(date[:4]) - 1975 + (int(date[5:]) - 1) / 12 for _, date in metiers]
    carriere = _carriere(
        s, [Metier(statut, age, 1.0) for (statut, _), age in zip(metiers, ages)], 1975, 67.0)
    attendus = {"regime_general", complementaire, ADDITIONNEL}
    assert _regimes_de_l_annee(s, carriere, 2021) == (attendus, attendus)


# -- ce qu'ils touchent ------------------------------------------------------


def test_la_pension_du_maitre_recrute_en_2017_est_celle_d_un_contractuel_public(s):
    """Au régime général et à l'Ircantec, comme tout contractuel de droit public
    au même salaire. Le régime additionnel ajoute 8 % des deux, tous les services
    étant d'après le 31 août 2005 (R. 914-140 du code de l'éducation ; arrêté du
    28 juillet 2006, article 2)."""
    maitre = _pensions(s, _carriere(s, [Metier(MAITRE, 24.0, 1.0)], 1993, 67.0))
    public = _pensions(s, _carriere(s, [Metier("contractuel_public", 24.0, 1.0)], 1993, 67.0))
    assert set(public) == {"regime_general", "ircantec"}
    additionnel = maitre.pop(ADDITIONNEL)
    assert maitre == pytest.approx(public)
    assert additionnel == pytest.approx(0.08 * sum(public.values()), rel=1e-6)


def test_la_pension_du_maitre_d_avant_2017_vient_des_regimes_d_un_cadre(s):
    """Né en 1963, maître depuis ses vingt-quatre ans : la pension du régime général du
    cadre du privé au même salaire ; aux mêmes régimes complémentaires, plus de points, à
    des taux plus hauts que la moyenne des entreprises (décret n° 80-6, chiffrés dans
    `test_taux_des_maitres_du_prive.py`) — de beaucoup sous le plafond, 6,1 % puis 8 %
    contre 5,4 à 6,6 %, de peu au-dessus, 16 % contre 13,9 % en 1988 et autant depuis
    1999 ; et le régime additionnel par-dessus."""
    maitre = _pensions(s, _carriere(s, [Metier(MAITRE, 24.0, 1.0)], 1963, 67.0))
    cadre = _pensions(s, _carriere(s, [Metier("salarie_prive_cadre", 24.0, 1.0)], 1963, 67.0))
    assert set(cadre) == {"regime_general", "arrco", "agirc", "agirc_arrco"}
    assert maitre.pop(ADDITIONNEL) > 0
    assert set(maitre) == set(cadre)
    assert maitre.pop("regime_general") == pytest.approx(cadre.pop("regime_general"))
    assert maitre["arrco"] > 1.2 * cadre["arrco"]
    assert maitre["agirc_arrco"] > 1.2 * cadre["agirc_arrco"]
    assert 1.02 * cadre["agirc"] < maitre["agirc"] < 1.05 * cadre["agirc"]


def test_le_maitre_cadre_a_la_garantie_minimale_de_points(s):
    """« La GMP s'appliquait aux enseignants cadres qui pouvaient obtenir 120
    points AGIRC par an pour un temps complet alors que ceux-ci n'atteignaient pas
    le plafond SS » (réponse de CFDT Retraités à une question posée sous sa fiche
    « Particularités de la retraite des enseignants du privé sous contrat ») : recruté
    en janvier 1999 et payé sous le plafond, vingt années d'Agirc jusqu'à sa fin, en
    2018, font 2 400 points. L'instituteur, non cadre, n'en a aucun."""
    details = {}
    for statut in MAITRES:
        resultat = s.scenario_actuel.calculer(
            _carriere(s, [Metier(statut, 29.0, 0.8)], 1970, 67.0))
        details[statut] = {p.regime: p.detail for p in resultat.pensions_par_regime}
    points = re.search(r"([\d,]+\.\d+) points", details[MAITRE]["agirc"]).group(1)
    assert float(points.replace(",", "")) == pytest.approx(20 * 120, abs=1.0)
    assert "agirc" not in details[INSTITUTEUR]


# -- les deux régimes des maîtres suivent leur complémentaire ----------------


def _avantage_de_l_invalide(s, metiers, naissance: int, age: float, **options):
    """L'avantage temporaire du maître dont le contrat est résilié pour invalidité à
    `age`. Son taux, 50 %, reste sous les 60 % qui portent l'avantage à la moitié du
    traitement (R. 914-136)."""
    carriere = Carriere.depuis_parcours(**{
        "annee_naissance": naissance, "sexe": "F", "metiers": metiers, "age_liquidation": age,
        "macro": s.macro, "mois_naissance": 1, "jour_naissance": 15,
        "invalidite": {"pension": None, "inaptitude": False,
                       "radiation": {"age": age, "imputable": False, "taux": 50}}, **options})
    (avantage,) = [p for p in s.scenario_actuel.calculer(carriere).prestations_temporaires
                   if p.code == "retrep_avantage_temporaire"]
    return avantage


def _termes_de_l_avantage(avantage):
    """Ses termes complémentaires, régime par régime, celui du régime général, et son
    premier palier."""
    termes = {code: float(montant) for code, montant in re.findall(
        r"(ircantec|agirc_arrco|agirc|arrco_tranche_2|arrco) ([0-9.]+) €", avantage.detail)}
    general = re.search(r"regime_general .*? : ([0-9.]+) €\)", avantage.detail)
    return termes, float(general.group(1)), avantage.paliers[0]


def test_l_avantage_temporaire_compte_l_ircantec_du_maitre_recrute_en_2017(s):
    """« Un avantage temporaire de retraite complémentaire liquidé selon les règles
    suivies par l'institution de retraite complémentaire » (R. 914-124, 2°) : pour la
    maîtresse recrutée en septembre 2017, l'Ircantec, et elle seule. Née en janvier
    1980, invalide à cinquante-cinq ans."""
    termes, general, palier = _termes_de_l_avantage(_avantage_de_l_invalide(
        s, [Metier(MAITRE, 37 + 8 / 12, 1.0)], 1980, 55.0))
    assert set(termes) == {"ircantec"}
    assert termes["ircantec"] > 0
    assert palier.mensualite * 12 == pytest.approx(general + termes["ircantec"], abs=0.05)


@pytest.mark.parametrize("avant, naissance, entree", [
    # Contractuelle du public jusqu'en 2017, maîtresse ensuite : deux fois l'Ircantec.
    (Metier("contractuel_public", 24.0, 1.0), 1980, 38.0),
    # Cadre du privé jusqu'en 2004 : ses points de l'Arrco et de l'Agirc, ses salaires.
    (Metier("salarie_prive_cadre", 24.0, 2.0), 1970, 35.0),
], ids=["contractuelle-du-public", "cadre-du-prive"])
def test_l_avantage_temporaire_ne_compte_que_les_services_de_maitre(s, avant, naissance, entree):
    """« Ces avantages temporaires de retraite sont liquidés en ne prenant en
    considération que la durée d'assurance dont les intéressés justifient au regard du
    régime général de la sécurité sociale et les droits qu'ils ont acquis auprès de la ou
    des institutions de retraite complémentaire au titre : a) Des services mentionnés à
    l'article R. 914-122 » (R. 914-124, LEGIARTI000047633447), ceux de l'enseignement
    privé. Les salaires de même : les avantages « sont liquidés en ne prenant en compte
    que les services » (L. 914-1-1, LEGIARTI000025058639), « à partir des années
    correspondant à la carrière d'enseignant » (circulaire Cnav n° 2025-9, point 1.1) ;
    « seules les années d'enseignement sont retenues pour le calcul de la pension », et,
    l'avantage fini, « les droits sont recalculés en intégrant les salaires "hors
    enseignement" » (guide du Spelc Centre-Poitou-Charentes). La maîtresse qui avait un
    autre métier a donc l'avantage de celle qui n'en avait pas."""
    maitresse = Metier(MAITRE, entree, 1.0)
    termes, general, palier = _termes_de_l_avantage(
        _avantage_de_l_invalide(s, [avant, maitresse], naissance, 55.0))
    seuls, le_sien, premier = _termes_de_l_avantage(
        _avantage_de_l_invalide(s, [maitresse], naissance, 55.0))
    assert termes == pytest.approx(seuls)
    assert general == pytest.approx(le_sien)
    assert palier.mensualite == pytest.approx(premier.mensualite)


@pytest.mark.parametrize("options, annees", [
    ({}, 20),
    ({"interruptions": {2010: "chomage_indemnise", 2011: "chomage_indemnise"}}, 18),
    ({"interruptions": {2010: "maladie", 2011: "maternite"}}, 20),
    ({"interruptions": {2010: "education_enfant", 2011: "education_enfant"}}, 18),
    ({"interruptions": {2010: "invalidite"}}, 19),
    ({"interruptions": {1990: "service_militaire"}, "sexe": "H"}, 21),
], ids=["enseignement", "chomage", "maladie-et-maternite", "education-d-un-enfant",
        "invalidite", "service-national"])
def test_la_duree_de_l_avantage_est_celle_des_services(s, options, annees):
    """Salarié du privé dès dix-neuf ans, maître depuis janvier 2005, invalide en janvier
    2025 : vingt années d'enseignement font quatre-vingts trimestres. « Peuvent seuls être
    pris en compte […] : 1° Les services accomplis au titre des fonctions de maîtres […] ;
    2° Les périodes accomplies au titre du service national actif » (R. 914-122,
    LEGIARTI000022345353). Le congé de maladie ou de maternité, que le maître a comme le
    titulaire du public (L. 914-1), le laisse en activité ; ni le chômage, ni les années
    où l'assurance vieillesse des parents au foyer cotise pour lui, ni celles d'une
    pension d'invalidité ne sont des services, et les autres années de salarié non plus."""
    avantage = _avantage_de_l_invalide(
        s, [Metier("salarie_prive_non_cadre", 19.0, 1.0), Metier(MAITRE, 35.0, 1.0)],
        1970, 55.0, **options)
    trimestres = int(re.search(r"\((\d+) trimestres et", avantage.detail).group(1))
    assert trimestres == 4 * annees


@pytest.mark.parametrize("interruptions, annees", [
    ({1980: "maladie", 1981: "invalidite"}, 35),
    ({1980: "education_enfant", 1981: "education_enfant"}, 33),
    ({1999: "maladie", 2000: "maladie"}, 34),
], ids=["entre-des-services", "education-d-un-enfant", "apres-les-services"])
def test_de_1981_a_2006_l_avantage_compte_la_maladie_entre_deux_services(
        s, interruptions, annees):
    """L'avantage se liquide aussi au titre « Des périodes pour lesquelles les maîtres ont
    bénéficié, au titre du régime général de la sécurité sociale, des prestations maladie,
    maternité, invalidité ou des indemnités journalières de la législation des accidents du
    travail, sous réserve qu'elles soient comprises entre des périodes de services » (décret
    n° 80-7, article 5, 4°, LEGIARTI000006441901). Maîtresse née en janvier 1940, de janvier
    1965 à ses soixante ans, l'avantage en février 2000 : trente-cinq ans, sur les cent
    cinquante trimestres de R. 351-6. La base suit cette durée seule : payée moitié moins à
    partir de cinquante-neuf ans, la maîtresse a ses dix-sept meilleures années avant."""
    def base(**options):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1940, sexe="F",
            metiers=[Metier(MAITRE, 25.0, 1.0), Metier(MAITRE, 59.0, 0.5)],
            age_liquidation=60.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
            **options)
        (avantage,) = s.scenario_actuel.calculer(carriere).prestations_temporaires
        return float(re.search(r"regime_general ([0-9.]+) €", avantage.detail).group(1))

    assert base(interruptions=interruptions) / base() == pytest.approx(annees / 35, rel=1e-3)


def test_le_regime_additionnel_compte_toutes_les_complementaires_obligatoires(s):
    """« Une fraction des sommes perçues au titre des pensions de vieillesse du
    régime général [...] ainsi que des régimes de retraite complémentaire
    obligatoires » (R. 914-140), « proratisées à raison des périodes de services » de
    maître (arrêté du 28 juillet 2006, article 2) : l'Ircantec d'un premier métier en
    est, pour la part des services de maître. Contractuelle du public dix ans,
    maîtresse depuis 2006, tous ses services de maître après le 31 août 2005 : 8 %."""
    carriere = _carriere(
        s, [Metier("contractuel_public", 26.0, 1.0), Metier(MAITRE, 36.0, 1.0)], 1970, 67.0)
    pensions = _pensions(s, carriere)
    additionnel = pensions.pop(ADDITIONNEL)
    assert pensions["ircantec"] > 0
    part = min(1.0, 4 * (67 - 36) / trimestres_actuels(carriere))
    assert additionnel == pytest.approx(0.08 * sum(pensions.values()) * part, rel=5e-3)


# LES TAUX DU RÉGIME ADDITIONNEL. « Le taux de la cotisation patronale […] est fixé à
# compter du 1er septembre 2005 à 0,75 % […]. Le taux de la cotisation salariale est
# fixé à compter de cette même date à 0,75 % » (arrêté du 28 juillet 2006, article 1er,
# LEGIARTI000006253469). Depuis le 1er mars 2013, 1 % chacune, et « par dérogation […] :
# 1° Jusqu'au 31 décembre 2013, à 0,80 % ; 2° Pour l'année 2014, à 0,85 % ; 3° Pour
# l'année 2015, à 0,90 % ; 4° Pour l'année 2016, à 0,95 % » (LEGIARTI000027090163).
# Depuis le 1er juin 2024, 1,5 % chacune, et « par dérogation […] : 1° Jusqu'au 31
# décembre 2024, à 1,2 % ; 2° Pour l'année 2025, à 1,3 % ; 3° Pour l'année 2026, à
# 1,4 % » (LEGIARTI000049688551). La fiche porte un taux par année : la moyenne des
# mois d'une année qui en a deux.

@pytest.mark.parametrize("annee, chacun", [
    (2005, 4 * 0.75 / 12), (2006, 0.75), (2012, 0.75), (2013, (2 * 0.75 + 10 * 0.80) / 12),
    (2014, 0.85), (2015, 0.90), (2016, 0.95), (2017, 1.0), (2023, 1.0),
    (2024, (5 * 1.0 + 7 * 1.2) / 12), (2025, 1.3), (2026, 1.4), (2027, 1.5), (2040, 1.5)])
def test_le_taux_du_regime_additionnel_est_celui_de_l_arrete(s, annee, chacun):
    periode, = s.catalogue[ADDITIONNEL].de_l_annee(annee)
    assert periode.taux_cotisation_retraite == pytest.approx(2 * chacun / 100, abs=1e-8)
    assert periode.part_salariale == 0.50
