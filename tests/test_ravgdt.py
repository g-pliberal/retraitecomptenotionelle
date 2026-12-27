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
FICHES = ["ravgdt_age_et_reduction", "ravgdt_allocation_viagere", "ravgdt_cotisation",
          "ravgdt_rente_ou_capital", "ravgdt_reversion"]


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


# --- Le moteur : les points d'avant l'exercice 2005 --------------------------------

FRANCS_PAR_EURO = 6.55957

#: Les arrêtés qui récrivent l'article 15, par premier exercice : leur transcription du
#: Journal officiel. Celle de 1963 est lue dans LEGI (LEGIARTI000006787884) et sur le
#: fac-similé du 21 novembre 1963, p. 10376.
ARRETES_DES_TRANCHES = {
    1968: "arrete_1968_06_17_ravgdt", 1970: "arrete_1970_06_22_ravgdt",
    1972: "arrete_1972_08_08_ravgdt", 1975: "arrete_1974_10_18_ravgdt",
    1976: "arrete_1975_09_05_ravgdt", 1977: "arrete_1977_11_15_ravgdt",
    1978: "arrete_1978_07_18_ravgdt", 1981: "arrete_1981_07_23_ravgdt",
    1985: "arrete_1985_07_31_ravgdt", 1986: "arrete_1986_07_11_ravgdt",
    1988: "arrete_1988_11_07_ravgdt", 1990: "arrete_1990_10_10_ravgdt",
    1992: "arrete_1992_09_18_ravgdt", 1996: "arrete_1996_07_29_ravgdt"}
TRANCHES_DE_1963 = [(0, 5000, 1), (5000, 10000, 2 / 3), (10000, 20000, 1 / 2),
                    (20000, 30000, 1 / 3)]


def _francs(nombre: str) -> int:
    return int(re.sub(r"[ .\u00a0\u202f]", "", nombre))


def _tranches_de_l_arrete(cle: str):
    """Les tranches de l'article 15 qu'écrit la transcription ``cle`` : les limites et
    leurs coefficients, dans l'ordre, puis la règle des petites remises (seuil,
    majoration), ou None."""
    corps = _corps(cle)
    texte = corps[corps.index("Par remises corrigées"):]
    texte = texte[:texte.index("Les tranches ainsi définies")]
    nombre = r"(\d[\d .\u00a0\u202f]*\d)"
    petites = re.search(rf"inférieur à {nombre} F, il est compté pour moitié et majoré de "
                        rf"{nombre} F", texte)
    if petites:
        bornes = [_francs(re.search(rf"n'excédant pas {nombre} F", texte)[1])]
        bornes += [_francs(m[2]) for m in re.finditer(
            rf"fraction comprise en(?:tre)?(?: \[sic\])? {nombre}(?: F)? et {nombre} F", texte)]
        coefficients = [1, 2 / 3, 1 / 2, 1 / 3]
        assert re.findall(r"en totalité pour la|pour les deux tiers pour|pour la moitié pour|"
                          r"pour le tiers pour", texte) == [
            "en totalité pour la", "pour les deux tiers pour", "pour la moitié pour",
            "pour le tiers pour"]
    else:
        premiere = re.search(rf"n'excédant pas {nombre} F est comptée à raison de (\d+) p\. 100",
                             texte)
        bornes, coefficients = [_francs(premiere[1])], [int(premiere[2]) / 100]
        mots = {"en totalité": 1, "pour les deux tiers": 2 / 3, "pour la moitié": 1 / 2,
                "pour le tiers": 1 / 3}
        for m in re.finditer(rf"comprise entre {nombre} F et {nombre} F est comptée "
                             rf"({'|'.join(mots)})", texte):
            assert _francs(m[1]) == bornes[-1] + 1
            bornes.append(_francs(m[2]))
            coefficients.append(mots[m[3]])
    assert _francs(re.search(rf"tranche dépassant {nombre} F n'est pas prise", texte)[1]) \
        == bornes[-1]
    tranches = list(zip([0, *bornes[:-1]], bornes, coefficients, strict=True))
    return tranches, petites and (_francs(petites[1]), _francs(petites[2]))


def _bareme(annee: int):
    """Les tranches et la règle des petites remises de l'exercice, au texte."""
    redaction = max((debut for debut in ARRETES_DES_TRANCHES if debut <= annee), default=1963)
    if redaction == 1963:
        return TRANCHES_DE_1963, (500, 250)
    return _tranches_de_l_arrete(ARRETES_DES_TRANCHES[redaction])


def _corrigees_en_francs(annee: int, remises: float) -> float:
    """Les remises corrigées de l'article 15, en francs de l'exercice."""
    tranches, petites = _bareme(annee)
    if petites and remises < petites[0]:
        return remises / 2 + petites[1]
    return sum(max(0.0, min(remises, haut) - bas) * part for bas, haut, part in tranches)


def _prix_du_tabac() -> dict[int, float]:
    """L'indice du prix du tabac, 1962-2005 : la dépense des ménages à prix courants sur la
    dépense à prix chaînés (Insee, comptes nationaux, base 2020)."""
    lignes = (RACINE / "data/reference/macro/prix_du_tabac.csv").read_text(
        encoding="utf-8").splitlines()
    rangs = [ligne.split(",") for ligne in lignes if ligne[:1].isdigit()]
    return {int(annee): float(courants) / float(chaines) for annee, courants, chaines in rangs}


