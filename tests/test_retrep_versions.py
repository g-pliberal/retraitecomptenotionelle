"""Les avantages temporaires de retraite des maîtres du privé sous contrat
(RETREP), découpés en versions de leur fiche (note de décision 0009).

Le modèle ne calcule pas le régime : la fiche dit le droit, réforme par
réforme, et ces tests disent que chaque version porte ce que son texte écrit.
Les valeurs attendues viennent des textes, lus le 24 novembre 2026 :

- décret n° 80-7 du 2 janvier 1980, articles 13 et 14 (index LEGI) : les
  maîtres qui partent à cinquante-cinq ans y sont admis « 1. A partir du 1er
  janvier 1980, s'ils sont âgés d'au moins soixante et un ans ; 2. A partir du
  1er janvier 1981, s'ils sont âgés d'au moins cinquante-neuf ans ; 3. A partir
  du 1er janvier 1982, s'ils sont âgés d'au moins cinquante-sept ans », ceux
  qui partent à soixante ans à soixante-trois, soixante-deux et soixante et un
  ans ;
- décret n° 81-234 du 9 mars 1981 (analyse du Journal officiel) : « LE PRESENT
  DECRET ENTRERA EN VIGUEUR LE 01-01-1981 » ;
- décret n° 93-1156 du 11 octobre 1993, publié le 12 ;
- réponses ministérielles aux questions écrites n° 55983, 65521, 67259 et
  89055 de l'Assemblée nationale : le ministère « a demandé au RETREP de
  liquider les avantages de retraite des maîtres concernés sur la base de 160
  trimestres », et « Les dossiers liquidés depuis le 1er janvier 2005 seront
  recalculés conformément à cette directive » ;
- décret n° 2006-933 du 28 juillet 2006, publié le 29 ;
- décret n° 2011-1316 du 17 octobre 2011 : ses dispositions « produisent leurs
  effets à compter du 1er juillet 2011 » (notice) ; son article 9, « à raison
  de quatre mois par génération », et son article 8, la durée de services de
  la catégorie active selon la « DATE de la liquidation » ;
- décret n° 2012-1023 du 4 septembre 2012 : « le texte entre en vigueur le
  lendemain de sa publication », le 6 septembre 2012 ; l'âge « fixé en
  application des dispositions de l'article L. 161-17-2 du code de la sécurité
  sociale, évolue dans les conditions fixées par le décret prévu au deuxième
  alinéa de cet article » ;
- décret n° 2023-435 du 3 juin 2023, article 13, I : « les dispositions du
  présent décret s'appliquent aux pensions prenant effet à compter du 1er
  septembre 2023 ».
"""

from __future__ import annotations

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.chargement import charger_yaml
from retraite_notionnelle.noyau import carte

NOM = "retrep_avantages_temporaires"
FICHE = RACINE_DONNEES / "reference" / "regles" / f"{NOM}.yaml"


def _versions() -> dict[str, dict]:
    return {v["id"]: v for v in charger_yaml(FICHE)["versions"]}


def _parametres(version: str) -> dict:
    return _versions()[version]["contenu"]["parametres"]


def _jour(valeur) -> str | None:
    return None if valeur is None else str(valeur)


def test_la_fiche_a_une_version_par_reforme_choisie_a_la_date_d_effet():
    fiche = charger_yaml(FICHE)
    assert fiche["dates_qui_decident"] == ["liquidation.date_effet"]
    bornes = [(v["id"], [_jour(b) for b in v["bornes"]["liquidation.date_effet"]])
              for v in fiche["versions"]]
    assert bornes == [
        ("avant_le_regime", [None, "1980-01-01"]),
        ("decret_de_1980", ["1980-01-01", "1981-01-01"]),
        ("decret_de_1981", ["1981-01-01", "1993-10-12"]),
        ("decret_de_1993", ["1993-10-12", "2005-01-01"]),
        ("instruction_de_2005", ["2005-01-01", "2006-07-29"]),
        ("decret_de_2006", ["2006-07-29", "2011-07-01"]),
        ("decret_de_2011", ["2011-07-01", "2012-09-07"]),
        ("decret_de_2012", ["2012-09-07", "2023-09-01"]),
        ("decret_de_2023", ["2023-09-01", None]),
    ]


def _ages(version: str) -> list[tuple[str, int, int]]:
    return [(str(p["depuis"]), p["echelle_des_instituteurs"], p["autres"])
            for p in _parametres(version)["age_ouverture"]]


def test_les_ages_de_la_mise_en_place_sont_ceux_des_articles_13_et_14():
    assert _ages("decret_de_1980") == [("1980-01-01", 61, 63)]
    assert _ages("decret_de_1981") == [("1981-01-01", 59, 62), ("1982-01-01", 57, 61),
                                       ("1983-01-01", 55, 60)]
    for version in ("decret_de_1993", "instruction_de_2005", "decret_de_2006"):
        assert [a[1:] for a in _ages(version)] == [(55, 60)], version
    for version in ("decret_de_1980", "decret_de_1981", "decret_de_1993",
                    "instruction_de_2005", "decret_de_2006"):
        assert _parametres(version)["services_requis_ans"] == 15, version


