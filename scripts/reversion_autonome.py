"""Réversion à législation constante, à partir des stocks et flux DREES.

Les quantités de clôture portent sur les bénéficiaires et leurs rentes
annualisées. On suit séparément le sexe, l'âge, les montants des cohortes
entrantes et les sorties. La masse de service est la moyenne des deux
clôtures en euros constants de l'année de base.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from math import exp, floor, isfinite, log
from pathlib import Path
from statistics import linear_regression
from typing import Protocol

from extraire_reversion_drees import AGES, SEXES, lire_drees
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.reversion_gardee import AGE_LIMITE, FICHIER_ETAT_MATRIMONIAL
from retraite_notionnelle.somme import somme_ordonnee

BASE = 2024
AGE_COUPLES = 60
DERNIER_RECENSEMENT = 2020
# Quatre exercices, soit l'intervalle entre deux vagues de l'EIR.
FENETRE = 4


@dataclass(frozen=True)
class Bilan:
    stock_debut: float
    survivants: float
    entrees: float
    stock_fin: float
    masse_debut_meur: float
    masse_survivante_meur: float
    pension_entree_eur: float
    masse_entrees_meur: float
    masse_fin_meur: float
    reversion_meur: float
    femmes_fin: float
    entrees_femmes: float


class LoiSorties(Protocol):
    def survie(self, mort, k, a, an, s) -> float: ...


@dataclass(frozen=True)
class Calage:
    sorties: float
    attribution: dict[str, float]
    montant: float
    loi: LoiSorties | None = None

    def survie(self, mort, a, an, s):
        if self.loi is not None:
            return self.loi.survie(mort, self.sorties, a, an, s)
        if a+1 >= AGE_LIMITE:
            return 0.0
        return max(0., 1-self.sorties*(1-mort.survie_annuelle(a, an, s)))


def _lignes(chemin: Path):
    with chemin.open(encoding="utf-8", newline="") as flux:
        yield from csv.DictReader(l for l in flux if not l.startswith("#"))


def _serie(chemin, champ, debut, fin):
    """Les seules observations tous régimes utilisées pour les montants."""
    serie = {}
    for ligne in _lignes(chemin):
        an = int(ligne["annee"])
        if not debut <= an <= fin or ligne["caisse"] != "tous_regimes":
            continue
        v = float(ligne[champ])
        if an in serie or not isfinite(v) or v <= 0:
            raise ValueError(f"{chemin} en {an}, montant dupliqué ou invalide")
        serie[an] = v
    if set(serie) != set(range(debut, fin + 1)):
        raise ValueError(f"Observations incomplètes dans {chemin}")
    return serie


def _prix_decembre(racine, base):
    """Les stocks de l'EACR et les pensions moyennes sont au 31 décembre."""
    ipc = {}
    for ligne in _lignes(racine / "reference/macro/ipc_decembre.csv"):
        an = int(ligne["annee"])
        if base - FENETRE <= an <= base:
            v = float(ligne["indice"])
            if an in ipc or not isfinite(v) or v <= 0:
                raise ValueError(f"IPC de décembre invalide en {an}")
            ipc[an] = v
    return {an: ipc[base] / ipc[an] for an in range(base - FENETRE, base + 1)}


def _etat(racine):
    etat = {}
    for l in _lignes(racine / FICHIER_ETAT_MATRIMONIAL):
        an = int(l["annee"])
        if an <= DERNIER_RECENSEMENT:
            a = 90 if l["age"] == "90_plus" else int(l["age"])
            cle = an, a, l["sexe"], l["etat"]
            v = float(l["effectif"])
            if cle in etat or v < 0 or not isfinite(v):
                raise ValueError(f"État matrimonial incohérent pour {cle}")
            etat[cle] = v
    return etat


def _normaliser(repartition, total):
    base = somme_ordonnee(repartition.values())
    if base <= 0 or min(repartition.values()) < 0:
        raise ValueError("Répartition vide ou négative")
    return {k: v * total / base for k, v in repartition.items()}


def _ages_eleves(mortalite, an, sexe, conjoint=None):
    """Ventiler les 90 ans et plus au prorata des survies successives."""
    poids = {90: 1.0}
    for age in range(90, AGE_LIMITE - 1):
        p = mortalite.survie_annuelle(age, an, sexe)
        if conjoint is not None:
            p *= mortalite.survie_annuelle(age - conjoint, an, "F")
        poids[age + 1] = poids[age] * p
    return poids


