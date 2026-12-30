"""Rejouer les parts de profils et les écarts des six systèmes avec Catala et Z3.

    python scripts/verifier_agregation_constante.py [resultats.csv]

Les montants des deux grilles viennent de calculs distincts. Le bilan publié
sert de témoin supplémentaire pour les scénarios qu'il détaille. L'archive
de l'audit conserve les écarts du calcul antérieur sur le champ du COR.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from fractions import Fraction
from math import isclose
from pathlib import Path

import grille_large as grille
from retraite_notionnelle.castypes import GRILLE_DU_COUT, parts_des_caisses
from retraite_notionnelle.cout import SCENARIOS
from retraite_notionnelle.donnees.equilibre import ComptesRetraite

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs" / "mesures" / "197"
CSV = NOTE / "2026-12-30-agregation-constante.csv"
SOURCE = RACINE / "catala" / "representativite" / "agregation_constante.catala_fr"
ANNEES = range(2025, 2071)
CHAMPS = ("pib", "depense_nationale", "depense_avant", "depense_apres",
          "solde_national", "solde_avant", "solde_apres", "cor_pct_pib",
          "modele_national_pct_pib", "modele_avant_pct_pib", "modele_apres_pct_pib")
TOLERANCE_PT = 1e-9


def lire(flux):
    """Exiger toutes les clés et des rationnels finis, y compris pour l'avant."""
    lignes = {}
    table = csv.DictReader(flux)
    colonnes = table.fieldnames or []
    if len(set(colonnes)) != len(colonnes) or not {"annee", "scenario", *CHAMPS}.issubset(colonnes):
        raise ValueError("Colonnes absentes ou en double")
    for ligne in table:
        if None in ligne or None in ligne.values():
            raise ValueError(f"Ligne {table.line_num} de longueur incorrecte")
        cle = int(ligne["annee"]), ligne["scenario"]
        if cle in lignes:
            raise ValueError(f"{cle} en double")
        compte = {k: Fraction(ligne[k]) for k in CHAMPS}
        if compte["pib"] <= 0 or any(v < 0 for k, v in compte.items() if not k.startswith("solde")):
            raise ValueError(f"{cle}, PIB ou dépense hors domaine")
        lignes[cle] = compte
    attendu = {(a, s) for a in ANNEES for s, _ in SCENARIOS}
    if lignes.keys() != attendu:
        raise ValueError(f"Couples année-scénario manquants ou inattendus {lignes.keys() ^ attendu}")
    return lignes


def interpreter(profils, comptes):
    sortie = subprocess.check_output(
        ["catala", "interpret", "--no-stdlib", "-s", "Agregation", "-F", "json", "--input", "-", str(SOURCE)],
        input=json.dumps(dict(profils=profils, comptes=comptes), default=str), text=True)
    return json.loads(sortie)


def verifier_effectifs(simulateur):
    """Rapprocher les deux effectifs bruts, avant les diviseurs de têtes."""
    parts = parts_des_caisses(GRILLE_DU_COUT)
    pseudo, retraites, cotisants = grille.pseudo(grille.reference())
    repartis = (grille.EffectifsRepartis(simulateur.effectifs, retraites),
                grille.EffectifsRepartis(simulateur.cotisants, cotisants))
    par_code = {c.code: c.caisses for c in pseudo}
    if len(par_code) != len(pseudo) or set(par_code) != {c.code for c in GRILLE_DU_COUT}:
        raise ValueError("Grilles de profils différentes")
    profils, attendus = [], []
    for an in ANNEES:
        for cas in GRILLE_DU_COUT:
            caisse, = par_code[cas.code]
            attendus.append((an, cas.code, *(e.effectif(caisse, an) for e in repartis)))
            profils.append(dict(caisses=[
                dict(part=Fraction(parts[cas.code, c]),
                     retraites=Fraction(simulateur.effectifs.effectif(c, an)),
                     cotisants=Fraction(simulateur.cotisants.effectif(c, an))) for c in cas.caisses]))
    effectifs = interpreter(profils, [])["effectifs"]
    for (an, code, r, c), lu in zip(attendus, effectifs, strict=True):
        for k, attendu in (("retraites", r), ("cotisants", c)):
            if not isclose(Fraction(lu[k]), attendu, rel_tol=1e-12, abs_tol=1e-12):
                raise AssertionError(f"{an}, {code}, {k} des pseudo-caisses incompatibles")
    return len(effectifs)


