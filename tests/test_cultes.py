"""La pension du régime des cultes en deux fractions : celle des périodes
d'avant 1998 aux règles du 31 décembre 1997 — le maximum de l'année au
prorata de la durée, les années d'avant 1979 validées gratuitement —,
adaptées par le décret n° 2006-1325 ; celle des périodes suivantes aux règles
du régime général. La règle est dans `droit/cultes.py`, la fiche dans
`regles/cultes_fractions_de_pension.yaml` ; le balayage des deux statuts et
les témoins `cultes_*` confrontent les deux moteurs."""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle import Parametres
from retraite_notionnelle.config import RACINE_DONNEES, PartCotisation
from retraite_notionnelle.donnees.chargement import Fiabilite
from retraite_notionnelle.donnees.regimes import CotisationsDesCultes

import facade
from facade import ConstructeurCompte, Simulateur, commun, cultes
from facade import releve as _releve

FRANCS_PAR_EURO = 6.55957


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(simulateur, naissance, debut, depart, affiliation="ministre_du_culte",
              mois_naissance=1):
    """La carrière d'un assuré né le 15 du mois : le jour se déclare, puisque
    la date du départ se compte depuis lui ; celui que la présomption pose a
    son test (``test_chronologie.py`` ; feuille de route, action 135,
    levier 2)."""
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=affiliation,
        mois_naissance=mois_naissance, jour_naissance=15, age_debut=debut,
        age_liquidation=depart, niveau_salaire=1.0, profil_carriere="plat")


def _cavimac(resultat):
    return next(p for p in resultat.pensions_par_regime if p.regime == "cavimac")


def _euros(texte: str) -> float:
    return float(texte.replace(",", ""))


def _fractions(detail: str) -> tuple[float, float]:
    """Les deux montants que le détail écrit : la fraction d'après 1997, puis
    celle d'avant 1998."""
    apres = re.search(r"= ([\d,]+\.\d\d) € ; avant 1998", detail)
    avant = re.search(r"avant 1998, .*? = ([\d,]+\.\d\d) €", detail)
    return _euros(apres.group(1)), _euros(avant.group(1))


def test_le_maximum_suit_les_arretes_puis_les_pensions(simulateur):
    """Les arrêtés jusqu'en 1997, les coefficients des pensions ensuite :
    3 839,26 € par an en 2002 selon la réponse ministérielle du 24 mars 2003
    (question n° 11394), 452,15 € par mois au 1er janvier 2026 selon la caisse.
    La caisse arrondit à chaque revalorisation : le calcul s'en écarte de
    quelques centimes, et l'ancre de 2026 le remplace."""
    maximum = simulateur.scenario_actuel.maximum_des_cultes
    assert maximum.valeur(1978) is None
    # Le fichier garde six décimales.
    assert maximum.valeur(1979)[0] == pytest.approx(7500 / FRANCS_PAR_EURO, abs=1e-6)
    assert maximum.valeur(1990)[0] == pytest.approx(19650 / FRANCS_PAR_EURO, abs=1e-6)
    assert maximum.valeur(1997)[0] == pytest.approx(23449 / FRANCS_PAR_EURO, abs=1e-6)
    assert maximum.valeur(2002)[0] == pytest.approx(3839.26, abs=0.02)
    assert maximum.valeur(2025)[0] * 1.009 / 12 == pytest.approx(452.15, abs=0.03)
    assert maximum.valeur(2026)[0] == pytest.approx(452.15 * 12, abs=1e-9)
    assert maximum.valeur(2030)[0] == pytest.approx(
        452.15 * 12 * simulateur.macro.coefficient_prix(2026, 2030), rel=1e-12)


