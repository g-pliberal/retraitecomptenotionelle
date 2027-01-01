"""Le salarié du privé cotise à l'Arrco et à l'Agirc au taux moyen des entreprises.

Jusqu'en 2018, l'accord ne fixe qu'un MINIMUM — 4 % sous le plafond jusqu'en 1995, 8 % au-dessus
à l'Agirc jusqu'en 1993 — et l'entreprise peut aller au-delà : à l'Agirc, « le texte originel de
la Convention fixait le taux minimal obligatoire [...] à 8 %, en prévoyant la possibilité de
cotiser à un taux supérieur » ; à l'Arrco, elles « ont pu décider de souscrire des engagements au
titre des opérations supplémentaires », et « les obligations nées antérieurement au 2 janvier
1993 sont maintenues » (guide réglementaire Agirc-Arrco, 10 mars 2016, V.2.1.1.1 et V.2.2.2.1).
La saisie ne dit pas le taux de l'entreprise : le modèle prend la moyenne que la DREES publie
(TRAJECTOiRE, ``regimes/taux_moyens_agirc_arrco.csv``), comme la Direction de la sécurité
sociale pour ses cas types, dont les pensions sont dans ``exemples_officiels.yaml``
(``dss_2012_*``). Ce fichier-ci n'en vérifie que la mécanique.

Depuis 2019, le taux unique, 6,20 % et 17 %, celui que portent la fiche de paie et le simulateur
de l'Urssaf (``test_brut_net_mon_entreprise.py``).
"""

from __future__ import annotations

from collections import Counter

import pytest

from facade import Carriere, ConstructeurCompte, Simulateur, releve
from retraite_notionnelle import pont
from retraite_notionnelle.config import PartCotisation
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

NON_CADRE = "salarie_prive_non_cadre"
CADRE = "salarie_prive_cadre"
#: Ceux dont aucune source lue ne donne la moyenne, et l'entreprise qui naît avec le taux de
#: l'accord : ils gardent le taux obligatoire.
AGRICOLE = "salarie_agricole"
RECENTE = "salarie_prive_cadre_entreprise_recente"
NON_CADRE_RECENTE = "salarie_prive_non_cadre_entreprise_recente"


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def annee_de(s):
    """Les points d'une année, et ce que le compte en reçoit, part de l'assuré et total : de
    1971 à 2024 au salaire de `plafonds`, `annee` seule d'une autre nature que l'emploi."""
    gardees = {}

    def une(statut: str, plafonds: float, annee: int, nature: str = "emploi"):
        cle = (statut, plafonds, annee, nature)
        if cle not in gardees:
            carriere = Carriere.depuis_releve(
                annee_naissance=1950, sexe="F", age_liquidation=75, macro=s.macro, releve=[
                    LigneRelevee(a, statut,
                                 plafonds * s.macro.plafond_securite_sociale.brut(a).valeur, 4,
                                 nature if a == annee else "emploi") for a in range(1971, 2025)])
            points = Counter()
            for code, an, acquis, *_ in releve.construire(
                    s.scenario_actuel, carriere).droits.points:
                if an == annee:
                    points[code] += acquis
            versees = [dict(ConstructeurCompte(
                s.macro, s.catalogue, s.affiliations, s.indexation,
                s.parametres.avec(part_cotisation=part),
            ).cotisation_annuelle(carriere, annee).par_regime)
                for part in (PartCotisation.SALARIALE, PartCotisation.TOTALE)]
            gardees[cle] = (points, *versees)
        return gardees[cle]
    return une


