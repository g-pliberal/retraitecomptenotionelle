"""La carte des règles : ``data/reference/regles/``, une fiche par dispositif.

``docs/architecture.md``, § 6. Les fiches y suivent le contrat C.2 sans une
erreur ; ce qui leur manque encore pour être mûres se compte, et ne bloque
rien (§ 9.2). Elles ont repris, le 26 septembre 2026, les entrées du registre
de veille, et les exigences de la veille avec elles : chaque règle du
scénario 1 cite ses textes, dit ce qui en a été lu et quand, quand la relire,
et qui elle touche (``docs/veille_droit.md``).
"""

from __future__ import annotations

import re
import shutil
from datetime import date
from pathlib import Path

import pytest
import yaml

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.noyau import carte, contrats

RACINE = Path(__file__).resolve().parents[1]
EXEMPLES = RACINE / "tests" / "temoins" / "exemples_officiels.yaml"


@pytest.fixture(scope="module")
def fiches() -> dict[str, dict]:
    return carte.fiches()


@pytest.fixture(scope="module")
def reformes():
    from retraite_notionnelle.donnees.regimes import charger_reformes

    return charger_reformes(RACINE_DONNEES)


def test_la_carte_tient():
    """Chaque fiche porte le nom de son fichier et suit son contrat sans
    erreur ; chaque relation relie des fiches qui existent (§ 6.7)."""
    assert carte.controler() == []


def test_la_fiabilite_que_les_moteurs_lisent_est_un_niveau_connu(fiches):
    """Les deux moteurs lisent la fiabilité des paramètres d'une version, et
    ne connaissent que quatre niveaux (``Fiabilite.depuis_texte``, son jumeau
    ``fiabiliteDepuisTexte``) : un autre mot arrête le calcul. Le 7 octobre
    2026, « faible », écrit aux versions supposées des bonifications pour
    enfants de l'IEG, de la RATP et de la CRPCEN, arrêtait celui de toute
    mère de ces régimes partie avant juillet 2008, avant 1991 à la CRPCEN."""
    from retraite_notionnelle.donnees.chargement import Fiabilite

    for nom, fiche in fiches.items():
        for version in fiche.get("versions") or []:
            parametres = (version.get("contenu") or {}).get("parametres")
            if isinstance(parametres, dict) and "fiabilite" in parametres:
                try:
                    Fiabilite.depuis_texte(parametres["fiabilite"])
                except ValueError as erreur:
                    pytest.fail(f"{nom}.{version['id']} : {erreur}")


def test_chaque_regle_du_scenario_1_est_lue_et_datee(fiches):
    """Ce que la veille exigeait de chaque ligne, la carte l'exige de chaque
    fiche : un intitulé qui dit la règle, au moins un texte, une lecture datée
    et la date de la prochaine, qui vient après ; une source lue pour ce qui
    est conforme ; des exemples qui existent ; un effet dit."""
    connus = {e["id"] for e in yaml.safe_load(EXEMPLES.read_text(encoding="utf-8"))["exemples"]}
    for nom, fiche in fiches.items():
        assert len(str(fiche["intitule"]).split()) >= 6, nom
        textes = list(fiche.get("textes_a_rattacher") or [])
        textes += [t for v in fiche.get("versions") or [] for t in v.get("textes") or []]
        assert textes, (nom, "aucun texte cité")
        sources = fiche.get("sources") or {}
        lu_le, prochaine = sources.get("lu_le"), sources.get("prochaine_relecture")
        assert lu_le and prochaine, (nom, "lecture ou relecture sans date")
        assert str(prochaine) > str(lu_le), nom
        for lecture in sources.get("lectures") or []:
            assert len(str(lecture["reference"]).split()) >= 2, (nom, lecture)
        if fiche["etat"] == "conforme":
            assert sources.get("lectures"), (nom, "conforme sans source lue")
        inconnus = set(carte.exemples_de(fiche)) - connus
        assert not inconnus, (nom, sorted(inconnus))
        assert len(str(fiche.get("effet") or "").split()) >= 3, (nom, "effet non dit")


