"""Le service national dans la pension des régimes spéciaux.

« En cas d'affiliation ultérieure à un régime spécial, dès lors qu'une pension peut être
liquidée au titre dudit régime, c'est à ce dernier qu'il incombe de prendre en compte les
périodes de service national », le code des pensions et la CNRACL avant un autre (lettre
ministérielle du 3 mai 2002, réponse à la question écrite n° 4376). Chaque règlement le
prend : SNCF (décret n° 2008-639, article 7, II, 1°), RATP (n° 2008-637, article 19), IEG
(annexe 3, article 3), Banque de France (n° 2007-262, annexe, article 8), CRPCEN
(n° 90-1215, article 90), Opéra (n° 68-382, articles 6 et 12), Comédie-Française
(n° 68-960, article 11), marins (code des transports, L. 5552-14), mines (n° 46-2769,
article 132, 6°). Le chemin de fer secondaire ne prend que l'agent déjà au réseau (loi du
22 juillet 1922, article 12, 5°).

Les prorata se posent à la main : quatre trimestres par année, et au conducteur de la SNCF un de
plus par année de conduite au-delà de la troisième, vingt au plus (n° 2008-639, article 9).
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

PRIVE = "salarie_prive_non_cadre"
ETAT = "fonctionnaire_etat"
TERRITORIAL = "fonctionnaire_territorial_hospitalier"
APPEL = "service_militaire"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur, metiers, interruptions, naissance=1962, liquidation=64.0, enfants=0,
              actifs=0):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", jour_naissance=15,
        metiers=[Metier(affiliation=statut, age_debut=float(annee - naissance))
                 for statut, annee in metiers],
        age_liquidation=liquidation, macro=simulateur.macro, interruptions=interruptions,
        nombre_enfants=enfants,
        # Aux IEG, agent de bureau : le sixième des services actifs a ses propres tests.
        invalidite={"services_actifs_ieg": actifs})


def _pensions(simulateur, metiers, interruptions, **options):
    return _details(simulateur, _carriere(simulateur, metiers, interruptions, **options))


def _trimestres(detail):
    """Les trimestres d'une pension, de l'annuité ou des mines."""
    lus = re.search(r"× ([\d,.]+)/\d|^([\d,.]+) (?:trimestres|points)", detail)
    return float((lus.group(1) or lus.group(2)).replace(",", ""))


def _details(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {p.regime: p.detail for p in resultat.pensions_par_regime if p.montant}


@pytest.mark.parametrize("statut, regime", [
    ("agent_sncf", "sncf"), ("agent_ratp_sedentaire", "ratp"),
    ("agent_banque_de_france", "banque_de_france"), ("clerc_de_notaire", "crpcen"),
    ("personnel_opera", "opera_de_paris"),
    ("personnel_comedie_francaise", "comedie_francaise"), ("marin", "marins"),
    ("agent_statutaire_canssm", "canssm_personnel")])
def test_le_regime_special_compte_le_service_d_avant_l_entree(simulateur, statut, regime):
    """Salarié en 1982, appelé en 1984, agent de 1995 à 2025 : trente et un ans et un an
    de service, 128 trimestres ; le régime général en garde douze ans, 48."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), (statut, 1995)], {1984: APPEL})
    assert "× 128/" in pensions[regime]
    assert "× 48/169" in pensions["regime_general"]


@pytest.mark.parametrize("entree, trimestres", [(1995, 129), (2008, 77), (2009, 72), (1986, 165)])
def test_l_annee_de_l_electricien_est_bonifiee_d_un_sixieme(simulateur, entree, trimestres):
    """« Pour les agents recrutés avant le 1er janvier 2009, ces périodes sont considérées
    comme des services actifs et, en tant que tels, bonifiées d'un sixième de leur durée »
    (annexe 3, article 3) : deux mois, un trimestre au décompte final, qui compte la fraction
    de quarante-cinq jours (article 9). Entré en 1995, trente et un ans, un an et ce
    trimestre ; en 1986, quarante ans et un mois, et quatorze mois. Agent de bureau né en 1962,
    il doit 168 trimestres (article 45, I)."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("agent_ieg", entree)], {1984: APPEL})
    assert f"× {trimestres}/168" in pensions["ieg"]


@pytest.mark.parametrize("mois, trimestres", [(1, 129), (2, 130)])
def test_les_deux_mois_s_arrondissent_avec_les_services(simulateur, mois, trimestres):
    """L'arrondi est celui du « décompte final » (annexe 3, article 9), une seule fois : agent
    depuis 1995 et parti le 1er mars 2026, trente et un ans et deux mois, l'appel et deux mois,
    388 mois, 129 trimestres et un mois ; parti le 1er avril, 389 mois, 130 trimestres."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("agent_ieg", 1995)], {1984: APPEL},
                         liquidation=64 + mois / 12)
    assert f"× {trimestres}/168" in pensions["ieg"]


def test_le_service_fait_en_fonctions_est_bonifie_aussi(simulateur):
    """Électricien de 1983 à 1999, appelé en 1984 : dix-sept ans et un trimestre."""
    pensions = _pensions(simulateur, [("agent_ieg", 1983), (PRIVE, 2000)], {1984: APPEL})
    assert "× 69/168" in pensions["ieg"]


def test_des_1946_l_annee_de_l_electricien_est_majoree_de_deux_mois(simulateur):
    """« Considérés comme services actifs et majorés comme tels […], c'est-à-dire de deux mois
    par année de service » (annexe 3 de 1946, article 1er, paragraphe 4) : de 1970 à 1994,
    vingt-cinq ans, un an et deux mois, que ce texte n'arrondit pas ; janvier 1995, que le
    modèle ne compte pas avant 2008, en ferait un de plus."""
    pensions = _pensions(simulateur, [(PRIVE, 1958), ("agent_ieg", 1970)], {1960: APPEL},
                         naissance=1940, liquidation=55.0)
    assert _trimestres(pensions["ieg"]) == pytest.approx(104.67, abs=0.01)


