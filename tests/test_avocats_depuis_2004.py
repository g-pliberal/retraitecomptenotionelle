"""Les pensions que la loi sert sans réduction aux avocats, et aux libéraux, depuis 2004.

« Sont liquidées sans coefficient de réduction, même s'ils ne justifient pas de la durée
d'assurance prévue au deuxième alinéa de l'article L. 723-10-1, les pensions de retraite :
[...] 2° Des avocats ayant atteint l'âge prévu au premier alinéa de l'article L. 723-10-1
et relevant de l'une des catégories suivantes : - reconnus atteints d'une incapacité
physique d'exercer leur profession [...] ; - grands invalides [...] ; - anciens déportés
et internés titulaires de la carte de déporté ou interné de la Résistance ou de la carte
de déporté ou interné politique ; - personnes mentionnées au 5° de l'article L. 351-8 »
(L. 723-10-2 du code de la sécurité sociale, LEGIARTI000006744101, puis L. 653-4,
LEGIARTI000037057614). L. 643-4 (LEGIARTI000006743792) l'écrit dans les mêmes termes pour
la base des libéraux ; l'inapte y est celui de `test_cnavpl_inaptitude.py`.

Le 5° de L. 351-8 nomme les anciens prisonniers de guerre et les anciens combattants, à
l'âge que D. 351-2 donne à leurs mois. Le ministère le dit des libéraux comme du régime
général : soixante ans pour cinquante-quatre mois, « soixante et un ans, si la durée [...]
est d'au moins quarante-deux mois ; soixante-deux ans, si cette durée est d'au moins trente
mois ; soixante-trois ans, si cette durée est d'au moins dix-huit mois ; ou soixante-quatre
ans, si cette durée est d'au moins six mois » (réponse à la question écrite n° 58667, JO
Assemblée nationale du 24 avril 2007, p. 3987).

Aux autres, 1,25 % de moins par trimestre, vingt au plus, le moindre de ceux qui séparent de
l'âge du taux plein et de ceux qui manquent à la durée (R. 723-38, LEGIARTI000006752428).

LA COMPLÉMENTAIRE « est servie au même âge et au même taux que la retraite de base » (site de
la caisse, « Demande de liquidation, calcul des droits », lu le 28 décembre 2026) : le
règlement la réduit depuis 2006 « dans les mêmes conditions et limites que celles prévues
pour le régime de retraite de base par le troisième alinéa de l'article L. 723-10-1 et ses
dispositions d'application » (article 11-1, JORFARTI000018557895).
"""

from __future__ import annotations

import pytest

from test_avocats_avant_2004 import parti, pension

BASE = {"avocat": "cnbf", "profession_liberale": "cnavpl"}


@pytest.mark.parametrize("naissance, liquidation, debut, reduction", [
    # Le 1er avril 2008, à soixante ans : vingt trimestres avant soixante-cinq ans, et
    # vingt de moins que les cent soixante.
    ("1948-03-15", "60", "25", 0.25),
    # Le 1er avril 2013, à soixante-trois ans : huit trimestres avant soixante-cinq ans.
    ("1950-03-15", "63", "30", 0.10),
    # Le 1er avril 2019, à soixante-deux ans : vingt trimestres avant soixante-sept ans.
    ("1957-03-15", "62", "27", 0.25),
])
def test_l_avocat_inapte_n_a_ni_l_age_ni_la_duree_a_attendre(naissance, liquidation, debut, reduction):
    valide = parti(naissance, liquidation, debut)
    inapte = parti(naissance, liquidation, debut, inaptitude="oui")
    for regime in ("cnbf", "cnbf_complementaire"):
        assert pension(inapte, regime)["montant"] == pytest.approx(
            pension(valide, regime)["montant"] / (1 - reduction), abs=0.02), regime


