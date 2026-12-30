"""Le témoin du droit : ce que le portage rend des appels du droit, figé
(action 161, étape 8e).

Les exemples d'OpenFisca et des caisses, et les tests qui appellent le droit
fonction par fonction à travers le pont (:func:`pont.droit`), faisaient
refaire chaque appel au jumeau Python, au bit près
(``outils_pont.droit_et_refait``). Le moteur Python se retirant, une
référence figée prend sa place : ``tests/temoins/droit.json`` porte, sous
l'empreinte de la demande (les appels, leurs carrières et les paramètres, mis
en données comme le pont les envoie), l'empreinte de ce que le portage en rend
et de ce qu'il en refuse, chaque flottant lu à douze chiffres significatifs
(:func:`outils_valeurs.empreinte_de_la_valeur`). Une demande neuve s'y
ajoute, et un rendu qui a bougé s'y refait, par
``FIGER_DROIT=1 python -m pytest <fichier>`` ;
``scripts/construire_temoins.py --droit`` relance chaque test qui appelle le
droit, ``FIGER_DROIT`` nommant le fichier où leurs demandes s'écrivent à la
suite.
"""

from __future__ import annotations

import importlib.util
import json

import outils_pont
import outils_valeurs
import pytest
from outils_pont import droit_et_fige, empreinte_de_la_demande
from outils_valeurs import empreinte_de_la_valeur

from retraite_notionnelle import pont


@pytest.fixture
def temoin_vide(tmp_path, monkeypatch):
    chemin = tmp_path / "droit.json"
    chemin.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(outils_pont, "TEMOIN_DU_DROIT", chemin)
    monkeypatch.delenv("FIGER_DROIT", raising=False)
    # Le témoin même s'éprouve ici, sous la garde des présomptions aussi.
    monkeypatch.delenv("PRESOMPTIONS_DECALEES", raising=False)
    outils_pont.droit_fige.cache_clear()
    yield chemin
    outils_pont.droit_fige.cache_clear()


@pytest.fixture
def portage(monkeypatch):
    """Un portage simulé, sans node : il rend le double du premier argument
    de chaque appel, et refuse un appel dont la fonction finit par
    ``refusee``."""
    rendus = {"facteur": 2.0}

    def droit(appels, parametres=None, paquet=None):
        lus = {cle: rendus["facteur"] * arguments[0] for cle, (fonction, *arguments)
               in appels.items() if not fonction.endswith("refusee")}
        refus = {cle: "refusé" for cle, (fonction, *_) in appels.items()
                 if fonction.endswith("refusee")}
        return lus, refus

    monkeypatch.setattr(outils_pont, "DROIT_DU_PORTAGE", droit)
    return rendus


APPELS = {"a": ("calendrier.en_mois", 1.5), "b": ("liquider.refusee", 3)}


def test_la_demande_a_l_empreinte_de_ce_que_le_pont_envoie():
    """Deux demandes qui envoient la même chose au portage ont la même
    empreinte ; une valeur, une clé ou des paramètres de plus la changent.
    Le moteur du scénario 1 s'y lit avec les tables qu'on lui prête."""
    assert empreinte_de_la_demande(dict(APPELS)) == empreinte_de_la_demande(dict(APPELS))
    assert empreinte_de_la_demande({"a": ("calendrier.en_mois", 1.5)}) != (
        empreinte_de_la_demande({"a": ("calendrier.en_mois", 2.5)}))
    assert empreinte_de_la_demande({"a": ("calendrier.en_mois", 1.5)}) != (
        empreinte_de_la_demande({"z": ("calendrier.en_mois", 1.5)}))
    moteur = {"a": ("ouvrir.duree_requise", pont.MOTEUR, 1960)}
    prete = {"a": ("ouvrir.duree_requise", pont.MOTEUR.pretant("x", "y"), 1960)}
    assert empreinte_de_la_demande(moteur) != empreinte_de_la_demande(prete)
    from retraite_notionnelle.config import Parametres

    assert empreinte_de_la_demande(moteur) != empreinte_de_la_demande(moteur, Parametres())


