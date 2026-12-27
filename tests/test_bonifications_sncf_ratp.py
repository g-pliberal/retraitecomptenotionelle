"""Les années que la SNCF et la RATP ajoutent aux services de leurs agents admis avant 2009.

À la SNCF, « une bonification d'un trimestre par année d'affiliation, au-delà de la troisième, dans
l'un des emplois » de conduite, « limitée à un maximum de vingt trimestres », que l'agent garde
« même si [il] termine sa carrière dans un emploi autre » et même s'il a conduit moins de quinze ans
(décret n° 2008-639, article 9, 1°). À la RATP, « égale au cinquième de la durée des services
effectivement accomplis » au tableau B, « à la moitié de la durée des services effectivement
accomplis après l'âge de cinquante ans » dans les ateliers du tableau A, cinquante-deux puis
cinquante-quatre ans après les réformes de 2010 et de 2023, « supérieure à cinq ans » ni l'une, ni
l'autre, ni les deux ensemble (décret n° 2008-637, article 20). Les règlements d'avant juillet 2008
les donnaient déjà : les décrets n° 2008-47 et n° 2008-48 n'y ajoutent que la condition d'être admis
avant le 1er janvier 2009.

Elles s'ajoutent aux services, sous le maximum de 75 %, et à la durée d'assurance. Les durées
attendues se posent à la main, en trimestres ; « Si le reliquat de jours est au moins égal à 45, on
compte un trimestre supplémentaire » (CPR du personnel ferroviaire).
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import rendre

from facade import Carriere, Simulateur

PRIVE = "salarie_prive_non_cadre"
CONDUITE, AUTRE = "agent_sncf_conduite", "agent_sncf"
TABLEAU_B, TABLEAU_A, SEDENTAIRE = "agent_ratp", "agent_ratp_tableau_a", "agent_ratp_sedentaire"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _resultat(simulateur, naissance, *emplois, depart, niveau=1.0, **options):
    """Le droit de l'agent né au 1er janvier, qui prend ces emplois et sa retraite au 1er de ces mois."""
    ne = DateMois(naissance, 1)

    def age(date):
        return (DateMois(*date).rang - ne.rang) / 12

    return simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=1, sexe="H",
        age_liquidation=age(depart), macro=simulateur.macro,
        metiers=[Metier(statut, age(debut), niveau_salaire=niveau) for statut, debut in emplois],
        **options))


def _pension(resultat):
    return next(p for p in resultat.pensions_par_regime if p.regime in {"sncf", "ratp"})


def _trimestres(resultat) -> int:
    """Les trimestres que la pension du régime liquide, services et bonifications."""
    return int(re.search(r"× (\d+)/\d", _pension(resultat).detail).group(1))


@pytest.mark.parametrize("fin, depart, trimestres", [
    # Trente ans de conduite, au 1er janvier 2010 : vingt-sept au-delà de la troisième, vingt retenus.
    (None, (2010, 1), 120 + 20),
    ((2003, 1), (2010, 1), 120 + 20),
    ((2002, 1), (2010, 1), 120 + 19),
    ((1995, 1), (2010, 1), 120 + 12),
    ((1984, 1), (2010, 1), 120 + 1),
    ((1983, 1), (2010, 1), 120),
    # Quinze ans et demi : douze trimestres et quarante-cinq jours, qui en font un de plus.
    ((1995, 7), (2010, 1), 120 + 13),
    ((1995, 6), (2010, 1), 120 + 12),
])
def test_le_conducteur_a_un_trimestre_par_annee_au_dela_de_la_troisieme(
        simulateur, fin, depart, trimestres):
    """Né en 1955, admis à la conduite en janvier 1980 ; `fin`, le mois où il prend un autre emploi."""
    suite = [] if fin is None else [(AUTRE, fin)]
    resultat = _resultat(simulateur, 1955, (CONDUITE, (1980, 1)), *suite, depart=depart)
    assert _trimestres(resultat) == trimestres


