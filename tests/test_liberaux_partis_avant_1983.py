"""Les professions libérales parties avant le 1er avril 1983.

Deux règles du droit d'alors :

- L'ÂGE SANS MINORATION est de soixante-cinq ans. « L'entrée en jouissance de
  l'allocation est fixée au premier jour du trimestre civil qui suit la demande
  sans pouvoir être antérieure au soixante-cinquième anniversaire [...] » (décret
  n° 49-456 du 30 mars 1949, article 2, LEGIARTI000006764242, du 2 avril 1949 au
  13 décembre 1984 ; soixante ans pour l'inapte). Soixante-sept ans, que dix régimes
  complémentaires opposaient encore à qui partait en 1980, ne datent que de la loi
  du 9 novembre 2010 ;

- LES POINTS DU MÉDECIN CONVENTIONNÉ : 24,12 par an, « à compter du 1er juillet
  1972 », donc 12,06 pour 1972. Un arrêté du 11 mars 1981 les porte « de 24,12 à
  30,16 pour les cotisations versées à titre obligatoire à compter du 1er juillet
  1972 » ; il ne vise « que les allocataires dont les droits ont été liquidés à une
  date d'effet postérieure au 31 décembre 1980 » (CARMF, rapport du directeur de
  2012, page 66).

Les assurés sont nés un 15 décembre : à soixante-cinq ans, leur pension commence un
1er janvier, premier jour d'un mois comme d'un trimestre civil.
"""

from __future__ import annotations

import re

import pytest

import facade
from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

FRANC = 6.55957

#: Le statut qui mène à chaque régime dont la fiche écrivait soixante-sept ans.
REGIMES = {
    "asv_conventionnes": "medecin_liberal",
    "carmf_complementaire": "medecin_liberal",
    "asv_chirurgiens_dentistes": "chirurgien_dentiste_ou_sage_femme",
    "carcdsf_complementaire": "chirurgien_dentiste_ou_sage_femme",
    "cavp_complementaire": "pharmacien",
    "cipav_complementaire": "profession_liberale",
    "cnbf_complementaire": "avocat",
    "cprn_complementaire": "notaire",
    "cprn_section_b": "notaire",
    "cprn_colmar_metz": "notaire_alsace_moselle",
}


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _parti(s, statut: str, annee: int, age: int = 65):
    """Un homme né un 15 décembre, entré à vingt-huit ans, parti à l'âge dit le
    1er janvier de ``annee``."""
    c = Carriere.depuis_parcours(
        annee_naissance=annee - age - 1, sexe="H", metiers=[Metier(statut, 28.0, 1.0)],
        age_liquidation=float(age), macro=s.macro, mois_naissance=12, jour_naissance=15)
    assert (c.date_liquidation.annee, c.date_liquidation.mois) == (annee, 1)
    return c, s.scenario_actuel.calculer(c)


def _pension(s, regime: str, statut: str, annee: int, age: int = 65):
    _, r = _parti(s, statut, annee, age)
    return next(p for p in r.pensions_par_regime if p.regime == regime)


def _anticipation(detail: str) -> float:
    """Le coefficient d'anticipation que la formule affiche, 1 sans lui."""
    lu = re.search(r"coefficient d'anticipation ([0-9.]+)", detail)
    return float(lu.group(1)) if lu else 1.0


@pytest.mark.parametrize("annee", [1980, 1983])
@pytest.mark.parametrize("regime", sorted(REGIMES))
def test_a_soixante_cinq_ans_le_liberal_d_avant_1983_ne_perd_rien(s, regime, annee):
    """À soixante-cinq ans, au 1er janvier 1980 comme au 1er janvier 1983, aucune
    minoration, sans la durée d'assurance : cent quarante-huit trimestres, trente-sept
    ans, dont le modèle ôtait 10 %, et 2,5 % à l'avocat."""
    pension = _pension(s, regime, REGIMES[regime], annee)
    assert pension.montant > 0
    assert _anticipation(pension.detail) == 1.0


