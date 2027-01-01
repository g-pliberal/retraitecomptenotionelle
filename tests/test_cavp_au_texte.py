"""La complémentaire des pharmaciens, en répartition, au texte et à la caisse.

Préparé le 24 novembre 2026 hors du dépôt, intégré le 2 décembre (action 191).
Chaque valeur attendue vient d'une source, jamais du code :

- la cotisation de référence de chaque année, du décret qui la fixe depuis 2009, et
  la part répartie, « cinq fois la cotisation de référence » (statuts du 11 mai 2009,
  article 10 ; décret n° 49-580, article 2) ;
- la valeur de l'annuité, des mémentos et des chiffres clés de la caisse ;
- la pension, « le produit du nombre de trimestres de cotisations validés par la
  valeur d'un trimestre de retraite » (règlement du 10 juillet 2026, article 9), la
  valeur des nés jusqu'en 1952 « multipliée par 0,96 » (article 8), celle des nés de
  1953 à 1955 « majoré[e] de 2 % » sur la leur (statuts de 2011, article 12).
"""

from __future__ import annotations

import csv
import io

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import lire_fiche_de_regime
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

FICHE = RACINE_DONNEES / "reference" / "regimes" / "cavp_complementaire.yaml"
VALEURS = RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv"

#: La cotisation de référence, décret par décret (Journal officiel).
REFERENCE_PAR_DECRET = {
    2009: 944,   # décret n° 2009-1635, JORFARTI000021527908
    2010: 960,   # décret n° 2010-1253, JORFARTI000022941456
    2011: 976,   # décret n° 2011-674, JORFARTI000024192274
    2012: 1000,  # décret n° 2012-478, JORFARTI000025687504
    2013: 1020,  # décret n° 2013-1081, JORFARTI000028253988
    2014: 1040,  # décret n° 2014-1639, JORFARTI000029965978
    2015: 1060,  # décret n° 2015-1802, article 1er, JORFARTI000031733605
    2016: 1080,  # décret n° 2015-1802, article 2, JORFARTI000031733606
    2017: 1108,  # décret n° 2017-730, JORFARTI000034579624
    2018: 1136,  # décret n° 2017-730, article 2, JORFARTI000034579627
    2019: 1160,  # décret n° 2019-1484, JORFARTI000039684598
    2020: 1182,  # décret n° 2020-1738, JORFARTI000042760102
    2021: 1200,  # décret n° 2021-945, JORFARTI000043798498
    2022: 1232,  # décret n° 2022-1633, JORFARTI000046792893
    2023: 1306,  # décret n° 2023-1351, JORFARTI000048729109
    2024: 1376,  # décret n° 2024-1214, JORFARTI000050854377
    2025: 1423,  # décret n° 2025-1076, JORFARTI000052565553
}

#: La valeur de l'année validée des nés depuis 1956, que publie la caisse.
ANNUITE_A_TAUX_PLEIN_A_67_ANS = {
    2018: 275.61,   # COR, 20 décembre 2018, document n° 7
    2020: 286.754,  # conseil d'administration de 2019 : 11 972 € pour 167 trimestres
    2022: 294.84,   # chiffres clés 2022
    2023: 308.40,   # « Quelles revalorisations en 2023 ? »
    2024: 320.75,   # mémento 2024
    2025: 326.84,   # mémento 2025
    2026: 328.80,   # chiffres clés de juillet 2026
}

#: Celle des nés jusqu'en 1952, seule publiée avant 2018.
ANNUITE_DES_NES_AVANT_1953 = {
    2012: 254.00,  # guide pratique d'octobre 2012 : 10 414 € pour 41 annuités
    2013: 259.10,  # guide pratique d'octobre 2013
    2016: 264.58,  # mémento 2016
    2017: 264.58,  # mémento 2017
}


def _cotisation_au(annee: int) -> dict:
    (ligne,) = [
        ligne for ligne in lire_fiche_de_regime(FICHE)["cotisation"]
        if ligne["du"].year <= annee and (ligne.get("au") is None or annee < ligne["au"].year)
    ]
    return ligne


def _valeur_du_trimestre(annee: int) -> float:
    texte = "".join(l for l in VALEURS.read_text(encoding="utf-8").splitlines(keepends=True)
                    if not l.startswith("#"))
    (ligne,) = [r for r in csv.DictReader(io.StringIO(texte))
                if r["regime"] == "cavp_complementaire" and r["mesure"] == "valeur_service"
                and int(r["annee"]) == annee]
    return float(ligne["valeur"])


@pytest.mark.parametrize("annee,reference", sorted(REFERENCE_PAR_DECRET.items()))
def test_la_part_repartie_vaut_cinq_fois_la_reference_de_son_annee(annee, reference):
    ligne = _cotisation_au(annee)
    assert ligne["cotisation_forfaitaire_annee"] == annee
    assert ligne["cotisation_forfaitaire_euros"] == pytest.approx(5 * reference)


def test_la_cotisation_de_2026_est_appelee_a_105_4_pour_cent():
    """« 7 657 € » (la caisse) : cinq fois 1 453 €, au taux d'appel de 105,4 %
    (décret n° 2025-1076, JORFARTI000052565520), arrondis à l'euro."""
    ligne = _cotisation_au(2026)
    assert ligne["cotisation_forfaitaire_euros"] == round(5 * 1453 * 1.054)


