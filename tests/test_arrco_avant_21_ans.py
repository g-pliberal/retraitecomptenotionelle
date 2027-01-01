"""L'Arrco n'affilie le non-cadre qu'à 21 ans, jusqu'à la fin de 1973, et valide
ensuite ses services d'avant aux trois quarts.

Les valeurs attendues viennent des textes, non du moteur :
- l'accord du 8 décembre 1961 vise « le personnel ouvrier et mensuel, âgé de
  vingt et un ans et d'au plus de soixante-cinq ans » (annexe I, art. 4,
  Journal officiel du 31 mars 1962, p. 3421-3423,
  data/reference/textes/apportes/accord_1961_12_08_arrco.md) : aucune
  cotisation avant le 21e anniversaire, les mois depuis lui dans son année ;
- « Les services passés effectués entre 16 et 65 ans, avant que l'affiliation
  soit obligatoire, sont validables » (annexe A, art. 21, § 2), et « les droits
  attribués pour les services passés accomplis avant 21 ans sont d'un montant
  égal à 75 % » (lettre circulaire Arrco n° 98-15 du 11 mai 1998 ; GERESO,
  fiche B60.2) ;
- l'avenant n° 7 du 23 novembre 1973 récrit l'article 4 : « Sont visés [...],
  dès la naissance du contrat de travail », et « prend effet au 1er janvier
  1974 » (article 2 de l'avenant ; Journal officiel du 29 décembre 1974,
  p. 13223, lu au fac-similé) : plus de seuil d'âge depuis 1974.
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


def _carriere(simulateur, affiliation, naissance, mois, niveau=2.0, age_debut=16):
    """Salarié dès 16 ans, au double du salaire moyen (la tranche 2 cotise)."""
    return simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=affiliation, mois_naissance=mois,
        age_debut=age_debut, age_liquidation=65, niveau_salaire=niveau, profil_carriere="plat")


def _points(simulateur, carriere):
    droits = _releve.construire(simulateur.scenario_actuel, carriere).droits
    return {(code, annee): valeur for code, annee, valeur, _ in droits.points}


def _cotisations(simulateur, carriere, annee):
    compte = ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=PartCotisation.TOTALE))
    return dict(compte.cotisation_annuelle(carriere, annee).par_regime)


def _aine(simulateur, affiliation="salarie_prive_non_cadre"):
    """Le même salaire chaque année, et 21 ans dès janvier 1962."""
    return _points(simulateur, _carriere(simulateur, affiliation, 1941, 1))


@pytest.mark.parametrize("statut", NON_CADRES)
def test_avant_21_ans_trois_quarts_des_points_sans_cotisation(simulateur, statut):
    """Né en juillet 1945, salarié dès 1961 : de 1962 à 1965, pour la tranche 1
    comme pour la tranche 2, les trois quarts des points de l'aîné, qui gagne
    autant et a déjà 21 ans, et rien au compte."""
    carriere = _carriere(simulateur, statut, 1945, 7)
    points, entiers = _points(simulateur, carriere), _aine(simulateur)
    for annee in (1962, 1963, 1964, 1965):
        cotisations = _cotisations(simulateur, carriere, annee)
        for code in ("arrco", "arrco_tranche_2"):
            assert points[code, annee] == pytest.approx(
                0.75 * entiers[code, annee], rel=1e-6), (code, annee)
            assert cotisations.get(code, 0.0) == 0.0, (code, annee)


def test_l_annee_des_21_ans_compte_les_mois_depuis_l_anniversaire(simulateur):
    """Né en juillet 1945 : en 1966, six mois cotisés, et six validés aux trois
    quarts ; l'année entière depuis 1967."""
    carriere = _carriere(simulateur, "salarie_prive_non_cadre", 1945, 7)
    points, entiers = _points(simulateur, carriere), _aine(simulateur)
    for code in ("arrco", "arrco_tranche_2"):
        assert points[code, 1966] == pytest.approx(
            (6 * 0.75 + 6) / 12 * entiers[code, 1966], rel=1e-6)
        assert points[code, 1967] == pytest.approx(entiers[code, 1967], rel=1e-6)
    aine = _carriere(simulateur, "salarie_prive_non_cadre", 1941, 1)
    assert _cotisations(simulateur, carriere, 1966)["arrco"] == pytest.approx(
        6 / 12 * _cotisations(simulateur, aine, 1966)["arrco"], rel=1e-6)


def test_depuis_1974_l_affiliation_part_du_contrat_de_travail(simulateur):
    """Né en juillet 1955, salarié dès 1971 : les trois quarts en 1972 et 1973,
    sans cotisation, l'année 1974 entière et cotisée à 18 ans (avenant n° 7,
    effet au 1er janvier 1974)."""
    carriere = _carriere(simulateur, "salarie_prive_non_cadre", 1955, 7)
    points, entiers = _points(simulateur, carriere), _aine(simulateur)
    for annee in (1972, 1973):
        assert points["arrco", annee] == pytest.approx(
            0.75 * entiers["arrco", annee], rel=1e-6), annee
        assert _cotisations(simulateur, carriere, annee).get("arrco", 0.0) == 0.0, annee
    assert points["arrco", 1974] == pytest.approx(entiers["arrco", 1974], rel=1e-6)
    assert _cotisations(simulateur, carriere, 1974)["arrco"] > 0.0


def test_rien_avant_16_ans(simulateur):
    """« Le règlement intérieur de certaines institutions permet la validation des
    services effectués avant l'âge de 16 ans. [...] Ces dispositions ne sont plus
    applicables depuis le 1er janvier 1999 » (lettre circulaire Arrco n° 97-50 ;
    GERESO, fiche B60.1). Né en janvier 1949, salarié dès 14 ans, en 1963."""
    points, entiers = (_points(simulateur, _carriere(
        simulateur, "salarie_prive_non_cadre", 1949, 1, age_debut=14)), _aine(simulateur))
    assert points.get(("arrco", 1964), 0.0) == 0.0
    assert points["arrco", 1965] == pytest.approx(0.75 * entiers["arrco", 1965], rel=1e-6)


@pytest.mark.parametrize("statut", ("salarie_nouvelle_caledonie", "salarie_prive_cadre"))
def test_les_services_passes_du_caledonien_et_du_cadre_aussi(simulateur, statut):
    """Leurs années de 1962 à 1973 sont des services passés (annexe A, art. 21,
    § 2) : aux trois quarts avant 21 ans, comme les autres (guide réglementaire
    Agirc-Arrco, VII.1.2.2.3, 1, pour le Calédonien), entiers depuis."""
    points = _points(simulateur, _carriere(simulateur, statut, 1945, 7))
    entiers = _aine(simulateur, statut)
    assert points["arrco", 1963] == pytest.approx(0.75 * entiers["arrco", 1963], rel=1e-6)
    assert points["arrco", 1967] == pytest.approx(entiers["arrco", 1967], rel=1e-6)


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
