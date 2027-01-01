"""Ce que les règlements de l'IRCEC servent aux auteurs, au-delà de la minoration.

Le barème de minoration des trois régimes de l'IRCEC est tenu par
`tests/test_simulateur.py`. Ce fichier tient ce que la même lecture des
règlements a ajouté ensuite, le 22 septembre 2026.

**La majoration pour trois enfants.** « Il est majoré de 10 % au profit de
l'adhérent ayant eu au moins trois enfants » : l'article 28 du règlement du
RAAP, dans la rédaction de l'arrêté du 21 novembre 2013 (JORFARTI000028254004),
et l'article 23 de celui du RACD, que l'arrêté du 17 avril 2024
(JORFARTI000049490796) a complété de la même phrase. Le règlement du RACL n'en
porte pas. Aucune des trois fiches ne la déclarait.

**Le RAAP à la moitié du taux pour qui cotise au RACD ou au RACL.** Le II de
l'article 2 du décret n° 62-420, depuis le 1er janvier 2016 : « Pour les
personnes tenues de cotiser aux régimes […] institués par les décrets
n° 61-1304 [le RACL] et n° 64-226 [le RACD], le taux de la cotisation au
régime institué par le présent décret est égal à la moitié de celui prévu au
I ». Le modèle prélevait 8 % aux auteurs dramatiques et aux compositeurs, et
leur servait donc le double des points du RAAP qu'ils acquièrent. C'est 4 % dès les
revenus de 2016 : la montée en charge, 5, 6 puis 7 %, ne les a pas réduits.

**La classe spéciale d'avant 2016.** Le RAAP ne prélevait pas un taux mais
une classe — six points par an pour la classe spéciale, douze à quarante-huit
pour les classes A à D —, que l'assuré choisissait ; « à défaut d'option »,
il était « inscrit d'office en classe spéciale » (décret n° 62-420, article 2,
de 1981 à 2015). La fiche prélevait 8 % du revenu, qu'aucun texte ne porte.

**Le prix et la valeur du point**, l'exercice qui appelle le revenu, l'arrondi et
les bornes de points de l'année sont dans `tests/test_ircec_points.py`.

**Qui cotisait où, de 1949 à 2003** (26 décembre 2026). Avant 1977, la retraite
de base des artistes était celle des professions libérales ; le RAAP prélevait
déjà, depuis 1962, sa classe d'office. L'écrivain, lui, est au régime général
depuis 1957, et n'a le RAAP que depuis 2004.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur
from test_ircec_points import _points


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _parcours(simulateur: Simulateur, affiliation: str, naissance: int, debut: float,
              liquidation: float, enfants: int = 0, jour_de_janvier: int | None = None,
              niveau: float = 1.0):
    ne_le = {} if jour_de_janvier is None else {
        "mois_naissance": 1, "jour_naissance": jour_de_janvier}
    return Carriere.depuis_parcours(
        annee_naissance=naissance, **ne_le,
        sexe="H",
        metiers=[Metier(affiliation=affiliation, age_debut=debut,
                        niveau_salaire=niveau)],
        age_liquidation=liquidation,
        macro=simulateur.macro,
        nombre_enfants=enfants,
    )


def _calculer(simulateur: Simulateur, *parcours, **options):
    resultat = simulateur.scenario_actuel.calculer(
        _parcours(simulateur, *parcours, **options))
    return resultat, {p.regime: p for p in resultat.pensions_par_regime}


def _majoration(resultat) -> float:
    return sum(a.montant for a in resultat.avantages_appliques
               if a.code == "majoration_enfants")


#: Les deux fiches du RAAP — au taux plein et au taux aménagé des auteurs du
#: RACD et du RACL — servent des points du même régime, et la même majoration.
RAAP = ("ircec_raap", "ircec_raap_taux_amenage")


@pytest.mark.parametrize("statut,majorees", [
    ("artiste_auteur", ("regime_general", *RAAP)),
    ("auteur_dramatique", ("regime_general", *RAAP, "ircec_racd")),
    ("auteur_lyrique", ("regime_general", *RAAP)),
])
def test_trois_enfants_majorent_le_raap_et_le_racd_mais_pas_le_racl(
        simulateur, statut, majorees):
    """Un départ en 2037, à soixante-sept ans : 10 % des pensions qui la doivent.

    La majoration du régime général s'y ajoute comme à tout assuré ; celle du
    RACL n'existe pas, et le compte ne doit pas la contenir.
    """
    resultat, pensions = _calculer(simulateur, statut, 1970, 21.0, 67.0,
                                   enfants=3)
    attendu = 0.10 * sum(pensions[code].montant for code in majorees
                         if code in pensions)
    assert _majoration(resultat) == pytest.approx(attendu, rel=1e-9)


def test_le_racd_ne_majorait_rien_avant_2024(simulateur):
    """Un auteur dramatique parti en 2020 : le RAAP majore, le RACD pas encore.

    L'article 23 du règlement du RACD n'a reçu sa majoration qu'avec l'arrêté
    du 17 avril 2024.
    """
    resultat, pensions = _calculer(simulateur, "auteur_dramatique", 1953, 21.0,
                                   67.0, enfants=3)
    assert "ircec_racd" in pensions
    attendu = 0.10 * sum(pensions[code].montant
                         for code in ("regime_general", *RAAP))
    assert _majoration(resultat) == pytest.approx(attendu, rel=1e-9)


def test_sans_trois_enfants_rien_n_est_majore(simulateur):
    """Deux enfants ne font rien : ni le RAAP ni le RACD n'ont de barème à deux."""
    resultat, _ = _calculer(simulateur, "auteur_dramatique", 1970, 21.0, 67.0,
                            enfants=2)
    assert _majoration(resultat) == 0.0


