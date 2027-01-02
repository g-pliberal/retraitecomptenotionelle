"""L'Ircantec, lue au droit.

Deux fiches de la carte, lues au droit le 3 novembre 2026 (action 130) dans
les treize rédactions de l'article 16 de l'arrêté du 30 décembre 1970, de sa
publication, le 9 février 1971, à celle du 14 septembre 2023, et dans les
arrêtés qui les ont faites, au Journal officiel : le coefficient
d'anticipation (`coefficient_anticipation_ircantec`), que l'Ircantec applique
aussi aux points de l'IPACTE et de l'IGRANTE qu'elle a repris le 1er janvier
1971, et les deux majorations des points d'après l'âge du taux plein
(`surcote_ircantec`).

Chaque paramètre d'une version porte le nom du champ de la période qui le
porterait, ou celui d'une constante du portage, qui fait foi
(`moteur/js/droit/liquider.js`). Les fiches de régime en portent la valeur
sur chaque année que la version couvre en entier : `regimes/ircantec.yaml`,
ses deux séries de périodes, une par tranche ; `regimes/ipacte.yaml` et
`regimes/igrante.yaml`, une période chacune, que le moteur lit encore après
leur fermeture (`droit/commun.periode_de_liquidation`). Sinon, la fiche
déclare l'écart, et le test qui suit `ECARTS_DECLARES` le tient, cas par cas.
"""

from __future__ import annotations

import csv
import functools
import json
import re
from datetime import date
from pathlib import Path

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.noyau import carte
from retraite_notionnelle.donnees.regimes import lire_fiche_de_regime
from retraite_notionnelle.types_du_pont.carriere import Metier
from facade import Carriere, Simulateur
from outils_fiches import periodes_ecrites

ANTICIPATION, SURCOTE = "coefficient_anticipation_ircantec", "surcote_ircantec"
LOT = (ANTICIPATION, SURCOTE)
REFERENCE = RACINE_DONNEES / "reference"
RACINE = Path(__file__).resolve().parents[1]
PORTAGE = RACINE / "moteur" / "js" / "droit" / "liquider.js"
#: La création de l'IPACTE, le 1er janvier 1949 (décret n° 51-1445, article
#: 3), et la dernière année que les confrontations parcourent.
DEBUT, HORIZON = 1949, 2050
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre")

#: Les paramètres que sert le portage, et non une période : le nom de sa
#: constante, ou rien, quand il ne sert pas ce que le paramètre dit — un
#: trimestre de quatre-vingt-dix jours : il compte au trimestre, en mois.
DU_PORTAGE = {
    "coefficient_plancher": "COEFFICIENT_ANTICIPATION_PLANCHER",
    "paliers_d_anticipation": "PALIERS_ANTICIPATION",
    "majoration_par_trimestre_ecoule": "SURCOTE_IRCANTEC_AGE",
    "majoration_par_trimestre_cotise": "SURCOTE_IRCANTEC_DUREE",
    "trimestre_en_jours": None,
}
#: Ce que le moteur lit dans la version même, à la date d'effet de la pension
#: (`baremeIrcantec`, dans le portage), et qu'aucune période n'a donc à
#: porter : la table par année d'âge, jusqu'au 31 août 1983, et, là où elle
#: sert, l'absence des paliers de l'escalier qui la remplace ; l'absence de
#: durée, jusqu'au 1er avril 1983, qui abat à l'âge seul quelle que soit la
#: période — celle de l'IPACTE et de l'IGRANTE porte la durée ; l'âge et la
#: durée qui exonèrent l'agent de soixante-trois ans, jusqu'au 31 décembre 2003
#: (6° a), et la femme de la loi du 12 juillet 1977, jusqu'au 31 mars 1983 (5°) ;
#: les dix ans dont l'Ircantec devance l'âge normal, sans la base
#: (`ageAuPlusTotSansLaBase`, depuis le 21 novembre 2026).
DE_LA_VERSION = {"coefficients_par_annee_d_age", "exoneration_des_agents_de_soixante_trois_ans",
                 "exoneration_des_femmes_de_1977", "anticipation_maximale_annees"}
#: Le paramètre qu'un test à lui confronte au dépôt : la durée que la seconde
#: table lit de 1983 à 2003.
A_PART = {"duree_de_la_seconde_table_trimestres"}

#: Les versions du coefficient d'après le 1er juillet 2011.
DEPUIS_2011 = ("ages_de_2010", "compte_de_prevention_2018", "ancres_fixes_2023")
FERMES = ("ipacte", "igrante")

#: Ce que le modèle fait autrement que le droit : la fiche, la version, le
#: champ qu'elle lit et que le dépôt porte autrement, les régimes où il le
#: porte autrement (tous, ou le portage, sans eux), et l'article que cite
#: l'approximation qui le déclare. Le modèle garde soixante-cinq ans aux
#: points de l'IPACTE et de l'IGRANTE après le 1er juillet 2011 ; il compte en
#: mois le trimestre de la surcote, de quatre-vingt-dix jours depuis 2023.
ECARTS_DECLARES = [
    *[(ANTICIPATION, version, "age_taux_plein_par_generation", FERMES, "L. 351-8")
      for version in DEPUIS_2011],
    (SURCOTE, "precisions_de_2023", "trimestre_en_jours", None, "IV, 3°"),
]


def _versions(nom: str) -> list[dict]:
    versions = carte.fiches()[nom].get("versions") or []
    assert versions, f"{nom} n'a pas de versions"
    return versions


def _version(nom: str, identifiant: str) -> dict:
    return next(v for v in _versions(nom) if v["id"] == identifiant)


def _bornes(version: dict) -> list:
    return version["bornes"]["liquidation.date_effet"]


def _annees_entieres(debut: date | None, fin: date | None) -> range:
    """Les années civiles que [debut, fin) couvre en entier, depuis 1949."""
    premiere = DEBUT if debut is None else debut.year + (debut.timetuple().tm_yday > 1)
    return range(max(premiere, DEBUT), HORIZON + 1 if fin is None else fin.year)


@functools.cache
def _periodes_du_regime(code: str) -> tuple[dict, ...]:
    return tuple(periodes_ecrites(lire_fiche_de_regime(REFERENCE / "regimes" / f"{code}.yaml")))


