"""L'indice auquel se liquident les pensions de la fonction publique, chaque
année depuis 2000, et le traitement qu'il donne aux cas types de fonctionnaires.

`indice_liquidation_fonction_publique.csv` est écrit par
`scripts/verifier_donnees.py` : de 2000 à 2015, le classeur des séries longues
de la DGAFP, que lit `scripts/fetch/dgafp_series_longues.py` ; depuis 2016, le
tableau B-14 du jaune pensions annexé au PLF 2027. Le classeur reste dans
`data/brut/` : le lecteur se teste sur une feuille écrite comme la sienne, le
fichier certifié sur ce que les deux documents publient.

Le modèle en tire le traitement des fonctionnaires rapporté au salaire moyen,
année par année et caisse par caisse (action 197). Il n'en suivait que la
fin, de 2019 à 2024, sur une figure du COR qui réunit les trois versants : la
pension d'un fonctionnaire civil de l'État parti en 2005 se calculait sur un
traitement de 6 % trop bas.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

from retraite_notionnelle import cout, facteurs_depense, pont
from retraite_notionnelle.castypes import (
    GRILLE_DU_COUT, primes_projetees, primes_projetees_en_donnees)
from retraite_notionnelle.config import RACINE_DONNEES, Parametres
from retraite_notionnelle.donnees.macro import DonneesMacro
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

RACINE = Path(__file__).resolve().parents[1]
MACRO = RACINE / "data" / "reference" / "macro"
FICHIER = MACRO / "indice_liquidation_fonction_publique.csv"
PARTS = MACRO / "part_minimum_garanti_fonction_publique.csv"

sys.path.insert(0, str(RACINE / "scripts" / "fetch"))
import dgafp_series_longues as recuperateur  # noqa: E402

CIVILS, MILITAIRES, CNRACL = ("fonction_publique_etat_civile",
                              "fonction_publique_etat_militaire", "cnracl")


# -- La lecture du classeur ---------------------------------------------------

#: Trois années de la feuille « 5.3-2 », telles que la DGAFP les publie : la
#: population, l'indice, la pension et le taux de liquidation.
PUBLIE = {
    "Pensions civiles hors La\xa0Poste et\xa0Orange": (
        [590, 595, 600], [1825.69, 1855.13, 1905.25], [68.24, 68.47, 68.6]),
    "Pensions civiles y\xa0compris La\xa0Poste et\xa0Orange": (
        [568, 571, 577], [1765, 1796, 1839], [68.1, 68.3, 68.5]),
    "Pensions militaires": (
        [480, 479, 483], [1463.70, 1460.97, 1503.83], [66.9, 66.5, 66.4]),
    "Fonction publique territoriale": (
        [381, 387, 389], [1049.46, 1093.4, 1112.8], [55.2, 55.9, 56.2]),
    "Fonction publique hospitalière": (
        [399, 405, 415], [1104.8, 1156.3, 1194.1], [58.4, 59.1, 59.4]),
    "Fonction publique territoriale et\xa0hospitalière": (
        [389, 396, 404], [1076.06, 1123.5, 1152.1], [56.7, 57.4, 57.7]),
}
POINT = [50.96, 51.43, 52.11]


def _feuille(publie: dict = PUBLIE, annees: tuple[int, ...] = (2000, 2001, 2002),
             point: list[float] = POINT) -> dict[tuple[int, int], float | str]:
    """La feuille comme ``lecture_xlsx.feuilles`` la rend : l'administration
    en première colonne, la population en deuxième, l'indicateur en troisième,
    une année par colonne ensuite ; les cellules vides n'y sont pas."""
    grille: dict[tuple[int, int], float | str] = {(0, 0): "Figure 5.3-2 : Montant de la pension"}
    grille.update({(2, 3 + rang): float(annee) for rang, annee in enumerate(annees)})
    ligne = 3
    for population, (indices, pensions, taux) in publie.items():
        grille[(ligne, 1)], grille[(ligne, 2)] = population, "Flux droit direct"
        for saut, (intitule, valeurs) in enumerate((
                ("Pension mensuelle moyenne (en euros)(1)", pensions),
                ("Indice de liquidation", indices), ("Taux de liquidation (en %)", taux)), 1):
            grille[(ligne + saut, 2)] = intitule
            grille.update({(ligne + saut, 3 + rang): valeur if isinstance(valeur, str)
                           else float(valeur) for rang, valeur in enumerate(valeurs)})
        # Le droit dérivé suit, avec sa pension et sans indice.
        grille[(ligne + 4, 2)] = "Flux droit dérivé(2)"
        grille[(ligne + 5, 2)] = "Pension mensuelle moyenne (en euros)(1)"
        grille.update({(ligne + 5, 3 + rang): 800.0 for rang in range(len(annees))})
        ligne += 6
    grille[(ligne, 0)] = "Valeur annuelle moyenne du point d'indice"
    grille.update({(ligne, 3 + rang): valeur for rang, valeur in enumerate(point)})
    return grille


