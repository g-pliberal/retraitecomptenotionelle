"""La complémentaire du salarié de Nouvelle-Calédonie ou de Saint-Pierre-et-Miquelon suit
sa caisse locale, non le régime général (fiche ``agirc_arrco_taux_plein_outre_mer``).

Circulaire Agirc-Arrco 2020-02-DRJ du 20 janvier 2020, fiche 3, I.1.3.4 : « Bénéficient
d'une retraite complémentaire sans application de coefficients d'anticipation viagers les
participants qui liquident la retraite Agirc-Arrco au même âge que celui retenu par le
régime de base monégasque, régime de base de Nouvelle Calédonie ou régime de base de Saint
Pierre et Miquelon si la durée d'activité salariée Agirc ou Arrco ou Agirc-Arrco dans ces
territoires est supérieure ou égale à 50% de l'activité salariée totale validée par ces
régimes. » Guide réglementaire Agirc-Arrco, 10 mars 2016, VIII.2.3.4.4 et VIII.2.3.4.5 : aux
« personnes titulaires d'une pension de base à taux plein » de la CAFAT, pour les retraites
complémentaires « prenant effet à compter du 1er janvier 2007 » ; de la caisse de prévoyance
sociale de l'archipel, « à compter du 1er octobre 2012 ». « A défaut, la liquidation [...]
est réalisée avec abattement, si les conditions générales d'obtention de la retraite
complémentaire à taux plein ne sont pas remplies » : la durée du deuxième alinéa de
L. 351-1, « requise en Métropole », et non celle de la caisse locale.

Chaque coefficient attendu se pose à la main : la table des âges de l'accord du 17 novembre
2017, article 84 (0,88 à douze trimestres de l'âge du taux plein, 0,78 à vingt, 0,7275 à
vingt-trois, 0,64 à vingt-huit, 0,43 à quarante) et celle des trimestres manquants, 1 % l'un.
"""

import pytest

from facade import Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

CALEDONIE = "salarie_nouvelle_caledonie"
ARCHIPEL = "salarie_saint_pierre_et_miquelon"
METROPOLE = "salarie_prive_non_cadre"
BASES = {CALEDONIE: "cafat_nouvelle_caledonie", ARCHIPEL: "cps_saint_pierre_et_miquelon"}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _pensions(simulateur, naissance, mois, depart, *metiers, **saisie):
    """Les pensions de l'assuré né le 1er du mois ``mois`` de ``naissance``, parti à
    ``depart`` ans : l'entrée en jouissance tombe à l'âge exact."""
    carriere = simulateur.carriere_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=1, sexe="H",
        metiers=[Metier(statut, age, 1.0) for statut, age in metiers],
        age_liquidation=depart, part_primes=0.0, **saisie)
    return simulateur.scenario_actuel.calculer(carriere).pensions_par_regime


def _complementaires(pensions, coefficient):
    """Toutes les pensions de l'Agirc et de l'Arrco portent ce coefficient, ou aucun."""
    servies = [p for p in pensions if p.regime.startswith(("agirc", "arrco")) and p.montant > 0]
    assert servies
    for pension in servies:
        if coefficient is None:
            assert "coefficient d'anticipation" not in pension.detail, pension.detail
        else:
            assert f"coefficient d'anticipation {coefficient}" in pension.detail, pension.detail


def _base(pensions, statut):
    return next(p for p in pensions if p.regime == BASES[statut])


def test_le_caledonien_parti_a_l_age_de_la_cafat_n_a_aucun_coefficient(simulateur):
    # Né en 1964, trente ans de travail, parti à 62 ans en janvier 2026 : l'âge de
    # liquidation de la CAFAT en 2026, sans abattement, quand il lui manque sept ans de
    # durée. Le modèle lui retirait 22 %, le coefficient de 62 ans.
    pensions = _pensions(simulateur, 1964, 1, 62.0, (CALEDONIE, 32.0))
    assert "coefficient d'anticipation" not in _base(pensions, CALEDONIE).detail
    _complementaires(pensions, None)


@pytest.mark.parametrize("retour, coefficient", [
    (44.0, None),    # vingt ans de Nouvelle-Calédonie sur trente
    (49.0, None),    # quinze sur trente : « supérieure ou égale à 50% »
    (54.0, "0.8800"),  # dix sur trente : à 64 ans, douze trimestres avant 67 ans
])
def test_la_moitie_de_l_activite_se_fait_sur_le_territoire(simulateur, retour, coefficient):
    # Né en 1964, parti à 64 ans en 2028, la pension de la CAFAT sans abattement ; les
    # trente ans de travail n'en font pas les 170 trimestres du régime général.
    pensions = _pensions(simulateur, 1964, 1, 64.0, (METROPOLE, 34.0), (CALEDONIE, retour))
    assert "coefficient d'anticipation" not in _base(pensions, CALEDONIE).detail
    _complementaires(pensions, coefficient)


def test_la_pension_abattue_de_la_cafat_n_exonere_pas_la_complementaire(simulateur):
    # Né en 1966, trente-quatre ans de travail, parti à 60 ans en 2026 : la CAFAT abat sa
    # pension de 12 % (huit trimestres avant 62 ans). La complémentaire prend le coefficient
    # de l'âge, vingt-huit trimestres avant 67 ans : la durée requise en métropole, 172
    # trimestres, est loin des 136 validés. Le modèle lui opposait les 148 de la CAFAT.
    pensions = _pensions(simulateur, 1966, 1, 60.0, (CALEDONIE, 26.0))
    assert "coefficient d'anticipation 0.8800" in _base(pensions, CALEDONIE).detail
    _complementaires(pensions, "0.6400")


