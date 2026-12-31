"""La complémentaire des avocats (CNBF) au texte : le taux, l'assiette, le prix du point.

Le règlement annexé au décret n° 79-316 du 19 avril 1979, jusqu'aux cotisations de 2014 :

- « Elles sont assises sur le revenu professionnel net imposable de l'année précédente,
  dans la limite d'un plafond fixé par l'assemblée générale. Les revenus professionnels
  soumis à cotisations sont divisés en deux tranches [...]. Ce taux d'appel des
  cotisations est fixé par référence à un taux de base de 3 p. 100 sur la première
  tranche et de 6 p. 100 sur la deuxième tranche » (article 2, LEGIARTI000006772048) ;
- des points « dont le nombre est obtenu chaque année en divisant le montant de la
  cotisation, corrigé par référence au taux de base [...], par le coût d'acquisition du
  point », « arrondi à l'unité la plus proche », et une retraite « correspondant au
  produit de la valeur du point fixée pour l'année en cours par le nombre de points »
  (article 9, LEGIARTI000006772058) ;
- des « points gratuits [...] attribués sur la base de 120 points par année
  d'ancienneté, avec un maximum d'attribution de 3.000 points » aux avocats en activité
  à la création du régime (article 15, LEGIARTI000006772066), et d'autres à qui cotisait
  dans la tranche supérieure (article 16, LEGIARTI000006772068).

Le 1er janvier 1986, le décret n° 85-1374 améliore le régime « en doublant les points
gratuits forfaitaires [...] et les points acquis par cotisations en 1ère tranche depuis
1979 pour tous les avocats retraités et actifs », et double « [le] taux de base servant de
référence au taux d'appel » de cette tranche (notice, JORFTEXT000000324751) : 60 points
gratuits et 1,5 % avant, la moitié des 120 points de l'article 15 et des 3 % de l'article
2. Le projet que le Sénat décrit le 25 octobre 1978 porte ces 1,5 %, et 60 points par an
aux avocats déjà retraités (rapport n° 38, pages 13 et 14).

Depuis 2015, cinq tranches et des taux qui montent chaque année (arrêté du 20 juin 2014,
annexe 1, JORFARTI000029175883), sur le revenu de l'année.

Les montants que l'assemblée générale fixe ne sont pas au Journal officiel : 41 674 € de
première tranche et 8,7298 € le point en 2015 (barème de la caisse, 16 janvier 2015) ;
8,9830 € en 2016 (barème de la caisse) ; 39 860 et 159 440 € en 2012 (perlib.fr, page de
la CNBF) ; 40 857 et 163 428 € en 2013 (Lexbase, 9 octobre 2014) ; 41 674 et 166 696 € en
2014, et 8,5252 € le point, que l'arrêté de 2014 majore de « 2,4 points » en 2015, la
valeur de service restant à 0,9265 €.
"""

from __future__ import annotations

import csv

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

import facade
from facade import Carriere, Simulateur, releve

REGIME = "cnbf_complementaire"
FRANC = 6.55957


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(revenus: dict[int, float]) -> Carriere:
    """Un avocat aux revenus donnés, parti à 67 ans, au taux plein, l'année qui suit
    son dernier exercice."""
    return Carriere.depuis_lignes(
        max(revenus) - 66, "H",
        [AnneeCarriere(annee=annee, affiliation="avocat", revenu=revenu, trimestres_valides=4)
         for annee, revenu in sorted(revenus.items())],
        age_liquidation=67)


def _points(simulateur, carriere, annee: int) -> float:
    acquis = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    return sum(nombre for regime, exercice, nombre, *_ in acquis
               if regime == REGIME and exercice == annee)


def _valeurs(mesure: str) -> dict[int, float]:
    chemin = RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv"
    with chemin.open(encoding="utf-8") as table:
        return {int(ligne["annee"]): float(ligne["valeur"])
                for ligne in csv.DictReader(t for t in table if not t.startswith("#"))
                if (ligne["regime"], ligne["mesure"]) == (REGIME, mesure)}


def _unite(points: float) -> int:
    """« Arrondi à l'unité la plus proche » (article 9)."""
    return int(points + 0.5)


