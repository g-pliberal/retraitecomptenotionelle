"""Les coefficients d'anticipation et d'ajournement de l'Agirc, de 1947 à 1956.

Fiche ``coefficients_anticipation_agirc_1947``. La convention collective
nationale du 14 mars 1947 liquide la retraite « lors de la cessation
d'activité, et, au plus tôt, à l'âge de 55 ans », la « retraite normale » à
soixante-cinq ans, et affecte les points d'un coefficient par année d'âge : de
0,40 à 0,93 avant, de 1,05 à 1,25 après (annexe I, article 6). L'avenant du
14 juin 1955 récrit cet article (arrêté d'extension du 28 mars 1956, Journal
officiel du 12 avril 1956, p. 3552-3553) : sa table d'anticipation, de 0,43 à
0,96, prend effet « au 1er juillet 1955 » (article 3) ; ses coefficients
d'ajournement, ceux de 1947, « cesseront de recevoir application à compter du
1er juillet 1956 », sauf à qui a plus de soixante-cinq ans au 30 juin 1956,
qui garde ceux de « l'âge atteint » ce jour-là. Le modèle faisait partir la
table des accords, 0,78 à soixante ans, du 1er janvier 1955, et y arrêtait
l'ajournement.
"""

from __future__ import annotations

import importlib.util
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from retraite_notionnelle import pont
from retraite_notionnelle.calendrier import date_d_effet

from facade import Simulateur, liquider


RACINE = Path(__file__).resolve().parents[1]
FICHE = RACINE / "data" / "reference" / "regles" / "coefficients_anticipation_agirc_1947.yaml"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


#: L'article 6 de l'annexe I dans la rédaction de l'avenant du 14 juin 1955,
#: tel que le Journal officiel du 12 avril 1956 l'imprime, page 3553 :
#: « Anticipation », de « 55 ans 0,43 » à « 64 — 0,96 » ; « Ajournement », de
#: « 66 ans 1,05 » à « 70 — 1,25 », « Et au delà 1,25 ».
ANTICIPATION_DE_1955 = {55: 0.43, 56: 0.50, 57: 0.57, 58: 0.64, 59: 0.71,
                        60: 0.78, 61: 0.83, 62: 0.88, 63: 0.92, 64: 0.96}
AJOURNEMENT_DE_1955 = {66: 1.05, 67: 1.10, 68: 1.15, 69: 1.20, 70: 1.25}


def _parametres(version: str = "convention_du_14_mars_1947") -> dict:
    fiche = yaml.safe_load(FICHE.read_text(encoding="utf-8"))
    return next(v for v in fiche["versions"] if v["id"] == version)["contenu"]["parametres"]


def _coefficient(simulateur: Simulateur, annee: int, age: float) -> float:
    """Le coefficient des points de l'Agirc d'un cadre qui liquide à ``age``
    l'année ``annee``, sous la période de l'Agirc de cette année-là."""
    carriere = simulateur.carriere_simple(
        annee_naissance=annee - int(age), sexe="H", affiliation="salarie_prive_cadre",
        age_debut=25, age_liquidation=age)
    periode = simulateur.catalogue["agirc"].a_la_date(date_d_effet(carriere))
    return liquider.abattement_points(
        simulateur.scenario_actuel, periode, carriere, 120, 120, age, annee)


def _au_jour(simulateur: Simulateur, naissance: tuple[int, int, int],
             effet: tuple[int, int]) -> float:
    """Le coefficient des points de l'Agirc d'un cadre né ce jour (année,
    mois, quantième) dont la pension prend effet le premier de ce mois (année,
    mois), sous la période de l'Agirc de ce jour-là. L'âge se compte du mois
    de la naissance pour qui est né un premier, du mois suivant sinon."""
    annee, mois, quantieme = naissance
    origine = annee * 12 + mois - 1 + (0 if quantieme == 1 else 1)
    age = (effet[0] * 12 + effet[1] - 1 - origine) / 12
    carriere = simulateur.carriere_simple(
        annee_naissance=annee, sexe="H", affiliation="salarie_prive_cadre", age_debut=25,
        age_liquidation=age, mois_naissance=mois, jour_naissance=quantieme)
    jour = date_d_effet(carriere)
    assert jour == f"{effet[0]:04d}-{effet[1]:02d}-01"
    periode = simulateur.catalogue["agirc"].a_la_date(jour)
    return liquider.abattement_points(
        simulateur.scenario_actuel, periode, carriere, 120, 120, age, effet[0])


