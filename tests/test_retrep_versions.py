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
  ans ; son texte entier, lu le 29 novembre 2026 au fac-similé du Journal
  officiel du 10 janvier 1980 (p. 63 à 65) et transcrit dans
  ``data/reference/textes/apportes/`` : « Le titre Ier du présent décret
  entrera en application le 1er septembre 1982 » (article 12) ;
- décret n° 81-234 du 9 mars 1981 (analyse du Journal officiel) : « LE PRESENT
  DECRET ENTRERA EN VIGUEUR LE 01-01-1981 » ; son texte, lu le 29 novembre 2026
  au fac-similé du Journal officiel du 12 mars 1981 et transcrit dans
  ``data/reference/textes/apportes/`` ;
- décret n° 85-586 du 7 juin 1985, absent des index de la DILA, lu le même jour
  au fac-similé du Journal officiel du 11 juin 1985 : il ne dit pas sa date
  d'effet, et la fiche le date de sa publication, comme LEGI le décret
  n° 93-1156 ;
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
  la catégorie active selon la « DATE de la liquidation » ; lu entier le
  29 novembre 2026 au Journal officiel du 19 octobre 2011 (texte 29) ;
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
TRANSCRITS = RACINE_DONNEES / "reference" / "textes" / "apportes"
DECRET_1980 = "decret_1980_01_02_cessation_d_activite_des_maitres_prives"
DECRET_1981 ="decret_1981_03_09_cessation_d_activite_des_maitres_prives"
DECRET_1985 = "decret_1985_06_07_cessation_d_activite_des_maitres_prives"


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
        ("decret_de_1981", ["1981-01-01", "1985-06-11"]),
        ("decret_de_1985", ["1985-06-11", "1993-10-12"]),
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


