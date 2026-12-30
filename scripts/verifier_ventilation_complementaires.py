"""Contrôler le partage de la dépense entre Agirc-Arrco et Ircantec.

    python scripts/verifier_ventilation_complementaires.py

Nécessite Catala dans le chemin et le complément Python [z3]. La dépense
des deux régimes est celle de la grille. Les parts sont recalculées sur
les comptes de la DREES puis sur la croissance des charges du COR 2024.
"""
from __future__ import annotations

import csv
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.somme import somme_ordonnee

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "agirc_arrco" / "ventilation.catala_fr"
CAISSES = ("agirc_arrco", "ircantec")
DEBUT, RACCORD, FIN = 2018, 2024, 2070
PROJECTION = range(RACCORD + 1, FIN + 1)


def _lignes(nom: str):
    chemin = RACINE_DONNEES / "reference" / nom
    with chemin.open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def _entier(montant: str, echelle: int) -> int:
    valeur = Fraction(montant) * echelle
    if valeur < 0 or valeur.denominator != 1:
        raise ValueError(f"Montant hors échelle pour les complémentaires : {montant}")
    return valeur.numerator


def _ponts(cps: dict[str, int]) -> list[dict[str, int]]:
    """Les deux rapprochements CPS et EACR de l'année du raccord."""
    def enquete(nom: str, champ: str, echelle: int) -> dict[str, int]:
        return {l["caisse"]: _entier(l[champ], echelle) for l in _lignes(nom)
                if int(l["annee"]) == RACCORD and l["caisse"] in CAISSES}

    retraites = enquete("regimes/effectifs_retraites.csv", "effectifs", 1)
    mensuels = enquete("regimes/pensions_moyennes.csv", "pension", 100)
    reversions = enquete("macro/droits_derives.csv", "masse_meur", 1_000)
    return [dict(depense_milliers=cps[c], retraites=retraites[c],
                 mensuel_centimes=mensuels[c], reversions_milliers=reversions[c])
            for c in CAISSES]


def _calcul_catala() -> tuple[dict[int, Fraction], dict[str, int]]:
    # Les CPS sont en millions d'euros courants, le COR en milliards d'euros
    # constants de 2023. Chaque montant passe en milliers de ses propres euros.
    cps = {(int(l["annee"]), l["regime"]): _entier(l["depenses_meur"], 1_000)
           for l in _lignes("macro/depenses_retraite_regimes.csv") if l["regime"] in CAISSES}
    cor = {(int(l["annee"]), l["regime"]): _entier(l["montant_md"], 1_000_000)
           for l in _lignes("regimes/comptes_regimes.csv")
           if l["regime"] in CAISSES and l["poste"] == "depenses"}

    def montants(table, annee):
        valeurs = {c: table[annee, c] for c in CAISSES}
        if min(valeurs.values()) <= 0:
            raise ValueError(f"Dépense non positive pour les complémentaires en {annee}")
        return valeurs

    observations = range(DEBUT, RACCORD + 1)
    projections = range(RACCORD, FIN + 1)
    reference = montants(cps, RACCORD)
    entrees = dict(
        observations=[montants(cps, a) for a in observations],
        cps_reference=reference, cor_reference=montants(cor, RACCORD),
        projections=[montants(cor, a) for a in projections],
        ponts_reference=_ponts(reference),
    )
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Ventilation", "-F", "json",
        "--input", json.dumps(entrees), str(SOURCE)]))
    observees = dict(zip(observations, map(Fraction, sortie["parts_observees"]), strict=True))
    projetees = dict(zip(projections, map(Fraction, sortie["parts_projetees"]), strict=True))
    if observees[RACCORD] != projetees[RACCORD]:
        raise AssertionError("Discontinuité de la part de l'Agirc-Arrco au raccord")
    ecarts = dict(zip(CAISSES, map(int, sortie["autres_ecarts_centimes"]), strict=True))
    return observees | projetees, ecarts


def parts_catala() -> dict[int, Fraction]:
    """Part de l'Agirc-Arrco dans la dépense des deux caisses, sans arrondi."""
    return _calcul_catala()[0]


def prouver_ventilation() -> None:
    """Chercher un contre-exemple à la conservation des montants et des proportions."""
    import z3

    a, i, total, part = z3.Reals("reference_a reference_i total part")
    depense_a = total * part
    depense_i = total - depense_a
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(a > 0, i > 0, total > 0, part * (a + i) == a)
    solveur.add(z3.Or(part <= 0, part >= 1, depense_a <= 0, depense_i <= 0,
                      depense_a + depense_i != total, depense_a * i != depense_i * a))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le partage proportionnel de la dépense")

    # Aucun signe n'est imposé aux écarts entre dépense et droits directs.
    # Pour chaque caisse, la réversion n'est qu'une composante de cet écart.
    direct_a, direct_i, rev_a, rev_i = z3.Reals("direct_a direct_i rev_a rev_i")
    reste_a = depense_a - direct_a - rev_a
    reste_i = depense_i - direct_i - rev_i
    ecart = total - direct_a - direct_i
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(total > 0, part > 0, part < 1, direct_a > 0, direct_i > 0,
                rev_a >= 0, rev_i >= 0)
    solveur.add(z3.Or(direct_a + rev_a + reste_a != depense_a,
                      direct_i + rev_i + reste_i != depense_i,
                      rev_a + reste_a + rev_i + reste_i != ecart))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas le raccord des droits aux dépenses")


