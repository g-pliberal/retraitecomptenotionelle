"""Vérifier le premier départ et l'âge moyen de chaque génération.

    python scripts/verifier_departs.py

Catala reçoit les dates des caisses et les composantes de l'effectif.
Z3 vérifie l'unicité de la première ouverture et la moyenne pondérée.
"""
from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from fractions import Fraction
from math import isclose, isfinite
from pathlib import Path

from retraite_notionnelle.somme import somme_ordonnee

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "representativite" / "departs.catala_fr"


def _interpreter(champ, **donnees):
    return json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", champ, "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(donnees), text=True))


def _profil(ligne) -> dict:
    cle = ligne.profil, ligne.generation
    if not ligne.dates or any(an < ligne.generation or not 1 <= mois <= 12
                              for an, mois in ligne.dates):
        raise ValueError(f"{cle}, dates d'ouverture absentes ou invalides")
    facteurs = {nom: getattr(ligne, nom) for nom in ("population", "poids", "survie")}
    # Les jeux réduits peuvent ne décrire que les flux de clôture.
    facteurs.update(poids_65=getattr(ligne, "poids_65", 0), poids_67=getattr(ligne, "poids_67", 0))
    if not all(isfinite(x) and x >= 0 for x in facteurs.values()):
        raise ValueError(f"{cle}, population, poids ou survie invalide")
    return dict(dates=[dict(annee=an, mois_effet=mois) for an, mois in ligne.dates],
                **{nom: str(Fraction(x)) for nom, x in facteurs.items()})


def verifier_catala(lignes, moyennes=None) -> None:
    """Comparer chaque profil et les agrégats (effectif, âge moyen en années)."""
    lignes = list(lignes)
    if not lignes:
        raise ValueError("Aucun départ à vérifier")
    groupes = defaultdict(dict)
    for ligne in lignes:
        groupe = groupes[ligne.generation]
        if ligne.profil in groupe:
            raise AssertionError(f"{ligne.profil}, génération {ligne.generation} comptée deux fois")
        groupe[ligne.profil] = ligne

    generations = []
    for g, groupe in groupes.items():
        profils = [_profil(l) for l in groupe.values()]
        if not any(l.population > 0 and l.poids > 0 and l.survie > 0 for l in groupe.values()):
            raise ValueError(f"Génération {g} sans effectif positif")
        generations.append(dict(naissance=g, profils=profils))
    if moyennes is None:
        from diagnostic_departs import par_generation

        moyennes = par_generation(lignes)
    if moyennes.keys() != groupes.keys():
        raise AssertionError("Les moyennes ne couvrent pas les mêmes générations que les départs")

    ages, classes = {}, {}
    if any(hasattr(l, "poids_65") or hasattr(l, "poids_67") for l in lignes):
        from references_departs import ages_cor, classes_drees

        if not all(hasattr(l, "poids_65") and hasattr(l, "poids_67") for l in lignes):
            raise ValueError("Poids de référence incomplets à 65 ou 67 ans")
        ages = ages_cor(lignes)
        classes = classes_drees(lignes)

    sortie = _interpreter("Departs", generations=generations)
    for (g, groupe), bilan in zip(groupes.items(), sortie["bilans"], strict=True):
        for ligne, depart in zip(groupe.values(), bilan["departs"], strict=True):
            cle = ligne.profil, g
            if (ligne.annee, ligne.mois) != (int(depart["annee"]), int(depart["mois_effet"])):
                raise AssertionError(f"{cle}, le départ ne correspond pas à la première ouverture")
            if (ligne.age_mois != int(depart["age_mois"])
                    or ligne.age_atteint != int(depart["age_atteint"])):
                raise AssertionError(f"{cle}, âge au départ incohérent")
            if not isclose(ligne.effectif, Fraction(depart["effectif"]), rel_tol=1e-12):
                raise AssertionError(f"{cle}, effectif différent du calcul Catala")
        effectif, age = moyennes[g]
        if not isclose(effectif, Fraction(bilan["total"]), rel_tol=1e-12):
            raise AssertionError(f"Génération {g}, total des effectifs incohérent")
        if not isclose(age, Fraction(bilan["age_moyen"]), rel_tol=1e-12):
            raise AssertionError(f"Génération {g}, âge moyen différent du calcul Catala")
        if g in ages and not isclose(ages[g][0], Fraction(bilan["age_65"]), rel_tol=1e-12):
            raise AssertionError(f"Génération {g}, âge moyen aux poids de 65 ans incohérent")
        if (g, "moins_55") in classes:
            fin = ("63_65", "66", "67_plus") if g == 1953 else ("63_64", "65", "66_plus")
            noms = ("moins_55", "55", "56_59", "60", "61", "62", *fin)
            parts = [Fraction(x) for x in bilan["classes_67"]]
            if somme_ordonnee(parts) != 100:
                raise AssertionError(f"Génération {g}, répartition par âge incomplète")
            for nom, part in zip(noms, parts, strict=True):
                if not isclose(classes[g, nom][0], part, rel_tol=1e-12):
                    raise AssertionError(f"Génération {g}, part de la classe {nom} incohérente")


