"""Le dernier chiffre observé, avec son année, en tête de chaque fiche.

Décisions 1 et 2 de la note 0010 (22 décembre 2026) : les cotisants viennent
des Comptes de la Sécurité sociale, les retraités de droit direct de l'enquête
de la DREES, le rapport de la caisse à défaut ; le COR ne dessine plus que la
courbe de l'avenir. Les valeurs attendues sont celles des sources, à la page
qu'en donnent les en-têtes des tableaux d'effectifs.
"""

from __future__ import annotations

import csv
import datetime
import html
import re
import warnings
from pathlib import Path

import pytest

from retraite_notionnelle.donnees.caisses_du_site import bulles, caisses_de_la_page, lire
from retraite_notionnelle.web.site import disponible, rendre

DONNEES = Path(__file__).resolve().parents[1] / "data"
CAISSES = [c for c in caisses_de_la_page(DONNEES) if c.suivi == "cor"]
REGIMES = DONNEES / "reference" / "regimes"

#: fiche : (année, cotisants, retraités de droit direct, réversion seule,
#: cotisants par retraité), au tableau de l'évaluation, onglet « Les chiffres ».
OBSERVES = {
    "cnav": (2025, 21_901_057, 14_894_844, 672_606, 1.47),
    "agirc_arrco": (2024, 20_059_735, 12_795_748, 1_102_392, 1.57),
    # Civils et militaires de la DREES (1 641 380 + 376 810), moins les 24 411
    # personnes que le COR trouve dans les deux.
    "fpe": (2024, 1_968_835, 1_993_779, 343_502, 0.99),
    "cnracl": (2024, 2_151_694, 1_393_246, 147_201, 1.54),
    # Comptes d'octobre 2025, chapitre 6, p. 241 et 245.
    "ircantec": (2024, 3_245_400, 2_108_941, 209_104, 1.54),
    "rci": (2024, 2_988_540, 1_202_469, None, 2.49),
    "cnavpl": (2025, 867_642, 487_086, 56_061, 1.78),
    "cnbf": (2025, 79_638, 17_599, 4_069, 4.53),
    "msa_exploitants": (2024, 420_847, 1_023_064, 89_232, 0.41),
    "msa_salaries": (2024, 766_966, 1_678_770, 506_141, 0.46),
    "sncf": (2024, 108_877, 157_708, 63_707, 0.69),
    "ratp": (2024, 39_334, 35_429, 8_780, 1.11),
    "cnieg": (2024, 133_091, 136_781, 34_910, 0.97),
    "enim": (2024, 30_132, 62_598, 39_198, 0.48),
    "mines": (2024, 699, 86_133, 85_074, 0.01),
    "banque_de_france": (2024, 6_639, 14_769, 2_222, 0.45),
    "crpcen": (2024, 55_263, 70_377, 7_831, 0.79),
    "fspoeie": (2024, 16_612, 62_155, 25_582, 0.27),
    # Cour des comptes, S2025-1632 : 25 491 pensionnés, dont 80 % de droit direct.
    "crpn": (2024, 36_000, 20_400, 5_100, 1.76),
    "cavimac": (2024, 17_683, 28_968, 934, 0.61),
    # CARMF, rapport d'activité 2025, p. 13 et 18, au 1er juillet.
    "carmf": (2025, 127_260, 93_692, None, 1.36),
    # Brochure de la CAVEC, p. 10 ; statistiques de la CAVAMAC en ligne ; rapport
    # d'activité 2025 de la CARPV, p. 8 : la complémentaire, le 31 décembre.
    "cavec": (2025, 22_399, 12_589, 2_809, 1.78),
    "cavamac": (2025, 12_452, 18_814, 9_374, 0.66),
    "carpv": (2025, 12_239, 5_095, 1_695, 2.40),
    "msa_rco": (2024, 420_847, 616_621, 26_921, 0.68),
    "cnbf_complementaire": (2024, 78_047, 15_731, 3_423, 4.96),
}


@pytest.fixture(scope="module")
def caisses() -> dict:
    return lire(DONNEES)


def _net(code: str) -> str:
    texte = html.unescape(re.sub(r"<[^>]+>", " ", code))
    return re.sub(r"\s+", " ", texte.replace("\u00a0", " ").replace("\u202f", " ")).strip()


@pytest.fixture(scope="module")
def corps() -> str:
    return rendre("/regimes")[1]


@pytest.fixture(scope="module")
def fiches(corps) -> dict[str, str]:
    lues = {}
    for ident in bulles(DONNEES):
        debut = corps.index(f'id="caisse-{ident}"')
        lues[ident] = _net(corps[debut:corps.index('class="caisse-textes"', debut)])
    return lues


def _tete(fiche: str) -> str:
    return fiche[fiche.index("Qui paie pour qui"):fiche.index("Comment on gagne")]


def _sources(fiche: str) -> str:
    """La note qui ouvre la question 6, avant la légende du graphique."""
    debut = fiche.index("En tête de fiche, année")
    return fiche[debut:fiche.index("Flèches gauche et droite", debut)]


def _ecrit(nombre: int) -> str:
    return f"{nombre:,}".replace(",", " ")