def _coefficient_de_reference(annee: int) -> float:
    """Le coefficient de l'article 14, en francs, estimé. Jusqu'en 1975, « en fonction du prix
    moyen de vente au détail des tabacs » seul, depuis 1 pour 1962, dont les points sont
    « 1 p. 100 » des remises corrigées (article 19) ; depuis l'exercice 1976, « et du taux
    moyen pondéré des remises » (arrêté du 5 septembre 1975), 8 % de 1976 à 2005 : la valeur
    d'achat de 2005, 3,59 €, ramenée par le prix du tabac."""
    prix = _prix_du_tabac()
    if annee < 1976:
        return prix[annee] / prix[1962]
    return 3.59 * FRANCS_PAR_EURO * prix[annee] / prix[2005]


def _points_d_avant_2005(annee: int, remises: float) -> float:
    """« (Remises corrigées x 1) / (100 x coefficient de référence) » (article 14,
    LEGIARTI000006787879), en francs, aux tranches de l'exercice."""
    return (_corrigees_en_francs(annee, remises * FRANCS_PAR_EURO)
            / (100 * _coefficient_de_reference(annee)))


@pytest.mark.rapide
def test_le_coefficient_de_reference_suit_le_prix_du_tabac():
    """La fiche porte, exercice par exercice de 1963 à 2004, le coefficient recalculé depuis
    les séries de l'Insee ; et le paquet de Gauloises, source indépendante, dit le même
    chemin : 1,25 F en 1962, 1,70 F en 1975, 5,28 F en 1988 (stats.fourastie-sauvy.org)."""
    fiche = yaml.safe_load((REGLES / "ravgdt_allocation_viagere.yaml").read_text(
        encoding="utf-8"))
    portes = {}
    for version in fiche["versions"]:
        portes |= (version["contenu"].get("parametres") or {}).get(
            "coefficient_de_reference_par_exercice", {})
    assert sorted(portes) == list(range(1963, 2005))
    assert portes == {annee: pytest.approx(_coefficient_de_reference(annee), abs=5e-5)
                      for annee in portes}
    prix = _prix_du_tabac()
    assert prix[1975] / prix[1962] == pytest.approx(1.70 / 1.25, rel=0.05)
    assert prix[1988] / prix[1962] == pytest.approx(5.28 / 1.25, rel=0.05)


@pytest.mark.rapide
@pytest.mark.parametrize("annee, remises, corrigees", [
    # 6 200 + 2/3 × 6 200 + 1/2 × 12 400 + 1/3 × 200 ; aux tranches de 1963, 15 000 F.
    (1970, 25_000, 16_600.0),
    # 1,2 × 2 880 + 4 320 + 2/3 × 2 800.
    (1975, 10_000, 9_642.67),
    # 1,3 × 4 700 + 11 800 + 2/3 × 16 500 + 1/2 × 46 200 + 1/3 × 20 800.
    (1981, 100_000, 58_943.33),
    # Au-delà de la dernière limite, plus rien : 5 000 + 3 333,33 + 5 000 + 3 333,33.
    (1963, 45_000, 16_666.67),
    # « inférieur à 500 F, il est compté pour moitié et majoré de 250 F ».
    (1963, 400, 450.0)])
def test_les_remises_corrigees_posees_a_la_main(annee, remises, corrigees):
    assert _corrigees_en_francs(annee, remises) == pytest.approx(corrigees, abs=0.005)


@pytest.mark.rapide
@pytest.mark.parametrize("annee", [1963, *ARRETES_DES_TRANCHES])
def test_la_fiche_porte_les_tranches_de_chaque_arrete(annee):
    """Les tranches de chaque rédaction de l'article 15, relues dans la transcription de
    l'arrêté, sont celles de la version de la fiche qui vaut à cet exercice."""
    fiche = yaml.safe_load((REGLES / "ravgdt_allocation_viagere.yaml").read_text(
        encoding="utf-8"))
    jour = f"{annee}-01-01"
    (version,) = [v for v in fiche["versions"]
                  if str(v["bornes"]["revenu.annee"][0] or "") <= jour
                  < str(v["bornes"]["revenu.annee"][1] or "9999")]
    parametres = version["contenu"]["parametres"]
    tranches, petites = _bareme(annee)
    assert [tuple(t) for t in parametres["tranches_des_remises_francs"][annee]] == [
        pytest.approx(t) for t in tranches]
    assert tuple(parametres.get("petites_remises_francs", {}).get(annee, ())) == (petites or ())
    assert {t["id"] for t in version["textes"]} >= {
        ARRETES_DES_TRANCHES.get(annee, "LEGIARTI000006787884")}


@pytest.mark.rapide
@pytest.mark.parametrize("remises", [20_000.0, 200_000.0])
def test_les_points_d_avant_2005_se_comptent_aux_tranches_de_leur_exercice(
        simulateur, remises):
    """Dix exercices de 1995 à 2004, née en janvier 1961, partie à 65 ans en 2026 : la
    première fraction compte pour 130 %, et rien ne compte au-delà de 670 800 F en 1995,
    de 719 800 F ensuite ; servis 2,42 € le point, aux 10/15 de l'article 16 (rédaction
    de 2005), qui vaut pour tout le compte."""
    points = sum(_points_d_avant_2005(annee, remises)
                 for annee in range(1995, 2005))
    pension = _pension_tabac(simulateur, _carriere(
        simulateur, {annee: remises for annee in range(1995, 2005)}))
    assert "10/15" in pension.detail
    assert pension.montant == pytest.approx(points * 2.42 * 10 / 15, rel=1e-4)
    assert pension.capital is None


