"""Les poids de la grille du coût, réglés chaque année sur la dépense de
l'année (``cout._poids_par_groupe``, action 197).

Jusqu'au 26 décembre 2026, six coefficients réglés sur la seule année 2025
valaient pour toutes : la fonction publique de l'État dépassait en 2070 d'un
cinquième la dépense que le COR lui projette, et la grille gardait en 1990 la
structure de 2025. Les parts attendues viennent des deux publications — les
comptes de la DREES jusqu'à leur dernière année, le COR ensuite —, et se
posent ici à la main.
"""

from __future__ import annotations

import csv
from types import SimpleNamespace

import pytest

from facade import Simulateur
from retraite_notionnelle import cout as module
from retraite_notionnelle import facteurs_depense, memoire
from retraite_notionnelle.config import RACINE_DONNEES, Parametres
from retraite_notionnelle.donnees.depenses import (GROUPES_DES_COMPTES, SYSTEMES,
                                                   DepensesRetraite)
from retraite_notionnelle.donnees.equilibre import GROUPES_DU_MODELE, DecompositionDepense
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.revalorisation_servie import RevalorisationServie

#: Une petite grille : deux carrières du privé, qui touchent chacune la Cnav et
#: l'Agirc-Arrco dans des proportions à elles, trois agents publics.
PARTS = {
    "employe": {"regime_general": 0.7, "agirc_arrco": 0.3},
    "cadre": {"regime_general": 0.4, "agirc_arrco": 0.6},
    "etat": {"fonction_publique_etat": 1.0},
    "hospitalier": {"cnracl": 1.0},
    "cheminot": {"sncf": 1.0},
}
MONTANTS = {"employe": 1.0, "cadre": 2.5, "etat": 1.8, "hospitalier": 1.2, "cheminot": 1.9}
#: Ce que le COR donnerait à chaque groupe : la part de l'État recule. Le
#: groupe des non-salariés, que la petite grille ne sert pas, reste de côté.
COR = {
    2025: {"lura": 42.0, "complementaires": 28.0, "fpe": 16.0, "cnracl": 7.0,
           "regimes_speciaux": 4.0, "non_salaries_base": 3.0},
    2030: {"lura": 46.0, "complementaires": 28.0, "fpe": 11.0, "cnracl": 8.0,
           "regimes_speciaux": 3.0, "non_salaries_base": 2.0},
}
#: Ce que les comptes de la DREES donneraient, en milliards : de 2004 à 2024,
#: le privé double, ses complémentaires triplent, l'État gagne moitié, les
#: régimes spéciaux, CNRACL comprise, un quart.
COMPTES = {
    2004: {"regime_general": 60.0, "salaries_agricoles": 5.0, "non_salaries_autres": 10.0,
           "agirc_arrco": 29.0, "ircantec": 1.0, "fonction_publique_etat": 40.0,
           "regimes_speciaux": 32.0},
    2024: {"regime_general": 142.0, "salaries_agricoles": 5.0, "non_salaries_autres": 3.0,
           "agirc_arrco": 86.0, "ircantec": 4.0, "fonction_publique_etat": 60.0,
           "regimes_speciaux": 40.0},
}


class _Cor:
    """La dépense de chaque groupe, de 2025 à 2030, au même pas chaque année."""

    @staticmethod
    def valeur(grandeur: str, groupe: str, annee: int) -> float | None:
        assert grandeur == "depense_part_pib"
        if not 2025 <= annee <= 2030:
            return None
        avancee = (annee - 2025) / 5
        return (1 - avancee) * COR[2025][groupe] + avancee * COR[2030][groupe]


def _comptes() -> SimpleNamespace:
    """Les comptes de 2004 à 2024, au même pas chaque année ; les systèmes que
    la petite grille ne sert pas y sont à zéro."""
    def depense_systeme(code: str, annee: int) -> float:
        assert 2004 <= annee <= 2024, annee
        avancee = (annee - 2004) / 20
        return ((1 - avancee) * COMPTES[2004].get(code, 0.0)
                + avancee * COMPTES[2024].get(code, 0.0))
    return SimpleNamespace(premiere_annee_ventilee=2004, derniere_annee=2024,
                           depense_systeme=depense_systeme)


