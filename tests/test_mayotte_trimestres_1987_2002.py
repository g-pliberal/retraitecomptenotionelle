"""Les trimestres supplémentaires de Mayotte pour 1987 à 2002 (fiche
``mayotte_trimestres_1987_2002``).

L'incendie de 1993 a détruit les archives de la caisse. Depuis les pensions prenant effet
le 1er janvier 2022, les assurés qui justifient d'au moins quatre trimestres de salariat à
Mayotte de 1987 à 2002 « bénéficient d'une majoration de leur durée d'assurance totale »
(décret n° 2003-589, article 8-1, LEGIARTI000044808996) : 60 % des trimestres retenus de la
période quand ils ont validé au moins 80 % de la durée maximale depuis 2003, puis 50, 40, 30,
20, 10 et 5 % à 70, 60, 50, 40, 30 et 20 %. Les trimestres retenus : 64 pour qui est né avant
1972, quatre de moins par année de naissance ensuite, « minoré[s] du nombre de trimestres
validés » par ailleurs. « La majoration [...], arrondie au trimestre inférieur », ne porte
pas la durée au-delà de celle du taux plein.

Chaque nombre attendu se pose à la main sur ces deux tables.
"""

import pytest

import facade
from facade import Carriere, Simulateur
from retraite_notionnelle import chronologie
from retraite_notionnelle.types_du_pont.carriere import Metier

MAYOTTE = "salarie_mayotte"
INDEPENDANT = "independant_mayotte"
METROPOLE = "salarie_prive_non_cadre"
MOTIF = "mayotte_trimestres_1987_2002"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur, naissance, depart, *metiers, mois=1, sans_activite=(),
              interruptions=None):
    """La carrière de l'assuré né le 1er du mois ``mois`` de ``naissance``, parti à
    ``depart`` ans ; ``sans_activite`` : les années où il ne travaille pas ;
    ``interruptions`` : les années de maladie ou de chômage, chacune avec son motif."""
    return simulateur.carriere_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=1, sexe="H",
        metiers=[Metier(statut, age, 1.0) for statut, age in metiers],
        age_liquidation=depart, part_primes=0.0,
        interruptions={**{annee: "sans_activite" for annee in sans_activite},
                       **(interruptions or {})})


def _supplementaires(simulateur, carriere):
    durees = facade.releve.construire(simulateur.scenario_actuel, carriere).durees
    lus = [a for a in durees.assimilees if a.motif == MOTIF]
    assert all(a.regime == "cssm_mayotte" and 1987 <= a.annee <= 2002 for a in lus)
    return sum(a.trimestres for a in lus)


def test_les_trimestres_supplementaires_entrent_au_taux_et_au_prorata(simulateur):
    # Né en 1963, salarié à Mayotte de trente ans, en 1993, à soixante-deux ans, en janvier
    # 2025 : 40 trimestres de 1993 à 2002, 88 sur 88 depuis 2003. 60 % des 24 qui manquent
    # aux 64 retenus font 14,4, soit 14 : 142 trimestres au lieu de 128, des 152 de sa
    # génération. Il en manque dix, à 2,5 % chacun : 37,5 % au lieu de 25 %.
    carriere = _carriere(simulateur, 1963, 62.0, (MAYOTTE, 30.0))
    assert _supplementaires(simulateur, carriere) == 14
    [pension] = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
    assert "taux 37.500% × 142/152" in pension.detail


@pytest.mark.parametrize("annees_travaillees, trimestres", [
    (18, 14),  # 72 trimestres sur 88, 81,8 % : 60 % de 24, 14,4
    (17, 12),  # 77,3 % : 50 %
    (14, 9),   # 63,6 % : 40 %, 9,6
    (11, 7),   # la moitié juste, « égale ou supérieure à 50 % » : 30 %, 7,2
    (9, 4),    # 40,9 % : 20 %, 4,8
    (7, 2),    # 31,8 % : 10 %, 2,4
    (5, 1),    # 22,7 % : 5 %, 1,2
    (4, 0),    # 18,2 % : rien sous 20 %
])
def test_la_part_suit_la_duree_validee_depuis_2003(simulateur, annees_travaillees, trimestres):
    carriere = _carriere(simulateur, 1963, 62.0, (MAYOTTE, 30.0),
                         sans_activite=range(2003 + annees_travaillees, 2025))
    assert _supplementaires(simulateur, carriere) == trimestres


@pytest.mark.parametrize("naissance, entree, trimestres", [
    (1971, 22.0, 14),  # 64 retenus, 40 validés de 1993 à 2002 : 60 % de 24
    (1972, 21.0, 12),  # 60 retenus, 40 validés : 60 % de 20
    (1975, 22.0, 14),  # 48 retenus, 24 validés depuis 1997 : 60 % de 24
    (1980, 20.0, 9),   # 28 retenus, 12 validés depuis 2000 : 60 % de 16, 9,6
    (1984, 18.0, 4),   # 12 retenus, 4 validés en 2002 : 60 % de 8, 4,8
])
def test_les_trimestres_retenus_suivent_l_annee_de_naissance(
        simulateur, naissance, entree, trimestres):
    # Partis à 64 ans, cinq ans sans activité depuis 2003 : plus de 80 % de la durée, et
    # moins que celle du taux plein.
    carriere = _carriere(simulateur, naissance, 64.0, (MAYOTTE, entree),
                         sans_activite=range(2010, 2015))
    assert _supplementaires(simulateur, carriere) == trimestres


