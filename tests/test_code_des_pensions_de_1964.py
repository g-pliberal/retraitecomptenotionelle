"""Le code des pensions civiles et militaires de 1964 et son régime transitoire.

Loi n° 64-1339 du 26 décembre 1964 (JO du 30 décembre 1964, p. 11835-11849),
transcrite dans ``data/reference/textes/apportes/`` depuis le fac-similé du
Journal officiel. Le code qu'elle annexe prend effet au 1er décembre 1964
(art. 1er) ; ses articles L. 24 et L. 25 donnent l'âge de la pension civile,
soixante ans, cinquante-cinq après quinze ans de services actifs, et
cinquante ans à l'officier qui n'a pas vingt-cinq ans de services. La loi y
ajoute deux mesures transitoires, que les attendus suivent :

* **art. 7** : « jusqu'à la date d'expiration de la troisième année à compter
  de la date de la promulgation de la présente loi, l'âge exigé pour l'entrée
  en jouissance d'une pension civile est réduit pour les femmes fonctionnaires
  d'un an pour chacun des enfants qu'elles ont eus » — promulguée le 26
  décembre 1964, jusqu'au 26 décembre 1967 ;
* **art. 9** : « les officiers comptant moins de vingt-cinq ans de services
  effectifs, qui seront radiés des cadres avant le 1er janvier 1967, entreront
  en jouissance de leur pension au jour où ils auraient atteint vingt-cinq ans
  de services ou la limite d'âge en vigueur à la date de leur radiation des
  cadres » — et non à cinquante ans (L. 25, 2°). La limite d'âge de
  l'officier, avant le statut de 1972, est celle que la fiche
  ``limite_age_militaires`` présume, cinquante-sept ans.

Les âges sont posés à la main depuis le texte. Les relevés sont pleins, de
janvier à décembre : la radiation tombe au 1er janvier qui suit la dernière
année.
"""

from __future__ import annotations

import pytest

from facade import Simulateur
from outils_pont import Saisies
from outils_traitement import point

SEDENTAIRE = "fonctionnaire_etat"
ACTIF = "fonctionnaire_etat_actif"
OFFICIER = "militaire_officier"


def _requete(naissance: str, statut: str, debut: int, fin: int, liquidation: str,
             sexe: str = "H", enfants: int = 0) -> dict:
    releve = ",".join(f"{annee}:{statut}:20000:4" for annee in range(debut, fin + 1))
    requete = {"naissance": naissance, "sexe": sexe, "liquidation": liquidation,
               "releve": releve}
    if enfants:
        requete["enfants"] = enfants
    return requete


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    return Saisies(Simulateur)


def _ouverture(saisies: Saisies, requete: dict) -> tuple[float, bool]:
    actuel = saisies.simuler(requete).actuel
    return actuel.age_ouverture_opposable, actuel.liquidation_ouverte


@pytest.mark.parametrize(("requete", "age", "ouverte"), [
    # Une mère de deux enfants, trente et un ans de services sédentaires,
    # partie en janvier 1966 à cinquante-huit ans : soixante ans réduits de
    # deux (art. 7), elle entre en jouissance.
    (_requete("1908-01-01", SEDENTAIRE, 1935, 1965, "1966-01", "F", 2), 58.0, True),
    # Vingt-six ans de services actifs et deux enfants, partie en janvier 1966
    # à cinquante-trois ans : cinquante-cinq ans (L. 24, I, 1°) réduits de deux.
    (_requete("1913-01-01", ACTIF, 1940, 1965, "1966-01", "F", 2), 53.0, True),
    # Partie en janvier 1968, après la troisième année : l'âge du code,
    # soixante ans, sans réduction.
    (_requete("1910-01-01", SEDENTAIRE, 1937, 1967, "1968-01", "F", 2), 60.0, False),
    # Partie en janvier 1966 à cinquante-quatre ans : l'âge réduit, cinquante-huit
    # ans, ne tomberait qu'en 1970, après la troisième année ; soixante ans.
    (_requete("1912-01-01", SEDENTAIRE, 1940, 1965, "1966-01", "F", 2), 60.0, False),
])
def test_l_age_des_meres_reduit_jusqu_a_la_fin_de_1967(saisies, requete, age, ouverte):
    assert _ouverture(saisies, requete) == (pytest.approx(age), ouverte)


