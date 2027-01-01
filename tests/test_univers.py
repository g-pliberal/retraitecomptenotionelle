"""Les univers de droit : les comptes notionnels, écrits en couches sur le droit réel.

``docs/architecture.md``, § 4.8 et annexe C.4. Chaque scénario est un univers
(``data/reference/univers/``), une pile de couches (``data/reference/couches/``)
posée sur la carte des règles ; l'univers de la proposition et ses couches sont
dans son dossier, sous les mêmes noms (``tests/test_dossier_de_la_proposition.py``).
Ce test tient le contrat et les règles de la pile ; il fixe ce que le moteur tire
de chaque univers, qui est ce que le simulateur calculait avant la phase 7 ; il
montre ce que le moteur refuse ; et il fabrique, pour chaque univers notionnel, la
liste des fiches du droit réel qu'aucune couche ne décide (§ 4.8, § 6.7).
"""

from __future__ import annotations

import dataclasses
import re
import shutil
from pathlib import Path

import pytest
import yaml

from retraite_notionnelle.config import (
    RACINE_DONNEES,
    Parametres,
    PartCotisation,
    SourceCotisations,
)
from retraite_notionnelle.noyau import carte, univers
from retraite_notionnelle.noyau import calcul_notionnel as moteur
from outils_fiches import periodes_ecrites

RACINE = Path(__file__).resolve().parents[1]
REFERENCE = RACINE_DONNEES / "reference"
NOTIONNELS = ("notionnel_retroactif", "notionnel_prospectif",
              "notionnel_retroactif_employeur", "notionnel_prospectif_employeur",
              "notionnel_liberal")
#: Ce que la liquidation fictive des droits acquis neutralise : ce que le texte
#: de la proposition retire — « Ni majorations enfants, ni MDA, ni AVPF, ni
#: bonifications, ni réversion, ni trimestres gratuits » —, et la décote, qui
#: n'est pas d'un droit déjà ouvert. L'AVPF et les périodes assimilées y
#: manquaient jusqu'au 31 décembre 2026.
CONTRIBUTIF_SEUL = frozenset({"avantages_non_contributifs", "avpf", "periodes_assimilees",
                              "points_gratuits", "decote_surcote"})


@pytest.fixture(scope="module")
def tous():
    return univers.charger()


@pytest.fixture(scope="module")
def calculs(tous):
    parametres = Parametres()
    return {cle: moteur.calcul_notionnel(u, parametres)
            for cle, u in tous.items() if not u.est_le_droit_reel}


def _copie(tmp_path: Path) -> tuple[Path, Path]:
    """Les univers et les couches, ceux de la proposition avec les autres, copiés
    pour qu'un test les fausse."""
    for sorte in ("univers", "couches"):
        for dossier in univers.dossiers(sorte):
            shutil.copytree(dossier, tmp_path / sorte, dirs_exist_ok=True)
    return tmp_path / "univers", tmp_path / "couches"


def _ecrire(dossier: Path, donnee: dict) -> None:
    (dossier / f"{donnee['id']}.yaml").write_text(
        yaml.safe_dump(donnee, allow_unicode=True, sort_keys=False), encoding="utf-8")


# -- ce qui tient ----------------------------------------------------------------

def test_les_univers_tiennent():
    """Le contrat C.4 sans erreur ni manque, les règles de la pile, et chaque
    passage que cite une couche ou une fiche ajoutée au droit réel retrouvé
    mot pour mot dans son texte, celui de la théorie ou celui de la
    proposition (§ 3.1)."""
    assert univers.controler() == []


def test_les_six_scenarios_sont_six_univers(tous):
    """Le droit réel, puis les quatre comptes purs et la proposition, dans
    l'ordre de leurs numéros ; la liste que le tableau, la page et l'API citent
    en est tirée."""
    from retraite_notionnelle.donnees.simulateur import SCENARIOS_NOTIONNELS

    assert list(tous) == ["actuel", *NOTIONNELS]
    assert [u.numero for u in tous.values()] == [1, 2, 3, 4, 5, 6]
    assert tous["actuel"].est_le_droit_reel and tous["actuel"].couches == ("droit_reel",)
    assert SCENARIOS_NOTIONNELS == tuple((u.id, u.numero, u.nom)
                                         for u in univers.notionnels())