@pytest.mark.parametrize("statut", ["auteur_dramatique", "auteur_lyrique"])
def test_le_raap_des_auteurs_du_racd_et_du_racl_est_a_la_moitie_du_taux(
        simulateur, statut):
    """Une carrière entière depuis 2016 : chaque année, la moitié des points d'un
    artiste-auteur au même revenu — la moitié de la cotisation, au même prix —,
    aux arrondis près, au point jusqu'aux revenus de 2019, au centième ensuite.
    De 2016 à 2018, les 4 % se comparent à la montée en charge de tous, 5, 6 et 7 %."""
    artiste, auteur = (_parcours(simulateur, metier, 1994, 22.0, 64.0)
                       for metier in ("artiste_auteur", statut))
    entiers = _points(simulateur, artiste, "ircec_raap")
    moities = _points(simulateur, auteur, "ircec_raap_taux_amenage")
    assert not _points(simulateur, auteur, "ircec_raap")
    assert min(entiers) == 2016 and entiers.keys() == moities.keys()
    for annee, points in entiers.items():
        rapport = 0.04 / {2016: 0.05, 2017: 0.06, 2018: 0.07}.get(annee, 0.08)
        unite = 1.0 if annee < 2020 else 0.01
        assert abs(moities[annee] - rapport * points) <= (1 + rapport) / 2 * unite + 1e-9, annee


def test_avant_2016_le_raap_des_auteurs_n_est_pas_divise(simulateur):
    """Le II de l'article 2 date de la réforme de 2016 : une carrière qui la
    traverse garde les six points par an de la classe spéciale au RAAP, et ne
    divise que la suite."""
    auteur = _parcours(simulateur, "auteur_dramatique", 1975, 22.0, 64.0)
    avant = _points(simulateur, auteur, "ircec_raap")
    assert avant == pytest.approx({annee: 6.0 for annee in range(1997, 2016)})
    assert min(_points(simulateur, auteur, "ircec_raap_taux_amenage")) == 2016


def test_la_fiche_au_taux_amenage_emprunte_le_point_du_raap(simulateur):
    """Une fiche qui emprunte le barème du point (`points_de`) en prend le prix,
    la valeur de service et leur prolongement : lus sous son propre code, ils
    n'auraient trouvé aucune ligne, et la pension serait tombée à zéro sans rien
    dire."""
    _, artiste = _calculer(simulateur, "artiste_auteur", 1994, 22.0, 64.0)
    _, auteur = _calculer(simulateur, "auteur_lyrique", 1994, 22.0, 64.0)
    valeurs = {pension.detail.split(" × ")[1] for pension in (
        artiste["ircec_raap"], auteur["ircec_raap_taux_amenage"])}
    assert len(valeurs) == 1 and valeurs.pop().startswith("valeur de service")


def test_la_classe_speciale_sert_six_points_par_an_quel_que_soit_le_revenu(
        simulateur):
    """Né en 1960, entré en 1982 : trente-quatre années de classe spéciale, sur
    ses revenus de 1982 à 2015, soit 204 points — au revenu moyen comme au
    triple. Les revenus de 2016 achètent les leurs au prix du point."""
    for niveau in (1.0, 3.0):
        points = _points(simulateur, _parcours(
            simulateur, "artiste_auteur", 1960, 22.0, 64.0, niveau=niveau), "ircec_raap")
        assert sum(n for annee, n in points.items() if annee <= 2015) == 204, niveau
        assert points[2016] > 6, niveau