@pytest.mark.parametrize(("requete", "age", "ouverte"), [
    # Officier, vingt ans de services de 1945 à 1964, radié le 1er janvier 1965
    # à quarante ans : vingt-cinq ans de services cinq ans plus tard, à
    # quarante-cinq ans, avant la limite d'âge (art. 9).
    (_requete("1925-01-01", OFFICIER, 1945, 1964, "1965-01"), 45.0, False),
    # Seize ans de services, radié en janvier 1966 à quarante-six ans : les
    # vingt-cinq ans tomberaient à cinquante-cinq ans.
    (_requete("1920-01-01", OFFICIER, 1950, 1965, "1966-01"), 55.0, False),
    # Vingt ans de services, radié en janvier 1966 à cinquante-quatre ans : la
    # limite d'âge, cinquante-sept ans, vient avant les vingt-cinq ans
    # (cinquante-neuf) ; il ne liquide plus à cinquante-quatre ans.
    (_requete("1912-01-01", OFFICIER, 1946, 1965, "1966-01"), 57.0, False),
    # Radié le 1er janvier 1967 : hors de l'article 9, cinquante ans (L. 25, 2°).
    (_requete("1925-01-01", OFFICIER, 1947, 1966, "1967-01"), 50.0, False),
    # Radié en janvier 1960, avant le code : l'article 9 vise ceux « qui seront
    # radiés », et le code ne vaut que pour les droits ouverts depuis le 1er
    # décembre 1964 (art. 2) ; l'âge reste celui que le modèle prête à la loi
    # de 1948, cinquante ans, même pour une pension demandée en 1965.
    (_requete("1920-01-01", OFFICIER, 1940, 1959, "1965-01"), 50.0, False),
])
def test_l_officier_radie_avant_1967_attend_ses_vingt_cinq_ans(saisies, requete, age, ouverte):
    assert _ouverture(saisies, requete) == (pytest.approx(age), ouverte)


# L'ARTICLE 5 : « Pour les pensions des fonctionnaires et militaires [...] dont
# les droits [...] s'ouvriront entre le 1er décembre 1964 et le 30 novembre
# 1967, les dispositions du titre III du livre Ier du code annexé [...] seront
# appliquées aux dates et dans les conditions prévues au deuxième alinéa du I de
# l'article 4 » : « L'accroissement du pourcentage des émoluments de base qui
# résultera de cette nouvelle liquidation sera accordé [...] à concurrence :
# D'un quart à compter du 1er décembre 1964 ; De la moitié à compter du 1er
# décembre 1965 ; Des trois quarts à compter du 1er décembre 1966 ; De la
# totalité à compter du 1er décembre 1967. »
#
# Trente ans de services sédentaires, de 1935 à 1964 (ou décalés d'un an),
# départ à soixante ans : le code de 1948 les compte aux cinq sixièmes
# (art. 16, I), vingt-cinq annuités, 100 trimestres ; le code de 1964, entiers,
# 120 trimestres, sur les 150 du pourcentage maximum (L. 13, 75 %). Partie en
# janvier 1965, la pension compte 100 + 20/4 = 105 trimestres, puis 110 au 1er
# décembre 1965, 115 au 1er décembre 1966, 120 au 1er décembre 1967.


def _pension_de_l_etat(saisies: Saisies, requete: dict):
    actuel = saisies.simuler(requete).actuel
    (pension,) = [p for p in actuel.pensions_par_regime if p.regime == "fonction_publique_etat"]
    return pension


@pytest.mark.parametrize(("requete", "trimestres"), [
    # Avant le code : celui de 1948, cinq sixièmes.
    (_requete("1904-01-01", SEDENTAIRE, 1934, 1963, "1964-01"), "100/150"),
    # Un quart de l'accroissement.
    (_requete("1905-01-01", SEDENTAIRE, 1935, 1964, "1965-01"), "105/150"),
    # Partie en janvier 1966 : la moitié, depuis le 1er décembre 1965.
    (_requete("1906-01-01", SEDENTAIRE, 1936, 1965, "1966-01"), "110/150"),
    # Partie en janvier 1967 : les trois quarts.
    (_requete("1907-01-01", SEDENTAIRE, 1937, 1966, "1967-01"), "115/150"),
    # Droits ouverts après novembre 1967 : le code entier.
    (_requete("1908-01-01", SEDENTAIRE, 1938, 1967, "1968-01"), "120/150"),
])
def test_l_accroissement_du_code_de_1964_accorde_par_quarts(saisies, requete, trimestres):
    assert f"× {trimestres}," in _pension_de_l_etat(saisies, requete).detail


