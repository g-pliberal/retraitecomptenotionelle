"""Le dernier traitement d'un fonctionnaire se lit au point du dernier jour de service (fiche
``dernier_traitement_fonction_publique``, action 193).

« Aux fins de liquidation de la pension, le montant de celle-ci est calculé en multipliant le
pourcentage de liquidation […] par le traitement ou la solde soumis à retenue afférents à l'indice
correspondant à l'emploi, grade, classe et échelon effectivement détenus depuis six mois au moins
par le fonctionnaire ou militaire au moment de la cessation des services valables pour la
retraite » (code des pensions, L. 15 ; pour la CNRACL, décret n° 2003-1306, article 17).

La hausse de 3,5 % du point du 1er juillet 2022 l'a montré : l'agent radié des cadres ce jour-là,
« dernier jour de travail le 30 juin », garde l'ancien point et reçoit les 4 % des pensions ;
celui du 2 juillet a le nouveau point (réponse du ministre de la Fonction publique, communiqué de
la CFDT du 28 juin 2022 ; pour la CNRACL, circulaire n° 22-68 du centre de gestion de Vaucluse, du
6 septembre 2022).

Or la carrière que le modèle bâtit paie une année à son salaire MOYEN, touché au point moyen de
ses douze mois. Le modèle le menait par le rapport des points de deux 1ers janvier : la hausse
survenue dans l'année y était déjà pour partie, et comptait une fois et demie.

Avant 2004, la pension suit le traitement (L. 16, péréquation) : son point est celui du jour où
elle se paie, puis celui de chaque jour, jusqu'au 31 décembre 2003.
"""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pytest

from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee, Metier

from facade import Carriere, PensionServie, Simulateur, ligne_de, liquider
from outils_pont import Saisies

#: « La valeur annuelle du traitement […] afférents à l'indice 100 majoré » (décret n° 85-1148,
#: article 3), en francs jusqu'en 2001 ; avant 1985, les décrets de majoration que transcrit
#: OpenFisca-France. Chaque année : le premier mois de chaque valeur, et elle.
POINT = {
    1970: [(1, 5679), (4, 5902), (10, 6028)],
    1994: [(1, 30926), (8, 31080), (12, 31422)],
    1995: [(1, 31422), (3, 31799), (11, 32244)],
    2016: [(1, 5556.35), (7, 5589.69)],
    2022: [(1, 5623.23), (7, 5820.04)],
    2023: [(1, 5820.04), (7, 5907.34)],
    2024: [(1, 5907.34)],
}
#: Celui du 31 décembre 2003, 5 249,33 €, en francs.
FIN_2003 = 5249.33 * 6.55957

#: Le statut du personnel de la caisse des mines renvoie au code des pensions, et lui donne les
#: traitements des administrations centrales de l'État (titre II, articles 34 et 40).
REGIMES_DU_CODE = pytest.mark.parametrize("affiliation, code", [
    ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl"),
    ("ouvrier_etat", "fspoeie"),
    ("agent_statutaire_canssm", "canssm_personnel"),
])


def _moyen(annee: int, mois: int = 12) -> float:
    """Le point moyen des premiers mois de l'année."""
    return sum(max(palier for palier in POINT[annee] if palier[0] <= rang)[1]
               for rang in range(1, mois + 1)) / mois


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    return Saisies(Simulateur)


def _parti(simulateur: Simulateur, affiliation: str, annee: int, mois: int, age: int = 62,
           quitte: float | None = None) -> Carriere:
    """Né le 1er de ce mois, il part à cet âge le jour de son anniversaire, au 1er de ce mois ;
    au privé depuis l'âge `quitte`."""
    metiers = [Metier(affiliation, 22.0)]
    if quitte is not None:
        metiers.append(Metier("salarie_prive_non_cadre", quitte))
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee - age, mois_naissance=mois, jour_naissance=1, sexe="H",
        age_liquidation=age, macro=simulateur.macro, metiers=metiers)
    depart = carriere.date_liquidation
    assert (depart.annee, depart.mois) == (annee, mois)
    return carriere


