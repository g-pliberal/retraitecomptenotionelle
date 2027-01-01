"""Ce que la CNAVPL, la CAVAMAC, la CAVEC et la Cipav servent, lu au texte.

La passe du 23 septembre 2026 sur les dernières sections libérales (action 89)
a lu les pages et le guide de la CNAVPL, les statuts de la CAVAMAC de 2011 et
de 2023 et ceux de la CAVEC depuis 2008 au Journal officiel, et le décret
n° 2026-418 dans ses articles des trois sections. Ce fichier tient ce qu'elle
a corrigé.

**Deux complémentaires minoraient comme le régime de base, et ne le font pas.**
La CAVAMAC compte les années qui séparent de son taux plein — 5 % par tranche
de douze mois jusqu'en 2023, 1,25 % par trimestre manquant jusqu'à 67 ans
depuis 2024 —, la CAVEC les trimestres qui séparent de 65 ans ; la durée
d'assurance n'y ouvre rien. Les fiches laissaient la durée annuler la
minoration : un agent général ou un expert-comptable parti à l'âge légal avec
sa durée ne perdait rien, quand ses statuts lui retirent 15 % ou davantage.

**Trois enfants majorent de 10 %** la complémentaire de la CAVAMAC depuis ses
statuts de 2011, celle de la Cipav depuis 2000 au moins, celle de la CAVEC
depuis l'arrêté du 4 juillet 2025. Aucune fiche ne la portait.

**La CNAVPL rend aux mères la majoration de durée d'assurance** depuis le
1er avril 2010 (L. 643-1-1). Le moteur ne la cherchait que dans les régimes en
annuités ; une libérale qui n'avait cotisé qu'à sa section n'en recevait rien.

**Sa valeur de service est celle qu'elle publie**, datée depuis 2004, et non
la valeur de 2021 déflatée vers le passé.
"""

from __future__ import annotations

import re

import pytest

from outils_pont import dates_et_motifs

from retraite_notionnelle.types_du_pont.carriere import LigneRelevee, Metier

from facade import (Carriere, Simulateur, acquerir, commun, completer, compter, coordonner,
                    liquider, releve)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _calculer(simulateur: Simulateur, affiliation: str, naissance: int,
              liquidation: float, debut: float = 21.0, sexe: str = "H",
              enfants: int = 0, interruptions: dict[int, str] | None = None):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance,
        sexe=sexe,
        metiers=[Metier(affiliation=affiliation, age_debut=debut,
                        niveau_salaire=1.0)],
        age_liquidation=liquidation,
        macro=simulateur.macro,
        nombre_enfants=enfants,
        interruptions=interruptions,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return resultat, {p.regime: p for p in resultat.pensions_par_regime}


def _coefficient(detail: str) -> float:
    """Le coefficient écrit dans le détail d'une pension en points, 1 sans."""
    for marque in ("coefficient d'anticipation ", "coefficient de majoration "):
        if marque in detail:
            return float(detail.split(marque)[1].split()[0])
    return 1.0


def _majoration(resultat, regime: str) -> float:
    """La majoration pour enfants que le scénario 1 sert à ce régime."""
    for avantage in resultat.avantages_appliques:
        if avantage.code == "majoration_enfants":
            return dict(avantage.par_regime).get(regime, 0.0)
    return 0.0


# -- la CAVAMAC ----------------------------------------------------------------


@pytest.mark.parametrize("naissance,liquidation,coefficient", [
    # Avant les statuts de 2011, le coefficient de l'âge atteint
    # (CAVAMAC_AVANT_JUILLET_2011, plus bas).
    (1945, 64.0, 0.93),
    (1945, 63.25, 0.87),
    # La génération 1925 n'est pas dans la table du 1° de L. 351-8 : la fiche
    # lui donne 65 ans, et non les 67 ans d'aujourd'hui.
    (1925, 64.0, 0.93),
    # Statuts de 2011 : taux plein à l'âge légal augmenté de cinq ans, 5 % par
    # tranche de douze mois d'anticipation, l'année entamée comptant entière.
    # 2019 : taux plein à 67 ans pour la génération 1955, trois années.
    (1955, 64.0, 0.85),
    (1955, 64.25, 0.85),
    # Depuis 2024 : 1,25 % par trimestre manquant jusqu'à 67 ans.
    (1964, 63.0, 0.80),
    (1975, 64.0, 0.85),
    (1975, 67.0, 1.0),
])
def test_la_cavamac_minore_par_l_age_seul(simulateur, naissance, liquidation,
                                          coefficient):
    """Carrière commencée à 21 ans : la durée est réunie partout, et c'est le
    cas où la fiche ne minorait rien."""
    resultat, pensions = _calculer(simulateur, "agent_general_assurance",
                                   naissance, liquidation)
    assert resultat.liquidation_ouverte
    assert _coefficient(pensions["cavamac_complementaire"].detail) == pytest.approx(
        coefficient)


#: Âge au départ : le coefficient de la CAVAMAC avant ses statuts de 2011, tel
#: que la CNAVPL l'a remis au Conseil d'orientation des retraites le 30 mars
#: 2009 (« L'assurance vieillesse des professions libérales », séance du 8 avril
#: 2009, document n° 11). Annexe 4, page 34, « Agents généraux d'assurance » :
#: taux plein à « 65 ans » ; « 60 ans avec coefficient de minoration, de 0,72 à
#: 60 ans à 0,93 à 64 ans ». Annexe 5, page 35 : « Au-delà de 65 ans et jusqu'à
#: 69 ans 5% par an », soit 20 % à 69 ans et après, quand la ligne de la CAVEC,
#: dont les statuts écrivent 25 %, dit « jusqu'à 70 ans ». Les trois
#: coefficients que la CNAVPL tait, 0,76, 0,81 et 0,87, sont ceux de
#: retraite.com ; gestiondepatrimoine.com donne les mêmes, de 62 à 66 ans, après
#: la réforme de 2010. L'âge se compte en années révolues.
CAVAMAC_AVANT_JUILLET_2011 = {
    60.0: 0.72, 60.75: 0.72, 61.0: 0.76, 62.0: 0.81, 62.5: 0.81, 63.0: 0.87,
    64.0: 0.93, 64.75: 0.93,
    65.0: 1.0, 65.75: 1.0,
    66.0: 1.05, 66.75: 1.05, 67.0: 1.10, 68.0: 1.15, 69.0: 1.20, 70.0: 1.20,
}


@pytest.mark.parametrize("age,coefficient", sorted(CAVAMAC_AVANT_JUILLET_2011.items()))
def test_la_cavamac_d_avant_juillet_2011_suit_les_ages_de_la_cnavpl(
        simulateur, age, coefficient):
    """L'agent né en 1940 part de 2000 à 2010, sous les statuts d'avant 2011 :
    le modèle lui servait les 5 % par année des statuts de 2011, 0,75 à 60 ans
    et 0,95 à 64 ans, et rien au-delà de 65 ans."""
    resultat, pensions = _calculer(simulateur, "agent_general_assurance", 1940, age)
    assert resultat.liquidation_ouverte
    assert _coefficient(pensions["cavamac_complementaire"].detail) == pytest.approx(
        coefficient)


def test_la_cavamac_d_avant_juillet_2011_n_a_pas_de_coefficient_sous_soixante_ans(
        simulateur):
    """« 60 ans » est l'âge minimum de la pension (CNAVPL, même tableau). Le
    modèle la sert dès que la longue carrière ouvre la base, en 2005 pour
    l'agent né en 1947, à 58 ans, au travail depuis ses 14 ans : au coefficient
    de 60 ans, le premier de la table, ce que la fiche déclare."""
    resultat, pensions = _calculer(simulateur, "agent_general_assurance", 1947, 58.0,
                                   debut=14.0)
    assert resultat.liquidation_ouverte
    assert _coefficient(pensions["cavamac_complementaire"].detail) == pytest.approx(0.72)


def test_la_cavamac_majore_par_annee_pleine_et_depuis_2024_par_annee_cotisee(
        simulateur):
    # Statuts de 2011 : « pour chaque année pleine différée » au-delà du taux
    # plein, 65 ans pour la génération 1950 — deux années à 67 ans.
    _, pensions = _calculer(simulateur, "agent_general_assurance", 1950, 67.0)
    assert _coefficient(pensions["cavamac_complementaire"].detail) == pytest.approx(1.10)
    # Depuis 2024, « pour chaque année pleine COTISÉE » : deux années de
    # travail au-delà de 67 ans valent 10 %…
    _, pensions = _calculer(simulateur, "agent_general_assurance", 1960, 69.0)
    assert _coefficient(pensions["cavamac_complementaire"].detail) == pytest.approx(1.10)
    # … et deux années d'attente, rien.
    _, pensions = _calculer(simulateur, "agent_general_assurance", 1960, 69.0,
                            interruptions={2027: "sans_activite",
                                           2028: "sans_activite"})
    assert _coefficient(pensions["cavamac_complementaire"].detail) == pytest.approx(1.0)


def test_la_cavamac_majore_l_annee_differee_des_le_1er_juillet_2011(simulateur):
    """Les statuts de 2011 entrent en vigueur le 1er juillet 2011 (arrêté du
    23 juin 2011, article 2), sans disposition transitoire : « une majoration
    de 5 % du nombre de points […] pour chaque année pleine différée au-delà
    de l'âge mentionné à l'article 15 […], dans la limite maximum de 25 % »
    (article 16). L'agent né en février 1945, au taux plein à 65 ans, qui
    liquide en novembre 2011 à 66 ans et 9 mois, a différé une année pleine :
    1,05. Le modèle ne servait les statuts de 2011 qu'aux pensions de 2012
    (corrigé le 14 novembre 2026). Celui qui liquide à 71 ans change de limite
    ce jour-là : 20 % la veille (CNAVPL, mars 2009), 25 % ensuite."""
    def coefficient(age: float, naissance: int = 1945) -> tuple[tuple[int, int], float]:
        carriere = Carriere.depuis_parcours(
            annee_naissance=naissance, mois_naissance=2, jour_naissance=1, sexe="H",
            metiers=[Metier(affiliation="agent_general_assurance", age_debut=21.0,
                            niveau_salaire=1.0)],
            age_liquidation=age, macro=simulateur.macro)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        [pension] = [p for p in resultat.pensions_par_regime
                     if p.regime == "cavamac_complementaire"]
        effet = carriere.date_liquidation
        return (effet.annee, effet.mois), _coefficient(pension.detail)

    assert coefficient(66.75) == ((2011, 11), pytest.approx(1.05))
    # 66 ans et 5 mois, le 1er juillet 2011, premier jour des statuts.
    assert coefficient(66 + 5 / 12) == ((2011, 7), pytest.approx(1.05))
    # Le 1er juin 2011, dernier mois des statuts d'avant : les mêmes 5 %.
    assert coefficient(66 + 4 / 12) == ((2011, 6), pytest.approx(1.05))
    # Né en février 1940, à 71 ans et 4 mois, puis 5 mois.
    assert coefficient(71 + 4 / 12, 1940) == ((2011, 6), pytest.approx(1.20))
    assert coefficient(71 + 5 / 12, 1940) == ((2011, 7), pytest.approx(1.25))


def test_la_cavamac_majore_de_dix_pour_cent_pour_trois_enfants(simulateur):
    resultat, pensions = _calculer(simulateur, "agent_general_assurance", 1960,
                                   67.0, sexe="F", enfants=3)
    assert _majoration(resultat, "cavamac_complementaire") == pytest.approx(
        0.10 * pensions["cavamac_complementaire"].montant)
    # Avant les statuts de 2011, rien n'est lu, rien n'est servi.
    resultat, _ = _calculer(simulateur, "agent_general_assurance", 1945, 65.0,
                            sexe="F", enfants=3)
    assert _majoration(resultat, "cavamac_complementaire") == 0.0


#: (naissance, âge au départ, titre déclaré) : le coefficient que le texte en
#: vigueur oppose à la pension de la CAVAMAC. Agent général au double du salaire
#: moyen depuis ses 22 ans. Le titre ne change pas les points, et la pension est
#: leur produit par la valeur de service et par ce coefficient : le test le
#: vérifie, sans poser de montant (``_ecarts_de_la_cavamac``).
CAVAMAC_SANS_MINORATION = {
    # Avant les statuts de 2011, l'exception au taux plein à 65 ans que dit la
    # CNAVPL en mars 2009 (document cité à CAVAMAC_AVANT_JUILLET_2011, annexe 4,
    # page 34) : « 60 ans : en cas d'inaptitude, pour les anciens combattants ».
    # Né le 1er janvier 1947, pension au 1er janvier 2007, à 60 ans ; né le 1er
    # janvier 1951, au 1er janvier 2011.
    ("1947-01-01", "60", ""): 0.72,
    ("1947-01-01", "60", "inaptitude"): 1.0,
    ("1951-01-01", "60", ""): 0.72,
    ("1951-01-01", "60", "inaptitude"): 1.0,
    # L'ancien combattant, aux âges du décret n° 74-436 du 15 mai 1974, que les
    # statuts de 2011 nomment : soixante-deux ans pour trente mois de services.
    # Né le 1er janvier 1936, pension au 1er janvier 1998.
    ("1936-01-01", "62", ""): 0.81,
    ("1936-01-01", "62", "guerre=30"): 1.0,
    ("1936-01-01", "62", "guerre=29"): 0.81,
    # Statuts de 2011, article 15, en vigueur le 1er juillet 2011 : « à taux
    # plein sans application d'un coefficient de minoration au plus tôt à partir
    # de l'âge prévu à l'article L. 161-17-2 […] : a) Pour les adhérents reconnus
    # atteints d'inaptitude au travail […] ; b) Pour les anciens déportés et
    # internés ». Né le 1er janvier 1951, âge légal 60 ans, taux plein à 65 ans,
    # pension au 1er juillet 2011, à 60 ans et 6 mois, 54 mois avant : « 25 %
    # […] entre le 49e et le 60e mois » (article 16) au valide, rien à l'inapte.
    ("1951-01-01", "60.5", ""): 0.75,
    ("1951-01-01", "60.5", "inaptitude"): 1.0,
    # Né le 1er janvier 1955, âge légal 62 ans, taux plein à 67 ans, pension au
    # 1er janvier 2017, à 62 ans, 60 mois avant : 25 % au valide, rien à
    # l'inapte ni au déporté.
    ("1955-01-01", "62", ""): 0.75,
    ("1955-01-01", "62", "inaptitude"): 1.0,
    ("1955-01-01", "62", "deporte"): 1.0,
    # Article 15, c, des mêmes statuts : « les personnes, anciens prisonniers de guerre et
    # anciens combattants, visées par le décret n° 74-436 du 15 mai 1974, aux âges et
    # conditions de durée de captivité ou services fixés par ledit décret » — soixante-deux
    # ans pour trente mois, soixante-quatre pour six (LEGIARTI000006764071), sans les deux
    # ans que la Cnav ajoutait. À 64 ans, trois années avant 67 ans, 15 %.
    ("1955-01-01", "62", "guerre=30"): 1.0,
    ("1955-01-01", "62", "guerre=29"): 0.75,
    ("1955-01-01", "64", ""): 0.85,
    ("1955-01-01", "64", "guerre=8"): 1.0,
    # Né le 1er janvier 1958, inapte, pension au 1er janvier 2020, à 62 ans.
    ("1958-01-01", "62", "inaptitude"): 1.0,
    # Arrêté du 4 août 2023, annexe, 6°, b, en vigueur le 1er septembre 2023 :
    # « à partir de l'âge prévu au IV de l'article L. 643-3 et sans application
    # d'un coefficient de minoration les pensions […] des assurés mentionnés aux
    # 2° et 3° de l'article L. 643-4 », dont l'inapte, à 62 ans (D. 643-14,
    # D. 351-1-14). Né le 1er août 1961, âge légal 62 ans, pension au
    # 1er novembre 2023, à 62 ans et 3 mois, 57 mois avant 67 ans : 25 % au
    # valide, rien à l'inapte.
    ("1961-08-01", "62.25", ""): 0.75,
    ("1961-08-01", "62.25", "inaptitude"): 1.0,
    # Statuts de 2024 : « 1,25 % par trimestre manquant pour atteindre » 67 ans.
    # Né le 1er janvier 1962, pension au 1er juillet 2024, à 62 ans et 6 mois,
    # dix-huit trimestres, 22,5 % au valide ; rien à l'inapte ni au déporté
    # (L. 643-4, 2°, a et c).
    ("1962-01-01", "62.5", ""): 0.775,
    ("1962-01-01", "62.5", "inaptitude"): 1.0,
    ("1962-01-01", "62.5", "deporte"): 1.0,
    # Règlement de 2026, article 4, mot pour mot. Né le 1er janvier 1965,
    # pension au 1er octobre 2027, à 62 ans et 9 mois, l'âge de L. 161-17-2,
    # dix-sept trimestres, 21,25 % au valide ; rien à l'inapte, au déporté, ni à
    # l'ancien combattant de soixante mois (L. 643-4, 2°, d, « personnes
    # mentionnées au 5° de l'article L. 351-8 »), que D. 351-2 sert dès « l'âge
    # prévu à l'article L. 161-17-2 » ;
    # celui de douze mois attend « l'âge prévu au 1° de l'article L. 351-8
    # minoré d'un an », 66 ans.
    ("1965-01-01", "62.75", ""): 0.7875,
    ("1965-01-01", "62.75", "inaptitude"): 1.0,
    ("1965-01-01", "62.75", "deporte"): 1.0,
    ("1965-01-01", "62.75", "guerre=60"): 1.0,
    ("1965-01-01", "62.75", "guerre=12"): 0.7875,
}


def _sans_coefficient(detail: str) -> float:
    """Les points d'une pension à leur valeur de service, et les cotisations
    d'après le dernier prix publié au rendement, tels que son détail les écrit."""
    points, valeur = re.search(r"([\d,.]+) points × valeur de service ([\d.]+) €", detail).groups()
    reste = re.search(r"cotisations revalorisées ([\d,.]+) € × rendement ([\d.]+)%", detail)
    nombre = [float(x.replace(",", "")) for x in (points, valeur, *(reste.groups() if reste else ()))]
    return nombre[0] * nombre[1] + (nombre[2] * nombre[3] / 100 if reste else 0.0)