def _paliers(version: str, nom: str, cle: str) -> list[tuple]:
    return [(p[cle], p["ans"], p["mois"]) for p in _parametres(version)[nom]]


def test_les_ages_et_les_durees_de_2011_sont_ceux_du_decret_2011_1316():
    assert _paliers("decret_de_2011", "age_ouverture_par_naissance", "nes_depuis") == [
        (None, 60, 0), ("1951-07-01", 60, 4), ("1952-01-01", 60, 8), ("1953-01-01", 61, 0),
        ("1954-01-01", 61, 4), ("1955-01-01", 61, 8), ("1956-01-01", 62, 0)]
    assert _paliers("decret_de_2011", "age_ouverture_instituteurs_par_naissance",
                    "nes_depuis") == [
        (None, 55, 0), ("1956-07-01", 55, 4), ("1957-01-01", 55, 8), ("1958-01-01", 56, 0),
        ("1959-01-01", 56, 4), ("1960-01-01", 56, 8), ("1961-01-01", 57, 0)]
    assert _paliers("decret_de_2011", "services_instituteurs_par_liquidation",
                    "liquidations_depuis") == [
        ("2011-07-01", 15, 4), ("2012-01-01", 15, 8), ("2013-01-01", 16, 0),
        ("2014-01-01", 16, 4), ("2015-01-01", 16, 8), ("2016-01-01", 17, 0)]


def test_depuis_2012_l_age_legal_se_lit_dans_sa_fiche():
    """Le renvoi cite le texte qui l'écrit : en 2012, l'article 2 du décret
    n° 2012-1023, par qui l'âge « évolue dans les conditions fixées par le
    décret prévu au deuxième alinéa » de L. 161-17-2 ; depuis 2023, le 1° de
    R. 914-123, « A l'âge mentionné à l'article L. 161-17-2 »."""
    renvoi = {"fiche": "age_legal_par_generation", "valeur": "age", "de": "assure",
              "date": "liquidation.date_effet"}
    for version, texte in (("decret_de_2012", "JORFARTI000026348441"),
                           ("decret_de_2023", "LEGIARTI000024685069")):
        assert _versions()[version]["contenu"]["renvois"] == [{**renvoi, "texte": texte}], version
        assert texte in {t.get("id") for t in _versions()[version]["textes"]}, version
    for version in ("decret_de_1980", "decret_de_1981", "decret_de_2006", "decret_de_2011"):
        assert "renvois" not in _versions()[version]["contenu"], version


def test_la_proratisation_sur_160_trimestres_vaut_de_2005_a_2006():
    assert _parametres("instruction_de_2005")["trimestres_de_proratisation"] == 160
    for version in ("decret_de_1993", "decret_de_2006"):
        assert "trimestres_de_proratisation" not in _parametres(version), version


def test_la_minoration_n_existe_que_depuis_2006():
    versions = list(_versions().values())
    rang = [v["id"] for v in versions].index("decret_de_2006")
    for version in versions[:rang]:
        assert "minoration" not in version["contenu"], version["id"]
    for version in versions[rang:]:
        assert "minoration" in version["contenu"], version["id"]


def test_chaque_version_cite_ses_textes_ou_dit_ce_qui_manque():
    for version in _versions().values():
        if version.get("statut", "lue") == "lue":
            assert version.get("textes"), version["id"]
            for texte in version["textes"]:
                assert texte.get("citation") and texte.get("lu_le"), (version["id"], texte)
        else:
            assert version.get("hypothese") and version.get("fiabilite"), version["id"]
        assert version["exemples"] == "aucun trouvé", version["id"]
        assert len(version.get("exemples_cherches") or "") > 80, version["id"]


def test_les_retouches_sans_effet_sont_declarees_avec_leur_motif():
    sans_effet = {t["id"]: t for t in charger_yaml(FICHE)["textes_sans_effet"]}
    assert set(sans_effet) == {
        "LEGIARTI000022345353",   # R. 914-122 : « code rural et de la pêche maritime »
        "LEGIARTI000026354375",   # R. 914-124 : « du code de la sécurité sociale »
        "LEGIARTI000030743657",   # R. 914-130 : « L. 5421-1 du code du travail »
        "LEGIARTI000041435366",   # R. 914-128 : « recteur d'académie »
        "LEGIARTI000041435351",   # R. 914-129 : « recteur d'académie »
        "LEGIARTI000045351224",   # R. 914-121 : « conseil médical »
    }
    for texte in sans_effet.values():
        assert len(texte.get("motif") or "") > 40, texte["id"]


def test_la_fiche_tient_dans_la_carte():
    assert [e for e in carte.controler() if e.startswith(NOM)] == []
