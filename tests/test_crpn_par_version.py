"""Le droit de la caisse de retraite du personnel navigant (CRPN), daté dans
les versions de ses fiches (note de décision 0009).

Les tables que les textes écrivent tiennent dans
`legislation/crpn_par_version.csv`, que le récupérateur
(`scripts/fetch/dila_legi_crpn.py`) lit dans l'index LEGI, rédaction par
rédaction, sans fusion : les annuités d'ouverture et les conditions du taux
plein de l'article 26 du décret n° 2011-1500, les coefficients de la première
tranche (R. 426-5 de 2005, article 26, IV, R. 426-16-1-1), les valeurs « a »
et « b » du salaire moyen indexé majoré (R. 426-5 de 2012), les taux d'appel
(R. 426-8, D. 6527-14 et D. 6527-15) et les coefficients de minoration
d'avant cinquante ans (R. 426-18). Les valeurs attendues ici sont recopiées
des textes, lus dans l'index le 24 novembre 2026, et non de ce que rend le
récupérateur ; les versions des fiches se bornent au jour que la disposition
d'application de chaque texte écrit.
"""

from __future__ import annotations

import csv
import importlib.util
from datetime import date
from pathlib import Path

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.chargement import charger_yaml

RACINE = Path(__file__).resolve().parents[1]
REGLES = RACINE_DONNEES / "reference" / "regles"
FICHIER = "legislation/crpn_par_version.csv"
EFFET = "liquidation.date_effet"
SANS_FIN = 2100


def _recuperateur():
    chemin = RACINE / "scripts" / "fetch" / "dila_legi_crpn.py"
    spec = importlib.util.spec_from_file_location("dila_legi_crpn", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _lignes() -> list[dict]:
    with (RACINE_DONNEES / "reference" / FICHIER).open(encoding="utf-8") as flux:
        return list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))


def _table(entree: str, article: str, parametre: str) -> dict[tuple, float]:
    """Les lignes d'un paramètre écrit par une rédaction : (clé, fin) -> valeur."""
    table = {}
    for ligne in _lignes():
        if (ligne["entree_en_vigueur"], ligne["article"], ligne["parametre"]) == (
                entree, article, parametre):
            cle = (float(ligne["cle"]), float(ligne["cle_fin"]))
            assert cle not in table, (entree, article, parametre, cle)
            table[cle] = float(ligne["valeur"])
    return table


def _par_annee(valeurs: dict[int, float], derniere_ouverte: bool = False) -> dict[tuple, float]:
    annees = sorted(valeurs)
    attendu = {(float(a), float(a + 1)): v for a, v in valeurs.items()}
    if derniere_ouverte:
        del attendu[(float(annees[-1]), float(annees[-1] + 1))]
        attendu[(float(annees[-1]), float(SANS_FIN))] = valeurs[annees[-1]]
    return attendu


# --- Les tables, telles que les textes les écrivent --------------------------

def test_les_annuites_d_ouverture_montent_de_seize_a_dix_neuf_et_demie():
    """Décret n° 2011-1500, article 26, I : « 1° Du 1er janvier 2012 au 31
    décembre 2012, à 16 annuités ; [...] 8° Du 1er janvier 2019 au 31 décembre
    2019, à 19,5 annuités »."""
    attendu = _par_annee({2012: 16, 2013: 16.5, 2014: 17, 2015: 17.5, 2016: 18,
                          2017: 18.5, 2018: 19, 2019: 19.5})
    assert _table("2012-01-01", "D2011-1500-26-I", "annuites_ouverture") == attendu
    assert _table("2022-01-01", "D2011-1500-26-I", "annuites_ouverture") == attendu


