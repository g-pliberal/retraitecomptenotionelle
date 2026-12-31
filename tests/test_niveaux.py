"""Les niveaux de la suite : ce que `tests/conftest.py` range, et où.

La suite rapide (`python -m pytest -m rapide`) ne vaut que si son partage est
juste. Deux divorces la trahiraient sans bruit : un fichier renommé que la
table nomme encore, et qui retomberait dans la suite rapide avec tout son
poids ; une exception qui vise un test disparu, et ne vise plus rien. C'est la
mécanique de `zones.yaml` : la table et les fichiers se tiennent l'un l'autre.
"""

from __future__ import annotations

import ast
import builtins
import os
import shutil
import subprocess
import sys
from pathlib import Path

import conftest
from retraite_notionnelle import memoire

TESTS = Path(__file__).resolve().parent


def _fonctions(fichier: str) -> set[str]:
    arbre = ast.parse((TESTS / fichier).read_text(encoding="utf-8"))
    return {n.name for n in ast.walk(arbre) if isinstance(n, ast.FunctionDef)}


#: Les tests d'une seconde qui ont rougi main, du 6 au 17 octobre 2026, sans
#: qu'aucune session les ait joués : leurs fichiers ne sont pas de la suite
#: rapide (action 163, garde 3), et les deux derniers gardent les comptes du
#: parcours et les tableaux de ses carrières.
GARDES_RAPIDES = (
    ("test_web.py", "test_le_README_n_ecrit_a_la_main_ni_statuts_ni_regimes"),
    ("test_web_revues.py", "test_le_menu_des_statuts_est_groupe_par_famille"),
    ("test_niveaux.py", "test_chaque_exception_vise_un_test_qui_existe"),
    ("test_niveaux.py", "test_un_fichier_isole_n_importe_rien_du_depot"),
    ("test_prose.py", "test_chaque_action_en_cours_s_ouvre_sur_son_bloc_reprise"),
    ("test_prose.py", "test_les_notes_de_la_feuille_de_route_se_rangent_par_action"),
    ("test_parcours.py", "test_aucun_compte_du_parcours_ne_s_ecrit_a_la_main"),
    ("test_parcours.py", "test_aucun_tableau_de_carriere_ne_s_ecrit_a_la_main"),
    # Ceux qui ont rougi main du 1er au 2 décembre 2026, chacun sous la
    # seconde, après des envois dont la suite rapide était verte.
    ("test_avantages.py", "test_toute_fiche_qui_sert_un_avantage_a_sa_ligne_d_inventaire"),
    ("test_avantages.py", "test_une_fiche_hors_inventaire_existe_et_dit_pourquoi"),
    ("test_web_revues.py", "test_aucune_page_ne_compte_plus_de_quatre_systemes"),
    ("test_controle_drees_panorama.py",
     "test_la_garantie_de_la_page_sert_plus_de_monde_et_coute_plus_que_l_aspa_et_l_asv"),
    ("test_cout.py", "test_les_trimestres_pour_enfants_datent_le_taux_plein"),
    ("test_referents.py", "test_nos_retraites_ouvre_decote_et_surcote_comme_le_depot_sauf_ses_erreurs"),
    ("test_referents.py", "test_le_droit_au_31_aout_2023_garde_les_trimestres_d_enfant_reputes_cotises"),
    # Puis trois autres, tombées chacune quatre fois du 1er novembre au
    # 25 décembre 2026 : les étapes au témoin, et chaque statut du menu, qui
    # doit avoir le sien. Une vingtaine de secondes de processus, à elles trois.
    ("test_droit.py", "test_chaque_etape_ecrit_ce_que_le_temoin_fige"),
    ("test_liquidation.py", "test_la_liquidation_et_le_journal_sont_ceux_du_temoin"),
    ("test_web.py", "test_le_balayage_des_temoins_couvre_tous_les_statuts"),
)