@pytest.mark.parametrize("naissance, taux", [(1952, 75.937), (1955, 75.0)])
def test_la_surcote_de_l_electricien_lit_cette_bonification_jusqu_en_2016(
        simulateur, naissance, taux):
    """« Les bonifications de durée de services […] ne sont pas prises en compte pour le calcul
    de la durée d'assurance » de la surcote (annexe 3, article 10, II), des pensions prenant
    effet depuis le 1er janvier 2017 (décret n° 2011-290, article 25). Appelé deux ans, quarante
    ans d'assurance, 160 trimestres : parti en février 2016, un de plus par ses quatre mois de
    bonification, au-delà des 160 d'où la CNIEG compte la surcote (circulaire n° 2024-04, § 2),
    soit 1,25 % ; en février 2019, la bonification ne compte plus, et il n'en a aucun."""
    sans = dict.fromkeys(range(naissance + 21, naissance + 27), "sans_activite")
    pensions = _pensions(simulateur, [(PRIVE, naissance + 18), ("agent_ieg", 1992)],
                         {naissance + 19: APPEL, naissance + 20: APPEL, **sans},
                         naissance=naissance)
    assert f"taux {taux:.3f}%" in pensions["ieg"]


def test_avant_2008_ces_deux_mois_n_ouvrent_pas_le_droit(simulateur):
    """Les quinze ans se comptent sur les services « non majorés » (annexe 3 de 1946, article
    1er, paragraphe 5) : appelé en 1965, agent de 1966 à octobre 1979, quatorze ans et dix
    mois, quinze ans avec la majoration. Parti en février 2006, l'année reste au régime
    général : trente ans, 1979 comprise, dont deux mois au salaire moyen valident les quatre
    trimestres (R. 351-9) ; 120 des 154 trimestres, et les IEG paient les 34 autres."""
    pensions = _pensions(simulateur, [(PRIVE, 1963), ("agent_ieg", 1966),
                                      (PRIVE, 1979 + 10 / 12)], {1965: APPEL},
                         naissance=1945, liquidation=61.0)
    assert "ieg" not in pensions
    assert "× 154/154, dont 34 trimestres en pension de coordination" in pensions["regime_general"]


def test_depuis_2008_un_an_aux_ieg_suffit_meme_a_qui_est_parti_avant(simulateur):
    """« Une durée minimale d'affiliation d'un an », « lorsque la cessation d'affiliation est
    antérieure au 1er juillet 2008 » aussi, le reliquat de cotisations rendu (annexe 3, article
    1er) : appelé en 1983, agent de 1984 à 1996, quatorze ans et les deux mois de l'appel ;
    trente ans au régime général."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("agent_ieg", 1984), (PRIVE, 1997)],
                         {1983: APPEL})
    assert "× 57/168" in pensions["ieg"]
    assert "× 120/169" in pensions["regime_general"]


def test_les_mines_le_comptent(simulateur):
    """Mineur de 2000 à 2025 : vingt-six ans et un an ; dix-sept au régime général."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("mineur", 2000)], {1984: APPEL})
    assert pensions["mines"].startswith("108.00 trimestres")
    assert "× 68/169" in pensions["regime_general"]


def test_au_plafond_des_mines_l_annee_reste_au_regime_general(simulateur):
    """Cent vingt trimestres au plus, hors ceux d'avant cinquante-cinq ans (décret
    n° 46-2769, article 136) : mineur de 1995 à 2025, dont vingt-deux ans avant 2017."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("mineur", 1995)], {1984: APPEL})
    assert pensions["mines"].startswith("120.00 trimestres")
    assert "× 52/169" in pensions["regime_general"]


def test_avant_cinquante_cinq_ans_l_annee_passe_le_plafond_des_mines(simulateur):
    """Mineur de 1984 à 2025, trente-trois ans avant ses cinquante-cinq : les cent vingt
    trimestres sont passés, et l'année de 1983 s'y ajoute."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("mineur", 1984)], {1983: APPEL})
    sans = _pensions(simulateur, [(PRIVE, 1982), ("mineur", 1984)], {1983: "sans_activite"})
    avec, reference = (float(p["mines"].split()[0]) for p in (pensions, sans))
    assert avec == reference + 4


def test_au_maximum_l_annee_reste_au_regime_general(simulateur):
    """Conducteur de train de 1986 à 2025, 160 trimestres pour 158 requis : rien à y gagner."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("agent_sncf_conduite", 1986)], {1984: APPEL})
    assert "× 158/158" in pensions["sncf"]
    assert "× 16/169" in pensions["regime_general"]


def test_la_pension_de_l_etat_passe_avant(simulateur):
    """Appelé en 1983, conducteur de 1984 à 1999, à l'État de 2000 à 2025 : « sauf si
    l'intéressé justifie d'un droit à pension au titre du code des pensions ». Seize ans de
    conduite, et treize trimestres de plus."""
    pensions = _pensions(simulateur,
                         [(PRIVE, 1982), ("agent_sncf_conduite", 1984), (ETAT, 2000)], {1983: APPEL})
    assert "× 77/158" in pensions["sncf"]
    assert "× 108/169" in pensions["fonction_publique_etat"]


@pytest.mark.parametrize("appel, premier, second, trimestres", [
    # Appelé avant d'entrer aux IEG, ou en fonctions.
    (1983, "agent_ieg", ETAT, {"ieg": 69, "fonction_publique_etat": 104}),
    (1987, "agent_ieg", ETAT, {"ieg": 65, "fonction_publique_etat": 104}),
    (1983, "agent_ieg", TERRITORIAL, {"ieg": 69, "cnracl": 104}),
    # L'État d'abord.
    (1983, ETAT, "agent_ieg", {"fonction_publique_etat": 68, "ieg": 104})])
def test_l_electricien_garde_l_annee_quand_il_passe_a_la_fonction_publique(
        simulateur, appel, premier, second, trimestres):
    """« Lorsque l'agent a été affilié successivement ou alternativement à plusieurs régimes
    spéciaux, la validation des périodes précitées incombe au premier régime spécial
    d'affiliation qui suit la période en cause » (annexe 3, article 3), « Fonction publique,
    SNCF, RATP, etc. » (CNIEG, « Service national ») : seize ans, puis vingt-six."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), (premier, 1984), (second, 2000)],
                         {appel: APPEL})
    for regime, attendus in trimestres.items():
        assert f"× {attendus}/" in pensions[regime]


@pytest.mark.parametrize("ailleurs, regime", [
    (ETAT, "fonction_publique_etat"), (TERRITORIAL, "cnracl"), ("ouvrier_etat", "fspoeie"),
    ("agent_sncf", "sncf")])