def test_toute_reforme_recente_a_sa_fiche(fiches, reformes):
    """Une réforme entrée au calendrier depuis 2023 sans fiche qui la couvre
    est une réforme qu'on a portée sans dire où on l'a lue ni quand."""
    couvertes = {code for fiche in fiches.values() for code in fiche.get("reformes") or []}
    recentes = {reforme.code for reforme in reformes if reforme.date >= "2023-01-01"}
    assert not recentes - couvertes, sorted(recentes - couvertes)
    inconnues = couvertes - {reforme.code for reforme in reformes}
    assert not inconnues, sorted(inconnues)


#: La liste des couples d'une fiche et d'une réforme qu'aucune version ne
#: fait commencer à la date de la réforme (sixième cliquet de la note 0009).
REFORMES_PORTEES = RACINE / "tests" / "cliquets_du_droit_date" / "reformes.yaml"

#: Les classes de la liste : la réforme portée par une version à une autre
#: date, selon un texte ; sans version, pour une raison dite ; à faire.
CLASSES_DE_REFORME = ("portee", "sans_version", "a_faire")


def _reformes_sans_version_a_leur_date(fiches: dict[str, dict], dates: dict[str, str]) -> list[str]:
    """Les couples « fiche / réforme » dont la fiche déclare la réforme sans
    qu'une borne d'une de ses versions commence à sa date : au jour sur un
    axe daté, à l'année sur un axe d'année."""
    restants = []
    for nom, fiche in fiches.items():
        debuts = {str(borne[0]) for version in fiche.get("versions") or []
                  if isinstance(version, dict)
                  for borne in (version.get("bornes") or {}).values()
                  if isinstance(borne, list) and borne and borne[0] is not None}
        for code in fiche.get("reformes") or []:
            jour = dates[code]
            if jour not in debuts and jour[:4] not in debuts:
                restants.append(f"{nom} / {code}")
    return sorted(restants)


def test_une_reforme_declaree_est_portee_par_une_version_qui_commence_a_sa_date():
    """Au jour sur un axe daté, à l'année sur un axe d'année ; une version
    qui commence la même année, un autre jour, ne suffit pas : la réforme
    peut s'appliquer plus tard dans un régime, et la liste dit où."""
    dates = {"r2023": "2023-09-01", "r2010": "2010-11-10"}
    fiches = {
        "au_jour": {"reformes": ["r2023"],
                    "versions": [{"id": "v", "bornes": {"liquidation.date_effet":
                                                        [date(2023, 9, 1), None]}}]},
        "a_l_annee": {"reformes": ["r2010"],
                      "versions": [{"id": "v", "bornes": {"revenu.annee": [2010, None]}}]},
        "autre_jour": {"reformes": ["r2023"],
                       "versions": [{"id": "v", "bornes": {"liquidation.date_effet":
                                                           [date(2023, 1, 1), None]}}]},
        "sans_version": {"reformes": ["r2010"]}}
    assert _reformes_sans_version_a_leur_date(fiches, dates) == [
        "autre_jour / r2023", "sans_version / r2010"]


