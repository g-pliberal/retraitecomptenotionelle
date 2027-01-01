"""Le panorama de la DREES, édition 2026, confronté au modèle (action 178, étapes 4 et 5).

Treize fiches du suivi (``data/reference/drees_panorama_2026.yaml``) mesurent
ce que le modèle calcule ou suppose : la revalorisation des pensions servies,
le taux de remplacement, la pension des nouveaux retraités, les durées de
carrière, la polyaffiliation, les départs anticipés, les fins de carrière, le
recours au minimum vieillesse, la retraite supplémentaire. Ce module tient
deux choses :

* LE TÉMOIN, ``tests/temoins/drees_panorama_2026_confrontations.json`` :
  chaque valeur confrontée, recopiée de sa cellule dans le classeur de sa
  fiche, et les phrases du PDF que les tests citent ; recoupé aux classeurs et
  au PDF quand ``data/brut/`` les porte
  (``python scripts/fetch/source_locale.py --recuperer``) ;
* LES CONFRONTATIONS, fiche par fiche. Un écart ne se corrige pas ici : il se
  déclare dans le test qui le mesure, borné, pour qu'un écart qui bouge se
  voie. Ceux qui disent une erreur du modèle sont consignés pour l'étape 5
  (``docs/feuille_de_route/178/2026-11-03-etape-4-confrontations.md``).

L'étape 5 y ajoute LES RÈGLES : les tableaux de législation des fiches 14, 24
et 26, l'encadré 1 de la fiche 2 et la revalorisation de la fiche 4, confrontés
aux tables de ``data/reference/legislation/``, par leur propre témoin,
``tests/temoins/drees_panorama_2026_regles.json``
(``docs/feuille_de_route/178/2026-11-03-etape-5-regles.md``).
"""

from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path

import pytest
import yaml

from retraite_notionnelle import controle_eacr
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import RACINE_DONNEES, Parametres
from retraite_notionnelle.donnees.population import CarrieresIncompletes
from retraite_notionnelle.noyau import carte

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))
sys.path.insert(0, str(RACINE / "scripts" / "fetch"))
import cycle_de_vie  # noqa: E402
from facade import Simulateur, liquider, trimestres_cumules  # noqa: E402
import lecture_xlsx  # noqa: E402
import source_locale  # noqa: E402

TEMOIN = RACINE / "tests" / "temoins" / "drees_panorama_2026_confrontations.json"
REGLES = RACINE / "tests" / "temoins" / "drees_panorama_2026_regles.json"
LEGISLATION = RACINE_DONNEES / "reference" / "legislation"
SUIVI = RACINE / "data" / "reference" / "drees_panorama_2026.yaml"
MACRO = RACINE_DONNEES / "reference" / "macro"

#: Les cas types 1 (cadre) et 2 (non-cadre) du COR, que la fiche 4 suit : la
#: part de chaque régime dans leur pension, celle que le dépôt confronte déjà
#: au COR (``tests/test_revalorisation.py``).
COMPOSITION = json.loads(
    (RACINE / "tests" / "temoins" / "cor_pouvoir_achat_retraite.json").read_text(encoding="utf-8")
)["conventions"]["composition"]


@pytest.fixture(scope="module")
def temoin() -> dict:
    return json.loads(TEMOIN.read_text(encoding="utf-8"))


def _publie(temoin: dict, cle: str, *chemin: str):
    noeud = temoin["valeurs"][cle]
    for pas in chemin:
        noeud = noeud[pas]
    return noeud["valeur"]


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur(Parametres())


@pytest.fixture(scope="module")
def grille() -> list:
    """Les cohortes de la grille de la page Coût en 2024, telles que la
    confrontation à l'EACR les compte (``controle_eacr.controle``)."""
    return controle_eacr.controle()


@pytest.fixture(scope="module")
def etages(simulateur) -> dict:
    """La pension du départ des cas types, étage par étage, et leurs taux de
    remplacement, par le portage (``scripts/cycle_de_vie.py --etages``)."""
    return cycle_de_vie.etages(simulateur)


# --- Le témoin ---------------------------------------------------------------


def _depose(ident: str) -> Path | None:
    """Le document du manifeste dans ``data/brut/``, s'il y est et porte son empreinte."""
    jeu = next(j for j in source_locale.jeux_bloques() if j["id"] == ident)
    chemin = source_locale.ou_deposer(jeu)
    if chemin is None or not chemin.is_file():
        return None
    if jeu.get("sha256") and source_locale.empreinte(chemin.read_bytes()) != jeu["sha256"]:
        return None
    return chemin


def _cellules(noeud):
    if isinstance(noeud, dict) and "classeur" in noeud:
        yield noeud
    elif isinstance(noeud, dict):
        for valeur in noeud.values():
            yield from _cellules(valeur)


def _indices(reference: str) -> tuple[int, int]:
    lettres, ligne = re.fullmatch(r"([A-Z]+)(\d+)", reference).groups()
    colonne = 0
    for lettre in lettres:
        colonne = colonne * 26 + ord(lettre) - ord("A") + 1
    return int(ligne) - 1, colonne - 1


@pytest.mark.parametrize("fichier", [TEMOIN, REGLES], ids=["etape_4", "etape_5"])
def test_chaque_valeur_du_temoin_est_celle_de_sa_cellule(fichier):
    """Chaque valeur confrontée est celle que le classeur de sa fiche porte, à
    la cellule que le témoin nomme, au bit près."""
    archive = _depose("drees_panorama_retraites_2026_classeurs")
    if archive is None:
        pytest.skip("classeurs absents de data/brut/ : "
                    "python scripts/fetch/source_locale.py --recuperer")
    cellules = list(_cellules(json.loads(fichier.read_text(encoding="utf-8"))["valeurs"]))
    assert len(cellules) > 150
    grilles: dict = {}
    with zipfile.ZipFile(archive) as classeurs:
        for cellule in cellules:
            cle = (cellule["classeur"], cellule["feuille"])
            if cle not in grilles:
                grilles[cle] = lecture_xlsx.feuilles(
                    classeurs.read(cellule["classeur"]), (cellule["feuille"],))[cellule["feuille"]]
            assert grilles[cle].get(_indices(cellule["cellule"])) == cellule["valeur"], cellule


@pytest.mark.parametrize("fichier", [TEMOIN, REGLES], ids=["etape_4", "etape_5"])
def test_chaque_citation_du_temoin_est_dans_le_pdf(fichier):
    """Les phrases que les tests citent sont celles du PDF, lu dans l'ordre de
    lecture, césures et espaces mis à part."""
    temoin = json.loads(fichier.read_text(encoding="utf-8"))
    pdf = _depose("drees_panorama_retraites_2026")
    if pdf is None or shutil.which("pdftotext") is None:
        pytest.skip("PDF absent de data/brut/, ou pdftotext absent")
    texte = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, check=True,
                           text=True).stdout.replace("­", "")
    plat = " ".join(re.sub(r"-\n(?=\w)", "", texte).split())
    for cle, bloc in temoin["citations"].items():
        for phrase in bloc["textes"]:
            assert " ".join(phrase.split()) in plat, (cle, phrase)


def test_chaque_fiche_de_l_etape_4_nomme_ses_confrontations():
    """Au suivi, chaque fiche que l'étape 4 a confrontée nomme les tests de ce
    module qui la confrontent ; chacun existe. Des fiches 5, 8 et 15, que
    l'étape 2 lui a renvoyées le 3 novembre 2026, la 5, par régime (tableaux
    2 et 4), et la 8 sont confrontées depuis le 5 novembre (étape 5), la 15
    aussi ; la fiche 21, que l'étape 3 lui a renvoyée le 3 novembre, est
    confrontée à la grille depuis, et la 12, que l'étape 3 lui laissait, le
    5 novembre. Aucune n'attend plus."""
    suivi = yaml.safe_load(SUIVI.read_text(encoding="utf-8"))["fiches"]
    etape_4 = {numero: ligne for numero, ligne in suivi.items()
               if ligne.get("etape") == 4 and ligne["statut"] == "confronte"}
    assert sorted(etape_4) == ["04", "05", "06", "07", "08", "09", "11", "12", "13", "15",
                               "18", "21", "28", "29", "30", "31", "32"]
    attendent = sorted(numero for numero, ligne in suivi.items()
                       if ligne.get("etape") == 4 and ligne["statut"] != "confronte")
    assert attendent == []
    module = sys.modules[__name__]
    for numero, ligne in etape_4.items():
        assert len(" ".join(str(ligne["confrontation"]).split())) > 40, numero
        assert ligne["confronte_par"], numero
        for nom in ligne["confronte_par"]:
            assert nom.startswith("test_") and callable(getattr(module, nom, None)), (numero, nom)


# --- Fiche 4 : la revalorisation des pensions servies -----------------------


def _mois_du_point(annee: int) -> int:
    """Le mois où les complémentaires revalorisent leur point : avril jusqu'en
    2015, novembre depuis 2016."""
    return 4 if annee <= 2015 else 11


def _servie(simulateur, cas: str, depart: int, annee: int, mois: int) -> float:
    """La pension brute du cas type du COR parti en janvier de ``depart``, au
    mois ``mois`` de ``annee``, en part de sa pension de départ : chaque
    régime revalorisé sous son texte, comme ``tests/test_revalorisation.py``
    le fait pour le COR."""
    actuel = simulateur.scenario_actuel
    # Le non-cadre ne dépasse pas 2 000 € par mois en 2019, le cadre si.
    mensuel_2019 = 1500.0 if cas == "non_cadre" else 5000.0
    total = 0.0
    for part, poids in COMPOSITION[cas].items():
        if part == "cnav":
            facteur = simulateur.revalorisations.generale(
                date(depart, 1, 1), date(annee, mois, 1), False, mensuel_2019)[0]
        else:
            servie = annee if mois >= _mois_du_point(annee) else annee - 1
            facteur = (actuel.conversions_points.echelle(part, depart, annee)[0]
                       * liquider.valeur_du_point(actuel, part, servie)[0]
                       / liquider.valeur_du_point(actuel, part, depart - 1)[0])
        total += poids * facteur
    return total


def _erosion(simulateur, cas: str, generation: int, annees: int) -> float:
    """L'érosion relativement aux prix de la fiche 4 : la pension brute
    annuelle moyenne des ``annees`` premières années de retraite, déflatée des
    prix, rapportée à celle de la première, moins un."""
    depart = generation + 60

    def reelle(annee: int) -> float:
        brute = sum(_servie(simulateur, cas, depart, annee, mois) for mois in range(1, 13)) / 12
        return brute / simulateur.macro.coefficient_prix(depart, annee)

    return sum(reelle(depart + rang) for rang in range(annees)) / annees / reelle(depart) - 1


def test_l_erosion_des_pensions_par_generation_est_celle_de_trajectoire(simulateur, temoin):
    """Graphique 4 de la fiche 4 : l'érosion des pensions brutes relativement
    aux prix, au cours des 5, 10, 15 et 20 premières années de retraite, des
    cas types 1 et 2 du COR que TRAJECTOiRE calcule. Le dépôt la retrouve à
    trois dixièmes de point pour chaque génération partie à 60 ans, de 1940 à
    1950, par ses seules séries — coefficients du régime général, valeurs du
    point Arrco et Agirc, prix. 1939, partie en 1999, l'année où l'Arrco change
    d'échelle, n'est pas refaite : la pension de départ y mêle les deux
    échelles, que le cas type du COR ne dit pas comment répartir."""
    publie = temoin["valeurs"]["04_graphique_4"]
    refaits = 0
    for cas in ("non_cadre", "cadre"):
        for generation in range(1940, 1951):
            for annees, cellule in publie[cas][str(generation)].items():
                if generation + 60 + int(annees) - 1 > 2025:
                    continue
                refait = 100 * _erosion(simulateur, cas, generation, int(annees))
                assert refait == pytest.approx(cellule["valeur"], abs=0.3), (cas, generation, annees)
                refaits += 1
    assert refaits > 60


def test_le_pouvoir_d_achat_des_liquidants_de_2000_baisse_un_peu_plus_au_modele(simulateur, temoin):
    """Graphique 3 de la fiche 4 : le pouvoir d'achat de la pension brute des
    cas types partis à 60 ans en 2000, de décembre 2000 à décembre 2025 —
    −3,7 % pour le non-cadre, −5,3 % pour le cadre, comme le texte le dit (la
    lecture sous le graphique inverse le brut et le net : 4,4 % et 3,7 %).

    ÉCART DÉCLARÉ. Le dépôt y perd davantage, chaque cinquième année, de 0,2 à
    0,9 point pour le non-cadre et de 0,3 à 1,1 point pour le cadre : moins de
    cinq centièmes de point par an. Les prix de décembre, approchés
    par la moyenne de deux années, ne le referment pas ; la composition des
    cas types (celle du COR de 2026, quand la DREES suit ceux du rapport de
    2025) et le calendrier des revalorisations restent les causes probables.
    L'érosion par génération, calculée sur l'année comme TRAJECTOiRE la
    calcule, est retrouvée à trois dixièmes près : les séries sont justes."""
    for cas, perte in (("non_cadre", 3.7), ("cadre", 5.3)):
        publie = temoin["valeurs"]["04_graphique_3"][cas]
        assert publie["2000"]["valeur"] == 100.0
        assert round(100 - publie["2025"]["valeur"], 1) == perte
        depart = _servie(simulateur, cas, 2000, 2000, 12)
        for annee in range(2005, 2026, 5):
            refait = (100 * _servie(simulateur, cas, 2000, annee, 12) / depart
                      / simulateur.macro.coefficient_prix(2000, annee))
            assert -1.3 < refait - publie[str(annee)]["valeur"] < -0.1, (cas, annee)


# --- Fiche 5 : le niveau des pensions, par régime -----------------------------


@pytest.fixture(scope="module")
def stock(simulateur) -> dict:
    """La grille de la page Coût, comme ``controle_eacr.controle`` la prend :
    ses pensionnés, ses poids, sa revalorisation, sa population ; et le
    passage de ses euros constants aux euros de chaque année."""
    from retraite_notionnelle import cout, memoire
    from retraite_notionnelle.donnees.population import CohortesServies, Population

    parametres = Parametres()
    pensionnes, _ = memoire.memoriser_pour(
        parametres, ("grille_du_cout", parametres, GRILLE_DU_COUT, "droit"),
        lambda: cout._pensionnes(simulateur, GRILLE_DU_COUT, "droit"))
    return {
        "pensionnes": pensionnes,
        "poids": memoire.cout(parametres).poids,
        "effectifs": simulateur.effectifs,
        "revalorisation": cout.RevalorisationServie(
            simulateur.pour_la_projection(),
            min(p.annee_liquidation for p in pensionnes) - cout._DEMI_TRANCHE, cout.HORIZON),
        "population": CohortesServies(
            Population(parametres.racine_donnees, parametres.hypothese_esperance_vie),
            simulateur.mortalite),
        "en_euros_de": lambda annee: simulateur.macro.coefficient_prix(
            parametres.annee_euros_constants, annee),
    }


def _servie_par_regime(stock: dict, annee: int, garder=lambda cas: True,
                       regimes: tuple[str, ...] | None = None) -> dict[str, float]:
    """La pension mensuelle moyenne que chaque régime sert aux têtes de la
    grille qu'il paie, en ``annee``, en euros de 2024 : la masse et les têtes
    de ``cout._masses_regimes``, les cas types que ``garder`` retient, pesés
    comme la page les pèse ; ``regimes`` en réunit plusieurs sous la clé
    ``"reunis"``, chacun à ses têtes."""
    from retraite_notionnelle import cout

    poids = {cas.code: stock["poids"].get(cas.code, 0.0) for cas in GRILLE_DU_COUT if garder(cas)}
    # La fixture garde les poids de 2024. Seule la grille entière de cette
    # année peut être ventilée selon les effectifs nationaux de la page.
    nationale = annee == 2024 and len(poids) == len(GRILLE_DU_COUT)
    masses, tetes = cout._masses_regimes(
        stock["pensionnes"], stock["population"].au_31_decembre, annee, poids,
        stock["revalorisation"],
        poids_alignement=stock["poids"], effectifs=stock["effectifs"] if nationale else None)
    if regimes is not None:
        masses = {"reunis": sum(masses.get(r, 0.0) for r in regimes)}
        tetes = {"reunis": sum(tetes.get(r, 0.0) for r in regimes)}
    return {regime: masses[regime] / tetes[regime] / 12 * stock["en_euros_de"](2024)
            for regime in masses if tetes[regime] > 0}


def test_la_pension_de_la_cnracl_suit_celle_de_chaque_annee(stock):
    """La pension que la DREES relève à la CNRACL chaque année, de 2011 à 2024
    (``regimes/pensions_moyennes.csv``), majoration pour enfants exclue.

    ÉCART DÉCLARÉ. La grille la sert de 7 à 10 % trop basse, chaque année ; elle
    l'était de 21 à 24 % jusqu'au 27 décembre 2026, quand un seul agent
    sédentaire portait les quatre cinquièmes de la caisse, un dixième de
    services en moins et jamais le minimum garanti (action 197). Reste ce que
    trois agents ne portent pas : la surcote, que touche un départ sur quatre,
    et les plus longues carrières, qui ont aussi les plus hauts indices."""
    with (RACINE / "data/reference/regimes/pensions_moyennes.csv").open(encoding="utf-8") as f:
        publiees = {int(l["annee"]): float(l["pension"])
                    for l in csv.DictReader(x for x in f if not x.startswith("#"))
                    if l["caisse"] == "cnracl"}
    assert min(publiees) == 2011 and max(publiees) == 2024
    vers = {annee: stock["en_euros_de"](annee) / stock["en_euros_de"](2024) for annee in publiees}
    for annee, publiee in publiees.items():
        servie = _servie_par_regime(stock, annee)["cnracl"] * vers[annee]
        assert -0.115 < servie / publiee - 1 < -0.055, (annee, servie)


def _moyenne_de_la_grille(stock: dict, annee: int) -> float:
    """La pension mensuelle moyenne, tous régimes, des têtes de la grille en
    ``annee`` (``controle_eacr.cohortes``), en euros de 2024."""
    lot = controle_eacr.cohortes(stock["pensionnes"], stock["poids"], stock["population"],
                                 stock["revalorisation"], stock["en_euros_de"](2024), annee=annee)
    return sum(c.tetes * c.pension for c in lot) / sum(c.tetes for c in lot)


#: Chaque ligne du tableau 2 de la fiche 5, sous le régime de tête où le coût
#: range ses pensions (``RevalorisationServie.regime_de_tete``), et le sens de
#: l'écart de la pension de la grille à la publiée : +1, la grille sert plus ;
#: -1, moins ; 0, la même, à 3 % près. Le rapport mesuré le 5 novembre 2026 est
#: à la note de l'étape
#: (``docs/feuille_de_route/178/2026-11-05-etape-5-fiches-5-et-8.md``).
TABLEAU_2_DE_LA_FICHE_5 = {
    "regime_general": (("regime_general",), +1),
    "agirc_arrco": (("agirc_arrco",), 0),
    "msa_non_salaries_base": (("msa_non_salaries",), +1),
    "msa_non_salaries_complementaire": (("msa_rco",), +1),
    "fpe_civils": (("fonction_publique_etat",), 0),
    "ircantec": (("ircantec",), 0),
    "cnracl": (("cnracl",), -1),
    "regimes_speciaux": (("sncf", "ieg"), +1),
}


def test_la_grille_sert_trop_a_chaque_regime_sauf_aux_fonctionnaires(stock, temoin):
    """Tableau 2 de la fiche 5 : la pension brute moyenne de droit direct, hors
    majoration pour enfants, que chaque régime sert à ses retraités de 2024,
    résidant en France ou à l'étranger (EACR, Ancetre) — 777 euros au régime
    général, 542 à l'Agirc-Arrco, 1 647 tous régimes —, son évolution en euros
    constants depuis 2023, 2020 et 2014, et l'écart entre femmes et hommes.

    ÉCART DÉCLARÉ. La grille sert de 20 à 78 % de plus, sauf à l'Ircantec
    et à l'Agirc-Arrco (calées sur l'enquête de 2024), à la complémentaire
    agricole (+1 %), à l'État civil (+1 %) et à la CNRACL
    (−7 %, et −21 % jusqu'au 27 décembre 2026 :
    ``test_la_pension_de_la_cnracl_suit_celle_de_chaque_annee``) ; tous régimes, 18 % de plus. Elle compte
    des têtes de caisse à carrière complète, quand le régime moyenne aussi les
    petites pensions de ses polypensionnés et des carrières courtes (fiches 11
    et 13).
    Au régime général, sa seule femme touche la moitié de plus que ses hommes,
    parmi lesquels les fonctionnaires et les contractuels n'y ont qu'une
    petite pension, quand la DREES mesure 27 % de moins ; à l'Agirc-Arrco,
    l'écart se retrouve. L'évolution de sa pension moyenne tous régimes suit
    celle de la DREES à 0,8 point près en dix ans, ses prix étant la moyenne
    annuelle, et ceux de la DREES, le glissement de décembre. Elle n'a ni
    salarié agricole ni avocat ; ce que la ligne des professions libérales
    compte de complémentaire, la source ne le dit pas : la publiée passe la
    base de la grille et reste sous sa base et sa complémentaire.

    Les écarts datent du 27 décembre 2026, sauf pour les complémentaires
    des salariés, mises à jour le 29 décembre. La pension de
    l'État civil était de 5 % trop basse tant que son traitement, avant 2019,
    se tenait à la valeur de 2019 ; suivi chaque année depuis 2000 (action
    197), il rend la publiée. Les valeurs attendues sont les cellules du
    classeur : le test asserte les pensions de l'État et des deux complémentaires
    des salariés à 3 % près, le sens
    de chaque autre écart, et que l'évolution de la grille, de même sens que
    la publiée, s'en écarte de moins que celle-ci."""
    publie = temoin["valeurs"]["05_tableau_2"]
    civils = _servie_par_regime(
        stock, 2024, lambda cas: cas.caisses == ("fonction_publique_etat_civile",))
    servie = _servie_par_regime(stock, 2024)
    # L'Ircantec est réglée sur la valeur non arrondie de 2024 (149,50 €).
    # Le panorama donne 149 €. Les années intermédiaires sont contrôlées
    # séparément dans test_pension_ircantec.py.
    assert servie["ircantec"] == pytest.approx(149.50, abs=0.005)
    assert servie["agirc_arrco"] == pytest.approx(542.20, abs=0.005)
    for ligne, (regimes, sens) in TABLEAU_2_DE_LA_FICHE_5.items():
        if ligne == "fpe_civils":
            pension = civils[regimes[0]]
        elif len(regimes) == 1:
            pension = servie[regimes[0]]
        else:
            pension = _servie_par_regime(stock, 2024, regimes=regimes)["reunis"]
        publiee = publie[ligne]["pension"]["valeur"]
        if sens == 0:
            assert pension == pytest.approx(publiee, rel=0.03), ligne
        else:
            assert sens * (pension - publiee) > 0, (ligne, pension)
    moyenne = {annee: _moyenne_de_la_grille(stock, annee) for annee in (2014, 2020, 2023, 2024)}
    assert moyenne[2024] > publie["ensemble"]["pension"]["valeur"]
    for depuis in (2023, 2020, 2014):
        evolution = 100 * (moyenne[2024] / moyenne[depuis] - 1)
        publiee = publie["ensemble"][f"evolution_{depuis}_2024"]["valeur"]
        assert abs(evolution - publiee) < abs(publiee), (depuis, evolution)
    femmes = _servie_par_regime(stock, 2024, lambda cas: cas.sexe == "F")
    hommes = _servie_par_regime(stock, 2024, lambda cas: cas.sexe == "H")
    assert femmes["regime_general"] > hommes["regime_general"]
    assert publie["regime_general"]["ecart_femmes_hommes"]["valeur"] < 0
    ecart_agirc_arrco = publie["agirc_arrco"]["ecart_femmes_hommes"]["valeur"]
    assert abs(100 * (femmes["agirc_arrco"] / hommes["agirc_arrco"] - 1)
               - ecart_agirc_arrco) < abs(ecart_agirc_arrco)
    assert not any("msa_salaries" in p.parts_regimes for p in stock["pensionnes"])
    liberales = publie["professions_liberales"]["pension"]["valeur"]
    assert servie["cnavpl"] < liberales < servie["cnavpl"] + servie["cipav_complementaire"]


