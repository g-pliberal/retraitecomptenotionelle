"""La décote de la complémentaire des commerçants (NRCO, régime ``nric``) d'avant 2013.

Les valeurs attendues sont celles du Journal officiel du 29 mai 2009 : l'annexe I
du règlement du NRCO, que l'arrêté du 2 avril 2009 « met à jour »
(JORFARTI000020676114). Le modèle y servait la table du RCI, qui n'est venue
qu'avec la fusion du 1er janvier 2013.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle import pont
from retraite_notionnelle.calendrier import date_d_effet

from facade import Simulateur, liquider

#: « TRIMESTRES MANQUANTS | COEFFICIENT DE DÉCOTE », de 20 à 1, recopié du
#: Journal officiel.
ANNEXE_I_DU_NRCO = {
    20: 0.8362, 19: 0.8432, 18: 0.8503, 17: 0.8575, 16: 0.8647, 15: 0.8722,
    14: 0.8797, 13: 0.8874, 12: 0.8951, 11: 0.9031, 10: 0.9112, 9: 0.9194,
    8: 0.9276, 7: 0.9362, 6: 0.9449, 5: 0.9537, 4: 0.9625, 3: 0.9718,
    2: 0.9811, 1: 0.9905}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _coefficient(simulateur: Simulateur, regime: str, naissance: tuple[int, int],
                 age: float, manquants: int) -> tuple[str, float]:
    """La date d'effet et le coefficient des points de ``regime`` d'un
    commerçant né le premier de ce mois, parti à ``age`` avec ``manquants``
    trimestres de moins que sa durée requise."""
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance[0], mois_naissance=naissance[1], jour_naissance=1,
        sexe="H", affiliation="commercant", age_debut=25, age_liquidation=age)
    jour = date_d_effet(carriere)
    periode = simulateur.catalogue[regime].a_la_date(min(jour, "2012-12-31"))
    return jour, liquider.abattement_points(
        simulateur.scenario_actuel, periode, carriere, 160 - manquants, 160, age,
        int(jour[:4]))


@pytest.mark.parametrize("manquants", sorted(ANNEXE_I_DU_NRCO))
def test_chaque_ligne_de_la_table_de_2009(simulateur, manquants):
    """Né en janvier 1950, parti à soixante ans le 1er janvier 2010, à vingt
    trimestres de ses soixante-cinq ans : la durée décide seule."""
    jour, coefficient = _coefficient(simulateur, "nric", (1950, 1), 60, manquants)
    assert jour == "2010-01-01"
    assert coefficient == pytest.approx(ANNEXE_I_DU_NRCO[manquants])


def test_le_plus_petit_des_deux_decomptes(simulateur):
    """À soixante-trois ans, huit trimestres de l'âge du taux plein : 0,9276,
    quoi qu'il manque de durée au-delà ; à la durée requise, aucune décote."""
    assert _coefficient(simulateur, "nric", (1947, 1), 63, 30)[1] == pytest.approx(0.9276)
    assert _coefficient(simulateur, "nric", (1947, 1), 63, 3)[1] == pytest.approx(0.9718)
    assert _coefficient(simulateur, "nric", (1947, 1), 63, 0)[1] == 1.0


@pytest.mark.parametrize("naissance, jour", [
    ((1944, 6), "2004-06-01"), ((1946, 1), "2006-01-01"), ((1949, 5), "2009-05-01"),
    ((1949, 6), "2009-06-01")])
def test_la_table_de_2009_vaut_aussi_avant_elle_faute_de_la_precedente(
        simulateur, naissance, jour):
    """Supposé : l'annexe I d'avant le 30 mai 2009 n'est pas trouvée, et la
    fiche le dit ; la table que l'arrêté « met à jour » en tient lieu."""
    assert _coefficient(simulateur, "nric", naissance, 60, 20) == (
        jour, pytest.approx(0.8362))


