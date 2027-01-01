"""La pension minimum d'avant le 1er avril 1983 (action 138, étape 6).

Avant le minimum contributif, la pension au taux de soixante-cinq ans était
portée au « minimum de base prévu à l'article L. 345 du code de la sécurité
sociale », entier à soixante trimestres d'assurance dans le régime général ou
à l'ex-invalide, « réduit à autant de soixantièmes que l'assuré justifie de
trimestres d'assurance » sinon (décret n° 45-0179, article 70-5, rédaction de
1976, et déjà son article 70-2, II, que le décret n° 75-109 écrit pour les
pensions d'après le 30 juin 1974) ; les décrets « fixant le montant de divers
avantages de vieillesse » le fixent avec l'allocation aux vieux travailleurs
salariés, au même montant. Le modèle ne servait aucun minimum avant 1983
(fiche ``minimum_contributif``, versions ``pension_minimum_de_1945``,
``pension_minimum_de_1974`` et ``pension_minimum_de_1976``).

L'assuré présumé né le 15 liquide au 1er du mois qui suit son anniversaire :
né le 15 mars 1915, il part à soixante-cinq ans le 1er avril 1980.
"""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.donnees.chargement import Fiabilite

import facade
from facade import Carriere, Simulateur, acquerir, commun, faire_vivre
from outils_sorties import sortie_figee

RACINE = Path(__file__).resolve().parents[1]
LEGISLATION = RACINE / "data" / "reference" / "legislation"

#: L'AVTS du 1er décembre 1979, 7 400 F (décret n° 79-1057), et du 1er janvier
#: 1981, 8 500 F (décret n° 80-1159), en euros.
AVTS_DECEMBRE_1979 = 7_400 / 6.55957
AVTS_JANVIER_1981 = 8_500 / 6.55957
#: Celle du 1er janvier 1974, 2 450 F (décret n° 73-1137), du 1er juillet 1974,
#: 3 000 F (décret n° 74-611), du 1er avril 1975, 3 500 F (décret n° 75-209), et
#: du 1er janvier 1976, 3 750 F (décret n° 75-1341).
AVTS_JANVIER_1974 = 2_450 / 6.55957
AVTS_JUILLET_1974 = 3_000 / 6.55957
AVTS_AVRIL_1975 = 3_500 / 6.55957
AVTS_JANVIER_1976 = 3_750 / 6.55957


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _calculer(simulateur: Simulateur, naissance: int, liquidation: float, debut: float,
              salaire: float, affiliation: str = "salarie_prive_non_cadre", mois: int = 3):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=affiliation, age_debut=debut, niveau_salaire=salaire)],
        age_liquidation=liquidation, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    minimum = next((a for a in resultat.avantages_appliques
                    if a.code == "minimum_contributif"), None)
    return (commun.date_d_effet(carriere), resultat,
            {p.regime: p for p in resultat.pensions_par_regime}, minimum)


@pytest.mark.parametrize("affiliation,regime", [
    ("salarie_prive_non_cadre", "regime_general"),
    ("salarie_agricole", "msa_salaries"),
])
def test_soixante_trimestres_ouvrent_le_minimum_entier(simulateur, affiliation, regime):
    """Quinze ans au demi-SMIC, liquidés à soixante-cinq ans en avril 1980 :
    912 € de pension, portés aux 7 400 F de l'AVTS."""
    effet, resultat, pensions, minimum = _calculer(simulateur, 1915, 65.0, 50.0, 0.5,
                                                   affiliation)
    assert effet == "1980-04-01"
    assert resultat.taux_liquidation == pytest.approx(0.50)
    assert pensions[regime].montant == pytest.approx(AVTS_DECEMBRE_1979, abs=0.01)
    assert minimum is not None and minimum.libelle == "Pension minimum (AVTS)"
    assert "porté à la pension minimum" in pensions[regime].detail


def test_sous_soixante_trimestres_le_minimum_se_reduit_en_soixantiemes(simulateur):
    """Vingt-huit trimestres en avril 1981 : 28/60 des 8 500 F. Entré en
    octobre 1974 au demi-salaire moyen, il gagne cette année-là 604 €, qui
    valent trois trimestres de 200 heures au SMIC du 1er janvier 1974,
    0,827798 € (R. 351-9 CSS : 604 / 165,56 = 3,6) ; puis 24 de 1975 à 1980,
    et un en 1981."""
    effet, _, pensions, minimum = _calculer(simulateur, 1916, 65.0, 58 + 7 / 12, 0.5)
    assert effet == "1981-04-01"
    assert pensions["regime_general"].montant == pytest.approx(
        AVTS_JANVIER_1981 * 28 / 60, abs=0.01)
    assert minimum is not None


