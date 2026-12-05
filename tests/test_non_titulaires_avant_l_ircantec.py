"""L'IPACTE (1949-1970) et l'IGRANTE (1960-1970), au texte : les fac-similés du
Journal officiel lus le 29 novembre 2026, intégrés le 3 décembre 2026 (action 191,
docs/feuille_de_route/191/2026-12-03-non-titulaires-avant-l-ircantec.md).

LE TAUX QUI FAIT LES POINTS DE L'IPACTE. Décret n° 51-1445, article 7 d'origine
(JO du 18 décembre 1951, lu sur l'image) : « Le taux de la cotisation du
bénéficiaire est fixé à 2 p. 100 ; le service employeur verse une cotisation de
6 p. 100 », 8 %, que le décret n° 53-1305 garde ; 2,5 % et 6,5 % dès le 1er
janvier 1960 (décret n° 59-1568), 4,25 % et 8,25 % dès le 1er janvier 1968
(décret n° 68-1028). Le régime prend effet « à compter du 1er janvier 1949 »
(article 3). Les suspensions ne touchent pas les points : l'arrêté du 31 décembre
1953, article 3, les compte « au taux de 8 p. 100 », 9 % dès 1960 (arrêté du 31
décembre 1959, article 6) ; les décrets de 1968, « comme si les cotisations
étaient versées en totalité ».

LES MAJORATIONS DES POINTS ACQUIS. Arrêté du 31 décembre 1959, article 1er : « Le
nombre total de points de retraite acquis avant le 1er janvier 1960 est majoré
forfaitairement de un huitième sans versement de cotisations ». Arrêtés du 26
novembre 1968 : « Le nombre de points acquis au 31 décembre 1967 est majoré
forfaitairement de 40 p. 100 [...]. Cette majoration prend effet du 1er janvier
1968 » (IPACTE, article 8 quinquies ; IGRANTE, article 12 ter). Arrêté du 10 mars
1971, article 1er (LEGIARTI000006382664) : les points de l'IGRANTE au 31 décembre
1970 sont majorés « de 3,50 % » « avant transfert » à l'Ircantec. Une pension
liquidée en 1965 a la première majoration de l'IPACTE, une pension liquidée en
1985 a les deux, et celles de l'IGRANTE.

LA PART APPELÉE. Arrêté du 31 décembre 1953, article 2 : « suspendu à concurrence
des trois quarts » dès 1954 ; « de la moitié » dès 1959 (arrêté du 20 février
1959) ; « du quart » dès 1963, taux « arrondis et fixés à 1,85 p. 100 pour les
affiliés et à 4,85 p. 100 pour les services employeurs » (arrêté du 21 janvier
1963), qui « restent » appelés après 1968 (arrêté du 26 novembre 1968, article
3). L'IGRANTE appelle ses 2,5 % en entier, et « restent » appelés à 1 % et
1,50 % après 1968 (arrêté du 26 novembre 1968, article 2).

L'ASSIETTE DE L'IPACTE. Décret n° 51-1445, article 7 (LEGIARTI000006368159) : la
fraction au-dessus du plafond, « dans la limite du quadruple dudit plafond ;
toutefois et à compter du 1er janvier 1961, cette limite est portée à 4,75 fois
le plafond ».

Les valeurs attendues sont posées à la main depuis ces textes. En 1955, 1,5
plafond font 711 000 F, dont 237 000 F au-dessus du plafond : 8 % × 237 000 / 74
= 256,22 points, × 9/8 = 288,24 pour une pension de 1965, × 9/8 × 1,40 = 403,54
pour une pension de 1985. En 1950, 1,5 plafond font 396 000 F, dont 132 000 F
au-dessus des 264 000 F du plafond (annexe II de l'arrêté du 12 décembre 1951) :
8 % × 132 000 / 52 × 9/8 × 1,40 = 319,85 points en 1985. En 1965, 0,8 plafond font
9 792 F, assiette entière de l'IGRANTE : 2,5 % × 9 792 / 1,82 = 134,51 points
pour une pension de 1967, × 1,40 × 1,035 = 194,90 pour une pension de 1985. En
1966, cinq plafonds font 64 800 F, dont 48 600 F entre un et 4,75 plafonds, et
quatre plafonds 51 840 F, dont 38 880 F au-dessus du plafond : rapport 1,25. Les
plafonds du moteur diffèrent de ceux de l'arrêté de quelques francs (474 257 F au
lieu de 474 000 en 1955, le plafond du moteur étant arrondi à l'euro) : la
tolérance est de deux pour mille, de trois en 1950.
"""
from __future__ import annotations

