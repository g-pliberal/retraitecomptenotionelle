"""Le régime des marins, lu au droit.

Trois fiches de la carte, lues au droit le 2 novembre 2026 (action 130) dans
les rédactions du code des pensions de retraite des marins — le décret
n° 68-292 du 21 mars 1968 le crée en abrogeant la loi du 12 avril 1941, le
décret n° 79-791 du 13 septembre 1979 remplace son article R. 14, le décret
n° 85-1159 du 5 novembre 1985 son article R. 13, le décret n° 99-265 du
1er avril 1999 lui ajoute R. 31 —, dans les articles du code des transports
qui reprennent sa partie législative depuis le 1er décembre 2010, et, depuis
le 24 novembre 2026, dans la loi du 12 avril 1941 et la loi n° 48-1469 du
22 septembre 1948, lues sur les fac-similés du Journal officiel :
l'ouverture de la pension d'ancienneté à cinquante ans et le plafond de ses
annuités avant cinquante-cinq ans (`marins_ouverture_cinquante_ans`), la
bonification pour enfants (`marins_bonification_enfants`), le salaire de
référence (`marins_salaire_de_reference`).

Chaque paramètre d'une version porte le nom du champ de la période qui le
porterait. La fiche de régime `regimes/marins.yaml`, en lignes datées au jour
depuis 1930, en porte la valeur ; sinon, la fiche déclare l'écart, et le test qui
suit `ECARTS_DECLARES` le tient, cas par cas. Une période couvre des années
entières : une version qui commence en cours d'année se confronte aux années
qu'elle couvre en entier.
"""

from __future__ import annotations

import csv
import math
import sqlite3
from datetime import date

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.noyau import carte
from retraite_notionnelle.donnees.regimes import lire_fiche_de_regime
from outils_fiches import periodes_ecrites

LOT = ("marins_ouverture_cinquante_ans", "marins_bonification_enfants",
       "marins_salaire_de_reference")
REFERENCE = RACINE_DONNEES / "reference"
PERIODES = periodes_ecrites(lire_fiche_de_regime(REFERENCE / "regimes" / "marins.yaml"))
#: La première année de la fiche de régime, et la dernière que les
#: confrontations parcourent.
DEBUT, HORIZON = 1930, 2050
#: Les versions du salaire de référence qui lisent la règle de R. 11 et de
#: R. 12, dans le code depuis 1968 ; celle de la loi n° 48-1469 en lit la
#: devancière, les nouveaux articles 12 et 13 de la loi de 1941.
SALAIRE = ("code_de_1968", "contrats_simultanes")
#: Les versions d'avant 1948, la loi du 12 avril 1941 et celle qu'elle
#: abroge, présumée pareille : une pension de base et un supplément sur le
#: salaire moyen des DIX dernières années (article 14).
AVANT_1948 = ("avant_1941", "loi_du_12_avril_1941")

#: Ce que le modèle fait autrement que le droit : la fiche, la version, le
#: champ que la version lit et que la période des marins porte autrement, ou
#: ne porte pas, et l'article que cite l'approximation qui le déclare.
#: La bonification ne compte que l'enfant élevé jusqu'à seize ans (1941), neuf
#: ans avant ses seize ans (1979), conditions que le modèle n'oppose pas ; le
#: salaire de référence est, de 1941 à 1947, le salaire moyen des dix dernières
#: années, de 1948 à 1968 la dernière catégorie tenue un an, depuis 1968 la
#: catégorie des trente-six derniers mois, ou de fonctions supérieures tenues
#: cinq ans, sur des services décomptés au semestre depuis 1948, quand le
#: modèle prend la catégorie de la dernière année, rangée par le revenu, et
#: compte au trimestre. L'abattement au-delà de huit fois le traitement de
#: l'indice 100 (R. 11, 3°), la période le porte depuis le 3 novembre 2026, et
#: celui de six fois le minimum vital (1948) depuis le 24 novembre : ils ne
#: sont pas des écarts. Le plafond de vingt-cinq annuités sans exception avant
#: le 7 novembre 1985 non plus : la fiche de régime, coupée au jour, le porte.
ECARTS_DECLARES = [
    ("marins_bonification_enfants", "loi_du_12_avril_1941", "age_de_fin_d_education",
     "article 16"),
    ("marins_bonification_enfants", "neuf_ans_d_education", "annees_d_education", "R. 14"),
    ("marins_bonification_enfants", "neuf_ans_d_education", "age_de_fin_d_education", "R. 14"),
    *[("marins_salaire_de_reference", version, "mois_de_reference", "article 14")
      for version in AVANT_1948],
    *[("marins_salaire_de_reference", "loi_n_48_1469", champ, article)
      for champ, article in (("mois_de_reference", "article 12"),
                             ("annees_de_fonctions_superieures", "article 12"),
                             ("mois_du_decompte_des_services", "article 13"))],
    *[("marins_salaire_de_reference", version, champ, article)
      for version in SALAIRE
      for champ, article in (("mois_de_reference", "R. 11"),
                             ("annees_de_fonctions_superieures", "R. 11"),
                             ("mois_du_decompte_des_services", "R. 12"))],
    ("marins_salaire_de_reference", "contrats_simultanes", "contrats_simultanes", "R. 31"),
]

#: Le traitement de l'indice 100, en indice majoré : l'article 7 du décret
#: n° 85-1148 du 24 octobre 1985 le fixe « pour l'application des
#: dispositions législatives et réglementaires se référant au traitement de
#: l'indice 100 prévu par le décret du 10 juillet 1948 » jusqu'au 30 juin
#: 2008, « au traitement de l'indice 100 ou de l'indice brut 100 » depuis :
#: « ce traitement est constitué par le traitement afférent à l'indice majoré
#: 208 » au 1er janvier 2024. La date d'effet de chaque rédaction — celle que
#: le décret modificatif écrit (« à compter du 1er juillet 1998 »…) quand la
#: base LEGI date la rédaction de sa publication —, l'indice qu'elle écrit, et
#: son identifiant LEGI. Une rédaction qui ne change pas l'indice n'y est pas.
#: En mai et juin 2001, l'alinéa dit encore 164 : le décret n° 2001-370 ne le
#: touche pas, et le n° 2001-559, qui y remplace « l'indice majoré 169 », vise
#: un mot qu'il ne porte pas.
INDICE_100 = [
    ("1985-11-05", 150, "LEGIARTI000006454537"),
    ("1986-02-07", 152, "LEGIARTI000006454538"),
    ("1988-10-01", 154, "LEGIARTI000006454539"),
    ("1989-02-01", 155, "LEGIARTI000006454540"),
    ("1990-01-01", 156, "LEGIARTI000006454541"),
    ("1991-08-01", 158, "LEGIARTI000006454542"),
    ("1998-07-01", 160, "LEGIARTI000006454544"),
    ("1999-04-01", 161, "LEGIARTI000006454545"),
    ("1999-07-01", 163, "LEGIARTI000006454546"),
    ("1999-12-01", 164, "LEGIARTI000006454547"),
    ("2001-07-01", 172, "LEGIARTI000006454550"),
    ("2004-07-01", 174, "LEGIARTI000006454552"),
    ("2005-07-01", 186, "LEGIARTI000006454554"),
    ("2006-07-01", 190, "LEGIARTI000006454555"),
    ("2006-11-01", 191, "LEGIARTI000006454556"),
    ("2007-07-01", 194, "LEGIARTI000006454557"),
    ("2008-05-01", 199, "LEGIARTI000018728042"),
    ("2008-07-01", 201, "LEGIARTI000019111495"),
    ("2009-07-01", 203, "LEGIARTI000020817875"),
    ("2024-01-01", 208, "LEGIARTI000047751780"),
]


def _versions(nom: str) -> list[dict]:
    versions = carte.fiches()[nom].get("versions") or []
    assert versions, f"{nom} n'a pas de versions"
    return versions


def _bornes(version: dict) -> list:
    return version["bornes"]["liquidation.date_effet"]


def _annees_entieres(debut: date | None, fin: date | None) -> range:
    """Les années civiles que [debut, fin) couvre en entier, depuis 1930."""
    premiere = DEBUT if debut is None else debut.year + (debut.timetuple().tm_yday > 1)
    return range(max(premiere, DEBUT), HORIZON + 1 if fin is None else fin.year)


