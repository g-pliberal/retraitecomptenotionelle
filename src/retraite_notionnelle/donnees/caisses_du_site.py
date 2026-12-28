"""Les caisses de la page « Les régimes de retraite » : ce que le site montre de chacune.

Demandée par le propriétaire le 17 novembre 2026 (action 193). Le site montre,
pour chaque grande caisse de retraite, combien de cotisants paient pour un
retraité, d'où vient son argent, ses réserves et, pour une caisse en points,
le prix et la valeur du point. Ce module lit ces chiffres dans les fichiers du
dépôt qui les portent, à une année fixe chacun, et les rend au paquet du site
(``scripts/construire_donnees.py``, clé ``caisses``) ; le texte de la page,
lui, est dans ``moteur/js/pages.js``.

LES ANNÉES. Les effectifs de tête sont les derniers observés, la même année
pour les cotisants et pour les retraités (note de décision 0010) : les
cotisants aux Comptes de la Sécurité sociale, les retraités de droit direct à
l'enquête de la DREES, le rapport de la caisse à défaut. Aucune année n'est
écrite ici : une édition nouvelle, saisie dans son tableau, passe en tête
d'elle-même. Le financement est celui de 2023 et les courbes courent jusqu'en
2070, des compléments du rapport du COR de juin 2024, le seul millésime qui
les ventile par caisse ; les réserves, celles de fin 2025 (rapport du COR de
juin 2026, tableau 2.3) ; le point, celui de 2026.

LA PENSION MOYENNE a toutes les années que publie l'enquête de la DREES, de
2004 à 2024 au plus (``pensions_moyennes.csv``, demandé par le propriétaire le
26 décembre 2026) : en euros de chaque année, et en euros de la dernière, par
l'indice des prix de décembre, comme la DREES le fait. Quand une série change
de retraités, ou en compte deux sortes, la fiche en a deux, que rien ne relie.

LES POSTES DU FINANCEMENT, regroupés en six pour un lecteur : les cotisations ;
les impôts et taxes affectés ; l'État, qu'il verse comme employeur
(contribution d'équilibre) ou comme garant (subvention) ; les autres caisses,
par les transferts et la compensation démographique ; les placements et le
reste (autres produits) ; et ce que personne ne finance (besoin de
financement). Les parts sont rendues telles que publiées, sans les ramener à un.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from ..somme import somme_ordonnee
from .chargement import charger_yaml

ANNEE_FINANCEMENT = 2023
ANNEE_POINT = 2026
#: La dernière année observée des compléments du COR de juin 2024, sauf celle
#: qu'une caisse déclare (``observe_par_le_cor``).
ANNEE_OBSERVEE_DU_COR = 2023

#: L'écart entre le COR et l'observé au-delà duquel la fiche s'explique
#: (``docs/definitions.md``, « Deux sources en désaccord »).
ECART_A_EXPLIQUER = 0.05

#: Les postes du COR, et le poste du site où chacun va.
POSTES = {
    "cotisations": "cotisations",
    "impots_et_taxes": "impots",
    "contribution_equilibre_etat": "etat",
    "subventions_equilibre": "etat",
    "transferts": "autres_caisses",
    "compensation_demographique": "autres_caisses",
    "autres_produits": "placements_et_divers",
    "besoin_de_financement": "non_finance",
}


#: Les fiches dont la pension moyenne se lit en deux séries, qui ne comptent
#: pas les mêmes retraités : qui elles comptent, leur caisse à l'enquête de la
#: DREES, leurs années. Les autres n'ont que la leur.
PENSIONS_EN_DEUX_SERIES = {
    "cnav": (("salaries", "cnav", range(0, 2019)),
             ("avec_independants", "cnav", range(2019, 9999))),
    "fpe": (("civils", "fonction_publique_etat_civile", range(0, 9999)),
            ("militaires", "fonction_publique_etat_militaire", range(0, 9999))),
}

#: Qui suit une caisse : la publication où sa fiche lit ses effectifs.
SUIVIS = ("cor", "cnavpl", "ccss", "caisse", "drees")


@dataclass(frozen=True)
class Caisse:
    """Une caisse de la page, et où lire ses chiffres : le champ ``chiffres``
    du bloc ``caisse`` de son régime (``_schema.yaml``, action 196)."""

    ident: str
    #: Le code de son régime, qui est le sien dans ``effectifs_caisses_propres.csv``.
    regime: str
    #: La publication qui la compte (:data:`SUIVIS`) ; ``None`` quand personne
    #: ne publie ses effectifs à part, ce que dit alors ``effectifs_manquent``.
    suivi: str | None = None
    #: Son code dans les tableaux de cette publication, celui de son régime
    #: à défaut.
    code: str = ""
    #: D'où viennent ses cotisants et ses retraités de tête : « CCSS »,
    #: « DREES » ou « CAISSE » ; vide, ceux de la publication qui la suit.
    tete: tuple[str, ...] = ()
    #: Son code dans ``effectifs_retraites.csv``, quand il n'est pas ``code``.
    drees: str | None = None
    #: Ses codes dans ``reserves_regimes.csv`` ; vide, elle n'y est pas.
    reserves: tuple[str, ...] = ()
    #: Son code dans ``valeurs_point.csv``, quand le prix et la valeur du point
    #: y sont publiés tous deux.
    point: str | None = None
    #: La dernière année que le COR a observée, quand elle n'est pas
    #: ``ANNEE_OBSERVEE_DU_COR``.
    observe_par_le_cor: int | None = None
    #: Faux, la courbe ne montre que l'observé, faute de comprendre celle du COR.
    courbe_du_cor: bool = True
    #: Vrai quand la fiche ne divise pas ses cotisants par ses retraités
    #: (``caisse.sans_rapport``).
    sans_rapport: bool = False


#: Ce que ``caisse.chiffres`` peut dire.
CHAMPS_DES_CHIFFRES = ("suivi", "code", "tete", "drees", "reserves", "point",
                       "observe_par_le_cor", "courbe_du_cor")


def _caisse(fiche: dict) -> Caisse:
    """La caisse d'un fichier de régime qui en porte une."""
    bloc = fiche["caisse"]
    chiffres = dict(bloc.get("chiffres") or {})
    inconnus = set(chiffres) - set(CHAMPS_DES_CHIFFRES)
    if inconnus or (chiffres and chiffres.get("suivi") not in SUIVIS):
        raise ValueError(f"{fiche['code']} : `caisse.chiffres` dit `suivi`, un de {SUIVIS}, et "
                         f"des champs de {CHAMPS_DES_CHIFFRES}, pas {chiffres!r}")
    if chiffres:
        chiffres.setdefault("code", fiche["code"])
    for champ in ("tete", "reserves"):
        chiffres[champ] = tuple(chiffres.get(champ, ()))
    return Caisse(ident=bloc["ident"], regime=fiche["code"],
                  sans_rapport="sans_rapport" in bloc, **chiffres)