def test_il_faut_quatre_trimestres_de_salariat_avant_2003(simulateur):
    carriere = _carriere(simulateur, 1970, 62.0, (MAYOTTE, 33.0))
    assert _supplementaires(simulateur, carriere) == 0


def test_la_maladie_et_le_chomage_d_avant_2003_ne_sont_pas_un_travail(simulateur):
    # Né en 1963, malade en 2001, au chômage en 2002, salarié ensuite jusqu'à 62 ans :
    # « l'exercice d'une activité salariée donnant lieu à la validation d'au moins quatre
    # trimestres » (décret, article 8-1, I) lui manque.
    carriere = _carriere(simulateur, 1963, 62.0, (MAYOTTE, 38.0),
                         interruptions={2001: "maladie", 2002: "chomage_indemnise"})
    assert _supplementaires(simulateur, carriere) == 0


@pytest.mark.parametrize("motif, trimestres", [
    ("maladie", 14), ("chomage_indemnise", 14),  # 88 trimestres validés sur 88 : 60 % de 24
    ("sans_activite", 9),                        # 56 sur 88, 63,6 % : 40 %, 9,6
])
def test_la_maladie_et_le_chomage_indemnise_comptent_dans_la_duree_depuis_2003(
        simulateur, motif, trimestres):
    # La durée depuis 2003 est « calculée en application des articles 7 et 8 de
    # l'ordonnance » (décret, article 8-1, I), et l'article 8 y met les périodes de maladie
    # et de chômage indemnisé. Né en 1963, salarié depuis 1993, huit ans d'arrêt.
    carriere = _carriere(simulateur, 1963, 62.0, (MAYOTTE, 30.0),
                         interruptions={annee: motif for annee in range(2017, 2025)})
    assert _supplementaires(simulateur, carriere) == trimestres


@pytest.mark.parametrize("naissance, mois, entree, trimestres", [
    # Partis à 62 ans, salariés depuis janvier 1990 : 52 trimestres validés, 60 % de 12, 7,2.
    (1960, 1, 30.0, 7),            # le 1er janvier 2022
    (1959, 12, 30 + 1 / 12, 0),    # le 1er décembre 2021
])
def test_la_mesure_vaut_aux_pensions_prenant_effet_depuis_2022(
        simulateur, naissance, mois, entree, trimestres):
    carriere = _carriere(simulateur, naissance, 62.0, (MAYOTTE, entree), mois=mois)
    assert _supplementaires(simulateur, carriere) == trimestres


@pytest.mark.parametrize("entree_en_metropole, trimestres", [
    (24.0, 0),  # de 1987 à 1992 en métropole : les 64 trimestres sont validés
    (27.0, 7),  # de 1990 à 1992 : 12 manquent, 60 % font 7,2
])
def test_les_trimestres_d_un_autre_regime_se_retranchent(
        simulateur, entree_en_metropole, trimestres):
    carriere = _carriere(simulateur, 1963, 62.0, (METROPOLE, entree_en_metropole),
                         (MAYOTTE, 30.0))
    assert _supplementaires(simulateur, carriere) == trimestres


@pytest.mark.parametrize("stage, trimestres", [
    ((), 14),  # 40 trimestres validés : 60 % de 24
    # Des travaux d'utilité collective de février à octobre 1988 : quatre trimestres
    # assimilés au régime général, et 60 % de 20.
    (({"motif": "stage_d_insertion", "dispositif": "tuc", "debut": "1988-02",
       "fin": "1988-11"},), 12),
])
def test_les_trimestres_d_une_periode_assimilee_se_retranchent(simulateur, stage, trimestres):
    # Né en 1965, salarié à Mayotte depuis 1993, parti à 62 ans en 2027.
    construite = chronologie.du_parcours(
        annee_naissance=1965, mois_naissance=1, jour_naissance=1, sexe="H",
        age_liquidation=62.0, metiers=[Metier(MAYOTTE, 28.0, 1.0)])
    carriere = Carriere.depuis_chronologie(chronologie.completer(
        chronologie.avec_periodes_assimilees(construite, list(stage))), simulateur.macro)
    assert _supplementaires(simulateur, carriere) == trimestres


@pytest.mark.parametrize("depart, trimestres", [
    (63.0, 4),   # 136 trimestres : 60 % des 8 qui manquent avant 2003, 4,8, et 140 en tout
    (63.5, 2),   # 138 trimestres : les 140 de la génération 1960 n'en laissent que deux
    (64.0, 0),   # 140 trimestres
])
def test_la_duree_ne_passe_pas_celle_du_taux_plein(simulateur, depart, trimestres):
    carriere = _carriere(simulateur, 1960, depart, (MAYOTTE, 29.0))
    assert _supplementaires(simulateur, carriere) == trimestres


def test_les_annees_d_independant_ne_comptent_pas_dans_la_duree_depuis_2003(simulateur):
    # Salarié de 1993 à 2011, indépendant ensuite : « au titre d'une activité salariée »
    # (ordonnance n° 2002-411, article 7-1, I, 2°), 36 trimestres sur 88, 40,9 % : 20 % de 24.
    carriere = _carriere(simulateur, 1963, 62.0, (MAYOTTE, 30.0), (INDEPENDANT, 49.0))
    assert _supplementaires(simulateur, carriere) == 4
