"""Mayotte : la caisse de sécurité sociale de Mayotte et son régime de retraite
des salariés (fiche ``cssm_mayotte``), dans les deux moteurs (action 177,
étape 3).

LA VALIDATION DES TRIMESTRES. « Pour le calcul de la durée d'assurance, il y a
lieu de retenir autant de trimestres que le salaire annuel correspondant aux
retenues subies par l'assuré sur sa rémunération représente de fois le montant
du salaire minimum garanti en vigueur à Mayotte au 1er janvier de l'année
considérée, calculé sur la base de 200 heures, avec un maximum de quatre
trimestres par année civile » (décret n° 87-175 du 16 mars 1987, article 3,
LEGIARTI000006770151 ; décret n° 2003-589 du 1er juillet 2003, article 8,
LEGIARTI000006781027 et LEGIARTI000026514455). « Pour les périodes
postérieures au 31 décembre 2016 », 150 heures (rédaction du 26 septembre
2016, LEGIARTI000033155442) ; depuis 2018, du « salaire minimum de croissance
en vigueur à Mayotte » (rédaction du 22 octobre 2023, LEGIARTI000048241292).
Le Smig du 1er janvier est celui des barèmes de la Cnav, depuis 2002
(``legislation/mayotte_smig_et_plafond.csv``) : le modèle validait au Smic
national.

LE PLAFOND. « Le salaire servant au calcul de la pension est le salaire annuel
moyen déterminé à partir des vingt-cinq meilleurs salaires annuels reportés au
compte de l'assuré dans la limite du plafond annuel de cotisations mentionné
au II de l'article 19 de l'ordonnance du 27 mars 2002 » (décret n° 2003-589,
article 7, LEGIARTI000006781026, LEGIARTI000026514457, LEGIARTI000033155445) :
celui de la caisse de sécurité sociale de Mayotte, que l'article 21 fixe à
825 € par mois en 2003, puis à 1 070 € en 2011, revalorisé chaque année
comme le plafond de la métropole « majoré de cinq points et un dixième »
(LEGIARTI000006781041, LEGIARTI000026514398), et que la même série porte
depuis 2005, première année entière du barème de la Cnav. Le modèle
plafonnait au plafond de la Sécurité sociale.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, LigneRelevee

from retraite_notionnelle.calendrier import DateMois, date_d_effet

from facade import Carriere, commun, compter, liquider, Simulateur

RACINE = Path(__file__).resolve().parents[1]
STATUT = "salarie_mayotte"
#: Le travailleur non salarié de Mayotte, artisan ou commerçant, affilié à la
#: même caisse depuis le 1er juillet 2012 (action 177, étape 8).
INDEPENDANT = "independant_mayotte"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


#: Le jumeau JavaScript : les lignes de chaque relevé, et le résultat entier.
_JUMEAU = """
import { readFileSync } from "node:fs";
import { Simulateur } from "./moteur/js/simulateur.js";
const cas = JSON.parse(process.argv[1]);
const simulateur = new Simulateur(JSON.parse(readFileSync("./moteur/donnees.json", "utf8")));
const sortie = cas.map(({ releve, naissance, age }) => {
  const carriere = simulateur.carriereReleve({
    annee_naissance: naissance, sexe: "F", releve, age_liquidation: age });
  return {
    lignes: carriere.lignes.map((l) => [l.annee, l.trimestres_valides, l.revenu,
      l.assiette_minimale_base]),
    resultat: simulateur.simuler(carriere).dictionnaire(),
  };
});
process.stdout.write(JSON.stringify(sortie));
"""


def _ecarts(obtenu, attendu, chemin="") -> list[str]:
    """Ce qui sépare le JavaScript du Python, à 1e-9 près en relatif."""
    if attendu is None:
        return []
    if isinstance(attendu, dict):
        if not isinstance(obtenu, dict):
            return [f"{chemin} : {obtenu!r} au lieu de {attendu!r}"]
        return [e for cle, v in attendu.items()
                for e in _ecarts(obtenu.get(cle), v, f"{chemin}.{cle}")]
    if isinstance(attendu, list):
        if not isinstance(obtenu, list) or len(obtenu) != len(attendu):
            return [f"{chemin} : {obtenu!r} au lieu de {attendu!r}"]
        return [e for rang, v in enumerate(attendu)
                for e in _ecarts(obtenu[rang], v, f"{chemin}[{rang}]")]
    if isinstance(attendu, bool) or not isinstance(attendu, (int, float)):
        return [] if obtenu == attendu else [f"{chemin} : {obtenu!r} au lieu de {attendu!r}"]
    if obtenu is None or abs(obtenu - attendu) > 1e-9 * max(1.0, abs(attendu)):
        return [f"{chemin} : {obtenu!r} au lieu de {attendu!r}"]
    return []


@pytest.fixture
def deux_moteurs(simulateur):
    """Ce qui rend les lignes de chaque relevé, par année, en Python, une fois
    vérifié que le JavaScript rend les mêmes lignes et le même résultat entier.
    Une fixture, et non une fonction : la garde des présomptions saute les
    tests qui la demandent, `"node"` lu dans sa source (`tests/conftest.py`)."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sys.path.insert(0, str(RACINE / "scripts"))
    from construire_temoins import _fini

    def confronter(cas) -> list[dict]:
        attendus, lignes = [], []
        for c in cas:
            carriere = simulateur.carriere_releve(
                c["naissance"], "F", [LigneRelevee(**ligne) for ligne in c["releve"]],
                c["age"])
            lignes.append({ligne.annee: ligne for ligne in carriere.lignes})
            attendus.append({
                "lignes": [[l.annee, l.trimestres_valides, l.revenu, l.assiette_minimale_base]
                           for l in carriere.lignes],
                "resultat": _fini(simulateur.simuler(carriere).dictionnaire())})
        execution = subprocess.run(
            ["node", "--input-type=module", "-e", _JUMEAU, json.dumps(cas)],
            cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
        assert execution.returncode == 0, execution.stderr[-2000:]
        ecarts = _ecarts(json.loads(execution.stdout), attendus)
        assert not ecarts, ecarts[:10]
        return lignes

    return confronter


def test_un_trimestre_se_valide_a_mayotte_au_smig_mahorais(deux_moteurs):
    """Le salaire qui valide un trimestre, à Mayotte : 200 heures du Smig
    mahorais du 1er janvier jusqu'en 2016, 150 depuis 2017. En 2002, 1 100 €
    font deux trimestres à 200 heures de 2,71 €, 542 €, et aucun au Smic
    national, 1 334 € ; en 2010, 4 750 € en font quatre à 1 186 € (5,93 €), deux
    à 1 772 € ; en 2016, 2 910 € n'en font qu'un à 1 460 € (7,30 €), quand
    150 heures du Smic national, 1 450,50 €, en feraient deux ; en 2017,
    2 220 € en font deux à 150 heures de 7,37 €, 1 105,50 €, un à 1 464 € ; en
    2025, 5 400 € en font quatre à 1 347 € (8,98 €), trois à 1 782 €. Dans les
    deux moteurs."""
    [mahoraise] = deux_moteurs([
        {"naissance": 1960, "age": 66.0, "releve": [
            {"annee": annee, "affiliation": STATUT, "revenu": revenu}
            for annee, revenu in ((2002, 1100.0), (2010, 4750.0), (2016, 2910.0),
                                  (2017, 2220.0), (2025, 5400.0))]}])
    assert {annee: mahoraise[annee].trimestres_valides
            for annee in (2002, 2010, 2016, 2017, 2025)} == {
        2002: 2, 2010: 4, 2016: 1, 2017: 2, 2025: 4}


#: Le plafond annuel de la caisse de sécurité sociale de Mayotte, au barème de
#: la Cnav « Salaire plafond - Mayotte » : 912 € par mois du 1er juillet 2004 au
#: 31 décembre 2010, 1 070 € en 2011 — le montant de l'article 21 —, 1 492 € en
#: 2016, 1 934 € en 2020 et 2 644 € en 2024.
PLAFONDS_DE_LA_CAISSE = {2005: 10_944.0, 2011: 12_840.0, 2016: 17_904.0,
                         2020: 23_208.0, 2024: 31_728.0}


def _salariee_a_25_000_euros() -> Carriere:
    """Une salariée de Mayotte née en 1961, partie à soixante-quatre ans en
    2025, à 25 000 € chacune des années de ``PLAFONDS_DE_LA_CAISSE``."""
    return Carriere.depuis_lignes(
        1961, "F", [AnneeCarriere(annee=annee, revenu=25_000.0, affiliation=STATUT,
                                  trimestres_valides=4) for annee in PLAFONDS_DE_LA_CAISSE],
        age_liquidation=64)


def test_le_salaire_annuel_moyen_de_mayotte_s_ecrete_au_plafond_de_la_caisse(simulateur):
    """Cinq années à 25 000 € : chacune s'écrête au plafond de la caisse de son
    année, 10 944 € en 2005, 23 208 € en 2020, que le plafond de la Sécurité
    sociale, de 30 192 € à 46 368 €, laissait entière ; celle de 2024 le reste,
    sous 31 728 €. Moins de vingt-cinq années : le salaire annuel moyen les
    prend toutes, revalorisées à la date d'effet."""
    macro = simulateur.macro
    carriere = _salariee_a_25_000_euros()
    liquidation = carriere.annee_liquidation
    assert liquidation == 2025
    assert all(macro.plafond_securite_sociale(annee) > 25_000.0
               for annee in PLAFONDS_DE_LA_CAISSE)
    attendu = sum(
        min(25_000.0, plafond) * _coefficient_de_mayotte(
            macro, annee, liquidation, carriere.mois_liquidation)
        for annee, plafond in PLAFONDS_DE_LA_CAISSE.items()) / len(PLAFONDS_DE_LA_CAISSE)
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date(date_d_effet(carriere))
    assert liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, liquidation,
        True, 1961) == pytest.approx(attendu, rel=1e-12)


#: La revalorisation exceptionnelle des salaires de Mayotte (action 175,
#: écart lourd n° 1 des circulaires) : « Les salaires portés au compte avant le
#: 1er septembre 2023 servant au calcul du salaire annuel de base [...] sont
#: revalorisés à titre exceptionnel pour les pensions prenant effet à compter
#: du 1er septembre 2023 » (loi n° 2023-270, article 19, III,
#: LEGIARTI000047447830), « de 10 % » (décret n° 2023-966, article 2, III,
#: LEGIARTI000048237957) ; sans dépasser le plafond de la caisse (circulaire
#: Cnav n° 2024/5, § 2). Le modèle n'a que des salaires annuels : celui de
#: 2023 se revalorise pour ses huit mois d'avant septembre.
SALAIRES_DE_8_000_EUROS = (2010, 2015, 2020, 2022, 2023, 2024)


def _salariee_a_8_000_euros(age: float) -> Carriere:
    return Carriere.depuis_lignes(
        1961, "F", [AnneeCarriere(annee=annee, revenu=8_000.0, affiliation=STATUT,
                                  trimestres_valides=4) for annee in SALAIRES_DE_8_000_EUROS],
        age_liquidation=age)


def _sam_attendu(macro, carriere, revalorisation) -> float:
    liquidation = carriere.annee_liquidation
    annees = [a for a in SALAIRES_DE_8_000_EUROS if a < liquidation]
    return sum(
        min(8_000.0 * revalorisation(annee), macro.plafond_de_cotisations(annee, mayotte=True))
        * _coefficient_de_mayotte(macro, annee, liquidation, carriere.mois_liquidation)
        for annee in annees) / len(annees)


def test_les_salaires_de_mayotte_d_avant_septembre_2023_gagnent_dix_pour_cent(simulateur):
    """Partie en 2025 : les années jusqu'en 2022 gagnent 10 %, celle de 2023 les
    huit douzièmes de 10 %, celle de 2024 rien ; chacune sous le plafond de sa
    caisse, 8 000 € × 1,1 l'étant toujours ici depuis 2010."""
    carriere = _salariee_a_8_000_euros(64)
    assert carriere.annee_liquidation == 2025
    attendu = _sam_attendu(simulateur.macro, carriere, lambda annee: (
        1.1 if annee < 2023 else 1 + 0.1 * 8 / 12 if annee == 2023 else 1.0))
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date(date_d_effet(carriere))
    assert liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, 2025,
        True, 1961) == pytest.approx(attendu, rel=1e-12)


def test_une_pension_de_mayotte_d_avant_septembre_2023_n_est_pas_revalorisee(simulateur):
    """La même, partie à soixante-deux ans au début de 2023 : rien ne bouge."""
    carriere = _salariee_a_8_000_euros(62)
    # Le mois du départ suit la présomption du mois de naissance : avant
    # septembre, quel qu'il soit.
    assert carriere.annee_liquidation == 2023 and carriere.mois_liquidation < 9
    attendu = _sam_attendu(simulateur.macro, carriere, lambda annee: 1.0)
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date(date_d_effet(carriere))
    assert liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, 2023,
        True, 1961) == pytest.approx(attendu, rel=1e-12)


def test_l_independant_de_mayotte_valide_ses_trimestres_au_smic_de_mayotte(
        deux_moteurs, simulateur):
    """« Les résidents à Mayotte ayant la qualité de travailleurs non salariés
    des professions artisanales, industrielles et commerciales, et agricoles
    sont affiliés obligatoirement au régime de retraite de base obligatoire de
    sécurité sociale défini à l'article 5 » (ordonnance n° 2002-411, article
    23-1, LEGIARTI000025021004), depuis le 1er juillet 2012 (article 23-4, II,
    LEGIARTI000025021012), et « le droit à pension de vieillesse des
    travailleurs non salariés est déterminé selon les dispositions prévues au
    chapitre Ier » (article 23-4, I) : ses trimestres se valident comme ceux du
    salarié, au salaire minimum de Mayotte (décret n° 2003-589, article 8). La
    Cnav l'écrit pour 2025 : « le salaire ou revenu cotisé à retenir en 2025
    est de 1 347 euros pour la validation d'un trimestre » et, « concernant les
    travailleurs indépendants, le montant de cotisations à retenir », 135 €
    pour un trimestre et 541 € pour quatre (circulaire n° 2025-04 du
    20 janvier 2025), 10,05 % de ces revenus, le taux de 2025 (décret
    n° 2011-2085, article 4-2, LEGIARTI000038680068). En 2013, 2 800 € font
    deux trimestres à 200 heures de 6,96 €, 1 392 €, un seul au seuil de la
    métropole, 1 886 € ; en 2017, 2 220 € en font deux à 150 heures de 7,37 €,
    un à 1 464 € ; en 2025, 5 400 €, qui font 542,70 € de cotisations, en
    font quatre, trois à 1 782 €. Sa pension vient de la caisse de Mayotte,
    et il paie seul : aucune part d'employeur. Dans les deux moteurs."""
    releve = [{"annee": annee, "affiliation": INDEPENDANT, "revenu": revenu}
              for annee, revenu in ((2013, 2800.0), (2017, 2220.0), (2025, 5400.0))]
    [artisane] = deux_moteurs([{"naissance": 1965, "age": 64.0, "releve": releve}])
    assert {annee: artisane[annee].trimestres_valides for annee in (2013, 2017, 2025)} == {
        2013: 2, 2017: 2, 2025: 4}
    resultat = simulateur.simuler(simulateur.carriere_releve(
        1965, "F", [LigneRelevee(**ligne) for ligne in releve], 64.0)).dictionnaire()
    assert [part["regime"] for part in resultat["scenarios"]["actuel"]["par_regime"]] == [
        "cssm_mayotte"]
    assert resultat["contribution_employeur"]["employeur"] == 0.0


