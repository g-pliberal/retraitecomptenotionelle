"""Reconstituer les salaires annuels moyens de trois profils de la Cnav.

    python scripts/verifier_salaires.py

Les salaires au compte sont en euros de leur année. Les deux SAM et la
pension à la liquidation sont en euros de l'année du départ. Le contrôle
porte sur les carrières de la grille de janvier, en métropole, à temps plein.
"""
from __future__ import annotations

import csv
import json
import subprocess
from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from math import isclose
from pathlib import Path

from retraite_notionnelle import pont
from retraite_notionnelle.castypes import GRILLE_DU_COUT
from retraite_notionnelle.config import Parametres, RACINE_DONNEES
from retraite_notionnelle.donnees.macro import DonneesMacro
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee
from retraite_notionnelle.types_du_pont.carriere import Carriere as CarriereNue

SOURCE = Path(__file__).resolve().parents[1] / "catala" / "representativite" / "salaires.catala_fr"
PROFILS = ("cadre", "salaire_moyen", "carriere_interrompue")
DEPARTS = range(2035, 2046)


@dataclass(frozen=True)
class Salaire:
    annee: int
    revenu: float
    fraction_annee: float
    quotite: float
    cotisations_versees: bool
    avpf: float
    plafond: float  # PASS annuel, avant proratisation
    trimestres: int
    coefficient_avant: float
    coefficient_apres: float
    avant: float
    apres: float


@dataclass(frozen=True)
class Carriere:
    code: str
    generation: int
    annee: int
    mois: int
    salaires: tuple[Salaire, ...]
    sam_avant: float
    sam_apres: float
    retenues_avant: tuple[int, ...]
    retenues_apres: tuple[int, ...]
    source: CarriereNue = field(repr=False)


def _lire(nom):
    with (RACINE_DONNEES / "reference" / nom).open(encoding="utf-8") as flux:
        yield from csv.DictReader(ligne for ligne in flux if not ligne.startswith("#"))


def _colonnes():
    colonnes = defaultdict(dict)
    for r in _lire("legislation/revalorisation_salaires.csv"):
        colonnes[r["date_effet"]][int(r["annee_perception"])] = Fraction(r["coefficient"])
    return colonnes


