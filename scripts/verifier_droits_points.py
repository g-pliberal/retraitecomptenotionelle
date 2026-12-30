"""Recalculer les acquisitions et les pensions Agirc-Arrco du privé.

    python scripts/verifier_droits_points.py

L'audit porte sur onze départs par profil entre 2035 et 2045. Le relevé
JavaScript et les droits en euros de la grille sont deux sorties distinctes.
Catala ne reçoit ni les points du relevé ni les montants de la grille.
"""
from __future__ import annotations

import csv
import json
import subprocess
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import isclose
from pathlib import Path

from retraite_notionnelle import pont
from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "agirc_arrco" / "droits.catala_fr"
PROFILS = ("cadre", "salaire_moyen", "carriere_interrompue")
ANNEES = range(2035, 2046)
UNIFIE = "agirc_arrco"


@dataclass(frozen=True)
class DroitsPoints:
    """Points unifiés et pensions annuelles en euros constants à la liquidation.

    La valeur de service est le tarif en euros courants du mois d'ouverture.
    Le versement de l'année du départ tient compte du relèvement de novembre.
    """

    annee: int
    mois: int
    points: float
    points_observes: float
    points_par_regime: dict[str, float]
    valeur_service: float
    droit: float
    droit_observe: float
    versement: float


def _series(fichier, cle, champ):
    resultat = defaultdict(dict)
    with (RACINE_DONNEES / "reference" / "regimes" / fichier).open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(l for l in flux if not l.startswith("#")):
            resultat[ligne["regime"], ligne[cle]][int(ligne["annee"])] = Fraction(ligne[champ])
    return resultat


class _Baremes:
    """Relire les séries sources, sans passer par les périodes du catalogue."""

    def __init__(self, macro):
        tarifs = _series("valeurs_point.csv", "mesure", "valeur")
        self.series = tarifs | _series("taux_moyens_agirc_arrco.csv", "assiette", "taux")
        # COR de juin 2026, p. 61. La valeur de service de novembre suit le
        # salaire de l'année et l'achat de janvier celui de l'année passée.
        for achat in (True, False):
            serie = tarifs[UNIFIE, "salaire_reference" if achat else "valeur_service"]
            for an in range(max(serie) + 1, ANNEES.stop + 1):
                indice = an - 1 if achat else an
                salaire = Fraction(str(macro.salaire_moyen(indice)))
                retrait = 86 if an >= 2038 else (0 if achat else 116)
                serie[an] = serie[an - 1] * (1 + salaire - Fraction(retrait, 10_000))

    def valeur(self, caisse, champ, an):
        serie = self.series[caisse, champ]
        return serie[max(a for a in serie if a <= an)]

    def cotisation(self, l, cadre):
        an = l.annee
        # Seules les deux premières tranches interviennent ici. Au-delà,
        # il faudrait notamment distinguer les points de tranche C d'avant 2016.
        limite = 8 if an >= 2019 else (4 if cadre else 3)
        if not (0 <= l.revenu <= limite * l.plafond * l.fraction_annee and l.quotite == 1):
            raise ValueError(f"Salaire ou quotité hors du champ du contrôle en {an}")
        garantie = 0
        if an >= 2019:
            bas = haut = UNIFIE
            taux_haut = Fraction(17, 100)
        elif cadre:
            bas, haut = "arrco", "agirc"
            taux_haut = self.valeur(haut, "tranche_b", an)
            # La garantie Agirc publiée est le forfait appelé pour 16 %.
            garantie = (self.valeur(haut, "cotisation_garantie", an)
                        / self.valeur(haut, "taux_appel", an)
                        * min(1, taux_haut / Fraction(16, 100)) * Fraction(l.fraction_annee))
        else:
            bas = haut = "arrco"
            taux_haut = self.valeur("arrco_tranche_2", "tranche_2_arrco", an)
        return dict(annee=an, revenu=str(Fraction(l.revenu)), plafond=str(Fraction(l.plafond)),
                    fraction=str(Fraction(l.fraction_annee)), cotisee=l.cotisations_versees,
                    taux_bas=str(self.valeur(bas, "tranche_1", an)), taux_haut=str(taux_haut),
                    achat_bas=str(self.valeur(bas, "salaire_reference", an)),
                    achat_haut=str(self.valeur(haut, "salaire_reference", an)),
                    garantie=str(garantie))

    def entree(self, carriere):
        cadre = carriere.code == "cadre"
        return dict(cadre=cadre, mois_depart=carriere.mois,
                    lignes=[self.cotisation(l, cadre) for l in carriere.salaires],
                    janvier=str(self.valeur(UNIFIE, "valeur_service", carriere.annee - 1)),
                    novembre=str(self.valeur(UNIFIE, "valeur_service", carriere.annee)))