def test_la_majoration_commence_aux_annuites_d_ouverture_de_l_annee_d_effet():
    """R. 426-16-1 (2012) ouvre la majoration à « l'âge auquel l'affilié aura atteint
    le nombre d'annuités nécessaires pour l'ouverture du droit », que l'article 26, I,
    du décret n° 2011-1500 fixe à seize en 2012, puis dix-neuf et demie en 2019 :
    de 2012 à 2023, la fiche lit ce nombre dans la table, comme celle de l'ouverture."""
    for version in charger_yaml(REGLES / "crpn_majoration_temporaire.yaml")["versions"]:
        if version["id"] not in ("age_du_taux_plein_de_2012", "taux_unique_de_2018"):
            continue
        lignes = version["contenu"]["table"]["lignes"]
        assert "D2011-1500-26-I" in lignes["article"], version["id"]
        assert "annuites_ouverture" in lignes["parametre"], version["id"]
    assert _table("2012-01-01", "D2011-1500-26-I", "annuites_ouverture")[(2012, 2013)] == 16


def test_les_conditions_du_taux_plein_montent_de_2012_a_2020():
    """Article 26, II : « à cinquante ans et 6 mois et 26 annuités » en 2012,
    « à cinquante-quatre ans et 6 mois et 30 annuités » en 2020 ; la somme de
    l'âge et des annuités, de 76 à 80."""
    annees = range(2012, 2021)
    ages = dict(zip(annees, (50.5, 51, 51.5, 52, 52.5, 53, 53.5, 54, 54.5)))
    annuites = dict(zip(annees, (26, 26.5, 27, 27.5, 28, 28.5, 29, 29.5, 30)))
    sommes = dict(zip(annees, (76, 76.5, 77, 77.5, 78, 78.5, 79, 79.5, 80)))
    for entree in ("2012-01-01", "2022-01-01"):
        assert _table(entree, "D2011-1500-26-II", "age_taux_plein") == _par_annee(ages)
        assert _table(entree, "D2011-1500-26-II", "annuites_taux_plein") == _par_annee(annuites)
        assert _table(entree, "D2011-1500-26-II", "somme_taux_plein") == _par_annee(sommes)


def test_les_annuites_du_taux_plein_a_cinquante_cinq_ans():
    """Article 26, III. La rédaction de 2012 les écrivait par année d'effet,
    de 26 en 2022 à 29 en 2025 ; celle du décret n° 2021-1637, « applicable
    aux pensions prenant effet à compter du 1er janvier 2022 », par
    génération : « 21 annuités pour les personnes nées jusqu'au 31 décembre
    1962 ; [...] 29 annuités pour les personnes nées en 1970 »."""
    assert _table("2012-01-01", "D2011-1500-26-III", "annuites_taux_plein_a_55_ans") == (
        _par_annee({2022: 26, 2023: 27, 2024: 28, 2025: 29}))
    attendu = {(1900.0, 1963.0): 21}
    attendu.update({(float(g), float(g + 1)): 22 + g - 1963 for g in range(1963, 1971)})
    assert _table("2022-01-01", "D2011-1500-26-III", "annuites_taux_plein_a_55_ans") == attendu


def test_la_limite_de_la_premiere_tranche_se_compte_en_plafonds():
    """R. 426-5 de 2005 : « 2,6 fois le plafond [...] pour l'exercice 2005 ;
    2,9 [...] 2006, 3,2 [...] 2007, 3,5 fois le plafond à partir de
    l'exercice 2008 », la seconde à « huit fois le plafond » ; article 26,
    IV : de 3,55 en 2012 à 3,95 en 2020 ; R. 426-16-1-1, puis R. 6527-44 :
    « quatre fois » et « huit fois »."""
    assert _table("2005-01-01", "R426-5", "coefficient_premiere_tranche") == _par_annee(
        {2005: 2.6, 2006: 2.9, 2007: 3.2, 2008: 3.5}, derniere_ouverte=True)
    assert _table("2005-01-01", "R426-5", "coefficient_deuxieme_tranche") == {
        (2005.0, float(SANS_FIN)): 8}
    quatre_ix = _par_annee({2012 + i: round(3.55 + 0.05 * i, 2) for i in range(9)})
    assert _table("2012-01-01", "D2011-1500-26-IV", "coefficient_premiere_tranche") == quatre_ix
    assert _table("2022-01-01", "D2011-1500-26-IV", "coefficient_premiere_tranche") == quatre_ix
    for entree, article, debut in (("2012-01-01", "R426-16-1-1", 2012),
                                   ("2023-11-01", "R6527-44", 2023)):
        assert _table(entree, article, "coefficient_premiere_tranche") == {
            (float(debut), float(SANS_FIN)): 4}
        assert _table(entree, article, "coefficient_deuxieme_tranche") == {
            (float(debut), float(SANS_FIN)): 8}


