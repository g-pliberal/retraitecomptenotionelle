"""La chronologie datée et le réseau de personnes : ``chronologie.py``.

``docs/architecture.md``, § 5 et contrat C.1. Ce que la personne déclare
devient des faits datés ; les présomptions posent ce qu'elle ne dit pas, en
leur nom (§ 5.6) ; la carrière du moteur en est la vue. Ce test tient les
trois temps, et le contrat sur des chronologies de chaque sorte de saisie.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle import chronologie
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee, Metier
from retraite_notionnelle.noyau import vocabulaire

import facade
from facade import Carriere, Simulateur, compter

PARCOURS = dict(
    annee_naissance=1965, sexe="F", mois_naissance=3, age_liquidation=64.25,
    metiers=[Metier("salarie_prive", 22.5, 0.9),
             Metier("fonctionnaire_etat", 30.0, 1.1),
             Metier("profession_liberale", 40.0, 0.3, cumul=True, age_fin=45.0)],
    interruptions={1996: "chomage_indemnise", 1992: "maternite"},
    nombre_enfants=2, part_primes=0.2,
)


def _complete(**modifications) -> dict:
    return chronologie.completer(chronologie.du_parcours(**{**PARCOURS, **modifications}))


def _presume(nom: str):
    """La valeur d'une présomption, lue au vocabulaire : un test du mécanisme
    ne l'écrit pas en dur, et passe quelle qu'elle soit (feuille de route,
    action 135, levier 2 ; ``PRESOMPTIONS_DECALEES``, ``tests/conftest.py``)."""
    return chronologie.valeur(nom)


def _au_jour_presume(annee: int, mois: int) -> str:
    """La date que la présomption du jour de naissance pose dans un mois."""
    return f"{annee}-{mois:02d}-{_presume('jour_de_naissance'):02d}"


def _enfant_presume() -> str:
    """La naissance présumée d'un enfant de l'assurée de ``PARCOURS``."""
    return _au_jour_presume(PARCOURS["annee_naissance"] + _presume("naissance_des_enfants"),
                            PARCOURS["mois_naissance"])


def test_un_parcours_devient_des_faits_dates():
    """Un fait par métier, daté au mois et borné [début, fin) ; les métiers
    principaux bout à bout jusqu'au départ, l'activité cumulée à côté ; une
    année d'interruption par motif ; le départ et la naissance déclarés. Née
    le 15 mars 1965 — le jour déclaré, puisque les dates en dépendent ; celui
    que la présomption pose a son test —, l'assurée commence ses métiers dans
    le mois de ses âges, et part au premier mois où elle a 64 ans et 3 mois
    révolus : juillet 2029."""
    brute = chronologie.du_parcours(**PARCOURS, jour_naissance=15)
    faits = {f["id"]: f for f in brute["faits"]}
    assert faits["naissance_assure"]["debut"] == "1965-03-15"
    assert faits["naissance_assure"]["attributs"] == {"sexe": "F", "precision": "jour"}
    assert (faits["emploi_1"]["debut"], faits["emploi_1"]["fin"]) == ("1987-09-01", "1995-03-01")
    assert (faits["emploi_2"]["debut"], faits["emploi_2"]["fin"]) == ("1995-03-01", "2029-07-01")
    assert (faits["cumul_1"]["debut"], faits["cumul_1"]["fin"]) == ("2005-03-01", "2010-03-01")
    assert faits["cumul_1"]["attributs"]["cumul"] is True
    assert [f["id"] for f in brute["faits"] if f["sorte"] == "periode_d_interruption"] == [
        "interruption_1992", "interruption_1996"]
    assert faits["depart_assure"]["debut"] == "2029-07-01"
    assert faits["depart_assure"]["attributs"]["age"] == 64.25
    assert all(f["origine"] == "declare" for f in brute["faits"])


def test_les_enfants_sont_des_personnes_liees():
    """Chaque enfant déclaré est une personne du réseau, reliée à l'assurée
    par une filiation ; sa date, inconnue, attend la présomption."""
    brute = chronologie.du_parcours(**PARCOURS)
    assert chronologie.enfants(brute, "assure") == ["enfant_1", "enfant_2"]
    filiation = brute["liens"][0]
    assert filiation["roles"] == {"assure": "mere", "enfant_1": "enfant"}
    assert filiation["debut"] is None
    assert chronologie.naissance(brute, "enfant_1") is None


def test_la_presomption_pose_la_naissance_des_enfants_en_son_nom():
    """À l'âge de l'assurée que dit le vocabulaire, chaque enfant dont la date
    n'est pas déclarée ; la filiation commence là. Le fait présumé nomme sa
    présomption, et la chronologie la liste. L'assurée, dont le jour est
    présumé, a ses enfants ce jour-là."""
    complete = _complete()
    for enfant in ("enfant_1", "enfant_2"):
        ne = chronologie.naissance(complete, enfant)
        assert ne["debut"] == _enfant_presume()
        assert (ne["origine"], ne["presomption"], ne["fiabilite"]) == (
            "presume", "naissance_des_enfants", "estimee")
    assert all(l["debut"] == _enfant_presume() for l in complete["liens"])
    assert chronologie.presomptions_employees(complete) == [
        "jour_de_naissance", "naissance_des_enfants"]
    assert chronologie.presomptions_employees(_complete(nombre_enfants=0)) == [
        "jour_de_naissance"]
    assert chronologie.presomptions_employees(
        _complete(nombre_enfants=0, jour_naissance=15)) == []


def test_un_fait_declare_n_est_jamais_remplace():
    """Une naissance déclarée reste la sienne ; compléter deux fois ne
    change rien."""
    brute = chronologie.du_parcours(**PARCOURS)
    brute["faits"].append(chronologie.fait("naissance_enfant_1", "enfant_1", "naissance",
                                           "1993-07-14"))
    complete = chronologie.completer(brute)
    assert chronologie.naissance(complete, "enfant_1")["origine"] == "declare"
    assert complete["liens"][0]["debut"] == "1993-07-14"
    assert chronologie.naissance(complete, "enfant_2")["origine"] == "presume"
    assert chronologie.completer(complete) == complete


def test_completer_ne_touche_pas_a_la_chronologie_declaree():
    brute = chronologie.du_parcours(**PARCOURS)
    avant = repr(brute)
    chronologie.completer(brute)
    assert repr(brute) == avant


@pytest.mark.parametrize("saisie", ["parcours", "releve", "resume"])
def test_chaque_saisie_donne_une_chronologie_qui_suit_le_contrat(saisie):
    """Complétée, une chronologie n'a ni erreur ni manque au contrat C.1, et
    tient ses liens : une naissance par personne liée, une filiation qui
    commence à la naissance de l'enfant."""
    if saisie == "parcours":
        brute = chronologie.du_parcours(**PARCOURS)
    elif saisie == "releve":
        brute = chronologie.du_releve(
            1962, "H", [LigneRelevee(1984, "salarie_prive", 9000.0, 4),
                        LigneRelevee(1985, "salarie_prive", 3000.0, None, "chomage_indemnise"),
                        LigneRelevee(1985, "artisan", 2000.0)],
            age_liquidation=63.0, nombre_enfants=1)
    else:
        brute = chronologie.du_resume(1970, "F", 6, None, 3)
    assert chronologie.controler(chronologie.completer(brute)) == []


def test_le_conjoint_et_le_deces_suivent_le_contrat():
    """Le conjoint est une personne, née, que le mariage relie à l'assuré ; le
    décès de l'assuré clôt ce mariage. Sans date déclarée, le mariage est
    présumé à l'âge de l'assuré que dit le vocabulaire, au nom de sa
    présomption — au jour de son anniversaire, le jour présumé faute de jour
    dit."""
    brute = chronologie.du_resume(
        1960, "H", 5, 64.0, 0, conjoint={"naissance": "1962-03", "sexe": "F",
                                         "mariage": None, "ressources": 9000.0},
        deces="2031-10")
    complete = chronologie.completer(brute)
    assert chronologie.controler(complete) == []
    union = chronologie.union(complete, chronologie.ASSURE)
    assert (union["forme"], union["debut"], union["fin"]) == (
        "mariage", _au_jour_presume(1960 + _presume("mariage_des_conjoints"), 5),
        {"date": "2031-10-01", "cause": "deces"})
    assert union["presomption"] == "mariage_des_conjoints"
    assert chronologie.conjoint(complete, chronologie.ASSURE) == chronologie.CONJOINT
    assert chronologie.deces(complete, chronologie.ASSURE)["debut"] == "2031-10-01"
    assert chronologie.ressources(complete, chronologie.CONJOINT) == 9000.0
    assert chronologie.presomptions_employees(complete) == [
        "jour_de_naissance", "mariage_des_conjoints"]


