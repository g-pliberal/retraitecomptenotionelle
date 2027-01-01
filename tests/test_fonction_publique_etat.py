"""Ce que le Service des retraites de l'État sert, lu au texte.

La passe du 24 septembre 2026 sur la fonction publique de l'État (action 89) a
lu les pages du SRE, deux fiches de service-public.gouv.fr et trois
calculettes, puis les articles qu'elles appliquent : L. 14, L. 14 bis et L. 17
du code des pensions, les articles 45 et 53 de la loi n° 2010-1330, le décret
n° 2010-1744, le XXIV de l'article 10 de la loi n° 2023-270 et l'article 13 du
décret n° 2023-435. Ce fichier tient ce qu'elle a corrigé.

**Sous quinze ans de services, le minimum garanti n'est plus un quinzième de
57,5 % par année.** C'est la règle de l'invalidité (L. 17, c). Depuis la loi
du 9 novembre 2010 (article 53, V), toute autre pension reçoit, par année de
services, le montant plein rapporté à la durée qui ouvre le pourcentage
maximum (L. 17, d) : 52/170 de la référence pour treize ans et un sédentaire
né en 1964, là où le modèle en servait 52/60 × 57,5 %, soit 63 % de plus.

**L'âge qui ouvre le minimum sans la durée était trop tardif pour les
générations de la montée en charge.** L'article 3 du décret n° 2010-1744 le
minore de neuf trimestres pour qui atteint l'âge d'ouverture en 2011, puis de
sept, cinq, trois et un.

**De 2004 à 2008, le minimum compte encore des années d'enfants.** Le V de
l'article 66 de la loi n° 2003-775 en garde cinq en 2004, puis quatre, trois, deux et
une : le modèle n'en comptait plus aucune dès 2004.

**L'emploi classé surcote avant l'âge légal de sa génération.** Le D du XXIV de
l'article 10 de la loi du 14 avril 2023 lui donne l'âge anticipé majoré de cinq
années — l'âge minoré majoré de dix pour la super-active —, et soixante-deux
ans aux générations d'avant les marches. Le modèle attendait l'âge légal de
leur génération : un actif né en 1969 surcotait à soixante-quatre ans au lieu
de soixante-deux ans et neuf mois.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
import sqlite3
import subprocess

import pytest

from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, ouvrir


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _calculer(simulateur: Simulateur, metiers: list[Metier], naissance: int,
              liquidation: float, mois: int = 1, sexe: str = "H",
              part_primes: float = 0.15, jour: int | None = None):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, metiers=metiers,
        age_liquidation=liquidation, macro=simulateur.macro,
        mois_naissance=mois, part_primes=part_primes, jour_naissance=jour,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return carriere, resultat, {p.regime: p for p in resultat.pensions_par_regime}


# -- le minimum garanti sous quinze ans --------------------------------------

@pytest.mark.exterieure(
    "Service des retraites de l'État, barème de 2026 ; service-public.gouv.fr, fiche F21142")
def test_le_bareme_de_2026_est_celui_que_le_sre_publie(simulateur):
    """La table « Montant du minimum garanti à compter du 1er janvier 2026 ».

    Au-delà de soixante trimestres, le barème de L. 17, b, au trimestre près :
    785,65 € à quinze ans, 1 298,03 € à trente, 1 366,35 € à quarante. En
    deçà, hors invalidité, la colonne « cas général » se lit sur une durée
    requise de 170 trimestres : 64,30 € pour huit, 417,94 € pour cinquante-deux
    — l'exemple de la fiche F21142 de service-public.gouv.fr, un sédentaire né
    en 1964 parti après treize ans de services. La colonne de l'invalidité,
    elle, est le c : 680,90 € pour les mêmes treize ans.
    """
    minimum = simulateur.scenario_actuel.minimum_garanti

    def mensuel(trimestres, duree_maximum=None):
        return minimum.montant(2026, trimestres, duree_maximum)[0] / 12

    assert mensuel(60) == pytest.approx(785.65, abs=0.01)
    assert mensuel(94) == pytest.approx(1076.00, abs=0.01)
    assert mensuel(120) == pytest.approx(1298.03, abs=0.01)
    assert mensuel(140) == pytest.approx(1332.19, abs=0.01)
    assert mensuel(160) == pytest.approx(1366.35, abs=0.01)
    assert mensuel(8, 170) == pytest.approx(64.30, abs=0.01)
    assert mensuel(52, 170) == pytest.approx(417.94, abs=0.01)
    assert mensuel(59, 170) == pytest.approx(474.20, abs=0.01)
    # Le c, qui ne vaut plus que pour l'invalidité et l'ancien droit :
    # « (785,65 € / 15) × 13 = 680,89 € » dit la fiche, qui tronque.
    assert mensuel(52) == pytest.approx(680.90, abs=0.01)
    assert mensuel(8) == pytest.approx(104.75, abs=0.01)


def test_une_courte_carriere_publique_recoit_le_minimum_du_d(simulateur):
    """Treize ans de fonction publique après une carrière privée.

    Née le 1er janvier 1959, elle a 167 trimestres à réunir et liquide à
    67 ans, au 1er janvier 2026, au taux plein par l'âge. Son minimum est de
    52/167 de la référence, 425,45 € par mois ; le modèle lui servait
    680,90 €, le montant de l'invalidité.
    """
    _, resultat, pensions = _calculer(
        simulateur,
        [Metier("salarie_prive_non_cadre", 30.0, 0.3),
         Metier("fonctionnaire_etat", 54.0, 0.45)],
        naissance=1959, liquidation=67.0, sexe="F", jour=1,
    )
    etat = pensions["fonction_publique_etat"]
    assert "porté au minimum garanti" in etat.detail
    assert etat.montant / 12 == pytest.approx(16396.19 * 52 / 167 / 12, abs=0.01)
    assert any(a.code == "minimum_garanti" for a in resultat.avantages_appliques)


def test_l_ancien_droit_garde_le_quinzieme_de_57_5_pour_cent(simulateur):
    """Qui avait atteint l'âge d'ouverture avant 2011 garde L. 17 d'alors.

    Le V de l'article 45 de la loi du 9 novembre 2010 lui conserve l'article
    « dans [sa] rédaction antérieure » : le c, pour toutes les pensions de moins
    de quinze ans. Une fonctionnaire née en 1950, soixante ans en 2010, dix
    ans de services, reçoit donc 40/60 × 57,5 % de la référence.
    """
    carriere, _, pensions = _calculer(
        simulateur,
        [Metier("salarie_prive_non_cadre", 25.0, 0.3),
         Metier("fonctionnaire_etat", 55.0, 0.4)],
        naissance=1950, liquidation=65.0, sexe="F",
    )
    minimum = simulateur.scenario_actuel.minimum_garanti
    attendu = minimum.montant(carriere.annee_liquidation, 40)[0]
    assert pensions["fonction_publique_etat"].montant == pytest.approx(attendu)
    assert attendu == pytest.approx(
        minimum.reference(carriere.annee_liquidation)[0] * 0.575 * 40 / 60)


def test_l_age_du_minimum_est_minore_pendant_la_montee_en_charge(simulateur):
    """Le tableau de l'article 3 du décret n° 2010-1744.

    Né en août 1951, un sédentaire atteint l'âge d'ouverture en 2011 : l'âge
    qui lui ouvre le minimum garanti sans la durée est l'âge d'annulation de sa
    décote diminué de neuf trimestres. Parti à 63 ans avec une décote, il
    reçoit le minimum ; le même parti deux ans et demi plus tôt, non.
    """
    from retraite_notionnelle import pont

    assert pont.constante_du_droit("liquider", "MINORATION_AGE_MINIMUM_GARANTI") == {
        2011: 9, 2012: 7, 2013: 5, 2014: 3, 2015: 1}
    metiers = [Metier("fonctionnaire_etat", 40.0, 0.4)]
    _, resultat, pensions = _calculer(
        simulateur, metiers, naissance=1951, mois=8, liquidation=63.0)
    assert resultat.taux_liquidation < 0.75, "la pension doit porter une décote"
    assert "porté au minimum garanti" in pensions["fonction_publique_etat"].detail

    _, resultat, pensions = _calculer(
        simulateur, metiers, naissance=1951, mois=8, liquidation=60.5)
    assert "porté au minimum garanti" not in pensions["fonction_publique_etat"].detail


@pytest.mark.exterieure("Bulletin officiel, minimum garanti publié de 2006 à 2012")
def test_les_montants_publies_de_2006_a_2012(simulateur):
    """Les tableaux du Bulletin officiel du service des pensions, cent un montants par an.

    Ils posent le montant des années entières de services, et la ligne droite entre deux :
    vingt-sept ans et demi, où la pente change en 2008, y valent la moyenne de vingt-sept et
    de vingt-huit ans. À quinze ans, jamais moins de 57,1 % de l'indice 227, soit les 60 %
    de l'indice 216 de 2003, que le tableau de la loi du 21 août 2003 n'atteint pas avant
    2013 ; et le soixantième de ce montant par trimestre en dessous."""
    temoin = json.loads((RACINE_DONNEES.parent / "tests" / "temoins"
                         / "sre_minimum_garanti_2006_2012.json").read_text(encoding="utf-8"))
    minimum = simulateur.scenario_actuel.minimum_garanti
    ecarts = {}
    for annee, montants in temoin["montants"].items():
        assert len(montants) == 101
        for trimestres, publie in enumerate(montants, start=60):
            ecart = minimum.montant(int(annee), trimestres)[0] / 12 - publie
            if abs(ecart) > 0.015:
                ecarts[annee, trimestres] = round(ecart, 2)
        assert minimum.montant(int(annee), 40)[0] / 12 == pytest.approx(
            montants[0] * 40 / 60, abs=0.015)
    assert ecarts == {}


# -- les bonifications au minimum garanti, de 2004 à 2008 ---------------------

PUBLICS = [("fonctionnaire_etat", "fonction_publique_etat"),
           ("fonctionnaire_territorial_hospitalier", "cnracl"),
           ("ouvrier_etat", "fspoeie")]


@pytest.mark.parametrize("statut, regime", PUBLICS, ids=[regime for _, regime in PUBLICS])
@pytest.mark.parametrize("annee, part, reference", [
    # 59,7 % à quinze ans et 3,8 points par an : 24 ans, quatre d'enfants.
    (2004, 0.597 + 9 * 0.038, 11975.57 * 217 / 227),
    # 59,1 % et 3,4 points : 23 ans, trois seulement comptent.
    (2006, 0.591 + 8 * 0.034, 11975.57 * 219 / 227 * 1.02 * 1.018),
    # 58,5 % et 3,1 points : 21 ans, un seul.
    (2008, 0.585 + 6 * 0.031, 11975.57 * 221 / 227 * 1.02 * 1.018 * 1.018 * 1.011),
    # 58,2 % et 3 points : 20 ans, aucun.
    (2009, 0.582 + 5 * 0.030, 11975.57 * 222 / 227 * 1.02 * 1.018 * 1.018 * 1.011 * 1.008)])
def test_de_2004_a_2008_le_minimum_compte_des_annees_d_enfants(
        simulateur, statut, regime, annee, part, reference):
    """Vingt ans de services et quatre enfants : « le décompte des années de services
    mentionné au b de l'article L. 17 prend en compte les bonifications […] dans la limite
    de : - cinq ans de bonifications en 2004 ; - quatre ans […] en 2005 ; - trois ans […] en
    2006 ; - deux ans […] en 2007 ; - un an de bonifications en 2008 » (loi n° 2003-775,
    article 66, V ; décrets n° 2003-1306, article 65, V, et n° 2004-1056, article 50, IV).
    Née un 1er janvier, elle les a de ses vingt-cinq à ses quarante-cinq ans, et part à
    soixante."""
    naissance = annee - 60
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=1, sexe="F",
        metiers=[Metier(statut, 25, 0.4), Metier("salarie_prive_non_cadre", 45, 0.3)],
        age_liquidation=60, macro=simulateur.macro, part_primes=0.0, nombre_enfants=4,
        naissances_enfants=tuple(f"{naissance + age}-03-01" for age in (26, 28, 30, 32)))
    pensions = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
    assert {p.regime: p.montant for p in pensions}[regime] == pytest.approx(
        part * reference, abs=0.02)


@pytest.mark.parametrize("annee, part, reference", [
    # Dix-sept ans, et trois ans et demi du cinquième : tout entre, sous cinq ans.
    (2004, 0.597 + 5.5 * 0.038, 11975.57 * 217 / 227),
    # Trois ans au plus : vingt ans.
    (2006, 0.591 + 5 * 0.034, 11975.57 * 219 / 227 * 1.02 * 1.018),
    # Plus rien : dix-sept ans.
    (2009, 0.582 + 2 * 0.030, 11975.57 * 222 / 227 * 1.02 * 1.018 * 1.018 * 1.011 * 1.008)])
def test_le_cinquieme_des_militaires_y_entre_aussi(simulateur, annee, part, reference):
    """Les « bonifications prévues à cet article dans sa rédaction antérieure » sont celles
    de l'article L. 12, dont le i est le cinquième des militaires. Sorti de l'armée en
    janvier, à trente-cinq ans, après dix-sept ans."""
    _, _, pensions = _calculer(
        simulateur, [Metier("militaire", 18, 0.5), Metier("salarie_prive_non_cadre", 35, 0.5)],
        naissance=annee - 35, liquidation=64)
    assert pensions["fonction_publique_etat"].montant_a_l_effet == pytest.approx(
        part * reference, abs=0.02)


def test_sous_quinze_ans_de_services_elles_n_ouvrent_pas_le_b(simulateur):
    """L'article 66, V, compte les bonifications au b de L. 17, et « cette disposition
    dérogatoire n'a pas eu pour effet de modifier les conditions d'application des
    dispositions du c » (Conseil d'État, 28 février 2007, n° 288769) : la fonctionnaire
    qui, à temps partiel, « comptait moins de quinze années de services effectifs » a le c.
    Vingt ans à 70 % en valent quatorze, et ses quatre enfants n'y changent rien : 14/15 de
    57,1 % de 12 215,08 € en janvier 2005, 6 509,82 €."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1945, mois_naissance=1, jour_naissance=1, sexe="F",
        metiers=[Metier("fonctionnaire_etat", 25, 0.4),
                 Metier("salarie_prive_non_cadre", 45, 0.3)],
        age_liquidation=60, macro=simulateur.macro, part_primes=0.0, nombre_enfants=4,
        naissances_enfants=("1971-03-01", "1973-03-01", "1975-03-01", "1977-03-01"),
        temps_partiel={annee: 0.7 for annee in range(1970, 1990)})
    pensions = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
    assert {p.regime: p.montant for p in pensions}["fonction_publique_etat"] == pytest.approx(
        0.571 * 11975.57 * 1.02 * 14 / 15, abs=0.02)