def _ecarts_de_la_cavamac(attendus: dict) -> dict:
    """Ce que les deux moteurs servent d'autre que la table : chaque cas servi
    par le portage et confronté au témoin des servis. Le coefficient est celui du
    texte, le montant le produit des points par la valeur de service et par lui,
    et deux titres d'une même date de départ ont les mêmes points."""
    from outils_pont import servi_et_fige

    requete = {
        "age_reference": "fixe_apres_bascule", "bascule": "2026",
        "conversion_acquis": "reference", "debut": "22", "emploi": "cor_2026",
        "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
        "primes": "0", "profil": "plat", "projection": "cor_reference",
        "salaire": "2", "sexe": "H", "stock": "prix", "table": "unisexe",
        "statut": "agent_general_assurance",
    }

    def titre(declare):
        if not declare:
            return {}
        nom, _, valeur = declare.partition("=")
        return {nom: valeur or "oui"}

    cas = [{"cle": "|".join(cle),
            "requete": {**requete, "naissance": cle[0], "liquidation": cle[1],
                        **titre(cle[2])}}
           for cle in attendus]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    ecarts, au_taux_plein = {}, {}
    for cle, coefficient in attendus.items():
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "cavamac_complementaire"]
        plein = pension["montant"] / coefficient
        if (_coefficient(pension["detail"]) != pytest.approx(coefficient)
                or plein != pytest.approx(_sans_coefficient(pension["detail"]), abs=0.05)
                or plein != pytest.approx(au_taux_plein.setdefault(cle[:2], plein), abs=0.005)):
            ecarts[cle] = pension["detail"]
    return ecarts


def test_la_cavamac_sert_sans_minoration_l_inapte_et_les_categories_de_ses_statuts():
    """Statuts de 2011, article 15, a et b (JORFARTI000024270173) ; arrêté du
    4 août 2023, annexe, 6°, b (JORFARTI000047977908), et L. 643-4, 2°
    (LEGIARTI000047453026) ; règlement de 2026, article 4
    (JORFARTI000054436046). L'inapte et l'ancien déporté ou interné sont servis
    « sans application d'un coefficient de minoration » dès l'âge de
    L. 161-17-2, l'inapte dès 62 ans depuis le 1er septembre 2023 ; l'ancien
    combattant ou prisonnier de guerre, aux âges du décret n° 74-436 (article
    15, c), puis du 5° de L. 351-8 et de D. 351-2 depuis septembre 2023. Le
    modèle leur opposait la minoration de l'assuré valide, 25 % à 62 ans
    (corrigé le 14 novembre 2026 ; l'ancien combattant de 2011 à 2023, le 28
    décembre ; les deux avant juillet 2011, le 1er janvier 2027). Servi par le
    portage, confronté au témoin des servis."""
    assert _ecarts_de_la_cavamac(CAVAMAC_SANS_MINORATION) == {}


#: (naissance, âge au départ, titre déclaré) : le coefficient que le texte en
#: vigueur oppose à la pension de la CAVAMAC, autour du 1er septembre 2023. Agent
#: général au double du salaire moyen depuis ses 22 ans.
CAVAMAC_DE_SEPTEMBRE_2023 = {
    # Statuts de 2011, articles 15 et 16 : 5 % « pour chaque année pleine
    # différée au-delà de l'âge » « prévu à l'article L. 161-17-2 […] augmenté
    # de cinq années ». Né le 1er décembre 1953, âge légal 61 ans et 2 mois,
    # taux plein à 66 ans et 2 mois. Pension au 1er août 2023, dernier mois de
    # cette rédaction, à 69 ans et 8 mois : 3 ans et 6 mois au-delà, trois
    # années pleines.
    ("1953-12-01", str(69 + 8 / 12), ""): 1.15,
    # Arrêté du 4 août 2023, annexe, 6°, a, en vigueur le 1er septembre 2023
    # (article 2, 1°) : les mots « prévu à l'article L. 161-17-2 du code de la
    # sécurité sociale augmenté de cinq années » « sont remplacés par les mots :
    # « de 67 ans » ». Le même, pension au 1er septembre 2023, à 69 ans et
    # 9 mois : 2 ans et 9 mois au-delà de 67 ans, deux années pleines.
    ("1953-12-01", "69.75", ""): 1.10,
    # Le cas de la note du 5 novembre 2026 : né le 1er février 1954 (âge légal
    # 61 ans et 7 mois), pension au 1er novembre 2023, à 69 ans et 9 mois, deux
    # années pleines au-delà de 67 ans.
    ("1954-02-01", "69.75", ""): 1.10,
    # Né le 1er décembre 1952, âge légal 60 ans et 9 mois, pension au
    # 1er septembre 2023, à 70 ans et 9 mois : 3 ans et 9 mois au-delà de
    # 67 ans, trois années pleines — cinq depuis 65 ans et 9 mois, que le texte
    # ne nomme plus.
    ("1952-12-01", "70.75", ""): 1.15,
    # Même arrêté, 6°, b : « sans application d'un coefficient de minoration
    # les pensions […] des assurés mentionnés aux 2° et 3° de l'article
    # L. 643-4 », dont, au d du 2°, les « personnes mentionnées au 5° de
    # l'article L. 351-8 ». Né le 1er août 1961, âge légal 62 ans, pension au
    # 1er novembre 2023, à 62 ans et 3 mois, 57 mois avant 67 ans : l'ancien
    # combattant de soixante mois, que D. 351-2 sert au plus tôt, ne perd rien ;
    # celui de douze mois attend, 25 %.
    ("1961-08-01", "62.25", "guerre=60"): 1.0,
    ("1961-08-01", "62.25", "guerre=12"): 0.75,
}


def test_la_cavamac_sert_l_article_15_de_septembre_2023_des_son_entree_en_vigueur():
    """Arrêté du 4 août 2023, article 2, 1° (JORFARTI000047977903) : le 6° de
    l'annexe (JORFARTI000047977908) entre en vigueur le 1er septembre 2023. Le
    taux plein y est « de 67 ans » pour tous, et la majoration de 5 % par année
    pleine différée (article 16) se compte depuis cet âge ; les catégories
    servies sans minoration sont celles des 2° et 3° de L. 643-4. Le modèle
    gardait jusqu'au 31 décembre 2023 l'âge par génération et la seule
    catégorie de 2011 (corrigé le 14 novembre 2026). Servi par le portage,
    confronté au témoin des servis."""
    assert _ecarts_de_la_cavamac(CAVAMAC_DE_SEPTEMBRE_2023) == {}


#: (naissance, âge au départ, âge d'entrée au travail) : le coefficient que le
#: texte en vigueur oppose à la pension de la CAVAMAC, pour la longue carrière.
#: Agent général au double du salaire moyen.
CAVAMAC_LONGUE_CARRIERE = {
    # Arrêté du 4 août 2023, annexe, 7°, d, en vigueur le 1er janvier 2024
    # (article 2, 2°) : « sous réserve que l'assuré réponde aux conditions pour
    # bénéficier du dispositif prévu à l'article L. 351-1-1 », la pension « peut
    # être liquidée au plus tôt : - à 62 ans pour les assurés ayant commencé
    # leur activité avant l'âge de 20 ans ; - à 63 ans pour les assurés ayant
    # commencé leur activité avant l'âge de 21 ans. Avec, dans les deux cas,
    # l'application d'un coefficient de minoration de 15 %. » Né le 1er janvier
    # 1962, au travail depuis ses 18 ans, pension au 1er janvier 2024, premier
    # jour de cette rédaction, à 62 ans, six mois avant l'âge de sa génération :
    # 0,85, et non 0,75 (vingt trimestres avant 67 ans à 1,25 %).
    ("1962-01-01", "62", "debut=18"): 0.85,
    # Né le 1er janvier 1964, au travail depuis ses 18 ans, le cas de la note
    # du 5 novembre 2026 : pension au 1er janvier 2026, à 62 ans ; au 1er juillet
    # 2026, à 62 ans et 6 mois, trois mois avant l'âge de sa génération, 0,85, et
    # non 0,775.
    ("1964-01-01", "62", "debut=18"): 0.85,
    ("1964-01-01", "62.5", "debut=18"): 0.85,
    # Règlement de 2026, article 5 (JORFARTI000054436046), les mêmes mots. Né
    # le 1er janvier 1965, au travail depuis ses 18 ans, pension au 1er janvier
    # 2027, à 62 ans.
    ("1965-01-01", "62", "debut=18"): 0.85,
    # « à 63 ans pour les assurés ayant commencé leur activité avant l'âge de
    # 21 ans ». Né le 1er janvier 1968, au travail depuis ses 20 ans, pension
    # au 1er janvier 2031, à 63 ans, un an avant l'âge de sa génération : 0,85, et
    # non 0,80. Entré à 18 ans et parti à 63 ans et 6 mois : 0,85, et non 0,825.
    ("1968-01-01", "63", "debut=20"): 0.85,
    ("1968-01-01", "63.5", "debut=18"): 0.85,
    # Sans longue carrière, le deuxième alinéa : « 1,25 % par trimestre
    # manquant pour atteindre » 67 ans. Né le 1er janvier 1964, entré à 22 ans,
    # pension au 1er janvier 2027, à 63 ans, seize trimestres, 20 %.
    ("1964-01-01", "63", "debut=22"): 0.80,
    # CE QUE LE TEXTE N'OUVRE PAS, et que la correction ne déplace pas : le
    # modèle sert la complémentaire dès que la base ouvre la longue carrière.
    # Avant 62 ans (né le 1er janvier 1968, entré à 16 ans, parti à 60 ans le
    # 1er janvier 2028), et avant le 1er janvier 2024 (né le 1er décembre 1961,
    # entré à 18 ans, parti à 62 ans le 1er décembre 2023, sous le barème de
    # 2011), la minoration reste celle de tous, 25 %.
    ("1968-01-01", "60", "debut=16"): 0.75,
    ("1961-12-01", "62", "debut=18"): 0.75,
}


def test_la_cavamac_minore_la_longue_carriere_de_quinze_pour_cent_depuis_2024():
    """Arrêté du 4 août 2023, annexe, 7°, d (JORFARTI000047977908), en vigueur
    le 1er janvier 2024 (article 2, 2°, JORFARTI000047977903) ; règlement de
    2026, article 5, troisième à sixième alinéas (JORFARTI000054436046). La
    longue carrière de L. 351-1-1 est liquidée dès 62 ans, entrée avant 20 ans,
    ou 63 ans, entrée avant 21 ans, « avec, dans les deux cas, l'application
    d'un coefficient de minoration de 15 % ». Le modèle lui opposait la
    minoration de tous, 1,25 % par trimestre avant 67 ans, 25 % à 62 ans
    (corrigé le 14 novembre 2026). Servi par le portage, confronté au témoin des servis."""
    assert _ecarts_de_la_cavamac(CAVAMAC_LONGUE_CARRIERE) == {}


