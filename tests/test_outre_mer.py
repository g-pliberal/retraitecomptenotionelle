"""L'outre-mer dans la carrière : le département où l'assuré a travaillé.

R. 753-21 et R. 351-9 (action 138, étape 6) donnent aux années travaillées en
Guadeloupe, en Guyane, en Martinique et à La Réunion leur seuil d'un trimestre
(``test_outre_mer_le_trimestre_se_valide_au_seuil_du_departement``, dans
``tests/test_salaire_annuel_moyen.py``). La période d'activité de la
chronologie porte le département (``outre_mer``), comme la ligne du relevé
(``LigneRelevee.outre_mer``) ; l'année de carrière le garde, et ses trimestres
se valident à son seuil. Depuis 1972, R. 351-9 retient le SMIC du département
pour l'assuré qui y a exercé son activité « au cours de tout ou partie d'une
année » : l'année d'un départ pour la métropole garde le département.

Les seuils viennent du Journal officiel : la semaine de 40 heures à 593,36 F
aux Antilles et en Guyane et à 553,64 F à La Réunion au 1er janvier 1982
(arrêté du 30 décembre 1981), soit 2 966,80 F et 2 768,20 F pour 200 heures,
contre 3 630 F en métropole (200 fois 18,15 F) ; en 1985, 4 062,51 F et
3 790,61 F au barème de la Cnav, contre 4 872 F.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle import chronologie as chrono
from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.chargement import (
    charger_exonerations_outre_mer, exoneration_outre_mer)
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, LigneRelevee, Metier

from facade import Carriere, Simulateur, liquider, prolonger_releve

STATUT = "salarie_prive_non_cadre"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _euros(francs: float) -> float:
    return francs / 6.55957


def _releve(simulateur, departement: str) -> list[LigneRelevee]:
    """Deux années déclarées sans leurs trimestres, puis la dernière prolongée
    jusqu'au départ, comme la saisie le fait d'un relevé (``contexte.js``)."""
    declare = [LigneRelevee(1981, STATUT, _euros(30_000.0), outre_mer=departement),
               LigneRelevee(1982, STATUT, _euros(2_900.0), outre_mer=departement)]
    return prolonger_releve(declare, DateMois(1986, 1), simulateur.macro)


def _trimestres(carriere: Carriere) -> dict[int, int]:
    return {ligne.annee: ligne.trimestres_valides for ligne in carriere.lignes}


def test_le_releve_le_porte_et_ses_trimestres_suivent_le_seuil(simulateur):
    """2 900 F en 1982 valident un trimestre à La Réunion, aucun aux Antilles,
    en Guyane ni en métropole ; la dernière année prolongée garde son
    département, comme son statut."""
    trimestres = {}
    for departement in ("reunion", "martinique", "guyane", ""):
        releve = _releve(simulateur, departement)
        assert [ligne.annee for ligne in releve] == [1981, 1982, 1983, 1984, 1985]
        assert {ligne.outre_mer for ligne in releve} == {departement}
        carriere = simulateur.carriere_releve(1925, "F", releve, 61.0)
        assert {ligne.outre_mer for ligne in carriere.lignes} == {departement}
        trimestres[departement] = _trimestres(carriere)
    assert trimestres["reunion"][1982] == 1
    assert trimestres["martinique"][1982] == trimestres["guyane"][1982] == 0
    assert trimestres[""][1982] == 0
    assert trimestres["reunion"][1981] == trimestres[""][1981] == 4


def test_un_departement_inconnu_est_refuse(simulateur):
    """Mayotte n'est pas un département de L. 751-1 : sa caisse a son régime,
    que la carrière déclare par son statut (``salarie_mayotte``)."""
    with pytest.raises(ValueError, match="département d'outre-mer inconnu"):
        simulateur.carriere_releve(
            1925, "F", [LigneRelevee(1982, STATUT, _euros(2_900.0), outre_mer="mayotte")],
            58.0)


def _chronologie_du_parcours(metiers: list[tuple[Metier, str]], annee_naissance: int,
                             age_liquidation: float) -> dict:
    """La chronologie d'un parcours dont chaque métier dit son département."""
    chronologie = chrono.du_parcours(annee_naissance, "F", [m for m, _ in metiers],
                                     age_liquidation)
    emplois = [fait for fait in chronologie["faits"] if fait["sorte"] == chrono.EMPLOI]
    for fait, (_, departement) in zip(emplois, metiers):
        if departement:
            fait["attributs"]["outre_mer"] = departement
    return chrono.completer(chronologie)


