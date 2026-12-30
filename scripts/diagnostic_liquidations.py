"""Comparer la pension de la génération centrale et les droits des partants.

    python scripts/diagnostic_liquidations.py
    python scripts/diagnostic_liquidations.py --csv
    python scripts/diagnostic_liquidations.py --cor

Le CSV détaille la grille de janvier, en euros constants par an, avant
complétude. Seul « effet » est une masse, sur la première année civile, à
effectifs et calage antérieurs. Le COR ne fournit pas ces montants individuels.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import astuple, dataclass, fields, replace
from statistics import mean

from diagnostic_comportements import sans_comportements
from retraite_notionnelle import cout, memoire
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.population import CohortesServies, Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

ANNEES = range(2035, 2046)


@dataclass(frozen=True)
class Ligne:
    """Un profil, une génération et un régime après regroupement des lignées."""

    profil: str
    generation: int
    centre: int
    annee: int
    mois: int
    age_mois: int
    regime: str
    annee_effet: int
    mois_effet: int
    ancien: float
    annuel: float
    ouverte: float
    surestimation: float
    sous_estimation: float
    completude: float
    effectif: float
    effet: float


def par_caisse(p, i, revalo, effectif):
    """Conserver aussi les caisses présentes d'un seul côté de la comparaison."""
    generation = p.generation + i
    an = p.liquidation(i)
    mois = p.calendrier[i + cout._DEMI_TRANCHE]
    droits = p.droits(i)
    if droits is None:
        raise ValueError(f"Liquidation manquante pour {p.code} en {generation}")
    ancien, annuel, dates = defaultdict(float), defaultdict(float), {}
    for regime, part in p.parts_regimes.items():
        # En répartition, la part RAFP est indiquée en sus du total.
        if regime != "rafp" and part > 0:
            ancien[revalo.regime_de_tete(regime)] += p.pensions["actuel"] * part
    for droit in droits:
        regime = revalo.regime_de_tete(droit.regime)
        date = droit.annee, droit.mois
        if dates.setdefault(regime, date) != date:
            raise ValueError(f"Plusieurs dates pour {p.code}, {generation}, {regime}")
        annuel[regime] += droit.montant
    completude = p.completude(i)
    for regime in sorted(ancien.keys() | annuel.keys()):
        avant, apres = ancien[regime], annuel[regime]
        a, m = dates.get(regime, (an, mois))
        ouverte = apres if (a, m) == (an, mois) else 0.0
        variation = apres * (13 - m if a == an else 0) - avant * (13 - mois)
        yield Ligne(p.code, generation, p.generation, an, mois, 12 * (an - generation) + mois - 1,
                    regime, a, m, avant, apres, ouverte, max(avant - ouverte, 0.0),
                    max(ouverte - avant, 0.0), completude, effectif,
                    variation * completude * effectif / 12)


def calculer_lignes():
    parametres = Parametres()
    s = SimulateurDeDonnees(parametres)
    grille, _ = memoire.grille_du_cout(parametres)
    demi = cout._DEMI_TRANCHE
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - demi, cout.HORIZON)
    # Le recalage de l'année de référence fait partie du calcul complet
    # de la part de PIB. Ici l'on isole la variation des droits à poids fixes.
    ancienne = [replace(p, liquidations=()) for p in grille]
    population = CohortesServies(Population(parametres.racine_donnees), s.mortalite)
    tetes = cout._tetes_par_poids(ancienne, population)
    bruts = cout._ponderation(s, "effectifs", GRILLE_DU_COUT, tetes=tetes)
    poids = cout._poids_par_groupe(
        bruts, ancienne, population, revalo, ComptesRetraite(parametres.racine_donnees).decomposition,
        DepensesRetraite(parametres.racine_donnees), s.effectifs, tetes, prorata=True)
    for an in ANNEES:
        parts = poids(an)
        survies = cout._survies_alignees(ancienne, parts, an)
        for p in grille:
            for i in range(-demi, demi + 1):
                if p.liquidation(i) == an:
                    part = parts.get(p.code, 0.0) * survies.get((p.code, p.generation, i), 1.0)
                    effectif = population.moyen(an - p.generation - i, an) * part
                    yield from par_caisse(p, i, revalo, effectif)


def pensions_moyennes(lignes):
    """Pensions mensuelles par partant à structure constante, après complétude."""
    effectifs = {}
    avant, apres = [], []
    for l in lignes:
        # Compter une seule fois la personne et toutes ses pensions.
        effectifs[l.profil, l.generation] = l.effectif
        poids = l.effectif * l.completude / 12
        avant.append(l.ancien * poids)
        apres.append(l.ouverte * poids)
    total = somme_ordonnee(effectifs.values())
    return somme_ordonnee(avant) / total, somme_ordonnee(apres) / total


