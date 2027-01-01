"""Les complémentaires sous les décisions 36 à 48, 154 et 155 : chaque caisse
projetée jusqu'à l'épuisement de ses réserves, qui est l'année de son entrée au
compte.

Action 186, chantier 6, étape 1
(``docs/feuille_de_route/186/2026-11-07-complementaires-au-modele.md``), puis
les recettes au rythme des caisses
(``…/2026-12-31-recettes-au-rythme-des-caisses.md``). Les valeurs attendues
viennent des sources — le tableau 2.3 du rapport du COR de juin 2026, les
assiettes du Chiffr'Agirc-Arrco 2026, les fiches du COR de juin 2024, le
rapport à la Commission des comptes de la sécurité sociale d'octobre 2026 — ou
d'un calcul posé à la main, écrit dans le test.
"""
from __future__ import annotations

import csv
from collections import defaultdict

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle import integration_complementaires as ic
from retraite_notionnelle.donnees.transition import transition_des_pensions_en_cours

REGIMES = RACINE_DONNEES / "reference" / "regimes"


def _lignes(chemin):
    with chemin.open(encoding="utf-8") as flux:
        return list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))


# --- Les données ---------------------------------------------------------


def test_les_reserves_de_fin_2025_somment_aux_totaux_du_cor():
    """Tableau 2.3 du rapport du COR de juin 2026 (p. 100) : 5,3 Md€ aux
    régimes de base, 15,7 aux régimes spéciaux, 202,9 aux complémentaires,
    223,9 en tout — le total que ``reserves_retraite.csv`` porte déjà. La
    RAFP, 53,6 Md€ au tableau 2.4, est un groupe à part, hors du total : ses
    placements provisionnent ses engagements."""
    sommes = defaultdict(float)
    for ligne in _lignes(REGIMES / "reserves_regimes.csv"):
        if ligne["poste"] == "reserves":
            sommes[ligne["groupe"]] += float(ligne["montant_md"])
    assert sommes["base"] == pytest.approx(5.3, abs=1e-9)
    assert sommes["speciaux"] == pytest.approx(15.7, abs=1e-9)
    assert sommes["complementaires"] == pytest.approx(202.9, abs=1e-9)
    assert sommes.pop("capitalisation") == 53.6
    total = [float(l["montant"]) for l in _lignes(RACINE_DONNEES / "reference" / "macro"
                                                   / "reserves_retraite.csv")
             if l["annee"] == "2025" and l["poste"] == "reserves_regimes"]
    assert sum(sommes.values()) == pytest.approx(total[0], abs=1e-9) == 223.9


def test_les_assiettes_de_l_agirc_arrco_somment_a_leur_total():
    """Chiffr'Agirc-Arrco 2026, p. 46 : tranche 1 et tranche 2 font le total
    publié, au million d'euros près, chaque année de 2018 à 2024, avec et sans
    les IEG."""
    valeurs = {(l["annee"], l["perimetre"], l["poste"]): float(l["valeur"])
               for l in _lignes(REGIMES / "assiettes_agirc_arrco.csv")}
    paires = {(annee, perimetre) for annee, perimetre, poste in valeurs if poste == "total"}
    assert len(paires) == 14
    for annee, perimetre in paires:
        assert (valeurs[(annee, perimetre, "tranche_1")]
                + valeurs[(annee, perimetre, "tranche_2")]
                == pytest.approx(valeurs[(annee, perimetre, "total")], abs=1.0))
    assert valeurs[("2024", "ieg_compris", "total")] == 756_138


def test_les_comptes_des_complementaires_bouclent():
    """Le classeur du COR de juin 2024 : le solde élargi est la différence des
    ressources et des dépenses, chaque année, pour chaque caisse."""
    comptes = defaultdict(dict)
    for ligne in _lignes(REGIMES / "comptes_complementaires.csv"):
        comptes[(ligne["regime"], int(ligne["annee"]))][ligne["poste"]] = float(ligne["part_pib"])
    assert {regime for regime, _ in comptes} == set(ic.CAISSES_DU_COR)
    for (regime, annee), postes in comptes.items():
        assert postes["ressources"] - postes["depenses"] == pytest.approx(
            postes["solde_elargi"], abs=2e-8), (regime, annee)


def test_les_reserves_de_la_cnbf_s_epuisent_en_2047_chez_le_cor():
    """Fiche CNBF du COR, juin 2024 : « les réserves seraient épuisées en
    2047 » ; celles de l'Ircantec « un peu après 2050 »."""
    reserves = {(l["regime"], int(l["annee"])): float(l["part_pib"])
                for l in _lignes(REGIMES / "comptes_complementaires.csv")
                if l["poste"] == "reserves"}
    assert reserves[("cnbf", 2046)] > 0 and reserves[("cnbf", 2047)] == 0
    assert reserves[("ircantec", 2050)] > 0
    assert min(a for (r, a), v in reserves.items() if r == "ircantec" and v == 0) in range(2051, 2056)


