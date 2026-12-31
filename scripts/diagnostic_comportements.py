"""Comparer les choix de liquidation au premier taux plein de la grille.

    python scripts/diagnostic_comportements.py
    python scripts/diagnostic_comportements.py --csv generations
    python scripts/diagnostic_comportements.py --csv flux
    python scripts/diagnostic_comportements.py --csv cor
    python scripts/diagnostic_comportements.py --csv profils
"""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass, fields, replace
from functools import cache
from statistics import mean

from retraite_notionnelle import comportements, cout, memoire
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.population import CarrieresIncompletes, CohortesServies, Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

MODES = ("avant", "longues", "decote", "surcote", "apres")


@cache
def _donnees():
    s = SimulateurDeDonnees(Parametres())
    racine = s.parametres.racine_donnees
    pensionnes, _ = memoire.grille_du_cout(s.parametres)
    grille = cout._grille_de_service(pensionnes)
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE,
                                       cout.HORIZON)
    pop = CohortesServies(Population(racine), s.mortalite)
    return s, grille, pop, revalo, ComptesRetraite(racine), DepensesRetraite(racine)


@cache
def _variante(mode):
    """Recalculer poids, durées et ancrage pour chaque hypothèse isolée."""
    if mode not in MODES:
        raise ValueError(f"Variante inconnue {mode}")
    s, grille, pop = _donnees()[:3]
    if mode != "avant":
        initial = cout._ponderation(s, "effectifs", GRILLE_DU_COUT,
                                    tetes=cout._tetes_par_poids(grille, pop))
        grille = comportements.grille(s, grille, initial, longues=mode in ("longues", "apres"),
                                      decote=mode in ("decote", "apres"),
                                      surcote=mode in ("surcote", "apres"))
    return recalculer(grille, service_connu=mode == "apres")


def recalculer(grille, *, service_connu=False):
    """Refaire les calages et le compte 2024 à partir des droits non ajustés."""
    s, _, pop, revalo, cor, depenses = _donnees()
    tetes = cout._tetes_par_poids(grille, pop)
    bruts = cout._ponderation(s, "effectifs", GRILLE_DU_COUT, tetes=tetes)
    durees = cout._durees_de_la_grille(grille, bruts, CarrieresIncompletes(s.parametres.racine_donnees))
    grille = cout._ajuster_durees(grille, durees)
    poids = cout._poids_par_groupe(bruts, grille, pop, revalo, cor.decomposition, depenses,
                                  s.effectifs, prorata=True)
    avenir = memoire.cout(comparaison=True).avenir
    if not service_connu:
        service = {}
        for an in avenir.service:
            masses, _, n = cout._masses(grille, pop, an, poids(an), revalo, actuel_seul_au_prorata=True)
            service[an] = cout.ServiceAnnuel(masses["actuel"], n[cout.TETES_TOUTES], n[cout.ANNEES_SERVIES])
        rapport = {an: r * service[an].masse / avenir.service[an].masse
                   for an, r in avenir.rapport_service.items()}
        avenir = replace(avenir, service=service, rapport_service=rapport)
    return grille, pop, revalo, poids, avenir, avenir.parts_pib_champ_cor(cor)


def sans_comportements():
    """Référence des diagnostics historiques, mêmes dates et droits qu'avant."""
    return _variante("avant")[4]


def grille_corrigee():
    return _variante("apres")


@dataclass(frozen=True)
class Ligne:
    version: str
    profil: str
    regime: str
    generation: int
    date: int
    motif: str
    part: float
    poids_65: float
    poids_2024: float
    residents_2024: float
    trimestres: int
    annuel_ouverture: float


def _ouverture(depart):
    return somme_ordonnee(d.montant for d in depart.droits
                          if (d.annee, d.mois) == (depart.annee, depart.mois))


def lignes():
    for version in ("avant", "apres"):
        yield from lignes_grille(version, _variante(version))


