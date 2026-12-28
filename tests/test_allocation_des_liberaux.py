"""L'allocation de vieillesse des libéraux, de 1949 à 2003 (action 193).

Le modèle servait cent points par trimestre à la valeur de 2004 ramenée par
les prix, quelle que soit la date : 703 € à un libéral parti en juillet 1970,
quand l'allocation était de 1 650 F, 251,54 €, la même pour tous. Chaque
montant attendu est posé à la main depuis les textes, en francs de sa date :

- « Peuvent seules bénéficier des allocations de vieillesse les personnes qui
  justifient : 1° Avoir exercé leur profession comme dernière activité pendant
  dix années consécutives » (décret n° 49-456, article 7, Journal officiel du
  2 avril 1949) ; quinze années avant 1983, d'après l'historique de la CNAVPL
  (recueil statistique 2021, « Assurance vieillesse de base ») ;
- le montant, le même pour tous : le tableau de l'AVTS du même recueil pour les
  non-salariés avant novembre 1964 ; « Le taux minimum de l'allocation de
  vieillesse versée par les caisses visées aux 1°, 2°, 3° de l'article L. 645
  [...] sont portés à 600 NF » (décret n° 62-440, article 8) ;
- depuis le 1er juillet 1978, « la majoration est égale à un soixantième du
  montant minimal de l'allocation, au taux en vigueur au 1er juillet 1978, par
  trimestre de cotisation versé au-delà du soixantième antérieurement à la date
  d'effet de l'allocation » (décret n° 78-446, article 6, cité par la question
  écrite n° 6431, Assemblée nationale, 30 septembre 1978) ; taux porté à
  7 400 F au 1er décembre 1979, 7 900, 8 500, 9 400, 10 100 et 10 900 F ensuite
  (arrêtés du 22 septembre 1980 au 31 décembre 1982) ;
- depuis 1983, « autant de soixantièmes du montant de l'allocation aux vieux
  travailleurs salariés [...] que l'assuré justifie de trimestres », majorés
  « dans la limite de quatre-vingt-dix soixantièmes » au-delà du soixantième,
  et l'allocation entière à qui a quinze années d'assurance et d'exercice
  (décret n° 83-677, articles 2 et 3 ; R. 643-10 et R. 643-11).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

FRANC = 6.55957


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _base(simulateur, naissance: int, metiers, age: float = 65.0) -> float:
    """La pension de la CNAVPL de l'homme né le 15 juin, parti le 1er juillet."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=6, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=statut, age_debut=debut, niveau_salaire=1.0)
                 for statut, debut in metiers],
        age_liquidation=age, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return next(p.montant for p in resultat.pensions_par_regime if p.regime == "cnavpl")


LIBERAL = "profession_liberale"


@pytest.mark.parametrize("naissance, francs", [
    (1888, 282.0),    # juillet 1953 : 28 200 anciens francs
    (1893, 343.2),    # juillet 1958 : 34 320 anciens francs
    (1897, 600.0),    # juillet 1962
    (1899, 900.0),    # juillet 1964
    (1905, 1650.0),   # juillet 1970 : l'allocation aux vieux travailleurs salariés
    (1912, 4750.0),   # juillet 1977
])
def test_avant_juillet_1978_l_allocation_est_la_meme_pour_tous(simulateur, naissance, francs):
    """Trente-cinq ans d'exercice ou quinze, d'avant 1949 ou non : un montant."""
    for debut in (30.0, 50.0):
        assert _base(simulateur, naissance, [(LIBERAL, debut)]) == pytest.approx(
            francs / FRANC, abs=0.01)


def test_le_peintre_parti_en_1970_a_l_allocation_entiere(simulateur):
    """Né en 1905, à la section des artistes : 1 650 F, et non 687 €."""
    assert _base(simulateur, 1905, [("artiste_auteur", 25.0)]) == pytest.approx(251.54, abs=0.01)


def test_sans_la_duree_d_exercice_il_n_y_a_pas_d_allocation(simulateur):
    """Dix années en 1953, quinze en 1970 et en 1982 ; en 1983, vingt-huit
    trimestres, de juillet 1976 à juin 1983, font autant de soixantièmes de 11 750 F."""
    salarie = ("salarie_prive_non_cadre", 25.0)
    assert _base(simulateur, 1888, [salarie, (LIBERAL, 54.0)]) == pytest.approx(
        282.0 / FRANC, abs=0.01)
    assert _base(simulateur, 1888, [salarie, (LIBERAL, 58.0)]) == 0.0
    assert _base(simulateur, 1905, [salarie, (LIBERAL, 54.0)]) == 0.0
    assert _base(simulateur, 1917, [salarie, (LIBERAL, 58.0)]) == 0.0
    assert _base(simulateur, 1918, [salarie, (LIBERAL, 58.0)]) == pytest.approx(
        11750.0 * 28 / 60 / FRANC, abs=0.01)


