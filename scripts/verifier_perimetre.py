"""Contrôler le passage des pensions de répartition au champ du COR.

    python scripts/verifier_perimetre.py

Nécessite Catala dans le chemin et le complément Python [z3]. Les dépenses
de 2025 à 2070 du COR servent uniquement à mesurer l'écart de la grille.
"""
from __future__ import annotations

import csv
import json
import subprocess
from dataclasses import dataclass, replace
from fractions import Fraction
from math import isclose
from pathlib import Path
from statistics import mean

from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.population import CohortesServies, Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "perimetre" / "depenses.catala_fr"
ANNEES = range(2025, 2071)


def _lignes(nom: str):
    chemin = RACINE_DONNEES / "reference" / "macro" / nom
    with chemin.open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def _entier(montant: str, echelle: int) -> int:
    valeur = Fraction(montant) * echelle
    if valeur.denominator != 1:
        raise ValueError(f"Valeur hors échelle pour le périmètre de dépenses : {montant}")
    return valeur.numerator


def _part_brute(ligne) -> Fraction:
    # Le PIB est en euros courants, la grille en euros constants. Conserver
    # les valeurs des flottants sans arrondir les produits ni les quotients.
    return Fraction(ligne.base_modele) / (Fraction(ligne.pib) * Fraction(ligne.coefficient_constants))


def _interpreter(champ: str, **entrees) -> dict:
    return json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", champ, "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(entrees), text=True))


def _ancrage() -> dict:
    hors_champ = {"solidarite_etat", "aide_sociale_locale", "supplementaire"}
    cps = {l["regime"]: _entier(l["depenses_meur"], 10)
           for l in _lignes("depenses_retraite_regimes.csv")
           if l["annee"] == "2024" and l["regime"] not in hors_champ}
    pib = next(_entier(l["pib_meur"], 10) for l in _lignes("pib_courant.csv")
               if l["annee"] == "2024")
    cor = next(_entier(l["part_pib"], 1_000_000) for l in _lignes("comptes_retraite.csv")
               if l["annee"] == "2024" and l["poste"] == "depenses")
    return dict(cps=cps, pib_2024=pib, cor_2024_millioniemes=cor)


def facteur_catala() -> Fraction:
    """Rapport des parts de PIB du COR et des dix secteurs des CPS en 2024."""
    return Fraction(_interpreter("Ancrage", **_ancrage())["facteur"])


def proratas_catala() -> dict[tuple[int, int], Fraction]:
    """Fraction servie avant, pendant et après l'année des douze départs possibles."""
    cas = [(decalage, mois) for decalage in (-1, 0, 1) for mois in range(1, 13)]
    departs = [dict(decalage_annuel=d, mois_depart=m) for d, m in cas]
    fractions = _interpreter("Service", departs=departs)["fractions"]
    return dict(zip(cas, map(Fraction, fractions), strict=True))


def cohortes_catala(mortalite) -> dict[tuple[int, int], tuple[Fraction, Fraction]]:
    """Stock de fin d'année et effectif moyen par âge atteint et année."""
    pyramide = {(int(l["age"]), int(l["annee"])): int(l["effectif"])
                for l in _lignes("population_par_age.csv")}
    cases = [(age, annee) for annee in range(1990, 2071) for age in range(48, 105)]
    cohortes = [dict(age=age, annee=annee) for age, annee in cases]
    reperes = _interpreter("Pyramide", cohortes=cohortes)["reperes"]
    # Pour la fin de 2070, prolonger le passage entre les deux mêmes âges
    # observé pendant les deux années précédentes. La survie sert de repli.
    ages = range(49, 105)
    passages = [dict(depart_2068=pyramide[a - 1, 2068], arrivee_2069=pyramide[a, 2069],
                     depart_2069=pyramide[a - 1, 2069], arrivee_2070=pyramide[a, 2070],
                     survie=str(Fraction(mortalite.courbe(float(a - 1), 2070.0, None)[1])))
                for a in ages]
    rapports = _interpreter("Prolongement", passages=passages)["rapports"]
    prolongement = dict(zip(ages, rapports, strict=True))
    # Catala choisit les deux relevés, Python les lit directement dans le CSV.
    releves = []
    for (atteint, _), r in zip(cases, reperes, strict=True):
        debut = pyramide[int(r["age_debut"]), int(r["annee_debut"])]
        age, annee = int(r["age_fin"]), int(r["annee_fin"])
        rapport = prolongement[atteint] if r["prolonger"] else "1"
        releves.append(dict(debut=debut, dernier=pyramide[age, annee], rapport=rapport))
    effectifs = _interpreter("Effectifs", releves=releves)["effectifs"]
    return {cle: (Fraction(e["fin"]), Fraction(e["moyen"]))
            for cle, e in zip(cases, effectifs, strict=True)}