def test_les_valeurs_a_et_b_du_salaire_moyen_indexe_majore():
    """R. 426-5, d : « a » plafonné à 9 360 jours pour les pensions prenant
    effet en 2012, puis 360 de plus chaque année jusqu'à 14 400 en 2026 ;
    « b », de 0,002 en 2012 à 0,018 en 2020, puis 0,02 « À COMPTER de
    2021 ». R. 6527-41 recopie « b » ; les valeurs de « a » de R. 6527-40 sont
    dans un tableau annexé que l'index ne porte pas."""
    a = _par_annee({2012 + i: 9360 + 360 * i for i in range(15)})
    b = _par_annee({2012 + i: round(0.002 * (i + 1), 3) for i in range(10)},
                   derniere_ouverte=True)
    for entree in ("2012-01-01", "2021-01-01"):
        assert _table(entree, "R426-5", "plafond_a_jours") == a
        assert _table(entree, "R426-5", "coefficient_b") == b
    assert _table("2023-11-01", "R6527-41", "coefficient_b") == b
    assert _table("2023-11-01", "R6527-40", "plafond_a_jours") == {}


def test_les_taux_d_appel_ecrits_par_les_textes():
    """R. 426-8 de 2012 : « 1° 101 % pour l'exercice 2012 ; [...] 5° 105 % à
    compter de l'exercice 2016 », sans dépasser 110 % ; sa rédaction de 2021
    (« applicables à compter du 1er janvier 2021 ») borne le mécanisme à
    l'exercice 2023 et fixe 111 % « A compter de l'exercice 2024 » ; D.
    6527-14 et D. 6527-15 se partagent ces deux phrases."""
    croissance = {(2012.0, 2013.0): 1.01, (2013.0, 2014.0): 1.02, (2014.0, 2015.0): 1.03,
                  (2015.0, 2016.0): 1.04}
    assert _table("2012-01-01", "R426-8", "taux_d_appel") == {
        **croissance, (2016.0, float(SANS_FIN)): 1.05}
    assert _table("2012-01-01", "R426-8", "taux_d_appel_maximum") == {
        (2016.0, float(SANS_FIN)): 1.10}
    assert _table("2021-01-01", "R426-8", "taux_d_appel") == {
        **croissance, (2016.0, 2024.0): 1.05, (2024.0, float(SANS_FIN)): 1.11}
    assert _table("2021-01-01", "R426-8", "taux_d_appel_maximum") == {(2016.0, 2024.0): 1.10}
    assert _table("2023-11-22", "D6527-14", "taux_d_appel") == {
        **croissance, (2016.0, float(SANS_FIN)): 1.05}
    assert _table("2023-11-22", "D6527-15", "taux_d_appel") == {
        (2024.0, float(SANS_FIN)): 1.11}
    assert _table("2023-11-22", "D6527-15", "taux_d_appel_maximum") == {(2016.0, 2024.0): 1.10}


def test_les_coefficients_de_minoration_d_avant_cinquante_ans():
    """R. 426-18 : « 45 ans / 0,65 46 ans / 0,73 47 ans / 0,81 48 ans / 0,88
    49 ans / 0,95 », dans ses deux rédactions."""
    attendu = {(45.0, 46.0): 0.65, (46.0, 47.0): 0.73, (47.0, 48.0): 0.81,
               (48.0, 49.0): 0.88, (49.0, 50.0): 0.95}
    assert _table("1984-07-01", "R426-18", "coefficient_minoration") == attendu
    assert _table("1995-07-01", "R426-18", "coefficient_minoration") == attendu