def test_la_classe_speciale_coute_ce_que_le_decret_de_l_exercice_fixe(
        simulateur):
    """Au compte notionnel, le montant de la classe : 876 F en 1984, la moitié
    de la classe A de 3 000 F en 2000, 448 € en 2015, 449 € en 2016 (décret
    n° 2015-1802) — quel que soit le revenu."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.regimes import ClassesCotisation

    classes = ClassesCotisation(RACINE_DONNEES)
    for annee, attendu in ((1984, 876 / 6.55957), (2000, 1500 / 6.55957),
                           (2015, 448.0), (2016, 449.0)):
        for revenu in (10_000.0, 90_000.0):
            montant, _ = classes.cotisation("ircec_raap", annee, revenu)
            assert montant == pytest.approx(attendu, abs=0.01), (annee, revenu)


# --- Qui cotisait où, de 1949 à 2003 ------------------------------------------
#
# L'artiste exerce une PROFESSION LIBÉRALE jusqu'au 31 décembre 1976 (loi
# n° 48-101 du 17 janvier 1948, article 6 : « homme de lettres, artiste ») : sa
# retraite de base est celle de la CNAVPL, que la loi n° 75-1348 remplace par
# le régime général au 1er janvier 1977. Le rapport du Sénat n° 111 (1975-1976)
# range à la CAVAR « les artistes peintres, sculpteurs, graveurs, illustrateurs
# et graphistes », à la CAVMU les compositeurs (décret n° 57-388 du 22 mars
# 1957) et les auteurs dramatiques et de films (« affiliés depuis 1960 »,
# rapport n° 123 ; décret n° 60-636 du 28 juin 1960), et les écrivains au
# régime général (décret n° 57-409 du 30 mars 1957), « privés de tout système
# de retraite complémentaire obligatoire ».
#
# Le RAAP naît en 1962 pour les deux sections (décret n° 62-420, article 1er),
# et les écrivains et les traducteurs n'y entrent qu'au 1er janvier 2004 (loi
# n° 2003-517, article 2 ; décret n° 2004-461, articles 11 et 13) : jusque-là
# L. 382-12 le réservait à qui entrait « dans le champ d'application de ces
# régimes tel qu'il était fixé antérieurement au 1er janvier 1977 ». Les
# photographes y étaient déjà, avec les illustrateurs (rapports du Sénat n° 1,
# 2002-2003, et de l'Assemblée nationale n° 703, 2003).
#
# Le RAAP et le RACL appellent le revenu de l'année d'AVANT : leurs deux premiers
# exercices, 1962, puis 2004 pour les écrivains, sont ceux des revenus de 1961 et
# de 2003, que l'affiliation date donc.

@pytest.mark.parametrize("statut,annee,attendus", [
    ("artiste_auteur", 1949, {"cnavpl"}),
    ("artiste_auteur", 1960, {"cnavpl"}),
    ("artiste_auteur", 1961, {"cnavpl", "ircec_raap"}),
    ("artiste_auteur", 1976, {"cnavpl", "ircec_raap"}),
    ("artiste_auteur", 1977, {"regime_general", "ircec_raap"}),
    ("auteur_lyrique", 1957, {"cnavpl"}),
    ("auteur_lyrique", 1960, {"cnavpl"}),
    ("auteur_lyrique", 1961, {"cnavpl", "ircec_raap", "ircec_racl"}),
    ("auteur_lyrique", 1976, {"cnavpl", "ircec_raap", "ircec_racl"}),
    ("auteur_lyrique", 1977, {"regime_general", "ircec_raap", "ircec_racl"}),
    ("auteur_dramatique", 1960, {"cnavpl"}),
    ("auteur_dramatique", 1961, {"cnavpl", "ircec_raap"}),
    ("auteur_dramatique", 1963, {"cnavpl", "ircec_raap"}),
    ("auteur_dramatique", 1964, {"cnavpl", "ircec_raap", "ircec_racd"}),
    ("auteur_dramatique", 1976, {"cnavpl", "ircec_raap", "ircec_racd"}),
    ("auteur_dramatique", 1977, {"regime_general", "ircec_raap", "ircec_racd"}),
    ("ecrivain", 1957, {"regime_general"}),
    ("ecrivain", 1976, {"regime_general"}),
    ("ecrivain", 2002, {"regime_general"}),
    ("ecrivain", 2003, {"regime_general", "ircec_raap"}),
    ("ecrivain", 2026, {"regime_general", "ircec_raap"}),
])
def test_chaque_metier_d_auteur_cotise_aux_regimes_de_son_epoque(
        simulateur, statut, annee, attendus):
    assert set(simulateur.affiliations.regimes(statut, annee)) == attendus


def test_avant_1977_l_artiste_acquiert_la_retraite_de_base_des_liberaux(simulateur):
    """Peintre né en 1950, installé en 1972, parti à soixante-cinq ans.

    De 1972 à 1976, vingt trimestres à la CNAVPL, « convertis en points à
    raison de cent points par trimestre » (D. 643-1) : 2 000 points, que
    l'IRCEC lui sert pour le compte de la Cnav (décret n° 77-222, article 7).
    Le modèle n'en comptait rien, et perdait aussi les vingt trimestres : la
    durée d'assurance, tous régimes réunis, gagne les cinq années.
    """
    _, pensions = _calculer(simulateur, "artiste_auteur", 1950, 22.0, 65.0)
    assert "2,000.00 points" in pensions["cnavpl"].detail
    _, seul = _calculer(simulateur, "artiste_auteur", 1955, 22.0, 65.0)
    assert "cnavpl" not in seul


@pytest.mark.parametrize("statut", ["artiste_auteur", "auteur_dramatique", "auteur_lyrique"])
def test_de_1962_a_1980_la_classe_d_office_vaut_aussi_six_points(simulateur, statut):
    """« L'assujetti qui […] n'a pas expressément opté pour une des classes de
    cotisations prévues ci-dessus est inscrit d'office dans la classe I »,
    « 6 points » (décret n° 62-420, article 2, JO du 13 avril 1962, p. 3829).
    Né le 1er janvier 1945, entré en 1965, parti le 1er janvier 2010 : ses
    revenus de 1965 à 2009, quarante-cinq exercices à six points, et plus rien à
    8 % du revenu avant 1981."""
    _, pensions = _calculer(simulateur, statut, 1945, 20.0, 65.0, jour_de_janvier=1)
    detail = pensions["ircec_raap"].detail
    assert "270.00 points" in detail, detail
    assert "rendement" not in detail, detail


def test_l_ecrivain_n_a_de_complementaire_que_depuis_2004(simulateur):
    """Né en 1960, entré en 1982 : treize classes spéciales, des exercices 2004 à
    2016, sur ses revenus de 2003 à 2015, soit 78 points, quand l'illustrateur en
    a trente-quatre, soit 204. La suite est la même."""
    _, ecrivain = _calculer(simulateur, "ecrivain", 1960, 22.0, 64.0)
    _, illustrateur = _calculer(simulateur, "artiste_auteur", 1960, 22.0, 64.0)
    siens, autres = (_points(simulateur, _parcours(
        simulateur, metier, 1960, 22.0, 64.0), "ircec_raap")
        for metier in ("ecrivain", "artiste_auteur"))
    assert siens == {annee: n for annee, n in autres.items() if annee >= 2003}
    assert sum(autres.values()) - sum(siens.values()) == 204 - 78
    assert ecrivain["regime_general"].montant == pytest.approx(
        illustrateur["regime_general"].montant, rel=1e-9)


@pytest.mark.parametrize("annee,francs", [
    # Décret n° 62-420, article 2 : « Classe I : 150 NF », jusqu'au décret
    # n° 69-251, dont le Journal officiel (23 mars 1969) n'est pas lu.
    (1962, 150), (1965, 150), (1968, 150),
    # Un décret par exercice, lus au Journal officiel : n° 72-426, 73-1088,
    # 74-296, 75-771, 76-292, 77-260, 78-608, 79-370 et 80-405 (classe I).
    (1972, 230), (1973, 248), (1974, 272), (1975, 340), (1976, 370),
    (1977, 412), (1978, 460), (1979, 540), (1980, 600),
    # Classe spéciale : n° 81-716, 82-673, 83-599, et 89-313 (17 mai 1989).
    (1981, 680), (1982, 774), (1983, 840), (1989, 1101),
])
def test_la_classe_d_office_coute_ce_que_dit_le_journal_officiel(annee, francs):
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.regimes import ClassesCotisation

    montant, _ = ClassesCotisation(RACINE_DONNEES).cotisation("ircec_raap", annee, 30_000.0)
    assert montant == pytest.approx(francs / 6.55957, abs=0.01)


# --- Le RACL à 5 % jusqu'aux droits de 2010 --------------------------------
#
# Décret n° 61-1304, article 3 : « 5 p. 100 des droits perçus pendant l'année
# précédente » de 1961 (fac-similé du JO du 6 décembre 1961) à la rédaction du
# 29 mai 2004 (LEGIARTI000006781615) ; « 6,5 % » depuis le 1er janvier 2012
# (décret n° 2011-2074, LEGIARTI000025102783). La cotisation de 2012 porte sur
# les droits de 2011 : le modèle, qui date la cotisation par l'année des
# droits, prend 5 % jusqu'aux droits de 2010 et 6,5 % depuis ceux de 2011.

@pytest.fixture(scope="module")
def compte(simulateur):
    from facade import ConstructeurCompte
    from retraite_notionnelle import Parametres

    return ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, Parametres())


def _racl_verse(compte, annee: int, droits: float) -> float:
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere(
        annee_naissance=1960, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=67,
        lignes=[AnneeCarriere(annee=annee, affiliation="auteur_lyrique",
                              trimestres_valides=4, revenu=droits)])
    return dict(compte.cotisation_annuelle(carriere, annee).par_regime)["ircec_racl"]


@pytest.mark.parametrize("annee,taux", [
    (1975, 0.05), (1990, 0.05), (2003, 0.05), (2010, 0.05),
    (2011, 0.065), (2013, 0.065), (2020, 0.065),
])
def test_le_racl_preleve_5_pour_cent_jusqu_aux_droits_de_2010(compte, annee, taux):
    """20 000 € de droits, sous le plafond : 1 000 € en 2010, 1 300 € en 2011."""
    assert _racl_verse(compte, annee, 20_000.0) == pytest.approx(20_000.0 * taux, rel=1e-9)


# --- Le coefficient d'anticipation d'avant 2014 ------------------------------
#
# Arrêté du 21 novembre 2013 (JORFARTI000028254004), annexes des trois
# règlements, colonne « COEFFICIENT ACTUEL », par trimestre d'anticipation
# avant soixante-cinq ans : RAAP « 20 25 % […] 4 5 % […] 1 5 % » ; RACL et
# RACD « 20 30 % […] 4 6 % […] 1 6 % ». Un à quatre trimestres font une année,
# et la durée d'assurance n'y change rien : la colonne n'a qu'une entrée.

def _coefficient(pension) -> float:
    detail = pension.detail
    if "coefficient d'anticipation" not in detail:
        return 1.0
    return float(detail.split("coefficient d'anticipation ")[1].split()[0])


@pytest.mark.parametrize("statut,regime,attendu", [
    ("artiste_auteur", "ircec_raap", 0.75),
    ("auteur_dramatique", "ircec_racd", 0.70),
    ("auteur_lyrique", "ircec_racl", 0.70),
])
def test_avant_2014_soixante_ans_et_carriere_complete_minorent_quand_meme(
        simulateur, statut, regime, attendu):
    """Né en 1948, de 20 à 60 ans, départ en 2008 : vingt trimestres
    d'anticipation, 25 % au RAAP, 30 % au RACD et au RACL, malgré les
    160 trimestres de la génération."""
    _, pensions = _calculer(simulateur, statut, 1948, 20.0, 60.0)
    assert _coefficient(pensions[regime]) == pytest.approx(attendu, abs=1e-9)


@pytest.mark.parametrize("statut,regime,attendu", [
    ("artiste_auteur", "ircec_raap", 0.90),
    ("auteur_dramatique", "ircec_racd", 0.88),
    ("auteur_lyrique", "ircec_racl", 0.88),
])
def test_avant_2014_une_annee_entamee_compte_entiere(simulateur, statut, regime, attendu):
    """Né en 1949, départ à 63 ans et 9 mois en 2012 : cinq trimestres avant
    65 ans, deux blocs, 10 % au RAAP, 12 % au RACD et au RACL."""
    _, pensions = _calculer(simulateur, statut, 1949, 20.0, 63.75)
    assert _coefficient(pensions[regime]) == pytest.approx(attendu, abs=1e-9)


@pytest.mark.parametrize("statut,regime", [
    ("artiste_auteur", "ircec_raap"),
    ("auteur_dramatique", "ircec_racd"),
    ("auteur_lyrique", "ircec_racl"),
])
def test_avant_2014_soixante_cinq_ans_ne_minore_rien(simulateur, statut, regime):
    _, pensions = _calculer(simulateur, statut, 1946, 20.0, 65.0)
    assert _coefficient(pensions[regime]) == 1.0


@pytest.mark.parametrize("statut,regime", [
    ("artiste_auteur", "ircec_raap"),
    ("auteur_dramatique", "ircec_racd"),
    ("auteur_lyrique", "ircec_racl"),
])
def test_avant_2014_l_inapte_part_sans_coefficient_a_soixante_ans(simulateur, statut, regime):
    """« âgé d'au moins 65 ans ou d'au moins 60 ans en cas d'inaptitude au
    travail » (ancien article 20 du RACD, cité par l'arrêté de 2013)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1948, sexe="H",
        metiers=[Metier(affiliation=statut, age_debut=30.0, niveau_salaire=1.0)],
        age_liquidation=60.0, macro=simulateur.macro,
        invalidite={"pension": None, "inaptitude": True, "radiation": None},
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pensions = {p.regime: p for p in resultat.pensions_par_regime}
    assert _coefficient(pensions[regime]) == 1.0


# --- L'âge minimum d'avant 2014 : soixante ans --------------------------------
#
# L'annexe des trois règlements dans l'arrêté du 21 novembre 2013
# (JORFARTI000028254004), colonne « COEFFICIENT ACTUEL » : « Age minimum de
# liquidation 60 », « Age normal de liquidation 65 », quelle que soit la
# génération ; l'âge légal de la génération n'arrive qu'avec les colonnes
# 1953, 1954 et 1955, au 1er janvier 2014. Né en 1952, l'âge légal est de
# 60 ans et 9 mois : la période d'avant 2014 ouvre pourtant à soixante ans.

@pytest.mark.parametrize("statut,regime", [
    ("artiste_auteur", "ircec_raap"),
    ("auteur_dramatique", "ircec_racd"),
    ("auteur_lyrique", "ircec_racl"),
])
def test_avant_2014_l_age_minimum_est_soixante_ans_pour_toute_generation(
        simulateur, statut, regime):
    from facade import ouvrir
    carriere = Carriere.depuis_parcours(
        annee_naissance=1952, sexe="H",
        metiers=[Metier(affiliation=statut, age_debut=25.0, niveau_salaire=1.0)],
        age_liquidation=60.0, macro=simulateur.macro,
    )
    periode = simulateur.catalogue[regime].a_la_date("2012-06-01")
    assert ouvrir.age_ouverture(simulateur.scenario_actuel, periode, carriere) \
        == pytest.approx(60.0)
    # Depuis 2014, l'âge de L. 161-17-2 : 62 ans pour 1955.
    apres = simulateur.catalogue[regime].a_la_date("2017-06-01")
    carriere_1955 = Carriere.depuis_parcours(
        annee_naissance=1955, sexe="H",
        metiers=[Metier(affiliation=statut, age_debut=25.0, niveau_salaire=1.0)],
        age_liquidation=62.0, macro=simulateur.macro,
    )
    assert ouvrir.age_ouverture(simulateur.scenario_actuel, apres, carriere_1955) \
        == pytest.approx(62.0)


# --- L'inapte du RACL, de 2014 à mai 2025 -------------------------------------
#
# Règlement du RACL, article 21, a), rédaction de l'arrêté du 21 novembre 2013
# (JORFARTI000028254004) : « A taux plein sans application de coefficient de
# minoration : […] à partir de l'âge prévu à l'article L. 161-17-2 du code de la
# sécurité sociale, lorsque l'adhérent a été reconnu inapte au travail par le
# régime général des travailleurs salariés. » L'âge légal de la génération :
# 62 ans pour 1955, 61 ans et 2 mois pour 1953.

@pytest.mark.parametrize("naissance,age", [(1955, 62.0), (1953, 61.5)])
def test_de_2014_a_2025_l_inapte_du_racl_part_sans_coefficient_a_l_age_legal(
        simulateur, naissance, age):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="auteur_lyrique", age_debut=25.0, niveau_salaire=1.0)],
        age_liquidation=age, macro=simulateur.macro,
        invalidite={"pension": None, "inaptitude": True, "radiation": None},
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pensions = {p.regime: p for p in resultat.pensions_par_regime}
    assert _coefficient(pensions["ircec_racl"]) == 1.0