def test_chaque_reforme_declaree_a_sa_version_ou_dit_ou_elle_est_portee(fiches, reformes):
    """Sixième cliquet de la note de décision 0009 : une fiche qui déclare
    une réforme a une version qui commence à sa date, ou la liste classe le
    couple — ``portee``, avec la version et le texte qui dit sa date ;
    ``sans_version``, avec sa raison ; ``a_faire``. Un couple non classé fait
    échouer la suite, une entrée dont le couple n'est plus à classer aussi ;
    le nombre des ``a_faire`` ne peut que baisser."""
    liste = yaml.safe_load(REFORMES_PORTEES.read_text(encoding="utf-8"))
    couples = liste["couples"] or {}
    restants = _reformes_sans_version_a_leur_date(
        fiches, {reforme.code: str(reforme.date) for reforme in reformes})
    non_classes = sorted(set(restants) - set(couples))
    assert not non_classes, (
        "à classer dans tests/cliquets_du_droit_date/reformes.yaml : la version qui porte "
        "la réforme et le texte qui dit sa date (portee), la raison pour laquelle elle "
        f"n'en fait naître aucune (sans_version), ou a_faire : {non_classes}")
    partis = sorted(set(couples) - set(restants))
    assert not partis, f"ces couples ne sont plus à classer, retirer leur entrée : {partis}"
    for couple, entree in couples.items():
        assert entree.get("classe") in CLASSES_DE_REFORME, (couple, entree)
        if entree["classe"] == "portee":
            nom = couple.split(" / ")[0]
            versions = {v["id"] for v in fiches[nom].get("versions") or [] if isinstance(v, dict)}
            assert entree.get("version") in versions, (couple, "version inconnue")
            assert entree.get("texte"), (couple, "le texte qui dit sa date")
        if entree["classe"] == "sans_version":
            assert entree.get("raison"), (couple, "sa raison")
    a_faire = sum(1 for entree in couples.values() if entree["classe"] == "a_faire")
    pose = liste["cliquet_a_faire"]
    assert a_faire <= pose, f"{a_faire} réformes à porter, le cliquet en admet {pose}"
    assert a_faire == pose, f"{a_faire} réformes à porter, le cliquet en admet {pose} : l'abaisser"


def test_ce_qui_manque_se_compte_fiche_par_fiche(fiches):
    """Un manque nomme un champ que le contrat exige ; une fiche qui n'en a
    pas est mûre, et n'apparaît pas."""
    champs = set(contrats.objets("fiche")["relation"]["champs"])
    manques = carte.manques()
    assert set(manques) <= set(fiches)
    for nom, absents in manques.items():
        assert absents, nom
        assert {re.split(r"[.\[]", a)[0] for a in absents} <= champs, (nom, absents)


def _fiche_de_l_annexe_a() -> dict:
    texte = (RACINE / "docs" / "architecture.md").read_text(encoding="utf-8")
    debut = texte.index("### A.1 ")
    bloc = re.search(r"^```yaml\n(.*?)^```", texte[debut:], re.M | re.S).group(1)
    return yaml.safe_load(bloc)


def _ecrire(dossier: Path, fiche: dict) -> None:
    (dossier / f"{fiche['id']}.yaml").write_text(
        yaml.safe_dump(fiche, allow_unicode=True, sort_keys=False), encoding="utf-8")


#: Les fiches à qui, le 18 octobre 2026, ne manquaient qu'un champ ou deux
#: (action 130, note ``130/2026-10-18-carte-des-fiches-limite-d-age.md``).
PRESQUE_MURES = ("asv_autres_professions_de_sante",
                 "cultes_retraite_complementaire_taux_specifiques",
                 "minimum_pension_ieg", "rafp_majoration_capital")


def test_les_fiches_presque_mures_le_sont(fiches):
    """Rien ne manque plus aux quatre fiches presque mûres — leur code, leurs
    approximations, leurs versions, leur étape —, et ce qu'elles disent
    d'elles-mêmes tient : leurs approximations touchent leurs versions, leur
    code nomme des fonctions que le moteur JavaScript définit, des paramètres
    que leurs versions ou leurs fiches de régime portent, des tests qui
    existent (``outils_carte``)."""
    from outils_carte import ecarts

    manques = carte.manques()
    assert {nom: manques[nom] for nom in PRESQUE_MURES if nom in manques} == {}
    assert [e for nom in PRESQUE_MURES for e in ecarts(fiches[nom])] == []