def _periode(annee: int) -> dict:
    return next(p for p in PERIODES
                if p["debut"] <= annee and (p["fin"] is None or annee <= p["fin"]))


def _valeur(valeur):
    """Une valeur comparable : un barème, liste dans le YAML, en tuple."""
    return tuple(valeur) if isinstance(valeur, list) else valeur


def _portes(version: dict, champ: str) -> set:
    """Les valeurs que la période des marins porte pour ce champ, sur les
    années que la version couvre en entier ; ``None`` si elle n'en porte pas."""
    return {_valeur(_periode(annee).get(champ)) for annee in _annees_entieres(*_bornes(version))}


def test_chaque_version_nait_du_texte_qui_la_coupe():
    """Chaque fiche du lot couvre toute date d'effet ; chaque version commence
    le jour où entre en vigueur le texte qui la fait naître (`nee_de`), qu'elle
    cite parmi ses textes."""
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
                assert texte["en_vigueur"] == _bornes(version)[0], (nom, version["id"])


def test_la_periode_des_marins_porte_ce_que_chaque_version_lit():
    """Sur chaque année que la version couvre en entier, la période des marins
    porte la valeur que la version lit, sous le même nom, ou l'écart est
    déclaré."""
    declares = {(nom, version, champ) for nom, version, champ, _ in ECARTS_DECLARES}
    for nom in LOT:
        for version in _versions(nom):
            for champ, lu in (version["contenu"].get("parametres") or {}).items():
                if (nom, version["id"], champ) not in declares:
                    assert _portes(version, champ) == {_valeur(lu)}, (nom, version["id"], champ)


@pytest.mark.parametrize("nom, version, champ, article", ECARTS_DECLARES)
def test_ce_que_le_modele_fait_autrement_la_fiche_le_declare(nom, version, champ, article):
    """La version lit une valeur — rien, quand le droit n'a pas encore ce que
    le modèle sert — que la période des marins ne porte sur aucune des années
    qu'elle couvre ; une approximation de la fiche touche cette version et
    cite l'article qui la fonde."""
    fiche = carte.fiches()[nom]
    lue = next(v for v in fiche["versions"] if v["id"] == version)
    valeur = _valeur(lue["contenu"]["parametres"][champ])
    assert valeur not in _portes(lue, champ), (nom, version, champ)
    assert any(version in (a.get("version") or []) and article in str(a.get("textes") or "")
               for a in fiche.get("approximations") or []), (nom, version, article)


def _lignes(relatif: str) -> list[dict]:
    with (REFERENCE / relatif).open(encoding="utf-8", newline="") as flux:
        return list(csv.DictReader(ligne for ligne in flux if not ligne.startswith("#")))


def test_le_traitement_de_l_indice_100_est_celui_que_fixe_l_article_7_du_decret_85_1148():
    """La série que le modèle lit, `legislation/indice_100_fonction_publique.csv`,
    est celle des rédactions de l'article 7 (`INDICE_100`), date pour date."""
    lignes = _lignes("legislation/indice_100_fonction_publique.csv")
    assert [(l["date_effet"], int(l["indice_majore"]), l["legi"]) for l in lignes] == INDICE_100
    assert {l["fiabilite"] for l in lignes} == {"haute"}


def _texte_legi(identifiant: str) -> str | None:
    base = RACINE_DONNEES / "brut" / "dila" / "legi.sqlite"
    if not base.exists():
        return None
    with sqlite3.connect(base) as connexion:
        ligne = connexion.execute("select texte from doc where id = ?", (identifiant,)).fetchone()
    return ligne[0] if ligne else None


@pytest.mark.parametrize("debut, indice, legi", INDICE_100)
def test_chaque_indice_se_relit_dans_sa_redaction_de_l_article_7(debut, indice, legi):
    """Le premier alinéa de chaque rédaction, dans l'index LEGI du dépôt quand il
    est là : il vise le traitement de l'indice 100, et le constitue de celui de
    l'indice majoré que la série porte."""
    texte = _texte_legi(legi)
    if texte is None:
        pytest.skip("l'index LEGI n'est pas récupéré (dila_index.py legi --recuperer)")
    alinea = texte[texte.index("Pour l'application"):]
    alinea = alinea[:alinea.index(".")]
    assert "se référant au traitement de l'indice 100" in alinea, legi
    assert alinea.endswith(f"constitué par le traitement afférent à l'indice majoré {indice}") \
        or f"l'indice majoré {indice} (indice brut 100)" in alinea, (legi, alinea)


def _indice_au(jour: str) -> int | None:
    connus = [indice for debut, indice, _ in INDICE_100 if debut <= jour]
    return connus[-1] if connus else None


#: Les mois où la série, qui suit la lettre de l'article 7, s'écarte du barème A
#: du décret n° 82-1105 que le dépôt tient (`grilles/bareme/indices.csv`) pour
#: l'indice brut 100 — mois : (série, barème). De décembre 1985 à février 1986,
#: le barème que le décret n° 86-166 remplace « à compter du 1er janvier 1985 »
#: donne déjà 152, quand l'article 7 dit 150 jusqu'au 7 février 1986 ; en mai et
#: juin 2001, le barème donne 169, quand le premier alinéa de l'article 7, que le
#: décret n° 2001-370 ne touche pas, dit encore 164.
ECARTS_AU_BAREME_A = {
    "1985-12-01": (150, 152), "1986-01-01": (150, 152), "1986-02-01": (150, 152),
    "2001-05-01": (164, 169), "2001-06-01": (164, 169),
}


def test_la_serie_ne_s_ecarte_du_bareme_a_que_la_ou_la_fiche_le_declare():
    """Au premier de chaque mois, de décembre 1985 à décembre 2026, l'indice de
    la série est celui que le barème A donne à l'indice brut 100, sauf aux mois
    de `ECARTS_AU_BAREME_A` ; et la fiche déclare ce choix de la lettre de
    l'article 7 contre le barème."""
    bareme = [(l["debut"], l["fin"] or "9999-12-31", int(l["indice_majore"]))
              for l in _lignes("grilles/bareme/indices.csv") if l["indice_brut"] == "100"]
    ecarts = {}
    for annee in range(1985, 2027):
        for mois in range(1, 13):
            jour = f"{annee}-{mois:02d}-01"
            if jour < "1985-12-01":
                continue
            lu = next(indice for debut, fin, indice in bareme if debut <= jour <= fin)
            if _indice_au(jour) != lu:
                ecarts[jour] = (_indice_au(jour), lu)
    assert ecarts == ECARTS_AU_BAREME_A
    fiche = carte.fiches()["marins_salaire_de_reference"]
    assert any("barème A" in str(a.get("ecart")) and "2001-370" in str(a.get("ecart"))
               for a in fiche.get("approximations") or [])


def test_aucune_categorie_n_a_atteint_le_plafond_de_r_11_de_2005_a_2026():
    """R. 11, 3° : « Lorsque le salaire ainsi défini excède huit fois le montant
    du traitement brut correspondant à l'indice 100 dans la fonction publique,
    la portion dépassant cette limite n'est comptée que pour moitié. » Le
    traitement de l'indice 100 est celui de l'indice majoré 208 depuis le
    1er janvier 2024 (article 7 du décret n° 85-1148), au point de 59,0734 €
    (5 907,34 € pour cent points, article 3) : 208 × 59,0734 = 12 287,2672 €,
    et le plafond vaut huit fois plus, 98 298,1376 €. La vingtième catégorie de
    l'arrêté de 2026, 76 867,05 €, en reste loin ; et d'une année à l'autre,
    aucun forfait publié depuis 2005 n'atteint le plafond de son 1er janvier,
    le plus bas de l'année. De 1985 à 2004 :
    `test_de_1985_a_2004_la_vingtieme_categorie_lue_reste_sous_le_plafond`."""
    lus = _versions("marins_salaire_de_reference")[-1]["contenu"]["parametres"]
    points = {int(l["annee"]): float(l["valeur"])
              for l in _lignes("legislation/point_indice_fonction_publique.csv")}
    grilles: dict[int, dict[int, float]] = {}
    for ligne in _lignes("regimes/salaires_forfaitaires.csv"):
        if ligne["regime"] == "marins" and int(ligne["annee"]) >= 2005:
            grilles.setdefault(int(ligne["annee"]), {})[int(ligne["categorie"])] = float(
                ligne["montant_annuel"])
    plafond_2026 = lus["plafond_en_traitements_de_l_indice_100"] * _indice_au("2026-01-01") \
        * points[2026]
    assert round(plafond_2026, 4) == 98298.1376
    assert grilles[2026][20] == 76867.05
    assert sorted(grilles) == list(range(2005, 2027))
    for annee, grille in grilles.items():
        plafond = 8 * _indice_au(f"{annee}-01-01") * points[annee]
        assert max(grille.values()) < plafond, annee