def test_le_lecteur_prend_l_indice_du_flux_de_chaque_caisse():
    """La caisse des civils de l'État compte La Poste et Orange, celle de la
    CNRACL les deux versants réunis : 568 et 389 en 2000."""
    lu = recuperateur.lire(_feuille())
    assert lu == {
        **{(2000 + rang, CIVILS): valeur for rang, valeur in enumerate((568.0, 571.0, 577.0))},
        **{(2000 + rang, MILITAIRES): valeur for rang, valeur in enumerate((480.0, 479.0, 483.0))},
        **{(2000 + rang, CNRACL): valeur for rang, valeur in enumerate((389.0, 396.0, 404.0))},
    }


@pytest.mark.parametrize("feuille, motif", [
    (_feuille({nom: v for nom, v in PUBLIE.items() if "militaires" not in nom}), "militaire"),
    (_feuille(annees=(2000, 2001, 2003)), "2002"),
    (_feuille({**PUBLIE, "Pensions militaires": (
        [480, "nd", 483], [1463.70, 1460.97, 1503.83], [66.9, 66.5, 66.4])}), "2001"),
    # Une ligne prise pour une autre : l'indice, le point et le taux font la
    # pension, aux accessoires près.
    (_feuille({**PUBLIE, "Pensions militaires": (
        [480, 389, 483], [1463.70, 1460.97, 1503.83], [66.9, 66.5, 66.4])}), "pension"),
])
def test_le_lecteur_refuse_une_feuille_qu_il_lit_mal(feuille, motif):
    with pytest.raises(RuntimeError, match=motif):
        recuperateur.lire(feuille)


# -- Le fichier certifié ------------------------------------------------------


