"""Les taux pleins par catégorie de L. 351-8 (action 138, étape 17).

L'ancien déporté ou interné (3°), la mère de famille ouvrière (4°), le
travailleur manuel d'avant 1983 (décret n° 45-0179, article 70-2, a) et
l'ancien combattant ou prisonnier de guerre (5° ; D. 351-2) ont le taux plein
sans la durée requise — avant le 1er avril 1983, le taux de soixante-cinq ans
dès soixante ans —, et leurs complémentaires suivent (fiches ``taux_plein_*`` ;
``moteur/js/droit/categories.js``).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import ErreurSite, rendre

from facade import Carriere, Simulateur, categories, commun

from outils_pont import refus_de_la_saisie, saisie_du_portage

RACINE = Path(__file__).resolve().parents[1]
FRANCS_PAR_EURO = 6.55957


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _regle(simulateur, nom: str, date: str) -> dict:
    return simulateur.scenario_actuel.fiches_datees.regle(nom, date)


def _pensions(simulateur, naissance: int, debut: float, age: float, sexe: str = "H",
              enfants: int = 0, niveau: float = 1.0, **invalidite) -> dict:
    """Les pensions d'une carrière d'un seul métier, salariée du privé, avec les
    titres que la saisie déclarerait."""
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, sexe=sexe, affiliation="salarie_prive_non_cadre",
        age_debut=debut, age_liquidation=age, niveau_salaire=niveau,
        nombre_enfants=enfants, invalidite=invalidite or None)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {p.regime: p for p in resultat.pensions_par_regime}


# -- les fiches ----------------------------------------------------------------

def test_les_fiches_datent_chaque_categorie(simulateur):
    """Les déportés depuis le 1er mai 1965, dès soixante ans, puis dès l'âge légal
    en 1983 ; les mères ouvrières et les travailleurs manuels depuis le 1er
    juillet 1976 ; les anciens combattants depuis 1974."""
    deportes = categories.FICHE_DES_DEPORTES
    assert not _regle(simulateur, deportes, "1965-04-01")["existe"]
    assert _regle(simulateur, deportes, "1965-05-01")["age"] == 60
    assert _regle(simulateur, deportes, "1983-04-01")["age"] == categories.AGE_LEGAL
    meres = categories.FICHE_DES_MERES_OUVRIERES
    assert not _regle(simulateur, meres, "1976-06-01")["existe"]
    for date in ("1976-07-01", "2026-03-01"):
        regle = _regle(simulateur, meres, date)
        assert (regle["enfants"], regle["trimestres"]) == (3, 120)
    manuels = categories.FICHE_DES_TRAVAILLEURS_MANUELS
    assert [_regle(simulateur, manuels, d)["trimestres"]
            for d in ("1976-07-01", "1977-06-01", "1977-07-01")] == [172, 172, 164]
    assert not _regle(simulateur, manuels, "1983-04-01")["existe"]
    combattants = categories.FICHE_DES_ANCIENS_COMBATTANTS
    assert not _regle(simulateur, combattants, "1973-12-01")["existe"]
    assert _regle(simulateur, combattants, "1974-06-01")["age_minimum"] == 63


def _age_combattant(simulateur, date: str, naissance: int, mois: int,
                    regime: str = "regime_general") -> float | None:
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=62)
    regle = _regle(simulateur, categories.FICHE_DES_ANCIENS_COMBATTANTS, date)
    return categories.age_des_anciens_combattants(
        simulateur.scenario_actuel, regle, carriere, mois, regime)


@pytest.mark.parametrize("mois, age", [(5, None), (6, 64), (17, 64), (18, 63), (30, 62),
                                       (42, 61), (54, 60), (120, 60)])
def test_les_paliers_du_decret_de_1974(simulateur, mois, age):
    """« Soixante-quatre ans pour ceux dont la durée de captivité et des services
    militaires en temps de guerre a été de six à dix-sept mois » … « Soixante ans
    […] d'au moins cinquante-quatre mois » (décret n° 74-54 ; D. 351-2)."""
    assert _age_combattant(simulateur, "1990-01-01", 1925, mois) == age