def verifier_etalement() -> None:
    """Confronter les deux stocks et les deux durées aux douze mois de naissance."""
    from retraite_notionnelle import cout, facteurs_depense

    mois = list(range(1, 13))
    sortie = _interpreter("Etalement", departs_janvier=mois)
    depart = 2038
    # La grille des cas types garde les naissances de janvier et compte
    # l'année du départ en entier lorsqu'aucun mois n'est transmis.
    for an in (depart - 1, depart, depart + 1):
        if any(f(an, depart, None) != int(an >= depart)
               for f in (cout._partie, cout._servie, facteurs_depense._partis)):
            raise AssertionError(f"Exercice {an}, grille de référence incohérente")
    for m, calendrier in zip(mois, sortie["calendriers"], strict=True):
        debut = Fraction(calendrier["flux_initial"])
        suite = Fraction(calendrier["flux_suivant"])
        premier = Fraction(calendrier["service_initial"])
        second = Fraction(calendrier["service_suivant"])
        if (debut != Fraction(13 - m, 12) or debut + suite != 1
                or 144 * (premier + second) != 234 - 12 * m):
            raise AssertionError(f"Mois {m}, conservation des départs ou des mensualités incorrecte")
        # Le stock inclut les départs antérieurs. On contrôle aussi les
        # années entièrement avant et après l'ouverture des douze droits.
        for an, stock, duree in ((depart - 1, 0, 0), (depart, debut, premier),
                                (depart + 1, debut + suite, second), (depart + 2, 1, 1)):
            if (cout._partie(an, depart, m) != float(stock)
                    or facteurs_depense._partis(an, depart, m) != float(stock)
                    or cout._servie(an, depart, m) != float(duree)):
                raise AssertionError(f"Mois {m}, exercice {an}, stock ou service différent de Catala")