def test_de_2014_a_2025_le_racl_minore_qui_n_est_pas_inapte(simulateur):
    """Le même départ à 62 ans sans inaptitude : 5 % par année manquante
    jusqu'à soixante-sept ans, 25 %."""
    _, pensions = _calculer(simulateur, "auteur_lyrique", 1955, 25.0, 62.0)
    assert _coefficient(pensions["ircec_racl"]) == pytest.approx(0.75)


# --- Le seuil d'affiliation du RAAP, depuis les revenus de 2016 --------------
#
# Décret n° 62-420, article 2, I (décret n° 2015-1877, en vigueur au 1er janvier
# 2016) : « Seules sont tenues de cotiser les personnes […] qui, au cours de la
# dernière année civile, ont tiré de leur activité un revenu […] d'un montant au
# moins égal à 900 fois la valeur horaire brute du salaire minimum de croissance
# en vigueur le 1er janvier de l'année civile considérée. » Le règlement
# (arrêté du 13 juillet 2017, article 20) : « Les personnes dont les revenus ne
# dépassent pas ce seuil sont exonérées du paiement de la cotisation ». Les
# guides de la caisse le chiffrent : 10 692 € sur les revenus de 2025
# (900 × 11,88 €), 9 135 € sur ceux de 2020 ; 8 703 € en 2016 (900 × 9,67 €).