def test_des_le_1er_juillet_1974_le_minimum_du_regime_general_se_reduit_en_soixantiemes(
        simulateur):
    """Décret n° 75-109 du 24 février 1975, Journal officiel du 26 février
    1975, p. 2260 à 2262. Article 8, nouvel article 70-2, II, du décret du 29
    décembre 1945 : « Lorsque cette durée est inférieure à quinze années, le
    minimum de base est réduit à autant de soixantièmes que l'assuré justifie
    de trimestres d'assurance. » Article 20 : ces dispositions « s'appliquent
    aux avantages prenant effet postérieurement au 30 juin 1974 ». Le décret
    n° 76-404, où la fiche lisait la naissance de la règle, ne fait que
    renuméroter l'article en 70-5.

    Né le 15 septembre 1910, salarié du 1er décembre 1965 à ses soixante-cinq
    ans, à 0,4 fois le salaire moyen ; sa pension prend effet le 1er octobre
    1975. Quarante trimestres : un en 1965, son salaire de décembre, 61,82 €,
    valant une fois les 250 F (38,11 €) du trimestre d'allocation aux vieux
    travailleurs salariés, et non deux ; trente-six de 1966 à 1974 ; les trois
    trimestres civils de 1975 d'avant la date d'effet. Le minimum de base vaut
    3 500 F par an depuis le 1er avril 1975 (décret n° 75-209) : 40/60 × 3 500
    = 2 333,33 F, et 2 333,33 / 6,55957 = 355,71 € par an. Le modèle servait
    la seule pension proportionnelle, 258,38 €, sans minimum."""
    effet, _, pensions, minimum = _calculer(simulateur, 1910, 65.0, 55 + 2.5 / 12, 0.4,
                                            mois=9)
    assert effet == "1975-10-01"
    assert "× 40/150" in pensions["regime_general"].detail
    assert pensions["regime_general"].montant == pytest.approx(AVTS_AVRIL_1975 * 40 / 60,
                                                               abs=0.01)
    assert pensions["regime_general"].montant == pytest.approx(355.71, abs=0.005)
    assert minimum is not None and minimum.par_regime[0][0] == "regime_general"


def test_le_minimum_en_soixantiemes_commence_aux_pensions_d_apres_le_30_juin_1974(
        simulateur):
    """Article 20 du décret n° 75-109 : « aux avantages prenant effet
    postérieurement au 30 juin 1974 ». Avant, l'article 70-2 que ce décret
    remplace (décret n° 72-78 du 28 janvier 1972, Journal officiel du 29
    janvier 1972, p. 1170) ne sert de pension qu'à l'assuré qui a « au moins
    quinze années (soit 60 trimestres) » d'assurance ; la loi n° 75-3 du 3
    janvier 1975 (Journal officiel du 4 janvier 1975, p. 199) supprime cette
    durée minimale et fait fixer le minimum « en tenant compte de la durée
    d'assurance » (articles 12 et 17), « au 1er juillet 1974 » (article 21).

    Dix ans de salariat à 0,3 fois le salaire moyen. La pension du 1er juin
    1974, quarante et un trimestres : aucun minimum, quand 41/60 des 2 450 F du
    1er janvier 1974 (décret n° 73-1137), 1 674,17 F ou 255,23 €, la
    relèveraient. Celle du 1er juillet 1974, quarante-deux trimestres : 42/60
    des 3 000 F du 1er juillet 1974 (décret n° 74-611), 2 100 F, et 2 100 /
    6,55957 = 320,14 €. La règle elle-même change entre le 30 juin et le 1er
    juillet, et ni la veille ni le lendemain."""
    effet, _, pensions, minimum = _calculer(simulateur, 1909, 65.0, 55.0, 0.3, mois=5)
    assert effet == "1974-06-01"
    assert "× 41/150" in pensions["regime_general"].detail
    assert pensions["regime_general"].montant < AVTS_JANVIER_1974 * 41 / 60
    assert minimum is None

    effet, _, pensions, minimum = _calculer(simulateur, 1909, 65.0, 55.0, 0.3, mois=6)
    assert effet == "1974-07-01"
    assert "× 42/150" in pensions["regime_general"].detail
    assert pensions["regime_general"].montant == pytest.approx(AVTS_JUILLET_1974 * 42 / 60,
                                                               abs=0.01)
    assert pensions["regime_general"].montant == pytest.approx(320.14, abs=0.005)
    assert minimum is not None

    regle = simulateur.scenario_actuel.minimum_contributif.regle
    assert regle("1974-06-29") == regle("1974-06-30")
    assert regle("1974-06-30") != regle("1974-07-01")
    assert regle("1974-07-01") == regle("1974-07-02")


