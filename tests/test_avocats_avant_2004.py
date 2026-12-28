"""Les avocats partis avant 2004 : leur retraite ne s'ouvre qu'à soixante-cinq ans.

LA PENSION DE BASE. « Le droit à pension est acquis à tout avocat, lorsque, au moment
où il cesse son activité professionnelle, il a exercé sa profession pendant quarante
ans, stage compris, et qu'il a atteint l'âge de soixante-cinq ans » (R. 723-30 du code
de la sécurité sociale, LEGIARTI000006752415) ; « le droit à pension proportionnelle est
acquis aux avocats et anciens avocats âgés de soixante-cinq ans » (R. 723-35,
LEGIARTI000006752984). Les deux articles codifient l'article 30 du décret n° 55-413 (JO
du 14 avril 1955, p. 3705), récrit par le décret n° 76-1060 (JO du 25 novembre 1976,
p. 6755). Deux exceptions :

- L'INAPTE : « à partir de soixante ans et après vingt ans d'exercice professionnel, en
  cas d'inaptitude permanente à l'exercice de la profession d'avocat » (R. 723-35, 1°,
  et l'article 30 de 1976 ; quinze ans depuis le 1er février 1989). De 1955 à 1976, « la
  retraite proportionnelle pourra être accordée sans conditions d'âge [...] après vingt
  ans d'exercice, si l'avocat se trouve atteint d'une maladie ou d'une blessure [...] le
  rendant définitivement inapte à l'exercice de sa profession » ;

- L'ANCIEN COMBATTANT OU PRISONNIER DE GUERRE. Depuis 1955, le temps passé « dans une
  unité combattante [...], en captivité ou en déportation » s'ajoute à l'âge et au temps
  d'inscription (décret n° 55-413, article 29 ; R. 723-32, LEGIARTI000006752981 et
  LEGIARTI000006752982) ; depuis novembre 1976, à l'avocat inscrit après la guerre, sans
  autre activité auparavant (décret n° 76-1060, article 3). S'y ajoutent alors des âges :
  de soixante-quatre ans, pour six à dix-sept mois de captivité et de services en temps de
  guerre, à soixante ans, pour cinquante-quatre mois (décret n° 76-1061 du 22 novembre
  1976, article 1er, même JO, p. 6758 ; R. 723-33, LEGIARTI000006752419).

LA COMPLÉMENTAIRE, servie depuis 1979, suit la base : « lorsqu'il remplit les conditions
d'âge prévues par la réglementation du régime de base » (règlement annexé au décret
n° 79-316, article 11, LEGIARTI000006772063). Elle prend effet « le premier jour du
trimestre civil suivant celui au cours duquel la demande a été formulée » (article 12,
LEGIARTI000006772064 ; article 17 depuis l'arrêté du 20 juin 2014, JORFARTI000029175827).
Ce règlement n'a pas de minoration ; celui qui en a une ne vaut que pour les « pensions
prenant effet postérieurement au 31 décembre 2005 » (arrêté du 30 décembre 2005,
JORFARTI000001683900).

Depuis 2004, « la liquidation de la pension peut être demandée à partir de l'âge prévu
au premier alinéa de l'article L. 351-1 » (L. 723-10-1, I, LEGIARTI000006744100).
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.web.site import rendre

from outils_pont import SCENARIO_ACTUEL_DU_PORTAGE

#: L'allocation aux vieux travailleurs salariés du 1er avril 1995, en euros par an
#: (décret n° 95-254).
AVTS_AVRIL_1995 = 2519.52

REQUETE = {"age_reference": "fixe_apres_bascule", "bascule": "2026", "conversion_acquis": "reference",
           "emploi": "cor_2026", "enfants": "0", "euros": "2026",
           "indexation": "triple_lock_inverse", "primes": "0", "profil": "plat",
           "projection": "cor_reference", "salaire": "2", "sexe": "H", "stock": "prix",
           "table": "unisexe", "statut": "avocat"}


def saisie(naissance: str, liquidation: str, debut: str = "25", **plus) -> dict:
    """L'avocat né le jour dit, entré à `debut` ans, qui part à l'âge `liquidation`. La
    saisie n'accepte pas d'entrée après quarante ans : il était jusque-là sans activité."""
    entree = ({"debut": debut} if int(debut) <= 40 else
              {"debut": "25", "statut": "sans_activite",
               "metier2_debut": debut, "metier2_statut": "avocat"})
    return {**REQUETE, "naissance": naissance, "liquidation": liquidation, **entree, **plus}


def parti(*de, **plus) -> dict:
    """Ce que le système actuel lui sert."""
    servis, refus = SCENARIO_ACTUEL_DU_PORTAGE([{"cle": "avocat", "requete": saisie(*de, **plus)}], None)
    assert refus == {}, refus
    return servis["avocat"]["actuel"]


def attente(*de, **plus) -> str | None:
    """L'âge que la page des résultats lui dit d'attendre, ou `None`."""
    dite = re.search(r"il faut attendre ([^.<]*)", rendre("/simuler", saisie(*de, **plus))[1])
    return dite and dite[1]


def pension(actuel: dict, regime: str) -> dict:
    return next(p for p in actuel["pensions_par_regime"] if p["regime"] == regime)


def quarantiemes(actuel: dict, naissance: str, liquidation: str) -> float:
    """La pension de base en quarantièmes de l'entière, celle que reçoit au même âge du
    calendrier l'avocat entré à vingt-cinq ans et parti à soixante-cinq."""
    annee = int(naissance[:4]) + int(liquidation)
    entiere = parti(f"{annee - 65}{naissance[4:]}", "65")
    return 40 * pension(actuel, "cnbf")["montant"] / pension(entiere, "cnbf")["montant"]