def _periodes(code: str, annee: int) -> list[dict]:
    """Les périodes qui liquident dans ce régime une pension de l'année : les
    deux tranches de l'Ircantec ; la période de la dernière année d'un régime
    fermé, après elle ; rien avant sa première."""
    periodes = _periodes_du_regime(code)
    annee = min(annee, max(9999 if p["fin"] is None else p["fin"] for p in periodes))
    return [p for p in periodes
            if p["debut"] <= annee and (p["fin"] is None or annee <= p["fin"])]


def _constante(nom: str):
    """Une constante du portage, sa valeur littérale."""
    trouve = re.search(rf"^(?:export )?const {nom} = (.+);$", PORTAGE.read_text(encoding="utf-8"), re.M)
    assert trouve, f"le portage ne définit plus {nom}"
    return json.loads(trouve.group(1))


def _valeur(valeur):
    """Une valeur comparable : un barème, liste dans le YAML, en tuple."""
    return tuple(_valeur(v) for v in valeur) if isinstance(valeur, list) else valeur


def _portes(version: dict, champ: str, code: str | None) -> set:
    """Ce que le dépôt porte pour ce champ : la constante du portage, ou les
    valeurs des périodes du régime sur les années que la version couvre en
    entier ; rien si elle n'en couvre aucune."""
    if champ in DU_PORTAGE:
        constante = DU_PORTAGE[champ]
        return {None if constante is None else _valeur(_constante(constante))}
    return {_valeur(periode.get(champ))
            for annee in _annees_entieres(*_bornes(version))
            for periode in _periodes(code, annee)}


def _lu_dans_la_version(nom: str, version: dict, champ: str) -> bool:
    """Le moteur lit-il ce paramètre dans la version même (:data:`DE_LA_VERSION`) ?
    Les paliers aussi, là où la version n'en a pas et lit la table ; la durée,
    là où la version n'en a pas ; le plancher, là où la version lit la table et
    qu'il en est la première ligne, celle de l'âge le plus bas (0,40 en 1951),
    que le moteur sert sans la constante du portage."""
    parametres = version["contenu"]["parametres"]
    table = parametres.get("coefficients_par_annee_d_age")
    return nom == ANTICIPATION and (
        champ in DE_LA_VERSION
        or (champ == "paliers_d_anticipation" and parametres[champ] is None
            and table is not None)
        or (champ == "coefficient_plancher" and table is not None
            and parametres[champ] == table[0])
        or (champ == "duree_requise_par_generation" and parametres[champ] is None))


def _declare(nom: str, version: str, champ: str, code: str | None) -> bool:
    return any((n, v, c) == (nom, version, champ) and (regimes is None or code in regimes)
               for n, v, c, regimes, _ in ECARTS_DECLARES)


def _en_toutes_lettres(jour: date) -> str:
    return f"{'1er' if jour.day == 1 else jour.day} {MOIS[jour.month - 1]} {jour.year}"


def test_chaque_version_nait_du_texte_qui_la_coupe():
    """Chaque fiche du lot couvre toute date d'effet ; chaque version commence
    le jour où entre en vigueur le texte qui la fait naître (`nee_de`), qu'elle
    cite parmi ses textes, ou le jour que ce texte fixe, et qu'il cite : « à
    compter du 1er avril 1983 », plus tôt que sa publication, « à compter du
    1er janvier 2010 », plus tard."""
    for nom in LOT:
        versions = _versions(nom)
        assert _bornes(versions[0])[0] is None and _bornes(versions[-1])[1] is None, nom
        for avant, apres in zip(versions, versions[1:]):
            assert _bornes(avant)[1] == _bornes(apres)[0], (nom, apres["id"])
        for version in versions:
            if version.get("nee_de"):
                texte = next((t for t in version.get("textes") or []
                              if t.get("id") == version["nee_de"]), None)
                assert texte is not None, (nom, version["id"])
                debut = _bornes(version)[0]
                assert (texte["en_vigueur"] == debut
                        or f"compter du {_en_toutes_lettres(debut)}" in str(texte.get("citation"))
                        ), (nom, version["id"])


def test_les_periodes_et_le_portage_portent_ce_que_chaque_version_lit():
    """Sur chaque année que la version couvre en entier, les périodes de chacun
    de ses régimes portent la valeur que la version lit, sous le même nom ; le
    portage, la constante qui la sert ; sinon, l'écart est déclaré."""
    for nom in LOT:
        regimes = carte.fiches()[nom]["regimes"]
        for version in _versions(nom):
            for champ, lu in (version["contenu"].get("parametres") or {}).items():
                if champ in A_PART or _lu_dans_la_version(nom, version, champ):
                    continue
                for code in [None] if champ in DU_PORTAGE else regimes:
                    portes = _portes(version, champ, code)
                    if portes and not _declare(nom, version["id"], champ, code):
                        assert portes == {_valeur(lu)}, (nom, version["id"], champ, code)


@pytest.mark.parametrize("nom, version, champ, regimes, article", ECARTS_DECLARES)
def test_ce_que_le_modele_fait_autrement_la_fiche_le_declare(nom, version, champ, regimes,
                                                             article):
    """La version lit une valeur que le dépôt ne porte pas, dans les régimes
    nommés ; une approximation de la fiche touche cette version et cite
    l'article qui la fonde."""
    fiche = carte.fiches()[nom]
    lue = _version(nom, version)
    valeur = _valeur(lue["contenu"]["parametres"][champ])
    codes = [None] if champ in DU_PORTAGE else (regimes or fiche["regimes"])
    portes = set().union(*(_portes(lue, champ, code) for code in codes))
    assert portes and valeur not in portes, (nom, version, champ)
    assert any(version in (a.get("version") or []) and article in str(a.get("textes") or "")
               for a in fiche.get("approximations") or []), (nom, version, article)


def _lignes(relatif: str) -> list[dict]:
    with (REFERENCE / relatif).open(encoding="utf-8", newline="") as flux:
        return list(csv.DictReader(ligne for ligne in flux if not ligne.startswith("#")))


def _escalier(manquants: int) -> float:
    """Le coefficient du portage pour un nombre de trimestres d'anticipation,
    lu dans ses paliers."""
    coefficient, precedent = 1.0, 0
    for borne, pas in _constante("PALIERS_ANTICIPATION"):
        coefficient -= max(0, min(manquants, borne) - precedent) * pas
        precedent = borne
    return round(coefficient, 6)


