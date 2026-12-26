"""Les versements uniques des petites pensions (action 138, étape 17).

La pension du régime général sous le seuil de R. 351-26 n'est pas servie : un
versement forfaitaire unique de quinze annuités la remplace, jusqu'à ce que la
loi n° 2014-40 le réserve, depuis 2016, à qui a pris sa première retraite avant
(fiche ``versement_forfaitaire_unique``). L'Agirc-Arrco verse en capital
l'allocation d'au plus cent points, au coefficient de l'âge révolu — avant
2019, l'Arrco jusqu'à cent points, l'Agirc sous cinq cents (fiche
``versement_unique_agirc_arrco``) — ; l'Ircantec, sous trois cents points, les
points au salaire de référence de l'année d'avant (fiche
``versement_unique_ircantec``). Le capital versé à l'assuré de ces deux-là ne
laisse pas de réversion.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
from retraite_notionnelle.types_du_pont.droit import PensionRegime
from retraite_notionnelle.donnees.chargement import Fiabilite

from facade import Simulateur, completer
from outils_pont import Saisies

FICHE_DU_VERSEMENT_AGIRC_ARRCO = completer.FICHE_DU_VERSEMENT_AGIRC_ARRCO
FICHE_DU_VERSEMENT_FORFAITAIRE = completer.FICHE_DU_VERSEMENT_FORFAITAIRE
FICHE_DU_VERSEMENT_IRCANTEC = completer.FICHE_DU_VERSEMENT_IRCANTEC
FICHE_DU_VERSEMENT_RCI = completer.FICHE_DU_VERSEMENT_RCI

RACINE = Path(__file__).resolve().parents[1]

#: 175 francs, le seuil du 1er juillet 1974, en euros.
CENT_SOIXANTE_QUINZE_FRANCS = 175 / 6.55957


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _regle(simulateur, nom: str, date: str) -> dict:
    return simulateur.scenario_actuel.fiches_datees.regle(nom, date)


def _pensions(simulateur, naissance: int, age: float,
              lignes: list[tuple[int, str, float]]) -> dict[str, PensionRegime]:
    """Les pensions d'une carrière que son relevé dit, ligne à ligne, d'une
    assurée née le 15 janvier : le jour se déclare, puisque la date du départ
    se compte depuis lui ; celui que la présomption pose a son test
    (``test_chronologie.py`` ; feuille de route, action 135, levier 2)."""
    carriere = simulateur.carriere_releve(
        annee_naissance=naissance, sexe="F", age_liquidation=age, jour_naissance=15,
        releve=[LigneRelevee(annee=a, affiliation=s, revenu=r) for a, s, r in lignes])
    return {p.regime: p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}


# -- les fiches ----------------------------------------------------------------

def test_le_seuil_du_regime_general_suit_le_bareme_de_la_cnav(simulateur):
    """175 F au 1er juillet 1974, revalorisés comme les pensions : 156,09 € jusqu'en
    septembre 2015, 156,24 € depuis octobre ; aucun versement avant 1974, et,
    depuis 2016, seulement à qui a pris une retraite avant."""
    premiere = _regle(simulateur, FICHE_DU_VERSEMENT_FORFAITAIRE, "1974-07-01")
    assert (premiere["multiple"], premiere["regimes"]) == (15, ["regime_general"])
    assert completer._seuil_a_la_date(premiere["seuils"], "1974-07-01") == pytest.approx(
        CENT_SOIXANTE_QUINZE_FRANCS, abs=5e-5)
    avant_2016 = _regle(simulateur, FICHE_DU_VERSEMENT_FORFAITAIRE, "2015-09-01")
    assert completer._seuil_a_la_date(avant_2016["seuils"], "2015-09-01") == 156.09
    assert completer._seuil_a_la_date(avant_2016["seuils"], "2015-10-01") == 156.24
    assert "premiere_retraite_avant" not in avant_2016
    depuis = _regle(simulateur, FICHE_DU_VERSEMENT_FORFAITAIRE, "2026-03-01")
    assert depuis["premiere_retraite_avant"] == "2016-01-01"
    assert completer._seuil_a_la_date(depuis["seuils"], "2026-03-01") == 183.01
    assert not _regle(simulateur, FICHE_DU_VERSEMENT_FORFAITAIRE, "1974-06-01")["existe"]


def test_les_coefficients_de_l_agirc_arrco_sont_ceux_de_l_age_revolu(simulateur):
    """La valeur viagère : avant 2019, la table que reproduit la fiche RET-B100
    (17,0 à 65 ans), en points ; depuis, en euros, celle de chaque année — 29,6 à
    60 ans en 2020, 31,2 en 2023, 31,6 en 2026 ; au-delà de la table, son bout."""
    avant = _regle(simulateur, FICHE_DU_VERSEMENT_AGIRC_ARRCO, "2010-06-01")
    assert avant["mesure"] == "points"
    assert [(a["seuil_points"], a["seuil_compris"]) for a in avant["allocations"]] == [
        (100, True), (500, False)]
    assert completer.coefficient_du_versement(avant, 65.75) == (17.0, 65)
    assert completer.coefficient_du_versement(_regle(
        simulateur, FICHE_DU_VERSEMENT_AGIRC_ARRCO, "2020-06-01"), 60.0)[0] == 29.6
    assert completer.coefficient_du_versement(_regle(
        simulateur, FICHE_DU_VERSEMENT_AGIRC_ARRCO, "2023-06-01"), 60.0)[0] == 31.2
    depuis = _regle(simulateur, FICHE_DU_VERSEMENT_AGIRC_ARRCO, "2026-03-01")
    assert (depuis["mesure"], depuis["allocations"][0]["point"]) == ("montant", "agirc_arrco")
    assert [completer.coefficient_du_versement(depuis, age)[0] for age in (60.0, 65.0, 104.0)] == [
        31.6, 26.4, 2.7]
    assert not _regle(simulateur, FICHE_DU_VERSEMENT_AGIRC_ARRCO, "2003-12-01")["existe"]


@pytest.mark.parametrize("annee, coefficients", [
    (2024, {50: 41.6, 60: 31.3, 62: 29.2, 65: 26.2, 67: 24.2}),
    (2025, {50: 41.7, 55: 36.6, 60: 31.4, 62: 29.4, 65: 26.3, 67: 24.3}),
])
def test_les_tables_de_2024_et_de_2025_sont_celles_des_circulaires(
        simulateur, annee, coefficients):
    """Circulaires Agirc-Arrco n° 2023-15-DRJ et n° 2024-15-DRJ, colonne des
    droits directs ; le seuil est l'équivalent de cent points, compris (accord
    du 17 novembre 2017, article 107)."""
    for jour in (f"{annee}-01-01", f"{annee}-12-01"):
        regle = _regle(simulateur, FICHE_DU_VERSEMENT_AGIRC_ARRCO, jour)
        (allocation,) = regle["allocations"]
        assert (allocation["seuil_points"], allocation["seuil_compris"]) == (100, True)
        assert {age: completer.coefficient_du_versement(regle, float(age))[0]
                for age in coefficients} == coefficients


def test_le_seuil_de_l_ircantec_a_change_deux_fois(simulateur):
    """Arrêté du 30 décembre 1970, article 25 : moins de 500 points jusqu'en 1975,
    moins de 100 jusqu'en septembre 2008, moins de 300 depuis."""
    assert [_regle(simulateur, FICHE_DU_VERSEMENT_IRCANTEC, date)["seuil_points"]
            for date in ("1975-06-01", "1990-06-01", "2008-10-01")] == [500, 100, 300]