def annees_d_exercice(actuel: dict) -> float:
    """Les années que la pension de base retient, sur les quarante de l'entière."""
    return int(re.search(r"× (\d+)/160", pension(actuel, "cnbf")["detail"])[1]) / 4


@pytest.mark.parametrize("naissance", ["1905-03-15", "1915-03-15", "1920-03-15", "1935-03-15", "1943-03-15"])
def test_avant_2004_l_avocat_n_a_rien_a_soixante_ans(naissance):
    """Départs demandés le 1er avril 1965, 1975, 1980, 1995 et 2003 : à soixante ans, le
    droit à pension n'est pas acquis."""
    actuel = parti(naissance, "60")
    assert actuel["motif_ouverture"] == "non_ouverte"
    assert not actuel["liquidation_ouverte"]


@pytest.mark.parametrize("naissance", ["1900-03-15", "1910-03-15", "1915-03-15", "1930-03-15", "1938-03-15"])
def test_avant_2004_l_avocat_part_a_soixante_cinq_ans(naissance):
    """Les mêmes dates, cinq ans plus tard dans la vie."""
    actuel = parti(naissance, "65")
    assert actuel["motif_ouverture"] == "age_legal"
    assert actuel["liquidation_ouverte"]


def test_depuis_2004_l_avocat_part_a_soixante_ans():
    """Né le 15 mars 1944, parti le 1er avril 2004."""
    actuel = parti("1944-03-15", "60")
    assert actuel["motif_ouverture"] == "age_legal"
    assert actuel["liquidation_ouverte"]


