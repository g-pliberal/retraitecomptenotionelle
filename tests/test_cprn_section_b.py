"""La section B de la complémentaire des notaires, recoupée à ses sources.

Préparé le 24 novembre 2026 hors du dépôt (fichiers du projet,
``architecture/cprn-complementaire/``). À l'intégration, ce fichier va dans
``tests/`` et ses données sous ``data/reference/`` : lancé avant qu'elles y
soient, il échoue faute d'elles, ce qui est son rouge ; il passe quand elles y
sont. Chaque valeur attendue vient d'un texte ou d'une publication de la
caisse, jamais de ce que rend le moteur :

- le décret n° 49-578, article 2 (classes, points et multiples), et son
  annexe 1 depuis le 1er juillet 2026 (coefficients d'âge) ;
- les décrets annuels (montant de la classe 1) ;
- l'IGAS, rapport n° 2012-110P, tableau 4 (coût d'acquisition du point B de
  2004 à 2012) ;
- les rapports d'activité de la caisse (coût d'acquisition et valeur de
  service du point B depuis 2015), sa plaquette et sa page des cotisations
  de 2026.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

import pytest
import yaml

ICI = Path(__file__).resolve().parent
DEPOT = Path(os.environ.get("DEPOT_RETRAITE", ICI.parent))


def _chemin(dans_le_depot: str, prepare: str) -> Path:
    """Le fichier dans le dépôt une fois intégré, sinon celui de la
    préparation, à côté de ce test."""
    for chemin in (DEPOT / dans_le_depot, ICI / prepare):
        if chemin.exists():
            return chemin
    pytest.fail(f"{dans_le_depot} manque : la section B n'est pas encore dans le dépôt")


def _csv(chemin: Path) -> list[dict]:
    lignes = [l for l in chemin.read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
    return list(csv.DictReader(lignes))


@pytest.fixture(scope="module")
def fiche() -> dict:
    chemin = _chemin("data/reference/regles/cprn_section_b_classes.yaml", "cprn_section_b_classes.yaml")
    return yaml.safe_load(chemin.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def parametres() -> dict[int, dict]:
    chemin = _chemin("data/reference/regimes/cprn_section_b_parametres.csv", "cprn_section_b_parametres.csv")
    return {int(l["annee"]): l for l in _csv(chemin)}


@pytest.fixture(scope="module")
def coefficients() -> dict[str, dict[int, float]]:
    chemin = _chemin("data/reference/legislation/cprn_coefficients_d_age_par_version.csv",
                     "cprn_coefficients_d_age_par_version.csv")
    tables: dict[str, dict[int, float]] = {}
    for l in _csv(chemin):
        tables.setdefault(l["version"], {})[int(l["age"])] = float(l["coefficient"])
    return tables


def _version(fiche: dict, nom: str) -> dict:
    (version,) = [v for v in fiche["versions"] if v["id"] == nom]
    return version


# --- Les classes, au texte -------------------------------------------------

@pytest.mark.parametrize("version, points", [
    # Fac-similés du Journal officiel, lus le 29 novembre 2026 : « une des cinq classes […]
    # Classe de base […] cinq points […] Classe n° 4 […] quarante points » (19 avril 1962) ;
    # « une des six classes […] Classe n° 6 […] soixante points » (20 juin 1971) ; « une des
    # sept classes […] Classe n° 8 […] quatre-vingts points » (5 avril 1977).
    ("decret_de_1962", [5, 10, 20, 30, 40]),
    ("decret_de_1971", [5, 10, 20, 30, 40, 60]),
    ("decret_de_1977", [5, 10, 20, 30, 40, 60, 80]),
    # « Classe de base : […] cinq points » ; « Classe n° 1 : […] dix points » (1983) ;
    # « La classe 0 ouvre droit annuellement à 5 points » (2001, 2005).
    ("decret_de_1983", [5, 10, 20, 30, 40, 60, 80]),
    ("decret_de_2001", [5, 10, 20, 30, 40, 60, 80]),
    # « La classe 1 ouvre droit annuellement à 10 points de retraite. […] La
    # classe 8 ouvre droit annuellement à 80 points de retraite. » (2014, 2026)
    ("decret_de_2013", [10, 20, 30, 40, 50, 60, 70, 80]),
    ("decret_de_2026", [10, 20, 30, 40, 50, 60, 70, 80]),
])
def test_chaque_classe_ouvre_les_points_que_le_texte_lui_donne(fiche, version, points):
    contenu = _version(fiche, version)["contenu"]["parametres"]
    assert contenu["points_par_classe"] == points
    # Le montant de chaque classe est celui de la classe 1 au prorata des points :
    # « respectivement égaux à 2,3,4,5,6,7 et 8 fois » (2014), « la moitié dudit
    # salaire » pour la classe de base (1983).
    assert [10 * m for m in contenu["multiples_de_la_classe_1"]] == points


def test_faute_de_choix_le_notaire_est_en_classe_de_base_jusqu_en_1983(fiche):
    """« rangé d'office dans la classe de base » (décret n° 62-502, JO du 19 avril
    1962, que les décrets de 1971 et de 1977 ne touchent pas) ; le décret n° 83-519
    (JO du 26 juin 1983) en fait la classe n° 1."""
    for nom in ("decret_de_1962", "decret_de_1971", "decret_de_1977"):
        assert _version(fiche, nom)["contenu"]["parametres"]["classe_d_office"] == 0


def test_faute_de_choix_le_notaire_est_en_classe_1(fiche):
    """« rangé d'office dans la classe n° 1 » (1983 à 2013) ; « inscrits en
    classe 1 sauf choix » les six premières années depuis 2014."""
    for nom in ("decret_de_1983", "decret_de_2001"):
        assert _version(fiche, nom)["contenu"]["parametres"]["classe_d_office"] == 1
    for nom in ("decret_de_2013", "decret_de_2026"):
        parametres = _version(fiche, nom)["contenu"]["parametres"]
        assert (parametres["classe_des_premieres_annees"],
                parametres["annees_apres_le_premier_serment"]) == (1, 6)


def test_avant_1962_il_n_y_a_pas_de_section_b(fiche):
    assert _version(fiche, "sans_section_b")["contenu"]["parametres"]["points_par_classe"] == []


# --- Les montants et le prix du point --------------------------------------

def test_le_prix_du_point_b_est_le_dixieme_de_la_classe_1(parametres):
    """La classe 1 ouvre dix points : son montant est dix fois le coût
    d'acquisition du point B, partout où l'un et l'autre sont publiés —
    l'IGAS de 2004 à 2012 (142,72 € à 194,44 €), la caisse depuis 2015."""
    publies = {a: l for a, l in parametres.items() if not l["source_cout"].startswith("dixième")}
    assert set(publies) == {2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012,
                            2015, 2016, 2017, 2018, 2019, 2022, 2023, 2025, 2026}
    for annee, ligne in publies.items():
        assert float(ligne["cout_acquisition_b"]) == pytest.approx(
            float(ligne["montant_classe_1"]) / 10, abs=0.005), annee


