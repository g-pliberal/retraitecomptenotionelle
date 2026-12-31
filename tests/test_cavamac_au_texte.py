"""La complémentaire des agents généraux d'assurance (CAVAMAC), au texte.

Préparé le 24 novembre 2026 hors du dépôt, intégré le 4 décembre (action 191) :
le fichier de régime, ses cotisations ; le 5 décembre, le moteur (D1 à D3,
Q25, Q106, recommandations du lot retenues, déclarées). Chaque valeur attendue
vient du texte, sauf une lecture, D4 : le décret n° 2001-864, publié le
22 septembre 2001 sans date d'effet, entre en vigueur le surlendemain (décret
du 5 novembre 1870, article 2) ; qu'il ne vaille qu'à l'exercice 2002, l'année
2001 restant à 127,5 %, est la lecture retenue (Q20), déclarée, et la question
est posée à la caisse.

- le taux statutaire, 3,60 % puis 6,30 % au 1er janvier 1971 (décret n° 67-1169,
  article 2 ; décret n° 71-878, articles 1er et 4, lus au fac-similé) ;
- le taux d'appel de chaque période, que le décret fixe : 110 % en 1993,
  127,5 % en 1998, 129,5 % en 2002 (décret n° 2001-864), 142,9 % « au titre des
  années 2004 à 2017 inclus », puis 129,5 %, et 121,6 % « au titre des périodes
  courant à compter du 1er janvier 2022 » (décret n° 2022-1633) ;
- l'assiette, « le montant des commissions […] de l'année civile précédente »
  (article 2, depuis 1967), et la première année d'activité, depuis 2012, sur le
  plafond de la sécurité sociale au prorata des mois.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import lire_fiche_de_regime

FICHE = RACINE_DONNEES / "reference" / "regimes" / "cavamac_complementaire.yaml"

#: (année, taux statutaire, taux d'appel) : la cotisation appelée est leur produit.
APPELS = [
    (1968, 0.036, 1.0),
    (1970, 0.036, 1.0),
    (1971, 0.063, 1.0),
    (1992, 0.063, 1.0),
    (1993, 0.063, 1.10),
    (1998, 0.063, 1.275),
    (2001, 0.063, 1.275),
    (2002, 0.063, 1.295),
    (2004, 0.063, 1.429),
    (2017, 0.063, 1.429),
    (2018, 0.063, 1.295),
    (2021, 0.063, 1.295),
    (2022, 0.063, 1.216),
    (2025, 0.063, 1.216),
    (2026, 0.063, 1.216),
]


def _cotisation_au(annee: int) -> dict:
    (ligne,) = [
        ligne for ligne in lire_fiche_de_regime(FICHE)["cotisation"]
        if ligne["du"].year <= annee and (ligne.get("au") is None or annee < ligne["au"].year)
    ]
    return ligne


@pytest.mark.parametrize("annee,statutaire,appel", APPELS)
def test_la_cotisation_appelee_est_le_taux_statutaire_au_taux_d_appel(annee, statutaire, appel):
    ligne = _cotisation_au(annee)
    assert ligne["taux_cotisation_retraite"] == pytest.approx(statutaire * appel, abs=5e-7)


@pytest.mark.parametrize("annee,statutaire,appel", APPELS)
def test_seul_le_taux_statutaire_est_generateur_de_droits(annee, statutaire, appel):
    assert _cotisation_au(annee)["taux_calcul_points"] == pytest.approx(statutaire)


def test_cent_mille_euros_de_commissions_de_2018_cotisent_8_158_euros_50():
    """Au taux de 2004 à 2017 prolongé d'un an, 841,50 € de trop."""
    assert 100_000 * _cotisation_au(2018)["taux_cotisation_retraite"] == pytest.approx(8158.50)


@pytest.mark.parametrize("annee", [1968, 1990, 2011, 2012, 2026])
def test_l_assiette_est_celle_de_l_annee_precedente(annee):
    assert _cotisation_au(annee)["assiette_annee_de_revenu"] == {"agent_general_assurance": 1}


def test_la_premiere_annee_cotise_sur_le_plafond_depuis_2012_seulement():
    assert "assiette_de_debut" not in _cotisation_au(2011)
    assert _cotisation_au(2012)["assiette_de_debut"] == {"agent_general_assurance": [1]}