def test_l_electricien_appele_en_fonctions_laisse_l_annee_au_regime_qui_suit(
        simulateur, ailleurs, regime):
    """« Au premier régime spécial d'affiliation qui suit la période en cause » (annexe 3,
    article 3), et non à celui qui la précède : agent en 1983, appelé en 1984, quinze ans
    ailleurs, revenu en 2000 ; vingt-sept ans aux IEG, 108 trimestres, et seize ailleurs, 64."""
    pensions = _pensions(simulateur, [("agent_ieg", 1983), (ailleurs, 1985), ("agent_ieg", 2000)],
                         {1984: APPEL})
    assert "× 108/" in pensions["ieg"]
    assert "× 64/" in pensions[regime]


@pytest.mark.parametrize("metiers, appel, premier, second", [
    ([("agent_ieg", 1983), (ETAT, 1985.5), ("agent_ieg", 2007)], 1984,
     "ieg", "fonction_publique_etat"),
    ([("agent_ieg", 1983), ("ouvrier_etat", 1985.5), ("agent_ieg", 2007)], 1984,
     "ieg", "fspoeie"),
    ([(PRIVE, 1982), ("agent_sncf", 1984), ("agent_ieg", 1984.5), ("agent_sncf", 2000)], 1983,
     "sncf", "ieg")])
def test_le_premier_d_apres_se_lit_au_mois(simulateur, metiers, appel, premier, second):
    """Entré dans un régime en janvier et dans l'autre en juillet de la même année, « le premier
    régime spécial d'affiliation qui suit » est celui de janvier."""
    avec = _pensions(simulateur, metiers, {appel: APPEL})
    sans = _pensions(simulateur, metiers, {appel: "sans_activite"})
    assert _trimestres(avec[premier]) >= _trimestres(sans[premier]) + 4
    assert _trimestres(avec[second]) == _trimestres(sans[second])


def test_sans_pension_de_l_etat_le_regime_special_le_prend(simulateur):
    """Appelé en 1985 alors qu'il était à l'État, parti avant quinze ans : rétabli au
    régime général, 1984 et 1986 à 1994, et la SNCF compte l'année du service avec les
    trente et une de conduite, et les vingt trimestres qu'elles ajoutent."""
    pensions = _pensions(simulateur, [(ETAT, 1984), ("agent_sncf_conduite", 1995)], {1985: APPEL})
    assert "fonction_publique_etat" not in pensions
    assert "× 148/158" in pensions["sncf"]
    assert "× 40/169" in pensions["regime_general"]


@pytest.mark.parametrize("premier, second, gagnant", [
    ("agent_ieg", "agent_sncf", "ieg"), ("agent_sncf", "agent_ieg", "sncf"),
    ("ouvrier_etat", "agent_sncf", "fspoeie"), ("agent_sncf", "ouvrier_etat", "sncf")])
def test_de_deux_regimes_speciaux_le_premier_d_apres(simulateur, premier, second, gagnant):
    """« La validation […] incombe au premier régime spécial d'affiliation qui suit »
    (IEG, annexe 3, article 3) : seize ans, puis vingt-six ; quatre trimestres de service, et
    aux IEG un cinquième, leur bonification d'un sixième."""
    regimes = {"agent_ieg": "ieg", "agent_sncf": "sncf", "ouvrier_etat": "fspoeie"}
    pensions = _pensions(simulateur, [(PRIVE, 1982), (premier, 1984), (second, 2000)],
                         {1983: APPEL})
    trimestres = {premier: 64, second: 104}
    for statut, attendus in trimestres.items():
        if regimes[statut] == gagnant:
            attendus += 5 if gagnant == "ieg" else 4
        assert f"× {attendus}/" in pensions[regimes[statut]]


def test_le_service_fait_a_la_sncf_y_reste(simulateur):
    """Appelé en 1987, déjà agent, puis aux industries électriques : seize ans, dont quinze de
    conduite, qui en ajoutent douze trimestres."""
    pensions = _pensions(simulateur, [("agent_sncf_conduite", 1984), ("agent_ieg", 2000)],
                         {1987: APPEL})
    assert "× 76/158" in pensions["sncf"]
    assert "× 104/" in pensions["ieg"]


def test_le_chemin_de_fer_secondaire_ne_le_prend_pas(simulateur):
    """Né en 1925, appelé en 1946, agent du réseau de 1950 à 1985 : le temps du service
    légal ne compte que « lorsque l'agent a appartenu au personnel du réseau avant la
    date de son incorporation »."""
    metiers = [(PRIVE, 1945), ("agent_chemins_fer_secondaires", 1950)]
    options = {"naissance": 1925, "liquidation": 61.0}
    avec = _pensions(simulateur, metiers, {1946: APPEL}, **options)
    sans = _pensions(simulateur, metiers, {1946: "sans_activite"}, **options)
    assert avec["chemins_fer_secondaires"] == sans["chemins_fer_secondaires"]


@pytest.mark.parametrize("depart, compte", [(1992, True), (1980, False)])
def test_avant_2008_les_clercs_exigent_trente_ans(simulateur, depart, compte):
    """« S'il s'agit d'une période de service national légal, l'assuré devra en outre être
    resté trente ans dans la profession » (décret n° 90-1215, article 90, 4°, jusqu'au 23
    août 2008) : né en 1938, appelé en 1959, clerc de 1960 à 1991, trente-deux ans, ou à
    1979, vingt ; parti en 2003."""
    metiers = [(PRIVE, 1958), ("clerc_de_notaire", 1960), (PRIVE, depart)]
    options = {"naissance": 1938, "liquidation": 65.0}
    pensions = _pensions(simulateur, metiers, {1959: APPEL}, **options)
    attendus = 4 * (depart - 1960) + (4 if compte else 0)
    assert f"× {attendus}/" in pensions["crpcen"]


def test_avant_2008_le_clerc_doit_l_etre_des_son_retour(simulateur):
    """« Ou affilié à la C.R.P.C.E.N. au titre de sa première activité postérieurement » :
    appelé en 1959, salarié deux ans, clerc de 1962 à 1993."""
    metiers = [(PRIVE, 1958), ("clerc_de_notaire", 1962), (PRIVE, 1994)]
    pensions = _pensions(simulateur, metiers, {1959: APPEL}, naissance=1938, liquidation=65.0)
    assert "× 128/" in pensions["crpcen"]