@pytest.mark.parametrize("emplois, trimestres", [
    # Vingt et un ans et un mois : dix-huit trimestres au-delà de la troisième année, les restes sous
    # quarante-cinq jours.
    ([(CONDUITE, (2008, 12))], 84 + 18),
    ([(CONDUITE, (2009, 1))], 84),
    # « l'admission au cadre permanent […] prononcée avant le 1er janvier 2009 », dans n'importe quel
    # emploi : vingt-cinq ans de services, dont vingt de conduite.
    ([(AUTRE, (2005, 1)), (CONDUITE, (2010, 1))], 100 + 17),
    # Le contrat de droit privé d'avant n'est pas une admission.
    ([(PRIVE, (2005, 1)), (CONDUITE, (2010, 1))], 80),
])
def test_il_faut_etre_entre_au_cadre_permanent_avant_2009(simulateur, emplois, trimestres):
    """Départ en janvier 2030, à cinquante-cinq ans."""
    assert _trimestres(_resultat(simulateur, 1975, *emplois, depart=(2030, 1))) == trimestres


def test_les_autres_agents_de_la_sncf_n_ont_rien(simulateur):
    resultat = _resultat(simulateur, 1955, (AUTRE, (1980, 1)), depart=(2012, 1))
    assert _trimestres(resultat) == 128


def test_la_bonification_s_arrete_au_maximum_de_la_pension(simulateur):
    """Trente-sept ans de conduite et cinq de plus en font cent soixante-huit pour les cent cinquante
    trimestres de qui a eu son droit en 2005, à cinquante ans : 75 %, et non davantage."""
    pension = _pension(_resultat(simulateur, 1955, (CONDUITE, (1973, 1)), depart=(2010, 1)))
    assert "× taux 75.000% × 150/150" in pension.detail


def test_le_temps_partiel_compte_a_sa_quotite(simulateur):
    """Vingt ans de conduite à mi-temps en font dix, dont sept au-delà de la troisième ; à la RATP,
    un cinquième de dix, deux ans."""
    options = {"depart": (2010, 1), "temps_partiel": dict.fromkeys(range(1990, 2010), 0.5)}
    assert _trimestres(_resultat(simulateur, 1955, (CONDUITE, (1990, 1)), **options)) == 40 + 7
    assert _trimestres(_resultat(simulateur, 1955, (TABLEAU_B, (1990, 1)), **options)) == 40 + 8


@pytest.mark.parametrize("motif, sncf, ratp", [
    # « N'entrent pas dans la durée prise en compte […] les absences provoquées par des maladies […]
    # lorsque la durée ininterrompue de ces absences est supérieure à trois mois » : quatorze ans de
    # conduite, onze trimestres. La RATP ne l'écrit pas : le cinquième de quinze ans.
    ("maladie", 60 + 11, 60 + 12),
    ("accident_travail", 60 + 11, 60 + 12),
    # La maternité n'est pas une maladie ; le congé parental ne se passe dans aucun emploi, et il ne
    # compte aux services de la RATP que pour un enfant né depuis juillet 2008.
    ("maternite", 60 + 12, 60 + 12),
])
def test_ce_qu_un_an_de_conge_garde_de_la_bonification(simulateur, motif, sncf, ratp):
    options = {"depart": (2010, 1), "interruptions": {2000: motif}}
    for statut, trimestres in ((CONDUITE, sncf), (TABLEAU_B, ratp)):
        assert _trimestres(_resultat(simulateur, 1955, (statut, (1995, 1)), **options)) == trimestres


@pytest.mark.parametrize("entree, depart, trimestres", [
    # Quinze ans et demi de conduite, ses trois mois de maladie compris : douze trimestres et demi, et
    # soixante-deux de services.
    ((1994, 10), (2010, 4), 75),
    # Quatre mois n'y comptent plus : quinze ans et deux mois.
    ((1994, 9), (2010, 3), 74),
])
def test_une_maladie_de_trois_mois_compte_a_la_conduite(simulateur, entree, depart, trimestres):
    """Malade depuis son entrée jusqu'à la fin de 1994."""
    resultat = _resultat(simulateur, 1955, (CONDUITE, entree), depart=depart,
                         interruptions={1994: "maladie"})
    assert _trimestres(resultat) == trimestres


@pytest.mark.parametrize("entre_temps, services", [(AUTRE, 120), (PRIVE, 80)])
def test_les_annees_de_conduite_s_ajoutent_d_une_affectation_a_l_autre(
        simulateur, entre_temps, services):
    """Cinq ans de conduite, dix ans d'un autre emploi ou chez un autre employeur, et quinze ans de
    conduite : vingt en tout, dix-sept trimestres."""
    resultat = _resultat(simulateur, 1955, (CONDUITE, (1980, 1)), (entre_temps, (1985, 1)),
                         (CONDUITE, (1995, 1)), depart=(2010, 1))
    assert _trimestres(resultat) == services + 17


