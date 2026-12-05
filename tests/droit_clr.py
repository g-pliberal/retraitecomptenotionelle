"""Le droit de la caisse locale de retraites de Nouvelle-Calédonie tel qu'il est
lu le 24 novembre 2026 et le 5 décembre 2026 (le décret de 1954), pour les
cas chiffrés de ``test_cas_chiffres_clr.py``.

Il ne recopie aucune valeur : il lit les versions des deux fiches de règles et
les tables qu'elles désignent. Le moteur n'en lit encore que la fiche de
régime, qui les approche. Lectures retenues :

- l'âge du barème de 2014 et des suivants est l'âge de départ, que les tables
  de R. 232-6, II, titrent « Age de départ » ; celui du barème I aussi,
  « l'âge du pensionné » (Lp. 232-4, I), la date d'ouverture des droits n'y
  choisissant que la colonne ;
- « X ans au plus » se lit à l'âge révolu, comme les tranches de 2023 l'écrivent
  (lecture retenue, à confirmer) : la table en porte les tranches [X, X + 1) ;
- la date d'effet tient lieu de date de concession ;
- les « années de services effectifs » des réductions du barème ne comptent pas
  les bonifications (lecture retenue, à confirmer ; le décret de 1954 ne les
  y compte que là où il le dit, art. 8, II, et 13, II).
"""

from __future__ import annotations

import csv
import datetime as dt
from fractions import Fraction
from pathlib import Path

import yaml

ICI = Path(__file__).parent
#: Versé dans le dépôt git, ce module est sous tests/, et les fiches et leurs
#: tables à leur place dans les données de référence.
DONNEES = ICI.parent / "data" / "reference"


def chemin(nom: str, dossier: str) -> Path:
    """Le fichier à côté de ce module (le dépôt de fichiers du projet), sinon à
    sa place dans les données de référence (``dossier`` : regles, legislation,
    regimes)."""
    a_cote = ICI / nom
    return a_cote if a_cote.exists() else DONNEES / dossier / nom


def _table(nom: str) -> list[dict]:
    with open(chemin(nom, "legislation"), encoding="utf-8") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def _fiche(nom: str) -> dict:
    return yaml.safe_load(chemin(f"{nom}.yaml", "regles").read_text(encoding="utf-8"))


def _jour(valeur) -> dt.date | None:
    if valeur in (None, ""):
        return None
    return valeur if isinstance(valeur, dt.date) else dt.date.fromisoformat(str(valeur))


def _dans(jour: dt.date, debut, fin) -> bool:
    debut, fin = _jour(debut), _jour(fin)
    return (debut is None or debut <= jour) and (fin is None or jour < fin)


PENSION = _fiche("clr_nouvelle_caledonie_pension_des_fonctionnaires")
MINORATION = _fiche("clr_nouvelle_caledonie_minoration_des_pensions")
ABATTEMENTS = _table("abattements_clr_par_version.csv")
CALENDRIERS = _table("calendriers_clr_par_version.csv")
MINORATIONS = _table("minorations_clr_par_version.csv")


def version_de_la_pension(date_effet: dt.date) -> dict:
    """La version de la fiche de la pension qui vaut à la date d'effet."""
    vues = [v for v in PENSION["versions"]
            if _dans(date_effet, *v["bornes"]["liquidation.date_effet"])]
    assert len(vues) == 1, (date_effet, [v["id"] for v in vues])
    return vues[0]


def _parametre(version: dict, nom: str):
    """Un paramètre de la version, ou de la dernière version d'avant qui l'écrit :
    les versions d'après 2014 se disent « la version reforme_de_2014, sauf »."""
    versions = PENSION["versions"]
    for v in reversed(versions[:versions.index(version) + 1]):
        parametres = v["contenu"].get("parametres") or {}
        if nom in parametres:
            return parametres[nom]
    return None


