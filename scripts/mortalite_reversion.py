"""Mortalité des titulaires d'une réversion en paiement.

Les deux rapports 90+ sont estimés sur les transitions matrimoniales,
jamais sur l'écart de dépenses ni sur la pyramide à prévoir.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import isfinite, sqrt

import reversion_autonome as r
from retraite_notionnelle.somme import somme_ordonnee as total


@dataclass(frozen=True)
class Hypothese:
    differentielle: bool = True
    raccord: bool = True
    milieu: bool = True
    pyramide: bool = True
    ex_conjoints: bool = True
    caler_raccord: bool = True
    exposants: dict[str, float] | None = None


CENTRAL = Hypothese()
VARIANTES = {
    "sans_differentielle": Hypothese(differentielle=False),
    "sans_raccord": Hypothese(raccord=False),
    "raccord_brut": Hypothese(caler_raccord=False),
    "sans_milieu": Hypothese(milieu=False),
    "sans_pyramide": Hypothese(pyramide=False),
}


def esperance(survies, facteur):
    """Durée de vie résiduelle en années, par intégration trapézoïdale."""
    valeur, p = 0., 1.
    for annuelle in survies:
        suivant = p * annuelle**facteur
        valeur += (p + suivant)/2
        p = suivant
    return valeur


def exposant(survies, cible):
    """Ajuster le niveau de la force de mortalité sur l'espérance publiée."""
    survies = tuple(survies)
    if not all(0 <= p <= 1 for p in survies) or not 0 < cible < len(survies):
        raise ValueError("Espérance ou probabilités de survie invalides")
    bas, haut = 0., 2.
    while esperance(survies, haut) > cible:
        haut *= 2
        if not isfinite(haut):
            raise ValueError("Niveau de mortalité hors de la plage de raccord")
    for _ in range(50):
        milieu = (bas + haut)/2
        if esperance(survies, milieu) > cible:
            bas = milieu
        else:
            haut = milieu
    if abs(esperance(survies, milieu)-cible) > 1e-10:
        raise ValueError("Raccord incompatible avec l'espérance de vie")
    return milieu


def avec_raccord(sim, h):
    """Préserver les deux e60 observées sur la seule année sans quotients."""
    if not h.raccord or not h.caler_raccord or h.exposants is not None:
        return h
    fichier = sim.parametres.racine_donnees / "reference/mortalite/esperances_vie.csv"
    cibles = {l["sexe"]: float(l["valeur"]) for l in r._lignes(fichier)
              if l["annee"] == "2025" and l["mesure"] == "e60"}
    if set(cibles) != set(r.SEXES):
        raise ValueError("Espérances à 60 ans manquantes en 2025")
    return replace(h, exposants={s: exposant(
        [_raccord(sim.mortalite, a, s) for a in range(60, r.AGE_LIMITE)], cibles[s])
        for s in r.SEXES})


def _raccord(mort, age, sexe, exposants=None):
    # Dernière observation 2024, premier millésime INSEE projeté 2026.
    p = sqrt(mort.survie_annuelle(age, 2024, sexe) * mort.survie_annuelle(age, 2026, sexe))
    return p if exposants is None else p**exposants[sexe]


class Raccord:
    """Même raccord pour les deux conjoints et les dossiers en attente.

    Seuls les titulaires de droits en paiement reçoivent le différentiel.
    """
    def __init__(self, table, exposants):
        self.table = table
        self.exposants = exposants

    def survie_annuelle(self, age, an, sexe):
        if an == 2025:
            return _raccord(self.table, age, sexe, self.exposants)
        return self.table.survie_annuelle(age, an, sexe)


def survie_population(mort, age, an, sexe, h=CENTRAL):
    """Le titulaire a atteint son âge révolu au cours de l'année passée."""
    if age+1 >= r.AGE_LIMITE:
        return 0.0
    a = age+0.5 if h.milieu else age
    if an == 2025 and h.raccord:
        return _raccord(mort, a, sexe, h.exposants)
    return mort.survie_annuelle(a, an, sexe)


