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
    """Né en 1940 : dix-huit ans pour le titre A. Avec dix-sept, et sans les
    157 trimestres du taux plein du régime général, le titre B dès soixante ans
    (effet au 1er février 2000, depuis la modification de 1999), abattu de 4 %
    pour l'année qui manque au titre A ; 15 annuités à 2 %, 2 à 1,8 %."""
    assert _ouverture(s, 1940, _annees(STATUT, 1983, 1999, plafonds)) == 60.0
    pension = _pensions(s, 1940, _annees(STATUT, 1983, 1999, plafonds))[REGIME]
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (15 * 0.02 + 2 * 0.018) * 0.96, rel=1e-4)


def test_dix_huit_ans_font_le_titre_a_du_ne_en_1940(s, plafonds):
    assert _ouverture(s, 1940, _annees(STATUT, 1982, 1999, plafonds)) == 60.0


# -- depuis 2006, le droit commun rétabli --------------------------------------------

def test_depuis_2006_les_annees_de_la_chambre_sont_retablies_au_droit_commun(s, plafonds):
    """Né en janvier 1946, à la chambre de 1970 à 2005, salarié en 2006,
    pension au 1er février 2006 : le régime spécial a pris fin, ses années sont
    rétablies au régime général et aux complémentaires, comme celles d'un
    salarié du privé (décret n° 2006-1748) ; la chambre n'y ajoute que sa
    prestation complémentaire (dispositif, article 9).

    L'Arrco les compte au taux obligatoire de l'accord, comme celles du salarié
    agricole : aucun texte lu ne dit que la chambre en ait choisi un autre, et la
    moyenne des entreprises du privé n'est pas la sienne."""
    pensions = _pensions(s, 1946, _annees(STATUT, 1970, 2006, plafonds))
    salarie = _pensions(s, 1946, _annees(PRIVE, 1970, 2006, plafonds))
    agricole = _pensions(s, 1946, _annees("salarie_agricole", 1970, 2006, plafonds))
    complementaires = set(pensions) - {REGIME, "regime_general"}
    assert complementaires == set(agricole) - {"msa_salaries"} >= {"arrco"}
    assert pensions["regime_general"].montant == pytest.approx(salarie["regime_general"].montant)
    for code in complementaires:
        assert pensions[code].montant == pytest.approx(agricole[code].montant), code
    assert pensions["arrco"].montant < 0.8 * salarie["arrco"].montant
    assert "prestation complémentaire" in pensions[REGIME].detail


def test_en_2005_le_regime_special_liquide_seul_ses_annees(s, plafonds):
    """Né en janvier 1945, salarié de 1963 à 1974, à la chambre de 1975 à 2004,
    pension au 1er février 2005 : le régime spécial vit jusqu'au 31 décembre
    2005 (loi n° 2005-882, art. 70, I) et liquide ses seules années, le
    régime général les siennes. Trente ans de chambre : vingt-trois annuités
    d'avant 1998 à 2 %, sept depuis à 1,8 %, soit 92 + 28 × 160 / 177,78 =
    117,2 trimestres sur 160 (titre A, 80 % en quarante annuités) ; douze ans
    de privé, 48 trimestres au régime général."""
    lignes = _annees(PRIVE, 1963, 1974, plafonds) + _annees(STATUT, 1975, 2004, plafonds)
    pensions = _pensions(s, 1945, lignes)
    cci = pensions[REGIME]
    assert "ensemble" not in cci.detail
    assert "117.2/160" in cci.detail
    assert cci.montant == pytest.approx(_salaire_de_reference(cci) * 0.80 * 117.2 / 160, rel=1e-4)
    assert "regime_general" in pensions
    assert "× 48/" in pensions["regime_general"].detail


# -- la cotisation ---------------------------------------------------------------

def test_la_retenue_de_1995_est_de_8_35_sur_27_93(s):
    carriere = Carriere.depuis_releve(
        annee_naissance=1940, sexe="H",
        releve=[LigneRelevee(a, STATUT, 30000.0, 4) for a in range(1965, 2000)],
        age_liquidation=60, macro=s.macro, mois_naissance=1, jour_naissance=15)
    detail = s.constructeur.cotisation_annuelle(carriere, 1995)
    # Le compte, sous les réglages par défaut, ne porte que la part de l'agent, moins
    # la remise de 42 F par mois, jusqu'en août (décret n° 91-613, articles 17 et 19).
    assert dict(detail.par_regime)[REGIME] == pytest.approx(
        detail.assiette_retenue * 0.0835 - 8 * 42 / 6.55957, rel=1e-3)


# -- les départs avant soixante ans, le titre B à soixante ans (étape 2) ----------
#
# Règlement de 1997, titre A, article 3 : « Au 1er juillet 1998 l'âge minimum
# des départs anticipés est porté à cinquante-sept ans. » Sans abattement,
# l'ancienneté à la chambre de la génération : « 1941 31 ans 1942 32 ans 1943 et
# après 33 ans » ; avec abattement, « 150 trimestres » tous régimes, « Dont
# CCIP » « 1942 […] 24 ans », « pour un départ à 57 ans : 10 % ; pour un départ
# à 58 ans : 6,5 % ; pour un départ à 59 ans : 3 % ». Les mères de trois
# enfants, « quel que soit leur âge », avec la durée du titre A « qui leur [est]
# spécifique » : « 17 ans en 2001 » (article 1er A). Titre B, article 2 :
# « Jusqu'au 31 décembre 2002 », « dès soixante ans » avec quinze ans
# d'ancienneté et « 150 trimestres de cotisations, tous régimes confondus » ;
# et, depuis la modification du 21 juin 1999 (pensions prenant effet à compter
# du 1er novembre 1999), sans le taux plein du régime général, « dès 60 ans »
# avec un abattement selon les années « manquantes pour atteindre le titre A » :
# « De 4 ans à moins de 5 ans 11,00 % Par année supplémentaire Majoration de
# 0,25 % ».

def _carriere_de(s, naissance, lignes, age, **options):
    releve = [LigneRelevee(annee, statut, revenu, 4) for annee, statut, revenu in lignes]
    options.setdefault("sexe", "H")
    return Carriere.depuis_releve(
        annee_naissance=naissance, releve=releve, age_liquidation=age,
        macro=s.macro, mois_naissance=1, jour_naissance=15, **options)


def _ouverture_de(s, carriere) -> float:
    periode = s.catalogue[REGIME].a_la_date(date_d_effet(carriere))
    return ouvrir.age_ouverture(s.scenario_actuel, periode, carriere)


def _pension_de(s, carriere):
    return {p.regime: p for p in s.scenario_actuel.calculer(carriere).pensions_par_regime}[REGIME]


def test_a_57_ans_sans_abattement_avec_33_ans_de_chambre(s, plafonds):
    """Né en janvier 1943, à la chambre de 1966 à 1999 (34 ans) : parti à
    cinquante-sept ans, effet au 1er février 2000, sans abattement : 32 annuités
    d'avant 1998 à 2 %, 2 depuis à 1,8 %."""
    carriere = _carriere_de(s, 1943, _annees(STATUT, 1966, 1999, plafonds), 57.0)
    assert _ouverture_de(s, carriere) == 57.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (32 * 0.02 + 2 * 0.018), rel=1e-4)


