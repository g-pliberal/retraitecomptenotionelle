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

Hors de l'échelle des instituteurs, le maître est cadre (décret n° 80-6,
article 3 ; `test_regimes_des_maitres_du_prive.py`) : au-dessus du plafond, ses
droits complémentaires sont des points de l'Agirc, et non, comme le modèle le
crut jusqu'au 26 décembre 2026, de la tranche 2 de l'Arrco. Ses points sont posés
à la main, année par année, sur le salaire de référence publié : à l'Arrco, au taux
contractuel du décret n° 80-6 et des réponses ministérielles
(`test_taux_des_maitres_du_prive.py`), 4 % jusqu'en 1979, 5,909 % en 1980, 6,1 % de
1981 à 1992, 6,8 %, 7,4 %, puis 8 % depuis 1995, un point d'avant 1999 en valant
0,387464 pour qui part après ; à l'Agirc, 16 % de 1981 à 2005, et au moins les points
de la garantie minimale à ce taux depuis 1989.
"""

from __future__ import annotations

import re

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


@pytest.mark.parametrize("appele, avantage", [(False, False), (True, True)],
                         ids=["sans-service", "service-national"])
def test_le_service_national_complete_les_quinze_ans(s, appele, avantage):
    """« Peuvent seuls être pris en compte » pour les quinze années « 2° Les périodes
    accomplies au titre du service national actif » (R. 914-122 ; « les services
    militaires », décret n° 80-7, article 4, 3°, et décret n° 2006-933, article 3). Né en
    janvier 1950, salarié en 1969, appelé en 1970, sans activité jusqu'à ce qu'il
    enseigne, en janvier 1996, à la retraite à 60 ans, loin du taux plein : quatorze ans
    d'enseignement, quinze avec le service."""
    sans_activite = {annee: "inactivite" for annee in range(1970, 1996)}
    carriere = Carriere.depuis_parcours(
        annee_naissance=1950, sexe="H",
        metiers=[Metier("salarie_prive_non_cadre", 19.0, 1.0), Metier(MAITRE, 46.0, 1.0)],
        age_liquidation=60.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        interruptions=sans_activite | ({1970: "service_militaire"} if appele else {}))
    resultat = s.scenario_actuel.calculer(carriere)
    assert avantage == any(p.code == "retrep_avantage_temporaire"
                           for p in resultat.prestations_temporaires)


@pytest.mark.parametrize("naissance, age, avantage", [(1917, 63.0, False), (1919, 62.0, True)],
                         ids=["fevrier-1980", "fevrier-1981"])
def test_les_services_militaires_comptent_depuis_1981(s, naissance, age, avantage):
    """« Peuvent seuls être pris en compte », en 1980, les services de l'enseignement
    privé et ceux de l'enseignement public (décret n° 80-7, article 4, au Journal officiel
    du 10 janvier 1980) ; le décret n° 81-234 y ajoute « 3° Les services militaires », pour
    l'avantage pris depuis le 1er janvier 1981. Appelé à vingt ans, sans activité jusqu'à
    ce qu'il enseigne, quatorze ans, avant de partir à l'âge de la mise en place, 63 ans en
    1980 et 62 ans en 1981 (article 14)."""
    entree = naissance + int(age) - 14
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier("salarie_prive_non_cadre", 19.0, 1.0), Metier(MAITRE, age - 14, 1.0)],
        age_liquidation=age, macro=s.macro, mois_naissance=1, jour_naissance=15,
        interruptions=dict.fromkeys(range(naissance + 21, entree), "inactivite")
        | {naissance + 20: "service_militaire"})
    assert bool(_servis(s.scenario_actuel.calculer(carriere))) == avantage


@pytest.mark.parametrize("statuts, naissance, avantage", [
    (["salarie_prive_non_cadre"], 1940, True), (["fonctionnaire_etat"], 1940, False),
    (["fonctionnaire_etat"], 1948, True),
    (["fonctionnaire_territorial_hospitalier", "fonctionnaire_etat"], 1940, False),
    (["fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"], 1940, True),
], ids=["salarie-en-2000", "fonctionnaire-en-2000", "fonctionnaire-en-2008",
        "territorial-puis-etat", "etat-puis-territorial"])
def test_de_1981_a_2006_le_service_que_pensionne_l_etat_ne_compte_pas(
        s, statuts, naissance, avantage):
    """« 3° Les services militaires, […] sous réserve qu'ils ne soient pas pris en compte
    pour l'octroi d'une pension ou d'une solde de réforme au titre du régime des pensions de
    l'Etat » (décret n° 80-7, article 4, LEGIARTI000006441900) ; l'article 3 du décret
    n° 2006-933 n'a plus cette réserve (LEGIARTI000006436557). Salarié ou fonctionnaire de
    vingt à trente-sept ans, appelé les deux premières années, sans activité, puis maître de
    quarante-six à soixante ans : quatorze ans d'enseignement, seize avec le service, que la
    pension du fonctionnaire compte. Passé d'une commune à l'État, ou l'inverse, à
    vingt-huit ans, il a une seule pension, du régime qu'il quitte, pour tous ses services."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[*(Metier(statut, 20.0 + 8 * rang, 1.0) for rang, statut in enumerate(statuts)),
                 Metier(MAITRE, 46.0, 1.0)],
        age_liquidation=60.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        interruptions=dict.fromkeys(range(naissance + 37, naissance + 46), "inactivite")
        | dict.fromkeys((naissance + 20, naissance + 21), "service_militaire"))
    assert bool(_servis(s.scenario_actuel.calculer(carriere))) == avantage


@pytest.mark.parametrize("naissance, age, nature, avantage", [
    (1950, 60.0, "maladie", True), (1950, 60.0, "maternite", True),
    (1950, 60.0, "invalidite", False), (1950, 60.0, "education_enfant", False),
    (1940, 60.0, "maladie", False), (1917, 63.0, "maladie", False),
], ids=["maladie-2010", "maternite-2010", "invalidite-2010", "education-2010",
        "maladie-2000", "maladie-1980"])
def test_le_conge_ou_le_maitre_reste_en_activite_est_un_service(
        s, naissance, age, nature, avantage):
    """« Les services accomplis au titre des fonctions de maîtres » (R. 914-122, 1°, et le
    décret n° 2006-933, article 3) comprennent les congés où il reste en activité, ceux du
    titulaire du public, dont il a l'assurance maladie depuis le 1er septembre 2005
    (L. 712-10-1 du code de la sécurité sociale) : la maladie, la maternité ; non l'année
    d'une pension d'invalidité, ni celle passée à élever un enfant. Le décret n° 80-7, lui,
    tient à part « Des périodes pour lesquelles les maîtres ont bénéficié, au titre du
    régime général de la sécurité sociale, des prestations maladie », que celui de 1981
    n'ajoute qu'à la durée de l'avantage (article 5, 4°). Née en janvier, maîtresse les
    quinze ans qui précèdent sa retraite, un an sans enseigner : quatorze ans
    d'enseignement."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(MAITRE, age - 15, 1.0)],
        age_liquidation=age, macro=s.macro, mois_naissance=1, jour_naissance=15,
        interruptions={naissance + int(age) - 11: nature})
    assert bool(_servis(s.scenario_actuel.calculer(carriere))) == avantage


def test_la_mere_de_trois_enfants_compte_ses_conges_comme_la_titulaire_du_public(s):
    """Sans condition d'âge pour qui remplit celles du 3° du I de L. 24 (R. 914-123, 2°, dans
    sa rédaction de 2008), dont quinze ans de services : ceux de la titulaire du public, qui
    est en activité pendant son congé de maladie. Née en 1960, trois enfants, maîtresse de
    trente-cinq à cinquante ans, malade en 2000."""
    enfants = ["1985-03", "1988-06", "1991-09"]
    def debut(**options):
        servis = _servis(s.scenario_actuel.calculer(
            _mere(s, 1960, 35.0, 50.0, enfants, **options)))
        return [avantage.debut for avantage in servis]

    assert debut() == [DateMois(2010, 2)]
    assert debut(interruptions={2000: "maladie"}) == debut()


def test_sans_une_annee_d_enseignement_aucun_avantage(s):
    """Recrutée en janvier 2008, malade dès lors, radiée pour invalidité à cinquante ans :
    sans salaire ni droit de maîtresse, l'avantage ne vaudrait rien, et la pension du régime
    général attendrait sa fin."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F",
        metiers=[Metier("salarie_prive_non_cadre", 20.0, 1.0), Metier(MAITRE, 48.0, 1.0)],
        age_liquidation=50.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        interruptions=dict.fromkeys((2008, 2009, 2010), "maladie"),
        invalidite={"pension": None, "inaptitude": False,
                    "radiation": {"age": 50.0, "imputable": False, "taux": 70}})
    assert not _servis(s.scenario_actuel.calculer(carriere))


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
    # points de l'Arrco, 10 103,93 × 0,36978 €, et ceux de l'Agirc, 1 477,18
    # (1 275,45 de tranche B, 201,73 de la garantie minimale) × 0,35109 €, sans
    # coefficient d'anticipation (cas A du dossier, qui la disait non cadre).
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1935, 28.0, 60.0))
    avantage = _avantage(resultat)
    assert (avantage.debut, avantage.fin, avantage.mois) == (
        DateMois(1995, 2), DateMois(2000, 2), 60)
    attendu = 21459.17 * 0.5 * 128 / 150 + 10103.93 * 0.36978 + 1477.18 * 0.35109
    assert avantage.paliers[0].mensualite * 12 == pytest.approx(attendu, rel=1e-4)
    assert avantage.paliers[0].taux == pytest.approx(1.0)


def test_cas_b_l_avantage_minore_de_4_5_pour_cent(s):
    # Salaire de référence 28 054,06 € × 50 % × 128/161, points de l'Arrco
    # 5 230,90 × 1,1648 €, points de l'Agirc 2 611,20 (574,56 de tranche B,
    # 2 036,64 de la garantie minimale) × 0,4132 € : 18 324 € ; minorés de
    # 4,5 %, 17 499 €, de février 2009 à avril 2013 (cas B du dossier, qui la
    # disait non cadre).
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1949, 28.0, 60.0))
    avantage = _avantage(resultat)
    assert (avantage.debut, avantage.fin, avantage.mois) == (
        DateMois(2009, 2), DateMois(2013, 5), 51)
    brut = 28054.06 * 0.5 * 128 / 161 + 5230.90 * 1.1648 + 2611.20 * 0.4132
    assert avantage.paliers[0].taux == pytest.approx(0.955)
    assert avantage.paliers[0].mensualite * 12 == pytest.approx(brut * 0.955, rel=1e-4)



def test_cas_b_l_avantage_revalorise_comme_les_pensions(s):
    # L'avantage servi suit les pensions qu'il remplace (lecture retenue,
    # déclarée, lot du 4 décembre, Q76) : sa base, la pension du régime
    # général, de 1 % au 1er avril 2009, 0,9 % en 2010, 2,1 % en 2011 et en
    # 2012, 1,3 % en 2013 ; son complémentaire, la valeur du point de l'Arrco,
    # 1,1648 € puis 1,1799, 1,1884, 1,2135, 1,2414 et 1,2513 € au 1er avril, et
    # celle de l'Agirc, 0,4132 € puis 0,4186, 0,4216, 0,4233, 0,4330 et
    # 0,4352 €. Six paliers de février 2009 à avril 2013, la minoration gardée.
    avantage = _avantage(s.scenario_actuel.calculer(_maitresse(s, 1949, 28.0, 60.0)))
    general = 28054.06 * 0.5 * 128 / 161
    arrco, agirc = 5230.90, 2611.20
    reval = [1.0, 1.01, 1.009, 1.021, 1.021, 1.013]
    valeurs = [(1.1648, 0.4132), (1.1799, 0.4186), (1.1884, 0.4216),
               (1.2135, 0.4233), (1.2414, 0.4330), (1.2513, 0.4352)]
    debuts = [DateMois(2009, 2)] + [DateMois(annee, 4) for annee in range(2009, 2014)]
    assert [palier.du for palier in avantage.paliers] == debuts
    coefficient = 1.0
    for palier, taux, (point_arrco, point_agirc) in zip(avantage.paliers, reval, valeurs):
        coefficient *= taux
        attendu = (general * coefficient + arrco * point_arrco + agirc * point_agirc) * 0.955
        assert palier.mensualite * 12 == pytest.approx(attendu, rel=2e-4)
        assert palier.taux == pytest.approx(0.955)
    # Avril 2012 : 18 595 € par an, contre 17 499 € au départ.
    assert avantage.paliers[4].mensualite * 12 == pytest.approx(18595, abs=2)
    assert avantage.total == pytest.approx(
        sum(p.mensualite * (p.au.rang - p.du.rang + 1) for p in avantage.paliers))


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
    # × 152/172, et les points de l'Arrco et de l'Agirc-Arrco, 4 922,49 et
    # 1 428,05 × 1,4386 €, sans coefficient d'anticipation, minorés de 15 %
    # (cas C du dossier : 23 416 € par an).
    carriere = _institutrice(s, 1967, 21.0, 59.0)
    resultat = s.scenario_actuel.calculer(carriere)
    avantage = _avantage(resultat)
    assert (avantage.debut, avantage.fin, avantage.mois) == (
        DateMois(2026, 2), DateMois(2031, 2), 60)
    assert avantage.paliers[0].taux == pytest.approx(0.85)
    brut = 41670.11 * 0.5 * 152 / 172 + (4922.49 + 1428.05) * 1.4386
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


@pytest.mark.parametrize("nature, avantage", [
    (None, True), ("maladie", True), ("education_enfant", False)])
def test_les_annees_de_l_echelle_sont_des_services(s, nature, avantage):
    """L'âge anticipé demande des « services accomplis à temps complet, à temps incomplet ou
    à temps partiel » sur l'échelle (R. 914-123, 1°) : le congé de maladie, où l'instituteur
    reste en activité, mais non l'année passée à élever un enfant. Née en janvier 1960,
    institutrice de quarante à cinquante-sept ans, l'âge anticipé de sa génération : dix-sept
    ans, la durée exigée de qui en a quinze en 2015 ; seize sans l'année 2010."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier(INSTITUTEUR, 40.0, 1.0)],
        age_liquidation=57.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        interruptions={} if nature is None else {2010: nature})
    assert bool(_servis(s.scenario_actuel.calculer(carriere))) == avantage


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