def _catala(entrees):
    sortie = subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "DroitsPoints", "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(dict(carrieres=entrees)), text=True)
    return json.loads(sortie)["controles"]


def _verifier(cle, mesure, calcule, observe):
    if not isclose(calcule, observe, rel_tol=1e-12, abs_tol=1e-9):
        raise AssertionError(f"{cle}, {mesure}, Catala {float(calcule)}, moteur {observe}")


def _comparer(cle, c, entree, controle, releve, droits, prix):
    """Comparer par année et par lignée, puis en euros à la date d'effet."""
    credits = defaultdict(Fraction)
    for salaire, ligne in zip(c.salaires, controle["credits"], strict=True):
        an = salaire.annee
        bas = haut = UNIFIE
        if an < 2019:
            bas = "arrco"
            haut = "agirc" if entree["cadre"] else "arrco_tranche_2"
        credits[an, bas] += Fraction(ligne["bas"])
        credits[an, haut] += Fraction(ligne["haut"])
    observes = defaultdict(float)
    for regime, annee, points, _ in releve:
        # Le relevé a déjà converti l'Arrco de 1999. L'Agirc y reste en
        # points Agirc jusqu'au calcul de la pension à la date d'effet.
        observes[annee, regime] += points * (0.347791548 if regime == "agirc" else 1)
    par_regime = defaultdict(Fraction)
    for an, regime in sorted(credits.keys() | observes.keys()):
        _verifier(cle, f"{regime} {an}", credits[an, regime], observes[an, regime])
        par_regime[regime] += credits[an, regime]
    valeur = Fraction(entree["janvier" if c.mois < 11 else "novembre"])
    pensions = defaultdict(float)
    for d in droits:
        if d.regime == "regime_general":
            continue
        if (d.annee, d.mois) != (c.annee, c.mois):
            raise AssertionError(f"{cle}, date de liquidation inattendue pour {d.regime}")
        pensions[d.regime] += d.montant
    for regime in sorted(par_regime.keys() | pensions.keys()):
        _verifier(cle, f"{regime} en euros", float(par_regime[regime] * valeur) * prix,
                  pensions[regime])
    droit = float(Fraction(controle["annuel"])) * prix
    observe = somme_ordonnee(pensions.values())
    _verifier(cle, "pension annuelle", droit, observe)
    return DroitsPoints(c.annee, c.mois, float(somme_ordonnee(par_regime.values())),
                        somme_ordonnee(observes.values()),
                        {k: float(v) for k, v in par_regime.items() if v},
                        float(valeur), droit, observe, float(Fraction(controle["verse"])) * prix)


def _liquidations(grille, cle):
    from retraite_notionnelle.cout import _DEMI_TRANCHE

    code, generation = cle
    p, = (p for p in grille if p.code == code and abs(p.generation - generation) <= _DEMI_TRANCHE)
    droits = p.droits(generation - p.generation)
    if not droits:
        raise AssertionError(f"{cle}, aucun droit individuel dans la grille")
    return droits


def calculer_droits(carrieres=None, grille=None) -> dict[tuple[str, int], DroitsPoints]:
    """Contrôler et rendre les droits par profil et génération de naissance."""
    if carrieres is None:
        if __package__:
            from .verifier_salaires import calculer_carrieres
        else:
            from verifier_salaires import calculer_carrieres
        carrieres = calculer_carrieres()
    if grille is None:
        from retraite_notionnelle import memoire
        grille, _ = memoire.grille_du_cout(Parametres())
    attendus = {(code, an) for code in PROFILS for an in ANNEES}
    if (len(carrieres) != len(attendus)
            or any(cle != (c.code, c.generation) for cle, c in carrieres.items())
            or {(c.code, c.annee) for c in carrieres.values()} != attendus):
        raise ValueError("Il faut un départ par profil et par année de 2035 à 2045")

    moteur = SimulateurDeDonnees(Parametres()).pour_la_projection()
    baremes = _Baremes(moteur.macro)
    appels = {str(cle): ("releve.construire.droits.points", pont.MOTEUR, c.source)
              for cle, c in carrieres.items()}
    releves, echecs = pont.droit(appels, moteur.parametres)
    if echecs:
        raise ValueError(echecs)
    entrees = [baremes.entree(c) for c in carrieres.values()]
    controles = _catala(entrees)
    resultat = {}
    for (cle, c), entree, controle in zip(carrieres.items(), entrees, controles, strict=True):
        droits = _liquidations(grille, cle)
        prix = moteur.macro.coefficient_prix(c.annee, moteur.parametres.annee_euros_constants)
        resultat[cle] = _comparer(cle, c, entree, controle, releves[str(cle)], droits, prix)
    return resultat