# Le taux moyen de TRAJECTOiRE (paramCotis.csv), sur celui que l'accord impose au statut témoin.
POINTS = [
    *[(NON_CADRE, 0.8, "arrco", AGRICOLE, "arrco", *taux) for taux in (
        (1975, 5.4157, 4), (1990, 5.4157, 4), (1998, 6.2635, 5.5), (2010, 6.45, 6),
        (2018, 6.61, 6.2))],
    (CADRE, 0.8, "arrco", RECENTE, "arrco", 1990, 5.4157, 4),
    ("salarie_prive_non_cadre_generalise_en_1973", 0.8, "arrco", AGRICOLE, "arrco",
     1990, 5.4157, 4),
    (NON_CADRE, 2.0, "arrco_tranche_2", AGRICOLE, "arrco_tranche_2", 1990, 8, 4),
    (NON_CADRE, 2.0, "arrco_tranche_2", AGRICOLE, "arrco_tranche_2", 2001, 10.5, 10),
    *[(CADRE, 2.0, "agirc", RECENTE, "agirc_entreprises_nouvelles", *taux) for taux in (
        (1990, 13.87, 12), (1996, 15.16, 13), (1999, 16, 16))],
    # La garantie minimale de points, « un nombre de points proportionnel au taux de cotisations
    # de l'entreprise » (accord du 8 décembre 1988) : 125 points, et non 72.
    (CADRE, 0.8, "agirc", RECENTE, "agirc_entreprises_nouvelles", 1990, 13.87, 12),
    # Le taux unique.
    (NON_CADRE, 0.8, "agirc_arrco", AGRICOLE, "agirc_arrco", 2019, 6.2, 6.2),
    (CADRE, 2.0, "agirc_arrco", RECENTE, "agirc_arrco", 2024, 6.2, 6.2),
]


@pytest.mark.parametrize(
    "statut, plafonds, code, temoin, code_du_temoin, annee, moyen, obligatoire", POINTS)
def test_les_points_et_le_compte_suivent_le_taux_moyen(
        annee_de, statut, plafonds, code, temoin, code_du_temoin, annee, moyen, obligatoire):
    points, _, versee = annee_de(statut, plafonds, annee)
    au_minimum, _, due = annee_de(temoin, plafonds, annee)
    assert au_minimum[code_du_temoin] > 0
    assert points[code] / au_minimum[code_du_temoin] == pytest.approx(moyen / obligatoire, rel=2e-3)
    assert versee[code] / due[code_du_temoin] == pytest.approx(moyen / obligatoire, rel=2e-3)


def test_une_annee_de_cadre_en_1975(annee_de):
    """Un plafond de 33 000 F, 14,03 % en moyenne, 5,54 F le point (barème de l'Agirc)."""
    points, _, versee = annee_de(CADRE, 2.0, 1975)
    assert points["agirc"] == pytest.approx(33_000 * 0.1403 / 5.54, rel=1e-3)
    assert versee["agirc"] == pytest.approx(33_000 * 0.1403 / 6.55957, rel=1e-4)


@pytest.mark.parametrize("statut, ordinaire, annee", [
    (RECENTE, CADRE, 1975), (RECENTE, CADRE, 1980),
    (NON_CADRE_RECENTE, NON_CADRE, 1975), (NON_CADRE_RECENTE, NON_CADRE, 1996)])
def test_avant_sa_creation_l_entreprise_recente_en_est_une_autre(
        annee_de, statut, ordinaire, annee):
    """Qui travaille dans une entreprise créée depuis 1981 ou 1997 travaillait dans une autre
    avant : au taux moyen, et sur les mêmes tranches."""
    assert annee_de(statut, 2.0, annee) == annee_de(ordinaire, 2.0, annee)


def test_l_entreprise_recente_prend_le_taux_de_l_accord(annee_de):
    """Les « entreprises nouvelles » de l'accord du 25 avril 1996, créées depuis 1997."""
    (points, *_), (obligatoires, *_) = (
        annee_de(statut, 0.8, 2000) for statut in (NON_CADRE_RECENTE, AGRICOLE))
    assert points["arrco"] == pytest.approx(obligatoires["arrco"])


@pytest.mark.parametrize("annee, moyen, appel", [(1990, 13.87, 1.17), (1998, 15.69, 1.25)])
def test_le_cadre_paie_la_moitie_du_taux_de_l_agirc_moins_deux_points(
        annee_de, annee, moyen, appel):
    """« 2 % à la charge du salarié, 6 % à la charge de l'employeur » à 8 %, 4 et 8 à 12 %, 5 et
    9 à 14 %, 6 et 10 à 16 % : chaque point au-delà de huit se partage par moitié."""
    _, salariale, _ = annee_de(CADRE, 2.0, annee)
    _, a_l_arrco, _ = annee_de(CADRE, 0.8, annee)
    plafond = {1990: 131_040 / 6.55957, 1998: 169_080 / 6.55957}[annee]
    assert salariale["agirc"] == pytest.approx(
        plafond * (moyen / 2 - 2) / 100 * appel, rel=1e-4)
    assert a_l_arrco["arrco"] > 0