# Les dispenses d'âge. Le décret n° 81-234 rend les conditions d'âge
# « pas opposables » au maître en incapacité permanente que la commission de
# réforme constate, et « aux femmes et aux mères de famille » : mère de trois
# enfants, ou dont le conjoint est atteint d'une infirmité qui l'empêche
# d'exercer toute profession (article 2, troisième alinéa, du décret
# n° 80-7) ; le titre Ier ne s'applique qu'au 1er septembre 1982 (article
# 12) ; l'incapacité permanente dispense aussi des quinze ans de services
# (article 1er, troisième alinéa). Depuis le 29 juillet 2006, R. 914-123, 2°
# et 3° : l'incapacité permanente, de même (R. 914-121, 2°), et les cas des 3° et 4° du I de L. 24 du code des pensions — le parent de
# trois enfants, le fonctionnaire dont le conjoint est infirme — et de
# R. 37 ; depuis 2011, le parent de trois enfants qui en réunit les
# conditions avant 2012 (III de l'article 44 de la loi n° 2010-1330). Le
# maître en tient la minoration de l'enseignant public dans le même cas.

ENFANTS = ["1970-03", "1972-06", "1975-09"]


def _mere(s, naissance: int, entree: float, depart: float, enfants, **options):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(MAITRE, entree, 1.0)],
        age_liquidation=depart, macro=s.macro, mois_naissance=1, jour_naissance=15,
        nombre_enfants=len(enfants), naissances_enfants=enfants, **options)


def _servis(resultat):
    return [p for p in resultat.prestations_temporaires
            if p.code == "retrep_avantage_temporaire"]


def test_la_mere_de_trois_enfants_part_a_cinquante_ans_en_1995(s):
    # Née en janvier 1945, maîtresse depuis 25 ans, trois enfants : partie à
    # 50 ans en février 1995 (version `decret_de_1993`). Sans minoration
    # avant 2006, l'avantage court jusqu'au taux plein du régime général, à
    # 65 ans, en février 2010.
    avantage = _avantage(s.scenario_actuel.calculer(_mere(s, 1945, 25.0, 50.0, ENFANTS)))
    assert (avantage.debut, avantage.fin) == (DateMois(1995, 2), DateMois(2010, 2))
    assert avantage.paliers[0].taux == pytest.approx(1.0)


def test_sans_ses_trois_enfants_rien_a_cinquante_ans(s):
    assert not _servis(s.scenario_actuel.calculer(_mere(s, 1945, 25.0, 50.0, ENFANTS[:2])))


def test_la_dispense_attend_le_1er_septembre_1982(s):
    # Les articles 13 et 14 n'admettent jusque-là que les maîtres « âgés
    # d'au moins » leur âge transitoire : la mère de trois enfants née en
    # janvier 1932, partie à 50 ans en février 1982, n'a rien ; partie à
    # 50 ans et 9 mois, le 1er novembre 1982, elle a l'avantage.
    enfants = ["1957-03", "1959-06", "1962-09"]
    assert not _servis(s.scenario_actuel.calculer(_mere(s, 1932, 25.0, 50.0, enfants)))
    tard = _avantage(s.scenario_actuel.calculer(_mere(s, 1932, 25.0, 50.75, enfants)))
    assert tard.debut == DateMois(1982, 11)


def test_en_2009_la_mere_garde_la_minoration_de_l_annee_des_conditions(s):
    # Née en janvier 1955, maîtresse depuis 25 ans (1980), trois enfants nés
    # en 1980, 1982 et 1985 : quinze ans de services en 1995, l'année où
    # elle réunit les conditions du 3° du I de L. 24, que l'article 66 de la
    # loi n° 2003-775 retient pour la décote de l'enseignante publique :
    # aucune avant 2006. Partie à 54 ans en février 2009 (version
    # `decret_de_2006`) : l'avantage, sans minoration, court jusqu'à ce que
    # la décote du régime général soit nulle, à 67 ans, en février 2022.
    enfants = ["1980-03", "1982-06", "1985-09"]
    avantage = _avantage(s.scenario_actuel.calculer(_mere(s, 1955, 25.0, 54.0, enfants)))
    assert (avantage.debut, avantage.fin) == (DateMois(2009, 2), DateMois(2022, 2))
    assert avantage.paliers[0].taux == pytest.approx(1.0)


def test_depuis_2011_les_conditions_reunies_avant_2012(s):
    # Le troisième enfant né en 2012 : la mère n'a plus rien sans l'âge
    # (III de l'article 44 de la loi n° 2010-1330). Née en janvier 1965,
    # maîtresse depuis 25 ans, partie à 50 ans en février 2015.
    tard = ["1995-03", "1998-06", "2012-09"]
    assert not _servis(s.scenario_actuel.calculer(_mere(s, 1965, 25.0, 50.0, tard)))
    tot = ["1995-03", "1998-06", "2001-09"]
    avantage = _avantage(s.scenario_actuel.calculer(_mere(s, 1965, 25.0, 50.0, tot)))
    assert avantage.debut == DateMois(2015, 2)


def test_le_maitre_dont_l_epouse_est_infirme_depuis_2006(s):
    # Le 4° du I de L. 24, que R. 914-123 ouvre au maître depuis 2006 : né
    # en janvier 1952, maître depuis 25 ans, son épouse invalide depuis
    # 2005, parti à 56 ans en février 2008. Avant 2006, la dispense n'était
    # que des « femmes et mères de famille » : né en janvier 1948, parti à
    # 56 ans en février 2004, il n'a rien.
    epouse = {"naissance": "1953-03", "sexe": "F", "mariage": "1975-06",
              "ressources": 0.0, "invalidite": "2003-05"}

    def maitre(naissance):
        return Carriere.depuis_parcours(
            annee_naissance=naissance, sexe="H", metiers=[Metier(MAITRE, 25.0, 1.0)],
            age_liquidation=56.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
            conjoint=epouse)

    assert _avantage(s.scenario_actuel.calculer(maitre(1952))).debut == DateMois(2008, 2)
    assert not _servis(s.scenario_actuel.calculer(maitre(1948)))