@pytest.mark.parametrize("depart, trimestres", [(1974, 56), (1976, 68)])
def test_avant_2002_les_mines_exigent_soixante_trimestres(simulateur, depart, trimestres):
    """« Les assurés ne justifiant pas de soixante trimestres » n'ont le service qu'« en cas
    d'affiliation préalable » (décret n° 46-2769, article 132, 6°, jusqu'en 2002) : né en
    1938, appelé en 1959, mineur quatorze ans, puis seize, parti en 2001."""
    metiers = [(PRIVE, 1958), ("mineur", 1960), (PRIVE, depart)]
    pensions = _pensions(simulateur, metiers, {1959: APPEL}, naissance=1938, liquidation=63.0)
    assert pensions["mines"].startswith(f"{trimestres}.00 trimestres")


def test_un_regime_complementaire_du_prive_ne_retient_pas_l_annee(simulateur):
    """Le pilote de ligne relève du régime général et de la CRPN, qui n'est pas un régime de
    base : appelé en 1984, le conducteur de la SNCF depuis 1995 y compte l'année, avec trente et
    une de conduite et vingt trimestres de plus."""
    pensions = _pensions(simulateur, [("personnel_navigant", 1982), ("agent_sncf_conduite", 1995)],
                         {1984: APPEL})
    assert "× 148/158" in pensions["sncf"]


def test_l_annee_du_cheminot_ne_va_pas_au_fonds_des_ouvriers(simulateur):
    """Appelé en 1987, conducteur de la SNCF, ouvrier de l'État depuis 2000 : son régime la garde,
    seize ans, dont quinze de conduite, qui en ajoutent douze trimestres."""
    pensions = _pensions(simulateur, [("agent_sncf_conduite", 1984), ("ouvrier_etat", 2000)],
                         {1987: APPEL})
    assert "× 76/158" in pensions["sncf"]
    assert "× 104/" in pensions["fspoeie"]


@pytest.mark.parametrize("motif", ["maladie", "accident_travail", APPEL, "chomage_indemnise"])
def test_les_mines_comptent_les_periodes_de_l_article_132(simulateur, motif):
    """Mineur de 2000 à 2025, une année sans travail en 2005 : le décret n° 46-2769,
    article 132, 2°, 4° et 6°, la compte ; l'année sans activité, non."""
    metiers = [(PRIVE, 1982), ("mineur", 2000)]
    avec = _pensions(simulateur, metiers, {2005: motif})["mines"]
    sans = _pensions(simulateur, metiers, {2005: "sans_activite"})["mines"]
    assert float(avec.split()[0]) == float(sans.split()[0]) + 4


# -- deux départs, de part et d'autre d'un texte ------------------------------------

@pytest.mark.parametrize("statut, regime, naissance, entree, trimestres, general", [
    ("agent_sncf", "sncf", 1945, 1970, 120, 28), ("agent_ratp", "ratp", 1945, 1970, 140, 28)])
def test_la_pension_partie_avant_la_regle_laisse_l_annee_au_regime_general(
        simulateur, statut, regime, naissance, entree, trimestres, general):
    """Parti de la SNCF ou de la RATP en février 2000, trente ans, avant la lettre du 3 mai
    2002, et au tableau B de la RATP cinq ans de plus, un cinquième ; la pension du régime
    général, en 2005, compte l'année de 1967 que l'autre n'a pas : 1963 à 1969, sept ans."""
    pensions = _pensions(simulateur, [(PRIVE, 1963), (statut, entree)], {1967: APPEL},
                         naissance=naissance, liquidation=55.1)
    assert f"× {trimestres}/150" in pensions[regime]
    assert f"× {general}/154" in pensions["regime_general"]


def test_le_clerc_parti_sans_ses_trente_ans_laisse_l_annee_au_regime_general(simulateur):
    """Né en 1949, clerc de 1980 à 2004, pension de la CRPCEN en 2004, vingt-quatre ans : il
    en fallait trente. Le régime général, en 2009, garde 1967 à 1979, treize ans."""
    pensions = _pensions(simulateur, [(PRIVE, 1967), ("clerc_de_notaire", 1980)],
                         {1969: APPEL}, naissance=1949, liquidation=55.1)
    assert "× 96/150" in pensions["crpcen"]
    assert "× 52/161" in pensions["regime_general"]


def test_le_mineur_parti_sans_ses_quinze_ans_laisse_l_annee_au_regime_general(simulateur):
    """Né en 1946, mineur quatorze ans, de 1970 à 1983, pension des mines en 2001 : elle
    demandait quinze ans ; le régime général, en 2006, garde les sept ans d'avant et les
    dix-sept d'après, vingt-quatre."""
    pensions = _pensions(simulateur, [(PRIVE, 1963), ("mineur", 1970), (PRIVE, 1984)],
                         {1967: APPEL}, naissance=1946, liquidation=55.1)
    assert pensions["mines"].startswith("56.00 trimestres")
    assert "× 96/156" in pensions["regime_general"]


def test_le_maximum_se_lit_au_depart_de_chaque_pension(simulateur):
    """Engagé de 1964 à la fin de juin 2001, trente-sept ans et demi, et la bonification du
    cinquième, quatre ans et demi à cet âge : quarante-deux ans, pour quarante au plus (code
    des pensions, L. 12, i, et L. 13). L'appel de 1963 n'y ajoute rien, et le régime général,
    en 2006, le garde avec 1962."""
    pensions = _pensions(simulateur, [(PRIVE, 1962), ("militaire", 1964)], {1963: APPEL},
                         naissance=1946, liquidation=55.5)
    assert "× 168/150, taux maximum 80% atteint" in pensions["fonction_publique_etat"]
    assert "× 8/156" in pensions["regime_general"]


# -- les plafonds de durée ----------------------------------------------------------

def test_a_vingt_cinq_annuites_le_marin_d_avant_cinquante_cinq_ans_n_y_gagne_rien(simulateur):
    """Né en 1961, marin de 1986 à la mi-2012, vingt-six ans et demi, parti à cinquante et
    un ans et demi : « vingt-cinq annuités » au plus avant cinquante-cinq ans (code des
    pensions des marins, R. 13). 1978 à 1985 restent au régime général, huit ans."""
    pensions = _pensions(simulateur, [(PRIVE, 1978), ("marin", 1986)], {1984: APPEL},
                         naissance=1961, liquidation=51.5)
    assert "× 100/150" in pensions["marins"]
    assert "× 32/168" in pensions["regime_general"]


