"""Le régime temporaire des maîtres de l'enseignement privé (RETREP), calculé.

Fiche `retrep_avantages_temporaires`, intégrée le 3 décembre 2026 ; le moteur
la lit depuis le 4 décembre. Le maître « à soixante ans » qui cesse son
activité avec quinze années de services, sans le taux plein du régime
général, touche de l'État un avantage temporaire de retraite « liquidé selon
les règles suivies par le régime général pour les assurés âgés de
soixante-cinq ans » et un avantage complémentaire de même (décret n° 80-7,
articles 5 et 8), « aussi longtemps » qu'il n'a pas ce taux plein ; depuis le
29 juillet 2006, minoré comme la pension d'un enseignant titulaire du public
né la même année, et servi jusqu'à l'âge où la décote du régime général
« serait la plus proche » de cette minoration (R. 914-125 et R. 914-127). La
pension du régime général et de sa complémentaire ne part qu'à la fin de
l'avantage.

Valeurs attendues, posées à la main depuis les textes, sur les séries du
dépôt (dossier du projet `architecture/retrep/`, cas A, B et D), chaque
maîtresse née le 15 du mois, que le test déclare plutôt que de la présumer :

- A, maîtresse née en janvier 1935, entrée à 28 ans, qui cesse à 60 ans en
  février 1995 (version `decret_de_1993`) : 128 trimestres pour 152 ; sans le
  taux plein avant 65 ans, l'avantage court jusqu'en février 2000, où la
  pension du régime général part au taux plein, 50 %.
- B, née en janvier 1949, qui cesse à 60 ans en février 2009 (version
  `decret_de_2006`) : 128 trimestres pour 161. La minoration de l'enseignant
  public en 2009 : 0,5 % par trimestre manquant (loi n° 2003-775, article 66,
  III), neuf trimestres jusqu'à 62 ans et 3 mois, l'âge d'annulation de 2009
  (65 ans moins onze trimestres, article 66, II), soit 4,5 %. La décote du
  régime général de la génération 1949 : 0,875 point par trimestre
  (R. 351-27), 1,75 % de la pension ; deux trimestres font 3,5 %, trois
  5,25 % : trois sont les plus proches de 4,5 %. L'avantage cesse à 64 ans et
  3 mois, en mai 2013, où le régime général part au taux de
  50 % − 3 × 0,875 = 47,375 %.
- D, née en janvier 1963, qui part à l'âge légal, 62 ans et 9 mois, en
  novembre 2025 : dix-sept trimestres manquants de part et d'autre, 1,25 % par
  trimestre pour l'une et l'autre ; la décote est déjà la plus proche de la
  minoration au départ, l'avantage cesse le jour où il s'ouvre.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, departs

MAITRE = "maitre_enseignement_prive"
MOTIF = "avantage_temporaire"


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _maitresse(s, naissance: int, entree: float, depart: float):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(MAITRE, entree, 1.0)],
        age_liquidation=depart, macro=s.macro, mois_naissance=1, jour_naissance=15)


def _departs(s, carriere):
    return [(d.date, set(d.regimes), d.motif)
            for d in departs.departs(s.scenario_actuel, carriere)]


def _depart_de(s, carriere, regime: str):
    for date, regimes, motif in _departs(s, carriere):
        if regime in regimes:
            return date, motif
    raise AssertionError(f"{regime} n'est pas servi : {_departs(s, carriere)}")


def test_cas_a_le_regime_general_part_a_65_ans_au_taux_plein(s):
    carriere = _maitresse(s, 1935, 28.0, 60.0)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2000, 2), MOTIF)
    assert _depart_de(s, carriere, "arrco") == (DateMois(2000, 2), MOTIF)
    resultat = s.scenario_actuel.calculer(carriere)
    assert resultat.taux_liquidation == pytest.approx(0.5)


def test_cas_b_l_avantage_cesse_a_la_decote_la_plus_proche(s):
    carriere = _maitresse(s, 1949, 28.0, 60.0)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2013, 5), MOTIF)
    assert _depart_de(s, carriere, "arrco") == (DateMois(2013, 5), MOTIF)
    resultat = s.scenario_actuel.calculer(carriere)
    assert resultat.taux_liquidation == pytest.approx(0.5 - 3 * 0.00875)


def test_cas_d_l_avantage_cesse_le_jour_ou_il_s_ouvre(s):
    carriere = _maitresse(s, 1963, 27.0, 62.75)
    assert _departs(s, carriere) == [(DateMois(2025, 11), set(), "depart")]


def test_moins_de_quinze_ans_de_services_aucun_avantage(s):
    carriere = _maitresse(s, 1935, 50.0, 60.0)
    assert _departs(s, carriere) == [(DateMois(1995, 2), set(), "depart")]


def test_avant_le_1er_janvier_1980_aucun_avantage(s):
    carriere = _maitresse(s, 1915, 28.0, 60.0)
    assert _departs(s, carriere) == [(DateMois(1975, 2), set(), "depart")]


def test_avec_le_taux_plein_au_depart_aucun_avantage(s):
    # Née en 1935, entrée à 20 ans : 160 trimestres à 60 ans, plus que les
    # 152 de sa génération (L. 351-1) ; le régime général la sert au taux
    # plein dès son départ.
    carriere = _maitresse(s, 1935, 20.0, 60.0)
    assert _departs(s, carriere) == [(DateMois(1995, 2), set(), "depart")]


def test_hors_contrat_au_depart_aucun_avantage(s):
    # Le maître doit être sous contrat quand il demande l'avantage
    # (R. 914-120) : maîtresse de 28 à 45 ans, salariée du privé ensuite.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1949, sexe="F",
        metiers=[Metier(MAITRE, 28.0, 1.0), Metier("salarie_prive_non_cadre", 45.0, 1.0)],
        age_liquidation=60.0, macro=s.macro, mois_naissance=1, jour_naissance=15)
    assert _departs(s, carriere) == [(DateMois(2009, 2), set(), "depart")]


def test_a_egalite_le_taux_de_minoration_immediatement_inferieur(s):
    # Née en janvier 1951, partie à 60 ans en février 2011 (version
    # `decret_de_2006`) : 0,75 % par trimestre en 2011 (article 66, III),
    # onze trimestres jusqu'à 62 ans et 9 mois (65 ans moins neuf, II), soit
    # 8,25 %. La décote du régime général de 1951 : 0,75 point, 1,5 % par
    # trimestre ; cinq font 7,5 %, six 9 %, à égale distance. R. 914-127
    # retient le taux « immédiatement inférieur », 7,5 % : la fin à 63 ans et
    # 9 mois, en novembre 2014.
    carriere = _maitresse(s, 1951, 28.0, 60.0)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2014, 11), MOTIF)


def _avantage(resultat):
    servis = [p for p in resultat.prestations_temporaires
              if p.code == "retrep_avantage_temporaire"]
    assert len(servis) == 1, resultat.prestations_temporaires
    return servis[0]


def test_cas_a_l_avantage_au_taux_plein_de_60_a_65_ans(s):
    # La liquidation « pour les assurés âgés de soixante-cinq ans » : le
    # salaire de référence du départ, 21 459,17 €, × 50 % × 128/150 (la
    # proratisation de 1994 à 2003, L. 351-1 et R. 351-6) ; les
    # points de l'Arrco, 7 815,30 et 346,70, × 0,36978 €, sans coefficient
    # d'anticipation (cas A du dossier : 12 174 € par an).
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1935, 28.0, 60.0))
    avantage = _avantage(resultat)
    assert (avantage.debut, avantage.fin, avantage.mois) == (
        DateMois(1995, 2), DateMois(2000, 2), 60)
    attendu = 21459.17 * 0.5 * 128 / 150 + (7815.30 + 346.70) * 0.36978
    assert avantage.paliers[0].mensualite * 12 == pytest.approx(attendu, rel=1e-4)
    assert avantage.paliers[0].taux == pytest.approx(1.0)


def test_cas_b_l_avantage_minore_de_4_5_pour_cent(s):
    # Salaire de référence 28 054,06 € × 50 % × 128/161, points de l'Arrco
    # 3 621,52 et 191,73 × 1,1648 € : 15 593 € ; minorés de 4,5 %, 14 892 €
    # (cas B du dossier), de février 2009 à avril 2013.
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1949, 28.0, 60.0))
    avantage = _avantage(resultat)
    assert (avantage.debut, avantage.fin, avantage.mois) == (
        DateMois(2009, 2), DateMois(2013, 5), 51)
    brut = 28054.06 * 0.5 * 128 / 161 + (3621.52 + 191.73) * 1.1648
    assert avantage.paliers[0].taux == pytest.approx(0.955)
    assert avantage.paliers[0].mensualite * 12 == pytest.approx(brut * 0.955, rel=1e-4)


def test_la_minoration_lit_la_duree_de_l_enseignant_public(s):
    # Née en janvier 1947, entrée à 21 ans, partie à 60 ans en février 2007 :
    # 156 trimestres. L'enseignant public dont le droit s'ouvre en 2007 en
    # demande 158 (loi n° 2003-775, article 66, II ; le régime général 160
    # pour sa génération) : deux trimestres manquants, moins que les quatre
    # jusqu'à 61 ans, l'âge d'annulation de 2007, à 0,25 % chacun (III) :
    # 0,5 %, et non 1 %. La décote du régime général de 1947, 2 % par
    # trimestre, n'en est jamais plus proche qu'à zéro : l'avantage court
    # jusqu'à 65 ans, en février 2012.
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1947, 21.0, 60.0))
    avantage = _avantage(resultat)
    assert avantage.paliers[0].taux == pytest.approx(0.995)
    assert avantage.fin == DateMois(2012, 2)


# L'échelle des instituteurs (cas C du dossier). Le maître qui a servi
# quinze ans sur l'échelle indiciaire des instituteurs titulaires part à
# cinquante-cinq ans (décret n° 80-7, article 2, de 1982 à 2011) ; de
# juillet 2011 à septembre 2012, aux âges et durées que le décret
# n° 2011-1316 écrit (articles 8 et 9) ; depuis, à l'âge anticipé du 1° du I
# de L. 24 du code des pensions et aux durées de l'article 35 de la loi
# n° 2010-1330, ceux de la catégorie active (R. 914-123, 1°). Sa minoration
# est celle de l'instituteur titulaire du public né la même année
# (R. 914-125), dont l'emploi est de catégorie active.

INSTITUTEUR = "maitre_enseignement_prive_instituteur"


def _institutrice(s, naissance: int, entree: float, depart: float, mois: int = 1):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(INSTITUTEUR, entree, 1.0)],
        age_liquidation=depart, macro=s.macro, mois_naissance=mois, jour_naissance=15)


def test_cas_c_l_institutrice_part_a_59_ans_minoree_de_15_pour_cent(s):
    # Née en janvier 1967, entrée à 21 ans, trente-huit ans sur l'échelle,
    # partie à 59 ans en février 2026 (version `decret_de_2023`) : l'âge
    # anticipé de la catégorie active de 1967, 57 ans et 6 mois, est passé.
    # Le maître « à soixante ans » n'aurait rien avant l'âge légal. La
    # minoration de l'instituteur public de 1967 : 1,25 % par trimestre
    # manquant (L. 14), douze trimestres jusqu'à son âge d'annulation de
    # 62 ans, moins que les dix-sept qui le séparent de ses 169 trimestres :
    # 15 %. La décote du régime général de 1967, 1,25 % par trimestre,
    # vaut 15 % à 64 ans (douze trimestres avant 67 ans) : l'avantage cesse
    # en février 2031. Son montant : salaire de référence 41 670,11 € × 50 %
    # × 152/172, et les points de l'Arrco et de l'Agirc-Arrco, 3 511,39 et
    # 1 129,47 × 1,4386 €, sans coefficient d'anticipation, minorés de 15 %
    # (cas C du dossier : 21 325 € par an).
    carriere = _institutrice(s, 1967, 21.0, 59.0)
    resultat = s.scenario_actuel.calculer(carriere)
    avantage = _avantage(resultat)
    assert (avantage.debut, avantage.fin, avantage.mois) == (
        DateMois(2026, 2), DateMois(2031, 2), 60)
    assert avantage.paliers[0].taux == pytest.approx(0.85)
    brut = 41670.11 * 0.5 * 152 / 172 + (3511.39 + 1129.47) * 1.4386
    assert avantage.paliers[0].mensualite * 12 == pytest.approx(brut * 0.85, rel=2e-3)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2031, 2), MOTIF)


def test_le_maitre_hors_echelle_n_a_rien_a_59_ans(s):
    carriere = _maitresse(s, 1967, 21.0, 59.0)
    assert not [p for p in s.scenario_actuel.calculer(carriere).prestations_temporaires
                if p.code == "retrep_avantage_temporaire"]


def test_avant_2011_l_institutrice_part_a_55_ans(s):
    # Née en janvier 1945, entrée à 25 ans, partie à 55 ans en février 2000
    # (version `decret_de_1993`) : trente ans sur l'échelle, l'âge de
    # cinquante-cinq ans de l'article 2.
    avantage = _avantage(s.scenario_actuel.calculer(_institutrice(s, 1945, 25.0, 55.0)))
    assert avantage.debut == DateMois(2000, 2)


def test_moins_de_quinze_ans_sur_l_echelle_le_maitre_attend_soixante_ans(s):
    # Maîtresse hors échelle de 25 à 45 ans, puis sur l'échelle dix ans :
    # vingt ans de services, mais dix sur l'échelle ; rien à 55 ans.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1945, sexe="F",
        metiers=[Metier(MAITRE, 25.0, 1.0), Metier(INSTITUTEUR, 45.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15)
    assert not [p for p in s.scenario_actuel.calculer(carriere).prestations_temporaires
                if p.code == "retrep_avantage_temporaire"]


def test_en_2011_l_age_et_la_duree_du_decret_n_2011_1316(s):
    # Née le 15 juillet 1956 : 55 ans et 4 mois (article 9, 1°), que l'on
    # atteint en novembre 2011, avec 15 ans et 4 mois sur l'échelle pour une
    # liquidation de 2011 (article 8). Partie à 55 ans et 4 mois, le
    # 1er décembre 2011 (version `decret_de_2011`) : l'avantage s'ouvre ; à
    # 55 ans, en août 2011, il ne s'ouvre pas.
    ouverte = _institutrice(s, 1956, 25.0, 55 + 4 / 12, mois=7)
    assert _avantage(s.scenario_actuel.calculer(ouverte)).debut == DateMois(2011, 12)
    tot = _institutrice(s, 1956, 25.0, 55.0, mois=7)
    assert not [p for p in s.scenario_actuel.calculer(tot).prestations_temporaires
                if p.code == "retrep_avantage_temporaire"]


def test_l_avantage_ne_cesse_pas_avant_que_le_regime_general_s_ouvre(s):
    # Relecture sur Fable 5.2. Née le 15 janvier 1962, sur l'échelle de 37 à
    # 57 ans, partie en février 2019 (version `decret_de_2012`) : minorée de
    # 23,75 %. La décote du régime général « applicable à [sa] pension de
    # vieillesse » (R. 914-127) ne se lit qu'à partir de l'âge où ce régime
    # liquide, 62 ans et 6 mois pour 1962 : dix-huit trimestres avant
    # 67 ans, 22,5 %, la plus proche. L'avantage court jusqu'en août 2024, et
    # l'Arrco ne part pas avant.
    carriere = _institutrice(s, 1962, 37.0, 57.0)
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert avantage.paliers[0].taux == pytest.approx(1 - 0.2375)
    assert avantage.fin == DateMois(2024, 8)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2024, 8), MOTIF)
    assert _depart_de(s, carriere, "agirc_arrco") == (DateMois(2024, 8), MOTIF)


def test_le_temps_partiel_compte_au_prorata_sur_l_echelle(s):
    # Depuis le décret n° 85-586, les années sur l'échelle à temps partiel
    # comptent « au prorata du temps effectivement travaillé » : vingt ans à
    # mi-temps font dix ans, et non quinze ; rien à 55 ans en 2000.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1945, sexe="F", metiers=[Metier(INSTITUTEUR, 35.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        temps_partiel={annee: 0.5 for annee in range(1980, 2001)})
    assert not [p for p in s.scenario_actuel.calculer(carriere).prestations_temporaires
                if p.code == "retrep_avantage_temporaire"]


def test_avant_1985_seules_les_annees_a_temps_complet_comptent(s):
    # Le décret n° 80-7 demande « quinze années de services accomplis à temps
    # complet » sur l'échelle, jusqu'au décret n° 85-586 : née en janvier
    # 1928, sur l'échelle de 35 ans (1963) à 55 ans (février 1983), à 90 %
    # depuis 1975 ; douze ans à temps complet, rien à 55 ans.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1928, sexe="F", metiers=[Metier(INSTITUTEUR, 35.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        temps_partiel={annee: 0.9 for annee in range(1975, 1984)})
    assert not [p for p in s.scenario_actuel.calculer(carriere).prestations_temporaires
                if p.code == "retrep_avantage_temporaire"]
    # Au prorata, ces années en feraient plus de dix-neuf : la même carrière à
    # temps complet s'ouvre.
    plein = _institutrice(s, 1928, 35.0, 55.0)
    assert _avantage(s.scenario_actuel.calculer(plein)).debut == DateMois(1983, 2)