def test_le_tableau_4_de_la_fiche_5_est_le_tableau_3_2_du_cor(temoin):
    """Tableau 4 de la fiche 5 : la pension brute moyenne de droit direct, tous
    régimes, selon le régime principal, fin 2024, de tous les retraités et de
    ceux à carrière complète (EACR, Ancetre). Ses quatre-vingt-dix valeurs sont
    celles du tableau 3.2 du rapport du COR de juin 2026, que
    ``tests/test_controle_ancetre.py`` confronte à la grille depuis le 16
    octobre 2026 : l'ensemble à moins d'un dixième des carrières complètes, et
    chaque régime qu'un seul cas type représente de 9 à 35 % dessous. Rien de
    neuf à confronter : le panorama en est la source, et les deux se
    recoupent."""
    cor = json.loads((RACINE / "tests" / "temoins" / "cor_pension_regime_principal_2026.json")
                     .read_text(encoding="utf-8"))["pensions"]
    publie = temoin["valeurs"]["05_tableau_4"]
    assert set(publie) == set(cor)
    valeurs = [(ligne, champ, sexe, cellule["valeur"])
               for ligne, champs in publie.items() for champ, sexes in champs.items()
               for sexe, cellule in sexes.items()]
    assert len(valeurs) == 90
    for ligne, champ, sexe, valeur in valeurs:
        assert cor[ligne][champ][sexe] == valeur, (ligne, champ, sexe)


# --- Fiche 6 : les écarts de pension entre générations ----------------------


def test_le_taux_de_remplacement_median_du_prive_est_entre_le_smic_et_le_salaire_moyen(
        etages, temoin):
    """Graphique 4 de la fiche 6 : le taux de remplacement net médian des
    anciens salariés à carrière complète, 78,8 % pour la génération 1940 et
    76,2 % pour 1950 dans le privé, 76,3 % et 72,1 % dans le public — la
    pension nette rapportée au salaire net des cinq années qui précèdent la
    dernière (encadré 1). Celui des cas types, au départ, rapporté au dernier
    revenu. Le salarié médian gagne plus que le SMIC et moins que le salaire
    moyen, et le taux baisse quand le salaire monte : la médiane publiée doit
    tomber entre les deux, et elle y tombe, à 3,7 points au-dessus du salaire
    moyen dans les deux générations, à 8,8 et 4,2 points sous le SMIC.

    Jusqu'au 1er janvier 2027, le salarié au SMIC lui-même était à la médiane,
    et le salarié moyen de 8 à 11 points en dessous : le dépôt prêtait à toutes
    les entreprises le taux minimal de l'Arrco (action 194).

    ÉCART DÉCLARÉ. Le fonctionnaire sédentaire est de 3 à 9 points sous la
    médiane du public : des salaires de fin de carrière, et la part des primes
    du sédentaire, qui n'entrent pas dans sa pension, dépasse celle de l'agent
    médian."""
    for generation in (1940, 1950):
        prive = _publie(temoin, "06_graphique_4", str(generation), "prive")
        public = _publie(temoin, "06_graphique_4", str(generation), "public")

        def net(code: str) -> float:
            return 100 * etages[f"{code}|{generation}"]["actuel"]["remplacement_net"]

        assert net("salaire_moyen") < prive < net("smic_carriere_complete"), generation
        assert 3.0 < prive - net("salaire_moyen") < 4.5, generation
        assert 3.5 < net("smic_carriere_complete") - prive < 9.5, generation
        assert 3.0 < public - net("fonctionnaire_sedentaire") < 9.0, generation


def test_l_ecart_entre_femmes_et_hommes_de_la_grille_est_bien_moindre(etages, temoin):
    """Graphique 3 de la fiche 6 : la pension des femmes est de 40 % sous celle
    des hommes dans la génération 1940, de 32 % dans la génération 1950.

    ÉCART DÉCLARÉ. La seule femme de la grille, la carrière interrompue, deux
    enfants, touche de 12 à 17 % de moins que l'homme au même salaire : le
    tiers puis la moitié de l'écart publié. La grille ne représente ni les
    salaires plus bas des femmes, ni leurs carrières plus courtes ailleurs que
    dans ce cas type."""
    for generation in (1940, 1950):
        femme = etages[f"carriere_interrompue|{generation}"]["actuel"]["brute"]
        homme = etages[f"salaire_moyen|{generation}"]["actuel"]["brute"]
        publie = _publie(temoin, "06_graphique_3", str(generation)) / 100
        assert 0.25 < (femme / homme - 1) / publie < 0.6, generation


# --- Fiche 7 : la pension des nouveaux retraités ----------------------------


def test_la_grille_sert_trop_a_ses_nouveaux_retraites_de_2024(grille, temoin):
    """Tableau 1 de la fiche 7 : 1 637 euros bruts par mois en moyenne pour les
    nouveaux retraités de 2024 résidant en France, et une pension des femmes
    de 29,4 % sous celle des hommes.

    ÉCART DÉCLARÉ. Les nouveaux retraités de la grille de la page Coût
    touchent 2 102 euros, 28 % de plus : ses cas types partent tous à carrière
    complète ou presque, et pas un ne porte de petite pension. Les femmes n'y
    font que 13,5 % des départs, par le seul cas type de la carrière
    interrompue, et leur pension n'est que de 8,5 % sous celle des hommes."""
    nouveaux = [c for c in grille if c.nouvelle]
    tetes = sum(c.tetes for c in nouveaux)
    moyenne = sum(c.tetes * c.pension for c in nouveaux) / tetes
    assert 1.2 < moyenne / _publie(temoin, "07_tableau_1", "montant") < 1.4
    femmes = {cas.code for cas in GRILLE_DU_COUT if cas.sexe == "F"}
    assert femmes == {"carriere_interrompue"}
    leurs = [c for c in nouveaux if c.code in femmes]
    leurs_tetes = sum(c.tetes for c in leurs)
    assert leurs_tetes / tetes < 0.2
    pension_f = sum(c.tetes * c.pension for c in leurs) / leurs_tetes
    pension_h = (moyenne * tetes - pension_f * leurs_tetes) / (tetes - leurs_tetes)
    assert abs(pension_f / pension_h - 1) < abs(_publie(temoin, "07_tableau_1",
                                                        "ecart_femmes_hommes")) / 100 / 2


# --- Fiche 8 : les bénéficiaires d'un minimum de pension ---------------------


#: Les avantages du droit qui portent une pension à un minimum, au sens de
#: l'encadré 1 de la fiche 8 : le minimum contributif, le minimum garanti, la
#: pension majorée de référence et le complément différentiel des exploitants,
#: les minimums de la SNCF et des industries électriques et gazières. Chacun
#: n'est inscrit que s'il relève la pension (``droit/completer.py``).
MINIMA_DE_PENSION = frozenset({"minimum_contributif", "minimum_garanti",
                               "pension_majoree_reference", "complement_differentiel_rco",
                               "minimum_pension_sncf", "minimum_pension_ieg"})


#: Les générations que les confrontations datent hors de la grille, qui va de
#: cinq en cinq : celles qui partent en 2024 (le militaire né en 1975 en est),
#: celle de 1953, celles de 1950 et 1954 de la fiche 12.
GENERATIONS_DATEES = range(1940, 1981)


@pytest.fixture(scope="module")
def datees(simulateur) -> dict:
    """La carrière de chaque cas type de la grille, à chaque génération de
    :data:`GENERATIONS_DATEES`, sous ``(code, génération)``, telle que le
    portage date et bâtit celles de la page Coût, au scénario 1 de la page
    (``Simulateur.pour_la_projection``) : partie à l'âge que le pilote lui
    fixe, déformée par les conventions du COR (``pont.carrieres_de_la_grille``,
    comme ``cout._grille_batie`` la demande ; action 161, étape 9l)."""
    from retraite_notionnelle import pont
    from retraite_notionnelle.castypes import primes_projetees_en_donnees

    projection = simulateur.pour_la_projection()
    lus, _ = pont.carrieres_de_la_grille(
        [{"cle": f"{cas.code}|{generation}", **cas.pour_le_portage(projection, generation),
          "rendre": "carriere"}
         for cas in GRILLE_DU_COUT for generation in GENERATIONS_DATEES],
        projection.parametres, primes_projetees_en_donnees(projection), "droit",
        pont.paquet_des_donnees(projection.parametres.racine_donnees))
    return {tuple((cle.split("|")[0], int(cle.split("|")[1]))): lu["carriere"]
            for cle, lu in lus.items()}


@pytest.fixture(scope="module")
def au_minimum(simulateur, datees):
    """Si la pension d'un cas type de la grille, à une génération de la grille,
    est portée à un minimum, au scénario 1 de la page
    (``Simulateur.pour_la_projection``), comme ``scripts/part_minimum_contributif.py``
    le lit."""
    projection = simulateur.pour_la_projection()
    lus: dict[tuple[str, int], bool] = {}

    def lire(code: str, generation: int) -> bool:
        if (code, generation) not in lus:
            depart = projection.echeancier(datees[(code, generation)]).au_depart
            lus[(code, generation)] = any(avantage.code in MINIMA_DE_PENSION
                                          for avantage in depart.avantages_appliques)
        return lus[(code, generation)]
    return lire


def _part_au_minimum(lot, au_minimum) -> float:
    tetes = sum(c.tetes for c in lot)
    return 100 * sum(c.tetes for c in lot if au_minimum(c.code, c.generation)) / tetes


def _regime_principal(code: str) -> str:
    from retraite_notionnelle.controle_ancetre import REGIME_PRINCIPAL

    return REGIME_PRINCIPAL[next(cas for cas in GRILLE_DU_COUT if cas.code == code).caisses[0]]


def test_la_grille_porte_au_minimum_trop_de_nouveaux_retraites_et_aucun_fonctionnaire(
        grille, au_minimum, temoin):
    """Graphique 1 de la fiche 8 : la part des nouveaux retraités de 2024 dont
    la pension est portée à un minimum — 17,4 % au régime général, 23,5 % à la
    CNRACL, 4,5 % à l'État civil, 6,8 % chez les militaires, 18,4 % à la MSA
    non-salariés.

    ÉCART DÉCLARÉ. Parmi les nouveaux retraités de 2024 de la grille, ceux du
    régime général (Cnav, artisans, contractuels) sont au minimum contributif
    pour 24 % d'entre eux, deux cinquièmes de trop : le salarié au Smic et l'inapte,
    hommes l'un et l'autre. Aucun fonctionnaire n'y touche le minimum garanti.
    L'exploitant agricole, seul de son régime, avait toujours le sien ; il n'a
    plus de cohorte qui parte en 2024 depuis qu'il a la porte des vingt ans de
    la carrière longue (action 192, étape 2, 15 novembre 2026) : celle de 1962
    part en 2023, la suivante après 2024. Les
    mêmes cas types, que ``scripts/part_minimum_contributif.py --grille
    reference`` pèse aux personnes de 2020, en portent 10,8 % au minimum en
    2024 : la part dépend des poids, faute de population
    (``docs/limites/5-bis-cout-agrege.md``). Chiffres du 5 novembre 2026 ;
    les valeurs attendues sont les cellules du classeur, et le test asserte
    le sens de l'écart."""
    publie = temoin["valeurs"]["08_graphique_1"]
    nouveaux = [c for c in grille if c.nouvelle]
    assert {c.code for c in nouveaux if au_minimum(c.code, c.generation)} == {
        "smic_carriere_complete", "smic_carriere_complete~inapte"}
    general = [c for c in nouveaux if _regime_principal(c.code) == "regime_general"]
    assert _part_au_minimum(general, au_minimum) > publie["regime_general"]["2024"]["valeur"]
    for regime in ("cnracl", "fpe_civils", "fpe_militaires"):
        lot = [c for c in nouveaux if _regime_principal(c.code) == regime]
        assert lot and _part_au_minimum(lot, au_minimum) == 0.0, regime
        assert publie[regime]["2024"]["valeur"] > 4, regime
    assert not [c for c in nouveaux if _regime_principal(c.code) == "msa_non_salaries"]
    assert publie["msa_non_salaries"]["2024"]["valeur"] < 20


@pytest.fixture(scope="module")
def nes_en_1953(stock) -> list:
    """Les cohortes de la grille nées en 1953, vivantes fin 2020, comme
    ``controle_eacr.cohortes`` les compte, leur pension en euros de 2020."""
    lot = controle_eacr.cohortes(stock["pensionnes"], stock["poids"], stock["population"],
                                 stock["revalorisation"], stock["en_euros_de"](2020), annee=2020)
    return [c for c in lot if 2020 - c.age == 1953]


def test_la_grille_met_au_minimum_ses_hommes_nes_en_1953_et_aucune_femme(
        nes_en_1953, au_minimum, temoin):
    """Tableaux 1 et 2 de la fiche 8 : parmi les retraités nés en 1953,
    résidant en France fin 2020 (EIR 2020), 21 % perçoivent un minimum dans
    leur régime principal, 30 % des femmes et 11 % des hommes ; 25 % au régime
    général, 22 % à la CNRACL, 27 % à la MSA non-salariés, 6 % à l'État civil,
    10 % chez les militaires.

    ÉCART DÉCLARÉ. La grille en met 20 % au minimum, à un point de la part
    publiée, mais non les mêmes, et tous dans le régime de leur seule caisse :
    aucune femme, sa seule femme, à carrière interrompue, n'y touchant pas ;
    22 % de ses hommes, deux fois la part publiée. Au
    régime général, la part est la bonne à deux points près, et à la CNRACL à
    trois points, depuis qu'un de ses agents est de ceux que le minimum garanti
    porte (action 197, 27 décembre 2026 ; aucun la veille) ; à la MSA
    non-salariés, tous ; à l'État et dans les régimes spéciaux, aucun. Les
    valeurs attendues sont les cellules du classeur, et le test asserte la
    part de l'ensemble à trois points près, le sens de chaque écart, et que la
    part du régime général est entre celles que la DREES y mesure aux hommes
    et aux femmes."""
    publie = temoin["valeurs"]["08_tableau_1"]["toutes_carrieres"]
    assert _part_au_minimum(nes_en_1953, au_minimum) == pytest.approx(
        publie["ensemble"]["regime_principal"]["valeur"], abs=3.0)
    sexe = {cas.code: cas.sexe for cas in GRILLE_DU_COUT}
    femmes = [c for c in nes_en_1953 if sexe[c.code] == "F"]
    hommes = [c for c in nes_en_1953 if sexe[c.code] == "H"]
    assert _part_au_minimum(femmes, au_minimum) == 0.0
    assert publie["femmes"]["regime_principal"]["valeur"] > 25
    assert _part_au_minimum(hommes, au_minimum) > publie["hommes"]["regime_principal"]["valeur"]
    par_regime = temoin["valeurs"]["08_tableau_2"]
    parts = {regime: _part_au_minimum([c for c in nes_en_1953
                                       if _regime_principal(c.code) == regime], au_minimum)
             for regime in ("regime_general", "cnracl", "msa_non_salaries", "fpe_civils",
                            "fpe_militaires", "regimes_speciaux")}
    general = par_regime["regime_general"]
    assert general["hommes"]["valeur"] < parts["regime_general"] < general["femmes"]["valeur"]
    assert parts["msa_non_salaries"] == pytest.approx(100.0)
    assert parts["cnracl"] == pytest.approx(par_regime["cnracl"]["ensemble"]["valeur"], abs=3.0)
    for regime in ("fpe_civils", "fpe_militaires", "regimes_speciaux"):
        assert parts[regime] == 0.0 < par_regime[regime]["ensemble"]["valeur"], regime


def test_les_beneficiaires_du_minimum_de_la_grille_touchent_trop(nes_en_1953, au_minimum, temoin):
    """Tableaux 3 et 4 de la fiche 8 : les retraités nés en 1953 qui
    perçoivent un minimum dans leur régime principal touchent 750 euros bruts
    de droit direct par mois fin 2020, ceux qui n'en perçoivent aucun 1 830 ;
    les premiers ont liquidé à 62,6 ans en moyenne, et 36 % sont partis pour
    inaptitude ou invalidité.

    ÉCART DÉCLARÉ. Ceux de la grille touchent 903 euros, un cinquième de
    plus, les autres 2 088, un septième de plus ; ils ont liquidé à 60,7 ans,
    leurs cas types partant au premier âge du taux plein, et 21 % seulement
    pour inaptitude — l'inapte au Smic, la grille n'ayant pas d'invalide au
    minimum. Chiffres du 27 décembre 2026, un agent de la CNRACL parmi eux
    (test précédent). Les valeurs attendues sont les cellules du classeur, et le test
    asserte le sens de l'écart."""
    publie = temoin["valeurs"]
    beneficiaires = [c for c in nes_en_1953 if au_minimum(c.code, c.generation)]
    autres = [c for c in nes_en_1953 if not au_minimum(c.code, c.generation)]

    def moyenne(lot, valeur):
        return sum(c.tetes * valeur(c) for c in lot) / sum(c.tetes for c in lot)

    tableau_4 = publie["08_tableau_4"]["pension_de_droit_direct"]
    assert moyenne(beneficiaires, lambda c: c.pension) > tableau_4["regime_principal"]["valeur"]
    assert moyenne(autres, lambda c: c.pension) > tableau_4["aucun_minimum"]["valeur"]
    tableau_3 = publie["08_tableau_3"]
    assert moyenne(beneficiaires, lambda c: c.age_liquidation) < tableau_3[
        "age_de_liquidation"]["regime_principal"]["valeur"]
    inaptes = sum(c.tetes for c in beneficiaires if c.code == "smic_carriere_complete~inapte")
    assert 0 < 100 * inaptes / sum(c.tetes for c in beneficiaires) < tableau_3[
        "inaptitude_ou_invalidite"]["regime_principal"]["valeur"]


# --- Fiche 9 : le patrimoine des retraités ----------------------------------


def test_le_patrimoine_des_retraites_que_lit_la_garantie_date_de_2018(temoin):
    """Encadré 3 de la fiche 9 : début 2024, les ménages de retraités ont un
    patrimoine brut moyen de 395 300 euros, net de 388 900 euros.

    ÉCART DÉCLARÉ. La reprise de la garantie sur succession lit, pour les
    retraités, les chiffres du COR de 2018 (``patrimoine_menages.csv``) :
    296 600 euros bruts en moyenne, un quart de moins, en euros de 2018. Les
    chiffres de 2024 la couvriraient mieux ; le panorama n'en donne que la
    moyenne, quand le calcul de la couverture lit aussi des déciles."""
    with (MACRO / "patrimoine_menages.csv").open(encoding="utf-8") as flux:
        lignes = list(csv.DictReader(l for l in flux if not l.startswith("#")))
    retraites = [l for l in lignes if l["population"] == "retraites"]
    assert {l["annee"] for l in retraites} == {"2018"}
    moyenne = next(float(l["valeur"]) for l in retraites if l["statistique"] == "moyenne")
    assert moyenne == 296600.0
    assert 1.25 < _publie(temoin, "09_encadre_3", "brut") / moyenne < 1.45
    assert _publie(temoin, "09_encadre_3", "net") < _publie(temoin, "09_encadre_3", "brut")


# --- Fiche 11 : les durées de carrière ---------------------------------------


def test_les_durees_validees_du_depot_sont_celles_du_panorama(temoin):
    """Graphique 3 de la fiche 11 : les durées validées par sexe et par
    génération, de l'EIR de 2020. Celles qui font la complétude de la grille,
    que le dépôt lit du COR (``duree_assurance_generations.csv``, figure 3.22
    du rapport de juin 2026), sont les mêmes, trimestre pour trimestre."""
    with (MACRO / "duree_assurance_generations.csv").open(encoding="utf-8") as flux:
        lues = {(l["generation"], l["sexe"]): float(l["trimestres"])
                for l in csv.DictReader(l for l in flux if not l.startswith("#"))}
    publiees = temoin["valeurs"]["11_graphique_3"]
    assert len(publiees) == 8
    for generation, sexes in publiees.items():
        for sexe, cellule in sexes.items():
            assert lues[(generation, sexe)] == cellule["valeur"], (generation, sexe)


def test_la_completude_de_la_grille_passe_le_coefficient_de_proratisation(temoin):
    """Tableau 1 de la fiche 11 : le coefficient de proratisation moyen de la
    génération 1953 résidant en France, tous régimes, est de 0,93 ; graphique
    2 : 63 % de ses retraités ont une carrière complète.

    ÉCART DÉCLARÉ, ERREUR DU MODÈLE (étape 5). La grille réduit la pension de
    chaque génération par sa complétude, la durée validée moyenne rapportée à
    la durée requise : 0,973 pour 1953. Le coefficient de chaque retraité ne
    passe pas 100 %, et la moyenne des durées compte les trimestres de ceux
    qui dépassent la durée requise : la complétude surestime de quatre points
    la pension des carrières incomplètes."""
    completude = CarrieresIncompletes(RACINE_DONNEES).completude(1953)
    assert 0.03 < completude - _publie(temoin, "11_tableau_1", "ensemble") < 0.06
    assert _publie(temoin, "11_graphique_2", "1953") < 70


