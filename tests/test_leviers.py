"""Les trois leviers qui équilibreraient le système, confrontés au COR.

Le rapport annuel du COR de juin 2026 chiffre ce que la pension, le taux de
prélèvement ou l'âge devrait faire, seul, pour équilibrer chaque année
(figure 2.24), et l'ajustement immédiat qui équilibrerait en moyenne jusqu'en
2030, 2045, 2050 ou 2070 (tableau 2.11) ; le dépôt fait de même de son bilan
(``retraite_notionnelle.leviers`` ; action 138, étape 3). Ce module tient
trois choses :

* LE TÉMOIN (``tests/temoins/cor_leviers_2026.json``,
  ``scripts/fetch/cor_leviers.py``), et ce qu'il tient de lui-même.
* LE GESTE DE L'ÂGE. Le COR n'écrit pas comment il passe d'un manque à un
  âge. Appliqué à ses propres séries, celui du module redonne ses âges
  d'équilibre à moins d'un dixième d'année, chaque année de 2030 à 2070,
  quand les deux tiers de ceux que le recul retient comptent parmi les
  cotisants ; tous, il en demanderait moins, la moitié — la part que le dépôt
  a lue dans les évaluations de 2010 —, un peu plus.
* LE SIMULATEUR DU COR, fermé depuis juillet 2026, dont des copies gardent
  le code et les données de 2019 et de 2021 (``tests/temoins/cor_simulateur.json``,
  ``scripts/fetch/cor_simulateur.py``) : sur ses propres séries, le geste de
  l'âge du module est le sien.
* LA CONFRONTATION du système actuel : sous la référence du COR, ses trois
  leviers et son tax gap sont ceux du COR, à l'arrondi de quelques centièmes.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle.leviers import (
    HORIZONS_COR,
    Demographie,
    ecarts_sur_horizon,
    leviers,
    population_entre,
    releve_age,
)

RACINE = Path(__file__).resolve().parents[1]
TEMOIN = RACINE / "tests" / "temoins" / "cor_leviers_2026.json"
ANNEES = tuple(range(2030, 2071, 5))

#: Les retraités de droit direct, fin 2023, que la DREES compte (17,2
#: millions) : le COR ne publie ses effectifs qu'en croissance (tableau 2.1).
#: Un demi-million de plus ou de moins déplace d'un vingtième la part des
#: retenus en emploi qui refait ses âges.
RETRAITES_2023 = 17.2e6

#: Le témoin du simulateur du COR : deux millésimes de ses données, les six
#: scénarios de chacun, et les huit séries dont son levier de l'âge se sert.
TEMOIN_SIMULATEUR = RACINE / "tests" / "temoins" / "cor_simulateur.json"
MILLESIMES_DU_SIMULATEUR = ("2019", "2021")
SCENARIOS_DU_SIMULATEUR = ("1", "2", "3", "4", "5", "6")
SERIES_DU_SIMULATEUR = ("NR", "NC", "G", "T", "P", "dP", "PdP", "A")


@pytest.fixture(scope="module")
def cor() -> dict:
    return json.loads(TEMOIN.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def simulateur_cor() -> dict:
    return json.loads(TEMOIN_SIMULATEUR.read_text(encoding="utf-8"))


def test_le_temoin_du_cor_dit_sa_source_et_redonne_le_rapport(cor):
    """La source écrite ; chaque levier de 2024 à 2070, spontané et
    d'équilibre ; les quatre horizons ; et ce que le rapport imprime (p. 124
    et 126) : 67,6 ans en 2070 au lieu de 64,6, la pension relative de 45,3 à
    37,9 %, le pension gap de 8,6 % et le tax gap de 2,8 points en 2070. Le
    tax gap et le pension gap ont le rapport des revenus d'activité aux
    pensions, un peu plus de trois, à chaque horizon."""
    for champ in ("editeur", "reference", "url", "lu_le"):
        assert cor["source"].get(champ), champ
    for levier in ("pension_relative", "age", "taux_prelevement"):
        for serie in ("spontane", "equilibre"):
            assert sorted(map(int, cor["leviers"][levier][serie])) == list(range(2024, 2071))
    age, pension = cor["leviers"]["age"], cor["leviers"]["pension_relative"]
    assert round(age["equilibre"]["2070"], 1) == 67.6
    assert round(age["spontane"]["2070"], 1) == 64.6
    assert round(pension["spontane"]["2070"], 3) == 0.453
    assert round(pension["equilibre"]["2070"], 3) == 0.379
    ecarts = cor["ecarts_sur_horizon"]
    assert sorted(map(int, ecarts["pension_gap"])) == list(HORIZONS_COR)
    assert round(ecarts["pension_gap"]["2070"], 3) == -0.086
    assert round(ecarts["tax_gap"]["2070"], 1) == 2.8
    for horizon in map(str, HORIZONS_COR):
        rapport = -ecarts["tax_gap"][horizon] / 100 / ecarts["pension_gap"][horizon]
        assert 0.30 < rapport < 0.34, horizon


class _Population:
    """Une pyramide plate : ``par_age`` personnes à chaque âge."""

    def __init__(self, par_age: float) -> None:
        self.par_age = par_age

    def effectif(self, age: int, annee: int) -> float:
        return self.par_age


def test_le_recul_deplace_des_generations_entieres_et_avance_sur_une_marge():
    """Sur une pyramide plate de 800 000 personnes par âge, la population
    entre deux âges fractionnaires est leur écart fois une génération ; le
    recul qui relève le rapport des cotisants aux retraités se lit à la main :
    reculer d'un an, la moitié des retenus en emploi, fait de 30 millions de
    cotisants pour 20 millions de retraités 30,4 pour 19,2. Sans manque, pas
    de recul ; avec une marge, l'âge avance."""
    plate = _Population(800_000.0)
    assert population_entre(plate, 2050, 64.5, 66.0) == pytest.approx(1.2e6)
    assert population_entre(plate, 2050, 66.0, 64.5) == pytest.approx(-1.2e6)
    rapport = (30.4 / 19.2) / (30.0 / 20.0)
    assert releve_age(rapport, 20e6, 30e6, plate, 2050, 64.5, 0.5) == pytest.approx(1.0, abs=1e-5)
    assert releve_age(1.0, 20e6, 30e6, plate, 2050) == pytest.approx(0.0, abs=1e-5)
    assert releve_age(0.95, 20e6, 30e6, plate, 2050) < 0.0
    assert (releve_age(1.1, 20e6, 30e6, plate, 2050, part_en_emploi=1.0)
            < releve_age(1.1, 20e6, 30e6, plate, 2050, part_en_emploi=0.5))


