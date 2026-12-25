"""Le régime complémentaire spécial des notaires d'Alsace-Moselle.

Le décret n° 51-310 du 3 mars 1951 (article 1er, LEGIARTI000006781257) institue,
« en sus » de la cotisation de base et de celle de la complémentaire de tous
les notaires, « une cotisation supplémentaire destinée à financer un régime
d'assurance vieillesse complémentaire spécial fonctionnant à titre obligatoire
entre tous les notaires du ressort de la cour d'appel de Colmar ou de la cour
d'appel de Metz ». Le modèle ne le servait pas : il est entré le 25 décembre
2026 (action 193).

LA COTISATION. La caisse des notaires (CPRN) publie son taux, 3,60 % (rapports
d'activité 2021, p. 29, et 2022, p. 25), puis 3,80 % en 2026 : « L'assiette de
cotisations est identique à celle de la section C. Le taux de cotisation est
fixé 3,80 %. » (page « mes cotisations »).

LA PENSION, DEUX RÈGLEMENTS. Celle qui prend effet avant le 18 juillet 2026 est
« en principe égale à celle qu'ils recevront, d'autre part, pour le même
exercice au titre du Régime complémentaire d'assurance vieillesse prévu par le
décret du 22 avril 1949 » (règlement du régime, article 6, arrêté du 31 mai
2017, JORFARTI000034975971). La caisse le montre : la pension moyenne de ces
notaires retraités, 91 571 € par an en 2023, vient de la section C pour
34,26 % et de ce régime pour 34,26 % aussi (rapport d'activité 2023, p. 13),
quand sa cotisation n'est que de 3,60 contre 4,10 % ; et leur représentant le
dit encore en juillet 2026, « Le supplément de retraite est égal à l'allocation
de la Section C » (Fil d'info n° 21, p. 8). Le règlement du 10 juillet 2026
(annexe, II, article 1er, LEGIARTI000054437637, en vigueur le 18) ne parle plus
d'égalité : il sert les points, aux règles de la section C, « appliquées
mutatis mutandis ». Ces points, la caisse les compte à la cotisation du
régime : « le taux appliqué sur l'assiette est respectivement de 4,10 % et
3,60 %. […] le montant de cette cotisation est divisé par la valeur
d'acquisition du point soit 17,69 € » (notice « Votre décompte de cotisation »
de 2025 ; mêmes taux et prix aux rapports d'activité 2021, p. 29, et 2022,
p. 25, pour 2022 et 2023). Elle donne ce prix au régime depuis 2020 (« Régime
de Colmar et Metz 17,69 € (stable) » pour 2021, Fil d'info n° 10, p. 2).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

DEPOT = Path(__file__).resolve().parents[1]
REGIME = "cprn_colmar_metz"
SECTION_C = "cprn_complementaire"
STATUT = "notaire_alsace_moselle"
#: Ce que les produits de l'office valent pour un euro de revenu, dans la fiche
#: de la section C, dont l'assiette est la même.
PRODUITS = 2.553


@pytest.fixture(scope="module")
def simulateur():
    from facade import Simulateur

    return Simulateur()


def _carriere(simulateur, statut: str, naissance: int, debut: float, depart: float):
    """Un notaire né le 15 janvier : le jour décide du mois où sa pension prend
    effet, donc du règlement qu'on lui applique."""
    from facade import Carriere
    from retraite_notionnelle.types_du_pont.carriere import Metier

    return Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=statut, age_debut=debut, niveau_salaire=1.5)],
        age_liquidation=depart, macro=simulateur.macro)


def _pensions(simulateur, carriere) -> dict:
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.liquidation_ouverte
    return {p.regime: p for p in resultat.pensions_par_regime}


def test_seuls_les_notaires_d_alsace_moselle_y_cotisent_depuis_1951(simulateur):
    """Le décret est du 3 mars 1951, en vigueur le 10. Le notaire de Colmar ou
    de Metz a tout ce qu'a son confrère de Lyon, et ce régime en sus."""
    regimes = simulateur.affiliations.regimes
    for annee in range(1949, 2027):
        en_sus = [REGIME] if annee >= 1951 else []
        assert sorted(regimes(STATUT, annee)) == sorted([*regimes("notaire", annee), *en_sus]), annee


#: Cent mille euros de revenu, 255 300 € de produits de l'office : 4,10 % à la
#: section C, et en sus 3,60 % jusqu'en 2025, 3,80 % en 2026.
FICHE_DE_PAIE = [
    (2022, SECTION_C, 10_467.30), (2022, REGIME, 9_190.80),
    (2025, SECTION_C, 10_467.30), (2025, REGIME, 9_190.80),
    (2026, SECTION_C, 10_467.30), (2026, REGIME, 9_701.40),
]


@pytest.mark.parametrize("annee, regime, attendu", FICHE_DE_PAIE)
def test_la_cotisation_est_un_pourcentage_des_produits_de_l_office(
        simulateur, annee, regime, attendu):
    from retraite_notionnelle import Parametres
    from retraite_notionnelle.remuneration import fiche_depuis_brut

    fiche = fiche_depuis_brut(Parametres().racine_donnees, simulateur.macro,
                              simulateur.catalogue, simulateur.affiliations,
                              STATUT, annee, 100_000.0)
    (ligne,) = [l for l in fiche.lignes if l.code == regime]
    assert ligne.salarie == pytest.approx(attendu, abs=0.01)


