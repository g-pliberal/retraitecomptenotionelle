"""Le régime de base des avocats (CNBF) au texte : ce que le droit sert et prélève.

Préparé le 24 novembre 2026 sur `main` à c069f9f, sans rien écrire au dépôt ;
chaque valeur attendue vient d'un texte ou d'un barème de la caisse, jamais de
ce que rend le code (voir `LISEZ-MOI.md` et `versions-proposees.yaml`, du même
dossier, pour les citations). Le revenu de chaque année est une entrée : celui
que la carrière déclare (`cotisation_annuelle(c, annee).revenu`).

Rouge sur le modèle du jour, test par test, pour les raisons que dit chaque
docstring ; vert une fois les corrections de `cnbf-propose.yaml` appliquées.
À l'intégration, le fichier va sous `tests/` et se range dans son niveau
(`tests/conftest.py`).

Se lance depuis la racine du dépôt :
    python -m pytest <ce fichier> -q -p no:cacheprovider
"""

from __future__ import annotations

import sys

import pytest

sys.path.insert(0, "tests")

from facade import Carriere, Simulateur  # noqa: E402
from outils_pont import SCENARIO_ACTUEL_DU_PORTAGE  # noqa: E402
from retraite_notionnelle.types_du_pont.carriere import Metier  # noqa: E402

# --- Barème CNBF 2026 (cnbf.fr, Bareme-CNBF-2026.01.01.pdf) -----------------
#: Cotisation forfaitaire par année d'exercice : « 1ère année 363 €, 2ème 730 €,
#: 3ème 1 145 €, 4ème 1 558 €, 5ème 1 558 €, 6ème année et avocats âgés de 65 ans
#: et plus 1 988 € » (L. 652-7, premier alinéa : « graduée suivant l'âge lors de
#: la prestation de serment et l'ancienneté d'exercice »).
FORFAIT_2026 = {1: 363, 2: 730, 3: 1145, 4: 1558, 5: 1558, 6: 1988}
#: D. 652-1 (LEGIARTI000052567887) : 3,20 % pour les périodes depuis le
#: 1er janvier 2025.
TAUX_2026 = 0.032
#: Sept fois la première tranche de la complémentaire, 42 507 € (D. 652-1 ;
#: R. 652-32) : 297 549 € au barème 2026.
PLAFOND_2026 = 297_549
#: R. 652-28 : « Le montant du droit de plaidoirie est fixé à 13 euros. »
DROIT = 13
#: Barème 2026 : « valeur en revenu » d'un droit, 574 € (R. 652-31, I).
VALEUR_EN_REVENU_2026 = 574

#: Taux de la cotisation proportionnelle, par année de cotisation : décret
#: n° 92-923, article 1 (1,4 % « pour l'exercice 1992 » ; 2 % depuis le décret
#: n° 2000-1327) ; D. 723-2-0 (2,03 % en 2012, 2,20 % en 2013, 2,60 % en 2014,
#: 2,80 % en 2015).
TAUX_PROPORTIONNEL = {1992: 0.014, 2005: 0.02, 2006: 0.02, 2007: 0.02, 2010: 0.02,
                      2012: 0.0203, 2014: 0.026, 2015: 0.028}

#: L'allocation aux vieux travailleurs salariés, en euros par an (série du
#: dépôt, `legislation/pension_minimum_avant_1983.csv`) : 2 519,52 € du
#: 1er janvier au 30 juin 1995 (décret n° 95-254) ; 3 379,95 € du 1er avril 2014
#: au 31 mars 2016 (circulaire Cnav 2014/28), que le barème CNBF 2016 imprime
#: « L'AVTS pour 60 trimestres est de 3 379,92 € ».
AVTS_AVRIL_1995 = 2519.52
AVTS_AVRIL_2015 = 3379.95


@pytest.fixture(scope="module")
def s():
    return Simulateur()