def test_avant_le_5_novembre_1985_le_plafond_n_est_pas_lu_et_la_fiche_le_declare():
    """Les décrets de rémunération de 1968 à 1985 (n° 68-566, n° 70-393,
    n° 74-652 et leurs modifications) ne sont, dans les index du dépôt, qu'en
    analyses : la série s'ouvre sur la rédaction d'origine de l'article 7, au
    5 novembre 1985. Avant, le modèle n'abat pas, et une approximation de la
    fiche le déclare, pour les deux versions qui abattent — celle de la loi
    n° 48-1469, au-delà de six fois le minimum vital, et celle du code de
    1968."""
    assert INDICE_100[0][0] == "1985-11-05"
    fiche = carte.fiches()["marins_salaire_de_reference"]
    assert any({"loi_n_48_1469", "code_de_1968"} <= set(a.get("version") or [])
               and "85-1148" in str(a.get("textes") or "")
               for a in fiche.get("approximations") or [])


# ---------------------------------------------------------------------------
# L'abattement dans le moteur
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def simulateur():
    from facade import Simulateur

    return Simulateur()


@pytest.mark.parametrize("annee, mois, attendu", [
    # 8 × 208 × 59,0734 : l'indice du 1er janvier 2024, le point de 2026.
    (2026, 1, 98298.1376),
    # 8 × 156 × 43,0973 : l'indice du 1er janvier 1990, le point de 1990.
    (1990, 1, 53785.4304),
    # 8 × 199 × 54,4113, puis 8 × 201 × 54,4113 : le décret n° 2008-622 change
    # l'indice au 1er juillet 2008, le point de l'année reste celui du 1er janvier.
    (2008, 6, 86622.7896),
    (2008, 7, 87493.3704),
    # 8 × 150 × 38,5544 : la rédaction d'origine, au 5 novembre 1985.
    (1985, 12, 46265.28),
    # Avant elle, rien n'est lu.
    (1985, 10, None),
])
def test_le_plafond_est_huit_fois_le_traitement_de_l_indice_100_a_la_date_d_effet(
        simulateur, annee, mois, attendu):
    from facade import liquider

    moteur = simulateur.scenario_actuel
    periode = simulateur.catalogue["marins"].a_la_date(f"{annee}-{mois:02d}-01")
    plafond = liquider.plafond_du_salaire_de_reference(moteur, periode, annee, mois)
    if attendu is None:
        assert plafond is None
    else:
        assert plafond == pytest.approx(attendu, abs=1e-6)
    # Le régime général n'a pas de tel plafond.
    general = simulateur.catalogue["regime_general"].a_la_date(f"{annee}-{mois:02d}-01")
    assert liquider.plafond_du_salaire_de_reference(moteur, general, annee, mois) is None


def test_la_portion_au_dela_du_plafond_ne_compte_que_pour_moitie():
    """100 000 € au plafond de 2026 : 98 298,1376 + (100 000 − 98 298,1376) / 2
    = 99 149,0688 € ; la vingtième catégorie de 2026, sous le plafond, reste
    entière."""
    from facade import liquider

    assert liquider.abattre_au_dela_du_plafond(100000.0, 98298.1376, 0.5) == pytest.approx(
        99149.0688, abs=1e-9)
    assert liquider.abattre_au_dela_du_plafond(76867.05, 98298.1376, 0.5) == 76867.05


def test_le_marin_qui_passe_le_plafond_liquide_un_salaire_abattu(simulateur):
    """Un marin né le 1er janvier 1990, à quatre fois le salaire moyen, part à
    cinquante-cinq ans et demi, le 1er juillet 2045 : vingtième catégorie. Son
    forfait, la grille de 2026 portée par les hausses des pensions (code des
    transports, L. 5553-5), passe le plafond, que le point, sans décret au-delà
    de 2027, garde à 98 298,1376 € : il liquide le plafond et la moitié de ce qui
    le dépasse, et le détail le dit."""
    from facade import SALAIRE_MOYEN

    carriere = simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="marin", age_debut=20,
        age_liquidation=55.5, niveau_salaire=4.0, profil_carriere="plat", jour_naissance=1)
    ligne = carriere.ligne(2045)
    _, categorie, _ = simulateur.scenario_actuel.grilles.forfait(
        "marins", 2045, ligne.revenu_annualise, SALAIRE_MOYEN)
    [en_2026] = [float(l["montant_annuel"]) for l in _lignes("regimes/salaires_forfaitaires.csv")
                 if (l["regime"], l["annee"], l["categorie"]) == ("marins", "2026", "20")]
    hausses, _ = simulateur.scenario_actuel.revalorisations_pensions.generale(
        date(2026, 4, 1), date(2045, 4, 1), False, 0.0)
    forfait = en_2026 * hausses
    assert categorie == 20 and forfait > 98298.1376
    attendu = 98298.1376 + (forfait - 98298.1376) / 2
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "marins")
    assert f"SR {attendu:,.2f} €" in pension.detail
    assert "compté pour moitié au-delà de 98,298.14 €" in pension.detail


# ---------------------------------------------------------------------------
# La grille lue, et le plafond : ce que la fiche déclare
# ---------------------------------------------------------------------------

