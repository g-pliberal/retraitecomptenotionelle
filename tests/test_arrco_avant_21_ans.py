"""L'Arrco n'affilie le non-cadre qu'à 21 ans, jusqu'à la fin de 1973.

Les valeurs attendues viennent des textes, non du moteur :
- l'accord du 8 décembre 1961 vise « le personnel ouvrier et mensuel, âgé de
  vingt et un ans et d'au plus de soixante-cinq ans » (annexe I, art. 4,
  Journal officiel du 31 mars 1962, p. 3421-3423,
  data/reference/textes/apportes/accord_1961_12_08_arrco.md) : ni cotisation
  ni points avant le 21e anniversaire, les mois depuis lui dans son année ;
- l'avenant n° 7 du 23 novembre 1973 récrit l'article 4 : « Sont visés [...],
  dès la naissance du contrat de travail », et « prend effet au 1er janvier
  1974 » (article 2 de l'avenant ; Journal officiel du 29 décembre 1974,
  p. 13223, lu au fac-similé) : plus de seuil d'âge depuis 1974.
Le Calédonien, dont l'Arrco ne valide les années de 1962 à 1994 que comme
services passés depuis 1995, et le cadre, affilié en 1974, ne bougent pas.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import PartCotisation

import facade
from facade import ConstructeurCompte, Simulateur
from facade import releve as _releve

NON_CADRES = ("salarie_prive_non_cadre", "salarie_prive_non_cadre_generalise_en_1973")


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(simulateur, affiliation, naissance, mois, niveau=2.0):
    """Salarié dès 16 ans, au double du salaire moyen (la tranche 2 cotise)."""
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=affiliation, mois_naissance=mois,
        age_debut=16, age_liquidation=65, niveau_salaire=niveau, profil_carriere="plat")


def _points(simulateur, carriere):
    droits = _releve.construire(simulateur.scenario_actuel, carriere).droits
    return {(code, annee): valeur for code, annee, valeur, _ in droits.points}


def _cotisations(simulateur, carriere, annee):
    compte = ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=PartCotisation.TOTALE))
    return dict(compte.cotisation_annuelle(carriere, annee).par_regime)


def test_avant_21_ans_ni_cotisation_ni_points_de_1962_a_1965(simulateur):
    """Né en juillet 1945, salarié dès 1961 : rien à l'Arrco de 1962 à 1965,
    pour la tranche 1 comme pour la tranche 2."""
    carriere = _carriere(simulateur, "salarie_prive_non_cadre", 1945, 7)
    points = _points(simulateur, carriere)
    for annee in (1962, 1963, 1964, 1965):
        cotisations = _cotisations(simulateur, carriere, annee)
        for code in ("arrco", "arrco_tranche_2"):
            assert points.get((code, annee), 0.0) == 0.0, (code, annee)
            assert cotisations.get(code, 0.0) == 0.0, (code, annee)


def test_l_annee_des_21_ans_compte_les_mois_depuis_l_anniversaire(simulateur):
    """Né en juillet 1945 : de juillet à décembre 1966, six mois sur douze de
    ce que donne l'année au même salaire né en janvier, déjà affilié."""
    juillet = _carriere(simulateur, "salarie_prive_non_cadre", 1945, 7)
    janvier = _carriere(simulateur, "salarie_prive_non_cadre", 1945, 1)
    points_juillet, points_janvier = _points(simulateur, juillet), _points(simulateur, janvier)
    for code in ("arrco", "arrco_tranche_2"):
        assert points_janvier[(code, 1966)] > 0.0
        assert points_juillet[(code, 1966)] == pytest.approx(
            6 / 12 * points_janvier[(code, 1966)], rel=1e-6)
        assert points_juillet[(code, 1967)] == pytest.approx(
            points_janvier[(code, 1967)], rel=1e-6)
    assert _cotisations(simulateur, juillet, 1966)["arrco"] == pytest.approx(
        6 / 12 * _cotisations(simulateur, janvier, 1966)["arrco"], rel=1e-6)


def test_depuis_1974_l_affiliation_part_du_contrat_de_travail(simulateur):
    """Né en juillet 1955, salarié dès 1971 : rien de 1971 à 1973, l'année
    1974 entière à 18 ans (avenant n° 7, effet au 1er janvier 1974)."""
    carriere = _carriere(simulateur, "salarie_prive_non_cadre", 1955, 7)
    points = _points(simulateur, carriere)
    for annee in (1971, 1972, 1973):
        assert points.get(("arrco", annee), 0.0) == 0.0, annee
        assert _cotisations(simulateur, carriere, annee).get("arrco", 0.0) == 0.0, annee
    assert points[("arrco", 1974)] > 0.0
    assert _cotisations(simulateur, carriere, 1974)["arrco"] > 0.0
    assert points[("arrco", 1974)] == pytest.approx(points[("arrco", 1975)], rel=0.2)