def _ouverture(generation: int) -> float:
    """L'âge d'ouverture des droits d'une génération entière, lu dans sa table
    (``age_ouverture_requis.csv``), au mois près : la table l'écrit au
    centième, 61,17 ans pour 61 ans et 2 mois."""
    chemin = LEGISLATION / "age_ouverture_requis.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = (ligne for ligne in flux if not ligne.lstrip().startswith("#"))
        age = next(float(ligne["age"]) for ligne in csv.DictReader(lignes)
                   if float(ligne["generation"]) == generation)
    return round(age * 12) / 12


def _nes_en(grille: list, annee: int) -> list:
    """Les cohortes de la grille nées en ``annee``, vivantes en 2024, à leurs
    têtes de 2024 (``controle_eacr.controle``)."""
    return [c for c in grille if 2024 - c.age == annee]


def _moyenne_des_tetes(lot: list, valeur) -> float:
    return sum(c.tetes * valeur(c) for c in lot) / sum(c.tetes for c in lot)


# --- Fiche 12 : les débuts de carrière ---------------------------------------


def test_la_grille_commence_ses_carrieres_trop_tard(grille, datees, temoin):
    """Graphique 1 de la fiche 12 (EIC de 2021) : les affiliés nés en 1950 ont
    validé leur première année complète à 19,1 ans en moyenne, ceux nés en
    1954 à 19,5 ans, l'âge étant la différence des millésimes ; à 30 ans, ils
    ont validé 42,8 et 42,0 trimestres ; 1,4 et 1,9 % n'ont validé aucune
    année complète.

    ÉCART DÉCLARÉ, mesuré le 5 novembre 2026. Les cas types de la grille de
    la page Coût nés ces années-là, pesés de leurs têtes de 2024, valident
    leur première année complète à 21,4 ans, 2,3 et 1,9 ans plus tard, et
    38,3 trimestres à 30 ans, 4,5 et 3,7 de moins ; tous ont une année
    complète. Le
    plus précoce, le salarié au Smic, commence à 18 ans, la profession
    libérale à 27. Ses hommes commencent à 21,5 ans, pour 18,9 et 19,3 ; sa
    seule femme, à 21 ans pour 19,3 et 19,8, et ses quarante trimestres à 30
    ans, ses années d'éducation des enfants comprises, sont à moins d'un
    demi-trimestre des 40,4 et 40,1 publiés. Les valeurs attendues sont les
    cellules du classeur ; le test n'asserte que le sens de l'écart."""
    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    groupes = {"ensemble": lambda code: True,
               "femmes": lambda code: cas_types[code].sexe == "F",
               "hommes": lambda code: cas_types[code].sexe == "H"}
    for annee in (1950, 1954):
        publie = temoin["valeurs"]["12_graphique_1"][str(annee)]
        nes = _nes_en(grille, annee)
        debut: dict[str, int] = {}
        a_30_ans: dict[str, int] = {}
        for code in {c.code for c in nes}:
            carriere = datees[(code, annee)]
            # Les trimestres de chaque année, plafonnés comme la durée tous
            # régimes les compte, que le portage cumule sur ses seules lignes.
            par_annee = {an: trimestres for an in sorted({l.annee for l in carriere.lignes})
                         if (trimestres := trimestres_cumules(
                             carriere, [l for l in carriere.lignes if l.annee == an])) > 0}
            completes = [an for an, trimestres in par_annee.items() if trimestres >= 4]
            assert completes, code
            debut[code] = min(completes) - annee
            a_30_ans[code] = sum(t for an, t in par_annee.items() if an - annee <= 30)
        for groupe, garder in groupes.items():
            lot = [c for c in nes if garder(c.code)]
            assert _moyenne_des_tetes(lot, lambda c: debut[c.code]) > publie[
                "age_premiere_annee_complete"][groupe]["valeur"], (annee, groupe)
            assert _moyenne_des_tetes(lot, lambda c: a_30_ans[c.code]) < publie[
                "trimestres_a_30_ans"][groupe]["valeur"], (annee, groupe)
        assert publie["sans_annee_complete"]["ensemble"]["valeur"] > 0


# --- Fiche 13 : les régimes d'affiliation ------------------------------------


def test_la_grille_ne_compte_aucun_polyaffilie(temoin):
    """Tableau 1 de la fiche 13 : 54 % des affiliés de la génération 1957 ont
    cotisé à plusieurs régimes de base.

    ÉCART DÉCLARÉ. Chaque cas type de la grille n'a qu'un régime de base : la
    grille compte des têtes de caisse, qu'elle pèse par les effectifs de
    chaque caisse (limite n° 1 de ``cout.py``), et non des personnes ; un
    polypensionné y est un cas type par caisse, à carrière complète dans
    chacune."""
    assert all(len(cas.caisses) == 1 for cas in GRILLE_DU_COUT)
    assert _publie(temoin, "13_tableau_1", "polyaffilies") > 50


# --- Fiche 15 : l'âge moyen de départ ----------------------------------------


def test_la_grille_fait_partir_ses_fonctionnaires_trop_tard(grille, temoin):
    """Graphiques 5 et 6 de la fiche 15 (EIR 2020, EACR, ANCETRE) : l'âge
    moyen de départ à la retraite des générations 1950 et 1955 est de 60,46
    et 61,59 ans dans le régime principal, tous régimes ; de 61,0 et 62,5 ans
    au régime général, 59,1 et 60,0 à la CNRACL, 59,2 et 60,5 à l'État civil
    (les deux hors pensions d'invalidité), 46,8 chez les militaires, 60,4 et
    62,3 à la MSA non-salariés ; les femmes partent à 60,9 et 62,0 ans, les
    hommes à 60,01 et 61,15.

    ÉCART DÉCLARÉ, mesuré le 5 novembre 2026. Les cas types de la grille nés
    ces années-là, pesés de leurs têtes de 2024, partent à 61,03 et 62,09
    ans, une demi-année plus tard ; au régime général, à 61,47 et 62,61, de
    0,47 et 0,11 an plus tard. L'écart tient aux fonctionnaires : à la
    CNRACL, 61,53 et 62,29 ans, 2,4 et 2,3 ans plus tard, le fonctionnaire
    actif partant au taux plein, à 60 ans, quand l'âge d'ouverture des
    catégories actives était de 55 ans avant la réforme de 2010 (folio
    141) — ce cas type est calé sur les départs de 2025 (``castypes.py``) —,
    et sa variante sédentaire à 62 ou 63 ; à l'État civil, 61,18 et 61,97,
    deux ans et un an et demi plus tard ; le militaire, à 48 ans, 1,2 an plus tard.
    L'exploitant agricole part à 60 et 62 ans, quelques mois plus tôt que la
    MSA non-salariés. Ses hommes partent un an plus tard que ceux de la DREES
    (61,16 et 62,11) ; sa seule femme, à 60 ans, 0,9 an plus tôt en 1950, et
    à 62 ans en 1955, comme la publiée. Les valeurs attendues sont les
    cellules du classeur ; le test n'asserte que le sens de l'écart, et que
    celui des fonctionnaires passe celui du régime général."""
    from retraite_notionnelle.controle_ancetre import REGIME_PRINCIPAL

    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    for annee in (1950, 1955):
        nes = _nes_en(grille, annee)
        par_sexe = temoin["valeurs"]["15_graphique_5"][str(annee)]
        par_regime = temoin["valeurs"]["15_graphique_6"][str(annee)]
        assert par_sexe["ensemble"]["valeur"] == par_regime["tous_regimes"]["valeur"]

        def age(garder) -> float:
            return _moyenne_des_tetes([c for c in nes if garder(cas_types[c.code])],
                                      lambda c: c.age_liquidation)

        assert age(lambda cas: True) > par_sexe["ensemble"]["valeur"], annee
        assert age(lambda cas: cas.sexe == "H") > par_sexe["hommes"]["valeur"], annee
        ecart = {regime: age(lambda cas: REGIME_PRINCIPAL[cas.caisses[0]] == regime)
                 - par_regime[regime]["valeur"]
                 for regime in ("regime_general", "cnracl", "fpe_civils", "fpe_militaires",
                                "msa_non_salaries")}
        assert ecart["regime_general"] > 0, annee
        assert ecart["cnracl"] > ecart["regime_general"], annee
        assert ecart["fpe_civils"] > ecart["regime_general"], annee
        assert ecart["fpe_militaires"] > 0, annee
        assert ecart["msa_non_salaries"] < 0, annee
    femmes_1950 = [c for c in _nes_en(grille, 1950) if cas_types[c.code].sexe == "F"]
    assert _moyenne_des_tetes(femmes_1950, lambda c: c.age_liquidation) < temoin[
        "valeurs"]["15_graphique_5"]["1950"]["femmes"]["valeur"]


# --- Fiche 16 : la diversité des âges de départ ------------------------------


def _nombre(noeud) -> float:
    """La valeur d'une cellule du témoin. Quelques cellules du classeur de la
    fiche 16 sont du texte à virgule (« 60,0 », « 62,0 »), que le témoin garde
    telles quelles, au bit près : le test les lit en nombres."""
    valeur = noeud["valeur"]
    return float(valeur.replace(",", ".")) if isinstance(valeur, str) else float(valeur)


def _part(lot: list, garder) -> float:
    """La part des têtes du lot qui passent ``garder``, en %."""
    return 100 * sum(c.tetes for c in lot if garder(c)) / sum(c.tetes for c in lot)


def test_la_grille_fait_partir_ses_nes_en_1953_a_trop_peu_d_ages_et_trop_tard(grille, temoin):
    """Tableau 1 de la fiche 16 (EIR 2020, « Âge atteint à la première
    liquidation d'une pension de base », retraités nés en 1953 résidant en
    France) : les femmes partent à 61,6 ans en moyenne, les hommes à 60,8,
    les deux sexes et les résidents à l'étranger compris à 61,3 ; avant 60
    ans, 11 % des femmes (2 + 3 + 6) et 22 % des hommes (3 + 5 + 14) ; à 61
    ans, 45 % des femmes ; à 66 ans ou plus, 14 % des femmes (13 + 1) et 8 %
    des hommes (7 + 1).

    ÉCART DÉCLARÉ, mesuré le 27 décembre 2026. Les cas types de la grille nés
    en 1953, pesés de leurs têtes de 2024, ne laissent à leurs femmes qu'un
    cas type, la carrière interrompue, qui part à 61 ans : 100 % à 61 ans,
    moyenne de 61,0, 0,6 an de moins que la publiée. Leurs hommes partent à
    61,97 ans, 1,17 an de plus que les 60,8 publiés, et l'ensemble à 61,86
    ans, 0,56 an de plus que les 61,3 : la grille fait partir ses carrières
    plus tard parce qu'elle ne les fait presque pas partir avant 60 ans, 5,2
    % des hommes (le militaire 1,53 %, l'agent de la SNCF 1,35 %, celui des
    IEG 1,41 % et le fonctionnaire super-actif 0,95 % : 5,23 %) quand l'EIR
    en compte 22 %, et presque pas après 65 ans : le seul libéral, à 66 ans,
    2,54 % des hommes, quand l'EIR en compte 8 %. Les bornes sont celles de la mesure, à quelques
    centièmes d'an près : les valeurs publiées sont arrondies à 0,1 an et
    à l'entier de point, la grille compte des âges entiers."""
    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    nes = _nes_en(grille, 1953)
    femmes = [c for c in nes if cas_types[c.code].sexe == "F"]
    hommes = [c for c in nes if cas_types[c.code].sexe == "H"]
    publie = temoin["valeurs"]["16_tableau_1"]

    def age(c) -> int:
        return c.age_liquidation

    def somme(colonne: str, *lignes: str) -> float:
        return sum(publie[colonne][ligne]["valeur"] for ligne in lignes)

    assert len({c.code for c in femmes}) == 1
    assert _part(femmes, lambda c: age(c) == 61) == pytest.approx(100.0)
    assert _moyenne_des_tetes(femmes, age) < publie["femmes_en_france"]["age_moyen"]["valeur"]
    assert publie["femmes_en_france"]["61_ans"]["valeur"] < 50
    ecart_hommes = _moyenne_des_tetes(hommes, age) - publie["hommes_en_france"]["age_moyen"]["valeur"]
    assert 1.0 < ecart_hommes < 1.3
    ecart = _moyenne_des_tetes(nes, age) - publie["ensemble"]["age_moyen"]["valeur"]
    assert 0.4 < ecart < 0.7

    avant_60 = ("moins_de_55", "55_ans", "56_59")
    assert somme("femmes_en_france", *avant_60) == 11 and somme("hommes_en_france", *avant_60) == 22
    assert _part(femmes, lambda c: age(c) < 60) == 0.0
    assert _part(hommes, lambda c: age(c) < 60) < somme("hommes_en_france", *avant_60) / 3

    apres_65 = ("66_ans", "67_ou_plus")
    assert somme("femmes_en_france", *apres_65) == 14 and somme("hommes_en_france", *apres_65) == 8
    assert _part(femmes, lambda c: age(c) >= 66) == 0.0
    assert _part(hommes, lambda c: age(c) >= 66) < somme("hommes_en_france", *apres_65) / 2


def test_la_grille_part_a_l_age_des_agents_apres_neutralisation_et_non_a_celui_de_la_fonction_publique(
        grille, temoin):
    """Tableau 2 de la fiche 16 (EIR 2020, nés en 1953 résidant en France) :
    l'âge moyen de liquidation dans le régime principal est de 62,0 ans au
    régime général, 60,0 aux fonctionnaires civils de l'État, 59,8 à la
    CNRACL, 61,4 tous régimes ; « après neutralisation des départs avant
    l'AOD », qui fixe à l'âge d'ouverture des droits (61 ans et 2 mois pour
    cette génération) les âges inférieurs, 62,3, 62,2, 62,0 et 62,3.

    ÉCART DÉCLARÉ, mesuré le 5 novembre 2026. Les cas types de la grille nés
    en 1953 partent, au régime général, à 62,31 ans (0,31 de plus), à la
    CNRACL à 62,29 (2,49 de plus) et à l'État civil à 61,97 (1,97 de plus),
    à 61,83 tous régimes (0,43 de plus). Neutralisés comme la DREES les
    neutralise — chaque âge inférieur à 61 ans et 2 mois fixé à 61,17, qui est
    l'âge d'ouverture que le dépôt donne aux nés en 1953 —, ils partent à
    62,55 (0,25 de plus), 62,57 (0,57) et 62,61 (0,41), 62,52 tous régimes
    (0,22). Le fonctionnaire de la grille part donc à l'âge de ses collègues
    sédentaires, 63 ans, ou, actif, à 60 ans quand sa catégorie pouvait partir
    à 55 : la grille ne compte pas les départs que la fonction publique
    publie avant l'AOD, 8,1 % + 12,8 % + 13,3 % des fonctionnaires civils
    avant 60 ans (tableau 2, colonnes « moins de 55 », « 55 » et « 56-59 »)."""
    from retraite_notionnelle.controle_ancetre import REGIME_PRINCIPAL

    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    nes = _nes_en(grille, 1953)
    ouverture = _ouverture(1953)
    assert ouverture == pytest.approx(61 + 2 / 12)
    assert any("61 ans et 2 mois pour la génération née en 1953" in phrase
               for phrase in temoin["citations"]["16_tableau_2"]["textes"])

    def brut(c) -> float:
        return c.age_liquidation

    def neutralise(c) -> float:
        return max(c.age_liquidation, ouverture)

    publie = temoin["valeurs"]["16_tableau_2"]
    regimes = {"regime_general": "regime_general", "fpe_civils": "fpe_civils", "cnracl": "cnracl"}
    ecarts = {}
    for cle, regime in regimes.items():
        lot = [c for c in nes if REGIME_PRINCIPAL[cas_types[c.code].caisses[0]] == regime]
        ecarts[cle] = (
            _moyenne_des_tetes(lot, brut) - _nombre(publie[cle]["age_moyen"]),
            _moyenne_des_tetes(lot, neutralise) - _nombre(publie[cle]["apres_neutralisation"]))
    ensemble = (_moyenne_des_tetes(nes, brut) - _nombre(publie["ensemble"]["age_moyen"]),
                _moyenne_des_tetes(nes, neutralise)
                - _nombre(publie["ensemble"]["apres_neutralisation"]))
    # Au régime général, la grille part un peu plus tard ; neutralisée, un peu plus tard encore.
    assert 0.2 < ecarts["regime_general"][0] < 0.45 and 0.1 < ecarts["regime_general"][1] < 0.4
    # Aux deux fonctions publiques, l'écart brut est de deux ans ; neutralisé, il tombe sous
    # une demi-année et un peu plus.
    for cle in ("fpe_civils", "cnracl"):
        assert ecarts[cle][0] > 1.5, cle
        assert 0.0 < ecarts[cle][1] < 0.7, cle
    assert 0.3 < ensemble[0] < 0.6 and 0.1 < ensemble[1] < 0.35
    # Ce que la grille ne compte pas : les départs de la fonction publique avant 60 ans.
    avant_60 = sum(_nombre(publie["fpe_civils"][cle]) for cle in ("moins_de_55", "55_ans", "56_59"))
    assert avant_60 == pytest.approx(8.1 + 12.8 + 13.3)
    fpe = [c for c in nes if REGIME_PRINCIPAL[cas_types[c.code].caisses[0]] == "fpe_civils"]
    assert {c.code for c in fpe if c.age_liquidation < 60} == {"fonctionnaire_sedentaire~super_actif"}
    assert _part(fpe, lambda c: c.age_liquidation < 60) < avant_60 / 2


def test_la_grille_ne_fait_partir_personne_apres_67_ans_quand_l_eir_et_le_panorama_en_comptent(
        grille, temoin):
    """Encadré 2 de la fiche 16 : le panorama compte les départs après 67 ans,
    que l'EIR 2020 ne voit pas (il observe les nés en 1953 à 67 ans) ; sur les
    générations 1950 et 1946, « les départs à la retraite entre 68 et 70 ans
    représentent environ 1 % des départs, et ceux qui ont lieu entre 71 et 74
    ans environ 0,2 % » ; chez les professions libérales, 11 % de départs
    entre 67 et 70 ans. Au tableau 1, 1 % des femmes et 1 % des hommes nés en
    1953 partent à 67 ans ou plus ; au tableau 2, 3,7 % des professions
    libérales.

    ÉCART DÉCLARÉ, mesuré le 5 novembre 2026. Les cas types de la grille nés
    en 1946 et 1950 partent tous à 65 ans ou avant (le plus tardif, le
    libéral, à 65 ans) : 0 % à 68 ans ou plus, pour environ 1 +
    0,2 = 1,2 %. Nés en 1953, aucun à 67 ans ou plus (le libéral part à 66
    ans). La population de l'étape 14 de l'action 138 ne fait pas mieux : 0 %
    à 68 ans ou plus des générations 1950 à 1960 (mesure du 5 novembre 2026,
    ``docs/mesures/138/2026-11-05-etape-14-departs-tardifs.txt``, non rejouée :
    elle demande la simulation de toute la population). Le panorama donne un
    ordre de grandeur, « environ », les deux sexes ensemble, et ne dit ni qui
    part, ni à quel âge à l'intérieur de ses tranches : aucune règle ne s'en
    tire, et rien ne se corrige."""
    encadre = " ".join(" ".join(temoin["citations"]["16_encadre_2"]["textes"]).split())
    assert "entre 68 et 70 ans représentent environ 1 % des départs" in encadre
    assert "entre 71 et 74 ans environ 0,2 %" in encadre
    assert "professions libérales (11 % de départs entre 67 et 70 ans)" in encadre
    publie = 1.0 + 0.2
    for annee in (1946, 1950):
        nes = _nes_en(grille, annee)
        assert max(c.age_liquidation for c in nes) == 65, annee
        assert _part(nes, lambda c: c.age_liquidation >= 68) == 0.0 < publie, annee
    liberaux = [c for c in _nes_en(grille, 1950) if c.code == "profession_liberale"]
    assert liberaux and all(c.age_liquidation < 67 for c in liberaux)
    nes_1953 = _nes_en(grille, 1953)
    assert max(c.age_liquidation for c in nes_1953) == 66
    publie_1953 = temoin["valeurs"]["16_tableau_1"]
    assert publie_1953["femmes_en_france"]["67_ou_plus"]["valeur"] == 1
    assert publie_1953["hommes_en_france"]["67_ou_plus"]["valeur"] == 1
    assert _part(nes_1953, lambda c: c.age_liquidation >= 67) == 0.0
    assert temoin["valeurs"]["16_tableau_2"]["professions_liberales"]["67_ou_plus"]["valeur"] == 3.7


#: Les tranches du graphique 3 de la fiche 16 (clés du témoin) et l'âge qu'elles
#: rangent : l'âge atteint au 31 décembre de l'année de la liquidation (« en
#: différence de millésime », encadré 1), qui est l'âge de liquidation de la grille.
TRANCHES_DU_GRAPHIQUE_3 = {
    "moins_de_57": lambda age: age < 57,
    "57_59": lambda age: 57 <= age <= 59,
    "60_ans": lambda age: age == 60,
    "61_ans": lambda age: age == 61,
    "62_ans": lambda age: age == 62,
    "63_64": lambda age: 63 <= age <= 64,
    "65_ans": lambda age: age == 65,
    "66_ans": lambda age: age == 66,
    "plus_de_66": lambda age: age > 66,
}