def carriere(s, naissance, metiers, depart, sexe="H", mois=1, enfants=0, naissances=(), jour=None):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, mois_naissance=mois, jour_naissance=jour,
        metiers=[Metier(a, d, n) for (a, d, n) in metiers],
        age_liquidation=depart, macro=s.macro,
        nombre_enfants=enfants, naissances_enfants=naissances)


def cotisation_cnbf(s, c, annee) -> float:
    return dict(s.constructeur.cotisation_annuelle(c, annee).par_regime).get("cnbf", 0.0)


def revenu(s, c, annee) -> float:
    return s.constructeur.cotisation_annuelle(c, annee).revenu


def pension_cnbf(s, c) -> float:
    resultat = s.scenario_actuel.calculer(c)
    return sum(p.montant for p in resultat.pensions_par_regime if p.regime == "cnbf")


def contribution_equivalente_2026(revenu_2024: float) -> float:
    """R. 652-31, II : (revenu de l'avant-dernière année / valeur en revenu −
    droits versés) × 13 €, l'assiette bornée à sept fois la première tranche
    (R. 652-32) ; l'avocat de ces carrières ne plaide pas : aucun droit versé."""
    return DROIT * min(revenu_2024, PLAFOND_2026) / VALEUR_EN_REVENU_2026


# --- 1. La cotisation forfaitaire graduée, la proportionnelle et la contribution
@pytest.mark.parametrize("annee_d_exercice", [1, 2, 3, 4, 5, 6])
def test_la_cotisation_de_2026_suit_l_anciennete(s, annee_d_exercice):
    """Barème 2026 : le forfait monte de 363 € la première année d'exercice à
    1 988 € la sixième ; la proportionnelle est de 3,20 % du revenu de l'année
    (L. 131-6-2, par régularisation), la contribution équivalente assise sur
    celui de l'avant-dernière année (R. 652-31). Le modèle du jour prend 1 988 €
    dès la première année et ne connaît pas la contribution équivalente."""
    naissance = 2001 - (annee_d_exercice - 1)          # inscrit à 25 ans
    c = carriere(s, naissance, [("avocat", 25.0, 1.0)], 64.0)
    r2026 = revenu(s, c, 2026)
    r2024 = revenu(s, c, 2024) if naissance + 25 <= 2024 else 0.0
    attendu = (FORFAIT_2026[annee_d_exercice] + TAUX_2026 * min(r2026, PLAFOND_2026)
               + contribution_equivalente_2026(r2024))
    assert cotisation_cnbf(s, c, 2026) == pytest.approx(attendu, abs=1.0)


def test_la_cotisation_de_2026_s_arrete_au_plafond(s):
    """D. 652-1 : la proportionnelle « dans la limite » de sept fois la première
    tranche, 297 549 € en 2026 ; 3,2 % × 297 549 = 9 521,57 €. Le modèle la
    prend sur tout le revenu (13 333,66 € sur 416 677 €)."""
    c = carriere(s, 1980, [("avocat", 25.0, 9.0)], 64.0)
    assert revenu(s, c, 2026) > PLAFOND_2026 and revenu(s, c, 2024) > PLAFOND_2026
    attendu = FORFAIT_2026[6] + TAUX_2026 * PLAFOND_2026 + contribution_equivalente_2026(
        revenu(s, c, 2024))
    assert attendu == pytest.approx(1988 + 9521.57 + 6738.91, abs=0.02)
    assert cotisation_cnbf(s, c, 2026) == pytest.approx(attendu, abs=1.0)


def test_l_accouchement_exonere_d_un_quart_du_forfait(s):
    """L. 652-8 : « Sont exonérées du paiement du quart de la cotisation
    mentionnée au premier alinéa de l'article L. 652-7 les femmes ayant accouché
    durant l'année » : 1 988 € × 3/4 = 1 491 € en 2026."""
    c = carriere(s, 1990, [("avocat", 25.0, 1.0)], 64.0, sexe="F", enfants=1,
                 naissances=(2026,))
    attendu = (1491 + TAUX_2026 * min(revenu(s, c, 2026), PLAFOND_2026)
               + contribution_equivalente_2026(revenu(s, c, 2024)))
    assert cotisation_cnbf(s, c, 2026) == pytest.approx(attendu, abs=1.0)