def test_le_parcours_le_porte_et_l_annee_d_un_depart_le_garde_depuis_1972(simulateur):
    """Un parcours à La Réunion puis en métropole, au vingtième du salaire moyen :
    3 083 F environ en 1982, entre le seuil de La Réunion et celui de la
    métropole. L'année 1982, trois mois à La Réunion et neuf en métropole,
    prend le seuil de La Réunion (R. 351-9, « tout ou partie » de l'année) ; en
    1950, où R. 351-9 ne dit pas cela, l'année suit le métier qui en occupe le
    plus de mois."""
    macro = simulateur.macro
    reunion = Metier(affiliation=STATUT, age_debut=20.0, niveau_salaire=0.045)
    metropole = Metier(affiliation=STATUT, age_debut=27.25, niveau_salaire=0.045)
    carriere = Carriere.depuis_chronologie(
        _chronologie_du_parcours([(reunion, "reunion"), (metropole, "")], 1955, 62.0), macro)
    lignes = {ligne.annee: ligne for ligne in carriere.lignes}
    assert lignes[1981].outre_mer == "reunion"
    assert lignes[1982].outre_mer == "reunion"
    assert lignes[1983].outre_mer == ""
    assert _euros(2_768.20) <= lignes[1982].revenu < _euros(3_630.0)
    assert lignes[1982].trimestres_valides == 1
    seule = Carriere.depuis_chronologie(
        _chronologie_du_parcours([(reunion, ""), (metropole, "")], 1955, 62.0), macro)
    assert {ligne.annee: ligne.trimestres_valides for ligne in seule.lignes}[1982] == 0
    deux = Carriere.depuis_chronologie(_chronologie_du_parcours(
        [(reunion, "guadeloupe"), (metropole, "martinique")], 1955, 62.0), macro)
    assert {ligne.annee: ligne.outre_mer for ligne in deux.lignes
            if ligne.annee in (1981, 1983)} == {1981: "guadeloupe", 1983: "martinique"}

    avant = Carriere.depuis_chronologie(_chronologie_du_parcours(
        [(Metier(affiliation=STATUT, age_debut=20.0), "martinique"),
         (Metier(affiliation=STATUT, age_debut=20.25), "")], 1930, 62.0), macro)
    assert {ligne.annee: ligne.outre_mer for ligne in avant.lignes}[1950] == ""


