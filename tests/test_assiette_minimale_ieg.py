"""Le salaire minimal des pensions des industries électriques et gazières (action 193).

« Les prestations servies en vertu des dispositions de la présente annexe le sont sur la base des
coefficients hiérarchiques minimaux suivants », selon la « période de versement des prestations » : 268,3
« jusqu'au 31 décembre 2007 », 269,4 en 2008 et 2009, 269,9 en 2010 et 2011, 270,4 en 2012 et 2013, 271 en
2014 et 2015, 271,5 « à compter du 1er janvier 2016 » (annexe 3 au statut national, article 19, I). « Pour les
agents justifiant d'une durée minimale de services de quinze ans » jusqu'en 2016 ; depuis 2017, à la pension de
vieillesse qui a la durée ou l'âge du taux plein, ou l'un des motifs du IV.

Le salaire d'un coefficient : le salaire national de base, multiplié par ce coefficient sur cent, par
l'ancienneté et par la majoration résidentielle, et la gratification de fin d'année, un treizième mois (article
18). Les grilles de la branche le donnent, à 24 % de majoration résidentielle : celle du 1er janvier 2015
(SUD-Énergie, juin 2015) écrit 271 en face du niveau 80 ; celle du 1er janvier 2027 (CFE Énergies), 279,3.

L'agent, né le 15 janvier, part le 1er février qui suit son anniversaire : son dernier mois de services est
celui de janvier. Quand il quitte la branche ou devient invalide à un âge rond, c'est celui de décembre.
"""

from __future__ import annotations

import csv
import re
from math import prod
from typing import Any, NamedTuple

import pytest
import yaml

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import Metier

import facade
from facade import Carriere, Simulateur

CODE = "assiette_minimale_ieg"
MOIS = 13

#: Le salaire mensuel du niveau 80, par échelon d'ancienneté, du quatrième au douzième, à 24 %.
GRILLE_2015 = (1837.68, 1888.26, 1938.84, 1989.42, 2056.85, 2124.29, 2191.73, 2217.02, 2242.31)
GRILLE_2027 = (2077.17, 2134.34, 2191.51, 2248.68, 2324.90, 2401.13, 2477.35, 2505.94, 2534.52)
#: Les coefficients de ces échelons, sur les mêmes grilles : 9 % à 33 %.
ECHELONS = (1.09, 1.12, 1.15, 1.18, 1.22, 1.26, 1.30, 1.315, 1.33)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def salaires_de_base() -> list[tuple[str, float]]:
    chemin = RACINE_DONNEES / "reference" / "legislation" / "salaire_national_de_base_ieg.csv"
    lignes = [ligne for ligne in chemin.read_text(encoding="utf-8").splitlines()
              if not ligne.startswith("#")]
    return [(ligne["date_effet"], float(ligne["valeur"])) for ligne in csv.DictReader(lignes)]


#: Ce que les pensions de la branche ont pris chaque année (article 20 ; barème de la Cnav, et l'arrêté du
#: 30 avril 2009 pour cette année-là) : en 2008, 1,1 % en janvier et 0,8 % en septembre ; en 2022, la seule
#: hausse de janvier.
REVALORISATIONS = {
    2000: 1.005, 2001: 1.022, 2002: 1.022, 2003: 1.015, 2004: 1.017, 2005: 1.02, 2006: 1.018, 2007: 1.018,
    2008: 1.011 * 1.008, 2009: 1.004, 2010: 1.009, 2011: 1.021, 2012: 1.021, 2013: 1.013, 2015: 1.001,
    2017: 1.008, 2019: 1.003, 2020: 1.01, 2021: 1.004, 2022: 1.011,
}


def _revalorise(debut: int, fin: int) -> float:
    """Ce qu'elles ont pris de l'année ``debut`` à l'année ``fin``. La hausse d'un 1er janvier est « comprise entre
    la date de cette cessation et la date d'effet de la pension » de l'agent sorti la veille (article 18)."""
    return prod(taux for annee, taux in REVALORISATIONS.items() if debut <= annee <= fin)


def _salaire(base: float, coefficient: float, echelon: float) -> float:
    """Le salaire annuel de ce coefficient, posé à la main."""
    return MOIS * base * coefficient / 100 * echelon * 1.24


class Depart(NamedTuple):
    """La carrière, son résultat, la pension de la branche, ce que le salaire minimal y ajoute (`None`
    sinon), et le salaire annuel sur lequel il la calcule."""

    carriere: Carriere
    resultat: Any
    pension: Any
    hausse: Any
    salaire: float


def _liquider(simulateur: Simulateur, naissance: int, liquidation: float, metiers: list[Metier],
              sexe: str = "H", mois: int = 1, **options) -> Depart:
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=15, sexe=sexe, metiers=metiers,
        age_liquidation=liquidation, macro=simulateur.macro, **options)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    avantages = {a.code: a for a in resultat.avantages_appliques}
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "ieg")
    hausse = avantages.get(CODE)
    # Le détail donne le salaire de l'agent ; celui du calcul l'a relevé comme la pension, avant que le
    # minimum de pension, l'autre garantie de la branche, la porte plus haut.
    minimum = avantages.get("minimum_pension_ieg")
    relevee = pension.montant - (minimum.montant if minimum else 0.0)
    nue = relevee - (hausse.montant if hausse else 0.0)
    propre = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail)[1].replace(",", ""))
    return Depart(carriere, resultat, pension, hausse, propre * relevee / nue)