def test_la_table_de_1970_est_l_escalier_aux_annees_revolues():
    """« AGES COEFFICIENTS : 55 ans 0,43 […] 64 ans 0,96 » : la table de
    l'arrêté du 30 décembre 1970, que les rédactions suivent jusqu'au 31 août
    1983, est l'escalier du portage à chaque anniversaire ; entre deux, elle
    garde le coefficient de l'âge révolu, que l'escalier relève à chaque
    trimestre, jusqu'à 5,25 points de plus. Le moteur la lit dans la fiche
    jusqu'à cette date (:data:`DE_LA_VERSION`)."""
    table = _version(ANTICIPATION, "arrete_de_1970")["contenu"]["parametres"][
        "coefficients_par_annee_d_age"]
    assert len(table) == 10
    assert [round(c, 6) for c in table] == [_escalier(4 * (65 - age)) for age in range(55, 65)]
    entre_deux = max(_escalier(4 * (65 - age) - t) - table[age - 55]
                     for age in range(55, 65) for t in range(1, 4))
    assert round(entre_deux, 6) == 0.0525


def test_les_ancres_fixes_de_2023_tombent_sur_l_escalier_du_portage():
    """La rédaction du 14 septembre 2023 ancre l'escalier à soixante-deux ans,
    0,78, et à soixante-quatre, 0,88, et non plus à l'âge légal : pour toute
    génération qui atteint après ce jour l'âge du 1° de L. 351-8, soixante-sept
    ans, ce sont vingt et douze trimestres avant lui, où le portage, qui
    ancre ses paliers sur l'âge du taux plein, rend les mêmes coefficients ;
    et 0,43 dix ans avant."""
    ages = {float(l["generation"]): float(l["age"])
            for l in _lignes("legislation/age_annulation_decote.csv")}

    def age(generation: int) -> float:
        """La ligne de la génération, ou de la dernière qui la précède."""
        return ages[max(g for g in ages if g <= generation)]

    tardives = {age(g) for g in range(1950, 2001) if g + 1 + age(g) > 2023 + 8.5 / 12}
    assert tardives == {67.0}
    assert (_escalier(4 * (67 - 62)), _escalier(4 * (67 - 64)), _escalier(40)) == (0.78, 0.88, 0.43)
    assert _constante("COEFFICIENT_ANTICIPATION_PLANCHER") == _escalier(40)


def test_la_seconde_table_de_1983_lit_trente_sept_ans_et_demi():
    """De 1983 à 2003, le II de l'article 16 ouvre la seconde table à la durée
    « comprise entre trente-deux ans et demi et trente-sept ans et demi », et
    assimile à soixante-cinq ans l'âge où l'agent « aurait effectivement
    compté trente-sept années et demie d'assurance » ; le modèle y lit la
    durée du régime général de la génération (`duree_requise_par_generation`).
    Elles sont égales pour toute génération de soixante à soixante-cinq ans
    jusqu'en 1993 ; la loi du 22 juillet 1993 relève la seconde d'un trimestre
    par génération dès 1934 : de 1994 à 2003, la fiche déclare l'écart."""
    lignes = _lignes("legislation/duree_assurance_requise.csv")
    durees = {int(float(l["generation"])): int(l["trimestres"]) for l in lignes}

    def duree(generation: int) -> int:
        return durees[max(g for g in durees if g <= generation)]

    lues = [(version, version["contenu"]["parametres"].get("duree_de_la_seconde_table_trimestres"))
            for version in _versions(ANTICIPATION)]
    lues = [(version, lu) for version, lu in lues if lu]
    assert {lu for _, lu in lues} == {150}
    ecarts = {annee for version, lu in lues for annee in _annees_entieres(*_bornes(version))
              if any(duree(annee - age) != lu for age in range(60, 66))}
    assert min(ecarts) == 1994 and max(ecarts) == 2003
    fiche = carte.fiches()[ANTICIPATION]
    touchees = {version["id"] for version, _ in lues
                if set(_annees_entieres(*_bornes(version))) & ecarts}
    assert any(touchees <= set(a.get("version") or []) and "1994" in str(a.get("ecart"))
               for a in fiche.get("approximations") or []), touchees


# -- le coefficient servi, dans les deux moteurs --------------------------------

#: Un agent contractuel de l'État, né le 15 janvier 1922, payé deux plafonds :
#: des points de l'IPACTE au-dessus du plafond de 1951 à 1970, de l'IGRANTE
#: au-dessous de 1960 à 1970, de l'Ircantec ensuite. Ses âges se comptent de
#: février (R. 351-37) : soixante ans en février 1982.
REQUETE = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "debut": "30", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "interruptions": "", "liquidation": "60", "naissance": "1922-01-15", "primes": "0",
    "profil": "plat", "projection": "cor_reference", "salaire": "2", "sexe": "H",
    "statut": "contractuel_public", "stock": "prix", "table": "unisexe",
}
#: Les trois régimes dont l'article 16 affecte les points.
EN_POINTS = ("igrante", "ipacte", "ircantec")


def _servis(sortie: dict) -> dict:
    """La date d'effet, et le coefficient d'anticipation que la formule de
    chacun des trois régimes affiche, ``None`` sans coefficient."""
    liquidation = sortie["liquidations"][0]
    servis = {"date": liquidation["ouverture"]["date_effet"]}
    for pension in liquidation["pensions"]["regimes"]:
        if pension["regime"] in EN_POINTS:
            trouve = re.search(r"coefficient d'anticipation ([0-9.]+)", pension["detail"])
            servis[pension["regime"]] = float(trouve.group(1)) if trouve else None
    return servis


@functools.cache
def _servis_par_le_portage(cas: str) -> list[dict]:
    """Ce que sert le portage pour chaque requête de ``cas`` (JSON, une liste
    de retouches de la requête). Son jumeau Python, qui le refaisait, ne sert
    plus (action 161, étape 8c) : les attendus viennent des textes."""
    import shutil

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    from outils_sorties import lancer

    requetes = [{**REQUETE, **retouche} for retouche in json.loads(cas)]
    return [_servis(sortie) for sortie in lancer("comparer-liquidation.mjs", requetes)]


def _attendus(date: str, coefficient: float | None) -> dict:
    return {"date": date, **{code: coefficient for code in EN_POINTS}}


