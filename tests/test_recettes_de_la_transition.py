"""Ce que la proposition encaisse tant qu'une caisse reste à part.

Décisions 40, 154 et 155 du programme : une caisse qui a des réserves garde ses
cotisations jusqu'à ce qu'elles soient épuisées. Ses cotisants versent donc plus que
le taux unique de 18 % jusqu'à son entrée au compte ; l'État, lui, ne compense plus ce
que la réduction générale efface de leurs cotisations. Les montants attendus sont posés
à la main sur les taux publiés : en 2027, un salarié du privé verse 25,83 % sous le
plafond, 17,96 % à la base et 7,87 % à l'Agirc-Arrco.
"""

from __future__ import annotations

import shutil

import pytest

from facade import Simulateur
from retraite_notionnelle import integration_complementaires as ic, memoire
from retraite_notionnelle.config import RACINE_DONNEES, Parametres
from retraite_notionnelle.cout import (
    CLES_CAS_TYPES, POSTES_RESSOURCES, Pensionne, SoldeAnnuel, VersementAPart, VoletLiberal,
    _masses_a_part, _masses_pilier, _simulations)
from retraite_notionnelle.donnees.population import Population

UNIQUE = 0.18
LIBERAL = "notionnel_liberal"
AGIRC_ARRCO, BASE_DU_PRIVE = 0.0787, 0.1545 + 0.0251


def _sans_node() -> None:
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")


def test_la_grille_dit_ce_que_chacun_verse_a_la_caisse_qui_reste_a_part():
    """De 2026 à 2029, un salarié payé sous le plafond verse 7,87 % à l'Agirc-Arrco et
    7,83 points de plus que le taux unique ; à compter de 2030, tout le monde verse
    18 %. Un fonctionnaire, dont le régime est absorbé dès la bascule, ne verse rien de
    plus ; un artisan, dont la caisse n'entre pas, verse son surplus jusqu'au bout."""
    _sans_node()
    simulateur = Simulateur(Parametres())
    statuts = {"prive": "salarie_prive_non_cadre", "agent": "fonctionnaire_etat",
               "artisan": "artisan"}
    lues, refusees = _simulations(simulateur, [
        {"cle": cle, "propositions": {},
         "carriere": simulateur.carriere_simple(1990, "F", statut, 22, 65)}
        for cle, statut in statuts.items()])
    assert refusees == {}
    verses = {cle: lue["liberal"]["a_part"] for cle, lue in lues.items()}
    revenus = lues["prive"]["liberal"]["revenus"]
    assert sorted(verses["prive"]) == [2026, 2027, 2028, 2029]
    ((caisse, verse, au_dela),) = verses["prive"][2027]
    assert caisse == "agirc_arrco"
    assert verse == pytest.approx(AGIRC_ARRCO * revenus[2027], rel=1e-9)
    assert au_dela == pytest.approx(
        (BASE_DU_PRIVE + AGIRC_ARRCO - UNIQUE) * revenus[2027], rel=1e-9)
    assert verses["agent"] == {}
    # Née en janvier 1990, elle part le 1er février 2055 : un mois de cette année-là.
    assert sorted(verses["artisan"]) == list(range(2026, 2056))
    assert {caisse for lignes in verses["artisan"].values() for caisse, _, _ in lignes} == {"rci"}


def _cotisant(volet: VoletLiberal) -> Pensionne:
    """Un couple de la grille né en 1970, qui part en 2035 sous les deux droits."""
    return Pensionne(code="x", generation=1970, annee_liquidation=2035,
                     pensions={cle: 1.0 for cle in CLES_CAS_TYPES}, propre=volet, bascule=2026)


def _volet(a_part: dict[int, tuple[VersementAPart, ...]]) -> VoletLiberal:
    return VoletLiberal(annee_liquidation=2035, annee_ouverture_garantie=2035, pension=1.0,
                        ressources_garantie=1.0, a_part=a_part)