def test_une_demande_absente_du_temoin_arrete_le_test(temoin_vide, portage):
    """Une demande que le témoin ne porte pas n'a pas de référence : le test
    qui la fait s'arrête, et dit comment l'y ajouter."""
    with pytest.raises(AssertionError, match="FIGER_DROIT=1"):
        droit_et_fige(dict(APPELS))


def test_sous_figer_droit_la_demande_s_ajoute_au_temoin(temoin_vide, portage, monkeypatch):
    """Sous ``FIGER_DROIT=1``, la demande absente s'ajoute au témoin, sous
    son empreinte, avec les fonctions qu'elle appelle et l'empreinte de ce que
    le portage en rend et en refuse ; faite de nouveau sans la variable, elle
    passe, et la fonction rend ce que le portage rend."""
    monkeypatch.setenv("FIGER_DROIT", "1")
    assert droit_et_fige(dict(APPELS)) == ({"a": 3.0}, {"b": "refusé"})
    fige = json.loads(temoin_vide.read_text(encoding="utf-8"))
    assert fige == {empreinte_de_la_demande(dict(APPELS)): {
        "fonctions": ["calendrier.en_mois", "liquider.refusee"],
        "rendu": empreinte_de_la_valeur({"lus": {"a": 3.0}, "refus": {"b": "refusé"}})}}
    monkeypatch.delenv("FIGER_DROIT")
    outils_pont.droit_fige.cache_clear()
    assert droit_et_fige(dict(APPELS)) == ({"a": 3.0}, {"b": "refusé"})


def test_un_rendu_qui_bouge_arrete_le_test_et_se_refait_sous_figer(temoin_vide, portage,
                                                                   monkeypatch):
    """Le portage ne rend plus ce que le témoin porte, d'un ulp au-delà du
    bruit de la libm : le test s'arrête, nomme les fonctions appelées, et dit
    comment refaire le témoin si le déplacement est voulu ; sous
    ``FIGER_DROIT=1``, le rendu s'y refait. Le dernier bit qu'une autre libm
    déplace, lui, n'arrête rien."""
    monkeypatch.setenv("FIGER_DROIT", "1")
    droit_et_fige(dict(APPELS))
    monkeypatch.delenv("FIGER_DROIT")
    outils_pont.droit_fige.cache_clear()
    portage["facteur"] = 2.0 * (1 + 1e-15)
    droit_et_fige(dict(APPELS))
    portage["facteur"] = 2.0 * (1 + 1e-9)
    with pytest.raises(AssertionError, match="calendrier.en_mois.*construire_temoins.py --droit"):
        droit_et_fige(dict(APPELS))
    monkeypatch.setenv("FIGER_DROIT", "1")
    droit_et_fige(dict(APPELS))
    monkeypatch.delenv("FIGER_DROIT")
    outils_pont.droit_fige.cache_clear()
    droit_et_fige(dict(APPELS))


def test_sur_un_autre_paquet_il_n_y_a_rien_a_confronter(temoin_vide, portage):
    """Sur un paquet qui n'est pas celui du dépôt, le portage rend ce qu'il
    rend : le témoin ne porte que le paquet du dépôt."""
    assert droit_et_fige(dict(APPELS), paquet=b"{}") == ({"a": 3.0}, {"b": "refusé"})


def test_le_jumeau_python_du_droit_est_retire():
    """Plus aucun appel du droit ne se refait au moteur Python : les jumeaux
    du droit et l'aide qui les confrontait sont partis (action 161, étape
    8e)."""
    for nom in ("JUMEAUX_DU_DROIT", "droit_et_refait", "_simulateur_du_droit"):
        assert not hasattr(outils_pont, nom), nom