def test_celui_des_policiers_n_y_entre_pas(simulateur):
    """Avant 2004, « 4 p. 100 […] par année de services effectifs et de bonifications
    prévues à l'article L. 12 » : la bonification des policiers est de la loi n° 57-444, et
    non de L. 12. Entré à trente-cinq ans, radié à sa limite d'âge de cinquante-cinq ans en
    janvier 2000, il a 80 % de la référence pour vingt ans, et non 96 % pour vingt-quatre."""
    _, _, pensions = _calculer(
        simulateur, [Metier("fonctionnaire_etat_super_actif", 35, 0.5)],
        naissance=1945, liquidation=55)
    reference, _ = simulateur.scenario_actuel.minimum_garanti.reference(2000)
    pension = pensions["fonction_publique_etat"]
    assert "× 96/150" in pension.detail
    assert pension.montant == pytest.approx(0.80 * reference, abs=0.02)


# -- l'indice majoré du minimum garanti d'avant 2004 --------------------------

def _lignes(serie: str) -> list[dict]:
    chemin = RACINE_DONNEES / "reference" / "legislation" / f"{serie}.csv"
    with chemin.open(encoding="utf-8", newline="") as flux:
        return list(csv.DictReader(ligne for ligne in flux if not ligne.startswith("#")))


