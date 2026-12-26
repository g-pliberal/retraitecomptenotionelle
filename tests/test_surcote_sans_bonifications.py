"""La surcote ne lit pas les bonifications de services, sauf droit ouvert avant 2013.

La loi n° 2011-1906 du 21 décembre 2011, article 86, écarte de la durée qui ouvre la surcote
« les bonifications de durée de services et majorations de durée d'assurance, à l'exclusion de
celles accordées au titre des enfants et du handicap, […] quel que soit le régime de retraite de
base au titre duquel elles ont été acquises » : au régime général (L. 351-1-2 du code de la
sécurité sociale) et chez les assurés qui en suivent la règle, artisans et commerçants
(L. 634-2), ministres des cultes (L. 382-27), salariés agricoles ; chez les exploitants
(L. 732-25-1 du code rural), les avocats (L. 723-10-1, puis L. 653-2), les libéraux (L. 643-3)
et les fonctionnaires (L. 14, III, du code des pensions).

Son V ne l'applique pas « aux assurés qui remplissent, avant le 1er janvier 2013, les conditions
d'âge et de durée d'assurance ouvrant droit au bénéfice de la majoration de pension » : ceux-là
gardent la rédaction d'avant, qui lit toute la durée d'assurance, bonifications comprises. La loi
n° 2010-1330, article 50, l'avait déjà écrit en novembre 2010, mais « n'est toutefois pas entré en
vigueur à ce jour » (réponse à la question n° 130559, Journal officiel du 19 juin 2012).

Le même homme partout, né un 1er janvier sauf mention : militaire dix-sept ans, soit
soixante-huit trimestres et les quatorze du cinquième (L. 12, i), puis un second métier. Chaque
nombre de trimestres est posé à la main depuis ces textes.
"""

from __future__ import annotations

import re

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

#: Le taux de la pension, que son détail écrit au millième de pour cent.
TAUX = re.compile(r"× taux ([0-9]+\.[0-9]+) ?%")
#: La majoration des exploitants et des libéraux, dont la pension n'a pas de taux.
MAJORATION = re.compile(r"× coefficient de majoration ([0-9]+\.[0-9]+)")

PRIVE = ("salarie_prive_non_cadre", "regime_general", 50.0)
TERRITORIAL = ("fonctionnaire_territorial_hospitalier", "cnracl", 75.0)
EXPLOITANT = ("exploitant_agricole", "msa_non_salaries", None)
LIBERAL = ("profession_liberale", "cnavpl", None)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _surcote(simulateur, metier, naissance, depart, *, mois=1, armee=23.0, second=40.0,
             trous=()) -> float:
    """Le coefficient de surcote de la pension du second métier : son taux sur le taux plein."""
    statut, regime, taux_plein = metier
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=1, sexe="H",
        age_liquidation=depart, macro=simulateur.macro,
        metiers=[Metier(affiliation="militaire", age_debut=armee),
                 Metier(affiliation=statut, age_debut=second)],
        interruptions={annee: "sans_activite" for annee in trous} or None)
    assert carriere.date_liquidation.mois == 1
    detail = next(p.detail for p in simulateur.scenario_actuel.calculer(carriere)
                  .pensions_par_regime if p.regime == regime)
    if taux_plein is None:
        trouve = MAJORATION.search(detail)
        return float(trouve.group(1)) if trouve else 1.0
    return float(TAUX.search(detail).group(1)) / taux_plein


@pytest.mark.parametrize("metier, trimestres", [
    (PRIVE, 6), (("salarie_agricole", "msa_salaries", 50.0), 6),
    (("artisan", "regime_general", 50.0), 6), (("ministre_du_culte", "cavimac", 50.0), 6),
    (("avocat", "cnbf", 100.0), 6), (TERRITORIAL, 6),
    (("ouvrier_etat", "fspoeie", 75.0), 6),
    (("agent_statutaire_canssm", "canssm_personnel", 75.0), 6), (EXPLOITANT, 6)])
def test_la_surcote_ne_lit_pas_le_cinquieme_du_militaire(simulateur, metier, trimestres):
    """Né en 1955, soixante-deux ans en janvier 2017, parti à soixante-six ans : soixante-huit
    trimestres d'armée et cent quatre au second métier, 172 pour 166 requis, soit six de
    surcote. Avec le cinquième, 186 : le modèle en servait quinze ou seize, tous ceux d'après
    ses soixante-deux ans. L'exploitant a quatre trimestres de plus au titre de l'année où il
    cesse, mais ils viennent après la date d'effet, et la surcote s'arrête à elle."""
    assert _surcote(simulateur, metier, 1955, 66.0) == pytest.approx(
        1.0 + 0.0125 * trimestres, abs=2e-5)


@pytest.mark.parametrize("metier, trimestres", [
    (PRIVE, 0), (("artisan", "rsi", 50.0), 0), (("commercant", "rsi", 50.0), 0),
    (("avocat", "cnbf", 100.0), 0), (EXPLOITANT, 0)])
def test_la_regle_vaut_des_que_l_age_vient_apres_2012(simulateur, metier, trimestres):
    """Né en 1953, il a la durée avant 2013, cinquième compris, et l'âge, soixante et un ans et
    deux mois, en mars 2014 : les deux conditions ne sont pas remplies avant 2013. Parti à
    soixante-quatre ans, 164 trimestres pour 165 requis."""
    assert _surcote(simulateur, metier, 1953, 64.0) == pytest.approx(
        1.0 + 0.0125 * trimestres, abs=2e-5)


