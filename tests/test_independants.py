"""Les artisans et les commerçants, caisse par caisse (action 138, étape 18).

Le plafond propre du RCI : de 2013 à 2024, la première tranche de la
complémentaire des indépendants (7 %) s'arrête à un plafond que la caisse
publie chaque année, et non au plafond de la sécurité sociale ; la seconde
(8 %) part de lui (D. 635-7, fiche ``rci_seuil_premiere_tranche``). Depuis
2025, le texte coupe au plafond de la sécurité sociale.

Les taux propres : au régime général depuis 2018, l'artisan et le commerçant
cotisent à leur barème (D. 633-3, fiche ``cotisation_vieillesse_independants``),
17,15 % sous le plafond et 0,60 % sur la totalité, 0,72 % depuis 2025, et non
aux 15,45 % et 2,30 à 2,51 % du salarié et de son employeur. La fiche de paie
le prélève, le compte notionnel le porte.

Les points d'avant 1973 : les années d'artisan et de commerçant de 1949 à 1972
ont leur régime, ``cancava_avant_1973`` et ``organic_avant_1973`` — des points,
un par 3 % ou 5 % du plafond (D. 634-8), servis à la valeur du point de la date
d'effet et minorés selon l'article 3 du décret n° 73-937 —, hors de la pension
alignée (L. 634-3 ; fiche ``points_avant_1973_independants``).

L'assiette abattue : pour les périodes courant à compter du 1er janvier 2025,
l'assiette sociale de l'indépendant est son revenu avant cotisations, abattu de
26 %, l'abattement borné entre 1,76 % et 130 % du plafond (L. 136-3, III ;
D. 136-5 ; fiche ``assiette_sociale_independants``). La fiche de paie reçoit
l'assiette ; son profil sait la tirer du revenu brut, et l'inverse.

Les points d'invalidité : pour chaque mois de pension d'invalidité ou
d'incapacité au métier, le RCI porte au compte le quotient, au centième, des
points cotisés avant l'invalidité par les mois d'activité qui les ont cotisés,
deux points par mois à qui n'en a cotisé aucun depuis l'arrêté du 19 juin 2024
(règlement du RCI, article 9) ; avant 2013, seize points par trimestre ou le
quotient par trimestre à l'artisan, deux points par mois au commerçant
(annexe 1, 3 ; fiche ``points_invalidite_independants``).
"""

from __future__ import annotations

import importlib.util
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, LigneRelevee, Metier
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import CatalogueRegimes
from retraite_notionnelle.remuneration import (
    ConstructeurFiche, bloc_droit_en_vigueur, charger_prelevements, smic_annuel)

from retraite_notionnelle.web.site import ErreurSite

import facade
from facade import Carriere, ConstructeurCompte, Simulateur, acquerir, compter, coordonner
from outils_pont import catalogue_du_portage, simulations_du_portage
from outils_valeurs import valeur_figee

RACINE = Path(__file__).resolve().parents[1]

#: Le plafond de cotisation RCI que la caisse a publié chaque année : circulaires
#: Cnav 2020-42 à 2023-33 de 2021 à 2024, publications du RSI puis de la
#: Sécurité sociale des indépendants avant (fiche ``rci_seuil_premiere_tranche``).
PLAFOND_RCI = {
    2013: 37_032, 2014: 37_513, 2015: 37_513, 2016: 37_546, 2017: 37_546,
    2018: 37_846, 2019: 37_960, 2020: 38_340, 2021: 38_493, 2022: 38_916,
    2023: 40_784, 2024: 42_946,
}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _tranches(catalogue, annee: int):
    premiere, seconde = sorted(catalogue["rci"].de_l_annee(annee),
                               key=lambda p: p.taux_cotisation_retraite)
    return premiere, seconde


def _bornes_du_rci(annee: int, pss: float, date: bool = True) -> list[tuple]:
    """Les bornes en euros des deux tranches du RCI, telles que le site les lit."""
    arguments = (pss, annee) if date else (pss,)
    return sorted(tuple(periode.bornes_assiette_en_euros(*arguments))
                  for periode in catalogue_du_portage().obtenir("rci").de_l_annee(annee))


@pytest.mark.exterieure(
    "Cnav, barème « Plafond de cotisations - Régime complémentaire des indépendants »")
def test_le_plafond_du_rci_est_celui_que_la_caisse_publie(simulateur):
    """Chaque année de 2013 à 2024, la première tranche s'arrête au plafond
    publié et la seconde part de lui, jusqu'à quatre plafonds de la sécurité
    sociale de l'année ; en 2013, il vaut le plafond de la sécurité sociale."""
    for annee, plafond_rci in PLAFOND_RCI.items():
        pss = simulateur.macro.plafond_securite_sociale(annee)
        assert _bornes_du_rci(annee, pss) == [(0.0, plafond_rci), (plafond_rci, 4 * pss)]
    assert PLAFOND_RCI[2013] == simulateur.macro.plafond_securite_sociale(2013)


def test_chaque_annee_d_une_periode_a_bornes_annuelles_a_sa_borne():
    """Une année sans montant retomberait sans bruit sur le plafond de la
    sécurité sociale : toute période qui en porte les couvre toutes."""
    for regime in CatalogueRegimes(RACINE_DONNEES):
        for ligne in regime.cotisation:
            for bornes in (ligne["borne_basse_par_annee"], ligne["borne_haute_par_annee"]):
                if not bornes:
                    continue
                assert ligne["au"] is not None, (regime.code, ligne["du"])
                assert [annee for annee, _ in bornes] == list(
                    range(ligne["du"], ligne["au"] + 1)), (regime.code, ligne["du"])


def test_depuis_2025_la_premiere_tranche_s_arrete_au_plafond_de_la_securite_sociale(
        simulateur):
    """D. 635-7 dans sa rédaction du 7 juillet 2024, pour les périodes courant
    à compter du 1er janvier 2025 : 8,1 % jusqu'au plafond annuel, 9,1 % au-delà."""
    catalogue = CatalogueRegimes(RACINE_DONNEES)
    for annee in (2025, 2026):
        pss = simulateur.macro.plafond_securite_sociale(annee)
        premiere, seconde = _tranches(catalogue, annee)
        assert (premiere.taux_cotisation_retraite, seconde.taux_cotisation_retraite) == (
            pytest.approx(0.081), pytest.approx(0.091))
        assert _bornes_du_rci(annee, pss) == [(0.0, pss), (pss, 4 * pss)]


def test_une_borne_annuelle_exige_l_annee():
    """Sans l'année, la borne propre ne peut pas se lire : le moteur refuse
    plutôt que de couper au plafond de la sécurité sociale."""
    with pytest.raises(ErreurSite, match="année par année"):
        _bornes_du_rci(2019, 40_524, date=False)


def _fiche(simulateur, annee: int, revenu: float, statut: str = "artisan") -> dict:
    """Ce que la fiche de paie du droit en vigueur prélève pour la retraite,
    régime par régime : (part de l'assuré, part de l'employeur)."""
    bloc = bloc_droit_en_vigueur(simulateur.catalogue, simulateur.affiliations,
                                 statut, annee)
    profil = charger_prelevements(RACINE_DONNEES).profil("independant")
    fiche = ConstructeurFiche(profil).fiche(
        annee, revenu, simulateur.macro.plafond_securite_sociale(annee),
        smic_annuel(simulateur.macro, annee), bloc)
    return {ligne.code: (ligne.salarie, ligne.employeur)
            for ligne in fiche.lignes if ligne.retraite}


def _fiche_rci(simulateur, annee: int, revenu: float) -> float:
    return _fiche(simulateur, annee, revenu)["rci"][0]


def test_la_fiche_de_paie_preleve_au_plafond_propre(simulateur):
    """60 000 € de revenu en 2019 : 7 % de 37 960 €, 8 % de 22 040 €."""
    assert _fiche_rci(simulateur, 2019, 60_000.0) == pytest.approx(
        0.07 * 37_960 + 0.08 * (60_000 - 37_960))


def _pension_rci(simulateur, niveau: float) -> float:
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="H",
        metiers=[Metier(affiliation="artisan", age_debut=21.0, niveau_salaire=niveau)],
        age_liquidation=64.0, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {p.regime: p for p in resultat.pensions_par_regime}["rci"].montant


def test_les_points_du_rci_suivent_le_plafond_propre(simulateur, request):
    """Au-dessus du plafond propre, le point de cotisation de plus achète des
    points : la pension RCI d'un artisan né en 1960 gagne quelques millièmes ;
    sous lui, rien ne bouge. Sans plafond propre, la fiche du RCI coupe ses
    deux tranches au plafond de la Sécurité sociale de l'année."""
    import re

    import facade
    from retraite_notionnelle.config import Parametres

    def au_plafond_de_l_annee(texte: str) -> str:
        return re.sub(r"    borne_(?:basse|haute)_par_annee:\n(?:      \d+: \d+\n)+", "", texte)

    copie = facade.donnees_retouchees(
        request, ("le RCI sans plafond propre",),
        {"reference/regimes/rci.yaml": au_plafond_de_l_annee})
    sans_plafond_propre = Simulateur(Parametres(racine_donnees=copie))
    propre = {niveau: _pension_rci(simulateur, niveau) for niveau in (0.8, 2.0)}
    au_plafond = {niveau: _pension_rci(sans_plafond_propre, niveau) for niveau in (0.8, 2.0)}
    assert propre[0.8] == pytest.approx(au_plafond[0.8])
    assert 1.001 < propre[2.0] / au_plafond[2.0] < 1.01


#: Le barème propre de D. 633-3 au régime général, depuis 2018 : (sous le
#: plafond, sur la totalité). LEGIARTI000031799496 et 000041967101, puis
#: LEGIARTI000049904636 pour les périodes courant depuis le 1er janvier 2025.
BAREME_PROPRE = {annee: (0.1715, 0.0060 if annee < 2025 else 0.0072)
                 for annee in range(2018, 2027)}


def test_au_regime_general_l_artisan_garde_son_bareme(simulateur):
    """Chaque année depuis 2018, la période du régime général porte le barème
    propre du non-salarié à côté des taux du salarié, qu'il ne remplace pas."""
    catalogue = CatalogueRegimes(RACINE_DONNEES)
    for annee, attendu in BAREME_PROPRE.items():
        (periode,) = [p for p in catalogue["regime_general"].de_l_annee(annee)
                      if p.assiette == "plafonnee"]
        assert periode.taux_du_cotisant(True) == pytest.approx(attendu), annee
        assert periode.taux_du_cotisant(False) == (
            periode.taux_cotisation_retraite, periode.taux_cotisation_deplafonnee)
    (avant,) = catalogue["regime_general"].de_l_annee(2017)
    assert avant.taux_du_cotisant(True) == avant.taux_du_cotisant(False)


@pytest.mark.parametrize("statut, annee", [
    ("artisan", 2019), ("commercant", 2024), ("artisan", 2025),
    ("liberal_non_reglemente", 2020), ("micro_entrepreneur", 2026),
])
def test_la_fiche_de_paie_preleve_le_bareme_propre(simulateur, statut, annee):
    """60 000 € de revenu : 17,15 % jusqu'au plafond, et 0,60 % (0,72 % depuis
    2025) sur le tout — 7 309,87 € en 2019, et non les 7 640,96 € qu'un salarié
    et son employeur versent."""
    pss = simulateur.macro.plafond_securite_sociale(annee)
    plafonne, deplafonne = BAREME_PROPRE[annee]
    assert _fiche(simulateur, annee, 60_000.0, statut)["regime_general"] == (
        pytest.approx(plafonne * pss + deplafonne * 60_000), 0.0)


