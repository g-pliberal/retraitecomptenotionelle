"""Comparer les motifs de liquidation aux flux et générations de la DREES et les âges au COR.

Chaque ligne décrit une fraction d'un profil daté pour une naissance en
janvier. Les poids des profils de 65 ans fixent la composition de chaque
génération. Les entrées de 2024 utilisent les poids et la population de
2024, avec des naissances uniformes au cours de l'année.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import NamedTuple

from references_departs import GENERATIONS, TEMOINS, ages_cor
from retraite_notionnelle.facteurs_depense import _partis
from retraite_notionnelle.somme import somme_ordonnee

DREES = (Path(__file__).resolve().parents[1] / "docs" / "mesures" / "197"
         / "2026-12-29-les-comportements-drees.csv")
VERSIONS = ("avant", "apres")
RG = "regime_general"
MOTIFS = ("carriere_longue", "decote", "surcote")


class _Age(NamedTuple):
    generation: int
    age_mois: int
    poids_65: float


def ages(lignes):
    """Âges moyens par génération. Conserver les lacunes du COR sans interpolation."""
    groupes = {v: defaultdict(list) for v in VERSIONS}
    for l in lignes:
        if 1930 <= l.generation <= 2000:
            groupes[l.version][l.generation].append(
                _Age(l.generation, l.date - 12 * l.generation, l.part * l.poids_65))
    if groupes["avant"].keys() != groupes["apres"].keys():
        raise ValueError("Générations différentes avant et après correction")
    cor = ages_cor(p for groupe in groupes["avant"].values() for p in groupe)

    def moyenne(profils):
        masse = somme_ordonnee(p.poids_65 for p in profils)
        if masse <= 0:
            raise ValueError(f"Génération sans poids en {profils[0].generation}")
        return somme_ordonnee(p.poids_65 * p.age_mois for p in profils) / masse / 12

    return {g: (moyenne(groupes["avant"][g]), moyenne(groupes["apres"][g]),
                cor[g][1] if g in cor else None)
            for g in sorted(groupes["avant"])}


def ecrire(lignes, sortie):
    tableau = csv.writer(sortie, lineterminator="\n")
    tableau.writerow(("generation", "age_avant_ans", "age_apres_ans", "cor_ans",
                      "ecart_avant_mois", "ecart_apres_mois"))
    for g, (avant, apres, ref) in ages(lignes).items():
        cibles = ("", "", "") if ref is None else (
            f"{ref:.8f}", f"{12 * (avant-ref):.8f}", f"{12 * (apres-ref):.8f}")
        tableau.writerow((g, f"{avant:.8f}", f"{apres:.8f}", *cibles))


def effectifs(lignes):
    """Effectifs du flux 2024 et poids relatifs de la génération 1957.

    Le dénominateur de chaque caisse inclut les départs ordinaires. Un
    départ de référence en novembre 2023 contribue pour dix douzièmes au
    flux 2024, un départ de novembre 2024 pour deux douzièmes seulement.
    """
    flux = defaultdict(list)
    generation = defaultdict(list)

    def ajouter(table, ligne, poids):
        for regime in (ligne.regime, "tous_regimes"):
            table[ligne.version, regime, "ensemble"].append(poids)
            if ligne.motif in MOTIFS:
                table[ligne.version, regime, ligne.motif].append(poids)

    for l in lignes:
        if l.generation == 1957:
            ajouter(generation, l, l.part * l.poids_65)
        an, decalage = divmod(l.date, 12)
        fraction = _partis(2024, an, decalage + 1) - _partis(2023, an, decalage + 1)
        if fraction:
            ajouter(flux, l, l.residents_2024 * l.poids_2024 * l.part * fraction)
    return tuple({cle: somme_ordonnee(n) for cle, n in table.items()} for table in (flux, generation))


def taux(table, version, regime, motif):
    """Pourcentage dans le régime. Aucun taux quand il n'y a pas de départ."""
    total = table.get((version, regime, "ensemble"), 0)
    if total > 0:
        return 100 * table.get((version, regime, motif), 0) / total
    return None


def references_drees():
    """Flux 2024, puis génération 1957. Les motifs sans mesure restent absents."""
    flux, generation = {}, {}
    with DREES.open(encoding="utf-8") as f:
        for l in csv.DictReader(f):
            if l["motif"] not in MOTIFS:
                continue
            cle = l["regime"], l["motif"]
            if l["annee"] == "2024":
                flux[cle] = float(l["part_pct"])
            elif l["generation"] == "1957":
                generation[cle] = float(l["part_pct"])
    with GENERATIONS.open(encoding="utf-8") as f:
        # Fiche 17, graphiques 4 et 5, par génération et régime.
        for l in csv.DictReader(l for l in f if not l.startswith("#")):
            if (l["generation"] == "1957" and l["champ"] in ("decote", "surcote")
                    and l["sexe"] == "ensemble" and l["indicateur"] == "part_pct"):
                generation[l["regime"], l["champ"]] = float(l["valeur"])
    # Pour la CNAV, la table H de l'EACR donne les effectifs entiers
    # correspondant aux taux arrondis de la fiche 17.
    temoin = json.loads((TEMOINS / "drees_eacr_tables_2026.json").read_text(encoding="utf-8"))
    cnav = temoin["conditions_liquidation"]["series"]["0015"]["flux"]["ensemble"]["2024"]
    for motif in ("decote", "surcote"):
        flux[RG, motif] = 100 * cnav[motif] / cnav["ensemble"]
    return flux, generation, cnav["ensemble"]