def test_a_57_ans_trente_deux_ans_de_chambre_ne_suffisent_pas_sans_les_150_trimestres(s, plafonds):
    """Né en 1943, 32 ans de chambre et rien d'autre : ni les 33 ans sans
    abattement, ni les 150 trimestres tous régimes de la voie avec abattement
    (128) ; le titre A, à soixante ans."""
    carriere = _carriere_de(s, 1943, _annees(STATUT, 1968, 1999, plafonds), 57.0)
    assert _ouverture_de(s, carriere) == 60.0


def _cadre_puis_chambre(plafonds, prive, chambre):
    return _annees(PRIVE, prive[0], prive[1], plafonds) + _annees(STATUT, chambre[0], chambre[1], plafonds)


def test_a_57_ans_abattement_de_10_pour_cent(s, plafonds):
    """Né en janvier 1942, salarié de 1960 à 1974, à la chambre de 1975 à 1998
    (24 ans, 156 trimestres en tout) : parti à cinquante-sept ans, effet au
    1er février 1999, abattement de 10 % ; 23 annuités à 2 %, une à 1,8 %."""
    carriere = _carriere_de(s, 1942, _cadre_puis_chambre(plafonds, (1960, 1974), (1975, 1998)), 57.0)
    assert _ouverture_de(s, carriere) == 57.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (23 * 0.02 + 1 * 0.018) * 0.90, rel=1e-4)


def test_a_58_ans_abattement_de_6_5_pour_cent(s, plafonds):
    """Le même, à la chambre jusqu'en 1999, parti à cinquante-huit ans (effet au
    1er février 2000) : 6,5 % ; 23 annuités à 2 %, deux à 1,8 %."""
    carriere = _carriere_de(s, 1942, _cadre_puis_chambre(plafonds, (1960, 1974), (1975, 1999)), 58.0)
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (23 * 0.02 + 2 * 0.018) * 0.935, rel=1e-4)


def test_a_57_ans_vingt_trois_ans_de_chambre_ne_suffisent_pas_au_ne_en_1942(s, plafonds):
    carriere = _carriere_de(s, 1942, _cadre_puis_chambre(plafonds, (1959, 1975), (1976, 1998)), 57.0)
    assert _ouverture_de(s, carriere) == 60.0


def test_la_mere_de_trois_enfants_part_a_tout_age(s, plafonds):
    """Née en janvier 1956, mère de trois enfants, à la chambre de 1983 à 2000
    (18 ans, la durée de 2001 en demande 17) : partie à quarante-cinq ans, effet
    au 1er février 2001, jouissance immédiate, sans abattement."""
    carriere = _carriere_de(s, 1956, _annees(STATUT, 1983, 2000, plafonds), 45.0,
                            sexe="F", nombre_enfants=3)
    assert _ouverture_de(s, carriere) <= 45.0
    assert _pension_de(s, carriere).montant > 0


def test_la_mere_de_deux_enfants_releve_du_titre_b(s, plafonds):
    """La même, mère de deux enfants : la durée de sa génération, vingt ans, lui
    manque ; titre B, à soixante ans au plus tôt."""
    carriere = _carriere_de(s, 1956, _annees(STATUT, 1983, 2000, plafonds), 45.0,
                            sexe="F", nombre_enfants=2)
    assert _ouverture_de(s, carriere) == 60.0


def test_titre_b_a_60_ans_avec_quinze_ans_et_150_trimestres_jusqu_en_2002(s, plafonds):
    """Né en janvier 1941 (dix-neuf ans pour le titre A), salarié de 1961 à
    1983, à la chambre de 1984 à 2000 (17 ans, 160 trimestres en tout) : titre B
    dès soixante ans, effet au 1er février 2001, sans abattement ; 14 annuités
    à 2 %, 3 à 1,8 %."""
    carriere = _carriere_de(s, 1941, _cadre_puis_chambre(plafonds, (1961, 1983), (1984, 2000)), 60.0)
    assert _ouverture_de(s, carriere) == 60.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (14 * 0.02 + 3 * 0.018), rel=1e-4)


def test_titre_b_a_60_ans_sans_le_taux_plein_abattement_de_12_pour_cent(s, plafonds):
    """Né en janvier 1943 (vingt ans pour le titre A), salarié de 1965 à 1990,
    à la chambre de 1991 à 2002 (12 ans ; 152 trimestres, sous les 160 du taux
    plein du régime général) : titre B dès soixante ans, effet au 1er février
    2003 ; huit années manquantes, 11 % et quatre fois 0,25 point : 12 %."""
    carriere = _carriere_de(s, 1943, _cadre_puis_chambre(plafonds, (1965, 1990), (1991, 2002)), 60.0)
    assert _ouverture_de(s, carriere) == 60.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (7 * 0.02 + 5 * 0.018) * 0.88, rel=1e-4)


def test_titre_b_avec_le_taux_plein_part_a_60_ans_sans_abattement_depuis_2003(s, plafonds):
    """Le même, salarié depuis 1963 (160 trimestres) : la voie de 2002 est
    close, et celle de 1999 vise qui n'a pas le taux plein. Le texte ne dit rien
    de qui l'a ; lecture retenue, déclarée : l'abattement
    punit le taux plein manquant, celui qui l'a part à soixante ans sans
    abattement. Effet au 1er février 2003 : 7 annuités à 2 %, 5 à 1,8 %."""
    carriere = _carriere_de(s, 1943, _cadre_puis_chambre(plafonds, (1963, 1990), (1991, 2002)), 60.0)
    assert _ouverture_de(s, carriere) == 60.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (7 * 0.02 + 5 * 0.018), rel=1e-4)


def test_avant_novembre_1999_le_titre_b_avec_le_taux_plein_attend_65_ans(s, plafonds):
    """Né en janvier 1939, salarié de 1959 à 1985 puis à la chambre de 1986 à
    1998 (13 ans, sans les quinze de la voie de 2002) : effet au 1er février
    1999, avant la modification de 1999 ; soixante-cinq ans."""
    carriere = _carriere_de(s, 1939, _cadre_puis_chambre(plafonds, (1959, 1985), (1986, 1998)), 60.0)
    assert _ouverture_de(s, carriere) == 65.0


def test_la_duree_du_titre_a_est_celle_de_la_generation(s, plafonds):
    """Né en janvier 1938 : seize ans (article 1er A). À la chambre de 1984 à
    1999 (seize ans), parti à soixante-deux ans, effet au 1er février 2000 : titre A, sans
    abattement, quand l'année 2000 demande dix-huit ans à ceux qui ont alors
    soixante ans ; 14 annuités à 2 %, 2 à 1,8 %."""
    carriere = _carriere_de(s, 1938, _annees(STATUT, 1984, 1999, plafonds), 62.0)
    # Les seize ans sont réunis fin 1999, à près de soixante-deux ans.
    assert _ouverture_de(s, carriere) < 62.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (14 * 0.02 + 2 * 0.018), rel=1e-4)


def test_a_59_ans_abattement_de_3_pour_cent(s, plafonds):
    """Né en janvier 1942, salarié de 1960 à 1974, à la chambre de 1975 à 2000,
    parti à cinquante-neuf ans, effet au 1er février 2001 : 3 % ; 23 annuités
    à 2 %, 3 à 1,8 %."""
    carriere = _carriere_de(s, 1942, _cadre_puis_chambre(plafonds, (1960, 1974), (1975, 2000)), 59.0)
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (23 * 0.02 + 3 * 0.018) * 0.97, rel=1e-4)


