"""Les régimes des élus : ce que leurs règlements écrivent, et que le compte porte.

Chaque valeur attendue vient du texte, cité au-dessus du test, jamais du moteur.
Préparé le 23 novembre 2026 (fichiers du projet, ``regimes-des-elus/``),
adopté correction par correction.
"""
import re
from pathlib import Path

import pytest

from facade import Carriere, ConstructeurCompte, Simulateur
from retraite_notionnelle.config import PartCotisation
from retraite_notionnelle.donnees.chargement import charger_yaml
from retraite_notionnelle.types_du_pont.carriere import Metier

DONNEES = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def simulateur():
    return Simulateur()


def _cotisation_de_l_assemblee(s, carriere, annee, part):
    k = ConstructeurCompte(s.macro, s.catalogue, s.affiliations, s.indexation,
                           s.parametres.avec(part_cotisation=part))
    return dict(k.cotisation_annuelle(carriere, annee).par_regime)["assemblees_parlementaires"]


def test_la_subvention_de_l_assemblee_double_la_retenue_du_depute_au_compte(simulateur):
    # Règlement de la Caisse de pensions des députés, consolidé au 1er janvier 2018
    # (JO du 4 janvier 2018), article 2 : la caisse est alimentée « 1° par une
    # retenue » sur l'indemnité du député, et « 4° par la subvention inscrite dans
    # la Dotation égale au double des retenues opérées sur les indemnités des
    # députés ». L'effort contributif total est donc trois fois la retenue, dont le
    # député paie le tiers. Député de 2017 à 2022, né le 15 mars 1970 ; en 2021 la
    # retenue est de 10,85 % (arrêté des Questeurs).
    s = simulateur
    c = Carriere.depuis_parcours(
        annee_naissance=1970, mois_naissance=3, jour_naissance=15, sexe="H",
        age_liquidation=64.0, macro=s.macro,
        metiers=[Metier("salarie_prive_cadre", 23.0, 2.0), Metier("parlementaire", 47.0, 2.5),
                 Metier("salarie_prive_cadre", 52.0, 2.0)])
    retenue = _cotisation_de_l_assemblee(s, c, 2021, PartCotisation.SALARIALE)
    totale = _cotisation_de_l_assemblee(s, c, 2021, PartCotisation.TOTALE)
    assert retenue > 0
    assert totale == pytest.approx(3 * retenue, rel=1e-3)


def _pension_d_un_elu(s, statut):
    """Douze années de mandat, l'élu né en janvier 1970, cadre avant et après."""
    c = Carriere.depuis_parcours(
        annee_naissance=1970, sexe="H", mois_naissance=1, age_liquidation=64.0, macro=s.macro,
        metiers=[Metier("salarie_prive_cadre", 23.0, 2.0), Metier(statut, 45.0, 2.5),
                 Metier("salarie_prive_cadre", 57.0, 2.0)])
    return {p.regime: p.montant for p in s.scenario_actuel.calculer(c).pensions_par_regime}


def test_le_senateur_releve_de_la_caisse_du_senat_et_non_de_celle_des_deputes(simulateur):
    # Deux caisses, deux résolutions : celle du 23 décembre 1904 pour les députés
    # (règlement, article 1er), celle du 28 janvier 1905 pour les sénateurs. Le
    # règlement du Sénat n'est pas publié : ses pensions suivent celui des députés,
    # soit par annuité 84,4 % / 43 des sommes soumises à retenue, comme eux.
    depute = _pension_d_un_elu(simulateur, "parlementaire")
    senateur = _pension_d_un_elu(simulateur, "senateur")
    assert "senateurs" not in depute and "assemblees_parlementaires" not in senateur
    assert senateur["senateurs"] == pytest.approx(depute["assemblees_parlementaires"])


def test_les_senateurs_gardent_les_parametres_des_deputes_tant_que_leur_reglement_manque():
    # Deux fichiers pour deux régimes, mais une seule source lue : qui corrige
    # l'un corrige l'autre, jusqu'au règlement du Sénat.
    def parametres(code):
        fiche = charger_yaml(DONNEES / "reference" / "regimes" / f"{code}.yaml")
        return [[{k: v for k, v in ligne.items() if k != "notes"} for ligne in fiche[bloc]]
                for bloc in ("liquidation", "cotisation")]

    assert parametres("senateurs") == parametres("assemblees_parlementaires")


def _resultat_du_cese(s, debut, fin, enfants=0):
    """L'ancien membre né en janvier 1965, cadre avant et après son mandat."""
    c = Carriere.depuis_parcours(
        annee_naissance=1965, sexe="H", mois_naissance=1, age_liquidation=63.0, macro=s.macro,
        nombre_enfants=enfants,
        metiers=[Metier("salarie_prive_cadre", 23.0, 2.0), Metier("membre_cese", debut - 1965, 1.0),
                 Metier("salarie_prive_cadre", fin - 1965, 2.0)])
    return s.scenario_actuel.calculer(c)