def test_sous_un_fichier_a_figer_les_demandes_s_y_ecrivent_a_la_suite(temoin_vide, portage,
                                                                      monkeypatch, tmp_path):
    """Refaire le témoin fige trois mille demandes de quatre processus : le
    récrire en entier à chacune, sous verrou, prenait plus de temps que les
    tests. ``FIGER_DROIT`` nomme alors le fichier où chaque demande s'ajoute,
    sur sa ligne ; le témoin du dépôt n'est ni lu ni touché."""
    a_la_suite = tmp_path / "demandes.jsonl"
    monkeypatch.setenv("FIGER_DROIT", str(a_la_suite))
    temoin_vide.write_text("illisible", encoding="utf-8")
    assert droit_et_fige(dict(APPELS)) == ({"a": 3.0}, {"b": "refusé"})
    autres = {"c": ("calendrier.en_mois", 4.0)}
    droit_et_fige(autres)
    assert [json.loads(ligne) for ligne in a_la_suite.read_text(encoding="utf-8").splitlines()] == [
        [empreinte_de_la_demande(dict(APPELS)), {
            "fonctions": ["calendrier.en_mois", "liquider.refusee"],
            "rendu": empreinte_de_la_valeur({"lus": {"a": 3.0}, "refus": {"b": "refusé"}})}],
        [empreinte_de_la_demande(autres), {
            "fonctions": ["calendrier.en_mois"],
            "rendu": empreinte_de_la_valeur({"lus": {"c": 8.0}, "refus": {}})}]]
    assert temoin_vide.read_text(encoding="utf-8") == "illisible"


def _construire_temoins():
    """Le module de ``scripts/construire_temoins.py``, et la racine du dépôt."""
    racine = outils_pont.TEMOIN_DU_DROIT.parents[2]
    chemin = racine / "scripts" / "construire_temoins.py"
    specification = importlib.util.spec_from_file_location("construire_temoins", chemin)
    construire_temoins = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(construire_temoins)
    return construire_temoins, racine


def test_chaque_test_qui_appelle_le_droit_se_relance_pour_refaire_le_temoin():
    """``scripts/construire_temoins.py --droit`` refait le témoin du droit en
    relançant, sur tous les cœurs, chaque test qui appelle
    :func:`droit_et_fige`, et non son fichier entier : leurs demandes
    s'écrivent à part, une demande qu'aucun test ne fait plus sort du témoin,
    et celui du dépôt n'est pas touché tant que le script ne l'écrit pas."""
    construire_temoins, racine = _construire_temoins()
    lancees = []

    def lancer(commande, cwd, env, **_):
        lancees.append(commande)
        assert cwd == racine and "TEMOIN_DU_DROIT" not in env and "FIGER_VALEURS" not in env
        with open(env["FIGER_DROIT"], "a", encoding="utf-8") as a_la_suite:
            for empreinte, rendu in (("0" * 16, "1" * 16), ("2" * 16, "3" * 16),
                                     ("0" * 16, "1" * 16)):
                a_la_suite.write(json.dumps([empreinte, {"fonctions": [], "rendu": rendu}]) + "\n")

    assert construire_temoins.relances([construire_temoins.DROIT], lancer) == {
        construire_temoins.DROIT: {
            "0" * 16: {"fonctions": [], "rendu": "1" * 16},
            "2" * 16: {"fonctions": [], "rendu": "3" * 16}}}
    [commande] = lancees
    assert commande[1:3] == ["-m", "pytest"]
    assert commande[commande.index("-n"):][:4] == ["-n", "auto", "--dist", "worksteal"]
    tests = outils_pont.tests_qui_appellent_le_droit()
    assert commande[-len(tests):] == [f"tests/{test}" for test in tests]