def test_l_incapacite_permanente_sans_age_ni_duree(s):
    # Née en janvier 1953, maîtresse depuis 45 ans, que la commission de
    # réforme reconnaît inapte à ses fonctions à 55 ans, en février 2008 :
    # dix ans de services, l'âge de 55 ans ; l'un et l'autre ne sont plus
    # opposables (R. 914-121, 2°, et R. 914-123, 2°). L'enseignante publique
    # radiée pour invalidité n'a pas de décote (L. 14, I) : aucune
    # minoration.
    radiee = {"pension": None, "inaptitude": False,
              "radiation": {"age": 55.0, "imputable": False, "taux": 70}}
    carriere = Carriere.depuis_parcours(
        annee_naissance=1953, sexe="F", metiers=[Metier(MAITRE, 45.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite=radiee)
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert avantage.debut == DateMois(2008, 2)
    assert avantage.paliers[0].taux == pytest.approx(1.0)
    # Avant 2006, de même (décret n° 80-7, article 1er, troisième alinéa,
    # que le décret n° 81-234 écrit) : dix ans, servie dès février 1998.
    avant = Carriere.depuis_parcours(
        annee_naissance=1943, sexe="F", metiers=[Metier(MAITRE, 45.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite=radiee)
    assert _avantage(s.scenario_actuel.calculer(avant)).debut == DateMois(1998, 2)


def test_le_troisieme_enfant_ne_apres_le_depart_ne_dispense_de_rien(s):
    # Relecture sur Fable 5.2. Née en janvier 1945, maîtresse depuis 25 ans,
    # partie à 40 ans en février 1985, son troisième enfant né en 1987 : elle
    # n'était pas « mère de trois enfants » à son départ.
    enfants = ["1972-03", "1975-06", "1987-09"]
    assert not _servis(s.scenario_actuel.calculer(_mere(s, 1945, 25.0, 40.0, enfants)))


def test_le_conjoint_epouse_apres_le_depart_ne_dispense_de_rien(s):
    # Relecture sur Fable 5.2 : mariage en 2010, départ en février 2008.
    epouse = {"naissance": "1953-03", "sexe": "F", "mariage": "2010-06",
              "ressources": 0.0, "invalidite": "2003-05"}
    carriere = Carriere.depuis_parcours(
        annee_naissance=1952, sexe="H", metiers=[Metier(MAITRE, 25.0, 1.0)],
        age_liquidation=56.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        conjoint=epouse)
    assert not _servis(s.scenario_actuel.calculer(carriere))


# La pension d'invalidité du régime général. Le maître qui « ne rempli[t] pas
# les conditions pour obtenir du régime général [...] une pension de
# vieillesse calculée au taux normalement applicable à l'âge de soixante-cinq
# ans » touche l'avantage « aussi longtemps » qu'il ne les remplit pas
# (décret n° 80-7, article 5, puis R. 914-124 et R. 914-127) : le taux plein
# « à quelque titre que ce soit » (circulaire Cnav 36/87), celui de l'inapte
# et de l'ex-invalide compris (L. 351-8, 2°), à l'âge où il s'ouvre. De 1981
# au 28 juillet 2006, l'avantage de base est servi au titulaire d'une pension
# d'invalidité de L. 310 « sous déduction du montant de cette pension »
# (article 5, dernier alinéa, rédaction du décret n° 81-234) ; le décret
# n° 2006-933 ne le reprend pas.

INVALIDE_A_50_ANS = {"pension": 50.0, "inaptitude": False, "radiation": None}


def _institutrice_invalide(s, naissance: int, invalidite=INVALIDE_A_50_ANS):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(INSTITUTEUR, 25.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite=invalidite)


def test_l_ex_invalide_n_a_l_avantage_que_jusqu_a_60_ans(s):
    # Née le 15 janvier 1940, institutrice du privé depuis 25 ans, pension
    # d'invalidité du régime général depuis ses 50 ans (janvier 1990),
    # partie à 55 ans en février 1995 (version `decret_de_1993`) :
    # ex-invalide, elle a le taux plein du régime général dès 60 ans
    # (L. 351-8, 2°) ; l'avantage cesse en février 2000, et non à 65 ans.
    carriere = _institutrice_invalide(s, 1940)
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert (avantage.debut, avantage.fin) == (DateMois(1995, 2), DateMois(2000, 2))
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2000, 2), MOTIF)
    assert s.scenario_actuel.calculer(carriere).taux_liquidation == pytest.approx(0.5)


def test_de_1981_a_2006_l_avantage_se_sert_sous_deduction_de_la_pension_d_invalidite(s):
    # La même carrière, avec et sans la pension d'invalidité : l'avantage de
    # base est diminué du montant de cette pension, que le détail dit ;
    # l'avantage complémentaire ne l'est pas (article 8). Sous contrat au
    # départ (R. 914-120), elle travaillait avec sa pension : la première
    # catégorie, 30 % du salaire annuel moyen (L. 310, 1°), quand elle ne
    # dit pas la sienne ; la deuxième, qu'elle dit, en vaut 50 %.
    import re

    def pension_deduite(avantage):
        return float(re.search(r"pension d'invalidité ([0-9.]+) €", avantage.detail).group(1))

    invalide = _avantage(s.scenario_actuel.calculer(_institutrice_invalide(s, 1940)))
    valide = _avantage(s.scenario_actuel.calculer(_institutrice(s, 1940, 25.0, 55.0)))
    assert "sous déduction de la pension d'invalidité" in invalide.detail
    premiere = pension_deduite(invalide)
    assert valide.paliers[0].base - invalide.paliers[0].base == pytest.approx(premiere, abs=0.01)
    deuxieme = pension_deduite(_avantage(s.scenario_actuel.calculer(_institutrice_invalide(
        s, 1940, dict(INVALIDE_A_50_ANS, categorie=2)))))
    assert deuxieme == pytest.approx(premiere * 0.50 / 0.30, abs=0.02)


def test_depuis_2006_la_pension_d_invalidite_ne_se_deduit_plus(s):
    # Née le 15 janvier 1953, invalide depuis ses 50 ans (janvier 2003),
    # partie à 55 ans en février 2008 (version `decret_de_2006`) : aucune
    # déduction ; ex-invalide, elle a le taux plein du régime général à l'âge
    # légal de sa génération, 61 ans et 2 mois (L. 161-17-2,
    # L. 351-8, 2°), le 15 mars 2014 : la décote du régime général y est
    # nulle, et l'avantage cesse au 1er avril (R. 914-127).
    invalide = _avantage(s.scenario_actuel.calculer(_institutrice_invalide(s, 1953)))
    valide = _avantage(s.scenario_actuel.calculer(_institutrice(s, 1953, 25.0, 55.0)))
    assert "déduction" not in invalide.detail
    assert invalide.paliers[0].base == pytest.approx(valide.paliers[0].base)
    assert (invalide.debut, invalide.fin) == (DateMois(2008, 2), DateMois(2014, 4))


def test_le_maitre_handicape_part_au_taux_plein_du_regime_general(s):
    # L'âge abaissé du maître handicapé (R. 914-123, 5°, depuis 2011 ;
    # article 4, II, du décret n° 2006-933 avant) ouvre l'avantage, mais
    # celui-ci « cesse[...] d'être versé[...] » dès que le maître « peu[t]
    # bénéficier d'une pension de vieillesse du régime général [...] à taux
    # plein » (R. 914-127, 1°) : le départ anticipé des assurés handicapés
    # (L. 351-1-3) la lui sert au même âge, et l'avantage cesse le jour où il
    # s'ouvre.
    # Né le 15 janvier 1960, maître depuis 20 ans, incapable à 50 % depuis,
    # parti à 55 ans en février 2015 : la pension du régime général au taux
    # plein, aucun avantage ; la retraite additionnelle attend ses 62 ans, l'âge
    # légal (R. 914-138, 1°). Elle est alors la fraction « des sommes perçues au
    # titre des pensions de vieillesse » (R. 914-140) : celles de 2015, menées à
    # février 2022 — les coefficients de L. 161-23-1 (0,1 % en octobre 2015,
    # 0,8 % en octobre 2017, 0,3 % en 2019, 0,8 % en 2020 pour qui touche 2 006 €
    # par mois, entre 2 000 et 2 008 € (loi n° 2019-1446, article 81), 0,4 % en
    # 2021, 1,1 % en 2022) et la valeur du point, 1,2841 € depuis novembre 2021, le point de
    # l'Agirc en valant 0,347791548 —, et non une pension refaite à 62 ans, sans
    # la majoration des assurés handicapés. Services : 9 ans et 5 mois depuis le
    # 1er septembre 2005, 25 ans et 8 mois avant.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="H", metiers=[Metier(MAITRE, 20.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False, "radiation": None,
                    "handicap": 20.0})
    resultat = s.scenario_actuel.calculer(carriere)
    assert not _servis(resultat)
    assert _departs(s, carriere) == [
        (DateMois(2015, 2), {"regime_general", "arrco", "agirc"}, "depart"),
        (DateMois(2022, 2), {ADDITIONNEL}, "ouverture")]
    assert resultat.taux_liquidation == pytest.approx(0.5)
    prises = {p.regime: p for p in resultat.pensions_par_regime}
    points = {code: float(re.match(r"([\d,.]+) points", prises[code].detail)[1].replace(",", ""))
              for code in ("arrco", "agirc")}
    servies = (prises["regime_general"].montant * 1.001 * 1.008 * 1.003 * 1.008 * 1.004 * 1.011
               + (points["arrco"] + points["agirc"] * 0.347791548) * 1.2841)
    recents, anciens = 9 + 5 / 12, 25 + 8 / 12
    fraction = (0.08 * recents + 0.02 * anciens) / (recents + anciens)
    base = float(re.search(r" des pensions ([\d.]+) €", _additionnel(resultat).detail)[1])
    assert base == pytest.approx(servies, rel=1e-4)
    (additionnel,) = [d for d in resultat.departs if d.regimes == (ADDITIONNEL,)]
    assert additionnel.montant_a_l_effet == pytest.approx(fraction * servies, rel=1e-4)


# La mère d'un enfant invalide à 80 %. De 1982 à 2006, les conditions d'âge ne
# sont pas opposables « Aux femmes et aux mères de famille, Soit lorsqu'elles
# sont mères [...] d'un enfant vivant âgé de plus d'un an et atteint d'une
# invalidité égale ou supérieure à 80 p. 100 » (décret n° 80-7, article 2,
# troisième alinéa) ; depuis le 29 juillet 2006, à qui remplit les conditions
# du 3° du I de L. 24 (R. 914-121, 2°, et R. 914-123), lues sur l'enseignante
# publique que serait la maîtresse (fiche depart_anticipe_parents_trois_enfants).


def _mere_d_un_invalide(s, naissance: int, depart: float, enfant: str, depuis):
    return _mere(s, naissance, 25.0, depart, [enfant],
                 enfants_invalides=[{"enfant": 1, "depuis": depuis}])


def test_la_mere_d_un_enfant_invalide_part_a_cinquante_ans_en_1995(s):
    # Née en janvier 1945, maîtresse depuis 25 ans, son enfant né en 1975
    # invalide depuis sa naissance : partie à 50 ans en février 1995
    # (version `decret_de_1993`), l'avantage court jusqu'au taux plein du
    # régime général, à 65 ans, en février 2010. Sans l'invalidité, rien.
    avantage = _avantage(s.scenario_actuel.calculer(
        _mere_d_un_invalide(s, 1945, 50.0, "1975-03", None)))
    assert (avantage.debut, avantage.fin) == (DateMois(1995, 2), DateMois(2010, 2))
    assert avantage.paliers[0].taux == pytest.approx(1.0)
    assert not _servis(s.scenario_actuel.calculer(_mere(s, 1945, 25.0, 50.0, ["1975-03"])))


def test_depuis_2011_l_enfant_invalide_dispense_sans_la_limite_de_2012(s):
    # Née en janvier 1965, maîtresse depuis 25 ans, son enfant né en mars
    # 1995 reconnu invalide en juin 2013 : partie à 50 ans en février 2015,
    # l'avantage s'ouvre, quand un troisième enfant né en 2012 n'ouvre rien.
    avantage = _avantage(s.scenario_actuel.calculer(
        _mere_d_un_invalide(s, 1965, 50.0, "1995-03", "2013-06")))
    assert avantage.debut == DateMois(2015, 2)
    # L'invalidité reconnue après le départ ne dispense de rien.
    assert not _servis(s.scenario_actuel.calculer(
        _mere_d_un_invalide(s, 1965, 50.0, "1995-03", "2016-01")))


# L'avantage du maître dont le contrat est résilié pour invalidité, que le
# service l'ait causée ou non. Depuis les « faits générateurs survenus à
# compter du 1er septembre 2005 » (décret n° 2005-1404, article 5), il est
# « calculé selon les règles du régime de base […] en prenant en compte par
# anticipation les trimestres à échoir jusqu'à l'âge auquel le maître a droit à
# une pension de vieillesse […] à taux plein » (décret n° 78-252, article 4-3,
# puis R. 914-135 du code de l'éducation).

def _radiee(s, naissance: int, age: float, imputable: bool = False, entree: float = 25.0):
    invalidite = {"pension": None, "inaptitude": False,
                  "radiation": {"age": age, "imputable": imputable, "taux": 70}}
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(MAITRE, entree, 1.0)],
        age_liquidation=age, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite=invalidite)


def _regime_general(avantage):
    """La base du régime général, acquise puis anticipée, et le dénominateur."""
    trouve = re.search(r"regime_general ([0-9.]+) € \(([0-9]+) trimestres et ([0-9]+) à échoir, "
                       r"sur ([0-9]+) : ([0-9.]+) €\)", avantage.detail)
    assert trouve, avantage.detail
    acquise, trimestres, echoir, sur, anticipee = trouve.groups()
    return float(acquise), int(trimestres), int(echoir), int(sur), float(anticipee)


def test_depuis_septembre_2005_l_invalide_compte_les_trimestres_a_echoir(s):
    # Née le 15 janvier 1953, maîtresse depuis ses 25 ans, son contrat
    # résilié pour invalidité à 55 ans : l'avantage part en février 2008 et
    # se liquide jusqu'à l'âge d'annulation de la décote de sa génération,
    # 66 ans et 2 mois (L. 351-8, 1° ; mars 2019), soit jusqu'en avril 2019 ;
    # présumée inapte depuis la lettre du 29 avril 2013, elle a le taux plein
    # à son âge légal, 61 ans et 2 mois : l'avantage cesse en avril 2014. Ses
    # 120 trimestres (de 25 à 55 ans) gagnent les 44 trimestres entiers des
    # 134 mois à échoir. La liquidation de février 2008 demande 160
    # trimestres (R. 351-6, rédaction de 2003, que la liquidation du dépôt
    # lit à cette date) : 164 en dépassent la durée, et la base du régime
    # général, 50 % du salaire de référence × 120/160, devient × 160/160.
    avantage = _avantage(s.scenario_actuel.calculer(_radiee(s, 1953, 55.0)))
    assert (avantage.debut, avantage.fin) == (DateMois(2008, 2), DateMois(2014, 4))
    acquise, trimestres, echoir, sur, anticipee = _regime_general(avantage)
    assert (trimestres, echoir, sur) == (120, 44, 160)
    assert anticipee == pytest.approx(acquise * 160 / 120, abs=0.01)
    # Imputable au service ou non (articles 4-1 et 4-2, puis R. 914-133 et
    # R. 914-115), de même.
    imputable = _avantage(s.scenario_actuel.calculer(_radiee(s, 1953, 55.0, True)))
    assert _regime_general(imputable)[1:4] == (120, 44, 160)