def caisses_de_la_page(racine: Path) -> tuple[Caisse, ...]:
    """Les caisses de la page, dans son ordre, celui des rangs."""
    from .regimes import fichiers_de_regimes

    fiches = [fiche for _, fiche in fichiers_de_regimes(racine) if "caisse" in fiche]
    return tuple(_caisse(fiche) for fiche in sorted(fiches, key=lambda f: f["caisse"]["rang"]))


def _lignes(chemin: Path):
    with chemin.open(encoding="utf-8") as fichier:
        yield from csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#"))


def _series(chemin: Path, colonne: str) -> dict[str, dict[int, int]]:
    """Les effectifs de chaque année, par code (action 193, 6 décembre
    2026)."""
    lus: dict[str, dict[int, int]] = {}
    for ligne in _lignes(chemin):
        lus.setdefault(ligne["caisse"], {})[int(ligne["annee"])] = int(float(ligne[colonne]))
    return lus


def _demographie(codes, cotisants, retraites) -> dict[str, list[int]]:
    """Les années où chaque code de la caisse a ses cotisants et ses
    retraités, et leurs sommes : la démographie de la caisse dans le temps."""
    communes = set.intersection(*(set(serie[code]) for serie in (cotisants, retraites)
                                  for code in codes))
    annees = sorted(communes)
    return {
        "annees": annees,
        "cotisants": [somme_ordonnee(cotisants[code][a] for code in codes) for a in annees],
        "retraites": [somme_ordonnee(retraites[code][a] for code in codes) for a in annees],
    }


@dataclass(frozen=True)
class Observes:
    """Les effectifs observés, par source, code et année : ce qui peut passer
    en tête d'une fiche."""

    cotisants: dict[str, dict[str, dict[int, int]]]
    retraites: dict[str, dict[str, dict[int, int]]]
    reversions: dict[str, dict[str, dict[int, int]]]
    #: Le nom que ``effectifs_caisses_propres.csv`` donne à la source.
    noms: dict[tuple[str, int], str]

    def nom(self, source: str, code: str, annee: int) -> str:
        return self.noms[code, annee] if source == "CAISSE" else source


def _colonne(lignes, cle: str, colonne: str) -> dict[str, dict[int, int]]:
    """Une colonne d'effectifs, par code et par année, sans ses cases vides."""
    lus: dict[str, dict[int, int]] = {}
    for ligne in lignes:
        if ligne[colonne]:
            lus.setdefault(ligne[cle], {})[int(ligne["annee"])] = int(float(ligne[colonne]))
    return lus