def test_les_valeurs_et_le_droit_se_refont_d_un_seul_lancement(monkeypatch):
    """Chacun des deux témoins relançait ses tests par un pytest à lui, les
    deux à la fois sur les mêmes cœurs : deux fois les processus et les
    moteurs à ouvrir (mesure du 30 décembre 2026, action 135). Un seul
    lancement joue les deux listes et refait les deux témoins ; qui n'en
    demande qu'un ne relance que ses tests."""
    construire_temoins, _ = _construire_temoins()
    valeurs, droit = construire_temoins.VALEURS, construire_temoins.DROIT
    lancees = []

    def lancer(commande, env, **_):
        lancees.append(commande)
        outils_pont.Path(env["TEMOIN_DES_VALEURS"]).write_text(
            json.dumps({"test_pont.py::essai": {"valeur": "1" * 16}}), encoding="utf-8")
        outils_pont.Path(env["FIGER_DROIT"]).write_text(
            json.dumps(["0" * 16, {"fonctions": [], "rendu": "2" * 16}]) + "\n", encoding="utf-8")

    refaits = {valeurs: {"test_pont.py::essai": {"valeur": "1" * 16}},
               droit: {"0" * 16: {"fonctions": [], "rendu": "2" * 16}}}
    assert construire_temoins.relances([valeurs, droit], lancer) == refaits
    [commande] = lancees
    assert {f"tests/{test}" for test in (*outils_valeurs.tests_qui_figent(),
                                         *outils_pont.tests_qui_appellent_le_droit())} == {
        morceau for morceau in commande if morceau.startswith("tests/")}

    demandes = []
    monkeypatch.setattr(construire_temoins, "relances", lambda temoins: (
        demandes.append(list(temoins)) or {temoin: refaits[temoin] for temoin in temoins}))
    for nom in ("servis", "sorties", "_simulations", "_pages"):
        monkeypatch.setattr(construire_temoins, nom, lambda *_: {})
    assert set(construire_temoins.construire()) > {valeurs, droit}
    assert list(construire_temoins.construire(seulement_les_valeurs=True)) == [valeurs]
    assert list(construire_temoins.construire(seulement_le_droit=True)) == [droit]
    assert list(construire_temoins.construire(seulement_les_servis=True)) == [
        construire_temoins.SERVIS]
    assert demandes == [[valeurs, droit], [valeurs], [droit]]


def test_seuls_les_tests_qui_appellent_le_droit_se_relancent():
    """Le témoin relançait en entier les fichiers qui appellent le droit :
    2 174 tests, dont 876 l'appelaient, et les trois quarts du temps allaient
    aux autres (mesure du 28 décembre 2026). Un test l'appelle par son corps,
    par une aide de son fichier, ou par une fonction de ``test_oracle.py``
    qu'il importe ; un fichier qui charge ``scripts/simulateurs.py`` l'appelle
    à travers un script, et se relance entier."""
    tests = outils_pont.tests_qui_appellent_le_droit()
    assert {
        "test_reversion.py::test_la_majoration_reversee_depuis_2019_ne_garde_pas_le_coefficient",
        "test_oracle.py::test_l_age_legal_se_mesure_a_la_date_d_effet_de_la_pension",
        "test_justesse.py::test_chaque_cas_des_preuves_du_depot_est_rejoue",
        "test_simulateurs.py",
    } <= set(tests)
    assert "test_reversion.py::test_la_base_des_liberaux_attend_cinquante_cinq_ans" not in tests
    assert {test.partition("::")[0] for test in tests} == set(
        outils_pont.fichiers_qui_appellent_le_droit())