def test_la_duree_anticipee_ne_depasse_pas_celle_du_taux_plein(s):
    # Née en janvier 1960, radiée à 50 ans en février 2010 : 100 trimestres,
    # et 68 à échoir jusqu'à 67 ans (février 2027) ; 168 dépassent les 167
    # que la génération demande (L. 161-17-3, II, du code de la sécurité
    # sociale) : la base se prend au taux plein, 167/167.
    avantage = _avantage(s.scenario_actuel.calculer(_radiee(s, 1960, 50.0)))
    acquise, trimestres, echoir, sur, anticipee = _regime_general(avantage)
    assert (trimestres, echoir, sur) == (100, 68, 167)
    assert anticipee == pytest.approx(acquise * 167 / 100, abs=0.01)


def test_avant_septembre_2005_les_seuls_trimestres_acquis(s):
    # Née en janvier 1943, radiée à 55 ans en février 1998 : l'avantage se
    # liquide sur ses seuls trimestres, à la date d'effet du décret n° 80-7.
    avantage = _avantage(s.scenario_actuel.calculer(_radiee(s, 1943, 55.0)))
    assert "à échoir" not in avantage.detail


def test_radiee_a_quarante_ans_la_base_presque_triplee(s):
    # Née en janvier 1970, maîtresse depuis ses 25 ans, radiée à 40 ans en
    # février 2010 : 60 trimestres, et 108 à échoir jusqu'à 67 ans (février
    # 2037) ; 168 restent sous la durée de la génération : la base se prend
    # sur 168 trimestres, 168/60 de celle des trimestres acquis. Présumée
    # inapte (lettre du 29 avril 2013), elle a le taux plein à l'âge de
    # l'inapte, soixante-deux ans depuis le 1er septembre 2023 (L. 351-1-5),
    # et non à son âge légal de 64 ans : l'avantage cesse en février 2032.
    avantage = _avantage(s.scenario_actuel.calculer(_radiee(s, 1970, 40.0)))
    assert (avantage.debut, avantage.fin) == (DateMois(2010, 2), DateMois(2032, 2))
    acquise, trimestres, echoir, sur, anticipee = _regime_general(avantage)
    assert (trimestres, echoir) == (60, 108)
    assert anticipee == pytest.approx(acquise * 168 / 60, abs=0.01)


def test_les_trimestres_a_echoir_s_ajoutent_a_la_duree_du_regime_general(s):
    # Relecture sur Fable 5.2. Née en janvier 1953, fonctionnaire de l'État
    # de 20 à 35 ans, puis maîtresse jusqu'à sa radiation à 55 ans, en
    # février 2008 : la base du régime général se proratise sur ses seuls
    # 80 trimestres de maîtresse, auxquels s'ajoutent les 44 à échoir ; ses
    # 60 trimestres de fonctionnaire n'y entrent pas : 124/160, soit
    # × 124/80 la base acquise.
    invalidite = {"pension": None, "inaptitude": False,
                  "radiation": {"age": 55.0, "imputable": False, "taux": 70}}
    carriere = Carriere.depuis_parcours(
        annee_naissance=1953, sexe="F",
        metiers=[Metier("fonctionnaire_etat", 20.0, 1.0), Metier(MAITRE, 35.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite=invalidite)
    acquise, trimestres, echoir, sur, anticipee = _regime_general(
        _avantage(s.scenario_actuel.calculer(carriere)))
    assert (trimestres, echoir, sur) == (80, 44, 160)
    assert anticipee == pytest.approx(acquise * 124 / 80, abs=0.01)


def test_la_comparaison_au_1er_septembre_2005(s):
    # Relecture sur Fable 5.2. Née en janvier 1950, radiée en août 2005 :
    # le fait générateur précède le 1er septembre, rien à échoir ; radiée en
    # février 2006, sous la même version, 124 trimestres et 36 à échoir
    # (jusqu'à 65 ans, février 2015), sur les 160 de l'instruction de 2005.
    assert "à échoir" not in _avantage(
        s.scenario_actuel.calculer(_radiee(s, 1950, 55.5))).detail
    acquise, trimestres, echoir, sur, anticipee = _regime_general(
        _avantage(s.scenario_actuel.calculer(_radiee(s, 1950, 56.0))))
    assert (trimestres, echoir, sur) == (124, 36, 160)
    assert anticipee == pytest.approx(acquise * 160 / 124, abs=0.01)


# De 2005 à juillet 2006, le ministère « a demandé au RETREP de liquider les
# avantages de retraite des maîtres concernés sur la base de 160 trimestres »
# (réponse ministérielle n° 55983, JO AN du 5 juillet 2005), contre les
# durées « exigées [...] à compter de 2008 et au-delà » (n° 65521) ; la
# diffusion Cnav 2005/8 ne la lie qu'aux « enseignants nés à compter de
# 1949 ». Lecture retenue (lot du 4 décembre, Q96) : un plafond, 160 au plus,
# sur la durée de la génération (R. 351-6) ; le numérateur reste la durée au
# régime général.

def test_en_2005_la_maitresse_nee_en_1945_garde_sa_duree_de_154(s):
    # Née en janvier 1945, maîtresse de 30 à 60 ans, partie en février 2005 :
    # 120 trimestres sur les 154 de sa génération, sous le plafond de 160 :
    # la base du régime général n'est pas réduite à 120/160.
    avantage = _avantage(s.scenario_actuel.calculer(_maitresse(s, 1945, 30.0, 60.0)))
    assert "au lieu de" not in avantage.detail
    base = float(re.search(r"regime_general ([0-9.]+) €", avantage.detail).group(1))
    complementaires = sum(float(x) for x in re.findall(
        r"(?:agirc|arrco) ([0-9.]+) €", avantage.detail))
    assert _annuel(avantage) == pytest.approx(complementaires + base, abs=0.05)


def test_en_2005_le_maitre_passe_par_un_autre_regime_garde_sa_base(s):
    # Née en janvier 1945, artisane de 25 à 35 ans, maîtresse ensuite, partie
    # à 60 ans en février 2005 : 140 trimestres tous régimes, 100 au régime
    # général, sur 154 : rien à plafonner.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1945, sexe="F",
        metiers=[Metier("artisan", 25.0, 1.0), Metier(MAITRE, 35.0, 1.0)],
        age_liquidation=60.0, macro=s.macro, mois_naissance=1, jour_naissance=15)
    assert "au lieu de" not in _avantage(s.scenario_actuel.calculer(carriere)).detail


# Depuis les mêmes faits générateurs (décret n° 2005-1404, article 5), « le
# montant des avantages temporaires de retraite » du maître atteint d'une
# invalidité d'au moins 60 % « ne peut être inférieur à 50 % du traitement
# afférent à l'indice détenu dans l'échelle de rémunération depuis six mois
# au moins », et « en aucun cas le montant total des prestations accordées au
# maître invalide ne peut excéder le montant du traitement » (décret
# n° 78-252, article 4-4, puis R. 914-136 du code de l'éducation). Le
# traitement est celui du dernier mois de service, ramené à l'année : le
# salaire de la carrière en janvier, × 12.

def _annuel(avantage):
    return avantage.paliers[0].mensualite * 12


def test_invalide_a_70_pour_cent_l_avantage_porte_a_la_moitie_du_traitement(s):
    # Née en janvier 1960, maîtresse depuis 32 ans, radiée à 50 ans en février
    # 2010, invalide à 70 % : son avantage, 11 678,61 € du régime général,
    # 3 094,95 points de l'Arrco × 1,1799 € et 2 286,01 de l'Agirc × 0,4186 €,
    # 16 287,25 € par an, reste sous la moitié de son
    # traitement de janvier 2010, 2 864,99 € × 12 = 34 379,88 € : il est
    # porté à 17 189,94 €.
    avantage = _avantage(s.scenario_actuel.calculer(_radiee(s, 1960, 50.0, entree=32.0)))
    assert _annuel(avantage) == pytest.approx(34379.88 / 2, abs=0.05)
    assert "50 % du traitement" in avantage.detail


def test_invalide_a_50_pour_cent_rien_ne_le_releve(s):
    # La même, invalide à 50 % : le minimum ne joue pas. Le régime général,
    # 11 678,61 € sur la durée complète, 3 094,95 points de l'Arrco × 1,1799 € et
    # 2 286,01 de l'Agirc, tous de la garantie minimale (son salaire reste sous le
    # plafond) × 0,4186 €.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier(MAITRE, 32.0, 1.0)],
        age_liquidation=50.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False,
                    "radiation": {"age": 50.0, "imputable": False, "taux": 50}})
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert _annuel(avantage) == pytest.approx(
        11678.61 + 3094.95 * 1.1799 + 2286.01 * 0.4186, abs=0.05)
    assert "traitement" not in avantage.detail


def test_avant_septembre_2005_aucun_minimum(s):
    # Relecture sur Fable 5.2. Née en janvier 1950, maîtresse depuis ses
    # 34 ans, radiée à 55 ans et demi en août 2005, invalide à 70 % : le fait
    # générateur précède le 1er septembre 2005, rien ne relève son avantage ;
    # radiée en novembre 2005, sous la même version, il est porté à la moitié
    # du traitement.
    assert "traitement" not in _avantage(
        s.scenario_actuel.calculer(_radiee(s, 1950, 55.5, entree=34.0))).detail
    assert "50 % du traitement" in _avantage(
        s.scenario_actuel.calculer(_radiee(s, 1950, 55.75, entree=34.0))).detail


def test_invalide_a_60_pour_cent_tout_juste_le_minimum_joue(s):
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier(MAITRE, 32.0, 1.0)],
        age_liquidation=50.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False,
                    "radiation": {"age": 50.0, "imputable": False, "taux": 60}})
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert _annuel(avantage) == pytest.approx(34379.88 / 2, abs=0.05)


def test_l_avantage_ne_depasse_pas_le_traitement(s):
    # Née en janvier 1950, maîtresse à trois fois le salaire de référence de 22
    # à 40 ans, puis à mi-salaire jusqu'à sa radiation à 56 ans, en février
    # 2006 : 26 547,16 points de l'Agirc × 0,3940 € = 10 459,58 €, 4 268,75 €
    # de l'Arrco et 10 083,39 € du régime général lui feraient 24 811,72 € par
    # an, au-delà de son traitement de janvier 2006, 1 409,84 € × 12 =
    # 16 918,11 € : l'avantage y est ramené.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1950, sexe="F",
        metiers=[Metier(MAITRE, 22.0, 3.0), Metier(MAITRE, 40.0, 0.5)],
        age_liquidation=56.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False,
                    "radiation": {"age": 56.0, "imputable": False, "taux": 70}})
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert _annuel(avantage) == pytest.approx(16918.11, abs=0.05)
    assert "ramené au traitement" in avantage.detail


# Le maître dont le contrat est résilié pour une invalidité « résultant de
# l'exercice de ses fonctions » (décret n° 78-252, articles 4 et 4-1, puis
# R. 914-114 et R. 914-133 du code de l'éducation), depuis les faits
# générateurs du 1er septembre 2005, « a également droit à une rente viagère
# d'invalidité cumulable avec les avantages de retraite ». Son montant est
# « une fraction du traitement afférent au dernier indice détenu », « égale au
# pourcentage d'invalidité », la part du traitement au-delà de l'indice
# majoré 681 revalorisé ne comptant que pour le tiers ; « ajoutée aux
# avantages temporaires de retraite », elle ne peut porter le revenu total
# au-delà de ce traitement (article 4-1, puis R. 914-134). Les 60 %
# « rémunérables » de la phrase qui suit celle de l'attentat ne visent que son
# relèvement, comme dans L. 28 du code des pensions, que l'article recopie et
# qui sert la rente à tout taux. Le modèle la sert, pour cette étape, pendant
# l'avantage temporaire.