def test_qui_n_a_pas_de_pension_de_la_sncf_n_a_pas_de_bonification(simulateur):
    """Dix ans de conduite, quittée en 2000, sans les quinze ans que le règlement demandait alors : ses
    services passent au régime général, sans trimestre de plus. Vingt-sept ans."""
    resultat = _resultat(simulateur, 1955, (CONDUITE, (1990, 1)), (PRIVE, (2000, 1)), depart=(2017, 1))
    assert "sncf" not in {pension.regime for pension in resultat.pensions_par_regime}
    assert resultat.trimestres_valides == 108


def test_le_conge_parental_n_est_pas_bonifie(simulateur):
    """Quinze ans, dont un de congé parental, que la SNCF compte aux services : onze trimestres."""
    resultat = _resultat(simulateur, 1955, (CONDUITE, (1995, 1)), depart=(2010, 1), nombre_enfants=1,
                         interruptions={2000: "education_enfant"})
    assert _trimestres(resultat) == 60 + 11


@pytest.mark.parametrize("entree, depart, trimestres", [
    # Le cinquième de trente ans fait six ans ; cinq au plus.
    ((1980, 1), (2010, 1), 120 + 20),
    ((1985, 1), (2010, 1), 100 + 20),
    ((1990, 1), (2010, 1), 80 + 16),
    # Dix-sept ans et trois mois : trois ans et cent soixante-deux jours, soit treize trimestres et
    # soixante-douze jours ; avec soixante-neuf trimestres de services, quatre-vingt-trois.
    ((1992, 10), (2010, 1), 69 + 14),
])
def test_le_tableau_b_a_le_cinquieme_de_ses_services(simulateur, entree, depart, trimestres):
    assert _trimestres(_resultat(simulateur, 1955, (TABLEAU_B, entree), depart=depart)) == trimestres


@pytest.mark.parametrize("naissance, entree, depart, trimestres", [
    # La moitié des services d'après cinquante ans : cinq ans, deux et demi.
    (1955, (1980, 1), (2010, 1), 120 + 10),
    (1955, (1980, 1), (2005, 1), 100),
    # Douze ans après cinquante ans : six, cinq au plus.
    (1950, (1980, 1), (2012, 1), 128 + 20),
    # L'âge est celui du tableau B de sa génération : cinquante ans et huit mois pour 1968. Il a fait
    # cent vingt-six trimestres et deux mois, qui en font un de plus.
    (1968, (1993, 1), (2024, 9), 126 + 12 + 1),
    # Cinquante-deux ans pour 1972, et cinquante-deux ans et neuf mois pour 1975, en 2025 et après.
    (1972, (1997, 1), (2030, 1), 132 + 12),
    (1975, (1997, 1), (2034, 10), 151 + 14),
    # Cinquante-quatre ans pour 1980.
    (1980, (2005, 1), (2040, 1), 140 + 12),
])
def test_l_atelier_a_la_moitie_de_ses_services_apres_cet_age(
        simulateur, naissance, entree, depart, trimestres):
    resultat = _resultat(simulateur, naissance, (TABLEAU_A, entree), depart=depart)
    assert _trimestres(resultat) == trimestres


def test_les_deux_bonifications_de_la_ratp_font_cinq_ans_au_plus(simulateur):
    """Quinze ans au tableau B, trois ans ; puis l'atelier, huit ans après cinquante ans, quatre ans
    encore : « Le cumul […] ne peut avoir pour effet d'entraîner une bonification totale supérieure à
    cinq ans ». Parti en 2007, deux ans après cinquante ans, il n'en a qu'un de plus."""
    emplois = (TABLEAU_B, (1985, 1)), (TABLEAU_A, (2000, 1))
    assert _trimestres(_resultat(simulateur, 1955, *emplois, depart=(2013, 1))) == 112 + 20
    assert _trimestres(_resultat(simulateur, 1955, *emplois, depart=(2007, 1))) == 88 + 12 + 4


@pytest.mark.parametrize("emploi, entree, trimestres", [
    (SEDENTAIRE, (1985, 1), 160),
    (TABLEAU_B, (2009, 1), 64),
    (TABLEAU_A, (2009, 1), 64),
])
def test_ni_le_sedentaire_ni_l_agent_entre_depuis_2009_n_en_ont(simulateur, emploi, entree, trimestres):
    resultat = _resultat(simulateur, 1963, (emploi, entree), depart=(2025, 1))
    assert _trimestres(resultat) == trimestres


