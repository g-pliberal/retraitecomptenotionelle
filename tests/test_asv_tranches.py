"""L'ASV des professionnels de santé : les points d'avant les réformes de
2007-2008 et la valeur de service par tranche d'années d'acquisition.

Fiche préparée le 24 novembre 2026 hors du dépôt (dossier du projet
`architecture/asv-professionnels-de-sante/`), intégrée le 3 décembre. Chaque
montant attendu est un calcul posé à la main sur le texte (aucun exemple
publié par une caisse n'a été trouvé) :

- les points par année : 44 pour l'auxiliaire médical depuis le 1er juillet
  1975 (décret n° 75-891, art. 3) ; 11,2 pour le chirurgien-dentiste jusqu'en
  1994, 10 ensuite (décret n° 78-283, art. 3) ; 131 pour le directeur de
  laboratoire (décret n° 81-1046 : 4 585 KB après 35 ans) ;
- la valeur de service des points d'avant 2006, propre à leur tranche
  d'années (L. 645-5, deuxième alinéa) : décret n° 2008-1044, art. 5
  (auxiliaires), n° 2007-458, art. 3 (chirurgiens-dentistes), n° 2007-597,
  art. 3 (directeurs de laboratoire) ;
- avant les réformes, une valeur unique : 200 F pour le chirurgien-dentiste
  de 1995 à 2006 ; 6,10 € en euros courants pour la sage-femme depuis le
  9 mars 2008 (décret n° 2011-2002) ; le tarif de la consultation, 85 F au
  1er janvier 1990, pour le médecin (décret n° 72-968, art. 2 ; résumé du
  décret n° 90-1167).

Les points acquis depuis 2006 gardent la valeur de service du moteur, sauf
quand le texte en écrit une à la date d'effet (1,20 € pour l'exercice 2009 de
l'auxiliaire) : l'écart attendu est tout entier dans les années d'avant.
"""

from __future__ import annotations

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

FRANC = 6.55957


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _pension(s, statut: str, entree: int, naissance: int, depart: int, regime: str):
    c = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F",
        metiers=[Metier(statut, float(entree), 1.0)], age_liquidation=float(depart),
        macro=s.macro, mois_naissance=1)
    r = s.scenario_actuel.calculer(c)
    return next(p for p in r.pensions_par_regime if p.regime == regime)


def _points_et_service(detail: str) -> tuple[float, float]:
    """Les points et la valeur de service que la formule affiche."""
    points, reste = detail.split(" points × valeur de service ")
    return float(points.replace(",", "")), float(reste.split(" €")[0])


def test_auxiliaire_nee_en_1955_partie_en_2022(s):
    """352 points de 1980-1987 × 2,20 € + 440 de 1988-1997 × 1,90 € + 352 de
    1998-2005 × 1,60 € = 2 173,60 €, plus les points depuis 2006 (88 de 2006
    et 2007, 44 de 2008, 26,5 de 2009, 24,5 l'an ensuite et l'ajustement) à
    la valeur de service de 2022."""
    p = _pension(s, "auxiliaire_medical", 25, 1955, 67, "asv_auxiliaires_medicaux")
    assert "acquis de 1976 à 1987" in p.detail
    points, _ = _points_et_service(p.detail)
    depuis_2006 = points - 1144
    forfait = 88 + 44 + 26.5 + 12 * 24.5
    assert forfait < depuis_2006 < forfait + 12 * 9
    assert p.montant == pytest.approx(2173.60 + depuis_2006 * 1.379856, abs=0.05)


def test_auxiliaire_ne_en_1944_parti_en_2009(s):
    """Obligatoire au 1er juillet 1975 : 22 points de 1975, 44 l'an ensuite.
    Au premier semestre 2009, 2,60 € pour tous les points d'avant 2006,
    1,20 € pour l'exercice 2009 aux points depuis 2006 (décret n° 2008-1044,
    art. 5, II et III) : (22 + 30 × 44) × 2,60 + 3 × 44 × 1,20 = 3 647,60 €."""
    p = _pension(s, "auxiliaire_medical", 31, 1944, 65, "asv_auxiliaires_medicaux")
    assert p.montant == pytest.approx(3647.60, abs=0.01)


def test_chirurgienne_dentiste_nee_en_1955_partie_en_2022(s):
    """145,6 points de 1982-1994 × 23,25 € + 110 de 1995-2005 × 27,50 €
    (décret n° 2007-458, art. 3, depuis l'exercice 2011), plus les points
    depuis 2006 à la valeur de service de 2022."""
    p = _pension(s, "chirurgien_dentiste_ou_sage_femme", 27, 1955, 67,
                 "asv_chirurgiens_dentistes")
    points, _ = _points_et_service(p.detail)
    depuis_2006 = points - 255.6
    # Les points de la dernière année suivent le jour de naissance présumé
    # (garde des présomptions) : 164,49 sous le vocabulaire, 164,01 décalé.
    assert 160 < depuis_2006 < 170
    # Les points lus au détail sont arrondis au centième : 0,005 × 26,46 € près.
    assert p.montant == pytest.approx(3385.20 + 3025.00 + depuis_2006 * 26.46239, abs=0.15)