def test_les_temoins_se_refont_tous_a_la_fois(monkeypatch):
    """Les témoins des valeurs et du droit relancent des tests, dans des
    processus à eux (diagnostic de la suite du 2 décembre, geste 5) ;
    les pages se rendent dans le leur, comme les scripts de comparaison. Faits
    à la suite, ces deux-là laissaient plus de deux cœurs sur quatre sans
    travail pendant la dernière minute (mesuré le 30 décembre 2026, action
    135). Chacun attend ici que tous les autres aient commencé, ce qu'une
    construction en série ne permettrait jamais. Ce que le pont calcule, un
    seul processus node, se fait l'un après l'autre."""
    import threading

    construire_temoins, _ = _construire_temoins()
    partis = {nom: threading.Event() for nom in ("relances", "sorties", "_pages", "servis")}
    au_pont = []

    def rejoindre(nom):
        partis[nom].set()
        for autre, parti in partis.items():
            assert parti.wait(10), f"{nom} attend {autre}, qui n'est pas parti"
        return {nom: {}}

    def servis(figes):
        au_pont.append("les servis commencent")
        refaits = rejoindre("servis")
        au_pont.append("les servis finissent")
        return refaits

    def simulations():
        au_pont.append("les simulations")
        return {"_simulations": {}}

    monkeypatch.setattr(construire_temoins, "relances", lambda temoins: {
        temoin: rejoindre("relances") for temoin in temoins})
    monkeypatch.setattr(construire_temoins, "sorties", lambda figes: rejoindre("sorties"))
    monkeypatch.setattr(construire_temoins, "_pages", lambda: rejoindre("_pages"))
    monkeypatch.setattr(construire_temoins, "servis", servis)
    monkeypatch.setattr(construire_temoins, "_simulations", simulations)
    fichiers = construire_temoins.construire()
    assert {chemin.name: json.loads(contenu) for chemin, contenu in fichiers.items()} == {
        "servis.json": {"servis": {}}, "sorties.json": {"sorties": {}},
        "valeurs.json": {"relances": {}}, "droit.json": {"relances": {}},
        "simulations.json": {"_simulations": {}}, "pages.json": {"_pages": {}}}
    assert au_pont == ["les servis commencent", "les servis finissent", "les simulations"]


def test_le_temoin_du_depot_est_ecrit_et_trie():
    """Le témoin du dépôt existe, chaque entrée porte ses fonctions et son
    rendu, et ses fonctions sont toutes celles que le pont relit."""
    figes = json.loads(outils_pont.TEMOIN_DU_DROIT.read_text(encoding="utf-8"))
    assert figes
    for entree in figes.values():
        assert set(entree) == {"fonctions", "rendu"}
        assert set(entree["fonctions"]) <= set(pont.LECTURES_DU_DROIT)


def test_sous_la_garde_des_presomptions_le_temoin_du_droit_se_tait(temoin_vide, portage,
                                                                    monkeypatch):
    """La garde des présomptions (``PRESOMPTIONS_DECALEES``,
    ``tests/conftest.py``) décale ce que le portage lit, et ce que les tests
    lui demandent : le témoin, figé sous les présomptions du vocabulaire, ne
    peut que s'en écarter. Sous elle, il n'est ni lu ni écrit, comme le témoin
    des valeurs ; le portage rend ce qu'il rend."""
    from conftest import PRESOMPTIONS_DECALEES

    monkeypatch.setenv(PRESOMPTIONS_DECALEES, "1")
    monkeypatch.setenv("FIGER_DROIT", "1")
    assert droit_et_fige(dict(APPELS)) == ({"a": 3.0}, {"b": "refusé"})
    assert json.loads(temoin_vide.read_text(encoding="utf-8")) == {}


def test_le_temoin_se_refait_aussi_des_tests_qui_passent_par_l_oracle():
    """``scripts/simulateurs.py`` interroge le droit par les fonctions de
    ``tests/test_oracle.py``, qui confrontent au témoin : ``test_simulateurs.py``
    lui fait des demandes sans nommer ``droit_et_fige``. Le témoin refait à
    neuf (``construire_temoins.py --droit``) relance aussi ce fichier, sans
    quoi ses demandes en sortent et la suite tombe."""
    fichiers = outils_pont.fichiers_qui_appellent_le_droit()
    assert {"test_oracle.py", "test_simulateurs.py"} <= set(fichiers)
    assert "test_droit_fige.py" not in fichiers


def test_le_temoin_se_refait_aussi_des_preuves_de_la_carte_de_justesse():
    """``tests/test_justesse.py`` rejoue les cas des preuves par
    ``_confronter`` de ``tests/test_oracle.py``, sans nommer ``droit_et_fige`` :
    le témoin refait à neuf le relance aussi, sans quoi les demandes des
    grilles de l'âge légal en sortent et la suite tombe (21 novembre 2026)."""
    assert "test_justesse.py" in outils_pont.fichiers_qui_appellent_le_droit()
