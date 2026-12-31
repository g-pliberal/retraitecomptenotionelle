"""Tenir les bénéficiaires du RCI et les parts de dépense après alignement des survies.

Le premier réglage travaille sur une matrice à survies fixes. Pour les
pensions datées, chaque changement de poids modifie aussi le dénominateur
de survie propre à chaque génération. Reprendre le résidu sur la grille
effectivement servie, sans changer les pensions ni la pyramide.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .somme import somme_ordonnee

# La première ligne compte des personnes en fin d'année. Les suivantes
# comptent des euros versés, une ligne par groupe de régimes.
RCI = 0
GROUPES = 1


@dataclass
class Cohorte:
    # (indice du profil, survie propre) pour tous, même les non-retraités.
    survies: list[tuple[int, float]]
    # (ligne, indice du profil, effectif ou masse avant poids et survie).
    droits: list[tuple[int, int, float]]


def _mesurer(cohortes, poids, taille):
    """Niveaux et dérivées par rapport à chaque poids de profil.

    Dans une génération, T est la somme des poids w et V celle des w*s.
    Le profil i apporte w_i * a_i * r_i avec r_i = s_i * T/V. La dérivée
    du total A de la génération par rapport à w_i est donc
    a_i * r_i + (A/T) * (1 - r_i). Le second terme vient du réalignement.
    """
    montants = [0.0] * taille
    derivees = [[0.0] * len(poids) for _ in montants]
    for cohorte in cohortes:
        total = somme_ordonnee(poids[i] for i, _ in cohorte.survies)
        vivants = somme_ordonnee(poids[i] * s for i, s in cohorte.survies)
        if total <= 0.0:
            continue
        rapports = [0.0] * len(poids)
        for i, s in cohorte.survies:
            rapports[i] = s * total / vivants if vivants > 0 else 1.0
        niveaux = [0.0] * taille
        for ligne, i, montant in cohorte.droits:
            unitaire = montant * rapports[i]
            derivees[ligne][i] += unitaire
            niveaux[ligne] += poids[i] * unitaire
        for ligne, valeur in enumerate(niveaux):
            if valeur:
                montants[ligne] += valeur
                moyen = valeur / total
                termes = derivees[ligne]
                for i, _ in cohorte.survies:
                    termes[i] += moyen * (1.0 - rapports[i])
    return montants, derivees


def proportions(poids, membres):
    """Une ligne par membre, sauf le dernier : son poids moins sa part de
    celui de l'ensemble. Tant qu'un déplacement les laisse nulles, les membres
    gardent entre eux les proportions de ``poids``."""
    total = somme_ordonnee(poids[i] for i in membres)
    lignes = []
    for tenu in membres[:-1]:
        ligne = [0.0] * len(poids)
        for i in membres:
            ligne[i] = float(i == tenu) - poids[tenu] / total
        lignes.append(ligne)
    return lignes


def _pas(equations, racines):
    """Plus petit déplacement relatif au sens du chi-deux, comme pour le RCI.

    Chaque équation donne une ligne de dérivées et la correction demandée.
    Orthogonaliser ces lignes dans les coordonnées delta / racine(poids)
    et appliquer les mêmes opérations aux seconds membres.
    """
    def produit(u, v):
        return somme_ordonnee(x * y for x, y in zip(u, v))

    base = []
    for ligne, ecart in equations:
        axe = [x * r for x, r in zip(ligne, racines)]
        norme = math.sqrt(produit(axe, axe))
        for direction, valeur in base:
            projection = produit(axe, direction)
            axe = [x - projection * y for x, y in zip(axe, direction)]
            ecart -= projection * valeur
        reste = math.sqrt(produit(axe, axe))
        if reste <= 1e-12 * norme:
            if abs(ecart) > 1e-10 * norme:
                raise ValueError("Contraintes incompatibles sur les cohortes servies")
            continue
        base.append(([x / reste for x in axe], ecart / reste))
    return [r * somme_ordonnee(axe[i] * ecart for axe, ecart in base)
            for i, r in enumerate(racines)]


def ajuster(cohortes: list[Cohorte], avant_rci: list[float], premier: list[float],
            cible_rci: float, cibles: list[float], figes: list[list[int]]) -> list[float]:
    """Corriger le premier calage avec les effectifs réellement servis.

    La somme des poids reste celle d'avant la contrainte du RCI, comme les
    proportions entre les profils de chaque liste de ``figes``, ceux d'une
    caisse sans indépendant (``cout._profils_figes``). Seules les parts relatives des groupes
    sont imposées, jamais le niveau de la dépense.
    """
    taille = GROUPES + len(cibles)
    tenues = [ligne for membres in figes for ligne in proportions(avant_rci, membres)]
    total = somme_ordonnee(avant_rci)
    cible = somme_ordonnee(cibles)
    if cible <= 0 or not cibles or min(cibles) < 0:
        raise ValueError("Parts de dépense absentes ou négatives")
    parts = [x / cible for x in cibles]
    poids = premier
    racines = [math.sqrt(w) for w in premier]
    for _ in range(8):
        niveaux, jac = _mesurer(cohortes, poids, taille)
        masse = somme_ordonnee(niveaux[GROUPES:])
        erreurs = [p * masse - x for p, x in zip(parts, niveaux[GROUPES:])]
        ecart = total - somme_ordonnee(poids)
        derives = [-somme_ordonnee(x * w for x, w in zip(ligne, poids)) for ligne in tenues]
        if (abs(ecart) < 1e-12 and masse > 0 and
                abs(cible_rci - niveaux[RCI]) < 0.001 and
                all(abs(derive) < 1e-12 for derive in derives) and
                max(map(abs, erreurs)) < masse * 1e-11):
            return poids
        equations = [([1.0] * len(poids), ecart), (jac[RCI], cible_rci - niveaux[RCI])]
        equations.extend(zip(tenues, derives))
        # La dernière part est déterminée par les autres.
        gradient = [somme_ordonnee(colonne) for colonne in zip(*jac[GROUPES:])]
        for j, p in enumerate(parts[:-1]):
            equations.append(([x - p * y for x, y in zip(jac[GROUPES + j], gradient)],
                              erreurs[j]))
        pas = _pas(equations, racines)
        poids = [w + variation for w, variation in zip(poids, pas)]
        if min(poids) < 0:
            raise ValueError("Le calage des cohortes donne un poids négatif")
    raise ValueError("Le calage des cohortes ne converge pas")