def test_chirurgien_dentiste_ne_en_1935_parti_en_2000(s):
    """17 × 11,2 + 5 × 10 = 240,4 points au point de 200 F."""
    p = _pension(s, "chirurgien_dentiste_ou_sage_femme", 43, 1935, 65,
                 "asv_chirurgiens_dentistes")
    assert p.montant == pytest.approx(240.4 * 200 / FRANC, abs=0.01)


@pytest.mark.parametrize("naissance,entree,points", [(1950, 34, 558), (1945, 39, 468)])
def test_sage_femme_au_point_de_6_10_euros_courants(s, naissance, entree, points):
    """6,10 € le point en euros courants depuis le 9 mars 2008 : 558 points
    en 2015, 468 en 2010."""
    p = _pension(s, "sage_femme", entree, naissance, 65, "asv_sages_femmes")
    assert p.montant == pytest.approx(points * 6.10, abs=0.01)


def test_directeur_de_laboratoire_ne_en_1945_parti_en_2010(s):
    """131 points par an de 1982 à 2007 ; du second semestre 2007 à 2010,
    1,20 € (1982-1986), 1,00 € (1987-1991), 0,80 € (1992-1996), 0,55 €
    (1997-2001) et 0,35 € (2002-2005) : 2 508,65 €, plus les points depuis
    2006 à la valeur de service du moteur, 0,307503 €."""
    p = _pension(s, "biologiste_liberal", 37, 1945, 65, "asv_directeurs_laboratoire")
    points, _ = _points_et_service(p.detail)
    depuis_2006 = points - 24 * 131
    assert depuis_2006 == pytest.approx(2 * 131 + 2 * 262, abs=40)
    assert p.montant == pytest.approx(2508.65 + depuis_2006 * 0.307503, abs=0.05)


def test_medecin_ne_en_1925_parti_en_1990(s):
    """Le point vaut le tarif de la consultation, 85 F au 1er janvier 1990."""
    p = _pension(s, "medecin_liberal", 40, 1925, 65, "asv_conventionnes")
    points, _ = _points_et_service(p.detail)
    assert p.montant == pytest.approx(points * 85 / FRANC, abs=0.01)


def _pension_au_mois(s, statut, entree, naissance, mois, depart, regime):
    """Née le 15 du mois : partie le premier du mois qui suit son anniversaire."""
    c = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F",
        metiers=[Metier(statut, float(entree), 1.0)], age_liquidation=float(depart),
        macro=s.macro, mois_naissance=mois, jour_naissance=15)
    r = s.scenario_actuel.calculer(c)
    return next(p for p in r.pensions_par_regime if p.regime == regime)


def test_les_tranches_du_laboratoire_gelees_de_2013_a_2020(s):
    """Revalorisées sur les prix de l'année précédente en 2011 et 2012, puis,
    « pour les exercices 2013 à 2020 inclus », des prix diminués de deux
    points, et pas du tout sous 2 % (décret n° 2007-597, art. 3, II,
    LEGIARTI000025678937) : l'inflation n'a pas atteint 2 %, la tranche
    1982-1986 reste à 1,20 € × 1,0366614 (prix de 2009 à 2011) = 1,244 € en
    2020."""
    p = _pension(s, "biologiste_liberal", 27, 1955, 65, "asv_directeurs_laboratoire")
    assert "acquis de 1982 à 1986 × 1.244 €" in p.detail


def test_les_points_neufs_du_laboratoire_a_0_30_euro_au_second_semestre_2007(s):
    """« 0,30 euros pour le second semestre de l'exercice 2007 » (art. 3,
    III) : parti en août 2007."""
    p = _pension_au_mois(s, "biologiste_liberal", 30, 1942, 7, 65,
                         "asv_directeurs_laboratoire")
    assert "acquis depuis 2006 × 0.3 €" in p.detail


#: Le tarif de la consultation au 1er janvier, de 1974 à 1993, en francs.
CONSULTATION = dict(zip(range(1974, 1994), (
    22, 27, 30, 32, 34, 38, 40, 46, 55, 60, 65, 70, 75, 80, 85, 85, 85, 90, 90, 100)))