@pytest.mark.rapide
def test_de_1963_a_2004_chaque_exercice_prend_ses_tranches(simulateur):
    """Quarante-deux exercices, les quinze rédactions de l'article 15, à des remises que
    chacune coupe : 3 000 € par an, né en janvier 1945, partie à 65 ans en 2010, servie
    2,05 € le point (fichier du régime, bloc servi)."""
    points = sum(_points_d_avant_2005(annee, 3_000.0)
                 for annee in range(1963, 2005))
    assert points > 400
    pension = _pension_tabac(simulateur, _carriere(
        simulateur, {annee: 3_000.0 for annee in range(1963, 2005)}, naissance=1945))
    assert pension.montant == pytest.approx(points * 2.05, rel=1e-4)


@pytest.mark.rapide
def test_les_petites_remises_sont_majorees_et_un_exercice_sans_remise_ne_l_est_pas(simulateur):
    """« inférieur à 500 F, il est compté pour moitié et majoré de 250 F » : 60 € de remises
    en 1965, 393,57 F, font 446,79 F corrigés. Un exercice sans remise ne fait pas de
    point : la majoration s'ajoute à des remises."""
    remises = {annee: 60.0 for annee in range(1963, 1968)} | {
        annee: 20_000.0 for annee in range(1985, 2005)}
    assert _corrigees_en_francs(1965, 60 * FRANCS_PAR_EURO) == pytest.approx(446.79, abs=0.005)
    points = sum(_points_d_avant_2005(annee, montant) for annee, montant in remises.items())
    pension = _pension_tabac(simulateur, _carriere(simulateur, remises, naissance=1945))
    assert pension.montant == pytest.approx(points * 2.05, abs=0.05)
    sans = _carriere(simulateur, remises | {1967: 0.0}, naissance=1945)
    points -= _points_d_avant_2005(1967, 60.0)
    assert _pension_tabac(simulateur, sans).montant == pytest.approx(points * 2.05, abs=0.05)


#: La limite haute de la fraction comptée pour les deux tiers, que chaque arrêté relève
#: quand la valeur du point a varié (article 18), en francs : 10 000 F en 1963, où le point
#: vaut 1 F (article 17). Celle de 1975 ne bouge pas : l'arrêté change la forme, non l'échelle.
LIMITES = {1963: 10_000} | {annee: None for annee in ARRETES_DES_TRANCHES if annee != 1975}


def _valeur_du_point_d_avant_2006(annee: int) -> float:
    """La valeur de service, en francs, estimée par les limites des tranches, qui « peuvent
    être modifiées » quand elle varie (article 18), d'un pas annuel constant entre deux
    arrêtés. Jusqu'en 1980, depuis 1 F en 1963 ; depuis 1981, où la formule de l'article 17
    passe de dix à six ans de remises (arrêté du 30 décembre 1980) sans que les limites
    suivent, en remontant de 1,99 € au 1er janvier 2006, la limite étant de 16 100 € pour
    l'exercice 2005."""
    limites = {debut: _bareme(debut)[0][-3][1] for debut in LIMITES}
    limites[2005] = 16_100 * FRANCS_PAR_EURO
    bas = max(debut for debut in limites if debut <= annee)
    haut = min((debut for debut in limites if debut > annee), default=bas + 1)
    pas = limites.get(haut, limites[bas]) / limites[bas]
    limite = limites[bas] * pas ** ((annee - bas) / (haut - bas))
    return limite / 10_000 if annee <= 1980 else 1.99 * limite / 16_100


def _formule_de_l_article_17(annee: int) -> float:
    """« Le montant des remises » moyen des années passées, sur celui de 1962 : dix ans
    jusqu'en 1980, six depuis 1981 ; depuis 1983, le total des six ans « x 0,19 » (arrêté du
    23 février 1983), soit la moyenne et 14 % de plus. Les remises : la dépense de tabac de l'Insee, au taux
    moyen des remises, supposé monter en ligne droite de 6,2 % en 1957 à 8 % en 1976, puis
    constant."""
    lignes = [ligne.split(",") for ligne in (RACINE / "data/reference/macro/prix_du_tabac.csv")
              .read_text(encoding="utf-8").splitlines() if ligne[:4].isdigit()]
    depense = {int(ligne[0]): float(ligne[1]) for ligne in lignes}
    remises = {a: d * min(8.0, 6.2 + 1.8 * (a - 1957) / 19) for a, d in depense.items()}
    fenetre = range(annee - (10 if annee <= 1980 else 6), annee)
    return (sum(remises[a] for a in fenetre) * (0.19 if annee >= 1983 else 1 / len(fenetre))
            / remises[1962])