def test_la_table_du_moteur_est_celle_que_la_fiche_cite():
    """L'anticipation est la table de l'article 6, ligne pour ligne ; son
    ajournement, 5 % par année révolue au-delà de soixante-cinq ans jusqu'à
    1,25, ce que les périodes de 1947 au 30 juin 1956 servent par la
    majoration par âge seul."""
    parametres = _parametres()
    assert pont.constante_du_droit("liquider", "COEFFICIENTS_CONVENTION_1947") == {
        int(age): coefficient for age, coefficient in parametres["anticipation"].items()}
    assert {int(age): coefficient for age, coefficient in parametres["ajournement"].items()} == {
        66: 1.05, 67: 1.10, 68: 1.15, 69: 1.20, 70: 1.25}
    assert (parametres["age_minimum"], parametres["age_normal"]) == (55, 65)


@pytest.mark.parametrize("age, attendu", [
    (55, 0.40), (56, 0.47), (57, 0.54), (58, 0.61), (59, 0.66), (59.9, 0.66),
    (60, 0.72), (61, 0.76), (62, 0.81), (62.75, 0.81), (63, 0.87), (64, 0.93), (64.99, 0.93),
    (65, 1.0), (65.9, 1.0), (66, 1.05), (67, 1.10), (67.5, 1.10), (68, 1.15), (69, 1.20),
    (70, 1.25), (72, 1.25),
])
def test_un_cadre_parti_en_1950_prend_la_ligne_de_son_age(simulateur, age, attendu):
    """L'âge révolu : parti à soixante-deux ans et neuf mois, 0,81, la ligne de
    soixante-deux ans, quand la table des accords lui servait 0,91 ; à
    soixante-sept ans et demi, 1,10 ; « 70 ans et au delà », 1,25."""
    assert _coefficient(simulateur, 1950, age) == pytest.approx(attendu)


@pytest.mark.parametrize("annee", [1947, 1951, 1952, 1953, 1954])
def test_la_table_vaut_de_1947_a_1954(simulateur, annee):
    assert _coefficient(simulateur, annee, 60) == pytest.approx(0.72)
    assert _coefficient(simulateur, annee, 68) == pytest.approx(1.15)


def test_la_fiche_cite_la_table_de_l_avenant_du_14_juin_1955():
    """La version de la fiche porte les deux colonnes du Journal officiel,
    ligne pour ligne, et les deux âges de l'article : « l'ajournement ou
    l'anticipation au plus tôt à cinquante-cinq ans », la « retraite normale
    […] calculée à l'âge de soixante-cinq ans »."""
    parametres = _parametres("avenant_du_14_juin_1955")
    assert {int(a): c for a, c in parametres["anticipation"].items()} == ANTICIPATION_DE_1955
    assert {int(a): c for a, c in parametres["ajournement"].items()} == AJOURNEMENT_DE_1955
    assert (parametres["age_minimum"], parametres["age_normal"]) == (55, 65)


def test_le_cadre_de_67_ans_d_avril_1955_garde_l_ajournement_de_1947(simulateur):
    """L'exemple de la correction, posé à la main. Né le 1er janvier 1888, le
    cadre a soixante-sept ans et trois mois le 1er avril 1955, où sa pension
    prend effet. L'article 1er de l'avenant du 14 juin 1955 ne prend effet
    qu'« au 1er juillet 1955 » (article 3) : l'article 6 de 1947 vaut encore,
    à sa ligne « 67 - 1,10 ». 1 000 points × 1,10 = 1 100 points servis ; le
    modèle, dont la table des accords partait du 1er janvier 1955 sans
    ajournement, en servait 1 000."""
    coefficient = _au_jour(simulateur, (1888, 1, 1), (1955, 4))
    assert coefficient == pytest.approx(1.10)
    assert 1000 * coefficient == pytest.approx(1100.0)