def test_le_code_d_une_fiche_se_confronte_au_depot():
    """Ce qu'``outils_carte`` lit du code d'une fiche : les fonctions, les
    classes et leurs méthodes, les accesseurs et les constantes de module que
    chaque moteur définit ; les paramètres, en clauses que sépare « ; » —
    tous ceux de ses versions, des champs des périodes de ses régimes, des
    clés ou des colonnes des données de référence, celles que ``regimes/``
    range hors des fiches de régime comprises — ; des tests qui existent.
    Ce que le dépôt dément s'y lit, nom par nom."""
    from outils_carte import ecarts

    fiche = {"id": "essai", "regimes": ["agirc_arrco"],
             "versions": [{"id": "v", "contenu": {"parametres": {"taux": 0.5}}}],
             "code": {"javascript": "moteur/js/carriere.js : CONJOINTS_COLLABORATEURS, "
                                    "Carriere.exConjoints",
                      "parametres": "contenu.parametres de chaque version : taux ; "
                                    "regimes/agirc_arrco.yaml : abattement_points ; "
                                    "legislation/micro_social.yaml : abattements.vente ; "
                                    "legislation/age_annulation_decote.csv : generation ; "
                                    "legislation/minimum_contributif.csv : plafond_ecretement ; "
                                    "regimes/valeurs_point.csv : agirc, salaire_reference ; "
                                    "regimes/classes_cotisation_epoques.yaml : "
                                    "regles.cavec_complementaire",
                      "tests": ["tests/test_reversion.py"]}}
    assert ecarts(fiche) == []
    fiche["code"]["parametres"] = ("regimes/agirc_arrco.yaml : abattement_points ; "
                                   "legislation/micro_social.yaml : abattements.licorne ; "
                                   "legislation/chimere.csv ; le SMIC, dans les séries macro")
    dits = "\n".join(ecarts(fiche))
    for attendu in ("tous ceux de ses versions", "abattements.licorne",
                    "legislation/chimere.csv n'existe pas", "« le SMIC, dans les séries macro »"):
        assert attendu in dits, dits
    fiche["versions"] = []
    fiche["code"]["parametres"] = "aucun : rien à lire ; legislation/age_annulation_decote.csv"
    assert any("« aucun »" in e for e in ecarts(fiche)), ecarts(fiche)
    fiche["versions"] = [{"id": "v", "contenu": {"parametres": "regimes/valeurs_point.csv, lignes agirc"}}]
    fiche["code"]["parametres"] = "regimes/valeurs_point.csv : agirc"
    assert ecarts(fiche) == []


def test_le_code_d_une_fiche_ne_nomme_plus_le_python():
    """Le moteur Python des règles se retire (action 161, étape 5) : le code
    d'une fiche ne nomme plus que les fonctions du moteur JavaScript, et une
    clause ``python`` y est refusée, quoi qu'elle nomme."""
    from outils_carte import ecarts

    fiche = {"id": "essai",
             "code": {"python": "droit/chimere.py : reversion",
                      "javascript": "moteur/js/carriere.js : CONJOINTS_COLLABORATEURS",
                      "parametres": "aucun : rien à lire",
                      "tests": ["tests/test_reversion.py"]}}
    assert ecarts(fiche) == ["essai : son code nomme encore du Python, que le moteur des "
                             "règles a quitté"]
    del fiche["code"]["python"]
    assert ecarts(fiche) == []


#: Les fiches dont le code s'écrit encore en prose, qu'``outils_carte`` ne lit
#: pas : 148 le 22 octobre 2026 (action 130). La liste ne fait que maigrir —
#: une fiche qui tient en sort — ; une fiche qui gagne un code l'écrit
#: d'emblée sous la forme que l'outil lit.
EN_PROSE = frozenset("""
    pension_non_salaries_agricoles_2026
""".split())


def test_le_code_de_chaque_fiche_tient(fiches):
    """Le code de chaque fiche nomme ce que le dépôt porte et ce que ses
    versions portent (``outils_carte``), hors des fiches qui l'écrivent encore
    en prose ; une fiche de cette liste qui tient en sort."""
    from outils_carte import ecarts

    tenus = {nom: ecarts(fiche) for nom, fiche in fiches.items() if fiche.get("code")}
    assert [e for nom, dits in sorted(tenus.items()) if nom not in EN_PROSE for e in dits] == []
    assert sorted(nom for nom in EN_PROSE if not tenus.get(nom)) == []