@pytest.mark.parametrize("naissance, trimestres, avts, taux", [
    (1914, 122, 7000.0, 5800.0),    # juillet 1979 : le taux de juillet 1978
    (1915, 126, 7900.0, 7900.0),    # juillet 1980
    (1916, 130, 9400.0, 9400.0),    # juillet 1981
    (1917, 134, 10900.0, 10900.0),  # juillet 1982
])
def test_de_1978_a_1982_les_trimestres_au_dela_de_soixante_majorent(
        simulateur, naissance, trimestres, avts, taux):
    """Libéral depuis 1939 au moins, cotisant du 1er janvier 1949 au 30 juin."""
    attendu = (avts + taux * (trimestres - 60) / 60) / FRANC
    assert _base(simulateur, naissance, [(LIBERAL, 22.0)]) == pytest.approx(attendu, abs=0.01)
    # Quinze années tout juste : l'allocation sans majoration.
    assert _base(simulateur, naissance, [(LIBERAL, 50.0)]) == pytest.approx(
        avts / FRANC, abs=0.01)


def test_depuis_1983_des_soixantiemes_dans_la_limite_de_cent_cinquante(simulateur):
    assert _base(simulateur, 1918, [(LIBERAL, 22.0)]) == pytest.approx(
        11750.0 * 138 / 60 / FRANC, abs=0.01)
    # Juillet 1993, 16 010 F : cent soixante trimestres, cent cinquante servis.
    assert _base(simulateur, 1928, [(LIBERAL, 25.0)]) == pytest.approx(
        16010.0 * 150 / 60 / FRANC, abs=0.01)


def test_depuis_1983_l_exercice_d_avant_1949_porte_a_l_allocation_entiere(simulateur):
    """Libéral de 1938 à 1954, puis salarié : vingt-deux trimestres cotisés, mais
    seize années d'assurance et d'exercice, l'allocation entière, 11 750 F."""
    assert _base(simulateur, 1918, [(LIBERAL, 20.0), ("salarie_prive_non_cadre", 36.0)]) == (
        pytest.approx(11750.0 / FRANC, abs=0.01))


def test_le_liberal_parti_au_debut_de_1949_a_l_allocation_sans_un_trimestre(simulateur):
    """L'article 7 du décret n° 49-456 compte l'exercice, non les trimestres :
    aucun ne l'est à qui part avant avril 1949. La moitié de 39 000 anciens
    francs, l'allocation aux vieux travailleurs salariés des villes : le texte
    prend son « taux minimum », et l'arrêté de 1949 n'est pas lu, écart que la
    fiche déclare."""
    assert _base(simulateur, 1883, [(LIBERAL, 30.0)], age=65.75) == pytest.approx(
        195.0 / FRANC, abs=0.01)
    assert _base(simulateur, 1883, [
        ("salarie_prive_non_cadre", 25.0), (LIBERAL, 60.0)], age=65.75) == 0.0


def test_en_1950_la_moitie_du_taux_minimum(simulateur):
    """Le recueil de la CNAVPL donne 246 F en janvier 1951, « 17,15 % » de plus
    que le montant d'avant : 210 F, la moitié de 42 000 anciens francs."""
    assert _base(simulateur, 1885, [(LIBERAL, 30.0)]) == pytest.approx(210.0 / FRANC, abs=0.01)


def test_les_annees_d_artisan_ne_completent_la_duree_que_depuis_1955(simulateur):
    """La coordination des non-salariés est du décret n° 55-1187, publié le
    8 septembre 1955 : rien en 1953 à l'artisan devenu libéral à soixante ans,
    une part de l'allocation en 1970."""
    parcours = [("artisan", 25.0), (LIBERAL, 60.0)]
    assert _base(simulateur, 1888, parcours) == 0.0
    assert 0.0 < _base(simulateur, 1905, parcours) < 1650.0 / 2 / FRANC


def test_depuis_2004_la_pension_est_en_points_sans_plafond_de_trimestres(simulateur):
    """Loi n° 2003-775, article 96, II : cent points par trimestre d'avant 2004,
    à 0,484 €. Cent soixante-douze trimestres, de 1961 à 2003, et les points de
    2004, moins de 550 en une année (D. 643-1)."""
    acquis = 172 * 100 * 0.484
    assert acquis < _base(simulateur, 1939, [(LIBERAL, 22.0)]) < acquis + 550 * 0.484