@pytest.mark.parametrize("entree, interruptions, trimestres, general", [
    # Trente ans avant 55 ans, dont un de maladie, et l'année de 1984.
    (1987, {1984: APPEL, 2000: "maladie"}, 124, 16),
    # Vingt-neuf ans avant 55 ans : les deux années, ensemble, passent les cent vingt.
    (1988, {1984: APPEL, 1985: APPEL}, 124, 16),
    # Vingt-neuf ans de mine : l'année d'éducation n'est pas de la durée des mines.
    (1996, {1984: APPEL, 2000: "education_enfant"}, 120, 52),
    # Vingt-sept ans de mine, et l'année de 1984.
    (1995, {1984: APPEL, **dict.fromkeys(range(2000, 2004), "education_enfant")}, 112, 48)])
def test_le_plafond_des_mines_se_compte_comme_la_pension(
        simulateur, entree, interruptions, trimestres, general):
    """« Cent-vingt ; toutefois, pour les affiliés qui ont réalisé cette durée avant l'âge de
    cinquante-cinq ans, les trimestres accomplis postérieurement sont pris en compte jusqu'à
    ce que cet âge soit atteint » (décret n° 46-2769, article 136) : né en 1962, mineur
    jusqu'en 2025, 55 ans en 2017."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), ("mineur", entree)], interruptions,
                         enfants=1)
    assert pensions["mines"].startswith(f"{trimestres}.00 trimestres")
    assert f"× {general}/169" in pensions["regime_general"]


def test_avant_1993_les_mines_comptent_le_chomage(simulateur):
    """« Les périodes pendant lesquelles l'affilié […] s'est trouvé en chômage involontaire
    constaté » (article 166, f) : né en 1935, mineur de 1955 à 1989, trente-cinq ans, parti
    en 1990."""
    pensions = _pensions(simulateur, [("mineur", 1955)], {1980: "chomage_indemnise"},
                         naissance=1935, liquidation=55.0)
    assert pensions["mines"].startswith("140.00")


# -- le jour des textes ---------------------------------------------------------------

@pytest.mark.parametrize("liquidation, trimestres", [(60.4, 80), (60.7, 84)])
def test_les_clercs_exigent_trente_ans_jusqu_au_24_aout_2008(
        simulateur, liquidation, trimestres):
    """Né en janvier 1948, clerc de 1980 à 1999, vingt ans : parti en juin ou en octobre
    2008 (décret n° 90-1215, article 90, rédactions du 30 décembre 1990 et du 24 août 2008)."""
    pensions = _pensions(simulateur, [(PRIVE, 1967), ("clerc_de_notaire", 1980), (PRIVE, 2000)],
                         {1969: APPEL}, naissance=1948, liquidation=liquidation)
    assert f"× {trimestres}/" in pensions["crpcen"]


def test_le_statut_de_1946_compte_le_service_des_electriciens(simulateur):
    """Le paragraphe 3 de l'annexe 3 vaut depuis le 1er juin 1946, bien avant la lettre de
    2002 : né en 1927, appelé en 1947, agent vingt-deux ans, de 1948 à 1969, parti en 1987 ;
    quatre-vingt-douze trimestres, et deux mois."""
    metiers = [(PRIVE, 1945), ("agent_ieg", 1948), (PRIVE, 1970)]
    avec = _pensions(simulateur, metiers, {1947: APPEL}, naissance=1927, liquidation=60.0)
    assert _trimestres(avec["ieg"]) == pytest.approx(92.67, abs=0.01)


# -- l'année qui ouvre le droit ---------------------------------------------------------

@pytest.mark.parametrize("statut, regime, entree, trimestres", [
    ("agent_ieg", "ieg", 1984, 61), ("personnel_opera", "opera_de_paris", 1984, 60),
    ("personnel_comedie_francaise", "comedie_francaise", 1984, 60),
    ("agent_banque_de_france", "banque_de_france", 1995, 60)])
def test_l_annee_ouvre_le_droit_quand_le_reglement_le_dit(
        simulateur, statut, regime, entree, trimestres):
    """Appelé en 1983, agent quatorze ans, parti fin 1997, ou fin 2008 de la Banque de France :
    l'année « s'ajoutera à ces derniers pour l'établissement du droit aux prestations » (IEG,
    annexe 3, article 1er, paragraphe 3) ; « sont assimilés aux services effectifs pour le
    calcul de la durée de quinze années […] les services militaires » (Opéra, article 6, III) ;
    « quinze années de services civils effectifs […] et de services militaires »
    (Comédie-Française, article 6) ; « périodes de services effectifs » (Banque de France,
    article 8). Quinze ans, 60 trimestres, un de plus aux IEG par leur bonification, et
    vingt-neuf ans au régime général, 116."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), (statut, entree), (PRIVE, entree + 14)],
                         {1983: APPEL})
    assert f"× {trimestres}/" in pensions[regime]
    assert "× 116/169" in pensions["regime_general"]


