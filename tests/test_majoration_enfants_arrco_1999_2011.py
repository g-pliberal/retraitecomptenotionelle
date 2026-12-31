"""La majoration pour enfants de l'Arrco des pensions prises de 1999 à 2011, et
celle des enfants à charge de l'Agirc de 2012 à 2018, par le guide réglementaire
de la caisse (action 153, étape 2).

Le guide réglementaire de l'Agirc et de l'Arrco, titre X, « Paiement des
allocations », mis à jour le 10 mars 2016, dit comment elles se calculent :

* **Trois enfants élevés, points d'après 1998** : 5 %, « sur les droits de base du
  participant, sans tenir compte du coefficient d'anticipation dont ces droits ont
  pu être affectés » (X.4.2.2.2, a) ;
* **Les anciens règlements, points d'avant 1999** : « sur les droits de base de
  l'ancien salarié, sans tenir compte des coefficients d'anticipation ou
  d'ajournement » (X.4.2.3.2, a), pour les seuls enfants « nés avant le 1er janvier
  1999, ou élevés pendant neuf ans (avant 16 ans) antérieurement à cette date »
  (X.4.2.3.1, a). Le guide n'en donne pas le taux, qui « est fonction du nombre
  d'enfants » : 10 % pour trois à 30 % pour sept sont ceux de l'accord du 17 novembre
  2017 (article 94, 1), que le modèle présume prévus par chaque règlement ;
* **Les enfants à charge** : 5 % chacun, sur « l'ensemble de la carrière », « sur les
  droits de base du participant, sans tenir compte des coefficients d'anticipation ou
  d'ajournement », et, « S'agissant des périodes antérieures au 1er janvier 1999, cette
  majoration est cumulable avec les majorations attribuées pour enfants nés ou élevés
  prévues par les anciens règlements » (X.4.2.1.3, a) ; les 5 % des trois enfants
  élevés, eux, attendent que « le dernier des enfants du participant a[it] cessé
  d'être à charge » (X.4.2.2) ;
* **L'Agirc** : « sur les droits du participant, en tenant compte des coefficients
  d'anticipation éventuellement appliqués », avant 2012 (X.4.1.2) comme pour les
  enfants à charge depuis 2012 (X.3.5.2.1), où l'Arrco n'en tient pas compte ;
* **L'enfant né après la date d'effet** ne compte pas, à l'Arrco dès 1999 (X.4.2.2.1),
  à l'Agirc depuis 2012 (X.3.1.3), au régime unifié depuis 2019 (circulaire
  n° 2020-02-DRJ, fiche 4, II.1) ; il comptait à l'Agirc avant 2012 (X.4.1.1, a).

La Carcom des mineurs, dont les points sont ceux de l'Arrco, suit l'Arrco.

Chaque montant attendu se pose à la main : les points de chaque année, que le relevé
donne, au point que la caisse a publié, fois le taux du guide.
"""

from __future__ import annotations

import pytest

from facade import Simulateur, releve

#: Les régimes de l'Arrco que ces carrières ouvrent ; celle du mineur, la Carcom et la
#: tranche 2.
ARRCO = ("arrco", "arrco_tranche_2", "carcom")
#: La valeur de service du point au 1er avril (circulaires de l'Arrco et de l'Agirc),
#: que sert une pension prise au second semestre de l'année.
POINT = {("arrco", 1999): 1.008999, ("arrco", 2005): 1.1104, ("arrco", 2009): 1.1799,
         ("arrco", 2011): 1.2135, ("arrco", 2013): 1.2513,
         ("agirc", 2009): 0.4186, ("agirc", 2013): 0.4352}
#: Un point de l'UNIRS vaut 0,387464 point du régime unique : sa valeur en euros au 31
#: décembre 1998, quand le point de l'Arrco naît à un euro.
POINT["unirs", 1999] = 0.387464 * POINT["arrco", 1999]
#: Le coefficient d'anticipation de cinq années, 0,78, et de dix-neuf trimestres, 0,7925
#: (annexe E de l'accord de 1961) : à soixante ans quand le taux plein vient à
#: soixante-cinq, à soixante et un quand il vient à soixante-cinq ans et neuf mois.
A_SOIXANTE_ANS = 0.78
A_SOIXANTE_ET_UN_ANS = 0.7925


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _calculer(simulateur, naissance: int, enfants: tuple[str, ...], statut: str,
              debut: float = 26, depart: float = 60, mois: int = 6):
    """Une carrière d'un trait, de l'âge ``debut`` au départ, né le 15 juin : la pension
    prend effet au 1er juillet, après la revalorisation du 1er avril."""
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=15, sexe="H",
        affiliation=statut, age_debut=debut, age_liquidation=depart,
        nombre_enfants=len(enfants), naissances_enfants=enfants)
    return carriere, simulateur.scenario_actuel.calculer(carriere)


