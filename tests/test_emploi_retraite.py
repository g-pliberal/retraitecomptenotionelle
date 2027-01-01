"""L'activité exercée après le départ, le cumul emploi-retraite (fiches
``cumul_emploi_retraite_et_retraite_progressive``, ``droits_apres_la_premiere_pension``
et ``seconde_pension``).

La saisie la déclare — sa date, sa fin, son statut, son revenu, l'employeur —,
la chronologie la date comme une période d'activité postérieure au départ, et
la carrière en garde les années à part : la première liquidation, que le
départ arrête, ne les voit pas.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle import chronologie as chrono
from retraite_notionnelle import pont
from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import ErreurSite

import facade
from facade import Carriere, Simulateur
from outils_pont import refus_de_la_saisie, saisie_du_portage


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


#: L'assurée naît le 15 janvier : le jour se déclare, puisque les dates de
#: l'activité et du cumul se comptent depuis lui ; celui que la présomption
#: pose a son test (``test_chronologie.py`` ; feuille de route, action 135,
#: levier 2).
BASE = {"naissance": "1960-01-15", "sexe": "F", "debut": "20", "liquidation": "62",
        "unite_revenu": "moyen", "salaire": "1"}

#: Deux ans d'activité après le départ, chez un autre employeur, à la moitié
#: du salaire moyen.
EMPLOI = {"age": 63.0, "fin": 65.0, "affiliation": "salarie_prive_non_cadre",
          "niveau_salaire": 0.5, "employeur": "autre"}


def _carriere(simulateur: Simulateur, emploi: dict | None = EMPLOI) -> Carriere:
    return Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier("salarie_prive_non_cadre", 20.0)],
        age_liquidation=62, macro=simulateur.macro, jour_naissance=15,
        emploi_retraite=emploi)


# -- la saisie ----------------------------------------------------------------------

def test_la_saisie_porte_l_activite_apres_le_depart():
    saisie = saisie_du_portage({**BASE, "emploi_retraite": "2023-03",
                                "emploi_retraite_fin": "2025-01",
                                "emploi_retraite_salaire": "0.5",
                                "emploi_retraite_employeur": "dernier"})
    assert saisie.emploi_retraite_declare() == {
        "age": pytest.approx(63 + 1 / 12), "fin": pytest.approx(64 + 11 / 12),
        "affiliation": "salarie_prive_non_cadre", "niveau_salaire": 0.5,
        "employeur": "dernier"}
    requete = saisie.requete()
    for morceau in ("emploi_retraite=2023-03", "emploi_retraite_fin=2025-01",
                    "emploi_retraite_salaire=0.5", "emploi_retraite_employeur=dernier"):
        assert morceau in requete
    # Sans statut ni revenu, ceux du dernier métier.
    defaut = saisie_du_portage({**BASE, "emploi_retraite": "2023-03",
                                "emploi_retraite_fin": "2025-01"})
    assert defaut.emploi_retraite_declare()["niveau_salaire"] == 1.0
    assert "emploi_retraite_employeur" not in defaut.requete()


@pytest.mark.parametrize("champs, message", [
    ({"emploi_retraite_fin": "2025-01"}, "dites aussi quand elle commence"),
    ({"emploi_retraite": "2021-01", "emploi_retraite_fin": "2025-01"}, "elle suit le départ"),
    ({"emploi_retraite": "2023-03"}, "dites quand elle finit"),
    ({"emploi_retraite": "2023-03", "emploi_retraite_fin": "2023-02"},
     "elle finit après avoir commencé"),
    ({"emploi_retraite": "2023-03", "emploi_retraite_fin": "2024-02",
      "emploi_retraite_statut": "maladie"}, "n'est pas une activité"),
    ({"emploi_retraite": "2023-03", "emploi_retraite_fin": "2024-02",
      "emploi_retraite_salaire": "20"}, "entre 0,1 et 10 fois"),
])
def test_la_saisie_refuse_une_activite_qui_ne_se_tient_pas(champs, message):
    with pytest.raises(ErreurSite, match=refus_de_la_saisie(message)):
        saisie_du_portage({**BASE, **champs})


# -- la chronologie et la carrière ------------------------------------------------

def test_la_chronologie_date_l_activite_apres_le_depart(simulateur):
    carriere = _carriere(simulateur)
    fait = chrono.emploi_retraite(carriere.chronologie, carriere.personne)
    assert fait["sorte"] == chrono.EMPLOI and fait["attributs"]["apres_depart"]
    assert (fait["debut"], fait["fin"]) == ("2023-02-01", "2025-02-01")
    assert fait not in chrono.periodes(carriere.chronologie, carriere.personne)
    assert facade.fait(carriere, "emploi_retraite") == {
        "debut": DateMois(2023, 2), "fin": DateMois(2025, 2),
        "affiliation": "salarie_prive_non_cadre", "employeur": "autre"}


def test_la_carriere_garde_ses_annees_a_part(simulateur):
    """Les années d'après le départ ne sont pas des lignes : la première
    liquidation ne les voit pas, et les copies de la carrière les gardent."""
    avec, sans = _carriere(simulateur), _carriere(simulateur, None)
    assert [l.annee for l in avec.lignes] == [l.annee for l in sans.lignes]
    assert [l.annee for l in avec.lignes_apres_depart] == [2023, 2024, 2025]
    premiere = avec.lignes_apres_depart[0]
    assert premiere.fraction_annee == pytest.approx(11 / 12)
    assert premiere.trimestres_valides <= 3
    assert (facade.liquidee_au(avec, DateMois(2023, 1)).lignes_apres_depart
            == avec.lignes_apres_depart)
    assert facade.avec_lignes(avec, avec.lignes).lignes_apres_depart == avec.lignes_apres_depart
    moteur = simulateur.scenario_actuel
    assert (moteur.calculer(avec).pension_annuelle
            == pytest.approx(moteur.calculer(sans).pension_annuelle))


# -- le cumul (droit/cumul.py) ------------------------------------------------------

from facade import cumul  # noqa: E402


def _cumul(simulateur: Simulateur, naissance: int, depart: float, emploi: dict,
           metiers: list[Metier] | None = None):
    """Le cumul que l'échéancier calcule pour cette carrière, d'une assurée
    née le 15 janvier, et l'échéancier."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F",
        metiers=metiers or [Metier("salarie_prive_non_cadre", 26.0)],
        age_liquidation=depart, macro=simulateur.macro, jour_naissance=15,
        emploi_retraite=emploi)
    echeancier = simulateur.echeancier(carriere)
    return echeancier.au_depart.cumul, echeancier


def _emploi(age: float, fin: float, employeur: str = "autre",
            affiliation: str = "salarie_prive_non_cadre", niveau: float = 1.0) -> dict:
    return {"age": age, "fin": fin, "affiliation": affiliation, "niveau_salaire": niveau,
            "employeur": employeur}


def _pension(tranche, regime):
    return next(p for p in tranche.par_regime if p.regime == regime)


def test_le_cumul_integral_sert_la_pension_entiere(simulateur):
    """Toutes les pensions liquidées, à l'âge légal avec la durée : rien ne se
    réduit, ni la base ni l'Agirc-Arrco, et le délai de six mois ne joue pas."""
    resultat, _ = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 64, "dernier"),
                         [Metier("salarie_prive_non_cadre", 20.0)])
    assert resultat.integral_depuis == resultat.debut
    assert {p.statut for t in resultat.tranches for p in t.par_regime} == {cumul.INTEGRAL}
    assert resultat.non_servi == 0


def test_la_retraite_agirc_arrco_d_un_depart_a_venir_est_relevee_une_fois_l_an(simulateur):
    """L'Agirc-Arrco relève son point au 1er novembre. Partie en mai 2030, l'assurée
    travaille en février 2031 : sa retraite a reçu le relèvement de novembre 2030, comme
    sa pension du régime général la revalorisation du 1er janvier, et rien de plus."""
    resultat, echeancier = _cumul(simulateur, 1966, 64.25, _emploi(65, 67))
    au_depart = {p.regime: p.montant for p in echeancier.au_depart.pensions_par_regime}
    tranche = resultat.tranches[0]
    assert tranche.debut.annee == 2031
    for regime in ("regime_general", "agirc_arrco"):
        assert 12 * _pension(tranche, regime).montant == pytest.approx(
            au_depart[regime] * simulateur.macro.coefficient_prix(2030, 2031), rel=1e-3), regime


def test_le_retraite_anticipe_d_avant_juillet_2011_cumule_entierement_a_60_ans(simulateur):
    """Les âges de la loi n° 2010-1330 ne valent que pour les pensions prenant
    effet à compter du 1er juillet 2011 (article 118, II, LEGIARTI000023024205) :
    pour une pension d'avant, l'âge de L. 351-1 et celui du 1° de L. 351-8, que
    L. 161-22 nomme pour le cumul intégral, sont soixante et soixante-cinq ans.
    Circulaires Cnav n° 2011/61 et 2012/27, point 33 : « Il convient de retenir
    les âges en vigueur à la date d'effet de la retraite anticipée, c'est-à-dire
    60 ans (âge légal) ou 65 ans (âge d'obtention du taux plein) » (action 175,
    écart lourd n° 5 des circulaires). Née le 15 janvier 1953, au travail dès
    quatorze ans, partie en carrière longue à cinquante-huit ans, en février
    2011 : elle cumule entièrement dès sa reprise, à soixante ans et demi, quand
    l'âge de sa génération, soixante et un ans et deux mois, l'aurait plafonnée
    jusqu'en mars 2014."""
    resultat, echeancier = _cumul(simulateur, 1953, 58.0, _emploi(60.5, 62),
                                  [Metier("salarie_prive_non_cadre", 14.0)])
    assert echeancier.au_depart.liquidation_ouverte
    assert resultat.integral_depuis == resultat.debut
    assert {p.statut for t in resultat.tranches for p in t.par_regime} == {cumul.INTEGRAL}


def test_le_portage_cumule_entierement_le_retraite_anticipe_d_avant_juillet_2011():
    """La même, saisie au simulateur : le portage la fait cumuler entièrement dès
    sa reprise d'août 2013, avant les soixante et un ans et deux mois de sa
    génération (le résultat entier est celui que le témoin des sorties fige)."""
    import shutil

    from outils_sorties import sortie_figee

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    resultat, = sortie_figee("simuler.mjs", [{
        "sexe": "F", "naissance": "1953-01-15", "debut": "14", "liquidation": "58",
        "emploi_retraite": "2013-08", "emploi_retraite_fin": "2015-01"}])
    cumul_du_portage = resultat["scenarios"]["actuel"]["cumul"]
    assert cumul_du_portage["integral_depuis"] == "2013-08-01", cumul_du_portage["integral_depuis"]


def test_le_cumul_plafonne_reduit_chaque_pension_de_base_du_depassement(simulateur):
    """Première pension de 2022 sans la durée : les pensions et le revenu, à son
    assiette de CSG, passent le plafond ; la pension du régime général perd le
    dépassement, l'Agirc-Arrco est suspendue (D. 161-2-16, II)."""
    resultat, _ = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 64))
    assert resultat.integral_depuis is None
    for tranche in resultat.tranches:
        base = _pension(tranche, "regime_general")
        assert base.statut == cumul.REDUITE
        assert base.regle == cumul.REDUCTION_2015
        depassement = (tranche.pensions + tranche.revenu * cumul.assiette_csg(tranche.debut.annee)
                       - base.plafond)
        assert base.reduction == pytest.approx(min(base.montant, depassement))
        assert base.plafond >= 1.6 * simulateur.macro.smic_horaire(tranche.debut.annee) * 1820 / 12
        assert _pension(tranche, "agirc_arrco").statut == cumul.SUSPENDUE


def test_le_dernier_employeur_attend_six_mois(simulateur):
    """Retour chez le dernier employeur trois mois après la pension de mai 2022 :
    rien n'est dû jusqu'à fin octobre, le sixième mois ; le plafond joue ensuite
    (D. 161-2-15)."""
    resultat, _ = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 63.5, "dernier"))
    premiere = resultat.tranches[0]
    assert (premiere.debut, premiere.fin) == (DateMois(2022, 8), DateMois(2022, 11))
    assert {p.statut for p in premiere.par_regime} == {cumul.NON_DUE}
    assert premiere.reduction == pytest.approx(premiere.pensions)
    assert resultat.tranches[1].statut != cumul.NON_DUE


def test_la_premiere_pension_d_avant_2015_est_suspendue(simulateur):
    """La première pension de 2011 garde la rédaction de L. 161-22 qui suspend :
    au-delà du plafond, rien n'est servi."""
    resultat, _ = _cumul(simulateur, 1951, 60.5, _emploi(61, 62))
    for tranche in resultat.tranches:
        base = _pension(tranche, "regime_general")
        assert (base.statut, base.regle) == (cumul.SUSPENDUE, cumul.LIBERALISE_2009)
        assert base.reduction == pytest.approx(base.montant)


def test_la_reduction_du_depassement_attend_avril_2017(simulateur):
    """La première pension de 2016 est suspendue jusqu'en mars 2017, puis
    réduite du dépassement : le décret de la réduction (n° 2017-416) ne vaut que
    pour les activités exercées depuis le 1er avril 2017."""
    resultat, _ = _cumul(simulateur, 1954, 62.0, _emploi(62.5, 64))
    statuts = {(t.debut, _pension(t, "regime_general").statut,
                _pension(t, "regime_general").regle) for t in resultat.tranches}
    avant = {s for s in statuts if s[0] < DateMois(2017, 4)}
    apres = {s for s in statuts if s[0] >= DateMois(2017, 4)}
    assert avant and {(s[1], s[2]) for s in avant} == {(cumul.SUSPENDUE, cumul.PREMIERES_2015)}
    assert apres and {(s[1], s[2]) for s in apres} == {(cumul.REDUITE, cumul.REDUCTION_2015)}


@pytest.mark.exterieure("Cnav, circulaire n° 2017/41, point 2.10")
@pytest.mark.parametrize("metier, pensions, revenu, premier_mois", [
    ("salarie_prive_non_cadre", {"regime_general": 10800.0, "arrco": 9600.0},
     12 * 1000 / 0.9825, 4),
    ("artisan", {"rsi": 10800.0}, 39228 / 2 + 12 * 331.57, 1),
])
def test_la_reduction_du_depassement_vaut_aussi_pour_la_premiere_pension_d_avant_2015(
        simulateur, metier, pensions, revenu, premier_mois):
    """« Les pensions servies par ces régimes sont réduites à due concurrence du dépassement »
    vient de l'article 20 de la loi n° 2014-40, que l'article 19, VIII, ne réserve pas aux
    premières pensions de 2015. Son décret la fait jouer pour l'activité salariée du 1er avril
    2017 et pour les revenus non salariés de 2017 (n° 2017-416, article 3) : elle « s'applique
    pour les activités exercées à compter du 1er avril 2017 » (circulaire Cnav 2017/41, point
    2.10). La pension de mai 2014, 900 € par mois, suspendue jusque-là, ne perd plus que le
    dépassement : 331,57 € dans l'exemple de la circulaire, où les pensions et 1 000 € de revenus
    font 2 700 € pour une limite de 2 368,43 € ; autant à l'artisane qui gagne chaque mois
    331,57 € de plus que la moitié du plafond de la sécurité sociale, 39 228 €."""
    resultat = _cumul_prete(
        simulateur, 1953, 61.25, [Metier(metier, 26.0, 0.5)],
        _emploi(62 + 11 / 12, 64 + 11 / 12, affiliation=metier), pensions,
        {2016: 60000.0, 2017: revenu})
    regime = next(iter(pensions))
    sorts = {(tranche.debut.plus_mois(k)): (p.statut, p.regle, p.motif, round(p.reduction, 2))
             for tranche in resultat.tranches for p in [_pension(tranche, regime)]
             for k in range(tranche.mois)}
    avant = {sort for mois, sort in sorts.items() if mois < DateMois(2017, premier_mois)}
    apres = {sort for mois, sort in sorts.items() if DateMois(2017, premier_mois) <= mois
             < DateMois(2018, 1)}
    assert (cumul.SUSPENDUE, cumul.LIBERALISE_2009, "depassement", 900.0) in avant
    assert {regle for _, regle, _, _ in avant} == {cumul.LIBERALISE_2009}
    assert apres == {(cumul.REDUITE, cumul.REDUCTION_2015, "depassement", 331.57)}


@pytest.mark.exterieure("Cnav, circulaire n° 2017/41, point 2.4.2")
@pytest.mark.parametrize("autre_metier, pensions", [
    ("fonctionnaire_etat", {"arrco": 9600.0, "fonction_publique_etat": 18000.0}),
    ("fonctionnaire_territorial_hospitalier", {"arrco": 9600.0, "cnracl": 18000.0}),
    ("artisan", {"arrco": 9600.0, "cancava": 6000.0}),
    ("marin", {"arrco": 9600.0, "marins": 12000.0}),
    ("agent_sncf", {"sncf": 9600.0}),
    ("personnel_navigant", {"crpnpac": 9600.0}),
])
def test_le_plafond_du_salarie_ne_compte_que_les_pensions_de_ses_regimes(
        simulateur, autre_metier, pensions):
    """Le plafond compare aux revenus les pensions « servies par ces mêmes régimes » — général,
    des salariés agricoles, spéciaux « au sens de l'article L. 711-1 » — « ainsi que par les
    régimes complémentaires légalement obligatoires » (L. 161-22, deuxième alinéa). La circulaire
    Cnav 2017/41 (point 2.4.2) nomme la SNCF et la caisse des navigants, non la fonction publique,
    les marins ni les artisans. Dans son exemple, 900 € et 800 € de pensions et 1 000 € de revenus
    font 331,57 € de plus que la limite, 2 368,43 € : la pension d'un régime qu'elle ne nomme pas
    n'y change rien."""
    resultat = _cumul_prete(
        simulateur, 1954, 62.25, [Metier(autre_metier, 26.0, 0.5),
                                  Metier("salarie_prive_non_cadre", 46.0, 0.5)],
        _emploi(62 + 11 / 12, 63 + 11 / 12), {"regime_general": 10800.0, **pensions},
        {2017: 12 * 1000 / 0.9825})
    depuis_avril = [t for t in resultat.tranches if t.debut >= DateMois(2017, 4)]
    assert {round(_pension(t, "regime_general").reduction, 2) for t in depuis_avril} == {331.57}