import csv
import datetime

import pytest
import yaml

from facade import Carriere, Simulateur, acquerir, compter, coordonner, liquider
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

ANCIEN_FRANC = 655.957   # francs par euro, jusqu'en 1959
FRANC = 6.55957          # nouveaux francs par euro, depuis 1960


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(revenus: dict[int, float], age: float = 60.0, naissance: int = 1925) -> Carriere:
    """Un agent non titulaire né le 15 janvier ; `revenus` en euros."""
    return Carriere(annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
                    age_liquidation=age,
                    lignes=[AnneeCarriere(annee=a, revenu=r, affiliation="contractuel_public")
                            for a, r in sorted(revenus.items())])


def _points(simulateur, carriere, regime):
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    # Une année porte une entrée par tranche (l'Ircantec en a deux) : on les somme.
    par_annee: dict[int, float] = {}
    for r, annee, valeur, _ in droits.points:
        if r == regime:
            par_annee[annee] = par_annee.get(annee, 0.0) + valeur
    return par_annee


def test_un_point_ipacte_de_1955_vaut_8_pour_cent_majore_en_1960_et_en_1968(simulateur):
    carriere = _carriere({1955: 711_000 / ANCIEN_FRANC})
    assert _points(simulateur, carriere, "ipacte").get(1955) == pytest.approx(
        0.08 * 237_000 / 74 * 9 / 8 * 1.40, rel=2e-3)


def test_une_pension_ipacte_de_1965_n_a_que_la_majoration_d_un_huitieme(simulateur):
    carriere = _carriere({1955: 711_000 / ANCIEN_FRANC}, age=65.0, naissance=1900)
    assert _points(simulateur, carriere, "ipacte").get(1955) == pytest.approx(
        0.08 * 237_000 / 74 * 9 / 8, rel=2e-3)


def test_l_ipacte_compte_des_points_des_1949(simulateur):
    """Le plafond du moteur pour 1950, 402 € (263 695 F), est arrondi à l'euro, en
    deçà des 264 000 F de l'annexe II de 0,12 % : l'assiette au-dessus en grossit
    de 0,23 %, d'où la tolérance de trois pour mille."""
    carriere = _carriere({1950: 396_000 / ANCIEN_FRANC})
    assert _points(simulateur, carriere, "ipacte").get(1950) == pytest.approx(
        0.08 * 132_000 / 52 * 9 / 8 * 1.40, rel=3e-3)


def test_l_ipacte_cotise_jusqu_a_4_75_plafonds_en_1966(simulateur):
    cinq = _points(simulateur, _carriere({1966: 64_800 / FRANC}), "ipacte")[1966]
    quatre = _points(simulateur, _carriere({1966: 51_840 / FRANC}), "ipacte")[1966]
    assert cinq / quatre == pytest.approx(48_600 / 38_880, rel=2e-3)


def test_un_point_igrante_de_1965_vaut_2_5_pour_cent_avant_la_majoration_de_1968(simulateur):
    carriere = _carriere({1965: 9_792 / FRANC}, age=65.0, naissance=1902)
    assert _points(simulateur, carriere, "igrante").get(1965) == pytest.approx(
        0.025 * 9_792 / 1.82, rel=2e-3)


def test_un_point_igrante_de_1965_est_majore_de_40_puis_de_3_5_pour_cent(simulateur):
    carriere = _carriere({1965: 9_792 / FRANC})
    assert _points(simulateur, carriere, "igrante").get(1965) == pytest.approx(
        0.025 * 9_792 / 1.82 * 1.40 * 1.035, rel=2e-3)


def test_les_points_de_l_igrante_sont_majores_de_3_5_pour_cent_des_1971(simulateur):
    """La même année 1965 compte 3,5 % de points de plus pour l'agent né en 1925 qui
    liquide en 1985 que pour celui né en 1905 qui liquide en 1970 : l'un et l'autre
    ont la majoration de 1968, le premier seul celle de 1971."""
    annee = {1965: 9_792 / FRANC}
    avant = _points(simulateur, _carriere(annee, age=65.0, naissance=1905), "igrante")[1965]
    apres = _points(simulateur, _carriere(annee), "igrante")[1965]
    assert apres / avant == pytest.approx(1.035, rel=1e-9)


#: (régime, année, taux payé, taux qui fait les points), lus aux textes ci-dessus.
TAUX = [("ipacte", 1950, 0.08, 0.08), ("ipacte", 1955, 0.02, 0.08),
        ("ipacte", 1959, 0.04, 0.08), ("ipacte", 1961, 0.045, 0.09),
        ("ipacte", 1965, 0.067, 0.09), ("ipacte", 1969, 0.067, 0.125),
        ("igrante", 1965, 0.025, 0.025), ("igrante", 1969, 0.025, 0.035)]


