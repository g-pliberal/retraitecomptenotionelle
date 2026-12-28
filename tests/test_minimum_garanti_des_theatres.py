"""Le minimum garanti de l'Opéra et de la Comédie-Française, lu à leurs décrets.

Les deux caisses servent un plancher au montant de l'article L. 17 du code des
pensions, et le modèle n'en servait aucun (décret n° 68-382, article 16 ; décret
n° 68-960, article 14).

* Jusqu'au 5 juillet 2008, leur barème est à elles : le montant entier à vingt-cinq
  ans de services effectifs, et « 4 % » de ce montant par année en dessous. L'Opéra y
  compte les années d'enfants depuis le 1er septembre 1995 (« par annuité
  liquidable »), la Comédie-Française depuis le 25 mars 1993 (« services effectifs et
  […] bonifications prévues à l'article 11 »), et seulement « de quinze à vingt-cinq
  ans ».
* Depuis, il est « calculé dans les conditions prévues à l'article L. 17 » : le
  barème de l'État, sans condition.
* Aux pensions de 2017 et après, il faut la durée, ou l'âge où s'annule la décote,
  minoré de neuf trimestres pour qui atteint l'âge d'ouverture en 2017 à un en 2021
  (articles 52, IV, et 51, IV). Qui avait cet âge avant 2017 garde l'ancien droit.

Les montants sont posés à la main. La référence part de 11 975,57 €, la valeur au 1er
janvier 2004 de l'indice majoré 227 (227 × 52,7558), revalorisée comme les pensions
civiles : + 2 % en 2005, 1,8 % en 2006 et en 2007, 1,1 % puis 0,8 % en 2008, 1 % en 2009,
0,9 % en 2010, 2,1 % en 2011 et en 2012, 1,3 % en 2013, soit 13 882,80 € en janvier 2015.
Jusqu'en 2012, un tableau en prend un indice plus bas : 220 en 2007, 221 en 2008 (loi
n° 2003-775, article 66, V). Avant 2004, c'est le traitement d'un indice majoré au point du
jour (décret n° 85-1148, articles 7 et 3).
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

OPERA = ("personnel_opera", "opera_de_paris")
COMEDIE = ("personnel_comedie_francaise", "comedie_francaise")

#: Les références posées à la main (voir l'en-tête).
EN_2015 = 11975.57 * 1.02 * 1.018 * 1.018 * 1.011 * 1.008 * 1.01 * 1.009 * 1.021 * 1.021 * 1.013
EN_2007 = 11975.57 * 220 / 227 * 1.02 * 1.018 * 1.018
EN_AOUT_2008 = 11975.57 * 221 / 227 * 1.02 * 1.018 * 1.018 * 1.011
#: Publiée à 1 258,32 € par mois en janvier 2023, après + 4 % en juillet 2022 et 0,8 % ce mois-là.
EN_2023 = 1258.32 * 12
EN_JANVIER_2022 = EN_2023 / 1.008 / 1.04
#: L'indice majoré 202, à « 29 408 F à compter du 1er novembre 1991 » pour cent points.
EN_JANVIER_1992 = 202 * 294.08 / 6.55957


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _pension(simulateur: Simulateur, caisse, naissance: int, mois: int, entree: float,
             depart: float, *, sortie: float | None = None, enfants: tuple[int, ...] = (),
             salaire: float = 0.4, prive: float = 22.0, quotite: float | None = None):
    """Une femme née un premier du mois, peu payée dans le `prive` depuis ses vingt-deux ans,
    dans cette caisse de son `entree` à son `depart`, ou à sa `sortie` si elle retourne au
    privé, à temps partiel si une `quotite` le dit ; ses `enfants` naissent un 1er mars.
    Rend la pension de la caisse et ses trimestres, lus à son détail."""
    statut, regime = caisse
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", mois_naissance=mois, jour_naissance=1,
        metiers=[Metier("salarie_prive_non_cadre", prive, 0.3),
                 Metier(statut, entree, salaire),
                 *([Metier("salarie_prive_non_cadre", sortie, 0.3)] if sortie else [])],
        age_liquidation=depart, macro=simulateur.macro, part_primes=0.0,
        nombre_enfants=len(enfants),
        naissances_enfants=tuple(f"{annee}-03-01" for annee in enfants),
        temps_partiel=None if quotite is None else {
            annee: quotite for annee in range(naissance + int(entree),
                                              naissance + int(sortie or depart) + 1)})
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = {p.regime: p for p in resultat.pensions_par_regime}[regime]
    return pension, int(re.search(r"× (\d+)/\d+", pension.detail).group(1))


@pytest.mark.parametrize("caisse", [OPERA, COMEDIE], ids=["opera", "comedie"])
def test_trente_ans_de_services_donnent_95_pour_cent_en_2015(simulateur, caisse):
    """Née en janvier 1950, entrée à trente-cinq ans, partie à soixante-cinq, en janvier
    2015 : trente ans de services, 57,5 % et quinze fois 2,5 points, soit 95 % de
    13 882,80 €, 13 188,66 €. Elle avait quarante ans, et soixante, avant 2017."""
    pension, services = _pension(simulateur, caisse, 1950, 1, 35.0, 65.0)
    assert services == 120
    assert pension.montant == pytest.approx(0.95 * EN_2015, abs=0.02)
    assert pension.montant == pytest.approx(13188.66, abs=0.02)


@pytest.mark.parametrize("caisse", [OPERA, COMEDIE], ids=["opera", "comedie"])
def test_jusqu_en_juillet_2008_quatre_pour_cent_par_annee(simulateur, caisse):
    """Née en janvier 1947, entrée à quarante ans, partie en janvier 2007 : vingt ans, 80 %
    de 12 268,42 €. Le barème de l'État n'en donnerait que 74,8 %."""
    pension, services = _pension(simulateur, caisse, 1947, 1, 40.0, 60.0)
    assert services == 80
    assert pension.montant == pytest.approx(0.80 * EN_2007, abs=0.02)
    assert pension.montant == pytest.approx(9814.74, abs=0.02)


@pytest.mark.parametrize("caisse", [OPERA, COMEDIE], ids=["opera", "comedie"])
def test_vingt_cinq_ans_donnent_le_montant_entier(simulateur, caisse):
    """La même, entrée à trente-cinq ans : vingt-cinq ans, le montant entier."""
    pension, services = _pension(simulateur, caisse, 1947, 1, 35.0, 60.0)
    assert services == 100
    assert pension.montant == pytest.approx(EN_2007, abs=0.02)


@pytest.mark.parametrize("caisse", [OPERA, COMEDIE], ids=["opera", "comedie"])
def test_les_annees_des_enfants_y_comptent_en_2007(simulateur, caisse):
    """Dans la caisse de vingt-cinq à quarante-cinq ans, elle y a deux enfants, qui valent
    deux ans : 88 % pour vingt ans de services. L'article 16 dit « par annuité liquidable »,
    l'article 14 « services effectifs et […] bonifications »."""
    pension, services = _pension(simulateur, caisse, 1947, 1, 25.0, 60.0, sortie=45.0,
                                 enfants=(1973, 1975))
    assert services == 88
    assert pension.montant == pytest.approx(0.88 * EN_2007, abs=0.02)


