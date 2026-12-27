"""Les services de l'Opéra et de la Comédie-Française d'avant juillet 2008, et ceux du
personnel de la caisse des mines : au jour, arrondis une fois, le temps partiel à sa fraction.

Le modèle les comptait en trimestres civils entiers, chaque année à part, et le temps partiel
en entier.

* Aux deux théâtres, « la fraction de semestre supérieure ou égale à trois mois est comptée
  pour six mois. La fraction de semestre inférieure à trois mois est négligée » (Opéra,
  décret n° 68-382, article 14, Journal officiel du 30 avril 1968, LEGIARTI000006765559 et
  LEGIARTI000006765560 ; Comédie-Française, décret n° 68-960, article 12,
  LEGIARTI000006765442), jusqu'au 1er juillet 2008, où le trimestre remplace le semestre.
* Leur temps partiel ne compte à la pension que « pour la fraction de [sa] durée » : à
  l'Opéra depuis le 1er septembre 1995 (article 13 ter, II, LEGIARTI000006765558), à la
  Comédie-Française depuis le 25 mars 1993, par renvoi à L. 11 du code des pensions (article
  13 bis, LEGIARTI000006765444). Avant, aucun texte lu ne le réduit : il compte en entier.
* Le personnel de la caisse des mines a, « par référence », les règles « du code des pensions
  civiles et militaires de retraite » (statut, titre II, article 40, JORFARTI000021334678) :
  la fraction de semestre jusqu'en 2003, celle de quarante-cinq jours depuis 2004 (R. 26),
  le temps partiel à sa quotité (L. 11), la durée d'assurance au jour (L. 14).

Chaque cas est posé à la main : l'agent né le 1er du mois entre au mois de son anniversaire et
part au premier du mois où il atteint l'âge demandé ; ses services courent de l'un à l'autre,
à trente jours le mois.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

pytestmark = pytest.mark.rapide

OPERA = ("personnel_opera", "opera_de_paris")
COMEDIE = ("personnel_comedie_francaise", "comedie_francaise")
BANQUE = ("agent_banque_de_france", "banque_de_france")
MINES = ("agent_statutaire_canssm", "canssm_personnel")
ETAT = ("fonctionnaire_etat", "fonction_publique_etat")

DETAIL = re.compile(r"× taux ([0-9]+[.,][0-9]+) ?% × ([0-9]+)/([0-9]+)")


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _pension(simulateur: Simulateur, caisse, naissance: tuple[int, int], entree: float,
             depart: float, a_mi_temps=(), quotite: float = 0.5, salaire: float = 1.0):
    """La pension que `caisse` sert à qui y fait toute sa carrière, de son `entree` à son
    `depart`, à temps partiel les années `a_mi_temps`."""
    statut, regime = caisse
    annee, mois = naissance
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, sexe="H", mois_naissance=mois, jour_naissance=1,
        metiers=[Metier(statut, entree, salaire)], age_liquidation=depart,
        macro=simulateur.macro, part_primes=0.0,
        temps_partiel={a: quotite for a in a_mi_temps} or None)
    return {p.regime: p for p in simulateur.scenario_actuel.calculer(
        carriere).pensions_par_regime}[regime]


def _compte(pension) -> tuple[int, int, float]:
    """Les trimestres liquidés, la durée requise et le taux que le détail écrit."""
    taux, liquides, requis = DETAIL.search(pension.detail).groups()
    return int(liquides), int(requis), float(taux.replace(",", "."))


# -- les deux théâtres : le semestre ---------------------------------------------------

@pytest.mark.parametrize("caisse, naissance, entree, depart, trimestres", [
    # Janvier 1965 à octobre 1994 : 29 ans et 9 mois, 59 semestres et trois mois.
    pytest.param(OPERA, (1940, 1), 25.0, 54.75, 120, id="opera_trois_mois_en_font_six"),
    # Un mois de moins : 59 semestres et deux mois.
    pytest.param(OPERA, (1940, 1), 25.0, 54 + 8 / 12, 118, id="opera_deux_mois_se_negligent"),
    # Août 1965 à août 1995 : trente ans, que deux années entamées réduisaient d'un trimestre.
    pytest.param(OPERA, (1940, 8), 25.0, 55.0, 120, id="opera_trente_ans_ronds"),
    # Janvier 1965 à avril 2000 : 35 ans et 3 mois, 70 semestres et trois mois.
    pytest.param(COMEDIE, (1940, 1), 25.0, 60.25, 142, id="comedie_trois_mois_en_font_six"),
    # Janvier 1975 à avril 2007 : 32 ans et 3 mois, 64 semestres et trois mois. La Banque de
    # France, elle, compte au trimestre depuis ce 1er avril.
    pytest.param(OPERA, (1950, 1), 25.0, 57.25, 130, id="opera_avril_2007"),
    pytest.param(BANQUE, (1947, 1), 28.0, 60.25, 129, id="banque_avril_2007"),
    # Avril 1975 à juin 2008 : 33 ans et deux mois, négligés ; mai 1975 à juillet 2008 : les
    # deux mêmes mois, soixante jours, font un trimestre.
    pytest.param(OPERA, (1950, 4), 25.0, 58 + 2 / 12, 132, id="opera_juin_2008"),
    pytest.param(OPERA, (1950, 5), 25.0, 58 + 2 / 12, 133, id="opera_juillet_2008"),
])
def test_les_theatres_arrondissent_au_semestre_jusqu_en_juin_2008(
        simulateur, caisse, naissance, entree, depart, trimestres):
    assert _compte(_pension(simulateur, caisse, naissance, entree, depart))[0] == trimestres


# -- les deux théâtres : le temps partiel ----------------------------------------------

@pytest.mark.parametrize("caisse, naissance, entree, depart, trimestres", [
    pytest.param(OPERA, (1940, 8), 25.0, 55.0, 120, id="opera_aout_1995"),
    pytest.param(OPERA, (1940, 10), 25.0, 55.0, 100, id="opera_octobre_1995"),
    pytest.param(COMEDIE, (1933, 3), 30.0, 60.0, 120, id="comedie_mars_1993"),
    pytest.param(COMEDIE, (1933, 4), 30.0, 60.0, 100, id="comedie_avril_1993"),
])
def test_leur_temps_partiel_compte_a_sa_fraction_depuis_1995_et_1993(
        simulateur, caisse, naissance, entree, depart, trimestres):
    """Trente ans de services, dont dix à mi-temps, de 1980 à 1989 : vingt-cinq ans, cent
    trimestres, aux pensions prises depuis que le décret le dit ; trente ans avant."""
    pension = _pension(simulateur, caisse, naissance, entree, depart, range(1980, 1990))
    assert _compte(pension) == (trimestres, 150, 75.0)


@pytest.mark.parametrize("caisse, naissance, entree, depart, quotite, trimestres, montant", [
    # Vingt-deux ans à mi-temps, onze ans, 44 % du traitement ; mais « 4 p. 100 » du minimum
    # par année, 44 % de 11 192,58 €, font davantage.
    pytest.param(OPERA, (1942, 1), 38.0, 60.0, 0.5, 44, 4924.74, id="opera"),
    # Vingt-deux ans à 80 % : 17 ans, 7 mois et 6 jours, soit 35 semestres et 36 jours, qui se
    # négligent : 17 ans et demi, 70 % du minimum.
    pytest.param(COMEDIE, (1940, 1), 40.0, 62.0, 0.8, 70, 7834.81, id="comedie"),
])
def test_leur_minimum_garanti_compte_les_memes_services(
        simulateur, caisse, naissance, entree, depart, quotite, trimestres, montant):
    """En janvier 2002, le montant entier est le traitement de l'indice majoré 216, à 51,8175 €
    le point : 11 192,58 €."""
    pension = _pension(simulateur, caisse, naissance, entree, depart, range(1980, 2003),
                       quotite, salaire=0.4)
    assert _compte(pension)[:2] == (trimestres, 150)
    assert pension.montant == pytest.approx(montant, abs=0.02)


def test_dix_ans_justes_ouvrent_le_minimum_garanti_de_l_opera(simulateur):
    """Février 1992 à février 2002 : dix ans, quand les années civiles n'en faisaient que 39
    trimestres. L'Opéra sert son minimum « après un minimum de dix années » (article 11) :
    40 % de 11 192,58 €."""
    pension = _pension(simulateur, OPERA, (1942, 2), 50.0, 60.0, salaire=0.3)
    assert _compte(pension)[:2] == (40, 150)
    assert pension.montant == pytest.approx(0.40 * 11192.58, abs=0.02)


def test_neuf_ans_et_neuf_mois_ne_l_ouvrent_pas(simulateur):
    """L'arrondi au semestre est du décompte final : il fait quarante trimestres liquidés, et
    n'ouvre aucun droit."""
    pension = _pension(simulateur, OPERA, (1942, 2), 50.25, 60.0, salaire=0.3)
    assert _compte(pension)[:2] == (40, 150)
    assert "minimum garanti" not in pension.detail