def test_le_rci_verse_en_une_fois_la_pension_de_moins_de_quarante_points(simulateur):
    """Règlement du RCI, article 39, depuis 2013 : la pension « composé[e], au
    total, de moins de 40 points de retraite » — ceux du RCI et des régimes
    qu'il a repris — n'est pas servie ; article 40 : la pension versée en une
    fois quand la base l'a été. Les règles du RCO et du NRCO d'avant 2013 ne
    sont pas lues."""
    for date in ("2013-01-01", "2024-06-25", "2024-06-26", "2027-01-01"):
        regle = _regle(simulateur, FICHE_DU_VERSEMENT_RCI, date)
        assert regle["existe"] and regle["seuil_points"] == 40
        assert sorted(regle["regimes"]) == ["nric", "rci", "rco_artisans"]
        assert sorted(regle["bases"]) == ["cancava", "organic", "rsi"]
    assert not _regle(simulateur, FICHE_DU_VERSEMENT_RCI, "2012-12-01")["existe"]


# -- les carrières --------------------------------------------------------------

def test_la_petite_pension_du_regime_general_est_versee_en_une_fois(simulateur):
    """Deux trimestres en 1970 : 93,18 € par an au minimum contributif, sous les
    156,09 € de 2015 ; quinze annuités en une fois. Le montant annuel reste celui
    de la pension remplacée."""
    pensions = _pensions(simulateur, 1950, 65, [(1970, "salarie_prive_non_cadre", 150.0)])
    generale = pensions["regime_general"]
    assert generale.montant < 156.09
    assert generale.capital == pytest.approx(15 * generale.montant)
    assert "versement forfaitaire unique" in generale.detail