def _observes(regimes: Path, cotisants_du_cor, retraites_du_cor) -> Observes:
    ccss = list(_lignes(regimes / "effectifs_ccss.csv"))
    propres = list(_lignes(regimes / "effectifs_caisses_propres.csv"))
    drees = _colonne(_lignes(regimes / "effectifs_retraites.csv"), "caisse", "effectifs")
    reversions = _colonne(
        _lignes(regimes / "effectifs_reversions.csv"), "caisse", "reversions_seules")
    # La fonction publique d'État : la DREES compte à part les civils et les
    # militaires. Qui touche les deux pensions s'ôte une fois, au nombre que
    # le COR en trouve, l'écart entre ses deux versants et leur ensemble.
    etat, civils, militaires = ("fonction_publique_etat", "fonction_publique_etat_civile",
                                "fonction_publique_etat_militaire")
    drees[etat] = {
        annee: drees[civils][annee] + drees[militaires][annee]
        - (retraites_du_cor[civils][annee] + retraites_du_cor[militaires][annee]
           - ensemble)
        for annee, ensemble in retraites_du_cor[etat].items()
        if annee in drees[civils] and annee in drees[militaires]}
    reversions[etat] = {annee: n + reversions[militaires][annee]
                        for annee, n in reversions[civils].items()
                        if annee in reversions[militaires]}
    droit_direct = _colonne(ccss, "regime", "droit_direct")
    beneficiaires = _colonne(ccss, "regime", "beneficiaires")
    return Observes(
        cotisants={"CCSS": _colonne(ccss, "regime", "cotisants"),
                   "CAISSE": _colonne(propres, "regime", "cotisants")},
        retraites={"DREES": drees, "CCSS": droit_direct,
                   "CAISSE": _colonne(propres, "regime", "beneficiaires")},
        reversions={"DREES": reversions,
                    "CCSS": {code: {a: beneficiaires[code][a] - n for a, n in serie.items()}
                             for code, serie in droit_direct.items()},
                    "CAISSE": _colonne(propres, "regime", "reversions")},
        noms={(l["regime"], int(l["annee"])): l["source"] for l in propres},
    )


def _tete(observes: Observes, sources: tuple[str, str], codes: tuple[str, str]) -> dict:
    """La dernière année où les cotisants et les retraités sont observés tous
    deux, leurs nombres, et les veuves et les veufs à côté."""
    cotisants = observes.cotisants[sources[0]][codes[0]]
    retraites = observes.retraites[sources[1]][codes[1]]
    annee = max(set(cotisants) & set(retraites))
    reversions = observes.reversions[sources[1]].get(codes[1], {}).get(annee)
    return {
        "cotisants": cotisants[annee],
        "retraites": retraites[annee],
        **({"reversions": reversions} if reversions else {}),
        "sources_de_tete": {
            "cotisants": observes.nom(sources[0], codes[0], annee),
            "retraites": observes.nom(sources[1], codes[1], annee)},
        "annee": annee,
    }


def _ecart_du_cor(cor: dict[str, dict[int, int]], observe: dict[str, dict[int, int]],
                  jusqu_en: int) -> dict | None:
    """Les effectifs dont le COR s'éloigne de plus de ``ECART_A_EXPLIQUER``, la
    dernière année où l'un des deux le fait."""
    ecarts = [(annee, mesure)
              for mesure, serie in observe.items() for annee in serie
              if annee <= jusqu_en and annee in cor[mesure]
              and all(annee in autre for autre in observe.values())
              and abs(cor[mesure][annee] / serie[annee] - 1) > ECART_A_EXPLIQUER]
    if not ecarts:
        return None
    derniere = max(annee for annee, _ in ecarts)
    return {"annee": derniere, "mesures": [
        {"mesure": mesure, "cor": cor[mesure][derniere], "observe": observe[mesure][derniere]}
        for annee, mesure in ecarts if annee == derniere]}


def _codes_de_tete(caisse: Caisse) -> tuple[str, str]:
    """Ses codes dans les tableaux de cotisants et de retraités observés."""
    codes = {"CAISSE": caisse.regime, "CCSS": caisse.code, "DREES": caisse.drees or caisse.code}
    return tuple(codes[source] for source in caisse.tete)


#: Les codes que le COR a fusionnés depuis : l'Agirc et l'Arrco, séparées
#: dans ses tableaux jusqu'à fin 2015, se lisent comme l'Agirc-Arrco.
FUSIONS = {"agirc": "agirc_arrco", "arrco": "agirc_arrco"}


def _reserves_par_annee(regimes: Path) -> dict[str, dict[int, float]]:
    """Les réserves de chaque code, fin d'année : de 2012 à 2024 dans
    ``reserves_regimes_historique.csv``, fin 2025 dans ``reserves_regimes.csv``
    (action 193, 6 décembre 2026)."""
    lus: dict[str, dict[int, list[float]]] = {}
    lignes = list(_lignes(regimes / "reserves_regimes_historique.csv"))
    lignes += [l for l in _lignes(regimes / "reserves_regimes.csv") if l["poste"] == "reserves"]
    for ligne in lignes:
        code = FUSIONS.get(ligne["regime"], ligne["regime"])
        lus.setdefault(code, {}).setdefault(int(ligne["annee"]), []).append(
            float(ligne["montant_md"]))
    return {code: {annee: somme_ordonnee(m) for annee, m in annees.items()}
            for code, annees in lus.items()}


