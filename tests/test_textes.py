"""La liste de contrôle des textes : ``data/reference/textes/``.

``docs/architecture.md``, § 6.6. Chaque rédaction d'un article qui touche les
retraites est rattachée à une version de fiche, déclarée sans effet, à
rattacher ou à examiner ; le cliquet compte celles qui n'ont aucun statut, et
ne peut que décroître. Le statut se lit dans les fiches : ce test le fait lire
sur une liste et des fiches de poche, puis tient la liste du dépôt et son
cliquet.
"""

from __future__ import annotations

import shutil
from datetime import date

import pytest
import yaml

from retraite_notionnelle.noyau import textes

A, B, C, D, E, F, G = (f"LEGIARTI{n:012d}" for n in range(1, 8))


@pytest.fixture
def liste(tmp_path):
    """Sept rédactions de poche, dont une inscrite par le script."""
    (tmp_path / "textes.csv").write_text("texte,titre\ncss,Code de la sécurité sociale\n",
                                         encoding="utf-8")
    lignes = ["id,texte,article,debut,fin,inscrite_le"]
    for ident in (A, B, C, D, E, F, G):
        lignes.append(f"{ident},css,L351-1,1985-01-01,,"
                      + ("2026-09-26" if ident == F else ""))
    (tmp_path / "redactions.csv").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    (tmp_path / "perimetre.yaml").write_text(
        yaml.safe_dump({"codes": [], "cliquet": {"redactions_sans_statut": 1}}),
        encoding="utf-8")
    return tmp_path


FICHES = {
    "regle": {
        "versions": [{"id": "v1", "textes": [{"id": A}]}],
        "textes_sans_effet": [{"id": B, "motif": "renvoi d'alinéa"}],
        "textes_a_rattacher": [{"reference": f"L. 351-1, version de 1985 ({C})"}],
        "sources": {"lectures": [{"type": "legifrance", "reference": f"L. 351-1, {D}",
                                  "date": "2026-09-26"}]},
        "textes_a_relire": [{"id": E, "question": "change-t-il le droit ?"}],
    },
}


def test_le_statut_se_lit_dans_les_fiches(liste):
    """Une version qui la cite : rattachée ; déclarée sans effet ; nommée dans
    un texte à rattacher ou dans une lecture : à rattacher ; à relire, ou
    inscrite par le script : à examiner ; sinon, rien."""
    assert textes.statuts(liste, FICHES) == {
        A: "rattachee", B: "sans_effet", C: "a_rattacher", D: "a_rattacher",
        E: "a_examiner", F: "a_examiner", G: None}
    assert textes.controler(liste, FICHES) == []


def test_deux_fiches_donnent_le_statut_le_plus_etabli(liste):
    fiches = {**FICHES, "autre": {"textes_a_rattacher": [{"id": A}], "textes_sans_effet": [{"id": G}]}}
    statuts = textes.statuts(liste, fiches)
    assert statuts[A] == "rattachee" and statuts[G] == "sans_effet"


def test_a_rattacher_pour_une_fiche_l_emporte_sur_sans_effet_pour_une_autre(liste):
    """Le statut commun d'une rédaction qu'une fiche déclare sans effet sur
    elle et qu'une autre garde à rattacher est « à rattacher » : une fiche
    doit encore la couper en version (décision du 12 novembre 2026, action
    184, étape 7). « À examiner » ne l'emporte pas. Au sein d'une même fiche,
    la déclaration l'emporte sur la lecture qui nomme la rédaction."""
    fiches = {
        "une": {"textes_sans_effet": [{"id": A, "motif": "renvoi d'alinéa"},
                                      {"id": B, "motif": "renvoi d'alinéa"},
                                      {"id": C, "motif": "renvoi d'alinéa"}],
                "sources": {"lectures": [{"type": "legifrance", "reference": f"L. 351-1, {B}"}]}},
        "autre": {"textes_a_rattacher": [{"id": A}],
                  "textes_a_relire": [{"id": C, "question": "change-t-il le droit ?"}]},
    }
    statuts = textes.statuts(liste, fiches)
    assert statuts[A] == "a_rattacher", "sans effet pour l'une, à rattacher pour l'autre"
    assert statuts[B] == "sans_effet", "lue puis déclarée par la même fiche"
    assert statuts[C] == "sans_effet", "sans effet pour l'une, à examiner pour l'autre"


