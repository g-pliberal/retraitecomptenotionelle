"""Le contractuel public non cadre d'avant 1971 : l'IGRANTE seule, jusqu'à trois
plafonds (action 191, décision du 1er décembre 2026, « deux statuts » ; note
docs/feuille_de_route/191/2026-12-03-contractuel-non-cadre-avant-1971.md).

LE TEXTE. Décret n° 59-1569 du 31 décembre 1959, article 2
(LEGIARTI000006368165) : les cotisations de l'IGRANTE sont assises sur
« l'ensemble de la rémunération [...] dans la limite du triple du plafond des
cotisations du régime général. Toutefois, en ce qui concerne le personnel
affilié au régime [...] créé par le décret du 12 décembre 1951, les cotisations
ne sont assises que sur la fraction de la rémunération inférieure audit
plafond ». L'IPACTE du décret n° 51-1445 (article 2, LEGIARTI000006368158)
n'affilie que l'ingénieur ou l'agent de catégorie A : le statut
`contractuel_public` le porte, IPACTE au-dessus du plafond et IGRANTE dessous ;
le non cadre, `contractuel_public_non_cadre`, cotise à la seule IGRANTE, de zéro
à trois plafonds, et à rien avant 1960. Depuis le 1er janvier 1971, l'Ircantec
les reprend l'un et l'autre, sans distinction.

LES VALEURS ATTENDUES, posées à la main. En 1965, le plafond vaut 12 240 F, et
le salaire de référence de l'IGRANTE 1,82 F : un plafond fait 2,5 % × 12 240 /
1,82 = 168,13 points, × 1,40 × 1,035 = 243,62 pour une pension de 1985. Deux
plafonds en font le double, 487,24 ; quatre plafonds, le triple, 730,86, la
part au-delà de trois plafonds ne cotisant pas. Les plafonds du moteur
s'écartent de ceux de l'arrêté de quelques francs : tolérance de deux pour
mille.
"""
from __future__ import annotations

import datetime

import pytest
import yaml

from facade import Carriere, Simulateur, acquerir, compter, coordonner, limite_age
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

from test_donnees import _affiliations

NON_CADRE = "contractuel_public_non_cadre"
FRANC = 6.55957
PLAFOND_1965 = 12_240 / FRANC
UN_PLAFOND_1985 = 0.025 * 12_240 / 1.82 * 1.40 * 1.035


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(affiliation: str, revenus: dict[int, float]) -> Carriere:
    return Carriere(annee_naissance=1925, mois_naissance=1, jour_naissance=15, sexe="H",
                    age_liquidation=60.0,
                    lignes=[AnneeCarriere(annee=a, revenu=r, affiliation=affiliation)
                            for a, r in sorted(revenus.items())])


def _points(simulateur, carriere, regimes):
    """Les points d'une année, sommés sur les fiches nommées."""
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    par_annee: dict[int, float] = {}
    for r, annee, valeur, _ in droits.points:
        if r in regimes:
            par_annee[annee] = par_annee.get(annee, 0.0) + valeur
    return par_annee


IGRANTE = {"igrante", "igrante_tranche_2"}


def test_le_non_cadre_ne_cotise_qu_a_l_igrante_et_a_rien_avant_1960():
    affiliations = _affiliations()
    assert list(affiliations.regimes(NON_CADRE, 1955)) == ["regime_general"]
    assert list(affiliations.regimes(NON_CADRE, 1965)) == [
        "regime_general", "igrante", "igrante_tranche_2"]
    assert list(affiliations.regimes(NON_CADRE, 1975)) == ["regime_general", "ircantec"]
    assert affiliations.famille(NON_CADRE) == "public"


@pytest.mark.parametrize("annee", [1965, 1969])
def test_la_tranche_2_de_l_igrante_a_les_taux_de_la_tranche_1(annee):
    """Mêmes taux, même part salariale, mêmes points, de un à trois plafonds."""
    dossier = RACINE_DONNEES / "reference" / "regimes"
    jour = datetime.date(annee, 1, 1)

    def ligne(code):
        fiche = yaml.safe_load((dossier / f"{code}.yaml").read_text(encoding="utf-8"))
        lignes = [l for l in fiche["cotisation"] if l["du"] <= jour < l["au"]]
        assert len(lignes) == 1, (code, annee)
        return fiche, lignes[0]

    fiche, tranche_2 = ligne("igrante_tranche_2")
    _, tranche_1 = ligne("igrante")
    assert fiche["structure"]["points_de"] == "igrante"
    assert tranche_2["assiette"] == "tranche_1_3_pass"
    for cle in ("taux_cotisation_retraite", "part_salariale", "taux_calcul_points"):
        assert tranche_2[cle] == tranche_1[cle], cle


def test_le_non_cadre_paye_deux_plafonds_a_deux_fois_les_points_d_un_plafond(simulateur):
    carriere = _carriere(NON_CADRE, {1965: 2 * PLAFOND_1965})
    assert _points(simulateur, carriere, IGRANTE)[1965] == pytest.approx(
        2 * UN_PLAFOND_1985, rel=2e-3)
    assert _points(simulateur, carriere, {"ipacte"}) == {}


def test_la_remuneration_au_dela_de_trois_plafonds_ne_cotise_pas(simulateur):
    carriere = _carriere(NON_CADRE, {1965: 4 * PLAFOND_1965})
    assert _points(simulateur, carriere, IGRANTE)[1965] == pytest.approx(
        3 * UN_PLAFOND_1985, rel=2e-3)


def test_le_cadre_garde_l_igrante_sous_le_plafond_et_l_ipacte_au_dessus(simulateur):
    carriere = _carriere("contractuel_public", {1965: 2 * PLAFOND_1965})
    assert _points(simulateur, carriere, IGRANTE)[1965] == pytest.approx(
        UN_PLAFOND_1985, rel=2e-3)
    assert _points(simulateur, carriere, {"ipacte"})[1965] > 0


def test_le_non_cadre_a_la_limite_d_age_du_contractuel(simulateur):
    """L'agent contractuel de droit public, cadre ou non (fiche
    limite_age_contractuels) : soixante-cinq ans, sous la loi du 8 août 1947."""
    carriere = simulateur.carriere_simple(1940, "H", NON_CADRE, 22, 70, jour_naissance=15)
    radiation = limite_age.radiation(simulateur.scenario_actuel, carriere)
    assert (radiation.limite, radiation.version) == (65.0, "loi_de_1947")