def test_le_salarie_garde_ses_taux(simulateur):
    """Le salarié du privé et son employeur : 15,45 % sous le plafond et
    2,30 % sur la totalité en 2019, partagés comme la fiche le dit."""
    salarie, employeur = _fiche(simulateur, 2019, 60_000.0,
                                "salarie_prive_non_cadre")["regime_general"]
    assert salarie + employeur == pytest.approx(0.1545 * 40_524 + 0.023 * 60_000)


def test_le_compte_porte_ce_que_l_artisan_a_verse(simulateur):
    """Le compte notionnel inscrit ce qui a été versé : le barème propre au
    régime général depuis 2018, celui du RSI avant (0,50 % en 2016)."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H", affiliation="artisan", mois_naissance=1,
        age_debut=22, age_liquidation=64, niveau_salaire=2.0, profil_carriere="plat")
    constructeur = ConstructeurCompte(simulateur.macro, simulateur.catalogue,
                                      simulateur.affiliations, simulateur.indexation,
                                      simulateur.parametres)
    for annee, (code, plafonne, deplafonne) in {
            2016: ("rsi", 0.1715, 0.0050), 2019: ("regime_general", *BAREME_PROPRE[2019]),
            2025: ("regime_general", *BAREME_PROPRE[2025])}.items():
        versees = constructeur.cotisation_annuelle(carriere, annee)
        pss = simulateur.macro.plafond_securite_sociale(annee)
        revenu = versees.revenu
        assert revenu > pss
        assert dict(versees.par_regime)[code] == pytest.approx(
            plafonne * pss + deplafonne * revenu), annee


#: Quatre rédactions de D. 633-3, telles que l'index LEGI les porte, raccourcies
#: de ce que le lecteur ne lit pas : le calendrier, la dérogation en note et la
#: date d'application.
REDACTIONS_D633_3 = [
    ("LEGIARTI000028435871", "2014-01-01",
     "I. - Le taux des cotisations assises sur le revenu d'activité dans la limite du "
     "plafond est fixé à : a) 16,95 % pour l'année 2014 ; b) 17,05 % pour l'année "
     "2015 ; c) 17,15 % à compter de l'année 2016. II. - Le taux des cotisations "
     "assises sur la totalité du revenu d'activité est fixé à 0,20 %."),
    ("LEGIARTI000029924551", "2015-01-01",
     "Conformément au décret n° 2014-1531 du 17 décembre 2014 article 13 II, ces "
     "dispositions s'appliquent aux cotisations de sécurité sociale dues au titre des "
     "périodes courant à compter du 1er janvier 2015. I. - Le taux des cotisations "
     "assises sur le revenu d'activité dans la limite du plafond est fixé à : a) 17,05 % "
     "pour l'année 2015 ; b) 17,15 % à compter de l'année 2016. II. - Le taux des "
     "cotisations assises sur la totalité du revenu d'activité est fixé à : a) 0,35 % "
     "pour l'année 2015 ; b) 0,50 % pour l'année 2016 ; c) 0,60 % à compter de l'année "
     "2017."),
    ("LEGIARTI000031799496", "2016-01-01",
     "Conformément à l'article 10 II du décret n° 2015-1856 du 30 décembre 2015, pour "
     "l'année 2016, par dérogation aux dispositions de l'article D. 633-3 dans sa "
     "rédaction résultant de l'article 7 du présent décret : le taux de la cotisation "
     "mentionné au II de l'article D. 633-3 est fixé à 0,5 %. I.-Le taux des cotisations "
     "assises sur le revenu d'activité dans la limite du plafond est fixé à 17,15 %. "
     "II.-Le taux des cotisations assises sur la totalité du revenu d'activité est fixé "
     "à 0,60 %."),
    ("LEGIARTI000049904636", "2024-07-07",
     "Conformément à l’article 6 du décret n° 2024-688 du 5 juillet 2024, ces "
     "dispositions s'appliquent au calcul des cotisations et des contributions dues par "
     "les travailleurs indépendants non agricoles au titre des périodes courant à "
     "compter du 1er janvier 2025. I.-Le taux des cotisations assises sur l'assiette de "
     "cotisations dans la limite du plafond est fixé à 17,15 %. II.-Le taux des "
     "cotisations assises sur la totalité de l'assiette de cotisations est fixé à 0,72 %."),
]


def _recuperateur():
    nom = "dila_legi_taux_independants"
    chemin = RACINE / "scripts" / "fetch" / f"{nom}.py"
    specification = importlib.util.spec_from_file_location(nom, chemin)
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def test_le_bareme_se_lit_dans_les_redactions_de_d_633_3():
    """Le récupérateur date chaque taux au 1er janvier, suit le calendrier
    d'une rédaction, la dérogation de 2016 en note et la date d'application
    que la rédaction de 2024 écrit, et rend le barème que la table certifie."""
    recuperateur = _recuperateur()
    redactions = [recuperateur.lire_redaction(*r) for r in REDACTIONS_D633_3]
    assert [r["application"] for r in redactions] == [
        "2014-01-01", "2015-01-01", "2016-01-01", "2025-01-01"]
    serie = recuperateur.series(redactions)
    lues = {int(a): (t["plafonne"], t["deplafonne"]) for a, t in serie.items()}
    assert lues[2014] == (0.1695, 0.002)
    assert lues[2015] == (0.1705, 0.0035)
    assert lues[2016] == (0.1715, 0.005)
    for annee in range(2017, 2025):
        assert lues[annee] == (0.1715, 0.006), annee
    assert lues[2025] == (0.1715, 0.0072)
    for annee, attendu in BAREME_PROPRE.items():
        if annee in lues:
            assert lues[annee] == pytest.approx(attendu), annee


def test_une_redaction_illisible_arrete_le_recuperateur():
    """Rien n'est écrit plutôt qu'un taux deviné."""
    recuperateur = _recuperateur()
    with pytest.raises(ValueError, match="alinéas"):
        recuperateur.lire_redaction("LEGIARTI000000000000", "2030-01-01",
                                    "Le taux est fixé à 18 %.")


#: (revenu brut, assiette) en 2026, au plafond de 48 060 € : l'abattement de
#: 26 %, son plancher de 845,86 € et son plafond de 62 478 €, et le revenu sous
#: le plancher, qui n'a pas d'assiette.
ABATTEMENTS_2026 = [(40_000.0, 29_600.0), (2_000.0, 2_000.0 - 0.0176 * 48_060),
                    (300_000.0, 300_000.0 - 1.30 * 48_060), (500.0, 0.0)]


def _profil_independant():
    return charger_prelevements(RACINE_DONNEES).profil("independant")


def test_l_assiette_abattue_suit_l_article_l_136_3():
    """26 % du revenu brut, ni moins de 1,76 % ni plus de 130 % du plafond ;
    avant 2025, l'assiette est le revenu lui-même, et un salarié n'a pas
    d'abattement de ce genre."""
    profil = _profil_independant()
    for brut, assiette in ABATTEMENTS_2026:
        assert profil.assiette_abattue(brut, 48_060.0, 2026) == pytest.approx(assiette)
    assert profil.assiette_abattue(40_000.0, 46_368.0, 2024) == 40_000.0
    salarie = charger_prelevements(RACINE_DONNEES).profil("salarie_prive")
    assert salarie.assiette_abattue(40_000.0, 48_060.0, 2026) == 40_000.0


def test_la_reciproque_rend_le_revenu_brut():
    """Du revenu brut à l'assiette et retour, à toute hauteur, les deux coudes
    compris ; une assiette nulle rend le plancher."""
    profil = _profil_independant()
    plancher = 0.0176 * 48_060
    for brut in [plancher, *range(1_000, 400_001, 1_500), 3_253.0, 240_300.0]:
        assiette = profil.assiette_abattue(brut, 48_060.0, 2026)
        assert profil.revenu_avant_abattement(assiette, 48_060.0, 2026) == pytest.approx(
            brut), brut
    assert profil.revenu_avant_abattement(0.0, 48_060.0, 2026) == pytest.approx(plancher)
    assert profil.revenu_avant_abattement(40_000.0, 46_368.0, 2024) == 40_000.0


#: Le jumeau JavaScript : les mêmes bornes et la même ligne de fiche de paie.
_JUMEAU = """
import { readFileSync } from "node:fs";
import { CatalogueRegimes, Affiliations } from "./moteur/js/regimes.js";
import { BaremePrelevements, ConstructeurFiche, blocDroitEnVigueur }
  from "./moteur/js/remuneration.js";
const { annees, pss, fiche } = JSON.parse(process.argv[1]);
const paquet = JSON.parse(readFileSync("./moteur/donnees.json", "utf8"));
const catalogue = new CatalogueRegimes(paquet);
const bornes = annees.map((annee, rang) => catalogue.obtenir("rci").deLAnnee(annee)
  .map((p) => p.bornesAssietteEnEuros(pss[rang], annee)));
const bloc = blocDroitEnVigueur(catalogue, new Affiliations(paquet), "artisan", fiche.annee);
const profil = new BaremePrelevements(paquet.prelevements_remuneration).profil("independant");
const lignes = new ConstructeurFiche(profil).fiche(
  fiche.annee, fiche.revenu, fiche.pss, fiche.smic, bloc).lignes;
const retraite = Object.fromEntries(lignes.filter((ligne) => ligne.retraite)
  .map((ligne) => [ligne.code, [ligne.salarie, ligne.employeur]]));
const abattues = fiche.bruts.map(([brut, pss, annee]) => {
  const assiette = profil.assietteAbattue(brut, pss, annee);
  return [assiette, profil.revenuAvantAbattement(assiette, pss, annee)];
});
process.stdout.write(JSON.stringify({ bornes, retraite, abattues }));
"""


def test_le_portage_javascript_rend_les_memes_plafond_bareme_et_assiette(simulateur):
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    catalogue = simulateur.catalogue
    annees = [*PLAFOND_RCI, 2025, 2026]
    pss = [simulateur.macro.plafond_securite_sociale(annee) for annee in annees]
    bruts = [(brut, 48_060.0, 2026) for brut, _ in ABATTEMENTS_2026] + [
        (40_000.0, 46_368.0, 2024), (61_234.5, 47_100.0, 2025)]
    fiche = {"annee": 2019, "revenu": 60_000.0, "pss": pss[annees.index(2019)],
             "smic": smic_annuel(simulateur.macro, 2019), "bruts": bruts}
    profil = _profil_independant()
    attendu = {
        "bornes": [[[0.0, PLAFOND_RCI.get(annee, plafond)],
                    [PLAFOND_RCI.get(annee, plafond), 4 * plafond]]
                   for annee, plafond in zip(annees, pss)],
        "retraite": _fiche(simulateur, 2019, 60_000.0),
        "abattues": [
            [profil.assiette_abattue(brut, plafond, annee),
             profil.revenu_avant_abattement(
                 profil.assiette_abattue(brut, plafond, annee), plafond, annee)]
            for brut, plafond, annee in bruts],
    }
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", _JUMEAU,
         json.dumps({"annees": annees, "pss": pss, "fiche": fiche})],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr
    obtenu = json.loads(execution.stdout)
    assert obtenu["bornes"] == attendu["bornes"]
    assert set(obtenu["retraite"]) == set(attendu["retraite"])
    for code, (salarie, employeur) in attendu["retraite"].items():
        assert obtenu["retraite"][code] == [pytest.approx(salarie, abs=1e-9),
                                            pytest.approx(employeur, abs=1e-9)], code
    assert obtenu["abattues"] == [[pytest.approx(a, abs=1e-9), pytest.approx(b, abs=1e-9)]
                                  for a, b in attendu["abattues"]]