@pytest.mark.parametrize("naissance, effet, attendu", [
    # La veille : la dernière date d'effet d'avant le 1er juillet 1955, sous
    # l'article 6 de 1947. « 60 - 0,72 » ; à soixante-deux ans et neuf mois,
    # la ligne de l'âge révolu, « 62 - 0,81 » ; « 67 - 1,10 ».
    ((1895, 6, 1), (1955, 6), 0.72),
    ((1892, 9, 1), (1955, 6), 0.81),
    ((1888, 6, 1), (1955, 6), 1.10),
    # Le jour même, sous l'avenant : « 60 — 0,78 » ; « 67 — 1,10 », que
    # l'avenant garde un an encore.
    ((1895, 7, 1), (1955, 7), 0.78),
    ((1888, 7, 1), (1955, 7), 1.10),
])
def test_la_table_de_1947_cede_au_1er_juillet_1955(simulateur, naissance, effet, attendu):
    """« Les dispositions de l'article 1er prendront effet au 1er juillet
    1955 » (avenant du 14 juin 1955, article 3)."""
    assert _au_jour(simulateur, naissance, effet) == pytest.approx(attendu)


@pytest.mark.parametrize("age, attendu", [
    *ANTICIPATION_DE_1955.items(), (65, 1.0), *AJOURNEMENT_DE_1955.items(), (72, 1.25)])
def test_du_1er_juillet_1955_au_30_juin_1956_la_table_de_l_avenant(simulateur, age, attendu):
    """Chaque ligne de l'avenant, à l'anniversaire : le cadre né un 1er
    juillet qui a cet âge le 1er juillet 1955, premier jour de l'avenant, et
    celui né un 1er juin qui l'a le 1er juin 1956, dernière date d'effet
    d'avant la fin de l'ajournement ; rien à soixante-cinq ans, « Et au delà
    1,25 » à soixante-douze."""
    assert _au_jour(simulateur, (1955 - age, 7, 1), (1955, 7)) == pytest.approx(attendu)
    assert _au_jour(simulateur, (1956 - age, 6, 1), (1956, 6)) == pytest.approx(attendu)