def test_le_facteur_de_la_regle_du_cor_reste_un_rendement():
    """La règle du classeur du COR : les réserves de l'année sont celles de la
    précédente, multipliées par un facteur — un à partir de 2028, 1,5 à 3 % à
    l'Ircantec —, plus le solde élargi. Près de l'épuisement, le classeur s'en
    écarte : à la main, les réserves de la CNBF font 0,688 Md€ fin 2043 et son
    solde − 0,485 Md€ en 2044, soit 0,203 Md€ fin 2044, quand le classeur en
    écrit 0,411 ; le facteur en sortirait à 1,30, puis 1,97 et 2,60, et
    multiplierait d'autant l'écart que les décisions creusent. Un facteur
    au-delà du rendement maximal n'est pas un rendement : il vaut un."""
    comptes = ic._comptes(RACINE_DONNEES)
    for caisse in ic.CAISSES:
        _, facteurs = ic._trajectoire_du_cor(comptes, caisse.cor)
        assert max(facteurs.values()) <= 1.0 + ic.RENDEMENT_MAXIMAL, caisse.cor
    _, facteurs = ic._trajectoire_du_cor(comptes, "cnbf")
    assert [facteurs[a] for a in (2043, 2044, 2045, 2046)] == [1.0, 1.0, 1.0, 1.0]


# --- Ce que la décision 36 retire à l'Agirc-Arrco -------------------------


def test_la_ceg_et_la_cet_rapportent_pres_de_18_md_en_2024():
    """À la main, sur les assiettes de 2024 (IEG compris) : CEG 2,15 % de
    636 259 M€ et 2,70 % de 119 878 M€, 13 680 + 3 237 M€ ; CET 0,35 % des
    tranches 1 et 2 des 23,7 % de salariés au-dessus du plafond — 119 878 M€
    de tranche 2 et 0,237 × (756 138 M€ ÷ 41 878 €) × 46 368 €, soit
    198 419 M€ de tranche 1 —, 1 114 M€ ; en tout 18 030 M€, sur 93 986 M€
    prélevés (75 955 M€ de cotisations, 7,87 % et 21,59 %) : 19,18 %."""
    pertes = ic.contributions_supprimees_agirc_arrco(RACINE_DONNEES)
    assert pertes.ceg_meur == pytest.approx(16_916, abs=2)
    assert pertes.cet_meur == pytest.approx(1_114, abs=2)
    assert pertes.cotisations_meur == pytest.approx(75_955, abs=2)
    assert (pertes.ceg_meur + pertes.cet_meur) / (pertes.cotisations_meur + pertes.ceg_meur
                                                  + pertes.cet_meur) == pytest.approx(
        18_030 / 93_986, abs=1e-4)


def test_la_tva_retiree_ne_compte_pas_la_ceg_deux_fois():
    """Décision 155 : la TVA que l'État verse à l'Agirc-Arrco s'arrête en 2026.
    Elle compense 6,01 points de cotisation patronale, dont 1,29 de CEG, que la
    décision 36 supprime déjà : elle ne lui retire en plus que 4,72 ÷ 6,01 de
    son montant. À la main, en 2026 : 11 142 M€ de compensation, 8 751 M€, sur
    un PIB de 3 070 Md€ (2 991 en 2025, + 2,6 %), 0,285 %. Au-delà de 2027, la
    dernière année publiée, la part de PIB de 2027 : 8 335 M€ sur 3 152 Md€,
    0,264 %."""
    assert ic.tva_retiree(RACINE_DONNEES, 2026) == pytest.approx(0.00285, abs=0.00001)
    assert ic.tva_retiree(RACINE_DONNEES, 2027) == pytest.approx(0.00264, abs=0.00001)
    assert ic.tva_retiree(RACINE_DONNEES, 2040) == ic.tva_retiree(RACINE_DONNEES, 2027)


# --- La projection --------------------------------------------------------


@pytest.fixture(scope="module")
def projections():
    return ic.projeter_les_caisses(RACINE_DONNEES)


def test_la_complementaire_agricole_privee_des_droits_sur_les_alcools_rejoint_en_2026(projections):
    """0,4 Md€ de réserves fin 2025 (COR 2026, tableau 2.3) ; en 2026, le COR
    lui prête 0,038 % du PIB de ressources, dont la moitié d'impôts affectés
    (48 % en 2023, 53 % en 2030) : à peu près 0,020 % du PIB, 0,6 Md€, perdus
    dès la première année (décision 12)."""
    assert projections["msa_exploitants_complementaire"].annee_integration == 2026