@pytest.mark.parametrize("naissance, debut, annees", [
    # Le 1er avril 1980, à soixante ans, après trente-cinq ans d'exercice : 35/40.
    ("1920-03-15", "25", 35),
    # Le même, entré à quarante ans : vingt ans d'exercice, le minimum.
    ("1920-03-15", "40", 20),
    # Le 1er janvier 1996 : quinze ans suffisent depuis le 1er février 1989.
    ("1935-12-15", "45", 15),
])
def test_l_avocat_inapte_part_a_soixante_ans(naissance, debut, annees):
    """R. 723-35, 1° : la pension proportionnelle « aux années pendant lesquelles le
    bénéficiaire a exercé la profession ». L'entière est celle de quarante ans
    d'exercice, servie le même jour à l'avocat entré à vingt-cinq ans et parti à
    soixante-cinq."""
    actuel = parti(naissance, "60", debut, inaptitude="oui")
    assert actuel["motif_ouverture"] == "inaptitude"
    assert actuel["liquidation_ouverte"]
    entiere = parti(f"{int(naissance[:4]) - 5}{naissance[4:]}", "65")
    assert pension(actuel, "cnbf")["montant"] == pytest.approx(
        pension(entiere, "cnbf")["montant"] * annees / 40, abs=0.01)
    assert "anticipation" not in pension(actuel, "cnbf_complementaire")["detail"]


@pytest.mark.parametrize("naissance, liquidation, debut, plus", [
    # Le 1er avril 1980, à soixante ans, dix-neuf ans d'exercice.
    ("1920-03-15", "60", "41", {"inaptitude": "oui"}),
    # Le même, ancien prisonnier de guerre, cinquante-quatre mois.
    ("1920-03-15", "60", "41", {"guerre": "54"}),
    # Le 1er avril 1970, à cinquante ans, dix-neuf ans d'exercice.
    ("1920-03-15", "50", "31", {"inaptitude": "oui"}),
])
def test_sans_vingt_ans_d_exercice_l_avocat_ne_devance_pas_soixante_cinq_ans(naissance, liquidation, debut, plus):
    """« À partir de soixante ans et après vingt ans d'exercice professionnel » : sans
    eux, aucune pension de base, donc rien à demander avant soixante-cinq ans."""
    actuel = parti(naissance, liquidation, debut, **plus)
    assert actuel["motif_ouverture"] == "non_ouverte"
    assert not actuel["liquidation_ouverte"]


def test_l_ancien_salarie_inapte_attend_soixante_cinq_ans_pour_ses_points_d_avocat():
    """Salarié de vingt à quarante et un ans, avocat dix-neuf ans, inapte à soixante ans le
    1er avril 1980 : le régime général part ce jour-là, la complémentaire des avocats à
    soixante-cinq ans, l'âge du régime de base."""
    actuel = parti("1920-03-15", "60", "20", inaptitude="oui", statut="salarie_prive_non_cadre",
                   metier2_debut="41", metier2_statut="avocat")
    assert [(d["date_effet"], "regime_general" in d["regimes"], "cnbf_complementaire" in d["regimes"])
            for d in actuel["departs"]] == [("1980-04-01", True, False), ("1985-04-01", False, True)]


def test_les_quarante_ans_de_l_avocat_ne_s_opposent_pas_aux_points_de_l_artisan():
    """Artisan de vingt-sept à quarante-cinq ans, inapte, parti à soixante-quatre ans et
    trois mois le 1er janvier 1991 après 149 trimestres : qu'il ait fini avocat ou salarié,
    ses points d'artisan d'avant 1973 ont les 150 trimestres du décret n° 73-937 (article 3,
    LEGIARTI000006765816) pour seule durée, non les 160 de la pension entière de l'avocat."""
    details = set()
    for metier in ("avocat", "salarie_prive_non_cadre"):
        actuel = parti("1926-09-10", "64.25", "27", inaptitude="oui", statut="artisan",
                       metier2_debut="45", metier2_statut=metier)
        assert actuel["departs"] == []
        details.add(pension(actuel, "cancava_avant_1973")["detail"])
    assert len(details) == 1, details


