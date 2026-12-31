"""Reconstituer l'hypothèse entree_independants de la page Coût (action 197).

    python scripts/calibrer_rci.py

Catala et le complément Python [z3] sont nécessaires ici seulement. La grille
lit la série publiée dans hypotheses_projection.yaml. Ce contrôle indépendant
ne récrit rien. Il ne consulte qu'une pension EACR, celle de fin 2013.

On suppose stable le nombre moyen d'équivalents de points ordinaires (Catala).
Le moteur calcule la pension des carrières candidates, de zéro à 35 années
avant l'installation, en gardant la date de départ de l'artisan.
Z3 choisit un profil par génération qui minimise le pire écart relatif annuel
à cette hypothèse. Il ne démontre ni les durées réelles, ni leur répartition.
"""
from __future__ import annotations

import csv
import json
import subprocess
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import z3

from retraite_notionnelle import cout
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.population import CohortesServies, Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

STOCK = Path(__file__).resolve().parents[1] / "catala" / "rci" / "stock.catala_fr"
ANNEES = range(2013, 2025)
GENERATIONS = range(1935, 1961, 5)
DELAI_MAX = 35
ECHELLE = 10_000_000


def _lignes(nom):
    with (RACINE_DONNEES / "reference" / "regimes" / nom).open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def cibles() -> dict[int, Fraction]:
    """La pension de 2013 au point de chaque année, en euros courants."""
    pension = next(Fraction(l["pension"]) for l in _lignes("pensions_moyennes.csv")
                   if l["annee"] == "2013" and l["caisse"] == "rci_complementaire")
    points = {int(l["annee"]): Fraction(l["valeur"]) for l in _lignes("valeurs_point.csv")
              if l["regime"] == "rci" and l["mesure"] == "valeur_service"}
    resultat = {}
    for annee in ANNEES:
        entrees = dict(pension_centimes=round(pension * 100),
                       point_initial=round(points[2013] * 1000),
                       point_servi=round(points[annee] * 1000))
        sortie = subprocess.check_output([
            "catala", "interpret", "--no-stdlib", "-s", "Stock", "-F", "json",
            "--input", json.dumps(entrees), str(STOCK)])
        resultat[annee] = Fraction(json.loads(sortie)["mensuel_centimes"]) / 100
    return resultat


def ecarts_par_generation(cibles):
    """Chaque délai sous la même pyramide. La grille complète, avec la
    mortalité de chaque cas et les poids recalés, se vérifie séparément
    dans test_pension_rci.py. Un changement de métier ne change pas les
    têtes du RCI sur cette plage de durées, ce que l'on contrôle ici."""
    p = Parametres()
    simulation = SimulateurDeDonnees(p).pour_la_projection()
    # La cible est une pension moyenne au 31 décembre : ses têtes et ses euros
    # se comptent sur les présents de ce jour.
    population = CohortesServies(Population(p.racine_donnees, p.hypothese_esperance_vie),
                                 simulation.mortalite).au_31_decembre
    revalo = cout.RevalorisationServie(simulation, 1945, cout.HORIZON)
    artisan = next(c for c in GRILLE_DU_COUT if c.code == "artisan")
    totaux = {}
    ecarts = {a: {} for a in ANNEES}
    # Chaque série d'essai appartient au simulateur de cette étude.
    # Les variantes partent ensemble au moteur, par lots de six.
    essais = []
    for delai in range(DELAI_MAX + 1):
        code = f"essai_rci_{delai}"
        simulation.macro._hypotheses[code] = [
            {"generation": 1930, "annees": 0}, {"generation": 1935, "annees": delai}]
        essais.append(replace(artisan, code=code, serie_entree=code))
    par_code = {cas.code: [] for cas in essais}
    for i in range(0, len(essais), 6):
        pensionnes, _ = cout._pensionnes(simulation, tuple(essais[i:i+6]), "droit")
        for x in pensionnes:
            par_code[x.code].append(x)
    for delai, cas in enumerate(essais):
        pensionnes = par_code[cas.code]
        for annee, cible in cibles.items():
            euros = simulation.macro.coefficient_prix(p.annee_euros_constants, annee) / 12
            parts = {}
            for x in pensionnes:
                masses, tetes = cout._masses_regimes([x], population, annee, {cas.code: 1.}, revalo)
                if tetes.get("rci", 0) > 0:
                    parts[x.generation] = (masses["rci"] * euros, tetes["rci"])
            effectifs = {g: n for g, (_, n) in parts.items()}
            if effectifs != totaux.setdefault(annee, effectifs):
                raise ValueError(f"{annee}, délai {delai} : les bénéficiaires ont changé")
            masse_cible = somme_ordonnee(effectifs.values()) * float(cible)
            for g, (masse, n) in parts.items():
                terme = round(ECHELLE * (masse - n * float(cible)) / masse_cible)
                ecarts[annee].setdefault(g, []).append(terme)
    return ecarts


def optimiser(ecarts):
    """Écart signé par année, génération et délai, en dix-millionièmes de
    la masse cible. Chaque année borne le même maximum, dans les deux sens.
    Trois paramètres pour les six générations, les autres délais sont
    interpolés à l'année la plus proche, demi-année arrondie vers le haut."""
    solveur = z3.Optimize()
    delais = dict(zip(GENERATIONS, z3.Ints("d35 d40 d45 d50 d55 d60")))
    a, b, c, d, e, f = delais.values()
    solveur.add(0 <= a, a <= d, d <= f, f <= DELAI_MAX)
    solveur.add(b == (2 * a + d + 1) / 3, c == (a + 2 * d + 1) / 3, e == (d + f + 1) / 2)
    pire = z3.Int("pire")
    solveur.add(pire >= 0)
    for annee, groupes in ecarts.items():
        termes = []
        for g, valeurs in groupes.items():
            if g < GENERATIONS.start:
                termes.append(valeurs[0])
                continue
            terme = z3.Int(f"ecart_{annee}_{g}")
            solveur.add(z3.Or([z3.And(delais[g] == i, terme == v)
                               for i, v in enumerate(valeurs)]))
            termes.append(terme)
        total = z3.Sum(termes)
        solveur.add(-pire <= total, total <= pire)
    solveur.minimize(pire)
    for delai in (a, d, f):
        solveur.minimize(delai)
    if solveur.check() != z3.sat:
        raise ValueError("Le réglage du RCI n'a pas de solution vérifiée")
    modele = solveur.model()
    return tuple(modele[x].as_long() for x in delais.values()), modele[pire].as_long()


def main():
    reglages, pire = optimiser(ecarts_par_generation(cibles()))
    print(f"Écart maximal à la cible de points : {pire / ECHELLE:.4%}")
    macro = SimulateurDeDonnees(Parametres()).macro
    for g, delai in zip(GENERATIONS, reglages):
        print(f"Génération {g} : {delai} années avant l’artisanat")
        if macro.delai_entree("entree_independants", g) != delai:
            raise SystemExit(f"Le délai de la génération {g} diffère de la grille")


if __name__ == "__main__":
    main()