def _afficher_taux(table, references):
    print("Régime et motif                       Avant %   Après %   DREES %   Écarts avant et après (points)")
    for (regime, motif), cible in sorted(references.items()):
        parts = [taux(table, v, regime, motif) for v in VERSIONS]
        if all(p is None for p in parts):
            continue
        valeurs = [f"{p:9.3f}" if p is not None else "        —" for p in parts]
        ecarts = [f"{p - cible:+9.3f}" if p is not None else "        —" for p in parts]
        print(f"{regime + ' ' + motif:37}", *valeurs, f"{cible:9.3f}", *ecarts)


def afficher(lignes):
    lignes = list(lignes)
    mesures = ages(lignes)
    print("Générations     Âges moyens avant, après, COR (ans)    Écarts avant et après (mois)")
    for debut, fin in ((1971, 1976), (1975, 2000)):
        valeurs = [v for g, v in mesures.items() if debut <= g <= fin and v[2] is not None]
        if valeurs:
            a, b, c = map(mean, zip(*valeurs, strict=True))
            print(f"{debut}–{fin} ({len(valeurs):2}) {a:10.3f} {b:10.3f} {c:10.3f} "
                  f"{12 * (a-c):+12.3f} {12 * (b-c):+10.3f}")
    flux, generation = effectifs(lignes)
    cibles, cohortes, total = references_drees()
    print("Départs 2024 du régime général avant, après (résidents) et DREES (France et étranger)")
    for motif in ("ensemble", *MOTIFS):
        ref = total if motif == "ensemble" else total * cibles[RG, motif] / 100
        print(f"{motif:18}", *(f"{flux.get((v, RG, motif), 0):11.0f}" for v in VERSIONS), f"{ref:11.0f}")
    print("Flux 2024 par régime")
    _afficher_taux(flux, cibles)
    print("Génération 1957, composition de la grille à 65 ans")
    _afficher_taux(generation, cohortes)


def _taux_par_age(donnees, an):
    """Premières ouvertures de l'année pour 100 résidents de chaque âge atteint."""
    from retraite_notionnelle import cout

    grille, _, _, poids, _, _ = donnees
    w = poids(an)
    survies = cout._survies_alignees(grille, w, an)
    parts = defaultdict(float)
    for p in grille:
        for i in range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1):
            # Une option peut ouvrir plusieurs années avant ou après le taux
            # plein. Les deux fractions portent sur les mêmes personnes.
            fraction = p.part_partie(i, an) - p.part_partie(i, an - 1)
            if fraction:
                survie = survies.get((p.code, p.generation, i), 1.0)
                parts[an - p.generation - i] += fraction * w[p.code] * survie
    return {age: 100 * part for age, part in parts.items()}


def ecrire_flux(avant, apres, sortie):
    """Départs annuels à la clôture, avec les poids et la survie de chaque exercice.

    Comparer les 21 âges publiés à la DREES de 2004 à 2024. Dès 2035,
    inclure aussi les autres âges de départ et laisser les références vides.
    """
    from diagnostic_departs import AGES, OBSERVEES, PROJETEES, taux_drees

    drees = taux_drees()
    table = csv.writer(sortie, lineterminator="\n")
    table.writerow(("annee", "departs_avant", "departs_apres", "drees_sur_pyramide",
                    "erreur_taux_avant_pt", "erreur_taux_apres_pt"))
    for an in (*OBSERVEES, *PROJETEES):
        a, b = _taux_par_age(avant, an), _taux_par_age(apres, an)
        ages = AGES if an in OBSERVEES else sorted(a.keys() | b.keys())
        pop = {age: avant[1].effectif(age, an) for age in ages}
        if any(apres[1].effectif(age, an) != pop[age] for age in ages):
            raise ValueError(f"Pyramides différentes en {an}")

        def total(taux):
            return somme_ordonnee(pop[age] * taux.get(age, 0) / 100 for age in ages)

        valeurs = [total(a), total(b)]
        if an in OBSERVEES:
            cible = {age: drees[an, age] for age in ages}
            valeurs.append(total(cible))
            for taux in (a, b):
                valeurs.append(mean(abs(taux.get(age, 0) - cible[age]) for age in ages))
        else:
            valeurs.extend((None, None, None))
        table.writerow((an, *("" if v is None else f"{v:.8f}" for v in valeurs)))