def test_la_grille_met_chaque_regime_de_2024_a_un_ou_deux_ages_quand_la_source_les_etale(
        grille, temoin):
    """Graphique 3 de la fiche 16 (EACR 2024, « Répartition des nouveaux
    retraités de 2024, selon leur âge au 31 décembre ») : les primo-liquidants
    d'un droit direct de 2024 partent pour 5,8 % l'année de leurs 60 ans, 9,3 %
    de leurs 61 ans, 29,3 % de leurs 62 ans, 25,1 % de leurs 63 ou 64 ans, 6,6 %
    de leurs 65 ans, 5,0 % de leurs 66 ans et 14,9 % après 66 ans.

    ÉCART DÉCLARÉ, mesuré le 6 novembre 2026 et remesuré le 31 décembre. Les
    nouveaux retraités de 2024 de
    la grille (``Cohorte.nouvelle``, têtes de 2024) ne partent à aucun des
    âges de 61 et de 66 ans, quand la source en compte 9,3 et 5,0 % ; ils
    partent deux fois et demie trop souvent à 60 ans (14,7 % pour 5,8), trois
    fois à 65 ans (20,2 pour 6,6 ; 16,1 tant que l'artisan, qui part à cet âge,
    ne portait pas tous les bénéficiaires du RCI), et six fois trop peu après
    66 ans (2,6 pour 14,9, le
    seul libéral, à 67 ans). La distance entre les deux répartitions — la
    moitié de la somme des écarts, en points, par tranche — est de 27,0 points
    pour tous régimes, 31,1 au régime général (16,9 % à 60 ans pour 5,5 ; rien
    après 66 ans pour 16,7). Chacun des autres régimes n'a, en 2024, qu'un âge de
    départ : tous ses nouveaux retraités sont dans une seule tranche, et la
    distance est alors 100 moins la part que la source donne à cette tranche
    — 77,0 pour la SNCF (le conducteur à 52 ans, pour 23,0 % avant 57 ans), 76,9
    pour la MSA non-salariés (62 ans, 23,0 %), 71,0 pour la CNRACL (62 ans,
    29,0 %), 64,6 pour les professions libérales (plus de 66 ans, 35,4 %),
    19,9 pour les militaires (avant 57 ans, 80,1 %) —, sauf à l'État civil,
    deux tranches (57-59 ans, 38,7 %, et 62 ans, 61,3 %), 75,7 points.

    Ce que la mesure ne dit pas : la grille compte des cohortes de cinq
    générations, et trois de ses dix-neuf cas types, les fonctionnaires
    sédentaires, n'ont aucune cohorte qui liquide en 2024 (celle de 1960 part en
    2023, la suivante en 2025) : l'instantané d'une seule année est irrégulier,
    et l'âge conjoncturel (graphique 2 de la fiche 15) en est la mesure lissée.
    La MSA salariés (ligne 8) n'a pas de cas type. Le graphique 3 de l'EACR
    compte aussi les retraités résidant à l'étranger (sa ligne « Champ », folio
    147 : « Retraités résidant en France ou à l'étranger, ayant acquis un
    premier droit direct dans un régime de base en 2024, vivants au 31
    décembre »)."""
    from retraite_notionnelle.controle_ancetre import REGIME_PRINCIPAL

    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    nouveaux = [c for c in grille if c.nouvelle]
    assert {cas.code for cas in GRILLE_DU_COUT} - {c.code for c in nouveaux} == {
        "fonctionnaire_sedentaire", "fonctionnaire_actif~sedentaire",
        "fonctionnaire_actif~au_minimum", "exploitant_agricole"}

    def regime(c) -> str:
        return REGIME_PRINCIPAL[cas_types[c.code].caisses[0]]

    def caisse(c) -> str:
        return cas_types[c.code].caisses[0]

    lignes = {
        "tous_regimes": lambda c: True,
        "regime_general": lambda c: regime(c) == "regime_general",
        "fpe_civils": lambda c: regime(c) == "fpe_civils",
        "fpe_militaires": lambda c: regime(c) == "fpe_militaires",
        "cnracl": lambda c: regime(c) == "cnracl",
        "sncf": lambda c: caisse(c) == "sncf",
        "cnavpl": lambda c: caisse(c) == "cnavpl",
    }
    publie = temoin["valeurs"]["16_graphique_3"]
    parts: dict = {}
    distance: dict = {}
    for ligne, garder in lignes.items():
        lot = [c for c in nouveaux if garder(c)]
        parts[ligne] = {tranche: _part(lot, lambda c, f=f: f(c.age_liquidation))
                        for tranche, f in TRANCHES_DU_GRAPHIQUE_3.items()}
        assert sum(parts[ligne].values()) == pytest.approx(100.0), ligne
        distance[ligne] = 0.5 * sum(abs(parts[ligne][tranche] - _nombre(publie[ligne][tranche]))
                                    for tranche in TRANCHES_DU_GRAPHIQUE_3)

    tous, source = parts["tous_regimes"], publie["tous_regimes"]
    assert tous["61_ans"] == 0.0 < _nombre(source["61_ans"])
    assert tous["66_ans"] == 0.0 < _nombre(source["66_ans"])
    assert 2.2 < tous["60_ans"] / _nombre(source["60_ans"]) < 2.7
    assert 2.8 < tous["65_ans"] / _nombre(source["65_ans"]) < 3.3
    assert tous["plus_de_66"] < _nombre(source["plus_de_66"]) / 4
    assert 25 < distance["tous_regimes"] < 29

    general, source = parts["regime_general"], publie["regime_general"]
    assert 2.9 < general["60_ans"] / _nombre(source["60_ans"]) < 3.5
    assert general["plus_de_66"] == 0.0 < _nombre(source["plus_de_66"])
    assert 29 < distance["regime_general"] < 33

    # Un seul âge de départ en 2024 : toute la ligne dans une tranche, à 100 moins sa part publiée.
    une_tranche = {"fpe_militaires": "moins_de_57",
                   "cnracl": "62_ans", "sncf": "moins_de_57", "cnavpl": "plus_de_66"}
    for ligne, tranche in une_tranche.items():
        assert parts[ligne][tranche] == pytest.approx(100.0), ligne
        assert distance[ligne] == pytest.approx(100.0 - _nombre(publie[ligne][tranche]),
                                                abs=0.2), ligne
    for ligne in ("msa_non_salaries", "cnracl", "sncf", "cnavpl", "fpe_civils"):
        assert max(_nombre(publie[ligne][t]) for t in TRANCHES_DU_GRAPHIQUE_3) < 40, ligne
    assert _nombre(publie["fpe_militaires"]["moins_de_57"]) == 80.1

    civils = parts["fpe_civils"]
    assert civils["57_59"] + civils["62_ans"] == pytest.approx(100.0)
    assert 73 < distance["fpe_civils"] < 78


def test_le_graphique_3_complementaire_repete_la_sncf_pour_la_cnavpl_et_la_source_dit_4_pour_cent_de_moins_de_60_ans(
        temoin):
    """Graphique 3 et graphique 3 complémentaire de la fiche 16 (feuilles
    « F16_Graphique 3 » et « F16_Graphique 3 compl » du classeur) : le texte
    dit que « parmi les primo-liquidants d'un droit direct, environ 4 % ont
    moins de » 60 ans, que 9 % partent l'année de leurs 61 ans, 29 % de leurs
    62 ans et « plus de la moitié (52 %) après cet âge ».

    DÉFAUTS DE LA SOURCE, relevés le 6 novembre 2026, sans effet sur le dépôt.
    (1) La ligne « Primo-liquidants… tous régimes » du graphique 3 donne 1,6 +
    1,7 = 3,3 % avant 60 ans (arrondi : 3), celle du complément 1,7 + 2,5 = 4,2
    (arrondi : 4), qui est le « environ 4 % » du texte ; les deux lignes
    s'accordent sur le reste (5,8 et 5,7 % à 60 ans, 9,3 et 9,1 à 61 ans, 29,3
    et 29,1 à 62 ans, 25,1 + 6,6 + 5,0 + 14,9 = 51,6 et 25,0 + 6,9 + 5,0 + 15,1 =
    52,0 après 62 ans, soit 52 % dans les deux). (2) Au complément, la ligne
    des professions libérales (CNAVPL, ligne 17) est celle de la SNCF (ligne
    14) cellule pour cellule — 23,0, 25,3, 24,2, 10,3, 5,7, 8,2, 2,1, 1,1,
    0,1 % —, quand le graphique 3 donne aux professions libérales 0, 0,04, 1,58,
    1,29, 22,39, 21,28, 11,27, 6,73 et 35,41 % (« 22 21 11 7 35 » sur la page
    imprimée) : une ligne recopiée à tort. Les tests de la grille lisent le
    graphique 3, non son complément. La source ne dit pas lequel des deux
    « primo-liquidants » est le bon pour les moins de 60 ans."""
    principal = temoin["valeurs"]["16_graphique_3"]
    complement = temoin["valeurs"]["16_graphique_3_compl"]

    def ligne(bloc: dict, nom: str) -> list[float]:
        return [_nombre(bloc[nom][tranche]) for tranche in TRANCHES_DU_GRAPHIQUE_3]

    assert ligne(complement, "cnavpl") == ligne(complement, "sncf")
    assert ligne(principal, "cnavpl") != ligne(principal, "sncf")
    assert ligne(principal, "sncf") == ligne(complement, "sncf")
    assert _nombre(principal["cnavpl"]["plus_de_66"]) == pytest.approx(35.41, abs=0.01)

    texte = " ".join(" ".join(temoin["citations"]["16_graphique_3"]["textes"]).split())
    assert "environ 4 % ont moins de" in texte
    assert "9 % ont liquidé un premier droit au cours de l’année de leurs 61 ans" in texte
    assert "29 % l’ont fait l’année de leurs 62 ans" in texte
    assert "plus de la moitié (52 %) après cet âge" in texte

    def somme(bloc: dict, *tranches: str) -> float:
        return sum(_nombre(bloc["tous_regimes"][tranche]) for tranche in tranches)

    assert round(somme(principal, "moins_de_57", "57_59")) == 3
    assert round(somme(complement, "moins_de_57", "57_59")) == 4
    for bloc in (principal, complement):
        assert round(somme(bloc, "60_ans")) == 6
        assert round(somme(bloc, "61_ans")) == 9
        assert round(somme(bloc, "62_ans")) == 29
        assert round(somme(bloc, "63_64", "65_ans", "66_ans", "plus_de_66")) == 52


def test_la_grille_part_a_l_age_des_hommes_de_chaque_regime_et_de_sa_seule_femme_et_les_pese_autrement(
        grille, simulateur, temoin):
    """Tableau 2 complémentaire de la fiche 16 (feuille « F16_Tableau 2
    compl », EIR 2020, nés en 1953 résidant en France), le même que le tableau
    2 par sexe : âge moyen à la liquidation dans le régime principal, âge
    moyen après neutralisation des départs avant l'AOD (61 ans et 2 mois), et
    part de chaque régime parmi les retraités du sexe.

    ÉCART DÉCLARÉ, mesuré le 6 novembre 2026. Le tableau 2 mêlait les sexes ;
    le complément les sépare, et l'écart de +0,31 an de la grille au régime
    général (tableau 2) en est la somme de deux écarts de signe contraire.
    Hommes, la grille part trop tard : au régime général à 62,57 ans pour 61,6
    (+0,97), 62,83 après neutralisation pour 62,1 (+0,73) ; à l'État civil à
    61,97 pour 59,9 (+2,07), 62,61 pour 62,2 (+0,41) ; à la CNRACL à 62,29 pour
    61,0 (+1,29), 62,57 pour 62,1 (+0,47) ; aux professions libérales à 66
    pour 64,7 (+1,30, brut et neutralisé). Hommes encore, trop tôt aux régimes
    spéciaux à 52,56 pour 56,5 (−3,94 ; neutralisé 61,17 pour 61,3, −0,13), à
    la MSA non-salariés à 61,0 pour 62,0 (−1,00 ; neutralisé 61,17 pour 62,3,
    −1,13), aux militaires à 48,0 pour 48,8 (−0,80 ; neutralisé 61,17 pour 61,2,
    −0,03). Femmes, la grille n'a qu'un cas type, la carrière interrompue, au
    régime général, à 61 ans pour 62,4 (−1,40 ; neutralisé 61,17 pour 62,5,
    −1,33). Le poids des régimes parmi les hommes diffère aussi : le régime
    général en compte 65,0 % dans la grille pour 70,5 % publiés, la CNRACL
    11,6 pour 5,3 (2,2 fois), l'État civil 11,9 pour 8,7 (1,4 fois) — 61,4,
    13,9 et 12,8 % jusqu'au 27 décembre 2026, où la pension de la CNRACL, qui
    manquait d'un cinquième, se payait en têtes. ÉTABLI,
    par le test : la part d'un régime dans la grille de 1953 est celle de ses
    cas types dans les poids de la population entière, non une part de la
    génération 1953 ; tous sexes mêlés, la CNRACL y pèse 10,25 % pour 7,4
    publiés (1,4 fois). INFÉRÉ, ni écrit par la source ni démontré par le test :
    que ce soit la cause de l'écart. La source ne dit pas ce que pèse la
    CNRACL dans les poids de la grille ; le rapport tombe de 2,2 à 1,4 quand
    les sexes se mêlent (la source compte la CNRACL pour 9,3 % des femmes et
    5,3 % des hommes, cellules N10 et N20 ; les cas types de la CNRACL sont tous
    des hommes), de sorte que la répartition par sexe en est une part, et le
    reste n'est pas expliqué. Ce que la source ne tranche pas : le régime
    principal est celui de plus de la moitié de la carrière, non la caisse du
    dernier départ ; la grille n'a aucun polypensionné."""
    from retraite_notionnelle.controle_ancetre import REGIME_PRINCIPAL

    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    nes = _nes_en(grille, 1953)
    ouverture = _ouverture(1953)
    assert ouverture == pytest.approx(61 + 2 / 12)
    publie = temoin["valeurs"]["16_tableau_2_compl"]
    femmes = [c for c in nes if cas_types[c.code].sexe == "F"]
    hommes = [c for c in nes if cas_types[c.code].sexe == "H"]
    assert {c.code for c in femmes} == {"carriere_interrompue"}

    def regime(c) -> str:
        return REGIME_PRINCIPAL[cas_types[c.code].caisses[0]]

    def ecarts(lot: list, ligne: dict) -> tuple[float, float]:
        return (_moyenne_des_tetes(lot, lambda c: c.age_liquidation) - _nombre(ligne["age_moyen"]),
                _moyenne_des_tetes(lot, lambda c: max(c.age_liquidation, ouverture))
                - _nombre(ligne["apres_neutralisation"]))

    def entre(valeur: float, bas: float, haut: float) -> bool:
        return bas < valeur < haut

    brut, neutralise = ecarts(femmes, publie["femmes"]["regime_general"])
    assert entre(brut, -1.55, -1.25) and entre(neutralise, -1.5, -1.2)

    attendus = {   # régime : (écart brut, écart neutralisé), à ± 0,15 an près
        "regime_general": ((0.85, 1.1), (0.6, 0.85)),
        "fpe_civils": ((1.9, 2.2), (0.3, 0.55)),
        "cnracl": ((1.15, 1.45), (0.35, 0.6)),
        "professions_liberales": ((1.15, 1.45), (1.15, 1.45)),
        "regimes_speciaux": ((-4.1, -3.8), (-0.25, 0.0)),
        "msa_non_salaries": ((-1.15, -0.85), (-1.25, -1.0)),
        "fpe_militaires": ((-0.95, -0.65), (-0.15, 0.1)),
    }
    cles = {"professions_liberales": "cnavpl"}
    tetes_des_hommes = sum(c.tetes for c in hommes)
    parts = {}
    for nom, (bornes_brut, bornes_neutralise) in attendus.items():
        lot = [c for c in hommes if regime(c) == nom]
        ligne = publie["hommes"][cles.get(nom, nom)]
        brut, neutralise = ecarts(lot, ligne)
        assert entre(brut, *bornes_brut), (nom, brut)
        assert entre(neutralise, *bornes_neutralise), (nom, neutralise)
        parts[nom] = 100 * sum(c.tetes for c in lot) / tetes_des_hommes
    assert sum(parts.values()) == pytest.approx(100.0)

    source = {nom: _nombre(publie["hommes"][cles.get(nom, nom)]["part"]) for nom in attendus}
    assert parts["regime_general"] < source["regime_general"] - 4
    assert 2.0 < parts["cnracl"] / source["cnracl"] < 2.4
    assert 1.3 < parts["fpe_civils"] / source["fpe_civils"] < 1.6
    # Le régime général de la grille n'a que 17 % de femmes (un cas type sur sept).
    general = [c for c in nes if regime(c) == "regime_general"]
    assert 100 * sum(c.tetes for c in femmes) / sum(c.tetes for c in general) < 17

    # Le mécanisme, établi : la part de chaque régime dans la grille de 1953, tous
    # sexes, est la part de ses cas types dans les poids de la population entière.
    from retraite_notionnelle import memoire

    poids = memoire.cout(simulateur.parametres).poids
    total_des_poids = sum(poids[code] for code in cas_types)
    tetes_des_nes = sum(c.tetes for c in nes)
    for nom in attendus:
        part_de_la_grille = 100 * sum(c.tetes for c in nes if regime(c) == nom) / tetes_des_nes
        part_des_poids = 100 * sum(
            poids[code] for code, cas in cas_types.items()
            if REGIME_PRINCIPAL[cas.caisses[0]] == nom) / total_des_poids
        assert part_de_la_grille == pytest.approx(part_des_poids, rel=1e-3), nom
        if nom == "cnracl":
            publiee = _nombre(temoin["valeurs"]["16_tableau_2"]["cnracl"]["part"])
            assert 1.3 < part_de_la_grille / publiee < 1.5
            # La répartition par sexe : 9,3 % des femmes et 5,3 % des hommes (N10, N20) font
            # 7,4 % de l'ensemble (tableau 2) si les femmes sont à peu près la moitié des retraités.
            femmes_cnracl = _nombre(publie["femmes"]["cnracl"]["part"])
            assert (femmes_cnracl, source["cnracl"], publiee) == (9.3, 5.3, 7.4)
            assert 0.5 < (publiee - source["cnracl"]) / (femmes_cnracl - source["cnracl"]) < 0.55


# --- Fiche 15 : l'âge conjoncturel par régime et la durée de retraite --------


def test_l_age_conjoncturel_de_la_grille_est_celui_de_ses_cas_types_au_premier_age_ou_leur_cohorte_est_retraitee(
        grille, simulateur, temoin):
    """Graphique 2 de la fiche 15 (EACR, retraités résidant en France ou à
    l'étranger) : en 2024, l'âge conjoncturel moyen de départ à la retraite est
    de 63,6 ans au régime général, 63,18 à la FPE civils, 60,2 à la CNIEG et
    59,22 à la SNCF. Encadré 1 : « Pour une année donnée, il est égal à l'âge
    moyen de départ d'une génération fictive qui aurait, à chaque âge fin entre
    50 et 70 ans, la même probabilité d'être à la retraite que les générations
    ayant atteint ces âges au cours de l'année d'observation ».

    LA MESURE DE LA GRILLE. Le taux de retraités à l'âge a, en 2024, est la
    part des cas types du régime dont la cohorte de cet âge est déjà partie ;
    l'âge conjoncturel est 50 + la somme, de 50 à 69 ans, des (1 − taux), soit
    la moyenne, pesée du poids de chaque cas type dans la grille
    (``memoire.cout(...).poids``), du plus jeune âge où sa cohorte est
    retraitée en 2024 (``Cohorte.age`` minimal des cohortes déjà parties).

    ÉCART DÉCLARÉ, mesuré le 6 novembre 2026. Régime général : 62,776 ans
    (62,78) pour 63,6 (−0,82) — le Smic à 60 ans, la carrière interrompue,
    l'inapte et l'ex-invalide à 62, le salaire moyen à 63, le cadre à 64, l'artisan et le
    contractuel à 65, pesés de 0,04562 à 0,1089 ; CNIEG : 57 pour 60,2 (−3,2),
    l'agent des IEG ; SNCF : 52 pour 59,22 (−7,22), le seul conducteur ; la FPE
    civils s'accorde à 63,18 pour 63,18 (le sédentaire à 64, 0,08973 ; son
    actif à 62, 0,01513 ; le super-actif à 57, 0,00906) : un accord, sans que
    la grille le cherche. La grille n'a de cas type ni pour l'Agirc-Arrco (63,43),
    la RATP (56,89) ni la Banque de France (61,64). Ce que la source ne tranche
    pas : le taux de retraités par régime se calcule sur les assurés du régime,
    non sur la population de l'âge ; la note 2 dit la série des fonctionnaires
    civils révisée, disponible depuis 2016 seulement."""
    from retraite_notionnelle import memoire
    from retraite_notionnelle.controle_ancetre import REGIME_PRINCIPAL

    texte = " ".join(" ".join(temoin["citations"]["15_texte"]["textes"]).split())
    assert "à chaque âge fin entre 50 et 70 ans" in texte
    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    poids = memoire.cout(simulateur.parametres).poids
    premier_age: dict[str, int] = {}
    for code in cas_types:
        ages = sorted({c.age for c in grille if c.code == code})
        assert ages == list(range(ages[0], ages[-1] + 1)) and ages[-1] >= 69, code
        premier_age[code] = ages[0]

    def conjoncturel(garder) -> float:
        codes = [code for code, cas in cas_types.items() if garder(cas)]
        return sum(poids[code] * premier_age[code] for code in codes) / sum(
            poids[code] for code in codes)

    publie = temoin["valeurs"]["15_graphique_2"]["2024"]
    mesures = {
        "regime_general": conjoncturel(
            lambda cas: REGIME_PRINCIPAL[cas.caisses[0]] == "regime_general"),
        "fpe_civils": conjoncturel(lambda cas: REGIME_PRINCIPAL[cas.caisses[0]] == "fpe_civils"),
        "cnieg": conjoncturel(lambda cas: cas.caisses[0] == "cnieg"),
        "sncf": conjoncturel(lambda cas: cas.caisses[0] == "sncf"),
    }
    ecart = {nom: mesure - _nombre(publie[nom]) for nom, mesure in mesures.items()}
    assert -1.0 < ecart["regime_general"] < -0.65
    assert abs(ecart["fpe_civils"]) < 0.1
    assert -3.4 < ecart["cnieg"] < -3.0
    assert -7.4 < ecart["sncf"] < -7.0
    assert {"agirc_arrco", "ratp", "banque_de_france"} <= set(publie)