#: Les points d'une année à revenu constant, pour qui part depuis 1986. 1979 : les points
#: gratuits du règlement sont ceux des règles de 1979 appliquées à 80 % du revenu, « 120
#: points par année » et, pour la tranche supérieure, « 720 points par année » au plus, des
#: revenus « plafonnés à 200 000 francs » (mémoire d'actuariat de 2017 sur l'intégration des
#: avoués, page 31, et article 16, LEGIARTI000006772068) : la première tranche entière ouvre
#: donc 120 / 0,8 = 150 points et la seconde 720 / 0,8 = 900. Les années suivantes, la
#: grille et le prix du point de l'année.
POINTS_DES_AVOCATS = {
    (1979, 50_000 / FRANC): 150,
    (1979, 200_000 / FRANC): 150 + 900,
    (1979, 300_000 / FRANC): 150 + 900,
    (2014, 40_000.0): 0.03 * 40_000 / 8.5252,
    (2014, 100_000.0): (0.03 * 41_674 + 0.06 * 58_326) / 8.5252,
    (2014, 200_000.0): (0.03 * 41_674 + 0.06 * 125_022) / 8.5252,
    (2015, 40_000.0): 0.03 * 40_000 / 8.7298,
    (2015, 100_000.0): (0.03 * 41_674 + 0.06 * 41_674 + 0.067 * 16_652) / 8.7298,
    (2015, 250_000.0): (0.03 + 0.06 + 0.067 + 0.074 + 0.081) * 41_674 / 8.7298,
    (2016, 40_000.0): 0.032 * 40_000 / 8.9830,
    (2016, 100_000.0): (0.032 * 41_674 + 0.064 * 41_674 + 0.072 * 16_652) / 8.9830,
}


@pytest.mark.parametrize("annee,revenu", sorted(POINTS_DES_AVOCATS))
def test_l_annee_achete_ses_points_au_prix_du_point(simulateur, annee, revenu):
    """Le modèle prélevait 8 % du revenu entier jusqu'en 2015, sans plafond, et servait
    ces cotisations, revalorisées aux prix, au rendement unique de 8,5 %."""
    carriere = _carriere({a: revenu for a in range(annee - 3, max(annee, 1986) + 1)})
    assert _points(simulateur, carriere, annee) == _unite(POINTS_DES_AVOCATS[annee, revenu])


@pytest.mark.parametrize("revenu_en_francs,points", [(50_000, 75), (200_000, 75 + 900)])
def test_avant_1986_la_premiere_tranche_ouvre_moitie_moins_de_points(
        simulateur, revenu_en_francs, points):
    """1,5 % jusqu'au décret n° 85-1374, qui double au 1er janvier 1986 « les points acquis
    par cotisations en 1ère tranche depuis 1979 » : l'avocat parti en 1985 n'a, à son
    départ, que 75 des 150 points de l'année 1979 ; la seconde tranche ne change pas."""
    carriere = _carriere({a: revenu_en_francs / FRANC for a in range(1976, 1985)})
    assert _points(simulateur, carriere, 1979) == points


def test_l_annee_du_revenu_change_en_2006_et_en_2013(simulateur):
    """« Assises sur le revenu professionnel net imposable de l'année précédente » dans le
    règlement de 1979 (article 2) ; « les revenus de 2010 en 2012 » selon perlib.fr, l'avant-
    dernière année comme au régime de base (L. 723-5), que le règlement approuvé le 30
    décembre 2005 est supposé avoir reprise ; et « le revenu défini en application des
    articles L. 131-6, L. 131-6-1 et L. 131-6-2 », celui de l'année, depuis que la loi du 21
    décembre 2011 récrit L. 723-15 comme L. 723-5 (LEGIARTI000025013858)."""
    revenus = {annee: 1_000.0 * (annee - 1990) for annee in range(2000, 2017)}
    carriere, prix = _carriere(revenus), _valeurs("salaire_reference")
    for annee, du_revenu in [(2005, 2004), (2006, 2004), (2012, 2010), (2013, 2013),
                             (2014, 2014), (2015, 2015)]:
        assert _points(simulateur, carriere, annee) == _unite(
            0.03 * revenus[du_revenu] / prix[annee]), annee