def test_un_motif_sans_effet_ne_declare_pas_la_redaction_qu_il_nomme(liste):
    """Une déclaration « sans effet » ne vaut que pour la rédaction qu'elle
    déclare : son ``id``, ou, faute d'``id``, celles que nomme sa référence.
    Son motif peut en nommer une autre pour la comparer : celle-là n'en reçoit
    aucun statut, et la fiche ne l'a pas lue (action 184, étape 7)."""
    fiches = {"regle": {
        "versions": [{"id": "v1", "textes": [{"id": A}]}],
        "textes_sans_effet": [
            {"id": B, "reference": f"L. 351-1, version de 2004, qui suit {E}",
             "motif": f"mêmes mots que la rédaction d'avant ({G}), au renvoi près"},
            {"reference": f"L. 351-1, versions de 1985 ({C}) et de 1993 ({D})",
             "motif": "renvois d'alinéa"}]}}
    statuts = textes.statuts(liste, fiches)
    assert statuts[B] == statuts[C] == statuts[D] == "sans_effet"
    assert statuts[G] is None, "nommée dans un motif"
    assert statuts[E] is None, "nommée dans la référence d'une entrée qui déclare son id"
    assert G in [r["id"] for r in textes.non_lues(liste, fiches, date(2026, 11, 12))["regle"]]


def test_le_cliquet_ne_monte_pas(liste):
    """Une rédaction qui perd son statut fait monter le compte : le contrôle
    le refuse. Une rédaction qui en gagne un le fait baisser : le cliquet doit
    suivre."""
    sans_lecture = {"regle": {**FICHES["regle"], "sources": {}}}
    erreurs = textes.controler(liste, sans_lecture)
    assert any("2 rédactions sans statut, le cliquet en admet 1" in e for e in erreurs), erreurs
    tout = {**FICHES, "autre": {"textes_sans_effet": [{"id": G}]}}
    erreurs = textes.controler(liste, tout)
    assert any("l'abaisser à 0" in e for e in erreurs), erreurs


def test_la_liste_refuse_ce_qui_n_est_pas_une_redaction(liste):
    with (liste / "redactions.csv").open("a", encoding="utf-8") as flux:
        flux.write(f"{A},css,L351-1,1985-01-01,,\n")
        flux.write("JORFTEXT000000000001,inconnu,1,hier,,\n")
    erreurs = textes.controler(liste, FICHES)
    assert any(f"{A} deux fois" in e for e in erreurs), erreurs
    assert any("n'est pas un identifiant de rédaction" in e for e in erreurs), erreurs
    assert any("« inconnu » absent de textes.csv" in e for e in erreurs), erreurs
    assert any("« hier » n'est pas une date" in e for e in erreurs), erreurs


H, I = (f"LEGIARTI{n:012d}" for n in range(8, 10))


@pytest.fixture
def histoire(tmp_path):
    """L'histoire de poche de trois articles (action 184, étape 2) : L. 351-1
    en quatre rédactions, dont une à venir ; une annexe dont deux articles
    distincts portent le même numéro, en vigueur ensemble ; deux articles sans
    numéro ; L. 351-2, qu'aucune fiche ne cite."""
    (tmp_path / "textes.csv").write_text("texte,titre\ncss,Code de la sécurité sociale\n",
                                         encoding="utf-8")
    lignes = ["id,texte,article,debut,fin,inscrite_le",
              f"{A},css,L351-1,1985-01-01,2004-01-01,",
              f"{B},css,L351-1,2004-01-01,2023-09-01,",
              f"{C},css,L351-1,2023-09-01,2027-01-01,2026-09-26",
              f"{I},css,L351-1,2027-01-01,,2026-09-26",
              f"{D},css,L351-2,1985-01-01,,",
              f"{E},css,Annexe,1985-01-01,,",
              f"{F},css,Annexe,1985-01-01,,",
              f"{G},css,,1985-01-01,,",
              f"{H},css,,1990-01-01,,"]
    (tmp_path / "redactions.csv").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    (tmp_path / "perimetre.yaml").write_text(
        yaml.safe_dump({"codes": [], "cliquet": {"redactions_sans_statut": 0}}),
        encoding="utf-8")
    return tmp_path


LECTRICE = {"regle": {"versions": [{"id": "v1", "textes": [{"id": A}, {"id": E}, {"id": G}]}]}}


