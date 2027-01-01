"""Les renvois d'âge des régimes, datés au jour du texte qui les fait.

La note de décision 0009 compte dix renvois d'un régime aux fiches d'âge dont
la date peut changer un résultat ; leur relecture au texte, le 17 novembre
2026 (`docs/feuille_de_route/191/2026-11-17-dix-renvois-sensibles.md`), en a
trouvé quatre coupés à l'année quand le texte coupe au jour. Chaque attendu
vient du texte.

- **Banque de France.** Décret n° 2007-262 du 27 février 2007, article 1er
  (JORFARTI000001483411) : « Le régime de retraite des agents titulaires de
  la Banque de France est fixé à compter du 1er avril 2007 par le règlement
  annexé au présent décret » ; règlement, article 26 a
  (LEGIARTI000006778516) : « au moins l'âge de soixante ans ».
- **Artisans et commerçants d'avant 1973.** Décret n° 73-937, article 3 :
  « à compter de l'âge de soixante ans » jusqu'au 6 octobre 2012
  (LEGIARTI000006765819), « à compter de l'âge prévu par l'article
  L. 161-17-2 » depuis le 7 (LEGIARTI000026474703), le décret n° 2012-1129,
  publié le 6 octobre 2012, entrant en vigueur « le lendemain de sa
  publication ».
- **Cavimac.** Décret n° 2006-1325 du 31 octobre 2006, article 2, I
  (JORFARTI000001085913), publié le 1er novembre 2006 sans date propre :
  l'âge de la pension des périodes d'avant 1998 « est également abaissé à
  soixante ans » depuis le 2 novembre 2006.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, commun, ouvrir

date_d_effet = commun.date_d_effet
periode_de_liquidation = commun.periode_de_liquidation


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, affiliation: str, naissance: int, mois: int,
              liquidation: float, debut: float = 20.0) -> Carriere:
    return Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=affiliation, age_debut=debut, niveau_salaire=1.0)],
        age_liquidation=liquidation, macro=simulateur.macro,
    )


def _ouverture(simulateur: Simulateur, regime: str, carriere: Carriere) -> float:
    """L'âge d'ouverture que le régime oppose à la date d'effet de la pension."""
    periode = periode_de_liquidation(
        simulateur.catalogue[regime], carriere.date_liquidation)
    return ouvrir.age_ouverture(simulateur.scenario_actuel, periode, carriere)


# -- la Banque de France, le 1er avril 2007 ---------------------------------------


def test_la_banque_de_france_ouvre_a_soixante_ans_des_le_1er_avril_2007(simulateur):
    """Le règlement de 2007 vaut « à compter du 1er avril 2007 » : la pension
    du 1er mars relève encore de l'ancien régime, celle du 1er avril de
    soixante ans. Le dépôt gardait cinquante-cinq ans jusqu'en décembre."""
    mars = _carriere(simulateur, "agent_banque_de_france", 1950, 2, 57.0)
    assert date_d_effet(mars) == "2007-03-01"
    assert _ouverture(simulateur, "banque_de_france", mars) == pytest.approx(55.0)
    avril = _carriere(simulateur, "agent_banque_de_france", 1950, 3, 57.0)
    assert date_d_effet(avril) == "2007-04-01"
    assert _ouverture(simulateur, "banque_de_france", avril) == pytest.approx(60.0)
    decembre = _carriere(simulateur, "agent_banque_de_france", 1950, 11, 57.0)
    assert date_d_effet(decembre) == "2007-12-01"
    assert _ouverture(simulateur, "banque_de_france", decembre) == pytest.approx(60.0)


@pytest.mark.parametrize("mois,effet,requis", [
    # Article 69, I : « Jusqu'au 31 mars 2007. 2e trimestre 2007. 2e semestre
    # 2007. » — « 150 151 152 », à la date où l'agent peut liquider, ici ses
    # soixante ans : le 15 mars, le 15 avril, le 15 août 2007.
    (3, "2007-04-01", 150),
    (4, "2007-05-01", 151),
    (8, "2007-09-01", 152),
])
def test_la_banque_de_france_doit_la_duree_de_son_calendrier_en_2007(
        simulateur, mois, effet, requis):
    carriere = _carriere(simulateur, "agent_banque_de_france", 1947, mois, 60.0)
    assert date_d_effet(carriere) == effet
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.trimestres_requis == requis


def test_la_banque_de_france_ne_decote_ni_ne_surcote_les_pensions_de_2007(simulateur):
    """Article 70 : « Jusqu'au 31 décembre 2008. Sans objet » ; article 33 :
    la surcote ne compte que les trimestres « effectués après le 1er avril
    2007 », aucun pour la pension du 1er avril."""
    courte = _carriere(simulateur, "agent_banque_de_france", 1947, 3, 60.0, debut=25.0)
    assert date_d_effet(courte) == "2007-04-01"
    resultat = simulateur.scenario_actuel.calculer(courte)
    assert resultat.trimestres_valides < resultat.trimestres_requis
    assert resultat.taux_liquidation == pytest.approx(0.75)
    longue = _carriere(simulateur, "agent_banque_de_france", 1947, 3, 60.0, debut=20.0)
    assert simulateur.scenario_actuel.calculer(longue).taux_liquidation == pytest.approx(0.75)