def test_le_surplus_d_une_annee_est_celui_de_l_annee_civile():
    """Une génération de la grille en représente cinq, dont chacune verse l'année
    ``t`` ce que la grille versait à son âge ; mais le taux, lui, est celui de
    l'année. L'Agirc-Arrco entre en 2030 pour tout le monde le même jour : en 2029,
    les cinq cohortes versent 90 € de plus que 18 % pour 100 € versés à la caisse, et
    plus rien l'année suivante, sans marche étalée sur deux ans de part et d'autre."""
    versement = VersementAPart("agirc_arrco", 100.0, 90.0)
    cotisant = _cotisant(_volet({annee: (versement,) for annee in range(2026, 2030)}))
    population = Population(RACINE_DONNEES)
    tetes = sum(population.effectif(2029 - 1970 - decalage, 2029) for decalage in range(-2, 3))
    masses = _masses_a_part([cotisant], population, 2029, {"x": 1.0})
    assert masses == {"agirc_arrco": pytest.approx((100.0 * tetes, 90.0 * tetes))}
    assert _masses_a_part([cotisant], population, 2030, {"x": 1.0}) == {}
    # Passé son départ, une cohorte ne cotise plus : nées en 1968 et 1969, les deux
    # premières sont parties avant 2035.
    seul = _cotisant(_volet({annee: (versement,) for annee in range(2026, 2036)}))
    restent = sum(population.effectif(2035 - 1970 - decalage, 2035) for decalage in range(3))
    assert _masses_a_part([seul], population, 2035, {"x": 1.0}) == {
        "agirc_arrco": pytest.approx((100.0 * restent, 90.0 * restent))}


def test_ceux_qui_travaillent_et_ceux_qui_attendent_melangent_leurs_versements():
    """Une moitié travaille jusqu'à l'âge légal, l'autre l'attend sans activité et ne
    verse plus rien : la cohorte verse la moitié."""
    travaille = _volet({2028: (VersementAPart("agirc_arrco", 100.0, 90.0),),
                        2029: (VersementAPart("agirc_arrco", 100.0, 90.0),
                               VersementAPart("rci", 10.0, 8.0))})
    attend = _volet({2028: (VersementAPart("agirc_arrco", 60.0, 50.0),)})
    assert travaille.melange(attend, 0.5).a_part == {
        2028: (VersementAPart("agirc_arrco", 80.0, 70.0),),
        2029: (VersementAPart("agirc_arrco", 50.0, 45.0), VersementAPart("rci", 5.0, 4.0))}


# -- le niveau : les assiettes publiées et les comptes du COR ----------------------------


def test_ce_que_les_salaries_versent_au_dela_se_lit_sur_les_assiettes_de_l_agirc_arrco():
    """En 2024, l'Agirc-Arrco publie 636,3 milliards de salaires sous le plafond et
    119,9 au-dessus (``assiettes_agirc_arrco.csv``). Aux taux de 2026, 25,83 % sous le
    plafond et 24,10 % au-dessus : ce qui dépasse 18 % y pèse 57,1 milliards, 75,2 %
    de ce que la caisse en reçoit, 7,87 % et 21,59 %. La grille, où les cadres pèsent
    trop, donnerait 62 %."""
    dessous, dessus = 636_259.0, 119_878.0
    plus = 0.0783 * dessous + 0.0610 * dessus
    assert plus == pytest.approx(57_132, abs=1)
    assert ic.part_au_dela_agirc_arrco(RACINE_DONNEES, UNIQUE, 2026) == pytest.approx(
        plus / (0.0787 * dessous + 0.2159 * dessus), rel=1e-9)