@pytest.mark.parametrize(("regime", "annee", "paye", "points"), TAUX)
def test_la_fiche_porte_le_taux_paye_et_celui_des_points(regime, annee, paye, points):
    chemin = RACINE_DONNEES / "reference" / "regimes" / f"{regime}.yaml"
    fiche = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    jour = datetime.date(annee, 1, 1)
    lignes = [l for l in fiche["cotisation"] if l["du"] <= jour < l["au"]]
    assert len(lignes) == 1, f"{regime} : aucune ligne de cotisation, ou plusieurs, en {annee}"
    assert lignes[0]["taux_cotisation_retraite"] == pytest.approx(paye, abs=5e-4)
    assert lignes[0].get("taux_calcul_points") == pytest.approx(points, abs=1e-9)


#: Arrêté du 12 décembre 1951 : annexe III pour 1947-1950 (lue sur l'image), article
#: 8 pour 1951-1970 (LEGIARTI000006381673) ; anciens francs jusqu'en 1959. Ce sont
#: ceux de l'IPACTE ; l'IGRANTE fixe les siens par décision, hors du JO (arrêté du
#: 17 février 1960, article 14), et le dépôt lui prête ceux-là.
SALAIRES_DE_REFERENCE = {1947: 26 / ANCIEN_FRANC, 1948: 37 / ANCIEN_FRANC,
                         1949: 42 / ANCIEN_FRANC, 1950: 52 / ANCIEN_FRANC,
                         1951: 63 / ANCIEN_FRANC, 1952: 63 / ANCIEN_FRANC,
                         1953: 63 / ANCIEN_FRANC, 1954: 65 / ANCIEN_FRANC,
                         1955: 74 / ANCIEN_FRANC, 1956: 80 / ANCIEN_FRANC,
                         1957: 97 / ANCIEN_FRANC, 1958: 116 / ANCIEN_FRANC,
                         1959: 125 / ANCIEN_FRANC, 1960: 1.29 / FRANC, 1961: 1.36 / FRANC,
                         1962: 1.49 / FRANC, 1963: 1.64 / FRANC, 1964: 1.74 / FRANC,
                         1965: 1.82 / FRANC, 1966: 1.89 / FRANC, 1967: 1.97 / FRANC,
                         1968: 2.26 / FRANC, 1969: 2.42 / FRANC, 1970: 2.59 / FRANC}


def test_les_salaires_de_reference_de_l_ipacte_sont_ceux_de_l_arrete_au_franc_pres():
    chemin = RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv"
    with chemin.open(encoding="utf-8") as f:
        lignes = [l for l in csv.reader(l for l in f if not l.startswith("#"))
                  if l and l[0] == "ipacte" and l[2] == "salaire_reference"]
    lus = {int(l[1]): float(l[3]) for l in lignes if int(l[1]) <= 1970}
    assert lus == {a: pytest.approx(v, abs=5e-7) for a, v in SALAIRES_DE_REFERENCE.items()}


# -- Les bornes des majorations : la pension qui prend effet le jour même les a ------

@pytest.mark.parametrize(("mois", "facteur"), [(11, 1.0), (12, 9 / 8)])
def test_la_majoration_d_un_huitieme_vaut_pour_la_pension_du_1er_janvier_1960(
        simulateur, mois, facteur):
    """L'agent né en novembre 1894 a soixante-cinq ans en novembre 1959, et sa
    pension prend effet le 1er décembre 1959 : sans la majoration de 1960.
    Né en décembre, il part le 1er janvier 1960 : avec elle (arrêté du 31
    décembre 1959, article 1er)."""
    carriere = Carriere(annee_naissance=1894, mois_naissance=mois, jour_naissance=15,
                        sexe="H", age_liquidation=65.0,
                        lignes=[AnneeCarriere(annee=1955, revenu=711_000 / ANCIEN_FRANC,
                                              affiliation="contractuel_public")])
    assert _points(simulateur, carriere, "ipacte").get(1955) == pytest.approx(
        0.08 * 237_000 / 74 * facteur, rel=2e-3)