@pytest.mark.parametrize("age,liquides", [
    (60.0, 80),            # vingt ans et un mois : trente jours, négligés
    (60.0 + 1 / 12, 81),   # vingt ans et deux mois : soixante jours
    (60.25, 81),           # vingt ans et quatre mois : un trimestre, trente jours
    (60.0 + 4 / 12, 82),   # vingt ans et cinq mois : un trimestre, soixante jours
])
def test_la_banque_de_france_arrondit_les_services_a_quarante_cinq_jours(
        simulateur, age, liquides):
    """Règlement de 2007, article 31, II : « La fraction de trimestre égale ou
    supérieure à quarante-cinq jours est comptée pour un trimestre. La fraction
    de trimestre inférieure à quarante-cinq jours est négligée ». Entrée en mai
    1987, soixante ans au deuxième trimestre 2007 : 151 trimestres requis."""
    carriere = _carriere(simulateur, "agent_banque_de_france", 1947, 5, age, debut=40.0)
    pension, = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
    assert pension.regime == "banque_de_france"
    assert f"× {liquides}/151" in pension.detail


# -- les artisans et les commerçants d'avant 1973, le 7 octobre 2012 --------------


@pytest.mark.parametrize("affiliation,regime", [
    ("commercant", "organic_avant_1973"),
    ("artisan", "cancava_avant_1973"),
])
def test_les_droits_d_avant_1973_passent_a_l_age_legal_le_7_octobre_2012(
        simulateur, affiliation, regime):
    """Né en 1952, l'âge de L. 161-17-2 est de soixante ans et neuf mois
    (D. 161-2-1-9, 3°), et celui de L. 351-8, 1°, cinq ans plus tard. La
    pension du 1er octobre 2012 relève encore de « soixante ans » et du
    « soixante-cinquième anniversaire » ; celle du 1er novembre, de la
    rédaction du 7 octobre. Le dépôt gardait l'ancienne jusqu'en décembre."""
    octobre = _carriere(simulateur, affiliation, 1952, 9, 60.0, debut=16.0)
    assert date_d_effet(octobre) == "2012-10-01"
    periode = periode_de_liquidation(simulateur.catalogue[regime], octobre.date_liquidation)
    assert ouvrir.age_ouverture(simulateur.scenario_actuel, periode, octobre) == pytest.approx(60.0)
    assert ouvrir.age_taux_plein(simulateur.scenario_actuel, periode, octobre) == pytest.approx(65.0)

    novembre = _carriere(simulateur, affiliation, 1952, 10, 60.0, debut=16.0)
    assert date_d_effet(novembre) == "2012-11-01"
    periode = periode_de_liquidation(simulateur.catalogue[regime], novembre.date_liquidation)
    assert ouvrir.age_ouverture(simulateur.scenario_actuel, periode, novembre) == pytest.approx(60.75)
    assert ouvrir.age_taux_plein(simulateur.scenario_actuel, periode, novembre) == pytest.approx(65.75)


# -- la Cavimac, le 2 novembre 2006 -----------------------------------------------


def test_la_cavimac_ouvre_a_soixante_ans_des_le_2_novembre_2006(simulateur):
    """Le décret n° 2006-1325, publié le 1er novembre 2006, abaisse « à
    soixante ans » l'âge de la pension des périodes d'avant 1998 : la pension
    du 1er novembre relève encore de soixante-cinq ans (D. 721-6), celle du
    1er décembre de l'âge légal. Le dépôt attendait janvier 2007."""
    novembre = _carriere(simulateur, "ministre_du_culte", 1946, 10, 60.0)
    assert date_d_effet(novembre) == "2006-11-01"
    assert _ouverture(simulateur, "cavimac", novembre) == pytest.approx(65.0)
    decembre = _carriere(simulateur, "ministre_du_culte", 1946, 11, 60.0)
    assert date_d_effet(decembre) == "2006-12-01"
    assert _ouverture(simulateur, "cavimac", decembre) == pytest.approx(60.0)


def _pension_cavimac(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return next(p for p in resultat.pensions_par_regime if p.regime == "cavimac")


def test_la_pension_du_1er_novembre_2006_garde_la_formule_d_avant_le_decret(simulateur):
    """Le décret n° 2006-1325, en vigueur le 2 novembre 2006, crée au V de son
    article 2 la majoration de la pension d'avant 1998 des générations 1939 à
    1942. La pension qui prend effet le 1er novembre lui échappe : elle se
    calcule comme celle du 1er octobre, le maximum par cent cinquantièmes
    (D. 721-7 du code de 1985), sans majoration. Le dépôt la lui donnait."""
    octobre = _carriere(simulateur, "ministre_du_culte", 1941, 9, 65.0, debut=22.0)
    novembre = _carriere(simulateur, "ministre_du_culte", 1941, 10, 65.0, debut=22.0)
    decembre = _carriere(simulateur, "ministre_du_culte", 1941, 11, 65.0, debut=22.0)
    assert date_d_effet(novembre) == "2006-11-01"
    assert date_d_effet(decembre) == "2006-12-01"
    majoration = "trimestres cotisés de 1979 à 1997"
    assert majoration not in _pension_cavimac(simulateur, novembre).detail
    assert _pension_cavimac(simulateur, novembre).montant == pytest.approx(
        _pension_cavimac(simulateur, octobre).montant)
    assert majoration in _pension_cavimac(simulateur, decembre).detail


# -- les artisans et les commerçants, le 1er avril 1983 ---------------------------


def _taux_du_regime(simulateur, regime, carriere) -> float:
    """Le taux que le détail de la pension du régime écrit, en pour cent."""
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == regime)
    return float(re.search(r"taux ([0-9]+\.[0-9]+)%", pension.detail).group(1))