def _profil(drees, etat, mortalite, base):
    """Parts d'âge conditionnelles au sexe. En rétrospective, ignorer la
    pyramide de 2024 et utiliser le profil des veufs de janvier 2020.
    """
    profil = {}
    for sexe in SEXES:
        if base == BASE:
            ages = {}
            pyramide = drees.pyramide
            for age in AGES[:-1]:
                # Les moins de 50 ans, non détaillés, sont placés à 49 ans.
                tranche = range(age, age + 5) if age else (49,)
                for a in tranche:
                    ages[a] = pyramide[sexe, age] / len(tranche)
            ouverts = pyramide[sexe, 90]
        else:
            ages = {a: etat[base, a, sexe, "veuf"] for a in range(60, 90)}
            ouverts = etat[base, 90, sexe, "veuf"]
        ages.update(_normaliser(_ages_eleves(mortalite, base, sexe), ouverts))
        profil[sexe] = _normaliser(ages, 1.0)
    return profil


def _couples(sim, etat, fin, *, tendance, debut=DERNIER_RECENSEMENT - FENETRE + 1,
             renouvellement=None):
    """Nouveaux veuvages parmi les couples mariés, par sexe et âge du survivant.

    Un seul recensement des couples, par le mari. Les mariés de 60 ans
    rejoignent ensuite les cohortes dont les deux conjoints ont survécu.
    """
    pop = Population(sim.parametres.racine_donnees)
    mort = sim.mortalite
    ecart = sim.parametres.ecart_age_couple
    entier = floor(ecart)
    part = ecart - entier
    ecarts = ((entier, 1 - part), (entier + 1, part))
    dernier = DERNIER_RECENSEMENT
    annees = range(2006, dernier + 1)

    def hommes(an):
        return somme_ordonnee(etat[an, AGE_COUPLES, "H", etat_civil]
                              for etat_civil in ("celibataire", "marie", "veuf", "divorce"))

    parts = [etat[an, AGE_COUPLES, "H", "marie"] / hommes(an) for an in annees]
    logits = [log(p / (1 - p)) for p in parts]
    pente = linear_regression(annees, logits).slope if tendance else 0.0
    hommes_60 = hommes(dernier) / pop.effectif(AGE_COUPLES, dernier)
    couples = {}
    flux = {}
    for an in range(debut, fin + 1):
        if an <= dernier:
            couples = {}
            for delta, poids in ecarts:
                ages = {a: etat[an, a, "H", "marie"] for a in range(AGE_COUPLES, 90)}
                ages.update(_normaliser(_ages_eleves(mort, an, "H", delta),
                                        etat[an, 90, "H", "marie"]))
                couples.update({(a, delta): n * poids for a, n in ages.items()})
        else:
            proportion = 1 / (1 + exp(-logits[-1] - pente * (an - dernier)))
            entrants = pop.effectif(AGE_COUPLES, an) * hommes_60 * proportion
            for delta, poids in ecarts:
                couples[AGE_COUPLES, delta] = entrants * poids
        suivants = {}
        veuvages = {s: defaultdict(float) for s in SEXES}
        for (age, delta), n in couples.items():
            h = mort.survie_annuelle(age, an, "H") if age + 1 < AGE_LIMITE else 0.0
            f = mort.survie_annuelle(age - delta, an, "F")
            veuvages["F"][age - delta + 1] += n * (1 - h) * f
            veuvages["H"][age + 1] += n * (1 - f) * h
            if h * f:
                futurs = n * h * f
                if renouvellement is not None and an >= dernier:
                    futurs *= renouvellement[min(90, (age + 1) // 10 * 10)]
                suivants[age + 1, delta] = futurs
        flux[an] = veuvages
        couples = suivants
    return flux


def _effectifs(drees, an):
    # La somme des deux sexes diffère parfois de dix personnes du total publié.
    return _normaliser({"F": drees.femmes[an], "H": drees.hommes[an]}, drees.stock[an])


def _caler(sim, base, drees, profil, flux, masses, prix, unites=None, *, profils=None, mortalite=None):
    """Rapprocher quatre bilans de fin d'année, avant toute projection.

    Les sorties observées sont déduites des stocks et attributions. Les
    probabilités de décès donnent la clé de ventilation par sexe. Le solde
    de masse après sorties donne la rente moyenne implicite des entrants.
    """
    ref = sim.parametres.racine_donnees / "reference"
    pension = _serie(ref / "regimes/pensions_moyennes.csv", "pension", base-FENETRE+1, base)
    retire = attendu = montant = assiette = 0.0
    nouvelles = dict.fromkeys(SEXES, 0.0)
    deces = dict.fromkeys(SEXES, 0.0)
    for an in range(base - FENETRE + 1, base + 1):
        debut, fin = _effectifs(drees, an - 1), _effectifs(drees, an)
        sorties = drees.stock[an-1] + drees.entrees[an] - drees.stock[an]
        ages = profil if profils is None else profils[an]
        if mortalite is None:
            theoriques = {s: debut[s] * somme_ordonnee(
                p * (1 - sim.mortalite.survie_annuelle(a, an, s)) for a, p in ages[s].items())
                for s in SEXES}
        else:
            theoriques = {s: mortalite.pertes[an, s] for s in SEXES}
        pertes = _normaliser(theoriques, sorties)
        poids = drees.montant_derive
        par_sexe = _normaliser({s: debut[s] * poids[s] for s in SEXES}, masses[an-1])
        direct = pension[an] * prix[an] / pension[base]
        retire += sorties
        attendu += somme_ordonnee(theoriques.values())
        montant += masses[an] - masses[an-1]
        for s in SEXES:
            entrees = fin[s] - debut[s] + pertes[s]
            nouvelles[s] += entrees
            n = somme_ordonnee(flux[an][s].values())
            deces[s] += n
            montant += pertes[s] * par_sexe[s] / debut[s]
            # Deux bénéficiaires peuvent se partager une seule pension.
            part = 1.0 if unites is None else somme_ordonnee(unites[an][s].values()) / n
            assiette += entrees * part * poids[s] * 12 * direct / 1e6
    coefficients = {s: nouvelles[s] / deces[s] for s in SEXES}
    if not all(isfinite(x) and x > 0 for x in (*coefficients.values(), retire/attendu, montant/assiette)):
        raise ValueError("Calage des entrées ou sorties de réversion invalide")
    if mortalite is not None:
        return Calage(mortalite.coefficient, coefficients, montant/assiette, mortalite.loi)
    return Calage(retire / attendu, coefficients, montant / assiette)


def _passage(sim, an, stock, veuvages, coefficients, montants, indice, unites=None):
    """Les nouvelles attributions sont déjà nettes des décès dans l'année."""
    suivants = {}
    n0 = m0 = survivants = masse = 0.0
    for (sexe, age), (n, m) in stock.items():
        survie = coefficients.survie(sim.mortalite, age, an, sexe)
        n0 += n
        m0 += m
        survivants += n * survie
        masse += m * survie
        if survie:
            suivants[sexe, age + 1] = n * survie, m * survie

    ouvertures = total = femmes = 0.0
    for sexe in SEXES:
        pension = coefficients.montant * montants[sexe] * 12 * indice
        for age, exposes in veuvages[sexe].items():
            n = exposes * coefficients.attribution[sexe]
            droits = n if unites is None else unites[sexe][age] * coefficients.attribution[sexe]
            m = droits * pension / 1e6
            avant_n, avant_m = suivants.get((sexe, age), (0.0, 0.0))
            suivants[sexe, age] = avant_n + n, avant_m + m
            ouvertures += n
            total += m
            if sexe == "F":
                femmes += n
    femmes_fin = somme_ordonnee(n for (s, _), (n, _) in suivants.items() if s == "F")
    bilan = Bilan(n0, survivants, ouvertures, survivants + ouvertures, m0, masse,
                  total * 1e6 / ouvertures if ouvertures else 0, total, masse + total,
                  (m0 + masse + total) / 2, femmes_fin, femmes)
    return suivants, bilan


def _verifier_indices(indices, base):
    if base not in (2020, BASE) or not indices or sorted(indices) != list(range(base + 1, max(indices) + 1)):
        raise ValueError("Période de réversion invalide")
    if any(not isfinite(i) or i <= 0 for i in indices.values()):
        raise ValueError("Pension de référence invalide")


def simuler(sim, indices, *, base=BASE, tendance=False):
    """Les indices sont les pensions directes moyennes réelles, base 1."""
    _verifier_indices(indices, base)
    etat = _etat(sim.parametres.racine_donnees)
    flux = _couples(sim, etat, max(indices), tendance=tendance)
    return _servir(sim, indices, base, etat, flux)


def _servir(sim, indices, base, etat, flux, unites=None, *, trace=None):
    """Caler une seule fois les entrées, puis servir le stock et les flux."""
    racine = sim.parametres.racine_donnees
    macro = racine / "reference/macro"
    drees = lire_drees(macro / "reversion_drees.csv", fin=base)
    profil = _profil(drees, etat, sim.mortalite, base)
    masses = _serie(macro / "droits_derives.csv", "masse_meur", base - FENETRE, base)
    prix = _prix_decembre(racine, base)
    masses = {a: m * prix[a] for a, m in masses.items()}
    coefs = _caler(sim, base, drees, profil, flux, masses, prix, unites)
    t = _effectifs(drees, base)
    m = _normaliser({s: t[s] * drees.montant_derive[s] for s in SEXES}, masses[base])
    stock = {(s, a): (t[s] * p, m[s] * p) for s in SEXES for a, p in profil[s].items()}
    bilans = {}
    for an in sorted(indices):
        parts = None if unites is None else unites[an]
        stock, bilans[an] = _passage(sim, an, stock, flux[an], coefs, drees.montant_derive, indices[an], parts)
        if trace is not None:
            trace[an] = stock
    return bilans, (masses[base-1] + masses[base]) / 2, coefs