def test_l_independant_de_mayotte_cotise_au_moins_sur_450_heures_du_smic_de_mayotte(
        deux_moteurs):
    """« Elle ne peut être calculée sur une assiette inférieure à 450 fois le
    salaire horaire minimum interprofessionnel de croissance applicable à
    Mayotte prévu à l'article L. 3231-2 du code du travail » (décret
    n° 2011-2085, article 4-2, I, LEGIARTI000038680068), pour « les cotisations
    de sécurité sociale dues au titre des périodes courant à compter du
    1er janvier 2019 » (décret n° 2019-632, article 2, LEGIARTI000038680034).
    L'artisane qui déclare 1 000 € cotise en 2019 sur 450 heures de 7,57 €,
    3 406,50 €, et en 2025 de 8,98 €, 4 041 € : trois trimestres, à 150 heures
    du même Smic, au lieu d'aucun ; au Smic de la métropole, l'assiette serait
    de 4 513,50 € et de 5 346 €. En 2018, aucun minimum : 1 000 € ne font aucun
    trimestre, sous 1 119 €. Dans les deux moteurs."""
    [artisane] = deux_moteurs([{"naissance": 1965, "age": 64.0, "releve": [
        {"annee": annee, "affiliation": INDEPENDANT, "revenu": 1000.0}
        for annee in (2018, 2019, 2025)]}])
    assert artisane[2018].assiette_minimale_base == 0.0
    assert artisane[2019].assiette_minimale_base == pytest.approx(3406.50)
    assert artisane[2025].assiette_minimale_base == pytest.approx(4041.0)
    assert [artisane[annee].trimestres_valides for annee in (2018, 2019, 2025)] == [0, 3, 3]


def test_depuis_2026_l_assiette_minimale_de_mayotte_veut_quatre_vingt_dix_jours(simulateur):
    """« L'assiette minimale s'applique aux travailleurs indépendants dont la
    durée d'affiliation est au moins égale à quatre-vingt-dix jours au cours de
    l'année considérée » (article 4-2, I, dans la rédaction du décret
    n° 2026-82, du 1er janvier 2026, LEGIARTI000053297541) : deux mois
    d'activité en 2026 n'en portent pas ; trois en portent une entière,
    450 heures de 9,33 €, 4 198,50 €, que le texte ne réduit pas ; en 2025, deux
    mois en portaient une."""
    from retraite_notionnelle.donnees.chargement import (
        assiette_minimale, charger_assiettes_minimales)

    table = charger_assiettes_minimales(simulateur.macro.racine)
    regle_2026 = assiette_minimale(table, INDEPENDANT, 2026)
    regle_2025 = assiette_minimale(table, INDEPENDANT, 2025)
    assert regle_2026 is not None and regle_2025 is not None
    assert regle_2026.montant(48_060.0, 9.33, 59 / 365) == 0.0
    assert regle_2026.montant(48_060.0, 9.33, 92 / 365) == pytest.approx(4198.50)
    assert regle_2025.montant(47_100.0, 8.98, 59 / 365) == pytest.approx(4041.0)


#: Le taux de la cotisation d'assurance vieillesse de base de l'indépendant de
#: Mayotte, « pour chaque année civile de 2019 à 2036, conformément au tableau
#: suivant » (décret n° 2011-2085, article 4-2, I, LEGIARTI000038680068, créé
#: par le décret n° 2019-632 pour « les périodes courant à compter du
#: 1er janvier 2019 », puis LEGIARTI000053297541 au 1er janvier 2026, qui garde
#: le tableau), assise sur le revenu « dans la limite du plafond » : aucune part
#: sur la totalité du revenu.
TAUX_DE_L_INDEPENDANT = {2019: 0.0585, 2020: 0.0655, 2021: 0.0725, 2022: 0.0795,
                         2023: 0.0865, 2024: 0.0935, 2025: 0.1005, 2026: 0.1075}
#: Ce que l'indépendant de Mayotte doit de 2012 à 2018, PRÉSUMÉ : aucun texte lu
#: ne lui donne un taux propre, et l'article 4 du décret n° 2011-2085 fixe le taux
#: des cotisations de l'article 28-2 — les siennes comprises — par une part
#: salariale et une part patronale. Leur somme, dans la rédaction du 21 octobre
#: 2012 (LEGIARTI000026514552), en vigueur à la fin de chacune de ces années :
#: 4,00 % + 9,90 % = 13,90 % en 2012, 4,66 % + 9,90 % = 14,56 % en 2018.
TAUX_PRESUME = {2012: 0.1390, 2013: 0.1401, 2014: 0.1412, 2015: 0.1423,
                2016: 0.1434, 2017: 0.1445, 2018: 0.1456}


def test_l_independant_de_mayotte_cotise_au_taux_de_l_article_4_2(simulateur):
    """Chaque année depuis 2012, la période de la caisse porte le taux propre de
    l'assuré sans employeur à côté de ceux du salarié, qu'il ne remplace pas :
    celui de l'article 4-2 depuis 2019, la somme présumée des deux parts de
    l'article 4 de 2012 à 2018, rien sur la totalité du revenu (article 28-2)."""
    regime = simulateur.catalogue["cssm_mayotte"]
    for annee, taux in {**TAUX_PRESUME, **TAUX_DE_L_INDEPENDANT}.items():
        (periode,) = [p for p in regime.de_l_annee(annee) if p.assiette == "plafonnee"]
        assert periode.taux_du_cotisant(True) == pytest.approx((taux, 0.0)), annee
        assert periode.taux_du_cotisant(False) == (
            periode.taux_cotisation_retraite, periode.taux_cotisation_deplafonnee)


def test_le_taux_de_l_independant_de_2012_a_2018_est_une_presomption():
    """La table dit ce qu'elle présume : les deux mesures de l'indépendant de
    Mayotte sont `estimee` de 2012 à 2018, `certifiee` depuis 2019."""
    import csv

    chemin = RACINE / "data" / "reference" / "regimes" / "taux_cotisation_annuels.csv"
    lignes = csv.DictReader(l for l in chemin.read_text(encoding="utf-8").splitlines()
                            if not l.startswith("#"))
    fiabilites = {(int(l["annee"]), l["mesure"]): l["fiabilite"] for l in lignes
                  if l["regime"] == "cssm_mayotte" and l["mesure"].endswith("_non_salarie")}
    for annee in range(2012, 2027):
        attendue = "estimee" if annee < 2019 else "certifiee"
        for mesure in ("taux_plafonne_non_salarie", "taux_deplafonne_non_salarie"):
            assert fiabilites[(annee, mesure)] == attendue, (annee, mesure)
    assert min(a for a, _ in fiabilites) == 2012


@pytest.fixture
def compte_en_deux_moteurs(simulateur):
    """Ce que le compte du droit en vigueur porte à chaque régime une année de
    la carrière, au centime, en Python, une fois vérifié que le JavaScript
    porte la même chose. Une fixture, pour la garde des présomptions."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const [naissance, lignes, annee] = JSON.parse(process.argv[1]);
const carriere = new Carriere({
  ...naissance, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
process.stdout.write(JSON.stringify(
  simulateur.constructeurEmployeur.cotisationAnnuelle(carriere, annee).par_regime));
"""

    def compte(naissance: dict, lignes: list[dict], annee: int) -> dict[str, float]:
        carriere = Carriere(**naissance, lignes=[AnneeCarriere(**l) for l in lignes])
        obtenu = {code: round(montant, 2) for code, montant in
                  simulateur.constructeur_employeur.cotisation_annuelle(
                      carriere, annee).par_regime}
        execution = subprocess.run(
            ["node", "--input-type=module", "-e", script,
             json.dumps([naissance, lignes, annee])],
            cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
        assert execution.returncode == 0, execution.stderr[-2000:]
        assert {code: round(montant, 2)
                for code, montant in json.loads(execution.stdout)} == obtenu
        return obtenu

    return compte


def test_le_compte_porte_ce_que_l_independant_de_mayotte_a_verse(compte_en_deux_moteurs):
    """L'artisane de Mayotte à 10 000 € par an, sous le plafond de la caisse
    (23 208 € en 2020, 31 728 € en 2024) et au-dessus de son assiette
    minimale : son compte reçoit 5,85 % de 10 000 €, 585 €, en 2019, et
    9,35 %, 935 €, en 2024 — non les 15,45 % et 2,30 % du salarié et de son
    employeur au régime général, 1 775 € en 2019. Dans les deux moteurs."""
    naissance = dict(annee_naissance=1965, sexe="F", jour_naissance=15, age_liquidation=64.0)
    lignes = [dict(annee=annee, revenu=10_000.0, affiliation=INDEPENDANT,
                   trimestres_valides=4) for annee in range(2019, 2025)]
    assert compte_en_deux_moteurs(naissance, lignes, 2019) == {"cssm_mayotte": 585.0}
    assert compte_en_deux_moteurs(naissance, lignes, 2024) == {"cssm_mayotte": 935.0}


def test_l_independant_de_mayotte_cotise_sous_le_plafond_de_sa_caisse(
        compte_en_deux_moteurs):
    """L'article 4-2 assied la cotisation « dans la limite du plafond prévu au I
    de l'article 28-1 » de l'ordonnance n° 96-1122, le plafond de cotisations
    « créé à Mayotte », et non celui de la Sécurité sociale. 30 000 € en 2020 :
    23 208 € × 6,55 % = 1 520,12 €, non 30 000 € × 6,55 % = 1 965 € ;
    50 000 € en 2024 : 31 728 € × 9,35 % = 2 966,57 €, non 46 368 € × 9,35 %
    = 4 335,41 €. Dans les deux moteurs."""
    naissance = dict(annee_naissance=1965, sexe="F", jour_naissance=15, age_liquidation=64.0)
    lignes = [dict(annee=annee, revenu=revenu, affiliation=INDEPENDANT, trimestres_valides=4)
              for annee, revenu in ((2020, 30_000.0), (2024, 50_000.0))]
    assert compte_en_deux_moteurs(naissance, lignes, 2020) == {"cssm_mayotte": 1520.12}
    assert compte_en_deux_moteurs(naissance, lignes, 2024) == {"cssm_mayotte": 2966.57}


def test_de_2012_a_2018_l_independant_de_mayotte_cotise_a_la_somme_des_deux_parts(
        compte_en_deux_moteurs):
    """La présomption la plus prudente que les textes permettent : le taux de
    l'article 4, parts salariale et patronale réunies, sous le plafond de la
    caisse, rien au-dessus (article 28-2). 10 000 € en 2012 : 10 000 × 13,90 % =
    1 390 €, non 10 000 × 14,95 % + 10 000 × 1,70 % = 1 665 € ; 30 000 € en 2018 :
    20 328 × 14,56 % = 2 959,76 €, non 20 328 × 15,45 % + 30 000 × 2,30 % =
    3 830,68 €. Dans les deux moteurs."""
    naissance = dict(annee_naissance=1965, sexe="F", jour_naissance=15, age_liquidation=64.0)
    lignes = [dict(annee=annee, revenu=revenu, affiliation=INDEPENDANT, trimestres_valides=4)
              for annee, revenu in ((2012, 10_000.0), (2018, 30_000.0))]
    assert compte_en_deux_moteurs(naissance, lignes, 2012) == {"cssm_mayotte": 1390.0}
    assert compte_en_deux_moteurs(naissance, lignes, 2018) == {"cssm_mayotte": 2959.76}


def test_la_fiche_de_paie_de_l_independant_de_mayotte_preleve_son_taux(simulateur):
    """10 000 € de revenu en 2019 : 585 € de vieillesse de base, à la seule
    charge de l'assuré."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.remuneration import (
        ConstructeurFiche, bloc_droit_en_vigueur, charger_prelevements, smic_annuel)

    bloc = bloc_droit_en_vigueur(simulateur.catalogue, simulateur.affiliations,
                                 INDEPENDANT, 2019, macro=simulateur.macro)
    profil = charger_prelevements(RACINE_DONNEES).profil("independant")
    fiche = ConstructeurFiche(profil).fiche(
        2019, 10_000.0, simulateur.macro.plafond_securite_sociale(2019),
        smic_annuel(simulateur.macro, 2019), bloc)
    retraite = {ligne.code: (ligne.salarie, ligne.employeur)
                for ligne in fiche.lignes if ligne.retraite}
    assert retraite == {"cssm_mayotte": (pytest.approx(585.0), 0.0)}


def test_la_fiche_de_paie_de_l_independant_de_mayotte_s_arrete_au_plafond_de_sa_caisse(
        simulateur):
    """30 000 € de revenu en 2020, au-dessus du plafond de la caisse (23 208 €)
    et sous celui de la Sécurité sociale (41 136 €) : 23 208 € × 6,55 % =
    1 520,12 €, à la seule charge de l'assuré, dans les deux moteurs."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.remuneration import (
        ConstructeurFiche, bloc_droit_en_vigueur, charger_prelevements, smic_annuel)

    macro = simulateur.macro
    bloc = bloc_droit_en_vigueur(simulateur.catalogue, simulateur.affiliations,
                                 INDEPENDANT, 2020, macro=macro)
    profil = charger_prelevements(RACINE_DONNEES).profil("independant")
    fiche = ConstructeurFiche(profil).fiche(
        2020, 30_000.0, macro.plafond_securite_sociale(2020), smic_annuel(macro, 2020), bloc)
    retraite = {ligne.code: (round(ligne.salarie, 2), ligne.employeur)
                for ligne in fiche.lignes if ligne.retraite}
    assert retraite == {"cssm_mayotte": (1520.12, 0.0)}
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Contexte } from "./moteur/js/contexte.js";
import { ConstructeurFiche, blocDroitEnVigueur, smicAnnuel } from "./moteur/js/remuneration.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const macro = simulateur.macro;
const bloc = blocDroitEnVigueur(simulateur.catalogue, simulateur.affiliations,
  "independant_mayotte", 2020, 0.0, macro);
const profil = simulateur.baremePrelevements.profil("independant");
const fiche = new ConstructeurFiche(profil).fiche(
  2020, 30000, macro.plafond_securite_sociale.valeur(2020), smicAnnuel(macro, 2020), bloc);
process.stdout.write(JSON.stringify(fiche.lignes.filter((l) => l.retraite)
  .map((l) => [l.code, Math.round(l.salarie * 100) / 100, l.employeur])));
