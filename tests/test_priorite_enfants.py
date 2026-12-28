"""Un seul régime accorde les trimestres des enfants, et R. 173-15 dit lequel.

Le modèle retenait, parmi les régimes d'une carrière, celui qui accordait le
plus : une fonctionnaire passée par le privé y recevait les huit trimestres par
enfant du régime général, quand la CNRACL lui accorde sa bonification et
qu'elle ne peut pas y renoncer (juris-cnracl, « Règles de coordination avec les
autres régimes » ; TA Amiens, 2 juin 2017, n° 1501559). L'article R. 173-15 du
code de la sécurité sociale (LEGIARTI000034595998, et déjà la version de 1985)
suit un ordre :

1. le RÉGIME SPÉCIAL, « si celui-ci est susceptible d'accorder en vertu de ses
   propres règles une pension à l'intéressé » — c'est-à-dire si elle y a servi
   la durée qu'il exige, que porte ``legislation/services_ouvrant_pension.csv``
   — et si le droit y est ouvert pour ses enfants ;
2. sinon le RÉGIME GÉNÉRAL, prioritaire parmi les régimes alignés ;
3. sans lui, le régime de la dernière affiliation.

La passe du 24 septembre 2026 a lu R. 173-15 dans ses six versions, R. 13 du
code des pensions dans les siennes, L. 4 et R. 4-1, les articles qui fixent la
durée de services de chaque régime spécial, les pages de la CNRACL sur la
coordination et sur la bonification, et les fiches du COR sur la SNCF et la
RATP. Ce fichier tient ce qu'elle a corrigé.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.donnees.chargement import Fiabilite

from facade import Carriere, compter, date_entree, Simulateur


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, naissance: int, metiers: list[tuple[str, float]],
              liquidation: float, enfants: int = 2, sexe: str = "F",
              naissances: tuple[str, ...] = ()) -> Carriere:
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe,
        metiers=[Metier(affiliation=statut, age_debut=debut) for statut, debut in metiers],
        age_liquidation=liquidation, macro=simulateur.macro, nombre_enfants=enfants,
        naissances_enfants=naissances,
    )


def _regimes(simulateur: Simulateur, carriere: Carriere) -> dict[str, int]:
    """Les régimes que la carrière traverse, comme :meth:`calculer` les route."""
    regimes: dict[str, int] = {}
    entrees = {affiliation: date_entree(carriere, affiliation)
               for affiliation in {ligne.affiliation for ligne in carriere.lignes}}
    for ligne in carriere.lignes:
        if ligne.annee > carriere.annee_liquidation:
            continue
        for code in simulateur.affiliations.regimes(
                ligne.affiliation, ligne.annee, entrees[ligne.affiliation],
                revenu=ligne.revenu if ligne.cotise else ligne.revenu_reference,
                plafond=simulateur.macro.plafond_securite_sociale(ligne.annee)):
            if code in simulateur.catalogue:
                regimes[code] = regimes.get(code, 0) + 4
    return regimes


def _majoration(simulateur: Simulateur, naissance: int, metiers: list[tuple[str, float]],
                liquidation: float, **kwargs):
    carriere = _carriere(simulateur, naissance, metiers, liquidation, **kwargs)
    return compter.majoration_pour_enfants(
        simulateur.scenario_actuel, carriere, _regimes(simulateur, carriere), carriere.annee_liquidation)


def _seul(valeurs: list[str]) -> str:
    """Le seul régime, ou le seul dispositif, que portent tous les enfants."""
    (valeur,) = valeurs
    return valeur


def _pension(resultat, regime: str):
    return next(p for p in resultat.pensions_par_regime if p.regime == regime)


# -- la table des durées ------------------------------------------------------

@pytest.mark.parametrize("regime, radiation, en_fonctions, annees", [
    # L. 4 du code des pensions, puis R. 4-1 pour les radiés depuis 2011.
    ("fonction_publique_etat", "2010-12-01", False, 15),
    ("fonction_publique_etat", "2011-01-01", False, 2),
    ("cnracl", "2010-01-01", False, 15),
    ("cnracl", "2026-09-01", False, 2),
    ("fspoeie", "2011-01-01", False, 2),
    # Les réformes de 2008 : un an pour qui part depuis le 1er juillet.
    ("sncf", "2008-06-01", False, 15),
    ("sncf", "2008-07-01", False, 1),
    ("ratp", "2008-07-01", False, 1),
    ("ieg", "2000-01-01", False, 15),
    ("ieg", "2009-01-01", False, 1),
    ("opera_de_paris", "2009-01-01", False, 1),
    ("comedie_francaise", "2009-01-01", False, 0),
    # La Banque de France n'exige plus rien depuis le 9 mai 2012.
    ("banque_de_france", "2012-05-01", False, 15),
    ("banque_de_france", "2012-06-01", False, 0),
    # La SEITA : quinze ans pour partir avant l'âge, rien à qui l'atteint en
    # fonctions (articles 112 et 110 du décret n° 62-766).
    ("seita", "1990-01-01", False, 15),
    ("seita", "1990-01-01", True, 0),
    # La pension spéciale des marins ne demande aucune durée.
    ("marins", "2020-01-01", False, 0),
])
def test_la_table_porte_la_duree_de_chaque_texte(simulateur, regime, radiation,
                                                  en_fonctions, annees):
    table = simulateur.scenario_actuel.services_ouvrant_pension
    exigees, _ = table.annees(regime, radiation, en_fonctions)
    assert exigees == annees


def test_un_regime_absent_de_la_table_n_y_est_pas_invente(simulateur):
    """Le port de Strasbourg n'est pas dans l'index : la table se tait, et le
    moteur présume la pension possible au niveau ``estimee``."""
    table = simulateur.scenario_actuel.services_ouvrant_pension
    assert table.annees("port_strasbourg", "2020-01-01", False) is None
    # La ligne tirée d'une fiche du COR et d'une réponse ministérielle, non d'un texte lu, le dit.
    assert table.annees("sncf", "2000-01-01", False)[1] == Fiabilite.MOYENNE


def test_les_quinze_ans_de_la_ratp_sont_dans_son_reglement(simulateur):
    """« Par dérogation, cette durée est de quinze ans pour les assurés ayant quitté le service de
    la régie avant le 1er juillet 2008 » (décret n° 2008-637, article 6, I ; article 51, VI,
    jusqu'au 1er septembre 2023)."""
    table = simulateur.scenario_actuel.services_ouvrant_pension
    assert table.annees("ratp", "2008-06-01", False) == (15, Fiabilite.HAUTE)


# -- le régime spécial d'abord ------------------------------------------------

def test_la_fonctionnaire_passee_au_prive_garde_sa_bonification(simulateur):
    """Vingt-huit ans à l'État, puis le privé jusqu'à soixante-quatre ans : la
    bonification de l'État, quatre trimestres par enfant né avant 2004, et non
    les huit de la MDA du régime général, que le modèle lui servait. Moins
    favorable, et c'est le droit : l'agent ne peut pas y renoncer."""
    carriere = _carriere(simulateur, 1962, [("fonctionnaire_etat", 22),
                                            ("salarie_prive_non_cadre", 50)], 64)
    actuel = simulateur.scenario_actuel
    majoration = compter.majoration_pour_enfants(
        actuel, carriere, _regimes(simulateur, carriere), carriere.annee_liquidation)
    assert (_seul(majoration.regimes), _seul(majoration.dispositifs)) == ("fonction_publique_etat",
                                                          "bonifications")
    assert (majoration.trimestres, majoration.services) == (8, 8)
    # Le régime général en aurait accordé deux fois plus.
    mda = actuel.majorations_enfants.par_enfant("mda", "F", "1992-01-01", "2026-01-01",
                                                 ["1992-01-01", "1992-01-01"])
    assert mda.trimestres * 2 == 16 > majoration.trimestres
    resultat = actuel.calculer(carriere)
    assert _pension(resultat, "fonction_publique_etat").detail.endswith("× 120/169")
    assert _pension(resultat, "regime_general").detail.endswith("× 56/169")


def test_deux_ans_de_services_suffisent_depuis_2011(simulateur):
    """Deux années à l'État, de 2010 à 2011, radiée au 1er janvier 2012 : R. 4-1
    lui ouvre une pension, et c'est donc l'État qui accorde."""
    majoration = _majoration(simulateur, 1962, [
        ("salarie_prive_non_cadre", 22), ("fonctionnaire_etat", 48),
        ("salarie_prive_non_cadre", 50)], 64)
    assert _seul(majoration.regimes) == "fonction_publique_etat"


@pytest.mark.parametrize("metiers", [
    # Une année à l'État en 2010 : moins des deux ans de R. 4-1.
    [("salarie_prive_non_cadre", 22), ("fonctionnaire_etat", 48),
     ("salarie_prive_non_cadre", 49)],
    # Treize ans, radiée au 1er janvier 2009 : moins des quinze ans de L. 4.
    [("salarie_prive_non_cadre", 22), ("fonctionnaire_etat", 34),
     ("salarie_prive_non_cadre", 47)],
])
def test_sans_la_duree_le_regime_general_accorde(simulateur, metiers):
    """Le régime spécial qui ne peut pas pensionner rétablit l'agent au régime
    général : c'est lui qui accorde, et ses huit trimestres par enfant."""
    majoration = _majoration(simulateur, 1962, metiers, 64)
    assert (_seul(majoration.regimes), _seul(majoration.dispositifs)) == ("regime_general", "mda")
    assert majoration.trimestres == 16


def test_la_sncf_quittee_avant_juillet_2008_sans_quinze_ans(simulateur):
    """Treize ans à la SNCF, partie en 1997 : le règlement d'alors exigeait
    quinze ans, et c'est le régime général qui accorde. La même agente partie
    en 2015 après cinq ans a sa pension proportionnelle (article 3 du décret
    n° 2008-639) : la SNCF accorde."""
    avant = _majoration(simulateur, 1962, [("agent_sncf", 22),
                                           ("salarie_prive_non_cadre", 35)], 64)
    assert _seul(avant.regimes) == "regime_general"
    # La ligne d'avant 2008 vient de la fiche du COR : le résultat le dit.
    assert avant.fiabilite == Fiabilite.MOYENNE
    # Deux enfants nés à la SNCF : seuls ceux-là y ouvrent un droit (article
    # 13 III), et c'est elle qui accorde.
    apres = _majoration(simulateur, 1970, [
        ("salarie_prive_non_cadre", 22), ("agent_sncf", 40),
        ("salarie_prive_non_cadre", 45)], 64, naissances=("2011-03-01", "2013-06-01"))
    assert (_seul(apres.regimes), _seul(apres.dispositifs)) == ("sncf", "enfants_sncf")


def test_la_sncf_n_accorde_que_deux_trimestres_de_duree(simulateur):
    """Décret n° 2008-639, article 13 III : deux trimestres de durée par enfant
    à la femme qui a accouché après son recrutement, et rien aux services —
    l'article 9 ne connaît que la conduite et les bénéfices de campagne. Le
    modèle lui prêtait la bonification de la fonction publique : quatre
    trimestres de services par enfant né avant 2004. L'enfant né avant le
    recrutement n'ouvre rien à la SNCF : le régime général l'accorde."""
    metiers = [("salarie_prive_non_cadre", 22), ("agent_sncf", 25)]
    majoration = _majoration(simulateur, 1975, metiers, 64,
                             naissances=("2002-03-01", "2005-06-01"))
    assert (_seul(majoration.regimes), _seul(majoration.dispositifs)) == ("sncf", "enfants_sncf")
    assert (majoration.trimestres, majoration.services) == (4, 0)
    avant = _majoration(simulateur, 1975, metiers, 64, naissances=("1999-03-01", "2005-06-01"))
    assert sorted(avant.regimes) == ["regime_general", "sncf"]
    # Les huit trimestres du régime général comptent aussi dans sa durée, qui
    # le proratise ; les deux de la SNCF, dans la durée d'assurance seule.
    assert (avant.trimestres, avant.services) == (8 + 2, 8)


def test_la_ratp_coupe_au_1er_juillet_2008_et_compte_le_rang(simulateur):
    """Décret n° 2008-637 : une année de bonification, en services, pour
    l'enfant né avant le 1er juillet 2008 (article 20, 3°) ; pour les enfants
    nés depuis, deux trimestres de durée pour le premier de la fratrie et
    quatre pour les suivants (article 24 III ; COR, 19 octobre 2023, document
    n° 2, note 15). Le modèle coupait au 1er janvier 2004, à deux trimestres
    par enfant."""
    metiers = [("salarie_prive_non_cadre", 22), ("agent_ratp", 25)]
    trois = _majoration(simulateur, 1975, metiers, 64, enfants=3,
                        naissances=("2005-03-01", "2009-06-01", "2012-01-01"))
    assert (_seul(trois.regimes), _seul(trois.dispositifs)) == ("ratp", "enfants_ratp")
    # Quatre trimestres de services pour l'aîné, né avant juillet 2008 ; quatre
    # de durée pour chacun des deux suivants, qui ne sont pas les premiers.
    assert (trois.trimestres, trois.services) == (4 + 4 + 4, 4)
    deux = _majoration(simulateur, 1975, metiers, 64,
                       naissances=("2009-06-01", "2012-01-01"))
    assert (deux.trimestres, deux.services) == (2 + 4, 0)


def test_les_ieg_doublent_le_second_de_deux(simulateur):
    """Annexe 3 au statut national des IEG : un an de services par enfant né
    avant le 1er juillet 2008, doublé pour le second d'une fratrie de deux
    (article 12) ; pour les enfants nés depuis, deux trimestres de durée pour
    le premier de la fratrie et quatre pour les autres (article 14), la
    fratrie comptant tous les enfants. Le modèle leur prêtait la coupure de
    2004 de la fonction publique."""
    metiers = [("salarie_prive_non_cadre", 22), ("agent_ieg", 25)]
    deux = _majoration(simulateur, 1975, metiers, 64,
                       naissances=("2002-03-01", "2005-06-01"))
    assert (_seul(deux.regimes), _seul(deux.dispositifs)) == ("ieg", "enfants_ieg")
    assert (deux.trimestres, deux.services) == (4 + 8, 4 + 8)
    # Trois enfants : plus de doublement ; le troisième, né après juillet
    # 2008, n'est pas le premier de la fratrie.
    trois = _majoration(simulateur, 1975, metiers, 64, enfants=3,
                        naissances=("2002-03-01", "2005-06-01", "2010-01-01"))
    assert (trois.trimestres, trois.services) == (4 + 4 + 4, 4 + 4)
    seul = _majoration(simulateur, 1975, metiers, 64, enfants=1,
                       naissances=("2010-01-01",))
    assert (seul.trimestres, seul.services) == (2, 0)


def test_les_ieg_avant_1981_s_en_tiennent_au_texte_de_1946(simulateur):
    """Annexe 3 de 1946, article 3, § 1 : « Les agents mères de famille ayant
    eu trois enfants bénéficieront d'une bonification d'âge et de service
    d'une année par enfant. » La mère de deux enfants partie en 1978 n'en a
    pas ; celle de trois a un an pour chacun, sans doublement, venu en 1981."""
    metiers = [("salarie_prive_non_cadre", 20), ("agent_ieg", 25)]
    deux = _majoration(simulateur, 1918, metiers, 60,
                       naissances=("1945-03-01", "1948-06-01"))
    assert deux is None or "enfants_ieg" not in deux.dispositifs
    trois = _majoration(simulateur, 1918, metiers, 60, enfants=3,
                        naissances=("1945-03-01", "1948-06-01", "1950-01-01"))
    assert (_seul(trois.dispositifs), trois.trimestres, trois.services) == (
        "enfants_ieg", 4 + 4 + 4, 4 + 4 + 4)


def test_les_ieg_de_1981_a_2008_l_enfant_ne_avant_la_cessation(simulateur):
    """Circulaire PERS N. 81-35 du 27 octobre 1981, note 57 du statut annoté
    (mise à jour du 9 juin 2007) : « Bonification d'une année pour chaque
    enfant né avant la cessation d'activité (N. 81-35 du 27 octobre 1981 :
    trois ans pour deux enfants). » Partie des IEG en 1983, la mère d'un
    enfant né en 1986 n'a de bonification que pour l'aîné."""
    metiers = [("salarie_prive_non_cadre", 20), ("agent_ieg", 22),
               ("salarie_prive_non_cadre", 38)]
    deux = _majoration(simulateur, 1945, metiers, 60,
                       naissances=("1970-03-01", "1986-06-01"))
    aine, cadet = deux.enfants
    assert (aine.regime, aine.version, aine.trimestres) == ("ieg", "circulaire_de_1981", 4)
    assert (cadet.regime, cadet.trimestres) == ("regime_general", 8)
    # Le cadet, né après le départ, relève du régime général : ses huit
    # trimestres sont ceux de L. 351-4, non de la circulaire.
    # Partie en 1983, juste après la circulaire, la mère de deux enfants a
    # déjà ses trois ans.
    en_1983 = _majoration(simulateur, 1923, metiers[:2], 60,
                          naissances=("1950-03-01", "1955-06-01"))
    assert (_seul(en_1983.dispositifs), en_1983.trimestres, en_1983.services) == (
        "enfants_ieg", 4 + 8, 4 + 8)
    restee = _majoration(simulateur, 1945, metiers[:2], 60,
                         naissances=("1970-03-01", "1975-06-01"))
    assert (restee.trimestres, restee.services) == (4 + 8, 4 + 8)


def test_la_crpcen_coupe_au_1er_juillet_2006(simulateur):
    """Décret n° 90-1215, article 92 : quatre trimestres au taux par enfant né
    avant le 1er juillet 2006, aux conditions de L. 12 b (I) ; pour les enfants
    nés depuis, à la femme qui a accouché pendant son affiliation, deux
    trimestres pour le premier enfant et quatre pour les suivants, pour la
    seule décote (III). La caisse ne déclarait aucun trimestre pour enfants."""
    metiers = [("salarie_prive_non_cadre", 22), ("clerc_de_notaire", 25)]
    avant = _majoration(simulateur, 1975, metiers, 64,
                        naissances=("2002-03-01", "2005-06-01"))
    assert (_seul(avant.regimes), _seul(avant.dispositifs)) == ("crpcen", "enfants_crpcen")
    assert (avant.trimestres, avant.services) == (8, 8)
    deux = _majoration(simulateur, 1975, metiers, 64,
                       naissances=("2002-03-01", "2008-06-01"))
    assert (deux.trimestres, deux.services) == (4 + 4, 4)
    seul = _majoration(simulateur, 1975, metiers, 64, enfants=1,
                       naissances=("2008-06-01",))
    assert (seul.trimestres, seul.services) == (2, 0)


def test_la_comedie_francaise_coupe_au_1er_juillet_2008(simulateur):
    """Décret n° 68-960, article 11 bis (LEGIARTI000024579841) : une « bonification
    de services liquidables » d'un an pour chaque enfant né avant le 1er juillet 2008,
    après « un congé de maternité » du code du travail (I) ; pour les enfants nés
    depuis, « une majoration de durée d'assurance de deux trimestres » (III), que la
    décote et la surcote sont seules à compter (V). Le modèle lui prêtait la règle de
    l'État : la coupure de 2004, et depuis septembre 2026 un trimestre de services par
    enfant né après elle."""
    metiers = [("salarie_prive_non_cadre", 22), ("personnel_comedie_francaise", 25)]
    deux = _majoration(simulateur, 1975, metiers, 64,
                       naissances=("2005-03-01", "2009-06-01"))
    assert (_seul(deux.regimes), _seul(deux.dispositifs)) == (
        "comedie_francaise", "enfants_comedie_francaise")
    assert [(e.trimestres, e.services) for e in deux.enfants] == [(4, 4), (2, 0)]
    # Le congé de maternité du code du travail est aussi celui d'un premier
    # employeur : l'enfant né en 1999, avant l'engagement de 2000, a son année.
    avant = _majoration(simulateur, 1975, metiers, 64, naissances=("1999-03-01", "2008-06-30"))
    assert _seul(avant.regimes) == "comedie_francaise"
    assert (avant.trimestres, avant.services) == (8, 8)
    # La majoration, elle, va à celles « qui ont accouché postérieurement à leur
    # affiliation » : engagée en 2010, la mère d'un enfant de 2009 l'a du privé.
    tard = _majoration(simulateur, 1975, [
        ("salarie_prive_non_cadre", 22), ("personnel_comedie_francaise", 35)], 64,
        enfants=1, naissances=("2009-06-01",))
    assert _seul(tard.regimes) == "regime_general"


def test_la_comedie_francaise_d_avant_juillet_2008_suit_l_etat(simulateur):
    """« De même, les femmes tributaires bénéficient des bonifications accordées aux
    femmes fonctionnaires pour leurs enfants » (décret n° 68-960, article 11,
    LEGIARTI000006765441, jusqu'au 1er juillet 2008)."""
    majoration = _majoration(simulateur, 1945, [("personnel_comedie_francaise", 22)], 60)
    assert (_seul(majoration.regimes), _seul(majoration.dispositifs)) == (
        "comedie_francaise", "bonifications")
    assert (majoration.trimestres, majoration.services) == (8, 8)


def test_l_article_11_bis_vaut_des_sa_publication(simulateur):
    """Le décret n° 2008-239 attend le 1er juillet 2008, « à l'exception des 7° et 13° de
    l'article 1er qui entrent en vigueur immédiatement » (son article 2, au JO du 9 mars
    2008) ; le 7° est l'article 11 bis. Partie en avril 2008, la mère d'un enfant né avant
    son engagement a déjà sa bonification ; partie en mars, elle a celle de l'État, qui la
    réserve depuis 2004 aux enfants nés en service."""
    def part(mois: int):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1948, mois_naissance=mois, jour_naissance=1, sexe="F",
            metiers=[Metier("salarie_prive_non_cadre", 20), Metier("personnel_comedie_francaise", 30)],
            age_liquidation=60, macro=simulateur.macro, nombre_enfants=1,
            naissances_enfants=("1975-03-01",))
        return _seul(compter.majoration_pour_enfants(
            simulateur.scenario_actuel, carriere, _regimes(simulateur, carriere),
            carriere.annee_liquidation).enfants)
    assert (part(3).regime, part(4).regime) == ("regime_general", "comedie_francaise")
    assert (part(4).trimestres, part(4).services) == (4, 4)


