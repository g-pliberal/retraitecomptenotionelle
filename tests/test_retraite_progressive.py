"""La retraite progressive (fiche ``retraite_progressive`` ; ``droit/progressive.py``).

L'assuré qui garde en fin de carrière une activité à temps partiel touche
une fraction de sa pension, liquidée à titre provisoire ; au départ, sa
pension complète se recalcule, et ne descend pas sous la provisoire
revalorisée — avant le décret du 8 juin 2006, elle l'était. La demande
s'ouvre selon sa date : l'âge, la durée, la quotité, et le régime où l'assuré
travaille à temps partiel ; elle liquide à titre provisoire les régimes que
nomme L. 351-15, puis tous. Les années à temps partiel portent leur quotité :
les services de la fonction publique la comptent, le traitement de référence
se lit à temps plein.
"""

from __future__ import annotations

import json
import re

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.chargement import charger_yaml
from retraite_notionnelle.noyau import versions
from retraite_notionnelle.web.site import ErreurSite

import facade
from facade import Carriere, Simulateur, compter, departs, liquidation, liquider, progressive
from outils_pont import refus_de_la_saisie, saisie_du_portage
from test_liquidation import RACINE


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, metiers: list[Metier], naissance: int = 1965,
              liquidation: float = 64, sexe: str = "F", jour: int = 15,
              **kwargs) -> Carriere:
    """La carrière d'un assuré né le 15 janvier, ou le ``jour`` dit : le jour
    se déclare, puisque les dates de la demande et du départ se comptent
    depuis lui ; celui que la présomption pose a son test
    (``test_chronologie.py`` ; feuille de route, action 135, levier 2)."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, metiers=metiers,
        age_liquidation=liquidation, macro=simulateur.macro, jour_naissance=jour, **kwargs)


def _salariee(simulateur: Simulateur, age: float | None = 60.75, quotite: float = 0.6,
              **kwargs) -> Carriere:
    demande = None if age is None else {"age": age, "quotite": quotite}
    return _carriere(simulateur, [Metier("salarie_prive_non_cadre", 20.0)],
                     retraite_progressive=demande, **kwargs)


# -- la règle, version par version ------------------------------------------------

@pytest.mark.parametrize("date, attendu", [
    # L'âge légal est celui que la loi oppose à la date d'effet de la demande,
    # à une assurée née le 15 janvier 1965 : soixante ans en 1990 (L. 351-1) ;
    # soixante-deux ans en 2014 (D. 161-2-1-9, décret n° 2011-2034), diminués
    # de deux années (L. 351-15) ; soixante-trois ans et trois mois en 2024
    # (D. 161-2-1-9, décret n° 2023-436), abaissés de deux ans (D. 161-2-24) ;
    # soixante ans depuis le 1er septembre 2025 (décret n° 2025-681).
    (DateMois(1990, 6), 60.0),
    (DateMois(2014, 6), 60.0),
    (DateMois(2024, 3), 61.25),
    (DateMois(2025, 11), 60.0),
])
def test_l_age_qui_ouvre_la_retraite_progressive(simulateur, date, attendu):
    moteur = simulateur.scenario_actuel
    carriere = _salariee(simulateur)
    assert progressive.age_minimum(moteur, carriere, date) == attendu


def test_la_duree_exigee_et_les_regimes_suivent_leurs_textes(simulateur):
    moteur = simulateur.scenario_actuel
    assert progressive.duree_requise(moteur, DateMois(1990, 1)) == 150
    assert progressive.duree_requise(moteur, DateMois(2000, 1)) == 160
    assert progressive.duree_requise(moteur, DateMois(2010, 1)) == 150
    # Le libéral ne la demande qu'en 2023 : le décret de L. 643-8-1 n'a
    # jamais paru. Mais L. 351-15 liquide sa pension avec celle du salarié.
    assert "cnavpl" not in progressive.regimes_ouverts(moteur, DateMois(2015, 1))
    assert "cnavpl" in progressive.regimes_liquides(moteur, DateMois(1990, 1))
    assert "cnbf" not in progressive.regimes_liquides(moteur, DateMois(2015, 1))
    assert {"cnavpl", "cnbf", "crpcen"} <= progressive.regimes_ouverts(moteur, DateMois(2023, 9))
    assert "fonction_publique_etat" not in progressive.regimes_ouverts(moteur, DateMois(2023, 8))
    assert "cnracl" in progressive.regimes_ouverts(moteur, DateMois(2023, 9))
    # Les IEG aussi, par leur statut (annexe 3, article 21-1, depuis le
    # 1er septembre 2023) ; la SNCF et la RATP, dont les décrets ne sont pas
    # relus, non.
    assert "ieg" not in progressive.regimes_ouverts(moteur, DateMois(2023, 8))
    assert "ieg" in progressive.regimes_ouverts(moteur, DateMois(2023, 9))
    assert "sncf" not in progressive.regimes_ouverts(moteur, DateMois(2023, 9))
    assert progressive.regimes_liquides(moteur, DateMois(2023, 9)) is None


@pytest.mark.parametrize("date, quotite, fonctionnaire, fraction", [
    # Avant le 18 décembre 2014 : trois tranches (R. 351-41).
    (DateMois(2000, 1), 0.7, False, 0.3),
    (DateMois(2000, 1), 0.5, False, 0.5),
    (DateMois(2000, 1), 0.3, False, 0.7),
    (DateMois(2000, 1), 0.9, False, None),
    # Depuis : 100 % moins la quotité, de 40 à 80 %, arrondie à l'unité, la
    # moitié comptée pour un.
    (DateMois(2020, 1), 0.6, False, 0.4),
    (DateMois(2020, 1), 0.3, False, None),
    (DateMois(2020, 1), 0.85, False, None),
    (DateMois(2020, 1), 0.625, False, 0.37),
    (DateMois(2020, 1), 0.395, False, 0.6),
    (DateMois(2020, 1), 0.805, False, None),
    # Le fonctionnaire, de 50 à 90 % (son temps partiel).
    (DateMois(2024, 1), 0.9, True, 0.1),
    (DateMois(2024, 1), 0.45, True, None),
])
def test_la_fraction_servie(simulateur, date, quotite, fonctionnaire, fraction):
    trouvee = progressive.fraction(simulateur.scenario_actuel, date, quotite, fonctionnaire)
    assert trouvee == (None if fraction is None else pytest.approx(fraction))


_FICHE = f"reference/regles/{progressive.FICHE}.yaml"


def _sous_la_fiche_retouchee(request, version: str, parametre: str, avant, apres):
    """Le moteur d'une copie des données où un paramètre d'une version de la
    fiche de la retraite progressive est récrit : le portage la lit ainsi, sur
    leur paquet."""
    def retoucher(texte: str) -> str:
        debut = texte.index(f"- id: {version}\n")
        fin = texte.find("\n- id: ", debut + 1)
        fin = len(texte) if fin < 0 else fin
        bloc = texte[debut:fin]
        retouche = bloc.replace(f"      {parametre}: {avant}\n", f"      {parametre}: {apres}\n")
        assert retouche.count("\n") == bloc.count("\n") and retouche != bloc, (version, parametre)
        return texte[:debut] + retouche + texte[fin:]

    copie = facade.donnees_retouchees(request, (version, parametre, apres), {_FICHE: retoucher})
    return Simulateur(Parametres(racine_donnees=copie)).scenario_actuel


def test_la_regle_se_lit_dans_la_fiche_et_nulle_part_ailleurs(request, simulateur):
    """Action 191 : le moteur lit les dates et les valeurs de la règle dans
    les versions de sa fiche. Une version retouchée déplace ce qu'il rend, et
    le module n'écrit plus ni date ni valeur."""
    moteur = simulateur.scenario_actuel
    assert not progressive.regle(moteur, DateMois(1988, 4))["existe"]
    assert progressive.regle(moteur, DateMois(1988, 6))["existe"]
    autre = _sous_la_fiche_retouchee(request, "cent_soixante_trimestres_1993",
                                     "duree_requise", 160, 170)
    assert progressive.duree_requise(autre, DateMois(2000, 1)) == 170
    assert progressive.duree_requise(autre, DateMois(2010, 1)) == 150
    autre = _sous_la_fiche_retouchee(request, "soixante_ans_2025", "quotite_maximum",
                                     "0.80", "0.70")
    assert progressive.fraction(autre, DateMois(2026, 1), 0.8, False) is None
    assert progressive.fraction(moteur, DateMois(2026, 1), 0.8, False) == pytest.approx(0.2)
    # D. 351-15 : la pension complète se recalcule depuis le 8 juin 2006.
    assert not progressive.recalculee(moteur, DateMois(2006, 6))
    assert progressive.recalculee(moteur, DateMois(2006, 7))
    for nom in ("DEBUT", "AGE_ABAISSE", "FRACTION_COMPLEMENTAIRE", "TOUS_REGIMES",
                "SOIXANTE_ANS", "RECALCUL", "DUREES", "REGIMES_1988", "REGIMES_2023",
                "LIQUIDES_1988", "FONCTION_PUBLIQUE"):
        assert not hasattr(progressive, nom), nom