def _bilan(soldes: dict[int, float], depenses: dict[int, float]):
    """Un bilan minimal : un solde et une dépense par année, en part de PIB."""
    lignes = {annee: SimpleNamespace(
        annee=annee,
        solde=lambda scenario, s=soldes[annee]: s,
        depense=lambda scenario, d=depenses[annee]: d,
        coefficient=lambda scenario, s=soldes[annee], d=depenses[annee]: (d + s) / d)
        for annee in soldes}
    return SimpleNamespace(annee=lignes.get)


def test_les_leviers_et_les_ecarts_se_lisent_dans_le_bilan():
    """Un système qui dépense 14 % du PIB et en encaisse 12,6 : la pension
    doit perdre 10 %, le taux gagner 1,4 point de PIB rapporté aux revenus
    d'activité, 3,5 points quand ils font 40 % du PIB. Sur deux années de même
    PIB, l'une juste, l'autre ainsi, le pension gap est la moitié du manque
    sur la dépense, et le tax gap la moitié du manque sur les revenus."""
    bilan = _bilan({2030: 0.0, 2031: -0.014}, {2030: 0.14, 2031: 0.14})
    plate = _Population(800_000.0)
    demographie = {annee: Demographie(retraites=20e6, cotisants=30e6) for annee in (2030, 2031)}
    resultat = leviers(bilan, "actuel", 0.4, demographie, plate, (2030, 2031))
    assert resultat[2031].pension == pytest.approx(-0.1)
    assert resultat[2031].prelevement == pytest.approx(0.035)
    assert resultat[2030].age == pytest.approx(0.0, abs=1e-5)
    assert resultat[2031].age > 0.0
    ecarts = ecarts_sur_horizon(bilan, "actuel", 0.4, {2030: 1.0, 2031: 1.0}, 2030, 2031)
    assert ecarts.pension_gap == pytest.approx(-0.05)
    assert ecarts.tax_gap == pytest.approx(0.0175)


