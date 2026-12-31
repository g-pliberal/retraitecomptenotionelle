"""La complémentaire des indépendants dans la grille agrégée (action 197)."""

import csv
import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

from retraite_notionnelle import cout, facteurs_depense
from retraite_notionnelle.castypes import CAS_TYPES, GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees


def _lignes(nom):
    with (RACINE_DONNEES / "reference" / nom).open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def test_la_grille_suit_la_pension_du_rci_apres_sa_creation():
    """Seule la moyenne de 2013 sert au réglage. Comparer les onze suivantes
    à la série EACR, en euros de décembre 2024. Le coût emploie, lui, les
    prix moyens annuels, comme pour les fonctionnaires.

    REMESURÉ LE 31 DÉCEMBRE 2026, chaque génération pesée à ses propres
    effectifs et les durées d'avant l'artisanat réglées sur eux : la série va
    de +0,7 % en 2013 à −1,1 % en 2024, et baisse de 8,0 % quand l'enquête
    baisse de 6,4 %. Les durées sont des années entières : une de moins à la
    génération 1955, et la grille passerait 2,5 % au-dessus en 2024."""
    prix = {int(l["annee"]): float(l["indice"]) for l in _lignes("macro/ipc_decembre.csv")}
    relevees = {int(l["annee"]): float(l["pension"]) * prix[2024] / prix[int(l["annee"])]
                for l in _lignes("regimes/pensions_moyennes.csv")
                if l["caisse"] == "rci_complementaire"}
    params = Parametres()
    pensionnes, population, poids = facteurs_depense.grille_ponderee(params)
    projection = SimulateurDeDonnees(params).pour_la_projection()
    revalorisation = cout.RevalorisationServie(
        projection, min(p.annee_liquidation for p in pensionnes) - cout._DEMI_TRANCHE, cout.HORIZON)
    prix_du_cout = projection.macro.coefficient_prix
    moyennes, decembre = {}, {}
    for annee in range(2013, 2025):
        masses, tetes = cout._masses_regimes(
            pensionnes, population, annee, poids(annee), revalorisation)
        mensuel = masses["rci"] / tetes["rci"] / 12
        moyennes[annee] = mensuel * prix_du_cout(params.annee_euros_constants, 2024)
        courant = mensuel * prix_du_cout(params.annee_euros_constants, annee)
        decembre[annee] = courant * prix[2024] / prix[annee]
    # Même déflateur pour les deux séries, puis convention de la page Coût.
    for serie, tolerance in ((decembre, 0.015), (moyennes, 0.03)):
        evolution = serie[2024] / serie[2013] - 1
        assert evolution == pytest.approx(relevees[2024] / relevees[2013] - 1, abs=0.02), serie
        assert all(abs(m / relevees[a] - 1) < tolerance for a, m in serie.items()), serie


def test_seule_la_projection_prete_un_autre_metier_a_l_artisan():
    individuel = SimulateurDeDonnees(Parametres())
    projection = individuel.pour_la_projection()
    cas = next(c for c in GRILLE_DU_COUT if c.code == "artisan")
    temoin = next(c for c in CAS_TYPES if c.code == "artisan")
    assert temoin.pour_le_portage(projection, 1950)["entree"] is None
    assert cas.pour_le_portage(individuel, 1950)["entree"] is None
    assert cas.pour_le_portage(projection, 1920)["entree"] is None
    # Avant l'obligation de 2004, le commerce ne crée aucun droit au NRIC.
    avant = cas.pour_le_portage(projection, 1945)["entree"]["metiers"]
    assert [m["affiliation"] for m in avant] == ["commercant", "artisan"]
    assert 1945 + avant[1]["age_debut"] <= 2004
    entree = cas.pour_le_portage(projection, 1950)["entree"]
    assert entree is not None
    metiers = entree["metiers"]
    assert [m["affiliation"] for m in metiers] == ["salarie_prive_non_cadre", "artisan"]
    assert 1950 + metiers[1]["age_debut"] > 2004
    assert metiers[0]["age_debut"] == cas.age_debut < metiers[1]["age_debut"] < 60


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_la_pension_de_reference_suit_la_valeur_du_point_catala():
    source = Path(__file__).resolve().parents[1] / "catala" / "rci" / "stock.catala_fr"
    commande = ["catala", "interpret", "--no-stdlib", "-s", "Stock", "-F", "json",
                "--input", json.dumps(dict(pension_centimes=13140, point_initial=1177,
                                           point_servi=1327)), str(source)]
    sortie = json.loads(subprocess.check_output(commande))
    assert Fraction(sortie["points"]) == Fraction(13140 * 120, 1177)
    assert Fraction(sortie["mensuel_centimes"]) == Fraction(13140 * 1327, 1177)


def test_le_reglage_minimise_le_pire_ecart_et_impose_un_delai_croissant(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from calibrer_rci import optimiser

    # Six générations. Les deux premières auraient séparément intérêt
    # à retenir deux puis zéro ans. Le délai ne peut pas décroître.
    ecarts = {2013: {1935: (6, 2, 0)}, 2014: {1940: (0, 3, 5)}}
    profil, pire = optimiser(ecarts)
    assert profil == (1, 1, 1, 1, 1, 1)
    assert pire == 3