def test_les_couches_se_composent_comme_les_scenarios(tous):
    """Le scénario 4 est le 2 plus la part patronale, le 5 est le 3 plus la
    même part ; le 6 est le 4 jusqu'à la bascule, puis ses propres règles
    (§ 4.8), dont le régime unique est la première : aucun scénario théorique
    ne l'emprunte. Le prospectif est le rétroactif posé sur la transition, et
    la couche du seul calcul est juste sous elle."""
    assert tous["notionnel_retroactif_employeur"].couches == (
        *tous["notionnel_retroactif"].couches, "part_patronale")
    assert tous["notionnel_prospectif_employeur"].couches == (
        *tous["notionnel_prospectif"].couches, "part_patronale")
    assert tous["notionnel_liberal"].couches[:4] == (
        *tous["notionnel_retroactif_employeur"].couches, "regime_unique")
    assert [cle for cle, u in tous.items() if "regime_unique" in u.couches] == [
        "notionnel_liberal"]
    assert tous["notionnel_prospectif"].couches == (
        "droit_reel", "contributif_seul", "valorisation_des_droits_acquis",
        *tous["notionnel_retroactif"].couches[1:])


def test_chaque_univers_se_calcule_comme_sa_pile_le_dit(calculs):
    """Ce que le moteur tire de chaque univers : le compte et ses paramètres,
    la transition et ce que sa liquidation fictive neutralise, et, pour la
    proposition seule, le régime unique, le pilier, la garantie, l'âge légal et
    le chemin des pensions en cours."""
    totale = (("part_cotisation", PartCotisation.TOTALE),)
    attendus = {
        "notionnel_retroactif": (False, (), False, frozenset()),
        "notionnel_prospectif": (True, (), False, CONTRIBUTIF_SEUL),
        "notionnel_retroactif_employeur": (False, totale, False, frozenset()),
        "notionnel_prospectif_employeur": (True, totale, False, CONTRIBUTIF_SEUL),
        "notionnel_liberal": (False, (
            ("part_cotisation", PartCotisation.TOTALE),
            ("source_cotisations", SourceCotisations.TAUX_HISTORIQUES_PUIS_UNIFORME),
            ("taux_cotisation_uniforme", Parametres().taux_cotisation_liberal),
        ), True, frozenset()),
    }
    for cle, (prospectif, modifications, proposition, neutralisations) in attendus.items():
        calcul = calculs[cle]
        assert (calcul.prospectif, calcul.modifications, calcul.neutralisations) == (
            prospectif, modifications, neutralisations), cle
        assert (calcul.fusion, calcul.capitalisation, calcul.garantie, calcul.age_legal,
                calcul.transition) == (proposition,) * 5, cle


def test_un_parametre_qui_se_lit_ailleurs_suit_son_reglage(tous):
    """Le taux unique vaut ce que vaut ``taux_cotisation_liberal`` : un réglage
    du site le déplace sans toucher la couche."""
    calcul = moteur.calcul_notionnel(tous["notionnel_liberal"],
                                     Parametres(taux_cotisation_liberal=0.2))
    assert dict(calcul.modifications)["taux_cotisation_uniforme"] == 0.2


# -- les fiches ajoutées au droit réel, de la théorie et de la proposition ---------

def test_chaque_fiche_ajoutee_au_droit_reel_entre_dans_un_univers_et_dans_le_moteur(tous):
    """Une fiche de la théorie ou de la proposition entre dans un univers au
    moins, et le moteur sait l'appliquer ; il n'en connaît pas qui n'ait sa
    fiche."""
    fiches = set(carte.fiches_ajoutees())
    ajoutees = {f for u in tous.values() for f in u.ajoutees}
    assert fiches == ajoutees == set(moteur.FICHES_DU_MOTEUR)