def test_la_banque_de_france_coupe_au_1er_avril_2007(simulateur):
    """Règlement annexé au décret n° 2007-262 : « une bonification de service d'un an
    pour chacun de leurs enfants nés antérieurement au 1er avril 2007 », à qui a
    « interrompu [son] activité à la Banque de France » (article 12) ; pour les enfants
    nés depuis, « une majoration de durée d'assurance fixée à deux trimestres »
    (article 16). Le modèle lui prêtait la coupure de 2004 de l'État, et depuis
    septembre 2026 un trimestre de services par enfant né après elle."""
    metiers = [("salarie_prive_non_cadre", 22), ("agent_banque_de_france", 25)]
    deux = _majoration(simulateur, 1975, metiers, 64,
                       naissances=("2007-03-31", "2007-04-01"))
    assert (_seul(deux.regimes), _seul(deux.dispositifs)) == (
        "banque_de_france", "enfants_banque_de_france")
    assert [(e.trimestres, e.services) for e in deux.enfants] == [(4, 4), (2, 0)]
    # Né en 1999, avant le recrutement de 2000, l'aîné n'a pas interrompu une
    # activité « à la Banque de France » : ses trimestres sont ceux du privé.
    avant = _majoration(simulateur, 1975, metiers, 64, naissances=("1999-03-01", "2005-06-01"))
    aine, cadet = avant.enfants
    assert (aine.regime, aine.trimestres) == ("regime_general", 8)
    assert (cadet.regime, cadet.trimestres, cadet.services) == ("banque_de_france", 4, 4)