def _agent(debut: float, salaire: float = 0.3, fin: float | None = None, avant: float | None = None,
           apres: str = "sans_activite") -> list[Metier]:
    """L'agent, embauché à ``debut``, et ce qu'il fait dans le privé ``avant``, ou ``apres`` ``fin``."""
    metiers = [Metier(affiliation="agent_ieg", age_debut=debut, niveau_salaire=salaire)]
    if avant is not None:
        metiers.insert(0, Metier("salarie_prive_non_cadre", avant, niveau_salaire=salaire))
    if fin is not None:
        metiers.append(Metier(apres, fin, niveau_salaire=0.0 if apres == "sans_activite" else salaire))
    return metiers


def _servie(simulateur: Simulateur, depart: Depart, annee: int) -> float:
    """La pension annuelle de la branche en décembre de ``annee``."""
    vivante = facade.faire_vivre(simulateur, depart.carriere, depart.resultat, annee)
    return next(r for r in vivante.regimes if r.regime == "ieg").aujourd_hui


# -- les données ----------------------------------------------------------------

#: Les augmentations du salaire national de base que les accords et les recommandations de la branche écrivent
#: en pour cent. Celle de janvier 2008 en intègre une prime ; celle de 2009 se fait en deux temps.
AUGMENTATIONS = {
    "2005-07-01": 0.925, "2005-09-01": 0.3, "2006-02-01": 0.6, "2006-04-01": 0.8, "2006-07-01": 0.4,
    "2007-01-01": 0.9, "2007-04-01": 0.6, "2010-01-01": 1.2, "2011-01-01": 1.1, "2011-10-01": 0.3,
    "2012-01-01": 1.3, "2013-01-01": 0.8, "2014-01-01": 0.3, "2015-01-01": 0.3, "2016-01-01": 0.2,
    "2018-01-01": 0.2, "2019-01-01": 0.3, "2020-01-01": 0.2, "2021-01-01": 0.2, "2022-01-01": 0.3,
    "2022-07-01": 1.0, "2023-01-01": 2.3, "2024-01-01": 2.0, "2025-01-01": 0.8, "2026-01-01": 0.5,
    "2027-01-01": 1.3,
}


def test_le_salaire_national_de_base_suit_les_augmentations_de_la_branche(salaires_de_base):
    """Chaque montant est le précédent augmenté du taux publié, à l'arrondi de la branche près."""
    assert [jour for jour, _ in salaires_de_base] == sorted({jour for jour, _ in salaires_de_base})
    avant = dict(zip([jour for jour, _ in salaires_de_base[1:]],
                     [montant for _, montant in salaires_de_base]))
    montants = dict(salaires_de_base)
    assert set(AUGMENTATIONS) <= set(montants)
    assert set(montants) - set(AUGMENTATIONS) == {"2005-02-01", "2008-01-01", "2009-01-01"}
    for jour, taux in AUGMENTATIONS.items():
        assert montants[jour] == pytest.approx(avant[jour] * (1 + taux / 100), abs=0.015), jour


@pytest.mark.parametrize("jour, coefficient, grille", [
    ("2015-01-01", 271.0, GRILLE_2015), ("2027-01-01", 279.3, GRILLE_2027)])
def test_les_grilles_publiees_se_refont(salaires_de_base, jour, coefficient, grille):
    base = dict(salaires_de_base)[jour]
    for echelon, publie in zip(ECHELONS, grille, strict=True):
        assert _salaire(base, coefficient, echelon) / MOIS == pytest.approx(publie, abs=0.006), echelon


def test_les_coefficients_sont_ceux_du_texte():
    """Le tableau de l'article 19, I, dans chaque version de la fiche."""
    fiche = yaml.safe_load(
        (RACINE_DONNEES / "reference" / "regles" / f"{CODE}.yaml").read_text(encoding="utf-8"))
    for version in fiche["versions"]:
        assert [[jour and str(jour), valeur] for jour, valeur
                in version["contenu"]["parametres"]["coefficients"]] == [
            [None, 268.3], ["2008-01-01", 269.4], ["2010-01-01", 269.9], ["2012-01-01", 270.4],
            ["2014-01-01", 271.0], ["2016-01-01", 271.5]], version["id"]


# -- le salaire de référence, au départ --------------------------------------------

#: Le détail de la pension arrondit au centime le salaire de l'agent, deux à trois fois moindre.
AU_DETAIL = 0.02