def rapprochement(avenir, autres: dict[str, int]) -> dict[str, dict[str, float]]:
    """Décomposer le solde de chaque caisse en millions d'euros courants de 2024.

    Les CPS portent l'année entière et l'EACR douze fois décembre. L'écart
    entre ces deux sources est calculé par Catala en centimes. Les deux
    dernières lignes viennent des poids de la grille et de son échelle.
    """
    ligne = avenir.annee(RACCORD)
    cps = {l["regime"]: float(l["depenses_meur"])
           for l in _lignes("macro/depenses_retraite_regimes.csv")
           if int(l["annee"]) == RACCORD and l["regime"] in CAISSES}
    reversions = {l["caisse"]: float(l["masse_meur"])
                  for l in _lignes("macro/droits_derives.csv")
                  if int(l["annee"]) == RACCORD and l["caisse"] in CAISSES}
    # L'ancrage change aussi les euros de la grille en millions d'euros.
    echelle = avenir.ancrage * 1_000_000
    postes = {}
    for caisse in CAISSES:
        ancree = ligne.depense_regime(caisse) / ligne.coefficient_constants
        brute = ancree / echelle
        directs = ligne.masses_regimes[caisse] / ligne.coefficient_constants / echelle
        postes[caisse] = {
            "réversions annualisées": reversions[caisse],
            "autres écarts CPS et EACR": autres[caisse] / 100_000_000,
            "poids de la grille": ancree - cps[caisse],
            "passage à l'ancrage national": brute - ancree,
        }
        if abs(somme_ordonnee(postes[caisse].values()) - (brute - directs)) > 1e-8:
            raise AssertionError(f"{caisse} : le rapprochement de 2024 ne ferme pas au centime")
    return postes


def _indices(niveaux: dict[int, float]) -> dict[int, float]:
    """Chaque série est rapportée à sa propre valeur de 2025, dans la même unité."""
    base = niveaux[PROJECTION.start]
    return {a: niveaux[a] / base for a in PROJECTION}


def _references_cor() -> tuple[dict[tuple[int, str], float], dict[tuple[int, str], float],
                               dict[int, float]]:
    """Charges, parts publiées et indice du PIB implicite du COR de juin 2024.

    Le PIB en milliards d'euros de 2023 se déduit des ressources de la
    complémentaire de la CNAVPL. On le recoupe sur celles du RCI et sur
    les deux charges, sans faire intervenir ces dernières dans son calcul.
    """
    source = "cnavpl_complementaire"
    postes = {source: "ressources", "rci_complementaire": "ressources",
              **{c: "depenses" for c in CAISSES}}

    def lire(fichier, champ):
        return {(int(l["annee"]), l["regime"]): float(l[champ])
                for l in _lignes(f"regimes/{fichier}.csv")
                if l["poste"] == postes.get(l["regime"]) and int(l["annee"]) in PROJECTION}

    montants = lire("comptes_regimes", "montant_md")
    parts = lire("comptes_complementaires", "part_pib")
    pib = {}
    for annee in PROJECTION:
        # Les intervalles de PIB compatibles avec les deux arrondis publiés
        # (six et neuf décimales) doivent avoir un point commun.
        bas, haut = 0.0, float("inf")
        for caisse in postes:
            m, p = montants[annee, caisse], parts[annee, caisse]
            if not (m > 5e-7 and p > 5e-10):
                raise ValueError(f"PIB indéterminé pour {caisse} en {annee}")
            bas = max(bas, (m - 5e-7) / (p + 5e-10))
            haut = min(haut, (m + 5e-7) / (p - 5e-10))
        if bas > haut:
            raise ValueError(f"PIB incohérent entre les comptes du COR en {annee}")
        pib[annee] = montants[annee, source] / parts[annee, source]
    return montants, parts, _indices(pib)


def _pib_modele(avenir) -> dict[int, float]:
    # La grille porte un PIB courant et des pensions déjà en euros constants.
    return _indices({ligne.annee: ligne.pib * ligne.coefficient_constants
                     for ligne in avenir.annees if ligne.annee in PROJECTION})


