"""L'ASV des professionnels de santé : la pension en cours de service vaut ses
points multipliés par la valeur de service de l'EXERCICE, selon la grille des
décrets de 2007-2008, et non sa valeur de départ revalorisée sur les prix.

L. 645-5 du code de la sécurité sociale : la valeur des points d'avant 2006
« peut varier selon l'année durant laquelle les points ont été acquis et
selon l'année de liquidation de la pension » ; chaque décret la fixe « pour
l'exercice » :

- auxiliaires médicaux, décret n° 2008-1044, article 5 (LEGIARTI000019600614) :
  pensions liquidées avant 2008, 2,60 € (2008 et premier semestre 2009),
  2,54 € (second semestre 2009), 2,48 € (2010), 2,42 € « à compter de
  l'exercice 2011 » ; points liquidés depuis 2008, par tranche d'acquisition,
  2,50 / 2,47 / 2,37 / 2,27 € au second semestre 2009, 2,30 / 2,20 / 1,90 /
  1,60 € depuis 2011 ; points acquis depuis 2006, 2,60 € en 2008, 1,20 € en
  2009, puis revalorisés sur les prix (III) ;
- chirurgiens-dentistes, décret n° 2007-458, article 3 (LEGIARTI000006261865) :
  pensions liquidées avant 2007, 30,49 € (2007), 29 € (2008), 28 € (2009),
  27,50 € « à compter de l'exercice 2010 » ; avant, 200 F pour les exercices
  1995 à 2006 (décret n° 96-676) ;
- directeurs de laboratoire, décret n° 2007-597, article 3 (LEGIARTI000006263091) :
  pensions liquidées avant 2007, 1,92 € au premier semestre 2007, 0,96 € du
  second semestre 2007 à 2010, revalorisés ensuite.

Chaque montant attendu est un calcul posé à la main sur ces textes ; aucun
exemple publié par une caisse n'a été trouvé (dossier du projet
`architecture/asv-professionnels-de-sante/`, question Q150 du lot du
4 décembre 2026).
"""

from __future__ import annotations

import pytest

import facade
from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

FRANC = 6.55957


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _carriere(s, statut: str, entree: int, naissance: int, depart: int):
    c = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F",
        metiers=[Metier(statut, float(entree), 1.0)], age_liquidation=float(depart),
        macro=s.macro, mois_naissance=1)
    return c, s.scenario_actuel.calculer(c)


def _servie(s, carriere, resultat, regime: str, annee: int):
    vivante = facade.faire_vivre(s, carriere, resultat, annee)
    return next(r for r in vivante.regimes if r.regime == regime)


@pytest.fixture(scope="module")
def dentiste_de_2000(s):
    """17 × 11,2 + 5 × 10 = 240,4 points, liquidés au 1er janvier 2000 au
    point de 200 F (test_asv_tranches.py)."""
    return _carriere(s, "chirurgien_dentiste_ou_sage_femme", 43, 1935, 65)


@pytest.mark.parametrize("annee,valeur", [
    (2003, 200 / FRANC),  # 200 F, exercices 1995 à 2006, sans revalorisation
    (2007, 30.49),
    (2008, 29.0),
    (2009, 28.0),
    (2010, 27.5),
    (2015, 27.5),
])
def test_la_pension_du_dentiste_de_2000_suit_la_grille(s, dentiste_de_2000, annee, valeur):
    """Liquidée avant 2007 : la valeur du I de l'article 3 du décret
    n° 2007-458 pour tous ses points, gelée à 27,50 € depuis 2010."""
    carriere, resultat = dentiste_de_2000
    servie = _servie(s, carriere, resultat, "asv_chirurgiens_dentistes", annee)
    assert servie.aujourd_hui == pytest.approx(240.4 * valeur, abs=0.02)


@pytest.fixture(scope="module")
def auxiliaire_de_2009(s):
    """Né en 1944, auxiliaire médical de 31 à 65 ans, parti au 1er janvier
    2009 : 22 points de 1975, 528 de 1976 à 1987, 440 de 1988 à 1997, 352 de
    1998 à 2005, 132 depuis 2006 (test_asv_tranches.py)."""
    return _carriere(s, "auxiliaire_medical", 31, 1944, 65)


def test_au_second_semestre_2009_la_pension_de_l_auxiliaire_suit_ses_tranches(
        s, auxiliaire_de_2009):
    """Points liquidés depuis 2008 : 22 × 2,50 + 528 × 2,47 + 440 × 2,37 +
    352 × 2,27 + 132 × 1,20 = 3 359,40 € (décret n° 2008-1044, art. 5, II,
    2° et III), au lieu des 3 647,60 € du départ revalorisés."""
    carriere, resultat = auxiliaire_de_2009
    servie = _servie(s, carriere, resultat, "asv_auxiliaires_medicaux", 2009)
    assert servie.au_depart == pytest.approx(3647.60, abs=0.01)
    assert servie.aujourd_hui == pytest.approx(3359.40, abs=0.01)


def test_depuis_2011_les_tranches_de_l_auxiliaire_sont_gelees(s, auxiliaire_de_2009):
    """22 × 2,30 + 528 × 2,20 + 440 × 1,90 + 352 × 1,60 = 2 611,40 €, en
    euros courants, en 2011 comme en 2020 ; seuls les 132 points depuis 2006
    suivent la valeur de service du régime."""
    carriere, resultat = auxiliaire_de_2009
    en_2011 = _servie(s, carriere, resultat, "asv_auxiliaires_medicaux", 2011).aujourd_hui
    en_2020 = _servie(s, carriere, resultat, "asv_auxiliaires_medicaux", 2020).aujourd_hui
    neufs_2011 = en_2011 - 2611.40
    neufs_2020 = en_2020 - 2611.40
    # Les 132 points neufs, à la valeur du régime : de 1,15 € à 1,40 € environ.
    assert 132 * 1.10 < neufs_2011 < neufs_2020 < 132 * 1.45
    assert neufs_2020 / neufs_2011 == pytest.approx(
        s.macro.coefficient_prix(2011, 2020), rel=1e-9)