def test_l_agirc_arrco_sans_ceg_ni_cet_ni_tva_rejoint_en_2030(projections):
    """À la main, en part de PIB : 113,6 Md€ fin 2025 sur 2 991 Md€ de PIB,
    3,80 % ; la CEG et la CET (décision 36) coûtent 19,18 % de ses cotisations,
    de sa compensation et des transferts de l'Unédic et du FSV, 0,63 % du PIB
    par an, et l'épuisent seules en 2032 (fin 2026, 3,22 % ; fin 2029, 1,39 % ;
    fin 2030, 0,78 % ; fin 2031, 0,15 %). La TVA coupée en 2026 (décision 155)
    en retire encore 0,285 % la première année, 0,264 % ensuite : fin 2026,
    2,93 % ; au rendement de 3 % que le COR prête à ses réserves, fin 2029,
    0,285 × 1,093 + 0,264 × (1,061 + 1,03 + 1), soit 1,13 % de moins, 0,26 % ;
    fin 2030, 1,43 % de moins, et les réserves sont sous zéro."""
    agirc_arrco = projections["agirc_arrco"]
    assert agirc_arrco.annee_integration == 2030
    assert agirc_arrco.reserves[2026] == pytest.approx(0.0293, abs=0.0005)
    assert agirc_arrco.reserves[2029] == pytest.approx(0.0026, abs=0.0010)


def test_avec_sa_tva_l_agirc_arrco_tiendrait_deux_ans_de_plus():
    """La présentation du propriétaire du 17 novembre 2026 la faisait entrer
    vers 2032, sa TVA gardée : l'année où la CEG et la CET l'épuisent seules."""
    gardee = ic.projeter_les_caisses(RACINE_DONNEES, tva_gardee=True)
    assert gardee["agirc_arrco"].annee_integration == 2032


def test_ses_seules_reserves_techniques_l_integreraient_plus_tot(projections):
    """92,1 Md€ de réserves techniques, le fonds de roulement mis à part (COR
    2026, note du tableau 2.3) : 21,5 Md€ de moins, plus d'un an de pertes."""
    techniques = ic.projeter_les_caisses(RACINE_DONNEES, reserves_techniques=True)
    assert (techniques["agirc_arrco"].annee_integration
            < projections["agirc_arrco"].annee_integration)


def test_l_ircantec_rejoint_peu_apres_2050_comme_chez_le_cor(projections):
    """Rien ne lui est retiré : elle suit le COR, qui épuise ses réserves
    « un peu après 2050 » ; ses 19,2 Md€ de fin 2025 dépassent un peu ce que
    le COR lui prêtait (0,61 % du PIB, quand 19,2 Md€ en font 0,64 %)."""
    assert projections["ircantec"].annee_integration in range(2051, 2056)


def test_les_independants_les_liberaux_et_les_navigants_tiennent_jusqu_en_2070(projections):
    """Fiches du COR de juin 2024 : réserves du RCI qui s'éteignent « au-delà
    de 2070 », libéraux excédentaires après 2040, navigants à 0,5 % du PIB en
    2070 ; rien ne leur est retiré."""
    for caisse in ("rci_complementaire", "cnavpl_complementaire", "crpnpac"):
        assert projections[caisse].annee_integration is None, caisse


def test_l_ordre_d_integration(projections):
    """La complémentaire agricole, puis l'Agirc-Arrco, que les décisions
    privent de leurs recettes ; puis, comme chez le COR, la CNBF (réserves
    « épuisées en 2047 ») avant l'Ircantec (« un peu après 2050 »)."""
    ordre = ic.ordre_d_integration(projections)
    assert [caisse for caisse, _ in ordre[:4]] == [
        "msa_exploitants_complementaire", "agirc_arrco", "cnbf_complementaire", "ircantec"]
    annees = [annee for _, annee in ordre if annee is not None]
    assert annees == sorted(annees)


def test_garder_les_droits_sur_les_alcools_sauverait_la_complementaire_agricole():
    """L'autre lecture de la décision 48 (« une complémentaire ne perd que la
    CEG et la CET ») : la caisse garde son impôt, et le COR la projette
    excédentaire jusqu'en 2070 (0,49 % du PIB de réserves)."""
    projections = ic.projeter_les_caisses(RACINE_DONNEES, impots_affectes_gardes=True)
    assert projections["msa_exploitants_complementaire"].annee_integration is None


# --- La table de la transition ---------------------------------------------


def test_la_transition_fait_entrer_chaque_caisse_a_l_annee_projetee(projections):
    """Décision 154 : une caisse garde ses cotisations et ses pensions tant
    qu'elle a de l'argent, puis entre au compte. La table de la transition porte
    les années où les réserves s'épuisent, celles d'ici : 2030 pour
    l'Agirc-Arrco, 2042 pour les avocats, 2055 pour l'Ircantec, comme dans la
    note de la décision. La complémentaire agricole tombe à la bascule même :
    absorbée avec les régimes de base, elle n'y a pas de ligne."""
    a_part = transition_des_pensions_en_cours(RACINE_DONNEES)["caisses_a_part"]
    lues = {caisse.code: a_part[caisse.regime] for caisse in ic.CAISSES
            if caisse.regime != "msa_rco"}
    assert lues == {"agirc_arrco": 2030, "cnbf_complementaire": 2042, "ircantec": 2055,
                    "rci_complementaire": None, "cnavpl_complementaire": None, "crpnpac": None}
    projetees = {caisse: projection.annee_integration
                 for caisse, projection in projections.items()}
    assert lues | {"msa_exploitants_complementaire": 2026} == projetees
    assert "msa_rco" not in a_part