#: Les fiches dont le code et les régimes s'écrivent par lots, depuis le
#: 28 octobre 2026 (action 130) : le 24, 57 fiches tirées du registre de
#: veille n'avaient ni l'un ni l'autre, et trois un code sans régimes. La
#: liste ne fait que grandir, d'un lot à l'autre : elle arrête la fiche qui
#: les perdrait, jamais celle qui naît sans eux (§ 9.2).
CODE_ET_REGIMES_ECRITS = frozenset("""
    age_reference_decote_sncf_ratp categorie_active_duree_requise
    categorie_active_super_active duree_requise_carriere_longue_fonction_publique
    duree_requise_ieg duree_requise_sncf_ratp militaires_duree_requise
    pension_differee_fonction_publique regimes_speciaux_par_generation
    services_et_duree_fonction_publique taux_maximum_fonction_publique
    avpf carriere_longue_enfants_reputes_cotises cnavpl_majoration_duree_assurance
    majoration_dix_pour_cent majoration_enfants_agirc_arrco majoration_enfants_ircec
    majoration_enfants_liberaux_avocats majoration_enfants_regimes_speciaux
    marins_bonification_enfants sam_parents_24_23 sections_liberales_majoration_enfants
    surcote_parentale
    assiette_minimale_independants asv_medecins_ajustement baremes_cnbf carpimko_ages_2015
    carpimko_assiette_2026 cavom_assiette_2016 cipav_seconde_tranche cnavpl_valeur_service
    decret_2026_418_liberaux raap_taux_amenage_racd_racl rci_valeurs_point
    cese_affiliation_2023 interpenetration_fonction_publique marins_ouverture_cinquante_ans
    marins_salaire_de_reference minimum_garanti pension_mines rafp_assiette_plafond
    rafp_beneficiaires regimes_speciaux_et_non_salaries retablissement_fonction_publique
    carriere_longue carriere_longue_regimes_en_points certification_legi_perimee
    chomage_non_indemnise duree_opposee_aux_regimes_en_points fin_de_la_suspension_2028
    liquidation_unique_regimes_alignes minimum_vieillesse parametres_annuels_2026
    plafond_des_trimestres_de_decote rco_points_gratuits revalorisation_des_pensions
    un_statut_par_annee inaptitude_invalidite_penibilite_amiante micro_social_abattement
    rachats_et_versements
""".split())


def test_les_fiches_ecrites_par_lots_ont_leur_code_et_leurs_regimes(fiches):
    """Rien ne manque plus aux fiches de la liste, ni leur code, hors d'une
    règle pas encore modélisée, ni leurs régimes ; ce code, le test qui
    précède le confronte au dépôt."""
    manques = carte.manques()
    assert sorted(CODE_ET_REGIMES_ECRITS - set(fiches)) == []
    manquants = {nom: sorted({"code", "regimes"} & set(manques.get(nom, [])))
                 for nom in sorted(CODE_ET_REGIMES_ECRITS)}
    assert {nom: absents for nom, absents in manquants.items() if absents} == {}


#: Les fiches tirées du registre de veille que la carte lit au droit, par lots
#: d'un régime ou d'un domaine, depuis le 29 octobre 2026 (action 130) : leurs
#: versions, leur domaine, leur étape, ce qu'elles lisent et écrivent, leurs
#: dates qui décident. Ce jour-là, 106 fiches attendaient cette lecture. La
#: liste ne fait que grandir : elle arrête la fiche qui perdrait ce que la
#: lecture lui a donné.
LUES_AU_DROIT = frozenset("""
    rafp_assiette_plafond rafp_beneficiaires
    cnavpl_majoration_duree_assurance cnavpl_valeur_service
    points_au_prorata_des_cotisations
    age_ouverture_ieg_actifs age_reference_decote_ieg duree_requise_ieg
    age_reference_decote_sncf_ratp age_surcote_sncf_ratp duree_requise_sncf_ratp
    marins_ouverture_cinquante_ans marins_bonification_enfants marins_salaire_de_reference
    coefficient_anticipation_ircantec surcote_ircantec
    cultes_salaire_annuel_moyen cultes_retraite_complementaire
    majoration_enfants_agirc_arrco coefficients_anticipation_agirc_arrco
    taux_plein_a_soixante_cinq_ans
    assiette_rco_independants
    cavec_minoration_age_seul carpv_minoration_age_seul
    cavamac_minoration_age_seul
    carcdsf_minoration_age_seul
    cavom_ages_minoration cavom_assiette_2016
    carpimko_ages_2015 carpimko_assiette_2026
    cavp_minoration_deux_pentes
    cprn_ages_decote_enfants
    carmf_asv_minoration_enfants asv_medecins_ajustement
    cipav_seconde_tranche
    sections_liberales_majoration_enfants
    surcote_par_age_seul
    cotisation_par_classes_liberales
""".split())