@pytest.mark.parametrize("naissance, debut, mensuel", [
    # Embauché à dix-huit ans, parti en février 2015 : quarante-quatre ans de services, le douzième échelon.
    (1953, 18.0, GRILLE_2015[8]),
    # Trente et un ans : le onzième, qui s'ouvre à trente ans depuis 2012. Vingt ans : le huitième.
    (1953, 31.0, GRILLE_2015[7]), (1953, 42.0, GRILLE_2015[4]),
    # Vingt et un ans et trois mois : « détenu depuis six mois au moins », il garde le huitième.
    (1953, 40.75, GRILLE_2015[4]), (1953, 40.0, GRILLE_2015[5]),
])
def test_la_pension_se_calcule_sur_le_salaire_de_la_grille(simulateur, naissance, debut, mensuel):
    """Au tiers ou à la moitié du salaire moyen, deux agents gagnent moins que le niveau 80 : leur pension est
    la même, celle de ce niveau et de leur ancienneté."""
    departs = [_liquider(simulateur, naissance, 62.0, _agent(debut, salaire)) for salaire in (0.33, 0.5)]
    for depart in departs:
        assert depart.salaire == pytest.approx(MOIS * mensuel, abs=0.1)
        assert depart.hausse.libelle == "Salaire minimal des industries électriques et gazières"
    assert departs[0].pension.montant == pytest.approx(departs[1].pension.montant, abs=0.01)


def test_le_salaire_de_2027_est_celui_de_sa_grille(simulateur):
    """À soixante-sept ans, l'âge qui annule la décote, dix-neuf ans de services, en février 2027 : le huitième
    échelon de la grille, au coefficient du texte, 271,5, et non aux 279,3 que l'accord de 2022 donne aux
    actifs."""
    depart = _liquider(simulateur, 1960, 67.0, _agent(48.0))
    assert depart.salaire == pytest.approx(MOIS * GRILLE_2027[4] * 271.5 / 279.3, abs=0.1)


def test_un_depart_de_2006_se_calcule_sur_le_coefficient_d_avant_2008(simulateur):
    """« Jusqu'au 31 décembre 2007 : 268,3 », et l'ancienneté s'arrête à vingt-cinq ans : parti en février 2006
    après trente-cinq ans de services."""
    depart = _liquider(simulateur, 1951, 55.0, _agent(20.0, 0.4))
    assert depart.salaire == pytest.approx(_salaire(435.81, 268.3, 1.30), abs=AU_DETAIL)


@pytest.mark.parametrize("naissance, base", [(1959, 507.25), (1960, 513.86)])
def test_le_depart_du_premier_janvier_garde_le_salaire_de_decembre(simulateur, naissance, base):
    """La rémunération n'est revalorisée que « lorsque la liquidation de la pension n'est pas concomitante à la
    cessation définitive de l'activité » (article 18) : né un 15 décembre, parti à soixante-deux ans le 1er
    janvier qui suit, il a le salaire de base de décembre, sans un an de prix."""
    depart = _liquider(simulateur, naissance, 62.0, _agent(20.0, 0.4), mois=12)
    assert depart.pension.date_effet in (None, f"{naissance + 63}-01-01")
    assert depart.salaire == pytest.approx(_salaire(base, 271.5, 1.33), abs=AU_DETAIL)


def test_un_salaire_plus_eleve_reste_le_sien(simulateur):
    """Au salaire moyen, l'agent gagne plus que le niveau 80."""
    depart = _liquider(simulateur, 1953, 62.0, _agent(18.0, 1.2))
    assert depart.hausse is None
    assert depart.salaire > MOIS * GRILLE_2015[8]


def test_la_cascade_le_compte_et_le_retire(simulateur):
    """Il s'ajoute à ce que les cotisations ont payé : sans les avantages non contributifs, la pension se
    calcule sur le salaire de l'agent."""
    carriere, resultat, pension, hausse, _ = _liquider(simulateur, 1953, 62.0, _agent(18.0))
    sans = simulateur.scenario_actuel.calculer(carriere, avantages_non_contributifs=False)
    nue = next(p for p in sans.pensions_par_regime if p.regime == "ieg")
    assert nue.montant == pytest.approx(pension.montant - hausse.montant, abs=0.01)
    assert CODE not in {a.code for a in sans.avantages_appliques}
    assert resultat.pension_annuelle - resultat.total_contributif == pytest.approx(
        sum(a.montant for a in resultat.avantages_appliques), abs=1e-6)


def test_il_se_dit(simulateur):
    """Le détail de la pension garde le salaire de l'agent, et dit ce que le salaire minimal y ajoute."""
    _, _, pension, hausse, _ = _liquider(simulateur, 1953, 62.0, _agent(18.0))
    assert f", relevée au salaire minimal de la branche par + {hausse.montant:,.2f} €" in pension.detail
    assert "coefficient 271" in hausse.detail
    assert f"{_salaire(501.71, 271.0, 1.33):,.2f} €" in hausse.detail


# -- à qui il est dû -----------------------------------------------------------------


