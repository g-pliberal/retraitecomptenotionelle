"""La page « Les régimes de retraite » : chaque caisse de retraite, comment elle marche.

Demandée par le propriétaire le 17 novembre 2026 (action 193) : « je veux les
fonctionnements de chaque caisse », sur la maquette qu'il a validée. La page
montre, pour chaque caisse, combien de cotisants paient pour un retraité,
comment on y gagne des droits, comment la pension se calcule, d'où vient son
argent et qui décide.

Les valeurs attendues viennent des sources, lues à la main dans les fichiers
du dépôt qui les portent : les derniers cotisants et retraités observés
(``tests/test_chiffres_observes.py`` en a la table) ; leurs courbes et la
structure de financement de 2023, des compléments du rapport du COR de juin
2024 (``cotisants.csv``, ``retraites_projetes.csv``,
``structure_financement.csv``) ; les réserves de fin 2025, du tableau 2.3 du
rapport du COR de juin 2026 (``reserves_regimes.csv``) ; les prix et valeurs
du point de 2026, des barèmes des caisses (``valeurs_point.csv``).

Le 21 novembre 2026, le propriétaire veut que la page montre TOUT, et que ce
qu'elle montre ne se recopie pas : les régimes que l'inventaire recense, chacun
marqué selon ce que le modèle en calcule et avec ses textes, sont fabriqués
depuis les fiches (``data/reference/regimes/``), et un test refuse la page
qu'un régime du modèle manquerait. La page « Droits non cotisés » tient la
même promesse pour les dispositifs (``avantages_non_contributifs.yaml``).
"""

from __future__ import annotations

import csv
import html
import re
from pathlib import Path

import pytest

import yaml

from retraite_notionnelle.avantages import charger_avantages
from retraite_notionnelle.donnees.caisses_du_site import (
    bulles, caisses_de_la_page, lire, regimes_des_fiches, retraites_des_organismes)
from retraite_notionnelle.donnees.affiliations import FAMILLES_STATUT, Affiliations
from retraite_notionnelle.donnees.regimes import (
    CatalogueRegimes, charger_inventaire, fichiers_de_regimes)
from retraite_notionnelle.web.site import disponible, module, rendre

DONNEES = Path(__file__).resolve().parents[1] / "data"

#: Les caisses de la page, par la publication qui les compte (`caisse.chiffres`).
TOUTES = caisses_de_la_page(DONNEES)
CAISSES, SECTIONS, CCSS, PROPRES, COMPLEMENTAIRES, SANS_CHIFFRES = (
    [c for c in TOUTES if c.suivi == suivi]
    for suivi in ("cor", "cnavpl", "ccss", "caisse", "drees", None))


#: Les régimes fermés, sans cotisant (7 décembre 2026).
FERMES = ("seita", "regies_ferroviaires_outre_mer", "chemin_fer_franco_ethiopien",
          "prefecture_haut_rhin", "chemins_fer_secondaires", "ortf", "polynesie_milieu_rural",
          "assemblee_union_francaise", "personnel_union_francaise", "assemblee_algerienne",
          "sudac", "electricite_gaz_afrique_nord")

#: Un régime en cours où personne ne cotise : l'État paie les ministres des
#: cultes d'Alsace-Moselle, et leur pension (PAP 2027 du compte « Pensions »,
#: p. 75 : « il n'est pas cotisé »).
SANS_COTISATION = ("cultes_alsace_moselle",)

#: Les régimes dont la caisse ne publie pas ses cotisants (7 décembre 2026).
DES_ASSEMBLEES = ("deputes", "senateurs", "personnel_assemblee_nationale", "personnel_senat")
SANS_COTISANTS_PUBLIES = ("cssm_mayotte", "deputes", "senateurs", "personnel_senat",
                          "cps_saint_pierre_et_miquelon", "atc_icna")

#: Les régimes dont une seule année est relevée : pas de courbe à tracer.
UNE_SEULE_ANNEE = ("carco", "chemins_fer_secondaires", "cese_membres",
                   "enseignants_prive_additionnel", "deputes", "personnel_assemblee_nationale",
                   "electricite_gaz_afrique_nord")


@pytest.fixture(scope="module")
def caisses() -> dict:
    return lire(DONNEES)


def test_les_effectifs_de_tete_sont_observes(caisses):
    # Décision du propriétaire, 22 décembre 2026. Mines, 2024 : 699 cotisants
    # aux Comptes d'octobre 2026, 86 133 retraités à l'enquête de la DREES ; le
    # COR en projetait 765 et 89 513. Les autres : test_chiffres_observes.py.
    mines = caisses["mines"]
    assert (mines["cotisants"], mines["retraites"], mines["annee"]) == (699, 86133, 2024)


def test_le_financement_est_celui_de_2023_regroupe_en_six_postes(caisses):
    # SNCF, 2023 : 36,0 % de cotisations, 60,8 % de subvention de l'État,
    # 1,3 % de compensation démographique et 0,3 % de transferts, soit 1,6 %
    # venus des autres caisses, 0,5 % d'autres produits.
    sncf = caisses["sncf"]["financement"]
    assert sncf["cotisations"] == pytest.approx(0.360, abs=5e-4)
    assert sncf["etat"] == pytest.approx(0.608, abs=5e-4)
    assert sncf["autres_caisses"] == pytest.approx(0.016, abs=5e-4)
    # La CNRACL : 7,1 % de besoin de financement, que personne ne couvre.
    assert caisses["cnracl"]["financement"]["non_finance"] == pytest.approx(0.071, abs=5e-4)
    # La fonction publique d'État : 86,0 % de contribution d'équilibre.
    assert caisses["fpe"]["financement"]["etat"] == pytest.approx(0.860, abs=5e-4)


def test_les_reserves_sont_celles_de_fin_2025(caisses):
    assert caisses["agirc_arrco"]["reserves"] == {"montant_md": 113.6, "mois": 14}
    assert caisses["banque_de_france"]["reserves"] == {"montant_md": 13.4, "mois": 277}
    # Les libéraux : la base (4,1) et les sections (39,0), ensemble ; le COR
    # donne leurs mois séparément, la somme n'en a pas.
    assert caisses["cnavpl"]["reserves"] == {"montant_md": pytest.approx(43.1), "mois": None}
    # Le régime général n'est pas au tableau : il n'a pas de réserves.
    assert caisses["cnav"]["reserves"] is None


def test_le_point_de_2026_est_celui_des_baremes(caisses):
    # L'Agirc-Arrco, sous le plafond (4 005 € par mois en 2026) : 7,87 % appelés
    # et 2,15 % de contribution d'équilibre général, 10,02 % versés, dont 6,20 %
    # achètent des points (fiche « Taux de cotisations » de la fédération).
    assert caisses["agirc_arrco"]["point"] == {
        "prix": 20.1877, "valeur": 1.4587, "appel": 1.27,
        "sous_plafond": {"plafond_mensuel": 4005, "verse": 0.1002, "acquisitif": 0.062}}
    assert caisses["ircantec"]["point"] == {
        "prix": 5.787, "valeur": 0.56053, "appel": 1.269643}
    assert caisses["rafp"]["point"] == {"prix": 1.4596, "valeur": 0.05671, "appel": 1.0}
    assert caisses["cnav"]["point"] is None


def test_chaque_caisse_a_toutes_ses_donnees(caisses):
    assert list(caisses) == [c.ident for c in TOUTES]
    for ident, caisse in caisses.items():
        if ident in {r.ident for r in SANS_CHIFFRES}:
            continue
        # Les régimes fermés n'ont plus de cotisant (7 décembre 2026), et la
        # CSSM ne publie pas les siens.
        if ident in SANS_COTISANTS_PUBLIES:
            assert caisse["cotisants"] is None, ident
            continue
        assert caisse["cotisants"] > 0 or ident in (*FERMES, *SANS_COTISATION), ident
        assert caisse["retraites"] > 0, ident
    for c in CAISSES:
        assert caisses[c.ident]["source"] == "COR", c.ident
        assert 0.85 < sum(caisses[c.ident]["financement"].values()) < 1.12, c.ident


def test_le_paquet_porte_les_caisses(caisses):
    import json
    paquet = json.loads((Path(__file__).resolve().parents[1] / "moteur" / "donnees.json")
                        .read_text(encoding="utf-8"))
    assert paquet["caisses"] == caisses


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_page_montre_chaque_caisse_et_son_fonctionnement():
    titre, corps = rendre("/regimes")
    assert titre == "Les régimes de retraite"
    texte = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corps))
    for nom in ("Assurance retraite", "Agirc-Arrco", "CNRACL", "Ircantec", "RAFP",
                "SNCF", "RATP", "Banque de France", "Mines"):
        assert nom in texte, nom
    # Une bulle par caisse, qui mène à sa fiche.
    for c in CAISSES:
        assert f'href="#caisse-{c.ident}"' in corps or f'data-vers="caisse-{c.ident}"' in corps, c.ident
        assert f'id="caisse-{c.ident}"' in corps, c.ident
    # La CNRACL, 2024 : 2 151 694 cotisants pour 1 393 246 retraités, soit 1,5.
    cnracl = corps[corps.index('id="caisse-cnracl"'):]
    cnracl = cnracl[:cnracl.index("</details>")]
    assert "1,5" in cnracl
    assert "7 €" in re.sub(r"<[^>]+>", "", cnracl).replace("\u00a0", " ").replace("\u202f", " ")
    # La SNCF : 61 € sur 100 viennent de l'État.
    sncf = corps[corps.index('id="caisse-sncf"'):]
    sncf = re.sub(r"<[^>]+>", "", sncf[:sncf.index("</details>")]).replace("\u00a0", " ").replace("\u202f", " ")
    assert "61 €" in sncf
    # L'Agirc-Arrco : 100 € cotisés rapportent 4,47 € de pension par an
    # (100 × 6,20 / 10,02 / 20,1877 × 1,4587), et se récupèrent en 22,4 ans.
    # Jusqu'au 22 décembre 2026, la fiche annonçait 5,69 € : elle oubliait la
    # contribution d'équilibre général, qui n'achète aucun point.
    aa = corps[corps.index('id="caisse-agirc_arrco"'):]
    aa = re.sub(r"<[^>]+>", "", aa[:aa.index("</details>")]).replace("\u00a0", " ").replace("\u202f", " ")
    for mots in ("10,02 % du salaire", "6,20 % seulement achètent des points",
                 "100 € cotisés rapportent 4,47 €", "22,4 ans", "contributions d'équilibre",
                 # « Chiffr'Agirc-Arrco » 2026, p. 14 : la caisse ne divise que
                 # par le taux d'appel.
                 "publie un rendement de 5,61 % pour 2025"):
        assert mots in aa, mots
    # L'Ircantec n'a que son taux d'appel (100 / 1,269643 / 5,787 × 0,56053).
    ircantec = corps[corps.index('id="caisse-ircantec"'):]
    ircantec = re.sub(r"<[^>]+>", "", ircantec[:ircantec.index("</details>")]).replace("\u00a0", " ").replace("\u202f", " ")
    assert "27 % de plus que ce qui achète des points" in ircantec
    assert "100 € cotisés rapportent 7,63 €" in ircantec


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_page_est_au_menu():
    # Le propriétaire veut voir la page : un onglet du bandeau, au groupe
    # « Pour vérifier », et le pied de chaque page y mène aussi.
    g = module("gabarit")
    assert "/regimes" in g.PAGES
    assert "/regimes" in [chemin for chemin, _ in g.LIENS]
    # Le lien est relatif à la page rendue : « regimes/ », « ../regimes/ »,
    # ou « ./ » sur la page elle-même.
    assert re.search(r'href="(\.\./regimes/|regimes/|\./)">les régimes de retraite</a>', g.pied())


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_les_caisses_viennent_dans_l_ordre_des_familles():
    # Le régime général d'abord, puis l'Agirc-Arrco : l'ordre de la page, et
    # non celui, alphabétique, des clés du paquet.
    _, corps = rendre("/regimes")
    # Des chiffres dans l'adresse depuis le 8 décembre 2026 (avant_1973).
    ordre = re.findall(r'id="caisse-([a-z0-9_]+)"', corps)
    assert ordre[:2] == ["cnav", "agirc_arrco"]
    assert sorted(ordre) == sorted(c.ident for c in TOUTES)
    # Les caisses de libéraux suivent la CNAVPL et la CNBF, dans leur famille.
    assert ordre.index("cnbf") < ordre.index("cipav") < ordre.index("msa_exploitants")


# -- Tout ce que les fiches recensent, sur la page ----------------------------

#: Ce que la page dit de chaque couverture de l'inventaire, dans les mots
#: que le propriétaire a choisis le 21 novembre 2026.
STATUTS = {
    "modelise": "calculé en entier",
    "partiel": "calculé en partie",
    "a_modeliser": "pas encore calculé",
    "prestation": "prestation calculée à côté de la pension",
    "routage": "calculé par un autre régime",
    "hors_champ": "hors champ",
}