@pytest.mark.parametrize("naissance, effet, attendu", [
    # La veille, le 1er juin 1956 : l'ajournement de l'âge de la liquidation,
    # soixante-huit ans et cinq mois, « 68 — 1,15 ».
    ((1888, 1, 1), (1956, 6), 1.15),
    # Dès le 1er juillet 1956, l'âge atteint au 30 juin 1956 : né le 1er
    # janvier 1888, soixante-huit ans, 1,15, qu'il liquide à soixante-huit ans
    # et demi, à soixante-neuf ans (et non 1,20) ou à soixante-douze.
    ((1888, 1, 1), (1956, 7), 1.15),
    ((1888, 1, 1), (1957, 1), 1.15),
    ((1888, 1, 1), (1960, 1), 1.15),
    # Né le 30 juin 1890, soixante-six ans ce jour-là : « 66 ans 1,05 », à
    # soixante-six ans comme à soixante-neuf.
    ((1890, 6, 30), (1956, 7), 1.05),
    ((1890, 6, 30), (1959, 7), 1.05),
    # Né le 1er juillet 1890, soixante-cinq ans encore le 30 juin 1956 : la
    # table n'a pas de ligne avant soixante-six ans. Sa pension part du 1er
    # octobre, d'une demande du troisième trimestre : au 30 juin, il n'avait
    # « pas encore demandé la liquidation ».
    ((1890, 7, 1), (1956, 10), 1.0),
    ((1890, 7, 1), (1958, 7), 1.0),
    # Né le 1er janvier 1891, soixante-cinq ans et cinq mois : de même.
    ((1891, 1, 1), (1957, 1), 1.0),
    # Né le 1er janvier 1886, soixante-dix ans passés : « Et au delà 1,25 ».
    ((1886, 1, 1), (1958, 1), 1.25),
    # Né le 1er janvier 1895, soixante et un ans au 30 juin 1956 : parti à
    # soixante-sept ans, plus d'ajournement.
    ((1895, 1, 1), (1962, 1), 1.0),
    # L'anticipation ne bouge pas : « 60 — 0,78 ».
    ((1896, 7, 1), (1956, 7), 0.78),
])
def test_des_le_1er_juillet_1956_l_ajournement_est_celui_de_l_age_atteint_la_veille(
        simulateur, naissance, effet, attendu):
    """« Les coefficients d'ajournement […] cesseront de recevoir application
    à compter du 1er juillet 1956. Toutefois, à titre transitoire, les
    intéressés âgés de plus de soixante-cinq ans au 30 juin 1956 continueront
    à bénéficier […], lorsqu'il s'agit d'agents n'ayant pas encore demandé la
    liquidation de leur allocation, des coefficients correspondant à l'âge
    atteint par eux au 30 juin 1956 » (avenant du 14 juin 1955, article
    1er)."""
    assert _au_jour(simulateur, naissance, effet) == pytest.approx(attendu)


def test_les_periodes_de_l_agirc_se_coupent_aux_jours_de_l_avenant(simulateur):
    """Au jour près, la veille et le jour même : la table de 1947 jusqu'au
    30 juin 1955 ; l'ajournement de l'âge de la liquidation jusqu'au 30 juin
    1956, puis celui de l'âge atteint ce jour-là ; plus rien de tout cela à la
    période du 1er avril 1983 (arrêté du 21 mars 1983, JORFTEXT000000286775)."""
    agirc = simulateur.catalogue["agirc"]

    def lue(jour: str) -> tuple:
        periode = agirc.a_la_date(jour)
        return (periode.bareme_anticipation, periode.surcote_points,
                periode.surcote_par_trimestre, periode.surcote_a_l_age_atteint_le)

    assert lue("1955-06-30") == ("convention_1947", "par_age_seul", 0.0125, None)
    assert lue("1955-07-01") == (None, "par_age_seul", 0.0125, None)
    assert lue("1956-06-30") == (None, "par_age_seul", 0.0125, None)
    assert lue("1956-07-01") == (None, "par_age_seul", 0.0125, "1956-06-30")
    assert lue("1983-03-31") == (None, "par_age_seul", 0.0125, "1956-06-30")
    assert lue("1983-04-01") == (None, "aucune", None, None)


@pytest.mark.parametrize("annee, age, attendu", [
    (1965, 60, 0.78), (1965, 64, 0.96), (1965, 65, 1.0), (1965, 67, 1.0), (1965, 70, 1.0),
    (1982, 60, 0.78), (1982, 67, 1.0),
])
def test_une_autre_epoque_ne_bouge_pas(simulateur, annee, age, attendu):
    """Ce que la correction ne doit pas déplacer : le cadre de 1965 ou de 1982,
    qui n'avait pas soixante-cinq ans au 30 juin 1956, garde la table des
    âges aux années pleines et n'a aucun ajournement."""
    assert _coefficient(simulateur, annee, age) == pytest.approx(attendu)


def test_la_pension_d_un_cadre_de_1882_parti_a_67_ans_est_majoree(simulateur):
    """La formule affichée dit le coefficient : le cadre né en 1882, parti en
    1949 à soixante-sept ans, 1,10 ; celui de 1888, parti en 1948 à soixante
    ans, 0,72."""
    for naissance, age, mot in ((1882, 67, "coefficient de majoration 1.1000"),
                                (1888, 60, "coefficient d'anticipation 0.7200")):
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="salarie_prive_cadre",
            age_debut=25, age_liquidation=age, niveau_salaire=2.0)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        agirc = next(p for p in resultat.pensions_par_regime if p.regime == "agirc")
        assert mot in agirc.detail


