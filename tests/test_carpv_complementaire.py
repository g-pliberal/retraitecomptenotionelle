"""La complémentaire des vétérinaires (CARPV) avant 2001 : l'âge, et non le revenu.

Le décret n° 50-1318 du 21 octobre 1950, article 2, version par version :

- jusqu'en 1996, « la cotisation annuelle des vétérinaires est calculée en fonction d'un
  certain nombre d'actes médicaux, compte tenu de l'âge des intéressés » : 80 actes de
  35 à 65 ans et 50 avant et après (version du 14 octobre 1954, LEGIARTI000006776819),
  152 et 95 (20 août 1967, LEGIARTI000006776820), 228 et 144 (4 août 1982,
  LEGIARTI000006776821), le tarif réduit s'arrêtant à 34 ans en 1993 et 1994, à 33 en
  1995 et 1996 (décret n° 93-191, LEGIARTI000006776822) ;
- pour l'exercice 1997, le décret n° 97-1112 (LEGIARTI000006776823) range par le revenu
  et écrit les points : « Les cotisations des classes super spéciale I, super spéciale II,
  spéciale I, spéciale II, A, B, C et D donnent respectivement droit à 2, 3, 4, 8, 12,
  16, 20 et 24 points de retraite », au taux d'appel de 77 % (article 4,
  LEGIARTI000006772124).

LES STATUTS que la caisse consolide (page « Statuts Régime complémentaire », captée le 6
novembre 2013), titre II : le régime est « institué à compter du 1er juillet 1950 »
(article premier) ; l'invalide exonéré reçoit « 12 points de retraite par an », les 12 de
la classe A (article 9) ; le rachat de « 4 points de retraite par année » ne vaut que pour
les années d'avant « le 1er juillet 1967 » (article 16).

AUCUN TEXTE LU N'ÉCRIT LES POINTS D'AVANT 1997, qui se DÉDUISENT. Le décret de 1997,
article 3, garde aux moins de trente-trois ans l'ancien tarif, classe par classe : 76 actes
pour la classe spéciale I, 152 pour la spéciale II, 228 pour la classe A, soit 19 actes le
point. Les 228 actes de la classe A, obligatoire depuis 1982, sont donc 12 points ; les 152
actes dus depuis 1967, et que la spéciale II garde en 1982, 8 points. Les 80 actes d'avant
sont 4 points, à 20 actes l'un ; 8 points n'en auraient coûté que dix, le décret de 1967
aurait presque doublé la cotisation sans un droit de plus, et le rachat de l'article 16 ne
s'arrêterait pas au 1er juillet 1967. L'âge change le tarif, non les points de la classe :
l'article 3 donne aux moins de trente-trois ans les points de tous.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import ClassesCotisation, Fiabilite
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

import facade
from facade import Carriere, Simulateur, releve

REGIME = "carpv_complementaire"

#: Le prix d'achat du point en 2000, déduit de deux publications : la CNAVPL, un rendement
#: de 12,36 % en 2000 (document n° 11 de la séance du COR du 8 avril 2009, page 16) pour
#: 31,40 € de service, de 253,94 à 254,15 € à l'arrondi près ; et la caisse, « 1997 à 2001 |
#: 77,0% | 11,24 * | 260,00 * (+ 2,20%) », soit 30 actes à 11,24 € appelés à 77 %, 259,64 €
#: en 2001, moins cette hausse.
PRIX_DU_POINT_DE_2000 = 254.05
#: L'acte qui en suit, 30 actes appelés à 77 % faisant un point.
ACTE_DE_2000 = PRIX_DU_POINT_DE_2000 / (30 * 0.77)


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(naissance: int, revenus: dict[int, float]) -> Carriere:
    """Un vétérinaire aux revenus donnés, parti l'année qui suit son dernier exercice."""
    return Carriere.depuis_lignes(
        naissance, "H",
        [AnneeCarriere(annee=annee, affiliation="veterinaire", revenu=revenu,
                       trimestres_valides=4)
         for annee, revenu in sorted(revenus.items())],
        age_liquidation=max(revenus) + 1 - naissance)