def test_en_2005_seule_la_base_de_l_avocat_etait_reduite():
    """La complémentaire n'a de minoration que pour les « pensions prenant effet
    postérieurement au 31 décembre 2005 » (JORFARTI000001683900)."""
    valide = parti("1944-12-15", "60", "25")
    inapte = parti("1944-12-15", "60", "25", inaptitude="oui")
    assert pension(inapte, "cnbf")["montant"] == pytest.approx(
        pension(valide, "cnbf")["montant"] / 0.75, abs=0.02)
    assert pension(inapte, "cnbf_complementaire") == pension(valide, "cnbf_complementaire")


def test_depuis_septembre_2023_l_avocat_inapte_part_a_soixante_deux_ans():
    """« L'âge prévu au IV de l'article L. 653-2 est celui prévu à l'article D. 351-1-14 »
    (D. 653-8, LEGIARTI000047634730) : soixante-deux ans, quand l'âge légal de l'avocat né en
    mars 1963 est de soixante-deux ans et neuf mois. Le 1er juillet 2025, à soixante-deux ans
    et trois mois, trente-cinq ans et trois mois d'exercice sur 170 trimestres, du forfait de
    18 964 € (barème CNBF 2025)."""
    assert not parti("1963-03-15", "62.25", "27")["liquidation_ouverte"]
    assert not parti("1963-03-15", "61.75", "27", inaptitude="oui")["liquidation_ouverte"]
    inapte = parti("1963-03-15", "62.25", "27", inaptitude="oui")
    assert inapte["motif_ouverture"] == "inaptitude"
    assert pension(inapte, "cnbf")["montant"] == pytest.approx(18_964 * 141 / 170, abs=0.01)
    assert "coefficient" not in pension(inapte, "cnbf_complementaire")["detail"]


def test_l_avocat_que_son_invalidite_arrete_est_inapte_a_sa_profession():
    """La caisse sert la pension d'invalidité aux « avocats en état d'incapacité permanente
    d'exercer leur profession », jusqu'à l'âge de la retraite (R. 653-22,
    LEGIARTI000038770396) : ceux que L. 653-4 dispense de réduction. Invalide depuis 2010, à
    soixante-deux ans le 1er avril 2020 : trente-cinq ans validés sur 167 trimestres, du
    forfait de 17 169 € (barème CNBF 2020)."""
    invalide = parti("1958-03-15", "62", "27", interruptions="2010:2020:invalidite")
    assert pension(invalide, "cnbf")["montant"] == pytest.approx(17_169 * 140 / 167, abs=0.01)
    assert "coefficient" not in pension(invalide, "cnbf_complementaire")["detail"]


@pytest.mark.parametrize("naissance, liquidation, pensionne, arret", [
    ("1955-03-15", "62", "2005-04", "2006:2017:invalidite"),
    # Parti le 1er janvier 2017, il a plaidé toute l'année où sa pension a commencé.
    ("1954-12-15", "62", "2016-01", "2016:2017:invalidite"),
    # Celui qui ne plaide plus l'année d'après, et part le 1er janvier 2019.
    ("1954-12-15", "64", "2016-06", "2017:2019:sans_activite"),
])
def test_l_avocat_invalide_qui_exerce_encore_garde_la_reduction(naissance, liquidation, pensionne, arret):
    """« Le service de la pension d'invalidité est supprimé ou suspendu en cas de reprise
    d'une activité professionnelle » (R. 653-22) : l'avocat pensionné qui a plaidé jusqu'à
    son départ n'est pas « plus en mesure d'exercer » (L. 653-6), et l'est s'il s'est arrêté."""
    exerce = parti(naissance, liquidation, "30", invalidite=pensionne)
    assert exerce["pensions_par_regime"] == parti(naissance, liquidation, "30")["pensions_par_regime"]
    arrete = parti(naissance, liquidation, "30", invalidite=pensionne, interruptions=arret)
    assert "coefficient" not in pension(arrete, "cnbf_complementaire")["detail"]
    assert "taux 100.000%" in pension(arrete, "cnbf")["detail"]


