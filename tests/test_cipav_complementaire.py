"""La complémentaire de la Cipav, de 1979 à 2022 : la classe, son année de revenu, les débutants.

Ce que la caisse et l'administration ont publié, et que le modèle sert :

- LES BORNES DES CLASSES. Aucun Journal officiel ne les porte : les statuts les renvoient au
  conseil d'administration. Celles de 2009 sont à la Direction de la sécurité sociale (COR,
  séance du 8 avril 2009, document n° 11 bis, « Revenu de référence : N-2 ») et au guide 2009
  de la caisse ; celles de 2008 au guide 2008, recopié le 6 septembre 2018 par un affilié
  (https://www.free-work.com/fr/tech-it/forum/t/cipav-annees-anterieures) ; celles de 2010 au
  « Guide retraite de l'architecte » de l'ordre, annexe 2 ; celles de 2013 au Syndicat
  français des ostéopathes, qui cite la caisse ; celles de 2014 à la fiche G 91 de GERESO ;
  depuis 2015, aux guides annuels de la caisse, sans changement.
- L'ANNÉE DU REVENU. « L'adhérent est tenu de cotiser annuellement dans l'une des classes, en
  fonction de son revenu professionnel de l'avant-dernière année » (statuts de 2006, article
  3.4) ; « de la dernière année » depuis l'arrêté du 18 décembre 2015 ; de l'année même depuis
  2021.
- LES DÉBUTANTS. De 1979 à 2006, « quatre premiers trimestres d'exercice, avant 30 ans :
  dispenses », « Pas de points » (CNAVPL, document n° 11 de la même séance, annexe 3, qui
  décrit les statuts de 1979). En 2007 et en 2008, « Il n'existe pas de mesure particulière de
  début d'activité pour les cotisations du régime complémentaire » (les Cahiers de la
  profession, ordre des architectes, n° 31, 1er trimestre 2008, page 26). De 2009 à 2018,
  « une réduction de 100 % vous est attribuée » « en 1re année d'activité », à tout âge
  (guides 2009, 2015, 2017 et 2018 de la caisse), puis la première classe la deuxième année.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.chargement import charger_serie_annuelle
from retraite_notionnelle.donnees.regimes import ClassesCotisation
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

import facade
from facade import Carriere, Simulateur, releve

REGIME = "cipav_complementaire"
FRANCS = 6.55957


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(naissance: int, revenus: dict[int, float], **autres) -> Carriere:
    """Un libéral de la Cipav aux revenus donnés, parti l'année qui suit le dernier."""
    autres.setdefault("age_liquidation", max(revenus) + 1 - naissance)
    return Carriere.depuis_lignes(
        naissance, "H",
        [AnneeCarriere(annee=annee, affiliation="profession_liberale", revenu=revenu,
                       trimestres_valides=4)
         for annee, revenu in sorted(revenus.items())], **autres)


def _au_revenu_constant(annee: int, revenu: float) -> Carriere:
    """Cinq ans du même revenu, le dernier en ``annee``, à plus de trente ans : ni l'année
    de revenu ni le début d'activité n'y jouent."""
    return _carriere(annee - 60, {a: revenu for a in range(annee - 4, annee + 1)})


def _installe(simulateur, naissance: int, mois: int, installation: int, **metier) -> Carriere:
    """Un libéral de la Cipav né le 1er de ce mois, installé ce jour-là à un âge entier."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="profession_liberale",
                        age_debut=float(installation - naissance),
                        **{"niveau_salaire": 1.0, **metier})],
        age_liquidation=65.0, macro=simulateur.macro, mois_naissance=mois, jour_naissance=1)


def _points(simulateur, carriere: Carriere, annee: int) -> float:
    droits = releve.construire(simulateur.scenario_actuel, carriere).droits
    return sum(nombre for regime, exercice, nombre, *_ in droits.points
               if regime == REGIME and exercice == annee)


def _cotisation(simulateur, carriere: Carriere, annee: int) -> float:
    """La cotisation de l'exercice au régime, telle que le compte la porte."""
    constructeur = facade.ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres)
    return dict(constructeur.cotisation_annuelle(carriere, annee).par_regime).get(REGIME, 0.0)