def _texte(code: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", code)))


def _rangees(corps: str) -> dict[str, str]:
    table = re.search(r'<table id="inventaire">.*?</table>', corps, re.S)
    assert table, "la page ne porte pas la table des régimes"
    return dict(re.findall(r'<tr [^>]*data-code="([^"]+)"[^>]*>(.*?)</tr>', table.group(0), re.S))


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_regime_de_l_inventaire_est_sur_la_page_avec_son_statut():
    lignes = charger_inventaire(DONNEES)
    _, corps = rendre("/regimes")
    rangees = _rangees(corps)
    assert list(rangees) == [ligne.code for ligne in lignes]
    for ligne in lignes:
        rangee = _texte(rangees[ligne.code])
        assert " ".join(ligne.nom.split()) in rangee, ligne.code
        assert STATUTS[ligne.couverture] in rangee, ligne.code


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_liste_dit_ce_que_vaut_un_regime_calcule_en_entier():
    """Aucun régime ne compte les rachats de trimestres, une règle de plusieurs
    régimes à la fois : « calculé en entier » ne doit pas le laisser croire
    (28 décembre 2026)."""
    regle = yaml.safe_load((DONNEES / "reference" / "regles" / "rachats_et_versements.yaml")
                           .read_text(encoding="utf-8"))
    assert regle["etat"] == "pas_encore_modelisee" and len(regle["regimes"]) > 1
    _, corps = rendre("/regimes")
    assert ("quelques droits communs à plusieurs régimes, comme les rachats de "
            "trimestres, ne sont comptés nulle part") in _texte(corps)


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_regime_que_le_modele_calcule_est_sur_la_page():
    # Le modèle calcule les régimes du catalogue : chacun a sa ligne, marquée
    # calculée, en entier ou en partie. Une fiche qu'on y ajoute paraît sans
    # que personne ne la recopie, et la page qui l'oublierait échoue ici.
    _, corps = rendre("/regimes")
    rangees = _rangees(corps)
    for regime in CatalogueRegimes(DONNEES):
        assert regime.code in rangees, regime.code
        rangee = _texte(rangees[regime.code])
        assert "calculé en entier" in rangee or "calculé en partie" in rangee, regime.code


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_le_titre_de_la_liste_compte_ce_que_le_modele_calcule():
    lignes = charger_inventaire(DONNEES)
    _, corps = rendre("/regimes")
    entiers = sum(ligne.couverture == "modelise" for ligne in lignes)
    partiels = sum(ligne.couverture == "partiel" for ligne in lignes)
    resume = re.search(r'id="les-regimes".*?<summary>(.*?)</summary>', corps, re.S)
    assert resume, "la liste des régimes n'est pas un dépliant de la page"
    assert _texte(resume.group(1)).strip() == (
        f"L'inventaire complet, disparus compris : {len(lignes)} lignes, dont {entiers} "
        f"calculées en entier et {partiels} en partie")


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_regime_cite_ses_textes_et_les_lie_a_legifrance():
    lignes = charger_inventaire(DONNEES)
    _, corps = rendre("/regimes")
    rangees = _rangees(corps)
    for ligne in lignes:
        rangee = rangees[ligne.code]
        for texte in ligne.textes:
            assert " ".join(texte["reference"].split()) in _texte(rangee), ligne.code
            if texte["id"]:
                assert re.search(
                    rf'href="https://www\.legifrance\.gouv\.fr/[a-z]+/[a-z_]+/{texte["id"]}"',
                    rangee), (ligne.code, texte["id"])
    # Les quatre formes d'identifiant, chacune à son adresse : un article de
    # code, un article de loi, une loi au JORF, un article au JORF.
    assert 'href="https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006745499"' \
        in rangees["agirc"]
    # « article L. 634-3 du code de la sécurité sociale » est aussi un article
    # de code, que la référence nomme après lui.
    assert any('href="https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000036391704"'
               in rangee for rangee in rangees.values())
    assert any('href="https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000006756839"'
               in rangee for rangee in rangees.values())
    assert 'href="https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000877358"' in rangees["cnrv"]
    assert any(re.search(r'href="https://www\.legifrance\.gouv\.fr/jorf/article_jo/JORFARTI\d+"',
                         rangee) for rangee in rangees.values())


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_ratp_cite_son_reglement_des_retraites():
    # 7 décembre 2026 : la ligne de la RATP citait le décret n° 2008-1514 du
    # 30 décembre 2008, « relatif à certains régimes spéciaux de sécurité
    # sociale et au régime de retraites complémentaire des assurances
    # sociales en faveur des agents non titulaires de l'Etat » (JORF du 31
    # décembre 2008), sous un titre qui n'est pas le sien. Le règlement des
    # retraites de la RATP est le décret n° 2008-637 du 30 juin 2008 (JORF du
    # 1er juillet 2008, JORFTEXT000019103570).
    _, corps = rendre("/regimes")
    rangee = _rangees(corps)["ratp"]
    assert "2008-1514" not in rangee
    assert ("décret n° 2008-637 du 30 juin 2008 portant règlement des retraites du "
            "personnel de la Régie autonome des transports parisiens") in _texte(rangee)
    assert 'href="https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000019103570"' in rangee


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_liste_des_regimes_n_est_qu_a_un_endroit():
    # Méthode la portait : elle y renvoie désormais, sans la redire.
    _, methode = rendre("/methode")
    assert '<table id="inventaire">' not in methode
    assert re.search(r'href="\.\./regimes/#les-regimes"', methode)


# -- Les droits non cotisés : chaque dispositif, et ce que le modèle en fait ---

LIBELLES_ETATS = {
    "chiffre": "calculé, chiffré",
    "integre": "calculé, chiffré à part",
    "declare": "déclaré, pas encore calculé",
    "absent": "pas encore calculé",
}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_droit_non_cotise_du_modele_est_sur_la_page():
    inventaire = charger_avantages(DONNEES)
    _, corps = rendre("/avantages")
    liste = re.search(r'id="avantages-liste".*?</details>', corps, re.S)
    assert liste
    rangees = [_texte(r) for r in re.findall(r"<tr>(.*?)</tr>", liste.group(0), re.S)]
    for avantage in inventaire.avantages:
        trouvees = [r for r in rangees if r.strip().startswith(avantage.libelle)]
        assert trouvees, avantage.code
        # Un dispositif servi en partie (la réversion, au seul conjoint
        # déclaré) le dit dans les mots des régimes : « calculé en partie ».
        attendu = ("calculé en partie" if avantage.servi_en_partie
                   else LIBELLES_ETATS[avantage.etat_modele])
        assert attendu in trouvees[0], avantage.code
    # Ce que les fiches de régimes déclarent, sous un code ou sous un alias, y
    # mène toujours à une ligne de la page.
    brut = yaml.safe_load((DONNEES / "reference" / "legislation"
                           / "avantages_non_contributifs.yaml").read_text(encoding="utf-8"))
    libelle = {nom: a["libelle"] for a in brut["avantages"]
               for nom in [a["code"], *a.get("alias", [])]}
    for regime in CatalogueRegimes(DONNEES):
        for ligne in regime.liquidation:
            for code in ligne["avantages_non_contributifs"] or ():
                assert any(r.strip().startswith(libelle[code]) for r in rangees), code


# -- Les caisses dans le temps, et toutes les caisses (6 décembre 2026) --------
#
# Le propriétaire veut, pour chaque caisse, sa date de début et de fin et sa
# démographie dans le temps, et qu'aucune ne manque. Les effectifs de chaque
# année viennent des mêmes compléments du COR de juin 2024 (``cotisants.csv``,
# ``retraites_projetes.csv``) ; les dates, des régimes que chaque organisme
# gère (``inventaire``), et les organismes du référentiel
# (``_gestionnaires.yaml``).


def test_la_demographie_de_chaque_caisse_court_d_annee_en_annee(caisses):
    cnav = caisses["cnav"]["demographie"]
    assert cnav["annees"][0] == 2010 and cnav["annees"][-1] == 2070
    i = cnav["annees"].index(2024)
    # COR, juin 2024 : 22 410 157 cotisants et 14 830 231 retraités de droit
    # direct au régime général.
    assert cnav["cotisants"][i] == 22410157
    assert cnav["retraites"][i] == 14830231
    # La CNRACL ne commence qu'en 2023 au COR ; la fonction publique d'État,
    # civils et militaires ensemble, en 2015.
    assert caisses["cnracl"]["demographie"]["annees"][0] == 2023
    fpe = caisses["fpe"]["demographie"]
    assert fpe["annees"][0] == 2015
    # L'« Ensemble » du COR, « sans double comptes », et non la somme des
    # civils (1 641 776) et des militaires (387 735).
    assert fpe["retraites"][fpe["annees"].index(2024)] == 2005100
    for ident, caisse in caisses.items():
        d = caisse["demographie"]
        if d is None:  # un régime sans effectif publié
            assert ident in {r.ident for r in SANS_CHIFFRES}, ident
            continue
        assert len(d["annees"]) == len(d["cotisants"]) == len(d["retraites"]), ident


def test_les_recettes_et_les_depenses_de_chaque_caisse_courent_de_2010_a_2070(caisses):
    # Le COR de juin 2024 les donne en milliards d'euros de 2023 ; l'année
    # 2023 se recoupe donc aux comptes clos que la Commission des comptes de
    # la Sécurité sociale publie en millions d'euros courants (fiches de
    # régime, « Tableau 1 • Données générales ») : fonction publique d'État,
    # 60 220 de charges et autant de produits ; CNRACL, branche vieillesse,
    # 26 963 de charges pour 24 440 de produits ; CNIEG, 8 629 pour 8 836 ;
    # SNCF, branche vieillesse, 5 400 de charges.
    attendus = {"fpe": (60.220, 60.220), "cnracl": (26.963, 24.440),
                "cnieg": (8.629, 8.836), "sncf": (5.400, None)}
    for ident, (depenses, ressources) in attendus.items():
        comptes = caisses[ident]["comptes"]
        i = comptes["annees"].index(2023)
        assert comptes["depenses"][i] == pytest.approx(depenses, rel=5e-3), ident
        if ressources is not None:
            assert comptes["ressources"][i] == pytest.approx(ressources, rel=5e-3), ident
    for c in CAISSES:
        ident, comptes = c.ident, caisses[c.ident]["comptes"]
        assert comptes["annees"] == list(range(2010, 2071)), ident
        assert len(comptes["depenses"]) == len(comptes["ressources"]) == 61, ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_fiche_trace_ses_cotisants_et_ses_retraites_dans_le_temps():
    _, corps = rendre("/regimes")
    for c in (*CAISSES, *SECTIONS, *CCSS, *PROPRES, *COMPLEMENTAIRES):
        if c.ident in SANS_COTISANTS_PUBLIES:
            continue
        fiche = _fiche(corps, c.ident)
        if c.ident in UNE_SEULE_ANNEE:
            assert "Une seule année relevée" in _texte(fiche), c.ident
            continue
        titre = re.search(r"(\w+(?: \w+)*) et (\w+(?: et \w+)?), de \d{4} à \d{4}", fiche)
        assert "<svg" in fiche and titre, c.ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_fiche_trace_ses_recettes_et_ses_depenses_dans_le_temps():
    _, corps = rendre("/regimes")
    for c in CAISSES:
        fiche = html.unescape(_fiche(corps, c.ident))
        assert "Recettes et dépenses, de 2010 à 2070" in fiche, c.ident
        assert "milliards d'euros de 2023" in fiche, c.ident


def _fiche(corps: str, ident: str) -> str:
    """La fiche d'une caisse, jusqu'à la suivante : ses graphiques portent
    chacun leur dépliant de données, qu'un premier ``</details>`` couperait."""
    fiche = corps[corps.index(f'id="caisse-{ident}"'):]
    suivante = fiche.find('id="caisse-', 1)
    return fiche if suivante < 0 else fiche[:suivante]


def _caisses_du_tableau(corps: str) -> dict[str, str]:
    table = re.search(r'<table id="toutes-les-caisses">.*?</table>', corps, re.S)
    assert table, "la page ne porte pas la table de toutes les caisses"
    return {code: _texte(rangee) for code, rangee in re.findall(
        r'<tr [^>]*data-caisse="([^"]+)"[^>]*>(.*?)</tr>', table.group(0), re.S)}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_caisse_du_referentiel_a_sa_ligne_et_ses_dates():
    referentiel = yaml.safe_load(
        (DONNEES / "reference" / "regimes" / "_gestionnaires.yaml").read_text(encoding="utf-8"))
    _, corps = rendre("/regimes")
    rangees = _caisses_du_tableau(corps)
    assert set(rangees) == set(referentiel["gestionnaires"])
    # Le RSI, l'organisme : créé en 2006 (ordonnance du 8 décembre 2005),
    # supprimé en 2020 (loi du 30 décembre 2017, article 15), ses droits
    # repris par le régime général, que la Cnav gère.
    assert "2006" in rangees["rsi"] and "2020" in rangees["rsi"]
    assert "1979" not in rangees["rsi"]
    assert "Caisse nationale d'assurance vieillesse" in rangees["rsi"]
    # La Cancava et l'Organic s'arrêtent en 2006, reprises par le RSI.
    assert "2006" in rangees["cancava"] and "RSI" in rangees["cancava"]
    # Une caisse vivante le dit.
    assert "aujourd'hui" in rangees["cnracl"] and "1945" in rangees["cnracl"]


# Les dates propres des organismes, lues dans leurs textes : (code, création,
# fin ou None, ce que le texte cité doit contenir).
DATES_DES_ORGANISMES = [
    ("cnav", 1967, None, "67-706"),
    ("caisse_des_depots", 1816, None, "28 avril 1816"),
    ("fspoeie", 1928, None, "21 mars 1928"),
    ("cnracl", 1945, None, "45-993"),
    ("agirc", 1947, 2019, "14 mars 1947"),
    ("arrco", 1961, 2019, "8 décembre 1961"),
    ("agirc_arrco", 2019, None, "17 novembre 2017"),
    ("ircantec", 1971, None, "70-1277"),
    ("ipacte", None, 1971, "70-1277"),
    ("igrante", None, 1971, "70-1277"),
    ("erafp", 2004, None, "2004-569"),
    ("cnieg", 2005, None, "2004-803"),
    ("crp_ratp", 2006, None, "2005-1635"),
    ("cprp_sncf", 2007, None, "2007-730"),
    # La caisse des mines, que la Caisse des dépôts gère par mandat (7 décembre 2026).
    ("canssm", 1946, None, "46-2769"),
    ("crpcen", 1937, None, "12 juillet 1937"),
    ("cnavpl", 1948, None, "48-101"),
    ("cancava", 1948, 2006, "2005-1528"),
    ("organic", 1948, 2006, "2005-1528"),
    ("cnbf", 1948, None, "48-50"),
    ("rsi", 2006, 2020, "2017-1836"),
    ("cpsti", 2018, None, "2017-1836"),
    # Le 7 décembre 2026 : les trente et un autres que leurs textes datent.
    ("cssm", 1997, None, "96-1122"),
    ("cps_saint_pierre_et_miquelon", 1977, None, "77-1102"),
    ("cps_polynesie", 1956, None, "année de création"),
    ("cafat", 1958, None, "58-390/CG"),
    ("cnrv", 1850, 1949, "18 juin 1850"),
    ("caisses_retraites_ouvrieres", 1910, 1930, "5 avril 1910"),
    ("caisses_assurances_sociales", 1930, 1945, "45-2250"),
    ("unirs", 1957, 1962, "15 mai 1957"),
    ("crpn", 1951, None, "51-482"),
    ("ircec", 1962, None, "62-420"),
    ("crfom", 1924, None, "14 avril 1924"),
    ("clr_nouvelle_caledonie", 1954, None, "54-48"),
    ("caisse_cese", 1957, None, "57-761"),
    ("camr", 1922, None, "22 juillet 1922"),
    ("cavimac", 1979, None, "78-4"),
    ("apc", 1963, None, "6 mars 1963"),
    ("caisse_imprimerie_nationale", 1927, 2013, "29 juin 1927"),
    ("apfr", 2005, None, "2005-1150"),
    ("carmf", 1948, None, "48-1179"),
    ("carcdsf", 1948, None, "2008-1421"),
    ("cavp", 1948, None, "48-1179"),
    ("carpimko", 1948, None, "48-1179"),
    ("carpv", 1948, None, "48-1179"),
    ("cavamac", 1948, None, "48-1179"),
    ("cavec", 1948, None, "48-1179"),
    ("cavom", 1948, None, "48-1179"),
    ("cipav", 1978, None, "77-1324"),
    ("cprn", 1948, None, "48-1179"),
    ("crea", 1977, 2004, "2004-461"),
]


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_organisme_date_par_ses_textes_a_ses_propres_dates():
    """Les dates de l'organisme, quand le dépôt les a, priment celles de ses
    régimes, et la ligne cite le texte qui le crée ou le supprime ; les
    autres gardent les dates de leurs régimes, et le disent."""
    _, corps = rendre("/regimes")
    rangees = _caisses_du_tableau(corps)
    for code, creation, fin, texte in DATES_DES_ORGANISMES:
        ligne = rangees[code]
        if creation is not None:
            assert str(creation) in ligne, (code, ligne)
        assert (fin is None and "aujourd'hui" in ligne) or str(fin) in ligne, (code, ligne)
        assert texte in ligne, (code, ligne)
    # Le Crédit foncier n'a pas de dates à lui : celles de ses régimes, dites
    # telles, et pourquoi (7 décembre 2026).
    assert "dates de ses régimes" in rangees["credit_foncier"]
    assert "caisse d'employeur" in rangees["credit_foncier"]
    assert "ensemble de caisses" in rangees["caisses_communales"]


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_les_retraites_de_chaque_organisme_viennent_de_la_drees():
    """La démographie des caisses que le COR ne suit pas : les retraités de
    droit direct de l'enquête annuelle de la DREES (``effectifs_retraites.csv``),
    à la dernière année publiée, et à la première."""
    _, corps = rendre("/regimes")
    rangees = _caisses_du_tableau(corps)
    assert "28 968 en 2024" in rangees["cavimac"]
    assert "30 623 en 2023" in rangees["cavimac"]
    assert "62 155 en 2024" in rangees["fspoeie"]
    assert "14 769 en 2024" in rangees["banque_de_france"]


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_les_sections_de_la_cnavpl_ont_leurs_retraites_et_leurs_cotisants():
    """La DREES ne compte pas les sections de la CNAVPL une à une : leurs
    cotisants et leurs allocataires de droit direct viennent du recueil
    statistique 2025 de la CNAVPL (tableaux des sections, effectifs de
    l'exercice ; 7 décembre 2026), recopiés de sa page 33 et de ses tableaux
    historiques."""
    lus = retraites_des_organismes(DONNEES)
    attendus = {  # section : (cotisants, allocataires) de l'exercice 2025, p. 33
        "cprn": (12_210, 5_554), "cavom": (3_923, 3_115), "carmf": (125_952, 96_065),
        "carcdsf": (49_572, 26_749), "cavp": (27_586, 29_829),
        "carpimko": (253_961, 89_356), "carpv": (11_771, 4_992),
        "cavamac": (11_777, 25_573), "cavec": (15_223, 12_275),
        "cipav": (168_613, 131_349),
    }
    for section, (cotisants, allocataires) in attendus.items():
        serie = lus[section]
        assert serie["annees"][-1] == 2025, section
        assert serie["retraites"][-1] == allocataires, section
        assert serie["cotisants"][-1] == cotisants, section
        assert serie["source"] == "CNAVPL", section
    # Les dix somment à l'ensemble des professions libérales de la page 33.
    assert sum(a for _, a in attendus.values()) == 424_857
    assert sum(c for c, _ in attendus.values()) == 680_588
    # La CREA, fondue dans la Cipav au 1er janvier 2004 : 1977 à 2003.
    assert lus["crea"]["annees"][0] == 1977 and lus["crea"]["annees"][-1] == 2003
    # La Cipav de 2000 : les géomètres viennent d'y entrer (73 252 cotisants).
    cipav = lus["cipav"]
    assert cipav["cotisants"][cipav["annees"].index(2000)] == 73_252
    _, corps = rendre("/regimes")
    rangees = _caisses_du_tableau(corps)
    assert "96 065 en 2025" in rangees["carmf"] and "CNAVPL" in rangees["carmf"]
    assert "131 349 en 2025" in rangees["cipav"]


# -- Les réserves de chaque caisse, année par année (6 décembre 2026) ---------
#
# Le propriétaire veut les réserves de chaque caisse dans le temps. Chaque
# rapport annuel du COR, de 2014 à 2025, en donne le tableau à la fin d'une
# année (``reserves_regimes_historique.csv``) ; fin 2025 reste dans
# ``reserves_regimes.csv``. Les totaux ci-dessous sont lus dans chaque
# rapport : la ligne « Total des réserves », ou la somme des sous-totaux.

TOTAUX_DU_COR = {
    # année : (total des réserves des régimes en répartition, rapport)
    2015: (118.0, "juin 2017, tableau 1.27"),
    2016: (128.9, "juin 2018, tableau 1.29, hors FPE"),
    2017: (136.9, "juin 2019, tableau 1.43"),
    2020: (150.8, "juin 2021, tableau 2.13"),
    2021: (180.4, "septembre 2022, tableau 2.10"),
    2022: (180.3, "juin 2023, tableau 2.4"),
    2023: (199.2, "juin 2024, tableau 2.3"),
    2024: (213.8, "juin 2025, tableau 2.3"),
}


def _historique() -> list[dict]:
    chemin = DONNEES / "reference" / "regimes" / "reserves_regimes_historique.csv"
    with chemin.open(encoding="utf-8") as fichier:
        return list(csv.DictReader(l for l in fichier if not l.startswith("#")))


def test_les_reserves_de_chaque_annee_somment_au_total_du_cor():
    sommes: dict[int, float] = {}
    for ligne in _historique():
        if ligne["dans_le_total"] == "oui":
            annee = int(ligne["annee"])
            sommes[annee] = sommes.get(annee, 0.0) + float(ligne["montant_md"])
    for annee, (total, rapport) in TOTAUX_DU_COR.items():
        # Les montants sont publiés au dixième : l'arrondi peut écarter la
        # somme du total d'un ou deux dixièmes.
        assert sommes[annee] == pytest.approx(total, abs=0.25), (annee, rapport)


def test_les_reserves_de_chaque_caisse_courent_d_annee_en_annee(caisses):
    aa = caisses["agirc_arrco"]["historique_reserves"]
    # COR, juin 2014, tableau 3.4 : fin 2012, l'Agirc (16,7) et l'Arrco (62,1)
    # séparées ; fin 2025, 113,6 Md€ (juin 2026, tableau 2.3).
    assert aa["annees"][0] == 2012 and aa["annees"][-1] == 2025
    assert aa["montants_md"][0] == pytest.approx(16.7 + 62.1)
    assert aa["montants_md"][-1] == pytest.approx(113.6)
    # Fin 2019, le seul chiffre publié par caisse : 84,1 Md€ (novembre 2020).
    assert aa["montants_md"][aa["annees"].index(2019)] == pytest.approx(84.1)
    # La CNBF, base et complémentaire, fin 2021 : 0,9 + 1,8 (septembre 2022).
    cnbf = caisses["cnbf"]["historique_reserves"]
    assert cnbf["montants_md"][cnbf["annees"].index(2021)] == pytest.approx(2.7)
    # La Banque de France, fin 2020 : absente du tableau de juin 2021.
    assert 2020 not in caisses["banque_de_france"]["historique_reserves"]["annees"]
    assert caisses["cnav"]["historique_reserves"] is None


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_fiche_a_reserves_trace_leur_courbe():
    _, corps = rendre("/regimes")
    for c in CAISSES:
        fiche = _fiche(corps, c.ident)
        # La RAFP n'a que fin 2025, hors des tableaux annuels du COR.
        assert ("Réserves, de " in fiche) == (bool(c.reserves) and c.ident != "rafp"), c.ident


# Ce que chaque fiche affirme, le texte qui le dit (7 décembre 2026) : la règle
# de calcul, l'âge, la fermeture, le financement — chaque fiche cite ses
# textes, liés à Légifrance quand ils y sont.
TEXTES_DES_FICHES = {
    "cnav": ("R. 351-9", "R. 351-29", "L. 241-3"),
    "fpe": ("L. 13", "L. 15", "2009-1052"),
    "cnracl": ("2003-1306",),
    "ircantec": ("70-1277",),
    "rafp": ("2004-569",),
    "rci": ("L. 635-1", "L. 612-1"),
    "cnavpl": ("L. 640-1", "L. 641-1", "L. 643-1"),
    "cnbf": ("L. 651-1", "L. 653-2"),
    "msa_exploitants": ("L. 732-18", "L. 732-24", "L. 732-63"),
    "msa_salaries": ("L. 722-20", "L. 742-3"),
    "sncf": ("2008-639", "2018-515"),
    "ratp": ("2023-270",),
    "cnieg": ("2004-803", "2023-270"),
    "banque_de_france": ("2007-262", "2023-270"),
    "crpcen": ("12 juillet 1937", "2023-270"),
    "fspoeie": ("67-711", "2004-1056"),
    "crpn": ("R. 6527-22",),
    "cavimac": ("L. 382-15",),
    "opera_de_paris": ("68-382",),
    "comedie_francaise": ("68-960",),
    "seita": ("62-766", "84-603"),
    "regies_ferroviaires_outre_mer": ("93-1150", "L. 134-3"),
    "prefecture_haut_rhin": ("17 novembre 2006",),
    "polynesie_milieu_rural": ("79-20", "94-6", "94-1146"),
    "chemin_fer_franco_ethiopien": ("77-770",),
    "ircec_raap": ("62-420",),
    "ircec_racd": ("64-226",),
    "ircec_racl": ("61-1304",),
    "cafat_nouvelle_caledonie": ("99-209",),
    "cssm_mayotte": ("87-175", "2002-411"),
    "msa_rco": ("L. 732-56",),
    "cnbf_complementaire": ("L. 654-1",),
    "asv_conventionnes": ("72-968",),
    "cps_polynesie": ("2004-192", "87-11"),
    "cps_polynesie_tranche_b": ("2004-192", "95-180"),
}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_fiche_cite_les_textes_de_ce_qu_elle_affirme():
    _, corps = rendre("/regimes")
    for c in (*CAISSES, *SECTIONS, *CCSS, *PROPRES, *COMPLEMENTAIRES):
        fiche = _fiche(corps, c.ident)
        textes = re.search(r'<p class="caisse-textes">(.*?)</p>', fiche, re.S)
        assert textes, c.ident
        assert len(re.findall(r'<a href="https://www\.legifrance\.gouv\.fr/', textes.group(1))) >= 1, c.ident
        for reference in TEXTES_DES_FICHES.get(c.ident, ()):
            assert reference in textes.group(1), (c.ident, reference)


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_carte_dit_que_ses_bulles_sont_les_caisses_qui_ont_une_fiche():
    # Gilles, 7 décembre 2026 : « Pourquoi je ne vois que 18 points ? » La
    # carte ne montre que les caisses qui ont une fiche ; les organismes
    # sont dans la liste plus bas, et la carte doit le dire, avec un lien.
    _, corps = rendre("/regimes")
    texte = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corps))
    fiches = len(TOUTES)
    # Le 8 décembre 2026, les dix-neuf derniers ont la leur : la carte n'a
    # plus de pastille. 105 depuis le 25 décembre 2026 : quatre régimes que nous
    # n'avions pas, trois que deux fiches réunissaient à tort, et les caisses de
    # retraite supplémentaire, quatre de métier et deux fermées. 107 le 26 : les
    # transports lyonnais, le chemin de fer de La Mure et l'ancien régime local
    # d'Alsace-Moselle entrent ; les cantonniers sortent, dont plus personne ne
    # verse les pensions. 110 le 28 : le personnel de l'Assemblée de l'Union
    # française et les délégués de l'Assemblée algérienne, que l'Assemblée
    # nationale paie encore, puis l'entraide de la Sacem.
    assert fiches == 110
    assert 'class="autres-regimes"' not in corps and "autres, sans fiche" not in texte
    # 76 depuis le 7 décembre 2026 : la CANSSM entre, l'Urssaf et la CFE,
    # qui ne servent aucune pension, sortent. 79 depuis le 23 décembre 2026 :
    # chaque assemblée a deux caisses, celle de ses élus et celle de son
    # personnel, au lieu d'un organisme pour toutes. 87 le 25 : la caisse des
    # Journaux officiels, celles des pilotes maritimes, et les six des retraites
    # supplémentaires. 88 le 28 : la Sacem, pour l'entraide de ses membres.
    assert "88 organismes" in texte
    tete = corps[:corps.index('class="carte-des-caisses"')]
    assert 'toutes-les-caisses-depliant"' in tete