def test_les_services_passes_du_secteur_generalise_en_1973_gardent_l_age(simulateur):
    """Ses années de 1962 à 1972 valent celles d'une année cotisée, âge
    compris (`age_du_regime`) : rien avant 21 ans."""
    carriere = _carriere(simulateur, "salarie_prive_non_cadre_generalise_en_1973", 1945, 7)
    points = _points(simulateur, carriere)
    for annee in (1962, 1965):
        assert points.get(("arrco", annee), 0.0) == 0.0, annee
    assert points[("arrco", 1967)] > 0.0


@pytest.mark.parametrize("statut", ("salarie_nouvelle_caledonie", "salarie_prive_cadre"))
def test_le_caledonien_et_le_cadre_ne_bougent_pas(simulateur, statut):
    """Leurs années de 1962 à 1973 sont des services passés, validés par la
    règle générale « entre 16 et 65 ans » (accord consolidé de 2018,
    annexe A, art. 21, § 2), sans la borne d'affiliation."""
    carriere = _carriere(simulateur, statut, 1945, 7)
    points = _points(simulateur, carriere)
    assert points.get(("arrco", 1963), 0.0) > 0.0


# LA BORNE DE 65 ANS. L'annexe I, art. 4, vise le personnel « âgé d'au moins
# vingt et un ans et d'au plus soixante-cinq ans », texte que l'avenant n° 3
# du 25 mai 1967 reprend (effet au 1er janvier 1967 ; JO du 26 mars 1968,
# p. 3129, lu au fac-similé). L'âge se comptant en continu, « d'au plus
# 65 ans » s'arrête au 65e anniversaire, l'âge normal de la liquidation ; la
# lecture de la veille du 66e, possible, est soumise au propriétaire. Depuis
# le 1er janvier 1974, l'arrêté d'extension de l'avenant n° 7 en exclut « et
# jusqu'à soixante-cinq ans au plus » (JO du 29 décembre 1974, p. 13222) : la
# borne n'est plus obligatoire.

def _salarie_tardif(simulateur, naissance, mois, affiliation="salarie_prive_non_cadre"):
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=affiliation,
        mois_naissance=mois, age_debut=20, age_liquidation=70, niveau_salaire=2.0,
        profil_carriere="plat")


def test_passe_65_ans_ni_cotisation_ni_points_jusqu_en_1973(simulateur):
    """Né en juillet 1906 : 65 ans en juillet 1971. L'année 1971 compte les
    six mois d'avant l'anniversaire, rien en 1972 et 1973, pour les deux
    tranches ; né en juillet 1907, il a 64 ans en 1971 et l'année entière."""
    tardif = _salarie_tardif(simulateur, 1906, 7)
    cadet = _salarie_tardif(simulateur, 1907, 7)
    points, points_cadet = _points(simulateur, tardif), _points(simulateur, cadet)
    for code in ("arrco", "arrco_tranche_2"):
        assert points_cadet[(code, 1971)] > 0.0
        assert points[(code, 1970)] == pytest.approx(points_cadet[(code, 1970)], rel=1e-6)
        assert points[(code, 1971)] == pytest.approx(
            6 / 12 * points_cadet[(code, 1971)], rel=1e-6)
        assert _cotisations(simulateur, tardif, 1971)[code] == pytest.approx(
            6 / 12 * _cotisations(simulateur, cadet, 1971)[code], rel=1e-6)
        for annee in (1972, 1973):
            assert points.get((code, annee), 0.0) == 0.0, (code, annee)
            assert _cotisations(simulateur, tardif, annee).get(code, 0.0) == 0.0, (code, annee)


def test_ne_en_janvier_rien_l_annee_des_65_ans(simulateur):
    """Né en janvier 1906 : 65 ans au 1er janvier 1971, rien cette année-là."""
    points = _points(simulateur, _salarie_tardif(simulateur, 1906, 1))
    assert points[("arrco", 1970)] > 0.0
    assert points.get(("arrco", 1971), 0.0) == 0.0


def test_le_secteur_generalise_en_1973_garde_la_borne(simulateur):
    """Ses années de 1962 à 1972 valent des années cotisées, âge compris."""
    points = _points(simulateur, _salarie_tardif(
        simulateur, 1906, 7, "salarie_prive_non_cadre_generalise_en_1973"))
    assert points[("arrco", 1970)] > 0.0
    assert points.get(("arrco", 1972), 0.0) == 0.0


def test_depuis_1974_plus_de_borne_haute(simulateur):
    """Le même, encore salarié à 67 ans en 1974 : l'année entière."""
    tardif = _points(simulateur, _salarie_tardif(simulateur, 1906, 7))
    cadet = _points(simulateur, _salarie_tardif(simulateur, 1907, 7))
    assert tardif[("arrco", 1974)] > 0.0
    assert tardif[("arrco", 1974)] == pytest.approx(cadet[("arrco", 1974)], rel=1e-6)