def test_la_pension_de_1965_monte_chaque_1er_decembre_jusqu_en_1967(saisies):
    pension = _pension_de_l_etat(
        saisies, _requete("1905-01-01", SEDENTAIRE, 1935, 1964, "1965-01"))
    assert [jour for jour, _ in pension.paliers] == ["1965-12-01", "1966-12-01", "1967-12-01"]
    assert [montant for _, montant in pension.paliers] == pytest.approx(
        [pension.montant * t / 105 for t in (110, 115, 120)], rel=1e-12)


@pytest.mark.parametrize(("annee", "trimestres"), [(1965, 110), (1966, 115), (1968, 120)])
def test_la_pension_servie_suit_ses_quarts(saisies, annee, trimestres):
    """Servie au 31 décembre de chaque année, revalorisée comme la pension."""
    import facade
    requete = _requete("1905-01-01", SEDENTAIRE, 1935, 1964, "1965-01")
    parametres, carriere = saisies.lire(requete)
    simulateur = saisies.simulateur(parametres)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (servie,) = [r for r in facade.faire_vivre(simulateur, carriere, resultat, annee).regimes
                 if r.regime == "fonction_publique_etat"]
    assert servie.aujourd_hui == pytest.approx(
        servie.au_depart * servie.coefficient * trimestres / 105, rel=1e-9)


@pytest.mark.parametrize(("deces", "trimestres"), [
    ("1965-11", 105), ("1965-12", 110), ("1966-11", 110), ("1967-11", 115), ("1968-02", 120)])
def test_la_reversion_n_a_pas_le_quart_d_apres_la_mort(saisies, deces, trimestres):
    """« La pension obtenue par le mari […] au jour de son décès » (L. 38) : ni le quart du 1er
    décembre qui suit sa mort, ni la hausse du point d'après."""
    simulation = saisies.simuler(_requete("1905-01-01", SEDENTAIRE, 1935, 1964, "1965-01") | {
        "deces": deces, "conjoint": "1910", "mariage": "1935-01"})
    [montant] = [p.montant for p in simulation.actuel.pensions_par_regime
                 if p.regime == "fonction_publique_etat"]
    [base] = [ligne["base"] for ligne in simulation.dictionnaire()["reversion"]["regimes"]
              if ligne["regime"] == "fonction_publique_etat"]
    assert base == pytest.approx(montant * trimestres / 105
        * point(*map(int, deces.split("-"))) / point(1965, 1), rel=1e-9)


# -- art. 6 : la pension sans quinze ans de l'agent en fonctions en 1964 ------
#
# « A titre transitoire, pourront prétendre à pension les fonctionnaires civils
# et les militaires en activité ou placés dans une position statutaire
# régulière à la date d'effet de la présente loi qui, se trouvant dans une
# position valable pour la retraite, atteindront la limite d'âge de leur emploi
# ou l'âge de soixante ans sans avoir accompli quinze ans de services
# effectifs » (loi n° 64-1339, art. 6). Le droit qu'il garde est celui de la
# loi de 1948 : la pension proportionnelle est acquise « sans condition de
# durée de services, aux fonctionnaires qui, se trouvant dans une position
# valable pour la retraite, atteignent la limite d'âge de leur emploi ou l'âge
# de soixante ans [...] » (loi n° 48-1450, art. 6, III, 3°). Sans eux, L. 4 exige
# quinze ans, et l'agent est rétabli au régime général et à l'Ircantec (L. 65).
#
# Les pourcentages, posés à la main : dix ans sédentaires en 1970, quarante
# trimestres sur les cent cinquante du maximum (L. 13) ; dix ans sédentaires en
# 1960, au code de 1948, les cinq sixièmes, huit ans et quatre mois, que la
# fraction de semestre d'au moins trois mois porte à huit ans et demi, trente-
# quatre trimestres.


