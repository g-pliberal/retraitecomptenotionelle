"""Compare la règle Catala de l'activité accessoire à ce que rend le moteur.

Entrée : le TSV de moteur_aa.mjs (statut principal, statut cumulé, année, tête,
écartée, régimes de la ligne cumulée, trimestres validés).

Le moteur raisonne par année entière ; la règle, par date de paie. Pour chaque
année on interroge la règle sur douze paies, versées le dernier jour de chaque
mois, et l'on compte les mois sans droits au régime général.

Qui relève d'une « organisation spéciale » se lit dans le texte de l'époque :
l'article 61 du décret n° 46-1378 du 9 juin 1946 au 20 décembre 1985, puis
l'article R. 711-1 du code de la sécurité sociale. Les régimes que l'article 65
(puis R. 711-24) maintient renvoient au décret du 28 octobre 1935, non lu : la
règle ne peut pas les classer, ils sont comptés à part.
"""
import calendar
import collections
import csv
import sys

from regles_py import activite_accessoire

CIVILS_ETAT = {"fonctionnaire_etat", "fonctionnaire_etat_actif", "fonctionnaire_etat_super_actif",
               "policier"}
MILITAIRES = {"militaire", "militaire_officier"}
OUVRIERS_ETAT = {"ouvrier_etat", "ouvrier_etat_actif"}
LOCAUX = {"fonctionnaire_territorial_hospitalier", "fonctionnaire_territorial_hospitalier_actif",
          "fonctionnaire_territorial_hospitalier_super_actif", "fonctionnaire_hospitalier_actif",
          "aide_soignant", "sapeur_pompier_professionnel"}
ENTREPRISES = {"marin": "marins", "mineur": "mines", "agent_sncf": "sncf",
               "agent_chemins_fer_secondaires": "chemins_fer_secondaires", "agent_ieg": "ieg",
               "agent_banque_de_france": "banque_de_france", "personnel_opera": "opera_de_paris",
               "personnel_comedie_francaise": "comedie_francaise"}
# Article 65 du décret de 1946, puis R. 711-24 : décret du 28 octobre 1935 non lu.
NON_CLASSES = {"agent_ratp": "ratp", "agent_seita": "seita", "clerc_de_notaire": "crpcen",
               "agent_port_strasbourg": "port_strasbourg"}
REGIMES_ETAT = {"fonction_publique_etat", "pensions_civiles_1853"}


def organisation_speciale(statut, regimes, jour):
    """True, False, ou None quand le texte lu ne classe pas le régime."""
    regimes = set(regimes)
    if statut in CIVILS_ETAT:
        return bool(regimes & REGIMES_ETAT)
    if statut in MILITAIRES:
        # Article 61, 1° : « personnel relevant de la loi du 14 avril 1924 », la loi des
        # pensions civiles ET militaires, jusqu'au 20 décembre 1985. R. 711-1, 1° ne nomme
        # plus que « les fonctionnaires, les magistrats et les ouvriers de l'Etat » : non classé.
        return bool(regimes & REGIMES_ETAT) if jour < (1985, 12, 21) else None
    if statut in OUVRIERS_ETAT:
        return "fspoeie" in regimes
    if statut in LOCAUX:
        return "cnracl" in regimes
    if statut in ENTREPRISES:
        return ENTREPRISES[statut] in regimes
    if statut in NON_CLASSES:
        return None if NON_CLASSES[statut] in regimes else False
    return False


def mois_sans_droits(statut, cumule, annee, regimes):
    """(mois sans droits au régime général, mois non classés, situations rencontrées)."""
    public = cumule == "contractuel_public" and statut in CIVILS_ETAT | LOCAUX
    sans, flou, situations = 0, 0, []
    for mois in range(1, 13):
        jour = (annee, mois, calendar.monthrange(annee, mois)[1])
        org = organisation_speciale(statut, regimes, jour)
        if org is None:
            flou += 1
            continue
        situation, _, droits = activite_accessoire(jour, org, org, True, True, public)
        sans += not droits
        if situation not in situations:
            situations.append(situation)
    return sans, flou, situations


def main(chemin):
    ecarts = collections.defaultdict(list)   # (nature, statut, cumulé) -> années
    accords = hors = flous = total = 0
    for statut, cumule, annee, tete, ecartee, regimes_cumul, trimestres in csv.reader(
            open(chemin), delimiter="\t"):
        annee = int(annee)
        total += 1
        if ecartee not in ("0", "1"):
            hors += 1
            continue
        if cumule == "salarie_agricole":
            hors += 1   # régime agricole : hors du décret de 1950 (décret n° 50-444, non écrit ici)
            continue
        regimes = tete.split(":", 1)[1].split(",") if ":" in tete else []
        sans, flou, situations = mois_sans_droits(statut, cumule, annee, regimes)
        if flou == 12:
            flous += 1
            continue
        moteur_sans = ecartee == "1"
        if (sans == 12 - flou and moteur_sans) or (sans == 0 and not moteur_sans):
            accords += 1
            continue
        nature = ("texte : aucun droit, moteur : des droits" if sans == 12 - flou else
                  "texte : des droits, moteur : aucun" if sans == 0 else
                  f"année coupée : {sans} mois sans droits au texte, moteur : "
                  + ("aucun droit de l'année" if moteur_sans else "des droits toute l'année"))
        ecarts[(nature, "+".join(situations), statut, cumule)].append((annee, trimestres))
    print(f"{total} lignes ; {hors} hors de la règle (activité agricole, ou sans ligne) ; "
          f"{flous} non classées par le texte lu ; {accords} accords ; "
          f"{sum(len(v) for v in ecarts.values())} écarts")
    groupes = collections.defaultdict(list)
    for (nature, situations, statut, cumule), annees in ecarts.items():
        ans = sorted(a for a, _ in annees)
        plages, debut, prec = [], ans[0], ans[0]
        for a in ans[1:] + [None]:
            if a != prec + 1 if a is not None else True:
                plages.append(f"{debut}-{prec}" if debut != prec else f"{debut}")
                debut = a
            prec = a
        groupes[(nature, situations, cumule, ", ".join(plages))].append(statut)
    for (nature, situations, cumule, plages), statuts in sorted(groupes.items()):
        print(f"\n{nature} [{situations}] ; activité cumulée : {cumule} ; années {plages} ; "
              f"{len(statuts)} statuts :\n   " + ", ".join(sorted(statuts)))


if __name__ == "__main__":
    main(sys.argv[1])