@pytest.mark.parametrize("naissance, mois, age", [
    # « il était ajouté à chaque âge de départ AC/PG prévu à l'article D351-2 CSS
    # deux années de plus » (circulaire Cnav n° 2024-29) : à la génération 1955,
    # dont l'âge légal est de 62 ans ; rien à celle de 1950, de 60 ans.
    (1955, 54, 62), (1955, 6, 66), (1950, 54, 60), (1950, 6, 64),
])
def test_la_caisse_ajoutait_deux_ans_depuis_2010(simulateur, naissance, mois, age):
    assert _age_combattant(simulateur, "2020-01-01", naissance, mois) == pytest.approx(age)


def test_les_deux_ans_ne_sont_que_de_la_cnav(simulateur):
    """La circulaire dit la pratique de la caisse des salariés ; D. 351-2 ne l'écrit pas :
    l'avocat et le libéral ont l'âge du décret."""
    for regime in ("cnavpl", "cnbf", "cnbf_complementaire"):
        assert _age_combattant(simulateur, "2020-01-01", 1955, 6, regime) == 64


@pytest.mark.parametrize("naissance, mois, age", [
    # Le tableau de la circulaire Cnav n° 2024-29 : 66, 65, 64 ans ; 63 ans à qui
    # est né avant 1965, l'âge légal sinon ; l'âge légal dès cinquante-quatre mois,
    # celui que le dépôt donne à la génération (« 64 ans à terme »).
    (1960, 6, 66), (1960, 18, 65), (1960, 30, 64), (1960, 42, 63), (1966, 42, "legal"),
    (1960, 54, "legal"), (1966, 54, "legal"),
])
def test_le_decret_de_2024_suit_le_tableau_de_la_cnav(simulateur, naissance, mois, age):
    if age == "legal":
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=20, age_liquidation=62)
        age = categories.age_legal(simulateur.scenario_actuel, carriere)
    assert _age_combattant(simulateur, "2026-03-01", naissance, mois) == pytest.approx(age)


# -- le taux --------------------------------------------------------------------

def test_l_ancien_deporte_a_le_taux_plein_sans_la_duree(simulateur):
    """Parti à soixante ans en 2010 avec trente ans d'assurance : 33,75 % sans la
    carte, 50 % avec ; l'Arrco le suit, sans coefficient d'anticipation."""
    sans = _pensions(simulateur, 1950, 30, 60)
    avec = _pensions(simulateur, 1950, 30, 60, deporte=True)
    assert "taux 33.750%" in sans["regime_general"].detail
    assert "taux 50.000%" in avec["regime_general"].detail
    assert "anticipation" in sans["arrco"].detail
    assert "anticipation" not in avec["arrco"].detail


def test_l_ancien_combattant_a_le_taux_plein_a_l_age_de_ses_mois(simulateur):
    """Trente mois de services en Algérie : le taux plein à soixante-deux ans en
    2002, sans les 160 trimestres ; à soixante et un ans, la décote."""
    a_62 = _pensions(simulateur, 1940, 24, 62, mois_de_guerre=30)["regime_general"]
    a_61 = _pensions(simulateur, 1940, 24, 61, mois_de_guerre=30)["regime_general"]
    assert "taux 50.000%" in a_62.detail
    assert "taux 50.000%" not in a_61.detail


def test_la_mere_ouvriere_de_trois_enfants_a_le_taux_plein(simulateur):
    """Trente ans d'assurance, majoration pour enfants comprise, trois enfants, un
    travail ouvrier : le taux plein à l'âge légal ; sans le travail ouvrier, ou
    avec deux enfants, la décote."""
    ouvriere = _pensions(simulateur, 1960, 30, 62, sexe="F", enfants=3,
                         travail_manuel="ouvrier")
    employee = _pensions(simulateur, 1960, 30, 62, sexe="F", enfants=3)
    deux = _pensions(simulateur, 1960, 30, 62, sexe="F", enfants=2,
                     travail_manuel="ouvrier")
    assert "taux 50.000%" in ouvriere["regime_general"].detail
    assert "taux 50.000%" not in employee["regime_general"].detail
    assert "taux 50.000%" not in deux["regime_general"].detail
    assert "anticipation" not in ouvriere["arrco"].detail


def test_le_travailleur_manuel_de_1978(simulateur):
    """Né en 1918, au travail dès quinze ans, assurances sociales d'avant 1945
    comprises : quarante-cinq ans d'assurance et un travail pénible lui donnent en
    1978 le taux de soixante-cinq ans dès soixante ans, 50 % au lieu de 25 %."""
    sans = _pensions(simulateur, 1918, 15, 60)["regime_general"]
    avec = _pensions(simulateur, 1918, 15, 60, travail_manuel="penible")["regime_general"]
    ouvrier = _pensions(simulateur, 1918, 15, 60, travail_manuel="ouvrier")["regime_general"]
    assert "taux 25.000%" in sans.detail
    assert "taux 50.000%" in avec.detail
    assert "taux 25.000%" in ouvrier.detail