def verifier_cohortes() -> None:
    """Comparer le moteur à Catala pour les 4 617 cellules de la pyramide."""
    mortalite = SimulateurDeDonnees(Parametres()).mortalite
    grille = CohortesServies(Population(RACINE_DONNEES), mortalite)
    for (age, annee), (fin, moyen) in cohortes_catala(mortalite).items():
        if (not isclose(grille.effectif(age, annee), fin, rel_tol=1e-12)
                or not isclose(grille.moyen(age, annee), moyen, rel_tol=1e-12)):
            raise AssertionError(f"{annee}, {age} ans : stock ou moyenne différent de Catala")


@dataclass(frozen=True)
class _Comparaison:
    cor: Fraction
    avant: Fraction
    calendrier: Fraction
    minimum_vieillesse: Fraction
    corrigee: Fraction
    solde: Fraction


def _catala(avenir) -> tuple[Fraction, Fraction, dict[int, _Comparaison]]:
    ancrage = _ancrage()
    minimum = next(_entier(l["montant_meur"], 100)
                   for l in _lignes("prestations_non_contributives.csv")
                   if l["annee"] == "2024" and l["poste"] == "minimum_vieillesse")
    fsv = {int(l["annee"]): _entier(l["montant_meur"], 100)
           for l in _lignes("transferts_retraite.csv")
           if l["poste"] == "fsv_prestations" and l["annee"] in ("2024", "2025")}
    pib = next(_entier(l["pib_meur"], 10) for l in _lignes("pib_courant.csv")
               if l["annee"] == "2025")
    cor = {int(l["annee"]): _entier(l["part_pib"], 1_000_000)
           for l in _lignes("comptes_retraite.csv")
           if l["poste"] == "depenses" and int(l["annee"]) in ANNEES}
    brutes = {a: _part_brute(avenir.annee(a)) for a in ANNEES}
    service = {a: Fraction(avenir.rapport_service[a]) for a in range(2024, 2071)}
    if min(service.values()) <= 0:
        raise ValueError("Rapport de service non positif")
    # Catala lit les décimaux comme des fractions exactes sous forme de chaînes.
    projections = [dict(annee=a, brute=str(brutes[a]), service=str(service[a]),
                        cor_millioniemes=cor[a]) for a in ANNEES]
    sortie = _interpreter("Perimetre", **ancrage, minimum_2024=minimum, pib_2025=pib,
                          fsv_2024=fsv[2024], fsv_2025=fsv[2025],
                          service_2024=str(service[2024]), projections=projections)
    part_cps, facteur = Fraction(sortie["part_cps"]), Fraction(sortie["facteur"])
    if facteur * part_cps != Fraction(ancrage["cor_2024_millioniemes"], 1_000_000):
        raise AssertionError("Le passage au champ du COR ne restitue pas 2024")
    comparaisons = {}
    for a, ligne in zip(ANNEES, sortie["comparaisons"], strict=True):
        c = _Comparaison(cor=Fraction(cor[a], 1_000_000),
                         **{nom: Fraction(v) for nom, v in ligne.items()})
        servie = brutes[a] * service[a] / service[2024]
        if (c.avant != brutes[a] * facteur or c.avant + c.calendrier != servie * facteur
                or c.corrigee != c.avant + c.calendrier + c.minimum_vieillesse
                or c.corrigee != servie * Fraction(sortie["facteur_projete"])
                or c.corrigee - c.cor != c.solde):
            raise AssertionError(f"{a} : décomposition inexacte de l'écart au COR")
        if a == 2025:
            # La variation du FSV remplace celle déjà comprise dans la masse.
            croissance = servie * pib / (part_cps * ancrage["pib_2024"]) - 1
            variation = fsv[2025] - fsv[2024] - minimum * croissance
            if c.minimum_vieillesse * pib * 10 != variation:
                raise AssertionError("Le minimum vieillesse est mal décompté en 2025")
        comparaisons[a] = c
    return part_cps, facteur, comparaisons