def ages_eleves(mort, pop, etat, an, h=CENTRAL):
    """Répartir le groupe ouvert sur les générations réellement présentes.

    Les effectifs INSEE par année d'âge s'arrêtent à 104 ans. La proportion
    par sexe est approchée par celle à 89 ans et les survies relatives.
    Au-delà de 104 ans on prolonge chaque sexe par sa propre survie.
    """
    if not h.pyramide:
        return {s: r._normaliser(r._ages_eleves(mort, an, s), 1.) for s in r.SEXES}
    repere = min(an, r.DERNIER_RECENSEMENT)
    sexes = {s: total(etat[repere, 89, s, e] for e in ETATS) for s in r.SEXES}
    poids = {s: {} for s in r.SEXES}
    for a in range(90, r.AGE_LIMITE):
        for s in r.SEXES:
            sexes[s] *= survie_population(mort, a-1, an, s, h)
        if a <= 104:
            sexes = r._normaliser(sexes, pop.effectif(a, an))
        for s in r.SEXES:
            poids[s][a] = sexes[s]
    return {s: r._normaliser(poids[s], 1.) for s in r.SEXES}


ETATS = ("veuf", "marie", "divorce", "celibataire")


def transitions(sim, pop, etat, h=CENTRAL):
    """Comparer les 89 ans ou plus du 1er janvier aux 90+ un an après.

    Repondérer la clôture pour que le total des quatre états retrouve
    la survie de la population. Décomposer la baisse des mariés entre
    décès propre et décès du conjoint avec survie du titulaire.
    """
    mort = sim.mortalite
    for an in range(2006, r.DERNIER_RECENSEMENT):
        poids = ages_eleves(mort, pop, etat, an, h)
        for s, autre, sens in (("F", "H", 1), ("H", "F", -1)):
            debut = {e: etat[an, 89, s, e] + etat[an, 90, s, e] for e in ETATS}
            fin = {e: etat[an+1, 90, s, e] for e in ETATS}
            q89 = 1 - survie_population(mort, 89, an, s, h)
            q90 = total(p*(1 - survie_population(mort, a, an, s, h)) for a, p in poids[s].items())
            deces = {e: etat[an, 89, s, e]*q89 + etat[an, 90, s, e]*q90 for e in ETATS}
            rapport = (total(debut.values()) - total(deces.values())) / total(fin.values())
            mariages = {89: etat[an, 89, s, "marie"],
                         **{a: p*etat[an, 90, s, "marie"] for a, p in poids[s].items()}}
            delta = sens * sim.parametres.ecart_age_couple
            veuvages = total(n * survie_population(mort, a, an, s, h)
                             * (1-survie_population(mort, a+delta, an, autre, h))
                             for a, n in mariages.items())
            part = veuvages / (deces["marie"] + veuvages)
            ouvertures = part * (debut["marie"] - rapport*fin["marie"])
            pertes = debut["veuf"] + ouvertures - rapport*fin["veuf"]
            yield dict(annee=an, sexe=s, debut_89=debut["veuf"], fin_90=fin["veuf"],
                       ajustement=rapport, nouveaux_veufs=ouvertures, pertes=pertes,
                       attendues=deces["veuf"], attendues_89=etat[an, 89, s, "veuf"]*q89)


def rapports(lignes, fin=r.DERNIER_RECENSEMENT):
    """Rapport des sommes, pondéré par le nombre de décès attendus."""
    lignes = list(lignes)
    facteurs = {}
    for s in r.SEXES:
        obs = [l for l in lignes if l["annee"] < fin and l["sexe"] == s]
        # Les 89 ans entrent dans la tranche à la clôture. Ils sont
        # encore au risque ordinaire au début de la période.
        attendues = total(l["attendues"]-l["attendues_89"] for l in obs)
        pertes = total(l["pertes"]-l["attendues_89"] for l in obs)
        if not (0 < pertes < total(l["debut_89"] for l in obs) and 0 < attendues < float("inf")):
            raise ValueError(f"Bilan des veufs invalide pour {s}")
        facteurs[s] = pertes/attendues
    return facteurs