def test_le_regime_est_institue_par_le_decret_de_1967():
    ids = [t["id"] for t in lire_fiche_de_regime(FICHE)["inventaire"]["textes"]]
    assert "JORFTEXT000000852184" in ids


# -- le compte reçoit ce que l'agent verse ------------------------------------
#
# « 6,30 % du montant des commissions […] de l'année civile précédente »
# (décret n° 67-1169, article 2), la commission reconstituée du revenu par le
# facteur de la section (`assiette_facteur_revenu`) ; la première année, depuis
# 2012, « déterminée sur la base du plafond annuel prévu à l'article L. 241-3 »
# (décret n° 67-1169, article 2, dernier alinéa, LEGIARTI000024744283). Part de l'agent :
# `part_salariale`, le reste étant à la charge des compagnies.

PLAFOND = {2015: 38_040.0, 2016: 38_616.0, 2017: 39_228.0}  # arrêtés annuels du plafond


@pytest.fixture(scope="module")
def compte():
    from facade import ConstructeurCompte, Simulateur
    from retraite_notionnelle import Parametres
    from retraite_notionnelle.config import PartCotisation

    simulateur = Simulateur()
    return ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, Parametres().avec(part_cotisation=PartCotisation.SALARIALE))


def _verse(compte, revenus: dict[int, float], annee: int) -> float:
    from facade import Carriere
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere(
        annee_naissance=1970, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=67,
        lignes=[AnneeCarriere(annee=a, affiliation="agent_general_assurance",
                              trimestres_valides=4, revenu=r) for a, r in revenus.items()])
    return dict(compte.cotisation_annuelle(carriere, annee).par_regime)[
        "cavamac_complementaire"]


def test_la_premiere_annee_cotise_sur_le_plafond_et_la_suivante_sur_ses_commissions(compte):
    """Agent général depuis le 1er janvier 2015, 20 000 € de revenu en 2015,
    30 000 € en 2016 : en 2015, le plafond entier ; en 2016, les commissions
    de 2015, 20 000 × 2,387 = 47 740 €, au taux de 2016."""
    ligne = _cotisation_au(2016)
    taux, part = ligne["taux_cotisation_retraite"], ligne["part_salariale"]
    revenus = {2015: 20_000.0, 2016: 30_000.0}
    assert _verse(compte, revenus, 2015) == pytest.approx(PLAFOND[2015] * taux * part, rel=1e-6)
    assert _verse(compte, revenus, 2016) == pytest.approx(
        20_000.0 * 2.387 * taux * part, rel=1e-6)


# -- l'année de cessation est due entière ---------------------------------------
#
# « En cas de cessation de l'activité d'agent général d'assurance, la cotisation
# de l'exercice civile de cessation est due intégralement jusqu'au 31 décembre de
# l'année de cessation » (statuts de 2011, article 6, JORFARTI000024270173, en
# vigueur le 1er juillet 2011, JORFARTI000024270156 ; repris mot pour mot par les
# statuts généraux, titre III, article 3, dans les textes que la caisse publie à
# effet du 1er juillet 2026). Les statuts d'avant ne sont pas lus : avant le
# 1er juillet 2011, l'année de cessation est due entière aussi, la seule
# hypothèse que le modèle fait sur ces statuts, comme pour la règle d'âge
# (Q106 : recommandation du lot retenue le 5 décembre 2026, déclarée). L'année
# où l'agent commence, elle, reste au prorata (décret n° 67-1169, article 2).


def _carriere_d_agent(naissance: int, age: float, fin: int, fraction_finale: float = 1.0,
                      suite: str | None = None):
    from facade import Carriere
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    lignes = [AnneeCarriere(annee=a, affiliation="agent_general_assurance",
                            revenu=40_000.0 * (fraction_finale if a == fin else 1.0),
                            fraction_annee=fraction_finale if a == fin else 1.0)
              for a in range(1990, fin + 1)]
    if suite is not None:
        lignes.append(AnneeCarriere(annee=fin + 1, affiliation=suite, revenu=30_000.0))
    return Carriere(annee_naissance=naissance, mois_naissance=1, jour_naissance=15,
                    sexe="H", lignes=lignes, age_liquidation=age)