def test_l_annee_validante_du_salaire_annuel_moyen_suit_le_seuil(simulateur):
    """Depuis 2004, une année sans trimestre ne compte plus dans le salaire
    annuel moyen ; R. 351-9 la dit valide quand ses salaires, toutes activités
    réunies, atteignent le seuil d'un trimestre. Deux activités de 320 € en
    1985, 640 € à elles deux, n'atteignent pas les 4 872 F de la métropole
    (742,73 €), mais passent les 4 062,51 F des Antilles (619,33 €) : l'année
    compte en Martinique."""
    actuel = simulateur.scenario_actuel
    macro = simulateur.macro
    code = "regime_general"

    def carriere(departement: str) -> Carriere:
        lignes = [AnneeCarriere(annee=annee, revenu=30_000.0, affiliation=STATUT,
                                trimestres_valides=4) for annee in range(1986, 2002)]
        lignes += [AnneeCarriere(annee=1985, revenu=320.0, affiliation=statut,
                                 trimestres_valides=0, outre_mer=departement)
                   for statut in (STATUT, "salarie_prive_cadre")]
        return Carriere.depuis_lignes(1950, "H", lignes, age_liquidation=62)

    periode = simulateur.catalogue[code].a_la_date("2012-01-01")

    def revalorise(annee: int, revenu: float, mois: int) -> float:
        return (min(revenu, macro.plafond_securite_sociale(annee))
                * macro.coefficient_revalorisation_portee_au_compte(annee, 2012, mois))

    metropole = carriere("")
    bonnes = [revalorise(annee, 30_000.0, metropole.mois_liquidation)
              for annee in range(1986, 2002)]
    sam = liquider.salaire_de_reference(actuel, code, metropole, periode, 2012, True, 1950)
    assert sam == pytest.approx(sum(bonnes) / len(bonnes))
    martinique = carriere("martinique")
    sam = liquider.salaire_de_reference(actuel, code, martinique, periode, 2012, True, 1950)
    assert sam == pytest.approx(
        (sum(bonnes) + revalorise(1985, 640.0, martinique.mois_liquidation)) / 17)


# -- Les indépendants des DOM : l'exonération de toute cotisation sous un revenu ---

#: L. 756-3 (LEGIARTI000006744202, du 21 décembre 1985 au 1er janvier 2013, puis
#: LEGIARTI000026798306 et LEGIARTI000031323786 jusqu'au 1er janvier 2017) : les
#: personnes exerçant dans les départements de L. 751-1 « une activité
#: professionnelle non-salariée artisanale, industrielle ou commerciale, sont
#: exonérées du versement de toute cotisation lorsque leur revenu professionnel ne
#: dépasse pas un certain montant fixé par décret » ; depuis 2017, L. 756-5, II, de
#: « toute cotisation d'assurance vieillesse » (LEGIARTI000033712473,
#: LEGIARTI000036392025). Le montant : un revenu « égal ou inférieur à 2.500 F »
#: (D. 756-7, LEGIARTI000006738637, jusqu'au 1er janvier 2002), puis à 390 €
#: (LEGIARTI000006738638, LEGIARTI000030034747 ; D. 756-6 depuis le 12 mai 2017,
#: LEGIARTI000034726712, LEGIARTI000041968318). La caisse : « Il ne bénéficie
#: d'aucun droit à retraite » (exposé « Validation des périodes de cotisations »,
#: version du 13 novembre 2025).
ARTISAN = "artisan"


def _annee_d_independant(simulateur, statut: str, annee: int, revenu: float,
                         departement: str, naissance: int = 1960) -> AnneeCarriere:
    """L'année ``annee`` d'une indépendante née en ``naissance``, lue sur son
    relevé."""
    carriere = simulateur.carriere_releve(
        naissance, "F", [LigneRelevee(annee, statut, revenu, outre_mer=departement)], 62.0)
    return {ligne.annee: ligne for ligne in carriere.lignes}[annee]


def test_sous_390_euros_l_artisan_des_dom_ne_cotise_pas_et_ne_valide_rien(simulateur):
    """300 € en 2010 : en métropole, l'artisan cotise sur l'assiette minimale,
    200 SMIC horaires (1 772 €), qui valident un trimestre ; à La Réunion, il est
    exonéré de toute cotisation, et rien ne va à son compte. À 390 € tout juste,
    de même (« égal ou inférieur ») ; à 391 €, l'assiette minimale revient. En
    2020, sur 11,5 % du plafond (4 730,64 €), trois trimestres en métropole,
    aucun en Guadeloupe."""
    def annee(an: int, revenu: float, departement: str) -> AnneeCarriere:
        return _annee_d_independant(simulateur, ARTISAN, an, revenu, departement)

    metropole = annee(2010, 300.0, "")
    assert metropole.assiette_minimale_base == pytest.approx(1_772.0)
    assert (metropole.trimestres_valides, metropole.cotise) == (1, True)
    for revenu in (300.0, 390.0):
        exoneree = annee(2010, revenu, "reunion")
        assert exoneree.assiette_minimale_base == 0.0
        assert (exoneree.trimestres_valides, exoneree.cotise) == (0, False)
    au_dela = annee(2010, 391.0, "reunion")
    assert au_dela.assiette_minimale_base == pytest.approx(1_772.0)
    assert (au_dela.trimestres_valides, au_dela.cotise) == (1, True)
    assert annee(2020, 300.0, "").trimestres_valides == 3
    exoneree = annee(2020, 300.0, "guadeloupe")
    assert (exoneree.trimestres_valides, exoneree.cotise) == (0, False)