"""
    execution = subprocess.run(["node", "--input-type=module", "-e", script], cwd=RACINE,
                               capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == [["cssm_mayotte", 1520.12, 0.0]]


# -- le salarié de Mayotte, aux taux de sa caisse ------------------------------
#: Le salarié et son employeur cotisent à la vieillesse de base de la caisse de
#: Mayotte à ses taux, et non à ceux du régime général : 4 % et 10 %
#: (« fixés à 10 % pour l'employeur et à 4 % pour le salarié », décret
#: n° 2003-589, article 21, LEGIARTI000006781041, « gains et rémunérations
#: perçus à compter du 1er janvier 2003 » ; « inchangés » en 2002 selon la notice
#: du même décret ; présumés de 1987 à 2001), puis, depuis 2012, les deux
#: premières colonnes du tableau de l'article 4 du décret n° 2011-2085, dans la
#: rédaction en vigueur au 1er janvier de l'année, comme partout dans le dépôt
#: (LEGIARTI000025097520 pour 2012, 4,11 %, que la rédaction du 21 octobre 2012
#: ramène à 4,00 % sans effet rétroactif ; LEGIARTI000026514552 de 2013 à 2025 ;
#: LEGIARTI000053469930 depuis 2026), rien sur la totalité. (salarié, employeur).
TAUX_DU_SALARIE = {
    **{annee: (0.0400, 0.1000) for annee in range(1987, 2012)},
    2012: (0.0411, 0.0990), 2013: (0.0411, 0.0990), 2014: (0.0422, 0.0990),
    2015: (0.0433, 0.0990), 2016: (0.0444, 0.0990), 2017: (0.0455, 0.0990),
    2018: (0.0466, 0.0990), 2019: (0.0477, 0.0990), 2020: (0.0488, 0.0990),
    2021: (0.0499, 0.0990), 2022: (0.0510, 0.0990), 2023: (0.0521, 0.0990),
    2024: (0.0532, 0.0990), 2025: (0.0543, 0.0990), 2026: (0.0554, 0.0990),
}


def test_le_salarie_de_mayotte_cotise_aux_taux_de_sa_caisse(compte_en_deux_moteurs):
    """Un salaire sous les deux plafonds, celui de la caisse (6 384 € de 1988
    à 1995, 10 944 € en 2005) et celui de la Sécurité sociale : 14 % de 1987 à
    2011, 700 € sur 5 000 € en 1988 et 1995, 1 400 € sur 10 000 € en 2005 et
    2011 (le modèle prêtait 14,60 % à 15,80 % et une part sur la totalité, ceux
    du régime général), puis, sur 10 000 €, 14,01 % en 2012, 14,23 % en 2015,
    15,44 % en 2026. Dans les deux moteurs."""
    naissance = dict(annee_naissance=1965, sexe="F", jour_naissance=15, age_liquidation=64.0)
    salaires = {1988: 5_000.0, 1995: 5_000.0, 2005: 10_000.0, 2011: 10_000.0,
                2012: 10_000.0, 2015: 10_000.0, 2026: 10_000.0}
    annees = tuple(salaires)
    lignes = [dict(annee=annee, revenu=revenu, affiliation=STATUT, trimestres_valides=4)
              for annee, revenu in salaires.items()]
    attendus = {1988: 700.0, 1995: 700.0, 2005: 1400.0, 2011: 1400.0,
                2012: 1401.0, 2015: 1423.0, 2026: 1544.0}
    for annee in annees:
        assert compte_en_deux_moteurs(naissance, lignes, annee) == {
            "cssm_mayotte": attendus[annee]}, annee


def test_le_taux_du_salarie_de_mayotte_est_celui_de_sa_caisse_chaque_annee(simulateur):
    """Le taux et la part salariale de chaque année, lus par le chargeur."""
    regime = simulateur.catalogue["cssm_mayotte"]
    for annee, (salariale, patronale) in TAUX_DU_SALARIE.items():
        (periode,) = [p for p in regime.de_l_annee(annee) if p.assiette == "plafonnee"]
        total = salariale + patronale
        assert (periode.taux_cotisation_retraite, periode.part_salariale,
                periode.taux_cotisation_deplafonnee) == pytest.approx(
                    (total, salariale / total, 0.0), abs=5e-6), annee


def test_la_cotisation_de_2015_sur_12_000_euros_est_de_1_707_60_euros(compte_en_deux_moteurs):
    """9,90 % à l'employeur, 4,33 % au salarié en 2015, sous le plafond de la
    caisse (16 800 €) : 12 000 × 14,23 % = 1 707,60 €, quand les taux du régime
    général en faisaient 2 094,00 €."""
    naissance = dict(annee_naissance=1965, sexe="F", jour_naissance=15, age_liquidation=64.0)
    lignes = [dict(annee=2015, revenu=12_000.0, affiliation=STATUT, trimestres_valides=4)]
    assert compte_en_deux_moteurs(naissance, lignes, 2015) == {"cssm_mayotte": 1707.60}


def test_le_salarie_de_mayotte_cotise_sous_le_plafond_de_sa_caisse(compte_en_deux_moteurs):
    """Les taux de l'article 21 du décret n° 2003-589 sont ceux des cotisations
    « mentionnés au même article » 19, II, de l'ordonnance n° 2002-411, assises
    sous le plafond de la caisse ; depuis 2012, l'article 28-2 de l'ordonnance
    n° 96-1122, « dans la limite du plafond » de l'article 28-1. 30 000 € en
    2020 : 23 208 × 14,78 % = 3 430,14 €, non 30 000 × 15,45 % + 30 000 ×
    2,30 % = 5 325 € ; 20 000 € en 2005 : 10 944 × 14 % = 1 532,16 €. Le
    plafond de la caisse n'est une série du dépôt que depuis 2005 : avant,
    celui de la Sécurité sociale tient lieu."""
    naissance = dict(annee_naissance=1965, sexe="F", jour_naissance=15, age_liquidation=64.0)
    lignes = [dict(annee=annee, revenu=revenu, affiliation=STATUT, trimestres_valides=4)
              for annee, revenu in ((2005, 20_000.0), (2020, 30_000.0))]
    assert compte_en_deux_moteurs(naissance, lignes, 2005) == {"cssm_mayotte": 1532.16}
    assert compte_en_deux_moteurs(naissance, lignes, 2020) == {"cssm_mayotte": 3430.14}


def test_la_fiche_de_paie_du_salarie_de_mayotte_preleve_les_taux_de_sa_caisse(simulateur):
    """12 000 € en 2015 : 4,33 % au salarié, 519,60 €, 9,90 % à l'employeur,
    1 188,00 € ; 30 000 € en 2020, sous le plafond de la caisse (23 208 €) :
    4,88 % et 9,90 %, 1 132,55 € et 2 297,59 €. Dans les deux moteurs."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.remuneration import (
        ConstructeurFiche, bloc_droit_en_vigueur, charger_prelevements, smic_annuel)

    macro = simulateur.macro
    profil = charger_prelevements(RACINE_DONNEES).profil("salarie_prive")
    attendus = {(2015, 12_000.0): [519.60, 1188.00], (2020, 30_000.0): [1132.55, 2297.59]}
    for (annee, salaire), attendu in attendus.items():
        bloc = bloc_droit_en_vigueur(simulateur.catalogue, simulateur.affiliations,
                                     STATUT, annee, macro=macro)
        fiche = ConstructeurFiche(profil).fiche(
            annee, salaire, macro.plafond_securite_sociale(annee), smic_annuel(macro, annee),
            bloc)
        retraite = {ligne.code: [round(ligne.salarie, 2), round(ligne.employeur, 2)]
                    for ligne in fiche.lignes if ligne.code == "cssm_mayotte"}
        assert retraite == {"cssm_mayotte": attendu}, annee
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Contexte } from "./moteur/js/contexte.js";
import { ConstructeurFiche, blocDroitEnVigueur, smicAnnuel } from "./moteur/js/remuneration.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const macro = simulateur.macro;
const profil = simulateur.baremePrelevements.profil("salarie_prive");
const sortie = [[2015, 12000], [2020, 30000]].map(([annee, salaire]) => {
  const bloc = blocDroitEnVigueur(simulateur.catalogue, simulateur.affiliations,
    "salarie_mayotte", annee, 0.0, macro);
  const fiche = new ConstructeurFiche(profil).fiche(
    annee, salaire, macro.plafond_securite_sociale.valeur(annee), smicAnnuel(macro, annee), bloc);
  return fiche.lignes.filter((l) => l.code === "cssm_mayotte").map((l) => [l.code,
    Math.round(l.salarie * 100) / 100, Math.round(l.employeur * 100) / 100]);
});
process.stdout.write(JSON.stringify(sortie));
"""
    execution = subprocess.run(["node", "--input-type=module", "-e", script], cwd=RACINE,
                               capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == [[["cssm_mayotte", 519.60, 1188.00]],
                                            [["cssm_mayotte", 1132.55, 2297.59]]]


def test_la_fiche_de_paie_du_salarie_de_mayotte_ne_preleve_ni_ceg_ni_cet(simulateur):
    """L'Agirc-Arrco n'est pas en place à Mayotte : l'article 23-7 de
    l'ordonnance n° 2002-411 la subordonne à un accord des partenaires sociaux,
    que deux accords locaux de principe (2013, 22 juin 2017) n'ont pas suivi
    d'un accord national : les salariés de Mayotte « ne cotisent pas à un
    régime complémentaire de retraite » (réponse ministérielle à la question
    écrite n° 1063, XVIe législature, JO du 27 décembre 2022). La CEG et la CET, contributions de l'Agirc-Arrco (accord
    national interprofessionnel du 17 novembre 2017, articles 37 et 38 ;
    L. 921-4), ne sont donc pas dues : la fiche ne porte, pour la retraite,
    que la caisse de Mayotte, sous et au-dessus du plafond. Le salarié du
    privé de métropole les garde. Dans les deux moteurs."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.remuneration import (
        ConstructeurFiche, bloc_droit_en_vigueur, charger_prelevements, smic_annuel)

    macro = simulateur.macro
    profil = charger_prelevements(RACINE_DONNEES).profil("salarie_prive")
    cas = [(STATUT, 2020, 30_000.0), (STATUT, 2020, 60_000.0), (STATUT, 2026, 60_000.0),
           ("salarie_prive_non_cadre", 2020, 60_000.0)]
    attendus = [["cssm_mayotte"], ["cssm_mayotte"], ["cssm_mayotte"],
                ["equilibre_general", "equilibre_technique"]]
    obtenus = []
    for statut, annee, salaire in cas:
        bloc = bloc_droit_en_vigueur(simulateur.catalogue, simulateur.affiliations,
                                     statut, annee, macro=macro)
        fiche = ConstructeurFiche(profil).fiche(
            annee, salaire, macro.plafond_securite_sociale(annee), smic_annuel(macro, annee),
            bloc)
        codes = sorted(ligne.code for ligne in fiche.lignes if ligne.retraite)
        obtenus.append(codes if statut == STATUT
                       else [c for c in codes if c.startswith("equilibre_")])
    assert obtenus == attendus
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Contexte } from "./moteur/js/contexte.js";
import { ConstructeurFiche, blocDroitEnVigueur, smicAnnuel } from "./moteur/js/remuneration.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const macro = simulateur.macro;
const profil = simulateur.baremePrelevements.profil("salarie_prive");
const cas = JSON.parse(process.argv[1]);
const sortie = cas.map(([statut, annee, salaire]) => {
  const bloc = blocDroitEnVigueur(simulateur.catalogue, simulateur.affiliations,
    statut, annee, 0.0, macro);
  const fiche = new ConstructeurFiche(profil).fiche(
    annee, salaire, macro.plafond_securite_sociale.valeur(annee), smicAnnuel(macro, annee), bloc);
  const codes = fiche.lignes.filter((l) => l.retraite).map((l) => l.code).sort();
  return statut === "salarie_mayotte" ? codes : codes.filter((c) => c.startsWith("equilibre_"));
});
process.stdout.write(JSON.stringify(sortie));
"""
    execution = subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(cas)],
                               cwd=RACINE, capture_output=True, text=True, encoding="utf-8",
                               check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == attendus


def test_la_reduction_generale_du_salarie_de_mayotte_ne_compte_pas_la_ceg(simulateur):
    """La CEG qui n'est pas due n'entre ni dans le périmètre de la réduction
    générale ni dans son coefficient maximal : la réduction du salarié de
    Mayotte est celle d'un profil qui n'a ni CEG ni CET, comme le contractuel
    public (`salarie_ircantec`). À 1,3 SMIC en 2026, où le périmètre ne la
    borne plus. Dans les deux moteurs, au centime."""
    import dataclasses
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.remuneration import (
        ConstructeurFiche, bloc_droit_en_vigueur, charger_prelevements, smic_annuel)

    macro = simulateur.macro
    annee = 2026
    smic = smic_annuel(macro, annee)
    brut = 1.3 * smic
    profil = charger_prelevements(RACINE_DONNEES).profil("salarie_prive")
    sans = dataclasses.replace(profil, postes=tuple(
        p for p in profil.postes if p.code not in ("equilibre_general", "equilibre_technique")))
    bloc = bloc_droit_en_vigueur(simulateur.catalogue, simulateur.affiliations,
                                 STATUT, annee, macro=macro)
    plafond = macro.plafond_securite_sociale(annee)
    obtenue = ConstructeurFiche(profil).fiche(annee, brut, plafond, smic, bloc).reduction_generale
    attendue = ConstructeurFiche(sans).fiche(annee, brut, plafond, smic, bloc).reduction_generale
    assert attendue > 0
    assert obtenue == pytest.approx(attendue, abs=0.005)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Contexte } from "./moteur/js/contexte.js";
import { ConstructeurFiche, blocDroitEnVigueur, smicAnnuel } from "./moteur/js/remuneration.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const macro = simulateur.macro;
const profil = simulateur.baremePrelevements.profil("salarie_prive");
const smic = smicAnnuel(macro, 2026);
const bloc = blocDroitEnVigueur(simulateur.catalogue, simulateur.affiliations,
  "salarie_mayotte", 2026, 0.0, macro);
const fiche = new ConstructeurFiche(profil).fiche(
  2026, 1.3 * smic, macro.plafond_securite_sociale.valeur(2026), smic, bloc);
process.stdout.write(JSON.stringify(fiche.reductionGenerale));
"""
    execution = subprocess.run(["node", "--input-type=module", "-e", script], cwd=RACINE,
                               capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == pytest.approx(attendue, abs=0.005)


def test_le_taux_du_salarie_de_mayotte_dit_sa_fiabilite():
    """La table dit d'où vient chaque taux du salarié : présumé de 1987 à 2001
    (`estimee`), les arrêtés préfectoraux n'étant pas lus ; lu dans la notice
    du décret n° 2003-589 pour 2002 (`moyenne`) ; lu dans un article depuis
    2003 (`certifiee`)."""
    import csv

    chemin = RACINE / "data" / "reference" / "regimes" / "taux_cotisation_annuels.csv"
    lignes = csv.DictReader(l for l in chemin.read_text(encoding="utf-8").splitlines()
                            if not l.startswith("#"))
    fiabilites = {(int(l["annee"]), l["mesure"]): l["fiabilite"] for l in lignes
                  if l["regime"] == "cssm_mayotte" and not l["mesure"].endswith("_non_salarie")}
    assert min(a for a, _ in fiabilites) == 1987
    for annee in range(1987, 2027):
        attendue = ("estimee" if annee < 2002 else "moyenne" if annee < 2003
                    else "certifiee")
        for mesure in ("taux_plafonne", "part_salariale", "taux_deplafonne",
                       "part_salariale_deplafonnee"):
            assert fiabilites[(annee, mesure)] == attendue, (annee, mesure)


#: Les deux rédactions de l'article 4-2, I, telles que l'index LEGI les porte,
#: raccourcies de ce que le lecteur ne lit pas : la note d'application, le
#: tableau de la vieillesse, et le II, que le lecteur ne doit pas prendre.
REDACTIONS_4_2 = [
    ("LEGIARTI000038680068", "2019-06-25",
     "Conformément aux dispositions de l'article 2 du décret n° 2019-632 du 24 juin "
     "2019, ces dispositions s'appliquent aux cotisations de sécurité sociale dues au "
     "titre des périodes courant à compter du 1er janvier 2019. I.-La cotisation "
     "annuelle d'assurance vieillesse de base due par les travailleurs indépendants, "
     "mentionnée au 1° du I de l'article 28-2 de l'ordonnance du 20 décembre 1996 "
     "susvisée, est assise sur le revenu d'activité, tel que défini au II de "
     "l'article 28-1 de la même ordonnance, dans la limite du plafond prévu au I de "
     "l'article 28-1 de l'ordonnance du 20 décembre 1996 susvisée. Le taux de cette "
     "cotisation est fixé, pour chaque année civile de 2019 à 2036, conformément au "
     "tableau suivant : Année Cotisation au régime d'assurance vieillesse obligatoire "
     "de base 2019 5,85 % 2020 6,55 % 2021 7,25 % 2022 7,95 % 2023 8,65 % 2024 9,35 % "
     "2025 10,05 % 2026 10,75 % 2027 11,45 % 2028 12,15 % 2029 12,85 % 2030 13,55 % "
     "2031 14,25 % 2032 14,95 % 2033 15,65 % 2034 16,35 % 2035 17,05 % 2036 17,75 % "
     "II.-La cotisation d'assurance maladie-maternité due par les travailleurs "
     "indépendants [...] Année Cotisation d'assurance maladie-maternité 2019 2,10 % "
     "2020 2,40 %"),
    ("LEGIARTI000053297541", "2026-01-01",
     "I.-La cotisation annuelle d'assurance vieillesse de base due par les travailleurs "
     "indépendants [...] dans la limite du plafond prévu au I de l'article 28-1 de "
     "l'ordonnance du 20 décembre 1996 susvisée. [...] L'assiette minimale s'applique "
     "aux travailleurs indépendants dont la durée d'affiliation est au moins égale à "
     "quatre-vingt-dix jours au cours de l'année considérée. Le taux de cette "
     "cotisation est fixé, pour chaque année civile de 2019 à 2036, conformément au "
     "tableau suivant : Année Cotisation au régime d'assurance vieillesse obligatoire "
     "de base 2019 5,85 % 2020 6,55 % 2021 7,25 % 2022 7,95 % 2023 8,65 % 2024 9,35 % "
     "2025 10,05 % 2026 10,75 % 2027 11,45 % 2028 12,15 % 2029 12,85 % 2030 13,55 % "
     "2031 14,25 % 2032 14,95 % 2033 15,65 % 2034 16,35 % 2035 17,05 % 2036 17,75 % "
     "II.-La cotisation d'assurance maladie-maternité [...] 2019 2,10 %"),
]


def _recuperateur():
    import importlib.util

    nom = "dila_legi_taux_mayotte"
    chemin = RACINE / "scripts" / "fetch" / f"{nom}.py"
    specification = importlib.util.spec_from_file_location(nom, chemin)
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def test_le_taux_se_lit_dans_les_redactions_de_l_article_4_2():
    """Le récupérateur lit le tableau du I, et lui seul, date la première
    rédaction au 1er janvier 2019, la date d'application qu'elle écrit, et rend
    chaque année depuis 2019 le taux que la table certifie, sans part sur la
    totalité."""
    recuperateur = _recuperateur()
    redactions = [recuperateur.lire_redaction(*r) for r in REDACTIONS_4_2]
    assert [r["application"] for r in redactions] == ["2019-01-01", "2026-01-01"]
    assert redactions[0]["plafonne"][2036] == 0.1775
    serie = recuperateur.series(redactions)
    lues = {int(a): (t["plafonne"], t["deplafonne"], t["article"]) for a, t in serie.items()}
    assert min(lues) == 2019
    for annee, taux in TAUX_DE_L_INDEPENDANT.items():
        article = "LEGIARTI000053297541" if annee >= 2026 else "LEGIARTI000038680068"
        assert lues[annee] == (taux, 0.0, article), annee


#: Les deux rédactions de l'article 4 qui couvrent 2012 à 2018, telles que
#: l'index LEGI les porte, raccourcies au tableau de 2012 à 2019, et de la seconde,
#: à ses colonnes de 2020 à 2025 jusqu'à la contribution d'assurance maladie.
REDACTIONS_4 = [
    ("LEGIARTI000025097520", "2012-01-01",
     "Le taux des cotisations mentionnées aux articles 28-2, 28-4, 28-5 de "
     "l'ordonnance du 20 décembre 1996 susvisée, le taux de la contribution prévue à "
     "l'article 28-3 [...] sont fixés pour la période allant du 1er janvier 2012 au "
     "1er janvier 2036 conformément au tableau suivant : ANNÉE civile COTISATION AU "
     "RÉGIME d'assurance vieillesse obligatoire de base COTISATION d'assurance "
     "maladie-maternité, invalidité et décès CONTRIBUTION d'assurance "
     "maladie-maternité, invalidité et décès COTISATION d'allocations familiales TAUX T "
     "Salariale Patronale Salariale Patronale Salariale Patronale Applicable aux "
     "entreprises de 1 à 19 salariés Applicable aux entreprises de plus de 19 salariés "
     "2012 4,11 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 % "
     "2013 4,22 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 % "
     "2014 4,33 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 % "
     "2015 4,44 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 % "
     "2016 4,55 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 % "
     "2017 4,66 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 % "
     "2018 4,77 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 % "
     "2019 4,88 % 9,90 % 0,35 % 3,00 % 2,00 % 5,40 % 18,3 % 16,9 %"),
    ("LEGIARTI000026514552", "2012-10-21",
     "Le taux des cotisations mentionnées aux articles 28-2, 28-4, 28-5 de "
     "l'ordonnance du 20 décembre 1996 susvisée [...] conformément au tableau "
     "suivant : ANNÉE civile COTISATION au régime d'assurance vieillesse obligatoire "
     "de base COTISATION d'assurance maladie-maternité, invalidité et décès "
     "CONTRIBUTION d'assurance maladie-maternité, invalidité et décès COTISATION "
     "d'allocations familiales TAUX T Salariale Patronale Salariale Patronale "
     "Salariale Patronale Applicable aux entreprises de 1 à 19 salariés Applicable aux "
     "entreprises de plus de 19 salariés "
     "2012 4,00 % 9,90 % 0,00 % 2,00 % 2,00 % 5,40 % 17,30 % 16,01 % "
     "2013 4,11 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,30 % 16,93 % "
     "2014 4,22 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,30 % 16,93 % "
     "2015 4,33 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,30 % 16,93 % "
     "2016 4,44 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,30 % 16,93 % "
     "2017 4,55 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,30 % 16,93 % "
     "2018 4,66 % 9,90 % 0,00 % 3,00 % 2,00 % 5,40 % 18,30 % 16,93 % "
     "2019 4,77 % 9,90 % 0,35 % 3,00 % 2,00 % 5,40 % 18,30 % 16,93 % "
     "2020 4,88 % 9,90 % 0,75 % 3,00 % 2,35 % 5,40 % "
     "2021 4,99 % 9,90 % 0,75 % 3,00 % 2,71 % 5,40 % "
     "2022 5,10 % 9,90 % 0,75 % 3,00 % 3,06 % 5,40 % "
     "2023 5,21 % 9,90 % 0,75 % 3,70 % 3,41 % 5,40 % "
     "2024 5,32 % 9,90 % 0,75 % 4,40 % 3,77 % 5,40 % "
     "2025 5,43 % 9,90 % 0,75 % 5,10 % 4,12 % 5,40 %"),
]


def test_le_taux_presume_se_lit_dans_les_redactions_de_l_article_4():
    """De 2012 à 2018, le récupérateur lit les deux premières colonnes du
    tableau de l'article 4, la vieillesse de base, salariale et patronale, dans
    la rédaction en vigueur le 31 décembre de l'année : celle du 21 octobre 2012
    pour 2012 aussi, qui y écrit 4,00 % quand celle du 1er janvier écrivait
    4,11 %."""
    recuperateur = _recuperateur()
    redactions = [recuperateur.lire_article_4(*r) for r in REDACTIONS_4]
    assert redactions[0]["parts"][2012] == (0.0411, 0.099)
    serie = recuperateur.presumees(redactions)
    lues = {int(a): (t["plafonne"], t["deplafonne"], t["article"]) for a, t in serie.items()}
    assert lues == {annee: (taux, 0.0, "LEGIARTI000026514552")
                    for annee, taux in TAUX_PRESUME.items()}


def test_une_redaction_de_l_article_4_illisible_arrete_le_recuperateur():
    """Un tableau qui n'ouvre pas sur la vieillesse de base, ses deux parts,
    n'est pas lu."""
    recuperateur = _recuperateur()
    with pytest.raises(ValueError, match="vieillesse"):
        recuperateur.lire_article_4(
            "LEGIARTI000000000000", "2012-01-01",
            "conformément au tableau suivant : ANNÉE civile COTISATION d'assurance "
            "maladie Salariale Patronale 2012 0,00 % 3,00 %")


def test_une_redaction_de_l_article_4_2_illisible_arrete_le_recuperateur():
    """Rien n'est écrit plutôt qu'un taux deviné : ni un tableau absent, ni une
    cotisation sur la totalité du revenu, que le lecteur ne sait pas lire."""
    recuperateur = _recuperateur()
    with pytest.raises(ValueError, match="tableau"):
        recuperateur.lire_redaction("LEGIARTI000000000000", "2030-01-01",
                                    "I.-Le taux est fixé à 18 %. II.-Rien.")
    with pytest.raises(ValueError, match="plafond"):
        recuperateur.lire_redaction(
            "LEGIARTI000000000000", "2030-01-01",
            "I.-La cotisation est assise sur la totalité du revenu. Année Cotisation "
            "2030 18,00 % II.-Rien.")


#: La rédaction de l'article 4 en vigueur depuis le 1er janvier 2026, telle que
#: l'index LEGI la porte : le tableau tourné, les années d'abord, puis chaque
#: cotisation et ses deux parts, année après année.
REDACTION_4_DE_2026 = (
    "LEGIARTI000053469930", "2026-01-01",
    "Conformément à l'article 3 du décret n° 2026-82 du 30 décembre 2025, ces "
    "dispositions [...] entrent en vigueur le 1er janvier 2026 [...]. Le taux des "
    "cotisations mentionnées aux articles 28-2, 28-4, 28-5 de l'ordonnance du 20 "
    "décembre 1996 susvisée et le taux de la contribution prévue à l'article 28-3 de "
    "cette même ordonnance sont fixés, pour la période allant du 1 er janvier 2026 au "
    "1 er janvier 2036 conformément au tableau suivant : 2026 2027 2028 2029 2030 2031 "
    "2032 2033 2034 2035 2036 COTISATION au régime d'assurance vieillesse obligatoire "
    "de base Salariale Patronale 5,54% 9,90% 5,66% 9,90% 5,78% 9,90% 5,90% 9,90% 6,02% "
    "9,90% 6,14% 9,90% 6,26% 9,90% 6,38% 9,90% 6,50% 9,90% 6,62% 9,90% 6,75% 9,90% "
    "COTISATION d'assurance maladie-maternité, invalidité et décès Salariale Patronale "
    "0,75% 5,80% 0,75% 6,50%")


def test_le_tableau_tourne_de_2026_se_lit():
    """Les années en tête, puis les deux parts de la vieillesse de base, année
    après année ; rien de la maladie, qui suit."""
    redaction = _recuperateur().lire_article_4(*REDACTION_4_DE_2026)
    assert redaction["parts"][2026] == (0.0554, 0.099)
    assert redaction["parts"][2036] == (0.0675, 0.099)
    assert sorted(redaction["parts"]) == list(range(2026, 2037))


def test_un_tableau_tourne_lu_de_travers_arrete_le_recuperateur():
    """Les parts rangées ligne par ligne, une année en double ou manquante :
    rien n'est écrit plutôt qu'un taux deviné."""
    recuperateur = _recuperateur()
    ident, debut, texte = REDACTION_4_DE_2026
    en_lignes = texte.replace(
        "5,54% 9,90% 5,66% 9,90% 5,78% 9,90%", "5,54% 5,66% 5,78% 9,90% 9,90% 9,90%")
    with pytest.raises(ValueError, match="patronale"):
        recuperateur.lire_article_4(ident, debut, en_lignes)
    with pytest.raises(ValueError, match="années"):
        recuperateur.lire_article_4(ident, debut, texte.replace("2028 2029", "2028 2028"))


def test_le_taux_du_salarie_se_lit_dans_les_redactions_de_l_article_4():
    """Depuis 2012, la série du salarié et de son employeur : les deux parts de
    la rédaction en vigueur le 1er janvier de l'année, comme partout dans le
    dépôt ; 2012 à 4,11 %, la rédaction du 21 octobre 2012, qui écrit 4,00 %,
    n'entrant en vigueur que le lendemain de sa publication (décret
    n° 2012-1168, articles 19 et 23)."""
    recuperateur = _recuperateur()
    redactions = [recuperateur.lire_article_4(*r)
                  for r in (*REDACTIONS_4, REDACTION_4_DE_2026)]
    serie = recuperateur.salaries(redactions, derniere=2026)
    lues = {int(a): (t["salariale"], t["patronale"], t["article"]) for a, t in serie.items()}
    assert sorted(lues) == list(range(2012, 2027))
    assert lues[2012] == (0.0411, 0.099, "LEGIARTI000025097520")
    assert lues[2013] == (0.0411, 0.099, "LEGIARTI000026514552")
    assert lues[2019] == (0.0477, 0.099, "LEGIARTI000026514552")
    assert lues[2026] == (0.0554, 0.099, "LEGIARTI000053469930")


# -- l'âge du taux plein de 2023 à 2025, et la bascule de septembre 2026 -------
#: Circulaire Cnav n° 2026/30 du 22 septembre 2026, sur l'âge légal à Mayotte
#: depuis le 1er septembre 2023 : taux plein à 65 ans avant 1956, 65 ans et
#: 4 mois pour 1956 … 66 ans et 8 mois pour 1960, puis 67 ans pour tous les
#: assurés nés depuis 1961, « Les LFSS pour 2024 et pour 2026 n'apportent pas de
#: modifications sur l'âge d'obtention de la retraite au taux maximum ». Le
#: texte s'y prête : l'article 10 du décret n° 2003-589 (LEGIARTI000026514415,
#: du 21 octobre 2012 au 1er janvier 2026) met le taux plein à « l'âge prévu à
#: l'article 2 augmenté de cinq années », et l'article 2 dans la rédaction du
#: décret n° 2024-766 (LEGIARTI000049915788) garde son 7° : « Soixante-deux ans
#: pour les assurés nés à compter du 1er janvier 1961 ». Le nouveau calendrier
#: d'ouverture vaut, lui, pour les pensions prenant effet depuis le 1er
#: septembre 2026 (même circulaire ; décret n° 2026-345, LEGIARTI000054059636).
TAUX_PLEIN_DE_LA_CAISSE = {1955: 65.0, 1956: 65 + 4 / 12, 1960: 66 + 8 / 12,
                           1961: 67.0, 1962: 67.0, 1963: 67.0, 1965: 67.0, 1968: 67.0}


@pytest.mark.parametrize("effet", [DateMois(2023, 9), DateMois(2024, 7), DateMois(2025, 12)])
def test_de_2023_a_2025_le_taux_plein_de_mayotte_est_a_67_ans_des_1961(simulateur, effet):
    regime = simulateur.catalogue["cssm_mayotte"]
    periode = commun.periode_de_liquidation(regime, effet)
    ages = simulateur.scenario_actuel.ages_regimes
    lus = {generation: ages.ages(periode.age_table, generation)[1]
           for generation in TAUX_PLEIN_DE_LA_CAISSE}
    assert lus == pytest.approx(TAUX_PLEIN_DE_LA_CAISSE, abs=1e-6)


@pytest.mark.parametrize("effet, ouverture_1964", [
    (DateMois(2026, 8), 62.75), (DateMois(2026, 9), 62.5), (DateMois(2026, 12), 62.5)])
def test_le_calendrier_de_la_suspension_vaut_a_mayotte_des_septembre_2026(
        simulateur, effet, ouverture_1964):
    """Né en février 1964 : 62 ans et 9 mois sous le calendrier de 2023, 62 ans
    et 6 mois sous celui de la suspension, dès une pension d'octobre 2026."""
    regime = simulateur.catalogue["cssm_mayotte"]
    periode = commun.periode_de_liquidation(regime, effet)
    ages = simulateur.scenario_actuel.ages_regimes
    assert ages.ages(periode.age_table, 1964 + 1 / 12)[0] == pytest.approx(ouverture_1964)


# ---------------------------------------------------------------------------
# LA PENSION DU DÉCRET DE 1987, LIQUIDÉE À NOUVEAU AU 1er JANVIER 2003
# ---------------------------------------------------------------------------
#
# « La pension d'ancienneté et la pension proportionnelle sont calculées sur la
# base du salaire annuel moyen des cinq meilleures années civiles d'assurance »
# (décret n° 87-175, article 9, LEGIARTI000006770158), à « 1,5 p. 100 du
# salaire annuel moyen visé à l'article 9 par année civile liquidable »
# (article 11, LEGIARTI000006770160), « la durée maximum d'assurance
# susceptible d'être prise en compte » étant, « à titre transitoire », de 120
# trimestres (articles 8 et 27, LEGIARTI000006770157, LEGIARTI000006770180) ;
# aucune minoration n'est écrite. Puis « les pensions servies à la date
# d'entrée en vigueur de la présente ordonnance [...] sont liquidées à nouveau
# en application des règles établies par le présent titre, dans le cas où ce
# calcul est plus favorable à l'assuré » (ordonnance n° 2002-411, article 21,
# I, LEGIARTI000006698332), « en appliquant les règles des sections 2, 3 et 4
# du présent décret prévues pour les pensions prenant effet en 2003 » (décret
# n° 2003-589, article 16, LEGIARTI000006781035) : 50 % au taux plein, à
# soixante ans pour une pension de 2003 (article 10, II), proratisé sur 64
# trimestres (article 9), sur le salaire annuel moyen des cinq meilleures
# années (article 7, II, LEGIARTI000006781026). « L'année civile liquidable »
# se compte en trimestres ÷ 4 : le texte ne dit pas autrement.

SALAIRES_DE_1987_A_1999 = {annee: 6_000.0 for annee in range(1987, 2000)}


def _pension_de_l_an_2000() -> Carriere:
    """Né en janvier 1940, 6 000 € par an de 1987 à 1999 (13 années, 52
    trimestres), parti à soixante ans le 1er février 2000 : la pension
    proportionnelle (articles 2 et 27 : soixante ans, vingt trimestres)."""
    return Carriere.depuis_lignes(
        1940, "H", [AnneeCarriere(annee=annee, revenu=revenu, affiliation=STATUT,
                                  trimestres_valides=4)
                    for annee, revenu in SALAIRES_DE_1987_A_1999.items()],
        age_liquidation=60, mois_naissance=1,
        jour_naissance=15)


def _cinq_meilleures(macro, annee_effet: int, mois_effet: int) -> float:
    """Le salaire annuel moyen des cinq meilleures années, chacune sous le
    plafond que le modèle oppose à Mayotte avant 2005, revalorisée à la date
    d'effet par les coefficients des salaires portés au compte."""
    revalorises = sorted(
        (min(revenu, macro.plafond_de_cotisations(annee, mayotte=True))
         * macro.coefficient_revalorisation_portee_au_compte(annee, annee_effet, mois_effet)
         for annee, revenu in SALAIRES_DE_1987_A_1999.items()), reverse=True)
    return sum(revalorises[:5]) / 5


def _mayotte(regimes):
    return next(r for r in regimes if r.regime == "cssm_mayotte")


def test_une_pension_de_2000_vaut_1_5_pour_cent_par_annee_du_salaire_moyen(simulateur):
    """13 années × 1,5 % = 19,5 % du salaire moyen des cinq meilleures années,
    sans taux plein ni minoration. Le modèle prêtait la formule du régime
    général : 50 % décoté de 2,5 % par trimestre manquant avant soixante-cinq
    ans, soit 25 %, × 52/120, sur les dix meilleures années."""
    carriere = _pension_de_l_an_2000()
    # Le mois du départ suit la présomption du mois de naissance : en 2000.
    assert date_d_effet(carriere).startswith("2000-")
    moyen = _cinq_meilleures(simulateur.macro, 2000, carriere.mois_liquidation)
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date(date_d_effet(carriere))
    assert liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, 2000,
        True, 1940) == pytest.approx(moyen, rel=1e-12)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert _mayotte(resultat.pensions_par_regime).montant == pytest.approx(
        0.015 * 52 / 4 * moyen, rel=1e-9)