@pytest.mark.parametrize("affiliation,regime", [
    ("artisan", "cancava"),
    ("commercant", "organic"),
])
def test_les_artisans_et_les_commercants_gardent_l_ancien_taux_jusqu_au_31_mars_1983(
        simulateur, affiliation, regime):
    """Le décret n° 73-937, dès sa rédaction d'origine (Journal officiel du
    4 octobre 1973, page 10729), applique aux droits d'après 1972 de ces
    régimes L. 331 du code (article 1er) et l'article 70 du décret n° 45-179
    (article 2 : « Article 70 (les termes "salaire annuel moyen de base" sont
    remplacés par les termes "revenu annuel moyen de base") »).
    Jusqu'à l'ordonnance n° 82-270, en vigueur « le 1er avril 1983 » (article 9,
    LEGIARTI000006275868), cet article écrit : « la pension liquidée à l'âge de
    soixante ans est égale à 25 p. 100 du salaire annuel moyen de base », et
    elle « est majorée de 5 p. 100 […] par année postérieure à cet âge »
    (LEGIARTI000006760656) : 35 % à soixante-deux ans. Ensuite : « le "taux
    plein", soit 50 p. 100 », pour 150 trimestres (LEGIARTI000006760657) ; ici
    160, de vingt à soixante ans. Le dépôt servait 50 % dès le 1er janvier."""
    mars = _carriere(simulateur, affiliation, 1923, 2, 60.0)
    assert date_d_effet(mars) == "1983-03-01"
    assert _taux_du_regime(simulateur, regime, mars) == pytest.approx(25.0)
    mars_a_62_ans = _carriere(simulateur, affiliation, 1921, 2, 62.0)
    assert date_d_effet(mars_a_62_ans) == "1983-03-01"
    assert _taux_du_regime(simulateur, regime, mars_a_62_ans) == pytest.approx(35.0)
    avril = _carriere(simulateur, affiliation, 1923, 3, 60.0)
    assert date_d_effet(avril) == "1983-04-01"
    assert _taux_du_regime(simulateur, regime, avril) == pytest.approx(50.0)


# -- la base des libéraux, le 1er septembre 2023 ----------------------------------


def _majoration_pour_enfants(simulateur, mois_de_naissance: int) -> float:
    """La part de sa pension de base que la base des libéraux ajoute à un père
    de trois enfants né en 1960, parti à soixante-trois ans. Il relève de la
    Cipav, seule section où une pension prend effet le premier d'un mois
    quelconque (R. 643-6)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=mois_de_naissance, jour_naissance=15, sexe="H",
        nombre_enfants=3,
        metiers=[Metier(affiliation="profession_liberale", age_debut=25.0, niveau_salaire=1.0)],
        age_liquidation=63.0, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "cnavpl")
    majoration = sum(montant for avantage in resultat.avantages_appliques
                     if avantage.code == "majoration_enfants"
                     for regime, montant in avantage.par_regime if regime == "cnavpl")
    return majoration / pension.montant


def test_la_base_des_liberaux_majore_pour_trois_enfants_des_le_1er_septembre_2023(simulateur):
    """L. 643-1-1 du code de la sécurité sociale, rédaction de la loi
    n° 2023-270, article 21 (LEGIARTI000047453363) : les libéraux bénéficient
    de L. 351-12, la majoration de 10 % pour trois enfants, et « ces
    dispositions s'appliquent aux pensions prenant effet à compter du
    1er septembre 2023 ». La pension du 1er août ne l'a pas, celle du
    1er septembre l'a. Le dépôt attendait le 1er janvier 2024."""
    assert _majoration_pour_enfants(simulateur, 7) == 0.0          # effet au 1er août 2023
    septembre = _majoration_pour_enfants(simulateur, 8)            # effet au 1er septembre 2023
    assert septembre == pytest.approx(0.10)                        # L. 351-12 : 10 %
    periode = commun.periode_de_liquidation(
        simulateur.catalogue["cnavpl"], DateMois(2023, 9))
    # R. 643-8, rédaction du décret n° 2023-799 (LEGIARTI000047985850) : la
    # surcote reste de « 0,75 % par trimestre accompli avant le 1er septembre
    # 2023 », les seuls qu'une pension de l'automne 2023 puisse compter, à un
    # trimestre près.
    assert periode.surcote_par_trimestre == pytest.approx(0.0075)
    assert "majoration_enfants" in periode.avantages_non_contributifs
    assert "surcote_parentale" in periode.avantages_non_contributifs


# -- les dix renvois, cités au jour de leur texte (note 0009, étape 4) ---------------

import outils_droit_date as outils  # noqa: E402

