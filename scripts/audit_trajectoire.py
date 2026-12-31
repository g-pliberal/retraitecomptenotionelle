"""Sensibilités de la projection nationale aux dates de liquidation.

    python scripts/audit_trajectoire.py
    python scripts/audit_trajectoire.py --csv
    python scripts/audit_trajectoire.py --chronos 3 --processus 3 --csv

Les trois essais modifient une hypothèse à la fois. Aucun coefficient
du modèle logit de la DREES n'est estimé sur les projections du COR.
"""
from __future__ import annotations

import argparse
import csv
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from math import isclose
from statistics import mean, median

import diagnostic_comportements as dc
import references_comportements as ref
from diagnostic_departs import AGES, OBSERVEES, taux_drees
from retraite_notionnelle import comportements as c, cout, memoire, pont
from retraite_notionnelle.castypes import GRILLE_DU_COUT, primes_projetees_en_donnees
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

CAS = {cas.code: cas for cas in GRILLE_DU_COUT}
MODES = ("reference", "public", "sexe", "trimestres")
DECALAGES = range(-cout._DEMI_TRANCHE, cout._DEMI_TRANCHE + 1)


def parts_immediates(racine):
    """EIR 2020, génération 1953. Part à l'ouverture parmi les décotes."""
    valeurs = {(l["sexe"], l["colonne"], l["indicateur"]): float(l["valeur"])
               for l in c._lire(racine, "departs_generations.csv")
               if l["generation"] == "1953" and l["tableau"] == "position"}
    parts = {}
    for sexe in ("H", "F", "ensemble"):
        a, b = (valeurs[sexe, col, "part"] * valeurs[sexe, col, "condition_decote"]
                for col in ("age_legal", "entre"))
        parts[sexe] = a / (a + b)
    return parts


def reference():
    s, grille, pop = dc._donnees()[:3]
    poids = cout._ponderation(s, "effectifs", GRILLE_DU_COUT,
                              tetes=cout._tetes_par_poids(grille, pop))
    return c.grille(s, grille, poids)


def _liquider(demandes):
    s = SimulateurDeDonnees(Parametres()).pour_la_projection()
    lus, refus = pont.carrieres_de_la_grille(demandes, s.parametres, primes_projetees_en_donnees(s))
    if refus:
        raise ValueError(f"Liquidation intermédiaire refusée {next(iter(refus.items()))}")
    return lus


def trimestres(grille, dossiers, processus=1):
    """Droits réels de chaque trimestre intermédiaire admissible avec décote.

    Le pont calcule les droits à la date demandée pour une naissance en
    janvier. Il peut aussi constater une limite d'âge ou un taux non minoré.
    Ne jamais reporter la pension du milieu sur une autre date.
    """
    s = dc._donnees()[0].pour_la_projection()
    demandes, dates = [], []
    for p in grille:
        for i in DECALAGES:
            decotes = [d for d in p.options(i) if d.motif == "decote"]
            if not decotes:
                continue
            g = p.generation + i
            plein = dossiers[p.code, g, "plein"]
            ouverture = min(d.date for d in decotes)
            cas = CAS[p.code].pour_le_portage(s, g)
            for date in range(ouverture + 3, plein.date, 3):
                demandes.append(dict(cas, cle=str(len(demandes)),
                                     regle=dict(cas["regle"], regle_liquidation="ouverture"),
                                     attente={"apres_le_taux_plein": (date - ouverture) / 12},
                                     rendre="droits", horizon=cout.HORIZON + 20))
                dates.append((p.code, g, date))
    print(f"{len(demandes)} demandes de liquidation intermédiaire", file=sys.stderr)
    if processus == 1:
        lus = _liquider(demandes)
    else:
        with ProcessPoolExecutor(processus, mp_context=multiprocessing.get_context("spawn")) as pool:
            lots = (demandes[i::processus] for i in range(min(processus, len(demandes))))
            lus = {cle: d for lot in pool.map(_liquider, lots) for cle, d in lot.items()}
    options = {}
    for j, (code, g, date) in enumerate(dates):
        v = lus[str(j)]
        droits = tuple(cout.DroitLiquide(*x) for x in v["droits"])
        d = c.Depart(v["annee"], v["mois"], droits, v["trimestres_valides"], *v["conditions"])
        if d.date != date or not droits:
            raise ValueError(f"Date de départ ou pension incohérente pour {code}, {g}, {date}")
        if (d.motif != "non_ouverte" and not d.majoration
                and d.taux < dossiers[code, g, "plein"].taux - 1e-9
                and min((r.annee, r.mois) for r in droits) == (d.annee, d.mois)):
            options.setdefault((code, g), []).append(replace(d, motif="decote"))
    return options