def test_l_ancien_agent_attend_soixante_ans(s, plafonds):
    """Né en 1942, à la chambre de 1958 à 1990 (33 ans), salarié ensuite :
    « Les affiliés cessant leurs fonctions à la CCIP avant l'âge de soixante
    ans sans demander la liquidation de leur retraite ont droit à une pension
    dont le versement est différé jusqu'à […] soixante ans » (titre A, art. 2) ;
    pas de départ à cinquante-sept ans en 1999."""
    lignes = _annees(STATUT, 1958, 1990, plafonds) + _annees(PRIVE, 1991, 1998, plafonds)
    carriere = _carriere_de(s, 1942, lignes, 57.0)
    assert _ouverture_de(s, carriere) == 60.0


def test_les_deux_voies_du_titre_b_la_plus_douce_l_emporte(s, plafonds):
    """Né en janvier 1941 (dix-neuf ans), salarié de 1963 à 1983, à la chambre
    de 1984 à 2000 (17 ans, 152 trimestres, sous les 158 de sa génération au
    régime général) : en 2001, la voie de 2002 (quinze ans, 150 trimestres)
    sert sans abattement, quand celle de 1999 en ôterait 6 % ; 14 annuités à 2 %,
    3 à 1,8 %."""
    carriere = _carriere_de(s, 1941, _cadre_puis_chambre(plafonds, (1963, 1983), (1984, 2000)), 60.0)
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (14 * 0.02 + 3 * 0.018), rel=1e-4)


def test_le_titre_b_a_65_ans_sans_abattement(s, plafonds):
    """Né en janvier 1937 (quinze ans pour le titre A), à la chambre de 1990 à
    2001 (12 ans, trois manquants), parti à soixante-cinq ans, effet au
    1er février 2002 : « Le droit à la retraite des agents relevant du titre B
    est acquis à soixante-cinq ans révolus », sans l'abattement de 8,5 % du
    départ à soixante ans ; 8 annuités à 2 %, 4 à 1,8 %."""
    carriere = _carriere_de(s, 1937, _annees(STATUT, 1990, 2001, plafonds), 65.0)
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (8 * 0.02 + 4 * 0.018), rel=1e-4)


def test_le_titre_b_a_60_ans_trois_annees_manquantes_8_5_pour_cent(s, plafonds):
    """Le même, parti à soixante ans, né en janvier 1942 (vingt ans), à la
    chambre de 1985 à 2001 (17 ans), effet au 1er février 2002 : 8,5 % ;
    13 annuités à 2 %, 4 à 1,8 %."""
    carriere = _carriere_de(s, 1942, _annees(STATUT, 1985, 2001, plafonds), 60.0)
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (13 * 0.02 + 4 * 0.018) * 0.915, rel=1e-4)


def test_la_mere_sous_la_duree_de_l_annee_attend(s, plafonds):
    """Née en janvier 1956, mère de trois enfants, à la chambre de 1986 à 2000
    (15 ans ; 2001 en demande 17) : pas de départ immédiat à quarante-cinq ans."""
    carriere = _carriere_de(s, 1956, _annees(STATUT, 1986, 2000, plafonds), 45.0,
                            sexe="F", nombre_enfants=3)
    assert _ouverture_de(s, carriere) >= 60.0


def test_le_pere_de_trois_enfants_n_a_pas_la_voie_des_meres(s, plafonds):
    carriere = _carriere_de(s, 1956, _annees(STATUT, 1983, 2000, plafonds), 45.0,
                            sexe="H", nombre_enfants=3)
    assert _ouverture_de(s, carriere) >= 60.0


# -- les enfants (titre A, article 6 ; titre B, article 3) -------------------------
#
# « Les agents féminins bénéficient d'une bonification d'âge et de service d'une
# année par enfant. Cette bonification est portée à deux ans pour chaque enfant
# élevé au moins neuf ans avant l'âge de seize ans […]. En aucun cas, les
# bonifications ne peuvent avoir pour effet de réduire de plus d'un cinquième la
# durée des services exigée pour prétendre à une pension de retraite. » ; « La
# pension est majorée de 10 % pour tout agent ayant élevé trois enfants jusqu'à
# l'âge de seize ans », × 0,86 en 2000, × 0,77 en 2002 (titre A, article 6). « Aucune bonification ni
# majoration n'interviennent dans la détermination des pensions des agents
# relevant du titre B » (titre B, article 3). Lecture retenue, que le texte ne
# dit pas : l'annuité de bonification à 2 %, comme les annuités d'avant 1998.

def _majoration_servie(s, carriere) -> float:
    resultat = s.scenario_actuel.calculer(carriere)
    return sum(dict(a.par_regime).get(REGIME, 0.0) for a in resultat.avantages_appliques
               if a.code == "majoration_enfants")


def test_le_titre_b_n_a_pas_la_majoration_pour_enfants(s, plafonds):
    """Né en janvier 1940, dix-sept ans à la chambre (1983 à 1999), père de trois
    enfants : titre B à soixante ans, abattu de 4 % ; aucune majoration."""
    carriere = _carriere_de(s, 1940, _annees(STATUT, 1983, 1999, plafonds), 60.0,
                            nombre_enfants=3)
    assert _majoration_servie(s, carriere) == 0.0


def test_le_titre_a_garde_la_majoration_de_8_6_pour_cent_en_2000(s, plafonds):
    """Né en janvier 1940, à la chambre de 1965 à 1999, père de trois enfants :
    10 % × 0,86 de la pension (cas C2 du dossier)."""
    carriere = _carriere_de(s, 1940, _annees(STATUT, 1965, 1999, plafonds), 60.0,
                            nombre_enfants=3)
    assert _majoration_servie(s, carriere) == pytest.approx(
        0.086 * _pension_de(s, carriere).montant, rel=1e-4)


def test_la_mere_a_deux_annees_de_bonification_par_enfant_eleve_neuf_ans(s, plafonds):
    """Née en janvier 1940, à la chambre de 1970 à 1999, trois enfants nés en
    1965, 1967 et 1969, pension au 1er février 2000 : 28 annuités d'avant 1998
    et six de bonification à 2 %, deux à 1,8 %."""
    carriere = _carriere_de(s, 1940, _annees(STATUT, 1970, 1999, plafonds), 60.0,
                            sexe="F", nombre_enfants=3,
                            naissances_enfants=("1965", "1967", "1969"))
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * ((28 + 6) * 0.02 + 2 * 0.018), rel=1e-4)


def test_l_enfant_qui_n_a_pas_neuf_ans_vaut_une_annee(s, plafonds):
    """Née en janvier 1956, à la chambre de 1983 à 2000, trois enfants nés en
    1985, 1990 et 1995, partie à quarante-cinq ans (effet au 1er février 2001) :
    le dernier n'a pas neuf ans, 2 + 2 + 1 années de bonification ; 15 annuités
    d'avant 1998 et 5 de bonification à 2 %, 3 à 1,8 %."""
    carriere = _carriere_de(s, 1956, _annees(STATUT, 1983, 2000, plafonds), 45.0,
                            sexe="F", nombre_enfants=3,
                            naissances_enfants=("1985", "1990", "1995"))
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * ((15 + 5) * 0.02 + 3 * 0.018), rel=1e-4)