def test_depuis_2016_seule_la_premiere_retraite_d_avant_garde_le_versement(simulateur):
    """Une pension de dix euros prise en 2018 est servie ; celle de 2017 d'une
    fonctionnaire partie en 2012 est remplacée, sur son montant de 2017."""
    seule = _pensions(simulateur, 1953, 65, [(1974, "salarie_prive_non_cadre", 300.0)])
    assert seule["regime_general"].montant < 157.48
    assert seule["regime_general"].capital is None
    lignes = [(1975, "salarie_prive_non_cadre", 300.0)] + [
        (1976 + i, "fonctionnaire_etat_actif", 20000.0) for i in range(36)]
    pensions = _pensions(simulateur, 1955, 57, lignes)
    generale = pensions["regime_general"]
    assert (pensions["fonction_publique_etat"].date_effet, generale.date_effet) == (
        "2012-02-01", "2017-02-01")
    assert generale.capital == pytest.approx(15 * generale.montant_a_l_effet)


#: Les régimes de base des artisans et des commerçants, des périodes d'après
#: 1972 et d'avant 1973, que le versement forfaitaire unique compte depuis le
#: code de 1985.
BASES_DES_INDEPENDANTS = ["cancava", "cancava_avant_1973", "organic", "organic_avant_1973",
                          "rsi"]


def test_la_base_des_artisans_et_des_commercants_suit_le_seuil_du_regime_general(simulateur):
    """L. 634-2 calcule, liquide et sert leurs pensions « dans les conditions
    définies [...] aux articles [...] L. 351-7 à L. 351-10 », dont le versement
    forfaitaire de L. 351-9 ; pour le seuil de R. 351-26, D. 634-9 totalise la
    pension des périodes d'après 1972 et l'avantage de celles d'avant, auquel le
    décret n° 73-937, article 8, applique aussi R. 351-26. Avant le code de 1985,
    la règle de ces régimes n'est pas lue."""
    for date in ("1985-12-21", "1990-06-01", "2015-09-01", "2026-03-01"):
        regle = _regle(simulateur, FICHE_DU_VERSEMENT_FORFAITAIRE, date)
        assert sorted(regle["regimes"]) == sorted(["regime_general", *BASES_DES_INDEPENDANTS])
        assert regle["totalises"] == {
            "cancava": ["cancava_avant_1973"], "organic": ["organic_avant_1973"],
            "rsi": ["cancava_avant_1973", "organic_avant_1973"]}
    avant = _regle(simulateur, FICHE_DU_VERSEMENT_FORFAITAIRE, "1985-12-01")
    assert (avant["regimes"], avant.get("totalises", {})) == (["regime_general"], {})


def test_la_petite_pension_du_commercant_est_versee_en_une_fois(simulateur):
    """Une année de commerce en 1980, prise à 65 ans en 1990, 1995 et 2010 : la
    pension d'ORGANIC, sous le seuil de la date d'effet — 104,92 €, 117,13 € et
    147,83 € —, est remplacée par quinze annuités en une fois."""
    for naissance, seuil in ((1925, 104.9154), (1930, 117.1312), (1945, 147.83)):
        organic = _pensions(simulateur, naissance, 65, [(1980, "commercant", 1500.0)])["organic"]
        assert organic.montant < seuil
        assert organic.capital == pytest.approx(15 * organic.montant)
        assert "versement forfaitaire unique" in organic.detail


