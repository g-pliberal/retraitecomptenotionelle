"""La CCI de Paris au texte : la pension du régime spécial de son personnel (RSAV).

Fiche préparée le 24 novembre 2026 hors du dépôt (dossier du projet
`architecture/cci-paris/`), intégrée le 4 décembre, première étape : l'agent de
la chambre, la pension du titre A et du titre B jusqu'au 31 décembre 2005, et,
depuis, le droit commun rétabli. Chaque valeur attendue vient du règlement de
1997 (Bulletin officiel du ministère de l'emploi et de la solidarité, n° 98/01,
p. 28, approuvé par le décret n° 97-1325), de ses modifications de 1999, de la
loi n° 2005-882 et du décret n° 91-613, jamais de ce que rend le code :

- « Chaque annuité acquise avant le 1er janvier 1998 ouvre droit à une pension
  de retraite égale à 2 % de l'indice de référence » ; « Chaque annuité
  postérieure au 1er janvier 1998 ouvre droit à une pension de retraite égale
  à 1,8 % » (titre A, art. 5, C) ; « Le nombre d'annuités […] ne peut être
  supérieur à quarante » (art. 6).
- L'indice de référence : « des 1,5 meilleures années » en 1998, des 2 en
  1999, des 3 en 2000, des 4 en 2001, des 5 depuis 2002 (art. 5, A).
- Le titre A, à soixante ans, demande « 15 ans » de service aux nés avant 1938,
  « 16 ans » aux nés en 1938, … « 18 ans » aux nés en 1940, « 20 ans » à ceux
  de 1942 et après (art. 1er A) ; « Le droit à la retraite des agents relevant
  du titre B est acquis à soixante-cinq ans révolus » (titre B, art. 1er).
- « Il est mis fin à ce régime spécial » au 1er janvier 2006 ; l'affilié dont
  les droits « n'ont pas été liquidés au 31 décembre 2005 » est rétabli au
  régime général depuis 1930 (décret n° 2006-1748, art. 4), et ses droits sont
  pris « le cas échéant, par les régimes de retraite complémentaire » (loi
  n° 2005-882, art. 70, IV), supposés à l'Arrco du non-cadre.
- « 27,93 p. 100, soit 19,58 p. 100 à la charge de l'employeur et 8,35 p. 100 à
  la charge de l'agent, à compter du 1er janvier 1995 » (décret n° 91-613,
  art. 16, II).

Le plancher de l'indice 373 (2 % sous lui) et le plafond de l'indice 1 098
(1,65 % au-delà) ne sont pas portés : la série du point parisien qui les
chiffre en euros n'est pas connue. Les cas ci-dessous restent sous le seuil
qu'ils toucheraient, ou le disent.
"""

from __future__ import annotations

import csv
import re

import pytest

from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

from facade import Carriere, Simulateur, ouvrir

STATUT = "agent_cci_paris"
REGIME = "cci_paris"
PRIVE = "salarie_prive_non_cadre"


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def plafonds() -> dict[int, float]:
    with open(RACINE_DONNEES / "reference" / "macro" / "plafond_securite_sociale.csv", encoding="utf-8") as f:
        lignes = [l for l in csv.reader(x for x in f if x.strip() and not x.startswith("#"))]
    return {int(l[0]): float(l[1]) for l in lignes if l[0][:1].isdigit()}


def _carriere(s, naissance, lignes, age=60.0):
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    return Carriere.depuis_releve(
        annee_naissance=naissance, sexe="H", releve=releve, age_liquidation=age,
        macro=s.macro, mois_naissance=1, jour_naissance=15)


def _resultat(s, naissance, lignes, age=60.0):
    return s.scenario_actuel.calculer(_carriere(s, naissance, lignes, age))


def _ouverture(s, naissance, lignes, age=60.0) -> float:
    carriere = _carriere(s, naissance, lignes, age)
    periode = s.catalogue[REGIME].a_la_date(date_d_effet(carriere))
    return ouvrir.age_ouverture(s.scenario_actuel, periode, carriere)


def _pensions(s, naissance, lignes, age=60.0) -> dict:
    return {p.regime: p for p in _resultat(s, naissance, lignes, age).pensions_par_regime
            if p.montant}


def _salaire_de_reference(pension) -> float:
    trouve = re.search(r"SR ([\d,]+\.\d+) €", pension.detail)
    assert trouve, pension.detail
    return float(trouve.group(1).replace(",", ""))


def _annees(statut, debut, fin, plafonds, part=0.8):
    """Un salaire à `part` du plafond de chaque année : le salaire de référence
    revalorisé en reste proche, quelles que soient les années retenues."""
    return [(a, statut, part * plafonds[a]) for a in range(debut, fin + 1)]


# -- le statut -------------------------------------------------------------------

def test_les_annees_de_la_chambre_vont_au_seul_regime_special(s):
    assert set(s.affiliations.regimes(STATUT, 1980, 1965)) == {REGIME}
    assert set(s.affiliations.regimes(STATUT, 2005, 1965)) == {REGIME}