def test_la_duree_de_retraite_du_depot_est_celle_de_la_drees_a_quelques_dixiemes_pres_et_la_grille_part_trop_tard(
        grille, simulateur, temoin):
    """Graphique 7 de la fiche 15 (« Espérance de durée de retraite, par
    génération, en nombre d'années ») : « 60 + espérance de vie à 60 ans – âge
    moyen de départ à la retraite de la génération (dans le champ des personnes
    vivantes à 66 ans parmi les générations nées en 1950 ou avant, et à 67 ans
    pour les générations nées en 1951 ou après) », au « scénario central des
    projections démographiques de l'Insee » : « de 2021 » selon la note du
    graphique, « au 1er janvier 2026 » selon sa ligne des sources et selon la
    note 5 du folio 142 (« qui s'appuie sur le scénario central de mortalité
    des projections démographiques de l'Insee au 1er janvier 2026 ») — la source
    dit 2026 deux fois et 2021 une fois. Elle
    donne 23,02 ans à la génération 1930 (24,99 pour les femmes et 21,07 pour
    les hommes) — « 23,0 années pour la génération née en 1930 (25,0 années
    pour les femmes et 21,1 années pour les hommes) » —, 25,63 (27,41 ; 23,87)
    à 1950, 24,66 (26,36 ; 23,00) à 1955, 24,67 (26,43 ; 22,94) à 1957, soit «
    24 années et 8 mois », « 26 années et 5 mois » et « 22 années et 11 mois ».

    L'HYPOTHÈSE DU TEST, que la source n'écrit pas. La note nomme l'âge de la
    formule « âge moyen de départ à la retraite de la génération », avec la
    clause de champ ci-dessus, et ne le rattache à aucun graphique. Le test le
    prend égal à celui du graphique 5 (« Âge atteint à la liquidation de la
    retraite dans le régime pour lequel la durée validée est la plus élevée »),
    au même rang de cellule ; la note du graphique 5 ne porte pas la clause des
    personnes vivantes à 66 ou 67 ans (cellules B38 des deux feuilles). Ce qui
    plaide pour l'hypothèse : les hommes, à 0,05 an près aux quatre générations ;
    et le graphique 6, « Tous régimes confondus » (le même régime principal, sa
    note 4), qui donne aux générations 1950, 1955 et 1957 l'âge du graphique 5 à
    0,03 an près (60,46 et 60,46 ; 61,59 et 61,59 ; 61,88 et 61,85). Ce qui la
    limite : l'écart des femmes, de −0,06 à −0,33, peut venir de la table (la
    note dit 2021, le dépôt lit 2026) ou de l'âge de la clause des vivantes à
    66 ou 67 ans ; aucune cellule ne le sépare.

    LA MESURE, sous cette hypothèse. L'espérance de vie à 60 ans que la formule
    impliquerait se déduit d'elle et du graphique 5, au même rang de cellule :
    durée + âge de départ − 60. Pour les femmes de 1950 : 27,41 + 60,9 − 60 = 28,31 ; hommes
    23,87 + 60,01 − 60 = 23,88 ; ensemble 25,63 + 60,46 − 60 = 26,09. Celle du
    dépôt est la table de génération des projections de l'INSEE de 2026
    (``DonneesMortalite.esperance_residuelle(60, génération + 60)``) : 28,12,
    23,90 et 26,01.

    CE QUE ÇA DIT, mesuré le 6 novembre 2026, repris le même jour sur la
    relecture R-J4. L'espérance de vie à 60 ans du dépôt est celle que la
    formule impliquerait, avec l'âge du graphique 5, à 0,1 an près pour les
    hommes, aux quatre générations (+0,03, +0,02, +0,03, −0,05 pour 1930, 1950,
    1955 et 1957) ; elle est plus basse pour les femmes, de plus en plus (−0,06,
    −0,19, −0,26, −0,33) ; pour les deux sexes ensemble, de −0,02 à −0,19 (la
    borne du test, −0,25, est une marge, non une mesure). La grille, elle, partant
    plus tard que les assurés — 61,16 ans pour les hommes de 1950 et 62,11 pour
    ceux de 1955, pour 60,01 et 61,15 —, a une durée de retraite espérée plus
    courte : 22,74 ans pour les hommes de 1950 (23,87 publiés, −1,13) et 22,07
    pour ceux de 1955 (23,00, −0,92) ; sa seule femme, partie à 60 puis à 62
    ans, 28,12 (27,41, +0,71) puis 26,10 (26,36, −0,26). L'écart de durée est
    la somme de deux écarts : celui de l'espérance de vie (petit) et celui de
    l'âge de départ (celui des graphiques 5 et 6)."""
    mortalite = simulateur.mortalite
    texte = " ".join(" ".join(temoin["citations"]["15_texte"]["textes"]).split())
    assert "23,0 années pour la génération née en 1930 (25,0 années pour les femmes et 21,1 " \
           "années pour les hommes)" in texte
    publie = temoin["valeurs"]["15_graphique_7"]
    groupes = {"femmes": "F", "hommes": "H", "ensemble": None}

    def duree(generation: str, groupe: str) -> float:
        return _nombre(publie[generation]["duree_de_retraite"][groupe])

    def age(generation: str, groupe: str) -> float:
        return _nombre(publie[generation]["age_de_depart"][groupe])

    assert [round(duree("1930", g), 1) for g in groupes] == [25.0, 21.1, 23.0]
    for groupe, mois in (("ensemble", (24, 8)), ("femmes", (26, 5)), ("hommes", (22, 11))):
        annees = duree("1957", groupe)
        assert (int(annees), round((annees - int(annees)) * 12)) == mois, groupe
    assert "1957 est de 24 années et 8 mois" in texte
    assert "26 années et 5 mois à la retraite, contre 22 années et 11 mois" in texte

    # Ce que la source dit de l'âge de sa formule, mot pour mot : la clause du
    # champ, que la note de J4 avait remplacée par « (...) » ; la note 5 du
    # folio 142, qui dit 2026 ; l'âge du graphique 5, qui ne porte pas la clause.
    assert ("60 + espérance de vie à 60 ans – âge moyen de départ à la retraite de la génération "
            "(dans le champ des personnes vivantes à 66 ans parmi les générations nées en 1950 "
            "ou avant, et à 67 ans pour les générations nées en 1951 ou après)") in texte
    assert ("qui s’appuie sur le scénario central de mortalité des projections démographiques "
            "de l’Insee au 1er janvier 2026") in texte
    assert ("Âge atteint à la liquidation de la retraite dans le régime pour lequel la durée "
            "validée est la plus élevée") in texte
    archive = _depose("drees_panorama_retraites_2026_classeurs")
    if archive is not None:
        with zipfile.ZipFile(archive) as classeurs:
            notes = lecture_xlsx.feuilles(classeurs.read("fiche_15.xlsx"),
                                          ("F15_Graphique 5", "F15_Graphique 7"))
        note_5, note_7 = notes["F15_Graphique 5"][(37, 1)], notes["F15_Graphique 7"][(37, 1)]
        assert "vivantes à 66 ans" in note_7 and not re.search(r"\bgraphique\b", note_7.lower())
        assert "vivantes" not in note_5

    def esperance_du_depot(generation: str, groupe: str) -> float:
        return mortalite.esperance_residuelle(60, int(generation) + 60, groupes[groupe], True)

    ecart_de_vie = {}
    for generation in publie:
        for groupe in groupes:
            deduite = duree(generation, groupe) + age(generation, groupe) - 60.0
            ecart_de_vie[(generation, groupe)] = esperance_du_depot(generation, groupe) - deduite
    for generation in publie:
        assert abs(ecart_de_vie[(generation, "hommes")]) < 0.1, generation
        assert -0.4 < ecart_de_vie[(generation, "femmes")] < 0.0, generation
        # Une marge autour de la mesure (de −0,02 à −0,19), non la mesure.
        assert -0.25 < ecart_de_vie[(generation, "ensemble")] < 0.05, generation
    femmes = [ecart_de_vie[(generation, "femmes")] for generation in sorted(publie)]
    assert femmes == sorted(femmes, reverse=True)
    mesures = [round(ecart_de_vie[(generation, "ensemble")], 2) for generation in sorted(publie)]
    assert (min(mesures), max(mesures)) == (-0.19, -0.02), mesures

    # Le graphique 6, « tous régimes confondus » : le même âge, à 0,03 an près.
    tous_regimes = temoin["valeurs"]["15_graphique_6"]
    for generation, ecart in (("1950", 0.0), ("1955", 0.0), ("1957", 0.03)):
        assert abs(_nombre(tous_regimes[generation]["tous_regimes"])
                   - age(generation, "ensemble")) == pytest.approx(ecart, abs=0.005), generation

    # La grille : nés en 1950 et 1955, par sexe, à l'âge de départ de leurs cas types.
    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    attendus = {("1950", "hommes"): (-1.3, -1.0), ("1955", "hommes"): (-1.1, -0.8),
                ("1950", "femmes"): (0.55, 0.85), ("1955", "femmes"): (-0.4, -0.1)}
    for (generation, groupe), (bas, haut) in attendus.items():
        sexe = groupes[groupe]
        lot = [c for c in _nes_en(grille, int(generation)) if cas_types[c.code].sexe == sexe]
        age_grille = _moyenne_des_tetes(lot, lambda c: c.age_liquidation)
        duree_grille = esperance_du_depot(generation, groupe) - (age_grille - 60.0)
        assert bas < duree_grille - duree(generation, groupe) < haut, (generation, groupe)
        if groupe == "hommes":
            assert age_grille > age(generation, groupe) + 0.9


# --- Fiche 18 : les départs anticipés ----------------------------------------


def test_la_grille_fait_partir_trop_de_carrieres_longues_au_regime_general(grille, temoin):
    """Graphique 3 de la fiche 18 : 17,4 % des départs de 2024 au régime
    général sont des départs anticipés pour carrière longue.

    ÉCART DÉCLARÉ. Les nouveaux retraités de la Cnav de la grille partent à
    60 ans pour 21,8 % d'entre eux, tous du salarié au SMIC entré à 18 ans :
    un quart de plus. Le même écart se voit, tous régimes, à la table C de
    l'EACR (``test_controle_eacr.py``), qui dit déjà qu'un écart qui se
    referme dira que la population de l'étape 14 de l'action 138 a remplacé
    la grille."""
    cnav = {cas.code for cas in GRILLE_DU_COUT if cas.caisses == ("cnav",)}
    nouveaux = [c for c in grille if c.nouvelle and c.code in cnav]
    tetes = sum(c.tetes for c in nouveaux)
    anticipes = sum(c.tetes for c in nouveaux if c.age_liquidation < 62)
    assert {c.code for c in nouveaux if c.age_liquidation < 62} == {"smic_carriere_complete"}
    part = 100 * anticipes / tetes
    assert 1.15 < part / _publie(temoin, "18_graphique_3", "regime_general_2024") < 1.45


# --- Fiche 21 : la situation des assurés en fin de carrière ------------------


#: La situation de l'EIC où se range chaque interruption de la grille
#: (encadré 1 de la fiche 21) : le chômage, indemnisé ou non ; l'invalidité,
#: dont la pension valide des trimestres ; l'inactivité, qui n'en valide
#: aucun, et que l'EIC compte en absence.
SITUATIONS_DE_L_EIC = {"chomage_indemnise": "chomage", "chomage_solidarite": "chomage",
                       "chomage_non_indemnise": "chomage", "invalidite": "maladie_invalidite",
                       "inactivite": "absence"}


def test_la_grille_ne_finit_aucune_carriere_au_chomage(grille):
    """Tableau 1 de la fiche 21 : l'année qui précède leur liquidation, les
    liquidants de 67 ans ou avant de la génération 1954, la dernière que
    l'EIC de 2021 suit jusqu'à cet âge, sont en emploi pour 70,9 %, au
    chômage pour 10,4 %, en maladie ou en invalidité pour 7,5 %, absents
    pour 11,3 % (``fins_de_carriere.csv``, que l'étape 3 certifie au classeur
    de la fiche).

    ÉCART DÉCLARÉ. Les nouveaux retraités de 2024 de la grille de la page
    Coût, dans le même champ — partis à 67 ans ou avant, mais pas dès 50 —,
    sont en emploi l'année qui précède leur liquidation pour 88,7 % d'entre
    eux, 18 points de plus : seuls l'inapte, sans activité depuis ses
    quarante-neuf ans, et l'ex-invalide, en invalidité depuis ses
    quarante-six, ne travaillent pas, et aucun cas type ne finit au chômage.
    L'écart tient aux cas types de la grille, comme ceux des fiches 7 et 18 :
    qu'il se referme dira que la population de l'étape 14 de l'action 138,
    et ses carrières inactives, ont remplacé la grille."""
    with (MACRO / "fins_de_carriere.csv").open(encoding="utf-8") as flux:
        publie = {ligne["modalite"]: float(ligne["valeur"])
                  for ligne in csv.DictReader(l for l in flux if not l.startswith("#"))
                  if (ligne["generation"], ligne["champ"], ligne["groupe"], ligne["sexe"])
                  == ("1954", "situation_avant_liquidation", "ensemble", "ensemble")}
    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    parts: dict[str, float] = {}
    for cohorte in grille:
        if not cohorte.nouvelle or not 50 < cohorte.age_liquidation <= 67:
            continue
        cas = cas_types[cohorte.code]
        interruptions = {int(cas.age_debut + decalage): motif
                         for decalage, motif in cas.interruptions_relatives}
        motif = interruptions.get(cohorte.age_liquidation - 1)
        situation = "emploi" if motif is None else SITUATIONS_DE_L_EIC[motif]
        parts[situation] = parts.get(situation, 0.0) + cohorte.tetes
    total = sum(parts.values())
    parts = {situation: 100 * tetes / total for situation, tetes in parts.items()}
    assert sorted(parts) == ["absence", "emploi", "maladie_invalidite"]
    assert publie["chomage"] > 10
    assert 15 < parts["emploi"] - publie["emploi"] < 21
    assert 0.4 < parts["absence"] / publie["absence"] < 0.6
    assert 0.65 < parts["maladie_invalidite"] / publie["maladie_invalidite"] < 0.9


def _interruption(code: str, age: int) -> str | None:
    """Le motif de l'interruption du cas type ``code`` l'année de ses ``age``
    ans, ou rien s'il travaille."""
    cas = next(cas for cas in GRILLE_DU_COUT if cas.code == code)
    return {int(cas.age_debut + decalage): motif
            for decalage, motif in cas.interruptions_relatives}.get(age)


def test_la_grille_passe_de_l_emploi_a_la_retraite_sans_chomage(grille, temoin):
    """Graphique 1 et tableau 2 de la fiche 21 (EIC de 2021), génération 1954.
    À 59 ans, 68,29 % sont en emploi (68,10 % des femmes, 68,47 % des
    hommes), 7,55 % au chômage, 9,71 % absents, 6,19 % en maladie ou en
    invalidité, 7,86 % retraités. De 50 à 67 ans, hors absents et retraités
    dès 50 ans, 58,35 % passent de l'emploi à la retraite sans année de
    non-emploi (54,87 % des femmes, 61,74 % des hommes), 19,27 % par une
    seule période de non-emploi entre l'emploi et la retraite, et 4,81 % ne
    sont pas partis à 67 ans.

    ÉCART DÉCLARÉ, mesuré le 5 novembre 2026, dans le champ de la source (« hors
    absents et retraités dès 50 ans », B40 de « F21_Graphique 1 », comme B18 de
    « F21_Tableau 2 ») : les cas types de la grille nés en 1954, sauf le militaire
    (48 ans) et l'agent de conduite de la SNCF (50 ans), qui ont liquidé à 50
    ans ou avant, pesés de leurs têtes de 2024 (724 164) : à 59 ans, 88,5 % en
    emploi, et sa seule femme l'est ; aucun au chômage ; 4,5 % absents,
    l'inapte, sans activité depuis ses quarante-neuf ans ; 4,7 % en invalidité,
    l'ex-invalide, depuis ses quarante-six ans ; 2,3 % retraités, l'agent des
    IEG et le fonctionnaire super-actif. Avec le militaire et l'agent de la SNCF
    (744 485 têtes), 86,1 % en emploi, 4,4 % absents, 4,6 % en invalidité et
    4,9 % retraités. De 50 ans à leur départ, 90,8 % passent de
    l'emploi à la retraite sans année de non-emploi, 95,1 % si l'inapte est
    de ceux que le champ dit absents dès 50 ans (la source ne le tranche
    pas) ; aucun par une période de non-emploi intercalée, l'inapte et
    l'ex-invalide quittant l'emploi avant 50 ans ; tous partent à 67 ans ou
    avant. L'écart tient aux cas types, comme celui du tableau 1 : qu'il se
    referme dira que la population de l'étape 14 de l'action 138 a remplacé
    la grille. Les valeurs attendues sont les cellules du classeur ; le test
    n'asserte que le sens de l'écart."""
    cas_types = {cas.code: cas for cas in GRILLE_DU_COUT}
    nes = _nes_en(grille, 1954)
    #: Le champ des deux sources de la fiche : hors absents et retraités dès 50 ans.
    champ = [c for c in nes if c.age_liquidation > 50]

    def situation_a_59_ans(cohorte) -> str:
        if cohorte.age_liquidation <= 59:
            return "retraite"
        motif = _interruption(cohorte.code, 59)
        return "emploi" if motif is None else SITUATIONS_DE_L_EIC[motif]

    publie = temoin["valeurs"]["21_graphique_1"]["1954"]
    for groupe, sexe in (("ensemble", None), ("femmes", "F"), ("hommes", "H")):
        lot = [c for c in champ if sexe is None or cas_types[c.code].sexe == sexe]
        assert 100 * _moyenne_des_tetes(lot, lambda c: situation_a_59_ans(c) == "emploi") > publie[
            groupe]["emploi"]["valeur"], groupe
    parts = {situation: 100 * _moyenne_des_tetes(champ, lambda c: situation_a_59_ans(c) == situation)
             for situation in ("chomage", "absence", "maladie_invalidite", "retraite")}
    assert parts["chomage"] == 0.0 < publie["ensemble"]["chomage"]["valeur"]
    for situation in ("absence", "maladie_invalidite", "retraite"):
        assert 0.0 < parts[situation] < publie["ensemble"][situation]["valeur"], situation

    trajectoires = temoin["valeurs"]["21_tableau_2"]

    def directe(cohorte) -> bool:
        return all(_interruption(cohorte.code, age) is None
                   for age in range(50, cohorte.age_liquidation))

    def intercalee(cohorte) -> bool:
        return (_interruption(cohorte.code, 50) is None and not directe(cohorte)
                and _interruption(cohorte.code, cohorte.age_liquidation - 1) is not None)

    for groupe, sexe in (("ensemble", None), ("femmes", "F"), ("hommes", "H")):
        for lot in ([c for c in champ if sexe is None or cas_types[c.code].sexe == sexe],
                    [c for c in champ if (sexe is None or cas_types[c.code].sexe == sexe)
                     and c.code != "smic_carriere_complete~inapte"]):
            assert 100 * _moyenne_des_tetes(lot, directe) > trajectoires["passage_direct"][
                groupe]["valeur"], groupe
    assert not any(intercalee(c) for c in champ)
    assert trajectoires["une_periode_intercalee"]["ensemble"]["valeur"] > 0
    assert max(c.age_liquidation for c in nes) <= 67
    assert trajectoires["sans_depart_a_67_ans"]["ensemble"]["valeur"] > 0


# --- Fiche 27 : les allocataires du minimum vieillesse et leurs allocations --