@pytest.fixture(scope="module")
def petite():
    """La petite grille, ses poids réglés, et de quoi en relire les masses."""
    population = Population(RACINE_DONNEES)
    revalorisation = RevalorisationServie(
        Simulateur(Parametres()).pour_la_projection(), 1995, 2035)
    volet = module.VoletLiberal(annee_liquidation=2002, annee_ouverture_garantie=2002,
                                pension=1.0, ressources_garantie=1.0)
    grille = [module.Pensionne(code=code, generation=1940, annee_liquidation=2002,
                               pensions={cle: montant for cle in module.CLES_CAS_TYPES},
                               propre=volet, parts_regimes=PARTS[code])
              for code, montant in MONTANTS.items()]

    def bruts(annee: int) -> dict[str, float]:
        # Les têtes bougent d'une année à l'autre : le cheminot s'éteint.
        return {"employe": 0.4, "cadre": 0.2, "etat": 0.2, "hospitalier": 0.15,
                "cheminot": 0.05 - 0.001 * (annee - 2004)}

    poids = module._poids_par_groupe(bruts, grille, population, revalorisation,
                                     _Cor(), _comptes())

    def masses(annee: int) -> dict[str, float]:
        return module._masses_regimes(grille, population, annee, poids(annee),
                                      revalorisation)[0]
    return SimpleNamespace(bruts=bruts, poids=poids, masses=masses)


def _parts(valeurs: dict[str, float]) -> dict[str, float]:
    total = sum(valeurs.values())
    return {cle: valeur / total for cle, valeur in valeurs.items()}


@pytest.mark.parametrize("annee", (2025, 2028, 2030))
def test_a_partir_du_cor_chaque_groupe_pese_sa_depense_de_l_annee(petite, annee):
    masses = petite.masses(annee)
    servis = {"lura": masses["regime_general"], "complementaires": masses["agirc_arrco"],
              "fpe": masses["fonction_publique_etat"], "cnracl": masses["cnracl"],
              "regimes_speciaux": masses["sncf"]}
    attendues = _parts({groupe: _Cor.valeur("depense_part_pib", groupe, annee)
                        for groupe in servis})
    assert _parts(servis) == pytest.approx(attendues, rel=1e-6)


@pytest.mark.parametrize("annee", (2004, 2014, 2024))
def test_avant_le_cor_chaque_systeme_suit_ses_comptes(petite, annee):
    """Le niveau est celui du COR à la jointure, l'évolution celle des comptes :
    les deux ne rangent pas les mêmes caisses ensemble. En 2004, le privé pesait
    la moitié de 2024, ses complémentaires le tiers, l'État les deux tiers, les
    régimes spéciaux et la CNRACL, que les comptes réunissent, les quatre
    cinquièmes."""
    masses = petite.masses(annee)
    servis = {"prive": masses["regime_general"], "complementaires": masses["agirc_arrco"],
              "etat": masses["fonction_publique_etat"],
              "speciaux": masses["cnracl"] + masses["sncf"]}
    depuis_2004 = (annee - 2004) / 20
    attendues = _parts({
        "prive": 42.0 * (0.5 + 0.5 * depuis_2004),
        "complementaires": 28.0 * (1 / 3 + 2 / 3 * depuis_2004),
        "etat": 16.0 * (2 / 3 + 1 / 3 * depuis_2004),
        "speciaux": (7.0 + 4.0) * (0.8 + 0.2 * depuis_2004)})
    assert _parts(servis) == pytest.approx(attendues, rel=1e-6)


def test_ce_que_les_comptes_reunissent_garde_le_partage_du_cor(petite):
    """Les comptes ne séparent pas la CNRACL des régimes spéciaux : l'une et
    les autres gardent, avant 2025, la correction que le COR leur donne."""
    def correction(annee: int) -> float:
        poids, bruts = petite.poids(annee), petite.bruts(annee)
        return (poids["hospitalier"] / bruts["hospitalier"]
                / (poids["cheminot"] / bruts["cheminot"]))
    assert correction(2025) != pytest.approx(correction(2030), rel=1e-2)
    for annee in (2004, 2014, 2024):
        assert correction(annee) == pytest.approx(correction(2025), rel=1e-9)


def test_hors_des_deux_publications_les_coefficients_du_bord(petite):
    """Avant les comptes, après le COR : les coefficients de l'année la plus
    proche, sur les poids de l'année elle-même."""
    def coefficients(annee: int) -> dict[str, float]:
        poids, bruts = petite.poids(annee), petite.bruts(annee)
        return _parts({code: poids[code] / bruts[code] for code in bruts})
    assert coefficients(2003) == pytest.approx(coefficients(2004), rel=1e-12)
    assert coefficients(2035) == pytest.approx(coefficients(2030), rel=1e-12)


@pytest.mark.parametrize("annee", (2003, 2014, 2025, 2030, 2035))
def test_le_reglage_deplace_des_carrieres_sans_creer_de_retraites(petite, annee):
    assert sum(petite.poids(annee).values()) == pytest.approx(
        sum(petite.bruts(annee).values()), rel=1e-12)


# -- la grille de la page, sur les publications elles-mêmes --------------------