def parts_catala(avenir) -> dict[int, Fraction]:
    """Parts de la grille au champ du COR pour les seules années projetées."""
    return {a: c.corrigee for a, c in _catala(avenir)[2].items()}


def prouver_cohortes() -> None:
    """Vérifier la génération des deux relevés et le calcul des effectifs."""
    import z3

    # L'âge révolu au 1er janvier donne la génération t − âge − 1.
    # À 48 ans en 2070, la seule case disponible est celle née un an avant.
    age, annee = z3.Ints("age annee")
    initial = z3.If(age == 48, 48, age - 1)
    suivant = z3.If(annee == 2070, 2070, annee + 1)
    annee_debut = z3.If(age == 48, suivant, annee)
    age_fin = z3.If(annee == 2070, initial, age)
    generation = annee - age - z3.If(z3.And(age == 48, annee == 2070), 1, 0)
    solveur = z3.SolverFor("QF_LIA")
    solveur.add(age >= 48, age <= 104, annee >= 1990, annee <= 2070)
    solveur.add(z3.Or(
        annee_debut - initial - 1 != generation, suivant - age_fin - 1 != generation,
        initial < 48, age_fin > 104, annee_debut < annee, suivant > 2070,
        z3.And(z3.Or(age == 48, annee == 2070),
               z3.Or(annee_debut != suivant, initial != age_fin))))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la correspondance des générations")

    # À la borne, une tendance affine positive se prolonge exactement,
    # migrations comprises. Sans deux rapports exploitables, utiliser la survie.
    d1, d2, n1, n2, survie, pente = z3.Reals("d1 d2 n1 n2 survie pente")
    precedent, recent = n1 / d1, n2 / d2
    tendance = 2 * recent - precedent
    valides = z3.And(d1 > 0, d2 > 0)
    prolonge = z3.If(valides, z3.If(tendance > 0, tendance, survie), survie)
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(survie >= 0, survie <= 1)
    solveur.add(z3.Or(
        prolonge < 0,
        z3.And(z3.Or(d1 <= 0, d2 <= 0, tendance <= 0), prolonge != survie),
        z3.And(valides, recent == precedent, recent > 0, prolonge != recent),
        z3.And(valides, recent == precedent + pente, recent + pente > 0,
               prolonge != recent + pente)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le prolongement ou son repli en 2070")

    # Le rapport de passage peut dépasser un en présence de migrations.
    debut, dernier, rapport = z3.Reals("debut dernier rapport")
    fin = dernier * rapport
    moyen = (debut + fin) / 2
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(debut >= 0, dernier >= 0, rapport >= 0)
    solveur.add(z3.Or(
        fin < 0, 2 * moyen != debut + fin,
        z3.And(moyen < debut, moyen < fin), z3.And(moyen > debut, moyen > fin),
        z3.And(rapport == 1, fin != dernier),
        z3.And(debut == dernier, fin + debut * (1 - rapport) != debut),
        z3.And(debut == dernier, rapport == 1, moyen != dernier)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conservation des effectifs")


def prouver_perimetre() -> None:
    """Prouver les proratas, l'unicité du raccord et les identités de croissance."""
    import z3

    prouver_cohortes()

    # Compter les paiements dus pour tout mois et toute année, même éloignée.
    mois, decalage = z3.Ints("mois decalage")
    paiements = z3.Sum([z3.If(12 * decalage + m >= mois, 1, 0) for m in range(1, 13)])
    formule = z3.If(decalage < 0, 0, z3.If(decalage > 0, 12, 13 - mois))
    solveur = z3.SolverFor("QF_LIA")
    solveur.add(mois >= 1, mois <= 12, paiements != formule)
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le prorata des pensions liquidées")

    # En 2025, conserver le montant hors minimum à la croissance de la grille
    # et ajouter une fois le minimum estimé. Si les deux progressent au même
    # rythme, le facteur de 2024 reste valable.
    cps, cor, minimum, variation, masse = z3.Reals("cps cor minimum variation masse")
    ancien, facteur, autre = z3.Reals("ancien facteur autre")
    estime = minimum + variation
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(cps > 0, cor > minimum, minimum >= 0, estime >= 0, masse > 0,
                ancien == cor / cps, facteur == (cor - minimum) / cps + estime / masse,
                autre * masse == (cor - minimum) * masse / cps + estime)
    solveur.add(z3.Or(
        facteur <= 0, autre != facteur,
        (facteur - ancien) * masse != variation - minimum * (masse / cps - 1),
        z3.And(minimum > 0, facteur * masse == ancien * masse + estime),
        z3.And(estime * cps == minimum * masse, facteur != ancien)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la prise en compte unique du minimum vieillesse")

    # Le raccord doit conserver la croissance entre deux dates projetées
    # des masses déjà corrigées du calendrier.
    base, service, suivant, brute, suite = z3.Reals("base service suivant brute suite")
    premiere, deuxieme, cible = z3.Reals("premiere deuxieme cible")
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(base > 0, service > 0, suivant > 0, brute > 0, suite > 0, facteur > 0,
                premiere == facteur * brute * service / base,
                deuxieme == facteur * suite * suivant / base)
    calendrier = ancien * brute * (service / base - 1)
    correction = (facteur - ancien) * brute * service / base
    solveur.add(z3.Or(
        deuxieme * brute * service != premiere * suite * suivant,
        z3.And(service == base, premiere != facteur * brute),
        z3.And(service != base, premiere == premiere * service / base),
        premiere - cible != ancien * brute - cible + calendrier + correction,
        z3.And(facteur != 1, premiere == premiere * facteur)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le passage unique à croissance inchangée")


def _comparer(avenir, rapport: Fraction, ecarts: dict[int, _Comparaison]) -> None:
    from retraite_notionnelle.cout import _prorata_liquidation

    verifier_cohortes()
    for (d, m), part in proratas_catala().items():
        if not isclose(_prorata_liquidation(2025 + d, 2025, m), part, rel_tol=1e-12):
            raise AssertionError(f"Prorata incorrect pour le mois {m} et le décalage {d}")
    comptes = ComptesRetraite(RACINE_DONNEES)
    facteur = avenir.facteur_perimetre_cor(comptes)
    if facteur is None or not isclose(facteur, rapport, rel_tol=1e-12):
        raise AssertionError(f"Facteur de passage de la grille incorrect en 2024 : {facteur}")
    grille = avenir.parts_pib_champ_cor(comptes)
    if grille.keys() != ecarts.keys():
        raise AssertionError("Le contrôle de la grille doit couvrir exactement 2025–2070")
    for a, c in ecarts.items():
        if not isclose(grille[a], c.corrigee, rel_tol=1e-12):
            raise AssertionError(f"{a} : la grille donne {grille[a]}, Catala {float(c.corrigee)}")


def verifier_grille(avenir) -> None:
    """Comparer le calcul indépendant de Catala au moteur chaque année."""
    _, facteur, ecarts = _catala(avenir)
    _comparer(avenir, facteur, ecarts)


def reconstitution_cps(avenir) -> dict[int, tuple[float, float]]:
    """Écart aux dix secteurs en points de PIB, grille annuelle et pensions servies.

    Chaque série est mise à l'échelle des CPS de la dernière année publiée.
    Les structures par groupe sont connues, il s'agit d'une reconstitution.
    """
    service = avenir.rapport_service
    ancrage = service[avenir.premiere_annee_projetee - 1]
    ecarts = {}
    for ligne in avenir.annees:
        if ligne.projete:
            continue
        conversion = 100 / (ligne.pib * ligne.coefficient_constants)
        mensuelle = ligne.base_modele * service[ligne.annee] / ancrage
        ecarts[ligne.annee] = ((ligne.base_modele - ligne.base) * conversion,
                               (mensuelle - ligne.base) * conversion)
    return ecarts


def main() -> None:
    from diagnostic_perimetre import _rapports_service_anciens
    from retraite_notionnelle import memoire

    prouver_perimetre()
    avenir = memoire.cout(comparaison=True).avenir
    cps, facteur, ecarts = _catala(avenir)
    _comparer(avenir, facteur, ecarts)
    # Les deux séries appliquent les mêmes mois de liquidation et la même
    # progression du minimum. Seule la lecture de la pyramide change.
    ancien = replace(avenir, rapport_service=_rapports_service_anciens())
    _, _, precedents = _catala(ancien)
    print(f"2024, CPS {float(cps):.5%} du PIB, COR {float(cps * facteur):.5%}, "
          f"facteur de passage {float(facteur):.9f}.")
    print("Avant et après alignement des générations, à mois de liquidation identiques.")
    print("Effet sur la masse avant le raccord aux comptes de 2024")
    for a in (2024, 2025, 2040, 2070):
        effet_brut = avenir.rapport_service[a] / ancien.rapport_service[a] - 1
        print(f"{a} {effet_brut:+.5%}")
    passe = reconstitution_cps(ancien)
    historique = reconstitution_cps(avenir)
    for debut in (min(historique), 2000, 2015):
        avant = mean(abs(e[1]) for a, e in passe.items() if a >= debut)
        apres = mean(abs(e[1]) for a, e in historique.items() if a >= debut)
        print(f"Écart absolu moyen aux CPS de {debut} à {max(historique)}, en points de PIB "
              f"avant {avant:.5f}, après {apres:.5f}.")
    print("Année  Part avant  Part après      COR   Écart avant   Écart après  Effet en points")
    for a in (2025, 2030, 2040, 2050, 2060, 2070):
        p, c = precedents[a], ecarts[a]
        effet = c.corrigee - p.corrigee
        print(f"{a} {float(p.corrigee):11.5%} {float(c.corrigee):11.5%} {float(c.cor):9.5%} "
              f"{float(100 * p.solde):+13.5f} {float(100 * c.solde):+13.5f} "
              f"{float(100 * effet):+15.5f}")
        if a in (2025, 2040, 2070):
            pib = Fraction(avenir.annee(a).pib) / 1000
            print(f"  En Md€ courants, écart initial {float(p.solde * pib):+.4f}, "
                  f"effet {float(effet * pib):+.4f}, écart restant {float(c.solde * pib):+.4f}.")
    print("Croissance cumulée depuis 2025, sur le même PIB réel")
    for a in (2040, 2070):
        origine, fin = avenir.annee(2025), avenir.annee(a)
        volume = fin.pib * fin.coefficient_constants / (origine.pib * origine.coefficient_constants)
        variations = (precedents[a].corrigee / precedents[2025].corrigee,
                      ecarts[a].corrigee / ecarts[2025].corrigee, ecarts[a].cor / ecarts[2025].cor)
        for libelle, facteur_pib in (("Part du PIB", 1), ("Dépenses en euros constants", volume)):
            brute, corrigee, cible = (float(v) * facteur_pib - 1 for v in variations)
            print(f"{a} {libelle}, avant {brute:+.5%}, après {corrigee:+.5%}, COR {cible:+.5%}.")
    initial = cps * facteur * Fraction(avenir.annee(2024).pib)
    pib_2025 = Fraction(avenir.annee(2025).pib)
    print(f"Hausse nominale de 2024 à 2025 de la grille "
          f"{float(ecarts[2025].corrigee * pib_2025 / initial - 1):.4%}"
          f" et du compte du COR {float(ecarts[2025].cor * pib_2025 / initial - 1):.4%}.")
    avant = mean(abs(c.solde) for c in precedents.values())
    apres = mean(abs(c.solde) for c in ecarts.values())
    print(f"Écart absolu moyen 2025–2070 en points de PIB avant {float(100 * avant):.5f}, "
          f"après {float(100 * apres):.5f}.")
    print(f"Écart signé moyen de {float(100 * mean(c.solde for c in ecarts.values())):+.5f}"
          f" point, maximum absolu en {max(ecarts, key=lambda a: abs(ecarts[a].solde))}.")


if __name__ == "__main__":
    main()