def test_la_fusion_de_2013_apporte_la_table_du_rci(simulateur):
    """Le règlement du RCI, annexe 2 : 12 % à douze trimestres manquants, 22 %
    à vingt ; il liquide depuis le 1er janvier 2013 les points repris du NRCO."""
    assert _coefficient(simulateur, "nric", (1950, 12), 62, 12) == (
        "2012-12-01", pytest.approx(0.8951))
    assert _coefficient(simulateur, "nric", (1951, 1), 62, 12) == (
        "2013-01-01", pytest.approx(0.88))


def test_la_table_des_artisans_ne_change_pas(simulateur):
    """L'annexe I du RCO, mise à jour le même jour (arrêté du 23 avril 2009,
    JORFARTI000020676129), est déjà celle du RCI : 22 % à vingt, 10 % à dix."""
    assert _coefficient(simulateur, "rco_artisans", (1950, 1), 60, 20)[1] == pytest.approx(0.78)
    assert _coefficient(simulateur, "rco_artisans", (1950, 1), 60, 10)[1] == pytest.approx(0.90)


#: L'annexe I de la circulaire Cancava n° 1691 du 22 janvier 1979 : l'abattement
#: des points du RCO à la date d'effet de la pension, « 1er jour du trimestre
#: suivant 60 ans » (vingt trimestres avant soixante-cinq ans) et les suivants.
ANNEXE_I_DU_RCO_DE_1979 = {
    20: 22.0, 19: 20.75, 18: 19.5, 17: 18.25, 16: 17.0, 15: 15.75, 14: 14.5,
    13: 13.25, 12: 12.0, 11: 11.0, 10: 10.0, 9: 9.0, 8: 8.0, 7: 7.0, 6: 6.0,
    5: 5.0, 4: 4.0, 3: 3.0, 2: 2.0, 1: 1.0, 0: 0.0}


def _artisan(simulateur: Simulateur, naissance: tuple[int, int], age: float,
             manquants: int) -> tuple[str, float]:
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance[0], mois_naissance=naissance[1], jour_naissance=1,
        sexe="H", affiliation="artisan", age_debut=25, age_liquidation=age)
    jour = date_d_effet(carriere)
    periode = simulateur.catalogue["rco_artisans"].a_la_date(jour)
    return jour, liquider.abattement_points(
        simulateur.scenario_actuel, periode, carriere, 150 - manquants, 150, age,
        int(jour[:4]))


@pytest.mark.parametrize("anticipation", sorted(ANNEXE_I_DU_RCO_DE_1979))
def test_la_table_des_artisans_de_1979_est_celle_de_l_age(simulateur, anticipation):
    """Né en juillet 1919, parti avant ses soixante-cinq ans : l'âge décide seul,
    même à qui a toute sa durée (circulaire Cancava n° 1691, I, 1°)."""
    attendu = 1 - ANNEXE_I_DU_RCO_DE_1979[anticipation] / 100
    age = 65 - anticipation / 4
    for manquants in (0, 3, 40):
        assert _artisan(simulateur, (1919, 7), age, manquants)[1] == pytest.approx(attendu)


def test_la_duree_exonere_les_artisans_depuis_le_1er_juillet_1984(simulateur):
    """« Depuis le 1er juillet 1984, il peut être également ouvert à taux plein
    dès l'âge de 60 ans : si l'assuré justifie de la durée d'assurance requise »
    (note de l'UPA au COR, 23 janvier 2001) ; la durée qui manque lit la même
    table que l'âge, le plus petit nombre retenu."""
    assert _artisan(simulateur, (1924, 6), 60, 0) == ("1984-06-01", pytest.approx(0.78))
    assert _artisan(simulateur, (1924, 7), 60, 0) == ("1984-07-01", 1.0)
    assert _artisan(simulateur, (1924, 7), 60, 7) == ("1984-07-01", pytest.approx(0.93))
    assert _artisan(simulateur, (1924, 7), 60, 40) == ("1984-07-01", pytest.approx(0.78))