@pytest.mark.parametrize("pension, coefficient", [
    (1500.0, 1.01), (2005.0, 1.008), (2010.0, 1.006), (2013.0, 1.004), (2500.0, 1.003)])
def test_le_dernier_salaire_suit_la_revalorisation_de_2020_de_la_pension(
        simulateur, pension, coefficient):
    """Le dernier salaire, l'autre plafond, est « revalorisé [...] dans les mêmes conditions que les
    pensions servies par le régime » où il a cotisé (D. 161-2-8). Celles de janvier 2020 le sont de
    1 % à qui touchait 2 000 € par mois au plus en décembre 2019, de 0,8 % jusqu'à 2 008 €, de
    0,6 % jusqu'à 2 012 €, de 0,4 % jusqu'à 2 014 €, de 0,3 % au-delà (loi n° 2019-1446, article 81 ;
    circulaire Cnav 2020/9). La salariée partie en mai 2019, au salaire moyen, a donc en 2020 un
    plafond d'autant plus haut que sa retraite est petite ; la page refusait sa saisie."""
    resultat = _cumul_prete(
        simulateur, 1957, 62 + 3 / 12, [Metier("salarie_prive_non_cadre", 30.0)],
        _emploi(62 + 5 / 12, 63 + 11 / 12), {"regime_general": 12 * pension},
        dict.fromkeys(range(2019, 2022), 60000.0))
    plafonds = {t.debut.annee: _pension(t, "regime_general").plafond for t in resultat.tranches}
    assert plafonds[2019] > 1.6 * 10.03 * 1820 / 12
    assert plafonds[2020] / plafonds[2019] == pytest.approx(coefficient)


def test_la_retraite_de_decembre_2019_revalorise_le_dernier_salaire(simulateur):
    """La même, sur la retraite que le modèle sert : le régime général et l'Arrco d'une salariée
    au salaire moyen pendant trente-deux ans, moins de 2 000 € par mois."""
    resultat, _ = _cumul(simulateur, 1957, 62 + 3 / 12, _emploi(62 + 5 / 12, 63 + 11 / 12),
                         [Metier("salarie_prive_non_cadre", 30.0)])
    plafonds = {t.debut.annee: _pension(t, "regime_general").plafond for t in resultat.tranches}
    assert plafonds[2020] / plafonds[2019] == pytest.approx(1.01)


def test_le_plafond_compte_la_majoration_pour_enfants_des_pensions_qu_il_compte(simulateur):
    """« Sont également pris en compte les avantages accessoires de ces pensions » (D. 161-2-11) :
    la mère de trois enfants, fonctionnaire de l'État puis contractuelle, a 10 % de plus sur
    chacune de ses trois pensions ; le plafond du régime général compte ceux de ses pensions du
    régime général et de l'Ircantec, non ceux de la pension de l'État."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1958, sexe="F", jour_naissance=15, age_liquidation=62.25,
        metiers=[Metier("fonctionnaire_etat", 30.0, 0.7), Metier("contractuel_public", 46.0, 0.7)],
        macro=simulateur.macro, nombre_enfants=3, naissances_enfants=(1982, 1984, 1986),
        emploi_retraite=_emploi(62.5, 62 + 10 / 12, niveau=0.8))
    depart = simulateur.echeancier(carriere).au_depart
    tranche = next(t for t in depart.cumul.tranches if t.debut.annee == 2020)
    general, ircantec = _pension(tranche, "regime_general"), _pension(tranche, "ircantec")
    revenu = next(l.revenu for l in carriere.lignes_apres_depart) / tranche.mois
    assert general.motif == "depassement"
    assert _pension(tranche, "fonction_publique_etat").montant > 0
    assert general.reduction == pytest.approx(
        1.1 * (general.montant + ircantec.montant) + 0.9825 * revenu - general.plafond)


@pytest.mark.parametrize("employeur, statut", [("dernier", cumul.NON_DUE),
                                               ("autre", cumul.LIBRE)])
def test_avant_2004_seul_le_dernier_employeur_prive_de_la_pension(simulateur, employeur,
                                                                   statut):
    """La pension de 1995 suppose la rupture avec l'employeur : chez lui, elle
    n'est pas servie ; chez un autre, elle l'est entière."""
    resultat, _ = _cumul(simulateur, 1934, 61.0, _emploi(61.5, 63, employeur),
                         [Metier("salarie_prive_non_cadre", 20.0)])
    assert {_pension(t, "regime_general").statut for t in resultat.tranches} == {statut}
    assert {_pension(t, "regime_general").regle for t in resultat.tranches} == {
        cumul.RUPTURE_1983}


def test_le_fonctionnaire_perd_l_excedent_sur_le_tiers_de_sa_pension(simulateur):
    """L. 85 : l'excédent des revenus de l'année sur le tiers de la pension et la
    moitié du minimum garanti est déduit de la pension, réparti sur les mois
    d'activité de l'année."""
    resultat, _ = _cumul(simulateur, 1962, 62.5,
                         _emploi(63, 64.5, affiliation="contractuel_public"),
                         [Metier("fonctionnaire_etat", 24.0)])
    moteur = simulateur.scenario_actuel
    for tranche in resultat.tranches:
        pension = _pension(tranche, "fonction_publique_etat")
        assert pension.regle == cumul.FP_2015
        annee = tranche.debut.annee
        plafond = (pension.montant * 12 / 3
                   + moteur.minimum_garanti.reference(annee)[0] / 2)
        mois = sum(t.mois for t in resultat.tranches if t.debut.annee == annee)
        attendue = min(pension.montant, max(0.0, tranche.revenu * mois - plafond) / mois)
        assert pension.reduction == pytest.approx(attendue)
        assert pension.plafond == pytest.approx(plafond / 12)


@pytest.mark.parametrize("naissance, depart, regles", [
    (1952, 60.0, {(cumul.LIBRE, cumul.FP_2009, "employeur_prive")}),
    (1962, 62.5, {(cumul.REDUITE, cumul.FP_2015, "depassement"),
                  (cumul.PLAFONNEE, cumul.FP_2015, "sous_le_plafond")}),
])
def test_le_civil_parti_depuis_2015_est_plafonne_chez_tout_employeur(simulateur, naissance,
                                                                     depart, regles):
    """Le fonctionnaire civil parti en 2012 travaille librement dans le privé ;
    pour une première pension de 2015 ou après, tout employeur compte (L. 84 de
    2014) : l'excédent se déduit, et la dernière année, d'un mois, reste sous le
    plafond."""
    resultat, _ = _cumul(simulateur, naissance, depart, _emploi(depart + 0.5, depart + 1.5),
                         [Metier("fonctionnaire_etat", 24.0)])
    pensions = [_pension(t, "fonction_publique_etat") for t in resultat.tranches]
    assert {(p.statut, p.regle, p.motif) for p in pensions} == regles


def test_chaque_regime_ne_reduit_que_ses_pensions(simulateur):
    """Le salarié devenu artisan garde sa pension entière ; l'artisan redevenu
    artisan perd ce qui dépasse la moitié du plafond de la sécurité sociale
    (L. 634-6), sur la pension des régimes alignés que le régime général sert."""
    salarie, _ = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 64, affiliation="artisan"))
    assert {(p.statut, p.motif) for t in salarie.tranches for p in t.par_regime} == {
        (cumul.LIBRE, "autre_regime")}
    artisan, _ = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 64, affiliation="artisan"),
                        [Metier("artisan", 26.0)])
    for tranche in artisan.tranches:
        base = _pension(tranche, "regime_general")
        seuil = simulateur.macro.plafond_securite_sociale(tranche.debut.annee) / 2 / 12
        assert base.plafond == pytest.approx(seuil)
        assert base.reduction == pytest.approx(min(base.montant, tranche.revenu - seuil))


#: La pension complémentaire de l'artisan et du commerçant : le RCI, et les
#: points du RCO des artisans et du NRCO des commerçants, qu'il sert depuis
#: 2013 (fiche ``cumul_emploi_retraite_complementaire_des_independants``).
COMPLEMENTAIRES_DES_INDEPENDANTS = ("rci", "rco_artisans", "nric")


def _complementaires(tranche):
    return [p for p in tranche.par_regime if p.regime in COMPLEMENTAIRES_DES_INDEPENDANTS]


@pytest.mark.parametrize("naissance, depart, metier, base, complementaires", [
    (1949, 60.5, "artisan", "rsi", {"rco_artisans"}),
    (1952, 61.0, "artisan", "rsi", {"rci", "rco_artisans"}),
    (1952, 61.0, "commercant", "rsi", {"rci", "nric"}),
])
def test_la_complementaire_de_l_independant_est_suspendue_avec_sa_base(
        simulateur, naissance, depart, metier, base, complementaires):
    """Première pension d'avant 2015 : au-delà de la moitié du plafond de la
    sécurité sociale, la pension de base est suspendue (L. 634-6 de 2008), et
    « le service de la pension de vieillesse complémentaire est suspendu pour
    la même durée » — règlements du RCO et du NRCO de 2009, articles 23, II,
    et 10, que la caisse applique depuis le 1er janvier 2009, puis du RCI,
    article 27, de 2013 : rien n'est servi, ni du RCI, ni des points qu'il a
    repris."""
    resultat, _ = _cumul(simulateur, naissance, depart,
                         _emploi(depart + 0.5, depart + 2, affiliation=metier),
                         [Metier(metier, 26.0)])
    assert resultat.tranches
    for tranche in resultat.tranches:
        assert _pension(tranche, base).statut == cumul.SUSPENDUE
        servies = _complementaires(tranche)
        assert {p.regime for p in servies} == complementaires
        for pension in servies:
            assert (pension.statut, pension.regle, pension.motif) == (
                cumul.SUSPENDUE, cumul.RCI_2009, "depassement")
            assert pension.reduction == pytest.approx(pension.montant)
            assert pension.plafond == pytest.approx(_pension(tranche, base).plafond)


def test_avant_2009_la_complementaire_de_l_independant_est_servie_entiere(simulateur):
    """Avant les règlements de 2009, la règle de service de la complémentaire
    n'est pas lue : le modèle la sert entière, et le dit par sa version
    supposée."""
    resultat, _ = _cumul(simulateur, 1942, 60.5, _emploi(61, 62.5, affiliation="artisan"),
                         [Metier("artisan", 26.0)])
    assert {t.debut.annee for t in resultat.tranches} <= set(range(2003, 2009))
    assert {(p.regime, p.statut, p.regle, p.motif, p.reduction)
            for t in resultat.tranches for p in _complementaires(t)} == {
        ("rco_artisans", cumul.LIBRE, cumul.RCI_AVANT_2009, "non_lue", 0.0)}


def test_la_complementaire_n_est_reduite_comme_sa_base_que_depuis_juillet_2024(simulateur):
    """Première pension de 2022, artisane à 60 % du salaire moyen d'août 2022 à
    janvier 2025 : sa pension de base perd le dépassement de la moitié du
    plafond (D. 634-11-2, D. 634-11-5). Jusqu'en juin 2024, l'article 27 ne
    suspend la complémentaire qu'avec la base, que rien ne suspend plus : elle
    est servie entière. L'arrêté du 19 juin 2024 rend « applicables au service
    de la pension » du RCI « les dispositions de la section 3 » du code, en
    vigueur le 26 juin : depuis juillet, elle perd elle aussi le dépassement
    entier, réparti entre ses points du RCI et du RCO."""
    resultat, _ = _cumul(simulateur, 1960, 62.25,
                         _emploi(62.5, 65, affiliation="artisan", niveau=0.6),
                         [Metier("artisan", 26.0)])
    juillet = DateMois(2024, 7)
    assert {t.debut < juillet for t in resultat.tranches} == {True, False}
    assert juillet in {t.debut for t in resultat.tranches}
    for tranche in resultat.tranches:
        seuil = simulateur.macro.plafond_securite_sociale(tranche.debut.annee) / 2 / 12
        depassement = tranche.revenu - seuil
        assert _pension(tranche, "regime_general").statut == cumul.REDUITE
        servies = _complementaires(tranche)
        assert {p.regime for p in servies} == {"rci", "rco_artisans"}
        total = sum(p.montant for p in servies)
        assert 0 < depassement < total
        if tranche.debut < juillet:
            assert {(p.statut, p.regle, p.motif, p.reduction) for p in servies} == {
                (cumul.PLAFONNEE, cumul.RCI_2009, "base_reduite", 0.0)}
            continue
        for pension in servies:
            assert (pension.statut, pension.regle, pension.motif) == (
                cumul.REDUITE, cumul.RCI_2024, "depassement")
            assert pension.plafond == pytest.approx(seuil)
            assert pension.reduction == pytest.approx(depassement * pension.montant / total)


def test_en_cumul_integral_la_complementaire_de_l_independant_est_entiere(simulateur):
    """L'artisane partie en 2022 avec la durée requise, toutes ses pensions
    liquidées : « L'assuré peut bénéficier du service intégral de sa pension
    de vieillesse complémentaire lorsque les conditions [du cumul intégral]
    sont remplies » (article 27)."""
    resultat, _ = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 64, affiliation="artisan"),
                         [Metier("artisan", 20.0)])
    assert {(p.statut, p.regle) for t in resultat.tranches for p in _complementaires(t)} == {
        (cumul.INTEGRAL, cumul.RCI_2009)}


def test_l_activite_salariee_laisse_la_complementaire_de_l_independant_entiere(simulateur):
    """L'ancienne artisane salariée après son départ : l'article 27 ne vise que
    « les activités relevant des régimes des professions artisanales,
    industrielles et commerciales », la section 3 que l'activité indépendante
    (L. 634-6) ; sa complémentaire est servie entière, avant comme après juin
    2024."""
    resultat, _ = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 65),
                         [Metier("artisan", 26.0)])
    assert {(p.statut, p.motif) for t in resultat.tranches for p in _complementaires(t)} == {
        (cumul.LIBRE, "autre_regime")}
    assert any(t.debut >= DateMois(2024, 7) for t in resultat.tranches)


def test_la_premiere_pension_de_2027_reduit_la_complementaire_apres_la_base(simulateur):
    """Carrière longue d'artisane, partie en 2028, à 60 % du salaire moyen :
    avant l'âge légal, la réduction de tout le revenu « est appliquée, par
    priorité, sur les pensions versées par les régimes de retraite de base »
    (L. 161-22, III, A, de 2027), auquel le règlement du RCI soumet sa pension
    depuis le 1er janvier 2027 : la complémentaire ne perd que ce que la base
    n'absorbe pas, au prorata de ses points ; passé l'âge légal, le seuil
    n'étant pas publié, elle est servie entière, comme la base."""
    resultat, _ = _cumul(simulateur, 1968, 60.0,
                         _emploi(61, 64, affiliation="artisan", niveau=0.6),
                         [Metier("artisan", 17.0)])
    avant = [t for t in resultat.tranches
             if _pension(t, "regime_general").statut == cumul.REDUITE]
    assert avant and len(avant) < len(resultat.tranches)
    for tranche in resultat.tranches:
        servies = _complementaires(tranche)
        assert {p.regle for p in servies} == {cumul.RCI_2027}
        if tranche not in avant:
            assert {p.statut for p in servies} == {cumul.SEUIL_NON_PUBLIE}
            continue
        base = _pension(tranche, "regime_general")
        revenu = tranche.revenu * cumul.assiette_csg(tranche.debut.annee)
        total = sum(p.montant for p in servies)
        reste = revenu - base.montant
        assert base.reduction == pytest.approx(base.montant)
        assert 0 < reste < total
        for pension in servies:
            assert (pension.statut, pension.motif) == (cumul.REDUITE, "avant_l_age_legal")
            assert pension.reduction == pytest.approx(reste * pension.montant / total)


def test_la_premiere_pension_de_2027_reduit_d_abord_la_base(simulateur):
    """La même, à 40 % du salaire moyen : son revenu n'épuise pas sa pension de
    base, qui absorbe toute la réduction ; la complémentaire est servie
    entière."""
    resultat, _ = _cumul(simulateur, 1968, 60.0,
                         _emploi(61, 64, affiliation="artisan", niveau=0.4),
                         [Metier("artisan", 17.0)])
    avant = [t for t in resultat.tranches
             if _pension(t, "regime_general").statut == cumul.REDUITE]
    assert avant
    for tranche in avant:
        assert _pension(tranche, "regime_general").reduction < _pension(
            tranche, "regime_general").montant
        assert {(p.statut, p.regle, p.motif, p.reduction) for p in _complementaires(tranche)} == {
            (cumul.PLAFONNEE, cumul.RCI_2027, "imputee_sur_la_base", 0.0)}