@pytest.mark.parametrize("statut, naissance, debut, depart, naissances, liquides", [
    # CRPCEN, départ en 1991 : « une majoration de leur durée d'assurance d'une
    # année pour chacun de leurs enfants » (décret n° 90-1215, article 92).
    ("clerc_de_notaire", 1934, 22, 57, ("1960-03-01", "1963-06-01"), "148/150"),
    # Départ en 2007 : un an pour l'enfant né avant le 1er juillet 2006 (I),
    # « deux trimestres » pour celui né depuis (III).
    ("clerc_de_notaire", 1946, 30, 61, ("1970-03-01", "2006-09-01"), "130/150"),
    # État, départ en 2010 : « une bonification fixée à un an, qui s'ajoute aux
    # services effectifs », par enfant né avant 2004 (L. 12, b).
    ("fonctionnaire_etat", 1948, 30, 62, ("1979-03-01", "1982-06-01"), "136/160"),
    # IEG, départ en 2009 : « un an pour chacun des enfants », « doublée pour le
    # second enfant » d'une fratrie de deux (annexe 3, article 12) ; et le sixième
    # de dix-sept ans de services actifs (article 2), trente-quatre mois : avec les
    # 301 mois servis et les 36 des enfants, 371, soit 124 trimestres. Son droit s'est ouvert à
    # cinquante-deux ans, en 2006 : 150 (`test_depart_des_parents_ieg`).
    ("agent_ieg", 1954, 30, 55, ("1985-03-01", "1988-06-01"), "124/150"),
    # RATP, départ en 2007 : « une bonification d'une année » (décret
    # n° 2008-637, article 20, 3°), que la fiche présume servie avant lui.
    ("agent_ratp_sedentaire", 1947, 30, 60, ("1978-03-01", "1981-06-01"), "128/150"),
    # SNCF, départ en 2007 : la majoration naît le 1er juillet 2008 (décret
    # n° 2008-47) ; avant lui, la fiche présume que rien n'était accordé.
    ("agent_sncf", 1943, 30, 64, ("1974-03-01", "1977-06-01"), "136/150"),
])
def test_les_trimestres_des_enfants_entrent_dans_la_pension_de_leur_epoque(
        simulateur, statut, naissance, debut, depart, naissances, liquides):
    """Une mère de deux enfants, tous nés en service : ses années de services,
    de son entrée à son départ, et ce que le texte de son départ y ajoute, sur la
    durée de l'époque (action 194, les règles que rien ne gardait)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(statut, float(debut), 1.0)],
        age_liquidation=float(depart), macro=simulateur.macro, mois_naissance=1,
        jour_naissance=15, nombre_enfants=2, naissances_enfants=naissances)
    pension = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime[0]
    assert f"× taux 75.000% × {liquides}" in pension.detail


@pytest.mark.parametrize("fin_seita, regime", [(60, "seita"), (58, "regime_general")])
def test_la_seita_ne_demande_rien_a_qui_part_en_fonctions(simulateur, fin_seita, regime):
    """Douze ans à la SEITA jusqu'à soixante ans : l'article 110 ouvre la
    pension sans durée. Partie à cinquante-huit ans après dix ans, il lui en
    fallait quinze (article 112)."""
    metiers = [("salarie_prive_non_cadre", 22), ("agent_seita", 48)]
    if fin_seita < 60:
        metiers.append(("salarie_prive_non_cadre", fin_seita))
    assert _seul(_majoration(simulateur, 1930, metiers, 60).regimes) == regime


def test_entre_deux_regimes_speciaux_le_dernier_servi(simulateur):
    majoration = _majoration(simulateur, 1962, [
        ("fonctionnaire_territorial_hospitalier", 22), ("fonctionnaire_etat", 40)], 64)
    assert _seul(majoration.regimes) == "fonction_publique_etat"


# -- le droit ouvert ----------------------------------------------------------

def test_l_enfant_ne_depuis_2004_avant_le_recrutement(simulateur):
    """Recrutée à quarante ans, en 2020, mère d'enfants que le modèle fait
    naître en 2010 : L. 12 bis ne sert que les femmes « ayant accouché
    postérieurement à leur recrutement ». Le droit est fermé à l'État, et le
    régime général accorde — au niveau ``moyenne``, puisque tout se joue sur la
    date de naissance que le modèle prête aux enfants."""
    majoration = _majoration(simulateur, 1980, [("salarie_prive_non_cadre", 22),
                                                ("fonctionnaire_etat", 40)], 64)
    assert (_seul(majoration.regimes), majoration.trimestres) == ("regime_general", 16)
    assert majoration.fiabilite == Fiabilite.MOYENNE


@pytest.mark.parametrize("naissance, liquidation, regime", [
    # Jusqu'en 2003, la bonification vaut pour chacun des enfants.
    (1940, 62, "fonction_publique_etat"),
    # De 2004 à 2010, R. 13 n'admet que les congés du statut : l'enfant né en
    # 1975, avant le recrutement de 1980, n'ouvre rien.
    (1945, 62, "regime_general"),
    # Depuis 2011, le congé de maternité du code de la sécurité sociale
    # suffit : le même enfant ouvre la bonification.
    (1945, 66, "fonction_publique_etat"),
])
def test_l_enfant_ne_avant_2004_selon_la_version_de_r13(simulateur, naissance,
                                                        liquidation, regime):
    majoration = _majoration(simulateur, naissance, [
        ("salarie_prive_non_cadre", 22), ("fonctionnaire_etat", 35)], liquidation)
    assert _seul(majoration.regimes) == regime


def test_l_enfant_ne_apres_la_radiation(simulateur):
    """Un an à l'État à vingt-deux ans, des enfants à trente : nés après la
    radiation, ils n'ouvrent pas la bonification (juris-cnracl)."""
    carriere = _carriere(simulateur, 1962, [("fonctionnaire_etat", 22),
                                            ("salarie_prive_non_cadre", 23)], 64)
    actuel = simulateur.scenario_actuel
    periode = simulateur.catalogue["fonction_publique_etat"].a_la_date(date_d_effet(carriere))
    pension, ouvert, _ = compter.droit_regime_special(
        actuel, periode, carriere, 2026, "ne_avant_radiation", 1992)
    assert not ouvert and not pension