#: Le montant de la grille du 1er janvier 1995 que l'index JORF du dépôt garde,
#: dans un rectificatif : l'année, la catégorie, le forfait annuel en euros,
#: l'identifiant. « Pour le salaire forfaitaire par mois de la 13e catégorie, au
#: lieu de: << 14 773,03 >>, lire: << 14 733,03 >> » (arrêté du 31 janvier 1995,
#: qui corrige celui du 29 décembre 1994, « pour compter du 1er janvier 1995 ») :
#: 14 733,03 × 12 = 176 796,36 F par an, au taux de « 6,55957 F pour un euro »
#: (paragraphe d'explication publié avec le décret n° 2001-1203, après ses
#: signatures). L'arrêté du 29 décembre 1994 n'est pas transcrit : pour 1995, le
#: modèle prend la grille du 1er juillet, celle de l'arrêté du 30 juin 1995.
RECTIFICATIF_DE_1995 = (1995, 13, 14733.03 * 12 / 6.55957, "JORFARTI000002373607")
#: La grille du 1er janvier 1995 ne vaut que six mois : l'arrêté du 30 juin 1995
#: « portant majoration des salaires forfaitaires » les modifie « pour compter du
#: 1er juillet 1995, conformément au tableau ci-joint » (article 1er), tableau
#: que l'index renvoie au Journal officiel imprimé (« Vous pouvez consulter le
#: tableau dans le JO no 0164 du 16/07/95 Page 10596 »), où le dépôt le lit ;
#: l'arrêté du 30 décembre 1995, « pour compter du 1er janvier 1996 » (article 1er).
GRILLES_DE_1995 = ("JORFARTI000001014013", "JORFARTI000001014119", "JORFARTI000001593286")
#: Le point de cent indices majorés que l'article 3 du décret n° 85-1148 « est
#: fixée à » le 1er janvier de chaque année de 1986 à 2007, et le 1er décembre
#: 1985 : jour : (ce que la rédaction en vigueur ce jour-là écrit, rédaction). En
#: 1994, l'alinéa suivant fixe 31 018 F « pour les agents dont l'indice majoré est
#: inférieur ou égal à 275 » : le texte ne dit pas lequel des deux fait le
#: traitement de l'indice 100 ; le test prend 30 926 F, le plus bas, qui ne peut
#: que relever le rapport du forfait au plafond.
POINT_DE_L_ARTICLE_3 = {
    "1985-12-01": ("26428 F", "LEGIARTI000006454423"),
    "1986-01-01": ("26428 F", "LEGIARTI000006454423"),
    "1987-01-01": ("26428 F", "LEGIARTI000006454423"),
    "1988-01-01": ("26 719 F", "LEGIARTI000006454426"),
    "1989-01-01": ("27 523 F à compter du 1er septembre 1988", "LEGIARTI000006454428"),
    "1990-01-01": ("28 270 F à compter du 1er janvier 1990", "LEGIARTI000006454431"),
    "1991-01-01": ("28 973 F à compter du 1er décembre 1990", "LEGIARTI000006454433"),
    "1992-01-01": ("29 408 F à compter du 1er novembre 1991", "LEGIARTI000006454434"),
    "1993-01-01": ("30 190 F à compter du 1er octobre 1992", "LEGIARTI000006454436"),
    "1994-01-01": ("30 926 F à compter du 1er janvier 1994", "LEGIARTI000006454438"),
    "1995-01-01": ("31 422 F à compter du 1er décembre 1994", "LEGIARTI000006454440"),
    "1996-01-01": ("32 244 F à compter du 1er novembre 1995", "LEGIARTI000006454442"),
    "1997-01-01": ("32 244 F à compter du 1er novembre 1995", "LEGIARTI000006454442"),
    "1998-01-01": ("32 567 F à compter du 1er octobre 1997", "LEGIARTI000006454444"),
    "1999-01-01": ("32 990 F à compter du 1er novembre 1998", "LEGIARTI000006454446"),
    "2000-01-01": ("33 419 F à compter du 1er décembre 1999", "LEGIARTI000006454448"),
    "2001-01-01": ("33 586 F à compter du 1er décembre 2000", "LEGIARTI000006454449"),
    "2002-01-01": ("5 181,75 Euros à compter du 1er janvier 2002", "LEGIARTI000006454452"),
    "2003-01-01": ("5 249,33 Euros à compter du 1er décembre 2002", "LEGIARTI000006454454"),
    "2004-01-01": ("5 275,58 Euros à compter du 1er janvier 2004", "LEGIARTI000006454455"),
    "2005-01-01": ("5 275,58 Euros à compter du 1er janvier 2004", "LEGIARTI000006454455"),
    "2006-01-01": ("5 371,10 Euros à compter du 1er novembre 2005", "LEGIARTI000006454458"),
    "2007-01-01": ("5 397,95 Euros à compter du 1er juillet 2006", "LEGIARTI000006454459"),
}
#: Du 1er janvier au 30 novembre 1994, l'article 3 fixe deux points : après
#: l'alinéa que `POINT_DE_L_ARTICLE_3` cite, « Par dérogation à l'alinéa
#: précédent, la valeur annuelle du traitement et de la solde afférents à
#: l'indice 100 majoré et soumis aux retenues pour pension est fixée, pour les
#: agents dont l'indice majoré est inférieur ou égal à 275, à 31 018 F à compter
#: du 1er janvier 1994. » La rédaction suivante, du 19 juillet au 30 novembre
#: 1994, relève l'un et l'autre « à compter du 1er août 1994 » — rédaction :
#: (l'alinéa général, la dérogation).
POINTS_DE_1994 = {
    "LEGIARTI000006454438": ("30 926 F à compter du 1er janvier 1994",
                             "31 018 F à compter du 1er janvier 1994"),
    "LEGIARTI000006454439": ("31 080 F à compter du 1er août 1994",
                             "31 173 F à compter du 1er août 1994"),
}


def _point(ecrit: str) -> float:
    """Le traitement d'un point d'indice majoré, en euros, que l'article 3 écrit
    pour cent : en francs jusqu'en 2001, au taux de 6,55957 F pour un euro."""
    montant, unite = ecrit.split(" à compter")[0].rsplit(" ", 1)
    cent_points = float(montant.replace(" ", "").replace(",", "."))
    return cent_points / 100 / (6.55957 if unite == "F" else 1)


def _plafond_du_texte(jour: str) -> float:
    """Huit fois (R. 11, 3°) le traitement de l'indice majoré que l'article 7 fait
    correspondre à l'indice 100 ce jour-là (`INDICE_100`), au point de l'article 3
    (`POINT_DE_L_ARTICLE_3`)."""
    return 8 * _indice_au(jour) * _point(POINT_DE_L_ARTICLE_3[jour][0])


@pytest.mark.parametrize("jour", POINT_DE_L_ARTICLE_3)
def test_chaque_point_se_relit_dans_sa_redaction_de_l_article_3(jour):
    """Dans l'index LEGI du dépôt quand il est là : la rédaction de l'article 3
    est celle du décret n° 85-1148, en vigueur ce jour-là, et fixe le point de
    cent indices à ce que `POINT_DE_L_ARTICLE_3` en écrit."""
    ecrit, legi = POINT_DE_L_ARTICLE_3[jour]
    base = RACINE_DONNEES / "brut" / "dila" / "legi.sqlite"
    if not base.exists():
        pytest.skip("l'index LEGI n'est pas récupéré (dila_index.py legi --recuperer)")
    with sqlite3.connect(base) as connexion:
        debut, fin, num, titre, texte = connexion.execute(
            "select date, fin, num, titre, texte from doc where id = ?", (legi,)).fetchone()
    assert num == "3" and "85-1148" in titre, legi
    assert debut <= jour < (fin or "9999-12-31"), (legi, debut, fin)
    assert "afférents à l'indice 100 majoré" in texte
    assert f"est fixée à {ecrit}" in texte or f"puis à {ecrit}" in texte, legi


def test_sans_l_index_chaque_point_se_recoupe_dans_la_serie_que_le_modele_lit(simulateur):
    """L'index LEGI n'est pas récupéré sur GitHub. Sans lui, chaque point de
    `POINT_DE_L_ARTICLE_3`, recopié de sa rédaction, se recoupe au dix-millième
    d'euro, où elle s'arrondit, dans la série que le modèle lit
    (`legislation/point_indice_fonction_publique.csv`, le point du 1er janvier),
    et le plafond du modèle ce jour-là vaut huit fois l'indice de l'article 7
    (`INDICE_100`) fois ce point : un point faussé, dans le test ou dans la
    série, ou pris dans une autre rédaction, fait échouer ce test. Deux jours
    s'écartent, déclarés : le 1er décembre 1985, la série porte le point du
    1er janvier 1985, d'avant le décret n° 85-1148, et ce jour-là se recoupe par
    le 1er janvier 1986, de la même rédaction ; en 1994, la série porte la
    moyenne des deux points de l'article 3 (`POINTS_DE_1994`), convention que la
    fiche déclare."""
    from facade import liquider

    points = {int(l["annee"]): float(l["valeur"])
              for l in _lignes("legislation/point_indice_fonction_publique.csv")}
    moteur = simulateur.scenario_actuel
    assert POINT_DE_L_ARTICLE_3["1985-12-01"] == POINT_DE_L_ARTICLE_3["1986-01-01"]
    for jour, (ecrit, legi) in POINT_DE_L_ARTICLE_3.items():
        annee, mois = int(jour[:4]), int(jour[5:7])
        if annee == 1985:
            continue
        lu = sum(map(_point, POINTS_DE_1994[legi])) / 2 if annee == 1994 else _point(ecrit)
        assert round(lu, 4) == points[annee], (jour, lu, points[annee])
        plafond = liquider.plafond_du_salaire_de_reference(
            moteur, simulateur.catalogue["marins"].a_la_date(f"{annee}-{mois:02d}-01"), annee, mois)
        assert plafond == pytest.approx(8 * _indice_au(jour) * points[annee], abs=1e-6), jour