def test_la_pension_alignee_et_l_avantage_d_avant_1973_se_totalisent(simulateur):
    """D. 634-9 : « sont totalisés le montant annuel de la pension de vieillesse
    [...] au titre des périodes d'assurance postérieures au 31 décembre 1972, le
    montant de l'avantage de vieillesse [...] au titre des périodes d'assurance et
    d'activité non salariée antérieures au 1er janvier 1973 ». L'artisane de 1971
    et de 1980, partie en 2010 : sa pension alignée passerait seule sous le seuil
    de 147,83 €, pas avec ses points d'avant 1973 ; rien n'est versé en une fois.
    Celle de 1972 et de 1980, à peine cotisées : ensemble sous le seuil, chacune
    est remplacée par quinze annuités ; l'avantage d'avant 1973 seul, de même."""
    seuil = 147.83
    pensions = _pensions(simulateur, 1945, 65,
                         [(1971, "artisan", 3000.0), (1980, "artisan", 1500.0)])
    alignee, avant = pensions["cancava"], pensions["cancava_avant_1973"]
    assert alignee.montant < seuil < alignee.montant + avant.montant
    assert (alignee.capital, avant.capital) == (None, None)
    pensions = _pensions(simulateur, 1945, 65,
                         [(1972, "artisan", 100.0), (1980, "artisan", 800.0)])
    alignee, avant = pensions["cancava"], pensions["cancava_avant_1973"]
    assert alignee.montant + avant.montant < seuil
    assert alignee.capital == pytest.approx(15 * alignee.montant)
    assert avant.capital == pytest.approx(15 * avant.montant)
    assert "avec l'avantage d'avant 1973" in alignee.detail
    seul = _pensions(simulateur, 1945, 65, [(1972, "commercant", 100.0)])["organic_avant_1973"]
    assert seul.montant < seuil
    assert seul.capital == pytest.approx(15 * seul.montant)


def test_la_base_de_l_artisan_versee_en_une_fois_emporte_le_rci(simulateur):
    """Article 40 du règlement du RCI, par le versement de la base de l'artisan
    elle-même : la pension du RSI de 2014, 100 € par an sous le seuil de
    156,09 €, est remplacée par quinze annuités, et celle du RCI, quel que soit
    le nombre de ses points, l'est aussi."""
    carriere = simulateur.carriere_releve(
        annee_naissance=1950, sexe="F", age_liquidation=64, jour_naissance=15,
        releve=[LigneRelevee(annee=2010, affiliation="artisan", revenu=4000.0)])
    pensions = [PensionRegime("rsi", 100.0, "annuites", "", Fiabilite.HAUTE),
                PensionRegime("rci", 1000 * 1.178, "points", "", Fiabilite.HAUTE)]
    completer.verser_en_capital(simulateur.scenario_actuel, carriere, pensions, [], {"rci": 1000.0})
    assert pensions[0].capital == pytest.approx(1500.0)
    assert pensions[1].capital is not None
    assert "sa pension de base versée en une fois" in pensions[1].detail


def test_l_arrco_d_avant_2019_compte_ses_points_minores_ou_non(simulateur):
    """En 2015, les points Arrco d'une année à 21 ans, 1971 (rien avant 21 ans
    jusqu'en 1973 : accord de 1961, annexe I, art. 4) : un capital, la pension
    annuelle par 17,0 à 65 ans ; en 2018, ceux de 1974 minorés de 5 % : un
    capital encore."""
    arrco = _pensions(simulateur, 1950, 65, [(1971, "salarie_prive_non_cadre", 800.0)])["arrco"]
    assert arrco.capital == pytest.approx(17.0 * arrco.montant)
    minoree = _pensions(simulateur, 1953, 65, [(1974, "salarie_prive_non_cadre", 300.0)])["arrco"]
    assert "coefficient d'anticipation" in minoree.detail
    assert minoree.capital == pytest.approx(17.0 * minoree.montant)


