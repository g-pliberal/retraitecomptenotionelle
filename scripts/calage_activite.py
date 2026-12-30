"""Calage multiplicatif annuel des transitions agrégées d'activité.

Adaptation de R/fonctionsImputations.R de TRAJECTOiRE aux cellules par âge
disponibles dans le dépôt. Les onze destinations sont exclusives. La matrice
publiée contient des espérances, sans tirage de carrières individuelles.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from math import isclose, isfinite
from pathlib import Path

from marges_activite import ANNEES, SECTEURS, Marge, secteur
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.somme import somme_ordonnee

AGES = range(22, 63)
DESTINATIONS = (*SECTEURS, "chomage")
ENTREE = {s: min(c.age_debut for c in GRILLE_DU_COUT if secteur(c) == s) for s in SECTEURS}
# Dernière année d'affiliation possible des profils de la grille.
FERMETURE = {"sncf": 2019, "cnieg": 2023}
TOLERANCE = 1e-6  # personnes


def _normaliser(ligne):
    total = somme_ordonnee(ligne)
    if not isfinite(total) or total <= 0:
        raise ValueError("Aucune transition possible pour une origine")
    return tuple(x / total for x in ligne)


def _totaux(effectifs, probabilites):
    return tuple(somme_ordonnee(n * p for n, p in zip(effectifs, colonne))
                 for colonne in zip(*probabilites))


@dataclass(frozen=True)
class Transition:
    effectifs: tuple[float, ...]
    bases: tuple[tuple[float, ...], ...]
    multiplicateurs: tuple[float, ...]
    finales: tuple[tuple[float, ...], ...]
    cibles: tuple[float, ...]
    iterations: int
    residu: float

    def deplacement(self):
        """Personnes réaffectées entre la loi avant calage et la loi calée."""
        return 0.5 * somme_ordonnee(
            n * abs(p - q) for n, avant, apres in zip(self.effectifs, self.bases, self.finales)
            for p, q in zip(avant, apres))


def caler(effectifs, bases, cibles) -> Transition:
    """Même famille de lois que resoudreCalageMultiplicatif, par ajustements
    proportionnels alternés. La dernière marge est redondante par conservation.
    Signaler aussi les contraintes conjointement incompatibles à la convergence.
    """
    effectifs, cibles = tuple(effectifs), tuple(cibles)
    bases = tuple(tuple(l) for l in bases)
    if (not effectifs or not cibles or len(effectifs) != len(bases)
            or any(len(l) != len(cibles) for l in bases)):
        raise ValueError("Dimensions incompatibles")
    if (any(not isfinite(n) or n <= 0 for n in effectifs)
            or any(not isfinite(c) or c < 0 for c in cibles)
            or abs(somme_ordonnee(effectifs) - somme_ordonnee(cibles)) > TOLERANCE):
        raise ValueError("Totaux d'activité invalides ou incompatibles")
    for ligne in bases:
        if (any(not 0 <= p <= 1 for p in ligne)
                or not isclose(somme_ordonnee(ligne), 1, rel_tol=1e-12)):
            raise ValueError("Probabilités initiales invalides")
    for j, (col, cible) in enumerate(zip(zip(*bases), cibles)):
        plafond = somme_ordonnee(n for n, p in zip(effectifs, col) if p > 0)
        plancher = somme_ordonnee(n for n, p in zip(effectifs, col) if p == 1)
        if cible > plafond + TOLERANCE or cible < plancher - TOLERANCE:
            raise ValueError(f"Marge {j} hors support [{plancher}, {plafond}] pour {cible}")
    facteurs = tuple(float(c > 0) for c in cibles)
    for passe in range(1000):
        finales = tuple(_normaliser([p * f for p, f in zip(ligne, facteurs)]) for ligne in bases)
        totaux = _totaux(effectifs, finales)
        residu = max(abs(n - c) for n, c in zip(totaux, cibles))
        if residu <= min(TOLERANCE, 1e-12 * max(cibles)):
            return Transition(effectifs, bases, facteurs, finales, cibles, passe, residu)
        facteurs = tuple(f * c / n if n else 0 for f, c, n in zip(facteurs, cibles, totaux))
    raise ValueError(f"Calage conjoint non convergent, résidu de {residu} personnes")


def _activite_par_age(racine: Path):
    """Profil relatif des trimestres EIC 2020 et 2021, sexes équipondérés."""
    trimestres = {}
    chemin = racine / "reference/macro/durees_validees_actifs.csv"
    with chemin.open(encoding="utf-8") as flux:
        for l in csv.DictReader(x for x in flux if not x.startswith("#")):
            if l["champ"] != "validations_de_l_annee" or l["modalite"] not in ("cotises", "chomage"):
                continue
            age = int(l["groupe"])
            cle = (age, l["modalite"], l["sexe"])
            v = float(l["valeur"])
            if (cle in trimestres or not 0 <= v <= 4 or l["indicateur"] != "trimestres"
                    or int(l["generation"]) + age not in (2020, 2021)):
                raise ValueError(f"Observation EIC invalide ou dupliquée {cle}")
            trimestres[cle] = v

    def deux_sexes(a, nature):
        return trimestres[a, nature, "F"] + trimestres[a, nature, "H"]

    emploi = [deux_sexes(a, "cotises") for a in AGES]
    chomage = [deux_sexes(a, "chomage") for a in AGES]
    actifs = [e + u for e, u in zip(emploi, chomage)]
    return _normaliser(actifs), tuple(u / n for u, n in zip(chomage, actifs))


def _ouvert(s, an, age):
    if age < ENTREE[s]:
        return False
    # La dernière tranche ouverte porte aussi le reliquat des régimes fermés.
    return s not in FERMETURE or age == AGES[-1] or an - age + ENTREE[s] <= FERMETURE[s]


def _initiales(marge, chomage):
    for age, u in zip(AGES, chomage):
        parts = _normaliser([marge.cotisants[s] if _ouvert(s, marge.annee, age) else 0
                             for s in SECTEURS])
        yield (*(p * (1 - u) for p in parts), u)


def _vieillir(an, reference, precedente):
    """Reporter le déplacement de chaque cohorte par rapport au profil 2024.

    Une cellule nouvellement accessible part du profil du même âge de référence.
    Les nouveaux entrants ne reprennent pas la déformation de la cohorte aînée.
    À marges et admissibilité constantes, la référence est un point fixe.
    """
    for i, (age, base) in enumerate(zip(AGES, reference)):
        loi = []
        for j, (s, p) in enumerate(zip(DESTINATIONS, base)):
            if s != "chomage" and not _ouvert(s, an, age):
                p = 0.0
            elif i:
                # Le groupe ouvert inclut les derniers affiliés des caisses
                # fermées, même après la disparition des entrées à 61 ans.
                k = i if age == AGES[-1] and s in FERMETURE else i - 1
                if reference[k][j]:
                    p *= precedente[k][j] / reference[k][j]
            loi.append(p)
        yield _normaliser(loi)


def transitions(racine: Path, marges: dict[int, Marge], *, chomage_fixe=False):
    """Caler chaque exercice sur les seules marges des actifs de cet exercice."""
    tailles, chomage = _activite_par_age(racine)
    resultat = {}
    debut = ANNEES[0]
    for an in ANNEES:
        m = marges[an]
        if an == debut:
            bases = _initiales(m, chomage)
        else:
            bases = _vieillir(an, resultat[debut].finales, resultat[an - 1].finales)
        # Pour l'essai à chômage constant, conserver les emplois par secteur.
        u = marges[debut].taux_chomage if chomage_fixe else m.taux_chomage
        actifs = m.emploi / (1 - u)
        cibles = (*(m.cotisants[s] for s in SECTEURS), actifs * u)
        try:
            resultat[an] = caler((n * actifs for n in tailles), bases, cibles)
        except ValueError as exc:
            raise ValueError(f"Calage des actifs en {an} impossible, {exc}") from exc
    return resultat


def ecrire_transitions(matrices, sortie):
    table = csv.writer(sortie, lineterminator="\n")
    table.writerow(("annee", "origine", "destination", "effectif_initial", "probabilite_initiale",
                    "multiplicateur_colonne", "probabilite_finale", "cible_destination"))
    for an, t in matrices.items():
        for i, age in enumerate(AGES):
            for j, s in enumerate(DESTINATIONS):
                table.writerow((an, age, s, t.effectifs[i], t.bases[i][j], t.multiplicateurs[j],
                                t.finales[i][j], t.cibles[j]))