def _droits(simulateur, carriere, codes, effet: int, depuis: int = 1900,
            jusqu_a: int = 2100) -> float:
    """Les « droits de base » du participant : ses points de ces années-là, au point du
    jour de l'effet, sans coefficient."""
    credits = releve.construire(simulateur.scenario_actuel, carriere).droits.points
    points = sum(nombre for code, annee, nombre, _ in credits
                 if code in codes and depuis <= annee <= jusqu_a)
    return points * POINT[codes[0], effet]


def _part(parts, codes) -> float:
    return sum(part for code, part in parts if code in codes)


def _majoration(resultat):
    return next((a for a in resultat.avantages_appliques if a.code == "majoration_enfants"), None)


def _pension(resultat, codes) -> float:
    return sum(p.montant for p in resultat.pensions_par_regime if p.regime in codes)


def _une_fois_majeurs(majoration, codes) -> float:
    """La majoration quand plus aucun enfant n'est à charge : la dernière étape."""
    premiere, *_, derniere = [*(majoration.a_charge or (("", ()),)), ("", ())]
    return (_part(majoration.par_regime, codes) - _part(premiere[1], codes)
            + _part(derniere[1], codes))


# -- les enfants nés ou élevés ----------------------------------------------------

@pytest.mark.parametrize("statut", ["salarie_prive_non_cadre", "salarie_prive_cadre", "mineur"])
def test_l_arrco_la_calcule_sans_le_coefficient(simulateur, statut):
    """Né en juin 1949, trente-quatre ans de carrière, parti à soixante ans en 2009 : la
    pension est réduite de 22 %, la majoration de ses trois enfants non. 10 % des droits
    de base d'avant 1999, 5 % de ceux d'après."""
    carriere, resultat = _calculer(simulateur, 1949, ("1974", "1976", "1978"), statut)
    avant = _droits(simulateur, carriere, ARRCO, 2009, jusqu_a=1998)
    apres = _droits(simulateur, carriere, ARRCO, 2009, depuis=1999)
    assert avant > 0 and apres > 0
    assert _pension(resultat, ARRCO) == pytest.approx(A_SOIXANTE_ANS * (avant + apres), rel=1e-6)
    assert _part(_majoration(resultat).par_regime, ARRCO) == pytest.approx(
        0.10 * avant + 0.05 * apres, rel=1e-6)


def test_l_agirc_en_tient_compte(simulateur):
    """Le même départ, d'un cadre : 8 % pour trois enfants, 10 % fois le pourcentage de
    service de 80 %, sur ses droits réduits de 22 %."""
    carriere, resultat = _calculer(simulateur, 1949, ("1974", "1976", "1978"),
                                   "salarie_prive_cadre")
    droits = _droits(simulateur, carriere, ("agirc",), 2009)
    assert droits > 0
    assert _part(_majoration(resultat).par_regime, ("agirc",)) == pytest.approx(
        0.10 * 0.80 * A_SOIXANTE_ANS * droits, rel=1e-6)


def test_au_taux_plein_rien_ne_change(simulateur):
    """Parti à soixante ans en 2009 après quarante-deux ans de carrière : aucun
    coefficient, la même règle."""
    carriere, resultat = _calculer(simulateur, 1949, ("1974", "1976", "1978"),
                                   "salarie_prive_non_cadre", debut=18)
    avant = _droits(simulateur, carriere, ARRCO, 2009, jusqu_a=1998)
    apres = _droits(simulateur, carriere, ARRCO, 2009, depuis=1999)
    assert _pension(resultat, ARRCO) == pytest.approx(avant + apres, rel=1e-6)
    assert _part(_majoration(resultat).par_regime, ARRCO) == pytest.approx(
        0.10 * avant + 0.05 * apres, rel=1e-6)