def test_en_2019_l_agirc_arrco_garde_la_table_d_avant_la_fusion(simulateur):
    """Le seuil est celui de l'accord du 17 novembre 2017, article 107 :
    « inférieur ou égal à une somme équivalant à 100 points ». La table de 2019
    n'est pas trouvée : la fiche garde celle de la fiche RET-B100, 19,1 à
    soixante ans, 17,0 à soixante-cinq."""
    regle = _regle(simulateur, FICHE_DU_VERSEMENT_AGIRC_ARRCO, "2019-06-01")
    (allocation,) = regle["allocations"]
    assert (allocation["seuil_points"], allocation["seuil_compris"]) == (100, True)
    assert [completer.coefficient_du_versement(regle, age)[0]
            for age in (55.0, 60.0, 65.0)] == [21.0, 19.1, 17.0]
    arrco = _pensions(simulateur, 1954, 65,
                      [(1984, "salarie_prive_non_cadre", 2000.0)])["arrco"]
    assert arrco.capital == pytest.approx(17.0 * arrco.montant)


def test_l_agirc_arrco_compare_l_allocation_a_cent_points(simulateur):
    """En 2022, 30,72 € d'allocation, sous les 128,41 € de cent points à 1,2841 € :
    un capital à 26,1 fois, le coefficient de 64 ans de la table de 2020 ; deux ans
    de salaires plus hauts la portent au-dessus, et elle est servie."""
    petite = _pensions(simulateur, 1958, 64, [(1978, "salarie_prive_non_cadre", 2000.0)])
    assert petite["arrco"].montant <= 128.41
    assert petite["arrco"].capital == pytest.approx(26.1 * petite["arrco"].montant)
    grande = _pensions(simulateur, 1958, 64, [(1978, "salarie_prive_non_cadre", 6000.0),
                                              (1979, "salarie_prive_non_cadre", 6000.0)])
    assert grande["arrco"].montant > 128.41
    assert grande["arrco"].capital is None


@pytest.mark.parametrize("naissance, coefficient", [(1962, 29.2), (1963, 29.4)])
def test_le_capital_agirc_arrco_suit_la_table_de_l_annee_du_depart(
        simulateur, naissance, coefficient):
    """Partie à 62 ans en 2024, puis en 2025, pour une seule année cotisée :
    l'allocation annuelle, sous cent points, par le coefficient de 62 ans de
    la table de l'année."""
    arrco = _pensions(simulateur, naissance, 62,
                      [(1984, "salarie_prive_non_cadre", 2000.0)])["arrco"]
    assert 0 < arrco.montant < 100 * 1.4159
    assert arrco.capital == pytest.approx(coefficient * arrco.montant)


def test_l_ircantec_verse_les_points_au_salaire_de_reference_d_avant(simulateur):
    """En 2022, 116,41 points, moins de 300 : les points par 5,028 €, le salaire de
    référence de 2021, après le coefficient d'anticipation qui frappe la pension
    qu'il remplace, 0,88 à 64 ans pour la génération 1958 : l'article 16 de
    l'arrêté du 30 décembre 1970 affecte de son coefficient « le total des points
    de retraite », que l'article 25 multiplie par le salaire de référence, et la
    caisse fait de même (M@rel, 22 novembre 2026)."""
    ircantec = _pensions(simulateur, 1958, 64, [(1978, "contractuel_public", 3000.0)])["ircantec"]
    assert ircantec.capital == pytest.approx(116.41 * 0.88 * 5.028, rel=1e-4)
    assert "salaire de référence de 2021" in ircantec.detail


def test_le_capital_de_l_ircantec_porte_la_majoration_pour_enfants(simulateur):
    """La même, mère de trois enfants : l'article 15 majore de 10 % « le total des
    points de retraite », que l'article 25 paie ; la caisse compte la majoration
    avant le seuil (M@rel, 22 novembre 2026)."""
    carriere = simulateur.carriere_releve(
        annee_naissance=1958, sexe="F", age_liquidation=64, jour_naissance=15,
        nombre_enfants=3, naissances_enfants=["1980-01-01", "1982-01-01", "1984-01-01"],
        releve=[LigneRelevee(annee=1978, affiliation="contractuel_public", revenu=3000.0)])
    ircantec = {p.regime: p for p in
                simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}["ircantec"]
    assert ircantec.capital == pytest.approx(116.41 * 0.88 * 1.10 * 5.028, rel=1e-4)
    assert "majoration pour enfants 1.10" in ircantec.detail