#: Chaque renvoi des dix, par l'année de la ligne qui l'ouvre : le texte qui le
#: fait et le jour depuis lequel il vaut, relus dans l'index LEGI et JORF de la DILA.
DIX_RENVOIS = {
    # Code de la sécurité sociale, L. 723-10-1, I, en vigueur au 1er janvier 2004 :
    # « à partir de l'âge prévu au premier alinéa de l'article L. 351-1 ».
    ("cnbf", "age_ouverture_par_generation", 2004): ("LEGIARTI000006744100", "2004-01-01"),
    # Décret n° 2006-1325, article 2, I, publié le 1er novembre 2006 : l'âge
    # des périodes d'avant 1998 « est également abaissé à soixante ans ».
    ("cavimac", "age_ouverture_par_generation", 2006): ("JORFARTI000001085913", "2006-11-02"),
    # Loi n° 2003-775, article 66, III, en application le 1er janvier 2004
    # (article 80) ; ses deux décrets pour la CNRACL (art. 65, III) et le FSPOEIE
    # (art. 50, III).
    ("fonction_publique_etat", "age_taux_plein_par_generation", 2004):
        ("JORFARTI000002020831", "2004-01-01"),
    ("cnracl", "age_taux_plein_par_generation", 2004): ("LEGIARTI000006400937", "2004-01-01"),
    ("fspoeie", "age_taux_plein_par_generation", 2004): ("LEGIARTI000006781529", "2004-01-01"),
    # Décret n° 90-1215, article 84, rédaction du décret n° 2023-689 : « aux
    # pensions prenant effet à compter du 1er janvier 2025 ».
    ("crpcen", "age_ouverture_par_generation", 2025): ("LEGIARTI000047910068", "2025-01-01"),
    # Décret n° 73-937, article 3, rédaction du 7 octobre 2012 : « à compter de
    # l'âge prévu par l'article L. 161-17-2 ».
    ("organic_avant_1973", "age_ouverture_par_generation", 2012):
        ("LEGIARTI000026474703", "2012-10-07"),
    ("cancava_avant_1973", "age_ouverture_par_generation", 2012):
        ("LEGIARTI000026474703", "2012-10-07"),
    # Règlement annexé au décret n° 2007-262, article 26 a, rédaction du
    # 1er janvier 2025 : « au moins l'âge mentionné au premier alinéa de
    # l'article L. 161-17-2 », sous réserve de la table de l'article 72.
    ("banque_de_france", "age_ouverture_par_generation", 2025):
        ("LEGIARTI000047909725", "2025-01-01"),
}