def _depenses_publiees() -> dict[tuple[str, int], float]:
    chemin = RACINE_DONNEES / "reference" / "macro" / "depenses_retraite_regimes.csv"
    with chemin.open(encoding="utf-8") as flux:
        return {(ligne["regime"], int(ligne["annee"])): float(ligne["depenses_meur"])
                for ligne in csv.DictReader(l for l in flux if not l.startswith("#"))}


def test_les_groupes_des_comptes_rangent_chaque_systeme_une_fois():
    """Chaque système de la répartition est dans un groupe et un seul, hormis
    les « autres régimes par répartition », 0,3 % de la dépense de 2024 ; et
    aucun régime du modèle n'est compté deux fois."""
    systemes = [code for codes, _ in GROUPES_DES_COMPTES.values() for code in codes]
    assert len(systemes) == len(set(systemes))
    assert set(systemes) == {s.code for s in SYSTEMES if s.repartition} - {"repartition_autres"}
    regimes = [regime for _, membres in GROUPES_DES_COMPTES.values() for regime in membres]
    assert len(regimes) == len(set(regimes))
    # Les mêmes régimes que les groupes du COR, rangés autrement.
    du_cor = {regime for membres in GROUPES_DU_MODELE.values() for regime in membres}
    assert set(regimes) <= du_cor


def test_la_page_pese_chaque_annee_passee_a_ses_comptes():
    """De 1990 à 2024, la masse que la grille de la page sert à chaque groupe
    de systèmes croît, rapportée aux autres, comme ses prestations dans les
    comptes de la DREES. En 1990, les exploitants agricoles y pesaient deux
    fois et demie leur part de 2024."""
    parametres = Parametres()
    pensionnes, population, poids = facteurs_depense.grille_ponderee(parametres)
    simulateur = Simulateur(parametres).pour_la_projection()
    revalorisation = RevalorisationServie(
        simulateur, min(p.annee_liquidation for p in pensionnes) - module._DEMI_TRANCHE,
        module.HORIZON)

    def parts(annee: int) -> dict[str, float]:
        masses, _ = module._masses_regimes(pensionnes, population, annee, poids(annee),
                                           revalorisation)
        return _parts({groupe: sum(masses.get(regime, 0.0) for regime in regimes)
                       for groupe, (_, regimes) in GROUPES_DES_COMPTES.items()})

    publiees = _depenses_publiees()
    derniere = max(annee for _, annee in publiees)
    reference = parts(derniere)
    for annee in (1990, 2004, 2012, 2020):
        attendues = _parts({
            groupe: reference[groupe] * sum(publiees[code, annee] for code in codes)
            / sum(publiees[code, derniere] for code in codes)
            for groupe, (codes, _) in GROUPES_DES_COMPTES.items()})
        # Au millième : la mortalité propre des cas types, qui répartit les
        # survivants de la pyramide entre eux, s'aligne sur les poids d'avant
        # le réglage.
        assert parts(annee) == pytest.approx(attendues, rel=2e-3), annee
    assert parts(1990)["exploitants_agricoles"] > 2.0 * reference["exploitants_agricoles"]


def test_la_page_pese_chaque_annee_projetee_au_cor():
    """De 2025 à 2070, les six groupes s'écartent du COR du même pas : leur
    dépense, rapportée les uns aux autres, est la sienne chaque année. Ce qui
    reste est la dérive de l'ensemble, que la fourchette de la page encadre."""
    avenir = memoire.cout(Parametres()).avenir
    cor = DecompositionDepense(RACINE_DONNEES / "reference" / "macro")
    modele = avenir.decomposition_groupes(2025, GROUPES_DU_MODELE)
    for annee in (2030, 2040, 2050, 2060, 2070):
        ecarts = {groupe: modele[groupe][annee][2]
                  / cor.indice("depense_part_pib", groupe, 2025, annee)
                  for groupe in GROUPES_DU_MODELE}
        # À quatre millièmes près : le réglage aligne les survivants d'un cas
        # type sur les poids d'avant lui, et la page sur les poids réglés. Les
        # régimes spéciaux, presque éteints en 2070, font l'écart, -2,5
        # millièmes ; les cinq autres groupes se tiennent à un millième.
        assert max(ecarts.values()) == pytest.approx(min(ecarts.values()), rel=4e-3), (
            annee, ecarts)


def test_les_comptes_et_le_cor_se_touchent():
    """Les comptes de la DREES s'arrêtent l'année d'avant celle où le COR
    publie ses six groupes : aucune année ne reste entre les deux."""
    depenses = DepensesRetraite(RACINE_DONNEES)
    cor = DecompositionDepense(RACINE_DONNEES / "reference" / "macro")
    premiere, derniere = module._annees_du_cor(cor)
    assert depenses.premiere_annee_ventilee == 1990
    assert depenses.derniere_annee >= premiere - 1
    assert derniere == module.HORIZON