def test_depuis_2006_le_droit_commun_du_salarie(s):
    """Loi n° 2005-882, art. 70 : fin du régime au 1er janvier 2006."""
    assert set(s.affiliations.regimes(STATUT, 2006, 1965)) == set(
        s.affiliations.regimes(PRIVE, 2006, 1965))
    assert set(s.affiliations.regimes(STATUT, 2020, 1965)) == set(
        s.affiliations.regimes(PRIVE, 2020, 1965))


# -- la pension du titre A -------------------------------------------------------

def test_cas_c1_trente_trois_annuites_a_2_pour_cent_et_deux_a_1_8(s, plafonds):
    """Né en janvier 1940, à la chambre de 1965 à 1999, pension au 1er février
    2000 : 33 annuités d'avant 1998 à 2 % et 2 depuis à 1,8 % (le mois de
    janvier 2000, moins de trois mois, est négligé : art. 5, B), soit 69,6 % de
    l'indice de référence ; ni régime général ni Arrco."""
    pensions = _pensions(s, 1940, _annees(STATUT, 1965, 1999, plafonds))
    assert set(pensions) == {REGIME}
    pension = pensions[REGIME]
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (33 * 0.02 + 2 * 0.018), rel=1e-4)


def test_quarante_annuites_au_plus(s, plafonds):
    """Né en janvier 1940, à la chambre de 1955 à 1999 : 43 annuités d'avant
    1998, quarante comptées, 80 % (art. 6)."""
    pension = _pensions(s, 1940, _annees(STATUT, 1955, 1999, plafonds))[REGIME]
    assert pension.montant == pytest.approx(_salaire_de_reference(pension) * 0.80, rel=1e-4)


def test_en_2000_les_trois_meilleures_annees(s, plafonds):
    """Effet en 2000 : l'indice moyen des trois meilleures années. Une seule à
    1,6 plafond, les autres à 0,4 : le salaire de référence est près de
    (1,6 + 0,4 + 0,4) / 3 = 0,8 plafond, aux revalorisations près."""
    lignes = _annees(STATUT, 1965, 1998, plafonds, 0.4) + _annees(STATUT, 1999, 1999, plafonds, 1.6)
    pension = _pensions(s, 1940, lignes)[REGIME]
    assert _salaire_de_reference(pension) == pytest.approx(0.8 * plafonds[1999], rel=0.03)


def test_en_1998_une_annee_et_demie(s, plafonds):
    """Effet au 1er février 1998, né en janvier 1938 : l'indice moyen des 1,5
    meilleures années, la meilleure entière et la moitié de la suivante :
    (1,6 + 0,5 × 0,4) / 1,5 = 1,2 plafond, aux revalorisations près."""
    lignes = (_annees(STATUT, 1970, 1995, plafonds, 0.4) + _annees(STATUT, 1996, 1996, plafonds, 1.6)
              + _annees(STATUT, 1997, 1997, plafonds, 0.4))
    pension = _pensions(s, 1938, lignes)[REGIME]
    assert _salaire_de_reference(pension) == pytest.approx(1.2 * plafonds[1997], rel=0.03)


def test_dix_sept_ans_ne_font_pas_le_titre_a_du_ne_en_1940(s, plafonds):
    """Né en 1940 : dix-huit ans pour le titre A. Avec dix-sept, le droit
    s'ouvre au titre B, à soixante-cinq ans."""
    assert _ouverture(s, 1940, _annees(STATUT, 1983, 1999, plafonds)) == 65.0


def test_dix_huit_ans_font_le_titre_a_du_ne_en_1940(s, plafonds):
    assert _ouverture(s, 1940, _annees(STATUT, 1982, 1999, plafonds)) == 60.0


# -- depuis 2006, le droit commun rétabli --------------------------------------------

def test_depuis_2006_les_annees_de_la_chambre_sont_retablies_au_droit_commun(s, plafonds):
    """Né en janvier 1946, à la chambre de 1970 à 2005, salarié en 2006,
    pension au 1er février 2006 : le régime spécial a pris fin, ses années sont
    rétablies au régime général et aux complémentaires, comme celles d'un
    salarié du privé (décret n° 2006-1748)."""
    agent = _annees(STATUT, 1970, 2006, plafonds)
    salarie = _annees(PRIVE, 1970, 2006, plafonds)
    pensions = _pensions(s, 1946, agent)
    assert REGIME not in pensions
    attendu = _pensions(s, 1946, salarie)
    assert {c: round(p.montant, 2) for c, p in pensions.items()} == {
        c: round(p.montant, 2) for c, p in attendu.items()}


# -- la cotisation ---------------------------------------------------------------

def test_la_retenue_de_1995_est_de_8_35_sur_27_93(s):
    carriere = Carriere.depuis_releve(
        annee_naissance=1940, sexe="H",
        releve=[LigneRelevee(a, STATUT, 30000.0, 4) for a in range(1965, 2000)],
        age_liquidation=60, macro=s.macro, mois_naissance=1, jour_naissance=15)
    detail = s.constructeur.cotisation_annuelle(carriere, 1995)
    # Le compte, sous les réglages par défaut, ne porte que la part de l'agent.
    assert dict(detail.par_regime)[REGIME] == pytest.approx(
        detail.assiette_retenue * 0.0835, rel=1e-3)
