"""La retraite des surveillants de prison, avant et après la loi n° 96-452 du 28 mai 1996.

Son article 24 leur donne ce que la loi n° 57-444 donnait aux policiers depuis 1957 : le départ
sur demande à cinq ans de leur limite d'âge, après vingt-cinq ans dans le corps, et la
bonification du cinquième ; et il abaisse en échange cette limite, de soixante à cinquante-cinq
ans, par un an d'âge et une annuité de bonification chaque année de 1996 à 2000. Avant, le
surveillant est un fonctionnaire de la catégorie active : sa pension s'ouvre à cinquante-cinq
ans, après quinze ans de services actifs, et il sert jusqu'à soixante.

Le moteur leur servait les dates de la police depuis 1957. Fiches
``services_des_emplois_classes``, ``limite_age_fonction_publique``,
``prolongation_activite_categorie_active`` et
``bonification_cinquieme_surveillance_penitentiaire``.
"""

from __future__ import annotations

import pytest

from facade import Carriere, Simulateur, limite_age, ouvrir, releve
from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.chronologie import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier

SURVEILLANT = "fonctionnaire_etat_super_actif"
POLICIER = "policier"
ETAT = "fonction_publique_etat"
FICHE = "bonification_cinquieme_surveillance_penitentiaire"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur: Simulateur, naissance: int, entree: float, depart: float, *,
              mois: int = 1, statut: str = SURVEILLANT, sexe: str = "H", **autres) -> Carriere:
    """Un agent né le 15 du mois, entré dans le corps à cet âge, et qui n'en sort qu'au départ :
    sa pension prend effet le 1er du mois suivant."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=sexe, mois_naissance=mois, jour_naissance=15,
        metiers=[Metier(statut, entree)], age_liquidation=depart, macro=simulateur.macro,
        part_primes=0.15, **autres)


def _droit(simulateur: Simulateur, carriere: Carriere):
    """Le classement qui ouvre la pension, et son âge."""
    periode = simulateur.catalogue[ETAT].a_la_date(date_d_effet(carriere))
    ouvert = ouvrir.derogation_active(simulateur.scenario_actuel, periode, carriere)
    return None if ouvert is None else (ouvert.classement, ouvert.age_ouverture)


def _emplois(simulateur: Simulateur, carriere: Carriere) -> list[tuple[str, int]]:
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    return [(emploi.fiche, emploi.services) for emploi in durees.emplois]



# -- la limite d'âge --------------------------------------------------------------------

@pytest.mark.parametrize("annee, mois, limite", [
    (1935, 6, 60.0),
    # Cinquante-neuf ans et neuf mois le 1er janvier 1996, où la limite passe à cinquante-neuf.
    (1936, 3, 59.75),
    (1937, 6, 59.0),
    # Cinquante-huit ans en juin 1996, sous une limite de cinquante-neuf ; passés depuis six mois
    # quand elle est à cinquante-huit.
    (1938, 6, 58.5),
    (1939, 6, 58.0),
    (1941, 6, 57.0),
    (1943, 6, 56.0),
    (1944, 6, 55.5),
    (1945, 6, 55.0),
    (1965, 6, 57.0),
])
def test_la_limite_d_age_descend_d_un_an_par_an_de_1996_a_2000(simulateur, annee, mois, limite):
    """« cinquante-neuf ans du 1er janvier au 31 décembre 1996 ; cinquante-huit ans […] 1997 ;
    cinquante-sept ans […] 1998 ; cinquante-six ans […] 1999 » (loi n° 96-452, article 24, III),
    puis cinquante-cinq (I) ; soixante ans avant : la loi « abaisse la limite d'âge […] de 60 à
    55 ans » (Sénat, rapport n° 204, 1995-1996)."""
    lue = limite_age.radiation(simulateur.scenario_actuel,
                               _carriere(simulateur, annee, 22.0, 64.0, mois=mois))
    assert (lue.classe, lue.limite) == ("surveillance_penitentiaire", limite)


def test_le_policier_garde_ses_cinquante_cinq_ans(simulateur):
    lue = limite_age.radiation(simulateur.scenario_actuel, _carriere(
        simulateur, 1935, 22.0, 64.0, mois=6, statut=POLICIER))
    assert (lue.classe, lue.limite, lue.age) == ("police", 55.0, 55.0)


@pytest.mark.parametrize("annee, age, reculs", [
    (1933, 62.0, [limite_age.PROLONGATION_ACTIVE]),
    (1937, 59.0, []),
    (1945, 55.0, []),
    (1949, 57.5, [limite_age.CARRIERE_INCOMPLETE]),
])
def test_la_prolongation_de_deux_ans_finit_avec_la_loi_de_1996(simulateur, annee, age, reculs):
    """Les surveillants avaient, comme tout fonctionnaire de la catégorie active, les deux ans du
    « décret du 18 décembre 1948 relatif aux agents classés en service actif » (réponse du garde
    des Sceaux, JO Sénat du 22 février 1996, p. 419). La loi appliquée, « l'impossibilité de
    toute autre prolongation d'activité » que celle des enfants (JO Sénat du 22 octobre 1998,
    p. 3374) dure jusqu'à la loi du 21 août 2003 et ses dix trimestres pour carrière
    incomplète."""
    lue = limite_age.radiation(simulateur.scenario_actuel,
                               _carriere(simulateur, annee, 25.0, 64.0, mois=6))
    assert (lue.age, [recul.nom for recul in lue.reculs]) == (age, reculs)


# -- l'âge où la pension s'ouvre --------------------------------------------------------

@pytest.mark.parametrize("depart, attendu", [
    (50.0, ("active", 55.0)),          # février 1995
    (50.0 + 10 / 12, ("active", 55.0)),  # décembre 1995
    (50.0 + 11 / 12, ("super_active", 54.0)),  # janvier 1996
    (51.0, ("super_active", 54.0)),
    (52.0, ("super_active", 53.0)),
    (53.0, ("super_active", 52.0)),
    (54.0, ("super_active", 51.0)),
    (55.0, ("super_active", 50.0)),    # février 2000
])
def test_l_age_minore_suit_la_limite_d_age_de_l_annee(simulateur, depart, attendu):
    """« s'ils justifient de vingt-cinq années de services effectifs en position d'activité dans
    ces corps […] et s'ils se trouvent […] à moins de cinq ans de la limite d'âge de leur corps
    prévue au I du présent article, ou au III pendant la période transitoire » : né en janvier
    1945, entré à vingt-deux ans, le surveillant a vingt-cinq ans de corps en 1992."""
    assert _droit(simulateur, _carriere(simulateur, 1945, 22.0, depart)) == attendu


def test_avant_1996_quinze_ans_de_prison_ouvrent_la_pension_a_cinquante_cinq_ans(simulateur):
    """« s'ils ont accompli au moins quinze ans de services actifs ou de la catégorie B, l'âge de
    cinquante-cinq ans » (L. 24, I, 1°) ; les emplois de la surveillance y sont rangés : la loi
    n° 85-1403, article 76, leur diffère une part de la pension, « si les emplois sont rangés dans
    la catégorie B, jusqu'à l'âge de cinquante-cinq ans »."""
    assert _droit(simulateur, _carriere(simulateur, 1935, 40.0, 55.0)) == ("active", 55.0)
    assert _droit(simulateur, _carriere(simulateur, 1935, 41.0, 55.0)) is None


@pytest.mark.parametrize("naissance, attendu", [
    (1905, ("active", 55.0)), (1906, ("active", 55.0)), (1907, ("super_active", 50.0))])
def test_le_policier_n_a_l_age_minore_que_depuis_1957(simulateur, naissance, attendu):
    """La loi n° 57-444 du 8 avril 1957 le lui ouvre ; parti à cinquante ans en février 1955,
    1956 ou 1957, il a vingt-huit ans de police."""
    assert _droit(simulateur, _carriere(
        simulateur, naissance, 22.0, 50.0, statut=POLICIER)) == attendu


# -- la bonification du cinquième ---------------------------------------------------------

@pytest.mark.parametrize("naissance, entree, depart, trimestres", [
    (1940, 22.0, 55.0, None),  # février 1995 : aucune
    (1940, 22.0, 56.0, 4),     # février 1996
    (1940, 22.0, 57.0, 8),
    (1941, 22.0, 57.0, 12),
    (1943, 22.0, 56.0, 16),
    (1945, 22.0, 55.0, 20),
    # Entré à quarante et un ans, radié à la limite de cinquante-six : quinze ans, trois annuités.
    (1943, 41.0, 56.0, 12),
])
def test_la_bonification_monte_d_une_annuite_par_an(
        simulateur, naissance, entree, depart, trimestres):
    """« Pendant la période transitoire, la bonification précitée ne peut être supérieure à : une
    annuité pour les pensions prenant effet en 1996 ; deux […] 1997 ; trois […] 1998 ; quatre
    annuités pour les pensions prenant effet en 1999 » (article 24, IV), puis cinq (II)."""
    attendu = [] if trimestres is None else [(FICHE, trimestres)]
    assert _emplois(simulateur, _carriere(simulateur, naissance, entree, depart)) == attendu


@pytest.mark.parametrize("quitte, trimestres", [(51.0, None), (53.0, 20)])
def test_l_age_minore_se_lit_en_quittant_le_corps(simulateur, quitte, trimestres):
    """Né en janvier 1946 et entré à vingt-deux ans, il passe au privé et ne prend sa pension qu'à
    soixante-deux ans, en 2008. À cinquante et un ans, en 1997, il est à sept ans de la limite de
    l'année, cinquante-huit ; à cinquante-trois ans, en 1999, à trois ans de la sienne,
    cinquante-six."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1946, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier(SURVEILLANT, 22.0), Metier("salarie_prive_non_cadre", quitte)],
        age_liquidation=62.0, macro=simulateur.macro, part_primes=0.15)
    attendu = [] if trimestres is None else [(FICHE, trimestres)]
    assert _emplois(simulateur, carriere) == attendu


