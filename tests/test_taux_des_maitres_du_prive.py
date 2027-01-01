"""Les taux de retraite complémentaire propres aux maîtres du privé sous contrat.

**De 1981 à 2007**, le décret n° 80-6 partage entre l'État et le maître des taux
CONTRACTUELS, auxquels « doit s'ajouter la majoration résultant [...] du taux d'appel »
(article 2, LEGIARTI000006455611). À l'Arrco, 3,66 % et 2,44 % en 1981 ; 4,08 et 2,72 %
en 1993, 4,44 et 2,96 % en 1994, 4,8 et 3,2 % en 1995 (LEGIARTI000006455612). À l'Agirc,
10 % et 6 % pour l'agrégé, le certifié et, depuis 1993, le professeur des écoles
(article 3, LEGIARTI000006455616 à LEGIARTI000006455619).

**Depuis 2007**, le décret renvoie aux accords, et le taux de 8 % demeure sous le plafond :
« les maîtres bénéficient depuis 1991 d'un taux de cotisation dérogatoire de 10 % au lieu
de 7,5 % sur la tranche A » (réponse à la question écrite n° 69741, Assemblée nationale,
XIIIe législature), « 4 % au lieu de 3 % » pour le maître et « 6 % au lieu de 4,5 % » pour
l'État (question n° 56287). En 2026, la paie du maître recruté avant 2017 porte « COT SAL
RUAA TRANCHE 1 [...] 4,06 % » (SNEP-UNSA) : 40 % de 8 % appelés à 127 %.
"""

from __future__ import annotations

from collections import Counter

import pytest

from facade import Carriere, Simulateur, releve
from retraite_notionnelle import pont
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, LigneRelevee

MAITRE = "maitre_enseignement_prive"
INSTITUTEUR = "maitre_enseignement_prive_instituteur"
CADRE = "salarie_prive_cadre"
NON_CADRE = "salarie_prive_non_cadre"
AGRICOLE = "salarie_agricole"  # à l'Arrco, au taux obligatoire de l'accord


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def carrieres(s):
    """Un statut et un salaire en plafonds, de 1979 à 2025, partis en 2026."""
    gardees = {}

    def une(statut: str, plafonds: float):
        if (statut, plafonds) not in gardees:
            lignes = [AnneeCarriere(
                annee=annee, affiliation=statut, trimestres_valides=4,
                revenu=plafonds * s.macro.plafond_securite_sociale.brut(annee).valeur,
                type_periode="emploi", cotisations_versees=True)
                for annee in range(1979, 2026)]
            carriere = Carriere(annee_naissance=1957, sexe="F", lignes=lignes,
                                age_liquidation=69)
            points = Counter()
            for code, annee, acquis, *_ in releve.construire(
                    s.scenario_actuel, carriere).droits.points:
                points[code, annee] += acquis
            gardees[statut, plafonds] = (carriere, points)
        return gardees[statut, plafonds]
    return une


def _rapport(carrieres, statut, temoin, annee, plafonds, code) -> float:
    return (carrieres(statut, plafonds)[1][code, annee]
            / carrieres(temoin, plafonds)[1][code, annee])


# Le taux du décret sur le minimum de l'Arrco, que le salarié agricole cotise : 4 %
# jusqu'en 1995, 4,5, 5 et 5,5 % de 1996 à 1998, 6 % de 1999 à 2013, 6,1 % en 2014 et
# 6,2 % depuis 2015.
SOUS_LE_PLAFOND = [
    (1979, 4.0, 4.0), (1981, 6.1, 4.0), (1992, 6.1, 4.0), (1993, 6.8, 4.0), (1994, 7.4, 4.0),
    (1995, 8.0, 4.0), (1996, 8.0, 4.5), (1998, 8.0, 5.5), (1999, 8.0, 6.0), (2002, 8.0, 6.0),
    (2006, 8.0, 6.0), (2007, 8.0, 6.0), (2010, 8.0, 6.0), (2014, 8.0, 6.1), (2018, 8.0, 6.2),
    (2019, 8.0, 6.2), (2025, 8.0, 6.2)]


@pytest.mark.parametrize("annee, sien, minimum", SOUS_LE_PLAFOND)
@pytest.mark.parametrize("statut", [MAITRE, INSTITUTEUR])
def test_sous_le_plafond_les_points_suivent_le_taux_du_decret(
        carrieres, statut, annee, sien, minimum):
    code = "arrco" if annee < 2019 else "agirc_arrco"
    assert _rapport(carrieres, statut, AGRICOLE, annee, 0.8, code) == pytest.approx(
        sien / minimum, rel=1e-3)