def test_la_garantie_de_la_page_sert_plus_de_monde_et_coute_plus_que_l_aspa_et_l_asv(
        simulateur, temoin):
    """Fiche 27 (tableau 1, graphique 1, texte) : fin 2024, 754 460 personnes
    perçoivent l'ASV ou l'Aspa (101 990 + 652 470), 754 000 au graphique 1 ;
    avec leurs éventuels conjoints, « environ 897 810 personnes » (note 1,
    d'après l'enquête sur les minima sociaux de 2018) ; en moyenne 466 euros
    mensuels d'ASV et 527 d'Aspa ; les dépenses d'ASV et d'Aspa « atteignent
    4,6 milliards d'euros », 4,8 avec les allocations de premier étage. La
    source ne dit pas l'unité de ces euros : courants de 2024, par inférence.

    ÉCART DÉCLARÉ, mesuré le 5 novembre 2026, et corrigé le même jour sur la
    relecture R-J3 : de QUELLES PENSIONS le chiffre de la page est calculé.
    La garantie que la page chiffre en 2024 est calculée sur les pensions du
    système 4 : la distribution de l'EIR 2020 y est déplacée du facteur 0,7365
    (``GarantieProjetee.facteur``), et non du facteur 1, qui serait celui des
    pensions servies, ce que ``garantie.py`` appelle « ce que la garantie
    coûterait aujourd'hui ». REMESURÉ LE 9 NOVEMBRE 2026, la garantie devenue
    dégressive (décisions 100 à 102 du programme : la pension retirée en entier
    jusqu'à la moitié du plancher, de moitié au-delà) et servie d'office
    (décision 20 : tous les ayants droit, et non plus un sur deux) ; les
    chiffres de la garantie différentielle, réclamée une fois sur deux, sont
    entre parenthèses. Sur ces pensions-là, 8,57 millions de bénéficiaires
    (2,80), qui sont tous les ayants droit (5,60), et 37,50 milliards d'euros
    constants de 2026 (14,31), 36,51 en euros courants de 2024 (37,4955 ×
    0,97362 ; 13,93) : 8 569 731 / 754 460 = 11,36 fois les allocataires
    (3,71), 8 569 731 / 897 810 = 9,55 fois les personnes avec leurs conjoints
    (3,12) — la garantie est individuelle —, et 36,51 / 4,6 = 7,94 fois les
    dépenses (3,03), de 7,85 à 8,02 selon l'arrondi de la publiée (4,55 à
    4,65). Le complément moyen, 36 506,3 M€ / 8 569 731 / 12 = 355 euros par
    mois (414), est au-dessous de celui de l'Aspa, 527.

    À pensions servies, le même barème, par ``coutGarantie`` du portage aux deux
    planchers de la page (800 euros, 1 050 euros pour qui vit seul — la page en
    mêle les deux, et son chiffre est entre eux, comme au facteur 0,7365),
    donne de 5,14 à 7,17 millions de bénéficiaires, de 6,81 à 9,51 fois les
    allocataires, et de 16,7 à 31,6 milliards d'euros constants de 2026, de 3,54
    à 6,70 fois les dépenses en euros courants ; en gardant à chaque facteur le
    poids que la page donne au plancher de qui vit seul (0,42 pour les
    bénéficiaires, 0,57 pour le coût), environ 6,00 millions de bénéficiaires
    et 25,3 milliards constants de 2026, 24,6 courants de 2024 (8,0 et 5,3
    fois) : une estimation par interpolation, non une mesure. Sous la garantie
    différentielle réclamée une fois sur deux : de 1,40 à 2,13 millions, de
    6,0 à 11,2 milliards, environ 1,84 million et 9,4 milliards (2,4 et 2,0
    fois).

    REMESURÉ LE 20 NOVEMBRE 2026, la complémentaire de la Cipav comptée en
    points et le libéral type du coût ramené à 1,5 salaire moyen : le facteur
    passe de 0,7365 à 0,7224, les bénéficiaires à 8,71 millions (11,55 fois
    les allocataires, 9,70 fois les personnes avec leurs conjoints), la
    garantie à 37,20 milliards d'euros courants de 2024 (8,09 fois les
    dépenses), le complément moyen à 356 euros par mois. Les chiffres des
    paragraphes d'avant sont ceux du 9 novembre.

    Ce n'est pas un écart du modèle à corriger : la garantie n'est pas l'Aspa
    — 800 euros par personne et 250 de plus à qui vit seul, sur la seule
    pension, quand l'Aspa a son plafond, d'une personne seule ou d'un couple —,
    et la fiche ne chiffre aucune garantie. C'est un ordre de grandeur que la
    source tranche : l'Aspa et l'ASV servent aujourd'hui 4,6 milliards, et la
    garantie, de 5,3 à 8 fois cela selon les pensions sur lesquelles on la
    calcule (de deux à trois fois, différentielle et réclamée une fois sur
    deux).

    LE COÛT DE LA GARANTIE EST BRUT du minimum vieillesse et des autres minima
    qu'elle remplace (``moteur/js/garantie.js``, ``coutGarantie`` : plancher moins
    pension ; ``cout.py``, ``GarantieDistribution.chiffrer`` : rien n'est
    retranché). La page ne les déduit que dans le tableau « Ce que la garantie
    vieillesse remplace » (``pages.js``, ``remplaces``), qui retire quatre
    minima — le minimum vieillesse, le contributif, le garanti et celui des
    exploitants agricoles, qui est deux lignes de la cascade, cinq lignes en tout —,
    4,94 + 1,56 + 0,01 + 0,35 + 0,64 = 7,50 milliards d'euros courants de
    2024, de la garantie en euros courants de 2024 : 36,51 − 7,50 = 29,01
    (13,93 − 7,50 = 6,43, différentielle et réclamée une fois sur deux).

    LES CHIFFRES DE CE DERNIER PARAGRAPHE DÉPENDENT D'UNE PRÉSOMPTION, le jour
    de naissance (``jour_de_naissance`` du vocabulaire : le 15 du mois ; la
    garde ``PRESOMPTIONS_DECALEES`` de ``tests/conftest.py`` le dit le 1er).
    Mesuré le 6 novembre 2026, chaque présomption décalée seule : ni la
    naissance des enfants (27 ans pour 30) ni le mariage (30 ans pour 27) ne
    déplacent rien, le jour de naissance déplace trois des quatre minima (le
    contributif, le garanti et celui des exploitants agricoles, dont les deux
    lignes bougent : quatre lignes sur cinq), ceux que la page « calcule sur la
    grille » ; le minimum vieillesse, « lu dans les comptes », ne bouge pas. Millions d'euros courants de 2024, au 15 puis
    au 1er : minimum vieillesse 4 941,15 et 4 941,15 ; minimum contributif
    1 563,24 et 1 568,64 ; minimum garanti 6,66 et 6,68 ; pension majorée de
    référence 349,01 et 396,01 ; complément différentiel de la RCO 636,73 et
    677,68 ; soit 7 496,79 et 7 590,17. La garantie, elle, sous la garde (les
    trois présomptions décalées ensemble), passe de 36 506,33 à 36 464,94
    (facteur 0,7365 et 0,7371), et ce qu'elle coûte de plus que les minima de
    29 009,54 à 28 874,77 — remesuré le 9 novembre 2026, la garantie devenue
    dégressive et servie d'office ; différentielle et réclamée une fois sur
    deux, elle passait de 13 929,68 à 13 912,43, et le surcoût de 6 432,89 à
    6 322,26. La cause est inférée, non vérifiée ligne à
    ligne : la pension prend effet le premier du mois qui suit l'anniversaire,
    sauf pour qui est né un 1er (R. 351-37, que le vocabulaire cite à la
    raison de cette présomption), et présumer le 1er avance d'un mois l'effet
    de chaque nouvelle pension. Aucune source ne publie ces trois lignes : le
    test ne les tire donc pas d'un texte, il écrit la mesure de chaque jeu, à la
    même marge (± 50 sur les minima, ± 30 sur la différence), et lit dans le
    vocabulaire celui qui est en vigueur."""
    import mesures_prose
    from retraite_notionnelle import cout as module_cout
    from retraite_notionnelle import memoire
    from outils_garantie import cout_garantie
    from retraite_notionnelle.noyau import vocabulaire

    tableau = temoin["valeurs"]["27_tableau_1"]
    allocataires = tableau["asv_et_aspa"]["valeur"]
    assert allocataires == 754_460
    assert tableau["asv"]["valeur"] + tableau["aspa"]["valeur"] == allocataires
    assert abs(temoin["valeurs"]["27_graphique_1"]["2024"]["allocataires_milliers"]["valeur"]
               * 1000 - allocataires) <= 500

    texte = " ".join(" ".join(temoin["citations"]["27_texte"]["textes"]).split())
    assert "754 460 personnes perçoivent" in texte
    depenses = float(re.search(r"atteignent (\d+,\d) milliards d’euros", texte).group(1).replace(
        ",", ".")) * 1e3      # en millions d'euros
    moyenne_aspa = int(re.search(r"(\d+) euros d’Aspa", texte).group(1))
    personnes = int(re.search(r"environ (\d+ \d+) personnes bénéficieraient du minimum vieillesse",
                              texte).group(1).replace(" ", ""))
    assert (depenses, moyenne_aspa, personnes) == (4_600.0, 527, 897_810)

    # La page, en 2024 : la garantie, ses bénéficiaires, son facteur.
    ligne = mesures_prose._avenir({"annee": "2024"})
    garantie = ligne.garantie
    parametres = simulateur.parametres
    macro = simulateur.macro
    recours = parametres.taux_recours_garantie
    assert garantie.ayants_droit * recours == pytest.approx(garantie.beneficiaires)
    # Remesuré le 20 novembre 2026 : 0,7224, la complémentaire de la Cipav
    # comptée en points (le système actuel sert plus aux libéraux par euro
    # cotisé) et le libéral type ramené à 1,5 salaire moyen ; 0,7365 avant.
    # 0,7199 le 3 décembre 2026 : l'UNIRS de 1958 à 1961 comptée à 4 %, et ses
    # services passés de 1949 à 1957, servent plus aux générations d'avant 1940.
    # 0,7152 le 1er janvier 2027, l'Agirc-Arrco au taux moyen des entreprises
    # (action 194) : le système actuel sert plus aux salariés du privé.
    assert 0.712 < garantie.facteur < 0.73
    en_courants = ligne.cout(module_cout.COMPOSANTE_GARANTIE)
    assert en_courants == pytest.approx(
        ligne.cout_constants(module_cout.COMPOSANTE_GARANTIE)
        * macro.coefficient_prix(parametres.annee_euros_constants, 2024))
    # 9,80 le 26 décembre 2026, et 9,78 avant : le sixième des services actifs
    # (fiche bonification_services_classes_ieg) relève les pensions des
    # électriciens et des gaziers dans le système actuel ; facteur, 0,7157.
    # 11,81 le 1er janvier 2027, et 11,79 avant : les libéraux aisés d'avant 2004, le
    # personnel de deux théâtres et tous les assurés de 1991 à 1995 avaient versé
    # moins qu'on ne leur prêtait (action 199) ; la garantie complète davantage.
    assert 11.0 < garantie.beneficiaires / allocataires < 11.9
    # 9,90 le 31 décembre 2026 : chaque génération pèse ses propres effectifs,
    # et la page compte plus de retraités, 14,54 millions en 2024.
    assert 9.4 < garantie.beneficiaires / personnes < 10.0
    # 8,15 le 4 décembre 2026 : le cadre affilié à l'Arrco en 1974 seulement
    # (fiche services_passes_cadres_1974) a un compte notionnel plus maigre,
    # que la garantie complète davantage.
    assert 7.75 < en_courants / depenses < 8.3
    complement = en_courants * 1e6 / garantie.beneficiaires / 12
    assert 340 < complement < 370 and complement < moyenne_aspa

    # À pensions servies : le barème de la page aux deux planchers, à son facteur et au facteur 1.
    distribution = simulateur.distribution
    millesime = distribution.millesime
    vers_enquete = macro.coefficient_prix(parametres.annee_euros_garantie_vieillesse, millesime)
    vers_constants = macro.coefficient_prix(millesime, parametres.annee_euros_constants)
    vers_courants = macro.coefficient_prix(parametres.annee_euros_constants, 2024)
    plancher = parametres.garantie_vieillesse_mensuelle * vers_enquete
    planchers = (plancher, plancher + parametres.allocation_isolement_mensuelle * vers_enquete)

    # Sous la forme du barème que la page applique : la moitié du plancher,
    # puis la moitié de la pension.
    forme = dict(part_retrait_entier=parametres.part_retrait_entier_garantie,
                 taux_retrait=parametres.taux_retrait_garantie)
    assert forme == dict(part_retrait_entier=0.5, taux_retrait=0.5)

    def aux_deux_planchers(facteur: float) -> tuple[list[float], list[float]]:
        chiffres = [cout_garantie(distribution, garantie.effectif, p, facteur, **forme)
                    for p in planchers]
        return ([c.beneficiaires * recours for c in chiffres],
                [c.cout_annuel_meur * vers_constants * recours for c in chiffres])

    (bas_page, haut_page), (cout_bas_page, cout_haut_page) = aux_deux_planchers(garantie.facteur)
    assert bas_page < garantie.beneficiaires < haut_page
    assert cout_bas_page < ligne.cout_constants(module_cout.COMPOSANTE_GARANTIE) < cout_haut_page
    (bas, haut), (cout_bas, cout_haut) = aux_deux_planchers(1.0)
    assert 6.7 < bas / allocataires < 6.95 and 9.4 < haut / allocataires < 9.65
    assert 3.45 < cout_bas * vers_courants / depenses < 3.65
    assert 6.6 < cout_haut * vers_courants / depenses < 6.8
    poids = (garantie.beneficiaires - bas_page) / (haut_page - bas_page)
    assert 7.7 < (bas + poids * (haut - bas)) / allocataires < 8.2
    poids = (ligne.cout_constants(module_cout.COMPOSANTE_GARANTIE) - cout_bas_page) / (
        cout_haut_page - cout_bas_page)
    assert 5.15 < (cout_bas + poids * (cout_haut - cout_bas)) * vers_courants / depenses < 5.55

    # Ce que la page déduit de la garantie : les quatre minima de la dernière année observée.
    avantages = memoire.avantages().derniere
    assert avantages.annee == 2024
    minima = sum(avantages.lignes.get(code, 0.0) for code in (
        "minimum_vieillesse", "minimum_contributif", "minimum_garanti",
        "pension_majoree_reference", "complement_differentiel_rco"))
    # Ces lignes dépendent du jour de naissance présumé (voir ci-dessus) : la
    # mesure de chaque jeu de présomptions, à la même marge.
    jour = vocabulaire.presomptions()["jour_de_naissance"]["valeur"]
    (bas_minima, haut_minima), (bas_net, haut_net) = {
        # Mesuré le 15 novembre 2026, l'exploitant agricole parti un an plus
        # tôt par la porte des vingt ans (action 192, étape 2) ; avant : 7 496,79
        # et 29 009,54 au 15, 7 590,17 et 28 874,77 au 1er.
        # Remesuré le 20 novembre 2026, la Cipav comptée en points et le
        # libéral type à 1,5 salaire moyen : la garantie passe de 36 420 à
        # 37 201 (au 1er : 37 158) ; avant : 7 304,40 et 29 115,57 au 15,
        # 7 326,25 et 29 041,87 au 1er.
        # Remesuré le 21 novembre 2026, les années 1981 à 1989 des chefs
        # d'exploitation au barème du revenu cadastral (action 131) : leur
        # pension de base monte, et les minima des exploitants qu'elle
        # absorbe baissent, la pension majorée de référence de 349 à 51
        # millions, le complément différentiel de la RCO de 637 à 211 ;
        # avant : 7 303,14 et 29 898,15 au 15, 7 324,98 et 29 832,68 au 1er.
        # Remesuré le 2 décembre 2026, le régime de base des avocats au texte
        # (action 191) : leur pension du système 4 baisse, et la garantie monte
        # de 37 201 à 37 262 (au 1er : de 37 158 à 37 210) ; avant : 6 773,15
        # et 30 445,94 au 15, 6 793,19 et 30 380,83 au 1er.
        # Remesuré le 3 décembre 2026, l'UNIRS de 1958 à 1961 comptée à 4 % et
        # ses services passés (action 191) : la garantie monte de 37 262 à
        # 37 346 au 15 ; avant : 6 774,05 et 30 487,63 au 15, 6 794,29 et
        # 30 415,93 au 1er, ce jeu-là décalé du même écart, non remesuré.
        # Remesuré le 4 décembre 2026, le cadre affilié à l'Arrco en 1974
        # seulement (action 191), avec ce que main portait alors (CESE,
        # annuités agricoles, vétérinaires) : la garantie monte de 37 346 à
        # 37 518 au 15 ; avant : 6 772,19 et 30 573,56 au 15, 6 792,4 et
        # 30 501,9 au 1er, ce jeu-là décalé du même écart, non remesuré.
        # Remesuré le 4 décembre 2026, la retraite forfaitaire agricole à
        # l'AVTS jusqu'en 2014, puis à l'AVTS de 2014 revalorisée comme les
        # pensions (action 131, L. 732-24) : la pension de base des
        # exploitants monte, et la pension majorée de référence qu'elle
        # absorbe tombe à zéro sur la grille ; avant : 6 749,11 et 30 769,05
        # au 15, 6 769,1 et 30 697,4 au 1er, ce jeu-là décalé du même écart,
        # non remesuré.
        # Remesuré le 26 décembre 2026, le sixième des services actifs des
        # électriciens et des gaziers (action 193) : leurs pensions du système
        # actuel montent, et la garantie de 37 521 à 37 614 ; avant : 6 640,45 et
        # 30 890,60 au 15, 6 660,4 et 30 819,0 au 1er, ce jeu-là déduit.
        # Remesuré le 26 décembre 2026, les poids des cas types réglés chaque
        # année sur les comptes de la DREES, et le traitement des fonctionnaires
        # suivi année par année (action 197) : la garantie passe de 37 614 à
        # 37 530 ; avant : 6 639,14 et 30 974,75 au 15, 6 645,40 et 30 922,00 au
        # 1er, ce jeu-là décalé du même écart, non remesuré.
        # Remesuré le 27 décembre 2026, les agents de la CNRACL au taux de
        # liquidation de chaque année, et l'un d'eux au minimum garanti (action
        # 197) : la garantie passe de 37 530 à 37 562 ; avant : 6 639,14 et
        # 30 890,85 au 15, 6 645,40 et 30 838,10 au 1er. Ce jeu-là, d'abord
        # décalé du même écart, 30 869,70, est remesuré le même jour.
        # Remesuré le 27 décembre 2026, les années que la SNCF et la RATP ajoutent aux
        # services de leurs agents entrés avant 2009 (action 193) : leurs pensions du
        # système actuel montent, et la garantie de 37 562 à 37 686 ; avant : 6 639,14
        # et 30 922,45 au 15, 6 645,40 et 30 839,03 au 1er.
        # Remesuré le 29 décembre 2026 avec la carrière mixte des indépendants
        # dans le coût (action 197). Au 15, la garantie passe de 37 686 à
        # 37 740. Avant, 6 637,25 et 31 048,69 au 15, 6 643,51 et 30 967,28
        # au 1er. Les deux jeux sont mesurés à marge inchangée.
        # Le calage des bénéficiaires du RCI, le même jour, garde les
        # minima et ramène la garantie à 37 591 au 15 et 37 495 au 1er.
        # Nets précédents à marge identique, 31 108,91 et 31 006,51.
        # Remesuré le 31 décembre 2026, chaque génération pesée à ses propres
        # effectifs et le RCI calé sans déformer les autres caisses : la garantie
        # passe de 37 591 à 37 985 au 15 ; avant, 6 630,87 et 30 960,57 au 15,
        # 6 637,18 et 30 858,29 au 1er.
        # Remesuré le 1er janvier 2027, les départs d'un 1er janvier dans les
        # régimes spéciaux sans l'année de prix ni la hausse du jour (action
        # 193) : leurs pensions du système actuel baissent, et la garantie passe
        # de 37 985 à 37 959 au 15, de 37 887 à 37 821 au 1er, où ces départs
        # sont plus nombreux ; avant, 6 631,12 et 31 354,25 au 15, 6 637,41 et
        # 31 249,66 au 1er.
        # Remesuré le même jour, la Cipav aux bornes de classes que la caisse publie et
        # le libéral type porté de 1,5 à 1,9 salaire moyen, à la même pension (action
        # 191) : il cotise plus, le système 4 lui sert davantage, le facteur monte de
        # 0,7173 à 0,7202, et la garantie passe de 37 959 à 37 792 au 15, de 37 821 à
        # 37 653 au 1er ; avant, 6 631,36 et 31 327,28 au 15, 6 637,88 et 31 183,32 au 1er.
        # Remesuré le même jour, chaque régime à ses vrais taux, chaque changement
        # à son jour (actions 182 et 199) : les exploitants agricoles et les marins
        # ont davantage au compte, et la garantie passe de 37 792 à 37 704 au 15 ;
        # avant, 31 160,68 au 15 et 31 015,35 au 1er, ce jeu-là décalé du même
        # écart, non remesuré.
        # Remesuré le même jour, les libéraux d'avant 2004 à leur vraie somme, la
        # remise de 42 F et les théâtres (action 199) : les libéraux aisés ont moins
        # au compte, et la garantie passe de 37 704 à 38 066 au 15 ; avant,
        # 31 072,91 au 15 et 30 927,58 au 1er, ce jeu-là décalé du même écart, non
        # remesuré.
        # Remesuré le même jour, l'Agirc-Arrco au taux moyen des entreprises jusqu'en
        # 2018 (action 194) : la complémentaire monte, prend une plus grande part du
        # plafond du minimum contributif, qui passe de 1 562 à 1 476 millions, et la
        # garantie passe de 38 066 à 38 084 au 15 ; avant, 6 630,94 et 31 434,67 au
        # 15, 6 637,49 et 31 289,34 au 1er. Les deux jeux sont mesurés.
        # Remesuré le même jour, les cotisations qu'un tiers verse pour le parent au
        # foyer, le chômeur et le malade portées au compte (action 199) : il grossit, et
        # la garantie, qui le complète, passe de 38 084 à 37 853 au 15, de 37 949 à
        # 37 721 au 1er ; avant, 31 546,81 au 15 et 31 406,20 au 1er.
        15: ((6_487, 6_587), (31_285, 31_345)),   # mesuré : 6 537,24 et 31 315,56
        1: ((6_493, 6_593), (31_147, 31_207)),    # mesuré : 6 543,28 et 31 177,78
    }[jour]
    assert bas_minima < minima < haut_minima
    assert bas_net < en_courants - minima < haut_net


def test_les_nouveaux_allocataires_du_minimum_vieillesse_sont_un_flux_que_le_depot_ne_calcule_pas(
        simulateur, temoin):
    """Fiche 27, texte : « Le nombre de nouveaux allocataires augmente
    légèrement en 2024 (+0,8 %) pour atteindre 70 660 » ; « En 2024, 70 660
    personnes entrent dans le dispositif ». Le chiffre n'est pas au classeur :
    la source de la fiche est son texte, recoupé par le tableau 5 de la fiche
    28 (« F28_Tableau 5 », ligne « Effectifs », cellule K18), 70 700 nouveaux
    allocataires de l'Aspa, arrondis à la centaine.

    LE CHIFFRE EST COHÉRENT. (1) La chaîne des hausses du texte, de 47 930 en
    2020 par +25 % (2021), +11 %, +5 % et +0,8 %, donne 47 930 × 1,25 × 1,11 ×
    1,05 × 1,008 = 70 386 ; avec les taux à ± 0,5 point (± 0,05 pour le dernier)
    de 69 422 à 71 360, et 70 660 y est. (2) Le tableau 5 donne 70 700 ; son
    texte, celui de la fiche 28, écrit « 77 700 nouveaux allocataires de
    l'Aspa en 2024 » : un chiffre de 7 000 de plus que sa table, que la fiche
    27 ne reprend pas, et que nous tenons pour une coquille, la source ne le
    disant pas. (3) Le stock du graphique 1 passe de 723,0 à 754,0 milliers :
    +31 000 en 2024 (+4,3 %, H24 ; 754 460 / 1,043 = 723 356). Les entrées
    étant 70 660, les sorties de l'année sont 70 660 − 31 000 = 39 660, 5,5 %
    du stock de fin 2023 ; l'enquête compte les allocataires « vivants au 31
    décembre ». (4) Les décès que les tables du dépôt donnent au stock de fin
    2023, par âge et par sexe (722 520 allocataires, séries de l'INSEE,
    tranches à leur milieu), sont environ 21 000 (2,9 %) — de 18 800 à 26 400
    pour des âges moyens de un an plus bas à deux ans plus haut —, soit 1,5 à
    2,1 fois moins que les sorties : le reste est l'excès de mortalité des
    allocataires sur la population ou des sorties autres que le décès, que la
    source ne distingue pas.

    CE QUE LE DÉPÔT NE CALCULE PAS. La garantie de la page est un stock : aucun
    de ses champs ne compte des entrants ; il n'y a donc rien à confronter aux
    70 660, et rien n'est corrigé. Son stock de bénéficiaires recule de 8 824 927
    (2023) à 8 785 796 (2024), −0,4 % — remesuré le 27 décembre 2026, les poids
    des cas types réglés chaque année (action 197) ; de 8 636 861 à 8 569 731,
    −0,8 %, le 9 novembre, la garantie devenue dégressive et servie d'office ;
    différentielle et réclamée une fois sur deux, de 2 833 509 à 2 800 133,
    −1,2 % —, quand celui de l'ASV et de l'Aspa avance de
    +4,3 % : le facteur des pensions du système 4 passe de 0,7021 à 0,7190 en un
    an, plus vite que les 1,9 % d'effectif (14,14 à 14,41 millions), quand le
    minimum vieillesse a eu trois revalorisations exceptionnelles de 2018 à
    2020 (texte de la fiche). Ce n'est pas un écart du modèle : la garantie n'est
    pas l'Aspa."""
    import dataclasses

    import mesures_prose
    import recours_aspa

    texte = " ".join(" ".join(temoin["citations"]["27_texte"]["textes"]).split())
    assert "(+0,8 %) pour atteindre 70 660" in texte
    assert "En 2024, 70 660 personnes entrent dans le dispositif" in texte
    assert "pour atteindre 47 930 individus en 2020" in texte
    assert ("La hausse se poursuit en 2021 (+25 %), puis dans une moindre mesure les années "
            "suivantes (+11 % en 2022, +5 % en 2023 et +0,8 % en 2024)") in texte
    assert "vivants au 31 décembre de chaque année" in texte
    entrants = 70_660

    # (1) La chaîne des hausses, aux arrondis près.
    depart = 47_930
    bas = depart * 1.245 * 1.105 * 1.045 * 1.0075
    haut = depart * 1.255 * 1.115 * 1.055 * 1.0085
    assert 69_400 < bas < entrants < haut < 71_400
    assert depart * 1.25 * 1.11 * 1.05 * 1.008 == pytest.approx(70_386, abs=1)

    # (2) Le tableau 5 de la fiche 28 : 70 700 à la centaine, et le texte qui écrit 77 700.
    effectifs = temoin["valeurs"]["28_tableau_5"]["effectifs"]
    ensemble = _nombre(effectifs["ensemble"])
    assert abs(ensemble - entrants) <= 50
    assert _nombre(effectifs["isoles"]) + _nombre(effectifs["couple"]) == pytest.approx(
        ensemble, abs=100)
    assert _nombre(effectifs["femmes"]) + _nombre(effectifs["hommes"]) == pytest.approx(
        ensemble, abs=100)
    erreur = " ".join(" ".join(temoin["citations"]["28_texte"]["textes"]).split())
    assert "77 700 nouveaux allocataires de l’Aspa en 2024" in erreur
    assert 77_700 - ensemble == 7_000

    # (3) Les sorties que le stock et les entrées impliquent.
    graphique = temoin["valeurs"]["27_graphique_1"]
    fin_2023 = _nombre(graphique["2023"]["allocataires_milliers"]) * 1000
    fin_2024 = _nombre(graphique["2024"]["allocataires_milliers"]) * 1000
    evolution = _nombre(temoin["valeurs"]["27_tableau_1"]["evolution_asv_aspa_pct"]) / 100
    assert evolution == pytest.approx(0.043)
    assert abs(_nombre(temoin["valeurs"]["27_tableau_1"]["asv_et_aspa"]) / (1 + evolution)
               - fin_2023) < 800
    sorties = entrants - (fin_2024 - fin_2023)
    assert 39_500 < sorties < 39_800
    assert 0.054 < sorties / fin_2023 < 0.056

    # (4) Les décès des tables du dépôt, sur le stock de fin 2023.
    milieu = {"61-64": 62.5, "65-69": 67.5, "70-74": 72.5, "75-79": 77.5, "80-84": 82.5,
              "85-89": 87.5, "90+": 92.5}
    stock = {(sexe, tranche): effectif for (menage, sexe, tranche), effectif
             in recours_aspa.servis(RACINE_DONNEES, 2023).items() if menage == "ensemble"}
    assert sum(stock.values()) == pytest.approx(fin_2023, abs=1_000)
    deces = sum(effectif * (1 - simulateur.mortalite.survie(milieu[tranche], 2024, 1, sexe))
                for (sexe, tranche), effectif in stock.items())
    assert 19_000 < deces < 26_500
    assert 1.5 < sorties / deces < 2.1

    # La garantie de la page : un stock, aucun flux ; il recule quand le minimum vieillesse avance.
    ligne_2023, ligne_2024 = (mesures_prose._avenir({"annee": str(a)}) for a in (2023, 2024))
    champs = {champ.name for champ in dataclasses.fields(ligne_2024.garantie)}
    assert not [nom for nom in champs
                if any(mot in nom for mot in ("entrant", "nouveau", "flux", "sortant"))]
    variation = ligne_2024.garantie.beneficiaires / ligne_2023.garantie.beneficiaires - 1
    assert -0.0075 < variation < -0.0015 and evolution > 0.04


