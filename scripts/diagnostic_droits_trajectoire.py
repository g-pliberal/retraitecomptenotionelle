"""Confronter les sorties R d'octobre et novembre au scénario 1 avec le même protocole.

    python scripts/diagnostic_droits_trajectoire.py
    python scripts/diagnostic_droits_trajectoire.py --csv cas
    python scripts/diagnostic_droits_trajectoire.py --csv quantites
    python scripts/diagnostic_droits_trajectoire.py --csv points

Le comparateur de la v3 recalcule les pensions, sans R et sans récrire les
témoins. Les tranches par date et par qualité des entrées évitent d'interpréter
une somme de droits décalés comme une mensualité effectivement versée.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from statistics import median

import confronter_trajectoire as comparaison

TEMOINS = (comparaison.DOSSIER.parent / "trajectoire.json", comparaison.TEMOIN)
POINTS = ("points_agirc", "points_arrco", "points_agirc_arrco")


def lignes(document, mesure):
    """Un cas par ligne, et toutes ses quantités, sans combler les absences."""
    if document["cas"].keys() != mesure["cas"].keys():
        raise ValueError("Jeux de cas différents")
    for code, origine in sorted(document["cas"].items()):
        resultats = mesure["cas"][code]
        q = resultats["quantites"]
        date = resultats["depart"]
        total = q.get("pension_totale")
        if date != origine["trajectoire"]["liquidation"]["date"]:
            raise ValueError(f"{code}, date de référence différente")
        if resultats["montants_confrontes"] != (total is not None):
            raise ValueError(f"{code}, total absent ou inattendu")
        reports = [nom for nom in q if nom.startswith("report_")]
        if total is not None and bool(reports) != bool(total.get("autre_date")):
            raise ValueError(f"{code}, date de la base non vérifiée")
        differes = [c for c, droits in origine["trajectoire"]["caisses"].items()
                    if droits["date"] != date]
        capital = bool(q.get("rafp_en_capital", {}).get("ecart"))
        reserves = len(origine.get("requete_reserves", []))
        if total is None:
            champ = "hors_montants"
        elif reports:
            champ = "report_base"
        elif differes or capital:
            champ = "autre_date_ou_capital"
        elif reserves:
            champ = "conversion"
        else:
            champ = "restreint"
        statuts = Counter(v["statut"] for v in q.values())
        yield {
            "commit": document["commit"][:7], "cas": code, "depart": date,
            "accords": statuts["concorde"], "ecarts": statuts["ecart"],
            "reports_base": len(reports), "caisses_differees_r": "|".join(sorted(differes)),
            "capital_rafp": int(capital) if "rafp_en_capital" in q else "",
            "reserves_conversion": reserves, "champ_total": champ,
            "depot_mensuel": total["depot"] if total else "",
            "trajectoire_mensuel": total["trajectoire"] if total else "",
            "ecart_total_pct": (f"{100 * total['ecart']:.2f}"
                                if total and total["ecart"] is not None else ""),
            "statut_total": total["statut"] if total else "",
        }


def quantites(document, mesure):
    groupes = defaultdict(list)
    for cas in mesure["cas"].values():
        for nom, q in cas["quantites"].items():
            groupes[nom].append(q)
    for nom, groupe in sorted(groupes.items()):
        statuts = Counter(q["statut"] for q in groupe)
        # Pour ces points, le comparateur accepte une plage historique de
        # différences entre taux conventionnels. Montrer aussi un seuil uniforme.
        proches = [q for q in groupe if q["ecart"] is not None and abs(q["ecart"]) <= 0.005]
        yield {
            "commit": document["commit"][:7], "quantite": nom, "nombre": len(groupe),
            "accords": statuts["concorde"], "ecarts": statuts["ecart"],
            "dont_autre_date": len([q for q in groupe if q.get("autre_date")]),
            "points_aa_a_0_5_pct": len(proches) if nom in POINTS else "",
        }


def points(document):
    """Les mêmes points, sous les deux réglages, sur le témoin v3.

    Conserver la carrière du formulaire dans les deux passages. Seul le
    simulateur qui la liquide change, via les conventions de la page Coût.
    """
    import test_trajectoire as droit

    individuel = droit.Saisies()
    projection = droit.Saisies(fabrique=lambda p: droit.Simulateur(p).pour_la_projection())
    for code, cas in sorted(document["cas"].items()):
        if not droit.montants_confrontes(cas) or not cas["trajectoire"]["points"].keys() & droit.FAMILLES.keys():
            continue
        reference = droit.mesures_de_trajectoire(cas)

        def calcul(saisie):
            mesures = droit.mesures_du_depot(saisie, cas["requete"])
            return droit._points_comparables(mesures, reference)

        for avant, apres in zip(calcul(individuel), calcul(projection), strict=True):
            famille, direct, _, temoin, _ = avant
            if famille != apres[0] or temoin != apres[3] or temoin <= 0:
                raise ValueError(f"{code}, famille ou dénominateur incohérent")
            yield {
                "commit": document["commit"][:7], "cas": code, "regime": famille,
                "points_trajectoire": f"{temoin:.6f}", "points_individuel": f"{direct:.6f}",
                "points_cout": f"{apres[1]:.6f}",
                "ecart_individuel_pct": f"{100 * (direct / temoin - 1):.6f}",
                "ecart_cout_pct": f"{100 * (apres[1] / temoin - 1):.6f}",
            }


def ecrire(table, sortie):
    premiere = True
    for ligne in table:
        if premiere:
            fichier = csv.DictWriter(sortie, list(ligne), lineterminator="\n")
            fichier.writeheader()
            premiere = False
        fichier.writerow(ligne)


def afficher(document, mesure):
    cas = list(lignes(document, mesure))
    statuts = Counter(q["statut"] for r in mesure["cas"].values() for q in r["quantites"].values())
    print(document["commit"][:7], len(cas), "cas", statuts["concorde"], "accords",
          statuts["ecart"], "écarts")
    selection = cas
    for exclu in ("hors_montants", "report_base", "autre_date_ou_capital", "conversion"):
        selection = [l for l in selection if l["champ_total"] != exclu]
        erreurs = [abs(float(l["ecart_total_pct"])) for l in selection if l["ecart_total_pct"]]
        accords = len([l for l in selection if l["statut_total"] == "concorde"])
        print(f"  Retrait de {exclu}  {accords} accords sur {len(selection)} totaux, "
              f"écart absolu médian {median(erreurs):.3f} % sur {len(erreurs)} valeurs définies")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", choices=("cas", "quantites", "points"))
    args = parser.parse_args()
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in TEMOINS]
    if args.csv == "points":
        ecrire(points(docs[1]), sys.stdout)
        return
    mesures = [comparaison.confronter(d) for d in docs]
    if args.csv:
        extraire = lignes if args.csv == "cas" else quantites
        ecrire((l for d, m in zip(docs, mesures, strict=True) for l in extraire(d, m)), sys.stdout)
        return
    for d, m in zip(docs, mesures, strict=True):
        afficher(d, m)
    ancien, recent = (d["cas"] for d in docs)
    communs = ancien.keys() & recent.keys()
    memes_dates = [c for c in communs if ancien[c]["requete"]["liquidation"]
                   == recent[c]["requete"]["liquidation"]]
    identiques = [c for c in communs if ancien[c]["requete"] == recent[c]["requete"]]
    print(len(communs), "identifiants communs,", len(memes_dates), "mêmes dates,",
          len(identiques), "requêtes identiques")


if __name__ == "__main__":
    main()