def test_en_1980_six_et_demi_pour_cent_verses(carrieres):
    """L'État « dans la limite de [...] 3,9 p. 100 » et le maître 2,6 % au moins (articles 2
    et 3, LEGIARTI000006455610 et 615), « pour les cotisations acquittées » : le texte ne
    parle pas encore de taux contractuel, l'appel est dedans. Le minimum de l'accord est
    de 4 %, appelés à 110 %."""
    assert _rapport(carrieres, MAITRE, AGRICOLE, 1980, 0.8, "arrco") == pytest.approx(
        6.5 / 4.4, rel=1e-3)


# Ce que le cadre du privé cotise à l'Agirc : le taux moyen des entreprises, qui est le
# taux obligatoire depuis 1999 (regimes/taux_moyens_agirc_arrco.csv).
@pytest.mark.parametrize("annee, sien, moyen", [
    (1980, 8, 13.94), (1981, 16, 13.85), (1993, 16, 14.4), (1994, 16, 14.65),
    (1996, 16, 15.16), (1998, 16, 15.69), (1999, 16, 16), (2010, 16.24, 16.24)])
def test_au_dessus_du_plafond_le_maitre_cotise_seize_pour_cent_a_l_agirc(
        carrieres, annee, sien, moyen):
    """Au taux des professeurs du groupe I, la présomption du statut : le modèle ne
    connaît pas l'échelle."""
    assert _rapport(carrieres, MAITRE, CADRE, annee, 3.0, "agirc") == pytest.approx(
        sien / moyen, rel=1e-3)


@pytest.mark.parametrize("annee", [1989, 1993, 1996])
def test_la_garantie_minimale_de_points_est_celle_du_taux_de_seize_pour_cent(carrieres, annee):
    """« 144 au sein des entreprises ayant opté pour le taux de 16 % », 72 à 8 % (accord du
    8 décembre 1988) : sous le plafond, le maître a la garantie entière, et le cadre du
    privé celle du taux moyen des entreprises."""
    moyen = {1989: 13.9, 1993: 14.4, 1996: 15.16}[annee]
    assert _rapport(carrieres, MAITRE, CADRE, annee, 0.8, "agirc") == pytest.approx(
        16 / moyen, rel=1e-3)


@pytest.mark.parametrize("annee, sien, minimum", [
    (1981, 6.1, 4), (1995, 8, 4), (1999, 8, 6),
    # L'accord porte la tranche 2 à 10 % en 2000 ; le décret n'en fait rien avant le 15
    # septembre 2002, où l'État passe à 7,2 % et le maître à 4,8 % (LEGIARTI000006455613).
    (2001, 8, 10), (2002, (257 * 8 + 108 * 12) / 365, 12),
    (2003, 12, 12), (2004, 14, 14), (2005, 16, 16)])
def test_au_dessus_du_plafond_l_instituteur_suit_l_article_2(carrieres, annee, sien, minimum):
    assert _rapport(carrieres, INSTITUTEUR, AGRICOLE, annee, 2.0,
                    "arrco_tranche_2") == pytest.approx(sien / minimum, rel=1e-3)


@pytest.mark.parametrize("annee, appele", [
    (1981, 6.1 * 1.10), (1995, 10.0), (2010, 10.0), (2019, 10.16), (2025, 10.16)])
def test_le_compte_recoit_ce_qui_est_verse(s, carrieres, annee, appele):
    """10 % en 2010, 10,16 % depuis 2019, dont deux cinquièmes payés par le maître (2,44 sur
    6,1 ; 3,2 sur 8) : le compte notionnel, sous le réglage par défaut, porte sa part."""
    carriere, _ = carrieres(INSTITUTEUR, 0.8)
    recus = dict(s.constructeur.cotisation_annuelle(carriere, annee).par_regime)
    salaire = 0.8 * s.macro.plafond_securite_sociale.brut(annee).valeur
    code = "arrco" if annee < 2019 else "agirc_arrco"
    assert recus[code] / salaire == pytest.approx(0.4 * appele / 100, rel=1e-4)


