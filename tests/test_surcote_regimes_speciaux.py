"""Le taux et la limite de la surcote des régimes spéciaux réformés en 2008.

Les six décrets — SNCF (n° 2008-639, article 13, II), RATP (n° 2008-637,
article 24, II), IEG (annexe 3 du statut, article 10, II), CRPCEN
(n° 90-1215, article 85-1, II), Comédie-Française (n° 68-960, article 12,
III), Opéra (n° 68-382, article 14, III) — écrivent la même phrase : « Le
taux du coefficient de majoration est égal, par trimestre supplémentaire
dans la limite de vingt trimestres, à celui prévu pour les fonctionnaires de
l'Etat en application du III de l'article L. 14 du code des pensions civiles
et militaires de retraite ». Lu dans l'index LEGI le 3 novembre 2026 :

- le taux de L. 14, III, est de 0,75 % jusqu'au 18 décembre 2008, puis de
  1,25 % ; mais la loi n° 2008-1330 (article 89, III) n'applique le 1,25 %
  qu'« aux trimestres d'assurance cotisés et effectués à compter du
  1er janvier 2009 » : ceux du second semestre de 2008 gardent 0,75 % ;
- la limite de vingt trimestres tombe des pensions prenant effet depuis le
  1er janvier 2017, à la SNCF, à la RATP, aux IEG et à l'Opéra, et aussi à la
  CRPCEN et à la Comédie-Française, dont les décrets de septembre 2011 la
  suppriment à cette date (n° 2011-1112, articles 4 et 13 ; n° 2011-1134,
  articles 7 et 13), lus le 26 décembre 2026 ;
- les trimestres de surcote sont ceux « en sus » de la durée requise, « sans être
  inférieure à cent soixante trimestres » : du cent soixante et unième au plus
  tôt, lu le 26 décembre 2026 avec ce que publient la CNIEG, et le ministre du
  travail pour la SNCF ; déduit de la même phrase pour les quatre autres ;
- leur nombre est « arrondi à l'entier supérieur » dans les rédactions de 2008,
  et ne compte que « les trimestres entiers cotisés » pour ceux de 2009 et après.

Le modèle servait 0,75 % à tout trimestre de la SNCF de 2009 à 2017, 1,25 %
à ceux de 2008 des cinq autres, et aucune limite. Chaque cas est posé à la
main depuis ces textes : le nombre de trimestres de surcote à 0,75 % et à
1,25 %, d'où le coefficient que la pension doit porter ; le portage le
calcule, et le témoin du droit garde ce qu'il rend (``droit_et_fige``).
"""

from __future__ import annotations

import re
import shutil

import pytest

from retraite_notionnelle import pont
from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, ouvrir