def test_le_maximum_est_celui_du_mois_du_depart(simulateur):
    """Depuis 1998, les revalorisations des pensions portent le maximum (décret
    n° 2006-1325, art. 2, VIII) à leur date, qui n'est pas toujours le 1er
    janvier : le 1er avril en 2013, de 1,3 %. Un député le dit de « 382,83 euros /
    mois pour 160 trimestres » avant la revalorisation d'octobre 2015 (question
    n° 90525, Journal officiel du 27 octobre 2015, p. 7991) ; la caisse arrondit
    le trimestre. Né en mars 1949, ministre du culte depuis ses vingt ans, parti
    à soixante-quatre ans, le 1er avril 2013 : sa fraction d'avant 1998 est au
    maximum de ce jour, et celle de qui part un mois plus tôt, à celui d'avant."""
    maximum = simulateur.scenario_actuel.maximum_des_cultes
    avril, mars = maximum.valeur(2013, 4)[0], maximum.valeur(2013, 3)[0]
    assert avril / 12 == pytest.approx(382.83, abs=0.05)
    assert avril == pytest.approx(mars * 1.013, rel=1e-12)
    assert maximum.valeur(2015, 9)[0] == pytest.approx(avril, rel=1e-12)
    # Un arrêté le fixe pour l'année entière, jusqu'en 1997.
    assert maximum.valeur(1990, 7) == maximum.valeur(1990)
    for mois_plus_tot, montant in ((0, avril), (1, mars)):
        pension = _cavimac(simulateur.scenario_actuel.calculer(_carriere(
            simulateur, 1949, 20, 64 - mois_plus_tot / 12, mois_naissance=3)))
        assert f"avant 1998, maximum {montant:,.2f} € × " in pension.detail


def test_la_part_de_l_ecart_monte_avec_la_generation():
    """Le V du décret n° 2006-1325 : rien avant 1939, 20 % de l'écart né en
    1939, autant de plus chaque année, l'écart entier depuis 1943."""
    assert [cultes.part_de_l_ecart(n) for n in range(1937, 1945)] == [
        0.0, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.0]


def test_les_annees_d_avant_1979_sont_validees_sans_cotisation(simulateur):
    """D. 721-11 du code de 1985 : l'activité cultuelle d'avant 1979 compte
    pour la pension, sans avoir porté de cotisation. Elle entre dans la durée
    de la CAVIMAC, jamais parmi les trimestres cotisés, et le compte notionnel
    n'en porte rien. Les services passés calédoniens, eux, s'ajoutent à une
    année cotisée à la CAFAT."""
    affiliations = simulateur.affiliations
    assert affiliations.regimes("ministre_du_culte", 1970) == ("cavimac",)
    assert affiliations.validee_sans_cotisation("ministre_du_culte", 1970)
    assert affiliations.validee_sans_cotisation("membre_congregation", 1978)
    assert not affiliations.validee_sans_cotisation("ministre_du_culte", 1979)
    assert not affiliations.validee_sans_cotisation("salarie_nouvelle_caledonie", 1970)

    # Né en 1940, ministre de vingt à soixante-dix ans.
    carriere = _carriere(simulateur, 1940, 20, 70)
    releve = _releve.construire(simulateur.scenario_actuel, carriere)
    assurance = releve.durees.par_annee["assurance"]["cavimac"]
    cotises = releve.durees.par_annee["cotises"]["cavimac"]
    assert assurance[1970] == 4 and 1970 not in cotises
    assert assurance[1985] == 4 and cotises[1985] == 4
    duree = cultes.durees(releve.durees, ("cavimac",), enfants=True)
    assert (duree.avant_1979, duree.de_1979_a_1997, duree.cotises_de_1979_a_1997) == (
        76, 76, 76)
    lignes = {ligne["id"]: ligne for ligne in releve.lignes()}
    assert not lignes["assurance_cavimac_1970"]["contributive"]
    assert lignes["assurance_cavimac_1985"]["contributive"]

    constructeur = ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=PartCotisation.TOTALE))
    assert constructeur.cotisation_annuelle(carriere, 1970).regimes == ()
    assert constructeur.cotisation_annuelle(carriere, 1985).regimes == ("cavimac",)