RENTE = "retrep_rente_d_invalidite"


def _rente(resultat):
    servies = [p for p in resultat.prestations_temporaires if p.code == RENTE]
    return servies[0] if servies else None


def _imputable(s, naissance: int, age: float, taux: float = 70, entree: float = 32.0):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(MAITRE, entree, 1.0)],
        age_liquidation=age, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False,
                    "radiation": {"age": age, "imputable": True, "taux": taux}})


def test_la_rente_comble_l_avantage_jusqu_au_traitement(s):
    # Née en janvier 1960, maîtresse depuis 32 ans, radiée à 50 ans en février
    # 2010 pour une invalidité de service de 70 % : son traitement, 2 864,99 € × 12 = 34 379,88 €, sous
    # l'indice 681 revalorisé, compte entier ; la rente, 70 % de lui, soit
    # 24 065,92 €, ne peut porter l'avantage, 17 189,94 € (la moitié du
    # traitement), au-delà du traitement : 17 189,94 € pendant l'avantage.
    resultat = s.scenario_actuel.calculer(_imputable(s, 1960, 50.0))
    avantage, rente = _avantage(resultat), _rente(resultat)
    assert rente is not None, resultat.prestations_temporaires
    assert (rente.debut, rente.fin) == (avantage.debut, avantage.fin)
    assert _annuel(rente) == pytest.approx(34379.88 / 2, abs=0.05)
    assert "24 065,92" in rente.detail or "24065.92" in rente.detail, rente.detail
    assert _annuel(avantage) + _annuel(rente) == pytest.approx(34379.88, abs=0.05)


def test_sans_imputabilite_au_service_aucune_rente(s):
    assert _rente(s.scenario_actuel.calculer(_radiee(s, 1960, 50.0))) is None


@pytest.mark.photo
def test_a_50_pour_cent_la_rente_entiere_sous_le_traitement(s):
    # Relecture sur Fable 5.2. La même, invalide de service à 50 % : son
    # avantage n'est pas relevé, 16 287,25 € ; sa rente, 50 % de 34 379,88 €,
    # soit 17 189,94 €, laisse le total, 33 477,19 €, sous le traitement :
    # servie entière.
    resultat = s.scenario_actuel.calculer(_imputable(s, 1960, 50.0, taux=50))
    assert _annuel(_avantage(resultat)) == pytest.approx(
        11678.61 + 3094.95 * 1.1799 + 2286.01 * 0.4186, abs=0.05)
    assert _annuel(_rente(resultat)) == pytest.approx(34379.88 / 2, abs=0.05)
    assert "ramenée" not in _rente(resultat).detail


def test_avant_septembre_2005_aucune_rente(s):
    # Radiée en août 2005 : le fait générateur précède le décret n° 2005-1404 ;
    # en novembre 2005, la rente est due.
    assert _rente(s.scenario_actuel.calculer(_imputable(s, 1950, 55.5))) is None
    assert _rente(s.scenario_actuel.calculer(_imputable(s, 1950, 55.75))) is not None


# « Le total des avantages temporaires de retraite et de la rente d'invalidité
# est élevé au montant des avantages de retraite calculés sur la base de la
# durée d'assurance exigée pour bénéficier d'une pension de retraite […] à taux
# plein lorsque le maître est admis au bénéfice des avantages de retraite à la
# suite d'un attentat ou d'une lutte dans l'exercice de ses fonctions » ou d'un
# acte de dévouement, à 60 % d'invalidité au moins (article 4-1, puis
# R. 914-134, dernier alinéa). Le relèvement ne change aucun montant du modèle :
# « en aucun cas » les prestations ne passent le traitement (R. 914-136), et
# sous lui, l'avantage porté à la moitié du traitement et la rente, 60 % au
# moins du traitement ou de l'indice 681, dépassent ce que la durée complète
# ajoute : la base du régime général, au plus la moitié du plafond de la
# sécurité sociale. Le modèle ne sert donc pas de relèvement, et ce test garde
# le constat sur une carrière exigeante.


@pytest.mark.photo
def test_l_attentat_ne_releve_rien_que_la_rente_ne_comble_deja(s):
    # Née en janvier 1955, maîtresse à huit fois le salaire de référence de 40
    # à 50 ans, puis à 1,3 fois jusqu'à sa radiation à 60 ans, en février
    # 2015, pour une invalidité de service de 60 % : présumée inapte (lettre
    # du 29 avril 2013), elle a le taux plein à 62 ans ; ses 80 trimestres et
    # 8 à échoir, sur 166, laissent sa base à 8 354,34 € × 88 / 80 ; sur la
    # durée complète, 8 354,34 € × 166 / 80 = 17 335,26 €, et l'avantage d'une
    # durée complète, avec 76 982,14 points de l'Agirc × 0,4352 € =
    # 33 502,63 € et 3 912,53 de l'Arrco × 1,2513 € = 4 895,75 €, 55 733,64 €,
    # au-delà du traitement, 55 398,95 €, que rien ne passe. L'avantage et la rente
    # ramenée sous le traitement font déjà ce traitement : rien à relever.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1955, sexe="F",
        metiers=[Metier(MAITRE, 40.0, 8.0), Metier(MAITRE, 50.0, 1.3)],
        age_liquidation=60.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False,
                    "radiation": {"age": 60.0, "imputable": True, "taux": 60}})
    resultat = s.scenario_actuel.calculer(carriere)
    avantage, rente = _avantage(resultat), _rente(resultat)
    acquise, trimestres, echoir, sur, _ = _regime_general(avantage)
    assert (trimestres, echoir, sur) == (80, 8, 166)
    complementaires = sum(float(m) for m in re.findall(
        r"(?:agirc|arrco) ([0-9.]+) €", avantage.detail))
    complete = complementaires + acquise * sur / trimestres
    assert complete == pytest.approx(55733.64, abs=0.05)
    assert _annuel(avantage) + _annuel(rente) == pytest.approx(55398.95, abs=0.05)
    assert _annuel(avantage) + _annuel(rente) >= min(complete, 55398.95) - 0.05


# « En outre, si le maître est dans l'obligation d'avoir recours d'une manière
# constante à l'assistance d'une tierce personne pour accomplir les actes
# ordinaires de la vie, il a droit à une majoration spéciale dont le montant
# est égal au traitement brut mentionné » à l'article L. 30, puis L. 30 bis,
# du code des pensions civiles ; « exception est faite pour la majoration
# spéciale […] qui est perçue en toutes circonstances indépendamment de ce
# plafond » (décret n° 78-252, article 4-4, puis R. 914-136 du code de
# l'éducation), depuis les faits générateurs du 1er septembre 2005. Aucun taux
# d'invalidité ne la conditionne (Conseil d'État, 6 décembre 2006, n° 258659,
# sur L. 30), et l'invalidité peut ne pas être imputable au service. Son
# montant : la valeur de l'indice majoré 227 au 1er janvier 2004, revalorisée
# comme les pensions (L. 30 bis) ; L. 30 le disait « traitement brut afférent
# à l'indice brut 100 », que la Caisse des dépôts publiait 0,44 % plus haut
# (1 071,20 € par mois en 2008, 1 100,38 € en 2011), écart déclaré. Le modèle
# la sert, pour cette étape, pendant l'avantage temporaire.

TIERCE_PERSONNE = "retrep_majoration_tierce_personne"


def _majoration(resultat):
    servies = [p for p in resultat.prestations_temporaires if p.code == TIERCE_PERSONNE]
    return servies[0] if servies else None


def _aidee(s, naissance: int, age: float, imputable: bool = False, aidee: bool = True):
    radiation = {"age": age, "imputable": imputable, "taux": 70}
    if aidee:
        radiation["tierce_personne"] = True
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=[Metier(MAITRE, 32.0, 1.0)],
        age_liquidation=age, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False, "radiation": radiation})


#: L'indice majoré 227 au 1er janvier 2004, 227 × 52,7558 = 11 975,57 € par an,
#: revalorisé de 2 % en 2005, 1,8 % en 2006 et en 2007, 1,1 % en janvier 2008,
#: 0,8 % en septembre 2008 et 1 % en avril 2009 : 13 029,41 € en janvier 2010.
MAJORATION_DE_2010 = 13029.41


def test_la_majoration_pour_tierce_personne_s_ajoute_a_l_avantage(s):
    # Née en janvier 1960, maîtresse depuis 32 ans, radiée à 50 ans en février
    # 2010, invalide à 70 % hors service, aidée d'une tierce personne : son avantage, porté à la
    # moitié du traitement, 17 189,94 €, reçoit 13 029,41 € par an, du début à
    # la fin de l'avantage.
    resultat = s.scenario_actuel.calculer(_aidee(s, 1960, 50.0))
    avantage, majoration = _avantage(resultat), _majoration(resultat)
    assert majoration is not None, resultat.prestations_temporaires
    assert (majoration.debut, majoration.fin) == (avantage.debut, avantage.fin)
    assert _annuel(avantage) == pytest.approx(34379.88 / 2, abs=0.05)
    assert _annuel(majoration) == pytest.approx(MAJORATION_DE_2010, abs=0.05)


def test_la_majoration_passe_le_plafond_du_traitement(s):
    # La même, invalide de service : l'avantage et la rente atteignent son
    # traitement, 34 379,88 € ; la majoration s'y ajoute entière.
    resultat = s.scenario_actuel.calculer(_aidee(s, 1960, 50.0, imputable=True))
    assert _annuel(_avantage(resultat)) + _annuel(_rente(resultat)) == pytest.approx(
        34379.88, abs=0.05)
    assert _annuel(_majoration(resultat)) == pytest.approx(MAJORATION_DE_2010, abs=0.05)


def test_sans_tierce_personne_aucune_majoration(s):
    assert _majoration(s.scenario_actuel.calculer(_aidee(s, 1960, 50.0, aidee=False))) is None


def test_avant_septembre_2005_aucune_majoration(s):
    assert _majoration(s.scenario_actuel.calculer(_aidee(s, 1950, 55.5))) is None
    assert _majoration(s.scenario_actuel.calculer(_aidee(s, 1950, 55.75))) is not None


# R. 914-124 (décret n° 2006-933, article 5, depuis le 29 juillet 2006) :
# l'avantage se liquide sur la durée et les droits des services, « b) Des
# majorations de durée d'assurance prévues aux articles L. 351-4 [...] » et
# « c) Des majorations pour enfants prévues par les régimes de retraite
# complémentaire ». La mère de trois enfants nés en 1975, 1977 et 1980,
# maîtresse depuis 28 ans, partie à 60 ans en février 2009 : l'Arrco majore
# de 5 % les points acquis depuis 1999 de qui a élevé trois enfants (accord du
# 25 avril 1996, article 11) ; ceux d'avant, au taux du règlement de chaque
# caisse, que le régime unique garde (10 % dans la fiche
# majoration_enfants_agirc_arrco, une hypothèse) ; en 2009, aucun n'est plus à
# charge. L'Arrco porte donc entre 5 et 10 % de plus ; l'Agirc, 8 % : 80 % des
# 10 % de l'article 6 bis de l'annexe I à la convention du 14 mars 1947 (accord
# du 9 février 1994, article 2, « 80 % à compter du 1er janvier 1997 »).

ENFANTS_DE_1975 = ["1975-03", "1977-06", "1980-09"]


def _termes(avantage):
    return {nom: float(montant) for nom, montant
            in re.findall(r"(\w+) (\d+\.\d\d) €", avantage.detail)}