#: Le cas : le statut, le régime, l'année et le mois de naissance (le 1er du
#: mois), l'âge au premier emploi, l'âge du départ demandé ; puis les
#: trimestres de surcote que le texte compte à 0,75 % et à 1,25 %.
CAS = {
    # Né en janvier 1951, l'agent de conduite part à sa limite d'âge, en
    # janvier 2016 : vingt trimestres depuis ses soixante ans, en janvier
    # 2011, tous au taux de 2009. Le modèle servait 0,75 % (1,15).
    "sncf_1951": ("agent_sncf_conduite", "sncf", 1951, 1, 20, 65.0, 0, 20),
    # Né en juillet 1948, sa limite d'âge l'arrête en juillet 2013 : vingt
    # trimestres depuis juillet 2008, dont deux en 2008. Le modèle : 1,15.
    "sncf_1948": ("agent_sncf", "sncf", 1948, 7, 20, 68.0, 2, 18),
    # Nés en janvier 1945, partis à soixante-quatre ans en janvier 2009 :
    # les deux trimestres du second semestre de 2008, à 0,75 %. Le modèle
    # servait 1,25 % à la RATP et à la CRPCEN. À la conduite et au tableau B,
    # la limite d'âge était alors de soixante ans.
    "sncf_1945": ("agent_sncf", "sncf", 1945, 1, 21, 64.0, 2, 0),
    "ratp_1945": ("agent_ratp_sedentaire", "ratp", 1945, 1, 21, 64.0, 2, 0),
    "crpcen_1945": ("clerc_de_notaire", "crpcen", 1945, 1, 21, 64.0, 2, 0),
    # Né en janvier 1951, le roulant part en janvier 2016 : vingt trimestres
    # depuis ses soixante ans, au taux de 2009, comme le modèle le servait.
    "ratp_1951": ("agent_ratp", "ratp", 1951, 1, 20, 65.0, 0, 20),
    # Né en janvier 1950, l'agent de l'Opéra part en janvier 2016 :
    # vingt-quatre trimestres depuis ses soixante ans, autant en sus de cent
    # soixante ; la limite de vingt les arrête. Le modèle : 1,325.
    "opera_1950": ("personnel_opera", "opera_de_paris", 1950, 1, 20, 66.0, 0, 20),
    # L'âge d'où court la surcote de l'Opéra n'est pas l'âge d'ouverture du
    # ballet, quarante ans : le III de l'article 14 ne compte que les
    # trimestres « au-delà de l'âge de 60 ans » (rédaction du 1er juillet
    # 2008, LEGIARTI000018253858), puis « au-delà de l'âge mentionné au 5° du
    # I de l'article 6 » (depuis le 13 août 2011, LEGIARTI000029135208),
    # soixante-deux ans, que le 3° du I et le III de l'article 52
    # (LEGIARTI000029135174) abaissent à soixante ans pour les nés avant
    # 1957, puis relèvent de quatre mois par génération jusqu'à 1962.
    # Né en janvier 1955, entré à dix-huit ans, parti à soixante ans en
    # janvier 2015 : aucun trimestre au-delà de soixante ans. Le modèle
    # comptait vingt trimestres depuis juillet 2008 (1,2425).
    "opera_1955_a_60_ans": ("personnel_opera", "opera_de_paris", 1955, 1, 18, 60.0, 0, 0),
    # Né en janvier 1961, son âge est de soixante et un ans et huit mois
    # (3°, f) : parti à soixante-deux ans, quatre mois au-delà, un trimestre
    # entier.
    "opera_1961": ("personnel_opera", "opera_de_paris", 1961, 1, 18, 62.0, 0, 1),
    # Né en janvier 1965, soixante-deux ans : parti à soixante-trois, quatre
    # trimestres — et non un seul, comme le calendrier de la SNCF et de la
    # RATP, que la réforme de 2023 porte à soixante-quatre ans, le ferait.
    "opera_1965": ("personnel_opera", "opera_de_paris", 1965, 1, 18, 63.0, 0, 4),
    # Nés en janvier 1946, le sociétaire et le clerc partent en janvier 2016 :
    # trente trimestres depuis juillet 2008, dont vingt au plus. Nés un an plus
    # tard, partis en janvier 2017 : trente-quatre, dont deux en 2008, et plus
    # de limite.
    "comedie_francaise_1946": ("personnel_comedie_francaise", "comedie_francaise",
                               1946, 1, 18, 70.0, 0, 20),
    "crpcen_1946": ("clerc_de_notaire", "crpcen", 1946, 1, 18, 70.0, 0, 20),
    "comedie_francaise_1947": ("personnel_comedie_francaise", "comedie_francaise",
                               1947, 1, 18, 70.0, 2, 32),
    "crpcen_1947": ("clerc_de_notaire", "crpcen", 1947, 1, 18, 70.0, 2, 32),
    # Nés le 1er février, mars ou avril 1954, partis à soixante-trois ans et
    # neuf mois : quarante-cinq mois de services depuis leurs soixante ans,
    # comptés « pour leur durée » (le III de chaque article), soit quinze
    # « trimestres entiers cotisés » (le II), tous au taux de 2009, quel que
    # soit le mois de naissance. Le modèle comptait les trimestres de chaque
    # année civile, puis les étalait sur ses mois : l'année du départ n'en
    # gardait que les trimestres entiers écoulés, et il en perdait un en
    # février et en mars (quatorze).
    "ieg_1954_fevrier": ("agent_ieg", "ieg", 1954, 2, 18, 63.75, 0, 15),
    "ieg_1954_mars": ("agent_ieg", "ieg", 1954, 3, 18, 63.75, 0, 15),
    "ieg_1954_avril": ("agent_ieg", "ieg", 1954, 4, 18, 63.75, 0, 15),
    "sncf_1954_fevrier": ("agent_sncf", "sncf", 1954, 2, 18, 63.75, 0, 15),
    "ratp_1954_fevrier": ("agent_ratp", "ratp", 1954, 2, 18, 63.75, 0, 15),
    "crpcen_1954_fevrier": ("clerc_de_notaire", "crpcen", 1954, 2, 18, 63.75, 0, 15),
    "comedie_francaise_1954_fevrier": ("personnel_comedie_francaise", "comedie_francaise",
                                       1954, 2, 18, 63.75, 0, 15),
}

#: Les cinq années de cotisation du clerc après ses soixante-cinq ans, que la CRPCEN majore de
#: 5 % chacune (fiche ``majoration_apres_age_crpcen``), avant sa surcote.
MAJORATION_APRES_L_AGE = {"crpcen_1946": 1.25, "crpcen_1947": 1.25}


