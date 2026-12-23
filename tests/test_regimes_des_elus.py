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


def _pension_d_un_elu(s, statut, debut=45.0, fin=57.0, naissance=1970):
    """L'élu né en janvier, cadre avant et après son mandat : ses pensions."""
    c = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, age_liquidation=64.0, macro=s.macro,
        metiers=[Metier("salarie_prive_cadre", 23.0, 2.0), Metier(statut, debut, 2.5),
                 Metier("salarie_prive_cadre", fin, 2.0)])
    return {p.regime: p for p in s.scenario_actuel.calculer(c).pensions_par_regime}


def test_le_senateur_releve_de_la_caisse_du_senat_et_non_de_celle_des_deputes(simulateur):
    # Deux caisses, deux résolutions : celle du 23 décembre 1904 pour les députés
    # (règlement, article 1er), celle du 28 janvier 1905 pour les sénateurs.
    assert "senateurs" not in _pension_d_un_elu(simulateur, "parlementaire")
    assert "assemblees_parlementaires" not in _pension_d_un_elu(simulateur, "senateur")


# LA PENSION DES SÉNATEURS, ESTIMÉE (décision du propriétaire, 23 décembre 2026) : le
# règlement du Sénat n'est pas publié. Public Sénat, 12 juillet 2023 : « un mandat de
# 6 ans donne droit à une retraite de 2.200 euros net. Après la réforme, la pension sera
# environ de 1.800 euros » ; « le montant brut mensuel de l'indemnité parlementaire
# s'élève à 7.493 euros ». La CSG au taux normal, la CRDS et la CASA retiennent 9,1 % d'une
# pension (8,3 + 0,5 + 0,3).
INDEMNITE = 7_493.0
NET = 1 - 0.091


def _net_par_mois(s, debut, fin):
    pension = _pension_d_un_elu(s, "senateur", debut, fin)["senateurs"]
    moyenne = float(re.search(r"SR ([\d,.]+) €", pension.detail).group(1).replace(",", ""))
    return pension.montant / moyenne * INDEMNITE * NET


def test_un_mandat_de_six_ans_d_avant_la_reforme_donne_au_senateur_2200_euros_nets(simulateur):
    assert _net_par_mois(simulateur, 47.0, 53.0) == pytest.approx(2_200, rel=0.005)


def test_un_mandat_de_six_ans_d_apres_la_reforme_donne_au_senateur_1800_euros_nets(simulateur):
    # « Pour ceux en poste, ce sera en 2026, soit après le renouvellement sénatorial » :
    # un mandat de 2027 à 2032.
    assert _net_par_mois(simulateur, 57.0, 63.0) == pytest.approx(1_800, rel=0.005)


def test_un_mandat_a_cheval_sur_la_reforme_compte_chaque_annuite_a_son_taux(simulateur):
    # « Cette baisse ne sera pas rétroactive » : 2024 à 2029, trois années de chaque
    # côté, soit la moyenne de 2 200 et de 1 800 euros.
    assert _net_par_mois(simulateur, 54.0, 60.0) == pytest.approx(2_000, rel=0.005)


def test_le_mandat_de_senateur_ne_change_pas_la_pension_des_autres_regimes(simulateur):
    # La durée du taux plein est de 172 trimestres à la génération 1970 (L. 161-17-3) :
    # 43 annuités, que le Bureau du Sénat a reprises. La façon dont le Sénat compte ses
    # annuités n'ôte rien à la décote d'un libéral devenu sénateur, celle qu'aurait le
    # même devenu député.
    def autres(statut):
        c = Carriere.depuis_parcours(
            annee_naissance=1970, sexe="H", mois_naissance=1, age_liquidation=64.0,
            macro=simulateur.macro,
            metiers=[Metier("profession_liberale", 30.0, 2.0), Metier(statut, 47.0, 2.5),
                     Metier("profession_liberale", 53.0, 2.0)])
        return {p.regime: p.montant for p in simulateur.scenario_actuel.calculer(c)
                .pensions_par_regime if p.regime not in ("senateurs", "assemblees_parlementaires")}

    senateur = autres("senateur")
    assert "cnavpl" in senateur
    assert senateur == pytest.approx(autres("parlementaire"))