# --- Le récupérateur ---------------------------------------------------------

def test_la_date_d_effet_est_celle_que_la_disposition_d_application_ecrit():
    module = _recuperateur()
    assert module.date_d_effet("2021-12-16", (
        "Conformément à l'article 3 du décret n° 2021-1637 du 13 décembre 2021, ces "
        "dispositions sont applicables aux pensions prenant effet à compter du 1er janvier "
        "2022. I. ― Par dérogation")) == "2022-01-01"
    assert module.date_d_effet("2021-05-13", (
        "Conformément au II de l'article 6 du décret n° 2021-570 du 10 mai 202, ces "
        "dispositions sont applicables à compter du 1er janvier 2021. a) Salaire brut")) == (
        "2021-01-01")
    assert module.date_d_effet("2012-01-01", "Les cotisations prévues aux articles") == (
        "2012-01-01")


def test_le_recuperateur_lit_les_tables_dans_le_texte_meme():
    module = _recuperateur()
    assert module.annees_et_valeurs(
        "1° Du 1er janvier 2012 au 31 décembre 2012, à 16 annuités ; 2° Du 1er janvier "
        "2013 au 31 décembre 2013, à 16,5 annuités.") == [(2012, 2013, 16.0), (2013, 2014, 16.5)]
    assert module.age_en_lettres("cinquante et un ans et 6 mois") == 51.5
    assert module.age_en_lettres("cinquante-quatre ans") == 54.0
    assert module.taux_par_exercice(
        "1° 101 % pour l'exercice 2012 ; 2° 105 % à compter de l'exercice 2016. A compter "
        "de l'exercice 2024, le taux d'appel est fixé à 111 %.") == [
        (2012, 2013, 1.01), (2016, 2024, 1.05), (2024, SANS_FIN, 1.11)]


def test_le_fichier_est_celui_que_le_recuperateur_ecrit():
    """Aucune ligne ne se saisit à la main : le récupérateur, relancé sur
    l'index du dépôt, réécrit les mêmes lignes."""
    module = _recuperateur()
    if not module.INDEX.exists():
        pytest.skip("index LEGI absent : `python scripts/fetch/dila_index.py legi --recuperer`")
    relues = [{k: str(v) for k, v in ligne.items()} for ligne in module.lignes(module.INDEX)]
    assert relues == _lignes()


# --- Les versions des fiches -------------------------------------------------

