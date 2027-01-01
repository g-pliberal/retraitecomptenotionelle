"""Le sixième des services actifs de l'électricien et du gazier.

« Pour les personnes dont le recrutement en qualité d'agent statutaire a été effectué avant le
1er janvier 2009 : - Les services classés actifs sont bonifiés d'un sixième de la durée des
services effectifs dans ladite catégorie » (statut national, annexe 3, article 2, 1°, c), « deux
mois pour un an de services actifs à 100%, proratisé en fonction du temps de travail et du taux
de services actifs » (CNIEG, « Bonifications au titre des services »). Le statut de 1946 les
majorait déjà « de deux mois par année » (article 1er, paragraphe 2).

L'agent dit ses années de services actifs, « l'équivalent 100 % » que sa caisse compte (CNIEG,
« Service actif ») ; zéro pour des services sédentaires. S'il ne dit rien, le modèle lui en
prête dix-sept, ceux de l'agent actif, et l'âge de départ qui va avec
(`test_age_des_ieg_selon_les_services_actifs.py`).

Les durées se posent à la main, en mois.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import rendre

from facade import Carriere, Simulateur
from outils_pont import saisie_du_portage

PRIVE = "salarie_prive_non_cadre"
IEG = "agent_ieg"
APPEL = "service_militaire"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _pension(simulateur, metiers, actifs=None, naissance=1960, depart=62.0, insalubres=None,
             **options):
    """La pension des IEG : les métiers datés de leur année d'entrée, au mois."""
    dites = {"services_actifs_ieg": actifs, "services_insalubres_ieg": insalubres}
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", age_liquidation=depart, macro=simulateur.macro,
        metiers=[Metier(affiliation=statut, age_debut=annee - naissance)
                 for statut, annee in metiers],
        invalidite={titre: annees for titre, annees in dites.items() if annees is not None}
        or None, **options)
    return next((p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                 if p.regime == "ieg"), None)


def _trimestres(pension) -> float:
    return float(re.search(r"× ([\d,.]+)/\d", pension.detail).group(1).replace(",", ""))


@pytest.mark.parametrize("annees, actifs, trimestres", [
    # « Un affilié totalise 25 ans de services dont 12 ans dit actifs. Cet affilié bénéficie
    # d'une bonification de deux ans » : vingt-sept ans.
    (25, 12, 108),
    (25, 0, 100),
    # Un an et demi, trois mois : vingt-cinq ans et trois mois.
    (25, 1.5, 101),
    # Trente ans, tous actifs : trente-cinq. On n'en compte pas plus que l'agent n'en a.
    (30, 30, 140), (30, 45, 140),
    # Sans réponse, dix-sept ans : trente-quatre mois, onze trimestres et un mois.
    (30, None, 131),
])
def test_les_services_actifs_sont_bonifies_d_un_sixieme(simulateur, annees, actifs, trimestres):
    metiers = [(IEG, 1984), (PRIVE, 1984 + annees)]
    assert _trimestres(_pension(simulateur, metiers, actifs)) == trimestres


def test_l_agent_qui_ne_dit_rien_n_a_pas_plus_de_services_actifs_que_de_services(simulateur):
    """Agent de 2000 à 2011, douze ans et le sixième : quatorze ans."""
    metiers = [(PRIVE, 1980), (IEG, 2000), (PRIVE, 2012)]
    assert _trimestres(_pension(simulateur, metiers)) == 56


@pytest.mark.parametrize("actifs, insalubres, trimestres", [
    # « Quatre mois pour un an de services insalubres à 100% » (CNIEG, même page) : trois ans
    # pour neuf ; avec douze ans actifs, cinq ans.
    (0, 9, 112), (12, 9, 120),
    # Un service n'a qu'un classement : vingt-cinq ans en tout, dont neuf insalubres et seize
    # actifs, trois ans et trente-deux mois.
    (25, 9, 123),
    # Neuf ans insalubres et rien d'autre dit : huit ans actifs, pour dix-sept classés, seize
    # mois et trois ans.
    (None, 9, 117),
])
def test_les_services_insalubres_sont_bonifies_d_un_tiers(simulateur, actifs, insalubres,
                                                          trimestres):
    metiers = [(IEG, 1984), (PRIVE, 2009)]
    pension = _pension(simulateur, metiers, actifs, insalubres=insalubres)
    assert _trimestres(pension) == trimestres