# -- les régimes alignés ------------------------------------------------------

def test_le_regime_general_passe_avant_le_regime_des_artisans(simulateur):
    """Vingt-huit ans d'artisanat, douze de salariat, liquidés en 2012 — avant
    la liquidation unique, qui ne vaut qu'à partir de la génération 1953 :
    R. 173-15 donne la majoration au régime général, là où le modèle la
    donnait au régime qui comptait le plus de trimestres."""
    majoration = _majoration(simulateur, 1950, [("artisan", 22),
                                                ("salarie_prive_non_cadre", 50)], 62)
    assert _seul(majoration.regimes) == "regime_general"


def test_sans_regime_general_le_regime_de_la_derniere_affiliation(simulateur):
    majoration = _majoration(simulateur, 1950, [("salarie_agricole", 22),
                                                ("artisan", 40)], 62)
    assert _seul(majoration.regimes) == "rsi"


def test_une_carriere_d_un_seul_regime_ne_bouge_pas(simulateur):
    """Le cas ordinaire : une fonctionnaire de toute une carrière, une salariée
    du privé. Rien ne change pour elles."""
    fonctionnaire = _majoration(simulateur, 1962, [("fonctionnaire_etat", 22)], 64)
    assert (_seul(fonctionnaire.regimes), fonctionnaire.trimestres) == ("fonction_publique_etat", 8)
    salariee = _majoration(simulateur, 1962, [("salarie_prive_non_cadre", 22)], 64)
    assert (_seul(salariee.regimes), salariee.trimestres) == ("regime_general", 16)