def test_depuis_2006_les_majorations_pour_enfants_des_complementaires(s):
    sans = _avantage(s.scenario_actuel.calculer(_mere(s, 1949, 28.0, 60.0, [])))
    avec = _avantage(s.scenario_actuel.calculer(_mere(s, 1949, 28.0, 60.0, ENFANTS_DE_1975)))
    t_sans, t_avec = _termes(sans), _termes(avec)
    assert t_avec["agirc"] == pytest.approx(1.08 * t_sans["agirc"], abs=0.01)
    assert 1.05 * t_sans["arrco"] < t_avec["arrco"] < 1.10 * t_sans["arrco"]
    # Celle du régime général (L. 351-12) y entre aussi (lot du 4 décembre,
    # Q75) : sa base gagne les trimestres de L. 351-4, 24 de plus sur ses 128
    # (152 pour 161 requis au lieu de 128), puis 10 % pour trois enfants.
    assert t_avec["regime_general"] == pytest.approx(
        t_sans["regime_general"] * 152 / 128 * 1.10, abs=0.02)
    # La base de l'avantage est la somme de ses termes : la majoration y entre.
    assert avec.paliers[0].base == pytest.approx(
        t_avec["arrco"] + t_avec["agirc"] + t_avec["regime_general"], abs=0.02)


def test_avant_2006_les_droits_des_seuls_services(s):
    # Décret n° 80-7, article 8 : « les seuls droits acquis au titre de ces
    # services », sans les majorations pour enfants, que le décret
    # n° 2006-933 ajoute. La mère de 1935, maîtresse depuis 28 ans, partie à
    # 60 ans en 1995.
    enfants = ["1960-03", "1962-06", "1965-09"]
    sans = _avantage(s.scenario_actuel.calculer(_mere(s, 1935, 28.0, 60.0, [])))
    avec = _avantage(s.scenario_actuel.calculer(_mere(s, 1935, 28.0, 60.0, enfants)))
    for regime in ("arrco", "agirc"):
        assert _termes(avec)[regime] == pytest.approx(_termes(sans)[regime], abs=0.01)


def _majoration_du_regime_general(avantage):
    trouve = re.search(r"regime_general (\d+\.\d\d) € \(dont (\d+\.\d\d) € de "
                       r"majoration de 10 % pour trois enfants", avantage.detail)
    assert trouve, avantage.detail
    return float(trouve[1]), float(trouve[2])


@pytest.mark.parametrize("naissance, enfants", [
    (1935, ["1960-03", "1962-06", "1965-09"]), (1949, ENFANTS_DE_1975)])
def test_la_majoration_de_10_pour_cent_du_regime_general_dans_la_base(s, naissance, enfants):
    # L'avantage de base est « liquidé selon les règles suivies par le régime
    # général » (décret n° 80-7, article 5, puis R. 914-124) : la pension du
    # régime général qu'il remplace comprend la majoration de 10 % du parent
    # de trois enfants (L. 351-12). Lecture retenue, déclarée (lot du
    # 4 décembre, Q75), en 1995 comme en 2009 : le « toutefois » ne borne que
    # la durée. Sans enfant, pas de majoration.
    avantage = _avantage(s.scenario_actuel.calculer(_mere(s, naissance, 28.0, 60.0, enfants)))
    total, majoration = _majoration_du_regime_general(avantage)
    assert majoration == pytest.approx(total / 11, abs=0.02)
    # Elle est servie : la base de l'avantage est la somme de ses termes.
    termes = _termes(avantage)
    assert avantage.paliers[0].base == pytest.approx(
        termes["arrco"] + termes["agirc"] + total, abs=0.02)
    sans = _avantage(s.scenario_actuel.calculer(_mere(s, naissance, 28.0, 60.0, [])))
    assert "majoration de 10 %" not in sans.detail


def test_la_majoration_pour_enfant_a_charge_servie_jusqu_a_ses_dix_huit_ans(s):
    # R. 914-124, c) : « les majorations pour enfants prévues par les régimes
    # de retraite complémentaire », celle de l'enfant à charge comprise :
    # l'Arrco majore de 5 % par enfant à charge, jusqu'à ses 18 ans (accord du
    # 25 avril 1996 ; fiche majoration_enfants_a_charge_agirc_arrco). La mère
    # née en 1949, partie à 60 ans en février 2009, d'un enfant né en juin
    # 1992 : 5 % de ses points de l'Arrco (cas B, 5 230,90) de février 2009 à
    # juin 2010, minorés de 4,5 % et menés comme le point (1,1648 €, puis
    # 1,1799 € en avril 2009 et 1,1884 € en avril 2010) ; rien de l'Agirc, qui
    # ne la sert qu'aux allocations d'effet du 1er janvier 2012 (accord du
    # 18 mars 2011, article 8). Elle « est supprimée à compter du 1er jour du
    # mois [...] qui suit le 18ème anniversaire » (circulaire 2020-02-DRJ,
    # I.2.2) : rien de juillet 2010 à avril 2013.
    # Le témoin : la même mère d'un enfant né en 1985, majeur au départ, qui a
    # les mêmes trimestres de L. 351-4.
    sans = _avantage(s.scenario_actuel.calculer(_mere(s, 1949, 28.0, 60.0, ["1985-06"])))
    avec = _avantage(s.scenario_actuel.calculer(_mere(s, 1949, 28.0, 60.0, ["1992-06"])))
    part = 0.05 * 5230.90 * 1.1648 * 0.955
    mois = [(DateMois(2009, 2), 1.0), (DateMois(2009, 4), 1.1799 / 1.1648),
            (DateMois(2010, 4), 1.1884 / 1.1648), (DateMois(2010, 6), 1.1884 / 1.1648),
            (DateMois(2010, 7), 0.0), (DateMois(2013, 4), 0.0)]

    def annuel(avantage, quand):
        palier = next(p for p in avantage.paliers if p.du.rang <= quand.rang <= p.au.rang)
        return palier.mensualite * 12

    for quand, point in mois:
        assert annuel(avec, quand) == pytest.approx(annuel(sans, quand) + part * point,
                                                    abs=0.05), quand
    assert DateMois(2010, 7) in [p.du for p in avec.paliers]
    # Dix-sept mois servis avec elle : 2 × 290,94 + 12 × 294,71 + 3 × 296,83,
    # par an, en douzièmes.
    ajout = (2 * part + 12 * part * 1.1799 / 1.1648 + 3 * part * 1.1884 / 1.1648) / 12
    assert avec.total - sans.total == pytest.approx(ajout, abs=0.05)
    assert "enfants à charge" in avec.detail


def test_la_rente_comble_ce_que_l_enfant_a_charge_cesse_d_apporter(s):
    # Née en janvier 1960, maîtresse depuis ses 30 ans, radiée à 55 ans en
    # février 2015 pour une invalidité de service de 70 %, mère d'un enfant né
    # en juin 2000 : la rente, ramenée sous le traitement (R. 914-134), en
    # comble l'avantage du départ, servi jusqu'à ses 62 ans, en février 2022
    # (présumée inapte). En juillet 2018, l'enfant n'est plus à charge :
    # l'avantage perd la majoration de 5 % que l'Arrco et, depuis 2012,
    # l'Agirc lui servaient (accord du 18 mars 2011, articles 7 et 8), et
    # passerait sous la moitié du traitement, où le plancher de l'invalide à
    # 60 % le retient (R. 914-136) ; la rente regagne ce que l'avantage perd,
    # jusqu'à cette moitié.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier(MAITRE, 30.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        nombre_enfants=1, naissances_enfants=["2000-06"],
        invalidite={"pension": None, "inaptitude": False,
                    "radiation": {"age": 55.0, "imputable": True, "taux": 70}})
    resultat = s.scenario_actuel.calculer(carriere)
    avantage, rente = _avantage(resultat), _rente(resultat)
    termes = _termes(avantage)
    part = (termes["arrco"] + termes["agirc"]) * 0.05 / 1.05 * avantage.paliers[0].taux
    traitement = float(re.search(r"traitement de (\d+\.\d\d) €", rente.detail)[1])
    assert rente.paliers[0].mensualite * 12 == pytest.approx(
        traitement - _annuel(avantage), abs=0.05)
    assert [p.du for p in rente.paliers] == [DateMois(2015, 2), DateMois(2018, 7)]
    assert _annuel(avantage) > traitement / 2 > _annuel(avantage) - part
    plancher = traitement / 2
    assert rente.paliers[1].mensualite * 12 == pytest.approx(traitement - plancher, abs=0.05)


# LE RÉGIME ADDITIONNEL PART AVEC L'AVANTAGE. Sa liquidation « prend effet à
# la date à laquelle [le maître] est admis au bénéfice : 1° D'une pension de
# vieillesse du régime général […] ; 3° Ou d'un avantage temporaire de
# retraite servi par l'Etat », et « ne peut être liquidée qu'une seule fois »
# (décret n° 2005-1233, article 6, puis R. 914-139), au maître qui justifie
# de l'ancienneté de quinze ans de la loi n° 2005-5, article 3 (R. 914-138) ;
# celui qui ne la justifie pas reçoit un capital « à la date à laquelle [il
# est] admis au bénéfice d'une pension de vieillesse du régime général ».

ADDITIONNEL = "enseignants_prive_additionnel"


def test_le_regime_additionnel_part_avec_l_avantage(s):
    # Cas B : maîtresse depuis 28 ans, partie à 60 ans en février 2009,
    # l'avantage court jusqu'en mai 2013.
    carriere = _maitresse(s, 1949, 28.0, 60.0)
    assert _depart_de(s, carriere, ADDITIONNEL) == (DateMois(2009, 2), "depart")
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2013, 5), MOTIF)


def test_l_institutrice_a_55_ans_a_l_additionnel_avec_l_avantage(s):
    # Née en janvier 1952, sur l'échelle des instituteurs depuis 25 ans,
    # partie à 55 ans en février 2007. R. 914-138, 2° n'exige d'elle aucun
    # âge : l'ouverture à 62 ans de la fiche ne la retient pas, l'additionnel
    # part avec l'avantage, dix ans et demi avant le régime général.
    carriere = _institutrice(s, 1952, 25.0, 55.0)
    assert _depart_de(s, carriere, ADDITIONNEL) == (DateMois(2007, 2), "depart")
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2017, 8), MOTIF)


