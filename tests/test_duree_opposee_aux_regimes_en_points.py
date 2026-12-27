"""La durée requise qu'un régime en points oppose est celle de son texte, non celle du
régime spécial où la carrière a commencé (fiche ``duree_opposee_aux_regimes_en_points``).

Chaque coefficient attendu se pose à la main depuis le texte cité au-dessus du test.
"""
import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier


@pytest.fixture(scope="module")
def simulateur():
    return Simulateur()


def _liquider(s, naissance, age, *metiers):
    c = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, jour_naissance=15, age_liquidation=age,
        macro=s.macro, metiers=[Metier(*metier) for metier in metiers])
    resultat = s.scenario_actuel.calculer(c)
    return resultat, {p.regime: p.detail for p in resultat.pensions_par_regime}


@pytest.mark.parametrize("statut", ["agent_sncf", "agent_ratp_sedentaire", "marin"])
@pytest.mark.parametrize("metier, regimes", [
    ("profession_liberale", ["cnavpl", "cipav_complementaire"]),
    ("avocat", ["cnbf_complementaire"]),
])
def test_le_regime_special_ne_change_pas_la_duree_opposee_au_liberal(
        simulateur, statut, metier, regimes):
    # Né en janvier 1960 : 167 trimestres (L. 161-17-3), que L. 643-3, I, oppose au libéral
    # « dans le présent régime et dans un ou plusieurs autres ». De 24 à 62 ans, 152 : il en
    # manque 15, moins que les 20 qui séparent 62 ans de 67 ; à 1,25 % l'un (R. 643-7),
    # 18,75 % de minoration.
    resultat, details = _liquider(
        simulateur, 1960, 62.0, (statut, 24.0, 1.5), (metier, 40.0, 2.0))
    assert resultat.trimestres_valides == 152
    for regime in regimes:
        assert "coefficient d'anticipation 0.8125" in details[regime]


def test_la_duree_requise_affichee_est_celle_que_la_base_liberale_oppose(simulateur):
    # Les 154 trimestres de la RATP ne donnent pas le taux plein à la CNAVPL.
    resultat, _ = _liquider(
        simulateur, 1960, 62.0, ("agent_ratp", 24.0, 1.5), ("profession_liberale", 40.0, 2.0))
    assert resultat.trimestres_requis == 167


def test_le_regime_special_ne_change_pas_la_duree_opposee_a_l_exploitant_agricole(simulateur):
    # L. 732-25 du code rural : la durée de L. 161-17-3, 167 trimestres pour le né en 1960.
    # 156 validés, 11 manquants à 1,25 % : 13,75 % de minoration.
    resultat, details = _liquider(
        simulateur, 1960, 62.0, ("agent_sncf", 24.0, 1.5), ("exploitant_agricole", 40.0, 2.0))
    assert resultat.trimestres_valides == 156
    assert "coefficient d'anticipation 0.8625" in details["msa_non_salaries"]


def test_les_cent_vingt_trimestres_des_mines_n_exonerent_pas_la_carcom(simulateur):
    # Mineur né en janvier 1945, parti en janvier 2007 avec 140 trimestres : l'Arrco
    # demande les 160 du régime général (R. 351-27 ; accord du 13 novembre 2003), non les
    # 120 des mines. À 62 ans, trois ans avant 65 : 12 trimestres à 1 %, soit 0,88.
    resultat, details = _liquider(simulateur, 1945, 62.0, ("mineur", 27.0, 1.5))
    assert resultat.trimestres_valides == 140
    assert "coefficient d'anticipation 0.8800" in details["carcom"]


def test_depuis_2009_l_exploitant_ne_en_1947_doit_la_duree_du_taux_plein(simulateur):
    # R. 732-39 du code rural : 158 trimestres au né en 1947 « pour les pensions prenant
    # effet avant le 1er janvier 2009 », puis la limite du deuxième alinéa de L. 351-1,
    # celle du taux plein, 160 aux nés avant 1949. Parti en janvier 2009, à 62 ans, avec
    # 156 trimestres : 4 manquants, et non 2, à 2 % l'un pour le né en 1947 (R. 732-61).
    resultat, details = _liquider(
        simulateur, 1947, 62.0,
        ("salarie_prive_non_cadre", 24.0, 1.5), ("exploitant_agricole", 40.0, 2.0))
    assert resultat.trimestres_valides == 156
    assert "coefficient d'anticipation 0.9200" in details["msa_non_salaries"]


def test_l_agirc_arrco_suit_la_base_de_nouvelle_caledonie(simulateur):
    # Circulaire Agirc-Arrco 2020-02-DRJ, fiche 3 : sans coefficient au même âge que le
    # régime de base de Nouvelle-Calédonie. Né en 1964, entré à 24 ans, parti à 61.
    _, details = _liquider(simulateur, 1964, 61.0, ("salarie_nouvelle_caledonie", 24.0, 1.5))
    [complementaire] = [d for r, d in details.items() if r.startswith("agirc_arrco")]
    assert "anticipation" not in complementaire


@pytest.mark.parametrize("naissance, manquants, coefficient", [
    (1943, 8, "0.9000"), (1950, 10, "0.8750"), (1952, 12, "0.8500")])
def test_un_trimestre_manquant_coute_autant_a_tous_les_liberaux(
        simulateur, naissance, manquants, coefficient):
    # R. 643-7, depuis 2004 : « Le coefficient de minoration est égal à 1,25 % par
    # trimestre manquant », sans le barème par génération du régime général (2,5 % au né en
    # 1943, 1,625 % en 1950, 1,375 % en 1952). De 24 à 62 ans, 152 trimestres ; il en faut
    # 160 au né en 1943, 162 en 1950, 164 en 1952 (loi n° 2003-775, article 5) : il en
    # manque moins que de 62 à 65 ans, l'âge du taux plein, ou 65 ans et neuf mois en 1952.
    resultat, details = _liquider(
        simulateur, naissance, 62.0,
        ("salarie_prive_non_cadre", 24.0, 1.5), ("profession_liberale", 40.0, 2.0))
    assert resultat.trimestres_requis - resultat.trimestres_valides == manquants
    assert f"coefficient d'anticipation {coefficient}" in details["cnavpl"]
