"""La complémentaire de la CARCDSF au texte : les sages-femmes.

Préparé le 24 novembre 2026 hors du dépôt, intégré le 5 décembre (action 191).
Chaque valeur attendue vient du texte, jamais du code :

- la Caisse autonome de retraite des sages-femmes françaises (CARSAF) n'avait pas de
  régime complémentaire : le décret n° 2008-1423 du 19 décembre 2008 ne fait reprendre
  par la CARCDSF que sa retraite de base, son invalidité-décès et ses prestations
  complémentaires de vieillesse (article 2), et soumet les sages-femmes « à compter du
  1er janvier 2009 à l'ensemble des règles applicables au régime d'assurance vieillesse
  complémentaire » (article 1er) ;
- à leur affiliation, « 1,5 point par année civile complète d'exercice de l'activité
  libérale antérieure au 1er janvier 2009 dans la limite de 45 points » ; « cette
  disposition n'est pas applicable aux sages-femmes qui, au 1er janvier 2009, ont
  liquidé leur pension au titre du régime de base » (article 3).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.affiliations import Affiliations
from retraite_notionnelle.types_du_pont.carriere import Metier

import facade
from facade import Carriere, Simulateur, releve

REGIME = "carcdsf_complementaire"


def _regimes(statut: str, annee: int) -> list[str]:
    (periode,) = [p for p in Affiliations(RACINE_DONNEES).periodes(statut)
                  if p["debut"] <= annee and (p["fin"] is None or annee <= p["fin"])]
    return periode["regimes"]


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _gratuits(simulateur, metiers, naissance=1955, liquidation=67.0, **kwargs):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=metiers, age_liquidation=liquidation,
        macro=simulateur.macro, mois_naissance=1, **kwargs)
    droits = releve.construire(simulateur.scenario_actuel, carriere).droits
    return droits.gratuits.get(REGIME, (0.0, None))[0]


@pytest.mark.parametrize("annee, affiliee", [(1984, False), (2008, False), (2009, True), (2026, True)])
def test_la_sage_femme_n_entre_a_la_complementaire_qu_en_2009(annee, affiliee):
    # Décret n° 2008-1423, articles 1er et 2.
    regimes = _regimes("sage_femme", annee)
    assert (REGIME in regimes) is affiliee
    assert "cnavpl" in regimes


@pytest.mark.parametrize("annee, affilie", [(1954, False), (1955, True), (1978, True)])
def test_le_chirurgien_dentiste_cotise_depuis_1955(annee, affilie):
    # Décret n° 55-16 du 3 janvier 1955 ; « mise en route le 1er janvier 1955 ».
    regimes = _regimes("chirurgien_dentiste_ou_sage_femme", annee)
    assert (REGIME in regimes) is affilie


def test_un_point_et_demi_par_annee_complete_d_avant_2009(simulateur):
    # Née en janvier 1955, libérale de janvier 1985 à son départ : 24 années civiles
    # complètes avant 2009 (1985 à 2008), 36 points (article 3).
    assert _gratuits(simulateur, [Metier("sage_femme", 30.0, 0.7)]) == pytest.approx(36.0)


def test_quarante_cinq_points_au_plus(simulateur):
    # Libérale dès 1977, à 22 ans : 32 années complètes, 48 points, ramenés à 45.
    assert _gratuits(simulateur, [Metier("sage_femme", 22.0, 0.7)]) == pytest.approx(45.0)


def test_l_annee_d_installation_incomplete_ne_compte_pas(simulateur):
    # Installée le 1er juillet 1985 (30,5 ans) : 1985 n'est pas une année civile
    # complète ; 23 années, 34,5 points.
    assert _gratuits(simulateur, [Metier("sage_femme", 30.5, 0.7)]) == pytest.approx(34.5)


def test_rien_a_qui_a_quitte_le_liberal_avant_2009(simulateur):
    # Libérale de 1985 à 2004, puis salariée : jamais affiliée à la complémentaire.
    metiers = [Metier("sage_femme", 30.0, 0.7), Metier("salarie_prive_non_cadre", 50.0)]
    assert _gratuits(simulateur, metiers) == 0.0


def test_rien_au_chirurgien_dentiste(simulateur):
    # Les points d'intégration ne vont qu'aux sages-femmes (article 3).
    assert _gratuits(simulateur, [Metier("chirurgien_dentiste_ou_sage_femme", 26.0, 2.0)]) == 0.0


def _avantage(simulateur, metiers, naissance=1955, liquidation=67.0, **kwargs):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=metiers, age_liquidation=liquidation,
        macro=simulateur.macro, mois_naissance=1, **kwargs)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {a.code: a for a in resultat.avantages_appliques}.get("points_gratuits_rco")


def test_les_points_d_integration_se_paient_a_la_valeur_de_service(simulateur):
    # Partie en janvier 2022 : 36 points à 27,55 €, la valeur de service de 2022
    # (mémento 2022 de la caisse), 991,80 € par an.
    avantage = _avantage(simulateur, [Metier("sage_femme", 30.0, 0.7)])
    assert avantage is not None and avantage.montant == pytest.approx(36 * 27.55, rel=1e-3)
    assert "sages-femmes" in avantage.detail and "chef" not in avantage.detail


def test_rien_a_qui_a_liquide_sa_base_avant_2009(simulateur):
    # Article 3, seconde phrase : « Cette disposition n'est pas applicable aux
    # sages-femmes qui, au 1er janvier 2009, ont liquidé leur pension au titre du régime
    # de base. » Née en 1943, base liquidée à 64 ans (2007), libérale jusqu'en 2011.
    gratuits = _gratuits(simulateur, [Metier("sage_femme", 25.0, 0.7)], naissance=1943,
                         liquidation=68.0, demandes_de_pension={"cnavpl": 64.0})
    assert gratuits == 0.0


# Les points achetés au prix de l'année (dossier du 24 novembre 2026, intégré le
# 5 décembre). Décret n° 50-28 du 6 janvier 1950, article 2 : la classe I obligatoire
# ouvre douze points de 1981 à 1985, l'appel général dix-huit de 1986 à 1996, le forfait
# six depuis 1997 ; la proportionnelle se convertit « en divisant le montant de cette
# cotisation par le coût d'acquisition d'un point de retraite, attribué au titre de la
# cotisation forfaitaire » (LEGIARTI000006760436). Le point se sert à la valeur que la
# caisse fixe chaque année.

import csv  # noqa: E402

import yaml  # noqa: E402

FRANC = 6.55957


def _valeurs(mesure: str) -> dict[int, float]:
    with open(RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv", encoding="utf-8") as f:
        lignes = csv.reader(ligne for ligne in f if not ligne.startswith("#"))
        return {int(a): float(v) for (r, a, m, v, _) in lignes if r == REGIME and m == mesure}


def _cotisation(annee: int) -> dict:
    chemin = RACINE_DONNEES / "reference" / "regimes" / f"{REGIME}.yaml"
    for ligne in yaml.safe_load(chemin.read_text(encoding="utf-8"))["cotisation"]:
        if ligne["du"].year <= annee and (ligne.get("au") is None or annee < ligne["au"].year):
            return ligne
    raise KeyError(annee)


@pytest.mark.parametrize("annee, points", [(1981, 12), (1985, 12), (1986, 18), (1996, 18),
                                           (1997, 6), (2002, 6), (2026, 6)])
def test_le_forfait_achete_ses_points_au_prix_de_l_annee(annee, points):
    ligne = _cotisation(annee)
    assert ligne["cotisation_forfaitaire_annee"] == annee
    prix = _valeurs("salaire_reference")[annee]
    assert ligne["cotisation_forfaitaire_euros"] / prix == pytest.approx(points, abs=1e-3)


@pytest.mark.parametrize("annee, prix", [(1990, 760 / FRANC), (1996, 1340 / FRANC),
                                         (2001, 1700 / FRANC), (2020, 448.40), (2024, 518.0),
                                         (2025, 529.80)])
def test_le_prix_du_point_est_celui_que_la_caisse_ecrit(annee, prix):
    # 760 F : décret n° 90-311 (9 120 F pour douze points) ; 1 340 F : décret
    # n° 96-1003 ; « point de cotisation à 1700 francs » (bulletin n° 66, 2001) ;
    # 448,40, 518 et 529,80 € : mémentos 2020, 2024 et 2025.
    assert _valeurs("salaire_reference")[annee] == pytest.approx(prix, abs=1e-4)


@pytest.mark.parametrize("annee, service", [(2000, 136 / FRANC), (2009, 23.05), (2022, 27.55),
                                            (2026, 31.82)])
def test_la_valeur_de_service_est_celle_que_la_caisse_ecrit(annee, service):
    # 136 F : Lettre de la CARCD n° 8 (décembre 1999) ; 23,05 € : bulletin n° 74 ;
    # 27,55 € : mémento 2022 ; 31,82 € : page de la caisse, novembre 2026.
    assert _valeurs("valeur_service")[annee] == pytest.approx(service, abs=1e-4)


@pytest.mark.exterieure("CARCDSF, mémentos de 2020, 2024 et 2025")
@pytest.mark.parametrize("annee, revenu, pass_, points", [
    (2020, None, 41136, 40.54),    # mémento 2020 : « 18 181 € / 448,40 € = 40,54 points »
    (2024, None, 46368, 40.12),    # mémento 2024 : « 20 782 € / 518 € = 40,12 points »
    (2025, 100000, 47100, 12.22),  # mémento 2025 : 100 000 € → « 6 476 € → 12,22 points »
])
def test_la_proportionnelle_des_exemples_de_la_caisse(annee, revenu, pass_, points):
    ligne = _cotisation(annee)
    assert ligne["assiette"] == "tranche_085_5_pass"
    r = 5 * pass_ if revenu is None else revenu
    cotisation = ligne["taux_cotisation_retraite"] * (min(r, 5 * pass_) - 0.85 * pass_)
    # La caisse tronque en 2020 (40,546 → 40,54) et arrondit en 2024 (40,120 → 40,12).
    assert cotisation / _valeurs("salaire_reference")[annee] == pytest.approx(points, abs=0.01)


@pytest.mark.parametrize("annee, assiette, decalage", [
    (1997, "tranche_1_5_pass", 2), (2011, "tranche_1_5_pass", 2),
    (2012, "tranche_085_5_pass", 2), (2017, "tranche_085_5_pass", 2),
    (2018, "tranche_085_5_pass", 1), (2026, "tranche_065_5_pass", 1)])
def test_l_assiette_et_l_annee_du_revenu(annee, assiette, decalage):
    # Seuils des décrets annuels : un plafond jusqu'en 2011, 85 % ensuite, 65 % en 2026 ;
    # revenu de l'avant-dernière année (statuts de 2011, article 6), de la dernière
    # depuis les cotisations de 2018 (version du 25 décembre 2017).
    ligne = _cotisation(annee)
    assert ligne["assiette"] == assiette
    assert ligne["assiette_annee_de_revenu"] == {
        "chirurgien_dentiste_ou_sage_femme": decalage, "sage_femme": decalage}


@pytest.mark.parametrize("annee, taux", [(2004, 0.095), (2005, 0.096), (2006, 0.097),
                                         (2007, 0.098), (2008, 0.0985)])
def test_les_taux_de_2004_a_2008(annee, taux):
    # Décrets n° 2004-1095, 2005-1683, 2006-1579, 2007-1437 et 2008-1303.
    assert _cotisation(annee)["taux_cotisation_retraite"] == taux


def _pension(simulateur, statut, entree, niveau, naissance=1955, liquidation=67.0):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(statut, float(entree), niveau)],
        age_liquidation=liquidation, macro=simulateur.macro, mois_naissance=1,
        jour_naissance=15)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (pension,) = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    return pension.montant


def test_la_chirurgienne_dentiste_de_1955(simulateur):
    # Née le 15 janvier 1955, jour déclaré : partie à 67 ans, sa pension prend effet en
    # février 2022, et sa carrière porte janvier 2022. Posé à la main (cas_chiffres.py du dossier), sur les revenus que le moteur
    # construit : 60 points de 1981 à 1985, 198 de 1986 à 1996, 150 de forfait de 1997
    # à 2021 et 252,70 de proportionnelle, 660,70 points. Janvier 2022, que la carrière
    # porte, se compte au prorata (statuts, article 10) : un douzième du forfait,
    # 2 769 / 12 / 461,50 = 0,50 point, et de la proportionnelle sur le revenu de 2021,
    # 0,1065 × (99 041 − 0,85 × 41 136) / 461,50 / 12 = 1,23 point. 662,43 points à
    # 27,55 € (mémento 2022) : 18 250,0 €. Le moteur servait 14 860,51 € au rendement.
    assert _pension(simulateur, "chirurgien_dentiste_ou_sage_femme", 26, 2.0) == pytest.approx(
        662.43 * 27.55, rel=2e-4)


def test_la_sage_femme_de_1955(simulateur):
    # Née le 15 janvier 1955, comme la dentiste. 36 points d'intégration, 6 de forfait par an de 2009 à 2021, la proportionnelle
    # nulle sous le seuil, et le douzième du forfait de janvier 2022 (0,5 point) :
    # 114,5 points à 27,55 €, 3 154,48 €. Le moteur servait 3 235,95 €.
    assert _pension(simulateur, "sage_femme", 30, 0.7) == pytest.approx(114.5 * 27.55, rel=2e-4)