def test_le_solveur_dose_chaque_levier_pour_le_solde_vise():
    """Le solveur inverse (action 138, étape 10 ; registre,
    ``simulateur_aurain``) : le solde qu'on se fixe, et ce que chaque levier,
    seul, doit faire pour l'atteindre. Le système du test précédent, 40 % de
    revenus d'activité, 20 millions de retraités et 30 de cotisants, une
    pyramide plate de 800 000 personnes par âge : pour un déficit de 0,7 point
    de PIB au lieu de 1,4, la pension perd 5 % (13,3 de dépense pour 12,6 de
    ressources et 0,7 de déficit), le taux gagne 1,75 point (0,7 sur 40), et
    l'âge recule de 25/26 d'an — 769 231 retraités de moins, 384 615 cotisants
    de plus, 12,76 de ressources pour 13,46 de dépense. Pour un excédent de
    0,7 point : 15 %, 5,25 points, 75/26 d'an. L'année juste, viser un déficit
    de 0,7 point rend 5 % de pension et 1,75 point de taux, et avance l'âge de
    15/16 d'an. Viser l'équilibre redonne les leviers de l'équilibre, au bit
    près."""
    bilan = _bilan({2030: 0.0, 2031: -0.014}, {2030: 0.14, 2031: 0.14})
    plate = _Population(800_000.0)
    demographie = {annee: Demographie(retraites=20e6, cotisants=30e6) for annee in (2030, 2031)}

    def vise(solde: float) -> dict:
        return leviers(bilan, "actuel", 0.4, demographie, plate, (2030, 2031), solde_vise=solde)

    deficit, excedent = vise(-0.007), vise(0.007)
    assert deficit[2031].pension == pytest.approx(-0.05)
    assert deficit[2031].prelevement == pytest.approx(0.0175)
    assert deficit[2031].age == pytest.approx(25 / 26, abs=1e-5)
    assert excedent[2031].pension == pytest.approx(-0.15)
    assert excedent[2031].prelevement == pytest.approx(0.0525)
    assert excedent[2031].age == pytest.approx(75 / 26, abs=1e-5)
    assert deficit[2030].pension == pytest.approx(0.05)
    assert deficit[2030].prelevement == pytest.approx(-0.0175)
    assert deficit[2030].age == pytest.approx(-15 / 16, abs=1e-5)
    assert vise(0.0) == leviers(bilan, "actuel", 0.4, demographie, plate, (2030, 2031))


def _retraites_par_taux(annee: int) -> float:
    """Les retraités de droit direct que le COR compte, à l'année : ceux de
    la DREES fin 2023, qui croissent comme le COR les fait croître
    (``croissance_depense_retraite.csv``), sous-période par sous-période ; la
    première, 2002-2025, vaut pour 2024 et 2025."""
    import csv

    chemin = RACINE / "data" / "reference" / "macro" / "croissance_depense_retraite.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = [ligne for ligne in csv.DictReader(l for l in flux if not l.startswith("#"))
                  if ligne["grandeur"] == "retraites"]
    retraites = RETRAITES_2023
    for ligne in lignes:
        debut, fin = map(int, ligne["periode"].split("-"))
        debut = max(debut, 2023)
        retraites *= (1.0 + float(ligne["taux"])) ** max(0, min(annee, fin) - debut)
    return retraites


@pytest.mark.parametrize("part_en_emploi, ecart_minimal, ecart_maximal", [
    (0.65, -0.1, 0.1),
    (0.5, 0.0, 0.3),
    (1.0, -0.4, 0.0),
])
def test_le_geste_de_l_age_refait_les_ages_d_equilibre_du_cor(
        cor, part_en_emploi, ecart_minimal, ecart_maximal):
    """Sur les séries du COR seules — ses cotisants par retraité, sa pension
    relative spontanée et d'équilibre, son âge spontané, où se prend la
    génération déplacée —, le recul du module redonne l'âge d'équilibre du
    COR à un dixième d'année près, chaque année de 2030 à 2070, quand les deux
    tiers des retenus comptent parmi les cotisants. La moitié, la part que le
    dépôt a lue (``Parametres.part_reportes_en_emploi``), demande un peu plus
    d'âge, jusqu'à 0,3 an en 2070 ; tous, un peu moins."""
    from retraite_notionnelle.donnees.equilibre import DecompositionDepense
    from retraite_notionnelle.donnees.population import Population

    population = Population(RACINE / "data")
    decomposition = DecompositionDepense(RACINE / "data" / "reference" / "macro")
    age, pension = cor["leviers"]["age"], cor["leviers"]["pension_relative"]
    for annee in ANNEES:
        cle = str(annee)
        rapport = pension["spontane"][cle] / pension["equilibre"][cle]
        retraites = _retraites_par_taux(annee)
        cotisants = decomposition.valeur("cotisants_par_retraite", "ensemble", annee) * retraites
        recul = releve_age(rapport, retraites, cotisants, population, annee,
                           age["spontane"][cle], part_en_emploi)
        publie = age["equilibre"][cle] - age["spontane"][cle]
        assert ecart_minimal <= recul - publie <= ecart_maximal, (annee, recul, publie)