def test_l_exploitant_de_2027_ne_lit_pas_non_plus_le_cinquieme(simulateur):
    """Né en 1961, parti à soixante-six ans en janvier 2027, sous le calcul de 2026 : 172
    trimestres à sa date d'effet pour 168 requis, soit les quatre de 2026."""
    assert _surcote(simulateur, EXPLOITANT, 1961, 66.0) == pytest.approx(1.05, abs=2e-5)


@pytest.mark.parametrize("naissance, depart, trimestres, taux", [
    (1955, 66.0, 6, 0.0075), (1953, 64.0, 0, 0.0075), (1961, 66.0, 4, 0.0125),
    # Soixante ans et la durée avant 2013 : tous les trimestres civils depuis janvier 2008.
    (1948, 66.0, 23, 0.0075)])
def test_le_liberal_suit_la_meme_regle(simulateur, naissance, depart, trimestres, taux):
    """L. 643-3, I, porte la même phrase et la même réserve ; les mêmes hommes ont donc les
    mêmes trimestres, à 0,75 % avant septembre 2023 et 1,25 % depuis (R. 643-8)."""
    assert _surcote(simulateur, LIBERAL, naissance, depart) == pytest.approx(
        1.0 + taux * trimestres, abs=2e-5)


@pytest.mark.parametrize("metier, a_0_75, a_1_25", [
    # Les trimestres civils qui suivent janvier 2008 : trois en 2008, vingt de 2009 à 2013.
    (PRIVE, 3, 20), (("salarie_agricole", "msa_salaries", 50.0), 3, 20), (EXPLOITANT, 3, 20),
    (("artisan", "rsi", 50.0), 3, 20), (("ministre_du_culte", "cavimac", 50.0), 3, 20),
    # Le taux des avocats ne passe à 1,25 % que le 1er juillet 2010 (R. 723-39).
    (("avocat", "cnbf", 100.0), 9, 14),
    # Le code des pensions compte depuis le jour des soixante ans : quatre en 2008.
    (TERRITORIAL, 4, 20), (("ouvrier_etat", "fspoeie", 75.0), 4, 20),
    (("agent_statutaire_canssm", "canssm_personnel", 75.0), 4, 20)])
def test_le_droit_ouvert_avant_2013_garde_le_cinquieme(simulateur, metier, a_0_75, a_1_25):
    """Né en 1948, soixante ans en janvier 2008, les cent soixante trimestres requis dès 2007
    avec le cinquième : la surcote court de ses soixante ans à son départ, en janvier 2014 ;
    186 trimestres en laissent la place. Sans le cinquième, il n'en aurait que douze."""
    assert _surcote(simulateur, metier, 1948, 66.0) == pytest.approx(
        1.0 + 0.0075 * a_0_75 + 0.0125 * a_1_25, abs=2e-5)


@pytest.mark.parametrize("metier", [
    TERRITORIAL, ("ouvrier_etat", "fspoeie", 75.0),
    ("agent_statutaire_canssm", "canssm_personnel", 75.0)])
def test_le_fonctionnaire_parti_avant_2013_lit_le_cinquieme(simulateur, metier):
    """Le même, parti à soixante-quatre ans en janvier 2012 : 178 trimestres pour 160, les
    quatre de 2008 à 0,75 % et les douze de 2009 à 2011 à 1,25 %."""
    assert _surcote(simulateur, metier, 1948, 64.0) == pytest.approx(1.18, abs=2e-5)


@pytest.mark.parametrize("mois, trimestres", [(3, 16), (4, 4)])
def test_l_age_se_compare_au_1er_janvier_2013(simulateur, mois, trimestres):
    """Nés le 1er mars et le 1er avril 1952, ils ont soixante ans et neuf mois le 1er décembre
    2012 et le 1er janvier 2013 ; la durée, avec le cinquième, dès juillet 2012. Militaires de
    1975 à 1991, salariés de 1992 à 2016 : 182 trimestres pour 164, les seize de 2013 à 2016
    pour le premier ; 168 sans le cinquième, quatre pour le second."""
    assert _surcote(simulateur, PRIVE, 1952, 65.0 - (mois - 1) / 12, mois=mois,
                    armee=23.0 - (mois - 1) / 12, second=40.0 - (mois - 1) / 12) == pytest.approx(
        1.0 + 0.0125 * trimestres, abs=2e-5)


@pytest.mark.parametrize("naissance, depart, trous, trimestres", [
    # Requis : 162. Vingt ans de salariat au 31 décembre 2012, quatre-vingts trimestres et les
    # quatre-vingt-deux de l'armée : la durée est remplie ce jour-là, avant 2013.
    (1950, 66.0, range(1990, 1993), 12),
    # Requis : 161. Dix-neuf ans au 31 décembre 2012 : 158, et la durée ne vient qu'en 2013.
    (1949, 67.0, range(1989, 1994), 0)])
def test_la_duree_se_compare_au_1er_janvier_2013(simulateur, naissance, depart, trous,
                                                 trimestres):
    """Il a soixante ans avant 2013 ; reste la durée, que la rédaction d'avant compte avec le
    cinquième. Remplie avant 2013, elle garde toute la surcote d'après ; sinon, il n'a que 156
    trimestres, sans le cinquième."""
    assert _surcote(simulateur, PRIVE, naissance, depart, trous=trous) == pytest.approx(
        1.0 + 0.0125 * trimestres, abs=2e-5)