#: Ce qui refait les témoins entiers, une minute, n'est pas une règle : la
#: suite complète le joue, la suite rapide revient vers ses deux minutes. Ni
#: les autres, de dix secondes à une minute chacun, mesurés le 25 décembre
#: 2026, quand elle en prenait près de cinq : une étude, un balayage de toutes
#: les fiches, des citations relues dans l'index, un filet que ``pousser.sh``
#: joue à chaque envoi. Ni ce qui refait la dépense de la page Coût, année par
#: année jusqu'en 2070, une à sept minutes sans mémoire : la garde des
#: présomptions, qui rejoue la suite rapide sans elle, y a passé ses vingt
#: minutes le 31 décembre 2026 (action 197).
HORS_DE_LA_SUITE_RAPIDE = (
    ("test_sorties_figees.py", "test_le_temoin_refait_revient_a_l_octet"),
    ("test_du_resultat_aux_fiches.py",
     "test_chaque_fiche_calculee_mene_a_une_situation_ou_son_regime_sert_une_pension"),
    ("test_reclassements.py",
     "test_chaque_date_lue_a_la_main_est_citee_mot_pour_mot_dans_son_texte"),
    ("test_pont.py",
     "test_sur_des_donnees_d_ailleurs_le_cout_date_bat_et_simule_sa_grille_par_le_portage"),
    ("test_pont.py", "test_des_donnees_d_ailleurs_ont_leur_paquet"),
    ("test_cycle_de_vie_script.py",
     "test_chaque_cas_type_arrive_au_portage_tel_que_la_facade_le_batit"),
    ("test_mortalite_population.py", "test_l_etude_tourne_sur_le_portage_seul"),
    ("test_cnav_legislation.py",
     "test_la_veille_du_droit_se_passe_d_une_base_qui_ne_repond_pas"),
    ("test_filets.py",
     "test_l_echantillon_fixe_du_rapport_n_a_pas_plus_d_anomalies_que_le_rapport_n_en_compte"),
    ("test_calage_cohortes.py",
     "test_le_calage_des_58_annees_tient_apres_la_redistribution_des_survivants"),
    ("test_comportements.py", "test_la_grille_ne_multiplie_ni_les_personnes_ni_leurs_caisses"),
    ("test_diagnostic_carrieres.py", "test_la_ventilation_des_profils_retrouve_le_pic"),
    ("test_diagnostic_departs.py",
     "test_les_flux_retrouvent_les_441_taux_et_ne_fabriquent_pas_de_projection_drees"),
    ("test_diagnostic_ecart.py", "test_la_moyenne_retrouve_les_mouvements_des_cohortes"),
    ("test_diagnostic_liquidations.py",
     "test_les_deux_effets_retrouvent_les_parts_de_pib_de_toute_la_projection"),
    ("test_effectifs_ircantec.py", "test_effectifs_ircantec_sur_la_grille_complete"),
    ("test_effectifs_rci.py", "test_le_rci_redistribue_les_carrieres_sans_en_ajouter"),
    ("test_mortalite_reversion.py", "test_projection_par_defaut_sur_les_46_exercices"),
    ("test_pension_agirc_arrco.py", "test_la_pension_de_2024_et_les_six_autres_enquetes"),
    ("test_pension_ircantec.py", "test_la_pension_suit_les_dix_neuf_enquetes_intermediaires"),
    ("test_pension_rci.py", "test_la_grille_suit_la_pension_du_rci_apres_sa_creation"),
    ("test_perimetre.py", "test_la_variante_avec_naissances_etalees_ne_cumule_pas_les_proratas"),
    ("test_pib_reel.py",
     "test_le_pib_du_bilan_retrouve_les_indices_de_volume_et_la_part_du_cor"),
    ("test_projection_activite.py", "test_projection_autonome_reproduit_le_csv"),
    ("test_reversion_autonome.py", "test_projection_immediate_reproduit_les_46_services"),
    ("test_reversion_differee.py", "test_projection_sans_regimes_sur_les_46_exercices"),
    ("test_reversion_regimes.py", "test_projection_a_mortalite_commune_sur_les_46_exercices"),
    ("test_ventilation_complementaires.py",
     "test_en_2024_les_deux_caisses_retrouvent_les_parts_des_comptes"),
)