def ecarts_cor(avenir, *, apres: bool,
               indice_pib: dict[int, float] | None = None) -> dict[str, tuple[float, float]]:
    """Écart absolu moyen sur 2025-2070 et écart signé en 2070.

    ``indice_pib`` permet de changer le seul dénominateur de la grille,
    en base 1 en 2025, indépendamment du choix de la ventilation.
    Avant le partage, la dépense d'une caisse seule omettait l'écart commun.
    Le COR 2024 fournit aussi la clé en projection. C'est un rapprochement
    des trajectoires, avec un périmètre de charges plus large que les pensions.
    """
    from statistics import mean

    cor, parts_pib, pib_commun = _references_cor()
    pib_modele = _pib_modele(avenir) if indice_pib is None else indice_pib

    def charge(annee, caisse):
        ligne = avenir.annee(annee)
        montant = ligne.depense_regime(caisse) if apres else ligne.masses_regimes[caisse]
        return montant * ligne.facteur_reversion

    def bilan(serie):
        return mean(map(abs, serie)), serie[-1]

    ecarts = {"part Ircantec (points)": bilan([
        100 * (charge(a, "ircantec") / somme_ordonnee(charge(a, c) for c in CAISSES)
               - cor[a, "ircantec"] / somme_ordonnee(cor[a, c] for c in CAISSES))
        for a in PROJECTION])}
    for caisse in CAISSES:
        modele = _indices({a: charge(a, caisse) for a in PROJECTION})
        charges = _indices({a: cor[a, caisse] for a in PROJECTION})
        parts = _indices({a: parts_pib[a, caisse] for a in PROJECTION})
        # Ne comparer que des indices. À PIB commun le dénominateur
        # s'annule. À PIB propres, conserver les parts publiées du COR.
        cle = f"évolution {caisse} en "
        ecarts[cle + "euros constants (%)"] = bilan([
            100 * (modele[a] / charges[a] - 1) for a in PROJECTION])
        ecarts[cle + "part de PIB commun (%)"] = bilan([
            100 * ((modele[a] / pib_commun[a]) / (charges[a] / pib_commun[a]) - 1)
            for a in PROJECTION])
        ecarts[cle + "part de PIB (%)"] = bilan([
            100 * ((modele[a] / pib_modele[a]) / parts[a] - 1) for a in PROJECTION])
    return ecarts


def main() -> None:
    from retraite_notionnelle import memoire

    prouver_ventilation()
    parts, autres = _calcul_catala()
    avenir = memoire.cout().avenir
    ecarts = {}
    for annee, part in parts.items():
        ligne = avenir.annee(annee)
        # Avant le facteur de réversion, dans les millions d'euros du modèle.
        total = (Fraction(ligne.masses_regimes["agirc_arrco"])
                 + Fraction(ligne.masses_regimes["ircantec"])
                 + Fraction(ligne.ecart_complementaires))
        for caisse, proportion in zip(CAISSES, (part, 1 - part), strict=True):
            mesure = Fraction(ligne.depense_regime(caisse))
            ecarts[annee, caisse] = (mesure - total * proportion) * 1_000_000
    pire = max(ecarts, key=lambda cle: abs(ecarts[cle]))
    print(f"{len(parts)} années vérifiées. Plus grand écart en {pire[0]} "
          f"pour {pire[1]}, {float(ecarts[pire]):+.6f} €.")
    postes = rapprochement(avenir, autres)
    print(f"{RACCORD}, millions d'euros courants       Agirc-Arrco      Ircantec         Total")
    for poste in postes["agirc_arrco"]:
        aa, irc = (postes[c][poste] for c in CAISSES)
        print(f"{poste:36} {aa:12.3f} {irc:13.3f} {aa + irc:13.3f}")
    aa, irc = (somme_ordonnee(postes[c].values()) for c in CAISSES)
    print(f"{'Écart aux droits directs':36} {aa:12.3f} {irc:13.3f} {aa + irc:13.3f}")
    avant, apres = (ecarts_cor(avenir, apres=b) for b in (False, True))
    _, _, pib_cor = _references_cor()
    print(f"Croissance du PIB à prix constants de {PROJECTION.start} à {FIN} "
          f"— modèle {100 * (_pib_modele(avenir)[FIN] - 1):+.4f} %, "
          f"COR de juin 2024 {100 * (pib_cor[FIN] - 1):+.4f} %.")
    print("COR de juin 2024, écarts avant puis après, "
          "moyenne absolue 2025-2070 et écart en 2070")
    print("PIB commun du COR de juin 2024 déduit des ressources de la CNAVPL complémentaire.")
    for nom, (moyenne, fin) in apres.items():
        libelle = nom.replace("en part de PIB (%)", "avec le PIB de chaque source (%)")
        print(f"{libelle:56} {avant[nom][0]:.4f} → {moyenne:.4f}   "
              f"{avant[nom][1]:+.4f} → {fin:+.4f}")
    if abs(ecarts[pire]) > Fraction(1, 100):
        raise SystemExit("La ventilation s'écarte de plus d'un centime de la cible.")


if __name__ == "__main__":
    main()