def test_la_caisse_releve_la_pension_puis_la_majore_puis_la_porte_au_minimum(simulateur, salaires_de_base):
    """« La pension […] est calculée dans l'ordre suivant : pension (avec surcote) élevée éventuellement à
    l'assiette minimum de pension (article 19, I) […] majoration pour enfants ; application éventuelle du
    minimum de pension (article 19, II) » (CNIEG, circulaire n° 2026/03). Trois enfants : après
    quarante-sept ans de services, la surcote et les 10 % sont ceux d'un agent mieux payé, dans le rapport du
    salaire minimal au sien ; après seize ans, le minimum ne fait que le reste."""
    def parts(debut, depart, salaire):
        fait = _liquider(simulateur, 1953, depart, _agent(debut, salaire), nombre_enfants=3,
                         invalidite={"services_actifs_ieg": 0})
        avantages = {a.code: a.montant for a in fait.resultat.avantages_appliques}
        return fait, avantages["majoration_enfants"], avantages.get("minimum_pension_ieg", 0.0)

    (bas, sa_majoration, _), (haut, leur_majoration, _) = (parts(18.0, 65.0, s) for s in (0.3, 1.2))
    minimal = _salaire(dict(salaires_de_base)["2018-01-01"], 271.5, 1.33)
    assert bas.salaire == pytest.approx(minimal, abs=0.5) and haut.hausse is None
    assert haut.pension.surcote > 1000.0
    for a, b in ((bas.pension.montant, haut.pension.montant),
                 (bas.pension.surcote, haut.pension.surcote), (sa_majoration, leur_majoration)):
        assert a / b == pytest.approx(minimal / haut.salaire, rel=1e-4)
    court, sa_majoration, minimum = parts(46.0, 62.0, 0.3)
    relevee = court.pension.montant - minimum
    assert court.hausse.montant > 1000.0 and sa_majoration == pytest.approx(0.1 * relevee, abs=AU_DETAIL)
    assert relevee + sa_majoration + minimum == pytest.approx(12 * 855.81, abs=0.1)


def test_de_2008_a_2016_il_faut_quinze_ans_de_services(simulateur):
    """« Pour les agents justifiant d'une durée minimale de services de quinze ans », décote ou non : né en
    1950, parti en février 2012 avec dix-sept ans de services, puis avec quatorze."""
    depart = _liquider(simulateur, 1950, 62.0, _agent(45.0))
    assert depart.salaire == pytest.approx(_salaire(494.75, 270.4, 1.18), abs=AU_DETAIL)
    assert _liquider(simulateur, 1950, 62.0, _agent(48.0)).hausse is None


@pytest.mark.parametrize("cas, naissance, depart, metiers, options, taux, du", [
    ("vingt-deux ans de services et une décote", 1964, 58.0, _agent(36.0), {}, "68.438", False),
    ("quatorze ans et une décote", 1960, 62.0, _agent(48.0), {}, "61.875", False),
    # « le nombre de trimestres nécessaire pour obtenir le pourcentage maximum de la pension », tous régimes.
    ("la durée du taux plein, avec le privé", 1960, 62.0, _agent(48.0, avant=22.5), {}, "75.000", True),
    ("il lui manque un trimestre", 1960, 62.0, _agent(48.0, avant=22.75), {}, "74.063", False),
    ("sept ans dans la branche", 1960, 62.0, _agent(55.0, avant=20.0), {}, "75.937", True),
    ("l'âge qui annule la décote", 1960, 67.0, _agent(48.0), {}, "75.000", True),
    # « Pour les motifs prévus […] à l'article 37 » : la pension d'invalidité que la retraite remplace.
    ("invalide", 1960, 62.0, _agent(48.0), {"invalidite": {"pension": 55.0}}, "75.000", True),
    # L'article 10 exempte de décote l'agent handicapé à 50 % ; le IV de l'article 19 ne le nomme qu'au départ
    # anticipé de l'article 17.
    ("handicapé, sans décote", 1960, 62.0, _agent(48.0), {"invalidite": {"handicap": 50.0}}, "75.000", False),
    # Les agents « qui ont atteint, avant cette date, l'âge de liquidation […] dans [sa] rédaction antérieure »
    # gardent celle d'avant, quinze ans de services (décret n° 2011-290, article 25, III) : cinquante-cinq ans
    # après dix-sept ans de services actifs, soixante sans eux.
    ("cinquante-cinq ans en janvier 2016", 1961, 57.0, _agent(38.0), {}, "73.312", True),
    ("cinquante-cinq ans en janvier 2017", 1962, 57.0, _agent(38.0), {}, "71.062", False),
    ("soixante ans en 2016, quatorze de services", 1956, 62.0, _agent(48.0), {}, "73.312", False),
], ids=lambda valeur: valeur if isinstance(valeur, str) else "")
def test_depuis_2017_il_faut_le_taux_plein(
        simulateur, cas, naissance, depart, metiers, options, taux, du):
    fait = _liquider(simulateur, naissance, depart, metiers, **options)
    assert f"× taux {taux}% ×" in fait.pension.detail
    assert (fait.hausse is not None) == du


def test_le_parent_d_un_enfant_invalide_y_a_droit_sans_taux_plein(simulateur):
    """« Pour les motifs prévus aux 5° à 8° du I de l'article 16 » : la mère d'un enfant invalide à 80 %, né
    quand elle travaillait dans la branche, part à cinquante-cinq ans, avec une décote et dix-neuf ans de
    services. Sans cet enfant invalide, partie à cinquante-sept ans, elle n'y a pas droit."""
    mere = dict(sexe="F", nombre_enfants=1, naissances_enfants=("2003-05-10",))
    invalide = {"enfants_invalides": [{"enfant": 1, "depuis": None}]}
    depart = _liquider(simulateur, 1966, 55.0, _agent(36.0), **mere, **invalide)
    assert "× taux 75.000% ×" not in depart.pension.detail
    assert depart.salaire == pytest.approx(_salaire(507.25, 271.5, 1.22), abs=AU_DETAIL)
    assert _liquider(simulateur, 1966, 57.0, _agent(36.0), **mere).hausse is None