def test_depuis_1992_l_avocat_inapte_sans_quinze_ans_a_sa_fraction_d_allocation_a_soixante_ans():
    """L. 723-11 : « Les assurés ne justifiant pas d'une durée d'assurance déterminée ont
    droit à une fraction de l'allocation [...] en fonction de cette durée ». Le 1er avril
    1995, douze ans d'exercice sur les quinze qu'il faut."""
    actuel = parti("1935-03-15", "60", "48", inaptitude="oui")
    assert actuel["liquidation_ouverte"]
    assert pension(actuel, "cnbf")["montant"] == pytest.approx(AVTS_AVRIL_1995 * 12 / 15, abs=0.01)


def test_l_ancien_combattant_sans_quinze_ans_attend_soixante_cinq_ans_sa_fraction():
    """L'allocation de qui n'a pas quinze ans d'exercice se sert à « soixante-cinq ans ou
    [à] soixante ans s'ils sont atteints d'une incapacité physique d'exercer la profession »
    (R. 723-56, 1°, LEGIARTI000006752995) ; les âges de l'ancien combattant sont ceux de la
    pension (R. 723-33). Salarié jusqu'à cinquante ans, ses mois de guerre ne s'ajoutent pas
    à son âge : le 1er avril 1995, seul le régime général part."""
    actuel = parti("1935-03-15", "60", "20", statut="salarie_prive_non_cadre", guerre="60",
                   metier2_debut="50", metier2_statut="avocat")
    assert [(d["date_effet"], "regime_general" in d["regimes"], "cnbf" in d["regimes"])
            for d in actuel["departs"]] == [("1995-04-01", True, False), ("2000-04-01", False, True)]


@pytest.mark.parametrize("naissance, liquidation, debut, annees", [
    # Le 1er avril 1970, à cinquante ans, après vingt-cinq ans d'exercice.
    ("1920-03-15", "50", "25", 25),
    # Le 1er avril 1965, à cinquante-cinq ans, après vingt-cinq ans : trente ans ne sont
    # demandés qu'à l'avocat valide.
    ("1910-03-15", "55", "30", 25),
])
def test_de_1955_a_1976_l_avocat_inapte_part_sans_condition_d_age(naissance, liquidation, debut, annees):
    """Décret n° 55-413, article 30, « après vingt ans d'exercice »."""
    actuel = parti(naissance, liquidation, debut, inaptitude="oui")
    assert actuel["motif_ouverture"] == "inaptitude"
    annee = int(naissance[:4]) + int(liquidation)
    entiere = parti(f"{annee - 65}{naissance[4:]}", "65")
    assert pension(actuel, "cnbf")["montant"] == pytest.approx(
        pension(entiere, "cnbf")["montant"] * annees / 40, abs=0.01)


@pytest.mark.parametrize("mois, age", [("54", 60), ("42", 61), ("30", 62), ("18", 63), ("6", 64)])
def test_l_avocat_ancien_combattant_part_a_l_age_de_ses_mois(mois, age):
    """Décret n° 76-1061, article 1er. Né le 15 mars 1920 : ouvert à l'âge du palier,
    fermé trois mois plus tôt."""
    assert parti("1920-03-15", str(age), guerre=mois)["liquidation_ouverte"]
    assert not parti("1920-03-15", f"{age - 0.25}", guerre=mois)["liquidation_ouverte"]


