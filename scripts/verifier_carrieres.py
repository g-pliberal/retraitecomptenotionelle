"""Vérifier la correction de la masse de pensions par durée de carrière.

    python scripts/verifier_carrieres.py

Catala ne reçoit que les poids et trimestres validés par profil, la durée
requise et la cible du COR. Z3 contrôle le choix du dénominateur et les
propriétés de la moyenne corrigée pour des poids positifs quelconques.
"""
from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from fractions import Fraction
from math import isclose, isfinite
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "representativite" / "carrieres.catala_fr"


def _cohorte(generation, lignes) -> dict:
    reference = lignes[0]
    if not isfinite(reference.cible) or reference.cible <= 0 or reference.requis <= 0:
        raise ValueError(f"Génération {generation} sans durée de référence positive")
    profils = {}
    for l in lignes:
        if l.profil in profils:
            raise AssertionError(f"Génération {generation}, profil {l.profil} en double")
        if (l.requis, l.cible) != (reference.requis, reference.cible):
            raise AssertionError(f"Génération {generation}, durées de référence différentes")
        if not isfinite(l.poids) or l.poids <= 0 or l.valides < 0:
            raise ValueError(f"Génération {generation}, poids ou durée invalide pour {l.profil}")
        profils[l.profil] = dict(poids=str(Fraction(l.poids)), valides=l.valides)
    if not any(l.valides > 0 for l in lignes):
        raise ValueError(f"Génération {generation} sans trimestre validé")
    return dict(generation=generation, requis=reference.requis,
                cible=str(Fraction(reference.cible)), profils=list(profils.values()))


def verifier_catala(lignes) -> None:
    """Comparer chaque profil à la moyenne et aux facteurs de sa génération."""
    groupes = defaultdict(list)
    for ligne in lignes:
        groupes[ligne.generation].append(ligne)
    if not groupes:
        raise ValueError("Aucune carrière à vérifier")
    entrees = [_cohorte(g, groupe) for g, groupe in groupes.items()]
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Carrieres", "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(dict(cohortes=entrees)), text=True))
    for (generation, groupe), controle in zip(groupes.items(), sortie["controles"], strict=True):
        if (int(controle["generation"]) != generation
                or Fraction(controle["reconstituee"]) != Fraction(groupe[0].cible)):
            raise AssertionError(f"Génération {generation}, Catala ne retrouve pas la cible")
        for nom in ("moyenne", "ancien", "corrige"):
            attendu = Fraction(controle[nom])
            for l in groupe:
                mesure = getattr(l, nom)
                if not isclose(mesure, attendu, rel_tol=1e-12):
                    raise AssertionError(f"Génération {generation}, {l.profil}, {nom} "
                                         f"du diagnostic {mesure}, Catala {float(attendu)}")


def prouver_carrieres() -> None:
    """Prouver les identités sur les durées, sans hypothèse sur les pensions."""
    import z3

    # Pour toute grille, seuls deux totaux interviennent. Un autre facteur
    # qui retrouve la cible doit être égal au facteur retenu.
    poids, total, cible, requis = z3.Reals("poids total cible requis")
    autre, echelle = z3.Reals("autre echelle")
    facteur = cible * poids / total
    ancien = cible / requis
    moyenne = total / poids
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(poids > 0, total > 0, cible > 0, requis > 0, echelle > 0)
    solveur.add(z3.Or(
        facteur <= 0, facteur * moyenne != cible,
        z3.And(autre * moyenne == cible, autre != facteur),
        cible * (echelle * poids) / (echelle * total) != facteur,
        (facteur > ancien) != (moyenne < requis),
        (facteur == ancien) != (moyenne == requis),
        (facteur < ancien) != (moyenne > requis)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas l'unicité, le signe ou l'invariance aux poids")

    # Deux groupes de poids quelconques, l'un avec des interruptions
    # partiellement couvertes et l'autre avec des majorations au-delà du requis.
    a, b = z3.Reals("a b")
    interruption, assimiles, majoration = z3.Reals("interruption assimiles majoration")
    courte = requis - interruption + assimiles
    longue = requis + majoration
    valides = a * courte + b * longue
    commun = cible * (a + b) / valides
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(a > 0, b > 0, requis > 0, cible > 0)
    solveur.add(assimiles >= 0, interruption >= assimiles, interruption <= requis, majoration >= 0)
    solveur.add(z3.Or(
        valides <= 0,
        (a * (courte * commun) + b * (longue * commun)) / (a + b) != cible,
        (commun == ancien) != (a * (interruption - assimiles) == b * majoration)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la compensation des interruptions et majorations")

    # Substituer des périodes assimilées à des trimestres cotisés à durée
    # validée égale laisse le facteur intact. Retirer une deuxième fois les
    # trimestres non cotisés abaisserait la moyenne sous la cible.
    cotises, autres, transfert = z3.Reals("cotises autres transfert")
    duree = cotises + autres
    corrige = cible / duree
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(cible > 0, cotises >= 0, autres >= 0, duree > 0)
    solveur.add(transfert >= 0, transfert <= cotises)
    solveur.add(z3.Or(
        cible / ((cotises - transfert) + (autres + transfert)) != corrige,
        (corrige * cotises < cible) != (autres > 0),
        z3.And(autres > 0, cotises > 0, cible / cotises <= corrige)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la prise en compte unique des périodes validées")


def verifier_liquidations(lignes) -> None:
    """Comparer le lot du calcul de coût aux liquidations individuelles."""
    from retraite_notionnelle import cout, pont
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.config import Parametres
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    s = SimulateurDeDonnees(Parametres()).pour_la_projection()
    profils = {p.code: p for p in GRILLE_DU_COUT}
    attendus = {f"{l.profil}|{l.generation}": l for l in lignes}
    if len(attendus) != len(profils) * len({l.generation for l in lignes}):
        raise AssertionError("Grille de carrières incomplète")
    cas = [dict(cle=cle, lire="liquidation", **profils[l.profil].pour_le_portage(s, l.generation))
           for cle, l in attendus.items()]
    lus, refus = pont.departs_des_cas(
        cas, s.parametres, cout.primes_projetees_en_donnees(s),
        pont.paquet_des_donnees(s.parametres.racine_donnees))
    if refus or lus.keys() != attendus.keys():
        raise AssertionError(f"Départs individuels manquants ou refusés {refus}")
    for cle, l in attendus.items():
        depart = lus[cle]["depart"]
        if depart is None or depart["trimestres_valides"] != l.valides:
            raise AssertionError(f"{cle} : durée de la grille différente de la liquidation")
        if depart["annee"] > l.generation + 67:
            raise AssertionError(f"{cle} : départ postérieur à l'âge de comparaison")


def main() -> None:
    from diagnostic_carrieres import calculer_lignes

    prouver_carrieres()
    lignes = list(calculer_lignes())
    generations = {l.generation for l in lignes}
    if generations != set(range(1940, 2001)):
        raise AssertionError("La grille doit couvrir les générations 1940 à 2000")
    verifier_liquidations(lignes)
    print(f"Les {len(lignes)} durées concordent avec les liquidations individuelles.")
    verifier_catala(lignes)
    print(f"Catala a contrôlé {len(lignes)} carrières de {len(generations)} générations.")
    print("Z3 a vérifié la moyenne cible, l'unicité et le sens de la correction.")


if __name__ == "__main__":
    main()