def test_les_fiches_lues_au_droit_sont_mures(fiches):
    """Rien ne manque plus aux fiches lues au droit, et ce qu'elles disent
    d'elles-mêmes tient (``outils_carte``) ; une rédaction que leurs versions
    citent n'est plus à rattacher."""
    from outils_carte import ecarts
    from retraite_notionnelle.noyau.textes import LEGIARTI

    manques = carte.manques()
    assert {nom: manques[nom] for nom in sorted(LUES_AU_DROIT) if nom in manques} == {}
    assert [e for nom in sorted(LUES_AU_DROIT) for e in ecarts(fiches[nom])] == []
    for nom in sorted(LUES_AU_DROIT):
        citees = {t.get("id") for v in fiches[nom]["versions"] for t in v.get("textes") or []}
        a_rattacher = set(LEGIARTI.findall(str(fiches[nom].get("textes_a_rattacher") or "")))
        assert not citees & a_rattacher, (nom, sorted(citees & a_rattacher))


def test_une_fiche_complete_est_mure(tmp_path):
    """La fiche A.1 de l'architecture, posée seule dans une carte : ni erreur,
    ni manque."""
    _ecrire(tmp_path, _fiche_de_l_annexe_a())
    assert carte.controler(tmp_path, tmp_path / "aucune") == []
    assert carte.manques(tmp_path) == {}


def test_le_controle_dit_ce_qui_ne_tient_pas(tmp_path):
    """Une fiche qui ne porte pas le nom de son fichier, une relation vers une
    fiche absente ou vers elle-même, un renvoi à une fiche qui n'existe pas."""
    shutil.copy(carte.REGLES / "reversion.yaml", tmp_path / "reversion.yaml")
    shutil.copy(carte.REGLES / "reversion.yaml", tmp_path / "mal_nommee.yaml")
    relation = yaml.safe_load((carte.REGLES / "priorite_majorations_enfants.yaml")
                              .read_text(encoding="utf-8"))
    relation["fiches"] = [{"fiche": "licorne", "role": "absente de la carte"},
                          {"fiche": relation["id"], "role": "elle-même"}]
    relation["remplacee_par"] = "chimere"
    _ecrire(tmp_path, relation)
    erreurs = carte.controler(tmp_path, tmp_path / "aucune")
    assert any(e.startswith("mal_nommee :") for e in erreurs), erreurs
    assert any("« licorne »" in e for e in erreurs), erreurs
    assert any(f"« {relation['id']} »" in e for e in erreurs), erreurs
    assert any("« chimere »" in e for e in erreurs), erreurs


def test_la_veille_est_une_vue_de_la_carte(tmp_path):
    """Ce qu'il faut relire se lit sur les fiches : l'état, l'âge de la
    dernière lecture, la date de relecture prévue."""
    fiche = yaml.safe_load((carte.REGLES / "reversion.yaml").read_text(encoding="utf-8"))
    fiche["id"], fiche["etat"] = "a_relire", "a_verifier"
    fiche["sources"]["lu_le"] = date(2026, 1, 1)
    fiche["sources"]["prochaine_relecture"] = date(2026, 6, 30)
    _ecrire(tmp_path, fiche)
    fraiche = {**fiche, "id": "fraiche", "etat": "conforme",
               "sources": {**fiche["sources"], "lu_le": date(2026, 9, 1),
                           "prochaine_relecture": date(2027, 3, 31)}}
    _ecrire(tmp_path, fraiche)
    vue = carte.a_relire(date(2026, 9, 26), jours=120, dossier=tmp_path)
    assert [f["id"] for f, _ in vue] == ["a_relire"]
    raisons = vue[0][1]
    assert raisons[0] == "a_verifier"
    assert any("268 jours" in r for r in raisons), raisons
    assert any("2026-06-30" in r for r in raisons), raisons