def test_en_1994_le_texte_ne_dit_pas_lequel_des_deux_points_fait_le_plafond_et_la_fiche_le_dit(
        simulateur):
    """Du 1er janvier au 30 novembre 1994, l'article 3 fixe deux points
    (`POINTS_DE_1994`), et ni lui ni l'article 7 ne disent lequel fait le
    traitement de l'indice 100. Au 1er janvier, à l'indice majoré 158, le plafond
    du droit vaut 8 × 158 × 309,26 F = 390 904,64 F, soit 59 593,03 €, ou
    8 × 158 × 310,18 F = 392 067,52 F, soit 59 770,31 € ; le modèle prend
    8 × 158 × 47,2165 = 59 681,66 €, au point de la série, leur moyenne, qu'aucun
    alinéa n'écrit : à 88,65 € au plus de la valeur du droit ; et le salaire de
    référence, compté pour moitié au-delà du plafond, à 44,33 € au plus (calcul
    posé à la main dans la note des retouches de R-M1-ter, le 3 novembre 2026).
    Du 1er août au 30 novembre, le plafond du modèle est sous les deux lectures.
    La vingtième catégorie de la grille lue de 1994 reste sous l'une et l'autre.
    La fiche déclare cette convention du modèle et son effet au plus."""
    from facade import liquider

    moteur = simulateur.scenario_actuel
    periode = simulateur.catalogue["marins"].a_la_date("1994-01-01")
    janvier, aout = POINTS_DE_1994.values()
    assert janvier[0] == POINT_DE_L_ARTICLE_3["1994-01-01"][0]
    general, derogation = (8 * _indice_au("1994-01-01") * _point(ecrit) for ecrit in janvier)
    modele = liquider.plafond_du_salaire_de_reference(moteur, periode, 1994, 1)
    assert [round(x, 2) for x in (general, modele, derogation)] == [59593.03, 59681.66, 59770.31]
    proche, ecart = sorted((modele - general, derogation - modele))
    assert (round(proche, 2), round(ecart, 2), round(ecart / 2, 2)) == (88.63, 88.65, 44.33)
    en_aout = liquider.plafond_du_salaire_de_reference(moteur, periode, 1994, 8)
    assert all(en_aout < 8 * _indice_au("1994-08-01") * _point(ecrit) for ecrit in aout)
    assert 1994 in _annees_publiees() and _forfait_du_modele(simulateur, 1994, 20) < general
    for legi, (alinea, par_derogation) in POINTS_DE_1994.items():
        texte = _texte_legi(legi)
        if texte is not None:
            assert f"est fixée à {alinea}" in texte, legi
            assert f"inférieur ou égal à 275, à {par_derogation}" in texte, legi
    declaree = next(a for a in carte.fiches()["marins_salaire_de_reference"]["approximations"]
                    if "LEGIARTI000006454438" in a["ecart"])
    dit = declaree["ecart"] + " " + declaree["effet"]
    assert declaree["version"] == ["code_de_1968"] and "convention du modèle" in dit
    assert all(legi in dit for legi in POINTS_DE_1994)
    assert all(f"{_euros(montant)} €" in dit
               for montant in (general, derogation, modele, proche, ecart, ecart / 2)), dit
    assert f"({100 * ecart / modele:.2f} %)".replace(".", ",") in dit


def _euros(montant: float) -> str:
    return f"{montant:,.2f}".replace(",", " ").replace(".", ",")


def _dixiemes(valeur: float, vers_le_haut: bool = False) -> str:
    arrondi = math.ceil(valeur * 10) / 10 if vers_le_haut else round(valeur, 1)
    return f"{arrondi:.1f}".replace(".", ",")


def _annees_publiees() -> list[int]:
    return sorted({int(l["annee"]) for l in _lignes("regimes/salaires_forfaitaires.csv")
                   if l["regime"] == "marins"})


def _forfait_du_modele(simulateur, annee: int, categorie: int) -> float:
    """Le forfait d'une catégorie tel que le moteur le range : celui de la grille
    lue, à son niveau, l'année qu'elle couvre ; une année sans grille lue, celui de
    l'année lue la plus proche — la plus ancienne à égale distance —, ramené par
    le salaire moyen, estimé."""
    from facade import SALAIRE_MOYEN, salaire_moyen_annuel
    from retraite_notionnelle.donnees.chargement import Fiabilite

    publiees = _annees_publiees()
    ancre = min(publiees, key=lambda a: (abs(a - annee), a))
    moyen = lambda a: salaire_moyen_annuel(simulateur.macro, a)  # noqa: E731
    attendu = _grille(ancre)[categorie] * moyen(annee) / moyen(ancre)
    forfait, rangee, fiabilite = simulateur.scenario_actuel.grilles.forfait(
        "marins", annee, attendu, SALAIRE_MOYEN)
    assert rangee == categorie and forfait == pytest.approx(attendu, rel=1e-12)
    assert (fiabilite == Fiabilite.ESTIMEE) == (annee not in publiees), annee
    return forfait


def _limite_de_la_grille() -> str:
    fiche = carte.fiches()["marins_salaire_de_reference"]
    limite = next(a for a in fiche["approximations"] if "arrêtés annuels" in str(a["textes"]))
    return limite["ecart"] + " " + limite["effet"]


def test_la_grille_de_1995_est_celle_du_1er_juillet_et_la_fiche_dit_l_ecart_du_premier_semestre():
    """Le modèle n'a qu'une grille par année, celle du 1er juillet : pour 1995,
    celle de l'arrêté du 30 juin 1995, lue sur le fac-similé du Journal officiel
    (n° 164 du 16 juillet 1995, p. 10596), où la 13e catégorie vaut 177 680,32 F
    par an, soit 27 087,19 €. Du 1er janvier au 30 juin 1995, la grille en vigueur
    est celle de l'arrêté du 29 décembre 1994, dont l'index garde un montant, que
    corrige l'arrêté du 31 janvier 1995 (`RECTIFICATIF_DE_1995`) : 176 796,36 F par
    an, soit 26 952,43 €. Le modèle en est 0,5 % plus haut pour le marin de la 13e
    catégorie dont la pension prend effet au premier semestre de 1995. La fiche le
    dit, avec le rectificatif, le paragraphe d'explication qui donne le taux du
    franc, et les textes qui bornent le semestre."""
    annee, categorie, reel, identifiant = RECTIFICATIF_DE_1995
    modele = _grille(annee)[categorie]
    assert round(reel, 2) == 26952.43
    assert modele == round(177680.32 / 6.55957, 2) == 27087.19
    dit = _limite_de_la_grille()
    assert "176 796,36 F" in dit and "26 952,43 €" in dit and identifiant in dit
    assert "paragraphe d'explication" in dit and "JORFTEXT000000580421" in dit
    assert "pour compter du 1er juillet 1995" in dit and "pour compter du 1er janvier 1996" in dit
    assert all(identifiant in dit for identifiant in GRILLES_DE_1995)
    assert f"le modèle prend {_euros(modele)} €" in dit
    assert f"{_dixiemes(100 * (modele / reel - 1))} % plus haut" in dit


def _grille(annee: int) -> dict[int, float]:
    return {int(l["categorie"]): float(l["montant_annuel"])
            for l in _lignes("regimes/salaires_forfaitaires.csv")
            if l["regime"] == "marins" and int(l["annee"]) == annee}


def test_de_1985_a_2004_la_vingtieme_categorie_lue_reste_sous_le_plafond(simulateur):
    """De 1985 à 2004, la grille est lue, et la vingtième catégorie reste sous le
    plafond de R. 11, 3°, posé depuis le texte au 1er janvier (au 1er décembre en
    1985), le plus bas de l'année : huit fois le traitement de l'indice majoré de
    l'article 7, au point de l'article 3 (`_plafond_du_texte`). La fiche écrit où
    le rapport culmine ; de 2005 à 2026,
    `test_aucune_categorie_n_a_atteint_le_plafond_de_r_11_de_2005_a_2026`."""
    rapports = {int(jour[:4]): _forfait_du_modele(simulateur, int(jour[:4]), 20)
                / _plafond_du_texte(jour) for jour in POINT_DE_L_ARTICLE_3
                if int(jour[:4]) < 2005}
    assert sorted(rapports) == list(range(1985, 2005))
    assert set(rapports) <= set(_annees_publiees())
    culmine = max(rapports, key=rapports.get)
    assert rapports[culmine] < 1
    point = next(a for a in carte.fiches()["marins_salaire_de_reference"]["approximations"]
                 if "articles 3 et 5" in str(a["textes"]))["effet"]
    assert f"au plus {_dixiemes(100 * rapports[culmine], True)} % du plafond ({culmine})" in point


