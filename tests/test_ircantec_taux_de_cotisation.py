"""L'assiette et les taux de cotisation de l'Ircantec, tels que le décret les
fixe et que la caisse les appelle.

L'article 7 du décret n° 70-1277 du 23 décembre 1970 limite l'assiette à un
nombre de plafonds de la sécurité sociale, et fixe les taux théoriques, agent
et employeur, sous le plafond (tranche A) et au-dessus (tranche B) ;
l'article 9 bis de l'arrêté du 30 décembre 1970 fixe le taux d'appel, qui les
majore sans ouvrir de points. La fiche du régime,
`data/reference/regimes/ircantec.yaml`, porte les taux APPELÉS, part de
l'agent comprise : ce sont eux que le moteur prélève.
"""

from __future__ import annotations

import pytest

from facade import Carriere, Simulateur, acquerir, compter, coordonner
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees import CatalogueRegimes
from retraite_notionnelle.noyau import carte
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

FRANC = 6.55957          # nouveaux francs par euro


@pytest.fixture(scope="module")
def catalogue() -> CatalogueRegimes:
    return CatalogueRegimes(RACINE_DONNEES)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _points_de_l_annee(simulateur, annee: int, salaire: float) -> float:
    """Les points Ircantec, ses deux tranches ensemble, d'un contractuel payé
    `salaire` euros cette seule année."""
    carriere = Carriere(annee_naissance=1950, mois_naissance=1, jour_naissance=15, sexe="H",
                        age_liquidation=65.0,
                        lignes=[AnneeCarriere(annee=annee, revenu=salaire,
                                              affiliation="contractuel_public")])
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    return sum(points for regime, _, points, _ in droits.points if regime == "ircantec")


@pytest.mark.parametrize("annee, plafond, salaire_de_reference, limite", [
    # Plafond : 11 340 F puis 11 620 F par mois (décret n° 90-1240). Salaire de
    # référence : 13,82 F (arrêté du 31 janvier 1992, article 1er).
    pytest.param(1991, (11_340 + 11_620) * 6 / FRANC, 13.82 / FRANC, 4.75, id="1991"),
    # 11 870 F puis 12 150 F par mois (décret n° 91-1374) ; 14,25 F (arrêté du
    # 14 janvier 1993, article 1er).
    pytest.param(1992, (11_870 + 12_150) * 6 / FRANC, 14.25 / FRANC, 8.0, id="1992"),
    # 33 276 € (arrêté du 30 octobre 2007) ; 2,896 € (Caisse des dépôts). Le
    # décret n° 2008-996, en vigueur le 25 septembre, récrit l'article sans
    # changer la limite.
    pytest.param(2008, 33_276, 2.896, 8.0, id="2008"),
])
def test_l_assiette_est_limitee_a_4_75_plafonds_puis_a_huit_depuis_1992(
        simulateur, annee, plafond, salaire_de_reference, limite):
    """Décret n° 70-1277, article 7, paragraphe 1, dans sa rédaction du décret
    n° 91-1375 du 30 décembre 1991, article 1er (LEGIARTI000006368125, puis
    LEGIARTI000006368126 jusqu'au 25 septembre 2008) : « L'assiette de
    cotisation ainsi déterminée est toutefois limitée à 4,75 fois le plafond
    fixé pour les cotisations de retraite du régime général des assurances
    sociales. A compter du 1er janvier 1992, cette limite est portée à huit
    fois ce plafond. » Les taux, « à compter du 1er janvier 1989 » : 1,80 % et
    2,70 % jusqu'au plafond, 4,76 % et 9,24 % au-dessus.

    Un contractuel payé dix plafonds dépasse les deux limites : ses points
    sont 4,5 % d'un plafond et 14 % de ce que la limite en laisse au-dessus,
    divisés par le salaire de référence de l'année — 5 682 en 1991, 10 367 en
    1992. Le modèle gardait 4,75 plafonds jusqu'en 2008, ayant pris le décret
    de 2008, qui récrit l'article entier, pour celui qui relève la limite.
    """
    attendus = (0.045 + 0.14 * (limite - 1)) * plafond / salaire_de_reference
    assert _points_de_l_annee(simulateur, annee, 10 * plafond) == pytest.approx(
        attendus, rel=2e-3)