def test_l_anciennete_de_l_invalide_s_arrete_a_son_invalidite(simulateur):
    """Embauché à quarante-deux ans, invalide à cinquante-cinq, en janvier 2015 : treize ans d'ancienneté, le
    septième échelon, sans les six mois, que l'article 18 n'oppose pas à l'invalide ; son salaire de décembre
    2014 suit les pensions jusqu'à sa retraite de 2022."""
    invalide = _liquider(simulateur, 1960, 62.0, _agent(42.0), invalidite={"pension": 55.0})
    actif = _liquider(simulateur, 1960, 62.0, _agent(42.0, avant=20.0))
    assert invalide.salaire == pytest.approx(
        _salaire(500.21, 271.5, 1.18) * _revalorise(2015, 2022), abs=AU_DETAIL)
    assert actif.salaire == pytest.approx(_salaire(508.77, 271.5, 1.22), abs=AU_DETAIL)


# -- la pension prise longtemps après les services ----------------------------------------


def test_la_pension_differee_garde_le_coefficient_de_la_fin_des_services(simulateur):
    """« Le coefficient hiérarchique minimum en vigueur […] à la date de cessation des services » : né en 1955,
    embauché à vingt-cinq ans, sorti en décembre 2008 avec vingt-neuf ans de services, il part en février 2015
    sur 269,4, et non 271 ; son salaire « est revalorisé […] conformément aux dispositions de l'article 20 »
    (article 18), comme les pensions."""
    depart = _liquider(simulateur, 1955, 60.0, _agent(25.0, fin=54.0))
    assert depart.salaire == pytest.approx(
        _salaire(470.72, 269.4, 1.30) * _revalorise(2009, 2014), abs=AU_DETAIL)


@pytest.mark.parametrize("mois", [10, 11, 12], ids=["décembre 2021", "janvier 2022", "février 2022"])
def test_la_pension_differee_de_quelques_mois_suit_les_pensions(simulateur, mois):
    """Sorti de la branche en octobre 2021, à soixante et un ans et neuf mois, il part un, deux ou trois mois
    après. Son salaire ne prend pas un an de prix, 5,2 % : sa pension a reçu en décembre 2022 les 1,1 % de janvier
    et les 4 % de juillet, une fois chacun, que ce soit dans ce salaire ou depuis le départ."""
    depart = _liquider(simulateur, 1960, 61.0 + mois / 12, _agent(20.0, 0.4, fin=61.75))
    depuis = _servie(simulateur, depart, 2022) / depart.pension.montant
    assert depart.salaire * depuis == pytest.approx(
        _salaire(507.25, 271.5, 1.33) * 1.011 * 1.04, abs=2 * AU_DETAIL)


@pytest.mark.parametrize("fin", [61 + 11 / 12, 62.0], ids=["30 novembre", "31 décembre"])
def test_la_hausse_du_lendemain_des_services_compte(simulateur, fin):
    """Sorti de la branche le 30 novembre ou le 31 décembre 2023, il part le 1er mai 2024 : la hausse du 1er janvier,
    5,3 %, est entre les deux, et un mois de services de plus ne la lui ôte pas."""
    metiers = _agent(18.0, 0.4, fin=fin, apres="salarie_prive_non_cadre")
    assert _liquider(simulateur, 1962, 62.25, metiers).salaire == pytest.approx(
        _salaire(525.68, 271.5, 1.33) * 1.053, abs=AU_DETAIL)


def test_avant_2005_le_salaire_de_base_se_remonte_par_les_prix(simulateur):
    """Sorti en décembre 1999 avec vingt ans de services : 268,3, le plancher du texte, et 430,53 euros, le plus
    ancien salaire de base connu, ramenés à 1999 par les prix, et menés à 2015 comme les pensions."""
    depart = _liquider(simulateur, 1955, 60.0, _agent(25.0, fin=45.0))
    prix = simulateur.macro.coefficient_revalorisation_salaires(2005, 1999)
    assert depart.salaire == pytest.approx(
        _salaire(430.53, 268.3, 1.22) * prix * _revalorise(2000, 2014), abs=AU_DETAIL)


# -- la pension en cours ------------------------------------------------------------------


def test_les_pensions_en_cours_suivent_le_coefficient(simulateur):
    """La « période de versement » : la pension de février 2009 passe de 269,4 à 269,9 en 2010, puis à 270,4,
    271 et 271,5, en plus de ses revalorisations, celles de la pension d'un agent mieux payé."""
    basse = _liquider(simulateur, 1954, 55.0, _agent(20.0, 0.5))
    haute = _liquider(simulateur, 1954, 55.0, _agent(20.0, 1.2))
    assert haute.hausse is None
    # Trente-cinq ans de services : le onzième échelon s'ouvre à trente-trois ans en 2009.
    assert basse.salaire == pytest.approx(_salaire(475.92, 269.4, 1.315), abs=AU_DETAIL)
    for annee, coefficient in ((2009, 269.4), (2010, 269.9), (2011, 269.9), (2012, 270.4), (2013, 270.4),
                               (2014, 271.0), (2016, 271.5), (2026, 271.5)):
        rapport = (_servie(simulateur, basse, annee) / basse.pension.montant
                   / (_servie(simulateur, haute, annee) / haute.pension.montant))
        # En 2020, la tranche de l'agent mieux payé n'est pas la sienne.
        assert rapport == pytest.approx(coefficient / 269.4, rel=1e-9 if annee < 2020 else 0.02), annee