def _tronquer(coefficient: Fraction) -> Fraction:
    return Fraction((1000 * coefficient) // 1, 1000)


def _passages():
    """Les années déjà inscrites, communes à deux colonnes consécutives."""
    colonnes = _colonnes()
    dates = sorted(colonnes)
    for debut, fin in zip(dates, dates[1:]):
        premiere, derniere = colonnes[debut], colonnes[fin]
        # La nouvelle année, sans coefficient antérieur, donne la hausse
        # des salaires, différente de celle des pensions en 2019. En janvier
        # 2023, 2022 était déjà présente depuis juillet, prendre la circulaire
        # Cnav 2023/3 et non le coefficient cumulé de l'année 2022.
        if fin == "2023-01-01":
            hausse, = (Fraction(r["coefficient"]) for r in _lire("legislation/revalorisation_pensions.csv")
                       if r["date_effet"] == fin)
        else:
            if max(derniere) in premiere:
                raise AssertionError(f"Hausse à identifier pour le {fin}")
            hausse = derniere[max(derniere)]
        for annee in sorted(premiere.keys() & derniere.keys()):
            yield fin, annee, premiere[annee], hausse, derniere[annee]


def verifier_historique() -> int:
    """Contrôler la troncature sur les couples de coefficients publiés."""
    nombre = 0
    for date, annee, ancien, hausse, publie in _passages():
        if _tronquer(ancien * hausse) != publie:
            raise AssertionError(f"Coefficient Cnav du {date} pour le salaire de {annee}")
        nombre += 1
    return nombre


def _profils():
    """Recalculer le salaire brut en partant des deux profils d'âge Insee."""
    formes = {(r["categorie"], r["tranche"]): float(r["salaire_relatif"])
              for r in _lire("macro/profil_salaire_categorie.csv")}
    ages = {(int(r["annee"]), r["tranche"]): float(r["salaire_relatif"])
            for r in _lire("macro/profil_salaire_age.csv")}
    tranches = ((26, "Y_LT30"), (34.5, "Y30T39"), (44.5, "Y40T49"),
                (54.5, "Y50T59"), (62, "Y_GE60"))

    def pente(an):
        return ages[an, "Y51T60"] - ages[an, "Y26T30"]

    def relatif(code, age, an):
        categorie = "cadre" if code == "cadre" else "employe"
        age = min(62, max(26, age))
        (a, bas), (b, haut) = next((x, y) for x, y in zip(tranches, tranches[1:])
                                   if x[0] <= age <= y[0])
        niveau = ((b - age) * formes[categorie, bas] + (age - a) * formes[categorie, haut]) / (b - a)
        return 1 + (niveau - 1) * pente(min(an, 2024)) / pente(2024)

    return relatif


def _moyenne(salaires, depart, nombre, champ):
    eligibles = [s for s in salaires if s.annee < depart and s.trimestres > 0]
    meilleures = sorted(eligibles, key=lambda s: (-getattr(s, champ), s.annee))[:nombre]
    moyenne = somme_ordonnee(getattr(s, champ) for s in meilleures) / len(meilleures)
    return moyenne, tuple(sorted(s.annee for s in meilleures))


def _cas(simulateur):
    # L'entrée du cadre à 23 ans l'amène à 66 ans au taux plein. Les deux
    # autres profils entrent à 21 ans. Le pilote détermine la date exacte.
    cas = {f"{p.code}|{g}": (p, g, p.pour_le_portage(simulateur, g))
           for p in GRILLE_DU_COUT if p.code in PROFILS
           for g in range(DEPARTS.start - 66, DEPARTS.stop - 64)}
    # Les dates que la grille présume, écrites ici. Née le 15 janvier, la mère
    # a ses deux enfants à trente ans, quand elle est déjà au foyer. Un enfant
    # né quand elle travaillait encore porterait à son compte le forfait des
    # indemnités de maternité (R. 351-29, IV), que ce contrôle ne refait pas.
    for _, generation, demande in cas.values():
        options = demande["options"]
        options["jour_naissance"] = 15
        options["naissances_enfants"] = [f"{generation + 30}-01-15"] * options["nombre_enfants"]
    return cas


def calculer_carrieres() -> dict[tuple[str, int], Carriere]:
    """Les départs de 2035 à 2045 et toutes leurs lignes, y compris le mois final."""
    s = SimulateurDeDonnees(Parametres()).pour_la_projection()
    cas = _cas(s)
    # Le pont charge le paquet du site. Les séries de contrôle viennent
    # directement des CSV pour déceler aussi une divergence du paquet.
    lus, refus = pont.carrieres_de_la_grille(
        [dict(cle=k, rendre="carriere", **options) for k, (_, _, options) in cas.items()],
        s.parametres)
    if refus or lus.keys() != cas.keys():
        raise AssertionError(f"Carrières incomplètes ou refusées {refus}")
    colonnes = _colonnes()
    derniere = max(colonnes)
    borne = int(derniere[:4])
    relatif = _profils()
    macro = s.macro
    carrieres = {}
    for cle, lu in lus.items():
        p, g, _ = cas[cle]
        source = lu["carriere"]
        depart = source.annee_liquidation
        if depart not in DEPARTS:
            continue
        salaires = []
        for ligne in source.lignes:
            an = ligne.annee
            part = ligne.fraction_annee
            foyer = p.code == "carriere_interrompue" and 29 <= an - g <= 33
            smpt = macro.salaire_moyen_niveau(2024) * macro.coefficient_salaire_moyen(2024, an)
            brut = 0 if foyer else smpt * p.niveau_salaire * relatif(p.code, an - g, an) * part
            avpf = macro.revenu_avpf(an) * part if foyer else 0
            if (not isclose(brut, ligne.revenu, rel_tol=1e-12)
                    or not isclose(avpf, ligne.revenu_avpf, rel_tol=1e-12)):
                raise AssertionError(f"{cle}, revenu ou AVPF de {an} incohérent")
            plafond = macro.plafond_securite_sociale(an)
            compte = min(ligne.revenu + avpf, plafond * part)
            avant = apres = colonnes[derniere][an] if an < borne else Fraction(1)
            for exercice in range(max(borne, an) + 1, depart + 1):
                hausse = 1 + Fraction(str(macro.inflation(exercice)))
                avant *= hausse
                apres = _tronquer(apres * hausse)
            salaires.append(Salaire(an, ligne.revenu, part, ligne.quotite,
                                    ligne.cotisations_versees, avpf, plafond, ligne.trimestres_valides,
                                    float(avant), float(apres), compte * float(avant), compte * float(apres)))
        nombre = 23 if p.code == "carriere_interrompue" else 25
        ancien, gardees = _moyenne(salaires, depart, nombre, "avant")
        nouveau, retenues = _moyenne(salaires, depart, nombre, "apres")
        carrieres[p.code, g] = Carriere(p.code, g, depart, source.mois_liquidation,
                                        tuple(salaires), ancien, nouveau, gardees, retenues, source)
    if {(c.code, c.annee) for c in carrieres.values()} != {(p, an) for p in PROFILS for an in DEPARTS}:
        raise AssertionError("Il manque au moins un profil sur la période 2035–2045")
    return carrieres


def verifier_moteur(carrieres) -> None:
    """Rejouer les pensions liquidées, afin de contrôler aussi le choix des années.

    Ces trois profils ont le taux plein et la durée requise à la Cnav.
    La surcote parentale s'ajoute à la moitié du SAM pour la mère.
    """
    s = SimulateurDeDonnees(Parametres()).pour_la_projection()
    cas = _cas(s)
    demandes = [dict(cle=k, **options) for k, (p, g, options) in cas.items()
                if (p.code, g) in carrieres]
    lus, refus = pont.departs_des_cas(demandes, s.parametres)
    if refus or len(lus) != len(carrieres):
        raise AssertionError(f"Départs individuels manquants ou refusés {refus}")
    for cle, ligne in lus.items():
        profil, generation, _ = cas[cle]
        c = carrieres[profil.code, generation]
        d = ligne["depart"]
        if d is None or d["taux_liquidation"] != 0.5 or d["trimestres_valides"] < d["trimestres_requis"]:
            raise AssertionError(f"{cle}, la liquidation ne correspond pas au taux plein")
        pension, = (v for regime, v, _ in d["pensions"] if regime == "regime_general")
        surcote = dict(d["avantages"]).get("surcote_parentale", 0.0)
        if not isclose(pension - surcote, c.sam_apres / 2, rel_tol=1e-12):
            raise AssertionError(f"{cle}, pension Cnav hors surcote {pension - surcote} "
                                 f"pour un demi-SAM de {c.sam_apres / 2}")


def verifier_catala(carrieres) -> None:
    """Vérifier le compte de chaque année, le classement puis les deux moyennes."""
    if not carrieres:
        raise ValueError("Aucune carrière à contrôler")
    colonnes = _colonnes()
    derniere = max(colonnes)
    borne = int(derniere[:4])
    macro = DonneesMacro(RACINE_DONNEES)
    entrees = []
    for c in carrieres.values():
        salaires = [dict(annee=s.annee, trimestres=s.trimestres, part=str(Fraction(s.fraction_annee)),
                         revenu=str(Fraction(s.revenu)), avpf=str(Fraction(s.avpf)),
                         plafond=str(Fraction(s.plafond)),
                         base=str(colonnes[derniere][s.annee]) if s.annee < borne else "1")
                    for s in c.salaires]
        hausses = [dict(exercice=an, facteur=str(1 + Fraction(str(macro.inflation(an)))))
                   for an in range(borne + 1, c.annee + 1)]
        entrees.append(dict(salaires=salaires, depart=c.annee, hausses=hausses,
                            enfants=c.source.nombre_enfants))
    sortie = json.loads(subprocess.check_output([
        "catala", "interpret", "--no-stdlib", "-s", "Salaires", "-F", "json",
        "--input", "-", str(SOURCE)], input=json.dumps(dict(carrieres=entrees)), text=True))
    for cle, controle in zip(carrieres, sortie["controles"], strict=True):
        c = carrieres[cle]
        eligibles = [s for s in c.salaires if s.annee < c.annee and s.trimestres > 0]
        for salaire, lu in zip(eligibles, controle["comptes"], strict=True):
            if (salaire.annee != int(lu["annee"])
                    or not isclose(salaire.avant, Fraction(lu["avant"]), rel_tol=1e-12)
                    or not isclose(salaire.apres, Fraction(lu["apres"]), rel_tol=1e-12)):
                raise AssertionError(f"{cle}, salaire porté au compte de {salaire.annee}")
        for nom in ("retenues_avant", "retenues_apres"):
            if getattr(c, nom) != tuple(map(int, controle[nom])):
                raise AssertionError(f"{cle}, années {nom} différentes de Catala")
        for nom in ("sam_avant", "sam_apres"):
            if not isclose(getattr(c, nom), Fraction(controle[nom]), rel_tol=1e-12):
                raise AssertionError(f"{cle}, {nom} différent de Catala")


def prouver_sam() -> None:
    """Prouver l'effet de chaque troncature et l'optimalité du classement."""
    import z3

    # Un pas d'induction. Le coefficient corrigé démarre sur la même
    # colonne, puis reste en dessous du produit sans troncature. Le défaut
    # du seul pas courant est strictement inférieur à un millième.
    ancien, corrige, facteur = z3.Reals("ancien corrige facteur")
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(ancien >= corrige, corrige >= 1, facteur >= 1,
                z3.Or(corrige * facteur < corrige, corrige * facteur > ancien * facteur))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas l'ordre des produits avant troncature")

    precedent, milli, autre = z3.Ints("precedent milli autre")
    produit, borne = z3.Reals("produit borne")
    arrondi = z3.ToReal(milli) / 1000
    solveur = z3.SolverFor("QF_LIRA")
    solveur.add(precedent >= 1000, precedent <= 1000 * produit, produit <= borne,
                milli <= 1000 * produit, 1000 * produit < milli + 1)
    solveur.add(z3.Or(
        milli < precedent, arrondi > borne,
        produit - arrondi < 0, 1000 * (produit - arrondi) >= 1,
        z3.And(autre <= 1000 * produit, 1000 * produit < autre + 1, autre != milli)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas l'encadrement de la troncature annuelle")

    salaire, foyer, plafond, part = z3.Reals("salaire foyer plafond part")
    brut = salaire + foyer
    limite = plafond * part
    compte = z3.If(brut <= limite, brut, limite)
    solveur = z3.SolverFor("QF_NRA")
    solveur.add(salaire >= 0, foyer >= 0, plafond > 0, part > 0, part <= 1,
                corrige > 0, ancien >= corrige)
    solveur.add(z3.Or(compte < 0, compte > brut, compte > limite,
                      compte * corrige > compte * ancien,
                      z3.And(salaire == 0, foyer <= limite, compte != foyer)))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas l'écrêtement avant revalorisation")

    # Parmi les années éligibles de ces profils, remplacer un salaire retenu
    # par un salaire de rang inférieur n'améliore jamais la somme. À taille
    # fixée, ce résultat s'étend à toute autre sélection par échanges successifs.
    enfants, valides, rang = z3.Ints("enfants valides rang")
    limite = 25 - z3.If(enfants > 0, 1, 0) - z3.If(enfants > 1, 1, 0)
    nombre = z3.If(valides < limite, valides, limite)
    haut, bas, reste = z3.Reals("haut bas reste")
    solveur = z3.Solver()
    solveur.add(enfants >= 0, valides >= 1, rang >= 0, rang < valides, haut >= bas, bas >= 0)
    solveur.add(z3.Or(
        limite != z3.If(enfants == 0, 25, z3.If(enfants == 1, 24, 23)),
        nombre < 1, nombre > valides, (rang < nombre) != (rang < limite),
        reste + bas > reste + haut))
    if solveur.check() != z3.unsat:
        raise AssertionError("Z3 ne prouve pas la sélection des meilleures années")


def main() -> None:
    print(f"{verifier_historique()} coefficients retrouvés entre deux colonnes Cnav successives.")
    prouver_sam()
    carrieres = calculer_carrieres()
    verifier_catala(carrieres)
    verifier_moteur(carrieres)
    print("SAM en euros courants de la liquidation. Catala et le moteur concordent.")
    print("Année Profil                  Avant      Après      Écart")
    for c in sorted(carrieres.values(), key=lambda c: (c.annee, c.code)):
        print(f"{c.annee}  {c.code:21} {c.sam_avant:9.2f} {c.sam_apres:9.2f} "
              f"{c.sam_apres - c.sam_avant:+9.2f}")


if __name__ == "__main__":
    main()