def test_le_rci_de_moins_de_quarante_points_est_verse_en_une_fois(simulateur):
    """L'artisane de 2020 qui a déclaré 4 000 € : 7 % de son revenu au revenu de
    référence de 2020, 17,691 €, 15,83 points (D. 635-7) ; partie à 67 ans en
    février 2022, au taux plein, sans abattement : moins de quarante points, sa
    pension « est remplacée par un versement forfaitaire unique », ses points
    par le revenu de référence de la date d'effet, 17,956 € (article 39)."""
    points = 4000 * 0.07 / 17.691
    rci = _pensions(simulateur, 1955, 67, [(2020, "artisan", 4000.0)])["rci"]
    assert rci.montant == pytest.approx(points * 1.221, rel=1e-12)
    assert rci.capital == pytest.approx(points * 17.956, rel=1e-12)
    assert "revenu de référence de 2022" in rci.detail


def test_le_rci_de_quarante_points_et_plus_est_servi(simulateur):
    """La même, à 12 000 € : 47,48 points ; sa pension est servie."""
    rci = _pensions(simulateur, 1955, 67, [(2020, "artisan", 12000.0)])["rci"]
    assert rci.montant == pytest.approx(12000 * 0.07 / 17.691 * 1.221, rel=1e-12)
    assert rci.capital is None


def test_quand_la_base_est_versee_en_une_fois_le_rci_l_est_aussi(simulateur):
    """Article 40 : « lorsque les droits acquis par l'assuré dans le régime
    d'assurance vieillesse de base ont fait l'objet d'un versement forfaitaire
    unique, le paiement de la pension complémentaire [...] est automatiquement
    effectué sous forme de versement forfaitaire unique [...], quel que soit le
    montant des points acquis ». Mille points de RCI en 2022, et la pension des
    régimes alignés que le régime général liquide, depuis 2017, versée en une
    fois : le RCI aussi, mille points par 17,956 € ; sans elle, il est servi."""
    carriere = simulateur.carriere_releve(
        annee_naissance=1958, sexe="F", age_liquidation=64, jour_naissance=15,
        releve=[LigneRelevee(annee=2020, affiliation="artisan", revenu=4000.0)])
    moteur = simulateur.scenario_actuel
    for capital_de_la_base, attendu in ((None, None), (1500.0, 1000 * 17.956)):
        pensions = [PensionRegime("regime_general", 100.0, "annuites", "", Fiabilite.HAUTE,
                                  capital=capital_de_la_base),
                    PensionRegime("rci", 1000 * 1.221, "points", "", Fiabilite.HAUTE)]
        completer.verser_en_capital(moteur, carriere, pensions, [], {"rci": 1000.0})
        assert pensions[1].capital == (None if attendu is None else pytest.approx(attendu))
    # Avant la liquidation unique, la pension du régime général n'est pas celle
    # de l'artisan : son versement ne fait pas celui du RCI.
    ancienne = simulateur.carriere_releve(
        annee_naissance=1952, sexe="F", age_liquidation=64, jour_naissance=15,
        releve=[LigneRelevee(annee=2010, affiliation="artisan", revenu=4000.0)])
    pensions = [PensionRegime("regime_general", 100.0, "annuites", "", Fiabilite.HAUTE,
                              capital=1500.0),
                PensionRegime("rsi", 100.0, "annuites", "", Fiabilite.HAUTE),
                PensionRegime("rci", 1000 * 1.178, "points", "", Fiabilite.HAUTE)]
    completer.verser_en_capital(moteur, ancienne, pensions, [], {"rci": 1000.0})
    assert pensions[2].capital is None


def test_la_retraite_progressive_n_est_jamais_versee_en_capital(simulateur):
    """L'allocation de l'Agirc-Arrco est servie « dans tous les cas » à la
    retraite progressive (circulaire n° 2020-02-DRJ) ; le modèle ne remplace
    aucune pension provisoire."""
    carriere = simulateur.carriere_releve(
        annee_naissance=1958, sexe="F", age_liquidation=64,
        releve=[LigneRelevee(annee=1978, affiliation="salarie_prive_non_cadre", revenu=2000.0)])
    pensions = [PensionRegime("arrco", 30.0, "points", "", Fiabilite.HAUTE)]
    moteur = simulateur.scenario_actuel
    assert completer.verser_en_capital(moteur, carriere, pensions, [], {"arrco": 27.0},
                             nature="provisoire") is None
    assert pensions[0].capital is None
    assert completer.verser_en_capital(moteur, carriere, pensions, [], {"arrco": 27.0}) is not None
    assert pensions[0].capital == pytest.approx(30.0 * 26.1)