@pytest.mark.parametrize("annee, montant", [
    (2002, 1298.90), (2012, 1944.40), (2014, 2060.40), (2018, 2190.00),
    (2019, 2270.00), (2025, 2758.10), (2026, 2791.20)])
def test_le_montant_de_la_classe_1_est_celui_du_decret(parametres, annee, montant):
    """Décrets n° 2002-1525 (« Section B classe 1 : 1 298,90 EUR »), 2012-478,
    2014-1639, 2018-1033 et 2019-1484 (qui remplacent les montants de 2018 et
    2019 du n° 2017-730 et du n° 2018-1033), 2025-1076 ; 2026, la caisse."""
    assert float(parametres[annee]["montant_classe_1"]) == montant


@pytest.mark.exterieure("CPRN, page « Mes cotisations », 2026")
def test_les_huit_classes_de_2026_sont_celles_que_la_caisse_appelle(fiche, parametres):
    """La page « Mes cotisations » de la caisse, 2026 : « 1 2 791,20 € 10 » …
    « 8 22 329,60 € 80 », hors coefficient d'âge."""
    publiees = [2791.20, 5582.40, 8373.60, 11164.80, 13956.00, 16747.20, 19538.40, 22329.60]
    classe_1 = float(parametres[2026]["montant_classe_1"])
    multiples = _version(fiche, "decret_de_2026")["contenu"]["parametres"]["multiples_de_la_classe_1"]
    assert [round(m * classe_1, 2) for m in multiples] == publiees