@pytest.fixture(scope="module")
def auxiliaire_de_2007(s):
    """Né en 1942, auxiliaire médical de 31 à 65 ans, parti au 1er janvier
    2007 : 22 points de 1975, 1 320 de 1976 à 2005, 44 de 2006."""
    return _carriere(s, "auxiliaire_medical", 31, 1942, 65)


@pytest.mark.parametrize("annee,attendu", [
    (2008, 1386 * 2.60),               # I, II, 1° et III : 2,60 € pour tous
    (2009, 1342 * 2.54 + 44 * 1.20),   # second semestre 2009
])
def test_la_pension_de_l_auxiliaire_liquidee_avant_2008(s, auxiliaire_de_2007, annee, attendu):
    """Liquidée avant 2008 : la valeur du I, la même pour toutes les tranches,
    aux points d'avant 2006 ; celle du III aux points de 2006."""
    carriere, resultat = auxiliaire_de_2007
    servie = _servie(s, carriere, resultat, "asv_auxiliaires_medicaux", annee)
    assert servie.aujourd_hui == pytest.approx(attendu, abs=0.01)


def test_depuis_2011_l_auxiliaire_liquidee_avant_2008_est_a_2_42_euros(s, auxiliaire_de_2007):
    """1 342 × 2,42 = 3 247,64 €, gelés ; les 44 points de 2006 à la valeur
    du régime."""
    carriere, resultat = auxiliaire_de_2007
    servie = _servie(s, carriere, resultat, "asv_auxiliaires_medicaux", 2015)
    assert 44 * 1.10 < servie.aujourd_hui - 3247.64 < 44 * 1.45


@pytest.fixture(scope="module")
def laboratoire_de_2005(s):
    """Né en 1940, directeur de laboratoire de 42 à 65 ans, parti au
    1er janvier 2005 : 23 années de 131 points, 3 013 points."""
    return _carriere(s, "biologiste_liberal", 42, 1940, 65)


@pytest.mark.parametrize("annee,valeur", [
    (2007, 0.96),  # « 0,96 euros pour le second semestre de l'exercice 2007 »
    (2010, 0.96),
    (2011, 0.96 * 1.4213 / 1.40),  # revalorisés comme les tranches, sur les prix
])
def test_la_pension_du_laboratoire_liquidee_avant_2007(s, laboratoire_de_2005, annee, valeur):
    """Liquidée avant 2007 : la valeur du I de l'article 3 du décret
    n° 2007-597, 1,92 € puis 0,96 € au 1er juillet 2007."""
    carriere, resultat = laboratoire_de_2005
    servie = _servie(s, carriere, resultat, "asv_directeurs_laboratoire", annee)
    assert servie.aujourd_hui == pytest.approx(3013 * valeur, abs=0.05)


@pytest.mark.parametrize("annee", [2012, 2020])
def test_le_laboratoire_liquide_avant_2007_de_2012_a_2020(s, laboratoire_de_2005, annee):
    """0,96 € revalorisés sur les prix de 2010 et de 2011 (1,0366614), puis
    pas du tout de 2013 à 2020, l'inflation n'ayant pas atteint 2 % (décret
    n° 2007-597, art. 3, I, LEGIARTI000025678937) : 3 013 × 0,9952 =
    2 998,54 €."""
    carriere, resultat = laboratoire_de_2005
    servie = _servie(s, carriere, resultat, "asv_directeurs_laboratoire", annee)
    assert servie.aujourd_hui == pytest.approx(2998.54, abs=0.05)


def test_l_auxiliaire_liquidee_en_2006_est_a_2_48_euros_en_2010(s):
    """Points liquidés en 2006 : la valeur du II, 1°, celle du I, « 2,48 €
    pour l'exercice 2010 » : 1 342 × 2,48 = 3 328,16 €, plus les points de
    2006 qu'elle n'a pas (partie au 1er janvier 2006)."""
    carriere, resultat = _carriere(s, "auxiliaire_medical", 31, 1941, 65)
    servie = _servie(s, carriere, resultat, "asv_auxiliaires_medicaux", 2010)
    assert servie.aujourd_hui == pytest.approx(3328.16, abs=0.01)


def test_la_dentiste_liquidee_en_2022_garde_ses_tranches_gelees(s):
    """Points liquidés depuis 2007 : 145,6 × 23,25 € + 110 × 27,50 € =
    6 410,20 €, en euros courants, « à compter de l'exercice 2011 » (décret
    n° 2007-458, art. 3, II) ; les points depuis 2006 suivent la valeur du
    régime."""
    carriere, resultat = _carriere(s, "chirurgien_dentiste_ou_sage_femme", 27, 1955, 67)
    en_2022 = _servie(s, carriere, resultat, "asv_chirurgiens_dentistes", 2022).aujourd_hui
    en_2025 = _servie(s, carriere, resultat, "asv_chirurgiens_dentistes", 2025).aujourd_hui
    assert (en_2025 - 6410.20) / (en_2022 - 6410.20) == pytest.approx(
        s.macro.coefficient_prix(2022, 2025), rel=1e-6)