def test_chaque_fiche_ajoutee_au_droit_reel_est_lue_et_datee():
    """Ce que la veille exige d'une fiche du droit réel, la théorie et la
    proposition l'exigent des leurs, chacune sur son propre texte (§ 3.1) : un
    intitulé, une version qui le cite, une lecture datée et la suivante, un
    effet."""
    proposition = carte.fiches_de_la_proposition()
    for nom, fiche in carte.fiches_ajoutees().items():
        assert len(str(fiche["intitule"]).split()) >= 6, nom
        assert fiche["etat"] == "transcrite", nom
        textes = [t for v in fiche["versions"] for t in v.get("textes") or []]
        sien = "README.md" if nom in proposition else "docs/comptes_notionnels.md"
        assert any(str(t.get("reference", "")).startswith(sien) and t.get("citation")
                   for t in textes), nom
        sources = fiche["sources"]
        assert str(sources["prochaine_relecture"]) > str(sources["lu_le"]), nom
        assert len(str(fiche.get("effet") or "").split()) >= 3, nom


def test_chaque_fiche_ajoutee_au_droit_reel_dit_son_code():
    """« Chaque règle du code a sa fiche, et chaque fiche a son code » (§ 6.7) :
    le code est celui du moteur JavaScript, seul (note de décision 0009,
    action 161) ; ses fonctions sont dans les fichiers nommés, les paramètres
    sont ceux du simulateur, les tests existent."""
    champs = {f.name for f in dataclasses.fields(Parametres)}
    for nom, fiche in carte.fiches_ajoutees().items():
        code = fiche["code"]
        assert "python" not in code, f"{nom} : son code nomme encore du Python"
        for fichier, noms in code["javascript"].items():
            texte = (RACINE / fichier).read_text(encoding="utf-8")
            for fonction in noms:
                assert re.search(rf"\b{re.escape(fonction)}\b", texte), (nom, fichier, fonction)
        assert set(code["parametres"]) <= champs, (nom, set(code["parametres"]) - champs)
        for test in code["tests"]:
            assert (RACINE / test).exists(), (nom, test)


def test_le_compte_garde_les_regles_de_cotisation_qu_il_applique():
    """Les interrupteurs que le compte lit dans les périodes des régimes
    renvoient à des fiches du droit réel : le compte les applique, et la
    couche des comptes notionnels le dit en les gardant. Aucune couche ne les
    neutralise."""
    from retraite_notionnelle.donnees.regimes import fichiers_de_regimes

    lus = ("assiette_plancher", "assiette_forfaitaire", "cotisation_par_classes")
    source = (RACINE / "moteur" / "js" / "compte.js").read_text(encoding="utf-8")
    assert all(re.search(rf"\b{champ}\b", source) for champ in lus)
    designees = {periode[champ] for _, donnee in fichiers_de_regimes(RACINE_DONNEES)
                 for periode in (periodes_ecrites(donnee) if "liquidation" in donnee else ()) for champ in lus
                 if periode.get(champ)}
    couche = univers.Couche.lue(univers.couches()["comptes_notionnels"])
    gardees = {o.fiche for o in couche.operations if o.operation == "garder"}
    assert designees and designees <= gardees
    fiches = carte.fiches()
    for cle, u in univers.charger().items():
        for _, operation in u.decisions:
            if operation.operation == "neutraliser":
                assert not univers.fiches_visees(operation.vise, fiches) & designees, (
                    cle, str(operation))


# -- les fiches sans décision ------------------------------------------------------

def test_chaque_univers_notionnel_liste_ses_fiches_sans_decision(tous):
    """Pour chaque univers notionnel, les fiches du droit réel qu'aucune couche
    ne garde, ne remplace ni ne neutralise : les domaines sans décision (§ 8).
    Aucune n'est décidée, toutes sont du droit réel ; le droit réel n'en a pas,
    il est la carte."""
    fiches = carte.fiches()
    assert univers.sans_decision(tous["actuel"]) == []
    for cle in NOTIONNELS:
        reste = univers.sans_decision(tous[cle])
        assert reste and set(reste) <= set(fiches), cle
        decidees = set()
        for _, operation in tous[cle].decisions:
            decidees |= univers.fiches_visees(operation.vise, fiches)
        assert not decidees & set(reste), cle
        assert "reversion" not in reste and "decote_regime_general" not in reste, cle