def test_la_veille_compte_les_redactions_en_vigueur_qu_une_fiche_n_a_pas_lues(tmp_path):
    """Une fiche fraîche est à relire quand un article qu'elle cite a une
    rédaction en vigueur ou à venir qu'elle n'a pas lue (action 184, étape 2,
    ``textes.non_lues``) ; une rédaction passée, ou un homonyme, ne suffit pas."""
    fiche = yaml.safe_load((carte.REGLES / "reversion.yaml").read_text(encoding="utf-8"))
    fiche = {**fiche, "id": "fraiche", "etat": "conforme",
             "sources": {**fiche["sources"], "lu_le": date(2026, 9, 1),
                         "prochaine_relecture": date(2027, 3, 31)}}
    _ecrire(tmp_path, fiche)
    _ecrire(tmp_path, {**fiche, "id": "passee"})
    vivante = {"vivante": True, "homonyme": False}
    non_lues = {"fraiche": [vivante, vivante, {"vivante": True, "homonyme": True}],
                "passee": [{"vivante": False, "homonyme": False}]}
    vue = carte.a_relire(date(2026, 9, 26), jours=120, dossier=tmp_path, non_lues=non_lues)
    assert [(f["id"], r) for f, r in vue] == [(
        "fraiche", ["2 rédactions en vigueur ou à venir non lues "
                    "(python scripts/textes.py --non-lues fraiche)"])]
    assert carte.a_relire(date(2026, 9, 26), jours=120, dossier=tmp_path) == []


def test_la_veille_montre_des_l_inscription_la_fiche_qui_doit_une_reponse(tmp_path):
    """Sixième cliquet de la note 0009 : une fiche fraîche est à relire dès
    qu'une rédaction inscrite après la pose attend sa réponse, avec le jour où
    la suite avertira, et quand elle ne dit rien d'une rédaction d'avant la
    pose (``textes.sans_reponse``). Celle qu'elle cite sans l'avoir coupée en
    version est la dette de la migration : elle n'en fait pas une fiche à
    relire."""
    fiche = yaml.safe_load((carte.REGLES / "reversion.yaml").read_text(encoding="utf-8"))
    fiche = {**fiche, "id": "fraiche", "etat": "conforme",
             "sources": {**fiche["sources"], "lu_le": date(2026, 9, 1),
                         "prochaine_relecture": date(2027, 3, 31)}}
    _ecrire(tmp_path, fiche)
    _ecrire(tmp_path, {**fiche, "id": "muette"})
    _ecrire(tmp_path, {**fiche, "id": "en_dette"})
    nouvelle = {"dit": "a_rattacher", "echeance": date(2026, 12, 7)}
    muette = {"dit": None, "echeance": None}
    citee = {"dit": "a_rattacher", "echeance": None}
    sans_reponse = {"fraiche": [nouvelle, muette, citee], "muette": [muette],
                    "en_dette": [citee]}
    vue = carte.a_relire(date(2026, 11, 24), jours=120, dossier=tmp_path,
                         sans_reponse=sans_reponse)
    assert [(f["id"], r) for f, r in vue] == [
        ("fraiche", ["2 rédactions en vigueur ou à venir sans réponse, la suite avertit "
                     "après le 2026-12-07 (python scripts/textes.py --sans-reponse fraiche)"]),
        ("muette", ["1 rédaction en vigueur ou à venir sans réponse "
                    "(python scripts/textes.py --sans-reponse muette)"])]