@pytest.mark.parametrize("statut, regime", [("agent_sncf", "sncf"), ("agent_ratp", "ratp")])
def test_l_annee_n_ouvre_pas_le_droit_a_la_sncf_ni_a_la_ratp(simulateur, statut, regime):
    """Les quinze ans de l'agent parti avant juillet 2008 sont « dans l'entreprise » (SNCF,
    réponse à la question écrite n° 2213, JO du 4 mai 1998), « accomplis à la régie » (RATP,
    décret n° 2008-637, article 6) : quatorze ans, et l'année reste au régime général, qui en a
    120 trimestres sur 169 ; l'entreprise paie les 49 autres, sans pension de son régime."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), (statut, 1984), (PRIVE, 1998)],
                         {1983: APPEL})
    assert regime not in pensions
    assert "× 169/169, dont 49 trimestres en pension de coordination" in pensions["regime_general"]


def test_l_annee_n_ouvre_pas_le_droit_a_la_seita(simulateur):
    """« Quinze années de services effectifs au S.E.I.T.A. » (décret n° 62-766, article 112) :
    à quatorze, l'agent est rétabli au régime général, l'année avec les autres."""
    metiers = [(PRIVE, 1982), ("agent_seita", 1984), (PRIVE, 1998)]
    trou = dict.fromkeys(range(2000, 2010), "sans_activite")
    pensions = _pensions(simulateur, metiers, {1983: APPEL, **trou})
    assert "seita" not in pensions
    assert "× 136/169" in pensions["regime_general"]


@pytest.mark.parametrize("entree, sortie, appel, liquidation", [
    (1986, 2010, 1984, 51.0), (1986, 2000, 1984, 55.1)])
def test_l_annee_compte_dans_les_services_qui_ouvrent_la_pension_du_marin(
        simulateur, entree, sortie, appel, liquidation):
    """« Vingt-cinq années de services accomplis dans les conditions indiquées aux articles
    L. 10 à L. 13 » ouvrent la pension à cinquante ans, quinze à cinquante-cinq (code des
    pensions des marins, R. 2 et R. 3) : vingt-quatre ans et l'appel, quatorze et l'appel. Le
    régime général ne part que plus tard."""
    metiers = [(PRIVE, 1980), ("marin", entree), (PRIVE, sortie)]
    options = {"naissance": 1961, "liquidation": liquidation}
    avec = _pensions(simulateur, metiers, {appel: APPEL}, **options)
    sans = _pensions(simulateur, metiers, {appel: "sans_activite"}, **options)
    assert f"× {4 * (sortie - entree + 1)}/150" in avec["marins"]
    assert "servie à partir" in avec["regime_general"]
    assert "servie à partir" not in sans["regime_general"]


@pytest.mark.parametrize("motif, porte", [(APPEL, True), ("sans_activite", False)])
def test_l_annee_est_un_service_valable_pour_le_minimum_de_la_sncf(simulateur, motif, porte):
    """« Vingt-cinq années de services valables pour la retraite » ouvrent la pension
    d'ancienneté (décret n° 2008-639, article 1er), que l'article 15 porte au minimum : né en
    1955, agent de 1986 à 2009, vingt-quatre ans, au tiers du salaire moyen, et l'appel."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1955, sexe="H", jour_naissance=15, age_liquidation=55.0,
        metiers=[Metier(affiliation=PRIVE, age_debut=18.0),
                 Metier(affiliation="agent_sncf", age_debut=31.0, niveau_salaire=0.3)],
        macro=simulateur.macro, interruptions={1976: motif})
    assert ("porté au minimum de pension" in _details(simulateur, carriere)["sncf"]) is porte


# -- le régime qui ne pensionnera pas ne retient pas l'année -----------------------------

@pytest.mark.parametrize("metiers, appel, options, attendus", [
    # Onze ans de services à la CANSSM, qui en demande quinze.
    ([("agent_statutaire_canssm", 1972), ("agent_ieg", 1984)], 1974,
     {"naissance": 1954, "liquidation": 62.0}, {"ieg": 133}),
    # Le régime de la CCI de Paris, repris par le régime général en 2006.
    ([("agent_cci_paris", 1980), ("agent_sncf", 1990)], 1983, {}, {"sncf": 148}),
    # Quatre ans à la SEITA.
    ([("agent_seita", 1979), ("agent_sncf", 1996)], 1982, {"naissance": 1960}, {"sncf": 116}),
    # Neuf ans à la SNCF, partis avant 2008.
    ([("agent_sncf", 1980), ("agent_ieg", 1990)], 1983, {}, {"ieg": 149})])
def test_l_annee_faite_dans_un_regime_sans_pension_va_au_suivant(
        simulateur, metiers, appel, options, attendus):
    """« Dès lors qu'une pension peut être liquidée au titre dudit régime » : quatre trimestres
    de plus, cinq aux IEG, qui bonifient l'année."""
    interruptions = {appel: APPEL}
    if metiers[0][0] == "agent_seita":
        interruptions |= dict.fromkeys(range(1984, 1996), "sans_activite")
    pensions = _pensions(simulateur, metiers, interruptions, **options)
    for regime, trimestres in attendus.items():
        assert f"× {trimestres}/" in pensions[regime]


@pytest.mark.parametrize("statut, entree, sortie", [
    ("agent_statutaire_canssm", 1984, 1995), ("agent_cci_paris", 1984, 2000)])
def test_sans_autre_regime_l_annee_suit_les_autres_au_regime_general(
        simulateur, statut, entree, sortie):
    """Appelé en 1987, onze ans à la CANSSM, ou à la CCI de Paris avant 2006 : le régime
    général compte 1982 à 2025, sauf onze ans sans activité, trente-trois ans."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), (statut, entree), (PRIVE, sortie)],
                         {1987: APPEL, **dict.fromkeys(range(2001, 2012), "sans_activite")})
    assert "× 132/169" in pensions["regime_general"]


def test_au_releve_l_annee_d_appel_ne_cree_pas_une_pension_des_mines(simulateur):
    """L'année d'appel lue sous le statut du mineur, qui n'a jamais été à la mine : la SNCF,
    premier régime spécial d'après, la compte avec ses vingt-deux ans."""
    def annee(an, statut, motif="emploi"):
        return {"annee": an, "affiliation": statut, "trimestres": 4, "type_periode": motif,
                "revenu": 20_000.0 if motif == "emploi" else 0.0}
    carriere = Carriere.depuis_releve(
        annee_naissance=1962, sexe="H", age_liquidation=64.0, macro=simulateur.macro,
        releve=[annee(1982, PRIVE), annee(1983, "mineur", APPEL),
                *(annee(an, "agent_sncf") for an in range(1984, 2006)),
                *(annee(an, PRIVE) for an in range(2006, 2026))])
    pensions = _details(simulateur, carriere)
    assert "mines" not in pensions
    assert "× 92/" in pensions["sncf"]


# -- qui était déjà affilié, et combien de temps ------------------------------------------

@pytest.mark.parametrize("statut, regime, naissance, liquidation, annees, trimestres, general", [
    # Clerc en 1965 et 1966, salarié à l'appel de 1969, clerc de 1980 à 2003 : vingt-six ans.
    ("clerc_de_notaire", "crpcen", 1944, 60.1, (1965, 1967, 1969, 1980), 104, 52),
    # Mineur en 1955 et 1956, salarié à l'appel de 1958, mineur de 1980 à 1991 : quatorze ans.
    ("mineur", "mines", 1937, 55.1, (1955, 1957, 1958, 1980), 56, 92)])