def _regimes_servis(saisies: Saisies, requete: dict) -> set[str]:
    actuel = saisies.simuler(requete).actuel
    return {p.regime for p in actuel.pensions_par_regime if p.montant > 0}


@pytest.mark.parametrize(("requete", "trimestres"), [
    # Dix ans, de 1960 à 1969, en fonctions au 1er décembre 1964, parti en
    # janvier 1970 à soixante ans.
    (_requete("1910-01-01", SEDENTAIRE, 1960, 1969, "1970-01"), "40/150"),
    # Soixante ans le 15 janvier 1970, pension du 1er février : le relevé, qui ne dit que des
    # années, s'arrête à 1969.
    (_requete("1910-01-15", SEDENTAIRE, 1960, 1969, "1970-02"), "40/150"),
    # La loi de 1948 : dix ans, de 1950 à 1959, parti en janvier 1960 à
    # soixante ans.
    (_requete("1900-01-01", SEDENTAIRE, 1950, 1959, "1960-01"), "34/150"),
])
def test_la_pension_sans_quinze_ans_de_l_agent_parti_a_soixante_ans(saisies, requete,
                                                                     trimestres):
    detail = _pension_de_l_etat(saisies, requete).detail
    assert f"× {trimestres}," in detail or detail.endswith(f"× {trimestres}")


@pytest.mark.parametrize("requete", [
    # Recruté en 1965, après la date d'effet du code : L. 4, quinze ans.
    _requete("1910-01-01", SEDENTAIRE, 1965, 1969, "1970-01"),
    # En fonctions en 1964, mais parti à cinquante-six ans, avant soixante ans.
    _requete("1910-01-01", SEDENTAIRE, 1957, 1965, "1970-01"),
    # Parti en fonctions, mais à cinquante-six ans.
    _requete("1914-01-01", SEDENTAIRE, 1960, 1969, "1970-01"),
    # À la CNRACL le 1er décembre 1964, à l'État ensuite : l'article 6 ne vise
    # que les fonctionnaires de l'État en activité ce jour-là.
    {"naissance": "1910-01-01", "sexe": "H", "liquidation": "1970-01",
     "releve": ",".join([f"{a}:fonctionnaire_territorial_hospitalier:20000:4"
                         for a in range(1960, 1965)]
                        + [f"{a}:{SEDENTAIRE}:20000:4" for a in range(1965, 1970)])},
])
def test_sans_quinze_ans_hors_de_l_article_6_l_agent_est_retabli(saisies, requete):
    assert "fonction_publique_etat" not in _regimes_servis(saisies, requete)


def test_l_agent_qui_a_eu_soixante_ans_en_fonctions_liquide_plus_tard(saisies):
    """De 1958 à 1971, radié à soixante-deux ans, il liquide à soixante-cinq :
    il a « atteint l'âge de soixante ans » en position valable ; quatorze ans,
    cinquante-six trimestres."""
    detail = _pension_de_l_etat(
        saisies, _requete("1910-01-01", SEDENTAIRE, 1958, 1971, "1975-01")).detail
    assert "× 56/150" in detail


# -- les agents des collectivités et les ouvriers de l'État ------------------
#
# Leurs décrets ont les mêmes mots. Les collectivités et les hôpitaux : « Le
# droit à pension proportionnelle est acquis : [...] 2° Sans condition de durée
# de services aux agents se trouvant dans une position valable pour la retraite
# dès qu'ils atteignent la limite d'âge de leur emploi ou l'âge de soixante
# ans » (décret n° 49-1416, art. 8, publié le 14 octobre 1949) ; « A titre
# transitoire, pourront prétendre à pension les agents en activité [...] à la
# date du 1er décembre 1964 qui [...] atteindront la limite d'âge de leur emploi
# ou l'âge de soixante ans sans avoir accompli quinze ans de services effectifs »
# (décret n° 65-773, art. 71). Les ouvriers de l'État : « les agents qui,
# figurant sur les contrôles à la date d'effet du présent décret, atteindront
# l'âge de soixante ans sans avoir accompli quinze ans » (décret n° 65-836,
# art. 36 ; effet au 1er décembre 1964, art. 32). Les décrets n° 2003-1306
# (art. 7) et n° 2004-1056 (art. 3) ne le reprennent pas.