@pytest.mark.photo
def test_la_renumerotation_du_12_mai_1976_ne_change_rien_au_regime_general(simulateur):
    """Décret n° 76-404 du 10 mai 1976, article 4 (Journal officiel du 12 mai
    1976, p. 2832) : « Les articles 70-2 et 70-3 actuels du décret susvisé du
    29 décembre 1945 deviennent respectivement les articles 70-5 et 70-6. »
    La règle garde son texte sous son nouveau numéro. Dix ans de salariat à
    0,2 fois le salaire moyen, quarante et un trimestres : la pension du 1er
    mai 1976 et celle du 1er juin 1976 sont portées aux mêmes 41/60 des
    3 750 F du 1er janvier 1976 (décret n° 75-1341), 2 562,50 F, et
    2 562,50 / 6,55957 = 390,65 €. Le modèle ne servait que 143,50 € à la
    première, sans minimum."""
    for mois, date in ((4, "1976-05-01"), (5, "1976-06-01")):
        effet, _, pensions, minimum = _calculer(simulateur, 1911, 65.0, 55.0, 0.2, mois=mois)
        assert effet == date
        assert "× 41/150" in pensions["regime_general"].detail
        assert pensions["regime_general"].montant == pytest.approx(
            AVTS_JANVIER_1976 * 41 / 60, abs=0.02)
        assert pensions["regime_general"].montant == pytest.approx(390.65, abs=0.02)
        assert minimum is not None


def test_le_decret_de_1975_ne_change_rien_aux_salaries_agricoles(simulateur):
    """L'article 8 du décret n° 75-109 ne récrit que l'article 70-2 du décret
    du 29 décembre 1945, celui du régime général. Le régime des salariés
    agricoles a son décret (n° 50-1225, article 55-5), que le dépôt ne lit que
    dans sa rédaction du 30 juin 1976 : la même carrière de quarante
    trimestres, pension du 1er octobre 1975, y garde la règle présumée, aucun
    minimum sous quinze ans. Ce test fige cette présomption, non un texte : le
    décret n° 75-464 du 9 juin 1975 (JORFTEXT000000338093, Journal officiel du
    13 juin 1975), qui modifie le décret n° 51-727 des pensions agricoles et
    dont l'index n'a que le titre, peut porter les soixantièmes aux salariés
    agricoles avant le 30 juin 1976 ; il reste à lire au fac-similé."""
    effet, _, pensions, minimum = _calculer(simulateur, 1910, 65.0, 55 + 2.5 / 12, 0.4,
                                            "salarie_agricole", mois=9)
    assert effet == "1975-10-01"
    assert "× 40/150" in pensions["msa_salaries"].detail
    assert pensions["msa_salaries"].montant < AVTS_AVRIL_1975 * 40 / 60
    assert minimum is None


def test_le_niveau_estime_ne_suit_que_la_regle_presumee(simulateur):
    """Le niveau de ce qui n'est pas lu remonte jusqu'au résultat
    (``docs/veille_droit.md``, deuxième principe), et lui seul. Depuis le 1er
    juillet 1974, le minimum du régime général est lu au Journal officiel et à
    la circulaire Cnav n° 31/75 : la pension de quarante trimestres qu'il
    relève en octobre 1975 n'est pas ramenée au niveau estimé. Celui des
    salariés agricoles reste présumé jusqu'au 12 mai 1976 : seize ans et demi
    de salariat agricole, portés aux 3 500 F du minimum entier, gardent le
    niveau estimé."""
    _, general, _, minimum = _calculer(simulateur, 1910, 65.0, 55 + 2.5 / 12, 0.4, mois=9)
    assert minimum is not None
    assert general.fiabilite > Fiabilite.ESTIMEE
    _, agricole, pensions, minimum = _calculer(simulateur, 1910, 65.0, 49.0, 0.3,
                                               "salarie_agricole", mois=9)
    assert pensions["msa_salaries"].montant == pytest.approx(AVTS_AVRIL_1975, abs=0.01)
    assert minimum is not None
    assert agricole.fiabilite == Fiabilite.ESTIMEE