def _points_inscrits(carriere) -> dict[int, float]:
    """Les points que le scénario 1 inscrit au compte de la CAVAMAC, année par
    année."""
    from facade import Simulateur, releve

    droits = releve.construire(Simulateur().scenario_actuel, carriere).droits
    return {annee: points for code, annee, points, *_ in droits.points
            if code == "cavamac_complementaire"}


def _rapport(carriere, annee: int) -> float:
    """Les points de l'année sur ceux d'avant : mêmes commissions de 40 000 €
    l'année précédente, même période de la fiche, le rapport ne garde que celui
    des prix d'achat et la part de l'année cotisée."""
    points = _points_inscrits(carriere)
    return points[annee] / points[annee - 1]


@pytest.mark.parametrize("naissance,annee", [(1950, 2016), (1960, 2026)])
def test_l_annee_ou_l_agent_cesse_au_1er_juillet_est_cotisee_entiere(naissance, annee):
    """Parti en juillet, il doit l'année entière, et ses commissions de l'année
    d'avant lui ouvrent le droit d'une année pleine, comme s'il avait exercé
    jusqu'au 31 décembre."""
    age_de_juillet = annee - naissance + 5 / 12
    partiel = _carriere_d_agent(naissance, age_de_juillet, annee)
    assert str(partiel.date_liquidation) == f"juillet {annee}"
    entier = _carriere_d_agent(naissance, age_de_juillet + 0.5, annee)
    assert str(entier.date_liquidation) == f"janvier {annee + 1}"
    assert _rapport(partiel, annee) == pytest.approx(_rapport(entier, annee), rel=1e-9)


@pytest.mark.parametrize("naissance,age,mois", [
    (1934, 66 + 5 / 12, "juillet 2000"),   # statuts d'avant 2011, supposés
    (1944, 66 + 5 / 12, "juillet 2010"),   # statuts d'avant 2011, supposés
    (1945, 66 + 5 / 12, "juillet 2011"),   # cessé le 30 juin 2011
    (1945, 66 + 6 / 12, "août 2011"),      # cessé le 31 juillet 2011
    (1945, 66 + 8 / 12, "octobre 2011"),   # cessé le 30 septembre 2011
])
def test_l_annee_entiere_vaut_avant_2011_aussi(naissance, age, mois):
    annee = int(mois.split()[1])
    partiel = _carriere_d_agent(naissance, age, annee)
    assert str(partiel.date_liquidation) == mois
    entier = _carriere_d_agent(naissance, annee - naissance + 11 / 12, annee)
    assert _rapport(partiel, annee) == pytest.approx(_rapport(entier, annee), rel=1e-9)


def test_le_compte_porte_la_cotisation_entiere_de_l_annee_de_cessation(compte):
    """Agent jusqu'au 30 juin 2016, salarié en 2017 : il verse en 2016 la
    cotisation entière sur ses commissions de 2015, 40 000 × 2,387 € au taux
    de 2016, sa part seule."""
    ligne = _cotisation_au(2016)
    carriere = _carriere_d_agent(1960, 67.0, 2016, fraction_finale=0.5,
                                 suite="salarie_prive")
    verse = dict(compte.cotisation_annuelle(carriere, 2016).par_regime)[
        "cavamac_complementaire"]
    assert verse == pytest.approx(
        40_000.0 * 2.387 * ligne["taux_cotisation_retraite"] * ligne["part_salariale"],
        rel=1e-6)


def test_l_annee_ou_l_agent_commence_reste_au_prorata_de_ses_mois(compte):
    """Nommé le 1er juillet 2016 : la moitié du plafond de 2016 (décret
    n° 67-1169, article 2, dernier alinéa), l'année de cessation n'y change
    rien."""
    from facade import Carriere
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    ligne = _cotisation_au(2016)
    carriere = Carriere(
        annee_naissance=1970, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=67,
        lignes=[AnneeCarriere(annee=2016, affiliation="agent_general_assurance",
                              revenu=20_000.0, fraction_annee=0.5),
                AnneeCarriere(annee=2017, affiliation="agent_general_assurance",
                              revenu=40_000.0)])
    verse = dict(compte.cotisation_annuelle(carriere, 2016).par_regime)[
        "cavamac_complementaire"]
    assert verse == pytest.approx(
        PLAFOND[2016] * 0.5 * ligne["taux_cotisation_retraite"] * ligne["part_salariale"],
        rel=1e-6)