def _redactions(serie: str):
    """Les lignes de la série qui nomment la rédaction LEGI où elles se relisent."""
    return pytest.mark.parametrize(
        "ligne", [ligne for ligne in _lignes(serie) if ligne["legi"]],
        ids=lambda ligne: f"{ligne['date_effet']}{'-bas' * bool(ligne.get('indice_maximum'))}")


def _texte(identifiant: str) -> str:
    base = RACINE_DONNEES / "brut" / "dila" / "legi.sqlite"
    if not base.exists():
        pytest.skip("l'index LEGI n'est pas récupéré (dila_index.py legi --recuperer)")
    with sqlite3.connect(f"file:{base}?mode=ro", uri=True) as connexion:
        lu = connexion.execute("select texte from doc where id = ?", (identifiant,)).fetchone()
    assert lu is not None, identifiant
    return " ".join(lu[0].split())


def test_l_indice_du_minimum_garanti_d_avant_2004_est_celui_du_decret_85_1148():
    """« Au traitement brut afférent à l'indice 100 » (L. 17, LEGIARTI000006362711) : de 194
    à 216 selon la date, par le second alinéa de l'article 7 du décret n° 85-1148. Le modèle
    servait 216 depuis 1976. Les attendus sont dans l'essai du portage."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/indice-100-du-minimum-garanti.test.js"],
        cwd=RACINE_DONNEES.parent, capture_output=True, text=True, encoding="utf-8",
        check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]


@_redactions("indice_100_minimum_garanti")
def test_chaque_indice_du_minimum_se_relit_dans_sa_redaction_de_l_article_7(ligne):
    """Le second alinéa de chaque rédaction, dans l'index LEGI quand il est là : il déroge
    au premier pour L. 17, et nomme l'indice majoré que la série porte."""
    derogation = _texte(ligne["legi"]).split("Par dérogation à l'alinéa précédent")[1]
    assert derogation.startswith(
        ", ce même traitement est constitué par le traitement afférent à l'indice majoré "
        f"{ligne['indice_majore']} (indice brut "), ligne
    assert "Application des articles L. 17, L. 22, L. 28," in derogation, ligne


MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre")


@_redactions("point_indice_releves")
def test_chaque_valeur_du_point_se_relit_dans_sa_redaction_de_l_article_3(ligne):
    """« La valeur annuelle du traitement […] afférents à l'indice 100 majoré […] est fixée
    à 31 799 F à compter du 1er mars 1995 » (décret n° 85-1148, article 3). Les trois
    premières rédactions n'écrivent pas la date ; celles de 1994 fixent, au second alinéa,
    une valeur plus haute aux indices de 275 et moins. Depuis 2007, l'unité s'écrit « € » ou
    « euros », et deux rédactions laissent une espace après la virgule (« 5 512, 17 € »)."""
    texte = re.sub(r"(?<=\d) (?=\d{3}\b)|(?<=\d,) (?=\d)", "", _texte(ligne["legi"]))
    texte = re.sub(r"(?<=\d) (?:€|euros)", " Euros", texte)
    general, _, derogation = texte.partition("Par dérogation à l'alinéa précédent")
    annee, mois = map(int, ligne["date_effet"].split("-")[:2])
    attendu = ligne["valeur"].replace(".", ",") + (" F" if ligne["unite"] == "F" else " Euros")
    if annee > 1987:
        attendu += f" à compter du 1er {MOIS[mois - 1]} {annee}"
    if ligne["indice_maximum"]:
        assert f"inférieur ou égal à {ligne['indice_maximum']}" in derogation, ligne
        assert attendu in derogation, ligne
    else:
        assert "à l'indice 100 majoré" in general, ligne
        assert attendu in general, ligne