def test_les_annees_de_maladie_ne_retirent_rien_aux_annees_dites(simulateur):
    """Trente ans de services, dont cinq de maladie, que la pension compte : l'agent qui en dit
    trente actifs, au total de sa caisse, a cinq ans de plus."""
    pension = _pension(simulateur, [(IEG, 1984), (PRIVE, 2014)], 30,
                       interruptions=dict.fromkeys(range(2000, 2005), "maladie"))
    assert _trimestres(pension) == 140


def test_le_conge_parental_n_est_pas_bonifie(simulateur):
    """Il ne comporte pas « l'accomplissement de services effectifs » (annexe 3, article 5, I) :
    agent de 2000 à 2011, dont cinq ans de congé parental, douze ans liquidés, sept bonifiés de
    quatorze mois, avec ou sans réponse."""
    for actifs in (None, 12):
        pension = _pension(simulateur, [(PRIVE, 1985), (IEG, 2000), (PRIVE, 2012)], actifs,
                           naissance=1965, depart=64.0, nombre_enfants=1,
                           interruptions=dict.fromkeys(range(2002, 2007), "education_enfant"))
        assert _trimestres(pension) == 53


def test_le_temps_partiel_compte_a_sa_quotite(simulateur):
    """« Proratisé en fonction du temps de travail » : vingt ans à mi-temps en valent dix, que
    l'agent ne dise rien ou se dise actif vingt ans, et le sixième y ajoute vingt mois."""
    for actifs in (None, 20):
        pension = _pension(simulateur, [(IEG, 1990), (PRIVE, 2010)], actifs,
                           temps_partiel=dict.fromkeys(range(1990, 2010), 0.5))
        assert _trimestres(pension) == 47


@pytest.mark.exterieure("CNIEG, page « Durée d'assurance », Monsieur B")
def test_l_exemple_de_la_caisse(simulateur):
    """CNIEG, « Durée d'assurance », Monsieur B, né le 4 janvier 1956, parti le 1er février 2016 :
    un an de service militaire, « services civils (SC) : 31 ans, 2 mois et 15 jours dont 1 an et
    6 mois de services actifs 100 % », « 2 mois (service militaire) + 3 mois (services actifs) »,
    « (32 ans 7 mois 15 jours) […] = 131 trimestres ». Le test l'appelle en 1985, à son
    quinzième mois : la page ne dit pas quand il a servi."""
    pension = _pension(simulateur, [(IEG, 1983 + 10 / 12)], 1.5, naissance=1956,
                       depart=60 + 1 / 12, interruptions={1985: APPEL})
    assert _trimestres(pension) == 131


@pytest.mark.parametrize("entree, trimestres", [(2008 + 11 / 12, 61), (2009, 52)])
def test_l_agent_recrute_depuis_2009_n_a_pas_ce_sixieme(simulateur, entree, trimestres):
    """Treize ans de services, de 2009 à 2021, tous actifs : le sixième en fait quinze ans et deux
    mois pour l'agent entré en décembre 2008, et ne va pas à celui de janvier 2009."""
    pension = _pension(simulateur, [(PRIVE, 1980), (IEG, entree)], 17)
    assert _trimestres(pension) == trimestres


def test_des_1946_les_services_actifs_sont_majores_de_deux_mois_par_an(simulateur):
    """Vingt-cinq ans, dont douze actifs, et deux ans : vingt-sept annuités, que ce statut
    n'arrondit pas ; janvier 1995, que le modèle ne compte pas avant 2008, en ferait un mois."""
    pension = _pension(simulateur, [(IEG, 1970)], 12, naissance=1940, depart=55.0)
    assert _trimestres(pension) == pytest.approx(108, abs=0.01)