@pytest.mark.parametrize("statut, naissance, mois, quitte, liquidation, ouverture", [
    (SURVEILLANT, 1943, 6, 50.0, 57.0, (1998, 6)),
    (SURVEILLANT, 1945, 6, 50.0, 57.0, (2000, 6)),
    (SURVEILLANT, 1942, 1, 50.0, 60.0, (1997, 1)),
    (POLICIER, 1905, 1, 50.0, 60.0, (1960, 1)),
])
def test_qui_a_quitte_le_corps_avant_la_loi_n_en_a_rien(
        simulateur, statut, naissance, mois, quitte, liquidation, ouverture):
    """L'âge minoré et la bonification vont à qui est « admis à la retraite sur sa demande » sous la
    loi : le surveillant parti au privé avant 1996, le policier parti avant 1957 ont l'âge de la
    catégorie active, cinquante-cinq ans, et leurs seuls services, quand même leur pension commence
    après elle."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=mois, jour_naissance=15,
        metiers=[Metier(statut, 22.0), Metier("salarie_prive_non_cadre", quitte)],
        age_liquidation=liquidation, macro=simulateur.macro, part_primes=0.15)
    periode = simulateur.catalogue[ETAT].a_la_date(date_d_effet(carriere))
    assert _droit(simulateur, carriere) == ("active", 55.0)
    assert DateMois.depuis_rang(ouvrir.mois_ouverture_des_droits(
        simulateur.scenario_actuel, periode, carriere)) == DateMois(*ouverture)
    assert _emplois(simulateur, carriere) == []


@pytest.mark.parametrize("statut, trimestres", [(SURVEILLANT, 20), (POLICIER, 8)])
def test_les_services_d_apres_la_limite_n_y_comptent_pas_sans_la_reduire(
        simulateur, statut, trimestres):
    """« Les services accomplis au-delà de la limite d'âge ne sont pas pris en compte pour le
    calcul de la bonification » (article 24, II) : né en 1955, le surveillant atteint la sienne,
    cinquante-cinq ans, en janvier 2010 avec trente ans de corps, le cinquième en fait six, et
    cinq annuités lui restent quand il part à soixante ans. Celle du policier est « réduite à
    concurrence de la durée des services accomplis au-delà de cinquante-sept ans » (loi
    n° 57-444, article 1er) : deux annuités."""
    carriere = _carriere(simulateur, 1955, 25.0, 60.0, statut=statut)
    assert [services for _, services in _emplois(simulateur, carriere)] == [trimestres]


def test_le_recul_pour_enfants_n_ajoute_rien_a_la_bonification(simulateur):
    """« Les années effectuées au-delà de la limite d'âge ne sont toutefois pas prises en compte
    dans le calcul de la bonification » (JO Sénat du 22 octobre 1998, p. 3374), celles que le
    recul pour enfants ajoute comme les autres : entré à trente-cinq ans, le surveillant a vingt
    ans de corps à cinquante-cinq ans, en janvier 2000, et quatre annuités, qu'il parte ce jour-là
    ou un an après."""
    enfants = {"nombre_enfants": 3,
               "naissances_enfants": ("1985-03-01", "1987-03-01", "1989-03-01")}
    for depart in (55.0, 56.0):
        carriere = _carriere(simulateur, 1945, 35.0, depart, **enfants)
        assert _emplois(simulateur, carriere) == [(FICHE, 16)], depart