#: La table par année d'âge, jusqu'au 31 août 1983 : la retouche de la
#: requête, la date d'effet, et le coefficient lu à la main dans l'article 16
#: (« 60 ans 0,78 […] 61 ans 0,83 […] 63 ans 0,92 […] 64 ans 0,96 »), là où
#: l'escalier au trimestre de l'arrêté du 26 juillet 1983 donnerait 0,8175,
#: 0,95 et 0,95 ; puis l'escalier, dès sa publication.
TABLE_PAR_ANNEE_D_AGE = [
    # Soixante ans et neuf mois en novembre 1982 : la ligne de soixante ans,
    # 0,78 ; l'escalier en eût donné 0,78 + 3 × 0,0125 = 0,8175.
    ({"liquidation_mois": "9"}, "1982-11-01", 0.78),
    # Né en 1919, soixante-trois ans et onze mois en janvier 1983 : la ligne
    # de soixante-trois ans, 0,92 ; l'escalier, 0,88 + 7 × 0,01 = 0,95.
    ({"naissance": "1919-01-15", "liquidation": "63", "liquidation_mois": "11"},
     "1983-01-01", 0.92),
    # Né en 1922, au travail à vingt-cinq ans, parti à soixante et un ans et
    # trois mois en mai 1983 avec cent quarante-cinq trimestres : la seconde
    # table, ouverte le 1er avril 1983 (II), assimile à soixante-cinq ans l'âge
    # où il aurait les cent cinquante, cinq trimestres plus tard : il est
    # « âgé » de 65 − 5/4 = 63,75 ans, la ligne de soixante-trois ans, 0,92,
    # meilleure que celle de son âge, soixante et un ans, 0,83. L'escalier lui
    # eût donné 1 − 5 × 0,01 = 0,95.
    ({"debut": "25", "liquidation": "61", "liquidation_mois": "3"}, "1983-05-01", 0.92),
    # Né en 1923, soixante ans et neuf mois en novembre 1983, après la
    # publication de l'arrêté du 26 juillet 1983 : l'escalier, 0,8175.
    ({"naissance": "1923-01-15", "liquidation_mois": "9"}, "1983-11-01", 0.8175),
]


def test_avant_le_31_aout_1983_la_table_par_annee_d_age():
    """De 1971 au 31 août 1983, l'article 16 ne donne qu'un coefficient par
    année d'âge, et les deux moteurs le servent aux points des trois régimes,
    à l'âge révolu ; l'escalier au trimestre, dès la publication de l'arrêté
    qui le crée (« fixés désormais par trimestre »)."""
    cas = json.dumps([retouche for retouche, _, _ in TABLE_PAR_ANNEE_D_AGE])
    portage = _servis_par_le_portage(cas)
    attendus = [_attendus(date, coefficient) for _, date, coefficient in TABLE_PAR_ANNEE_D_AGE]
    assert portage == attendus


#: L'exonération de qui a la durée du taux plein du régime général : la
#: retouche de la requête, et ce que servent les trois régimes — le
#: coefficient lu à la main dans la table de l'article 16, ``None`` sans
#: coefficient. Au travail dès dix-huit ans, l'agent né en 1922 a plus de cent
#: cinquante trimestres à soixante ans ; le 6° c) ne l'exonère qu'« à compter
#: du 1er avril 1983 », et l'IPACTE et l'IGRANTE, dont les fiches portent la
#: durée du régime général sur leur seule période, avec l'Ircantec.
EXONERATION_A_LA_DUREE = [
    # Soixante ans et neuf mois en novembre 1982 : la ligne de soixante ans.
    ({"debut": "18", "liquidation_mois": "9"}, _attendus("1982-11-01", 0.78)),
    # Soixante et un ans et un mois en mars 1983 : la ligne de soixante et un
    # ans, le 6° c) n'est pas encore en vigueur.
    ({"debut": "18", "liquidation": "61", "liquidation_mois": "1"},
     _attendus("1983-03-01", 0.83)),
    # Le mois suivant, en avril 1983 : aucun coefficient.
    ({"debut": "18", "liquidation": "61", "liquidation_mois": "2"},
     _attendus("1983-04-01", None)),
    # Né en 1905, parti à soixante-deux ans en février 1967, avant l'Ircantec :
    # la ligne de soixante-deux ans, 0,88, de la table que l'arrêté du 31
    # décembre 1959 donne à l'IPACTE dès 1960, et que la version
    # ipacte_et_igrante présume pour l'IGRANTE.
    ({"naissance": "1905-01-15", "debut": "18", "liquidation": "62"},
     {"date": "1967-02-01", "igrante": 0.88, "ipacte": 0.88}),
]


def test_la_duree_n_exonere_qu_a_compter_du_1er_avril_1983():
    """Avant le 1er avril 1983, la durée du taux plein, seule, n'exonère pas
    l'homme de soixante et un ans : les deux moteurs lisent dans la version de
    la date d'effet que le coefficient se lit à l'âge, pour les points de
    l'Ircantec comme pour ceux de l'IPACTE et de l'IGRANTE, dès 1951. L'âge et
    la durée exonèrent pourtant, avant cette date, l'agent de soixante-trois
    ans dès le 1er juillet 1982 (6° a) et la femme de la loi du 12 juillet
    1977 dès le 30 septembre 1978 (5°), que les deux tests suivants
    rejouent."""
    portage = _servis_par_le_portage(json.dumps([retouche for retouche, _ in
                                                EXONERATION_A_LA_DUREE]))
    attendus = [attendu for _, attendu in EXONERATION_A_LA_DUREE]
    assert portage == attendus


#: Une carrière dont la durée ne se discute pas : salarié du privé dès dix-huit
#: ans, payé 0,8 plafond, aux assurances sociales jusqu'en 1944 puis au régime
#: général, agent contractuel de l'État depuis janvier 1951, payé deux
#: plafonds : des points de l'IPACTE, de l'IGRANTE et de l'Ircantec, et quatre
#: trimestres par année pleine, aux assurances sociales puis au régime général.
PRIVE_PUIS_AGENT = {"debut": "18", "statut": "salarie_prive_non_cadre", "salaire": "0.8",
                    "metier2_debut": "1951-01", "metier2_statut": "contractuel_public",
                    "metier2_salaire": "2"}

