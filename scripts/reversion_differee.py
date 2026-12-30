"""Entrées en réversion par date d'effet et état matrimonial.

Une demande en attente n'est ni une pension en paiement ni un bénéficiaire
du stock. Le calcul porte sur les premières attributions tous régimes.
Les unions antérieures ne sont pas appariées dans le recensement.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import floor, isfinite

import reversion_autonome as r
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.somme import somme_ordonnee


@dataclass(frozen=True)
class Hypotheses:
    """Variantes d'exposition, de partage et de calendrier, avant calage."""
    exposition_ex: float = 1.0
    mois_suivant: float = 1 / 12
    a_la_retraite: bool = True
    duree_ex: float = 1.0
    duree_conjoint: float = 1.0

    def __post_init__(self):
        if not (0 <= self.exposition_ex <= 1 and 0 <= self.mois_suivant <= 1):
            raise ValueError("Proportion d'exposition ou de report hors domaine")
        if min(self.duree_ex, self.duree_conjoint) <= 0 or not isfinite(self.duree_ex + self.duree_conjoint):
            raise ValueError("Durées de mariage invalides")

    @property
    def part_ex(self):
        return self.duree_ex / (self.duree_ex + self.duree_conjoint)


CENTRAL = Hypotheses()
VARIANTES = {
    "delai_seul": Hypotheses(exposition_ex=0),
    "ex_seuls": Hypotheses(mois_suivant=0, a_la_retraite=False),
    "sans_attente_retraite": Hypotheses(a_la_retraite=False),
    "demi_exposition": Hypotheses(exposition_ex=0.5),
    "ex_court": Hypotheses(duree_conjoint=3),
    "ex_long": Hypotheses(duree_ex=3),
}


@dataclass(frozen=True)
class Detail:
    immediates_conjoints: float
    immediates_ex: float
    differees_conjoints: float
    differees_ex: float
    attente_debut: float
    mises_en_attente: float
    deces_attente: float
    attente_fin: float
    masse_conjoints_meur: float
    masse_ex_meur: float
    pension_conjoints_eur: float
    pension_ex_eur: float


@dataclass(frozen=True)
class BilanDetaille(r.Bilan, Detail):
    pass


def _ages_depart(racine, base):
    """Indicateur synthétique observé, figé après le dernier exercice connu."""
    ages = {}
    for ligne in r._lignes(racine / "reference/macro/age_conjoncturel_depart.csv"):
        an, s = int(ligne["annee"]), ligne["sexe"]
        if an <= base and s in r.SEXES:
            age = float(ligne["age"])
            if not 55 <= age <= 65 or (an, s) in ages:
                raise ValueError(f"Âge de départ incohérent en {an} pour {s}")
            ages[an, s] = age
    return ages


def _divorces(sim, etat, debut, fin):
    """Expositions de deux ex-époux encore en vie, par sexe du survivant.

    Pour une femme de 60 ans et son ancien mari supposé plus âgé de delta,
    on part des deux marges de divorcés. Chacune est conditionnée à la survie
    de l'autre depuis ce seuil. Après le dernier recensement, on fait vieillir
    les paires et on renouvelle uniquement la première classe d'âge.
    """
    mort = sim.mortalite
    pop = Population(sim.parametres.racine_donnees)
    dernier = r.DERNIER_RECENSEMENT
    ecart = sim.parametres.ecart_age_couple
    entier = floor(ecart)
    if not 0 <= ecart < 30:
        raise ValueError("Écart d'âge hors du champ matrimonial")
    repartition = ((entier, 1 - (ecart - entier)), (entier + 1, ecart - entier))
    paires = {}
    for an in range(debut, fin + 1):
        if an <= dernier:
            divorces = {}
            for s in r.SEXES:
                par_age = {a: etat[an, a, s, "divorce"] for a in range(60, 90)}
                par_age.update(r._normaliser(r._ages_eleves(mort, an, s), etat[an, 90, s, "divorce"]))
                divorces[s] = par_age
        suivants = {}
        # Nombre d'ex-conjoints exposés et part sans ex réciproque dans
        # les deux marges. Seule cette dernière peut concurrencer un conjoint.
        ex = defaultdict(float)
        surplus = defaultdict(float)
        for delta, poids in repartition:
            if not poids:
                continue
            sf = sh = 1.0
            for age in range(60, r.AGE_LIMITE - delta):
                age_h = age + delta
                if an <= dernier:
                    f = divorces["F"][age] * sh * poids
                    h = divorces["H"][age_h] * sf * poids
                elif age == 60:
                    f = poids * etat[dernier, age, "F", "divorce"] * pop.effectif(age, an) / pop.effectif(age, dernier)
                    h = poids * etat[dernier, age_h, "H", "divorce"] * pop.effectif(age_h, an) / pop.effectif(age_h, dernier)
                else:
                    f, h = paires[age, delta]
                pf = mort.survie_annuelle(age, an, "F") if age + 1 < r.AGE_LIMITE else 0.0
                ph = mort.survie_annuelle(age_h, an, "H") if age_h + 1 < r.AGE_LIMITE else 0.0
                for cle, n, autre, proba in (
                    (("F", age + 1), f, h, pf * (1 - ph)),
                    (("H", age_h + 1), h, f, ph * (1 - pf)),
                ):
                    if proba:
                        ex[cle] += n * proba
                        surplus[cle] += max(0, n - autre) * proba
                suivants[age + 1, delta] = f * pf * ph, h * pf * ph
                sf *= pf
                sh *= ph
        paires = suivants
        yield an, ex, surplus


