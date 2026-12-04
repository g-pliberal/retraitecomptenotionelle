"""Les annuités du chef d'exploitation agricole d'avant 1981 : quinze points
au moins, et une annuité de plus en 1968, 1969 et 1970 (action 131).

LE PLANCHER. Chacun des barèmes qui donnent les points de ces années commence
à quinze points : décret n° 67-570 du 21 juin 1967, article 3, pour les
années 1952 à 1966 (« Au-dessous de [...] 133,60 F : 15 ») et article 4 pour
1967 à 1972 (« Au-dessous de 427 F : 15 »), décret n° 74-443 du 15 mai 1974,
article 1er, pour 1973 et après (« Au plus égal à 384 F : 15 »), ses limites
multipliées par 1,20 à partir de 1976 (décret n° 75-97). R. 732-69 du code
rural (LEGIARTI000006597478) les garde : « Pour les années antérieures à
1981, le nombre de points résulte des dispositions des décrets [...] ». Le
simulateur n'a pas le revenu cadastral qui range l'année dans son barème, et
la convention qui le déduirait du revenu attend une décision du
propriétaire : les années restent au rendement de leurs cotisations, mais
jamais sous quinze points. Pour une pension prise depuis 1994, R. 732-73
(LEGIARTI000006597482) porte à seize les points « en application des
articles R. 732-69 à R. 732-72 », « l'année 1952 comptant pour une
demi-année ». L'exercice 1952 ne cotise que pour moitié (décret
n° 52-1166, article 45) : ses points au barème attendent une décision du
propriétaire, et elle n'a que les 8 points du plancher de seize.

LES ANNUITÉS SUPPLÉMENTAIRES. Décret n° 68-571 du 26 juin 1968, article 1er :
en 1968, 1969 et 1970, les cotisations du chef non retraité donnent lieu « à
la validation d'une annuité supplémentaire d'un montant égal à l'annuité
résultant de l'application de l'article 1121 du code rural au titre de la
même année », sans porter le total au-delà de trente annuités, que personne
n'atteint (le régime naît en 1952). L'annuité supplémentaire est celle du
barème, avant le plancher de seize de R. 732-73, que le décret n° 2005-368
n'étend pas au décret de 1968.

LA MAJORATION DES POINTS DE 1952 À 1972. Pour une pension prise du
1er juillet 1986 au 21 avril 2005, le décret n° 86-1084, article 2
(LEGIARTI000006769405) : « Pour l'application des dispositions du présent
article, sont exclues les années pour lesquelles des points supplémentaires
ont été accordés en application du décret susvisé du 26 juin 1968 ainsi que
les points afférents auxdites années. » D. 732-77 (LEGIARTI000006597491), qui
lui succède le 22 avril 2005, ne les exclut plus.

Chaque valeur attendue est posée à la main depuis ces textes ; les chefs sont
sur une très petite exploitation, 1 000 F de revenu par an, dont le
rendement vaut bien moins de quinze points.
"""
from __future__ import annotations

import re

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

FRANC = 6.55957


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _chef(naissance: int, debut: int, fin: int, age: float = 65.0) -> Carriere:
    """Chef d'exploitation de `debut` à `fin`, à 1 000 F de revenu par an."""
    return Carriere(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=age,
        lignes=[AnneeCarriere(annee=annee, revenu=1_000.0 / FRANC,
                              affiliation="exploitant_agricole")
                for annee in range(debut, fin + 1)])


def _detail(simulateur, carriere) -> str:
    return next(p.detail for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                if p.regime == "msa_non_salaries")


def _annuites(detail: str) -> float:
    trouve = re.search(r"annuités de chef d'avant 1981 : ([\d.]+) points", detail)
    assert trouve is not None, detail
    return float(trouve.group(1))


def _moyenne(detail: str) -> float:
    trouve = re.search(r"pour une moyenne de ([\d.]+) points par an", detail)
    assert trouve is not None, detail
    return float(trouve.group(1))