TERRITORIAL = "fonctionnaire_territorial_hospitalier"
OUVRIER = "ouvrier_etat"


@pytest.mark.parametrize(("requete", "regime"), [
    # Dix ans, de 1950 à 1959, parti en janvier 1960 à soixante ans.
    (_requete("1900-01-01", TERRITORIAL, 1950, 1959, "1960-01"), "cnracl"),
    # Dix ans, de 1960 à 1969, en fonctions au 1er décembre 1964.
    (_requete("1910-01-01", TERRITORIAL, 1960, 1969, "1970-01"), "cnracl"),
    (_requete("1910-01-01", OUVRIER, 1960, 1969, "1970-01"), "fspoeie"),
])
def test_l_agent_des_collectivites_et_l_ouvrier_de_l_etat_l_ont_aussi(saisies, requete, regime):
    assert _regimes_servis(saisies, requete) == {regime}


@pytest.mark.parametrize("requete", [
    # Recrutés en 1965, après la date d'effet : quinze ans.
    _requete("1910-01-01", TERRITORIAL, 1965, 1969, "1970-01"),
    _requete("1910-01-01", OUVRIER, 1965, 1969, "1970-01"),
    # Parti en fonctions, mais à cinquante-six ans.
    _requete("1914-01-01", TERRITORIAL, 1960, 1969, "1970-01"),
    # À l'État le 1er décembre 1964, à la CNRACL ensuite : l'article 71 ne vise
    # que les agents des collectivités en activité ce jour-là.
    {"naissance": "1910-01-01", "sexe": "H", "liquidation": "1970-01",
     "releve": ",".join([f"{a}:{SEDENTAIRE}:20000:4" for a in range(1960, 1965)]
                        + [f"{a}:{TERRITORIAL}:20000:4" for a in range(1965, 1970)])},
    # En fonctions en 1964, revenu de 1998 à 2003 : il a soixante ans en janvier
    # 2004, sous le décret de 2003.
    {"naissance": "1944-01-01", "sexe": "H", "liquidation": "2004-01",
     "releve": ",".join(f"{a}:{TERRITORIAL}:20000:4"
                        for a in (1963, 1964, 1965, *range(1998, 2004)))},
])
def test_hors_de_ces_decrets_ils_sont_retablis(saisies, requete):
    assert not {"cnracl", "fspoeie"} & _regimes_servis(saisies, requete)


@pytest.mark.parametrize("liquidation", ["1964-11", "1964-12", "1965-01"])
@pytest.mark.parametrize(("statut", "regime"), [
    (SEDENTAIRE, "fonction_publique_etat"), (TERRITORIAL, "cnracl")])
def test_la_pension_du_1er_decembre_1964_n_echappe_pas_aux_deux_textes(
        saisies, statut, regime, liquidation):
    """Soixante ans le 15 octobre 1964, en fonctions, dix ans de services. L'ancien
    texte lui donne sa pension à cet âge ; le nouveau la garde à l'agent « en activité
    [...] à la date d'effet », le 1er décembre : radié ce jour-là même, il y était encore
    en fonctions."""
    mois = [f"{a}:{statut}:20000:4" for a in range(1955, 1965)]
    requete = {"naissance": "1904-10-15", "sexe": "H", "liquidation": liquidation,
               "releve": ",".join(mois)}
    assert _regimes_servis(saisies, requete) == {regime}