# --- 2. Les taux, l'assiette et les débuts d'avant 2016, par différence ------
# Deux avocats du même âge, inscrits la même année, à un et deux salaires moyens :
# même forfait, et la différence de leurs cotisations ne tient qu'à la
# proportionnelle (aucune contribution équivalente n'est portée avant 2016,
# faute de la valeur en revenu de ces années).
def _deux_avocats(s, naissance):
    return (carriere(s, naissance, [("avocat", 25.0, 1.0)], 64.0),
            carriere(s, naissance, [("avocat", 25.0, 2.0)], 64.0))


@pytest.mark.parametrize("annee", [2014, 2015])
def test_le_taux_de_2014_et_2015(s, annee):
    """D. 723-2-0 (LEGIARTI000029924547) : 2,60 % en 2014, 2,80 % en 2015, sur
    le revenu de l'année (L. 723-5 dans sa rédaction du 23 décembre 2011). Le
    modèle prend 3 % depuis 2004."""
    un, deux = _deux_avocats(s, 1970)
    ecart = revenu(s, deux, annee) - revenu(s, un, annee)
    assert cotisation_cnbf(s, deux, annee) - cotisation_cnbf(s, un, annee) == pytest.approx(
        TAUX_PROPORTIONNEL[annee] * ecart, abs=1.0)


@pytest.mark.parametrize("annee, taux, plafond", [
    # « dans la limite plafond de la deuxième tranche de revenus du régime de retraite
    # complémentaire » (décret n° 92-923, article 1) : quatre fois la première, estimée.
    (1995, 0.014, 4 * 23_969),
    # « dans la limite de sept fois la première tranche » (décret n° 2000-1327), estimée.
    (2005, 0.02, 7 * 31_971),
    # D. 723-2-0, « sept fois la première tranche » : 39 860 € en 2012 (perlib.fr, page de
    # la CNBF), 40 857 € en 2013 (Lexbase, 9 octobre 2014).
    (2012, 0.0203, 7 * 39_860),
    (2013, 0.022, 7 * 40_857),
    # 41 674 € en 2014 et en 2015, où le barème de la caisse écrit « 291 718 € ».
    (2014, 0.026, 291_718),
    (2015, 0.028, 291_718),
])
def test_avant_2016_la_proportionnelle_s_arrete_aussi_au_plafond(s, annee, taux, plafond):
    """À seize et vingt salaires moyens, la même cotisation : celle du plafond. Le modèle la
    prenait sur tout le revenu."""
    un = carriere(s, annee - 45, [("avocat", 25.0, 1.0)], 67.0)
    seize = carriere(s, annee - 45, [("avocat", 25.0, 16.0)], 67.0)
    vingt = carriere(s, annee - 45, [("avocat", 25.0, 20.0)], 67.0)
    du_revenu = annee if annee >= 2013 else annee - 2
    assert revenu(s, un, du_revenu) < plafond < revenu(s, seize, du_revenu)
    assert cotisation_cnbf(s, vingt, annee) == pytest.approx(cotisation_cnbf(s, seize, annee))
    assert cotisation_cnbf(s, seize, annee) - cotisation_cnbf(s, un, annee) == pytest.approx(
        taux * (plafond - revenu(s, un, du_revenu)), abs=1.0)


@pytest.mark.parametrize("annee", [2010, 2012])
def test_jusqu_en_2012_l_assiette_est_l_avant_derniere_annee(s, annee):
    """L. 723-5 (rédaction de 1991) et R. 723-19 : « les revenus professionnels
    nets imposables qu'ils ont réalisés au cours de l'avant-dernière année
    civile » ; 2 % en 2010 (décret n° 92-923, article 1, rédaction de 2000),
    2,03 % en 2012 (D. 723-2-0)."""
    un, deux = _deux_avocats(s, 1970)
    ecart = revenu(s, deux, annee - 2) - revenu(s, un, annee - 2)
    assert cotisation_cnbf(s, deux, annee) - cotisation_cnbf(s, un, annee) == pytest.approx(
        TAUX_PROPORTIONNEL[annee] * ecart, abs=1.0)