@pytest.mark.parametrize("naissance, entree, depart, coefficient", [
    # Parti à 60 ans le 1er janvier 2006 avec 150 trimestres : la durée de métropole est de
    # 160, il en manque dix (accord du 13 novembre 2003 ; annexes E et V).
    (1946, 22.5, 60.0, "0.9000"),
    # Le même, un an plus tard : la retraite complémentaire « prenant effet à compter du
    # 1er janvier 2007 ».
    (1947, 22.5, 60.0, None),
    # Trente-trois ans de travail, parti à 55 ans en 2007 : la CAFAT sert sans abattement
    # « à partir de 55 ans [...] au moins 30 ans d'activité », la complémentaire avec elle.
    (1952, 22.0, 55.0, None),
    # Vingt-cinq ans : la CAFAT abat, et la complémentaire prend le coefficient de l'âge,
    # quarante trimestres avant 65 ans.
    (1952, 30.0, 55.0, "0.4300"),
])
def test_la_nouvelle_caledonie_suit_la_cafat_depuis_2007(
        simulateur, naissance, entree, depart, coefficient):
    pensions = _pensions(simulateur, naissance, 1, depart, (CALEDONIE, entree))
    _complementaires(pensions, coefficient)


@pytest.mark.parametrize("naissance, mois, entree, coefficient", [
    # Parti à 60 ans en janvier 2010 avec les 150 trimestres de l'archipel : la durée de
    # métropole, pour la génération 1950, est de 162, il en manque douze.
    (1950, 1, 22.5, "0.8800"),
    # Parti le 1er septembre 2012 : le coefficient de l'âge, vingt-trois trimestres avant
    # 65 ans et neuf mois. La table des trimestres manquants suit la pension du régime
    # général ou agricole (annexe E de 2011, article 4), qu'il n'a pas.
    (1952, 9, 22.0, "0.7275"),
    # Parti le 1er octobre 2012, le premier jour de la circulaire 2012-18-DRJ.
    (1952, 10, 22.0, None),
    (1955, 1, 22.0, None),
])
def test_saint_pierre_et_miquelon_suit_sa_caisse_depuis_octobre_2012(
        simulateur, naissance, mois, entree, coefficient):
    pensions = _pensions(simulateur, naissance, mois, 60.0, (ARCHIPEL, entree))
    assert "taux 50.000%" in _base(pensions, ARCHIPEL).detail
    _complementaires(pensions, coefficient)


@pytest.mark.parametrize("retour, coefficient", [
    (44.0, None),      # vingt-deux ans dans l'archipel sur quarante, 55 %
    (39.0, "0.9600"),  # dix-sept sur quarante : 160 trimestres, il en manque quatre des 164
])
def test_les_services_de_l_archipel_d_avant_1987_comptent_dans_la_moitie(
        simulateur, retour, coefficient):
    # Né en 1952, dans l'archipel depuis 1974, puis en métropole, parti à 62 ans en 2014.
    # L'extension de l'Arrco « permet la validation des services passés n'ayant pas donné
    # lieu à versement de cotisations » (guide réglementaire de 2016, II.3.3) : les années
    # d'avant 1987 sont une activité « prise en compte par les régimes ».
    pensions = _pensions(simulateur, 1952, 1, 62.0, (ARCHIPEL, 22.0), (METROPOLE, retour))
    assert "taux 50.000%" in _base(pensions, ARCHIPEL).detail
    _complementaires(pensions, coefficient)


def test_la_pension_abattue_de_l_archipel_n_exonere_pas_la_complementaire(simulateur):
    # Né en 1964, trente ans de travail, parti à 63 ans en 2027 : l'archipel lui demande 166
    # trimestres, il en a 124. Le coefficient de l'âge, seize trimestres avant 67 ans, 0,83.
    pensions = _pensions(simulateur, 1964, 1, 63.0, (ARCHIPEL, 32.0))
    assert "taux 50.000%" not in _base(pensions, ARCHIPEL).detail
    _complementaires(pensions, "0.8300")


@pytest.mark.parametrize("depart, coefficient", [(60.0, "0.9200"), (62.0, None)])
def test_la_cafat_prise_avant_se_juge_a_sa_date(simulateur, depart, coefficient):
    # Né en 1966, huit ans en métropole, vingt-cinq en Nouvelle-Calédonie, la pension du
    # régime général demandée à 65 ans, en 2031 : l'Arrco d'avant 2019 la suit, huit
    # trimestres avant 67 ans. Parti à 60 ans, l'assuré a pris de la CAFAT une pension
    # abattue de 12 % ; à 65 ans elle ne l'aurait pas été, mais il n'est pas « titulaire
    # d'une pension de base à taux plein ». Parti à 62 ans, en 2028, il l'est.
    pensions = _pensions(simulateur, 1966, 1, depart, (METROPOLE, 27.0), (CALEDONIE, 35.0),
                         demandes_de_pension={"regime_general": 65.0})
    [arrco] = [p for p in pensions if p.regime == "arrco"]
    assert arrco.date_effet == "2031-01-01"
    _complementaires([arrco], coefficient)