def verifier_comptes(lignes, cor):
    """La grille nationale comprend aussi les deux prospectifs absents du JSON."""
    bilan = json.loads((RACINE / "data/derive/agregats.json").read_text(encoding="utf-8"))["cout"]
    avenir = {l["annee"]: l for l in bilan["avenir"]["annees"]}
    soldes = {l["annee"]: l["soldes"] for l in bilan["solde"]["annees"]}
    propres = bilan["avenir"]["parts_pib_champ_cor"]
    archive = json.loads((NOTE / "2026-12-30-trajectoire-population.json").read_text(encoding="utf-8"))
    ancien = archive["pseudo_caisses"]["ecarts_pt"]
    maximum = archive["ecart_maximal_page_cout"]
    resultats = interpreter([], list(lignes.values()))["comparaisons"]
    for ((an, s), ligne), resultat in zip(lignes.items(), resultats, strict=True):
        def comparer(nom, valeur, cible, tolerance=TOLERANCE_PT):
            if not isclose(valeur, cible, abs_tol=tolerance, rel_tol=0):
                raise AssertionError(f"{an}, {s}, {nom} vaut {float(valeur)} au lieu de {cible}")

        chiffres = {k: Fraction(v) for k, v in resultat.items()}
        comparer("PIB", ligne["pib"], avenir[an]["pib"], 1e-7)
        comparer("COR", ligne["cor_pct_pib"], 100 * cor.depense(an))
        if s in avenir[an]["parts_pib"]:
            comparer("dépense publiée", chiffres["depense_pct"], 100 * avenir[an]["parts_pib"][s])
            comparer("solde publié", chiffres["solde_pct"], 100 * soldes[an][s])
        elif s not in bilan["confondus_avec_actuel"]:
            raise AssertionError(f"{an}, {s}, scénario national absent du bilan")
        if (an, s) == (maximum["horizon"], maximum["scenario"]):
            comparer("dépense nationale de l'audit", chiffres["depense_pct"], maximum["national"])
            comparer("écart avant correction", chiffres["depense_avant_pt"], maximum["difference"])
        # Les colonnes corrigées et nationales proviennent du même format
        # d'export. Leurs écarts rationnels doivent être exactement nuls.
        for nom in ("depense_apres_pt", "solde_apres_pt"):
            if chiffres[nom] != 0:
                raise AssertionError(f"{an}, {s}, {nom} non nul")
        if chiffres["cor_national_pt"] != chiffres["cor_apres_pt"]:
            raise AssertionError(f"{an}, {s}, écart au COR différent après correction")
        cible = 100 * (propres[str(an)] - cor.depense(an))
        comparer("écart propre national", chiffres["cor_national_pt"], cible)
        comparer("écart propre avant", chiffres["cor_avant_pt"], ancien[str(an)])
    return len(resultats)


def prouver():
    """Identités sous hypothèses de domaine, sans arrondis intermédiaires."""
    import z3

    def preuve(nom, hypotheses, conclusions):
        solveur = z3.SolverFor("QF_NRA")
        solveur.add(*hypotheses, z3.Not(z3.And(*conclusions)))
        if solveur.check() != z3.unsat:
            raise AssertionError(f"Échec de la preuve de {nom}")

    p, e, f, x, y, a, b = z3.Reals("p e f x y a b")
    parts = [p >= 0, p <= 1, e >= 0]
    preuve("la conservation à chaque partage d'une caisse", parts,
           [p*e >= 0, (1-p)*e >= 0, p*e + (1-p)*e == e])
    # Les deux profils divisent leur caisse par le même nombre de têtes.
    # Sans retraités, les deux contributions s'annulent avant normalisation.
    t = p*x + (1-p)*y
    w = z3.If(t > 0, e/t, 0)
    preuve("la restitution des têtes de la caisse", [*parts, x >= 0, y >= 0],
           [w*p*x + w*(1-p)*y == z3.If(t > 0, e, 0)])
    # Un profil rattaché à plusieurs caisses agrège les effectifs attribués
    # e et f avec leurs propres diviseurs x et y. Il faut une moyenne harmonique.
    divises = e/x + f/y
    preuve("l'équivalence du diviseur de la pseudo-caisse",
           [e >= 0, f >= 0, e+f > 0, x > 0, y > 0],
           [(e+f) / ((e+f)/divises) == divises])
    preuve("la conservation des masses lors d'un fractionnement à droits constants",
           [*parts, f >= 0, e+f > 0],
           [(p*e*a + (1-p)*e*a + f*b)/(p*e + (1-p)*e + f) == (e*a + f*b)/(e+f)])
    preuve("l'effet sur le ratio de dépense et sur l'écart au COR",
           [x > 0, a >= 0, b >= 0],
           [(100*b/x-y) - (100*a/x-y) == 100*(b-a)/x,
            (100*b/x == 100*a/x) == (a == b)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=CSV)
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8", newline="") as flux:
        lignes = lire(flux)
    prouver()
    print("Z3 a vérifié cinq propriétés de conservation et de comparaison.")
    s = grille.SimulateurDeDonnees(grille.Parametres())
    n = verifier_effectifs(s)
    m = verifier_comptes(lignes, ComptesRetraite(s.parametres.racine_donnees))
    print(f"Catala a vérifié les deux effectifs de {n} profils-années et {m} comptes annuels.")


if __name__ == "__main__":
    main()