# -- les points d'avant 1973 -------------------------------------------------


def _carriere(affiliation: str, debut: int, fin: int, naissance: int,
              liquidation: int, part_du_plafond: float, macro) -> Carriere:
    lignes = [AnneeCarriere(annee=annee, affiliation=affiliation, trimestres_valides=4,
                            revenu=part_du_plafond * macro.plafond_securite_sociale(annee))
              for annee in range(debut, fin + 1)]
    return Carriere(annee_naissance=naissance, sexe="H", lignes=lignes,
                    age_liquidation=float(liquidation - naissance))


def _pensions(simulateur, carriere) -> dict:
    return {p.regime: p for p in simulateur.scenario_actuel.calculer(carriere)
            .pensions_par_regime}


def test_les_annees_d_avant_1973_ont_leur_regime():
    """L'artisan et le commerçant de 1949 à 1972 relèvent des droits en points ;
    la CANCAVA et l'ORGANIC alignées commencent en 1973."""
    catalogue = CatalogueRegimes(RACINE_DONNEES)
    affiliations = Simulateur().affiliations
    for statut, avant, apres in (("artisan", "cancava_avant_1973", "cancava"),
                                 ("commercant", "organic_avant_1973", "organic")):
        assert affiliations.regimes(statut, 1972) == (avant,)
        assert apres in affiliations.regimes(statut, 1973)
        assert catalogue[apres].cotisation[0]["du"] == 1973
        assert catalogue[avant].a_la_date("1960-01-01").type_calcul == "points"


@pytest.mark.parametrize("statut, regime, points", [
    ("artisan", "cancava_avant_1973", 100 / 3),
    ("commercant", "organic_avant_1973", 20.0),
])
def test_un_point_par_trois_ou_cinq_pour_cent_du_plafond(simulateur, statut, regime, points):
    """D. 634-8 : un point par 3 % du plafond chez l'artisan, par 5 % chez le
    commerçant, au plafond au plus ; servis à la valeur du 1er janvier 2025
    (10,6667 € et 14,71063 €, circulaire Cnav 2024/39). Né en janvier 1958
    avec la durée, parti à 67 ans en janvier 2025 : rien n'est minoré."""
    valeur = {"cancava_avant_1973": 10.6667, "organic_avant_1973": 14.71063}[regime]
    for part, attendus in ((2.0, points), (0.5, points / 2)):
        carriere = Carriere(annee_naissance=1958, sexe="H", age_liquidation=67.0, lignes=[
            AnneeCarriere(annee=1972, affiliation=statut, trimestres_valides=4,
                          revenu=part * simulateur.macro.plafond_securite_sociale(1972)),
            *(AnneeCarriere(annee=annee, affiliation="salarie_prive_non_cadre",
                            trimestres_valides=4, revenu=30_000.0)
              for annee in range(1973, 2025))])
        pension = _pensions(simulateur, carriere)[regime]
        assert pension.montant == pytest.approx(attendus * valeur, rel=1e-6), pension.detail


def test_les_annees_d_avant_1973_sortent_de_la_proratisation(simulateur):
    """Les treize années de 1960 à 1972 ne sont plus des annuités de la pension
    alignée, mais des points : 128 trimestres sur 150, et 346,67 points à la
    valeur de 2005 (8,0199 €)."""
    pensions = _pensions(simulateur, _carriere(
        "artisan", 1960, 2004, 1940, 2005, 0.8, simulateur.macro))
    assert "× 128/150" in pensions["cancava"].detail, pensions["cancava"].detail
    assert pensions["cancava_avant_1973"].montant == pytest.approx(
        13 * 0.8 * 100 / 3 * 8.0199, rel=1e-6)


def test_la_minoration_de_l_article_3(simulateur):
    """Un commerçant de 1955 à 1972 seul, parti à soixante ans en 1995 : 72
    trimestres tous régimes, vingt trimestres jusqu'à soixante-cinq ans, le plus
    petit des deux décomptes, à 2,5 % chacun — la moitié de ses points."""
    carriere = _carriere("commercant", 1955, 1972, 1935, 1995, 1.0, simulateur.macro)
    pension = _pensions(simulateur, carriere)["organic_avant_1973"]
    valeur = simulateur.scenario_actuel.valeurs_point.service_au(
        "organic_avant_1973", 1995, 1)[0]
    assert pension.montant == pytest.approx(18 * 20 * valeur * 0.5, rel=1e-6), pension.detail


CAS_AVANT_1973 = [
    {"statut": "artisan", "naissance": "1945-03-15", "debut": "20",
     "liquidation": "2005-04"},
    {"statut": "commercant", "naissance": "1947-06-15", "debut": "19",
     "liquidation": "2010-01"},
]


def test_les_deux_moteurs_servent_les_memes_points_d_avant_1973():
    """Le résultat entier, des six scénarios, est le même en Python et en
    JavaScript pour un artisan et un commerçant entrés avant 1973.
    Ce que le portage en rend, vu identique à ce que le moteur Python
    calculait, est figé au témoin des valeurs (action 161, étape 8o)."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sorties = simulations_du_portage(CAS_AVANT_1973)
    assert all("resultat" in sortie for sortie in sorties)
    texte = json.dumps(sorties, ensure_ascii=False)
    assert "cancava_avant_1973" in texte and "organic_avant_1973" in texte
    assert valeur_figee("points d'avant 1973", sorties) == sorties


# --- Les points d'invalidité -------------------------------------------------


def test_les_complementaires_des_artisans_et_des_commercants_portent_la_regle():
    """Chaque année, une seule période de la complémentaire porte la règle : la
    première tranche du RCI, la période de la RCO des artisans, du NRIC."""
    catalogue = CatalogueRegimes(RACINE_DONNEES)
    attendues = {"rci": ("mois", True, 2.0, (2024, 7)),
                 "rco_artisans": ("trimestre", True, 16.0, None),
                 "nric": ("mois", False, 2.0, None)}
    for code, (par, proportionnels, forfait, depuis) in attendues.items():
        regime = catalogue[code]
        for annee in range(regime.creation, 2027 if code == "rci" else 2013):
            regles = [p.points_invalidite for p in regime.de_l_annee(annee)
                      if p.points_invalidite is not None]
            assert len(regles) == 1, (code, annee)
            regle = regles[0]
            assert (regle.par, regle.proportionnels, regle.forfait,
                    regle.forfait_depuis) == (par, proportionnels, forfait, depuis)


def _invalide(simulateur, affiliation: str, naissance: int, invalidite: range,
              age_debut: float = 22.0, age_liquidation: float = 62.0):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation=affiliation, age_debut=age_debut, niveau_salaire=1.0)],
        age_liquidation=age_liquidation, macro=simulateur.macro,
        interruptions={annee: "invalidite" for annee in invalidite})
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    return carriere, coordination, droits


def _credites(droits, code: str, annees) -> dict[int, float]:
    credites: dict[int, float] = {}
    for regime, annee, points, _ in droits.points:
        if regime == code and annee in annees:
            credites[annee] = credites.get(annee, 0.0) + points
    return credites


def test_le_rci_porte_le_quotient_des_points_cotises_par_les_mois(simulateur):
    """Artisan né en 1962, à son compte depuis 1984, invalide de 2016 à 2023 :
    chaque année d'invalidité vaut douze fois le quotient, au centième, de ses
    points cotisés au RCI et à la RCO des artisans (au coefficient 0,2778 de la
    fusion) avant 2016 par ses mois d'activité, et rien d'autre ne les crédite."""
    carriere, coordination, droits = _invalide(
        simulateur, "artisan", 1962, range(2016, 2024))
    cotises = sum(points * {"rci": 1.0, "rco_artisans": 0.2778}[regime]
                  for regime, annee, points, _ in droits.points
                  if regime in ("rci", "rco_artisans") and annee < 2016)
    mois = sum(part * 12 for ligne, part in zip(carriere.lignes, facade.parts_retenues(carriere))
               if ligne.cotise and ligne.annee < 2016)
    par_mois = math.floor(cotises / math.floor(mois) * 100 + 0.5) / 100
    assert 5 < par_mois < 20
    assert _credites(droits, "rci", range(2016, 2024)) == {
        annee: pytest.approx(12 * par_mois) for annee in range(2016, 2024)}


def test_le_commercant_d_avant_2013_a_deux_points_par_mois(simulateur):
    """Commerçant invalide de 2008 à 2019 : deux points par mois au NRIC
    jusqu'en 2012, le quotient au RCI ensuite — ses points du NRIC, repris un
    pour un, par ses mois d'activité depuis 2004, la création du NRIC."""
    carriere, _, droits = _invalide(simulateur, "commercant", 1958, range(2008, 2020))
    assert _credites(droits, "nric", range(2008, 2013)) == {
        annee: pytest.approx(24.0) for annee in range(2008, 2013)}
    cotises = sum(points for regime, annee, points, _ in droits.points
                  if regime == "nric" and annee < 2008)
    mois = sum(part * 12 for ligne, part in zip(carriere.lignes, facade.parts_retenues(carriere))
               if ligne.cotise and 2004 <= ligne.annee < 2008)
    par_mois = math.floor(cotises / math.floor(mois) * 100 + 0.5) / 100
    assert _credites(droits, "rci", range(2013, 2020)) == {
        annee: pytest.approx(12 * par_mois) for annee in range(2013, 2020)}


def test_l_artisan_d_avant_2013_a_le_quotient_par_trimestre(simulateur):
    """Artisan invalide de 1995 à 2012 : chaque trimestre vaut le quotient, au
    centième, de ses points de la RCO des artisans depuis 1979 par ses
    trimestres cotisés."""
    carriere, _, droits = _invalide(simulateur, "artisan", 1955, range(1995, 2013))
    cotises = sum(points for regime, annee, points, _ in droits.points
                  if regime == "rco_artisans" and annee < 1995)
    trimestres = math.floor(sum(
        part * 12 for ligne, part in zip(carriere.lignes, facade.parts_retenues(carriere))
        if ligne.cotise and 1979 <= ligne.annee < 1995)) // 3
    par_trimestre = math.floor(cotises / trimestres * 100 + 0.5) / 100
    assert _credites(droits, "rco_artisans", range(1995, 2013)) == {
        annee: pytest.approx(4 * par_trimestre) for annee in range(1995, 2013)}


def test_sans_point_cotise_deux_points_par_mois_depuis_juillet_2024(simulateur):
    """Un artisan invalide dès sa première année n'a cotisé aucun point : rien
    jusqu'en juin 2024, deux points par mois depuis juillet — six mois de 2024,
    convention des mois non datés d'une ligne, puis toute l'année."""
    _, _, droits = _invalide(simulateur, "artisan", 1960, range(2022, 2027),
                             age_debut=62.0, age_liquidation=67.0)
    assert _credites(droits, "rci", range(2022, 2027)) == {
        2024: pytest.approx(12.0), 2025: pytest.approx(24.0), 2026: pytest.approx(24.0)}