def test_les_caisses_gardent_les_cotisations_que_le_cor_leur_projette():
    """Le niveau vient des comptes du COR, en part de PIB. À l'Agirc-Arrco, sans la CEG
    ni la CET, les cotisations de 2024 refont à 2 % près les taux de la caisse appliqués
    à ses assiettes. De ce que ses cotisants versent au-dessus de 18 % s'ôte ce que la
    réduction générale efface et que l'État ne compense plus : 0,29 point de PIB en 2026.
    Les autres caisses n'ont pas de TVA à perdre."""
    cotisations = ic.CotisationsAPart(RACINE_DONNEES, UNIQUE)
    pib = 2_935_236.0
    assert cotisations.versees("agirc_arrco", 2024) * pib == pytest.approx(75_955, rel=0.02)
    au_dela = cotisations.au_dela(2026, {"agirc_arrco": 0.62, "ircantec": 0.99, "rci": 0.98})
    assert set(au_dela) == {"agirc_arrco", "ircantec", "rci"}
    assert au_dela["agirc_arrco"] == pytest.approx(
        0.7522 * cotisations.versees("agirc_arrco", 2026)
        - ic.tva_retiree(RACINE_DONNEES, 2026), rel=1e-3)
    assert au_dela["agirc_arrco"] == pytest.approx(0.0163, abs=1e-4)
    assert au_dela["ircantec"] == 0.99 * cotisations.versees("ircantec", 2026)
    # Une caisse que la grille ne montre plus est entrée au compte.
    assert "agirc_arrco" not in cotisations.au_dela(2030, {"ircantec": 0.99})


# -- le bilan --------------------------------------------------------------------------


def _annee(**champs) -> SoldeAnnuel:
    """Une année du bilan réduite à ce que la recette regarde : 14 % du PIB de
    ressources, une assiette de 46,7 % du PIB, 18 % dessus."""
    valeurs = dict(
        annee=2028, projete=True, ressources=0.14, depenses=0.14,
        rapports={"actuel": 1.0, LIBERAL: 0.9, "notionnel_retroactif": 0.8},
        pib=0.0, part_contributive=0.77, part_impots=0.15, part_subventions=0.02,
        taux_prelevement=0.30, taux_liberal=UNIQUE, annee_bascule=2026,
        convention_recette="assiette",
        parts={"cotisations": 0.65, "contribution_equilibre_etat": 0.12,
               "subventions_equilibre": 0.02, "impots_et_taxes": 0.15,
               "transferts": 0.04, "autres_produits": 0.02},
        cotisations_au_dela={"agirc_arrco": 0.016, "rci": 0.001})
    valeurs.update(champs)
    return SoldeAnnuel(**valeurs)


def test_la_proposition_encaisse_les_cotisations_des_caisses_encore_a_part():
    """Elles s'ajoutent aux 18 % de tous, sur leur propre ligne « dont », et le tableau
    somme toujours au total."""
    avec, sans = _annee(), _annee(cotisations_au_dela={})
    assert avec.ressources_de(LIBERAL) - sans.ressources_de(LIBERAL) == pytest.approx(0.017)
    postes = avec.postes_ressources(LIBERAL)
    assert postes["cotisations_au_dela"] == pytest.approx(0.017)
    assert postes["cotisations"] == pytest.approx(0.14 * 0.18 / 0.30 + 0.017)
    assert sum(postes[code] for code in POSTES_RESSOURCES) == pytest.approx(
        avec.ressources_de(LIBERAL))
    assert sans.postes_ressources(LIBERAL)["cotisations_au_dela"] == 0.0


def test_aucun_autre_systeme_ne_les_encaisse_ni_la_proposition_avant_sa_bascule():
    avec, sans = _annee(), _annee(cotisations_au_dela={})
    for scenario in ("actuel", "notionnel_retroactif"):
        assert avec.ressources_de(scenario) == sans.ressources_de(scenario)
        assert avec.postes_ressources(scenario)["cotisations_au_dela"] == 0.0
    avant, rien = _annee(annee=2025), _annee(annee=2025, cotisations_au_dela={})
    assert avant.ressources_de(LIBERAL) == rien.ressources_de(LIBERAL)


# -- le pilier capitalisé, qui s'ouvre à l'entrée de la caisse ----------------------------