#: Le taux plein des six régimes : 75 % du traitement.
TAUX_PLEIN = 75.0
#: Le taux de la pension, que son détail écrit au millième.
TAUX_DU_DETAIL = re.compile(r"× taux ([0-9]+[.,][0-9]+) ?%")


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def taux() -> dict[str, float]:
    """Le taux de la pension du régime, en pour cent, sous la clé de chaque
    cas : le portage le calcule, son jumeau le refait au bit près. Le pont
    n'en rend que le détail, qui l'écrit au millième."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage ne se fait pas tourner ici")
    from outils_pont import droit_et_fige

    appels = {
        cle: ("scenario_actuel.calculer", pont.MOTEUR, pont.CarriereSimple({
            "annee_naissance": annee, "mois_naissance": mois, "jour_naissance": 1,
            "sexe": "H", "affiliation": statut, "age_debut": debut,
            "age_liquidation": depart, "niveau_salaire": 1.0}))
        for cle, (statut, _, annee, mois, debut, depart, _, _) in CAS.items()
    }
    lus, refus = droit_et_fige(appels)
    assert refus == {}
    resultat = {}
    for cle, (_, regime, *_) in CAS.items():
        pension = next(p for p in lus[cle]["pensions_par_regime"] if p["regime"] == regime)
        resultat[cle] = float(TAUX_DU_DETAIL.search(pension["detail"]).group(1).replace(",", "."))
    return resultat


@pytest.mark.parametrize("cle", CAS)
def test_chaque_trimestre_de_surcote_a_le_taux_de_sa_date_dans_la_limite_du_decret(
        taux, cle):
    """0,75 % pour un trimestre de 2008, 1,25 % pour un trimestre de 2009 et
    après, et vingt trimestres au plus là où le décret en vigueur à la date
    d'effet de la pension l'écrit : le taux plein, majoré du coefficient."""
    *_, a_0_75, a_1_25 = CAS[cle]
    assert taux[cle] == pytest.approx(
        TAUX_PLEIN * MAJORATION_APRES_L_AGE.get(cle, 1.0)
        * (1.0 + 0.0075 * a_0_75 + 0.0125 * a_1_25), abs=5e-4 + 1e-9)


@pytest.mark.parametrize("statut, regime, naissance, trimestres", [
    # Partis en janvier 2016 : cent soixante au moins à la SNCF, 161 à la Banque de France, où la
    # règle vaut dès cette année-là.
    ("agent_sncf", "sncf", 1952, 16), ("agent_banque_de_france", "banque_de_france", 1952, 3),
    # Partis en janvier 2019 : 150 requis, 158 à la CRPCEN, et la surcote ne part que de cent
    # soixante ; 162 requis à la Comédie-Française.
    ("agent_sncf", "sncf", 1955, 4), ("personnel_opera", "opera_de_paris", 1955, 4),
    ("clerc_de_notaire", "crpcen", 1955, 4),
    ("personnel_comedie_francaise", "comedie_francaise", 1955, 2),
    # À la RATP, vingt-quatre ans de services ne font pas les vingt-cinq du tableau B : le droit ne
    # s'ouvre qu'à soixante ans, en janvier 2015, à 162 trimestres.
    ("agent_ratp", "ratp", 1955, 2),
    # La caisse des IEG les garde « si le début de la période de surcote intervient avant le
    # 1er janvier 2017 » (circulaire de la CNIEG n° 2024-04, § 2) : cent soixante trimestres à
    # la mi-2015, soixante ans en janvier 2016. Le suivant, 161 requis, a l'âge de la surcote,
    # soixante et un ans, en janvier 2020.
    ("agent_ieg", "ieg", 1956, 16), ("agent_ieg", "ieg", 1959, 3)])
def test_la_surcote_ne_lit_plus_les_bonifications_de_services(
        simulateur, statut, regime, naissance, trimestres):
    """« Toutefois, les bonifications de durée de services […] quel que soit le régime de
    retraite de base au titre duquel elles ont été acquises, ne sont pas prises en compte pour
    le calcul de la durée d'assurance » (décret n° 2008-639, article 13, II, et les autres
    règlements), des pensions prenant effet depuis le 1er janvier 2017 (décret n° 2011-291,
    article 18), 2016 à la Banque de France (n° 2012-701, article 41). Militaire dix-sept ans,
    puis agent vingt-quatre ans, parti à soixante-quatre ans : 164 trimestres, et les quatorze du
    cinquième du militaire ; seize au plus depuis ses soixante ans."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", age_liquidation=64.0, macro=simulateur.macro,
        metiers=[Metier(affiliation="militaire", age_debut=23.0),
                 Metier(affiliation=statut, age_debut=40.0)])
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == regime)
    lu = float(TAUX_DU_DETAIL.search(pension.detail).group(1).replace(",", "."))
    assert lu == pytest.approx(TAUX_PLEIN * (1.0 + 0.0125 * trimestres), abs=5e-4 + 1e-9)


