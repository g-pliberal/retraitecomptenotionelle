"""Contrôler le calage sur les actifs et l'écart de dépense au COR.

    python scripts/verifier_calage_activite.py
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from fractions import Fraction
from math import isclose, isfinite
from pathlib import Path

from marges_activite import ANNEES, SECTEURS, lire_marges
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs" / "mesures" / "197"
SOURCE = RACINE / "catala" / "representativite" / "calage_activite.catala_fr"
AGES = range(22, 63)
DESTINATIONS = (*SECTEURS, "chomage")
TRANSITIONS = ("effectif_initial", "probabilite_initiale", "multiplicateur_colonne",
               "probabilite_finale", "cible_destination")
ENTREES = ("service", "service_2024", "prix", "ancrage_meur", "pib_meur", "ancien_pct_pib", "cor_pct_pib",
           "reversion_fixe_pct_pib", "sans_cible_rci_pct_pib", "sans_groupes_pct_pib",
           "profils_fixes_pct_pib", "chomage_fixe_pct_pib")
RESULTATS = ("modele_pct_pib", "ecart_avant_pt", "ecart_apres_pt", "effet_pt", "effet_reversion_pt",
             "effet_poids_retraites_pt", "effet_retrait_cible_rci_pt", "effet_retrait_groupes_pt",
             "effet_gel_effectifs_pt", "effet_cotisants_pt", "effet_chomage_pt", "effet_activite_pt")


def interpreter(origines, comptes, marges=()):
    entree = json.dumps(dict(marges=marges, origines=origines, comptes=comptes), default=str)
    sortie = subprocess.check_output(
        ["catala", "interpret", "--no-stdlib", "-s", "Activite", "-F", "json", "--input", "-", str(SOURCE)],
        input=entree, text=True)
    return json.loads(sortie)


def prouver():
    """Une destination et le reste de sa ligne suffisent pour la conservation."""
    import z3

    def preuve(nom, hypotheses, conclusions):
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(*hypotheses, z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Échec de la preuve de {nom}")

    e, taux, x, y = z3.Reals("e taux x y")
    actifs = e / (1-taux)
    preuve("la répartition de l'emploi et le taux de chômage des actifs",
           [e > 0, taux >= 0, taux < 1, x >= 0, y >= 0, x+y > 0],
           [e*x/(x+y) + e*y/(x+y) == e, actifs-e == actifs*taux, actifs >= e])

    p, m, reste, n, k = z3.Reals("p m reste n k")
    total = p*m + reste
    q, autres = p*m/total, reste/total
    domaine = [p >= 0, p <= 1, m >= 0, reste >= 0, total > 0, n >= 0]
    preuve("la normalisation de chaque origine", domaine,
           [q >= 0, q <= 1, q + autres == 1, n*q + n*autres == n])
    preuve("la conservation des zéros structurels", domaine,
           [(q == 0) == z3.Or(p == 0, m == 0)])
    preuve("l'invariance à un facteur commun à toutes les destinations",
           [*domaine, k > 0], [p*m*k/(p*m*k + reste*k) == q])

    # Après une première normalisation, un second calage peut se
    # représenter par le produit des multiplicateurs des deux passes.
    a, b = z3.Reals("a b")
    preuve("la composition des corrections multiplicatives",
           [*domaine, a >= 0, b >= 0, p*m*a + reste*b > 0],
           [q*a/(q*a + autres*b) == p*m*a/(p*m*a + reste*b)])

    # Le reliquat libre se partage entre le profil et les autres actifs.
    # Les profils sortis ne changent plus de poids avant la mortalité.
    sortis, libre, profil, autres_actifs = z3.Reals("sortis libre profil autres_actifs")
    masse = profil + autres_actifs
    w = libre * profil / masse
    preuve("le maintien des poids sortis et de la population de la cohorte",
           [sortis >= 0, libre >= 0, sortis + libre == 1, profil >= 0,
            autres_actifs >= 0, masse > 0],
           [w >= 0, w <= libre, sortis + w + libre * autres_actifs / masse == 1])

    # _masses multiplie le coefficient transmis par le poids initial.
    initial, vivants, reste_cohorte = z3.Reals("initial vivants reste_cohorte")
    survie = vivants / (vivants + reste_cohorte) / initial
    preuve("le rétablissement du poids de la cohorte après mortalité",
           [initial > 0, vivants >= 0, reste_cohorte >= 0, vivants + reste_cohorte > 0],
           [initial * survie + reste_cohorte / (vivants + reste_cohorte) == 1])

    brut, minimum, variation, d25 = z3.Reals("brut minimum variation d25")
    ancrage = brut - minimum + (minimum + variation) / d25
    preuve("la substitution du minimum vieillesse en 2025",
           [d25 > 0], [ancrage*d25 == (brut-minimum)*d25 + minimum + variation])

    base, service, s24, prix, pib = z3.Reals("base service s24 prix pib")
    part = 100*base*service/s24*prix/pib
    preuve("la part de PIB indépendamment de l'unité de service",
           [base >= 0, service >= 0, s24 > 0, prix > 0, pib > 0, k > 0],
           [part*pib*s24 == 100*base*service*prix,
            part == 100*base*(k*service)/(k*s24)*prix/pib])
    avant, cor, autre_cor = z3.Reals("avant cor autre_cor")
    gel, fixe, emploi = z3.Reals("gel fixe emploi")
    groupes, brut_sans_groupes = z3.Reals("groupes brut_sans_groupes")
    preuve("la lecture du COR après le calcul de la dépense",
           [s24 > 0, pib > 0],
           [(part-cor) - (avant-cor) == part-avant,
            (gel-avant) + (fixe-gel) + (emploi-fixe) + (part-emploi) == part-avant,
            (groupes-gel) + (brut_sans_groupes-groupes) + (fixe-brut_sans_groupes) == fixe-gel,
            (emploi-fixe) + (part-emploi) == part-fixe,
            (part-autre_cor) - (part-cor) == cor-autre_cor])


def verifier_transitions(effectifs, bases, multiplicateurs, finales, cibles):
    """Refaire les lignes, puis sommer les flux par destination à poids fixes."""
    entrees = []
    m = tuple(Fraction(v) for v in multiplicateurs)
    if not m or len(m) != len(cibles) or min(m) < 0:
        raise ValueError("Multiplicateurs absents, négatifs ou de longueur incorrecte")
    if any(not isfinite(cible) or cible < 0 for cible in cibles):
        raise ValueError("Effectifs cibles hors domaine")
    for n, ligne, finale in zip(effectifs, bases, finales, strict=True):
        if not isfinite(n) or n < 0:
            raise ValueError("Effectif initial hors domaine")
        for parts in (ligne, finale):
            if (len(parts) != len(m) or not all(0 <= p <= 1 for p in parts)
                    or not isclose(somme_ordonnee(parts), 1, abs_tol=1e-12, rel_tol=0)):
                raise ValueError("Loi de transition invalide")
        destinations = [dict(probabilite=Fraction(p), multiplicateur=f)
                        for p, f in zip(ligne, m, strict=True)]
        if not any(d["probabilite"] * d["multiplicateur"] for d in destinations):
            raise ValueError("Ligne sans destination après correction")
        entrees.append(dict(effectif=Fraction(n), destinations=destinations))
    if not entrees:
        raise ValueError("Matrice de transitions vide")
    colonnes = [Fraction(0) for _ in m]
    exportees = colonnes.copy()
    sorties = interpreter(entrees, [])["lignes"]
    for i, (n, ligne, sortie) in enumerate(zip(effectifs, finales, sorties, strict=True)):
        total = Fraction(0)
        for j, (attendu, lu) in enumerate(zip(ligne, sortie["transitions"], strict=True)):
            probabilite, flux = Fraction(lu["probabilite"]), Fraction(lu["effectif"])
            if ((probabilite == 0) != (attendu == 0)
                    or not isclose(probabilite, attendu, abs_tol=1e-12, rel_tol=1e-10)):
                raise AssertionError(f"Probabilité incohérente de {i} à {j}")
            total += flux
            colonnes[j] += flux
            exportees[j] += Fraction(n) * Fraction(attendu)
        if total != Fraction(n):
            raise AssertionError(f"Masse non conservée dans la ligne {i}")
    for origine, masses in (("Catala", colonnes), ("CSV", exportees)):
        for j, (obtenu, cible) in enumerate(zip(masses, cibles, strict=True)):
            if not isclose(obtenu, cible, rel_tol=0, abs_tol=1e-3):
                raise AssertionError(f"Marge {j} incohérente dans {origine}, {float(obtenu)} pour {cible}")
    return len(sorties)


def _lire_csv(chemin, cles, champs, attendus):
    """Les clés de la grille sont uniques et les nombres sont lus sans arrondi."""
    valeurs = {}
    with chemin.open(encoding="utf-8", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        noms = lecteur.fieldnames or []
        if len(set(noms)) != len(noms) or not set(cles + champs).issubset(noms):
            raise ValueError(f"En-tête absent, incomplet ou dupliqué dans {chemin}")
        for ligne in lecteur:
            cle = tuple(ligne[c] for c in cles)
            if None in ligne or None in ligne.values() or cle not in attendus or cle in valeurs:
                raise ValueError(f"Clé inattendue, en double ou ligne mal formée pour {cle}")
            valeurs[cle] = {c: Fraction(ligne[c]) for c in champs}
    if valeurs.keys() != attendus:
        raise ValueError(f"Grille incomplète dans {chemin}, première clé absente {min(attendus - valeurs.keys())}")
    return valeurs


def verifier_marges(marges):
    """Rejouer les cibles en personnes à partir des poids avant normalisation."""
    entrees = []
    for an in ANNEES:
        m = marges[an]
        poids = [Fraction(m.affiliations[s]) for s in SECTEURS]
        if not (m.emploi > 0 and 0 <= m.taux_chomage < 1 and min(poids) >= 0 and max(poids) > 0):
            raise ValueError(f"Marges hors domaine en {an}")
        entrees.append(dict(emploi=Fraction(m.emploi), taux_chomage=Fraction(m.taux_chomage),
                            affiliations=poids))
    populations = interpreter([], [], entrees)["populations"]
    for an, pop in zip(ANNEES, populations, strict=True):
        m = marges[an]
        attendus = (m.actifs, m.chomeurs, *(m.cotisants[s] for s in SECTEURS))
        calculs = (pop["actifs"], pop["chomeurs"], *pop["cotisants"])
        for cible, valeur in zip(attendus, calculs, strict=True):
            if not isclose(cible, Fraction(valeur), rel_tol=0, abs_tol=1e-6):
                raise AssertionError(f"Marges d'activité incohérentes en {an}")


def verifier_fichier_transitions(chemin, marges):
    attendus = {(str(an), str(age), d) for an in ANNEES for age in AGES for d in DESTINATIONS}
    lignes = _lire_csv(chemin, ("annee", "origine", "destination"), TRANSITIONS, attendus)
    nombre = 0
    for an in ANNEES:
        def matrice(champ):
            return [[lignes[str(an), str(age), d][champ] for d in DESTINATIONS] for age in AGES]

        effectifs = matrice("effectif_initial")
        if any(len(set(ligne)) != 1 for ligne in effectifs):
            raise ValueError(f"Effectif initial variable selon la destination en {an}")
        facteurs = matrice("multiplicateur_colonne")
        cibles = matrice("cible_destination")
        if any(l != facteurs[0] for l in facteurs) or any(l != cibles[0] for l in cibles):
            raise ValueError(f"Multiplicateur ou cible variable selon l'origine en {an}")
        marge = marges[an]
        references = [*(marge.cotisants[s] for s in SECTEURS), marge.chomeurs]
        for nom, cible, valeur in zip(DESTINATIONS, cibles[0], references, strict=True):
            if not isclose(cible, valeur, rel_tol=0, abs_tol=1e-3):
                raise ValueError(f"Cible incompatible avec les données d'activité en {an} pour {nom}")
        nombre += verifier_transitions([l[0] for l in effectifs], matrice("probabilite_initiale"),
                                       facteurs[0], matrice("probabilite_finale"), references)
    return nombre


def verifier_comptes(chemin, parametres):
    annees = ANNEES[1:]
    lignes = _lire_csv(chemin, ("annee",), ENTREES + RESULTATS, {(str(an),) for an in annees})
    comptes = [lignes[str(an),] for an in annees]
    if any(c[cle] <= 0 for c in comptes for cle in ENTREES):
        raise ValueError("Entrée de dépense nulle ou négative")

    # L'ancrage conserve la dépense de 2024 hors minimum vieillesse.
    # En 2025, seule la variation mesurée des prestations du FSV s'ajoute au minimum.
    cor = ComptesRetraite(parametres.racine_donnees)
    macro = SimulateurDeDonnees(parametres).macro
    fichier = parametres.racine_donnees / "derive/agregats.json"
    publie = json.loads(fichier.read_text(encoding="utf-8"))["cout"]["avenir"]
    pib = {l["annee"]: l["pib"] for l in publie["annees"]}
    minimum = DepensesRetraite(parametres.racine_donnees).prestation("minimum_vieillesse", 2024)
    variation = cor.transfert("fsv_prestations", 2025) - cor.transfert("fsv_prestations", 2024)
    service_2024 = comptes[0]["service_2024"]
    d25 = comptes[0]["service"] / service_2024 * macro.coefficient_prix(2024, 2025)
    ancrage = cor.depense(2024)*pib[2024] - minimum + (minimum + variation) / d25
    for an, compte in zip(annees, comptes, strict=True):
        reperes = dict(pib_meur=pib[an], prix=macro.coefficient_prix(2024, an), ancrage_meur=ancrage,
                       ancien_pct_pib=100*publie["parts_pib_champ_cor"][str(an)], cor_pct_pib=100*cor.depense(an))
        if compte["service_2024"] != service_2024:
            raise ValueError(f"Masse de départ différente en {an}")
        for cle, valeur in reperes.items():
            if not isclose(compte[cle], valeur, rel_tol=1e-12, abs_tol=1e-9):
                raise ValueError(f"Référence incohérente en {an} pour {cle}")
    entrees = [{cle: c[cle] for cle in ENTREES} for c in comptes]
    sorties = interpreter([], entrees)["comparaisons"]
    for an, compte, sortie in zip(annees, comptes, sorties, strict=True):
        for cle in RESULTATS:
            if not isclose(Fraction(sortie[cle]), compte[cle], rel_tol=0, abs_tol=1e-9):
                raise AssertionError(f"Projection incohérente en {an} pour {cle}")
    return len(sorties)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transitions", type=Path, default=NOTE / "2026-12-30-transitions-activite.csv")
    parser.add_argument("--comptes", type=Path, default=NOTE / "2026-12-30-calage-activite.csv")
    args = parser.parse_args()
    prouver()
    print("Z3 a vérifié dix propriétés de calage et de dépense.")
    parametres = Parametres()
    marges = lire_marges(parametres.racine_donnees)
    verifier_marges(marges)
    print(f"Catala a vérifié {len(marges)*len(DESTINATIONS)} cibles de cotisants et de chômeurs.")
    n = verifier_fichier_transitions(args.transitions, marges)
    print(f"Catala a vérifié {n * len(DESTINATIONS)} transitions sur {n} lignes annuelles.")
    k = verifier_comptes(args.comptes, parametres)
    print(f"Catala a vérifié {k} projections et leurs écarts au COR.")


if __name__ == "__main__":
    main()