@pytest.mark.rapide
def test_la_valeur_du_point_d_avant_2006_suit_les_limites_des_tranches(simulateur):
    """1 F en 1963 (article 17), 1,1 F en 1968, 1,44 F en 1972, 2,19 F en 1977 ; 4,08 F en
    1981, 8 F en 1985, 12,05 F en 1996. La formule de l'article 17, posée sur la dépense de
    tabac de l'Insee, donne la même à 13 % près de 1972 à 1987, l'année où le ministre fixe
    la valeur. Le gérant né en janvier 1916, parti à 65 ans en 1981 : 4,08 F le point."""
    regime = yaml.safe_load((RACINE / "data/reference/regimes/gerants_debits_tabac.yaml")
                            .read_text(encoding="utf-8"))
    portees = {ligne["du"].year: ligne for ligne in regime["servi"] if ligne["du"].year < 2006}
    assert sorted(portees) == list(range(1963, 2006))
    for annee, ligne in portees.items():
        assert ligne["valeur_point_annee"] is None
        assert ligne["valeur_point_euros"] * FRANCS_PAR_EURO == pytest.approx(
            _valeur_du_point_d_avant_2006(annee), abs=5e-4)
    assert [round(_valeur_du_point_d_avant_2006(a), 2)
            for a in (1963, 1968, 1972, 1977, 1981, 1985, 1996)
            ] == [1.0, 1.1, 1.44, 2.19, 4.08, 8.0, 12.05]
    ecarts = {a: _valeur_du_point_d_avant_2006(a) / _formule_de_l_article_17(a) - 1
              for a in range(1972, 1988)}
    assert max(map(abs, ecarts.values())) < 0.13, ecarts
    remises = {annee: 300.0 for annee in range(1963, 1981)}
    points = sum(_points_d_avant_2005(annee, montant) for annee, montant in remises.items())
    pension = _pension_tabac(simulateur, _carriere(simulateur, remises, naissance=1916))
    assert pension.montant == pytest.approx(points * 4.079 / FRANCS_PAR_EURO, rel=5e-4)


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


# --- Le moteur : la réversion, depuis 2006 -------------------------------------------

#: Le veuf de la gérante, né en mars 1958, marié en juin 1985 : soixante ans passés.
VEUF = {"naissance": "1958-03-01", "sexe": "H", "mariage": "1985-06", "ressources": 0.0}


def _reversion_tabac(simulateur, remises: dict[int, float], deces: str, conjoint=None,
                     naissance=1961, age=65.0):
    """La ligne de réversion du régime que laisse la gérante née en janvier
    ``naissance``, partie à ``age`` ans, morte le jour ``deces``."""
    import facade
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
    carriere = simulateur.carriere_releve(
        naissance, "F", [LigneRelevee(annee, "gerant_debit_tabac", montant)
                         for annee, montant in sorted(remises.items())], age,
        conjoint=VEUF if conjoint is None else conjoint, deces=deces)
    echeancier = facade.Echeancier(simulateur)
    echeancier.parcourir(carriere, 2026)
    return next(ligne for ligne in echeancier.reversion.regimes
                if ligne.regime == "gerants_debits_tabac")


@pytest.mark.rapide
def test_la_reversion_porte_sur_la_moitie_des_points_retenus(simulateur):
    """« La liquidation de l'allocation de réversion est effectuée sur la base de la
    moitié du nombre de " points tabac " à retenir pour déterminer [...] l'allocation
    acquise par le gérant décédé » (arrêté du 13 novembre 1963, article 20, rédaction de
    2018, LEGIARTI000037438992) ; plus de quinze ans : « une rente annuelle égale au
    produit du nombre de points multiplié par la valeur de service du point » (article 24,
    LEGIARTI000037438986). Le cas 6 du dossier : la gérante du cas 1, 832,14 points, morte
    le 10 mai 2026 ; son veuf de 68 ans : 416,07 × 2,42 € = 1 006,89 € par an, au
    premier jour du trimestre civil qui suit sa demande, le 1er juillet 2026."""
    points = _points_des_exercices(range(2005, 2026), 20_000.0)
    assert points / 2 * 2.42 == pytest.approx(1_006.89, abs=0.01)
    ligne = _reversion_tabac(simulateur, {annee: 20_000.0 for annee in range(2005, 2026)},
                             "2026-05-10")
    assert (ligne.motif, ligne.version, ligne.date_effet, ligne.taux) == (
        "servie", "reversion_de_2018", "2026-07-01", 0.5)
    assert ligne.montant == pytest.approx(points / 2 * 2.42, abs=0.01)


@pytest.mark.rapide
def test_la_reversion_d_onze_ans_porte_sur_les_points_proratises(simulateur):
    """Les points « à retenir pour déterminer, conformément aux articles 11, 14 et 16
    ci-dessus, l'allocation » : sous quinze ans, les quinzièmes de l'article 16 ; de sept
    à quinze ans, plus de 150 points de base, une rente (article 24). Le cas 3 du
    dossier : 663,45 × 11/15 / 2 = 243,27 points, 588,70 € par an."""
    points = _points_des_exercices(range(2015, 2026), 40_000.0)
    assert points * 11 / 15 / 2 * 2.42 == pytest.approx(588.70, abs=0.01)
    ligne = _reversion_tabac(simulateur, {annee: 40_000.0 for annee in range(2015, 2026)},
                             "2026-05-10")
    assert ligne.motif == "servie"
    assert ligne.montant == pytest.approx(points * 11 / 15 / 2 * 2.42, abs=0.01)


@pytest.mark.rapide
def test_la_reversion_porte_la_reduction_du_gerant(simulateur):
    """La réduction de l'article 11 est faite « à titre définitif » : la réversion, part
    de l'allocation que touchait la gérante, la garde (lecture retenue, lot du 4
    décembre, Q95). La gérante du cas 2, partie à 63 ans et servie 11 % de moins :
    832,14 × 0,89 / 2 × 2,42 € = 896,13 € par an, non 1 006,89 €."""
    points = _points_des_exercices(range(2005, 2026), 20_000.0)
    assert points * 0.89 / 2 * 2.42 == pytest.approx(896.13, abs=0.01)
    ligne = _reversion_tabac(simulateur, {annee: 20_000.0 for annee in range(2005, 2026)},
                             "2026-05-10", naissance=1963, age=63.0)
    assert ligne.montant == pytest.approx(points * 0.89 / 2 * 2.42, abs=0.01)