def test_avant_le_1er_juillet_1974_sous_quinze_ans_d_assurance_aucun_minimum(simulateur):
    """Loi n° 48-1306 du 23 août 1948, nouvel article 119 de l'ordonnance du 19
    octobre 1945, lu au Journal officiel du 24 août 1948 : seules les pensions
    des articles 63 et 65 — trente ans, ou de quinze à trente — sont portées
    au minimum à soixante-cinq ans ; de cinq à quinze ans, l'article 66 ne
    sert qu'une rente. Les soixantièmes ne naissent qu'avec les pensions
    d'après le 30 juin 1974 (décret n° 75-109, articles 8 et 20). Dix ans et
    un trimestre en avril 1974, à 0,3 fois le salaire moyen : aucun minimum,
    et non 41/60 des 2 450 F du 1er janvier 1974 ; seize ans : le minimum
    entier."""
    effet, _, pensions, minimum = _calculer(simulateur, 1909, 65.0, 55.0, 0.3)
    assert effet == "1974-04-01"
    assert pensions["regime_general"].montant < AVTS_JANVIER_1974 * 41 / 60
    assert minimum is None
    assert "minimum" not in pensions["regime_general"].detail
    _, _, pensions, seize = _calculer(simulateur, 1909, 65.0, 49.0, 0.3)
    assert seize is not None
    assert pensions["regime_general"].montant == pytest.approx(AVTS_JANVIER_1974, abs=0.01)


def test_de_1945_a_1954_le_seuil_de_quinze_ans_est_abaisse(simulateur):
    """Article 118 de l'ordonnance du 19 octobre 1945, rédaction de la loi
    n° 48-1306 : les quinze ans sont réduits à dix ans avant 1947, onze en 1947
    et 1948, douze en 1949 et 1950, treize en 1951 et 1952, quatorze en 1953
    et 1954. Parti en avril 1950 : treize ans ouvrent le minimum, onze non."""
    effet, _, _, treize = _calculer(simulateur, 1885, 65.0, 52.0, 0.5)
    assert effet == "1950-04-01"
    assert treize is not None
    _, _, _, onze = _calculer(simulateur, 1885, 65.0, 54.0, 0.5)
    assert onze is None


def test_la_pension_abattue_avant_soixante_cinq_ans_n_y_a_pas_droit(simulateur):
    """Cent trente-trois trimestres à soixante ans en 1978 : 25 %, le taux qui
    croît avec l'âge, et aucun minimum, quelle que soit la durée."""
    effet, resultat, pensions, minimum = _calculer(simulateur, 1918, 60.0, 20.0, 0.4)
    assert effet == "1978-04-01"
    assert resultat.taux_liquidation == pytest.approx(0.25)
    assert minimum is None
    assert "minimum" not in pensions["regime_general"].detail


@pytest.mark.parametrize("affiliation,regime", [
    ("artisan", "cancava"),
    ("commercant", "organic"),
])
def test_l_artisan_et_le_commercant_au_titre_de_leurs_periodes_d_apres_1972(
        simulateur, affiliation, regime):
    """Vingt-huit trimestres, tous d'après 1972, liquidés en avril 1981 : le
    minimum de base en soixantièmes, comme au régime général (décret
    n° 73-937, article 7). Entré en août 1974 à 0,3 fois le salaire moyen, il
    a cette année-là 604 € de revenu, qui valent trois trimestres de 200
    heures au SMIC du 1er janvier 1974, 0,827798 € (décret n° 73-937,
    article 2 : 604 / 165,56 = 3,6) ; puis 24 de 1975 à 1980, et un en 1981."""
    effet, _, pensions, minimum = _calculer(simulateur, 1916, 65.0, 58 + 5 / 12, 0.3,
                                            affiliation)
    assert effet == "1981-04-01"
    assert pensions[regime].montant == pytest.approx(AVTS_JANVIER_1981 * 28 / 60, abs=0.01)
    assert minimum is not None and minimum.par_regime[0][0] == regime