def _installe(simulateur, naissance: int, mois: int, installation: int,
              depart: int, **autres) -> Carriere:
    """Un vétérinaire né ce mois-là, installé le même mois à un âge entier."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="veterinaire",
                        age_debut=float(installation - naissance), niveau_salaire=1.0)],
        age_liquidation=float(depart - naissance), macro=simulateur.macro,
        mois_naissance=mois, **autres)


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


def _acte(simulateur, annee: int) -> float:
    """L'acte de l'année, ESTIMÉ : celui de 2000, ramené aux prix. L'acte médical ordinal
    était « fixé chaque année par le conseil national de l'ordre des vétérinaires (CNOV) en
    fonction de l'évolution de l'indice INSEE des prix à la consommation » (CGAAER, rapport
    n° 15046, décembre 2015, 1.1.2, https://agriculture.gouv.fr/telecharger/79667)."""
    return ACTE_DE_2000 * simulateur.macro.coefficient_prix(2000, annee)


@pytest.mark.parametrize("annee,points", [
    (1951, 4), (1960, 4), (1966, 4),       # 80 actes, 20 le point
    (1967, 6),                             # un semestre à 4, un semestre à 8
    (1968, 8), (1975, 8), (1981, 8),       # 152 actes, 19 le point
    (1982, 12), (1990, 12), (1996, 12),    # 228 actes, 19 le point
])
@pytest.mark.parametrize("revenu", [3_000.0, 300_000.0])
def test_avant_1997_la_classe_obligatoire_ouvre_ses_points_a_tout_revenu(
        simulateur, annee, points, revenu):
    carriere = _carriere(annee - 45, {annee - 1: revenu, annee: revenu})
    assert _points(simulateur, carriere, annee) == pytest.approx(points)


def test_1950_ne_compte_que_son_second_semestre(simulateur):
    """« Il est institué à compter du 1er juillet 1950, un régime de retraite
    complémentaire » (statuts, titre II, article premier)."""
    carriere = _carriere(1905, {1949: 5_000.0, 1950: 5_000.0, 1951: 5_000.0})
    assert _points(simulateur, carriere, 1949) == 0
    assert _points(simulateur, carriere, 1950) == pytest.approx(2)
    assert _cotisation(simulateur, carriere, 1950) == pytest.approx(
        40 * _acte(simulateur, 1950), rel=2e-3)


@pytest.mark.parametrize("annee,plein,reduit", [
    # « Moins de 35 ans : 50 ; 35 ans à 65 ans : 80 ; Plus de 65 ans : 50 »,
    # « selon l'âge atteint par les intéressés au cours de l'année ».
    (1960, 80, 50),
    # Le tarif de 1954 un semestre, celui de 1967 l'autre.
    (1967, 116, 72.5),
    (1975, 152, 95), (1990, 228, 144),
])
def test_la_cotisation_suit_l_age_atteint_dans_l_annee(simulateur, annee, plein, reduit):
    points = {1960: 4, 1967: 6, 1975: 8, 1990: 12}[annee]
    for age, actes in ((25, reduit), (34, reduit), (35, plein), (65, plein), (66, reduit)):
        carriere = _carriere(annee - age, {annee: 30_000.0})
        assert _cotisation(simulateur, carriere, annee) == pytest.approx(
            actes * _acte(simulateur, annee), rel=1e-3), age
        # Le tarif change, pas les points de la classe.
        assert _points(simulateur, carriere, annee) == pytest.approx(points), age


@pytest.mark.parametrize("annee,seuil", [(1993, 34), (1994, 34), (1995, 33), (1996, 33)])
def test_de_1993_a_1996_le_tarif_reduit_s_arrete_plus_tot(simulateur, annee, seuil):
    """« A titre transitoire, l'âge en deçà duquel les jeunes vétérinaires bénéficient des
    cotisations minorées [...] est de trente-quatre ans pour les années 1993 et 1994 et de
    trente-trois ans pour les années 1995 et 1996 » ; l'âge « au premier jour du semestre »,
    lu au 1er janvier : qui est né dans l'année A a A' - A - 1 ans le 1er janvier A'."""
    for age_au_1er_janvier, actes in ((seuil - 1, 144), (seuil, 228), (65, 228), (66, 144)):
        carriere = _carriere(annee - 1 - age_au_1er_janvier, {annee: 30_000.0})
        assert _cotisation(simulateur, carriere, annee) == pytest.approx(
            actes * _acte(simulateur, annee), rel=1e-3), age_au_1er_janvier


@pytest.mark.parametrize("annee", [1997, 1998, 1999, 2000])
def test_de_1997_a_2000_la_classe_du_revenu_ouvre_ses_points(simulateur, annee):
    """« Inférieur à 4 500 AMV | B | 480 AMV ; Compris entre 4 500 et 6 000 AMV | C |
    600 AMV ; Supérieur à 6000 AMV | D | 720 AMV », « selon son revenu professionnel [...]
    de l'avant-dernière année » : 16, 20 et 24 points, quel que soit l'âge."""
    acte = _acte(simulateur, annee)
    for actes, points in ((4_490, 16), (4_510, 20), (5_990, 20), (6_010, 24)):
        carriere = _carriere(annee - 45, {annee - 2: actes * acte, annee - 1: 1_000.0,
                                          annee: 1_000.0})
        assert _points(simulateur, carriere, annee) == pytest.approx(points), actes


def test_1997_est_appelee_a_77_pour_cent_sur_les_classes_du_revenu(simulateur):
    """Le décret n° 97-1112 du 26 novembre 1997 vaut pour l'exercice 1997 : son article 4
    en fixe le taux d'appel, son article 3 y ménage le passage de la classe A."""
    grille = ClassesCotisation(RACINE_DONNEES).grille(REGIME, 1997)
    assert [c.points for c in grille] == [16, 20, 24]
    assert [c.cotisation for c in grille] == pytest.approx(
        [actes * 0.77 * _acte(simulateur, 1997) for actes in (480, 600, 720)], rel=1e-4)
    assert grille[0].fiabilite == Fiabilite.ESTIMEE


def test_le_point_de_2000_se_deduit_de_deux_publications():
    """31,40 € de service à 12,36 % de rendement, et 259,64 € en 2001, « + 2,20 % » : tous
    deux mènent à 254,05 € en 2000."""
    assert 30 * 11.24 * 0.77 / 1.022 == pytest.approx(PRIX_DU_POINT_DE_2000, abs=0.01)
    assert 31.40 / 0.1236 == pytest.approx(PRIX_DU_POINT_DE_2000, abs=0.01)
    classe_b, classe_c, _ = ClassesCotisation(RACINE_DONNEES).grille(REGIME, 2000)
    assert classe_b.cotisation == pytest.approx(16 * PRIX_DU_POINT_DE_2000, abs=0.01)
    assert classe_b.revenu_maximum == pytest.approx(4_500 * ACTE_DE_2000, rel=1e-3)
    assert classe_c.revenu_maximum == pytest.approx(6_000 * ACTE_DE_2000, rel=1e-3)


@pytest.mark.parametrize("naissance,mois,installation,attendus", [
    # Installé le 1er janvier 1998, à 28 ans : 1998 entière, puis la classe B.
    (1970, 1, 1998, {1998: 0, 1999: 16, 2000: 16}),
    # Installé le 1er octobre 1998 : du quatrième trimestre 1998 au troisième de 1999,
    # et 1999 « au prorata du nombre de trimestres restant à courir », un sur quatre.
    (1970, 10, 1998, {1998: 0, 1999: 4, 2000: 16}),
    # Installé le 1er février 2005 : du deuxième trimestre 2005 au premier de 2006.
    (1977, 2, 2005, {2005: 0, 2006: 12, 2007: 16}),
    # Installé en décembre, affilié du 1er janvier qui suit : 1997 dispense, 2006 non.
    # (Le mois de décembre, avant tout effet, compte encore : la limite déclarée du mois.)
    (1970, 12, 1996, {1997: 0, 1998: 16}),
    (1977, 12, 2005, {2006: 16, 2007: 16}),
    # Affilié avant 1997 ou depuis 2006 : rien de dispensé.
    (1970, 1, 1996, {1996: 12, 1997: 16}),
    (1980, 1, 2006, {2006: 16, 2007: 16}),
    # À trente ans, le jour où l'affiliation prend effet : rien de dispensé.
    (1968, 1, 1998, {1998: 16, 1999: 16}),
])
def test_les_quatre_premiers_trimestres_des_jeunes_affilies_de_1997_a_2005(
        simulateur, naissance, mois, installation, attendus):
    """« Les vétérinaires qui avaient été dispensés de cotisations pour les quatre premiers
    trimestres de leur activité libérale lors de leur inscription à la caisse entre 1997 et
    2005 peuvent racheter jusqu'à 4 points de retraite » (statuts, article 8 bis) ; la
    dispense qui « prend fin en cours d'année » laisse la cotisation « au prorata du nombre
    de trimestres restant à courir » (article 4).

    La condition d'âge, et l'année lue à la date d'effet, sont SUPPOSÉES : ce sont celles de
    la même dispense au régime de base des libéraux, « s'il est âgé de moins de trente ans à
    la date d'effet de son affiliation, selon les statuts de la » CNAVPL (statuts de la
    CAVOM, arrêté du 29 juillet 1993, LEGIARTI000006789197), et la CAVEC et la Cipav avaient
    la même, « avant 30 ans », « Pas de points » (COR, séance du 8 avril 2009, document
    n° 11, annexe 3)."""
    carriere = _installe(simulateur, naissance, mois, installation, naissance + 65,
                         jour_naissance=1)
    for annee, points in attendus.items():
        assert _points(simulateur, carriere, annee) == pytest.approx(points), annee
        cotisation = _cotisation(simulateur, carriere, annee)
        assert (cotisation == 0) == (points == 0), annee


def test_l_age_se_lit_au_jour_ou_l_affiliation_prend_effet(simulateur):
    """Né le 1er mars 1968, installé le 1er février 1998 à vingt-neuf ans et onze mois : son
    affiliation prend effet au 1er avril, à trente ans passés, et rien n'est dispensé. Né le
    15 avril, il ne les a pas encore ce jour-là."""
    def points(mois, jour, annee):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1968, sexe="H", mois_naissance=mois, jour_naissance=jour,
            metiers=[Metier(affiliation="veterinaire", age_debut=30 - (mois - 2) / 12,
                            niveau_salaire=1.0)],
            age_liquidation=65.0, macro=simulateur.macro)
        return _points(simulateur, carriere, annee)

    assert points(3, 1, 1998) > 0  # 14,67 au mois, 12 au trimestre : la limite déclarée.
    assert points(3, 1, 1999) == pytest.approx(16)
    assert points(4, 15, 1998) == 0
    assert points(4, 15, 1999) == pytest.approx(12)