def test_une_pension_de_2003_prend_les_cinq_meilleures_annees(simulateur):
    """« Pour les pensions prenant effet en 2003, 2004 et 2005, le nombre
    d'années [...] est de cinq années » (article 7, II) : le modèle en prenait
    vingt-cinq, toutes les treize ici."""
    carriere = _pension_de_l_an_2000()
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date("2003-01-01")
    for annee in (2003, 2004, 2005):
        assert liquider.nombre_d_annees_retenues(
            simulateur.scenario_actuel,
            simulateur.catalogue["cssm_mayotte"].a_la_date(f"{annee}-06-01"),
            carriere, 1940) == 5
    assert liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, 2003,
        True, 1940) == pytest.approx(_cinq_meilleures(simulateur.macro, 2003, 1), rel=1e-12)


# LES ANNÉES DU SALAIRE ANNUEL MOYEN DE 2006 À 2027 (étape 2 du dossier).
# « A compter de 2006, le nombre d'années est augmenté d'un an tous les deux
# ans jusqu'en 2009 puis d'une année par an après cette date » (décret
# n° 2003-589, article 7, II, LEGIARTI000006781026, LEGIARTI000026514457) :
# 6 en 2006 et 2007, 7 en 2008 et 2009, 8 en 2010, puis un de plus par an,
# 15 en 2017 (l'exemple de la Cnav de 2013 en prend onze). « Pour les pensions
# prenant effet après le 31 décembre 2017 et avant le 1er janvier 2028 [...]
# 16 années pour l'assuré né avant 1957 ; 17 années pour l'assuré né en 1957
# [...] 24 années pour l'assuré né en 1964 », vingt-cinq dès 1965 (I ;
# rédaction du 1er janvier 2018, LEGIARTI000033155445). Le modèle en prenait
# vingt-cinq dès 2006.