def _pension(simulateur, carriere: Carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension, = (p for p in resultat.pensions_par_regime if p.regime == REGIME)
    return pension


# --- Les classes -----------------------------------------------------------------------------

@pytest.mark.parametrize("annee,bornes", [
    (2008, (39_810, 47_509, 55_757, 64_006, 80_063)),
    (2009, (40_605, 48_459, 56_870, 65_285, 81_665)),
    (2010, (40_605, 48_460, 56_870, 65_285, 81_665)),
    (2013, (41_050, 48_990, 57_500, 66_000, 82_560, 102_560, 122_560)),
    (2014, (26_420, 48_990, 57_500, 66_000, 82_560, 102_560, 122_560)),
    (2015, (26_580, 49_280, 57_850, 66_400, 83_060, 103_180, 123_300)),
    (2017, (26_580, 49_280, 57_850, 66_400, 83_060, 103_180, 123_300)),
    (2021, (26_580, 49_280, 57_850, 66_400, 83_060, 103_180, 123_300)),
])
def test_les_bornes_des_classes_sont_celles_que_la_caisse_publie(annee, bornes):
    grille = ClassesCotisation(RACINE_DONNEES).grille(REGIME, annee)
    assert [classe.revenu_maximum for classe in grille] == [*bornes, None]


@pytest.mark.parametrize("plafonds,points,cotisation", [
    (0.5, 4, 988), (1, 4, 988), (2, 28, 6_916)])
def test_les_cas_types_de_l_administration_en_2009(simulateur, plafonds, points, cotisation):
    """« Tableau comparatif des cotisations […] et droits acquis », à un demi, un et deux
    plafonds de 34 308 € (document n° 11 bis, page 2) : « 4,00 », « 4,00 » et « 28,00 » points,
    dix fois plus depuis la conversion de 2013, pour « 988 », « 988 » et « 6 916 » €. Le modèle
    mettait un plafond en classe 2, sur les bornes de 2019 ramenées."""
    carriere = _au_revenu_constant(2009, plafonds * 34_308.0)
    assert _points(simulateur, carriere, 2009) == pytest.approx(10 * points, abs=0.01)
    assert _cotisation(simulateur, carriere, 2009) == pytest.approx(cotisation, abs=0.5)


@pytest.mark.exterieure("Ordre des architectes, Les Cahiers de la profession n° 31, page 26")
def test_l_architecte_aux_70_000_euros_de_2006_cotise_en_classe_7_en_2008(simulateur):
    """L'exemple de l'ordre des architectes (les Cahiers de la profession, n° 31, page 26) :
    70 000 € en 2006 font 6 468 € de complémentaire en 2008, sept fois les 924 € de la classe
    1."""
    carriere = _carriere(1950, {2005: 70_000.0, 2006: 70_000.0, 2007: 20_000.0, 2008: 20_000.0})
    assert _cotisation(simulateur, carriere, 2008) == pytest.approx(6_468, abs=0.5)
    assert _points(simulateur, carriere, 2008) == pytest.approx(280, abs=0.01)


@pytest.mark.parametrize("annee", [1982, 1988, 1995, 2005])
@pytest.mark.parametrize("plafonds,points", [
    (1.0, 40), (1.4, 80), (1.65, 120), (1.9, 200), (2.3, 280), (3.0, 400)])
def test_un_revenu_qui_suit_le_plafond_garde_sa_classe_avant_2008(
        simulateur, annee, plafonds, points):
    """CONVENTION : les bornes de 2008, qui rangent les revenus de 2006, se ramènent aux
    exercices d'avant au plafond de l'année du revenu. En plafonds de 2006 (31 068 €), elles
    sont à 1,28, 1,53, 1,79, 2,06 et 2,58."""
    plafond = charger_serie_annuelle(
        RACINE_DONNEES / "reference" / "macro" / "plafond_securite_sociale.csv",
        colonne_valeur="pass_eur", nom="pass")
    carriere = _carriere(annee - 60, {a: plafonds * plafond(a)
                                      for a in range(annee - 4, annee + 1)})
    assert _points(simulateur, carriere, annee) == pytest.approx(points, abs=0.05)


@pytest.mark.parametrize("annee,francs", [
    # Décrets n° 79-372, 80-404, 81-831, 82-678 et 83-651, article 1er, aux fac-similés
    # (`data/reference/textes/apportes/`) ; les classes 5, 7 et 10 ne sont obligatoires qu'en
    # 1980, 1981 et 1982 (décret n° 79-262, article 2).
    (1979, (1_240, 2_480, 3_720)),
    (1980, (1_360, 2_720, 4_080, 6_800)),
    (1981, (1_548, 3_096, 4_644, 7_740, 10_836)),
    (1982, (1_764, 3_528, 5_292, 8_820, 12_348, 17_640)),
    (1983, (1_904, 3_808, 5_712, 9_520, 13_328, 19_040)),
    # Décret n° 89-313, article 1er : « classe 1 (classe de référence) : 2 540 F ».
    (1989, (2_540, 5_080, 7_620, 12_700, 17_780, 25_400)),
])
def test_les_classes_de_1979_a_1983_et_de_1989_sont_celles_de_leurs_decrets(annee, francs):
    grille = ClassesCotisation(RACINE_DONNEES).grille(REGIME, annee)
    assert [classe.cotisation for classe in grille] == pytest.approx(
        [montant / FRANCS for montant in francs], abs=0.01)


# --- L'année du revenu -----------------------------------------------------------------------

def test_la_classe_suit_le_revenu_de_l_avant_derniere_annee_jusqu_en_2015(simulateur):
    """« calculée sur les revenus nets professionnels non salariés de deux ans avant et n'est
    pas régularisée » (les Cahiers de la profession, n° 41, 2e trimestre 2011, page 21), puis
    sur ceux de la dernière année de 2016 à 2020, enfin sur ceux de l'année."""
    revenus = {annee: 20_000.0 for annee in range(2003, 2022)}
    revenus |= {2006: 50_000.0, 2012: 60_000.0, 2015: 125_000.0, 2021: 70_000.0}
    carriere = _carriere(1958, revenus)
    attendus = {
        2006: 40, 2007: 40, 2008: 120, 2009: 40,    # 50 000 € en 2006 : classe 3 en 2008
        2012: 40, 2013: 36, 2014: 180, 2015: 36,    # 60 000 € en 2012 : classe D en 2014
        2016: 468, 2017: 36,                        # 125 000 € en 2015 : classe H en 2016
        2020: 36, 2021: 252,                        # 70 000 € en 2021 : classe E en 2021
    }
    assert {annee: round(_points(simulateur, carriere, annee), 2)
            for annee in attendus} == attendus


def test_la_classe_lit_le_revenu_gagne_d_une_annee_incomplete(simulateur):
    """« En fonction de son revenu professionnel de l'avant-dernière année » (statuts, article
    3.4) : ce que l'adhérent a déclaré de cette année, qu'il l'ait exercée entière ou non.
    Installé le 1er juillet 2008, il gagne 30 000 € en six mois, puis 60 000 € par an : la
    classe 1 en 2010, la classe 5 en 2011. Le modèle doublait les six mois, et servait 200
    points dès 2010."""
    carriere = Carriere.depuis_lignes(
        1970, "H",
        [AnneeCarriere(annee=2008, affiliation="profession_liberale", revenu=30_000.0,
                       fraction_annee=0.5, trimestres_valides=2)]
        + [AnneeCarriere(annee=annee, affiliation="profession_liberale", revenu=60_000.0,
                         trimestres_valides=4) for annee in (2009, 2010, 2011)],
        age_liquidation=65.0)
    assert _points(simulateur, carriere, 2010) == pytest.approx(40, abs=0.01)
    assert _cotisation(simulateur, carriere, 2010) == pytest.approx(1_032, abs=0.5)
    assert _points(simulateur, carriere, 2011) == pytest.approx(200, abs=0.01)


# --- Les débutants ---------------------------------------------------------------------------

@pytest.mark.parametrize("naissance,mois,installation,attendus", [
    # De 1979 à 2006, avant trente ans : les quatre premiers trimestres civils.
    (1960, 1, 1985, {1985: 0, 1986: 40, 1987: 40}),
    # Installé le 1er octobre 1985 : du quatrième trimestre au troisième de 1986.
    (1960, 10, 1985, {1985: 0, 1986: 10, 1987: 40}),
    # Installé en décembre, affilié du 1er janvier qui suit.
    (1960, 12, 1985, {1986: 0, 1987: 40}),
    # À trente ans le jour où l'affiliation prend effet : rien de dispensé.
    (1955, 1, 1985, {1985: 40, 1986: 40}),
    # Installé avant que le régime existe : ses premiers trimestres « d'exercice » sont passés,
    # ou finissent le 30 juin 1979 pour qui s'est installé le 1er juillet 1978.
    (1950, 1, 1978, {1979: 40, 1980: 40}),
    (1950, 7, 1978, {1979: 20, 1980: 40}),
    (1950, 1, 1979, {1979: 0, 1980: 40}),
    # Affilié le 1er juillet 2006, ses quatre trimestres courent jusqu'au 30 juin 2007.
    (1978, 7, 2006, {2006: 0, 2007: 20, 2008: 40}),
    # En 2007 et en 2008, aucune mesure.
    (1979, 1, 2007, {2007: 40, 2008: 40, 2009: 40}),
    (1980, 1, 2008, {2008: 40, 2009: 40}),
    # De 2009 à 2018, l'année civile de l'affiliation, à tout âge.
    (1970, 1, 2009, {2009: 0, 2010: 40}),
    (1970, 7, 2010, {2010: 0, 2011: 40}),
    (1985, 1, 2012, {2012: 0, 2013: 36}),
    (1975, 1, 2018, {2018: 0, 2019: 36}),
    # Installé en novembre, affilié du 1er janvier qui suit : c'est cette année-là.
    (1970, 11, 2008, {2009: 0, 2010: 40}),
    (1975, 11, 2018, {2018: 0, 2019: 36}),
    # En 2019, sous le plafond seulement ; depuis 2020, plus rien.
    (1975, 1, 2019, {2019: 0, 2020: 36}),
    (1975, 11, 2019, {2019: 0, 2020: 36}),
    (1975, 1, 2020, {2020: 36}),
])
def test_les_debutants_dispenses_ne_cotisent_ni_n_acquierent(
        simulateur, naissance, mois, installation, attendus):
    """« En 1re année d'activité : une réduction de 100 % vous est attribuée, mais vous pouvez
    choisir de cotiser en classe A ou B afin d'acquérir des points. En 2e année d'activité :
    votre cotisation au régime complémentaire est appelée en classe A » (guide 2018 de la
    caisse, page 38). L'affiliation prend effet au « premier jour du trimestre civil suivant la
    date de début » (statuts, article 1.4)."""
    carriere = _installe(simulateur, naissance, mois, installation)
    for annee, points in attendus.items():
        assert _points(simulateur, carriere, annee) == pytest.approx(points, abs=0.01), annee
        cotisation = _cotisation(simulateur, carriere, annee)
        assert (cotisation == 0) == (points == 0), annee


def test_une_seconde_profession_de_la_cipav_ne_rouvre_pas_la_dispense(simulateur):
    """« 4 premiers trimestres d'exercice » (CNAVPL, annexe 3), ou « lors de leur affiliation »
    (décret n° 79-262, article 4) : on ne s'affilie qu'une fois à la caisse. Installé à 25 ans
    en 1990, l'architecte qui devient consultant en 1992 n'a d'année sans points que 1990."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1965, sexe="H",
        metiers=[Metier(affiliation="profession_liberale", age_debut=25.0, age_fin=27.0,
                        niveau_salaire=1.0),
                 Metier(affiliation="liberal_non_reglemente", age_debut=27.0,
                        niveau_salaire=1.0)],
        age_liquidation=65.0, macro=simulateur.macro, mois_naissance=1, jour_naissance=1)
    assert [_points(simulateur, carriere, annee) for annee in range(1990, 1994)] == (
        pytest.approx([0, 40, 40, 40], abs=0.01))
    assert _cotisation(simulateur, carriere, 1992) > 0


def test_en_2019_un_revenu_au_dessus_du_plafond_annule_la_dispense(simulateur):
    """« À la Cipav, les bénéficiaires de l'exonération Acre sont dispensés d'office du
    versement de la cotisation du régime complémentaire […] Si en 2020, il s'avère que votre
    revenu 2019 est supérieur au PASS 2019, l'exonération sera annulée et vous devrez alors
    verser les cotisations normalement dues » (guide 2019, page 45) : la classe A, 1 353 €. En
    2020, « la cotisation de retraite complémentaire n'est pas concernée par le dispositif
    Acre. Vous devez obligatoirement vous en acquitter » (guide 2020, page 39)."""
    for revenu, points in ((40_524.0, 0), (40_525.0, 36)):
        carriere = _carriere(1985, {2019: revenu, 2020: revenu})
        assert _points(simulateur, carriere, 2019) == pytest.approx(points, abs=0.01), revenu
        assert _cotisation(simulateur, carriere, 2019) == pytest.approx(
            1_353.0 if points else 0.0, abs=0.01), revenu
        assert _points(simulateur, carriere, 2020) == pytest.approx(36, abs=0.01)


def test_le_micro_entrepreneur_de_la_cipav_n_est_pas_dispense(simulateur):
    """« Le nombre de points attribués au bénéficiaire du régime prévu à l'article L. 133-6-8
    […] est proportionnel aux cotisations effectivement réglées » (statuts, article 3.12 bis) :
    son forfait se paie dès le premier euro, sans réduction de première année."""
    for installation in (2010, 2018):
        carriere = _installe(simulateur, 1970, 1, installation, micro="cipav")
        assert _points(simulateur, carriere, installation) > 0
        assert _cotisation(simulateur, carriere, installation) > 0


def test_l_annee_dispensee_compte_dans_les_trente_premieres(simulateur):
    """La majoration de report porte sur les « trente premières années de cotisation […] telles
    qu'elles sont définies à l'article 3.6 » (statuts, article 3.15), et « les années au titre
    desquelles l'adhérent a obtenu une exonération ou une réduction de cotisation sont prises
    en compte » (article 3.6).

    Né le 1er juin 1950, installé le 1er janvier 1979 à vingt-huit ans, toujours au-dessus de
    la dernière borne, parti à 67 ans en 2017. 1979, dispensée, ouvre les trente années, qui
    s'arrêtent en 2008 : 40 points en 1980, faute de revenu en 1978, 280 en 1981, 27 × 400
    ensuite, 11 120. Puis 4 × 400 et 4 × 468, soit 14 592 points à 2,63 €, dont 11 120 majorés
    de deux fois 5 % : 41 301,52 €."""
    carriere = _carriere(1950, {a: 500_000.0 for a in range(1979, 2017)}, age_liquidation=67.0,
                         mois_naissance=6, jour_naissance=1)
    pension = _pension(simulateur, carriere)
    assert "de 1979 à 2008" in pension.detail
    assert pension.montant == pytest.approx((14_592 + 0.10 * 11_120) * 2.63, abs=0.05)


# --- La valeur du point ----------------------------------------------------------------------

@pytest.mark.exterieure("CNAVPL, séance du COR du 8 avril 2009, document n° 11, page 16")
def test_le_rendement_est_celui_que_la_cnavpl_donne_de_2000_a_2009(simulateur):
    """« En passant de 16,10 % en 2000 à 9,98 % en 2009, la caisse a opéré une baisse de 38 % »
    (CNAVPL, document n° 11 de la séance du COR du 8 avril 2009, page 16) ; 12,78 % en 2004,
    au graphique de la page suivante, soit les « 23,00 » € du point d'alors."""
    valeurs = simulateur.scenario_actuel.valeurs_point
    for annee, rendement in ((2000, 0.1610), (2004, 0.1278), (2009, 0.0998)):
        prix, service = valeurs.achat(REGIME, annee)[0], valeurs.service(REGIME, annee)[0]
        assert service / prix == pytest.approx(rendement, abs=5e-5), annee
    assert 10 * valeurs.service(REGIME, 2004)[0] == pytest.approx(23.00, abs=0.01)


def test_la_pension_de_2009_se_sert_a_24_65_euros_le_point_d_alors(simulateur):
    """« Valeur annuelle du point du régime complémentaire fixée à 24,65 € au 1er janvier 2009 »
    (guide 2009 de la caisse, page 9), 2,465 € le point d'aujourd'hui. Trois années de classe
    1, douze points d'alors : 295,80 €. Le modèle ramenait la valeur de 2011 aux prix."""
    carriere = _carriere(1944, {2005: 10_000.0, 2006: 10_000.0, 2007: 10_000.0},
                         age_liquidation=65.0)
    assert carriere.date_liquidation.annee == 2009
    assert _pension(simulateur, carriere).montant == pytest.approx(12 * 24.65, abs=0.01)