def test_le_menage_du_survivant_est_un_fait_de_ses_ressources():
    """Ce que le plafond de la réversion lit du survivant : la part de ses
    ressources que lui rapporte son activité, et le ménage où il vit après le
    décès — la forme de son union, une du vocabulaire, et ce que son nouveau
    conjoint y apporte, quand il le dit. Ce sont des faits de ses ressources, à
    la date du décès comme elles ; ni l'un ni l'autre ne se présume."""
    from retraite_notionnelle.noyau import vocabulaire

    assert set(chronologie.FORMES_D_UNION) == vocabulaire.liste("formes_d_union")
    conjoint = {"naissance": "1962-03", "sexe": "F", "mariage": None,
                "ressources": 15000.0, "revenus_d_activite": 10000.0,
                "nouvelle_union": "pacs", "ressources_du_nouveau_conjoint": 12000.0}
    complete = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, conjoint=conjoint, deces="2031-10"))
    assert chronologie.controler(complete) == []
    assert (chronologie.ressources(complete, chronologie.CONJOINT),
            chronologie.revenus_d_activite(complete, chronologie.CONJOINT),
            chronologie.menage(complete, chronologie.CONJOINT)) == (
        15000.0, 10000.0, ("pacs", 12000.0))
    seul = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, conjoint={**conjoint, "nouvelle_union": None,
                                         "ressources_du_nouveau_conjoint": None}))
    assert chronologie.menage(seul, chronologie.CONJOINT) is None
    sans_apport = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, conjoint={**conjoint, "ressources_du_nouveau_conjoint": None}))
    assert chronologie.menage(sans_apport, chronologie.CONJOINT) == ("pacs", None)
    with pytest.raises(ValueError, match="mariage, pacs ou concubinage"):
        chronologie.du_resume(1960, "H", 5, 64.0, 0,
                              conjoint={**conjoint, "nouvelle_union": "veuvage"})


def test_le_menage_qui_se_defait_et_l_activite_qui_cesse_finissent_leurs_faits():
    """Le ménage du survivant se défait — « décès du conjoint, du concubin, du
    partenaire pacsé », « divorce », « résiliation d'un Pacs », « fin du
    concubinage » (lettre de la Cnav du 18 avril 2007) —, et son activité
    cesse (circulaire Cnav n° 2010/58, § 21) : deux dates qui finissent les
    faits de ses ressources, [début, fin) comme toute période. Ni l'une ni
    l'autre ne se présume ; chacune suit le début du fait qu'elle finit."""
    conjoint = {"naissance": "1962-03", "sexe": "F", "mariage": None,
                "ressources": 15000.0, "revenus_d_activite": 10000.0,
                "fin_d_activite": "2033-02-15", "nouvelle_union": "pacs",
                "ressources_du_nouveau_conjoint": 12000.0,
                "nouvelle_union_depuis": "2032-06", "nouvelle_union_fin": "2034-11"}
    complete = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, conjoint=conjoint, deces="2031-10"))
    assert chronologie.controler(complete) == []
    survivant = chronologie.CONJOINT
    assert (chronologie.revenus_d_activite(complete, survivant),
            chronologie.fin_d_activite(complete, survivant),
            chronologie.menage(complete, survivant),
            chronologie.debut_du_menage(complete, survivant),
            chronologie.fin_du_menage(complete, survivant)) == (
        10000.0, "2033-02-15", ("pacs", 12000.0), "2032-06-01", "2034-11-01")
    sans_fin = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, deces="2031-10",
        conjoint={**conjoint, "fin_d_activite": None, "nouvelle_union_fin": None}))
    assert (chronologie.fin_d_activite(sans_fin, survivant),
            chronologie.fin_du_menage(sans_fin, survivant)) == (None, None)
    with pytest.raises(ValueError, match="une nouvelle union qui finit le 2032-06-01, "
                                         "avant de commencer"):
        chronologie.du_resume(1960, "H", 5, 64.0, 0, deces="2031-10",
                              conjoint={**conjoint, "nouvelle_union_fin": "2032-06"})
    with pytest.raises(ValueError, match="une nouvelle union qui finit le 2031-10-01, "
                                         "avant de commencer"):
        chronologie.du_resume(1960, "H", 5, 64.0, 0, deces="2031-10",
                              conjoint={**conjoint, "nouvelle_union_depuis": None,
                                        "nouvelle_union_fin": "2031-10"})
    with pytest.raises(ValueError, match="une activité du conjoint qui cesse le "
                                         "2031-10-01, avant le décès"):
        chronologie.du_resume(1960, "H", 5, 64.0, 0, deces="2031-10",
                              conjoint={**conjoint, "fin_d_activite": "2031-10"})


def test_les_ressources_qui_varient_sont_des_evenements_dates():
    """Les ressources du survivant qui varient autrement que par la fin de son
    activité ou de son ménage — « la variation des revenus professionnels du
    conjoint survivant (ou du ménage) » (circulaire Cnav n° 2006-6, § 12) : un
    salaire qui change, une activité reprise, les ressources du nouveau
    conjoint qui changent. Chacune est un événement de ses ressources, daté,
    sans fin : à partir de ce jour, ses revenus d'activité, ou ce que son
    nouveau conjoint apporte au ménage, sont du montant qu'il dit. Les faits
    déclarés au décès et à l'union n'en changent pas. Aucune ne se présume ;
    chacune suit le début de ce qu'elle fait varier, deux ne tombent pas le
    même jour, et celles du ménage tombent dans l'union."""
    conjoint = {"naissance": "1962-03", "sexe": "F", "mariage": None,
                "ressources": 15000.0, "revenus_d_activite": 10000.0,
                "fin_d_activite": "2033-02-15",
                "variations_d_activite": [["2034-01", 8000.0], ["2032-06", 12000.0]],
                "nouvelle_union": "pacs", "ressources_du_nouveau_conjoint": 12000.0,
                "nouvelle_union_depuis": "2032-06", "nouvelle_union_fin": "2035-11",
                "variations_du_nouveau_conjoint": [["2033-09", 15000.0]]}
    complete = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, conjoint=conjoint, deces="2031-10"))
    assert chronologie.controler(complete) == []
    survivant = chronologie.CONJOINT
    assert (chronologie.revenus_d_activite(complete, survivant),
            chronologie.fin_d_activite(complete, survivant),
            chronologie.variations_d_activite(complete, survivant),
            chronologie.menage(complete, survivant),
            chronologie.debut_du_menage(complete, survivant),
            chronologie.fin_du_menage(complete, survivant),
            chronologie.variations_du_menage(complete, survivant)) == (
        10000.0, "2033-02-15", [("2032-06-01", 12000.0), ("2034-01-01", 8000.0)],
        ("pacs", 12000.0), "2032-06-01", "2035-11-01", [("2033-09-01", 15000.0)])
    evenements = [(f["id"], f["debut"], f.get("fin"), f["attributs"])
                  for f in complete["faits"] if f["attributs"].get("variation")]
    assert evenements == [
        ("variation_d_activite_conjoint_1", "2032-06-01", None,
         {"periode": "annuelle", "nature": "revenus_d_activite", "variation": True}),
        ("variation_d_activite_conjoint_2", "2034-01-01", None,
         {"periode": "annuelle", "nature": "revenus_d_activite", "variation": True}),
        ("variation_du_menage_conjoint_1", "2033-09-01", None,
         {"periode": "annuelle", "nature": "menage", "variation": True})]
    sans = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, deces="2031-10", conjoint={
            **conjoint, "variations_d_activite": None, "variations_du_nouveau_conjoint": []}))
    assert (chronologie.variations_d_activite(sans, survivant),
            chronologie.variations_du_menage(sans, survivant)) == ([], [])
    # Sans activité au décès, celle qu'il commence ensuite.
    reprise = chronologie.completer(chronologie.du_resume(
        1960, "H", 5, 64.0, 0, deces="2031-10", conjoint={
            "naissance": "1962-03", "sexe": "F", "mariage": None, "ressources": None,
            "variations_d_activite": [["2033-04", 18000.0]]}))
    assert (chronologie.revenus_d_activite(reprise, survivant),
            chronologie.variations_d_activite(reprise, survivant)) == (
        None, [("2033-04-01", 18000.0)])
    for modification, message in [
            ({"variations_d_activite": [["2031-10", 5000.0]]},
             "une variation de ses revenus d'activité le 2031-10-01, avant le décès"),
            ({"variations_d_activite": [["2033-02-15", 5000.0]]},
             "deux changements de ses revenus d'activité le 2033-02-15"),
            ({"variations_d_activite": [["2034", 5000.0], ["2034-01", 6000.0]]},
             "deux changements de ses revenus d'activité le 2034-01-01"),
            ({"variations_d_activite": [["2034", -1.0]]},
             "une variation de ses revenus d'activité : un montant positif ou nul"),
            ({"nouvelle_union": None, "nouvelle_union_depuis": None,
              "nouvelle_union_fin": None, "ressources_du_nouveau_conjoint": None},
             "une variation des ressources du nouveau conjoint suppose sa nouvelle union"),
            ({"variations_du_nouveau_conjoint": [["2032-06", 5000.0]]},
             "une variation des ressources du nouveau conjoint le 2032-06-01, avant le "
             "début de leur union"),
            ({"variations_du_nouveau_conjoint": [["2035-11", 5000.0]]},
             "une variation des ressources du nouveau conjoint le 2035-11-01, après la "
             "fin de leur union"),
            ({"variations_du_nouveau_conjoint": [["2033-09", 5000.0], ["2033-09", 6000.0]]},
             "deux variations des ressources du nouveau conjoint le 2033-09-01"),
            ({"variations_du_nouveau_conjoint": [["2033-09", -1.0]]},
             "une variation des ressources du nouveau conjoint : un montant positif ou nul")]:
        with pytest.raises(ValueError, match=message):
            chronologie.du_resume(1960, "H", 5, 64.0, 0, deces="2031-10",
                                  conjoint={**conjoint, **modification})