def test_une_demi_annee_entre_deux_annees_d_agent_n_est_pas_une_cessation(compte):
    """Agent en 2015, six mois en 2016, agent encore en 2017 : rien ne dit que
    l'activité a cessé en 2016, l'année garde le prorata de ses mois."""
    from facade import Carriere
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    ligne = _cotisation_au(2016)
    carriere = Carriere(
        annee_naissance=1960, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=67,
        lignes=[AnneeCarriere(annee=2015, affiliation="agent_general_assurance",
                              revenu=40_000.0),
                AnneeCarriere(annee=2016, affiliation="agent_general_assurance",
                              revenu=20_000.0, fraction_annee=0.5),
                AnneeCarriere(annee=2017, affiliation="agent_general_assurance",
                              revenu=40_000.0)])
    verse = dict(compte.cotisation_annuelle(carriere, 2016).par_regime)[
        "cavamac_complementaire"]
    assert verse == pytest.approx(
        40_000.0 * 0.5 * 2.387 * ligne["taux_cotisation_retraite"] * ligne["part_salariale"],
        rel=1e-6)


# -- seule la part statutaire ouvre des droits (D1) -------------------------------
#
# « La majoration de cotisation afférente à la fraction du taux d'appel excédant
# 100 p. 100 n'ouvre pas de droit supplémentaire » (décret n° 92-1372, article
# 1er, JORFARTI000002156089, en vigueur le 1er janvier 1993), redit à chaque taux
# d'appel depuis. Les droits sont ceux des 6,30 % statutaires, au coefficient de
# référence que la caisse fixe pour « maintenant ainsi le taux de rendement du régime à 5,04 % » :
# 0,3829 / 7,597 en 2023, 0,3994 / 7,9246 en 2024, 0,4123 / 8,1806 en 2026. Le
# modèle portait toute la cotisation versée, à un rendement par euro versé
# reconstitué année par année (Q17, D1 : recommandation du lot retenue le
# 5 décembre 2026, déclarée, question posée à la caisse). Depuis juillet 2011,
# la lettre le dit : « CA désigne le montant de la cotisation génératrice de
# droits » (règlement de 2026, article 1er ; statuts de 2011, article 10).


@pytest.mark.parametrize("annee", [1992, 1993, 2000, 2001, 2002, 2010, 2015])
def test_seule_la_part_statutaire_de_6_30_ouvre_des_droits(annee):
    """Agent de 1990 à 2015, 40 000 € de revenu l'an : chaque année achète, au
    coefficient de référence de l'année, les points des commissions de l'année
    d'avant, 40 000 × 2,387 €, aux 6,30 % statutaires, quel que soit le taux
    d'appel."""
    carriere = _carriere_d_agent(1950, 66.0, 2015)
    assert str(carriere.date_liquidation) == "février 2016"
    assert _points_inscrits(carriere)[annee] * _coefficients_de_reference()[annee] == (
        pytest.approx(40_000.0 * 2.387 * 0.063, rel=1e-6))


def _coefficients_de_reference() -> dict[int, float]:
    """Le prix d'achat du point de chaque année, à la table."""
    import csv

    with open(RACINE_DONNEES / "reference/regimes/valeurs_point.csv", encoding="utf-8") as table:
        return {int(ligne["annee"]): float(ligne["valeur"])
                for ligne in csv.DictReader(t for t in table if not t.startswith("#"))
                if (ligne["regime"], ligne["mesure"]) == (
                    "cavamac_complementaire", "salaire_reference")}


