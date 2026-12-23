"""Du résultat du simulateur aux fiches des régimes, et retour.

Lot 8 de l'évaluation du dossier GPT (action 196, 23 décembre 2026) : le
statut est dans le simulateur, les régimes ont leur page, et les fiches relient
les deux. Le résultat nomme le RÉGIME, sa caisse à côté ; un ancien régime mène
à la fiche de celui qui l'a repris, et se range sous sa ligne.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

from retraite_notionnelle.donnees.caisses_du_site import bulles
from retraite_notionnelle.donnees.regimes import fichiers_de_regimes
from retraite_notionnelle.web.site import disponible, rendre

DONNEES = Path(__file__).resolve().parents[1] / "data"
sans_node = pytest.mark.skipif(not disponible(), reason="node absent")

#: Les premiers mots d'un nom d'ORGANISME : ce que le lecteur lisait à la
#: place de son régime dans 23 des 88 lignes que le simulateur calcule.
ORGANISME = re.compile(
    r"^(L'|La |Les )?(Association|Caisses?|Institution|Union|Organisation|"
    r"Établissement|Fonds|Assurance retraite|MSA)\b")

#: Salariée du privé née en 1975, embauchée en 1995 : l'Arrco, sa tranche 2
#: quand le salaire l'atteint, puis l'Agirc-Arrco depuis 2019.
SALARIEE = {"naissance": "1975", "sexe": "F", "debut": "20", "liquidation": "64",
            "statut": "salarie_prive_non_cadre", "unite_revenu": "moyen", "salaire": "2"}


def _fiches() -> dict[str, dict]:
    return {fiche["code"]: fiche for _, fiche in fichiers_de_regimes(DONNEES)}


def _texte(corps: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", corps)))


def _tableau(corps: str, titre: str) -> str:
    debut = corps.index(titre)
    return corps[debut:corps.index("</table>", debut)]


def test_chaque_regime_porte_le_nom_du_regime_et_non_de_sa_caisse():
    fautes = {code: fiche["nom"] for code, fiche in _fiches().items()
              if ("liquidation" in fiche or "caisse" in fiche) and ORGANISME.match(fiche["nom"])}
    assert not fautes
    titres = {ident: b["nom"] for ident, b in bulles(DONNEES).items()
              if ORGANISME.match(b["nom"])}
    assert not titres


def test_une_fiche_sans_titre_a_elle_prend_le_nom_de_son_regime():
    fiches = _fiches()
    assert "nom" not in fiches["ratp"]["caisse"]
    assert bulles(DONNEES)["ratp"]["nom"] == fiches["ratp"]["nom"]


@sans_node
def test_le_resultat_mene_a_la_fiche_de_chaque_regime():
    tableau = _tableau(rendre("/simuler", SALARIEE)[1], "de quoi votre pension actuelle est faite")
    liens = re.findall(r'<a href="([^"]*#caisse-(\w+)[^"]*)"', tableau)
    assert {ident for _, ident in liens} == {"cnav", "agirc_arrco"}
    assert all("regimes/" in adresse for adresse, _ in liens)
    _, regimes = rendre("/regimes")
    assert all(f'id="caisse-{ident}"' in regimes for _, ident in liens)


@sans_node
def test_une_seule_ligne_pour_la_complementaire_et_ses_anciens_regimes_derriere_un_clic():
    tableau = _tableau(rendre("/simuler", SALARIEE)[1], "de quoi votre pension actuelle est faite")
    anciens = re.search(r'<details class="anciens">.*?</details>', tableau, re.S)
    assert anciens
    dedans, dehors = _texte(anciens.group(0)), _texte(tableau.replace(anciens.group(0), ""))
    assert "Retraite complémentaire des salariés (Arrco)" in dedans
    assert "(Arrco)" not in dehors and "tranche 2" not in dehors
    assert dehors.count("Agirc-Arrco") == 1
    # La ligne est la somme des siennes, au centime.
    euros = r"(\d[\d   ]*,\d\d) €"
    nombre = lambda t: float(re.sub(r"[   ]", "", t).replace(",", "."))  # noqa: E731
    ligne = dehors[dehors.index("Agirc-Arrco"):]
    parts = [nombre(m) for m in re.findall(r": " + euros, dedans)]
    assert len(parts) == 3
    assert nombre(re.search(euros, ligne).group(1)) == pytest.approx(sum(parts), abs=0.001)


@sans_node
def test_un_ancien_regime_seul_garde_son_nom_et_dit_qui_l_a_repris():
    """Parti en 2005, un non-cadre ne touchait que l'Arrco : la ligne le dit, et
    mène à la fiche de l'Agirc-Arrco."""
    corps = rendre("/simuler", {**SALARIEE, "naissance": "1945", "debut": "20",
                                "liquidation": "60", "salaire": "0.8"})[1]
    tableau = _tableau(corps, "de quoi votre pension actuelle est faite")
    ligne = re.search(r'<a href="[^"]*#caisse-agirc_arrco[^"]*">([^<]+)</a>(.*?)</small>',
                      tableau, re.S)
    assert ligne and ligne.group(1) == "Retraite complémentaire des salariés (Arrco)"
    assert "repris par : Agirc-Arrco" in _texte(ligne.group(2))


@sans_node
def test_les_quatre_systemes_groupent_aussi_la_complementaire():
    corps = rendre("/simuler", SALARIEE)[1]
    debut = corps.index("Les quatre systèmes, régime par régime")
    tableau = corps[debut:corps.index("</table>", debut)]
    assert "(Arrco)" not in _texte(tableau)
    detail = corps[corps.index("</table>", debut) + 8:]
    detail = detail[:detail.index("</table>")]
    assert '<details class="anciens">' in detail
    assert "Retraite complémentaire des salariés (Arrco)" in _texte(detail)


@sans_node
def test_tout_regime_calcule_mene_a_une_fiche():
    """Les régimes sans fiche ont tous un repreneur qui en a une, au bout de
    leur chaîne : la Cancava par le RSI, l'UNIRS par l'Arrco."""
    fiches = _fiches()
    avec = {b["regime"] for b in bulles(DONNEES).values()}
    for code, fiche in fiches.items():
        if "liquidation" not in fiche:
            continue
        courant = code
        while courant not in avec:
            courant = fiches[courant].get("integre_dans")
            assert courant, f"{code} ne mène à aucune fiche"
