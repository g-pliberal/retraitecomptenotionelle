"""L'IPACTE de 1949 à 1970, lue au Journal officiel.

Le régime des agents contractuels et temporaires de l'État, au-dessus du
plafond, que l'Ircantec reprend le 1er janvier 1971. Ce fichier tient ce que
les fac-similés en disent, et que la fiche de régime ne portait pas.

**Il prend effet le 1er janvier 1949.** Décret n° 51-1445 du 12 décembre 1951
(Journal officiel du 18 décembre 1951, p. 12445), article 3 : « Les
dispositions du présent décret prennent effet à compter du 1er janvier
1949 » ; il se substitue au décret n° 49-1224 du 28 août 1949 (JO du
9 septembre 1949, p. 9103), qui ouvrait déjà le régime à cette date, à 8 %
(article 7), aux services qui avaient un règlement de retraites à la caisse
nationale des retraites pour la vieillesse (article 3, 1°). Les points de
l'année sont la cotisation divisée par le salaire de référence (arrêté du
12 décembre 1951, article 8, p. 12447), que l'article ne donne pas pour 1949
et 1950 : l'annexe III porte 42 et 52 F « en ce qui concerne les services
antérieurs validés » (p. 12449), que le modèle prend, une inférence.

**Le taux des points.** 2 % et 6 %, soit 8 % (décret, article 7) ; dès 1954,
les trois quarts de la cotisation sont suspendus, et les points restent ceux
d'un taux de 8 % (arrêté du 31 décembre 1953, articles 2 et 3, JO du
10 janvier 1954, p. 418). Dès 1960, 2,5 % et 6,5 % (décret n° 59-1568, JO du
6 janvier 1960, p. 203), le taux de 9 % se substitue à celui de 8 %, et les
points acquis avant 1960 sont « majoré[s] forfaitairement de un huitième »
(arrêté du 31 décembre 1959, articles 1er et 6, p. 204-205). Dès 1968, 4,25 %
et 8,25 %, la suspension n'affectant pas les points (décret n° 68-1028, JO du
27 novembre 1968, p. 11139), et les points acquis au 31 décembre 1967 sont
« majoré[s] forfaitairement de 40 p. 100 » (arrêté du 26 novembre 1968,
article 2, p. 11140). Toute pension qui prend effet depuis 1968, et toutes
celles de l'Ircantec, comptent donc 8 % × 9/8 × 1,4 = 12,6 % de l'assiette
pour chaque année d'avant 1960, 9 % × 1,4 = 12,6 % de 1960 à 1967, 12,5 %
ensuite. La fiche prenait 12,5 % dès 1951, et rien avant. Les majorations
sont des changements d'échelle (regimes/conversions_points.csv) : une
pension qui prend effet plus tôt n'a que celles d'avant elle
(tests/test_non_titulaires_avant_l_ircantec.py).

**La liquidation d'avant 1960 a sa table.** « L'allocation de retraite est
liquidée à l'âge de soixante-cinq ans. Cependant, elle peut faire l'objet d'un
ajournement ou d'une anticipation au plus tôt à cinquante-cinq ans »
(arrêté du 12 décembre 1951, article 10), aux coefficients de l'annexe IV :
0,40 à cinquante-cinq ans, 0,72 à soixante, 0,93 à soixante-quatre.
L'arrêté du 31 décembre 1959 la remplace, dès le 1er janvier 1960, par celle
que la fiche présumait : 0,43 à cinquante-cinq ans, 0,78 à soixante, 0,96 à
soixante-quatre (articles 2, 4 et 7).

**Les points sont majorés pour trois enfants** (arrêté du 12 décembre 1951,
article 11) : « 10 p. 100 pour trois enfants ; 15 p. 100 pour quatre
enfants ; 20 p. 100 pour cinq enfants ; 25 p. 100 pour six enfants ; 30 p.
100 pour sept enfants et au delà », le barème que l'Ircantec reprend en 1971
(arrêté du 30 décembre 1970, article 15). La fiche ne majorait rien.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import CatalogueRegimes
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, acquerir, commun, compter, coordonner

#: Les francs d'avant 1960 et les nouveaux francs, en euros.
ANCIENS_FRANCS_PAR_EURO = 655.957
NOUVEAUX_FRANCS_PAR_EURO = 6.55957

#: Le taux des points d'une année, pour une pension qui prend effet depuis le
#: 1er janvier 1968 : 8 % majoré d'un huitième en 1960 et de 40 % en 1968 ;
#: 9 % majoré de 40 % ; 12,5 %.
AVANT_1960 = 0.08 * 9 / 8 * 1.4
DE_1960_A_1967 = 0.09 * 1.4
DEPUIS_1968 = 0.0425 + 0.0825

#: Le salaire de référence de l'année, en euros : 42 et 52 F (annexe III),
#: puis ceux de l'article 8 de l'arrêté (rédaction consolidée de LEGI,
#: LEGIARTI000006381673).
SALAIRES_DE_REFERENCE = {
    1949: 42 / ANCIENS_FRANCS_PAR_EURO,
    1950: 52 / ANCIENS_FRANCS_PAR_EURO,
    1953: 63 / ANCIENS_FRANCS_PAR_EURO,
    1955: 74 / ANCIENS_FRANCS_PAR_EURO,
    1959: 1.25 / NOUVEAUX_FRANCS_PAR_EURO,
    1965: 1.82 / NOUVEAUX_FRANCS_PAR_EURO,
    1969: 2.42 / NOUVEAUX_FRANCS_PAR_EURO,
}
#: regimes/valeurs_point.csv tient ces salaires au millionième d'euro, au
#: franc de l'arrêté (il tenait ceux d'OpenFisca, au millième, jusqu'au
#: 3 décembre 2026 : 0,079 € pour les 52 F de 1950, qui en valent 0,0792735).
ARRONDI_D_OPENFISCA = 1e-5
TAUX_DES_POINTS = {1949: AVANT_1960, 1950: AVANT_1960, 1953: AVANT_1960,
                   1955: AVANT_1960, 1959: AVANT_1960, 1965: DE_1960_A_1967,
                   1969: DEPUIS_1968}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _agent(simulateur, naissance: int, mois: int, debut: float, liquidation: float,
           enfants: int = 0, salaire: float = 2.0) -> Carriere:
    """L'agent contractuel de l'État né le 1er du mois, entré à l'âge
    `debut`, parti à l'âge `liquidation`."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=1, sexe="H",
        metiers=[Metier(affiliation="contractuel_public", age_debut=debut,
                        niveau_salaire=salaire)],
        age_liquidation=liquidation, macro=simulateur.macro, nombre_enfants=enfants)


