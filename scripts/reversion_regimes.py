"""Entrées, sorties et vieillissement des droits de réversion par caisse.

Une personne peut relever de plusieurs régimes. Chaque cohorte garde ses
probabilités d'affiliation et sa répartition des euros jusqu'à extinction.
La rétrospective de 2020 n'ouvre pas les stocks par caisse de 2024.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from math import floor, isfinite
from pathlib import Path
from types import SimpleNamespace

import mortalite_reversion as mr
import reversion_autonome as r
import reversion_differee as diff
from extraire_stocks_reversion import CAISSES, CHAMPS
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.somme import somme_ordonnee as total

TOUS = "tous_regimes"
AGES = r.AGES
# Règles ordinaires documentées dans data/reference/regles/reversion_*.yaml.
# Les dispenses liées aux enfants et à l'invalidité ne sont pas observées.
SANS_AGE = ("fonction_publique_etat_civile", "fonction_publique_etat_militaire",
            "cnracl", "fspoeie", "erafp", "cnieg", "crpcen", "sncf")
PRECOCES = {0: SANS_AGE, 50: (*SANS_AGE, "ircantec")}
CHAMPS_FLUX = ("stock_debut", "sorties", "age_entrant", "age_sortant", "entrees", "stock_fin",
               "masse_debut_meur", "masse_sorties_meur", "masse_age_entrant_meur",
               "masse_age_sortant_meur", "masse_entrees_meur", "masse_fin_meur")


@dataclass(frozen=True)
class Variante:
    regimes: bool = True
    jeunes: bool = True
    couples: bool = True
    exposition_fixe: bool = False


CENTRAL = Variante()
VARIANTES = {
    "age_seul": Variante(regimes=False),
    "sans_jeunes": Variante(jeunes=False),
    "jeunes_fixes": Variante(exposition_fixe=True),
    "sans_renouvellement": Variante(couples=False),
}


def tranche(age):
    return min(age // 5 * 5, 90) if age >= 50 else 0


def renouvellement(sim, etat, fin=r.DERNIER_RECENSEMENT):
    """Renouvellement net des couples au-delà de la survie des deux époux.

    Les hommes qui viennent d'avoir 60 ans sont ajoutés séparément.
    Utiliser les rapports de sommes évite de donner le même poids aux
    petites et aux grandes générations.
    """
    exposition, suivants = defaultdict(float), defaultdict(float)
    ecart = sim.parametres.ecart_age_couple
    d = floor(ecart)
    mort = sim.mortalite
    for an in range(2006, fin):
        for delta, poids in ((d, 1 - (ecart-d)), (d+1, ecart-d)):
            ages = {a: etat[an, a, "H", "marie"] for a in range(60, 90)}
            ages.update(r._normaliser(r._ages_eleves(mort, an, "H", delta), etat[an, 90, "H", "marie"]))
            for a, n in ages.items():
                h = mort.survie_annuelle(a, an, "H") if a+1 < r.AGE_LIMITE else 0.0
                f = mort.survie_annuelle(a-delta, an, "F")
                exposition[min(90, (a+1)//10*10)] += n * poids * h * f
        for a in range(61, 91):
            suivants[min(90, a//10*10)] += etat[an+1, a, "H", "marie"]
    return {a: suivants[a]/n for a, n in exposition.items()}


def _jeunes(macro):
    """Poids relatifs avant 60 ans. Les taux EIR 2020 sont des prévalences.

    Le dernier groupe complet de générations diffère d'une tranche à
    l'autre. On ne soustrait que des taux de la même génération.
    """
    taux = {(l["periode"], l["modalite"]): float(l["part_pct"]) / 100
            for l in r._lignes(macro / "reversion_beneficiaires.csv") if l["champ"] == "generations"}
    accroissement = {49: taux["1966_1970", "moins_50"]}
    for a, g, debut, fin in ((50, "1961_1965", "moins_50", "50_54"),
                             (55, "1956_1960", "50_54", "55_59")):
        variation = (taux[g, fin] - taux[g, debut]) / 5
        if not 0 <= variation <= 1:
            raise ValueError(f"Taux EIR incohérents pour la génération {g}")
        accroissement.update(dict.fromkeys(range(a, a+5), variation))
    # Les moins de 50 ans sont regroupés à 49 ans comme dans la pyramide DREES.
    return accroissement


def _expositions(sim, pop, taux, an, sexe):
    # Suivre la taille des générations et le risque de décès du conjoint.
    # Pour une femme survivante, son conjoint est en moyenne plus âgé.
    sens, autre = (1, "H") if sexe == "F" else (-1, "F")
    delta = sens * sim.parametres.ecart_age_couple
    survie = sim.mortalite.survie_annuelle
    poids = {}
    for a, p in taux.items():
        age = a - 1 + delta
        risque = (1 - survie(age, an, autre)) / (1 - survie(age, 2020, autre))
        poids[a] = p * pop.effectif(a-1, an) * risque
    return poids


def _redistribuer(sim, pop, comptes, taux, effectif, fixe):
    """Compléter les âges absents de l'état matrimonial à volume constant.

    Les profils de 60 ans ou plus gardent leurs proportions relatives.
    Les ex-conjoints dont le mariage est dissous et les délais continuent
    de déterminer le nombre et les fractions de droits de chaque sexe.
    """
    for sexe in r.SEXES:
        reference = total(comptes[2020].effectifs[sexe].values())
        for an, o in comptes.items():
            n = total(o.effectifs[sexe].values())
            exposition = _expositions(sim, pop, taux, 2020 if fixe else an, sexe)
            part = {a: p / effectif * (1 if fixe else reference / n) for a, p in exposition.items()}
            if not 0 <= total(part.values()) < 1:
                raise ValueError(f"Trop d'entrées avant 60 ans en {an}")
            for valeurs in (o.effectifs[sexe], o.unites[sexe]):
                m = total(valeurs.values())
                poids = {a: m * p for a, p in part.items()}
                adultes = {a: x for a, x in valeurs.items() if a >= 60}
                poids.update(r._normaliser(adultes, m - total(poids.values())))
                valeurs.clear()
                valeurs.update(poids)


def _profils(sim, etat, drees, base, pop, taux):
    profil = r._profil(drees, etat, sim.mortalite, base)
    profils = {}
    for an in range(base-r.FENETRE+1, base+1):
        if base == 2020:
            # Au premier janvier de chaque exercice, et non à sa clôture.
            profils[an] = r._profil(drees, etat, sim.mortalite, an)
            # L'état matrimonial commence à 60 ans. Cumuler les taux EIR
            # plus jeunes pour compléter le stock, à total inchangé.
            cumul = 0.0
            parts = {}
            for a, p in sorted(taux.items()):
                cumul += p
                parts[a] = cumul * pop.effectif(a, an) / drees.stock[an-1]
            for s in r.SEXES:
                profils[an][s] = {**parts, **r._normaliser(profils[an][s], 1-total(parts.values()))}
        else:
            # Transposer la seule pyramide publiée aux cohortes présentes
            # à l'ouverture de l'exercice, avant la projection des sorties.
            def taille(a, date):
                if a < 50:
                    return pop.effectif(49, date)
                debut = min(90, a//5*5)
                return pop.effectif_tranche(debut, 104 if debut == 90 else debut+4, date)

            profils[an] = {s: r._normaliser(
                {a: p * taille(a, an) / taille(a, base+1) for a, p in profil[s].items()}, 1)
                for s in r.SEXES}
    return (profils[base] if base == 2020 else profil), profils


def _stocks(racine):
    caisses = {}
    chemin = racine / "reference/regimes/stocks_reversion.csv"
    for l in r._lignes(chemin):
        code = l["caisse"]
        if tuple(l) != CHAMPS or code not in CAISSES.values() or code in caisses:
            raise ValueError(f"Régime inconnu ou en double dans {chemin}")
        f, h, n = (int(l[k]) for k in ("femmes", "hommes", "ensemble"))
        if min(f, h, n) <= 0 or abs(f+h-n) > 10 or not 0 <= int(l["seules"]) <= n:
            raise ValueError(f"Stock incohérent pour {code}")
        variation = l["evolution_2019_pct"] or l["evolution_2023_pct"]
        facteur = 1 + float(variation)/100
        if facteur <= 0 or not isfinite(facteur):
            raise ValueError(f"Évolution incohérente pour {code}")
        caisses[code] = (r._normaliser({"F": f, "H": h}, n), facteur, 2019 if l["evolution_2019_pct"] else 2023)
    if set(caisses) != set(CAISSES.values()):
        raise ValueError("Stocks de réversion incomplets")
    return caisses


@dataclass(frozen=True)
class Repartition:
    # Par caisse, nombre d'affiliations et fraction des euros par personne.
    effectifs: dict[str, float]
    euros: dict[str, float]
    pension: float


def _recents(sim, calage, comptes, profil, n, s):
    """Part des attributions de 2021–24 encore présentes à fin 2024.

    Le stock par âge et sexe de la DREES reste la marge de référence.
    Les nouveaux droits ne peuvent en représenter plus de 100 %.
    """
    vivants = {}
    for an in range(2021, 2025):
        vivants = {a+1: p * _survie(sim, calage, a, an, s)
                   for a, p in vivants.items() if a+1 < r.AGE_LIMITE}
        for a, p in comptes[an].effectifs[s].items():
            vivants[a] = vivants.get(a, 0) + p * calage.attribution[s]
    parts = {t: total(p for a, p in profil.items() if tranche(a) == t) for t in AGES[2:]}
    recents = {t: min(1.0, total(p for a, p in vivants.items() if tranche(a) == t) / (n*part))
               for t, part in parts.items()}
    moyenne = total(parts[t] * x for t, x in recents.items()) / total(parts.values())
    return recents, moyenne


def _cles(sim, drees, profil, calage, masse, fraction_precoce, comptes):
    """Distinguer le portefeuille existant des affiliations nouvelles.

    Sur la période observée, N1 = survie * N0 + entrées encore présentes.
    Appliquer le bilan à chaque caisse et au compte de personnes donne la
    part des entrées encore présentes qui touchent cette caisse.
    """
    racine = sim.parametres.racine_donnees
    caisses = _stocks(racine)
    montants = {l["caisse"]: float(l["masse_meur"]) for l in r._lignes(
        racine / "reference/macro/droits_derives.csv")
        if l["annee"] == "2024" and l["caisse"] in caisses}
    if montants.keys() != caisses.keys() or not all(isfinite(x) and x > 0 for x in montants.values()):
        raise ValueError("Masses EACR par régime absentes ou invalides")
    montants = r._normaliser(montants, masse)
    n24 = r._effectifs(drees, 2024)
    cle = {}
    for s in r.SEXES:
        tarifs, stock, entree = {}, {}, {}
        # Même structure par âge à sexe donné à défaut de pyramides par caisse.
        survie = {}
        for debut in (2019, 2023):
            vivants = profil[s].copy()
            for an in range(debut+1, 2025):
                vivants = {a+1: p * _survie(sim, calage, a, an, s)
                           for a, p in vivants.items() if a+1 < r.AGE_LIMITE}
            survie[debut] = total(vivants.values())
        for c, (n, facteur, debut) in caisses.items():
            tarif = montants[c] / total(n[t] * drees.montant_derive[t] for t in r.SEXES)
            tarifs[c] = tarif * drees.montant_derive[s]
            stock[c] = n[s]/n24[s]
            # À sexe connu, on suppose la même répartition F/H au départ.
            nouveaux = n[s] * (1-survie[debut]/facteur)
            denom = n24[s] - r._effectifs(drees, debut)[s] * survie[debut]
            if denom <= 0:
                raise ValueError("Aucune entrée survivante sur la période")
            entree[c] = min(1.0, max(0.0, nouveaux/denom))

        def charger(poids):
            if min(poids.values()) < 0 or max(poids.values()) > 1 or total(poids.values()) < 1-1e-10:
                raise ValueError(f"Probabilités d'affiliation incohérentes pour {s} {poids}")
            euros = {c: p * tarifs[c] for c, p in poids.items()}
            return Repartition(poids, r._normaliser(euros, 1.0), total(euros.values()))

        def precoces(initial, parts, fractions):
            # Une seule caisse d'ouverture avant 55 ans. Conserver les
            # marges en retirant ces affiliations du groupe des 55 ans et plus.
            residu = parts.copy()
            for a, eligibles in PRECOCES.items():
                droits = r._normaliser({c: parts[c] for c in eligibles}, 1.0)
                poids = {c: droits.get(c, 0) for c in parts}
                cle[s, initial, a] = charger(poids)
                for c in parts:
                    residu[c] -= fractions[a]*poids[c]
            return {c: p / (1 - total(fractions.values())) for c, p in residu.items()}

        jeunes = {t: total(p for a, p in profil[s].items() if tranche(a) == t) for t in PRECOCES}
        adultes = precoces(True, stock, jeunes)
        suite = precoces(False, entree, fraction_precoce)
        cle[s, False, 55] = charger(suite)
        # Réconcilier la pyramide 2024 et les stocks par caisse. Un régime
        # en expansion pèse plus là où les droits récents sont nombreux.
        recents, moyenne = _recents(sim, calage, comptes, profil[s], n24[s], s)
        anciens = {c: (adultes[c] - moyenne*suite[c]) / (1-moyenne) for c in caisses}
        for a, part in recents.items():
            cle[s, True, a] = charger({c: part*suite[c] + (1-part)*anciens[c] for c in caisses})
    return cle


def _survie(sim, calage, a, an, sexe):
    return calage.survie(sim.mortalite, a, an, sexe)


def _bloc():
    return {a: [0.0]*12 for a in AGES}


def _ventiler(an, blocs, cles, journal):
    """Les six colonnes de personnes se dédoublonnent, les six masses s'ajoutent."""
    for code in (TOUS, *CAISSES.values()) if cles else (TOUS,):
        cellules = _bloc()
        for groupe, lignes in blocs.items():
            n, m = (1, 1) if code == TOUS else (cles[groupe].effectifs[code], cles[groupe].euros[code])
            for a, x in lignes.items():
                v = cellules[a]
                for i in range(6):
                    v[i] += x[i]*n
                    v[i+6] += x[i+6]*m
        for a, v in cellules.items():
            journal.append(dict(annee=an, caisse=code, age_min=a, **dict(zip(CHAMPS_FLUX, v, strict=True))))