@pytest.mark.parametrize("annee", range(1960, 2028))
def test_le_point_de_chaque_date_est_au_1er_janvier_celui_de_la_serie_annuelle(annee):
    """Deux séries, une même valeur chaque 1er janvier ; en 1994, où l'article 3 en fixe
    deux, la série annuelle porte leur moyenne ; en 1963, OpenFisca arrondit 38,30 F à
    5,8385 €."""
    en_vigueur: dict[str, tuple[str, float]] = {}
    for ligne in _lignes("point_indice_releves"):
        if ligne["date_effet"] <= f"{annee}-01-01":
            francs = float(ligne["valeur"]) * (1 if ligne["unite"] == "F" else 6.55957)
            en_vigueur[ligne["indice_maximum"]] = (ligne["date_effet"], francs)
    derniere = max(date for date, _ in en_vigueur.values())
    valeurs = [francs for date, francs in en_vigueur.values() if date == derniere]
    assert len(valeurs) == (2 if annee == 1994 else 1)
    annuelle = {ligne["annee"]: float(ligne["valeur"])
                for ligne in _lignes("point_indice_fonction_publique")}[str(annee)]
    assert sum(valeurs) / len(valeurs) == pytest.approx(
        annuelle * 655.957, rel=6e-5 if annee == 1963 else 1e-5)


# -- la surcote de l'emploi classé -------------------------------------------

