"""La majoration de la pension des clercs de notaires qui cotisent au-delà de
soixante-cinq ans, puis de soixante-sept (fiche ``majoration_apres_age_crpcen``).

Décret n° 70-654 du 17 juillet 1970, article 2 (JO du 22 juillet, en vigueur
le 1er août), au § 2 de l'article 22 du décret n° 51-721 : « les assurés qui
ont atteint ce maximum et qui cessent leur activité après soixante-cinq ans
d'âge bénéficient d'une majoration de leur pension de 5 p. 100 pour chaque
année entière d'assurance postérieure à leur soixante-cinquième anniversaire,
dans la limite d'une bonification maximum de 25 p. 100 ». Le décret
n° 90-1215, article 85 (LEGIARTI000006775248, 30 décembre 1990), ajoute :
« L'âge de cessation d'activité est augmenté du nombre entier de trimestres
révolus depuis le dernier anniversaire, et le taux de bonification est, le
cas échéant, calculé au prorata ». Le décret n° 2011-1112 (LEGIARTI000024573564,
19 septembre 2011) porte l'âge à soixante-sept ans, abaissé à soixante-cinq
ans pour les nés avant 1957, puis de quatre mois par génération (IV). La
rédaction du 1er janvier 2025 (LEGIARTI000047909839) la garde.

Le modèle ne la servait pas : un clerc né en 1930, au maximum de 75 %, parti
à soixante-sept ans en 1997, avait 75 % ; le texte lui donne 75 % majorés de
10 %.

Les valeurs attendues sont posées à la main depuis le texte. Les assurés sont
nés le 15 janvier : l'âge est révolu en février, et la pension prend effet ce
mois-là. Les carrières commencent à vingt ans, sauf mention : le maximum de
75 % (150 trimestres avant 2008) est atteint avant soixante-cinq ans.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from retraite_notionnelle.config import RACINE_PROJET

from facade import Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

REGLES = Path(RACINE_PROJET) / "data" / "reference" / "regles"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _coefficient(simulateur: Simulateur, naissance: int, depart: float,
                 debut: int = 20) -> float:
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        affiliation="clerc_de_notaire", age_debut=debut, age_liquidation=depart)
    return simulateur.scenario_actuel.calculer(carriere).taux_liquidation / 0.75


@pytest.mark.parametrize("naissance, depart, attendu", [
    # Pension de février 1975 : trente-huit années depuis la création de la
    # caisse, en 1937, sous les quarante-deux du maximum de 70 % en
    # soixantièmes que le décret n° 70-654 fixe jusqu'au 1er février 1977 :
    # aucune majoration : le taux du maximum, 70 %, que les trente-huit
    # années proratisent (test des soixantièmes, plus bas).
    (1908, 67, 0.70 / 0.75),
    # Pension de février 1979 : quarante-deux années depuis 1937, au maximum
    # de 75 % en cinquantièmes du décret n° 77-44 ; février 1977 à février
    # 1979, deux années entières, 10 %.
    (1912, 67, 1.10),
    # Pension d'août 1982 : trente mois après soixante-cinq ans, deux années
    # ENTIÈRES ; le semestre de plus ne compte pas avant 1990.
    (1915, 67.5, 1.10),
    # Pension de février 1997 : deux années, 10 % (cas 14 de la préparation :
    # 22 500 € × 1,10 = 24 750 €).
    (1930, 67, 1.10),
    # Pension d'août 1997 : deux années et deux trimestres révolus, « au
    # prorata » depuis 1990, 12,5 %.
    (1930, 67.5, 1.125),
    # Pension de février 1996 : six années, 30 %, bornées à 25 %.
    (1925, 71, 1.25),
])
def test_cinq_pour_cent_par_annee_apres_soixante_cinq_ans(simulateur, naissance, depart,
                                                          attendu):
    assert _coefficient(simulateur, naissance, depart) == pytest.approx(attendu)


def _taux(simulateur: Simulateur, naissance: int, debut: int, depart: float) -> float:
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="F",
        affiliation="clerc_de_notaire", age_debut=debut, age_liquidation=depart)
    detail = next(p.detail for p in simulateur.scenario_actuel.calculer(carriere)
                  .pensions_par_regime if p.regime == "crpcen")
    taux, duree, requise = re.search(r"taux ([\d.]+)% × (\d+)/(\d+)", detail).groups()
    return float(taux) / 100 * int(duree) / int(requise)


@pytest.mark.parametrize("naissance, debut, attendu", [
    # Pension de février 1975, trente années depuis 1945 : 30/60 = 50 %, et non
    # les 120/150 × 75 % = 60 % de la règle de 1977.
    (1915, 30, 30 / 60),
    # Pension de février 1975, au travail depuis 1930 : trente-huit années
    # depuis 1937, 38/60 = 63,33 %, sous le maximum de 70 %.
    (1915, 15, 38 / 60),
    # Pension de février 1977, quarante années depuis 1937, sous la règle du
    # décret n° 77-44 (cinquantièmes, 75 %) : 75 %.
    (1917, 15, 0.75),
])
def test_de_1970_a_1977_la_pension_se_compte_en_soixantiemes_jusqu_a_70_pour_cent(
        simulateur, naissance, debut, attendu):
    """Décret n° 70-654 du 17 juillet 1970, article 2 (JO du 22 juillet 1970,
    en vigueur le 1er août), au § 2 de l'article 22 du décret n° 51-721 : « La
    pension est égale à autant de soixantièmes du salaire annuel fixé au
    paragraphe 4 ci-après que l'assuré compte d'années d'assurance, sans pouvoir
    dépasser 70 p. 100 dudit salaire. » Le décret n° 77-44 (en vigueur le 1er
    février 1977) passe aux cinquantièmes, jusqu'à 75 %. Le modèle servait les
    cinquantièmes depuis 1937."""
    assert _taux(simulateur, naissance, debut, 60) == pytest.approx(attendu)


def test_rien_sans_le_maximum(simulateur):
    """Entré à quarante ans, parti à soixante-sept en 1997 : vingt-sept
    années, 54 %, sous le maximum de 75 % ; « les assurés qui ont atteint ce
    maximum » seuls sont majorés. Le taux reste celui de la période."""
    assert _coefficient(simulateur, 1930, 67, debut=40) == pytest.approx(1.0)


def _taux_crpcen(simulateur: Simulateur, metiers: list, depart: float) -> str:
    carriere = simulateur.carriere_parcours(
        annee_naissance=1930, mois_naissance=1, jour_naissance=15, sexe="H",
        metiers=metiers, age_liquidation=depart)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return next(p.detail for p in resultat.pensions_par_regime if p.regime == "crpcen")


def test_seules_comptent_les_annees_cotisees_a_la_caisse(simulateur):
    """Clerc de dix-huit à cinquante-huit ans, quarante années, au maximum ;
    salarié du privé ensuite, jusqu'à soixante-sept ans. Il a cessé son
    activité de clerc avant soixante-cinq ans et n'a aucune « année entière
    de cotisation postérieure » à cet âge à la caisse : 75 %, sans
    majoration."""
    assert "taux 75.000%" in _taux_crpcen(simulateur, [
        Metier("clerc_de_notaire", 18, 1.0), Metier("salarie_prive_non_cadre", 58, 1.0)], 67)


def test_avant_1970_aucune_majoration():
    """De 1951 à 1970, une « bonification de retraite » du règlement
    intérieur, non publiée : la fiche n'en sert aucune. Aucune carrière du
    modèle n'atteint d'ailleurs le maximum avant 1974, ses services ne
    comptant que depuis 1937."""
    fiche = yaml.safe_load(
        (REGLES / "majoration_apres_age_crpcen.yaml").read_text("utf-8"))
    version = _version(fiche, "avant_le_decret_de_1970")
    assert version["contenu"]["parametres"]["par_annee"] == 0.0
    assert [str(b) for b in version["bornes"]["liquidation.date_effet"]] == ["None", "1970-08-01"]


def test_la_majoration_multiplie_la_surcote_de_2008(simulateur):
    """Né en 1945, pension d'août 2011. La surcote de l'article 85-1 :
    juillet à décembre 2008, deux trimestres à 0,75 % ; janvier 2009 à
    juillet 2011, trente et un mois, dix trimestres à 1,25 % : 14 %. Elle
    s'applique « au montant de la pension calculée en application du I de
    l'article 85 », que la majoration a déjà majorée : dix-huit mois depuis
    soixante-cinq ans, six trimestres, 7,5 %."""
    assert _coefficient(simulateur, 1945, 66.5) == pytest.approx(1.14 * 1.075)


def test_soixante_sept_ans_pour_les_nes_en_1962(simulateur):
    """Né en 1962, pension de février 2030 : la surcote compte les
    vingt-quatre trimestres d'après soixante-deux ans, tous au-delà des
    168 requis sur 192, 30 % ; la majoration, l'année d'après soixante-sept
    ans, 5 %. À soixante-sept ans pile, la surcote seule."""
    assert _coefficient(simulateur, 1962, 68) == pytest.approx(1.30 * 1.05)
    assert _coefficient(simulateur, 1962, 67) == pytest.approx(1.25)


def _version(fiche: dict, identifiant: str) -> dict:
    return next(v for v in fiche["versions"] if v["id"] == identifiant)


def test_la_fiche_porte_les_ages_par_generation_du_decret_de_2011():
    fiche = yaml.safe_load(
        (REGLES / "majoration_apres_age_crpcen.yaml").read_text("utf-8"))
    parametres = _version(fiche, "age_par_generation")["contenu"]["parametres"]
    assert parametres["age"] == 65
    assert [(g["depuis"], round(g["age"] * 12)) for g in parametres["age_par_generation"]] == [
        (1957, 65 * 12 + 4), (1958, 65 * 12 + 8), (1959, 66 * 12),
        (1960, 66 * 12 + 4), (1961, 66 * 12 + 8), (1962, 67 * 12)]
    assert [str(b) for b in _version(fiche, "soixante_dixiemes")["bornes"][
        "liquidation.date_effet"]] == ["1970-08-01", "1977-02-01"]
    assert _version(fiche, "soixante_dixiemes")["contenu"]["parametres"][
        "duree_du_maximum_trimestres"] == 168
    assert [str(b) for b in _version(fiche, "annees_entieres")["bornes"][
        "liquidation.date_effet"]] == ["1977-02-01", "1990-12-30"]
