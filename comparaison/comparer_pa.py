"""Compare la règle Catala de la prolongation d'activité à ce que rend le moteur.

Entrée : le TSV de moteur_pa.mjs (statut, année et mois de naissance, enfants,
classe, limite de l'emploi en mois, âge de la radiation en mois, date de la
radiation, forcée, reculs).

Le moteur présume la demande : on interroge la règle avec la demande faite et
l'aptitude acquise, et l'on compare l'âge maximal de la règle à l'âge de la
radiation du moteur. La date qui commande est le jour où l'agent atteint sa
limite, reculs pour enfants compris : son anniversaire, au jour de naissance
que le moteur présume quand la carrière n'en déclare pas, le 15
(`jour_de_naissance`). Jusqu'au 1er décembre 2026 au soir, ce banc prenait le
premier du mois qui suit l'anniversaire, qui faisait atteindre en janvier 1949
la limite que l'agent né le 15 décembre 1888 atteint le 15 décembre 1948,
avant le décret.

La règle n'est écrite que pour l'État, et jusqu'au 31 décembre 2009 : les
limites atteintes depuis 2010 relèvent d'un autre texte (loi n° 84-834, article
1-3), et les agents locaux et hospitaliers d'une décision du propriétaire. Ils
sont comptés à part.
"""
import collections
import csv
import sys

from regles_py import prolongation_d_activite

ETAT = {"fonctionnaire_etat", "fonctionnaire_etat_actif", "fonctionnaire_etat_super_actif",
        "policier"}
POLICE = {"policier"}                       # décret de 1948, article 3, b ; décret de 1953, article 1er
NON_LUS = {"fonctionnaire_etat_super_actif"}  # pénitentiaire : statut spécial non lu
RECULS_POUR_ENFANTS = {"recul_enfants_a_charge", "recul_parent_de_trois_enfants"}
JOUR_DE_NAISSANCE = 15   # la présomption `jour_de_naissance` du moteur


def plus_mois(annee, mois, n):
    rang = annee * 12 + (mois - 1) + n
    return rang // 12, rang % 12 + 1


def main(chemin):
    compte = collections.Counter()
    ecarts = collections.defaultdict(list)
    for ligne in csv.reader(open(chemin), delimiter="\t"):
        statut, naissance, mois_naissance, enfants = ligne[0], int(ligne[1]), int(ligne[2]), ligne[3]
        if ligne[4] in ("sans_radiation", "refus"):
            compte[f"moteur : {ligne[4]}"] += 1
            continue
        classe, limite, age = ligne[4], int(ligne[5]), int(ligne[6])
        reculs = [r.split(":") for r in ligne[9].split(",")] if ligne[9] else []
        recul = sum(int(b.split("-")[1]) - int(b.split("-")[0]) for nom, b in reculs
                    if nom in RECULS_POUR_ENFANTS)
        autres = sorted({nom for nom, _ in reculs if nom not in RECULS_POUR_ENFANTS})
        a, m = plus_mois(naissance, mois_naissance, limite + recul)
        jour = (a, m, JOUR_DE_NAISSANCE)
        if jour >= (2010, 1, 1):
            compte["limite atteinte depuis 2010 : hors de la règle"] += 1
            continue
        if statut in NON_LUS:
            compte["pénitentiaire : statut spécial non lu"] += 1
            continue
        ouverte, mois, maximal = prolongation_d_activite(
            jour, limite, recul, classe != "sedentaire", exclu=statut in POLICE)
        # Ce que le moteur ajoute d'autre (carrière incomplète, depuis 2004) vient avant
        # la prolongation dans son ordre : on l'ajoute des deux côtés.
        incomplete = sum(int(b.split("-")[1]) - int(b.split("-")[0]) for nom, b in reculs
                         if nom == "prolongation_carriere_incomplete")
        attendu = maximal + incomplete
        # Un recul du moteur qui commence en 2010 ou après vient du régime de 2010 (loi
        # n° 84-834, article 1-3), autre règle : on compare jusqu'à l'âge où il prend le relais.
        relais = [int(b.split("-")[0]) for nom, b in reculs
                  if nom in ("prolongation_categorie_active", "maintien_jusqu_a_70_ans")
                  and plus_mois(naissance, mois_naissance, int(b.split("-")[0])) >= (2010, 1)]
        if relais:
            age = min(relais)
            autres = [n for n in autres if n not in ("prolongation_categorie_active",
                                                     "maintien_jusqu_a_70_ans")]
            compte["dont : le moteur enchaîne sur le régime de 2010 (comparé jusqu'au relais)"] += 1
        if statut not in ETAT:
            cle = ("locaux et hospitaliers : si la règle de l'État valait (décision ouverte)"
                   if attendu != age else "locaux et hospitaliers : même âge")
            compte[cle] += 1
            continue
        if attendu == age:
            compte["accords"] += 1
            continue
        periode = ("du 21 décembre 1948 au 31 août 1953" if jour < (1953, 9, 1) else
                   "du 1er septembre 1953 au 31 décembre 2009")
        ecarts[(statut, classe, periode, attendu - age, tuple(autres))].append(
            (naissance, mois_naissance, limite, recul, age, attendu, jour))
    for cle, n in sorted(compte.items()):
        print(f"{n:6d}  {cle}")
    print(f"{sum(len(v) for v in ecarts.values()):6d}  écarts (État)")
    for (statut, classe, periode, delta, autres), cas in sorted(ecarts.items()):
        nes = sorted((c[0], c[1]) for c in cas)
        ex = cas[len(cas) // 2]
        print(f"\n{statut} ({classe}), limite atteinte {periode} : le texte ouvre {delta} mois de "
              f"plus que le moteur ; {len(cas)} carrières, nées de {nes[0][1]:02d}/{nes[0][0]} à "
              f"{nes[-1][1]:02d}/{nes[-1][0]}" + (f" ; autres reculs du moteur : {autres}" if autres else ""))
        print(f"   exemple : né en {ex[1]:02d}/{ex[0]}, limite {ex[2]} mois, recul {ex[3]}, limite "
              f"atteinte le {ex[6][2]:02d}/{ex[6][1]:02d}/{ex[6][0]} : moteur {ex[4]} mois, texte {ex[5]} mois")


if __name__ == "__main__":
    main(sys.argv[1])
