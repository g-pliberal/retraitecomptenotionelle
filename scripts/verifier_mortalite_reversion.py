"""Vérifier la réversion par âge et attribuer l'écart de stock des 90 ans ou plus.

    python scripts/verifier_mortalite_reversion.py --attribution /tmp/attribution.csv

Les deux séries repartent de clôtures distinctes en 2020 et en 2024.
Le témoin est le calcul par âge et régime antérieur au changement de mortalité.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from decimal import Decimal
from fractions import Fraction
from math import sqrt
from pathlib import Path

import mortalite_reversion as mortalite
import reversion_autonome as sources
import reversion_regimes as modele
import verifier_flux_reversion as regimes
import verifier_reversion_autonome as autonome
import verifier_reversion_differee as differee
from extraire_reversion_drees import lire_drees
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.chargement import charger_serie_annuelle
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee
from verifier_calage_activite import _lire_csv
from verifier_flux_reversion import AGES, ANNEES, EFFECTIFS, MASSES, TOUS, _verifier

SOURCE = autonome.SOURCE.with_name("mortalite_reversion.catala_fr")
COMPTES = autonome.NOTE / "2026-12-30-mortalite-reversion.csv"
FLUX = autonome.NOTE / "2026-12-30-mortalite-flux.csv"
PYRAMIDE = autonome.NOTE / "2026-12-30-mortalite-ages.csv"
RETRO = autonome.NOTE / "2026-12-30-mortalite-controle.csv"
CONTROLE = range(2021, 2025)


def _calculer(champ, **donnees):
    sortie = subprocess.check_output(
        ["catala", "interpret", "--no-stdlib", "-s", champ, "-F", "json", "--input", "-", str(SOURCE)],
        input=json.dumps(donnees, default=str), text=True)
    return json.loads(sortie)


def interpreter(paires):
    lignes = _calculer("MortaliteReversion", paires=paires)["ecarts"]
    return [{k: Fraction(v) for k, v in ligne.items()} for ligne in lignes]


def prouver():
    """Prouver les identités et les bornes, sans supposer la justesse des paramètres."""
    import z3

    def preuve(nom, hypotheses, conclusions):
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(*hypotheses, z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Échec de la preuve de {nom}")

    n, a, e, d, n2, a2, e2, d2 = z3.Reals("n a e d n2 a2 e2 d2")
    fin = n+a+e-d
    apres = n2+a2+e2-d2
    domaine = [n >= d, d >= 0, e >= 0, a >= 0]
    preuve("l'attribution aux quatre composantes du stock des 90 ans ou plus",
           [*domaine, n2 >= d2, d2 >= 0, e2 >= 0, a2 >= 0],
           [fin >= a+e, apres >= a2+e2, apres-fin == (n2-n)+(a2-a)+(e2-e)+(d-d2)])
    preuve("le cumul sans double compte des stocks intermédiaires",
           [*domaine, n2 == fin, n2 >= d2, d2 >= 0, a2 >= 0, e2 >= 0],
           [apres == n+(a+a2)+(e+e2)-(d+d2)])

    # Les probabilités de survie sont positives ou nulles. La racine
    # géométrique est caractérisée par son carré et son signe.
    x, y, s, t = z3.Reals("x y s t")
    racine = [0 <= x, x <= y, y <= 1, s >= 0, s*s == x*y]
    preuve("les bornes du raccord géométrique en âge ou en année", racine,
           [x <= s, s <= y, 0 <= 1-s, 1-s <= 1, z3.Implies(x == y, s == x)])
    preuve("la monotonie de la survie à mi-âge",
           [*racine, t >= 0, t*t >= x*y], [t >= s])

    v, nouveaux, cloture, z = z3.Reals("v nouveaux cloture z")
    sorties = v+nouveaux-cloture
    preuve("les bornes des sorties implicites des veufs et veuves",
           [v > 0, nouveaux >= 0, nouveaux <= cloture, cloture <= v+nouveaux],
           [sorties/v >= 0, sorties/v <= 1, v-sorties+nouveaux == cloture])
    preuve("la non-identification des décès par deux stocks de veuvage",
           [v > 0, nouveaux >= 0, z > 0, sorties >= 0, sorties+z <= v],
           [v-(sorties+z)+(nouveaux+z) == cloture, (sorties+z)/v > sorties/v])

    k, h, q, r, w = z3.Reals("k h q r w")

    def risque(facteur, rapport):
        brut = facteur * rapport * q
        return z3.If(brut >= 1, 1, brut)

    p = risque(k, r)
    bornes = [k >= 0, r >= 0, q >= 0, q <= 1]
    preuve("le risque écrêté et le nombre de survivants", [*bornes, n >= 0],
           [p >= 0, p <= 1, n*(1-p) >= 0, n*p+n*(1-p) == n,
            z3.Implies(k*r*q >= 1, p == 1)])
    preuve("la monotonie par rapport au facteur de mortalité des veufs",
           [*bornes, w >= r], [risque(k, w) >= p])
    # Un groupe non terminal et un groupe déjà monotone de poids m.
    # Le cas des sorties forcées à 120 ans correspond à u = b = 1.
    m, u, b = z3.Reals("m u b")
    avant = n*p + m*u
    suivant = n*risque(h, r) + m*b
    preuve("la monotonie du cumul des sorties pendant le calage",
           [*bornes, h >= k, n >= 0, m >= 0, 0 <= u, u <= b, b <= 1],
           [0 <= avant, avant <= suivant, suivant <= n+m,
            z3.Implies(u == 1, suivant-avant == n*(risque(h, r)-p))])
    preuve("l'unicité sur une plage non saturée",
           [*bornes, h > k, r*q > 0, p < 1], [risque(h, r) > p])
    # Si un groupe dépasse son stock, lui attribuer toutes ses sorties
    # ne peut que relever le multiplicateur des expositions restantes.
    cible, exposition = z3.Reals("cible exposition")
    nouveau = (cible-n)/exposition
    preuve("la saturation définitive des groupes retirés du calage",
           [n > 0, exposition > 0, q > 0, k*q > 1, cible == k*(n*q+exposition)],
           [nouveau > k, nouveau*q > 1, n+nouveau*exposition == cible])
    preuve("la fermeture du bilan après répartition du reliquat",
           [n >= 0, m > 0, q > 0, cible > n, cible < n+m, exposition == m*q],
           [0 < nouveau*q, nouveau*q < 1, n+m*nouveau*q == cible])
    preuve("l'ajustement de la clôture de chacun des états matrimoniaux",
           [v >= 0, m >= 0, v+m > 0, n >= 0], [v*n/(v+m)+m*n/(v+m) == n])
    deces89, deces90, pertes = z3.Reals("deces89 deces90 pertes")
    rapport = (pertes-deces89)/deces90
    preuve("le retrait des décès attendus des 89 ans avant le calcul du rapport",
           [deces89 >= 0, deces90 > 0, pertes >= deces89],
           [rapport >= 0, deces89+rapport*deces90 == pertes,
            z3.Implies(pertes == deces89+deces90, rapport == 1)])
    preuve("la monotonie de la contribution annuelle à l'espérance de vie",
           [0 <= s, s <= t, t <= 1, 0 <= x, x <= y, y <= 1],
           [0 <= s*x, s*x <= t*y, (s+s*x)/2 <= (t+t*y)/2, (t+t*y)/2 <= 1])


def _survie(mort, age, an, sexe, exposants=None):
    """Utiliser uniquement les cellules à âges et millésimes entiers."""
    if age >= 119:
        return 0.

    def au_milieu(date):
        return sqrt(mort.survie_annuelle(age, date, sexe) * mort.survie_annuelle(age+1, date, sexe))

    if an != 2025:
        return au_milieu(an)
    return sqrt(au_milieu(2024)*au_milieu(2026)) ** exposants[sexe]


def _verifier_e60(sim, exposants):
    """Contrôler le raccord sur la population générale et aux anniversaires exacts."""
    chemin = sim.parametres.racine_donnees / "reference/mortalite/esperances_vie.csv"
    if not exposants or set(exposants) != {"F", "H"} or not all(v > 0 for v in exposants.values()):
        raise ValueError("Exposants de mortalité de 2025 manquants ou non positifs")
    table = sim.mortalite.survie_annuelle
    for s, k in exposants.items():
        e60 = charger_serie_annuelle(chemin, "valeur", interpolation="ponctuelle",
                                     filtre={"sexe": s, "mesure": "e60"})
        survies = [sqrt(table(a, 2024, s)*table(a, 2026, s)) for a in range(60, 120)]
        cumul = _calculer("Esperance", survies=[p**k for p in survies])["cumul"]
        cible = {"annees": e60(2025)}
        autonome._verifier((2025, s), cible, {"annees": cumul["annees"]})
        autonome._verifier((2025, s), cible, {"annees": mortalite.esperance(survies, k)})


def _verifier_transitions(sim, pop, etat):
    """Rapprocher le bilan des veufs des quatre états matrimoniaux, sans projection."""
    lignes = list(mortalite.transitions(sim, pop, etat))
    cles = {(an, sexe) for an in range(2006, 2020) for sexe in ("F", "H")}
    if len(lignes) != len(cles) or {(l["annee"], l["sexe"]) for l in lignes} != cles:
        raise ValueError("Grille des transitions matrimoniales incomplète ou dupliquée")
    profils = {an: mortalite.ages_eleves(sim.mortalite, pop, etat, an) for an in range(2006, 2020)}
    transitions = []
    for l in lignes:
        an, s = l["annee"], l["sexe"]
        p = _survie(sim.mortalite, 89, an, s)
        q = somme_ordonnee(x*_survie(sim.mortalite, a, an, s) for a, x in profils[an][s].items())
        survivants = {e: etat[an, 89, s, e]*p + etat[an, 90, s, e]*q for e in mortalite.ETATS}
        debut = etat[an, 89, s, "veuf"] + etat[an, 90, s, "veuf"]
        fin = etat[an+1, 90, s, "veuf"]
        reperes = dict(debut_89=debut, fin_90=fin, attendues=debut-survivants["veuf"],
                       attendues_89=etat[an, 89, s, "veuf"]*(1-p))
        _verifier((an, s), l, reperes)
        transitions.append(dict(**reperes, survivants_population=somme_ordonnee(survivants.values()),
                                fin_population=somme_ordonnee(etat[an+1, 90, s, e] for e in mortalite.ETATS),
                                nouveaux_veufs=l["nouveaux_veufs"]))
    resultats = _calculer("CalageMortalite", transitions=transitions, expositions=[])["veuvages"]
    rapports = {}
    for s in ("F", "H"):
        pertes, attendues = Fraction(), Fraction()
        for l, bilan in zip(lignes, resultats, strict=True):
            if l["sexe"] == s:
                _verifier((l["annee"], s), l, {k: bilan[k] for k in ("ajustement", "pertes")})
                pertes += Fraction(bilan["pertes_90"])
                attendues += Fraction(bilan["attendues_90"])
        rapports[s] = float(pertes/attendues)
    _verifier("rapports de mortalité", mortalite.rapports(lignes), rapports)
    return rapports


def verifier_calages():
    """Contrôler les fenêtres 2017–2020 et 2021–2024 et le raccord de 2025."""
    params = Parametres()
    racine = params.racine_donnees
    sim, pop = SimulateurDeDonnees(params), Population(racine)
    etat = sources._etat(racine)
    rapports = _verifier_transitions(sim, pop, etat)
    macro = racine / "reference/macro"
    pertes = {}
    for base in (2020, 2024):
        drees = lire_drees(macro / "reversion_drees.csv", fin=base)
        profil, profils = modele._profils(sim, etat, drees, base, pop, modele._jeunes(macro))
        ajustement = mortalite.preparer(sim, etat, drees, pop, base, profil, profils, mortalite.CENTRAL)
        _verifier(base, ajustement.loi.facteurs, rapports)
        annees = range(base-3, base+1)
        if set(profils) != set(annees) or set(ajustement.pertes) != {(an, s) for an in annees for s in rapports}:
            raise ValueError(f"Fenêtre de calage incorrecte en base {base}")
        exposants = ajustement.loi.hypothese.exposants
        if base == 2024:
            _verifier_e60(sim, exposants)
            profils[2025] = profil
        k = ajustement.coefficient
        expositions, controles = [], []
        for an, ages in profils.items():
            n = sources._effectifs(drees, an-1)
            for s, poids in ages.items():
                _verifier((an, s), {"poids": somme_ordonnee(poids.values())}, {"poids": 1})
                pertes[an, s] = Fraction()
                for a, p in poids.items():
                    survie = ajustement.loi.survie(sim.mortalite, k, a, an, s)
                    if not (0 <= survie <= 1 and p >= 0 and k > 0):
                        raise ValueError(f"Exposition ou survie invalide en {an} à {a} ans")
                    controles.append((an, s, a, survie))
                    expositions.append(dict(age=a, stock=n[s]*p, coefficient=k, rapport=rapports[s],
                                            survie_population=_survie(sim.mortalite, a, an, s, exposants)))
        bilans = _calculer("CalageMortalite", transitions=[], expositions=expositions)["bilans"]
        for (an, s, a, survie), bilan in zip(controles, bilans, strict=True):
            autonome._verifier((an, s, a), {"survie": survie}, {"survie": bilan["survie"]})
            pertes[an, s] += Fraction(bilan["sorties"])
        _verifier(base, ajustement.pertes, {cle: pertes[cle] for cle in ajustement.pertes})
        cible = somme_ordonnee(drees.stock[an-1]+drees.entrees[an]-drees.stock[an] for an in annees)
        _verifier(base, {"sorties": somme_ordonnee(pertes[cle] for cle in ajustement.pertes)}, {"sorties": cible})
    return pertes


def _pyramide_2024(racine):
    """Normaliser les parts arrondies du graphique 3 au sein de chaque sexe."""
    drees = lire_drees(racine / "reference/macro/reversion_drees.csv")
    n = {"F": drees.femmes[2024], "H": drees.hommes[2024]}
    parts = drees.pyramide
    poids = {s: somme_ordonnee(parts[s, a] for a in AGES) for s in n}
    echelle = drees.stock[2024] / somme_ordonnee(n.values())
    return {a: echelle * somme_ordonnee(n[s]*parts[s, a]/poids[s] for s in n) for a in AGES}


def verifier_retrospective(pyramide=PYRAMIDE, retro=RETRO, *, catala=True):
    """Contrôler aussi les colonnes du témoin et le retour aux euros courants."""
    n = regimes.verifier_retrospective(pyramide, retro, catala=catala)
    racine = Parametres().racine_donnees
    prix = charger_serie_annuelle(racine / "reference/macro/ipc_decembre.csv", "indice", interpolation="ponctuelle")
    depenses = DepensesRetraite(racine)
    ages = _pyramide_2024(racine)
    cles = {(str(an), str(a)) for an in CONTROLE for a in AGES}
    avant = _lire_csv(regimes.PYRAMIDE, ("annee", "age_min"), ("stock_fin",), cles)
    masses = {an: Fraction() for an in CONTROLE}
    with pyramide.open(encoding="utf-8", newline="") as fichier:
        for ligne in csv.DictReader(fichier):
            an, age = int(ligne["annee"]), int(ligne["age_min"])
            cle = ligne["annee"], ligne["age_min"]
            _verifier(cle, {"stock_fin_avant": Fraction(ligne["stock_fin_avant"])},
                      {"stock_fin_avant": avant[cle]["stock_fin"]})
            masses[an] += Fraction(ligne["masse_fin_meur"])
            if an == 2024:
                _verifier(cle, {"stock_fin_drees": Fraction(ligne["stock_fin_drees"])},
                          {"stock_fin_drees": ages[age]})
            elif ligne["stock_fin_drees"]:
                raise ValueError(f"Pyramide DREES de fin 2024 utilisée en {an}")

    annees = {(str(an),) for an in CONTROLE}
    champs = ("entrees_apres", "sorties_apres", "stock_apres", "masse_apres_meur")
    anciens = _lire_csv(regimes.RETRO, ("annee",), champs, annees)
    correspondance = {k.replace("apres", "avant"): k for k in champs}
    controles = _lire_csv(retro, ("annee",), (*correspondance, "masse_drees_meur", "masse_apres_meur"), annees)
    for an in CONTROLE:
        repere = {k: anciens[str(an),][v] for k, v in correspondance.items()}
        _verifier(an, controles[str(an),], dict(**repere, masse_drees_meur=depenses.reversion(an),
                  masse_apres_meur=masses[an]*prix(an)/prix(2020)))
    return n


def verifier_comptes(chemin=COMPTES, temoin=regimes.COMPTES):
    """Relier le nouveau calcul au témoin par caisse, puis aux contrôles précédents."""
    regimes.verifier_comptes(temoin)
    autonome.verifier_comptes(chemin, temoin, temoin_autonome=True)
    cles = {(str(an),) for an in ANNEES}
    champs = differee.FLUX + differee.BILAN + differee.PROJECTION + differee.COMPARAISON
    lignes = _lire_csv(chemin, ("annee",), champs + ("stock_debut", "survivants", "sorties",
                       "stock_avant", "sorties_avant", "entrees_avant", "part_reversion_avant"), cles)
    anciens = _lire_csv(temoin, ("annee",), ("ancrage_meur", "part_reversion", "stock_fin",
                       "stock_debut", "survivants", "entrees"), cles)
    flux, comptes = [], []
    precedent = None
    for an in ANNEES:
        l, ancien = lignes[str(an),], anciens[str(an),]
        differee._verifier_attente(an, l, precedent)
        precedent = l["attente_fin"]
        _verifier(an, l, dict(sorties=l["stock_debut"]-l["survivants"], stock_avant=ancien["stock_fin"],
                  entrees_avant=ancien["entrees"], sorties_avant=ancien["stock_debut"]-ancien["survivants"],
                  part_reversion_avant=ancien["part_reversion"]))
        flux.append({k: l[k] for k in differee.FLUX})
        comptes.append(dict(ancrage_precedent_meur=ancien["ancrage_meur"],
                            part_precedente=ancien["part_reversion"],
                            **{k: l[k] for k in differee.PROJECTION}))
    calcul = differee.interpreter(flux=flux, comptes=comptes)
    for an, bilan, comparaison in zip(ANNEES, calcul["bilans"], calcul["comparaisons"], strict=True):
        _verifier(an, lignes[str(an),], {**bilan, **comparaison})
    return len(comptes)


def _nationaux(chemin, annees):
    """Sélectionner la tranche ouverte après contrôle des passages et des reports."""
    projection = annees == ANNEES
    if projection:
        cles = {(str(an), c, str(a)) for an in annees for c in regimes.POSTES for a in AGES}
        lignes = _lire_csv(chemin, ("annee", "caisse", "age_min"), EFFECTIFS + MASSES, cles)
        origine = _pyramide_2024(Parametres().racine_donnees)
    else:
        cles = {(str(an), str(a)) for an in annees for a in AGES}
        lignes = _lire_csv(chemin, ("annee", "age_min"), EFFECTIFS + MASSES, cles)
    ouverts = {}
    precedent = None
    for an in annees:
        cle = (str(an), TOUS) if projection else (str(an),)
        tranches = [lignes[(*cle, str(a))] for a in AGES]
        regimes._verifier_tranches((an, TOUS), tranches, precedent)
        if projection and precedent is None:
            for a, l in zip(AGES, tranches, strict=True):
                _verifier((an, a), l, {"stock_debut": origine[a]})
        ouverts[an] = tranches[-1]
        precedent = tranches
    return ouverts


def attribuer(annees, avant, apres):
    """Comparer chaque exercice et chaque cumul avec le même stock final exporté."""
    paires, reperes = [], []
    for unite, colonnes in (("personnes", EFFECTIFS), (f"meur_{annees[0]-1}", MASSES)):
        debut, sorties, passages, _, entrees, fin = colonnes
        cumuls = {}
        for an in annees:
            flux = {}
            for version, l in (("avant", avant[an]), ("apres", apres[an])):
                f = dict(initial=l[debut], passages=l[passages], entrees=l[entrees], sorties=l[sorties])
                flux[version] = f
                if an == annees[0]:
                    cumuls[version] = f.copy()
                else:
                    for k in ("passages", "entrees", "sorties"):
                        cumuls[version][k] += f[k]
            bilan = dict(fin_avant=avant[an][fin], fin_apres=apres[an][fin],
                         variation=apres[an][fin]-avant[an][fin])
            for mode, origine, paire in (("annuel", an, flux), ("cumul", annees[0], cumuls)):
                paires.append({k: v.copy() for k, v in paire.items()})
                reperes.append((dict(annee=an, unite=unite, mode=mode, debut=origine), bilan))

    lignes = []
    for (cle, bilan), ecart in zip(reperes, interpreter(paires), strict=True):
        _verifier(cle, ecart, bilan)
        if ecart["variation"] != ecart["fin_apres"] - ecart["fin_avant"]:
            raise AssertionError(f"Décomposition inexacte pour {cle}")
        lignes.append({**cle, **ecart})
    return lignes


def verifier_variations(pyramide=PYRAMIDE, flux=FLUX):
    resultats = []
    for annees, avant, apres in ((CONTROLE, regimes.PYRAMIDE, pyramide),
                                 (ANNEES, regimes.FLUX, flux)):
        resultats.extend(attribuer(annees, _nationaux(avant, annees), _nationaux(apres, annees)))
    return resultats


def exporter(chemin, lignes):
    with chemin.open("w", encoding="utf-8", newline="") as fichier:
        sortie = csv.DictWriter(fichier, fieldnames=tuple(lignes[0]), lineterminator="\n")
        sortie.writeheader()
        for ligne in lignes:
            # Les quatre contributions sont des sommes de décimaux du CSV.
            # Préserver leur précision à l’export évite un second arrondi binaire.
            sortie.writerow({k: Decimal(v.numerator)/v.denominator if isinstance(v, Fraction) else v
                             for k, v in ligne.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comptes", type=Path, default=COMPTES)
    parser.add_argument("--flux", type=Path, default=FLUX)
    parser.add_argument("--ages", type=Path, default=PYRAMIDE)
    parser.add_argument("--controle", type=Path, default=RETRO)
    parser.add_argument("--attribution", type=Path, help="exporter les écarts signés des 90 ans et plus")
    args = parser.parse_args()
    autonome.prouver()
    differee.prouver()
    regimes.prouver()
    prouver()
    print("Z3 a vérifié les 32 propriétés antérieures et quinze propriétés supplémentaires.")
    pertes = verifier_calages()
    print("Catala a vérifié 28 transitions matrimoniales, les deux calages et le raccord de 2025.")
    n = verifier_retrospective(args.ages, args.controle)
    print(f"Catala a vérifié les {n} cellules de la rétrospective 2021–2024.")
    n = regimes.verifier_flux(args.flux, args.comptes)
    print(f"Catala a vérifié {n} cellules et {n//len(AGES)} bilans annuels.")
    comptes = _lire_csv(args.comptes, ("annee",), ("sorties",), {(str(an),) for an in ANNEES})
    _verifier(2025, comptes["2025",], {"sorties": pertes[2025, "F"] + pertes[2025, "H"]})
    n = verifier_comptes(args.comptes)
    print(f"Catala a vérifié les {n} comptes de dépenses et les écarts au COR.")
    lignes = verifier_variations(args.ages, args.flux)
    print(f"Catala a vérifié {len(lignes)} décompositions pour les 90 ans et plus.")
    if args.attribution:
        exporter(args.attribution, lignes)


if __name__ == "__main__":
    main()