# -- quarante et un ans dès le décret du 22 juillet 1977 --------------------------

def test_la_duree_des_travailleurs_manuels_passe_a_quarante_et_un_ans_en_juillet_1977(
        simulateur):
    """Décret n° 77-844 du 22 juillet 1977 (JO du 27 juillet 1977, p. 3932),
    article 1er : « A l'article 70-2 du décret du 29 décembre 1945 susvisé, les
    mots : « quarante-deux ans d'assurance » sont remplacés par les mots :
    « quarante et un ans d'assurance » », sans date propre. Le décret n° 76-404
    (JO du 12 mai 1976, p. 2832) avait écrit quarante-deux ans, et : « pour les
    pensions prenant effet avant le 1er juillet 1977, la durée d'assurance
    prévue au a est portée à quarante-trois ans ». Soit, en trimestres, 43 × 4 =
    172, 42 × 4 = 168, 41 × 4 = 164. Le décret n° 78-318 (JO du 16 mars 1978,
    p. 1106) ne change, au a de l'article 70-2, que l'alinéa de L. 332 qu'il
    vise : rien ne bouge le 16 mars 1978, où le modèle plaçait les quarante et
    un ans.

    Au texte, la pension du 1er juillet 1977, d'avant la publication, relève
    des quarante-deux ans du décret n° 76-404. La caisse lui sert pourtant les
    quarante et un : la durée « a été réduite, par le décret du 22 juillet 1977,
    de 43 à 41 ans pour les pensions attribuées depuis le 1er juillet 1977 »
    (lettre ministérielle n° 1053 AG/78 du 27 novembre 1978). Le scénario 1
    suit la caisse : les quarante-deux ans ne tiennent aucune pension."""
    attendus = {
        "1977-06-01": 172,  # la dernière pension « prenant effet avant le 1er juillet 1977 »
        "1977-07-01": 164,  # « pour les pensions attribuées depuis le 1er juillet 1977 »
        "1977-07-26": 164,  # la veille de la publication du décret n° 77-844
        "1977-07-27": 164,  # le jour où il paraît
        "1977-08-01": 164,  # la première pension qui prend effet après lui
        "1978-01-01": 164,
        "1978-03-01": 164,
        "1978-03-15": 164,  # la veille du décret n° 78-318 comme son jour
        "1978-03-16": 164,
        "1983-03-01": 164,  # la dernière avant l'ordonnance n° 82-270
    }
    manuels = categories.FICHE_DES_TRAVAILLEURS_MANUELS
    lus = {date: _regle(simulateur, manuels, date)["trimestres"] for date in attendus}
    assert lus == attendus


