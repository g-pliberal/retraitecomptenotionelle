"""Le salaire net ne retient pas la cotisation d'un régime qui n'affilie pas
encore, ou plus, le salarié à son âge.

Les valeurs attendues viennent des textes, non du moteur :
- à l'UNIRS, « L'adhésion prenait effet au premier jour du contrat de
  travail et au plus tôt à partir du 21e anniversaire de l'intéressé »
  (règlement, décrit par l'étude de la CEE de 1967, p. 50) ; la cotisation
  minimale est de 2,5 %, à 60 % pour l'employeur (CEE, p. 49) : le salarié
  affilié en paie 2,5 % × 40 % = 1 % ;
- à l'Arrco, l'accord du 8 décembre 1961 vise « le personnel ouvrier et
  mensuel, âgé de vingt et un ans et d'au plus de soixante-cinq ans »
  (annexe I, art. 4), jusqu'à l'avenant n° 7, qui prend effet au 1er janvier
  1974 ; en 1967, 4 % de la tranche 1, dont 40 % pour le salarié
  (OpenFisca-France, valeurs au 1er janvier 1967) : 1,6 %.
Le salarié non affilié ne paie rien : son net dépasse celui de l'affilié du
même salaire de toute la part salariale, dans l'année de l'anniversaire des
seuls mois où il n'est pas affilié (les mois de la ligne présumés les
derniers de l'année à la borne de 21 ans, les premiers à celle de 65 ans,
comme pour les points, `partAffiliee`). Relevé à la relecture de
l'intégration de l'UNIRS, le 3 décembre 2026.
"""

from __future__ import annotations

import shutil

import pytest

from retraite_notionnelle import Parametres
from retraite_notionnelle.web.site import module, site

from facade import Simulateur

STATUT = "salarie_prive_non_cadre"

pytestmark = pytest.mark.skipif(shutil.which("node") is None,
                                reason="node absent : le cycle de vie ne se calcule pas ici")


@pytest.fixture(scope="module")
def plafonds() -> dict[int, float]:
    macro = Simulateur(Parametres()).macro
    return {an: macro.plafond_securite_sociale(an) for an in range(1958, 1975)}


def _carriere(naissance, mois, annees, revenus, statut=STATUT):
    portage = module("carriere")
    carriere = portage.Carriere({
        "annee_naissance": naissance, "mois_naissance": mois, "jour_naissance": 15,
        "sexe": "H", "age_liquidation": max(annees) + 1 - naissance,
        "lignes": [portage.AnneeCarriere({"annee": an, "affiliation": statut,
                                          "trimestres_valides": 4, "revenu": revenus[an]})
                   for an in annees]})
    return carriere


def _nets(naissance, mois, annees, revenus, statut=STATUT):
    return module("cycle-de-vie").revenus_nets(
        site().contexte.simulateur(), _carriere(naissance, mois, annees, revenus, statut))


def test_l_unirs_ne_prend_rien_au_salaire_avant_21_ans(plafonds):
    """Né en juillet 1939, salarié de 1958 à 1961 à la moitié du plafond :
    face au même salaire d'un né en juillet 1930, affilié toute la période,
    son net garde 1 % du salaire en 1958 et 1959, la moitié en 1960, l'année
    de ses 21 ans, rien en 1961."""
    annees = range(1958, 1962)
    revenus = {an: 0.5 * plafonds[an] for an in annees}
    jeune = _nets(1939, 7, annees, revenus)
    affilie = _nets(1930, 7, annees, revenus)
    for an, part in ((1958, 1.0), (1959, 1.0), (1960, 6 / 12), (1961, 0.0)):
        assert jeune[an] - affilie[an] == pytest.approx(
            part * 0.025 * 0.40 * revenus[an], abs=0.01), an


def test_l_arrco_ne_prend_rien_au_salaire_avant_21_ans_ni_apres_65_ans(plafonds):
    """En 1967, à la moitié du plafond : le né en janvier 1949 (18 ans) et le
    né en janvier 1900 (67 ans) gardent 2,17 % du salaire face au né en janvier
    1930 (37 ans), affilié : les 40 % du salarié sur les 5,4157 % que les
    entreprises cotisaient en moyenne (série de la DREES dans TRAJECTOiRE)."""
    annees = range(1967, 1968)
    revenus = {1967: 0.5 * plafonds[1967]}
    affilie = _nets(1930, 1, annees, revenus)
    for naissance in (1949, 1900):
        assert _nets(naissance, 1, annees, revenus)[1967] - affilie[1967] == pytest.approx(
            0.054157 * 0.40 * revenus[1967], abs=0.01), naissance


def test_les_services_passes_ne_prennent_rien_au_salaire(plafonds):
    """Le cadre de 1962 à 1973 n'a à l'Arrco que des services passés, validés
    sans cotisation, comme le compte les traite : sa paie n'en retient rien,
    quel que soit son âge. En 1967, le né en 1949 et le né en 1930 gardent le
    même net du même salaire."""
    annees = range(1967, 1968)
    revenus = {1967: 0.5 * plafonds[1967]}
    nets = [_nets(naissance, 1, annees, revenus, "salarie_prive_cadre")[1967]
            for naissance in (1949, 1930)]
    assert nets[0] == pytest.approx(nets[1], abs=0.01)


def test_la_fiche_de_la_bascule_suit_l_age(plafonds):
    """Bascule en 1959 : la fiche du droit en vigueur que la carrière compare
    à la proposition ne prélève pas l'UNIRS du né en 1939 (20 ans), et
    prélève 1 % du salaire au né en 1930, du même salaire."""
    annees = range(1958, 1962)
    revenus = {an: 0.5 * plafonds[an] for an in annees}
    simulateur = site().contexte.simulateur()
    remuneration = module("remuneration")

    def retraite(naissance):
        carriere = _carriere(naissance, 1, annees, revenus)
        parametres = module("config").avec(simulateur.parametres, {"annee_bascule": 1959})
        lues = remuneration.remunerationDeLaCarriere(
            carriere, simulateur.macro, simulateur.catalogue, simulateur.affiliations,
            parametres, simulateur.baremePrelevements, simulateur.paquet)
        annee = next(a for a in lues.annees if a.annee == 1959)
        return annee.droitEnVigueur.retraiteSalarie

    assert retraite(1930) - retraite(1939) == pytest.approx(
        0.025 * 0.40 * revenus[1959], abs=0.01)
