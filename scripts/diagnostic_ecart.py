"""Décomposer la différence des dépenses de retraite avec le COR de juin 2026.

    python scripts/diagnostic_ecart.py
    python scripts/diagnostic_ecart.py --csv
    python scripts/diagnostic_ecart.py --cohortes

Le nombre annuel de retraités du COR est une estimation entre les bornes du
tableau 2.1. On n'en déduit ni les poids de la grille ni sa dépense.
"""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from math import isclose, isfinite
from statistics import mean

from retraite_notionnelle import cout, memoire
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.macro import DonneesMacro
from retraite_notionnelle.somme import somme_ordonnee

BASE, FIN = 2025, 2070
ANNEES = range(BASE, FIN + 1)


@dataclass(frozen=True)
class Ecart:
    """Parts et contributions en fractions du PIB. Les indices valent 1 en 2025."""

    part_modele: float
    part_cor: float
    tetes_modele: float
    tetes_cor: float
    pension_modele: float
    pension_cor: float
    initial: float
    effectifs: float
    pension: float
    reste: float

    @property
    def total(self) -> float:
        return self.part_modele - self.part_cor


def retraites_cor(decomposition, emploi, *, profil_annuel: bool = True) -> dict[int, float]:
    """Profil emploi / (cotisants par retraité), raccordé au tableau 2.1.

    L'emploi approche le nombre de cotisants. On répartit la différence de
    croissance à taux constant dans chaque période du COR. Sans profil, le
    seul taux moyen donne une sensibilité à cette hypothèse de calendrier.
    """
    effectifs = {BASE: 1.0}
    for debut, fin in decomposition.periodes():
        if fin <= BASE:
            continue
        if debut != max(effectifs) or fin <= debut:
            raise ValueError(f"Période du COR non contiguë en {debut}")
        cible = decomposition.indice_croissance("retraites", debut, fin)
        if not cible or cible <= 0:
            raise ValueError(f"Croissance absente ou invalide sur {debut}–{fin}")
        profil = {}
        emplois = 1.0
        for an in range(debut + 1, fin + 1):
            if profil_annuel:
                ratio = decomposition.indice("cotisants_par_retraite", "ensemble", debut, an)
                if not ratio or ratio <= 0:
                    raise ValueError(f"Ratio de cotisants absent ou invalide en {an}")
                emplois *= 1 + emploi(an)
                profil[an] = emplois / ratio
            else:
                profil[an] = 1.0
        correction = cible / profil[fin]
        for an, valeur in profil.items():
            fraction = (an - debut) / (fin - debut)
            effectifs[an] = effectifs[debut] * valeur * correction ** fraction
        effectifs[fin] = effectifs[debut] * cible
    if set(effectifs) != set(ANNEES):
        raise ValueError("Le tableau 2.1 doit couvrir les années 2025 à 2070")
    return effectifs


def decomposer(m0, c0, m, c, tm, tc, pm, pc) -> Ecart:
    """D'abord l'écart de départ, puis les trois facteurs de croissance.

    M = M0 × Tm × Pm × Zm et de même pour le COR. Le dernier facteur
    regroupe ce que les personnes et les pensions relatives n'expliquent
    pas, dont le revenu moyen rapporté au PIB, les réversions et le champ.
    La moyenne sur les six ordres de substitution (Shapley) répartit les
    interactions sans privilégier l'ordre de lecture des trois facteurs.
    """
    if any(not isfinite(x) or x <= 0 for x in (m0, c0, m, c, tm, tc, pm, pc)):
        raise ValueError("Les parts et les indices doivent être finis et strictement positifs")
    zm, zc = (m / m0) / (tm * pm), (c / c0) / (tc * pc)

    def effet(delta, a, b, x, y):
        return m0 * delta * (2 * a * x + a * y + b * x + 2 * b * y) / 6

    return Ecart(m, c, tm, tc, pm, pc, (m0 - c0) * c / c0,
                 effet(tm - tc, pm, pc, zm, zc),
                 effet(pm - pc, tm, tc, zm, zc),
                 effet(zm - zc, tm, tc, pm, pc))