#: Les tests des pages tombés deux fois ou plus sur main du 1er novembre au
#: 25 décembre 2026, en quelques secondes chacun, après des envois que la suite
#: rapide laissait passer : elle ne lit pas les pages. Depuis que chaque envoi
#: ne joue que les tests de ce qu'il change, le filet du site les porte.
GARDES_DU_SITE = (
    ("test_web.py", "test_une_page_depliee_tient_son_budget"),
    ("test_web.py", "test_aucune_page_ne_depasse_son_budget_de_lecture"),
    ("test_web_revues.py", "test_le_procede_ce_n_est_pas_x_c_est_y_a_disparu"),
    ("test_web_revues.py", "test_la_navigation_met_l_electeur_d_abord"),
    ("test_web_revues.py", "test_droits_non_cotises_disent_ce_que_le_moteur_sert"),
    ("test_formulaire.py", "test_la_saisie_n_est_gardee_que_par_le_navigateur"),
    ("test_solde_fusion.py", "test_l_accueil_cite_les_deux_recettes_hors_du_travail"),
    ("test_ecrans.py", "test_aucune_page_ne_se_decale_en_se_chargeant"),
    ("test_ecrans.py", "test_le_nom_de_chaque_regime_se_lit_a_cote_de_son_disque"),
)


def test_ce_qui_est_lent_sans_etre_une_regle_n_est_pas_de_la_suite_rapide():
    perdus = [(f, t) for (f, t) in HORS_DE_LA_SUITE_RAPIDE if t not in _fonctions(f)]
    assert not perdus, f"{perdus} : ces tests n'existent plus"
    assert [t for t in HORS_DE_LA_SUITE_RAPIDE if conftest.niveau(*t) == "rapide"] == []


def test_les_tests_des_pages_qui_ont_rougi_main_sont_du_filet_du_site():
    assert [garde for garde in GARDES_DU_SITE if garde not in conftest.SITE] == []


def test_ce_qui_refait_les_temoins_n_est_pas_du_filet_du_site():
    """Cinq minutes à lui seul, quand le reste du filet en prend une ou deux ;
    et une session qui retouche une page vient de refaire les témoins."""
    assert ("test_web.py", "test_les_temoins_du_portage_sont_a_jour") not in conftest.SITE


def test_les_gardes_qui_ont_rougi_main_sont_de_la_suite_rapide():
    """Rapides et souvent rouges : la suite rapide, qu'une session joue avant
    d'envoyer dès qu'elle touche au calcul, les porte."""
    assert [garde for garde in GARDES_RAPIDES if conftest.niveau(*garde) != "rapide"] == []


def test_chaque_fichier_range_existe():
    absents = sorted(f for f in conftest.COMPLETS | conftest.CONTROLES
                     if not (TESTS / f).is_file())
    assert not absents, f"{absents} : la table de tests/conftest.py nomme des fichiers disparus"


def test_un_fichier_n_a_qu_un_niveau():
    assert not conftest.COMPLETS & conftest.CONTROLES


def test_chaque_exception_vise_un_test_qui_existe():
    perdues = [(f, t) for (f, t) in conftest.EXCEPTIONS
               if not (TESTS / f).is_file() or t not in _fonctions(f)]
    assert not perdues, f"{perdues} : ces exceptions ne visent plus aucun test"


def test_le_filet_du_site_vise_des_tests_qui_existent():
    """Un test du filet renommé ou déplacé n'y serait plus, sans bruit."""
    perdus = [(f, t) for (f, t) in conftest.SITE
              if not (TESTS / f).is_file() or t not in _fonctions(f)]
    assert not perdus, f"{perdus} : le filet du site ne vise plus ces tests"


def test_chaque_niveau_est_un_niveau_connu():
    assert set(conftest.EXCEPTIONS.values()) <= set(conftest.NIVEAUX)


def test_un_fichier_que_rien_ne_nomme_est_rapide():
    """Une règle nouvelle entre dans la suite rapide sans qu'on y pense."""
    assert conftest.niveau("test_une_regle_nouvelle.py", "test_elle_se_lit_au_texte") == "rapide"
    assert conftest.niveau("test_web.py", "test_quelconque") == "complet"
    assert conftest.niveau("test_oracle.py",
                           "test_les_exemples_publies_par_les_caisses_sont_reproduits") == "rapide"


# -- les tests courts, que l'envoi rejoue ----------------------------------------


def test_un_test_est_court_tant_que_la_course_ne_l_a_pas_releve_long():
    """Un test neuf, que la course n'a pas encore mesuré, est court ; un test
    long l'est pour tous ses cas ; le navigateur et l'outillage, qu'un
    changement du calcul ne casse guère, n'en sont pas."""
    longs = {"tests/test_web.py::test_long"}
    assert conftest.est_court("tests/test_web.py::test_neuf[1-a::b]", longs)
    assert not conftest.est_court("tests/test_web.py::test_long[1-a::b]", longs)
    assert not conftest.est_court("tests/test_ecrans.py::test_neuf", longs)