# --- Fiche 28 : le recours au minimum vieillesse -----------------------------


def test_le_recours_a_l_aspa_est_celui_des_tetes_et_non_des_euros(temoin):
    """Encadré 2 de la fiche 28 : en 2016, près de la moitié des personnes
    seules éligibles au minimum vieillesse n'y recourent pas ; elles
    toucheraient 205 euros par mois, quand les allocataires en touchent 337 ;
    le non-recours passe de 77 % sous 100 euros attendus à 22 % entre 500 et
    600 euros. La garantie de la proposition, servie d'office depuis le 9
    novembre 2026 (décision 20 du programme), n'a plus de non-recours ; l'ASPA
    que l'effet retour chiffre aux scénarios 2 à 5 garde un recours de 50 %
    (``Parametres.taux_recours_aspa``).

    ÉCART DÉCLARÉ, ERREUR DU MODÈLE (étape 5), qui portait sur le coût de la
    garantie tant qu'elle se demandait, et ne porte plus que sur cette ASPA.
    L'effet retour multiplie la dépense des ayants droit par ce taux
    (``EffetRetour._aspa``) : il compte un euro sur deux. Mais le recours
    croît avec le montant : en euros, les allocataires portent 337 / (337 +
    205) = 62 % de ce que toucheraient tous les ayants droit, et l'ASPA de
    l'effet retour est sous-estimée d'un cinquième."""
    assert Parametres().taux_recours_aspa == 0.5
    assert Parametres().taux_recours_garantie == 1.0
    encadre = temoin["citations"]["28_encadre_2"]
    assert any("près de la moitié" in phrase for phrase in encadre["textes"])
    en_euros = encadre["allocataires_euros"] / (encadre["allocataires_euros"]
                                                + encadre["non_recourants_euros"])
    assert en_euros == pytest.approx(0.62, abs=0.005)
    assert encadre["non_recours_moins_de_100_euros"] > 3 * encadre["non_recours_500_a_600_euros"]


# --- Fiches 29 à 32 : la retraite supplémentaire -----------------------------


def test_le_pilier_sert_en_rente_ce_que_le_per_laisse_sortir_en_capital(temoin):
    """Tableau 1 de la fiche 29 : le PER se sort en rente ou en capital pour
    ses compartiments 1 et 2, les versements volontaires et l'épargne
    salariale ; le compartiment 3, les versements obligatoires, en rente.

    ÉCART DÉCLARÉ. Le pilier de la proposition, « logé dans l'enveloppe du
    PER », sert tout en rente viagère : ses 5 % obligatoires comme le
    compartiment 3, ses 5 % volontaires plus étroitement que le compartiment
    1, qui laisse le choix du capital. Le régime fiscal des versements et des
    rentes (RVTG ou RVTO, versements déductibles ou non) n'est pas dit par la
    fiche du pilier."""
    sortie = _publie(temoin, "29_tableau_1", "sortie_per_individuel")
    assert "sortie en capital (compartiments 1 et 2)" in sortie
    assert _publie(temoin, "29_tableau_1", "compartiment_3").startswith(
        "Compartiment 3 – Versements obligatoires")
    fiche = carte.fiches_de_la_proposition()["capitalisation_obligatoire"]
    intitule = " ".join(fiche["intitule"].split())
    assert "servis en rente viagère" in intitule
    assert "RVT" not in json.dumps(fiche, ensure_ascii=False, default=str)


def test_le_pilier_ferait_de_la_capitalisation_le_tiers_des_cotisations(temoin):
    """Graphique 5 de la fiche 30 : la retraite supplémentaire fait 5,4 % des
    cotisations de retraite en 2024, 2,2 % des prestations.

    COMPARAISON DÉCLARÉE. Sur l'assiette de la proposition, ses 5 points
    obligatoires et ses 5 points volontaires font 10 points sur 28, plus du
    tiers de ce qui est prélevé pour la retraite : six fois et demie la part
    d'aujourd'hui, à verser au PER."""
    parametres = Parametres()
    capitalise = parametres.taux_capitalisation_obligatoire + parametres.taux_capitalisation_volontaire
    part = capitalise / (parametres.taux_cotisation_liberal + capitalise)
    assert part == pytest.approx(10 / 28)
    assert 6 < 100 * part / _publie(temoin, "30_graphique_5", "cotisations_2024") < 7


def _smpt_2024() -> float:
    with (MACRO / "salaire_moyen_niveau.csv").open(encoding="utf-8") as flux:
        return next(float(l["salaire_moyen_annuel"])
                    for l in csv.DictReader(l for l in flux if not l.startswith("#"))
                    if l["annee"] == "2024")


def test_la_capitalisation_volontaire_vaut_les_deux_tiers_d_un_versement_au_per(temoin):
    """Graphique 6 de la fiche 31 : un contrat individuel de retraite
    supplémentaire qui reçoit une cotisation en reçoit 3 160 euros en 2024.

    COMPARAISON DÉCLARÉE. La capitalisation volontaire de la proposition, 5 %
    de l'assiette, vaut 2 045 euros au salaire moyen par tête de 2024
    (40 897 euros) : deux tiers d'un versement d'aujourd'hui, que la
    convention suppose versés par chaque salarié."""
    volontaire = Parametres().taux_capitalisation_volontaire * _smpt_2024()
    assert 0.55 < volontaire / _publie(temoin, "31_graphique_6", "cicd_2024") < 0.75


def test_la_rente_du_pilier_a_maturite_passe_trois_fois_celle_d_aujourd_hui(etages, temoin):
    """Graphique 2 de la fiche 32 : une rente viagère de contrat individuel
    vaut 1 820 euros par an en moyenne en 2024, 4,5 % du salaire moyen.

    COMPARAISON DÉCLARÉE. Le pilier de la proposition sert au salarié au
    salaire moyen de la génération 2000, qui y a cotisé toute sa carrière, une
    rente de 15,6 % de son dernier revenu : plus de trois fois la rente
    moyenne d'aujourd'hui, rapportée au salaire."""
    pilier = etages["salaire_moyen|2000"]["notionnel_liberal"]
    rente = pilier["etages"]["capitalise"] / pilier["dernier_revenu"]
    aujourd_hui = _publie(temoin, "32_graphique_2", "cicd_2024") / _smpt_2024()
    assert 3.0 < rente / aujourd_hui < 4.5


# === Étape 5 : les règles ====================================================
#
# Les tableaux de législation du panorama, confrontés aux tables du scénario 1,
# mois de naissance par mois de naissance. Un écart que le texte tranche contre
# la DREES est déclaré ici, avec le texte ; un écart du dépôt, corrigé ou
# déclaré avec ce qui le tient ouvert.


@pytest.fixture(scope="module")
def regles() -> dict:
    return json.loads(REGLES.read_text(encoding="utf-8"))


def _fusions(classeur: bytes, feuille: str) -> set[str]:
    """Les plages fusionnées d'une feuille, lues dans le XML du classeur."""
    with zipfile.ZipFile(io.BytesIO(classeur)) as archive:
        relations = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"',
                                    archive.read("xl/_rels/workbook.xml.rels").decode("utf-8")))
        feuilles = dict(re.findall(r'<sheet name="([^"]+)"[^>]*r:id="(rId\d+)"',
                                   archive.read("xl/workbook.xml").decode("utf-8")))
        xml = archive.read("xl/" + relations[feuilles[feuille]].lstrip("/")).decode("utf-8")
    return set(re.findall(r'<mergeCell ref="([A-Z]+\d+:[A-Z]+\d+)"', xml))


def test_chaque_fusion_du_temoin_est_celle_du_classeur(regles):
    """Une cellule vide que couvre une fusion prend la valeur de sa première
    cellule : la fusion est dans le classeur, commence à la cellule nommée, et
    couvre la ligne de la génération qui la lit."""
    for cle, tableau in regles["valeurs"].items():
        for ligne in tableau.get("lignes", []) if isinstance(tableau, dict) else []:
            rang = _indices(ligne["generation"]["cellule"])[0]
            for noeud in ligne.values():
                if "fusion" in noeud:
                    debut, fin = noeud["fusion"].split(":")
                    assert debut == noeud["cellule"], (cle, noeud)
                    assert _indices(debut)[0] <= rang <= _indices(fin)[0], (cle, noeud)
    archive = _depose("drees_panorama_retraites_2026_classeurs")
    if archive is None:
        pytest.skip("classeurs absents de data/brut/ : "
                    "python scripts/fetch/source_locale.py --recuperer")
    lues: dict = {}
    with zipfile.ZipFile(archive) as classeurs:
        for noeud in _cellules(regles["valeurs"]):
            if "fusion" in noeud:
                cle = (noeud["classeur"], noeud["feuille"])
                if cle not in lues:
                    lues[cle] = _fusions(classeurs.read(cle[0]), cle[1])
                assert noeud["fusion"] in lues[cle], noeud


MOIS_DU_LIBELLE = {"avril": 4, "juillet": 7, "septembre": 9}


def _naissances(libelle) -> list[tuple[int, int]]:
    """Les mois de naissance (année, mois) qu'une ligne d'un tableau couvre ;
    « et suivantes » s'arrête cinq ans plus loin, « avant le » dix ans plus tôt."""
    texte = " ".join(str(libelle).split())
    def suite(debut, fin):
        return [(n // 12, n % 12 + 1) for n in range(debut[0] * 12 + debut[1] - 1,
                                                     fin[0] * 12 + fin[1])]
    if isinstance(libelle, float) or re.fullmatch(r"\d{4}", texte):
        annee = int(float(libelle))
        return suite((annee, 1), (annee, 12))
    if trouve := re.fullmatch(r"(\d{4})-(\d{4})", texte):
        return suite((int(trouve[1]), 1), (int(trouve[2]), 12))
    if trouve := re.fullmatch(r"Du 01/(\d\d)/(\d{4}) au \d\d/(\d\d)/(\d{4})", texte):
        return suite((int(trouve[2]), int(trouve[1])), (int(trouve[4]), int(trouve[3])))
    if trouve := re.fullmatch(r"Avant le 01/(\d\d)/(\d{4})", texte):
        annee, mois = int(trouve[2]), int(trouve[1])
        return suite((annee - 10, mois), (annee - (mois == 1), (mois - 2) % 12 + 1))
    if trouve := re.fullmatch(r"(\d{4}) et suivantes", texte):
        return suite((int(trouve[1]), 1), (int(trouve[1]) + 4, 12))
    if trouve := re.fullmatch(r"(\d{4}), avant le 1er (\w+)", texte):
        return suite((int(trouve[1]), 1), (int(trouve[1]), MOIS_DU_LIBELLE[trouve[2]] - 1))
    if trouve := re.fullmatch(r"(\d{4}), à partir du 1er (\w+)", texte):
        return suite((int(trouve[1]), MOIS_DU_LIBELLE[trouve[2]]), (int(trouve[1]), 12))
    raise ValueError(f"libellé de génération inconnu : {texte!r}")


def _en_mois(age) -> int | None:
    """« 62 ans et 9 mois » : 753 mois ; « - », « Inutile » : rien."""
    trouve = re.match(r"(\d+) ans(?: et (\d+) mois)?", " ".join(str(age).split()))
    return None if trouve is None else 12 * int(trouve[1]) + int(trouve[2] or 0)