@pytest.mark.rapide
def test_le_gerant_paye_en_capital_ne_laisse_rien_a_reverser(simulateur):
    """Le capital « demeure acquis » et solde les droits du gérant (article 11, rédaction
    de 2018) : la gérante du cas 4, payée 1 992,23 € en une fois, ne laisse pas de
    réversion (lecture retenue, lot du 4 décembre, Q94)."""
    import facade
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
    carriere = simulateur.carriere_releve(
        1961, "F", [LigneRelevee(annee, "gerant_debit_tabac", 20_000.0)
                    for annee in range(2020, 2026)], 65.0, conjoint=VEUF, deces="2026-05-10")
    echeancier = facade.Echeancier(simulateur)
    echeancier.parcourir(carriere, 2026)
    assert not [ligne for ligne in echeancier.reversion.regimes
                if ligne.regime == "gerants_debits_tabac"]


@pytest.mark.rapide
def test_le_veuf_de_moins_de_soixante_ans_attend_ses_soixante_ans(simulateur):
    """« d'être âgé d'au moins soixante ans ou d'avoir un enfant à charge » (article
    20) : le veuf né le 15 août 1971 demande à ses soixante ans, le 15 août 2031, et
    reçoit au 1er octobre 2031, premier jour du trimestre civil qui suit."""
    veuf = VEUF | {"naissance": "1971-08-15"}
    ligne = _reversion_tabac(simulateur, {annee: 20_000.0 for annee in range(2005, 2026)},
                             "2026-05-10", conjoint=veuf)
    assert (ligne.motif, ligne.date_effet) == ("servie", "2031-10-01")


@pytest.mark.rapide
def test_sans_deux_ans_de_mariage_ni_enfant_point_de_reversion(simulateur):
    """« que son mariage avec le défunt a été contracté au moins deux ans avant le
    décès [...] Cette condition d'antériorité des deux ans de mariage n'est pas exigée
    lorsqu'un enfant est issu de ce mariage » (article 20)."""
    veuf = VEUF | {"mariage": "2025-06"}
    ligne = _reversion_tabac(simulateur, {annee: 20_000.0 for annee in range(2005, 2026)},
                             "2026-05-10", conjoint=veuf)
    assert (ligne.montant, ligne.motif) == (0.0, "mariage")


@pytest.mark.rapide
def test_de_2006_a_2018_la_demande_du_conjoint_d_un_allocataire_retroagit_au_deces(
        simulateur):
    """« la demande formulée par le conjoint d'un allocataire dans le délai d'un an
    après le décès du bénéficiaire du droit en principal rétroagit à la date du décès »
    (article 20, rédaction de 2005, LEGIARTI000006787914) : la gérante née en janvier
    1945, partie en 2010 après quinze exercices à 3 000 €, servie sur le minimum de 400
    points (article 16), morte le 10 mai 2015, laisse une réversion au 1er juin 2015, non
    au 1er juillet ; sur la moitié de ses 400 points, à la valeur de service de mai 2015,
    2,11 € (fichier du régime, bloc servi) : 422,00 € par an, quelle que soit la
    revalorisation de sa pension depuis 2010."""
    veuf = VEUF | {"naissance": "1940-03-01", "mariage": "1965-06"}
    ligne = _reversion_tabac(simulateur, {annee: 3_000.0 for annee in range(1995, 2010)},
                             "2015-05-10", conjoint=veuf, naissance=1945)
    assert (ligne.motif, ligne.version, ligne.date_effet) == (
        "servie", "reversion_de_2006", "2015-06-01")
    assert ligne.montant == pytest.approx(200 * 2.11, abs=0.01)


@pytest.mark.rapide
def test_morte_avant_son_depart_la_gerante_compte_ses_annees_jusqu_au_deces(simulateur):
    """L'article 24 lit la durée d'exercice du gérant décédé : la gérante qui déclare 21
    exercices de 2005 à 2025, morte le 10 mai 2012, n'en a accompli que sept (2005 à
    2011) ; sa pension eue au décès, en quinzièmes, fait moins de 150 points de base :
    un capital, non la rente de plus de quinze ans."""
    ligne = _reversion_tabac(simulateur, {annee: 20_000.0 for annee in range(2005, 2026)},
                             "2012-05-10")
    assert ligne.motif == "capital"
    points = _points_des_exercices(range(2005, 2012), 20_000.0)
    assert points * 7 / 15 / 2 < 150


@pytest.mark.rapide
def test_avant_2006_la_reversion_n_est_pas_portee(simulateur):
    """Les rédactions d'avant 2006 de l'article 24 ne sont pas au moteur : la ligne le
    dit, sans montant."""
    veuf = VEUF | {"naissance": "1935-03-01", "mariage": "1960-06"}
    ligne = _reversion_tabac(simulateur, {annee: 20_000.0 for annee in range(1990, 2003)},
                             "2005-05-10", conjoint=veuf, naissance=1938)
    assert (ligne.montant, ligne.motif) == (0.0, "non_portee")