def test_le_seuil_est_de_2_500_francs_avant_2002_et_le_liberal_n_en_est_pas(simulateur):
    """2 400 F en 1990 (365,88 €) exonèrent le commerçant de la Martinique, et
    le gérant d'un débit de tabac, commerçant lui aussi ; 2 600 F (396,37 €), non.
    Le libéral, que L. 756-3 ne nomme pas et que L. 631-1 excepte depuis 2018,
    cotise sur l'assiette minimale à La Réunion comme en métropole. Le seuil
    vaut depuis le 1er janvier 1976, sous le décret n° 75-1098 que D. 756-7
    codifie en 1985 (articles 2 et 13) : 2 400 F exonèrent l'artisan de la
    Martinique en 1985, et 2 500 F tout juste en 1976."""
    for statut in ("commercant", "gerant_debit_tabac"):
        exoneree = _annee_d_independant(simulateur, statut, 1990, _euros(2_400.0),
                                        "martinique")
        assert (exoneree.assiette_minimale_base, exoneree.cotise) == (0.0, False)
        assert exoneree.trimestres_valides == 0
        cotisante = _annee_d_independant(simulateur, statut, 1990, _euros(2_600.0),
                                         "martinique")
        assert cotisante.cotise and cotisante.assiette_minimale_base > 0
        assert cotisante.trimestres_valides >= 1
    for departement in ("reunion", ""):
        liberal = _annee_d_independant(simulateur, "profession_liberale", 2010, 300.0,
                                       departement)
        assert liberal.assiette_minimale_base == pytest.approx(1_772.0)
        assert (liberal.trimestres_valides, liberal.cotise) == (1, True)
    for annee, revenu in ((1985, 2_400.0), (1976, 2_500.0)):
        exoneree = _annee_d_independant(simulateur, ARTISAN, annee, _euros(revenu),
                                        "martinique", naissance=1940)
        assert (exoneree.assiette_minimale_base, exoneree.cotise) == (0.0, False)
        assert exoneree.trimestres_valides == 0


@pytest.mark.parametrize("statut", [ARTISAN, "commercant", "gerant_debit_tabac"])
def test_de_1973_a_1975_l_independant_d_outre_mer_n_a_aucun_droit(simulateur, statut):
    """Décret n° 75-1098, article 11 (JO du 27 novembre 1975, p. 12179) : qui
    n'a pas acquitté les cotisations « dues » d'avril à décembre 1972 en
    application des décrets du 8 mars 1968 peut régulariser sa situation (I), et
    les artisans et commerçants des quatre départements « pourront également
    [...] verser les cotisations afférentes à la période du 1er janvier 1973 au
    31 décembre 1975 » (II). Un versement facultatif, que le modèle ne compte
    pas, comme l'assurance volontaire (limites, partie 3) : à 40 000 F, ces
    années ne cotisent pas et ne valident aucun trimestre à la Martinique,
    quatre en métropole ; 1976, l'année où le décret s'applique (article 13),
    cotise."""
    for annee in (1973, 1974, 1975):
        outre_mer = _annee_d_independant(simulateur, statut, annee, _euros(40_000.0),
                                         "martinique", naissance=1940)
        assert (outre_mer.cotise, outre_mer.cotisations_versees) == (False, False), annee
        assert (outre_mer.trimestres_valides, outre_mer.assiette_minimale_base) == (0, 0.0)
        metropole = _annee_d_independant(simulateur, statut, annee, _euros(40_000.0), "",
                                         naissance=1940)
        assert (metropole.cotise, metropole.trimestres_valides) == (True, 4), annee
    assert _annee_d_independant(simulateur, statut, 1976, _euros(40_000.0), "martinique",
                                naissance=1940).cotise
    regle = exoneration_outre_mer(charger_exonerations_outre_mer(RACINE_DONNEES), statut, 1974)
    assert (regle.debut, regle.fin, regle.euros) == (1973, 1975, None)
    assert regle.exonere(_euros(40_000.0)) and regle.exonere(0.0)