def test_l_ancien_affilie_n_est_pas_affilie_au_moment_de_son_appel(
        simulateur, statut, regime, naissance, liquidation, annees, trimestres, general):
    """« Affilié à la C.R.P.C.E.N. au moment de son appel sous les drapeaux », ou « au titre de
    sa première activité postérieurement » et trente ans dans la profession (décret
    n° 90-1215, article 90, 4°) ; « occupés dans une exploitation minière […] au moment de leur
    départ sous les drapeaux », ou quinze ans de travail (décret n° 46-2769, article 166)."""
    entree, depart, appel, retour = annees
    pensions = _pensions(simulateur, [(statut, entree), (PRIVE, depart), (statut, retour)],
                         {appel: APPEL}, naissance=naissance, liquidation=liquidation)
    assert _trimestres(pensions[regime]) == trimestres
    assert _trimestres(pensions["regime_general"]) == general


@pytest.mark.parametrize("statut, regime, naissance, liquidation, annees, trimestres", [
    ("clerc_de_notaire", "crpcen", 1944, 60.1, (1965, 1969, 1980), 116),
    ("mineur", "mines", 1937, 55.1, (1956, 1958, 1980), 60)])
def test_l_affilie_a_la_veille_de_son_appel_compte_l_annee(
        simulateur, statut, regime, naissance, liquidation, annees, trimestres):
    """Les mêmes, appelés de l'étude ou de la mine : clerc de 1965 à 1968, appelé en 1969,
    clerc de 1980 à 2003, vingt-huit ans et l'appel ; mineur en 1956 et 1957, appelé en 1958,
    mineur de 1980 à 1991, quatorze ans et l'appel."""
    entree, appel, retour = annees
    pensions = _pensions(simulateur, [(statut, entree), (PRIVE, appel), (statut, retour)],
                         {appel: APPEL}, naissance=naissance, liquidation=liquidation)
    assert _trimestres(pensions[regime]) == trimestres


def test_de_1993_a_2002_l_ancien_mineur_compte_l_annee(simulateur):
    """« Qu'en cas d'affiliation préalable audit régime » (article 132, 6°, de 1993 à 2002) :
    né en 1941, mineur en 1959 et 1960, salarié à l'appel de 1962, mineur de 1984 à 1995,
    parti en 1996, quatorze ans et l'appel."""
    pensions = _pensions(simulateur, [("mineur", 1959), (PRIVE, 1961), ("mineur", 1984)],
                         {1962: APPEL}, naissance=1941, liquidation=55.1)
    assert _trimestres(pensions["mines"]) == 60


def test_les_soixante_trimestres_valides_aux_mines_comptent_la_maladie(simulateur):
    """« Soixante trimestres validés au titre du présent régime » (article 132, 6°), maladie
    comprise (2°) : né en 1943, mineur de 1968 à 1982, malade en 1975, quinze ans, et l'appel
    de 1964."""
    pensions = _pensions(simulateur, [(PRIVE, 1962), ("mineur", 1968), (PRIVE, 1983)],
                         {1964: APPEL, 1975: "maladie"}, naissance=1943, liquidation=55.1)
    assert _trimestres(pensions["mines"]) == 64


def test_le_clerc_malade_reste_dans_la_profession(simulateur):
    """« Resté trente ans dans la profession » (article 90, 4°) : né en 1948, appelé en 1970,
    clerc de 1971 à 2000, trente ans dont un de maladie, parti en février 2008."""
    metiers = [(PRIVE, 1966), ("clerc_de_notaire", 1971), (PRIVE, 2001)]
    options = {"naissance": 1948, "liquidation": 60.1}
    avec = _pensions(simulateur, metiers, {1970: APPEL, 1990: "maladie"}, **options)
    sans = _pensions(simulateur, metiers, {1970: "sans_activite", 1990: "maladie"}, **options)
    assert _trimestres(avec["crpcen"]) == _trimestres(sans["crpcen"]) + 4


@pytest.mark.parametrize("regime, metiers, appel, options, trimestres", [
    # Clerc jusqu'en août 1968, salarié à l'appel, clerc de 1971 à 1989, parti en juillet 2008 :
    # vingt et un ans et huit mois, 86 trimestres et soixante jours, qui en font un de plus.
    ("crpcen", [("clerc_de_notaire", 1966), (PRIVE, 1968 + 8 / 12), ("clerc_de_notaire", 1971),
                (PRIVE, 1990)], 1969, {"naissance": 1948, "liquidation": 60.4}, 87),
    # Mineur jusqu'en août 1954, deux trimestres, salarié à l'appel, mineur de 1957 à 1967.
    ("mines", [("mineur", 1952), (PRIVE, 1954 + 8 / 12), ("mineur", 1957), (PRIVE, 1968)], 1955,
     {"naissance": 1935, "liquidation": 55.0}, 54),
    # Salarié quatre mois à son retour, puis clerc de mai 1967, deux trimestres, à 1999.
    ("crpcen", [(PRIVE, 1964), ("clerc_de_notaire", 1967 + 4 / 12), (PRIVE, 2000)], 1966,
     {"naissance": 1946, "liquidation": 61.4}, 130),
    # Clerc quatre mois à son retour, un trimestre, salarié jusqu'en décembre, clerc de 1968 à
    # 1999, et l'appel.
    ("crpcen", [(PRIVE, 1964), ("clerc_de_notaire", 1967), (PRIVE, 1967 + 4 / 12),
                ("clerc_de_notaire", 1968), (PRIVE, 2000)], 1966,
     {"naissance": 1946, "liquidation": 61.4}, 133)])
def test_le_metier_se_lit_au_mois_de_l_appel_et_du_retour(
        simulateur, regime, metiers, appel, options, trimestres):
    """« Affilié à la C.R.P.C.E.N. au moment de son appel », ou « au titre de sa première
    activité postérieurement » (article 90, 4°) ; « occupés dans une exploitation minière […]
    au moment de leur départ » (article 166, d)."""
    pensions = _pensions(simulateur, metiers, {appel: APPEL}, **options)
    assert _trimestres(pensions[regime]) == trimestres


@pytest.mark.parametrize("entree, interruptions, ouvert", [
    (1971, {1970: APPEL}, True), (1971, {1970: "sans_activite"}, False),
    (1970, {1980: "maladie"}, True), (1970, {1980: "sans_activite"}, False)])
