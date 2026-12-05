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



# -- Article 11 : l'entrée en jouissance au premier jour du trimestre civil -----------
#
# « Les droits sont liquidés au premier jour du trimestre civil suivant celui au
# cours duquel la demande a été formulée avec entrée en jouissance de l'allocation
# à la même date » (arrêté du 17 février 1960, article 11, fac-similé du JO du
# 1er mars 1960, p. 2061-2062). Le modèle présume la demande faite à temps : le
# premier trimestre civil qui commence le jour présumé ou après, comme pour la
# CAVOM ou la CARPIMKO (`effet_au_trimestre_civil`). L'Ircantec, dès 1971, sert
# ces points sous l'arrêté du 30 décembre 1970, qui ne reporte pas la pension.

def _depart_de_l_igrante(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    reportes = [(d.date_effet, d.motif, tuple(d.regimes)) for d in resultat.departs
                if "igrante" in d.regimes]
    return reportes, {p.regime: p for p in resultat.pensions_par_regime}


def test_l_igrante_de_fevrier_1965_est_servie_au_1er_avril(simulateur):
    """Né le 15 janvier 1905, l'agent a soixante ans le 15 janvier 1965 ; la
    base le sert le 1er février, l'IGRANTE le 1er avril, premier jour du
    trimestre civil qui suit la demande de janvier ou de février."""
    carriere = _carriere({a: 0.8 * simulateur.scenario_actuel.macro.plafond_securite_sociale(a)
                          for a in range(1955, 1965)}, age=60.0, naissance=1905)
    reportes, pensions = _depart_de_l_igrante(simulateur, carriere)
    assert [(str(d), m) for d, m, _ in reportes] == [("1965-04-01", "trimestre_civil")]
    assert "servie à partir du 1er avril 1965" in pensions["igrante"].detail


def test_l_igrante_reprise_par_l_ircantec_n_est_pas_reportee(simulateur):
    carriere = _carriere({1965: 9_792 / FRANC})
    reportes, _ = _depart_de_l_igrante(simulateur, carriere)
    assert reportes == []


# -- Article 22 : sous 500 points, un versement unique au lieu de l'allocation ---------
#
# « Dans le cas où le nombre total des points de retraite attribués à un
# participant, à sa veuve ou à un orphelin est inférieur à 500, il n'est pas versé
# d'allocation. L'intéressé reçoit, lors de la liquidation, un versement unique
# égal au produit des points de retraite par le salaire de référence de l'année
# précédant la date de liquidation » (arrêté du 17 février 1960, article 22,
# fac-similé du JO du 1er mars 1960, p. 2062). Le total est celui du participant :
# les deux tranches de l'IGRANTE ensemble, et, dès 1971, les points que
# l'Ircantec a repris de l'IGRANTE et de l'IPACTE avec les siens (arrêté du 30
# décembre 1970, article 25, mêmes mots). Les points sont ceux que l'article 10
# affecte du coefficient d'anticipation.

#: Dix années de services de non-titulaire avant l'IGRANTE, à 2 000 € (ses dix
#: années de services, article 9, plus bas).
AVANT_1960 = {a: 2_000.0 for a in range(1950, 1960)}


def _pensions_lignes(simulateur, naissance, age, annees, niveau, statut="contractuel_public"):
    plafond = simulateur.scenario_actuel.macro.plafond_securite_sociale
    carriere = Carriere(annee_naissance=naissance, mois_naissance=1, jour_naissance=15,
                        sexe="H", age_liquidation=age,
                        lignes=[AnneeCarriere(annee=a, revenu=niveau * plafond(a), affiliation=statut)
                                for a in annees])
    return _pensions_de(simulateur, carriere)


def test_l_igrante_de_moins_de_500_points_est_versee_en_une_fois(simulateur):
    """Une année 1965 à 9 792 F, pension prise à soixante-trois ans : 2,5 % ×
    9 792 / 1,82 = 134,51 points, × 0,92 = 123,75 points, moins de 500. Liquidée
    le 1er avril 1966 (article 11), elle est versée au salaire de référence de
    1965, 1,82 F : 225,22 F, soit 34,33 €. L'agent compte dix années de
    services de non-titulaire avant 1960 (article 9)."""
    carriere = _carriere({**AVANT_1960, 1965: 9_792 / FRANC}, age=63.0, naissance=1903)
    igrante = _pensions_de(simulateur, carriere)["igrante"]
    assert igrante.capital == pytest.approx(0.025 * 9_792 * 0.92 / FRANC, rel=2e-3)
    assert "salaire de référence de 1965" in igrante.detail


def test_les_deux_tranches_de_l_igrante_se_comptent_ensemble(simulateur):
    """Le non-titulaire hors IPACTE payé deux plafonds en 1966 et 1967 a moins
    de 500 points sur chaque tranche, plus de 500 en tout : l'allocation est
    servie."""
    pensions = _pensions_lignes(simulateur, 1905, 65.0, [*range(1950, 1960), 1966, 1967], 2.0,
                                "contractuel_public_non_cadre")
    assert pensions["igrante"].capital is None
    assert pensions["igrante_tranche_2"].capital is None


def test_les_deux_tranches_sous_500_points_en_tout_sont_versees_en_une_fois(simulateur):
    pensions = _pensions_lignes(simulateur, 1905, 65.0, [*range(1950, 1960), 1966], 1.5,
                                "contractuel_public_non_cadre")
    assert "versée en capital" in pensions["igrante"].detail
    assert "versée en capital" in pensions["igrante_tranche_2"].detail


def test_apres_1971_les_points_repris_de_l_igrante_se_comptent_avec_ceux_de_l_ircantec(
        simulateur):
    """Une année 1966 à l'IGRANTE, une année 1971 à l'Ircantec : moins de 500
    points en tout, les deux pensions sont versées en une fois, et non l'une
    en capital et l'autre en rente."""
    pensions = _pensions_lignes(simulateur, 1907, 65.0, [1966, 1971], 0.8)
    assert pensions["ircantec"].capital is not None
    assert pensions["igrante"].capital is not None


def test_apres_1971_plus_de_500_points_en_tout_sont_servis(simulateur):
    pensions = _pensions_lignes(simulateur, 1907, 65.0, [1962, 1963, 1964, 1965, 1966, 1971], 0.8)
    assert pensions["ircantec"].capital is None
    assert pensions["igrante"].capital is None


# -- Article 21 : la majoration pour trois enfants et plus ------------------------------
#
# « Pour le calcul de leur allocation, les participants ayant eu au moins trois
# enfants bénéficient d'une majoration de points. Cette majoration est égale à
# 10 p. 100 pour trois enfants, 15 p. 100 pour quatre enfants, 20 p. 100 pour
# cinq enfants, 25 p. 100 pour six enfants et 30 p. 100 pour sept enfants et
# au-delà » (arrêté du 17 février 1960, article 21) ; « Si l'agent a eu au moins
# trois enfants, le total des points de retraite est majoré de » ce même barème
# (arrêté du 30 septembre 1960, article 4, JO du 4 octobre 1960, p. 8999), que
# l'Ircantec reprend en 1971 sur le total des points, ceux de l'IGRANTE compris
# (arrêté du 30 décembre 1970, article 15).

def _majoration_de_l_igrante(simulateur, naissance, enfants):
    plafond = simulateur.scenario_actuel.macro.plafond_securite_sociale
    carriere = Carriere(
        annee_naissance=naissance, mois_naissance=3, jour_naissance=15, sexe="F",
        age_liquidation=65.0, nombre_enfants=enfants,
        naissances_enfants=[f"{naissance + 25 + 2 * i}-01-01" for i in range(enfants)],
        lignes=[AnneeCarriere(annee=a, revenu=0.8 * plafond(a), affiliation="contractuel_public")
                for a in range(1960, 1970)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = {p.regime: p for p in resultat.pensions_par_regime}["igrante"].montant
    majorations = [dict(a.par_regime).get("igrante", 0.0) for a in resultat.avantages_appliques
                   if a.code == "majoration_enfants"]
    return sum(majorations) / pension


@pytest.mark.parametrize("naissance", [1905, 1920])
@pytest.mark.parametrize(("enfants", "taux"), [(3, 0.10), (4, 0.15), (7, 0.30)])
def test_l_igrante_majore_les_points_de_qui_a_eu_trois_enfants(
        simulateur, naissance, enfants, taux):
    """Pension prise le 1er avril 1970 par la mère née en 1905, en 1985 par
    celle née en 1920 : la même majoration, avant comme après 1971."""
    assert _majoration_de_l_igrante(simulateur, naissance, enfants) == pytest.approx(
        taux, rel=1e-9)


# -- Articles 9 et 23 : dix années de services, ou le remboursement des cotisations -----
#
# « Ils doivent, en outre, lors de la liquidation de leurs droits et, au plus tard,
# à soixante-cinq ans, justifier de dix années de services accomplis en qualité
# d'agent non titulaire dans les administrations, services et établissements
# publics de l'Etat où le régime de retraite est applicable, ou validés en
# application des dispositions de l'article 17 ci-après » (arrêté du 17 février
# 1960, article 9, fac-similé du JO du 1er mars 1960, p. 2061). Les services se
# comptent sans date, ceux d'avant 1960 compris (décision du propriétaire, Q92).
# L'arrêté du 7 janvier 1963 (JO du 13 janvier 1963) complète l'article 9 : « Pour
# l'appréciation de la condition d'ancienneté de services visée à l'alinéa qui
# précède, sont le cas échéant retenues les périodes prises en compte par une ou
# plusieurs autres institutions de retraite visées à l'article L. 4 du code de la
# sécurité sociale », en vigueur le 15 janvier 1963, un jour franc après sa
# parution (Q121). Sans les dix ans, l'agent a droit, « au plus tôt à soixante-cinq
# ans ou à soixante ans en cas d'inaptitude au travail [...], au remboursement de
# l'ensemble des cotisations qu'ils ont versées à leur compte » (article 23) : la
# part de l'agent, 1 % de son salaire sous le plafond (décret n° 59-1569, article 2 ;
# 40 % des 2,5 % versés dès 1968). L'arrêté du 12 janvier 1967 (JO du 20 janvier
# 1967, p. 796, en vigueur le 22) y ajoute « les périodes prises en compte au
# regard des régimes de retraites visés aux articles 61 et 65 du décret n° 46-1378
# du 8 juin 1946 », les régimes spéciaux, fonction publique comprise.

def _igrante_de(simulateur, naissance, lignes, age=65.0):
    carriere = Carriere(annee_naissance=naissance, mois_naissance=1, jour_naissance=15,
                        sexe="H", age_liquidation=age,
                        lignes=[AnneeCarriere(annee=a, revenu=r, affiliation=statut)
                                for a, r, statut in lignes])
    return _pensions_de(simulateur, carriere)["igrante"]


def test_sans_dix_ans_de_services_l_igrante_rembourse_les_cotisations_de_l_agent(simulateur):
    """Une seule année, 1965, à 9 792 F, sous le plafond ; pension demandée à
    soixante-cinq ans, en 1970 : pas d'allocation, mais le remboursement de
    1 % de 9 792 F, 97,92 F, soit 14,93 €."""
    igrante = _igrante_de(simulateur, 1905, [(1965, 9_792 / FRANC, "contractuel_public")])
    assert igrante.montant == 0.0
    assert igrante.capital == pytest.approx(0.01 * 9_792 / FRANC, rel=1e-9)
    assert "dix années de services" in igrante.detail


def test_le_remboursement_compte_la_part_de_l_agent_de_1968(simulateur):
    """1968 et 1969 à 12 000 F : l'agent verse 1 % (« 1,40 % » appelés à 2,5 %
    sur 3,5 %, arrêté du 26 novembre 1968) : 240 F remboursés."""
    igrante = _igrante_de(simulateur, 1905, [(1968, 12_000 / FRANC, "contractuel_public"),
                                             (1969, 12_000 / FRANC, "contractuel_public")])
    assert igrante.capital == pytest.approx(0.01 * 24_000 / FRANC, rel=1e-9)


@pytest.mark.parametrize(("debut", "servie"), [(1950, True), (1951, False)])
def test_les_services_de_non_titulaire_d_avant_1960_comptent(simulateur, debut, servie):
    """Non-titulaire de 1950 (ou de 1951) à 1954, puis de 1960 à 1964, parti à
    soixante ans en 1965 : dix ans de services, l'allocation ; neuf, aucune."""
    annees = [*range(debut, 1955), *range(1960, 1965)]
    igrante = _igrante_de(simulateur, 1905, [(a, 0.8 * simulateur.scenario_actuel.macro
                                              .plafond_securite_sociale(a), "contractuel_public")
                                             for a in annees], age=60.0)
    assert (igrante.montant > 0.0) is servie


@pytest.mark.parametrize(("naissance", "servie"), [(1902, False), (1903, True)])
def test_les_periodes_des_autres_institutions_comptent_des_1963(simulateur, naissance, servie):
    """Cadre du privé huit ans (l'Agirc), puis non-titulaire deux ans, parti à
    soixante ans : en avril 1962, deux ans de services, aucune allocation ; en
    avril 1963, après l'arrêté du 7 janvier 1963, dix ans, l'allocation."""
    plafond = simulateur.scenario_actuel.macro.plafond_securite_sociale
    debut = naissance + 48
    lignes = ([(a, 1.5 * plafond(a), "salarie_prive_cadre") for a in range(debut, debut + 8)]
              + [(a, 0.8 * plafond(a), "contractuel_public")
                 for a in range(naissance + 58, naissance + 60)])
    igrante = _igrante_de(simulateur, naissance, lignes, age=60.0)
    assert (igrante.montant > 0.0) is servie


@pytest.mark.parametrize(("naissance", "servie"), [(1906, False), (1907, True)])
def test_les_periodes_des_regimes_speciaux_comptent_des_1967(simulateur, naissance, servie):
    """Fonctionnaire de l'État quinze ans, pensionné du code des pensions (moins
    longtemps, il serait rétabli à l'IGRANTE), puis non-titulaire deux ans,
    parti à soixante ans : en 1966, deux ans de services, aucune allocation ;
    en 1967, après l'arrêté du 12 janvier 1967, dix-sept ans, l'allocation."""
    plafond = simulateur.scenario_actuel.macro.plafond_securite_sociale
    lignes = ([(a, 0.8 * plafond(a), "fonctionnaire_etat")
               for a in range(naissance + 35, naissance + 50)]
              + [(a, 0.8 * plafond(a), "contractuel_public")
                 for a in range(naissance + 58, naissance + 60)])
    igrante = _igrante_de(simulateur, naissance, lignes, age=60.0)
    assert (igrante.montant > 0.0) is servie


def test_l_annee_des_soixante_cinq_ans_n_est_pas_tronquee_deux_fois(simulateur):
    """Né le 15 juillet 1905, non-titulaire de juillet 1960 à son départ à
    soixante-cinq ans, le 1er août 1970 : un demi-an, neuf ans, sept mois de
    1970 ; dix ans et un mois de services, l'allocation."""
    plafond = simulateur.scenario_actuel.macro.plafond_securite_sociale
    lignes = [AnneeCarriere(annee=a, revenu=0.8 * plafond(a), affiliation="contractuel_public",
                            fraction_annee=f)
              for a, f in [(1960, 0.5), *((a, 1.0) for a in range(1961, 1970)), (1970, 7 / 12)]]
    carriere = Carriere(annee_naissance=1905, mois_naissance=7, jour_naissance=15, sexe="H",
                        age_liquidation=65.0, lignes=lignes)
    assert _pensions_de(simulateur, carriere)["igrante"].montant > 0.0


def test_l_annee_du_depart_ne_compte_que_jusqu_a_la_liquidation(simulateur):
    """Lignes pleines de 1956 à 1965, parti à soixante ans le 1er février 1965 :
    neuf ans et un mois de services « lors de la liquidation », pas d'allocation."""
    igrante = _igrante_de(simulateur, 1905, [(a, 0.8 * simulateur.scenario_actuel.macro
                                              .plafond_securite_sociale(a), "contractuel_public")
                                             for a in range(1956, 1966)], age=60.0)
    assert igrante.montant == 0.0


def test_la_tranche_2_sans_droit_ne_porte_pas_de_remboursement(simulateur):
    """Le non-titulaire hors IPACTE payé sous le plafond n'a rien à la tranche 2 :
    ni allocation ni remboursement."""
    pensions = _pensions_lignes(simulateur, 1905, 65.0, [1966], 0.8,
                                "contractuel_public_non_cadre")
    tranche_2 = pensions.get("igrante_tranche_2")
    assert tranche_2 is None or tranche_2.capital is None