def test_sans_quinze_ans_de_services_l_additionnel_attend_le_regime_general(s):
    # L'incapable de dix ans de services a l'avantage sans durée
    # (R. 914-121, 2°), pas l'ancienneté de R. 914-138 : son capital vient
    # avec la pension du régime général, à la fin de l'avantage.
    radiee = {"pension": None, "inaptitude": False,
              "radiation": {"age": 55.0, "imputable": False, "taux": 70}}
    carriere = Carriere.depuis_parcours(
        annee_naissance=1953, sexe="F", metiers=[Metier(MAITRE, 45.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite=radiee)
    general = _depart_de(s, carriere, "regime_general")
    assert general[0] != DateMois(2008, 2)
    assert _depart_de(s, carriere, ADDITIONNEL) == general


# DE QUINZE À DIX-SEPT ANS. Depuis le 1er juillet 2011, « l'ouverture des droits
# des bénéficiaires est subordonnée à la condition : qu'ils justifient de
# dix-sept années de services » (loi n° 2005-5, article 3, II,
# LEGIARTI000023096745, que la loi n° 2010-1330, article 38, XI, a récrit). Cette
# durée « évolu[e] dans les conditions fixées par le décret prévu au II de
# l'article 35 » (article 38, XIX, JORFARTI000023022519) : le décret
# n° 2011-2103, dont l'article 6 (LEGIARTI000025100424) la fixe selon l'« année
# au cours de laquelle est atteinte la durée de services de quinze ans » — avant
# le 1er juillet 2011, 15 ans ; du 1er juillet au 31 décembre 2011, 15 ans et 4
# mois ; 2012, 15 ans et 9 mois ; 2013, 16 ans et 2 mois ; 2014, 16 ans et
# 7 mois ; à compter de 2015, 17 ans.

@pytest.mark.parametrize("entree, avant, requis", [
    (36 + 6 / 12, 14 + 11 / 12, 15.0),             # juillet 1996 : quinze ans fin juin 2011
    (36 + 7 / 12, 15 + 3 / 12, 15 + 4 / 12),       # août 1996 : fin juillet 2011
    (38.0, 15 + 8 / 12, 15 + 9 / 12),              # janvier 1998 : fin décembre 2012
    (39.0, 16 + 1 / 12, 16 + 2 / 12),              # janvier 1999 : fin décembre 2013
    (40.0, 16 + 6 / 12, 16 + 7 / 12),              # janvier 2000 : fin décembre 2014
    (41.0, 16 + 11 / 12, 17.0),                    # janvier 2001 : fin décembre 2015
], ids=["2011-juin", "2011-juillet", "2012", "2013", "2014", "2015"])
def test_l_anciennete_de_l_additionnel_suit_l_annee_des_quinze_ans(s, entree, avant, requis):
    """Née en janvier 1960, salariée du privé, maîtresse à `entree`, salariée de
    nouveau, à la retraite à 67 ans : au dernier mois du palier, la fraction de ses
    pensions ; un mois plus tôt, le capital de ses cotisations (R. 914-139)."""
    prive = "salarie_prive_non_cadre"
    servies = {}
    for duree in (avant, requis):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1960, sexe="F",
            metiers=[Metier(prive, 25.0, 1.0), Metier(MAITRE, entree, 1.0),
                     Metier(prive, entree + duree, 1.0)],
            age_liquidation=67.0, macro=s.macro, mois_naissance=1, jour_naissance=15)
        detail = _additionnel(s.scenario_actuel.calculer(carriere)).detail
        servies[duree] = "R. 914-140" in detail
    assert servies == {avant: False, requis: True}


@pytest.mark.parametrize("naissance, entree, depart, malade", [
    # De janvier 2005 à janvier 2022 : dix-sept ans, l'ancienneté exigée, malade en 2010.
    (1960, 45.0, 62.0, (2010,)),
    # De janvier 1990 à janvier 2030 : quarante ans et un mois, dont vingt-quatre ans et cinq
    # mois depuis le 1er septembre 2005, malade de 1996 à 1998.
    (1963, 27.0, 67.0, (1996, 1997, 1998)),
], ids=["l-anciennete", "la-fraction"])
def test_les_services_de_l_additionnel_comptent_les_conges_du_maitre(
        s, naissance, entree, depart, malade):
    """L'ancienneté est celle « de services au titre des fonctions de maîtres » (R. 914-138),
    et la fraction pèse 8 % et 2 % par « la durée des services effectués après le 31 août
    2005 » et avant (R. 914-140) : le maître malade reste en activité, comme le titulaire du
    public (L. 914-1), et ces durées sont celles de qui n'a pas été malade."""
    def fraction(**options):
        carriere = Carriere.depuis_parcours(
            annee_naissance=naissance, sexe="F", metiers=[Metier(MAITRE, entree, 1.0)],
            age_liquidation=depart, macro=s.macro, mois_naissance=1, jour_naissance=15,
            **options)
        detail = _additionnel(s.scenario_actuel.calculer(carriere)).detail
        lue = re.match(r"([0-9.]+) % \(([0-9.]+) ans de services depuis", detail)
        return None if lue is None else tuple(map(float, lue.groups()))

    depuis_2005 = (naissance + depart + 1 / 12) - (2005 + 8 / 12)
    services = depart - entree + 1 / 12
    recents = min(services, depuis_2005)
    attendue = (8 * recents + 2 * (services - recents)) / services
    assert fraction() == (pytest.approx(attendue, abs=6e-4), pytest.approx(recents, abs=6e-3))
    assert fraction(interruptions=dict.fromkeys(malade, "maladie")) == fraction()


def test_en_2006_l_anciennete_de_l_additionnel_comptait_deja_les_conges(s):
    """« Quinze années de services au titre des fonctions de personnels enseignants »
    (décret n° 2005-1233, article 5, LEGIARTI000006436192), la formule que R. 914-138
    reprend, quand l'avantage suit encore le décret n° 80-7 : née en janvier 1943, maîtresse
    de quarante-huit à soixante-trois ans, malade en 2000, partie en février 2006, elle a la
    pension de 7 % des admis de 2006, et non le capital de ses cotisations."""
    for interruptions in ({}, {2000: "maladie"}):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1943, sexe="F", metiers=[Metier(MAITRE, 48.0, 1.0)],
            age_liquidation=63.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
            interruptions=interruptions)
        additionnel = _additionnel(s.scenario_actuel.calculer(carriere))
        assert additionnel.detail.startswith("7 % ") and additionnel.montant > 0


# LE CAPITAL DE QUI N'A PAS L'ANCIENNETÉ. « Les maîtres […] qui ne justifient pas de
# l'ancienneté de service en qualité de maître au sens de l'article R. 914-138
# perçoivent, à la date à laquelle ils sont admis au bénéfice d'une pension de
# vieillesse du régime général de la sécurité sociale […], un capital égal au montant
# des cotisations salariales qu'ils ont acquittées au titre de leur contribution au
# régime additionnel de retraite, revalorisées conformément à l'évolution de l'indice
# INSEE des prix à la consommation hors tabac » (R. 914-139, dernier alinéa,
# LEGIARTI000024113137). Le taux salarial est celui de l'arrêté du 28 juillet 2006,
# article 1er : 0,75 % depuis le 1er septembre 2005 (LEGIARTI000006253469) ; depuis le
# 1er mars 2013, 0,80 % jusqu'à la fin de l'année, puis 0,85 % en 2014, 0,90 % en 2015
# et 0,95 % en 2016 (LEGIARTI000027090163).

def test_sans_l_anciennete_un_capital_et_aucune_rente(s):
    # Née en janvier 1957, salariée du privé, maîtresse de janvier 2007 à
    # décembre 2016, salariée de nouveau, à la retraite à 67 ans en février
    # 2024 : dix ans de services, aucune pension additionnelle, et ses seules
    # cotisations de 2007 à 2016, aux prix de 2024.
    prive = "salarie_prive_non_cadre"
    carriere = Carriere.depuis_parcours(
        annee_naissance=1957, sexe="F",
        metiers=[Metier(prive, 25.0, 1.0), Metier(MAITRE, 50.0, 1.0),
                 Metier(prive, 60.0, 1.0)],
        age_liquidation=67.0, macro=s.macro, mois_naissance=1, jour_naissance=15)
    taux = dict.fromkeys(range(2007, 2013), 0.0075) | {
        2013: (2 * 0.0075 + 10 * 0.0080) / 12, 2014: 0.0085, 2015: 0.0090, 2016: 0.0095}
    salaires = {ligne.annee: ligne.revenu for ligne in carriere.lignes
                if ligne.affiliation == MAITRE}
    assert salaires.keys() == taux.keys()
    capital = 0.0
    for annee, salaire in salaires.items():
        prix = 1.0
        for suivante in range(annee + 1, 2025):
            prix *= 1.0 + s.macro.inflation(suivante)
        capital += salaire * taux[annee] * prix
    additionnel = _additionnel(s.scenario_actuel.calculer(carriere))
    assert additionnel.montant == 0.0
    assert additionnel.capital == pytest.approx(capital, rel=1e-6)
    assert f"{capital:.2f} €" in additionnel.detail


# L'ÂGE DU RÉGIME ADDITIONNEL. Sans l'avantage, la pension additionnelle demande que
# les maîtres « aient atteint l'âge prévu à l'article 3 de la loi n° 2005-5 […] et
# aient été admis à la retraite » (R. 914-138, 1°) : soixante ans, puis l'âge légal
# (loi n° 2010-1330, article 38, XI ; « l'âge mentionné à l'article L. 161-17-2 »,
# LEGIARTI000047452995). Celui que le régime général sert plus tôt l'attend ; le
# capital de qui n'a pas l'ancienneté vient « à la date à laquelle ils sont admis au
# bénéfice d'une pension de vieillesse du régime général » (R. 914-139).

def _longue_carriere(s, entree: float):
    # Née le 15 janvier 1958, au travail dès 18 ans, maîtresse à `entree` :
    # 169 trimestres à 60 ans, la carrière longue l'ouvre en février 2018 ; son
    # âge légal, 62 ans, en février 2020.
    return Carriere.depuis_parcours(
        annee_naissance=1958, sexe="F",
        metiers=[Metier("salarie_prive_non_cadre", 18.0, 1.0), Metier(MAITRE, entree, 1.0)],
        age_liquidation=60.0, macro=s.macro, mois_naissance=1, jour_naissance=15)


def test_l_additionnel_attend_l_age_legal_de_la_carriere_longue(s):
    carriere = _longue_carriere(s, 25.0)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2018, 2), "depart")
    assert _depart_de(s, carriere, ADDITIONNEL) == (DateMois(2020, 2), "ouverture")
    resultat = s.scenario_actuel.calculer(carriere)
    assert "R. 914-140" in _additionnel(resultat).detail


def test_le_capital_de_la_carriere_longue_vient_avec_le_regime_general(s):
    # Dix ans de services : un seul départ, pour tous les régimes.
    carriere = _longue_carriere(s, 50.0)
    assert _departs(s, carriere) == [(DateMois(2018, 2), set(), "depart")]
    assert _additionnel(s.scenario_actuel.calculer(carriere)).capital > 0.0


# LE MONTANT DU RÉGIME ADDITIONNEL. « Le montant de celle-ci est égal à une
# fraction des sommes perçues au titre des pensions de vieillesse du régime
# général […] ainsi que des régimes de retraite complémentaire obligatoires ou
# des avantages temporaires de retraite servis par l'Etat » (décret
# n° 2005-1233, article 7, puis R. 914-140) : 5 % pour les maîtres admis
# jusqu'au 31 décembre 2005, 7 % jusqu'au 31 août 2010, 8 % jusqu'au
# 20 février 2013 ; ensuite « 8 % pondéré » de la part des services
# effectués depuis le 1er septembre 2005 et « 2 % pondéré » de celle d'avant,
# sauf, à 8 %, pour qui remplissait avant le 21 février 2013 les conditions
# d'ouverture des droits (article 7 dans la rédaction du décret n° 2013-145,
# puis décret n° 2025-246, article 4, II). Le maître admis à l'avantage
# temporaire reçoit « la fraction […] du montant des avantages temporaires
# de retraite servis par l'Etat » ; celui qui part directement au régime
# général, la fraction de ses pensions « proratisées à raison des périodes
# de services » (arrêté du 28 juillet 2006, article 2).


def _additionnel(resultat):
    for pension in resultat.pensions_par_regime:
        if pension.regime == ADDITIONNEL:
            return pension
    raise AssertionError("le régime additionnel n'est pas servi")


def test_cas_b_l_additionnel_vaut_7_pour_cent_de_l_avantage(s):
    # Admise à l'avantage en février 2009 : 7 % de l'avantage servi, le
    # brut du cas B minoré de 4,5 % (17 499 €), soit 1 225 € par an, au
    # lieu des 188 € que les points de ses trois ans et demi de cotisations
    # donnaient.
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1949, 28.0, 60.0))
    brut = 28054.06 * 0.5 * 128 / 161 + 5230.90 * 1.1648 + 2611.20 * 0.4132
    assert _additionnel(resultat).montant == pytest.approx(0.07 * brut * 0.955, rel=1e-4)