@pytest.mark.parametrize("naissance, liquidation, debut, mois, annees", [
    # Le 1er avril 1975, à soixante ans : soixante mois de captivité font soixante-cinq ans
    # d'âge, et trente-cinq ans d'exercice de trente.
    ("1915-03-15", "60", "30", "60", 35),
    # Le 1er avril 1965 : trente ans sont demandés, vingt-cinq faits.
    ("1905-03-15", "60", "35", "60", 30),
    # Inscrit avant la guerre, le texte de 1955 ajoute de même : le 1er avril 1968, à
    # soixante-trois ans, trente-huit ans et vingt-quatre mois.
    ("1905-03-15", "63", "25", "24", 40),
    # Le 1er avril 1979, à cinquante-neuf ans : soixante-douze mois, plus que le palier de
    # soixante ans.
    ("1920-03-15", "59", "30", "72", 35),
    # Le 1er avril 1980, à l'âge du palier : il ne renonce qu'à « la bonification d'âge »
    # (article 29-1), quatre ans et demi s'ajoutent à trente, et la demie compte pour un an.
    ("1920-03-15", "60", "30", "54", 35),
    # Inscrit en 1939, avant la guerre : depuis novembre 1976, rien ne s'ajoute plus.
    ("1914-03-15", "63", "25", "60", 38),
])
def test_le_temps_de_guerre_s_ajoute_a_l_age_et_a_l_exercice(naissance, liquidation, debut, mois, annees):
    """Décret n° 55-413, article 29 : « pourront ajouter à leur âge et à leur temps
    d'inscription le temps qu'ils auront passé dans une unité combattante [...], en
    captivité ou en déportation » ; décret n° 76-1060, article 3 : « aux avocats dont
    l'inscription à un barreau est postérieure à leur mobilisation »."""
    actuel = parti(naissance, liquidation, debut, guerre=mois)
    assert actuel["liquidation_ouverte"]
    assert quarantiemes(actuel, naissance, liquidation) == pytest.approx(annees, abs=0.001)


def test_le_temps_de_guerre_ne_s_ajoute_pas_a_qui_a_travaille_avant_le_barreau():
    """« À la condition qu'ils n'aient exercé antérieurement aucune activité professionnelle
    quelle qu'elle soit » : salarié de vingt-cinq à trente ans, avocat trente ans."""
    actuel = parti("1920-03-15", "60", "25", guerre="54", statut="salarie_prive_non_cadre",
                   metier2_debut="30", metier2_statut="avocat")
    assert quarantiemes(actuel, "1920-03-15", "60") == pytest.approx(30, abs=0.001)


def test_le_temps_de_guerre_s_ajoute_aussi_a_l_age_de_l_inapte():
    """« Les avocats peuvent ajouter à leur âge » : le texte ne distingue pas l'inapte. Né le
    15 mars 1922, inscrit à vingt-quatre ans après deux ans de captivité, il a soixante ans
    comptés le 1er avril 1980, à cinquante-huit ; trente-quatre ans d'exercice et deux."""
    actuel = parti("1922-03-15", "58", "24", guerre="24", inaptitude="oui")
    assert actuel["liquidation_ouverte"]
    assert annees_d_exercice(actuel) == 36
    assert not parti("1922-03-15", "57.75", "24", guerre="24", inaptitude="oui")["liquidation_ouverte"]


def test_soixante_mois_de_captivite_n_ouvrent_pas_avant_soixante_ans():
    """Né le 15 mars 1915 : fermé trois mois plus tôt."""
    assert not parti("1915-03-15", "59.75", "30", guerre="60")["liquidation_ouverte"]


@pytest.mark.parametrize("naissance, liquidation, debut, plus, annees", [
    # Vingt ans d'exercice, de mars à mars : l'année civile n'en coupe rien.
    ("1915-02-15", "65", "45", {}, 20),
    ("1920-02-15", "50", "30", {"inaptitude": "oui"}, 20),
    ("1925-02-15", "60", "40", {"inaptitude": "oui"}, 20),
    # Trente-cinq ans et trois mois, trente-cinq ans et six mois.
    ("1920-03-15", "65.25", "30", {}, 35),
    ("1920-03-15", "65.5", "30", {}, 36),
])
def test_l_exercice_se_compte_en_annees(naissance, liquidation, debut, plus, annees):
    """« Pour la liquidation de la pension de retraite il ne sera pas tenu compte des
    fractions de temps inférieures à six mois. Les fractions de temps égales ou
    supérieures à six mois compteront pour un an » (décret n° 55-413, article 31 ;
    R. 723-38, jusqu'en 2003)."""
    actuel = parti(naissance, liquidation, debut, **plus)
    assert actuel["liquidation_ouverte"]
    assert annees_d_exercice(actuel) == annees