ANNEES_A_LA_DATE_D_EFFET = {2006: 6, 2007: 6, 2008: 7, 2009: 7, 2010: 8, 2011: 9,
                            2012: 10, 2013: 11, 2014: 12, 2015: 13, 2016: 14,
                            2017: 15}


@pytest.mark.parametrize("annee, attendu", sorted(ANNEES_A_LA_DATE_D_EFFET.items()))
def test_de_2006_a_2017_le_salaire_moyen_prend_une_annee_de_plus(simulateur, annee,
                                                                 attendu):
    carriere = _pension_de_l_an_2000()
    for jour in (f"{annee}-01-01", f"{annee}-12-01"):
        assert liquider.nombre_d_annees_retenues(
            simulateur.scenario_actuel, simulateur.catalogue["cssm_mayotte"].a_la_date(jour),
            carriere, 1940) == attendu, jour


@pytest.mark.parametrize("generation, attendu", [
    (1945, 16), (1956, 16), (1957, 17), (1958, 18), (1960, 20), (1963, 23),
    (1964, 24), (1965, 25), (1975, 25)])
@pytest.mark.parametrize("jour", ["2018-01-01", "2020-06-01", "2024-03-01",
                                  "2026-10-01", "2027-12-01"])
def test_de_2018_a_2027_le_salaire_moyen_suit_la_generation(simulateur, generation,
                                                            attendu, jour):
    carriere = _pension_de_l_an_2000()
    assert liquider.nombre_d_annees_retenues(
        simulateur.scenario_actuel, simulateur.catalogue["cssm_mayotte"].a_la_date(jour),
        carriere, generation) == attendu


@pytest.mark.parametrize("generation", [1956, 1960, 1964, 1970])
def test_des_2028_le_salaire_moyen_revient_a_vingt_cinq_annees(simulateur, generation):
    """La table vaut « pour les pensions prenant effet [...] avant le 1er
    janvier 2028 » : au-delà, vingt-cinq années, celles du I."""
    carriere = _pension_de_l_an_2000()
    assert liquider.nombre_d_annees_retenues(
        simulateur.scenario_actuel,
        simulateur.catalogue["cssm_mayotte"].a_la_date("2028-01-01"),
        carriere, generation) == 25


def _meilleures(macro, salaires: dict, annee_effet: int, mois_effet: int,
                nombre: int) -> float:
    """Le salaire annuel moyen des ``nombre`` meilleures années, chacune sous
    le plafond de Mayotte, revalorisée à la date d'effet par les coefficients
    de Mayotte (:func:`_coefficient_de_mayotte`)."""
    revalorises = sorted(
        (min(revenu, macro.plafond_de_cotisations(annee, mayotte=True))
         * _coefficient_de_mayotte(macro, annee, annee_effet, mois_effet)
         for annee, revenu in salaires.items()), reverse=True)
    return sum(revalorises[:nombre]) / nombre


def _carriere_de_mayotte(naissance: int, salaires: dict, age: int) -> Carriere:
    return Carriere.depuis_lignes(
        naissance, "F", [AnneeCarriere(annee=annee, revenu=revenu, affiliation=STATUT,
                                       trimestres_valides=4)
                         for annee, revenu in salaires.items()],
        age_liquidation=age, mois_naissance=1, jour_naissance=15)


def test_une_pension_de_2010_prend_les_huit_meilleures_annees(simulateur):
    """Née en janvier 1950, 3 000 € de 1987 à 2001 puis 5 000 € jusqu'en 2009,
    partie à soixante ans en 2010 : les huit années à 5 000 €, et non
    vingt-cinq, qui prendraient quinze années à 3 000 €."""
    salaires = {**{a: 3_000.0 for a in range(1987, 2002)},
                **{a: 5_000.0 for a in range(2002, 2010)}}
    carriere = _carriere_de_mayotte(1950, salaires, 60)
    effet = date_d_effet(carriere)
    assert effet.startswith("2010-")
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date(effet)
    assert liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, 2010,
        True, 1950) == pytest.approx(_meilleures(
            simulateur.macro, salaires, 2010, carriere.mois_liquidation, 8), rel=1e-12)


def test_une_pension_de_2020_prend_dix_huit_annees_pour_la_generation_1958(simulateur):
    """Née en janvier 1958, 3 000 € de 1987 à 1999, 8 000 € de 2000 à 2019,
    partie à soixante-deux ans en 2020 : les dix-huit meilleures années."""
    salaires = {**{a: 3_000.0 for a in range(1987, 2000)},
                **{a: 8_000.0 for a in range(2000, 2020)}}
    carriere = _carriere_de_mayotte(1958, salaires, 62)
    effet = date_d_effet(carriere)
    assert effet.startswith("2020-")
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date(effet)
    assert liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, 2020,
        True, 1958) == pytest.approx(_meilleures(
            simulateur.macro, salaires, 2020, carriere.mois_liquidation, 18), rel=1e-12)


@pytest.fixture(scope="module")
def pension_de_l_an_2000(simulateur):
    carriere = _pension_de_l_an_2000()
    return carriere, simulateur.scenario_actuel.calculer(carriere)


def test_jusqu_en_2002_la_pension_de_2000_est_servie_aux_regles_de_1987(
        simulateur, pension_de_l_an_2000):
    import facade
    carriere, resultat = pension_de_l_an_2000
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2002).regimes)
    assert servie.aujourd_hui == pytest.approx(servie.au_depart * servie.coefficient, rel=1e-12)


def test_au_1er_janvier_2003_la_pension_de_2000_est_liquidee_a_nouveau(
        simulateur, pension_de_l_an_2000):
    """Liquidée à nouveau aux règles de 2003 : 50 % × 52/64 = 40,625 % du
    salaire moyen des cinq meilleures années, revalorisées jusqu'en 2003,
    contre 19,5 % de celui de 2000 revalorisé comme une pension. Servie en
    2003 à ce montant, que rien ne revalorise avant le 1er janvier 2004."""
    import facade
    carriere, resultat = pension_de_l_an_2000
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2003).regimes)
    attendue = 0.50 * 52 / 64 * _cinq_meilleures(simulateur.macro, 2003, 1)
    assert attendue > servie.au_depart * servie.coefficient * 2
    assert servie.aujourd_hui == pytest.approx(attendue, rel=1e-9)


def test_la_pension_liquidee_a_nouveau_se_revalorise_comme_les_pensions(
        simulateur, pension_de_l_an_2000):
    """De 2003 à 2010, le montant de 2003 suit le coefficient des pensions
    (ordonnance, article 13)."""
    import facade
    carriere, resultat = pension_de_l_an_2000
    en_2003 = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2003).regimes)
    en_2010 = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2010).regimes)
    assert en_2010.aujourd_hui / en_2003.aujourd_hui == pytest.approx(
        en_2010.coefficient / en_2003.coefficient, rel=1e-12)


# LES CONDITIONS D'OUVERTURE DU DÉCRET DE 1987 (articles 2 et 27,
# LEGIARTI000006770150 et LEGIARTI000006770180) : « une pension d'ancienneté
# aux assurés réunissant 150 trimestres d'assurance à compter de l'âge de
# soixante ans », et une pension proportionnelle à soixante-cinq ans avec
# 40 trimestres ; « à titre transitoire », les âges « sont abaissés de cinq
# ans », les durées sont de 120 et de 20 trimestres. Le régime né en 1987 ne
# donne pas 120 trimestres avant 2003 : la pension s'ouvre à soixante ans.
# Sous 20 trimestres, « à l'issue de la période transitoire prévue à
# l'article 26 » (les cinq premières années du régime), l'assuré « sera
# remboursé de la part salariale des cotisations versées », sans pension.


def _six_mille_euros(naissance: int, de: int, a: int, age: int) -> Carriere:
    """6 000 € par an, quatre trimestres par an, de ``de`` à ``a`` exclu."""
    return _carriere_de_mayotte(naissance, {annee: 6_000.0 for annee in range(de, a)}, age)


def test_avant_2003_la_pension_de_mayotte_ne_s_ouvre_pas_a_cinquante_cinq_ans(simulateur):
    """Né en janvier 1940, 32 trimestres de 1987 à 1994, parti à cinquante-cinq
    ans en 1995 : loin des 120 trimestres de la pension d'ancienneté, il n'a
    pas l'âge de la pension proportionnelle, soixante ans. Le modèle l'ouvrait
    à cinquante-cinq ans sans condition."""
    resultat = simulateur.scenario_actuel.calculer(_six_mille_euros(1940, 1987, 1995, 55))
    assert resultat.age_ouverture_opposable == 60.0
    assert not resultat.liquidation_ouverte


def test_avant_2003_la_pension_de_mayotte_s_ouvre_a_soixante_ans(simulateur):
    resultat = simulateur.scenario_actuel.calculer(_six_mille_euros(1940, 1987, 1995, 60))
    assert resultat.liquidation_ouverte
    assert _mayotte(resultat.pensions_par_regime).montant > 0


def test_de_1992_a_2002_sous_vingt_trimestres_aucune_pension_n_est_attribuee(simulateur):
    """Née en janvier 1936, 16 trimestres de 1987 à 1990, partie à soixante
    ans en 1996, après les cinq premières années du régime : la part
    salariale de ses cotisations lui est remboursée, sans pension. Le modèle
    servait 45 % × 16/120 du salaire moyen."""
    resultat = simulateur.scenario_actuel.calculer(_six_mille_euros(1936, 1987, 1991, 60))
    pension = _mayotte(resultat.pensions_par_regime)
    assert pension.montant == 0.0
    assert "20 trimestres" in pension.detail


def test_vingt_trimestres_suffisent_a_la_pension_proportionnelle(simulateur):
    """Né en janvier 1935, 20 trimestres de 1987 à 1991, parti à soixante ans
    en 1995 : 45 % × 20/120 du salaire moyen des cinq meilleures années."""
    resultat = simulateur.scenario_actuel.calculer(_six_mille_euros(1935, 1987, 1992, 60))
    assert _mayotte(resultat.pensions_par_regime).montant > 0