def test_chaque_fichier_hors_des_courts_existe():
    assert sorted(f for f in conftest.HORS_DES_COURTS if not (TESTS / f).is_file()) == []


def test_les_tests_courts_passent_un_calcul_lourd_que_la_memoire_n_a_pas(tmp_path):
    """Un changement du calcul vide la mémoire des calculs lourds : les refaire
    prendrait à la session le quart d'heure qu'ils prennent à GitHub. Sous
    ``-m court``, et là seulement, le test qui en demande un se passe, que ce
    soit lui ou sa fixture, et les comparaisons aux fichiers que la fabrique
    refait lui restent."""
    (tmp_path / "tests").mkdir()
    (tmp_path / ".github").mkdir()
    shutil.copy(TESTS / "conftest.py", tmp_path / "tests" / "conftest.py")
    (tmp_path / ".github" / "durees_suite.tsv").write_text(
        "tests/test_essai.py\t3\t2\ntests/test_essai.py::test_long\n", encoding="utf-8")
    (tmp_path / "tests" / "test_essai.py").write_text(
        "import pytest\n"
        "from retraite_notionnelle import fabrique, memoire\n\n"
        "def lourd():\n"
        "    return memoire.memoriser((\"essai_des_courts\",), lambda: object)\n\n"
        "@pytest.fixture(scope=\"module\")\n"
        "def le_sien():\n"
        "    return lourd()\n\n"
        "def test_lourd():\n    assert lourd()\n\n"
        "def test_sa_fixture(le_sien):\n    assert le_sien\n\n"
        "def test_leger():\n    assert fabrique.compare_ailleurs(\"pages\")\n\n"
        "def test_long():\n    pass\n", encoding="utf-8")

    def jouer(*choix: str) -> str:
        return subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", *choix],
            cwd=tmp_path, capture_output=True, text=True, encoding="utf-8",
            env={**{k: v for k, v in os.environ.items()
                    if not k.startswith(("FABRIQUE_", "PYTEST_"))},
                 # Rien de cet essai n'entre dans la mémoire du dépôt.
                 memoire.SANS_MEMOIRE: "1"}).stdout

    courts = jouer("-m", "court")
    assert "1 passed, 2 skipped, 1 deselected" in courts, courts
    assert "un calcul lourd que la mémoire n'a pas" in courts
    tous = jouer("-k", "lourd or fixture or long")
    assert "3 passed, 1 deselected" in tous, tous


# -- les fichiers isolés -------------------------------------------------------


def test_chaque_fichier_isole_et_ce_qu_il_lit_existent():
    racine = TESTS.parent
    absents = sorted(c for c in conftest.ISOLES if not (TESTS / c.split("::")[0]).is_file())
    absents += sorted(c for c in conftest.ISOLES if "::" in c
                      and c.split("::")[1] not in _fonctions(c.split("::")[0]))
    absents += sorted(c for lus in conftest.ISOLES.values() for c in lus
                      if not (racine / c).exists())
    assert not absents, f"{absents} : la table des fichiers isolés nomme des fichiers disparus"


def _arbre_isole(cle: str) -> ast.AST:
    """Le fichier isolé, ou la seule fonction du test isolé."""
    fichier, _, test = cle.partition("::")
    arbre = ast.parse((TESTS / fichier).read_text(encoding="utf-8"))
    if not test:
        return arbre
    return next(n for n in arbre.body if isinstance(n, ast.FunctionDef) and n.name == test)