@pytest.mark.parametrize("affiliation, regime, coefficient", [
    # « avec, dans les deux cas, l'application d'un coefficient de minoration de
    # 15 % » (règlement de 2026, article 5).
    ("agent_general_assurance", "cavamac_complementaire", 0.85),
    # « un coefficient de minoration égal à - 1,25 % par trimestre manquant
    # jusqu'à l'âge de 65 ans » (règlement de 2026, article 12) : servie au
    # trimestre civil qui suit, le 1er octobre 2028, à 62 ans et 4 mois, onze
    # trimestres avant 65 ans, 1 - 11 x 0,0125.
    ("pharmacien", "cavp_complementaire", 0.8625),
])
def test_la_longue_carriere_d_un_liberal_se_lit_sous_une_pension_deja_ouverte(
        simulateur, affiliation, regime, coefficient):
    """Né le 15 mai 1966, à la SNCF de dix-huit à trente ans, libéral ensuite,
    parti en septembre 2028 à 62 ans et 3 mois : sa pension de cheminot est
    ouverte depuis longtemps, et c'est la longue carrière qui ouvre celle de la
    CNAVPL avant son âge légal (L. 643-3, II). Sa complémentaire est minorée
    comme celle du libéral de toute une vie, et non comme celle de qui part à
    l'âge légal : 0,7625 et 0,8225 jusqu'au 24 décembre 2026."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1966, mois_naissance=5, jour_naissance=15, sexe="H",
        metiers=[Metier("agent_sncf", 18.0, 1.0), Metier(affiliation, 30.0, 1.0)],
        age_liquidation=62.25, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    detail = {p.regime: p.detail for p in resultat.pensions_par_regime}[regime]
    assert _coefficient(detail) == pytest.approx(coefficient), detail


# -- la CAVEC -------------------------------------------------------------------


@pytest.mark.parametrize("naissance,liquidation,coefficient", [
    # « Entre 60 et 65 ans, avec application d'un abattement définitif de
    # 1,25 % par trimestre manquant » : neuf trimestres à 62 ans et 9 mois,
    # la durée fût-elle réunie.
    (1964, 62.75, 0.8875),
    (1950, 60.0, 0.75),
    # Avant 2008 aussi : la caisse garde 65 ans depuis 1983.
    (1940, 62.0, 0.85),
    (1961, 65.0, 1.0),
])
def test_la_cavec_minore_par_l_age_seul(simulateur, naissance, liquidation,
                                        coefficient):
    resultat, pensions = _calculer(simulateur, "expert_comptable", naissance,
                                   liquidation)
    assert resultat.liquidation_ouverte
    assert _coefficient(pensions["cavec_complementaire"].detail) == pytest.approx(
        coefficient)


def test_la_cavec_majore_pour_trois_enfants_depuis_juillet_2025(simulateur):
    resultat, pensions = _calculer(simulateur, "expert_comptable", 1961, 65.0,
                                   sexe="F", enfants=3)
    assert _majoration(resultat, "cavec_complementaire") == pytest.approx(
        0.10 * pensions["cavec_complementaire"].montant)
    resultat, _ = _calculer(simulateur, "expert_comptable", 1959, 65.0,
                            sexe="F", enfants=3)
    assert _majoration(resultat, "cavec_complementaire") == 0.0


#: Les minorations à l'âge seul lues au droit le 3 novembre 2026 (action 130),
#: la CAVAMAC et la CAVOM le 5, et le régime que chacune minore.
MINORATIONS_LUES_AU_DROIT = {
    "cavec_minoration_age_seul": "cavec_complementaire",
    "carpv_minoration_age_seul": "carpv_complementaire",
    "cavamac_minoration_age_seul": "cavamac_complementaire",
    "cavom_ages_minoration": "cavom_complementaire",
}

#: Ce que le moteur lit dans la version de la fiche à la date d'effet, et que
#: la période ne porte pas : le barème par âge de la CAVAMAC d'avant 2011.
LUS_A_LA_FICHE = {"coefficients_par_annee_d_age"}


@pytest.mark.parametrize("fiche,regime", sorted(MINORATIONS_LUES_AU_DROIT.items()))
def test_chaque_pension_minoree_porte_les_ages_et_le_taux_de_sa_version(
        simulateur, fiche, regime):
    """Statuts de la CAVEC (article 3.13 en 2008, article 12 en 2018, article
    1.1.3 du règlement de 2026) et de la CARPV (article 34 en 2021, article 2
    du règlement de 2026) : taux plein à 65 ans, liquidation dès 60 ans,
    1,25 % par trimestre manquant, aucune durée n'y entrant. Statuts de la
    CAVAMAC (articles 15 et 16 en 2011) : taux plein à l'âge de L. 161-17-2
    « augmenté de cinq années », celui du 1° de L. 351-8 qui dit les mêmes
    mots, liquidation dès l'âge de L. 161-17-2, 5 % par tranche de douze mois ;
    puis « 67 ans » (arrêté du 4 août 2023, 6°) et, au 1er janvier 2024,
    « 1,25 % par trimestre manquant » (7°, c ; article 5 du règlement de
    2026). Statuts de la CAVOM (articles 14 et 23 en 2016, arrêté du
    30 décembre 2015 ; article 14 récrit au 1er janvier 2025, arrêté du
    12 décembre 2024, 4° ; article 1er, I, du règlement de 2026) : liquidation
    dès 60 ans et taux plein à 65 ans jusqu'à la génération 1955, six mois de
    plus par génération jusqu'à 62 et 67 ans, puis l'ouverture portée à 64 ans
    pour la génération 1968 ; de 0,75 à 0,95 selon l'âge, puis « 5 % par année
    manquante », « non susceptible de fractionnement ». Chaque premier du
    mois que couvre une version, de la création du régime à 2040, la période qui liquide une pension prenant effet ce jour
    porte chacun des paramètres que la version lit — l'âge d'ouverture, l'âge
    du taux plein, ou leur table par génération, le barème, le taux —, et la
    durée n'y annule pas la minoration."""
    from datetime import date

    from retraite_notionnelle.noyau import carte

    caisse = simulateur.catalogue[regime]
    versions = carte.fiches()[fiche].get("versions") or []
    assert versions
    for version in versions:
        lus = {cle: v for cle, v in version["contenu"]["parametres"].items()
               if cle not in LUS_A_LA_FICHE}
        debut, fin = version["bornes"]["liquidation.date_effet"]
        jour = debut or date(caisse.creation, 1, 1)
        while jour < (fin or date(2041, 1, 1)):
            periode = caisse.a_la_date(jour.isoformat())
            portes = {cle: getattr(periode, cle) for cle in lus}
            portes = {cle: list(v) if isinstance(v, tuple) else v for cle, v in portes.items()}
            assert portes == lus, (version["id"], jour)
            assert periode.decote_annulee_par_la_duree is False, (version["id"], jour)
            jour = date(jour.year + jour.month // 12, jour.month % 12 + 1, 1)


@pytest.mark.parametrize("fiche", sorted(MINORATIONS_LUES_AU_DROIT))
def test_chaque_version_lue_commence_quand_son_texte_entre_en_vigueur(fiche):
    """Une version lue naît d'un texte (`nee_de`) qu'elle cite parmi les siens,
    et commence le jour où il entre en vigueur : le 1er janvier 2022 que
    l'arrêté du 18 octobre 2021 fixe aux statuts de la CARPV (article 2), le
    lendemain de leur publication pour les arrêtés qui n'en fixent pas."""
    from retraite_notionnelle.noyau import carte

    lues = [v for v in carte.fiches()[fiche].get("versions") or []
            if v.get("statut", "lue") == "lue"]
    assert lues
    for version in lues:
        texte = next(t for t in version["textes"] if t.get("id") == version["nee_de"])
        assert version["bornes"]["liquidation.date_effet"][0] == texte["en_vigueur"], (
            version["id"])


#: Les textes dont naît chaque version des deux fiches, leur publication au
#: Journal officiel et le jour où ils entrent en vigueur, relevés le 3 novembre
#: 2026 à l'index JORF du dépôt (relecture R-E, file E-bis) : aucun de ces
#: arrêtés ne fixe sa date, sauf celui du 18 octobre 2021 (article 2, « entrent
#: en vigueur le 1er janvier 2022 ») ; les autres entrent en vigueur le
#: lendemain de leur publication. La CARPV : l'alinéa de l'inapte de 2011, la
#: renumérotation de 2014, l'alinéa récrit le 2 novembre 2015.
#: La CAVAMAC, relevée le 5 novembre 2026 : l'arrêté du 23 juin 2011 met ses
#: statuts en vigueur « le 1er juillet 2011 » (article 2) ; celui du 4 août
#: 2023, le 6° de son annexe (l'article 15) « le 1er septembre 2023 », les a, c
#: et d du 7° (l'article 16) « le 1er janvier 2024 » (article 2, 1° et 2°) ;
#: celui du 10 juillet 2026 ne fixe pas de date.
#: La CARPIMKO, relevée le 5 novembre 2026 : l'arrêté du 22 février 1984, publié
#: le 29, approuve des statuts que LEGI date du 1er janvier 1984, le jour où
#: l'article 1er du décret n° 84-143 institue le régime ; ceux du 20 mai 1987
#: (relevé le 5 novembre par la relecture R-E4) et du 20 novembre 1996 ne sont
#: au Journal officiel que par leur titre ou une mention, d'où une entrée en
#: vigueur supposée au lendemain ; ceux du
#: 31 juillet 2015, du 23 mai 2019 (pour ses âges), du 27 décembre 2023 et du
#: 10 juillet 2026 ne fixent pas de date.
#: La CARCDSF, relevée le 5 novembre 2026 : l'arrêté du 13 avril 2011 met ses
#: statuts en vigueur « à compter du 1er juillet 2011 » (article 3) ; ceux du
#: 1er octobre 2007, du 9 juillet 2012, du 22 décembre 2017, du 27 décembre
#: 2023 et du 10 juillet 2026 ne fixent pas de date.
#: La CAVOM, relevée le 5 novembre 2026 : l'arrêté du 12 décembre 2024 met
#: l'annexe en vigueur « au 1er janvier 2025 » (article 2) ; ceux du
#: 30 décembre 2015 et du 10 juillet 2026 ne fixent pas de date.
#: La CPRN, relevée le 5 novembre 2026 : l'arrêté du 28 décembre 2004, publié
#: le 4 février 2005, « prend effet le 1er janvier 2005 » et n'est au Journal
#: officiel que par sa mention ; celui du 16 décembre 2013 « prend effet au
#: 1er janvier 2014 » (article 2) ; celui du 29 novembre 2023 entre en vigueur
#: « le 1er janvier 2024 » (article 2) ; ceux du 31 mai 2017 et du 10 juillet
#: 2026 ne fixent pas de date.
NAISSANCES_AU_JOURNAL_OFFICIEL = {
    "cavec_minoration_age_seul": {
        "JORFARTI000018197778": ("2008-03-01", "2008-03-02"),
        "JORFARTI000037363871": ("2018-09-04", "2018-09-05"),
        "JORFARTI000038689131": ("2019-06-27", "2019-06-28"),
        "LEGIARTI000054437585": ("2026-07-17", "2026-07-18"),
    },
    "carpimko_ages_2015": {
        "JORFTEXT000000315359": ("1984-02-29", "1984-01-01"),
        "JORFTEXT000000844323": ("1987-06-04", "1987-06-05"),
        "JORFARTI000002184842": ("1996-11-30", "1996-12-01"),
        "JORFARTI000031255547": ("2015-10-02", "2015-10-03"),
        "JORFARTI000038529117": ("2019-05-30", "2019-05-31"),
        "JORFARTI000048880643": ("2024-01-09", "2024-01-10"),
        "JORFARTI000054435915": ("2026-07-17", "2026-07-18"),
    },
    "carcdsf_minoration_age_seul": {
        "JORFARTI000001859980": ("2007-10-10", "2007-10-11"),
        "JORFARTI000023909792": ("2011-04-27", "2011-07-01"),
        "JORFARTI000026208364": ("2012-07-21", "2012-07-22"),
        "JORFARTI000036251928": ("2017-12-24", "2017-12-25"),
        "JORFARTI000048880707": ("2024-01-09", "2024-01-10"),
        "JORFARTI000054435749": ("2026-07-17", "2026-07-18"),
    },
    "cavamac_minoration_age_seul": {
        "JORFARTI000024270173": ("2011-06-29", "2011-07-01"),
        "JORFARTI000047977908": ("2023-08-18", "2023-09-01"),
        "JORFARTI000047977903": ("2023-08-18", "2024-01-01"),
        "JORFARTI000054436046": ("2026-07-17", "2026-07-18"),
    },
    "cavom_ages_minoration": {
        "JORFARTI000031740853": ("2015-12-31", "2016-01-01"),
        "JORFARTI000050823056": ("2024-12-24", "2025-01-01"),
        "JORFARTI000054435969": ("2026-07-17", "2026-07-18"),
    },
    "carpv_minoration_age_seul": {
        "JORFARTI000023448554": ("2011-01-19", "2011-01-20"),
        "JORFARTI000028939421": ("2014-05-17", "2014-05-18"),
        "JORFARTI000031549970": ("2015-12-01", "2015-12-02"),
        "JORFARTI000044220745": ("2021-10-19", "2022-01-01"),
        "JORFARTI000054436031": ("2026-07-17", "2026-07-18"),
    },
    "cavp_minoration_deux_pentes": {
        "JORFARTI000020694605": ("2009-06-06", "2009-06-07"),
        "JORFARTI000024270214": ("2011-06-29", "2011-06-30"),
        "JORFARTI000048880592": ("2024-01-09", "2024-01-10"),
        "JORFARTI000054436087": ("2026-07-17", "2026-07-18"),
    },
    "cprn_ages_decote_enfants": {
        "JORFARTI000001075201": ("2005-02-04", "2005-01-01"),
        "JORFARTI000028387445": ("2013-12-27", "2014-01-01"),
        "JORFARTI000034975971": ("2017-06-21", "2017-06-22"),
        "JORFARTI000048679350": ("2023-12-28", "2024-01-01"),
        "JORFARTI000054435995": ("2026-07-17", "2026-07-18"),
    },
    "carmf_asv_minoration_enfants": {
        "JORFARTI000033521562": ("2016-12-04", "2017-01-01"),
        "JORFARTI000034298521": ("2017-03-29", "2017-03-30"),
        "JORFARTI000049205175": ("2024-02-28", "2024-02-29"),
        "JORFARTI000054435859": ("2026-07-17", "2026-07-18"),
    },
}


@pytest.mark.parametrize("fiche", sorted(NAISSANCES_AU_JOURNAL_OFFICIEL))
def test_chaque_version_nait_d_un_texte_a_sa_date_du_journal_officiel(fiche):
    """Chaque version née d'un texte, lue ou supposée, commence le jour où il
    entre en vigueur, à la date que donne le Journal officiel et non la fiche
    seule : les naissances de la fiche sont celles de la table, ni plus ni
    moins, et chacune y porte la publication et l'entrée en vigueur relevées."""
    from datetime import date

    from retraite_notionnelle.noyau import carte

    attendues = {texte: (date.fromisoformat(publie), date.fromisoformat(en_vigueur))
                 for texte, (publie, en_vigueur) in NAISSANCES_AU_JOURNAL_OFFICIEL[fiche].items()}
    nees = [v for v in carte.fiches()[fiche]["versions"] if v.get("nee_de")]
    assert sorted(v["nee_de"] for v in nees) == sorted(attendues)
    for version in nees:
        texte = next(t for t in version["textes"] if t.get("id") == version["nee_de"])
        publie, en_vigueur = attendues[version["nee_de"]]
        assert (texte["publie_le"], texte["en_vigueur"]) == (publie, en_vigueur), version["id"]
        assert version["bornes"]["liquidation.date_effet"][0] == en_vigueur, version["id"]


# -- la Cipav -------------------------------------------------------------------


def test_la_cipav_majore_pour_trois_enfants_depuis_2000(simulateur):
    resultat, pensions = _calculer(simulateur, "profession_liberale", 1945, 65.0,
                                   sexe="F", enfants=3)
    assert _majoration(resultat, "cipav_complementaire") == pytest.approx(
        0.10 * pensions["cipav_complementaire"].montant)
    resultat, _ = _calculer(simulateur, "profession_liberale", 1930, 65.0,
                            sexe="F", enfants=3)
    assert _majoration(resultat, "cipav_complementaire") == 0.0


#: Les trois complémentaires de ``sections_liberales_majoration_enfants`` et
#: le statut de chacune dans les versions de la fiche.
SECTIONS_QUI_MAJORENT = ("cavamac_complementaire", "cavec_complementaire",
                         "cipav_complementaire")

#: L'écart que la fiche déclarait, lue au droit le 6 novembre 2026 (action
#: 130) : les statuts de la CAVAMAC de 2011 entrent en vigueur le 1er juillet
#: 2011 (arrêté du 23 juin 2011, article 2) et majorent de 10 % les points de
#: l'adhérent qui a eu trois enfants (article 18) ; le modèle ne servait la
#: majoration qu'aux pensions qui prennent effet depuis le 1er janvier 2012.
#: Corrigé le 14 novembre 2026 : plus aucune date d'effet n'est omise.
MAJORATION_OMISE_PAR_LE_MODELE: set[tuple[str, int, int]] = set()


def test_chaque_version_de_la_majoration_pour_enfants_des_sections_est_portee():
    """Lue au droit le 6 novembre 2026 (action 130) : à chaque date d'effet,
    mois par mois, de 1990 à 2040, la majoration que chaque version de
    ``sections_liberales_majoration_enfants`` donne à trois enfants est celle
    que la période de liquidation de chaque section déclare
    (``majoration_enfants`` dans ``avantages_non_contributifs``, que
    ``_taux_majoration_enfants`` sert à 10 %), sans écart."""
    from retraite_notionnelle.calendrier import DateMois
    from retraite_notionnelle.noyau import carte

    catalogue = Simulateur().catalogue
    fiche = carte.fiches()["sections_liberales_majoration_enfants"]
    versions = fiche.get("versions") or []
    assert [v["id"] for v in versions] == [
        "aucune_avant_2000", "cipav_depuis_2000", "cavamac_depuis_juillet_2011",
        "cavec_depuis_juillet_2025", "au_decret_et_aux_reglements_de_2026"]
    vus = omis = 0
    for annee in range(1990, 2041):
        for mois in range(1, 13):
            jour = f"{annee:04d}-{mois:02d}-01"
            [version] = [v for v in versions
                         if (v["bornes"]["liquidation.date_effet"][0] is None
                             or v["bornes"]["liquidation.date_effet"][0].isoformat() <= jour)
                         and (v["bornes"]["liquidation.date_effet"][1] is None
                              or jour < v["bornes"]["liquidation.date_effet"][1].isoformat())]
            taux = version["contenu"]["parametres"]["taux_a_trois_enfants"]
            assert set(taux) == set(SECTIONS_QUI_MAJORENT), version["id"]
            for code in SECTIONS_QUI_MAJORENT:
                regime = catalogue[code]
                periode = commun.periode_de_liquidation(regime, DateMois(annee, mois))
                servi = (completer._taux_majoration_enfants(regime, 3, periode)
                         if "majoration_enfants" in periode.avantages_non_contributifs
                         else 0.0)
                if (code, annee, mois) in MAJORATION_OMISE_PAR_LE_MODELE:
                    assert (servi, taux[code]) == (0.0, 0.10), (code, jour)
                    omis += 1
                    continue
                assert servi == pytest.approx(taux[code]), (version["id"], code, jour)
                vus += 1
    assert omis == 0
    assert vus == 51 * 12 * 3


#: Né un 10 mars, l'âge se compte du 1er avril (``Carriere.origine_des_ages``) :
#: 65 ans et 3 mois, une pension au 1er juillet, de l'année des 65 ans.
#: Chaque cas porte trois choses, relues aux sources le 6 novembre 2026
#: (action 130, E9) : les lectures du texte en vigueur à la date d'effet, un
#: taux, deux quand le texte ne tranche pas, ``None`` quand il atteste la
#: majoration sans en donner le taux ; le taux que le modèle sert,
#: que le test vérifie dans les deux moteurs ; et, quand le modèle n'est pas
#: la lecture unique du texte, ou qu'il suppose, l'approximation de la fiche
#: qui le déclare,
#: ``(version, régime)``. Le test ne pose pas le montant de la pension : il
#: vérifie que la majoration servie est ce taux de la pension que le modèle
#: sert.
MAJORATIONS_AUX_DATES_QUI_COMPTENT = {
    # CAVAMAC : statuts approuvés par l'arrêté du 23 juin 2011, « en vigueur le
    # 1er juillet 2011 » (article 2), article 18 : « majoré de 10 % au profit de
    # l'adhérent ayant eu au moins trois enfants ». Le modèle ne servait rien
    # avant le 1er janvier 2012 : corrigé le 14 novembre 2026.
    ("agent_general_assurance", "1946-03-10", "65.25"):  # 1er juillet 2011
        ((0.10,), 0.10, None),
    ("agent_general_assurance", "1946-03-10", "65.75"):  # 1er janvier 2012
        ((0.10,), 0.10, None),
    # CAVEC : les statuts de 2018 sans « bonification » ; l'arrêté du 4 juillet
    # 2025, publié le 6, en vigueur le 7 (article 2, la publication seule),
    # article 20 : « majoré de 10 % ».
    ("expert_comptable", "1960-03-10", "65.25"): ((0.0,), 0.0, None),  # 1er juillet 2025
    ("expert_comptable", "1960-03-10", "65.3333"): ((0.10,), 0.10, None),  # 1er août 2025
    # Cipav : avant 2000, point non tranché, rien ou 10 % (le décret n° 99-913
    # renvoie à une bonification « prévue par les statuts », que nul ne date) ;
    # de 2000 au 30 juin 2026, la bonification attestée par le décret n° 99-913,
    # article 6, sans sa forme : 10 %, la forme supposée, déclarée ; depuis le
    # 1er juillet 2026, l'article 5-2 du décret n° 79-262 : « majoré de 10 % ».
    ("profession_liberale", "1934-03-10", "65.6667"):  # 1er décembre 1999
        ((0.0, 0.10), 0.0, ("aucune_avant_2000", "cipav_complementaire")),
    ("profession_liberale", "1934-03-10", "65.75"):  # 1er janvier 2000
        (None, 0.10, ("cipav_depuis_2000", "cipav_complementaire")),
    ("profession_liberale", "1961-03-10", "65.25"): ((0.10,), 0.10, None),  # 1er juillet 2026
}


def test_les_lectures_de_la_majoration_pour_enfants_des_sections_que_le_modele_ne_suit_pas_sont_declarees():
    """Où le modèle n'est pas la lecture unique du texte, à chaque cas de
    ``MAJORATIONS_AUX_DATES_QUI_COMPTENT``, la fiche
    ``sections_liberales_majoration_enfants`` le déclare, par une
    approximation de la version et du régime ; ailleurs, le modèle sert le
    taux du texte."""
    from retraite_notionnelle.noyau import carte

    fiche = carte.fiches()["sections_liberales_majoration_enfants"]
    declarees = {(version, a.get("regime")) for a in fiche.get("approximations") or []
                 for version in a["version"]}
    ecarts = 0
    for cle, (lectures, servi, ecart) in MAJORATIONS_AUX_DATES_QUI_COMPTENT.items():
        assert (lectures == (servi,)) == (ecart is None), cle
        if ecart is not None:
            assert ecart in declarees, cle
            ecarts += 1
    assert ecarts == 2


def test_la_majoration_pour_enfants_des_sections_aux_dates_qui_comptent_dans_les_deux_moteurs():
    """Le portage sert, et le témoin des servis fige (``servi_et_fige``), à
    une mère de trois enfants de chaque section, la majoration que le modèle
    sert à la date d'effet (``MAJORATIONS_AUX_DATES_QUI_COMPTENT``, le taux
    servi) : 10 % de la pension de la complémentaire, ou rien. Au 1er juillet
    2011, la CAVAMAC reçoit les 10 % de ses statuts de 2011, en vigueur ce
    jour-là (corrigé le 14 novembre 2026) ; au 1er décembre 1999, la Cipav rien,
    l'une des deux lectures. Le test ne pose pas le montant de la pension : il
    vérifie la part que la majoration en est."""
    from outils_pont import servi_et_fige

    requete = {
        "age_reference": "fixe_apres_bascule", "bascule": "2026",
        "conversion_acquis": "reference", "debut": "22", "emploi": "cor_2026",
        "enfants": "3", "euros": "2026", "indexation": "triple_lock_inverse",
        "primes": "0", "profil": "plat", "projection": "cor_reference",
        "salaire": "2", "sexe": "F", "stock": "prix", "table": "unisexe",
    }
    regimes = {"agent_general_assurance": "cavamac_complementaire",
               "expert_comptable": "cavec_complementaire",
               "profession_liberale": "cipav_complementaire"}
    cas = [{"cle": "|".join(cle), "requete": {**requete, "statut": cle[0],
                                               "naissance": cle[1], "liquidation": cle[2]}}
           for cle in MAJORATIONS_AUX_DATES_QUI_COMPTENT]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    for cle, (_, taux, _) in MAJORATIONS_AUX_DATES_QUI_COMPTENT.items():
        actuel = servis["|".join(cle)]["actuel"]
        regime = regimes[cle[0]]
        montant = {p["regime"]: p["montant"] for p in actuel["pensions_par_regime"]}[regime]
        parts = [dict(a["par_regime"]).get(regime, 0.0) for a in actuel["avantages_appliques"]
                 if a["code"] == "majoration_enfants"]
        assert montant > 0, cle
        assert sum(parts) == pytest.approx(taux * montant), cle


#: Ce que le décret n° 79-262 (article 2, rédaction du décret n° 2022-1746) et
#: les décrets de chaque année font payer à la Cipav, posé à la main (action
#: 130, 6 novembre 2026) : la première tranche jusqu'au plafond de l'année, la
#: seconde « entre une et trois fois le plafond » en 2023, « trois fois et
#: demie » en 2024, « quatre fois » depuis 2025 ; 9 % et 22 % en 2023
#: (décret n° 2023-1351, article 6, 8°) et en 2024 (décret n° 2024-1214,
#: article 6, 8°), 11 % et 21 % en 2025 (décret n° 2025-1076, article 12,
#: 8°) ; le plafond, douze fois sa valeur mensuelle (3 666 € en 2023, 3 864 €
#: en 2024, 3 925 € en 2025, arrêtés des 9 décembre 2022, 19 décembre 2023
#: et 19 décembre 2024) : 43 992, 46 368 et 47 100 €.
COTISATIONS_DE_LA_CIPAV = [
    # 0,09 × 43 992 + 0,22 × (100 000 − 43 992) = 3 959,28 + 12 321,76
    (2023, 100_000.0, 16_281.04),
    # 3 959,28 + 0,22 × (3 − 1) × 43 992 = 3 959,28 + 19 356,48
    (2023, 200_000.0, 23_315.76),
    # 0,09 × 46 368 + 0,22 × (3,5 − 1) × 46 368 = 4 173,12 + 25 502,40
    (2024, 200_000.0, 29_675.52),
    # 0,11 × 47 100 + 0,21 × (150 000 − 47 100) = 5 181,00 + 21 609,00
    (2025, 150_000.0, 26_790.00),
    # 5 181,00 + 0,21 × (4 − 1) × 47 100 = 5 181,00 + 29 673,00
    (2025, 200_000.0, 34_854.00),
]


@pytest.mark.parametrize("annee,revenu,attendue", COTISATIONS_DE_LA_CIPAV)
def test_la_cipav_cotise_aux_deux_tranches_du_decret_dans_les_deux_moteurs(
        simulateur, annee, revenu, attendue):
    """La fiche de paie du libéral de la Cipav (``profession_liberale``), que
    le portage sert et que le témoin du droit garde (``droit_et_fige``), et
    les points que le scénario 1 inscrit l'année du revenu (``acquerir``),
    au coût d'acquisition de l'année : la cotisation du texte, au centime."""
    from outils_pont import droit_et_fige

    from retraite_notionnelle import pont
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    lus, refus = droit_et_fige({"fiche": (
        "remuneration.fiche_depuis_brut.lignes_de_retraite", pont.SIMULATEUR,
        "profession_liberale", annee, revenu)})
    assert refus == {}, refus
    assert dict(lus["fiche"])["cipav_complementaire"] == pytest.approx(attendue, abs=0.005)
    carriere = Carriere.depuis_lignes(
        1962, "H", [AnneeCarriere(annee=annee, affiliation="profession_liberale",
                                  revenu=revenu, trimestres_valides=4)],
        age_liquidation=65)
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    # Elle s'inscrit en points, au coût d'acquisition de l'année : 45,30 € en
    # 2023 (statuts, arrêté du 20 mars 2023), 47,40 € en 2024 et 2025
    # (décrets n° 2024-1214 et n° 2025-1076).
    cout = {2023: 45.30, 2024: 47.40, 2025: 47.40}[annee]
    inscrits = _points_de_l_annee(droits.points, "cipav_complementaire", annee)
    assert inscrits * cout == pytest.approx(attendue, abs=0.005)
    assert not [1 for code, *_ in droits.cotisations if code == "cipav_complementaire"]


def test_chaque_version_de_la_seconde_tranche_de_la_cipav_est_portee_par_le_modele(
        simulateur):
    """Lue au droit le 6 novembre 2026 (action 130) : chaque année du revenu
    de 2023 à 2040 que couvre une version de ``cipav_seconde_tranche``, les
    périodes de ``cipav_complementaire`` de cette année sont, ni plus ni
    moins, ses deux tranches, chacune son assiette et son taux. La version de
    2026, que nul décret ne chiffre encore, porte la reconduction que la fiche
    déclare."""
    from retraite_notionnelle.noyau import carte

    caisse = simulateur.catalogue["cipav_complementaire"]
    versions = carte.fiches()["cipav_seconde_tranche"].get("versions") or []
    assert versions
    lues = 0
    for version in versions:
        tranches = (version.get("contenu") or {}).get("parametres") or {}
        if not tranches:
            continue
        attendues = sorted((t["assiette"], t["taux_cotisation_retraite"])
                           for t in tranches.values())
        debut, fin = version["bornes"]["revenu.annee"]
        for annee in range(max(debut.year, 2023), (fin.year if fin else 2041)):
            portees = sorted((p.assiette, p.taux_cotisation_retraite)
                             for p in caisse.de_l_annee(annee))
            assert portees == attendues, (version["id"], annee)
            lues += 1
    assert lues == 18


#: Le report de la Cipav ne majore que « les points acquis au titre des trente
#: premières années de cotisation » (statuts, article 3.15, depuis 2008 ;
#: décret n° 79-262, article 5-2, II, LEGIARTI000054168515, depuis le
#: 1er juillet 2026). Ligne 14 de la file des corrections (action 130), au
#: décompte des trente ans le plus favorable à l'affilié : de date à date
#: depuis la première cotisation, l'année où ils s'achèvent prise en entier.
#: Libéral de la Cipav à dix fois le salaire moyen, donc toujours dans la
#: classe la plus haute, dont l'article 2 du décret donne les points : 12 en
#: 1979, 20 en 1980, 28 en 1981 (les classes 5, 7 et 10 ne sont obligatoires
#: qu'en 1980, 1981 et 1982), 40 de 1982 à 2012, dix fois plus depuis la
#: conversion de 2013, puis 468 de 2013 à 2022. Un an entier de report ;
#: (naissance, âge demandé, début) → (les années majorées, la pension posée
#: à la main, ou None quand la première année, partielle, ne se pose pas).
REPORT_DE_LA_CIPAV_AU_TEXTE = {
    # Née le 10 mars 1949, libérale depuis 1971, pension au 1er janvier 2016.
    # Le régime est institué « à compter du 1er janvier 1979 » (décret
    # n° 79-262, article 1er, LEGIARTI000006767470) : 1979 est entière, les
    # trente années vont de 1979 à 2008. 120 + 200 + 280 + 31 × 400 + 3 × 468
    # = 14 404 points, dont 600 + 27 × 400 = 11 400 de 1979 à 2008 ;
    # (14 404 + 0,05 × 11 400) × 2,63 € = 39 381,62 €.
    ("1949-03-10", "66.75", "22"): ("de 1979 à 2008", 39381.62),
    # Née le 10 mars 1957, cotisante depuis le 10 mars 1979, pension au
    # 1er janvier 2026 : 1979 est partielle, trente ans de date à date
    # s'achèvent le 9 mars 2009, 2009 prise en entier.
    ("1957-03-10", "68.75", "22"): ("de 1979 à 2009", None),
    # Née le 10 mars 1959, cotisante depuis le 10 mars 1981, pension au
    # 1er juillet 2027, sous le décret : de 1981 à 2011.
    ("1959-03-10", "68.25", "22"): ("de 1981 à 2011", None),
}


def _coefficient_de_majoration(detail: str) -> float:
    import re

    return float(re.search(r"coefficient de majoration (\d\.\d+)", detail).group(1))


def test_la_cipav_ne_majore_que_les_trente_premieres_annees_dans_les_deux_moteurs():
    from outils_pont import servi_et_fige
    from test_complementaires_liberales_a_leur_age import REQUETE

    requete = {**REQUETE, "statut": "profession_liberale", "salaire": "10"}
    # Le contrôle : cotisante depuis le 10 mars 1985, trente et une années
    # civiles jusqu'à 2015, la première partielle : toutes sont majorées.
    controle = ("1949-03-10", "66.75", "36")
    cas = [{"cle": "|".join(cle),
            "requete": {**requete, "naissance": cle[0], "liquidation": cle[1],
                        "debut": cle[2]}}
           for cle in (*REPORT_DE_LA_CIPAV_AU_TEXTE, controle)]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus

    def pension(cle):
        return {p["regime"]: p for p in servis["|".join(cle)]["actuel"]
                ["pensions_par_regime"]}["cipav_complementaire"]

    for cle, (annees, montant) in REPORT_DE_LA_CIPAV_AU_TEXTE.items():
        servie = pension(cle)
        assert annees in servie["detail"], (cle, servie["detail"])
        if montant is None:
            # Une année de report, sur une part des points seulement.
            assert 1.0 < _coefficient_de_majoration(servie["detail"]) < 1.05, servie["detail"]
        else:
            # À cinq centimes : les cotisations des classes sont arrondies au
            # centime, ce qui déplace le compte d'un centième de point.
            assert servie["montant"] == pytest.approx(montant, abs=0.05), (cle, servie["detail"])
    assert pension(controle)["detail"].endswith("coefficient de majoration 1.0500")


@pytest.mark.photo
def test_la_cipav_majore_le_report_depuis_2008_dans_les_deux_moteurs():
    """Ligne 15 de la file des corrections (action 130) : l'article 3.15 des
    statuts de 2006 vaut depuis le 1er janvier 2008, où tombent les deux
    articles de 1979 que l'arrêté du 3 octobre 2006 gardait
    (JORFARTI000002050100) ; les arrêtés du 16 décembre 2021, 19°
    (JORFARTI000044554134), et du 20 mars 2023, 17° (JORFARTI000047334800),
    en montrent le texte : 5 % par année entière de report après 65 ans, avec
    trente années d'affiliation, sur les points des trente premières années.
    Le modèle ne majorait rien avant 2013."""
    from outils_pont import servi_et_fige
    from test_complementaires_liberales_a_leur_age import REQUETE

    requete = {**REQUETE, "statut": "profession_liberale", "liquidation": "66.75",
               "debut": "22", "salaire": "10"}
    # Née le 10 mars 1945, libérale depuis 1971, pension au 1er janvier 2012,
    # un an entier de report (65 ans le 10 mars 2010) ; trente-trois années au
    # régime, de 1979 à 2011, les trente premières de 1979 à 2008, toutes
    # dans la classe la plus haute : 120 + 200 + 280 + 30 × 400 = 12 600
    # points, dont 11 400 de 1979 à 2008, à 2,547 € le point (25,47 € en 2012
    # pour un point d'avant la conversion) ; (12 600 + 0,05 × 11 400) × 2,547
    # = 33 543,99 €.
    # Née le 10 mars 1942, pension au 1er janvier 2009 : trente années au
    # régime, de 1979 à 2008, toutes majorées, 1,05.
    # Née le 10 mars 1940, pension au 1er janvier 2007 : l'année 2007, que le
    # texte ne tranche pas, reste hors de la file, sans majoration.
    cas = [{"cle": naissance, "requete": {**requete, "naissance": naissance}}
           for naissance in ("1945-03-10", "1942-03-10", "1940-03-10")]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus

    def pension(cle):
        return {p["regime"]: p for p in servis[cle]["actuel"]
                ["pensions_par_regime"]}["cipav_complementaire"]

    de_2012 = pension("1945-03-10")
    assert de_2012["montant"] == pytest.approx(33543.99, abs=0.05), de_2012["detail"]
    assert "de 1979 à 2008" in de_2012["detail"]
    assert pension("1942-03-10")["detail"].endswith("coefficient de majoration 1.0500")
    assert "majoration" not in pension("1940-03-10")["detail"]


def _points_carpimko_au_texte(requete: dict) -> float:
    """Les points de la carrière d'une requête, comptés au règlement et aux
    décrets annuels (``tests/test_carpimko_complementaire.py``), non au moteur."""
    from outils_pont import Saisies
    from test_carpimko_complementaire import points_au_texte

    return points_au_texte(Saisies().carriere(requete))


def test_la_carpimko_majore_le_report_des_le_3_octobre_2015_dans_les_deux_moteurs():
    """Ligne 16 de la file des corrections (action 130) : l'arrêté du
    31 juillet 2015, publié le 2 octobre 2015 sans date d'effet
    (JORFARTI000031255544, JORFARTI000031255547), entre en vigueur le
    3 octobre 2015 ; son article 12 ter majore de « 1,25 % par trimestre civil
    entier d'ajournement postérieur à l'âge du taux plein dans la limite de
    vingt trimestres ». Le modèle ne servait l'arrêté qu'aux pensions de
    2016."""
    import re

    from outils_pont import servi_et_fige
    from test_complementaires_liberales_a_leur_age import REQUETE

    # Né le 10 mars 1949, auxiliaire médical depuis ses 25 ans : 160 trimestres
    # à 65 ans, quand sa génération en doit 161 ; le taux plein lui vient de
    # l'âge seul, 65 ans (article 12 quater, 1°, « GÉNÉRATION 1955 ET
    # ANTÉRIEURE […] 65 ans »), le 10 mars 2014. Demandée pour le 1er novembre ou
    # le 1er décembre 2015, la pension commence au trimestre civil suivant, le
    # 1er janvier 2016 (statuts d'août 2022, article 13, la phrase de 1984).
    # Trimestres civils entiers d'ajournement : d'avril 2014 à décembre 2015,
    # sept ; 1 + 7 × 0,0125 = 1,0875. Le montant : les points du règlement à
    # 19,32 €, la valeur que la caisse publie pour 2015 et qui n'a pas changé en
    # 2016, × 1,0875. Au 1er octobre 2015, qui ouvre un trimestre civil, l'arrêté
    # n'est pas en vigueur.
    requete = {**REQUETE, "statut": "auxiliaire_medical", "naissance": "1949-03-10"}
    cas = [{"cle": mois, "requete": {**requete, "liquidation": age}}
           for mois, age in (("octobre", "66.5"), ("novembre", "66.5833"),
                             ("decembre", "66.6667"))]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus

    def pension(cle):
        return {p["regime"]: p for p in servis[cle]["actuel"]
                ["pensions_par_regime"]}["carpimko_complementaire"]

    assert "majoration" not in pension("octobre")["detail"]
    for mois, age in (("novembre", "66.5833"), ("decembre", "66.6667")):
        servie = pension(mois)
        assert _coefficient_de(servie["detail"]) == 1.0875, servie["detail"]
        assert "servie à partir du 1er janvier 2016" in servie["detail"]
        points = _points_carpimko_au_texte({**requete, "liquidation": age})
        en_2016 = float(re.search(r", ([0-9,.]+) € de 2016", servie["detail"]).group(1)
                        .replace(",", ""))
        assert en_2016 == pytest.approx(points * 19.32 * 1.0875, rel=1e-4)


def test_la_carpimko_ne_majore_pas_avant_l_age_legal_de_la_base_les_nes_avant_1956():
    """Ligne 19 de la file des corrections (action 130). Statuts de 2015
    (JORFARTI000031255547) : la majoration court « au-delà de l'âge auquel
    elle aurait pu être liquidée sans abattement » (article 12 ter) ; pour la
    « GÉNÉRATION 1955 ET ANTÉRIEURE », le taux plein avant 65 ans va aux
    assurés « liquidant leur pension du régime de base sans abattement »
    (articles 11, 2°, a, et 12 quater, 1°), ce qui ne se peut qu'à l'âge légal
    de la base (L. 643-3, I ; D. 161-2-1-9 : « Soixante et un ans et sept mois
    pour les assurés nés en 1954 », « Soixante deux ans pour les assurés nés à
    compter du 1er janvier 1955 »). Le modèle comptait la majoration de l'âge
    où la durée est atteinte, cherché depuis 60 ans."""
    from outils_pont import servi_et_fige
    from test_complementaires_liberales_a_leur_age import REQUETE

    # Auxiliaires médicaux entrés à vingt ans, leur durée atteinte avant l'âge
    # légal de leur base.
    # Né le 10 décembre 1954 : 61 ans et 7 mois le 10 juillet 2016. Pension du
    # 1er janvier 2017 (62 ans) : un seul trimestre civil entier d'ajournement,
    # octobre à décembre 2016, 1,0125, et non trois ; les points du règlement à
    # 19,36 €, la valeur que la caisse publie au 1er janvier 2017. Pension du
    # 1er janvier 2018 (63 ans) : cinq trimestres civils, d'octobre 2016 à
    # décembre 2017, 1,0625.
    # Né le 10 décembre 1955 : 62 ans le 10 décembre 2017. Pension du
    # 1er janvier 2019 (63 ans) : les quatre trimestres civils de 2018, 1,05.
    # Né le 10 décembre 1956, que le texte ne tranche pas (son abattement, par
    # trimestre manquant, est nul dès la durée atteinte) : le modèle garde sa
    # lecture. Au 1er janvier 2020 (63 ans), 172 trimestres depuis janvier 1977 ;
    # les 166 de sa génération, le 1er juillet 2018 : six trimestres civils, 1,075.
    requete = {**REQUETE, "statut": "auxiliaire_medical", "debut": "20"}
    cas = [{"cle": cle, "requete": {**requete, "naissance": naissance, "liquidation": age}}
           for cle, naissance, age in (("1954 à 62 ans", "1954-12-10", "62"),
                                       ("1954 à 63 ans", "1954-12-10", "63"),
                                       ("1955 à 63 ans", "1955-12-10", "63"),
                                       ("1956 à 63 ans", "1956-12-10", "63"))]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus

    def pension(cle):
        return {p["regime"]: p for p in servis[cle]["actuel"]
                ["pensions_par_regime"]}["carpimko_complementaire"]

    de_1954 = pension("1954 à 62 ans")
    assert de_1954["detail"].endswith("coefficient de majoration 1.0125")
    points = _points_carpimko_au_texte(cas[0]["requete"])
    assert de_1954["montant"] == pytest.approx(points * 19.36 * 1.0125, rel=1e-4)
    assert pension("1954 à 63 ans")["detail"].endswith("coefficient de majoration 1.0625")
    assert pension("1955 à 63 ans")["detail"].endswith("coefficient de majoration 1.0500")
    assert pension("1956 à 63 ans")["detail"].endswith("coefficient de majoration 1.0750")


#: Statuts de 1984 de la CARPIMKO (action 130, ligne 20 de la file) : la clé —
#: naissance, âge demandé, titre déclaré — et ce que le texte sert : la date
#: d'effet, les points et le coefficient, posés à la main. L'auxiliaire médical
#: entre à vingt ans : sa durée du régime de base est atteinte à 60 ans. Ses
#: points, à l'article 8 (LEGIARTI000006782877), depuis 1956 : quatre par an
#: jusqu'en 1967, 48, six en 1968, huit de 1969 à 1984, 128, soit 182 ; puis deux
#: pour les trois mois de l'année du départ, au prorata que le modèle présume
#: (l'article ne dit rien de l'année incomplète), 184 au 1er avril 1985, et huit
#: de plus par an. Le modèle ne comptait que depuis 1984, au rendement : 71,42 €
#: au 1er avril 1985, pour dix points.
CARPIMKO_STATUTS_DE_1984 = {
    # Né le 10 mars 1925, 60 ans le 10 mars 1985, pension au 1er avril 1985 :
    # « 0,75 si la liquidation intervient à soixante ans ».
    ("1925-03-10", "60", ""): ("1985-04", 184, 0.75),
    # Le même à 61 ans, le 1er avril 1986 : « 0,80 ».
    ("1925-03-10", "61", ""): ("1986-04", 192, 0.80),
    # Né le 10 mars 1922, à 64 ans, le 1er avril 1986 : « 0,95 » ; à 65 ans, le
    # 1er avril 1987, sans coefficient.
    ("1922-03-10", "64", ""): ("1986-04", 192, 0.95),
    ("1922-03-10", "65", ""): ("1987-04", 200, 1.0),
    # Article 10, 1° : « soixante ans en cas d'inaptitude au travail, ou s'ils
    # ont la qualité d'ancien déporté ou interné ». Sans coefficient à 60 ans.
    ("1925-03-10", "60", "inaptitude"): ("1985-04", 184, 1.0),
    ("1925-03-10", "60", "deporte"): ("1985-04", 184, 1.0),
    # Article 11 : « Les dispositions de la loi du 21 novembre 1973 concernant
    # les anciens prisonniers de guerre et les anciens combattants […] sont
    # applicables au présent régime complémentaire » — 60 ans pour cinquante-
    # quatre mois de captivité ou de services, 64 ans pour six à dix-sept mois
    # (décret n° 74-54, article 1er).
    ("1925-03-10", "60", "guerre=54"): ("1985-04", 184, 1.0),
    ("1925-03-10", "60", "guerre=6"): ("1985-04", 184, 0.75),
    # Né le 10 mars 1927, pension au 1er avril 1987, la dernière date d'effet
    # que les statuts de 1984 liquident (un trimestre civil, article 11).
    ("1927-03-10", "60", ""): ("1987-04", 200, 0.75),
    # Né le 10 mars 1930, pension au 1er avril 1990 : après l'arrêté du 20 mai
    # 1987, dont le texte n'est pas lu, le modèle garde sa lecture.
    ("1930-03-10", "60", ""): ("1990-04", 224, 1.0),
}


def test_la_carpimko_minore_par_l_age_seul_de_1984_a_juin_1987(simulateur):
    """Ligne 20 de la file des corrections (action 130). Statuts de 1984
    (arrêté du 22 février 1984, JORFTEXT000000315359), article 12
    (LEGIARTI000006782881) : « Le bénéfice de la retraite peut être accordé
    par anticipation si l'adhérent a versé toutes les cotisations dues. Dans
    ce cas, la retraite est affectée des coefficients de minoration suivants :
    0,75 si la liquidation intervient à soixante ans ; 0,80 […] à soixante et
    un ans ; 0,85 […] à soixante-deux ans ; 0,90 […] à soixante-trois ans ;
    0,95 […] à soixante-quatre ans. » Aucune durée n'y entre ; le modèle
    annulait la minoration quand celle du régime de base était atteinte. Lus
    jusqu'au 4 juin 1987, jour où paraît l'arrêté du 20 mai 1987. Servi par le
    portage, confronté au témoin des servis. La valeur du point d'alors n'est
    pas publiée : celle de 2000, 15,51 €, est ramenée par les prix."""
    from outils_pont import servi_et_fige
    from retraite_notionnelle.calendrier import DateMois
    from test_complementaires_liberales_a_leur_age import REQUETE

    requete = {**REQUETE, "statut": "auxiliaire_medical", "debut": "20"}

    def titre(declare):
        if not declare:
            return {}
        nom, _, valeur = declare.partition("=")
        return {nom: valeur or "oui"}

    cas = [{"cle": "|".join(cle),
            "requete": {**requete, "naissance": cle[0], "liquidation": cle[1],
                        **titre(cle[2])}}
           for cle in CARPIMKO_STATUTS_DE_1984]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    ecarts = {}
    for cle, (effet, points, coefficient) in CARPIMKO_STATUTS_DE_1984.items():
        valeur = liquider.valeur_du_point(
            simulateur.scenario_actuel, "carpimko_complementaire",
            DateMois(*(int(n) for n in effet.split("-"))))[0]
        assert valeur == pytest.approx(
            15.51 * simulateur.macro.coefficient_prix(2000, int(effet[:4])), rel=1e-9)
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "carpimko_complementaire"]
        if (_coefficient(pension["detail"]) != pytest.approx(coefficient)
                or pension["montant"] != pytest.approx(
                    points * valeur * coefficient, rel=1e-4)):
            ecarts[cle] = (_coefficient(pension["detail"]), round(pension["montant"], 2))
    assert ecarts == {}, ecarts