def test_la_premiere_pension_de_2027_est_reduite_de_tout_le_revenu_avant_l_age_legal(
        simulateur):
    """Carrière longue partie en 2028 : avant l'âge légal, la pension est réduite de
    tout le revenu ; ensuite, le seuil de 2027 n'étant pas publié, elle est
    servie entière, et le cumul le dit."""
    resultat, _ = _cumul(simulateur, 1968, 60.0, _emploi(61, 64),
                         [Metier("salarie_prive_non_cadre", 17.0)])
    statuts = [_pension(t, "regime_general").statut for t in resultat.tranches]
    assert statuts[0] == cumul.REDUITE
    assert statuts[-1] == cumul.SEUIL_NON_PUBLIE
    assert {_pension(t, "regime_general").regle for t in resultat.tranches} == {
        cumul.AGES_2027}


# -- les autres complémentaires : l'Ircantec, la RCO agricole, les sections libérales --


def _servies(resultat, regime):
    """Ce que chaque tranche fait de la pension de ce régime."""
    return [(t, _pension(t, regime)) for t in resultat.tranches
            if any(p.regime == regime for p in t.par_regime)]


def _liberale(metier: str) -> list[Metier]:
    """Une carrière libérale de trente ans, après quatre ans de salariat : la
    durée qu'elle valide reste sous la durée requise, et le cumul n'est pas
    intégral à l'âge légal."""
    return [Metier("salarie_prive_non_cadre", 26.0), Metier(metier, 30.0)]


def test_l_ircantec_suit_l_161_22_pour_l_activite_qui_y_cotise(simulateur):
    """Arrêté du 30 décembre 1970, article 14, depuis 2004 : « La reprise
    d'activité est autorisée dans les conditions prévues à l'article L. 161-22 »,
    puis, depuis 2011, le cumul « avec l'exercice d'une activité professionnelle
    entraînant un assujettissement à l'IRCANTEC ». L'agente contractuelle partie
    en 2011, de nouveau contractuelle au-delà du plafond : sa pension du régime
    général est suspendue, son allocation de l'Ircantec aussi."""
    resultat, _ = _cumul(simulateur, 1951, 60.5,
                         _emploi(61, 62, affiliation="contractuel_public"),
                         [Metier("contractuel_public", 26.0)])
    servies = _servies(resultat, "ircantec")
    assert servies
    for tranche, ircantec in servies:
        assert _pension(tranche, "regime_general").statut == cumul.SUSPENDUE
        assert (ircantec.statut, ircantec.regle, ircantec.motif) == (
            cumul.SUSPENDUE, cumul.IRCANTEC_2004, "depassement")
        assert ircantec.reduction == pytest.approx(ircantec.montant)


def test_l_ircantec_se_reduit_du_depassement_jusqu_en_2020(simulateur):
    """Première pension de 2020, contractuelle d'août 2020 à décembre 2021 :
    jusqu'en décembre 2020, l'article 14 applique L. 161-22 entier, dont le
    troisième alinéa — « chacune des pensions servies par ces régimes est
    réduite à due concurrence du dépassement » ; depuis l'arrêté du 16 décembre
    2020, en vigueur le 19, il l'applique « à l'exception de son troisième
    alinéa », et l'Ircantec « continue de vous verser la totalité » (sa page du
    cumul emploi-retraite) : servie entière quand la base est réduite."""
    resultat, _ = _cumul(simulateur, 1958, 62.25,
                         _emploi(62.5, 64, affiliation="contractuel_public"),
                         [Metier("contractuel_public", 26.0)])
    janvier = DateMois(2021, 1)
    servies = _servies(resultat, "ircantec")
    assert {t.debut < janvier for t, _ in servies} == {True, False}
    for tranche, ircantec in servies:
        base = _pension(tranche, "regime_general")
        assert (base.statut, base.regle) == (cumul.REDUITE, cumul.REDUCTION_2015)
        depassement = (tranche.pensions + tranche.revenu * cumul.assiette_csg(tranche.debut.annee)
                       - base.plafond)
        if tranche.debut < janvier:
            assert (ircantec.statut, ircantec.regle, ircantec.motif) == (
                cumul.REDUITE, cumul.IRCANTEC_2004, "depassement")
            assert ircantec.reduction == pytest.approx(min(ircantec.montant, depassement))
        else:
            assert (ircantec.statut, ircantec.regle, ircantec.motif, ircantec.reduction) == (
                cumul.PLAFONNEE, cumul.IRCANTEC_2020, "sans_le_troisieme_alinea", 0.0)


@pytest.mark.parametrize("naissance, depart, emploi, attendu", [
    (1951, 60.5, _emploi(61, 62), (cumul.LIBRE, "", "autre_regime")),
    (1938, 62.0, _emploi(62.5, 64, affiliation="contractuel_public"),
     (cumul.LIBRE, "servie_entiere_avant_2004", "non_lue")),
])
def test_hors_de_son_champ_ou_avant_2004_l_ircantec_est_entiere(simulateur, naissance, depart,
                                                                  emploi, attendu):
    """L'ancienne contractuelle salariée du privé : l'article 14 ne vise que
    l'activité qui cotise à l'Ircantec, son allocation est servie entière. Avant
    2004, l'article ne dit que la cessation qui ouvre le droit : le modèle la sert
    entière, par une version supposée."""
    resultat, _ = _cumul(simulateur, naissance, depart, emploi,
                         [Metier("contractuel_public", 26.0)])
    servies = _servies(resultat, "ircantec")
    assert servies
    assert {(p.statut, p.regle, p.motif) for _, p in servies} == {attendu}


@pytest.mark.parametrize("affiliation, attendu", [
    ("exploitant_agricole", (cumul.NON_CALCULE, "suit_la_base_2003", "regle_non_lue")),
    ("salarie_agricole", (cumul.LIBRE, "", "autre_regime")),
])
def test_la_rco_agricole_suit_la_regle_de_la_base(simulateur, affiliation, attendu):
    """« Les dispositions des articles L. 732-39 et L. 732-40 sont applicables à
    la pension de retraite complémentaire obligatoire » (D. 732-157, depuis 2003) :
    la complémentaire de l'exploitant suit la règle de sa base, que le modèle
    n'a pas lue pour l'activité agricole non salariée, et que l'activité salariée
    ne touche pas."""
    resultat, _ = _cumul(simulateur, 1955, 62.0, _emploi(62.5, 64, affiliation=affiliation),
                         [Metier("exploitant_agricole", 20.0)])
    servies = _servies(resultat, "msa_rco")
    assert servies
    assert {(p.statut, p.regle, p.motif) for _, p in servies} == {attendu}


def test_la_complementaire_des_dentistes_est_suspendue_avec_leur_base(simulateur):
    """Statuts de la CARCDSF de 2011, article 47 : « Lorsque l'assuré est soumis
    à une suspension de sa pension dans le régime de base en application des
    deuxième et troisième alinéas de l'article L. 643-6 [...], le service de la
    pension du régime complémentaire de vieillesse est suspendu pour la même
    durée ». La dentiste partie en 2012, de nouveau en cabinet au-delà du
    plafond de la sécurité sociale : sa base est suspendue, sa complémentaire
    aussi ; partie en 2016 et en cabinet depuis 2017, sa base n'est que réduite
    du dépassement, et sa complémentaire est servie entière."""
    metiers = _liberale("chirurgien_dentiste_ou_sage_femme")
    emploi = dict(affiliation="chirurgien_dentiste_ou_sage_femme", niveau=2.0)
    avant, _ = _cumul(simulateur, 1951, 61.5, _emploi(62, 63.5, **emploi), metiers)
    servies = _servies(avant, "carcdsf_complementaire")
    assert servies
    for tranche, complementaire in servies:
        assert _pension(tranche, "cnavpl").statut == cumul.SUSPENDUE
        assert (complementaire.statut, complementaire.regle, complementaire.motif) == (
            cumul.SUSPENDUE, cumul.SECTIONS_STATUTS, "depassement")
        assert complementaire.reduction == pytest.approx(complementaire.montant)
    depuis, _ = _cumul(simulateur, 1954, 62.0, _emploi(63, 64.5, **emploi), metiers)
    servies = _servies(depuis, "carcdsf_complementaire")
    assert servies
    for tranche, complementaire in servies:
        assert _pension(tranche, "cnavpl").statut == cumul.REDUITE
        assert (complementaire.statut, complementaire.motif, complementaire.reduction) == (
            cumul.PLAFONNEE, "base_reduite", 0.0)


def test_avant_2011_la_dentiste_qui_reprend_perd_sa_complementaire(simulateur):
    """Statuts de 2007, article 25 : « Le versement de la retraite complémentaire
    est suspendu pour tout allocataire qui reprend l'exercice de la profession de
    chirurgien-dentiste » — sous le seuil de la base aussi."""
    resultat, _ = _cumul(simulateur, 1946, 62.0,
                         _emploi(62.5, 64, affiliation="chirurgien_dentiste_ou_sage_femme",
                                 niveau=0.3),
                         _liberale("chirurgien_dentiste_ou_sage_femme"))
    servies = _servies(resultat, "carcdsf_complementaire")
    assert servies and all(t.debut < DateMois(2011, 2) for t, _ in servies)
    for tranche, complementaire in servies:
        assert _pension(tranche, "cnavpl").statut == cumul.PLAFONNEE
        assert (complementaire.statut, complementaire.motif) == (cumul.SUSPENDUE, "reprise")
        assert complementaire.reduction == pytest.approx(complementaire.montant)


@pytest.mark.parametrize("niveau", [3.0, 1.3])
def test_la_complementaire_des_medecins_perd_ce_que_la_base_n_absorbe_pas(simulateur, niveau):
    """Statuts de la CARMF, article 15, 3, depuis 2011 : au-delà du seuil, « le
    service de la pension est suspendu, conjointement à celui des autres
    pensions des régimes obligatoires de vieillesse versées par la caisse et à
    concurrence du montant du dépassement ». La base du médecin parti en 2016
    perd le dépassement depuis 2017 ; la complémentaire, ce qu'il en reste —
    à trois fois le salaire moyen, une part ; à 1,3 fois, rien."""
    resultat, _ = _cumul(simulateur, 1954, 62.0,
                         _emploi(63, 64.5, affiliation="medecin_liberal", niveau=niveau),
                         _liberale("medecin_liberal"))
    servies = _servies(resultat, "carmf_complementaire")
    assert servies
    for tranche, complementaire in servies:
        base = _pension(tranche, "cnavpl")
        seuil = simulateur.macro.plafond_securite_sociale(tranche.debut.annee) / 12
        reste = tranche.revenu - seuil - base.montant
        assert base.statut == cumul.REDUITE
        assert complementaire.regle == cumul.SECTIONS_STATUTS
        if niveau == 3.0:
            assert 0 < reste
            assert (complementaire.statut, complementaire.motif) == (cumul.REDUITE,
                                                                     "depassement")
            assert complementaire.reduction == pytest.approx(min(complementaire.montant, reste))
        else:
            assert reste <= 0 < tranche.revenu - seuil
            assert (complementaire.statut, complementaire.motif, complementaire.reduction) == (
                cumul.PLAFONNEE, "imputee_sur_la_base", 0.0)


@pytest.mark.parametrize("statut, regime", [
    ("notaire", "cprn_complementaire"), ("notaire", "cprn_section_b"),
    # Le notaire de Colmar ou de Metz exerce la même profession, et son régime
    # spécial suit le même règlement, « mutatis mutandis ».
    ("notaire_alsace_moselle", "cprn_complementaire"),
    ("notaire_alsace_moselle", "cprn_colmar_metz"),
])
def test_le_notaire_liberal_n_a_pas_droit_a_sa_complementaire(simulateur, statut, regime):
    """Statuts de la CPRN, depuis 2017 : « Le droit aux allocations est
    compatible avec l'exercice de la profession de notaire salarié [...] Il est
    incompatible avec l'exercice de la profession de notaire libéral » — sous
    le seuil de la base aussi. Née en 1962, partie à l'âge de L. 161-17-2 :
    la CPRN s'ouvre avec la base depuis 2024 (statuts, article 18) ; née en
    1960 et partie en 2022, elle ne l'aurait pas au départ, l'âge de 2014 à
    2023 étant celui de L. 161-17-2 « différé de vingt-quatre mois »."""
    resultat, _ = _cumul(simulateur, 1962, 62.5,
                         _emploi(63, 65, affiliation=statut, niveau=0.3),
                         _liberale(statut))
    servies = _servies(resultat, regime)
    assert servies
    for tranche, complementaire in servies:
        assert _pension(tranche, "cnavpl").statut == cumul.PLAFONNEE
        assert (complementaire.statut, complementaire.regle, complementaire.motif) == (
            cumul.NON_DUE, cumul.SECTIONS_STATUTS, "notaire_liberal")
        assert complementaire.reduction == pytest.approx(complementaire.montant)


def test_la_complementaire_des_officiers_ministeriels_change_de_regle_en_2026(simulateur):
    """Statuts de la CAVOM de 2020, article 15 : la base est diminuée du
    dépassement, puis, « Si le revenu dépasse le seuil après cette diminution,
    le montant du régime complémentaire est diminué à due concurrence du
    montant du dépassement » ; règlement de 2026, article 2 : « le montant du
    régime complémentaire est diminué à due concurrence du montant du
    dépassement », depuis août 2026, le premier mois entier de sa rédaction."""
    resultat, _ = _cumul(simulateur, 1962, 62.5,
                         _emploi(63, 65, affiliation="officier_ministeriel", niveau=3.0),
                         _liberale("officier_ministeriel"))
    aout = DateMois(2026, 8)
    servies = _servies(resultat, "cavom_complementaire")
    assert {t.debut < aout for t, _ in servies} == {True, False}
    for tranche, complementaire in servies:
        base = _pension(tranche, "cnavpl")
        seuil = simulateur.macro.plafond_securite_sociale(tranche.debut.annee) / 12
        depassement = tranche.revenu - seuil
        assert (complementaire.statut, complementaire.motif) == (cumul.REDUITE, "depassement")
        attendu = depassement - base.montant if tranche.debut < aout else depassement
        assert complementaire.reduction == pytest.approx(min(complementaire.montant, attendu))


@pytest.mark.parametrize("naissance, depart, attendu", [
    (1951, 61.0, (cumul.REDUITE, "depassement")),
    (1960, 62.25, (cumul.LIBRE, "sans_suspension")),
])
def test_la_complementaire_des_veterinaires_jusqu_en_2021(simulateur, naissance, depart,
                                                          attendu):
    """Statuts de la CARPV de 2011 : « le service de la pension est suspendu
    pendant la durée qui aurait procuré au vétérinaire un montant brut
    d'allocations au titre du régime complémentaire égal au montant du
    dépassement » — elle perd le dépassement ; les statuts de 2021, en vigueur
    en 2022, n'y laissent qu'une « cotisation non attributive de points »."""
    resultat, _ = _cumul(simulateur, naissance, depart,
                         _emploi(depart + 0.5, depart + 2, affiliation="veterinaire",
                                 niveau=2.0),
                         _liberale("veterinaire"))
    servies = _servies(resultat, "carpv_complementaire")
    assert servies
    for tranche, complementaire in servies:
        assert (complementaire.statut, complementaire.motif) == attendu
        if attendu[0] == cumul.REDUITE:
            seuil = simulateur.macro.plafond_securite_sociale(tranche.debut.annee) / 12
            assert complementaire.reduction == pytest.approx(
                min(complementaire.montant, tranche.revenu - seuil))
        else:
            assert complementaire.reduction == 0.0


@pytest.mark.parametrize("naissance, depart, emploi", [
    (1954, 62.0, (62.25, 63.5)),
    (1962, 62.5, (63, 65)),
])
def test_la_complementaire_des_agents_d_assurance_suit_sa_base_depuis_juin_2016(
        simulateur, naissance, depart, emploi):
    """Statuts de la CAVAMAC de 2011, article 14 : « suspendu pour la même
    durée » que la base ; l'arrêté du 4 mai 2016 (annexe, II, 3°), en vigueur
    le 12 mai, le récrit : « Un assuré peut poursuivre ou reprendre une activité
    professionnelle sous réserve du respect des dispositions mentionnées aux
    articles L. 161-22, L. 161-22-1 A, L. 643-6 et D. 643-10 [...] », ce que
    l'arrêté du 4 août 2023 et le règlement de 2026 (article 3) redisent. La
    base réduite du dépassement (ici en 2017, et de 2025 à 2027) : la
    complémentaire, que le modèle laissait entière jusqu'en juillet 2026, perd
    depuis juin 2016, premier mois entier, le dépassement comme elle."""
    resultat, _ = _cumul(simulateur, naissance, depart,
                         _emploi(*emploi, affiliation="agent_general_assurance", niveau=2.0),
                         _liberale("agent_general_assurance"))
    servies = [(t, c) for t, c in _servies(resultat, "cavamac_complementaire")
               if _pension(t, "cnavpl").statut == cumul.REDUITE]
    assert servies
    assert any(t.debut < DateMois(2026, 8) for t, _ in servies)
    for tranche, complementaire in servies:
        seuil = simulateur.macro.plafond_securite_sociale(tranche.debut.annee) / 12
        assert (complementaire.statut, complementaire.motif) == (cumul.REDUITE, "depassement")
        assert complementaire.reduction == pytest.approx(
            min(complementaire.montant, tranche.revenu - seuil))


@pytest.mark.parametrize("metier, emploi, regime, attendu", [
    ("chirurgien_dentiste_ou_sage_femme", _emploi(62.5, 64), "carcdsf_complementaire",
     (cumul.LIBRE, "autre_regime")),
    ("pharmacien", _emploi(62.5, 64, affiliation="pharmacien", niveau=2.0),
     "cavp_complementaire", (cumul.LIBRE, "non_lue")),
])
def test_sans_activite_liberale_ou_sans_regle_lue_la_complementaire_est_entiere(
        simulateur, metier, emploi, regime, attendu):
    """La dentiste salariée après son départ : L. 643-6 ne vise que l'activité
    libérale, que ses statuts suivent ; le pharmacien, dont les statuts lus ne
    suspendent rien."""
    resultat, _ = _cumul(simulateur, 1960, 62.25, emploi, _liberale(metier))
    servies = _servies(resultat, regime)
    assert servies
    assert {(p.statut, p.motif) for _, p in servies} == {attendu}