def _avancer(sim, an, stock, ouvertures, coefs, pensions, indice, cles, journal):
    """Une cohorte conserve les caisses et les montants de son année d'entrée."""
    blocs = defaultdict(_bloc)
    suivants = {}
    n0 = m0 = vivants = masse = 0.0
    survies = {}
    for (groupe, a), (n, m) in stock.items():
        s = groupe[0]
        if (s, a) not in survies:
            survies[s, a] = _survie(sim, coefs, a, an, s)
        p = survies[s, a]
        n0 += n
        m0 += m
        vivants += n*p
        masse += m*p
        if journal is not None:
            ligne = blocs[groupe][tranche(a)]
            ligne[0] += n
            ligne[6] += m
            ligne[1] += n*(1-p)
            ligne[7] += m*(1-p)
            if tranche(a+1) != tranche(a):
                arrivee = blocs[groupe][tranche(a+1)]
                ligne[3] += n*p
                ligne[9] += m*p
                arrivee[2] += n*p
                arrivee[8] += m*p
        if p:
            suivants[groupe, a+1] = (n*p, m*p)

    entrees = femmes = montant = 0.0
    for s in r.SEXES:
        for a, x in ouvertures.effectifs[s].items():
            groupe = (s, False, min(55, tranche(a)))
            n = coefs.attribution[s] * x
            m = coefs.attribution[s] * ouvertures.unites[s][a] * pensions[s] * 12 * coefs.montant * indice / 1e6
            if journal is not None:
                ligne = blocs[groupe][tranche(a)]
                ligne[4] += n
                ligne[10] += m
            avant_n, avant_m = suivants.get((groupe, a), (0, 0))
            suivants[groupe, a] = (avant_n+n, avant_m+m)
            entrees += n
            montant += m
            if s == "F":
                femmes += n
    femmes_fin = total(n for ((s, _, _), a), (n, m) in suivants.items() if s == "F")
    if journal is not None:
        for (groupe, a), (n, m) in suivants.items():
            ligne = blocs[groupe][tranche(a)]
            ligne[5] += n
            ligne[11] += m
        _ventiler(an, blocs, cles, journal)
    b = r.Bilan(n0, vivants, entrees, vivants+entrees, m0, masse, montant*1e6/entrees if entrees else 0,
                montant, masse+montant, (m0+masse+montant)/2, femmes_fin, femmes)
    return suivants, diff.BilanDetaille(**vars(b), **vars(ouvertures.detail(coefs, pensions, indice)))


