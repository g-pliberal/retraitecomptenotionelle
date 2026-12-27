"""La durée des services des régimes spéciaux, additionnée puis arrondie une fois.

Les règlements écrivent tous la même règle depuis leur réforme : la durée des
services « s'exprime en trimestres. Dans le décompte final des trimestres
liquidables, la fraction de trimestre égale ou supérieure à quarante-cinq
jours est comptée pour un trimestre. La fraction de trimestre inférieure à
quarante-cinq jours est négligée » — SNCF (décret n° 2008-639, article 12),
RATP (n° 2008-637, article 23), IEG (annexe 3 du statut, article 9), CRPCEN
(n° 90-1215, article 85, I), Opéra (n° 68-382, article 14, I),
Comédie-Française (n° 68-960, article 12, I), Banque de France (n° 2007-262,
annexe, article 31, II). Lu dans l'index LEGI le 21 novembre 2026. La durée
d'assurance que la décote lit « totalise la durée des services » (le III de
chaque article), et le nombre de trimestres qui lui manquent « est arrondi à
l'entier supérieur ».

Le modèle comptait les trimestres civils entiers de l'année d'entrée et de
celle du départ, chacune à part : les fractions des deux années se perdaient
au lieu de s'additionner. Chaque cas est posé à la main depuis ces textes :
l'agent né le 1er du mois entre au mois de son anniversaire et part au
premier du mois qui suit l'âge demandé ; ses services courent de son entrée
au dernier jour du mois qui précède ce départ, à trente jours le mois.
"""

from __future__ import annotations

import re
import shutil

import pytest

from retraite_notionnelle import pont

#: Le cas : le statut, le régime, l'année et le mois de naissance, l'âge au
#: premier emploi, l'âge du départ demandé ; puis les trimestres liquidés que
#: le texte compte, la durée requise, et le taux de la pension en pour cent.
CAS = {
    # Né le 1er février 1975, entré à 30 ans, parti à 62 ans et 9 mois :
    # 393 mois de services (onze en 2005, trente et une années, dix en 2037),
    # 131 trimestres. Le modèle en comptait 130 (3 + 124 + 3). S'y ajoutent les vingt
    # que donne la conduite à qui est entré avant 2009, un par année au-delà de la
    # troisième, cinq ans au plus (article 9). Âge de référence atteint : pas de décote.
    "sncf_fevrier": ("agent_sncf_conduite", "sncf", 1975, 2, 30, 62.75, 151, 170, 75.0),
    # À la RATP, vingt-sept ans de services au tableau B en janvier 2032 : la durée
    # de qui a soixante ans cette année-là (article 23-1). Le cinquième de trente-deux
    # ans et neuf mois passe les cinq ans, qui le bornent (article 20, 1°).
    "ratp_fevrier": ("agent_ratp", "ratp", 1975, 2, 30, 62.75, 151, 172, 75.0),
    # Aux IEG, l'agent de bureau a soixante-sept ans pour âge de référence :
    # dix-sept trimestres de décote, moins que n'en laisse manquer sa durée,
    # 75 % × (1 − 0,2125).
    "ieg_fevrier": ("agent_ieg", "ieg", 1975, 2, 30, 62.75, 131, 172, 59.0625),
    # Monsieur W, de la circulaire de la CNIEG n° 2024/15, § 4 : soixante ans « au 31
    # août 2012 », donc né un 1er septembre, et parti le lendemain, « 39 ans 6 mois et
    # 46 jours soit une durée arrondie à 159 trimestres », mais « En durée d'assurance
    # Monsieur W ne totalise que 158 trimestres », pour 159 requis : « il sera soumis à
    # décote pour 1 trimestre », à 0,375 % : 75 % × (1 − 0,00375). Deux mois y font les
    # quarante-six jours, qui passent le même seuil sans faire un trimestre de plus.
    "ieg_monsieur_w": ("agent_ieg", "ieg", 1952, 9, 20 + 4 / 12, 60, 159, 159, 74.71875),
    # Le même, né en janvier : 393 mois aussi, dont le modèle comptait déjà les 131.
    "sncf_janvier": ("agent_sncf_conduite", "sncf", 1975, 1, 30, 62.75, 151, 170, 75.0),
    # Clerc de notaire né en février 1975, entré à 22 ans, parti à 62 ans et
    # 9 mois : 489 mois, 163 trimestres ; il en manque 9 à sa durée d'assurance
    # sur 172 ; l'âge de référence, 67 ans, en laisse 17 : 9 trimestres de décote
    # à 1,25 %, taux 75 % × (1 − 0,1125) = 66,5625 %. Le modèle : 162 et 10.
    "crpcen_fevrier": ("clerc_de_notaire", "crpcen", 1975, 2, 22, 62.75, 163, 172, 66.5625),
    "comedie_francaise_fevrier": ("personnel_comedie_francaise", "comedie_francaise",
                                  1975, 2, 22, 62.75, 163, 172, 66.5625),
    # Agent de la Banque de France, mêmes dates qu'à la SNCF : 131 sur 172.
    "banque_de_france_fevrier": ("agent_banque_de_france", "banque_de_france",
                                 1975, 2, 30, 62.75, 131, 172, None),
    # Artiste de l'Opéra né en février 1954, entré à 18 ans, parti à 63 ans et
    # 9 mois : 549 mois, 183 trimestres, liquidés au maximum, 150 sur 150. La
    # surcote ne compte que les trimestres au-delà de soixante ans (décret
    # n° 68-382, article 14, III ; article 52, I, 3°, a) : quarante-cinq mois,
    # quinze trimestres entiers, bien en deçà des 33 qui passent les 150
    # requis, à 1,25 % chacun et sans plus de limite en 2017 : 75 % × 1,1875,
    # soit 89,0625 %. Le modèle les comptait depuis les quarante ans du ballet
    # (105,9375 %).
    "opera_fevrier": ("personnel_opera", "opera_de_paris", 1954, 2, 18, 63.75,
                      150, 150, 89.0625),
}