def test_une_fiche_voit_les_redactions_des_articles_qu_elle_cite_et_n_a_pas_lues(histoire):
    """Une fiche qui cite une rédaction d'un article voit les autres
    rédactions de cet article qui n'ont pas de statut final : en vigueur ou à
    venir d'abord, puis de la plus récente à la plus ancienne. Un article
    qu'elle ne cite pas n'y est pas, ni un article sans numéro, que rien ne
    distingue d'un autre ; deux rédactions du même numéro en vigueur ensemble
    sont deux articles, que l'on signale."""
    vue = textes.non_lues(histoire, LECTRICE, date(2026, 11, 3))
    assert list(vue) == ["regle"]
    assert [(r["id"], r["vivante"], r["homonyme"], r["statut"]) for r in vue["regle"]] == [
        (I, True, False, "a_examiner"), (C, True, False, "a_examiner"),
        (F, True, True, None), (B, False, False, None)]


def test_une_redaction_lue_sort_de_la_vue(histoire):
    """Rattachée par une autre fiche, une rédaction a son statut final ;
    nommée par la fiche elle-même, à relire ou à rattacher, elle est lue.
    Nommée à rattacher par une autre fiche seulement, elle reste à lire."""
    fiches = {"regle": {**LECTRICE["regle"], "textes_a_relire": [{"id": I}]},
              "autre": {"versions": [{"id": "v1", "textes": [{"id": B}]}],
                        "textes_a_rattacher": [{"id": C}]}}
    vue = textes.non_lues(histoire, fiches, date(2026, 11, 3))
    assert [(r["id"], r["statut"]) for r in vue["regle"]] == [(C, "a_rattacher"), (F, None)]
    assert [r["id"] for r in vue["autre"]] == [I], "la rédaction à venir, que regle seule nomme"


def test_sans_effet_ne_vaut_que_pour_la_fiche_qui_le_declare(histoire):
    """Une fiche déclare une rédaction sans effet sur elle : elle l'a lue, et
    la rédaction sort de sa liste. Une autre fiche qui cite le même article
    ne l'a pas lue pour autant : la rédaction reste dans la sienne (décision
    du 12 novembre 2026, action 184, étape 7)."""
    fiches = {**LECTRICE, "autre": {"textes_sans_effet": [{"id": B, "motif": "renvoi d'alinéa"}]}}
    vue = textes.non_lues(histoire, fiches, date(2026, 11, 12))
    assert [(r["id"], r["statut"]) for r in vue["regle"]] == [
        (I, "a_examiner"), (C, "a_examiner"), (F, None), (B, "sans_effet")]
    assert [r["id"] for r in vue["autre"]] == [I, C], "ni la sienne, ni la rattachée"
    fiches["regle"] = {**LECTRICE["regle"], "textes_sans_effet": [{"id": B, "motif": "renvoi"}]}
    vue = textes.non_lues(histoire, fiches, date(2026, 11, 12))
    assert B not in [r["id"] for r in vue["regle"]], "déclarée par la fiche elle-même"


def test_la_liste_du_depot_tient_et_son_cliquet_est_juste():
    """Les rédactions du périmètre, chacune une fois, datées, sous un texte
    connu ; et autant de rédactions sans statut que le cliquet en admet."""
    assert textes.controler() == []


def test_le_perimetre_est_declare():
    """Chaque code dit pourquoi il est là ; ceux qu'on ne prend pas en entier
    disent quels articles, par un motif qui se compile."""
    import re

    perimetre = textes.perimetre()
    assert perimetre["codes"]
    cles = [code["cle"] for code in perimetre["codes"]]
    assert len(cles) == len(set(cles))
    for code in perimetre["codes"]:
        assert len(str(code["pourquoi"]).split()) >= 3, code["cle"]
        if code.get("articles"):
            re.compile(code["articles"])
    assert set(cles) <= set(textes.titres())


def test_les_textes_generaux_de_la_fonction_publique_sont_declares():
    """Le propriétaire l'a tranché le 11 novembre 2026 : les trois lois
    statutaires de la fonction publique et le décret des rémunérations
    n'entrent que par les articles qu'une fiche cite. Chacun est déclaré sous
    le titre que l'index lui donne, et dit pourquoi."""
    generaux = textes.perimetre()["textes_generaux"]
    titres = [texte["titre"] for texte in generaux]
    assert len(titres) == len(set(titres))
    for numero in ("Loi n° 84-16 du 11 janvier 1984", "Loi n° 84-53 du 26 janvier 1984",
                   "Loi n° 86-33 du 9 janvier 1986", "Décret n° 85-1148 du 24 octobre 1985"):
        assert [t for t in titres if t.startswith(numero + " ")], numero
    codes = {code["titre"] for code in textes.perimetre()["codes"]}
    for texte in generaux:
        assert len(str(texte["pourquoi"]).split()) >= 3, texte["titre"]
        assert texte["titre"] not in codes, texte["titre"]