def test_avec_des_periodes_d_avant_1973_le_cumul_s_arrete_au_minimum_entier(simulateur):
    """Vingt-cinq ans d'artisanat, de 1956 à 1981 : la part d'après 1972 de la
    pension, portée à ses soixantièmes, dépasserait avec celle d'avant le
    minimum entier ; « l'application dudit article L. 345 ne peut avoir pour
    effet de porter à un montant supérieur à celui du minimum de base entier le
    montant cumulé » des deux (décret n° 73-937, article 7). Les années d'avant
    1973 ont leur pension, en points (action 138, étape 18) : c'est la somme des
    deux qui s'arrête au minimum entier."""
    _, _, pensions, minimum = _calculer(simulateur, 1916, 65.0, 40.0, 0.3, "artisan")
    assert pensions["cancava_avant_1973"].montant > 0
    assert (pensions["cancava"].montant + pensions["cancava_avant_1973"].montant
            == pytest.approx(AVTS_JANVIER_1981, abs=0.02))
    assert minimum is not None


def test_l_artisan_abattu_avant_soixante_cinq_ans_n_y_a_pas_droit(simulateur):
    """Le taux de soixante ans, en 1978 : 25 %, et aucun minimum, comme au
    régime général, même quand la durée tous régimes atteindrait la durée
    requise."""
    _, resultat, _, minimum = _calculer(simulateur, 1918, 60.0, 20.0, 0.3, "artisan")
    assert resultat.taux_liquidation == pytest.approx(0.25)
    assert minimum is None


def test_la_regle_bascule_au_1er_avril_1983(simulateur):
    """La pension minimum vaut jusqu'au 31 mars 1983, le minimum contributif
    depuis ; avant le 12 mai 1976, la version porte le niveau estimé de ce
    qu'elle présume : toute la règle avant le 1er juillet 1974, celle des
    régimes autres que le régime général ensuite."""
    minimum = simulateur.scenario_actuel.minimum_contributif
    mars, avril = minimum.regle("1983-03-01"), minimum.regle("1983-04-01")
    assert not mars["existe"] and mars["pension_minimum"]["trimestres_du_minimum_entier"] == 60
    assert avril["existe"] and not avril.get("pension_minimum")
    assert minimum.regle("1976-05-01")["fiabilite"] == "estimee"
    assert "fiabilite" not in minimum.regle("1976-06-01")
    assert minimum.pension_minimum(1983, 3)[0] == pytest.approx(11_300 / 6.55957)
    assert minimum.pension_minimum(1944, 12) == (0.0, Fiabilite.CERTIFIEE)


def test_les_six_pour_cent_de_1982_ne_relevent_pas_la_pension_minimum(simulateur):
    """Les majorations forfaitaires de 1972 à 1982 « s'appliquaient au montant
    de base, avant comparaison au minimum et au maximum » (exposé de la Cnav
    « Montant de la retraite personnelle ») ; elles ne jouent pas « sur le
    minimum des pensions » (circulaires Cnav n° 2/72, IV, A, n° 15/76 et
    n° 64/77, A). Né en 1905, salarié depuis 1945 à 18 % du salaire moyen, parti
    à soixante-cinq ans en avril 1970 : sa pension, sur cent trimestres, est
    portée à la pension minimum. Les 6 % de décembre 1982, que la pension prise
    avant 1972 reçoit quelle que soit sa durée (loi n° 82-599, article 1er), la
    laissent sous le minimum, servi revalorisé, sans eux."""
    from datetime import date


    carriere = Carriere.depuis_parcours(
        annee_naissance=1905, mois_naissance=3, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=40.0,
                        niveau_salaire=0.18)],
        age_liquidation=65.0, macro=simulateur.macro)
    assert commun.date_d_effet(carriere) == "1970-04-01"
    resultat = simulateur.scenario_actuel.calculer(carriere)
    general = next(p for p in resultat.pensions_par_regime if p.regime == "regime_general")
    minimum, = (a for a in resultat.avantages_appliques if a.code == "minimum_contributif")
    assert minimum.libelle == "Pension minimum (AVTS)"
    assert (general.montant - minimum.montant) * 1.06 < general.montant

    def servie(annee: int) -> float:
        vivante = faire_vivre(simulateur, carriere, resultat, annee)
        return next(r.aujourd_hui for r in vivante.regimes if r.regime == "regime_general")

    def revalorisee(annee: int) -> float:
        """Les revalorisations d'après la date d'effet, que celle de ce jour-là précède."""
        return simulateur.scenario_actuel.revalorisations_pensions.generale(
            date(1970, 4, 1), date(annee, 12, 31), False, None)[0]

    assert servie(1981) == pytest.approx(general.montant * revalorisee(1981))
    assert servie(1983) == pytest.approx(general.montant * revalorisee(1983))