@pytest.mark.parametrize("plafonds, annee, code, taux, moyen", [
    # « Si [...] l'entreprise [...] cotise sur la base de taux supérieurs aux taux obligatoires,
    # des droits peuvent être inscrits à hauteur des taux en vigueur à la date de la rupture » ;
    # depuis le 30 juin 1996, pas au-delà de « 6 % des rémunérations [...] limitées au plafond »
    # et de « 16 % sur T2 » (annexe A à l'accord de 1961, article 23, § 1er, D).
    (0.8, 1990, "arrco", 5.4157, 5.4157), (0.8, 1998, "arrco", 6, 6.2635),
    (0.8, 2010, "arrco", 6, 6.45), (0.8, 2018, "arrco", 6.2, 6.61),
    (2.0, 1998, "arrco_tranche_2", 8, 8),
    # « des taux de calcul des points obligatoires » (accord de 2017, article 60).
    (0.8, 2020, "agirc_arrco", 6.2, 6.2)])
def test_le_chomage_suit_le_taux_de_l_entreprise_dans_la_limite_de_l_accord(
        annee_de, plafonds, annee, code, taux, moyen):
    chomes, *_ = annee_de(NON_CADRE, plafonds, annee, "chomage_indemnise")
    travailles, *_ = annee_de(NON_CADRE, plafonds, annee)
    assert chomes[code] / travailles[code] == pytest.approx(taux / moyen, rel=1e-4)


def test_l_unedic_ne_cotise_qu_aux_taux_obligatoires(s, annee_de):
    """Elle verse « des cotisations sur la base du taux et du pourcentage d'appel des opérations
    obligatoires, assises sur 60 % du salaire de référence » (protocole du 2 janvier 1990,
    article 3, à l'Arrco), « 60 % des cotisations obligatoires prévues par la Convention
    collective nationale » (convention du 16 décembre 2009, à l'Agirc), et 0,8 % du salaire ;
    « la partie des droits excédant ceux financés par l'Unedic » est au régime (annexe A,
    article 23, § 1er, E). En 1995, 4 % à l'Arrco et 12 % à l'Agirc, appelés à 125 %."""
    points, salariale, versee = annee_de(CADRE, 2.0, 1995, "chomage_indemnise")
    travailles, *_ = annee_de(CADRE, 2.0, 1995)
    plafond = 155_940 / 6.55957
    assert versee["arrco"] == pytest.approx(
        plafond * (0.6 * 0.04 * 1.25 + 0.008), rel=1e-4)
    assert versee["agirc"] == pytest.approx(
        plafond * (0.6 * 0.12 * 1.25 + 0.008), rel=1e-4)
    assert points == travailles  # les points, eux, suivent l'entreprise


def test_le_chomage_du_cadre_suit_le_systeme_de_son_entreprise(annee_de):
    """À l'Agirc, « il est tenu compte du système de cotisation en vigueur à la date de la
    rupture du contrat de travail » (guide réglementaire de 2016, VII.3.1.6.2), sans limite."""
    chomes, *_ = annee_de(CADRE, 2.0, 1998, "chomage_indemnise")
    travailles, *_ = annee_de(CADRE, 2.0, 1998)
    assert chomes["agirc"] == pytest.approx(travailles["agirc"])


@pytest.mark.parametrize("statut, annee", [
    (NON_CADRE, 1990), (CADRE, 1990), (CADRE, 2010), (NON_CADRE, 2024)])
def test_la_fiche_de_paie_preleve_ce_que_le_compte_recoit(s, annee_de, statut, annee):
    revenu = 2.0 * s.macro.plafond_securite_sociale.brut(annee).valeur
    lus, refus = pont.droit({"fiche": ("remuneration.fiche_depuis_brut.lignes_de_retraite",
                                       pont.SIMULATEUR, statut, annee, revenu)})
    assert refus == {}
    _, salariale, _ = annee_de(statut, 2.0, annee)
    fiche = {code: montant for code, montant in lus["fiche"]
             if code.startswith(("arrco", "agirc"))}
    assert fiche
    for code, montant in fiche.items():
        assert montant == pytest.approx(salariale[code], rel=1e-9), code