def _historique_reserves(codes, par_annee) -> dict[str, list] | None:
    """Les années où chaque code de la caisse a ses réserves, et leur somme :
    une année où l'un manque est sautée plutôt que comptée à moitié."""
    if not codes or any(code not in par_annee for code in codes):
        return None
    annees = sorted(set.intersection(*(set(par_annee[code]) for code in codes)))
    return {
        "annees": annees,
        "montants_md": [round(somme_ordonnee(par_annee[code][a] for code in codes), 2)
                        for a in annees],
    }


def _comptes(chemin: Path) -> dict[str, dict[str, dict[int, float]]]:
    """Les dépenses et les ressources de chaque code, d'année en année, en
    milliards d'euros de 2023 (``comptes_regimes.csv``, action 193)."""
    lus: dict[str, dict[str, dict[int, float]]] = {}
    for ligne in _lignes(chemin):
        lus.setdefault(ligne["regime"], {}).setdefault(ligne["poste"], {})[
            int(ligne["annee"])] = float(ligne["montant_md"])
    return lus


def _compte(codes, comptes) -> dict[str, list]:
    """Les années où chaque code de la caisse a ses deux postes, et leurs
    sommes, arrondies au million."""
    annees = sorted(set.intersection(*(set(comptes[code][poste]) for code in codes
                                       for poste in ("depenses", "ressources"))))
    return {"annees": annees, **{
        poste: [round(somme_ordonnee(comptes[code][poste][a] for code in codes), 3)
                for a in annees]
        for poste in ("depenses", "ressources")}}


def _point(chemin: Path) -> dict[str, dict[str, float]]:
    """Le prix, la valeur et le taux d'appel du point de chaque code, à la
    dernière année publiée jusqu'à ``ANNEE_POINT``."""
    derniers: dict[tuple[str, str], tuple[int, float]] = {}
    for ligne in _lignes(chemin):
        annee = int(ligne["annee"])
        cle = (ligne["regime"], ligne["mesure"])
        if annee <= ANNEE_POINT and annee >= derniers.get(cle, (0, 0.0))[0]:
            derniers[cle] = (annee, float(ligne["valeur"]))
    point: dict[str, dict[str, float]] = {}
    for (code, parametre), (_, valeur) in derniers.items():
        point.setdefault(code, {})[parametre] = valeur
    return point


def _pensions(racine: Path) -> tuple[dict[str, dict[int, float]], dict[int, float]]:
    """La pension moyenne de chaque caisse, par année, et les prix de décembre."""
    pensions: dict[str, dict[int, float]] = {}
    for ligne in _lignes(racine / "reference" / "regimes" / "pensions_moyennes.csv"):
        pensions.setdefault(ligne["caisse"], {})[int(ligne["annee"])] = float(ligne["pension"])
    return pensions, {int(ligne["annee"]): float(ligne["indice"])
                      for ligne in _lignes(racine / "reference" / "macro" / "ipc_decembre.csv")}


def _pension_moyenne(caisse: Caisse, pensions: dict[str, dict[int, float]],
                     prix: dict[int, float]) -> dict | None:
    """Ce que la caisse verse en moyenne à un retraité, fin de chaque année, en
    euros de l'année et de la dernière que la DREES publie ; ``None``, elle ne
    la publie pas. ``tous_regimes`` est la pension moyenne d'un retraité, tous
    régimes réunis, cette dernière année."""
    euros_de = max(pensions["tous_regimes"])
    series = {
        qui: {a: v for a, v in pensions.get(code, {}).items() if a in annees}
        for qui, code, annees in PENSIONS_EN_DEUX_SERIES.get(
            caisse.ident, (("", caisse.drees or caisse.code, range(0, 9999)),))}
    lues = sorted({annee for serie in series.values() for annee in serie})
    if not lues:
        return None
    annees = list(range(lues[0], lues[-1] + 1))
    return {
        "annees": annees,
        "euros_de": euros_de,
        "tous_regimes": pensions["tous_regimes"][euros_de],
        "series": [{
            "qui": qui,
            "courants": [serie.get(a) for a in annees],
            # Au centime : la page les écrit à l'euro, et un dixième arrondi
            # deux fois faisait 544 € des 544,54 de l'Agirc-Arrco de 2018.
            "constants": [None if a not in serie
                          else round(serie[a] * prix[euros_de] / prix[a], 2) for a in annees],
        } for qui, serie in series.items()],
    }


def _sous_plafond(racine: Path) -> dict[str, float]:
    """Ce que verse à l'Agirc-Arrco un salaire sous le plafond de la Sécurité
    sociale, salarié et employeur ensemble, et ce qui en achète des points. Le
    taux appelé n'est pas tout : la contribution d'équilibre général s'y ajoute,
    sans droits. Mêmes taux que la page « Droits non cotisés »."""
    taux = charger_yaml(racine / "reference" / "legislation" / "frontiere_contributive.yaml")[
        "taux_agirc_arrco"]["tranches"][0]
    plafonds = {int(ligne["annee"]): float(ligne["pass_eur"]) for ligne in _lignes(
        racine / "reference" / "macro" / "plafond_securite_sociale.csv")}
    return {
        "plafond_mensuel": round(plafonds[ANNEE_POINT] / 12),
        "verse": round(taux["taux_appele"] + taux["contribution_equilibre_general"], 6),
        "acquisitif": taux["taux_calcul_des_points"],
    }