def test_la_bonification_ouvre_le_titre_a(s, plafonds):
    """Née en janvier 1942 (vingt ans pour le titre A), à la chambre de 1985 à
    2001 (17 ans), deux enfants nés en 1970 et 1972 : quatre années de
    bonification, le cinquième de vingt ans, font le titre A ; à soixante ans,
    effet au 1er février 2002, sans abattement : 13 annuités d'avant 1998 et
    4 de bonification à 2 %, 4 à 1,8 %. L'homme de la même carrière relève du
    titre B, abattu de 8,5 %."""
    carriere = _carriere_de(s, 1942, _annees(STATUT, 1985, 2001, plafonds), 60.0,
                            sexe="F", nombre_enfants=2, naissances_enfants=("1970", "1972"))
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * ((13 + 4) * 0.02 + 4 * 0.018), rel=1e-4)


def test_la_bonification_ne_reduit_la_duree_que_d_un_cinquieme(s, plafonds):
    """Née en janvier 1942, à la chambre de 1987 à 2001 (15 ans), trois enfants
    nés en 1966, 1968 et 1970 : six années de bonification, quatre au plus pour
    le droit (le cinquième de vingt), 19 ans : titre B, sans bonification ni
    majoration aux annuités. Les années qui manquent au titre A se comptent
    avec les bonifications (lecture retenue, déclarée) : une, abattue de 4 % (« De 1 an à moins de 2 ans 4,00 % ») ;
    11 annuités à 2 %, 4 à 1,8 %."""
    carriere = _carriere_de(s, 1942, _annees(STATUT, 1987, 2001, plafonds), 60.0,
                            sexe="F", nombre_enfants=3,
                            naissances_enfants=("1966", "1968", "1970"))
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (11 * 0.02 + 4 * 0.018) * 0.96, rel=1e-4)
    assert _majoration_servie(s, carriere) == 0.0


def test_la_mere_de_trois_enfants_au_titre_a_par_la_duree_des_meres(s, plafonds):
    """Née en janvier 1953, à la chambre de 1983 à 1997 (15 ans, la durée des
    mères de 1998 ; vingt pour sa génération), trois enfants nés en 1990, 1992
    et 1994, partie à quarante-cinq ans, effet au 1er février 1998 : titre A
    par les « conditions du titre A qui leur sont spécifiques » (article 3) ;
    un an de bonification par enfant de moins de neuf ans, 15 + 3 annuités à
    2 % ; majoration de 10 % × 0,95, quand le troisième enfant a seize ans, en
    mai 2010."""
    carriere = _carriere_de(s, 1953, _annees(STATUT, 1983, 1997, plafonds), 45.0,
                            sexe="F", nombre_enfants=3,
                            naissances_enfants=("1990-03-10", "1992-04-10", "1994-05-10"))
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (15 + 3) * 0.02, rel=1e-4)
    assert _majoration_servie(s, carriere) == 0.0
    majoration, = (a for a in s.scenario_actuel.calculer(carriere).avantages_appliques
                   if a.code == "majoration_enfants")
    (_, depart), (jour, parts) = majoration.a_venir
    assert depart == () and jour == "2010-05-10"
    assert dict(parts)[REGIME] == pytest.approx(0.095 * pension.montant, rel=1e-4)


def test_l_enfant_ne_apres_l_effet_n_a_pas_de_bonification(s, plafonds):
    """La mère du cas de 2000, un quatrième enfant né après le départ : six
    années de bonification, pas sept."""
    carriere = _carriere_de(s, 1940, _annees(STATUT, 1970, 1999, plafonds), 60.0,
                            sexe="F", nombre_enfants=4,
                            naissances_enfants=("1965", "1967", "1969", "2001"))
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * ((28 + 6) * 0.02 + 2 * 0.018), rel=1e-4)


# -- la mère d'un enfant handicapé (modification du 21 juin 1999) ------------------
#
# Titre A, article 3 (BO n° 99/42, p. 2865), pour les pensions prenant effet
# depuis le 1er novembre 1999 : « Les dispositions spécifiques aux mères de trois
# enfants ou plus sont étendues aux mères ayant un enfant handicapé aux
# conditions suivantes : une commission départementale d'éducation spéciale
# (CDES) a reconnu à l'enfant un taux d'incapacité qui justifie l'attribution de
# l'allocation d'éducation spéciale […] ; l'enfant […] ne vit pas en internat
# dans un établissement spécialisé. » L'enfant invalide à 80 % que la saisie
# déclare justifie l'allocation (L. 541-1 du code de la sécurité sociale) ;
# l'internat n'est pas saisi, supposé absent.

def _mere_d_un_enfant(s, plafonds, naissance, chambre, age, invalide_depuis,
                      sexe="F", enfant="1985"):
    invalides = [] if invalide_depuis is False else [{"enfant": 1, "depuis": invalide_depuis}]
    return _carriere_de(s, naissance, _annees(STATUT, *chambre, plafonds), age,
                        sexe=sexe, nombre_enfants=1, naissances_enfants=(enfant,),
                        enfants_invalides=invalides)


def test_la_mere_d_un_enfant_handicape_part_a_tout_age_depuis_novembre_1999(s, plafonds):
    """Née en janvier 1956, à la chambre de 1983 à 2000 (18 ans ; la durée des
    mères de 2001 en demande 17), un enfant né en 1985, invalide depuis sa
    naissance : partie à quarante-cinq ans, effet au 1er février 2001,
    jouissance immédiate sans abattement ; deux années de bonification pour
    l'enfant élevé neuf ans, 15 + 2 annuités à 2 %, 3 à 1,8 %."""
    carriere = _mere_d_un_enfant(s, plafonds, 1956, (1983, 2000), 45.0, None)
    assert _ouverture_de(s, carriere) <= 45.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * ((15 + 2) * 0.02 + 3 * 0.018), rel=1e-4)


def test_la_mere_d_un_enfant_valide_attend_soixante_ans(s, plafonds):
    carriere = _mere_d_un_enfant(s, plafonds, 1956, (1983, 2000), 45.0, False)
    assert _ouverture_de(s, carriere) >= 60.0


def test_l_enfant_reconnu_handicape_apres_le_depart_n_ouvre_rien(s, plafonds):
    carriere = _mere_d_un_enfant(s, plafonds, 1956, (1983, 2000), 45.0, "2002")
    assert _ouverture_de(s, carriere) >= 60.0


def test_avant_novembre_1999_l_enfant_handicape_n_ouvre_rien(s, plafonds):
    """Née en janvier 1954, à la chambre de 1983 à 1998 (16 ans ; 15,5 en
    1999) : partie à quarante-cinq ans, effet au 1er février 1999, avant la
    modification de 1999."""
    carriere = _mere_d_un_enfant(s, plafonds, 1954, (1983, 1998), 45.0, None)
    assert _ouverture_de(s, carriere) >= 60.0


def test_la_mere_d_un_enfant_handicape_a_le_titre_a_par_la_duree_des_meres(s, plafonds):
    """Née en janvier 1956, à la chambre de 1984 à 2000 (17 ans, la durée des
    mères de 2001 ; vingt pour sa génération, que deux années de bonification
    n'atteignent pas), un enfant né en 1985, invalide depuis sa naissance :
    partie à quarante-cinq ans, effet au 1er février 2001, au titre A par les
    « dispositions spécifiques aux mères de trois enfants » qui lui sont
    étendues ; 14 + 2 annuités à 2 %, 3 à 1,8 %."""
    carriere = _mere_d_un_enfant(s, plafonds, 1956, (1984, 2000), 45.0, None)
    assert _ouverture_de(s, carriere) <= 45.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * ((14 + 2) * 0.02 + 3 * 0.018), rel=1e-4)