def resumer(lignes, champ):
    """Écart mensuel moyen des cas et écart cumulé de dépense en millions."""
    groupes = defaultdict(lambda: defaultdict(float))
    effets = defaultdict(list)
    for l in lignes:
        cle = getattr(l, champ)
        groupes[cle][l.profil, l.generation] += (l.ancien - l.ouverte) / 12
        effets[cle].append(l.effet)
    for cle, cas in sorted(groupes.items()):
        yield cle, len(cas), mean(cas.values()), somme_ordonnee(effets[cle]) / 1e6


def _a_date_unique(p):
    """Étape intermédiaire. Changer les montants seuls, à la date du premier départ."""
    def une_date(i, droits):
        if droits is None:
            return None
        return tuple(replace(d, annee=p.liquidation(i), mois=p.calendrier[i + cout._DEMI_TRANCHE])
                     for d in droits)

    return replace(p, liquidations=tuple(
        une_date(i, droits) for i, droits in enumerate(p.liquidations, -cout._DEMI_TRANCHE)))


def comparer_cor(*, durees=True):
    """Effets en points de PIB à choix de liquidation fixes et recalage en 2024."""
    parametres = Parametres()
    s = SimulateurDeDonnees(parametres)
    grille, _ = memoire.grille_du_cout(parametres)
    avenir = sans_comportements()
    cor = ComptesRetraite(parametres.racine_donnees)
    population = CohortesServies(Population(parametres.racine_donnees), s.mortalite)
    revalo = cout.RevalorisationServie(s.pour_la_projection(),
                                       min(p.annee_liquidation for p in grille) - cout._DEMI_TRANCHE,
                                       cout.HORIZON)

    def variante(pensionnes):
        servir = cout._service_comparable(
            s, pensionnes, population, revalo, cor.decomposition, DepensesRetraite(parametres.racine_donnees),
            cas_types=GRILLE_DU_COUT, ponderation="effectifs", effectifs=s.effectifs,
            ajuster_durees=durees, comportements=False)
        # Le bilan en années entières est commun aux trois variantes.
        # Remplacer le numérateur du rapport de masses, référence comprise.
        service = {an: servir(an) for an in avenir.service}
        rapport = {an: valeur * service[an].masse / avenir.service[an].masse
                   for an, valeur in avenir.rapport_service.items()}
        return replace(avenir, service=service, rapport_service=rapport).parts_pib_champ_cor(cor)

    ancien = variante([replace(p, liquidations=()) for p in grille])
    cohortes = variante([_a_date_unique(p) for p in grille])
    actuel = avenir.parts_pib_champ_cor(cor) if durees else variante(grille)
    for an, part in actuel.items():
        cible = cor.depense(an)
        yield (an, 100 * cible, 100 * (ancien[an] - cible),
               100 * (cohortes[an] - ancien[an]), 100 * (part - cohortes[an]), 100 * (part - cible))


def afficher_cor():
    print("Année   COR (%)   Écart avant   Génération   Date par caisse   Écart après")
    # La note sur les liquidations précède le redressement des durées.
    resultats = list(comparer_cor(durees=False))
    for an, cor, avant, generation, calendrier, apres in resultats:
        print(f"{an}   {cor:7.4f}  {avant:+12.5f}  {generation:+11.5f}  {calendrier:+15.5f}  {apres:+12.5f}")
    for annees in (ANNEES, range(resultats[0][0], resultats[-1][0] + 1)):
        avant, apres = (mean(abs(r[i]) for r in resultats if r[0] in annees) for i in (2, 5))
        print(f"Écart absolu moyen {annees[0]}–{annees[-1]} de {avant:.5f} à {apres:.5f} point de PIB.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--cor", action="store_true", help="Effets successifs en points de PIB")
    options.add_argument("--csv", action="store_true", help="Détail annuel en euros constants")
    args = parser.parse_args()
    if args.cor:
        afficher_cor()
        return
    lignes = list(calculer_lignes())
    if args.csv:
        sortie = csv.writer(sys.stdout, lineterminator="\n")
        sortie.writerow(f.name for f in fields(Ligne))
        sortie.writerows(astuple(l) for l in lignes)
        return
    avant, apres = pensions_moyennes(lignes)
    print(f"Pension moyenne pondérée du premier mois, de {avant:.2f} à {apres:.2f} €.")
    for champ in ("regime", "profil", "annee"):
        print(f"{champ:38}  cas  ancien − ouvert (€/mois)  effet (M€)")
        for cle, n, ecart, effet in resumer(lignes, champ):
            print(f"{str(cle):38} {n:4} {ecart:24.2f} {effet:11.2f}")


if __name__ == "__main__":
    main()