def test_avant_1985_les_seuils_de_l_indice_100_se_lisent_sur_la_grille_lue(simulateur):
    """De 1968 à 1984, le traitement de l'indice 100 n'est pas lu : la vingtième
    catégorie de la grille du modèle, lue chaque année, ne passe huit fois ce
    traitement que s'il était celui d'un indice majoré plus bas qu'un seuil, au
    point de l'année. La fiche écrit le seuil de 1968, le plus haut, et l'indice
    majoré entier au-dessus duquel l'abattement n'aurait mordu aucune année."""
    points = {int(l["annee"]): float(l["valeur"])
              for l in _lignes("legislation/point_indice_fonction_publique.csv")}
    seuils = {annee: _forfait_du_modele(simulateur, annee, 20) / (8 * points[annee])
              for annee in range(1968, 1985)}
    plus_haut = max(seuils, key=seuils.get)
    lues = {annee: seuil for annee, seuil in seuils.items() if annee in _annees_publiees()}
    plus_haut_lu = max(lues, key=lues.get)
    avant = next(a for a in carte.fiches()["marins_salaire_de_reference"]["approximations"]
                 if "depuis le 5 novembre 1985" in str(a["textes"]))["effet"]
    assert f"au moins celui de l'indice majoré {math.ceil(seuils[plus_haut])} :" in avant
    assert (f"inférieur à {_dixiemes(seuils[1968])} en 1968, à {_dixiemes(seuils[plus_haut])} "
            f"en {plus_haut}, le plus haut de ces seuils") in avant
    if plus_haut_lu != plus_haut:
        assert f"à {_dixiemes(lues[plus_haut_lu])} en {plus_haut_lu} sur une grille lue" in avant


def test_depuis_2010_la_grille_du_1er_avril_vaut_de_janvier_a_mars_et_la_fiche_le_dit():
    """Depuis 2009, chaque arrêté prend effet au 1er avril (l'index JORF : le
    1er avril 2009, JORFARTI000020481126, puis chaque année) ; le modèle, qui n'a
    qu'une grille par année, celle du 1er juillet, en tire aussi les cotisations de
    janvier à mars, où celle de l'année d'avant reste en vigueur — en 2009, celle du
    1er septembre 2008, que la grille du dépôt ne porte pas : la mesure part de 2010.
    L'écart est la majoration de l'année, 5,6 % au plus, en 2023 : 13 821,60 € pour la
    1re catégorie, contre 13 088,64 € (arrêtés de 2023 et de 2022). La fiche le dit.
    La pension, elle, prend la grille en vigueur le jour où elle commence
    (`tests/test_dernier_salaire_regimes_speciaux.py`)."""
    majorations = {annee: max(_grille(annee)[c] / _grille(annee - 1)[c] - 1
                              for c in range(1, 21))
                   for annee in range(2010, 2027)}
    culmine = max(majorations, key=majorations.get)
    assert (culmine, _grille(2023)[1], _grille(2022)[1]) == (2023, 13821.60, 13088.64)
    # La majoration est la même pour les vingt catégories, au centime près : elle
    # s'arrondit au dixième, et non vers le haut.
    assert (f"de la majoration de l'année, {_dixiemes(100 * majorations[culmine])} % "
            f"au plus ({culmine})") in _limite_de_la_grille()


# ---------------------------------------------------------------------------
# La grille de 2005 à 2007, transcrite du Journal officiel électronique
# ---------------------------------------------------------------------------

#: Les trois arrêtés « portant majoration des salaires forfaitaires » de 2005 à
#: 2007, que l'index JORF du dépôt ne porte qu'en titre et que le Journal
#: officiel électronique donne en entier : leur transcription, la date d'effet
#: que leur article 1er écrit (« pour compter du 1er janvier »), leur
#: identifiant.
ARRETES_TRANSCRITS = [
    ("arrete_2004_12_29_salaires_forfaitaires_marins", "2005-01-01", "JORFTEXT000000607180"),
    ("arrete_2006_01_02_salaires_forfaitaires_marins", "2006-01-01", "JORFTEXT000000636439"),
    ("arrete_2006_12_26_salaires_forfaitaires_marins", "2007-01-01", "JORFTEXT000000646465"),
]


def _recuperateur():
    """Le récupérateur de la grille, `scripts/fetch/jorf_salaires_forfaitaires_marins.py`."""
    import importlib.util
    import sys

    from retraite_notionnelle.config import RACINE_PROJET

    nom = "jorf_salaires_forfaitaires_marins"
    specification = importlib.util.spec_from_file_location(
        nom, RACINE_PROJET / "scripts" / "fetch" / f"{nom}.py")
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def test_la_grille_de_2005_a_2007_est_celle_des_arretes_transcrits():
    """Le récupérateur lit les trois transcriptions, rectificatif appliqué — « en
    ce qui concerne la 10e catégorie, au lieu de : « 25243,53 », lire :
    « 25243,83 » » (Journal officiel du 21 janvier 2006) —, et la grille du
    dépôt en porte les soixante montants annuels. La transcription se recoupe
    chiffre par chiffre : chaque montant par jour est le trois-cent-soixantième
    du montant annuel, arrondi au centime, et chaque montant de 2006 et de 2007
    l'arrondi au centime de 1,018 fois celui de l'année d'avant — le montant
    rectifié compris, que le tableau publié le 7 janvier 2006 écrivait faux."""
    from decimal import ROUND_HALF_UP, Decimal

    recuperateur = _recuperateur()
    arretes = [a for a in recuperateur.lire_transcriptions() if a["date_effet"] >= "2005"]
    assert [(a["transcription"], a["date_effet"], a["id"]) for a in arretes] \
        == ARRETES_TRANSCRITS
    grilles = {int(a["date_effet"][:4]): {int(c): m for c, m in a["montants"].items()}
               for a in arretes}
    assert grilles[2006][10] == 25243.83
    for annee, grille in grilles.items():
        assert sorted(grille) == list(range(1, 21)) and _grille(annee) == grille, annee
    centime = Decimal("0.01")
    for annee in (2006, 2007):
        for categorie in range(1, 21):
            majore = Decimal(str(grilles[annee - 1][categorie])) * Decimal("1.018")
            assert Decimal(str(grilles[annee][categorie])) \
                == majore.quantize(centime, ROUND_HALF_UP), (annee, categorie)
    for transcription, _, _ in ARRETES_TRANSCRITS:
        corps = (REFERENCE / "textes" / "apportes" / f"{transcription}.md").read_text(
            encoding="utf-8")
        lignes = recuperateur._LIGNE_TRANSCRITE.findall(corps)
        assert len(lignes) == 20, transcription
        for categorie, annuel, par_jour in lignes:
            annuel = Decimal(annuel.replace(",", "."))
            assert Decimal(par_jour.replace(",", ".")) \
                == (annuel / 360).quantize(centime, ROUND_HALF_UP), (transcription, categorie)


def test_un_rectificatif_qui_ne_vise_aucun_montant_arrete_la_lecture():
    """Le rectificatif remplace un montant du tableau par un autre : celui qui
    n'en vise aucun dit une transcription fausse, et le récupérateur s'arrête
    plutôt que de garder le montant d'avant."""
    recuperateur = _recuperateur()
    entete = ("---\ntexte: essai\ntitre: Arrêté d'essai\n"
              "publication: Journal officiel du 7 janvier 2006\n"
              "adresse: https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000000001\n---\n")
    tableau = "\n".join(
        f"| {c} | {1000 + c},00 | {f'{(1000 + c) / 360:.2f}'.replace('.', ',')} |"
        for c in range(1, 21))
    corps = f"modifiés, pour compter du 1er janvier 2006 :\n\n{tableau}\n\n"
    lu = recuperateur.lire_transcription(
        entete + corps + "au lieu de : « 1010,00 », lire : « 1010,30 »")
    assert lu["montants"]["10"] == 1010.30 and lu["date_effet"] == "2006-01-01"
    with pytest.raises(ValueError, match="ne vise pas un montant"):
        recuperateur.lire_transcription(
            entete + corps + "au lieu de : « 999,99 », lire : « 1000,00 »")


# ---------------------------------------------------------------------------
# Les grilles de 1948 à 2004, transcrites des fac-similés du Journal officiel
# ---------------------------------------------------------------------------