def test_la_premiere_pension_de_2027_reduit_les_complementaires_apres_les_bases(simulateur):
    """L. 161-22, III, A, de 2027 : « Une pension de vieillesse personnelle
    servie au titre d'un régime légal ou rendu légalement obligatoire, de base ou
    complémentaire » ; la réduction « est appliquée, par priorité, sur les
    pensions versées par les régimes de retraite de base », et la somme des
    réductions ne peut excéder la réduction. La contractuelle devenue médecin,
    carrière longue partie en 2028 : avant l'âge légal, sa base perd tout son
    revenu, et ses deux complémentaires, l'Ircantec et la CARMF, se partagent ce
    qui reste au prorata de leurs montants."""
    resultat, _ = _cumul(simulateur, 1968, 60.0, _emploi(61, 64, niveau=0.45),
                         [Metier("contractuel_public", 17.0), Metier("medecin_liberal", 35.0)])
    complementaires = ("ircantec", "carmf_complementaire")
    avant = [t for t in resultat.tranches
             if _pension(t, "regime_general").statut == cumul.REDUITE]
    assert avant and len(avant) < len(resultat.tranches)
    for tranche in resultat.tranches:
        servies = [_pension(tranche, regime) for regime in complementaires]
        assert {p.regle for p in servies} == {cumul.RCI_2027}
        if tranche not in avant:
            assert {p.statut for p in servies} == {cumul.SEUIL_NON_PUBLIE}
            continue
        bases = [p for p in tranche.par_regime if p.regime in ("regime_general", "cnavpl")]
        revenu = tranche.revenu * cumul.assiette_csg(tranche.debut.annee)
        reste = revenu - sum(p.montant for p in bases)
        total = sum(p.montant for p in servies)
        assert 0 < reste < total
        for pension in servies:
            assert (pension.statut, pension.motif) == (cumul.REDUITE, "avant_l_age_legal")
            assert pension.reduction == pytest.approx(reste * pension.montant / total)


def test_les_regles_des_sections_sont_celles_de_leur_fiche():
    """La table des sections que le portage redit (``REGLES_DES_SECTIONS`` de
    ``droit/cumul.js``) est celle de la fiche
    ``cumul_emploi_retraite_complementaires_des_liberaux`` : chaque section, la
    règle de ses statuts et le premier mois où elle vaut."""
    import json
    import shutil
    import subprocess

    from retraite_notionnelle.config import RACINE_PROJET
    from retraite_notionnelle.noyau import carte

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    fiche = carte.fiches()["cumul_emploi_retraite_complementaires_des_liberaux"]
    version, = [v for v in fiche["versions"] if v["id"] == cumul.SECTIONS_STATUTS]
    table = {regime: [(str(debut), regle) for debut, regle in regles]
             for regime, regles in version["contenu"]["parametres"]["sections"].items()}
    lecture = """
import { DateMois } from "./moteur/js/calendrier.js";
import { REGLES_DES_SECTIONS } from "./moteur/js/droit/cumul.js";
console.log(JSON.stringify(Object.fromEntries(Object.entries(REGLES_DES_SECTIONS).map(
  ([regime, regles]) => [regime, regles.map(([rang, regle]) => {
    const mois = DateMois.depuisRang(rang);
    return [`${String(mois.annee).padStart(4, "0")}-${String(mois.mois).padStart(2, "0")}-01`,
      regle];
  })]))));
"""
    execution = subprocess.run(["node", "--input-type=module", "-e", lecture],
                               cwd=RACINE_PROJET, capture_output=True, text=True,
                               encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr
    assert table == {regime: [tuple(regle) for regle in regles]
                     for regime, regles in json.loads(execution.stdout).items()}


def test_le_journal_sert_la_pension_reduite_pendant_l_activite(simulateur):
    """La pension réduite s'inscrit dans sa lignée pour les mois où elle l'est :
    le journal sert la réduite pendant l'activité, l'entière ensuite."""
    resultat, echeancier = _cumul(simulateur, 1960, 62.25, _emploi(62.5, 64))
    tranche = resultat.tranches[1]
    base = _pension(tranche, "regime_general")
    servies = {e.contenu["regime"]: e for e in echeancier.journal.servi(
        cumul.jour(tranche.debut), cumul.jour(tranche.debut.plus_mois(1)), "composante")
        if isinstance(e.contenu, dict) and "regime" in e.contenu}
    assert servies["regime_general"].id.startswith("cumul_regime_general_")
    assert servies["regime_general"].contenu["montant"]["annuel"] == pytest.approx(
        (base.montant - base.reduction) * 12)
    apres = {e.contenu["regime"]: e for e in echeancier.journal.servi(
        cumul.jour(resultat.fin), None, "composante")
        if isinstance(e.contenu, dict) and "regime" in e.contenu}
    assert not apres["regime_general"].id.startswith("cumul_")


def test_les_regles_du_cumul_sont_des_versions_des_fiches(simulateur):
    """Chaque règle que le cumul cite est une version d'une des six fiches, et
    la règle de 2027 de chaque complémentaire est une version de la sienne."""
    from retraite_notionnelle.noyau import carte

    toutes = carte.fiches()
    versions = set()
    for fiche in ("cumul_emploi_retraite_et_retraite_progressive",
                  "cumul_emploi_retraite_fonction_publique",
                  "cumul_emploi_retraite_complementaire_des_independants",
                  "cumul_emploi_retraite_ircantec", "cumul_emploi_retraite_rco_agricole",
                  "cumul_emploi_retraite_complementaires_des_liberaux"):
        versions |= {v["id"] for v in toutes[fiche]["versions"]}
    citees = {getattr(cumul, nom) for nom in ("AVANT_1983", "RUPTURE_1983", "PLAFOND_2004", "PLAFOND_160_SMIC_2007",
                          "LIBERALISE_2009",
                          "PREMIERES_2015", "REDUCTION_2015", "AGES_2027", "FP_1970",
                          "FP_2004", "FP_2009", "FP_2015", "FP_2027", "RCI_AVANT_2009",
                          "RCI_2009", "RCI_2024", "RCI_2027", "IRCANTEC_AVANT_2004",
                          "IRCANTEC_2004", "IRCANTEC_2020", "RCO_AGRICOLE_2003",
                          "SECTIONS_STATUTS")}
    assert len(citees) == 22 and all(isinstance(regle, str) for regle in citees)
    assert citees <= versions, citees - versions
    for fiche in ("cumul_emploi_retraite_ircantec", "cumul_emploi_retraite_rco_agricole",
                  "cumul_emploi_retraite_complementaires_des_liberaux"):
        assert cumul.RCI_2027 in {v["id"] for v in toutes[fiche]["versions"]}, fiche


def test_le_plafond_passe_a_160_pour_cent_du_smic_des_2007(simulateur):
    """Loi n° 2006-1640 (LFSS pour 2007), article 105, I : L. 161-22 permet la
    reprise si les revenus, « ajoutés aux pensions [...], sont inférieurs à
    160 % du salaire minimum de croissance ou au dernier salaire d'activité » ;
    la circulaire Cnav 2007/34 porte « la limite minimum de cumul à 1,6 fois le
    SMIC mensuel, soit 2007,00 euros », « pour les arrérages dus à partir de la
    mensualité de janvier 2007 ». L'Agirc et l'Arrco ont la même limite
    (circulaire Agirc-Arrco 2007-7-DRE du 10 avril 2007, que rappelle la
    2009-7-DRE). La retraitée de 2005, au dernier salaire sous le SMIC, sert
    800 € de pensions par mois et reprend à 700 € : 1 479 € à l'assiette de la
    CSG. En 2006, au-delà du SMIC, 1 254 € : rien n'est servi ; en 2007 et
    2008, sous 160 % du SMIC, tout l'est (note du 16 novembre 2026, action 175)."""
    resultat = _cumul_prete(
        simulateur, 1944, 61.0, [Metier("salarie_prive_non_cadre", 20.0, 0.4)],
        _emploi(62.0, 65.0), {"regime_general": 6000.0, "arrco": 3600.0},
        {annee: 8400.0 for annee in (2006, 2007, 2008)})
    for regime in ("regime_general", "arrco"):
        sorts = _mois_par_mois(resultat, regime)
        assert {DateMois(a, m) for a in (2007, 2008) for m in range(1, 13)} <= set(sorts)
        assert any(mois.annee == 2006 for mois in sorts), regime
        for mois, (statut, motif, reduction) in sorts.items():
            if mois.annee == 2006:
                assert (statut, motif) == (cumul.SUSPENDUE, "depassement"), (regime, mois)
            elif mois.annee < 2009:
                assert (statut, motif, reduction) == (
                    cumul.PLAFONNEE, "sous_le_plafond", 0.0), (regime, mois)
    regles = {(t.debut.annee, p.regle) for t in resultat.tranches for p in t.par_regime
              if p.regime == "regime_general"}
    assert {regle for annee, regle in regles if annee == 2006} == {cumul.PLAFOND_2004}
    assert {regle for annee, regle in regles if 2006 < annee < 2009} == {
        cumul.PLAFOND_160_SMIC_2007}


# -- la suspension de la base des non-salariés, et la durée requise du libéral -----

def _cumul_prete(simulateur: Simulateur, naissance: int, depart: float, metiers: list[Metier],
                 emploi: dict, pensions: dict, revenus: dict, jour: int = 15, mois: int = 1):
    """Le cumul de cette carrière, d'une assurée née le 15 janvier, quand chaque
    régime de ``pensions`` sert cette pension annuelle et que l'activité rapporte,
    chaque année de ``revenus``, ce revenu brut : ce qu'un exemple de la caisse
    pose (``_cumul_exemple``, dans ``test_oracle.py``)."""
    from dataclasses import replace

    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=metiers, age_liquidation=depart,
        macro=simulateur.macro, jour_naissance=jour, mois_naissance=mois, emploi_retraite=emploi)
    carriere = replace(carriere, lignes_apres_depart=tuple(
        replace(ligne, revenu=revenus.get(ligne.annee, ligne.revenu))
        for ligne in carriere.lignes_apres_depart))
    # Le portage refait le scénario 1 de la carrière, que le cumul lit, et
    # chaque régime de ``pensions`` y sert chaque année la pension prêtée.
    lus, refus = pont.droit({"cumul": (
        "cumul.cumuler.pensions_pretees", pont.MOTEUR, carriere, carriere, dict(pensions),
        simulateur.parametres.annee_courante)}, simulateur.parametres)
    assert refus == {}, refus
    return lus["cumul"]


def _mois_par_mois(resultat, regime) -> dict:
    """Le sort de la pension de ce régime, mois par mois : son statut, son motif
    et ce qui n'en est pas servi."""
    return {tranche.debut.plus_mois(k): (p.statut, p.motif, p.reduction)
            for tranche in resultat.tranches for p in tranche.par_regime
            if p.regime == regime for k in range(tranche.mois)}


@pytest.mark.parametrize("revenu, suspendus", [(22010.0, 5), (17610.0, 1), (40000.0, 12)])
def test_la_base_de_l_independant_n_est_suspendue_que_les_mois_du_depassement(
        simulateur, revenu, suspendus):
    """D. 634-11-5 de 2010 : la suspension vaut « pour un nombre de mois égal au
    rapport entre le montant du dépassement constaté et le montant mensuel net de
    la pension, arrondi à l'entier inférieur, sans que ce nombre puisse être
    inférieur à un, ni supérieur au nombre de mois » de l'activité de l'année ; la
    complémentaire « est suspendu[e] pour la même durée » (règlement du RCO de
    2009, article 23, II), ce que la circulaire RSI 2010/013 redit. L'artisane
    partie en 2008 reprend toute l'année 2010 ; sa pension de base, 1 000 € par
    mois, en vaut 929 net, la CSG et la CRDS de 2010 ôtées (7,1 %). Au-delà de la
    moitié du plafond, 17 310 €, 4 700 € font 5,06 mois : cinq, où la pension
    brute en ferait quatre ; 300 €, un mois, le minimum ; 22 690 €, 24 mois, que
    les douze de l'activité bornent. Le modèle place les mois suspendus à la fin
    de l'année : la caisse suspend après avoir constaté le dépassement."""
    resultat = _cumul_prete(simulateur, 1948, 60 + 4 / 12, [Metier("artisan", 30.0)],
                            _emploi(61 + 11 / 12, 62 + 11 / 12, affiliation="artisan"),
                            {"rsi": 12000.0, "rco_artisans": 3000.0}, {2010: revenu})
    base, complementaire = (_mois_par_mois(resultat, "rsi"),
                            _mois_par_mois(resultat, "rco_artisans"))
    assert sorted(base) == [DateMois(2010, m) for m in range(1, 13)]
    for mois, sort in base.items():
        if mois.mois > 12 - suspendus:
            assert sort == (cumul.SUSPENDUE, "depassement", 1000.0)
            assert complementaire[mois] == (cumul.SUSPENDUE, "depassement", 250.0)
        else:
            assert sort == (cumul.PLAFONNEE, cumul.HORS_DES_MOIS_SUSPENDUS, 0.0)
            assert complementaire[mois] == (cumul.PLAFONNEE, cumul.HORS_DES_MOIS_SUSPENDUS, 0.0)


@pytest.mark.parametrize("depassement, suspendus", [(1400.0, 3), (400.0, 0)])
def test_la_base_du_liberal_n_est_suspendue_que_les_mois_du_depassement(
        simulateur, depassement, suspendus):
    """D. 643-10-2, depuis le 17 janvier 2011 : le même rapport, arrondi à
    l'entier inférieur, « sans que ce nombre puisse être supérieur » aux mois
    d'affiliation de l'année — et sans minimum. La dentiste partie en 2012
    exerce toute l'année 2013 ; sa pension de base de 500 € par mois en vaut
    463,38 net, la CSG, la CRDS et la CASA d'avril ôtées (7,325 % sur l'année).
    1 400 € au-delà du plafond la suspendent trois mois, où la pension brute en
    ferait deux ; 400 €, aucun. Sa complémentaire, que les statuts de la CARCDSF
    suspendent « pour la même durée » que la base, la suit."""
    resultat = _cumul_prete(
        simulateur, 1951, 61.5, _liberale("chirurgien_dentiste_ou_sage_femme"),
        _emploi(61 + 11 / 12, 62 + 11 / 12, affiliation="chirurgien_dentiste_ou_sage_femme"),
        {"cnavpl": 6000.0, "carcdsf_complementaire": 12000.0},
        {2013: simulateur.macro.plafond_securite_sociale(2013) + depassement})
    base, complementaire = (_mois_par_mois(resultat, "cnavpl"),
                            _mois_par_mois(resultat, "carcdsf_complementaire"))
    assert sorted(base) == [DateMois(2013, m) for m in range(1, 13)]
    for mois, sort in base.items():
        if mois.mois > 12 - suspendus:
            assert sort == (cumul.SUSPENDUE, "depassement", 500.0)
            assert complementaire[mois] == (cumul.SUSPENDUE, "depassement", 1000.0)
        else:
            assert sort == (cumul.PLAFONNEE, cumul.HORS_DES_MOIS_SUSPENDUS, 0.0)
            assert complementaire[mois] == (cumul.PLAFONNEE, cumul.HORS_DES_MOIS_SUSPENDUS, 0.0)


def test_la_complementaire_des_medecins_perd_ce_que_les_mois_suspendus_n_absorbent_pas(
        simulateur):
    """Statuts de la CARMF, article 15, 3 : la complémentaire est suspendue
    « conjointement à celui des autres pensions [...] versées par la caisse et à
    concurrence du montant du dépassement ». Le médecin parti en 2012 exerce
    toute l'année 2013, 2 270 € au-delà du plafond : sa base de 500 € par mois
    est suspendue quatre mois (2 270 sur 463,38 € nets, 4,9), de septembre à
    décembre ; les 2 000 € qu'ils retiennent laissent 270 € du dépassement à la
    complémentaire, 22,50 € par mois."""
    resultat = _cumul_prete(
        simulateur, 1951, 61.5, _liberale("medecin_liberal"),
        _emploi(61 + 11 / 12, 62 + 11 / 12, affiliation="medecin_liberal"),
        {"cnavpl": 6000.0, "carmf_complementaire": 12000.0},
        {2013: simulateur.macro.plafond_securite_sociale(2013) + 2270.0})
    base, complementaire = (_mois_par_mois(resultat, "cnavpl"),
                            _mois_par_mois(resultat, "carmf_complementaire"))
    assert [mois.mois for mois, sort in sorted(base.items())
            if sort[0] == cumul.SUSPENDUE] == [9, 10, 11, 12]
    assert {sort[:2] for sort in complementaire.values()} == {(cumul.REDUITE, "depassement")}
    assert sum(sort[2] for sort in complementaire.values()) == pytest.approx(270.0)


@pytest.mark.parametrize("part_du_plafond, statut", [(0.7, cumul.PLAFONNEE),
                                                     (1.2, cumul.SUSPENDUE)])
