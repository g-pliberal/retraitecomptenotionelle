"""Tester les poids de la population avant de lancer les calculs des pensions.

    python scripts/audit_population_trajectoire.py
    python scripts/audit_population_trajectoire.py --temoin
    python scripts/audit_population_trajectoire.py --temoin-avant

Le témoin fait passer uniquement les profils de référence par les pseudo-caisses
de la grille élargie. Il isole un écart de méthode à population identique.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from math import isclose, isfinite
from statistics import mean
from time import perf_counter

import grille_large as grille
from retraite_notionnelle.somme import somme_ordonnee


def redistribution(variantes, poids, generation):
    """Distance en variation totale à poids de caisse fixes, avant survie et service."""
    parts = [v.part_de_la_generation(generation) for v in variantes]
    corriges = [p * f for p, f in zip(poids, parts, strict=True)]
    if not all(isfinite(x) and x >= 0 for x in (*poids, *parts, *corriges)):
        raise ValueError(f"Poids non fini ou négatif pour la génération {generation}")
    brut = somme_ordonnee(poids)
    total = somme_ordonnee(corriges)
    if not brut or not isclose(brut, total, rel_tol=1e-10):
        raise ValueError(f"Masse non conservée pour la génération {generation}")
    ecart = somme_ordonnee(abs(b - a) for a, b in zip(poids, corriges, strict=True))
    return {"variantes_positives": somme_ordonnee(p > 0 for p in corriges),
            "poids_redistribue_pct": 50 * ecart / brut}


def mesurer_population():
    p = grille.Parametres()
    racine = p.racine_donnees
    source = grille.eir(racine)
    effectifs = grille.SimulateurDeDonnees(p).effectifs
    points = grille.multiplicateurs(grille.centiles(racine)[1])
    resultat = {"millesime": source.millesime, "eir": grille.composition_eir(source)}
    for nom in ("reference", "ensemble", "population"):
        debut = perf_counter()
        variantes = grille.grille(nom, effectifs, source, points, racine)
        cout = perf_counter() - debut
        if len({v.cas.code for v in variantes}) != len(variantes):
            raise ValueError(f"Codes de variante en double dans {nom}")
        poids = grille.poids_retraites(variantes, effectifs, source.millesime)
        resultat[nom] = {
            "secondes_construction": cout,
            "variantes": len(variantes),
            "groupes": Counter(v.groupe for v in variantes),
            "couples_avant_filtres": len(variantes) * len(grille.C.generations()),
            "lots_sur_4_processus": len(grille.morceaux_de(grille.pseudo(variantes)[0], 4)),
            "composition_brute": grille.composition(variantes, effectifs, source),
            "variantes_avec_parts": somme_ordonnee(bool(v.parts_des_generations) for v in variantes),
            "generations": {g: redistribution(variantes, poids, g) for g in (1953, 1957, 1974, 2000)},
        }
    return resultat


def ecarts(parts, cor):
    """Le champ comparable au COR du modèle, en points, sans la série officielle affichée."""
    if set(parts) != set(range(2025, 2071)):
        raise ValueError("Il faut les 46 exercices de 2025 à 2070")
    valeurs = {an: 100 * (part - cor.depense(an)) for an, part in parts.items()}
    return {"ecarts_pt": valeurs, "erreur_absolue_moyenne_pt": mean(map(abs, valeurs.values()))}


def avant_correction(p, profils):
    """Ancienne agrégation pour reproduire le témoin daté de l'audit.

    Les pseudo-caisses tenaient aussi lieu de caisses de liquidation et
    leurs diviseurs remplaçaient les têtes propres à chaque profil.
    """
    racine = p.racine_donnees
    cas, retraites, cotisants = grille.pseudo(profils)
    dossiers = grille.simuler(p, cas, 1)
    s = grille.SimulateurDeDonnees(p)
    diviser = grille.tetes_des_caisses_reelles(profils, s.effectifs)
    s.effectifs = grille.EffectifsRepartis(s.effectifs, retraites)
    s.cotisants = grille.EffectifsRepartis(s.cotisants, cotisants)
    variante = grille.variante_du_scenario(p.scenario_projection, racine / "reference" / "macro")
    donnees = (s, grille.DepensesRetraite(racine), grille.Population(racine),
               grille.ComptesRetraite(racine, variante=variante))
    lots = dict(cas_types=cas, grille_simulee=dossiers,
                tetes_par_poids=lambda pensionnes, population: diviser(
                    grille.C._tetes_par_poids(pensionnes, population)))
    cout = grille.C.calculer_cout(*donnees, assiette=grille.AssietteActivite(racine), **lots)
    return grille.C.comparer_au_cor(cout, *donnees, **lots)


def temoin(avant=False):
    p = grille.Parametres()
    cor = grille.ComptesRetraite(p.racine_donnees)
    national = grille.memoire.cout(p, comparaison=True)
    profils = grille.reference()
    cas, _, _ = grille.pseudo(profils)
    pseudo = (avant_correction(p, profils) if avant
              else grille.calculer(p, profils, comparaison=True))
    # Les deux entrées sont ici en cache. Vérifier les droits et les refus.
    reference = grille.memoire.grille_du_cout(p)
    if grille.simuler(p, cas, 1) != reference:
        raise ValueError("Les pseudo-caisses ont modifié les dossiers individuels")
    # L'ancien contrôle porte sur plusieurs indicateurs de natures distinctes.
    # Conserver la clé et les valeurs pour pouvoir lire le maximum dans son unité.
    a, b = grille.indicateurs(national), grille.indicateurs(pseudo)
    scenario, cle = max(((s, k) for s, _ in grille.C.SCENARIOS for k in a[s]),
                        key=lambda couple: abs(b[couple[0]][couple[1]] - a[couple[0]][couple[1]]))
    return {"couples_simules": len(reference[0]),
            "ecart_maximal_page_cout": {
                "scenario": scenario, "indicateur": cle, "horizon": a["annee_horizon"],
                "national": a[scenario][cle], "pseudo_caisses": b[scenario][cle],
                "difference": b[scenario][cle] - a[scenario][cle]},
            "national": ecarts(national.avenir.parts_pib_champ_cor(cor), cor),
            "pseudo_caisses": ecarts(pseudo.avenir.parts_pib_champ_cor(cor), cor)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choix = parser.add_mutually_exclusive_group()
    choix.add_argument("--temoin-avant", action="store_true", help="Rejouer les pseudo-caisses de l’audit initial")
    choix.add_argument("--temoin", action="store_true", help="Comparer les deux modes sur les mêmes profils")
    args = parser.parse_args()
    mesure = temoin(avant=args.temoin_avant) if args.temoin or args.temoin_avant else mesurer_population()
    print(json.dumps(mesure, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
