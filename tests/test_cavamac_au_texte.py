"""La complémentaire des agents généraux d'assurance (CAVAMAC), au texte.

Préparé le 24 novembre 2026 hors du dépôt, intégré le 4 décembre (action 191) :
le fichier de régime seul, ses cotisations. Le taux d'appel qui n'ouvre pas de
droit, le capital unique et la longue carrière attendent le moteur et un choix
du propriétaire (D1 à D4 de la fiche). Chaque valeur attendue vient du texte,
sauf une lecture, D4, à confirmer : le décret n° 2001-864, publié le 22 septembre
2001 sans date d'effet, porté à l'exercice 2002, l'année 2001 restant à 127,5 %.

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