def test_l_age_legal_de_la_base_borne_la_majoration_de_la_carpimko_de_2015_a_2023(simulateur):
    """Les statuts de 2015 et de 2019 liquident du 3 octobre 2015 au 9 janvier
    2024 ; l'arrêté du 27 décembre 2023 abroge ensuite le 2° de l'article
    12 quater, et le texte ne tranche plus. La pension du 1er janvier 2024, que
    la période de 2024 sert, n'y perd rien : le né de 1955 a 62 ans depuis six
    ans au moins, plus que les vingt trimestres de la limite."""
    caisse = simulateur.catalogue["carpimko_complementaire"]

    def derniere(jour):
        return (caisse.a_la_date(jour)
                .surcote_age_legal_de_la_base_jusqu_a_la_generation)

    assert derniere("2015-10-01") is None
    for jour in ("2015-11-01", "2016-01-01", "2019-06-01", "2023-12-01"):
        assert derniere(jour) == 1955, jour
    assert derniere("2024-02-01") is None
    assert derniere("2026-08-01") is None


# -- la CNAVPL ------------------------------------------------------------------


def test_la_cnavpl_donne_aux_meres_leurs_trimestres_depuis_2010(simulateur):
    """Huit trimestres par enfant, portés par un régime en points."""
    avec, pensions = _calculer(simulateur, "profession_liberale", 1964, 62.75,
                               debut=24.0, sexe="F", enfants=2)
    sans, pensions_sans = _calculer(simulateur, "profession_liberale", 1964, 62.75,
                                    debut=24.0, sexe="F")
    assert avec.trimestres_valides - sans.trimestres_valides == 16
    # Sans eux, la décote de la CNAVPL — et celle de la Cipav, qui la suit.
    assert _coefficient(pensions_sans["cnavpl"].detail) < 1.0
    assert _coefficient(pensions["cnavpl"].detail) == pytest.approx(1.0)
    assert _coefficient(pensions["cipav_complementaire"].detail) == pytest.approx(1.0)
    # Avant le 1er avril 2010, la CNAVPL n'en donnait aucun.
    avant, _ = _calculer(simulateur, "profession_liberale", 1948, 60.0,
                         debut=24.0, sexe="F", enfants=2)
    avant_sans, _ = _calculer(simulateur, "profession_liberale", 1948, 60.0,
                              debut=24.0, sexe="F")
    assert avant.trimestres_valides == avant_sans.trimestres_valides


