"""La pension moyenne que chaque caisse verse, toutes les années que la DREES publie.

Demandée par le propriétaire le 26 décembre 2026 (action 193) : « il faudrait
les chiffres pour toutes les années ». ``pensions_moyennes.csv`` les tire de
l'enquête annuelle auprès des caisses, colonne ``m1`` ; ``ipc_decembre.csv``
porte l'indice des prix du même jour, le 31 décembre, qui les met en euros
d'une seule année.

Les valeurs attendues viennent d'une AUTRE publication, le panorama « Les
retraités et les retraites » de 2026 : le classeur de sa fiche 5 donne la
pension de 2024 régime par régime et son évolution, prix déduits, depuis trois
années ; et celle de tous les régimes réunis, chaque année depuis 2004.

La page « Les régimes de retraite » les montre fiche par fiche, avec toutes
leurs années : ce qu'elle en écrit se lit ici aussi.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

from retraite_notionnelle.donnees.caisses_du_site import lire
from retraite_notionnelle.web.site import disponible, rendre
from test_chiffres_observes import _net
from test_page_caisses import _fiche

DONNEES = Path(__file__).resolve().parents[1] / "data"
REFERENCE = DONNEES / "reference"

#: Fiche 5 du panorama de 2026, feuille « F05_Tableau 2 compl » : la pension
#: brute de droit direct, hors majoration pour trois enfants, fin 2024 ; puis
#: son évolution en euros constants, en pour cent, depuis fin 2023, fin 2020 et
#: fin 2014 (« indice des prix à la consommation (y compris tabac), en
#: glissement annuel au 31 décembre »). ``None``, la DREES n'en donne pas.
FICHE_5 = {
    "cnav": (777, 4.4, 1.2, 2.8),
    "agirc_arrco": (542, 1.1, 0.2, -2.9),
    "msa_salaries": (301, 9.1, 18.1, 31.9),
    "fonction_publique_etat_civile": (2342, 4.0, -1.2, -3.4),
    "fonction_publique_etat_militaire": (1907, 3.8, -1.9, -5.3),
    "cnracl": (1470, 3.6, -2.3, -4.4),
    "erafp": (37, 7.0, 5.7, 4.6),
    "fspoeie": (2161, 4.7, 1.3, 2.9),
    "ircantec": (149, 5.0, 2.9, 12.6),
    "msa_exploitants": (438, 4.1, 1.6, -0.3),
    "msa_exploitants_complementaire": (137, 2.2, 41.5, 71.6),
    "rci_complementaire": (148, 2.1, -3.9, -6.6),
    "cnieg": (3154, 1.5, 2.4, 5.2),
    "sncf": (2410, 4.4, 0.9, 1.9),
    "ratp": (2824, 4.6, 0.9, 4.4),
    "crpcen": (1036, 3.4, -4.7, -9.0),
    "banque_de_france": (2891, 3.9, -1.5, None),
    "enim": (965, 3.4, -4.2, None),
    "canssm": (610, 4.1, -5.2, None),
    "tous_regimes": (1647, 3.9, 1.1, 3.7),
}

#: Deux caisses dont la série n'a pas 2014 sur le même champ : la Cnav y
#: comptait sans les indépendants, l'Agirc et l'Arrco étaient deux.
SANS_2014 = ("cnav", "agirc_arrco")

#: Même classeur, feuille « F05_Tableau 1 compl_bis », première colonne : tous
#: régimes, de fin 2004 à fin 2024.
TOUS_REGIMES = (1029, 1062, 1100, 1135, 1174, 1194, 1216, 1256, 1282, 1306, 1322, 1334, 1345,
                1372, 1379, 1393, 1426, 1440, 1522, 1564, 1647)


def _lignes(nom: str) -> list[dict]:
    with (REFERENCE / nom).open(encoding="utf-8") as flux:
        return list(csv.DictReader(l for l in flux if not l.startswith("#")))


@pytest.fixture(scope="module")
def pensions() -> dict[str, dict[int, float]]:
    lues: dict[str, dict[int, float]] = {}
    for ligne in _lignes("regimes/pensions_moyennes.csv"):
        lues.setdefault(ligne["caisse"], {})[int(ligne["annee"])] = float(ligne["pension"])
    return lues


@pytest.fixture(scope="module")
def prix() -> dict[int, float]:
    return {int(l["annee"]): float(l["indice"]) for l in _lignes("macro/ipc_decembre.csv")}


def test_chaque_caisse_sert_en_2024_ce_que_publie_le_panorama(pensions):
    for caisse, (publiee, *_) in FICHE_5.items():
        assert pensions[caisse][2024] == pytest.approx(publiee, abs=0.51), caisse


@pytest.mark.parametrize("rang, depuis", [(1, 2023), (2, 2020), (3, 2014)])
def test_prix_deduits_chaque_caisse_evolue_comme_le_panorama_le_publie(
        pensions, prix, rang, depuis):
    """À un dixième de point, l'arrondi du tableau ; la RAFP, à deux : sa
    pension, 37 euros, n'est publiée qu'au dixième."""
    for caisse, valeurs in FICHE_5.items():
        publiee = valeurs[rang]
        if publiee is None or (depuis == 2014 and caisse in SANS_2014):
            continue
        serie = pensions[caisse]
        evolution = 100 * (serie[2024] / serie[depuis] / (prix[2024] / prix[depuis]) - 1)
        assert evolution == pytest.approx(publiee, abs=0.2 if caisse == "erafp" else 0.1), caisse


def test_tous_regimes_la_serie_est_celle_du_panorama_depuis_2004(pensions):
    assert sorted(pensions["tous_regimes"]) == list(range(2004, 2025))
    for annee, publiee in enumerate(TOUS_REGIMES, 2004):
        assert pensions["tous_regimes"][annee] == pytest.approx(publiee, abs=0.51), annee


def test_la_cnav_ne_compte_pas_les_memes_retraites_avant_2019(pensions):
    """Le panorama, sur un même champ, ne trouve que 2,8 % de hausse en dix ans
    à la Cnav, prix déduits ; la série en ferait 8,5 : son code de 2018 n'a pas
    encore les indépendants, celui de 2019 les a. Le site ne les relie pas."""
    cnav = pensions["cnav"]
    assert (cnav[2004], cnav[2018], cnav[2019]) == pytest.approx((478.2, 622.3, 660.3), abs=0.06)
    assert cnav[2019] / cnav[2018] > 1.05 > cnav[2018] / cnav[2017]


def test_mayotte_a_ses_six_annees(pensions):
    """Feuille « A-Cadrage » de l'EACR, version du 26 mai 2026, code 0019 :
    toutes les pensions de la caisse, réversion comprise."""
    assert pensions["cssm_mayotte"] == {
        2019: 272.6, 2020: 267.3, 2021: 262.9, 2022: 270.0, 2023: 334.0, 2024: 340.5}


# -- Sur les fiches de la page « Les régimes de retraite » ------------------------

#: La fiche de chaque caisse que publie la DREES, et son nom dans ``FICHE_5``.
FICHES = {
    "cnav": "cnav", "agirc_arrco": "agirc_arrco", "msa_salaries": "msa_salaries",
    "cnracl": "cnracl", "rafp": "erafp", "fspoeie": "fspoeie", "ircantec": "ircantec",
    "msa_exploitants": "msa_exploitants", "msa_rco": "msa_exploitants_complementaire",
    "rci": "rci_complementaire", "cnieg": "cnieg", "sncf": "sncf", "ratp": "ratp",
    "crpcen": "crpcen", "banque_de_france": "banque_de_france", "enim": "enim", "mines": "canssm",
}
#: Les autres : l'État, aux deux séries, et quatre que le panorama n'a pas.
AUTRES_FICHES = ("fpe", "cnbf", "cnbf_complementaire", "cavimac", "cssm_mayotte")


@pytest.fixture(scope="module")
def caisses() -> dict:
    return lire(DONNEES)


@pytest.fixture(scope="module")
def corps() -> str:
    return rendre("/regimes")[1]


def _question(corps: str, ident: str) -> str:
    """Ce que la fiche d'une caisse répond à « Quelle pension elle verse »."""
    texte = _net(_fiche(corps, ident))
    return texte[texte.index("Quelle pension elle verse"):texte.index("Combien elle encaisse")]