def _pension_du_cese(s, debut, fin):
    r = _resultat_du_cese(s, debut, fin)
    cese = next(p for p in r.pensions_par_regime if p.regime == "cese_membres")
    assiette = float(re.search(r"SR ([\d,.]+) €", cese.detail).group(1).replace(",", ""))
    return cese.montant, assiette


def test_l_allocation_viagere_du_cese_est_reduite_de_moitie_pour_les_mandats_d_apres_le_16_novembre_2015(
        simulateur):
    # Règlement de la caisse de retraites du CESE au 1er janvier 2025, article 7, c)
    # (la pension normale suppose « un minimum de cinq années de mandat »), article 8
    # (à défaut, « une allocation viagère calculée dans les conditions fixées par
    # l'article 20 ») et article 20 : « Pour les mandats effectués à partir du
    # 16 novembre 2015 et pour les droits acquis à compter de cette date, le montant
    # de l'allocation viagère est égal à la moitié du montant calculé dans les
    # conditions fixées à l'article 17 », lequel donne « 1,82 % […] de l'assiette de
    # référence, pour chaque annuité ». Membre de 2016 à 2018, trois années :
    # 3 × 1,82 % × 1/2 = 2,73 % de l'assiette.
    montant, assiette = _pension_du_cese(simulateur, 2016, 2019)
    # 75 % sur 165 trimestres, l'écriture du dépôt pour 1,82 % l'an, s'écarte de 0,1 % du règlement
    assert montant == pytest.approx(assiette * 3 * 0.0182 * 0.5, rel=0.002)


def test_cinq_annees_de_mandat_au_cese_ouvrent_la_pension_normale_entiere(simulateur):
    # Article 7, c) : « un minimum de cinq années de mandat » ouvre la pension
    # normale de l'article 17, sans la réduction de l'article 20. Membre de 2016 à
    # 2020, cinq années : 5 × 1,82 % = 9,1 % de l'assiette.
    montant, assiette = _pension_du_cese(simulateur, 2016, 2021)
    assert montant == pytest.approx(assiette * 5 * 0.0182, rel=0.002)


def test_l_allocation_viagere_des_annuites_d_avant_2015_n_est_pas_reduite(simulateur):
    # Article 20, premier alinéa : l'allocation est « proportionnelle au nombre
    # d'annuités de versement » ; la moitié ne vaut que « pour les mandats effectués
    # à partir du 16 novembre 2015 ». Membre de 2012 à 2014, trois années, au
    # pourcentage de chacune (article 17) : 1,90 % en 2012, 1,85 % en 2013, 1,82 %
    # en 2014 — que le dépôt lit 75 % sur 158, 162 et 165 trimestres.
    montant, assiette = _pension_du_cese(simulateur, 2012, 2015)
    assert montant == pytest.approx(assiette * (0.0190 + 0.0185 + 0.0182), rel=0.004)


def test_l_allocation_viagere_d_un_mandat_a_cheval_ne_reduit_que_les_annuites_d_apres_2015(
        simulateur):
    # Article 20 : la moitié vaut « pour les mandats effectués à partir du 16 novembre
    # 2015 et pour les droits acquis à compter de cette date » ; les annuités d'avant
    # restent entières. Membre de 2014 à 2017, quatre années : 2 × 1,82 % entières
    # (2014, 2015) et 2 × 1,82 % × 1/2 (2016, 2017) = 5,46 % de l'assiette.
    montant, assiette = _pension_du_cese(simulateur, 2014, 2018)
    assert montant == pytest.approx(assiette * (2 * 0.0182 + 2 * 0.0182 * 0.5), rel=0.002)


def _majoration_du_cese(s, debut, fin):
    """La pension du CESE et la majoration pour enfants qu'elle reçoit, trois enfants."""
    r = _resultat_du_cese(s, debut, fin, enfants=3)
    pension = next(p.montant for p in r.pensions_par_regime if p.regime == "cese_membres")
    majoration = next((dict(a.par_regime).get("cese_membres", 0.0)
                       for a in r.avantages_appliques if a.code == "majoration_enfants"), 0.0)
    return pension, majoration


def test_la_pension_normale_du_cese_est_majoree_de_dix_pour_cent_pour_trois_enfants(simulateur):
    # Règlement de la caisse du CESE au 1er janvier 2025, article 18 : « Les pensions
    # normales et les pensions de réversion sont majorées de 10 % pour trois enfants,
    # au moins, élevés jusqu'à l'âge de 16 ans ». Membre de 2016 à 2020, cinq années.
    pension, majoration = _majoration_du_cese(simulateur, 2016, 2021)
    assert majoration == pytest.approx(0.10 * pension, rel=1e-6)


def test_l_allocation_viagere_du_cese_n_est_pas_majoree_pour_enfants(simulateur):
    # Article 18 : la majoration ne vaut que pour « les pensions normales et les
    # pensions de réversion » ; article 10 : les règles des pensions normales
    # s'appliquent à l'allocation viagère « sous réserve […] des articles 18 et 20 ».
    # Membre de 2016 à 2018, trois années : une allocation, sans majoration.
    pension, majoration = _majoration_du_cese(simulateur, 2016, 2019)
    assert pension > 0
    assert majoration == 0.0