#: Les renvois rangés à l'étape 7 (note du classement), famille par famille :
#: ceux qui ne changent aucun cas mesuré, et ceux que le même texte fait le
#: même jour sur la même ligne. Le texte lu et le jour depuis lequel il vaut.
RENVOIS_RANGES = {
    # Décret n° 2004-144, article 3 : R. 351-7, 2°, la majoration « au titre des
    # périodes accomplies dans ce régime et, le cas échéant, dans un ou plusieurs
    # autres régimes obligatoires postérieurement au 31 décembre 2003 », pour les
    # pensions prenant effet après cette date (article 8). Le décret vise aussi
    # les salariés agricoles, les artisans et les commerçants : R. 173-4-2, qu'il
    # crée (article 1er), partage la majoration du 2° « applicable au titre de
    # chacun de ces régimes ».
    ("regime_general", "duree_majoree_tous_regimes", 2004):
        ("JORFARTI000002055400", "2004-01-01"),
    ("msa_salaries", "duree_majoree_tous_regimes", 2004):
        ("JORFARTI000002055400", "2004-01-01"),
    ("cancava", "duree_majoree_tous_regimes", 2004): ("JORFARTI000002055400", "2004-01-01"),
    ("organic", "duree_majoree_tous_regimes", 2004): ("JORFARTI000002055400", "2004-01-01"),
    # Décret n° 73-937, article 3, rédaction du 7 octobre 2012, lendemain de la
    # publication du décret n° 2012-1129, qui y porte le II de l'article 8 du
    # décret n° 2010-1734 : la minoration court jusqu'à « l'âge prévu au 1° de
    # l'article L. 351-8 », et la durée est « la limite prévue par le deuxième
    # alinéa de l'article L. 351-1 ».
    ("cancava_avant_1973", "age_taux_plein_par_generation", 2012):
        ("LEGIARTI000026474703", "2012-10-07"),
    ("organic_avant_1973", "age_taux_plein_par_generation", 2012):
        ("LEGIARTI000026474703", "2012-10-07"),
    ("cancava_avant_1973", "duree_requise_par_generation", 2012):
        ("LEGIARTI000026474703", "2012-10-07"),
    ("organic_avant_1973", "duree_requise_par_generation", 2012):
        ("LEGIARTI000026474703", "2012-10-07"),
    # Arrêté du 30 décembre 1970, article 16, 6° c), rédaction de l'arrêté du
    # 26 juillet 1983 (JORFTEXT000000837384), qui reprend l'exonération que
    # l'arrêté du 27 janvier 1983 (JORFTEXT000000654120) donnait aux titulaires
    # d'une pension au taux plein : pas de réduction « A compter du 1er avril
    # 1983, aux agents ou anciens agents justifiant d'une durée d'assurance
    # susceptible de les faire bénéficier au titre du régime général […] d'une
    # pension au taux plein ».
    ("ircantec", "duree_requise_par_generation", 1983): ("LEGIARTI000006381610", "1983-04-01"),
    # La réforme des régimes spéciaux de 2008, au 1er juillet 2008. Chaque texte
    # fixe la durée à cent soixante trimestres, qui « évolue comme la durée des
    # services et bonifications exigée des fonctionnaires de l'Etat […] dans les
    # conditions définies à l'article 5 de la loi » du 21 août 2003 ; applique
    # « un coefficient de minoration » au taux du I de l'article L. 14 du code
    # des pensions civiles et militaires, sous réserve d'un calendrier
    # transitoire ; et, à la SNCF, à la RATP et aux IEG, un coefficient de
    # majoration aux trimestres effectués après le 1er juillet 2008 « au-delà de
    # l'âge de soixante ans ».
    # SNCF : décret n° 2008-639, articles 12 et 13 (le calendrier, article 35,
    # II), en vigueur le 1er juillet 2008 (article 38).
    ("sncf", "duree_requise_par_generation", 2008): ("LEGIARTI000019108311", "2008-07-01"),
    ("sncf", "bareme_decote", 2008): ("LEGIARTI000019108313", "2008-07-01"),
    ("sncf", "age_surcote_regimes_speciaux", 2008): ("LEGIARTI000019108313", "2008-07-01"),
    # RATP : décret n° 2008-637, articles 23 et 24 (le calendrier, article 51,
    # II), en vigueur le 1er juillet 2008 (article 52).
    ("ratp", "duree_requise_par_generation", 2008): ("LEGIARTI000019104835", "2008-07-01"),
    ("ratp", "bareme_decote", 2008): ("LEGIARTI000019104847", "2008-07-01"),
    ("ratp", "age_surcote_regimes_speciaux", 2008): ("LEGIARTI000019104847", "2008-07-01"),
    # IEG : l'annexe 3 du statut national, que le décret n° 2008-627 remplace
    # (article 1er) au 1er juillet 2008 (article 2) ; articles 9 et 10 de
    # l'annexe (le calendrier, article 45). L'index LEGI en fait courir la
    # rédaction du 30 juin : la citation garde l'identifiant du Journal officiel.
    ("ieg", "duree_requise_par_generation", 2008): ("JORFARTI000019080251", "2008-07-01"),
    ("ieg", "bareme_decote", 2008): ("JORFARTI000019080251", "2008-07-01"),
    ("ieg", "age_surcote_regimes_speciaux", 2008): ("JORFARTI000019080251", "2008-07-01"),
    # Opéra : décret n° 68-382, article 14, I et II, rédaction du décret
    # n° 2008-240, en vigueur au 1er juillet 2008 (article 3) ; son V donne au
    # ballet, aux musiciens de l'orchestre, aux chefs de chant et aux pianistes
    # accompagnateurs leur âge d'annulation propre.
    ("opera_de_paris", "duree_requise_par_generation", 2008):
        ("LEGIARTI000018253858", "2008-07-01"),
    ("opera_de_paris", "bareme_decote", 2008): ("LEGIARTI000018253858", "2008-07-01"),
    # Comédie-Française : décret n° 68-960, article 12, I et II, rédaction du
    # décret n° 2008-239, en vigueur au 1er juillet 2008 (article 2) ; le
    # calendrier, à son V.
    ("comedie_francaise", "duree_requise_par_generation", 2008):
        ("LEGIARTI000018253625", "2008-07-01"),
    ("comedie_francaise", "bareme_decote", 2008): ("LEGIARTI000018253625", "2008-07-01"),
    # CRPCEN : décret n° 90-1215, articles 85 (la durée) et 85-1, I et II (la
    # décote et la surcote ; le calendrier, article 85-2), dans la rédaction du
    # décret n° 2008-147, qui « entre en vigueur au 1er juillet 2008 à
    # l'exception du c du 1° de l'article 1er » (article 2,
    # JORFARTI000018126264), l'âge de l'article 84, en vigueur le 18 février.
    # L'index LEGI arrête l'ancien article 85 au 30 juin 2008.
    ("crpcen", "duree_requise_par_generation", 2008): ("LEGIARTI000018129115", "2008-07-01"),
    ("crpcen", "bareme_decote", 2008): ("LEGIARTI000018129112", "2008-07-01"),
    ("crpcen", "age_surcote_regimes_speciaux", 2008): ("LEGIARTI000018129112", "2008-07-01"),
    # Les complémentaires des agents publics, sur une ligne qui suit une autre.
    # Ircantec : l'arrêté du 30 décembre 1970, article 16, paragraphe 4, dans la
    # rédaction du décret du 23 septembre 2008 : « A compter du 1er janvier 2010 »,
    # les points sont majorés de 0,75 % par trimestre au-delà de « l'âge normal de
    # soixante-cinq ans » ; puis, pour les pensions prenant effet à compter du
    # 1er juillet 2011 (arrêté du 21 juin 2011, article 4), l'allocation est
    # « normalement liquidée à l'âge prévu au 1° de l'article L. 351-8 ».
    ("ircantec", "surcote_points", 2010): ("LEGIARTI000019511923", "2010-01-01"),
    ("ircantec", "age_taux_plein_par_generation", 2011): ("LEGIARTI000024266924", "2011-07-01"),
    # RAFP : décret n° 2004-569, article 6 : depuis le 3 juin 2011, l'ouverture
    # des droits est subordonnée à « l'âge mentionné à l'article L. 161-17-2 ».
    ("rafp", "age_ouverture_par_generation", 2011): ("LEGIARTI000024113145", "2011-06-03"),
    # Les statuts des sections libérales, approuvés par arrêté. CAVP : l'arrêté
    # du 23 juin 2011, annexe, publié le 29 juin sans date propre : la pension
    # « est majorée lorsqu'elle est liquidée au-delà de l'âge permettant
    # d'obtenir une retraite à taux plein » ; et, pour les directeurs de
    # laboratoire, la prestation à « l'âge fixé à l'article L. 351-8 (1°) »
    # (article 12), demandée dès « l'âge fixé à l'article L. 161-17-2 »
    # (article 14).
    ("cavp_complementaire", "surcote_points", 2011): ("JORFARTI000024270214", "2011-06-30"),
    ("asv_directeurs_laboratoire", "age_ouverture_par_generation", 2011):
        ("JORFARTI000024270214", "2011-06-30"),
    ("asv_directeurs_laboratoire", "age_taux_plein_par_generation", 2011):
        ("JORFARTI000024270214", "2011-06-30"),
    # CPRN : l'arrêté du 16 décembre 2013, qui « prend effet au 1er janvier
    # 2014 » (article 2), rédige l'article 16 : la majoration « à la pension
    # des notaires ayant continué à exercer et à cotiser », « 0,5 % par
    # trimestre au-delà de l'âge du taux plein, jusqu'à l'âge de 70 ans ».
    ("cprn_complementaire", "surcote_points", 2014): ("JORFARTI000028387445", "2014-01-01"),
    ("cprn_complementaire", "surcote_trimestres_cotises", 2014):
        ("JORFARTI000028387445", "2014-01-01"),
    # Le régime d'Alsace-Moselle suit la complémentaire de tous les notaires.
    ("cprn_colmar_metz", "surcote_points", 2014): ("JORFARTI000028387445", "2014-01-01"),
    ("cprn_colmar_metz", "surcote_trimestres_cotises", 2014):
        ("JORFARTI000028387445", "2014-01-01"),
    # Cavamac : l'arrêté du 4 août 2023, annexe, 7°, a, en vigueur le 1er janvier
    # 2024 (article 2) : à l'article 16 des statuts, qui majore la pension par
    # année au-delà de l'âge du taux plein, « le mot : « différée » est remplacée
    # par les mots : « cotisée dans le présent régime » ».
    ("cavamac_complementaire", "surcote_trimestres_cotises", 2024):
        ("JORFARTI000047977908", "2024-01-01"),
    # Ircec, RAAP : décret n° 62-420, article 2, texte d'origine (JO du 13 avril
    # 1962, p. 3829) : « Classe I : 150 NF : 6 points », où est « inscrit
    # d'office » qui n'a pas opté. La cotisation est annuelle et le décret ne dit
    # pas de quel jour elle est due : l'exercice 1962 est entier, et la ligne
    # commence avec les revenus de 1961, qu'il appelle.
    ("ircec_raap", "cotisation_par_classes", 1961): ("JORFTEXT000000305256", "1962-01-01"),
    # CRPN : R. 426-11, II, du code de l'aviation civile, rédaction du décret
    # n° 2021-1637, « applicables aux pensions prenant effet à compter du
    # 1er janvier 2022 » : le taux plein à trente annuités, et « une décote égale
    # à 5 % par annuité manquante ».
    ("crpnpac", "decote_par_la_duree_seule", 2022): ("LEGIARTI000044496243", "2022-01-01"),
    ("crpnpac_tranche_2", "decote_par_la_duree_seule", 2022):
        ("LEGIARTI000044496243", "2022-01-01"),
    # Cavimac : décret n° 2006-1325, article 2, II, en vigueur le lendemain de sa
    # publication : la pension d'avant 1998 allouée dès soixante ans, au
    # « coefficient de minoration fixé au 2° du I et au II de l'article R. 351-27 »,
    # qui compte les trimestres jusqu'à l'âge du 1° de L. 351-8.
    ("cavimac", "age_taux_plein_par_generation", 2006): ("JORFARTI000001085913", "2006-11-02"),
    # Exploitants agricoles. Décret n° 90-498, article 9, II : le montant des
    # cotisations annuelles de vieillesse du a et du b de l'article 1123 du code
    # rural « ne peut être inférieur à celui des cotisations qui seraient
    # calculées respectivement sur un revenu égal à 800 et 400 fois le montant du
    # salaire minimum de croissance en vigueur au 1er janvier de l'année
    # considérée » ; 400 pour le b, la cotisation qui ouvre les points ; et
    # « pour l'année 1990 », sur les bases « définies à l'article 9 » (article 2). L. 732-18, rédaction de la loi n° 2025-199, pour les pensions prenant
    # effet à compter du 1er janvier 2026 : calculées « dans les conditions
    # définies aux chapitres Ier à IV […] du titre V du livre III du code de la
    # sécurité sociale », le « salaire annuel de base » devenant le « revenu
    # annuel moyen ».
    ("msa_non_salaries", "assiette_plancher", 1990): ("LEGIARTI000006774785", "1990-01-01"),
    ("msa_non_salaries", "salaire_reference_par_generation", 2026):
        ("LEGIARTI000051289367", "2026-01-01"),
    # Les plus lourds, premier lot, lus au texte (étape 7 de la note 0009).
    # Loi n° 2003-775, article 25 : L. 351-1-2, la durée « accomplie après l'âge
    # prévu au premier alinéa de l'article L. 351-1 et au-delà de la limite »
    # donne lieu à majoration ; « IV. - Les dispositions du présent article sont
    # applicables aux périodes accomplies à compter du 1er janvier 2004 ».
    ("regime_general", "surcote_bareme", 2004): ("JORFARTI000001644265", "2004-01-01"),
    # Loi n° 2003-775, article 66, III : le coefficient de minoration et l'âge
    # où il s'annule, « Jusqu'en 2005 : Sans objet », puis « 2006 : 0,125 % :
    # Limite d'âge moins 16 trimestres », jusqu'en 2019 ; le code des pensions
    # « dans sa rédaction issue des articles 42 à 64 » s'applique depuis le
    # 1er janvier 2004.
    ("fonction_publique_etat", "bareme_decote", 2004): ("LEGIARTI000006758610", "2004-01-01"),
    # Décret n° 45-0179, article 70, II, rédaction du décret n° 82-628 « pour
    # l'application des articles L. 331, deuxième alinéa, et L. 332 », dans leur
    # rédaction de l'ordonnance n° 82-270, qui « entreront en vigueur le 1er
    # avril 1983 » (article 9, LEGIARTI000006275868) : « Pour chaque trimestre
    # ainsi retenu, le coefficient de minoration à appliquer au "taux plein" est
    # 2,5 p. 100 », le plus petit des trimestres jusqu'au soixante-cinquième
    # anniversaire et de ceux qui manquent aux 150.
    ("regime_general", "decote_par_generation", 1983): ("LEGIARTI000006760657", "1983-04-01"),
    # Les plus lourds, deuxième lot. Décret n° 2003-1306, article 65, III :
    # « Jusqu'au 31 décembre 2019, sont fixés comme indiqué dans le tableau
    # suivant : 1° Le taux du coefficient de minoration » ; « Jusqu'en 2005 Sans
    # objet », puis « 2006 0,125 % Limite d'age moins 16 trimestres », jusqu'en
    # 2019 : le tableau de l'État, pour la CNRACL, dès le 1er janvier 2004.
    ("cnracl", "bareme_decote", 2004): ("LEGIARTI000006400937", "2004-01-01"),
    # Le même article 70 du décret n° 45-0179 que la décote : le « taux plein »
    # pour qui justifie « d'une durée au moins égale à 150 trimestres », au
    # 1er avril 1983 (ordonnance n° 82-270, article 9).
    ("regime_general", "duree_requise_par_generation", 1983):
        ("LEGIARTI000006760657", "1983-04-01"),
    # Décret n° 80-808, article 8-1, inséré par le décret n° 90-832 : « A compter
    # du 1er janvier 1990, le versement de la cotisation visée au b de l'article
    # 1123 du code rural donne droit, pour l'année au titre de laquelle elle est
    # due, à un nombre de points », de 15 à M.
    ("msa_non_salaries", "bareme_points", 1990): ("LEGIARTI000006769212", "1990-01-01"),
    # Les plus lourds, troisième lot. Code rural, L. 732-24, rédaction du 1er
    # janvier 2026 : la pension des affiliés d'avant 2016 « cumule : 1° Un
    # montant calculé dans les conditions prévues à l'article L. 732-18 [...]
    # sur les bases des seuls revenus des années à compter du 1er janvier
    # 2016 » et, au 2° b, la part des points d'avant 2016 ; « aux pensions
    # prenant effet à compter du 1er janvier 2026 » (loi n° 2025-199, article
    # 87, VIII, C ; rédaction de la loi n° 2025-1403, article 103, III).
    ("msa_non_salaries", "meilleures_annees_non_salaries", 2026):
        ("LEGIARTI000053280317", "2026-01-01"),
    # Code rural, L. 732-25-1 : la durée accomplie « après l'âge prévu à
    # l'article L. 732-18 et au-delà de la durée minimale prévue à l'article
    # L. 732-25, donne lieu à une majoration de la pension dans des conditions
    # fixées par décret » ; « applicables aux périodes accomplies à compter du
    # 1er janvier 2004 » (loi n° 2003-775, article 99, VI). Le décret, D. 732-42,
    # date les trimestres comme D. 351-1-4 : le barème du régime général.
    ("msa_non_salaries", "surcote_points", 2004): ("LEGIARTI000006585547", "2004-01-01"),
    ("msa_non_salaries", "surcote_bareme", 2004): ("LEGIARTI000006585547", "2004-01-01"),
    # Décret n° 50-1225, article 55, rédaction du décret n° 82-1054 : « Pour
    # chaque trimestre ainsi retenu, le coefficient de minoration à appliquer
    # au " taux plein " est 2,5 p. 100 », en vigueur le 1er avril 1983 (son
    # article 2). Avant, le taux croît avec l'âge seul : aucun renvoi.
    ("msa_salaries", "decote_par_generation", 1983): ("LEGIARTI000006774002", "1983-04-01"),
    # Code rural, L. 742-3 : « sont applicables au régime des assurances
    # sociales agricoles : 1° Les dispositions suivantes du livre III du code de
    # la sécurité sociale : [...] titre V à l'exception du chapitre VII », où
    # L. 351-1-2 crée la surcote des périodes accomplies depuis le 1er janvier
    # 2004.
    ("msa_salaries", "surcote_bareme", 2004): ("LEGIARTI000006585724", "2004-01-01"),
    # Les plus lourds, quatrième lot. Code des pensions civiles et militaires,
    # L. 14, III, rédaction de la loi n° 2003-775, en vigueur le 1er janvier
    # 2004 : « au nombre de trimestres de services effectués après le 1er
    # janvier 2004, au-delà de l'âge de soixante ans et en sus du nombre de
    # trimestres nécessaires » ; « Le nombre de trimestres correspondant est
    # arrondi à l'entier supérieur » ; « 0,75 % par trimestre supplémentaire,
    # dans la limite de vingt trimestres ».
    ("fonction_publique_etat", "surcote_bareme", 2004): ("LEGIARTI000006362704", "2004-01-01"),
    # Décret n° 2003-1306, article 20, II : les mêmes mots, pour la CNRACL,
    # « arrondi à l'entier supérieur » sans renvoi à un décret.
    ("cnracl", "surcote_bareme", 2004): ("LEGIARTI000006400883", "2004-01-01"),
    # Les plus lourds, cinquième lot. Le même article 70 du décret n° 45-0179 que
    # la décote : la minoration court sur « le nombre de trimestres correspondant
    # à la durée séparant l'âge auquel leur pension prend effet de leur
    # soixante-cinquième anniversaire » ; à soixante-cinq ans, le taux plein, au
    # 1er avril 1983 (ordonnance n° 82-270, article 9).
    ("regime_general", "age_taux_plein_par_generation", 1983):
        ("LEGIARTI000006760657", "1983-04-01"),
    # L. 634-2, rédaction de la loi n° 2003-775 : les prestations des artisans et
    # des commerçants « sont calculées, liquidées et servies dans les conditions
    # définies [...] à l'article L. 351-1-2 », « applicables aux périodes
    # accomplies à compter du 1er janvier 2004 » (article 25, IV) ; D. 634-1 y
    # rend applicable D. 351-1-4, 0,75 % par trimestre.
    ("organic", "surcote_bareme", 2004): ("LEGIARTI000006743946", "2004-01-01"),
}