def transformer(options, mode, cas, plein, immediat, autres=()):
    """Respecter les montants à leur date et les poids individuels."""
    if mode not in MODES:
        raise ValueError(mode)
    if mode == "reference" or not options:
        return options
    if mode == "public":
        if c.regime_principal(cas) not in (c.ETAT, c.TERRITORIALE):
            return options
        # Préserver les variantes de début de carrière long et ne regrouper
        # au taux plein que les personnes de la carrière de référence.
        longues = tuple(d for d in options if d.motif == "carriere_longue")
        if len(longues) == len(options):
            return options
        reste = somme_ordonnee(d.part for d in options if d.motif != "carriere_longue")
        return (replace(plein, part=reste), *longues)
    decotes = sorted((d for d in options if d.motif == "decote"), key=lambda d: d.date)
    if not decotes:
        return options
    suite = decotes[1:] if mode == "sexe" else autres
    if not suite:
        return options
    if any(not (decotes[0].date < d.date < plein.date and d.taux < plein.taux
                and not d.majoration and d.motif == "decote") for d in suite):
        raise ValueError("Décote intermédiaire non admissible")
    total = somme_ordonnee(d.part for d in decotes)
    f = immediat[cas.sexe if mode == "sexe" else "ensemble"]
    return (*(d for d in options if d.motif != "decote"),
            replace(decotes[0], part=f * total),
            *(replace(d, part=(1 - f) * total / len(suite)) for d in suite))


def variante(grille, mode, dossiers, immediat, autres):
    if mode == "reference":
        return grille
    sortie = []
    for p in grille:
        if not p.choix:
            sortie.append(p)
            continue
        calendrier = []
        for i in DECALAGES:
            g = p.generation + i
            choix = p.options(i)
            options = transformer(choix, mode, CAS[p.code], dossiers.get((p.code, g, "plein")),
                                  immediat, autres.get((p.code, g), ()))
            if choix and (not isclose(somme_ordonnee(d.part for d in options), 1, rel_tol=1e-12)
                          or any(not 0 < d.part <= 1 for d in options)):
                raise ValueError(f"Part de cohorte invalide {p.code}, {g}")
            calendrier.append(options)
        sortie.append(replace(p, choix=tuple(calendrier)))
    return sortie