def _csv(nom: str) -> list[dict]:
    with open(LEGISLATION / nom, encoding="utf-8") as fichier:
        return list(csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#")))


def _escalier(nom: str, colonne: str, **filtre) -> list[tuple[float, float]]:
    """Une table par génération (année décimale, mois compris), en escalier."""
    return sorted((float(ligne["generation"]), float(ligne[colonne])) for ligne in _csv(nom)
                  if all(ligne[cle] == valeur for cle, valeur in filtre.items()))


def _a_la_naissance(table: list[tuple[float, float]], annee: int, mois: int) -> float:
    """La ligne qui couvre ce mois de naissance : la dernière qui commence avant
    lui (``1961.667`` est septembre 1961, arrondi au millième)."""
    naissance = annee + (mois - 1) / 12
    return [valeur for generation, valeur in table if generation <= naissance + 1e-3][-1]


def _confronter(regles: dict, cle: str, colonnes: dict, declares: dict | None = None) -> int:
    """Chaque mois de naissance de chaque ligne : la valeur du panorama, en mois
    ou en trimestres, contre celle que ``colonnes[nom](annee, mois)`` lit au
    dépôt ; ``declares`` porte les écarts connus, (colonne, année, mois) →
    (panorama, dépôt). Rend le nombre de mois confrontés."""
    declares = dict(declares or {})
    vus = 0
    for ligne in regles["valeurs"][cle]["lignes"]:
        for annee, mois in _naissances(ligne["generation"]["valeur"]):
            for nom, lire in colonnes.items():
                if nom not in ligne:
                    continue
                valeur = ligne[nom]["valeur"]
                publie = int(valeur) if isinstance(valeur, float) else _en_mois(valeur)
                if publie is None:
                    continue
                au_depot = lire(annee, mois)
                if (nom, annee, mois) in declares:
                    assert (publie, au_depot) == declares.pop((nom, annee, mois)), (nom, annee, mois)
                else:
                    assert publie == au_depot, (cle, nom, annee, mois, ligne[nom])
                vus += 1
    assert not declares, f"écarts déclarés qui n'ont pas paru : {declares}"
    return vus


# --- Fiche 14, tableaux 1 à 3, et encadré 1 de la fiche 2 : âges et durées ---


def test_les_ages_legaux_du_panorama_sont_ceux_du_depot(regles):
    """Tableau 1 et son complément : l'âge légal du privé, des actifs et des
    super-actifs, avant et après la loi de financement pour 2026, mois de
    naissance par mois de naissance. Le dépôt ne porte, pour les actifs et les
    super-actifs, que le calendrier de 2026 : là où celui de 2023 s'en écarte
    (nés de 1969 à 1973, et de 1974 à 1978), l'âge de 2026 se trouve atteint après
    le 1er septembre 2026, si bien qu'aucune pension n'a pu prendre effet sous
    l'ancien — l'argument de ``age_ouverture_requis.csv`` pour le privé."""
    legal = _escalier("age_ouverture_requis.csv", "age")
    # Le calendrier de 2023 : la version `loi_de_2023` de la fiche de l'âge légal.
    from retraite_notionnelle.donnees import tables_de_version
    from retraite_notionnelle.donnees.chargement import charger_yaml
    fiche = charger_yaml(LEGISLATION.parent / "regles" / "age_legal_par_generation.yaml")
    suspendu = [(float(cle), age) for cle, age in tables_de_version.vue_par_generation(
        tables_de_version.par_mois(fiche, "loi_de_2023"))]
    actifs = _escalier("categorie_active.csv", "age_ouverture", classement="active")
    super_actifs = _escalier("categorie_active.csv", "age_ouverture", classement="super_active")

    def mois(table):
        return lambda annee, m: round(12 * _a_la_naissance(table, annee, m))

    def avant_la_suspension(annee, m):
        """Le calendrier de 2023, que le dépôt porte pour les nés de 1964 à 1968."""
        table = suspendu if 1964 <= annee <= 1968 else legal
        return round(12 * _a_la_naissance(table, annee, m))

    vus = _confronter(regles, "14_tableau_1", {
        "prive_apres": mois(legal), "prive_avant": avant_la_suspension,
        "actifs_apres": mois(actifs)})
    vus += _confronter(regles, "14_tableau_1_comp", {"super_actifs_apres": mois(super_actifs)})
    assert vus > 1000
    # Le calendrier de 2023 des actifs et des super-actifs : là où il diffère,
    # le dépôt n'a que celui de 2026, atteint plus tôt, et après septembre 2026.
    for cle, nom, table, nes in (("14_tableau_1", "actifs_avant", actifs, range(1969, 1974)),
                                 ("14_tableau_1_comp", "super_actifs_avant", super_actifs,
                                  range(1974, 1979))):
        for ligne in regles["valeurs"][cle]["lignes"]:
            for annee, m in _naissances(ligne["generation"]["valeur"]):
                publie = _en_mois(ligne.get(nom, {}).get("valeur"))
                if publie is None or annee < 1950:
                    continue
                au_depot = round(12 * _a_la_naissance(table, annee, m))
                if annee in nes:
                    assert publie > au_depot, (nom, annee, m)
                    atteint = annee * 12 + m - 1 + au_depot + 1
                    assert atteint >= 2026 * 12 + 8, (nom, annee, m)
                else:
                    assert publie == au_depot, (nom, annee, m)


def test_les_durees_requises_du_panorama_sont_celles_du_depot(regles):
    """Tableau 2 : la durée requise du privé, avant et après la loi de
    financement pour 2026, et celle des sédentaires de la fonction publique,
    qui suit, de 1944 à 1948, l'année où le droit s'ouvre, à soixante ans
    (``duree_requise_fonction_publique.csv`` ; 150 trimestres avant 2004, que la
    fiche du régime porte), puis celle du privé."""
    requise = _escalier("duree_assurance_requise.csv", "trimestres")
    # La loi de 2023, que la suspension remplace : sa version de la fiche
    # (note de décision 0009, étape 3).
    from retraite_notionnelle.donnees import tables_de_version
    from retraite_notionnelle.donnees.chargement import charger_yaml
    fiche = charger_yaml(RACINE / "data" / "reference" / "regles"
                         / "duree_requise_par_generation.yaml")
    suspendue = [(float(tables_de_version.cle(m)), v) for m, v in
                 tables_de_version.par_mois(fiche, "loi_de_2023", nom="trimestres").items()]
    publique = {int(ligne["annee_ouverture"]): int(ligne["trimestres"])
                for ligne in _csv("duree_requise_fonction_publique.csv")}

    def trimestres(annee, m):
        return int(_a_la_naissance(requise, annee, m))

    def avant_la_suspension(annee, m):
        """Le calendrier de 2023, que le dépôt porte pour les nés de 1964 et 1965."""
        return int(_a_la_naissance(suspendue if annee in (1964, 1965) else requise, annee, m))

    def sedentaires(annee, m):
        if annee <= 1948:
            return publique.get(annee + 60, 150 if annee + 60 < 2004 else None)
        return int(_a_la_naissance(requise, annee, m))

    vus = _confronter(regles, "14_tableau_2", {
        "prive_apres": trimestres, "prive_avant": avant_la_suspension,
        "sedentaires_apres": sedentaires, "sedentaires_avant": lambda a, m: (
            sedentaires(a, m) if a <= 1963 else avant_la_suspension(a, m))})
    assert vus > 300


def _annulation_fonction_publique(limite: float, ouverture: float, annee: int, mois: int,
                                  minorations: dict[int, int]) -> int | None:
    """L'âge d'annulation de la décote d'un fonctionnaire, en mois : sa limite
    d'âge, moins les trimestres que la loi de 2003 retranche l'année où son droit
    s'ouvre (``decote_fonction_publique.csv``) ; rien avant 2006, où la décote
    n'existe pas."""
    ouvert_en = (annee * 12 + mois - 1 + round(12 * ouverture)) // 12
    if ouvert_en < min(minorations):
        return None
    retranche = minorations[min(ouvert_en, max(minorations))]
    return round(12 * limite) - 3 * retranche


def test_les_ages_d_annulation_de_la_decote_sont_ceux_du_depot(regles):
    """Tableau 3 : l'âge d'annulation de la décote du privé, et celui des
    fonctionnaires, sédentaires et actifs, que le dépôt tire de leur limite
    d'âge et de l'année où leur droit s'ouvre ; le « - » du panorama est
    l'absence de décote, avant 2006."""
    prive = _escalier("age_annulation_decote.csv", "age")
    legal = _escalier("age_ouverture_requis.csv", "age")
    actifs = {nom: _escalier("categorie_active.csv", nom, classement="active")
              for nom in ("age_ouverture", "age_annulation")}
    minorations = {int(ligne["annee"]): int(ligne["trimestres_avant_limite"])
                   for ligne in _csv("decote_fonction_publique.csv")}
    tirets = 0
    for ligne in regles["valeurs"]["14_tableau_3"]["lignes"]:
        for annee, m in _naissances(ligne["generation"]["valeur"]):
            calcules = {
                "prive": round(12 * _a_la_naissance(prive, annee, m)),
                "sedentaires": _annulation_fonction_publique(
                    _a_la_naissance(prive, annee, m), _a_la_naissance(legal, annee, m),
                    annee, m, minorations),
                "actifs": _annulation_fonction_publique(
                    _a_la_naissance(actifs["age_annulation"], annee, m),
                    _a_la_naissance(actifs["age_ouverture"], annee, m), annee, m, minorations)}
            for nom, calcule in calcules.items():
                if nom not in ligne:
                    continue
                publie = _en_mois(ligne[nom]["valeur"])
                tirets += publie is None
                assert publie == calcule, (nom, annee, m, ligne[nom])
    assert tirets == 12 * 7


def test_les_mois_de_depart_de_l_encadre_de_la_fiche_2_sont_ceux_de_l_age_legal(regles):
    """Encadré 1 de la fiche 2 : combien de mois de naissance de chaque
    génération atteignent l'âge légal chaque année, la pension prenant effet au
    premier jour du mois qui suit l'anniversaire ; l'âge de chaque ligne, et
    l'ensemble, sur ``age_ouverture_requis.csv``."""
    legal = _escalier("age_ouverture_requis.csv", "age")
    ensemble: dict[str, int] = {}
    for ligne in regles["valeurs"]["02_encadre_1"]["lignes"]:
        comptes: dict[str, int] = {}
        for annee, m in _naissances(ligne["generation"]["valeur"]):
            age = round(12 * _a_la_naissance(legal, annee, m))
            assert age == _en_mois(ligne["age"]["valeur"]), (annee, m)
            depart = str((annee * 12 + m - 1 + age + 1) // 12)
            comptes[depart] = comptes.get(depart, 0) + 1
            ensemble[depart] = ensemble.get(depart, 0) + 1
        dans_le_tableau = {annee: n for annee, n in comptes.items() if "2022" <= annee <= "2034"}
        assert dans_le_tableau == {annee: int(n["valeur"]) for annee, n in ligne["mois"].items()}, ligne
    publie = regles["valeurs"]["02_encadre_1"]["ensemble"]
    assert {annee: n for annee, n in ensemble.items() if annee in publie} == {
        annee: int(n["valeur"]) for annee, n in publie.items()}


# --- Fiche 14, tableau 4 : la carrière longue ---------------------------------


def _carriere_longue(annee: int, mois: int, debut: int, jusqu_a: float = 2100.0) -> int | None:
    """L'âge de départ, en mois, de la porte des débuts avant ``debut`` ans pour
    un assuré né ce mois-là : celui de la rédaction en vigueur au mois où il
    l'atteint (``carriere_longue.csv``, par ``date_effet``) — le premier jour
    du mois qui suit son anniversaire tombe dans la période de cette
    rédaction ; ``jusqu_a`` écarte les rédactions postérieures."""
    naissance = annee + (mois - 1) / 12
    lignes = [ligne for ligne in _csv("carriere_longue.csv")
              if int(ligne["age_debut_maximum"]) == debut
              and float(ligne["generation"]) - 1e-3 <= naissance < float(ligne["generation_fin"]) - 1e-3]
    effets = sorted({float(l["date_effet"]) for l in _csv("carriere_longue.csv")
                     if float(l["date_effet"]) < jusqu_a})
    for rang, effet in enumerate(effets):
        suivante = effets[rang + 1] if rang + 1 < len(effets) else 9999.0
        couvrantes = [ligne for ligne in lignes if float(ligne["date_effet"]) == effet]
        if not couvrantes:
            continue
        age = round(12 * float(max(couvrantes, key=lambda l: float(l["generation"]))["age_depart"]))
        if effet - 1e-3 <= (annee * 12 + mois - 1 + age + 1) / 12 < suivante - 1e-3:
            return age
    return None


def test_la_carriere_longue_du_panorama_est_celle_du_depot(regles):
    """Tableau 4 : la porte des débuts avant vingt ans, avant et après la loi
    de financement pour 2026 — « les âges de départ en vigueur au moment où
    ces générations les ont atteints » (note 1) —, et celles des débuts avant
    seize, dix-huit et vingt et un ans, là où le panorama les dit utiles.

    Un écart, que le texte tranche contre la DREES : le II de D. 351-1-1, dans
    sa rédaction du 1er septembre 2026 (décret n° 2026-345,
    LEGIARTI000054059621), 4° : « pour les assurés nés entre le 1er décembre
    et le 31 décembre 1965 inclus », « soixante ans et huit mois ». Le panorama
    fond décembre dans les 60 ans et 9 mois du reste de 1965."""
    vus = _confronter(regles, "14_tableau_4", {
        "avant_20_avant": lambda a, m: _carriere_longue(a, m, 20, jusqu_a=2026.667),
        "avant_20_apres": lambda a, m: _carriere_longue(a, m, 20),
        "avant_16": lambda a, m: _carriere_longue(a, m, 16),
        "avant_18": lambda a, m: _carriere_longue(a, m, 18),
        "avant_21": lambda a, m: _carriere_longue(a, m, 21)},
        declares={("avant_20_apres", 1965, 12): (729, 728)})
    assert vus > 400


def test_la_decote_et_la_surcote_du_panorama_sont_celles_du_depot(regles):
    """Encadrés 1 et 2 de la fiche 14 : le coefficient de minoration du régime
    général, la décote de la fonction publique, ses trimestres au plus, et les
    taux de la surcote.

    Un écart de rédaction : « 2,5 % pour la génération 1944 » ; R. 351-27, dans
    sa rédaction de 2004 (LEGIARTI000006749436), donne 2,5 % « pour l'assuré né
    avant le 1er janvier 1944 » et 2,375 % à celui né en 1944 — la marche de
    0,125 point par génération, qui mène aux 1,375 % de 1952 que le panorama dit
    aussi."""
    assert regles["citations"]["14_encadre_1"]["textes"][1].startswith(
        "Il passe de 2,5 % pour la génération 1944")
    minoration = {int(float(l["generation"])): float(l["coefficient"])
                  for l in _csv("coefficient_minoration.csv")}
    assert minoration[1943] == 0.025 and minoration[1944] == 0.02375
    assert minoration[1952] == 0.01375
    assert {taux for generation, taux in minoration.items() if generation >= 1953} == {0.0125}
    # Au plus vingt trimestres de décote avant 1961, douze à compter de 1969 :
    # l'âge d'annulation moins l'âge légal.
    annulation = _escalier("age_annulation_decote.csv", "age")
    legal = _escalier("age_ouverture_requis.csv", "age")
    ecart = {g: round(4 * (_a_la_naissance(annulation, g, 1) - _a_la_naissance(legal, g, 1)))
             for g in (1955, 1960, 1969, 1975)}
    assert ecart == {1955: 20, 1960: 20, 1969: 12, 1975: 12}
    publique = {int(l["annee"]): float(l["coefficient"]) for l in _csv("decote_fonction_publique.csv")}
    assert min(publique) == 2006 and publique[2006] == 0.00125 and publique[2015] == 0.0125
    # Les taux de 1 % et de 1,25 % valent pour les trimestres accomplis depuis
    # 2004, aux pensions prenant effet depuis 2007 (décret n° 2006-1611) : les
    # versions de la fiche de la surcote (note de décision 0009, étape 3).
    fiche = yaml.safe_load((RACINE_DONNEES / "reference" / "regles" / "surcote_regime_general.yaml")
                           .read_text(encoding="utf-8"))
    taux = {(v["id"], l["depuis"], l["rang_minimum"], l["apres_l_age_majore"]): l["taux"]
            for v in fiche["versions"] for l in v["contenu"]["parametres"]["lignes"]}
    assert taux == {("loi_de_2003", "2004-01-01", 1, False): 0.0075,
                    ("decret_de_2006", "2004-01-01", 1, False): 0.0075,
                    ("decret_de_2006", "2004-01-01", 5, False): 0.01,
                    ("decret_de_2006", "2004-01-01", 1, True): 0.0125,
                    ("lfss_2009", "2004-01-01", 1, False): 0.0075,
                    ("lfss_2009", "2004-01-01", 5, False): 0.01,
                    ("lfss_2009", "2004-01-01", 1, True): 0.0125,
                    ("lfss_2009", "2009-01-01", 1, False): 0.0125}
    parentale = _csv("surcote_parentale.csv")[0]
    assert float(parentale["age_ouverture"]) == 63
    assert float(parentale["taux_par_trimestre"]) * int(parentale["trimestres_maximum"]) == 0.05


# --- Fiche 4, tableau 1 : la revalorisation, régime par régime ----------------


def _au_31_decembre(dates: dict[str, float], annee: int) -> float:
    return dates[max(date for date in dates if date <= f"{annee}-12-31")]


def _indices_des_regimes() -> dict[str, dict[str, float]]:
    """Pour chaque ligne du tableau, l'indice de la pension servie, daté, tel que
    le dépôt le lit : les coefficients des régimes de base (la ligne de 2020
    des pensions sous 2 000 €), les valeurs de service datées de l'Agirc et de
    l'Arrco, puis de l'Agirc-Arrco, et les valeurs annuelles de l'Ircantec, du
    RAFP et des complémentaires des indépendants (au 1er janvier)."""
    base, indice = {}, 1.0
    for ligne in _csv("revalorisation_pensions.csv"):
        if not ligne["mensuel_superieur_a"]:
            indice *= float(ligne["coefficient"])
            base[ligne["date_effet"]] = indice
    with open(RACINE_DONNEES / "reference" / "regimes" / "valeurs_service_datees.csv",
              encoding="utf-8") as fichier:
        datees = list(csv.DictReader(l for l in fichier if not l.startswith("#")))
    with open(RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv",
              encoding="utf-8") as fichier:
        points = list(csv.DictReader(l for l in fichier if not l.startswith("#")))

    def annuelle(regime):
        return {f"{l['annee']}-01-01": float(l["valeur"]) for l in points
                if l["regime"] == regime and l["mesure"] == "valeur_service"}

    fusion = {l["date_effet"]: float(l["valeur"]) for l in datees if l["regime"] == "agirc_arrco"}
    indices = {"base": base, "ircantec": annuelle("ircantec"), "rafp": annuelle("rafp")}
    for regime in ("agirc", "arrco"):
        propre = {l["date_effet"]: float(l["valeur"]) for l in datees if l["regime"] == regime}
        dernier = propre[max(propre)]
        indices[regime] = {**propre, **{date: dernier * valeur / fusion["2019-01-01"]
                                        for date, valeur in fusion.items() if date > "2019-01-01"}}
    rci = annuelle("rci")
    for ligne, avant_2013 in (("rsi_commercants", "nric"), ("rsi_artisans", "rco_artisans")):
        propre = annuelle(avant_2013)
        indices[ligne] = {**propre, **{date: propre["2012-01-01"] * valeur / rci["2013-01-01"]
                                       for date, valeur in rci.items()}}
    return indices


#: Les écarts du tableau complémentaire, (ligne, année) → (panorama, dépôt), en %.
ECARTS_DE_REVALORISATION = {
    # La DREES écrit 1,8 % ; les arrêtés et la circulaire font 1,1 % au
    # 1er janvier 2008 et 0,8 % au 1er septembre, 1,9 %, comme l'indice du
    # graphique 1 de sa fiche 26 (116,13 / 113,97).
    ("base", 2008): (1.8, 1.9),
    # 2020 : 1 % sous 2 000 € par mois, 0,3 % au-dessus ; la DREES prend la
    # moyenne, 0,7 % (note 1), le dépôt porte le barème par tranche.
    ("base", 2020): (0.7, 1.0),
    # Le point de l'Ircantec passe de 0,47887 à 0,48031 € au 1er janvier 2019,
    # 0,3 % comme les pensions de base ; la DREES écrit 1,0 %.
    ("ircantec", 2019): (1.0, 0.3),
    # 2013 : les deux complémentaires du RSI fusionnent dans la RCI ; aucune
    # série du dépôt ne les enjambe.
    ("rsi_commercants", 2013): (1.3, 0.0), ("rsi_artisans", 2013): (1.3, 0.0),
    # La valeur de 2022 de la RCI, au dépôt, est celle de janvier, la hausse
    # de 4 % du 1er juillet 2022 ne paraissant qu'en 2023 ; puis la DREES
    # prête à la RCI la revalorisation des régimes de base, quand le barème de
    # la Cnav (circulaires 2023/33 et 2024/36) lui donne 3,7 et 0,6 %. Les
    # règles des indépendants sont à la file D cette nuit : à elle de trancher.
    ("rsi_commercants", 2022): (5.1, 1.1), ("rsi_artisans", 2022): (5.1, 1.1),
    ("rsi_commercants", 2023): (0.8, 4.8), ("rsi_artisans", 2023): (0.8, 4.8),
    ("rsi_commercants", 2024): (5.3, 3.7), ("rsi_artisans", 2024): (5.3, 3.7),
    ("rsi_commercants", 2025): (2.2, 0.6), ("rsi_artisans", 2025): (2.2, 0.6),
    # La RCO des artisans : 0,29331 puis 0,29770 €, 1,5 % ; la DREES, 1,7 %.
    ("rsi_artisans", 2008): (1.7, 1.5),
}


def test_les_revalorisations_du_panorama_sont_celles_du_depot(regles):
    """Tableau 1 complémentaire de la fiche 4 : la revalorisation de chaque
    régime, d'une fin d'année à la suivante, de 2008 à 2025, au dixième de point,
    hors les écarts déclarés, chacun borné."""
    indices = _indices_des_regimes()
    restants = dict(ECARTS_DE_REVALORISATION)
    for ligne, annees in regles["valeurs"]["04_tableau_1_comp"].items():
        for annee, noeud in annees.items():
            annee = int(annee)
            au_depot = round(100 * (_au_31_decembre(indices[ligne], annee)
                                    / _au_31_decembre(indices[ligne], annee - 1) - 1), 1)
            if (ligne, annee) in restants:
                assert (noeud["valeur"], au_depot) == restants.pop((ligne, annee)), (ligne, annee)
            else:
                assert au_depot == noeud["valeur"], (ligne, annee)
    assert not restants


# --- Fiche 24 : la pension d'invalidité ---------------------------------------


def test_les_bornes_de_la_pension_d_invalidite_sont_celles_du_depot(regles):
    """Tableau 1 de la fiche 24, au 1er janvier 2026 : 30 et 50 % du salaire
    annuel moyen des dix meilleures années, au moins l'allocation aux vieux
    travailleurs salariés, au plus ces taux du plafond de la sécurité sociale.
    La majoration pour tierce personne, que le modèle ne sert pas, reste au
    panorama."""
    tableau = regles["valeurs"]["24_tableau_1"]
    fiche = yaml.safe_load((RACINE_DONNEES / "reference" / "regles"
                            / "pension_d_invalidite_substituee.yaml").read_text(encoding="utf-8"))
    parametres = fiche["versions"][-1]["contenu"]["parametres"]
    assert parametres["annees_du_salaire_moyen"] == 10
    avts = {l["date"]: float(l["valeur"]) for l in _csv("pension_minimum_avant_1983.csv")}
    with open(MACRO / "plafond_securite_sociale.csv", encoding="utf-8") as fichier:
        plafond = {int(l["annee"]): float(l["pass_eur"])
                   for l in csv.DictReader(x for x in fichier if not x.startswith("#"))}
    for categorie, taux in enumerate(parametres["taux_des_categories"], start=1):
        ligne = tableau[f"categorie_{categorie}"]
        assert ligne["taux"]["valeur"] == 100 * taux
        assert ligne["minimum"]["valeur"] == round(avts["2026-01-01"] / 12, 2)
        assert ligne["maximum"]["valeur"] == round(taux * plafond[2026] / 12, 2)
    assert tableau["tierce_personne"]["minimum"]["valeur"] == 1288.13


# --- Fiche 26 : le minimum vieillesse -----------------------------------------


#: Le montant mensuel d'une personne seule que le modèle sert, là où il
#: s'écarte de celui que le panorama publie au 31 décembre : (panorama, modèle).
ECARTS_DE_L_ASPA = {
    # Douze fois le mensuel arrondi, où la caisse fixe l'annuel : 7 455,24 €
    # contre 7 455,30 € en 2007, 11 532,96 contre 11 533,02 en 2023, 12 411,36
    # contre 12 411,44 en 2025 ; inscrit, « à décider » (test_ines.py,
    # douze_fois_le_mensuel).
    2007: (621.28, 621.27), 2023: (961.09, 961.08), 2025: (1034.29, 1034.28),
    # 2022 : la valeur de janvier, quand le couple et le panorama prennent celle
    # du 1er juillet ; inscrit, « à reprendre (138.2) » (test_ines.py,
    # bareme_de_2022).
    2022: (953.46, 916.78),
}


def test_le_minimum_vieillesse_du_panorama_est_celui_que_le_modele_sert(simulateur, regles):
    """Graphique 2 de la fiche 26 : le minimum vieillesse au 31 décembre de
    chaque année, depuis 2006, d'une personne seule et d'un couple
    d'allocataires, contre le montant annuel que le modèle sert, au centime,
    les années que la table ne porte pas comprises. L'allocation
    supplémentaire d'invalidité, que le modèle ne sert pas, reste au panorama.

    La lecture du graphique dit « fin 2025 […] 1 620 euros » pour un couple :
    c'est le montant de 2026 ; sa cellule de 2025 porte 1 605,73 €."""
    minimum = simulateur.scenario_actuel.minimum_vieillesse

    def au_centime(annuel: float, publie: float) -> bool:
        """Le mensuel du panorama est l'annuel divisé par douze, arrondi."""
        return abs(annuel / 12 - publie) <= 0.005 + 1e-9

    restants = dict(ECARTS_DE_L_ASPA)
    for annee, ligne in regles["valeurs"]["26_graphique_2"].items():
        annee = int(annee)
        seule = minimum.plafond(annee)[0]
        if annee in restants:
            assert not au_centime(seule, ligne["seule"]["valeur"]), annee
            assert (ligne["seule"]["valeur"], round(seule / 12, 2)) == restants.pop(annee), annee
        else:
            assert au_centime(seule, ligne["seule"]["valeur"]), (annee, seule)
        assert au_centime(minimum.plafond_couple(annee)[0], ligne["couple"]["valeur"]), annee
    assert not restants
    lecture = " ".join(regles["valeurs"]["26_graphique_2_lecture"]["valeur"].split())
    assert "Fin 2025, pour un couple, le montant du minimum vieillesse est de 1 620 euros" in lecture
    assert round(minimum.plafond_couple(2026)[0] / 12, 2) == 1620.18


def test_chaque_fiche_de_l_etape_5_nomme_ses_confrontations():
    """Au suivi, chaque fiche de l'étape 5 est confrontée, et nomme les tests
    de ce module qui la confrontent ; chacun existe."""
    suivi = yaml.safe_load(SUIVI.read_text(encoding="utf-8"))["fiches"]
    etape_5 = {numero: ligne for numero, ligne in suivi.items() if ligne.get("etape") == 5}
    assert sorted(etape_5) == ["02", "14", "24", "26"]
    module = sys.modules[__name__]
    for numero, ligne in etape_5.items():
        assert ligne["statut"] == "confronte", numero
        assert len(" ".join(str(ligne["confrontation"]).split())) > 40, numero
        for nom in ligne["confronte_par"]:
            assert nom.startswith("test_") and callable(getattr(module, nom, None)), (numero, nom)


def test_les_fiches_15_16_et_27_nomment_leurs_confrontations():
    """Au suivi, les fiches 16 (tableaux 1 et 2, encadré 2, graphique 3 et
    compléments du graphique 3 et du tableau 2), 27 (tableau 1, graphique 1,
    dépenses, nouveaux allocataires) et 15 (graphiques 2 et 7, en plus des
    graphiques 5 et 6) sont confrontées au dépôt, et nomment les tests de ce
    module qui les confrontent ; chacun existe. Il ne leur reste rien pour la
    clôture (étape 7), sauf à la fiche 27 le jeu du portail de la DREES, que
    le nuage ne joint pas."""
    suivi = yaml.safe_load(SUIVI.read_text(encoding="utf-8"))["fiches"]
    module = sys.modules[__name__]
    nouveaux = {
        "15": {"test_l_age_conjoncturel_de_la_grille_est_celui_de_ses_cas_types_au_premier_age_ou_leur_cohorte_est_retraitee",
               "test_la_duree_de_retraite_du_depot_est_celle_de_la_drees_a_quelques_dixiemes_pres_et_la_grille_part_trop_tard"},
        "16": {"test_la_grille_met_chaque_regime_de_2024_a_un_ou_deux_ages_quand_la_source_les_etale",
               "test_le_graphique_3_complementaire_repete_la_sncf_pour_la_cnavpl_et_la_source_dit_4_pour_cent_de_moins_de_60_ans",
               "test_la_grille_part_a_l_age_des_hommes_de_chaque_regime_et_de_sa_seule_femme_et_les_pese_autrement"},
        "27": {"test_les_nouveaux_allocataires_du_minimum_vieillesse_sont_un_flux_que_le_depot_ne_calcule_pas"},
    }
    for numero in ("15", "16", "27"):
        ligne = suivi[numero]
        assert ligne["statut"] == "confronte", numero
        assert len(" ".join(str(ligne["confrontation"]).split())) > 40, numero
        assert ligne["confronte_par"], numero
        for nom in ligne["confronte_par"]:
            assert nom.startswith("test_") and callable(getattr(module, nom, None)), (numero, nom)
        assert nouveaux[numero] <= set(ligne["confronte_par"]), numero
        assert "Restent, pour la clôture" not in ligne["a_tirer"], numero
        assert "Restent, sans confrontation" not in ligne["a_tirer"], numero