#: Les versions de chaque fiche, et leurs bornes au jour, sur la date qui
#: décide de la fiche.
VERSIONS = {
    "crpn_pension_des_navigants": (EFFET, [
        ("avant_le_code_de_1984", None, "1984-07-01"),
        ("vingt_cinq_annuites", "1984-07-01", "1990-07-01"),
        ("indice_de_revalorisation_de_1990", "1990-07-01", "1995-07-01"),
        ("valeur_n_du_fonds", "1995-07-01", "2005-01-01"),
        ("tranches_en_plafonds_de_2005", "2005-01-01", "2012-01-01"),
        ("salaire_moyen_majore", "2012-01-01", "2021-01-01"),
        ("salaire_brut_reconstitue", "2021-01-01", "2027-01-01"),
        ("jours_cotises_2027", "2027-01-01", None)]),
    "decote_crpn": (EFFET, [
        ("avant_le_code_de_1984", None, "1984-07-01"),
        ("minoration_de_1984", "1984-07-01", "1995-07-01"),
        ("minoration_et_anticipation_de_1995", "1995-07-01", "2012-01-01"),
        ("decote_age_et_duree", "2012-01-01", "2022-01-01"),
        ("trente_annuites_duree_seule", "2022-01-01", None)]),
    "crpn_ouverture_du_droit": (EFFET, [
        ("avant_le_code_de_1984", None, "1984-07-01"),
        ("cinquante_ans_de_1984", "1984-07-01", "1995-07-01"),
        ("valeur_n_de_1995", "1995-07-01", "2012-01-01"),
        ("vingt_annuites_de_2012", "2012-01-01", None)]),
    "crpn_cotisation": ("revenu.annee", [
        ("avant_le_code_de_1967", None, "1967-04-09"),
        ("six_et_douze_pour_cent", "1967-04-09", "1984-07-01"),
        ("appel_des_quatre_cinquiemes_de_1984", "1984-07-01", "1995-07-01"),
        ("appel_selon_n_de_1995", "1995-07-01", "2005-01-01"),
        ("appel_selon_n_de_2005", "2005-01-01", "2012-01-01"),
        ("appel_croissant_de_2012", "2012-01-01", "2016-01-01"),
        ("appel_selon_le_fonds_de_2016", "2016-01-01", "2024-01-01"),
        ("cent_onze_pour_cent_de_2024", "2024-01-01", None)]),
    "crpn_majoration_temporaire": (EFFET, [
        ("avant_le_code_de_1984", None, "1984-07-01"),
        ("un_pour_cent_du_plafond_de_1984", "1984-07-01", "1995-07-01"),
        ("limite_de_la_deuxieme_tranche_de_1995", "1995-07-01", "2005-01-01"),
        ("plafond_mensuel_de_2005", "2005-01-01", "2012-01-01"),
        ("age_du_taux_plein_de_2012", "2012-01-01", "2018-05-07"),
        ("taux_unique_de_2018", "2018-05-07", "2023-11-22"),
        ("doublement_de_2023", "2023-11-22", None)]),
    "crpn_bonification_enfants": (EFFET, [
        ("avant_le_code_de_1984", None, "1984-07-01"),
        ("part_de_la_premiere_tranche_de_1984", "1984-07-01", "2005-01-01"),
        ("plafond_mensuel_de_2005", "2005-01-01", "2013-01-02"),
        ("enfants_eleves_de_2013", "2013-01-02", None)]),
    "crpn_talon": (EFFET, [
        ("sans_minimum", None, "2012-01-01"),
        ("deux_pour_cent_du_plafond", "2012-01-01", "2019-01-01"),
        ("sept_cent_quatre_vingt_quinze_euros", "2019-01-01", None)]),
}


def _jour(borne) -> str | None:
    return None if borne is None else str(borne)


@pytest.mark.parametrize("nom", sorted(VERSIONS))
def test_chaque_fiche_a_ses_versions_bornees_au_jour(nom):
    fiche = charger_yaml(REGLES / f"{nom}.yaml")
    axe, attendues = VERSIONS[nom]
    assert fiche["dates_qui_decident"] == [axe]
    assert [(v["id"], _jour(v["bornes"][axe][0]), _jour(v["bornes"][axe][1]))
            for v in fiche["versions"]] == attendues
    assert {"crpnpac", "crpnpac_tranche_2"} <= set(fiche["regimes"])


@pytest.mark.parametrize("nom", sorted(VERSIONS))
def test_chaque_version_lue_garde_la_trace_de_sa_lecture(nom):
    """Chaque texte d'une version lue porte son identifiant ou sa référence, sa
    citation et le jour de sa lecture ; une version supposée dit son
    hypothèse ; une version sans exemple dit ce qui a été cherché."""
    for version in charger_yaml(REGLES / f"{nom}.yaml")["versions"]:
        if version.get("statut", "lue") == "lue":
            assert version["textes"], (nom, version["id"])
            for texte in version["textes"]:
                assert texte.get("id") or texte.get("reference"), (nom, version["id"])
                assert texte.get("citation") and texte.get("lu_le"), (nom, version["id"], texte)
        else:
            assert version.get("hypothese") and version.get("fiabilite"), (nom, version["id"])
        if version["exemples"] == "aucun trouvé":
            assert version.get("exemples_cherches"), (nom, version["id"])