def test_les_deux_premieres_annees_sont_au_forfait_avant_2013(s):
    """R. 723-19 (2004-2012) : « La cotisation dont sont redevables les assurés en
    début d'activité est assise sur un revenu forfaitaire qui ne peut excéder,
    au titre de l'année ou de la fraction d'année de début d'exercice, le tiers
    du plafond [...] et qui est égal à la moitié dudit plafond au titre de
    l'année suivante » : la même cotisation à tout revenu en 2005 et 2006, puis
    celle du revenu de 2005 en 2007."""
    un, deux = _deux_avocats(s, 1980)
    for annee in (2005, 2006):
        assert cotisation_cnbf(s, deux, annee) == pytest.approx(
            cotisation_cnbf(s, un, annee), abs=1.0)
    ecart = revenu(s, deux, 2005) - revenu(s, un, 2005)
    assert cotisation_cnbf(s, deux, 2007) - cotisation_cnbf(s, un, 2007) == pytest.approx(
        0.02 * ecart, abs=1.0)


def test_en_1992_le_taux_est_de_1_4_pour_cent(s):
    """Décret n° 92-923, article 1 : « fixé pour l'exercice 1992 à 1,4 p. 100 »,
    sur le revenu de 1990 (R. 723-16-1)."""
    un, deux = _deux_avocats(s, 1960)
    ecart = revenu(s, deux, 1990) - revenu(s, un, 1990)
    assert cotisation_cnbf(s, deux, 1992) - cotisation_cnbf(s, un, 1992) == pytest.approx(
        0.014 * ecart, abs=1.0)


def test_avant_1991_aucune_cotisation_ne_suit_le_revenu(s):
    """L. 723-5 (rédaction de 1985) : la caisse perçoit les droits de plaidoirie
    et « une cotisation annuelle obligatoire », forfaitaire ; la cotisation
    proportionnelle naît de la loi du 19 janvier 1991. Le modèle prend 9 % du
    revenu jusqu'en 2003, qu'aucun texte ne porte."""
    un, deux = _deux_avocats(s, 1950)
    assert cotisation_cnbf(s, deux, 1985) == pytest.approx(cotisation_cnbf(s, un, 1985), abs=1.0)


# --- 3. La pension ----------------------------------------------------------
def test_sous_soixante_trimestres_une_fraction_de_l_avts_en_2015(s):
    """R. 723-37, 3° (2004-2016) : sous soixante trimestres, « il est fait
    application des dispositions de l'article L. 723-11. La fraction de
    l'allocation aux vieux travailleurs salariés est calculée proportionnellement
    au nombre de trimestres validés » ; barème 2016 : « L'AVTS pour 60
    trimestres ». Né en janvier 1950, salarié de 25 à 55 ans, avocat de 55 à 65 :
    40 trimestres, effet au 1er avril 2015 ; 3 379,95 × 40/60 = 2 253,30 €.
    Le modèle proratise le forfait : 4 086,72 €."""
    c = carriere(s, 1950, [("salarie_prive_non_cadre", 25.0, 1.0), ("avocat", 55.0, 1.0)], 65.0)
    assert pension_cnbf(s, c) == pytest.approx(AVTS_AVRIL_2015 * 40 / 60, abs=1.0)