#: Le 6° a) de l'article 16 (LEGIARTI000006381610) : le coefficient n'est pas
#: applicable « A compter du 1er juillet 1982 aux agents visés aux articles
#: L. 351-16 et L. 351-17 du code du travail remplissant les conditions fixées
#: par l'article 9, alinéa 2, de l'ordonnance du 26 mars 1982 », qui les dit
#: « âgés d'au moins soixante-trois ans et justifiant d'une durée d'assurance de
#: 150 trimestres » (LEGIARTI000006275868). La retouche de la requête, et ce
#: que servent les trois régimes — la ligne de la table lue à la main, ``None``
#: sans coefficient. Né en 1919, au travail dès février 1937, l'agent a au
#: moins 7 × 4 + 37 × 4 = 176 trimestres de 1938 à 1981, plus de cent
#: cinquante.
AGENTS_DE_SOIXANTE_TROIS_ANS = [
    # Soixante-trois ans et quatre mois en juin 1982, avant le 1er juillet : la
    # ligne de soixante-trois ans.
    ({**PRIVE_PUIS_AGENT, "naissance": "1919-01-15", "liquidation": "63",
      "liquidation_mois": "4"}, _attendus("1982-06-01", 0.92)),
    # Le mois suivant, le 1er juillet 1982 : aucun coefficient.
    ({**PRIVE_PUIS_AGENT, "naissance": "1919-01-15", "liquidation": "63",
      "liquidation_mois": "5"}, _attendus("1982-07-01", None)),
    # Soixante-trois ans et six mois en août 1982 : aucun coefficient, quand la
    # ligne de soixante-trois ans donnerait 0,92.
    ({**PRIVE_PUIS_AGENT, "naissance": "1919-01-15", "liquidation": "63",
      "liquidation_mois": "6"}, _attendus("1982-08-01", None)),
    # Soixante-quatre ans et un mois en mars 1983 : aucun coefficient, quand la
    # ligne de soixante-quatre ans donnerait 0,96.
    ({**PRIVE_PUIS_AGENT, "naissance": "1919-01-15", "liquidation": "64",
      "liquidation_mois": "1"}, _attendus("1983-03-01", None)),
    # Agent depuis ses trente ans, en février 1949, et rien avant : au plus
    # 4 + 32 × 4 + 4 = 136 trimestres en juillet 1982, moins de cent
    # cinquante. La ligne de soixante-trois ans.
    ({"naissance": "1919-01-15", "liquidation": "63", "liquidation_mois": "6"},
     _attendus("1982-08-01", 0.92)),
    # Né en 1920, soixante-deux ans et six mois en août 1982 : l'âge manque, la
    # ligne de soixante-deux ans.
    ({**PRIVE_PUIS_AGENT, "naissance": "1920-01-15", "liquidation": "62",
      "liquidation_mois": "6"}, _attendus("1982-08-01", 0.88)),
    # Revenu au privé en 1975 : un ancien agent, que le 6° a) ne nomme pas ; le
    # 6° b), qui le nomme, demande l'inscription comme demandeur d'emploi au
    # 1er février 1982 (article 9, alinéa 3). La ligne de soixante-trois ans.
    ({**PRIVE_PUIS_AGENT, "naissance": "1919-01-15", "liquidation": "63",
      "liquidation_mois": "6", "metier3_debut": "1975-01",
      "metier3_statut": "salarie_prive_non_cadre"}, _attendus("1982-08-01", 0.92)),
    # Élu local depuis 1975, à l'Ircantec lui aussi : ce n'est pas un agent non
    # titulaire. La même ligne.
    ({**PRIVE_PUIS_AGENT, "naissance": "1919-01-15", "liquidation": "63",
      "liquidation_mois": "6", "metier3_debut": "1975-01",
      "metier3_statut": "elu_local"}, _attendus("1982-08-01", 0.92)),
]


def test_l_agent_de_soixante_trois_ans_et_cent_cinquante_trimestres_des_juillet_1982():
    """Du 1er juillet 1982 au 31 mars 1983, avant la durée du 6° c), l'agent
    non titulaire de soixante-trois ans qui a cent cinquante trimestres n'a
    pas de coefficient (6° a), aux trois régimes, dans les deux moteurs ;
    l'ancien agent, l'élu local, l'agent plus jeune ou à la durée courte
    gardent la table."""
    portage = _servis_par_le_portage(json.dumps([retouche for retouche, _ in
                                                AGENTS_DE_SOIXANTE_TROIS_ANS]))
    attendus = [attendu for _, attendu in AGENTS_DE_SOIXANTE_TROIS_ANS]
    assert portage == attendus


#: Le 6° a) reste écrit, mot pour mot, dans les rédactions du 31 août 1983 et
#: du 2 octobre 1990 (LEGIARTI000006381610 et 611), sans terme, jusqu'à celle du
#: 1er janvier 2004 (LEGIARTI000006381612), qui le récrit : « a) Aux agents et
#: anciens agents admis à faire liquider leur retraite au régime général en
#: application de l'article L. 351-1-1 ». La durée, « dans le régime général ou
#: dans ce régime et un ou plusieurs autres régimes de base obligatoires »
#: (décret n° 82-628, article 13, LEGIARTI000006763435). Agent contractuel
#: depuis février de ses vingt-cinq ou vingt-six ans, payé deux plafonds :
#: quatre trimestres l'année de son entrée, quatre par année pleine ensuite,
#: au régime général ; la durée de sa génération, R. 351-45 (LEGIARTI000006749450),
#: 153 trimestres pour l'assuré né en 1936, 155 pour 1938, 160 pour la pension
#: qui prend effet après le 31 décembre 2002.
AGENTS_DE_SOIXANTE_TROIS_ANS_JUSQU_EN_2003 = [
    # Né en 1936, agent depuis février 1961, soixante-trois ans en février 1999 :
    # 4 + 37 × 4 = 152 trimestres de 1961 à 1998, cent cinquante au moins ;
    # aucun coefficient, quand la seconde table donnerait 0,88 + 11 × 0,01 =
    # 0,99, à l'âge de 65 − 1/4 ans.
    ({"naissance": "1936-01-15", "debut": "25", "liquidation": "63"},
     _attendus("1999-02-01", None)),
    # Né en 1938, agent depuis février 1964, soixante-quatre ans en février 2002 :
    # 4 + 37 × 4 = 152 trimestres de 1964 à 2001 ; aucun coefficient, quand la
    # seconde table donnerait 0,88 + 9 × 0,01 = 0,97, à l'âge de 65 − 3/4 ans.
    ({"naissance": "1938-01-15", "debut": "26", "liquidation": "64"},
     _attendus("2002-02-01", None)),
    # Né en 1940, agent depuis février 1966, soixante-trois ans et dix mois en
    # décembre 2003 : 4 + 36 × 4 = 148 trimestres de 1966 à 2002, et au moins
    # trois des onze mois de 2003 ; aucun coefficient.
    ({"naissance": "1940-01-15", "debut": "26", "liquidation": "63",
      "liquidation_mois": "10"}, _attendus("2003-12-01", None)),
    # Le mois suivant, le 1er janvier 2004, la rédaction qui n'a plus ce 6° a) :
    # 4 + 37 × 4 = 152 trimestres, huit de moins que 160 ; la seconde table, à
    # l'âge de 65 − 8/4 = 63 ans, 0,88 + 4 × 0,01 = 0,92, et l'âge, soixante-trois
    # ans et onze mois, sept trimestres écoulés depuis soixante-deux ans,
    # 0,88 + 7 × 0,01 = 0,95, que le total ne peut passer en dessous.
    ({"naissance": "1940-01-15", "debut": "26", "liquidation": "63",
      "liquidation_mois": "11"}, _attendus("2004-01-01", 0.95)),
]