@pytest.mark.parametrize("annee,coefficient,service", [
    # Direction de la sécurité sociale et CNAVPL, séance du COR du 8 avril 2009,
    # documents n° 11 bis (« 6,46 », et 334,43 points pour 34 308 € à 6,30 %) et
    # n° 11, annexe 5 (« 0,326 »).
    (2009, 34_308 * 0.063 / 334.43, 0.326),
    # COR, séance du 20 décembre 2018, document n° 7.
    (2018, 6.966, 0.3511),
    # Fiches des paramètres de la caisse.
    (2023, 7.597, 0.3829), (2024, 7.9246, 0.3994), (2026, 8.1806, 0.4123),
])
def test_le_coefficient_de_reference_et_la_valeur_de_service_sont_ceux_de_la_caisse(
        annee, coefficient, service):
    """« Maintenant ainsi le taux de rendement du régime à 5,04 % » : les deux
    grandeurs publiées de cinq exercices, et leur rapport."""
    assert _coefficients_de_reference()[annee] == pytest.approx(coefficient, rel=1e-4)
    assert round(service / coefficient, 4) == 0.0504


@pytest.mark.parametrize("annee", [2028, 2040])
def test_le_rendement_de_5_04_ne_sert_plus_qu_apres_le_dernier_prix_publie(annee):
    """0,4123 € de valeur de service pour 8,1806 € de coefficient de référence en
    2026 : 5,04 %, que le modèle prolonge après 2027, le dernier exercice dont la
    caisse a publié les paramètres."""
    assert max(_coefficients_de_reference()) == 2027
    from retraite_notionnelle.donnees.tables_du_droit import Rendements

    assert round(0.4123 / 8.1806, 4) == 0.0504
    rendement, _ = Rendements(RACINE_DONNEES).rendement("cavamac_complementaire", annee)
    assert rendement == pytest.approx(0.0504)


# -- le capital unique sous 1 500 points (D3) ------------------------------------
#
# « Lorsqu'à la cessation de son activité un adhérent est titulaire de moins de
# 1 500 points de retraite dans le présent régime, la caisse lui verse en une
# seule fois un capital égal à dix-huit fois le montant annuel de la pension de
# retraite complémentaire correspondant au nombre de points de retraite acquis
# dans le présent régime. Ce versement unique et libératoire est effectué […] au
# plus tôt lorsqu'il atteint l'âge requis pour l'obtention d'une pension de
# retraite complémentaire à taux plein » (statuts de 2011, article 21,
# JORFARTI000024270173, en vigueur le 1er juillet 2011 ; règlement de 2026,
# article 10, JORFARTI000054436046, mot pour mot). Les points « acquis » sont
# ceux du compte, avant le coefficient de minoration ou de prorogation de
# l'article 16 et la majoration de 10 % pour trois enfants de l'article 18 : le
# seuil se compte sans elle, et le capital aussi (Q19, D3 : recommandation du
# lot retenue le 5 décembre 2026, déclarée, question posée à la caisse). Le
# capital, versé à l'âge du taux plein, ne porte aucune minoration.
# Avant le 1er juillet 2011, un remboursement existait (question écrite
# n° 56297, 2001), dont ni le seuil ni la formule ne sont lus : la pension reste
# servie.


def _agent_quelques_annees(naissance: int, age: float, fin: float = 42.0,
                           enfants: int = 0, niveau: float = 0.5):
    """Salarié dès 22 ans, agent général de 40 ans à `fin` à `niveau` fois le
    salaire moyen, salarié ensuite."""
    from facade import Carriere, Simulateur
    from retraite_notionnelle.types_du_pont.carriere import Metier

    simulateur = Simulateur()
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", nombre_enfants=enfants,
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=22.0,
                        niveau_salaire=1.0),
                 Metier(affiliation="agent_general_assurance", age_debut=40.0,
                        niveau_salaire=niveau),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=fin,
                        niveau_salaire=1.0)],
        age_liquidation=age, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (cavamac,) = [p for p in resultat.pensions_par_regime
                  if p.regime == "cavamac_complementaire"]
    return cavamac


def test_deux_ans_d_agent_general_ne_laissent_qu_un_capital_de_dix_huit_annuites():
    """Né en 1959, agent général de 40 à 42 ans, parti à 67 ans en 2026 :
    quelques centaines de points, dix-huit fois la pension annuelle, une fois."""
    cavamac = _agent_quelques_annees(1959, 67.0)
    assert 0.0 < cavamac.montant < 1_500 * 0.4123
    assert cavamac.capital == pytest.approx(18 * cavamac.montant, rel=1e-9)
    assert "capital unique" in cavamac.detail