def test_ces_annees_ouvrent_la_pension_du_mineur_a_cinquante_ans(
        simulateur, entree, interruptions, ouvert):
    """« Tant pour l'ouverture du droit que pour le calcul de la pension » (décret n° 46-2769,
    article 132) : l'âge est abaissé à qui a « 120 trimestres ou plus de services miniers et
    assimilés » (COR, rapport annuel de juin 2024, fiche du régime des mines). Né en 1950,
    mineur jusqu'en 1999, vingt-neuf ans de travail et une année d'appel ou de maladie."""
    carriere = _carriere(simulateur, [(PRIVE, 1968), ("mineur", entree)], interruptions,
                         naissance=1950, liquidation=50.1)
    assert simulateur.scenario_actuel.calculer(carriere).liquidation_ouverte is ouvert


def test_avant_1993_le_chomage_du_mineur_n_est_pas_borne(simulateur):
    """« Les périodes pendant lesquelles l'affilié […] s'est trouvé en chômage involontaire
    constaté » (article 166, f), sans la limite du régime général : né en 1938, mineur en 1958,
    trois ans de chômage non indemnisé, parti en 1988, trente ans."""
    pensions = _pensions(simulateur, [(PRIVE, 1956), ("mineur", 1958)],
                         dict.fromkeys((1985, 1986, 1987), "chomage_non_indemnise"),
                         naissance=1938, liquidation=50.1)
    assert _trimestres(pensions["mines"]) == 120


def test_des_1947_les_mines_comptent_le_service(simulateur):
    """L'article 166, d, est du décret d'origine (Journal officiel du 3 décembre 1946) : né en
    1912, appelé en 1933, mineur de 1935 à 1966, trente-deux ans, et l'appel."""
    pensions = _pensions(simulateur, [(PRIVE, 1930), ("mineur", 1935)], {1933: APPEL},
                         naissance=1912, liquidation=55.1)
    assert _trimestres(pensions["mines"]) == 132


def test_le_marin_compte_le_service_des_avril_1968(simulateur):
    """L. 10 du code des pensions des marins est en vigueur le 31 mars 1968 : né en 1913,
    appelé en 1934, marin de 1936 à 1949, quatorze ans, parti le 1er avril 1968."""
    pensions = _pensions(simulateur, [(PRIVE, 1931), ("marin", 1936), (PRIVE, 1950)],
                         {1934: APPEL}, naissance=1913, liquidation=55 + 2 / 12)
    assert _trimestres(pensions["marins"]) == 60


def test_depuis_2008_l_annee_n_ouvre_plus_le_droit_a_l_opera(simulateur):
    """« Un an de services effectifs au théâtre » (décret n° 68-382, article 6, II), les
    services militaires n'étant assimilés que « pour le calcul de la pension » (III) : entré à
    l'Opéra en mai 2010, sorti en décembre, il n'y a pas droit. Ses huit mois, deux trimestres et
    soixante jours, en font trois."""
    pensions = _pensions(simulateur, [(PRIVE, 1981), ("personnel_opera", 2010 + 4 / 12),
                                      (PRIVE, 2011)], {1983: APPEL})
    assert _trimestres(pensions["opera_de_paris"]) == 3


# -- l'année rendue au droit commun à la date de sa pension ---------------------------------

def test_la_cci_reprise_par_le_regime_general_apres_un_premier_depart(simulateur):
    """Né en 1948, agent de la chambre de 1966 à 1979, appelé en 1973, salarié de 1980 à 1988,
    puis à la SNCF, parti en 2003 ; sa pension du régime général, en 2008, après la reprise
    de 2006, compte 1966 à 1988, vingt-trois ans."""
    pensions = _pensions(simulateur, [("agent_cci_paris", 1966), (PRIVE, 1980),
                                      ("agent_sncf", 1989)],
                         {1973: APPEL}, naissance=1948, liquidation=55.1)
    assert "× 92/160" in pensions["regime_general"]


def test_l_annee_d_un_regime_jamais_exerce_suit_les_annees_retablies(simulateur):
    """Né en 1954, appelé en 1972 sous le statut des IEG, où il n'a pas travaillé, quatorze ans
    à la RATP, quatorze à la SEITA, puis artisan : le régime général, qui reprend les années
    de la SEITA, compte l'appel, et non le régime des artisans : soixante trimestres, et les
    cinquante-six que paie la RATP."""
    pensions = _pensions(simulateur, [("agent_ieg", 1972), ("agent_ratp", 1973),
                                      ("agent_seita", 1987), ("artisan", 2001)],
                         {1972: APPEL}, naissance=1954, liquidation=55.1)
    assert "× 116/165, dont 56 trimestres en pension de coordination" in pensions["regime_general"]


def test_la_limite_d_age_des_ieg_compte_le_service(simulateur):
    """« 25 ans de service décomptés conformément au paragraphe 5 », « les services militaires
    effectifs » compris (IEG, annexe 3, articles 3 et 1er) : né en 1930, agent depuis 1961,
    vingt-quatre ans à cinquante-cinq ans, dont quinze de services actifs, et l'appel. Il est
    admis d'office à la retraite en février 1985 ; sans l'appel, un an de service plus tard."""
    metiers = [(PRIVE, 1948), ("agent_ieg", 1961)]
    options = {"naissance": 1930, "liquidation": 58.0, "actifs": 15}
    avec = _pensions(simulateur, metiers, {1951: APPEL}, **options)
    sans = _pensions(simulateur, metiers, {1951: "sans_activite"}, **options)
    assert "servie depuis le 1er février 1985" in avec["ieg"]
    assert "servie depuis le 1er janvier 1986" in sans["ieg"]


def test_les_services_s_arretent_a_cette_limite_d_age(simulateur):
    """Né en 1929, salarié de 1950 à 1960, deux ans exceptés, agent des IEG depuis 1961 :
    vingt-cinq ans, l'appel de 1951 compris, au 1er janvier 1985. Il n'a plus de services
    ensuite : trente-deux trimestres au régime général, cent onze aux IEG avec les deux mois de
    l'appel et les trente de quinze ans de services actifs, sept de moins que les cent cinquante
    de 1989, à 1,25 point chacun."""
    sans = dict.fromkeys((1952, 1953), "sans_activite")
    pensions = _pensions(simulateur, [(PRIVE, 1950), ("agent_ieg", 1961)], {1951: APPEL, **sans},
                         naissance=1929, liquidation=58.0, actifs=15)
    assert "servie depuis le 1er janvier 1985" in pensions["ieg"]
    assert "taux 41.250% × 32/150" in pensions["regime_general"]