def test_le_6_a_sert_l_agent_de_soixante_trois_ans_jusqu_au_1er_janvier_2004():
    """Du 1er avril 1983 au 31 décembre 2003, l'article 16 garde le 6° a), et
    l'agent de soixante-trois ans qui a cent cinquante trimestres, mais pas la
    durée de sa génération, n'a pas de coefficient, aux trois régimes, dans
    les deux moteurs ; dès le 1er janvier 2004, la seconde table et l'âge."""
    portage = _servis_par_le_portage(json.dumps(
        [retouche for retouche, _ in AGENTS_DE_SOIXANTE_TROIS_ANS_JUSQU_EN_2003]))
    attendus = [attendu for _, attendu in AGENTS_DE_SOIXANTE_TROIS_ANS_JUSQU_EN_2003]
    assert portage == attendus


#: Le 5° de l'article 16, rédaction du 30 septembre 1978 (LEGIARTI000006381609) :
#: le coefficient n'est pas applicable « Aux femmes qui bénéficient d'une
#: pension de vieillesse du régime général de sécurité sociale attribuée dans
#: les conditions fixées par la loi n° 77-774 du 12 juillet 1977 » ; celles que
#: le décret du 29 décembre 1945, article 70-2, c), dit (LEGIARTI000006760658) :
#: « trente-sept ans et demi d'assurance dans le régime général ou dans ce
#: régime et celui des salariés agricoles », soixante-trois ans pour la pension
#: qui prend effet en 1978, soixante ans après.
FEMMES_DE_LA_LOI_DE_1977 = [
    # Née en 1920, au travail dès février 1938, partie à soixante ans en février
    # 1980 : 6 × 4 + 35 × 4 = 164 trimestres de 1939 à 1979, aux assurances
    # sociales puis au régime général ; aucun coefficient, quand la ligne de
    # soixante ans donnerait 0,78.
    ({**PRIVE_PUIS_AGENT, "naissance": "1920-01-15", "sexe": "F"},
     _attendus("1980-02-01", None)),
    # Un homme, le même jour : la ligne de soixante ans.
    ({**PRIVE_PUIS_AGENT, "naissance": "1920-01-15"}, _attendus("1980-02-01", 0.78)),
    # Au travail à vingt-cinq ans, en février 1945 : au plus 4 + 34 × 4 + 4 =
    # 144 trimestres en janvier 1980, moins de cent cinquante. La ligne de
    # soixante ans.
    ({**PRIVE_PUIS_AGENT, "naissance": "1920-01-15", "debut": "25", "sexe": "F"},
     _attendus("1980-02-01", 0.78)),
    # Née en 1915, au travail dès février 1933, soixante-trois ans et huit mois
    # en octobre 1978 : 11 × 4 + 33 × 4 = 176 trimestres de 1934 à 1977 ; aucun
    # coefficient, quand la ligne de soixante-trois ans donnerait 0,92.
    ({**PRIVE_PUIS_AGENT, "naissance": "1915-01-15", "sexe": "F", "liquidation": "63",
      "liquidation_mois": "8"}, _attendus("1978-10-01", None)),
    # Le mois d'avant, en septembre 1978, avant la rédaction du 30 septembre :
    # la ligne de soixante-trois ans.
    ({**PRIVE_PUIS_AGENT, "naissance": "1915-01-15", "sexe": "F", "liquidation": "63",
      "liquidation_mois": "7"}, _attendus("1978-09-01", 0.92)),
    # Née en 1918, soixante ans et huit mois en octobre 1978 : la loi demande
    # soixante-trois ans en 1978, la ligne de soixante ans.
    ({**PRIVE_PUIS_AGENT, "naissance": "1918-01-15", "sexe": "F",
      "liquidation_mois": "8"}, _attendus("1978-10-01", 0.78)),
    # Née en 1922, au travail dès février 1940, soixante et un ans et un mois en
    # mars 1983 : 4 × 4 + 38 × 4 = 168 trimestres de 1941 à 1982 ; aucun coefficient,
    # quand la ligne de soixante et un ans donnerait 0,83.
    ({**PRIVE_PUIS_AGENT, "naissance": "1922-01-15", "sexe": "F", "liquidation": "61",
      "liquidation_mois": "1"}, _attendus("1983-03-01", None)),
]


def test_la_femme_de_la_loi_de_1977_du_30_septembre_1978_au_1er_avril_1983():
    """Du 30 septembre 1978 au 31 mars 1983, la femme de trente-sept ans et
    demi d'assurance au régime général, de soixante-trois ans en 1978, de
    soixante ans ensuite, n'a pas de coefficient (5°), aux trois régimes, dans
    les deux moteurs ; l'homme, ou la femme sans la durée, garde la table."""
    portage = _servis_par_le_portage(json.dumps([retouche for retouche, _ in
                                                FEMMES_DE_LA_LOI_DE_1977]))
    attendus = [attendu for _, attendu in FEMMES_DE_LA_LOI_DE_1977]
    assert portage == attendus


# -- l'anticipation sans la base -------------------------------------------------

