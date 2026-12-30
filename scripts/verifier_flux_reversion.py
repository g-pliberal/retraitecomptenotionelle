"""Contrôler les stocks et les flux de réversion par âge, régime et année.

    python scripts/verifier_flux_reversion.py

Le total des personnes est contrôlé séparément des affiliations. Les
seules quantités à additionner sur les caisses sont les masses en euros.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from fractions import Fraction
from math import isclose
from pathlib import Path

import verifier_reversion_autonome as autonome
import verifier_reversion_differee as differee
from extraire_reversion_drees import lire_drees
from extraire_stocks_reversion import CAISSES
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.somme import somme_ordonnee
from verifier_calage_activite import _lire_csv
from verifier_reversion_autonome import ANNEES

SOURCE = autonome.SOURCE.with_name("flux_reversion.catala_fr")
FLUX = autonome.NOTE / "2026-12-30-flux-reversion.csv"
COMPTES = autonome.NOTE / "2026-12-30-reversion-regimes.csv"
PYRAMIDE = autonome.NOTE / "2026-12-30-controle-ages-reversion.csv"
RETRO = autonome.NOTE / "2026-12-30-controle-flux-reversion.csv"
TOUS = "tous_regimes"
AGES = (0, 50, 55, 60, 65, 70, 75, 80, 85, 90)
POSTES = (*CAISSES.values(), TOUS)
EFFECTIFS = ("stock_debut", "sorties", "age_entrant", "age_sortant", "entrees", "stock_fin")
MASSES = ("masse_debut_meur", "masse_sorties_meur", "masse_age_entrant_meur",
          "masse_age_sortant_meur", "masse_entrees_meur", "masse_fin_meur")
BILAN = ("stock_debut", "survivants", "entrees", "stock_fin", "masse_debut_meur",
         "masse_survivante_meur", "masse_entrees_meur", "masse_fin_meur", "reversion_meur")


def interpreter(postes):
    """Catala reçoit les seuls stocks initiaux et mouvements, en rationnels."""
    donnees = [{"ages": [{k: ligne[k] for k in EFFECTIFS[:-1] + MASSES[:-1]} for ligne in tranches]}
               for tranches in postes]
    sortie = subprocess.check_output(
        ["catala", "interpret", "--no-stdlib", "-s", "FluxReversion", "-F", "json", "--input", "-", str(SOURCE)],
        input=json.dumps({"postes": donnees}, default=str), text=True)
    return json.loads(sortie)


def prouver():
    """Établir les lois de passage communes aux personnes et aux euros."""
    import z3

    def preuve(nom, hypotheses, conclusions):
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(*hypotheses, z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Échec de la preuve de {nom}")

    n, d, x, y, e = z3.Reals("n d x y e")
    domaine = [d >= 0, x >= 0, y >= 0, e >= 0, d+y <= n]
    fin = n-d+x-y+e
    preuve("le vieillissement des seuls survivants", domaine,
           [n-d >= y, fin >= x+e, fin-n == e-d+x-y])

    n2, d2, e2 = z3.Reals("n2 d2 e2")
    preuve("l'annulation de chaque passage entre tranches voisines",
           [*domaine, x == 0, n2 >= d2, d2 >= 0, e2 >= 0],
           [fin + (n2-d2+y+e2) == n+n2-d-d2+e+e2])
    preuve("le report d'une clôture sur l'exercice suivant",
           [*domaine, x == 0, y == 0, d2 >= 0, d2 <= fin, e2 >= 0],
           [(fin-d2+e2)-n == (e+e2)-(d+d2)])

    a, b, commun = z3.Reals("a b commun")
    personnes = a+b-commun
    preuve("la réunion des bénéficiaires sans double compte",
           [a >= commun, b >= commun, commun >= 0],
           [personnes >= a, personnes >= b, personnes <= a+b, a+b-personnes == commun])

    total, u, v = z3.Reals("total u v")
    preuve("la normalisation des montants initiaux",
           [total > 0, u >= 0, v >= 0, u+v > 0],
           [total*u/(u+v) + total*v/(u+v) == total,
            total*u/(u+v)*v == total*v/(u+v)*u])
    z, w = z3.Reals("z w")
    preuve("l'additivité des droits à la clôture",
           [*domaine, d2 >= 0, z >= 0, w >= 0, e2 >= 0, d2+w <= n2],
           [fin + (n2-d2+z-w+e2) == (n+n2)-(d+d2)+(x+z)-(y+w)+(e+e2)])
    preuve("l'additivité du service moyen des deux clôtures",
           [u >= 0, v >= 0, z >= 0, w >= 0],
           [(u+v)/2 + (z+w)/2 == ((u+z)+(v+w))/2])
    preuve("l'absence de double déduction des décès dans le service annuel",
           [*domaine, x == 0, y == 0], [(n+fin)/2 == n-d/2+e/2])

    # Le stock précoce est prélevé sur la marge de la caisse. Une seconde
    # décomposition analogue distingue les bénéficiaires récents des anciens.
    p, q, t = z3.Reals("p q t")
    residu = (p-t*q)/(1-t)
    preuve("la conservation de chaque marge après ventilation",
           [p >= 0, p <= 1, q >= 0, q <= 1, t >= 0, t < 1, t*q <= p, p-t*q <= 1-t],
           [residu >= 0, residu <= 1, t*q+(1-t)*residu == p])
    r1, r2 = z3.Reals("r1 r2")
    preuve("la recomposition des deux âges selon la fraction de droits récents",
           [u >= 0, v >= 0, u+v == 1, t == u*r1+v*r2],
           [u*(r1*p+(1-r1)*q)+v*(r2*p+(1-r2)*q) == t*p+(1-t)*q])
    preuve("la non-identification des deux flux par la seule variation du stock",
           [n >= d, d >= 0, e >= 0, z > 0, d+z <= n],
           [n-(d+z)+(e+z) == n-d+e, e+z != e, d+z != d])


def _egaux(x, y):
    return isclose(x, y, rel_tol=1e-12, abs_tol=1e-8)


def _verifier(cle, ligne, reperes):
    for champ, attendu in reperes.items():
        if not _egaux(ligne[champ], Fraction(attendu)):
            raise AssertionError(f"{champ} incohérent pour {cle}, obtenu {ligne[champ]}, attendu {attendu}")


def _ancrage(racine):
    """Ne pas ajouter les caisses absentes du tableau des stocks ni les coordinations."""
    dossier = racine / "reference"
    stock = {}
    with (dossier / "regimes/stocks_reversion.csv").open(encoding="utf-8") as flux:
        for l in csv.DictReader(x for x in flux if not x.startswith("#")):
            c = l["caisse"]
            if c in stock or c not in CAISSES.values():
                raise ValueError(f"Caisse inconnue ou dupliquée dans les stocks de 2024, {c}")
            stock[c] = int(l["ensemble"])
    stock[TOUS] = lire_drees(dossier / "macro/reversion_drees.csv").stock[2024]
    masses = {}
    with (dossier / "macro/droits_derives.csv").open(encoding="utf-8") as flux:
        for l in csv.DictReader(x for x in flux if not x.startswith("#")):
            c = l["caisse"]
            if l["annee"] == "2024" and c in POSTES:
                if c in masses:
                    raise ValueError(f"Masse de 2024 dupliquée pour {c}")
                masses[c] = Fraction(l["masse_meur"])
    if (stock.keys() != set(POSTES) or masses.keys() != set(POSTES)
            or min(stock.values()) <= 0 or min(masses.values()) <= 0):
        raise ValueError("Ancrages des régimes incomplets ou non positifs en 2024")
    facteur = masses[TOUS] / somme_ordonnee(masses[c] for c in CAISSES.values())
    return {c: dict(stock_debut=stock[c], masse_debut_meur=masses[c] * (1 if c == TOUS else facteur))
            for c in POSTES}


def _verifier_tranches(cle, tranches, precedentes):
    """Les entrées en âge sont les sorties de la tranche juste inférieure."""
    for i, (age, l) in enumerate(zip(AGES, tranches, strict=True)):
        cellule = (*cle, age)
        if min(l[k] for k in EFFECTIFS + MASSES) < 0:
            raise ValueError(f"Stock ou flux négatif pour {cellule}")
        for debut, sorties, arrive, quitte, entrees, fin in (EFFECTIFS, MASSES):
            if precedentes is not None:
                _verifier(cellule, l, {debut: precedentes[i][fin]})
            _verifier(cellule, l, {arrive: tranches[i-1][quitte] if i else 0})
            if age == AGES[-1]:
                _verifier(cellule, l, {quitte: 0})
            preleves = l[sorties] + l[quitte]
            if preleves > l[debut] and not _egaux(preleves, l[debut]):
                raise ValueError(f"Départs et décès supérieurs au stock {debut} pour {cellule}")
            _verifier(cellule, l, {fin: l[debut] - preleves + l[arrive] + l[entrees]})


def _verifier_union(cle, toutes, caisses):
    """Le dernier poste dénombre des personnes, chaque caisse ses propres affiliés."""
    for k in EFFECTIFS:
        valeurs = [c[k] for c in caisses]
        minimum, maximum = max(valeurs), somme_ordonnee(valeurs)
        n = toutes[k]
        if ((n < minimum and not _egaux(n, minimum)) or (n > maximum and not _egaux(n, maximum))):
            raise AssertionError(f"{k} hors des bornes d'affiliation pour {cle}")
    _verifier(cle, toutes, {k: somme_ordonnee(c[k] for c in caisses) for k in MASSES})


def _bilan(tranches):
    """Retrouver les survivants à partir des clôtures, sans emprunter les sorties."""
    totaux = {k: somme_ordonnee(l[k] for l in tranches) for k in
              ("stock_debut", "stock_fin", "entrees", "masse_debut_meur", "masse_fin_meur", "masse_entrees_meur")}
    return dict(**totaux, survivants=totaux["stock_fin"]-totaux["entrees"],
                masse_survivante_meur=totaux["masse_fin_meur"]-totaux["masse_entrees_meur"],
                reversion_meur=(totaux["masse_debut_meur"]+totaux["masse_fin_meur"])/2)


def _rejouer(lot):
    """Contrôler les clôtures et les bilans de tous les postes du lot."""
    calculs = interpreter(lot.values())
    for (cle, tranches), clotures, bilan in zip(
            lot.items(), calculs["clotures"], calculs["bilans"], strict=True):
        for age, l, fin in zip(AGES, tranches, clotures, strict=True):
            _verifier((*cle, age), l, fin)
        _verifier(cle, _bilan(tranches), bilan)


def verifier_flux(chemin=FLUX, comptes=COMPTES, *, catala=True):
    cles = {(str(an), c, str(a)) for an in ANNEES for c in POSTES for a in AGES}
    lignes = _lire_csv(chemin, ("annee", "caisse", "age_min"), EFFECTIFS + MASSES, cles)
    annuels = _lire_csv(comptes, ("annee",), BILAN, {(str(an),) for an in ANNEES})
    observations = _ancrage(Parametres().racine_donnees)
    precedent, lot = {}, {}
    for an in ANNEES:
        postes = {c: [lignes[str(an), c, str(a)] for a in AGES] for c in POSTES}
        for c, tranches in postes.items():
            _verifier_tranches((an, c), tranches, precedent.get(c))
            if an == ANNEES[0]:
                _verifier((an, c), _bilan(tranches), observations[c])
            lot[an, c] = tranches
        for i, age in enumerate(AGES):
            _verifier_union((an, age), postes[TOUS][i], [postes[c][i] for c in CAISSES.values()])
        _verifier(an, _bilan(postes[TOUS]), annuels[str(an),])
        if len(lot) == 5*len(POSTES) or an == ANNEES[-1]:
            if catala:
                _rejouer(lot)
            lot.clear()
        precedent = postes
    return len(lignes)


def verifier_retrospective(pyramide=PYRAMIDE, retro=RETRO, *, catala=True):
    """Retrouver les flux simulés par âge et les sorties nationales de référence."""
    annees = range(2021, 2025)
    donnees = Parametres().racine_donnees / "reference/macro/reversion_drees.csv"
    drees = lire_drees(donnees)
    cles = {(str(an), str(a)) for an in annees for a in AGES}
    lignes = _lire_csv(pyramide, ("annee", "age_min"), EFFECTIFS + MASSES, cles)
    champs = ("entrees_drees", "sorties_drees", "stock_drees",
              "entrees_apres", "sorties_apres", "stock_apres")
    controles = _lire_csv(retro, ("annee",), champs, {(str(an),) for an in annees})
    lot, precedent = {}, None
    for an in annees:
        tranches = [lignes[str(an), str(a)] for a in AGES]
        _verifier_tranches((an, TOUS), tranches, precedent)
        b = _bilan(tranches)
        if precedent is None:
            _verifier(an, b, {"stock_debut": drees.stock[2020]})
        _verifier(an, controles[str(an),], dict(
            entrees_drees=drees.entrees[an], stock_drees=drees.stock[an],
            sorties_drees=drees.stock[an-1]+drees.entrees[an]-drees.stock[an],
            entrees_apres=b["entrees"], sorties_apres=b["stock_debut"]-b["survivants"],
            stock_apres=b["stock_fin"]))
        lot[an, TOUS] = precedent = tranches
    if catala:
        _rejouer(lot)
    return len(lignes)


def verifier_comptes(chemin=COMPTES, temoin=differee.COMPTES):
    """Le témoin est le calcul différé, lui-même contrôlé face au calcul immédiat."""
    differee.verifier_comptes(temoin)
    autonome.verifier_comptes(chemin, temoin, temoin_autonome=True)
    cles = {(str(an),) for an in ANNEES}
    champs = differee.FLUX + differee.BILAN + differee.PROJECTION + differee.COMPARAISON
    lignes = _lire_csv(chemin, ("annee",), champs, cles)
    anciens = _lire_csv(temoin, ("annee",), ("ancrage_meur", "part_reversion"), cles)
    flux, comptes = [], []
    precedent = None
    for an in ANNEES:
        l, ancien = lignes[str(an),], anciens[str(an),]
        differee._verifier_attente(an, l, precedent)
        precedent = l["attente_fin"]
        flux.append({k: l[k] for k in differee.FLUX})
        comptes.append(dict(ancrage_precedent_meur=ancien["ancrage_meur"],
                            part_precedente=ancien["part_reversion"],
                            **{k: l[k] for k in differee.PROJECTION}))
    calcul = differee.interpreter(flux=flux, comptes=comptes)
    for an, bilan, comparaison in zip(ANNEES, calcul["bilans"], calcul["comparaisons"], strict=True):
        _verifier(an, lignes[str(an),], {**bilan, **comparaison})
    return len(comptes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flux", type=Path, default=FLUX)
    parser.add_argument("--comptes", type=Path, default=COMPTES)
    parser.add_argument("--temoin", type=Path, default=differee.COMPTES)
    args = parser.parse_args()
    autonome.prouver()
    differee.prouver()
    prouver()
    print("Z3 a vérifié les 21 propriétés antérieures et onze propriétés de flux.")
    print(f"Catala a vérifié {verifier_retrospective()} cellules sur 2021–2024.")
    n = verifier_flux(args.flux, args.comptes)
    print(f"Catala a vérifié {n} cellules et {n//len(AGES)} bilans annuels.")
    k = verifier_comptes(args.comptes, args.temoin)
    print(f"Catala a vérifié les {k} comptes de dépenses et les écarts au COR.")


if __name__ == "__main__":
    main()