def test_la_dispense_ne_prend_que_ses_trimestres_a_qui_reprend_dans_l_annee(simulateur):
    """Né en juillet 1970, installé le 1er juillet 1998, salarié d'octobre à juin, et de
    nouveau à son compte le 1er juillet 1999 : la dispense finit ce jour-là, et le second
    semestre de 1999 ouvre la moitié des 16 points de la classe B. C'est une LECTURE : quatre
    trimestres de suite, et non quatre trimestres travaillés, qui en laisseraient 0 en 1999."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1970, sexe="H", mois_naissance=7,
        metiers=[Metier(affiliation="veterinaire", age_debut=28.0, niveau_salaire=1.0),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=28.25,
                        niveau_salaire=1.0),
                 Metier(affiliation="veterinaire", age_debut=29.0, niveau_salaire=1.0)],
        age_liquidation=65.0, macro=simulateur.macro)
    assert _points(simulateur, carriere, 1998) == 0
    assert _points(simulateur, carriere, 1999) == pytest.approx(8)
    assert _points(simulateur, carriere, 2000) == pytest.approx(16)


def test_les_points_d_un_veterinaire_installe_en_1984():
    """Né le 10 janvier 1959, installé en janvier 1984, au salaire moyen, parti à 67 ans le
    1er février 2026 : 13 années de classe A à 12 points, 29 de classe B à 16, et le
    trimestre commencé de 2026, 4,25 points sur 17 : 624,25 points à 39,54 €."""
    simulateur = Simulateur()
    carriere = Carriere.depuis_parcours(
        annee_naissance=1959, sexe="H",
        metiers=[Metier(affiliation="veterinaire", age_debut=25.0, niveau_salaire=1.0)],
        age_liquidation=67.0, macro=simulateur.macro, jour_naissance=10)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension, = (p for p in resultat.pensions_par_regime if p.regime == REGIME)
    assert pension.montant == pytest.approx((13 * 12 + 29 * 16 + 17 / 4) * 39.54, abs=0.05)
    assert "rendement" not in pension.detail


@pytest.mark.parametrize("naissance,mois,majoree", [
    # Soixante-cinq ans en mai 1999, parti le mois d'après : avant les statuts lus.
    (1934, 5, False),
    # Soixante-cinq ans en septembre 1999, puis en 2013, avant les statuts de 2021.
    (1934, 9, True),
    (1948, 2, True),
])
def test_trois_enfants_majorent_la_pension_depuis_aout_1999(
        simulateur, naissance, mois, majoree):
    """« Une bonification de 10 % du montant de la retraite complémentaire est accordée aux
    bénéficiaires ayant eu au moins trois enfants » : l'article 26 des statuts que la caisse
    consolidait en novembre 2013. Aucun arrêté ne l'a touché depuis la réécriture du titre II
    par celui du 5 juillet 1999, publié le 31 juillet ; avant, aucun texte lu ne la porte."""
    def pension(enfants: int):
        carriere = _installe(simulateur, naissance, mois, naissance + 27, naissance + 65,
                             nombre_enfants=enfants)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        servie, = (p.montant for p in resultat.pensions_par_regime if p.regime == REGIME)
        return servie, sum(a.montant for a in resultat.avantages_appliques
                           if a.code == "majoration_enfants")

    servie, avec_trois_enfants = pension(3)
    _, avec_deux_enfants = pension(2)
    assert servie > 0
    # La base des professions libérales (L. 643-1-1) ne majore que depuis 2023.
    assert avec_trois_enfants - avec_deux_enfants == pytest.approx(
        0.10 * servie if majoree else 0.0)