def test_la_pension_moyenne_que_le_senat_donnait_en_2016_confirme_l_estimation():
    # Sauvegarde retraites, étude n° 55 : « 4 467 € nets au 1er juin 2016, pour une durée
    # moyenne d'un mandat de 12 ans et 9 mois », quand l'indemnité brute est de 7 142,75 € ;
    # la CSG, la CRDS et la CASA retenaient alors 7,4 %. Une source que l'estimation ne lit
    # pas : l'écart reste sous 3 %.
    fiche = charger_yaml(DONNEES / "reference" / "regimes" / "senateurs.yaml")
    ligne, = (li for li in fiche["cotisation"] if str(li["du"]) <= "2016-01-01" < str(li["au"]))
    par_annuite = 4 / ligne["duree_requise_des_annuites"]
    assert par_annuite == pytest.approx(4_467 / 0.926 / 7_142.75 / 12.75, rel=0.03)


def test_la_pension_du_senateur_ne_depasse_pas_l_indemnite(simulateur):
    # Bureau du Sénat, 12 juillet 2023 : « plafonner ce montant afin qu'il ne puisse
    # excéder celui de l'indemnité parlementaire ». Trente ans de mandat y mèneraient.
    pension = _pension_d_un_elu(simulateur, "senateur", 33.0, 63.0)["senateurs"]
    moyenne = float(re.search(r"SR ([\d,.]+) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant == pytest.approx(moyenne, rel=1e-3)


def test_le_senat_et_le_senateur_cotisent_ce_que_disent_ses_comptes(simulateur):
    # Rapport du Sénat n° 628 sur ses comptes de 2025 : 24 753 039 € d'indemnité de
    # base, 77,67 % de l'indemnité entière (5 547,77 € sur 7 142,75 €, étude n° 55) ;
    # cotisations salariales 2 378 060 + 2 191 609 + 260 479 €, patronales 8 502 050 €.
    fiche = charger_yaml(DONNEES / "reference" / "regimes" / "senateurs.yaml")
    ligne = fiche["cotisation"][-1]
    salariale, patronale = 2_378_060 + 2_191_609 + 260_479, 8_502_050
    assert ligne["taux_cotisation_retraite"] == pytest.approx(
        (salariale + patronale) / (24_753_039 / (5_547.77 / 7_142.75)), abs=1e-4)
    assert ligne["part_salariale"] == pytest.approx(salariale / (salariale + patronale), abs=1e-4)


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


def test_le_mandat_au_cese_ne_change_pas_la_duree_du_taux_plein_des_autres_regimes(simulateur):
    # Né en 1970 : 172 trimestres (L. 161-17-3 CSS). Le règlement du CESE ne fixe aucune
    # durée du taux plein : ses 142 à 165 trimestres ne font que mesurer l'annuité (75 %
    # à 1,82 % l'une, article 17). Un libéral de 24 à 64 ans a 160 trimestres : il lui en
    # manque 12, soit 15 % d'abattement à 1,25 % l'un (R. 643-7), et non 5.
    def resultat(statut):
        c = Carriere.depuis_parcours(
            annee_naissance=1970, sexe="H", mois_naissance=1, age_liquidation=64.0,
            macro=simulateur.macro,
            metiers=[Metier("profession_liberale", 24.0, 2.0), Metier(statut, 47.0, 2.5),
                     Metier("profession_liberale", 53.0, 2.0)])
        return simulateur.scenario_actuel.calculer(c)

    def autres(r):
        return {p.regime: p.montant for p in r.pensions_par_regime
                if p.regime not in ("cese_membres", "assemblees_parlementaires")}

    cese, depute = resultat("membre_cese"), resultat("parlementaire")
    assert cese.trimestres_requis == 172
    assert "cnavpl" in autres(cese)
    assert autres(cese) == pytest.approx(autres(depute))


def test_le_mandat_au_cese_n_ouvre_pas_une_carriere_longue_que_la_generation_refuse(simulateur):
    # Né en 1964, entré à dix-neuf ans, parti à soixante ans et demi avec 166 trimestres :
    # sa génération en doit davantage (L. 161-17-3). Les 165 du CESE lui ouvraient un
    # départ en carrière longue, et l'Agirc-Arrco servie sans abattement.
    def complementaires(statut):
        c = Carriere.depuis_parcours(
            annee_naissance=1964, sexe="H", mois_naissance=1, age_liquidation=60.5,
            macro=simulateur.macro,
            metiers=[Metier("salarie_prive_non_cadre", 19.0, 2.0), Metier(statut, 45.0, 2.5),
                     Metier("salarie_prive_non_cadre", 51.0, 2.0)])
        return {p.regime: p.montant for p in simulateur.scenario_actuel.calculer(c)
                .pensions_par_regime if p.regime.startswith(("agirc", "arrco"))}

    cese = complementaires("membre_cese")
    assert "agirc_arrco" in cese
    assert cese == pytest.approx(complementaires("parlementaire"))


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