#: Des montants des grilles du 1er juillet d'avant 2005, tels que le Journal
#: officiel les publie, et ce qu'ils valent en euros au centime le plus proche :
#: le franc du 1er janvier 1960 vaut cent anciens francs (ordonnance n° 58-1341
#: du 27 décembre 1958), l'euro 6,55957 francs (règlement (CE) n° 2866/98 du
#: 31 décembre 1998). Puis le texte, et le niveau de la ligne : `certifiee` quand
#: la grille du 1er juillet est sûre — 1965, 1975, 1988 et 1991 le sont depuis
#: la lecture du 6e lot, le décret n° 65-893 et les arrêtés d'automne prenant
#: effet au 1er octobre 1965, au 1er septembre 1975, au 1er octobre 1988 et au
#: 1er septembre 1991 ; `haute` quand un texte non lu peut prendre effet avant le
#: 1er juillet — 1949 et 1950, le décret n° 51-326 ; `moyenne` pour la grille de
#: 1948, qui ne vaut au 1er juillet que
#: pour la pêche (le commerce au 1er octobre), et pour la 9e catégorie de 1983,
#: que le Journal officiel publie à 83 230,86 F par an et 6 936,66 F par mois.
GRILLE_LUE = [
    (1948, 1, "60000", "AF", "48-1709", 91.47, "moyenne"),
    (1949, 1, "60000", "AF", "48-1709", 91.47, "haute"),
    (1952, 1, "100800", "AF", "52-540", 153.67, "certifiee"),
    (1953, 1, "125280", "AF", "53-456", 190.99, "certifiee"),
    (1955, 20, "1496160", "AF", "53-456", 2280.88, "certifiee"),
    (1956, 20, "1645200", "AF", "56-301", 2508.09, "certifiee"),
    (1960, 10, "7617,60", "NF", "60-396", 1161.30, "certifiee"),
    (1963, 1, "2484", "NF", "62-1283", 378.68, "certifiee"),
    (1965, 7, "8506,82", "F", "65-11", 1296.86, "certifiee"),
    (1966, 10, "10659,36", "F", "65-893", 1625.01, "certifiee"),
    (1972, 18, "42448", "F", "72-884", 6471.16, "certifiee"),
    (1974, 20, "72712,29", "F", "arrêté du 18 septembre 1974", 11084.92, "certifiee"),
    (1975, 10, "30987,73", "F", "arrêté du 22 mai 1975", 4724.05, "certifiee"),
    (1978, 18, "104588,66", "F", "arrêté du 27 juillet 1978", 15944.44, "certifiee"),
    (1983, 9, "83230,86", "F", "arrêté du 23 décembre 1982", 12688.46, "moyenne"),
    (1985, 10, "105685,57", "F", "arrêté du 19 juin 1985", 16111.66, "certifiee"),
    (1995, 13, "177680,32", "F", "arrêté du 30 juin 1995", 27087.19, "certifiee"),
    (1999, 20, "339311,61", "F", "arrêté du 29 décembre 1998", 51727.72, "certifiee"),
    (2002, 1, "10469,43", "€", "arrêté du 31 décembre 2001", 10469.43, "certifiee"),
    (2004, 20, "56050,33", "€", "arrêté du 2 janvier 2004", 56050.33, "certifiee"),
]

#: Les années dont la grille du 1er juillet est dans un texte que le dépôt n'a
#: pas lu : le décret n° 51-326 (1951), sans texte indexé le jour de sa
#: parution.
SANS_GRILLE_LUE = (1951,)

#: Les lignes que le Journal officiel imprime sans que leurs deux montants se
#: répondent, gardées telles qu'imprimées, au niveau `moyenne` (`GRILLE_LUE`) : la
#: 9e catégorie de l'arrêté du 23 décembre 1982, 83 230,86 F par an et 6 936,66 F
#: par mois, douzième de 83 239,92 F. Le rectificatif paru au Journal officiel du
#: 18 janvier 1983, p. 617, n'est pas lu (6e lot des fac-similés).
COQUILLES = {("arrete_1982_12_23_salaires_forfaitaires_marins", "9")}


def _fiabilite(annee: int) -> dict[int, str]:
    return {int(l["categorie"]): l["fiabilite"]
            for l in _lignes("regimes/salaires_forfaitaires.csv")
            if l["regime"] == "marins" and int(l["annee"]) == annee}


@pytest.mark.parametrize("annee, categorie, publie, unite, texte, euros, niveau", GRILLE_LUE,
                         ids=[f"{a}-{c}" for a, c, *_ in GRILLE_LUE])
def test_la_grille_d_avant_2005_est_celle_que_publie_le_journal_officiel(
        annee, categorie, publie, unite, texte, euros, niveau):
    """Chaque montant de la grille du dépôt d'avant 2005 est celui du Journal
    officiel, converti en euros, et sa ligne porte le niveau que la chaîne des
    textes lui laisse."""
    assert _grille(annee)[categorie] == euros
    assert _fiabilite(annee)[categorie] == niveau


def test_seules_les_annees_dont_le_texte_n_est_pas_lu_restent_sans_grille():
    """De 1948 à 2004, la grille du dépôt a ses vingt catégories chaque année,
    sauf celle dont le texte n'est pas lu ; le moteur ramène celles-ci de la
    grille lue la plus proche (`_forfait_du_modele`)."""
    annees = {int(l["annee"]) for l in _lignes("regimes/salaires_forfaitaires.csv")
              if l["regime"] == "marins" and int(l["annee"]) < 2005}
    assert annees == set(range(1948, 2005)) - set(SANS_GRILLE_LUE)
    for annee in annees:
        assert sorted(_grille(annee)) == list(range(1, 21)), annee


def test_la_grille_de_1953_a_1955_est_celle_du_decret_n_53_456():
    """Loi n° 53-306 du 10 avril 1953, article 1er : un décret « majorera de
    23 P. 100 les salaires forfaitaires, avec effet du 1er janvier 1953 ». Le
    décret n° 53-456 du 19 mai 1953 (Journal officiel du 20 mai 1953, p. 4570)
    l'a fait, « à partir du 1er janvier 1953 », en arrondissant : 10 440 F par
    mois et 125 280 F par an pour la 1re catégorie, et non 100 800 F × 1,23 =
    123 984 F ; 524 160 F pour la 10e, 1 496 160 F pour la 20e. Soit 190,99 €,
    799,08 € et 2 280,88 €, certifiés : le décret n° 56-301 le remplace au
    1er janvier 1956."""
    for annee in (1953, 1954, 1955):
        assert {c: _grille(annee)[c] for c in (1, 10, 20)} \
            == {1: 190.99, 10: 799.08, 20: 2280.88}, annee
        assert set(_fiabilite(annee).values()) == {"certifiee"}, annee


def test_le_recuperateur_lit_chaque_tableau_transcrit_et_le_recoupe():
    """Le récupérateur lit les tableaux transcrits des fac-similés de 1948 à
    2004 — en anciens francs, en francs, puis en euros —, chacun avec sa date
    d'effet. La transcription se recoupe chiffre par chiffre : le second montant
    de chaque ligne est le douzième du montant annuel (arrondi ou tronqué au
    centime, au franc pour les anciens francs) ou, depuis 1995, son
    trois-cent-soixantième, arrondi au centime ; sauf une coquille du Journal
    officiel (`COQUILLES`), que le recoupement doit voir."""
    from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

    recuperateur = _recuperateur()
    arretes = [a for a in recuperateur.lire_transcriptions() if a["date_effet"] < "2005"]
    assert {a["unite"] for a in arretes} == {"AF", "F", "€"}
    publications = {a["transcription"]: a for a in arretes}
    assert publications["decret_1948_11_05_salaires_forfaitaires_marins"]["date_effet"] \
        == "1948-07-01"
    assert publications["arrete_1985_06_19_salaires_forfaitaires_marins"]["montants"]["10"] \
        == 16111.66
    for arrete in arretes:
        corps = (REFERENCE / "textes" / "apportes" / f"{arrete['transcription']}.md").read_text(
            encoding="utf-8")
        lignes = recuperateur._LIGNE_TRANSCRITE.findall(corps)
        assert [int(c) for c, _, _ in lignes] == list(range(1, 21)), arrete["transcription"]
        pas = Decimal("1") if arrete["unite"] == "AF" else Decimal("0.01")
        for categorie, annuel, second in lignes:
            annuel = Decimal(annuel.replace(",", "."))
            second = Decimal(second.replace(",", "."))
            candidats = {(annuel / 12).quantize(pas, ROUND_HALF_UP),
                         (annuel / 12).quantize(pas, ROUND_DOWN),
                         (annuel / 360).quantize(pas, ROUND_HALF_UP)}
            coquille = (arrete["transcription"], categorie) in COQUILLES
            assert (second in candidats) != coquille, (arrete["transcription"], categorie)