@pytest.mark.parametrize("caisse, naissance, part", [
    # L'Opéra : « par année de services effectifs », jusqu'au 1er septembre 1995.
    (OPERA, 1935, 0.80), (OPERA, 1936, 0.88),
    # La Comédie-Française : de même, jusqu'au 25 mars 1993.
    (COMEDIE, 1933, 0.80), (COMEDIE, 1934, 0.88)])
def test_les_annees_des_enfants_n_y_comptent_pas_toujours(simulateur, caisse, naissance, part):
    """La même carrière, d'une génération plus tôt : 88 trimestres liquidés, dont huit pour
    les enfants, qui n'entrent au minimum que depuis le décret de 1995 à l'Opéra, de 1993 à
    la Comédie-Française."""
    pension, services = _pension(simulateur, caisse, naissance, 1, 25.0, 60.0, sortie=45.0,
                                 enfants=(naissance + 26, naissance + 28))
    reference = simulateur.scenario_actuel.minimum_garanti.reference(naissance + 60)[0]
    assert services == 88
    assert pension.montant == pytest.approx(part * reference, abs=0.02)


@pytest.mark.parametrize("caisse, entree, part", [
    (OPERA, 57.0, 0.32), (COMEDIE, 53.0, 0.48)], ids=["opera", "comedie"])
def test_avant_1995_et_1993_aucune_duree_n_est_exigee(simulateur, caisse, entree, part):
    """« Le montant de la pension ne peut être inférieur […], par année de services
    effectifs », à 4 % : sans réserve, donc à la pension de soixante-cinq ans de qui n'a pas
    les quinze ans non plus (Opéra, article 11 bis ; Comédie-Française, article 6 bis). Née
    en janvier 1927, partie en janvier 1992 : huit ans à l'Opéra, douze à la
    Comédie-Française, sur 9 056,11 €. Les deux caisses ne renvoient ces pensions au minimum
    du régime général qu'en 1995 et en 1993."""
    pension, services = _pension(simulateur, caisse, 1927, 1, entree, 65.0)
    assert services == round(part * 100)
    assert pension.montant == pytest.approx(part * EN_JANVIER_1992, abs=0.02)


