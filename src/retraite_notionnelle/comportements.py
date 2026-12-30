"""Choix de date autour du premier taux plein, à droits individuels recalculés.

Le cas type date le premier taux plein et définit le métier et la carrière.
Les fréquences DREES de la fiche 17 répartissent une partie des assurés sur
d'autres dates réalisables. Une ouverture de droit n'est pas une obligation
de partir. Chaque choix porte son propre échéancier de pensions.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

from . import memoire, pont
from .castypes import GRILLE_DU_COUT, primes_projetees_en_donnees
from .donnees.tables_du_droit import AgesOuverture
from .somme import somme_ordonnee

RG = "regime_general"
ETAT = "fonction_publique_etat_civile"
TERRITORIALE = "cnracl"
REGIMES = (RG, ETAT, TERRITORIALE)


def regime_principal(cas):
    """Le métier de la grille, indépendamment des affiliations secondaires."""
    caisse = cas.caisses[0]
    if caisse in ("cnav", "ircantec", "rci_complementaire"):
        return RG
    return caisse


@dataclass(frozen=True)
class Depart:
    annee: int
    mois: int
    droits: tuple
    valides: int
    motif: str
    taux: float
    majoration: float
    part: float = 1.0

    @property
    def date(self):
        return 12 * self.annee + self.mois - 1


def _lire(racine: Path, fichier: str):
    with (racine / "reference" / "macro" / fichier).open(encoding="utf-8") as f:
        yield from csv.DictReader(l for l in f if not l.startswith("#"))


def frequences(racine):
    """Fiche 17, graphiques 4 et 5. Conserver la dernière génération connue."""
    taux = defaultdict(dict)
    for l in _lire(racine, "retraites_generations.csv"):
        if (l["champ"] in ("decote", "surcote") and l["regime"] in REGIMES
                and l["sexe"] == "ensemble" and l["indicateur"] == "part_pct"):
            taux[l["regime"], l["champ"]][int(l["generation"])] = float(l["valeur"]) / 100
    for regime in REGIMES:
        for motif in ("decote", "surcote"):
            serie = taux[regime, motif]
            if not serie or max(serie) != 1957 or set(serie) != set(range(min(serie), 1958)):
                raise ValueError(f"Série DREES incomplète pour {regime}, {motif}")
    return taux


def part_immediate(racine):
    """Part des décotes à l'âge légal parmi celles prises à cet âge ou entre les deux âges.

    EIR 2020, génération 1953. Chaque fréquence conditionnelle est multipliée
    par l'effectif relatif de sa classe. Les statuts anticipés restent à part.
    """
    t = {(l["colonne"], l["indicateur"]): float(l["valeur"])
         for l in _lire(racine, "departs_generations.csv")
         if l["generation"] == "1953" and l["tableau"] == "position" and l["sexe"] == "ensemble"}
    a, b = (t[c, "part"] * t[c, "condition_decote"] for c in ("age_legal", "entre"))
    return a / (a + b)


# DREES, Les retraités et les retraites, éd. 2026, fiche 18, tableau 1.
# Part des départs en carrière longue, génération 1957, dans chaque versant.
LONGUES_1957 = {ETAT: 0.14, TERRITORIALE: 0.18}
SMIC = "smic_carriere_complete"
SEDENTAIRES = ("fonctionnaire_sedentaire", "fonctionnaire_actif~sedentaire",
               "fonctionnaire_actif~au_minimum")


def entrees(racine):
    """EIC 2017, premier trimestre cotisé parmi les affiliés avant 23 ans.

    Les profils concernés sont masculins. Interpolation entre générations
    disponibles et maintien aux bords. Ces parts ne valent jamais à elles
    seules reconnaissance d'un droit à carrière longue.
    """
    t = {(int(l["generation"]), int(l["age"])): float(l["part"])
         for l in _lire(racine, "premier_trimestre.csv")
         if l["sexe"] == "H" and l["trimestre"] == "cotise"}
    generations = sorted({g for g, _ in t})

    def part(g, age):
        g = max(generations[0], min(g, generations[-1]))
        bas = max(y for y in generations if y <= g)
        haut = min(y for y in generations if y >= g)
        if bas == haut:
            return t[g, age]
        return t[bas, age] + (g - bas) * (t[haut, age] - t[bas, age]) / (haut - bas)
    return part


def reference(p, i):
    """Première date et toutes les pensions déjà liquidées dans la grille."""
    from .cout import _DEMI_TRANCHE
    j = i + _DEMI_TRANCHE
    if not p.conditions or p.conditions[j] is None:
        return None
    return Depart(p.liquidation(i), p.calendrier[j], p.droits(i), p.validations[j], *p.conditions[j])


def _simuler(simulateur, pensionnes):
    """Réutiliser les droits du premier taux plein, simuler les seules variantes."""
    from .cout import DroitLiquide, _DEMI_TRANCHE, HORIZON
    from .castypes import EX_INVALIDE_CNAV

    s = simulateur.pour_la_projection()
    legal = AgesOuverture(s.parametres.racine_donnees)
    primes = primes_projetees_en_donnees(s)
    communs = {c.code: c for c in GRILLE_DU_COUT if regime_principal(c) in REGIMES
               and c.regle_liquidation == "taux_plein" and not c.inaptitude and c != EX_INVALIDE_CNAV}
    droits, donnees = {}, {}
    for p in pensionnes:
        if p.code not in communs:
            continue
        for i in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1):
            g = p.generation + i
            if not 1938 <= g <= HORIZON - 52:
                continue
            donnees[p.code, g] = communs[p.code].pour_le_portage(s, g)
            plein = reference(p, i)
            if plein is not None:
                droits[p.code, g, "plein"] = plein

    def liquider(demandes):
        if not demandes:
            return
        cles = list(demandes)
        cas = [dict(cle=str(i), **demandes[cle], rendre="droits", horizon=HORIZON + 20)
               for i, cle in enumerate(cles)]
        lus, refus = pont.carrieres_de_la_grille(cas, s.parametres, primes)
        if refus:
            k = next(iter(refus))
            raise ValueError(f"Départ refusé pour {cles[int(k)]} : {refus[k]}")
        for i, cle in enumerate(cles):
            v = lus[str(i)]
            pensions = tuple(DroitLiquide(*d) for d in v["droits"])
            if not pensions:
                raise ValueError(f"Aucune pension pour {cle}")
            premier = min((d.annee, d.mois) for d in pensions)
            if premier != (v["annee"], v["mois"]):
                # La limite d'âge peut obliger à partir avant l'attente demandée.
                if cle[2] == "prolongation" and premier < (v["annee"], v["mois"]):
                    continue
                raise ValueError(f"Première ouverture incompatible pour {cle}")
            droits[cle] = Depart(v["annee"], v["mois"], pensions, v["trimestres_valides"],
                                 *v["conditions"])

    # Certains taux pleins au-delà de 2070 peuvent être précédés d'un
    # départ avec décote dans l'horizon. Reconstituer aussi ces références.
    liquider({(c, g, "plein"): v for (c, g), v in donnees.items() if (c, g, "plein") not in droits})
    autres = {}
    for (code, g), cas in donnees.items():
        plein = droits[code, g, "plein"]
        age = legal.age(g)[0]
        if code == SMIC or code in SEDENTAIRES:
            debut = 17 if code == SMIC else 19
            if g >= 1944:
                autres[code, g, "precoce"] = replace(communs[code], age_debut=debut).pour_le_portage(s, g)
        # Préserver les départs du premier taux plein déjà ouverts au
        # titre d'une carrière longue. Les autres peuvent différer.
        if plein.motif == "carriere_longue":
            continue
        if plein.date > g * 12 + round(age * 12) + 1 or "actif" in communs[code].affiliation:
            autres[code, g, "ouverture"] = dict(cas, regle=dict(cas["regle"], regle_liquidation="ouverture"))
        # Environ deux ans après le plus tardif des deux seuils (7,7 à
        # 8,4 trimestres, DREES 2024, fiche 17). Le moteur vérifie qu'une
        # pension du régime reçoit effectivement une majoration.
        # Inclure les assurés dont la liquidation suit l'horizon dans
        # le dénominateur, sinon leurs surcotes iraient aux seuls partants
        # d'avant 2071 et créeraient une rupture en fin de projection.
        if plein.annee >= 2004 and plein.majoration == 0:
            debut = max(plein.date - 12 * g - 1, round(12 * age))
            autres[code, g, "prolongation"] = dict(cas, attente={"plancher": (debut + 24) / 12})
    liquider(autres)
    intermediaires = {}
    for (code, g), cas in donnees.items():
        plein = droits[code, g, "plein"]
        ouverture = droits.get((code, g, "ouverture"), plein)
        if (ouverture.motif != "non_ouverte" and ouverture.date < plein.date
                and ouverture.taux < plein.taux - 1e-9):
            # Milieu de la fenêtre réalisable arrondi au trimestre inférieur.
            attente = ((plein.date - ouverture.date) // 6) * 3
            if attente:
                intermediaires[code, g, "entre"] = dict(autres[code, g, "ouverture"],
                                                       attente={"apres_le_taux_plein": attente / 12})
    liquider(intermediaires)
    return droits


def dossiers(simulateur, pensionnes):
    p = simulateur.parametres
    return memoire.memoriser_pour(p, ("options_liquidation", p),
                                  lambda: _simuler(simulateur, pensionnes))


def repartir(cas, g, poids, droits, taux, immediat, entree, *, longues=True, decote=True, surcote=True):
    """Répartir des fréquences de régime entre ses seuls profils admissibles.

    Isoler les carrières longues, puis les personnes qui liquident avec une minoration et
    celles qui poursuivent leur activité parmi le reste. Une fréquence
    irréalisable est limitée à la masse éligible. Si la pension est déjà
    majorée, elle est déduite de la cible de surcote.
    """
    regime = regime_principal(cas[0])
    total = somme_ordonnee(poids[c.code] for c in cas)
    if total <= 0:
        return {}

    def cible(motif):
        return total * taux[regime, motif].get(min(g, 1957), 0.0)

    courants = {c.code: droits[c.code, g, "plein"] for c in cas if (c.code, g, "plein") in droits}
    disponibles = dict.fromkeys(courants, 1.0)
    choix = defaultdict(list)

    if longues:
        precoces = {}
        for code, plein in courants.items():
            jeune = droits.get((code, g, "precoce"))
            if jeune and jeune.motif == "carriere_longue" and jeune.date <= plein.date:
                precoces[code] = jeune
        if regime == RG and SMIC in precoces:
            # Au sein du SMIC entré à 18 ans, isoler les cotisants avant 18 ans.
            f = entree(g, 17) / entree(g, 18)
            disponibles[SMIC] -= f
            choix[SMIC].append(replace(precoces[SMIC], part=f))
        if regime in LONGUES_1957 and precoces:
            # Décliner seulement les emplois sédentaires. La fréquence de
            # 1957 évolue avec celle des entrées avant 20 ans dans l'EIC.
            part = LONGUES_1957[regime] * entree(g, 19) / entree(1957, 19)
            capacite = somme_ordonnee(poids[c] for c in precoces)
            if capacite:
                f = min(1.0, total * part / capacite)
                for code, jeune in precoces.items():
                    disponibles[code] -= f
                    choix[code].append(replace(jeune, part=f))

    if decote:
        candidats = {}
        for code, plein in courants.items():
            debut = droits.get((code, g, "ouverture"), plein)
            if (debut.motif == "non_ouverte" or debut.date >= plein.date
                    or debut.taux >= plein.taux - 1e-9 or debut.majoration):
                continue
            entre = droits.get((code, g, "entre"))
            candidats[code] = [(debut, 1.0)]
            if (entre and entre.motif != "non_ouverte" and debut.date < entre.date < plein.date
                    and entre.taux < plein.taux - 1e-9 and not entre.majoration):
                candidats[code] = [(debut, immediat), (entre, 1 - immediat)]
        capacite = somme_ordonnee(poids[c] * disponibles[c] for c in candidats)
        fraction = min(1.0, cible("decote") / capacite) if capacite else 0.0
        if fraction:
            for code, dates in candidats.items():
                reserve = disponibles[code] * fraction
                disponibles[code] -= reserve
                choix[code].extend(replace(d, motif="decote", part=reserve * f) for d, f in dates if reserve * f)

    if surcote:
        deja = somme_ordonnee(poids[c] for c, d in courants.items() if d.majoration > 0)
        possibles = {}
        for code, plein in courants.items():
            suite = droits.get((code, g, "prolongation"))
            if (suite and suite.motif != "non_ouverte" and suite.date > plein.date
                    and suite.majoration > 0 and not plein.majoration):
                possibles[code] = suite
        capacite = somme_ordonnee(poids[c] * disponibles[c] for c in possibles)
        fraction = min(1.0, max(0.0, cible("surcote") - deja) / capacite) if capacite else 0.0
        for code, suite in possibles.items():
            f = disponibles[code] * fraction
            if f:
                disponibles[code] -= f
                choix[code].append(replace(suite, motif="surcote", part=f))

    for code, options in choix.items():
        plein = courants[code]
        if disponibles[code] > 0:
            options.insert(0, replace(plein, part=disponibles[code]))
    return {code: tuple(options) for code, options in choix.items()}


def grille(simulateur, pensionnes, poids, *, longues=True, decote=True, surcote=True):
    """Décliner un profil sans dupliquer sa survie dans la génération."""
    from .cout import _DEMI_TRANCHE, HORIZON
    racine = simulateur.parametres.racine_donnees
    frequences_regimes = frequences(racine)
    immediat = part_immediate(racine)
    groupes = defaultdict(list)
    for c in GRILLE_DU_COUT:
        regime = regime_principal(c)
        if regime in REGIMES:
            groupes[regime].append(c)
    generations = tuple(range(1938, HORIZON - 52 + 1))
    droits = dossiers(simulateur, pensionnes)
    entree = entrees(racine)
    options = {}
    for g in generations:
        for cas in groupes.values():
            parts = repartir(cas, g, poids(g + 65), droits, frequences_regimes,
                             immediat, entree, longues=longues, decote=decote, surcote=surcote)
            for code, issues in parts.items():
                options[code, g] = issues
    resultat = []
    for p in pensionnes:
        choix = tuple(options.get((p.code, p.generation + i), ())
                      for i in range(-_DEMI_TRANCHE, _DEMI_TRANCHE + 1))
        resultat.append(replace(p, choix=choix) if any(choix) else p)
    return resultat
