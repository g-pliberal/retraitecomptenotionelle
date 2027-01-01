"""Le forfait et la pension de base de la CNBF avant 2016 : les montants lus, et ce qui les relie.

La caisse ne publie ses barèmes que depuis 2015. Quatre montants d'avant sont lus ailleurs :

- 1978, au rapport n° 38 du Sénat (1978-1979, déposé le 25 octobre 1978), page 6 et
  page 8, tableau n° 2 (https://www.senat.fr/rap/1978-1979/i1978_1979_0038.pdf) ;
- 2012, à perlib.fr, page de la CNBF : 264, 527, 829, 1 130, 1 130 puis 1 444 € ;
- 2013, à la question écrite n° 40180 (Assemblée nationale, 15 octobre 2013) :
  « 5 660 euros pour l'année (1 473 + 4 050 + 137) » ; les cinq premières années sont
  celles de 2012 relevées de 2 %, comme la sixième ;
- 2014, à STECO (janvier 2014), « entre 274 € [...] et 1 502 € », et au blog de Maître
  Corbeau (18 mars 2015), une pension de 16 336 €.

Entre deux montants lus, aucun n'est publié : le modèle suppose que le premier va au
second à pas constant, une fois les prix retirés. Avant 1978, ceux de 1978 par les prix.
Le modèle d'avant portait partout le barème de 2016 par les prix.
"""

from __future__ import annotations

import math

import pytest
from test_avocats_regime_de_base import carriere, cotisation_cnbf, pension_cnbf, revenu

from facade import Simulateur

FRANC = 6.55957

#: Tableau n° 2 du Sénat, colonne « Retraite », en francs : par âge d'inscription et année
#: d'inscription. « Cotisation de base (de la septième à la trente-neuvième année
#: d'inscription et pour tous les avocats inscrits après l'âge de quarante-cinq ans) », 4 800 ;
#: première, deuxième et troisième année de stage, 96, 288 et 480 ; « quatrième année à fin de
#: sixième année », 1 440 ; « quarantième année à fin de quarante-cinquième année », 2 880 ;
#: « quarante-sixième année à fin de cinquante-neuvième année », 1 344 ; « soixantième année et
#: au-delà », 480 ; « première année à fin de sixième année (+ trente ans et jusqu'à
#: quarante-quatre ans) », 1 440.
GRILLE_DE_1978 = [
    (25, 1, 96), (25, 2, 288), (25, 3, 480), (25, 4, 1440), (25, 6, 1440), (25, 7, 4800),
    (25, 39, 4800), (25, 40, 2880), (25, 45, 2880), (21, 46, 1344), (21, 59, 1344),
    (21, 60, 480), (30, 1, 1440), (44, 6, 1440), (35, 7, 4800), (45, 1, 4800), (50, 6, 4800),
]

#: Les barèmes de 2012 à 2015, de la première à la sixième année d'exercice, en euros.
BAREMES = {
    2012: (264, 527, 829, 1130, 1130, 1444),
    2013: (269, 538, 846, 1153, 1153, 1473),
    2014: (274, 549, 863, 1176, 1176, 1502),
    2015: (274, 549, 863, 1176, 1176, 1502),
}
#: La cotisation proportionnelle (D. 723-2-0), et le plafond de la sécurité sociale de 2012,
#: dont l'assiette des deux premières années est le tiers, puis la moitié (R. 723-19).
TAUX = {2012: 0.0203, 2013: 0.022, 2014: 0.026, 2015: 0.028}
PLAFOND_2012 = 36_372


@pytest.fixture(scope="module")
def s():
    return Simulateur()


def a_la_date(s, annee, inscription, rang, niveau=0.2):
    """L'avocat inscrit à ``inscription`` ans, dans sa ``rang``-ième année en ``annee``."""
    naissance = annee - (rang - 1) - inscription
    return carriere(s, naissance, [("avocat", float(inscription), niveau)],
                    max(65.0, annee + 1.0 - naissance))


def prix(s, depart, arrivee):
    return s.macro.coefficient_prix(depart, arrivee)


# --- 1. Le forfait ----------------------------------------------------------
@pytest.mark.parametrize("inscription, rang, francs", GRILLE_DE_1978)
def test_le_forfait_de_1978_est_celui_du_tableau_du_senat(s, inscription, rang, francs):
    """Aucune cotisation ne suit alors le revenu : la cotisation de l'année est le forfait.
    Le modèle d'avant prenait 438,94 € (2 879 F) de la sixième année à la dernière, et
    79,94 € (524 F) la première."""
    assert cotisation_cnbf(s, a_la_date(s, 1978, inscription, rang), 1978) == pytest.approx(
        francs / FRANC, abs=0.01)


@pytest.mark.parametrize("naissance, inscription, francs", [
    (1948, 29.5, 96), (1948, 30.0, 1440), (1933, 44.5, 1440), (1933, 45.0, 4800),
])
def test_l_age_d_inscription_est_celui_du_mois_de_l_inscription(s, naissance, inscription,
                                                                francs):
    """Né le 16 septembre, inscrit en mars 1978, avant son anniversaire, ou en septembre : il a
    vingt-neuf ans, puis trente ; quarante-quatre, puis quarante-cinq. Première année."""
    c = carriere(s, naissance, [("avocat", inscription, 0.2)], 65.0, mois=9, jour=16)
    assert cotisation_cnbf(s, c, 1978) == pytest.approx(francs / FRANC, abs=0.01)