def _profil_ouverture(sim, profil, pop, etat, an, h, *, veufs):
    """Conserver les marges par sexe et, en base 2024, par tranche d'âge."""
    if not h.pyramide and not veufs:
        # Conserver alors la pyramide stationnaire de la version témoin,
        # datée de 2024, y compris pour les quatre années du calage.
        return
    poids = ages_eleves(sim.mortalite, pop, etat, an, h)
    for s in r.SEXES:
        p = profil[s]
        masse = total(x for a, x in p.items() if a >= 90)
        p.update({a: masse*x for a, x in poids[s].items()})
        if veufs and h.ex_conjoints:
            # Avant la première pyramide DREES, la répartition des veufs
            # légaux omet les divorcés dont l'ex-conjoint est déjà décédé.
            adultes = total(x for a, x in p.items() if a >= 60)
            # À âge et sexe fixés, approcher la probabilité de décès de
            # l'ex par la part de veufs parmi les veufs et les mariés.
            candidats = {}
            for a in range(60, r.AGE_LIMITE):
                v, m, d = (etat[an, min(a, 90), s, e] for e in ("veuf", "marie", "divorce"))
                candidats[a] = (v + d*v/(v+m)) * poids[s].get(a, 1.)
            p.update(r._normaliser(candidats, adultes))


def coefficient(cellules, cible):
    """Résoudre somme(n * min(1, k*q)) = cible, sorties terminales à part.

    À chaque passage retirer les cellules qui dépasseraient la totalité du
    stock. Les autres supportent le solde proportionnellement à leur risque.
    """
    cellules = tuple(cellules)
    if any(n < 0 or q < 0 or not (isfinite(n) and isfinite(q)) for n, q, _ in cellules):
        raise ValueError("Exposition ou risque de sortie invalide")
    libres = [(n, q) for n, q, terminal in cellules if not terminal and n*q > 0]
    reste = cible - total(n for n, q, terminal in cellules if terminal)
    if not 0 < reste < total(n for n, q in libres):
        raise ValueError("Nombre de sorties incompatible avec les expositions")
    while libres:
        k = reste / total(n*q for n, q in libres)
        saturees = [n for n, q in libres if k*q > 1]
        if not saturees:
            if not isfinite(k) or k <= 0:
                raise ValueError("Coefficient de sorties non positif ou infini")
            return k
        reste -= total(saturees)
        libres = [(n, q) for n, q in libres if k*q <= 1]
    raise ValueError("Aucune exposition pour le calage des sorties")


@dataclass(frozen=True)
class Loi:
    hypothese: Hypothese
    facteurs: dict[str, float]

    def risque(self, mort, a, an, s):
        q = 1 - survie_population(mort, a, an, s, self.hypothese)
        return q*self.facteurs[s] if a >= 90 else q

    def survie(self, mort, k, a, an, s):
        if a+1 >= r.AGE_LIMITE:
            return 0.0
        return max(0., 1-k*self.risque(mort, a, an, s))


@dataclass(frozen=True)
class Ajustement:
    loi: Loi
    coefficient: float
    pertes: dict[tuple[int, str], float]


def preparer(sim, etat, drees, pop, base, profil, profils, h):
    """Produire une loi commune au calage et à tous les passages annuels."""
    if base == 2024:
        h = avec_raccord(sim, h)
    facteurs = (rapports(transitions(sim, pop, etat, h)) if h.differentielle
                else dict.fromkeys(r.SEXES, 1.))
    loi = Loi(h, facteurs)
    if base == 2024:
        _profil_ouverture(sim, profil, pop, etat, base+1, h, veufs=False)
    cellules = {}
    for an, ages in profils.items():
        _profil_ouverture(sim, ages, pop, etat, an, h, veufs=base == 2020)
        n = r._effectifs(drees, an-1)
        for s in r.SEXES:
            cellules[an, s] = [(n[s]*p, loi.risque(sim.mortalite, a, an, s), a+1 >= r.AGE_LIMITE)
                               for a, p in ages[s].items()]
    cible = total(drees.stock[an-1]+drees.entrees[an]-drees.stock[an] for an in profils)
    k = coefficient([x for groupe in cellules.values() for x in groupe], cible)
    sorties = {cle: total(n if terminal else n*min(1., k*q) for n, q, terminal in groupe)
               for cle, groupe in cellules.items()}
    return Ajustement(loi, k, sorties)