def test_le_controle_suit_une_liste_copiee(tmp_path):
    """Le contrôle ne lit que les fichiers de la liste : une copie le rejoue."""
    shutil.copytree(textes.TEXTES, tmp_path, dirs_exist_ok=True)
    assert textes.controler(tmp_path) == []


def test_deux_textes_du_meme_jour_ne_partagent_pas_une_cle():
    """Le 10 juillet 2026, un arrêté par section libérale approuve ses
    règlements : tous ont la clé datée ``arrete_2026_07_10``. Le texte déjà
    inscrit garde la sienne ; un texte nouveau prend le sigle qui finit son
    titre, ou un rang, et jamais la clé d'un autre."""
    import importlib.util
    import sqlite3
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "textes.py"
    spec = importlib.util.spec_from_file_location("script_textes", chemin)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    cavec = "Arrêté du 10 juillet 2026 portant approbation des règlements (CAVEC)"
    carmf = "Arrêté du 10 juillet 2026 portant approbation des règlements (CARMF)"
    carpimko = "Arrêté du 10 juillet 2026 portant approbation des règlements (CARPIMKO)"
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE doc (id TEXT, titre TEXT, num TEXT, date TEXT, fin TEXT)")
    db.executemany("INSERT INTO doc VALUES (?, ?, ?, ?, ?)", [
        (A, cavec, "2", "2026-07-11", "2999-01-01"),
        (B, carmf, "2", "2026-07-11", "2999-01-01"),
        (C, carpimko, "5", "2026-07-11", "2999-01-01"),
    ])
    fiches = {"f": {"textes_a_rattacher": [{"reference": f"{A}, {B} et {C}"}]}}
    lignes, titres = script.selection(db, {"codes": [], "textes_cites": True}, fiches,
                                      {"arrete_2026_07_10": cavec})
    assert titres == {"arrete_2026_07_10": cavec, "arrete_2026_07_10_carmf": carmf,
                      "arrete_2026_07_10_carpimko": carpimko}
    assert {ident: ligne["texte"] for ident, ligne in lignes.items()} == {
        A: "arrete_2026_07_10", B: "arrete_2026_07_10_carmf",
        C: "arrete_2026_07_10_carpimko"}
    assert script.cle_libre("arrete_2026_07_10", "Arrêté du 10 juillet 2026 (CARMF)",
                            {**titres, "arrete_2026_07_10_carmf": carmf}) == \
        "arrete_2026_07_10_carmf_2"
    assert script.cle_libre("arrete_2026_07_10", "Arrêté du 10 juillet 2026 sans sigle",
                            titres) == "arrete_2026_07_10_2"


def test_un_texte_general_n_entre_que_par_ses_articles_cites():
    """Un décret de régime dont une fiche cite un article entre en entier. Un
    texte général déclaré au périmètre — le statut de la fonction publique de
    l'État, dont trois articles sur cent touchent les retraites — n'apporte
    que l'article cité, avec toutes ses rédactions, comme un code hors de ses
    chapitres (action 184, étape 4)."""
    import sqlite3

    script = _script()
    regime = "Décret n° 2003-1306 du 26 décembre 2003 relatif au régime de retraite des fonctionnaires affiliés à la CNRACL"
    general = "Loi n° 84-16 du 11 janvier 1984 portant dispositions statutaires relatives à la fonction publique de l'Etat (1)."
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE doc (id TEXT, titre TEXT, num TEXT, date TEXT, fin TEXT)")
    db.executemany("INSERT INTO doc VALUES (?, ?, ?, ?, ?)", [
        (A, regime, "1", "2004-01-01", "2999-01-01"),
        (B, regime, "2", "2004-01-01", "2999-01-01"),
        (C, general, "68", "1984-01-12", "2011-07-01"),
        (D, general, "68", "2011-07-01", "2999-01-01"),
        (E, general, "34", "1984-01-12", "2999-01-01"),
    ])
    fiches = {"f": {"versions": [{"id": "v1", "textes": [{"id": A}, {"id": D}]}]}}
    perimetre = {"codes": [], "textes_cites": True,
                 "textes_generaux": [{"titre": general, "pourquoi": "le statut entier"}]}
    lignes, titres = script.selection(db, perimetre, fiches)
    assert titres == {"decret_2003_1306": regime, "loi_84_16": general}
    assert {ident: (ligne["texte"], ligne["article"]) for ident, ligne in lignes.items()} == {
        A: ("decret_2003_1306", "1"), B: ("decret_2003_1306", "2"),
        C: ("loi_84_16", "68"), D: ("loi_84_16", "68")}
    sans = {"codes": [], "textes_cites": True}
    assert set(script.selection(db, sans, fiches)[0]) == {A, B, C, D, E}, \
        "non déclaré, le même texte entre en entier"