def test_la_serie_datee_redonne_l_avts_de_chaque_31_decembre():
    """Chaque montant au 31 décembre de la série datée est celui de la colonne
    ``avts`` du minimum vieillesse d'avant l'ASPA : les deux tables lisent le
    même barème de la Cnav."""
    def lire(nom):
        with (LEGISLATION / nom).open(encoding="utf-8") as flux:
            return list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))

    datees = sorted((l["date"], float(l["valeur"])) for l in lire("pension_minimum_avant_1983.csv"))
    annuelles = {int(l["annee"]): float(l["avts"])
                 for l in lire("minimum_vieillesse_avant_2007.csv")}
    for annee in range(1945, 2007):
        au_31 = [valeur for jour, valeur in datees if jour <= f"{annee}-12-31"][-1]
        assert au_31 == pytest.approx(annuelles[annee], abs=1e-6), annee


REQUETE = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "debut": "40", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "interruptions": "", "liquidation": "65", "naissance": "1915", "naissance_mois": "3",
    "primes": "0", "profil": "plat", "projection": "cor_reference", "salaire": "0.3",
    "sexe": "H", "statut": "salarie_prive_non_cadre", "stock": "prix", "table": "unisexe",
}
#: La saisie ne commence pas une carrière après quarante ans : vingt-cinq ans
#: au tiers du salaire moyen, sous l'AVTS.
CAS = [
    {},
    {"statut": "salarie_agricole"},
    {"naissance": "1918", "liquidation": "60", "debut": "20"},
    {"naissance": "1917", "sexe": "F", "enfants": "3"},
    # L'artisan et le commerçant, avec des périodes d'avant 1973.
    {"statut": "artisan"},
    {"statut": "commercant", "naissance": "1916"},
    # De part et d'autre du 1er avril 1983.
    {"naissance": "1918", "naissance_mois": "2"},
    {"naissance": "1918", "naissance_mois": "3"},
]


@pytest.mark.photo
def test_la_pension_minimum_est_celle_du_temoin():
    """Chaque étape de la liquidation, la pension minimum comprise, écrit la
    donnée que le témoin des sorties fige (action 161, étape 8c)."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    obtenus = sortie_figee("comparer-liquidation.mjs", [{**REQUETE, **cas} for cas in CAS])
    assert not any("erreur" in obtenu for obtenu in obtenus), obtenus
    portees = [rang for rang, obtenu in enumerate(obtenus)
               if "porté à la pension minimum" in json.dumps(obtenu, ensure_ascii=False)]
    assert portees, "aucune requête n'est portée à la pension minimum"


def test_le_maximum_de_r_732_70_lit_l_avts(simulateur):
    """« M = PM-AVTS/37,5 x VP », où « AVTS représente le montant de
    l'allocation aux vieux travailleurs salariés » (R. 732-70) : au plafond de
    2025, 113,4 points, arrondis à 113, les « 23 à 113 points » que la MSA
    annonce ; la retraite forfaitaire, figée depuis 2014, en donnait 115."""
    actuel = simulateur.scenario_actuel
    assert actuel.minimum_contributif.avts(2025)[0] == pytest.approx(4_023.51)
    assert actuel.minimum_contributif.avts(2015)[0] == pytest.approx(3_379.95)
    periode = simulateur.catalogue["msa_non_salaries"].de_l_annee(2025)[0]
    plafond = simulateur.macro.plafond_securite_sociale(2025)
    assert acquerir.points_msa(actuel, periode, 2025, plafond) == 113