def lire(racine: Path) -> dict[str, dict]:
    """Chaque caisse de la page : ses effectifs, son financement regroupé,
    ses effectifs d'année en année (``demographie``), ses dépenses et ses
    ressources d'année en année (``comptes``), ses réserves
    (``None`` si le COR ne lui en compte pas), son point
    (``None`` si le site ne le chiffre pas) et sa pension moyenne
    (``None`` si la DREES ne la publie pas)."""
    regimes = racine / "reference" / "regimes"

    financement: dict[str, dict[str, float]] = {}
    for ligne in _lignes(regimes / "structure_financement.csv"):
        if int(ligne["annee"]) != ANNEE_FINANCEMENT:
            continue
        poste = POSTES[ligne["poste"]]
        parts = financement.setdefault(ligne["regime"], {})
        parts[poste] = round(parts.get(poste, 0.0) + float(ligne["part"]), 6)

    reserves: dict[str, tuple[float, int | None]] = {}
    for ligne in _lignes(regimes / "reserves_regimes.csv"):
        if ligne["poste"] == "reserves":
            mois = ligne["mois_prestations"]
            reserves[ligne["regime"]] = (float(ligne["montant_md"]), int(mois) if mois else None)

    points = _point(regimes / "valeurs_point.csv")
    series_cotisants = _series(regimes / "cotisants.csv", "cotisants")
    series_retraites = _series(regimes / "retraites_projetes.csv", "retraites")
    observes = _observes(regimes, series_cotisants, series_retraites)
    reserves_par_annee = _reserves_par_annee(regimes)
    comptes = _comptes(regimes / "comptes_regimes.csv")
    pensions, prix = _pensions(racine)

    caisses: dict[str, dict] = {}
    for caisse in caisses_de_la_page(racine):
        point = _point_de_la_caisse(caisse, points)
        if caisse.suivi is None:
            fiche = _fiche_sans_chiffre()
        elif caisse.suivi == "cnavpl":
            fiche = _fiche_de_section(caisse, regimes, point, observes)
        elif caisse.suivi == "ccss":
            fiche = _fiche_de_la_ccss(caisse, regimes, observes)
        elif caisse.suivi == "caisse":
            fiche = _fiche_de_sa_caisse(caisse, regimes)
        elif caisse.suivi == "drees":
            fiche = _fiche_de_la_complementaire(caisse, series_cotisants, observes, point)
        else:
            if point and caisse.ident == "agirc_arrco":
                point["sous_plafond"] = _sous_plafond(racine)
            lues = [reserves[code] for code in caisse.reserves if code in reserves]
            fiche = {
                **_effectifs_du_cor(caisse, series_cotisants, series_retraites, observes),
                "comptes": _compte((caisse.code,), comptes),
                "financement": {poste: part for poste, part in financement[caisse.code].items()
                                if part > 0},
                "annee_financement": ANNEE_FINANCEMENT,
                "reserves": None if not lues else {
                    "montant_md": round(somme_ordonnee(m for m, _ in lues), 1),
                    "mois": lues[0][1] if len(lues) == 1 else None,
                },
                "historique_reserves": _historique_reserves(caisse.reserves, reserves_par_annee),
                "point": point,
                "source": "COR",
            }
        fiche["pension_moyenne"] = _pension_moyenne(caisse, pensions, prix)
        caisses[caisse.ident] = fiche
    return caisses


def _point_de_la_caisse(caisse: Caisse, points) -> dict | None:
    """Le prix, la valeur et le taux d'appel de son point, si le site le chiffre."""
    p = points.get(caisse.point) if caisse.point else None
    return None if p is None else {
        "prix": p["salaire_reference"],
        "valeur": p["valeur_service"],
        "appel": p.get("taux_appel", 1.0),
    }


def _effectifs_du_cor(caisse: Caisse, cotisants, retraites, observes: Observes) -> dict:
    """Les effectifs d'une caisse que le COR suit : sa tête, observée, sa
    courbe, et l'écart entre les deux quand il demande une explication."""
    code = caisse.code
    codes = _codes_de_tete(caisse)
    tete = _tete(observes, caisse.tete, codes)
    observe = {"cotisants": observes.cotisants[caisse.tete[0]][codes[0]],
               "retraites": observes.retraites[caisse.tete[1]][codes[1]]}
    # Une caisse sans rapport ne compte pas la même chose que le COR : des
    # rentes pour l'ERAFP, des rentes et des capitaux pour lui.
    ecart = None if caisse.sans_rapport else _ecart_du_cor(
        {"cotisants": cotisants[code], "retraites": retraites[code]}, observe, tete["annee"])
    return {
        **tete,
        **({"ecart_du_cor": ecart} if ecart else {}),
        "demographie": _demographie((code,), cotisants, retraites)
        if caisse.courbe_du_cor else _demographie(
            ("",), {"": observe["cotisants"]}, {"": observe["retraites"]}),
        # Où l'observé du COR s'arrête et où sa projection commence ;
        # ``None``, la courbe n'a que de l'observé.
        "observe_jusqu_en": (caisse.observe_par_le_cor or ANNEE_OBSERVEE_DU_COR)
        if caisse.courbe_du_cor else None,
    }