def test_la_pension_differee_ne_le_suit_pas(simulateur):
    """Sorti en décembre 2002, parti en février 2011 : 268,3 à son départ, et en 2016."""
    depart = _liquider(simulateur, 1951, 60.0, _agent(25.0, fin=52.0))
    assert depart.hausse is not None
    taux = prod([1.021, 1.021, 1.013, 1.001])
    assert _servie(simulateur, depart, 2016) == pytest.approx(depart.pension.montant * taux, rel=1e-9)


def test_une_pension_d_avant_juillet_2008_le_recoit_a_cette_date(simulateur):
    """Partis en février 2003 : ce que valait alors la garantie n'est pas publié, et leur pension est celle de
    leur salaire. Le décret du 27 juin 2008 la donne aux « prestations servies » : au 1er juillet 2008, les
    trois quarts d'un an au coefficient 269,4 ; en décembre, 0,8 % de plus, la revalorisation de septembre."""
    depart = _liquider(simulateur, 1948, 55.0, _agent(18.0, 0.4))
    assert depart.hausse is None
    # L'ancienneté s'arrête à vingt-cinq ans jusqu'en 2007.
    juillet = 0.75 * _salaire(470.72, 269.4, 1.30)
    assert _servie(simulateur, depart, 2007) < 0.9 * juillet
    assert _servie(simulateur, depart, 2008) == pytest.approx(juillet * 1.008, abs=0.05)
    assert _servie(simulateur, depart, 2010) == pytest.approx(
        juillet * 1.008 * 1.004 * 1.009 * 269.9 / 269.4, abs=0.05)


def test_la_cascade_compte_ce_que_la_pension_deja_servie_a_recu(simulateur):
    """Radié en février 2004, à cinquante-cinq ans, il arrête de travailler en février 2009 : entre les deux, sa
    pension a reçu la garantie. La cascade de 2009 la compte à part de ce que ses cotisations ont payé, sa
    pension de 2004 revalorisée comme celle d'un agent mieux payé."""
    bas = _liquider(simulateur, 1949, 60.0, _agent(20.0, 0.5))
    haut = _liquider(simulateur, 1949, 60.0, _agent(20.0, 1.2))
    assert haut.hausse is None
    assert bas.pension.date_effet == "2004-02-01"
    propre = bas.pension.montant_a_l_effet * haut.pension.montant / haut.pension.montant_a_l_effet
    assert bas.pension.montant == pytest.approx(0.75 * _salaire(470.72, 269.4, 1.30) * 1.008, abs=0.05)
    assert bas.hausse.montant == pytest.approx(bas.pension.montant - propre, abs=0.01)
    assert bas.resultat.total_contributif == pytest.approx(propre, abs=0.01)


def test_la_cascade_d_une_mere_ne_le_compte_qu_une_fois(simulateur):
    """Mère de deux enfants, radiée en février 2004, elle arrête de travailler en février 2009. Le salaire
    minimal à part, ses cotisations et ses trimestres pour enfants font les mêmes parts de sa pension que chez
    une mère mieux payée."""
    def parts(salaire):
        fait = _liquider(simulateur, 1949, 60.0, _agent(20.0, salaire), sexe="F", nombre_enfants=2)
        assert fait.pension.date_effet == "2004-02-01"
        enfants = next(a.montant for a in fait.resultat.avantages_appliques
                       if a.code == "majoration_duree_assurance")
        propre = fait.pension.montant - (fait.hausse.montant if fait.hausse else 0.0)
        assert fait.resultat.total_contributif + enfants == pytest.approx(propre, abs=0.01)
        return fait.hausse, enfants / propre

    (hausse, enfants), (sans, leurs) = parts(0.5), parts(1.2)
    assert hausse.montant > 1000.0 and sans is None
    assert enfants == pytest.approx(leurs, rel=1e-6) and 0.01 < leurs < 0.15


# -- la réversion -------------------------------------------------------------------------