def test_la_majoration_de_duree_n_ouvre_pas_les_bonifications_des_mines(simulateur):
    """Seule `mda` passe par un régime en points : les mines déclarent des
    bonifications, qui entrent aux services qu'elles n'ont pas."""
    periode = simulateur.catalogue["mines"].a_la_date("2020-01-01")
    assert periode.type_calcul == "points"
    assert "bonifications" in periode.avantages_non_contributifs
    mere = Carriere.depuis_parcours(
        annee_naissance=1958, sexe="F",
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=20.0)],
        age_liquidation=62.0, macro=simulateur.macro, nombre_enfants=2,
    )
    actuel = simulateur.scenario_actuel
    assert compter.majoration_pour_enfants(actuel, mere, {"mines": 160}, 2020) is None
    porteur = compter.majoration_pour_enfants(actuel, mere, {"cnavpl": 160}, 2020)
    assert porteur is not None and porteur.regimes == ["cnavpl"]
    assert porteur.trimestres == 16


@pytest.mark.parametrize("annee,valeur", [
    (2004, 0.484), (2005, 0.493), (2008, 0.522), (2014, 0.562),
    # Deux valeurs en 2022 : 0,5795 € au 1er janvier, 0,6027 € au 1er juillet,
    # et c'est celle du 31 décembre qui vaut pour l'année.
    (2022, 0.6027), (2026, 0.6599),
])
def test_la_valeur_de_service_de_la_cnavpl_est_celle_qu_elle_publie(
        simulateur, annee, valeur):
    lue = simulateur.scenario_actuel.valeurs_point.service("cnavpl", annee)
    assert lue is not None and lue[0] == pytest.approx(valeur)


@pytest.mark.exterieure("CNAVPL, page « Comprendre sa retraite », paramètres de 2025")
@pytest.mark.parametrize("revenu,points", [(20_000, 238.6), (80_000, 565.5)])
def test_les_points_des_exemples_de_la_cnavpl(simulateur, revenu, points):
    """Page « Comprendre sa retraite » de la CNAVPL, paramètres de 2025 : « Revenu
    annuel de 20 000 € », 236,5 points en tranche 1 et 2,1 en tranche 2 ;
    « 80 000 € », les 557 points du plafond et 8,5. La caisse arrondit le total
    au dixième."""
    carriere = Carriere.depuis_releve(
        annee_naissance=1959, sexe="H",
        releve=[LigneRelevee(annee=2025, affiliation="profession_liberale",
                             revenu=float(revenu))],
        age_liquidation=67.0, macro=simulateur.macro,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    detail = {p.regime: p.detail for p in resultat.pensions_par_regime}["cnavpl"]
    assert float(detail.split(" points")[0].replace(",", "")) == pytest.approx(
        points, abs=0.05)


def test_chaque_annee_de_la_cnavpl_porte_les_points_de_sa_version(simulateur):
    """`points_au_prorata_des_cotisations`, lue au droit le 29 octobre 2026
    (action 130) : la cotisation au plafond de chaque tranche de D. 642-3 ouvre
    les points de D. 643-1 — 450 et 100 points de 2004 à 2014, sur 85 % du
    plafond puis jusqu'à cinq plafonds ; 525 et 25 de 2015 à 2024, sur un
    plafond et sur cinq ; 557 et 25 depuis 2025 — et, avant 2004, chaque
    trimestre validé cent points (loi n° 2003-775, article 96, II). Chaque
    année de revenu qu'une version couvre a, dans `regimes/cnavpl.yaml`, les
    périodes qui portent ce qu'elle lit."""
    from retraite_notionnelle.noyau import carte

    regime = simulateur.catalogue["cnavpl"]
    versions = carte.fiches()["points_au_prorata_des_cotisations"].get("versions") or []
    assert versions
    for version in versions:
        lus = version["contenu"]["parametres"]
        debut, fin = version["bornes"]["revenu.annee"]
        for annee in range(debut.year if debut else regime.creation,
                           fin.year if fin else 2041):
            periodes = regime.de_l_annee(annee)
            if "points_par_trimestre_valide" in lus:
                assert [p.points_par_trimestre_valide for p in periodes] == [
                    lus["points_par_trimestre_valide"]], (version["id"], annee)
                continue
            assert [p.points_maximum for p in periodes] == lus["points_au_plafond"], annee
            assert [list(p.bornes_assiette_en_pass()) for p in periodes] == lus[
                "tranches_en_plafonds"], annee
            assert all(p.points_au_prorata_des_cotisations for p in periodes), annee


def test_les_valeurs_que_d_643_1_ecrit_sont_celles_du_modele(simulateur):
    """`cnavpl_valeur_service`, lue au droit le 29 octobre 2026 (action 130) :
    D. 643-1 écrit la valeur de service lui-même, « 0,484 Euros » en 2004,
    « 0,493 euros pour les prestations servies au titre de l'année 2005 »,
    avant que L. 643-1 ne la fasse revaloriser comme les pensions ; la version
    qui les lit et `regimes/valeurs_point.csv` disent les mêmes."""
    from retraite_notionnelle.noyau import carte

    lues = {}
    for version in carte.fiches()["cnavpl_valeur_service"].get("versions") or []:
        parametres = version["contenu"].get("parametres")
        if isinstance(parametres, dict):
            lues.update(parametres.get("valeurs_de_service", {}))
    assert lues == {2004: 0.484, 2005: 0.493}
    for annee, valeur in lues.items():
        assert simulateur.scenario_actuel.valeurs_point.service("cnavpl", annee)[0] == (
            pytest.approx(valeur))


@pytest.mark.parametrize("annee", [2023, 2024, 2025, 2026])
def test_l_assiette_minimale_valide_trois_trimestres(simulateur, annee):
    """450 SMIC horaires font trois seuils de 150 : la virgule flottante en
    rendait deux en 2025."""
    macro = simulateur.macro
    assert macro.trimestres_valides(450 * macro.smic_horaire(annee), annee) == 3


def test_la_classe_suit_l_annee_de_revenu_et_le_debut_d_activite():
    """Action 131 : la classe de l'exercice se lit sur le revenu de l'année que
    le texte désigne, et le début d'activité impose sa classe
    (`classes_cotisation_epoques.yaml`, bloc ``regles``)."""
    from retraite_notionnelle.web.site import module, site

    classes = module("regimes").ClassesCotisation(site().contexte.paquet)
    portage = module("carriere")
    carriere = portage.Carriere({
        "annee_naissance": 1985, "jour_naissance": 1, "sexe": "H",
        "lignes": [portage.AnneeCarriere({"annee": a, "revenu": r,
                                          "affiliation": "expert_comptable"})
                   for a, r in ((2014, 20_000.0), (2015, 30_000.0), (2016, 90_000.0),
                                (2017, 10_000.0), (2018, 60_000.0))]})

    def retenu(annee, revenu):
        return tuple(classes.revenu_retenu("cavec_complementaire", annee, revenu, carriere,
                                           "expert_comptable"))

    # Classe A d'office les deux premières années civiles (statuts de 2012).
    assert retenu(2014, 20_000.0) == (20_000.0, 0)
    assert retenu(2015, 30_000.0) == (30_000.0, 0)
    # Puis le revenu de l'avant-dernière année (statuts de 2008).
    assert retenu(2016, 90_000.0) == (20_000.0, None)
    assert retenu(2018, 60_000.0) == (90_000.0, None)
    # La classe imposée est la première de la grille.
    assert classes.cotisation("cavec_complementaire", 2014, 500_000.0, 1.0, 0)[0] == 583.0
    # Avant 2008, les statuts ne sont pas lus : la même, « sauf exceptions » celle
    # des complémentaires libérales (CNAVPL au COR, 8 avril 2009, document n° 11).
    assert retenu(2005, 40_000.0) == (0, None)
    # Depuis 2019, l'année précédente (statuts de 2018).
    assert retenu(2019, 50_000.0) == (60_000.0, None)


@pytest.mark.parametrize("annee,prix_d_achat,acte", [
    (2001, 260.00, 11.24), (2002, 270.32, 11.48), (2008, 368.93, 12.81),
    (2010, 397.50, 13.25), (2014, 428.74, 14.08), (2015, 441.17, 14.14),
])
def test_la_carpv_de_2001_a_2015_appelle_le_prix_d_achat_que_la_caisse_publie(
        annee, prix_d_achat, acte):
    """Action 191 : de 2001 à 2015, la classe B de la CARPV est 480 actes
    médicaux vétérinaires au taux d'appel, soit 16 prix d'achat du point
    (« 30 AMO depuis 1997 X taux d'appel »), C et D 20 et 24 ; les bornes
    sont 4 500 et 6 000 actes de l'exercice (décret n° 50-1318, article 2).
    L'acte et le prix d'achat sont ceux de la table de la caisse (pages
    « Régime complémentaire » archivées de 2008 à 2016), et non plus tirés
    du prix de 2016 au rapport des plafonds."""
    from pathlib import Path

    from retraite_notionnelle.donnees.regimes import ClassesCotisation, Fiabilite

    classes = ClassesCotisation(Path(__file__).resolve().parents[1] / "data")
    grille = classes.grille("carpv_complementaire", annee)
    assert [c.cotisation for c in grille] == pytest.approx(
        [16 * prix_d_achat, 20 * prix_d_achat, 24 * prix_d_achat], abs=0.01)
    assert [c.revenu_maximum for c in grille] == pytest.approx(
        [4500 * acte, 6000 * acte, None], abs=0.01)
    assert grille[0].fiabilite == Fiabilite.HAUTE


def test_la_carpv_de_1997_a_1999_ramene_la_grille_de_2000_aux_prix():
    """Action 191 : la caisse ne publie pas l'acte de 1997 à 2000 (« 1997 à
    2001 | 77,0% | 11,24 * », « * Valeur en 2001 »), « fixé chaque année […] en
    fonction de l'évolution de l'indice INSEE des prix à la consommation »
    (CGAAER, rapport n° 15046, 1.1.2) ; CONVENTION, la grille de 2000, à
    254,05 € le point, ramenée aux prix (+ 1,65 % en 2000), au même appel de
    77 %, et notée estimée."""
    from pathlib import Path

    from retraite_notionnelle.donnees.regimes import ClassesCotisation, Fiabilite

    classes = ClassesCotisation(Path(__file__).resolve().parents[1] / "data")
    grille = classes.grille("carpv_complementaire", 1999)
    assert [c.cotisation for c in grille] == pytest.approx(
        [points * 254.05 / 1.0165 for points in (16, 20, 24)], rel=1e-4)
    assert [c.revenu_maximum for c in grille[:2]] == pytest.approx(
        [actes * 11.00 / 1.0165 for actes in (4500, 6000)], rel=1e-4)
    assert grille[0].fiabilite == Fiabilite.ESTIMEE


def test_la_carpv_de_2018_appelle_460_euros_le_point():
    """Action 191 : « valeur d'achat du point : 460 euros » (décret
    n° 2018-1033 du 26 novembre 2018, article 1er), qui remplace les 461 €
    du décret n° 2017-730 : 16, 20 et 24 points font 7 360, 9 200 et
    11 040 €."""
    from pathlib import Path

    from retraite_notionnelle.donnees.regimes import ClassesCotisation

    classes = ClassesCotisation(Path(__file__).resolve().parents[1] / "data")
    assert [c.cotisation for c in classes.grille("carpv_complementaire", 2018)] == [
        7360, 9200, 11040]


@pytest.mark.parametrize("regime,annee,francs", [
    # Décret n° 84-442 du 12 juin 1984, article 1 (LEGIARTI000006767456).
    ("cipav_complementaire", 1984, (2038, 4076, 6114, 10190, 14266, 20380)),
    # Décret n° 85-1092 du 10 octobre 1985, article 1 (LEGIARTI000006768801).
    ("cipav_complementaire", 1985, (2180, 4360, 6540, 10900, 15260, 21800)),
    # Décret n° 91-864 du 30 août 1991, article 1, que l'index JORF range sous
    # un décret de délégation de signature du même Journal officiel : la classe
    # 1 de la Cipav (JORFARTI000001376516), deux, trois, cinq, sept et dix fois
    # elle ensuite ; les classes 4 à 18 de la CAVEC (JORFARTI000001183737).
    ("cipav_complementaire", 1991, (2772, 5544, 8316, 13860, 19404, 27720)),
    ("cavec_complementaire", 1991, (8832, 11040, 15456, 22080, 26496, 33120, 39744)),
])
def test_la_classe_de_reference_est_celle_du_decret_de_l_exercice(regime, annee, francs):
    """Action 131 : les décrets annuels de 1984, de 1985 et de 1991, que le
    dépôt n'avait pas lus, fixent la classe de référence de la Cipav et de la
    CAVEC, dont chaque classe est le multiple que l'article 2 écrit
    (`classes_cotisation_epoques.yaml`)."""
    from pathlib import Path

    from retraite_notionnelle.donnees.regimes import ClassesCotisation

    classes = ClassesCotisation(Path(__file__).resolve().parents[1] / "data")
    assert [c.cotisation for c in classes.grille(regime, annee)] == pytest.approx(
        [f / 6.55957 for f in francs], abs=0.01)


def _points_de_l_annee(points, code: str, annee: int) -> float:
    """Les points qu'un régime porte au compte d'une année, depuis les crédits
    ``(régime, année, points, …)`` du relevé."""
    return round(sum(nombre for regime, annee_credit, nombre, *_ in points
                     if regime == code and annee_credit == annee), 6)


def test_les_points_d_une_annee_incomplete_suivent_sa_cotisation(simulateur):
    """« Le versement de la cotisation annuelle correspondant au plafond de
    revenu [...] ouvre droit à l'attribution de 525 points », 25 pour la
    seconde tranche, et « le nombre de points acquis est calculé au prorata des
    cotisations acquittées sur chacune des tranches » (D. 643-1,
    LEGIARTI000029825121), un plafond et cinq (D. 642-3, LEGIARTI000041966479) ;
    une affiliation de moins d'un an réduit le plafond « au prorata de la
    durée d'affiliation » (R. 613-17, LEGIARTI000038750258 ; « des trimestres
    d'affiliation » jusqu'en 2020, D. 642-3). Le libéral à 40 000 € par an, parti le 1er juillet
    2020, a cotisé en 2020 sur les 20 000 € de ses six mois : 525 × 20 000 /
    41 136 = 255,25 points en tranche 1, et 25 × 20 000 / 205 680 = 2,43 en
    tranche 2, la moitié de ce qu'une année entière lui vaudrait, et non les
    515,36 points que le rapport d'une assiette et d'un repère tous deux
    réduits à six mois rendait. L'année 2019, entière, garde les siens :
    525 × 40 000 / 40 524 et 25 × 40 000 / 202 620. La caisse arrondit au
    dixième de point ; le modèle n'arrondit pas. Dans les deux moteurs."""
    import json
    import shutil
    import subprocess
    from pathlib import Path

    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    def lignes():
        return [dict(annee=annee, revenu=40_000.0, affiliation="profession_liberale")
                for annee in range(1985, 2021)]

    carriere = Carriere(annee_naissance=1958, mois_naissance=1, jour_naissance=15,
                        sexe="H", lignes=[AnneeCarriere(**ligne) for ligne in lignes()],
                        age_liquidation=62.0 + 5 / 12)
    assert str(carriere.date_liquidation) == "juillet 2020"
    attendu = {2019: 525 * 40_000 / 40_524 + 25 * 40_000 / 202_620,
               2020: 525 * 20_000 / 41_136 + 25 * 20_000 / 205_680}
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    assert {annee: _points_de_l_annee(points, "cnavpl", annee) for annee in attendu} \
        == pytest.approx(attendu, abs=1e-6)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const carriere = new Carriere({
  annee_naissance: 1958, mois_naissance: 1, jour_naissance: 15, sexe: "H",
  age_liquidation: 62 + 5 / 12,
  lignes: JSON.parse(process.argv[1]).map((ligne) => new AnneeCarriere(ligne)) });
process.stdout.write(JSON.stringify(
  [...construire(simulateur.scenarioActuel, carriere).droits.points]));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(lignes())],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    obtenus = json.loads(execution.stdout)
    assert {annee: _points_de_l_annee(obtenus, "cnavpl", annee) for annee in attendu} \
        == pytest.approx(attendu, abs=1e-6)


