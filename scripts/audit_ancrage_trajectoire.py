"""Mesurer la dépendance du contrôle aux parts de dépenses projetées par le COR.

    python scripts/audit_ancrage_trajectoire.py
    python scripts/audit_ancrage_trajectoire.py --csv
    python scripts/audit_ancrage_trajectoire.py --chrono 3

Le gel remplace les seules parts cibles des six groupes après 2025. Les
effectifs, les droits et les poids effectivement servis continuent d'évoluer.
L'essai porte sur notre grille nationale, sans lancer TRAJECTOiRE.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import astuple, dataclass, fields, replace
from math import isclose, isfinite
from statistics import mean, median
from time import perf_counter, process_time

from diagnostic_comportements import _donnees, grille_corrigee
from retraite_notionnelle import cout
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.somme import somme_ordonnee

DEBUT = 2025
ANNEES = range(DEBUT, cout.HORIZON + 1)


@dataclass(frozen=True)
class PartsFixes:
    """Adapter seulement la lecture des six cibles par _poids_par_groupe."""

    decomposition: object

    def valeur(self, grandeur, groupe, annee):
        if grandeur == "depense_part_pib" and groupe in cout.GROUPES_DU_MODELE:
            annee = min(annee, DEBUT)
        return self.decomposition.valeur(grandeur, groupe, annee)


@dataclass(frozen=True)
class Annee:
    annee: int
    cor_pct_pib: float
    modele_pct_pib: float
    gel_pct_pib: float
    ecart_modele_pt: float
    ecart_gel_pt: float
    gel_moins_modele_pt: float
    beneficiaires_modele: float
    beneficiaires_gel: float
    poids_reaffecte_pct: float


def decomposer(ligne: Annee) -> tuple[float, float]:
    """Partager la variation entre stock de clôture et dépense par personne.

    On moyenne les deux ordres de substitution. Le montant par personne
    incorpore le calendrier du service ainsi que la composition du stock.
    """
    a, b = ligne.beneficiaires_modele, ligne.beneficiaires_gel
    p, q = ligne.modele_pct_pib / a, ligne.gel_pct_pib / b
    return (b - a) * (p + q) / 2, (q - p) * (a + b) / 2


def raccorder(avenir, service, cor):
    """Refaire le numérateur à partir des seuls droits de la variante.

    Le service est mesuré en euros constants. Le raccord de 2024 fournit
    l'échelle. N'emprunter aux années suivantes ni la masse de la grille
    nationale ni son rapport de service ni sa dépense officielle.
    """
    base = avenir.annee(DEBUT - 1).base / service[DEBUT - 1].masse
    lignes = [replace(l, base_modele=base * service[l.annee].masse * l.facteur_reversion)
              if l.projete else l for l in avenir.annees]
    variante = replace(avenir, annees=lignes, rapport_service={}, service=service)
    return variante.parts_pib_champ_cor(cor)


def _verifier_cibles(grille, pop, revalo, effectifs, cibles, an, poids):
    """Relire les parts et les têtes du RCI après réalignement des survies."""
    if (not all(isfinite(x) and x >= 0 for x in poids.values())
            or not isclose(somme_ordonnee(poids.values()), 1, rel_tol=1e-12)):
        raise AssertionError(f"Poids invalides en {an}")
    survies = cout._survies_alignees(grille, poids, an)
    masses = defaultdict(float)
    rci = 0.0
    for _, regime, n, masse in cout._servies_par_regime(
            grille, pop, an, poids, revalo, survies, prorata=True):
        if regime == "rci":
            rci += n
        masses[regime] += masse
    if not isclose(rci, effectifs.beneficiaires_rci(an), rel_tol=0, abs_tol=0.001):
        raise AssertionError(f"Le calage des bénéficiaires du RCI diverge en {an}")
    c = {g: cibles.valeur("depense_part_pib", g, an) for g in cout.GROUPES_DU_MODELE}
    m = {g: somme_ordonnee(masses[r] for r in membres)
         for g, membres in cout.GROUPES_DU_MODELE.items()}
    tc, tm = somme_ordonnee(c.values()), somme_ordonnee(m.values())
    if max(abs(m[g] / tm - c[g] / tc) for g in c) > 1e-8:
        raise AssertionError(f"Les parts de dépenses divergent en {an}")


def calculer(chrono=0):
    s, _, _, _, cor, depenses = _donnees()
    grille, pop, revalo, _, avenir, national = grille_corrigee()
    if (cout._annees_du_cor(cor.decomposition) != (DEBUT, cout.HORIZON)
            or avenir.premiere_annee_projetee != DEBUT):
        raise ValueError("Le premier millésime des six groupes doit être 2025")
    tetes = cout._tetes_par_poids(grille, pop)
    bruts = cout._ponderation(s, "effectifs", GRILLE_DU_COUT, tetes=tetes)
    exercices = range(DEBUT - 1, cout.HORIZON + 1)
    for an in exercices:
        bruts(an)

    def passage(cibles):
        # Chaque passage reconstruit le calage. Seuls les éléments communs
        # (les droits, la population et les poids bruts) restent en mémoire.
        poids = cout._poids_par_groupe(bruts, grille, pop, revalo, cibles, depenses,
                                       s.effectifs, tetes, prorata=True)
        service = {}
        for an in exercices:
            masses, _, n = cout._masses(grille, pop, an, poids(an), revalo,
                                        actuel_seul_au_prorata=True)
            service[an] = cout.ServiceAnnuel(masses["actuel"], n[cout.TETES_TOUTES],
                                              n[cout.ANNEES_SERVIES])
        return service, {an: poids(an) for an in exercices}, raccorder(avenir, service, cor)

    cibles = {"modele": cor.decomposition, "gel": PartsFixes(cor.decomposition)}
    essais = {nom: passage(c) for nom, c in cibles.items()}
    for nom, (service, poids, _) in essais.items():
        for an in ANNEES:
            _verifier_cibles(grille, pop, revalo, s.effectifs, cibles[nom], an, poids[an])
    courant, w, parts = essais["modele"]
    gel, v, fixes = essais["gel"]
    for an in exercices:
        if not all(isclose(a, b, rel_tol=1e-12)
                   for a, b in zip(astuple(courant[an]), astuple(avenir.service[an]))):
            raise AssertionError(f"Le service national n'est pas reproduit en {an}")
        if an <= DEBUT and (w[an] != v[an] or courant[an] != gel[an]):
            raise AssertionError(f"Le gel change la référence en {an}")
    lignes = []
    for an in ANNEES:
        if not isclose(parts[an], national[an], rel_tol=1e-12):
            raise AssertionError(f"La part de PIB nationale diverge en {an}")
        ref, a, b = 100 * cor.depense(an), 100 * parts[an], 100 * fixes[an]
        mouvement = 50 * somme_ordonnee(abs(w[an][k] - v[an][k]) for k in w[an])
        lignes.append(Annee(an, ref, a, b, a - ref, b - ref, b - a,
                            courant[an].beneficiaires, gel[an].beneficiaires, mouvement))

    if chrono:
        temps = defaultdict(list)
        for i in range(chrono):
            for nom in reversed(cibles) if i % 2 else cibles:
                debut, cpu = perf_counter(), process_time()
                resultat = passage(cibles[nom])
                temps[nom].append((perf_counter() - debut, process_time() - cpu))
                if resultat != essais[nom]:
                    raise AssertionError(f"Résultat instable pour {nom}")
        for nom, mesures in temps.items():
            reel, cpu = zip(*mesures)
            for i, (t, p) in enumerate(mesures, 1):
                print(f"{nom} passage {i}, écoulé {t:.4f} s, processeur {p:.4f} s", file=sys.stderr)
            print(f"{nom}, {chrono} passages après chauffe, médianes en secondes, "
                  f"écoulé {median(reel):.4f}, processeur {median(cpu):.4f}", file=sys.stderr)
    return lignes


def ecrire(lignes, sortie):
    table = csv.writer(sortie, lineterminator="\n")
    table.writerow([f.name for f in fields(Annee)])
    for l in lignes:
        table.writerow([l.annee, *(f"{v:.9f}" for v in astuple(l)[1:])])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true")
    parser.add_argument("--chrono", type=int, default=0, metavar="N",
                        help="chronométrer N passages par variante, hors préparation et contrôles")
    args = parser.parse_args()
    if args.chrono < 0:
        parser.error("--chrono doit être positif ou nul")
    lignes = calculer(args.chrono)
    if args.csv:
        ecrire(lignes, sys.stdout)
        return
    print("Année  Écarts au COR et effet du gel en points de PIB")
    print("             modèle          gel        effet        stock   par personne")
    for l in lignes:
        if l.annee in (2025, 2035, 2038, 2039, 2040, 2045, 2070):
            print(l.annee, *(f"{v:+12.6f}" for v in (
                l.ecart_modele_pt, l.ecart_gel_pt, l.gel_moins_modele_pt, *decomposer(l))))
    for champ in ("ecart_modele_pt", "ecart_gel_pt"):
        e = {l.annee: getattr(l, champ) for l in lignes}
        pic = max(e, key=lambda a: abs(e[a]))
        print(f"{champ}, écart absolu moyen {mean(map(abs, e.values())):.6f}, "
              f"maximum absolu en {pic} ({e[pic]:+.6f})")


if __name__ == "__main__":
    main()