def _parcourir(simulateur, naissance: int, depart: float, metiers: list[Metier], deces: str, **veuve):
    """Ce que ce décès ouvre à la femme de l'agent : la ligne de la branche, et le journal qui y mène."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H", metiers=metiers,
        age_liquidation=depart, macro=simulateur.macro, deces=deces,
        conjoint={"naissance": f"{naissance + 2}-06-15", "sexe": "F", "mariage": f"{naissance + 25}-06-14",
                  **veuve})
    echeancier = facade.Echeancier(simulateur)
    journal = echeancier.parcourir(carriere)
    return next(r for r in echeancier.reversion.regimes if r.regime == "ieg"), journal


def _reversion(simulateur, naissance: int, depart: float, metiers: list[Metier], deces: str, **veuve):
    return _parcourir(simulateur, naissance, depart, metiers, deces, **veuve)[0]


def _mort(simulateur, naissance: int, metiers: list[Metier], deces: str) -> tuple[float, float]:
    """Le salaire annuel de l'agent mort avant son départ, puis celui de la pension qu'il « aurait » eue, dont
    la réversion est la moitié : sa base, divisée par le taux et la proratisation de son détail."""
    ligne, journal = _parcourir(simulateur, naissance, 62.0, metiers, deces)
    detail = next(composante["detail"] for entree in journal if entree.id.startswith("liquidation_deces")
                  for composante in entree.contenu.donnees()["composantes"] if composante["regime"] == "ieg")
    propre, taux, trimestres, requis = re.match(
        r"SR ([\d,]+\.\d\d) € × taux ([\d.]+)% × (\d+)/(\d+)", detail).groups()
    return float(propre.replace(",", "")), ligne.base / (float(taux) / 100 * int(trimestres) / int(requis))


def test_la_reversion_lit_la_pension_relevee(simulateur):
    """La moitié de la pension de l'agent (article 22), celle que le salaire minimal a relevée : parti en 2009,
    mort en 2015, au coefficient de 2014."""
    depart = _liquider(simulateur, 1954, 55.0, _agent(20.0, 0.5))
    assert depart.hausse is not None
    ligne = _reversion(simulateur, 1954, 55.0, _agent(20.0, 0.5), "2015-03-10")
    servie = _servie(simulateur, depart, 2015)
    assert servie > depart.pension.montant * 271 / 269.4
    # En décembre, la pension a pris les 0,1 % d'octobre, que le mort de mars n'a pas reçus.
    assert ligne.base == pytest.approx(servie, rel=1.1e-3)


@pytest.mark.parametrize("naissance, base, deces, du", [
    # Parti en 2020 avec une décote, mort en 2024 ; parti en 2012 sans les quinze ans, mort en 2020.
    (1958, 506.24, "2024-05-10", True), (1950, 494.75, "2020-05-10", True),
    # Le même, mort en 2016 : il fallait quinze ans de services à la réversion aussi.
    (1950, 494.75, "2016-05-10", False),
], ids=["décote, mort en 2024", "quatorze ans, mort en 2020", "quatorze ans, mort en 2016"])
def test_depuis_2017_la_reversion_l_a_sans_condition(simulateur, naissance, base, deces, du):
    """Le IV ne pose ses conditions qu'aux « pensions de vieillesse de droit direct » : la réversion prise depuis
    2017 se calcule sur le salaire minimal, quand la pension de l'agent, parti à soixante-deux ans après quatorze
    ans de services, ne le faisait pas."""
    depart = _liquider(simulateur, naissance, 62.0, _agent(48.0))
    assert depart.hausse is None
    ligne = _reversion(simulateur, naissance, 62.0, _agent(48.0), deces)
    rapport = _salaire(base, 271.5, 1.18) / depart.salaire if du else 1.0
    assert ligne.base == pytest.approx(
        _servie(simulateur, depart, int(deces[:4])) * rapport, rel=1e-6)


@pytest.mark.parametrize("cas, naissance, debut, deces, minimal", [
    ("huit ans et quatre mois", 1970, 42.0, "2020-05-10", (506.24, 271.5, 1.12)),
    # Dix-sept ans et deux mois : « la condition des six mois n'est pas opposable » après un décès.
    ("dix-sept ans et deux mois", 1970, 33.0, "2020-03-10", (506.24, 271.5, 1.22)),
    # Son échelon s'arrête à son décès, et non à la fin de l'année : le suivant s'ouvre à vingt et un ans.
    ("vingt ans et dix mois", 1987, 18.0, "2025-11-10", (540.48, 271.5, 1.22)),
    # Mort le 10 janvier, il a le salaire de base de ce mois-là, et ses quinze ans sont faits, ou non.
    ("quinze ans, avant 2017", 1975, 23.0, "2013-01-10", (498.71, 270.4, 1.18)),
    ("quatorze ans, avant 2017", 1975, 24.0, "2013-01-10", None),
    # Mort en décembre 2016 : sa réversion prend effet en 2017, où elle n'a plus de condition.
    ("douze ans, réversion de janvier 2017", 1980, 24.0, "2016-12-10", (502.71, 271.5, 1.15)),
    ("douze ans, réversion de décembre 2016", 1980, 24.0, "2016-11-10", None),
], ids=lambda valeur: valeur if isinstance(valeur, str) and " " in valeur else "")
def test_la_pension_du_mort_en_service_l_a_aussi(simulateur, cas, naissance, debut, deces, minimal):
    """« La pension dont […] aurait bénéficié l'agent au jour de son décès » (article 22) : au salaire minimal
    de ses services, qui s'arrêtent à ce jour."""
    propre, salaire = _mort(simulateur, naissance, _agent(debut), deces)
    attendu = propre if minimal is None else _salaire(*minimal)
    assert salaire == pytest.approx(attendu, rel=2e-6)