@pytest.mark.parametrize("statut,naissance,mois,age", [
    # Décret n° 2026-344 du 7 mai 2026, article 3, D, 2° : les huit alinéas
    # de l'active, un par génération, jusqu'aux soixante-quatre ans de 1974.
    ("fonctionnaire_etat_actif", 1966, 10, 62.25),
    ("fonctionnaire_etat_actif", 1967, 6, 62.5),
    ("fonctionnaire_etat_actif", 1968, 6, 62.75),
    ("fonctionnaire_etat_actif", 1970, 2, 62.75),
    ("fonctionnaire_etat_actif", 1970, 6, 63.0),
    ("fonctionnaire_etat_actif", 1971, 6, 63.25),
    ("fonctionnaire_etat_actif", 1972, 6, 63.5),
    ("fonctionnaire_etat_actif", 1973, 6, 63.75),
    ("fonctionnaire_etat_actif", 1976, 6, 64.0),
    # Et le 3° pour la super-active, dix ans plus tard.
    ("fonctionnaire_etat_super_actif", 1971, 10, 62.25),
    ("fonctionnaire_etat_super_actif", 1972, 6, 62.5),
    ("fonctionnaire_etat_super_actif", 1975, 6, 63.0),
    ("fonctionnaire_etat_super_actif", 1979, 6, 64.0),
    # Avant les marches, « celui applicable avant l'entrée en vigueur » de la
    # réforme : soixante-deux ans, et non l'âge légal de la génération.
    ("fonctionnaire_etat_actif", 1965, 6, 62.0),
    ("fonctionnaire_etat_super_actif", 1968, 6, 62.0),
    # La CNRACL a la même règle (décret n° 2023-435, article 13, II, D).
    ("fonctionnaire_territorial_hospitalier_actif", 1969, 6, 62.75),
])
def test_l_emploi_classe_surcote_a_l_age_anticipe_majore(simulateur, statut,
                                                         naissance, mois, age):
    carriere, _, _ = _calculer(
        simulateur, [Metier(statut, 20.0, 1.0)],
        naissance=naissance, mois=mois, liquidation=64.0,
    )
    actuel = simulateur.scenario_actuel
    regime = ("cnracl" if "territorial" in statut else "fonction_publique_etat")
    periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
    assert ouvrir.age_surcote(actuel, periode, carriere) == pytest.approx(age)


def test_le_sedentaire_surcote_toujours_a_l_age_legal(simulateur):
    """La dérogation ne vaut que pour l'emploi classé qui en remplit la durée."""
    actuel = simulateur.scenario_actuel
    for statut, naissance in (("fonctionnaire_etat", 1969),
                              ("fonctionnaire_etat", 1965)):
        carriere, _, _ = _calculer(simulateur, [Metier(statut, 20.0, 1.0)],
                                   naissance=naissance, mois=6, liquidation=64.0)
        periode = simulateur.catalogue["fonction_publique_etat"].a_la_date(date_d_effet(carriere))
        assert ouvrir.age_surcote(actuel, periode, carriere) == pytest.approx(
            ouvrir.age_ouverture_commun(actuel, periode, carriere))
    # Un actif qui n'a pas ses dix-sept ans de services classés reste au droit
    # commun : quinze ans d'emploi classé, puis un emploi sédentaire.
    carriere, _, _ = _calculer(
        simulateur, [Metier("fonctionnaire_etat", 20.0, 1.0),
                     Metier("fonctionnaire_etat_actif", 49.0, 1.0)],
        naissance=1969, mois=6, liquidation=64.0)
    periode = simulateur.catalogue["fonction_publique_etat"].a_la_date(date_d_effet(carriere))
    assert ouvrir.age_surcote(actuel, periode, carriere) == pytest.approx(64.0)


def test_un_actif_ne_en_1969_surcote_des_62_ans_et_9_mois(simulateur):
    """Quarante-trois ans de services actifs, départ à 64 ans.

    Le droit lui ouvre la surcote à 62 ans et 9 mois ; chaque trimestre civil
    entier cotisé ensuite, au-delà de ses 170 trimestres, vaut 1,25 %. Le
    modèle ne lui en comptait aucun avant 64 ans.
    """
    _, resultat, _ = _calculer(
        simulateur, [Metier("fonctionnaire_etat_actif", 21.0, 1.0)],
        naissance=1969, mois=6, jour=15, liquidation=64.0, part_primes=0.2)
    assert resultat.trimestres_requis == 170
    # Né le 15 juin 1969, il part au 1er juillet 2033 avec 172 trimestres :
    # deux au-delà de la durée, accomplis après 62 ans et 9 mois. Comptés
    # depuis 64 ans, ils ne valaient rien.
    supplementaires = resultat.trimestres_valides - 170
    assert supplementaires == 2
    assert resultat.taux_liquidation == pytest.approx(
        0.75 * (1 + 0.0125 * supplementaires))
