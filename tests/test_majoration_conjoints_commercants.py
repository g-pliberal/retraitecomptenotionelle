"""La majoration de la pension du commerçant dont le conjoint a soixante-cinq
ans (régime des conjoints de l'Organic, 1973-2003 ; fiche
``organic_conjoints_prestations``).

Règlement approuvé par l'arrêté du 12 janvier 1976 (JO du 28 janvier 1976,
p. 714), annexe, article 2 : « Le conjoint coexistant ouvre droit à une
majoration de 50 p. 100 des droits acquis par l'assuré […] au titre des
périodes d'assurance ou périodes assimilées postérieures au 31 décembre 1972,
sous déduction, le cas échéant, de la majoration attribuée en application de
l'article L. 339 » ; article 4 : les conditions des articles 21 et 22 du
décret n° 66-248 : le conjoint de soixante-cinq ans, soixante s'il est inapte
(21, I et II), le mariage de deux ans au moins avant la date d'effet (21, V),
les avantages de sécurité sociale du conjoint déduits (21, IV), sauf quinze
années de cotisations effectives (22, I).

Règlement approuvé par l'arrêté du 29 décembre 1998, annexe, article 2 :
« une majoration de 25 % des droits acquis par l'assuré » jusqu'à soixante
trimestres, qui « augmente de 0,25 % par trimestre de cotisation
supplémentaire jusqu'à 160 trimestres […]. Le taux maximum de cette
majoration est alors de 50 %. »

Loi n° 2003-775, article 83 : le régime ferme au 1er janvier 2004.
"""

from __future__ import annotations

import functools

import pytest

from facade import Simulateur
from outils_pont import Saisies

#: Un commerçant né en 1930, installé en 1955, parti à soixante-cinq ans en
#: avril 1995, marié en 1955 ; son conjoint, né en 1929, a soixante-cinq ans.
PARTI_EN_1995 = {"naissance": "1930-03-15", "debut": "1955-01", "liquidation": "1995-04",
                 "statut": "commercant"}
CONJOINT_DE_65_ANS = {"conjoint": "1929-06", "mariage": "1955-06", "ressources_conjoint": "0"}


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    return Saisies()


@functools.cache
def _simulateur(parametres) -> Simulateur:
    return Simulateur(parametres)


def _simuler(saisies, **requete):
    parametres, carriere = saisies.lire(requete)
    return _simulateur(parametres).simuler(carriere)


def _organic(comparaison):
    return next(p for p in comparaison.actuel.pensions_par_regime if p.regime == "organic")


def _majoration(comparaison):
    """La majoration que la pension alignée porte ; None sans elle. Payée par
    la cotisation additionnelle, elle n'est pas un avantage gratuit."""
    servie = sum(p.majoration_des_conjoints for p in comparaison.actuel.pensions_par_regime)
    return None if not servie else type("Majoration", (), {"montant": servie})


def test_le_conjoint_de_soixante_cinq_ans_majore_de_moitie_la_pension_alignee(saisies):
    sans = _simuler(saisies, **PARTI_EN_1995)
    avec = _simuler(saisies, **PARTI_EN_1995, **CONJOINT_DE_65_ANS)
    assert _majoration(sans) is None
    base = _organic(sans).montant
    assert _majoration(avec).montant == pytest.approx(0.50 * base)
    assert _organic(avec).montant == pytest.approx(1.50 * base)
    assert "conjoint" in _organic(avec).detail
    # Les points d'avant 1973 n'en sont pas l'assiette.
    avant = [p for p in avec.actuel.pensions_par_regime if p.regime == "organic_avant_1973"]
    assert avant and avant[0].montant == pytest.approx(
        next(p for p in sans.actuel.pensions_par_regime
             if p.regime == "organic_avant_1973").montant)


def test_le_conjoint_de_moins_de_soixante_cinq_ans_n_ouvre_rien_au_depart(saisies):
    avec = _simuler(saisies, **PARTI_EN_1995, **{**CONJOINT_DE_65_ANS, "conjoint": "1932-06"})
    assert _majoration(avec) is None


def test_le_conjoint_inapte_l_ouvre_a_soixante_ans(saisies):
    sans = _simuler(saisies, **PARTI_EN_1995)
    avec = _simuler(saisies, **PARTI_EN_1995, **{**CONJOINT_DE_65_ANS, "conjoint": "1934-06",
                                                 "conjoint_invalidite": "1990-01"})
    assert _majoration(avec).montant == pytest.approx(0.50 * _organic(sans).montant)