def test_le_temoin_du_simulateur_dit_ses_copies_et_redonne_ses_series(simulateur_cor):
    """Les données du simulateur du COR, en deux millésimes que des copies
    gardent : chacun dit son adresse d'origine, la copie lue et son
    empreinte ; les huit séries du levier de l'âge, aux six scénarios, chaque
    cinquième année de 2030 à 2070. Et trois valeurs lues dans les fichiers,
    en milliers : les retraités de droit direct du scénario 1 en 2030, 18 662
    en 2019 et 18 572 en 2021, et l'effectif d'une génération, 855."""
    for millesime in MILLESIMES_DU_SIMULATEUR:
        source = simulateur_cor["millesimes"][millesime]["source"]
        for champ in ("url", "copie", "sha256", "lu_le"):
            assert source.get(champ), (millesime, champ)
        series = simulateur_cor["millesimes"][millesime]["series"]
        assert sorted(series) == sorted(SERIES_DU_SIMULATEUR)
        for nom in SERIES_DU_SIMULATEUR:
            assert sorted(series[nom]) == list(SCENARIOS_DU_SIMULATEUR), nom
            for scenario in SCENARIOS_DU_SIMULATEUR:
                assert sorted(map(int, series[nom][scenario])) == list(ANNEES), (nom, scenario)
    series_2019 = simulateur_cor["millesimes"]["2019"]["series"]
    series_2021 = simulateur_cor["millesimes"]["2021"]["series"]
    assert round(series_2019["NR"]["1"]["2030"]) == 18662
    assert round(series_2021["NR"]["1"]["2030"]) == 18572
    assert round(series_2019["G"]["1"]["2030"]) == 855


def _solde_du_simulateur(serie: dict, recul: float) -> float:
    """Le solde que le simulateur du COR calcule quand l'âge recule de
    ``recul`` ans, la pension et le taux laissés à leur trajectoire, rapporté
    aux revenus d'activité : son code (``js/script.js``, l. 403 et 411),
    ``nb = (NR − G·Δ) / (NC + 0,5·G·Δ)`` retraités par cotisant, et
    ``T − nb·(P + dP)``, au facteur ``B`` près, la part de ces revenus dans
    le PIB."""
    retraites_par_cotisant = ((serie["NR"] - serie["G"] * recul)
                              / (serie["NC"] + 0.5 * serie["G"] * recul))
    return serie["T"] - retraites_par_cotisant * (serie["P"] + serie["dP"])


def test_le_geste_de_l_age_est_celui_du_simulateur_du_cor(simulateur_cor):
    """Le simulateur du COR ne cherche pas l'âge : on le règle, et il dit le
    solde. Son code retire G retraités par année de recul, G l'effectif d'une
    génération qui arrive aux âges de la retraite, et en compte la moitié
    parmi les cotisants. Le geste du module, sur une pyramide où chaque âge
    compte G personnes et la moitié des retenus en emploi : à chaque
    millésime, chaque scénario, chaque cinquième année de 2030 à 2070, le
    recul qu'il rend est celui qui annule le solde du simulateur — la racine
    de ``T·(NC + G·Δ/2) = (P + dP)·(NR − G·Δ)`` —, à un cent-millième d'année
    près ; en avance quand le système a une marge, comme au scénario 1 de
    2019 en 2070."""
    for millesime in MILLESIMES_DU_SIMULATEUR:
        series = simulateur_cor["millesimes"][millesime]["series"]
        for scenario in SCENARIOS_DU_SIMULATEUR:
            for annee in ANNEES:
                serie = {nom: series[nom][scenario][str(annee)] for nom in SERIES_DU_SIMULATEUR}
                depense = serie["P"] + serie["dP"]
                assert depense == pytest.approx(serie["PdP"], abs=1e-8)
                attendu = ((serie["NR"] * depense - serie["NC"] * serie["T"])
                           / (serie["G"] * (depense + 0.5 * serie["T"])))
                assert _solde_du_simulateur(serie, attendu) == pytest.approx(0.0, abs=1e-12)
                rapport = serie["NR"] * depense / (serie["NC"] * serie["T"])
                recul = releve_age(rapport, serie["NR"], serie["NC"], _Population(serie["G"]),
                                   annee, serie["A"], 0.5)
                assert recul == pytest.approx(attendu, abs=1e-5), (millesime, scenario, annee)
    series_2019 = simulateur_cor["millesimes"]["2019"]["series"]
    serie = {nom: series_2019[nom]["1"]["2070"] for nom in SERIES_DU_SIMULATEUR}
    assert _solde_du_simulateur(serie, 0.0) > 0.0
    rapport = serie["NR"] * serie["PdP"] / (serie["NC"] * serie["T"])
    assert releve_age(rapport, serie["NR"], serie["NC"], _Population(serie["G"]),
                      2070, serie["A"], 0.5) < 0.0