def test_de_1979_a_1997_le_compte_porte_les_cotisations_des_arretes(simulateur):
    """Avant 1998, ni SMIC ni taux : la cotisation de l'assuré et la
    solidarité de sa collectivité, que des arrêtés fixent chaque année
    (décret n° 79-607, art. 24 et 25 ; R. 721-29 et R. 721-30 de 1985) —
    6 210 F et 1 000 F en 1990, 3 072 F et 5 497 F en 1997. Sous la
    convention salariale, le compte ne porte que la première ; sous la
    totale, les deux. Depuis 1998, le SMIC aux taux du régime général."""
    carriere = _carriere(simulateur, 1940, 20, 70)

    def constructeur(part):
        return ConstructeurCompte(
            simulateur.macro, simulateur.catalogue, simulateur.affiliations,
            simulateur.indexation, simulateur.parametres.avec(part_cotisation=part))

    salariale = constructeur(PartCotisation.SALARIALE)
    totale = constructeur(PartCotisation.TOTALE)
    for annee, assure, solidarite in ((1990, 6210, 1000), (1997, 3072, 5497)):
        # Le fichier garde six décimales ; l'Arrco des cultes a ses lignes.
        ligne = salariale.cotisation_annuelle(carriere, annee)
        assert dict(ligne.par_regime)["cavimac"] == pytest.approx(
            assure / FRANCS_PAR_EURO, abs=1e-5)
        ligne = totale.cotisation_annuelle(carriere, annee)
        assert dict(ligne.par_regime)["cavimac"] == pytest.approx(
            (assure + solidarite) / FRANCS_PAR_EURO, abs=1e-5)
    ligne = totale.cotisation_annuelle(carriere, 1990)
    assert ligne.regimes == ("cavimac",)
    assert ligne.part_employeur == pytest.approx(1000 / FRANCS_PAR_EURO, abs=1e-5)
    assert salariale.cotisation_annuelle(carriere, 1990).part_employeur == 0.0
    # La cotisation de l'assuré est le taux total du régime général sur deux
    # fois le maximum : 12,9 % de 18 200 F en 1980, 13,9 % de 30 900 F en 1984.
    assert round(0.129 * 2 * 9100) == 2348 and round(0.139 * 2 * 15450) == 4295
    maximum = simulateur.scenario_actuel.maximum_des_cultes
    assert maximum.valeur(1984)[0] == pytest.approx(15450 / FRANCS_PAR_EURO, abs=1e-6)
    # Depuis 1998, la fiche reprend la main : 169 SMIC horaires par mois, au
    # SMIC de chaque mois — 40,72 F jusqu'en juin 2000 (décret n° 99-546),
    # 42,02 F ensuite (décret n° 2000-589).
    periode = simulateur.catalogue["cavimac"].de_l_annee(2000)[0]
    ligne = salariale.cotisation_annuelle(carriere, 2000)
    assert dict(ligne.par_regime)["cavimac"] == pytest.approx(
        169 * (6 * 40.72 + 6 * 42.02) / FRANCS_PAR_EURO * periode.taux_cotisation_salarie,
        rel=1e-6)
    # La part déplafonnée se prend sur le même forfait, et non sur le revenu
    # de l'assuré ; les montants des arrêtés la comprennent.
    ligne = totale.cotisation_annuelle(carriere, 2000)
    assert dict(ligne.par_regime)["cavimac"] == pytest.approx(
        169 * (6 * 40.72 + 6 * 42.02) / FRANCS_PAR_EURO
        * (periode.taux_cotisation_retraite + periode.taux_cotisation_deplafonnee),
        rel=1e-6)


# --- 1982 et 1979, lus aux fac-similés du Journal officiel -------------------
#
# L'index du Journal officiel ne donne que le titre de l'arrêté du 22 décembre
# 1981, et de celui du 8 janvier 1980 la seule cotisation de l'assuré : le dépôt
# estimait le reste. Les deux arrêtés sont lus à leurs fac-similés — Journal
# officiel du 4 février 1982, p. 460 (JORFTEXT000000287249), et des 21 et
# 22 janvier 1980, p. 341 (JORFTEXT000000839462).


def test_le_maximum_de_1982_est_celui_de_l_arrete_du_22_decembre_1981(simulateur):
    """« Pour l'année 1982, le montant annuel du maximum de pension mentionné
    à l'article 39 du décret du 3 juillet 1979 susvisé est fixé à 12 750 F »
    (arrêté du 22 décembre 1981, art. 1er). Le dépôt l'estimait à 12 151 F,
    moyenne géométrique de 1981 et de 1983. Né en mars 1917, ministre du
    culte parti à soixante-cinq ans le 1er avril 1982, premier jour d'un
    trimestre civil : depuis ses vingt ans, plus de cent cinquante trimestres,
    donc le maximum entier, 12 750 F par an ; depuis ses trente-cinq ans, cent
    vingt trimestres, 10 200 F."""
    maximum = simulateur.scenario_actuel.maximum_des_cultes
    valeur, fiabilite = maximum.valeur(1982)
    assert valeur == pytest.approx(12750 / FRANCS_PAR_EURO, abs=1e-6)
    assert fiabilite == Fiabilite.HAUTE
    # Les arrêtés qui l'encadrent ne bougent pas.
    assert maximum.valeur(1981)[0] == pytest.approx(10360 / FRANCS_PAR_EURO, abs=1e-6)
    assert maximum.valeur(1983)[0] == pytest.approx(14252 / FRANCS_PAR_EURO, abs=1e-6)
    for debut, francs in ((20, 12750), (35, 10200)):
        carriere = _carriere(simulateur, 1917, debut, 65, mois_naissance=3)
        assert commun.date_d_effet(carriere) == "1982-04-01"
        pension = _cavimac(simulateur.scenario_actuel.calculer(carriere))
        assert pension.montant == pytest.approx(francs / FRANCS_PAR_EURO, abs=1e-5)