#: L'Ircantec se demande sans le régime général, dix ans au plus avant l'âge
#: « normal » : « Cependant elle peut faire l'objet d'une anticipation, au plus
#: tôt à cinquante-cinq ans » (article 16, de 1971 au 30 juin 2011), « au plus
#: tôt dix ans avant que l'assuré ait atteint » l'âge du 1° de L. 351-8 (depuis
#: le 1er juillet 2011, LEGIARTI000024266924 à LEGIARTI000048065521) ; la
#: caisse la sert « au plus tôt à l'âge de 57 ans ». Avant l'âge légal, l'âge
#: seul : la seconde table ne vaut que pour les agents « âgés de soixante à
#: soixante-cinq ans » (1983), puis d'un âge « compris entre l'âge prévu à
#: l'article L. 161-17-2 [...] et l'âge prévu au 1° de l'article L. 351-8 »
#: (II). La retouche de la requête, et, départ par départ, sa date et les
#: coefficients des trois régimes en points qu'il sert — lus à la main dans la
#: version de la date d'effet —, ou ``"base"`` pour le départ du régime
#: général, qui attend son âge.
SANS_LA_BASE = [
    # Né le 15 janvier 1966, contractuel dès vingt-deux ans, parti à
    # cinquante-sept ans en février 2023 : dix ans avant soixante-sept ans, le
    # plancher, 0,43 ; le régime général attend son âge légal.
    ({"naissance": "1966-01-15", "debut": "22", "liquidation": "57"},
     [{"date": "2023-02-01", "ircantec": 0.43}, "base"]),
    # Né le 15 juin 1946, contractuel dès 1968, parti à cinquante-six ans en
    # juillet 2002 : l'escalier de 1983, 0,43 à cinquante-cinq ans et quatre
    # trimestres de 0,0175, 0,50, aux points de l'IPACTE et de l'IGRANTE de
    # 1968 à 1970 comme à ceux de l'Ircantec ; le régime général s'ouvre à
    # soixante ans, en juillet 2006.
    ({"naissance": "1946-06-15", "debut": "22", "liquidation": "56"},
     [{"date": "2002-07-01", **{code: 0.50 for code in EN_POINTS}}, "base"]),
    # Né le 15 janvier 1920, contractuel dès 1950, parti à cinquante-sept ans
    # en février 1977 : la table par année d'âge, « 57 ans 0,57 », aux points
    # de l'IPACTE, de l'IGRANTE et de l'Ircantec ensemble.
    ({"naissance": "1920-01-15", "liquidation": "57"},
     [{"date": "1977-02-01", **{code: 0.57 for code in EN_POINTS}}, "base"]),
    # Avant le plancher, l'Ircantec ne se demande pas encore : elle suit le
    # régime général, et rien n'est servi avant lui, plutôt qu'une pension
    # servie dès le plancher au coefficient le plus bas. Né le 15 janvier
    # 1966, parti à cinquante-six ans en février 2022, un an avant
    # cinquante-sept ans ; né le 15 juin 1946, parti à cinquante-quatre ans en
    # juillet 2000, un an avant les cinquante-cinq ans d'alors.
    ({"naissance": "1966-01-15", "debut": "22", "liquidation": "56"}, ["base"]),
    ({"naissance": "1946-06-15", "debut": "22", "liquidation": "54"}, ["base"]),
]


def _departs_servis(sortie: dict) -> list:
    """Chaque départ : sa date et le coefficient de chacun des trois régimes en
    points qu'il sert, ou ``"base"`` quand il sert le régime général."""
    departs = []
    for liquidation in sortie["liquidations"]:
        regimes = {pension["regime"]: pension for pension in liquidation["pensions"]["regimes"]}
        if "regime_general" in regimes:
            departs.append("base")
            continue
        servis = {"date": liquidation["ouverture"]["date_effet"]}
        for code in EN_POINTS:
            if code in regimes:
                trouve = re.search(r"coefficient d'anticipation ([0-9.]+)",
                                   regimes[code]["detail"])
                servis[code] = float(trouve.group(1)) if trouve else None
        departs.append(servis)
    return departs


def test_l_ircantec_se_demande_sans_la_base_dix_ans_avant_l_age_normal():
    """Le contractuel parti avant l'âge légal reçoit sa pension de l'Ircantec
    à son départ, dès dix ans avant l'âge normal, au coefficient de son âge
    seul, et celle du régime général à l'âge légal, dans un second départ."""
    import shutil

    from outils_sorties import lancer

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    requetes = [{**REQUETE, **retouche} for retouche, _ in SANS_LA_BASE]
    portage = [_departs_servis(sortie) for sortie in lancer("comparer-liquidation.mjs", requetes)]
    assert portage == [attendu for _, attendu in SANS_LA_BASE]


def test_le_resume_du_depart_est_celui_de_la_base():
    """Partie seule au départ déclaré, l'Ircantec n'ouvre pas le droit : le
    résumé du départ — l'âge et le motif de l'ouverture, que la page oppose au
    départ déclaré — est celui du départ du régime général, qui la suit, et
    non celui d'une pension qui n'a ni âge ni durée à elle."""
    import shutil

    from outils_sorties import lancer

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    requetes = [{**REQUETE, **retouche} for retouche, attendu in SANS_LA_BASE if len(attendu) > 1]
    resumes = [sortie["scenarios"]["actuel"] for sortie in lancer("simuler.mjs", requetes)]
    bases = [sortie["liquidations"][-1]["ouverture"]
             for sortie in lancer("comparer-liquidation.mjs", requetes)]
    assert all(base["age"] is not None for base in bases)
    assert [(resume["age_ouverture_opposable"], resume["motif_ouverture"]) for resume in resumes] \
        == [(base["age"], base["motif"]) for base in bases]


