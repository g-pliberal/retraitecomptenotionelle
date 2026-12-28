"""Le talon des navigants dans la liquidation (fiche ``crpn_talon``), de bout
en bout par le portage : la pension de la caisse, ses deux tranches réunies et
avant décote, relevée au talon de la date d'effet, puis décotée (R. 6527-47 du
code des transports : « la pension résultant de la liquidation de la totalité
des droits calculée à la date d'effet du droit et avant application d'une
décote ne peut être inférieure à un montant annuel de 795 euros par annuité
cotisée ou rachetée »). Les montants sont posés à la main : 0,21364 € par mois
et par jour cotisé en 2026, soit 922,9248 € par annuité de 360 jours, le mois
en faisant trente (R. 6527-28).
"""

import pytest

from facade import Simulateur
from test_oracle import _carriere_exemple

PAR_ANNUITE_2026 = 0.21364 * 12 * 360


def _caisse(naissance: str, liquidation: str, trimestres: int) -> dict[str, float]:
    exemple = {"id": "talon", "attendu": {}, "carriere": {
        "naissance": naissance, "sexe": "H", "affiliation": "personnel_navigant",
        "liquidation": liquidation, "trimestres_valides": trimestres, "niveau_salaire": 0.5}}
    _, resultat = _carriere_exemple(exemple)
    return {p["regime"]: p["montant"] for p in resultat["pensions_par_regime"]
            if p["regime"].startswith("crpnpac")}


def test_le_talon_compte_toutes_les_annuites_au_dela_de_trente():
    """Le texte ne borne pas les annuités du talon : navigant de décembre 1990
    à février 2026, trente-cinq annuités et trois mois, 35,25 × 922,9248 =
    32 533,10 €, et non le talon de trente."""
    pensions = _caisse("1966-01", "2026-03", 140)
    assert pensions["crpnpac"] == pytest.approx(35.25 * PAR_ANNUITE_2026, abs=0.01)
    assert pensions["crpnpac_tranche_2"] == 0.0


def test_la_decote_s_applique_au_talon():
    """Né en juillet 1971, navigant de septembre 2000 à juillet 2026, parti à
    cinquante-cinq ans : vingt-cinq annuités et onze mois. Il en faut trente, et
    chaque annuité manquante, « le nombre de jours validés [...] divisé par
    360 » compris, ôte 5 % (R. 6527-22) : 311/12 × 922,9248 €, moins 5 % de
    49/12, font 19 035,64 €."""
    pensions = _caisse("1971-07", "2026-08", 104)
    assert pensions["crpnpac"] == pytest.approx(
        311 / 12 * PAR_ANNUITE_2026 * (1 - 0.05 * 49 / 12), abs=0.01)


@pytest.mark.parametrize("debut, annuites", [(35.0, 25 + 1 / 12), (36.0, 24 + 1 / 12)])
def test_de_2012_a_2018_le_talon_vaut_deux_pour_cent_du_plafond(debut, annuites):
    """R. 426-16-3 du code de l'aviation civile, de 2012 à 2018 : à vingt-cinq
    annuités, la pension avant décote « ne peut être inférieure à 2 % du plafond
    annuel de la sécurité sociale [...] par annuité ». Navigant de janvier 1990
    à janvier 2015, parti à soixante ans en février, plafond de 38 040 € :
    vingt-cinq annuités et un mois, 301/12 × 760,80 € = 19 083,40 € ; entré un
    an plus tard, aucun talon."""
    simulateur = Simulateur()
    carriere = simulateur.carriere_simple(
        1955, "H", "personnel_navigant", debut, 60.0, niveau_salaire=0.4, jour_naissance=15)
    pensions = {p.regime: p for p in
                simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}
    if annuites >= 25:
        assert pensions["crpnpac"].montant == pytest.approx(annuites * 0.02 * 38040, abs=0.01)
    else:
        assert "talon" not in pensions["crpnpac"].detail
        assert pensions["crpnpac"].montant < annuites * 0.02 * 38040