def _a_soixante_ans(simulateur, naissance: int, mois: int, debut: float, niveau: float = 1.0,
                    travail: str | None = "penible",
                    affiliation: str = "salarie_prive_non_cadre"):
    """L'assuré né le 15 du mois, au travail à l'âge ``debut``, qui part à
    soixante ans, le 1er du mois suivant : la date d'effet de sa pension, le
    résultat et ses pensions par régime."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=affiliation, age_debut=debut, niveau_salaire=niveau)],
        age_liquidation=60.0, macro=simulateur.macro,
        invalidite={"travail_manuel": travail} if travail else None)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return (commun.date_d_effet(carriere), resultat,
            {p.regime: p for p in resultat.pensions_par_regime})


def test_le_travailleur_manuel_de_quarante_et_un_ans_a_le_taux_plein_en_janvier_1978(
        simulateur):
    """L'exemple tiré de la lecture du Journal officiel. Né le 15 décembre 1917,
    au travail à dix-neuf ans : quarante et une années civiles entières, de
    1937 à 1977, soit 164 trimestres ; soixante ans, pension du 1er janvier
    1978 ; salaire annuel moyen de 30 000 F. Le décret n° 77-844 lui donne
    depuis l'été 1977 « le taux normalement applicable à soixante-cinq ans »,
    50 %, pour la durée entière de l'époque (150 trimestres sur 150) :

        30 000 F × 50 % × 150/150 = 15 000 F par an (2 286,74 €).

    Sans le travail pénible, il a le taux de soixante ans, 25 % : 7 500 F
    (1 143,37 €). Le modèle, qui tenait les quarante-deux ans jusqu'au 16 mars
    1978, servait 7 500 F à l'un comme à l'autre.

    Le salaire annuel moyen est proportionnel au niveau de salaire tant que le
    salaire reste sous le plafond : le niveau se règle sur l'assuré sans titre,
    servi à 25 %."""
    _, _, etalon = _a_soixante_ans(simulateur, 1917, 12, 19.0, niveau=0.5, travail=None)
    moyen = etalon["regime_general"].montant / 0.25
    niveau = 0.5 * (30_000 / FRANCS_PAR_EURO) / moyen

    effet, sans_titre, pensions = _a_soixante_ans(simulateur, 1917, 12, 19.0, niveau, None)
    assert (effet, sans_titre.trimestres_valides) == ("1978-01-01", 164)
    assert sans_titre.taux_liquidation == pytest.approx(0.25)
    assert pensions["regime_general"].montant == pytest.approx(7_500 / FRANCS_PAR_EURO)

    effet, manuel, pensions = _a_soixante_ans(simulateur, 1917, 12, 19.0, niveau)
    assert (effet, manuel.trimestres_valides) == ("1978-01-01", 164)
    assert manuel.taux_liquidation == pytest.approx(0.50)
    assert pensions["regime_general"].montant == pytest.approx(15_000 / FRANCS_PAR_EURO)


@pytest.mark.parametrize("affiliation, regime", [
    ("salarie_prive_non_cadre", "regime_general"),
    # Article 2 du décret : les mêmes mots au a de l'article 55-2 du décret
    # n° 50-1225 du 21 septembre 1950, pour les salariés agricoles.
    ("salarie_agricole", "msa_salaries"),
])
def test_les_quarante_et_un_ans_valent_des_la_pension_de_juillet_1977(
        simulateur, affiliation, regime):
    """164 trimestres à soixante ans, un travail pénible. La pension du 1er
    juillet 1977, que la caisse sert à quarante et un ans (lettre ministérielle
    du 27 novembre 1978), a le taux de soixante-cinq ans, 50 %, comme celle du
    1er août 1977, la première à prendre effet après la publication du décret
    n° 77-844 le 27 juillet : le double de celle de l'assuré sans titre, à
    salaire annuel moyen égal. Le modèle servait 25 % à la pension de juillet,
    à quarante-deux ans.

    L'assuré est à mi-salaire : au salaire moyen, sa pension à 50 % passerait
    le maximum des pensions, la moitié du plafond (43 320 F en 1977, soit
    21 660 F), qui la retiendrait sous le double."""
    for mois, date in ((6, "1977-07-01"), (7, "1977-08-01")):
        effet, manuel, pensions = _a_soixante_ans(simulateur, 1917, mois, 19.0, niveau=0.5,
                                                  affiliation=affiliation)
        assert (effet, manuel.trimestres_valides) == (date, 164)
        assert manuel.taux_liquidation == pytest.approx(0.50)
        assert "taux 50.000%" in pensions[regime].detail
        _, _, sans_titre = _a_soixante_ans(simulateur, 1917, mois, 19.0, niveau=0.5,
                                           travail=None, affiliation=affiliation)
        assert "taux 25.000%" in sans_titre[regime].detail
        assert pensions[regime].montant == pytest.approx(2 * sans_titre[regime].montant)


def test_le_travailleur_manuel_de_quarante_et_un_ans_a_le_taux_plein_en_juillet_1977(
        simulateur):
    """Né le 15 juin 1917, au travail à dix-neuf ans : 164 trimestres ; soixante
    ans, pension du 1er juillet 1977 ; salaire annuel moyen de 30 000 F. La
    caisse lui sert les quarante et un ans « pour les pensions attribuées depuis
    le 1er juillet 1977 » (lettre ministérielle n° 1053 AG/78 du 27 novembre
    1978), et le taux de soixante-cinq ans, 50 %, pour la durée entière de
    l'époque (150 trimestres sur 150) :

        30 000 F × 50 % × 150/150 = 15 000 F par an (2 286,74 €).

    Le modèle, qui lui demandait les quarante-deux ans du décret n° 76-404,
    servait le taux de soixante ans, 25 %, comme à l'assuré sans titre :
    7 500 F (1 143,37 €)."""
    _, _, etalon = _a_soixante_ans(simulateur, 1917, 6, 19.0, niveau=0.5, travail=None)
    moyen = etalon["regime_general"].montant / 0.25
    niveau = 0.5 * (30_000 / FRANCS_PAR_EURO) / moyen

    effet, sans_titre, pensions = _a_soixante_ans(simulateur, 1917, 6, 19.0, niveau, None)
    assert (effet, sans_titre.trimestres_valides) == ("1977-07-01", 164)
    assert sans_titre.taux_liquidation == pytest.approx(0.25)
    assert pensions["regime_general"].montant == pytest.approx(7_500 / FRANCS_PAR_EURO)

    effet, manuel, pensions = _a_soixante_ans(simulateur, 1917, 6, 19.0, niveau)
    assert (effet, manuel.trimestres_valides) == ("1977-07-01", 164)
    assert manuel.taux_liquidation == pytest.approx(0.50)
    assert pensions["regime_general"].montant == pytest.approx(15_000 / FRANCS_PAR_EURO)


def test_les_quarante_et_un_ans_ne_changent_rien_d_autre(simulateur):
    """Ce que le décret n° 77-844 ne touche pas. La pension de juin 1977
    « prenant effet avant le 1er juillet 1977 » : quarante-trois ans, 172
    trimestres. En janvier 1978 : quarante ans d'assurance, 160 trimestres, ne
    font pas les quarante et un ; le travail manuel ouvrier est celui des mères
    de famille (article 70-2, b, et 70-4), non celui de l'article 70-3 ;
    l'artisan n'est d'aucun des deux régimes que l'article nomme, « le régime
    général ou […] ce régime et celui des salariés agricoles ». Tous gardent le
    taux de soixante ans, 25 %."""
    effet, juin, _ = _a_soixante_ans(simulateur, 1917, 5, 18.5)
    assert effet == "1977-06-01" and 164 <= juin.trimestres_valides < 172
    assert juin.taux_liquidation == pytest.approx(0.25)

    effet, quarante_ans, _ = _a_soixante_ans(simulateur, 1917, 12, 20.0)
    assert (effet, quarante_ans.trimestres_valides) == ("1978-01-01", 160)
    assert quarante_ans.taux_liquidation == pytest.approx(0.25)

    _, ouvrier, _ = _a_soixante_ans(simulateur, 1917, 12, 19.0, travail="ouvrier")
    assert ouvrier.taux_liquidation == pytest.approx(0.25)

    effet, artisan, pensions = _a_soixante_ans(simulateur, 1917, 12, 19.0,
                                               affiliation="artisan")
    assert (effet, artisan.trimestres_valides) == ("1978-01-01", 164)
    assert "taux 25.000%" in pensions["cancava"].detail


def _artisan_combattant(simulateur, affiliation: str, age: float):
    """Né le 15 mars 1914, à son compte depuis vingt ans, cinquante-quatre mois de
    captivité et de services de guerre : la date d'effet et ses pensions."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1914, mois_naissance=3, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=affiliation, age_debut=20, niveau_salaire=1.0)],
        age_liquidation=age, macro=simulateur.macro, invalidite={"mois_de_guerre": 54})
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return commun.date_d_effet(carriere), {p.regime: p for p in resultat.pensions_par_regime}