def test_l_enfant_handicape_de_moins_d_un_an_ouvre_le_depart(s, plafonds):
    """L'allocation d'éducation spéciale est due dès la naissance : la mère de
    2001, un enfant né en septembre 2000, invalide depuis sa naissance, part
    à quarante-cinq ans."""
    carriere = _mere_d_un_enfant(s, plafonds, 1956, (1983, 2000), 45.0, None, enfant="2000-09")
    assert _ouverture_de(s, carriere) <= 45.0


def test_le_pere_d_un_enfant_handicape_n_a_pas_la_voie_des_meres(s, plafonds):
    carriere = _mere_d_un_enfant(s, plafonds, 1956, (1983, 2000), 45.0, None, sexe="H")
    assert _ouverture_de(s, carriere) >= 60.0


# -- l'inapte à cinquante-cinq ans et l'invalide (titre A, articles 3 et 4) --------
#
# Titre A, article 3 (BO n° 98/01, p. 28) : « Tout agent qui s'estime
# physiquement inapte à l'emploi qu'il occupe et qui satisfait aux conditions du
# titre A peut demander, s'il est âgé d'au moins cinquante-cinq ans, à partir à
# la retraite à taux plein. » L'inaptitude que la saisie déclare tient lieu de
# la constatation du médecin-chef.
#
# Article 4 : « Dans le cas d'une invalidité n° 2 ou n° 3, une pension de
# retraite à jouissance immédiate s'ajoute à la pension d'invalidité sans que
# l'intéressé ait à justifier d'un minimum d'années de service. » La pension
# d'invalidité que la saisie déclare, commencée à la chambre, tient lieu de
# celle que le médecin-conseil du régime maladie de la chambre reconnaît.

def _inapte(s, plafonds, naissance, chambre, age, prive=None, inapte=True):
    lignes = _annees(STATUT, *chambre, plafonds)
    if prive is not None:
        lignes = _annees(PRIVE, *prive, plafonds) + lignes
    invalidite = {"pension": None, "inaptitude": inapte, "radiation": None}
    return _carriere_de(s, naissance, lignes, age, invalidite=invalidite)


def test_l_inapte_part_a_cinquante_cinq_ans_au_taux_plein(s, plafonds):
    """Né en janvier 1944, à la chambre de 1977 à 1998 (22 ans ; le titre A de
    sa génération en demande 20), inapte : parti à cinquante-cinq ans, effet au
    1er février 1999, sans abattement ; 21 annuités à 2 %, une à 1,8 %."""
    carriere = _inapte(s, plafonds, 1944, (1977, 1998), 55.0)
    assert _ouverture_de(s, carriere) == 55.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (21 * 0.02 + 1 * 0.018), rel=1e-4)


def test_l_agent_qui_n_est_pas_inapte_attend_soixante_ans(s, plafonds):
    carriere = _inapte(s, plafonds, 1944, (1977, 1998), 55.0, inapte=False)
    assert _ouverture_de(s, carriere) == 60.0


def test_l_inapte_sans_la_duree_du_titre_a_attend(s, plafonds):
    """Né en janvier 1944, quatorze ans à la chambre (1985 à 1998) : il ne
    « satisfait [pas] aux conditions du titre A »."""
    carriere = _inapte(s, plafonds, 1944, (1985, 1998), 55.0)
    assert _ouverture_de(s, carriere) >= 60.0


def test_l_inapte_part_a_cinquante_cinq_ans_des_janvier_1998(s, plafonds):
    """Le règlement vaut depuis le 1er janvier 1998 ; seul l'âge des départs
    anticipés attend le 1er juillet : né en janvier 1943, à la chambre de 1976
    à 1997, inapte, effet au 1er février 1998."""
    carriere = _inapte(s, plafonds, 1943, (1976, 1997), 55.0)
    assert _ouverture_de(s, carriere) == 55.0


def test_l_ancien_agent_inapte_attend_soixante_ans(s, plafonds):
    """Né en janvier 1944, à la chambre de 1970 à 1991 puis salarié du privé
    jusqu'en 1998 : il n'occupe plus d'emploi à la chambre, sa pension est
    « différée » jusqu'à soixante ans (article 2)."""
    lignes = _annees(STATUT, 1970, 1991, plafonds) + _annees(PRIVE, 1992, 1998, plafonds)
    invalidite = {"pension": None, "inaptitude": True, "radiation": None}
    carriere = _carriere_de(s, 1944, lignes, 55.0, invalidite=invalidite)
    assert _ouverture_de(s, carriere) >= 60.0


def _invalide(s, plafonds, naissance, chambre, age, invalide_a, categorie, prive_apres=None):
    lignes = _annees(STATUT, *chambre, plafonds)
    if prive_apres is not None:
        lignes = lignes + _annees(PRIVE, *prive_apres, plafonds)
    invalidite = {"pension": invalide_a, "inaptitude": False, "radiation": None}
    if categorie is not None:
        invalidite["categorie"] = categorie
    return _carriere_de(s, naissance, lignes, age, invalidite=invalidite)


def test_l_invalide_de_deuxieme_categorie_a_une_pension_immediate(s, plafonds):
    """Né en janvier 1950, à la chambre de 1985 à 1999 (15 ans, le titre A de
    sa génération en demande 20), invalide de deuxième catégorie depuis
    janvier 2000 : pension de retraite à jouissance immédiate, effet au
    1er février 2000, sans abattement ; 13 annuités à 2 %, deux à 1,8 %."""
    carriere = _invalide(s, plafonds, 1950, (1985, 1999), 50.0, 50.0, 2)
    assert _ouverture_de(s, carriere) == pytest.approx(50.0 - 1 / 12)
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (13 * 0.02 + 2 * 0.018), rel=1e-4)


def test_l_invalide_n_a_pas_a_justifier_d_un_minimum_d_annees(s, plafonds):
    """Né en janvier 1950, cinq ans à la chambre (1995 à 1999), invalide de
    troisième catégorie depuis janvier 2000 : 3 annuités à 2 %, deux à 1,8 %."""
    carriere = _invalide(s, plafonds, 1950, (1995, 1999), 50.0, 50.0, 3)
    assert _ouverture_de(s, carriere) == pytest.approx(50.0 - 1 / 12)
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (3 * 0.02 + 2 * 0.018), rel=1e-4)


def test_l_invalide_de_premiere_categorie_attend(s, plafonds):
    carriere = _invalide(s, plafonds, 1950, (1985, 1999), 50.0, 50.0, 1)
    assert _ouverture_de(s, carriere) >= 60.0


def test_l_invalidite_survenue_hors_de_la_chambre_n_ouvre_rien(s, plafonds):
    """À la chambre de 1980 à 1994, salarié du privé de 1995 à 1999, invalide
    de deuxième catégorie en 2000 : le régime maladie de la chambre ne le
    connaît plus."""
    carriere = _invalide(s, plafonds, 1950, (1980, 1994), 50.0, 50.0, 2, prive_apres=(1995, 1999))
    assert _ouverture_de(s, carriere) >= 60.0