def test_les_taux_appeles_de_1992_vont_jusqu_a_huit_plafonds(catalogue):
    """Arrêté du 30 décembre 1991 (JORFTEXT000000685421, Journal officiel du
    3 janvier 1992), qui appelle les cotisations « à compter du 01-01-1992 » :
    2,25 % et 3,38 % jusqu'au plafond, 5,95 % et 11,55 % sur la « tranche de
    rémunération comprise entre le plafond visé ci-dessus et huit fois ledit
    plafond »."""
    tranches = {periode.bornes_assiette_en_pass(): periode
                for periode in catalogue["ircantec"].de_l_annee(1992)}
    assert set(tranches) == {(0.0, 1.0), (1.0, 8.0)}
    for bornes, agent, employeur in (((0.0, 1.0), 2.25, 3.38), ((1.0, 8.0), 5.95, 11.55)):
        periode = tranches[bornes]
        assert periode.taux_cotisation_retraite * 100 == pytest.approx(agent + employeur)
        assert periode.taux_cotisation_retraite * periode.part_salariale * 100 == (
            pytest.approx(agent, abs=0.006))


def test_chaque_version_de_la_limite_de_l_assiette_est_portee_par_le_modele(catalogue):
    """La fiche `ircantec_limite_de_l_assiette` et la fiche du régime disent la
    même limite, chaque année de 1971 à 2040 : la borne haute de l'unique
    période au-dessus du plafond."""
    lues = {}
    for version in carte.fiches()["ircantec_limite_de_l_assiette"]["versions"]:
        limite = (version["contenu"].get("parametres") or {}).get("limite_en_plafonds")
        debut, fin = version["bornes"]["revenu.annee"]
        for annee in range(max(debut.year, 1971) if debut else 1971,
                           fin.year if fin else 2041):
            hautes = [p.bornes_assiette_en_pass()[1]
                      for p in catalogue["ircantec"].de_l_annee(annee)
                      if p.bornes_assiette_en_pass()[0] > 0]
            assert hautes == [limite], (version["id"], annee)
            lues[annee] = limite
    assert set(lues) == set(range(1971, 2041))
    assert (lues[1991], lues[1992]) == (4.75, 8)


def test_les_taux_ircantec_du_decret_du_5_octobre_2026(catalogue):
    """Décret n° 2026-926 du 5 octobre 2026, article 1er, qui réécrit le IV de
    l'article 7 du décret n° 70-1277 : taux théoriques, agent et employeur, de
    2,24 % et 3,36 % sous le plafond « pour la période antérieure au
    31 décembre 2027 », 2,30 % et 3,45 % en 2028, 2,36 % et 3,54 % à compter de
    2029 ; au-dessus, 5,56 % et 10,04 %, 5,86 % et 10,09 %, 6,16 % et 10,14 %
    (JORFARTI000054953274). Le taux d'appel vaut 127 % depuis le 1er janvier
    2026 (arrêté du 30 décembre 1970, article 9 bis, LEGIARTI000053281114) ;
    les taux appelés, arrondis au centième, sont ceux que les centres de
    gestion publient : 2,84 + 4,27, puis 2,92 + 4,38, puis 3 + 4,50 sous le
    plafond ; 7,06 + 12,75, puis 7,44 + 12,81, puis 7,82 + 12,88 au-dessus.
    La fiche portait 7,11 % et 19,81 % « de 2026 à aujourd'hui », sans fin."""

    def periode(annee, assiette):
        trouvees = [p for p in catalogue["ircantec"].de_l_annee(annee)
                    if p.assiette == assiette]
        assert len(trouvees) == 1, (annee, assiette, trouvees)
        return trouvees[0]

    attendus = {
        (2026, "tranche_1"): (0.0711, 2.84), (2027, "tranche_1"): (0.0711, 2.84),
        (2028, "tranche_1"): (0.0730, 2.92), (2029, "tranche_1"): (0.0750, 3.00),
        (2050, "tranche_1"): (0.0750, 3.00),
        (2026, "tranche_2"): (0.1981, 7.06), (2027, "tranche_2"): (0.1981, 7.06),
        (2028, "tranche_2"): (0.2025, 7.44), (2029, "tranche_2"): (0.2070, 7.82),
        (2050, "tranche_2"): (0.2070, 7.82),
    }
    for (annee, assiette), (taux, part_agent) in attendus.items():
        p = periode(annee, assiette)
        assert p.taux_cotisation_retraite == pytest.approx(taux), (annee, assiette)
        assert p.taux_cotisation_retraite * p.part_salariale * 100 == pytest.approx(
            part_agent, abs=0.006), (annee, assiette)
    # Les taux appelés sont les taux théoriques du décret au taux d'appel de
    # 127 %, arrondis au centième.
    for theorique, appele in ((2.30, 2.92), (3.45, 4.38), (2.36, 3.00), (3.54, 4.50),
                              (5.86, 7.44), (10.09, 12.81), (6.16, 7.82), (10.14, 12.88)):
        assert round(theorique * 1.27, 2) == pytest.approx(appele)