#: Les 32 documents de l'index JORF qui portent les 31 articles du décret
#: n° 2026-418 du 29 mai 2026 (JORFTEXT000054153355) : la fin de l'article 18
#: y est un document à part, étiqueté « art. 8 » (JORFARTI000054153640).
#: Chacun avec le texte qu'il modifie, lu à son visa (le décret n° … ou, pour
#: l'article 1er, D. 641-6 du code de la sécurité sociale ; rien pour les
#: articles 29 à 31), et les fiches de règle auxquelles la fiche du décret le
#: rapporte (action 130, relu par R-E11 ; table tenue par E11).
ARTICLES_DU_DECRET_2026_418 = {
    "1": ("JORFARTI000054153395", "D. 641-6", set()),
    "2": ("JORFARTI000054153399", "49-578", {
        "cprn_ages_decote_enfants", "cotisation_par_classes_liberales",
        "rachats_et_versements"}),
    "3": ("JORFARTI000054153420", "49-579", {
        "carmf_asv_minoration_enfants", "rachats_et_versements"}),
    "4": ("JORFARTI000054153444", "49-580", {"cavp_minoration_deux_pentes"}),
    "5": ("JORFARTI000054153467", "50-28", {
        "carcdsf_minoration_age_seul", "rachats_et_versements"}),
    "6": ("JORFARTI000054153484", "50-1318", {
        "carpv_minoration_age_seul", "cotisation_par_classes_liberales",
        "rachats_et_versements", "retraite_progressive"}),
    "7": ("JORFARTI000054153492", "51-310", set()),
    "8": ("JORFARTI000054153497", "53-506", {
        "cavec_minoration_age_seul", "cotisation_par_classes_liberales",
        "rachats_et_versements"}),
    "9": ("JORFARTI000054153507", "55-1390", set()),
    "10": ("JORFARTI000054153523", "60-664", set()),
    "11": ("JORFARTI000054153529", "61-1488", set()),
    "12": ("JORFARTI000054153554", "65-1139", set()),
    "13": ("JORFARTI000054153565", "67-1169", {"cavamac_minoration_age_seul"}),
    "14": ("JORFARTI000054153583", "68-884", set()),
    "15": ("JORFARTI000054153594", "70-803", set()),
    "16": ("JORFARTI000054153605", "72-968", {
        "asv_medecins_points", "asv_medecins_ajustement"}),
    "17": ("JORFARTI000054153623", "74-526", set()),
    "18": ("JORFARTI000054153633", "75-891", {"asv_autres_professions_de_sante"}),
    "18, fin": ("JORFARTI000054153640", "75-891", {"asv_autres_professions_de_sante"}),
    "19": ("JORFARTI000054153644", "78-283", {
        "asv_autres_professions_de_sante", "rachats_et_versements"}),
    "20": ("JORFARTI000054153655", "79-262", {
        "cipav_seconde_tranche", "sections_liberales_majoration_enfants",
        "surcote_par_age_seul"}),
    "21": ("JORFARTI000054153680", "79-263", set()),
    "22": ("JORFARTI000054153714", "79-265", {
        "cavom_assiette_2016", "cavom_ages_minoration"}),
    "23": ("JORFARTI000054153729", "81-755", set()),
    "24": ("JORFARTI000054153737", "81-1046", {"asv_autres_professions_de_sante"}),
    "25": ("JORFARTI000054153756", "84-143", {
        "carpimko_assiette_2026", "carpimko_ages_2015", "rachats_et_versements"}),
    "26": ("JORFARTI000054153775", "84-254", {"asv_autres_professions_de_sante"}),
    "27": ("JORFARTI000054153787", "2003-1273", set()),
    "28": ("JORFARTI000054153800", "2016-1991", set()),
    "29": ("JORFARTI000054153809", None, set()),
    "30": ("JORFARTI000054153813", None, set()),
    "31": ("JORFARTI000054153814", None, set()),
}


def _rapport_de_l_article(lectures: list[str], identifiant: str, fiches: dict,
                          ) -> tuple[str | None, set[str]]:
    """Ce que la lecture d'un article en dit : le premier texte modifié nommé
    après son identifiant (un décret « n° AA-NNN », ou D. 641-6), et les
    fiches qu'elle nomme entre accents graves ; ``(None, set())`` sans
    lecture. Une lecture qui porte plusieurs articles n'en nomme aucune."""
    import re

    trouvees = [r for r in lectures if identifiant in r]
    if not trouvees:
        return None, set()
    lecture = trouvees[0]
    suite = lecture[lecture.index(identifiant):]
    vise = re.search(r"n° (\d+-\d+)|D\. 641-6", suite)
    texte = None if vise is None else vise.group(1) or vise.group(0)
    return texte, {nom for nom in re.findall(r"`(\w+)`", lecture) if nom in fiches}


def test_chaque_article_du_decret_2026_418_est_rapporte_a_la_fiche_de_sa_regle():
    """La fiche du décret porte un texte, non un dispositif (architecture,
    § 6.1) : elle rapporte chacun de ses articles, lu au JORF, au texte qu'il
    modifie et aux fiches de ses règles, ou le dit hors du modèle (action 130,
    E10). La table ci-dessus le tient article par article : le texte que la
    lecture de l'article nomme le premier après son identifiant, et les fiches
    qu'elle nomme, exactement (E11, après R-E11). Chaque nom écrit entre accents
    graves est une fiche, une version de fiche ou un paramètre d'un régime."""
    import re

    import yaml

    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.noyau import carte

    def cles(valeur):
        if isinstance(valeur, dict):
            return set(valeur) | {c for v in valeur.values() for c in cles(v)}
        return {c for v in valeur for c in cles(v)} if isinstance(valeur, list) else set()

    fiches = carte.fiches()
    lectures = [lecture["reference"] for lecture in
                fiches["decret_2026_418_liberaux"]["sources"]["lectures"]]
    lus = {numero: _rapport_de_l_article(lectures, identifiant, fiches)
           for numero, (identifiant, _, _) in ARTICLES_DU_DECRET_2026_418.items()}
    assert [n for n, (i, _, _) in ARTICLES_DU_DECRET_2026_418.items()
            if not any(i in r for r in lectures)] == []
    assert lus == {numero: (texte, fiches_attendues) for numero, (_, texte, fiches_attendues)
                   in ARTICLES_DU_DECRET_2026_418.items()}
    connus = set(fiches) | {v["id"] for f in fiches.values() for v in f.get("versions") or []}
    for chemin in (RACINE_DONNEES / "reference" / "regimes").glob("*.yaml"):
        connus |= cles(yaml.safe_load(chemin.read_text(encoding="utf-8")))
    nommes = {nom for r in lectures for nom in re.findall(r"`(\w+)`", r)}
    assert sorted(nommes - connus) == []


def test_la_table_du_decret_2026_418_garde_ses_32_documents():
    """La table porte les 32 documents d'articles du décret, ni plus ni moins :
    les articles 1 à 31, et la fin de l'article 18 juste après lui, chacun
    sous un identifiant à lui, qui croît d'un document au suivant comme au
    Journal officiel ; seuls les articles 29 à 31 ne modifient aucun texte.
    Une ligne ôtée de la table la rougit (R-E12, 3 ; E12)."""
    assert list(ARTICLES_DU_DECRET_2026_418) == (
        [str(n) for n in range(1, 19)] + ["18, fin"] + [str(n) for n in range(19, 32)])
    identifiants = [i for i, _, _ in ARTICLES_DU_DECRET_2026_418.values()]
    assert identifiants == sorted(set(identifiants))
    assert [n for n, (_, texte, _) in ARTICLES_DU_DECRET_2026_418.items()
            if texte is None] == ["29", "30", "31"]


def test_la_table_du_decret_2026_418_est_celle_de_l_index_jorf():
    """L'index JORF récupéré, ses documents d'articles du décret n° 2026-418
    sont ceux de la table, chacun sous son numéro ; la fin de l'article 18 y
    est étiquetée « 8 » (relevé le 6 novembre 2026, E12)."""
    import sqlite3

    from retraite_notionnelle.config import RACINE_DONNEES

    base = RACINE_DONNEES / "brut" / "dila" / "jorf.sqlite"
    if not base.is_file():
        pytest.skip("l'index JORF n'est pas récupéré (dila_index.py jorf --recuperer)")
    with sqlite3.connect(base) as connexion:
        documents = dict(connexion.execute(
            "SELECT id, num FROM doc WHERE nature = 'Article DECRET' "
            "AND titre LIKE 'Décret n° 2026-418 du 29 mai 2026 %'"))
    assert documents == {i: "8" if n == "18, fin" else n
                         for n, (i, _, _) in ARTICLES_DU_DECRET_2026_418.items()}


# -- la date d'effet au trimestre civil (action 130, la file, ligne 12) --------

#: La requête du formulaire d'un libéral, au salaire de deux Smic.
REQUETE_DE_LIBERAL = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "primes": "0", "profil": "plat", "projection": "cor_reference",
    "salaire": "2", "sexe": "H", "stock": "prix", "table": "unisexe",
}

#: Les dates présumées — le premier du mois qui suit l'âge demandé — que le
#: texte lu de chaque caisse reporte au premier jour du trimestre civil qui
#: suit, [depuis, jusqu'à) : CAVOM, statuts de 2016, article 14, II, en vigueur
#: le 1er janvier 2016, et règlement de 2026 ; CARPIMKO, statuts de 1984,
#: article 11, statuts d'août 2022, article 13, et règlement de 2026, article 7,
#: des mêmes mots, « au premier jour du trimestre civil qui suit la demande » ;
#: entre 1984 et 2022, présumé (`carpimko_ages_2015`) ; CAVP, statuts du 11 mai 2009,
#: article 14, en vigueur le 7 juin 2009, et règlement de 2026 ; CARMF,
#: règlement de 2026, I, article 24.
TRIMESTRE_CIVIL = {
    "cavom_complementaire": [("2016-01-01", None)],
    "carpimko_complementaire": [("1984-01-01", None)],
    "cavp_complementaire": [("2009-06-07", None)],
    "carmf_complementaire": [("2026-07-18", None)],
    # La CNBF : « au premier jour du trimestre civil qui suit » (décret
    # n° 55-413, article 35, supposé avant 1955 ; R. 723-43 en 1985 ; R. 723-44
    # depuis 2004 ; R. 653-8 depuis 2019). Sa complémentaire : « le premier jour
    # du trimestre civil suivant celui au cours duquel la demande a été formulée »
    # (règlement annexé au décret n° 79-316, article 12, puis 17 depuis 2014).
    "cnbf": [("1948-01-01", None)],
    "cnbf_complementaire": [("1979-01-01", None)],
    # L'IGRANTE : « Les droits sont liquidés au premier jour du trimestre civil
    # suivant celui au cours duquel la demande a été formulée » (arrêté du 17
    # février 1960, article 11), jusqu'à l'arrêté du 12 janvier 1967, qui les
    # liquide au premier du mois suivant (article 2).
    "igrante": [("1960-01-01", "1967-02-01")],
    "igrante_tranche_2": [("1960-01-01", "1967-02-01")],
}


def test_les_cinq_caisses_portent_la_date_d_effet_au_trimestre_civil(simulateur):
    """Chaque premier du mois de 1949 à 2040, la période qui liquide une
    pension de ce jour dit si le texte lu la reporte au trimestre civil
    (`effet_au_trimestre_civil`, [depuis, jusqu'à)) ; aucun autre régime ne
    le dit : ce que nul texte lu ne fixe reste au premier du mois."""
    for code, plages in TRIMESTRE_CIVIL.items():
        caisse = simulateur.catalogue[code]
        for annee in range(1949, 2041):
            for mois in range(1, 13):
                jour = f"{annee:04d}-{mois:02d}-01"
                periode = caisse.a_la_date(jour)
                plage = None if periode is None else periode.effet_au_trimestre_civil
                porte = plage is not None and plage[0] <= jour and (
                    plage[1] is None or jour < plage[1])
                attendu = any(depuis <= jour and (jusqu is None or jour < jusqu)
                              for depuis, jusqu in plages)
                assert porte == attendu, (code, jour)
    autres = sorted(regime.code for regime in simulateur.catalogue
                    for ligne in regime.liquidation
                    if ligne["effet_au_trimestre_civil"] is not None)
    assert sorted(set(autres)) == sorted(TRIMESTRE_CIVIL)