def test_la_reversion_agricole_est_un_acte_de_la_caisse():
    """La réversion que le régime des non-salariés agricoles sert à l'assuré,
    veuf ou veuve d'un de ses assurés (L. 732-41 à L. 732-46) : un acte de sa
    caisse, daté du mois où elle commence, son montant mensuel en euros de ce
    mois, nul quand les ressources l'absorbent. Elle ne se présume pas, et
    n'est pas une pension étrangère."""
    complete = chronologie.completer(chronologie.du_resume(
        1952, "F", 1, 64.0, 0, reversion_agricole={"debut": "2010-03", "mensuel": 150.0}))
    assert chronologie.controler(complete) == []
    acte = chronologie.reversion_agricole(complete, chronologie.ASSURE)
    assert (acte["sorte"], acte["debut"], acte["attributs"]["acte"], acte["montant"]) == (
        "acte_de_la_caisse", "2010-03-01", "reversion", {"mensuel": 150.0, "monnaie": "EUR"})
    assert chronologie.pensions_etrangeres(complete, chronologie.ASSURE) == []
    sans = chronologie.completer(chronologie.du_resume(1952, "F", 1, 64.0, 0))
    assert chronologie.reversion_agricole(sans, chronologie.ASSURE) is None
    nulle = chronologie.du_resume(1952, "F", 1, 64.0, 0,
                                  reversion_agricole={"debut": "2030", "mensuel": 0.0})
    assert chronologie.reversion_agricole(nulle, chronologie.ASSURE)["montant"]["mensuel"] == 0
    with pytest.raises(ValueError, match="le montant d'une réversion : positif ou nul"):
        chronologie.du_resume(1952, "F", 1, 64.0, 0,
                              reversion_agricole={"debut": "2010-03", "mensuel": -1.0})
    with pytest.raises(ValueError, match="une réversion commence après la naissance"):
        chronologie.du_resume(1952, "F", 1, 64.0, 0,
                              reversion_agricole={"debut": "1950", "mensuel": 10.0})


def test_le_releve_garde_ses_lignes_et_leur_ordre():
    """Une ligne, un fait d'une année civile ; une interruption garde son
    statut, son revenu de référence et son motif ; les trimestres portés
    font foi, et leur absence se dit."""
    brute = chronologie.du_releve(
        1962, "H", [LigneRelevee(1984, "salarie_prive", 9000.0, 4),
                    LigneRelevee(1985, "salarie_prive", 3000.0, None, "chomage_indemnise")],
        age_liquidation=63.0)
    lignes = chronologie.periodes(brute, "assure")
    assert [(l["sorte"], l["debut"], l["fin"]) for l in lignes] == [
        ("periode_d_activite", "1984-01-01", "1985-01-01"),
        ("periode_d_interruption", "1985-01-01", "1986-01-01")]
    assert lignes[0]["attributs"]["trimestres"] == 4
    assert lignes[1]["attributs"] == {"affiliation": "salarie_prive", "revenu": 3000.0,
                                      "trimestres": None, "part_primes": 0.0,
                                      "motif": "chomage_indemnise"}


def test_les_controles_du_parcours_passent_a_la_chronologie():
    """Les métiers se suivent, le premier n'est pas cumulé, rien ne dépasse
    le départ : les mêmes refus, avec les mêmes mots."""
    with pytest.raises(ValueError, match="au moins un métier"):
        chronologie.du_parcours(**{**PARCOURS, "metiers": []})
    with pytest.raises(ValueError, match="ne peut pas commencer par elle"):
        chronologie.du_parcours(**{**PARCOURS, "metiers": [Metier("artisan", 20, cumul=True)]})
    with pytest.raises(ValueError, match="doivent se suivre"):
        chronologie.du_parcours(**{**PARCOURS, "metiers": [Metier("artisan", 30),
                                                           Metier("salarie_prive", 25)]})
    with pytest.raises(ValueError, match="au plus tard à la liquidation"):
        chronologie.du_parcours(**{**PARCOURS, "metiers": [
            Metier("salarie_prive", 22), Metier("artisan", 40, cumul=True, age_fin=70)]})


def test_le_controle_trouve_ce_qui_ne_tient_pas():
    complete = _complete()
    complete["faits"].append(dict(complete["faits"][0]))
    complete["liens"][0]["debut"] = "2001-01-01"
    complete["liens"].append(chronologie.lien("filiation_x", "assure", "inconnu", "filiation",
                                              {"assure": "mere", "inconnu": "enfant"},
                                              "2001-01-01"))
    erreurs = chronologie.controler(complete)
    assert any("deux faits portent l'identifiant naissance_assure" in e for e in erreurs), erreurs
    assert any("filiation_enfant_1 : la filiation commence" in e for e in erreurs), erreurs
    assert any("inconnu n'a pas de naissance" in e for e in erreurs), erreurs


# -- la carrière, vue de la chronologie ------------------------------------------

@pytest.fixture(scope="module")
def macro():
    """Les séries d'un simulateur de la façade : le portage bâtit la carrière
    sur les siennes."""
    return Simulateur().macro


def test_la_carriere_porte_la_chronologie_dont_elle_est_la_vue(macro):
    """Le parcours passe par la chronologie : la carrière la garde, complétée,
    et en tire sa naissance, son départ et ses enfants."""
    carriere = Carriere.depuis_parcours(macro=macro, **PARCOURS)
    assert carriere.chronologie == _complete()
    assert (carriere.annee_naissance, carriere.mois_naissance, carriere.sexe) == (1965, 3, "F")
    assert (carriere.age_liquidation, carriere.nombre_enfants) == (64.25, 2)
    assert facade.fait(carriere, "naissances_des_enfants") == (("enfant_1", _enfant_presume()),
                                               ("enfant_2", _enfant_presume()))
    assert facade.date_entree(carriere, "fonctionnaire_etat").mois == 3


def test_les_periodes_assimilees_ont_leur_motif_et_la_carriere_ne_les_lit_pas(macro):
    """Le sixième domaine, étape 2 (action 130) : une période assimilée est un
    fait de la chronologie, avec son motif, un des quatre du vocabulaire, et
    le dispositif d'un stage d'insertion ; l'apprentissage est un attribut de
    l'emploi. Aucune étape ne les lit encore : la carrière reste celle
    d'aujourd'hui, et la présomption ``pas_de_periode_assimilee`` le dit."""
    assert set(chronologie.MOTIFS_D_ASSIMILATION) == vocabulaire.liste("motifs_d_assimilation")
    assert set(chronologie.DISPOSITIFS_D_INSERTION) == vocabulaire.liste("dispositifs_d_insertion")
    assert chronologie.valeur("pas_de_periode_assimilee") == "aucune"

    sans = _complete()
    avec = chronologie.completer(chronologie.avec_periodes_assimilees(
        chronologie.du_parcours(**{**PARCOURS, "metiers": [
            Metier("salarie_prive", 22.5, 0.9, apprentissage=True), *PARCOURS["metiers"][1:]]}),
        [{"motif": "stage_d_insertion", "dispositif": "tuc", "debut": "1987-10", "fin": "1988-06"},
         {"motif": "sportif_de_haut_niveau", "debut": "1990-09-01", "fin": "1992-09-01"}]))
    assert chronologie.controler(avec) == []
    assert [f["attributs"]["motif"] for f in chronologie.periodes_assimilees(avec, "assure")] == [
        "stage_d_insertion", "sportif_de_haut_niveau"]
    assert chronologie.faits_de(avec, "assure", "periode_d_activite")[0]["attributs"]["apprentissage"]
    assert chronologie.periodes(avec, "assure") == [
        {**f, "attributs": {**f["attributs"], "apprentissage": True}} if f["id"] == "emploi_1" else f
        for f in chronologie.periodes(sans, "assure")]
    assert (Carriere.depuis_chronologie(avec, macro).lignes
            == Carriere.depuis_chronologie(sans, macro).lignes)

    fautive = {**avec, "faits": [
        {**f, "attributs": {"motif": "stage_d_insertion"}} if f["id"] == "assimilee_1"
        else {**f, "sorte": "periode_d_interruption"} if f["id"] == "emploi_1" else f
        for f in avec["faits"]]}
    erreurs = chronologie.controler(fautive)
    assert any("assimilee_1" in e and "dispositif" in e for e in erreurs), erreurs
    assert any("emploi_1" in e and "l'apprentissage est un emploi" in e for e in erreurs), erreurs


