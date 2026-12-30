"""Contrôle rétrospectif des sorties et des effectifs à partir de 90 ans.

    python scripts/diagnostic_mortalite_reversion.py --ages /tmp/ages.csv \
        --transitions /tmp/veufs.csv --variantes /tmp/variantes.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from statistics import mean

import diagnostic_flux_reversion as diagnostic
import mortalite_reversion as mr
import reversion_regimes as reg
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.population import Population
from retraite_notionnelle.donnees.simulateur import SimulateurDeDonnees
from retraite_notionnelle.somme import somme_ordonnee as total


def controle_veufs(sim):
    """Estimer les rapports sur les sept premières années, contrôler les sept suivantes."""
    racine = sim.parametres.racine_donnees
    lignes = list(mr.transitions(sim, Population(racine), reg.r._etat(racine)))
    coupure = 2013
    apprentissage = mr.rapports(lignes, fin=coupure)
    complet = mr.rapports(lignes)
    for l in lignes:
        s = l["sexe"]
        q = l["attendues"] - l["attendues_89"]
        l.update(rapport_2006_2012=apprentissage[s], rapport_2006_2019=complet[s],
                 erreur_commune=None, erreur_differentielle=None)
        if l["annee"] >= coupure:
            l.update(erreur_commune=l["attendues"]-l["pertes"],
                     erreur_differentielle=l["attendues_89"]+q*apprentissage[s]-l["pertes"])
    return lignes


def variantes(sim, lignes, ages):
    """Distinguer risque, profil des ex-conjoints et génération des 90+."""
    modeles = {
        "temoin": None,
        "sans_ex_stock": mr.Hypothese(ex_conjoints=False),
        "sans_differentielle": mr.VARIANTES["sans_differentielle"],
        "sans_pyramide": mr.VARIANTES["sans_pyramide"],
        "sans_milieu": mr.VARIANTES["sans_milieu"],
        "central": mr.CENTRAL,
    }
    reference = {l["age_min"]: l["stock_fin_drees"] for l in ages if l["annee"] == 2024}
    for nom, h in modeles.items():
        journal = []
        compte, _, calage = reg.simuler(sim, dict.fromkeys(range(2021, 2025), 1.0), base=2020,
                                        mortalite=h, journal=journal)
        grands = [l for l in journal if l["age_min"] == 90]
        def erreur(k, ref):
            return 100*mean(abs(k(compte[l["annee"]])/l[ref]-1) for l in lignes)

        bilan = dict(variante=nom, coefficient=calage.sorties, stock_initial_90=grands[0]["stock_debut"],
                     passages_90=total(l["age_entrant"] for l in grands),
                     entrees_90=total(l["entrees"] for l in grands),
                     sorties_90=total(l["sorties"] for l in grands),
                     stock_final_90=grands[-1]["stock_fin"],
                     ecart_final_90=grands[-1]["stock_fin"]-reference[90],
                     ecart_absolu_ages=total(abs(l["stock_fin"]-reference[l["age_min"]])
                                              for l in journal if l["annee"] == 2024),
                     sorties=total(b.stock_debut-b.survivants for b in compte.values()))
        for ref, extraire in (("sorties_drees", lambda b: b.stock_debut-b.survivants),
                              ("stock_drees", lambda b: b.stock_fin),
                              ("entrees_drees", lambda b: b.entrees)):
            bilan["erreur_"+ref+"_pct"] = erreur(extraire, ref)
        yield bilan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ages", type=Path)
    parser.add_argument("--transitions", type=Path)
    parser.add_argument("--variantes", type=Path)
    args = parser.parse_args()
    sim = SimulateurDeDonnees(Parametres())
    lignes, ages = diagnostic.retrospectif(sim, mortalite=mr.CENTRAL)
    diagnostic.ecrire(sys.stdout, lignes)
    for chemin, calcul in ((args.ages, lambda: ages),
                            (args.transitions, lambda: controle_veufs(sim)),
                            (args.variantes, lambda: list(variantes(sim, lignes, ages)))):
        if chemin:
            with chemin.open("w", encoding="utf-8", newline="") as sortie:
                diagnostic.ecrire(sortie, calcul())


if __name__ == "__main__":
    main()