def _evolution(serie: dict, annees: list[int], depuis: int) -> float:
    constants = serie["constants"]
    return 100 * (constants[-1] / constants[annees.index(depuis)] - 1)


def test_chaque_fiche_que_suit_la_drees_porte_sa_pension_et_elles_seules(caisses):
    portees = {ident for ident, c in caisses.items() if c.get("pension_moyenne")}
    assert portees == {*FICHES, *AUTRES_FICHES}
    for ident, caisse in FICHES.items():
        p = caisses[ident]["pension_moyenne"]
        assert p["annees"][-1] == p["euros_de"] == 2024, ident
        assert p["series"][-1]["courants"][-1] == pytest.approx(FICHE_5[caisse][0], abs=0.51), ident
        # Les euros de 2024 sont, en 2024, ceux de l'année.
        assert p["series"][-1]["constants"][-1] == p["series"][-1]["courants"][-1], ident


def test_les_euros_constants_d_une_fiche_redonnent_l_evolution_publiee(caisses):
    """Depuis 2014, 2020 et 2023, au dixième de point ; la SNCF de 2004, à la
    main : 1 510 € × 119,95 / 87,00, les prix de décembre, font 2 082 €."""
    for ident, caisse in FICHES.items():
        p = caisses[ident]["pension_moyenne"]
        for rang, depuis in ((1, 2023), (2, 2020), (3, 2014)):
            publiee = FICHE_5[caisse][rang]
            if publiee is None or (depuis == 2014 and caisse in SANS_2014):
                continue
            assert _evolution(p["series"][-1], p["annees"], depuis) == pytest.approx(
                publiee, abs=0.3 if ident == "rafp" else 0.15), (ident, depuis)
    sncf = caisses["sncf"]["pension_moyenne"]
    assert sncf["annees"] == list(range(2004, 2025))
    assert sncf["series"][0]["courants"][0] == 1510.0
    assert sncf["series"][0]["constants"][0] == pytest.approx(2081.9, abs=0.05)