#: Une mère de trois enfants, dont les deux premiers ont leur naissance dite.
TROIS_ENFANTS = {**PARCOURS, "nombre_enfants": 3, "naissances_enfants": ["1990-03", "1993"]}


def test_les_etudes_l_apprentissage_et_l_infirmite_d_un_enfant_sont_ses_faits(macro):
    """Ce qui prolonge jusqu'à vingt ans la charge d'un enfant (R. 313-12,
    R. 161-4 ; action 138, étape 4), que la saisie déclare jusqu'à sa fin :
    ses études, une période d'études ; son contrat d'apprentissage, un emploi
    qui le porte ; son infirmité, une décision médicale, sans fin. Chacun
    court depuis la naissance de l'enfant, qui doit être dite : à charge
    jusqu'à l'âge limite quoi qu'il fasse, il ne doit à son motif que ce qui
    suit. :func:`chronologie.prolongations_de_la_charge` les relit, et la
    carrière de l'assuré n'en change pas."""
    assert chronologie.MOTIFS_DE_PROLONGATION == ("etudes", "apprentissage", "infirmite")
    declarees = [{"enfant": 1, "motif": "etudes", "fin": "2009-07"},
                 {"enfant": 2, "motif": "apprentissage", "fin": "2012-09-01"},
                 {"enfant": 2, "motif": "infirmite"},
                 {"enfant": 1, "motif": "etudes", "fin": None}]
    construite = chronologie.du_parcours(**TROIS_ENFANTS)
    avec = chronologie.completer(chronologie.avec_prolongations_de_la_charge(construite, declarees))
    assert chronologie.controler(avec) == []
    assert [(f["id"], f["personne"], f["sorte"], f["debut"], f["fin"], f["attributs"], f["origine"])
            for f in avec["faits"] if f["id"].startswith("prolongation_")] == [
        ("prolongation_1", "enfant_1", "periode_d_etudes", "1990-03-01", "2009-07-01", {},
         "declare"),
        ("prolongation_2", "enfant_2", "periode_d_activite", "1993-01-01", "2012-09-01",
         {"apprentissage": True}, "declare"),
        ("prolongation_3", "enfant_2", "decision_medicale", "1993-01-01", None,
         {"decision": "infirmite"}, "declare"),
        ("prolongation_4", "enfant_1", "periode_d_etudes", "1990-03-01", None, {}, "declare")]
    assert [chronologie.prolongations_de_la_charge(avec, enfant)
            for enfant in ("enfant_1", "enfant_2", "enfant_3")] == [
        [("1990-03-01", "2009-07-01"), ("1990-03-01", None)],
        [("1993-01-01", "2012-09-01"), ("1993-01-01", None)], []]
    sans = chronologie.completer(construite)
    assert chronologie.avec_prolongations_de_la_charge(construite, []) == construite
    assert (Carriere.depuis_chronologie(avec, macro).lignes
            == Carriere.depuis_chronologie(sans, macro).lignes)

    # Les constructeurs de la carrière les reçoivent, d'un parcours ou d'un relevé.
    parcours = Carriere.depuis_parcours(macro=macro, **TROIS_ENFANTS,
                                        prolongations_de_la_charge=declarees)
    assert parcours.chronologie == avec
    releve = Carriere.depuis_releve(
        annee_naissance=1965, sexe="F", age_liquidation=64.0, macro=macro,
        releve=[LigneRelevee(annee=1987, affiliation="salarie_prive", revenu=20000.0)],
        nombre_enfants=1, naissances_enfants=["1990-03"],
        prolongations_de_la_charge=declarees[:1])
    assert chronologie.prolongations_de_la_charge(releve.chronologie, "enfant_1") == [
        ("1990-03-01", "2009-07-01")]


@pytest.mark.parametrize("declaree, message", [
    ({"enfant": 1, "motif": "chomage"},
     "une prolongation de la charge pour motif « chomage » : etudes, apprentissage, infirmite"),
    ({"enfant": 3, "motif": "etudes"},
     "une prolongation de la charge de enfant_3, qui n'a pas de naissance dite"),
    ({"enfant": 4, "motif": "infirmite"},
     "une prolongation de la charge de enfant_4, qui n'a pas de naissance dite"),
    ({"enfant": 1, "motif": "etudes", "fin": "1990-03"},
     "des études de enfant_1 qui finissent le 1990-03-01, avant sa naissance"),
    ({"enfant": 2, "motif": "apprentissage", "fin": "1992"},
     "un apprentissage de enfant_2 qui finit le 1992-01-01, avant sa naissance"),
    ({"enfant": 2, "motif": "infirmite", "fin": "2010"},
     "l'infirmité de enfant_2 ne finit pas"),
    ({"enfant": 1, "motif": "etudes", "fin": "2009-13"},
     "la fin des études de enfant_1 impossible"),
])
def test_une_prolongation_de_la_charge_mal_declaree_est_refusee(declaree, message):
    with pytest.raises(ValueError, match=message):
        chronologie.avec_prolongations_de_la_charge(chronologie.du_parcours(**TROIS_ENFANTS),
                                                    [declaree])


def test_l_enfant_invalide_a_80_pour_cent_est_un_fait_de_l_enfant(macro):
    """L'enfant « âgé de plus d'un an et atteint d'une invalidité égale ou
    supérieure à 80 % » (L. 24, I, 3°, du code des pensions) ouvre la pension
    de son parent fonctionnaire à tout âge : la saisie dit son rang et depuis
    quand, ou rien s'il l'est depuis sa naissance ; la chronologie en fait une
    décision médicale de l'enfant, `invalidite_80`, sans fin, que
    :func:`chronologie.invalidite_de_l_enfant` relit. La carrière en tire le
    premier mois où l'un des enfants remplit les deux conditions
    (``enfant_invalide``) : le mois qui suit son premier anniversaire, à
    « plus d'un an », ou celui où son invalidité est reconnue."""
    declarees = [{"enfant": 2, "depuis": "1996-05"}, {"enfant": 1, "depuis": None}]
    construite = chronologie.du_parcours(**TROIS_ENFANTS)
    avec = chronologie.completer(chronologie.avec_enfants_invalides(construite, declarees))
    assert chronologie.controler(avec) == []
    assert [(f["id"], f["personne"], f["sorte"], f["debut"], f["fin"], f["attributs"],
             f["origine"]) for f in avec["faits"] if f["id"].startswith("invalidite_")] == [
        ("invalidite_1", "enfant_2", "decision_medicale", "1996-05-01", None,
         {"decision": "invalidite_80"}, "declare"),
        ("invalidite_2", "enfant_1", "decision_medicale", "1990-03-01", None,
         {"decision": "invalidite_80"}, "declare")]
    assert [chronologie.invalidite_de_l_enfant(avec, enfant)
            for enfant in ("enfant_1", "enfant_2", "enfant_3")] == [
        "1990-03-01", "1996-05-01", None]
    assert chronologie.avec_enfants_invalides(construite, []) == construite
    sans = chronologie.completer(construite)
    assert (Carriere.depuis_chronologie(avec, macro).lignes
            == Carriere.depuis_chronologie(sans, macro).lignes)

    # Les constructeurs de la carrière les reçoivent, d'un parcours ou d'un
    # relevé ; l'aîné, né en mars 1990, invalide depuis sa naissance, a plus
    # d'un an le 1er avril 1991.
    parcours = Carriere.depuis_parcours(macro=macro, **TROIS_ENFANTS,
                                        enfants_invalides=declarees)
    assert parcours.chronologie == avec
    from retraite_notionnelle.calendrier import DateMois
    assert facade.fait(parcours, "enfant_invalide") == DateMois(1991, 4)
    seul_le_cadet = Carriere.depuis_parcours(macro=macro, **TROIS_ENFANTS,
                                             enfants_invalides=declarees[:1])
    assert facade.fait(seul_le_cadet, "enfant_invalide") == DateMois(1996, 5)
    assert facade.fait(Carriere.depuis_parcours(macro=macro, **TROIS_ENFANTS),
                       "enfant_invalide") is None
    releve = Carriere.depuis_releve(
        annee_naissance=1965, sexe="F", age_liquidation=64.0, macro=macro,
        releve=[LigneRelevee(annee=1987, affiliation="salarie_prive", revenu=20000.0)],
        nombre_enfants=1, naissances_enfants=["1990-03"],
        enfants_invalides=[{"enfant": 1, "depuis": "2001"}])
    assert facade.fait(releve, "enfant_invalide") == DateMois(2001, 1)