def test_une_fiche_ajoutee_au_droit_reel_apparait_sans_decision(tmp_path):
    """Une fiche ajoutée demain au droit réel apparaît d'elle-même dans la
    liste, au lieu de se glisser sans qu'on le voie dans les scénarios 2, 4 et
    6 ; si elle dit une étape que les comptes notionnels neutralisent, elle est
    décidée."""
    regles = tmp_path / "regles"
    shutil.copytree(carte.REGLES, regles)
    fiche = yaml.safe_load((carte.REGLES / "reversion.yaml").read_text(encoding="utf-8"))
    # Le modèle de fiche perd son étape : la réversion en dit une depuis
    # l'ouverture de son domaine, et la règle de demain n'en dit aucune.
    fiche.pop("etape", None)
    for nom, etape in (("regle_de_demain", None), ("decote_de_demain", "liquider_chaque_regime")):
        _ecrire(regles, {**fiche, "id": nom, **({"etape": etape} if etape else {})})
    tous = univers.charger(regles=regles)
    for cle in NOTIONNELS:
        reste = univers.sans_decision(tous[cle], carte.fiches(regles))
        assert "regle_de_demain" in reste and "decote_de_demain" not in reste, cle


# -- ce que la pile refuse ----------------------------------------------------------

def test_deux_couches_qui_touchent_la_meme_fiche_sans_ordre_sont_refusees(tmp_path):
    """Deux couches ne décident pas autrement la même fiche, ne changent pas
    le même paramètre, n'ajoutent pas deux fois la même fiche (§ 4.8)."""
    dossier, couches = _copie(tmp_path)
    _ecrire(couches, {"schema_version": 1, "id": "garde_la_decote", "nom": "Garde la décote",
                      "operations": [{"operation": "garder", "vise": "decote_regime_general"}]})
    _ecrire(couches, {"schema_version": 1, "id": "salariale", "nom": "Part salariale",
                      "operations": [{"operation": "changer_un_parametre",
                                      "vise": "compte_notionnel",
                                      "parametre": "part_cotisation", "valeur": "salariale"}]})
    _ecrire(couches, {"schema_version": 1, "id": "encore_le_compte", "nom": "Encore le compte",
                      "operations": [{"operation": "ajouter", "vise": "compte_notionnel"}]})
    for nom, pile in (("decote", ["garde_la_decote"]), ("parametre", ["part_patronale", "salariale"]),
                      ("double", ["encore_le_compte"])):
        _ecrire(dossier, {"schema_version": 1, "id": nom, "nom": nom,
                          "couches": ["droit_reel", "comptes_notionnels", *pile]})
    erreurs = univers.controler(dossier, couches)
    assert any(e.startswith("univers decote : decote_regime_general") for e in erreurs), erreurs
    assert any(e.startswith("univers parametre : compte_notionnel.part_cotisation")
               for e in erreurs), erreurs
    assert any(e.startswith("univers double : compte_notionnel : ajoutée") for e in erreurs), erreurs