def calculer_ecarts(*, par_annee_servie: bool = False, profil_annuel: bool = True,
                    avenir=None, comptes=None) -> dict[int, Ecart]:
    if avenir is None:
        avenir = memoire.cout(comparaison=True).avenir
    if comptes is None:
        comptes = ComptesRetraite(RACINE_DONNEES)
    cor = comptes.decomposition
    nombres = retraites_cor(cor, DonneesMacro(RACINE_DONNEES).emploi, profil_annuel=profil_annuel)
    parts = avenir.parts_pib_champ_cor(comptes)
    indices = avenir.decomposition_service(BASE, par_annee_servie=par_annee_servie)
    lignes = {}

    # Rattacher les deux indices à la masse de droits directs du calcul
    # comparable et non à la masse en années entières du bilan.
    def directs(a):
        ligne = avenir.annee(a)
        return ligne.base_modele * avenir.rapport_service[a] / ligne.facteur_reversion

    for an in ANNEES:
        t, p = indices[an]
        pension = cor.indice("pension_relative", "ensemble", BASE, an)
        if pension is None:
            raise ValueError(f"Pension relative du COR absente en {an}")
        salaires = avenir.annee(an).salaire_reel / avenir.annee(BASE).salaire_reel
        if not isclose(t * p * salaires, directs(an) / directs(BASE), rel_tol=1e-12):
            raise AssertionError(f"Les deux indices ne reconstituent pas les droits directs en {an}")
        lignes[an] = decomposer(parts[BASE], comptes.depense(BASE), parts[an], comptes.depense(an),
                                t, nombres[an], p, pension)
    return lignes


COLONNES = ("initial", "effectifs", "pension", "reste", "total")


def au_dessus_de_la_tendance(lignes, an: int, debut: int = 2035, fin: int = 2045):
    """Écart à la droite entre les deux bornes, composante par composante."""
    if not debut < an < fin:
        raise ValueError("Le point doit être intérieur à la période")
    fraction = (an - debut) / (fin - debut)
    return {nom: getattr(lignes[an], nom) - (
        (1 - fraction) * getattr(lignes[debut], nom) + fraction * getattr(lignes[fin], nom))
            for nom in COLONNES}


def _versements(droits, annee, depart, mois, coefficient):
    """Total versé et part différée au tarif d'origine, pour douze mois de naissance.

    Chaque caisse ouvre ses droits à sa propre date. Mesurer aussi les
    versements différés sans revalorisation permet de séparer leur montée en
    charge de l'évolution des prix et des valeurs de service des points.
    """
    total = somme_ordonnee(d.versement(annee, True, coefficient) for d in droits)
    differes = somme_ordonnee(d.versement(annee, True) for d in droits
                             if (d.annee, d.mois) > (depart, mois))
    return total, differes


def _branches_servies(p, i, an, coefficient, revalo):
    """Années servies par personne et pensions par année, option par option.

    Le rang est celui du choix dans la génération, y compris si certains
    choix ne sont pas encore liquidés. Les calendriers de deux options
    peuvent coïncider sans que leurs pensions soient identiques.
    """
    options = p.options(i)
    if options:
        branches = ((d.part, d.annee, d.mois, d.droits) for d in options)
    else:
        branches = ((1.0, p.liquidation(i), p.mois_de_depart(i), p.droits(i)),)
    for rang, (part, depart, mois, droits) in enumerate(branches):
        if depart > an or part <= 0:
            continue
        prorata = cout._servie(an, depart, mois)
        if droits is None:
            pension = p.pensions["actuel"] * p.completude(i) * cout.coefficient_servi(
                p.parts_regimes, revalo, depart, an)
            differes = 0.0
        else:
            # Chaque caisse a déjà son prorata. Le dénominateur compte les
            # années servies à partir de la première liquidation de ce choix.
            facteur = p.completude(i) / prorata
            total, au_tarif_initial = _versements(droits, an, depart, mois, coefficient)
            pension = facteur * total
            differes = facteur * au_tarif_initial
        yield rang, part * prorata, pension, differes