@lru_cache(maxsize=None)
def _leviers(scenario: str):
    from retraite_notionnelle import Parametres
    from retraite_notionnelle.leviers import leviers_du_modele

    return leviers_du_modele(Parametres(), scenario)


def test_les_leviers_du_systeme_actuel_sont_ceux_du_cor(cor):
    """Sous la référence du COR, chaque année de 2030 à 2070 : le recul de
    l'âge du système actuel est celui du COR à 0,1 an près (3,06 ans en 2070,
    3,02 au COR) ; le relèvement du taux, à 0,15 point (5,63 points en 2070,
    5,56) ; la baisse de la pension, à un point, le modèle rognant un peu
    moins — sa dépense compte, avec les pensions, ce que le levier n'atteint
    pas."""
    annuels = _leviers("actuel").annuels
    leviers_cor = cor["leviers"]
    for annee in ANNEES:
        cle = str(annee)
        modele = annuels[annee]
        age = leviers_cor["age"]["equilibre"][cle] - leviers_cor["age"]["spontane"][cle]
        taux = (leviers_cor["taux_prelevement"]["equilibre"][cle]
                - leviers_cor["taux_prelevement"]["spontane"][cle])
        pension = (leviers_cor["pension_relative"]["equilibre"][cle]
                   / leviers_cor["pension_relative"]["spontane"][cle] - 1.0)
        assert abs(modele.age - age) < 0.1, (annee, modele.age, age)
        assert abs(modele.prelevement - taux) < 0.0015, (annee, modele.prelevement, taux)
        assert 0.0 <= modele.pension - pension < 0.01, (annee, modele.pension, pension)


def test_le_tax_gap_du_systeme_actuel_est_celui_du_cor(cor):
    """Sur les quatre horizons du tableau 2.11, cumulés en euros constants
    depuis 2026 : le tax gap du système actuel est celui du COR à 0,1 point
    près (2,78 points en 2070, 2,76 au COR) ; le pension gap, à un
    demi-point, le modèle rognant un peu moins (8,2 % en 2070, 8,6 %)."""
    horizons = _leviers("actuel").horizons
    ecarts = cor["ecarts_sur_horizon"]
    for fin in HORIZONS_COR:
        modele = horizons[fin]
        assert abs(100 * modele.tax_gap - ecarts["tax_gap"][str(fin)]) < 0.1, fin
        assert 0.0 <= modele.pension_gap - ecarts["pension_gap"][str(fin)] < 0.005, fin


def test_la_proposition_finit_en_excedent_avec_sa_taxe_sur_le_terrain():
    """La proposition, qui suit son compte, finissait sa trajectoire à
    l'équilibre. Avec le point de taxe sur la valeur du terrain (décisions 80 et
    81 du programme, au coût depuis le 9 novembre 2026), elle la finit en
    excédent : en 2070, chaque levier joue dans le sens du relâchement. Son
    manque est celui de la transition : l'argent de l'État cesse d'un coup en
    2026, les cotisations du privé passent d'un coup à 18 % en 2030, et les
    pensions ne rejoignent le compte que par cinquièmes après chacune de ces
    dates (décisions 154 et 87). Il vaut un point et demi de prélèvement
    jusqu'en 2050, un demi-point sur 2026-2070, où le système actuel en demande
    près de trois. En 2029, les cotisations du privé étant encore là, il n'y en a
    plus.

    REMESURÉ LE 1er JANVIER 2027 : les cotisations que la branche famille, le
    fonds de solidarité et les assurances chômage et maladie versent pour qui ne
    travaille pas restent aux régimes (action 199). Le manque valait près de trois
    points jusqu'en 2050, moins de deux sur 2026-2070."""
    liberal = _leviers("notionnel_liberal")
    fin = liberal.annuels[2070]
    assert fin.pension > 0.0 and fin.prelevement < 0.0 and fin.age < 0.0
    debut = liberal.annuels[2026]
    assert debut.pension < 0.0 and debut.prelevement > 0.0 and debut.age > 0.0
    assert liberal.annuels[2029].prelevement < 0.0 < liberal.annuels[2030].prelevement
    assert 0.012 < liberal.horizons[2050].tax_gap < 0.018
    assert 0.003 < liberal.horizons[2070].tax_gap < 0.007
    assert _leviers("actuel").horizons[2070].tax_gap > 0.025