def test_le_mois_d_entree_dit_d_un_releve_date_l_annee_d_emploi(macro):
    """Le relevé ne donne que l'année d'une entrée ; le mois que l'assuré dit
    va à l'année d'emploi qu'il désigne, et date l'entrée de la carrière. Les
    deux jumeaux font la même chronologie ; sans mois, elle ne change pas."""
    from retraite_notionnelle.calendrier import DateMois
    options = {"annee_naissance": 1990, "sexe": "H", "age_liquidation": 64.0, "releve": [
        LigneRelevee(annee=2022, affiliation="salarie_prive_non_cadre", revenu=30000.0),
        LigneRelevee(annee=2023, affiliation="agent_ratp", revenu=30000.0),
        LigneRelevee(annee=2024, affiliation="agent_ratp", revenu=30000.0)]}
    construite = chronologie.du_releve(**options)
    assert chronologie.avec_mois_d_entree(construite, {}) == construite
    avec = chronologie.completer(
        chronologie.avec_mois_d_entree(construite, {"agent_ratp": "2023-03"}))
    assert [f["attributs"].get("mois_entree") for f in avec["faits"]
            if f["sorte"] == "periode_d_activite"] == [None, 3, None]
    carriere = Carriere.depuis_releve(macro=macro, **options, entrees={"agent_ratp": "2023-03"})
    assert carriere.chronologie == avec
    assert carriere.dates_entree == {"agent_ratp": DateMois(2023, 3)}
    assert Carriere.depuis_releve(macro=macro, **options).dates_entree == {}
    with pytest.raises(ValueError, match="aucun emploi cette année-là"):
        chronologie.avec_mois_d_entree(construite, {"agent_ratp": "2021-03"})


@pytest.mark.parametrize("declaree, message", [
    ({"enfant": 3, "depuis": None}, "l'invalidité de enfant_3, qui n'a pas de naissance dite"),
    ({"enfant": 1, "depuis": "1989-12"},
     "l'invalidité de enfant_1 reconnue le 1989-12-01, avant sa naissance"),
    ({"enfant": 1, "depuis": "1999-13"}, "l'invalidité de enfant_1 impossible"),
])
def test_un_enfant_invalide_mal_declare_est_refuse(declaree, message):
    with pytest.raises(ValueError, match=message):
        chronologie.avec_enfants_invalides(chronologie.du_parcours(**TROIS_ENFANTS),
                                           [declaree])


def test_une_carriere_construite_ligne_a_ligne_recoit_sa_chronologie():
    """Sans périodes : sa naissance, ses enfants et son départ, et les
    présomptions qui les complètent."""
    carriere = Carriere(annee_naissance=1980, sexe="F", nombre_enfants=3, age_liquidation=64.0)
    assert chronologie.enfants(carriere.chronologie, "assure") == ["enfant_1", "enfant_2", "enfant_3"]
    assert {naissance for _, naissance in facade.fait(carriere, "naissances_des_enfants")} == {
        _au_jour_presume(1980 + _presume("naissance_des_enfants"), 1)}
    assert facade.fait(Carriere(annee_naissance=1980, sexe="H"), "naissances_des_enfants") == ()


def test_une_naissance_declaree_remplace_la_presomption(macro):
    """La présomption n'est qu'un défaut : une naissance déclarée prend sa
    place, et le moteur la lit."""
    brute = chronologie.du_parcours(**PARCOURS)
    for enfant in ("enfant_1", "enfant_2"):
        brute["faits"].append(chronologie.fait(f"naissance_{enfant}", enfant, "naissance",
                                               "2002-05-01"))
    carriere = Carriere.depuis_chronologie(chronologie.completer(brute), macro)
    assert facade.fait(carriere, "naissances_des_enfants") == (("enfant_1", "2002-05-01"),
                                               ("enfant_2", "2002-05-01"))
    assert chronologie.presomptions_employees(carriere.chronologie) == ["jour_de_naissance"]


def test_chaque_enfant_garde_sa_date(macro):
    """Une naissance déclarée, une présumée, à des années différentes : le
    moteur lit chacune, et n'en choisit aucune pour tous (domaine « les dates
    des enfants », § 11)."""
    brute = chronologie.du_parcours(**PARCOURS)
    brute["faits"].append(chronologie.fait("naissance_enfant_1", "enfant_1", "naissance",
                                           "1993-07-14"))
    carriere = Carriere.depuis_chronologie(chronologie.completer(brute), macro)
    assert facade.fait(carriere, "naissances_des_enfants") == (("enfant_1", "1993-07-14"),
                                               ("enfant_2", _enfant_presume()))
    assert chronologie.presomptions_employees(carriere.chronologie) == [
        "jour_de_naissance", "naissance_des_enfants"]


def test_la_saisie_declare_la_naissance_des_premiers_enfants(macro):
    """Une année, un mois ou un jour, pour les premiers enfants dans l'ordre ;
    le fait dit sa précision, la filiation commence avec lui, et la
    présomption ne pose que les naissances qui manquent. La carrière les
    retrouve, et les copies de travail les gardent."""
    brute = chronologie.du_parcours(**{**PARCOURS, "nombre_enfants": 3},
                                    naissances_enfants=["1990", "1993-06"])
    faits = {f["id"]: f for f in brute["faits"]}
    assert (faits["naissance_enfant_1"]["debut"],
            faits["naissance_enfant_1"]["attributs"]) == ("1990-01-01", {"precision": "annee"})
    assert (faits["naissance_enfant_2"]["debut"],
            faits["naissance_enfant_2"]["attributs"]) == ("1993-06-01", {"precision": "mois"})
    assert "naissance_enfant_3" not in faits
    assert [l["debut"] for l in brute["liens"]] == ["1990-01-01", "1993-06-01", None]
    complete = chronologie.completer(brute)
    assert chronologie.controler(complete) == []
    carriere = Carriere.depuis_parcours(macro=macro, **{**PARCOURS, "nombre_enfants": 3},
                                        naissances_enfants=["1990", "1993-06"])
    assert facade.fait(carriere, "naissances_des_enfants") == (
        ("enfant_1", "1990-01-01"), ("enfant_2", "1993-06-01"), ("enfant_3", _enfant_presume()))
    assert carriere.naissances_enfants == ("1990-01-01", "1993-06-01")
    copie = facade.avec_lignes(carriere, carriere.lignes)
    assert (facade.fait(copie, "naissances_des_enfants")
            == facade.fait(carriere, "naissances_des_enfants"))
    ligne_a_ligne = Carriere(annee_naissance=1965, sexe="F", nombre_enfants=2,
                             naissances_enfants=("1991-02-03",), age_liquidation=64.0)
    assert facade.fait(ligne_a_ligne, "naissances_des_enfants") == (
        ("enfant_1", "1991-02-03"),
        ("enfant_2", _au_jour_presume(1965 + _presume("naissance_des_enfants"), 1)))


@pytest.mark.parametrize("naissances, message", [
    (["95"], "attendue en AAAA, AAAA-MM ou AAAA-MM-JJ"),
    (["1995-6"], "attendue en AAAA, AAAA-MM ou AAAA-MM-JJ"),
    (["1995-13"], "impossible"),
    (["1987-02-29"], "impossible"),
    (["1990", "1991", "1992"], "3 naissances d'enfants déclarées pour 2 enfants"),
    (["1960"], "avant son parent"),
])
def test_une_naissance_mal_declaree_est_refusee(naissances, message):
    with pytest.raises(ValueError, match=message):
        chronologie.du_parcours(**PARCOURS, naissances_enfants=naissances)