def _coefficient(simulateur: Simulateur, carriere: Carriere, code: str, affiliation: str
                 ) -> float:
    """Le traitement que la pension liquide, sur celui de la dernière année au régime, rendu à
    l'année pleine."""
    actuel = simulateur.scenario_actuel
    periode = simulateur.catalogue[code].a_la_date(date_d_effet(carriere))
    ligne = [ligne for ligne in carriere.lignes if ligne.affiliation == affiliation][-1]
    paye = liquider.assiette_de_reference(actuel, periode, ligne_de(carriere, ligne)) \
        / ligne.fraction_annee
    return liquider.salaire_de_reference(
        actuel, code, carriere, periode, carriere.annee_liquidation, False) / paye


# -- la pension prise en sortant de service ----------------------------------

@REGIMES_DU_CODE
@pytest.mark.parametrize("annee, mois, dernier_point, paye_en", [
    # Dernier jour le 31 décembre 2022, au point de juillet : 1,72 % de trop avant.
    (2023, 1, 5820.04, 2022),
    (2024, 1, 5907.34, 2023),
    (2017, 1, 5589.69, 2016),
    # Radié le 1er juillet 2022, dernier jour le 30 juin : l'ancien point, sous la moyenne.
    (2022, 7, 5623.23, 2022),
    (2022, 10, 5820.04, 2022),
    (2023, 7, 5820.04, 2023),
    (2023, 8, 5907.34, 2023),
    # Le point ne bouge plus depuis juillet 2023.
    (2025, 1, 5907.34, 2024),
])
def test_le_traitement_se_lit_au_point_du_dernier_jour_de_service(
        simulateur, affiliation, code, annee, mois, dernier_point, paye_en):
    carriere = _parti(simulateur, affiliation, annee, mois)
    assert _coefficient(simulateur, carriere, code, affiliation) == pytest.approx(
        dernier_point / _moyen(paye_en), rel=2e-6)


@REGIMES_DU_CODE
@pytest.mark.parametrize("annee, mois, point_du_jour, paye_en", [
    # La hausse du 1er novembre 1995 n'est pas encore venue ; celle du 1er mars, si.
    (1995, 10, 31799, 1995),
    (1996, 1, 32244, 1995),
    # Le jour même d'une hausse, la pension la reçoit : elle suit le traitement.
    (1995, 11, 32244, 1995),
    (1994, 12, 31422, 1994),
    (1971, 1, 6148, 1970),
])
def test_avant_2004_la_pension_se_prend_au_point_du_jour(
        simulateur, affiliation, code, annee, mois, point_du_jour, paye_en):
    carriere = _parti(simulateur, affiliation, annee, mois)
    assert _coefficient(simulateur, carriere, code, affiliation) == pytest.approx(
        point_du_jour / _moyen(paye_en), rel=2e-6)


def test_le_ministre_du_culte_aussi(simulateur):
    """La loi locale du 15 novembre 1909 calcule sa pension sur son dernier traitement, que
    suit un classement indiciaire depuis 2007."""
    carriere = _parti(simulateur, "ministre_culte_concordataire", 2024, 1, age=63)
    assert _coefficient(simulateur, carriere, "cultes_alsace_moselle",
                        "ministre_culte_concordataire") == pytest.approx(
        5907.34 / _moyen(2023), rel=2e-6)


@pytest.mark.parametrize("mois, dernier_point", [(7, 5623.23), (10, 5820.04)])
def test_le_releve_dit_la_paie_des_mois_travailles(simulateur, mois, dernier_point):
    """Un relevé porte ce que l'agent a touché de janvier au départ : au 1er juillet 2022, six
    mois d'un même point, que rien ne corrige ; au 1er octobre, six mois de l'ancien et trois du
    nouveau."""
    carriere = Carriere.depuis_releve(
        annee_naissance=1960, mois_naissance=mois, jour_naissance=1, sexe="H",
        age_liquidation=62.0, macro=simulateur.macro,
        releve=[LigneRelevee(annee=annee, affiliation="fonctionnaire_etat", revenu=30000.0)
                for annee in range(1985, 2022)]
        + [LigneRelevee(annee=2022, affiliation="fonctionnaire_etat",
                        revenu=30000.0 * (mois - 1) / 12)])
    assert _coefficient(simulateur, carriere, "fonction_publique_etat",
                        "fonctionnaire_etat") == pytest.approx(
        dernier_point / _moyen(2022, mois - 1), rel=2e-6)


# -- la pension différée -----------------------------------------------------