def test_la_pension_du_cadre_d_avril_1955_affiche_sa_majoration(simulateur):
    """Le même cadre, sa pension calculée de bout en bout : né le 1er janvier
    1888, parti à soixante-sept ans et trois mois, sa pension de l'Agirc prend
    effet le 1er avril 1955 et sa formule affiche 1,10."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1888, sexe="H", affiliation="salarie_prive_cadre", age_debut=25,
        age_liquidation=67.25, mois_naissance=1, jour_naissance=1, niveau_salaire=2.0)
    assert date_d_effet(carriere) == "1955-04-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    agirc = next(p for p in resultat.pensions_par_regime if p.regime == "agirc")
    assert "coefficient de majoration 1.1000" in agirc.detail


def test_le_paquet_porte_les_trois_periodes_de_l_ajournement():
    """Le moteur JavaScript lit dans le paquet la table de 1947 sur les seules
    pensions prenant effet avant le 1er juillet 1955, l'ajournement jusqu'à la
    période de 1983, et, du 1er juillet 1956, le jour dont l'âge atteint le
    fige. Aucun autre régime ne porte ce jour."""
    chemin = RACINE / "scripts" / "construire_donnees.py"
    specification = importlib.util.spec_from_file_location("construire_donnees", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    regimes = module._regimes()
    agirc = next(r for r in regimes if r["code"] == "agirc")
    lues = [(p["du"], p["au"], p.get("bareme_anticipation"), p["surcote_points"],
             p.get("surcote_par_trimestre"), p.get("surcote_pas_trimestres"),
             p.get("surcote_age_maximum"), p.get("surcote_a_l_age_atteint_le"))
            for p in agirc["liquidation"]]
    ajournement = ("par_age_seul", 0.0125, 4, 70)
    assert lues[:3] == [
        ("1947-01-01", "1955-07-01", "convention_1947", *ajournement, None),
        ("1955-07-01", "1956-07-01", None, *ajournement, None),
        ("1956-07-01", "1983-04-01", None, *ajournement, "1956-06-30"),
    ]
    assert len(lues) > 3
    for periode in agirc["liquidation"][3:]:
        assert "bareme_anticipation" not in periode
        assert "surcote_a_l_age_atteint_le" not in periode
        assert periode["surcote_points"] == "aucune"
    assert {r["code"] for r in regimes for p in r.get("liquidation") or ()
            if "surcote_a_l_age_atteint_le" in p} == {"agirc"}


#: Le portage, sur les mêmes âges : la table seule, et par la période.
_JUMEAU = """
import { coefficientConvention1947, coefficientPourAge }
  from "./moteur/js/droit/liquider.js";
const ages = JSON.parse(process.argv[1]);
const periode = { bareme_anticipation: "convention_1947" };
process.stdout.write(JSON.stringify({
  table: ages.map((age) => coefficientConvention1947(age)),
  periode: ages.map((age) => coefficientPourAge(null, periode, null, age)),
}));
"""


def test_le_portage_javascript_rend_la_table_de_la_fiche():
    """De cinquante à soixante-quinze ans, mois par mois : la ligne de l'âge
    révolu, la première avant cinquante-cinq ans, un à soixante-cinq ans et
    au-delà."""
    anticipation = {int(age): c for age, c in _parametres()["anticipation"].items()}
    ages = [50 + mois / 12 for mois in range(0, 12 * 25)]
    attendu = [1.0 if math.floor(age + 1e-9) >= 65
               else anticipation[max(55, math.floor(age + 1e-9))] for age in ages]
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", _JUMEAU, json.dumps(ages)],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr
    obtenu = json.loads(execution.stdout)
    assert obtenu == {"table": attendu, "periode": attendu}