#: Le régime de chaque bulle, et la caisse qui le gère selon le référentiel
#: des gestionnaires (Gilles, 7 décembre 2026 : des régimes, chacun avec sa
#: caisse).
CAISSE_DE_CHAQUE_BULLE = {
    "cnav": "la Cnav", "agirc_arrco": "Fédération Agirc-Arrco", "fpe": "le SRE (DGFiP)",
    "cnracl": "CNRACL", "ircantec": "Ircantec", "rafp": "ERAFP", "rci": "CPSTI",
    "cnavpl": "CNAVPL", "cnbf": "CNBF", "msa_exploitants": "MSA",
    "msa_salaries": "MSA", "sncf": "CPRPF", "ratp": "CRP RATP",
    "cnieg": "CNIEG", "enim": "ENIM", "crpcen": "CRPCEN",
    # La Caisse des dépôts liquide et paie pour la Banque (décret n° 2007-262,
    # article 1er, depuis 2016).
    "banque_de_france": "la Caisse des dépôts",
    # La caisse des mines est la CANSSM (constat du 7 décembre 2026).
    "mines": "CANSSM",
    # Les complémentaires des libéraux (Gilles, 7 décembre 2026 : tous les
    # régimes traités de la même façon), chacune gérée par sa section.
    "cipav": "Cipav", "carmf": "CARMF", "carpimko": "CARPIMKO", "cavp": "CAVP",
    "carcdsf": "CARCDSF", "cavamac": "CAVAMAC", "cavec": "CAVEC", "cprn": "CPRN",
    "carpv": "CARPV", "cavom": "CAVOM",
    # Les régimes spéciaux qui suivent (7 décembre 2026) : le FSPOEIE, que la
    # Caisse des dépôts gère pour l'État, et quatre caisses à elles.
    "fspoeie": "la Caisse des dépôts", "crpn": "CRPN", "cavimac": "CAVIMAC",
    "opera_de_paris": "CROPERA", "comedie_francaise": "CRPCF",
    # Les régimes fermés (7 décembre 2026) : l'APC paie pour l'État les
    # pensions de la SEITA (arrêté du 9 mai 1995) ; l'État gère les régies
    # depuis le décret n° 93-1150 ; la CRCFE, par la Caisse des dépôts.
    "seita": "APC", "regies_ferroviaires_outre_mer": "l'État",
    "chemin_fer_franco_ethiopien": "CRCFE",
    # Les régimes que comptent leurs caisses (7 décembre 2026).
    "ircec_raap": "IRCEC", "ircec_racd": "IRCEC", "ircec_racl": "IRCEC",
    "cafat_nouvelle_caledonie": "CAFAT", "cssm_mayotte": "CSSM",
    "asv_conventionnes": "CARMF",
    # La Caisse de prévoyance sociale de Polynésie française (7 décembre 2026).
    "cps_polynesie": "CPS", "cps_polynesie_tranche_b": "CPS",
    # Les régimes que la liste n'avait pas, ou réunissait à tort (25 décembre
    # 2026). La caisse de la SNCF sert les pensions des chemins de fer
    # d'Afrique du Nord, celle de la RATP celles des transports urbains de
    # Tunisie et du Maroc (projet annuel de performances 2023, p. 35).
    "polynesie_milieu_rural": "CPS", "prefecture_haut_rhin": "la Caisse des dépôts",
    "chemins_fer_afrique_nord": "CPRPF", "transports_urbains_afrique_nord": "CRP RATP",
    # Les complémentaires que compte la DREES (7 décembre 2026).
    "msa_rco": "MSA", "cnbf_complementaire": "CNBF",
    # Les caisses des deux assemblées, une par règlement (23 décembre 2026).
    "deputes": "l'Assemblée nationale", "senateurs": "le Sénat",
    "personnel_assemblee_nationale": "l'Assemblée nationale", "personnel_senat": "le Sénat",
    # Les caisses de retraite supplémentaire (25 décembre 2026).
    "carco": "CARCO", "orpesc": "ORPESC",
}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_bulle_est_un_regime_et_nomme_sa_caisse():
    _, corps = rendre("/regimes")
    carte = corps[corps.index('class="carte-des-caisses"'):]
    carte = carte[:carte.index("</div>\n</div>") if "</div>\n</div>" in carte else len(carte)]
    for ident, caisse in CAISSE_DE_CHAQUE_BULLE.items():
        bulle = carte[carte.index(f'data-vers="caisse-{ident}"'):]
        bulle = bulle[:bulle.index("</a>")]
        assert f"gestion : {caisse}" in html.unescape(bulle), (ident, bulle)
    # Gilles, 7 décembre : la bulle de la Cnav est un régime, le régime général.
    bulle = carte[carte.index('data-vers="caisse-cnav"'):]
    assert bulle[bulle.index(">") + 1:].startswith("<span><b>Régime général</b><small>")


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_carte_montre_tous_les_regimes_qui_servent_encore_des_pensions():
    # Gilles, 7 décembre 2026 : « Il faudrait tous les régimes qui servent
    # encore des pensions. » Ceux de l'inventaire sans date d'extinction : les
    # régimes des fiches en bulle, les autres en pastille, chacun une fois.
    import json
    paquet = json.loads((DONNEES.parent / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    lignes = paquet["inventaire"]
    # Les cotisants de solidarité agricoles n'ont pas de régime : la cotisation
    # du code rural, L. 731-23, est due par ceux qui restent sous le seuil
    # d'affiliation de L. 722-5, et ne verse aucune pension.
    vivants = {l["code"] for l in lignes if l.get("extinction") is None} - {"cotisants_solidarite"}
    _, corps = rendre("/regimes")
    carte = corps[corps.index('class="carte-des-caisses"'):]
    carte = carte[:carte.index('id="caisse-')]
    montres = re.findall(r'data-regime="([a-z0-9_]+)"', carte)
    assert sorted(montres) == sorted(vivants)
    # Une seule règle de compte (22 décembre 2026) : la page, la liste et le
    # document comptent les régimes qui ont une fiche, et ce sont ceux-là.
    assert regimes_des_fiches(DONNEES) == vivants


# -- Le nom, le titre et les familles (Gilles, 22 décembre 2026) --------------
#
# « D'accord sur les quatre » : la page s'appelle « Les régimes de retraite »,
# son titre compte des fiches et dit ce qu'elles sont, et chacune se range dans
# une famille du simulateur (note de décision 0010).

#: Ce que ne sont pas des régimes en cours, relevé fiche à fiche le 8 décembre
#: 2026, corrigé le 22 : l'ex-SEITA et les chemins de fer secondaires n'ont plus
#: de cotisant, le personnel de la CANSSM en a encore.
ROLES = {
    # Fermés, sans autre avenir que leurs dernières pensions.
    "ferme": {
        "assemblee_union_francaise", "seita", "chemins_fer_secondaires", "crfm_mayotte", "crfom",
        "fonctionnaires_algerie_maroc_tunisie", "ortf", "regies_ferroviaires_outre_mer",
        "chemin_fer_franco_ethiopien", "crcgmf", "sudac",
        "caisses_locales_alsace_moselle", "elus_locaux_avant_1992",
        # Le 25 décembre 2026 : trois que deux fiches réunissaient, et le régime
        # rural de Polynésie, fermé en 1995.
        "chemins_fer_afrique_nord", "transports_urbains_afrique_nord", "prefecture_haut_rhin",
        "polynesie_milieu_rural",
        # Le même jour, des caisses d'entreprise ou de métier, au-dessus de la
        # complémentaire : elles ont fermé, et versent encore.
        "caisses_entreprise_fermees", "orpesc",
        # Le même jour encore : l'électricité et le gaz d'Afrique du Nord entrent,
        # les entrepreneurs du bâtiment sortent, leurs points devenus ceux du RCI.
        "electricite_gaz_afrique_nord",
        # Le 26 décembre 2026 : deux réseaux que la loi de 1922 avait laissés à
        # leurs caisses, une cinquantaine de pensions en 2023.
        "transports_lyonnais", "chemin_fer_la_mure",
        # Le même jour : les titulaires des ports de Bordeaux, du Havre et de
        # Marseille, au régime général depuis 1952, 1962 et 1959.
        "ports_autonomes_titulaires",
        # Le 28 décembre 2026 : deux assemblées disparues, dont l'Assemblée
        # nationale paie encore les anciens agents et les anciens élus.
        "personnel_union_francaise", "assemblee_algerienne"},
    # Une affiliation : la pension vient d'un autre régime.
    "renvoi": {"caisse_francais_etranger", "micro_entrepreneurs", "elus_locaux_ircantec",
               "parlement_europeen"},
    # Un étage, une section ou un barème d'un autre régime.
    "part": {
        "crpnpac_tranche_2", "cps_polynesie_tranche_b", "cprn_section_b",
        "ircec_raap_taux_amenage", "cancava_avant_1973", "organic_avant_1973",
        "arrco_cultes", "carcom", "regimes_professionnels_integres",
        # Le 26 décembre 2026 : le régime général sert encore ses pensions, à ses
        # propres règles (code de la sécurité sociale, L. 357-1).
        "regime_local_alsace_moselle"},
    # Une prestation à côté de la retraite. Le 28 décembre 2026, l'allocation que la
    # Sacem verse à ses membres : ni la loi ni un accord ne l'imposent au métier.
    "prestation": {"sapeurs_pompiers_volontaires", "retrep", "atc_icna", "sacem_entraide"},
}

#: Les fiches dont la famille n'est celle d'aucun de leurs statuts : les cas que
#: Gilles a voulus à part, chacun disant sa raison dans son fichier.
FAMILLES_D_EXCEPTION = {"ircec_raap", "ircec_raap_taux_amenage", "ircec_racd", "ircec_racl",
                        "fonctionnaires_pacifique"}


def _une_ligne(code: str) -> str:
    return _texte(code).replace("\u00a0", " ").replace("\u202f", " ").strip()


def test_chaque_fiche_qui_n_est_pas_un_regime_en_cours_dit_ce_qu_elle_est():
    lus: dict[str, set] = {}
    for bulle in bulles(DONNEES).values():
        lus.setdefault(bulle.get("role"), set()).add(bulle["regime"])
    en_cours = lus.pop(None)
    assert lus == ROLES
    # Les Journaux officiels et les pilotes maritimes, le 25 décembre 2026.
    assert {"journaux_officiels", "pilotes_maritimes"} <= en_cours
    # Et les quatre caisses de métier où l'employeur doit cotiser.
    assert {"kerialis", "carco", "cpcea_retraite_supplementaire",
            "ccpma_retraite_supplementaire"} <= en_cours
    # Et le régime des notaires d'Alsace-Moselle, que la CPRN gère à part.
    assert "cprn_colmar_metz" in en_cours
    assert len(en_cours) == 67


def test_un_regime_ferme_n_a_plus_de_cotisant(caisses):
    # Le critère du titre : quand la source compte les cotisants, zéro fait un
    # régime fermé, et un seul cotisant l'exclut ; sauf où personne n'a jamais
    # cotisé, et où l'on acquiert encore des droits.
    for ident, bulle in bulles(DONNEES).items():
        cotisants = caisses[ident]["cotisants"]
        if ident in SANS_COTISATION:
            assert cotisants == 0 and bulle.get("role") is None, ident
        elif cotisants is not None and bulle.get("role") in (None, "ferme"):
            assert (cotisants == 0) == (bulle.get("role") == "ferme"), ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_le_titre_compte_les_fiches_et_dit_ce_qu_elles_sont():
    _, corps = rendre("/regimes")
    titre = _une_ligne(re.sub(r"</?span[^>]*>", "", re.search(
        r"<h1>(.*?)</h1>", corps, re.S).group(1)))
    assert titre == ("110 fiches : 67 régimes, 25 régimes fermés qui versent leurs "
                     "dernières pensions et 18 fiches annexes.")
    assert "servent encore des pensions" not in _une_ligne(corps)


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_page_du_site_compte_les_memes_regimes():
    # 25 décembre 2026 : l'accueil annonçait 127 régimes, dont 89 calculés,
    # quand la page des régimes en comptait 63. Les 127 sont les lignes de
    # l'inventaire, régimes disparus compris ; les 89, celles que le simulateur
    # calcule, disparus et parts de régime compris. Le site n'en donne plus
    # qu'un compte, celui des régimes en cours.
    en_cours = {bulle["regime"] for bulle in bulles(DONNEES).values()
                if not bulle.get("role")}
    calcules = {ligne.code for ligne in charger_inventaire(DONNEES)
                if ligne.couverture in ("modelise", "partiel")}
    assert (len(en_cours), len(en_cours & calcules)) == (67, 58)
    pages = {chemin: _une_ligne(rendre(chemin)[1]) for chemin in module("pages").TITRES}
    assert ("Ce site en recense 67 et en calcule 58 ; 25 autres, fermés, versent leurs "
            "dernières pensions.") in pages["/"]
    assert "et les règles de 67 régimes" in pages["/"]
    assert ("67 Régimes recensés dont 58 calculés, un par un ; 25 autres, fermés, versent "
            "leurs dernières pensions") in pages["/methode"]
    # Le seul endroit où les 89 se lisent encore dit de quoi ils sont faits.
    assert ("Le simulateur calcule 58 des 67 régimes en cours. Il garde aussi les règles de "
            "23 régimes fermés ou disparus et de 9 parts de régime") in pages["/methode"]
    # Aucune page n'en compte d'autres : « 89 barèmes », « 86 régimes sur 89 ».
    for chemin, texte in pages.items():
        comptes = set(re.findall(r"(\d+) (?:régimes|barèmes)\b", texte, re.I))
        assert comptes <= {"67", "58", "25", "24", "23"}, (chemin, comptes)


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_fiche_nomme_son_gestionnaire_et_son_role():
    _, corps = rendre("/regimes")
    phrases = {"ferme": "Régime fermé", "renvoi": "Fiche annexe", "part": "Fiche annexe",
               "prestation": "Fiche annexe"}
    for ident, bulle in bulles(DONNEES).items():
        fiche = _une_ligne(_fiche(corps, ident).split("Qui paie pour qui")[0])
        assert "Géré par : " in fiche, ident
        for role, phrase in phrases.items():
            attendu = phrases.get(bulle.get("role")) == phrase
            assert (phrase in fiche) == attendu, (ident, role)
    for ident, caisse in CAISSE_DE_CHAQUE_BULLE.items():
        fiche = _une_ligne(_fiche(corps, ident).split("Qui paie pour qui")[0])
        assert caisse in fiche.split("Géré par : ")[1], (ident, fiche)
    # L'opérateur aussi, comme dans l'inventaire : la Caisse des dépôts.
    cnracl = _une_ligne(_fiche(corps, "cnracl").split("Qui paie pour qui")[0])
    assert "gestion confiée à : Caisse des dépôts et consignations" in cnracl


def test_chaque_fiche_est_dans_une_famille_de_ses_statuts():
    affiliations = Affiliations(DONNEES)
    statuts = {ligne.code: ligne.statuts for ligne in charger_inventaire(DONNEES)}
    ecarts = set()
    for bulle in bulles(DONNEES).values():
        assert bulle["famille"] in FAMILLES_STATUT, bulle["regime"]
        familles = {affiliations.famille(s) for s in statuts[bulle["regime"]]}
        if familles and bulle["famille"] not in familles:
            ecarts.add(bulle["regime"])
    assert ecarts == FAMILLES_D_EXCEPTION
    motives = {fiche["code"] for _, fiche in fichiers_de_regimes(DONNEES)
               if (fiche.get("caisse") or {}).get("raison_de_la_famille")}
    assert motives == ecarts
    # Sans statut au simulateur, la population de la fiche décide.
    familles = {b["regime"]: b["famille"] for b in bulles(DONNEES).values()}
    for elus in ("parlement_europeen", "elus_locaux_avant_1992", "elus_pacifique",
                 "assemblee_union_francaise", "assemblee_algerienne"):
        assert familles[elus] == "elus", elus
    assert familles["personnel_union_francaise"] == "public"


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_carte_range_les_fiches_comme_le_menu_du_simulateur():
    _, corps = rendre("/regimes")
    carte = corps[corps.index('class="carte-des-caisses"'):corps.index('id="caisse-')]
    assert [_une_ligne(t) for t in re.findall(r"<h2>(.*?)</h2>", carte)] == \
        list(FAMILLES_STATUT.values())
    # Les fiches suivent l'ordre des bulles.
    assert re.findall(r'data-vers="caisse-([a-z0-9_]+)"', carte) == \
        re.findall(r'id="caisse-([a-z0-9_]+)"', corps)


# -- Une fiche pour chaque régime (Gilles, 7 décembre 2026) -------------------
#
# « Pourquoi 71 régimes sans fiche ? J'aimerais que tous les régimes soient
# traités de la même façon. » Les fiches ne venaient que du COR, qui suit dix-
# huit régimes. Les complémentaires des dix sections de la CNAVPL ont les
# leurs, avec les cotisants et les allocataires de droit direct de leur
# section, du recueil statistique 2025 de la CNAVPL (p. 33, exercice 2025).


def test_chaque_complementaire_liberale_a_sa_fiche_et_ses_effectifs(caisses):
    # Quatre caisses comptent ceux de leur complémentaire. La CARMF : 127 260
    # cotisants et 93 692 retraités au 1er juillet 2025 (son rapport d'activité
    # 2025). La CAVEC : 22 399 cotisants, dont 30 % de salariés, et 12 589
    # retraités fin 2025 (sa brochure de janvier 2026, p. 10). La CAVAMAC :
    # 12 452 agents, et 18 814 allocataires de droits propres fin 2025 (ses
    # statistiques en ligne). La CARPV : 12 239 cotisants et 5 095 allocataires
    # de droit direct (son rapport d'activité 2025, p. 8).
    attendus = {  # fiche : (cotisants, allocataires) de l'exercice 2025, p. 33
        "cipav": (168_613, 131_349), "carmf": (127_260, 93_692),
        "carpimko": (253_961, 89_356), "cavp": (27_586, 29_829),
        "carcdsf": (49_572, 26_749), "cavamac": (12_452, 18_814),
        "cavec": (22_399, 12_589), "cprn": (12_210, 5_554),
        "carpv": (12_239, 5_095), "cavom": (3_923, 3_115),
    }
    assert {s.ident for s in SECTIONS} == set(attendus)
    for ident, (cotisants, retraites) in attendus.items():
        c = caisses[ident]
        assert (c["cotisants"], c["retraites"], c["annee"]) == (cotisants, retraites, 2025), ident
        assert c["source"] == "CNAVPL", ident
        # Ce que le COR ne publie pas pour elles n'est pas inventé.
        assert c["financement"] is None and c["comptes"] is None, ident
        assert c["reserves"] is None and c["historique_reserves"] is None, ident
        d = c["demographie"]
        assert d["annees"][-1] == 2025, ident
        # Une suite sans trou : la CARCDSF de 1950 précède un saut à 1985.
        assert d["annees"] == list(range(d["annees"][0], 2026)), ident
    # Le point des barèmes de 2026, là où le prix et la valeur sont publiés.
    assert caisses["carmf"]["point"] == {"prix": 1723.003472, "valeur": 77.14, "appel": 1.0}
    assert caisses["cipav"]["point"] == {"prix": 47.4, "valeur": 2.89, "appel": 1.0}
    assert caisses["cavp"]["point"] is None


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_fiche_d_une_complementaire_liberale_dit_ce_qu_elle_sait_et_ce_qui_manque():
    _, corps = rendre("/regimes")
    for s in SECTIONS:
        fiche = _texte(_fiche(corps, s.ident)).replace("\u00a0", " ").replace("\u202f", " ")
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in _fiche(corps, s.ident), (s.ident, rang)
        assert "en 2025" in fiche, s.ident
        assert "recueil statistique de la CNAVPL" in fiche, s.ident
        assert "projection du COR" not in fiche, s.ident
        assert "pas encore relevé" in fiche, s.ident
        assert "Aucune réserve" not in fiche, s.ident
        textes = re.search(r'<p class="caisse-textes">(.*?)</p>', _fiche(corps, s.ident), re.S)
        assert textes and "legifrance.gouv.fr" in textes.group(1), s.ident
    # Cipav, avec ses micro-entrepreneurs (recueil 2025, p. 33) : 168 613 +
    # 183 942 cotisants pour 131 349 + 55 713 retraités, soit 1,9.
    cipav = _texte(_fiche(corps, "cipav")).replace("\u00a0", " ").replace("\u202f", " ")
    assert "352 555 cotisants pour 187 062 retraités, soit 1,9" in cipav
    # CARMF : 127 260 cotisants pour 93 692 retraités, soit 1,4 ; 100 €
    # cotisés rapportent 100 / 1 723,003472 × 77,14 = 4,48 € par an.
    carmf = _texte(_fiche(corps, "carmf")).replace("\u00a0", " ").replace("\u202f", " ")
    assert "1,4 cotisant pour un retraité" in carmf and "4,48 €" in carmf
    # CAVAMAC : 12 452 cotisants pour 18 814 allocataires, un pour 1,5.
    assert "cotisant pour 1,5 retraités" in _texte(_fiche(corps, "cavamac"))
    # La courbe reste celle de la base, et la fiche le dit.
    for ident in ("carmf", "cavec", "cavamac", "carpv"):
        assert "Courbe : cotisants et allocataires de droit direct de la section au régime " \
            "de base" in _texte(_fiche(corps, ident)), ident


# -- Les régimes spéciaux suivants (7 décembre 2026) ----------------------------
#
# Le FSPOEIE et la CRPN sont aux compléments du COR de juin 2024 comme les
# dix-huit premières : ils ont leur fiche entière. La Cavimac, l'Opéra et la
# Comédie-Française n'y sont pas : leurs cotisants et leurs bénéficiaires
# viennent du tableau 1 du chapitre 4 du rapport à la Commission des comptes
# de la Sécurité sociale (octobre 2024, octobre 2025, mai 2026).


def test_le_fspoeie_et_la_crpn_ont_leur_fiche_du_cor(caisses):
    # Leurs effectifs sont dans test_chiffres_observes.py. Les réserves de la
    # CRPN font 5,1 milliards fin 2025, 70 mois de pensions.
    assert caisses["crpn"]["reserves"] == {"montant_md": 5.1, "mois": 70}
    # Le FSPOEIE vit de la subvention de l'État : 76,7 % de ses ressources.
    assert caisses["fspoeie"]["financement"]["etat"] == pytest.approx(0.767, abs=5e-4)
    assert caisses["fspoeie"]["source"] == caisses["crpn"]["source"] == "COR"


def test_les_regimes_de_la_commission_des_comptes_ont_leur_fiche(caisses):
    # La Cavimac a ses retraités de droit direct à l'enquête de la DREES, qui
    # s'arrête à 2024 : test_chiffres_observes.py.
    cavimac = caisses["cavimac"]
    assert cavimac["source"] == "CCSS"
    assert cavimac["demographie"] == {
        "annees": [2023, 2024], "cotisants": [17_383, 17_683], "retraites": [30_623, 28_968]}
    attendus = {  # fiche : (bénéficiaires vieillesse, cotisants) 2023, 2024, 2025
        "opera_de_paris": ((1_909, 1_817), (1_930, 1_769), (1_959, 1_787)),
        "comedie_francaise": ((445, 347), (443, 352), (448, 352)),
        # Les régimes fermés : plus aucun cotisant (zéro en 2023, case vide
        # ensuite, que le fichier porte 0).
        "seita": ((6_955, 0), (6_102, 0), (6_131, 0)),
        # La préfecture du Haut-Rhin, « PREF HR », aux mêmes tableaux : octobre
        # 2024, p. 149 ; octobre 2025, p. 143 ; octobre 2026, p. 155.
        "prefecture_haut_rhin": ((2, 0), (1, 0), (1, 0)),
    }
    assert {r.ident for r in CCSS} == {*attendus, "cavimac"}
    for ident, annees in attendus.items():
        c = caisses[ident]
        assert (c["retraites"], c["cotisants"], c["annee"]) == (*annees[-1], 2025), ident
        assert c["source"] == "CCSS", ident
        assert c["demographie"] == {
            "annees": [2023, 2024, 2025],
            "cotisants": [a[1] for a in annees],
            "retraites": [a[0] for a in annees],
        }, ident
        assert c["financement"] is None and c["comptes"] is None, ident
        assert c["reserves"] is None and c["point"] is None, ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_fiche_d_un_regime_de_la_commission_des_comptes_dit_sa_source():
    _, corps = rendre("/regimes")
    for r in CCSS:
        fiche = _texte(_fiche(corps, r.ident)).replace("\u00a0", " ").replace("\u202f", " ")
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in _fiche(corps, r.ident), (r.ident, rang)
        if r.ident == "cavimac":
            assert "observés en 2024" in fiche and "Comptes de la Sécurité sociale" in fiche
        else:
            # « observé », au singulier, quand il ne reste qu'un bénéficiaire.
            assert re.search(r"observés? en 2025", fiche), r.ident
            assert "Commission des comptes de la Sécurité sociale" in fiche, r.ident
        assert "pas encore relevé" in fiche, r.ident
        # Ce qui ne vaut que pour les libéraux ne se lit pas ailleurs.
        assert "caisses de libéraux" not in fiche, r.ident
        assert "projection du COR" not in fiche, r.ident


# -- Les régimes fermés (7 décembre 2026) -------------------------------------
#
# L'ex-SEITA, les régies ferroviaires d'outre-mer et le chemin de fer franco-
# éthiopien n'ont plus de cotisant : la fiche le dit, au lieu de diviser par
# zéro, et dit qui paie à la place.

@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_fiche_d_un_regime_ferme_dit_qu_il_n_a_aucun_cotisant():
    _, corps = rendre("/regimes")
    for ident in FERMES:
        fiche = _texte(_fiche(corps, ident)).replace("\u00a0", " ").replace("\u202f", " ")
        assert "aucun cotisant" in fiche, ident
        assert "Infinity" not in fiche and "NaN" not in fiche, ident
        assert "pas encore relevé" not in fiche.split("Combien de cotisants")[0] \
            .split("D'où vient son argent")[1].split("réserves")[0], ident
    # SEITA, mai 2026 : 6 131 bénéficiaires en 2025, aucun cotisant ; l'État
    # paie, au programme 195 de son budget.
    seita = _texte(_fiche(corps, "seita")).replace("\u00a0", " ").replace("\u202f", " ")
    assert "6 131 bénéficiaires observés en 2025" in seita
    assert "programme 195" in seita
    # Les deux chemins de fer, à leurs rapports annuels de 2025 : deux pensions
    # d'anciens agents et vingt-neuf réversions à l'outre-mer ; que des
    # réversions, depuis 2021, au franco-éthiopien.
    regies = _une_ligne(_fiche(corps, "regies_ferroviaires_outre_mer"))
    for attendu in ("Pas de réserves : la Cnav", "31 bénéficiaires observés en 2025",
                    "362 en 2002, 31 en 2025, dont deux seulement"):
        assert attendu in regies, attendu
    ethiopien = _une_ligne(_fiche(corps, "chemin_fer_franco_ethiopien"))
    for attendu in ("2 bénéficiaires observés en 2025", "14 pensionnés en 2014, 2 en 2025",
                    "Depuis 2021", "Presque pas de réserves : 3 300 euros"):
        assert attendu in ethiopien, attendu


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_les_regimes_que_l_assemblee_paie_encore_comptent_leurs_beneficiaires():
    # Rapport des Questeurs sur les comptes de 2025, p. 48, 85 et 86. La fiche de
    # l'Union française écrivait que ses pensions, « aucun rapport ne [les] compte ».
    _, corps = rendre("/regimes")
    for ident, nombre in (("assemblee_union_francaise", 17), ("personnel_union_francaise", 13),
                          ("assemblee_algerienne", 2)):
        fiche = _une_ligne(_fiche(corps, ident))
        assert f"{nombre} bénéficiaires observés en 2025" in fiche, ident
        assert "rapports des Questeurs sur les comptes de l'Assemblée nationale" in fiche, ident
        assert "Géré par : l'Assemblée nationale" in fiche, ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_bulle_d_un_petit_regime_compte_ses_retraites_un_a_un():
    # 448 retraités à la Comédie-Française, 2 au chemin de fer franco-
    # éthiopien : « 0 k » les effaçait.
    _, corps = rendre("/regimes")
    carte = corps[corps.index('class="carte-des-caisses"'):]
    for ident, effectif in (("comedie_francaise", "448 bénéficiaires"),
                            ("chemin_fer_franco_ethiopien", "2 bénéficiaires"),
                            ("seita", "6 k bénéficiaires")):
        bulle = carte[carte.index(f'data-vers="caisse-{ident}"'):]
        bulle = _texte(bulle[:bulle.index("</a>")]).replace("\u00a0", " ").replace("\u202f", " ")
        assert effectif in bulle, (ident, bulle)


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_le_graphique_d_un_petit_regime_compte_en_personnes():
    # En milliers, le chemin de fer franco-éthiopien lisait « 0,0 » trois
    # années de suite, pour 3, 2 et 2 bénéficiaires fin 2023, 2024 et 2025 ; et
    # jusqu'à dix mille, une décimale effaçait l'année : « 1,3 » pour les
    # 1 338 contrôleurs aériens de 2022 et les 1 285 de 2023.
    _, corps = rendre("/regimes")
    for ident, titre, lignes in (
            ("chemin_fer_franco_ethiopien", "Bénéficiaires (personnes)",
             "2023 0 3 2024 0 2 2025 0 2"),
            ("atc_icna", "Allocataires (personnes)",
             "2022 1 338 2023 1 285 2024 1 166 2025 1 074"),
            ("seita", "Bénéficiaires (personnes)", "2023 0 6 955 2024 0 6 102 2025 0 6 131")):
        fiche = _une_ligne(_fiche(corps, ident))
        assert titre in fiche, ident
        assert lignes in fiche, ident
    # Passé dix mille, les milliers se lisent mieux.
    assert "Cotisants (milliers)" in _une_ligne(_fiche(corps, "crpcen"))


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_un_seul_pensionne_s_ecrit_au_singulier():
    # La préfecture du Haut-Rhin n'a plus qu'un bénéficiaire en 2025 (Comptes de
    # la Sécurité sociale, octobre 2026, p. 155) : la fiche écrivait
    # « 1 bénéficiaires observés ».
    _, corps = rendre("/regimes")
    fiche = _une_ligne(_fiche(corps, "prefecture_haut_rhin"))
    assert " 1 bénéficiaire observé en 2025" in fiche
    bulle = corps[corps.index('data-vers="caisse-prefecture_haut_rhin"'):]
    assert "1 bénéficiaire gestion" in _une_ligne(bulle[:bulle.index("</a>")])
    assert not re.search(r"(?<!,)\b1 (bénéficiaires|pensionnés|retraités|pensions)\b", _une_ligne(corps))


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_des_cotisants_inconnus_ne_font_pas_une_courbe_a_zero():
    # Les anciens sénateurs : le Sénat compte ses pensionnés fin 2024 et fin
    # 2025 (rapport r25-628, § 7.2), ses cotisants jamais. Une courbe à zéro
    # dirait qu'il n'y en a aucun.
    _, corps = rendre("/regimes")
    fiche = _une_ligne(_fiche(corps, "senateurs"))
    assert "Pensionnés, de 2024 à 2025" in fiche
    assert "Cotisants et pensionnés, de" not in fiche
    assert "2024 757 2025 746" in fiche


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_aucun_trait_ne_relie_deux_sources_qui_ne_comptent_pas_pareil(caisses):
    # Les salariés de Polynésie : le COSR les compte de 2003 à 2020 (77 178
    # cotisants la dernière année), la CPS fin 2023 (71 142) ; or la CPS écrit
    # que ses cotisants montent, de 65 140 en 2021 à 71 142. Un trait de l'un à
    # l'autre dessinerait une baisse que personne n'a comptée.
    for ident, annees in (("cps_polynesie", range(2003, 2021)),
                          ("cps_polynesie_tranche_b", range(2003, 2021)),
                          ("polynesie_milieu_rural", range(2016, 2021))):
        assert caisses[ident]["annee"] == 2023, ident
        assert caisses[ident]["demographie"]["annees"] == list(annees), ident
    _, corps = rendre("/regimes")
    fiche = _une_ligne(_fiche(corps, "cps_polynesie"))
    assert "Cotisants et retraités, de 2003 à 2020" in fiche
    # La fiche nomme les deux sources, et dit qu'elles ne se suivent pas.
    assert "rapport annuel 2023 de la CPS" in fiche and "COSR" in fiche
    assert "ne se suivent pas" in fiche
    # Un trou d'une même source, lui, se franchit : les buralistes de 2022 et
    # de 2025, aux deux projets annuels de performances qui les comptent.
    assert caisses["gerants_debits_tabac"]["demographie"]["annees"] == [2022, 2025]


# -- Les régimes que comptent leurs caisses (7 décembre 2026) -----------------
#
# Les trois complémentaires de l'IRCEC, la CAFAT et la CSSM : ni le COR ni la
# Commission des comptes ne les comptent ; leurs effectifs viennent du rapport
# de leur caisse (``effectifs_caisses_propres.csv``), et la fiche dit ce qui
# manque, avec la source cherchée.

def test_les_regimes_que_comptent_leurs_caisses_ont_leur_fiche(caisses):
    attendus = {  # fiche : source, {année : (cotisants, retraités)} de la courbe
        # IRCEC, baromètres des rapports d'activité 2023 et 2024, rapport 2025
        # (p. 18 à 23) : cotisants hors taxés d'office, retraités de droits
        # propres (2025, RAAP : 29 309 retraités, dont 2 456 de droits dérivés).
        "ircec_raap": ("IRCEC", {2023: (47_198, 20_236), 2024: (47_440, 23_355),
                                 2025: (47_972, 29_309 - 2_456)}),
        "ircec_racd": ("IRCEC", {2023: (27_313, 6_909), 2024: (29_438, 7_692),
                                 2025: (27_403, 9_396 - 837)}),
        "ircec_racl": ("IRCEC", {2023: (7_255, 2_839), 2024: (8_210, 3_075),
                                 2025: (8_846, 3_928 - 564)}),
        # CAFAT, rapport d'activité 2025 : les salariés du « Rapport
        # démographique » ; de « La répartition des pensionnés », ceux qui
        # n'ont que leur retraite, plus ceux qui ont aussi une réversion.
        "cafat_nouvelle_caledonie": ("CAFAT", {2023: (76_253, 33_592 + 2_937),
                                               2024: (64_488, 34_241 + 3_024),
                                               2025: (63_574, 35_028 + 3_107)}),
        # CSSM, rapport d'activité 2024, p. 36 : « dont 3 579 retraités de
        # droits propre et de pension de réversion » ; pas de cotisants.
        "cssm_mayotte": ("CSSM", {2024: (None, 3_579)}),
        # L'ASV des médecins, au 1er juillet (CARMF, rapports du directeur
        # 2022 et 2023, rapports d'activité 2024 et 2025) : cotisants, les
        # médecins conventionnés de secteur 1 et 2 ; retraités, les seuls
        # médecins, sans les conjoints survivants (2025 : 23 015).
        "asv_conventionnes": ("CARMF", {2022: (92_020 + 30_935, 83_840),
                                        2023: (90_535 + 31_854, 87_859),
                                        2024: (89_735 + 33_027, 91_553),
                                        2025: (90_261 + 34_461, 94_862)}),
        # La CPS de Polynésie, tranches A et B, au rapport public annuel 2021
        # du COSR de Polynésie française (source CPS 2021) : « Cotisants » et
        # « Pensions directes » du tableau de la tranche A (p. 28), et du
        # tableau de la tranche B (p. 30), de 2003 à 2020.
        "cps_polynesie": ("CPS", dict(zip(range(2003, 2021), zip(
            (76_209, 77_875, 79_124, 81_417, 84_721, 82_765, 80_340, 78_009, 75_932,
             74_655, 73_292, 73_009, 73_455, 75_248, 77_807, 78_659, 80_360, 77_178),
            (13_585, 14_553, 15_458, 16_474, 17_496, 18_811, 20_140, 21_741, 23_439,
             24_871, 25_685, 26_183, 26_339, 27_665, 28_413, 29_592, 31_463, 31_408))))),
        "cps_polynesie_tranche_b": ("CPS", dict(zip(range(2003, 2021), zip(
            (30_595, 31_663, 33_168, 35_510, 37_128, 38_948, 38_237, 37_660, 37_056,
             36_587, 35_951, 35_008, 35_652, 36_349, 37_099, 38_493, 39_601, 37_024),
            (3_772, 4_210, 4_565, 4_939, 5_444, 6_022, 6_577, 7_246, 8_092,
             8_821, 9_399, 9_710, 9_950, 10_573, 10_963, 11_589, 12_616, 12_540))))),
        # Les gérants de débits de tabac, aux projets annuels de performances de
        # la mission « Régimes sociaux et de retraite » des PLF 2026 (p. 61) et
        # 2027 (p. 73) : « En 2025, le régime comptait 22 365 cotisants et
        # 38 428 pensionnés, soit un ratio démographique […] de 0,58. »
        "gerants_debits_tabac": ("PAP", {2022: (25_078, 37_696), 2025: (22_365, 38_428)}),
        # Les membres du CESE, au même document (p. 74) : « En 2025, le nombre
        # de cotisants s'élevaient à 153 pour 865 pensionnés ».
        "cese_membres": ("PAP", {2025: (153, 865)}),
        # Le régime additionnel des maîtres du privé, au compte général de
        # l'État de 2025 (§ 32.3.4.2, p. 200) : au 31 décembre 2023, « 118 694
        # actifs étaient affiliés au RAR pour 65 045 allocataires directs et
        # 1 807 allocataires indirects ».
        "enseignants_prive_additionnel": ("CGE", {2023: (118_694, 65_045)}),
        # Les ministres des cultes d'Alsace-Moselle, au Service des retraites de
        # l'État (« Les autres régimes gérés par le SRE », juillet 2026) :
        # pensions de droit direct en stock au 31 décembre. Aucune cotisation.
        "cultes_alsace_moselle": ("SRE", {2021: (0, 746), 2022: (0, 753), 2023: (0, 757),
                                          2024: (0, 765), 2025: (0, 777)}),
        # Les fonctionnaires de Nouvelle-Calédonie, à la chambre territoriale
        # des comptes : fin 2019 à son rapport sur la caisse, « 10 333 cotisants
        # et 5 184 pensionnés et ayants-droit » ; la suite au tableau 44 de son
        # rapport sur les finances publiques locales de 2024.
        "fonctionnaires_pacifique": ("CTC_NC", {
            2019: (10_333, 5_184), 2020: (10_421, 5_307), 2021: (10_335, 5_625),
            2022: (10_418, 5_728), 2023: (10_518, 6_051)}),
        # Les salariés de Wallis-et-Futuna, aux rapports annuels économiques
        # de l'IEOM (2023, 2024, 2025) : les salariés déclarés à la CPSWF au
        # 30 juin, et les retraités que la CPSWF « comptabilise » dans l'année.
        "wallis_et_futuna": ("IEOM", {2020: (2_303, 822), 2021: (2_257, 833),
                                      2022: (2_344, 845), 2023: (2_298, 873),
                                      2024: (2_285, 907), 2025: (2_395, 951)}),
        # Le personnel statutaire de la CANSSM, aux rapports d'activité de la
        # Caisse des dépôts (2019 à 2021) : « 72 actifs cotisaient au
        # 31 décembre 2021, contre 90 au 31 décembre 2020 » ; « 568 pensions
        # étaient mises en paiement, contre 598 au 31 décembre 2020 ».
        "canssm_personnel": ("CDC", {2018: (106, 588), 2019: (101, 567),
                                     2020: (90, 598), 2021: (72, 568)}),
        # Les contrôleurs aériens, aux rapports annuels de la Caisse des dépôts
        # sur leur fonds, exercices 2014 à 2025 : « Nombre d'allocataires au
        # 31/12/2025 : 1 074 » (p. 6), « 1 166 » fin 2024. Celui de 2013 est au
        # rapport de 2014 ; ceux de 2019 et de 2022, aux notes du compte de
        # résultat de 2020 et de 2023. Aucun ne dit combien paient la retenue.
        "atc_icna": ("CDC_ICNA", dict(zip(range(2013, 2026), zip([None] * 13, (
            1_295, 1_383, 1_471, 1_538, 1_585, 1_575, 1_534, 1_520, 1_373,
            1_338, 1_285, 1_166, 1_074))))),
        # L'air comprimé de Paris, aux rapports annuels de la même Caisse sur le
        # fonds : les pensions payées au quatrième trimestre (« 126 » en 2014,
        # « 97 » en 2019), hors dossiers à 0 euro, puis le nombre de
        # bénéficiaires de fin d'année, aux notes des comptes (« 97 fin 2019 »,
        # « 70 fin 2024, 64 fin 2025 »). Personne ne cotise : la Ville paie.
        "sudac": ("CDC_SUDAC", dict(zip(range(2014, 2026), zip([0] * 12, (
            126, 119, 112, 110, 101, 97, 90, 88, 80, 75, 70, 64))))),
        # Deux chemins de fer fermés, aux rapports annuels de la même Caisse :
        # le tableau « Répartition des pensions selon la nature du droit » de la
        # CRRFOM (rapports 2014, p. 7, et 2025, p. 5 : 130 + 232 en 2002, 2 + 29
        # en 2025) ; à la CRCFE, « 14 au 31 décembre 2014 […] 3 pensions de droit
        # direct, 11 de droit dérivé », « 2 (droits dérivés) » fin 2025.
        "regies_ferroviaires_outre_mer": ("CDC_FERROVIAIRE", dict(zip(
            range(2002, 2026), zip([0] * 24, (
                362, 338, 321, 300, 277, 263, 243, 228, 214, 199, 183, 162, 151,
                139, 120, 100, 87, 73, 62, 53, 49, 43, 37, 31))))),
        "chemin_fer_franco_ethiopien": ("CDC_FERROVIAIRE", dict(zip(
            range(2014, 2026), zip([0] * 12, (
                14, 12, 10, 9, 9, 8, 6, 4, 4, 3, 2, 2))))),
        # Les caisses des assemblées, fin 2025. L'Assemblée (rapport de la
        # commission des comptes sur l'exercice 2025, p. 17) : « 1 926
        # pensionnés » anciens députés, et « 1 445 matricules (dont 1 145
        # fonctionnaires et 300 ayants droit) » pour son personnel. Le Sénat
        # (rapport sur ses comptes de 2025, r25-628) : 746 sénateurs
        # pensionnés, 1 258 personnels retraités, 757 et 1 215 fin 2024.
        # L'Assemblée paie 839 fonctionnaires au 31 décembre 2025 (projet annuel
        # de performances 2027 des pouvoirs publics, p. 25), et ses contractuels
        # « ne cotisent pas » ; les trois autres ne disent pas leurs cotisants.
        "deputes": ("ASSEMBLEE_NATIONALE", {2025: (None, 1_926)}),
        "senateurs": ("SENAT", {2024: (None, 757), 2025: (None, 746)}),
        "personnel_assemblee_nationale": ("PERSONNEL_AN", {2025: (839, 1_145)}),
        "personnel_senat": ("SENAT", {2024: (None, 1_215), 2025: (None, 1_258)}),
        # Le régime rural de Polynésie, au rapport de la chambre territoriale
        # des comptes de 2022 (« Bénéficiaires et pensions versées », ligne
        # RPSMR, « d'après CPS »). Aucun cotisant : « Depuis 1995 […] il n'est
        # plus possible de cotiser à ce régime » (CPS, rapport 2023, p. 111).
        "polynesie_milieu_rural": ("CPS", {2016: (0, 6_517), 2017: (0, 6_699),
                                           2018: (0, 6_809), 2019: (0, 6_970),
                                           2020: (0, 6_968)}),
        # Saint-Pierre-et-Miquelon, au rapport d'activités 2025 de sa caisse
        # (p. 28) : « Évolution du nombre de bénéficiaires d'une retraite
        # personnelle ». Elle ne dit pas ses cotisants.
        "cps_saint_pierre_et_miquelon": ("CPS_SPM", {
            2020: (None, 1_683), 2021: (None, 1_717), 2022: (None, 1_772),
            2023: (None, 1_825), 2024: (None, 1_880), 2025: (None, 1_955)}),
        # Les employés de commissaires de justice, à la notice 2026 de leur
        # caisse, « Quelques chiffres du régime de retraite (2024) » : « +
        # 10.000 participants », « près de 8.000 allocataires ».
        "carco": ("CARCO", {2024: (10_000, 8_000)}),
        # Les chemins de fer secondaires, aux états financiers 2025 de la Cnav,
        # p. 221 : « ils sont 1 242 retraités en paiement au 31 décembre 2025
        # soit 18,3 % de moins que fin 2024 ». Le régime est fermé depuis 1954.
        "chemins_fer_secondaires": ("CNAV_COMPTES", {2025: (0, 1_242)}),
        # L'ORTF, aux projets annuels de performances du compte « Pensions »,
        # PLF 2023 à 2027 : « Au 1er juillet 2026, 12 allocataires bénéficient
        # de ce dispositif contre 15 en date du 1er juillet 2025 » (2027, p. 78).
        "ortf": ("PAP_PENSIONS", {2022: (0, 29), 2023: (0, 24), 2024: (0, 21),
                                  2025: (0, 15), 2026: (0, 12)}),
        # Les trois régimes fermés que paie l'Assemblée nationale, aux rapports
        # des Questeurs sur ses comptes. Les anciens conseillers de l'Union
        # française : « 21 » en 2024, « 17 » en 2025 (rapport de 2025, p. 48).
        "assemblee_union_francaise": ("QUESTEURS", {2024: (0, 21), 2025: (0, 17)}),
        # Son personnel, au 31 décembre : « 33 bénéficiaires au 31 décembre 2019
        # contre 49 en 2018 » ; en 2025, « 2 titulaires et 11 ayants droit ».
        "personnel_union_francaise": ("QUESTEURS", {
            2018: (0, 49), 2019: (0, 33), 2020: (0, 30), 2021: (0, 26), 2022: (0, 19),
            2023: (0, 16), 2024: (0, 13), 2025: (0, 2 + 11)}),
        # Les délégués de l'Assemblée algérienne : « 4 ayants droit » en 2024, 2 en 2025.
        "assemblee_algerienne": ("QUESTEURS", {2024: (0, 4), 2025: (0, 2)}),
        # L'électricité et le gaz d'Afrique du Nord, aux comptes de la CNIEG pour 2021,
        # note 6, p. 50 : « un effectif de 1 277 individus, qui se décompose entre 523
        # ouvrants droit et 754 ayants droit recensés sur l'échéance de décembre 2021 ».
        "electricite_gaz_afrique_nord": ("CNIEG", {2021: (0, 523 + 754)}),
    }
    # La tête, quand elle n'est pas de la même source que la courbe : les
    # effectifs du 31 décembre 2023 au rapport annuel 2023 de la CPS (p. 113).
    # Il imprime 300 458 retraités de la tranche A, pour 36 040 pensionnés tous
    # régimes réunis : un zéro de trop, la fiche écrit 30 458 et le dit.
    tetes = {"cps_polynesie": (71_142, 30_458, 2023),
             "cps_polynesie_tranche_b": (35_357, 12_305, 2023),
             "polynesie_milieu_rural": (0, 6_596, 2023)}
    assert {r.ident for r in PROPRES} == set(attendus)
    for ident, (source, annees) in attendus.items():
        c = caisses[ident]
        derniere = max(annees)
        assert (c["cotisants"], c["retraites"], c["annee"]) == tetes.get(
            ident, (*annees[derniere], derniere)), ident
        assert c["source"] == source, ident
        assert c["demographie"] == {
            "annees": list(annees),
            "cotisants": [a[0] for a in annees.values()],
            "retraites": [a[1] for a in annees.values()],
        }, ident
        assert c["financement"] is None and c["comptes"] is None, ident
        assert c["point"] is None, ident
    # Réserves fin 2025, le résultat de l'année compris (rapport 2025 de
    # l'IRCEC, p. 18 à 22 et 30) : 905 M€ au RAAP, « 26 années de prestations » ;
    # 268,7 + 11,6 M€ au RACD, 18 années ; 80,2 + 4,1 M€ au RACL, 7 années. La
    # CAFAT : 10,4 milliards de F CFP fin 2025, à 8,38 € les 1 000 F CFP.
    assert caisses["ircec_raap"]["reserves"] == {"montant_md": 0.905, "mois": 312, "annee": 2025}
    assert caisses["ircec_racd"]["reserves"] == {"montant_md": 0.28, "mois": 216, "annee": 2025}
    assert caisses["ircec_racl"]["reserves"] == {"montant_md": 0.084, "mois": 84, "annee": 2025}
    assert caisses["cafat_nouvelle_caledonie"]["reserves"] == {
        "montant_md": 0.087, "mois": None, "annee": 2025}
    assert caisses["cssm_mayotte"]["reserves"] is None


#: Ceux qu'une caisse compte à part de ses retraités, et le mot de la fiche. La
#: CPS compte des pensions de réversion, que touchent aussi des retraités.
A_PART = {
    "asv_conventionnes": (23_015, "conjoints survivants"),
    "ircec_raap": (2_456, "pensions de réversion"),
    "ircec_racd": (837, "pensions de réversion"),
    "ircec_racl": (564, "pensions de réversion"),
    "cps_polynesie": (6_286, "pensions de réversion"),
    "cps_polynesie_tranche_b": (2_095, "pensions de réversion"),
    "cavec": (2_809, "pensions de réversion"),
    "cavamac": (9_374, "pensions de réversion"),
    "carpv": (1_695, "pensions de réversion"),
    "cafat_nouvelle_caledonie": (4_553, "veuves et veufs qui n'ont ici que la réversion"),
    "cps_saint_pierre_et_miquelon": (264, "pensions de réversion"),
    "enseignants_prive_additionnel": (1_807, "allocataires indirects"),
    "cultes_alsace_moselle": (106, "conjoints survivants"),
    "personnel_assemblee_nationale": (300, "ayants droit"),
}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_les_reversions_qu_une_caisse_compte_sont_a_part_de_ses_retraites(caisses):
    assert {c.ident for c in (*PROPRES, *SECTIONS)
            if caisses[c.ident].get("reversions")} == set(A_PART)
    _, corps = rendre("/regimes")
    for ident, (nombre, mot) in A_PART.items():
        assert caisses[ident]["reversions"] == nombre, ident
        fiche = _une_ligne(_fiche(corps, ident))
        qui_paie = fiche[fiche.index("Qui paie pour qui"):fiche.index("Comment on gagne")]
        assert f"et {nombre:,} {mot}".replace(",", " ") in qui_paie, ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_fiche_d_un_regime_que_compte_sa_caisse_dit_son_rapport_et_sa_source():
    _, corps = rendre("/regimes")
    for r in PROPRES:
        fiche = _texte(_fiche(corps, r.ident)).replace("\u00a0", " ").replace("\u202f", " ")
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in _fiche(corps, r.ident), (r.ident, rang)
        assert ("rapport d'activité" in fiche or "rapports d'activité" in fiche
                or "Sénat" in fiche
                or "comptes de l'Assemblée nationale" in fiche or "COSR" in fiche
                or "projets annuels de performances" in fiche
                or "Service des retraites de l'État" in fiche
                or "compte général de l'État" in fiche
                or "chambre territoriale des comptes" in fiche
                or "IEOM" in fiche or "notice 2026 de la CARCO" in fiche
                or "rapports annuels de la Caisse des dépôts" in fiche
                or "états financiers 2025 de la Cnav" in fiche), r.ident
        assert "Infinity" not in fiche and "NaN" not in fiche, r.ident
        assert "projection du COR" not in fiche, r.ident
        assert "caisses de libéraux" not in fiche, r.ident
    # La CAFAT, 2025 : 63 574 salariés pour 38 135 retraités, 1,7. Le rapport
    # écrit 1,49, par ses 42 748 pensionnés, veuves et veufs compris.
    cafat = _texte(_fiche(corps, "cafat_nouvelle_caledonie")).replace("\u00a0", " ") \
        .replace("\u202f", " ")
    assert "1,7 cotisant pour un retraité" in cafat
    assert "63 574 cotisants, 38 135 retraités observés en 2025, et 4 553 veuves" in cafat
    assert "87 millions d'euros de réserves fin 2025" in cafat
    # Le RAAP, 2025 : 47 972 cotisants pour 26 853 retraités de droits propres,
    # 1,8 ; 905 millions de réserves, 312 mois de prestations ; la Sofia a payé
    # la moitié de la cotisation de 5 657 auteurs, 7,1 millions (p. 18).
    raap = _texte(_fiche(corps, "ircec_raap")).replace("\u00a0", " ").replace("\u202f", " ")
    assert "1,8 cotisant pour un retraité" in raap
    assert "905 millions d'euros de réserves fin 2025, soit 312 mois de pensions" in raap
    assert "Sofia" in raap and "5 657" in raap and "7,1 millions" in raap
    # Trois années à la courbe : « un an plus tôt » ne vaut plus pour la première.
    racl = _une_ligne(_fiche(corps, "ircec_racl"))
    assert "8 846 cotisants en 2025, 7 255 en 2023" in racl
    # L'ASV des médecins, au 1er juillet 2025 : 124 722 cotisants pour
    # 94 862 médecins retraités, 1,3 ; sans réserves comptées.
    asv = _texte(_fiche(corps, "asv_conventionnes")).replace("\u00a0", " ").replace("\u202f", " ")
    assert "1,3 cotisant pour un retraité" in asv
    assert "124 722 cotisants, 94 862 retraités observés en 2025" in asv
    assert "rapports d'activité 2024 et 2025 de la CARMF" in asv
    # La CPS de Polynésie, fin 2023 (son rapport annuel, p. 113) : tranche A,
    # 71 142 cotisants pour 30 458 retraités, 2,3 ; tranche B, 35 357 pour
    # 12 305, 2,9. La fiche nomme la source cherchée pour la suite.
    for ident, (cotisants, retraites, rapport) in {
            "cps_polynesie": ("71 142", "30 458", "2,3"),
            "cps_polynesie_tranche_b": ("35 357", "12 305", "2,9")}.items():
        cps = _texte(_fiche(corps, ident)).replace("\u00a0", " ").replace("\u202f", " ")
        assert f"{cotisants} cotisants, {retraites} retraités observés en 2023" in cps, ident
        assert f"{rapport} cotisants pour un retraité" in cps, ident
        assert "COSR" in cps and "Source cherchée" in cps, ident
    # Le zéro de trop du rapport se dit.
    assert "300 458" in _une_ligne(_fiche(corps, "cps_polynesie"))
    # L'ORTF n'a plus que douze allocataires au 1er juillet 2026.
    ortf = _une_ligne(_fiche(corps, "ortf"))
    assert "12 allocataires observés en 2026" in ortf and "29 en 2022" in ortf
    # Le CESE, 2025 : 153 cotisants pour 865 pensionnés, un pour 5,7.
    cese = _une_ligne(_fiche(corps, "cese_membres"))
    assert "153 cotisants, 865 pensionnés observés en 2025" in cese
    assert "cotisant pour 5,7 pensionnés" in cese
    # Les maîtres du privé, fin 2023 : 118 694 pour 65 045, 1,8.
    rar = _une_ligne(_fiche(corps, "enseignants_prive_additionnel"))
    assert "118 694 cotisants, 65 045 retraités observés en 2023" in rar
    assert "1,8 cotisant pour un retraité" in rar


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_fiche_sans_cotisants_publies_le_dit_et_nomme_la_source_cherchee():
    _, corps = rendre("/regimes")
    for ident in SANS_COTISANTS_PUBLIES:
        fiche = _fiche(corps, ident)
        fiche = _texte(fiche[:fiche.index('class="caisse-textes"')]).replace("\u00a0", " ").replace("\u202f", " ")
        assert "cotisants ne sont pas publiés" in fiche, ident
        assert "Source cherchée" in fiche, ident
        assert "aucun cotisant" not in fiche, ident
        assert "Infinity" not in fiche and "NaN" not in fiche and "null" not in fiche, ident
    cssm = _texte(_fiche(corps, "cssm_mayotte")).replace("\u00a0", " ").replace("\u202f", " ")
    assert "3 579 bénéficiaires observés en 2024" in cssm


# -- Les complémentaires que compte la DREES (7 décembre 2026) ----------------
#
# La complémentaire des exploitants agricoles (RCO) et celle des avocats : la
# DREES compte leurs retraités de droit direct dans son enquête annuelle
# auprès des caisses (``effectifs_retraites.csv``, codes
# ``msa_exploitants_complementaire`` et ``cnbf_complementaire``) ; leurs
# cotisants sont ceux du régime de base, observés, parce que la loi
# y affilie les mêmes personnes : le chef d'exploitation (code rural, L. 732-56,
# I), et depuis 2011 le collaborateur et l'aide familial (IV), cotisants de
# base de la MSA ; tous les avocats (code de la sécurité sociale, L. 654-1).

def test_les_complementaires_que_compte_la_drees_ont_leur_fiche(caisses):
    # Les cotisants de la RCO viennent du COR jusqu'en 2022, puis des Comptes ;
    # ceux des avocats, du rapport de leur caisse.
    attendus = {  # fiche : {année : (cotisants, retraités de la DREES)}
        "msa_rco": {2014: (506_018, 706_515), 2024: (420_847, 616_621)},
        "cnbf_complementaire": {2023: (76_731, 15_004), 2024: (78_047, 15_731)},
    }
    assert {r.ident for r in COMPLEMENTAIRES} == set(attendus)
    for ident, annees in attendus.items():
        c = caisses[ident]
        assert (c["cotisants"], c["retraites"], c["annee"]) == (*annees[2024], 2024), ident
        assert c["source"] == "DREES", ident
        d = c["demographie"]
        premiere = min(annees)
        assert d["annees"] == list(range(premiere, 2025)), ident
        assert (d["cotisants"][0], d["retraites"][0]) == annees[premiere], ident
        assert c["financement"] is None and c["comptes"] is None, ident
        assert c["reserves"] is None, ident
    # Le point de la CNBF en 2026 : 12,5229 € d'achat, 1,0262 € de service.
    assert caisses["cnbf_complementaire"]["point"] == {
        "prix": 12.5229, "valeur": 1.0262, "appel": 1.0}
    # La RCO n'a pas de prix du point publié : la valeur seule, au texte.
    assert caisses["msa_rco"]["point"] is None


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_fiche_d_une_complementaire_dit_ses_cotisants_et_sa_source():
    _, corps = rendre("/regimes")
    for r in COMPLEMENTAIRES:
        fiche = _texte(_fiche(corps, r.ident)).replace("\u00a0", " ").replace("\u202f", " ")
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in _fiche(corps, r.ident), (r.ident, rang)
        assert "DREES" in fiche and "régime de base" in fiche, r.ident
        assert "pas encore relevé" in fiche, r.ident
        assert "Infinity" not in fiche and "NaN" not in fiche, r.ident
    # RCO 2024 : 420 847 cotisants pour 616 621 retraités, 1 pour 1,5.
    rco = _texte(_fiche(corps, "msa_rco")).replace("\u00a0", " ").replace("\u202f", " ")
    assert "cotisant pour 1,5 retraités" in rco
    assert "420 847 cotisants, 616 621 retraités observés en 2024" in rco
    # CNBF : 78 047 avocats pour 15 731 retraités, 5,0 ; 100 € cotisés
    # rapportent 100 / 12,5229 × 1,0262 = 8,19 € par an.
    cnbf = _texte(_fiche(corps, "cnbf_complementaire")).replace("\u00a0", " ") \
        .replace("\u202f", " ")
    assert "5,0 cotisants pour un retraité" in cnbf
    assert "8,19 €" in cnbf


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_liste_des_organismes_dit_lesquels_sont_des_caisses():
    """Constat du 7 décembre 2026 : la page appelait « caisses » l'État, la
    Caisse des dépôts, les fédérations de l'Agirc et de l'Arrco, les
    employeurs qui servent eux-mêmes et les ensembles de caisses. Elle dit
    désormais la nature de chacun, et ne compte comme caisses que les caisses."""
    referentiel = yaml.safe_load(
        (DONNEES / "reference" / "regimes" / "_gestionnaires.yaml").read_text(encoding="utf-8"))
    organismes = referentiel["gestionnaires"]
    caisses = [c for c, o in organismes.items()
               if o.get("nature", "caisse") == "caisse" and not o.get("collectif")]
    _, corps = rendre("/regimes")
    texte = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", corps)))
    assert f"Tous les organismes : {len(organismes)}, dont {len(caisses)} caisses" in texte
    rangees = _caisses_du_tableau(corps)
    assert "employeur" in rangees["cci_paris"]
    assert "fédération" in rangees["agirc_arrco"]
    assert "gère pour d'autres" in rangees["caisse_des_depots"]
    assert "ensemble de caisses" in rangees["caisses_communales"]
    assert "caisse" in rangees["canssm"] and "Caisse des dépôts" in rangees["canssm"]


# -- Les libéraux restants, et le régime des buralistes (7 décembre 2026) -------
#
# Gilles veut tous les régimes traités de même. Les quatre autres troisièmes
# étages des professions de santé (PCV), la section B des notaires et le RAAP
# au taux aménagé n'ont aucun effectif publié à part : leur fiche le dit, et
# nomme la source cherchée, plutôt que de les laisser sans fiche. Les gérants
# de débits de tabac sont comptés au projet annuel de performances de la
# mission « Régimes sociaux et de retraite » du PLF 2027 (p. 73) : « En 2025,
# le régime comptait 22 365 cotisants et 38 428 pensionnés, soit un ratio
# démographique cotisants/retraités de 0,58. »

LIBERAUX_SANS_CHIFFRE = (
    "asv_auxiliaires_medicaux", "asv_chirurgiens_dentistes", "asv_sages_femmes",
    "asv_directeurs_laboratoire", "cprn_section_b", "cprn_colmar_metz",
    "ircec_raap_taux_amenage")


def test_les_gerants_de_debits_de_tabac_sont_comptes_au_pap(caisses):
    c = caisses["gerants_debits_tabac"]
    assert (c["cotisants"], c["retraites"], c["annee"]) == (22_365, 38_428, 2025)
    assert c["source"] == "PAP"
    assert c["demographie"]["annees"] == [2022, 2025]


def _autres(corps: str) -> str:
    """La liste repliée des régimes sans fiche ; vide quand tous en ont une."""
    debut = corps.find('class="autres-regimes"')
    return "" if debut < 0 else corps[debut:]


def test_un_regime_sans_effectif_publie_a_sa_fiche_vide_de_chiffres(caisses):
    assert {r.ident for r in SANS_CHIFFRES} == {*LIBERAUX_SANS_CHIFFRE,
                                                 *FONCTION_PUBLIQUE_SANS_CHIFFRE,
                                                 *PRIVE_SANS_CHIFFRE,
                                                 *SPECIAUX_SANS_CHIFFRE,
                                                 *NON_SALARIES_SANS_CHIFFRE,
                                                 *SUPPLEMENTAIRES_SANS_CHIFFRE}
    for ident in (*LIBERAUX_SANS_CHIFFRE, *FONCTION_PUBLIQUE_SANS_CHIFFRE,
                  *PRIVE_SANS_CHIFFRE, *SPECIAUX_SANS_CHIFFRE,
                  *NON_SALARIES_SANS_CHIFFRE, *SUPPLEMENTAIRES_SANS_CHIFFRE):
        c = caisses[ident]
        # Rien d'inventé : ni cotisants, ni retraités, ni série.
        assert c["cotisants"] is None and c["retraites"] is None, ident
        assert c["demographie"] is None and c["annee"] is None, ident


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_fiche_sans_chiffre_dit_ce_qui_manque_et_ou_le_chercher():
    _, corps = rendre("/regimes")
    for ident in LIBERAUX_SANS_CHIFFRE:
        brut = _fiche(corps, ident)
        fiche = _texte(brut).replace(" ", " ").replace(" ", " ")
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in brut, (ident, rang)
        assert "ne sont pas publiés à part" in fiche, ident
        assert "Source cherchée" in fiche, ident
        assert "NaN" not in fiche and "null" not in fiche and "Infinity" not in fiche, ident
        # Sa bulle est sur la carte, au disque vide, sans compte.
        bulle = re.search(rf'<a class="bulle-caisse[^"]*"[^>]*data-vers="caisse-{ident}"'
                          r'[^>]*>(.*?)</a>', corps, re.S)
        assert bulle and "effectifs ?" in bulle.group(1), ident
        assert 'class="disque vide"' in bulle.group(1), ident
    # Les buralistes : 22 365 cotisants pour 38 428 pensionnés, un pour 1,7.
    tabac = _texte(_fiche(corps, "gerants_debits_tabac")).replace(" ", " ") \
        .replace(" ", " ")
    assert "cotisant pour 1,7 pensionnés" in tabac
    assert "22 365 cotisants, 38 428 pensionnés observés en 2025" in tabac
    assert "projets annuels de performances" in tabac
    # La subvention de l'État : 72 158 520 € votés pour 2026, 52 000 000 demandés
    # pour 2027 (même document, p. 12 et 73).
    assert "72,2 millions" in tabac and "52 millions" in tabac
    # Ils quittent la liste des régimes sans fiche.
    autres = _autres(corps)
    for ident in (*LIBERAUX_SANS_CHIFFRE, "gerants_debits_tabac"):
        assert f'data-regime="{ident}"' not in autres, ident


# -- La fonction publique : les neuf autres régimes (8 décembre 2026) ---------
#
# Gilles veut tous les régimes traités de même. La caisse locale de retraites
# des fonctionnaires de Nouvelle-Calédonie est comptée par la chambre
# territoriale des comptes, « d'après les comptes de gestion et les rapports
# d'activité de la caisse » : 10 518 cotisants et 6 051 personnes pensionnées en
# 2023, un ratio de 1,74 (rapport sur les finances publiques locales de 2024,
# tableau 44). Le gouvernement de la Nouvelle-Calédonie, qu'on suivait avant le
# 26 décembre 2026, compte des « agents affiliés » : 10 947 fin 2020, quand
# 10 421 cotisent. Les autres n'ont aucun effectif publié à part :
# régimes fermés dont l'État ou la CNRACL sert les pensions avec les
# siennes, fonds de la Caisse des dépôts, avantages temporaires que l'APC
# paie pour l'État. Les pensions des cultes, le Service des retraites de l'État
# les compte à part.

FONCTION_PUBLIQUE_SANS_CHIFFRE = (
    "crfom", "fonctionnaires_algerie_maroc_tunisie", "crfm_mayotte",
    "caisses_locales_alsace_moselle", "retrep")


def test_la_caisse_locale_de_nouvelle_caledonie_est_comptee_par_la_chambre(caisses):
    c = caisses["fonctionnaires_pacifique"]
    assert (c["cotisants"], c["retraites"], c["annee"]) == (10_518, 6_051, 2023)
    # Les ratios que la chambre imprime : 1,96, 1,84, 1,82 et 1,74.
    d = c["demographie"]
    assert [round(n / r, 2) for n, r in zip(d["cotisants"][1:], d["retraites"][1:])] == [
        1.96, 1.84, 1.82, 1.74]
    assert c["source"] == "CTC_NC"


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_regime_de_la_fonction_publique_a_sa_fiche():
    _, corps = rendre("/regimes")
    comptes = ("fonctionnaires_pacifique", "cultes_alsace_moselle", "atc_icna")
    for ident in (*FONCTION_PUBLIQUE_SANS_CHIFFRE, *comptes):
        brut = _fiche(corps, ident)
        fiche = _texte(brut).replace("\u00a0", " ").replace("\u202f", " ")
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in brut, (ident, rang)
        assert "NaN" not in fiche and "null" not in fiche and "undefined" not in fiche, ident
        if ident not in comptes:
            assert "ne sont pas publiés à part" in fiche, ident
            assert "Source cherchée" in fiche, ident
    # La CLR : 10 518 cotisants pour 6 051 pensionnés fin 2023, 1,7 pour un.
    clr = _texte(_fiche(corps, "fonctionnaires_pacifique")).replace("\u00a0", " ") \
        .replace("\u202f", " ")
    assert "1,7 cotisant pour un bénéficiaire" in clr
    assert "chambre territoriale des comptes" in clr and "2024" in clr
    # Les cultes d'Alsace-Moselle : 777 retraités fin 2025, sans cotisant, et
    # 1 144 ministres en fonction fin 2022.
    cultes = _une_ligne(_fiche(corps, "cultes_alsace_moselle"))
    assert "777 retraités observés en 2025, et 106 conjoints survivants" in cultes
    assert "aucun cotisant" in cultes and "1 144" in cultes
    # Le RETREP avec l'ATCA : « environ 13 400 retraités » en 2010 (compte
    # général de l'État de 2010, p. 187 du PDF).
    retrep = _une_ligne(_fiche(corps, "retrep"))
    assert "13 400" in retrep
    # « Le montant de la cotisation au régime temporaire de retraite […]
    # s'élève à 114,5 M€ » (projet annuel de performances pour 2027, p. 192).
    assert "114,5 millions d'euros" in retrep
    # Le fonds des contrôleurs aériens, à son rapport annuel de 2025 : 1 074
    # allocataires au 31 décembre (p. 6) ; 17 690 706 € de retenues, sans
    # abondement de l'aviation civile (p. 5), pour 25 792 443 € de prestations ;
    # 34 415 001 € de capitaux propres, contre 54 073 551 fin 2020 (p. 11).
    # La Cour des comptes voit ses réserves épuisées en 2032 (avril 2026,
    # p. 46). 4 100 contrôleurs en 2025, en équivalents temps plein travaillé
    # (rapport annuel de performances de 2025, contrôle aérien, p. 39).
    atc = _une_ligne(_fiche(corps, "atc_icna"))
    for attendu in ("1 074 allocataires observés en 2025", "ses cotisants ne sont pas publiés",
                    "24,6 %", "17,7 millions", "25,8 millions", "34,4 millions",
                    "54,1", "2032", "4 100", "Allocataires, de 2013 à 2025"):
        assert attendu in atc, attendu
    autres = _autres(corps)
    for ident in (*FONCTION_PUBLIQUE_SANS_CHIFFRE, *comptes):
        assert f'data-regime="{ident}"' not in autres, ident


# -- Les régimes de base et complémentaires du privé (8 décembre 2026) --------
#
# Gilles veut tous les régimes traités de même. La retraite des salariés de
# Wallis-et-Futuna est comptée par l'IEOM, rapport annuel économique 2025
# (p. 36 et 140) : « Au 30 juin 2025, on dénombre 2859 (+3,7%) salariés dont
# 2 395 salariés déclarés localement, à la Caisse des prestations sociales de
# Wallis-et-Futuna » ; « En 2025, la CPSWF comptabilise 951 retraités, contre
# 907 en 2024. » La CPS de Saint-Pierre-et-Miquelon compte les siens à son
# rapport d'activités 2025, trouvé en ligne le 26 décembre 2026. Les autres
# n'ont aucun effectif publié à part : la CFE ne
# fait qu'encaisser pour la Cnav, les points des cultes, des mineurs et des
# régimes intégrés sont dans l'Agirc-Arrco, les élus et les représentants au
# Parlement européen à l'Ircantec, qui ne compte ses élus cotisants qu'en part
# (6,4 % de 3 204 400 en 2023) et ses élus allocataires en arrondi (201 300
# fin 2024, rapport d'activité 2024, p. 60). L'ancien régime local d'Alsace-Moselle
# les rejoint le 26 décembre 2026 : la Cnav compte ses pensions avec les siennes.

PRIVE_SANS_CHIFFRE = (
    "caisse_francais_etranger", "arrco_cultes",
    "carcom", "elus_locaux_ircantec", "regimes_professionnels_integres",
    "parlement_europeen", "regime_local_alsace_moselle")


def test_wallis_et_futuna_est_compte_par_l_ieom(caisses):
    c = caisses["wallis_et_futuna"]
    assert (c["cotisants"], c["retraites"], c["annee"]) == (2_395, 951, 2025)
    assert c["source"] == "IEOM"
    assert c["demographie"]["annees"] == list(range(2020, 2026))


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_regime_de_base_et_complementaire_du_prive_a_sa_fiche():
    _, corps = rendre("/regimes")
    net = lambda t: _texte(t).replace("\u00a0", " ").replace("\u202f", " ")  # noqa: E731
    comptes = ("wallis_et_futuna", "cps_saint_pierre_et_miquelon")
    for ident in (*PRIVE_SANS_CHIFFRE, *comptes):
        brut = _fiche(corps, ident)
        fiche = net(brut)
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in brut, (ident, rang)
        # Le mot entier : la dernière fiche court jusqu'à la liste des régimes,
        # qui dit « nulle part ».
        assert not re.search(r"\b(NaN|null|undefined)\b", fiche), ident
        if ident not in comptes:
            assert "ne sont pas publiés à part" in fiche, ident
            assert "Source cherchée" in fiche, ident
    # Wallis-et-Futuna : 2 395 salariés déclarés pour 951 retraités, 2,5.
    wallis = net(_fiche(corps, "wallis_et_futuna"))
    assert "2 395 emplois déclarés, 951 retraités observés en 2025" in wallis
    assert "2,5 emplois déclarés pour un retraité" in wallis and "IEOM" in wallis
    # Les points de l'Agirc-Arrco et de l'Ircantec ont leurs réserves : la
    # fiche ne dit pas « Aucune réserve » d'un régime qui verse dans leur pot.
    for ident in ("arrco_cultes", "carcom", "regimes_professionnels_integres",
                  "elus_locaux_ircantec", "parlement_europeen"):
        fiche = net(_fiche(corps, ident))
        assert "Aucune réserve" not in fiche, ident
        assert "réserves de l'" in fiche, ident
    # Les élus : 201 300 allocataires fin 2024, à peu près un pour un.
    assert "201 300" in net(_fiche(corps, "elus_locaux_ircantec"))
    # La CFE : 57 000 adhérents à l'assurance volontaire en 2014 (IGAS-IGF).
    assert "57 000" in net(_fiche(corps, "caisse_francais_etranger"))
    # Saint-Pierre-et-Miquelon : 17,4 millions d'euros de pensions en 2024 ;
    # 1 955 retraités en 2025, et 264 réversions. Ses cotisants manquent.
    spm = net(_fiche(corps, "cps_saint_pierre_et_miquelon"))
    assert "17,4 millions" in spm and "Source cherchée" in spm
    assert "1 955 retraités observés en 2025, et 264 pensions de réversion" in spm
    assert "ses cotisants ne sont pas publiés" in spm
    # La table du graphique compte en personnes sous dix mille.
    assert "Retraités, de 2020 à 2025" in spm
    assert "2020 1 683" in spm and "2025 1 955" in spm
    autres = _autres(corps)
    for ident in (*PRIVE_SANS_CHIFFRE, *comptes):
        assert f'data-regime="{ident}"' not in autres, ident


# -- Les régimes spéciaux et de non-salariés qui restaient (8 décembre 2026) --
#
# Gilles : « J'aimerais que tous les régimes soient traités de la même
# façon. » Les dix-neuf derniers. Quatre ont des effectifs publiés : le
# personnel statutaire de la CANSSM, que la Caisse des dépôts compte dans ses
# rapports d'activité jusqu'en 2021, les parlementaires, dont l'Assemblée
# (1 926 pensionnés en 2025) et le Sénat (746) comptent les pensionnés, non
# les cotisants, et, depuis le 26 décembre 2026, les membres du CESE et les
# maîtres du privé. Les quinze autres n'en ont aucun à part : caisses fermées
# sans rapport publié, tranche de la CRPN comptée avec elle, droits d'avant
# 1973 servis par la Cnav avec la pension alignée, micro-entrepreneurs
# comptés par l'Urssaf (2 914 000 administrativement actifs fin 2024) mais
# retraités du régime général ou de la CNAVPL.

SPECIAUX_SANS_CHIFFRE = (
    "crpnpac_tranche_2", "port_strasbourg",
    "ports_autonomes_titulaires", "crcgmf",
    "elus_locaux_avant_1992", "elus_pacifique", "sapeurs_pompiers_volontaires",
    # Le 25 décembre 2026. Des chemins de fer et des transports d'Afrique du Nord,
    # le budget de l'État ne publie que des prévisions, 2 554 et 50 pensionnés pour
    # 2023, que la fiche dit telles ; ceux de l'électricité et du gaz sont aux
    # comptes de la CNIEG, qui les paie (28 décembre 2026).
    "journaux_officiels", "pilotes_maritimes", "chemins_fer_afrique_nord",
    "transports_urbains_afrique_nord",
    # Le 26 décembre 2026 : le budget ne compte que les deux ensemble.
    "transports_lyonnais", "chemin_fer_la_mure")

NON_SALARIES_SANS_CHIFFRE = (
    "micro_entrepreneurs", "cancava_avant_1973", "organic_avant_1973",
    # Le 28 décembre 2026 : la Sacem en rend compte à l'assemblée de ses membres.
    "sacem_entraide")


def test_le_personnel_de_la_canssm_est_compte_par_la_caisse_des_depots(caisses):
    c = caisses["canssm_personnel"]
    assert (c["cotisants"], c["retraites"], c["annee"]) == (72, 568, 2021)
    assert c["demographie"]["annees"] == [2018, 2019, 2020, 2021]


def test_chaque_assemblee_a_deux_regimes_l_un_pour_ses_elus_l_autre_pour_son_personnel():
    # Gilles, 23 décembre 2026 : « Il y avait un problème entre les députés et
    # sénateurs ». Un régime est un ensemble de règles pour une population
    # (docs/definitions.md) : chaque caisse a son règlement et ses comptes, et
    # l'annexe 1 du PLFSS 2024 les nomme (p. 16, note 1) « les régimes des membres
    # et des fonctionnaires des assemblées parlementaires ».
    lignes = {ligne.code: ligne for ligne in charger_inventaire(DONNEES)}
    regimes = {b["regime"]: b for b in bulles(DONNEES).values()}
    codes = ("assemblees_parlementaires", "senateurs", "personnel_assemblee_nationale",
             "personnel_senat")
    assert [regimes[code].get("role") for code in codes] == [None] * 4
    assert len({lignes[code].gestionnaires for code in codes}) == 4
    assert "sénateur" not in lignes["assemblees_parlementaires"].nom
    assert lignes["assemblees_parlementaires"].statuts == ("parlementaire",)
    assert lignes["senateurs"].statuts == ("senateur",)


def test_la_fiche_des_senateurs_dit_que_leur_pension_est_estimee():
    # Le règlement du Sénat n'est pas publié : la fiche estime la pension d'après
    # les montants que le Sénat a rendus publics, et le dit.
    simulateur = bulles(DONNEES)["senateurs"]["simulateur"]
    assert "n'est pas publié" in simulateur and "estim" in simulateur
    assert "1 800" in simulateur


#: Les fiches qui réunissent plusieurs petits régimes, faute de comptes à part
#: (note de décision 0010, 3) : chacune dit lesquels. Celle des régies
#: ferroviaires n'en est plus depuis le 25 décembre 2026 : l'État compte à part
#: les régies d'outre-mer, les chemins de fer d'Afrique du Nord — dont il réunit
#: lui-même les quatre réseaux — et les transports urbains tunisiens et marocains.
REUNISSENT = {
    "ports_autonomes_titulaires", "elus_pacifique", "caisses_locales_alsace_moselle",
    "fonctionnaires_algerie_maroc_tunisie", "chemins_fer_afrique_nord",
    "elus_locaux_avant_1992",
    # Deux règlements aux Journaux officiels, une caisse par station de pilotage.
    "journaux_officiels", "pilotes_maritimes",
    # Une caisse par entreprise : personne ne publie les comptes de chacune.
    "caisses_entreprise_fermees"}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_une_fiche_qui_reunit_plusieurs_regimes_dit_lesquels():
    lues = bulles(DONNEES)
    assert {b["regime"] for b in lues.values() if b.get("reunit")} == REUNISSENT
    _, corps = rendre("/regimes")
    for ident, bulle in lues.items():
        fiche = _une_ligne(_fiche(corps, ident).split("Qui paie pour qui")[0])
        assert ("Réunit plusieurs régimes" in fiche) == bool(bulle.get("reunit")), ident
    tete = _une_ligne(corps[:corps.index('class="carte-des-caisses"')])
    assert "9 fiches réunissent plusieurs petits régimes" in tete


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_regime_special_et_de_non_salaries_a_sa_fiche():
    _, corps = rendre("/regimes")
    net = lambda t: _texte(t).replace("\u00a0", " ").replace("\u202f", " ")  # noqa: E731
    tous = (*SPECIAUX_SANS_CHIFFRE, *NON_SALARIES_SANS_CHIFFRE, "canssm_personnel",
            "sudac", *DES_ASSEMBLEES)
    assert len(tous) == 23
    for ident in tous:
        brut = _fiche(corps, ident)
        fiche = net(brut)
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in brut, (ident, rang)
        assert not re.search(r"\b(NaN|null|undefined|Infinity)\b", fiche), ident
        assert "Source cherchée" in fiche or ident in ("personnel_assemblee_nationale",
                                                      "sudac"), ident
        if ident in (*SPECIAUX_SANS_CHIFFRE, *NON_SALARIES_SANS_CHIFFRE):
            assert "ne sont pas publiés à part" in fiche, ident
    # La CANSSM, fin 2021 : 72 cotisants pour 568 pensions, un pour 7,9.
    canssm = net(_fiche(corps, "canssm_personnel"))
    assert "72 cotisants, 568 pensions observées en 2021" in canssm
    assert "cotisant pour 7,9 pensions" in canssm and "Caisse des dépôts" in canssm
    # Le COR (fiche sur le régime des mines, juillet 2024, p. 1) : « 580
    # retraités à fin 2023 ». Son compte de 2025, au rapport d'activité de la
    # retraite des mines (p. 44) : 9 219 721 € de pensions, 1 151 502 € de
    # prélèvements, un huitième, et 8 068 219 € de déficit, qui s'ajoutent aux
    # 103 621 629 € « intégrés dans les comptes de la CANSSM ».
    assert "580 retraités" in canssm and "un huitième" in canssm
    assert "1,2 million d'euros sur 9,2" in canssm and "103,6 millions d'euros" in canssm
    # Les pensions de la SUDAC sont à la charge de la Ville de Paris, non de la
    # société : l'avenant voté le 18 novembre 1985 les lui transfère (T. de la
    # Broise, « Histoire de la SUDAC », 1996, p. 149 et 150). La Caisse des
    # dépôts lui « adresse trimestriellement […] un appel de fonds » : 288 684 €
    # en 2025, frais de gestion compris (rapport annuel de 2025, p. 4 et 10).
    sudac = net(_fiche(corps, "sudac"))
    assert "La Ville de Paris" in sudac and "1985" in sudac
    for attendu in ("aucun cotisant", "64 bénéficiaires observés en 2025",
                    "289 000 euros", "Pas de réserves : la Ville",
                    "Cotisants et bénéficiaires, de 2014 à 2025"):
        assert attendu in sudac, attendu
    # Les caisses des assemblées, fin 2025, chacune pour elle.
    for ident, attendus in {
            "deputes": ("1 926 pensionnés observés en 2025", "577 députés"),
            "senateurs": ("746 pensionnés observés en 2025", "348 sénateurs"),
            "personnel_assemblee_nationale": (
                "839 cotisants, 1 145 retraités observés en 2025, et 300 ayants droit",
                "cotisant pour 1,4 retraités", "projet annuel de performances"),
            "personnel_senat": ("1 258 pensionnés observés en 2025", "1 096",
                                "151 contractuels")}.items():
        fiche = net(_fiche(corps, ident))
        for attendu in attendus:
            assert attendu in fiche, (ident, attendu)
    # Ce que d'autres documents comptaient encore il y a quelques années, la
    # fiche le cite avec son année, sans le mettre en tête : les PCV fin juin
    # 2008 (COR, document 1139, d'après la CNAVPL) et fin 2011 (IGAS,
    # RM2012-063P), l'Afrique du Nord fin 2018 (rapport annuel de performances
    # de 2018, p. 30), les pompiers en 2015 et 2019 (rapport de l'Assemblée
    # n° 4154), les notaires d'Alsace-Moselle au 30 novembre 2025 (rapport sur
    # les offices, p. 258).
    for ident, attendus in {
            "asv_chirurgiens_dentistes": ("36 304", "11 615", "2008"),
            "asv_sages_femmes": ("2 724", "987", "2008"),
            "asv_auxiliaires_medicaux": ("139 475", "23 250", "2008"),
            "asv_directeurs_laboratoire": ("3 725", "2 141", "2011"),
            "chemins_fer_afrique_nord": ("4 137", "2018"),
            "transports_urbains_afrique_nord": ("76", "2018"),
            "sapeurs_pompiers_volontaires": ("14 284", "2015", "92 241", "2019"),
            "cprn_colmar_metz": ("334", "novembre 2025")}.items():
        fiche = net(_fiche(corps, ident))
        for attendu in attendus:
            assert attendu in fiche, (ident, attendu)
        assert "Aucun effectif observé" not in fiche, ident
    # Les micro-entrepreneurs : 2,914 millions inscrits fin 2024 (Urssaf).
    assert "2,9 millions" in net(_fiche(corps, "micro_entrepreneurs"))
    assert _autres(corps) == ""


# -- Les caisses de retraite supplémentaire (25 décembre 2026) -----------------
#
# Gilles : « Il se peut que nous ayons manqué des caisses qui délivrent encore
# des retraites. » Il en manquait une famille : les caisses d'entreprise ou de
# métier qui versent au-dessus de la Sécurité sociale et de l'Agirc-Arrco. Quatre
# vivent, et l'employeur doit y cotiser ; les autres ont fermé, et paient encore.
# La CARCO publie ses effectifs ; les cinq autres, rien à part. Kerialis compte
# ses retraités toutes garanties réunies, santé comprise ; l'Agrica ne donne que
# des sommes ; l'ORPESC, que des engagements.

SUPPLEMENTAIRES_SANS_CHIFFRE = (
    "kerialis", "cpcea_retraite_supplementaire", "ccpma_retraite_supplementaire",
    "caisses_entreprise_fermees", "orpesc")


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_chaque_caisse_de_retraite_supplementaire_a_sa_fiche():
    _, corps = rendre("/regimes")
    net = lambda t: _texte(t).replace("\u00a0", " ").replace("\u202f", " ")  # noqa: E731
    for ident in (*SUPPLEMENTAIRES_SANS_CHIFFRE, "carco"):
        brut = _fiche(corps, ident)
        fiche = net(brut)
        for rang in range(1, 8):
            assert f'<span>{rang}</span>' in brut, (ident, rang)
        assert not re.search(r"\b(NaN|null|undefined|Infinity)\b", fiche), ident
        # Au-dessus des régimes obligatoires : le simulateur ne les compte pas.
        # Kerialis, que la loi elle-même impose aux cabinets d'avocats (n° 71-1130,
        # article 46-1), est du droit applicable : il ne le compte pas encore.
        encore = " encore" if ident == "kerialis" else ""
        assert f"Le simulateur ne le calcule pas{encore}." in fiche, ident
        if ident != "carco":
            assert "ne sont pas publiés à part" in fiche, ident
            assert "Source cherchée" in fiche, ident
    # La CARCO n'écrit que des nombres ronds, et la fiche les dit tels.
    carco = net(_fiche(corps, "carco"))
    assert "10 000 cotisants, 8 000 allocataires observés en 2024" in carco
    assert "nombres arrondis" in carco
    # Kerialis, rapport annuel 2025, p. 9 : « 21 008 retraités » assurés.
    assert "21 008" in net(_fiche(corps, "kerialis"))
    # CPCEA : 101,2 millions d'euros de cotisations et 33,9 de prestations en 2024.
    # CCPMA : 201 et 134 millions (rapports sur la solvabilité, exercice 2024).
    for ident, encaisse, verse in (("cpcea_retraite_supplementaire", "101", "34"),
                                   ("ccpma_retraite_supplementaire", "201", "134")):
        fiche = net(_fiche(corps, ident))
        assert f"{encaisse} millions" in fiche and f"{verse} millions" in fiche, ident
    # Courses de chevaux : 532 millions d'euros dus aux retraités fin 2024, que
    # France Galop publie dans ses comptes (p. 95 : 531,62 M€).
    assert "532 millions" in net(_fiche(corps, "orpesc"))