def _series():
    """Les renvois, par le régime, le champ et l'année de la ligne qui les
    ouvre, dans le bloc qui porte leur champ."""
    return {(s["regime"], s["champ"], int(s["du"][:4])): s
            for s in outils.renvois(outils.blocs_des_regimes())}


def _cite_son_texte_au_jour(cle, attendu):
    serie = _series().get(cle)
    assert serie is not None, f"{cle} : aucun renvoi ne s'ouvre là"
    cite = (serie["ligne"].get("textes") or {}).get(cle[1]) or {}
    identifiant, depuis = attendu
    assert (cite.get("id"), str(cite.get("depuis"))) == (identifiant, depuis)
    # Une cotisation appelée l'année suivante date sa ligne de l'année du revenu,
    # un an avant l'exercice où son texte vaut.
    exercice = int(serie["du"][:4]) + bool(
        serie["ligne"].get("cotisation_appelee_l_annee_suivante"))
    assert f"{exercice}{serie['du'][4:]}" == depuis


@pytest.mark.parametrize("cle", sorted(DIX_RENVOIS), ids=lambda c: f"{c[0]}-{c[2]}")
def test_chacun_des_dix_renvois_cite_son_texte_au_jour_ou_sa_ligne_commence(cle):
    """« Chaque renvoi […] prend la date du texte qui la fait, au jour et non à
    l'année, et cite ce texte » (note 0009) : le texte cité est celui que la
    relecture a lu, et la ligne de liquidation qui ouvre le renvoi commence le
    jour où il vaut."""
    _cite_son_texte_au_jour(cle, DIX_RENVOIS[cle])