def test_une_pension_de_1984_sert_quinze_points_par_annuite_d_avant_1981(simulateur):
    """Né le 15 janvier 1919, chef de 1952 à 1983, parti à soixante-cinq ans
    en 1984 : avant la majoration de 1986 et le plancher de seize. 15 points
    de 1953 à 1980, et 15 de plus en 1968, 1969 et 1970 : 28 × 15 + 3 × 15 =
    465 points ; 1952 reste au rendement ; 1981 à 1983 ont les 15 points du
    barème de 1981."""
    detail = _detail(simulateur, _chef(1919, 1952, 1983))
    assert _annuites(detail) == 465.0
    assert "45.00 points × valeur de service" in detail, detail


def test_une_pension_de_1995_porte_ces_annuites_a_seize_et_exclut_1968_a_1970_de_la_majoration(
        simulateur):
    """Né le 15 janvier 1930, chef de 1952 à 1980, parti à soixante-cinq ans
    en 1995. R. 732-73 : 8 points en 1952, 16 de 1953 à 1980 ; les annuités
    supplémentaires de 1968 à 1970 restent de 15. 8 + 28 × 16 + 3 × 15 = 501
    points. La majoration du décret n° 86-1084 écarte 1968, 1969 et 1970 et
    leurs points : P = (8 + 17 × 16) / 18 = 15,56 points par an."""
    detail = _detail(simulateur, _chef(1930, 1952, 1980))
    assert _annuites(detail) == 501.0
    assert _moyenne(detail) == 15.56


def test_une_pension_de_2010_compte_1968_a_1970_dans_la_majoration(simulateur):
    """Né le 15 janvier 1945, chef de 1966 à 1980, parti à soixante-cinq ans
    en 2010 : D. 732-77 n'exclut plus les années des annuités
    supplémentaires. 15 × 16 + 3 × 15 = 285 points ; de 1966 à 1972,
    P = (4 × 16 + 3 × (16 + 15)) / 7 = 157 / 7 = 22,43 points par an."""
    detail = _detail(simulateur, _chef(1945, 1966, 1980))
    assert _annuites(detail) == 285.0
    assert _moyenne(detail) == 22.43


def test_le_conjoint_collaborateur_n_a_pas_les_annuites_du_chef(simulateur):
    """Le barème compte les cotisations du chef (« du 1°, b, de
    l'article 1123 ») : le collaborateur des mêmes années n'a ni plancher ni
    annuité supplémentaire."""
    carriere = _chef(1930, 1952, 1980)
    carriere = Carriere(
        annee_naissance=1930, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=65.0,
        lignes=[AnneeCarriere(annee=ligne.annee, revenu=ligne.revenu,
                              affiliation="collaborateur_agricole")
                for ligne in carriere.lignes])
    assert "annuités de chef d'avant 1981" not in _detail(simulateur, carriere)


def test_la_pension_de_2028_compte_ces_annuites_dans_ses_points_d_avant_2016(simulateur):
    """Né le 15 janvier 1950, chef de 1968 à 1980, salarié ensuite jusqu'en
    2012, parti en février 2028 à soixante-dix-huit ans : R. 732-66 lit les
    points d'avant 2016 « en application des articles R. 732-69 à R. 732-77
    [...] dans leur rédaction antérieure au décret n° 2025-1409 », R. 732-73
    compris : le plancher de seize vaut encore, par ce seul renvoi (le modèle
    servait quinze jusqu'au 4 décembre 2026). 16 + 15 en 1968, 1969 et 1970, l'annuité supplémentaire
    étant celle du barème, 16 en 1971 et 1972 ; la majoration de R. 732-67 lit
    P = (3 × 31 + 2 × 16) / 5 = 25 points par an."""
    carriere = Carriere(
        annee_naissance=1950, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=78.0,
        lignes=[AnneeCarriere(annee=annee, revenu=1_000.0 / FRANC,
                              affiliation="exploitant_agricole" if annee < 1981
                              else "salarie_prive_non_cadre")
                for annee in range(1968, 2013)])
    detail = _detail(simulateur, carriere)
    trouve = re.search(r"majorés de [\d.]+%, pour une moyenne de ([\d.]+) points par an", detail)
    assert trouve is not None, detail
    assert float(trouve.group(1)) == 25.0