def test_un_test_isole_ne_lit_rien_de_son_fichier():
    """Déclaré seul, un test ne demande aucune fixture ni ne lit aucun nom de
    son module, hors ``pytest`` et ``__file__`` : son fichier, qui lit le modèle, entre dans
    son empreinte, mais pas les modules qu'il importe."""
    for cle in (c for c in conftest.ISOLES if "::" in c):
        fonction = _arbre_isole(cle)
        assert not fonction.args.args, (cle, "demande une fixture")
        locaux = {n.id for n in ast.walk(fonction)
                  if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        locaux |= {alias.asname or alias.name.split(".")[0] for n in ast.walk(fonction)
                   if isinstance(n, (ast.Import, ast.ImportFrom)) for alias in n.names}
        lus = {n.id for n in ast.walk(fonction)
               if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        lus |= {n.target.id for n in ast.walk(fonction) if isinstance(n, ast.comprehension)
                and isinstance(n.target, ast.Name)}
        externes = lus - locaux - set(dir(builtins))
        assert externes <= {"pytest", "__file__"}, (cle, sorted(externes))


def test_un_fichier_isole_n_importe_rien_du_depot():
    """Isolé, il ne lit que ce qu'il déclare : un import du modèle, ou d'un
    module des tests, ferait dépendre son résultat de ce que son empreinte
    ne lit pas. Déclaré seul, un test n'importe, lui, rien du dépôt."""
    for fichier in conftest.ISOLES:
        arbre = _arbre_isole(fichier)
        modules = {alias.name.split(".")[0] for n in ast.walk(arbre)
                   if isinstance(n, ast.Import) for alias in n.names}
        modules |= {(n.module or "").split(".")[0] for n in ast.walk(arbre)
                    if isinstance(n, ast.ImportFrom) and not n.level}
        assert modules <= {"__future__", "pathlib", "pytest", "shutil", "subprocess"}, (
            fichier, sorted(modules))


def test_l_empreinte_d_un_fichier_isole_suit_ce_qu_il_lit(monkeypatch, tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_isole.py").write_text("def test_x(): pass\n", encoding="utf-8")
    (tmp_path / "tests" / "conftest.py").write_text("", encoding="utf-8")
    (tmp_path / "script.sh").write_text("echo 1\n", encoding="utf-8")
    monkeypatch.setattr(conftest, "RACINE", tmp_path)
    monkeypatch.setattr(conftest, "ISOLES", {"test_isole.py": ("script.sh",)})
    monkeypatch.setattr(conftest, "OUTILS_DES_ISOLES", ())
    monkeypatch.setattr(conftest, "_EMPREINTES", {})
    avant = conftest.empreinte_isolee("test_isole.py")
    (tmp_path / "script.sh").write_text("echo 2\n", encoding="utf-8")
    assert conftest.empreinte_isolee("test_isole.py") == avant      # une fois par processus
    monkeypatch.setattr(conftest, "_EMPREINTES", {})
    apres = conftest.empreinte_isolee("test_isole.py")
    assert apres != avant
    assert (conftest.marque_de_reussite(apres, "tests/test_isole.py::test_x")
            != conftest.marque_de_reussite(avant, "tests/test_isole.py::test_x"))


def test_l_empreinte_d_un_test_isole_suit_les_dossiers_qu_il_lit(monkeypatch, tmp_path):
    """Un fichier retouché, né ou disparu, à toute profondeur du dossier
    déclaré, relance le test ; le test seul prime sur son fichier."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_isole.py").write_text("def test_x(): pass\n", encoding="utf-8")
    (tmp_path / "tests" / "conftest.py").write_text("", encoding="utf-8")
    (tmp_path / "moteur" / "js").mkdir(parents=True)
    (tmp_path / "moteur" / "js" / "a.js").write_text("1\n", encoding="utf-8")
    monkeypatch.setattr(conftest, "RACINE", tmp_path)
    monkeypatch.setattr(conftest, "ISOLES", {"test_isole.py::test_x": ("moteur",)})
    monkeypatch.setattr(conftest, "OUTILS_DES_ISOLES", ())
    assert conftest.cle_isolee("test_isole.py", "test_x") == "test_isole.py::test_x"
    assert conftest.cle_isolee("test_isole.py", "test_y") is None

    def empreinte():
        monkeypatch.setattr(conftest, "_EMPREINTES", {})
        return conftest.empreinte_isolee("test_isole.py::test_x")

    vues = [empreinte()]
    (tmp_path / "moteur" / "js" / "a.js").write_text("2\n", encoding="utf-8")
    vues.append(empreinte())
    (tmp_path / "moteur" / "js" / "b.js").write_text("", encoding="utf-8")
    vues.append(empreinte())
    (tmp_path / "moteur" / "js" / "b.js").unlink()
    (tmp_path / "moteur" / "js" / "c.js").write_text("", encoding="utf-8")
    vues.append(empreinte())
    (tmp_path / "moteur" / "js" / "c.js").unlink()
    (tmp_path / "moteur" / "js" / "__pycache__").mkdir()
    (tmp_path / "moteur" / "js" / "__pycache__" / "x.pyc").write_bytes(b"")
    assert len(set(vues)) == 4 and empreinte() == vues[1]