def test_avant_2011_le_seuil_du_liberal_est_le_plafond_de_l_annee(simulateur, part_du_plafond,
                                                                 statut):
    """D. 643-10, de 2004 au 16 janvier 2011 : le seuil « est égal, annuellement,
    au plafond », que seule la rédaction de 2011 rapporte « à la durée
    d'affiliation » ; au-delà, « le service de sa pension est suspendu »
    (L. 643-6), sans décret qui en compte les mois. Le médecin parti en 2008
    exerce de juillet à décembre 2009 : à 70 % du plafond de l'année, il reste
    sous le seuil ; à 120 %, sa pension est suspendue chacun des six mois."""
    resultat = _cumul_prete(
        simulateur, 1946, 62.0, _liberale("medecin_liberal"),
        _emploi(63 + 5 / 12, 63 + 11 / 12, affiliation="medecin_liberal"),
        {"cnavpl": 6000.0},
        {2009: part_du_plafond * simulateur.macro.plafond_securite_sociale(2009)})
    base = _mois_par_mois(resultat, "cnavpl")
    assert sorted(base) == [DateMois(2009, m) for m in range(7, 13)]
    assert {sort[0] for sort in base.values()} == {statut}


@pytest.mark.parametrize("debut, depart, integral", [(26.0, 62.0, False), (21.0, 63.0, True)])
def test_le_liberal_ne_cumule_entierement_qu_avec_la_duree_requise(simulateur, debut, depart,
                                                                   integral):
    """L. 643-6 : la pension « peut être entièrement cumulée » à l'âge légal
    « lorsque l'assuré justifie d'une durée d'assurance [...] au moins égale à la
    limite » de L. 351-1 — celle du régime général pour sa génération, 165
    trimestres pour 1954 —, même quand aucun de ses régimes, tous en points, ne
    la lui oppose. Le médecin seulement libéral, à 144 trimestres, n'y est pas :
    sa base perd le dépassement ; à 168, il cumule entièrement."""
    resultat, echeancier = _cumul(
        simulateur, 1954, depart,
        _emploi(depart + 1, depart + 2.5, affiliation="medecin_liberal", niveau=3.0),
        [Metier("medecin_liberal", debut)])
    assert echeancier.au_depart.trimestres_requis == 0
    statuts = {_pension(t, "cnavpl").statut for t in resultat.tranches}
    if integral:
        assert resultat.integral_depuis == resultat.debut
        assert statuts == {cumul.INTEGRAL}
    else:
        assert resultat.integral_depuis is None
        assert statuts == {cumul.REDUITE}


# -- la pension militaire et la pension d'invalidité des premières pensions de 2027 --

def _militaire(simulateur: Simulateur, emploi: dict, revenus: dict, naissance: int = 1982,
               depart: float = 45.0, statut: str = "militaire"):
    """Le cumul d'une militaire née le 15 janvier, engagée à vingt ans, dont
    l'État sert une pension de 24 000 € par an : née en 1982 et partie à
    quarante-cinq ans, en février 2027, elle a vingt-cinq ans de services."""
    return _cumul_prete(simulateur, naissance, depart, [Metier(statut, 20.0)], emploi,
                        {"fonction_publique_etat": 24000.0}, revenus)


def test_la_pension_militaire_de_2027_se_cumule_entierement_avec_un_emploi_prive(simulateur):
    """L. 161-22, III, C, 1°, du code de la sécurité sociale, pour la première
    pension prise depuis le 1er janvier 2027 : « peuvent cumuler entièrement
    leur pension avec les revenus professionnels » les « titulaires d'une
    pension militaire » (L. 161-22-1-2, 4°). La sous-officière partie à
    quarante-cinq ans et salariée du privé, avant l'âge légal, garde sa pension
    entière ; le service des retraites de l'État le dit de même : « Si vous
    exercez dans le secteur privé, vous pouvez cumuler ». """
    resultat = _militaire(simulateur, _emploi(46, 48), {2029: 36000.0})
    pensions = [_pension(t, "fonction_publique_etat") for t in resultat.tranches]
    assert {(p.statut, p.regle, p.motif, p.reduction) for p in pensions} == {
        (cumul.LIBRE, cumul.FP_2027, "employeur_prive", 0.0)}
    assert resultat.non_servi == 0.0


@pytest.mark.parametrize("revenu, statut, motif", [
    (36000.0, cumul.REDUITE, "depassement"),
    (12000.0, cumul.PLAFONNEE, "sous_le_plafond"),
])
def test_la_pension_militaire_de_2027_est_plafonnee_devant_un_employeur_public(
        simulateur, revenu, statut, motif):
    """L. 86 du code des pensions, rédaction du 31 décembre 2025 : payé par un
    employeur de L. 86-1, le titulaire d'une pension militaire cumule « dans la
    limite d'un plafond annuel égal à la somme, pour l'année considérée, du
    tiers du montant brut de sa pension et de la moitié du minimum fixé au a
    de l'article L. 17. Lorsqu'un excédent est constaté, la pension est réduite
    à due concurrence ». Toute l'année 2029, 36 000 € dépassent le plafond, et
    l'excédent est déduit ; 12 000 € restent dessous."""
    resultat = _militaire(simulateur, _emploi(46, 48, affiliation="contractuel_public"),
                          {2029: revenu})
    minimum = simulateur.scenario_actuel.minimum_garanti.reference(2029)[0]
    (tranche,) = [t for t in resultat.tranches if t.debut.annee == 2029]
    assert tranche.mois == 12
    pension = _pension(tranche, "fonction_publique_etat")
    plafond = pension.montant * 12 / 3 + minimum / 2
    assert (pension.statut, pension.regle, pension.motif) == (statut, cumul.FP_2027, motif)
    assert pension.reduction == pytest.approx(max(0.0, revenu - plafond) / 12)
    assert pension.plafond == pytest.approx(plafond / 12)


def test_le_non_officier_de_moins_de_vingt_cinq_ans_de_services_cumule_entierement(
        simulateur):
    """L. 86, 1° : cumule entièrement, même payé par un employeur public, « le
    titulaire d'une pension militaire non officier rémunérant moins de
    vingt-cinq années de services ». Née en 1983 et partie à quarante-quatre
    ans, en février 2027, la sous-officière en a vingt-quatre."""
    resultat = _militaire(simulateur, _emploi(45, 47, affiliation="contractuel_public"),
                          {2029: 36000.0}, naissance=1983, depart=44.0)
    pensions = [_pension(t, "fonction_publique_etat") for t in resultat.tranches]
    assert {(p.statut, p.regle, p.motif, p.reduction) for p in pensions} == {
        (cumul.LIBRE, cumul.FP_2027, "moins_de_vingt_cinq_ans_de_services", 0.0)}


def test_le_militaire_devenu_agent_communal_cumule_ses_deux_pensions_chacune_a_sa_regle(
        simulateur):
    """Vingt-deux ans sous l'uniforme, puis une commune jusqu'à la carrière longue : deux
    pensions (L. 77 du code des pensions). Payée par un employeur public, l'ancienne
    sous-officière garde la militaire entière : elle rémunère moins de vingt-cinq ans de services
    (L. 86, 1°). La civile, avant l'âge légal, « est réduite à due concurrence des revenus »
    (L. 161-22, III, A, 1°) : 5 000 € en 2031, dont la CSG retient 98,25 %, en ôtent 409,38 € par
    mois jusqu'à cet âge."""
    resultat = _cumul_prete(
        simulateur, 1968, 62.0, [Metier("militaire", 18.0),
                                 Metier("fonctionnaire_territorial_hospitalier", 40.0)],
        _emploi(62.25, 64, affiliation="contractuel_public"),
        {"pension_militaire": 12000.0, "cnracl": 18000.0}, {2031: 5000.0})
    tranche = next(t for t in resultat.tranches if t.debut.annee == 2031)
    militaire, civile = (_pension(tranche, code) for code in ("pension_militaire", "cnracl"))
    assert (militaire.statut, militaire.regle, militaire.motif, militaire.reduction) == (
        cumul.LIBRE, cumul.FP_2027, "moins_de_vingt_cinq_ans_de_services", 0.0)
    assert (civile.statut, civile.motif, civile.reduction) == (
        cumul.REDUITE, "avant_l_age_legal", pytest.approx(5000.0 / 12 * 0.9825))


def test_passe_la_limite_d_age_de_son_grade_le_militaire_cumule_entierement(simulateur):
    """L. 86, 1° : cumule entièrement « le titulaire d'une pension militaire
    qui atteint la limite d'âge du grade qu'il détenait en activité » — pour le
    service des retraites de l'État, qui a « atteint la limite d'âge de [son]
    ancien grade ». Le modèle prête au non-officier la limite du sous-officier
    de gendarmerie, le corps le plus nombreux, cinquante-huit ans (L. 4139-16
    du code de la défense ; fiche limite_age_militaires) : née le 15 janvier
    1982, elle les a en janvier 2040, et sa pension est libre dès février."""
    resultat = _militaire(simulateur, _emploi(57.5, 59, affiliation="contractuel_public"),
                          {2039: 15000.0, 2040: 36000.0})
    sorts = _mois_par_mois(resultat, "fonction_publique_etat")
    avant = {sort[:2] for mois, sort in sorts.items() if mois < DateMois(2040, 2)}
    apres = {sort for mois, sort in sorts.items() if mois >= DateMois(2040, 2)}
    assert avant and avant <= {(cumul.REDUITE, "depassement"),
                               (cumul.PLAFONNEE, "sous_le_plafond")}
    assert apres == {(cumul.LIBRE, "limite_d_age", 0.0)}


def test_la_pension_militaire_d_avant_2027_garde_sa_regle(simulateur):
    """La loi n° 2025-1403, article 102, XI, ne vaut que pour qui entre « en
    jouissance de [sa] première pension de vieillesse de base à compter du 1er
    janvier 2027 » : née en 1981 et partie en février 2026, la sous-officière
    de vingt-cinq ans de services garde la règle de 2015, plafonnée devant un
    employeur public, libre dans le privé."""
    for affiliation, sorts in (
            ("contractuel_public", {(cumul.REDUITE, cumul.FP_2015, "depassement")}),
            ("salarie_prive_non_cadre", {(cumul.LIBRE, cumul.FP_2015, "employeur_prive")})):
        resultat = _militaire(simulateur, _emploi(46, 48, affiliation=affiliation),
                              {2028: 36000.0}, naissance=1981)
        assert {(p.statut, p.regle, p.motif) for t in resultat.tranches
                if t.debut.annee == 2028 for p in t.par_regime} == sorts


@pytest.mark.parametrize("naissance, depart, regle", [
    (1958, 44.0, cumul.FP_2004), (1968, 44.0, cumul.FP_2009), (1981, 44.0, cumul.FP_2015),
])
def test_avant_2027_le_non_officier_de_moins_de_vingt_cinq_ans_cumulait_deja_entierement(
        simulateur, naissance, depart, regle):
    """L. 86, II, 2°, depuis le 1er janvier 2004 : cumulent « intégralement le montant de leur
    pension avec des revenus d'activité […] les titulaires de pensions militaires non officiers
    rémunérant moins de vingt-cinq ans de services ». La sous-officière en a vingt-quatre ;
    pensionnée en février 2002, 2012 ou 2025, elle travaille un an, deux ans plus tard, pour un
    employeur public."""
    resultat = _militaire(simulateur, _emploi(46, 47, affiliation="contractuel_public"),
                          {naissance + 46: 36000.0}, naissance=naissance, depart=depart)
    pensions = [_pension(t, "fonction_publique_etat") for t in resultat.tranches]
    assert {(p.statut, p.regle, p.motif, p.reduction) for p in pensions} == {
        (cumul.LIBRE, regle, "moins_de_vingt_cinq_ans_de_services", 0.0)}


def test_avant_2027_la_limite_d_age_du_grade_liberait_deja_la_pension(simulateur):
    """L. 86, II, 2° : cumulent intégralement « les titulaires de pensions militaires atteignant
    la limite d'âge du grade qu'ils détenaient en activité ». Vingt-cinq ans de services, une
    pension de février 2006, cinquante-huit ans en janvier 2019 : plafonnée jusque-là, la
    sous-officière garde ensuite tout, quoi qu'elle gagne."""
    resultat = _militaire(simulateur, _emploi(57.5, 59, affiliation="contractuel_public"),
                          {2018: 15000.0, 2019: 36000.0}, naissance=1961)
    sorts = _mois_par_mois(resultat, "fonction_publique_etat")
    assert {sort[:2] for mois, sort in sorts.items() if mois < DateMois(2019, 2)} <= {
        (cumul.REDUITE, "depassement"), (cumul.PLAFONNEE, "sous_le_plafond")}
    assert {sort for mois, sort in sorts.items() if mois >= DateMois(2019, 2)} == {
        (cumul.LIBRE, "limite_d_age", 0.0)}


@pytest.mark.parametrize("naissance, depart, sort", [
    (1962, 62.5, (cumul.LIBRE, cumul.FP_2009, "employeur_prive")),
    (1964, 62.75, (cumul.REDUITE, cumul.FP_2015, "depassement")),
])
def test_la_pension_militaire_est_la_premiere_pension_de_base(
        simulateur, naissance, depart, sort):
    """« Le présent article […] est applicable aux assurés dont la première pension prend effet
    à compter du 1er janvier 2015 » (loi n° 2014-40, article 19, VIII), et la pension militaire
    est une « première pension de base » (circulaire DSS/3A/2014/347, point 1.3.8). L'officière
    partie à quarante-huit ans, après vingt ans de services, entre en jouissance de la sienne à
    cinquante-deux ans : en 2014 si elle est née en 1962, en 2016 si elle est née en 1964.
    Devenue fonctionnaire de l'État, puis salariée du privé après 2023, elle garde dans le
    premier cas sa pension civile entière, qu'un employeur public seul réduirait ; dans le
    second, tout employeur compte."""
    resultat = _cumul_prete(
        simulateur, naissance, depart,
        [Metier("militaire_officier", 28.0), Metier("fonctionnaire_etat", 48.0)],
        _emploi(63, 65), {"pension_militaire": 12000.0, "fonction_publique_etat": 24000.0},
        {naissance + 64: 36000.0})
    pensions = [_pension(t, "fonction_publique_etat") for t in resultat.tranches
                if t.debut.annee == naissance + 64]
    assert {(p.statut, p.regle, p.motif) for p in pensions} == {sort}


def test_la_pension_militaire_de_2027_ne_prend_aucune_part_de_la_reduction(simulateur):
    """L. 161-22, III, A, 1° : avant l'âge légal, la pension « est réduite à due
    concurrence des revenus » ; le C en sort la pension militaire. L'ancienne
    militaire partie en carrière longue en février 2030 gagne 5 000 € en 2031,
    dont la CSG retient 98,25 % : sa pension du régime général en perd chaque
    mois le douzième entier, 409,38 €, et non la part d'une pension sur trois ;
    sa pension militaire reste entière."""
    resultat = _cumul_prete(
        simulateur, 1968, 62.0,
        [Metier("militaire", 18.0), Metier("salarie_prive_non_cadre", 43.0)],
        _emploi(62.25, 64), {"fonction_publique_etat": 24000.0, "regime_general": 12000.0},
        {2031: 5000.0})
    reduites = [t for t in resultat.tranches if t.debut.annee == 2031
                and _pension(t, "regime_general").statut == cumul.REDUITE]
    assert reduites
    for tranche in reduites:
        assert _pension(tranche, "regime_general").reduction == pytest.approx(
            5000.0 / 12 * 0.9825)
        militaire = _pension(tranche, "fonction_publique_etat")
        assert (militaire.statut, militaire.motif, militaire.reduction) == (
            cumul.LIBRE, "employeur_prive", 0.0)


def test_la_pension_d_invalidite_de_2027_se_cumule_entierement(simulateur):
    """L. 161-22, III, C, 1°, et L. 161-22-1-2, 5° : cumulent entièrement les
    « titulaires de pensions civiles et militaires [...] allouées pour
    invalidité ». La fonctionnaire radiée pour invalidité à cinquante ans, en
    2030, puis salariée, qui retravaille après son départ de 2044 : sa pension
    de l'État n'entre dans aucun des trois régimes selon l'âge."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1980, sexe="F", jour_naissance=15, age_liquidation=64.5,
        metiers=[Metier("fonctionnaire_etat", 22.0), Metier("salarie_prive_non_cadre", 50.0)],
        macro=simulateur.macro, emploi_retraite=_emploi(65, 66),
        invalidite={"radiation": {"age": 50.0, "imputable": False, "taux": 70}})
    resultat = simulateur.echeancier(carriere).au_depart.cumul
    pensions = [_pension(t, "fonction_publique_etat") for t in resultat.tranches]
    assert {(p.statut, p.regle, p.motif, p.reduction) for p in pensions} == {
        (cumul.LIBRE, cumul.FP_2027, "pension_d_invalidite", 0.0)}
    # La pension du régime général, elle, suit les trois régimes selon l'âge.
    assert {_pension(t, "regime_general").regle for t in resultat.tranches} == {
        cumul.AGES_2027}


def test_avant_2027_la_pension_d_invalidite_se_cumulait_deja_entierement(simulateur):
    """L. 86, II, 1°, depuis 2004 : cumulent intégralement « les titulaires de pensions civiles
    et militaires […] allouées pour invalidité ». La fonctionnaire radiée pour invalidité à
    cinquante ans, en 2012, puis salariée jusqu'en 2024, est payée ensuite par un employeur
    public : sa pension de l'État reste entière."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="F", jour_naissance=15, age_liquidation=62.5,
        metiers=[Metier("fonctionnaire_etat", 28.0), Metier("salarie_prive_non_cadre", 50.0)],
        macro=simulateur.macro, emploi_retraite=_emploi(63, 64, affiliation="contractuel_public"),
        invalidite={"radiation": {"age": 50.0, "imputable": False, "taux": 70}})
    resultat = simulateur.echeancier(carriere).au_depart.cumul
    pensions = [_pension(t, "fonction_publique_etat") for t in resultat.tranches]
    assert {(p.statut, p.regle, p.motif, p.reduction) for p in pensions} == {
        (cumul.LIBRE, cumul.FP_2009, "pension_d_invalidite", 0.0)}


