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