def test_une_couche_excepte_de_son_selecteur_ce_qu_elle_decide_par_son_nom(tmp_path):
    """Une couche qui neutralise une étape et garde par son nom une fiche de
    cette étape l'excepte de son sélecteur (``sauf``) : la fiche n'est décidée
    qu'une fois, par son nom, là où sans l'exception la pile la refuse. Une
    exception ne vaut que pour un sélecteur qui se résout en fiches, hors
    d'une couche d'un seul calcul, et nomme une fiche de la carte que le
    sélecteur atteint et que la couche décide par son nom."""
    dossier, couches = _copie(tmp_path)
    etape = {"operation": "neutraliser", "vise": {"etape": "liquider_chaque_regime"}}
    garde = {"operation": "garder", "vise": "decote_regime_general"}
    _ecrire(couches, {"schema_version": 1, "id": "excepte", "nom": "Excepte la décote",
                      "operations": [{**etape, "sauf": ["decote_regime_general"]}, garde]})
    _ecrire(couches, {"schema_version": 1, "id": "sans_exception", "nom": "Sans exception",
                      "operations": [etape, garde]})
    _ecrire(couches, {"schema_version": 1, "id": "fautive", "nom": "Exceptions fautives",
                      "operations": [
                          {**etape, "sauf": ["chimere", "avpf", "surcote_regime_general"]},
                          {"operation": "garder", "vise": "avpf"},
                          {**garde, "sauf": ["reversion"]}]})
    _ecrire(couches, {"schema_version": 1, "id": "d_un_calcul", "nom": "D'un calcul",
                      "portee": "calcul",
                      "operations": [{"operation": "neutraliser",
                                      "vise": {"domaine": "decote_surcote"},
                                      "sauf": ["decote_regime_general"]}]})
    for nom in ("excepte", "sans_exception", "fautive"):
        _ecrire(dossier, {"schema_version": 1, "id": nom, "nom": nom,
                          "couches": ["droit_reel", nom]})
    erreurs = univers.controler(dossier, couches)
    assert not [e for e in erreurs if e.startswith("univers excepte")
                or e.startswith("couche excepte")], erreurs
    assert "univers sans_exception : decote_regime_general : « neutraliser » par " \
           "sans_exception, « garder » par sans_exception" in erreurs, erreurs
    texte = "\n".join(erreurs)
    for fragment in ("couche fautive : sauf chimere : aucune fiche de la carte ne s'appelle ainsi",
                     "couche fautive : sauf surcote_regime_general : la couche ne la décide "
                     "pas par son nom",
                     "couche fautive : garder decote_regime_general : seul un sélecteur qui se "
                     "résout en fiches en excepte",
                     "couche fautive : sauf avpf : le sélecteur {etape: liquider_chaque_regime} "
                     "ne l'atteint pas",
                     "couche d_un_calcul : neutraliser {domaine: decote_surcote} : une couche "
                     "d'un seul calcul n'excepte rien"):
        assert fragment in texte, fragment
    for faute in ("fautive", "d_un_calcul"):
        (couches / f"{faute}.yaml").unlink()
    (dossier / "fautive.yaml").unlink()
    excepte = univers.charger(dossier, couches)["excepte"]
    fiches = carte.fiches()
    assert "decote_regime_general" not in univers.sans_decision(excepte, fiches)
    decisions = {o.operation: o.visees(fiches) for _, o in excepte.decisions}
    assert decisions["garder"] == {"decote_regime_general"}
    assert "decote_regime_general" not in decisions["neutraliser"]
    assert "surcote_regime_general" in decisions["neutraliser"]


def test_la_pile_a_ses_regles(tmp_path):
    """Le droit réel en bas et seulement là ; une couche qui existe ; une
    couche d'un seul calcul sous une transition ; une fiche de la proposition
    changée après qu'une couche d'en dessous l'a ajoutée."""
    dossier, couches = _copie(tmp_path)
    for nom, pile in (("sans_base", ["comptes_notionnels"]),
                      ("inconnue", ["droit_reel", "licorne"]),
                      ("calcul_seul", ["droit_reel", "contributif_seul", "comptes_notionnels"]),
                      ("trop_tot", ["droit_reel", "part_patronale", "comptes_notionnels"])):
        _ecrire(dossier, {"schema_version": 1, "id": nom, "nom": nom, "couches": pile})
    erreurs = "\n".join(univers.controler(dossier, couches))
    assert "univers sans_base : le droit réel est en bas" in erreurs
    assert "univers inconnue : couches inconnues : licorne" in erreurs
    assert "univers calcul_seul : la couche contributif_seul ne vaut que pour un calcul" in erreurs
    assert "univers trop_tot : part_patronale" in erreurs