def test_la_pension_ne_doit_rien_aux_annees_1973_a_1975(simulateur):
    """La commerçante de la Martinique à 40 000 F par an de 1973 à 1990, partie
    à soixante-deux ans, reçoit la pension de celle qui n'aurait commencé
    qu'en 1976 : ses trois premières années ne lui ouvrent aucun droit."""
    actuel = simulateur.scenario_actuel

    def pension(debut: int) -> float:
        lignes = [LigneRelevee(an, "commercant", _euros(40_000.0), outre_mer="martinique")
                  for an in range(debut, 1991)]
        return actuel.calculer(
            simulateur.carriere_releve(1930, "F", lignes, 62.0)).pension_annuelle

    assert pension(1973) > 0
    assert pension(1973) == pytest.approx(pension(1976))


def test_l_annee_exoneree_n_ouvre_aucun_droit(simulateur):
    """Une artisane de La Réunion, à 15 000 € par an de 1985 à 2014, puis à 300 €
    en 2015 : sa pension est celle de la même carrière dont l'année 2015 n'a aucun
    revenu ; en métropole, les 300 € lui valent l'assiette minimale, 7,70 % du
    plafond, et deux trimestres de plus, que l'année au revenu nul lui vaut
    aussi (D. 633-2 n'en excepte pas cette année)."""
    actuel = simulateur.scenario_actuel

    def pension(departement: str, revenu_2015: float) -> float:
        lignes = [LigneRelevee(an, ARTISAN, 15_000.0, outre_mer=departement)
                  for an in range(1985, 2015)]
        lignes.append(LigneRelevee(2015, ARTISAN, revenu_2015, outre_mer=departement))
        carriere = simulateur.carriere_releve(1955, "F", lignes, 62.0)
        return actuel.calculer(carriere).pension_annuelle

    assert pension("reunion", 300.0) == pytest.approx(pension("reunion", 0.0))
    assert pension("", 300.0) == pytest.approx(pension("", 0.0))
    assert pension("", 0.0) > pension("reunion", 0.0)


@pytest.mark.exterieure(
    "Assurance retraite, « Activité outre-mer débutée jusqu'au 31/12/2016 », juin 2023")