def test_le_mot_a_mot_d_une_redaction_non_lue():
    """Ce qu'une rédaction change à la dernière version qui a été en vigueur
    du même article, dans l'index ; une version mort-née ne compte pas ; une
    rédaction identique se propose sans effet, la fiche la déclare."""
    import importlib.util
    import sqlite3
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "textes.py"
    spec = importlib.util.spec_from_file_location("script_textes", chemin)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    titre = "Code de la sécurité sociale"
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE doc (id TEXT, date TEXT, fin TEXT, nature TEXT, num TEXT, "
               "titre TEXT, texte TEXT)")
    db.executemany("INSERT INTO doc VALUES (?, ?, ?, 'Article CODE', 'L351-1', ?, ?)", [
        (A, "1985-01-01", "2004-01-01", titre, "La pension est due à 60 ans."),
        (B, "2004-01-01", "2010-01-01", titre, "La pension est due à 62 ans."),
        (C, "2010-01-01", "2010-01-01", titre, "La pension est due à 63 ans."),
        (D, "2010-01-01", "2999-01-01", titre, "La pension est due à 62 ans."),
    ])
    assert script.mot_a_mot(db, titre, "L351-1", A) == "(première version)"
    assert script.mot_a_mot(db, titre, "L351-1", B) == "La pension est due à [-60-]{+62+} ans."
    assert script.mot_a_mot(db, titre, "L351-1", D).startswith("(texte inchangé)")
    assert "textes_sans_effet" in script.mot_a_mot(db, titre, "L351-1", D)
    assert script.mot_a_mot(db, titre, "L351-1", E) == "(absente de l'index)"


def _script():
    """`scripts/textes.py`, chargé comme un module."""
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "textes.py"
    spec = importlib.util.spec_from_file_location("script_textes", chemin)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def test_le_detail_d_une_fiche_montre_ses_redactions_en_vigueur_et_compte_les_passees(histoire):
    """Le détail d'une fiche montre ses rédactions non lues en vigueur ou à
    venir, celles que la veille compte ; les passées, il les compte, et ne les
    montre que sur demande : avec leur mot à mot, elles noyaient les autres
    (action 184)."""
    script = _script()
    vue = textes.non_lues(histoire, LECTRICE, date(2026, 11, 3))["regle"]
    entete = "regle : 4 rédactions non lues des articles qu'elle cite, dont 3 en vigueur ou à venir."
    vivantes = [
        f"  css L351-1  2027-01-01 → en vigueur  {I}  [en vigueur ou à venir ; a_examiner]",
        f"  css L351-1  2023-09-01 → 2027-01-01  {C}  [en vigueur ou à venir ; a_examiner]",
        f"  css Annexe  1985-01-01 → en vigueur  {F}  "
        "[en vigueur ou à venir, même numéro qu'un autre article ; sans statut]"]
    assert script.detail("regle", vue, {}) == [
        entete, "", *vivantes, "",
        "1 rédaction passée, non montrée : python scripts/textes.py --non-lues regle --toutes"]
    assert script.detail("regle", vue, {}, toutes=True) == [
        entete, "", *vivantes,
        f"  css L351-1  2004-01-01 → 2023-09-01  {B}  [passée ; sans statut]"]


ANI_2017 = "Accord national interprofessionnel du 17 novembre 2017 relatif au régime AGIRC-ARRCO de retraite complémentaire"
K1, K2, K3, K4, K5 = (f"KALIARTI{n:012d}" for n in range(1, 6))