_FICHE_JS = """
import { readFileSync } from "node:fs";
import { CatalogueRegimes, Affiliations } from "./moteur/js/regimes.js";
import { DonneesMacro } from "./moteur/js/macro.js";
import { BaremePrelevements, ficheDepuisBrut } from "./moteur/js/remuneration.js";
const cas = JSON.parse(process.argv[1]);
const paquet = JSON.parse(readFileSync("./moteur/donnees.json", "utf8"));
const bareme = new BaremePrelevements(paquet.prelevements_remuneration);
const macro = new DonneesMacro(paquet);
const catalogue = new CatalogueRegimes(paquet);
const affiliations = new Affiliations(paquet);
process.stdout.write(JSON.stringify(cas.map(([statut, annee, regime]) => ficheDepuisBrut(
  bareme, macro, catalogue, affiliations, statut, annee, 100000)
  .lignes.find((l) => l.code === regime).salarie)));
"""


def test_la_fiche_du_site_preleve_la_meme_cotisation():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", _FICHE_JS,
         json.dumps([[STATUT, annee, regime] for annee, regime, _ in FICHE_DE_PAIE])],
        cwd=DEPOT, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr
    for (annee, regime, attendu), obtenu in zip(FICHE_DE_PAIE, json.loads(execution.stdout)):
        assert obtenu == pytest.approx(attendu, abs=0.01), (annee, regime)


@pytest.mark.parametrize("naissance, debut, depart", [
    # Assermenté en 1974, parti à 65 ans en 2015 ; en 1986, à 67 ans en 2023 ;
    # en 2005, à 66 ans en 2025, puis à 67 ans et cinq mois, le 1er juillet 2026.
    (1950, 24.0, 65.0), (1956, 30.0, 67.0), (1959, 46.0, 66.0), (1959, 46.0, 67 + 5 / 12),
])
def test_avant_le_reglement_de_2026_sa_pension_est_celle_de_la_section_c(
        simulateur, naissance, debut, depart):
    """« L'allocation ainsi versée aux intéressés sera en principe égale à celle
    qu'ils recevront, d'autre part » : 34,26 % et 34,26 % de la pension moyenne
    de 2023. Le reste est celle de leur confrère de Lyon, au centime."""
    pensions = _pensions(simulateur, _carriere(simulateur, STATUT, naissance, debut, depart))
    assert pensions[SECTION_C].montant > 0
    assert pensions[REGIME].montant == pytest.approx(pensions[SECTION_C].montant, abs=0.005)

    ailleurs = _pensions(simulateur, _carriere(simulateur, "notaire", naissance, debut, depart))
    assert set(pensions) - set(ailleurs) == {REGIME}
    for code, pension in ailleurs.items():
        assert pensions[code].montant == pytest.approx(pension.montant, abs=0.005), code


@pytest.mark.parametrize("depart, surcote", [
    # Parti le 1er août 2026, deux trimestres après l'âge du taux plein, puis le
    # 1er novembre, trois trimestres après : 1 % chacun.
    (67.5, 1.02), (67.75, 1.03),
])
def test_depuis_le_reglement_de_2026_ses_points_sont_ceux_de_sa_cotisation(
        simulateur, depart, surcote):
    """Le même notaire, un mois plus tard : ses cotisations, 3,60 % des produits
    de l'office de 2020 à 2025 et 3,80 % en 2026, sont divisées par le prix de
    leur point, 17,69 €, quand la section C en compte 4 %, puis 4,10 % ; les deux
    points se servent à 0,9422 €. Avant 2020, la caisse ne donne de prix du point
    que pour la section C (rapports d'activité 2016, p. 18, 2017, p. 16, et 2018,
    p. 25), et les points restent les siens."""
    carriere = _carriere(simulateur, STATUT, 1959, 46.0, depart)
    pensions = _pensions(simulateur, carriere)
    revenus = {ligne.annee: ligne.revenu for ligne in carriere.lignes}
    assert min(revenus) == 2005 and max(revenus) == 2026
    ecarts = {**dict.fromkeys((2020, 2021), 0.040 - 0.036),
              **dict.fromkeys(range(2022, 2026), 0.041 - 0.036), 2026: 0.041 - 0.038}
    points = sum(revenus[annee] * PRODUITS * ecart / 17.69 for annee, ecart in ecarts.items())
    de_moins = points * 0.9422 * surcote
    assert de_moins > 300
    assert pensions[SECTION_C].montant - pensions[REGIME].montant == pytest.approx(
        de_moins, abs=0.02)


@pytest.mark.parametrize("naissance, depart, coefficient", [
    # Les cas de la section C (test_sections_juridiques.py) : statuts de 2014 à
    # 2023, taux plein à 65 puis 69 ans ; depuis 2024, 67 ans.
    (1952, 62.0, 0.85), (1958, 64.0, 0.75), (1958, 66.0, 0.95),
])
def test_il_se_liquide_aux_ages_et_a_la_decote_de_la_section_c(
        simulateur, naissance, depart, coefficient):
    """« Les règles applicables aux prestations de retraite et de réversion du
    présent régime sont celles prévues aux titres II et III du règlement prévu
    pour le régime institué par le décret n° 49-578 »."""
    pensions = _pensions(simulateur, _carriere(simulateur, STATUT, naissance, 22.0, depart))
    attendu = f"coefficient d'anticipation {coefficient:.4f}"
    assert attendu in pensions[SECTION_C].detail
    assert attendu in pensions[REGIME].detail