# -- chaque enfant compte à sa date -------------------------------------------
#
# Le domaine « les dates des enfants » (docs/architecture.md, § 11) : la
# priorité se lit enfant par enfant. Le régime général est compétent « si un ou
# plusieurs enfants n'ouvrent pas droit à majoration » dans le régime spécial
# (circulaire Cnav 2017-01, fiches n° 6.2a et 6.2b, point 3 « Compétence »).

def test_l_enfant_ne_avant_le_recrutement_compte_au_regime_general(simulateur):
    """Salariée à vingt-deux ans, fonctionnaire à trente, en 2010 : l'enfant
    né en 2006 précède son recrutement, et L. 12 bis ne va qu'à la femme qui a
    accouché après ; le régime général lui sert ses huit trimestres. L'enfant
    né en 2012 ouvre la majoration de l'État : deux trimestres, dont un de
    services depuis le b ter."""
    majoration = _majoration(simulateur, 1980, [("salarie_prive_non_cadre", 22),
                                                ("fonctionnaire_etat", 30)], 64,
                             naissances=("2006", "2012"))
    assert [(e.enfant, e.regime, e.version, e.trimestres, e.services)
            for e in majoration.enfants] == [
        ("enfant_1", "regime_general", "mda_2010_nes_avant", 8, 8),
        ("enfant_2", "fonction_publique_etat", "l12bter", 2, 1)]
    assert majoration.par_regime() == {"regime_general": (8, 8),
                                       "fonction_publique_etat": (2, 1)}
    assert majoration.dispositifs == ["mda", "bonifications"]