@pytest.mark.parametrize("ident", OBSERVES)
def test_la_tete_est_le_dernier_couple_observe(caisses, ident):
    annee, cotisants, retraites, reversions, rapport = OBSERVES[ident]
    c = caisses[ident]
    assert (c["annee"], c["cotisants"], c["retraites"]) == (annee, cotisants, retraites)
    if reversions is not None:
        assert c["reversions"] == reversions
    assert c["cotisants"] / c["retraites"] == pytest.approx(rapport, abs=5.1e-3)


def test_la_complementaire_des_independants_a_sa_reversion_de_la_meme_annee(caisses):
    lus = {(l["annee"], l["caisse"]): int(l["reversions_seules"])
           for l in csv.DictReader(x for x in (REGIMES / "effectifs_reversions.csv").open(
               encoding="utf-8") if not x.startswith("#"))}
    assert caisses["rci"]["reversions"] == lus[("2024", "rci_complementaire")]


def test_aucune_tete_ne_vient_d_une_projection(caisses):
    """Aucun effectif de tête ne vient du COR, sauf les doubles pensions de la
    fonction publique d'État, qu'il est seul à compter."""
    for c in CAISSES:
        assert "COR" not in caisses[c.ident]["sources_de_tete"].values(), c.ident


def test_chaque_effectif_des_caisses_dit_ce_qu_il_compte_et_a_quelle_date():
    lignes = list(csv.DictReader(x for x in (REGIMES / "effectifs_caisses_propres.csv").open(
        encoding="utf-8") if not x.startswith("#")))
    comptes = {"droit_direct", "droit_direct_et_reversion", "pensionnes", "pensions",
               "retraites", "rentes", "cotisants_seuls"}
    dates = {"annee", "31_decembre", "30_juin", "1er_juillet"}
    for ligne in lignes:
        assert ligne["compte"] in comptes and ligne["date_compte"] in dates, ligne
        assert (ligne["compte"] == "cotisants_seuls") == (not ligne["beneficiaires"]), ligne


