"""La majoration du report au-delà de 60 ans à la CAFAT, d'avril 1963 à mai
1985 (fiche ``cafat_pension_de_base``, versions ``deliberation_51_de_1963`` et
``deliberation_262_de_1976``).

Délibération n° 51 du 20 février 1963, article 5 nouveau (JONC n° 5078 du
18 mars 1963) : « Lorsque l'assuré demande son admission à pension après l'âge
de soixante […] la pension est majorée de 4 % du salaire moyen utile par année
postérieure à ces âges. En aucun cas cette majoration ne pourra dépasser vingt
pour cent de la pension liquidée sur la base des points acquis à l'âge de 60
ans […] Le taux de 4 % par an est décomposé en 4 taux trimestriels de 1 %. Le
salaire moyen utile à retenir pour le calcul de cette majoration, sera […]
après 1963 celui de la dernière année de salariat ». Délibération n° 74 du
22 mai 1985, article 4 (JONC n° 6350 du 28 mai 1985), en vigueur le 1er juin
1985 : « le nombre de points acquis par l'assuré est majoré du nombre de points
procuré par l'activité salariée exercée postérieurement à ces âges ». Si ces
points avaient compté avant, le texte de 1985 n'aurait pas eu à les ajouter :
jusqu'en mai 1985, la majoration les remplace, et la pension est celle des
points acquis à 60 ans, majorée (lot du 4 décembre, question 26, tranchée par
les sources le 5 décembre 2026). De septembre 1961 à mars 1963, la
délibération n° 300 du 17 juin 1961 (article 5, JONC n° 4986) ne dit ni
« vingt pour cent » de quoi, ni quel salaire : la règle de 1963 y est
appliquée, au trimestre (question 27).

Les valeurs attendues sont posées à la main sur ces textes : aucun exemple
publié n'a été trouvé (préparation du 24 novembre 2026). Le trimestre de report
est un trimestre entier, révolu après 60 ans ; la dernière année de salariat,
les douze derniers mois de salaire. Les assurés sont nés le premier du mois et
gagnent la moitié du salaire moyen : sous le plafond, leur salaire est le
salaire utile.
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from facade import Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier

CAFAT = "cafat_nouvelle_caledonie"
STATUT = "salarie_nouvelle_caledonie"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _cafat(simulateur, naissance, entree, depart, mois=1):
    """La carrière et la pension de la CAFAT d'un salarié calédonien né le 1er
    du ``mois`` de ``naissance``, entré à ``entree`` ans, parti à ``depart`` ; hors du
    minimum où la caisse la porte depuis octobre 1969 (``cafat_minimum_de_pension``)."""
    carriere = simulateur.carriere_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=1, sexe="H",
        metiers=[Metier(STATUT, entree, 0.5)], age_liquidation=depart, part_primes=0.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == CAFAT)
    porte = sum(a.montant for a in resultat.avantages_appliques
                if a.code == "minimum_de_pension_cafat")
    return carriere, replace(pension, montant=pension.montant - porte)


def _points(pension):
    """Les points que la pension compte, et la valeur du point : sans la majoration."""
    trouve = re.search(r"([\d,.]+) points × valeur de service ([\d.]+) €", pension.detail)
    return float(trouve.group(1).replace(",", "")), float(trouve.group(2))


def _base(pension):
    """Les points à la valeur du point : la pension sans majoration."""
    points, valeur = _points(pension)
    return points * valeur


def _douze_derniers_mois(carriere):
    """Le salaire des douze derniers mois de la carrière."""
    reste, salaire = 1.0, 0.0
    for ligne in sorted(carriere.lignes, key=lambda ligne: -ligne.annee):
        part = min(reste, ligne.fraction_annee)
        salaire += ligne.revenu * part / ligne.fraction_annee
        reste -= part
        if reste <= 1e-9:
            break
    return salaire


def test_quatre_trimestres_au_dela_de_60_ans(simulateur):
    """Né en janvier 1922, à la CAFAT depuis 1958, parti à 61 ans en janvier
    1983 : quatre trimestres, 4 % du salaire de sa dernière année, sous les
    20 % de sa pension à 60 ans (vingt-quatre ans de points)."""
    carriere, pension = _cafat(simulateur, 1922, 36, 61)
    salaire = _douze_derniers_mois(carriere)
    assert "majoration du report de 4 trimestres" in pension.detail, pension.detail
    assert "(acquis à 60 ans)" in pension.detail, pension.detail
    assert pension.montant == pytest.approx(_base(pension) + 0.04 * salaire, abs=1.0)


def test_les_points_d_apres_60_ans_sont_remplaces(simulateur):
    """Le même, parti à 60 ans en janvier 1982 ou à 61 ans en janvier 1983 :
    les points comptés sont les mêmes, ceux d'avant 60 ans, servis à la valeur
    d'une année plus tard, et non augmentés d'une année de salaire (de l'ordre
    d'un vingt-quatrième)."""
    _, a_60_ans = _cafat(simulateur, 1922, 36, 60)
    _, a_61_ans = _cafat(simulateur, 1922, 36, 61)
    assert _points(a_61_ans)[0] == _points(a_60_ans)[0]
    assert 1.08 < _base(a_61_ans) / _base(a_60_ans) < 1.11


def test_le_trimestre_commence_ne_compte_pas(simulateur):
    """Né en janvier 1924, parti à 61 ans et 4 mois le 1er mai 1985 : cinq
    trimestres révolus, 5 %."""
    carriere, pension = _cafat(simulateur, 1924, 34, 61 + 4 / 12)
    salaire = _douze_derniers_mois(carriere)
    assert "majoration du report de 5 trimestres" in pension.detail, pension.detail
    assert pension.montant == pytest.approx(_base(pension) + 0.05 * salaire, abs=1.0)


def test_depuis_juin_1985_les_points_s_ajoutent_sans_majoration(simulateur):
    """Le même, parti un mois plus tard, le 1er juin 1985 : la délibération
    n° 74 a remplacé la majoration par les seuls points acquis."""
    _, pension = _cafat(simulateur, 1924, 34, 61 + 5 / 12)
    assert "majoration du report" not in pension.detail, pension.detail
    assert pension.montant == pytest.approx(_base(pension), abs=1.0)


def test_a_60_ans_aucun_report(simulateur):
    """Né en janvier 1920, parti à 60 ans en janvier 1980 : rien à majorer."""
    _, pension = _cafat(simulateur, 1920, 38, 60)
    assert "majoration du report" not in pension.detail, pension.detail


def test_sans_point_a_60_ans_rien_n_est_servi(simulateur):
    """Né en janvier 1905, entré à la CAFAT à 60 ans en 1965, parti à 65 ans en
    1970 : vingt trimestres, mais « en aucun cas » plus de 20 % d'une pension
    à 60 ans qui ne compte aucun point ; et les points d'après 60 ans ne
    comptent pas."""
    _, pension = _cafat(simulateur, 1905, 60, 65)
    assert pension.montant == 0.0, pension.detail


def test_entre_a_60_ans_en_cours_d_annee_aucun_point_a_60_ans(simulateur):
    """Né le 1er juillet 1910, entré à la CAFAT à 60 ans en juillet 1970, parti
    à 62 ans en juillet 1972 : les mois de 1970 sont tous d'après 60 ans, la
    pension à 60 ans est nulle, et la majoration aussi."""
    _, pension = _cafat(simulateur, 1910, 60, 62, mois=7)
    assert pension.montant == 0.0, pension.detail


def test_le_plafond_de_vingt_pour_cent_de_la_pension_a_60_ans(simulateur):
    """Né en janvier 1915, à la CAFAT depuis 1958, parti à 65 ans en janvier
    1980 : vingt trimestres, 20 % du salaire ; mais dix-sept ans de points à
    60 ans : la majoration s'arrête à 20 % de leur pension."""
    carriere, pension = _cafat(simulateur, 1915, 43, 65)
    salaire = _douze_derniers_mois(carriere)
    majoration = pension.montant - _base(pension)
    assert "plafonnée à 20 % de la pension à 60 ans" in pension.detail, pension.detail
    assert 0 < majoration < 0.20 * salaire
    assert majoration == pytest.approx(0.20 * _base(pension), abs=1.0)


def test_de_1961_a_1963_la_regle_de_1963(simulateur):
    """Né en janvier 1902, entré à la CAFAT en septembre 1961, parti à 61 ans
    en janvier 1963 : quatre trimestres, 4 % de son salaire, mais quatre mois
    de points à 60 ans : la majoration s'arrête à 20 % de leur pension."""
    _, pension = _cafat(simulateur, 1902, 59 + 8 / 12, 61)
    assert "majoration du report de 4 trimestres" in pension.detail, pension.detail
    assert pension.montant == pytest.approx(1.20 * _base(pension), abs=1.0)


def test_avant_un_trimestre_les_points_d_apres_60_ans_ne_comptent_deja_plus(simulateur):
    """Né en janvier 1922, parti à 60 ans et 2 mois en mars 1982 : aucun
    trimestre révolu, aucune majoration, mais la pension reste celle des points
    acquis à 60 ans : les deux mois d'après ne comptent pas."""
    _, pension = _cafat(simulateur, 1922, 36, 60 + 2 / 12)
    assert "(acquis à 60 ans)" in pension.detail, pension.detail
    assert "majoration du report de 0 trimestre " in pension.detail, pension.detail
    assert pension.montant == pytest.approx(_base(pension), abs=1.0)