# -- la pension de fonctionnaire mise en paiement avant 2004 -----------------------

def _fonctionnaire_d_avant_2004(simulateur, naissance, depart, revenu, jour=15, mois=1):
    """Le sort, année par année de 2003 à 2006, de la pension de 24 000 € que l'État sert à une
    fonctionnaire partie à ``depart``, contractuelle d'un ministère pour ``revenu`` par an."""
    resultat = _cumul_prete(
        simulateur, naissance, depart, [Metier("fonctionnaire_etat", 24.0)],
        _emploi(depart + 0.5, 2007 - naissance, affiliation="contractuel_public"),
        {"fonction_publique_etat": 24000.0}, dict.fromkeys(range(2003, 2007), revenu), jour, mois)
    annees = {annee: set() for annee in range(2003, 2007)}
    for tranche in resultat.tranches:
        pension = _pension(tranche, "fonction_publique_etat")
        annees.get(tranche.debut.annee, set()).add(
            (pension.statut, pension.regle, pension.motif, round(pension.reduction, 2)))
    return annees


def test_la_pension_prise_avant_2004_suit_depuis_2004_la_regle_du_tiers(simulateur):
    """Les articles L. 84 à L. 86-1 de la loi n° 2003-775 valent pour toutes les pensions, celles
    « mise[s] en paiement avant le 1er janvier 2004 » comprises (article 66, VI). Partie en 2002,
    la fonctionnaire gagne 12 000 € par an, 1 000 € par mois. En 2003, plus du quart de sa
    pension : elle n'en reçoit que ce qui dépasse sa rémunération, 1 000 € de moins par mois.
    Depuis 2004, le tiers de sa pension, 8 000 €, et la moitié du minimum garanti, plus de
    5 000 €, ne sont pas dépassés : rien ne lui est retiré."""
    assert _fonctionnaire_d_avant_2004(simulateur, 1942, 60.0, 12000.0) == {
        2003: {(cumul.REDUITE, cumul.FP_1970, "remuneration", 1000.0)},
        **{annee: {(cumul.PLAFONNEE, cumul.FP_2004, "sous_le_plafond", 0.0)}
           for annee in (2004, 2005, 2006)}}


def test_l_ancienne_regle_reste_a_qui_elle_est_plus_favorable_jusqu_a_la_fin_de_2005(simulateur):
    """« Par dérogation à l'article L. 85, les titulaires d'une pension mise en paiement avant le
    1er janvier 2004 peuvent, jusqu'au 31 décembre 2005, bénéficier des règles de cumul […] en
    vigueur au 31 décembre 2003 si elles se révèlent plus favorables » (loi n° 2003-775, article
    66, VI). Pour 36 000 € par an, l'ancienne règle retire toute la pension, 2 000 € par mois,
    avant soixante-cinq ans, et rien après ; la nouvelle, ce qui dépasse 8 000 € et la moitié du
    minimum garanti, à tout âge. Née le 15 janvier 1940, la fonctionnaire a soixante-cinq ans en
    2005 : la nouvelle lui vaut mieux en 2004, l'ancienne en 2005 ; en 2006, il ne reste que la
    nouvelle."""
    minimum = simulateur.scenario_actuel.minimum_garanti.reference
    excedent = {annee: round((36000.0 - 8000.0 - minimum(annee)[0] / 2) / 12, 2)
                for annee in (2004, 2006)}
    annees = _fonctionnaire_d_avant_2004(simulateur, 1940, 62.0, 36000.0)
    assert {sort[:3] for sort in annees[2003]} == {
        (cumul.REDUITE, cumul.FP_1970, "remuneration")}
    assert annees[2004] == {(cumul.REDUITE, cumul.FP_2004, "depassement", excedent[2004])}
    assert (cumul.LIBRE, cumul.FP_1970, "limite_d_age", 0.0) in annees[2005]
    assert annees[2006] == {(cumul.REDUITE, cumul.FP_2004, "depassement", excedent[2006])}


def test_la_limite_d_age_atteinte_avant_2004_libere_la_pension_pour_toujours(simulateur):
    """L. 86, II, 3° : cumulent intégralement « les titulaires de pensions ayant atteint, avant le
    1er janvier 2004, la limite d'âge qui leur était applicable dans leur ancien emploi »,
    soixante-cinq ans pour la fonctionnaire née en janvier 1938, ou le 15 décembre 1938. Celle qui
    les a le 1er janvier 2004 même ne les a pas eus avant ce jour : la règle du tiers s'applique à
    elle en 2006."""
    annees = _fonctionnaire_d_avant_2004(simulateur, 1938, 62.0, 36000.0)
    assert annees[2004] == annees[2005] == annees[2006] == {
        (cumul.LIBRE, cumul.FP_2004, "limite_d_age", 0.0)}
    du_jour_meme = _fonctionnaire_d_avant_2004(simulateur, 1939, 62.0, 36000.0, jour=1)
    assert {sort[:3] for sort in du_jour_meme[2006]} == {
        (cumul.REDUITE, cumul.FP_2004, "depassement")}
    de_decembre = _fonctionnaire_d_avant_2004(simulateur, 1938, 62.0, 36000.0, mois=12)
    assert {sort[:3] for sort in de_decembre[2006]} == {
        (cumul.LIBRE, cumul.FP_2004, "limite_d_age")}


@pytest.mark.parametrize("statut, entree, naissance, depart, limite", [
    ("fonctionnaire_etat_super_actif", 24.0, 1938, 56.0, 60),
    ("policier", 24.0, 1945, 50.0, 55),
    ("icna", 47.0, 1944, 55.0, 57),
])
def test_avant_2004_la_limite_d_age_de_l_emploi_quitte_libere_la_pension(
        simulateur, statut, entree, naissance, depart, limite):
    """Les pensionnés « rayés des cadres […] avant d'avoir atteint la limite d'âge qui leur était
    applicable dans leur ancien emploi » ne cumulent avec un traitement public qu'à « l'âge
    correspondant à cette limite d'âge » (L. 86 de 1970) : celle du surveillant de prison parti en
    1994 est de soixante ans, la loi n° 96-452 ne l'abaissant que depuis 1996 ; celle du policier,
    de cinquante-cinq ; celle de l'ingénieur du contrôle aérien, de cinquante-sept."""
    resultat = _cumul_prete(
        simulateur, naissance, depart,
        [Metier("fonctionnaire_etat_actif", 22.0), Metier(statut, entree)],
        _emploi(depart + 0.5, limite + 1.0, affiliation="contractuel_public"),
        {"fonction_publique_etat": 24000.0},
        dict.fromkeys(range(naissance + int(depart), 2004), 36000.0))
    motifs = {mois: motif for mois, (_, motif, _) in
              _mois_par_mois(resultat, "fonction_publique_etat").items()}
    assert min(mois for mois, motif in motifs.items() if motif == "limite_d_age") == DateMois(
        naissance + limite, 2)
    assert set(motifs.values()) == {"remuneration", "limite_d_age"}


def _marin(simulateur, naissance, emploi):
    """Le sort de la pension de la marine partie à cinquante-cinq ans, 18 000 € par an, quand
    ``emploi`` lui rapporte 24 000 € l'année de ses cinquante-six ans."""
    resultat = _cumul_prete(
        simulateur, naissance, 55.0, [Metier("marin", 18.0)], emploi, {"marins": 18000.0},
        {naissance + 56: 24000.0})
    (tranche,) = resultat.tranches
    return _pension(tranche, "marins")


@pytest.mark.parametrize("naissance, regle", [
    (1955, cumul.MARINS_2004), (1962, cumul.MARINS_2004), (1973, cumul.MARINS_2027)])
def test_la_pension_du_marin_ne_se_reduit_que_d_un_emploi_public(simulateur, naissance, regle):
    """« Le titulaire d'une pension du régime de l'assurance vieillesse des marins est soumis, en
    matière de cumul, aux dispositions du titre III du livre II du code des pensions civiles et
    militaires » (L. 5552-38 du code des transports) : « Le cumul d'une pension de retraite avec
    une activité rémunérée tirée d'un emploi public est désormais limité. Le montant brut des
    revenus d'activité ne peut, en principe, excéder le tiers du montant brut de la pension »
    (réponse à la question n° 98216, JO AN du 29 août 2006). L'employeur privé ne la réduit pas :
    L. 84 ne le vise que « pour les fonctionnaires civils ». En 2027, le cumul est entier, sauf
    devant les employeurs publics, au même tiers. Pour 18 000 € de pension et 24 000 € de
    revenus dans l'année de ses cinquante-six ans, la contractuelle perd ce qui dépasse 6 000 € et
    la moitié du minimum garanti."""
    annee = (55 + 11 / 12, 56 + 11 / 12)
    privee = _marin(simulateur, naissance, _emploi(*annee))
    assert (privee.statut, privee.regle, privee.motif, privee.reduction) == (
        cumul.LIBRE, regle, "employeur_prive", 0.0)
    publique = _marin(simulateur, naissance, _emploi(*annee, affiliation="contractuel_public"))
    assert (publique.statut, publique.regle, publique.motif) == (
        cumul.REDUITE, regle, "depassement")
    minimum = simulateur.scenario_actuel.minimum_garanti.reference(naissance + 56)[0]
    tiers = publique.montant * 12 / 3
    assert tiers == pytest.approx(6000.0) or naissance + 56 > simulateur.parametres.annee_courante
    assert publique.reduction == pytest.approx((24000.0 - tiers - minimum / 2) / 12)


@pytest.mark.parametrize("niveau, puis, sort", [
    (0.8, [Metier("salarie_prive_non_cadre", 38.0)], (cumul.INTEGRAL, "pension_proportionnelle")),
    (1.2, [Metier("salarie_prive_non_cadre", 38.0)], (cumul.REDUITE, "depassement")),
    (1.2, [Metier("contractuel_public", 38.0)], (cumul.INTEGRAL, "pension_proportionnelle")),
    (0.8, [Metier("marin", 38.0, 0.8), Metier("salarie_prive_non_cadre", 44.0)],
     (cumul.REDUITE, "depassement")),
])
def test_la_petite_pension_du_marin_se_cumule_avec_un_emploi_public(
        simulateur, niveau, puis, sort):
    """« Peuvent […] cumuler intégralement une pension proportionnelle sur la caisse de retraites
    des marins avec les émoluments correspondant à un emploi public, les marins classés, lors de
    la liquidation de leur pension, dans l'une des neuf premières catégories » (décret n° 52-540
    du 7 mai 1952, article 5) et « les marins devenus fonctionnaires ou agents publics recrutés
    avant le 1er janvier 2004 et qui demeurent en activité à cette même date » (loi n° 2007-148 du
    2 février 2007, article 51). La pension est proportionnelle de quinze à vingt-cinq ans de
    services (R. 3 du code des pensions des marins). Vingt ans de navigation, de 1980 à 1999 : au
    salaire moyen de 1,2, au-delà de la neuvième catégorie, l'emploi public de 2018 la réduit,
    sauf à qui l'occupait déjà en 2000 ; vingt-six ans ne sont plus une pension proportionnelle."""
    resultat = _cumul_prete(
        simulateur, 1962, 55.25, [Metier("marin", 18.0, niveau), *puis],
        _emploi(55 + 11 / 12, 56 + 11 / 12, affiliation="contractuel_public"),
        {"marins": 12000.0}, {2018: 30000.0})
    assert {(p.statut, p.motif) for t in resultat.tranches for p in [_pension(t, "marins")]} == {
        sort}


def test_le_marin_pensionne_puis_recrute_avant_2004_garde_sa_petite_pension(simulateur):
    """L'article 51 de la loi du 2 février 2007 vaut aussi pour « les marins devenus » agents publics
    après leur pension : née en 1945, pensionnée en 2000 de vingt ans de navigation, la
    contractuelle recrutée en février 2002 la touche entière en 2004, quel que soit son classement."""
    resultat = _cumul_prete(
        simulateur, 1945, 55.25,
        [Metier("marin", 18.0, 1.2), Metier("salarie_prive_non_cadre", 38.0)],
        _emploi(57, 60, affiliation="contractuel_public"), {"marins": 12000.0},
        dict.fromkeys(range(2002, 2006), 30000.0))
    assert _mois_par_mois(resultat, "marins")[DateMois(2004, 6)] == (
        cumul.INTEGRAL, "pension_proportionnelle", 0.0)


def test_le_marin_de_2027_reste_au_tiers_devant_un_employeur_public(simulateur):
    """« Par dérogation au C du III de l'article L. 161-22 », la pension du marin partie en 2027
    suit, devant un employeur public, L. 86 du code des pensions (L. 5552-38 du code des
    transports), dont la rédaction du 31 décembre 2025 ne connaît plus de cumul intégral : passé
    soixante-sept ans, elle perd encore ce qui dépasse le tiers."""
    resultat = _cumul_prete(
        simulateur, 1960, 67.25, [Metier("marin", 18.0)],
        _emploi(67 + 11 / 12, 68 + 11 / 12, affiliation="contractuel_public"),
        {"marins": 18000.0}, {2028: 24000.0})
    assert {(p.statut, p.regle) for t in resultat.tranches for p in [_pension(t, "marins")]} == {
        (cumul.REDUITE, cumul.MARINS_2027)}


def test_le_marin_qui_reprend_la_navigation_attend_cinquante_cinq_ans(simulateur):
    """« En cas de reprise de l'une de ces activités après liquidation de la pension, celle-ci est
    suspendue jusqu'à la date ou l'âge mentionnés au premier alinéa » (L. 5552-5 du code des
    transports), cinquante-cinq ans (R. 2 du code des pensions des marins). Partie à cinquante-deux
    ans et demi, la marine qui navigue de nouveau de cinquante-trois à cinquante-six ans n'est
    payée qu'à compter de cinquante-cinq."""
    resultat = _cumul_prete(
        simulateur, 1962, 52.5, [Metier("marin", 15.0)], _emploi(53, 56, affiliation="marin"),
        {"marins": 18000.0}, dict.fromkeys(range(2015, 2019), 24000.0))
    mois = _mois_par_mois(resultat, "marins")
    assert mois[DateMois(2017, 1)] == (cumul.NON_DUE, "navigation", 1500.0)
    assert {sort for quand, sort in mois.items() if quand >= DateMois(2017, 2)} == {
        (cumul.LIBRE, "employeur_prive", 0.0)}


@pytest.mark.parametrize("metier, regime", [
    ("ministre_du_culte", "cavimac"), ("senateur", "senateurs")])
def test_le_plafond_du_salarie_ne_reduit_que_les_pensions_de_ses_regimes(
        simulateur, metier, regime):
    """« Les pensions servies par ces régimes sont réduites à due concurrence du dépassement »
    (L. 161-22, troisième alinéa) : celles du régime général, des salariés agricoles et des
    régimes spéciaux de L. 711-1, non celle des cultes ni des parlementaires, dont le modèle n'a
    pas lu la règle et qu'il sert entière."""
    resultat = _cumul_prete(
        simulateur, 1954, 62.25, [Metier(metier, 30.0)], _emploi(62 + 11 / 12, 63 + 11 / 12),
        {regime: 18000.0}, dict.fromkeys(range(2016, 2019), 60000.0))
    assert {(p.statut, p.motif) for t in resultat.tranches for p in [_pension(t, regime)]} == {
        (cumul.LIBRE, "non_lue")}


# -- les droits de l'activité et la nouvelle pension (droit/seconde.py) -------------

from facade import liquider as _liquider  # noqa: E402
from facade import seconde  # noqa: E402


def _droits(simulateur: Simulateur, naissance: int, depart: float, emploi: dict,
            metiers: list[Metier] | None = None):
    resultat, echeancier = _cumul(simulateur, naissance, depart, emploi, metiers)
    return echeancier.au_depart.droits_apres_depart, echeancier


def test_le_cumul_integral_ouvre_une_nouvelle_pension(simulateur):
    """Au taux plein depuis 2022, la salariée qui travaille de février 2023 à
    janvier 2025 se constitue une nouvelle pension au régime général — le
    salaire mensuel moyen des années qui valident un trimestre, au taux plein,
    proratisé par la durée requise — et des points de l'Agirc-Arrco sur la
    tranche 1, servis sans coefficient (L. 161-22-1-1, R. 351-29, III)."""
    droits, echeancier = _droits(simulateur, 1960, 62.25, _emploi(63, 65, niveau=0.5),
                                 [Metier("salarie_prive_non_cadre", 20.0)])
    assert [(p.motif, p.regle) for p in droits.periodes] == [
        (seconde.NOUVELLE_PENSION, seconde.LOI_2023)]
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    requis = echeancier.au_depart.trimestres_requis
    assert base.date_effet == DateMois(2025, 2)
    assert 0 < base.trimestres <= 8
    assert base.brute == pytest.approx(
        base.salaire_mensuel * 12 * 0.5 * min(1.0, base.trimestres / requis))
    assert base.plafond == pytest.approx(0.05 * simulateur.macro.plafond_securite_sociale(2025))
    assert base.montant == pytest.approx(min(base.brute, base.plafond))
    complementaire = next(p for p in droits.pensions if p.regime == "agirc_arrco")
    valeur = _liquider.valeur_du_point(simulateur.scenario_actuel, "agirc_arrco", 2025)[0]
    assert complementaire.points > 0
    assert complementaire.montant == pytest.approx(complementaire.points * valeur)


