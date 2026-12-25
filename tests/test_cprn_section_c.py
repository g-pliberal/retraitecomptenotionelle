"""Le point de la section C de la complémentaire des notaires, année par année.

Le règlement du régime (arrêté du 10 juillet 2026, annexe, I, article 3,
LEGIARTI000054437637) : « il est attribué à chaque cotisant un nombre de points
correspondant à la division du montant de la cotisation par le coût
d'acquisition du point C ». Jusqu'au 25 décembre 2026, le modèle n'avait que le
rendement de l'année du départ, appliqué aux cotisations portées aux prix, et
la table de ces rendements disait que « rien n'est publié » entre 2013 et 2023.
La caisse publie pourtant les deux valeurs dans chacun de ses rapports
d'activité depuis 2016.

Les valeurs attendues viennent de l'IGAS (rapport n° 2012-110P, tableau 4, de
2004 à 2012), des rapports d'activité 2016 à 2025 de la caisse et, pour 2020 et
2021, de sa lettre, le Fil d'info n° 8 (janvier 2020, p. 4) et n° 10 (octobre
2020, p. 2).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

DONNEES = Path(__file__).resolve().parents[1] / "data" / "reference" / "regimes"
SECTION_C = "cprn_complementaire"

#: « Coût d'acquisition C », puis « Coût d'acquisition du point […] Section C » :
#: 17,69 €, « de ce fait figée depuis 2014 » (Fil d'info n° 9, mars 2020, p. 3).
PRIX = {
    2004: 12.95, 2005: 13.87, 2006: 14.88, 2007: 16.34, 2008: 17.73,
    2009: 18.71, 2010: 18.37, 2011: 17.18, 2012: 16.64,
    **{annee: 17.69 for annee in range(2014, 2027)},
}
#: « Valeur de service C », puis « Section C et Régime de Colmar et Metz ».
SERVICE = {
    2004: 0.5816, 2005: 0.5927, 2006: 0.6058, 2007: 0.6185, 2008: 0.6321,
    2009: 0.6498, 2010: 0.6583, 2011: 0.6702, 2012: 0.6848,
    2015: 0.7404, 2016: 0.7488, 2017: 0.7536, 2018: 0.7632, 2019: 0.7860,
    # + 1,78 % en 2020, puis « 0,8104 € (+ 1,30 %) » en 2021.
    2020: 0.8000, 2021: 0.8104,
    2022: 0.82, 2023: 0.8630, 2024: 0.9083, 2025: 0.9283, 2026: 0.9422,
}
#: Le taux d'appel de la section C : 4,5 % jusqu'en 2016, puis les décrets
#: annuels (n° 2017-730, 2018-1033, 2019-1484, 2020-1738, 2021-945, 2022-1633…).
TAUX = {**{a: 0.045 for a in range(2005, 2017)}, 2017: 0.0414, 2018: 0.041,
        2019: 0.04, 2020: 0.04, 2021: 0.04, **{a: 0.041 for a in range(2022, 2027)}}
#: Ce que les produits de l'office valent pour un euro de revenu, dans la fiche.
PRODUITS = 2.553


def _table(nom: str) -> list[dict]:
    lignes = [l for l in (DONNEES / nom).read_text(encoding="utf-8").splitlines()
              if not l.startswith("#")]
    return list(csv.DictReader(lignes))


def _serie(mesure: str) -> dict[int, float]:
    return {int(l["annee"]): float(l["valeur"]) for l in _table("valeurs_point.csv")
            if l["regime"] == SECTION_C and l["mesure"] == mesure}


def test_le_prix_et_la_valeur_du_point_c_sont_ceux_de_la_caisse():
    prix, service = _serie("salaire_reference"), _serie("valeur_service")
    assert {a: prix.get(a) for a in PRIX} == PRIX
    assert {a: service.get(a) for a in SERVICE} == SERVICE


def test_les_annees_que_personne_ne_publie_sont_entre_leurs_voisines():
    """2013 pour le prix, 2013 et 2014 pour la valeur de service, lue sur la
    courbe « Évolution relative des valeurs de point » du rapport 2023, p. 17 :
    + 16,9 et + 19,8 % depuis 2006, à un dixième de point près. La même courbe
    donne + 32,0 % en 2020 et + 33,8 % en 2021, que la caisse a publiés."""
    prix, service = _serie("salaire_reference"), _serie("valeur_service")
    assert PRIX[2012] < prix[2013] < PRIX[2014]
    for annee, hausse in ((2013, 16.9), (2014, 19.8), (2020, 32.0), (2021, 33.8)):
        assert 100 * (service[annee] / SERVICE[2006] - 1) == pytest.approx(hausse, abs=0.1), annee


def test_les_hausses_publiees_se_recoupent():
    """2020 : 0,7860 € et + 1,78 % (Fil d'info n° 8), ou 0,8104 € et + 1,30 %
    (n° 10). 2021 : 0,82 € et + 1,18 % (rapport 2021, p. 29)."""
    service = _serie("valeur_service")
    assert round(0.7860 * 1.0178, 4) == round(0.8104 / 1.0130, 4) == service[2020]
    assert service[2021] == pytest.approx(0.82 / 1.0118, abs=1e-4)


@pytest.mark.parametrize("annee, publie", [
    # « le taux de rendement instantané du régime passe de 3,47 % en 2009 à
    # 4,12 % en 2012 » (IGAS), dont le tableau 4 donne aussi 3,58 et 3,90 %.
    (2009, 3.47), (2010, 3.58), (2011, 3.90), (2012, 4.12),
    # « respectivement 5,13 % et 5,42 % en 2024 » (rapport 2024, p. 12) ;
    # « 5,25 % […] en 2025 » (rapport 2025, p. 12).
    (2024, 5.13), (2025, 5.25),
])
def test_le_rendement_du_point_c_est_celui_que_la_caisse_publie(annee, publie):
    prix, service = _serie("salaire_reference"), _serie("valeur_service")
    assert round(100 * service[annee] / prix[annee], 2) == publie


def test_les_cotisations_d_avant_2004_prennent_le_rendement_de_l_annee():
    """Le prix du point d'avant 2004 n'est pas publié : ces cotisations restent
    au rendement de l'année du départ, qui est le rapport des deux valeurs, et
    non plus 4,12 % de 2012 à 2023, quand il était de 4,88 % en 2023."""
    prix, service = _serie("salaire_reference"), _serie("valeur_service")
    rendements = [l for l in _table("rendements_points.csv") if l["regime"] == SECTION_C]
    for annee in range(2004, 2027):
        (ligne,) = [l for l in rendements if int(l["debut"]) <= annee <= int(l["fin"])]
        assert float(ligne["rendement"]) == pytest.approx(
            service[annee] / prix[annee], abs=5.1e-5), annee


def test_la_cotisation_achete_ses_points_au_prix_de_l_annee():
    """Né en 1959, assermenté en 2005, parti à 67 ans en 2026, à l'âge du taux
    plein : chaque année, la cotisation, les produits de l'office au taux de
    l'année, divisée par le coût d'acquisition du point C ; le tout servi à
    0,9422 €."""
    from facade import Carriere, Simulateur
    from retraite_notionnelle.types_du_pont.carriere import Metier

    simulateur = Simulateur()
    carriere = Carriere.depuis_parcours(
        annee_naissance=1959, sexe="H",
        metiers=[Metier(affiliation="notaire", age_debut=46.0, niveau_salaire=1.5)],
        age_liquidation=67.0, macro=simulateur.macro)
    prix = {**_serie("salaire_reference")}
    points = sum(ligne.revenu * PRODUITS * TAUX[ligne.annee] / prix[ligne.annee]
                 for ligne in carriere.lignes)
    assert carriere.lignes[0].annee == 2005
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (pension,) = [p for p in resultat.pensions_par_regime if p.regime == SECTION_C]
    assert pension.montant == pytest.approx(points * 0.9422, rel=1e-6)
    assert "points × valeur de service 0.9422 €" in pension.detail