def test_l_annee_de_l_installation_n_ouvre_rien_avant_2013(simulateur):
    """Sans revenu l'année d'avant, ni cotisation ni point : installé en 1990, le premier
    point est de 1991 ; installé en 2013, de 2013."""
    de_1990 = _carriere({annee: 20_000.0 for annee in range(1990, 1996)})
    assert _points(simulateur, de_1990, 1990) == 0
    assert _points(simulateur, de_1990, 1991) > 0
    de_2013 = _carriere({annee: 30_000.0 for annee in range(2013, 2018)})
    assert _points(simulateur, de_2013, 2013) > 0


@pytest.mark.parametrize("annee,diviseur", [(2007, 3), (2008, 2)])
def test_les_deux_premieres_annees_de_2006_a_2012_au_forfait_de_la_base(
        simulateur, annee, diviseur):
    """L'avant-dernière année manque aux deux premières : le tiers du plafond de la sécurité
    sociale, que l'assiette « ne peut excéder », puis la moitié (R. 723-19,
    LEGIARTI000006752396), les cotisations du régime étant « versées et recouvrées dans les
    mêmes conditions que les cotisations du régime de base » (L. 723-15). Installé en 2007,
    il en tire des points dès cette année-là."""
    carriere = _carriere({a: 60_000.0 for a in range(2007, 2013)})
    plafond = {2007: 32_184, 2008: 33_276}[annee]
    assert _points(simulateur, carriere, annee) == _unite(
        0.03 * plafond / diviseur / _valeurs("salaire_reference")[annee])


@pytest.mark.parametrize("annee,appele,de_base", [
    # « Limités, dans les cinq premières années du régime, respectivement à 1 % et à 3 % ».
    (1979, (0.01, 0.03), (0.03, 0.06)),
    (1983, (0.01, 0.03), (0.03, 0.06)),
    # Taux de base, faute de taux d'appel connu : 1,5 % avant le doublement de 1986.
    (1985, (0.015, 0.06), (0.03, 0.06)),
    (1986, (0.03, 0.06), (0.03, 0.06)),
    # « 3,08 % », dont « 3 % servent à gagner des points », et « 6,15 % » en 2012 : 102,5 %.
    (2012, (0.0308, 0.0615), (0.03, 0.06)),
    (2013, (0.0309, 0.0618), (0.03, 0.06)),
    (2014, (0.0311, 0.0621), (0.03, 0.06)),
    (2015, (0.03, 0.06, 0.067, 0.074, 0.081), (0.03, 0.06, 0.067, 0.074, 0.081)),
])
def test_le_taux_appele_n_ouvre_de_points_qu_a_hauteur_du_taux_de_base(
        simulateur, annee, appele, de_base):
    """103 % des taux de base en 2013 : 2,68, 6,59 et 9,48 % appelés dans les classes
    facultatives dont les taux de base sont 2,60, 6,40 et 9,20 % (Lexbase, 9 octobre
    2014 ; article 2-1, LEGIARTI000006772049). 103,5 % en 2014 : 3,11 et 6,21 %. Les
    points se comptent au taux de base, « corrigé par référence » (article 9)."""
    periodes = simulateur.catalogue[REGIME].de_l_annee(annee)
    assert [p.taux_cotisation_retraite for p in periodes] == pytest.approx(list(appele))
    assert [p.taux_calcul_points or p.taux_cotisation_retraite for p in periodes] == (
        pytest.approx(list(de_base)))


@pytest.mark.parametrize("annee,premiere,plafond", [
    (1979, 50_000 / FRANC, 200_000 / FRANC),
    (2012, 39_860, 159_440), (2013, 40_857, 163_428), (2014, 41_674, 166_696)])
def test_les_deux_tranches_s_arretent_a_une_et_quatre_fois_la_premiere(
        simulateur, annee, premiere, plafond):
    """« Sur une 2e tranche (tranche B) de un à quatre plafonds de la tranche A » (rapport du
    Sénat n° 38, page 13) ; 1979, déduit des points gratuits ; 2012 à 2014, publiées."""
    une, deux = (p.bornes_en_euros(annee) for p in simulateur.catalogue[REGIME].de_l_annee(annee))
    assert (une[1], deux[0], deux[1]) == pytest.approx((premiere, premiere, plafond), abs=0.01)