def test_de_2004_a_juillet_2010_la_proratisation_se_fait_sur_160(s):
    """R. 723-37, 1° (2004-12-30 → 2010-07-02, appliqué depuis le 1er janvier 2004
    par le décret n° 2004-1449, article 4) : « Si ce nombre est au moins égal à
    cent soixante, le montant de la pension de retraite est celui fixé en
    application de l'article R. 723-43 ». Né en janvier 1949 (161 trimestres
    requis), parti à 60 ans en 2009 : avec 160 trimestres, le forfait entier
    moins une décote d'un trimestre (R. 723-38) ; avec 164, le forfait entier.
    Le rapport est 0,9875 ; le modèle donne 0,9875 × 160/161."""
    a_160 = carriere(s, 1949, [("avocat", 20.0, 1.0)], 60.0)
    a_164 = carriere(s, 1949, [("avocat", 19.0, 1.0)], 60.0)
    assert pension_cnbf(s, a_160) / pension_cnbf(s, a_164) == pytest.approx(0.9875, abs=1e-4)


def test_en_1995_sous_quinze_ans_au_plus_l_allocation(s):
    """R. 723-35 (1989-2004) : la pension proportionnelle demande « quinze ans
    d'exercice de la profession » ; en deçà, L. 723-11 (1992-2004) : « une
    fraction de l'allocation visée à l'article L. 643-1 », elle-même au plus
    l'AVTS (L. 643-1). Né en 1930, avocat de 53 à 65 ans : douze ans, effet au
    1er avril 1995 (R. 723-43) ; au plus 2 519,52 €. Le modèle sert 3 738,88 €."""
    c = carriere(s, 1930, [("salarie_prive_non_cadre", 20.0, 1.0), ("avocat", 53.0, 1.0)], 65.0)
    assert 0 < pension_cnbf(s, c) <= AVTS_AVRIL_1995 + 0.01


def test_en_1987_sous_vingt_ans_aucune_pension(s):
    """R. 723-35 (1985-1989) : « Le droit à pension proportionnelle est acquis aux
    avocats [...] âgés de soixante-cinq ans qui [...] comptaient vingt ans
    d'exercice » ; L. 723-11 ne prévoit alors aucune fraction. Né en 1922,
    avocat de 50 à 65 ans : quinze ans, aucune pension de la CNBF."""
    c = carriere(s, 1922, [("salarie_prive_non_cadre", 20.0, 1.0), ("avocat", 50.0, 1.0)], 65.0)
    assert pension_cnbf(s, c) == 0


def test_l_exercice_d_avant_1948_compte(s):
    """R. 723-30 : la pension entière à qui a « exercé sa profession pendant
    quarante ans, stage compris » à 65 ans ; R. 723-36 et R. 723-39 comptent
    l'exercice antérieur au 12 janvier 1948 (codification de 1985 à droit
    constant : version supposée en 1980). Nés en 1915, partis en 1980 : inscrit
    en 1940, quarante ans, la pension entière ; inscrit en 1948, trente-deux ans,
    32/40 de la même. Rapport 1,25 ; le modèle, qui ne compte que depuis 1948,
    donne 1."""
    en_1940 = carriere(s, 1915, [("avocat", 25.0, 1.0)], 65.0)
    en_1948 = carriere(s, 1915, [("salarie_prive_non_cadre", 20.0, 1.0), ("avocat", 33.0, 1.0)], 65.0)
    assert pension_cnbf(s, en_1940) / pension_cnbf(s, en_1948) == pytest.approx(1.25, abs=1e-3)


