"""L'Agirc-Arrco se demande sans la base, dix ans au plus avant l'âge du taux
plein.

Accord national interprofessionnel du 17 novembre 2017, article 84
(KALIARTI000036731926, en vigueur le 1er janvier 2019) : « 1. Le participant
peut bénéficier de sa pension au titre du présent régime sans abattement dès
lors qu'il a atteint l'âge visé au 1° de l'article L. 351-8 du code de la
sécurité sociale. 2. Toutefois, les participants peuvent demander à bénéficier
de leur allocation au plus tôt 10 ans avant cet âge » ; « moins 10 ans 0,43 »,
« moins 9 ans 0,5 ». L'accord du 18 mars 2011, pour les liquidations du
1er juillet 2011 au 31 décembre 2018 : les coefficients « seront appliqués
[...] pour toute liquidation intervenant, au plus tôt, 10 ans avant l'âge »
du 1° de L. 351-8. L'Ircantec le fait déjà (``test_ircantec.py``,
``SANS_LA_BASE``) : le salarié parti avant l'âge légal reçoit sa
complémentaire à son départ, au coefficient de son âge, et le régime général
à son âge légal, dans un second départ. Le RCI, qui n'ouvre ses points qu'à
l'âge de L. 161-17-2 (règlement de 2012, article 11), ne le fait pas.
"""

from __future__ import annotations

import re
import shutil

import pytest

#: Le salarié de la requête, que chaque cas retouche.
REQUETE = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "debut": "22", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "interruptions": "", "liquidation": "57", "naissance": "1966-01-15", "primes": "0",
    "profil": "plat", "projection": "cor_reference", "salaire": "2", "sexe": "H",
    "statut": "salarie_prive_non_cadre", "stock": "prix", "table": "unisexe",
}

#: Les régimes de l'Agirc et de l'Arrco, et du régime unifié.
COMPLEMENTAIRES = {"agirc", "agirc_arrco", "arrco", "arrco_tranche_2"}

CAS = [
    # Né le 15 janvier 1966, parti à cinquante-sept ans en février 2023 : dix
    # ans avant soixante-sept ans, « moins 10 ans 0,43 » ; le régime général
    # attend son âge légal, dans un second départ.
    ({}, [{"date": "2023-02-01", "coefficient": 0.43}, "base"]),
    # Parti à cinquante-huit ans, en février 2024 : « moins 9 ans 0,5 ».
    ({"liquidation": "58"}, [{"date": "2024-02-01", "coefficient": 0.5}, "base"]),
    # Né le 15 janvier 1955, parti à cinquante-sept ans en février 2012 :
    # l'accord du 18 mars 2011, soixante-sept ans pour la génération 1955, la
    # même table, 0,43.
    ({"naissance": "1955-01-15", "liquidation": "57"},
     [{"date": "2012-02-01", "coefficient": 0.43}, "base"]),
    # Née le 15 janvier 1966, mère de trois enfants, partie à soixante et un
    # ans en février 2027 avec la durée du taux plein, que les majorations
    # pour enfants lui donnent, mais sans pension du régime général, que son
    # âge légal n'ouvre pas encore : sans abattement, la pension ne se sert
    # qu'à l'âge du 1° de L. 351-8 ou à celui où l'assurée « a obtenu la
    # pension d'assurance vieillesse du régime général [...] à taux plein »
    # (article 84, 1 et 3) ; avant, le coefficient de son âge, « moins 6 ans
    # 0,71 » (article 84, 2).
    ({"sexe": "F", "enfants": "3", "debut": "19", "liquidation": "61"},
     [{"date": "2027-02-01", "coefficient": 0.71}, "base"]),
    # Avant le plancher, rien ne se demande : un seul départ, que le droit
    # n'ouvre pas. Né le 15 janvier 1966, parti à cinquante-six ans.
    ({"liquidation": "56"}, ["non_ouverte"]),
]


def _departs(sortie: dict) -> list:
    """Chaque départ : ``"base"`` quand il sert le régime général,
    ``"non_ouverte"`` quand le droit ne l'ouvre pas, sinon sa date et le
    coefficient d'anticipation, le même, de chaque complémentaire servie."""
    departs = []
    for liquidation in sortie["liquidations"]:
        if liquidation["ouverture"]["motif"] == "non_ouverte":
            departs.append("non_ouverte")
            continue
        regimes = {pension["regime"]: pension for pension in liquidation["pensions"]["regimes"]}
        if "regime_general" in regimes:
            departs.append("base")
            continue
        assert set(regimes) <= COMPLEMENTAIRES, set(regimes)
        trouves = [re.search(r"coefficient d'anticipation ([0-9.]+)", pension["detail"])
                   for pension in regimes.values()]
        coefficients = {float(trouve.group(1)) if trouve else None for trouve in trouves}
        assert len(coefficients) == 1, coefficients
        departs.append({"date": liquidation["ouverture"]["date_effet"],
                        "coefficient": coefficients.pop()})
    return departs


def _lancer(requetes: list[dict]) -> list[dict]:
    from outils_sorties import lancer

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    return lancer("comparer-liquidation.mjs", requetes)


def test_l_agirc_arrco_se_demande_sans_la_base_dix_ans_avant_le_taux_plein():
    requetes = [{**REQUETE, **retouche} for retouche, _ in CAS]
    assert [_departs(sortie) for sortie in _lancer(requetes)] == [attendu for _, attendu in CAS]


def test_le_rci_ne_s_ouvre_pas_avant_l_age_legal():
    """L'artisan parti à cinquante-sept ans n'a ni sa base ni le RCI : un seul
    départ, que le droit n'ouvre pas (règlement de 2012, article 11 : « la
    condition d'âge fixé à l'article L. 161-17-2 »)."""
    sortie, = _lancer([{**REQUETE, "statut": "artisan"}])
    assert _departs(sortie) == ["non_ouverte"]


def test_l_arrco_partie_avec_une_autre_base_garde_le_coefficient_de_l_age():
    """Née le 15 janvier 1964, salariée de 1981 puis à l'hôpital, en
    catégorie active, de 1995, partie en août 2023 : sa CNRACL s'ouvre, et son
    Arrco part avec elle, à cinquante-neuf ans et sept mois. Mais l'Arrco n'est
    servie sans abattement qu'« à l'âge auquel il a obtenu la pension
    d'assurance vieillesse du régime général ou du régime des assurances
    sociales agricoles à taux plein » (article 84, 3), et la table des
    trimestres manquants est « subordonnée à la liquidation de la pension
    d'assurance vieillesse par les régimes de base visés au paragraphe 3 de
    l'article 84 » (article 85, 3) : son régime général attend son âge légal.
    L'âge seul, sept ans et deux trimestres avant soixante-sept ans : « moins
    7 ans 2 trimestres 0,605 » (article 84, 2)."""
    requete = {**REQUETE, "sexe": "F", "naissance": "1964-01-15", "debut": "1981-11",
               "liquidation": "2023-08", "salaire": "1", "unite_revenu": "moyen",
               "metier2_statut": "fonctionnaire_territorial_hospitalier_actif",
               "metier2_debut": "1995-01"}
    sortie, = _lancer([requete])
    premier = sortie["liquidations"][0]
    assert premier["ouverture"]["date_effet"] == "2023-08-01"
    arrco = next(p for p in premier["pensions"]["regimes"] if p["regime"] == "arrco")
    assert "coefficient d'anticipation 0.6050" in arrco["detail"], arrco["detail"]