@pytest.mark.parametrize("statut", ["salarie_prive_non_cadre", "mineur"])
@pytest.mark.parametrize("enfants, taux", [
    (("1974", "1976", "1978", "1981"), 0.15),       # quatre avant 1999 : 15 %
    (("1974", "1976", "1978", "2000-02"), 0.10),    # le quatrième après : 10 %, de trois
    (("1974", "1976", "1998-12-31"), 0.10),         # la veille : il compte
    (("1974", "1976", "1999-01-01"), 0.0),          # le jour même : deux enfants, rien
])
def test_les_points_d_avant_1999_comptent_les_enfants_nes_avant_1999(
        simulateur, enfants, taux, statut):
    """« Seuls « les enfants de l'ouvrant droit » nés avant le 1er janvier 1999 […] sont
    pris en considération » pour les majorations des anciens règlements ; les 5 % du
    régime unique les comptent tous. Lues une fois le dernier enfant majeur : la
    dernière étape de la majoration."""
    carriere, resultat = _calculer(simulateur, 1949, enfants, statut)
    avant = _droits(simulateur, carriere, ARRCO, 2009, jusqu_a=1998)
    apres = _droits(simulateur, carriere, ARRCO, 2009, depuis=1999)
    assert _une_fois_majeurs(_majoration(resultat), ARRCO) == pytest.approx(
        taux * avant + 0.05 * apres, rel=1e-6)


@pytest.mark.parametrize("mois, taux", [(11, 0.0), (12, 0.10)])
def test_depuis_2012_la_naissance_ne_compte_plus(simulateur, mois, taux):
    """Parti à soixante-cinq ans, le troisième enfant né en 1999. Né en novembre 1946, au
    1er décembre 2011 : ses points d'avant 1999 ne comptent que deux enfants. Né en
    décembre, au 1er janvier 2012 : « les majorations sont applicables si les conditions
    sont remplies à la date d'effet de la retraite, sans considération de la date de
    naissance » (X.3.1.2), et ils en comptent trois."""
    carriere, resultat = _calculer(simulateur, 1946, ("1974", "1976", "1999-02"),
                                   "salarie_prive_non_cadre", depart=65, mois=mois)
    avant = _droits(simulateur, carriere, ARRCO, 2011, jusqu_a=1998)
    apres = _droits(simulateur, carriere, ARRCO, 2011, depuis=1999)
    assert _pension(resultat, ARRCO) == pytest.approx(avant + apres, rel=1e-6)
    assert _une_fois_majeurs(_majoration(resultat), ARRCO) == pytest.approx(
        taux * avant + 0.05 * apres, rel=1e-6)


COMPLEMENTAIRE = (*ARRCO, "agirc", "agirc_arrco")


@pytest.mark.parametrize("naissance, depart, statut, troisieme, codes", [
    # Pension au 1er juillet 2009 : l'Arrco, X.4.2.2.1.
    (1949, 60, "salarie_prive_non_cadre", "2010-03", ARRCO),
    # Au 1er juillet 2013 : l'Arrco et l'Agirc, X.3.1.3.
    (1952, 61, "salarie_prive_cadre", "2014-03", COMPLEMENTAIRE),
    # Au 1er juillet 2019 : le régime unifié, circulaire n° 2020-02-DRJ.
    (1957, 62, "salarie_prive_cadre", "2020-03", COMPLEMENTAIRE),
])
def test_l_enfant_ne_apres_le_depart_ne_compte_pas(
        simulateur, naissance, depart, statut, troisieme, codes):
    """« Sachant que les conditions relatives aux enfants sont vérifiées à la date d'effet
    de la retraite, les enfants nés postérieurement à cette date ne sont pas pris en
    compte » : le troisième, né l'année d'après, n'ouvre rien ; né la veille du départ, il
    ouvre la majoration."""
    _, resultat = _calculer(simulateur, naissance, ("1984", "1986", troisieme), statut,
                            depart=depart)
    assert _part(_majoration(resultat).par_regime, codes) == 0.0
    veille = f"{naissance + depart}-06-30"
    _, temoin = _calculer(simulateur, naissance, ("1984", "1986", veille), statut,
                          depart=depart)
    assert _part(_majoration(temoin).par_regime, codes) > 0.0