def taux_d_abattement(date_effet: dt.date, age_de_depart_mois: int,
                      services_effectifs_ans: Fraction | int = 0,
                      ouverture: dt.date | None = None) -> Fraction:
    """La minoration viagère par l'âge (Lp. 232-4 ; R. 232-6), en fraction de la
    pension : la ligne de la table que la version désigne, puis sa réduction
    par les années de services effectifs. Tous les barèmes se lisent à l'âge de
    départ ; le barème I choisit en outre sa colonne à la date d'ouverture des
    droits, et reste celui de qui les avait ouverts avant le 1er mars 2014
    (Lp. 232-4, II, 2°, a)."""
    version = version_de_la_pension(date_effet)
    table = version["contenu"].get("table")
    if table is None:
        return Fraction(0)
    garde = _jour(_parametre(version, "bareme_i_si_conditions_reunies_avant"))
    if garde is not None and ouverture is not None and ouverture < garde:
        bareme_i = version_de_la_pension(garde - dt.timedelta(days=1))
        lignes = [l for l in ABATTEMENTS
                  if l["version"] in bareme_i["contenu"]["table"]["lignes"]["version"]]
    else:
        lignes = [l for l in ABATTEMENTS if l["version"] in table["lignes"]["version"]
                  and _dans(date_effet, l["concedees_du"], l["concedees_au"])]
    if any(l["ouverture_du"] for l in lignes):
        assert ouverture is not None, "le barème I veut la date d'ouverture des droits"
        lignes = [l for l in lignes if _dans(ouverture, l["ouverture_du"], l["ouverture_au"])]
    age = age_de_depart_mois
    lignes = [l for l in lignes
              if (l["age_min_mois"] == "" or int(l["age_min_mois"]) <= age)
              and (l["age_max_mois"] == "" or age < int(l["age_max_mois"]))]
    assert len(lignes) == 1, (date_effet, age, lignes)
    taux = Fraction(lignes[0]["taux"]) / 100
    reduit, services = lignes[0]["reduit"], Fraction(services_effectifs_ans)
    if reduit == "moitie_35" and services >= 35 or reduit == "moitie_40" and services >= 40:
        return taux / 2
    if reduit == "quart_35_moitie_40":
        if services >= 40:
            return taux / 2
        if services >= 35:
            return taux * Fraction(3, 4)
    return taux


def au_calendrier(parametre: str, date_effet: dt.date) -> Fraction:
    """La valeur qu'un calendrier écrit à la date d'effet : âge, durée de
    services, mois d'échelon, majoration au-delà de quarante ans."""
    vues = [l for l in CALENDRIERS if l["parametre"] == parametre
            and _dans(date_effet, l["du"], l["au"])]
    assert len(vues) == 1, (parametre, date_effet, vues)
    return Fraction(vues[0]["valeur"])


def taux_de_minoration(echeance: dt.date, date_effet: dt.date) -> Fraction:
    """La minoration de toutes les pensions servies (Lp. 232-5), à l'échéance :
    la version de la fiche, l'exception primant la générale, puis la ligne de
    la table que la version désigne."""
    def vaut(v):
        bornes = v["bornes"]
        return (_dans(echeance, *bornes["pension.echeance"])
                and _dans(date_effet, *bornes.get("liquidation.date_effet", [None, None])))
    vues = [v for v in MINORATION["versions"] if vaut(v)]
    exceptions = [v for v in vues if v.get("exception_de")]
    vues = exceptions or vues
    assert len(vues) == 1, (echeance, date_effet, [v["id"] for v in vues])
    lignes = [l for l in MINORATIONS
              if l["version"] in vues[0]["contenu"]["table"]["lignes"]["version"]
              and _dans(echeance, l["echeance_du"], l["echeance_au"])]
    assert len(lignes) == 1, (echeance, lignes)
    return Fraction(lignes[0]["taux"]) / 100


def pension_annuelle(emoluments: Fraction, annuites: Fraction, abattement: Fraction,
                     resident: bool = True) -> dict:
    """Le principal (2 % des émoluments par annuité, quarante au plus, Lp. 232-1 et
    Lp. 232-3), minoré par l'âge, et l'indemnité de résidence de 73 % du principal
    (Lp. 232-12 ; R. 232-8). Sans écrêtement, minimum ni majoration : les cas les
    évitent."""
    principal = emoluments * Fraction(2, 100) * min(annuites, 40) * (1 - abattement)
    indemnite = principal * Fraction(73, 100) if resident else Fraction(0)
    return {"principal": principal, "indemnite_de_residence": indemnite,
            "total": principal + indemnite}