#: (statut, naissance, âge du début, âge demandé) : la complémentaire, la date
#: d'effet que son texte lui fixe, et son coefficient, posés à la main.
EFFETS_AU_TRIMESTRE_CIVIL = {
    # CAVOM. Né le 10 mai 1959, 62 ans le 10 mai 2021 : la base le 1er juin,
    # la CAVOM « au plus tôt au premier jour du trimestre civil qui suit » la
    # demande et la cessation, le 1er juillet 2021, à 62 ans, 0,75.
    ("officier_ministeriel", "1959-05-10", "25", "62"):
        ("cavom_complementaire", "2021-07-01", 0.75),
    # Né le 1er mai 1959, que le modèle sert dès le 1er mai : le 1er juillet.
    ("officier_ministeriel", "1959-05-01", "25", "62"):
        ("cavom_complementaire", "2021-07-01", 0.75),
    # Né le 1er mars 1959, servi dès le 1er mars : le 1er avril.
    ("officier_ministeriel", "1959-03-01", "25", "62"):
        ("cavom_complementaire", "2021-04-01", 0.75),
    # CARPIMKO, règlement de 2026, article 7. Né le 10 novembre 1959, entré à
    # 26 ans, demande à 67 ans, en novembre 2026 : le 1er janvier 2027 ; son
    # taux plein à 66 ans et 4 mois, en mars 2026, trois trimestres civils
    # entiers d'ajournement, d'avril à décembre 2026 : 1,0375.
    ("auxiliaire_medical", "1959-11-10", "26", "67"):
        ("carpimko_complementaire", "2027-01-01", 1.0375),
    # Statuts de 1984, article 11. Né le 10 mai 1920, 65 ans le 10 mai 1985 :
    # le 1er juillet 1985, sans coefficient.
    ("auxiliaire_medical", "1920-05-10", "25", "65"):
        ("carpimko_complementaire", "1985-07-01", 1.0),
    # Entre les deux textes, la même phrase. Né le 10 mai 1925, 65 ans le
    # 10 mai 1990 : le 1er juillet 1990, sans coefficient.
    ("auxiliaire_medical", "1925-05-10", "25", "65"):
        ("carpimko_complementaire", "1990-07-01", 1.0),
    # Statuts d'août 2022, article 13. « Mme DUPONT fait sa demande de retraite
    # personnelle des Régimes de Base, Complémentaire et de l'ASV le 5 juillet.
    # Sa retraite prendra effet le 1er octobre », écrit la caisse
    # (https://www.carpimko.com/je-prepare-ma-retraite/mes-regimes-de-retraite/date-de-ma-retraite).
    # Né le 10 mai 1959, entré à 26 ans, 67 ans le 10 mai 2026 : le 1er juillet
    # 2026 ; son taux plein à 66 ans et 4 mois, le 10 septembre 2025, trois
    # trimestres civils entiers d'ajournement, d'octobre 2025 à juin 2026 :
    # 1,0375.
    ("auxiliaire_medical", "1959-05-10", "26", "67"):
        ("carpimko_complementaire", "2026-07-01", 1.0375),
    # CAVP, règlement de 2026, article 14. Né le 10 mai 1960, entré à 21 ans,
    # demande à 67 ans, en mai 2027 : le 1er juillet 2027, sans majoration (un
    # mois et 21 jours au-delà de 67 ans).
    ("pharmacien", "1960-05-10", "21", "67"):
        ("cavp_complementaire", "2027-07-01", 1.0),
    # Statuts du 11 mai 2009, article 14, en vigueur le 7 juin 2009. Né le
    # 10 août 1944, 65 ans le 10 août 2009 : le 1er octobre 2009.
    ("pharmacien", "1944-08-10", "25", "65"):
        ("cavp_complementaire", "2009-10-01", 1.0),
    # CARMF, règlement de 2026, I, article 24. Né le 10 mai 1964, entré à
    # 22 ans, parti à 63 ans : le 1er juillet 2027 ; 62 ans le 10 mai 2026, quatre trimestres
    # du 1er juillet 2026 au 1er juillet 2027, 1,05.
    ("medecin_liberal", "1964-05-10", "22", "63"):
        ("carmf_complementaire", "2027-07-01", 1.05),
    # Né le 10 mars 1964, parti à 63 ans et un mois, en avril 2027 : le
    # 1er juillet 2027 ; 62 ans le 10 mars 2026, cinq trimestres du 1er avril
    # 2026 au 1er juillet 2027, 1,0625.
    ("medecin_liberal", "1964-03-10", "22", "63.0833"):
        ("carmf_complementaire", "2027-07-01", 1.0625),
    # Né le 10 juillet 1959, parti à 67 ans, que le modèle date du 1er août
    # 2026, passé le 18 juillet : le 1er octobre 2026 ; 62 ans le 10 juillet
    # 2021, 65 ans le 10 juillet 2024 : douze trimestres à 1,25 % du
    # 1er octobre 2021, huit à 0,75 % du 1er octobre 2024, 1,21.
    ("medecin_liberal", "1959-07-10", "22", "67"):
        ("carmf_complementaire", "2026-10-01", 1.21),
}

#: Les mêmes clés : la complémentaire que le texte lu ne reporte pas, servie
#: au départ déclaré, avec sa base.
EFFETS_AU_PREMIER_DU_MOIS = {
    # CAVOM. Né le 10 mars 1959 ou le 1er avril 1959 : le 1er avril 2021, qui
    # ouvre un trimestre civil.
    ("officier_ministeriel", "1959-03-10", "25", "62"): "cavom_complementaire",
    ("officier_ministeriel", "1959-04-01", "25", "62"): "cavom_complementaire",
    # Né le 10 mai 1950, parti à 65 ans le 1er juin 2015, avant les statuts
    # de 2016 : la règle d'avant n'est que présumée.
    ("officier_ministeriel", "1950-05-10", "25", "65"): "cavom_complementaire",
    # CARPIMKO. Né le 10 mars 1959, 67 ans en mars 2026 : le 1er avril 2026,
    # qui ouvre un trimestre civil.
    ("auxiliaire_medical", "1959-03-10", "26", "67"): "carpimko_complementaire",
    # CAVP. Né le 10 février 1944, 65 ans en février 2009, avant le 7 juin.
    ("pharmacien", "1944-02-10", "25", "65"): "cavp_complementaire",
    # CARMF. Né le 10 mai 1959, parti à 67 ans le 1er juin 2026, avant le
    # règlement : les statuts d'alors ne sont pas lus sur ce point.
    ("medecin_liberal", "1959-05-10", "22", "67"): "carmf_complementaire",
}


@pytest.fixture(scope="module")
def effets_des_liberaux():
    """Chaque cas, servi par le portage et confronté au
    témoin des servis (``servi_et_fige``)."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_LIBERAL, "statut": cle[0], "naissance": cle[1],
                        "liquidation": cle[3], **({"debut": cle[2]} if cle[2] else {})}}
           for cle in [*EFFETS_AU_TRIMESTRE_CIVIL, *EFFETS_AU_PREMIER_DU_MOIS]]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: servi["actuel"] for cle, servi in servis.items()}


def _coefficient_de(detail: str) -> float:
    import re

    lu = re.search(r"coefficient d(?:'anticipation|e majoration) ([0-9.]+)", detail)
    return float(lu.group(1)) if lu else 1.0


_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
         "septembre", "octobre", "novembre", "décembre")


@pytest.mark.parametrize("cle", EFFETS_AU_TRIMESTRE_CIVIL,
                         ids=["|".join(cle) for cle in EFFETS_AU_TRIMESTRE_CIVIL])
def test_la_complementaire_prend_effet_au_trimestre_civil_qui_suit(
        effets_des_liberaux, cle):
    """« La retraite prend effet au plus tôt au premier jour du trimestre civil
    qui suit le dernier des faits ci-après : - la demande [...] ; - la
    justification de la cessation d'activité » (CAVOM, statuts de 2016,
    article 14, II ; règlement de 2026, article 1er, II) ; « La date d'entrée
    en jouissance de la retraite est fixée au premier jour du trimestre civil
    qui suit la demande » (CARPIMKO, statuts de 1984, article 11, et d'août
    2022, article 13 ; règlement de 2026, article 7) ; « L'entrée en jouissance de la retraite de droits
    propres est fixée au premier jour du trimestre civil qui suit cette
    demande » (CAVP, statuts de 2009 et règlement de 2026, article 14) ; « La
    date d'effet de l'allocation est fixée au premier jour du trimestre civil
    qui suit la réalisation de toutes les conditions d'ouverture des droits »
    (CARMF, règlement de 2026, I, article 24). Jusqu'au 14 novembre 2026, le
    modèle servait ces pensions le premier du mois qui suit l'âge, avec la
    base : un ou deux mois trop tôt. La base, et l'ASV, que son règlement ne
    date pas, restent au départ déclaré : seule la complémentaire dit sa
    date."""
    regime, date, coefficient = EFFETS_AU_TRIMESTRE_CIVIL[cle]
    servi = effets_des_liberaux["|".join(cle)]
    pensions = {p["regime"]: p for p in servi["pensions_par_regime"]}
    [declare, reporte] = dates_et_motifs(servi["departs"])
    assert declare["motif"] == "depart" and declare["date_effet"] < date
    assert reporte == {"date_effet": date, "motif": "trimestre_civil"}
    le_premier = f"servie à partir du 1er {_MOIS[int(date[5:7]) - 1]} {date[:4]}"
    assert [code for code, p in pensions.items() if "servie" in p["detail"]] == [regime]
    assert le_premier in pensions[regime]["detail"]
    assert _coefficient_de(pensions[regime]["detail"]) == pytest.approx(coefficient)


@pytest.mark.parametrize("cle", EFFETS_AU_PREMIER_DU_MOIS,
                         ids=["|".join(cle) for cle in EFFETS_AU_PREMIER_DU_MOIS])
def test_la_complementaire_reste_au_depart_quand_nul_texte_lu_ne_la_reporte(
        effets_des_liberaux, cle):
    """Une date qui ouvre déjà un trimestre civil, ou une pension que le texte
    lu ne date pas : un seul départ, le déclaré."""
    servi = effets_des_liberaux["|".join(cle)]
    pensions = {p["regime"]: p for p in servi["pensions_par_regime"]}
    assert pensions[EFFETS_AU_PREMIER_DU_MOIS[cle]]["montant"] > 0
    assert servi["departs"] == []


@pytest.mark.photo
def test_la_date_d_effet_au_trimestre_civil_se_pose_a_la_main(effets_des_liberaux):
    """Les cas posés des fiches. La pension ne change que de date quand son
    coefficient ne bouge pas : l'officier ministériel, un mois de trop ; le
    pharmacien, 14 548,91 €, un mois, 1 212,41 € ;
    le médecin né le 10 mai 1964, 14 056,14 €, un mois, 1 171,35 €. Elle
    gagne les trimestres du report : le médecin né le 10 mars 1964, deux mois
    de trop, 2 337,68 €, puis 14 026,06 / 1,05 × 1,0625 = 14 193,04 € ; l'auxiliaire
    médical, un mois de trop, puis trois trimestres civils au lieu de deux, 1,0375
    et non 1,025, sur les points que le règlement compte depuis 1956, servis à
    21,48 €, la valeur que la caisse publie en 2026. Depuis le
    20 novembre 2026, la complémentaire des médecins compte ses points de 1996
    à 2026 au prix de la caisse, et non plus au rendement de l'année du
    départ : 16 065,65 € au lieu de 14 056,14 €, et 16 035,56 / 1,05 × 1,0625 =
    16 226,46 € au lieu de 14 193,04 €. Les années 1986 à 1995 se comptent à
    leur tour en points, le forfait à quatre points et la proportionnelle au
    même prix : 17 604,69 €, et 17 564,28 / 1,05 × 1,0625 = 17 773,38 €.
    Depuis le 4 décembre 2026, le forfait de l'année incomplète, celle de
    l'installation comme celle du départ, ne compte qu'au prorata de ses mois :
    17 458,54 €, et 17 491,20 / 1,05 × 1,0625 = 17 699,43 €. Jusqu'au
    31 décembre 2026, l'auxiliaire médical tirait 5 731,57 € de cotisations toutes
    servies à 5,49 %, le rendement de l'année de son départ.
    Depuis le 2 décembre 2026, le pharmacien compte ses 183 trimestres à la
    valeur du trimestre, 328,80 / 4 € en 2026 ramenés aux prix de 2027
    (83,6385 €) : 15 305,85 € au lieu de 14 548,91 €.
    Depuis le 31 décembre 2026, l'officier ministériel ne tient plus que des
    points, à 2,91 € en 2021 (guide 2021 de la caisse), minorés d'un quart à
    62 ans : le test compte ceux de son relevé, et ne pose plus le montant."""
    def montant(cle, regime):
        pensions = effets_des_liberaux[cle]["pensions_par_regime"]
        return {p["regime"]: p for p in pensions}[regime]["montant"]

    officier = effets_des_liberaux["officier_ministeriel|1959-05-10|25|62"]
    [detail] = [p["detail"] for p in officier["pensions_par_regime"]
                if p["regime"] == "cavom_complementaire"]
    points = float(detail.split(" points")[0].replace(",", ""))
    assert "valeur de service 2.91 € × coefficient d'anticipation 0.7500 ;" in detail
    assert montant("officier_ministeriel|1959-05-10|25|62",
                   "cavom_complementaire") == pytest.approx(points * 2.91 * 0.75, abs=0.05)
    assert montant("pharmacien|1960-05-10|21|67",
                   "cavp_complementaire") == pytest.approx(183 * 83.6385, abs=0.01)
    assert montant("medecin_liberal|1964-05-10|22|63",
                   "carmf_complementaire") == pytest.approx(17_458.54, abs=0.01)
    assert montant("medecin_liberal|1964-03-10|22|63.0833",
                   "carmf_complementaire") == pytest.approx(
                       17_491.20 / 1.05 * 1.0625, abs=0.01)
    points = _points_carpimko_au_texte({
        **REQUETE_DE_LIBERAL, "statut": "auxiliaire_medical", "naissance": "1959-11-10",
        "debut": "26", "liquidation": "67"})
    assert montant("auxiliaire_medical|1959-11-10|26|67",
                   "carpimko_complementaire") == pytest.approx(
                       points * 21.48 * 1.0375, rel=1e-4)


def test_la_page_dit_la_complementaire_servie_au_trimestre_civil():
    """Le pharmacien né le 10 mai 1960, parti à 67 ans : la page dit que sa
    complémentaire ne commence que le 1er juillet 2027, et pourquoi."""
    from retraite_notionnelle.web.site import rendre

    page = rendre("/simuler", {**REQUETE_DE_LIBERAL, "statut": "pharmacien",
                               "naissance": "1960-05-10", "debut": "21",
                               "liquidation": "67"})[1]
    assert "Vos pensions ne commencent pas toutes à la\nmême date." in page
    assert "le 1<sup>er</sup> juillet 2027" in page
    assert "au premier jour du trimestre civil qui suit, comme ses statuts le fixent" in page


#: Les points de la complémentaire de la Cipav, au texte. Décret n° 79-262,
#: article 2 : la classe 1 porte attribution de quatre points et la classe 10
#: de quarante jusqu'en 2012 (LEGIARTI000006767473), la classe A de 36 points
#: depuis 2013 (LEGIARTI000026892951) ; depuis 2023 « un nombre de points égal
#: à son montant divisé par le coût d'acquisition du point », 47,40 € en 2024
#: (LEGIARTI000054168526 ; la caisse pose 3 600 € / 47,40 € = 75,9 points).
#: Les points d'avant 2013 ont été multipliés par dix au 1er janvier 2013,
#: quand la valeur du point passait de 25,47 € à 2,60 € : le décret
#: n° 2012-1522 dit la réforme « sans impact pour les points attribués au
#: titre des périodes antérieures » (JORFTEXT000026863128), le facteur dix
#: n'est lu que chez un cabinet (Neovia), réserve que la fiche du régime porte.
#: Installé depuis trois ans au moins : ni la dispense de la première année ni la
#: classe des débuts n'y jouent (`test_cipav_complementaire.py`).
POINTS_DE_LA_CIPAV_AU_TEXTE = {
    (2000, 10_000.0): 4 * 10,
    (2012, 10_000.0): 4 * 10,
    (2012, 300_000.0): 40 * 10,
    (2014, 10_000.0): 36,
    (2024, 40_000.0): 0.09 * 40_000 / 47.40,
}


@pytest.mark.parametrize("annee,revenu", sorted(POINTS_DE_LA_CIPAV_AU_TEXTE))
def test_la_cipav_inscrit_les_points_de_la_classe_du_decret(simulateur, annee, revenu):
    """Une année de cotisation à la complémentaire de la Cipav inscrit les
    points que l'article 2 du décret n° 79-262 attache à sa classe, et non
    une cotisation à servir au rendement de l'année du départ."""
    carriere = _carriere_au_revenu_constant("profession_liberale", annee, revenu)
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    assert _points_de_l_annee(points, "cipav_complementaire", annee) == pytest.approx(
        POINTS_DE_LA_CIPAV_AU_TEXTE[annee, revenu], abs=0.01)


def test_la_cipav_sert_les_points_acquis_a_la_valeur_de_service(simulateur):
    """Article 5-2 du décret n° 79-262 : « Le montant de la pension est égal
    au produit du nombre de points acquis […] par la valeur de service du
    point », 2,89 € en 2026 (fiche pratique 2026 de la caisse). Trois années
    en classe 1 puis A, prises à 67 ans en 2026 : (40 + 40 + 36) × 2,89 €.
    Le moteur portait ces cotisations aux prix et les servait à 6,10 % :
    230,29 €, un tiers de moins."""
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere.depuis_lignes(
        1959, "H", [AnneeCarriere(annee=annee, affiliation="profession_liberale",
                                  revenu=10_000.0, trimestres_valides=4)
                    for annee in (2000, 2012, 2014)],
        age_liquidation=67)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = {p.regime: p for p in resultat.pensions_par_regime}["cipav_complementaire"]
    assert pension.montant == pytest.approx((40 + 40 + 36) * 2.89, abs=0.01), pension.detail


#: Les points de la complémentaire de la CAVOM au texte. Les classes d'abord,
#: de 1979 à 2015.
#: Décret n° 79-265, article 2 : la classe spéciale porte attribution de deux
#: points, chaque classe des points au prorata de son montant (rédaction
#: d'origine, JO du 4 avril 1979, p. 763 : classe B, huit points, minimum
#: obligatoire en 1979) ; depuis 2013, dix-huit points pour la classe
#: spéciale (décret n° 2012-1522), les points d'avant multipliés par dix.
#: 1979 : la classe B, 2 760 F, quatre fois la classe spéciale de 690 F
#: (décret n° 79-329) : 8 × 10 points. 1984, un plafond et un plafond et demi de
#: 1982, l'année du revenu : la classe A, 2 288 F, deux fois 1 144 F, et la classe
#: C, 8 008 F, sept fois (décret n° 84-445) : 4 × 10 et 14 × 10 points ; aucun
#: texte ne donne la borne où commence la classe A, que le modèle met à un demi-
#: plafond environ. 1990, un plafond et demi encore : la classe C, sept fois
#: 1 450 F (décret n° 90-311), 14 × 10 points, la réforme de 1987 ne déplaçant pas
#: l'assuré. 2009, à un et deux plafonds, les cas types de la Direction de la
#: sécurité sociale (COR, séance du 8 avril 2009, document n° 11 bis) : « 2,00 » et
#: « 28,00 » points pour « 420 » et « 5 880 » €.
#: 2014, 47 000 € : la classe de 4 718 €, sept fois 674 € (décret
#: n° 2014-1639) : 7 × 18 points.
#: Depuis 2016, la cotisation de 12,50 % divisée par la « valeur d'achat du
#: point » du décret de l'année : « Le nombre de points de retraite acquis […]
#: est égal au montant de la cotisation divisé par la valeur d'achat du point »
#: (statuts, arrêté du 30 décembre 2015, JORFARTI000031740853 ; règlement de
#: 2026, JORFARTI000054435969). 45,76 € en 2016 (n° 2015-1802, article 2,
#: JORFARTI000031733606), 46,08 € en 2018 (n° 2018-1033, article 1er,
#: JORFARTI000037646709, qui remplace les 45,98 € du n° 2017-730), 53,3641 € en
#: 2024 (n° 2024-1214, article 6, JORFARTI000050854377), 55,1390 € en 2026
#: (n° 2026-1179, article 11, JORFARTI000055260101).
POINTS_DE_LA_CAVOM_AU_TEXTE = {
    (1979, 30_000.0): 8 * 10,
    (1984, 12_504.0): 4 * 10,
    (1984, 18_756.0): 14 * 10,
    (1990, 27_627.0): 14 * 10,
    (2009, 34_308.0): 2 * 10,
    (2009, 68_616.0): 28 * 10,
    (2014, 47_000.0): 7 * 18,
    (2016, 40_000.0): 0.125 * 40_000 / 45.76,
    (2018, 50_000.0): 0.125 * 50_000 / 46.08,
    (2024, 60_000.0): 0.125 * 60_000 / 53.3641,
    (2025, 60_000.0): 0.125 * 60_000 / 54.4317,
}