def test_l_ipacte_prend_effet_le_1er_janvier_1949():
    """Article 3 du décret : le régime, sa première cotisation et sa première
    liquidation datent du 1er janvier 1949, et ses cotisations changent au
    1er janvier 1954, 1959, 1960, 1961 (l'assiette), 1963 et 1968."""
    ipacte = CatalogueRegimes(RACINE_DONNEES)["ipacte"]
    assert ipacte.creation == 1949
    assert ipacte.liquidation[0]["du"] == "1949-01-01"
    assert [(ligne["du"], ligne["au"]) for ligne in ipacte.cotisation] == [
        (1949, 1953), (1954, 1958), (1959, 1959), (1960, 1960), (1961, 1962),
        (1963, 1967), (1968, 1970)]


def test_les_points_de_l_annee_suivent_les_taux_et_les_majorations_lus(simulateur):
    """L'agent payé bien au-dessus de quatre plafonds cotise sur trois
    plafonds, la tranche B du modèle, et sur 3,75 dès 1961 (décret n° 61-377) :
    ses points de l'année valent cette assiette au taux des points, divisée
    par le salaire de référence. En
    1950, 26 000 F de cotisation à 8 % achètent 500 points à 52 F, que 1960
    porte à 562,5 et 1968 à 787,5."""
    carriere = _agent(simulateur, 1915, 1, 34.0, 65.0, salaire=12.0)
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    points = {annee: credit for code, annee, credit, _ in droits.points if code == "ipacte"}
    plafond = simulateur.macro.plafond_securite_sociale
    for annee, reference in SALAIRES_DE_REFERENCE.items():
        plafonds = 3 if annee < 1961 else 3.75
        attendu = plafonds * plafond(annee) * TAUX_DES_POINTS[annee] / reference
        assert points.get(annee) == pytest.approx(attendu, rel=ARRONDI_D_OPENFISCA), annee


@pytest.mark.parametrize("naissance, mois, age, effet, coefficient", [
    (1904, 1, 55, "1959-01-01", 0.40),
    (1902, 1, 57, "1959-01-01", 0.54),
    (1897, 1, 62, "1959-01-01", 0.81),
    (1899, 10, 60, "1959-10-01", 0.72),
    (1900, 1, 60, "1960-01-01", 0.78),
    (1905, 1, 62, "1967-01-01", 0.88),
])
def test_la_table_de_1951_vaut_jusqu_au_31_decembre_1959(
        simulateur, naissance, mois, age, effet, coefficient):
    """Annexe IV de l'arrêté du 12 décembre 1951 jusqu'au 31 décembre 1959 ;
    la table de l'arrêté du 31 décembre 1959 dès le 1er janvier 1960. L'agent,
    entré le 1er janvier 1949, part avec les dix années de services que
    l'article 5 exige ; né le 1er du mois, il part ce jour-là, à l'âge dit, le
    premier jour d'un trimestre civil, où l'article 19 de l'arrêté de 1951 fait
    entrer l'allocation en jouissance jusqu'au 20 janvier 1967."""
    carriere = _agent(simulateur, naissance, mois, 1949 - naissance, age)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "ipacte")
    assert commun.date_d_effet(carriere) == effet
    assert f"coefficient d'anticipation {coefficient:.4f}" in pension.detail


@pytest.mark.parametrize("naissance, enfants, taux", [
    (1895, 3, 0.10),   # pension de 1960, article 11 de l'arrêté de 1951
    (1915, 3, 0.10),   # pension de 1980, article 15 de l'arrêté de 1970
    (1915, 5, 0.20),
    (1915, 7, 0.30),
])
def test_les_points_de_l_ipacte_sont_majores_pour_trois_enfants(
        simulateur, naissance, enfants, taux):
    """Dix pour cent pour trois enfants, trente pour sept et au-delà, avant
    l'Ircantec comme après elle."""
    carriere = _agent(simulateur, naissance, 1, 1949 - naissance, 65.0, enfants=enfants)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "ipacte")
    majorations = dict(next(a for a in resultat.avantages_appliques
                            if a.code == "majoration_enfants").par_regime)
    assert majorations["ipacte"] == pytest.approx(taux * pension.montant, rel=1e-9)