#: Le militaire passé aux IEG, agent de bureau : sa naissance, l'année et le mois où il entre à
#: l'armée, puis aux IEG, ses années sans activité, la date d'effet de sa pension, ses trimestres
#: de surcote. Il doit la durée de ses soixante ans, cent soixante trimestres au moins.
CAS_DES_IEG = {
    # Entré aux IEG en janvier 1974, sans armée : 164 trimestres pour 154 requis. Le modèle en
    # comptait dix de surcote.
    "sans_armee": ((1950, 1, 1), None, (1974, 1), (), (2015, 1), 4),
    # Militaire dix-sept ans, 164 requis, l'âge de la surcote, soixante ans et quatre mois, en
    # mai 2017 : 172 trimestres, sans le cinquième.
    "age_apres_2016": ((1957, 1, 1), (1978, 1), (1995, 1), (), (2021, 1), 8),
    # Soixante ans la veille du dernier jour de 2016, et ce jour-là : la surcote commence « le
    # lendemain », le 31 décembre pour le premier, seize trimestres avant son départ ; le
    # 1er janvier 2017 pour le second, qui n'a que ses 172 trimestres.
    "soixante_ans_le_30_decembre": ((1956, 12, 30), (1978, 1), (1995, 1), (), (2021, 1), 16),
    "soixante_ans_le_31_decembre": ((1956, 12, 31), (1978, 1), (1995, 1), (), (2021, 1), 8),
    # Militaire vingt ans, quatre-vingts trimestres et les seize du cinquième ; seize années aux
    # IEG au 31 décembre 2016 : les cent soixante trimestres tombent ce jour-là, la surcote
    # commencerait le lendemain, et le cinquième ne compte plus : 148 en janvier 2018.
    "duree_le_31_decembre": ((1953, 1, 1), (1976, 1), (1996, 1), range(2000, 2005), (2018, 1), 0),
    # Une année de plus : cent soixante au 31 décembre 2015, et les huit trimestres d'après.
    "duree_un_an_plus_tot": ((1953, 1, 1), (1976, 1), (1996, 1), range(2000, 2004), (2018, 1), 8),
    # La durée se compte au mois : militaire dix-huit ans, de mai 1977 à avril 1995, soixante-douze
    # trimestres et les quatorze du cinquième ; dix-huit ans et demi aux IEG au 31 octobre 2016,
    # soixante-quatorze trimestres. Restent vingt mois, six trimestres entiers.
    "duree_en_octobre": ((1953, 6, 1), (1977, 5), (1995, 5), (2002, 2005, 2010), (2018, 7), 6),
    # Entré à l'armée en novembre, deux mois de 1975 qui n'y valident aucun trimestre : vingt ans
    # au 31 octobre 1995, quatre-vingts trimestres et les seize du cinquième, puis seize années
    # aux IEG au 31 octobre 2016. Restent quatorze mois, quatre trimestres entiers.
    "entre_en_novembre": ((1953, 1, 1), (1975, 11), (1995, 11), range(2000, 2005), (2018, 1), 4),
}


@pytest.mark.parametrize("cle", CAS_DES_IEG)
def test_la_surcote_des_ieg_se_compte_au_dela_de_cent_soixante_trimestres(simulateur, cle):
    """« Le nombre de trimestres nécessaires pour atteindre le seuil de déclenchement de la
    surcote » est de 160 pour les droits ouverts jusqu'au 30 juin 2013, la durée requise ensuite,
    et la période de surcote commence « le lendemain (jour inclus) du jour de l'atteinte » de ce
    seuil ; les bonifications militaires n'y comptent que si elle commence « avant le 1er janvier
    2017 » (circulaire de la CNIEG n° 2024-04, § 2 et 3)."""
    (annee, mois, jour), armee, ieg, trous, effet, trimestres = CAS_DES_IEG[cle]

    def age(date) -> float:
        return date[0] - annee + (date[1] - mois) / 12

    metiers = [Metier(affiliation="agent_ieg", age_debut=age(ieg))]
    if armee is not None:
        metiers.insert(0, Metier(affiliation="militaire", age_debut=age(armee)))
    # La pension prend effet le premier du mois qui suit l'anniversaire, sauf pour qui est né
    # un premier.
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=mois, jour_naissance=jour, sexe="H",
        age_liquidation=age(effet) - (jour > 1) / 12, macro=simulateur.macro,
        metiers=metiers, interruptions={an: "sans_activite" for an in trous} or None,
        # Sédentaire aux IEG : le sixième des services actifs a ses propres tests.
        invalidite={"services_actifs_ieg": 0})
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == effet
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "ieg")
    lu = float(TAUX_DU_DETAIL.search(pension.detail).group(1).replace(",", "."))
    assert lu == pytest.approx(TAUX_PLEIN * (1.0 + 0.0125 * trimestres), abs=5e-4 + 1e-9)