def test_la_majoration_de_duree_pour_enfants_compte_a_la_cnbf(s):
    """L. 653-3 (L. 723-10-1-1 avant 2018) : les assurés de la CNBF « bénéficient
    des dispositions prévues aux articles L. 351-4 à L. 351-4-2 » ; R. 653-4, 5° :
    ces trimestres comptent comme périodes du régime quand il est seul compétent,
    dans la limite de la durée de R. 653-1. Avocate née en décembre 1959, inscrite
    à 28 ans, deux enfants nés avant 2010 : huit trimestres chacun ; effet au
    1er janvier 2022 (forfait 17 428 €, barème 2022 ; 167 trimestres requis).
    Le modèle ne lui en compte aucun. Née le 15 : le jour est déclaré, car née
    un 1er, elle partirait au 1er décembre 2021 (R. 351-37), et la pension, en
    euros de 2021, ne serait plus celle du barème de 2022."""
    sans = carriere(s, 1959, [("avocat", 28.0, 1.0)], 62.0, sexe="F", mois=12, jour=15)
    avec = carriere(s, 1959, [("avocat", 28.0, 1.0)], 62.0, sexe="F", mois=12, jour=15,
                    enfants=2, naissances=(1990, 1993))
    n = s.scenario_actuel.calculer(sans).trimestres_valides
    duree = min(n + 16, 167)
    # R. 653-2 : le plus petit de deux nombres, les trimestres jusqu'à 67 ans (au
    # moins dix-neuf du 1er janvier 2022 à décembre 2026) et ceux qui manquent.
    manquants = min(167 - duree, 20)
    attendu = 17_428 * duree / 167 * (1 - 0.0125 * manquants)
    assert pension_cnbf(s, avec) == pytest.approx(attendu, abs=1.0)


REQUETE = {"age_reference": "fixe_apres_bascule", "bascule": "2026", "conversion_acquis": "reference",
           "debut": "22", "emploi": "cor_2026", "enfants": "0", "euros": "2026",
           "indexation": "triple_lock_inverse", "primes": "0", "profil": "plat",
           "projection": "cor_reference", "salaire": "2", "sexe": "H", "stock": "prix",
           "table": "unisexe"}


def test_la_pension_prend_effet_au_trimestre_civil_qui_suit(s):
    """R. 653-8 (R. 723-44 de 2004 à 2019) : « L'entrée en jouissance de la
    pension de retraite est fixée au premier jour du trimestre civil qui suit la
    demande de l'intéressé, sous réserve que les conditions d'attribution soient
    remplies. » Né le 16 mai 1958, salarié de 22 à 30 ans puis avocat, parti à
    62 ans : le régime général le 1er juin 2020, la CNBF le 1er juillet. Le
    modèle sert tout le 1er juin : un seul départ."""
    cas = [{"cle": "avocat", "requete": {**REQUETE, "statut": "salarie_prive_non_cadre",
                                          "naissance": "1958-05-16", "liquidation": "62",
                                          "metier2_debut": "30", "metier2_statut": "avocat"}}]
    servis, refus = SCENARIO_ACTUEL_DU_PORTAGE(cas, None)
    assert refus == {}
    dates = [d["date_effet"] for d in servis["avocat"]["actuel"]["departs"]]
    assert dates == ["2020-06-01", "2020-07-01"]


# --- 4. Ce que la relecture du 2 décembre 2026 a relevé -----------------------
def test_avant_2023_le_forfait_est_du_entier_l_annee_de_l_inscription(s):
    """R. 652-19 (2023) : le forfait « au prorata de la durée d'affiliation »
    l'année de l'inscription ou de la cessation, à compter de 2023 ; avant, la
    cotisation annuelle est due entière (L. 723-5). Inscrit le 1er juillet
    2017 (né en janvier 1992, à 25,5 ans) : le forfait de la première année
    du barème 2017, 278 €, entier ; le tiers du plafond (39 228 € en 2017),
    plafond de début de R. 723-19 abrogé depuis 2013, n'a plus cours : 3,10 %
    du revenu de la demi-année, et rien de la contribution, faute de revenu en
    2015."""
    c = carriere(s, 1992, [("avocat", 25.5, 1.0)], 64.0)
    attendu = 278 + 0.031 * revenu(s, c, 2017)
    assert cotisation_cnbf(s, c, 2017) == pytest.approx(attendu, abs=1.0)