@pytest.mark.parametrize("age,coefficient", [(60, 0.75), (62, 0.85), (64, 0.95), (66, 1.0)])
@pytest.mark.parametrize("regime", ["cprn_colmar_metz", "cprn_complementaire", "cprn_section_b"])
def test_le_notaire_d_avant_1983_perd_cinq_pour_cent_par_an_avant_65_ans(
        s, regime, age, coefficient):
    """En 1980, le modèle ouvre la complémentaire des notaires avant soixante-cinq ans,
    sans la base. Les 5 % par an, comptés jusqu'à soixante-cinq ans et non
    soixante-sept, sont supposés : ce sont ceux que les textes de 1984 écrivent (décret
    n° 49-456, article 2 bis, LEGIARTI000006764244 : 0,75 à soixante ans, 0,85 à
    soixante-deux, 0,95 à soixante-quatre)."""
    pension = _pension(s, regime, REGIMES[regime], 1980, age)
    assert _anticipation(pension.detail) == pytest.approx(coefficient, abs=5e-5)


def _points_du_medecin(s, annee: int):
    """Les points et la valeur que la formule de la prestation supplémentaire affiche."""
    pension = _pension(s, "asv_conventionnes", "medecin_liberal", annee)
    points, reste = pension.detail.split(" points × valeur de service ")
    return float(points.replace(",", "")), float(reste.split(" €")[0]), pension


def test_le_medecin_parti_en_1980_a_24_12_points_par_an(s):
    """Parti le 1er janvier 1980 : la moitié de 1972 et sept années entières, de 1973
    à 1979, soit 12,06 + 7 × 24,12 = 180,90 points, à la consultation de 40 F du
    1er janvier 1980."""
    points, valeur, pension = _points_du_medecin(s, 1980)
    assert points == pytest.approx(180.90, abs=0.005)
    assert valeur == pytest.approx(40 / FRANC, abs=5e-6)
    assert pension.montant == pytest.approx(180.90 * 40 / FRANC, abs=0.01)


def test_le_medecin_parti_en_1981_a_30_16_points_par_an(s):
    """Parti un an plus tard, le 1er janvier 1981 : ses années d'avant comptent à
    30,16 points, soit 15,08 + 8 × 30,16 = 256,36, à la consultation de 46 F."""
    points, valeur, pension = _points_du_medecin(s, 1981)
    assert points == pytest.approx(256.36, abs=0.005)
    assert valeur == pytest.approx(46 / FRANC, abs=5e-6)
    assert pension.montant == pytest.approx(256.36 * 46 / FRANC, abs=0.01)


def test_l_annee_1972_ne_compte_que_pour_moitie_aux_departs_recents(s):
    """Né le 15 décembre 1944, installé avant 1972, parti le 1er janvier 2010 : le
    même, installé en janvier 1973, n'a que les points de 1972 en moins, 15,08 et non
    30,16."""
    def points(entree):
        c = Carriere.depuis_parcours(
            annee_naissance=1944, sexe="H", metiers=[Metier("medecin_liberal", entree, 1.0)],
            age_liquidation=65.0, macro=s.macro, mois_naissance=12, jour_naissance=15)
        r = s.scenario_actuel.calculer(c)
        detail = next(p for p in r.pensions_par_regime if p.regime == "asv_conventionnes").detail
        return float(detail.split(" points")[0].replace(",", ""))
    assert points(27.0) - points(28 + 1 / 12) == pytest.approx(15.08, abs=0.005)


def test_la_pension_du_medecin_de_1980_garde_ses_24_12_points(s):
    """La mesure de 1981 ne vise pas les pensions déjà liquidées : celle du 1er
    janvier 1980 passe de 40 F à 46 F le point en 1981, à 65 F en 1984, et rien de
    plus."""
    c, r = _parti(s, "medecin_liberal", 1980)
    for annee, francs in ((1981, 46), (1984, 65)):
        vivante = facade.faire_vivre(s, c, r, annee)
        servie = next(p for p in vivante.regimes if p.regime == "asv_conventionnes")
        assert servie.au_depart == pytest.approx(180.90 * 40 / FRANC, abs=0.01)
        assert servie.aujourd_hui == pytest.approx(
            180.90 * francs / FRANC, abs=0.01), annee