def test_l_agirc_d_avant_2012_compte_l_enfant_ne_apres_le_depart(simulateur):
    """À l'Agirc, avant 2012, « Les enfants nés postérieurement à la date d'effet de la
    retraite sont pris en compte » (X.4.1.1, a). Le modèle les compte dès le départ, et non
    à leur naissance : la fiche le déclare."""
    carriere, resultat = _calculer(simulateur, 1949, ("1984", "1986", "2010-03"),
                                   "salarie_prive_cadre")
    parts = _majoration(resultat).par_regime
    assert _part(parts, ARRCO) == 0.0
    assert _part(parts, ("agirc",)) == pytest.approx(
        0.08 * A_SOIXANTE_ANS * _droits(simulateur, carriere, ("agirc",), 2009), rel=1e-6)


# -- les enfants à charge -----------------------------------------------------------

def test_les_enfants_a_charge_sans_le_coefficient(simulateur):
    """Un cadre né en juin 1945, parti à soixante ans en 2005 avec deux enfants de
    quatorze et dix ans : à l'Arrco, 5 % chacun des droits de base de toute la carrière,
    sans les 22 % de réduction ; puis 5 % quand l'aîné a dix-huit ans. À l'Agirc, « ce
    nouveau dispositif s'applique aux allocations prenant effet à compter du 1er janvier
    2012 » (X.3.5.1) : rien."""
    carriere, resultat = _calculer(simulateur, 1945, ("1991-03", "1995-03"),
                                   "salarie_prive_cadre")
    droits = _droits(simulateur, carriere, ARRCO, 2005)
    majoration = _majoration(resultat)
    assert _pension(resultat, ARRCO) == pytest.approx(A_SOIXANTE_ANS * droits, rel=1e-6)
    assert [(jour, pytest.approx(_part(parts, ARRCO), rel=1e-6))
            for jour, parts in majoration.a_charge] == [
        ("2005-07-01", 0.10 * droits), ("2009-03-01", 0.05 * droits), ("2013-03-01", 0.0)]
    assert _pension(resultat, ("agirc",)) > 0
    assert _part(majoration.par_regime, ("agirc",)) == 0.0


def test_la_charge_porte_aussi_sur_les_points_d_avant_1962(simulateur):
    """« Elle s'applique à l'ensemble de la carrière du participant, c'est-à-dire aux
    périodes antérieures et postérieures au 1er janvier 1999 » (X.4.2.1.3, a) : les points
    que l'UNIRS a inscrits avant la généralisation de 1962, que le modèle sert à part, y
    entrent. Né en juin 1939, salarié depuis 1961, parti à soixante ans en 1999 avec un
    enfant à charge, la pension réduite de 2 %."""
    carriere, resultat = _calculer(simulateur, 1939, ("1990-03",), "salarie_prive_non_cadre",
                                   debut=22)
    unirs = _droits(simulateur, carriere, ("unirs",), 1999)
    droits = unirs + _droits(simulateur, carriere, ARRCO, 1999)
    assert unirs > 0
    assert _pension(resultat, (*ARRCO, "unirs")) == pytest.approx(0.98 * droits, rel=1e-6)
    assert _majoration(resultat).montant == pytest.approx(0.05 * droits, rel=1e-6)


@pytest.mark.parametrize("depart, coefficient", [(60, A_SOIXANTE_ANS), (65, 1.0)])
def test_la_charge_s_ajoute_aux_anciens_reglements(simulateur, depart, coefficient):
    """Trois enfants, dont le dernier a dix-huit ans en juin 2016. Tant qu'il est à
    charge : 5 % de toute la carrière pour lui, et les 10 % des points d'avant 1999, qui
    se cumulent ; les 5 % des points d'après 1998 attendent. Ensuite, eux et les 10 %."""
    naissance = 2009 - depart
    carriere, resultat = _calculer(simulateur, naissance, ("1974", "1976", "1998-06"),
                                   "salarie_prive_non_cadre", depart=depart)
    avant = _droits(simulateur, carriere, ARRCO, 2009, jusqu_a=1998)
    apres = _droits(simulateur, carriere, ARRCO, 2009, depuis=1999)
    assert _pension(resultat, ARRCO) == pytest.approx(coefficient * (avant + apres), rel=1e-6)
    majoration = _majoration(resultat)
    au_depart = _part(majoration.par_regime, ARRCO)
    assert au_depart == pytest.approx(0.05 * (avant + apres) + 0.10 * avant, rel=1e-6)
    (debut, ajout), (fin, reste) = majoration.a_charge
    assert (debut, fin, reste) == ("2009-07-01", "2016-06-01", ())
    assert au_depart - _part(ajout, ARRCO) == pytest.approx(
        0.10 * avant + 0.05 * apres, rel=1e-6)