@REGIMES_DU_CODE
def test_la_pension_differee_part_aussi_du_dernier_jour_de_service(
        simulateur, affiliation, code):
    """Passé au privé le 1er juillet 2023, l'agent garde le point du 30 juin, puis reçoit les
    revalorisations des pensions de 2024, 2025 et 2026 (L. 25)."""
    carriere = _parti(simulateur, affiliation, 2026, 1, quitte=59.5)
    assert _coefficient(simulateur, carriere, code, affiliation) == pytest.approx(
        5820.04 / _moyen(2023) * 1.053 * 1.022 * 1.009, rel=2e-6)


@REGIMES_DU_CODE
def test_la_pension_differee_de_la_meme_annee(simulateur, affiliation, code):
    """Parti de la fonction publique le 31 mars 2022 et payé le 1er octobre : le point de mars,
    et les 4 % de juillet, que les pensions ont reçus entre les deux."""
    carriere = _parti(simulateur, affiliation, 2022, 10, quitte=61.5)
    assert _coefficient(simulateur, carriere, code, affiliation) == pytest.approx(
        5623.23 / _moyen(2022) * 1.04, rel=2e-6)


@REGIMES_DU_CODE
def test_radie_avant_2004_le_traitement_suit_le_point_jusqu_au_31_decembre_2003(
        simulateur, affiliation, code):
    """Parti fin 1995 : payé en juillet 2002, au point de ce mois, 5 212,84 € ; payé en 2005, au
    point du 31 décembre 2003, puis les décrets de 2004 et de 2005, 1,5 % et 2 %."""
    quitte = _parti(simulateur, affiliation, 2002, 7, quitte=55.5)
    assert _coefficient(simulateur, quitte, code, affiliation) == pytest.approx(
        5212.84 * 6.55957 / _moyen(1995), rel=2e-6)
    quitte = _parti(simulateur, affiliation, 2005, 1, quitte=53.0)
    assert _coefficient(simulateur, quitte, code, affiliation) == pytest.approx(
        FIN_2003 / _moyen(1995) * 1.015 * 1.02, rel=2e-6)


# -- la pension que laisse un mort -------------------------------------------

def _laisse(saisies: Saisies, code: str, deces: str, **requete) -> float:
    """La pension que l'agent mort ce mois-là « aurait pu obtenir », que lit la réversion."""
    sortie = saisies.simuler({
        "sexe": "H", "liquidation": "64", "deces": deces, "conjoint": "1950",
        "mariage": "1975-01", **requete}).dictionnaire()
    [base] = [ligne["base"] for ligne in sortie["reversion"]["regimes"]
              if ligne["regime"] == code]
    return base


@REGIMES_DU_CODE
@pytest.mark.parametrize("naissance, debut, avant, apres, hausse", [
    ("1962-01-15", "18", "2022-06", "2022-07", 5820.04 / 5623.23),
    ("1962-01-15", "18", "2022-07", "2022-09", 1.0),
    ("1962-01-15", "18", "2023-06", "2023-07", 5907.34 / 5820.04),
    ("1936-01-15", "18", "1995-02", "1995-03", 31799 / 31422),
    ("1936-01-15", "18", "1995-10", "1995-11", 32244 / 31799),
])
def test_mort_en_service_l_agent_laisse_la_pension_du_jour_de_sa_mort(
        saisies, affiliation, code, naissance, debut, avant, apres, hausse):
    """« La pension obtenue par le fonctionnaire ou qu'il aurait pu obtenir au jour de son
    décès » (L. 38) : son dernier jour de service est celui de sa mort, non la veille du trimestre
    civil. Entré à dix-huit ans, il a tous ses trimestres avant."""
    mort = {"naissance": naissance, "debut": debut, "statut": affiliation}
    assert _laisse(saisies, code, apres, **mort) == pytest.approx(
        hausse * _laisse(saisies, code, avant, **mort), rel=2e-6)


@REGIMES_DU_CODE
def test_son_minimum_garanti_est_aussi_celui_du_jour_de_sa_mort(saisies, affiliation, code):
    """Payé 0,4 fois le salaire moyen, sa pension est au minimum garanti, que le traitement d'un
    indice donnait avant 2004 (L. 17, a) : la hausse du 1er novembre 1995 le relève aussi."""
    mort = {"naissance": "1936-01-15", "debut": "18", "statut": affiliation, "salaire": "0.4"}
    assert _laisse(saisies, code, "1995-11", **mort) == pytest.approx(
        32244 / 31799 * _laisse(saisies, code, "1995-10", **mort), rel=2e-6)