@pytest.mark.parametrize("naissance", [(1930, 1), (1940, 1), (1947, 12), (1949, 1)])
@pytest.mark.parametrize("manquants, attendu", [(20, 0.78), (12, 0.88), (7, 0.93)])
def test_les_artisans_ont_la_meme_table_jusqu_en_mai_2009(
        simulateur, naissance, manquants, attendu):
    """Le modèle leur retirait jusqu'en 2007 la décote du régime de base, moitié
    de la pension à vingt trimestres pour les nés avant 1944. Les 12,25 % à sept
    trimestres de la circulaire RSI n° 2008/059 sont ceux du « régime en
    points », les points de base d'avant 1973 (circulaire Cancava n° 2004/15)."""
    assert _artisan(simulateur, naissance, 60, manquants)[1] == pytest.approx(attendu)


def _formules_de_l_artisan(**reponses) -> dict[str, str]:
    requete = {"sexe": "H", "statut": "artisan", "debut": "35", "liquidation": "60",
               "salaire": "1", **reponses}
    resultats, echecs = pont.scenario_actuel([{"cle": "artisan", "requete": requete}])
    assert echecs == {}
    return {p["regime"]: p["detail"].replace(",", ".")
            for p in resultats["artisan"]["actuel"]["pensions_par_regime"]}


@pytest.mark.parametrize("naissance", ["1920-01", "1930-01"])
def test_l_artisan_inapte_n_a_pas_d_abattement(naissance):
    """« Cette retraite est versée à partir de 60 ans, sans abattement pour les
    personnes reconnues inaptes au travail » (circulaire n° 1691, I, 1°) ; le
    même artisan, valide, part à 78 % de ses points."""
    assert "0.78" in _formules_de_l_artisan(naissance=naissance)["rco_artisans"]
    assert "0.78" not in _formules_de_l_artisan(
        naissance=naissance, inaptitude="oui")["rco_artisans"]


def test_l_ancien_invalide_n_a_pas_d_abattement():
    """« […] reconnues inaptes au travail (anciens invalides entre autres) » :
    la pension d'invalidité devient pension pour inaptitude à soixante ans
    (circulaire n° 1691, I, 1°)."""
    for naissance in ("1922-01", "1923-06", "1930-01"):
        assert "0.78" not in _formules_de_l_artisan(
            naissance=naissance, invalidite="55")["rco_artisans"]


@pytest.mark.parametrize("naissance, jour", [
    ((1923, 6), "1983-06-01"), ((1945, 1), "2005-01-01"), ((1948, 1), "2008-01-01")])
def test_la_mere_ouvriere_garde_l_abattement_des_artisans(simulateur, naissance, jour):
    """Le taux plein que le régime général donne à la mère de famille ouvrière
    n'est pas dans les exemptions du RCO : inaptes, anciens déportés ou internés,
    anciens combattants et prisonniers (circulaire n° 1691 ; note de l'UPA de
    2001), non plus que dans la base artisanale."""
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance[0], mois_naissance=naissance[1], jour_naissance=1,
        sexe="F", affiliation="artisan", age_debut=25, age_liquidation=60)
    assert date_d_effet(carriere) == jour
    periode = simulateur.catalogue["rco_artisans"].a_la_date(jour)
    for categorie, attendu in (("taux_plein_meres_de_famille_ouvrieres", 0.78),
                               ("taux_plein_anciens_deportes_internes", 1.0)):
        assert liquider.abattement_points(
            simulateur.scenario_actuel, periode, carriere, 100, 150, 60, int(jour[:4]),
            categorie=categorie) == pytest.approx(attendu)


def test_un_commercant_parti_en_2010_le_lit_dans_sa_formule():
    """De bout en bout : né en janvier 1950, commerçant depuis 1985, parti à
    soixante ans ; il lui manque plus de vingt trimestres de durée, et vingt
    d'âge."""
    cas = {"cle": "commercant", "requete": {
        "naissance": "1950-01", "sexe": "H", "statut": "commercant", "debut": "35",
        "liquidation": "60", "salaire": "1"}}
    resultats, echecs = pont.scenario_actuel([cas])
    assert echecs == {}
    detail = {p["regime"]: p["detail"]
              for p in resultats["commercant"]["actuel"]["pensions_par_regime"]}
    assert "0.8362" in detail["nric"].replace(",", "."), detail["nric"]