def test_ce_sixieme_ne_porte_pas_la_pension_au_dela_de_75_pour_cent(simulateur):
    """« Le pourcentage maximum de la pension est fixé à 75 % » (article 9) : trente-huit ans de
    services, tous actifs, en feraient 177 trimestres, pour 162 requis."""
    pension = _pension(simulateur, [(IEG, 1984)], 38)
    assert "taux 75.000% × 162/162" in pension.detail


def test_avant_2008_ce_sixieme_n_ouvre_pas_le_droit(simulateur):
    """La pension demande quinze ans de services « non majorés » (annexe 3 de 1946, article 1er,
    paragraphe 5) : l'agent de 1970 à 1983 n'en a que quatorze, que le sixième aurait portés à
    seize, et le régime ne le pensionne pas ; celui de 1970 à 1984 a sa pension, et deux ans et
    demi de plus. Pension de janvier 2006."""
    def pension(sortie):
        return _pension(simulateur, [(IEG, 1970), (PRIVE, sortie)], 17, naissance=1945, depart=61.0)
    assert pension(1984) is None
    assert _trimestres(pension(1985)) == pytest.approx(70, abs=0.01)


@pytest.mark.parametrize("entree, sortie, trimestres", [(1984, 1998, 65), (1987, 1992, 23)])
def test_depuis_2008_un_an_suffit_meme_a_qui_est_parti_avant(simulateur, entree, sortie, trimestres):
    """« Le droit […] est subordonné à une durée minimale d'affiliation d'un an. […] Lorsque la
    cessation d'affiliation est antérieure au 1er juillet 2008, [il] est subordonné au
    remboursement […] du reliquat de cotisations éventuellement perçu » (annexe 3, article 1er) :
    quatorze ans et leur sixième, 196 mois ; cinq ans et le leur, soixante-dix. Pension de
    2026."""
    pension = _pension(simulateur, [(PRIVE, 1982), (IEG, entree), (PRIVE, sortie)], 17,
                       naissance=1962, depart=64.0)
    assert _trimestres(pension) == trimestres


# -- la saisie et le formulaire -------------------------------------------------

_AGENT = {"naissance": "1965", "debut": "22", "liquidation": "60", "statut": IEG}


@pytest.mark.parametrize("dites, annees", [("12", 12), ("1,5", 1.5), ("0", 0)])
def test_la_saisie_porte_les_annees_de_services_actifs(dites, annees):
    saisie = saisie_du_portage({**_AGENT, "services_actifs_ieg": dites})
    assert saisie.services_actifs_ieg == annees
    assert saisie.invalidite_declaree()["services_actifs_ieg"] == annees
    relue = saisie_du_portage(dict(c.split("=", 1) for c in saisie.requete().split("&")))
    assert relue.services_actifs_ieg == annees


def test_sans_reponse_la_saisie_n_en_dit_rien():
    saisie = saisie_du_portage(_AGENT)
    assert saisie.services_actifs_ieg is None
    assert "services_actifs_ieg" not in saisie.requete()


def test_la_question_ne_parait_qu_a_l_agent_des_ieg():
    champs = ('name="services_actifs_ieg"', 'name="services_insalubres_ieg"')
    corps = rendre("/simuler", _AGENT)[1]
    assert all(champ in corps for champ in champs)
    assert "0 pour un emploi de bureau ; vide, le calcul en compte 17 au plus" in corps
    salarie = {**_AGENT, "statut": PRIVE, "liquidation": "64"}
    corps = rendre("/simuler", salarie)[1]
    assert not any(champ in corps for champ in champs)
    corps = rendre("/simuler", {**salarie, "services_actifs_ieg": "12"})[1]
    assert all(champ in corps for champ in champs)


def _annonces(**dites) -> list[str]:
    corps = rendre("/simuler", {**_AGENT, **dites})[1]
    return re.findall(r"<strong>Électricité et gaz : (.*?)\.</strong>", corps)


@pytest.mark.parametrize("dites, annoncee", [
    ({}, True), ({"services_insalubres_ieg": "10"}, True), ({"services_insalubres_ieg": "17"}, False),
    ({"services_actifs_ieg": "0"}, False),
    ({"services_actifs_ieg": "10", "services_insalubres_ieg": "7"}, False)])