@pytest.mark.parametrize("affiliation, section", [("artisan", "cancava_avant_1973"),
                                                  ("commercant", "organic_avant_1973")])
def test_l_artisan_ancien_combattant_a_ses_droits_d_avant_1973_a_soixante_ans_des_1975(
        simulateur, affiliation, section):
    """Le décret n° 74-1197 du 31 décembre 1974 (JO du 5 janvier 1975, p. 287)
    remplace l'article 2-II du décret n° 74-434, qui montait de 63 ans en 1974 à
    61 en 1976 : « Soixante-trois ans, si l'entrée en jouissance de la prestation
    se situe en 1974 ; « Soixante ans, si l'entrée en jouissance de la prestation
    se situe en 1975 ou postérieurement. » Cinquante-quatre mois : le palier de
    soixante ans. Parti à soixante ans le 1er avril 1974, il reçoit ses droits
    d'avant 1973 le 1er janvier 1975 (et non 1976) ; parti à soixante et un ans
    le 1er avril 1975, dès ce jour."""
    effet, pensions = _artisan_combattant(simulateur, affiliation, 60.0)
    assert effet == "1974-04-01"
    assert "servie à partir du 1er janvier 1975" in pensions[section].detail
    effet, pensions = _artisan_combattant(simulateur, affiliation, 61.0)
    assert effet == "1975-04-01"
    assert "servie à partir" not in pensions[section].detail