@pytest.mark.parametrize("annee, un_point", [(2025, 317.18), (2026, 320.99)])
def test_le_point_du_notaire_assermente_depuis_2014_coute_115_pour_cent(fiche, parametres,
                                                                        annee, un_point):
    """Rapports d'activité 2024 et 2025 : « 1 point = 317,18 € » et « 1 point
    = 320,99 € pour un notaire dont le coefficient d'âge est de 1,15 » ;
    plaquette 2026 : « en classe 1 […] 3 209,88 € par an, avec un coefficient
    d'âge de 1,15 »."""
    coefficient = _version(fiche, "decret_de_2026")["contenu"]["parametres"][
        "coefficient_des_assermentes_depuis_2014"]
    cout = float(parametres[annee]["cout_acquisition_b"])
    assert round(cout * coefficient, 2) == un_point
    if annee == 2026:
        assert round(10 * cout * coefficient, 2) == 3209.88


# --- La valeur de service ----------------------------------------------------

def test_la_valeur_de_service_suit_les_hausses_que_la_caisse_publie(parametres):
    """2024 : + 3 % sur 16,88 € (rapport 2023) ; 2025 : + 1,2 %, « 17,5950 € »
    (rapport 2024) ; 2026 : + 1,0 %, « 17,7710 € » (rapport 2025)."""
    from decimal import ROUND_HALF_UP, Decimal

    def au_dix_millieme(x: Decimal) -> Decimal:
        # La caisse publie la valeur à quatre décimales.
        return x.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    valeur = {a: Decimal(l["valeur_service_b"]) for a, l in parametres.items() if l["valeur_service_b"]}
    assert valeur[2024] == au_dix_millieme(Decimal("16.88") * Decimal("1.03"))
    assert valeur[2024] == au_dix_millieme(Decimal("17.5950") / Decimal("1.012"))
    assert valeur[2026] == au_dix_millieme(valeur[2025] * Decimal("1.010"))


def test_les_annees_sans_valeur_ecrite_se_lisent_sur_la_courbe_de_la_caisse(parametres):
    """2013 et 2014 ne sont écrites nulle part, mais la courbe « Évolution
    relative des valeurs de point par rapport à l'inflation » du rapport 2023
    (p. 17) les trace, en hausse depuis 2006 : + 9,4 et + 10,5 %, à un dixième
    de point près. Elles n'ont que le niveau `estimee`. Aucune hausse n'est
    négative : la caisse n'a jamais baissé le point B."""
    valeur = {a: float(l["valeur_service_b"]) for a, l in parametres.items()
              if l["valeur_service_b"]}
    assert sorted(valeur) == list(range(2004, 2027))
    for annee, hausse in ((2013, 9.4), (2014, 10.5)):
        assert 100 * (valeur[annee] / valeur[2006] - 1) == pytest.approx(hausse, abs=0.1), annee
        assert parametres[annee]["fiabilite_valeur"] == "estimee"
    assert all(valeur[a] <= valeur[a + 1] for a in range(2004, 2026))