def _lignes(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8") as flux:
        return list(csv.DictReader(l for l in flux if not l.startswith("#")))


def _indices() -> dict[tuple[str, int], float]:
    return {(ligne["caisse"], int(ligne["annee"])): float(ligne["indice"])
            for ligne in _lignes(FICHIER)}


def test_l_indice_de_chaque_caisse_est_celui_que_les_deux_documents_publient():
    indices = _indices()
    assert {caisse: sorted(a for c, a in indices if c == caisse)
            for caisse in (CIVILS, MILITAIRES, CNRACL)} == dict.fromkeys(
                (CIVILS, MILITAIRES, CNRACL), list(range(2000, 2026)))
    # DGAFP, séries longues, figure 5.3-2.
    assert [indices[(CIVILS, a)] for a in (2000, 2004, 2010, 2015)] == [568.0, 575.0, 612.0, 645.5]
    assert [indices[(MILITAIRES, a)] for a in (2000, 2012, 2013)] == [480.0, 488.8, 545.2]
    assert [indices[(CNRACL, a)] for a in (2000, 2010, 2015)] == [389.0, 440.0, 453.8]
    # Jaune pensions annexé au PLF 2027, tableau B-14.
    assert [indices[(CIVILS, a)] for a in (2016, 2020, 2025)] == [648.0, 675.0, 726.0]
    assert [indices[(MILITAIRES, a)] for a in (2016, 2025)] == [567.0, 600.0]
    assert [indices[(CNRACL, a)] for a in (2016, 2025)] == [457.0, 484.0]


def test_la_part_au_minimum_garanti_est_celle_des_deux_editions_du_jaune():
    parts = {(ligne["caisse"], int(ligne["annee"])): (float(ligne["part"]), ligne["fiabilite"])
             for ligne in _lignes(PARTS)}
    assert {annee for _, annee in parts} == set(range(2013, 2026))
    # Édition annexée au PLF 2026, page 261 : trois ans que la suivante n'a plus.
    assert [parts[(CIVILS, a)] for a in (2013, 2014, 2015)] \
        == [(0.066, "haute"), (0.064, "haute"), (0.060, "haute")]
    assert [parts[(MILITAIRES, a)] for a in (2013, 2014, 2015)] \
        == [(0.216, "haute"), (0.202, "haute"), (0.194, "haute")]
    # Édition annexée au PLF 2027, tableau B-21.
    assert [parts[(CIVILS, a)] for a in (2016, 2025)] \
        == [(0.054, "certifiee"), (0.056, "certifiee")]
    assert [parts[(MILITAIRES, a)] for a in (2016, 2025)] \
        == [(0.198, "certifiee"), (0.226, "certifiee")]


# -- Le traitement que le modèle en tire --------------------------------------


@pytest.fixture(scope="module")
def macro() -> DonneesMacro:
    return DonneesMacro(RACINE_DONNEES)


def test_l_indice_compte_les_memes_pensions_avant_et_apres_2013(macro):
    """Depuis 2013, l'indice que l'État publie laisse les pensions portées au
    minimum garanti ; le modèle les y remet, à leur part de l'année et à leur
    indice, 422 quand les autres sont à 726 (jaune annexé au PLF 2027, tableau
    83). La CNRACL les a toujours comptées."""
    assert macro.indice_de_liquidation(CIVILS, 2012) == 633.0
    assert macro.indice_de_liquidation(CIVILS, 2013) == pytest.approx(
        0.934 * 644.8 + 0.066 * 644.8 * 422 / 726, rel=1e-12)
    assert macro.indice_de_liquidation(CIVILS, 2025) == pytest.approx(
        0.944 * 726 + 0.056 * 422, rel=1e-12)
    assert macro.indice_de_liquidation(MILITAIRES, 2025) == pytest.approx(
        0.774 * 600 + 0.226 * 391, rel=1e-12)
    assert macro.indice_de_liquidation(CNRACL, 2025) == 484.0


def test_le_champ_se_raccorde_ou_les_deux_se_publient():
    """La preuve du raccord : de 2010 à 2012, l'indice des civils se publie des
    deux façons — de toutes les pensions aux séries longues de la DGAFP, sans
    celles du minimum garanti au jaune annexé au PLF 2026 (tableau B-14, page
    255). La part de ces pensions (tableau B-21, page 261) et leur indice,
    rapporté à celui des autres comme en 2025, mènent de l'un à l'autre."""
    indices = _indices()
    for annee, sans_elles, part in ((2010, 636, 0.090), (2011, 621, 0.084), (2012, 654, 0.072)):
        assert sans_elles * (1 - part * (1 - 422 / 726)) \
            == pytest.approx(indices[(CIVILS, annee)], rel=3e-3), annee


@pytest.mark.parametrize("caisse, annee, indice, points, salaire", [
    # L'indice de toutes les pensions, le point aux 1er janvier de l'année et
    # de la suivante, le salaire moyen de l'année (comptes nationaux).
    (CIVILS, 2000, 568.0, (50.9469, 51.2015), 23204.08),
    (CIVILS, 2010, 612.0, (55.2871, 55.5635), 30767.27),
    (MILITAIRES, 2005, 492.0, (52.7558, 53.7110), 27153.08),
    (CNRACL, 2012, 442.5, (55.5635, 55.5635), 31976.45),
    (CNRACL, 2024, 486.0, (59.0734, 59.0734), 40897.00),
])
def test_le_traitement_suit_l_indice_et_le_point(macro, caisse, annee, indice, points, salaire):
    """Le traitement d'une année, rapporté au salaire moyen, un en 2025 : 22 %
    de plus en 2000 chez les civils de l'État, 10 % de plus en 2010."""
    en_2025 = {CIVILS: 0.944 * 726 + 0.056 * 422, MILITAIRES: 0.774 * 600 + 0.226 * 391,
               CNRACL: 484.0}[caisse] * 59.0734 / 41620.93
    attendu = indice * sum(points) / 2 / salaire / en_2025
    assert macro.traitement_indiciaire_relatif(caisse, annee) == pytest.approx(attendu, rel=5e-4)


def test_apres_l_annee_de_base_les_caisses_suivent_la_convention_du_cor(macro):
    """Le passé se mesure caisse par caisse ; l'avenir est celui de la note 40
    du COR, le même pour toutes : 0,1 % en euros courants en 2026, quand le
    salaire moyen fait davantage. Avant la première mesure, la première."""
    for caisse in (CIVILS, MILITAIRES, CNRACL):
        assert macro.traitement_indiciaire_relatif(caisse, 2025) == 1.0
        assert macro.traitement_indiciaire_relatif(caisse, 2026) == pytest.approx(
            1.001 / (1.0 + macro.salaire_moyen(2026)), rel=1e-12)
        assert macro.traitement_indiciaire_relatif(caisse, 2070) \
            == macro.traitement_indiciaire_relatif(caisse, 2037) < 1.0
        assert macro.traitement_indiciaire_relatif(caisse, 1975) \
            == macro.traitement_indiciaire_relatif(caisse, 2000)


def test_la_figure_du_cor_recoupe_les_deux_caisses_civiles(macro):
    """Le traitement indiciaire moyen des fonctionnaires des trois versants et
    le revenu moyen d'activité, base 100 en 2025, que le COR publie de 2019 à
    2024 (rapport de juin 2026, figure 1.14) : leur rapport, que le modèle
    prenait pour toutes les caisses, tombe à 3 % près sur la moyenne des civils
    de l'État et de la CNRACL. Il porte sur les agents en activité, l'indice de
    liquidation sur ceux qui partent."""
    figure = {2019: (104.9859, 100.8719), 2020: (105.8025, 96.9277), 2021: (104.1480, 100.1965),
              2022: (101.1954, 100.2078), 2023: (101.1904, 99.2465), 2024: (99.6608, 99.6146)}
    for annee, (traitement, revenu) in figure.items():
        moyenne = sum(macro.traitement_indiciaire_relatif(caisse, annee)
                      for caisse in (CIVILS, CNRACL)) / 2.0
        assert moyenne == pytest.approx(traitement / revenu, rel=0.03), annee


# -- Les carrières des cas types ----------------------------------------------


@pytest.fixture(scope="module")
def projection() -> SimulateurDeDonnees:
    """Le simulateur de la page Coût, sous les conventions du COR."""
    return SimulateurDeDonnees(Parametres()).pour_la_projection()


def test_chaque_statut_a_primes_suit_la_caisse_qui_le_pensionne(projection):
    series = primes_projetees_en_donnees(projection)
    caisses = {"fonctionnaire_etat": CIVILS, "fonctionnaire_etat_actif": CIVILS,
               "fonctionnaire_etat_super_actif": CIVILS, "militaire": MILITAIRES,
               "fonctionnaire_territorial_hospitalier": CNRACL,
               "fonctionnaire_territorial_hospitalier_actif": CNRACL}
    assert set(series) == {*caisses, "contractuel_public"}
    for statut, caisse in caisses.items():
        for annee in (1975, 2005, 2016, 2025, 2030, 2070):
            assert series[statut][annee] \
                == projection.macro.traitement_indiciaire_relatif(caisse, annee), (statut, annee)
    # Avant d'être titulaire, un contractuel cotise au régime général et à
    # l'Ircantec sur toute sa paie : rien n'y suit le traitement.
    assert set(series["contractuel_public"].values()) == {1.0}
    assert primes_projetees_en_donnees(SimulateurDeDonnees(Parametres())) is None


def test_les_primes_du_passe_suivent_le_salaire_moyen(projection):
    """En 2005, le traitement d'un civil de l'État valait 13 % de plus,
    rapporté au salaire moyen, qu'en 2025, et ses primes autant : sa paie est
    leur somme. En 2035, le traitement a décroché et les primes comblent
    l'écart, comme le COR le suppose : sa paie ne bouge pas. Le portage, qui
    bâtit les carrières de la page Coût, et le Python disent la même chose."""
    cas = next(cas for cas in GRILLE_DU_COUT if cas.code == "fonctionnaire_sedentaire")
    lignes = {}
    for sorte, series in (("nue", None), ("projetee", primes_projetees_en_donnees(projection))):
        lus, refus = pont.carrieres_de_la_grille(
            [{"cle": str(generation), **cas.pour_le_portage(projection, generation),
              "rendre": "carriere"} for generation in (1950, 1990)],
            projection.parametres, series, "droit",
            pont.paquet_des_donnees(projection.parametres.racine_donnees))
        assert not refus
        lignes[sorte] = {ligne.annee: ligne for lu in lus.values()
                         for ligne in lu["carriere"].lignes}
        carrieres = {cle: lu["carriere"] for cle, lu in lus.items()}
        if sorte == "nue":
            en_python = {ligne.annee: ligne for carriere in carrieres.values()
                         for ligne in primes_projetees(carriere, projection.macro).lignes}
    part = cas.part_primes
    for annee in (2005, 2035):
        relatif = projection.macro.traitement_indiciaire_relatif(CIVILS, annee)
        nue, projetee = lignes["nue"][annee], lignes["projetee"][annee]
        assert nue.affiliation == "fonctionnaire_etat" and nue.part_primes == part
        traitement = projetee.revenu * (1.0 - projetee.part_primes)
        assert traitement == pytest.approx(nue.revenu * (1.0 - part) * relatif, rel=1e-12)
        if annee == 2005:
            assert relatif == pytest.approx(1.13, abs=0.005)
            assert projetee.revenu * projetee.part_primes == pytest.approx(
                nue.revenu * part, rel=1e-9)
        else:
            assert relatif < 1.0 and projetee.revenu == nue.revenu
    assert {annee: (ligne.revenu, ligne.part_primes) for annee, ligne in en_python.items()} \
        == {annee: (ligne.revenu, ligne.part_primes)
            for annee, ligne in lignes["projetee"].items()}
    assert all(0.0 < ligne.part_primes < 1.0 for ligne in lignes["projetee"].values())


# -- La pension que la page en sert -------------------------------------------

def test_la_page_sert_aux_fonctionnaires_la_pension_que_la_drees_releve():
    """De 2010 à 2024, la pension moyenne que la grille de la page Coût sert aux
    civils de l'État et aux militaires, au titre de l'État, est chaque année à
    moins de 3 % de celle que la DREES relève auprès de leur caisse
    (``pensions_moyennes.csv``). Sur le traitement de 2019 reconduit au passé,
    elle partait de 13 et 19 % trop bas en 2010, pour 5 et 12 en 2024 : la
    pension de l'État montait de 6 % en quatorze ans, quand la vraie a reculé
    de 2, prix déduits.

    ÉCART DÉCLARÉ, la CNRACL : de 7 à 10 % de moins que la vraie, toutes les
    années ; un cinquième à un quart jusqu'au 27 décembre 2026, où ses départs
    ont pris le taux de liquidation de chaque année et le minimum garanti
    (``test_pension_cnracl.py``). Manquent la surcote, et les plus longues
    carrières, qui ont les plus hauts indices."""
    parametres = Parametres()
    pensionnes, population, poids = facteurs_depense.grille_ponderee(parametres)
    macro = SimulateurDeDonnees(parametres).macro
    revalorisation = cout.RevalorisationServie(
        SimulateurDeDonnees(parametres).pour_la_projection(),
        min(p.annee_liquidation for p in pensionnes) - cout._DEMI_TRANCHE, cout.HORIZON)
    prix = {int(ligne["annee"]): float(ligne["indice"])
            for ligne in _lignes(MACRO / "ipc_decembre.csv")}
    relevees = {(ligne["caisse"], int(ligne["annee"])):
                float(ligne["pension"]) * prix[2024] / prix[int(ligne["annee"])]
                for ligne in _lignes(MACRO.parent / "regimes" / "pensions_moyennes.csv")}

    def servie(caisse: str, annee: int) -> float:
        """La pension mensuelle moyenne de la page, en euros de 2024."""
        regime = "cnracl" if caisse == CNRACL else "fonction_publique_etat"
        calcules = poids(annee)
        masses, tetes = cout._masses_regimes(
            pensionnes, population.au_31_decembre, annee,
            {cas.code: calcules[cas.code] for cas in GRILLE_DU_COUT if cas.caisses == (caisse,)},
            revalorisation, poids_alignement=calcules)
        return (masses[regime] / tetes[regime] / 12
                * macro.coefficient_prix(parametres.annee_euros_constants, 2024))

    for caisse, depuis, bas, haut in ((CIVILS, 2010, -0.03, 0.03),
                                      (MILITAIRES, 2010, -0.03, 0.03),
                                      (CNRACL, 2011, -0.115, -0.055)):
        annees = [annee for (nom, annee) in relevees if nom == caisse]
        assert (min(annees), max(annees)) == (depuis, 2024)
        ecarts = {annee: servie(caisse, annee) / relevees[caisse, annee] - 1 for annee in annees}
        assert all(bas < ecart < haut for ecart in ecarts.values()), (caisse, ecarts)
        # Sans pente : la première et la dernière année à quatre points l'une de l'autre.
        assert abs(ecarts[2024] - ecarts[depuis]) < 0.04, (caisse, ecarts)