@pytest.mark.parametrize("naissance, liquidation, debut, plus, annees", [
    # Quarante ans d'inscription, dont cinq de maladie, ou un congé de maternité.
    ("1930-03-15", "65", "25", {"interruptions": "1980:1984:maladie"}, 40),
    ("1930-03-15", "65", "25", {"interruptions": "1960:1960:maternite", "sexe": "F"}, 40),
    # L'inapte de soixante ans, le 1er avril 1988 : vingt-deux ans, dont quatre de maladie.
    ("1928-03-15", "60", "38", {"interruptions": "1984:1987:maladie", "inaptitude": "oui"}, 22),
    # L'invalidité définitive ne compte pas dans la pension.
    ("1930-03-15", "65", "25", {"interruptions": "1980:1984:invalidite"}, 35),
    # Elle complète les vingt ans du droit : seize d'exercice, six d'invalidité.
    ("1928-03-15", "60", "38", {"interruptions": "1982:1987:invalidite", "inaptitude": "oui"}, 20),
])
def test_la_maladie_est_d_exercice_l_invalidite_parfait_les_vingt_ans(
        naissance, liquidation, debut, plus, annees):
    """« Le bénéficiaire de l'allocation temporaire est considéré comme s'il était en
    activité pour la liquidation des pensions de vieillesse » (R. 723-54,
    LEGIARTI000006752460) ; « Le temps d'invalidité définitive n'est considéré comme durée
    d'exercice de la profession que pour parfaire la durée minimale d'exercice donnant
    droit à une pension de retraite proportionnelle » (R. 723-55, LEGIARTI000006752462)."""
    actuel = parti(naissance, liquidation, debut, **plus)
    assert actuel["liquidation_ouverte"]
    assert annees_d_exercice(actuel) == annees


def test_l_invalidite_ne_parfait_que_les_quinze_ans_qu_elle_fait_atteindre():
    """Inscrit à cinquante ans, invalide de 1990 à 1994 : dix ans en tout, moins que les
    quinze de la pension proportionnelle. La fraction de l'allocation reste celle de ses
    cinq ans d'exercice."""
    actuel = parti("1935-03-15", "60", "50", interruptions="1990:1994:invalidite", inaptitude="oui")
    assert pension(actuel, "cnbf")["montant"] == pytest.approx(AVTS_AVRIL_1995 * 5 / 15, abs=0.01)


def test_l_invalide_part_a_soixante_ans():
    """« Les avocats en état d'incapacité permanente d'exercer leur profession [...]
    bénéficient, [...] jusqu'à l'âge de soixante ans, d'une pension d'invalidité »
    (R. 723-55) ; à soixante ans, « en cas d'inaptitude permanente à l'exercice de la
    profession », la pension proportionnelle s'ouvre (R. 723-35, 1°), et la complémentaire
    aux mêmes « conditions d'âge » (règlement, article 11)."""
    actuel = parti("1928-03-15", "60", "38", interruptions="1982:1988:invalidite")
    assert actuel["liquidation_ouverte"]
    assert annees_d_exercice(actuel) == 20
    assert pension(actuel, "cnbf_complementaire")["montant"] > 0
    assert not parti("1928-03-15", "59", "38", interruptions="1982:1987:invalidite")["liquidation_ouverte"]


@pytest.mark.parametrize("naissance, liquidation, pensionne", [
    ("1928-03-15", "60", "1982-04"),
    # Le 1er janvier 2003, après avoir plaidé toute l'année où sa pension a commencé.
    ("1941-12-15", "61", "2002-01"),
])
def test_l_invalide_revenu_au_barreau_attend_soixante_cinq_ans(naissance, liquidation, pensionne):
    """« Le service de la pension d'invalidité est supprimé ou suspendu en cas de reprise
    d'une activité professionnelle » (R. 723-55) : il a plaidé jusqu'au départ qu'il demande."""
    assert not parti(naissance, liquidation, "30", invalidite=pensionne)["liquidation_ouverte"]