def _fiche_de_la_complementaire(caisse: Caisse, cotisants_du_cor, observes: Observes,
                                point: dict | None) -> dict:
    """La fiche d'une complémentaire dont la DREES compte les retraités et dont
    la loi affilie les cotisants du régime de base (``code``), les observés :
    ceux de la caisse ou des Comptes de la Sécurité sociale et, avant eux, ceux
    que le COR a observés (``observe_par_le_cor``). Sans trou jusqu'à la
    dernière année que les deux ont en commun ; ce que le dépôt n'a pas encore
    pour elle reste vide."""
    tete = _tete(observes, caisse.tete, (caisse.code, caisse.drees))
    retraites = observes.retraites["DREES"][caisse.drees]
    base = {**({a: n for a, n in cotisants_du_cor[caisse.code].items()
                if a <= caisse.observe_par_le_cor} if caisse.observe_par_le_cor else {}),
            **observes.cotisants[caisse.tete[0]][caisse.code]}
    derniere = tete["annee"]
    premiere = derniere
    while premiere - 1 in retraites and premiere - 1 in base:
        premiere -= 1
    annees = list(range(premiere, derniere + 1))
    return {
        **tete,
        "demographie": {
            "annees": annees,
            "cotisants": [base[a] for a in annees],
            "retraites": [retraites[a] for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None,
        "historique_reserves": None,
        "point": point,
        "source": "DREES",
    }


def _annees_de_la_courbe(sources: dict[int, str]) -> list[int]:
    """Les années qu'une courbe peut relier, de la source de chacune : celles
    de la dernière source qui en compte deux. Aucun trait ne passe d'une source
    à l'autre, qui ne comptent pas la même chose ; faute de deux années, la
    dernière seule."""
    for source in (sources[annee] for annee in sorted(sources, reverse=True)):
        annees = sorted(annee for annee, autre in sources.items() if autre == source)
        if len(annees) > 1:
            return annees
    return [max(sources)]


def _fiche_de_sa_caisse(caisse: Caisse, regimes: Path) -> dict:
    """La fiche d'un régime que compte sa caisse : en tête, la dernière année,
    ses cotisants (``None`` quand elle ne les publie pas), ses retraités, les
    réversions quand elle les compte à part, et les réserves de son rapport ;
    dessous, les années d'une même source, la sienne ou, s'il n'y en a qu'une,
    celle d'avant (``source_de_la_courbe``)."""
    lignes = {int(l["annee"]): l for l in _lignes(regimes / "effectifs_caisses_propres.csv")
              if l["regime"] == caisse.code}
    derniere = max(lignes)
    annees = _annees_de_la_courbe({annee: l["source"] for annee, l in lignes.items()})
    source_de_la_courbe = lignes[annees[-1]]["source"]

    def cotisants(annee: int) -> int | None:
        valeur = lignes[annee]["cotisants"]
        return int(valeur) if valeur else None

    fin = lignes[derniere]
    return {
        "cotisants": cotisants(derniere),
        "retraites": int(fin["beneficiaires"]),
        **({"reversions": int(fin["reversions"])} if fin["reversions"] else {}),
        "demographie": {
            "annees": annees,
            "cotisants": [cotisants(a) for a in annees],
            "retraites": [int(lignes[a]["beneficiaires"]) for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None if not fin["reserves_md"] else {
            "montant_md": float(fin["reserves_md"]),
            "mois": int(fin["reserves_mois"]) if fin["reserves_mois"] else None,
            "annee": derniere,
        },
        "historique_reserves": None,
        "point": None,
        "source": fin["source"],
        **({"source_de_la_courbe": source_de_la_courbe}
           if source_de_la_courbe != fin["source"] else {}),
        "annee": derniere,
    }


def _fiche_sans_chiffre() -> dict:
    """La fiche d'un régime dont aucun effectif n'est publié à part : rien
    d'inventé, tout vide."""
    return {
        "cotisants": None, "retraites": None, "demographie": None, "comptes": None,
        "financement": None, "reserves": None, "historique_reserves": None,
        "point": None, "source": None, "annee": None,
    }


def _fiche_de_la_ccss(caisse: Caisse, regimes: Path, observes: Observes) -> dict:
    """La fiche d'un régime que suit la Commission des comptes : ses
    cotisants et ses bénéficiaires d'année en année, sans trou jusqu'à la
    dernière ; ses retraités de droit direct à la place des bénéficiaires,
    quand la DREES les compte ; ce que le dépôt n'a pas encore pour lui reste
    vide."""
    serie: dict[int, tuple[int, int]] = {}
    for ligne in _lignes(regimes / "effectifs_ccss.csv"):
        if ligne["regime"] == caisse.code:
            serie[int(ligne["annee"])] = (int(ligne["cotisants"]), int(ligne["beneficiaires"]))
    tete: dict = {}
    if caisse.tete:
        tete = _tete(observes, caisse.tete, _codes_de_tete(caisse))
        retraites = observes.retraites["DREES"][caisse.drees or caisse.code]
        serie = {a: (n, retraites[a]) for a, (n, _) in serie.items() if a in retraites}
    derniere = max(serie)
    premiere = derniere
    while premiere - 1 in serie:
        premiere -= 1
    annees = list(range(premiere, derniere + 1))
    return {
        "cotisants": serie[derniere][0],
        "retraites": serie[derniere][1],
        "demographie": {
            "annees": annees,
            "cotisants": [serie[a][0] for a in annees],
            "retraites": [serie[a][1] for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None,
        "historique_reserves": None,
        "point": None,
        "source": "CCSS",
        "annee": derniere,
        **tete,
    }


def _fiche_de_section(caisse: Caisse, regimes: Path, point: dict | None,
                      observes: Observes) -> dict:
    """La fiche d'une complémentaire libérale : les effectifs de sa section,
    la dernière année du recueil, et leur suite sans trou jusqu'à elle ; ce
    que le COR ne publie pas pour elle (financement, comptes, réserves) reste
    vide plutôt qu'inventé. La caisse qui compte sa complémentaire à part la
    met en tête (``tete``)."""
    serie: dict[int, tuple[int, int]] = {}
    for ligne in _lignes(regimes / "effectifs_sections_cnavpl.csv"):
        if ligne["section"] == caisse.code:
            serie[int(ligne["annee"])] = (int(ligne["cotisants"]), int(ligne["allocataires"]))
    derniere = max(serie)
    premiere = derniere
    while premiere - 1 in serie:
        premiere -= 1
    annees = list(range(premiere, derniere + 1))
    return {
        "cotisants": serie[derniere][0],
        "retraites": serie[derniere][1],
        "demographie": {
            "annees": annees,
            "cotisants": [serie[a][0] for a in annees],
            "retraites": [serie[a][1] for a in annees],
        },
        "comptes": None,
        "financement": None,
        "reserves": None,
        "historique_reserves": None,
        "point": point,
        "source": "CNAVPL",
        "annee": derniere,
        **(_tete(observes, caisse.tete, _codes_de_tete(caisse)) if caisse.tete else {}),
    }


def retraites_des_organismes(racine: Path) -> dict[str, dict]:
    """Les retraités de droit direct de chaque organisme, aux années où la
    DREES publie tous ses codes (``drees``, ``_gestionnaires.yaml``) : la somme compte une fois par régime le
    polypensionné, comme l'enquête. Les sections de la CNAVPL, que la DREES
    ne dénombre pas (``section_cnavpl``), viennent du recueil de la CNAVPL, avec leurs cotisants ;
    ``source`` dit d'où vient chaque série."""
    from .regimes import charger_gestionnaires

    organismes = charger_gestionnaires(racine)
    series: dict[str, dict[int, int]] = {}
    for ligne in _lignes(racine / "reference" / "regimes" / "effectifs_retraites.csv"):
        series.setdefault(ligne["caisse"], {})[int(ligne["annee"])] = int(float(ligne["effectifs"]))
    lus: dict[str, dict] = {}
    for organisme, codes in ((o.code, o.drees) for o in organismes.values() if o.drees):
        annees = sorted(set.intersection(*(set(series.get(code, {})) for code in codes)))
        if annees:
            lus[organisme] = {
                "annees": annees,
                "retraites": [somme_ordonnee(series[code][a] for code in codes) for a in annees],
                "source": "DREES",
            }
    sections: dict[str, dict[int, tuple[int, int]]] = {}
    for ligne in _lignes(racine / "reference" / "regimes" / "effectifs_sections_cnavpl.csv"):
        sections.setdefault(ligne["section"], {})[int(ligne["annee"])] = (
            int(ligne["cotisants"]), int(ligne["allocataires"]))
    for section in (o.code for o in organismes.values() if o.section_cnavpl):
        annees = sorted(sections[section])
        lus[section] = {
            "annees": annees,
            "retraites": [sections[section][a][1] for a in annees],
            "cotisants": [sections[section][a][0] for a in annees],
            "source": "CNAVPL",
        }
    return lus


#: Les champs du bloc ``caisse`` que le portage nomme autrement.
NOMS_DU_PORTAGE = {"gere_par": "gerePar", "cotisants_manquent": "cotisantsManquent",
                   "effectifs_manquent": "effectifsManquent",
                   "sans_rapport": "sansRapport", "statuts_avertis": "statutsAvertis"}


#: Un nombre qu'une phrase lit dans la règle de son régime, et l'unité qui suit.
_NOMBRE_DE_LA_REGLE = re.compile(r"\{regle\.(\w+)\.(\d+)\.(\w+)\}(\s[%€])?")


def ligne_en_vigueur(fiche: dict, bloc: str, tranche: int) -> dict:
    """La ligne d'une tranche en vigueur au jour où la fiche a été relue
    (``caisse.relue``), dans un bloc daté d'une fiche de régime : une ligne
    écrite d'avance attend son tour. Sans relecture, la dernière."""
    le = str(((fiche.get("caisse") or {}).get("relue") or {}).get("le", "9999"))
    siennes = [ligne for ligne in fiche.get(bloc) or []
               if ligne.get("tranche", 1) == tranche and str(ligne["du"]) <= le]
    return siennes[-1] if siennes else {}


def nombre_ecrit(valeur: float, unite: str) -> str:
    """Un nombre de la règle, à la française : une part en pour cent, et un
    montant au centime avec ses deux décimales (« 6,10 € »)."""
    lu = Decimal(str(valeur)) * (100 if unite.strip() == "%" else 1)
    lu = lu.quantize(Decimal(1)) if lu == lu.to_integral_value() else lu.normalize()
    if unite.strip() == "€" and lu.as_tuple().exponent == -1:
        lu = lu.quantize(Decimal("0.01"))
    return f"{lu:,f}".replace(",", " ").replace(".", ",")


def phrase_ecrite(texte: str, fiche: dict) -> str:
    """Une phrase de la fiche, les nombres de sa règle écrits : le code
    ``{regle.<bloc>.<tranche>.<champ>}`` lit la ligne en vigueur (:func:`ligne_en_vigueur`)."""
    def lire_la_regle(trouve: re.Match) -> str:
        bloc, tranche, champ, unite = trouve.groups(default="")
        valeur = ligne_en_vigueur(fiche, bloc, int(tranche)).get(champ)
        if valeur is None:
            raise ValueError(f"la phrase lit {bloc}.{tranche}.{champ}, que la règle n'a pas")
        return nombre_ecrit(valeur, unite) + unite

    return _NOMBRE_DE_LA_REGLE.sub(lire_la_regle, texte)


def regle_en_vigueur(fiche: dict, le: str) -> dict:
    """Ce qu'une fiche de régime dit de sa règle à une date et depuis : les
    lignes de ses blocs datés que cette date n'a pas closes, sans leurs notes, et
    ce que le modèle en couvre. Ce que les phrases de la fiche racontent."""
    regle = {bloc: [{cle: valeur for cle, valeur in ligne.items() if cle != "notes"}
                    for ligne in fiche.get(bloc) or []
                    if not ligne.get("au") or str(ligne["au"]) > le]
             for bloc in ("liquidation", "cotisation", "servi")}
    inventaire = fiche.get("inventaire") or {}
    regle["inventaire"] = {cle: inventaire[cle] for cle in
                           ("couverture", "manque", "raison_hors_champ") if cle in inventaire}
    return regle


def empreinte_de_la_regle(fiche: dict, le: str) -> str:
    """L'empreinte de :func:`regle_en_vigueur`, que ``caisse.relue`` garde
    depuis la dernière relecture des phrases (``scripts/relire_fiche.py``)."""
    ecrite = json.dumps(regle_en_vigueur(fiche, le), sort_keys=True, default=str,
                        ensure_ascii=False)
    return hashlib.sha256(ecrite.encode()).hexdigest()[:12]


def bulles(racine: Path) -> dict[str, dict]:
    """Le texte de chaque bulle de la page, lu dans le bloc ``caisse`` du
    fichier de son régime (action 196), rangé par ``rang``.

    Chaque bulle nomme son régime, le fichier qui la porte, et prend son nom
    pour titre quand elle n'en écrit pas un à elle. Qui elle couvre est la
    population du régime ; ses textes, ceux de la ligne d'inventaire qui
    portent ``fiche``, en paires « référence, identifiant ».
    """
    from .regimes import fichiers_de_regimes

    lues = []
    for _, fiche in fichiers_de_regimes(racine):
        caisse = fiche.get("caisse")
        if not caisse:
            continue
        bulle = {"regime": fiche["code"], "nom": fiche.get("nom"),
                 "pour": " ".join(fiche["population"].split()),
                 "textes": [[t["reference"] if t["fiche"] is True else t["fiche"], t.get("id")]
                            for t in fiche["inventaire"]["textes"] if t.get("fiche")]}
        for champ, valeur in caisse.items():
            if champ in ("ident", "raison_de_la_famille", "relue", "chiffres"):
                continue
            if isinstance(valeur, str):
                valeur = phrase_ecrite(valeur, fiche)
            bulle[NOMS_DU_PORTAGE.get(champ, champ)] = valeur
        lues.append((caisse["rang"], caisse["ident"], bulle))
    return {ident: bulle for _, ident, bulle in sorted(lues, key=lambda l: l[0])}


def regimes_des_fiches(racine: Path) -> set[str]:
    """Les régimes qui ont une fiche sur le site : le seul compte que la page,
    son inventaire et ``docs/regimes.md`` donnent (22 décembre 2026)."""
    return {bulle["regime"] for bulle in bulles(racine).values()}