def _raap_verse(compte, annee: int, revenu: float, statut: str = "artiste_auteur",
                regime: str = "ircec_raap") -> float:
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere(
        annee_naissance=1980, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=67,
        lignes=[AnneeCarriere(annee=annee, affiliation=statut,
                              trimestres_valides=4, revenu=revenu)])
    return dict(compte.cotisation_annuelle(carriere, annee).par_regime).get(regime, 0.0)


@pytest.mark.parametrize("annee,seuil,taux", [
    (2016, 8_703.0, 0.05), (2020, 9_135.0, 0.08), (2025, 10_692.0, 0.08),
])
def test_sous_le_seuil_d_affiliation_le_raap_ne_preleve_rien(compte, annee, seuil, taux):
    """Juste sous le seuil, rien ; juste au-dessus, le taux sur TOUT le revenu,
    et non sur ce qui dépasse le seuil."""
    assert _raap_verse(compte, annee, seuil - 10.0) == 0.0
    assert _raap_verse(compte, annee, seuil + 10.0) == pytest.approx(
        (seuil + 10.0) * taux, rel=1e-9)


def test_le_seuil_vaut_aussi_pour_le_taux_amenage(compte):
    """Le seuil tient à la personne : l'auteur lyrique sous 10 692 € en 2025 ne
    cotise pas davantage au RAAP à 4 %."""
    regime = "ircec_raap_taux_amenage"
    assert _raap_verse(compte, 2025, 10_600.0, "auteur_lyrique", regime) == 0.0
    assert _raap_verse(compte, 2025, 10_800.0, "auteur_lyrique", regime) == pytest.approx(
        10_800.0 * 0.04, rel=1e-9)