def test_l_invalide_d_un_autre_regime_attend_l_age_de_l_avocat_valide():
    """R. 723-55 est la pension d'invalidité des « avocats ». Avocat de vingt-cinq à
    quarante-sept ans, puis salarié, invalide à cinquante-trois ans : la sienne est du régime
    général, qui part seul le 1er avril 1988."""
    actuel = parti("1928-03-15", "60", metier2_debut="47", metier2_statut="salarie_prive_non_cadre",
                   interruptions="1982:1988:invalidite")
    assert [(d["date_effet"], "regime_general" in d["regimes"], "cnbf" in d["regimes"])
            for d in actuel["departs"]] == [("1988-04-01", True, False), ("1993-04-01", False, True)]


@pytest.mark.parametrize("naissance, annees", [("1936-03-15", 38), ("1937-03-15", 40)])
def test_le_service_national_compte_depuis_la_loi_du_21_decembre_2001(naissance, annees):
    """« Toute période de service national légal, de mobilisation ou de captivité est, sans
    condition préalable, assimilée à une période d'assurance pour l'ouverture du droit et la
    liquidation des avantages vieillesse » (L. 161-19, rédigé le 26 décembre 2001,
    LEGIARTI000006740717) : deux ans d'appel comptent au départ du 1er avril 2002, non à
    celui du 1er avril 2001."""
    appel = int(naissance[:4]) + 26
    actuel = parti(naissance, "65", interruptions=f"{appel}:{appel + 1}:service_militaire")
    assert annees_d_exercice(actuel) == annees


def test_les_annees_sans_activite_ne_sont_pas_d_exercice():
    """Avocat de vingt-cinq à cinquante ans, il part à soixante-cinq : vingt-cinq ans."""
    actuel = parti("1920-03-15", "65", "25", metier2_debut="50", metier2_statut="sans_activite")
    assert annees_d_exercice(actuel) == 25


def test_dix_neuf_ans_et_neuf_mois_ne_font_pas_vingt_ans_d_exercice():
    """L'arrondi est celui de « la liquidation » ; le droit, lui, demande vingt ans
    accomplis : inscrit à quarante-six ans, il les a à soixante-six, en 1986."""
    assert pension(parti("1920-03-15", "65.75", "46"), "cnbf")["montant"] == 0
    assert annees_d_exercice(parti("1920-03-15", "66", "46")) == 20


@pytest.mark.parametrize("naissance, liquidation, taux", [
    # Le 1er avril 2004 et le 1er octobre 2005, à soixante ans ; le 1er avril 2004, à
    # soixante-trois : vingt trimestres avant soixante-cinq ans, puis huit, 1,25 % chacun.
    ("1944-03-15", "60", 75), ("1945-09-15", "60", 75), ("1941-03-15", "63", 90)])
def test_en_2004_et_2005_la_complementaire_n_a_pas_de_minoration(naissance, liquidation, taux):
    """La base, elle, a celle de la loi de 2003 : le règlement de 1979 n'en a pas, et le
    suivant ne vaut que pour les « pensions prenant effet postérieurement au 31 décembre
    2005 »."""
    actuel = parti(naissance, liquidation)
    assert actuel["liquidation_ouverte"]
    assert f"taux {taux}.000%" in pension(actuel, "cnbf")["detail"]
    assert "anticipation" not in pension(actuel, "cnbf_complementaire")["detail"]


def test_depuis_2006_la_complementaire_est_minoree_comme_la_base():
    """Né le 15 décembre 1945, parti le 1er janvier 2006 : vingt trimestres avant
    soixante-cinq ans, 1,25 % chacun (règlement, article 11-1)."""
    actuel = parti("1945-12-15", "60")
    assert "taux 75.000%" in pension(actuel, "cnbf")["detail"]
    assert "anticipation 0.7500" in pension(actuel, "cnbf_complementaire")["detail"]