def test_les_chemins_de_fer_fermes_recoupent_les_comptes_de_la_securite_sociale():
    """Leur gestionnaire compte au 31 décembre, les Comptes en moyenne de
    l'année : celle des deux 31 décembre retrouve leurs bénéficiaires, 46, 40
    et 34 à l'outre-mer de 2023 à 2025, 4, 3 et 2 au franco-éthiopien."""
    def lire_csv(nom, colonne, regime):
        return {int(l["annee"]): int(l[colonne]) for l in csv.DictReader(
            x for x in (REGIMES / nom).open(encoding="utf-8") if not x.startswith("#"))
            if l["regime"] == regime}
    for regime in ("regies_ferroviaires_outre_mer", "chemin_fer_franco_ethiopien"):
        fin = lire_csv("effectifs_caisses_propres.csv", "beneficiaires", regime)
        comptes = lire_csv("effectifs_ccss.csv", "beneficiaires", regime)
        assert set(comptes) == {2023, 2024, 2025}, regime
        assert {a: (fin[a - 1] + fin[a] + 1) // 2 for a in comptes} == comptes, regime


# -- La page -------------------------------------------------------------------

pytest_node = pytest.mark.skipif(not disponible(), reason="node absent")


@pytest_node
def test_chaque_tete_dit_son_annee_et_qu_elle_est_observee(caisses, fiches):
    for ident, fiche in fiches.items():
        c = caisses[ident]
        if c["retraites"] is None or ident == "rafp":
            continue
        # « observé », au singulier, quand il ne reste qu'un bénéficiaire.
        assert re.search(rf"observée?s? en {c['annee']}\b", _tete(fiche)), ident
        assert "projeté" not in _tete(fiche), ident


@pytest_node
@pytest.mark.parametrize("ident", OBSERVES)
def test_la_tete_ecrit_ses_nombres_et_les_veuves_a_part(caisses, fiches, ident):
    c, tete = caisses[ident], _tete(fiches[ident])
    assert f"{_ecrit(c['cotisants'])} cotisants" in tete
    assert f"{_ecrit(c['retraites'])} retraités" in tete
    if c.get("reversions"):
        # Cour des comptes, p. 14 : « conjoints ou enfants des affiliés décédés ».
        # Les caisses de libéraux comptent des pensions de réversion.
        mots = {"crpn": "conjoints ou enfants", "cavec": "pensions de réversion",
                "cavamac": "pensions de réversion", "carpv": "pensions de réversion"}.get(
                    ident, "veuves et veufs qui n'ont ici")
        assert f"{_ecrit(c['reversions'])} {mots}" in tete


@pytest_node
def test_la_fiche_nomme_la_source_de_sa_tete(caisses, fiches):
    noms = {"CCSS": "Comptes de la Sécurité sociale", "DREES": "DREES",
            "CNAV": "Cnav", "AGIRC_ARRCO": "Agirc-Arrco",
            "CNBF": "CNBF", "CRPN": "Cour des comptes", "ERAFP": "ERAFP",
            "CARMF_COMPLEMENTAIRE": "CARMF", "CAVEC": "CAVEC", "CAVAMAC": "CAVAMAC",
            "CARPV": "CARPV"}
    for ident in OBSERVES:
        fiche = fiches[ident]
        suite = _sources(fiche)
        for source in caisses[ident]["sources_de_tete"].values():
            assert noms[source] in suite, (ident, source)


@pytest_node
def test_les_cotisants_de_l_agirc_arrco_disent_leur_date_et_leur_champ(fiches):
    """« Chiffres clés 2026 », p. 21 : un compte de fin d'année, hors Ircem."""
    assert "en fin d'année, sans les salariés de particuliers" in _sources(fiches["agirc_arrco"])


@pytest_node
def test_la_courbe_des_clercs_ne_montre_pas_le_bond_du_cor(caisses, corps, fiches):
    """Le COR passe de 60 378 cotisants en 2023 à 71 544 en 2024, dans un
    régime fermé aux nouveaux depuis le 1er septembre 2023."""
    d = caisses["crpcen"]["demographie"]
    assert d == {"annees": [2023, 2024], "cotisants": [66_563, 55_263],
                 "retraites": [69_714, 70_377]}
    fiche = fiches["crpcen"]
    demographie = fiche[fiche.index("Combien de cotisants"):fiche.index("Combien elle encaisse")]
    assert "projection du COR" not in demographie
    assert "71 544" in demographie and "fermé" in demographie


@pytest_node
def test_un_ecart_de_plus_de_cinq_pour_cent_avec_le_cor_s_explique(caisses, fiches):
    """Aux années que le COR et l'observé ont en commun : libéraux de 2024
    (936 708 contre 869 724), mines (765 contre 699), avocats, clercs."""
    ecarts = {i for i, c in caisses.items() if c.get("ecart_du_cor")}
    assert ecarts == {"cnavpl", "mines", "cnbf", "crpcen", "rci"}
    # Les avocats s'écartent des deux côtés en 2025.
    assert [m["mesure"] for m in caisses["cnbf"]["ecart_du_cor"]["mesures"]] == [
        "cotisants", "retraites"]
    for ident in ecarts:
        e, fiche = caisses[ident]["ecart_du_cor"], fiches[ident]
        assert e["annee"] <= caisses[ident]["annee"]
        suite = _sources(fiche)
        for m in e["mesures"]:
            assert _ecrit(m["cor"]) in suite and _ecrit(m["observe"]) in suite, ident
        assert re.search("expliqu|sans doute", suite), ident


@pytest_node
def test_un_ecart_entre_deux_observes_s_ecrit(fiches):
    # Comptes d'octobre 2026, p. 193, et d'octobre 2025, p. 257.
    assert "1 273 479" in _sources(fiches["cnracl"])
    assert "42 133" in _sources(fiches["crpn"])


@pytest_node
def test_une_courbe_du_cor_dit_ce_qu_elle_projette(caisses, fiches):
    """Le FSPOEIE ne commence qu'en 2024 au COR : tout y est projeté."""
    for ident, c in caisses.items():
        if c.get("observe_jusqu_en"):
            fiche = fiches[ident]
            question = fiche[fiche.index("Combien de cotisants"):
                             fiche.index("Combien elle encaisse")]
            assert "projection du COR" in question, ident


@pytest_node
def test_la_page_previent_une_fois_des_dates_et_des_doubles_comptes(corps):
    texte = _net(corps)
    assert texte.count("en moyenne de l'année") == 1
    assert "plusieurs fiches" in texte
    assert "31 décembre" in texte


# -- Une édition nouvelle avertit, sans bloquer ---------------------------------


def _editions_en_retard(jour: datetime.date, ccss: int, drees: int) -> list[str]:
    """Fin novembre ont paru les Comptes de l'année d'avant et l'enquête de la
    DREES de deux ans plus tôt (``docs/definitions.md``)."""
    annee = jour.year if jour.month == 12 else jour.year - 1
    return [f"{nom} : l'année {attendue} a dû paraître, le dépôt s'arrête à {lue}"
            for nom, lue, attendue in (
                ("effectifs_ccss.csv", ccss, annee - 1),
                ("effectifs_retraites.csv", drees, annee - 2)) if lue < attendue]


def test_une_edition_en_retard_se_signale_a_partir_de_decembre():
    jour = datetime.date
    assert _editions_en_retard(jour(2026, 12, 22), 2025, 2024) == []
    assert _editions_en_retard(jour(2027, 11, 30), 2025, 2024) == []
    assert len(_editions_en_retard(jour(2027, 12, 1), 2025, 2024)) == 2


def test_les_editions_du_depot_avertissent_sans_bloquer():
    def derniere(nom: str) -> int:
        lignes = (DONNEES / "reference" / "regimes" / nom).read_text(encoding="utf-8")
        return max(int(l.split(",")[0]) for l in lignes.splitlines() if l[:1].isdigit())

    for retard in _editions_en_retard(datetime.date.today(), derniere("effectifs_ccss.csv"),
                                      derniere("effectifs_retraites.csv")):
        warnings.warn(retard, stacklevel=1)