def test_le_prix_du_point_va_de_10_francs_a_celui_des_baremes():
    """10 F en 1979 : 6 % de 80 % des 150 000 F de la tranche supérieure, divisés par les
    720 points qu'ils ouvrent. Entre 1979 et 2014, aucun prix n'est publié : il suit le
    plafond de la sécurité sociale, à la dérive près que donnent ses deux bouts — l'article
    9 le fixe « en fonction de l'évolution des revenus moyens de la profession ». Celui
    qu'on en tire pour 2013 est, à trois dix-millièmes près, celui de 2014 ramené par la
    première tranche, de 41 674 à 40 857 €."""
    prix, service = _valeurs("salaire_reference"), _valeurs("valeur_service")
    assert prix[1979] * FRANC == pytest.approx(0.06 * 0.8 * 150_000 / 720, abs=1e-3)
    assert sorted(prix) == list(range(1979, max(prix) + 1))
    assert [prix[a] for a in sorted(prix)] == sorted(prix.values())
    assert (prix[2014], prix[2015], prix[2016]) == (8.5252, 8.7298, 8.9830)
    assert prix[2014] * 1.024 == pytest.approx(prix[2015], abs=1e-4)
    assert prix[2013] == pytest.approx(8.5252 * 40_857 / 41_674, rel=5e-4)
    # « Le rendement prévu est de 12,50 % » (rapport du Sénat n° 38, page 13) : 1,25 F.
    assert service[1979] * FRANC == pytest.approx(1.25, abs=1e-3)
    rendements = [service[a] / prix[a] for a in range(1979, 2017)]
    assert all(suivant < un for un, suivant in zip(rendements, rendements[1:]))
    # Le rendement, « 11,07 % » en 2012, « 10,98 % », « 10,87 % », « 10,61 % » et
    # « 10,37 % » de 2013 à 2016 (même mémoire, annexe 6).
    assert [round(100 * service[a] / prix[a], 2) for a in range(2012, 2017)] == [
        11.07, 10.98, 10.87, 10.61, 10.37]


def test_la_pension_est_le_produit_des_points_par_la_valeur_du_point(simulateur):
    """50 000 € par an de 2014 à 2017, et le départ à 67 ans : la première tranche entière
    et 8 326 € de la deuxième. 1 749,78 € au taux de base en 2014 et en 2015, 1 866,43 €
    en 2016 (3,20 et 6,40 %), 1 983,08 € en 2017 (3,40 et 6,80 %), divisés par 8,5252,
    8,7298, 8,9830 et 9,2435 €, arrondis à l'unité : 205 + 200 + 208 + 215 = 828 points,
    servis 0,9404 € en 2018 (COR, séance du 20 décembre 2018, document n° 9) : 778,65 €."""
    resultat = simulateur.scenario_actuel.calculer(
        _carriere({annee: 50_000.0 for annee in range(2014, 2018)}))
    pension = {p.regime: p for p in resultat.pensions_par_regime}[REGIME]
    points = [_unite(1_749.78 / 8.5252), _unite(1_749.78 / 8.7298),
              _unite(1_866.432 / 8.9830), _unite(1_983.084 / 9.2435)]
    assert points == [205, 200, 208, 215]
    assert pension.montant == pytest.approx(828 * 0.9404, abs=0.05), pension.detail