def test_l_invalide_d_un_autre_metier_garde_la_reduction_de_l_avocat():
    """L'incapacité est celle « d'exercer la profession d'avocat » (L. 653-6,
    LEGIARTI000037057622). Avocat quinze ans, puis salarié, invalide depuis 2010 : la caisse
    des avocats n'a pas eu à le reconnaître inapte."""
    saisie = {"metier2_debut": "42", "metier2_statut": "salarie_prive_non_cadre"}
    invalide = parti("1958-03-15", "62", "27", interruptions="2010:2020:invalidite", **saisie)
    inapte = parti("1958-03-15", "62", "27", interruptions="2010:2020:invalidite",
                   inaptitude="oui", **saisie)
    assert pension(invalide, "cnbf")["montant"] == pytest.approx(
        pension(inapte, "cnbf")["montant"] * 0.75, abs=0.02)


@pytest.mark.parametrize("statut", BASE)
@pytest.mark.parametrize("naissance, liquidation, titre, reduction", [
    # Le 1er avril 2004, à soixante-trois ans, huit trimestres avant soixante-cinq ans :
    # vingt-sept mois en Algérie.
    ("1941-03-15", "63", {"guerre": "27"}, 0.10),
    # Le 1er avril 2006, à soixante-quatre ans : huit mois.
    ("1942-03-15", "64", {"guerre": "8"}, 0.05),
    # Le 1er avril 2004, à soixante ans : interné enfant.
    ("1944-03-15", "60", {"deporte": "oui"}, 0.25),
])
def test_l_ancien_combattant_et_l_interne_n_ont_pas_de_reduction(statut, naissance, liquidation, titre, reduction):
    valide = parti(naissance, liquidation, "30", statut=statut)
    titulaire = parti(naissance, liquidation, "30", statut=statut, **titre)
    assert pension(titulaire, BASE[statut])["montant"] == pytest.approx(
        pension(valide, BASE[statut])["montant"] / (1 - reduction), abs=0.02)


@pytest.mark.parametrize("statut", BASE)
def test_l_ancien_combattant_a_les_ages_du_decret_sans_les_deux_ans_de_la_cnav(statut):
    """« Soixante-quatre ans pour ceux dont la durée de captivité et des services militaires
    en temps de guerre a été de six à dix-sept mois » (D. 351-2, LEGIARTI000006736530,
    inchangé jusqu'en 2024). « En pratique [...] il était ajouté à chaque âge [...] deux
    années de plus » (circulaire Cnav n° 2024-29) ne dit que la pratique de cette caisse. Huit
    mois : le 1er avril 2019, à soixante-quatre ans, douze trimestres avant soixante-sept."""
    valide = parti("1955-03-15", "64", "30", statut=statut)
    ancien = parti("1955-03-15", "64", "30", statut=statut, guerre="8")
    assert pension(ancien, BASE[statut])["montant"] == pytest.approx(
        pension(valide, BASE[statut])["montant"] / 0.85, abs=0.02)


def test_depuis_2006_la_complementaire_de_l_avocat_ancien_combattant_suit_sa_base():
    valide = parti("1942-03-15", "64", "30")
    ancien = parti("1942-03-15", "64", "30", guerre="8")
    assert pension(ancien, "cnbf_complementaire")["montant"] == pytest.approx(
        pension(valide, "cnbf_complementaire")["montant"] / 0.95, abs=0.02)


@pytest.mark.parametrize("statut", BASE)
def test_vingt_sept_mois_ne_suffisent_pas_a_soixante_deux_ans(statut):
    """Trente mois à soixante-deux ans : le 1er avril 2004, douze trimestres de moins."""
    valide = parti("1942-03-15", "62", "30", statut=statut)
    ancien = parti("1942-03-15", "62", "30", statut=statut, guerre="27")
    assert pension(ancien, BASE[statut]) == pension(valide, BASE[statut])
