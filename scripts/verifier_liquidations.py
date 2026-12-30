"""Contrôler les pensions à la liquidation, par génération, profil et régime.

    python scripts/verifier_liquidations.py

Catala reçoit les deux pensions annuelles en euros constants et les poids
du diagnostic. Il recalcule les écarts et l'effet en euros sur l'année du
départ. Z3 contrôle les identités pour tous les mois et toutes les cohortes.
"""
from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from fractions import Fraction
from math import isclose, ulp
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "liquidation" / "cohortes.catala_fr"


def _entree(ligne) -> dict:
    if not 1 <= ligne.mois <= 12 or ligne.annee < ligne.generation:
        raise ValueError(f"Date de liquidation invalide pour la génération {ligne.generation}")
    if (not 1 <= ligne.mois_effet <= 12
            or (ligne.annee_effet, ligne.mois_effet) < (ligne.annee, ligne.mois)):
        raise ValueError(f"Date d'effet invalide pour {ligne.profil}, {ligne.regime}")
    if ligne.completude < 0 or ligne.effectif < 0:
        raise ValueError(f"Pondération négative pour la génération {ligne.generation}")
    # Reprendre exactement les flottants sans arrondir les montants au centime.
    return dict(generation=ligne.generation, annee=ligne.annee, mois_depart=ligne.mois,
                annee_effet=ligne.annee_effet, mois_effet=ligne.mois_effet,
                ancien=str(Fraction(ligne.ancien)), annuel=str(Fraction(ligne.annuel)),
                completude=str(Fraction(ligne.completude)), effectif=str(Fraction(ligne.effectif)))


def _mois_dus(ligne) -> int:
    return 13 - ligne.mois_effet if ligne.annee_effet == ligne.annee else 0


def _verifier_masse(cle, regimes) -> None:
    """Comparer la somme des effets à la différence sur la pension tous régimes."""
    reference = regimes[0][0]
    ancienne = nouvelle = effet = Fraction(0)
    vus = set()
    for ligne, variation in regimes:
        if ligne.regime in vus:
            raise AssertionError(f"{cle} : le régime {ligne.regime} figure deux fois")
        vus.add(ligne.regime)
        for champ in ("annee", "mois", "effectif", "completude"):
            if getattr(ligne, champ) != getattr(reference, champ):
                raise AssertionError(f"{cle} : {champ} différent selon le régime")
        ancienne += Fraction(ligne.ancien) * (13 - ligne.mois)
        nouvelle += Fraction(ligne.annuel) * _mois_dus(ligne)
        effet += variation
    poids = Fraction(reference.effectif) * Fraction(reference.completude) / 12
    if effet != (nouvelle - ancienne) * poids:
        raise AssertionError(f"{cle} : les masses par régime ne retrouvent pas le total")


def verifier_catala(lignes) -> None:
    """Confronter les montants et les dates du diagnostic aux calculs de Catala."""
    lignes = list(lignes)
    if not lignes:
        raise ValueError("Aucune liquidation à vérifier")
    entrees = [_entree(ligne) for ligne in lignes]
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Cohortes", "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(dict(liquidations=entrees)), text=True))

    groupes = defaultdict(list)
    for ligne, controle in zip(lignes, sortie["controles"], strict=True):
        cle = ligne.profil, ligne.generation
        contexte = f"{ligne.profil}, génération {ligne.generation}, {ligne.regime}"
        if (int(controle["centre"]) != ligne.centre or int(controle["age_mois"]) != ligne.age_mois
                or int(controle["mois_dus"]) != 13 - ligne.mois
                or int(controle["mois_dus_apres"]) != _mois_dus(ligne)):
            raise AssertionError(f"{contexte} : centre, âge ou nombre de mois dus incohérent")
        if not controle["centre_inchange"]:
            raise AssertionError(f"{contexte} : la pension de la génération centrale change")
        for nom in ("ouverte", "surestimation", "sous_estimation", "effet"):
            attendu = Fraction(controle[nom])
            mesure = getattr(ligne, nom)
            tolerance = 1e-8
            if nom == "effet":
                # Deux produits flottants presque égaux peuvent s'annuler
                # avant pondération. Borner l'erreur cumulée sur ces produits.
                arrondi = (ulp(ligne.ancien * (13 - ligne.mois))
                           + ulp(ligne.annuel * _mois_dus(ligne)))
                tolerance += arrondi * ligne.completude * ligne.effectif / 12
            if not isclose(mesure, attendu, rel_tol=1e-12, abs_tol=tolerance):
                raise AssertionError(f"{contexte}, {nom} : diagnostic {mesure}, Catala {float(attendu)}")
        groupes[cle].append((ligne, Fraction(controle["effet"])))
    for cle, regimes in groupes.items():
        _verifier_masse(cle, regimes)