def _kali():
    """Une table ``doc`` de KALI, de poche : l'accord de 2017, un avenant, une
    délibération, rangés sous l'accord, et un accord de branche hors du régime."""
    import sqlite3

    avenant = "Avenant n° 23 du 18 décembre 2024 à l'accord national interprofessionnel du 17 novembre 2017 relatif au régime AGIRC-ARRCO de retraite complémentaire"
    deliberation = "Délibération n° 1 du 19 juin 2018 à l'accord national interprofessionnel du 17 novembre 2017 relatif aux modalités de mise en œuvre de l'article 32"
    branche = "Avenant n° 5 du 3 décembre 2018 relatif au régime de prévoyance, frais de santé et retraite pour les salariés relevant de l'AGIRC"
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE doc (id TEXT, date TEXT, fin TEXT, nature TEXT, num TEXT, titre TEXT,"
               " texte TEXT, etat TEXT, cid TEXT, idcc TEXT, convention TEXT)")
    db.executemany("INSERT INTO doc VALUES (?, ?, ?, 'Article', ?, ?, '', ?, ?, ?, ?)", [
        (K1, "2019-01-01", "2023-12-01", "92", ANI_2017, "REMPLACE", "KALITEXT000036731682", "", ANI_2017),
        (K2, "2023-12-01", "2999-01-01", "92", ANI_2017, "VIGUEUR_ETEN", "KALITEXT000036731682", "", ANI_2017),
        (K3, "2025-02-15", "2999-01-01", "1", avenant, "VIGUEUR_ETEN", "KALITEXT000051447618", "", ANI_2017),
        (K4, "2018-09-12", "2021-04-03", "", deliberation, "MODIFIE", "KALITEXT000038184566", "", ANI_2017),
        (K5, "2019-01-01", "2999-01-01", "1", branche, "VIGUEUR_ETEN", "KALITEXT000038683895", "1486", "Convention collective nationale des bureaux d'études techniques"),
    ])
    db.execute("INSERT INTO doc VALUES ('KALITEXT000036731682', '2019-01-01', '2999-01-01',"
               " 'Texte', '', ?, '', '', '', '', '')", (ANI_2017,))
    return db, avenant, deliberation


def test_un_accord_agirc_arrco_entre_avec_ses_avenants():
    """Les accords Agirc-Arrco ne sont pas dans LEGI : ils sont dans KALI, la
    base des conventions collectives, sous l'accord national
    interprofessionnel qui les porte. Un accord déclaré au périmètre apporte
    tous ses articles, et ceux des avenants et délibérations rangés sous lui,
    chaque texte sous sa clé datée ; un accord de branche qui nomme l'Agirc
    n'entre pas (action 184)."""
    script = _script()
    db, avenant, deliberation = _kali()
    perimetre = {"codes": [], "accords": [{"titre": ANI_2017, "pourquoi": "le régime entier"}]}
    lignes, titres = script.selection_kali(db, perimetre)
    assert titres == {"ani_2017_11_17": ANI_2017, "avenant_2024_12_18_n23": avenant,
                      "deliberation_2018_06_19_n1": deliberation}
    assert {i: (l["texte"], l["article"], l["debut"], l["fin"]) for i, l in lignes.items()} == {
        K1: ("ani_2017_11_17", "92", "2019-01-01", "2023-12-01"),
        K2: ("ani_2017_11_17", "92", "2023-12-01", ""),
        K3: ("avenant_2024_12_18_n23", "1", "2025-02-15", ""),
        K4: ("deliberation_2018_06_19_n1", "", "2018-09-12", "2021-04-03")}
    deja = script.selection_kali(db, perimetre, {"accord_agirc_arrco": ANI_2017})[1]
    assert deja["accord_agirc_arrco"] == ANI_2017 and "ani_2017_11_17" not in deja, \
        "un texte déjà inscrit garde sa clé"


def test_une_redaction_de_kali_recoit_son_statut_des_fiches(liste):
    """Une fiche cite un article d'un accord par son identifiant KALIARTI comme
    un article de loi par son LEGIARTI ; la liste admet l'un et l'autre."""
    with (liste / "redactions.csv").open("a", encoding="utf-8") as flux:
        flux.write(f"{K1},css,92,2019-01-01,,\n{K2},css,92,2019-01-01,,2026-11-15\n")
    fiches = {**FICHES, "agirc": {"versions": [{"id": "v1", "textes": [{"id": K1}]}]}}
    assert textes.statuts(liste, fiches)[K1] == "rattachee"
    assert textes.controler(liste, fiches) == []


def test_les_accords_agirc_arrco_sont_declares_et_inscrits():
    """Le propriétaire l'a demandé le 15 novembre 2026 : les trois accords
    nationaux interprofessionnels du régime Agirc-Arrco, sous le titre que
    KALI leur donne, et leurs rédactions dans la liste."""
    accords = textes.perimetre()["accords"]
    titres = [accord["titre"] for accord in accords]
    for date_ in ("17 novembre 2017", "10 mai 2019", "5 octobre 2023"):
        assert [t for t in titres if t.startswith(f"Accord national interprofessionnel du {date_} ")], date_
    for accord in accords:
        assert len(str(accord["pourquoi"]).split()) >= 3, accord["titre"]
    inscrites = {l["id"] for l in textes.redactions() if l["id"].startswith("KALIARTI")}
    assert "KALIARTI000036731850" in inscrites, "l'article 92 de l'accord de 2017"
    assert textes.titres()["ani_2017_11_17"] == ANI_2017