@pytest.mark.exterieure("CARMF, rapport du directeur de 2012, pages 68 et 76")
@pytest.mark.parametrize("naissance,mois,francs", [
    *((depart - 65, 1, francs) for depart, francs in CONSULTATION.items()),
    (1929, 1, 100.0),      # partie en 1994
    (1930, 1, 101.2),      # au début de 1995 : 100 F × 1,012
    (1930, 8, 101.706),    # à la fin de 1995 : × 1,005 le 1er juillet
    (1931, 1, 103.7401),   # en 1996 : × 1,02
    (1932, 1, 104.985),    # en 1997 : × 1,012
    (1933, 1, 106.1398),   # en 1998 : × 1,011
    (1934, 1, 106.1398),   # au début de 1999, « de 106,1 à 102 F » au décret du 26 mars
    (1934, 8, 102.0),
])
def test_le_point_des_medecins_suit_la_consultation_puis_les_pensions(s, naissance, mois, francs):
    """« Jusqu'au 31 décembre 1993 la valeur du point est égale à la valeur du
    tarif de la consultation […]. A compter du 1er janvier 1994 la valeur du
    point est fixée à 100 F. Elle est revalorisée chaque année dans les
    conditions prévues pour les pensions du régime général » (décret n° 72-968,
    article 2, LEGIARTI000006765944), puis 102 F depuis le 28 mars 1999
    (LEGIARTI000006765945). Le tarif au 1er janvier de chaque année est celui que
    la CARMF publie (rapport du directeur de 2012, p. 76) ; elle dit la
    valeur de 1999 « en diminution de 3,9 % par rapport à celle de 1998 » (p. 68)."""
    p = _pension_au_mois(s, "medecin_liberal", 40, naissance, mois, 65, "asv_conventionnes")
    _, service = _points_et_service(p.detail)
    assert service == pytest.approx(francs / FRANC, abs=0.0003)  # 102 F s'écrivent 15,55 €


@pytest.mark.parametrize("regime,statut,annee,par_trimestre", [
    ("asv_conventionnes", "medecin_liberal", 1972, 7.54),
    ("asv_auxiliaires_medicaux", "auxiliaire_medical", 1975, 11.0),
    ("asv_directeurs_laboratoire", "biologiste_liberal", 1981, 32.75),
])
def test_l_annee_ou_le_regime_devient_obligatoire_compte_depuis_le_1er_juillet(
        s, regime, statut, annee, par_trimestre):
    """Obligatoire au 1er juillet 1972 pour le médecin (décret n° 72-968), 1975 pour
    l'auxiliaire médical (décret n° 75-891), 1981 pour le directeur de laboratoire
    (décret n° 81-1046). Cette année-là, qui exerçait déjà, qui s'installe le 15 février
    et qui s'installe le 15 mai ont chacun les deux trimestres du second semestre ; qui
    s'installe le 15 août, le dernier seul. Né un 15 décembre, à vingt-sept ans et tant de
    mois ; le même, installé en janvier suivant, n'a rien de cette année-là."""
    def points(mois):
        c = Carriere.depuis_parcours(
            annee_naissance=annee - 28, sexe="H",
            metiers=[Metier(statut, 27 + mois / 12, 1.0)], age_liquidation=65.0,
            macro=s.macro, mois_naissance=12, jour_naissance=15)
        r = s.scenario_actuel.calculer(c)
        return _points_et_service(next(
            p for p in r.pensions_par_regime if p.regime == regime).detail)[0]
    l_an_suivant = points(13)
    trimestres = {mois: round((points(mois) - l_an_suivant) / par_trimestre, 2)
                  for mois in (0, 2, 5, 8)}
    assert trimestres == {0: 2.0, 2: 2.0, 5: 2.0, 8: 1.0}


def test_au_premier_semestre_2007_le_directeur_de_laboratoire_garde_une_valeur_unique(s):
    """Décret n° 2007-597, article 3 : « 1,92 euros pour le premier semestre de
    l'exercice 2007 », quelle que soit l'année des points. Né en janvier 1941,
    en activité de 1971 à 2006, parti en 2007 : 131 points par an depuis le
    1er juillet 1981 (décret n° 81-1046), vingt-cinq ans et demi, 3 340,5
    points ; 3 340,5 × 1,92 € = 6 413,76 €."""
    pension = _pension(s, "biologiste_liberal", 30, 1941, 66, "asv_directeurs_laboratoire")
    assert _points_et_service(pension.detail) == (3340.5, 1.92)
    assert pension.montant == pytest.approx(6413.76, abs=0.01)


@pytest.mark.parametrize("mois,valeur", [(1, 15.55), (5, 15.55), (6, 13.0)])
def test_le_medecin_parti_au_premier_semestre_2012_a_15_55_euros(s, mois, valeur):
    """« 15,55 euros pour le premier semestre de l'exercice 2012 ; 13 euros à
    compter du second semestre de l'exercice 2012 » (décret n° 2011-1644,
    article 4, II, 2° et III, LEGIARTI000024853556). Qui a soixante-cinq ans le
    15 juin part le 1er juillet."""
    p = _pension_au_mois(s, "medecin_liberal", 31, 1947, mois, 65, "asv_conventionnes")
    assert _points_et_service(p.detail)[1] == pytest.approx(valeur)