def test_la_lettre_de_la_caisse_donne_2020_et_2021(parametres):
    """« Section B : 16,281 € (+ 0,40 %) » pour 2021 (Fil d'info n° 10, octobre
    2020, p. 2), et « + 1,35 % » pour 2020 (n° 8, janvier 2020, p. 4), sur les
    16,00 € de 2019 : 16,216 € des deux côtés."""
    valeur = {a: float(l["valeur_service_b"]) for a, l in parametres.items()
              if l["valeur_service_b"]}
    assert valeur[2021] == 16.281
    assert round(16.00 * 1.0135, 3) == round(16.281 / 1.0040, 3) == valeur[2020]
    assert [parametres[a]["fiabilite_valeur"] for a in (2020, 2021)] == ["haute", "certifiee"]


def test_une_annee_en_classe_1_vaut_dix_points_de_pension(parametres):
    """L'exemple 1 de la préparation : six premières années en classe 1,
    60 points, servis au point de 2026."""
    assert round(60 * float(parametres[2026]["valeur_service_b"]), 2) == 1066.26


# --- Les coefficients d'âge --------------------------------------------------

def test_les_coefficients_d_age_de_2026_sont_ceux_de_2013(coefficients):
    """L'annexe 1 du décret (2026) reprend le tableau des statuts de 2013 :
    « 25 ans 1,000 », « 34 ans 1,013 », « 65 ans 1,681 », « 95 ans et au-delà
    0,519 »."""
    assert coefficients["decret_de_2026"] == coefficients["decret_de_2013"]
    table = coefficients["decret_de_2026"]
    assert sorted(table) == list(range(25, 96))
    assert (table[25], table[33], table[34], table[65], table[95]) == (1.0, 1.0, 1.013, 1.681, 0.519)
    assert max(table, key=table.get) == 65


# --- Le moteur sert la section B (action 191, 5 décembre 2026) ---------------
#
# Le régime `cprn_section_b` porte la section B à côté de la section C
# (`cprn_complementaire`) : la classe que le texte donne faute de choix — la
# classe de base (5 points) pour le notaire entré avant le 26 juin 1983, qui y
# reste jusqu'en 2013 (lecture de la fiche, question ouverte), la classe 1
# (10 points) pour les autres, et, depuis 2014, la classe 1, la plus basse des
# huit, que la classe des produits ne remplace pas faute de bornes publiées.
# Chaque montant attendu est posé à la main : les points × la valeur de
# service du point B au 1er janvier 2026, 17,7710 € (rapport d'activité 2025).

def _section_b(naissance: int, debut: float, liquidation: float):
    from facade import Carriere, Simulateur
    from retraite_notionnelle.types_du_pont.carriere import Metier

    simulateur = Simulateur()
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="notaire", age_debut=debut, niveau_salaire=1.5)],
        age_liquidation=liquidation, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.liquidation_ouverte
    return {p.regime: p for p in resultat.pensions_par_regime}


@pytest.mark.parametrize("debut, points", [
    # Assermenté le 1er janvier 2014, à 55 ans : 2014 à 2025, douze ans en
    # classe 1 (exemple 1 de la fiche) ; ses six premières années, 60 points.
    (55.0, 12 * 10),
    # Assermenté en 1983, à 24 ans, sans option : la classe 1 d'office
    # (décret n° 83-519), de 1983 à 2025, 43 ans.
    (24.0, 43 * 10),
    # Assermenté en 1981, à 22 ans, sans option : la classe de base d'office
    # (décret n° 62-502), 5 points, jusqu'en 2013, puis la classe 1.
    (22.0, 33 * 5 + 12 * 10),
])
def test_le_notaire_recoit_la_pension_de_ses_points_b(debut, points):
    """Né en janvier 1959, parti à 67 ans, l'âge du taux plein de la caisse
    depuis 2024, au 1er février 2026 : ses points B × 17,7710 €. Janvier 2026,
    exercé avant le départ, ouvre le douzième des dix points de la classe 1,
    comme toute année incomplète. Né le 1er janvier — la présomption que la
    garde décale (``tests/conftest.py``) —, il part au 1er janvier 2026, sans
    ce douzième."""
    from retraite_notionnelle.noyau import vocabulaire

    le_premier = vocabulaire.presomptions()["jour_de_naissance"]["valeur"] == 1
    mois_de_2026 = 0 if le_premier else 1
    pensions = _section_b(1959, debut, 67.0)
    assert pensions["cprn_section_b"].montant == pytest.approx(
        (points + 10 * mois_de_2026 / 12) * 17.7710, abs=0.005)