def _exploitant_combattant(simulateur, naissance: int, age: float, mois: int | None):
    """Exploitant agricole né le 15 mars, à son compte depuis vingt ans, ``mois``
    mois de captivité et de services de guerre : son ouverture."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=3, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation="exploitant_agricole", age_debut=20, niveau_salaire=1.0)],
        age_liquidation=age, macro=simulateur.macro,
        invalidite={"mois_de_guerre": mois} if mois else None)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return resultat.liquidation_ouverte, resultat.age_ouverture_opposable


def test_l_exploitant_agricole_ancien_combattant_part_avant_soixante_cinq_ans():
    """Décret n° 74-428 du 15 mai 1974 (JO du 16 mai 1974, p. 5242), article 1er :
    les prestations « versées aux travailleurs salariés et non salariés de
    l'agriculture qui sont anciens combattants titulaires de la carte du combattant
    ou qui ont été détenus comme prisonniers de guerre sont allouées [...] à partir
    de : [...] Soixante ans pour ceux dont la durée de captivité et des services
    militaires en temps de guerre a été d'au moins cinquante-quatre mois » ;
    article 2, dans la rédaction du décret n° 75-86 (JO du 13 février 1975,
    p. 1860) : « Soixante-trois ans si l'entrée en jouissance se situe en 1974 ;
    Soixante ans si l'entrée en jouissance se situe en 1975 ou postérieurement. »
    L'exploitant, à qui l'article 1122 du code rural oppose soixante-cinq ans,
    part ainsi le 1er janvier 1975, et en 1986, où
    l'âge du régime est de soixante-quatre ans, dès soixante ans."""
    simulateur = Simulateur()
    # Les âges se comptent du premier jour du mois qui suit la naissance (le
    # 1er avril 1914) : le 1er janvier 1975 est à soixante ans et neuf mois.
    assert _exploitant_combattant(simulateur, 1914, 60.0, 54) == (
        False, pytest.approx(60 + 9 / 12))
    assert _exploitant_combattant(simulateur, 1914, 61.0, 54) == (
        True, pytest.approx(60 + 9 / 12))
    assert _exploitant_combattant(simulateur, 1926, 60.0, 54) == (True, 60.0)
    # Trente mois : le palier de soixante-deux ans.
    assert _exploitant_combattant(simulateur, 1926, 61.0, 30) == (False, 62.0)
    # Sans titre : l'âge du régime.
    assert _exploitant_combattant(simulateur, 1914, 61.0, None) == (False, 65.0)
    assert _exploitant_combattant(simulateur, 1926, 60.0, None) == (False, 64.0)


# -- la saisie ------------------------------------------------------------------

def test_la_saisie_porte_les_trois_titres_et_les_reecrit():
    saisie = saisie_du_portage({"naissance": "1940", "liquidation": "62",
                                "deporte": "oui", "guerre": "30",
                                "travail_manuel": "ouvrier"})
    assert (saisie.deporte, saisie.mois_de_guerre, saisie.travail_manuel) == (
        True, 30, "ouvrier")
    requete = saisie.requete()
    for champ in ("deporte=oui", "guerre=30", "travail_manuel=ouvrier"):
        assert champ in requete.split("&"), champ
    relue = saisie_du_portage(dict(c.split("=", 1) for c in requete.split("&")))
    assert (relue.deporte, relue.mois_de_guerre, relue.travail_manuel) == (
        True, 30, "ouvrier")
    assert saisie.invalidite_declaree()["mois_de_guerre"] == 30
    with pytest.raises(ErreurSite, match=refus_de_la_saisie("")):
        saisie_du_portage({"naissance": "1940", "liquidation": "62", "guerre": "0"})


def test_l_aide_du_deporte_nomme_aussi_les_liberaux_et_les_avocats():
    """L. 643-4 et L. 723-10-2 du code de la sécurité sociale, depuis le 1er janvier 2004 :
    « Anciens déportés et internés titulaires de la carte de déporté ou interné » parmi les
    pensions « liquidées sans coefficient de réduction »."""
    aide = " ".join(rendre("/simuler", {})[1].split())
    assert ("les artisans, les commerçants et, depuis 2004, les libéraux et les avocats"
            in aide)