def test_les_points_d_invalidite_relevent_la_pension_du_rci(simulateur):
    """L'artisan invalide de 2016 à 2023 garde, au RCI, l'essentiel de la
    pension qu'il aurait eue en travaillant ; sans les points, il en perdait les
    trois quarts."""
    def pension(interruptions):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1962, sexe="H",
            metiers=[Metier(affiliation="artisan", age_debut=22.0, niveau_salaire=1.0)],
            age_liquidation=62.0, macro=simulateur.macro, interruptions=interruptions)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        return {p.regime: p.montant for p in resultat.pensions_par_regime}["rci"]
    invalide = pension({annee: "invalidite" for annee in range(2016, 2024)})
    actif = pension(None)
    assert 0.6 < invalide / actif < 1.0


def test_l_invalide_qui_travaille_ne_cotise_pas_au_rci_depuis_2013(simulateur):
    """« l'assuré titulaire d'une pension d'invalidité dans les régimes
    institués par l'article L. 635-5 est exonéré du paiement de toute cotisation
    d'assurance vieillesse complémentaire » (D. 635-2, LEGIARTI000025263548,
    depuis 2013 ; « L. 632-1 » depuis le 25 mai 2020, LEGIARTI000041966510) ;
    son compte « est crédité d'un nombre de points dits "cotisés" déterminé
    selon […] l'article 9 », ses seuls points d'invalidité (règlement du RCI,
    article 2, LEGIARTI000054891719).
    L'artisan invalide de 2016 à 2023 qui exerce un commerce, à la moitié du
    salaire moyen, n'achète aucun point du RCI ces années-là : sa
    pension du RCI est celle de l'invalide qui ne travaille pas, ses points
    d'invalidité compris (le modèle lui en donnait 2 413,11 € au lieu de
    1 644,84 €)."""
    def pensions(cumul):
        metiers = [Metier(affiliation="artisan", age_debut=22.0, niveau_salaire=1.0)]
        if cumul:
            metiers.append(Metier(affiliation="commercant", age_debut=54.0, age_fin=62.0,
                                  niveau_salaire=0.5, cumul=True))
        carriere = Carriere.depuis_parcours(
            annee_naissance=1962, sexe="H", metiers=metiers, age_liquidation=62.0,
            macro=simulateur.macro,
            interruptions={annee: "invalidite" for annee in range(2016, 2024)})
        resultat = simulateur.scenario_actuel.calculer(carriere)
        return {p.regime: p.montant for p in resultat.pensions_par_regime}
    seul, actif = pensions(False), pensions(True)
    assert actif["rci"] == pytest.approx(seul["rci"])


def test_le_salarie_invalide_qui_tient_un_commerce_cotise_au_rci(simulateur):
    """L'exonération de D. 635-2 ne vaut qu'à la pension d'invalidité du régime
    des indépendants : le salarié invalide de 2016 à 2023, servi par le régime
    général, qui tient un commerce, en achète les points du RCI comme s'il
    n'était pas invalide. Parti à soixante-sept ans : l'âge du taux plein, que
    l'invalidité n'avance pas, ne sépare pas les deux pensions."""
    def rci(interruptions):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1962, sexe="H", macro=simulateur.macro, age_liquidation=67.0,
            metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=22.0,
                            niveau_salaire=1.0),
                     Metier(affiliation="commercant", age_debut=54.0, age_fin=62.0,
                            niveau_salaire=0.5, cumul=True)],
            interruptions=interruptions)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        return {p.regime: p.montant for p in resultat.pensions_par_regime}["rci"]
    assert rci({annee: "invalidite" for annee in range(2016, 2024)}) == pytest.approx(
        rci(None))


CAS_INVALIDITE = [
    {"statut": "artisan", "naissance": "1962-03-15", "debut": "22",
     "liquidation": "2024-04", "interruptions": "2016:2023:invalidite"},
    {"statut": "commercant", "naissance": "1958-03-15", "debut": "22",
     "liquidation": "2020-04", "interruptions": "2008:2019:invalidite"},
    {"statut": "artisan", "naissance": "1955-06-15", "debut": "20",
     "liquidation": "2017-07", "interruptions": "1995:2016:invalidite"},
]


def test_les_deux_moteurs_servent_les_memes_points_d_invalidite():
    """Le résultat entier, des six scénarios, est le même en Python et en
    JavaScript pour trois indépendants invalides.
    Ce que le portage en rend, vu identique à ce que le moteur Python
    calculait, est figé au témoin des valeurs (action 161, étape 8o)."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sorties = simulations_du_portage(CAS_INVALIDITE)
    assert all("resultat" in sortie for sortie in sorties)
    texte = json.dumps(sorties, ensure_ascii=False)
    assert valeur_figee("points d'invalidité", sorties) == sorties


# --- Le conjoint collaborateur ------------------------------------------------


def _conjoint(simulateur, affiliation: str, revenus: dict[int, float],
              naissance: int = 1962, liquidation: int = 2026):
    carriere = Carriere.depuis_releve(
        annee_naissance=naissance, sexe="F", age_liquidation=float(liquidation - naissance),
        releve=[LigneRelevee(annee, affiliation, revenu) for annee, revenu in revenus.items()],
        macro=simulateur.macro)
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    return carriere, droits


@pytest.mark.parametrize("affiliation", ["conjoint_collaborateur_artisan",
                                         "conjoint_collaborateur_commercant"])
def test_sans_revenu_le_conjoint_cotise_au_tiers_du_plafond(simulateur, affiliation):
    """Depuis l'affiliation obligatoire de 2007, une année d'emploi du conjoint
    collaborateur sans revenu cotise sur « un revenu forfaitaire égal au tiers
    du plafond » (D. 633-19-2, 1°), l'option que la caisse applique à défaut de
    choix (R. 662-1) ; avant, l'assurance volontaire non souscrite ne valide
    rien. Un revenu saisi est l'assiette choisie, et reste tel quel."""
    macro = simulateur.macro
    carriere, _ = _conjoint(simulateur, affiliation,
                            {2005: 0.0, 2006: 0.0, 2007: 0.0, 2019: 0.0, 2020: 9000.0})
    lignes = {ligne.annee: ligne for ligne in carriere.lignes}
    assert lignes[2005].revenu == lignes[2006].revenu == 0.0
    assert lignes[2005].trimestres_valides == 0
    for annee in (2007, 2019):
        assert lignes[annee].revenu == pytest.approx(macro.plafond_securite_sociale(annee) / 3)
        assert lignes[annee].trimestres_valides == 4
    assert lignes[2020].revenu == 9000.0


def test_le_conjoint_route_ses_regimes():
    """Le régime de base des artisans ou des commerçants dès l'assurance
    volontaire de 1983, la complémentaire de sa profession depuis 2007, le RCI
    depuis 2013, le régime général depuis 2018."""
    affiliations = Simulateur().affiliations
    attendus = {"conjoint_collaborateur_artisan": {
                    1983: ["cancava"], 2006: ["rsi"], 2007: ["rsi", "rco_artisans"],
                    2013: ["rsi", "rci"], 2018: ["regime_general", "rci"]},
                "conjoint_collaborateur_commercant": {
                    1983: ["organic"], 2006: ["rsi"], 2007: ["rsi", "nric"],
                    2013: ["rsi", "rci"], 2018: ["regime_general", "rci"]}}
    for code, debuts in attendus.items():
        assert affiliations.sans_employeur(code)
        assert {p["debut"]: p["regimes"] for p in affiliations.periodes(code)} == debuts


def test_le_forfait_ouvre_les_points_du_rci_et_de_la_complementaire(simulateur):
    """La complémentaire cotise sur le revenu retenu pour la base
    (D. 635-10-2) : au forfait, le conjoint d'un artisan acquiert les points
    qu'acquiert l'artisan au tiers du plafond, à la RCO des artisans de 2009 à
    2012 et au RCI depuis. En 2007 et en 2008, l'artisan cotise sur
    l'avant-dernière année, et le conjoint sur son forfait de l'année :
    `test_le_conjoint_collaborateur_cotise_au_rco_sur_l_assiette_de_l_annee`."""
    macro = simulateur.macro
    annees = range(2007, 2026)
    _, conjoint = _conjoint(simulateur, "conjoint_collaborateur_artisan",
                            {annee: 0.0 for annee in annees})
    _, artisan = _conjoint(simulateur, "artisan",
                           {annee: macro.plafond_securite_sociale(annee) / 3
                            for annee in annees})
    for code, periode in (("rco_artisans", range(2009, 2013)), ("rci", range(2013, 2026))):
        attendus = _credites(artisan, code, periode)
        assert set(attendus) == set(periode)
        assert _credites(conjoint, code, periode) == {
            annee: pytest.approx(points) for annee, points in attendus.items()}


CAS_CONJOINT = [
    {"statut": "artisan", "naissance": "1962-03-15", "liquidation": "2026-04",
     "releve": "\n".join(f"{annee}:conjoint_collaborateur_artisan:0"
                         for annee in range(1990, 2026))},
    {"statut": "commercant", "naissance": "1960-03-15", "liquidation": "2024-04",
     "releve": "\n".join(f"{annee}:conjoint_collaborateur_commercant:"
                         f"{0 if annee % 3 else 7500}" for annee in range(1985, 2024))},
]


def test_les_deux_moteurs_servent_les_memes_droits_au_conjoint():
    """Le résultat entier, des six scénarios, est le même en Python et en
    JavaScript pour deux conjoints collaborateurs, au forfait et à l'option.
    Ce que le portage en rend, vu identique à ce que le moteur Python
    calculait, est figé au témoin des valeurs (action 161, étape 8o)."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sorties = simulations_du_portage(CAS_CONJOINT)
    assert all("resultat" in sortie for sortie in sorties)
    texte = json.dumps(sorties, ensure_ascii=False)
    assert "rco_artisans" in texte and "nric" in texte
    assert valeur_figee("droits au conjoint", sorties) == sorties


# --- Les dispenses de l'assiette minimale ---------------------------------------


def _dispense(simulateur, affiliation: str, motif: str, annees, revenu: float = 3000.0,
              naissance: int = 1962, liquidation: int = 2027):
    releve = [LigneRelevee(annee, affiliation, revenu, dispense_assiette_minimale=motif)
              for annee in annees]
    carriere = simulateur.carriere_releve(naissance, "F", releve,
                                          float(liquidation - naissance))
    return carriere, {ligne.annee: ligne for ligne in carriere.lignes}


def test_les_familles_des_dispenses_sont_celles_de_l_assiette_minimale():
    """Les statuts que `dispenses_assiette_minimale.yaml` range par famille
    sont ceux qui subissent l'assiette minimale, ni plus ni moins."""
    from retraite_notionnelle.donnees.chargement import (
        charger_assiettes_minimales, charger_yaml)
    familles = charger_yaml(RACINE_DONNEES / "reference" / "legislation"
                            / "dispenses_assiette_minimale.yaml")["familles"]
    ranges = [s for statuts in familles.values() for s in statuts]
    assert len(ranges) == len(set(ranges))
    assert set(ranges) == {s for r in charger_assiettes_minimales(RACINE_DONNEES)
                           for s in r.statuts}