@pytest.mark.parametrize("naissance, liquidation", [
    ("1943-10-15", "60"), ("1943-11-15", "60"), ("1941-10-15", "62")])
def test_la_pension_demandee_fin_2003_commence_sous_la_loi_de_2004(naissance, liquidation):
    """Demandée pour novembre ou décembre 2003, elle ne prend effet que « au premier jour du
    trimestre civil qui suit la demande de l'intéressé, sous réserve que les conditions
    d'attribution soient remplies » (R. 723-44, LEGIARTI000006752992) : le 1er janvier 2004,
    où soixante ans suffisent."""
    actuel = parti(naissance, liquidation)
    assert actuel["liquidation_ouverte"]
    assert actuel["motif_ouverture"] == "age_legal"
    assert {(d["date_effet"], *sorted(d["regimes"])) for d in actuel["departs"]} == {
        ("2004-01-01", "cnbf", "cnbf_complementaire")}


def test_la_pension_demandee_fin_1976_commence_sous_le_decret_de_novembre():
    """L'inapte de cinquante ans qui la demande pour le 1er novembre 1976 la recevrait le
    1er janvier 1977, où il en faut soixante."""
    actuel = parti("1926-10-15", "50", inaptitude="oui")
    assert not actuel["liquidation_ouverte"]
    assert actuel["departs"] == []
    assert attente("1926-10-15", "50", inaptitude="oui") == "60 ans"


def test_le_resume_decrit_la_pension_que_le_trimestre_civil_reporte():
    """Avocat inapte à cinquante ans, salarié avant : sa pension d'avocat commence le
    1er avril 1970, celle du régime général à soixante ans. Le départ déclaré, le 1er mars,
    est celui de l'avocat."""
    actuel = parti("1920-02-15", "50", "20", inaptitude="oui", statut="salarie_prive_non_cadre",
                   metier2_debut="25", metier2_statut="avocat")
    assert [d["date_effet"] for d in actuel["departs"]] == ["1970-04-01", "1980-03-01"]
    assert actuel["motif_ouverture"] == "inaptitude"


@pytest.mark.parametrize("naissance, liquidation, debut, plus, age", [
    # Soixante ans en 2003 : soixante suffisent le 1er janvier 2004 (L. 723-10-1, I).
    ("1943-03-15", "60", "25", {}, "60 ans et 9 mois"),
    ("1939-03-15", "64", "25", {}, "64 ans et 9 mois"),
    # Un an plus tôt, soixante-cinq ans viennent avant 2004.
    ("1938-03-15", "64", "25", {}, "65 ans"),
    # Inapte, dix-sept ans d'exercice, soixante ans le 15 décembre 1988 : quinze suffisent
    # depuis le 1er février 1989, et la pension commence le 1er avril.
    ("1928-12-15", "60", "43", {"inaptitude": "oui"}, "60 ans et 3 mois"),
])
def test_la_page_dit_l_age_ou_le_droit_s_ouvre(naissance, liquidation, debut, plus, age):
    assert not parti(naissance, liquidation, debut, **plus)["liquidation_ouverte"]
    assert attente(naissance, liquidation, debut, **plus) == age


@pytest.mark.parametrize("naissance, effet", [
    # Soixante-cinq ans le 15 avril 1995 : le deuxième trimestre s'achève le 30 juin.
    ("1930-04-15", "1995-07-01"),
    # Soixante-cinq ans le 15 mai 2025 : la règle de 1979 est aujourd'hui l'article 17.
    ("1960-05-15", "2025-07-01"),
])
def test_les_deux_pensions_de_l_avocat_commencent_au_trimestre_civil(naissance, effet):
    """R. 723-43 puis R. 653-8 pour la base, article 12 puis 17 du règlement pour la
    complémentaire."""
    departs = parti(naissance, "65")["departs"]
    assert {regime: d["date_effet"] for d in departs for regime in d["regimes"]} == {
        "cnbf": effet, "cnbf_complementaire": effet}
