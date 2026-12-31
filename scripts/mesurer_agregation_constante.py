"""Comparer le bilan national et les deux agrégations des mêmes dossiers.

    python scripts/mesurer_agregation_constante.py --tours 3 > /tmp/agregation.csv

Les chronos incluent la lecture par lots des dossiers déjà calculés. Ils
excluent le calcul national de contrôle et l'écriture du fichier annuel.
"""
from __future__ import annotations

import argparse
import csv
import functools
import sys
from statistics import median
from time import perf_counter, process_time

import grille_large as grille
from audit_population_trajectoire import avant_correction, ecarts


def exporter(sortie, cor, national, avant, apres):
    """Les coûts en millions courants et les soldes en fractions du PIB.

    La série propre au champ du COR est commune aux six lignes de l'année.
    """
    if national != apres:
        raise AssertionError("Les bilans complets diffèrent à population constante")
    calculs = national, avant, apres
    propres = [c.avenir.parts_pib_champ_cor(cor) for c in calculs]
    for nom, parts in zip(("national", "avant", "après"), propres, strict=True):
        erreur = ecarts(parts, cor)["erreur_absolue_moyenne_pt"]
        print(f"{nom} · erreur absolue moyenne au COR {erreur:.9f} point de PIB", file=sys.stderr)
    table = csv.writer(sortie, lineterminator="\n")
    table.writerow(("annee", "scenario", "pib", "depense_nationale", "depense_avant",
                    "depense_apres", "solde_national", "solde_avant", "solde_apres",
                    "cor_pct_pib", "modele_national_pct_pib", "modele_avant_pct_pib",
                    "modele_apres_pct_pib"))
    for an in range(2025, 2071):
        depenses = [c.avenir.annee(an) for c in calculs]
        soldes = [c.solde.annee(an) for c in calculs]
        if len({l.pib for l in depenses}) != 1 or depenses[0].pib <= 0:
            raise ValueError(f"PIB manquant ou différent en {an}")
        for scenario, _ in grille.C.SCENARIOS:
            table.writerow((an, scenario, depenses[0].pib, *(l.cout(scenario) for l in depenses),
                            *(l.solde(scenario) for l in soldes), 100 * cor.depense(an),
                            *(100 * p[an] for p in propres)))


def mesurer(tours):
    p = grille.Parametres()
    profils = grille.reference()
    national = grille.memoire.cout(p, comparaison=True)
    dossiers, refus = grille.memoire.grille_du_cout(p)
    cas, _, _ = grille.pseudo(profils)
    if grille.simuler(p, cas, 1) != (dossiers, refus):
        raise AssertionError("Dossiers individuels ou refus différents entre les deux simulations")
    print(f"{len(dossiers)} dossiers, refus {refus}", file=sys.stderr)
    calculs = (("avant", avant_correction),
               ("apres", functools.partial(grille.calculer, comparaison=True)))
    resultats = {}
    mesures = {nom: [] for nom, _ in calculs}
    for i in range(tours):
        for nom, calculer in calculs[::1 if i % 2 == 0 else -1]:
            debut, cpu = perf_counter(), process_time()
            calcul = calculer(p, profils)
            ecoule, processeur = perf_counter() - debut, process_time() - cpu
            if calcul != resultats.setdefault(nom, calcul):
                raise AssertionError(f"Bilan variable au passage {i + 1} pour {nom}")
            mesures[nom].append((ecoule, processeur))
            print(f"{nom} {i+1} · {ecoule:.3f} s écoulées, {processeur:.3f} s CPU Python", file=sys.stderr)
    for nom, temps in mesures.items():
        print(f"{nom} · médianes " + ", ".join(f"{median(t):.3f} s" for t in zip(*temps)), file=sys.stderr)
    return grille.ComptesRetraite(p.racine_donnees), national, resultats["avant"], resultats["apres"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tours", type=int, default=1)
    args = parser.parse_args()
    if args.tours < 1:
        parser.error("Au moins un passage")
    exporter(sys.stdout, *mesurer(args.tours))


if __name__ == "__main__":
    main()