def test_le_maximum_de_1982_vaut_du_1er_janvier_au_31_decembre(simulateur):
    """L'arrêté fixe le maximum « pour l'année 1982 », et le modèle prend
    celui de l'année de la date d'effet. La pension n'entre en jouissance
    qu'« au premier jour du trimestre civil » (décret n° 79-607, article 44,
    LEGIARTI000006766271) : les bornes sont donc celles de ce calendrier. La
    veille : né en septembre 1916, parti le 1er octobre 1981, dernière entrée
    de 1981, au maximum de 1981, 10 360 F (arrêté du 17 décembre 1980). Le
    jour : né en décembre 1916, parti le 1er janvier 1982, 12 750 F. La
    dernière entrée de 1982 : né en septembre 1917, parti le 1er octobre 1982,
    12 750 F encore ; né en décembre 1917, parti le 1er janvier 1983, au
    maximum de 1983, 14 252 F (arrêté du 12 janvier 1983)."""
    for naissance, mois, effet, francs in (
            (1916, 9, "1981-10-01", 10360), (1916, 12, "1982-01-01", 12750),
            (1917, 9, "1982-10-01", 12750), (1917, 12, "1983-01-01", 14252)):
        carriere = _carriere(simulateur, naissance, 20, 65, mois_naissance=mois)
        assert commun.date_d_effet(carriere) == effet
        pension = _cavimac(simulateur.scenario_actuel.calculer(carriere))
        assert pension.montant == pytest.approx(francs / FRANCS_PAR_EURO, abs=1e-5)


def test_les_cotisations_de_1979_et_de_1982_sont_celles_des_arretes(simulateur):
    """Arrêté du 22 décembre 1981, art. 2 et 3 : « Pour l'année 1982, le
    montant annuel de la cotisation forfaitaire à la charge des assurés prévue
    à l'article 24 du décret du 3 juillet 1979 susvisé est fixé à 3 290 F »,
    et celui « de la cotisation de solidarité à la charge des associations,
    congrégations et collectivités religieuses [...] à 1 380 F ». Arrêté du
    8 janvier 1980, art. 1er et 2 : pour l'année 1979, « 1 935 F » et
    « 815 F ». Le dépôt estimait 3 135 F et 1 405 F en 1982, et 1 032 F de
    solidarité en 1979. La règle de l'article 24 du décret recoupe les deux
    arrêtés : la cotisation « qui serait due pour le compte d'un assuré du
    régime général percevant un salaire lui permettant d'acquérir à
    soixante-cinq ans, pour la durée maximum d'assurance, une pension égale à
    la pension définie à l'article 39 » (LEGIARTI000006766248), soit 12,9 %,
    le taux du régime général, de deux fois le maximum : 1 935 F tout juste
    sur les 7 500 F de 1979, 3 289,50 F sur les 12 750 F de 1982."""
    carriere = _carriere(simulateur, 1940, 20, 70)

    def constructeur(part):
        return ConstructeurCompte(
            simulateur.macro, simulateur.catalogue, simulateur.affiliations,
            simulateur.indexation, simulateur.parametres.avec(part_cotisation=part))

    salariale = constructeur(PartCotisation.SALARIALE)
    totale = constructeur(PartCotisation.TOTALE)
    for annee, assure, solidarite in ((1979, 1935, 815), (1982, 3290, 1380)):
        ligne = salariale.cotisation_annuelle(carriere, annee)
        assert dict(ligne.par_regime)["cavimac"] == pytest.approx(
            assure / FRANCS_PAR_EURO, abs=1e-5)
        ligne = totale.cotisation_annuelle(carriere, annee)
        assert dict(ligne.par_regime)["cavimac"] == pytest.approx(
            (assure + solidarite) / FRANCS_PAR_EURO, abs=1e-5)
        assert ligne.part_employeur == pytest.approx(solidarite / FRANCS_PAR_EURO, abs=1e-5)
        # Lus au fac-similé, les deux montants ne sont plus des estimations.
        assert CotisationsDesCultes(RACINE_DONNEES).montants(annee)[2] == Fiabilite.HAUTE
    # L'article 24, sur les deux tables : au franc près.
    maximum = simulateur.scenario_actuel.maximum_des_cultes
    for annee in (1979, 1982):
        assure = CotisationsDesCultes(RACINE_DONNEES).montants(annee)[0]
        assert assure == pytest.approx(
            0.129 * 2 * maximum.valeur(annee)[0], abs=0.51 / FRANCS_PAR_EURO)