def bilan(mode, calcul):
    grille, pop, _, _, _, parts = calcul
    lignes = list(dc.lignes_grille("apres", calcul))
    flux, _ = ref.effectifs(lignes)
    ages = ref.ages_cor([ref._Age(l.generation, l.date - 12 * l.generation, l.part * l.poids_65)
                         for l in lignes])
    drees = taux_drees()
    erreurs, volumes = [], []
    for an in OBSERVEES:
        taux = ref._taux_par_age(calcul, an)
        residus = {age: taux.get(age, 0) - drees[an, age] for age in AGES}
        erreurs.extend(map(abs, residus.values()))
        volumes.append(abs(somme_ordonnee(pop.effectif(a, an) * v / 100 for a, v in residus.items())))
    taux = ref._taux_par_age(calcul, 2038)
    departs = somme_ordonnee(pop.effectif(a, 2038) * v / 100 for a, v in taux.items())
    cor = dc._donnees()[4]
    ecarts = {an: 100 * (part - cor.depense(an)) for an, part in parts.items()}
    if set(ecarts) != set(range(2025, 2071)):
        raise ValueError("Années manquantes")
    nombre = len([d for p in grille for choix in p.choix for d in choix])
    print(f"{mode}  branches explicites {nombre}  MAE {mean(map(abs, ecarts.values())):.8f}  "
          f"signé {mean(ecarts.values()):+.8f}  maximum {max(ecarts, key=lambda a: abs(ecarts[a]))}  "
          f"2038 {ecarts[2038]:+.8f}  2070 {ecarts[2070]:+.8f}", file=sys.stderr)
    print(f"  MAE DREES taux {mean(erreurs):.6f}  effectifs {mean(volumes):.2f}  départs 2038 {departs:.1f}"
          f"  1971-1976 {mean(12 * (ages[g][0] - ages[g][1]) for g in range(1971, 1977)):+.4f} mois",
          file=sys.stderr)
    for r in c.REGIMES:
        val = [ref.taux(flux, "apres", r, m) for m in ref.MOTIFS]
        print(f"  {r} 2024 longues, décote et surcote", *(round(v, 4) for v in val), file=sys.stderr)
    return ecarts


def ecrire_ecarts(sortie, ecarts, cor):
    table = csv.writer(sortie, lineterminator="\n")
    table.writerow(("annee", "cor_pct_pib", "modele_pct_pib", *(f"ecart_{m}_pt" for m in MODES),
                    *(f"effet_{m}_pt" for m in MODES[1:])))
    for an in range(2025, 2071):
        ecart = ecarts["reference"][an]
        cible = 100 * cor.depense(an)
        valeurs = [cible, cible + ecart, *(ecarts[m][an] for m in MODES),
                   *(ecarts[m][an] - ecart for m in MODES[1:])]
        table.writerow([an, *(f"{v:.9f}" for v in valeurs)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true")
    parser.add_argument("--processus", type=int, default=1)
    parser.add_argument("--chronos", type=int, default=1)
    args = parser.parse_args()
    if args.processus < 1:
        parser.error("Au moins un processus")
    if args.chronos < 1:
        parser.error("Au moins une répétition")
    s, brut, _, _, cor, _ = dc._donnees()
    grille = reference()
    dossiers = c.dossiers(s, brut)
    immediat = parts_immediates(s.parametres.racine_donnees)
    publie = memoire.cout(comparaison=True).avenir
    print("Parts de départ immédiat", immediat, file=sys.stderr)
    print("Temps du calcul des seules pensions supplémentaires, hors calage", file=sys.stderr)
    debut = time.perf_counter()
    autres = trimestres(grille, dossiers, args.processus)
    print(f"{time.perf_counter()-debut:.3f} s pour {len(autres)} profils-générations et "
          f"{somme_ordonnee(len(v) for v in autres.values())} dates retenues", file=sys.stderr)
    ecarts, temps = {}, {m: [] for m in MODES}
    for tour in range(args.chronos):
        for mode in MODES if tour % 2 == 0 else reversed(MODES):
            debut = time.perf_counter()
            options = variante(grille, mode, dossiers, immediat, autres)
            calcul = dc.recalculer(options)
            temps[mode].append(time.perf_counter() - debut)
            if mode == "reference" and calcul[4].service != publie.service:
                raise AssertionError("La référence ne retrouve pas les comptes publiés")
            if not tour:
                ecarts[mode] = bilan(mode, calcul)
            elif any(not isclose(100 * (p - cor.depense(an)), ecarts[mode][an], abs_tol=1e-10)
                     for an, p in calcul[5].items()):
                raise AssertionError("Le résultat varie entre deux mesures")
            print(f"{mode} tour {tour + 1} {temps[mode][-1]:.3f} s", file=sys.stderr)
    print("Secondes médianes de recalage et de projection, droits déjà calculés", file=sys.stderr)
    for m in MODES:
        print(f"  {m} {median(temps[m]):.3f}", file=sys.stderr)
    if args.csv:
        ecrire_ecarts(sys.stdout, ecarts, cor)


if __name__ == "__main__":
    main()