def test_sans_la_fiche_le_calcul_s_arrete(request):
    """Un paquet périmé, sans la fiche, ne refuse pas le droit par défaut : le
    calcul s'arrête et le dit."""
    copie = facade.donnees_retouchees(request, ("sans la fiche",), {_FICHE: lambda texte: None})
    moteur = Simulateur(Parametres(racine_donnees=copie)).scenario_actuel
    with pytest.raises(LookupError, match="retraite_progressive"):
        progressive.regle(moteur, DateMois(2024, 1))


def test_le_paquet_porte_la_fiche_que_le_moteur_lit():
    """Une seule source : la fiche, que le paquet du site porte telle que la
    fabrique la prépare."""
    paquet = json.loads((RACINE / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    preparee = versions.preparer(charger_yaml(RACINE / "data" / _FICHE))
    assert paquet["fiches_datees"][progressive.FICHE] == preparee
    assert len(preparee["versions"]) == 9


@pytest.mark.parametrize("naissance, age, attendus", [
    # Au 1er février 2010, puis au 1er février 2013 : la fraction de la
    # complémentaire n'est servie qu'après la fusion.
    (1950, 60.0, (False, True)), (1950, 63.0, (True, True))])
def test_le_commercant_n_a_pas_de_fraction_complementaire_avant_2013(
        simulateur, naissance, age, attendus):
    """Règlement du RCI, article 32 (JORFARTI000025395326) : la retraite
    progressive « ne s'applique pas à la pension du régime complémentaire
    liquidée au titre d'une activité commerciale [...] lorsque, dans le régime
    vieillesse de base, une pension a été attribuée dans le cadre du dispositif
    de retraite progressive avec une entrée en jouissance antérieure au
    1er janvier 2013 ». L'artisan, lui, l'a (article 15 bis de son règlement)."""
    moteur = simulateur.scenario_actuel
    for metier, code, attendu in zip(("commercant", "artisan"), ("nric", "rco_artisans"),
                                     attendus):
        carriere = _carriere(simulateur, [Metier(metier, 20.0)], naissance=naissance,
                             liquidation=65,
                             retraite_progressive={"age": age, "quotite": 0.5})
        examinee = progressive.examiner(moteur, carriere)
        assert (code in examinee.complementaires) is attendu, code


# -- la carrière à temps partiel --------------------------------------------------

def test_les_annees_de_retraite_progressive_portent_leur_quotite(simulateur):
    """De novembre 2025 au départ, l'activité se poursuit à 60 % : le revenu
    de ces mois est réduit d'autant, et la ligne porte la quotité moyenne de
    ses mois."""
    avec = {l.annee: l for l in _salariee(simulateur).lignes}
    sans = {l.annee: l for l in _salariee(simulateur, age=None).lignes}
    assert avec[2024].quotite == 1.0 and avec[2024].revenu == sans[2024].revenu
    assert avec[2025].quotite == pytest.approx((10 + 2 * 0.6) / 12)
    assert avec[2027].quotite == pytest.approx(0.6)
    assert avec[2027].revenu == pytest.approx(0.6 * sans[2027].revenu)


@pytest.mark.parametrize("trimestres, quotite, services", [
    (4, 1.0, 4), (4, 0.7, 3), (4, 0.6, 2), (4, 0.625, 3), (2, 0.5, 1),
])
def test_les_services_d_un_temps_partiel_comptent_leur_duree_reelle(
        trimestres, quotite, services):
    assert compter.services_a_temps_partiel(trimestres, quotite) == services


def _pension_de_l_etat(moteur, carriere: Carriere):
    [etat] = [p for p in moteur.calculer(carriere).pensions_par_regime
              if p.regime == "fonction_publique_etat"]
    return etat


@pytest.mark.parametrize("jour, depart", [(15, DateMois(2027, 2)), (1, DateMois(2027, 1))])
def test_le_fonctionnaire_liquide_son_traitement_a_temps_plein(simulateur, jour, depart):
    """Le temps partiel réduit ses services, pas son traitement indiciaire,
    qui reste celui du temps plein : « ceux auxquels les intéressés
    pourraient prétendre s'ils accomplissaient des services à plein temps »
    (L. 15, I du code des pensions). Née le 1er janvier, la fonctionnaire
    part un 1er janvier : l'année du départ n'a aucun mois travaillé, et son
    traitement est celui de l'année d'avant, à temps plein lui aussi — le
    modèle en liquidait 70 %."""
    moteur = simulateur.scenario_actuel
    metiers = [Metier("fonctionnaire_etat", 23.0)]
    carriere = _carriere(simulateur, metiers, naissance=1963, jour=jour, part_primes=0.2,
                         retraite_progressive={"age": 61.0, "quotite": 0.7})
    assert carriere.date_liquidation == depart
    etat_avec = _pension_de_l_etat(moteur, carriere)
    etat_sans = _pension_de_l_etat(moteur, _carriere(simulateur, metiers, naissance=1963,
                                                     jour=jour, part_primes=0.2))
    assert etat_avec.detail.split(" × ")[0] == etat_sans.detail.split(" × ")[0]
    assert etat_sans.montant > etat_avec.montant > 0.9 * etat_sans.montant


def test_la_pension_differee_liquide_le_traitement_a_temps_plein(simulateur):
    """Radiée des cadres à soixante-deux ans pour le privé, après une année
    de service à 70 %, la fonctionnaire liquide à soixante-quatre ans le
    traitement de cette dernière année rendu à temps plein, revalorisé comme
    les pensions jusqu'à la mise en paiement (L. 15 et L. 25 du code des
    pensions)."""
    moteur = simulateur.scenario_actuel
    metiers = [Metier("fonctionnaire_etat", 23.0), Metier("salarie_prive_non_cadre", 62.0)]
    carriere = _carriere(simulateur, metiers, naissance=1963, jour=1, part_primes=0.2,
                         retraite_progressive={"age": 61.0, "quotite": 0.7})
    service = [l for l in carriere.lignes if l.affiliation == "fonctionnaire_etat"]
    assert service[-1].annee == 2024 and service[-1].quotite == pytest.approx(0.7)
    etat_avec = _pension_de_l_etat(moteur, carriere)
    etat_sans = _pension_de_l_etat(moteur, _carriere(simulateur, metiers, naissance=1963,
                                                     jour=1, part_primes=0.2))
    assert etat_avec.detail.split(" × ")[0] == etat_sans.detail.split(" × ")[0]
    assert etat_sans.montant > etat_avec.montant > 0.9 * etat_sans.montant


def test_la_pension_complete_du_fonctionnaire_n_a_pas_de_plancher(simulateur):
    """Le code des pensions liquide la pension complète « dans les conditions
    et selon les modalités de calcul applicables à sa date d'effet » (D. 37-3,
    et de même la CNRACL et les ouvriers de l'État) : la pension provisoire ne
    la borne pas, comme elle borne celle du régime général (D. 161-2-24-7)."""
    moteur = simulateur.scenario_actuel
    carriere = _carriere(simulateur, [Metier("salarie_prive_non_cadre", 23.0),
                                      Metier("fonctionnaire_etat", 35.0)],
                         naissance=1963, part_primes=0.2,
                         retraite_progressive={"age": 61.0, "quotite": 0.7})
    examinee = progressive.examiner(moteur, carriere)
    assert examinee.ouverte
    assert {"fonction_publique_etat", "regime_general"} <= examinee.bases
    provisoire = progressive.liquider(moteur, carriere, liquidation.Contexte(moteur), examinee)
    bornees = {regime for regime, *_ in progressive.initiales(
        moteur, examinee, provisoire, carriere.date_liquidation)}
    assert "regime_general" in bornees and "fonction_publique_etat" not in bornees


# -- la demande, ouverte ou fermée ------------------------------------------------

def test_la_demande_ouverte_sert_sa_fraction(simulateur):
    moteur = simulateur.scenario_actuel
    resultat = moteur.calculer(_salariee(simulateur))
    servie = resultat.retraite_progressive
    assert servie.ouverte and servie.recalculee
    assert servie.date_effet == "2025-11-01"
    assert servie.fraction == pytest.approx(0.4)
    assert servie.montant_servi == pytest.approx(0.4 * servie.montant_provisoire)
    assert "regime_general" in servie.regimes and "agirc_arrco" in servie.regimes
    assert servie.trimestres >= servie.duree_requise == 150


@pytest.mark.parametrize("carriere, motif", [
    (dict(age=58.25), progressive.AGE),
    (dict(age=60.75, quotite=0.9), progressive.QUOTITE),
    (dict(age=60.75, naissance=1925, liquidation=63), progressive.AVANT_1988),
    (dict(age=60.75, interruptions={2025: "chomage_indemnise"}), progressive.SANS_ACTIVITE),
])
def test_la_demande_fermee_dit_pourquoi(simulateur, carriere, motif):
    moteur = simulateur.scenario_actuel
    servie = moteur.calculer(_salariee(simulateur, **carriere)).retraite_progressive
    assert servie.motif == motif
    assert servie.fraction == 0.0 and servie.montant_servi == 0.0


def test_le_regime_du_temps_partiel_ouvre_la_demande(simulateur):
    """En 2016, le libéral qui réduit son activité n'a pas de retraite
    progressive ; la salariée qui l'a été liquide sa pension de libérale avec
    celle du régime général (L. 351-15), non ses points de complémentaire."""
    moteur = simulateur.scenario_actuel
    demande = {"age": 60.25, "quotite": 0.5}
    liberal = _carriere(simulateur, [Metier("profession_liberale", 25.0)], naissance=1956,
                        liquidation=63, retraite_progressive=demande)
    assert moteur.calculer(liberal).retraite_progressive.motif == progressive.SANS_REGIME
    salariee = _carriere(simulateur, [Metier("profession_liberale", 22.0),
                                      Metier("salarie_prive_non_cadre", 35.0)],
                         naissance=1956, liquidation=63, retraite_progressive=demande)
    servie = moteur.calculer(salariee).retraite_progressive
    assert servie.ouverte
    assert {"regime_general", "cnavpl", "arrco"} <= set(servie.regimes)
    assert not any(code.endswith("_complementaire") for code in servie.regimes)
    fonctionnaire = _carriere(simulateur, [Metier("fonctionnaire_etat", 23.0)],
                              naissance=1958, liquidation=63,
                              retraite_progressive={"age": 61.0, "quotite": 0.7})
    assert moteur.calculer(fonctionnaire).retraite_progressive.motif == progressive.SANS_REGIME


def test_sans_la_duree_la_demande_est_fermee(simulateur):
    """Entrée à quarante ans, la salariée n'a pas cent cinquante trimestres."""
    moteur = simulateur.scenario_actuel
    carriere = _carriere(simulateur, [Metier("salarie_prive_non_cadre", 40.0)],
                         retraite_progressive={"age": 60.75, "quotite": 0.6})
    servie = moteur.calculer(carriere).retraite_progressive
    assert servie.motif == progressive.DUREE
    assert servie.trimestres < servie.duree_requise


def test_la_liquidation_fictive_ne_voit_pas_la_retraite_progressive(simulateur):
    moteur = simulateur.scenario_actuel
    assert moteur.calculer(_salariee(simulateur), nature="fictive").retraite_progressive is None


@pytest.mark.parametrize("naissance", [1955, 1958, 1962])
def test_la_decote_de_la_pension_provisoire_ne_depasse_pas_25_pour_cent(
        simulateur, naissance):
    """Du 18 décembre 2014 au 1er septembre 2023, la décote de la pension
    provisoire ne dépasse pas 25 % (R. 351-41, D. 634-19, D. 732-167). Aucun
    code ne l'écrit : chaque régime de 1988 borne sa décote à vingt trimestres,
    et les générations qui la demandaient alors perdent 1,25 % par trimestre.
    Liquidée à soixante ans, loin de la durée et de l'âge du taux plein, la
    pension provisoire du régime général tombe à 37,5 %, pas en dessous."""
    moteur = simulateur.scenario_actuel
    carriere = _carriere(simulateur, [Metier("salarie_prive_non_cadre", 28.0)],
                         naissance=naissance, liquidation=63)
    a_soixante = facade.liquidee_au(carriere, DateMois(naissance + 60, 2))
    assert "2014-12-18" <= f"{naissance + 60}-02-01" < "2023-09-01"
    for code in progressive.regimes_ouverts(moteur, DateMois(naissance + 60, 2)):
        periode = simulateur.catalogue[code].a_la_date(f"{naissance + 60}-02-01")
        if periode is None or not periode.decote_par_trimestre:
            continue
        decote, _, _ = liquider.decote_opposable(moteur, periode, a_soixante, naissance + 60)
        assert decote * periode.decote_trimestres_maximum <= 0.25 + 1e-12, code
    ouverte = progressive.Progressive(
        DateMois(naissance + 60, 2), 0.5, progressive.OUVERTE, fraction=0.5,
        bases=frozenset({"regime_general"}))
    provisoire = progressive.liquider(moteur, carriere, liquidation.Contexte(moteur), ouverte)
    [general] = [p for p in provisoire.regimes if p.regime == "regime_general"]
    assert "taux 37.500%" in general.detail


# -- la pension complète ------------------------------------------------------------

def test_la_pension_complete_ne_descend_pas_sous_la_provisoire(simulateur):
    """Le plancher de D. 161-2-24-7 : une pension provisoire plus haute que
    la pension complète la relève, et le total contributif la compte."""
    moteur = simulateur.scenario_actuel
    carriere = _salariee(simulateur, age=None)
    demande = liquidation.demande_de_depart(carriere)
    contexte = liquidation.Contexte(moteur)
    libre = liquidation.liquider(demande, liquidation.Etat(carriere), contexte)
    [general] = [p for p in libre.regimes if p.regime == "regime_general"]
    haute = general.montant + 1000.0
    relevee = liquidation.liquider(
        demande, liquidation.Etat(carriere, initiales=(("regime_general", haute),)), contexte)
    [releve] = [p for p in relevee.regimes if p.regime == "regime_general"]
    assert releve.montant == pytest.approx(haute)
    assert "porté à la pension provisoire revalorisée" in releve.detail
    assert relevee.total == pytest.approx(libre.total + 1000.0)
    assert relevee.total_contributif == pytest.approx(libre.total_contributif + 1000.0)
    basse = liquidation.liquider(
        demande, liquidation.Etat(carriere, initiales=(("regime_general", 10.0),)), contexte)
    assert basse.total == pytest.approx(libre.total)


def _mere_de_deux_enfants(simulateur: Simulateur) -> Carriere:
    """La salariée née le 1er janvier 1969, mère de deux enfants, entrée à
    dix-huit ans, partie à soixante-quatre ans, son âge légal : les trois
    trimestres civils entiers qui suivent celui de ses soixante-trois ans,
    d'avril à décembre 2032, 3,75 % de sa pension."""
    return simulateur.carriere_simple(
        annee_naissance=1969, mois_naissance=1, jour_naissance=1, sexe="F",
        affiliation="salarie_prive_non_cadre", age_debut=18, age_liquidation=64,
        nombre_enfants=2)


def test_le_plancher_se_compare_a_la_pension_qui_porte_la_surcote_parentale(simulateur):
    """« Pour déterminer le montant le plus élevé, il convient de comparer » le
    montant entier de la pension provisoire, revalorisé — le montant calculé,
    éventuellement porté au minimum, la majoration pour enfants, la surcote et
    la majoration des assurés handicapés — « à la somme de ces éléments
    calculés à la date d'effet de la retraite définitive » (circulaire Cnav
    2018/31, 8.2, sur D. 351-15, devenu D. 161-2-24-7). La surcote parentale
    est la surcote de L. 351-1-2, ouverte un an plus tôt (L. 351-1-2-1) : elle
    se calcule sur la pension d'avant le plancher, et le plancher se compare à
    la pension qui la porte. Le moteur relevait la pension complète au
    plancher, puis la surcotait : 5 % de la pension provisoire en sus d'elle.
    """
    moteur = simulateur.scenario_actuel
    carriere = _mere_de_deux_enfants(simulateur)
    demande = liquidation.demande_de_depart(carriere)
    contexte = liquidation.Contexte(moteur)

    def liquider(*initiales):
        liquidee = liquidation.liquider(
            demande, liquidation.Etat(carriere, initiales=initiales), contexte)
        [general] = [p for p in liquidee.regimes if p.regime == "regime_general"]
        return liquidee, general, {a.code: a.montant for a in liquidee.complements.avantages}

    libre, complete, servis = liquider()
    parentale = servis["surcote_parentale"]
    avant = complete.montant - parentale
    assert parentale == pytest.approx(0.0375 * avant)

    # Sous la pension complète, mais au-dessus de la même sans sa surcote
    # parentale : la pension complète, que le plancher ne relève pas.
    entre, servie, servis = liquider(("regime_general", avant + parentale / 2))
    assert servie.montant == pytest.approx(complete.montant)
    assert servis["surcote_parentale"] == pytest.approx(parentale)
    assert "porté à la pension provisoire revalorisée" not in servie.detail
    assert entre.complements.plancher == 0.0
    assert entre.total == pytest.approx(libre.total)

    # Au-dessus d'elle : la pension provisoire, qui efface la surcote
    # parentale comme le minimum garanti l'efface au code des pensions.
    haute = complete.montant + 1000.0
    relevee, servie, servis = liquider(("regime_general", haute))
    assert servie.montant == pytest.approx(haute)
    assert "surcote_parentale" not in servis
    assert f"{complete.montant:,.2f} € avec la surcote parentale, porté à la pension " \
        "provisoire revalorisée" in servie.detail
    assert relevee.complements.plancher == pytest.approx(haute - avant)
    assert relevee.total == pytest.approx(libre.total + 1000.0)


def test_une_pension_deja_servie_ne_garde_rien_d_une_provisoire(simulateur):
    """Le plancher est le « montant entier ayant servi de base au calcul de la
    fraction » (D. 161-2-24-7) : une pension servie avant la demande n'a pas eu
    de fraction. L'agent des industries électriques et gazières né le 15 avril
    1962 touche la sienne depuis mai 2032, à la limite d'âge de soixante-dix
    ans ; la retraite progressive qu'il demande à soixante-dix ans et demi n'y
    change rien. Le moteur la relevait à ce que la même carrière aurait donné
    six mois plus tard."""
    def pension(demande):
        resultat = simulateur.scenario_actuel.calculer(_carriere(
            simulateur, [Metier("agent_ieg", 28.0)], naissance=1962, liquidation=73,
            mois_naissance=4, retraite_progressive=demande))
        [servie] = [p for p in resultat.pensions_par_regime if p.regime == "ieg"]
        assert servie.date_effet == "2032-05-01"
        return servie

    seule, avec = pension(None), pension({"age": 70.5, "quotite": 0.5})
    assert "porté à la pension provisoire revalorisée" not in avec.detail
    assert avec.montant == pytest.approx(seule.montant)


def test_avant_2006_la_pension_complete_est_la_provisoire(simulateur):
    """Avant le décret du 8 juin 2006, la pension complète ne se recalcule
    pas : le temps partiel n'y ajoute rien."""
    moteur = simulateur.scenario_actuel
    avec = moteur.calculer(_salariee(simulateur, naissance=1930, liquidation=63,
                                     quotite=0.5, age=60.25))
    assert not avec.retraite_progressive.recalculee
    [general] = [p for p in avec.pensions_par_regime if p.regime == "regime_general"]
    assert "ne se recalcule pas avant le 8 juin 2006" in general.detail


# -- l'échéancier -------------------------------------------------------------------

def test_l_echeancier_inscrit_la_fraction_puis_la_pension_complete(simulateur):
    journal = simulateur.echeancier(_salariee(simulateur)).journal
    entrees = {e.id: e for e in journal}
    evenement = entrees["retraite_progressive_assure"].contenu
    assert evenement.sorte == "retraite_progressive" and evenement.date == "2025-11-01"
    provisoire = entrees["liquidation_retraite_progressive_assure"].contenu.donnees()
    assert provisoire["demande"]["nature"] == "provisoire"
    servie = entrees["progressive_pension_regime_general"].contenu
    entiere = next(c for c in provisoire["composantes"] if c["id"] == "pension_regime_general")
    assert servie["montant"]["annuel"] == pytest.approx(0.4 * entiere["montant"]["annuel"])
    assert entrees["pension_regime_general"].remplace == "progressive_pension_regime_general"
    assert entrees["depart_assure"].contenu.sorte == "pension_definitive"


#: La pension provisoire de l'Agirc-Arrco que la retraite progressive sert avec
#: celle du régime général, de l'âge légal diminué de deux ans à l'âge du 1° de
#: L. 351-8, a sa règle à elle : « une partie de leur allocation affectée, le
#: cas échéant, d'un coefficient d'anticipation spécifique temporaire, tenant
#: compte de la durée d'assurance » (accord du 17 novembre 2017, articles 85,
#: 2, et 88 ; annexes E et V, article 3, de 2011 à 2018). La borne d'âge de la
#: liquidation ordinaire (article 85, 3) ne la touche pas : au taux plein,
#: aucun coefficient. Sous ce taux, la caisse sert le barème temporaire de sa
#: circulaire, que le modèle ne porte pas : la table des trimestres manquants
#: en tient lieu (fiche retraite_progressive, approximations). La salariée, née
#: le 15 janvier et entrée à vingt ans, demande sa retraite progressive à
#: soixante ans et trois mois : l'année de sa naissance, ses enfants, la date
#: d'effet de sa pension provisoire, et le coefficient de ses points.
PROVISOIRES_DE_L_AGIRC_ARRCO = [
    # Deux enfants : 166 trimestres sur 166 en mai 2016, le taux plein du
    # régime général, et ses points entiers.
    (1956, 2, "2016-05-01", 1.0),
    # De même, 167 sur 167 en mai 2020.
    (1960, 2, "2020-05-01", 1.0),
    # Sans enfant, 161 sur 167 : six trimestres manquants, 0,94 par la table.
    (1960, 0, "2020-05-01", 0.94),
]


@pytest.mark.parametrize("naissance, enfants, date, attendu", PROVISOIRES_DE_L_AGIRC_ARRCO)
def test_la_pension_provisoire_de_l_agirc_arrco_a_sa_regle(
        simulateur, naissance, enfants, date, attendu):
    """Servie avec la retraite progressive avant l'âge légal, la pension
    provisoire de l'Agirc-Arrco ne prend pas le coefficient de l'âge seul de
    la liquidation ordinaire : au taux plein, ses points sont entiers."""
    from retraite_notionnelle.noyau import carte

    de_la_fiche = set(carte.fiches()["coefficients_anticipation_agirc_arrco"]["regimes"])
    carriere = _salariee(simulateur, age=60.25, naissance=naissance, nombre_enfants=enfants)
    entrees = {e.id: e for e in simulateur.echeancier(carriere).journal}
    provisoire = entrees["liquidation_retraite_progressive_assure"].contenu.donnees()
    lire = re.compile(r"coefficient d'anticipation ([0-9.]+)")
    servis = {(c["debut"], float(lu.group(1)) if (lu := lire.search(c["detail"])) else 1.0)
              for c in provisoire["composantes"]
              if c["regime"] in de_la_fiche and c["montant"]["annuel"] > 0}
    assert servis == {(date, attendu)}


# -- la saisie ----------------------------------------------------------------------

def test_la_saisie_porte_la_retraite_progressive():
    base = {"naissance": "1965-01-15", "sexe": "F", "debut": "20", "liquidation": "64"}
    saisie = saisie_du_portage({**base, "progressive": "2025-11", "quotite": "60"})
    assert saisie.retraite_progressive_declaree() == {
        "age": pytest.approx(60.75), "quotite": pytest.approx(0.6)}
    assert "progressive=2025-11&quotite=60" in saisie.requete()
    with pytest.raises(ErreurSite, match=refus_de_la_saisie("quotite")):
        saisie_du_portage({**base, "quotite": "60"})
    with pytest.raises(ErreurSite, match=refus_de_la_saisie("précède le départ")):
        saisie_du_portage({**base, "progressive": "2030-01", "quotite": "60"})
    with pytest.raises(ErreurSite, match=refus_de_la_saisie("entre 1 et 99")):
        saisie_du_portage({**base, "progressive": "2025-11", "quotite": "0"})