# --- La fiche de paie prélève la classe que le compte encaisse -----------------
#
# Jusqu'au 5 décembre 2026, la fiche prenait la première classe de la grille :
# la classe de base au notaire entré depuis 1983, rangé d'office en classe 1
# jusqu'en 2013, et la classe 1 sans ses 115 % à l'assermenté depuis 2014 (le
# débutant de 2026 : 2 791,20 € au lieu de 3 209,88 €). La fiche n'a pas de
# carrière : l'entrée dans le statut, ``annee_entree``, tient lieu du premier
# serment, et, sans elle, l'assuré est un nouvel entrant de l'année.

CAS_DE_LA_FICHE = [
    # Plaquette 2026 : « en classe 1 […] 3 209,88 € par an, avec un coefficient
    # d'âge de 1,15 » — le débutant de l'année, et l'assermenté de 2014.
    (2026, None, 3209.88),
    (2026, 2014, 3209.88),
    # Assermenté en 2010 : la classe 1 du décret de 2026, 2 791,20 €, sans
    # les 115 % des assermentés depuis 2014.
    (2026, 2010, 2791.20),
    # Assermenté en 1990, sans option : la classe 1 d'office (décret n° 83-519),
    # 1 944,40 € en 2012 (décret n° 2012-478) ; entré en 1980, la classe de
    # base, « la moitié dudit salaire » : 972,20 €.
    (2012, 1990, 1944.40),
    (2012, 1980, 972.20),
]


def _section_b_de_la_fiche(annee: int, entree: int | None) -> float:
    from facade import Simulateur
    from retraite_notionnelle import Parametres
    from retraite_notionnelle.remuneration import fiche_depuis_brut

    simulateur = Simulateur()
    fiche = fiche_depuis_brut(Parametres().racine_donnees, simulateur.macro,
                              simulateur.catalogue, simulateur.affiliations,
                              "notaire", annee, 150_000.0, annee_entree=entree)
    (ligne,) = [l for l in fiche.lignes if l.code == "cprn_section_b"]
    return ligne.salarie


@pytest.mark.parametrize("annee, entree, attendu", CAS_DE_LA_FICHE)
def test_la_fiche_du_notaire_preleve_la_classe_du_compte(annee, entree, attendu):
    assert _section_b_de_la_fiche(annee, entree) == pytest.approx(attendu, abs=0.01)


_FICHE_JS = """
import { readFileSync } from "node:fs";
import { CatalogueRegimes, Affiliations } from "./moteur/js/regimes.js";
import { DonneesMacro } from "./moteur/js/macro.js";
import { BaremePrelevements, ficheDepuisBrut } from "./moteur/js/remuneration.js";
const cas = JSON.parse(process.argv[1]);
const paquet = JSON.parse(readFileSync("./moteur/donnees.json", "utf8"));
const bareme = new BaremePrelevements(paquet.prelevements_remuneration);
const macro = new DonneesMacro(paquet);
const catalogue = new CatalogueRegimes(paquet);
const affiliations = new Affiliations(paquet);
process.stdout.write(JSON.stringify(cas.map(([annee, entree]) => ficheDepuisBrut(
  bareme, macro, catalogue, affiliations, "notaire", annee, 150000, 0, null, entree)
  .lignes.find((l) => l.code === "cprn_section_b").salarie)));
"""


def test_la_fiche_du_site_preleve_la_meme_classe():
    import json
    import shutil
    import subprocess

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", _FICHE_JS,
         json.dumps([[a, e] for a, e, _ in CAS_DE_LA_FICHE])],
        cwd=DEPOT, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr
    for (annee, entree, attendu), obtenu in zip(CAS_DE_LA_FICHE, json.loads(execution.stdout)):
        assert obtenu == pytest.approx(attendu, abs=0.01), (annee, entree)