@pytest.mark.parametrize("ligne, regime", [
    ("1978:salarie_prive_non_cadre:2000", "arrco"),
    ("1978:contractuel_public:3000", "ircantec"),
    ("2020:artisan:4000", "rci")])
def test_le_capital_verse_a_l_assure_ne_laisse_pas_de_reversion(ligne, regime):
    """« Le versement unique au profit des bénéficiaires de droits directs supprime
    tous droits à réversion » (accord du 17 novembre 2017, article 107) ; à
    l'Ircantec, il « supprime tout droit pour le conjoint » (article 25) ; au RCI,
    il « fait obstacle à l'attribution d'une pension de réversion » (règlement,
    article 41, II)."""
    sortie = Saisies(Simulateur).simuler({
        **REQUETE, "naissance": "1958", "liquidation": "64", "releve": ligne,
        "conjoint": "1960", "deces": "2023-05"}).dictionnaire()
    directe, = [p for p in sortie["scenarios"]["actuel"]["par_regime"]
                if p["regime"] == regime]
    assert "versée en capital" in directe["detail"]
    assert regime not in {r["regime"] for r in sortie["reversion"]["regimes"]}
    assert "regime_general" in {r["regime"] for r in sortie["reversion"]["regimes"]}


# -- les deux moteurs -----------------------------------------------------------

REQUETE = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "debut": "20", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "interruptions": "", "liquidation": "62", "naissance": "1953", "primes": "0",
    "profil": "plat", "projection": "cor_reference", "salaire": "0.45", "sexe": "F",
    "statut": "salarie_prive_non_cadre", "stock": "prix", "table": "unisexe",
}
#: Le versement forfaitaire de 2015, avec ou sans enfants ; la pension de 2018,
#: servie ; celle de 2017 d'une fonctionnaire partie en 2012 ; l'Agirc-Arrco et
#: l'Ircantec de 2022 ; le RCI de moins de quarante points, et sa réversion ; la
#: commerçante de 2010, et les deux artisanes dont la pension alignée et
#: l'avantage d'avant 1973 se totalisent, sous le seuil et au-dessus.
CAS = [
    {"naissance": "1945", "liquidation": "65", "releve": "1980:commercant:1500"},
    {"naissance": "1945", "liquidation": "65", "releve": "1972:artisan:100,1980:artisan:800"},
    {"naissance": "1945", "liquidation": "65",
     "releve": "1971:artisan:3000,1980:artisan:1500"},
    {"naissance": "1950", "liquidation": "65", "releve": "1970:salarie_prive_non_cadre:150"},
    {"naissance": "1950", "liquidation": "65", "enfants": "3",
     "releve": "1970:salarie_prive_non_cadre:150"},
    {"naissance": "1953", "liquidation": "65", "releve": "1973:salarie_prive_non_cadre:300"},
    {"naissance": "1955", "liquidation": "57", "releve": ",".join(
        ["1975:salarie_prive_non_cadre:300"]
        + [f"{1976 + i}:fonctionnaire_etat_actif:20000" for i in range(36)])},
    {"naissance": "1958", "liquidation": "64", "releve": "1978:salarie_prive_non_cadre:2000"},
    {"naissance": "1958", "liquidation": "64", "releve": "1978:contractuel_public:3000",
     "conjoint": "1960", "deces": "2023-05"},
    {"naissance": "1955", "liquidation": "67", "releve": "2020:artisan:4000"},
    {"naissance": "1958", "liquidation": "64", "releve": "2020:artisan:4000",
     "conjoint": "1960", "deces": "2023-05"},
]


def test_les_deux_moteurs_versent_les_memes_capitaux():
    """Le journal de l'échéancier — les composantes et leur formule, la réversion —
    est le même en Python et en JavaScript."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    from outils_sorties import sortie_figee

    requetes = [{**REQUETE, **cas} for cas in CAS]
    obtenus = sortie_figee("comparer-liquidation.mjs", requetes)
    formules = json.dumps(obtenus, ensure_ascii=False)
    for marque in ("versement forfaitaire unique", "versée en capital", "salaire de référence",
                   "revenu de référence"):
        assert marque in formules, marque