def test_un_point_de_la_cavp_est_un_trimestre_valide():
    for ligne in lire_fiche_de_regime(FICHE)["cotisation"]:
        assert ligne["points_par_trimestre_valide"] == 1, ligne["du"]


@pytest.mark.parametrize("annee,annuite", sorted(ANNUITE_A_TAUX_PLEIN_A_67_ANS.items()))
def test_le_trimestre_vaut_le_quart_de_l_annee_publiee(annee, annuite):
    assert 4 * _valeur_du_trimestre(annee) == pytest.approx(annuite, abs=0.005)


@pytest.mark.parametrize("annee,annuite", sorted(ANNUITE_DES_NES_AVANT_1953.items()))
def test_avant_2018_la_serie_rend_la_valeur_des_nes_avant_1953(annee, annuite):
    assert 0.96 * 4 * _valeur_du_trimestre(annee) == pytest.approx(annuite, abs=0.005)


def test_la_caisse_sert_aux_nes_avant_1953_quatre_vingt_seize_centiemes():
    """264,58 € et 275,61 € en 2018, 275,28 € et 286,754 € en 2020 : un rapport
    de 0,96 (règlement de 2026, article 8), et non de 1/1,04 (statuts de 2011)."""
    assert 264.58 / 275.61 == pytest.approx(0.96, abs=5e-5)
    assert 275.28 / 286.754 == pytest.approx(0.96, abs=5e-5)
    assert 42.5 * 328.80 == pytest.approx(13974.0)  # « 13 974 € », juillet 2026


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


#: Un pharmacien né en janvier, entré à 25 ans, parti à l'âge dit : sa pension
#: commence au trimestre civil qui suit, et la caisse la compte de ses chiffres.
CAS = [
    (1952, 65.0, 40 * 264.58),         # 1er avril 2017 : 10 583,20 €, mémento 2017
    (1953, 66.0, 41 * 269.89 * 1.02),  # 1er avril 2019 : 11 286,80 €, mémento 2019
    (1955, 66.0, 41 * 279.41 * 1.02),  # 1er avril 2021 : 11 684,93 €, mémento 2021
    (1956, 67.0, 42 * 308.40),         # 1er avril 2023 : 12 952,80 €
    (1957, 67.0, 42 * 320.75),         # 1er avril 2024 : 13 471,50 €, mémento 2024
    (1958, 67.0, 42 * 326.84),         # 1er avril 2025 : 13 727,28 €, mémento 2025
    (1959, 67.0, 42 * 328.80),         # 1er avril 2026 : 13 809,60 €, juillet 2026
]


@pytest.mark.exterieure("COR, séance du 8 avril 2009, document n° 11 bis")
def test_avant_le_7_juin_2009_une_seule_valeur_pour_toutes_les_generations(simulateur):
    """Né en janvier 1943, entré à 30 ans, parti à 65 ans : 35 années, la
    « retraite forfaitaire acquise après 35 années de cotisation » de 2008, à
    207 € l'année (COR, 8 avril 2009, document n° 11 bis)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1943, sexe="H",
        metiers=[Metier(affiliation="pharmacien", age_debut=30.0, niveau_salaire=1.0)],
        age_liquidation=65.0, macro=simulateur.macro, mois_naissance=1)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (pension,) = [p for p in resultat.pensions_par_regime if p.regime == "cavp_complementaire"]
    assert pension.montant == pytest.approx(35 * 207.00, rel=1e-4)


def test_le_reglement_de_2026_sert_la_valeur_des_nes_depuis_1956(simulateur):
    """Né en juillet 1959, entré à 25 ans, parti à 67 ans : pension au
    1er octobre 2026, sous le règlement du 10 juillet 2026 (article 8),
    42 × 328,80 € (chiffres clés de juillet 2026)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1959, sexe="H",
        metiers=[Metier(affiliation="pharmacien", age_debut=25.0, niveau_salaire=1.0)],
        age_liquidation=67.0, macro=simulateur.macro, mois_naissance=7)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (pension,) = [p for p in resultat.pensions_par_regime if p.regime == "cavp_complementaire"]
    assert pension.montant == pytest.approx(42 * 328.80, rel=1e-4)


@pytest.mark.parametrize("naissance,age,servi", CAS)
def test_la_cavp_sert_ce_que_la_caisse_calcule(simulateur, naissance, age, servi):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="pharmacien", age_debut=25.0, niveau_salaire=1.0)],
        age_liquidation=age, macro=simulateur.macro, mois_naissance=1)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (pension,) = [p for p in resultat.pensions_par_regime if p.regime == "cavp_complementaire"]
    # 0,9792 = 1,02 × 0,96 pour les nés de 1953 à 1955 (statuts de 2011, article 12).
    assert pension.montant == pytest.approx(servi, rel=1e-4)


def test_les_statuts_de_2009_valent_du_7_juin_2009():
    """Les statuts approuvés par l'arrêté du 11 mai 2009, publié le 6 juin
    (JORFARTI000020694605), valent le lendemain : la ligne qui les sert ne
    s'ouvre pas au 1er janvier, et celle d'avant vaut jusqu'à la veille."""
    lignes = lire_fiche_de_regime(FICHE)["liquidation"]
    (i,) = [k for k, l in enumerate(lignes)
            if (l.get("textes") or {}).get("decote_annulee_par_la_duree", {}).get("id")
            == "JORFARTI000020694605"]
    assert str(lignes[i]["du"]) == "2009-06-07"
    assert str(lignes[i - 1]["au"]) == "2009-06-07"