def test_a_temps_partiel_l_opera_ouvre_a_la_duree_entiere(simulateur):
    """L'article 16 vise depuis 1995 les pensions « des articles 6 et 11 », quinze et dix ans
    de services, où « les périodes de travail à temps partiel sont comptées pour la totalité
    de leur durée » (article 6, II). Seize ans à mi-temps ouvrent donc le minimum, et n'en
    rémunèrent que huit (article 13 ter, II) : 32 % de 11 192,58 €, en janvier 2002."""
    pension, services = _pension(simulateur, OPERA, 1942, 1, 44.0, 60.0, salaire=0.3,
                                 quotite=0.5)
    assert pension.montant == pytest.approx(3581.63, abs=0.02)


def test_sous_quinze_ans_la_comedie_francaise_n_en_sert_aucun(simulateur):
    """Douze ans de services, partie en janvier 2007 : l'article 14 ne parle que des
    pensions « de quinze à vingt-cinq ans »."""
    pension, services = _pension(simulateur, COMEDIE, 1947, 1, 48.0, 60.0)
    assert services == 48
    assert "porté au minimum garanti" not in pension.detail


@pytest.mark.parametrize("entree, trimestres, part", [(48.0, 48, 0.48), (52.0, 32, None)])
def test_l_opera_le_sert_des_dix_ans(simulateur, entree, trimestres, part):
    """L'article 16 vise les pensions des articles 6 et 11, et le second n'en ouvre aux
    artistes de la danse, que le modèle suit, qu'« après un minimum de dix années » :
    48 % pour douze ans, rien pour huit."""
    pension, services = _pension(simulateur, OPERA, 1947, 1, entree, 60.0)
    assert services == trimestres
    if part is None:
        assert "porté au minimum garanti" not in pension.detail
    else:
        assert pension.montant == pytest.approx(part * EN_2007, abs=0.02)


def test_a_temps_partiel_les_dix_ans_de_l_opera_se_lisent_a_temps_plein(simulateur):
    """Le temps partiel compte « pour la totalité de [sa] durée » (article 6, II) : quinze ans à
    mi-temps ouvrent le minimum, si peu payés que chaque année n'y valide pas ses quatre
    trimestres. Ils en liquident sept et demi, 30 % du montant entier de février 2002,
    11 192,58 € (indice majoré 216, à 51,8175 € le point)."""
    pension, services = _pension(simulateur, OPERA, 1942, 2, 45.0, 60.0, quotite=0.5, salaire=0.2)
    assert services == 30
    assert pension.montant == pytest.approx(0.30 * 11192.58, abs=0.02)


@pytest.mark.parametrize("caisse", [OPERA, COMEDIE], ids=["opera", "comedie"])
@pytest.mark.parametrize("enfants, part", [((), 0.74), ((1974, 1976), 0.771)])
def test_depuis_juillet_2008_le_bareme_est_celui_de_l_etat(simulateur, caisse, enfants, part):
    """Née en août 1948, dans la caisse de vingt-cinq à quarante-cinq ans, partie en août
    2008 : vingt ans valent 58,5 % et cinq fois 3,1 points, 74 % de 12 459,76 €. Des deux
    années d'enfants, une seule compte en 2008 (loi n° 2003-775, article 66, V) : 77,1 %."""
    pension, _ = _pension(simulateur, caisse, 1948, 8, 25.0, 60.0, sortie=45.0,
                          enfants=enfants)
    assert pension.montant == pytest.approx(part * EN_AOUT_2008, abs=0.02)


@pytest.mark.parametrize("caisse, part", [(OPERA, 0.90), (COMEDIE, 0.82)],
                         ids=["opera", "comedie"])
def test_le_premier_juillet_2008_les_deux_caisses_different(simulateur, caisse, part):
    """Du 1er au 5 juillet 2008, les 4 % restent. Née en juillet 1948, dans la caisse depuis
    janvier 1988, où naissent deux enfants : vingt ans et demi. L'Opéra compte toujours
    « par annuité liquidable », les deux années d'enfants comprises. La Comédie-Française
    compte les « bonifications prévues à l'article 11 », et ce jour-là l'article 11 n'a plus
    celles des enfants, passées à l'article 11 bis."""
    pension, _ = _pension(simulateur, caisse, 1948, 7, 39.5, 60.0, enfants=(1989, 1991))
    assert pension.montant == pytest.approx(part * EN_AOUT_2008, abs=0.02)


