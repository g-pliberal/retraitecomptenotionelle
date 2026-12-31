"""L'âge des retraités de la page Coût, l'âge où ils partent et leurs conditions de départ, confrontés à l'EACR.

Les tables H, B et C de l'EACR du 26 mai 2026 comptent, caisse par caisse ou
tous régimes, les retraités par âge, les nouveaux retraités par âge de
liquidation, et ceux qui partent au taux plein, avec une décote ou une
surcote (``tests/temoins/drees_eacr_tables_2026.json``,
``scripts/fetch/drees_eacr_tables.py``) ; ``retraite_notionnelle.controle_eacr``
leur confronte la grille de la page Coût en 2024 (action 138, étape 3). Ce
module tient trois choses :

* LE TÉMOIN, et ce qu'il tient de lui-même : chaque table redonne son total ;
* LA MESURE, sur une grille d'essai : les tranches, les cohortes, les parts ;
* LA CONFRONTATION, sur la grille du dépôt, dans le sens que la note du 16
  octobre 2026 décrit.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle import controle_eacr as M
from retraite_notionnelle.castypes import GRILLE_DU_COUT

RACINE = Path(__file__).resolve().parents[1]
TEMOIN = RACINE / "tests" / "temoins" / "drees_eacr_tables_2026.json"


@pytest.fixture(scope="module")
def eacr() -> dict:
    return json.loads(TEMOIN.read_text(encoding="utf-8"))


def test_le_temoin_de_l_eacr_dit_sa_source_et_redonne_ses_totaux(eacr):
    """La version du 26 mai 2026 ; dans la table C, les âges détaillés et
    « plus de 95 » redonnent l'ensemble à un pour cent près (quelques âges
    secrétisés manquent), les femmes et les hommes l'ensemble, à l'arrondi
    près ; dans la table H, les trois conditions de la Cnav redonnent sa
    ligne « Ensemble » ; dans la table B, les âges redonnent les liquidants de
    chaque caisse."""
    assert all("26 mai 2026" in fichier for fichier in eacr["fichiers"])
    c = eacr["droits_directs_par_age"]
    assert c["annee"] == M.ANNEE_EACR and c["sources"] == ["Ancetre 2024"]
    for champ in ("ddir", "nl_ddir"):
        serie = c["series"][champ]
        total = serie["ensemble"]["Ensemble"][0]
        detail = sum(e for age, (e, _) in serie["ensemble"].items() if age != "Ensemble")
        assert detail == pytest.approx(total, rel=0.01), champ
        assert serie["F"]["Ensemble"][0] + serie["H"]["Ensemble"][0] == pytest.approx(total, abs=2)
    assert 17.0e6 < c["series"]["ddir"]["ensemble"]["Ensemble"][0] < 17.6e6
    cnav = eacr["conditions_liquidation"]["series"]["0015"]
    for champ in ("flux", "stock"):
        ligne = cnav[champ]["ensemble"][str(M.ANNEE_EACR)]
        assert ligne["taux_plein"] + ligne["decote"] + ligne["surcote"] == ligne["ensemble"]
    b = eacr["liquidants_par_age"]
    assert b["annee"] == M.ANNEE_EACR
    for code, serie in b["series"].items():
        assert sum(e for age, e in serie.items() if age != "Ensemble") == serie["Ensemble"], code


def test_le_temoin_garde_les_conditions_de_la_cnav_age_par_age(eacr):
    """La table H, âge par âge (action 138, étape 14, la décote des
    générations nées depuis 1960). Le stock de la Cnav de 2024 à 67 ans, la
    génération 1957, compte 85 676 retraités partis avec une décote sur
    653 763, soit 13,1 % : la part que le graphique 4 de la fiche 17 du
    panorama de la DREES (édition 2026, p. 158 de l'ouvrage) donne au régime
    général pour la génération 1957, « calculée à l'âge de 67 ans ». À 64 ans,
    la génération 1960 : 69 611 sur 551 996, dont 40 845 des 285 736 femmes et
    28 766 des 266 260 hommes. Les âges et « plus de 95 » redonnent, au stock,
    la ligne « Ensemble » de chaque condition (1 386 961 décotés sur
    14 744 736) ; les âges et « plus de 70 », au flux (86 776 sur 648 346).
    Les autres caisses, à 67 ans : la MSA salariés, 2 454 sur 47 916, 5,1 %,
    et les exploitants, 2 050 sur 31 225, 6,6 %, celles du graphique ; l'État
    civil, dont le SRE ne donne pas la ligne « Ensemble », refaite de la
    somme, 11 159 sur 11 159 + 20 230 + 38 369 = 69 758, 16,0 %, quand le
    graphique dit 15,8 % ; à 64 ans, 9 726 sur 9 726 + 11 466 + 29 471 =
    50 663."""
    par_age = eacr["conditions_par_age"]
    assert par_age["feuille"] == "H-Conditions_liq"
    assert {"0015", "0012", "0021", "0022"} <= set(par_age["series"])
    a_67 = {code: par_age["series"][code]["stock"]["ensemble"]["2024"]["67"]
            for code in ("0021", "0022", "0012")}
    assert (a_67["0021"]["decote"], a_67["0021"]["ensemble"]) == (2_454, 47_916)
    assert (a_67["0022"]["decote"], a_67["0022"]["ensemble"]) == (2_050, 31_225)
    assert (a_67["0012"]["decote"], a_67["0012"]["ensemble"]) == (11_159, 69_758)
    assert [round(100 * a_67[c]["decote"] / a_67[c]["ensemble"], 1)
            for c in ("0021", "0022", "0012")] == [5.1, 6.6, 16.0]
    etat_64 = par_age["series"]["0012"]["stock"]["ensemble"]["2024"]["64"]
    assert (etat_64["decote"], etat_64["ensemble"]) == (9_726, 50_663)
    stock = par_age["series"]["0015"]["stock"]
    assert stock["ensemble"]["2024"]["67"]["decote"] == 85_676
    assert stock["ensemble"]["2024"]["67"]["ensemble"] == 653_763
    assert round(100 * 85_676 / 653_763, 1) == 13.1
    assert stock["ensemble"]["2024"]["64"]["decote"] == 69_611
    assert stock["ensemble"]["2024"]["64"]["ensemble"] == 551_996
    assert (stock["F"]["2024"]["64"]["decote"], stock["F"]["2024"]["64"]["ensemble"]) == (
        40_845, 285_736)
    assert (stock["H"]["2024"]["64"]["decote"], stock["H"]["2024"]["64"]["ensemble"]) == (
        28_766, 266_260)
    for champ, reste, total in (("stock", "plus de 95", (1_386_961, 14_744_736)),
                                ("flux", "plus de 70", (86_776, 648_346))):
        ages = par_age["series"]["0015"][champ]["ensemble"]["2024"]
        for taux in ("decote", "ensemble"):
            somme = sum(valeurs.get(taux, 0.0) for age, valeurs in ages.items()
                        if age.isdigit() or age == reste)
            assert somme == ages["Ensemble"][taux], (champ, taux)
        assert (ages["Ensemble"]["decote"], ages["Ensemble"]["ensemble"]) == total


def test_les_tranches_couvrent_tous_les_ages():
    assert M.tranche_de(22) == "moins_60" and M.tranche_de(64) == "60_64"
    assert M.tranche_de(95) == "90_95" and M.tranche_de(96) == "plus_95"
    assert [M.cle_de_depart(a) for a in (55, 60, 67, 68, 80)] == [
        "moins_60", "60", "67", "68_plus", "68_plus"]
    publie = M.publie_par_tranche({"61": [3.0, 1000.0], "63": [1.0, 2000.0],
                                   M.PLUS_DE_95: [2.0, 500.0], "Ensemble": [99.0, 0.0]})
    assert publie == {"60_64": (4.0, 1250.0), "plus_95": (2.0, 500.0)}


def test_une_cohorte_compte_ses_tetes_et_dit_si_elle_part_l_annee_meme():
    """Un cas type de la génération 1960 parti en 2022 : ses cinq cohortes,
    nées de 1958 à 1962, partent de 2020 à 2024 ; la dernière est nouvelle en
    2024. Chacune pèse le poids du cas type fois son effectif ; la pension
    est mensuelle, en euros de l'année ; un cas type sans poids n'y est pas."""
    population = SimpleNamespace(effectif=lambda age, annee: 10.0 if annee == 2024 else 0.0)
    pensionne = SimpleNamespace(
        code="essai", generation=1960, annee_liquidation=2022,
        liquidation=lambda decalage: 2022 + decalage,
        pensions={"actuel": 12_000.0}, parts_regimes={}, completude=lambda decalage: 1.0)
    absent = SimpleNamespace(**{**vars(pensionne), "code": "absent"})
    lot = M.cohortes([pensionne, absent], {"essai": 0.5}, population, None, 2.0, annee=2024)
    assert sorted(c.age for c in lot) == [62, 63, 64, 65, 66]
    assert {c.age_liquidation for c in lot} == {62}
    assert [c.nouvelle for c in sorted(lot, key=lambda c: -c.tetes)].count(True) == 1
    assert all(c.tetes == 5.0 and c.pension == pytest.approx(2000.0) for c in lot)
    assert M.grille_par_age(lot) == {"62": (5.0, pytest.approx(2000.0))}
    assert M.age_moyen(lot) == 62
    # Chaque cohorte part l'année que le droit de sa génération lui donne
    # (``cout.Pensionne.liquidation``) : née en 1961, en 2024, à 63 ans, et
    # née en 1962, en 2025.
    tardive = SimpleNamespace(**{**vars(pensionne),
                                 "liquidation": lambda decalage: 2022 + decalage + (decalage > 0)})
    lot = M.cohortes([tardive], {"essai": 0.5}, population, None, 2.0, annee=2024)
    assert sorted(c.age_liquidation for c in lot) == [62, 62, 62, 63]
    assert [c.nouvelle for c in lot].count(True) == 1


def test_la_population_pese_chaque_cohorte_de_la_part_de_sa_generation():
    """La population de ``scripts/grille_large.py`` se compte en 2024 comme la
    grille, chaque cohorte de plus pesée de la part que sa génération donne à
    sa carrière (``GrilleEnTetes.part_de``, la décote selon la génération) :
    nées en 1961 et en 1962, les deux dernières cohortes de la génération 1960
    du cas type d'essai pèsent le double."""
    import sys

    sys.path.insert(0, str(RACINE / "scripts"))
    import controle_eacr as S

    population = SimpleNamespace(effectif=lambda age, annee: 10.0 if annee == 2024 else 0.0)
    pensionne = SimpleNamespace(
        code="essai", generation=1960, annee_liquidation=2022,
        liquidation=lambda decalage: 2022 + decalage,
        pensions={"actuel": 12_000.0}, parts_regimes={}, completude=lambda decalage: 1.0)
    tetes = SimpleNamespace(
        pensionnes=[pensionne], poids=lambda annee: {"essai": 0.5}, population=population,
        revalorisation=None, macro=SimpleNamespace(coefficient_prix=lambda de, vers: 2.0),
        annee_euros=2024,
        part_de=lambda code, naissance: 2.0 if code == "essai" and naissance >= 1961 else 1.0)
    lot = S.cohortes_de_la_population(tetes)
    assert sorted((c.age, c.tetes) for c in lot) == [
        (62, 10.0), (63, 10.0), (64, 5.0), (65, 5.0), (66, 5.0)]
    assert all(c.pension == pytest.approx(2000.0) for c in lot)


def test_les_conditions_de_depart_se_lisent_en_parts(eacr):
    """Chaque caisse de la table H en 2024, flux et stock : ses parts font un,
    la surcote absente à l'Agirc-Arrco, qui n'en sert pas ; les nouveaux
    retraités de la Cnav partent plus souvent décotés et surcotés que tous ses
    retraités, la loi de 2003 ayant ouvert la surcote et élargi la décote aux
    générations récentes."""
    conditions = {(c.caisse, c.champ): c for c in M.conditions_publiees(eacr)}
    for c in conditions.values():
        assert c.taux_plein + c.decote + (c.surcote or 0.0) == pytest.approx(1.0)
    assert conditions[("5600", "flux")].surcote is None
    flux, stock = conditions[("0015", "flux")], conditions[("0015", "stock")]
    assert flux.decote > stock.decote > 0.05 and flux.surcote > stock.surcote > 0.05


@pytest.fixture(scope="module")
def grille():
    return M.controle()


def test_la_grille_compte_ses_retraites_au_31_decembre(grille):
    """L'EACR compte au 31 décembre 2024 des retraités de cet âge révolu : nés
    en 1946, ils ont 78 ans, et l'INSEE en compte 622 803 le lendemain. Les 78
    ans du 1er janvier 2024 sont nés en 1945."""
    from retraite_notionnelle import memoire

    poids = memoire.cout().poids
    for code in ("salaire_moyen", "fonctionnaire_sedentaire", "artisan"):
        [nee_en_1946] = [c for c in grille if c.code == code and c.age == 78]
        assert nee_en_1946.tetes == pytest.approx(poids[code] * 622_803, rel=1e-12), code


def test_la_grille_compte_ses_retraites_aux_ages_de_l_eacr(grille, eacr):
    """La part de chaque tranche d'âge dans le stock de 2024 à moins de deux
    points et demi de celle de l'EACR (1,6 point au plus le 16 octobre
    2026), et le profil de la pension selon l'âge qui descend, comme celui de
    l'EACR, au-delà de 85 ans : les générations anciennes touchent moins."""
    stock = M.parts(M.grille_par_tranche(grille))
    publie = M.parts(M.publie_par_tranche(eacr["droits_directs_par_age"]["series"]["ddir"]["ensemble"]))
    for nom in publie:
        assert abs(stock.get(nom, 0.0) - publie[nom]) < 0.025, nom
    profil = M.grille_par_tranche(grille)
    moyenne = M.moyenne(profil)
    assert profil["85_89"][1] / moyenne < 0.92 and profil["plus_95"][1] / moyenne < 0.80


def test_la_grille_compte_ses_militaires_a_la_part_de_leur_caisse(grille, eacr):
    """Les militaires parmi les retraités de l'État, dans le stock de 2024 :
    18,7 % à la table H, 376 810 pensionnés pour 1 641 380 civils, à un point
    près. Radié à 48 ans et demi, le militaire de la grille compte quatorze
    années de retraite de plus que les civils : pesé de la part de sa caisse
    dans le stock, appliquée à chaque génération, il en faisait 29,5 %. Chaque
    caisse se divise désormais par les têtes que la pyramide donne à ses cas
    types (action 138, étape 3)."""
    series = eacr["conditions_liquidation"]["series"]
    militaires, civils = (series[code]["stock"]["ensemble"][str(M.ANNEE_EACR)]["ensemble"]
                          for code in ("0013", "0012"))
    etat = {cas.code for cas in GRILLE_DU_COUT
            if set(cas.caisses) <= {"fonction_publique_etat_civile",
                                    "fonction_publique_etat_militaire"}}
    tetes = {code: sum(c.tetes for c in grille if c.code == code) for code in etat}
    assert len(etat) == 4
    assert tetes["militaire"] / sum(tetes.values()) == pytest.approx(
        militaires / (militaires + civils), abs=0.01)


def test_la_grille_part_trop_tot_et_trop_groupee(grille, eacr):
    """Les nouveaux retraités de la grille en 2024 : un âge moyen de
    liquidation plus jeune que celui de l'EACR, d'un an à deux (62,2 contre
    63,6 depuis que chaque caisse se divise par les têtes de ses cas types, le
    militaire faisant 1,8 % des nouveaux retraités de la grille ; 61,9 le 24
    octobre 2026, où la pyramide le compte, radié à 48 ans, l'année même de
    son départ : il en faisait 2,8 %, au poids que sa caisse a dans le stock ;
    62,3 jusque-là, 62,7 le 16 octobre), plus du tiers à 62 ans pour
    un quart — trois sur dix le 18 octobre, avant que l'inapte et l'ex-invalide
    de la Cnav n'y partent (action 138, étape 7), presque la moitié avant que
    l'agent sédentaire de la CNRACL ne porte quatre cinquièmes de sa caisse —,
    et aucun à 66 ou au-delà de 67 (carrières incomplètes qui attendent le
    taux plein). Aucun non plus à 60 ans jusqu'au 18 octobre, où chaque
    cohorte part l'année du droit de sa génération (action 138, étape 3) :
    entré à 18 ans, le salarié au SMIC né en 1964 part au titre des carrières
    longues à 60 ans et 9 mois, en 2024, quand la grille le faisait partir à
    61 ans, en 2025, à l'âge de la génération 1965 ; sa cohorte fait à elle
    seule un départ de l'année sur sept, à 60 ans, près de trois fois la part
    de l'EACR — un sur six avant que l'ex-invalide ne prenne sa part de la
    Cnav. Un écart qui se referme dit que la population de l'étape 14 a
    remplacé la grille, ou qu'un âge a bougé."""
    serie = eacr["droits_directs_par_age"]["series"]["nl_ddir"]["ensemble"]
    ecart = M.age_moyen_publie(serie) - M.age_moyen(grille)
    assert 1.0 < ecart < 2.0
    flux, publie = M.parts(M.grille_par_age(grille)), M.parts(M.publie_par_depart(serie))
    assert flux["62"] > 1.1 * publie["62"]
    assert flux["60"] > 2.5 * publie["60"]
    for cle in ("66", "68_plus"):
        assert flux.get(cle, 0.0) < 0.01 < publie[cle], cle
