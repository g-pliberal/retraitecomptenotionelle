"""Les services passés de l'outre-mer : les années d'avant la généralisation
de l'Arrco, que l'institution valide sans cotisation — en Nouvelle-Calédonie
avant 1995, à Saint-Pierre-et-Miquelon avant 1988. Le scénario 1 en sert les
points à une pension prise depuis ; le compte notionnel n'en porte rien. La
règle est dans `legislation/affiliations.yaml` (`services_passes`), la fiche
dans `regles/services_passes_outre_mer.yaml` ; les témoins
`chomage_et_services_passes_caledoniens` et `chomage_saint_pierre_et_miquelon`
confrontent les deux moteurs."""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import PartCotisation

import facade
from facade import ConstructeurCompte, Simulateur
from facade import releve as _releve

CALEDONIEN = "salarie_nouvelle_caledonie"
SAINT_PIERRAIS = "salarie_saint_pierre_et_miquelon"


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(simulateur, affiliation, naissance, age_debut=21):
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="F", affiliation=affiliation, mois_naissance=1,
        age_debut=age_debut, age_liquidation=64, niveau_salaire=1.0, profil_carriere="plat")


def _points(simulateur, carriere) -> dict[tuple[str, int], float]:
    droits = _releve.construire(simulateur.scenario_actuel, carriere).droits
    return {(code, annee): points for code, annee, points, _ in droits.points}


def test_les_services_passes_se_lisent(simulateur):
    """Ce que les périodes des deux statuts disent, année par année."""
    affiliations = simulateur.affiliations
    assert affiliations.services_passes(CALEDONIEN, 1959) == (frozenset({"unirs"}), 1995)
    assert affiliations.services_passes(CALEDONIEN, 1994) == (
        frozenset({"arrco", "arrco_tranche_2"}), 1995)
    assert affiliations.services_passes(CALEDONIEN, 1995) == (frozenset(), 0)
    assert affiliations.services_passes(SAINT_PIERRAIS, 1987) == (
        frozenset({"arrco", "arrco_tranche_2"}), 1988)
    assert affiliations.services_passes(SAINT_PIERRAIS, 1988) == (frozenset(), 0)
    assert affiliations.services_passes("salarie_prive_non_cadre", 1980) == (frozenset(), 0)


def test_un_service_passe_precede_la_generalisation(simulateur):
    """Un service passé est un régime de sa période, et sa période finit avant
    l'année d'où une pension le sert : sans quoi une année serait à la fois
    cotisée et validée sans cotisation. Trois périodes d'outre-mer, les
    deux d'avant 1979 des statuts des cultes (fiche
    ``cultes_fractions_de_pension``), et les cinq d'avant 1958 des statuts
    du non-cadre, les deux des chemins de fer secondaires et le maître de
    l'échelle des instituteurs compris (fiche ``services_passes_unirs``), et
    les trois d'avant 1973 du non-cadre d'un secteur sans complémentaire (fiche
    ``services_passes_generalisation_1973``), et les deux d'avant 1974 des
    statuts du cadre du privé (fiche ``services_passes_cadres_1974``) : le
    maître du privé, cadre, cotise à l'Arrco dès 1961."""
    affiliations = simulateur.affiliations
    vus = 0
    for statut in affiliations.codes:
        for periode in affiliations.periodes(statut):
            regle = periode.get("services_passes")
            if not regle:
                continue
            vus += 1
            assert set(regle["regimes"]) <= set(periode["regimes"]), (statut, periode)
            assert periode["fin"] is not None, (statut, periode)
            assert periode["fin"] < int(regle["pension_depuis"]), (statut, periode)
    assert vus == 15