@pytest.mark.parametrize("quotite, annees", [(0.7, 14), (0.5, 10)])
def test_en_2008_l_annee_d_enfants_n_entre_pas_au_c(simulateur, quotite, annees):
    """« Le décompte des années de services mentionné au b de l'article L. 17 prend en
    compte les bonifications » (loi n° 2003-775, article 66, V) : au b seul, que n'ouvrent
    pas quatorze ans de services et une année d'enfants (Conseil d'État, 28 février 2007,
    n° 288769). Le c donne le quinzième par année du montant de quinze ans, 57,1 % de
    l'indice 227. Vingt ans à temps partiel en valent quatorze à 70 %, dix à 50 %."""
    pension, _ = _pension(simulateur, OPERA, 1948, 8, 25.0, 60.0, sortie=45.0,
                          enfants=(1974, 1976), quotite=quotite)
    assert pension.montant == pytest.approx(
        0.571 * 227 / 221 * EN_AOUT_2008 * annees / 15, abs=0.02)


@pytest.mark.parametrize("depart, servi", [(63.75, False), (64.0, True)])
def test_depuis_2017_il_faut_l_age_minore_a_la_comedie_francaise(simulateur, depart, servi):
    """Née en juin 1959, elle ouvre son droit à soixante et un ans, en juin 2020 (article
    51, I, A, 4°). Sa décote s'annule à soixante-six ans moins cinq trimestres (article
    12, V), soit 64 ans et 9 mois, et le minimum s'ouvre trois trimestres plus tôt
    (article 51, IV), à soixante-quatre ans. Entrée dans le privé à trente ans, elle n'a pas
    la durée."""
    pension, _ = _pension(simulateur, COMEDIE, 1959, 6, 45.0, depart, prive=30.0)
    assert ("porté au minimum garanti" in pension.detail) is servi


def test_soixante_ans_avant_2017_gardent_l_ancien_droit(simulateur):
    """Née en novembre 1956, elle a soixante ans en novembre 2016 : partie en novembre
    2018, avec une décote, elle garde le minimum sans condition (article 51, IV)."""
    pension, _ = _pension(simulateur, COMEDIE, 1956, 11, 45.0, 62.0)
    assert "porté au minimum garanti" in pension.detail


def test_sous_quinze_ans_la_comedie_francaise_sert_le_d_depuis_2017(simulateur):
    """Née en janvier 1958, entrée à cinquante-cinq ans, partie à soixante-cinq, en janvier
    2023, avec dix ans de services. L'article 14 renvoie au d de L. 17, qui rapporte le
    montant plein à la durée « nécessaire pour obtenir le pourcentage maximum d'une pension
    civile et militaire de retraite » : 167 trimestres à sa génération, quand la
    Comédie-Française ne lui en demande que 165. 40/167 de 15 099,84 €, 3 616,73 €, et non
    les 5 788,27 € du c."""
    pension, services = _pension(simulateur, COMEDIE, 1958, 1, 55.0, 65.0, salaire=0.3)
    assert services == 40
    assert "× 40/165" in pension.detail
    assert pension.montant == pytest.approx(EN_2023 * 40 / 167, abs=0.02)


def test_sous_quinze_ans_l_opera_sert_le_d_depuis_2017(simulateur):
    """Née en janvier 1980, entrée à trente ans, partie à quarante-deux, en janvier 2022 :
    douze ans. Une pension civile qui s'ouvre avant soixante ans prend la durée de qui les a
    l'année de l'ouverture (loi n° 2003-775, article 5, VI) : à quarante ans en 2020, celle
    de la génération 1960, 167 trimestres."""
    pension, services = _pension(simulateur, OPERA, 1980, 1, 30.0, 42.0, salaire=0.2)
    assert services == 48
    assert pension.montant == pytest.approx(EN_JANVIER_2022 * 48 / 167, abs=0.02)


@pytest.mark.parametrize("depart, servi", [(41.0, False), (41.25, True)])
def test_depuis_2017_il_faut_l_age_minore_a_l_opera(simulateur, depart, servi):
    """Née en mars 1980, la danseuse a quarante ans en mars 2020. Sa décote s'annule à
    quarante-deux ans (article 14, II), et le minimum s'ouvre trois trimestres plus tôt
    (article 52, IV), à 41 ans et 3 mois."""
    pension, _ = _pension(simulateur, OPERA, 1980, 3, 24.0, depart)
    assert ("porté au minimum garanti" in pension.detail) is servi