def test_pendant_les_cinq_premieres_annees_la_duree_ne_ferme_pas_la_pension(simulateur):
    """Né en janvier 1931, 16 trimestres de 1987 à 1990, parti à soixante ans
    en 1991 : « un système provisoire » sert les assurés des cinq premières
    années, à des règles d'arrêté préfectoral non lues, sans dépasser la
    pension du décret (article 26) ; le modèle sert ce plafond."""
    resultat = simulateur.scenario_actuel.calculer(_six_mille_euros(1931, 1987, 1991, 60))
    assert _mayotte(resultat.pensions_par_regime).montant > 0


# L'INAPTE (décret n° 87-175, article 6, LEGIARTI000006770154) : « Les
# conditions d'âge fixées à l'article 2 ne sont pas applicables aux salariés
# reconnus inaptes au travail » ; une pension d'ancienneté à cinquante-cinq ans
# avec 150 trimestres, une pension proportionnelle à soixante avec 40, que
# l'article 27 (LEGIARTI000006770180) abaisse « à titre transitoire » de cinq
# ans et ramène à 120 et à 20 trimestres : cinquante ans avec 120, hors de
# portée avant 2003, cinquante-cinq avec 20.


def _inapte(carriere: Carriere) -> Carriere:
    """La même carrière, l'inaptitude reconnue au départ."""
    from dataclasses import replace

    from retraite_notionnelle import chronologie
    return replace(carriere, chronologie=chronologie.completer(chronologie.du_resume(
        carriere.annee_naissance, carriere.sexe, carriere.mois_naissance,
        carriere.age_liquidation, carriere.nombre_enfants, carriere.naissances_enfants,
        jour_naissance=carriere.jour_naissance, invalidite={"pension": None, "inaptitude": True, "radiation": None})))


def test_de_1992_a_2002_l_inapte_part_a_cinquante_cinq_ans_avec_vingt_trimestres(simulateur):
    """Née en janvier 1940, reconnue inapte, 32 trimestres de 1987 à 1994, partie
    à cinquante-cinq ans en 1995 : la pension proportionnelle lui est ouverte,
    1,5 % par année du salaire moyen des cinq meilleures, 8 × 1,5 % = 12 %.
    Le modèle l'ouvrait à soixante ans, comme au valide."""
    salaires = {annee: 6_000.0 for annee in range(1987, 1995)}
    carriere = _inapte(_carriere_de_mayotte(1940, salaires, 55))
    assert date_d_effet(carriere).startswith("1995-")
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == 55.0
    assert resultat.liquidation_ouverte
    moyen = _meilleures(simulateur.macro, salaires, 1995, carriere.mois_liquidation, 5)
    assert _mayotte(resultat.pensions_par_regime).montant == pytest.approx(
        0.015 * 32 / 4 * moyen, rel=1e-9)


def test_de_1987_a_1991_l_inapte_part_aussi_a_cinquante_cinq_ans(simulateur):
    """Née en janvier 1935, reconnue inapte, 12 trimestres de 1987 à 1989,
    partie à cinquante-cinq ans en 1990 : l'article 6 est en vigueur dès le
    1er janvier 1987 (article 28) ; le système provisoire de l'article 26, dont
    l'arrêté préfectoral n'est ni au JORF ni en ligne, ne pallie que la durée
    d'assurance, au plafond de la pension du décret : 3 × 1,5 % du salaire
    moyen de ses trois années d'assurance. Le modèle l'ouvrait à soixante ans."""
    salaires = {annee: 6_000.0 for annee in range(1987, 1990)}
    carriere = _inapte(_carriere_de_mayotte(1935, salaires, 55))
    assert date_d_effet(carriere).startswith("1990-")
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == 55.0
    assert resultat.liquidation_ouverte
    moyen = _meilleures(simulateur.macro, salaires, 1990, carriere.mois_liquidation, 3)
    assert _mayotte(resultat.pensions_par_regime).montant == pytest.approx(
        0.015 * 12 / 4 * moyen, rel=1e-9)


def test_l_inapte_sous_vingt_trimestres_n_a_pas_de_pension(simulateur):
    """Née en janvier 1941, reconnue inapte, 16 trimestres de 1987 à 1990,
    partie à cinquante-cinq ans en 1996 : sous 20 trimestres, rien."""
    carriere = _inapte(_six_mille_euros(1941, 1987, 1991, 55))
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == 55.0
    pension = _mayotte(resultat.pensions_par_regime)
    assert pension.montant == 0.0
    assert "20 trimestres" in pension.detail


def test_l_inapte_n_ouvre_pas_avant_cinquante_cinq_ans(simulateur):
    """Née en janvier 1941, inapte, 28 trimestres, partie à cinquante-quatre ans
    en 1995 : 120 trimestres manquent pour cinquante ans, l'âge de
    cinquante-cinq n'est pas atteint."""
    carriere = _inapte(_six_mille_euros(1941, 1987, 1994, 54))
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == 55.0
    assert not resultat.liquidation_ouverte


#: Les neuf arrêtés de l'article 13 de l'ordonnance n° 2002-411, lus au
#: Journal officiel : « les pensions de vieillesse liquidées avec entrée en
#: jouissance antérieure au [1er janvier 2004 ... 1er avril 2012] sont
#: revalorisées à cette date d'un coefficient égal à [...] ».
ARRETES_DE_MAYOTTE = {"2004-01-01": 1.037, "2005-01-01": 1.031, "2006-01-01": 1.032,
                      "2007-01-01": 1.040, "2008-01-01": 1.080, "2009-04-01": 1.050,
                      "2010-04-01": 1.038, "2011-04-01": 1.044, "2012-04-01": 1.021}


def test_de_2004_a_2012_la_pension_servie_suit_les_arretes_de_mayotte(
        simulateur, pension_de_l_an_2000):
    """Servie depuis 2003, la pension reçoit les neuf arrêtés : × 1,43975 de
    2003 à 2012, et non les coefficients du régime général (× 1,16 environ)."""
    import facade
    carriere, resultat = pension_de_l_an_2000
    en_2003 = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2003).regimes)
    en_2012 = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2012).regimes)
    produit = 1.037 * 1.031 * 1.032 * 1.040 * 1.080 * 1.050 * 1.038 * 1.044 * 1.021
    assert en_2012.aujourd_hui / en_2003.aujourd_hui == pytest.approx(produit, rel=1e-12)


def _pension_de_l_an_2000_et_son_deces(simulateur, deces: str) -> Carriere:
    """La pension de l'an 2000, son titulaire marié en 1965, mort le jour
    ``deces``."""
    import dataclasses
    profil = Carriere.depuis_profil(
        1940, "H", "salarie_prive_non_cadre", 21.0, 60.0, simulateur.macro,
        conjoint={"naissance": "1945-03-01", "sexe": "F", "mariage": "1965-06",
                  "ressources": 0.0, "invalidite": None},
        deces=deces)
    return dataclasses.replace(profil, lignes=_pension_de_l_an_2000().lignes)


@pytest.mark.parametrize("deces, depuis_2003", [("2002-06-10", False), ("2008-10-10", True)])
def test_la_reversion_lit_la_pension_liquidee_a_nouveau_en_2003(simulateur, deces,
                                                                 depuis_2003):
    """« 54 % de la pension principale dont bénéficiait ou eût bénéficié
    l'assuré décédé » (décret n° 2003-589, article 17, LEGIARTI000006781037) :
    la pension principale du défunt de 2008 est celle que l'article 21 de l'ordonnance a liquidée à
    nouveau en 2003, revalorisée par les arrêtés de 2004 à 2008, non celle de
    2000. Mort en 2002, il ne laisse que celle de 2000."""
    import facade
    carriere = _pension_de_l_an_2000_et_son_deces(simulateur, deces)
    echeancier = facade.Echeancier(simulateur)
    echeancier.parcourir(carriere, 2026)
    ligne = _mayotte(echeancier.reversion.regimes)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat,
                                         int(deces[:4])).regimes)
    if depuis_2003:
        attendue = (0.50 * 52 / 64 * _cinq_meilleures(simulateur.macro, 2003, 1)
                    * 1.037 * 1.031 * 1.032 * 1.040 * 1.080)
    else:
        attendue = servie.au_depart * servie.coefficient
    assert ligne.base == pytest.approx(attendue, rel=1e-9)


def test_une_pension_de_fevrier_2009_recoit_l_arrete_d_avril_2009(simulateur):
    """Née le 15 janvier 1949, partie à soixante ans le 1er février 2009 :
    entrée en jouissance avant le 1er avril 2009, elle en reçoit l'arrêté,
    puis ceux de 2010 à 2012, et rien d'autre jusqu'à la fin de 2012."""
    import facade
    salaires = {a: 5_000.0 for a in range(1987, 2009)}
    carriere = _carriere_de_mayotte(1949, salaires, 60)
    assert date_d_effet(carriere) == "2009-02-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2012).regimes)
    assert servie.coefficient == pytest.approx(1.050 * 1.038 * 1.044 * 1.021, rel=1e-12)
    # Les arrêtés sont lus au Journal officiel, la fiabilité « haute » du fichier.
    from retraite_notionnelle.donnees.chargement import Fiabilite
    assert servie.fiabilite == Fiabilite.HAUTE


def test_une_pension_de_fevrier_2012_recoit_l_arrete_puis_le_regime_general(simulateur):
    """Partie le 1er février 2012 : l'arrêté du 1er avril 2012 (1,021), puis la
    revalorisation du régime général du 1er avril 2013 (1,013), article 13
    récrit le 19 décembre 2012."""
    import facade
    salaires = {a: 5_000.0 for a in range(1987, 2012)}
    carriere = _carriere_de_mayotte(1952, salaires, 60)
    assert date_d_effet(carriere) == "2012-02-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2013).regimes)
    assert servie.coefficient == pytest.approx(1.021 * 1.013, rel=1e-12)


def test_la_liquidation_a_nouveau_ne_lit_que_les_salaires_de_la_premiere(simulateur):
    """Une ligne de l'année du départ, 2000, n'entrait pas au salaire moyen de
    la pension de 2000 : elle n'entre pas davantage à celui de sa liquidation
    à nouveau, qui ne revalorise que jusqu'en 2003 les mêmes salaires."""
    import facade
    lignes = [AnneeCarriere(annee=annee, revenu=revenu, affiliation=STATUT,
                            trimestres_valides=4)
              for annee, revenu in SALAIRES_DE_1987_A_1999.items()]
    lignes.append(AnneeCarriere(annee=2000, revenu=500.0, affiliation=STATUT,
                                trimestres_valides=0))
    carriere = Carriere.depuis_lignes(1940, "H", lignes, age_liquidation=60, mois_naissance=1,
        jour_naissance=15)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2003).regimes)
    assert servie.aujourd_hui == pytest.approx(
        0.50 * 52 / 64 * _cinq_meilleures(simulateur.macro, 2003, 1), rel=1e-9)


def test_sans_le_taux_plein_de_2003_la_pension_n_est_pas_liquidee_a_nouveau(simulateur):
    """Parti à cinquante-six ans en février 1996 avec 36 trimestres : ni les
    soixante ans ni les 64 trimestres du taux plein de 2003 (décret
    n° 2003-589, articles 9 et 10, II). Le décret de 1987 ne lui ouvrait
    d'ailleurs aucune pension (articles 2 et 27) ; le modèle, qui l'ouvre, ne
    la liquide pas à nouveau, la minoration de 2003 attendant sa lecture."""
    import facade
    carriere = Carriere.depuis_lignes(
        1940, "H", [AnneeCarriere(annee=annee, revenu=6_000.0, affiliation=STATUT,
                                  trimestres_valides=4) for annee in range(1987, 1996)],
        age_liquidation=56, mois_naissance=1,
        jour_naissance=15)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2003).regimes)
    assert servie.a_nouveau == 0.0
    assert servie.aujourd_hui == pytest.approx(servie.au_depart * servie.coefficient, rel=1e-12)


def test_une_pension_de_2003_n_est_pas_liquidee_a_nouveau(simulateur):
    """Seules les pensions « servies à la date d'entrée en vigueur » de
    l'ordonnance, le 1er janvier 2003, le sont."""
    import facade
    carriere = Carriere.depuis_lignes(
        1943, "H", [AnneeCarriere(annee=annee, revenu=6_000.0, affiliation=STATUT,
                                  trimestres_valides=4) for annee in range(1987, 2003)],
        age_liquidation=60, mois_naissance=1,
        jour_naissance=15)
    assert date_d_effet(carriere) == "2003-02-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert all(getattr(p, "liquidee_a_nouveau", None) is None
               for p in resultat.pensions_par_regime)
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2010).regimes)
    assert servie.a_nouveau == 0.0