def test_avant_2016_la_classe_speciale_reste_due_sans_seuil(compte):
    """Aucun seuil sur les revenus d'avant 2016 : ceux de 2014 doivent la classe
    spéciale de 2015, 448 €, et ceux de 2015 celle de 2016, 449 €, même à 5 000 €."""
    assert _raap_verse(compte, 2014, 5_000.0) == pytest.approx(448.0, abs=0.01)
    assert _raap_verse(compte, 2015, 5_000.0) == pytest.approx(449.0, abs=0.01)


def _pensions_d_une_annee(simulateur, annee: int, revenu: float) -> dict:
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere(
        annee_naissance=1960, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=67,
        lignes=[AnneeCarriere(annee=annee, affiliation="artiste_auteur",
                              trimestres_valides=4, revenu=revenu)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {p.regime: p for p in resultat.pensions_par_regime}


def test_sous_le_seuil_d_affiliation_le_raap_n_ouvre_aucun_point(simulateur):
    """Une seule année, 2025 : 10 600 € n'ouvrent aucun point au RAAP,
    10 800 € en ouvrent."""
    sous = _pensions_d_une_annee(simulateur, 2025, 10_600.0)
    dessus = _pensions_d_une_annee(simulateur, 2025, 10_800.0)
    assert sous.get("ircec_raap") is None or sous["ircec_raap"].montant == 0.0
    assert dessus["ircec_raap"].montant > 0.0


def test_un_artiste_auteur_a_un_cinquieme_du_salaire_moyen_n_a_aucun_raap(simulateur):
    """Le cas 1 de la sonde : né en 1994, artiste-auteur de 22 à 64 ans au
    cinquième du salaire moyen, sous le seuil chaque année depuis 2016."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1994, sexe="H",
        metiers=[Metier(affiliation="artiste_auteur", age_debut=22.0,
                        niveau_salaire=0.20)],
        age_liquidation=64.0, macro=simulateur.macro,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    raap = [p for p in resultat.pensions_par_regime if p.regime == "ircec_raap"]
    assert not raap or raap[0].montant == 0.0


def test_le_seuil_lit_tout_le_revenu_artistique_de_l_annee(compte):
    """Le seuil tient à la personne : 6 000 € d'arts graphiques et 6 000 € de
    droits de la SACEM en 2025 font 12 000 €, au-dessus des 10 692 € ; chaque
    part cotise à son taux, 8 % et 4 %."""
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

    carriere = Carriere(
        annee_naissance=1980, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=67,
        lignes=[AnneeCarriere(annee=2025, affiliation="artiste_auteur",
                              trimestres_valides=4, revenu=6_000.0),
                AnneeCarriere(annee=2025, affiliation="auteur_lyrique",
                              trimestres_valides=0, revenu=6_000.0)])
    verse = dict(compte.cotisation_annuelle(carriere, 2025).par_regime)
    assert verse.get("ircec_raap", 0.0) == pytest.approx(6_000.0 * 0.08, rel=1e-9)
    assert verse.get("ircec_raap_taux_amenage", 0.0) == pytest.approx(6_000.0 * 0.04, rel=1e-9)


def test_le_seuil_est_atteint_a_l_egalite(compte):
    """« au moins égal à 900 fois » : 10 692 € en 2025 cotisent."""
    assert _raap_verse(compte, 2025, 10_692.0) == pytest.approx(10_692.0 * 0.08, rel=1e-9)


# ---------------------------------------------------------------------------
# Les minima de points (fiche ``versement_unique_ircec``), depuis 2014.
#
# Arrêté du 21 novembre 2013 (JORFARTI000028254004), annexe : au RAAP, la
# liquidation demande « au moins 30 points » (article 27), et le « versement
# forfaitaire unique au bénéfice de l'adhérent » « se substitue à la pension »
# (article 32) ; quinze annuités, au guide de la caisse (« points × valeur du
# point × 15 »). Au RACL, sous 850 points, « un versement forfaitaire unique et
# définitif égal à quinze fois le montant annuel de la prestation lui est
# versé sauf s'il demande expressément à bénéficier du versement de la
# retraite » (article 23) : le modèle ne prête à l'adhérent aucune demande.
# ---------------------------------------------------------------------------

def _verser(simulateur, naissance: int, age: float, pensions, points: dict):
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

    from facade import completer

    carriere = simulateur.carriere_releve(
        annee_naissance=naissance, sexe="H", age_liquidation=age, jour_naissance=15,
        releve=[LigneRelevee(annee=naissance + 25, affiliation="artiste_auteur",
                             revenu=20_000.0)])
    completer.verser_en_capital(simulateur.scenario_actuel, carriere, pensions, [], points)
    return pensions


def _pension(regime: str, montant: float):
    from retraite_notionnelle.donnees.chargement import Fiabilite
    from retraite_notionnelle.types_du_pont.droit import PensionRegime

    return PensionRegime(regime, montant, "points", "", Fiabilite.HAUTE)


def test_sous_30_points_le_raap_est_verse_en_quinze_annuites(simulateur):
    """24 points au départ de 2026, 9,75 € le point (guide 2026) : au texte,
    24 × 9,75 × 15 = 3 510 € une fois, et aucune pension."""
    raap, = _verser(simulateur, 1962, 64.0, [_pension("ircec_raap", 24 * 9.75)],
                    {"ircec_raap": 24.0})
    assert raap.capital == pytest.approx(3_510.0)
    assert "versement forfaitaire unique" in raap.detail


def test_le_capital_du_raap_suit_la_formule_du_guide_sans_minoration(simulateur):
    """« points × valeur du point × 15 » : la minoration de la pension n'entre
    pas dans le versement, 3 510 € pour 24 points, la pension fût-elle minorée
    de 10 %."""
    raap, = _verser(simulateur, 1962, 64.0, [_pension("ircec_raap", 24 * 9.75 * 0.9)],
                    {"ircec_raap": 24.0})
    assert raap.capital == pytest.approx(3_510.0)


def test_les_points_du_raap_aux_deux_taux_se_comptent_ensemble(simulateur):
    """Vingt points au taux plein et quinze au taux aménagé : trente-cinq
    points du même régime, la pension est servie."""
    pensions = _verser(simulateur, 1962, 64.0,
                       [_pension("ircec_raap", 20 * 9.75),
                        _pension("ircec_raap_taux_amenage", 15 * 9.75)],
                       {"ircec_raap": 20.0, "ircec_raap_taux_amenage": 15.0})
    assert [p.capital for p in pensions] == [None, None]


def test_trente_points_liquident_le_raap(simulateur):
    """« au moins 30 points » : trente points ouvrent la pension."""
    raap, = _verser(simulateur, 1962, 64.0, [_pension("ircec_raap", 30 * 9.75)],
                    {"ircec_raap": 30.0})
    assert raap.capital is None


def test_sous_850_points_le_racl_est_verse_en_quinze_annuites(simulateur):
    """800 points du RACL, 494,40 € par an à 0,618 € : 7 416 € une fois."""
    racl, = _verser(simulateur, 1962, 64.0, [_pension("ircec_racl", 800 * 0.618)],
                    {"ircec_racl": 800.0})
    assert racl.capital == pytest.approx(15 * 800 * 0.618)


def test_850_points_liquident_le_racl(simulateur):
    """« un total de points inférieur à 850 » : 850 points servent la pension."""
    racl, = _verser(simulateur, 1962, 64.0, [_pension("ircec_racl", 850 * 0.618)],
                    {"ircec_racl": 850.0})
    assert racl.capital is None


def test_avant_2014_aucun_minimum_de_points_n_est_lu(simulateur):
    """Les règlements d'avant 2014 ne sont qu'au Bulletin officiel : le seuil
    n'en est pas lu, et la pension de 2012 reste servie."""
    raap, racl = _verser(simulateur, 1948, 64.0,
                         [_pension("ircec_raap", 24 * 8.0), _pension("ircec_racl", 100.0)],
                         {"ircec_raap": 24.0, "ircec_racl": 160.0})
    assert (raap.capital, racl.capital) == (None, None)


def test_quatre_ans_d_artiste_auteur_ne_laissent_qu_un_capital(simulateur):
    """Le cas 2 de la sonde, de bout en bout : né en 1960, artiste-auteur de
    1982 à 1985, salarié ensuite, parti en 2024."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="H",
        metiers=[Metier(affiliation="artiste_auteur", age_debut=22.0, niveau_salaire=1.0),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=26.0,
                        niveau_salaire=1.0)],
        age_liquidation=64.0, macro=simulateur.macro,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    raap, = [p for p in resultat.pensions_par_regime if p.regime == "ircec_raap"]
    assert raap.montant > 0.0
    assert raap.capital == pytest.approx(15 * raap.montant)


@pytest.mark.parametrize("naissance", [1960, 1980])
def test_quarante_ans_d_auteur_lyrique_passent_850_points(simulateur, naissance):
    """À trois salaires moyens pendant quarante ans, le RACL reste une rente, pour
    un départ de 2025 comme pour un départ de 2045, dont les derniers points
    s'achètent au prix prolongé."""
    parcours = ("auteur_lyrique", naissance, 25.0, 65.0)
    points = _points(simulateur, _parcours(simulateur, *parcours, niveau=3.0), "ircec_racl")
    assert sum(points.values()) > 850
    _, pensions = _calculer(simulateur, *parcours, niveau=3.0)
    assert pensions["ircec_racl"].montant > 1_000.0
    assert pensions["ircec_racl"].capital is None


def test_les_points_de_classe_et_les_points_achetes_se_comptent_ensemble(simulateur):
    """Né en 1962, artiste-auteur de 50 à 62 ans à la moitié du salaire moyen,
    parti à 64 ans : 24 points de classe spéciale, sous les trente qu'il faut,
    mais bien davantage avec ceux que ses revenus achètent depuis 2016 : la
    pension est une rente."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H",
        metiers=[Metier(affiliation="artiste_auteur", age_debut=50.0, niveau_salaire=0.5),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=62.0,
                        niveau_salaire=0.5)],
        age_liquidation=64.0, macro=simulateur.macro,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    raap, = [p for p in resultat.pensions_par_regime if p.regime == "ircec_raap"]
    points = _points(simulateur, carriere, "ircec_raap")
    assert sum(n for annee, n in points.items() if annee <= 2015) < 30 < sum(points.values())
    assert raap.capital is None


# --- L'assuré handicapé, sans coefficient depuis le 3 mai 2024 ----------------
#
# Arrêté du 17 avril 2024 (JORFARTI000049490796, JO du 2 mai) : les trois
# règlements servent « à taux plein sans application de coefficients de
# minoration » « à partir de l'âge prévu à l'article L. 351-1-3 du code de la
# sécurité sociale, pour les assurés handicapés, dès lors que la pension du
# régime de base des travailleurs salariés est liquidée » (RAAP, article 27, a ;
# RACD, article 21, II ; RACL, article 21, a). Né le 1er juin 1966, handicapé
# depuis ses vingt-quatre ans, parti au titre du handicap au régime général.

def _handicape(simulateur, statut: str, naissance: int, age: float):
    carriere = Carriere.depuis_parcours(
        naissance, "H", [Metier(statut, 22.0, 1.0)], age, simulateur.macro,
        mois_naissance=6, jour_naissance=1,
        invalidite={"pension": None, "inaptitude": False, "radiation": None,
                    "handicap": 24.0})
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.motif_ouverture == "handicap"
    return {p.regime: p for p in resultat.pensions_par_regime}


@pytest.mark.parametrize("statut,regimes", [
    ("auteur_lyrique", ("ircec_racl", "ircec_raap", "ircec_raap_taux_amenage")),
    ("auteur_dramatique", ("ircec_racd", "ircec_raap", "ircec_raap_taux_amenage")),
    ("artiste_auteur", ("ircec_raap",)),
])
def test_depuis_mai_2024_l_assure_handicape_part_sans_coefficient(simulateur, statut, regimes):
    """Parti en juillet 2024, à 58 ans et un mois : le RACL le minorait de
    45 %, le RAAP et le RACD de 25 %."""
    pensions = _handicape(simulateur, statut, 1966, 58.0 + 1 / 12)
    for regime in regimes:
        assert _coefficient(pensions[regime]) == 1.0, regime


def test_avant_mai_2024_l_assure_handicape_garde_le_coefficient(simulateur):
    """Le même parti en avril 2024, à 57 ans et 10 mois, avant l'arrêté : le
    RACL à 5 % par année manquante jusqu'à 67 ans, dix années entamées, 0,50."""
    pensions = _handicape(simulateur, "auteur_lyrique", 1966, 57.0 + 10 / 12)
    assert _coefficient(pensions["ircec_racl"]) == pytest.approx(0.50)
    assert _coefficient(pensions["ircec_raap"]) == pytest.approx(0.75)