@pytest.mark.parametrize("nom", sorted(VERSIONS))
def test_chaque_table_designee_a_ses_lignes(nom):
    lignes = _lignes()
    for version in charger_yaml(REGLES / f"{nom}.yaml")["versions"]:
        table = version["contenu"].get("table")
        if table is None:
            continue
        assert table["fichier"] == FICHIER, (nom, version["id"])
        assert (table["cle"], table["valeur"]) == ("cle", "valeur")
        designees = [l for l in lignes
                     if all(str(l[col]) in [str(v) for v in valeurs]
                            for col, valeurs in table["lignes"].items())]
        assert designees, (nom, version["id"], table["lignes"])
        parametres = set(table["lignes"].get("parametre") or [])
        assert parametres <= {l["parametre"] for l in designees}, (nom, version["id"])


@pytest.mark.exterieure("CRPN, page « La décote », octobre 2026")
def test_les_exemples_de_la_caisse_se_lisent_dans_la_table():
    """La caisse, page « La décote » (mise à jour d'octobre 2026) : « Un
    affilié est né en 1967 et fait liquider sa pension au 1er avril 2027. Sa
    durée CRPN est de 22 annuités. Calcul de la décote : [ 26 – 22 ] x 5% =
    20% » ; né en 1972, 21 annuités : « [ 30 – 21 ] x 5% = 45% ». Les 26
    annuités de la génération 1967 sont celles de l'article 26, III ; les 30
    de la génération 1972, celles de R. 6527-22, que la version porte."""
    par_generation = _table("2022-01-01", "D2011-1500-26-III", "annuites_taux_plein_a_55_ans")
    assert par_generation[(1967.0, 1968.0)] == 26
    assert not any(debut <= 1972 < fin for debut, fin in par_generation)
    version = {v["id"]: v for v in charger_yaml(REGLES / "decote_crpn.yaml")["versions"]}[
        "trente_annuites_duree_seule"]
    parametres = version["contenu"]["parametres"]
    assert parametres["annuites_taux_plein"] == 30
    assert parametres["decote_par_annuite_manquante"] == 0.05
    assert round((26 - 22) * parametres["decote_par_annuite_manquante"], 4) == 0.20
    assert round((30 - 21) * parametres["decote_par_annuite_manquante"], 4) == 0.45


def test_les_montants_de_la_caisse_pour_2026_se_lisent_dans_les_fiches():
    """Barèmes 2026 de la caisse : plafond mensuel 4 005 € ; « Bonification :
    montant mensuel brut pour 9 000 jours 120,15 € » ; « Majoration : montant
    mensuel brut pour 9 000 jours 801 € » ; « taux de cotisations égal à
    21,30 % (7,668 % part salariale et 13,632 % part patronale) appelé à
    111 % », soit 8,51 % et 15,13 %, arrondis au centième le plus proche."""
    def derniere(nom: str) -> dict:
        return charger_yaml(REGLES / f"{nom}.yaml")["versions"][-1]["contenu"]["parametres"]

    plafond_mensuel, annuites = 4005, 25
    bonification = derniere("crpn_bonification_enfants")
    assert round(plafond_mensuel * bonification["taux_du_plafond_mensuel_par_annuite"]
                 * annuites, 2) == 120.15
    majoration = derniere("crpn_majoration_temporaire")
    assert round(plafond_mensuel * majoration["taux_du_plafond_mensuel_par_annuite"]
                 * annuites, 2) == 801.00
    cotisation = derniere("crpn_cotisation")
    assert (cotisation["taux_salarial"], cotisation["taux_patronal"]) == (0.07668, 0.13632)
    assert cotisation["taux_d_appel"] == 1.11
    assert round(round(cotisation["taux_salarial"] * 1.11 * 100, 2) / 100, 4) == 0.0851
    assert round(round(cotisation["taux_patronal"] * 1.11 * 100, 2) / 100, 4) == 0.1513


def test_les_bornes_des_versions_se_suivent_sans_trou():
    for nom, (axe, _) in VERSIONS.items():
        versions = charger_yaml(REGLES / f"{nom}.yaml")["versions"]
        for avant, apres in zip(versions, versions[1:]):
            assert avant["bornes"][axe][1] == apres["bornes"][axe][0], (nom, apres["id"])
        assert all(isinstance(v["bornes"][axe][0], (date, type(None))) for v in versions), nom