def test_seul_le_regime_de_mayotte_porte_les_deux_champs():
    donnees = json.loads((RACINE / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    porteurs = set()

    def parcourir(noeud, code=None):
        if isinstance(noeud, dict):
            code = noeud.get("code", code) if isinstance(noeud.get("code"), str) else code
            if "nombre_de_meilleures_annees" in noeud or "liquidee_a_nouveau_le" in noeud:
                porteurs.add(noeud.get("regime", code))
            for valeur in noeud.values():
                parcourir(valeur, code)
        elif isinstance(noeud, list):
            for valeur in noeud:
                parcourir(valeur, code)
    parcourir(donnees)
    assert porteurs == {"cssm_mayotte"}


# LE MINIMUM DE MAYOTTE (étape 1 du dossier). « Pour les assurés réunissant
# une durée minimale d'assurance, la pension de vieillesse ne peut être
# inférieure à un minimum fixé en pourcentage du salaire minimum [...]
# applicable à Mayotte » (ordonnance n° 2002-411, article 14, rédaction de
# 2003, LEGIARTI000006698325) ; « il correspond à 50 % du salaire minimum
# garanti mensuel en vigueur à Mayotte », aux conditions du taux plein
# (décret n° 2003-589, article 15, LEGIARTI000006781034), au prorata de la
# durée, comme la Cnav le calcule (exemple « Minimum contributif avant le
# 01/01/2019 - Mayotte »). Depuis le 1er janvier 2019, le montant minimal et
# ses trois paliers (article 15, III, LEGIARTI000038016451) ; depuis le
# 1er novembre 2023, ses montants de la rédaction du 22 octobre 2023
# (LEGIARTI000048241284), ceux du barème de la Cnav « Montant du minimum
# contributif - Mayotte ». Le modèle ne servait aucun minimum.


def _petite_carriere(naissance: int, mois: int, debut: int, trimestres: int, age: float,
                     revenu: float = 3_000.0) -> Carriere:
    """Des années entières à `revenu` depuis `debut`, puis une année de deux
    trimestres si le compte est impair de deux, jusqu'à `trimestres`."""
    lignes = []
    annee = debut
    reste = trimestres
    while reste > 0:
        valides = min(4, reste)
        lignes.append(AnneeCarriere(annee=annee, revenu=revenu * valides / 4,
                                    affiliation=STATUT, trimestres_valides=valides))
        reste -= valides
        annee += 1
    return Carriere.depuis_lignes(naissance, "H", lignes, age_liquidation=age,
                                  mois_naissance=mois,
                                  jour_naissance=15)


@pytest.mark.exterieure(
    "Cnav, « Minimum contributif - Mayotte », retraite de décembre 2013", pension="cssm_mayotte")
def test_le_minimum_de_2013_porte_la_pension_a_282_75_euros_par_mois(simulateur):
    """Exemple de la Cnav : retraite au 1er décembre 2013, 50 trimestres à
    Mayotte, 104 requis, l'âge du taux plein atteint ; « 588,12 × 50 ÷ 104 =
    282,75 € » par mois, 50 % du Smig mensuel de 2013 (1 176,24 €)
    proratisé, plus avantageux que la pension calculée : 3 393,00 € par an."""
    carriere = _petite_carriere(1948, 9, 2001, 50, 65 + 2 / 12)
    assert date_d_effet(carriere) == "2013-12-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    mayotte = _mayotte(resultat.pensions_par_regime)
    assert mayotte.montant == pytest.approx(3_393.00, abs=0.005)
    assert "minimum de Mayotte" in mayotte.detail


@pytest.mark.exterieure(
    "Cnav, « Minimum contributif - Mayotte », retraites de 2021", pension="cssm_mayotte")
@pytest.mark.parametrize("trimestres, cnav_mensuel", [
    # M. Y : 50 trimestres sur 124, du tiers à la moitié.
    (50, 439.32),
    # M. Z : 80 sur 124, de la moitié à 70 % ; la caisse tronque au centime.
    (80, 553.83),
])
def test_le_minimum_de_2021_suit_les_paliers_de_l_article_15(
        simulateur, trimestres, cnav_mensuel):
    """Exemples de la Cnav « Minimum contributif - Mayotte » : nés en 1956,
    partis en 2021 à l'âge du taux plein, 124 trimestres requis, minimum de
    645,45 € par mois au 1er janvier 2021 ; 60 % du minimum, plus 20 % (du
    tiers à la moitié de la durée) ou 40 % (de la moitié à 70 %) du minimum
    proratisé (article 15, III, 1° et 2°)."""
    carriere = _petite_carriere(1956, 1, 2021 - (trimestres + 3) // 4, trimestres, 65 + 4 / 12)
    assert date_d_effet(carriere) == "2021-06-01"
    part = 0.20 if trimestres < 62 else 0.40
    attendu = 12 * (0.60 * 645.45 + part * 645.45 * trimestres / 124)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    mayotte = _mayotte(resultat.pensions_par_regime)
    assert mayotte.montant == pytest.approx(attendu, rel=1e-9)
    assert mayotte.montant == pytest.approx(12 * cnav_mensuel, abs=0.12)


def test_a_70_pour_cent_de_la_duree_le_minimum_est_majore(simulateur):
    """M. B, 111 trimestres cotisés sur 124 (90 %) : « (60 % × 705.35) +
    [40 % × (705.35 × 111 ÷ 124)] = 675,77 € » par mois, soit 8 109,24 € par
    an, au minimum majoré de 2021 (article 15, III, 3°)."""
    carriere = _petite_carriere(1956, 1, 1993, 111, 65 + 4 / 12)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    mayotte = _mayotte(resultat.pensions_par_regime)
    assert mayotte.montant == pytest.approx(
        12 * (0.60 * 705.35 + 0.40 * 705.35 * 111 / 124), rel=1e-9)
    assert mayotte.montant == pytest.approx(8_109.24, abs=0.12)


def test_sous_le_tiers_de_la_duree_le_minimum_est_proratise(simulateur):
    """Sous le tiers de la durée de l'article 9, ni palier : le montant
    minimal « est réduit au prorata de cette durée » (ordonnance, article 14,
    rédaction de 2019, LEGIARTI000034110000). 30 trimestres sur 124."""
    carriere = _petite_carriere(1956, 1, 2012, 30, 65 + 4 / 12, revenu=1_500.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert _mayotte(resultat.pensions_par_regime).montant == pytest.approx(
        12 * 645.45 * 30 / 124, rel=1e-9)


def test_depuis_novembre_2023_le_minimum_est_celui_du_bareme_de_la_cnav(simulateur):
    """Né en janvier 1958, parti à soixante-sept ans au 1er février 2025, au
    taux plein de l'âge, 80 trimestres sur les 132 de sa génération (de la
    moitié à 70 %) : le minimum de 8 972,30 € par an au 1er janvier 2025
    (barème de la Cnav, circulaire 2025/8 ; rédaction du 22 octobre 2023,
    revalorisée)."""
    carriere = _petite_carriere(1958, 1, 2005, 80, 67)
    assert date_d_effet(carriere) == "2025-02-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert _mayotte(resultat.pensions_par_regime).montant == pytest.approx(
        0.60 * 8_972.30 + 0.40 * 8_972.30 * 80 / 132, rel=1e-9)


def test_sans_le_taux_plein_le_minimum_n_est_pas_du(simulateur):
    """« Attribué aux personnes qui réunissent les conditions d'obtention du
    taux plein » (article 15, I) : partie à soixante-deux ans en 2021 avec
    80 trimestres sur 124, la pension minorée reste ce qu'elle est."""
    carriere = _petite_carriere(1956, 1, 2008, 80, 62)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    mayotte = _mayotte(resultat.pensions_par_regime)
    assert "minimum de Mayotte" not in mayotte.detail
    assert mayotte.montant < 0.60 * 12 * 645.45


def test_la_pension_liquidee_a_nouveau_en_2003_est_portee_au_minimum(simulateur):
    """La liquidation à nouveau de 2003 suit « les règles établies par le
    présent titre » (ordonnance, article 21, I), le minimum de l'article 14
    compris : 3 000 € par an de 1987 à 1999, parti en février 2000, 52
    trimestres sur 64 ; 50 % du Smig mensuel du 1er janvier 2003 (510,38 €)
    × 12 × 52/64 passe la pension recalculée."""
    import facade
    carriere = Carriere.depuis_lignes(
        1940, "H", [AnneeCarriere(annee=annee, revenu=3_000.0, affiliation=STATUT,
                                  trimestres_valides=4) for annee in range(1987, 2000)],
        age_liquidation=60, mois_naissance=1,
        jour_naissance=15)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = _mayotte(facade.faire_vivre(simulateur, carriere, resultat, 2003).regimes)
    minimum = 0.50 * 510.38 * 12 * 52 / 64
    assert 0.50 * 52 / 64 * _cinq_meilleures(simulateur.macro, 2003, 1) / 2 < minimum
    assert servie.aujourd_hui == pytest.approx(minimum, rel=1e-9)


@pytest.mark.parametrize("trimestres, attendu_mensuel", [
    # Le tiers juste de 120 : « supérieure ou égale au tiers » (III, 1°).
    (40, 0.60 * 645.45 + 0.20 * 645.45 * 40 / 120),
    # 70 % juste : le montant majoré (III, 3°).
    (84, 0.60 * 705.35 + 0.40 * 705.35 * 84 / 120),
])
def test_les_bornes_des_paliers_sont_comprises(simulateur, trimestres, attendu_mensuel):
    """Né en janvier 1955, 120 trimestres requis (article 9), parti en juin
    2021 au taux plein de l'âge : à la borne, le palier du dessus."""
    carriere = _petite_carriere(1955, 1, 2021 - (trimestres + 3) // 4, trimestres, 66)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert date_d_effet(carriere).startswith("2021-")
    assert _mayotte(resultat.pensions_par_regime).montant == pytest.approx(
        12 * attendu_mensuel, rel=1e-9)


# ---------------------------------------------------------------------------
# Le plafond de la caisse avant 2005, et les coefficients de Mayotte de 2004 à
# 2012 (étape 3 du dossier `salaries-de-mayotte`).
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("annee, plafond", [
    # « 2 991 Francs (456 euros) en 1987 » (note du conseil d'administration de
    # la CSSM, mai 2021, figure 3).
    (1987, 12 * 456.0),
    # Le palier de 1988 à 1995, lu sur le tracé de la même figure (estimé).
    (1995, 12 * 532.0),
    # Le palier de 1997 à 2002 : la notice du décret n° 2003-589 dit 825 €
    # « relevé de 20 % par rapport au plafond actuel » (825 / 1,2 = 687,50).
    (2000, 12 * 686.0),
    # « 825 EUR par mois » (décret n° 2003-589, article 21, JORFARTI000002051609).
    (2003, 12 * 825.0),
    # 825 € jusqu'en juin, 912 € depuis le 1er juillet 2004 (barème Cnav).
    (2004, 6 * 825.0 + 6 * 912.0),
])
def test_le_plafond_de_la_caisse_borne_les_salaires_avant_2005(simulateur, annee, plafond):
    """Le salaire annuel moyen ne retient les salaires que « dans la limite du
    plafond annuel de cotisations » de la caisse (décret n° 87-175, articles 9
    et 21 ; décret n° 2003-589, articles 7 et 21) : le modèle prenait celui de
    la Sécurité sociale avant 2005, 17 809 € en 1987, 29 184 € en 2003."""
    assert simulateur.macro.plafond_de_cotisations(annee, mayotte=True) == pytest.approx(plafond)


def test_un_salaire_de_1995_au_dessus_du_plafond_compte_pour_le_plafond(simulateur):
    """12 000 € gagnés en 1995, seul salaire d'une assurée partie à soixante
    ans le 1er juin 2012 : 6 384 € au salaire annuel moyen, revalorisés, et non
    12 000 €."""
    carriere = Carriere.depuis_lignes(
        1952, "F", [AnneeCarriere(annee=1995, revenu=12_000.0, affiliation=STATUT,
                                  trimestres_valides=4)],
        age_liquidation=60, mois_naissance=5, jour_naissance=15)
    assert date_d_effet(carriere) == "2012-06-01"
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date("2012-06-01")
    sam = liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode, 2012, True, 1952)
    assert sam == pytest.approx(6_384.0 * _coefficient_de_mayotte(
        simulateur.macro, 1995, 2012, 6), rel=1e-12)


#: Les coefficients des arrêtés pris pour l'application de l'article 13 de
#: l'ordonnance n° 2002-411, lus au Journal officiel : « Ce coefficient majore
#: également les cotisations et salaires [...] qui servent de base au calcul
#: des pensions de vieillesse dont l'entrée en jouissance est postérieure ».
COEFFICIENTS_DE_MAYOTTE = (
    ((2004, 1), 1.037),   # arrêté du 19 janvier 2005, JORFARTI000001266643
    ((2005, 1), 1.031),   # arrêté du 25 juillet 2005, JORFARTI000002275188
    ((2006, 1), 1.032),   # arrêté du 6 février 2006, JORFARTI000001489444
    ((2007, 1), 1.040),   # arrêté du 30 mars 2007, JORFARTI000002285953
    ((2008, 1), 1.080),   # arrêté du 3 janvier 2008, JORFARTI000017958404
    ((2009, 4), 1.050),   # arrêté du 26 mai 2009, JORFARTI000020723559
    ((2010, 4), 1.038),   # arrêté du 17 juin 2010, JORFARTI000022414922
    ((2011, 4), 1.044),   # arrêté du 3 juin 2011, JORFARTI000024185603
    ((2012, 4), 1.021),   # arrêté du 16 juillet 2012, JORFARTI000026205974
)


def _coefficient_de_mayotte(macro, annee: int, annee_effet: int, mois_effet: int) -> float:
    """Le salaire de ``annee`` dans une pension prenant effet au premier jour
    de ce mois : les coefficients du régime général jusqu'en 2003, ceux des
    arrêtés de Mayotte de 2004 à 2012, puis ceux du régime général postérieurs
    au 1er avril 2012. Un arrêté d'avril de l'année N majore le salaire de
    l'année N entière, comme le barème des salaires de la Cnav."""
    if annee > 2012 or (annee_effet, mois_effet) < (2004, 1):
        return macro.coefficient_revalorisation_portee_au_compte(
            annee, annee_effet, mois_effet)
    coefficient = (macro.coefficient_revalorisation_portee_au_compte(annee, 2003, 12)
                   if annee < 2003 else 1.0)
    for (an, mois), valeur in COEFFICIENTS_DE_MAYOTTE:
        recu = an > annee or (mois > 1 and an == annee)
        if recu and (an, mois) <= (annee_effet, mois_effet):
            coefficient *= valeur
    if annee_effet > 2012:
        # Le régime général donne 1,021 au salaire de 2012 le 1er avril 2012.
        coefficient *= macro.coefficient_revalorisation_portee_au_compte(
            2012, annee_effet, mois_effet) / 1.021
    return coefficient


def _sam_d_un_seul_salaire(simulateur, annee: int, revenu: float, naissance: int,
                           mois_naissance: int, age: int) -> tuple[str, float]:
    carriere = Carriere.depuis_lignes(
        naissance, "H", [AnneeCarriere(annee=annee, revenu=revenu, affiliation=STATUT,
                                       trimestres_valides=4)],
        age_liquidation=age, mois_naissance=mois_naissance, jour_naissance=15)
    effet = date_d_effet(carriere)
    periode = simulateur.catalogue["cssm_mayotte"].a_la_date(effet)
    return effet, liquider.salaire_de_reference(
        simulateur.scenario_actuel, "cssm_mayotte", carriere, periode,
        carriere.annee_liquidation, True, naissance)


def test_un_salaire_de_2003_compte_1_440_fois_dans_une_pension_de_juin_2012(simulateur):
    """8 000 € gagnés en 2003, sous le plafond de 9 900 €, seul salaire d'un
    assuré né en mai 1952 parti à soixante ans le 1er juin 2012 : les neuf
    coefficients de Mayotte, 8 000 × 1,43975 = 11 518,00 €, quand ceux du
    régime général font environ 1,16."""
    effet, sam = _sam_d_un_seul_salaire(simulateur, 2003, 8_000.0, 1952, 5, 60)
    assert effet == "2012-06-01"
    assert sam == pytest.approx(
        8_000.0 * 1.037 * 1.031 * 1.032 * 1.040 * 1.080 * 1.050 * 1.038 * 1.044 * 1.021,
        rel=1e-9)
    assert sam == pytest.approx(11_518.0, abs=0.01)


def test_le_coefficient_d_avril_2012_ne_vaut_pas_pour_une_pension_de_mars(simulateur):
    """Né en février 1952, parti le 1er mars 2012 : l'arrêté du 16 juillet
    2012 ne majore que les salaires des pensions entrées en jouissance après
    le 31 mars 2012 ; restent les huit premiers coefficients."""
    effet, sam = _sam_d_un_seul_salaire(simulateur, 2003, 8_000.0, 1952, 2, 60)
    assert effet == "2012-03-01"
    assert sam == pytest.approx(
        8_000.0 * 1.037 * 1.031 * 1.032 * 1.040 * 1.080 * 1.050 * 1.038 * 1.044,
        rel=1e-9)


@pytest.mark.parametrize("mois_naissance, age, effet, attendu", [
    # Aucune revalorisation entre le 1er avril 2012 et le 1er avril 2013.
    (12, 60, "2013-01-01", 1.0),
    # Celle du régime général au 1er avril 2013, 1,013 (L. 161-23-1), la
    # suivante n'étant que du 1er octobre 2015.
    (5, 62, "2015-06-01", 1.013),
])
def test_apres_2012_les_coefficients_du_regime_general_suivent_ceux_de_mayotte(
        simulateur, mois_naissance, age, effet, attendu):
    """Un salaire de 2003 : les neuf coefficients de Mayotte, puis ceux du
    régime général postérieurs au 1er avril 2012, sans recompter celui du
    1er avril 2012 (1,021), que l'arrêté de Mayotte a déjà donné."""
    naissance = 1952 if effet.startswith("2013") else 1953
    obtenu, sam = _sam_d_un_seul_salaire(simulateur, 2003, 8_000.0, naissance,
                                         mois_naissance, age)
    assert obtenu == effet
    neuf = 1.037 * 1.031 * 1.032 * 1.040 * 1.080 * 1.050 * 1.038 * 1.044 * 1.021
    # Le barème de la Cnav arrondit au millième le produit des coefficients
    # (1,021 × 1,013 = 1,034273, écrit 1,034) : à 0,05 % près.
    assert sam == pytest.approx(8_000.0 * neuf * attendu, rel=5e-4)


def test_un_salaire_de_2009_recoit_l_arrete_d_avril_2009(simulateur):
    """L'arrêté du 26 mai 2009 majore les salaires « jusqu'au 31 mars 2009 » :
    le modèle, qui n'a que l'année entière, la lui donne, comme le barème des
    salaires de la Cnav donne le coefficient d'avril de l'année N à l'année N.
    Parti le 1er juin 2012 : 1,050 × 1,038 × 1,044 × 1,021."""
    _, sam = _sam_d_un_seul_salaire(simulateur, 2009, 8_000.0, 1952, 5, 60)
    assert sam == pytest.approx(8_000.0 * 1.050 * 1.038 * 1.044 * 1.021, rel=1e-9)


def test_un_salaire_de_1995_recoit_le_regime_general_jusqu_en_2003_puis_mayotte(simulateur):
    """5 000 € en 1995, sous le plafond : les coefficients du régime général
    jusqu'au 1er janvier 2003, aucun arrêté de Mayotte n'étant lu pour ces
    années (décret n° 87-175, article 10, des arrêtés préfectoraux), puis ceux
    de Mayotte jusqu'au 1er juin 2012."""
    macro = simulateur.macro
    _, sam = _sam_d_un_seul_salaire(simulateur, 1995, 5_000.0, 1952, 5, 60)
    neuf = 1.037 * 1.031 * 1.032 * 1.040 * 1.080 * 1.050 * 1.038 * 1.044 * 1.021
    assert sam == pytest.approx(
        5_000.0 * macro.coefficient_revalorisation_portee_au_compte(1995, 2003, 12) * neuf,
        rel=1e-9)


# LA MAJORATION DE DURÉE POUR ENFANTS (fiche `enfants_mayotte`). Le modèle n'en
# accordait aucune à Mayotte : la mère de trois enfants qui n'a travaillé que
# là partait sans un trimestre pour eux. Les textes, lus dans l'index LEGI :
# - décret n° 87-175, article 5 (LEGIARTI000006770153), jusqu'en 2002 : « une
#   bonification de durée d'assurance d'un an par enfant dans la limite de
#   trois » aux femmes qui ont élevé l'enfant neuf ans avant ses seize ans ;
# - ordonnance n° 2002-411, article 9 initial, et décret n° 2003-589,
#   article 4 (LEGIARTI000006781023), de 2003 à 2011 : un trimestre à la
#   naissance, puis « dans la limite de sept trimestres pour chaque
#   bénéficiaire [...] un trimestre d'assurance supplémentaire par période de
#   deux ans d'éducation », trois enfants au plus, aux femmes ;
# - ordonnance, article 9 récrit (LEGIARTI000025022551), depuis 2012 : L. 351-4,
#   I à VIII, « dans la limite de trois enfants par assuré ».


def _enfant_de_mayotte(simulateur, naissance: str, effet: str, naissances, sexe: str = "F"):
    """Les trimestres de l'enfant né ``naissance``, ou 0 s'il n'en ouvre aucun."""
    accorde = simulateur.scenario_actuel.majorations_enfants.par_enfant(
        "enfants_mayotte", sexe, naissance, effet, list(naissances))
    return 0 if accorde is None else accorde.trimestres


def test_jusqu_en_2002_un_an_par_enfant_eleve_neuf_ans(simulateur):
    """Pension de 1995 : l'enfant de quinze ans vaut quatre trimestres, celui
    de cinq ans, qui n'a pas pu être élevé neuf ans, aucun ; le père, rien."""
    nes = ["1980-03-01", "1990-03-01"]
    assert _enfant_de_mayotte(simulateur, "1980-03-01", "1995-02-01", nes) == 4
    assert _enfant_de_mayotte(simulateur, "1990-03-01", "1995-02-01", nes) == 0
    assert _enfant_de_mayotte(simulateur, "1980-03-01", "1995-02-01", nes, sexe="H") == 0


def test_jusqu_en_2002_trois_enfants_au_plus(simulateur):
    nes = ["1970-01-01", "1972-01-01", "1974-01-01", "1976-01-01"]
    assert [_enfant_de_mayotte(simulateur, jour, "1995-02-01", nes)
            for jour in nes] == [4, 4, 4, 0]


def test_de_2003_a_2011_un_trimestre_par_periode_de_deux_ans_d_education(simulateur):
    """Pension du 1er février 2010 : l'enfant de 24 ans, 1 + 7 ; celui de dix
    ans, 1 + 5 ; celui de huit mois, 1. Le régime général en donnait un par
    année d'éducation, que le modèle ne prête pas à Mayotte."""
    nes = ["1985-06-01", "2000-01-01", "2009-06-01"]
    assert [_enfant_de_mayotte(simulateur, jour, "2010-02-01", nes)
            for jour in nes] == [8, 6, 1]


def test_de_2003_a_2011_la_limite_de_sept_trimestres_se_lit_par_enfant(simulateur):
    """Lecture retenue (question au propriétaire) : la limite de sept trimestres
    d'éducation vaut pour chaque enfant, comme la majoration « par enfant
    élevé » de l'ordonnance ; trois enfants majeurs valent 24 trimestres, et
    non 1 + 1 + 1 + 7 = 10."""
    nes = ["1975-01-01", "1978-01-01", "1985-01-01"]
    assert sum(_enfant_de_mayotte(simulateur, jour, "2010-02-01", nes)
               for jour in nes) == 24


def test_de_2003_a_2011_trois_enfants_au_plus(simulateur):
    nes = ["1975-01-01", "1978-01-01", "1980-01-01", "1985-01-01"]
    assert [_enfant_de_mayotte(simulateur, jour, "2010-02-01", nes)
            for jour in nes] == [8, 8, 8, 0]


def test_depuis_2012_huit_trimestres_par_enfant_dans_la_limite_de_trois(simulateur):
    """Pension de 2015 : la majoration de L. 351-4, quatre trimestres de
    maternité et quatre d'éducation, à la mère faute d'option, pour trois
    enfants au plus. L'enfant né en 2014 en vaut huit : la majoration
    d'éducation d'un enfant de moins de quatre ans servie entière, comme au
    régime général, est un écart déclaré de la fiche, non le texte."""
    nes = ["1975-01-01", "1978-01-01", "1980-01-01", "2014-06-01"]
    assert [_enfant_de_mayotte(simulateur, jour, "2015-02-01", nes)
            for jour in nes] == [8, 8, 8, 0]
    assert _enfant_de_mayotte(simulateur, "2014-06-01", "2015-02-01", ["2014-06-01"]) == 8
    assert _enfant_de_mayotte(simulateur, "1975-01-01", "2015-02-01", nes, sexe="H") == 0


def test_la_mere_de_trois_enfants_partie_en_2010_a_vingt_quatre_trimestres(simulateur):
    """Née en janvier 1950, salariée à Mayotte de 1987 à 2009, mère de trois
    enfants nés en 1975, 1978 et 1985, partie à soixante ans le 1er février
    2010 : 3 × 8 trimestres, portés par la caisse de Mayotte. Le modèle n'en
    comptait aucun."""
    carriere = Carriere.depuis_lignes(
        1950, "F", [AnneeCarriere(annee=annee, revenu=6_000.0, affiliation=STATUT,
                                  trimestres_valides=4) for annee in range(1987, 2010)],
        age_liquidation=60, mois_naissance=1, jour_naissance=15, nombre_enfants=3,
        naissances_enfants=("1975-01-01", "1978-01-01", "1985-01-01"))
    assert date_d_effet(carriere) == "2010-02-01"
    majoration = compter.majoration_pour_enfants(
        simulateur.scenario_actuel, carriere, {"cssm_mayotte": 92}, 2010)
    assert majoration is not None
    assert (majoration.regimes, majoration.dispositifs) == (["cssm_mayotte"], ["enfants_mayotte"])
    assert majoration.trimestres == 24


def _mere_de_mayotte(simulateur, debut: int, naissances, autres=()) -> Carriere:
    """Née en janvier 1950, 6 000 € par an à Mayotte de ``debut`` à 2009,
    partie à soixante ans le 1er février 2010 ; ``autres`` : des années
    ailleurs, (année, statut)."""
    lignes = [AnneeCarriere(annee=annee, revenu=6_000.0, affiliation=STATUT,
                            trimestres_valides=4) for annee in range(debut, 2010)]
    lignes += [AnneeCarriere(annee=annee, revenu=20_000.0, affiliation=statut,
                             trimestres_valides=4) for annee, statut in autres]
    return Carriere.depuis_lignes(
        1950, "F", sorted(lignes, key=lambda ligne: ligne.annee), age_liquidation=60,
        mois_naissance=1, jour_naissance=15, nombre_enfants=len(naissances),
        naissances_enfants=tuple(naissances))


def test_les_trimestres_des_enfants_entrent_au_prorata_de_la_pension(simulateur):
    """La même mère, à Mayotte de 1998 à 2009 seulement : 48 trimestres, et
    72 avec ses enfants, sur les 92 que la durée requise de 2010 retient."""
    resultat = simulateur.scenario_actuel.calculer(
        _mere_de_mayotte(simulateur, 1998, ("1975-01-01", "1978-01-01", "1985-01-01")))
    assert _mayotte(resultat.pensions_par_regime).detail.endswith("× 72/92")


def test_avec_le_regime_general_la_majoration_du_regime_general_passe_la_premiere(simulateur):
    """Salariée en métropole de 1970 à 1986, puis à Mayotte : le régime
    général accorde la majoration de L. 351-4, huit trimestres pour chacun de
    ses quatre enfants, R. 173-15 le faisant passer avant les autres régimes
    de base ; Mayotte, qui n'en compte que trois, n'accorde rien."""
    carriere = _mere_de_mayotte(
        simulateur, 1987, ("1975-01-01", "1978-01-01", "1980-01-01", "1985-01-01"),
        autres=[(annee, "salarie_prive_non_cadre") for annee in range(1970, 1987)])
    majoration = compter.majoration_pour_enfants(
        simulateur.scenario_actuel, carriere,
        {"cssm_mayotte": 92, "regime_general": 68}, 2010)
    assert (majoration.regimes, majoration.dispositifs) == (["regime_general"], ["mda"])
    assert majoration.trimestres == 32


def test_le_jumeau_python_lit_l_autre_lecture_de_la_limite_de_sept():
    """Le jumeau Python de ``parEnfant``, la version de 2003 lue tous enfants
    confondus : 1 + 7, puis 1, puis 1 ; l'aîné de douze ans ne laisse qu'un
    trimestre d'éducation au cadet de dix ans (voir
    tests/js/mayotte-enfants.test.js)."""
    from retraite_notionnelle.donnees.tables_du_droit import MajorationsPourEnfants
    majorations = MajorationsPourEnfants(RACINE / "data")
    for version in majorations._fiches["enfants_mayotte"]["versions"]:
        if version["id"] == "ordonnance_de_2002":
            version["parametres"]["trimestres_d_education_par_beneficiaire"] = 7

    def trimestres(naissance, naissances):
        accorde = majorations.par_enfant("enfants_mayotte", "F", naissance, "2010-02-01",
                                         naissances)
        return 0 if accorde is None else accorde.trimestres

    nes = ["1975-01-01", "1978-01-01", "1985-01-01"]
    assert [trimestres(jour, nes) for jour in nes] == [8, 1, 1]
    nes = ["1998-01-01", "2000-01-01"]
    assert [trimestres(jour, nes) for jour in nes] == [7, 2]


def _a_nouveau(simulateur, naissances, avant=()):
    """La pension de Mayotte liquidée à nouveau au 1er janvier 2003 : née en
    janvier 1938, ``avant`` des années de salariée en métropole, 28 trimestres
    à Mayotte de 1987 à 1993, partie à soixante ans le 1er février 1998."""
    lignes = [AnneeCarriere(annee=annee, revenu=20_000.0, affiliation="salarie_prive_non_cadre",
                            trimestres_valides=4) for annee in avant]
    lignes += [AnneeCarriere(annee=annee, revenu=6_000.0, affiliation=STATUT,
                             trimestres_valides=4) for annee in range(1987, 1994)]
    carriere = Carriere.depuis_lignes(
        1938, "F", lignes, age_liquidation=60, mois_naissance=1, jour_naissance=15,
        nombre_enfants=len(naissances), naissances_enfants=naissances)
    assert date_d_effet(carriere) == "1998-02-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return _mayotte(resultat.pensions_par_regime).liquidee_a_nouveau


def test_liquidee_a_nouveau_en_2003_la_pension_prend_les_enfants_aux_regles_de_2003(simulateur):
    """Mère d'enfants nés en 1975, 1980 et 1990. En 1998, un an pour chacun
    des deux aînés (décret n° 87-175, article 5), le cadet n'ayant pas neuf
    ans : 36 trimestres. Liquidée à nouveau au 1er janvier 2003 « en
    appliquant les règles des sections 2, 3 et 4 du présent décret prévues
    pour les pensions prenant effet en 2003 » (décret n° 2003-589, article 16,
    l'article 4 étant de la section 2) : 1 + 7, 1 + 7 et, pour le cadet de
    huit ans à la date d'effet, 1 + 4, l'éducation comptée jusqu'à la date
    d'effet (lecture retenue de la fiche) ; 28 + 21 = 49 trimestres sur 64.
    Le modèle gardait les 36 de 1998."""
    sans = _a_nouveau(simulateur, ())
    avec = _a_nouveau(simulateur, ("1975-01-01", "1980-01-01", "1990-01-01"))
    assert avec[0] == sans[0] == "2003-01-01"
    assert avec[1] == pytest.approx(sans[1] * 49 / 28, rel=1e-9)


def test_liquidee_a_nouveau_les_enfants_du_regime_general_y_restent(simulateur):
    """Salariée en métropole de 1960 à 1986 : le régime général porte les
    deux aînés en 1998 (L. 351-4, l'enfant élevé neuf ans), et les garde ;
    le cadet de huit ans, que personne ne portait, reçoit à Mayotte en 2003
    ses 1 + 4 trimestres : 33 sur 64."""
    metropole = range(1960, 1987)
    sans = _a_nouveau(simulateur, (), avant=metropole)
    avec = _a_nouveau(simulateur, ("1975-01-01", "1980-01-01", "1990-01-01"), avant=metropole)
    assert avec[1] == pytest.approx(sans[1] * 33 / 28, rel=1e-9)


# LA MAJORATION DE MONTANT POUR TROIS ENFANTS. Le modèle majorait la pension de
# Mayotte de la mère de trois enfants (`majoration_enfants`), sans texte : ni le
# décret n° 87-175, ni l'ordonnance n° 2002-411, ni le décret n° 2003-589 ne
# majorent la pension de l'assuré parent ; seule la réversion l'est, par enfant
# de moins de seize ans (ordonnance, article 16 ; décret, article 19).
# Retirée (lot du 4 décembre, Q48) ; question à la CSSM.


def test_la_mere_de_trois_enfants_n_a_pas_de_majoration_de_montant(simulateur):
    resultat = simulateur.scenario_actuel.calculer(
        _mere_de_mayotte(simulateur, 1987, ("1975-01-01", "1978-01-01", "1985-01-01")))
    assert _mayotte(resultat.pensions_par_regime).montant > 0
    assert not [a for a in resultat.avantages_appliques if a.code == "majoration_enfants"]


def test_aucune_periode_de_mayotte_ne_porte_la_majoration_de_montant():
    import yaml
    fiche = yaml.safe_load(
        (RACINE / "data" / "reference" / "regimes" / "cssm_mayotte.yaml").read_text(encoding="utf-8"))
    assert [periode["du"] for periode in fiche["liquidation"]
            if "majoration_enfants" in periode["avantages_non_contributifs"]] == []