# --- L'alarme « loi modifiée » (note de décision 0009, sixième cliquet) -----

N, P, Q = (f"LEGIARTI{n:012d}" for n in range(10, 13))


@pytest.fixture
def loi_modifiee(tmp_path):
    """L. 351-1 en deux rédactions : N, d'avant la pose du cliquet, que la
    fiche cite, et P, qui la remplace, que le script inscrit le 23 novembre
    2026, après la pose du 19. L. 351-2 en une rédaction Q, d'avant la pose,
    en vigueur."""
    (tmp_path / "textes.csv").write_text("texte,titre\ncss,Code de la sécurité sociale\n",
                                         encoding="utf-8")
    lignes = ["id,texte,article,debut,fin,inscrite_le",
              f"{N},css,L351-1,2004-01-01,2026-12-01,",
              f"{P},css,L351-1,2026-12-01,,2026-11-23",
              f"{Q},css,L351-2,2004-01-01,,"]
    (tmp_path / "redactions.csv").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    (tmp_path / "perimetre.yaml").write_text(
        yaml.safe_dump({"codes": [], "cliquet": {
            "pose_le": "2026-11-19", "redactions_sans_statut": 0,
            "citees_sans_reponse": 0, "sans_un_mot": 0}}),
        encoding="utf-8")
    return tmp_path


CITE_L_ANCIENNE = {"regle": {"versions": [{"id": "v1", "textes": [{"id": N}]}]}}


def _sans_reponse(dossier, fiches, jour=date(2026, 11, 24)):
    return {nom: [(r["id"], r["dit"]) for r in vue]
            for nom, vue in textes.sans_reponse(dossier, fiches, jour).items()}


def test_une_redaction_nouvelle_est_sans_reponse_de_la_fiche_qui_cite_l_ancienne(loi_modifiee):
    """La fiche cite l'ancienne rédaction dans une version ; la nouvelle,
    inscrite après la pose, attend sa réponse."""
    assert _sans_reponse(loi_modifiee, CITE_L_ANCIENNE) == {"regle": [(P, None)]}
    (entree,) = textes.sans_reponse(loi_modifiee, CITE_L_ANCIENNE, date(2026, 11, 24))["regle"]
    assert entree["echeance"] == date(2026, 12, 7), "quatorze jours après l'inscription"


def test_une_version_ou_une_declaration_sans_effet_repondent(loi_modifiee):
    """La fiche compte la rédaction dans une version, ou la déclare sans effet
    sur elle : elle a répondu."""
    version = {"regle": {"versions": [{"id": "v1", "textes": [{"id": N}]},
                                      {"id": "v2", "textes": [{"id": P}]}]}}
    assert _sans_reponse(loi_modifiee, version) == {}
    sans_effet = {"regle": {**CITE_L_ANCIENNE["regle"],
                            "textes_sans_effet": [{"id": P, "motif": "renvoi d'alinéa"}]}}
    assert _sans_reponse(loi_modifiee, sans_effet) == {}


def test_la_reponse_d_une_autre_fiche_ne_vaut_pas_pour_elle(loi_modifiee):
    """Une autre fiche rattache la rédaction : la première reste sans réponse,
    là où la vue des rédactions non lues la cachait."""
    fiches = {**CITE_L_ANCIENNE, "autre": {"versions": [{"id": "v1", "textes": [{"id": P}]}]}}
    assert _sans_reponse(loi_modifiee, fiches)["regle"] == [(P, None)]
    assert "regle" not in textes.non_lues(loi_modifiee, fiches, date(2026, 11, 24))


@pytest.mark.parametrize("champ, statut", [
    ("textes_a_rattacher", "a_rattacher"), ("lectures", "a_rattacher"),
    ("textes_a_relire", "a_examiner")])
def test_nommer_la_redaction_sans_la_trancher_n_est_pas_repondre(loi_modifiee, champ, statut):
    """La fiche ne la nomme que parmi ses textes à rattacher, ses lectures ou
    ses textes à relire : elle l'a vue, elle n'a pas répondu."""
    nommee = [{"id": P, "reference": "L. 351-1", "date": "2026-11-24"}]
    fiche = dict(CITE_L_ANCIENNE["regle"])
    if champ == "lectures":
        fiche["sources"] = {"lectures": nommee}
    else:
        fiche[champ] = nommee
    assert _sans_reponse(loi_modifiee, {"regle": fiche}) == {"regle": [(P, statut)]}