def test_en_janvier_1959_trente_ans_donnent_la_pension_proportionnelle(s):
    """Décret n° 55-413, article 30, en vigueur le 1er janvier 1955 (article 52 ;
    JO du 14 avril 1955, p. 3705) : « Le droit à une pension proportionnelle est
    acquis aux avocats justifiant au moment où ils donnent leur démission de la
    double condition d'avoir atteint l'âge de soixante-cinq ans et d'avoir
    exercé [...] leur profession pendant trente ans » ; « Le montant de cette
    retraite sera calculé sur celui de la retraite normale, proportionnellement
    au nombre d'années ». L'avocat né en novembre 1893, inscrit à 35 ans, qui
    cesse à 65 ans en novembre 1958, pension au 1er janvier 1959 : trente ans,
    30/40 de celle de son confrère inscrit à 25 ans, qui en a quarante. Le
    modèle, qui lisait la condition de 1959 de R. 723-35 (le c) ajouté en 1960
    pour la démission AVANT 65 ans), ne lui servait rien."""
    trente = carriere(s, 1893, [("avocat", 35.0, 1.0)], 65.0, mois=11)
    quarante = carriere(s, 1893, [("avocat", 25.0, 1.0)], 65.0, mois=11)
    assert pension_cnbf(s, quarante) > 0
    assert pension_cnbf(s, trente) / pension_cnbf(s, quarante) == pytest.approx(0.75, abs=1e-3)


def test_en_1969_vingt_cinq_ans_ne_donnent_rien(s):
    """Décret n° 55-413, article 30, rédaction du décret n° 60-883 (JO du
    23 août 1960, p. 7831) : la pension proportionnelle demande encore
    « trente ans » ; le décret n° 69-1059 (JO du 28 novembre 1969) « remplace le
    délai de 30 ans prévu à l'art. 30 [...] par un délai de 20 ans ». Né en juin
    1904, avocat de 40 à 65 ans : vingt-cinq ans, pension au 1er juillet 1969,
    rien. Le modèle servait 25/40 dès 1959."""
    c = carriere(s, 1904, [("salarie_prive_non_cadre", 20.0, 1.0), ("avocat", 40.0, 1.0)], 65.0, mois=6)
    assert pension_cnbf(s, c) == 0


def test_en_1970_vingt_cinq_ans_donnent_la_pension_proportionnelle(s):
    """Le décret n° 69-1059 (JO du 28 novembre 1969) ramène le délai à vingt
    ans. Né en novembre 1904, avocat de 40 à 65 ans : vingt-cinq ans, pension au
    1er janvier 1970, 25/40 de celle du confrère inscrit à 25 ans, à un
    trimestre près : le modèle compte au trimestre, non à l'année arrondie à six
    mois (approximation déclarée de la fiche `cnbf_pension_de_base`)."""
    vingt_cinq = carriere(s, 1904, [("salarie_prive_non_cadre", 20.0, 1.0), ("avocat", 40.0, 1.0)], 65.0, mois=11)
    quarante = carriere(s, 1904, [("avocat", 25.0, 1.0)], 65.0, mois=11)
    assert pension_cnbf(s, vingt_cinq) / pension_cnbf(s, quarante) == pytest.approx(0.625, abs=1 / 160 + 1e-4)


def test_le_compte_de_l_artisan_porte_l_assiette_que_le_rco_preleve(s):
    """Le RCO des artisans est assis, jusqu'aux cotisations de 2008, sur le
    revenu de l'avant-dernière année (décret n° 78-351, article 3 ; D. 635-4),
    à 6 % en 2000 (rco_artisans.yaml, lu au texte) : le compte notionnel, qui
    porte ce qui a été versé, reçoit 6 % de l'écart des revenus de 1998 entre
    deux artisans à un et deux salaires moyens, sous quatre plafonds."""
    un = carriere(s, 1960, [("artisan", 25.0, 1.0)], 64.0)
    deux = carriere(s, 1960, [("artisan", 25.0, 2.0)], 64.0)

    def rco(c, annee):
        return dict(s.constructeur.cotisation_annuelle(c, annee).par_regime).get(
            "rco_artisans", 0.0)

    ecart = revenu(s, deux, 1998) - revenu(s, un, 1998)
    assert rco(deux, 2000) - rco(un, 2000) == pytest.approx(0.06 * ecart, abs=1.0)