def test_avant_1998_la_pension_est_le_maximum_au_prorata_a_soixante_cinq_ans(simulateur):
    """D. 721-6 et D. 721-7 du code de 1985 : à soixante-cinq ans, le maximum
    de l'année au prorata de cent cinquante trimestres, et aucun minimum
    contributif. Né en 1925, ministre depuis ses trente-cinq ans : 76
    trimestres d'avant 1979 et 44 de 1979 à 1989, liquidés en 1990."""
    resultat = simulateur.scenario_actuel.calculer(_carriere(simulateur, 1925, 35, 65))
    pension = _cavimac(resultat)
    maximum = simulateur.scenario_actuel.maximum_des_cultes.valeur(1990)[0]
    assert maximum == pytest.approx(19650 / FRANCS_PAR_EURO, abs=1e-6)
    assert pension.montant == pytest.approx(maximum * 120 / 150, abs=1e-9)
    assert pension.detail == (f"avant 1998, maximum {maximum:,.2f} € × 120/150 "
                              f"= {pension.montant:,.2f} €")
    assert not any(a.code == "minimum_contributif" for a in resultat.avantages_appliques)
    # À soixante-quatre ans, le régime n'ouvre rien.
    assert simulateur.scenario_actuel.calculer(
        _carriere(simulateur, 1925, 35, 64)).motif_ouverture == "non_ouverte"


def test_au_taux_plein_la_fraction_est_portee_au_minimum_contributif(simulateur):
    """Décret n° 2006-1325, art. 2, III à V bis. Né en 1950, ministre de vingt
    à soixante-quatre ans : 36 trimestres d'avant 1979, 76 cotisés de 1979 à
    1997. Au taux plein et surcoté en 2014, la fraction d'avant 1998 est le
    maximum au prorata, surcoté, porté au minimum contributif majoré pour les
    trimestres cotisés et au minimum contributif pour les autres."""
    moteur = simulateur.scenario_actuel
    pension = _cavimac(moteur.calculer(_carriere(simulateur, 1950, 20, 64)))
    trouve = re.search(r"avant 1998, maximum [\d,.]+ € × 112/(\d+) × surcote ([\d.]+) ",
                       pension.detail)
    assert trouve, pension.detail
    duree, surcote = int(trouve.group(1)), float(trouve.group(2))
    maximum = moteur.maximum_des_cultes.valeur(2014)[0]
    base, majore, _, _ = moteur.minimum_contributif.valeurs(2014)
    attendu = (maximum * 112 / duree * surcote + (majore - maximum) * 76 / duree
               + (base - maximum) * 36 / duree)
    assert _fractions(pension.detail)[1] == pytest.approx(attendu, abs=0.01)
    assert "76 trimestres cotisés de 1979 à 1997 (minimum contributif majoré)" in pension.detail
    assert "36 trimestres d'avant 1979 (minimum contributif)" in pension.detail


def test_les_annees_d_avant_1979_attendent_fevrier_2010(simulateur):
    """Le V bis ne vaut que pour les pensions prenant effet à compter du
    1er février 2010 (décret n° 2010-103). Né le 15 décembre 1949, ministre
    depuis ses dix-huit ans, parti à soixante ans — sa pension prend effet le
    1er janvier 2010 —, puis un mois plus tard."""
    moteur = simulateur.scenario_actuel
    janvier = _cavimac(moteur.calculer(
        _carriere(simulateur, 1949, 18, 60, mois_naissance=12)))
    fevrier = _cavimac(moteur.calculer(
        _carriere(simulateur, 1949, 18, 60 + 1 / 12, mois_naissance=12)))
    assert "trimestres d'avant 1979" not in janvier.detail
    assert "trimestres d'avant 1979 (minimum contributif)" in fevrier.detail
    assert fevrier.montant > janvier.montant


