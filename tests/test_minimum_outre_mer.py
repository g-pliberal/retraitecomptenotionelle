"""Le minimum vieillesse hors de la métropole et des départements d'outre-mer.

L'allocation de solidarité aux personnes âgées n'est servie qu'à qui réside « sur
le territoire métropolitain ou dans une collectivité mentionnée à l'article
L. 751-1 » (L. 815-1) : la Nouvelle-Calédonie, la Polynésie française et Mayotte
servent la leur, Saint-Pierre-et-Miquelon d'autres montants ; celle de
Wallis-et-Futuna n'est pas calculée, faute du texte qui en fixe le montant. Fiches ``complement_retraite_de_solidarite_nouvelle_caledonie``,
``allocation_complementaire_de_retraite_polynesie``,
``allocation_speciale_personnes_agees_mayotte`` et ``aspa_saint_pierre_et_miquelon``.

La garantie vieillesse de la proposition ne se sert pas non plus en
Nouvelle-Calédonie, en Polynésie française ni à Wallis-et-Futuna : l'aide de chaque
territoire y reste due (décision 160 du programme, 1er janvier 2027).

Les essais du calcul sont écrits sur le portage, dans
``tests/js/minimum-outre-mer.test.js`` et ``tests/js/garantie-territoires.test.js``,
leurs montants tirés des textes et des caisses ; ce fichier les joue seuls dans la
suite rapide, et tient ce que la saisie en fait : où l'on réside, et ce que la page
en dit.
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from outils_pont import Saisies
from retraite_notionnelle.web.site import disponible, rendre

RACINE = Path(__file__).resolve().parents[1]

#: Une femme née en janvier 1959, qui travaille de 35 à 67 ans à un cinquième du
#: salaire moyen.
PETITE_CARRIERE = {"naissance": "1959-01-01", "sexe": "F", "debut": "1994-01",
                   "liquidation": "2026-01", "unite_revenu": "moyen", "salaire": "0.2"}


@pytest.mark.parametrize("essais", ["minimum-outre-mer", "garantie-territoires"])
def test_les_minimums_des_collectivites_suivent_leurs_textes(essais):
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", f"tests/js/{essais}.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]


@pytest.fixture(scope="module")
def minimum():
    """Le minimum vieillesse d'une saisie : son nom et son montant, au départ."""
    saisies = Saisies()

    def lire(**champs) -> tuple[str, float] | None:
        actuel = saisies.simuler({**PETITE_CARRIERE, **champs}).actuel
        return next(((a.libelle, a.montant) for a in actuel.avantages_appliques
                     if a.code == "minimum_vieillesse"), None)
    return lire


@pytest.mark.parametrize("champs, debut_du_nom", [
    ({"statut": "salarie_nouvelle_caledonie"}, "Complément de retraite de solidarité"),
    ({"statut": "salarie_polynesie"}, "Allocation complémentaire de retraite"),
    # À Mayotte, trente-deux années ouvrent un minimum de pension qui dépasse l'allocation.
    ({"statut": "salarie_mayotte", "interruptions": "2002:2025:sans_activite"},
     "Allocation spéciale pour les personnes âgées"),
    ({"statut": "salarie_saint_pierre_et_miquelon"}, "Minimum vieillesse (ASPA de Saint-Pierre"),
])
def test_la_saisie_mene_au_minimum_de_la_collectivite(minimum, champs, debut_du_nom):
    """Qui y finit sa carrière est présumé y rester : il a son minimum, et l'ASPA dès
    qu'il dit être parti en métropole."""
    nom, montant = minimum(**champs)
    assert nom.startswith(debut_du_nom) and montant > 0
    nom, en_metropole = minimum(**champs, residence="metropole")
    assert nom == "Minimum vieillesse (ASPA)" and en_metropole > 0
    assert minimum(**champs, residence="MA") is None


def test_wallis_et_futuna_et_le_fonctionnaire_caledonien_n_en_ont_aucun(minimum):
    """Le montant de l'aide de Wallis-et-Futuna n'est pas trouvé ; à Nouméa, le complément
    demande cinq années d'affiliation à la CAFAT, que le fonctionnaire n'a pas."""
    assert minimum(statut="salarie_wallis_et_futuna") is None
    assert minimum(statut="fonctionnaire_pacifique") is None


def test_la_pension_de_la_cafat_prise_avant_2007_porte_son_minimum():
    """Vingt-deux années au départ de janvier 2005 : 50 550 F CFP par mois aux prix de 2006,
    sans complément de solidarité ni allocation."""
    actuel = Saisies().simuler({
        "naissance": "1945-01-01", "sexe": "F", "debut": "1983-01", "liquidation": "2005-01",
        "unite_revenu": "moyen", "salaire": "0.2", "statut": "salarie_nouvelle_caledonie"}).actuel
    avantages = {avantage.code: avantage for avantage in actuel.avantages_appliques}
    assert avantages["minimum_de_pension_cafat"].libelle == "Minimum de pension de la CAFAT"
    assert "minimum_vieillesse" not in avantages
    cafat = next(p for p in actuel.pensions_par_regime if p.regime == "cafat_nouvelle_caledonie")
    assert cafat.montant == pytest.approx(50550 * 12 * 0.00838, rel=0.03)
    assert "porté au minimum de la CAFAT" in cafat.detail
    assert "pour 22 années de salariat" in cafat.detail


def _texte(page: str, **champs) -> str:
    """Ce qu'une page du site donne à lire, sans ses balises."""
    corps = rendre(page, champs)[1]
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", corps)))