@pytest.mark.parametrize("cle", sorted(RENVOIS_RANGES),
                         ids=lambda c: f"{c[0]}-{c[1]}-{c[2]}")
def test_chaque_renvoi_range_cite_son_texte_au_jour_ou_sa_ligne_commence(cle):
    """Les renvois qui ne changent aucun cas mesuré, « qu'il suffit de citer »
    (budget du 22 novembre), et ceux que leur texte fait sur la même ligne :
    chacun cite le texte lu, et sa ligne commence le jour où ce texte le fait
    valoir."""
    _cite_son_texte_au_jour(cle, RENVOIS_RANGES[cle])


def test_la_banque_de_france_ne_renvoie_a_l_age_legal_qu_a_compter_de_2025():
    """Le règlement de 2007 écrit soixante ans (article 26 a), puis la table de
    son article 72 (`age_table: banque_de_france`) ; il ne renvoie à
    L. 161-17-2 que dans sa rédaction du 1er janvier 2025
    (LEGIARTI000047909725), la seule des rédactions que l'index porte où ce
    numéro paraisse. Le renvoi de 2008 n'était le texte d'aucune."""
    debuts = sorted(d for (r, c, d) in _series()
                    if r == "banque_de_france" and c == "age_ouverture_par_generation")
    assert debuts == [2025]


def test_la_decote_du_regime_general_ne_renvoie_a_sa_fiche_qu_au_1er_avril_1983():
    """La décote par trimestre manquant naît de l'ordonnance n° 82-270, en
    vigueur le 1er avril 1983 (article 9) : avant, le taux croît avec l'âge seul
    (fiche `decote_avant_1983`), et la fiche `decote_regime_general` « ne dit
    rien de ces pensions » (version `avant_l_ordonnance_de_1982`, coefficient
    nul). Le renvoi s'ouvrait au 1er janvier 1972."""
    debuts = sorted(s["du"] for (r, c, d), s in _series().items()
                    if r == "regime_general" and c == "decote_par_generation")
    assert debuts == ["1983-04-01"]