@pytest.mark.rapide
def test_de_sept_a_quinze_ans_sous_cent_cinquante_points_la_reversion_est_un_capital(
        simulateur):
    """« Une durée d'exercice comprise entre 7 et 15 ans : - si la base de calcul de cette
    allocation est de moins de 150 points, l'allocation de réversion est un capital »
    (article 24) : 8 exercices de 2018 à 2025 à 40 000 €, plus de 300 points, servis
    en rente à la gérante ; leur moitié aux 8/15, moins de 150 points, en capital au
    veuf."""
    annees = range(2018, 2026)
    points = _points_des_exercices(annees, 40_000.0)
    assert points > 300 and points * 8 / 15 / 2 < 150
    remises = {annee: 40_000.0 for annee in annees}
    assert _pension_tabac(simulateur, _carriere(simulateur, remises)).capital is None
    ligne = _reversion_tabac(simulateur, remises, "2026-05-10")
    assert ligne.motif == "capital"
    assert ligne.montant == pytest.approx(points * 8 / 15 / 2 * 2.42, abs=0.01)


@pytest.mark.rapide
def test_l_allocation_s_ouvre_a_soixante_ans_depuis_2005():
    """« dès soixante ans révolus » (arrêté du 13 novembre 1963, article 11, depuis
    1987, rédactions de 1991 et de 2018) : la ligne de liquidation depuis 2005 ouvre à
    60 ans, le taux plein à 65 (fiche ravgdt_age_et_reduction, age_d_ouverture_anticipee)."""
    regime = yaml.safe_load((RACINE / "data" / "reference" / "regimes"
                             / "gerants_debits_tabac.yaml").read_text(encoding="utf-8"))
    depuis_2005 = [l for l in regime["liquidation"] if str(l["du"]) >= "2005-01-01"]
    assert depuis_2005
    assert {(l["age_ouverture"], l["age_taux_plein"]) for l in depuis_2005} == {(60, 65)}


# --- La durée d'assurance : un régime de base pour les pensions d'avant 2018 --------

SALARIE = "salarie_prive_non_cadre"
TABAC = "gerant_debit_tabac"


def _servie(simulateur, naissance, age, *blocs, **options):
    """La pension en droit actuel d'une carrière en blocs : `(statut, première année,
    dernière année, revenu annuel[, trimestres du relevé])`."""
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
    releve = [LigneRelevee(annee, statut, revenu, *trimestres)
              for statut, debut, fin, revenu, *trimestres in blocs
              for annee in range(debut, fin + 1)]
    return simulateur.simuler(
        simulateur.carriere_releve(naissance, "H", releve, age, **options)).actuel


def _montants(pension):
    return {p.regime: p.montant for p in pension.pensions_par_regime}


@pytest.mark.rapide
def test_avant_2018_les_annees_de_tabac_comptent_pour_le_taux(simulateur):
    """« La durée d'assurance validée par le RAVGDT devait être prise en compte par la
    CRAM dans l'examen du droit à pension » (Cour de cassation, 2e civ., 17 janvier 2007,
    n° 05-13.395). Posé à la main : né en 1950, vingt-deux ans salarié (1972-1993), 88
    trimestres, puis dix-huit ans de débit de tabac (1994-2011) à 2 000 € par an, où le
    commerce ne valide qu'un trimestre — 200 heures de SMIC font 1 062 € en 1994 et 1 800 €
    en 2011, le double 2 124 € au moins. Les dix-huit années comptent quatre trimestres :
    88 + 72 = 160, deux de moins que les 162 de sa génération. Chaque trimestre manquant ôte
    « 1,625 % pour l'assuré né en 1950 » du taux plein (R. 351-27, LEGIARTI000024113020) :
    50 % × (1 − 2 × 0,01625) = 48,375 % à 62 ans, en 2012. Sans elles, 106 trimestres, et les
    douze trimestres qui le séparent de 65 ans : 50 % × (1 − 12 × 0,01625) = 40,25 %."""
    pension = _servie(simulateur, 1950, 62.0, (SALARIE, 1972, 1993, 20_000.0),
                      (TABAC, 1994, 2011, 2_000.0))
    assert (pension.trimestres_valides, pension.trimestres_requis) == (160, 162)
    assert pension.taux_liquidation == pytest.approx(0.48375)


@pytest.mark.rapide
def test_depuis_2018_les_annees_de_tabac_n_y_comptent_plus(simulateur):
    """« Ne constitue pas un régime de retraite de base obligatoire […] le régime
    additionnel obligatoire d'allocations viagères aux gérants de débits de tabacs » (loi
    n° 2017-1836, article 42), à la date d'effet de la pension et quelle que soit l'année
    des cotisations (Cour de cassation, 2e civ., 7 juillet 2022, n° 21-10.954 ; 15 mai 2025,
    n° 23-13.799). Posé à la main : né en 1955, vingt-deux ans salarié (1978-1999), 88
    trimestres, puis treize ans de débit de tabac (2000-2012) à 2 000 €, un trimestre par
    an au commerce. À 62 ans, en 2017 : 88 + 52 = 140. À 63 ans, en 2018 : 88 + 13 = 101."""
    blocs = ((SALARIE, 1978, 1999, 20_000.0), (TABAC, 2000, 2012, 2_000.0))
    assert _servie(simulateur, 1955, 62.0, *blocs).trimestres_valides == 140
    assert _servie(simulateur, 1955, 63.0, *blocs).trimestres_valides == 101