def _veille_du_droit():
    """`scripts/veille_droit.py`, chargé comme un module."""
    import importlib.util

    specification = importlib.util.spec_from_file_location(
        "veille_droit", RACINE / "scripts" / "veille_droit.py")
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def test_la_veille_ne_redit_ses_questions_que_d_une_fiche_a_relire_pour_autre_chose(tmp_path):
    """Une fiche qui n'est à relire que pour une rédaction non lue tient en une
    ligne, sa raison et la commande qui montre la rédaction : ses questions
    ouvertes n'en disent rien. Celle qui est à relire pour autre chose garde
    les siennes (action 184)."""
    fiche = yaml.safe_load((carte.REGLES / "reversion.yaml").read_text(encoding="utf-8"))
    fraiche = {**fiche, "id": "fraiche", "etat": "conforme",
               "sources": {**fiche["sources"], "lu_le": date(2026, 9, 1),
                           "prochaine_relecture": date(2027, 3, 31),
                           "a_relire": ["Une question qui attend."]}}
    _ecrire(tmp_path, fraiche)
    _ecrire(tmp_path, {**fraiche, "id": "douteuse", "etat": "a_verifier"})
    vivante = {"vivante": True, "homonyme": False}
    non_lues = {"fraiche": [vivante], "douteuse": [vivante]}
    assert _veille_du_droit().a_relire(date(2026, 9, 26), 120, non_lues, tmp_path) == [
        ["  - fraiche [conforme] : 1 rédaction en vigueur ou à venir non lue "
         "(python scripts/textes.py --non-lues fraiche)"],
        ["  - douteuse [a_verifier] : a_verifier, 1 rédaction en vigueur ou à venir non lue "
         "(python scripts/textes.py --non-lues douteuse)",
         "      → Une question qui attend."]]


def test_la_veille_du_droit_montre_les_reponses_dues(tmp_path):
    """``scripts/veille_droit.py`` range parmi les fiches à relire celle qui
    doit une réponse à une rédaction (sixième cliquet de la note 0009), en
    une ligne, comme une rédaction non lue."""
    fiche = yaml.safe_load((carte.REGLES / "reversion.yaml").read_text(encoding="utf-8"))
    _ecrire(tmp_path, {**fiche, "id": "fraiche", "etat": "conforme",
                       "sources": {**fiche["sources"], "lu_le": date(2026, 9, 1),
                                   "prochaine_relecture": date(2027, 3, 31)}})
    sans_reponse = {"fraiche": [{"dit": None, "echeance": date(2026, 12, 7)}]}
    assert _veille_du_droit().a_relire(date(2026, 11, 24), 120, {}, tmp_path,
                                       sans_reponse=sans_reponse) == [
        ["  - fraiche [conforme] : 1 rédaction en vigueur ou à venir sans réponse, la suite "
         "avertit après le 2026-12-07 (python scripts/textes.py --sans-reponse fraiche)"]]


def test_une_fiche_ne_lit_que_des_presomptions_nommees(tmp_path):
    """Le champ `presomptions` d'une fiche nomme les présomptions qu'elle lit,
    sous leur nom au vocabulaire (§ 5.6) : un nom inconnu est refusé."""
    import shutil

    shutil.copytree(carte.REGLES, tmp_path, dirs_exist_ok=True)
    chemin = tmp_path / "pension_differee_fonction_publique.yaml"
    fiche = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    fiche["presomptions"]["intuition"] = "ce que la fiche devine"
    chemin.write_text(yaml.safe_dump(fiche, allow_unicode=True), encoding="utf-8")
    erreurs = carte.controler(tmp_path)
    assert any("« intuition »" in e for e in erreurs), erreurs


def test_chaque_presomption_est_lue_par_une_fiche():
    """Une présomption que nulle fiche ne lit serait une valeur par défaut
    sans règle : chacune dit, par ses fiches, ce qu'elle décide."""
    from retraite_notionnelle.noyau import vocabulaire

    lecteurs = carte.lecteurs_des_presomptions()
    orphelines = sorted(set(vocabulaire.presomptions()) - set(lecteurs))
    assert not orphelines, orphelines