def _partager(conjoints, ex, surplus, part):
    """Un droit par défunt, même si les deux dates d'effet diffèrent."""
    concours = min(conjoints, surplus)
    return conjoints - concours * part, ex - concours * (1 - part)


def _dates(age, age_depart, report):
    """Âge à la clôture du décès. Les mois de décembre passent en janvier.

    Si l'ouverture attend la retraite propre, interpoler les deux âges
    encadrant l'indicateur DREES. Le report de décembre ne se cumule pas
    avec une attente qui franchit déjà le changement d'année.
    """
    reste = max(0.0, age_depart - age)
    entier = floor(reste)
    fraction = reste - entier
    if entier:
        return ((entier, 1 - fraction), (entier + 1, fraction))
    differe = fraction + (1 - fraction) * report
    return ((0, 1 - differe), (1, differe))


class Ouvertures:
    """Conserver les personnes pour le stock et les fractions pour les euros."""

    def __init__(self):
        self.effectifs = {s: defaultdict(float) for s in r.SEXES}
        self.unites = {s: defaultdict(float) for s in r.SEXES}
        self.n = defaultdict(float)
        self.parts = defaultdict(float)
        self.attente = defaultdict(float)

    def ouvrir(self, sexe, age, ex, differe, n, droits):
        self.effectifs[sexe][age] += n
        self.unites[sexe][age] += droits
        self.n[sexe, ex, differe] += n
        self.parts[sexe, ex] += droits

    def detail(self, calage, pensions, indice):
        def total(valeur):
            return somme_ordonnee(valeur(s) * calage.attribution[s] for s in r.SEXES)

        def entrees(ex, differe):
            return total(lambda s: self.n[s, ex, differe])

        def masse(ex):
            return total(lambda s: self.parts[s, ex] * pensions[s] * 12 * indice * calage.montant) / 1e6

        def moyenne(ex):
            n = entrees(ex, False) + entrees(ex, True)
            return masse(ex) * 1e6 / n if n else 0.0

        file = [total(lambda s: self.attente[s, k]) for k in ("debut", "ajouts", "deces", "fin")]
        return Detail(entrees(False, False), entrees(True, False), entrees(False, True),
                      entrees(True, True), *file, masse(False), masse(True), moyenne(False), moyenne(True))


def _avancer(mort, an, attente, bilan):
    """Les décès avant liquidation ne sont pas des sorties de pensions."""
    futurs = []
    for sexe, age, ex, reste, n, droits in attente:
        p = mort.survie_annuelle(age, an, sexe) if age + 1 < r.AGE_LIMITE else 0.0
        bilan.attente[sexe, "debut"] += n
        bilan.attente[sexe, "deces"] += n * (1 - p)
        if not p:
            continue
        if reste == 1:
            bilan.ouvrir(sexe, age + 1, ex, True, n * p, droits * p)
        else:
            futurs.append((sexe, age + 1, ex, reste - 1, n * p, droits * p))
            bilan.attente[sexe, "fin"] += n * p
    return futurs


def _calendrier(sim, etat, base, fin, hypothese, *, renouvellement=None, reference_2020=False):
    # La plus jeune ex-épouse a 61 ans à la clôture. Quatre années suffisent
    # pour purger la file initiale avant le premier exercice du calage.
    premier = base - r.FENETRE + 1
    if reference_2020:
        premier = min(premier, 2020)
    debut = premier - 4
    mariages = r._couples(sim, etat, fin, tendance=False, debut=debut, renouvellement=renouvellement)
    retraite = _ages_depart(sim.parametres.racine_donnees, base)
    attente = []
    for an, ex, surplus in _divorces(sim, etat, debut, fin):
        bilan = Ouvertures()
        attente = _avancer(sim.mortalite, an, attente, bilan)
        for sexe in r.SEXES:
            actuels = mariages[an][sexe]
            depart = retraite[min(an, base), sexe] if hypothese.a_la_retraite else 0
            ages = sorted(set(actuels).union(a for s, a in ex if s == sexe))
            for age in ages:
                cle = sexe, age
                c = actuels.get(age, 0)
                e = ex[cle] * hypothese.exposition_ex
                u = surplus[cle] * hypothese.exposition_ex
                uc, ue = _partager(c, e, u, hypothese.part_ex)
                for ancien, n, parts in ((False, c, uc), (True, e, ue)):
                    if not n:
                        continue
                    for delai, p in _dates(age, depart if ancien else 0, hypothese.mois_suivant):
                        if not p:
                            continue
                        if delai:
                            attente.append((sexe, age, ancien, delai, n * p, parts * p))
                            bilan.attente[sexe, "ajouts"] += n * p
                            bilan.attente[sexe, "fin"] += n * p
                        else:
                            bilan.ouvrir(sexe, age, ancien, False, n * p, parts * p)
        if an >= premier:
            yield an, bilan


def simuler(sim, indices, *, base=r.BASE, hypothese=CENTRAL, trace=None):
    """Calibrer les ouvertures effectives, y compris le report d'avant la base."""
    r._verifier_indices(indices, base)
    racine = sim.parametres.racine_donnees
    etat = r._etat(racine)
    comptes = dict(_calendrier(sim, etat, base, max(indices), hypothese))
    flux = {an: bilan.effectifs for an, bilan in comptes.items()}
    unites = {an: bilan.unites for an, bilan in comptes.items()}
    bilans, reference, calage = r._servir(sim, indices, base, etat, flux, unites, trace=trace)
    pensions = r.lire_drees(racine / "reference/macro/reversion_drees.csv", fin=base).montant_derive
    for an, b in bilans.items():
        detail = comptes[an].detail(calage, pensions, indices[an])
        bilans[an] = BilanDetaille(**vars(b), **vars(detail))
    return bilans, reference, calage