def test_le_rsa_dispense_de_l_assiette_minimale_depuis_2016(simulateur):
    """L. 131-6-3, de la loi n° 2015-1702, puis L. 613-11 : l'artisan au RSA qui
    déclare 3 000 € cotise sur 3 000 € depuis 2016, et ne valide que ce qu'ils
    valident ; avant, rien ne l'en dispensait."""
    _, sans = _dispense(simulateur, "artisan", "", range(2014, 2026))
    _, rsa = _dispense(simulateur, "artisan", "rsa", range(2014, 2026))
    for annee in (2014, 2015):
        assert rsa[annee].dispense_assiette_minimale == ""
        assert rsa[annee].assiette_minimale_base == sans[annee].assiette_minimale_base > 0
        assert rsa[annee].trimestres_valides == sans[annee].trimestres_valides
    for annee in range(2016, 2026):
        assert rsa[annee].dispense_assiette_minimale == "rsa"
        assert rsa[annee].assiette_minimale_base == 0.0
        assert rsa[annee].revenu == sans[annee].revenu == 3000.0
    assert sans[2025].trimestres_valides == 3 and rsa[2025].trimestres_valides == 1


def test_l_activite_saisonniere_depuis_2020_et_les_dispenses_de_d_642_4(simulateur):
    """L'activité accessoire saisonnière, depuis la loi n° 2019-1446 ; le libéral
    dont l'activité n'est pas principale, de 2004 à 2015 seulement (D. 642-4),
    et jamais l'artisan."""
    _, saison = _dispense(simulateur, "commercant", "activite_saisonniere",
                          range(2018, 2022))
    assert [saison[a].assiette_minimale_base == 0.0 for a in range(2018, 2022)] == [
        False, False, True, True]
    _, liberal = _dispense(simulateur, "profession_liberale", "activite_non_principale",
                           range(2014, 2018))
    assert [liberal[a].dispense_assiette_minimale for a in range(2014, 2018)] == [
        "activite_non_principale", "activite_non_principale", "", ""]
    _, artisan = _dispense(simulateur, "artisan", "pensionne", range(2010, 2012))
    assert all(ligne.assiette_minimale_base > 0 for ligne in artisan.values())
    with pytest.raises(ValueError, match="inconnue"):
        _dispense(simulateur, "artisan", "chomage", range(2020, 2021))


def test_le_rsa_ecarte_aussi_le_minimum_de_la_carpimko(simulateur):
    """L. 613-11 couvre « le cas échéant » les complémentaires des libéraux
    (L. 644-1, L. 644-2) : le demi-plafond de la CARPIMKO, en 2026, ne s'oppose
    pas à l'infirmière au RSA ; la dispense de D. 642-4, elle, ne touchait que
    la base."""
    def carpimko(motif, fin):
        carriere, _ = _dispense(simulateur, "auxiliaire_medical", motif,
                                range(2010, fin + 1), liquidation=2028)
        return next(p["montant"] for p in simulateur.simuler(carriere).dictionnaire()
                    ["scenarios"]["actuel"]["par_regime"]
                    if p["regime"] == "carpimko_complementaire")

    assert carpimko("rsa", 2025) == pytest.approx(carpimko("", 2025))
    assert carpimko("rsa", 2026) < carpimko("", 2026)
    assert carpimko("activite_non_principale", 2026) == pytest.approx(carpimko("", 2026))


#: Le jumeau JavaScript : les lignes d'un relevé qui porte des dispenses, et
#: le résultat entier.
_JUMEAU_DISPENSES = """
import { readFileSync } from "node:fs";
import { Simulateur } from "./moteur/js/simulateur.js";
const cas = JSON.parse(process.argv[1]);
const simulateur = new Simulateur(JSON.parse(readFileSync("./moteur/donnees.json", "utf8")));
const sortie = cas.map(({ releve, naissance, age }) => {
  const carriere = simulateur.carriereReleve({
    annee_naissance: naissance, sexe: "F", releve, age_liquidation: age });
  return {
    lignes: carriere.lignes.map((l) => [l.annee, l.trimestres_valides,
      l.assiette_minimale_base, l.dispense_assiette_minimale]),
    resultat: simulateur.simuler(carriere).dictionnaire(),
  };
});
process.stdout.write(JSON.stringify(sortie));
"""


@pytest.fixture
def deux_moteurs(request):
    """Ce qui rend les lignes de chaque relevé, par année, au portage, une
    fois vérifié que ses lignes et son résultat entier sont ceux que le témoin
    des valeurs a figés : le moteur Python les rendait identiques au
    milliardième près quand ils l'ont été (action 161, étape 8p).
    Une fixture, et non une fonction : la garde des présomptions saute les
    tests qui la demandent, `"node"` lu dans sa source (`tests/conftest.py`),
    le portage ne décalant pas les siennes."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")

    def confronter(cas) -> list[dict]:
        execution = subprocess.run(
            ["node", "--input-type=module", "-e", _JUMEAU_DISPENSES, json.dumps(cas)],
            cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
        assert execution.returncode == 0, execution.stderr[-2000:]
        sorties = json.loads(execution.stdout)
        assert valeur_figee(request.node.name, sorties) == sorties
        return [{annee: SimpleNamespace(annee=annee, trimestres_valides=trimestres,
                                        assiette_minimale_base=assiette,
                                        dispense_assiette_minimale=dispense)
                 for annee, trimestres, assiette, dispense in sortie["lignes"]}
                for sortie in sorties]

    return confronter


def test_les_deux_moteurs_servent_les_memes_droits_aux_dispenses(deux_moteurs):
    """Les lignes et le résultat entier, en Python et en JavaScript, pour un
    artisan au RSA puis saisonnier et une infirmière libérale au RSA."""
    cas = [
        {"naissance": 1962, "age": 65.0, "releve": [
            {"annee": a, "affiliation": "artisan", "revenu": 3000.0 + 100 * (a % 7),
             "dispense_assiette_minimale": ("" if a < 2016 else "rsa" if a < 2021
                                            else "activite_saisonniere")}
            for a in range(1995, 2027)]},
        {"naissance": 1963, "age": 65.0, "releve": [
            {"annee": a, "affiliation": "auxiliaire_medical", "revenu": 4000.0,
             "dispense_assiette_minimale": "rsa" if a % 2 else "activite_non_principale"}
            for a in range(2005, 2028)]},
    ]
    _, infirmiere = deux_moteurs(cas)
    assert any(not l.dispense_assiette_minimale and l.assiette_minimale_base > 0
               for l in infirmiere.values())


# --- L'assiette minimale, de 1973 à nos jours ------------------------------------

FRANCS_PAR_EURO = 6.55957


@pytest.mark.exterieure("Cnav, barème de l'assiette minimale des indépendants")
def test_l_assiette_minimale_des_artisans_et_commercants_court_depuis_1973(deux_moteurs):
    """« Toutefois, le montant de la cotisation annuelle ne peut être inférieur
    à celui de la cotisation qui serait due au titre d'un revenu égal à 200 fois
    le montant horaire du salaire minimum de croissance en vigueur le 1er janvier
    de l'année considérée » (décret n° 73-76 du 22 janvier 1973, article 2,
    LEGIARTI000006765785, du 24 janvier 1973 au 21 décembre 1985, que D. 633-2
    reprend mot pour mot) : l'artisane et la commerçante qui déclarent 100 € par
    an cotisent sur 910 F en 1973, 2 586 F en 1980 et 4 556 F en 1984, ce que
    les tables de la caisse publient, et valident un trimestre chaque année ;
    en 1972, aux caisses d'avant l'alignement, aucun minimum. Dans les deux
    moteurs."""
    lignes = deux_moteurs([
        {"naissance": 1945, "age": 65.0, "releve": [
            {"annee": a, "affiliation": metier, "revenu": 100.0} for a in range(1970, 1990)]}
        for metier in ("artisan", "commercant")])
    for metier in lignes:
        assert metier[1972].assiette_minimale_base == 0.0
        for annee, francs in ((1973, 910), (1980, 2586), (1984, 4556)):
            assert metier[annee].assiette_minimale_base == pytest.approx(
                francs / FRANCS_PAR_EURO, rel=1e-6), annee
            assert metier[annee].trimestres_valides == 1, annee


def test_l_assiette_minimale_de_2022_est_celle_du_decret_n_2022_1438(deux_moteurs):
    """« Par dérogation aux articles D. 633-2 et D. 642-4 du code de la sécurité
    sociale, la cotisation annuelle due au titre de l'année 2022 en application
    des articles L. 633-1 et L. 642-1 du même code ne peut être calculée sur une
    assiette inférieure à 4 758 euros » (décret n° 2022-1438 du 16 novembre
    2022, article 1er, JORFARTI000046566175) : de quoi « valider trois
    trimestres », dit sa notice, à 1 585,50 € le trimestre, quand 11,5 % du
    plafond gelé, 4 730,64 €, n'en valident que deux. L'artisane et la libérale
    qui déclarent 3 000 € par an valident trois trimestres en 2021, en 2022 et
    en 2023. Dans les deux moteurs."""
    lignes = deux_moteurs([
        {"naissance": 1962, "age": 64.0, "releve": [
            {"annee": a, "affiliation": metier, "revenu": 3000.0} for a in range(2020, 2025)]}
        for metier in ("artisan", "profession_liberale")])
    for metier in lignes:
        assert metier[2021].assiette_minimale_base == pytest.approx(4730.64)
        assert metier[2022].assiette_minimale_base == 4758.0
        assert [metier[a].trimestres_valides for a in (2021, 2022, 2023)] == [3, 3, 3]



def test_le_minimum_s_oppose_a_l_annee_cotisee_au_revenu_nul(simulateur):
    """Ni le décret n° 73-76 (article 2), ni D. 633-2, ni, pour la
    complémentaire, le décret n° 78-351 (article 3, I), D. 635-4 et D. 635-2
    n'exceptent l'année où le revenu déclaré est nul : « le montant de la
    cotisation annuelle ne peut être inférieur à » celle de 200 heures du Smic
    (D. 633-2, LEGIARTI000006737879), puis « ne peut être calculée sur une
    assiette inférieure à 11,5 % » du plafond (LEGIARTI000041966730). L'artisan
    et le commerçant qui déclarent 0 € en 2010 cotisent sur 200 × 8,86 € =
    1 772 €, un trimestre ; en 2020, sur 11,5 % de 41 136 € = 4 730,64 €, trois
    trimestres à 1 522,50 € : autant qu'à 1 €."""
    for metier in ("artisan", "commercant"):
        _, nul = _dispense(simulateur, metier, "", range(2008, 2023), revenu=0.0)
        _, un = _dispense(simulateur, metier, "", range(2008, 2023), revenu=1.0)
        assert nul[2010].assiette_minimale_base == pytest.approx(1772.0)
        assert nul[2020].assiette_minimale_base == pytest.approx(4730.64)
        assert [nul[a].trimestres_valides for a in (2010, 2020)] == [1, 3]
        for annee in range(2008, 2023):
            assert nul[annee].assiette_minimale_base == un[annee].assiette_minimale_base
            assert nul[annee].trimestres_valides == un[annee].trimestres_valides
    # Le relevé qui ne porte aucun trimestre à l'année au revenu nul dit qu'elle
    # n'a rien cotisé : la caisse fait foi, et la complémentaire n'en reçoit rien.
    carriere = simulateur.carriere_releve(
        1962, "F", [LigneRelevee(2015, "artisan", 0.0, trimestres=0)], 64.0)
    (ligne,) = [l for l in carriere.lignes if l.annee == 2015]
    assert (ligne.assiette_minimale_base, ligne.trimestres_valides) == (0.0, 0)

# --- Le revenu cotisé -----------------------------------------------------------


@pytest.mark.exterieure(
    "Assurance retraite, « Détermination des trimestres cotisés au régime des indépendants "
    "», juin 2023")