@pytest.mark.parametrize("annee, rang", [(a, r) for a in BAREMES for r in range(1, 7)])
def test_le_forfait_de_2012_a_2015_est_celui_du_bareme_de_l_annee(s, annee, rang):
    """Le forfait du rang, plus la proportionnelle : en 2012 sur l'avant-dernière année, ou
    sur le tiers puis la moitié du plafond les deux premières ; depuis 2013 sur l'année."""
    c = a_la_date(s, annee, 25, rang)
    if annee >= 2013:
        assiette = revenu(s, c, annee)
    else:
        assiette = PLAFOND_2012 / {1: 3, 2: 2}[rang] if rang <= 2 else revenu(s, c, 2010)
    assert cotisation_cnbf(s, c, annee) - TAUX[annee] * assiette == pytest.approx(
        BAREMES[annee][rang - 1], abs=0.05)


@pytest.mark.parametrize("rang, francs, euros", [(1, 96, 264), (3, 480, 829), (20, 4800, 1444),
                                                 (42, 2880, 1444)])
def test_entre_1978_et_2012_le_forfait_va_d_un_bareme_a_l_autre(s, rang, francs, euros):
    """1985 est la septième des trente-quatre années qui séparent les deux barèmes lus : le
    montant de 1978 porté par les prix, et sept trente-quatrièmes, en puissance, de ce qui le
    sépare alors de celui de 2012."""
    montant = francs / FRANC
    ecart = euros / (montant * prix(s, 1978, 2012))
    assert cotisation_cnbf(s, a_la_date(s, 1985, 23, rang), 1985) == pytest.approx(
        montant * prix(s, 1978, 1985) * ecart ** (7 / 34), abs=0.02)


def test_a_mi_chemin_le_forfait_est_la_moyenne_geometrique_des_deux_baremes(s):
    """1995, à dix-sept ans de 1978 comme de 2012, 1,4 % du revenu de 1993 mis à part
    (décret n° 92-923, article 1 ; R. 723-16-1)."""
    c = a_la_date(s, 1995, 25, 20)
    forfait = cotisation_cnbf(s, c, 1995) - 0.014 * revenu(s, c, 1993)
    assert forfait == pytest.approx(math.sqrt(
        4800 / FRANC * prix(s, 1978, 1995) * 1444 * prix(s, 2012, 1995)), abs=0.05)


def test_avant_1978_le_forfait_est_celui_de_1978_par_les_prix(s):
    assert cotisation_cnbf(s, a_la_date(s, 1960, 25, 10), 1960) == pytest.approx(
        4800 / FRANC * prix(s, 1978, 1960), abs=0.01)


# --- 2. La pension ----------------------------------------------------------
def entiere(s, annee, mois, inscription=24.0, depart=65.0):
    """La pension entière de l'avocat né le 16 de ``mois`` ``annee``, quarante ans d'exercice
    accomplis ; elle prend effet au trimestre civil qui suit."""
    return pension_cnbf(s, carriere(s, annee, [("avocat", inscription, 1.0)], depart,
                                    mois=mois, jour=16))


@pytest.mark.parametrize("mois, francs", [(2, 25_000), (5, 30_000)])
def test_la_pension_de_1978_passe_de_25_000_a_30_000_francs_au_1er_juillet(s, mois, francs):
    """Page 6 : « La retraite annuelle de base s'établissait jusqu'au 30 juin 1978 à 25 000 F.
    Elle a été portée (tableau n° 2) à 30 000 F le 1er juillet dernier. » Né en février 1913,
    l'avocat part au 1er avril 1978 ; né en mai, au 1er juillet. Le modèle d'avant servait
    4 819,86 € (31 616 F) à l'un et à l'autre."""
    assert entiere(s, 1913, mois) == pytest.approx(francs / FRANC, abs=0.01)


def test_avant_1978_la_pension_est_celle_du_debut_de_1978_par_les_prix(s):
    """Effet au 1er juillet 1970, sous la pension entière de quarante ans."""
    assert entiere(s, 1905, 5) == pytest.approx(25_000 / FRANC * prix(s, 1978, 1970), abs=0.01)


def test_a_mi_chemin_la_pension_est_la_moyenne_geometrique_des_deux_montants(s):
    """1996, à dix-huit ans de 1978 comme de 2014."""
    assert entiere(s, 1931, 2) == pytest.approx(math.sqrt(
        30_000 / FRANC * prix(s, 1978, 1996) * 16_336 * prix(s, 2014, 1996)), abs=0.01)


@pytest.mark.exterieure("CNBF, barème du 16 janvier 2015", pension="cnbf")
@pytest.mark.parametrize("annee, inscription, depart, euros", [
    (1953, 19.75, 61.25, 16_336),   # effet au 1er juillet 2014
    (1954, 20.25, 61.6, 16_499),    # effet au 1er octobre 2015
])
def test_la_pension_de_2014_et_celle_de_2015(s, annee, inscription, depart, euros):
    """Barème de la caisse du 16 janvier 2015 : 16 499 €, « + 1 % » ; 16 336 € en 2014 (Maître
    Corbeau, 18 mars 2015). Les 165 trimestres de la génération, sans surcote."""
    assert entiere(s, annee, 2, inscription, depart) == pytest.approx(euros, abs=0.01)