def test_la_seconde_pension_revalorise_chaque_salaire_au_millieme(simulateur):
    """Les 36 mois de cumul d'août 2025 à juillet 2028 sont sous le plafond.

    Le salaire de 2025 a déjà reçu le coefficient publié de 1,009 en 2026.
    Avec une hausse annuelle de 1,75 %, il passe à 1,026 puis à 1,043.
    Les autres salaires partent de 1, chacun en son année.
    """
    carriere = _carriere(simulateur, _emploi(65.5, 68.5, niveau=0.5))
    droits = simulateur.echeancier(carriere).au_depart.droits_apres_depart
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    assert base.date_effet == DateMois(2028, 8)
    salaires = {ligne.annee: ligne.revenu for ligne in carriere.lignes_apres_depart}
    attendu = (salaires[2025] * 1.043 + salaires[2026] * 1.034
               + salaires[2027] * 1.017 + salaires[2028]) / 36
    assert base.salaire_mensuel == pytest.approx(attendu, rel=1e-12)


def test_la_seconde_retraite_agirc_arrco_attend_le_1er_janvier_2024(simulateur):
    """Un cumul achevé en 2023 : la nouvelle pension du régime général part au
    1er septembre 2023 au plus tôt, la seconde retraite de l'Agirc-Arrco au
    1er janvier 2024 (accord du 17 novembre 2017, article 91, rédaction de
    l'avenant n° 16), et ses points se comptent au taux de calcul, 6,20 %."""
    droits, _ = _droits(simulateur, 1960, 62.25, _emploi(63, 63.5, niveau=0.5),
                        [Metier("salarie_prive_non_cadre", 20.0)])
    dates = {p.regime: p.date_effet for p in droits.pensions}
    assert dates == {"regime_general": DateMois(2023, 9), "agirc_arrco": DateMois(2024, 1)}


def test_la_nouvelle_pension_ne_depasse_pas_cinq_pour_cent_du_plafond(simulateur):
    """Trois fois le salaire moyen quatre ans durant : la nouvelle pension est
    écrêtée à 5 % du plafond de la sécurité sociale (D. 161-2-22-1)."""
    droits, _ = _droits(simulateur, 1960, 62.25, _emploi(63, 67, niveau=3.0),
                        [Metier("salarie_prive_non_cadre", 20.0)])
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    assert base.brute > base.plafond
    assert base.montant == pytest.approx(
        0.05 * simulateur.macro.plafond_securite_sociale(base.date_effet.annee))


def test_la_premiere_pension_de_2027_attend_le_cumul_entier_sans_plafond(simulateur):
    """Carrière longue partie en 2028 : rien ne s'ouvre avant l'âge du taux plein
    automatique ; ensuite, la nouvelle pension n'a plus de plafond (rédaction
    de 2026)."""
    droits, echeancier = _droits(simulateur, 1968, 60.0, _emploi(61, 68),
                                 [Metier("salarie_prive_non_cadre", 17.0)])
    assert [(p.motif, p.regle) for p in droits.periodes] == [
        (seconde.ETEINTS, seconde.LFSS_2026), (seconde.NOUVELLE_PENSION, seconde.LFSS_2026)]
    carriere = echeancier.au_depart
    base = next(p for p in droits.pensions if p.regime == "regime_general")
    assert base.plafond is None and base.montant == pytest.approx(base.brute)
    assert droits.periodes[1].debut == echeancier.au_depart.cumul.integral_depuis
    assert carriere.cumul.integral_depuis > DateMois(2034, 12)


def test_la_nouvelle_pension_de_l_independant_porte_son_revenu_annuel_moyen(simulateur):
    """Le commerçant en cumul intégral de février 2023 à juillet 2025 se
    constitue sa nouvelle pension sur son revenu annuel moyen, et non sur le
    salaire mensuel moyen du salarié (R. 351-29, III) : de 2023 à 2025,
    D. 634-1 écarte R. 351-29, et R. 634-1 fait la moyenne des revenus des
    années civiles qui valident un trimestre, « il est tenu compte du revenu
    annuel de l'année durant laquelle la pension mentionnée à l'article
    L. 161-22-1-1 prend effet » ; depuis 2026, D. 634-3 applique R. 351-29,
    dont « Les III et IV ne sont pas applicables ». Ses trente mois tombent
    sur trois années civiles, 2025, l'année de l'effet, comprise : la moyenne
    de ses revenus revalorisés vaut dix fois le salaire mensuel moyen d'une
    salariée au même revenu, et non douze."""
    metiers = [Metier("salarie_prive_non_cadre", 20.0)]
    emploi = _emploi(63, 65.5, affiliation="commercant", niveau=0.5)
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=metiers, age_liquidation=62.25,
        macro=simulateur.macro, jour_naissance=15, emploi_retraite=emploi)
    echeancier = simulateur.echeancier(carriere)
    [base] = [p for p in echeancier.au_depart.droits_apres_depart.pensions
              if p.regime == "regime_general"]
    salariee, _ = _droits(simulateur, 1960, 62.25, emploi | {
        "affiliation": "salarie_prive_non_cadre"}, metiers)
    [du_salarie] = [p for p in salariee.pensions if p.regime == "regime_general"]
    assert base.date_effet == DateMois(2025, 8)
    assert base.trimestres == du_salarie.trimestres == 12
    # Les revenus de 2023, 2024 et 2025, sur onze, douze et sept mois, chacun
    # sous le plafond de ses mois, revalorisés au mois de l'effet.
    macro = simulateur.macro
    lignes = {ligne.annee: ligne.revenu for ligne in carriere.lignes_apres_depart}
    assert sorted(lignes) == [2023, 2024, 2025]
    for annee, mois in ((2023, 11), (2024, 12), (2025, 7)):
        assert lignes[annee] < macro.plafond_securite_sociale(annee) * mois / 12
    revalorises = [lignes[annee] * macro.coefficient_revalorisation_portee_au_compte(
        annee, 2025, 8) for annee in (2023, 2024, 2025)]
    assert base.revenu_annuel_moyen == pytest.approx(sum(revalorises) / 3, rel=1e-12)
    assert base.revenu_annuel_moyen == pytest.approx(du_salarie.salaire_mensuel * 10,
                                                     rel=1e-12)
    assert base.salaire_mensuel == 0.0
    requis = echeancier.au_depart.trimestres_requis
    assert base.brute == pytest.approx(base.revenu_annuel_moyen * 0.5 * min(1.0, 12 / requis))
    assert base.montant == pytest.approx(min(base.brute, base.plafond))
    # Le journal dit sur quoi elle se calcule.
    servies = {e.id: e for e in echeancier.journal.servi(
        cumul.jour(base.date_effet), None, "composante")}
    assert "revenu annuel moyen" in servies["seconde_regime_general"].contenu["detail"]


def test_la_nouvelle_pension_du_micro_entrepreneur_porte_son_revenu_cotise(simulateur):
    """Le micro-entrepreneur en cumul intégral se constitue sa nouvelle pension
    sur le revenu que son forfait cotise, celui de ses trimestres et de son
    revenu annuel moyen (circulaire Cnav n° 2024-23, point 4 ; R. 634-1, puis
    R. 351-29, I, B, et D. 634-3), et non sur son revenu abattu. De février 2023
    à juillet 2024, ses ventes portent 12,3 % × 41,80 % / 17,75 % de leur
    montant, 0,9988 fois leur revenu abattu (D. 613-4, D. 613-6, D. 633-3)."""
    emploi = _emploi(63, 64.5, affiliation="micro_entrepreneur", niveau=0.5)
    metiers = [Metier("salarie_prive_non_cadre", 20.0)]
    abattu, _ = _droits(simulateur, 1960, 62.25, emploi, metiers)
    cotise, _ = _droits(simulateur, 1960, 62.25, emploi | {"micro": "vente"}, metiers)
    [base_abattue] = [p for p in abattu.pensions if p.regime == "regime_general"]
    [base_cotisee] = [p for p in cotise.pensions if p.regime == "regime_general"]
    assert base_cotisee.trimestres == base_abattue.trimestres > 0
    assert base_abattue.revenu_annuel_moyen > 0
    assert base_cotisee.revenu_annuel_moyen == pytest.approx(
        base_abattue.revenu_annuel_moyen * 0.123 * 0.418 / 0.1775 / 0.29, rel=1e-9)


def test_la_cotisation_minimale_porte_la_nouvelle_pension_de_l_artisane(simulateur):
    """L'artisane en cumul intégral de janvier 2024 à décembre 2025 déclare 5 %
    du salaire moyen, quelque 2 000 € par an. Elle cotise pourtant sur « 450
    fois le montant horaire du salaire minimum de croissance en vigueur le 1er
    janvier de l'année considérée » (D. 633-2), que rien n'écarte pour le
    pensionné, et ces cotisations valident trois trimestres par an (R. 351-9).
    Sa nouvelle pension « correspond aux cotisations versées » (R. 634-1 ;
    R. 351-29, I, B, par D. 634-3) : six trimestres, sur le revenu annuel moyen
    des deux assiettes minimales revalorisées, 450 × 11,65 € en 2024 et
    450 × 11,88 € en 2025, et non deux trimestres sur son revenu déclaré."""
    emploi = _emploi(63 + 11 / 12, 65 + 11 / 12, affiliation="artisan", niveau=0.05)
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier("salarie_prive_non_cadre", 20.0)],
        age_liquidation=62.25, macro=simulateur.macro, jour_naissance=15,
        emploi_retraite=emploi)
    minimales = {2024: 450 * 11.65, 2025: 450 * 11.88}
    lignes = {ligne.annee: ligne for ligne in carriere.lignes_apres_depart}
    assert sorted(lignes) == [2024, 2025]
    assert all(lignes[annee].fraction_annee == 1.0 for annee in lignes)
    assert all(lignes[annee].revenu < minimales[annee] / 2 for annee in lignes)
    droits = simulateur.echeancier(carriere).au_depart.droits_apres_depart
    [base] = [p for p in droits.pensions if p.regime == "regime_general"]
    assert base.date_effet == DateMois(2026, 1)
    assert base.trimestres == 6
    macro = simulateur.macro
    revalorisees = [minimales[annee] * macro.coefficient_revalorisation_portee_au_compte(
        annee, 2026, 1) for annee in (2024, 2025)]
    assert base.revenu_annuel_moyen == pytest.approx(sum(revalorisees) / 2, rel=1e-12)


def test_le_rci_ouvre_une_seconde_retraite_sur_les_periodes_de_2025(simulateur):
    """Le commerçant en cumul intégral de février 2023 à juillet 2025 se
    constitue des droits au RCI, mais sur ses seuls mois de 2025 : le règlement
    du régime ne les ouvre en cumul intégral que par son article 27, dans la
    rédaction de l'arrêté du 19 juin 2024, en vigueur le 1er janvier 2025
    (article 2 de l'arrêté) ; jusque-là, « les cotisations versées au présent
    régime par un retraité de ce régime afférentes à des périodes postérieures à
    la date d'arrêt du compte ne sont pas productives de droits » (article 4).
    Ses points s'achètent avec 8,1 % de son revenu sous le plafond (D. 635-7),
    au prix de 2025, 21,532 € ; la seconde pension, « calculée, liquidée et
    servie dans les conditions applicables à la pension de vieillesse du présent
    régime » et demandée « en même temps que celle du régime de base », les sert
    sans coefficient, la nouvelle pension de base étant au taux plein, à sa
    date, au point de 2025, 1,335 €."""
    metiers = [Metier("salarie_prive_non_cadre", 20.0)]
    emploi = _emploi(63, 65.5, affiliation="commercant", niveau=0.5)
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=metiers, age_liquidation=62.25,
        macro=simulateur.macro, jour_naissance=15, emploi_retraite=emploi)
    droits = simulateur.echeancier(carriere).au_depart.droits_apres_depart
    pensions = {p.regime: p for p in droits.pensions}
    assert set(pensions) == {"regime_general", "rci"}
    rci = pensions["rci"]
    assert rci.date_effet == pensions["regime_general"].date_effet == DateMois(2025, 8)
    [revenu] = [ligne.revenu for ligne in carriere.lignes_apres_depart if ligne.annee == 2025]
    assert revenu < simulateur.macro.plafond_securite_sociale(2025) * 7 / 12
    assert rci.points == pytest.approx(revenu * 0.081 / 21.532, rel=1e-12)
    assert rci.montant == pytest.approx(rci.points * 1.335, rel=1e-12)
    assert (rci.trimestres, rci.plafond, rci.revenu_annuel_moyen) == (0, None, 0.0)
    # Quarante points et plus : elle est servie (règlement, article 39).
    assert rci.points >= 40 and rci.capital is None


def test_avant_2025_le_rci_n_ouvre_rien_au_retraite(simulateur):
    """Le même commerçant, en cumul jusqu'en juillet 2024 : sa nouvelle pension
    de base, et rien au RCI, ses cotisations de retraité n'y étant « pas
    productives de droits » avant le 1er janvier 2025 (règlement, article 4)."""
    droits, _ = _droits(simulateur, 1960, 62.25,
                        _emploi(63, 64.5, affiliation="commercant", niveau=0.5),
                        [Metier("salarie_prive_non_cadre", 20.0)])
    assert {p.regime for p in droits.pensions} == {"regime_general"}


def test_le_micro_entrepreneur_achete_ses_points_de_rci_avec_son_forfait(simulateur):
    """Le micro-entrepreneur vendeur en cumul intégral jusqu'en juillet 2025 :
    ses points de RCI de 2025 s'achètent avec la part complémentaire de son
    forfait, 16,5 % de ses 12,3 % de ventes (D. 613-4, D. 613-6), comme ceux de
    sa première pension, au prix de 2025, 21,532 €."""
    emploi = _emploi(63, 65.5, affiliation="micro_entrepreneur", niveau=0.5) | {
        "micro": "vente"}
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier("salarie_prive_non_cadre", 20.0)],
        age_liquidation=62.25, macro=simulateur.macro, jour_naissance=15,
        emploi_retraite=emploi)
    droits = simulateur.echeancier(carriere).au_depart.droits_apres_depart
    [rci] = [p for p in droits.pensions if p.regime == "rci"]
    [abattu] = [ligne.revenu for ligne in carriere.lignes_apres_depart if ligne.annee == 2025]
    ventes = abattu / 0.29
    assert rci.points == pytest.approx(ventes * 0.123 * 0.165 / 21.532, rel=1e-12)
    assert rci.montant == pytest.approx(rci.points * 1.335, rel=1e-12)


def test_la_seconde_retraite_du_rci_de_moins_de_quarante_points_est_versee_en_une_fois(
        simulateur):
    """L'artisane qui déclare 5 % du salaire moyen en cumul intégral de janvier
    2024 à décembre 2025 : ses mois de 2025 lui achètent des points au RCI, 8,1 %
    de son revenu au prix de 2025, 21,532 €, moins de quarante. Sa seconde
    pension, « calculée, liquidée et servie dans les conditions applicables à la
    pension de vieillesse du présent régime » (article 27), est remplacée par un
    versement forfaitaire unique : ses points par le revenu de référence de sa
    date d'effet, janvier 2026, 21,726 € (article 39)."""
    emploi = _emploi(63 + 11 / 12, 65 + 11 / 12, affiliation="artisan", niveau=0.05)
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier("salarie_prive_non_cadre", 20.0)],
        age_liquidation=62.25, macro=simulateur.macro, jour_naissance=15,
        emploi_retraite=emploi)
    droits = simulateur.echeancier(carriere).au_depart.droits_apres_depart
    [rci] = [p for p in droits.pensions if p.regime == "rci"]
    [revenu] = [ligne.revenu for ligne in carriere.lignes_apres_depart if ligne.annee == 2025]
    assert rci.date_effet == DateMois(2026, 1)
    assert rci.points == pytest.approx(revenu * 0.081 / 21.532, rel=1e-12)
    assert rci.points < 40
    assert rci.capital == pytest.approx(rci.points * 21.726, rel=1e-12)
    assert rci.donnees()["capital"] == rci.capital


@pytest.mark.parametrize("naissance, debut, regles", [
    (1960, 26.0, [seconde.LOI_2014, seconde.LOI_2023]),
    (1954, 20.0, [seconde.LOI_2014]),
])
def test_hors_du_cumul_integral_l_activite_n_ouvre_rien(simulateur, naissance, debut,
                                                      regles):
    """Première pension de 2022 sans la durée : l'activité n'ouvre rien, ni avant
    2023 (L. 161-22-1 A) ni après (L. 161-22-1) ; première pension de 2016, au
    taux plein : rien non plus avant 2023, cumul intégral ou non."""
    depart = 62.25 if naissance == 1960 else 62.0
    droits, _ = _droits(simulateur, naissance, depart, _emploi(depart + 0.25, depart + 1.75),
                        [Metier("salarie_prive_non_cadre", debut)])
    assert [(p.motif, p.regle) for p in droits.periodes] == [
        (seconde.ETEINTS, regle) for regle in regles]
    assert droits.pensions == ()


def test_le_retour_chez_le_dernier_employeur_n_ouvre_jamais_de_droit(simulateur):
    """Au taux plein, mais revenue chez son dernier employeur trois mois après sa
    pension : aucun droit nouveau, même en cumul intégral (L. 161-22-1, 2°)."""
    droits, _ = _droits(simulateur, 1960, 62.25, _emploi(62.5, 64, "dernier", niveau=0.5),
                        [Metier("salarie_prive_non_cadre", 20.0)])
    assert droits.periodes[-1].motif == seconde.DERNIER_EMPLOYEUR
    assert droits.pensions == ()