def test_une_couche_dit_ce_qu_elle_vise(tmp_path):
    """Une fiche que la carte n'a pas, un sélecteur inconnu, la contributivité
    hors d'un calcul, un paramètre que la fiche ne lit pas, une date qui n'est
    pas nommée, une citation qui n'est ni dans le texte de la théorie ni dans
    celui de la proposition."""
    dossier, couches = _copie(tmp_path)
    _ecrire(couches, {"schema_version": 1, "id": "fautive", "nom": "Fautive",
                      "depuis": {"date": "bascule", "valeur": {"parametre": "annee_bascule"}},
                      "operations": [
                          {"operation": "neutraliser", "vise": "chimere"},
                          {"operation": "neutraliser", "vise": {"humeur": "sombre"}},
                          {"operation": "neutraliser", "vise": {"contributivite": "avpf"}},
                          {"operation": "changer_un_parametre", "vise": "compte_notionnel",
                           "parametre": "age_legal_liberal", "valeur": 60},
                          {"operation": "garder", "vise": "avpf",
                           "motif": "« une promesse que la proposition ne fait pas »"}]})
    erreurs = "\n".join(univers.controler(dossier, couches))
    for fragment in ("aucune fiche de la carte ne s'appelle ainsi",
                     "sélecteur « humeur » inconnu",
                     "la contributivité ne se résout pas en fiches",
                     "ne lit pas « age_legal_liberal »",
                     "« bascule » n'est pas une date nommée",
                     "« une promesse que la proposition ne fait pas » n'est ni dans "
                     "comptes_notionnels.md ni dans README.md"):
        assert fragment in erreurs, fragment


# -- ce que le moteur refuse ----------------------------------------------------------

def _univers(tous, cle, *couches_ajoutees: univers.Couche, sans: tuple[str, ...] = ()) -> univers.Univers:
    base = tous[cle]
    pile = tuple(c for c in base.pile if c.id not in sans) + couches_ajoutees
    return dataclasses.replace(base, pile=pile)


def test_le_moteur_refuse_ce_qu_il_ne_sait_pas_faire(tous):
    """Une fiche ajoutée depuis une autre date que la sienne, un paramètre du
    compte qu'il ne sait pas changer, le pilier sans la garantie, sur un
    compte rétroactif ou ouvert à la bascule, la baisse des pensions en cours
    sur un compte ouvert à la bascule, le fonds des mauvaises années sans
    elle, une neutralisation qu'aucune liquidation ne connaît : chacun
    l'arrête (§ 6.7)."""
    parametres = Parametres()
    pilier = univers.Couche.lue(univers.couches()["capitalisation_obligatoire"])
    garantie = univers.Couche.lue(univers.couches()["garantie_vieillesse"])
    cas = {
        "depuis": _univers(tous, "notionnel_retroactif",
                           dataclasses.replace(pilier, depuis="origine"), garantie),
        "parametre": _univers(tous, "notionnel_retroactif", univers.Couche(
            "etat", "L'État", (univers.Operation("changer_un_parametre", "compte_notionnel",
                                                 "contribution_etat", "entiere"),))),
        "prospectif": _univers(tous, "notionnel_prospectif", pilier),
        "pilier": _univers(tous, "notionnel_retroactif", pilier),
        "transition": _univers(tous, "notionnel_prospectif", univers.Couche.lue(
            univers.couches()["transition_des_pensions_en_cours"])),
        "fonds": _univers(tous, "notionnel_retroactif", univers.Couche.lue(
            univers.couches()["fonds_des_mauvaises_annees"])),
        "neutralisation": _univers(tous, "notionnel_prospectif", univers.Couche(
            "minima", "Sans minima", (univers.Operation("neutraliser", ("domaine", "minima")),),
            portee="calcul")),
        "sans_compte": _univers(tous, "notionnel_liberal", sans=("comptes_notionnels",)),
    }
    messages = {
        "depuis": "le moteur applique capitalisation_obligatoire depuis",
        "parametre": "ne sait pas changer compte_notionnel.contribution_etat",
        "prospectif": "le pilier se sert avec la garantie",
        "pilier": "le pilier se sert avec la garantie",
        "transition": "laisse leur droit aux pensions en cours",
        "fonds": "ne va qu'avec leur transition",
        "neutralisation": "aucune liquidation ne sait « neutraliser {domaine: minima} »",
        "sans_compte": "ne calcule la proposition que sur le compte notionnel",
    }
    for nom, u in cas.items():
        with pytest.raises(ValueError, match=re.escape(messages[nom])):
            moteur.calcul_notionnel(u, parametres)
    with pytest.raises(ValueError, match="le droit réel se calcule par l'échéancier"):
        moteur.calcul_notionnel(tous["actuel"], parametres)