def test_l_invalide_dont_la_categorie_n_est_pas_dite_attend(s, plafonds):
    """Seules les catégories 2 et 3 ouvrent la pension immédiate : une
    invalidité dont la saisie ne dit pas la catégorie n'ouvre rien."""
    carriere = _invalide(s, plafonds, 1950, (1985, 1999), 50.0, 50.0, None)
    assert _ouverture_de(s, carriere) >= 60.0


def test_l_invalidite_survenue_l_annee_d_apres_la_chambre_n_ouvre_rien(s, plafonds):
    """À la chambre jusqu'en 1999, salarié du privé en 2000, invalide en
    décembre 2000 : l'invalidité survient hors de la chambre."""
    carriere = _invalide(s, plafonds, 1950, (1980, 1999), 51.0, 50.0 + 11 / 12, 2,
                         prive_apres=(2000, 2000))
    assert _ouverture_de(s, carriere) >= 60.0


def test_l_inapte_a_cinquante_sept_ans_n_a_pas_l_abattement(s, plafonds):
    """Né en janvier 1942, salarié de 1960 à 1974, à la chambre de 1975 à 1998,
    inapte : parti à cinquante-sept ans, effet au 1er février 1999, « à taux
    plein », sans les 10 % de la voie avec abattement ; 23 annuités à 2 %, une
    à 1,8 %."""
    carriere = _inapte(s, plafonds, 1942, (1975, 1998), 57.0, prive=(1960, 1974))
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * (23 * 0.02 + 1 * 0.018), rel=1e-4)


# -- la bonification d'âge (titre A, article 6) ----------------------------------
#
# « Les agents féminins bénéficient d'une bonification d'âge et de service d'une
# année par enfant », deux par enfant élevé neuf ans. Lecture retenue, déclarée :
# l'âge de soixante ans du titre A en est réduit d'autant, sans le cinquième, qui
# ne borne que « la durée des services », pour qui quitte la chambre en partant,
# l'affiliée partie avant n'ayant qu'une pension « différée jusqu'à ce qu'[elle]
# atteigne l'âge de soixante ans » (article 2).

def test_la_bonification_d_age_avance_le_titre_a(s, plafonds):
    """Née en janvier 1945, à la chambre de 1975 à 2000 (26 ans, le titre A),
    deux enfants nés en 1970 et 1972, élevés neuf ans : quatre années de
    bonification ; partie à cinquante-six ans, effet au 1er février 2001, sans
    abattement : 23 annuités d'avant 1998 et 4 de bonification à 2 %, 3 à
    1,8 %."""
    carriere = _carriere_de(s, 1945, _annees(STATUT, 1975, 2000, plafonds), 56.0,
                            sexe="F", nombre_enfants=2, naissances_enfants=("1970", "1972"))
    assert _ouverture_de(s, carriere) == 56.0
    pension = _pension_de(s, carriere)
    assert pension.montant == pytest.approx(
        _salaire_de_reference(pension) * ((23 + 4) * 0.02 + 3 * 0.018), rel=1e-4)


def test_la_bonification_d_age_ne_vaut_pas_a_l_ancienne_affiliee(s, plafonds):
    """La même, partie de la chambre fin 1996 : pension différée à soixante
    ans (article 2)."""
    carriere = _carriere_de(s, 1945, _annees(STATUT, 1975, 1996, plafonds), 56.0,
                            sexe="F", nombre_enfants=2, naissances_enfants=("1970", "1972"))
    assert _ouverture_de(s, carriere) >= 60.0


def test_partie_avant_l_age_avance_elle_attend_soixante_ans(s, plafonds):
    """La même, à la chambre jusqu'en 1999, partie à cinquante-cinq ans (effet
    au 1er février 2000), avant les cinquante-six que sa bonification ouvre :
    soixante ans."""
    carriere = _carriere_de(s, 1945, _annees(STATUT, 1975, 1999, plafonds), 55.0,
                            sexe="F", nombre_enfants=2, naissances_enfants=("1970", "1972"))
    assert _ouverture_de(s, carriere) == 60.0


def test_la_mere_de_trois_enfants_sans_la_duree_effective_n_avance_pas(s, plafonds):
    """Née en janvier 1949, à la chambre de 1987 à 2002 (16 ans ; la durée des
    mères de 2003 en demande 19), trois enfants nés en 1970, 1972 et 1974 :
    quatre années de bonification lui font le titre A (le cinquième de vingt),
    mais « les mères de trois enfants et plus doivent toujours justifier de la
    durée de service effectif […] pour bénéficier d'une pension immédiate »
    (article 6) ; partie à cinquante-quatre ans, elle attend soixante ans."""
    carriere = _carriere_de(s, 1949, _annees(STATUT, 1987, 2002, plafonds), 54.0,
                            sexe="F", nombre_enfants=3,
                            naissances_enfants=("1970", "1972", "1974"))
    assert _ouverture_de(s, carriere) == 60.0


# -- la part de la chambre depuis 2006 (dispositif, article 9) --------------------
#
# Loi n° 2005-882, article 70, IV : la chambre « pourvoit […] aux couvertures
# complémentaires nécessaires » ; Conseil d'État, 3 octobre 2008, n° 289896 :
# « une obligation de compensation intégrale des droits antérieurement
# détenus ». Le dispositif d'accompagnement de la chambre (rédaction du
# 30 janvier 2017, copie non officielle), article 9 : « La CCIP garantit à
# chaque agent en activité le 01/01/2006 le montant de la retraite acquis au
# titre du RSAV pour la carrière qu'il a effectuée à la CCIP jusqu'au
# 31/12/2005 » ; A, le « maintien de droits de référence » est « la
# différence entre » la prestation du RSAV — « L'ancienneté de cotisation
# retenue est celle acquise au 31/12/2005 », « Le salaire moyen des 5
# meilleures années est celui connu au 31/12/2005 » — et « les prestations
# reconstituées par les régimes de droit commun CNAV, AGIRC et ARRCO »,
# « celles que les agents ayant liquidé leur pension de retraite à taux plein
# auraient dû percevoir […], sans tenir compte des majorations et abattements
# décidés par ces régimes » ; C, « si l'agent d'au moins 60 ans ne bénéficie
# pas du taux plein au régime général au moment de son départ à la retraite,
# la prestation complémentaire lui est versée sans abattement dès qu'il cesse
# son activité ».

def _nombre(motif, detail) -> float:
    trouve = re.search(motif, detail)
    assert trouve, detail
    return float(trouve.group(1).replace(",", ""))


def _au_31_decembre_2005(s) -> float:
    """« La valeur du point de retraite est celle du point CCIP connu au
    31/12/2005 » : le salaire de référence d'une liquidation au 1er janvier
    2006, ramené aux euros de 2005 par la revalorisation des salaires de ce
    jour-là."""
    return 1.0 / s.macro.coefficient_revalorisation_salaires(2005, 2006)


def _reconstituees_a_taux_plein(s, pensions) -> float:
    """Le régime général au taux plein de 50 %, l'Arrco sans son coefficient
    d'anticipation : les prestations reconstituées « sans tenir compte des
    majorations et abattements », « sur la base de la valeur et du nombre de
    points acquis au 31 décembre 2005 » — le régime général aux salaires de
    2005, les points à leur valeur du 1er janvier 2006, encore celle de 2005."""
    general = pensions["regime_general"]
    taux = _nombre(r"taux ([\d.]+)%", general.detail) / 100
    arrco = pensions["arrco"]
    coefficient = (_nombre(r"coefficient d'anticipation ([\d.]+)", arrco.detail)
                   if "anticipation" in arrco.detail else 1.0)
    return (general.montant * 0.50 / taux * _au_31_decembre_2005(s)
            + arrco.montant / coefficient)