@REGIMES_DU_CODE
def test_mort_apres_avoir_quitte_le_service_aussi(saisies, affiliation, code):
    """Passé au privé en 2001, il meurt en novembre ou en décembre 2002 : la hausse du 1er
    décembre est dans la pension qu'il aurait eue le jour de sa mort (L. 16, péréquation)."""
    parti = {"naissance": "1943-01-15", "debut": "18", "statut": affiliation,
             "metier2_debut": "2001-01", "metier2_statut": "salarie_prive_non_cadre"}
    assert _laisse(saisies, code, "2002-12", **parti) == pytest.approx(
        5249.33 / 5212.84 * _laisse(saisies, code, "2002-11", **parti), rel=2e-6)


@REGIMES_DU_CODE
def test_l_age_du_conjoint_n_y_change_rien(saisies, affiliation, code):
    """Mort en mai 1979, il laisse la pension de ce mois-là, que sa veuve ait déjà cinquante-cinq
    ans, ou qu'elle les ait en 1995 : seule la pension du régime général se prend aux règles du
    jour où la réversion s'ouvre (décret n° 45-0179, article 81 b)."""
    mort = {"naissance": "1937-01-15", "debut": "20", "statut": affiliation, "salaire": "0.4",
            "mariage": "1962-01"}
    assert _laisse(saisies, code, "1979-05", conjoint="1940", **mort) == pytest.approx(
        _laisse(saisies, code, "1979-05", conjoint="1918", **mort), rel=1e-9)


@REGIMES_DU_CODE
@pytest.mark.parametrize("naissance, liquidation, deces, hausse", [
    ("1935-01-01", "60", "1995-02", 1.0),
    ("1935-01-01", "60", "1995-03", 31799 / 31422),
    ("1935-01-01", "60", "1995-12", 32244 / 31422),
    ("1960-02-01", "62", "2022-06", 1.0),
    ("1960-02-01", "62", "2022-07", 1.04),
])
def test_retraite_il_laisse_la_pension_du_jour_de_sa_mort(
        saisies, affiliation, code, naissance, liquidation, deces, hausse):
    """« La pension obtenue par le fonctionnaire […] au jour de son décès » (L. 38) : parti le
    1er janvier 1995 ou le 1er février 2022, il ne laisse aucune des hausses venues après."""
    parti = {"naissance": naissance, "debut": "18", "statut": affiliation}
    sortie = saisies.simuler(
        {"sexe": "H", "liquidation": liquidation, **parti}).dictionnaire()
    [au_depart] = [pension["montant"] for pension
                   in sortie["scenarios"]["actuel"]["par_regime"] if pension["regime"] == code]
    assert _laisse(saisies, code, deces, liquidation=liquidation, **parti) == pytest.approx(
        hausse * au_depart, rel=2e-6)


# -- la pension servie, avant 2004 -------------------------------------------

@pytest.mark.parametrize("regime", [
    "fonction_publique_etat", "pension_militaire", "cnracl", "fspoeie", "canssm_personnel"])
@pytest.mark.parametrize("jour, attendu", [
    (date(1995, 10, 1), 1.0),
    (date(1995, 11, 1), 32244 / 31799),
    (date(1996, 1, 1), 32244 / 31799),
    (date(2002, 7, 1), 5212.84 * 6.55957 / 31799),
    (date(2003, 12, 31), FIN_2003 / 31799),
    (date(2005, 12, 31), FIN_2003 / 31799 * 1.015 * 1.02),
])
def test_la_pension_servie_suit_le_point_du_jour_de_son_effet_a_celui_de_l_echeance(
        simulateur, regime, jour, attendu):
    """Prise le 1er octobre 1995, elle ne reçoit pas la hausse du 1er mars, que son traitement
    porte déjà, mais celle du 1er novembre, dès ce jour-là."""
    pension = SimpleNamespace(regime=regime, type_calcul="annuites")
    assert PensionServie(simulateur).coefficient(
        pension, 1995, date(1995, 10, 1), jour, None)[0] == pytest.approx(attendu, rel=2e-6)