def verifier_service(lignes, grille):
    """Confronter les montants versés à l'ouverture et en année pleine commune."""
    from retraite_notionnelle.cout import RevalorisationServie, _coefficients_verses

    moteur = SimulateurDeDonnees(Parametres()).pour_la_projection()
    fin = ANNEES.stop
    revalo = RevalorisationServie(moteur, ANNEES.start, fin)
    coefficients = {an: _coefficients_verses(revalo, an) for an in range(ANNEES.start, fin + 1)}
    baremes = _Baremes(moteur.macro)
    janvier = baremes.valeur(UNIFIE, "valeur_service", fin - 1)
    novembre = baremes.valeur(UNIFIE, "valeur_service", fin)
    prix = moteur.macro.coefficient_prix(fin, moteur.parametres.annee_euros_constants)
    moyenne = float((10 * janvier + 2 * novembre) / 12) * prix
    for cle, ligne in lignes.items():
        droits = _liquidations(grille, cle)
        for an, montant in ((ligne.annee, ligne.versement), (fin, ligne.points * moyenne)):
            observe = somme_ordonnee(d.versement(an, False, coefficients[an]) for d in droits
                                      if d.regime != "regime_general")
            _verifier(cle, f"service de {an}", montant, observe)


def prouver_droits():
    """Chercher un contre-exemple aux assiettes et à la pondération de novembre."""
    import z3

    salaire, plafond = z3.Reals("salaire plafond")
    bas = z3.If(salaire <= plafond, salaire, plafond)
    haut = salaire - bas
    s = z3.Solver()
    s.add(plafond > 0, salaire >= 0, salaire <= 8 * plafond)
    s.add(z3.Or(bas < 0, haut < 0, haut > 7 * plafond, bas + haut != salaire,
                z3.And(haut > 0, bas != plafond)))
    if s.check() != z3.unsat:
        raise AssertionError("Z3 ne valide pas la partition des assiettes")

    # La somme des mois servis est comparée à sa formule fermée, pour tout
    # mois d'ouverture et tous montants avant et après le 1er novembre.
    debut = z3.Int("debut")
    avant, apres = z3.Reals("avant apres")
    calendrier = z3.Sum([z3.If(debut <= m, avant if m < 11 else apres, 0)
                         for m in range(1, 13)])
    anciens = z3.If(debut < 11, 11 - debut, 0)
    nouveaux = z3.If(debut < 11, 2, 13 - debut)
    s = z3.Solver()
    s.add(debut >= 1, debut <= 12, avant > 0, apres > 0)
    s.add(z3.Or(anciens + nouveaux != 13 - debut,
                calendrier / 12 != (anciens * avant + nouveaux * apres) / 12))
    if s.check() != z3.unsat:
        raise AssertionError("Z3 ne valide pas le partage du service au 1er novembre")

    # Pour les naissances étalées, prouver mois par mois le nombre de
    # cohortes mensuelles qui touchent le tarif en vigueur, novembre compris.
    paiement, an = z3.Ints("paiement an")
    rang = 12 * an + paiement
    servis = z3.Sum([z3.If(debut + naissance - 1 <= rang, 1, 0)
                     for naissance in range(1, 13)])
    nombre = rang - debut + 1
    s = z3.Solver()
    s.add(debut >= 1, debut <= 12, paiement >= 1, paiement <= 12, an >= 0)
    s.add(servis != z3.If(nombre < 0, 0, z3.If(nombre > 12, 12, nombre)))
    if s.check() != z3.unsat:
        raise AssertionError("Z3 ne valide pas l'étalement des naissances")


def main():
    from retraite_notionnelle import memoire

    prouver_droits()
    grille, _ = memoire.grille_du_cout(Parametres())
    lignes = calculer_droits(grille=grille)
    verifier_service(lignes, grille)
    ecart = max(abs(d.droit - d.droit_observe) for d in lignes.values())
    print(f"Catala a contrôlé les points et les droits de {len(lignes)} carrières. "
          f"Écart maximal de {ecart:.3g} € par an.")
    print("Les versements concordent l'année de la liquidation et en 2046.")
    print("Z3 a vérifié la partition des tranches et les mois servis au tarif de novembre.")


if __name__ == "__main__":
    main()