# -- art. 4 : les pensions d'avant le code, liquidées à nouveau par quarts ----
#
# « les pensions concédées aux fonctionnaires et militaires et à leurs ayants
# cause dont les droits résultant de la radiation des cadres ou du décès se
# sont ouverts avant la date d'effet de la présente loi feront l'objet, dans la
# mesure où leurs titulaires y ont intérêt, avec effet du 1er décembre 1964,
# d'une nouvelle liquidation qui appliquera aux années de services et
# bonifications rémunérées par lesdites pensions l'article L. 13 du code
# annexé » ; l'accroissement du pourcentage, « D'un quart à compter du 1er
# décembre 1964 ; De la moitié à compter du 1er décembre 1965 ; Des trois
# quarts à compter du 1er décembre 1966 ; De la totalité à compter du 1er
# décembre 1967 » (loi n° 64-1339, art. 4, I).
#
# Posés à la main : trente ans sédentaires, liquidés en 1964 ou en 1960 au code
# de 1948, cent trimestres (les cinq sixièmes) ; L. 13 en compte cent vingt :
# 105, 110, 115 puis 120. Vingt ans sédentaires, la pension proportionnelle de
# 1948 : seize ans et huit mois, seize ans et demi, 66 trimestres ; L. 13 en
# compte 80 : 69,5, 73, 76,5 puis 80. Vingt-huit ans sédentaires, la pension
# proportionnelle : vingt-trois ans et quatre mois, 94 trimestres ; L. 13 seul
# est rendu applicable, non L. 14, et la pension proportionnelle garde ses
# vingt-cinq annuités au plus (loi n° 48-1450, art. 16, IV) : 100, et non 112.
# Trente ans actifs de la catégorie B, comptés entiers dès 1948, 120 : aucun
# intérêt, aucun palier. Quinze ans, radié pour invalidité à 65 % : 50
# trimestres portés à la moitié du traitement (L. 30) ; L. 13 en compte 60,
# 30 % du traitement, sous ce plancher : la pension ne monte pas.

PALIERS_DE_L_ARTICLE_4 = ["1964-12-01", "1965-12-01", "1966-12-01", "1967-12-01"]


@pytest.mark.parametrize(("requete", "ancien", "nouveau"), [
    (_requete("1904-01-01", SEDENTAIRE, 1934, 1963, "1964-01"), 100, 120),
    (_requete("1900-01-01", SEDENTAIRE, 1930, 1959, "1960-01"), 100, 120),
    (_requete("1904-01-01", SEDENTAIRE, 1944, 1963, "1964-01"), 66, 80),
    (_requete("1904-01-01", SEDENTAIRE, 1936, 1963, "1964-01"), 94, 100),
])
def test_la_pension_d_avant_le_code_monte_par_quarts_des_1964(saisies, requete, ancien,
                                                              nouveau):
    pension = _pension_de_l_etat(saisies, requete)
    assert f"× {ancien}/150" in pension.detail
    assert [jour for jour, _ in pension.paliers] == PALIERS_DE_L_ARTICLE_4
    attendus = [ancien + part * (nouveau - ancien) / 4 for part in (1, 2, 3, 4)]
    assert [montant for _, montant in pension.paliers] == pytest.approx(
        [pension.montant * t / ancien for t in attendus], rel=1e-12)


def test_sans_interet_a_la_nouvelle_liquidation_aucun_palier(saisies):
    pension = _pension_de_l_etat(
        saisies, _requete("1909-01-01", ACTIF, 1934, 1963, "1964-01"))
    assert "× 120/150" in pension.detail
    assert not pension.paliers


@pytest.mark.parametrize(("annee", "trimestres"),
                         [(1964, 105), (1965, 110), (1966, 115), (1968, 120)])
def test_la_pension_de_1964_servie_suit_ses_quarts(saisies, annee, trimestres):
    """Servie au 31 décembre de chaque année, revalorisée comme la pension."""
    import facade
    requete = _requete("1904-01-01", SEDENTAIRE, 1934, 1963, "1964-01")
    parametres, carriere = saisies.lire(requete)
    simulateur = saisies.simulateur(parametres)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (servie,) = [r for r in facade.faire_vivre(simulateur, carriere, resultat, annee).regimes
                 if r.regime == "fonction_publique_etat"]
    assert servie.aujourd_hui == pytest.approx(
        servie.au_depart * servie.coefficient * trimestres / 100, rel=1e-9)


def test_la_pension_d_invalidite_au_plancher_ne_monte_pas(saisies):
    requete = _requete("1915-01-01", SEDENTAIRE, 1949, 1963, "1964-01")
    requete |= {"radiation_invalidite": "1964-01", "taux_invalidite": "65"}
    pension = _pension_de_l_etat(saisies, requete)
    assert "× 50/150" in pension.detail and "(L. 30)" in pension.detail
    assert [montant for _, montant in pension.paliers] == pytest.approx(
        [pension.montant] * 4, rel=1e-12)