def test_la_majoration_pour_conjoint_a_charge_du_regime_general_s_en_deduit(saisies):
    """Salarié jusqu'en 1980, commerçant ensuite, conjoint sans ressources : la
    majoration pour conjoint à charge que sert le régime général se retranche
    (règlement de 1976, article 2 : « sous déduction […] de la majoration
    attribuée en application de l'article L. 339 »)."""
    requete = {**PARTI_EN_1995, "statut": "salarie_prive_non_cadre", "metier2_debut": "1980-01",
               "metier2_statut": "commercant", "metier2_salaire": "1"}
    sans = _simuler(saisies, **requete)
    avec = _simuler(saisies, **requete, **CONJOINT_DE_65_ANS)
    a_charge = next(a for a in avec.actuel.avantages_appliques
                    if a.code == "majoration_conjoint_a_charge").montant
    assert a_charge > 0
    assert _majoration(avec).montant == pytest.approx(0.50 * _organic(sans).montant - a_charge)


def test_le_mariage_de_moins_de_deux_ans_n_ouvre_rien(saisies):
    avec = _simuler(saisies, **PARTI_EN_1995, **{**CONJOINT_DE_65_ANS, "mariage": "1994-01"})
    assert _majoration(avec) is None


def test_sous_quinze_ans_de_cotisations_les_avantages_du_conjoint_s_en_retranchent(saisies):
    """Salarié, puis installé en 1985 : dix ans de cotisations, ni quinze, ni le
    cumul libre ; les 1 000 € de pension propre du conjoint se retranchent
    (21, IV)."""
    court = {**PARTI_EN_1995, "statut": "salarie_prive_non_cadre", "metier2_debut": "1985-04",
             "metier2_statut": "commercant", "metier2_salaire": "1"}
    sans = _simuler(saisies, **court)
    avec = _simuler(saisies, **court, **{**CONJOINT_DE_65_ANS, "ressources_conjoint": "1000"})
    assert _majoration(avec).montant == pytest.approx(0.50 * _organic(sans).montant - 1000)


def test_quinze_ans_de_cotisations_et_le_cumul_est_libre(saisies):
    sans = _simuler(saisies, **PARTI_EN_1995)
    avec = _simuler(saisies, **PARTI_EN_1995, **{**CONJOINT_DE_65_ANS,
                                                 "ressources_conjoint": "1000"})
    assert _majoration(avec).montant == pytest.approx(0.50 * _organic(sans).montant)


def test_de_1999_a_2003_le_bareme_par_la_duree(saisies):
    """Salarié, puis installé en janvier 1978, parti en avril 2001 : 25 %
    jusqu'à soixante trimestres, 0,25 % de plus par trimestre au-delà."""
    requete = {"naissance": "1936-03-15", "debut": "1956-01", "liquidation": "2001-04",
               "metier2_debut": "1978-01", "metier2_statut": "commercant",
               "metier2_salaire": "1"}
    sans = _simuler(saisies, **requete)
    # Le conjoint a sa pension : aucune majoration pour conjoint à charge à
    # déduire, et les quatre-vingt-treize trimestres rendent le cumul libre.
    avec = _simuler(saisies, **requete, conjoint="1935-06", mariage="1960-06",
                    ressources_conjoint="20000")
    # De janvier 1978 à mars 2001 : vingt-trois ans et un trimestre.
    trimestres = 23 * 4 + 1
    taux = 0.25 + 0.0025 * (trimestres - 60)
    assert _majoration(avec).montant == pytest.approx(taux * _organic(sans).montant)


def test_la_reversion_de_base_se_compte_sans_la_majoration(saisies):
    """La réversion du régime de base, 54 % en 2000, se prend sur la pension de
    l'assuré, sans la majoration (règlement de 1976, article 3 : le régime des
    conjoints la complète, « sous déduction » de celle du régime de base)."""
    deces = {**PARTI_EN_1995, "deces": "2000-05"}
    majoree = _simuler(saisies, **deces, **CONJOINT_DE_65_ANS)
    sans = _simuler(saisies, **deces, **{**CONJOINT_DE_65_ANS, "conjoint": "1932-06"})
    assert _majoration(majoree) is not None and _majoration(sans) is None

    def organic(comparaison):
        return next(l for l in comparaison.reversion.regimes if l.regime == "organic").montant

    assert organic(majoree) == pytest.approx(organic(sans))


def test_le_regime_ferme_en_2004(saisies):
    requete = {"naissance": "1942-03-15", "debut": "1967-01", "liquidation": "2007-04",
               "statut": "commercant"}
    avec = _simuler(saisies, **requete, conjoint="1941-06", mariage="1965-06",
                    ressources_conjoint="0")
    assert _majoration(avec) is None