def test_les_resultats_disent_les_services_actifs_que_le_calcul_prete(dites, annoncee):
    assert _annonces(**dites) == ["le calcul vous prête des services actifs"] * annoncee


@pytest.mark.parametrize("naissance, debut, naissances, annoncee", [
    # Un enfant avance l'âge jusqu'à la génération 1963, deux jusqu'à 1966.
    ("1963", "22", "1990", True), ("1964", "22", "1990", False),
    ("1966", "22", "1990, 1992", True), ("1967", "22", "1990, 1992", False),
    # Trois, sans condition d'âge, à qui a quinze ans de services avant 2017.
    ("1975", "27", "2000, 2002, 2004", True), ("1975", "28", "2000, 2002, 2004", False),
    # Né depuis juillet 2008, un enfant n'avance plus rien.
    ("1966", "22", "1990, 2009", False),
])
def test_les_resultats_disent_au_pere_un_depart_que_le_calcul_ne_sert_qu_a_la_mere(
        naissance, debut, naissances, annoncee):
    """« Les enfants nés de l'agent [...] antérieurement au 1er juillet 2008 » (annexe 3,
    article 45, VI et VII), au parent qui a « interrompu ou réduit » son activité : le calcul le
    présume de la mère seule."""
    dites = dict(naissance=naissance, debut=debut, liquidation="64", services_actifs_ieg="0",
                 enfants=str(naissances.count(",") + 1), naissances=naissances)
    assert _annonces(**dites, sexe="H") == ["père, votre droit s'ouvre peut-être plus tôt"] * annoncee
    assert _annonces(**dites, sexe="F") == []


@pytest.mark.parametrize("debut, annoncee", [("40", True), ("52", False)])
def test_les_resultats_le_disent_au_pere_d_un_enfant_invalide(debut, annoncee):
    """Né en 1975, à qui a quinze ans de services, sans limite de date (article 16, I, 5°)."""
    assert _annonces(naissance="1975", debut=debut, liquidation="64", services_actifs_ieg="0",
                     enfants="1", naissances="2000", enfant_invalide="1", sexe="H") == [
        "père, votre droit s'ouvre peut-être plus tôt"] * annoncee


@pytest.mark.parametrize("naissance, annoncee", [
    ("1948-05-15", False), ("1948-06-15", False), ("1949-06-15", True)])
def test_avant_juillet_2008_rien_n_avance_le_pere(naissance, annoncee):
    """« Ce dispositif n'a été ouvert aux hommes qu'à compter de 2008 » (note de la CNIEG au Conseil
    d'orientation des retraites, mai 2016) : partis à soixante ans, l'un en juin 2008, l'autre en
    juillet, qui les avait en juin ; le troisième, un an plus tard, pouvait partir dès juillet 2008."""
    assert _annonces(naissance=naissance, liquidation="60", services_actifs_ieg="0", enfants="2",
                     naissances="1975, 1977", sexe="H") == [
        "père, votre droit s'ouvre peut-être plus tôt"] * annoncee


def test_l_agent_de_bureau_apprend_quand_son_droit_s_ouvre():
    """Né en 1965 : soixante-deux ans et neuf mois sans service actif, qu'il demande sa pension en
    2025 ou en 2024 ; cinquante-neuf ans avec neuf années."""
    attente = "il faut attendre 62 ans et 9 mois."
    for depart in ("60", "59"):
        assert attente in rendre("/simuler", {
            **_AGENT, "liquidation": depart, "services_actifs_ieg": "0"})[1]
    for dites in ({}, {"services_actifs_ieg": "9"}):
        assert "il faut attendre" not in rendre("/simuler", {**_AGENT, **dites})[1]


@pytest.mark.parametrize("dites", ["-1", "61"])
def test_un_nombre_d_annees_impossible_se_refuse(dites):
    corps = rendre("/simuler", {**_AGENT, "services_actifs_ieg": dites})[1]
    assert "Saisie refusée" in corps