def test_sans_avantage_7_pour_cent_des_pensions_de_la_carriere_de_maitre(s):
    # Née en janvier 1950, maîtresse dès 19 ans : 164 trimestres à 60 ans,
    # le taux plein, aucun avantage ; admise à la retraite en février 2010,
    # 7 % de ses pensions du régime général, de l'Arrco et de l'Agirc, toutes
    # dues à ses services de maître.
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1950, 19.0, 60.0))
    assert not [
        p for p in resultat.prestations_temporaires if p.code == "retrep_avantage_temporaire"]
    autres = sum(p.montant for p in resultat.pensions_par_regime
                 if p.regime in ("regime_general", "arrco", "agirc"))
    assert _additionnel(resultat).montant == pytest.approx(0.07 * autres, rel=1e-6)


# LA PART DES SERVICES DE MAÎTRE. Sans avantage, les pensions sont « proratisées à
# raison des périodes de services qui auraient été retenues, à la date de liquidation
# de cette pension, s'ils avaient été admis au bénéfice de l'avantage temporaire de
# retraite » (arrêté du 28 juillet 2006, article 2, LEGIARTI000006253470) : celles de
# R. 914-124, a), que R. 914-122 énumère, service national compris, sur la durée au
# régime général et aux assurances sociales agricoles, dont l'avantage prend « la durée
# d'assurance ». Une pension de l'État n'entre ni dans les pensions ni dans la durée.

COMPLEMENTAIRES = ("arrco", "agirc", "agirc_arrco", "ircantec")


@pytest.mark.parametrize("naissance, metiers, options, services, durees", [
    # Fonctionnaire vingt ans, maîtresse depuis septembre 2005 : le régime général
    # ne connaît que ses années de maîtresse.
    (1963, [("fonctionnaire_etat", 22.0), (MAITRE, 42 + 8 / 12)], {}, 1, 1),
    # Appelé en 2007, malade en 2009 : l'avantage compte les deux années.
    (1980, [(MAITRE, 25 + 8 / 12)],
     {"sexe": "H", "interruptions": {2007: "service_militaire", 2009: "maladie"}}, 1, 1),
    # Contractuelle du public de 2006 à 2015, maîtresse de 2016 à janvier 2047 :
    # 31 ans sur 41.
    (1980, [("contractuel_public", 26.0), (MAITRE, 36.0)], {}, 31, 41),
    # Maîtresse depuis janvier 2006, l'assurance vieillesse des parents au foyer lui
    # valide trois années sans service sur 41.
    (1980, [(MAITRE, 26.0)],
     {"interruptions": dict.fromkeys((2010, 2011, 2012), "education_enfant")}, 38, 41),
], ids=["ancien-fonctionnaire", "service-national-et-maladie", "contractuelle-du-public",
        "education-d-un-enfant"])
def test_les_pensions_se_proratisent_comme_l_avantage_l_aurait_fait(
        s, naissance, metiers, options, services, durees):
    """Tous les services de maître après le 31 août 2005 : 8 %. Retraite à 67 ans, au
    taux plein, sans avantage."""
    carriere = Carriere.depuis_parcours(**{
        "annee_naissance": naissance, "sexe": "F",
        "metiers": [Metier(statut, entree, 1.0) for statut, entree in metiers],
        "age_liquidation": 67.0, "macro": s.macro, "mois_naissance": 1, "jour_naissance": 15,
        **options})
    resultat = s.scenario_actuel.calculer(carriere)
    assert not _servis(resultat)
    pensions = sum(p.montant for p in resultat.pensions_par_regime
                   if p.regime in ("regime_general", *COMPLEMENTAIRES))
    assert _additionnel(resultat).montant == pytest.approx(
        0.08 * pensions * services / durees, rel=1e-3)


def test_cas_d_depuis_2013_la_fraction_ponderee_par_les_services(s):
    # Cas D : maîtresse de janvier 1990 (l'année de ses 27 ans, que la
    # carrière compte entière) à octobre 2025, admise en novembre 2025 sans
    # avantage. Services avant le 1er septembre 2005 : 15 ans et 8 mois ;
    # depuis : 20 ans et 2 mois ; en tout 35 ans et 10 mois. Fraction :
    # (8 % × 20,1667 + 2 % × 15,6667) / 35,8333 = 5,377 %.
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1963, 27.0, 62.75))
    fraction = (0.08 * (20 + 2 / 12) + 0.02 * (15 + 8 / 12)) / (35 + 10 / 12)
    autres = sum(p.montant for p in resultat.pensions_par_regime
                 if p.regime in ("regime_general", "arrco", "agirc", "agirc_arrco"))
    assert _additionnel(resultat).montant == pytest.approx(fraction * autres, rel=1e-6)


def test_seize_ans_de_services_en_2014_ne_gardent_pas_les_8_pour_cent(s):
    # Née en janvier 1951, maîtresse depuis janvier 1998 : quinze ans de
    # services fin décembre 2012, année qui en demande quinze et neuf mois
    # (décret n° 2011-2103, article 6), qu'elle n'a que fin septembre 2013,
    # après le 21 février 2013. À la retraite à 65 ans, en février 2016, sa
    # fraction est pondérée : 8 % des 10 ans et 5 mois servis depuis le
    # 1er septembre 2005, 2 % des 7 ans et 8 mois d'avant.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1951, sexe="F",
        metiers=[Metier("salarie_prive_non_cadre", 20.0, 1.0), Metier(MAITRE, 47.0, 1.0)],
        age_liquidation=65.0, macro=s.macro, mois_naissance=1, jour_naissance=15)
    resultat = s.scenario_actuel.calculer(carriere)
    recents, anciens = 10 + 5 / 12, 7 + 8 / 12
    fraction = (0.08 * recents + 0.02 * anciens) / (recents + anciens)
    assert _additionnel(resultat).detail.startswith(f"{100 * fraction:.3f} % ")


def test_qui_remplissait_les_conditions_avant_le_21_fevrier_2013_garde_8_pour_cent(s):
    # Née en janvier 1952, maîtresse dès 28 ans : quinze ans de services en
    # 1995, l'âge légal de sa génération, 60 ans et 9 mois, en octobre 2012.
    # Admise à l'avantage en mai 2013, après le décret n° 2013-145, elle
    # garde 8 % de l'avantage servi.
    resultat = s.scenario_actuel.calculer(_maitresse(s, 1952, 28.0, 61.25))
    avantage = _avantage(resultat)
    assert avantage.debut == DateMois(2013, 5)
    assert _additionnel(resultat).montant == pytest.approx(
        0.08 * avantage.paliers[0].mensualite * 12, rel=1e-6)


# « Lorsqu'un assuré est titulaire d'un avantage temporaire versé pour cause
# d'invalidité, il y a lieu de considérer les conditions d'inaptitude
# remplies de plein droit sans nouvel examen médical » (lettre ministérielle
# du 29 avril 2013, diffusion n° 2013-5 ; circulaire Cnav n° 2025-9, point
# 3.2). Lecture retenue (lot du 4 décembre, Q23), déclarée : une présomption,
# pour la pension du régime général qui prend effet après la lettre, du maître
# dont le contrat est résilié pour invalidité depuis le 1er septembre 2005
# (R. 914-133). Inapte, il a le taux plein à l'âge légal (L. 351-8, 2°), et
# son avantage cesse à cet âge, « aussi longtemps » qu'il n'a pas ce taux.

def test_presumee_inapte_l_avantage_cesse_a_l_age_legal(s):
    # Née le 15 janvier 1960, radiée à 50 ans en février 2010 : l'âge légal
    # de sa génération, 62 ans (L. 161-17-2), en janvier 2022 ; le régime
    # général part en février 2022 au taux plein, 50 %, quand l'avantage
    # courait sans la lettre jusqu'à 67 ans, février 2027. Liquidé en 2010,
    # avant la lettre, l'avantage garde ses 68 trimestres à échoir.
    carriere = _radiee(s, 1960, 50.0)
    resultat = s.scenario_actuel.calculer(carriere)
    avantage = _avantage(resultat)
    assert (avantage.debut, avantage.fin) == (DateMois(2010, 2), DateMois(2022, 2))
    assert _regime_general(avantage)[1:3] == (100, 68)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2022, 2), MOTIF)
    assert resultat.taux_liquidation == pytest.approx(0.5)


def test_radiee_apres_la_lettre_les_trimestres_a_echoir_jusqu_a_l_age_legal(s):
    # Née le 15 janvier 1955, maîtresse depuis ses 25 ans, radiée à 59 ans en
    # février 2014 : 136 trimestres ; inapte présumée, elle a le taux plein à
    # 62 ans, en février 2017 : 36 mois, 12 trimestres à échoir (et non 32
    # jusqu'à 67 ans). 148 restent sous la durée de sa génération : la base
    # vaut 148/136 de celle des trimestres acquis.
    carriere = _radiee(s, 1955, 59.0)
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert (avantage.debut, avantage.fin) == (DateMois(2014, 2), DateMois(2017, 2))
    acquise, trimestres, echoir, sur, anticipee = _regime_general(avantage)
    assert (trimestres, echoir) == (136, 12)
    assert sur >= 148
    assert anticipee == pytest.approx(acquise * 148 / 136, abs=0.01)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2017, 2), MOTIF)


def test_l_age_legal_passe_avant_la_lettre_l_avantage_cesse_en_mai_2013(s):
    # Née le 15 janvier 1950, radiée à 56 ans en février 2006 : son âge
    # légal, 60 ans, tombe en 2010, avant la lettre ; présumée inapte pour
    # les pensions qui prennent effet après le 29 avril 2013, son avantage
    # cesse en mai 2013, et non à 65 ans, en février 2015.
    carriere = _radiee(s, 1950, 56.0)
    avantage = _avantage(s.scenario_actuel.calculer(carriere))
    assert (avantage.debut, avantage.fin) == (DateMois(2006, 2), DateMois(2013, 5))
    assert _regime_general(avantage)[1:3] == (124, 36)
    assert _depart_de(s, carriere, "regime_general") == (DateMois(2013, 5), MOTIF)


def test_radiee_avant_septembre_2005_rien_n_est_presume(s):
    # Née le 15 janvier 1950, radiée en août 2005 : son avantage n'est pas
    # celui de l'invalide de R. 914-133 ; il court jusqu'à 65 ans.
    avantage = _avantage(s.scenario_actuel.calculer(_radiee(s, 1950, 55.5)))
    assert avantage.fin == DateMois(2015, 2)


def test_l_incapacite_reconnue_en_2015_garde_son_age(s):
    # Relecture sur Fable 5.2. Institutrice née le 15 janvier 1955, d'une
    # incapacité permanente de 50 % depuis ses 54 ans, partie à 55 ans en
    # février 2010 sans radiation : la version de 2015 de l'inaptitude la
    # reconnaît (L. 351-8, 2°) ; le taux plein à 62 ans, février 2017.
    carriere = Carriere.depuis_parcours(
        annee_naissance=1955, sexe="F",
        metiers=[Metier("maitre_enseignement_prive_instituteur", 25.0, 1.0)],
        age_liquidation=55.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite={"pension": None, "inaptitude": False, "radiation": None,
                    "handicap": 54.0})
    assert _avantage(s.scenario_actuel.calculer(carriere)).fin == DateMois(2017, 2)


def test_le_maitre_devenu_fonctionnaire_n_est_pas_presume(s):
    # Relecture sur Fable 5.2. Née en janvier 1960, maîtresse de 25 à 49 ans
    # et demi, puis fonctionnaire de l'État, radiée des cadres à 50 ans : la
    # radiation clôt l'emploi du fonctionnaire, non le contrat du maître ;
    # sans avantage pour invalidité, rien n'est présumé, et son régime
    # général garde sa décote.
    invalidite = {"pension": None, "inaptitude": False,
                  "radiation": {"age": 50.0, "imputable": False, "taux": 70}}
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F",
        metiers=[Metier(MAITRE, 25.0, 1.0), Metier("fonctionnaire_etat", 49.5, 1.0)],
        age_liquidation=50.0, macro=s.macro, mois_naissance=1, jour_naissance=15,
        invalidite=invalidite)
    assert s.scenario_actuel.calculer(carriere).taux_liquidation < 0.5