def prouver_departs() -> None:
    """Vérifier le minimum des dates, les âges et la pondération des profils."""
    import z3

    def premier(a, b):
        return z3.If(a <= b, a, b)

    # Le minimum est associatif, commutatif et idempotent. Un décalage
    # commun des dates de chaque caisse décale d'autant la première.
    g, a, b, m, n, z, t = z3.Ints("g a b m n z t")
    x, y = 12 * a + m - 1, 12 * b + n - 1
    debut = premier(x, y)
    age = debut - 12 * g
    solveur = z3.SolverFor("QF_LIA")
    solveur.add(g > 0, a >= g, b >= g, m >= 1, m <= 12, n >= 1, n <= 12)
    solveur.add(z3.Or(
        (x <= y) != z3.Or(a < b, z3.And(a == b, m <= n)),
        premier(x, x) != x, debut != premier(y, x),
        premier(x + t, y + t) != debut + t,
        premier(debut, z) != premier(x, premier(y, z)),
        (debut == t) != z3.And(z3.Or(t == x, t == y), t <= x, t <= y),
        age < 0, age / 12 != premier(a, b) - g,
        age % 12 + 1 != z3.If(x <= y, m, n),
        12 * (g + age / 12) + age % 12 != debut))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas l'unicité du départ et la conversion des âges")

    # La présence d'un droit ouvert est une propriété de l'assuré.
    # L'incrément mensuel de ce stock vaut un seulement au premier mois.
    def ouvert(mois):
        return z3.If(z3.Or(x <= mois, y <= mois), 1, 0)

    solveur = z3.SolverFor("QF_LIA")
    solveur.add(ouvert(t) - ouvert(t - 1) != z3.If(t == debut, 1, 0))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le décompte unique des polypensionnés")

    # Une personne née chaque mois. Pour ces douze personnes, il y a
    # 288 mensualités possibles en deux ans. Les mois précédant l'ouverture
    # en retirent douze fois m - 1, plus les 66 mois de décalage des naissances.
    dates = [m + decalage for decalage in range(12)]
    entrees = z3.Sum([z3.If(d <= 12, 1, 0) for d in dates])
    suivantes = z3.Sum([z3.If(z3.And(d > 12, d <= 24), 1, 0) for d in dates])
    premier_an = z3.Sum([z3.If(d <= 12, 13 - d, 0) for d in dates])
    second_an = z3.Sum([z3.If(d <= 13, 12, 25 - d) for d in dates])
    reste = 13 - m
    solveur = z3.SolverFor("QF_NIA")
    solveur.add(m >= 1, m <= 12)
    solveur.add(z3.Or(
        entrees != reste, suivantes != m - 1, entrees + suivantes != 12,
        2 * premier_an != reste * (reste + 1),
        2 * second_an != (reste + 12) * (reste + 13) - 2 * reste * (reste + 1),
        premier_an + second_an != 288 - 12 * (m - 1) - 66,
        premier_an < 0, premier_an > 12 * entrees, second_an < premier_an, second_an > 144))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la répartition des départs et des mois servis")

    # Scinder un profil en deux parts de mêmes âge et survie ne modifie
    # ni l'effectif ni le cumul des âges de la génération.
    population, p, q, survie, duree = z3.Reals("population p q survie duree")
    total = population * (p + q) * survie
    gauche = population * p * survie
    droite = population * q * survie
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(population >= 0, p >= 0, q >= 0, survie >= 0)
    solveur.add(z3.Or(
        total < 0, total != gauche + droite,
        total * duree != gauche * duree + droite * duree,
        (total == 0) != z3.Or(population == 0, p + q == 0, survie == 0)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la conservation des effectifs pondérés")

    # Deux profils ou deux sous-ensembles d'une génération. L'âge en mois
    # et l'effectif suffisent à les réunir, même si l'un a un poids nul.
    e, f, u, v, autre, facteur = z3.Reals("e f u v autre facteur")
    mois = e * u + f * v
    moyenne = mois / (12 * (e + f))
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(e >= 0, f >= 0, e + f > 0, facteur > 0, u >= 0, v >= u)
    solveur.add(z3.Or(
        12 * moyenne < u, 12 * moyenne > v,
        moyenne * (e + f) != e * (u / 12) + f * (v / 12),
        z3.And(12 * autre * (e + f) == mois, autre != moyenne),
        (facteur * e * u + facteur * f * v) / (12 * (facteur * e + facteur * f)) != moyenne))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la moyenne pondérée en années")


def main() -> None:
    from diagnostic_departs import calculer_lignes

    prouver_departs()
    verifier_etalement()
    lignes = list(calculer_lignes())
    verifier_catala(lignes)
    print(f"Catala retrouve {len(lignes)} premiers départs "
          f"et les moyennes de {len({l.generation for l in lignes})} générations.")
    print("Z3 a vérifié le décompte unique des départs, les mois servis et la pondération des âges.")


if __name__ == "__main__":
    main()