def test_le_capital_ne_porte_pas_la_minoration_du_depart_a_62_ans():
    """Parti à 62 ans, sa pension est minorée de 25 % ; le capital, versé à
    l'âge du taux plein, est celui de ses points acquis : la pension divisée
    par 0,75, dix-huit fois."""
    cavamac = _agent_quelques_annees(1959, 62.0)
    assert "0.7500" in cavamac.detail
    assert cavamac.capital == pytest.approx(18 * cavamac.montant / 0.75, rel=1e-9)
    assert "au plus tôt à l'âge du taux plein" in cavamac.detail


def test_le_capital_ne_porte_pas_la_majoration_pour_trois_enfants():
    """Trois enfants majorent les points de 10 % (article 18) : le capital ne
    la compte pas, il est celui de l'agent sans enfant."""
    sans = _agent_quelques_annees(1959, 67.0)
    avec = _agent_quelques_annees(1959, 67.0, enfants=3)
    assert avec.capital == pytest.approx(sans.capital, rel=1e-9)


def test_le_seuil_se_compte_sans_la_majoration_pour_trois_enfants():
    """Agent de 40 à 45 ans : entre 1 500 / 1,1 et 1 500 points acquis, plus de
    1 500 avec la majoration de 10 % ; comptés sans elle, ils restent sous le
    seuil (Q19, D3), et le capital vient."""
    cavamac = _agent_quelques_annees(1959, 67.0, fin=45.0, enfants=3, niveau=0.47)
    assert 1_500 / 1.1 * 0.4123 < cavamac.montant < 1_500 * 0.4123
    assert cavamac.capital == pytest.approx(18 * cavamac.montant, rel=1e-9)


def test_le_capital_ne_porte_pas_la_prorogation_du_depart_differe():
    """Né en 1950, parti à 66 ans : une année pleine différée au-delà de 65 ans
    majore la pension de 5 % (article 16) ; le capital est celui des points
    acquis, la pension divisée par 1,05, dix-huit fois."""
    cavamac = _agent_quelques_annees(1950, 66.0)
    assert "1.0500" in cavamac.detail
    assert cavamac.capital == pytest.approx(18 * cavamac.montant / 1.05, rel=1e-9)


def test_dix_ans_d_agent_general_ouvrent_la_pension():
    """Agent de 40 à 50 ans : plus de 1 500 points, la pension est servie."""
    cavamac = _agent_quelques_annees(1959, 67.0, fin=50.0)
    assert cavamac.montant > 1_500 * 0.4123
    assert cavamac.capital is None


def test_avant_juillet_2011_aucun_seuil_n_est_lu():
    """Né en 1940, parti à 67 ans en 2007 : les statuts d'avant 2011 ne sont
    pas lus, la pension reste servie."""
    cavamac = _agent_quelques_annees(1940, 67.0)
    assert cavamac.montant > 0.0
    assert cavamac.capital is None


def _verser(points: float):
    from facade import Simulateur, completer
    from retraite_notionnelle.donnees.chargement import Fiabilite
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
    from retraite_notionnelle.types_du_pont.droit import PensionRegime

    simulateur = Simulateur()
    carriere = simulateur.carriere_releve(
        annee_naissance=1959, sexe="H", age_liquidation=67.0, jour_naissance=15,
        releve=[LigneRelevee(annee=2000, affiliation="agent_general_assurance",
                             revenu=20_000.0)])
    pensions = [PensionRegime("cavamac_complementaire", points * 0.4123, "points", "",
                              Fiabilite.HAUTE)]
    completer.verser_en_capital(simulateur.scenario_actuel, carriere, pensions, [], {})
    return pensions[0]


def test_1_499_points_sont_verses_en_capital():
    """1 499 points à 0,4123 € en 2026 : 618,04 € par an, 11 124,68 € une fois."""
    assert _verser(1_499).capital == pytest.approx(18 * 1_499 * 0.4123)


def test_1_500_points_ouvrent_la_pension():
    """« moins de 1 500 points » : 1 500 points servent la pension."""
    assert _verser(1_500).capital is None