def test_les_trimestres_cotises_de_l_exemple_de_la_caisse(simulateur):
    """L'exemple de la caisse, « Détermination des trimestres cotisés au régime
    des indépendants par année civile » (version du 2 juin 2023) : 1 000 € de
    cotisations de retraite de base versées en 2016, au taux de 17,65 %, font un
    « revenu cotisé » de 5 665,72 € et valident 3,90 trimestres, « arrondis à 3
    trimestres cotisés », sur un revenu minimum de 1 450,50 € par trimestre. Le
    modèle, qui porte au compte le revenu de la cotisation définitive (D. 633-10,
    R. 634-1 ; action 177, étape 5), en valide autant."""
    revenu_cotise = 1000.0 / 0.1765
    assert revenu_cotise == pytest.approx(5665.72, abs=0.005)
    carriere = simulateur.carriere_releve(
        1962, "F", [LigneRelevee(2016, "artisan", revenu_cotise)], 64.0)
    (annee,) = [ligne for ligne in carriere.lignes if ligne.annee == 2016]
    assert annee.trimestres_valides == 3


# --- L'assiette du RCO des artisans : l'avant-dernière année (action 177, étape 9) ---

#: Le jumeau JavaScript : les points que chaque relevé crédite, régime par
#: régime et année par année, au portage.
_JUMEAU_POINTS = """
import { readFileSync } from "node:fs";
import { Simulateur } from "./moteur/js/simulateur.js";
import { acquerir } from "./moteur/js/droit/acquerir.js";
import { compter } from "./moteur/js/droit/compter.js";
import { coordonner } from "./moteur/js/droit/coordonner.js";
const cas = JSON.parse(process.argv[1]);
const simulateur = new Simulateur(JSON.parse(readFileSync("./moteur/donnees.json", "utf8")));
const actuel = simulateur.scenarioActuel;
const sortie = cas.map(({ releve, naissance, age }) => {
  const carriere = simulateur.carriereReleve({
    annee_naissance: naissance, sexe: "F", releve, age_liquidation: age });
  const coordination = coordonner(actuel, carriere);
  const droits = acquerir(actuel, coordination, compter(actuel, coordination));
  return droits.points.map(([code, annee, points]) => [code, annee, points]);
});
process.stdout.write(JSON.stringify(sortie));
"""