def test_l_abattement_de_moitie_ouvre_des_droits_sur_le_revenu_entier(simulateur):
    """L'exemple de la caisse, « Activité outre-mer débutée jusqu'au 31/12/2016 -
    Abattement DOM 50 % Exonération génératrice de droits » (version du 2 juin
    2023) : 10 000 € de revenu en 2014, une cotisation théorique de 1 715 €
    (17,15 %), appelée pour moitié, 857,50 € ; « L'assuré règle 857,50 €, ses
    droits sont validés sur la base de : 857,5 x 2 = 1715 € », soit le revenu
    entier. L. 756-4 assied la cotisation sur la moitié du revenu sous le
    plafond (rédactions de 2000 à 2016), mais la part exonérée ouvre des droits
    « à hauteur de ce qu'il a versé » : le compte de l'artisan de La Réunion
    porte ses 10 000 € et quatre trimestres, comme en métropole, et sa pension
    est celle de l'artisan de métropole."""
    for departement in ("reunion", ""):
        ligne = _annee_d_independant(simulateur, ARTISAN, 2014, 10_000.0, departement)
        assert (ligne.revenu, ligne.trimestres_valides, ligne.cotise) == (10_000.0, 4, True)
    actuel = simulateur.scenario_actuel

    def pension(departement: str) -> float:
        lignes = [LigneRelevee(an, ARTISAN, 10_000.0, outre_mer=departement)
                  for an in range(2001, 2017)]
        return actuel.calculer(
            simulateur.carriere_releve(1955, "F", lignes, 62.0)).pension_annuelle

    assert pension("reunion") == pytest.approx(pension(""))


def test_chaque_annee_cotise_ou_non_selon_son_departement_et_son_statut(simulateur):
    """Les cas des tests qui précèdent, réunis : seules les années de 1973 à
    1975 d'un artisan ou d'un commerçant des DOM, et ses années sous le seuil
    depuis 1976, ne cotisent pas ; l'année abattue cotise."""
    cas = [(2010, ARTISAN, 300.0, "reunion"), (2010, ARTISAN, 390.0, "reunion"),
           (2010, ARTISAN, 391.0, "reunion"), (2010, ARTISAN, 300.0, ""),
           (2020, ARTISAN, 300.0, "guadeloupe"),
           (1990, "commercant", _euros(2_400.0), "martinique"),
           (1990, "gerant_debit_tabac", _euros(2_600.0), "martinique"),
           (2010, "profession_liberale", 300.0, "reunion"),
           (1985, ARTISAN, _euros(2_400.0), "martinique"),
           (1978, "commercant", _euros(40_000.0), "martinique"),
           (1974, "commercant", _euros(40_000.0), "martinique")]
    assert [_annee_d_independant(simulateur, statut, annee, revenu, departement)
            .cotisations_versees for annee, statut, revenu, departement in cas] == [
        False, False, True, True, False, False, True, True, False, True, False]


#: Décret n° 75-1098 du 25 novembre 1975 (JORFTEXT000000500873), au fac-similé du
#: Journal officiel du 27 novembre 1975, p. 12178 et 12179, applicable « à compter
#: du 1er janvier 1976 » (article 13). Le revenu de qui n'est pas exonéré « fait
#: l'objet d'un abattement dont le taux est fixé : A 50 p. 100 pour la
#: détermination des cotisations des années 1976 et 1977 ; A 33,33 p. 100 pour la
#: détermination des cotisations des années 1978 et 1979 ; A 15 p. 100 pour la
#: détermination des cotisations des années 1980 et 1981 » (article 3), et « Les
#: prestations [...] sont calculées compte tenu du revenu professionnel
#: effectivement pris en considération pour le calcul de la cotisation » (article
#: 10), ce que D. 756-8 reprend en 1985.
REVENU_GARDE = {1976: 0.5, 1977: 0.5, 1978: 1 - 0.3333, 1979: 1 - 0.3333,
                1980: 0.85, 1981: 0.85, 1982: 1.0}


def test_de_1976_a_1981_l_annee_abattue_cotise_et_garde_le_revenu_declare(simulateur):
    """Un commerçant de la Martinique qui déclare 40 000 F de 1976 à 1982 cotise
    et valide quatre trimestres chaque année, comme en métropole. Sa ligne garde
    le revenu déclaré : seul le régime de base l'abat (tests suivants)."""
    for annee in REVENU_GARDE:
        for departement in ("martinique", ""):
            ligne = _annee_d_independant(simulateur, "commercant", annee,
                                         _euros(40_000.0), departement, naissance=1940)
            assert ligne.revenu == pytest.approx(_euros(40_000.0)), (annee, departement)
            assert (ligne.trimestres_valides, ligne.cotise) == (4, True)