def test_deux_enfants_de_part_et_d_autre_de_2004(simulateur):
    """Une fonctionnaire de toute une carrière : l'enfant né en 1999 reçoit la
    bonification de L. 12 b, un an en services ; celui né en 2006, la
    majoration de L. 12 bis. La présomption, qui les faisait naître la même
    année, ne savait servir que l'une ou l'autre aux deux."""
    majoration = _majoration(simulateur, 1970, [("fonctionnaire_etat", 22)], 64,
                             naissances=("1999-05", "2006-02"))
    assert [(e.version, e.trimestres, e.services) for e in majoration.enfants] == [
        ("l12b_2011", 4, 4), ("l12bter", 2, 1)]
    assert (majoration.trimestres, majoration.services) == (6, 5)


def test_un_enfant_ne_apres_la_date_d_effet_n_ouvre_rien(simulateur):
    """Le vocabulaire tient pour impossible un enfant né après la date d'effet
    de la pension (§ 4.2) : le moteur ne lui compte rien, et compte les
    autres. La date d'effet est prise en 2011, où aucune version n'exige plus
    un âge de l'enfant : de 1972 à 2003, l'enfant d'un an n'aurait rien ouvert
    pour une autre raison, n'ayant pas été élevé neuf ans."""
    carriere = _carriere(simulateur, 1962, [("salarie_prive_non_cadre", 22)], 64,
                         naissances=("1990", "2012"))
    avant = compter.majoration_pour_enfants(
        simulateur.scenario_actuel, carriere, _regimes(simulateur, carriere),
        carriere.annee_liquidation)
    apres = compter.majoration_pour_enfants(
        simulateur.scenario_actuel, carriere, _regimes(simulateur, carriere), 2011)
    assert [e.enfant for e in avant.enfants] == ["enfant_1", "enfant_2"]
    assert [e.enfant for e in apres.enfants] == ["enfant_1"]