@pytest.mark.skipif(not disponible(), reason="node absent : le site ne se lit pas sans lui")
@pytest.mark.parametrize("champs, attendus", [
    ({"statut": "salarie_nouvelle_caledonie"},
     ("Votre carrière finit en Nouvelle-Calédonie : le calcul suppose que vous y restez",
      "le complément de retraite de solidarité de la CAFAT")),
    ({"statut": "salarie_prive_non_cadre", "residence": "PF"},
     ("Vous déclarez résider en Polynésie française, où votre carrière ne finit pas",
      "se comptent depuis votre départ",
      "à qui a une pension de la Caisse de prévoyance sociale")),
    ({"statut": "salarie_nouvelle_caledonie", "residence": "NC", "mois_en_france": "6"},
     ("Vous déclarez résider en Nouvelle-Calédonie. ",
      "La garantie vieillesse de la proposition ne s'y sert pas non plus : la même aide y reste "
      "due, comptée sur la pension que la proposition verse. Le net")),
    ({"statut": "salarie_wallis_et_futuna"},
     ("Votre carrière finit à Wallis-et-Futuna",
      "Le territoire verse à sa place, dès 60 ans et sous condition de ressources, une aide "
      "aux personnes âgées. Le calcul ne la compte pas : nous n'avons pas trouvé le texte qui "
      "en fixe le montant.",
      "La garantie vieillesse de la proposition ne s'y sert pas non plus. Le net")),
    ({"statut": "salarie_mayotte", "mois_en_france": "6"},
     ("La garantie vieillesse de la proposition est comptée comme en métropole. Vous déclarez "
      "passer 6 mois par an en France : l'allocation de Mayotte, depuis 2026, et la garantie "
      "vieillesse en demandent plus de neuf.",)),
])
def test_la_page_dit_quel_minimum_est_servi_la_ou_l_on_reside(champs, attendus):
    texte = _texte("/simuler", **PETITE_CARRIERE, **champs)
    assert "Le minimum vieillesse dépend de là où vous résidez." in texte
    for attendu in attendus:
        assert attendu in texte
    # Ce que le calcul ne sert pas, la page ne le nomme pas parmi les montants.
    assert "Minimum vieillesse (ASPA)" not in texte
    assert "Allocataire de l'ASPA" not in texte
    # Le minimum d'une collectivité n'est pas refusé à qui vit peu en France, et aucun
    # prélèvement local n'est retiré.
    assert "Le minimum vieillesse ne se sert qu'en France." not in texte
    assert "prélèvements de la collectivité" in texte


#: La même carrière, partie en 2021 : la page montre aussi la pension d'aujourd'hui.
PARTIE_EN_2021 = {**PETITE_CARRIERE, "naissance": "1959-01-01", "liquidation": "2021-01"}


@pytest.mark.skipif(not disponible(), reason="node absent : le site ne se lit pas sans lui")
@pytest.mark.parametrize("depart", [PETITE_CARRIERE, PARTIE_EN_2021], ids=["2026", "2021"])
@pytest.mark.parametrize("statut, lieu, aide", [
    ("salarie_nouvelle_caledonie", "en Nouvelle-Calédonie",
     "Complément de retraite de solidarité (CRS)"),
    ("salarie_polynesie", "en Polynésie française",
     "Allocation complémentaire de retraite (Polynésie française)"),
    ("salarie_wallis_et_futuna", "à Wallis-et-Futuna", None),
])
def test_la_page_ne_sert_pas_la_garantie_dans_ces_territoires(depart, statut, lieu, aide):
    """La proposition n'y paie rien : la page nomme l'aide du territoire, et dit qu'il la paie."""
    texte = _texte("/simuler", **depart, statut=statut)
    assert f"nulle {lieu} : comme l'ASPA qu'elle remplace, elle ne s'y sert pas" in texte
    assert f"Ici, vous résidez {lieu}, qui décide de sa protection sociale" in texte
    assert (f"g′) + {aide}" in texte) is (aide is not None)
    assert ("Ce territoire garde son aide, et la paie" in texte) is (aide is not None)
    # Wallis-et-Futuna a la sienne aussi, que le calcul ne sait pas chiffrer.
    assert ("Ce territoire a son aide, que le calcul ne compte pas" in texte) is (aide is None)
    assert "Aucune aide du territoire" not in texte
    # Rien n'y est dit payé par la garantie.
    assert "l'impôt en finance" not in texte
    assert "la garantie y ajoute" not in texte
    assert "avec sa garantie vieillesse dès 65 ans" not in texte
    assert "La garantie vieillesse de la proposition se calcule sur votre pension" not in texte


@pytest.mark.skipif(not disponible(), reason="node absent : le site ne se lit pas sans lui")
def test_le_programme_dit_ou_la_garantie_ne_se_verse_pas():
    texte = _texte("/programme")
    assert ("Elle ne se verse pas à l'étranger, ni, comme l'ASPA, en Nouvelle-Calédonie, en "
            "Polynésie française et à Wallis-et-Futuna") in texte
    assert "À Saint-Pierre-et-Miquelon, où l'ASPA est plus élevée" in texte


@pytest.mark.skipif(not disponible(), reason="node absent : le site ne se lit pas sans lui")
def test_la_page_ne_parle_pas_des_collectivites_a_qui_vit_en_metropole():
    corps = rendre("/simuler", PETITE_CARRIERE)[1]
    assert "dépend de là où vous résidez" not in corps
    assert "Minimum vieillesse (ASPA)" in corps
    assert "l'impôt en finance" in corps