#: Les dix années civiles entières que les mêmes agents passent sans aucune
#: activité : cent vingt mois, quarante trimestres, qu'aucun règlement ne compte
#: parmi les services et qu'aucun régime ne valide.
SANS_ACTIVITE = {annee: "sans_activite" for annee in range(2006, 2016)}

#: Les trimestres liquidés et le taux des mêmes cas quand ces dix années sont
#: vides. L'agent de la SNCF n'a plus que 273 mois de services sur 393 :
#: quatre-vingt-onze trimestres. Conducteur vingt-deux ans et neuf mois, il en a
#: dix-neuf trimestres et trois quarts de plus, 110,75, liquidés à 111 ; au tableau B
#: de la RATP, le cinquième, dix-huit et deux dixièmes, 109. Le clerc de notaire en
#: a 369 : cent vingt-trois trimestres ; sa décote reste celle des
#: dix-sept trimestres qui le séparent de l'âge de référence, moins nombreux que
#: ceux qui manquent à sa durée : 75 % × (1 − 0,2125), soit 59,0625 %. L'agent de
#: la RATP, sans les vingt-sept ans du tableau B, a le même âge de référence, et
#: la même décote. L'artiste de l'Opéra a 429 mois, cent quarante-trois trimestres.
APRES_DIX_ANNEES_VIDES = {
    "sncf_fevrier": (111, 75.0),
    "ratp_fevrier": (109, 59.0625),
    "ieg_fevrier": (91, 59.0625),
    "crpcen_fevrier": (123, 59.0625),
    "comedie_francaise_fevrier": (123, 59.0625),
    "banque_de_france_fevrier": (91, None),
    "opera_fevrier": (143, None),
}

#: Le taux plein des régimes : 75 % du traitement.
#: Le détail de la pension : « × taux 66.562% × 163/172 ».
DETAIL = re.compile(r"× taux ([0-9]+[.,][0-9]+) ?% × ([0-9]+)/([0-9]+)")


def _details(cas, **options) -> dict[str, tuple[float, int, int]]:
    """Le taux, les trimestres liquidés et la durée requise que le portage
    écrit au détail de la pension de chacun de ces cas."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage ne se fait pas tourner ici")
    from outils_pont import droit_et_fige

    appels = {}
    for cle in cas:
        statut, _, annee, mois, debut, depart, *_ = CAS[cle]
        # Aux IEG, sédentaire : le sixième des services actifs a ses propres tests.
        siennes = {"invalidite": {"services_actifs_ieg": 0}} if statut == "agent_ieg" else {}
        appels[cle] = ("scenario_actuel.calculer", pont.MOTEUR, pont.CarriereSimple({
            "annee_naissance": annee, "mois_naissance": mois, "jour_naissance": 1,
            "sexe": "H", "affiliation": statut, "age_debut": debut,
            "age_liquidation": depart, "niveau_salaire": 1.0, **siennes, **options}))
    lus, refus = droit_et_fige(appels)
    assert refus == {}
    resultat = {}
    for cle in cas:
        regime = CAS[cle][1]
        pension = next(p for p in lus[cle]["pensions_par_regime"] if p["regime"] == regime)
        lu = DETAIL.search(pension["detail"])
        resultat[cle] = (float(lu.group(1).replace(",", ".")), int(lu.group(2)),
                         int(lu.group(3)))
    return resultat


@pytest.fixture(scope="module")
def details() -> dict[str, tuple[float, int, int]]:
    """Les cas, sans interruption."""
    return _details(CAS)


@pytest.fixture(scope="module")
def details_apres_des_annees_vides() -> dict[str, tuple[float, int, int]]:
    """Les mêmes, dix années passées sans activité."""
    return _details(APRES_DIX_ANNEES_VIDES, interruptions=SANS_ACTIVITE)


@pytest.mark.parametrize("cle", CAS)
def test_la_duree_des_services_s_additionne_puis_s_arrondit_une_fois(details, cle):
    """Les trimestres liquidés sont ceux du total des services, la fraction
    de quarante-cinq jours et plus comptée pour un trimestre."""
    *_, liquides, requis, _ = CAS[cle]
    assert details[cle][1:] == (liquides, requis)


@pytest.mark.parametrize("cle", [cle for cle, cas in CAS.items() if cas[-1] is not None])
def test_la_decote_lit_la_duree_des_services_et_non_les_annees_civiles(details, cle):
    """Le taux, décote comprise, que la durée totale des services laisse."""
    assert details[cle][0] == pytest.approx(CAS[cle][-1], abs=5e-4 + 1e-9)


@pytest.mark.parametrize("cle", APRES_DIX_ANNEES_VIDES)
def test_une_annee_sans_activite_n_est_pas_un_service(details_apres_des_annees_vides, cle):
    """« La durée de service à prendre en compte [...] est la durée de
    l'affiliation » (SNCF, décret n° 2008-639, article 7, I, LEGIARTI000045021349) :
    l'année où l'agent n'a rien fait ni rien touché n'en est pas, et ne valide
    aucun trimestre. Le décompte au jour, depuis le 21 novembre 2026, comptait
    ses douze mois parmi les services."""
    liquides, taux = APRES_DIX_ANNEES_VIDES[cle]
    lu = details_apres_des_annees_vides[cle]
    assert lu[1:] == (liquides, CAS[cle][7])
    if taux is not None:
        assert lu[0] == pytest.approx(taux, abs=5e-4 + 1e-9)