def simuler(sim, indices, *, base=r.BASE, journal=None, regimes=True, jeunes=True, couples=True,
            exposition_fixe=False, mortalite=None):
    """Simuler les personnes et les pensions sans utiliser de cible de dépense."""
    r._verifier_indices(indices, base)
    racine = sim.parametres.racine_donnees
    macro = racine / "reference/macro"
    drees = r.lire_drees(macro / "reversion_drees.csv", fin=base)
    etat = r._etat(racine)
    pop = Population(racine)
    rho = renouvellement(sim, etat) if couples else None
    couples_sim = sim
    if mortalite is not None and mortalite.raccord and max(indices) >= 2025:
        mortalite = mr.avec_raccord(sim, mortalite)
        couples_sim = SimpleNamespace(parametres=sim.parametres,
                                      mortalite=mr.Raccord(sim.mortalite, mortalite.exposants))
    comptes = dict(diff._calendrier(couples_sim, etat, base, max(indices), diff.CENTRAL,
                                    renouvellement=rho, reference_2020=True))
    taux = _jeunes(macro) if jeunes else {}
    if jeunes:
        _redistribuer(couples_sim, pop, comptes, taux, drees.entrees[2020], exposition_fixe)
    profil, profils = _profils(sim, etat, drees, base, pop, taux)
    ajustement = None
    if mortalite is not None:
        ajustement = mr.preparer(sim, etat, drees, pop, base, profil, profils, mortalite)
    prix = r._prix_decembre(racine, base)
    masses = r._serie(macro/"droits_derives.csv", "masse_meur", base-r.FENETRE, base)
    masses = {a: v*prix[a] for a, v in masses.items()}
    flux = {an: o.effectifs for an, o in comptes.items()}
    unites = {an: o.unites for an, o in comptes.items()}

    def caler():
        return r._caler(sim, base, drees, profil, flux, masses, prix, unites,
                        profils=profils, mortalite=ajustement)

    coefs = caler()
    personnes = r._effectifs(drees, base)
    if base == 2020:
        # Le recensement est daté du 1er janvier, les stocks du 31 décembre.
        initial = r._effectifs(drees, base-1)
        debut = {(s, a): (p*initial[s], 0) for s in r.SEXES for a, p in profil[s].items()}
        fin, _ = r._passage(sim, base, debut, flux[base], coefs, drees.montant_derive, 1, unites[base])
        profil = {s: r._normaliser({a: n for (t, a), (n, m) in fin.items() if t == s}, 1)
                  for s in r.SEXES}
    cles = None
    if base == 2024 and regimes:
        repartition = _expositions(sim, pop, taux, 2020, "F")
        precoces = {t: total(p for a, p in repartition.items() if tranche(a) == t)/drees.entrees[2020]
                    for t in PRECOCES}
        cles = _cles(sim, drees, profil, coefs, masses[base], precoces, comptes)
        # Recaler une seule échelle de pension sur les ouvertures de la
        # fenêtre, après avoir différencié leurs tarifs par âge et par sexe.
        for o in comptes.values():
            for s in r.SEXES:
                rapport = {prec: cles[s, False, prec].pension*1e6/(12*drees.montant_derive[s])
                           for prec in (*PRECOCES, 55)}
                for a in o.unites[s]:
                    o.unites[s][a] *= rapport[min(55, tranche(a))]
                # Les âges fins constituent une redistribution commune des
                # unités, à proportion de leur partage entre les titulaires.
                facteur = total(o.unites[s].values()) / (o.parts[s, False] + o.parts[s, True])
                for ex in (True, False):
                    o.parts[s, ex] *= facteur
        coefs = caler()
    montants = r._normaliser({s: personnes[s] * drees.montant_derive[s] for s in r.SEXES}, masses[base])
    stock = {}
    for s in r.SEXES:
        for a, p in profil[s].items():
            n = personnes[s]*p
            groupe = (s, True, tranche(a))
            m = cles[groupe].pension * n if cles else montants[s]*p
            stock[groupe, a] = n, m
    bilans = {}
    for an in sorted(indices):
        stock, bilans[an] = _avancer(sim, an, stock, comptes[an], coefs, drees.montant_derive,
                                     indices[an], cles, journal)
    return bilans, (masses[base-1]+masses[base])/2, coefs


def exporter(chemin: Path, lignes):
    with chemin.open("w", encoding="utf-8", newline="") as sortie:
        csv_ = csv.DictWriter(sortie, ("annee", "caisse", "age_min", *CHAMPS_FLUX), lineterminator="\n")
        csv_.writeheader()
        csv_.writerows(lignes)