@pytest.mark.parametrize("naissance, actifs, age", [
    # « Droit à pension ouvert avant 2025 » : dix-sept ans actifs ouvrent en janvier 2024, à
    # cinquante-sept ans, celui de l'agent né en 1967 ; onze, à cinquante-neuf, celui de 1965.
    (1967, 17, 62), (1965, 11, 62), (1963, 5, 62), (1961, 17, 61 + 8 / 12),
    # « Droit à pension ouvert à/c de 2025 ».
    (1967, 14, 63.25), (1965, 5, 62.75), (1963, 0, 62.25), (1969, 17, 63.75), (1970, 17, 64),
])
def test_aux_ieg_l_age_de_la_surcote_tient_au_mois_ou_le_droit_s_ouvre(simulateur, naissance,
                                                                       actifs, age):
    """Le tableau de l'« âge légal d'ouverture du droit à pension » au-delà duquel la CNIEG compte
    la surcote (circulaire n° 2024-04, § 2)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=1, sexe="H",
        age_liquidation=64, macro=simulateur.macro,
        metiers=[Metier(affiliation="agent_ieg", age_debut=18)],
        invalidite={"services_actifs_ieg": actifs})
    periode = simulateur.catalogue["ieg"].a_la_date(date_d_effet(carriere))
    lu = ouvrir.age_surcote(simulateur.scenario_actuel, periode, carriere)
    assert lu == pytest.approx(age, abs=0.005)


@pytest.mark.parametrize("regime, naissance, entree, faits, age", [
    # Le tableau B ouvre à cinquante ans en janvier 2016, à cinquante-deux ans en décembre 2024, à
    # cinquante-deux ans et trois mois en avril 2025.
    ("ratp", (1966, 1), (1986, 1), {}, 62), ("ratp", (1972, 12), (1992, 12), {}, 62),
    ("ratp", (1973, 1), (1993, 1), {}, 64),
    # « pour les assurés qui justifient de vingt-sept années de services » (article 6, II, 2°), le
    # 31 décembre 2024, puis un mois plus tard.
    ("ratp", (1966, 1), (1998, 1), {}, 62), ("ratp", (1966, 1), (1998, 2), {}, 63),
    # L'âge d'avant ne relève pas celui des générations plus anciennes.
    ("ratp", (1961, 1), (1981, 1), {}, 61 + 8 / 12),
    # Les catégories de la Banque ouvrent à cinquante-sept ans en décembre 2024, à cinquante-sept
    # ans et trois mois en avril 2025 ; les autres agents, à l'âge de leur génération.
    ("banque_de_france", (1967, 12), (1987, 12), {"banque": "active"}, 62),
    ("banque_de_france", (1968, 1), (1988, 1), {"banque": "active"}, 63.5),
    ("banque_de_france", (1966, 1), (1986, 1), {}, 63),
])
def test_qui_remplissait_les_conditions_avant_2025_garde_l_age_de_la_surcote_d_avant(
        simulateur, regime, naissance, entree, faits, age):
    """« Par dérogation », « l'âge d'ouverture des droits [...] pour les assurés remplissant les
    conditions de liquidation de la pension avant le 1er janvier 2025 » est celui d'avant les
    décrets de 2023 (RATP, décret n° 2008-637, article 51-1, IX ; Banque de France, règlement
    annexé au décret n° 2007-262, article 69, VI), et la surcote court depuis cet âge (articles 24,
    II, et 33). La CNIEG lit de même la clause des IEG, mot pour mot."""
    statut = {"ratp": "agent_ratp", "banque_de_france": "agent_banque_de_france"}[regime]
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance[0], mois_naissance=naissance[1], jour_naissance=1, sexe="H",
        age_liquidation=65, macro=simulateur.macro, invalidite=faits or None,
        metiers=[Metier(affiliation=statut,
                        age_debut=entree[0] - naissance[0] + (entree[1] - naissance[1]) / 12)])
    periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
    lu = ouvrir.age_surcote(simulateur.scenario_actuel, periode, carriere)
    assert lu == pytest.approx(age, abs=0.005)


#: Les cinq autres règlements : leur statut, leur régime. Hors de la conduite et du tableau B, dont la
#: limite d'âge était de soixante ans jusqu'au 30 janvier 2010.
LES_CINQ_AUTRES = [("agent_sncf", "sncf"), ("agent_ratp_sedentaire", "ratp"),
                   ("clerc_de_notaire", "crpcen"), ("personnel_opera", "opera_de_paris"),
                   ("personnel_comedie_francaise", "comedie_francaise")]

#: Une carrière dans le régime : l'année de naissance, l'année et le mois de l'entrée, les années de
#: chômage non indemnisé, la date d'effet, puis les trimestres de surcote à 0,75 % et à 1,25 %. La
#: durée requise y est de 150 trimestres, 154 à la Comédie-Française pour les nés de 1950.
CAS_DES_CINQ_AUTRES = {
    # 164 trimestres, douze depuis les soixante ans : quatre en sus de cent soixante.
    "quatre_en_sus": (1950, (1972, 1), (), (2013, 1), 0, 4),
    # Cent soixante trimestres, pas un de plus.
    "pas_un_en_sus": (1950, (1973, 1), (), (2013, 1), 0, 0),
    # 164 trimestres, six depuis juillet 2008 : le 160e est fait le 31 décembre 2008, et les deux de
    # 2008 ne sont plus « en sus ».
    "atteints_fin_2008": (1947, (1969, 1), (), (2010, 1), 0, 4),
    # Un trimestre de plus : celui d'octobre 2008, à 0,75 %, puis les quatre de 2009.
    "atteints_en_septembre_2008": (1947, (1968, 10), (), (2010, 1), 1, 4),
    # Cent soixante trimestres au 30 juin 2008, puis deux mois et cinq mois : « Le nombre de
    # trimestres correspondant est arrondi à l'entier supérieur », dans les rédactions de 2008.
    "deux_mois_de_2008": (1947, (1968, 7), (), (2008, 9), 1, 0),
    "cinq_mois_de_2008": (1947, (1968, 7), (), (2008, 12), 2, 0),
    # Cent soixante au 31 août 2008, puis quatre mois, les derniers de décembre : les « trimestres
    # entiers cotisés » ne valent que pour ceux « effectués à compter du 1er janvier 2009 » (décret
    # n° 2008-1514, articles 2 et 4, II ; décret n° 2008-1497, articles 4 à 6, II).
    "quatre_mois_de_2008": (1947, (1968, 9), (), (2009, 1), 2, 0),
    # Cinq mois encore, mais de 2009 : un seul trimestre entier.
    "cinq_mois_de_2009": (1947, (1969, 1), (), (2009, 6), 0, 1),
    # Cent soixante au 31 décembre 2010. Le chômage de 2012 compte dans la durée, mais n'est pas
    # cotisé : restent les quatre trimestres de 2011.
    "au_chomage_en_2012": (1950, (1971, 1), (2012,), (2013, 1), 0, 4),
    # Au chômage dès 2011 : les seuls trimestres cotisés après soixante ans, ceux de 2010, sont du
    # nombre des cent soixante.
    "au_chomage_en_2011": (1950, (1971, 1), (2011,), (2012, 1), 0, 0),
}


@pytest.mark.parametrize("cle", CAS_DES_CINQ_AUTRES)
@pytest.mark.parametrize("statut, regime", LES_CINQ_AUTRES)
def test_la_surcote_des_cinq_autres_part_aussi_de_cent_soixante_trimestres(
        simulateur, statut, regime, cle):
    """« Lorsque la durée d'assurance […] est supérieure au nombre de trimestres nécessaires pour
    obtenir le pourcentage maximum de la pension […], sans être inférieure à cent soixante
    trimestres », les trimestres comptés sont ceux « en sus du nombre de trimestres mentionné à
    l'alinéa précédent » (décret n° 2008-637, article 24, II, et les quatre autres). Le ministre du
    travail l'écrit de la SNCF : chaque trimestre effectué « postérieurement au jour où l'intéressé a
    totalisé une durée d'assurance tous régimes supérieure à la durée requise […] sans que cette durée
    soit inférieure à 160 trimestres » (réponse à la question écrite n° 05594, Journal officiel du
    Sénat du 4 février 2010). Les quatre autres décrets ont la même phrase ; leurs caisses n'en
    publient que la condition, ou rien (fiche ``surcote_regimes_speciaux``)."""
    annee, entree, chomage, effet, a_0_75, a_1_25 = CAS_DES_CINQ_AUTRES[cle]

    def age(date) -> float:
        return date[0] - annee + (date[1] - 1) / 12

    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=1, jour_naissance=1, sexe="H",
        age_liquidation=age(effet), macro=simulateur.macro,
        metiers=[Metier(affiliation=statut, age_debut=age(entree))],
        interruptions={an: "chomage_non_indemnise" for an in chomage} or None)
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == effet
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == regime)
    lu = float(TAUX_DU_DETAIL.search(pension.detail).group(1).replace(",", "."))
    assert lu == pytest.approx(
        TAUX_PLEIN * (1.0 + 0.0075 * a_0_75 + 0.0125 * a_1_25), abs=5e-4 + 1e-9)


#: Un commerce tenu en même temps que le métier, ou une fin de carrière sans cotiser : l'année de
#: naissance, l'année et le mois de l'entrée, l'année où s'ouvre le commerce, les années de chômage non
#: indemnisé dans le régime, la date d'effet, puis les trimestres de surcote à 0,75 % et à 1,25 %.
CAS_DES_ANNEES_PARTAGEES = {
    # Huit trimestres depuis soixante ans, en 2010 et en 2011, le commerce ou non : « Une année
    # civile ne peut compter pour plus de quatre trimestres » (décret n° 2008-637, article 24, III,
    # 2°, et les quatre autres).
    "commerce": (1950, (1968, 1), 2005, (), (2012, 1), 0, 8),
    # Deux trimestres de 2008 à 0,75 %, quatre de 2009 à 1,25 %.
    "commerce_en_2008": (1948, (1968, 1), 2005, (), (2010, 1), 2, 4),
    # Parti en cours d'année : seize mois après les cent soixante trimestres du 31 décembre 2008, puis
    # dix-huit après ceux du 31 décembre 2010, et les seuls trimestres entiers.
    "commerce_parti_en_mai": (1948, (1969, 1), 2005, (), (2010, 5), 0, 5),
    "commerce_parti_en_juillet": (1950, (1971, 1), 2005, (), (2012, 7), 0, 6),
    # Cent soixante trimestres au 31 décembre 2010. L'année 2011 est cotisée au régime, et 2012, qu'il
    # passe au chômage, à son commerce.
    "commerce_et_chomage": (1950, (1971, 1), 2005, (2012,), (2013, 1), 0, 8),
    # Cent soixante trimestres au 31 janvier 2010, puis vingt-trois mois cotisés, sept trimestres
    # entiers. Les mois de chômage de 2012, l'année du départ, sont dans la durée sans être cotisés.
    "chomage_deux_mois": (1949, (1970, 2), None, (2012,), (2012, 3), 0, 7),
    "chomage_sept_mois": (1949, (1970, 2), None, (2012,), (2012, 8), 0, 7),
    # Cent soixante trimestres au 31 décembre 2010, et plus rien de cotisé.
    "chomage_deux_ans": (1950, (1971, 1), None, (2011, 2012), (2013, 1), 0, 0),
}


@pytest.mark.parametrize("statut, regime, cle", [
    (statut, regime, cle) for statut, regime in LES_CINQ_AUTRES for cle in CAS_DES_ANNEES_PARTAGEES
    # La RATP compte des « trimestres de services » : ceux d'un autre métier y sont à lire.
    if (regime, cle) != ("ratp", "commerce_et_chomage")])
def test_un_mois_ne_compte_qu_une_fois_dans_la_surcote(simulateur, statut, regime, cle):
    """Seuls surcotent les « trimestres d'assurance […] cotisés et effectués […] en sus » : un mois en
    est un tiers de trimestre, qu'il porte deux métiers ou un seul, et le mois sans cotisation tient
    sa place dans la durée sans en donner."""
    annee, entree, commerce, chomage, effet, a_0_75, a_1_25 = CAS_DES_ANNEES_PARTAGEES[cle]

    def age(date) -> float:
        return date[0] - annee + (date[1] - 1) / 12

    metiers = [Metier(affiliation=statut, age_debut=age(entree))]
    if commerce:
        metiers.append(Metier(affiliation="commercant", age_debut=age((commerce, 1)), cumul=True))
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=1, jour_naissance=1, sexe="H",
        age_liquidation=age(effet), macro=simulateur.macro, metiers=metiers,
        interruptions={an: "chomage_non_indemnise" for an in chomage} or None)
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == effet
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == regime)
    lu = float(TAUX_DU_DETAIL.search(pension.detail).group(1).replace(",", "."))
    assert lu == pytest.approx(
        TAUX_PLEIN * (1.0 + 0.0075 * a_0_75 + 0.0125 * a_1_25), abs=5e-4 + 1e-9)


def _agent_des_ieg(simulateur, naissance: int, sexe: str, age: float, enfants: int, naissances=()):
    """Sa carrière, entrée aux IEG à vingt ans comme sédentaire, et son résultat."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=1, sexe=sexe,
        metiers=[Metier(affiliation="agent_ieg", age_debut=20.0)], age_liquidation=age,
        macro=simulateur.macro, nombre_enfants=enfants, naissances_enfants=naissances,
        invalidite={"services_actifs_ieg": 0})
    resultat = simulateur.scenario_actuel.calculer(carriere)
    [pension] = resultat.pensions_par_regime
    salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    return resultat, pension, salaire