def test_l_enfant_ne_apres_la_pension_speciale_va_au_regime_general(simulateur):
    """« Si les droits à pension statutaire ont été liquidés avant la naissance d'un ou plusieurs
    enfants, il est fait application des règles de priorité prévues aux premier et deuxième
    alinéas » (R. 173-15), et le régime général passe le premier. Pensionnée par l'armée en 2014,
    après dix-neuf ans, puis salariée vingt-cinq ans, mère en 2016 : elle a bien accouché après
    son recrutement (L. 12 bis), mais ses cent trimestres de salariée en font 108."""
    carriere = _carriere(simulateur, 1975, [("militaire", 20), ("salarie_prive_non_cadre", 39)],
                         64, enfants=1, naissances=("2016-06",))
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert "× 108/172" in _pension(resultat, "regime_general").detail


def test_l_enfant_que_la_premiere_pension_a_compte_n_est_pas_compte_deux_fois(simulateur):
    """Contractuelle trois ans, puis policière vingt-cinq, mère en 1968 : sa pension de l'État, en
    1997, compte tout enfant, même né avant le recrutement (L. 12, b), quatre trimestres. Les
    règles de 2004, qui l'écarteraient, ne défont pas cette pension : le régime général, en 2005,
    n'a que ses douze trimestres de contractuelle, et non vingt."""
    carriere = _carriere(simulateur, 1945, [
        ("contractuel_public", 24), ("fonctionnaire_etat_super_actif", 27)],
        52, enfants=1, naissances=("1968-06",))
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert "× 12/154" in _pension(resultat, "regime_general").detail


def test_la_liquidation_nomme_les_deux_regimes(simulateur):
    """L'avantage que la cascade mesure dit les deux dispositifs et les deux
    régimes, quand les enfants en relèvent de deux."""
    carriere = _carriere(simulateur, 1980, [("salarie_prive_non_cadre", 22),
                                            ("fonctionnaire_etat", 30)], 64,
                         naissances=("2006", "2012"))
    resultat = simulateur.scenario_actuel.calculer(carriere)
    avantage = next(a for a in resultat.avantages_appliques
                    if a.code == "majoration_duree_assurance")
    assert avantage.libelle == ("Majoration de durée d'assurance et bonification "
                                "pour enfants")
    assert avantage.detail.endswith("au titre des régimes « regime_general » et "
                                    "« fonction_publique_etat »")


def test_une_condition_inconnue_arrete_le_moteur():
    """Une version qui pose à l'enfant une condition que le moteur ne connaît
    pas l'arrête, plutôt que de la traiter en silence comme une autre (§ 6.7)."""
    assert compter.bonification_ouverte("tout_enfant", 1990, 2000, 2010)
    with pytest.raises(ValueError, match="condition inconnue"):
        compter.bonification_ouverte("ne_un_dimanche", 1990, 2000, 2010)