def test_la_majoration_de_40_pour_cent_vaut_pour_la_pension_du_1er_janvier_1968(simulateur):
    carriere = Carriere(annee_naissance=1902, mois_naissance=12, jour_naissance=15,
                        sexe="H", age_liquidation=65.0,
                        lignes=[AnneeCarriere(annee=1955, revenu=711_000 / ANCIEN_FRANC,
                                              affiliation="contractuel_public")])
    assert _points(simulateur, carriere, "ipacte").get(1955) == pytest.approx(
        0.08 * 237_000 / 74 * 9 / 8 * 1.40, rel=2e-3)


# -- La pension servie reçoit les majorations d'après son départ ---------------------

def _servie(simulateur, naissance):
    """Le contractuel payé deux plafonds depuis 49 ans, parti à 65 ans : le
    coefficient de chaque pension en points, de son départ à aujourd'hui,
    et la valeur du point à son départ."""
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation="contractuel_public",
        age_debut=49, age_liquidation=65, niveau_salaire=2.0))
    depart = comparaison.carriere.date_liquidation
    coefficients = {r.regime: r.coefficient for r in comparaison.aujourd_hui.actuel.regimes}
    return coefficients, liquider.valeur_du_point(simulateur.scenario_actuel, "ipacte", depart)[0]


def test_la_pension_servie_avant_1968_recoit_la_majoration_de_40_pour_cent(simulateur):
    """Les arrêtés du 26 novembre 1968 majorent « le nombre de points acquis au
    31 décembre 1967 », ceux des allocations déjà liquidées compris : la
    pension de 1965, servie aujourd'hui, a 1,40 fois les points qu'elle avait
    au départ, quand celle de 1968 les a dès son départ. Ramenés à la valeur
    du point de leur départ, leurs coefficients diffèrent de ce 1,40."""
    de_1965, valeur_1965 = _servie(simulateur, 1900)
    de_1968, valeur_1968 = _servie(simulateur, 1903)
    assert de_1965["ipacte"] * valeur_1965 == pytest.approx(
        1.40 * de_1968["ipacte"] * valeur_1968, rel=1e-9)


@pytest.mark.parametrize("naissance", [1900, 1903])
def test_la_pension_igrante_servie_recoit_les_3_5_pour_cent_de_1971(simulateur, naissance):
    """« Avant transfert à l'I.R.C.A.N.T.E.C., le nombre de points attribués au
    31 décembre 1970 [...] est majoré forfaitairement de 3,50 % » (arrêté du 10
    mars 1971, article 1er) : la pension IGRANTE prise avant 1971 le reçoit à
    cette date, la pension IPACTE non, sur la même valeur du point."""
    coefficients, _ = _servie(simulateur, naissance)
    assert coefficients["igrante"] / coefficients["ipacte"] == pytest.approx(1.035, rel=1e-9)


# -- La liquidation de l'IGRANTE avant 1971 : l'arrêté du 17 février 1960 ------------
#
# Arrêté du 17 février 1960 (JO du 1er mars 1960, p. 2061-2063, fac-similé lu le
# 4 décembre 2026), article 10 : « L'allocation de retraite est liquidée à l'âge
# de soixante-cinq ans. Cependant, elle peut faire l'objet d'une anticipation au
# plus tôt à cinquante-cinq ans. Dans ce cas, le total des points de retraite est
# affecté des coefficients de réduction ci-après : 55 ans 0,43 [...] 60 ans 0,78
# [...] 63 ans 0,92 ; 64 ans 0,96 ».

def _pensions_de(simulateur, carriere):
    return {p.regime: p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}


def test_la_table_de_l_igrante_est_lue_a_l_arrete_du_17_fevrier_1960():
    chemin = RACINE_DONNEES / "reference" / "regles" / "coefficient_anticipation_ircantec.yaml"
    fiche = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    version = next(v for v in fiche["versions"] if v["id"] == "ipacte_et_igrante")
    assert version["statut"] == "lue"
    assert "JORFTEXT000000262782" in [t["id"] for t in version["textes"]]
    assert version["contenu"]["parametres"]["coefficients_par_annee_d_age"] == [
        0.43, 0.50, 0.57, 0.64, 0.71, 0.78, 0.83, 0.88, 0.92, 0.96]


def test_l_igrante_prise_a_soixante_ans_en_1965_a_le_coefficient_0_78(simulateur):
    """Dix ans à 0,8 plafond, de 1955 à 1964, l'IGRANTE de 1960 à 1964 ; pension
    prise à soixante ans en février 1965 : 0,78 (article 10)."""
    carriere = _carriere({a: 0.8 * simulateur.scenario_actuel.macro.plafond_securite_sociale(a)
                          for a in range(1955, 1965)}, age=60.0, naissance=1905)
    assert "coefficient d'anticipation 0.7800" in _pensions_de(simulateur, carriere)["igrante"].detail