@pytest.mark.parametrize("naissance,debut,liquidation,points", [
    # Au barreau du 1er janvier 1970 à ses 65 ans : neuf années, de 1970 à 1978.
    (1945, 25.0, 65.0, 9 * 120),
    # Depuis le 1er janvier 1950 : vingt-neuf années, vingt-cinq au plus.
    (1925, 25.0, 65.0, 3_000),
    # Depuis le 1er juillet 1970 : 1970 n'est pas une année civile complète.
    (1945, 25.5, 65.0, 8 * 120),
    # Depuis le 1er janvier 1979 : rien avant la création.
    (1954, 25.0, 65.0, 0),
    # Partis avant le doublement du 1er janvier 1986, à 60 points : vingt et une années de
    # 1958 à 1978 ; trente-neuf depuis 1940, vingt-cinq au plus.
    (1918, 40.0, 65.0, 21 * 60),
    (1915, 25.0, 65.0, 1_500),
])
def test_cent_vingt_points_gratuits_par_annee_d_avant_1979(
        simulateur, naissance, debut, liquidation, points):
    """« Tous les avocats en activité à la date de mise en oeuvre du régime bénéficient
    d'une attribution de points gratuits, dans la limite de vingt-cinq années antérieures
    d'activité effective [...] sur la base de 120 points par année d'ancienneté, avec un
    maximum d'attribution de 3.000 points » (article 15 ; annexe 2, article 2, depuis
    l'arrêté du 20 juin 2014, JORFARTI000029175884). La moitié avant que le décret
    n° 85-1374 ne les double, le 1er janvier 1986. Au demi-salaire moyen, sous la tranche
    supérieure de l'article 16."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier("avocat", debut, 0.5)],
        age_liquidation=liquidation, macro=simulateur.macro, mois_naissance=1)
    gratuits = releve.construire(simulateur.scenario_actuel, carriere).droits.gratuits
    assert gratuits.get(REGIME, (0.0, None))[0] == pytest.approx(points)


@pytest.mark.parametrize("retour", [None, 40.0])
def test_les_points_gratuits_ne_vont_qu_a_l_avocat_en_activite_en_1979(simulateur, retour):
    """« Tous les avocats en activité à la date de mise en oeuvre du régime » : avocat de
    1970 à 1977, puis salarié, rien, qu'il redevienne avocat en 1985 ou non."""
    metiers = [Metier("avocat", 25.0, 1.0), Metier("salarie_prive_non_cadre", 33.0)]
    metiers += [] if retour is None else [Metier("avocat", retour, 1.0)]
    carriere = Carriere.depuis_parcours(
        annee_naissance=1945, sexe="F", age_liquidation=65.0, macro=simulateur.macro,
        mois_naissance=1, metiers=metiers)
    gratuits = releve.construire(simulateur.scenario_actuel, carriere).droits.gratuits
    assert REGIME not in gratuits


@pytest.mark.parametrize("installation,dernier_exercice,revenu_en_francs,points", [
    # 100 000 F : 80 % de 50 000 F de tranche supérieure, à 6 %, font 2 400 F, 240 points à
    # 10 F, pour chacune des neuf années de 1970 à 1978.
    (1970, 1990, 100_000, 9 * 120 + 9 * 240),
    # Au plafond de 200 000 F, 720 points, quinze années au plus ; vingt-quatre à 120.
    (1955, 1990, 300_000, 24 * 120 + 15 * 720),
    # Dans la première tranche, rien de plus.
    (1970, 1990, 40_000, 9 * 120),
    # Parti en 1985 : le doublement de 1986 ne touche que les points forfaitaires.
    (1970, 1984, 100_000, 9 * 60 + 9 * 240),
])
def test_la_tranche_superieure_ouvre_d_autres_points_gratuits(
        simulateur, installation, dernier_exercice, revenu_en_francs, points):
    """« Les avocats en activité à la date de mise en vigueur du régime et cotisant dans la
    tranche supérieure de revenus [...] bénéficieront d'une attribution, dans la limite de
    quinze années d'ancienneté, d'un nombre de points déterminé en fonction du revenu
    professionnel moyen des trois années précédant la mise en vigueur du régime », « pris en
    compte à concurrence de 80 p. 100 » (article 16, LEGIARTI000006772068) : aux règles de la
    deuxième tranche en 1979, 720 points par an au plus (mémoire d'actuariat de 2017, p. 31)."""
    carriere = _carriere({annee: revenu_en_francs / FRANC
                          for annee in range(installation, dernier_exercice + 1)})
    gratuits = releve.construire(simulateur.scenario_actuel, carriere).droits.gratuits
    assert gratuits[REGIME][0] == points


def test_le_revenu_moyen_des_trois_annees_fait_la_tranche_superieure(simulateur):
    """Installé le 1er janvier 1977, 150 000 F en 1977 et en 1978 : 100 000 F de moyenne sur
    les trois années qui précèdent le régime, 240 points pour chacune de ses deux années.
    Diviser par trois, et non par deux, est la lecture littérale de l'article 16."""
    carriere = _carriere({annee: 150_000 / FRANC for annee in range(1977, 1991)})
    gratuits = releve.construire(simulateur.scenario_actuel, carriere).droits.gratuits
    assert gratuits[REGIME][0] == 2 * 120 + 2 * 240