def _carriere_de_l_officier_ministeriel(annees_et_revenus):
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    return Carriere.depuis_lignes(
        1959, "H", [AnneeCarriere(annee=annee, affiliation="officier_ministeriel",
                                  revenu=revenu, trimestres_valides=4)
                    for annee, revenu in annees_et_revenus],
        age_liquidation=67)


@pytest.mark.parametrize("annee,revenu", sorted(POINTS_DE_LA_CAVOM_AU_TEXTE))
def test_la_cavom_inscrit_les_points_de_la_classe_du_decret(simulateur, annee, revenu):
    """Une année à la complémentaire de la CAVOM inscrit les points que le
    texte lui donne — ceux que l'article 2 du décret n° 79-265 attache à sa
    classe jusqu'en 2015, la cotisation divisée par la valeur d'achat du décret
    ensuite —, et non une cotisation servie au rendement de 2016."""
    carriere = _carriere_au_revenu_constant("officier_ministeriel", annee, revenu)
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    assert _points_de_l_annee(points, "cavom_complementaire", annee) == pytest.approx(
        POINTS_DE_LA_CAVOM_AU_TEXTE[annee, revenu], abs=0.01)


def test_la_cavom_range_l_assure_sur_le_revenu_de_l_avant_derniere_annee(simulateur):
    """« Cotisations […] par tranches au revenu professionnel net provenant de
    l'activité libérale afférente à l'année « n-2 » » (CNAVPL, document n° 11 de
    la séance du COR du 8 avril 2009, annexe 2). 60 000 € en 2010, 90 000 €
    ensuite : l'exercice 2012 est rangé sur les 60 000 € de 2010, la classe de
    vingt points d'alors, deux cents d'aujourd'hui, et non la dernière, de
    quarante. Qui débute en 2010 n'a pas de revenu en 2008 : la classe spéciale."""
    carriere = _carriere_de_l_officier_ministeriel(
        [(2010, 60_000.0), (2011, 90_000.0), (2012, 90_000.0)])
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    assert [_points_de_l_annee(points, "cavom_complementaire", annee)
            for annee in (2010, 2011, 2012)] == pytest.approx([20, 20, 200], abs=0.01)


@pytest.mark.parametrize("annee", [1982, 1986, 1988, 1995, 2005])
@pytest.mark.parametrize("statut,regime,plafonds,points", [
    ("officier_ministeriel", "cavom_complementaire", 1.2, 8 * 10),
    ("officier_ministeriel", "cavom_complementaire", 1.5, 14 * 10),
    ("expert_comptable", "cavec_complementaire", 0.9, 48 * 5),
    ("expert_comptable", "cavec_complementaire", 1.2, 60 * 5),
    ("expert_comptable", "cavec_complementaire", 1.5, 84 * 5),
])
def test_un_revenu_qui_suit_le_plafond_garde_sa_classe(
        simulateur, statut, regime, plafonds, points, annee):
    """Les seules bornes connues d'avant 2014, celles de 2009, rangent des revenus
    de 2007 : à la CAVOM, 1,2 plafond de 2007 va en classe B, 1,5 en classe C ; à la
    CAVEC, 0,9 va dans la deuxième des huit classes, 1,2 dans la troisième, 1,5 dans
    la quatrième (COR, séance du 8 avril 2009, document n° 11 bis), qui prennent la
    suite des classes 4, 5 et 7 d'avant. Ramenées au plafond de l'exercice, elles
    rangeaient plus bas l'assuré dont le revenu suivait pourtant le plafond, que
    l'inflation montait de 36 % de 1980 à 1982."""
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    plafond = _plafond()
    carriere = Carriere.depuis_lignes(
        annee - 66, "H", [AnneeCarriere(annee=a, affiliation=statut,
                                        revenu=plafonds * plafond(a), trimestres_valides=4)
                          for a in range(annee - 3, annee + 1)],
        age_liquidation=67)
    acquis = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    assert _points_de_l_annee(acquis, regime, annee) == pytest.approx(points, abs=0.05)


def _plafond():
    """Le plafond annuel de la sécurité sociale, en euros."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.chargement import charger_serie_annuelle

    return charger_serie_annuelle(
        RACINE_DONNEES / "reference" / "macro" / "plafond_securite_sociale.csv",
        colonne_valeur="pass_eur", nom="pass")


def test_la_cavom_sert_les_points_a_la_valeur_de_service(simulateur):
    """« Le montant annuel de la retraite est égal au nombre des points acquis
    par l'affilié multiplié par la valeur de service du point »
    (JORFARTI000054435969) : 3,3745 € en 2026 (guide 2026 de la caisse). Sept
    années prises à 67 ans en 2026 : 80 + 20 + 18 = 118 points des classes de
    1979, la B, obligatoire, de 1984 et de 2014, la spéciale, sans revenu
    l'avant-dernière année ; et 109,27 + 135,64 + 140,55 + 137,79 = 523,25 depuis
    2016, chacun arrêté « à la deuxième décimale par excès », soit
    641,25 × 3,3745 € = 2 163,90 €. Le moteur, qui n'arrondit pas, en est à six
    centimes ; il servait ces cotisations au rendement de 2016, 6,12 %, aux
    prix."""
    carriere = _carriere_de_l_officier_ministeriel(
        [(1979, 30_000.0), (1984, 15_184.0), (2014, 47_000.0), (2016, 40_000.0),
         (2018, 50_000.0), (2024, 60_000.0), (2025, 60_000.0)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = {p.regime: p for p in resultat.pensions_par_regime}["cavom_complementaire"]
    assert pension.montant == pytest.approx(
        (118 + 109.27 + 135.64 + 140.55 + 137.79) * 3.3745, abs=0.15), pension.detail


def _carriere_au_revenu_constant(statut: str, annee: int, revenu: float):
    """Le même revenu les quatre années qui finissent à ``annee``, et un départ à
    67 ans l'année suivante : ni la classe ni l'assiette ne dépendent de l'année
    de revenu que le texte retient."""
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    return Carriere.depuis_lignes(
        annee - 66, "H", [AnneeCarriere(annee=a, affiliation=statut, revenu=revenu,
                                        trimestres_valides=4)
                          for a in range(annee - 3, annee + 1)],
        age_liquidation=67)


#: Les points de la complémentaire de la CAVEC, au texte et chez la caisse.
#: Jusqu'en 2008, l'ancienne grille : la classe 4 y vaut 48 points (décret
#: n° 53-506, article 2, versions de 1980 et de 1987, LEGIARTI000006770087 et
#: ...088), que la grille de 2009 a multipliés par cinq — le décret
#: n° 2008-1303 appelle 2 262 € en 2008 pour ces 48 points, soit 9,43 € le
#: point d'aujourd'hui, et le n° 2009-1635 480 € en 2009, soit 10 €. 1995, un
#: plafond et demi : la classe 7, 84 points. 1970, une rédaction que nul texte lu
#: ne dit entre celle de 1953, « l'une des classes I à V, de 12 à 60 points »
#: (fac-similé du JO du 24 mai 1953), et celle de 1980 : la classe 5 au plus.
#: 2009 : les trois cas types de la Direction de la sécurité sociale, à un
#: demi, un et deux plafonds (COR, séance du 8 avril 2009, document n° 11 bis,
#: « Tableau comparatif des cotisations […] et droits acquis » : « 180,00 »,
#: « 284,00 », « 708,00 » points ; « Montant de la cotisation » 1 802, 2 843 et
#: 7 087 €). 2016 : 70 000 €, classe E, « 708 pts » (guide annuel 2016 de la
#: caisse). 2025 et 2026 : les grilles de la caisse (cavec.fr, 24 avril 2025 et
#: 6 mai 2026).
POINTS_DE_LA_CAVEC = {
    (1970, 50_000.0): 60 * 5,
    (1990, 10_000.0): 48 * 5,
    (1995, 35_660.0): 84 * 5,
    (2000, 200_000.0): 216 * 5,
    (2008, 10_000.0): 48 * 5,
    (2009, 17_154.0): 180,
    (2009, 34_308.0): 284,
    (2009, 68_616.0): 708,
    (2016, 70_000.0): 708,
    (2025, 40_000.0): 284,
    (2026, 50_000.0): 498,
}


@pytest.mark.parametrize("annee,revenu", sorted(POINTS_DE_LA_CAVEC))
def test_la_cavec_inscrit_les_points_de_la_classe(simulateur, annee, revenu):
    """« Le montant de la retraite est égal au nombre de points acquis par
    l'intéressé multiplié par la valeur du point » (statuts de 2008, article
    3.12, JORFARTI000018197778) : une année inscrit les points de sa classe, et
    non une cotisation servie au rendement de 2026, 8,33 %."""
    carriere = _carriere_au_revenu_constant("expert_comptable", annee, revenu)
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    assert _points_de_l_annee(points, "cavec_complementaire", annee) == pytest.approx(
        POINTS_DE_LA_CAVEC[annee, revenu], abs=0.05)


def test_la_cavec_sert_les_points_a_la_valeur_du_point(simulateur):
    """Dix-sept ans à 40 000 €, de 2009 à 2025, et le départ en 2026. Le revenu
    « de l'avant-dernière année » (statuts de 2008, article 3.4) manque les deux
    premières : la classe A, 48 points ; puis quinze années de classe C, 284
    points : 40 000 € tient toujours entre ses bornes, de 31 100 à 43 000 € en
    2009, de 32 350 à 44 790 € depuis 2017. Soit 4 356 points, servis 1,3850 €
    (cavec.fr, 6 mai 2026, « valeur du point servi en 2026 : 1,3850 € ») :
    6 033,06 €, majorés de 1,25 % par trimestre après 65 ans (statuts,
    LEGIARTI000054437585), huit trimestres à 67 ans : 6 636,37 €."""
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere.depuis_lignes(
        1959, "H", [AnneeCarriere(annee=a, affiliation="expert_comptable",
                                  revenu=40_000.0, trimestres_valides=4)
                    for a in range(2009, 2026)],
        age_liquidation=67)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = {p.regime: p for p in resultat.pensions_par_regime}["cavec_complementaire"]
    assert pension.montant == pytest.approx(
        (2 * 48 + 15 * 284) * 1.3850 * 1.10, abs=0.05), pension.detail


@pytest.mark.parametrize("annee,francs", [
    (1980, 16_860), (1981, 19_140), (1982, 21_960), (1983, 23_820),
])
def test_la_cavec_appelle_la_classe_15_au_montant_du_decret(simulateur, annee, francs):
    """La plus haute classe de 1980 à 1983, « Classe 15 correspondant à 180
    points », au montant que chiffre le décret de l'exercice (n° 80-439, article
    2 ; n° 81-828, 82-674 et 83-619, article 1er, aux fac-similés). Le modèle
    ramenait celui de 1984 au plafond, 10 % trop bas en 1980."""
    carriere = _carriere_au_revenu_constant("expert_comptable", annee, 200_000.0)
    droits = releve.construire(simulateur.scenario_actuel, carriere).droits
    assert _points_de_l_annee(droits.points, "cavec_complementaire", annee) == (
        pytest.approx(180 * 5, abs=0.1))
    prix = {int(a): v for a, v in _table_des_points("cavec_complementaire", "salaire_reference")}
    assert prix[annee] * 180 * 5 == pytest.approx(francs / 6.55957, rel=1e-5)


def _table_des_points(regime: str, mesure: str) -> list[tuple[str, float]]:
    """Les lignes de ``valeurs_point.csv`` d'un régime et d'une mesure."""
    import csv

    from retraite_notionnelle.config import RACINE_DONNEES

    chemin = RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv"
    with chemin.open(encoding="utf-8") as table:
        return [(ligne["annee"], float(ligne["valeur"]))
                for ligne in csv.DictReader(t for t in table if not t.startswith("#"))
                if (ligne["regime"], ligne["mesure"]) == (regime, mesure)]


#: Les points de la complémentaire de la CAVAMAC : 6,30 % des commissions de
#: l'année précédente, « taux de calcul des points », divisés par le
#: coefficient de référence, « prix d'achat du point » (statuts de 2011,
#: JORFARTI000024270173). 2009 : les cas types de la Direction de la sécurité
#: sociale (COR, séance du 8 avril 2009, document n° 11 bis), 167,21, 334,43 et
#: 668,85 points pour 17 154, 34 308 et 68 616 €. 2018 : 6,966 € (COR, séance du
#: 20 décembre 2018, document n° 7). 2025 : l'exemple de la caisse
#: (« Calculer rapidement l'ordre de grandeur de mes retraites »), 300 000 € de
#: commissions, « environ […] 952 € » de droits à 0,4082 € le point. 2026 :
#: 8,1806 € (fiche des paramètres de la caisse).
POINTS_DE_LA_CAVAMAC = {
    (2009, 17_154.0): 167.21,
    (2009, 34_308.0): 334.43,
    (2009, 68_616.0): 668.85,
    (2018, 100_000.0): 6_300 / 6.966,
    (2025, 300_000.0): 952.5 / 0.4082,
    (2026, 100_000.0): 6_300 / 8.1806,
}


@pytest.mark.parametrize("annee,commissions", sorted(POINTS_DE_LA_CAVAMAC))
def test_la_cavamac_achete_ses_points_au_prix_de_l_annee(simulateur, annee, commissions):
    """« Le montant de la retraite est égal au nombre de points acquis multiplié
    par la valeur du point » : une année inscrit des points, et non une
    cotisation servie au rendement de 5,04 %, aux prix. Le modèle tire les
    commissions du revenu, multiplié par 2,387."""
    carriere = _carriere_au_revenu_constant(
        "agent_general_assurance", annee, commissions / 2.387)
    points = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    assert _points_de_l_annee(points, "cavamac_complementaire", annee) == pytest.approx(
        POINTS_DE_LA_CAVAMAC[annee, commissions], rel=1e-3)


def test_la_cavamac_sert_les_points_a_la_valeur_de_service(simulateur):
    """Quatre ans à 100 000 € de commissions, de 2022 à 2025, et le départ en
    2026, à 67 ans, le taux plein. Le premier exercice est assis sur le plafond,
    41 136 € (décret n° 67-1169, article 2), au prix que rend la valeur de service
    de 2022, 0,3653 € (rapport annuel 2025 de la caisse), à 5,04 % ; les suivants,
    sur les commissions de l'année d'avant : 6 300 € divisés par 7,597, 7,9246 et
    8,0992 €. Soit 357,56 + 829,27 + 794,99 + 777,85 = 2 759,67 points, servis
    0,4123 € : 1 137,81 €. Le modèle servait ces cotisations à 5,04 %, revalorisées
    aux prix."""
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere.depuis_lignes(
        1959, "H", [AnneeCarriere(annee=a, affiliation="agent_general_assurance",
                                  revenu=100_000.0 / 2.387, trimestres_valides=4)
                    for a in range(2022, 2026)],
        age_liquidation=67)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = {p.regime: p for p in resultat.pensions_par_regime}["cavamac_complementaire"]
    points = (41_136 * 0.063 / (0.3653 / 0.0504)
              + 6_300 / 7.597 + 6_300 / 7.9246 + 6_300 / 8.0992)
    assert points == pytest.approx(2_759.67, abs=0.01)
    assert pension.montant == pytest.approx(points * 0.4123, abs=0.05), pension.detail


#: Né le 15 décembre 1960, libéral depuis ses vingt ans : l'âge légal de sa
#: génération, 62 ans, le 15 décembre 2022, la durée requise atteinte la même
#: année ; la surcote court du 1er janvier 2023. Le jour se déclare : né un 1er,
#: il partirait dès le 1er décembre 2022 (R. 351-37), et les âges de départ
#: tomberaient un mois plus tôt, sur d'autres trimestres. (âge de départ, coefficient
#: posé à la main depuis R. 643-8, « 0,75 % par trimestre accompli avant le
#: 1er septembre 2023 et […] 1,25 % par trimestre accompli à compter de la même
#: date », LEGIARTI000047985850.)
SURCOTE_DES_LIBERAUX_EN_2023 = {
    # Pension du 1er janvier 2023 : aucun trimestre accompli après l'âge.
    62.0: None,
    # Du 1er octobre 2023 : trois trimestres, de janvier à septembre.
    62.75: "1.0225",
    # Du 1er janvier 2024 : les trois premiers trimestres de 2023 à 0,75 %, le
    # quatrième à 1,25 %, l'exemple de la CARMF (« Soit pour 2023 : 3 x 0,75 %
    # + 1 x 1,25 % = 3,50 % », diapositive 6, septembre 2023).
    63.0: "1.0350",
    # Du 1er janvier 2025 : huit trimestres, 3 × 0,75 % + 5 × 1,25 %.
    64.0: "1.0850",
}


@pytest.mark.parametrize("liquidation,coefficient", sorted(SURCOTE_DES_LIBERAUX_EN_2023.items()))
def test_la_surcote_des_liberaux_garde_0_75_aux_trimestres_d_avant_septembre_2023(
        simulateur, liquidation, coefficient):
    """La base des libéraux servait 1,25 % à tous les trimestres de surcote
    des pensions de 2024, et comptait l'année entière des 62 ans : 1,1125 au
    lieu de 1,085 pour huit trimestres de 2023 et 2024. Le trimestre de
    juillet à septembre 2023, que la date du texte coupe, est à 0,75 % : c'est
    le compte de la CARMF et du guide 2024 de la CNAVPL (« 1,25% par
    trimestre civil supplémentaire travaillé à partir du 1er septembre
    2023 »), aucune circulaire ne le disant en toutes lettres."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=12, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation="profession_liberale", age_debut=20.0,
                        niveau_salaire=1.5)],
        age_liquidation=liquidation, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    base = {p.regime: p for p in resultat.pensions_par_regime}["cnavpl"]
    if coefficient is None:
        assert "majoration" not in base.detail, base.detail
    else:
        assert base.detail.endswith(f"coefficient de majoration {coefficient}"), base.detail