@pytest.mark.parametrize("deces, derniere", [("2018-03-10", 2017), ("2022-01-10", 2022)])
def test_la_pension_de_l_ancien_agent_mort_garde_le_coefficient_de_la_fin_des_services(
        simulateur, deces, derniere):
    """Sorti de la branche en décembre 2005 après dix-huit ans de services, passé au privé, mort en mars 2018 ou
    en janvier 2022 : la pension différée qu'il aurait eue se calcule sur 268,3 et sur le salaire de 2005, que
    les revalorisations des pensions mènent à son décès."""
    metiers = _agent(20.0, 0.5, fin=38.0, apres="salarie_prive_non_cadre")
    assert _mort(simulateur, 1968, metiers, deces)[1] == pytest.approx(
        _salaire(435.81, 268.3, 1.22) * _revalorise(2006, derniere), rel=2e-6)


@pytest.mark.parametrize("deces", ["2024-01-10", "2024-02-10"])
def test_l_agent_mort_le_mois_d_apres_sa_sortie_n_est_pas_mort_en_service(simulateur, deces):
    """Sorti de la branche en décembre 2023 après vingt-six ans de services, passé au privé, mort en janvier ou en
    février : son salaire de décembre a pris la hausse des pensions du 1er janvier, 5,3 %, et non celle du salaire
    de base, 2 %."""
    metiers = _agent(20.0, 0.4, fin=46.0, apres="salarie_prive_non_cadre")
    assert _mort(simulateur, 1978, metiers, deces)[1] == pytest.approx(
        _salaire(525.68, 271.5, 1.30) * 1.053, rel=2e-6)


def _moities(simulateur, naissance: int, depart: float, metiers: list[Metier], deces: str) -> dict[str, float]:
    """Ce que la branche sert par an, depuis chaque jour où cela change, à une veuve que ses ressources privent
    des 4 % et du minimum : la moitié de la pension."""
    ligne = _reversion(simulateur, naissance, depart, metiers, deces, ressources=60000.0)
    return {ligne.date_effet: ligne.montant,
            **{jour: ligne.montant - moins for jour, moins in ligne.revisions}}


@pytest.mark.parametrize("deces, effet, au_deces, ensuite", [
    ("2009-03-10", "2009-04-01", 269.4, {"2010-01-01": 269.9, "2012-01-01": 270.4, "2014-01-01": 271.0,
                                         "2016-01-01": 271.5}),
    # Mort en décembre 2009, sa réversion commence sur le coefficient de janvier.
    ("2009-12-10", "2010-01-01", 269.9, {"2012-01-01": 270.4, "2014-01-01": 271.0, "2016-01-01": 271.5}),
    ("2016-03-10", "2016-04-01", 271.5, {}),
])
def test_la_reversion_en_cours_suit_le_coefficient(simulateur, deces, effet, au_deces, ensuite):
    """« Les prestations servies » suivent leur « période de versement », la réversion comme la pension : parti
    en février 2009 après trente-cinq ans de services."""
    basse, haute = (_moities(simulateur, 1954, 55.0, _agent(20.0, salaire), deces) for salaire in (0.5, 1.2))
    assert list(haute) == [effet]
    assert basse == pytest.approx({
        effet: basse[effet], **{jour: basse[effet] * coefficient / au_deces
                                for jour, coefficient in ensuite.items()}}, rel=1e-9)
    departs = [_liquider(simulateur, 1954, 55.0, _agent(20.0, salaire)) for salaire in (0.5, 1.2)]
    assert basse[effet] / haute[effet] == pytest.approx(
        departs[0].pension.montant / departs[1].pension.montant * au_deces / 269.4, rel=1e-6)


@pytest.mark.parametrize("deces, effet, euros", [
    # Aux euros de l'année du décès : la pension a pris 1,1 % en janvier 2008, puis 0,8 % en septembre.
    ("2007-05-10", "2007-06-01", 1 / 1.011), ("2008-05-10", "2008-06-01", 1.008),
])
def test_la_reversion_d_avant_juillet_2008_le_recoit_a_cette_date(simulateur, deces, effet, euros):
    """Le décret du 27 juin 2008 le donne aux « prestations servies », réversions comprises : la moitié des trois
    quarts d'un an au coefficient 269,4, quand celle du décès était la moitié de la pension de son salaire."""
    servies = _moities(simulateur, 1948, 55.0, _agent(18.0, 0.4), deces)
    juillet = 0.75 * _salaire(470.72, 269.4, 1.30)
    assert servies["2008-07-01"] == pytest.approx(0.5 * juillet * euros, abs=0.05)
    depart = _liquider(simulateur, 1948, 55.0, _agent(18.0, 0.4))
    assert servies[effet] == pytest.approx(
        0.5 * _servie(simulateur, depart, 2007) * (1 if euros < 1 else 1.011 * euros), rel=1e-6)
    assert list(servies) == [effet, "2008-07-01", "2010-01-01", "2012-01-01", "2014-01-01", "2016-01-01"]


def test_sans_les_quinze_ans_la_reversion_en_cours_ne_l_a_jamais(simulateur):
    """Quatorze ans de services, mort en 2014 : elle ne l'a ni en 2016, au dernier relèvement, ni en 2017, quand
    la condition tombe pour les seules pensions qui prennent effet depuis lors."""
    assert list(_moities(simulateur, 1950, 62.0, _agent(48.0), "2014-05-10")) == ["2014-06-01"]