def test_l_alarme_sonne_quatorze_jours_apres_l_inscription(loi_modifiee):
    """Inscrite depuis treize jours, la rédaction se montre et la suite passe ;
    depuis quinze, la suite avertit, et le message dit la fiche, l'article, la
    rédaction et les deux réponses possibles."""
    assert textes.alarme(loi_modifiee, CITE_L_ANCIENNE, date(2026, 12, 6)) == []
    assert _sans_reponse(loi_modifiee, CITE_L_ANCIENNE, date(2026, 12, 6)) == {"regle": [(P, None)]}
    (erreur,) = textes.alarme(loi_modifiee, CITE_L_ANCIENNE, date(2026, 12, 8))
    for attendu in ("regle", "css L351-1", P, "2026-11-23", "versions", "textes_sans_effet"):
        assert attendu in erreur, (attendu, erreur)


def test_les_redactions_d_avant_la_pose_font_une_dette_qui_ne_peut_que_baisser(loi_modifiee):
    """Avant la pose, deux nombres : les rédactions que la fiche cite sans y
    répondre, celles dont elle ne dit rien. Ils ne montent pas, et
    s'abaissent quand ils baissent."""
    fiches = {"regle": {"versions": [{"id": "v1", "textes": [{"id": N}, {"id": P}]}],
                        "textes_a_rattacher": [{"id": Q}]}}
    erreurs = textes.alarme(loi_modifiee, fiches, date(2026, 11, 24))
    assert any("1 rédaction citée sans réponse" in e and "en admet 0" in e for e in erreurs), erreurs
    fiches["regle"]["textes_sans_effet"] = [{"id": Q, "motif": "renvoi"}]
    assert textes.alarme(loi_modifiee, fiches, date(2026, 11, 24)) == []
    muette = {"regle": fiches["regle"], "voisine": {"versions": [{"id": "v1", "textes": [{"id": P}]}]}}
    erreurs = textes.alarme(loi_modifiee, muette, date(2026, 11, 24))
    assert any("1 rédaction dont la fiche ne dit rien" in e for e in erreurs), erreurs
    perimetre = yaml.safe_load((loi_modifiee / "perimetre.yaml").read_text(encoding="utf-8"))
    perimetre["cliquet"]["sans_un_mot"] = 2
    (loi_modifiee / "perimetre.yaml").write_text(yaml.safe_dump(perimetre), encoding="utf-8")
    erreurs = textes.alarme(loi_modifiee, muette, date(2026, 11, 24))
    assert any("l'abaisser à 1" in e for e in erreurs), erreurs


def test_aucune_loi_modifiee_n_attend_sa_reponse_au_dela_de_quatorze_jours():
    """Sur le dépôt : aucune rédaction inscrite après la pose n'attend la
    réponse d'une fiche au-delà de quatorze jours. Son échec avertit sans
    bloquer (``AVERTISSENT``, `tests/conftest.py`) : il vient du calendrier,
    non d'un envoi."""
    retards = textes.retards(jour=date.today())
    assert retards == [], " ; ".join(retards)


def test_la_dette_des_lois_modifiees_est_celle_du_cliquet():
    """Sur le dépôt : la dette d'avant la pose est celle que le cliquet admet.
    Elle ne bouge que par un envoi, et bloque."""
    assert textes.dette() == []


def test_le_script_montre_les_reponses_qu_une_fiche_doit(loi_modifiee):
    """``python scripts/textes.py --sans-reponse <fiche>``, que la veille
    nomme : chaque rédaction sans réponse de la fiche, le jour où la suite
    avertira pour une rédaction inscrite après la pose, et ce que la fiche en
    dit."""
    fiches = {"regle": {**CITE_L_ANCIENNE["regle"], "textes_a_rattacher": [{"id": Q}]}}
    vue = textes.sans_reponse(loi_modifiee, fiches, date(2026, 11, 24))["regle"]
    assert _script().reponses_dues("regle", vue, {}) == [
        "regle : 2 rédactions en vigueur ou à venir sans réponse de la fiche, "
        "dont 1 inscrite après la pose du cliquet.",
        "",
        f"  css L351-1  2026-12-01 → en vigueur  {P}  "
        "[inscrite le 2026-11-23, la suite avertit après le 2026-12-07 ; la fiche n'en dit rien]",
        f"  css L351-2  2004-01-01 → en vigueur  {Q}  [d'avant la pose ; a_rattacher]",
        "",
        "Deux réponses possibles : une version qui la compte parmi ses textes, ou une "
        "déclaration sans effet, avec le mot à mot qui le montre (textes_sans_effet)."]
