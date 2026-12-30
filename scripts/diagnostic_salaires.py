"""Reconstituer les 33 départs des trois profils et écrire le détail en CSV.

    python scripts/diagnostic_salaires.py > salaires.csv
    python scripts/diagnostic_salaires.py --impact

Les salaires annuels sont en euros du départ. Pour comparer entre années,
les pensions et versements sont en euros constants du modèle.
"""
import argparse
import csv
import sys

from retraite_notionnelle import cout, memoire

from diagnostic_carrieres import grille_du_pic
from verifier_droits_points import calculer_droits, verifier_service
from verifier_salaires import calculer_carrieres, verifier_catala, verifier_moteur


def verifier():
    carrieres = calculer_carrieres()
    verifier_catala(carrieres)
    verifier_moteur(carrieres)
    grille, _ = memoire.grille_du_cout()
    points = calculer_droits(carrieres, grille)
    verifier_service(points, grille)
    return carrieres, points


def ecrire(flux, carrieres, points):
    sortie = csv.writer(flux, lineterminator="\n")
    sortie.writerow((
        "profil", "generation", "annee", "mois", "nombre_annees_sam", "annees_plafonnees",
        "annees_avpf_retenues", "annees_sortantes", "annees_entrantes",
        "sam_avant_eur_courants", "sam_apres_eur_courants", "points_unifies",
        "point_effet_eur_courants", "agirc_arrco_mensuelle_effet_eur_2026",
        "agirc_arrco_versee_annee_depart_avant_eur_2026",
        "agirc_arrco_versee_annee_depart_apres_eur_2026"))
    for cle, c in sorted(carrieres.items(), key=lambda ligne: (ligne[1].annee, ligne[0])):
        d = points[cle]
        avant, apres = set(c.retenues_avant), set(c.retenues_apres)
        retenus = [s for s in c.salaires if s.annee in apres]
        sortie.writerow((
            c.code, c.generation, c.annee, c.mois, len(apres),
            len([s for s in retenus if s.revenu >= s.plafond * s.fraction_annee]),
            len([s for s in retenus if s.avpf]),
            " ".join(map(str, sorted(avant - apres))), " ".join(map(str, sorted(apres - avant))),
            f"{c.sam_avant:.2f}", f"{c.sam_apres:.2f}", f"{d.points:.6f}",
            f"{d.valeur_service:.9f}", f"{d.droit / 12:.2f}",
            f"{d.droit * (13 - d.mois) / 12:.2f}", f"{d.versement:.2f}"))


def impact(carrieres):
    """Écart en points de PIB à poids et choix de liquidation constants.

    Les 33 liquidations sont postérieures à l'ancrage et au raccord du
    minimum vieillesse. Leur part est proportionnelle à leur masse. Ces
    cas à taux plein ont une pension de base proportionnelle au SAM, y
    compris après surcote parentale. Conserver les autres droits acquis.
    """
    grille, population, revalo, poids, avenir, parts = grille_du_pic()
    demi = cout._DEMI_TRANCHE
    for an in (2035, 2038, 2045):
        w = poids(an)
        survies = cout._survies_alignees(grille, w, an)
        coeff = cout._coefficients_verses(revalo, an)
        for p in grille:
            for i in range(-demi, demi + 1):
                c = carrieres.get((p.code, p.generation + i))
                if c is None or c.annee > an:
                    continue
                personnes = (population.moyen(an - c.generation, an) * w[p.code]
                             * survies.get((p.code, p.generation, i), 1.0))
                facteur = personnes * p.completude(i) * 100 * parts[an] / avenir.service[an].masse
                sam = calendrier = 0.0
                for d in p.droits(i):
                    verse = d.versement(an, bool(p.mois), coeff)
                    if d.regime == "regime_general":
                        sam += verse * (1 - c.sam_avant / c.sam_apres)
                    elif revalo.regime_de_tete(d.regime) == "agirc_arrco":
                        ancien = d.versement(an, bool(p.mois)) * coeff(d.regime, d.annee)
                        calendrier += verse - ancien
                yield an, p.code, c.generation, sam * facteur, calendrier * facteur


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--impact", action="store_true", help="Effets par génération en points de PIB")
    args = options.parse_args()
    carrieres, points = verifier()
    if args.impact:
        sortie = csv.writer(sys.stdout, lineterminator="\n")
        sortie.writerow(("annee", "profil", "generation", "effet_sam_pt", "effet_calendrier_pt"))
        sortie.writerows(impact(carrieres))
    else:
        ecrire(sys.stdout, carrieres, points)