#: Une carrière de contractuel public : l'année de naissance, l'année de l'entrée, un commerce tenu en
#: même temps depuis 2005 ou non, le nombre d'enfants de la mère, les années de chômage non indemnisé,
#: l'année du départ, au 1er janvier, puis les trimestres au taux de 0,625 % et à celui de 0,75 %.
CAS_DE_LA_SURCOTE = {
    # Né en 1950, 162 trimestres requis ; à soixante ans il en a 168, et douze depuis.
    "un_seul_metier": (1950, 1968, False, 0, (), 2013, 12, 0),
    # Le commerce n'y ajoute rien : « supérieur à quatre […] au titre d'une même année civile » (R. 351-5).
    "et_un_commerce": (1950, 1968, True, 0, (), 2013, 12, 0),
    # 164 trimestres : les deux derniers.
    "deux_en_sus": (1950, 1972, False, 0, (), 2013, 2, 0),
    "deux_en_sus_et_un_commerce": (1950, 1972, True, 0, (), 2013, 2, 0),
    # Les seize trimestres de ses deux enfants sont de la durée d'assurance (L. 351-4) : elle a les 162
    # avant soixante ans.
    "deux_enfants": (1950, 1972, False, 2, (), 2013, 12, 0),
    # 168 trimestres, six en sus : quatre de chômage en 2012, deux cotisés en 2011.
    "au_chomage_en_2012": (1950, 1971, False, 0, (2012,), 2013, 2, 0),
    # Son commerce cotise en 2012 : les six.
    "au_chomage_et_un_commerce": (1950, 1971, True, 0, (2012,), 2013, 6, 0),
    # Né en 1945, 160 requis, il quitte son emploi à soixante-cinq ans, l'âge du taux plein, et garde son
    # commerce : 156 trimestres alors, rien au 2°, et huit trimestres écoulés depuis au 1°.
    "commerce_apres_soixante_cinq_ans": (1945, 1971, True, 0, (), 2012, 0, 8),
    # Avec seize trimestres d'enfants, elle en a 172 à soixante-cinq ans : douze en sus.
    "deux_enfants_et_un_commerce_apres_soixante_cinq_ans": (1945, 1971, True, 2, (), 2012, 12, 8),
}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


@pytest.mark.parametrize("cle", CAS_DE_LA_SURCOTE)
def test_la_surcote_compte_les_trimestres_cotises_apres_l_age_et_la_duree(simulateur, cle):
    """« La durée d'assurance ayant donné lieu à cotisations à la charge de l'assuré accomplie après
    l'âge prévu à l'article L. 161-17-2 […] et la limite prévue à l'article L. 351-1 du même code et avant
    l'âge prévu au 1° de l'article L. 351-8 […] donne lieu à une majoration du total des points égale à
    0,625 % par trimestre accompli » (arrêté du 30 décembre 1970, article 16, IV, 2°)."""
    naissance, entree, commerce, enfants, chomage, depart, cotises, ecoules = CAS_DE_LA_SURCOTE[cle]
    metiers = [("contractuel_public", (entree, 1))]
    if commerce:
        metiers.append(("commercant", (2005, 1)))
    _verifier_la_surcote(simulateur, (naissance, 1), metiers, (depart, 1),
                         {an: "chomage_non_indemnise" for an in chomage}, cotises, ecoules, enfants)


#: Au mois près : le mois de naissance, les métiers et leur début, le mois du départ, les années de chômage,
#: puis les trimestres au taux de 0,625 % et à celui de 0,75 %.
CAS_AU_MOIS_PRES = {
    # Le 1er juillet 2012, il a tout juste les 162 trimestres requis. L'exploitant agricole valide d'avance les
    # quatre de l'année où il cesse ; les deux derniers ne sont pas encore faits.
    "exploitant_agricole": (
        (1950, 1), [("contractuel_public", (1972, 1)), ("exploitant_agricole", (2005, 1))], (2012, 7), {}, 0, 0),
    "exploitant_agricole_entre_un_an_plus_tot": (
        (1950, 1), [("contractuel_public", (1971, 1)), ("exploitant_agricole", (2005, 1))], (2012, 7), {}, 4, 0),
    # Dix trimestres depuis ses soixante ans : son indemnisation s'arrête en juillet 2010, son commerce non.
    "chomage_indemnise_et_un_commerce": (
        (1950, 7), [("contractuel_public", (1968, 1)), ("commercant", (2005, 1))], (2013, 1),
        {2010: "chomage_indemnise"}, 10, 0),
    # À soixante-cinq ans, en août, 164 trimestres et sept mois de chômage pour 161 requis : les trois derniers
    # de 2013 seulement, et un trimestre écoulé depuis.
    "chomage_l_annee_des_soixante_cinq_ans": (
        (1949, 8), [("contractuel_public", (1973, 1))], (2015, 1), {2014: "chomage_non_indemnise"}, 3, 1),
    # Six mois cotisés après ses soixante-deux ans, en juin 2023 : « un trimestre équivaut à une période de 90
    # jours » (IV, 3°, depuis le 14 septembre 2023), quel que soit le mois du départ.
    "six_mois_apres_l_age_legal": (
        (1961, 6), [("contractuel_public", (1979, 1))], (2023, 12), {}, 2, 0),
    # En mars, 164 trimestres et deux mois de chômage pour 162 requis : les deux derniers de 2014.
    "chomage_et_depart_en_juillet": (
        (1950, 3), [("contractuel_public", (1974, 1))], (2015, 7), {2015: "chomage_non_indemnise"}, 2, 1),
}


@pytest.mark.parametrize("cle", CAS_AU_MOIS_PRES)
def test_la_surcote_ne_compte_que_les_trimestres_deja_faits(simulateur, cle):
    """La durée « accomplie » avant l'âge du taux plein ou le départ : ni les trimestres que l'exploitant
    agricole valide d'avance, ni un trimestre entamé compté deux fois, et tous ceux du second métier."""
    _verifier_la_surcote(simulateur, *CAS_AU_MOIS_PRES[cle])


def _verifier_la_surcote(simulateur, naissance, metiers, depart, chomage, cotises, ecoules, enfants=0) -> None:
    """Le coefficient servi à qui est né le premier jour de ce mois ; le commerce s'ajoute au métier."""
    def age(mois) -> float:
        return mois[0] - naissance[0] + (mois[1] - naissance[1]) / 12

    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance[0], mois_naissance=naissance[1], jour_naissance=1,
        sexe="F" if enfants else "H", nombre_enfants=enfants, age_liquidation=age(depart),
        macro=simulateur.macro, interruptions=chomage or None,
        metiers=[Metier(affiliation=statut, age_debut=age(debut), cumul=statut == "commercant")
                 for statut, debut in metiers])
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "ircantec")
    trouve = re.search(r"coefficient de majoration ([0-9.]+)", pension.detail)
    assert float(trouve.group(1) if trouve else 1.0) == pytest.approx(
        1.0 + 0.00625 * cotises + 0.0075 * ecoules, abs=5e-5 + 1e-9)