@pytest.mark.parametrize("age, part", [(67.75, 0.99375), (68.0, 1.0), (69.0, 1.0)])
def test_aux_ieg_la_surcote_ne_porte_pas_la_pension_au_dela_du_salaire(simulateur, age, part):
    """« Le coefficient de surcote ajouté au coefficient principal de la pension ne peut pas
    avoir pour effet de porter le coefficient total de la pension au-delà de 100 % du salaire
    de l'agent » (circulaire de la CNIEG n° 2024/04, § 4). Né en janvier 1958 et entré en
    janvier 1978, il a en avril 2019 les 165 trimestres exigés à la date de ses soixante ans
    (annexe 3, article 9-1) : vingt-six de plus à soixante-sept ans et neuf mois, 75 % × 1,325 ; vingt-sept à
    soixante-huit ans, 75 % × 1,3375, que la caisse ramène au salaire. Parti à soixante-neuf ans,
    il recevait 104,06 % de ce salaire. Trois enfants n'y ajoutent plus rien."""
    resultat, pension, salaire = _agent_des_ieg(simulateur, 1958, "H", age, 0)
    assert pension.montant / salaire == pytest.approx(part, abs=1e-6), pension.detail
    assert f"× taux {part * 100:.3f}% ×" in pension.detail
    if part == 1.0:
        assert "la surcote s'arrête au salaire" in pension.detail
        resultat, pension, salaire = _agent_des_ieg(simulateur, 1958, "H", age, 3)
        assert resultat.pension_annuelle == pytest.approx(salaire, abs=0.01)