def lignes_grille(version, calcul):
    """Extraire les profils après calage avec les poids propres à la variante."""
    regimes = {c.code: comportements.regime_principal(c) for c in GRILLE_DU_COUT}
    grille, pop, _, poids, _, _ = calcul
    w = poids(2024)
    survies = cout._survies_alignees(grille, w, 2024)
    for p in grille:
        for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
            g = p.generation + i
            if not 1930 <= g <= 2000:
                continue
            plein = comportements.reference(p, i)
            if plein is None:
                raise ValueError(f"Droits manquants pour {p.code}, {g}")
            survie = survies.get((p.code, p.generation, i), 1.0)
            for d in p.options(i) or (plein,):
                motif = "surcote" if d.majoration > 0 else d.motif
                yield Ligne(version, p.code, regimes[p.code], g, d.date, motif, d.part,
                            poids(g + 65)[p.code], w[p.code] * survie, pop.effectif(2024 - g, 2024),
                            d.valides, _ouverture(d))


def cas_a_verifier():
    """Tester les deux exercices de chaque date, y compris les premières mensualités."""
    grille = grille_corrigee()[0]
    dossiers = comportements.dossiers(*_donnees()[:2])
    for p in grille:
        for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
            options = p.options(i)
            if not options:
                continue
            if abs(somme_ordonnee(d.part for d in options) - 1) > 1e-12:
                raise ValueError(f"Part de cohorte non conservée pour {p.code}, {p.generation + i}")
            plein = comportements.reference(p, i)
            if plein is None:
                plein = dossiers[p.code, p.generation + i, "plein"]
            for d in options:
                if d == replace(plein, part=d.part):
                    continue
                for an in sorted({plein.annee, plein.annee + 1, d.annee, d.annee + 1}):
                    yield an, plein.date, d.date, d.part, _ouverture(plein), _ouverture(d)


def ecarts():
    cor = _donnees()[4]
    parts = {mode: _variante(mode)[5] for mode in MODES}
    for an in parts["avant"]:
        ref = cor.depense(an)
        yield an, ref * 100, *(100 * (parts[m][an] - ref) for m in MODES)


def ecrire_cor(sortie, releve):
    table = csv.writer(sortie, lineterminator="\n")
    table.writerow(("annee", "cor_pct_pib", *(f"ecart_{m}_pt" for m in MODES),
                    "modele_avant_pct_pib", "modele_apres_pct_pib", "variation_pt"))
    for an, cor, *valeurs in releve:
        a, b = valeurs[0], valeurs[-1]
        table.writerow((an, *(f"{v:.9f}" for v in (cor, *valeurs, cor + a, cor + b, b - a))))


def main():
    import references_comportements as ref
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", choices=("generations", "cor", "profils", "flux"))
    args = parser.parse_args()
    if args.csv == "cor":
        ecrire_cor(sys.stdout, ecarts())
        return
    if args.csv == "flux":
        ref.ecrire_flux(_variante("avant"), grille_corrigee(), sys.stdout)
        return
    donnees = list(lignes())
    if args.csv == "generations":
        ref.ecrire(donnees, sys.stdout)
    elif args.csv == "profils":
        e = csv.DictWriter(sys.stdout, fieldnames=[f.name for f in fields(Ligne)], lineterminator="\n")
        e.writeheader()
        e.writerows(vars(l) for l in donnees)
    else:
        ref.afficher(donnees)
        releve = list(ecarts())
        print("Effets isolés et combinés, en points de PIB")
        for i, mode in enumerate(MODES, 2):
            erreurs = {l[0]: l[i] for l in releve}
            pic = max(erreurs, key=lambda a: abs(erreurs[a]))
            print(f"{mode:10} moyenne absolue {mean(map(abs, erreurs.values())):.6f}  "
                  f"2038 {erreurs[2038]:+.6f}  maximum {erreurs[pic]:+.6f} en {pic}")


if __name__ == "__main__":
    main()