def prouver_liquidations() -> None:
    """Prouver l'unicité de la cohorte centrale et la conservation des masses."""
    import z3

    generation, autre, annee, mois = z3.Ints("generation autre annee mois")
    annee_effet, mois_effet = z3.Ints("annee_effet mois_effet")
    depart = 12 * annee + mois
    ouverture = 12 * annee_effet + mois_effet
    # Les cinq années d'une tranche ont un et un seul multiple de cinq
    # à distance d'au plus deux ans. À date d'effet inchangée, les deux
    # appels au même droit coïncident pour la génération centrale.
    centre = 5 * ((generation + 2) / 5)
    droit = z3.Function("droit", z3.IntSort(), z3.IntSort(), z3.RealSort())
    age = 12 * (annee - generation) + mois - 1
    dus = z3.Sum([z3.If(m >= mois, 1, 0) for m in range(1, 13)])
    solveur = z3.Solver()
    solveur.add(generation > 0, annee >= generation, mois >= 1, mois <= 12)
    solveur.add(mois_effet >= 1, mois_effet <= 12, ouverture >= depart)
    solveur.add(z3.Or(
        centre % 5 != 0, z3.Abs(centre - generation) > 2,
        z3.And(autre % 5 == 0, z3.Abs(autre - generation) <= 2, autre != centre),
        z3.And(generation % 5 == 0, ouverture == depart,
               droit(generation, ouverture) != droit(centre, depart)),
        generation + age / 12 != annee, age % 12 + 1 != mois,
        dus != 13 - mois, dus < 1, dus > 12))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le rattachement de la cohorte ou le prorata")

    # La date d'effet est propre à chaque régime. Dans toute année de
    # service, aucun versement avant cette date, puis le mois d'ouverture
    # est dû et les années suivantes comptent douze mensualités.
    exercice = z3.Int("exercice")
    versements = z3.Sum([z3.If(12 * exercice + m >= ouverture, 1, 0) for m in range(1, 13)])
    premiere_annee = z3.If(annee_effet == annee, 13 - mois_effet, 0)
    solveur = z3.SolverFor("QF_LIA")
    solveur.add(mois >= 1, mois <= 12, mois_effet >= 1, mois_effet <= 12, ouverture >= depart)
    solveur.add(z3.Or(
        z3.And(exercice < annee_effet, versements != 0),
        z3.And(exercice == annee_effet, versements != 13 - mois_effet),
        z3.And(exercice > annee_effet, versements != 12),
        z3.And(exercice == annee, versements != premiere_annee),
        premiere_annee > 13 - mois,
        (premiere_annee == 13 - mois) != (ouverture == depart)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le service à la date d'effet")

    # Deux régimes suffisent à établir l'additivité, même s'ils ouvrent
    # leurs droits à des dates différentes. La part avant report est commune.
    ancien, annuel, ancien_b, annuel_b = z3.Reals("ancien annuel ancien_b annuel_b")
    effectif, completude, part = z3.Reals("effectif completude part")
    apres, apres_b = z3.Reals("apres apres_b")
    poids = effectif * completude
    ouverte = z3.If(apres == part, annuel, 0)
    surestimation = z3.If(ancien > ouverte, ancien - ouverte, 0)
    sous_estimation = z3.If(ouverte > ancien, ouverte - ancien, 0)
    effet = (annuel * apres - ancien * part) * poids
    effet_b = (annuel_b * apres_b - ancien_b * part) * poids
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(effectif >= 0, completude >= 0, part > 0, part <= 1)
    solveur.add(apres >= 0, apres <= part, apres_b >= 0, apres_b <= part)
    solveur.add(z3.Or(
        surestimation < 0, sous_estimation < 0, z3.And(surestimation > 0, sous_estimation > 0),
        ouverte - ancien != sous_estimation - surestimation,
        z3.And(apres < part, ouverte != 0),
        z3.And(apres == 0, effet != -ancien * part * poids),
        z3.And(apres == part, effet != (sous_estimation - surestimation) * part * poids),
        effet + annuel * (part - apres) * poids != (annuel - ancien) * part * poids,
        effet + effet_b != (annuel * apres + annuel_b * apres_b - (ancien + ancien_b) * part)
        * poids))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conservation de la masse à la liquidation")


def verifier_moteur(lignes) -> int:
    """Rejouer les départs par la voie individuelle, sans lire les pensions de la grille.

    Le journal individuel donne les montants dans les euros du premier départ.
    Il indique aussi, pour les droits différés, le mois propre à chaque caisse.
    """
    from retraite_notionnelle import cout, pont
    from retraite_notionnelle.castypes import GRILLE_DU_COUT
    from retraite_notionnelle.config import Parametres
    from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees

    parametres = Parametres()
    s = SimulateurDeDonnees(parametres).pour_la_projection()
    profils = {p.code: p for p in GRILLE_DU_COUT}
    groupes = defaultdict(list)
    for ligne in lignes:
        groupes[ligne.profil, ligne.generation].append(ligne)
    cas = [{"cle": f"{code}|{generation}", "lire": "minimum",
            **profils[code].pour_le_portage(s, generation)} for code, generation in groupes]
    lus, refus = pont.departs_des_cas(
        cas, s.parametres, cout.primes_projetees_en_donnees(s),
        pont.paquet_des_donnees(parametres.racine_donnees))
    if refus or len(lus) != len(groupes):
        raise AssertionError(f"Départs individuels manquants ou refusés {refus}")
    revalo = cout.RevalorisationServie(s, min(l.annee for l in lignes), cout.HORIZON)
    for (code, generation), regimes in groupes.items():
        cle = f"{code}|{generation}"
        depart = lus[cle]["depart"]["minimum"]
        an, mois = depart["annee"], depart["mois"]
        coefficient = s.macro.coefficient_prix(an, parametres.annee_euros_constants)
        attendus = defaultdict(float)
        for regime, montant, date in depart["pensions"]:
            if regime == "rafp" or montant <= 0:
                continue
            effet = tuple(map(int, date.split("-")[:2])) if date else (an, mois)
            attendus[revalo.regime_de_tete(regime), effet] += montant * coefficient
        for l in regimes:
            if (l.annee, l.mois) != (an, mois):
                raise AssertionError(f"{cle} : mois du premier départ incorrect")
            attendu = attendus.pop((l.regime, (l.annee_effet, l.mois_effet)), 0.0)
            if not isclose(l.annuel, attendu, rel_tol=1e-12, abs_tol=1e-8):
                raise AssertionError(f"{cle}, {l.regime} : montant ou date d'effet incorrect")
        if attendus:
            raise AssertionError(f"{cle} : droits individuels absents de la grille {attendus}")
    return len(groupes)


def main() -> None:
    from diagnostic_liquidations import calculer_lignes

    prouver_liquidations()
    lignes = list(calculer_lignes())
    nombre = verifier_moteur(lignes)
    print(f"Le moteur individuel retrouve les montants et dates de {nombre} départs.")
    verifier_catala(lignes)
    print(f"Catala a contrôlé {len(lignes)} pensions par régime à la liquidation.")
    print("Z3 a vérifié les cohortes, les proratas et la conservation des masses.")


if __name__ == "__main__":
    main()