# -- la caisse des mines : le code des pensions ----------------------------------------

CARRIERES_DES_MINES = {
    # Janvier 1965 à octobre 2000 : 35 ans et 9 mois, 71 semestres et trois mois.
    "au_semestre_jusqu_en_2003": ((1940, 1), 25.0, 60.75, (), (144, 150, 75.0)),
    # Mars 1975 à novembre 2010 : 35 ans et 8 mois, 142 trimestres et soixante jours. La décote,
    # à 0,625 % le trimestre, n'en compte que huit : elle s'annule à soixante-deux ans et demi.
    "au_trimestre_depuis_2004": ((1950, 3), 25.0, 60 + 8 / 12, (), (143, 162, 71.25)),
    # Janvier 1970 à juin 2010 : 161 trimestres et soixante jours, arrondis aux 162 requis ;
    # la pension au pourcentage maximum ne porte pas de décote (Conseil d'État, 2 février
    # 2010, n° 311495).
    "au_maximum_sans_decote": ((1950, 1), 20.0, 60 + 5 / 12, (), (162, 162, 75.0)),
    # Quarante ans, dont dix à mi-temps : 140 trimestres liquidés, mais 160 à la durée
    # d'assurance, deux de moins que les 162 requis, à 0,625 % chacun.
    "dix_ans_a_mi_temps": ((1950, 3), 20.0, 60.0, range(1990, 2000), (140, 162, 74.063)),
    # Vingt-cinq ans à mi-temps, partis à soixante-cinq ans : cinquante trimestres.
    "tout_a_mi_temps": ((1950, 3), 40.0, 65.0, range(1990, 2016), (50, 162, 75.0)),
}


@pytest.mark.parametrize("cle", CARRIERES_DES_MINES)
def test_la_caisse_des_mines_compte_comme_le_code_des_pensions(simulateur, cle):
    """Le compte posé à la main, et la pension entière du fonctionnaire de l'État qui a la
    même carrière et le même traitement (statut, articles 34 et 40)."""
    naissance, entree, depart, a_mi_temps, compte = CARRIERES_DES_MINES[cle]
    mines, etat = (_pension(simulateur, caisse, naissance, entree, depart, a_mi_temps)
                   for caisse in (MINES, ETAT))
    assert _compte(mines) == compte
    assert mines.montant == pytest.approx(etat.montant, abs=0.01)


def test_le_minimum_garanti_des_mines_compte_le_mi_temps_a_moitie(simulateur):
    """Vingt-cinq ans à mi-temps, douze ans et demi de services : par année, un quinzième de
    57,5 % du montant (L. 17, d), 13 882,80 € en janvier 2015 : 6 652,18 €."""
    pension = _pension(simulateur, MINES, (1950, 1), 40.0, 65.0, range(1990, 2016), salaire=0.5)
    assert pension.montant == pytest.approx(13882.80 * 0.575 * 12.5 / 15, abs=0.02)