@pytest.mark.parametrize("statut, trimestres", [(CONDUITE, 120), (TABLEAU_B, 120)])
def test_les_reglements_d_avant_juillet_2008_les_donnaient_deja(simulateur, statut, trimestres):
    """Vingt-cinq ans de services, départ en janvier 2005, à cinquante ans : cinq ans de plus."""
    resultat = _resultat(simulateur, 1955, (statut, (1980, 1)), depart=(2005, 1))
    assert _trimestres(resultat) == trimestres


def test_elles_comptent_a_la_duree_d_assurance_de_tous_les_regimes(simulateur):
    """Le conducteur de 1980 à 1995, salarié ensuite jusqu'à soixante-deux ans : quinze ans, douze
    trimestres de plus, vingt-deux ans."""
    resultat = _resultat(simulateur, 1955, (CONDUITE, (1980, 1)), (PRIVE, (1995, 1)), depart=(2017, 1))
    assert resultat.trimestres_valides == 148 + 12


def test_la_decote_compte_les_bonifications(simulateur):
    """Né en 1972, conducteur depuis 1991, il part en janvier 2026, à cinquante-quatre ans : cent
    quarante trimestres de services et vingt de plus, neuf sous les cent soixante-neuf de son droit,
    ouvert en 2024. Il lui en manque onze jusqu'à cinquante-six ans et neuf mois, où la décote de cette
    année-là s'annule : elle en retient neuf."""
    resultat = _resultat(simulateur, 1972, (CONDUITE, (1991, 1)), depart=(2026, 1))
    assert "× 160/169" in _pension(resultat).detail
    assert resultat.taux_liquidation == pytest.approx(0.75 * (1 - 0.0125 * 9), abs=1e-9)


@pytest.mark.parametrize("bonifie, ensuite, surcote", [
    # Trente-sept ans de services et dix-huit trimestres : six au-delà de cent soixante.
    (CONDUITE, AUTRE, 6),
    # Le cinquième de vingt et un ans, seize trimestres et des jours : quatre « trimestres entiers » de
    # plus que cent soixante.
    (TABLEAU_B, SEDENTAIRE, 4),
])
def test_la_surcote_ne_les_compte_plus_depuis_2017(simulateur, bonifie, ensuite, surcote):
    """De 1979 à 2000 dans l'emploi bonifié, puis dans un autre jusqu'à soixante-deux ans. Parti en 2019,
    après quarante ans et cent soixante trimestres : « les bonifications de durée de services […] ne sont
    pas prises en compte » (SNCF, article 13, II ; RATP, article 24, II)."""
    for naissance, depart, attendue in ((1954, (2016, 1), surcote), (1957, (2019, 1), 0)):
        resultat = _resultat(simulateur, naissance, (bonifie, (1979, 1)), (ensuite, (2000, 1)),
                             depart=depart)
        assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + 0.0125 * attendue), abs=1e-9)


@pytest.mark.parametrize("dites, annoncee", [
    ({}, True),
    # Parti avant cinquante ans et entré depuis 2009, il n'a pas de bonification ; ni au tableau B, celle
    # des ateliers.
    ({"debut": "45"}, False),
    ({"statut": TABLEAU_B}, False),
    # Vingt-cinq ans au tableau B font déjà cinq ans.
    ({"statut": TABLEAU_B, "debut": "20", "metier2_statut": TABLEAU_A, "metier2_debut": "45"}, False),
    ({"statut": TABLEAU_B, "debut": "22", "metier2_statut": TABLEAU_A, "metier2_debut": "45"}, True),
])
def test_les_resultats_disent_que_l_agent_du_tableau_a_est_suppose_aux_ateliers(dites, annoncee):
    """Seule « la deuxième partie du tableau A », les ateliers, bonifie les années d'après cinquante ans ;
    le formulaire ne demande que le tableau."""
    corps = rendre("/simuler", {
        "naissance": "1965", "debut": "22", "liquidation": "60", "statut": TABLEAU_A, **dites})[1]
    assert ("<strong>RATP : le calcul vous suppose aux ateliers.</strong>" in corps) == annoncee