@pytest.mark.rapide
def test_les_annees_de_tabac_ne_passent_pas_quatre_trimestres_par_an(simulateur):
    """À 20 000 € de revenu, le commerce valide déjà les quatre trimestres de l'année : le
    tabac n'y ajoute rien, et le débitant a la durée du commerçant."""
    durees = {statut: _servie(simulateur, 1950, 62.0, (SALARIE, 1972, 1993, 20_000.0),
                              (statut, 1994, 2011, 20_000.0)).trimestres_valides
              for statut in (TABAC, "commercant")}
    assert durees == {TABAC: 160, "commercant": 160}


@pytest.mark.rapide
def test_l_annee_dont_le_releve_porte_les_trimestres_les_garde(simulateur):
    """Les trimestres que le relevé déclare sont ceux que la caisse a retenus, avec ou sans
    le tabac : la règle n'y ajoute rien. 88 + 18 × 2 = 124."""
    pension = _servie(simulateur, 1950, 62.0, (SALARIE, 1972, 1993, 20_000.0),
                      (TABAC, 1994, 2011, 2_000.0, 2))
    assert pension.trimestres_valides == 124


@pytest.mark.rapide
def test_les_annees_de_tabac_n_allongent_pas_la_pension_du_commerce(simulateur):
    """Le régime d'allocations viagères sert ses propres points : ses trimestres vont au
    taux, non au prorata des autres régimes. Du même relevé, seul le taux change entre la
    pension du salariat et du commerce du débitant et celle du commerçant : 48,375 % contre
    40,25 %."""
    montants = {statut: _montants(_servie(
        simulateur, 1950, 62.0, (SALARIE, 1972, 1993, 20_000.0), (statut, 1994, 2011, 2_000.0)))
        for statut in (TABAC, "commercant")}
    for regime in ("regime_general", "rsi"):
        assert montants[TABAC][regime] / montants["commercant"][regime] == pytest.approx(
            48.375 / 40.25, rel=1e-6)


@pytest.mark.rapide
def test_la_date_d_effet_decide_d_un_mois_a_l_autre(simulateur):
    """« Le I s'applique à compter de la date d'entrée en vigueur du présent article », le
    1er janvier 2018. Né le 15 novembre 1955, parti à 62 ans le 1er décembre 2017 : les 88
    trimestres de 1978 à 1999 et les quatre de chaque année de 2000 à 2012, 140. Né le
    15 décembre, parti le 1er janvier 2018 : un seul par an au commerce, 101."""
    blocs = ((SALARIE, 1978, 1999, 20_000.0), (TABAC, 2000, 2012, 2_000.0))
    durees = {mois: _servie(simulateur, 1955, 62.0, *blocs, mois_naissance=mois,
                            jour_naissance=15).trimestres_valides for mois in (11, 12)}
    assert durees == {11: 140, 12: 101}


@pytest.mark.rapide
def test_une_carriere_relue_en_2018_perd_les_trimestres_comptes_en_2017(simulateur):
    """Qui a pris une pension en 2017 et en ouvre une autre en 2018 : la seconde se lit sur la
    même carrière, à sa propre date, où « ne constitue pas un régime de retraite de base
    obligatoire » le régime des débits de tabac."""
    from facade import DateMois, coordonner, liquidee_au
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
    moteur = simulateur.scenario_actuel
    releve = [LigneRelevee(annee, TABAC, 2_000.0) for annee in range(2000, 2013)]
    en_2017 = coordonner.coordonner(moteur, simulateur.carriere_releve(
        1955, "H", releve, 62.0, mois_naissance=11)).carriere
    en_2018 = coordonner.coordonner(moteur, liquidee_au(en_2017, DateMois(2018, 1))).carriere
    assert [{ligne.trimestres_du_tabac for ligne in carriere.lignes if ligne.annee < 2013}
            for carriere in (en_2017, en_2018)] == [{4}, {0}]


@pytest.mark.rapide
def test_apres_65_ans_les_trimestres_du_tabac_ferment_la_majoration_de_duree(simulateur):
    """La durée du régime général n'est majorée que « tant qu'ils n'ont pas accompli dans le
    régime général et, le cas échéant, dans un ou plusieurs autres régimes obligatoires, une
    durée totale » de 154 trimestres (L. 351-6, LEGIARTI000006742631 ; né en 1945). Posé à la
    main : vingt-trois ans salarié (1973-1995), 92 trimestres, puis seize ans de débit de tabac
    (1996-2011) à 2 000 €, quatre par an, un du commerce et trois du tabac : 92 + 64 = 156, pas
    de majoration. Le commerçant, à 92 + 16 = 108, reçoit 2,5 % par trimestre écoulé de 65 à
    67 ans : 92 × 1,20 = 110,4, arrondis à 111."""
    montants = {statut: _montants(_servie(
        simulateur, 1945, 67.0, (SALARIE, 1973, 1995, 20_000.0), (statut, 1996, 2011, 2_000.0)))
        for statut in (TABAC, "commercant")}
    assert (montants[TABAC]["regime_general"] / montants["commercant"]["regime_general"]
            == pytest.approx(92 / 111, rel=1e-6))


@pytest.mark.rapide
def test_les_trimestres_du_tabac_reduisent_le_minimum_contributif(simulateur):
    """Au-delà de la durée requise, le minimum est réduit à la « Durée d'assurance » du régime
    sur la « Durée d'assurance à tous les régimes » (Cnav, exposé « Calcul du minimum
    contributif »). Posé à la main : né en 1948, trente ans salarié (1966-1995), 120
    trimestres, puis douze ans de débit de tabac (1996-2007) à 2 000 €, quatre par an, un du
    commerce et trois du tabac : 120 + 12 + 36 = 168, plus que les 160 requis, tous cotisés. À
    60 ans, en janvier 2008, la pension du commerce est portée à 12/168 du minimum majoré,
    7 603,41 €, soit 543,10 €."""
    montants = _montants(_servie(simulateur, 1948, 60.0, (SALARIE, 1966, 1995, 9_000.0),
                                 (TABAC, 1996, 2007, 2_000.0)))
    assert montants["rsi"] == pytest.approx(7_603.41 * 12 / 168, abs=0.01)