def test_les_ages_de_la_mise_en_place_sont_ceux_des_articles_12_a_14():
    """Les articles 13 et 14 admettent les maîtres aux âges de la mise en place
    « Nonobstant les dispositions de l'article 12 », qui met le titre Ier « en
    application le 1er septembre 1982 » : ce jour-là valent les âges de
    l'article 2, cinquante-cinq et soixante ans, et non le 1er janvier 1983."""
    assert _ages("decret_de_1980") == [("1980-01-01", 61, 63)]
    assert _ages("decret_de_1981") == [("1981-01-01", 59, 62), ("1982-01-01", 57, 61),
                                       ("1982-09-01", 55, 60)]
    for version in ("decret_de_1985", "decret_de_1993", "instruction_de_2005", "decret_de_2006"):
        assert [a[1:] for a in _ages(version)] == [(55, 60)], version
    for version in ("decret_de_1980", "decret_de_1981", "decret_de_1985", "decret_de_1993",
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


def _cite(version: str, cle: str) -> str:
    """Ce que la version cite des textes que la transcription ``cle`` porte."""
    return " ".join(t["citation"] for t in _versions()[version]["textes"]
                    if t.get("id") == cle or cle in t.get("article", ""))


def test_le_decret_de_1980_se_lit_au_fac_simile():
    """Le décret n° 80-7 (Journal officiel du 10 janvier 1980, p. 63 à 65) : son
    article 2 laisse compléter les quinze années sur l'échelle des instituteurs
    par « des services accomplis à temps complet dans les classes du premier
    degré de l'enseignement privé » et par ceux d'instituteur titulaire du
    public ; son article 5 liquide l'avantage « selon les règles suivies par le
    régime général pour les assurés âgés de soixante-cinq ans », la durée
    d'assurance n'y prenant que « les périodes correspondant à la durée des
    services visés à l'article 4 » ; aucun de ses quinze articles ne prévoit de
    réversion ; son article 12 met le titre Ier « en application le
    1er septembre 1982 »."""
    assert (TRANSCRITS / f"{DECRET_1980}.md").exists()
    version = _versions()["decret_de_1980"]
    assert version["statut"] == "lue" and "hypothese" not in version
    cite = _cite("decret_de_1980", DECRET_1980)
    for mots in ("pour compléter les quinze années de services ainsi requises",
                 "dans les classes du premier degré de l'enseignement privé",
                 "selon les règles suivies par le régime général pour les assurés âgés de "
                 "soixante-cinq ans",
                 "que les périodes correspondant à la durée des services visés à l'article 4",
                 "entrera en application le 1er septembre 1982"):
        assert mots in cite, mots
    assert "le 1er septembre 1982" in _cite("decret_de_1981", DECRET_1980)
    for nom in ("decret_de_1980", "decret_de_1981", "decret_de_1985", "decret_de_1993"):
        assert "classes du premier degré" in _versions()[nom]["contenu"]["ouverture"], nom
    for nom in ("decret_de_1985", "decret_de_1993"):
        assert "depuis 1980" in _versions()[nom]["contenu"]["ouverture"], nom
    assert "non_lu" not in _versions()["decret_de_1981"]["contenu"]
    a_relire = " ".join(t["reference"] for t in charger_yaml(FICHE)["textes_a_relire"])
    assert "rédaction initiale" not in a_relire and "1er septembre 1982" not in a_relire


def test_les_arretes_d_application_se_disent_par_leur_analyse():
    """Les arrêtés des 4 avril 1980 et 5 janvier 1981 ne sont pas lus : leur numéro
    complémentaire du Journal officiel manque. L'index JORF de la DILA en garde
    l'analyse : « la Caisse des dépôts et consignations est désignée comme organisme
    chargé d'assurer la liquidation et le paiement des avantages de retraite » ; puis
    la « transmission d'un dossier de demande d'admission aux avantages de retraite
    comportant notamment un état des services »."""
    financement = _versions()["decret_de_1980"]["contenu"]["financement"]
    assert "Caisse des dépôts" in financement and "4 avril 1980" in financement
    (a_relire,) = [t for t in charger_yaml(FICHE)["textes_a_relire"]
                   if "4 avril 1980" in t["reference"]]
    assert "Caisse des dépôts" in a_relire["question"]
    assert "dossier de demande" in a_relire["question"]


def test_les_decrets_de_1981_et_1985_se_lisent_au_fac_simile():
    """Le décret n° 81-234 (Journal officiel du 12 mars 1981, p. 761 et 762)
    ajoute à l'article 2 : « Les conditions d'âge mentionnées au présent article
    ne sont pas opposables : 1° Aux maîtres contractuels ou agréés remplissant
    les conditions fixées au troisième alinéa de l'article 1er ; 2° Aux femmes
    et aux mères de famille », jusqu'à celles qui « sont atteintes d'une
    infirmité » ; son article 9 ouvre aux maîtres admis en 1980 une « nouvelle
    liquidation ». Le décret n° 85-586 (Journal officiel du 11 juin 1985,
    p. 6427 et 6428), sans date d'effet, récrit l'alinéa des instituteurs pour
    y compter le temps partiel : quinze années « à temps complet ou à temps
    partiel », que complètent, comme en 1980, les services « à temps complet
    dans les classes du premier degré », le temps partiel compté « au prorata
    du temps effectivement travaillé » pour cette condition, mais « dans leur
    totalité pour l'ouverture du droit à pension » à l'article 4."""
    for cle in (DECRET_1981, DECRET_1985):
        assert (TRANSCRITS / f"{cle}.md").exists(), cle
    cite = _cite("decret_de_1981", DECRET_1981)
    for mots in ("ne sont pas opposables", "Aux femmes et aux mères de famille",
                 "qu'elles sont atteintes d'une infirmité",
                 "pourront demander qu'une nouvelle liquidation"):
        assert mots in cite, mots
    version = _versions()["decret_de_1985"]
    assert version["nee_de"] == DECRET_1985
    assert {_jour(t.get("publie_le")) for t in version["textes"]
            if t.get("id") == DECRET_1985} == {"1985-06-11"}
    cite = _cite("decret_de_1985", DECRET_1985)
    for mots in ("à temps complet ou à temps partiel",
                 "dans les classes du premier degré des établissements d'enseignement privés",
                 "au prorata du temps effectivement travaillé",
                 "pris en compte dans leur totalité pour l'ouverture du droit à pension"):
        assert mots in cite, mots


def test_le_1er_juillet_2011_ne_se_lit_qu_aux_articles_8_et_9_et_a_la_notice():
    """Aucun des treize articles du décret n° 2011-1316 (Journal officiel du
    19 octobre 2011, texte 29) ne fixe de date d'effet : la notice dit que ses
    dispositions « produisent leurs effets à compter du 1er juillet 2011 », et
    son article 8 vaut « pour les liquidations de pension intervenant entre le
    1er juillet 2011 et le 1er janvier 2016 »."""
    borne = _versions()["decret_de_2011"]["contenu"]["borne"]
    assert "aucun de ses treize articles" in borne
    assert "n'est pas lu" not in borne
    a_relire = " ".join(t["reference"] for t in charger_yaml(FICHE)["textes_a_relire"])
    for texte in ("81-234", "85-586", "2011-1316"):
        assert texte not in a_relire, texte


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
        "LEGIARTI000045351217",   # R. 914-133 : « conseil médical »
    }
    for texte in sans_effet.values():
        assert len(texte.get("motif") or "") > 40, texte["id"]


def test_la_fiche_tient_dans_la_carte():
    assert [e for e in carte.controler() if e.startswith(NOM)] == []