@pytest.mark.parametrize("annee, moyen", [(2010, 6.45 * 1.25), (2016, 6.61 * 1.25)])
def test_la_fiche_de_paie_preleve_dix_pour_cent_sous_le_plafond(annee, moyen):
    """4 % au maître et 6 % à l'État (question n° 56287), quand le cadre du privé paie le
    taux moyen des entreprises, aux mêmes deux cinquièmes."""
    def premier_etage(statut):
        _, (taux,) = pont.fiches_de_paie(statut, annee, [("taux_du_bloc", "droit_en_vigueur")])
        return taux["salarie"], taux["employeur"]

    salarie, employeur = premier_etage(MAITRE)
    assert any(t == pytest.approx(0.04) for t in salarie)
    assert any(t == pytest.approx(0.06) for t in employeur)
    du_prive, _ = premier_etage(CADRE)
    assert any(t == pytest.approx(0.4 * moyen / 100) for t in du_prive)
    assert not any(t == pytest.approx(0.04) for t in du_prive)


@pytest.mark.parametrize("statut, contractuel", [
    (MAITRE, 0.08), (INSTITUTEUR, 0.08), (AGRICOLE, 0.06), (CADRE, 0.0645),
    (NON_CADRE, 0.0645)])
def test_les_points_de_2010(s, carrieres, statut, contractuel):
    """Le salaire de référence de l'Arrco est de 14,4047 € en 2010 : quatre cinquièmes du
    plafond, 34 620 €, y achètent 153,82 points à 8 %, 115,36 au minimum de l'accord et
    124,02 au taux moyen des entreprises."""
    assert carrieres(statut, 0.8)[1]["arrco", 2010] == pytest.approx(
        0.8 * 34620 * contractuel / 14.4047, rel=1e-4)


@pytest.mark.parametrize("nature, annee, code", [
    ("chomage_indemnise", 1992, "arrco"), ("chomage_indemnise", 2010, "arrco"),
    ("chomage_indemnise", 2020, "agirc_arrco"), ("chomage_solidarite", 1996, "arrco")])
def test_le_chomage_se_valide_aux_taux_obligatoires(s, nature, annee, code):
    """L'Arrco valide le chômage aux « taux contractuels de cotisation obligatoires », l'Agirc
    au « taux minimum » (fiche `chomage_retraite_complementaire`) : le taux du décret, que
    l'État et le maître se partagent sur un salaire, n'y est pour rien. Au scénario 1 comme
    au compte notionnel."""
    points, cotisation = _chome(s, INSTITUTEUR, nature, annee, code)
    assert points > 0
    assert (points, cotisation) == pytest.approx(_chome(s, AGRICOLE, nature, annee, code))


def test_le_chomage_du_maitre_se_valide_a_huit_pour_cent_a_l_agirc(s):
    """Quand celui du cadre du privé suit son entreprise, au taux moyen de 14,25 % en 1992."""
    points, _ = _chome(s, MAITRE, "chomage_indemnise", 1992, "agirc")
    du_cadre, _ = _chome(s, CADRE, "chomage_indemnise", 1992, "agirc")
    assert points == pytest.approx(du_cadre * 8 / 14.25, rel=1e-4)


def _chome(s, statut, nature, annee, code) -> tuple[float, float]:
    """Les points et la cotisation au compte d'une année chômée, à 0,8 plafond."""
    carriere = Carriere.depuis_releve(
        annee_naissance=1960, sexe="F", age_liquidation=66, macro=s.macro, releve=[
            LigneRelevee(a, statut, 0.8 * s.macro.plafond_securite_sociale.brut(a).valeur,
                         4, nature if a == annee else "emploi")
            for a in range(1985, 2026)])
    points = sum(acquis for c, a, acquis, *_ in releve.construire(
        s.scenario_actuel, carriere).droits.points if (c, a) == (code, annee))
    recus = dict(s.constructeur.cotisation_annuelle(carriere, annee).par_regime)
    return points, recus.get(code, 0.0)


def test_deux_statuts_la_meme_annee_gardent_chacun_le_sien(s):
    """Maître et salarié du privé en 2010, deux salaires de trois dixièmes du plafond : 8 %
    de l'un, 6,45 % de l'autre, le taux moyen des entreprises."""
    plafond = s.macro.plafond_securite_sociale.brut(2010).valeur
    carriere = Carriere(annee_naissance=1960, sexe="F", age_liquidation=66, lignes=[
        AnneeCarriere(annee=2010, affiliation=statut, trimestres_valides=2,
                      revenu=0.3 * plafond, type_periode="emploi", cotisations_versees=True)
        for statut in (MAITRE, NON_CADRE)])
    points = sum(acquis for c, _, acquis, *_ in releve.construire(
        s.scenario_actuel, carriere).droits.points if c == "arrco")
    assert points == pytest.approx(0.3 * 34620 * (0.08 + 0.0645) / 14.4047, rel=1e-4)
