"""Le régime des gérants de débits de tabac (RAVGDT) : ses fiches citent les
arrêtés lus au Journal officiel, que LEGI ne consolide pas, dans leur
transcription (``data/reference/textes/apportes/``). Chaque passage cité
« … » s'y retrouve mot pour mot, aux blancs près."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
REGLES = RACINE / "data" / "reference" / "regles"
APPORTES = RACINE / "data" / "reference" / "textes" / "apportes"
FICHES = ["ravgdt_age_et_reduction", "ravgdt_cotisation", "ravgdt_rente_ou_capital",
          "ravgdt_reversion"]


def _plat(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("’", "'")).strip()


def _corps(cle: str) -> str:
    texte = (APPORTES / f"{cle}.md").read_text(encoding="utf-8")
    return _plat(texte.split("\n---\n", 1)[1])


def _citations_des_transcriptions(nom: str):
    fiche = yaml.safe_load((REGLES / f"{nom}.yaml").read_text(encoding="utf-8"))
    for version in fiche["versions"]:
        for texte in version.get("textes") or []:
            if (APPORTES / f"{texte['id']}.md").is_file():
                for passage in re.findall(r"«\s*(.+?)\s*»", _plat(texte.get("citation") or "")):
                    yield version["id"], texte["id"], passage


@pytest.mark.rapide
@pytest.mark.parametrize("nom", FICHES)
def test_chaque_passage_cite_d_un_arrete_lu_au_journal_officiel_y_est(nom):
    citations = list(_citations_des_transcriptions(nom))
    assert citations, f"{nom} ne cite aucune transcription"
    absents = [(v, cle, p[:60]) for v, cle, p in citations
               if _plat(p.replace("[…]", "")) not in _corps(cle) and
               not all(_plat(m) in _corps(cle) for m in p.split("[…]") if m.strip())]
    assert absents == []


@pytest.mark.rapide
@pytest.mark.parametrize("nom", FICHES)
def test_les_versions_se_suivent_sans_trou_ni_chevauchement(nom):
    fiche = yaml.safe_load((REGLES / f"{nom}.yaml").read_text(encoding="utf-8"))
    (date,) = fiche["dates_qui_decident"]
    bornes = [version["bornes"][date] for version in fiche["versions"]]
    assert bornes[-1][1] is None
    for (_, fin), (debut, _) in zip(bornes, bornes[1:]):
        assert fin == debut


#: Les décrets du taux de 2005 à 2010, lus au Journal officiel : chacun dit
#: sa date d'application, ou, sans elle, vaut le lendemain de sa publication.
DECRETS_DU_TAUX = {
    "remise_de_l_article_570": {"JORFTEXT000000266426", "JORFTEXT000017762830"},
    "taux_par_produit": {"JORFTEXT000020284206", "JORFTEXT000021574282", "JORFTEXT000023335026"},
}


@pytest.mark.rapide
@pytest.mark.parametrize("version", sorted(DECRETS_DU_TAUX))
def test_les_taux_de_2006_a_2016_sont_lus_dans_leurs_decrets(version):
    fiche = yaml.safe_load((REGLES / "ravgdt_cotisation.yaml").read_text(encoding="utf-8"))
    (lue,) = [v for v in fiche["versions"] if v["id"] == version]
    cites = {texte["id"].rsplit("/", 1)[-1] for texte in lue["textes"]}
    assert lue["statut"] == "lue" and DECRETS_DU_TAUX[version] <= cites


# --- Le moteur : la cotisation du gérant depuis 2006 ------------------------------

#: Le taux du gérant, en pour cent de la remise, de chaque année depuis 2006 (décret
#: n° 63-1104, article 2, rédactions de LEGIARTI000006775419 à LEGIARTI000048725388 ;
#: fiche ravgdt_cotisation) : 2 % en 2006 et 2007, puis celui des « autres produits du
#: tabac » de 2008 à 2016, le taux unique de 2017 à 2022, celui du continent depuis
#: 2023. Chaque date du texte en cours d'année est rendue au 1er janvier le plus proche
#: (fiche, approximations) : 1,984 % en 2008, 1,958 % en 2009, 1,586 % en 2023.
TAUX_DU_GERANT = {2006: 2.0, 2007: 2.0, 2008: 1.984, 2009: 1.958, 2010: 1.930,
                  2011: 1.90, 2012: 1.876, 2013: 1.852, 2014: 1.831, 2015: 1.820,
                  2016: 1.809, 2017: 1.695, 2018: 1.660, 2019: 1.610, 2020: 1.610,
                  2021: 1.610, 2022: 1.594, 2023: 1.586, 2024: 1.570, 2025: 1.555}


@pytest.fixture(scope="module")
def simulateur():
    import sys
    sys.path.insert(0, str(RACINE / "tests"))
    from facade import Simulateur
    return Simulateur()


def _carriere(simulateur, remises: dict[int, float], naissance=1961, age=65.0):
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
    return simulateur.carriere_releve(
        naissance, "F", [LigneRelevee(annee, "gerant_debit_tabac", montant)
                         for annee, montant in sorted(remises.items())], age)


@pytest.mark.rapide
def test_le_gerant_cotise_au_taux_du_decret_depuis_2006(simulateur):
    """À 40 000 € de remises en 2025, « 1,555 % » sur le continent : 622,00 €, non
    800,00 € (fiche ravgdt_cotisation, version continent_et_corse)."""
    carriere = _carriere(simulateur, {annee: 40_000.0 for annee in TAUX_DU_GERANT})
    cotise = {annee: dict(simulateur.constructeur.cotisation_annuelle(
        carriere, annee).par_regime)["gerants_debits_tabac"] for annee in TAUX_DU_GERANT}
    assert cotise[2025] == pytest.approx(622.00)
    assert cotise == {annee: pytest.approx(400.0 * taux)
                      for annee, taux in TAUX_DU_GERANT.items()}


# --- Le moteur : les points depuis l'exercice 2005 ---------------------------------

#: La valeur d'achat du point de chaque exercice (arrêté du 13 novembre 1963, article
#: 14, rédactions de LEGIARTI000006787881 à LEGIARTI000053322968) : l'exercice N prend
#: la valeur fixée au 1er janvier N + 1 ; l'exercice 2020, 4,14 €, fixée « A compter du
#: 1er juin 2021 » (fiche ravgdt_allocation_viagere, lecture choisie).
VALEUR_D_ACHAT = {2005: 3.59, 2006: 3.59, 2007: 3.59, 2008: 3.59, 2009: 3.59, 2010: 3.59,
                  2011: 3.59, 2012: 3.59, 2013: 3.65, 2014: 3.67, 2015: 3.71, 2016: 3.80,
                  2017: 3.80, 2018: 3.93, 2019: 4.06, 2020: 4.14, 2021: 4.24, 2022: 4.31,
                  2023: 4.54, 2024: 4.86, 2025: 4.94}


def _remises_corrigees(remises: float) -> float:
    """« A compter de l'exercice 2005, la fraction des remises jusqu'à 8 100 Euros est
    comptée en totalité », de 8 101 à 16 100 € pour les deux tiers, de 16 101 à
    38 800 € pour la moitié, au-delà pour le tiers (article 15, LEGIARTI000006787889)."""
    tranches = [(0.0, 8100.0, 1.0), (8100.0, 16100.0, 2 / 3), (16100.0, 38800.0, 0.5),
                (38800.0, float("inf"), 1 / 3)]
    return sum(max(0.0, min(remises, haut) - bas) * part for bas, haut, part in tranches)


def _pension_du_regime(simulateur, carriere) -> float:
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return sum(p.montant for p in resultat.pensions_par_regime
               if p.regime == "gerants_debits_tabac")


@pytest.mark.rapide
def test_les_points_d_un_exercice_sont_ses_remises_corrigees_sur_cent_valeurs_d_achat(
        simulateur):
    """« Remises corrigées/100 x valeur d'achat du point » (article 14) : 20 000 € de
    remises font 15 383,33 € de remises corrigées, 31,14 points en 2025 à 4,94 €. Le
    cas 1 du dossier : 21 exercices de 2005 à 2025 à 20 000 €, 832,14 points ; née en
    janvier 1961, partie à 65 ans en 2026 avant le 1er juillet, servie 2,42 € le point
    (article 14, III, LEGIARTI000051926359) : 2 013,77 € par an, non 5 024,46 €."""
    assert _remises_corrigees(20_000.0) == pytest.approx(15_383.33, abs=0.005)
    points = sum(_remises_corrigees(20_000.0) / (100 * achat)
                 for achat in VALEUR_D_ACHAT.values())
    assert points == pytest.approx(832.14, abs=0.005)
    carriere = _carriere(simulateur, {annee: 20_000.0 for annee in VALEUR_D_ACHAT})
    assert _pension_du_regime(simulateur, carriere) == pytest.approx(points * 2.42, abs=0.01)


# --- Le moteur : la réduction de soixante à soixante-cinq ans ---------------------

@pytest.mark.rapide
@pytest.mark.parametrize("age, reduction", [(60, 0.23), (61, 0.19), (62, 0.15), (63, 0.11),
                                            (64, 0.06), (65, 0.0)])
def test_l_allocation_prise_avant_soixante_cinq_ans_est_reduite_selon_l_age(
        simulateur, age, reduction):
    """« une réduction sur l'allocation viagère de : 23 % » entre soixante et
    soixante et un ans, 19 %, 15 %, 11 % et 6 % entre soixante-quatre et soixante-cinq
    (arrêté du 13 novembre 1963, article 11, rédaction de 1987, LEGIARTI000006787867,
    que gardent celles de 1991 et de 2018). Le cas 2 du dossier : née en janvier 1963,
    21 exercices à 20 000 € de 2005 à 2025, partie à 63 ans : 2 013,77 € réduits de
    11 %, 1 792,26 € par an. Les autres âges, sur la même carrière née en 1963 - (age
    - 60), pour un départ avant le 1er juillet 2026."""
    points = sum(_remises_corrigees(20_000.0) / (100 * achat)
                 for achat in VALEUR_D_ACHAT.values())
    naissance = 1963 - (age - 63)
    carriere = _carriere(simulateur, {annee: 20_000.0 for annee in VALEUR_D_ACHAT},
                         naissance=naissance, age=float(age))
    attendu = points * 2.42 * (1 - reduction)
    if age == 63:
        assert attendu == pytest.approx(1_792.26, abs=0.01)
    assert _pension_du_regime(simulateur, carriere) == pytest.approx(attendu, abs=0.01)


# --- Le moteur : la rente ou le capital, depuis 2006 -------------------------------

def _points_des_exercices(annees, remises: float) -> float:
    return sum(_remises_corrigees(remises) / (100 * VALEUR_D_ACHAT[annee]) for annee in annees)


def _pension_tabac(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return next(p for p in resultat.pensions_par_regime if p.regime == "gerants_debits_tabac")


@pytest.mark.rapide
def test_de_sept_a_quinze_ans_la_rente_est_proratisee_en_quinziemes(simulateur):
    """« les gérants dont le compte est crédité d'une durée de service comprise entre 7
    et 15 ans et d'un nombre de points supérieur à 300 » : « le nombre de points
    accumulés multiplié par autant de quinzièmes d'années de service accomplies et par
    la valeur de service du point » (arrêté du 13 novembre 1963, article 16, rédaction de
    l'arrêté du 21 décembre 2005, LEGIARTI000006787895). Le cas 3 du dossier : 11
    exercices de 2015 à 2025 à 40 000 €, 663,45 points, née en janvier 1961, partie à
    65 ans avant le 1er juillet 2026 : 663,45 × 11/15 × 2,42 € = 1 177,40 € par an."""
    annees = range(2015, 2026)
    points = _points_des_exercices(annees, 40_000.0)
    assert points == pytest.approx(663.45, abs=0.005)
    assert points * 11 / 15 * 2.42 == pytest.approx(1_177.40, abs=0.01)
    pension = _pension_tabac(simulateur, _carriere(
        simulateur, {annee: 40_000.0 for annee in annees}))
    assert pension.montant == pytest.approx(points * 11 / 15 * 2.42, abs=0.01)
    assert pension.capital is None


@pytest.mark.rapide
def test_avec_quinze_ans_la_rente_porte_sur_quatre_cents_points_au_moins(simulateur):
    """« au moins 15 ans de service et de moins de 400 points » : « l'allocation annuelle
    est calculée sur la base d'un minimum de 400 points multiplié par la valeur de
    service du point » (article 16, rédaction de 2005). Le cas 5 du dossier : 16
    exercices de 2005 à 2020 à 8 000 €, moins de 400 points : 400 × 2,42 € = 968,00 €."""
    annees = range(2005, 2021)
    assert _points_des_exercices(annees, 8_000.0) < 400
    pension = _pension_tabac(simulateur, _carriere(
        simulateur, {annee: 8_000.0 for annee in annees}))
    assert pension.montant == pytest.approx(968.00, abs=0.01)
    assert pension.capital is None


@pytest.mark.rapide
@pytest.mark.parametrize("annees, remises", [(range(2020, 2026), 20_000.0),
                                             (range(2016, 2026), 8_000.0)])
def test_sous_sept_ans_ou_sous_trois_cents_points_un_capital_de_dix_annuites(
        simulateur, annees, remises):
    """« Bénéficient d'une allocation en capital à versement unique, les gérants dont le
    compte est crédité d'une durée de service inférieure à 7 ans, quel que soit le
    nombre de points accumulés ou d'une durée de service comprise entre 7 et 15 ans et
    d'un nombre de points inférieur à 300 » : « dix fois le nombre de points accumulés
    multiplié par autant de quinzièmes d'années de service accomplies, par la valeur de
    service du point » (article 16, rédaction de 2005). Le cas 4 du dossier : 6
    exercices de 2020 à 2025 à 20 000 €, 205,81 points : 10 × 205,81 × 6/15 × 2,42 € =
    1 992,23 €. Puis 10 exercices de 2016 à 2025 à 8 000 €, moins de 300 points."""
    annees = list(annees)
    points = _points_des_exercices(annees, remises)
    assert points < 300
    capital = 10 * points * len(annees) / 15 * 2.42
    if len(annees) == 6:
        assert capital == pytest.approx(1_992.23, abs=0.01)
    pension = _pension_tabac(simulateur, _carriere(
        simulateur, {annee: remises for annee in annees}))
    assert pension.capital == pytest.approx(capital, abs=0.01)
    assert pension.montant == pytest.approx(capital / 10, abs=0.01)


@pytest.mark.rapide
def test_les_points_d_avant_2005_entrent_au_prorata_des_quinziemes(simulateur):
    """Les quinzièmes de l'article 16 (rédaction de 2005) valent pour tout le compte,
    les points d'avant l'exercice 2005 compris, que le modèle sert encore au rendement
    de la cotisation : 10 exercices de 1995 à 2004 à 20 000 €, née en janvier 1961,
    partie à 65 ans en 2026. Leur rente entière, au rendement, était de 3 015,43 € par
    an avant cette règle ; elle est servie aux 10/15 : 2 010,29 €."""
    pension = _pension_tabac(simulateur, _carriere(
        simulateur, {annee: 20_000.0 for annee in range(1995, 2005)}))
    assert "10/15" in pension.detail
    assert pension.montant == pytest.approx(3_015.43 * 10 / 15, abs=0.01)
    assert pension.capital is None


@pytest.mark.rapide
def test_une_date_d_effet_de_2005_garde_la_rente_entiere(simulateur):
    """Avant le 1er janvier 2006, l'article 16 n'a pas sa rédaction de 2005 : le
    moteur ne la lit pas et sert la rente de tous les points, sans prorata ni capital
    (née en janvier 1940, partie à 65 ans et neuf mois en 2005 après dix exercices de
    1995 à 2004)."""
    pension = _pension_tabac(simulateur, _carriere(
        simulateur, {annee: 20_000.0 for annee in range(1995, 2005)}, naissance=1940,
        age=65.75))
    assert pension.montant > 0 and "/15" not in pension.detail
    assert pension.capital is None