def test_l_etat_montre_ses_civils_et_ses_militaires_a_part(caisses):
    """Aucune des deux publications n'en fait une moyenne : une carrière de
    militaire est plus courte, et sa pension commence plus tôt."""
    p = caisses["fpe"]["pension_moyenne"]
    assert p["annees"] == list(range(2010, 2025))
    assert [s["qui"] for s in p["series"]] == ["civils", "militaires"]
    for serie, caisse in zip(p["series"], ("fonction_publique_etat_civile",
                                           "fonction_publique_etat_militaire")):
        assert serie["courants"][-1] == pytest.approx(FICHE_5[caisse][0], abs=0.51)
        assert _evolution(serie, p["annees"], 2014) == pytest.approx(FICHE_5[caisse][3], abs=0.15)


def test_la_cnav_a_deux_series_que_rien_ne_relie(caisses):
    p = caisses["cnav"]["pension_moyenne"]
    avant, depuis = p["series"]
    assert (avant["qui"], depuis["qui"]) == ("salaries", "avec_independants")
    rupture = p["annees"].index(2019)
    for mesure in ("courants", "constants"):
        assert None not in avant[mesure][:rupture] and None not in depuis[mesure][rupture:]
        assert set(avant[mesure][rupture:]) == set(depuis[mesure][:rupture]) == {None}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_fiche_dit_sa_pension_moyenne_et_son_histoire(corps):
    """Le montant de 2024 au panorama, celui de la première année à l'enquête."""
    for ident, depart, premiere, derniere in (
            ("sncf", 2004, "1 510 €, soit 2 082 € en euros de 2024", "2 410 €"),
            ("cnracl", 2011, "1 232 €, soit 1 511 € en euros de 2024", "1 470 €"),
            ("agirc_arrco", 2018, "470 €, soit 545 € en euros de 2024", "542 €")):
        texte = _question(corps, ident)
        assert f"{derniere} bruts par mois en moyenne fin 2024" in texte, ident
        assert f"Fin {depart}, c'était {premiere}" in texte, ident
        assert f"Pension moyenne, de {depart} à 2024" in texte, ident
        # Ce n'est pas ce que touche un retraité : 1 647 €, tous régimes réunis.
        assert "ce seul régime" in texte and "1 647 €" in texte, ident
        assert "DREES" in texte and "brut" in texte and "sans réversion" in texte, ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_une_fiche_dit_ce_qui_change_dans_sa_serie(corps):
    etat = _question(corps, "fpe")
    assert "Fonctionnaires civils : 2 342 € bruts par mois en moyenne fin 2024" in etat
    assert "Militaires : 1 907 € bruts par mois en moyenne fin 2024" in etat
    cnav = _question(corps, "cnav")
    assert "777 € bruts par mois en moyenne fin 2024" in cnav
    assert "622 € bruts par mois en moyenne fin 2018, soit 721 € en euros de 2024" in cnav
    assert "artisans et les commerçants" in cnav and "ne se suivent pas" in cnav
    # Article L. 732-63 du code rural : 75 % du Smic net agricole jusqu'en
    # octobre 2021, 85 % ensuite (complement_differentiel_rco.csv).
    assert "de 75 à 85 % du Smic" in _question(corps, "msa_rco")
    assert "rentes seules" in _question(corps, "rafp")
    mayotte = _question(corps, "cssm_mayotte")
    assert "réversion comprise" in mayotte and "sans réversion" not in mayotte


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_une_fiche_sans_pension_publiee_le_dit(caisses, corps):
    for ident, c in caisses.items():
        texte = _question(corps, ident)
        assert ("pas encore relevée" in texte) == (not c.get("pension_moyenne")), ident
        assert not re.search(r"(?<![\d ])0 €", texte), ident
