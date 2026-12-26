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
  articles 7 et 13), lus le 26 décembre 2026.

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
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

#: Le cas : le statut, le régime, l'année et le mois de naissance (le 1er du
#: mois), l'âge au premier emploi, l'âge du départ demandé ; puis les
#: trimestres de surcote que le texte compte à 0,75 % et à 1,25 %.
CAS = {
    # Né en janvier 1951, l'agent de conduite part à sa limite d'âge, en
    # janvier 2016 : vingt trimestres depuis ses soixante ans, en janvier
    # 2011, tous au taux de 2009. Le modèle servait 0,75 % (1,15).
    "sncf_1951": ("agent_sncf", "sncf", 1951, 1, 20, 65.0, 0, 20),
    # Né en juillet 1948, sa limite d'âge l'arrête en juillet 2013 : vingt
    # trimestres depuis juillet 2008, dont deux en 2008. Le modèle : 1,15.
    "sncf_1948": ("agent_sncf", "sncf", 1948, 7, 20, 68.0, 2, 18),
    # Nés en janvier 1945, partis à soixante-quatre ans en janvier 2009 :
    # les deux trimestres du second semestre de 2008, à 0,75 %. Le modèle
    # servait 1,25 % à la RATP et à la CRPCEN.
    "sncf_1945": ("agent_sncf", "sncf", 1945, 1, 21, 64.0, 2, 0),
    "ratp_1945": ("agent_ratp", "ratp", 1945, 1, 21, 64.0, 2, 0),
    "crpcen_1945": ("clerc_de_notaire", "crpcen", 1945, 1, 21, 64.0, 2, 0),
    # Né en janvier 1951, le roulant part en janvier 2016 : vingt trimestres
    # depuis ses soixante ans, au taux de 2009, comme le modèle le servait.
    "ratp_1951": ("agent_ratp", "ratp", 1951, 1, 20, 65.0, 0, 20),
    # Né en janvier 1950, l'agent de l'Opéra part en janvier 2016 :
    # vingt-six trimestres au-delà de la durée requise, tous de 2009 et
    # après ; la limite de vingt les arrête. Le modèle : 1,325.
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
    # Partis en janvier 2016 : 150 requis à la SNCF, 161 à la Banque de France, où la règle vaut
    # dès cette année-là.
    ("agent_sncf", "sncf", 1952, 16), ("agent_banque_de_france", "banque_de_france", 1952, 3),
    # Partis en janvier 2019 : 150 requis, 158 à la CRPCEN, 162 à la Comédie-Française.
    ("agent_sncf", "sncf", 1955, 14), ("agent_ratp", "ratp", 1955, 14),
    ("personnel_opera", "opera_de_paris", 1955, 14),
    ("clerc_de_notaire", "crpcen", 1955, 6),
    ("personnel_comedie_francaise", "comedie_francaise", 1955, 2),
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


#: Le militaire passé aux IEG : sa naissance, l'année et le mois où il entre à l'armée, puis aux
#: IEG, ses années sans activité, la date d'effet de sa pension, ses trimestres de surcote.
CAS_DES_IEG = {
    # Entré aux IEG en janvier 1978, sans armée : 164 trimestres pour 152 requis. Le modèle en
    # comptait douze de surcote.
    "sans_armee": ((1954, 1, 1), None, (1978, 1), (), (2019, 1), 4),
    # Militaire dix-sept ans, 158 requis, l'âge de la surcote, soixante ans et quatre mois, en
    # mai 2017 : 164 trimestres, sans le cinquième.
    "age_apres_2016": ((1957, 1, 1), (1980, 1), (1997, 1), (), (2021, 1), 4),
    # Soixante ans la veille du dernier jour de 2016, et ce jour-là : la surcote commence « le
    # lendemain », le 31 décembre pour le premier, seize trimestres avant son départ ; le
    # 1er janvier 2017 pour le second, qui n'a que ses 164 trimestres.
    "soixante_ans_le_30_decembre": ((1956, 12, 30), (1980, 1), (1997, 1), (), (2021, 1), 16),
    "soixante_ans_le_31_decembre": ((1956, 12, 31), (1980, 1), (1997, 1), (), (2021, 1), 4),
    # Militaire vingt ans, quatre-vingts trimestres et les seize du cinquième ; seize années aux
    # IEG au 31 décembre 2016 : les cent soixante trimestres tombent ce jour-là, la surcote
    # commencerait le lendemain, et le cinquième ne compte plus : 148 en janvier 2018.
    "duree_le_31_decembre": ((1953, 1, 1), (1976, 1), (1996, 1), range(2000, 2005), (2018, 1), 0),
    # Une année de plus : cent soixante au 31 décembre 2015, et les huit trimestres d'après.
    "duree_un_an_plus_tot": ((1953, 1, 1), (1976, 1), (1996, 1), range(2000, 2004), (2018, 1), 8),
    # La durée se compte au mois : militaire dix-huit ans, de mai 1977 à avril 1995, soixante-douze
    # trimestres et les quatorze du cinquième ; dix-huit ans et demi aux IEG au 31 octobre 2016,
    # soixante-quatorze trimestres. Restent trente-huit mois, douze trimestres entiers.
    "duree_en_octobre": ((1956, 6, 1), (1977, 5), (1995, 5), (2002, 2005, 2010), (2020, 1), 12),
    # Entré à l'armée en novembre, deux mois de 1975 qui n'y valident aucun trimestre : vingt ans
    # au 31 octobre 1995, quatre-vingts trimestres et les seize du cinquième, puis seize années
    # aux IEG au 31 octobre 2016. Restent quatorze mois, quatre trimestres entiers.
    "entre_en_novembre": ((1953, 1, 1), (1975, 11), (1995, 11), range(2000, 2005), (2018, 1), 4),
}


@pytest.mark.parametrize("cle", CAS_DES_IEG)
def test_la_surcote_des_ieg_se_compte_au_dela_de_cent_soixante_trimestres(simulateur, cle):
    """« Le nombre de trimestres nécessaires pour atteindre le seuil de déclenchement de la
    surcote » est de 160 pour les droits ouverts jusqu'au 30 juin 2013, et la période de surcote
    commence « le lendemain (jour inclus) du jour de l'atteinte » de ce seuil ; les bonifications
    militaires n'y comptent que si elle commence « avant le 1er janvier 2017 » (circulaire de la
    CNIEG n° 2024-04, § 2 et 3)."""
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