# -- la proposition prospective, une variante hors du paquet ----------------------------

#: L'intitulé que porte son résultat, comme ``tests/js/univers.test.js`` le lui
#: donne.
LIBELLE_PROSPECTIVE = "Comptes notionnels à compter de la bascule, 18 % et garantie vieillesse"


def _prospective() -> univers.Univers:
    return univers.charger(univers.VARIANTES)["notionnel_liberal_prospectif"]


def test_la_proposition_prospective_est_le_scenario_5_a_18_pour_cent(tous):
    """La variante de ``proposition/scripts/proposition_prospective.py`` : « elle est le
    scénario 5 à 18 % », le pilier capitalisé et la garantie vieillesse
    s'ajoutant « comme dans le scénario 6 » — la pile du scénario 5, puis les
    couches que le scénario 6 pose sur la part patronale, des couches qui
    existent, sous le contrat d'univers d'aujourd'hui (action 161) ; sauf la
    transition des pensions en cours, une réforme qui commence à la bascule
    leur laissant leur droit, et le fonds qui prend sur elles. Le moteur
    en tire le compte et les paramètres du scénario 6, la transition et la
    liquidation fictive du scénario 5. Elle est parmi les ``variantes/`` du
    dossier, et non ses ``univers/`` : elle n'est pas un scénario du site, et
    n'entre pas au paquet ; le pont passe son calcul au portage dans la
    demande, tel que ``tests/js/univers.test.js`` le résout."""
    assert univers.controler(univers.VARIANTES) == []
    prospective = _prospective()
    assert tous["notionnel_liberal"].couches[-2:] == (
        "transition_des_pensions_en_cours", "fonds_des_mauvaises_annees")
    assert prospective.couches == (*tous["notionnel_prospectif_employeur"].couches,
                                   *tous["notionnel_liberal"].couches[3:-2])
    assert "regime_unique" in prospective.couches
    assert prospective.numero == tous["notionnel_liberal"].numero
    assert prospective.id not in tous
    calcul = moteur.calcul_notionnel(prospective, Parametres())
    liberal = moteur.calcul_notionnel(tous["notionnel_liberal"], Parametres())
    assert (calcul.prospectif, calcul.capitalisation, calcul.garantie, calcul.age_legal,
            calcul.transition, calcul.fonds) == (True, True, True, True, False, False)
    assert calcul.modifications == liberal.modifications
    assert calcul.neutralisations == CONTRIBUTIF_SEUL
    assert moteur.calcul_notionnel(prospective, None).donnees() == {
        **moteur.calcul_notionnel(tous["notionnel_liberal"], None).donnees(),
        "univers": "notionnel_liberal_prospectif",
        "libelle": LIBELLE_PROSPECTIVE,
        "prospectif": True,
        "transition": False,
        "fonds": False,
        "neutralisations": sorted(CONTRIBUTIF_SEUL),
    }


def test_une_variante_tient_la_place_de_son_univers_le_temps_d_une_etude():
    """Une étude fait calculer une variante que le paquet ne porte pas : elle
    passe au pont son calcul tel que la fabrication le résout, sous la clé de
    l'univers qu'il remplace, et le portage le prend à sa place
    (``tests/js/univers.test.js``). Une variante qui ne remplace aucun univers
    notionnel arrête le portage."""
    from retraite_notionnelle import pont

    calcul = moteur.calcul_notionnel(_prospective(), None).donnees()
    for cle in ("notionnel_inconnu", "actuel"):
        with pytest.raises(RuntimeError,
                           match=f"ne remplacent aucun univers notionnel : {cle}"):
            pont.carrieres([], ["notionnel_liberal"], univers={cle: calcul})