def test_le_salaire_arrete_d_abord_les_derniers_trimestres_de_surcote(simulateur):
    """Le même, parti à soixante-neuf ans : trente et un trimestres de surcote, dont vingt-huit
    après les soixante-deux ans du régime général et ses 167 trimestres. Le plafond du minimum
    contributif ne compte pas ces vingt-huit-là (R. 173-7 du code de la sécurité sociale), et
    compte les trois autres : 75 % × 1,0375 du salaire. Le salaire n'arrête que les derniers."""
    _, pension, salaire = _agent_des_ieg(simulateur, 1958, "H", 69.0, 0)
    assert (pension.montant - pension.hors_ecretement) / salaire == pytest.approx(
        0.75 * 1.0375, abs=1e-6)


@pytest.mark.parametrize("age, part", [(69.5, 0.99375), (69.75, 1.0), (70.0, 1.0)])
def test_la_surcote_des_parents_s_arrete_aussi_au_salaire_aux_ieg(simulateur, age, part):
    """« Il convient de cumuler les périodes pour déterminer le coefficient de surcote retenu »
    (même circulaire, § 5). Née en janvier 1971, mère de deux enfants : quatre trimestres de
    soixante-trois à soixante-quatre ans, puis vingt-deux à soixante-neuf ans et demi, 75 % ×
    1,325 ; vingt-trois trois mois plus tard la porteraient au-delà du salaire."""
    resultat, pension, salaire = _agent_des_ieg(
        simulateur, 1971, "F", age, 2, naissances=(2009, 2011))
    assert pension.montant / salaire == pytest.approx(part, abs=1e-6), pension.detail
    assert resultat.pension_annuelle == pytest.approx(pension.montant, abs=0.01)
    # Les derniers trimestres cèdent les premiers : le plafond du minimum contributif, qui ne
    # compte pas ceux d'après l'âge légal, compte toujours les quatre des parents.
    assert (pension.montant - pension.hors_ecretement) / salaire == pytest.approx(
        0.75 * 1.05, abs=1e-6)


def test_cent_soixante_trimestres_aux_six_reglements_et_a_eux_seuls(simulateur):
    """« Sans être inférieure à cent soixante trimestres » : l'index LEGI, interrogé le 26 décembre
    2026, n'a cette phrase qu'aux six règlements, dans chacune de leurs rédactions depuis le
    1er juillet 2008. Chaque période qui y sert une surcote en porte le seuil, et aucune autre : à
    la fonction publique et à la Banque de France, la surcote part de la durée requise."""
    seuils = {regime.code: {ligne["surcote_seuil_minimal"] for ligne in regime.liquidation
                            if ligne["surcote_par_trimestre"]}
              for regime in simulateur.catalogue}
    assert {code: seuil for code, seuil in seuils.items() if seuil - {None}} == {
        code: {160} for code in ("ieg", *(regime for _, regime in LES_CINQ_AUTRES))}