@pytest.fixture
def points_des_deux_moteurs():
    """Ce qui rend, pour chaque relevé, les points crédités par le portage :
    ``{"javascript": [...]}``, chaque relevé y donnant ``{(régime, année):
    points}``. Son jumeau Python, qui les rendait identiques, n'y est plus
    confronté (action 161, étape 8p) : chaque test tient le portage aux
    points que les textes donnent."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")

    def sommer(credits) -> dict[tuple[str, int], float]:
        total: dict[tuple[str, int], float] = {}
        for code, annee, points in credits:
            total[(code, annee)] = total.get((code, annee), 0.0) + points
        return total

    def calculer(cas) -> dict[str, list[dict[tuple[str, int], float]]]:
        execution = subprocess.run(
            ["node", "--input-type=module", "-e", _JUMEAU_POINTS, json.dumps(cas)],
            cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
        assert execution.returncode == 0, execution.stderr[-2000:]
        return {"javascript": [sommer(credits) for credits in json.loads(execution.stdout)]}

    return calculer


def _releve(metier: str, revenus: dict[int, float]) -> list[dict]:
    return [{"annee": annee, "affiliation": metier, "revenu": revenu}
            for annee, revenu in sorted(revenus.items())]


#: Un artisan installé en 1977, à son compte jusqu'en 1986 ; son revenu de
#: 1980 dépasse trois plafonds de 1982 (37 512 €).
REVENUS_DE_1977 = {1977: 5000.0, 1978: 6000.0, 1979: 7000.0, 1980: 40000.0,
                   1981: 9000.0, 1982: 10000.0, 1983: 11000.0, 1984: 12000.0,
                   1985: 13000.0, 1986: 14000.0}
#: Un artisan installé en 2002, à son compte jusqu'en 2009, sous le plafond.
REVENUS_DE_2002 = {2002: 20000.0, 2003: 21000.0, 2004: 22000.0, 2005: 23000.0,
                   2006: 24000.0, 2007: 25000.0, 2008: 26000.0, 2009: 27000.0}


def test_le_rco_des_artisans_cotise_sur_l_avant_derniere_annee(points_des_deux_moteurs):
    """« La cotisation annuelle du régime d'assurance vieillesse
    complémentaire est assise sur les revenus professionnels non-salariés de
    l'avant-dernière année civile [...] et dans la limite d'un plafond égal à
    trois fois celui visé à l'article L. 663-9 du code de la sécurité sociale
    en vigueur dans l'année où la cotisation est due » (décret n° 78-351 du
    14 mars 1978, article 3, I, LEGIARTI000006766103 ; D. 635-4 de 1985 à
    2004 ; D. 635-2, LEGIARTI000006738016 et LEGIARTI000006738017, jusqu'aux
    cotisations de 2008), le taux de 4,40 % (article 5, LEGIARTI000006766105),
    les points, la cotisation « afférente[s] à l'exercice » divisée par le
    revenu de référence de l'exercice (article 6, LEGIARTI000006766107). Depuis
    les revenus de 2009, la cotisation est « calculée suivant les modalités
    prévues au cinquième alinéa de l'article L. 131-6 » (décret n° 2008-1427,
    article 1er, JORFARTI000019996956) : provisionnelle, puis régularisée sur le
    revenu de l'année. Les points de 1982, assis sur le revenu de 1980 borné à
    trois plafonds de 1982 ; ceux de 2008, sur le revenu de 2006 ; ceux de
    2009, sur le revenu de 2009. Revenus de référence : `valeurs_point.csv` ;
    plafonds : `plafond_securite_sociale.csv`. Dans les deux moteurs."""
    cas = [{"naissance": 1940, "age": 65.0, "releve": _releve("artisan", REVENUS_DE_1977)},
           {"naissance": 1948, "age": 62.0, "releve": _releve("artisan", REVENUS_DE_2002)}]
    attendus = {
        # 4,40 % du revenu de l'avant-dernière année, par le revenu de référence.
        1979: 5000.0 * 0.044 / 0.893351,
        1980: 6000.0 * 0.044 / 1.003115,
        1981: 7000.0 * 0.044 / 1.137270,
        # Le revenu de 1980, 40 000 €, borné à trois plafonds de 1982.
        1982: 3 * 12504 * 0.044 / 1.282096,
        1983: 9000.0 * 0.044 / 1.410153,
        1984: 10000.0 * 0.044 / 1.544309,
        # 6,70 % en 2004 (D. 635-6, état du 29 octobre 2003), 7 % de 2005 à
        # 2008 (D. 635-7, état du 24 août 2004 ; décret n° 2007-1900, III),
        # 7,1 % en 2009 (même décret, III), sous le plafond.
        2004: 20000.0 * 0.067 / 3.882,
        2005: 21000.0 * 0.07 / 4.104,
        2006: 22000.0 * 0.07 / 4.145,
        2007: 23000.0 * 0.07 / 4.145,
        2008: 24000.0 * 0.07 / 4.207,
        2009: 27000.0 * 0.071 / 4.5,
    }
    for moteur, (avant_1987, depuis_2002) in points_des_deux_moteurs(cas).items():
        for annee, points in attendus.items():
            credites = (avant_1987 if annee < 2000 else depuis_2002).get(
                ("rco_artisans", annee))
            assert credites == pytest.approx(points, rel=1e-12), (moteur, annee)


def test_le_revenu_des_deux_dernieres_annees_ne_cotise_pas_au_rco(points_des_deux_moteurs):
    """Assise sur le revenu de l'avant-dernière année, sans ajustement sur
    celui de l'année (le décret n° 78-351 ne rend applicables à la cotisation
    complémentaire que « les articles 12 à 14, 16 et 18 du décret du
    22 janvier 1973 », article 5, IV, et non l'article 9, qui ajuste celle du
    régime de base), la cotisation de l'artisan qui cesse en 1986 ne lit
    jamais ses revenus de 1985 ni de 1986 : les doubler ne change aucun point
    du RCO. Dans les deux moteurs."""
    doubles = {**REVENUS_DE_1977, 1985: 26000.0, 1986: 28000.0}
    cas = [{"naissance": 1940, "age": 65.0, "releve": _releve("artisan", revenus)}
           for revenus in (REVENUS_DE_1977, doubles)]
    for moteur, (avant, apres) in points_des_deux_moteurs(cas).items():
        rco = [{annee: points for (code, annee), points in credits.items()
                if code == "rco_artisans"} for credits in (avant, apres)]
        assert rco[0].keys() == rco[1].keys(), moteur
        for annee in rco[0]:
            assert rco[1][annee] == pytest.approx(rco[0][annee], rel=1e-12), (moteur, annee)


def test_le_conjoint_collaborateur_cotise_au_rco_sur_l_assiette_de_l_annee(
        points_des_deux_moteurs):
    """« La cotisation d'assurance vieillesse complémentaire du conjoint
    collaborateur est calculée sur le revenu retenu [...] pour le calcul de sa
    cotisation d'assurance vieillesse de base. La cotisation d'assurance
    complémentaire ne fait toutefois pas l'objet de la régularisation »
    (D. 635-10-2, LEGIARTI000006738041, du 13 décembre 2006 au 1er janvier
    2013) : ni l'avant-dernière année de l'artisan, ni la régularisation. Le
    conjoint d'artisan sans revenu cotise sur « un revenu forfaitaire égal au
    tiers du plafond » de l'année (D. 633-19-2, 1°, LEGIARTI000006737951) :
    32 184 / 3 € en 2007 à 7 %, 33 276 / 3 € en 2008 à 7 %, 34 308 / 3 € en
    2009 à 7,1 %. Dans les deux moteurs."""
    cas = [{"naissance": 1948, "age": 62.0, "releve": _releve(
        "conjoint_collaborateur_artisan", {annee: 0.0 for annee in range(2005, 2010)})}]
    attendus = {2007: 32184 / 3 * 0.07 / 4.145,
                2008: 33276 / 3 * 0.07 / 4.207,
                2009: 34308 / 3 * 0.071 / 4.5}
    for moteur, (credits,) in points_des_deux_moteurs(cas).items():
        for annee, points in attendus.items():
            assert credits.get(("rco_artisans", annee)) == pytest.approx(
                points, rel=1e-12), (moteur, annee)


def test_le_conjoint_a_l_option_cotise_au_rco_sur_l_avant_derniere_annee(
        points_des_deux_moteurs):
    """À l'option, une fraction du revenu du chef (D. 633-19-2, 2° à 5°,
    LEGIARTI000006737951), la cotisation de base du conjoint collaborateur est
    « définie[s] et recouvrée[s] dans les conditions prévues par la sous-section
    1 » (D. 633-19-1, LEGIARTI000006737949), donc « calculée[s], à titre
    provisionnel, en pourcentage du revenu professionnel de l'avant-dernière
    année », puis régularisée (L. 131-6, LEGIARTI000006740121,
    LEGIARTI000020675442 ; L. 131-6-2, LEGIARTI000025013725, en 2012). Sa
    complémentaire « est calculée sur le revenu retenu [...] pour le calcul de
    sa cotisation d'assurance vieillesse de base » et « ne fait toutefois pas
    l'objet de la régularisation » (D. 635-10-2, LEGIARTI000006738041, du
    13 décembre 2006 au 1er janvier 2013) : elle reste assise sur la fraction du
    revenu du chef de l'avant-dernière année, que porte la ligne du conjoint de
    cette année-là, de 2007 à 2012, après 2009 encore, quand celle du chef est
    régularisée. Le conjoint d'artisan à l'option depuis 2005 : 10 000 € de 2005
    à 7 % en 2007 (D. 635-7, LEGIARTI000006738025), 11 000 € de 2006 à 7 % en
    2008, 12 000 € de 2007 à 7,1 % en 2009 (décret n° 2007-1900, article 1er,
    III), 13 000 €, 14 000 € et 15 000 € de 2008 à 2010 à 7,2 % de 2010 à 2012
    (D. 635-7, LEGIARTI000017869802, LEGIARTI000025091410,
    LEGIARTI000025629857). Celui qui passe du forfait à l'option en 2009 : le
    revenu du chef de 2007 et de 2008, que le modèle ignore, n'est pas le
    forfait de ces années ; il garde le revenu de 2009 et de 2010, puis, en
    2011, son revenu de 2009 (approximation déclarée, fiche
    `assiette_rco_independants`). Le conjoint de commerçant à l'option depuis
    2005, au NRCO à 6,5 % (D. 635-10, LEGIARTI000006738028,
    LEGIARTI000020032165) : les mêmes revenus de 2005 à 2008, de 2007 à 2010.
    Revenus de référence : table « ARTISANS : RCO - revenu de référence » de la
    caisse (4,145 ; 4,207 ; 4,500 ; 4,692 ; 4,79053 ; 4,89113 €), série de
    l'IPP pour les commerçants (14,648 ; 14,809 ; 15,3 ; 15,483 €). Dans les
    deux moteurs."""
    revenus = {2005: 10000.0, 2006: 11000.0, 2007: 12000.0, 2008: 13000.0,
               2009: 14000.0, 2010: 15000.0, 2011: 16000.0, 2012: 17000.0}
    cas = [
        {"naissance": 1950, "age": 65.0, "releve": _releve(
            "conjoint_collaborateur_artisan", revenus)},
        {"naissance": 1950, "age": 65.0, "releve": _releve(
            "conjoint_collaborateur_artisan",
            {2007: 0.0, 2008: 0.0, 2009: 14000.0, 2010: 15000.0, 2011: 16000.0})},
        {"naissance": 1950, "age": 65.0, "releve": _releve(
            "conjoint_collaborateur_commercant",
            {annee: revenu for annee, revenu in revenus.items() if annee <= 2010})},
    ]
    attendus = [
        {("rco_artisans", 2007): 10000.0 * 0.07 / 4.145,
         ("rco_artisans", 2008): 11000.0 * 0.07 / 4.207,
         ("rco_artisans", 2009): 12000.0 * 0.071 / 4.5,
         ("rco_artisans", 2010): 13000.0 * 0.072 / 4.692,
         ("rco_artisans", 2011): 14000.0 * 0.072 / 4.79053,
         ("rco_artisans", 2012): 15000.0 * 0.072 / 4.89113},
        {("rco_artisans", 2007): 32184 / 3 * 0.07 / 4.145,
         ("rco_artisans", 2008): 33276 / 3 * 0.07 / 4.207,
         ("rco_artisans", 2009): 14000.0 * 0.071 / 4.5,
         ("rco_artisans", 2010): 15000.0 * 0.072 / 4.692,
         ("rco_artisans", 2011): 14000.0 * 0.072 / 4.79053},
        {("nric", 2007): 10000.0 * 0.065 / 14.648,
         ("nric", 2008): 11000.0 * 0.065 / 14.809,
         ("nric", 2009): 12000.0 * 0.065 / 15.3,
         ("nric", 2010): 13000.0 * 0.065 / 15.483},
    ]
    for moteur, carrieres in points_des_deux_moteurs(cas).items():
        for credits, attendu in zip(carrieres, attendus):
            for cle, points in attendu.items():
                assert credits.get(cle) == pytest.approx(points, rel=1e-12), (moteur, cle)


def test_les_deux_premieres_annees_de_l_artisan_cotisent_au_forfait(points_des_deux_moteurs):
    """« Pour les assurés commençant l'exercice d'une activité artisanale ou
    assimilée, la cotisation annuelle d'assurance vieillesse complémentaire est
    assise : a) Pour l'année ou la fraction d'année de début d'exercice, sur un
    revenu correspondant au tiers du plafond visé au premier alinéa du I du
    présent article ; b) Pour l'année suivante, sur un revenu correspondant à
    la moitié dudit plafond » (décret n° 78-351, article 3, II,
    LEGIARTI000006766103 ; D. 635-4, LEGIARTI000006738335 à
    LEGIARTI000006738338) ; « au tiers du plafond mentionné à l'article
    L. 241-3 », puis « à la moitié dudit plafond » (D. 635-7,
    LEGIARTI000006738025, LEGIARTI000017869802), jusqu'au décret n° 2011-2038,
    article 3, II, 1° (JORFARTI000025055800), qui les supprime au 1er janvier
    2012. Le plafond est celui de la sécurité sociale : la caisse calcule la
    complémentaire de l'aide familial, que le même article assied « sur un
    revenu égal au tiers du plafond visé au premier alinéa du I », « sur le
    tiers du plafond de la sécurité sociale » (exposé « Rachat aide familial »
    de la Cnav). Depuis les revenus de 2009, la cotisation « est calculée
    suivant les modalités prévues au cinquième alinéa de l'article L. 131-6 »
    (D. 635-2, LEGIARTI000020032159) : « à titre provisionnel, en pourcentage
    du revenu professionnel de l'avant-dernière année ou des revenus
    forfaitaires. Lorsque le revenu professionnel est définitivement connu, les
    cotisations font l'objet d'une régularisation » (L. 131-6,
    LEGIARTI000020169101) ; le forfait n'est plus que l'acompte, et les points
    suivent la cotisation régularisée (circulaire RSI n° 2008/031, § 3.1.2).
    L'artisan installé en 1980 cotise à 4,40 % sur 9 165 / 3 € en
    1980, sur 10 482 / 2 € en 1981, puis sur son revenu de 1980 en 1982 ; celui
    de 2008, sur 33 276 / 3 € à 7 % en 2008, puis sur ses 31 000 € de 2009 à
    7,1 % ; celui de 2011, sur ses 30 000 € de 2011 à 7,2 %, puis sur son revenu
    de 2012 — des points du RCO, que le RCI reprendra à la liquidation. Celui
    qui reprend en 1998, après
    quatorze ans sans activité, commence un nouvel exercice — ce que le texte
    ne dit pas, et que R. 242-16 (LEGIARTI000006748778), règle des allocations
    familiales que D. 633-6 reprend pour la base, dit des cotisations de
    début d'activité de 2002 à 2008 : « Ne sont assimilées à un début
    d'activité ni la modification des conditions d'exercice [...], ni la
    reprise d'activité intervenue soit dans l'année au cours de laquelle est
    survenue la cessation d'activité, soit dans l'année suivante » — : sur
    25 776 / 3 € à 5,30 % en 1998, 26 471 / 2 € à 5,70 % en 1999, puis sur son
    revenu de 1998 à 6 % en 2000. Dans les deux moteurs."""
    cas = [
        {"naissance": 1940, "age": 65.0, "releve": _releve(
            "artisan", {1980: 10000.0, 1981: 11000.0, 1982: 12000.0})},
        {"naissance": 1948, "age": 62.0, "releve": _releve(
            "artisan", {2008: 30000.0, 2009: 31000.0})},
        {"naissance": 1950, "age": 65.0, "releve": _releve(
            "artisan", {2011: 30000.0, 2012: 32000.0})},
        {"naissance": 1940, "age": 65.0, "releve": _releve(
            "artisan", {**{annee: 10000.0 for annee in range(1979, 1984)},
                        1998: 20000.0, 1999: 21000.0, 2000: 22000.0})},
    ]
    attendus = [
        {1980: 9165 / 3 * 0.044 / 1.003115,
         1981: 10482 / 2 * 0.044 / 1.137270,
         1982: 10000.0 * 0.044 / 1.282096},
        {2008: 33276 / 3 * 0.07 / 4.207,
         2009: 31000.0 * 0.071 / 4.5},
        {2011: 30000.0 * 0.072 / 4.79053,
         2012: 32000.0 * 0.072 / 4.89113},
        {1998: 25776 / 3 * 0.053 / 2.878237,
         1999: 26471 / 2 * 0.057 / 3.103862,
         2000: 20000.0 * 0.06 / 3.282227},
    ]
    for moteur, carrieres in points_des_deux_moteurs(cas).items():
        for credits, attendu in zip(carrieres, attendus):
            for annee, points in attendu.items():
                assert credits.get(("rco_artisans", annee)) == pytest.approx(
                    points, rel=1e-12), (moteur, annee)


def test_le_nrco_des_commercants_cotise_sur_l_avant_derniere_annee(points_des_deux_moteurs):
    """« La cotisation annuelle au régime complémentaire obligatoire
    d'assurance vieillesse est assise sur les revenus de l'avant-dernière année
    tels que définis par l'article L. 131-6 » (D. 635-2, LEGIARTI000006738016,
    du 24 août 2004, et LEGIARTI000006738017), le régime que gère, « chacune en
    ce qui la concerne », la caisse des artisans et celle des industriels et
    commerçants (D. 635-1, LEGIARTI000006738013), aux taux de D. 635-10 (4 % en
    2004, la moyenne des 3,5 % et 4,5 % des deux semestres, puis 6,5 %,
    LEGIARTI000006738027, LEGIARTI000006738028), jusqu'aux revenus de 2009,
    régularisés sur le revenu de l'année (décret n° 2008-1427). Celui qui
    commence en 2005 cotise sur ses forfaits (voir
    `test_le_commercant_qui_commence_cotise_sur_dix_huit_puis_vingt_sept_bmaf`),
    puis sur l'avant-dernière année. Le conjoint collaborateur cotise sur
    l'assiette de sa cotisation de base (D. 635-10-2), un tiers du plafond.
    Dans les deux moteurs."""
    cas = [
        {"naissance": 1948, "age": 62.0, "releve": _releve("commercant", {
            2001: 15000.0, 2002: 16000.0, 2003: 17000.0, 2004: 18000.0, 2005: 19000.0,
            2006: 20000.0, 2007: 21000.0, 2008: 22000.0, 2009: 23000.0})},
        {"naissance": 1948, "age": 62.0, "releve": _releve("commercant", {
            2005: 12000.0, 2006: 13000.0, 2007: 14000.0, 2008: 15000.0, 2009: 16000.0})},
        {"naissance": 1948, "age": 62.0, "releve": _releve(
            "conjoint_collaborateur_commercant", {2007: 0.0, 2008: 0.0})},
    ]
    attendus = [
        {2004: 16000.0 * 0.04 / 13.89,
         2005: 17000.0 * 0.065 / 14.112,
         2006: 18000.0 * 0.065 / 14.389,
         2007: 19000.0 * 0.065 / 14.648,
         2008: 20000.0 * 0.065 / 14.809,
         2009: 23000.0 * 0.065 / 15.3},
        {2005: 18 * 353.59 * 0.065 / 14.112,
         2006: 27 * 361.37 * 0.065 / 14.389,
         2007: 12000.0 * 0.065 / 14.648,
         2008: 13000.0 * 0.065 / 14.809,
         2009: 16000.0 * 0.065 / 15.3},
        {2007: 32184 / 3 * 0.065 / 14.648,
         2008: 33276 / 3 * 0.065 / 14.809},
    ]
    for moteur, carrieres in points_des_deux_moteurs(cas).items():
        for credits, attendu in zip(carrieres, attendus):
            for annee, points in attendu.items():
                assert credits.get(("nric", annee)) == pytest.approx(
                    points, rel=1e-12), (moteur, annee)


def test_le_commercant_qui_commence_cotise_sur_dix_huit_puis_vingt_sept_bmaf(
        points_des_deux_moteurs):
    """« Pour les assurés commençant l'exercice de leur activité, la cotisation
    annuelle est calculée sur les revenus forfaitaires mentionnés au sixième
    alinéa de l'article L. 131-6 » (D. 635-10, LEGIARTI000006738027,
    LEGIARTI000006738028) : L. 131-6 (LEGIARTI000006740118) en fait un plafond,
    la première année civile, « une base forfaitaire qui ne peut excéder
    dix-huit fois la valeur de la base mensuelle de calcul des prestations
    familiales en vigueur au 1er octobre de l'année précédente », la deuxième,
    « vingt-sept fois cette valeur », que la caisse fait forfait (circulaire RSI
    n° 2007/013, ci-dessous). R. 242-16 (LEGIARTI000006748778,
    LEGIARTI000006748779), la règle des allocations familiales que D. 633-6
    reprend pour la base, dit « égale à dix-huit fois », puis cette base
    « majorée de 50 % », vingt-sept fois depuis 2008. Jusqu'aux
    cotisations de 2008, la complémentaire est définitive (D. 635-2,
    LEGIARTI000006738016) : « pour le calcul définitif, la cotisation
    invalidité-décès et la cotisation de retraite complémentaire restent celles
    qui ont été établies au moment de l'appel provisionnel » (circulaire
    DSS/5 B/5 C n° 2007-431 du 5 décembre 2007, note 2, que reproduit la
    circulaire RSI n° 2008/017) ; « pour le groupe professionnel des
    commerçants, tous les risques, y compris régime complémentaire et
    invalidité-décès sont calculés sur la base de 18 puis 27 BMPF » (circulaire
    RSI n° 2007/013). La base mensuelle, au 1er octobre, celle du 1er janvier :
    347,68 € en 2003, 353,59 € en 2004, 361,37 € en 2005, 367,87 € en 2006,
    374,12 € en 2007 (décrets n° 2002-1567, 2003-1251, 2004-1458, 2005-1769,
    2006-1754). Depuis les revenus de 2009, la cotisation est régularisée sur le
    revenu de l'année (D. 635-2, LEGIARTI000020032159 ; L. 131-6, cinquième
    alinéa, LEGIARTI000020169101), le forfait comme le reste. Le gérant de débit
    de tabac, au même régime, de même. Dans les deux moteurs."""
    cas = [
        {"naissance": 1950, "age": 62.0, "releve": _releve("commercant", {
            2004: 10000.0, 2005: 11000.0, 2006: 12000.0})},
        {"naissance": 1950, "age": 62.0, "releve": _releve("gerant_debit_tabac", {
            2007: 20000.0, 2008: 21000.0, 2009: 22000.0})},
        {"naissance": 1950, "age": 62.0, "releve": _releve("commercant", {
            2008: 15000.0, 2009: 16000.0, 2010: 17000.0})},
    ]
    attendus = [
        {2004: 18 * 347.68 * 0.04 / 13.89,
         2005: 27 * 353.59 * 0.065 / 14.112,
         2006: 10000.0 * 0.065 / 14.389},
        {2007: 18 * 367.87 * 0.065 / 14.648,
         2008: 27 * 374.12 * 0.065 / 14.809,
         2009: 22000.0 * 0.065 / 15.3},
        {2008: 18 * 374.12 * 0.065 / 14.809,
         2009: 16000.0 * 0.065 / 15.3,
         2010: 17000.0 * 0.065 / 15.483},
    ]
    for moteur, carrieres in points_des_deux_moteurs(cas).items():
        for credits, attendu in zip(carrieres, attendus):
            for annee, points in attendu.items():
                assert credits.get(("nric", annee)) == pytest.approx(
                    points, rel=1e-12), (moteur, annee)


def test_la_cotisation_additionnelle_de_1985_a_1996_n_achete_pas_de_points(
        points_des_deux_moteurs):
    """« A compter du 1er janvier 1985, est due en sus de la cotisation visée
    ci-dessus une cotisation additionnelle fixée à 0,10 p. 100 dudit revenu »
    (décret n° 78-351, article 5, I, LEGIARTI000006766106 ; D. 635-6,
    LEGIARTI000006738071, jusqu'au 26 février 1997) ; « le nombre de points
    portés à ce compte chaque année est déterminé en divisant par un revenu de
    référence le montant de la cotisation prévue à l'article 5-I, 1er alinéa »
    (article 6, I, LEGIARTI000006766108), « au premier alinéa de l'article
    D. 635-6 » (D. 635-7, LEGIARTI000006738024) : la cotisation de 4,40 %. La
    caisse : « Une cotisation additionnelle de 0,10 point a été prélevée entre
    1985 et 1996 [...]. Cette cotisation n'etait pas génératrice de droit »
    (exposé « Points cotisés artisans avant 2013 »). Depuis 1997, D. 635-6 ne
    porte plus qu'un taux, 4,90 % (LEGIARTI000006738072). L'artisan à 10 000 €
    par an depuis 1983 a 10 000 × 4,40 % / 1,655596 points en 1985,
    10 000 × 4,40 % / 2,344666 en 1996, 10 000 × 4,90 % / 2,661760 en 1997.
    Dans les deux moteurs."""
    cas = [{"naissance": 1940, "age": 65.0, "releve": _releve(
        "artisan", {annee: 10000.0 for annee in range(1983, 1999)})}]
    attendus = {1985: 10000.0 * 0.044 / 1.655596,
                1996: 10000.0 * 0.044 / 2.344666,
                1997: 10000.0 * 0.049 / 2.661760}
    for moteur, (credits,) in points_des_deux_moteurs(cas).items():
        for annee, points in attendus.items():
            assert credits.get(("rco_artisans", annee)) == pytest.approx(
                points, rel=1e-12), (moteur, annee)


# --- Le minimum de la cotisation complémentaire, jusqu'en 2015 (action 177) -------


def test_le_minimum_de_la_cotisation_complementaire_jusqu_en_2015(points_des_deux_moteurs):
    """« Toutefois, le montant de cette cotisation ne peut être inférieur à
    celui qui serait dû au titre d'un revenu égal au revenu minimum prévu à
    l'article 2 du décret du 22 janvier 1973 », 200 heures du Smic du
    1er janvier (décret n° 78-351, article 3, I, LEGIARTI000006766103), puis
    « prévu à l'article D. 633-2 » (D. 635-4, de 1985 à 2004 ; D. 635-2, de 2004
    au 5 avril 2012, LEGIARTI000006738016 à LEGIARTI000020032159) ; puis, dès
    quatre-vingt-dix jours d'affiliation, une assiette au moins égale à « celle
    mentionnée au dernier alinéa de l'article D. 633-2 », 5,25 % du plafond
    (LEGIARTI000025629861, LEGIARTI000025263548) ; en 2015, « 5,25 % de la
    valeur du plafond » (LEGIARTI000030034575), quand la base en prend 7,70 % ;
    plus rien depuis 2016 (LEGIARTI000031799392). L'artisan à 100 € par an
    depuis 1977 a au RCO, en 1980, les points de 200 × 1,971166 € (2 586 F), en
    1984, de 200 × 3,472789 € (4 556 F) ; le commerçant à 500 € par an depuis
    2004, dont les deux premières années sont au forfait (voir
    `test_le_commercant_qui_commence_cotise_sur_dix_huit_puis_vingt_sept_bmaf`),
    a au NRCO ceux de 200 × 8,03 € en 2006, 8,27 € en 2007, 8,86 € en
    2010, 9,00 € en 2011 ; l'artisan à 1 000 € par an depuis 2012, ceux de
    5,25 % de 36 372 € au RCO en 2012, de 37 032 €, 37 548 € et 38 040 € au RCI
    de 2013 à 2015, et ceux de ses 1 000 € en 2016. Taux et revenus de
    référence : ceux des tests qui précèdent. Dans les deux moteurs."""
    cas = [
        {"naissance": 1940, "age": 65.0, "releve": _releve(
            "artisan", {annee: 100.0 for annee in range(1977, 1985)})},
        {"naissance": 1950, "age": 62.0, "releve": _releve(
            "commercant", {annee: 500.0 for annee in range(2004, 2012)})},
        {"naissance": 1955, "age": 67.0, "releve": _releve(
            "artisan", {annee: 1000.0 for annee in range(2012, 2017)})},
    ]
    attendus = [
        {("rco_artisans", 1980): 200 * 1.971166 * 0.044 / 1.003115,
         ("rco_artisans", 1984): 200 * 3.472789 * 0.044 / 1.544309},
        {("nric", 2006): 200 * 8.03 * 0.065 / 14.389,
         ("nric", 2007): 200 * 8.27 * 0.065 / 14.648,
         ("nric", 2010): 200 * 8.86 * 0.065 / 15.483,
         ("nric", 2011): 200 * 9.00 * 0.065 / 15.808},
        {("rco_artisans", 2012): 0.0525 * 36372 * 0.072 / 4.891130,
         ("rci", 2013): 0.0525 * 37032 * 0.07 / 17.309,
         ("rci", 2014): 0.0525 * 37548 * 0.07 / 17.309,
         ("rci", 2015): 0.0525 * 38040 * 0.07 / 17.324,
         ("rci", 2016): 1000.0 * 0.07 / 17.324},
    ]
    for moteur, carrieres in points_des_deux_moteurs(cas).items():
        for credits, attendu in zip(carrieres, attendus):
            for cle, points in attendu.items():
                assert credits.get(cle) == pytest.approx(points, rel=1e-12), (moteur, cle)


def test_le_minimum_de_la_complementaire_de_2015_veut_quatre_vingt_dix_jours(simulateur):
    """En 2015, la cotisation complémentaire de l'indépendant affilié au moins
    quatre-vingt-dix jours dans l'année « ne peut être calculée sur une assiette
    inférieure à 5,25 % de la valeur du plafond mentionné au premier alinéa de
    l'article L. 241-3 », plafond « déterminé conformément au premier alinéa de
    l'article D. 612-6 » (D. 635-2, LEGIARTI000030034575) : sa valeur annuelle
    « en vigueur au 1er janvier », sans la réduction « au prorata de la durée
    d'affiliation » du second alinéa (LEGIARTI000025629812). Deux mois
    d'affiliation n'en portent pas ; trois en portent une entière, 5,25 % de
    38 040 €, 1 997,10 €. La base, elle, en a une de 7,70 %, 2 929,08 €."""
    from retraite_notionnelle.donnees.chargement import (
        assiette_minimale, charger_assiettes_minimales)

    table = charger_assiettes_minimales(simulateur.macro.racine)
    complementaire = assiette_minimale(table, "artisan", 2015, {"rci"})
    base = assiette_minimale(table, "artisan", 2015)
    assert complementaire is not None and base is not None
    assert "rci" not in base.regimes
    assert complementaire.montant(38_040.0, 9.61, 59 / 365) == 0.0
    assert complementaire.montant(38_040.0, 9.61, 92 / 365) == pytest.approx(1997.10)
    assert base.montant(38_040.0, 9.61, 92 / 365) == pytest.approx(2929.08)
    assert assiette_minimale(table, "artisan", 2016, {"rci"}) is None