def test_le_pilier_n_encaisse_que_ceux_dont_la_caisse_est_entree():
    """Un fonctionnaire et un salarié du privé gagnent 100 € chacun. Le premier verse
    10 % à la capitalisation, 5 obligatoires et 5 volontaires, dès 2026 ; le second en
    2030, quand l'Agirc-Arrco entre : le pilier prélève 5 % des revenus en 2028, et
    10 % en 2030."""
    def gagne_100(code: str, depuis: int) -> Pensionne:
        annees = range(2026, 2036)
        volet = VoletLiberal(annee_liquidation=2035, annee_ouverture_garantie=2035,
                             pension=1.0, ressources_garantie=1.0,
                             assiette={annee: 100.0 for annee in annees},
                             pilier={annee: (10.0, 0.0, 0.0, 10.0) for annee in annees
                                     if annee >= depuis})
        return Pensionne(code=code, generation=1970, annee_liquidation=2035,
                         pensions={cle: 1.0 for cle in CLES_CAS_TYPES}, propre=volet,
                         bascule=2026)
    cotisants = [gagne_100("agent", 2026), gagne_100("prive", 2030)]
    poids = {"agent": 0.5, "prive": 0.5}
    population = Population(RACINE_DONNEES)
    for annee, taux in ((2028, 0.05), (2030, 0.10)):
        masses = _masses_pilier(cotisants, population, annee, poids, poids)
        assert masses["versements"] / masses["revenus"] == pytest.approx(taux), annee


# -- le calcul entier ------------------------------------------------------------------


@pytest.fixture(scope="module")
def cout():
    _sans_node()
    return memoire.cout(Parametres())


def test_la_page_cout_encaisse_le_surplus_de_chaque_caisse_jusqu_a_son_entree(cout):
    """L'Agirc-Arrco garde ses cotisations jusqu'en 2029 : 1,6 point de PIB au-dessus
    des 18 % en 2026, 50 milliards d'euros. L'Ircantec jusqu'en 2054, la complémentaire
    des indépendants et celles des libéraux au-delà de 2070, pour un quart de point."""
    au_dela = {ligne.annee: ligne.cotisations_au_dela for ligne in cout.solde.annees}
    assert all(au_dela[annee] == {} for annee in au_dela if annee < 2026)
    assert set(au_dela[2026]) == set(au_dela[2029]) == {
        "agirc_arrco", "ircantec", "rci", "cipav_complementaire"}
    assert set(au_dela[2030]) == set(au_dela[2054]) == {"ircantec", "rci", "cipav_complementaire"}
    assert set(au_dela[2055]) == set(au_dela[2070]) == {"rci", "cipav_complementaire"}
    assert au_dela[2026]["agirc_arrco"] == pytest.approx(0.0163, abs=2e-4)
    assert au_dela[2029]["agirc_arrco"] == pytest.approx(0.0169, abs=2e-4)
    assert 0.002 < sum(au_dela[2030].values()) < 0.003
    assert cout.solde.annee(2026).postes_ressources(LIBERAL)["cotisations_au_dela"] == (
        pytest.approx(sum(au_dela[2026].values())))


def test_le_pilier_capitalise_grandit_quand_le_prive_y_entre(cout):
    """Seuls les agents publics et les régimes que la bascule absorbe capitalisent dès
    2026 ; le privé les rejoint en 2030, les contractuels en 2055 ; les artisans et les
    libéraux, dont la caisse n'entre pas, jamais : le pilier ne prélève pas tout à fait
    10 % des revenus, même en 2070."""
    taux = {ligne.annee: ligne.pilier.taux for ligne in cout.avenir.annees
            if ligne.pilier is not None}
    assert min(taux) == 2026
    assert 0.01 < taux[2026] < 0.03 and 0.01 < taux[2029] < 0.03
    assert 0.07 < taux[2030] < 0.09
    assert taux[2054] < taux[2055]
    assert 0.085 < taux[2070] < 0.10