@pytest.mark.parametrize("francs", [3_000.0, 5_000.0, 8_000.0])
def test_les_trimestres_de_l_annee_abattue_se_valident_sur_le_revenu_abattu(
        simulateur, francs):
    """Article 10 : les droits se calculent sur le revenu « effectivement pris en
    considération pour le calcul de la cotisation », les trimestres comme le
    salaire porté au compte. En 1976, le commerçant de la Martinique qui déclare
    le double d'un salarié de la Martinique valide les trimestres de ce
    salarié."""
    commercant = _annee_d_independant(simulateur, "commercant", 1976, _euros(2 * francs),
                                      "martinique", naissance=1940)
    salarie = _annee_d_independant(simulateur, STATUT, 1976, _euros(francs), "martinique",
                                   naissance=1940)
    assert commercant.trimestres_valides == salarie.trimestres_valides


def test_la_pension_se_calcule_sur_le_revenu_abattu(simulateur):
    """Article 10 : la pension du commerçant de la Martinique, à 40 000 F par
    an de 1976 à 1990, est celle du commerçant de métropole qui aurait déclaré
    de 1976 à 1981 les revenus abattus, et moindre que celle du commerçant de
    métropole à 40 000 F."""
    actuel = simulateur.scenario_actuel

    def pension(departement: str, revenus: dict[int, float]) -> float:
        lignes = [LigneRelevee(an, "commercant", _euros(revenus.get(an, 40_000.0)),
                               outre_mer=departement) for an in range(1976, 1991)]
        return actuel.calculer(
            simulateur.carriere_releve(1930, "F", lignes, 62.0)).pension_annuelle

    abattus = {an: 40_000.0 * garde for an, garde in REVENU_GARDE.items()}
    assert pension("martinique", {}) == pytest.approx(pension("", abattus))
    assert pension("martinique", {}) < pension("", {})


def test_la_complementaire_reste_assise_sur_le_revenu_declare(simulateur):
    """L'abattement de l'article 3 est celui de la cotisation que règle le décret
    n° 73-76 du 22 janvier 1973, que l'article 1er étend aux départements
    d'outre-mer : celle des régimes de base. Le RCO des artisans, institué en
    1978, est assis sur « les revenus professionnels non-salariés de
    l'avant-dernière année civile déclarés » (décret n° 78-351, article 3, I).
    L'artisan de la Martinique à 40 000 F par an de 1976 à 1990 reçoit la base
    de l'artisan de métropole qui aurait déclaré les revenus abattus, et le RCO
    de celui qui a déclaré 40 000 F. Le gérant d'un débit de tabac reçoit la
    base du commerçant abattue, et sa complémentaire entière : elle n'est pas un
    régime du décret n° 73-76, et son règlement, que la fiche met à relire, n'est
    pas lu."""
    actuel = simulateur.scenario_actuel
    abattus = {an: 40_000.0 * garde for an, garde in REVENU_GARDE.items()}

    def pensions(statut: str, departement: str, revenus: dict[int, float]) -> dict:
        lignes = [LigneRelevee(an, statut, _euros(revenus.get(an, 40_000.0)),
                               outre_mer=departement) for an in range(1976, 1991)]
        resultat = actuel.calculer(simulateur.carriere_releve(1930, "F", lignes, 62.0))
        return {p.regime: p.montant for p in resultat.pensions_par_regime}

    for statut, base, complementaire in (
            ("artisan", "cancava", "rco_artisans"),
            ("gerant_debit_tabac", "organic", "gerants_debits_tabac")):
        outre_mer = pensions(statut, "martinique", {})
        assert outre_mer[base] == pytest.approx(pensions(statut, "", abattus)[base])
        assert outre_mer[complementaire] > 0
        assert outre_mer[complementaire] == pytest.approx(
            pensions(statut, "", {})[complementaire]), statut
