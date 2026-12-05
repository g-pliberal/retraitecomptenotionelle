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