#: Des dates déclarées, et ce que les deux lecteurs en font : la date et sa
#: précision, ou le refus, de forme (« attendu ») ou de calendrier
#: (« impossible »).
DATES_DECLAREES = {
    "1995": ["1995-01-01", "annee"],
    " 1995-06 ": ["1995-06-01", "mois"],
    "1995-06-14": ["1995-06-14", "jour"],
    "0050": ["0050-01-01", "annee"],
    "0099-12-31": ["0099-12-31", "jour"],
    "0001-01-01": ["0001-01-01", "jour"],
    "0000": "impossible",
    "1995-13": "impossible",
    "1987-02-29": "impossible",
    "+962": "attendu",
    "1_62": "attendu",
    "１９９５": "attendu",
    "1995- 6": "attendu",
    "1995-6": "attendu",
    "95": "attendu",
}

_LECTEURS_JS = """
import { dateDeclaree, naissanceDeclaree } from "./moteur/js/chronologie.js";
const lu = (lire, texte) => {
  try {
    return lire(texte);
  } catch (erreur) {
    return erreur.message.includes("impossible") ? "impossible" : "attendu";
  }
};
console.log(JSON.stringify(JSON.parse(process.argv[1]).map((texte) => [
  lu(naissanceDeclaree, texte), lu((t) => dateDeclaree(t, "le décès"), texte)])));
"""


def test_les_deux_lecteurs_lisent_les_memes_dates_declarees():
    """Une date déclarée — la naissance d'un enfant, le décès, le mariage… —
    s'écrit en chiffres, AAAA, AAAA-MM ou AAAA-MM-JJ, et c'est une date du
    contrat C.1 (``date.fromisoformat``), de l'an 1 à l'an 9999. Le Python la
    lisait par ``int``, qui prend « +962 », « 1_62 », les chiffres pleine
    chasse et un blanc entre deux tirets ; le portage datait par ``Date.UTC``,
    qui envoie les années 0 à 99 au vingtième siècle, et refusait « 0050 »
    comme impossible. Les deux lisent désormais les mêmes dates."""
    import json
    import shutil
    import subprocess
    from pathlib import Path

    def lu(lire, texte):
        try:
            return list(lire(texte))
        except ValueError as erreur:
            return "impossible" if "impossible" in str(erreur) else "attendu"

    ecarts = [(texte, "Python", lu(lire, texte), attendu)
              for texte, attendu in DATES_DECLAREES.items()
              for lire in (chronologie.naissance_declaree,
                           lambda t: chronologie.date_declaree(t, "le décès"))
              if lu(lire, texte) != attendu]
    if shutil.which("node") is not None:
        execution = subprocess.run(
            ["node", "--input-type=module", "-e", _LECTEURS_JS,
             json.dumps(list(DATES_DECLAREES))],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
            encoding="utf-8", check=False)
        assert execution.returncode == 0, execution.stderr[-2000:]
        for (texte, attendu), lus in zip(DATES_DECLAREES.items(),
                                        json.loads(execution.stdout)):
            ecarts += [(texte, "portage", lu_, attendu) for lu_ in lus if lu_ != attendu]
    assert not ecarts, "\n".join(f"{t!r} ({cote}) : {lu_} au lieu de {a}"
                                 for t, cote, lu_, a in ecarts)


def test_les_copies_de_travail_gardent_leur_chronologie(macro):
    carriere = Carriere.depuis_parcours(macro=macro, **PARCOURS)
    assert facade.avec_lignes(carriere, carriere.lignes).chronologie == carriere.chronologie
    assert facade.prolongee(carriere, 66.0, macro).chronologie == carriere.chronologie


def test_un_releve_et_un_parcours_ne_se_melent_pas(macro):
    brute = chronologie.du_parcours(**PARCOURS)
    brute["faits"].insert(1, chronologie.fait("releve_1", "assure", "periode_d_activite",
                                              "1985-01-01", "1986-01-01",
                                              {"affiliation": "salarie_prive", "revenu": 1.0,
                                               "trimestres": None, "part_primes": 0.0}))
    with pytest.raises(ValueError, match="mêle un relevé et un parcours"):
        Carriere.depuis_chronologie(chronologie.completer(brute), macro)


# -- le jour de naissance de l'assuré ----------------------------------------------

def test_le_jour_declare_se_pose_au_jour():
    """Déclaré, le jour de naissance de l'assuré est un fait au jour
    (``precision: jour``), que rien ne présume."""
    faits = {f["id"]: f for f in chronologie.du_parcours(**PARCOURS, jour_naissance=15)["faits"]}
    naissance = faits["naissance_assure"]
    assert naissance["debut"] == "1965-03-15"
    assert naissance["attributs"] == {"sexe": "F", "precision": "jour"}
    assert (naissance["origine"], naissance["fiabilite"]) == ("declare", "haute")
    assert "presomption" not in naissance


def test_le_jour_tu_est_presume_en_son_nom():
    """Tu, il est posé dès la construction par la présomption
    ``jour_de_naissance``, à la valeur du vocabulaire — ou de la table
    qu'on lui donne, celle du paquet côté site ; le fait garde la précision
    de ce qui est déclaré, le mois."""
    valeur = vocabulaire.presomptions()["jour_de_naissance"]["valeur"]
    naissance = chronologie.naissance(chronologie.du_parcours(**PARCOURS), "assure")
    assert naissance["debut"] == f"1965-03-{valeur:02d}"
    assert naissance["attributs"] == {"sexe": "F", "precision": "mois"}
    assert (naissance["origine"], naissance["presomption"], naissance["fiabilite"]) == (
        "presume", "jour_de_naissance", "estimee")
    autre = chronologie.du_parcours(**PARCOURS, presomptions={"jour_de_naissance": {"valeur": 20}})
    assert chronologie.naissance(autre, "assure")["debut"] == "1965-03-20"


def test_un_jour_qui_n_existe_pas_est_refuse():
    with pytest.raises(ValueError, match="naissance impossible : le 30 du mois 2 de 1965"):
        chronologie.du_parcours(**{**PARCOURS, "mois_naissance": 2}, jour_naissance=30)


#: Des naissances que le calendrier ne date pas, au jour présumé : un mois hors
#: de l'année, un jour présumé qui n'est pas dans le mois, une année hors des
#: dates du contrat C.1.
NAISSANCES_IMPOSSIBLES = [
    (1962, 13, {"jour_de_naissance": {"valeur": 15}}),
    (1962, 2, {"jour_de_naissance": {"valeur": 30}}),
    (12000, 1, {"jour_de_naissance": {"valeur": 15}}),
]


def test_une_naissance_impossible_se_refuse_aussi_au_jour_presume():
    """Au jour présumé comme au jour déclaré, une naissance que le calendrier
    ne date pas se refuse. Le Python lève ; le portage rendait un fait de
    naissance sans date (``debut: null``), que le contrat C.1 refuse, et qui ne
    levait qu'en aval, au premier âge daté — ou jamais, sans âge de départ."""
    import json
    import shutil
    import subprocess
    from pathlib import Path

    for annee, mois, presomptions in NAISSANCES_IMPOSSIBLES:
        with pytest.raises(ValueError):
            chronologie.naissance_de_l_assure(annee, mois, "H", presomptions=presomptions)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--input-type=module", "-e",
         'import { naissanceDeLAssure } from "./moteur/js/chronologie.js";'
         "console.log(JSON.stringify(JSON.parse(process.argv[1]).map(([a, m, p]) => {"
         '  try { return naissanceDeLAssure(a, m, "H", null, p).debut; }'
         "  catch (erreur) { return erreur.message; } })));",
         json.dumps(NAISSANCES_IMPOSSIBLES)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == [
        "naissance impossible : le 15 du mois 13 de 1962",
        "naissance impossible : le 30 du mois 2 de 1962",
        "naissance impossible : le 15 du mois 1 de 12000",
    ]


def test_la_carriere_lit_le_jour_que_la_chronologie_porte(macro):
    """Le jour déclaré revient à la carrière tiré de sa chronologie ; le jour
    présumé n'y est pas déclaré, mais la carrière le lit quand même, et ses
    copies de travail le gardent."""
    declare = Carriere.depuis_parcours(macro=macro, **PARCOURS, jour_naissance=15)
    assert (declare.jour_naissance, declare.jour_de_naissance) == (15, 15)
    assert facade.avec_lignes(declare, declare.lignes).jour_de_naissance == 15
    presume = Carriere.depuis_parcours(macro=macro, **PARCOURS)
    valeur = vocabulaire.presomptions()["jour_de_naissance"]["valeur"]
    assert (presume.jour_naissance, presume.jour_de_naissance) == (None, valeur)
    assert facade.prolongee(presume, 66.0, macro).jour_de_naissance == valeur
    ligne_a_ligne = Carriere(annee_naissance=1980, sexe="F", jour_naissance=31)
    assert ligne_a_ligne.jour_de_naissance == 31
    with pytest.raises(ValueError, match="jour de naissance attendu entre 1 et 31"):
        Carriere(annee_naissance=1980, sexe="F", jour_naissance=32)