def test_le_compte_ne_porte_pas_les_services_passes(simulateur):
    """Personne n'a cotisé à l'Arrco calédonien avant 1995, ni à celui de
    Saint-Pierre-et-Miquelon en 1987 : le compte notionnel n'en porte que la
    caisse locale ; il porte l'Arrco dès la généralisation."""
    constructeur = ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=PartCotisation.TOTALE))
    caledonienne = _carriere(simulateur, CALEDONIEN, 1935)
    assert constructeur.cotisation_annuelle(caledonienne, 1959).regimes == (
        "cafat_nouvelle_caledonie",)
    assert constructeur.cotisation_annuelle(caledonienne, 1990).regimes == (
        "cafat_nouvelle_caledonie",)
    assert "arrco" in constructeur.cotisation_annuelle(caledonienne, 1995).regimes
    saint_pierraise = _carriere(simulateur, SAINT_PIERRAIS, 1960)
    assert constructeur.cotisation_annuelle(saint_pierraise, 1987).regimes == (
        "cps_saint_pierre_et_miquelon",)
    assert "arrco" in constructeur.cotisation_annuelle(saint_pierraise, 1988).regimes


def test_les_services_passes_valent_une_annee_cotisee(simulateur):
    """À une pension prise depuis 1995, l'année calédonienne de 1980 vaut les
    points de la même année cotisée en métropole au taux obligatoire, celui de
    l'adhésion de 1995 (accord du 29 août 1994), et 1958 ceux de l'UNIRS ; leurs
    points sont estimés. L'agricole dit le taux obligatoire de l'Arrco : le
    privé cotise au taux de son entreprise (`taux_des_entreprises_agirc_arrco`)."""
    caledonienne = _points(simulateur, _carriere(simulateur, CALEDONIEN, 1937))
    metropole = _points(simulateur, _carriere(simulateur, "salarie_prive_non_cadre", 1937))
    agricole = _points(simulateur, _carriere(simulateur, "salarie_agricole", 1937))
    assert caledonienne[("arrco", 1980)] == pytest.approx(agricole[("arrco", 1980)])
    assert caledonienne[("arrco", 1980)] < metropole[("arrco", 1980)]
    assert caledonienne[("unirs", 1958)] == pytest.approx(metropole[("unirs", 1958)])
    resultat = simulateur.scenario_actuel.calculer(_carriere(simulateur, CALEDONIEN, 1937))
    arrco = {p.regime: p for p in resultat.pensions_par_regime}["arrco"]
    assert arrco.fiabilite.name == "ESTIMEE"


def test_avant_21_ans_le_service_passe_caledonien_vaut_les_trois_quarts(simulateur):
    """L'Arrco valide « 75 % des bases » avant 21 ans (circulaire n° 98-15, GERESO
    B60.2) : au même salaire, l'année 1960 de celle qui a 18 ans vaut les trois
    quarts de l'année de celle qui en a 23."""
    jeune = _points(simulateur, _carriere(simulateur, CALEDONIEN, 1942, age_debut=16))
    adulte = _points(simulateur, _carriere(simulateur, CALEDONIEN, 1937))
    assert jeune[("unirs", 1960)] == pytest.approx(0.75 * adulte[("unirs", 1960)])
    assert jeune[("arrco", 1963)] == pytest.approx(adulte[("arrco", 1963)])


def test_une_pension_d_avant_la_generalisation_n_a_pas_d_arrco(simulateur):
    """Une pension calédonienne prise en 1989 est servie sous le droit de
    1989 : la CAFAT seule, sans l'Arrco que le modèle lui prêtait depuis
    1961. Prise en 1999, elle a ses services passés."""
    avant = simulateur.scenario_actuel.calculer(_carriere(simulateur, CALEDONIEN, 1925))
    assert {p.regime for p in avant.pensions_par_regime if p.montant > 0} == {
        "cafat_nouvelle_caledonie"}
    apres = simulateur.scenario_actuel.calculer(_carriere(simulateur, CALEDONIEN, 1935))
    assert {"arrco", "unirs"} <= {p.regime for p in apres.pensions_par_regime if p.montant > 0}