def mouvements(avenir, annees=(2035, 2038, 2045)):
    """Ventiler la hausse de la pension moyenne en euros constants par année servie.

    Les entrées et sorties sont les groupes de même profil, génération et
    choix de départ présents à une seule date. Pour les groupes communs,
    mesurer à l'effectif final la variation des droits différés par année
    servie, avant indexation. Elle comprend le passage en année pleine des
    droits déjà partiellement ouverts. Les dates de janvier sont décalées
    avec le mois de naissance, sans recalcul des droits. Les cinq termes sont
    en fraction de la moyenne initiale.
    """
    from diagnostic_comportements import grille_corrigee

    grille, population, revalo, poids, _, _ = grille_corrigee()
    demi = cout._DEMI_TRANCHE

    def repartir(an):
        coefficient = cout._coefficients_verses(revalo, an)
        parts = poids(an)
        survies = cout._survies_alignees(grille, parts, an)
        groupes = {}
        for p in grille:
            for i in range(-demi, demi + 1):
                for rang, fraction, pension, differes in _branches_servies(
                        p, i, an, coefficient, revalo):
                    personnes = population.moyen(an - p.generation - i, an)
                    part = parts.get(p.code, 0) * survies.get((p.code, p.generation, i), 1)
                    nombre = personnes * part * fraction
                    if nombre > 0:
                        groupes[p.code, p.generation + i, rang] = nombre, pension, differes
        attendu = avenir.service[an]
        if not (isclose(somme_ordonnee(n for n, _, _ in groupes.values()), attendu.annees_servies,
                        rel_tol=1e-12) and
                isclose(somme_ordonnee(n * v for n, v, _ in groupes.values()), attendu.masse,
                        rel_tol=1e-12)):
            raise AssertionError(f"Les cohortes ne reconstituent pas la grille de {an}")
        return groupes

    resultats = {}
    precedent = repartir(annees[0])
    for debut, fin in zip(annees, annees[1:]):
        suivant = repartir(fin)
        depart, arrivee = avenir.service[debut], avenir.service[fin]
        moyenne = depart.masse / depart.annees_servies
        base = arrivee.annees_servies * moyenne
        entrees = sorties = composition = revalorisation = ouvertures = 0.0
        for cle, (n, valeur, differes) in suivant.items():
            if cle not in precedent:
                entrees += n * (valeur - moyenne)
            else:
                n0, valeur0, differes0 = precedent[cle]
                ouverture = differes - differes0
                composition += (n - n0) * (valeur0 - moyenne)
                ouvertures += n * ouverture
                revalorisation += n * (valeur - valeur0 - ouverture)
        for cle, (n0, valeur0, _) in precedent.items():
            if cle not in suivant:
                sorties -= n0 * (valeur0 - moyenne)
        resultats[debut, fin] = dict(entrees=entrees / base, sorties=sorties / base,
                                     composition=composition / base,
                                     revalorisation=revalorisation / base,
                                     ouvertures=ouvertures / base)
        precedent = suivant
    return resultats


def ecrire_csv(lignes, flux):
    sortie = csv.writer(flux, lineterminator="\n")
    sortie.writerow(["annee", "modele_pct_pib", "cor_pct_pib", "retraites_modele_base100",
                     "retraites_cor_estimes_base100", "pension_relative_modele_base100",
                     "pension_relative_cor_base100", *(nom + "_pt_pib" for nom in COLONNES)])
    for an, e in lignes.items():
        mesures = (e.part_modele, e.part_cor, e.tetes_modele, e.tetes_cor,
                   e.pension_modele, e.pension_cor, *(getattr(e, nom) for nom in COLONNES))
        sortie.writerow([an, *(f"{100 * v:.9f}" for v in mesures)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    format_sortie = parser.add_mutually_exclusive_group()
    format_sortie.add_argument("--cohortes", action="store_true",
                               help="Détailler les entrées, sorties et revalorisations de la grille")
    format_sortie.add_argument("--csv", action="store_true", help="Exporter les 46 années")
    parser.add_argument("--annees-servies", action="store_true",
                        help="Compter les mois servis divisés par douze au lieu du stock final")
    parser.add_argument("--taux-constant", action="store_true",
                        help="Utiliser le seul taux moyen de chaque période du COR")
    args = parser.parse_args()
    if args.cohortes:
        print("Pension moyenne par année servie, contributions en points de croissance réelle.")
        for (debut, fin), effets in mouvements(memoire.cout(comparaison=True).avenir).items():
            print(f"{debut}–{fin}", *(f"{nom} {100 * v:+.5f}" for nom, v in effets.items()))
        return
    lignes = calculer_ecarts(par_annee_servie=args.annees_servies,
                             profil_annuel=not args.taux_constant)
    if args.csv:
        ecrire_csv(lignes, sys.stdout)
        return
    print("Modèle moins COR en points de PIB, quatre contributions et leur somme.")
    print("Modèle en années de pension." if args.annees_servies else "Modèle au 31 décembre.")
    print("Retraités COR estimés à taux constant par période." if args.taux_constant else
          "Retraités COR estimés par l'emploi et le ratio cotisants/retraités entre les bornes.")
    print("Année     Départ  Effectifs    Pension      Autres      Écart")
    for an, e in lignes.items():
        print(f"{an:5d}" + "".join(f"{100 * getattr(e, nom):+11.5f}" for nom in COLONNES))
    pic = max(lignes, key=lambda a: abs(lignes[a].total))
    print(f"Écart absolu moyen {100 * mean(abs(e.total) for e in lignes.values()):.5f} point.")
    if 2035 < pic < 2045:
        print(f"En {pic}, au-dessus de la droite entre 2035 et 2045")
        print("     " + "".join(f"{100 * v:+11.5f}" for v in
                                au_dessus_de_la_tendance(lignes, pic).values()))


if __name__ == "__main__":
    main()