def test_la_pension_militaire_n_eteint_pas_les_droits(simulateur):
    """Le militaire parti à quarante-cinq ans qui travaille dans le privé continue
    d'acquérir des droits dans les régimes qui ne lui servent pas de pension :
    L. 84 du code des pensions lui retire l'extinction."""
    droits, _ = _droits(simulateur, 1975, 45.0, _emploi(45.5, 50),
                        [Metier("militaire", 20.0)])
    assert {p.motif for p in droits.periodes} == {seconde.PENSION_MILITAIRE}


@pytest.mark.parametrize("metier, motif", [
    ("salarie_prive_non_cadre", seconde.REGIME_LIQUIDE),
    ("fonctionnaire_etat", seconde.REGIMES_NON_LIQUIDES),
])
def test_avant_2015_seuls_les_regimes_qui_n_ont_pas_liquide_ouvrent_des_droits(
        simulateur, metier, motif):
    """Première pension de 2011 : le salarié revenu au régime général n'y ouvre
    rien, sa pension étant définitive ; le fonctionnaire devenu salarié ouvre des
    droits au régime général, qui ne lui sert pas de pension."""
    droits, _ = _droits(simulateur, 1951, 60.5, _emploi(61, 62), [Metier(metier, 26.0)])
    assert {p.motif for p in droits.periodes} == {motif}
    assert {p.regle for p in droits.periodes} == {seconde.SANS_REGLE_GENERALE}


def test_la_nouvelle_pension_s_inscrit_au_journal(simulateur):
    """La nouvelle pension s'inscrit à sa date d'effet, dans une lignée à elle, et
    le journal la sert à partir de cette date."""
    droits, echeancier = _droits(simulateur, 1960, 62.25, _emploi(63, 65, niveau=0.5),
                                 [Metier("salarie_prive_non_cadre", 20.0)])
    date = cumul.jour(droits.pensions[0].date_effet)
    servies = {e.id: e for e in echeancier.journal.servi(date, None, "composante")}
    for pension in droits.pensions:
        entree = servies[f"seconde_{pension.regime}"]
        assert entree.contenu["montant"]["annuel"] == pytest.approx(pension.montant)
    avant = {e.id for e in echeancier.journal.servi("2024-06-01", "2024-07-01", "composante")}
    assert not any(ident.startswith("seconde_") for ident in avant)


def test_les_regles_des_droits_sont_des_versions_des_fiches():
    """Chaque règle que les droits citent est une version de leur fiche."""
    from retraite_notionnelle.noyau import carte

    versions = {v["id"] for v in carte.fiches()["droits_apres_la_premiere_pension"]["versions"]}
    assert {seconde.SANS_REGLE_GENERALE, seconde.LOI_2014, seconde.LOI_2023,
            seconde.LFSS_2026} <= versions


def test_l_activite_ouvre_une_pension_dans_le_regime_qui_n_en_servait_pas(simulateur):
    """La fonctionnaire partie en 2011, salariée de 2012 à 2016 : sa pension de
    l'État ne bouge pas, et son activité lui ouvre, à sa fin, une pension du
    régime général et une retraite Arrco, liquidées comme les autres, sur la
    durée tous régimes."""
    droits, echeancier = _droits(simulateur, 1951, 60.5, _emploi(61, 65.5),
                                 [Metier("fonctionnaire_etat", 26.0)])
    assert {p.motif for p in droits.periodes} == {seconde.REGIMES_NON_LIQUIDES}
    nouveaux = {p.regime: p for p in droits.regimes_nouveaux}
    assert {"regime_general", "arrco"} <= set(nouveaux)
    assert {p.date_effet for p in droits.regimes_nouveaux} == {echeancier.au_depart.cumul.fin}
    liquidations = [e for e in echeancier.journal
                    if e.sorte == "liquidation" and "regimes_nouveaux" in e.id]
    assert len(liquidations) == 1
    assert set(liquidations[0].contenu.donnees()["demande"]["regimes"]) >= {
        "regime_general", "arrco"}
    assert all(p.regime not in nouveaux for p in echeancier.au_depart.pensions_par_regime)


def test_la_premiere_pension_d_avant_2015_ouvre_des_droits_jusqu_en_aout_2023(simulateur):
    """« Le présent article entre en vigueur le 1er septembre 2023 » (loi
    n° 2023-270, article 26, XII), et L. 161-22-1 A, seul jusque-là à éteindre
    les droits, n'est « applicable [qu']aux assurés dont la première pension
    prend effet à compter du 1er janvier 2015 » (loi n° 2014-40, article 19,
    VIII). La fonctionnaire née le 15 janvier 1953 et partie en août 2014,
    salariée d'août 2022 à juillet 2024 : ses mois d'août 2022 à août 2023
    lui ouvrent le régime général comme à tout nouvel assuré ; ceux d'après,
    passé soixante-dix ans, la seule nouvelle pension du cumul intégral
    (L. 161-22-1, 2°). Elle a donc deux pensions du régime général et deux
    retraites de l'Agirc-Arrco : celles de ses droits ordinaires, et les
    nouvelles. Ce que la première compte de 2023, huit mois sur douze, est tenu
    par un essai de `tests/js/droits-apres-la-premiere-pension.test.js`."""
    droits, echeancier = _droits(simulateur, 1953, 61.5, _emploi(69.5, 71.5),
                                 [Metier("fonctionnaire_etat", 26.0)])
    assert [(p.debut, p.fin, p.motif, p.regle) for p in droits.periodes] == [
        (DateMois(2022, 8), DateMois(2023, 1), seconde.REGIMES_NON_LIQUIDES,
         seconde.SANS_REGLE_GENERALE),
        (DateMois(2023, 1), DateMois(2023, 9), seconde.REGIMES_NON_LIQUIDES,
         "transition_2023"),
        (DateMois(2023, 9), DateMois(2024, 8), seconde.NOUVELLE_PENSION, seconde.LOI_2023),
    ]
    assert {p.regime for p in droits.regimes_nouveaux} == {"regime_general", "agirc_arrco"}
    assert {p.regime for p in droits.pensions} == {"regime_general", "agirc_arrco"}


def test_la_pension_militaire_ouvre_le_regime_general_a_son_age(simulateur):
    """Le militaire parti à quarante-cinq ans, salarié jusqu'à cinquante ans :
    son régime général n'ouvre qu'à l'âge légal, où ses droits se liquident."""
    droits, echeancier = _droits(simulateur, 1975, 45.0, _emploi(45.5, 50),
                                 [Metier("militaire", 20.0)])
    base = next(p for p in droits.regimes_nouveaux if p.regime == "regime_general")
    carriere = echeancier.au_depart
    assert base.date_effet > echeancier.au_depart.cumul.fin
    assert base.date_effet.annee >= 1975 + 62
    assert carriere.pensions_par_regime[0].regime == "fonction_publique_etat"


def test_la_pension_militaire_d_avant_2015_laisse_ouvrir_les_autres_regimes(simulateur):
    """« Les assurés ayant liquidé une première pension de base avant le 1er janvier 2015 restent
    soumis à la législation en vigueur avant la loi du 20 janvier 2014 » (circulaire
    DSS/3A/2014/347, point 2). Pensionnée de l'armée en 1999, fonctionnaire de l'État jusqu'en
    2019, salariée ensuite jusqu'en 2021 : le régime général, qui ne lui sert rien, lui ouvre des
    droits."""
    droits, _ = _droits(simulateur, 1957, 62.0, _emploi(62.25, 64),
                        [Metier("militaire", 22.0), Metier("fonctionnaire_etat", 42.0)])
    assert {(p.motif, p.regle) for p in droits.periodes} == {
        (seconde.REGIMES_NON_LIQUIDES, seconde.SANS_REGLE_GENERALE)}
    assert "regime_general" in {p.regime for p in droits.regimes_nouveaux}


@pytest.mark.parametrize("statut, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl"),
])
def test_la_pension_militaire_deja_servie_n_est_pas_une_nouvelle_pension(
        simulateur, statut, regime):
    """« Les militaires retraités qui n'exercent pas la faculté de renonciation ci-dessus
    acquièrent des droits à pension civile au titre de leur nouvel emploi » (L. 77 du code des
    pensions). Militaire de 1990 à février 2017, puis fonctionnaire d'août 2017 à la fin de
    janvier 2032, soit quatorze ans et demi : 58 trimestres, sur les 172 de la génération 1970.
    La pension que l'armée lui sert depuis 2017 n'en est pas une autre."""
    droits, echeancier = _droits(simulateur, 1970, 47.1, _emploi(47.5, 62, affiliation=statut),
                                 [Metier("militaire", 20.0)])
    assert [p.regime for p in echeancier.au_depart.pensions_par_regime if p.montant] == [
        "fonction_publique_etat"]
    assert {p.regime for p in droits.regimes_nouveaux} == {regime}
    assert "× 58/172" in droits.regimes_nouveaux[0].detail


def test_l_activite_ne_recompte_pas_ce_qu_une_pension_deja_servie_a_paye(simulateur):
    """« La Lura ne s'applique pas lorsque l'assuré a déjà obtenu, avant le 1er juillet 2017, une
    de ses retraites de même nature dans l'un des régimes visés » (circulaire Cnav 2017/27, point
    1.3). Pensionnée de l'armée en 1995, du régime général en février 2017, l'artisane de juillet
    2017 à janvier 2018 a deux trimestres au régime des indépendants, sur 166 : les vingt-deux
    ans de salariée n'y entrent pas."""
    droits, _ = _droits(simulateur, 1955, 62.0, _emploi(62 + 5 / 12, 63, affiliation="artisan"),
                        [Metier("militaire", 20.0), Metier("salarie_prive_non_cadre", 40.0)])
    base = next(p for p in droits.regimes_nouveaux if p.regime == "rsi")
    assert "× 2/166" in base.detail and "ensemble" not in base.detail


@pytest.mark.parametrize("metier, affiliation, attendues", [
    ("salarie_prive_non_cadre", "artisan", {"rsi": 10}),
    ("artisan", "salarie_prive_non_cadre", {"regime_general": 16}),
    ("salarie_prive_non_cadre", "salarie_agricole", {"msa_salaries": 16}),
])
def test_le_regime_nouveau_ne_paie_que_l_activite_d_apres_le_depart(
        simulateur, metier, affiliation, attendues):
    """Première pension de 2014, quatre ans d'un autre métier à partir de juillet 2015 : seize
    trimestres sur les 165 de la génération 1953, dix à l'artisane, dont le régime des
    indépendants ferme en 2018. Les trente-neuf ans d'avant, que la première pension paie, n'y
    entrent ni par la liquidation unique (circulaire Cnav 2017/27, point 1.3) ni par la réunion
    des indépendants au régime général ; et l'Agirc-Arrco de 2019 ne se tient pas pour un régime
    nouveau quand l'Arrco sert déjà sa retraite."""
    droits, echeancier = _droits(
        simulateur, 1953, 61.6, _emploi(62 + 5 / 12, 66 + 5 / 12, affiliation=affiliation),
        [Metier(metier, 22.0)])
    bases = {p.regime: int(re.search(r"× (\d+)/165", p.detail).group(1))
             for p in droits.regimes_nouveaux if "/165" in p.detail}
    assert bases == attendues
    servis = {p.regime for p in echeancier.au_depart.pensions_par_regime if p.montant}
    assert not ({"arrco", "agirc_arrco"} & {p.regime for p in droits.regimes_nouveaux}
                and "arrco" in servis)


@pytest.mark.parametrize("metiers, emploi", [
    ([Metier("artisan", 21.0)], _emploi(69, 73, affiliation="artisan")),
    ([Metier("artisan", 21.0), Metier("salarie_prive_non_cadre", 34.0)],
     _emploi(62, 66, affiliation="artisan")),
    ([Metier("artisan", 18.0), Metier("salarie_prive_non_cadre", 23.0)],
     _emploi(62, 66, affiliation="artisan")),
])
def test_l_independant_pensionne_ne_rouvre_pas_son_regime_sous_un_autre_nom(
        simulateur, metiers, emploi):
    """La pension « n'est pas susceptible d'être révisée pour tenir compte des versements
    afférents à une période postérieure » (R. 351-10, que D. 634-1 applique aux artisans). La
    caisse des artisans est devenue le RSI en 2006, puis l'assurance vieillesse des indépendants
    au régime général en 2018, et leurs complémentaires le RCI en 2013 : pensionnée en 2010,
    l'artisane qui reprend son métier n'y a pas de seconde pension, même quand la première ne
    paie que des années d'avant 1973."""
    droits, _ = _droits(simulateur, 1949, 61.0, emploi, metiers)
    assert droits.regimes_nouveaux == ()
    assert seconde.REGIME_LIQUIDE in {p.motif for p in droits.periodes}


def test_l_artisane_pensionnee_devenue_salariee_ouvre_le_regime_general(simulateur):
    """Le régime général n'a rien servi à l'artisane que le RSI pensionne depuis 2010 : ses cinq
    ans de salariée, de janvier 2018 à décembre 2022, y ouvrent vingt trimestres sur 161."""
    droits, _ = _droits(simulateur, 1949, 61.0, _emploi(68 + 11 / 12, 73 + 11 / 12),
                        [Metier("artisan", 21.0)])
    base = next(p for p in droits.regimes_nouveaux if p.regime == "regime_general")
    assert "× 20/161" in base.detail


@pytest.mark.parametrize("metiers, trimestres", [
    ([Metier("militaire", 20.0), Metier("salarie_prive_non_cadre", 40.0)], 12),
    ([Metier("militaire", 20.0), Metier("salarie_prive_non_cadre", 40.0),
      Metier("artisan", 50.0)], None),
])
def test_la_liquidation_unique_ne_ferme_que_les_regimes_qu_elle_reunit(
        simulateur, metiers, trimestres):
    """« La Lura concerne les assurés relevant ou ayant relevé […] d'au moins deux des régimes
    suivants : le régime général, le régime des salariés agricoles, le régime social des
    indépendants » (circulaire Cnav 2017/27, point 1.1). Pensionnée de l'armée en 1995 et du seul
    régime général depuis juillet 2017, la salariée agricole de 2019 à 2021 ouvre la MSA : douze
    trimestres sur 166. Celle qui a aussi été artisane est « réputée avoir demandé à liquider
    l'ensemble de ses pensions » de ces régimes (L. 173-1-2) : rien ne s'y ouvre. Hors de la
    liquidation unique, les vingt-cinq années du salaire moyen se partagent avec le régime général
    déjà servi, qui compte 90 trimestres de janvier 1995 à juin 2017 : 25 × 12/102, soit trois."""
    emploi = _emploi(63 + 11 / 12, 66 + 11 / 12, affiliation="salarie_agricole")
    droits, _ = _droits(simulateur, 1955, 62 + 5 / 12, emploi, metiers)
    msa = [p for p in droits.regimes_nouveaux if p.regime == "msa_salaries"]
    if trimestres is None:
        assert msa == []
    else:
        assert f"× {trimestres}/166" in msa[0].detail
        assert "3 années au plus au salaire annuel moyen (R. 173-4-3)" in msa[0].detail


def test_le_fonctionnaire_pensionne_n_a_pas_deux_pensions_civiles(simulateur):
    """« Les titulaires de pensions civiles […] nommés à un nouvel emploi de l'Etat ou d'une des
    collectivités dont les agents sont tributaires de la [CNRACL] acquièrent au titre dudit
    emploi des droits à une pension unique rémunérant la totalité de la carrière. La pension dont
    ils bénéficiaient est alors annulée » (L. 77 du code des pensions). La fonctionnaire de l'État
    partie en 2014, puis fonctionnaire territoriale, n'ajoute pas à sa pension une pension de la
    CNRACL qui paierait une seconde fois ses services de l'État."""
    droits, _ = _droits(simulateur, 1953, 61.5, _emploi(62.5, 64.5,
                        affiliation="fonctionnaire_territorial_hospitalier"),
                        [Metier("fonctionnaire_etat", 22.0)])
    assert droits.regimes_nouveaux == ()


def test_deux_pensions_ouvertes_le_meme_mois_ont_chacune_leur_majoration(simulateur):
    """La mère de trois enfants, partie de l'État en août 1997, demande sa pension du régime
    général pour février 2004, le mois où cesse son activité d'artisane : ce mois ouvre aussi celle
    des artisans, et la majoration de chacune s'inscrit. La page refusait cette saisie."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1937, mois_naissance=8, jour_naissance=1, sexe="F",
        metiers=[Metier("fonctionnaire_etat", 20.0), Metier("salarie_prive_non_cadre", 43.0)],
        age_liquidation=60.0, macro=simulateur.macro, nombre_enfants=3,
        naissances_enfants=[1960, 1962, 1964], demandes_de_pension={"regime_general": 66.5},
        emploi_retraite=_emploi(63, 66.5, affiliation="artisan"))
    echeancier = simulateur.echeancier(carriere)
    nouveaux = echeancier.au_depart.droits_apres_depart.regimes_nouveaux
    assert {p.regime: p.date_effet for p in nouveaux}["cancava"] == DateMois(2004, 2)
    servies = {e.id for e in echeancier.journal.servi("2004-02-01", "2004-03-01", "composante")}
    assert {"majoration_enfants_2004-02-01",
            "majoration_enfants_2004-02-01_regimes_nouveaux"} <= servies


def test_apres_2015_l_activite_n_ouvre_aucun_regime_nouveau(simulateur):
    """Partie en 2016 de la fonction publique, salariée ensuite : rien ne
    s'ouvre au régime général (L. 161-22-1 A)."""
    droits, _ = _droits(simulateur, 1954, 62.0, _emploi(62.5, 64),
                        [Metier("fonctionnaire_etat", 26.0)])
    assert {p.motif for p in droits.periodes} == {seconde.ETEINTS}
    assert droits.regimes_nouveaux == ()