# -- le portage -----------------------------------------------------------------------

def _node(script: str) -> object:
    """Ce que le portage rend, lu par ``node`` depuis la racine du dépôt."""
    import json
    import subprocess

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sortie = subprocess.run(["node", "--input-type=module", "-e", script], cwd=RACINE,
                            capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(sortie.stdout)


def test_le_paquet_porte_les_univers_resolus(tous):
    """Le site ne résout pas les couches : la fabrication l'a fait (§ 13.5).
    Le paquet porte chaque univers et ce que le moteur en tire, un paramètre
    qui se lit ailleurs restant un renvoi que le site lit sous ses réglages."""
    import json

    paquet = json.loads((RACINE / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    assert [u["id"] for u in paquet["univers"]] == list(tous)
    for porte in paquet["univers"]:
        u = tous[porte["id"]]
        assert (porte["numero"], porte["nom"], porte["couches"]) == (u.numero, u.nom,
                                                                     list(u.couches))
        attendu = None if u.est_le_droit_reel else moteur.calcul_notionnel(u, None).donnees()
        assert porte["calcul"] == attendu, u.id
    liberal = next(u for u in paquet["univers"] if u["id"] == "notionnel_liberal")
    assert liberal["calcul"]["modifications"]["taux_cotisation_uniforme"] == {
        "parametre": "taux_cotisation_liberal"}


def test_les_deux_moteurs_tirent_la_meme_chose_des_univers(calculs):
    """Le portage résout les renvois sous ses réglages comme le Python sous
    les siens, bâtit les mêmes scénarios et partage les mêmes comptes : deux
    univers qui changent les mêmes paramètres partagent leur compte, comme 2
    et 3, ou 4 et 5, et le pilier n'est construit que pour l'univers qui
    l'ajoute. Il
    rangeait aussi les mêmes univers parmi les prospectifs de la page Coût,
    jusqu'au 11 octobre 2026 : le coût n'est plus porté (action 150)."""
    from retraite_notionnelle.donnees.simulateur import SCENARIOS_NOTIONNELS

    lu = _node(
        'import { readFileSync } from "node:fs";'
        'import { Simulateur } from "./moteur/js/simulateur.js";'
        'const s = new Simulateur(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));'
        'const c = s.calculs;'
        "process.stdout.write(JSON.stringify({"
        "  scenarios: s.scenarios,"
        "  calculs: Object.fromEntries(Object.entries(c).map(([k, v]) => ["
        "    k, { ...v, neutralisations: [...v.neutralisations].sort() }])),"
        "  partages: ["
        "    s.scenarioDe(c.notionnel_retroactif).constructeur === s.constructeur,"
        "    s.scenarioDe(c.notionnel_prospectif).constructeur === s.constructeur,"
        "    s.scenarioDe(c.notionnel_retroactif_employeur).constructeur"
        "      === s.constructeurEmployeur,"
        "    s.scenarioDe(c.notionnel_prospectif_employeur).constructeur"
        "      === s.constructeurEmployeur,"
        "    ![s.constructeur, s.constructeurEmployeur].includes("
        "      s.scenarioLiberal.constructeur)],"
        "  capitalises: Object.keys(c).filter((k) => s.scenarioDe(c[k]).capitalisation !== null),"
        "}));")
    assert [tuple(s) for s in lu["scenarios"]] == list(SCENARIOS_NOTIONNELS)
    for cle, calcul in calculs.items():
        attendu = calcul.donnees()
        attendu["neutralisations"] = sorted(calcul.neutralisations)
        assert lu["calculs"][cle] == attendu, cle
    assert lu["partages"] == [True, True, True, True, True]
    assert lu["capitalises"] == ["notionnel_liberal"]