def test_les_points_gratuits_se_disent_ceux_des_avocats(simulateur):
    """La ligne qui les isole les nomme, et les sert à la valeur du point de l'année."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1953, sexe="F", metiers=[Metier("avocat", 23.0, 1.0)],
        age_liquidation=67.0, macro=simulateur.macro, mois_naissance=1)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    avantage = {a.code: a for a in resultat.avantages_appliques}["points_gratuits_rco"]
    # De janvier 1976 à 1978, trois années : 360 points à 0,9480 € en 2020.
    assert avantage.montant == pytest.approx(360 * 0.9480, abs=0.05)
    assert "avocats" in avantage.libelle and "agricole" not in avantage.libelle
    assert "360.00 points" in avantage.detail and "chef" not in avantage.detail


def test_les_points_gratuits_de_deux_regimes_se_disent_chacun(simulateur):
    """Exploitante de 1970 à 1975 et de 1995 à 2019, avocate de 1976 à 1994 : 360 points au
    barreau, et ceux de la complémentaire agricole pour ses années de chef."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1953, sexe="F", age_liquidation=67.0, macro=simulateur.macro,
        mois_naissance=1, metiers=[Metier("exploitant_agricole", 17.0, 0.7),
                                   Metier("avocat", 23.0, 1.0),
                                   Metier("exploitant_agricole", 42.0, 0.7)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    avantage = {a.code: a for a in resultat.avantages_appliques}["points_gratuits_rco"]
    assert "360.00 points pour les années de barreau d'avant 1979" in avantage.detail
    assert "pour les années de chef d'exploitation d'avant 2003" in avantage.detail


@pytest.mark.parametrize("annee,taux", [
    (2026, (0.07, 0.104, 0.122, 0.14, 0.158)),
    (2027, (0.07, 0.108, 0.127, 0.146, 0.165)),
    (2028, (0.07, 0.112, 0.132, 0.152, 0.172)),
    (2029, (0.07, 0.116, 0.137, 0.158, 0.179)),
    (2050, (0.07, 0.116, 0.137, 0.158, 0.179)),
])
def test_les_taux_montent_jusqu_en_2029(simulateur, annee, taux):
    """Le règlement écrit d'avance les taux de la période transitoire, qui finit en 2029 par
    une classe unique (annexe 1, années N + 12 à « N + 14 et suivantes », rédaction de
    l'arrêté du 18 décembre 2025). Le modèle gardait ceux de 2026."""
    periodes = simulateur.catalogue[REGIME].de_l_annee(annee)
    assert [p.taux_cotisation_retraite for p in periodes] == pytest.approx(list(taux))


def test_le_rendement_des_annees_a_venir_baisse_jusqu_a_sept_et_demi():
    """« L'évolution de la valeur d'achat du point ne peut être inférieure à l'augmentation
    de la valeur de service majorée de 2,4 points », et le rendement « ne pourra être – au
    terme de la période transitoire [...] – supérieur à 7,5 % » (article 2). Les années que
    nul barème ne couvre encore étaient servies à 8,5 %, plus que les 8,19 % de 2026."""
    chemin = RACINE_DONNEES / "reference" / "regimes" / "rendements_points.csv"
    with chemin.open(encoding="utf-8") as table:
        lignes = [ligne for ligne in csv.DictReader(t for t in table if not t.startswith("#"))
                  if ligne["regime"] == REGIME]
    rendement = {annee: float(ligne["rendement"]) for ligne in lignes
                 for annee in range(int(ligne["debut"]), int(ligne["fin"]) + 1)}
    de_2026 = _valeurs("valeur_service")[2026] / _valeurs("salaire_reference")[2026]
    assert rendement[2026] == pytest.approx(de_2026, abs=5e-5)
    # Une hausse de 1,5 % de la valeur de service, donc de 3,9 % du prix.
    assert rendement[2027] == pytest.approx(de_2026 * 1.015 / 1.039, abs=5e-5)
    assert rendement[2028] == pytest.approx(de_2026 * (1.015 / 1.039) ** 2, abs=5e-5)
    assert {rendement[annee] for annee in range(2029, 2101)} == {0.075}