def test_a_taux_minore_la_fraction_reste_au_maximum_et_se_decote(simulateur):
    """« à taux minoré, les fractions de pension avant 1979 et de 1979 à 1997
    seront portées au niveau du montant maximum de la pension « Cavimac » et
    vous aurez de plus une décote ». Née en 1955, religieuse de trente à
    soixante-deux ans : 52 trimestres avant 1998, 128 en tout quand 166 sont
    requis — vingt trimestres de décote, jusqu'à soixante-sept ans."""
    moteur = simulateur.scenario_actuel
    pension = _cavimac(moteur.calculer(
        _carriere(simulateur, 1955, 30, 62, affiliation="membre_congregation")))
    maximum = moteur.maximum_des_cultes.valeur(2017)[0]
    assert f"avant 1998, maximum {maximum:,.2f} € × 52/166 × décote 0.7500 = " in pension.detail
    assert _fractions(pension.detail)[1] == pytest.approx(
        maximum * 52 / 166 * 0.75, abs=0.01)
    assert "minimum contributif" not in pension.detail


def test_le_minimum_contributif_ne_releve_que_la_fraction_d_apres_1997(simulateur):
    """L. 351-10 ne vaut que pour la fraction des règles du régime général : le
    minimum se compare à elle, au prorata de sa durée, et la fraction d'avant
    1998, qui a ses propres majorations, n'en comble pas l'écart. Né en 1975,
    ministre de vingt et un ans à soixante-quatre : 8 trimestres avant 1998, au
    taux plein en 2039."""
    moteur = simulateur.scenario_actuel
    resultat = moteur.calculer(_carriere(simulateur, 1975, 21, 64))
    pension = _cavimac(resultat)
    apres, avant = _fractions(pension.detail)
    trouve = re.search(r"× taux [\d.]+% × (\d+)/(\d+) =", pension.detail)
    depuis_1998, duree = int(trouve.group(1)), int(trouve.group(2))
    base, majore, _, _ = moteur.minimum_contributif.valeurs(2039)
    plancher = majore * depuis_1998 / duree
    assert apres < plancher
    assert pension.montant == pytest.approx(avant + plancher, abs=0.02)


def test_avant_avril_2009_le_minimum_majore_du_v_ne_demande_pas_120_trimestres():
    """Le V du décret n° 2006-1325, article 2 (LEGIARTI000006256155, du 1er
    novembre 2006 au 30 janvier 2010), porte les trimestres cotisés de 1979 à
    1997 au « montant du minimum de pension majoré au titre des périodes ayant
    donné lieu à cotisations à la charge de l'assuré, fixé en application des
    dispositions de l'article L. 351-10 », « 100 % de l'écart pour les assurés
    nés après 1942 ». L. 351-10 ne soumet cette majoration à « une limite fixée
    par décret », 120 trimestres cotisés (D. 351-2-2), qu'aux pensions prenant
    effet à compter du 1er avril 2009 (loi n° 2008-1330, article 81, II) ; avant
    (LEGIARTI000006742926), « Ce montant minimum est majoré au titre des
    périodes ayant donné lieu à cotisations à la charge de l'assuré », sans
    condition. Né le 15 janvier 1943, ministre du culte de quarante-cinq à
    soixante-cinq ans, pension au 1er février 2008 : 40 trimestres cotisés de
    1979 à 1997, 80 en tout ; 150 trimestres de durée maximale (R. 351-6, II,
    « nés avant 1944 ») ; le minimum majoré, « 7 603,41 euros par an au 1er
    janvier 2008 » (D. 351-2-1, LEGIARTI000017870194). La fraction d'avant 1998
    vaut 7 603,41 × 40 / 150 = 2 027,58 €, et non 6 958,21 × 40 / 150 =
    1 855,52 €, le minimum seul. Par le portage (``droit_et_fige``)."""
    from outils_pont import droit_et_fige

    from retraite_notionnelle import pont

    carriere = Simulateur(Parametres()).carriere_simple(
        annee_naissance=1943, sexe="H", affiliation="ministre_du_culte",
        mois_naissance=1, jour_naissance=15, age_debut=45, age_liquidation=65,
        niveau_salaire=1.0, profil_carriere="plat")
    lus, refus = droit_et_fige(
        {"1943": ("scenario_actuel.calculer", pont.MOTEUR, carriere)})
    assert refus == {}, refus
    detail = next(p["detail"] for p in lus["1943"]["pensions_par_regime"]
                  if p["regime"] == "cavimac")
    assert ("40 trimestres cotisés de 1979 à 1997 (minimum contributif majoré) "
            "= 2,027.58 €") in detail, detail