def test_de_2012_a_2018_l_agirc_tient_compte_du_coefficient(simulateur):
    """Un cadre né en juin 1952, parti à soixante et un ans en 2013 avec un enfant à
    charge : 5 % des droits de base à l'Arrco, 5 % des droits réduits à l'Agirc."""
    carriere, resultat = _calculer(simulateur, 1952, ("2000-03",), "salarie_prive_cadre",
                                   depart=61)
    arrco = _droits(simulateur, carriere, ARRCO, 2013)
    agirc = _droits(simulateur, carriere, ("agirc",), 2013)
    assert _pension(resultat, ARRCO) == pytest.approx(A_SOIXANTE_ET_UN_ANS * arrco, rel=1e-6)
    assert _pension(resultat, ("agirc",)) == pytest.approx(
        A_SOIXANTE_ET_UN_ANS * agirc, rel=1e-6)
    parts = _majoration(resultat).par_regime
    assert _part(parts, ARRCO) == pytest.approx(0.05 * arrco, rel=1e-6)
    assert _part(parts, ("agirc",)) == pytest.approx(
        0.05 * A_SOIXANTE_ET_UN_ANS * agirc, rel=1e-6)


def test_depuis_2012_la_carcom_suit_l_arrco(simulateur):
    """Un mineur né en juin 1952, vingt-huit ans à la mine — moins des trente qui lèvent
    le coefficient —, parti à soixante et un ans en 2013, trois enfants : « Les
    majorations sont calculées sur les droits de base du participant sans tenir compte
    des coefficients d'anticipation » (X.3.3.4.1), 10 % des points d'avant 1999, 5 %
    jusqu'en 2011, 10 % depuis."""
    carriere, resultat = _calculer(simulateur, 1952, ("1978", "1980", "1982"), "mineur",
                                   debut=33, depart=61)
    avant = _droits(simulateur, carriere, ARRCO, 2013, jusqu_a=1998)
    entre = _droits(simulateur, carriere, ARRCO, 2013, depuis=1999, jusqu_a=2011)
    depuis = _droits(simulateur, carriere, ARRCO, 2013, depuis=2012)
    assert min(avant, entre, depuis) > 0
    assert _pension(resultat, ARRCO) == pytest.approx(
        A_SOIXANTE_ET_UN_ANS * (avant + entre + depuis), rel=1e-6)
    assert _part(_majoration(resultat).par_regime, ARRCO) == pytest.approx(
        0.10 * avant + 0.05 * entre + 0.10 * depuis, rel=1e-6)


@pytest.mark.parametrize("mois, coefficient", [(11, 1.0), (12, A_SOIXANTE_ANS)])
def test_le_coefficient_sort_au_1er_janvier_1999(simulateur, mois, coefficient):
    """Parti à soixante ans, trois enfants. Né en novembre 1938, au 1er décembre 1998 : le
    guide ne règle à l'Arrco que les allocations « liquidées à partir du 1er janvier
    1999 », le modèle garde le coefficient, 10 % de l'allocation servie, et la fiche le
    déclare. Né en décembre, au 1er janvier 1999 : 10 % des droits de base."""
    _, resultat = _calculer(simulateur, 1938, ("1967", "1969", "1971"),
                            "salarie_prive_non_cadre", debut=27, mois=mois)
    assert "0.7800" in next(p.detail for p in resultat.pensions_par_regime
                            if p.regime == "arrco")
    assert _part(_majoration(resultat).par_regime, ARRCO) == pytest.approx(
        0.10 * _pension(resultat, ARRCO) / coefficient, rel=1e-6)