# ---------------------------------------------------------------------------
# La fiche de régime, au jour près
# ---------------------------------------------------------------------------

def _jour(valeur) -> date:
    return valeur if isinstance(valeur, date) else date.fromisoformat(str(valeur))


def test_au_jour_pres_chaque_ligne_de_liquidation_porte_ce_que_la_version_lit():
    """La confrontation par années entières ne voit une version née en cours
    d'année qu'au 1er janvier suivant : le code, né le 31 mars 1968, en 1969 ;
    la levée du plafond à cinquante-deux ans et demi, du 7 novembre 1985, en
    1986. Au jour près : la fiche de régime ne se coupe que le jour où naît une
    version du lot, ses lignes se suivent sans trou, et chaque ligne de
    liquidation qui couvre un jour d'une version porte, pour chaque champ
    qu'elle a, la valeur que la version lit, ou l'écart est déclaré."""
    declares = {(nom, version, champ) for nom, version, champ, _ in ECARTS_DECLARES}
    lignes = lire_fiche_de_regime(REFERENCE / "regimes" / "marins.yaml")["liquidation"]
    naissances = {_bornes(v)[0] for nom in LOT for v in _versions(nom)}
    assert _jour(lignes[0]["du"]) == date(DEBUT, 1, 1) and lignes[-1].get("au") is None
    for avant, apres in zip(lignes, lignes[1:]):
        assert _jour(avant["au"]) == _jour(apres["du"]) and _jour(apres["du"]) in naissances
    for nom in LOT:
        for version in _versions(nom):
            debut, fin = _bornes(version)
            couvrent = [l for l in lignes
                        if (fin is None or _jour(l["du"]) < fin)
                        and (debut is None or l.get("au") is None or _jour(l["au"]) > debut)]
            assert couvrent, (nom, version["id"])
            for champ, lu in (version["contenu"].get("parametres") or {}).items():
                if (nom, version["id"], champ) in declares:
                    continue
                for ligne in couvrent:
                    if champ in ligne:
                        assert _valeur(ligne[champ]) == _valeur(lu), \
                            (nom, version["id"], champ, ligne["du"])


def test_avant_le_7_novembre_1985_le_plafond_de_vingt_cinq_annuites_est_sans_exception(
        simulateur):
    """R. 13, rédaction d'origine (décret n° 68-292) : « le maximum des annuités
    liquidables dans les pensions d'ancienneté dont la liquidation est demandée
    avant cinquante-cinq ans est fixé à vingt-cinq annuités » ; le décret
    n° 85-1159 du 5 novembre 1985 n'en excepte qu'à compter du 7 novembre 1985
    le marin de cinquante-deux ans et demi qui réunit trente-sept annuités et
    demie. Né en janvier 1930, embarqué à quinze ans, le marin qui part à
    cinquante-deux ans et demi, en juillet 1982, a ses trente-sept annuités et
    demie et n'en liquide que vingt-cinq, 100/150 ; né en janvier 1934, il part
    en juillet 1986 et les liquide toutes, 150/150."""
    def detail(naissance: int) -> str:
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="marin", age_debut=15,
            age_liquidation=52.5, niveau_salaire=1.0, profil_carriere="plat",
            jour_naissance=1)
        return next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                    if p.regime == "marins").detail

    assert "100/150" in detail(1930)
    assert "150/150" in detail(1934)


#: Le taux de la cotisation des marins sur le forfait, au 1er janvier de
#: l'année où il commence à valoir, et ce que la note de sa ligne cite : le
#: texte qui le fixe, ou la marque des années qu'aucun texte lu ne fonde.
COTISATION = [
    (1930, 0.05, "[HYPOTHÈSE]"),
    (1941, 0.05, "article 56"),
    (1948, 0.06, "article 15"),
    (1951, 0.065, "51-238"),
    (1953, 0.0675, "53-306"),
    (1957, 0.0675, "56-1327"),
    (1959, 0.075, "58-1383"),
    (1968, 0.075, "68-292"),
    (1974, 0.0774, "74-173"),
    (1975, 0.0796, "75-71"),
    (1976, 0.0818, "75-974"),
    (1977, 0.0884, "76-981"),
    (1978, 0.09, "77-929"),
    (1984, 0.10, "83-1273"),
    (1987, 0.107, "86-891"),
    (1988, 0.109, "87-472"),
    (1989, 0.119, "88-1225"),
    (1992, 0.1085, "91-301"),
]


def test_la_cotisation_des_marins_suit_les_textes_qui_la_fixent():
    """Loi du 12 avril 1941, article 56 : « cotisation des marins » de 5 % ; loi
    n° 48-1469, article 15 : 6 % au 1er janvier 1948 ; R. 24 du code de 1968,
    rédaction d'origine : 7,50 % ; décrets n° 73-853 : 7,74 % au 1er octobre
    1973, que le n° 74-173 abroge et garde au 1er janvier 1974 ; n° 75-71 :
    7,96 % au 1er septembre 1974 ; n° 75-974 : 8,18 % au
    1er septembre 1975 ; n° 76-981 : 8,84 % au 1er novembre 1976 ; n° 77-929 :
    9 % au 1er juillet 1977 ; n° 83-1273 : 10 % au 1er janvier 1984 ; R. 24,
    rédaction du décret n° 86-891 : 10,7 % au 1er août 1986 ; décret
    n° 87-472 : 10,90 % du 1er juillet 1987 ; décret n° 88-1225 : 11,90 % au
    1er janvier 1989 ; décret n° 91-301 : 10,85 % au 1er février 1991 (fac-
    similés du Journal officiel). Par la convention des taux annuels, chacun
    vaut au 1er janvier de l'année qui suit, sauf celui qui prend effet un
    1er janvier ; celui du décret n° 76-190 (8,43 % du 1er mars au 1er octobre
    1976) n'en commande aucune. L'ordonnance n° 58-1383 du 31 décembre 1958
    (Journal officiel du 1er janvier 1959, p. 4) : « Marins, cas général »,
    contribution ouvrière 7,50, au 1er janvier 1959 ; la loi n° 56-1327,
    article 50-I (Journal officiel du 30 décembre 1956, p. 12644) : « Marins
    et agents du service général », cotisations ouvrières 6,75, au 1er janvier
    1957 ; la loi n° 51-238 du 28 février 1951, article 3 (Journal officiel
    du 1er mars 1951, p. 2083 et 2084) : « Marins et agents du service
    général », cotisation des marins 6,50, au 1er janvier 1951 ; la loi
    n° 53-306, article 2 (Journal officiel du 11 avril 1953,
    p. 3404) : « Marins et A. D. S. G. », cotisation ouvrière 6,75, au
    1er janvier 1953. Avant 1941, aucun texte lu : la ligne porte le taux
    d'après, et le dit
    ([HYPOTHÈSE]) ; la ligne d'un taux lu n'en porte aucune."""
    lignes = lire_fiche_de_regime(REFERENCE / "regimes" / "marins.yaml")["cotisation"]
    assert [(_jour(l["du"]).year, l["taux_cotisation_retraite"]) for l in lignes] \
        == [(annee, taux) for annee, taux, _ in COTISATION]
    for ligne, (annee, _, cite) in zip(lignes, COTISATION):
        assert _jour(ligne["du"]) == date(annee, 1, 1)
        notes = " ".join(ligne["notes"].split())
        assert notes.startswith("[HYPOTHÈSE]" if cite == "[HYPOTHÈSE]" else "[LU]"), annee
        assert ("[HYPOTHÈSE]" in notes) == (cite == "[HYPOTHÈSE]"), annee
        assert cite in notes, annee
    for annee in range(DEBUT, HORIZON + 1):
        taux = next(t for a, t, _ in reversed(COTISATION) if a <= annee)
        assert _periode(annee)["taux_cotisation_retraite"] == taux, annee