def _meilleures(s, salaires: dict[int, float], nombre: int, plafonds=None) -> float:
    """La moyenne des `nombre` meilleurs salaires, revalorisés aux salaires de
    2005, bornés au plafond quand on le donne : posée à la main."""
    valeurs = sorted((min(v, plafonds[a]) if plafonds else v)
                     * s.macro.coefficient_revalorisation_salaires(a, 2005)
                     for a, v in salaires.items())
    return sum(valeurs[-nombre:]) / nombre


def _a_taux_plein(s, pensions) -> float:
    """Le régime général et l'Arrco que l'agent aurait au taux plein : le
    régime général au taux de 50 %, l'Arrco sans son coefficient
    d'anticipation, aux valeurs de son départ."""
    general = pensions["regime_general"]
    taux = _nombre(r"taux ([\d.]+)%", general.detail) / 100
    arrco = pensions["arrco"]
    coefficient = (_nombre(r"coefficient d'anticipation ([\d.]+)", arrco.detail)
                   if "anticipation" in arrco.detail else 1.0)
    return general.montant * 0.50 / taux + arrco.montant / coefficient


def test_l_agent_de_2006_sans_le_taux_plein_recoit_la_prestation_complementaire(s, plafonds):
    """Né en janvier 1946, à la chambre de 1971 à 2005, parti à soixante ans
    (effet au 1er février 2006) avec 140 trimestres des 156 de sa génération :
    le régime général décoté et l'Arrco anticipé, comme le modèle les servait
    seuls (8 411,54 € par an), et la prestation complémentaire, sans
    abattement : la pension du RSAV au 31 décembre 2005, 27 annuités d'avant
    1998 à 2 % et 8 depuis à 1,8 %, soit 68,4 % du salaire de référence, moins
    les prestations reconstituées à taux plein. Pas la prestation transitoire :
    l'article 11, E, demande 146 trimestres en 2006 (son A, les conditions du
    RSAV réunies au 31 décembre 2005, n'est pas porté)."""
    pensions = _pensions(s, 1946, _annees(STATUT, 1971, 2005, plafonds))
    assert round(pensions["regime_general"].montant + pensions["arrco"].montant, 2) == 8411.54
    chambre = pensions[REGIME]
    attendu = (_salaire_de_reference(chambre) * _au_31_decembre_2005(s) * (27 * 0.02 + 8 * 0.018)
               - _reconstituees_a_taux_plein(s, pensions))
    assert chambre.montant == pytest.approx(attendu, rel=1e-6)
    assert "prestation transitoire" not in chambre.detail


# -- la prestation transitoire (dispositif, articles 10 et 11, E) ------------------
#
# Article 10 : la « prestation transitoire » est « la pension calculée selon
# les règles du RSAV et versée au retraité de la CCIP qui ne bénéficie pas du
# taux plein au régime général […] jusqu'à la date à laquelle le bénéficiaire
# peut liquider sa retraite à taux plein » ; alors, la prestation de maintien
# de droits est recalculée « de sorte que le total des pensions versées par la
# CNAV, l'ARRCO et l'AGIRC au titre de la carrière CCIP, augmenté de la
# prestation de maintien de droits, soit égal à la prestation transitoire ».
# Article 11, E, 1 : de 2006 à 2015, à soixante ans, avec vingt ans de chambre
# et 146 trimestres tous régimes en 2006, deux de plus chaque année, 164 en
# 2015 ; « 2016 : Conditions CNAV ».

def _a_taux_plein(s, pensions) -> float:
    """Le régime général et l'Arrco que l'agent aurait au taux plein : le
    régime général au taux de 50 %, l'Arrco sans son coefficient
    d'anticipation, aux valeurs de son départ."""
    general = pensions["regime_general"]
    taux = _nombre(r"taux ([\d.]+)%", general.detail) / 100
    arrco = pensions["arrco"]
    coefficient = (_nombre(r"coefficient d'anticipation ([\d.]+)", arrco.detail)
                   if "anticipation" in arrco.detail else 1.0)
    return general.montant * 0.50 / taux + arrco.montant / coefficient


def test_l_agent_aux_conditions_de_l_article_11_recoit_la_prestation_transitoire(s, plafonds):
    """Né en janvier 1946, à la chambre de 1969 à 2005, parti à soixante ans en
    2006 : 37 ans de chambre et 148 trimestres, au-delà des 146 de l'article
    11, E, en deçà des 156 du taux plein. À la prestation complémentaire, 29
    annuités d'avant 1998 à 2 % et 8 depuis à 1,8 %, 72,4 %, moins les
    reconstituées, s'ajoute ce que la décote et le coefficient lui retirent :
    le régime général et l'Arrco au taux plein, moins ceux qu'il a."""
    pensions = _pensions(s, 1946, _annees(STATUT, 1969, 2005, plafonds))
    servis = pensions["regime_general"].montant + pensions["arrco"].montant
    assert servis < _a_taux_plein(s, pensions)
    chambre = pensions[REGIME]
    maintien = (_salaire_de_reference(chambre) * _au_31_decembre_2005(s) * (29 * 0.02 + 8 * 0.018)
                - _reconstituees_a_taux_plein(s, pensions))
    assert chambre.montant == pytest.approx(maintien + _a_taux_plein(s, pensions) - servis,
                                            rel=1e-6)
    assert "prestation transitoire" in chambre.detail


def test_la_prestation_transitoire_rend_la_pension_du_regime_special(s, plafonds):
    """Le même agent touche donc, en tout, la pension du RSAV au 31 décembre
    2005, 72,4 % de son salaire de référence de 2005 : à 1,5 % près, la
    revalorisation du régime général de 2005 à son départ, que la chambre
    déduirait au recalcul."""
    pensions = _pensions(s, 1946, _annees(STATUT, 1969, 2005, plafonds))
    total = sum(p.montant for p in pensions.values())
    rsav = _salaire_de_reference(pensions[REGIME]) * _au_31_decembre_2005(s) * 0.724
    assert total == pytest.approx(rsav, rel=1.5e-2)
    assert total >= rsav


def test_l_agent_de_moins_de_vingt_ans_de_chambre_n_a_pas_la_prestation_transitoire(s, plafonds):
    """Salarié de 1968 à 1986, à la chambre de 1987 à 2005, dix-neuf ans, parti
    à soixante ans en 2006 avec 152 trimestres, décoté : il a les trimestres
    de l'article 11, E, pas ses vingt ans de chambre."""
    lignes = _annees(PRIVE, 1968, 1986, plafonds) + _annees(STATUT, 1987, 2005, plafonds)
    pensions = _pensions(s, 1946, lignes)
    assert "50.000%" not in pensions["regime_general"].detail
    assert "prestation transitoire" not in pensions[REGIME].detail


def test_depuis_2016_les_conditions_sont_celles_du_regime_general(s, plafonds):
    """« 2016 : Conditions CNAV » : né en janvier 1956, à la chambre de 1981 à
    2017, parti à soixante-deux ans en 2018 sans le taux plein (148 trimestres),
    n'a que la prestation complémentaire (l'article 11, E, 2, aux agents du
    titre A, n'est pas porté)."""
    pensions = _pensions(s, 1956, _annees(STATUT, 1981, 2017, plafonds), 62.0)
    assert "50.000%" not in pensions["regime_general"].detail
    assert "prestation transitoire" not in pensions[REGIME].detail