@pytest.mark.rapide
def test_le_debitant_qui_a_ses_quatre_trimestres_a_la_pension_du_commercant(simulateur):
    """Le commerce valide déjà l'année entière à 9 000 € : le tabac ne lui ajoute rien, ni au
    taux, ni au total qui réduit le minimum contributif."""
    regimes = ("regime_general", "rsi")
    montants = {statut: _montants(_servie(
        simulateur, 1948, 60.0, (SALARIE, 1966, 1995, 9_000.0), (statut, 1996, 2007, 9_000.0)))
        for statut in (TABAC, "commercant")}
    assert ([montants[TABAC][regime] for regime in regimes]
            == pytest.approx([montants["commercant"][regime] for regime in regimes]))


@pytest.mark.rapide
def test_la_surcote_attend_l_annee_ou_le_tabac_complete_la_duree(simulateur):
    """La surcote compte les trimestres cotisés « au-delà de la limite » de durée
    (L. 351-1-2) : après l'année où elle est atteinte. Posé à la main : né en 1948, trente ans
    salarié (1970-1999), 120 trimestres, puis treize ans de débit de tabac (2000-2012) à
    2 000 €, quatre par an : 160 fin 2009. De 2010 au départ, à 65 ans, douze de plus :
    50 % × (1 + 12 × 1,25 %) = 57,5 %."""
    pension = _servie(simulateur, 1948, 65.0, (SALARIE, 1970, 1999, 20_000.0),
                      (TABAC, 2000, 2012, 2_000.0))
    assert (pension.trimestres_valides, pension.trimestres_requis) == (172, 160)
    assert pension.taux_liquidation == pytest.approx(0.575)


@pytest.mark.rapide
def test_les_annees_de_tabac_ouvrent_le_depart_pour_carriere_longue(simulateur):
    """La carrière longue lit une durée « dans le régime général et, le cas échéant, dans un ou
    plusieurs autres régimes obligatoires […] ayant donné lieu à cotisations à la charge de
    l'assuré » (L. 351-1-1, LEGIARTI000006742669) ; celui-ci est « financé par les cotisations »
    de l'État « et des débitants » (arrêt du 17 janvier 2007). Posé à la main : né en décembre
    1952, salarié de 1970, l'année de ses 18 ans, à 1990, 84 trimestres, puis débitant de 1991 à
    2012 à 2 000 €, 88 : 172 cotisés, plus que les 164 de sa génération, qui ouvrent le départ à
    60 ans depuis le 1er novembre 2012 (D. 351-1-1, décret n° 2012-847). Le commerçant, à
    84 + 22 = 106, attend son âge légal, 60 ans et 9 mois."""
    motifs = {statut: _servie(
        simulateur, 1952, 60.0, (SALARIE, 1970, 1990, 20_000.0), (statut, 1991, 2012, 2_000.0),
        mois_naissance=12).motif_ouverture for statut in (TABAC, "commercant")}
    assert motifs == {TABAC: "carriere_longue", "commercant": "age_legal"}


@pytest.mark.rapide
def test_un_emploi_a_l_etranger_ne_porte_pas_l_annee_au_dela_de_quatre(simulateur):
    """« À hauteur de quatre trimestres par an tous régimes confondus » (tribunal judiciaire de
    Vannes, 23 mai 2022). Un emploi en Allemagne de 1994 à 2003, en plus du débit de tabac, ne
    trouve plus de place dans des années que le commerce et le tabac remplissent : 160
    trimestres et 48,375 %, comme sans lui."""
    pension = _servie(
        simulateur, 1950, 62.0, (SALARIE, 1972, 1993, 20_000.0), (TABAC, 1994, 2011, 2_000.0),
        etranger={"periodes": [{"pays": "DE", "debut": 44.0, "fin": 54.0,
                                "activite": "salariee"}], "pensions": [], "residence": None})
    assert pension.trimestres_valides == 160
    assert pension.taux_liquidation == pytest.approx(0.48375)


@pytest.mark.rapide
def test_deux_metiers_la_meme_annee_ne_passent_pas_quatre_trimestres(simulateur):
    """Le salarié qui tient aussi un débit de tabac de 1994 à 2011 a déjà ses quatre trimestres
    par son salaire : 88 + 72 = 160, et non 88 + 72 + 72."""
    pension = _servie(simulateur, 1950, 62.0, (SALARIE, 1972, 2011, 20_000.0),
                      (TABAC, 1994, 2011, 2_000.0))
    assert pension.trimestres_valides == 160


@pytest.mark.rapide
def test_l_annee_du_depart_s_arrete_a_ses_trimestres_ecoules(simulateur):
    """Parti à 62 ans et demi, le 1er juillet 2012, le débitant qui a tenu son débit jusque-là
    n'a que les deux trimestres civils écoulés : 88 + 72 + 2 = 162."""
    pension = _servie(simulateur, 1950, 62.5, (SALARIE, 1972, 1993, 20_000.0),
                      (TABAC, 1994, 2012, 2_000.0))
    assert pension.trimestres_valides == 162