# -- le portage ------------------------------------------------------------------

SAISIES = [
    {"parcours": {**PARCOURS, "metiers": [
        {"affiliation": m.affiliation, "age_debut": m.age_debut,
         "niveau_salaire": m.niveau_salaire, "cumul": m.cumul, "age_fin": m.age_fin}
        for m in PARCOURS["metiers"]]}},
    {"parcours": {"annee_naissance": 1958, "sexe": "H", "age_liquidation": 62.0,
                  "metiers": [{"affiliation": "agent_sncf", "age_debut": 19.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"parcours": {"annee_naissance": 1990, "sexe": "F", "mois_naissance": 2,
                  "age_liquidation": 64.0, "nombre_enfants": 3,
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 23.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"parcours": {"annee_naissance": 1970, "sexe": "F", "age_liquidation": 64.0,
                  "metiers": [{"affiliation": "artisan", "age_debut": 20.0,
                               "niveau_salaire": 1.0, "cumul": True, "age_fin": None}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "H", "age_liquidation": 63.0,
                "nombre_enfants": 1, "part_primes": 0.1,
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"},
                           {"annee": 1985, "affiliation": "salarie_prive", "revenu": 3000.0,
                            "trimestres": None, "type_periode": "chomage_indemnise"}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "H", "age_liquidation": 63.0, "releve": []}},
    {"parcours": {"annee_naissance": 1972, "sexe": "F", "age_liquidation": 64.0,
                  "nombre_enfants": 3, "naissances_enfants": ["1999", "2004-11"],
                  "metiers": [{"affiliation": "fonctionnaire_etat", "age_debut": 23.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "nombre_enfants": 1, "naissances_enfants": ["1990-05-17"],
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"parcours": {"annee_naissance": 1972, "sexe": "F", "age_liquidation": 64.0,
                  "nombre_enfants": 1, "naissances_enfants": ["1999-6"],
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 23.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"parcours": {"annee_naissance": 1972, "sexe": "F", "age_liquidation": 64.0,
                  "nombre_enfants": 1, "naissances_enfants": ["1999", "2001"],
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 23.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "nombre_enfants": 1, "naissances_enfants": ["1987-02-29"],
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "nombre_enfants": 1, "naissances_enfants": ["1961"],
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    # Le jour de naissance de l'assuré, déclaré : un 15, un 1er, et un 29
    # février qui n'existe pas.
    {"parcours": {"annee_naissance": 1964, "sexe": "H", "mois_naissance": 5,
                  "jour_naissance": 16, "age_liquidation": 62.75,
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 22.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "mois_naissance": 1,
                "jour_naissance": 1, "age_liquidation": 63.0,
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"parcours": {"annee_naissance": 1963, "sexe": "H", "mois_naissance": 2,
                  "jour_naissance": 29, "age_liquidation": 64.0,
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 22.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    # Le conjoint et le décès, qui ouvrent la réversion : un mariage présumé,
    # puis un mariage déclaré et des ressources, leur part d'activité et le
    # ménage du survivant ; et ce qui ne tient pas.
    {"parcours": {"annee_naissance": 1960, "sexe": "H", "age_liquidation": 64.0,
                  "conjoint": {"naissance": "1962-03", "sexe": "F", "mariage": None,
                               "ressources": None},
                  "deces": "2031-10",
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 21.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "nombre_enfants": 1, "naissances_enfants": ["1986"],
                "conjoint": {"naissance": "1955", "sexe": "H", "mariage": "1984-06-16",
                             "ressources": 12000, "revenus_d_activite": 8000,
                             "nouvelle_union": "pacs",
                             "ressources_du_nouveau_conjoint": 15000},
                "deces": "2024-02-11",
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    # Le ménage qui se défait et l'activité qui cesse, datés ; et une union qui
    # finirait avant de commencer.
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1955", "sexe": "H", "mariage": "1984-06-16",
                             "ressources": 12000, "revenus_d_activite": 8000,
                             "fin_d_activite": "2025-03-15", "nouvelle_union": "concubinage",
                             "ressources_du_nouveau_conjoint": 15000,
                             "nouvelle_union_depuis": "2024-09",
                             "nouvelle_union_fin": "2026-01"},
                "deces": "2024-02-11",
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    # Les ressources qui varient, datées : un salaire qui change, une activité
    # reprise, les ressources du nouveau conjoint qui changent ; et deux
    # changements le même jour.
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1955", "sexe": "H", "mariage": "1984-06-16",
                             "ressources": 12000, "revenus_d_activite": 8000,
                             "fin_d_activite": "2025-03-15",
                             "variations_d_activite": [["2026-05", 9000], ["2024-11", 8500]],
                             "nouvelle_union": "concubinage",
                             "ressources_du_nouveau_conjoint": 15000,
                             "nouvelle_union_depuis": "2024-09",
                             "variations_du_nouveau_conjoint": [["2025-07-14", 11000]]},
                "deces": "2024-02-11",
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1955", "sexe": "H", "mariage": "1984-06-16",
                             "ressources": 12000, "revenus_d_activite": 8000,
                             "fin_d_activite": "2025-03-15",
                             "variations_d_activite": [["2025-03-15", 9000]]},
                "deces": "2024-02-11",
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1955", "sexe": "H", "mariage": "1984-06-16",
                             "ressources": None, "nouvelle_union": "mariage",
                             "nouvelle_union_depuis": "2024-09",
                             "nouvelle_union_fin": "2024-08"},
                "deces": "2024-02-11",
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1960", "sexe": "H", "mariage": "1959",
                             "ressources": None},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1960", "sexe": "X", "mariage": None,
                             "ressources": None},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1960", "sexe": "H", "mariage": None,
                             "ressources": None, "nouvelle_union": "concubinage"},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1960", "sexe": "H", "mariage": None,
                             "ressources": None, "nouvelle_union": "veuvage"},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "conjoint": {"naissance": "1960", "sexe": "H", "mariage": "1990",
                             "ressources": None},
                "deces": "1989-05",
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1958, "sexe": "F", "age_liquidation": 62.0,
                "deces": "2024-13",
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    # L'invalidité et l'inaptitude : une pension d'invalidité, l'inaptitude,
    # la radiation pour invalidité d'une fonctionnaire ; et ce qui ne tient pas.
    {"parcours": {"annee_naissance": 1965, "sexe": "H", "age_liquidation": 62.0,
                  "invalidite": {"pension": 55.25, "inaptitude": True, "radiation": None},
                  "interruptions": {str(a): "invalidite" for a in range(2020, 2028)},
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 21.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    # La catégorie de la pension d'invalidité, déclarée (L. 341-4), et celle
    # qui n'existe pas.
    {"parcours": {"annee_naissance": 1942, "sexe": "H", "age_liquidation": 60.0,
                  "invalidite": {"pension": 40.0, "inaptitude": False, "radiation": None,
                                 "categorie": 1},
                  "interruptions": {str(a): "invalidite" for a in range(1982, 2003)},
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 20.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"parcours": {"annee_naissance": 1942, "sexe": "H", "age_liquidation": 60.0,
                  "invalidite": {"pension": 40.0, "inaptitude": False, "radiation": None,
                                 "categorie": 4},
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 20.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"parcours": {"annee_naissance": 1970, "sexe": "F", "mois_naissance": 4,
                  "age_liquidation": 62.0,
                  "invalidite": {"pension": None, "inaptitude": False,
                                 "radiation": {"age": 48.5, "imputable": True, "taux": 65}},
                  "metiers": [{"affiliation": "fonctionnaire_territorial_hospitalier",
                               "age_debut": 22.0, "niveau_salaire": 1.0, "cumul": False,
                               "age_fin": None},
                              {"affiliation": "sans_activite", "age_debut": 48.5,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "invalidite": {"pension": 70.0, "inaptitude": False, "radiation": None},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "invalidite": {"pension": None, "inaptitude": False,
                               "radiation": {"age": 40.0, "imputable": False, "taux": 120}},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    # Les carrières hors de France : des périodes, une pension étrangère, la
    # résidence après le départ ; et ce qui ne tient pas.
    {"parcours": {"annee_naissance": 1965, "sexe": "H", "mois_naissance": 6,
                  "age_liquidation": 64.0,
                  "etranger": {"periodes": [{"pays": "MA", "debut": 15.0, "fin": 21.0,
                                             "activite": "salariee"},
                                            {"pays": "OI", "debut": 33.5, "fin": 36.5,
                                             "activite": "non_salariee"}],
                               "pensions": [{"pays": "MA", "age": 67.25, "mensuel": 263.5}],
                               "residence": "PT"},
                  "interruptions": {str(a): "sans_activite" for a in range(1999, 2002)},
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 21.0,
                               "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "etranger": {"periodes": [], "pensions": [], "residence": "autre"},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "etranger": {"periodes": [{"pays": "DE", "debut": 30.0, "fin": 35.0,
                                           "activite": "salariee"},
                                          {"pays": "AT", "debut": 20.0, "fin": 30.5,
                                           "activite": "salariee"}]},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "etranger": {"periodes": [{"pays": "DE", "debut": 30.0, "fin": 35.0,
                                           "activite": None}]},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "etranger": {"pensions": [{"pays": None, "age": 66.0, "mensuel": 100}]},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1962, "sexe": "F", "age_liquidation": 63.0,
                "etranger": {"residence": "FR"},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    # La réversion du régime des non-salariés agricoles (action 138, étape 8) :
    # datée du mois où elle commence, nulle ou non ; et ce qui ne tient pas.
    {"parcours": {"annee_naissance": 1952, "sexe": "F", "age_liquidation": 64.0,
                  "jour_naissance": 15,
                  "reversion_agricole": {"debut": "2010-03-20", "mensuel": 150.0},
                  "metiers": [{"affiliation": "collaborateur_agricole", "age_debut": 20.0,
                               "niveau_salaire": 0.3}]}},
    {"releve": {"annee_naissance": 1950, "sexe": "H", "age_liquidation": 62.0,
                "reversion_agricole": {"debut": "2019", "mensuel": 0},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1950, "sexe": "H", "age_liquidation": 62.0,
                "reversion_agricole": {"debut": "2019-02", "mensuel": -5},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    {"releve": {"annee_naissance": 1950, "sexe": "H", "age_liquidation": 62.0,
                "reversion_agricole": {"debut": "1949-12", "mensuel": 50},
                "releve": [{"annee": 1984, "affiliation": "salarie_prive", "revenu": 9000.0,
                            "trimestres": 4, "type_periode": "emploi"}]}},
    # Le sixième domaine (action 130, étape 2) : l'apprentissage en attribut
    # de l'emploi, les périodes assimilées, un motif par sorte, et leurs refus.
    {"parcours": {"annee_naissance": 1998, "sexe": "H", "age_liquidation": 64.0,
                  "metiers": [{"affiliation": "salarie_prive", "age_debut": 16.5,
                               "niveau_salaire": 0.5, "apprentissage": True},
                              {"affiliation": "salarie_prive", "age_debut": 19.0,
                               "niveau_salaire": 1.0}]},
     "periodes_assimilees": [
         {"motif": "stage_de_formation_professionnelle", "debut": "2021-03-01",
          "fin": "2021-09-01", "jours": 120},
         {"motif": "sportif_de_haut_niveau", "debut": "2016", "fin": "2018-07"},
         {"motif": "conge_supplementaire_de_naissance", "debut": "2026-07-14",
          "fin": "2026-09-10"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "stage_d_insertion", "dispositif": "tuc",
                              "debut": "1985-02", "fin": "1985-11"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "stage_d_insertion", "debut": "1985", "fin": "1986"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "stage_d_insertion", "dispositif": "atelier",
                              "debut": "1985", "fin": "1986"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "chomage_indemnise", "debut": "1985", "fin": "1986"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "sportif_de_haut_niveau", "debut": "1986",
                              "fin": "1985"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "sportif_de_haut_niveau", "debut": "1960",
                              "fin": "1985"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "sportif_de_haut_niveau", "debut": "2031",
                              "fin": "2032"}]},
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "periodes_assimilees": [{"motif": "stage_de_formation_professionnelle",
                              "debut": "2016-01", "fin": "2016-02", "jours": 40}]},
    # Les études, l'apprentissage et l'infirmité des enfants, qui prolongent
    # leur charge (action 138, étape 4) ; et ce qui ne tient pas : un motif
    # inconnu, un enfant sans naissance dite, une fin avant la naissance, une
    # infirmité qui finit, une fin illisible.
    *({"parcours": {"annee_naissance": 1960, "sexe": "H", "age_liquidation": 62.0,
                    "nombre_enfants": 2, "naissances_enfants": ["1988-05", "1991-11-20"],
                    "metiers": [{"affiliation": "salarie_prive", "age_debut": 21.0,
                                 "niveau_salaire": 1.0, "cumul": False, "age_fin": None}]},
       "prolongations_de_la_charge": prolongations}
      for prolongations in (
          [{"enfant": 1, "motif": "etudes", "fin": "2009-07"},
           {"enfant": 2, "motif": "apprentissage", "fin": "2010-09-01"},
           {"enfant": 2, "motif": "infirmite"}, {"enfant": 1, "motif": "etudes", "fin": None}],
          [{"enfant": 1, "motif": "chomage"}],
          [{"enfant": 3, "motif": "etudes"}],
          [{"enfant": 2, "motif": "apprentissage", "fin": "1991"}],
          [{"enfant": 2, "motif": "infirmite", "fin": "2010"}],
          [{"enfant": 1, "motif": "etudes", "fin": "2009-13"}])),
    {"releve": {"annee_naissance": 1966, "sexe": "F", "age_liquidation": 64.0,
                "nombre_enfants": 1, "naissances_enfants": ["1995"],
                "releve": [{"annee": 1985, "affiliation": "salarie_prive", "revenu": 2000.0,
                            "trimestres": 1, "type_periode": "emploi"}]},
     "prolongations_de_la_charge": [{"enfant": 1, "motif": "etudes", "fin": "2014-06"}]},
]


@pytest.mark.photo
def test_le_portage_construit_la_chronologie_figee():
    """Pour chaque saisie, la chronologie que le portage construit
    (``comparer-chronologie.mjs``) — ou le refus, avec ses mots — est celle
    que le témoin des sorties fige : figée sur des chronologies que le moteur
    Python rendait encore au JSON près, elle tient la place de la
    confrontation qui les lui faisait refaire (action 161, étape 8i)."""
    import shutil

    from outils_sorties import sortie_figee

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    obtenus = sortie_figee("comparer-chronologie.mjs", SAISIES)
    assert len(obtenus) == len(SAISIES)
    # Le témoin ne dit que l'empreinte : chaque sortie est au moins de la
    # forme du contrat, une chronologie ou un refus.
    for numero, obtenu in enumerate(obtenus):
        assert set(obtenu) in ({"chronologie"}, {"erreur"}), f"saisie {numero}"


def test_le_moteur_lit_la_naissance_que_la_chronologie_porte():
    """Pour une fonctionnaire née en 1975, des enfants nés en 2005 tombent
    sous L. 12 bis : deux trimestres chacun, dont un de services depuis le
    b ter ; nés en 2002, sous L. 12 b : quatre chacun, tous de services. Les
    dates sont déclarées : le test ne dépend pas de l'âge que la présomption
    donne aux parents. Le moteur lit la chronologie, et rien d'autre."""
    simulateur = Simulateur()
    actuel = simulateur.scenario_actuel

    def trimestres(chronologie_complete: dict) -> tuple[int, int]:
        carriere = Carriere.depuis_chronologie(chronologie_complete, simulateur.macro)
        regimes = {"fonction_publique_etat": 4 * len(carriere.annees_cotisees)}
        majoration = compter.majoration_pour_enfants(actuel, carriere, regimes,
                                                     carriere.annee_liquidation)
        return majoration.trimestres, majoration.services

    def nes_en(*naissances: str) -> dict:
        return chronologie.completer(chronologie.du_parcours(
            1975, "F", [Metier("fonctionnaire_etat", 22.0)], age_liquidation=62.0,
            nombre_enfants=2, naissances_enfants=list(naissances)))

    assert trimestres(nes_en("2005-01", "2005-01")) == (4, 2)
    assert trimestres(nes_en("2002-03", "2002-03")) == (8, 8)
    # Un enfant de chaque côté de 2004 : chacun reçoit ce que sa version
    # accorde, quatre et quatre de services, puis deux dont un de services.
    deux_dates = chronologie.du_parcours(1975, "F", [Metier("fonctionnaire_etat", 22.0)],
                                         age_liquidation=62.0, nombre_enfants=2,
                                         naissances_enfants=["2002-03", "2006-09"])
    assert trimestres(chronologie.completer(deux_dates)) == (6, 5)