def test_le_salaire_du_maintien_est_celui_connu_au_31_decembre_2005(s, plafonds):
    """« Le salaire moyen des 5 meilleures années est celui connu au
    31/12/2005 » : posé à la main sur les salaires du même agent (80 % du
    plafond de 1971 à 2005), la moyenne des cinq meilleures, revalorisées aux
    salaires de 2005 ; le salaire de référence que la prestation cite, ramené
    à 2005, la rejoint (à 0,3 % près : le modèle revalorise au mois)."""
    lignes = _annees(STATUT, 1971, 2005, plafonds)
    chambre = _pensions(s, 1946, lignes)[REGIME]
    salaires = {a: v for a, _, v in lignes}
    assert _salaire_de_reference(chambre) * _au_31_decembre_2005(s) == pytest.approx(
        _meilleures(s, salaires, 5), rel=3e-3)
    assert "aux salaires de 2005" in chambre.detail


def test_la_cascade_des_enfants_ne_compte_pas_la_prestation_deux_fois(s, plafonds):
    """Avec deux enfants, la majoration de durée se mesure comme ailleurs : le
    total contributif reste la somme des pensions, prestation comprise, moins
    la majoration, et c'est celui de la même agente sans enfant — la
    prestation transitoire, qui comble la décote, n'y entre pas deux fois."""
    carriere = _carriere_de(s, 1946, _annees(STATUT, 1971, 2005, plafonds), 60.0,
                            sexe="F", nombre_enfants=2, naissances_enfants=("1972", "1975"))
    resultat = s.scenario_actuel.calculer(carriere)
    prestation = {p.regime: p.montant for p in resultat.pensions_par_regime}[REGIME]
    mda = sum(a.montant for a in resultat.avantages_appliques
              if a.code == "majoration_duree_assurance")
    assert mda > 0
    assert resultat.total_contributif == pytest.approx(
        sum(p.montant for p in resultat.pensions_par_regime) - mda, rel=1e-9)
    assert prestation > 0
    # La même agente sans enfant : la majoration de durée est le seul écart, et
    # la cascade le mesure tout entier ; le total contributif est le sien.
    sans_enfant = _carriere_de(s, 1946, _annees(STATUT, 1971, 2005, plafonds), 60.0, sexe="F")
    assert resultat.total_contributif == pytest.approx(
        s.scenario_actuel.calculer(sans_enfant).total_contributif, rel=1e-9)


@pytest.mark.parametrize("naissance, depart, enfants, taux", [
    (1960, 63.0, ("1985-03-10", "1987-04-10", "1989-05-10"), 0.075),
    # Le troisième n'a que sept mois à la fin du régime, et dix-sept ans au départ.
    (1960, 63.0, ("1990-03-10", "1995-04-10", "2005-05-10"), 0.075),
    # Le quatrième a seize ans au départ, mais il est né depuis 2006.
    (1960, 63.0, ("1990-03-10", "1995-04-10", "2005-05-10", "2006-06-10"), 0.075),
    # Le troisième n'a que treize ans au départ.
    (1957, 62.0, ("1990-03-10", "1995-04-10", "2005-05-10"), 0.0),
])
def test_le_maintien_de_droits_compte_les_enfants_eleves_au_depart(
        s, plafonds, naissance, depart, enfants, taux):
    """Dispositif, article 9, A : « Les bonifications et majorations sont celles
    auxquelles peut prétendre l'agent actif à sa date projetée de départ à la retraite à
    taux plein sur la base de ses seuls enfants nés avant le 1er janvier 2006 ». Le père
    de trois enfants élevés jusqu'à seize ans a 7,5 % de la pension du régime au 31
    décembre 2005 (10 % × 0,75, titre A, article 6) de plus que l'agent sans enfant."""
    lignes = _annees(STATUT, 1985, naissance + int(depart) - 1, plafonds)

    def chambre(**enfants):
        resultat = s.scenario_actuel.calculer(
            _carriere_de(s, naissance, lignes, depart, sexe="H", **enfants))
        return {p.regime: p for p in resultat.pensions_par_regime}[REGIME]

    seul = chambre()
    au_regime = _nombre(r"aux salaires de 2005, ([\d,.]+) €, moins", seul.detail)
    pere = chambre(nombre_enfants=len(enfants), naissances_enfants=enfants)
    assert pere.montant - seul.montant == pytest.approx(taux * au_regime, abs=0.02)


def test_l_ancien_agent_parti_avant_2006_n_a_pas_la_prestation(s, plafonds):
    """L'article 9 vise « chaque agent en activité le 01/01/2006 » : cinq ans à
    la chambre de 1985 à 1989, puis salarié jusqu'en 2005, rien de la chambre."""
    lignes = (_annees(PRIVE, 1966, 1984, plafonds) + _annees(STATUT, 1985, 1989, plafonds)
              + _annees(PRIVE, 1990, 2005, plafonds))
    assert REGIME not in _pensions(s, 1946, lignes)


def test_l_agent_qui_quitte_la_chambre_en_2006_n_a_pas_la_prestation(s, plafonds):
    """Le même agent, à la chambre jusqu'en 2005, salarié du privé en 2006 et
    2007, parti à soixante-deux ans : le recalcul de l'agent qui « quitte la
    CCIP avant sa date de départ » n'est pas porté, et rien n'est servi."""
    lignes = _annees(STATUT, 1971, 2005, plafonds) + _annees(PRIVE, 2006, 2007, plafonds)
    assert REGIME not in _pensions(s, 1946, lignes, 62.0)


def test_l_agent_de_2006_au_taux_plein_recoit_la_difference(s, plafonds):
    """Né en janvier 1946, à la chambre de 1966 à 2005, quarante ans et 160
    trimestres, parti à soixante ans au taux plein : 32 annuités d'avant 1998
    à 2 % et 8 à 1,8 %, 78,4 %, moins le régime général et l'Arrco servis."""
    pensions = _pensions(s, 1946, _annees(STATUT, 1966, 2005, plafonds))
    assert "50.000%" in pensions["regime_general"].detail
    chambre = pensions[REGIME]
    attendu = (_salaire_de_reference(chambre) * _au_31_decembre_2005(s) * (32 * 0.02 + 8 * 0.018)
               - _reconstituees_a_taux_plein(s, pensions))
    assert chambre.montant == pytest.approx(attendu, rel=1e-6)


def test_le_salarie_sans_annee_a_la_chambre_n_a_pas_de_prestation(s, plafonds):
    assert REGIME not in _pensions(s, 1946, _annees(PRIVE, 1971, 2005, plafonds))


def test_les_annees_d_apres_2005_n_entrent_pas_au_maintien_de_droits(s, plafonds):
    """« L'ancienneté de cotisation retenue est celle acquise au 31/12/2005 » :
    le même agent, resté à la chambre jusqu'en 2007 et parti à soixante-deux
    ans, garde 35 annuités au calcul de la chambre."""
    pensions = _pensions(s, 1946, _annees(STATUT, 1971, 2007, plafonds), 62.0)
    chambre = pensions[REGIME]
    assert "136.8/160" in chambre.detail