# -- les deux moteurs -----------------------------------------------------------

REQUETE = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "debut": "24", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "interruptions": "", "liquidation": "62", "naissance": "1940", "primes": "0",
    "profil": "plat", "projection": "cor_reference", "salaire": "1", "sexe": "H",
    "statut": "salarie_prive_non_cadre", "stock": "prix", "table": "unisexe",
}
CAS = [
    {"guerre": "30"},
    {"naissance": "1950", "debut": "30", "liquidation": "60", "deporte": "oui"},
    {"naissance": "1960", "debut": "30", "sexe": "F", "enfants": "3",
     "travail_manuel": "ouvrier"},
    {"naissance": "1918", "debut": "15", "liquidation": "60", "travail_manuel": "penible"},
    {"naissance": "1962", "liquidation": "65", "guerre": "8"},
]


def test_les_deux_moteurs_servent_les_memes_taux_pleins():
    """Le journal de l'échéancier — les composantes et leur formule — est le même
    en Python et en JavaScript."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    from outils_sorties import sortie_figee

    requetes = [{**REQUETE, **cas} for cas in CAS]
    obtenus = sortie_figee("comparer-liquidation.mjs", requetes)
    assert "taux 50.000%" in json.dumps(obtenus, ensure_ascii=False)


# -- l'exploitant agricole inapte ---------------------------------------------------

def _exploitant(simulateur, naissance: int, debut: float, age: float, invalidite):
    """Exploitant agricole né le 15 mars, à son compte depuis ``debut`` ans : son
    ouverture, et le détail de sa retraite agricole."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=3, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation="exploitant_agricole", age_debut=debut,
                        niveau_salaire=1.0)],
        age_liquidation=age, macro=simulateur.macro, invalidite=invalidite)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    agricole = {p.regime: p for p in resultat.pensions_par_regime}["msa_non_salaries"]
    return resultat.liquidation_ouverte, resultat.age_ouverture_opposable, agricole.detail


INAPTE = {"inaptitude": True}


def test_l_exploitant_agricole_inapte_part_a_soixante_ans_avant_1986():
    """Loi n° 52-799, article 18, I, dans la rédaction de la loi n° 55-21 (JO du
    7 janvier 1955, p. 340) : « Aura droit à retraite à l'âge de soixante-cinq ans,
    ou de soixante ans en cas d'inaptitude au travail, tout chef d'exploitation »,
    repris à l'article 1122 de l'ancien code rural (rédaction du 5 juillet 1980)."""
    simulateur = Simulateur()
    ouverte, age, _ = _exploitant(simulateur, 1914, 20, 60.0, INAPTE)
    assert (ouverte, age) == (True, 60.0)
    assert _exploitant(simulateur, 1914, 20, 60.0, None)[:2] == (False, 65.0)


@pytest.mark.parametrize("naissance, age, invalidite", [
    (1926, 60.0, INAPTE),              # 1986 : l'âge du régime est de 64 ans
    (1930, 60.0, INAPTE),              # 1990
    (1930, 60.0, {"mois_de_guerre": 54}),
    (1955, 62.0, INAPTE),              # 2017
])
def test_l_exploitant_agricole_inapte_n_a_pas_de_coefficient_de_minoration(
        naissance, age, invalidite):
    """Article 1120-2 de l'ancien code rural (rédaction du 8 janvier 1986) : « La
    pension de retraite peut être accordée à partir de l'âge de soixante ans aux
    assurés reconnus inaptes au travail [...] ainsi qu'à ceux qui sont mentionnés
    au c et au e de l'article L. 332 du code de la sécurité sociale » ; article
    1121 : le coefficient de minoration « n'est pas applicable au montant de la
    retraite forfaitaire et de la retraite proportionnelle liquidée en
    application de l'article 1120-2 ». Depuis 2000, L. 732-23 et L. 732-25,
    dernière phrase, de même. Vingt-cinq ans d'activité : sans le titre, le
    coefficient s'applique."""
    simulateur = Simulateur()
    ouverte, _, detail = _exploitant(simulateur, naissance, 35, age, invalidite)
    assert ouverte
    assert "coefficient d'anticipation" not in detail
    if naissance >= 1930:
        assert "coefficient d'anticipation" in _exploitant(
            simulateur, naissance, 35, age, None)[2]
